import copy
import json
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import PropertyMock, patch
from urllib.parse import urlsplit

from omp_strata.layout import Layout
from omp_strata.profile import Profile, load

from scripts import realhost_gates as gates

# Stock OMP's default compaction threshold for each profile window (the window OMP is given is 1,024 smaller).
THRESHOLDS = {131_072: 110_541, 262_144: 221_952, 524_288: 444_775}


def window(profile_window: int) -> int:
    return gates.omp_window({"omp": {"context_window": profile_window}})


class ContextScaledFixtures(unittest.TestCase):
    """g17's near-limit prompt and g18l's long session follow the profile's window: a fixed 131K-sized g18l session
    peaked at 162K tokens on a 262K profile and never reached OMP's threshold, so the gate could not pass."""

    def test_threshold_follows_stock_omp(self):
        for profile_window, threshold in THRESHOLDS.items():
            self.assertEqual(gates.omp_compaction_threshold(window(profile_window), omp_version="18.8.6"), threshold)
        self.assertEqual(gates.omp_compaction_threshold(31_744, omp_version="18.8.6"), 31_744 - 16_384)

    def test_g18l_session_passes_the_threshold(self):
        for profile_window, threshold in THRESHOLDS.items():
            docs = gates.g18l_doc_count(window(profile_window), omp_version="18.8.6")
            self.assertGreaterEqual(docs * gates.g18l_doc_size(threshold)[1], 1.15 * threshold, profile_window)
        for profile_window, docs in ((131_072, 20), (262_144, 40)):
            self.assertEqual(gates.g18l_doc_count(window(profile_window), omp_version="18.8.6"), docs)
            self.assertEqual(gates.g18l_doc_size(THRESHOLDS[profile_window]), (280, 6_400))

    def test_g17_near_limit_prompt_stays_just_under_the_threshold(self):
        for profile_window, threshold in THRESHOLDS.items():
            tokens = gates.g17_near_limit_tokens(window(profile_window), omp_version="18.8.6")
            self.assertLess(tokens, threshold, profile_window)
            self.assertGreater(tokens, 0.9 * threshold, profile_window)

    def test_one_million_window_compacts_at_the_stock_ceiling(self):
        """Stock OMP 19.3.0+ caps the bare default trigger at 690,000 tokens: sized from 85% of a 1M window
        (890,420), g17's near-limit prompt would cross the real trigger and g18l would run ~140 needless turns."""
        one_million = window(1_048_576)
        self.assertEqual(gates.omp_compaction_threshold(one_million, omp_version="19.4.5"), 690_000)
        self.assertEqual(gates.omp_compaction_threshold(one_million, omp_version="19.2.1"), 890_420)
        self.assertEqual(gates.omp_compaction_threshold(one_million, omp_version="19.4.5", model_entry=1_048_576),
                         890_420)
        self.assertEqual(gates.omp_compaction_threshold(window(524_288), omp_version="19.4.5"), 444_775)
        self.assertLess(gates.g17_near_limit_tokens(one_million, omp_version="19.4.5"), 690_000)
        self.assertGreater(gates.g17_near_limit_tokens(one_million, omp_version="19.4.5"), 0.9 * 690_000)
        self.assertGreaterEqual(gates.g18l_doc_count(one_million, omp_version="19.4.5")
                                * gates.g18l_doc_size(690_000)[1], 1.15 * 690_000)

    def test_1m_corpus_can_compact_without_truncating_a_read(self):
        profile = multi_profile()
        profile.data["omp"].update(version="19.4.5", context_window=1_048_576)
        layout = Layout(Path("fixture"), profile)
        with patch.object(gates.hostrun, "git_fixture", side_effect=RuntimeError("fixture captured")) as fixture:
            with self.assertRaisesRegex(RuntimeError, "fixture captured"):
                gates.g18l(layout, "fixture", layout.root)
        docs = [text for name, text in fixture.call_args.args[1].items() if name.startswith("doc")]
        self.assertEqual(len(docs), 62)  # 124 at the original 6,400-token read size
        token_floor = 0
        for text in docs:
            lines = text.count("\n")
            self.assertLessEqual(lines, 3000)
            self.assertEqual(lines, 560)
            self.assertLessEqual(len(text.replace("\n", "\r\n").encode("utf-8")), 45 * 1024)
            # Count only independent letter/digit pieces: each consumes at least two Qwen tokens.
            # This excludes the line number, newline, marker and tool wrapper.
            floor = 2 * len(re.findall(r"\b[a-z]{4}[0-9](?=[ .])", text))
            self.assertGreaterEqual(floor, 12_800)
            token_floor += floor
        self.assertGreaterEqual(token_floor, 1.15 * 690_000)

    def test_gate_deadlines_leave_shorter_windows_unchanged(self):
        for context, expected_g17, expected_g18l in (
            (131_072, (1800, 3600, 3600), (600, 900, 3600)),
            (262_144, (1800, 3600, 3600), (600, 900, 3600)),
            (524_288, (1800, 3600, 3600), (600, 900, 3600)),
            (1_048_576, (3439, 3850, 5989), (2325, 2625, 14490)),
        ):
            with self.subTest(context=context):
                opts = {"omp_version": "19.4.5"}
                threshold = gates.omp_compaction_threshold(window(context), **opts)
                near = gates.g17_near_limit_tokens(window(context), **opts)
                docs = gates.g18l_doc_count(window(context), **opts)
                self.assertEqual(gates.g17_timeouts(context, near), expected_g17)
                self.assertEqual(gates.g18l_timeouts(context, threshold, docs), expected_g18l)


class G17OverCapContract(unittest.TestCase):
    def test_one_token_over_the_room_is_refused_before_and_shortened_from_the_020_beta_engine(self):
        # v0.2.0-beta's server made fit_max_tokens the default (the v0.2.1 PRO and 5090 runs answered 200); a prompt that
        # alone leaves no room is still refused, which g17's OMP overflow step checks on every version.
        for version, shortens in (("0.1.44.1", False), ("0.1.45", False), ("0.1.45.3", True), ("0.1.46", True)):
            with self.subTest(version=version):
                self.assertEqual(shortens, gates.g17_shortens_over_cap(version))


def multi_profile() -> Profile:
    cards = [dict(gpu_index=2, gpu_model="NVIDIA GeForce RTX 4090", arch="89",
                  pci_bus_id="00000000:01:00.0", min_gpu_vram_mib=24000, display_attached=False),
             dict(gpu_index=0, gpu_model="NVIDIA GeForce RTX 3090", arch="86",
                  pci_bus_id="00000000:02:00.0", min_gpu_vram_mib=24000, display_attached=True)]
    return Profile(Path("two-gpu.json"), {"profile_id": "two-gpu-fixture", "host": {"gpus": cards,
                   "min_driver_major": 580}, "omp": {"version": "18.8.9", "context_window": 131072},
                   "strata": {"model_name": "fixture-model", "engine_version": "0.1.36", "expected_engine_flags": []},
                   "server": {"listen_host": "127.0.0.1", "port": 18090}})


def observations(profile, *, owned=1, used=20000):
    return [{**{key: card[key] for key in ("gpu_index", "gpu_model", "arch", "pci_bus_id")},
             "memory_total_mib": 24576, "memory_used_mib": used, "driver_version": "580.1",
             "display_active": card["display_attached"], "owned_count": owned,
             "foreign_compute_count": 0, "graphics_client_count": int(card["display_attached"]),
             "problems": [] if owned else ["owned engine not observed on card"]}
            for card in profile.gpu_requirements]


def stage_order(profile):
    return dict(configured=list(profile.gpu_indices), staged=list(reversed(profile.gpu_indices)),
                event="reordered", complete=True)


def sampled_result(profile, *, peaks=(21000, 20000), total=40000):
    return {"gate": "G17", "pass_observed": False, "profile_fingerprint": profile.fingerprint,
            "runtime_identity_sha256": "a" * 64, "resource_samples": 2,
            "resources": {"gpus": [dict(gpu_index=card["gpu_index"], pci_bus_id=card["pci_bus_id"],
                                        peak_gpu_used_mib=peak, samples=2, unavailable_samples=0)
                                   for card, peak in zip(profile.gpu_requirements, peaks)],
                          "gpu_used_mib_sum_peak": total, "min_available_ram_bytes": 64000 * 1024**2 + 1,
                          "complete": True, "missing": []}}


