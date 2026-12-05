"""Stock print waits for the result of a command backgrounded during this run."""
import json
import os
import signal
import subprocess
import unittest
from unittest.mock import patch

from omp_strata import hostrun, ompcfg, procs, transcript
from omp_strata.layout import Layout
from tests.mock.scripted_server import OmpTestCase, ResponseSpec, ToolCall


class PrintWakeTests(OmpTestCase):
    @unittest.skipUnless(os.name == "posix", "the fixture uses a POSIX background job")
    def test_print_runner_reaps_stock_bash_background_job(self):
        if ompcfg.omp_version(self.layout.profile) < (19, 4, 0):
            self.skipTest("stock print no longer reaps background jobs from 19.4")
        server = self.server([
            ResponseSpec(text="", calls=[ToolCall("bash", {
                "i": "Starting fixture child", "command": "/bin/sleep 20 >/dev/null 2>&1 & echo $!"})]),
            ResponseSpec(text="Done.", delay_s=.25),
        ])
        with patch.object(Layout, "omp_binary", return_value=self.binary):
            result = hostrun.run_omp(self.layout, "Run the fixture.", cwd=self.repo, out_dir=self.layout.root,
                                     name="background", base_url=server.base_url, key=self.api_key,
                                     extra=["--tools", "bash"], max_time_s=10)
        cycle, = transcript.tool_cycles(transcript.load(self.session()))
        self.assertFalse(cycle["is_error"], cycle["result_text"])
        pid = int(cycle["result_text"].strip())
        try:
            self.assertEqual(result.exit_code, 0, result.stderr_path.read_text())
            self.assertEqual(result.final_text(), "Done.")
            cleanup = json.loads(result.stderr_path.read_text().splitlines()[-1])
            self.assertGreaterEqual(cleanup["terminated_descendants"], 1)
            self.assertEqual(cleanup["remaining_descendants"], 0)
            state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], stdin=subprocess.DEVNULL,
                                   capture_output=True, text=True, timeout=5)
            self.assertTrue(state.returncode == 1 or state.stdout.strip().startswith("Z"), state)
        finally:
            row = procs.info(pid)
            if row is not None and row.exe == "/bin/sleep":
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass

    def test_background_completion_wakes_print_before_terminal_answer(self):
        if ompcfg.omp_version(self.layout.profile) < (19, 3, 0):
            self.skipTest("print wake defaults on from 19.3")
        server = self.server([
            ResponseSpec(text="", calls=[ToolCall("bash", {"i": "Running fixture", "command": "sleep 2; echo WAKE_RESULT"})]),
            ResponseSpec(text="Command is pending."),
            ResponseSpec(text="Received the result."),
        ])
        with patch.object(Layout, "omp_binary", return_value=self.binary):
            result = hostrun.run_omp(self.layout, "Run the fixture.", cwd=self.repo, out_dir=self.layout.root,
                                     name="wake", base_url=server.base_url, key=self.api_key,
                                     extra=["--tools", "bash"], max_time_s=20,
                                     overrides={"bash": {"autoBackground": {"thresholdMs": 50}}})
        self.assertEqual(result.exit_code, 0, result.stderr_path.read_text())
        self.assertEqual(result.final_text(), "Received the result.")
        ends = [event for event in result.events if event.get("type") == "agent_end"]
        self.assertTrue(any(e.get("isTerminal") is False and e.get("awaitingAsyncWork") for e in ends[:-1]))
        self.assertIs(ends[-1]["isTerminal"], True)
