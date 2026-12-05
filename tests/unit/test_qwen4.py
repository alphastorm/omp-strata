"""The standalone, single-GPU stock Qwen4 path; no CUDA or model download needed."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from omp_strata import fetch, install, lifecycle, ompcfg, qwen4
from omp_strata.common import IntegrityError, read_json
from omp_strata.layout import Layout
from omp_strata.profile import load, validate
from scripts import realhost_gates as gates, perf_probe, verify_release
from tests.candidate import REPO


def draft_path(card, context="131k"):
    return next((REPO / "profiles").glob(f"win11-{card}-qwen4-*-{context}-strata0.2.27-omp19.4.4.json"))


class Drafts(unittest.TestCase):
    def test_reviewed_profiles_bind_single_sequence_component_and_ledger(self):
        for card, build, index in (("rtx3090", "Balanced", 1), ("rtx5090", "Ultra", 0), ("rtxpro6000", "Ultra", 0)):
            with self.subTest(card=card):
                profile = load(draft_path(card))
                setup = profile.data["strata"]["setup_args"]
                self.assertEqual((setup["model"], setup["gpu"]), (build, index))
                self.assertEqual(profile.gpu_indices, (index,))
                self.assertFalse(profile.stock_start_defaults or profile.keeps_conversations or profile.parks_automatically)
                self.assertEqual(ompcfg.inflight_limit(profile), 1)
                layout = Layout(Path("root"), profile)
                self.assertEqual(gates.conversation_claim(layout, "not-used"), (False, None))
                self.assertIsNone(gates.start_cache(layout, {}))
                manifest = REPO / "releases" / profile.id / "manifest.json"
                self.assertEqual(verify_release.verify(manifest)["errors"], [])

    def test_reject_other_build_gpu_component_features_and_missing_inputs(self):
        for change in (
                lambda p: p["strata"]["setup_args"].update(model="UD-Q4_K_XL"),
                lambda p: p["strata"]["setup_args"].update(gpu=0),
                lambda p: p["host"].update(gpu_index=True),
                lambda p: p["host"].update(gpu_model="NVIDIA GeForce RTX 4090"),
                lambda p: p["strata"]["engine_component"].update(manifest_sha256="a" * 64),
                lambda p: p["strata"]["artifacts"]["engine_archive"].update(url="https://example.org/engine"),
                lambda p: p["strata"]["artifacts"]["feed_sig"].update(sha256="a" * 64),
                lambda p: p["strata"].update(engine_env={"STRATA_Q4_NO_PACK": "1"}),
                lambda p: p["strata"]["setup_args"].update(loop="on"),
                lambda p: p["strata"]["setup_args"].update(parallel=2),
                lambda p: p["strata"]["setup_args"].update(mtp="off"),
                lambda p: p["model"].update(revision="main"),
                lambda p: p["model"]["files"].pop()):
            data = read_json(draft_path("rtx3090"))
            change(data)
            with self.subTest(change=change):
                self.assertTrue(validate(data))


class ContextCapacity(unittest.TestCase):
    def test_candidates_have_fresh_ledgers_and_one_consistent_context_contract(self):
        for card in ("rtx3090", "rtx5090", "rtxpro6000"):
            for label, context in (("262k", 262144), ("512k", 524288)):
                with self.subTest(card=card, context=context), tempfile.TemporaryDirectory() as root:
                    profile = load(draft_path(card, label))
                    layout = Layout(Path(root), profile)
                    self.assertEqual(profile.data["omp"]["context_window"], context)
                    self.assertEqual(profile.data["strata"]["setup_args"]["context"], context)
                    self.assertEqual(profile.data["strata"]["expected_engine_flags"],
                                     ["--max-ctx", str(context), "--kv", "int8"])
                    setup = install.setup_argv(layout)
                    self.assertEqual(setup[setup.index("--context") + 1], str(context))
                    cfg = generated_config(layout)
                    self.assertEqual(qwen4.config_args(layout), cfg["args"])
                    qwen4.tokenizer_dir(layout).mkdir(parents=True)
                    for name in qwen4.TOKENIZER_OUTPUTS:
                        (qwen4.tokenizer_dir(layout) / name).touch()
                    self.assertEqual(qwen4.verify_generated(layout, cfg), [])
                    # A stock setup that silently clamps the requested capacity must fail admission.
                    cfg["args"][cfg["args"].index("--max-ctx") + 1] = "131072"
                    self.assertTrue(qwen4.verify_generated(layout, cfg))
                    qwen4.start_evidence(layout, "", "\n".join(stock_lines(layout)))
                    with self.assertRaises(ValueError):
                        qwen4.start_evidence(layout, "", "\n".join(stock_lines(layout)).replace(
                            f"--max-ctx {context}", "--max-ctx 131072"))
                    models = json.loads(ompcfg.render_models_yml(profile, base_url="http://127.0.0.1:18090/v1"))
                    model = models["providers"]["strata-local"]["models"][0]
                    self.assertEqual(model["contextWindow"], context - 1024)
                    self.assertEqual(model["maxTokens"], 32768)
                    config = json.loads(ompcfg.render_config_yml(profile))
                    self.assertEqual(config["providers"]["maxInFlightRequests"]["strata-local"], 1)
                    self.assertEqual(config["compaction"], {"asyncEnabled": False})
                    self.assertGreater(gates.omp_compaction_threshold(gates.omp_window(profile.data),
                                       omp_version=profile.data["omp"]["version"]), 131072)
                    manifest_path = REPO / "releases" / profile.id / "manifest.json"
                    manifest = read_json(manifest_path)
                    ledger = read_json(manifest_path.parent / "qualification.json")
                    self.assertEqual(manifest["status"], "draft")
                    self.assertFalse(manifest["publication_authorized"] or ledger["execution_performed"])
                    self.assertIsNone(manifest["install"]["runtime_identity_sha256"])
                    self.assertEqual(manifest["install"]["generated_files"], [])
                    self.assertTrue(all(g["status"] == "not_run" and not g["receipts"] and not g["receipt_paths"]
                                        for g in ledger["gates"]))
                    self.assertEqual(verify_release.verify(manifest_path)["errors"], [])
                    self.assertTrue(verify_release.verify(manifest_path, require_ready=True)["errors"])

    def test_reject_unreleased_capacity_and_mismatched_client_or_engine(self):
        for context in (True, 524288.0, 393216, 1048576):
            data = read_json(draft_path("rtxpro6000", "512k"))
            data["strata"]["setup_args"]["context"] = context
            data["omp"]["context_window"] = context
            data["strata"]["expected_engine_flags"][1] = str(context)
            with self.subTest(context=context):
                self.assertTrue(any("context: Qwen4 engine 0.1.74" in p for p in validate(data)))
        for section in ("omp", "strata"):
            data = read_json(draft_path("rtxpro6000", "512k"))
            if section == "omp":
                data["omp"]["context_window"] = 131072
            else:
                data["strata"]["expected_engine_flags"][1] = "131072"
            with self.subTest(mismatch=section):
                self.assertTrue(validate(data))


def generated_config(layout):
    setup = layout.profile.data["strata"]["setup_args"]
    name = layout.profile.data["strata"]["model_name"]
    folder = layout.models_dir
    args = ["--model", str(folder / f"Qwen4-35B-A3B-{setup['model']}.strata"),
            "--ple-gguf", str(folder / "Qwen4-35B-A3B-PLE-Q8_0.gguf"), "--max-ctx", str(setup["context"]), "--kv", "int8"]
    return {"exe": "component:strata-q4-lite/strata-q4-lite", "args": args, "args_written": args.copy(),
            "cwd": str(layout.control_root), "tokenizer": str(layout.data / "packs" / name / "tokenizer"),
            "model_name": name, "arch": "qwen4exp_q4_lite",
            "log": str(layout.control_root / f"strata-{name}.log"), "lib_dirs": [],
            "port": layout.profile.data["server"]["port"], "drafting": "off", "effort": "high", "thinking": "on",
            "qwen4_mtp": str(folder / "Qwen4-35B-A3B-MTP.strata"), "qwen4_mtp_mode": "auto",
            "gpu": setup["gpu"], "gpus_asked": True, "host": "127.0.0.1", "shape_title": "Qwen Qwen4-35B-A3B",
            "undeclared_tool_calls": "call"}


class Offline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.layout = Layout(Path(tmp.name).resolve(), load(draft_path("rtx3090")))
        self.s = self.layout.profile.data["strata"]
        self.folder = self.layout.root / "models/qwen4-35b-a3b-Balanced"
        self.pack = self.layout.data / "packs/qwen4-35b-a3b-balanced/tokenizer"

    def test_prestaged_input_reuse_and_offline_setup(self):
        layout = self.layout
        for row in [*layout.profile.data["model"]["files"], self.s["artifacts"]["feed"], self.s["artifacts"]["feed_sig"]]:
            name = row.get("path") or row["file"]
            path = (self.folder if "path" in row else layout.engine_dir) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = name.encode()
            path.write_bytes(payload)
            row.update(bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
        with patch("urllib.request.urlopen", side_effect=AssertionError("network")):
            items = fetch.fetch(layout, platform="windows-x64", only={"feed", "model"}, log=lambda _: None)
            qwen4.verify_inputs(layout, log=lambda _: None)
        self.assertEqual([i.name for i in items], ["feed"] * 2 + ["model"] * 7)
        self.assertTrue(all("/resolve/e41f3637798568c4e0f7844bf14c217bbbe0f69e/" in i.url
                            for i in items if i.name == "model"))
        argv = install.setup_argv(layout)
        self.assertEqual(argv[2:], ["--family", "qwen4-35b-a3b", "--model", "Balanced", "--context", "131072",
                                    "--kv", "int8", "--vision", "no", "--ple", "q8", "--mtp", "auto",
                                    "--loop", "off", "--effort", "high", "--gpu", "1", "--data-dir", str(layout.data),
                                    "--gguf-dir", str(self.folder), "--feed", str(layout.engine_dir),
                                    "--port", "18090", "--host", "127.0.0.1", "--yes", "--no-start"])
        with patch.dict("os.environ", {"STRATA_QWEN4_SOURCE": "untrusted", "STRATA_COMPONENTS_DIR": "wrong"}), \
                patch.object(install, "sibling_installs", return_value=[]), patch.object(install, "run") as run:
            run.return_value.stdout = ""
            install.run_setup(layout, log=lambda _: None)
            env = run.call_args.kwargs["env"]
            self.assertEqual(env["PIP_NO_INDEX"], "1")
            self.assertEqual(env["LOCALAPPDATA"], str(layout.localappdata))
            self.assertNotIn("STRATA_QWEN4_SOURCE", env)
            self.assertNotIn("STRATA_COMPONENTS_DIR", env)
        # The optional sidecar is only size-checked by stock. Equal size is not identity.
        mtp = self.folder / "Qwen4-35B-A3B-MTP.strata"
        mtp.write_bytes(b"X" * mtp.stat().st_size)
        with self.assertRaisesRegex(IntegrityError, "sha256"):
            qwen4.verify_inputs(layout, log=lambda _: None)

    def test_generated_config_and_tokenizer_must_match_stock(self):
        self.pack.mkdir(parents=True)
        self.layout.control_root.mkdir(parents=True)
        for name in ("chat_template.jinja", "vocab.json", "merges.txt", "token_type.json", "tokenizer.json"):
            (self.pack / name).touch()
        cfg = generated_config(self.layout)
        for mutate in (None, lambda c: c.update(exe="component:strata-q4-lite"),
                       lambda c: c.update(gpu=True), lambda c: c.update(qwen4_mtp_mode="off"),
                       lambda c: c.pop("qwen4_mtp"), lambda c: c.update(user_args=["--loop", "on"]),
                       lambda c: c.update(tokenizer=str(self.folder)), lambda c: c["args_written"].pop(),
                       lambda c: c["args"].extend(["--parallel", "4"])):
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
        self.layout.strata_config.write_text(json.dumps(cfg))
        (qwen4.engine_dir(self.layout).parent / "newer").mkdir(parents=True)
        with self.assertRaisesRegex(IntegrityError, "shadow"):
            install.verify_generated(self.layout)

    def test_runtime_checks_bind_the_info_label_model_key_and_model_file(self):
        cfg = generated_config(self.layout)
        health = {"api_key": True, "model": cfg["model_name"], "loaded": True, "max_context": 131072}
        props = {"default_generation_settings": {"n_ctx": 131072}, "model_path": cfg["args"][1],
                 "build_info": "Strata strata-q4-lite-serve-0"}
        def check(build, model, path):
            replies = [(200, health), (401, {}), (200, {"data": [{"id": model}]}),
                       (200, {**props, "build_info": build, "model_path": path}),
                       (200, {"shared": False, "defaults": {}})]
            with patch.object(lifecycle, "http_json", side_effect=replies):
                return lifecycle.runtime_checks(self.layout, "test-key")["ready"]
        self.assertTrue(check(props["build_info"], cfg["model_name"], props["model_path"]))
        self.assertFalse(check("Strata 0.1.74", cfg["model_name"], props["model_path"]))
        self.assertFalse(check(props["build_info"], "qwen4-35b-a3b", props["model_path"]))
        self.assertFalse(check(props["build_info"], cfg["model_name"], None))

    def test_probe_refuses_to_report_mtp_from_profile_choice_alone(self):
        with patch.object(lifecycle, "read_key", return_value="test-key"), \
                patch.object(perf_probe.Client, "request", return_value={"engine": {"spec": "off"}}), \
                self.assertRaisesRegex(perf_probe.ProtocolError, "spec=mtp"):
            perf_probe.run(self.layout, [0], 0, 16, 1)


def stock_lines(layout):
    folder = layout.models_dir
    build = layout.profile.data["strata"]["setup_args"]["model"]
    context = layout.profile.data["strata"]["setup_args"]["context"]
    engine = qwen4.engine_dir(layout) / "strata-q4-lite.exe"
    return [
        f"[strata] 2026-12-04 01:23:45 engine started: {engine} --serve --model "
        f"{folder / f'Qwen4-35B-A3B-{build}.strata'} --ple-gguf {folder / 'Qwen4-35B-A3B-PLE-Q8_0.gguf'} "
        f"--max-ctx {context} --kv int8 --mtp {folder / 'Qwen4-35B-A3B-MTP.strata'} --spec 2 --vram-reserve 1536",
        f"model Qwen4-35B-A3B-{build} tier {build.lower()} format strata_v1.2 geometry q4_lite, 894 trunk tensors",
        "PLE table Q8_0: 248320 rows",
        "experts: 200 in VRAM (2.10 GiB), 5 in pinned host memory (0.20 GiB), ranked by expert id order; "
        "card free before 23.00 GiB (elastic)",
        "MTP: weights 30 MiB (fp32), experts 40 MiB, scratch + KV 25 MiB, load 0.9 s",
    ]


class Start(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="root with spaces ")
        self.addCleanup(tmp.cleanup)
        self.layout = Layout(Path(tmp.name), load(draft_path("rtx3090")))
        self.lines = stock_lines(self.layout)

    def parse(self, lines, server=""):
        return qwen4.start_evidence(self.layout, server, "\n".join(lines))

    def test_placement_is_observed_not_assumed(self):
        self.assertEqual(self.parse(self.lines)["placement"], "hybrid")
        self.lines[3] = self.lines[3].replace("5 in pinned", "0 in pinned")
        self.assertEqual(self.parse(self.lines)["placement"], "resident")

    def test_observed_rtx3090_balanced_start_lines(self):
        # The first host start (RTX 3090, 2026-12-05) verbatim after the argv line; its unparsed lines must not matter.
        lines = [self.lines[0],
                 "model Qwen4-35B-A3B-Balanced tier balanced format strata_v1.2 geometry q4_lite, 894 trunk tensors",
                 "PLE table Q8_0: 160003086 rows",
                 "q4lite tier: 18280 of 18640 MiB of experts on the card (97.6 % of the experts), the rest in pinned "
                 "RAM; floor 1536 MiB, 9.3 s",
                 "experts: 9994 in VRAM (17.85 GiB), 246 in pinned host memory (0.35 GiB), ranked by STRP profile; "
                 "card free before 19.35 GiB (elastic)",
                 "kv: 0.12 of 1.29 GiB mapped under 40 pools (virtual, grows with the context)",
                 "tier: 9140 of 9320 chunks of experts on the card (97.6 % of the experts), 0 chunks given to the KV, "
                 "0 taken back",
                 "q4lite: trunk 2.77 GiB, experts 18.20 GiB, 40 layers, load 1.3 s, packed S8 copies 0.00 GiB",
                 "MTP: weights 203 MiB (fp32), experts 254 MiB, scratch + KV 309 MiB, load 0.4 s"]
        evidence = self.parse(lines)
        self.assertEqual(("Balanced", 160003086, "hybrid", 9994, 246),
                         tuple(evidence[key] for key in ("build", "ple_rows", "placement", "vram_experts", "host_experts")))

    def test_refuse_missing_mixed_or_ambiguous_start(self):
        for n in range(len(self.lines)):
            with self.subTest(missing=n), self.assertRaises(ValueError):
                self.parse(self.lines[:n] + self.lines[n + 1:])
            with self.subTest(duplicate=n), self.assertRaises(ValueError):
                self.parse(self.lines + [self.lines[n]])
        for old, new in (("--spec 2", "--spec 3"), (" --vram-reserve 1536", ""), ("--kv int8", "--kv fp16"),
                         ("--serve", "--serve --loop 2"), ("strata-q4-lite.exe", "strata.exe"),
                         ("tier balanced", "tier ultra"), ("PLE table Q8_0", "PLE table Q4_0"),
                         ("--mtp ", "--mtp elsewhere/")):
            with self.subTest(change=new), self.assertRaises(ValueError):
                self.parse([line.replace(old, new) for line in self.lines])
        for note in ("tier: 16 chunks; SSD tier: 1 chunk", "strata-q4-lite: note: --batch is accepted and ignored"):
            with self.subTest(note=note), self.assertRaises(ValueError):
                self.parse(self.lines + [note])
        for note in ("the engine does not take --parallel", "--kv other is not a K/V format of this engine yet",
                     "the draft layer file elsewhere is not there", "The draft layer is off while Loop (2 steps) is on."):
            with self.subTest(note=note), self.assertRaises(ValueError):
                self.parse(self.lines, "[strata] Qwen4-35B-A3B: " + note)