class StockCompactionCases(unittest.TestCase):
    def stock_v19(self):
        from tests.mock.test_strata_frontend_mock import StrataFrontendMock
        StrataFrontendMock.setUpClass()  # dev-env supplies both stock programs
        f = StrataFrontendMock()
        self.addCleanup(f.doCleanups)
        f.setUp()
        if gates.release_version(f.layout.profile.data["omp"]["version"]) < (19, 0, 0):
            self.skipTest("needs stock OMP 19 or later")
        return f

    def test_v19_undeclared_tool_has_error_result_and_can_finish(self):
        from tests.mock.test_strata_frontend_mock import qwen_call

        f = self.stock_v19()
        name = "omp_strata_unknown_probe"
        f.start_frontend([qwen_call(name, key="fixture"), "</think>\n\nOK"],
                         strata_config={"undeclared_tool_calls": "call"}, context_window=None)
        result = f.run_omp(tools="read", prompt="Use the fixture tool.")
        summary = f.assert_success(result, "OK")
        self.assertEqual(summary["stopReasons"], ["toolUse", "stop"])
        cycle, = gates.transcript.tool_cycles(gates.transcript.load(f.session()))
        self.assertEqual(cycle["name"], name)
        self.assertTrue(cycle["result_found"] and cycle["is_error"])
        self.assertIn(f"Tool {name} not found", cycle["result_text"])

    def test_v19_g13_tool_turn_and_continuation_compact_on_stock_mock_engine(self):
        from tests.mock.test_strata_frontend_mock import qwen_call

        f = self.stock_v19()
        ok = "</think>\n\nOK"
        # The stock MockEngine counts bytes as tokens in a fixed 32,768 window and keeps the request's max_tokens free.
        # OMP 19's request is about 1 KB larger on Linux than on macOS (CI 2026-11-19: 32,255 bytes after the read
        # with the real probe's 112-line note and max_tokens 1024), so the mock run reads 80 lines with a 256-token
        # answer budget (macOS: 29,997 bytes). At 19.2.1 12 rows use 30,436 bytes and leave Linux 1,308
        # bytes before the 1,024-token minimum answer reserve. Keep the real forced threshold in both cases.
        threshold, real_rows = gates.forced_compaction(f.layout.profile)
        version = gates.ompcfg.omp_version(f.layout.profile)
        modern = version >= (19, 2, 0)
        subset = version >= (19, 3, 0)
        rows = 12 if modern else 80
        if subset:
            # Full-tool 19.3.0 reached 32,131 byte-tokens with just 12 rows on macOS. Mount only the
            # two exercised tools; 19.4.4's first request is 15,994 bytes on macOS, before the Linux margin.
            threshold = 18_000 if version >= (19, 4, 0) else 17_000
            rows = real_rows
        base, _ = f.start_frontend(
            [qwen_call("read", path="note.txt"), qwen_call("bash", command="git status --short"),
             "</think>\n\negress", ok], max_tokens=256, context_window=None,
            script_delay=.01 if modern else 0)  # model a live turn, so even a busy CI runner can sample parentage
        f.layout.profile.data["server"]["port"] = urlsplit(base).port
        # Only ETW is unavailable. The mock proves the client session, not the real-host egress gate.
        binary = f.binary
        if modern:
            binary = f.layout.omp_binary()
            binary.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f.binary, binary)  # dedicated copy: another dev-env test can have a retiring worker
        stock_popen = gates.omp_popen
        def run_client(layout, key, ws, events, args, **kwargs):
            return stock_popen(layout, key, ws, events, ["--tools", "read,bash", *args], **kwargs)

        with patch.object(Layout, "omp_binary", return_value=binary), \
             patch.object(gates, "omp_popen", run_client if subset else stock_popen), \
             patch.object(gates.NetTrace, "__enter__", lambda trace: trace), \
             patch.object(gates, "forced_compaction", return_value=(threshold, rows)):
            probe = gates.g13_egress_probe(f.layout, f.api_key, f.layout.root)
        self.assertFalse(probe["started"])
        self.assertEqual(0, probe["omp_daemon_survivors"])
        if modern:
            self.assertTrue(probe["provider_slot_daemon"]["observed"])
        # A nonzero exit names its cause only in OMP's own output (stdout and stderr share the events file).
        tails = {name: (f.layout.root / f"{name}.events.jsonl").read_text(encoding="utf-8", errors="replace")[-2500:]
                 for name in ("egress-tool", "egress-compaction")}
        self.assertEqual(probe["exits"], [0, 0], json.dumps(tails, indent=1))
        self.assertGreaterEqual(probe["compactions_observed"], 1)
        ws, = f.layout.work.glob("g13b-*")
        entries = gates.transcript.load(gates.session_for(f.layout, ws))
        if subset:
            snapshots = [entry["message"]["contextSnapshot"] for entry in entries
                         if "contextSnapshot" in entry.get("message", {})]
            sizes = [s["promptTokens"] for s in snapshots]
            self.assertLess(snapshots[0]["nonMessageTokens"], .8 * threshold)
            self.assertLess(sizes[0], threshold)
            self.assertGreater(sizes[1], threshold)
            self.assertLess(max(sizes) + 256, 31_744)
        self.assertEqual([(c["name"], c["is_error"]) for c in gates.transcript.tool_cycles(entries)],
                         [("read", False), ("bash", False)])

    def test_v19_g18_stops_at_first_dead_end_warning(self):
        notice = {"type": "notice", "level": "warning", "source": "compaction", "message": gates.FIXED_CONTEXT_WARNING}
        gates.refuse_fixed_context_dead_end([dict(notice, type="message_end"), dict(notice, source="tool")])
        with tempfile.TemporaryDirectory() as root:
            profile = multi_profile()
            profile.data["omp"]["version"] = "19.0.0"
            layout = Layout(Path(root), profile)
            with patch.object(gates.hostrun, "git_fixture", return_value=Path(root)), \
                 patch.object(gates.hostrun, "run_omp", return_value=SimpleNamespace(events=[notice])) as run:
                with self.assertRaisesRegex(RuntimeError, "omp_fixed_context_dead_end"):
                    gates.g18(layout, "fixture", Path(root))
            run.assert_called_once()

    def test_root_worker_census_rejects_survivor_without_cleanup_and_ignores_other_roots(self):
        binary = Path.cwd() / "fixture" / "omp"
        output = f"  {binary} __omp_worker_daemon\n{binary} -p\n{binary.parent}/other __omp_worker_daemon\n"
        with patch.object(gates, "WINDOWS", False), \
             patch.object(gates.subprocess, "run", return_value=SimpleNamespace(stdout=output)):
            self.assertEqual(gates.daemon_worker_count(binary), 1)
        profile = multi_profile()
        layout = SimpleNamespace(profile=profile, omp_binary=lambda: binary)
        with patch.object(gates.time, "sleep") as sleep, patch.object(gates, "daemon_worker_count", return_value=1):
            self.assertEqual(gates.daemon_exit_evidence(layout), {})
            sleep.assert_not_called()
            profile.data["omp"]["version"] = "19.0.0"
            with self.assertRaisesRegex(RuntimeError, "omp_worker_daemon_survived: 1"):
                gates.daemon_exit_evidence(layout)
            sleep.assert_called_once_with(5)

    def test_g18_excludes_discarded_turn_usage_from_auxiliary_calls(self):
        entries = [{"type": "compaction", "tokensBefore": 13000},
                   {"type": "model_usage", "provider": "strata-local", "model": "summary", "purpose": "compaction"},
                   {"type": "model_usage", "provider": "strata-local", "model": "legacy"},
                   {"type": "model_usage", "provider": "strata-local", "model": "discarded",
                    "purpose": "discarded-turn"}]
        run = SimpleNamespace(exit_code=0, wall_ms=1, final_text=lambda: "CODE: KEEP-AABBCCDD")
        with tempfile.TemporaryDirectory() as root:
            layout = Layout(Path(root), multi_profile())
            (Path(root) / "calc.py").write_text("def add(a, b):\n    return a + b\n")
            with patch.object(gates.hostrun, "git_fixture", return_value=Path(root)), \
                    patch.object(gates.hostrun, "run_omp", return_value=run), \
                    patch.object(gates, "session_for", return_value=Path(root) / "session.jsonl"), \
                    patch.object(gates.transcript, "load", return_value=entries), \
                    patch.object(gates.transcript, "summarize", return_value={"providers": ["strata-local"]}), \
                    patch.object(gates.secrets, "token_hex", return_value="aabbccdd"):
                result = gates.g18(layout, "fixture-key", Path(root))
        self.assertEqual([{"provider": "strata-local", "model": "summary"},
                          {"provider": "strata-local", "model": "legacy"}], result["auxiliary_calls"])
        self.assertTrue(result["pass_observed"])

    def test_source_backed_cases(self):
        path = Path(__file__).resolve().parents[1] / "fixtures/omp-compaction-thresholds.json"
        fixture = json.loads(path.read_text())
        self.assertEqual(fixture["sources"][0]["commit"], "fa5ff4a3a977a28b93d025f4cf50f046e019f18c")
        for case in fixture["cases"]:
            with self.subTest(case=case):
                kwargs = {key: value for key, value in case.items() if key != "expected"}
                self.assertEqual(gates.omp_compaction_threshold(**kwargs), case["expected"])

    def test_new_lane_derived_workloads_and_invalid_versions(self):
        for size in THRESHOLDS:
            threshold = gates.omp_compaction_threshold(window(size), omp_version="18.8.9")
            self.assertLess(gates.g17_near_limit_tokens(window(size), omp_version="18.8.9"), threshold)
            self.assertGreaterEqual(gates.g18l_doc_count(window(size), omp_version="18.8.9")
                                    * gates.g18l_doc_size(threshold)[1], 1.15 * threshold)
        with self.assertRaises(ValueError):
            gates.omp_compaction_threshold(130048, omp_version="latest")
        with self.assertRaises(ValueError):
            gates.omp_compaction_threshold(130048, omp_version="18.8.6", model_entry="f12000")

    def test_g18_uses_exact_model_entry_only_on_new_lane(self):
        # Stop at the first real client invocation: inspect the actual gate's settings without a GPU or client.
        for version in ("18.8.6", "18.8.9", "19.0.0", "19.2.1", "19.3.0", "19.4.4"):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as root:
                profile = multi_profile()
                profile.data["omp"]["version"] = version
                layout = Layout(Path(root), profile)
                with patch.object(gates.hostrun, "git_fixture", return_value=Path(root)), \
                     patch.object(gates.hostrun, "run_omp", side_effect=RuntimeError("stop fixture")) as run:
                    with self.assertRaisesRegex(RuntimeError, "stop fixture"):
                        gates.g18(layout, "fixture-key", Path(root))
                settings = run.call_args.kwargs["overrides"]["compaction"]
                if version != "18.8.6":
                    self.assertNotIn("thresholdTokens", settings)
                    self.assertEqual(settings["modelThresholds"], {"strata-local/fixture-model":
                                     {"18.8.9": "f12000", "19.0.0": "f10000", "19.2.1": "f11000",
                                      "19.3.0": "f12000", "19.4.4": "f13000"}[version]})
                else:
                    self.assertEqual(settings["thresholdTokens"], 12000)
                    self.assertNotIn("modelThresholds", settings)


