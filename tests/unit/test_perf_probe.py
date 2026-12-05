"""Host-free measurement boundary regressions using the opt-in Strata-shaped server."""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from omp_strata.layout import Layout
from omp_strata.profile import Profile
from scripts import perf_probe as probe, requalify
from tests.candidate import PROFILE
from tests.mock.scripted_server import ResponseSpec, ScriptedServer
from tests.unit.test_profile import unpipelined_data


class PerfProbeTests(unittest.TestCase):
    def server(self, specs, **kwargs):
        server = ScriptedServer(specs, model="fixture", api_key="x" * 40, perf_enabled=True, **kwargs)
        self.addCleanup(server.close)
        return server, probe.Client(server.base_url.removesuffix("/v1"), "x" * 40, "fixture", 3)

    def layout(self, server, root, context=8192, parallel=None):
        data = unpipelined_data()
        data["strata"]["setup_args"]["context"] = context
        # Each test pins its slot count: the lane's candidate may run batch slots (the PRO lanes pin 4).
        data["strata"]["setup_args"].pop("parallel", None)
        if parallel is not None:
            data["strata"]["setup_args"]["parallel"] = parallel
        data["strata"]["model_name"] = "fixture"
        data["server"]["port"] = server.httpd.server_port
        layout = Layout(Path(root), Profile(PROFILE, data))
        layout.key_file.parent.mkdir(parents=True)
        layout.key_file.write_text("x" * 40, encoding="ascii")
        return layout

    def test_cap_nonce_warm_repeat_and_fifo(self):
        # The first queued request runs 0.6 s so the probe's 10 ms polls see well over 100 ms of queueing even when the
        # host is busy; 0.2 s left too little slack (observed 67-87 ms on a loaded machine).
        specs = [ResponseSpec(delay_s=.05, cached_tokens=0), ResponseSpec(delay_s=.05, cached_tokens=0),
                 ResponseSpec(delay_s=.05, cached_tokens=100), ResponseSpec(completion_delay_s=.6),
                 ResponseSpec(completion_delay_s=.05)]
        server, _ = self.server(specs, context=8192)
        with tempfile.TemporaryDirectory() as root:
            result = probe.run(self.layout(server, root), [0, 99999], 99999, 128, 3)
        rows = result["samples"]
        self.assertEqual([r["scenario"] for r in rows], ["unique_prefix", "unique_prefix", "warm_repeat"])
        self.assertEqual(probe.value(rows[1], "prompt_tokens"), 8192 - 128 - 8)
        self.assertEqual(rows[1]["capped_target"], 8192 - 128 - 8)
        self.assertEqual(probe.value(rows[2], "cached_tokens"), 100)
        chats = [r for r in server.posts if r["path"] == "/v1/chat/completions"]
        prompts = [r["body"]["messages"][0]["content"] for r in chats]
        self.assertEqual(prompts[1], prompts[2])
        prefixes = [prompts[i].split("\n")[0] for i in (0, 1, 3, 4)]
        self.assertEqual(len(set(prefixes)), 4)
        self.assertTrue(result["queue"]["both_complete"])
        self.assertEqual([r["finish"] for r in server.history[-2:]], ["stop", "stop"])
        a, b = server.history[-2:]
        self.assertGreaterEqual(b["time"], a["time"] + a["duration_s"])
        second = result["queue"]["requests"][1]
        self.assertGreater(probe.value(second, "queue_wait_lower_ms"), 100)
        self.assertGreaterEqual(probe.value(second, "queue_wait_upper_ms"), probe.value(second, "queue_wait_lower_ms"))

    def test_batch_slots_keep_single_request_samples_and_skip_the_fifo_pair(self):
        specs = [ResponseSpec(delay_s=.05, cached_tokens=0), ResponseSpec(delay_s=.05, cached_tokens=0),
                 ResponseSpec(delay_s=.05, cached_tokens=100)]
        server, _ = self.server(specs, context=8192)
        with tempfile.TemporaryDirectory() as root:
            layout = self.layout(server, root, parallel=4)
            result = probe.run(layout, [0, 99999], 99999, 128, 3)
        self.assertEqual(["unique_prefix", "unique_prefix", "warm_repeat"], [r["scenario"] for r in result["samples"]])
        self.assertIn("4 batch slots", result["queue"]["skipped"])
        self.assertEqual(3, len([r for r in server.posts if r["path"] == "/v1/chat/completions"]))

    def test_ttft_ignores_keepalive_and_empty_role(self):
        _, client = self.server([ResponseSpec(delay_s=.15, completion_delay_s=.03)])
        row = client.chat("fixture", 128)
        self.assertGreaterEqual(probe.value(row, "ttft_ms"), 140)
        self.assertLess(probe.value(row, "first_event_ms"), probe.value(row, "ttft_ms"))
        self.assertEqual(probe.value(row, "first_reasoning_ms"), probe.value(row, "ttft_ms"))
        self.assertIsNone(probe.value(row, "inter_token_latency_p95_ms"))
        self.assertEqual(probe.value(row, "decode_tokens_s"), 2250)

    def test_unknown_server_legs_are_unavailable_and_accounting_is_labeled(self):
        events = [{"choices": [{"delta": {"content": "answer"}}]},
                  {"choices": [{"delta": {}, "finish_reason": "stop"}],
                   "usage": {"prompt_tokens": 80, "completion_tokens": 12},
                   "timings": {"prompt_n": 80, "prompt_ms": None, "predicted_n": None, "predicted_ms": None}}]
        raw = "".join("data: " + json.dumps(e) + "\n\n" for e in events) + "data: [DONE]\n\n"
        client = probe.Client("http://127.0.0.1:18090", "fixture", "fixture", 1)
        row = client.consume(io.BytesIO(raw.encode()), time.monotonic())
        for name in ("prefill_tokens_s", "decode_tokens_s", "prompt_ms", "predicted_ms"):
            measured = next(m for m in row["metrics"] if m["name"] == name)
            self.assertIsNone(measured["value"])
            self.assertEqual("unavailable", measured["method"])
        self.assertIn("admission", next(m for m in row["metrics"] if m["name"] == "decode_tokens_s")["boundary"])

    def test_acceptance_uses_deltas_not_lifetime_ratio(self):
        server, client = self.server([ResponseSpec(drafts_offered=12, drafts_accepted=3)])
        server.totals.update(drafts_offered=1000, drafts_accepted=900)
        before = client.request("/metrics")
        client.chat("fixture", 128)
        metrics = probe.acceptance(before, client.request("/metrics"), 1)
        self.assertEqual(probe.value({"metrics": metrics}, "mtp_acceptance"), .25)

    def test_older_counts_unavailable_not_inferred_from_timings(self):
        _, client = self.server([ResponseSpec(drafts_offered=None, drafts_accepted=None)])
        before = client.request("/metrics")
        client.chat("fixture", 128)
        metrics = probe.acceptance(before, client.request("/metrics"), 1)
        self.assertTrue(all(m["method"] == "unavailable" and m["value"] is None for m in metrics))

    def test_nonexclusive_or_reset_metrics_rejected(self):
        with self.assertRaises(probe.ProtocolError):
            probe.acceptance({"totals": {"requests": 2}}, {"totals": {"requests": 4}}, 1)
        with self.assertRaises(probe.ProtocolError):
            probe.acceptance({"totals": {"requests": 2, "drafts_offered": 10, "drafts_accepted": 5}},
                             {"totals": {"requests": 3, "drafts_offered": 1, "drafts_accepted": 0}}, 1)

    def test_protocol_errors_and_timeout_have_nonzero_exit_records(self):
        for fault, expected in (("malformed", 1), ("drop", 1), ("in_band", 1), ("stall", 124)):
            with self.subTest(fault=fault):
                server, _ = self.server([ResponseSpec(fault=fault)], context=8192)
                with tempfile.TemporaryDirectory() as root:
                    layout = self.layout(server, root)
                    out, err = io.StringIO(), io.StringIO()
                    started = time.monotonic()
                    with patch.object(probe, "load", return_value=layout.profile), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        rc = probe.main(["--profile", str(PROFILE), "--root", root, "--depths", "0", "--warm-depth", "0",
                                         "--max-tokens", "128", "--timeout", "0.5"])
                    self.assertEqual(rc, expected)
                    self.assertLess(time.monotonic() - started, 2)
                    record = json.loads(out.getvalue())
                    self.assertEqual(record["status"], "error")
                    saved = json.loads((Path(root) / "evidence" / record["run_id"] / "result.json").read_text())
                    self.assertEqual(saved, record)
                    self.assertNotIn("x" * 40, out.getvalue() + err.getvalue())

    def test_remote_url_refused_before_credentials_leave(self):
        with self.assertRaises(probe.ProtocolError):
            probe.Client("http://example.com:8000", "secret", "fixture", 1)


