"""The OpenUncensored Qwen4 GGUF lane on the q4_lite component's `strata` program; no CUDA or model download needed."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from omp_strata import install, lifecycle, qwen4, qwen4_gguf
from omp_strata.common import IntegrityError, read_json
from omp_strata.layout import Layout
from omp_strata.profile import engine_env_groups, load, runtime_build_labels, validate
from scripts import perf_probe, upstream_watch, verify_release
from tests.candidate import REPO

PID = "win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-strata0.2.28-omp19.4.5"
PROFILE = REPO / "profiles" / f"{PID}.json"
ROUTE = REPO / "routes" / f"client-{PID.removeprefix('win11-')}.json"
TUNED = REPO / "profiles" / f"{PID.replace('-slots4-', '-slots4-pa32k-topk-2pass-')}.json"


def layout_at(root):
    return Layout(Path(root).resolve(), load(PROFILE))


class Admission(unittest.TestCase):
    def test_profile_binds_the_publisher_files_engine_slots_and_drafter(self):
        profile = load(PROFILE)
        s = profile.data["strata"]
        self.assertTrue(qwen4.is_pinned(profile.data) and qwen4.is_gguf(profile.data))
        self.assertEqual(qwen4.program(profile.data), "strata.exe")
        self.assertEqual((s["setup_args"]["context"], s["setup_args"]["parallel"], s["drafting"]), (1048576, 4, "mtp"))
        self.assertEqual(s["model_name"], "qwen4-35b-a3b-openuncensored-q8_0")
        self.assertEqual(profile.data["model"]["repository"], "OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF")
        self.assertEqual({(f["path"], f["sha256"]) for f in profile.data["model"]["files"]}, {
            ("Qwen4-35B-A3B-Uncensored-Q8_0.gguf", "5bfd1e957ebb901c1737ba6253f1fa1aa4bf1047355a06c4903d48028eb3580f"),
            ("mtp-Qwen4-35B-A3B-Uncensored-Q8_0.gguf", "44d2cfd56bbfc06edadb1252c1cac610a91fd341d169e42ee2e3b831b3d599c3")})
        self.assertEqual(runtime_build_labels(s), {"Strata 0.1.75.1"})
        self.assertEqual(profile.data["omp"]["context_window"], 1048576)
        self.assertFalse(profile.keeps_conversations or profile.parks_automatically or profile.stock_start_defaults)
        for manifest in (REPO / "releases" / PID / "manifest.json", REPO / "releases" / ROUTE.stem / "manifest.json"):
            self.assertEqual(verify_release.verify(manifest)["errors"], [])
        route = read_json(ROUTE)
        self.assertEqual(route["members"], [{"label": "rtxpro6000-win-a", "local_port": 18192, "server_profile": PID,
                                             "server_fingerprint": profile.fingerprint}])

    def test_reject_other_card_context_slots_drafter_identity_and_files(self):
        for change in (
                lambda p: p["strata"]["setup_args"].update(model="UD-Q8_K_XL"),
                lambda p: p["strata"]["setup_args"].update(context=524288),
                lambda p: p["strata"]["setup_args"].update(parallel=0),
                lambda p: p["strata"]["setup_args"].update(parallel=9),
                lambda p: p["strata"]["setup_args"].update(mtp="auto"),
                lambda p: p["strata"].update(drafting="off"),
                lambda p: p["strata"].update(model_name="qwen4-35b-a3b-ud-q8_k_xl"),
                lambda p: p["strata"].update(engine_env={"STRATA_SM120_PERF": "0"}),
                lambda p: p["strata"].update(tag="v0.2.27"),
                lambda p: p["host"].update(gpu_model="NVIDIA GeForce RTX 5090"),
                lambda p: p["host"].update(display_attached=False),
                lambda p: p["model"].update(revision="main"),
                lambda p: p["model"]["files"][0].update(sha256="a" * 64),
                lambda p: p["model"]["files"].pop()):
            data = read_json(PROFILE)
            change(data)
            with self.subTest(change=change):
                self.assertTrue(validate(data))

    def test_gguf_reviews_extend_the_stock_qwen4_reviews(self):
        stock = upstream_watch.qwen4_source_reviews("v0.2.28")
        gguf = upstream_watch.qwen4_source_reviews("v0.2.28", gguf=True)
        self.assertLess(set(stock), set(gguf))
        self.assertTrue({"tools/qwen4_split_gguf.py", "tools/iq_pack.py", "tools/qwen4_mtp_rt.py",
                         "strata_control/drafting.py"} <= set(gguf))
        with self.assertRaises(upstream_watch.Incomplete):
            upstream_watch.qwen4_source_reviews("v0.2.27", gguf=True)


def small_pins():
    """The pin tables with tiny payloads: (path relative to the layout part, payload)."""
    payloads = {"trunk": b"trunk", "profile": b"STRP", "mtp": {n: n.encode() for n in qwen4_gguf.MTP_RT_PINS},
                "pack": {n: n.encode() for n in qwen4_gguf.BUILDS["OpenUncensored-Q8_0"].pack}}
    pin = lambda b: (len(b), hashlib.sha256(b).hexdigest())
    build = qwen4_gguf.BUILDS["OpenUncensored-Q8_0"]
    fake = qwen4_gguf.Build(build.quant, build.label, build.source, pin(payloads["trunk"]),
                            {n: pin(b) for n, b in payloads["pack"].items()}, build.compat_bf16)
    return payloads, {"OpenUncensored-Q8_0": fake}, {n: pin(b) for n, b in payloads["mtp"].items()}, pin(payloads["profile"])


class Prepared(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.layout = layout_at(tmp.name)
        self.payloads, builds, mtp, profile = small_pins()
        for target, value in ((qwen4_gguf, ("BUILDS", builds)), (qwen4_gguf, ("MTP_RT_PINS", mtp)),
                              (qwen4_gguf, ("PROFILE_PIN", profile)), (qwen4_gguf, ("PROOF_MIN_BYTES", 6))):
            patcher = patch.object(target, value[0], value[1])
            patcher.start()
            self.addCleanup(patcher.stop)
        self.calls = []

    def fake_run(self, argv, **kwargs):
        tool = Path(argv[2]).name
        self.calls.append(tool)
        out = Path(argv[argv.index("--out") + 1])
        if tool == "qwen4_split_gguf.py":
            out.write_bytes(self.payloads["trunk"])
        elif tool == "iq_pack.py":
            for name, data in self.payloads["pack"].items():
                (out / name).parent.mkdir(parents=True, exist_ok=True)
                (out / name).write_bytes(data)
            (out / qwen4_gguf.COMPAT_BF16).write_text(json.dumps(
                {"source": argv[argv.index("--gguf") + 1], "rounding": "nearest-even",
                 "tensors": [{"name": n, "source_type": t, "bytes": b}
                             for n, t, b in qwen4_gguf.BUILDS["OpenUncensored-Q8_0"].compat_bf16]}))
        elif tool == "qwen4_mtp_rt.py":
            self.assertEqual(argv[-2:], ["--experts", "native"])
            out.mkdir(parents=True)
            for name, data in self.payloads["mtp"].items():
                (out / name).write_bytes(data)

    def fake_snippet(self, layout, snippet, *argv, **kwargs):
        if snippet is qwen4_gguf.WRITE_CONFIG:
            self.calls.append("config")
            cfg = expected_config(layout)
            del cfg["drafting"], cfg["undeclared_tool_calls"], cfg["parallel"]   # added by install.apply_server_choices
            Path(argv[0]).parent.mkdir(parents=True, exist_ok=True)
            Path(argv[0]).write_text(json.dumps(cfg))
        else:
            self.calls.append("profile")
            Path(argv[0]).write_bytes(self.payloads["profile"])

    def prepare(self):
        with patch.object(install, "_run_stock_snippet", self.fake_snippet):
            qwen4_gguf.prepare(self.layout, run=self.fake_run, env={}, log=lambda _: None)

    def test_install_runs_each_stock_step_once_and_refuses_drift(self):
        self.prepare()
        self.assertEqual(self.calls, ["qwen4_split_gguf.py", "iq_pack.py", "qwen4_mtp_rt.py", "profile", "config"])
        qwen4_gguf.verify_prepared(self.layout, log=lambda _: None)
        self.calls.clear()
        self.prepare()                                   # an installed root: only the config is written again
        self.assertEqual(self.calls, ["config"])
        pack = qwen4_gguf.pack_dir(self.layout)
        (pack / "index.txt").write_bytes(b"changed")    # a changed pack file makes the pack step run again
        self.calls.clear()
        self.prepare()
        self.assertEqual(self.calls, ["iq_pack.py", "config"])
        for tamper, message in ((lambda: (pack / "tokenizer/extra.json").write_text("{}"), "unexpected or missing"),
                                (lambda: (pack / qwen4_gguf.COMPAT_BF16).write_text(json.dumps({"source": "elsewhere"})),
                                 "rounding record"),
                                (lambda: (qwen4_gguf.mtp_rt_dir(self.layout) / "experts.txt").write_bytes(b"x"),
                                 "1 bytes, expected"),
                                (lambda: qwen4_gguf.profile_path(self.layout).write_bytes(b"XXXX"),   # same size
                                 "pinned preparation")):
            self.prepare()
            tamper()
            with self.subTest(message=message), self.assertRaisesRegex(IntegrityError, message):
                qwen4_gguf.verify_prepared(self.layout, log=lambda _: None)

    def test_prepared_identity_is_root_independent(self):
        self.prepare()
        self.layout.strata.mkdir(parents=True, exist_ok=True)
        cfg = expected_config(self.layout)
        self.layout.strata_config.write_text(json.dumps(cfg))
        install.freeze_shared_settings(self.layout)
        for f in self.layout.profile.data["model"]["files"]:
            self.layout.model_file(f).parent.mkdir(parents=True, exist_ok=True)
        with patch.object(install, "runtime_sources", return_value=()), \
                patch.object(install, "_hash_tree", wraps=install._hash_tree) as tree:
            ident = install.runtime_identity(self.layout, cfg)
        self.assertNotIn(qwen4_gguf.COMPAT_BF16, {Path(k).name for k in ident["files"]})
        self.assertIn(qwen4_gguf.trunk_path(self.layout).relative_to(self.layout.root).as_posix(), ident["files"])
        self.assertEqual(tree.call_count, 3)            # engine component, pack, drafter runtime


def expected_config(layout):
    args = qwen4_gguf.config_args(layout)
    s = layout.profile.data["strata"]
    return {"exe": "component:strata-q4-lite", "args": args, "args_written": list(args),
            "cwd": str(layout.control_root), "tokenizer": str(qwen4_gguf.tokenizer_dir(layout)),
            "model_name": s["model_name"], "arch": "qwen4exp_q4_lite", "log": str(layout.strata_config.with_suffix(".log")),
            "lib_dirs": [], "port": 18090, "host": "127.0.0.1", "drafting": "mtp", "effort": "high", "thinking": "on",
            "gpu": 0, "gpus_asked": True, "shape_title": "Qwen Qwen4-35B-A3B", "undeclared_tool_calls": "call",
            "parallel": 4, "state_epoch": 1}


class Generated(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.layout = layout_at(tmp.name)
        tok = qwen4_gguf.tokenizer_dir(self.layout)
        tok.mkdir(parents=True)
        for name in qwen4_gguf.TOKENIZER_OUTPUTS:
            (tok / name).touch()
        self.layout.control_root.mkdir(parents=True)

    def test_config_must_be_stock_gguf_args_with_explicit_mtp_and_slots(self):
        cfg = expected_config(self.layout)
        self.assertEqual(cfg["args"][cfg["args"].index("--mtp") + 1:cfg["args"].index("--mtp") + 6],
                         [str(qwen4_gguf.mtp_rt_dir(self.layout)), "--spec", "3", "--spec-min-p", "0.5"])
        for mutate in (None, lambda c: c.update(drafting="off"), lambda c: c.update(qwen4_mtp="x"),
                       lambda c: c.update(model_name="qwen4-35b-a3b-ud-q8_k_xl"), lambda c: c.update(parallel=1),
                       lambda c: c["args"].remove("--native-dense-gguf"), lambda c: c.update(user_args=["--spec", "2"]),
                       lambda c: c.update(exe="component:strata-q4-lite/strata-q4-lite"),
                       lambda c: c["args"].extend(["--rope-scaling", "yarn"])):
            value = copy.deepcopy(cfg)
            if mutate:
                mutate(value)
            self.layout.strata_config.write_text(json.dumps(value))
            with self.subTest(mutate=mutate):
                if mutate:
                    with self.assertRaises(install.InstallError):
                        install.verify_generated(self.layout)
                else:
                    self.assertEqual(install.verify_generated(self.layout), value)

    def test_runtime_checks_expect_the_trunk_view_slots_and_generic_label(self):
        health = {"api_key": True, "model": "qwen4-35b-a3b-openuncensored-q8_0", "loaded": True, "max_context": 1048576}
        props = {"default_generation_settings": {"n_ctx": 1048576}, "total_slots": 4,
                 "model_path": str(qwen4_gguf.trunk_path(self.layout)), "build_info": "Strata 0.1.75.1"}

        def ready(**change):
            replies = [(200, health), (401, {}), (200, {"data": [{"id": health["model"]}]}), (200, {**props, **change}),
                       (200, {"shared": False, "defaults": {}})]
            with patch.object(lifecycle, "http_json", side_effect=replies):
                return lifecycle.runtime_checks(self.layout, "test-key")["ready"]
        self.assertTrue(ready())
        self.assertFalse(ready(model_path=str(qwen4_gguf.source_path(self.layout))))
        self.assertFalse(ready(total_slots=1))
        self.assertFalse(ready(build_info="Strata strata-q4-lite-serve-0"))

    def test_probe_reports_the_drafter_depth_and_counters(self):
        with patch.object(lifecycle, "read_key", return_value="test-key"), \
                patch.object(perf_probe.Client, "request", return_value={"engine": {"spec": 5, "mtp_max": 0}}), \
                self.assertRaisesRegex(perf_probe.ProtocolError, "drafter depth"):
            perf_probe.run(self.layout, [0], 0, 16, 1)


def start_lines(layout, *, slots=4, conversation_mib=48896):
    argv = " ".join([str(qwen4_gguf.engine_program(layout)), "--serve", *qwen4_gguf.started_args(layout),
                     "--batch", str(slots), "--conversation-cache-mib", str(conversation_mib)])
    # Engine 0.1.75.1 on the RTX PRO 6000, 2026-12-06 (diagnostic bring-up), paths replaced by this root's.
    return [f"[strata] 2026-12-06 12:50:53 engine started: {argv}",
            "strata generate: PLE table locked in RAM (--ple-io ram chosen by the residency policy) in 21.4 s",
            "strata generate: KV streaming: 32768 of 1048576 cells per QSA layer in VRAM, the K/V in 10.31 GiB of pinned RAM",
            f"strata generate: PLE on, table 160003584 rows of {qwen4_gguf.source_path(layout)}",
            (f"strata generate: --batch {slots}: the slots' K/V takes 10.31 GiB of pinned RAM each; 133.6 GiB are "
             "available, of which the engine still loads 79.6 GiB"),
            f"strata generate: --batch: {slots} slot sessions on CUDA0 (1.91 GiB each); 66.71 GiB free",
            ("strata mtp: draft layer loaded (native Q8_0/Q8_0), 926 MiB of VRAM (experts 816, dense 61), files read in "
             "0.58 s (1515 MiB/s)"),
            ("strata generate: expert cache auto: 31.71 GiB free, 512 MiB reserved (+4 MiB for the draft head, +192 MiB "
             "for what is allocated after the cache) -> 9963 slots"),
            "strata generate: expert cache 9963 slots, 31.01 GiB of VRAM; policy is",
            "strata serve: 32281 MiB of VRAM free with everything loaded"]


SERVER = "[strata] Drafting: MTP (DFlash2 is for Qwen3.8-Flash-Next only)\n"


class Start(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="root with spaces ")
        self.addCleanup(tmp.cleanup)
        self.layout = layout_at(tmp.name)

    def parse(self, lines, server=SERVER):
        return qwen4_gguf.start_evidence(self.layout, server, "\n".join(lines))

    def test_observed_pro_start(self):
        evidence = self.parse(start_lines(self.layout))
        self.assertEqual({k: evidence[k] for k in ("program", "parallel", "conversation_cache_mib", "mtp_vram_mib",
                                                     "kv_pinned_gib_per_slot", "expert_slots", "vram_free_mib_loaded")},
                         {"program": "strata.exe", "parallel": 4, "conversation_cache_mib": 48896, "mtp_vram_mib": 926,
                          "kv_pinned_gib_per_slot": 10.31, "expert_slots": 9963, "vram_free_mib_loaded": 32281})
        self.assertNotIn(str(self.layout.root), json.dumps(evidence))

    def test_refuse_other_argv_slots_drafter_or_missing_placement(self):
        good = start_lines(self.layout)
        for name, lines, server in (
                ("one slot", start_lines(self.layout, slots=1), SERVER),
                ("no drafter choice", good, ""),
                ("MTP off note", good, SERVER + "[strata] Qwen4-35B-A3B: the draft layer is not complete on this computer"),
                ("second start", good + good[:1], SERVER),
                ("no argv", good[1:], SERVER),
                ("no MTP load", [line for line in good if not line.startswith("strata mtp:")], SERVER),
                ("PLE from the drive", [line for line in good if "PLE table locked" not in line], SERVER),
                ("smaller window", [line.replace("32768 of 1048576", "32768 of 524288") for line in good], SERVER),
                ("rope added", [good[0] + " --rope-scaling yarn", *good[1:]], SERVER)):
            with self.subTest(name), self.assertRaises(ValueError):
                self.parse(lines, server)


class Tuned(unittest.TestCase):
    """The measured tuning rides on stock mechanisms only: flags as user_args, switches as a reviewed env group."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="root with spaces ")
        self.addCleanup(tmp.cleanup)
        self.layout = Layout(Path(tmp.name).resolve(), load(TUNED))

    def test_profile_pins_exactly_the_measured_options(self):
        data = read_json(TUNED)
        self.assertEqual(validate(data), [])
        self.assertEqual((data["strata"]["user_args"], data["strata"]["engine_env"]),
                         (qwen4_gguf.TUNED_USER_ARGS, qwen4_gguf.TUNED_ENGINE_ENV))
        self.assertEqual(engine_env_groups(data["strata"]["engine_env"], "0.1.75.1"), {"topk_split", "select_two_pass"})
        self.assertIsNone(engine_env_groups({"STRATA_GDN_TC": "1", "STRATA_GDN_CONVL2": "2"}, "0.1.75.1"))
        for change in (lambda p: p["strata"].pop("engine_env"),
                       lambda p: p["strata"].pop("user_args"),
                       lambda p: p["strata"].update(user_args=["--prefill", "16384"]),
                       lambda p: p["strata"].update(engine_env={**qwen4_gguf.TUNED_ENGINE_ENV, "STRATA_KV_PREFETCH": "1"}),
                       lambda p: p["strata"]["setup_args"].update(gpu=0.0),
                       lambda p: p["strata"]["setup_args"].update(context=1048576.0)):
            value = copy.deepcopy(data)
            change(value)
            with self.subTest(change=change):
                self.assertTrue(validate(value))

    def test_engine_starts_from_the_config_args_with_the_user_args_merged_last(self):
        args = qwen4_gguf.config_args(self.layout)
        at = args.index("--prefill")
        self.assertEqual(qwen4_gguf.started_args(self.layout), args[:at] + args[at + 2:] + qwen4_gguf.TUNED_USER_ARGS)

    def test_generated_config_carries_the_user_args_and_env(self):
        tok = qwen4_gguf.tokenizer_dir(self.layout)
        tok.mkdir(parents=True)
        for name in qwen4_gguf.TOKENIZER_OUTPUTS:
            (tok / name).touch()
        self.layout.control_root.mkdir(parents=True)
        cfg = {**expected_config(self.layout), "user_args": qwen4_gguf.TUNED_USER_ARGS, "env": qwen4_gguf.TUNED_ENGINE_ENV}
        for mutate in (None, lambda c: c.pop("env"), lambda c: c.pop("user_args"),
                       lambda c: c.update(args=qwen4_gguf.started_args(self.layout))):
            value = copy.deepcopy(cfg)
            if mutate:
                mutate(value)
            self.layout.strata_config.write_text(json.dumps(value))
            with self.subTest(mutate=mutate):
                if mutate:
                    with self.assertRaises(install.InstallError):
                        install.verify_generated(self.layout)
                else:
                    self.assertEqual(install.verify_generated(self.layout), value)

    def test_setup_stamp_admits_exactly_the_profiles_own_user_args(self):
        # 2026-12-07: the tuned install stopped at check_setup_stamp, which admitted only dflash2's drafting options.
        self.layout.control_root.mkdir(parents=True)
        generated = expected_config(self.layout)
        for layout, user, admitted in ((self.layout, qwen4_gguf.TUNED_USER_ARGS, True),
                                       (self.layout, ["--prefill", "16384"], False),
                                       (layout_at(self.layout.root), qwen4_gguf.TUNED_USER_ARGS, False)):
            layout.strata_config.write_text(json.dumps({**generated, "user_args": user}))
            with self.subTest(profile=layout.profile.id, user=user):
                if admitted:
                    install.check_setup_stamp(layout)
                else:
                    with self.assertRaises(install.InstallError):
                        install.check_setup_stamp(layout)

    def test_start_must_show_the_merged_argv(self):
        self.assertEqual(qwen4_gguf.start_evidence(self.layout, SERVER, "\n".join(start_lines(self.layout)))["parallel"], 4)
        untuned = start_lines(layout_at(self.layout.root))
        with self.assertRaises(ValueError):
            qwen4_gguf.start_evidence(self.layout, SERVER, "\n".join(untuned))


if __name__ == "__main__":
    unittest.main()