class SlotDaemonCensusTests(unittest.TestCase):
    def test_windows_kill_replacement_requires_exact_parent_lifetime_and_daemon(self):
        binary = Path.cwd() / "omp"
        for parent, born, live_birth, selector, expected in (
            (90, 301, "301", True, True), (89, 301, "301", True, False),
            (90, 199, "199", True, False), (90, 200, "200", True, False),
            (90, 400, "400", True, False), (90, 401, "401", True, False),
            (90, 301, "999", True, False), (90, 301, "301", False, False),
            (90, 301, "301", None, False),
        ):
            with self.subTest(parent=parent, born=born, live=live_birth, selector=selector):
                watch = gates.SlotWatch(binary)
                watch.seen.update({(90, "200"), (91, "250")})
                watch.images.update(watch.seen)
                watch.workers.add((91, "250"))
                events = []
                proc = SimpleNamespace(pid=90, args=[str(binary)], wait=lambda timeout: events.append("wait"))
                def lifetime(child):
                    self.assertIs(child, proc)
                    self.assertEqual(events, ["kill", "wait"])
                    return 200, 400
                with patch.object(gates, "WINDOWS", True), \
                     patch.object(gates, "kill_tree", side_effect=lambda pid: events.append("kill")), \
                     patch.object(gates.procs, "windows_exited_lifetime", create=True, side_effect=lifetime):
                    gates.kill_gate_client(proc, watch)
                # Client and first worker are dead. The accounted table cuts young edges; a fresh
                # raw PPID only identifies the parent when bracketed by the same child FILETIME.
                row = gates.procs.ProcInfo(92, 0, str(born), str(binary))
                raw = gates.procs.ProcInfo(92, parent, str(born), str(binary))
                tables = [gates.procs.ProcessTable({92: row}, set()), gates.procs.ProcessTable({}, set())]
                with patch.object(gates, "WINDOWS", True), patch.object(gates.procs, "table", side_effect=tables), \
                     patch.object(gates.procs, "info", return_value=raw), patch.object(gates.time, "sleep"), \
                     patch.object(gates.procs, "windows_live_creation", create=True, return_value=live_birth), \
                     patch.object(gates, "_slot_worker", return_value=selector):
                    if expected:
                        self.assertEqual(watch.finish(binary.parent)["omp_daemon_survivors"], 0)
                        self.assertIn((92, str(born)), watch.workers)
                    else:
                        with self.assertRaises(RuntimeError):
                            watch.finish(binary.parent)
                        self.assertNotIn((92, str(born)), watch.workers)

    def test_replacing_a_killed_clients_worker_does_not_restart_the_deadline(self):
        watch = gates.SlotWatch(Path.cwd() / "omp")
        watch.killed_clients.append((90, 200, 400))
        worker = gates.procs.ProcInfo(92, 90, "301", str(watch.binary))
        with patch.object(gates, "WINDOWS", True), patch.object(gates.procs, "info", return_value=worker), \
             patch.object(gates.procs, "table", return_value=gates.procs.ProcessTable({92: worker}, set())), \
             patch.object(gates.procs, "windows_live_creation", create=True, return_value=worker.created), \
             patch.object(gates, "_slot_worker", return_value=True), patch.object(gates.time, "sleep"), \
             patch.object(gates.time, "monotonic", side_effect=[0, 1, 10.01]):
            with self.assertRaisesRegex(RuntimeError, "stock idle deadline"):
                watch.finish(watch.binary.parent)

    def test_windows_unidentified_pid_needs_independent_retirement_proof(self):
        worker = 91, "1000000091"
        unreadable = gates.procs.ProcessTable({}, {worker[0]})
        # Independent kernel observations: another FILETIME proves reuse; None proves exit/absence.
        for stamps in (["2000000091"], [None], [worker[1], None], [PermissionError(), None]):
            with self.subTest(stamps=stamps):
                watch = gates.SlotWatch(Path.cwd() / "omp")
                watch.seen.add(worker)
                watch.workers.add(worker)
                with patch.object(gates, "WINDOWS", True), patch.object(gates.procs, "table", return_value=unreadable), \
                     patch.object(gates.procs, "windows_live_creation", create=True, side_effect=stamps) as observe, \
                     patch.object(gates.time, "sleep") as sleep:
                    self.assertEqual(watch.finish(watch.binary.parent)["omp_daemon_survivors"], 0)
                self.assertEqual(observe.call_count, len(stamps))
                self.assertEqual(sleep.call_count, len(stamps) - 1)

    def test_windows_live_unidentified_process_cannot_pass_or_extend_the_deadline(self):
        watch = gates.SlotWatch(Path.cwd() / "omp")
        watch.seen.add((91, "1000000091"))
        watch.workers.add((91, "1000000091"))
        unreadable = gates.procs.ProcessTable({}, {91})
        for stamp in ("1000000091", PermissionError()):
            with self.subTest(stamp=stamp), patch.object(gates, "WINDOWS", True), \
                 patch.object(gates.procs, "table", return_value=unreadable), \
                 patch.object(gates.procs, "windows_live_creation", create=True, side_effect=[stamp, stamp]), \
                 patch.object(gates.time, "monotonic", side_effect=[0, 2.9, 10.1]), patch.object(gates.time, "sleep"):
                with self.assertRaisesRegex(RuntimeError, "deadline"):
                    watch.finish(watch.binary.parent)

    def test_windows_unresolved_pid_cannot_hide_a_readable_foreign_survivor(self):
        watch = gates.SlotWatch(Path.cwd() / "omp")
        foreign = gates.procs.ProcInfo(92, 1, "2000000092", str(watch.binary))
        watch.seen.add((91, "1000000091"))
        with patch.object(gates, "WINDOWS", True), \
             patch.object(gates.procs, "table", return_value=gates.procs.ProcessTable({92: foreign}, {91})), \
             patch.object(gates.procs, "windows_live_creation", create=True, return_value="1000000091"):
            with self.assertRaisesRegex(RuntimeError, "unexpected client tree survivor"):
                watch.finish(watch.binary.parent)

    def test_windows_selector_loses_process_before_toolhelp_drops_its_row(self):
        watch = gates.SlotWatch(Path.cwd() / "omp")
        worker = gates.procs.ProcInfo(91, 1, "1000000091", str(watch.binary))
        watch.seen.add((91, worker.created))
        watch.workers.add((91, worker.created))
        tables = [gates.procs.ProcessTable({91: worker}, set()), gates.procs.ProcessTable({}, {91})]
        with patch.object(gates, "WINDOWS", True), patch.object(gates, "_slot_worker", return_value=None), \
             patch.object(gates.procs, "table", side_effect=tables), patch.object(gates.time, "sleep"), \
             patch.object(gates.procs, "windows_live_creation", create=True, return_value=None):
            self.assertEqual(watch.finish(watch.binary.parent)["omp_daemon_survivors"], 0)

    def test_windows_matching_births_count_toward_the_one_survivor_limit(self):
        watch = gates.SlotWatch(Path.cwd() / "omp")
        worker = gates.procs.ProcInfo(91, 1, "1000000091", str(watch.binary))
        watch.workers.add((91, worker.created))
        watch.seen.update([(91, worker.created), (92, "1000000092")])
        for table in (gates.procs.ProcessTable({91: worker}, {92}), gates.procs.ProcessTable({}, {91, 92})):
            with self.subTest(readable=table.identified), patch.object(gates, "WINDOWS", True), \
                 patch.object(gates, "_slot_worker", return_value=True), patch.object(gates.time, "sleep"), \
                 patch.object(gates.procs, "table", side_effect=[table, gates.procs.ProcessTable({}, set())]), \
                 patch.object(gates.procs, "windows_live_creation", create=True, side_effect=lambda pid: str(10**9 + pid)):
                with self.assertRaisesRegex(RuntimeError, "unexpected client tree survivor"):
                    watch.finish(watch.binary.parent)

        tables = [gates.procs.ProcessTable({91: worker}, set()), gates.procs.ProcessTable({}, {92}),
                  gates.procs.ProcessTable({}, set())]
        with patch.object(gates, "WINDOWS", True), patch.object(gates, "_slot_worker", return_value=True), \
             patch.object(gates.procs, "table", side_effect=tables), patch.object(gates.time, "sleep"), \
             patch.object(gates.procs, "windows_live_creation", create=True, return_value="1000000092"):
            with self.assertRaisesRegex(RuntimeError, "identity changed"):
                watch.finish(watch.binary.parent)

    def test_worker_loopback_is_visible_even_if_no_external_destination_was_seen(self):
        with tempfile.TemporaryDirectory() as root:
            trace = gates.NetTrace(Path(root), "fixture")
            trace.started = True
            events = "".join(f'<Event><Data Name="PID">{pid}</Data><Data Name="daddr">127.0.0.1</Data>'
                             '<Data Name="dport">8080</Data></Event>' for pid in (91, 92, 99))
            trace.etl.with_suffix(".xml").write_text('<Events xmlns="urn:fixture">' + events + "</Events>")
            with patch.object(gates.subprocess, "run"):
                facts = trace.attribute({91, 92}, Path(root) / "raw.json", worker_pids={92})
            self.assertEqual(facts["non_loopback_events"], 0)
            self.assertEqual(facts["events_attributed"], 2)
            self.assertEqual(facts["provider_slot_network_events"], 1)

    def test_only_one_witnessed_offline_worker_can_use_the_idle_deadline(self):
        binary = Path.cwd() / "dedicated-omp"
        def proc(pid, parent, exe=binary):
            return gates.procs.ProcInfo(pid, parent, str(pid), str(exe))
        mine = proc(os.getpid(), 1, "/fixture/python")
        client = proc(90, mine.pid)
        worker = proc(91, client.pid)
        shell = proc(92, client.pid, "/fixture/bash")
        other = proc(93, 1)
        def table(*processes):
            return gates.procs.ProcessTable({p.pid: p for p in processes}, set())
        for remaining, authorized, ok in (([worker], True, True), ([worker], False, False),
                                          ([other], True, False), ([shell], True, False),
                                          ([proc(worker.pid, 1, "/fixture/replaced-image")], True, False),
                                          ([worker, other], True, False)):
            with self.subTest(remaining=remaining, authorized=authorized):
                watch = gates.SlotWatch(binary)
                watch.sample(table(mine, client, worker, shell, other).identified)
                with patch.object(gates.procs, "table", side_effect=[table(*remaining), table(*remaining), table()]), \
                     patch.object(gates, "_slot_worker", return_value=authorized), patch.object(gates.time, "sleep"):
                    if ok:
                        evidence = watch.finish(binary.parent)
                        self.assertEqual(evidence["omp_daemon_survivors"], 0)
                        self.assertTrue(evidence["provider_slot_daemon"]["observed"])
                    else:
                        with self.assertRaises(RuntimeError):
                            watch.finish(binary.parent)

    def test_recognized_daemon_over_deadline_fails(self):
        watch = gates.SlotWatch(Path.cwd() / "omp")
        p = gates.procs.ProcInfo(22, 1, "start", str(watch.binary))
        watch.seen.add((p.pid, p.created))
        watch.workers.add((p.pid, p.created))
        with patch.object(gates.procs, "table", return_value=gates.procs.ProcessTable({p.pid: p}, set())), \
             patch.object(gates, "_slot_worker", return_value=True), \
             patch.object(gates.time, "monotonic", side_effect=[0, 10.1]):
            with self.assertRaisesRegex(RuntimeError, "survived"):
                watch.finish(watch.binary.parent)

    def test_gate_starts_only_after_a_predecessors_worker_retires(self):
        # RTX PRO 6000 main, 2026-11-27: the tracer's unwatched clients left the shared worker in its idle grace,
        # G13's clients joined it, and finish reported a survivor this watch never saw start.
        with tempfile.TemporaryDirectory() as root:
            profile = multi_profile()
            profile.data["omp"]["version"] = "19.2.1"
            layout = Layout(Path(root), profile)
            binary = Path(root) / "omp"
            worker = gates.procs.ProcInfo(91, 1, "1000000091", str(binary))
            busy, idle = gates.procs.ProcessTable({91: worker}, set()), gates.procs.ProcessTable({}, set())
            with patch.object(gates.SlotWatch, "run"), patch.object(gates.time, "sleep") as sleep, \
                 patch.object(gates.procs, "table", side_effect=[busy, busy, idle]) as table:
                with gates.watch_slot(layout, binary):
                    self.assertEqual((table.call_count, sleep.call_count), (3, 2))
            with patch.object(gates.SlotWatch, "run"), patch.object(gates.time, "sleep"), \
                 patch.object(gates.procs, "table", return_value=busy), \
                 patch.object(gates.time, "monotonic", side_effect=[0, 5, 10.01]):
                with self.assertRaisesRegex(RuntimeError, "predecessor's worker outlived"):
                    with gates.watch_slot(layout, binary):
                        self.fail("no gate client may start beside a predecessor's live worker")

    def test_exited_ps_row_is_not_a_live_survivor_but_unknown_live_image_fails(self):
        watch = gates.SlotWatch(Path.cwd() / "omp")
        row = gates.procs.ProcInfo(91, 1, "start", "<defunct>")
        watch.seen.add((row.pid, row.created))
        table = gates.procs.ProcessTable({row.pid: row}, set())
        with patch.object(gates.procs, "table", return_value=table):
            for exited in (True, False):
                with patch.object(gates, "_exited_posix", return_value=exited):
                    if exited:
                        self.assertEqual(watch.finish(watch.binary.parent)["omp_daemon_survivors"], 0)
                    else:
                        with self.assertRaisesRegex(RuntimeError, "survivor image"):
                            watch.finish(watch.binary.parent)