class CapacityLadderTests(unittest.TestCase):
    def test_ladder_reaches_each_profiles_budget_without_claiming_larger_context(self):
        for context in (131072, 262144, 524288, 1048576):
            for output in (512, 32768):
                with self.subTest(context=context, output=output):
                    depths = probe.capacity_depths(context, output)
                    self.assertEqual(depths[:4], [0, 8192, 32768, 65536])
                    self.assertEqual(depths[-1], context - output - 8)
                    self.assertEqual(depths, sorted(set(depths)))
                    self.assertTrue(all(d + output + 8 <= context for d in depths))
                    self.assertEqual(819200 in depths, context == 1048576)
        with self.assertRaises(probe.ProtocolError):
            probe.capacity_depths(8192, 8192)

    def test_cli_selects_loaded_profile_capacity_and_preserves_warm_and_queue_run(self):
        from omp_strata.profile import load
        from tests.unit.test_qwen4 import draft_path
        profile = load(draft_path("rtxpro6000", "512k"))
        with tempfile.TemporaryDirectory() as root, patch.object(probe, "run", return_value={}) as run, \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(probe.main(["--profile", str(profile.path), "--root", root, "--capacity-ladder",
                                         "--warm-depth", "32K", "--max-tokens", "512", "--timeout", "3600"]), 0)
            _, depths, warm, output, timeout = run.call_args.args
            self.assertEqual(depths, [0, 8192, 32768, 65536, 102400, 204800, 409600, 523768])
            self.assertEqual((warm, output, timeout), (32768, 512, 3600))
            record = json.loads(out.getvalue())
            self.assertEqual(record["depth_plan"]["input_budget"], 523768)
            self.assertEqual(record["depth_plan"]["kind"], "capacity_ladder")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            probe.main(["--profile", str(profile.path), "--root", root, "--capacity-ladder", "--depths", "1M"])
        self.assertEqual(exc.exception.code, 2)


