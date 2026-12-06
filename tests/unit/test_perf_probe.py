"""Host-free measurement boundary regressions using the opt-in Strata-shaped server."""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from omp_strata.layout import Layout
from omp_strata.profile import Profile
from scripts import perf_probe as probe, requalify
from tests.candidate import PROFILE
from tests.mock.scripted_server import ResponseSpec, ScriptedServer
from tests.unit.test_profile import unpipelined_data


class SlottedServer:
    """Loopback SSE fixture: hold measured groups until /metrics observes them together."""

    def __init__(self, slots, groups, *, context=65_536, active_limit=None):
        self.context = context
        self.chats = []
        plan = [(group, width) for group, width in enumerate(groups) for _ in range(max(1, width))]
        lock = threading.Condition()
        active, observed = {}, set()
        completed = 19  # the probe must use a counter delta, not a lifetime total
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def json_response(self, value):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(value).encode())

            def do_GET(self):
                if self.path == "/health":
                    self.json_response({"status": "ok", "model": "fixture", "max_context": context, "api_key": True})
                elif self.path == "/props":
                    self.json_response({"total_slots": slots})
                elif self.path == "/status":
                    self.json_response({"busy": False, "queued": 0})
                elif self.path == "/metrics":
                    with lock:
                        running = len(active)
                        decoding = running if active_limit is None else min(running, active_limit)
                        for group, width in active.values():
                            if width == running:
                                observed.add(group)
                        lock.notify_all()
                        live = {"parallel": slots, "running": running, "queued": 0, "outside_slots": running - decoding,
                                "waiting": running - decoding, "admitting": 0, "state": "generating" if running else "idle",
                                "slots": [{"slot": n, "state": "decoding", "prompt_tokens": 8192, "prompt_read": None,
                                           "generated": 5, "elapsed_s": .1, "tok_s": 50} if n < decoding
                                          else {"slot": n, "state": "idle", "held_tokens": 0} for n in range(slots)]}
                        reply = {"live": live, "totals": {"requests": completed}}
                    self.json_response(reply)
                else:
                    self.send_error(404)

            def do_POST(self):
                nonlocal completed
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                messages = body["messages"]
                prompt_tokens = 16 + sum(len(m["content"].split()) for m in messages)
                if self.path == "/v1/messages/count_tokens":
                    self.json_response({"input_tokens": prompt_tokens})
                    return
                if self.path != "/v1/chat/completions":
                    self.send_error(404)
                    return
                with lock:
                    index = len(owner.chats)
                    owner.chats.append(body)
                    if index >= len(plan) or len(active) >= slots:
                        self.send_error(503)
                        return
                    group, width = plan[index]
                    active[index] = (group, width)
                    if width and not lock.wait_for(lambda: group in observed, timeout=2):
                        del active[index]
                        self.send_error(503)
                        return
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for delta in ({"reasoning_content": "fixture thought"}, {"content": f"fixture answer {index}"}):
                    self.wfile.write(("data: " + json.dumps({"choices": [{"delta": delta}]}) + "\n\n").encode())
                usage = {"prompt_tokens": prompt_tokens, "completion_tokens": min(body["max_tokens"], 19 + index % 7),
                         "prompt_tokens_details": {"cached_tokens": {3: 31_720, 5: 512}.get(len(messages), 0)}}
                with lock:
                    completed += 1
                    del active[index]
                event = {"choices": [{"delta": {}, "finish_reason": "stop"}], "usage": usage}
                self.wfile.write(("data: " + json.dumps(event) + "\n\ndata: [DONE]\n\n").encode())

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": .05}, daemon=True)
        self.thread.start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)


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

    def slotted_run(self, server, *flags):
        self.addCleanup(server.close)
        with tempfile.TemporaryDirectory() as root:
            layout = self.layout(server, root, context=server.context, parallel=4)
            out, err = io.StringIO(), io.StringIO()
            with patch.object(probe, "load", return_value=layout.profile), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = probe.main(["--profile", str(PROFILE), "--root", root, "--depths", "0", "--warm-depth", "0",
                                 "--max-tokens", "128", "--timeout", "3", *flags])
            record = json.loads(out.getvalue())
            self.assertEqual(json.loads((Path(root) / "evidence" / record["run_id"] / "result.json").read_text()), record)
        return rc, record, err.getvalue()

    def test_concurrency_has_unique_inputs_and_uses_one_aggregate_wall_window(self):
        server = SlottedServer(4, (0, 0, 1, 2, 4, 1, 2, 4))
        rc, result, diagnostic = self.slotted_run(server, "--concurrency", "1,2,4")
        self.assertEqual(rc, 0, diagnostic + str(result.get("error")))
        self.assertNotIn("slot_probe", result)
        batches = result["concurrency"]["samples"]
        self.assertEqual([(r["requested_depth"], r["level"]) for r in batches],
                         [(depth, n) for depth in (8192, 32768) for n in (1, 2, 4)])
        measured = server.chats[2:]
        prefixes = [req["messages"][0]["content"].partition("\n")[0] for req in measured]
        self.assertEqual(len(set(prefixes)), 14)
        self.assertTrue(all(req["stream"] and req["max_tokens"] == 128 for req in measured))
        for batch in batches:
            rows, n = batch["requests"], batch["level"]
            self.assertEqual((len(rows), batch["request_total_delta"]), (n, n))
            self.assertGreater(batch["running_samples"].get(str(n), 0), 0)
            self.assertGreater(batch["overlap_samples"], 0)
            output = sum(probe.value(row, "completion_tokens") for row in rows)
            wall = max(row["dispatch_offset_ms"] + probe.value(row, "request_wall_ms") for row in rows)
            self.assertEqual(min(row["dispatch_offset_ms"] for row in rows), 0)
            self.assertEqual(batch["aggregate_output_tokens"], output)
            self.assertAlmostEqual(batch["aggregate_wall_ms"], wall)
            self.assertAlmostEqual(batch["aggregate_output_tokens_s"], output * 1000 / wall)
            for row in rows:
                ttft = probe.value(row, "ttft_ms")
                self.assertGreaterEqual(probe.value(row, "first_visible_text_ms"), ttft)
                self.assertEqual(probe.value(row, "prompt_tokens"), batch["requested_depth"])
                self.assertAlmostEqual(probe.value(row, "tpot_ms"), (probe.value(row, "request_wall_ms") - ttft)
                                       / (probe.value(row, "completion_tokens") - 1))

    def test_modes_refuse_above_the_reported_slots_before_sending_chat(self):
        for slots, flags, needed in ((2, ("--concurrency", "1,4"), 4), (1, ("--slot-probe",), 2)):
            with self.subTest(flags=flags):
                server = SlottedServer(slots, ())
                rc, record, diagnostic = self.slotted_run(server, *flags)
                self.assertEqual(rc, 2)
                self.assertIn(f"needs {needed} simultaneous requests; /props total_slots is {slots}", diagnostic)
                self.assertIn(f"/props total_slots is {slots}", record["error"])
                self.assertEqual(server.chats, [])

    def test_a_request_waiting_outside_the_slots_is_recorded_not_counted_as_simultaneous_work(self):
        server = SlottedServer(4, (0, 0, 2), active_limit=1)
        rc, record, diagnostic = self.slotted_run(server, "--concurrency", "2", "--concurrency-depths", "4K")
        self.assertEqual(rc, 0, diagnostic + str(record.get("error")))
        batch, = record["concurrency"]["samples"]
        self.assertEqual((batch["overlap_observed"], batch["overlap_samples"]), (False, 0))
        self.assertEqual((batch["max_running"], batch["peak_active_slots"]), (2, 1))
        self.assertEqual(batch["aggregate_output_tokens"],
                         sum(probe.value(row, "completion_tokens") for row in batch["requests"]))
        self.assertEqual([16 + len(r["messages"][0]["content"].split()) for r in server.chats[2:]], [4096, 4096])

    def test_a_failed_extra_probe_keeps_the_depth_samples_and_marks_the_record_partial(self):
        server = SlottedServer(4, (0, 0, 1))
        with patch.object(probe, "slot_cache_probe", side_effect=probe.ProtocolError("private endpoint text")):
            rc, record, _ = self.slotted_run(server, "--concurrency", "1", "--concurrency-depths", "4K",
                                             "--slot-probe")
        self.assertEqual(rc, 1)
        self.assertEqual((record["status"], record["partial"]), ("partial", ["slot_probe"]))
        self.assertEqual(record["slot_probe"], {"error": "ProtocolError"})
        self.assertEqual(len(record["samples"]), 2)
        self.assertEqual(record["concurrency"]["samples"][0]["level"], 1)
        self.assertNotIn("private endpoint text", json.dumps(record))

    def test_slot_probe_keeps_a_history_and_records_the_actual_cached_tokens(self):
        server = SlottedServer(4, (0, 0, 0, 3, 0, 2, 0))
        rc, result, diagnostic = self.slotted_run(server, "--slot-probe")
        self.assertEqual(rc, 0, diagnostic + str(result.get("error")))
        record = result["slot_probe"]
        self.assertNotIn("concurrency", result)
        self.assertEqual(probe.value(record["initial"], "prompt_tokens"), 32768)
        self.assertEqual(probe.value(record["follow_up_alone"], "cached_tokens"), 31_720)
        self.assertEqual(probe.value(record["follow_up_with_peer"]["requests"][0], "cached_tokens"), 512)
        self.assertEqual(probe.value(record["next_follow_up_alone"], "cached_tokens"), 0)
        self.assertEqual((record["slot_pressure"]["level"], record["follow_up_with_peer"]["level"]), (3, 2))
        chats = [req["messages"] for req in server.chats[2:]]
        turns = [msgs for msgs in chats if msgs[0] == chats[0][0]]
        self.assertEqual([len(turn) for turn in turns], [1, 3, 5, 7])
        for first, follow_up in zip(turns, turns[1:]):
            self.assertEqual(follow_up[:-2], first)
            assistant = follow_up[-2]
            self.assertEqual(assistant["role"], "assistant")
            self.assertTrue(assistant["content"].startswith("fixture answer "))
        peers = [m[0]["content"].partition("\n")[0] for m in chats if m[0] != chats[0][0]]
        self.assertEqual(len(set(peers)), 4)
        self.assertNotIn("fixture answer", json.dumps(record))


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
        profile = load(draft_path("rtx5090", "1m", "strata0.2.28-omp19.4.5"))
        with tempfile.TemporaryDirectory() as root, patch.object(probe, "run", return_value={}) as run, \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(probe.main(["--profile", str(profile.path), "--root", root, "--capacity-ladder",
                                         "--warm-depth", "32K", "--max-tokens", "512", "--timeout", "3600"]), 0)
            _, depths, warm, output, timeout = run.call_args.args
            self.assertEqual(depths, [0, 8192, 32768, 65536, 102400, 204800, 409600, 819200, 1048056])
            self.assertEqual((warm, output, timeout), (32768, 512, 3600))
            record = json.loads(out.getvalue())
            self.assertEqual(record["depth_plan"]["input_budget"], 1048056)
            self.assertEqual(record["depth_plan"]["kind"], "capacity_ladder")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            probe.main(["--profile", str(profile.path), "--root", root, "--capacity-ladder", "--depths", "1M"])
        self.assertEqual(exc.exception.code, 2)

    def test_only_deep_capacity_inputs_allow_a_larger_request_cap(self):
        self.assertEqual(probe.capacity_request_cap(524_288), 3600)
        self.assertEqual(probe.capacity_request_cap(819_200), 5648)
        self.assertEqual(probe.capacity_request_cap(1_048_056), 6221)
        data = unpipelined_data()
        profile = Profile(PROFILE, data)
        with tempfile.TemporaryDirectory() as root, patch.object(probe, "load", return_value=profile), \
                patch.object(probe, "run", return_value={}) as run, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            common = ["--profile", str(PROFILE), "--root", root, "--timeout", "3800"]
            data["strata"]["setup_args"]["context"] = 524_288
            with self.assertRaises(SystemExit) as exc:
                probe.main([*common, "--capacity-ladder"])
            self.assertEqual(exc.exception.code, 2)
            data["strata"]["setup_args"]["context"] = 1_048_576
            with self.assertRaises(SystemExit) as exc:
                probe.main([*common, "--depths", "800K"])
            self.assertEqual(exc.exception.code, 2)
            self.assertEqual(probe.main([*common, "--capacity-ladder"]), 0)
            self.assertEqual(run.call_count, 1)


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