class EngineDeathTests(unittest.TestCase):
    def test_exportable_g15_stop_has_no_native_stderr(self):
        from scripts.publish_run import Scrubber, encoded
        private = "fixture-private-path"
        stopped = "the engine stopped unexpectedly (exit code 1)"
        stop = gates.stop_of({"stop": stopped + ": /" + private})
        self.assertEqual(stopped, stop)
        Scrubber("/other-root", private=(private,)).check(encoded({"mid_generation_kill": {"cut_turn_stop": stop}}))
        self.assertEqual("aborted", gates.stop_of({"stop": "aborted"}))
        self.assertEqual("stock crash-loop stop", gates.public_engine_error("The engine stopped 3 times in "
                         "10 minutes, so it is not started again for now. The last thing it said: " + private))

    def test_restart_and_crash_loop_only_count_in_this_server_generation(self):
        with tempfile.TemporaryDirectory() as root:
            layout = Layout(Path(root), multi_profile())
            layout.logs.mkdir()
            layout.state.mkdir()
            log = layout.logs / "server-fixture.log"
            restart = b"[strata] the engine had stopped (exit code -9); starting it again (a minute or two) ...\n"
            loop = b"[strata] the engine stopped 3 times in 10 minutes (exit code 1); not starting it again for now. The last thing it said: private\n"
            log.write_bytes(restart + loop)
            layout.run_record.write_text(json.dumps({"log": "logs/server-fixture.log", "log_start_offset": log.stat().st_size}))
            current = gates.server_generation(layout)
            self.assertFalse(gates.generation_contains(current, gates.CRASH_LOOP))
            self.assertFalse(gates.generation_contains(current, gates.DEAD_RESTART))
            with log.open("ab") as stream:
                stream.write(restart)
            self.assertTrue(gates.generation_contains(current, gates.DEAD_RESTART))
            self.assertFalse(gates.generation_contains(current, gates.CRASH_LOOP))
            with log.open("ab") as stream:
                stream.write(loop)
            self.assertTrue(gates.generation_contains(current, gates.CRASH_LOOP))
            with patch.object(gates.lifecycle, "start") as start, patch.object(gates.lifecycle, "stop") as stop:
                self.assertFalse(gates.reset_before_engine_kills(layout))  # older pin, same log
                layout.profile.data["strata"]["engine_version"] = "0.1.69"
                self.assertTrue(gates.reset_before_engine_kills(layout))
                os.utime(log, (1, 1))
                self.assertFalse(gates.reset_before_engine_kills(layout))  # even the latest line is stale
                log.touch()
                layout.run_record.write_text(json.dumps({"log": "logs/server-fixture.log", "log_start_offset": log.stat().st_size}))
                self.assertFalse(gates.reset_before_engine_kills(layout))  # different server, same log name
                start.assert_called_once()
                stop.assert_called_once()


