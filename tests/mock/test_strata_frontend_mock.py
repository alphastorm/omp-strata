"""Real pinned Strata frontend + its MockEngine + real stock OMP; no GPU claims."""
import copy
import json
import os
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from omp_strata.layout import Layout
from omp_strata.ompcfg import install_profile_config, omp_version
from omp_strata.profile import Profile, load as load_profile
from omp_strata.transcript import load, summarize, tool_cycles
from tests.candidate import (OMP_REFUSES_UNFINISHED_CALLS, STRATA_REPORTS_UNFINISHED_CALLS,
                             STRATA_UNDECLARED_CALL_POLICY, expected_failure_unless)
from tests.mock.scripted_server import OmpTestCase, PROFILE_PATH
from tests.mock.test_remote_support import free_port


def qwen_call(name, **arguments):
    body = "".join(f"<parameter={key}>\n{value}\n</parameter>\n" for key, value in arguments.items())
    return f"</think>\n\n<tool_call>\n<function={name}>\n{body}</function>\n</tool_call>"


class StrataFrontendMock(OmpTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        value = os.environ.get("OMP_STRATA_STRATA_SRC")
        if not value or not Path(value).is_dir():
            raise unittest.SkipTest("set OMP_STRATA_STRATA_SRC to the pinned Strata source checkout")
        cls.source = Path(value).resolve()
        cls.python = os.environ.get("OMP_STRATA_STRATA_PYTHON", sys.executable)
        result = subprocess.run(["git", "-C", str(cls.source), "rev-parse", "HEAD"],
                                stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)
        expected = load_profile(PROFILE_PATH).data["strata"]["commit"]
        if result.returncode or result.stdout.strip() != expected:
            raise AssertionError("OMP_STRATA_STRATA_SRC is not the profile's pinned commit")

    def start_frontend(self, scripts, *, max_tokens=1024, context_window=32768, strata_config=None, script_delay=0):
        # MockEngine has a 32768-byte-token context, not the production context.
        # This explicit test-only budget avoids pretending its tokenizer is Qwen.
        # `context_window=None` keeps the profile's window (see mounted_device_call).
        data = copy.deepcopy(self.layout.profile.data)
        data["omp"]["max_tokens"] = max_tokens
        if context_window is not None:
            data["omp"]["context_window"] = context_window
        self.layout = Layout(self.layout.root, Profile(self.layout.profile.path, data))
        port = free_port()
        config = self.layout.root / "mock-strata.json"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps({"model_name": data["strata"]["model_name"], **(strata_config or {})}),
                          encoding="utf-8")
        entry = ([str(self.source / "serve/server.py")] if self.layout.terminal_layout else ["-m", "serve.server"])
        argv = [self.python, *entry, "--engine", "mock", "--port", str(port),
                "--host", "127.0.0.1", "--config", str(config),
                "--tokenizer", str(self.layout.root / "absent-mock-tokenizer")]
        for script in scripts:
            argv.extend(["--script", script])
        if script_delay:
            argv.extend(["--script-delay", str(script_delay)])
        env = dict(self.env, PYTHONDONTWRITEBYTECODE="1")
        process = subprocess.Popen(argv, cwd=self.source, env=env, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   encoding="utf-8", start_new_session=os.name == "posix")
        self.processes.append(process)
        base = f"http://127.0.0.1:{port}/v1"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if process.poll() is not None:
                stdout, stderr = process.communicate()
                self.fail("stock Strata frontend failed to start; provision its upstream requirements and set "
                          "OMP_STRATA_STRATA_PYTHON: " + stderr[-1600:])
            try:
                request = urllib.request.Request(base + "/models", headers={"Authorization": "Bearer " + self.api_key})
                with opener.open(request, timeout=0.5) as response:
                    if response.status == 200:
                        break
            except (OSError, urllib.error.URLError):
                time.sleep(0.025)
        else:
            self.fail("stock Strata MockEngine frontend did not become ready in 10 seconds")
        install_profile_config(self.layout, base_url=base)
        return base, opener

    def run_frontend_omp(self, **kwargs):
        return self.run_omp(extra=["--system-prompt", "Complete the fixture using the specified tools."], **kwargs)

    def test_text_turn_through_authenticated_real_frontend(self):
        self.start_frontend(["</think>\n\nHello from stock Strata."])
        summary = self.assert_success(self.run_frontend_omp(), "Hello from stock Strata.")
        self.assertEqual(summary["providers"], ["strata-local"])
        self.assertEqual(summary["apis"], ["openai-completions"])

    def test_wrong_key_returns_401_and_no_successful_turn(self):
        base, opener = self.start_frontend(["</think>\n\nThis must not be generated."])
        wrong_key = self.api_key + "-wrong"
        request = urllib.request.Request(base + "/chat/completions", data=b'{"messages":[]}',
                                         headers={"Authorization": "Bearer " + wrong_key,
                                                  "Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            opener.open(request, timeout=5)
        self.assertEqual(caught.exception.code, 401)
        caught.exception.close()
        from scripts.realhost_gates import g13_model_retrieval
        rows, absent = g13_model_retrieval(base.removesuffix("/v1"), self.api_key, wrong_key, self.layout.profile)
        if rows:
            self.assertEqual(len(rows), 2)
            self.assertTrue(all(row == dict(none=401, wrong=401, wrong_x_api_key=401, correct=200) for row in rows.values()))
            self.assertEqual(list(absent.values()), [404, 404])
        self.assert_failure(self.run_frontend_omp(env=dict(self.env, STRATA_API_KEY=wrong_key)))

    def test_qwen_xml_typed_read_cycle(self):
        (self.repo / "frontend.txt").write_text("frontend fixture payload\n", encoding="utf-8")
        self.start_frontend([qwen_call("read", i="Reading fixture", path="frontend.txt"),
                             "</think>\n\nFrontend tool cycle complete."])
        summary = self.assert_success(self.run_frontend_omp(), "Frontend tool cycle complete.")
        cycles = tool_cycles(load(self.session()))
        self.assertEqual(len(cycles), 1)
        self.assertRegex(cycles[0]["id"], r"^call_[0-9a-f]{24}$")
        self.assertEqual(cycles[0]["name"], "read")
        self.assertIn("frontend fixture payload", cycles[0]["result_text"])
        self.assertTrue(cycles[0]["result_found"])
        self.assertFalse(cycles[0]["is_error"])
        self.assertEqual(summary["stopReasons"], ["toolUse", "stop"])
        self.assertEqual(summary["calls_without_results"], [])

    def cutoff_probe(self, *, token_limit):
        prefix = ("</think>\n\n<tool_call>\n<function=write>\n"
                  "<parameter=i>Writing fixture</parameter>\n"
                  "<parameter=path>frontend-partial.txt</parameter>\n<parameter=content>")
        script = prefix + ("partial-content-" * 100 if token_limit else "partial content")
        limit = 256 if token_limit else 1024
        base, opener = self.start_frontend([script, script, "</think>\n\nFollow-up after partial tool."], max_tokens=limit)
        # Capture the real frontend's SSE directly, without inserting a proxy in
        # OMP's route. The repeated script then drives OMP on the next request.
        body = {"model": self.layout.profile.data["strata"]["model_name"], "stream": True,
                "messages": [{"role": "user", "content": "Run the fixture tool."}], "max_tokens": limit,
                "tools": [{"type": "function", "function": {"name": "write", "parameters": {
                    "type": "object", "properties": {key: {"type": "string"} for key in ("i", "path", "content")},
                    "required": ["i", "path", "content"]}}}]}
        request = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(),
                                         headers={"Authorization": "Bearer " + self.api_key,
                                                  "Content-Type": "application/json"})
        with opener.open(request, timeout=10) as response:
            raw = response.read().decode("utf-8")
        chunks = [json.loads(line[6:]) for line in raw.splitlines()
                  if line.startswith("data: ") and line != "data: [DONE]"]
        deltas = [call for chunk in chunks for choice in chunk.get("choices", [])
                  for call in choice.get("delta", {}).get("tool_calls", [])]
        arguments = "".join(call.get("function", {}).get("arguments", "") for call in deltas)
        try:
            parsed = json.loads(arguments)
        except ValueError:
            parsed = None                       # left unterminated by the server (Strata v0.1.31+)
        finish = [choice["finish_reason"] for chunk in chunks for choice in chunk.get("choices", [])
                  if choice.get("finish_reason")]
        self.assertIn("frontend-partial.txt", arguments)
        self.assertIn("data: [DONE]", raw)
        result = self.run_frontend_omp()
        path = self.repo / "frontend-partial.txt"
        summary = summarize(self.session())
        print("G04 composed cutoff " + json.dumps({"token_limit": token_limit, "wire_finish": finish,
              "wire_arguments_valid": parsed is not None,
              "closing_fragment": deltas[-1].get("function", {}).get("arguments"),
              "side_effect": path.exists(), "exit": result["returncode"], "stopReasons": summary["stopReasons"]}))
        return result, path, parsed, finish, summary

    def test_token_limit_inside_qwen_tool_body(self):
        result, path, parsed, finish, summary = self.cutoff_probe(token_limit=True)
        self.assertEqual(finish, ["length"])
        self.assertFalse(path.exists(), "a length-truncated Qwen call executed a side effect")
        cycle, = tool_cycles(load(self.session()))
        self.assertTrue(cycle["result_found"])
        self.assertTrue(cycle["is_error"])
        self.assertEqual(summary["stopReasons"], ["length", "stop"])
        self.assert_success(result, "Follow-up after partial tool.")

    @expected_failure_unless(STRATA_REPORTS_UNFINISHED_CALLS)
    def test_model_stop_inside_qwen_tool_body_is_not_reported_as_complete(self):
        """Strata half of G04 (#211): the wire must not present an unfinished call as a complete one."""
        _, _, parsed, finish, _ = self.cutoff_probe(token_limit=False)
        self.assertNotIn("tool_calls", finish)
        self.assertIsNone(parsed, "the server closed the unfinished call's JSON")

    @expected_failure_unless(STRATA_REPORTS_UNFINISHED_CALLS and OMP_REFUSES_UNFINISHED_CALLS)
    def test_model_stop_inside_qwen_tool_body(self):
        """Composed G04: stock OMP must not execute the unfinished call, whatever the server reports."""
        result, path, parsed, finish, summary = self.cutoff_probe(token_limit=False)
        self.assert_cut_call_not_run(path, result)

    def mounted_device_call(self, strata_config=None):
        """launch-omp's tool surface: stock OMP mounts `ast_edit` instead of declaring it, and the model
        calls it by name. Keep the profile's own window so OMP does not write a handoff document for a 32K window."""
        (self.repo / "fixture.py").write_text('print("old")\n', encoding="utf-8")
        rewrite = json.dumps([{"pat": 'print("old")', "out": 'print("new")'}])
        scripts = [qwen_call("ast_edit", ops=rewrite, paths='["fixture.py"]')]
        if self.layout.terminal_layout and not strata_config:
            # Stock retries dead markup once, asking for a declared tool or a plain-text answer.
            scripts.append("The requested tool was not declared.")
        else:
            resolve = (qwen_call("bash", i="Applying the rewrite", command='resolve "Apply it."')
                       if omp_version(self.layout.profile) >= (19, 1, 0)
                       else qwen_call("write", i="Applying the rewrite", path="xd://resolve", content="Apply it."))
            scripts += [resolve,
                        "</think>\n\nRewrote the fixture."]
        self.start_frontend(scripts, context_window=None, strata_config=strata_config)
        # On 19.3 the full system prompt leaves too little room on Linux in the byte-counting MockEngine.
        # Shorten only the fixture prompt: passing --tools would declare the built-ins instead of mounting them.
        run = self.run_frontend_omp if omp_version(self.layout.profile) >= (19, 3, 0) else self.run_omp
        return run(tools=None, prompt="Make fixture.py print new.")

    @unittest.skipUnless(STRATA_UNDECLARED_CALL_POLICY, "the undeclared_tool_calls setting ships in Strata v0.2.12")
    def test_mounted_device_called_by_name_ends_the_turn_as_text(self):
        """Stock "undeclared_tool_calls": "text": the call reaches OMP as its final answer's text, so the run exits 0
        with the work undone (the MCP form is can1357/oh-my-pi#18953)."""
        result = self.mounted_device_call()
        self.assertEqual(self.assert_success(result)["stopReasons"], ["stop"])
        answer = [m for m in result["messages"] if m.get("role") == "assistant"][-1]
        self.assertIn("The requested tool was not declared." if self.layout.terminal_layout else "<function=ast_edit>",
                      "".join(b.get("text", "") for b in answer["content"] if b.get("type") == "text"))
        self.assertEqual(tool_cycles(load(self.session())), [])
        self.assertEqual((self.repo / "fixture.py").read_text(encoding="utf-8"), 'print("old")\n')

    @unittest.skipUnless(STRATA_UNDECLARED_CALL_POLICY, "the undeclared_tool_calls setting ships in Strata v0.2.12")
    def test_call_policy_lets_omp_run_a_mounted_device_called_by_name(self):
        """With "undeclared_tool_calls": "call", stock OMP resolves the mounted name, stages the rewrite and
        applies it."""
        self.assert_success(self.mounted_device_call({"undeclared_tool_calls": "call"}), "Rewrote the fixture.")
        self.assertEqual([(c["name"], c["is_error"]) for c in tool_cycles(load(self.session()))],
                         [("ast_edit", False), ("bash" if omp_version(self.layout.profile) >= (19, 1, 0)
                                                else "write", False)])
        self.assertEqual((self.repo / "fixture.py").read_text(encoding="utf-8"), 'print("new")\n')


if __name__ == "__main__":
    unittest.main()
