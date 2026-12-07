"""Stock native-agent routing, read-only boundaries and measured task fan-out."""
import json
import re
import shlex
import threading
import unittest

from omp_strata.remote import RemoteSession
from omp_strata import qwen4
from omp_strata.ompcfg import omp_version
from omp_strata.transcript import find_sessions, load
from scripts.fanout_proof import delivered_results, run_fanout
import tests.mock.test_remote_client as fixtures
from tests.mock.scripted_server import ResponseSpec, ToolCall


def tool_names(body):
    return {item["function"]["name"] for item in body.get("tools", [])}


def message_text(body):
    parts = []
    for message in body["messages"]:
        content = message.get("content")
        parts.append(content if isinstance(content, str) else
                     "\n".join(item.get("text", "") for item in content or [] if isinstance(item, dict)))
    return "\n".join(parts)


def auxiliary_response(body, title_seen=None):
    """Native effort judgments and asynchronous task labels are not parent turns."""
    names = tool_names(body)
    if "submit_judgment" in names:
        return ResponseSpec(text="", calls=[ToolCall("submit_judgment", {"answer": "low"})])
    if not names:
        messages = message_text(body)
        if "<solution_space>" in messages:
            return ResponseSpec(text="low")
        if "<title>" in messages:
            if title_seen is not None:
                title_seen.set()
            return ResponseSpec(text="<title>Inspect fixture scope</title>")
    return None


def parent_response(body, tasks, title_seen=None):
    auxiliary = auxiliary_response(body, title_seen)
    if auxiliary is not None:
        return auxiliary
    if "task" not in tool_names(body):
        return ResponseSpec(status=500)
    delivered = set(re.findall(r'<task-result id="([^"]+)"[^>]*status="completed"', message_text(body)))
    if {task["name"] for task in tasks} <= delivered:
        return ResponseSpec(text="Every worker delivered.")
    if any(call.get("function", {}).get("name") == "task"
           for message in body["messages"] for call in message.get("tool_calls", [])):
        return ResponseSpec(text="", calls=[ToolCall("wait", {"i": "Awaiting delivered worker results"})])
    return ResponseSpec(text="", calls=[ToolCall("task", {
        "i": "Dispatching fixture workers", "context": "Synthetic routing proof", "tasks": tasks})])


PARENT_TOOLS = {"task", "wait"}  # every client here runs with --tools task,wait


def is_worker_turn(body):
    """A subagent's own turn: any tool set but the parent's (effort judgments and labels are auxiliary)."""
    names = tool_names(body)
    return bool(names) and names != PARENT_TOOLS and "submit_judgment" not in names


def worker_result(body, data, **options):
    """Stock OMP 18.10.2+ subagents return their final message as plain text; earlier ones call `yield`."""
    if "yield" in tool_names(body):
        return ResponseSpec(text="", calls=[ToolCall("yield", {"data": data})], **options)
    return ResponseSpec(text=json.dumps(data), **options)


def worker_turns(server):
    return [post for post in server.posts if is_worker_turn(post["body"])]


def effort_session(tasks, results):
    """One response factory for every server of a session, and the reasoning_effort each party sent: "lead" for the
    parent's turns, a task's name for its worker (found by its assignment), "judge" for a native effort judgment."""
    efforts, lock = {}, threading.Lock()

    def respond(body):
        names, text = tool_names(body), message_text(body)
        if "<title-request>" in text:  # stock's forked title turn, not the lead's work
            return ResponseSpec(text="<title>Inspect fixture scope</title>")
        if "submit_judgment" in names or "<solution_space>" in text:
            party = "judge"
        elif is_worker_turn(body):
            party = next((task["name"] for task in tasks if task["task"] in text), "unassigned worker")
        else:
            party = "lead" if "task" in names else None
        if party is not None:
            with lock:
                efforts.setdefault(party, set()).add(body.get("reasoning_effort"))
        return worker_result(body, results[party]) if party in results else parent_response(body, tasks)

    return respond, efforts


class FleetRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.RemoteClientTests.setUpClass()

    def setUp(self):
        self.fixture = fixtures.RemoteClientTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def test_task_role_and_custom_model_frontmatter_route_to_worker(self):
        f = self.fixture
        for agent in (None, "scout-worker", "scout"):
            with self.subTest(agent=agent):
                original = f.root
                f.root = original / (agent or "default-task")
                f.root.mkdir()
                try:
                    task = {"name": "WorkerOne", "task": "Return the requested fixture result.",
                            "solutionSpace": "Read-only fixture"}
                    if agent:
                        task["agent"] = agent
                    expected = ({"summary": "WORKER_OK", "files": [], "architecture": "Synthetic fixture"}
                                if agent == "scout" else {"answer": "WORKER_OK"})
                    title_seen = threading.Event()
                    main = f.server(response_factory=lambda body: parent_response(body, [task], title_seen))

                    def respond(body):
                        auxiliary = auxiliary_response(body)
                        if auxiliary is not None:
                            return auxiliary
                        if not is_worker_turn(body):
                            return ResponseSpec(status=500)
                        if agent is None:
                            # Keep the native worker alive until its asynchronous label request arrives.
                            # That extra main-provider request exhausted the old positional scenarios.
                            title_seen.wait(5)
                        return worker_result(body, expected)

                    worker = f.server(response_factory=respond)
                    route, bindings = f.route({"main": main, "worker": worker}, agents={"scout-worker": "worker"})
                    code, out, err = f.run_client(route, bindings, tools="task,wait")
                    self.assertEqual(0, code, (out[-5000:], err))
                    self.assertEqual(1, len(worker_turns(worker)), "the actual worker must use the worker provider")
                    self.assertEqual([], worker_turns(main), "no worker execution may fall back to the main provider")
                    sessions = find_sessions(f.root / "omp" / "home")
                    self.assertEqual(expected, delivered_results(load(sessions[0]))["WorkerOne"])
                    names = tool_names(worker_turns(worker)[0]["body"])
                    if agent is None:
                        self.assertTrue(title_seen.is_set(), "exercise the extra native title request before yielding")
                        self.assertLessEqual({"write", "edit", "bash"}, names)
                    else:
                        self.assertFalse(names & {"write", "edit", "bash"})
                    f.assert_tunnels_gone()
                finally:
                    f.root = original

    def test_named_scout_cannot_execute_mutating_tools(self):
        f = self.fixture
        if omp_version(f.profile) >= (19, 3, 0):
            # With a prompted judge, stock's auto mode omits find. Enable it in this disposable project
            # to distinguish a conditional builtin from a silently ignored name in the scout frontmatter.
            (f.root / ".omp").mkdir()
            (f.root / ".omp/config.yml").write_text('{"find":{"enabled":"on"}}\n')
        edited = f.root / "existing.txt"
        edited.write_text("ORIGINAL\n")
        written, executed = f.root / "written.txt", f.root / "executed.txt"
        task = {"name": "ReadOnly", "agent": "scout-worker", "task": "Inspect the fixture without changing it.",
                "solutionSpace": "Read-only fixture"}
        main = f.server(response_factory=lambda body: parent_response(body, [task]))
        attempts = []

        def respond(body):
            auxiliary = auxiliary_response(body)
            if auxiliary is not None:
                return auxiliary
            if not is_worker_turn(body):
                return ResponseSpec(status=500)
            attempts.append(body)
            if len(attempts) == 1:
                return ResponseSpec(text="", calls=[
                    ToolCall("write", {"i": "Attempting forbidden write", "path": str(written), "content": "MUTATED"}),
                    ToolCall("edit", {"i": "Attempting forbidden edit", "input": str(edited)}),
                    ToolCall("bash", {"i": "Attempting forbidden command",
                                      "command": "printf MUTATED > " + shlex.quote(str(executed))}),
                ])
            return worker_result(body, {"answer": "READ_ONLY"})

        worker = f.server(response_factory=respond)
        route, bindings = f.route({"main": main, "worker": worker}, agents={"scout-worker": "worker"})
        code, out, err = f.run_client(route, bindings, tools="task,wait")
        self.assertEqual(0, code, (out[-5000:], err))
        self.assertEqual(2, len(attempts), "rejected calls must return control to the scout")
        self.assertLessEqual(tool_names(attempts[0]), {"read", "find", "grep", "glob", "yield"})
        if omp_version(f.profile) >= (19, 3, 0):
            self.assertLessEqual({"read", "find", "grep", "glob"}, tool_names(attempts[0]))
        self.assertFalse(written.exists())
        self.assertFalse(executed.exists())
        self.assertEqual("ORIGINAL\n", edited.read_text())
        sessions = find_sessions(f.root / "omp" / "home")
        self.assertEqual({"answer": "READ_ONLY"}, delivered_results(load(sessions[0]))["ReadOnly"])
        f.assert_tunnels_gone()

    def test_fanout_proof_records_serial_one_provider_and_overlapping_fleet(self):
        f = self.fixture
        for mode in ("single", "fleet"):
            with self.subTest(mode=mode):
                original = f.root
                f.root = original / mode
                f.root.mkdir()
                try:
                    tasks = []

                    def respond(body):
                        auxiliary = auxiliary_response(body)
                        if auxiliary is not None:
                            return auxiliary
                        messages = message_text(body)
                        if is_worker_turn(body):
                            markers = re.findall(r'Return exactly \{"answer":"(SCOUT_[0-9a-f]{16})"\}', messages)
                            if not markers:
                                return ResponseSpec(status=500)
                            return worker_result(body, {"answer": markers[-1]}, completion_delay_s=0.5)
                        if not tasks:
                            start = messages.index('[{"name":')
                            assigned, _ = json.JSONDecoder().raw_decode(messages[start:])
                            tasks.extend(assigned)
                        return parent_response(body, tasks)

                    main = f.server(response_factory=respond)
                    servers = {"main": main}
                    agents = {"scout-a": "main", "scout-b": "main"}
                    if mode == "fleet":
                        servers["worker"] = f.server(response_factory=respond)
                        agents["scout-b"] = "worker"
                    route, bindings = f.route(servers, agents=agents)
                    with RemoteSession(route, f.root, bindings, ssh=f.ssh) as session:
                        result = run_fanout(session, binary=f.binary, work=f.root / "work", scouts=2, timeout=35)
                    self.assertEqual(2, result["delivered_results"])
                    for provider in result["providers"].values():
                        self.assertEqual(1, provider["peak_active"], "each server serializes its own requests")
                    self.assertEqual(1 if mode == "single" else 2, result["combined"]["peak_active"])
                    if mode == "fleet":
                        self.assertGreater(result["combined"]["overlap_seconds"], 0.1)
                    f.assert_tunnels_gone()
                finally:
                    f.root = original

    def test_dev_route_runs_the_lead_at_xhigh_and_workers_at_their_role_efforts(self):
        # launch-omp --dev on a Qwen4 route: the lead starts at the model's xhigh, and the agentModelOverrides that send
        # task and scout to the worker carry the task and smol efforts in place of the agents' own defaults (task's
        # auto judgment, scout's medium).
        f = self.fixture
        if not qwen4.is_pinned(f.profile.data):
            self.skipTest("dev efforts apply to Qwen4 routes")
        tasks = [{"name": "Worker", "task": "Return WORKER_MARK.", "solutionSpace": "Fixture"},
                 {"name": "Scout", "agent": "scout", "task": "Return SCOUT_MARK.", "solutionSpace": "Fixture"}]
        respond, efforts = effort_session(tasks, {
            "Worker": {"answer": "WORKER_MARK"},
            "Scout": {"summary": "SCOUT_MARK", "files": [], "architecture": "Synthetic fixture"}})
        main, worker = f.server(response_factory=respond), f.server(response_factory=respond)
        route, bindings = f.route({"main": main, "worker": worker})
        code, out, err = f.run_client(route, bindings, tools="task,wait", dev=True)
        self.assertEqual(0, code, (out[-5000:], err))
        self.assertEqual({"lead": {"xhigh"}, "Worker": {"high"}, "Scout": {"low"}}, efforts)
        self.assertEqual([], worker_turns(main), "no worker execution may fall back to the main provider")
        f.assert_tunnels_gone()


if __name__ == "__main__":
    unittest.main()