class IndexedSamplerTests(unittest.TestCase):
    def sample(self, sampler, text, *, returncode=0):
        with patch.object(gates.subprocess, "run", return_value=SimpleNamespace(stdout=text, returncode=returncode)), \
             patch.object(gates.procs, "memory", return_value={"available": 50000000000}):
            sampler._sample_once()

    def test_reordered_rows_and_simultaneous_sum_not_sum_of_peaks(self):
        sampler = gates.Sampler(multi_profile())
        self.sample(sampler, "0, 00000000:02:00.0, 5\n2, 00000000:01:00.0, 100\n")
        self.sample(sampler, "2, 00000000:01:00.0, 10\n0, 00000000:02:00.0, 200\n")
        peak, samples = sampler.snapshot()
        self.assertEqual(samples, 2)
        self.assertEqual([row["peak_gpu_used_mib"] for row in peak["gpus"]], [100, 200])
        self.assertEqual(peak["gpu_used_mib_sum_peak"], 210)
        self.assertTrue(peak["complete"])
        peak["gpus"][0]["peak_gpu_used_mib"] = 999
        self.assertEqual(sampler.peak["gpus"][0]["peak_gpu_used_mib"], 100)

    def test_missing_wrong_bus_duplicates_and_failed_query_are_unavailable(self):
        sampler = gates.Sampler(multi_profile())
        self.sample(sampler, "0, 00000000:02:00.0, 5\n2, 00000000:03:00.0, 100\n")
        self.sample(sampler, "0, 00000000:02:00.0, 6\n0, 00000000:02:00.0, 7\n")
        self.sample(sampler, "2, 00000000:01:00.0, 100\n", returncode=1)
        peak = sampler.peak
        self.assertFalse(peak["complete"])
        self.assertIsNone(peak["gpu_used_mib_sum_peak"])
        self.assertIsNone(peak["gpus"][0]["peak_gpu_used_mib"])
        self.assertEqual(peak["gpus"][0]["unavailable_samples"], 3)
        self.assertEqual(peak["gpus"][1]["samples"], 1)
        self.assertEqual(peak["gpus"][1]["unavailable_samples"], 2)

    def test_bus_identity_normalizes_four_and_eight_digit_domains_and_case(self):
        profile = multi_profile()
        profile.data["host"]["gpus"][0]["pci_bus_id"] = "00000000:0a:00.0"
        profile.data["host"]["gpus"][1]["pci_bus_id"] = "00000000:0b:00.0"
        sampler = gates.Sampler(profile)
        self.sample(sampler, "0, 0000:0B:00.0, 5\n2, 00000000:0A:00.0, 100\n")
        self.sample(sampler, "2, 0000:0A:00.0, 10\n0, 00000000:0B:00.0, 200\n")
        peak = sampler.peak
        self.assertTrue(peak["complete"])
        self.assertEqual(peak["gpu_used_mib_sum_peak"], 210)
        self.assertEqual([row["samples"] for row in peak["gpus"]], [2, 2])
        self.assertEqual([row["unavailable_samples"] for row in peak["gpus"]], [0, 0])

    def test_incomplete_shutdown_and_ram_are_reported(self):
        sampler = gates.Sampler(multi_profile())
        self.sample(sampler, "0, 00000000:02:00.0, 5\n2, 00000000:01:00.0, 100\n")
        sampler._stop.set()
        with patch.object(sampler._t, "is_alive", return_value=True):
            self.assertIn("sampler_shutdown", sampler.peak["missing"])
        with patch.object(gates.subprocess, "run", side_effect=OSError), \
             patch.object(gates.procs, "memory", return_value={"available": None}):
            sampler._sample_once()
        self.assertIn("available_ram", sampler.peak["missing"])

    def test_single_card_shape_uses_selected_index(self):
        profile = multi_profile()
        card = profile.data["host"].pop("gpus")[0]
        profile.data["host"].update({key: value for key, value in card.items() if key not in ("arch", "pci_bus_id")})
        sampler = gates.Sampler(profile)
        self.sample(sampler, "0, 00000000:02:00.0, 999\n2, 00000000:01:00.0, 123\n")
        self.assertEqual(sampler.peak, {"gpu_used_mib": 123, "min_available_ram_bytes": 50000000000})

    def test_context_manager_joins_before_final_snapshot(self):
        sampled = threading.Event()

        def memory():
            sampled.set()
            return {"available": 12345}

        with patch.object(gates.subprocess, "run", return_value=SimpleNamespace(returncode=0,
                stdout="0, 00000000:02:00.0, 5\n2, 00000000:01:00.0, 100\n")), \
             patch.object(gates.procs, "memory", side_effect=memory):
            with gates.Sampler(multi_profile(), period=0.01) as sampler:
                self.assertTrue(sampled.wait(2))
            self.assertFalse(sampler._t.is_alive())
            self.assertTrue(sampler.peak["complete"])


class MultiCardGateTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.profile = multi_profile()
        self.layout = Layout(self.root, self.profile)
        self.layout.state.mkdir()
        self.layout.install_record.write_text(json.dumps({"runtime_identity_sha256": "a" * 64}))
        self.status = dict(state="healthy", gpu_stage_order=stage_order(self.profile))
        self.enterContext(patch.object(gates.lifecycle, "status", return_value=self.status))
        self.enterContext(patch.object(gates, "server_tree", return_value=[]))

    def test_g10_complete_record_and_each_missing_condition(self):
        rows = observations(self.profile)
        with patch.object(gates.lifecycle, "card_observations", return_value=rows):
            record = gates.g10_gpu_record(self.layout, {123})
        self.assertTrue(record["complete"])
        self.assertEqual([row["gpu_index"] for row in record["cards"]], [2, 0])
        self.assertEqual(record["runtime_identity_sha256"], "a" * 64)
        for change in (dict(memory_used_mib=None), dict(owned_count=0), dict(foreign_compute_count=1),
                       dict(graphics_client_count=1), dict(pci_bus_id="00000000:03:00.0"), dict(problems=["missing"])):
            with self.subTest(change=change):
                bad = copy.deepcopy(rows)
                bad[0].update(change)
                with patch.object(gates.lifecycle, "card_observations", return_value=bad):
                    self.assertFalse(gates.g10_gpu_record(self.layout, {123})["complete"])
        self.status["gpu_stage_order"]["complete"] = False
        with patch.object(gates.lifecycle, "card_observations", return_value=rows):
            self.assertFalse(gates.g10_gpu_record(self.layout, {123})["complete"])

    def test_g20_record_requires_release_restart_and_complete_observations(self):
        before, stopped = observations(self.profile), observations(self.profile, owned=0, used=400)
        record = gates.g20_gpu_record(self.layout, before, stopped, before)
        self.assertTrue(record["complete"])
        self.assertTrue(all(row["released"] and row["restarted_owned"] for row in record["cards"]))
        for index, change in ((1, dict(memory_used_mib=4096)), (0, dict(memory_used_mib=1500)),
                              (1, dict(memory_used_mib=None)), (1, dict(owned_count=1)),
                              (1, dict(foreign_compute_count=1))):
            bad = copy.deepcopy(stopped)
            bad[index].update(change)
            self.assertFalse(gates.g20_gpu_record(self.layout, before, bad, before)["complete"])
        desktop = copy.deepcopy(stopped)
        desktop[1].update(memory_used_mib=3115)  # a signed-in desktop on the display card is still a release
        self.assertTrue(gates.g20_gpu_record(self.layout, before, desktop, before)["complete"])
        self.assertFalse(gates.g20_gpu_record(self.layout, before, stopped, stopped)["complete"])

    def test_g10_gate_binds_all_card_record_and_pass(self):
        memory = {key: 1024**3 for key in ("total", "available", "commit_limit", "commit_available")}
        proc = SimpleNamespace(pid=123, exe="strata.exe")
        for owned, expected in ((1, True), (0, False)):
            with self.subTest(owned=owned), \
                 patch.object(gates.lifecycle, "doctor", return_value={"ok": True}), \
                 patch.object(gates.lifecycle, "runtime_checks", return_value={"ready": True, "problems": []}), \
                 patch.object(gates, "server_tree", return_value=[proc]), \
                 patch.object(gates, "port_listeners", return_value=[("127.0.0.1:18090", 123)]), \
                 patch.object(gates.procs, "memory", return_value=memory), \
                 patch.object(gates.lifecycle, "card_observations", return_value=observations(self.profile, owned=owned)):
                result = gates.g10(self.layout, "fixture-key", self.root, False)
            self.assertEqual(result["pass_observed"], expected)
            self.assertNotIn("gpu", result)
            self.assertEqual(len(result["gpu_qualification"]["cards"]), 2)

    def test_listener_rows_ignore_the_row_state_and_other_ports(self):
        # Windows 11 build 26300.9818 (the 2026-10 preview update) reports a serving listener's state as FIN_WAIT1 in
        # the listener table and netstat then drops it (RTX 5090 host, 2026-10-30); only port and owner matter.
        def row(state, address, port, pid):
            raw = struct.unpack("<I", socket.inet_aton(address))[0]
            return struct.pack("<6I", state, raw, socket.htons(port), 0, 0, pid)
        table = struct.pack("<I", 3) + row(6, "127.0.0.1", 18090, 123) + row(0, "0.0.0.0", 18090, 999) \
            + row(2, "127.0.0.1", 18091, 5)
        self.assertEqual([("127.0.0.1:18090", 123), ("0.0.0.0:18090", 999)], gates.listener_rows(table, 18090))
        self.assertEqual([], gates.listener_rows(struct.pack("<I", 0), 18090))

    def test_g10_listener_must_be_owned_and_loopback_only(self):
        memory = {key: 1024**3 for key in ("total", "available", "commit_limit", "commit_available")}
        proc = SimpleNamespace(pid=123, exe="strata.exe")
        own = ("127.0.0.1:18090", 123)
        for listeners, expected in (([own], True), ([], False), ([own, ("127.0.0.1:18090", 999)], False),
                                    ([("0.0.0.0:18090", 123)], False)):
            with self.subTest(listeners=listeners), \
                 patch.object(gates.lifecycle, "doctor", return_value={"ok": True}), \
                 patch.object(gates.lifecycle, "runtime_checks", return_value={"ready": True, "problems": []}), \
                 patch.object(gates, "server_tree", return_value=[proc]), \
                 patch.object(gates, "port_listeners", return_value=listeners), \
                 patch.object(gates.procs, "memory", return_value=memory), \
                 patch.object(gates.lifecycle, "card_observations", return_value=observations(self.profile)):
                result = gates.g10(self.layout, "fixture-key", self.root, False)
            self.assertEqual(result["pass_observed"], expected)

    def test_user_omp_dir_baseline_is_the_run_start_on_a_shared_host(self):
        # 2026-11-03, pair host: another tenant's stock OMP wrote the user's ~/.omp between our exclusive holds,
        # after the root was created and before the requalify run began. Only writes after the baseline count.
        home = self.root / "user-home"
        log = home / ".omp" / "logs" / "omp.log"
        log.parent.mkdir(parents=True)
        log.write_text("other tenant\n", encoding="utf-8")
        written = log.stat().st_mtime
        with patch.dict(gates.os.environ, {"USERPROFILE": str(home), "APPDATA": str(home / "AppData")}), \
             patch.object(gates.subprocess, "run", return_value=SimpleNamespace(stdout="")):
            later = gates.host_state(self.layout, written + 60, "requalify run start")
            earlier = gates.host_state(self.layout, written - 60, "requalify run start")
        self.assertTrue(later["user_omp_dir_untouched_since_baseline"])
        self.assertFalse(earlier["user_omp_dir_untouched_since_baseline"])
        self.assertEqual("requalify run start", later["user_omp_baseline"]["source"])

    def test_g20_pass_observed_includes_gpu_facts(self):
        state = dict(stock_strata_appdata_absent=True, user_omp_dir_untouched_since_baseline=True)
        smoke = SimpleNamespace(exit_code=0, final_text=lambda: "nonce")
        for stop_used, expected in ((400, True), (2000, False)):
            with self.subTest(stop_used=stop_used), \
                 patch.object(gates, "host_state", return_value=state), \
                 patch.object(gates.lifecycle, "status", side_effect=[self.status, {"state": "stopped"}, self.status, self.status]), \
                 patch.object(gates.lifecycle, "stop", side_effect=[{"stopped": True}, {"state": "stopped"}]), \
                 patch.object(gates.lifecycle, "start", side_effect=[{"ready_s": 1, "engine_found": True}, gates.lifecycle.LifecycleError("owned")]), \
                 patch.object(gates.lifecycle, "port_in_use", return_value=False), \
                 patch.object(gates.lifecycle, "card_observations", side_effect=[observations(self.profile), observations(self.profile, owned=0, used=stop_used), observations(self.profile)]), \
                 patch.object(gates, "nonce_fixture", return_value=(self.root, "nonce")), \
                 patch.object(gates.hostrun, "run_omp", return_value=smoke):
                result = gates.g20(self.layout, "fixture-key", self.root, ["fixture-tool"])
            self.assertEqual(result["pass_observed"], expected)
            self.assertEqual(result["gpu_qualification"]["complete"], expected)
            self.assertNotIn("gpu_after_stop", result)

    def test_g21_aggregates_only_matching_runtime_and_keeps_failed_samples(self):
        first = sampled_result(self.profile)
        second = sampled_result(self.profile, peaks=(20000, 22000), total=41000)
        unrelated = sampled_result(self.profile, peaks=(24000, 24000), total=48000)
        unrelated["runtime_identity_sha256"] = "b" * 64
        with patch.object(gates.lifecycle, "card_observations", return_value=observations(self.profile)):
            record = gates.g21_gpu_record(self.layout, [first, second, unrelated])
        self.assertTrue(record["complete"])
        self.assertEqual([card["peak_used_mib"] for card in record["cards"]], [21000, 22000])
        self.assertEqual([card["samples"] for card in record["cards"]], [4, 4])
        self.assertEqual(record["gpu_used_mib_sum_peak"], 41000)
        self.assertEqual(record["min_available_ram_mib"] * 1024**2, 64000 * 1024**2 + 1)
        self.assertIsNone(record["stage_order"])

    def test_g21_missing_samples_and_scalar_evidence_never_fill_cards(self):
        missing = sampled_result(self.profile)
        missing["resources"]["gpus"][1].update(samples=1, unavailable_samples=1)
        missing["resources"]["complete"] = False
        scalar = sampled_result(self.profile)
        scalar["resources"] = {"gpu_used_mib": 99999, "min_available_ram_bytes": 1}
        for rows in ([missing], [scalar], []):
            with self.subTest(rows=rows), patch.object(gates.lifecycle, "card_observations", return_value=observations(self.profile)):
                record = gates.g21_gpu_record(self.layout, rows)
            self.assertFalse(record["complete"])
            self.assertTrue(record["missing"])
        with patch.object(gates.lifecycle, "card_observations", return_value=observations(self.profile)):
            record = gates.g21_gpu_record(self.layout, [scalar])
        self.assertIsNone(record["cards"][0]["peak_used_mib"])
        self.assertIsNone(record["gpu_used_mib_sum_peak"])

    def test_g21_gate_retains_failure_and_induced_engine_events(self):
        evidence = self.root / "evidence" / "g17-fixture"
        evidence.mkdir(parents=True)
        evidence.joinpath("result.json").write_text(json.dumps(sampled_result(self.profile)))
        self.layout.logs.mkdir()
        self.layout.logs.joinpath("server-fixture.log").write_text("the engine stopped unexpectedly\n(error, cancel=False)\n")
        with patch.object(gates.lifecycle, "card_observations", return_value=observations(self.profile)), \
             patch.object(gates, "tree_memory", return_value=[]):
            result = gates.g21(self.layout, "fixture-key", self.root)
        self.assertIsNone(result["pass_observed"])
        self.assertTrue(result["gpu_qualification"]["complete"])
        self.assertFalse(result["gate_results"][0]["pass_observed"])
        self.assertEqual(result["engine_events"]["stopped_mid_request"], 1)
        self.assertEqual(result["engine_events"]["requests_ended_error"], 1)

    def test_g21_malformed_results_prevent_complete_resource_evidence(self):
        evidence = self.root / "evidence"
        good = evidence / "g17-fixture" / "result.json"
        good.parent.mkdir(parents=True)
        good.write_text(json.dumps(sampled_result(self.profile)))
        bad = evidence / "unexported-attempt" / "result.json"
        bad.parent.mkdir()
        for content in (b"{", b"\xff", b"[]", b"null"):
            with self.subTest(content=content):
                bad.write_bytes(content)
                with patch.object(gates.lifecycle, "card_observations", return_value=observations(self.profile)), \
                     patch.object(gates, "tree_memory", return_value=[]):
                    result = gates.g21(self.layout, "fixture-key", self.root)
                record = result["gpu_qualification"]
                self.assertFalse(record["complete"])
                self.assertEqual(record["missing"], ["result_unavailable"])
                self.assertEqual(record["gpu_used_mib_sum_peak"], 40000)
                self.assertNotIn(bad.parent.name, json.dumps(result))

    def test_g21_unreadable_result_prevents_complete_resource_evidence(self):
        evidence = self.root / "evidence"
        good = evidence / "g17-fixture" / "result.json"
        good.parent.mkdir(parents=True)
        good.write_text(json.dumps(sampled_result(self.profile)))
        unreadable = evidence / "unexported-attempt" / "result.json"
        unreadable.parent.mkdir()
        unreadable.write_text("{}")
        read_text = Path.read_text

        def read_result(path, *args, **kwargs):
            if path == unreadable:
                raise PermissionError("unreadable fixture")
            return read_text(path, *args, **kwargs)

        with patch.object(Path, "read_text", autospec=True, side_effect=read_result), \
             patch.object(gates.lifecycle, "card_observations", return_value=observations(self.profile)), \
             patch.object(gates, "tree_memory", return_value=[]):
            result = gates.g21(self.layout, "fixture-key", self.root)
        self.assertFalse(result["gpu_qualification"]["complete"])
        self.assertEqual(result["gpu_qualification"]["missing"], ["result_unavailable"])
        self.assertNotIn(unreadable.parent.name, json.dumps(result))

    def test_single_card_g21_still_skips_malformed_json_and_raises_unreadable(self):
        card = self.profile.data["host"].pop("gpus")[0]
        self.profile.data["host"].update({key: value for key, value in card.items() if key not in ("arch", "pci_bus_id")})
        bad = self.root / "evidence" / "malformed-fixture" / "result.json"
        bad.parent.mkdir(parents=True)
        bad.write_text("{")
        with patch.object(gates, "tree_memory", return_value=[]):
            result = gates.g21(self.layout, "fixture-key", self.root)
        self.assertEqual(result["gate_results"], [])
        self.assertNotIn("gpu_qualification", result)
        with patch.object(Path, "read_text", side_effect=PermissionError("unreadable fixture")):
            with self.assertRaises(PermissionError):
                gates.g21(self.layout, "fixture-key", self.root)


