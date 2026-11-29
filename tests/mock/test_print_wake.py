"""Stock print waits for the result of a command backgrounded during this run."""
from unittest.mock import patch

from omp_strata import hostrun, ompcfg
from omp_strata.layout import Layout
from tests.mock.scripted_server import OmpTestCase, ResponseSpec, ToolCall


class PrintWakeTests(OmpTestCase):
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
