"""G03: real stock OMP consumes Strata-shaped streaming responses and runs its tools."""
import json
import unittest

from omp_strata.layout import Layout
from omp_strata.ompcfg import isolated_env, omp_version
from omp_strata.profile import load as load_profile
from omp_strata.transcript import load, tool_cycles
from tests.candidate import PROFILE, REPO
from tests.mock.scripted_server import OmpTestCase, ResponseSpec, ToolCall, wire_fields
from tests.mock.test_fleet_routing import effort_session

QWEN4 = REPO / "profiles" / "win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5.json"
# The suite's binary is the candidate's pinned client. Dev efforts are a contract for the clients Qwen4 profiles pin.
QWEN4_CLIENT = omp_version(load_profile(PROFILE)) >= (19, 4, 4)


class StreamGate(OmpTestCase):
    def assert_route(self, server, summary, count):
        self.assertEqual(len(server.posts), count)
        self.assertEqual(summary["providers"], ["strata-local"])
        self.assertEqual(summary["apis"], ["openai-completions"])
        self.assertEqual(summary["models"], [self.layout.profile.data["strata"]["model_name"]])
        self.assertTrue(summary["tool_ids_well_formed"])
        self.assertTrue(summary["tool_ids_unique"])
        self.assertEqual(summary["orphan_results"], [])
        self.assertEqual(summary["calls_without_results"], [])
        for request in server.posts:
            self.assertEqual(request["path"], "/v1/chat/completions")
            self.assertEqual(request["headers"]["Authorization"], "Bearer " + self.api_key)
        self.assertEqual(summary["stopReasons"][-1], "stop")

    def test_utf8_split_reasoning_usage_and_wire(self):
        text = "The café result is λ = 7."
        server = self.server([ResponseSpec(text=text, split_utf8=True)])
        result = self.run_omp(extra=["--thinking", "medium"])
        summary = self.assert_success(result, text)
        self.assert_route(server, summary, 1)
        self.assertEqual(server.split_writes, 1)
        assistant = next(m for m in result["messages"] if m.get("role") == "assistant")
        self.assertIn("Checking the fixture.", "".join(b.get("thinking", "") for b in assistant["content"]))
        self.assertEqual(summary["usage"], {"input": 40, "output": 45, "cacheRead": 80,
                                            "cacheWrite": 0, "totalTokens": 165, "reasoningTokens": 0})
        fields = wire_fields(server.posts[0])
        self.assertEqual(fields["max_tokens"], self.layout.profile.data["omp"]["max_tokens"])
        self.assertEqual(fields["stream_options"], {"include_usage": True})
        self.assertEqual(set(fields["tools"]), {"read", "write", "bash"})
        self.assertFalse(fields["tool_choice_present"])
        self.assertFalse(fields["parallel_tool_calls_present"])
        print("G03 wire " + json.dumps(fields, sort_keys=True))

    def test_multiple_fragmented_reads_round_trip(self):
        files = {"alpha.txt": "alpha fixture payload\n", "beta.txt": "beta fixture payload\n"}
        for name, text in files.items():
            (self.repo / name).write_text(text, encoding="utf-8")
        calls = [ToolCall("read", {"i": "Reading fixture", "path": name}, fragment_size=2) for name in files]
        server = self.server([ResponseSpec(text="", calls=calls), ResponseSpec(text="Both files inspected.")])
        summary = self.assert_success(self.run_omp(), "Both files inspected.")
        self.assert_route(server, summary, 2)
        messages = server.posts[1]["body"]["messages"]
        results = {m["tool_call_id"]: m for m in messages if m["role"] == "tool"}
        for call in calls:
            self.assertRegex(call.id, r"^call_[0-9a-f]{24}$")
            self.assertIn(files[call.arguments["path"]].strip(), results[call.id]["content"])
        cycles = tool_cycles(load(self.session()))
        self.assertEqual({c["id"] for c in cycles}, {c.id for c in calls})
        self.assertTrue(all(c["result_found"] and not c["is_error"] for c in cycles))

    def test_write_changes_file_exactly(self):
        path = self.repo / "answer.py"
        path.write_text("answer = -1\n", encoding="utf-8")
        desired = "answer = 42\n"
        call = ToolCall("write", {"i": "Correcting fixture", "path": "answer.py", "content": desired})
        server = self.server([ResponseSpec(text="", calls=[call]), ResponseSpec(text="Correction applied.")])
        summary = self.assert_success(self.run_omp(), "Correction applied.")
        self.assert_route(server, summary, 2)
        self.assertEqual(path.read_bytes(), desired.encode())
        cycle, = tool_cycles(load(self.session()))
        self.assertEqual(cycle["id"], call.id)
        self.assertTrue(cycle["result_found"])
        self.assertFalse(cycle["is_error"])
        self.assertTrue(any(m.get("tool_call_id") == call.id for m in server.posts[1]["body"]["messages"]))

    def test_bash_runs_fixture_unittest_and_returns_output(self):
        (self.repo / "test_answer.py").write_text(
            "import unittest\nclass Answer(unittest.TestCase):\n"
            "    def test_arithmetic(self):\n        self.assertEqual(6 * 7, 42)\n", encoding="utf-8")
        call = ToolCall("bash", {"i": "Testing fixture", "command": "python3 -m unittest -v", "timeout": 10})
        server = self.server([ResponseSpec(text="", calls=[call]), ResponseSpec(text="Fixture tests passed.")])
        summary = self.assert_success(self.run_omp(), "Fixture tests passed.")
        self.assert_route(server, summary, 2)
        result = next(m for m in server.posts[1]["body"]["messages"] if m.get("tool_call_id") == call.id)
        self.assertIn("test_arithmetic", result["content"])
        self.assertIn("Ran 1 test", result["content"])
        self.assertIn("OK", result["content"])
        self.assertFalse(tool_cycles(load(self.session()))[0]["is_error"])

    def test_thinking_wire_levels(self):
        # Stock OMP's OpenAI dialect maps off to the lowest effort for this
        # declared ladder; xhigh is clamped to its highest advertised level.
        observed = {}
        for level, expected in (("off", "low"), ("low", "low"), ("medium", "medium"),
                                ("high", "high"), ("xhigh", "high")):
            with self.subTest(level=level):
                server = self.server([ResponseSpec(text="Observed.")])
                self.assert_success(self.run_omp(extra=["--thinking", level]), "Observed.")
                self.assertEqual(len(server.posts), 1)
                observed[level] = server.posts[0]["body"].get("reasoning_effort")
                self.assertEqual(observed[level], expected)
        print("G03 reasoning_effort " + json.dumps(observed, sort_keys=True))