class HostObservationTests(unittest.TestCase):
    PROFILES = Path(__file__).resolve().parents[2] / "profiles"

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def claim(self, profile_id, metrics=None):
        layout = Layout(self.root, load(self.PROFILES / f"{profile_id}.json"))
        with patch.object(gates, "http", return_value=(200, metrics)) as http:
            return (*gates.conversation_claim(layout, "fixture-key"), http.call_count)

    def slotted_qwen4(self):
        profile = load(self.PROFILES / "win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4.json")
        profile.data["strata"].update(tag="v0.2.28", engine_version="0.1.75.1")
        profile.data["strata"]["setup_args"].update(parallel=4, context=1_048_576)
        profile.data["omp"].update(version="19.4.5", context_window=1_048_576)
        return Layout(self.root, profile)

    def test_g14_counts_q4_lite_decoding_slots_and_an_outside_waiter(self):
        # Stock v0.2.28 server.py's INFO batch_slots -> self.batch -> metrics live/slots_view.
        layout = self.slotted_qwen4()
        slots = [{"slot": n, "state": "decoding", "prompt_tokens": 8192, "prompt_read": None,
                  "generated": 40 + n, "elapsed_s": 2.0, "tok_s": 20.0} for n in range(4)]
        live = {"state": "generating", "parallel": 4, "running": 5, "queued": 0, "slots": slots,
                "outside_slots": 1, "waiting": 1, "admitting": 0, "prompt_tokens": 32, "max_tokens": 32,
                "generated": 0}
        metrics = {"engine": {"engine": "strata-q4-lite-serve-0", "batch_slots": 4}, "live": live}
        with patch.object(gates.lifecycle, "read_key", return_value="fixture-key"), \
                patch.object(gates, "http", return_value=(200, metrics)):
            observation = gates.status_json(layout)
        self.assertEqual(observation, {"busy": True, "generated": 166, "decoding": 4, "running": 5, "queued": 1,
                                       "prompt_tokens": 32, "max_tokens": 32})

    def test_g19_slotted_qwen4_checks_session_isolation_not_parking(self):
        layout = self.slotted_qwen4()
        original = self.root / "original.jsonl"
        original.write_text("CW-AABBCCDD", encoding="utf-8")

        def nonce_fixture(_layout, tag):
            work = self.root / tag
            work.mkdir()
            return work, f"nonce-{tag}"

        def omp_turn(_layout, _prompt, *, cwd, **_kwargs):
            return SimpleNamespace(exit_code=0, final_text=lambda: f"NONCE: nonce-{cwd.name}")

        with patch.object(Profile, "keeps_conversations", new_callable=PropertyMock, return_value=False), \
                patch.object(gates, "nonce_fixture", nonce_fixture), \
                patch.object(gates, "kept_conversation", side_effect=AssertionError("unclaimed parking probe")), \
                patch.object(gates, "session_for", return_value=original), \
                patch.object(gates, "assistant_usages", return_value=[]), \
                patch.object(gates, "close_rpc_client"), \
                patch.object(gates.secrets, "token_hex", return_value="aabbccdd"), \
                patch.object(gates.hostrun, "run_omp", side_effect=omp_turn), \
                patch("omp_strata.rpc.RpcOmp") as rpc:
            rpc.return_value.state.side_effect = [{"session_file": str(original)}, {"session_file": "branch.jsonl"}]
            rpc.return_value.prompt.side_effect = [{"answer": "nonce-g19c"}, {"stop": "stop"},
                                                  {"answer": "NONCE: nonce-g19c; CODEWORD: NONE"}]
            rpc.return_value.branch_points.return_value = [{"text": "CW-AABBCCDD", "entryId": "entry"}]
            rpc.return_value.branch.return_value = {"cancelled": False}
            self.assertEqual(gates.conversation_claim(layout, "fixture-key"), (False, None))
            result = gates.g19(layout, "fixture-key", self.root)
        self.assertTrue(result["interleave"]["first_turns_concurrent"])
        self.assertTrue(result["pass_observed"])
        self.assertIsNone(result["kept_conversation"])

    def test_g19_claims_pinned_keeping_or_engine_0148s_reported_cache(self):
        # Strata #3493: 0.1.48 sizes its cache from the RAM free after load; a 262K RTX 5090 start left it off.
        on, off = {"enabled": True, "budget_mib": 1280}, {"enabled": False, "budget_mib": 0}
        automatic = "win11-rtx5090-coder-iq1m-262k-strata0.2.3-omp18.12.6"
        self.assertEqual((True, None, 0), self.claim("win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.3-omp18.12.6"))
        self.assertEqual((False, None, 0), self.claim("win11-rtx5090-coder-iq1m-262k-strata0.2.1-omp18.10.1"))
        self.assertEqual((True, on, 1), self.claim(automatic, {"conversation_cache": on}))
        self.assertEqual((False, off, 1), self.claim(automatic, {"conversation_cache": off}))
        for unreported in (None, {}, {"conversation_cache": None}):  # no report: the reuse probe still runs
            with self.subTest(metrics=unreported):
                self.assertEqual((True, None, 1), self.claim(automatic, unreported))

    def test_g20_compares_scheduled_task_settings_not_their_runs(self):
        layout = Layout(self.root, load(self.PROFILES / "win11-rtx5090-coder-iq1m-131k-strata0.2.3-omp18.12.6.json"))

        def tasks(listing):
            with patch.dict(gates.os.environ, {"USERPROFILE": str(self.root), "APPDATA": str(self.root)}), \
                    patch.object(gates.subprocess, "run", return_value=SimpleNamespace(stdout=listing)):
                return gates.host_state(layout, 0.0, "root created")["scheduled_task_states"]

        before = tasks("OMP-A=Ready\nOMP-B=Running\nOMP-C=Disabled\n")
        self.assertEqual(before, tasks("OMP-A=Running\nOMP-B=Queued\nOMP-C=Disabled\n"))
        for changed in ("OMP-A=Ready\nOMP-B=Disabled\nOMP-C=Disabled\n", "OMP-A=Ready\nOMP-C=Disabled\n",
                        "OMP-A=Ready\nOMP-B=Ready\nOMP-C=Ready\n", "OMP-A=Ready\nOMP-B=Ready\nOMP-C=Disabled\nOMP-D=Ready\n"):
            with self.subTest(changed=changed):
                self.assertNotEqual(before, tasks(changed))

    def test_g10_headless_card_is_exclusive_with_only_the_windows_logon_screen(self):
        # RTX 5090 host, 2026-12-05: nobody signed in, the logon screen's LogonUI.exe and dwm.exe were C+G clients of
        # the headless card and G10 failed on exclusivity while every other gate passed.
        layout = Layout(self.root, load(self.PROFILES / "win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.27-omp19.4.4.json"))
        layout.state.mkdir()
        layout.install_record.write_text(json.dumps({"runtime_identity_sha256": "a" * 64}))
        memory = {key: 1024**3 for key in ("total", "available", "commit_limit", "commit_available")}
        port = layout.profile.data["server"]["port"]
        processes = [{"pid": 123, "type": "C"}, {"pid": 2800, "type": "C+G"}, {"pid": 2808, "type": "C+G"}]
        for extra, logon, exclusive in (([], 2, True), ([{"pid": 77, "type": "C+G"}], 2, False), ([], 0, False)):
            gpu = {"available": True, "name": "NVIDIA GeForce RTX 5090", "memory_total_mib": 32607,
                   "memory_used_mib": 30186, "driver": "621.47", "processes": processes + extra,
                   "logon_screen_apps": logon}
            with self.subTest(extra=extra, logon=logon), \
                 patch.object(gates.lifecycle, "doctor", return_value={"ok": True}), \
                 patch.object(gates.lifecycle, "status", return_value={"state": "healthy"}), \
                 patch.object(gates.lifecycle, "runtime_checks", return_value={"ready": True, "problems": []}), \
                 patch.object(gates.lifecycle, "gpu_facts", return_value=gpu), \
                 patch.object(gates, "server_tree", return_value=[SimpleNamespace(pid=123, exe="strata.exe")]), \
                 patch.object(gates, "port_listeners", return_value=[(f"127.0.0.1:{port}", 123)]), \
                 patch.object(gates.procs, "memory", return_value=memory):
                result = gates.g10(layout, "fixture-key", self.root, False)
            self.assertEqual((exclusive, exclusive), (result["gpu_exclusive"], result["pass_observed"]))
            self.assertEqual((2 + len(extra), logon), (result["gpu_display_clients"], result["gpu_logon_screen_clients"]))

    def test_g19_requires_the_start_fact_and_does_not_waive_a_server_sized_cache(self):
        profile = load(self.PROFILES / "win11-rtx5090-coder-iq1m-131k-strata0.2.3-omp18.12.6.json")
        profile.data["strata"]["engine_version"] = "0.1.69"
        layout = Layout(self.root, profile)
        layout.state.mkdir()
        layout.run_record.write_text("{}")
        with self.assertRaisesRegex(RuntimeError, "stock start"):
            gates.conversation_claim(layout, "fixture")
        for source, mib, expected in (("auto", 10240, True), ("profile", 8192, True), ("profile", 0, False),
                                      ("engine", None, False)):
            fact = {"source": source, "mib": mib}
            layout.run_record.write_text(json.dumps({"stock_start": {"conversation_cache": fact}}))
            with patch.object(gates, "http", return_value=(200, {"conversation_cache": {"enabled": False}})):
                claim, reported = gates.conversation_claim(layout, "fixture")
                self.assertIs(claim, expected)
                self.assertEqual(reported["source"], source)


if __name__ == "__main__":
    unittest.main()