class RequalifyPerfTests(unittest.TestCase):
    def plan(self, *extra):
        output = io.StringIO()
        with patch("sys.argv", ["requalify", "--profile", str(PROFILE), "--root", "/tmp/perf-plan", "--dry-run", *extra]), \
                contextlib.redirect_stdout(output):
            self.assertEqual(requalify.main(), 0)
        return output.getvalue().splitlines()[1:]

    def test_default_plan_preserves_steps_and_optional_perf_does_not_leak(self):
        plan = self.plan()
        self.assertEqual([line.split(":", 1)[0] for line in plan],
                         ["install", "keygen", "start", "g10", "tracer", "g12", "g13", "g14", "g14q", "g15", "g16",
                          "g17", "g18", "g18l", "g19", "g20", "pilot", "eval", "quickstart", "g21", "stop"])
        for args in (("--only", "perf"), ("--from", "perf")):
            selected = self.plan(*args)
            self.assertEqual([s.split(":", 1)[0] for s in selected], ["perf", "stop"])
            self.assertEqual(Path(json.loads(selected[0].split(": ", 1)[1])[1]).name, "perf_probe.py")
        self.assertEqual([s.split(":", 1)[0] for s in self.plan("--only", "perf", "--keep-running")], ["perf"])


if __name__ == "__main__":
    unittest.main()