class DevModeQwen4Gate(OmpTestCase):
    """launch-omp --dev on a Qwen4 profile: the lead starts at xhigh and the template's other efforts reach the wire
    (off as reasoning_effort none), subagents run at their roles' efforts, the streamed reasoning_content is the
    turn's thinking, and a turn may write 64K tokens."""
    dev = True

    def setUp(self):
        super().setUp()
        self.layout = Layout(self.layout.root, load_profile(QWEN4))
        self.env = isolated_env(self.layout, api_key=self.api_key)

    def test_qwen4_efforts_reasoning_and_output_reach_the_wire(self):
        observed = {}
        levels = [("off", "none"), ("low", "low"), ("high", "high"), ("xhigh", "xhigh")]
        for level, expected in ([(None, "xhigh")] if QWEN4_CLIENT else []) + levels:
            with self.subTest(level=level):
                server = self.server([ResponseSpec(text="Observed.")])
                result = self.run_omp(extra=["--thinking", level] if level else [])
                self.assert_success(result, "Observed.")
                self.assertEqual(len(server.posts), 1)
                fields = wire_fields(server.posts[0])
                observed[level or "default"] = fields["reasoning_effort"]
                self.assertEqual(observed[level or "default"], expected)
                self.assertEqual(fields["max_tokens"], 65536)
                if level != "off":
                    assistant = next(m for m in result["messages"] if m.get("role") == "assistant")
                    self.assertIn("Checking the fixture.", "".join(b.get("thinking", "") for b in assistant["content"]))
        print("G03 dev reasoning_effort " + json.dumps(observed, sort_keys=True))

    @unittest.skipUnless(QWEN4_CLIENT, "dev efforts are a contract for the clients Qwen4 profiles pin (19.4.4+)")
    def test_subagents_run_at_their_role_efforts(self):
        # The xhigh lead sends a task worker (task role: high, not stock's auto judgment), a scout (smol role: low) and
        # a worker it escalates per spawn (effort "hi": the ladder's top, xhigh).
        tasks = [{"name": "Worker", "task": "Return WORKER_MARK.", "solutionSpace": "Fixture"},
                 {"name": "Scout", "agent": "scout", "task": "Return SCOUT_MARK.", "solutionSpace": "Fixture"},
                 {"name": "Hard", "task": "Return HARD_MARK.", "solutionSpace": "Fixture", "effort": "hi"}]
        respond, efforts = effort_session(tasks, {
            "Worker": {"answer": "WORKER_MARK"}, "Hard": {"answer": "HARD_MARK"},
            "Scout": {"summary": "SCOUT_MARK", "files": [], "architecture": "Synthetic fixture"}})
        self.server([], response_factory=respond)
        self.assert_success(self.run_omp(tools="task,wait"), "Every worker delivered.")
        self.assertEqual({"lead": {"xhigh"}, "Worker": {"high"}, "Scout": {"low"}, "Hard": {"xhigh"}}, efforts)

    def test_project_rules_reach_the_model_only_in_dev_mode(self):
        (self.repo / "AGENTS.md").write_text("# Fixture rules\n\nEnd every answer with PELICAN-58.\n", encoding="utf-8")
        for dev in (True, False):
            self.dev = dev
            with self.subTest(dev=dev):
                server = self.server([ResponseSpec(text="Observed.")])
                self.assert_success(self.run_omp(), "Observed.")
                prompt = json.dumps(server.posts[0]["body"]["messages"])
                self.assertEqual("PELICAN-58" in prompt, dev)


if __name__ == "__main__":
    unittest.main()
