"""The standalone, single-GPU stock Qwen4 path; no CUDA or model download needed."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import PropertyMock, patch

from omp_strata import fetch, install, lifecycle, ompcfg, qwen4
from omp_strata.common import IntegrityError, atomic_write_json, read_json, sha256_file
from omp_strata.layout import Layout
from omp_strata.profile import Profile, load, start_path_sources, validate
from scripts import realhost_gates as gates, perf_probe, verify_release
from tests.candidate import REPO


def draft_path(card, context="131k", pins="strata0.2.27-omp19.4.4"):
    return next((REPO / "profiles").glob(f"win11-{card}-qwen4-*-{context}-{pins}.json"))


# The v0.2.28 / OMP 19.4.5 drafts: (card, id context label, context, pinned slots).
DRAFTS_0228 = (("rtx3090", "1m", 1048576, 1), ("rtx3090", "512k", 524288, 1), ("rtx5090", "1m", 1048576, 1),
               ("rtx5090", "512k", 524288, 1), ("rtxpro6000", "1m", 1048576, 1),
               ("rtxpro6000", "1m-slots4", 1048576, 4))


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
        for card, label, context, parallel in DRAFTS_0228:
            with self.subTest(card=card, label=label), tempfile.TemporaryDirectory() as root:
                profile = load(draft_path(card, label, "strata0.2.28-omp19.4.5"))
                layout = Layout(Path(root), profile)
                self.assertEqual(profile.data["omp"]["context_window"], context)
                self.assertEqual(profile.data["strata"]["setup_args"]["context"], context)
                self.assertEqual(profile.data["strata"]["setup_args"]["parallel"], parallel)
                self.assertEqual(profile.data["strata"]["expected_engine_flags"],
                                 ["--max-ctx", str(context), "--kv", "int8"])
                setup = install.setup_argv(layout)
                self.assertEqual(setup[setup.index("--context") + 1], str(context))
                self.assertNotIn("--parallel", setup)  # stock's Qwen4 setup ignores it; install pins the config
                cfg = generated_config(layout) | {"parallel": parallel}
                self.assertEqual(qwen4.config_args(layout), cfg["args"])
                qwen4.tokenizer_dir(layout).mkdir(parents=True)
                for name in qwen4.TOKENIZER_OUTPUTS:
                    (qwen4.tokenizer_dir(layout) / name).touch()
                self.assertEqual(qwen4.verify_generated(layout, cfg), [])
                # A stock setup or start that silently clamps the requested capacity must fail admission.
                clamped = "524288" if context > 524288 else "262144"
                cfg["args"][cfg["args"].index("--max-ctx") + 1] = clamped
                self.assertTrue(qwen4.verify_generated(layout, cfg))
                lines = start_lines(layout)
                self.assertEqual(qwen4.start_evidence(layout, "", "\n".join(lines))["parallel"], parallel)
                with self.assertRaises(ValueError):
                    qwen4.start_evidence(layout, "", "\n".join(lines).replace(f"--max-ctx {context}",
                                                                              f"--max-ctx {clamped}"))
                models = json.loads(ompcfg.render_models_yml(profile, base_url="http://127.0.0.1:18090/v1"))
                model = models["providers"]["strata-local"]["models"][0]
                self.assertEqual(model["contextWindow"], context - 1024)
                self.assertEqual(model["maxTokens"], 32768)
                config = json.loads(ompcfg.render_config_yml(profile))
                self.assertEqual(config["providers"]["maxInFlightRequests"]["strata-local"], parallel)
                self.assertEqual(config["compaction"], {"asyncEnabled": False})
                self.assertFalse(profile.keeps_conversations)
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
        for path, engine, contexts in ((draft_path("rtxpro6000"), "0.1.74", (True, 524288.0, 393216, 1048576)),
                                       (draft_path("rtxpro6000", "1m-slots4", "strata0.2.28-omp19.4.5"), "0.1.75.1",
                                        (True, 1048576.0, 393216, 2097152))):
            for context in contexts:
                data = read_json(path)
                data["strata"]["setup_args"]["context"] = context
                data["omp"]["context_window"] = context
                data["strata"]["expected_engine_flags"][1] = str(context)
                with self.subTest(engine=engine, context=context):
                    self.assertTrue(any(f"context: Qwen4 engine {engine}" in p for p in validate(data)))
        for section in ("omp", "strata"):
            data = read_json(draft_path("rtxpro6000", "1m-slots4", "strata0.2.28-omp19.4.5"))
            if section == "omp":
                data["omp"]["context_window"] = 131072
            else:
                data["strata"]["expected_engine_flags"][1] = "131072"
            with self.subTest(mismatch=section):
                self.assertTrue(validate(data))


def generated_config(layout):
    """What stock setup writes (before install pins the slot count): v0.2.28 setup also stamps `state_epoch`."""
    setup = layout.profile.data["strata"]["setup_args"]
    name = layout.profile.data["strata"]["model_name"]
    folder = layout.models_dir
    args = ["--model", str(folder / f"Qwen4-35B-A3B-{setup['model']}.strata"),
            "--ple-gguf", str(folder / "Qwen4-35B-A3B-PLE-Q8_0.gguf"), "--max-ctx", str(setup["context"]), "--kv", "int8"]
    cfg = {"exe": "component:strata-q4-lite/strata-q4-lite", "args": args, "args_written": args.copy(),
           "cwd": str(layout.control_root), "tokenizer": str(layout.data / "packs" / name / "tokenizer"),
           "model_name": name, "arch": "qwen4exp_q4_lite",
           "log": str(layout.control_root / f"strata-{name}.log"), "lib_dirs": [],
           "port": layout.profile.data["server"]["port"], "drafting": "off", "effort": "high", "thinking": "on",
           "qwen4_mtp": str(folder / "Qwen4-35B-A3B-MTP.strata"), "qwen4_mtp_mode": "auto",
           "gpu": setup["gpu"], "gpus_asked": True, "host": "127.0.0.1", "shape_title": "Qwen Qwen4-35B-A3B",
           "undeclared_tool_calls": "call"}
    if qwen4.tuple_row(layout.profile.data).slots:
        cfg["state_epoch"] = 1
    return cfg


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


def start_lines(layout):
    """`stock_lines` plus what a 0.1.75.1 start adds for the pinned slot count (ecd2427 q4_main.cpp:450)."""
    lines = stock_lines(layout)
    if qwen4.tuple_row(layout.profile.data).slots:
        parallel = layout.profile.data["strata"]["setup_args"]["parallel"]
        if parallel > 1:
            lines[0] += f" --parallel {parallel}"
        lines.append(f"q4lite: mixers state arena 1719.4 MiB for {parallel} slot(s)")
    return lines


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


def slots_profile(parallel=4):
    data = read_json(draft_path("rtxpro6000"))
    suffix = f"-slots{parallel}" if parallel > 1 else ""
    data["profile_id"] = f"win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m{suffix}-strata0.2.28-omp19.4.5"
    strata = data["strata"]
    strata.update(tag="v0.2.28", commit="e654c31512de7dce66cd767c210ffb28d8e26fb9", engine_version="0.1.75.1")
    strata["engine_component"].update(
        manifest_sha256="88c1672f600cb39c937aad4e8f1650341429a460cfb89294616ceb8b5e03a68b",
        build_id="ecd2427a19c2+cuda13.0", build_commit="ecd2427a19c2")
    strata["setup_args"].update(context=1048576, parallel=parallel)
    strata["expected_engine_flags"][1] = "1048576"
    for key, name, size, digest in (
            ("engine_archive", "strata-q4-lite-0.1.75.1-windows-x86_64-cuda-cuda13.tar.gz",
             613451733, "09c07620d847c1baa2b82956fbd83fad15fd3d1831e06f42c0945c7934c5ab10"),
            ("feed", "strata-feed.json", 57920, "faf45cef2e30c58305066096976109a3376e6dc5317f13f417eaabfce4ccdae6"),
            ("feed_sig", "strata-feed.json.sig", 151, "154131f3bfc6dca69b423c027931f8a5a74d237ad859731834386c740c53ac50")):
        strata["artifacts"][key] = {"file": name, "bytes": size, "sha256": digest,
                                     "sha256_source": "Strata v0.2.28 release SHA256SUMS",
                                     "url": f"https://github.com/Niko1221/Strata/releases/download/v0.2.28/{name}"}
    omp = data["omp"]
    omp.update(tag="v19.4.5", version="19.4.5", source_commit="0c829830874b67f7e2a7759126e42890ca4d44c3",
               context_window=1048576)
    for plat, size, digest in (
            ("darwin-arm64", 292868400, "4b3d1e655a218a5463fcb8f3edefb4a68b3373caac4882bae3798fce4503ac6d"),
            ("linux-x64", 316803248, "2c43c6c31b363462bd03127f29a9ae6a855d9ebb678680f076b34dfd253bb7f0"),
            ("windows-x64", 321810176, "e9f3ffe032e6c22234c207c7b840ba8502aec94ad81625f130dd6dad30d9700a")):
        artifact = omp["artifacts"][plat]
        artifact.update(bytes=size, sha256=digest, url=artifact["url"].replace("v19.4.4", "v19.4.5"),
                        sha256_source="GitHub release asset digest for can1357/oh-my-pi v19.4.5")
    return data


class SlotTuple(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="root with spaces ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def layout(self, parallel=4):
        data = slots_profile(parallel)
        return Layout(self.root, Profile(self.root / (data["profile_id"] + ".json"), data))

    def test_new_tuple_accepts_1m_without_rebinding_the_old_tuple(self):
        layout = self.layout()
        path = layout.profile.path
        atomic_write_json(path, layout.profile.data)
        self.assertEqual(load(path).id, path.stem)
        old = load(draft_path("rtxpro6000"))
        data = layout.profile.data
        row = qwen4.tuple_row(data)
        self.assertEqual(row.package, data["strata"]["artifacts"]["engine_archive"]["file"])
        self.assertEqual(qwen4.tuple_row(old.data).engine_version, "0.1.74")
        self.assertEqual(qwen4.engine_dir(layout).name, "0.1.75.1-windows-x86_64-cuda-cuda13")
        self.assertEqual(ompcfg.inflight_limit(layout.profile), 4)
        self.assertEqual(gates.conversation_claim(layout, "not-used"), (False, None))
        data["strata"]["engine_component"] = old.data["strata"]["engine_component"]
        self.assertTrue(any("strata.engine_component:" in problem for problem in validate(data)))
        data["strata"]["tag"] = "v0.2.29"
        with self.assertRaisesRegex(ValueError, "no reviewed Qwen4 tuple for 'v0.2.29'"):
            qwen4.tuple_row(data)
        self.assertTrue(any("no reviewed Qwen4 tuple for 'v0.2.29'" in problem for problem in validate(data)))

    def test_parallel_must_be_pinned_even_for_one_and_is_bounded(self):
        for count in (1, 16):
            with self.subTest(count=count):
                self.assertEqual(validate(slots_profile(count)), [])
        data = slots_profile()
        setup = data["strata"]["setup_args"]
        del setup["parallel"]
        self.assertTrue(any("strata.setup_args.parallel:" in problem for problem in validate(data)))
        for count in (0, -1, 17, True, 4.0, "4", None):
            setup["parallel"] = count
            with self.subTest(count=count):
                self.assertTrue(any("strata.setup_args.parallel:" in problem for problem in validate(data)))
        old = read_json(draft_path("rtxpro6000"))
        old["strata"]["setup_args"]["parallel"] = 1
        self.assertTrue(validate(old))

    def test_install_pins_slots_in_config_not_argv_and_verifies_stock_epoch(self):
        for parallel in (1, 4):
            with self.subTest(parallel=parallel):
                layout = self.layout(parallel)
                cfg = generated_config(layout)
                del cfg["undeclared_tool_calls"]
                cfg["state_epoch"] = 1
                tok = Path(cfg["tokenizer"])
                tok.mkdir(parents=True, exist_ok=True)
                for name in ("chat_template.jinja", "vocab.json", "merges.txt", "token_type.json", "tokenizer.json"):
                    (tok / name).touch()
                layout.control_root.mkdir(parents=True, exist_ok=True)
                (layout.control_root / "setup.py").write_text(
                    "import json\ndef write_config(path, cfg):\n    path.write_text(json.dumps(cfg), encoding='utf-8')\n",
                    encoding="utf-8")
                argv = install.setup_argv(layout)
                self.assertEqual(argv[argv.index("--context") + 1], "1048576")
                self.assertNotIn("--parallel", argv)
                atomic_write_json(layout.strata_config, cfg)
                with patch.object(Layout, "venv_python", new_callable=PropertyMock, return_value=Path(sys.executable)):
                    install.apply_server_choices(layout, log=lambda _: None)
                want = cfg | {"parallel": parallel, "undeclared_tool_calls": "call"}
                self.assertEqual(install.verify_generated(layout), want)
                for key, invalid in (("parallel", None), ("parallel", 2), ("parallel", float(parallel)),
                                     ("state_epoch", None), ("state_epoch", 2), ("state_epoch", True)):
                    with self.subTest(key=key, invalid=invalid):
                        changed = want.copy()
                        if invalid is None:
                            del changed[key]
                        else:
                            changed[key] = invalid
                        atomic_write_json(layout.strata_config, changed)
                        with self.assertRaisesRegex(install.InstallError, f"{key} differs"):
                            install.verify_generated(layout)

    def test_tag_reviewed_sources_bind_the_install_identity(self):
        from scripts import upstream_watch
        layout = self.layout()
        source = "strata_control/state_epoch.py"
        path = layout.control_root / source
        for rel in (*start_path_sources("0.1.75.1"), f"terminal/{source}"):
            fixture = layout.strata / rel
            fixture.parent.mkdir(parents=True, exist_ok=True)
            fixture.write_text(rel, encoding="utf-8")
        cfg = generated_config(layout) | {"parallel": 4, "state_epoch": 1}
        atomic_write_json(layout.strata_config, cfg)
        install.freeze_shared_settings(layout)
        digest = sha256_file(path)
        reviews = {"v0.2.28": {source: digest}}
        with patch.object(upstream_watch, "qwen4_source_reviews", reviews.__getitem__, create=True):
            identity = install.runtime_identity(layout, cfg)
        self.assertEqual(identity["files"][path.relative_to(layout.root).as_posix()]["sha256"], digest)

        def review(root, tag):
            if sha256_file(root / source) != reviews[tag][source]:
                raise upstream_watch.Incomplete("unreviewed Qwen4 state epoch")

        path.write_text("different stock defaults", encoding="utf-8")
        with patch.object(upstream_watch, "qwen4_source_review", review), \
                patch.object(install.fetch_mod, "fetch"), patch.object(install, "checkout_strata"), \
                self.assertRaisesRegex(upstream_watch.Incomplete, "unreviewed Qwen4 state epoch"):
            install.install(layout, log=lambda _: None)

    def lines(self, layout, parallel):
        # 0.1.75.1: q4_main.cpp:450,521; q4_mtp_reserve.hpp:91-93; q4_elastic.cu:251; q4_kv_elastic.cu:124.
        lines = stock_lines(layout)
        lines[0] = lines[0].replace(qwen4.engine_dir(layout).name, "0.1.75.1-windows-x86_64-cuda-cuda13")
        if parallel > 1:
            lines[0] += f" --parallel {parallel}"
        return [*lines,
                f"strata-q4-lite: note: VRAM reserve 1536 -> {2906 if parallel == 1 else 3420} MiB for the MTP drafter "
                f"(prefill chunk {1024 if parallel == 1 else 256}, context 1048576, {parallel} "
                f"{'slot' if parallel == 1 else 'slots'})",
                f"q4lite: mixers state arena 1719.4 MiB for {parallel} slot(s)",
                "PLE table: locked in RAM (20.3 GiB; RAM budget 175.0 GiB, experts pinned 1.0 GiB)",
                "q4lite tier: the placement starts from the usage profile "
                "C:\\root with spaces\\state\\strata-home/q4lite-usage/Qwen4-35B-A3B-Ultra.strata.bin (1000 tokens)",
                "q4lite elastic: KV grows to 1024 cells (2 chunks from free card memory, 1 taken from the experts)"]

    def test_start_captures_effective_reserve_and_stock_placement_for_one_and_four_slots(self):
        for parallel, reserve in ((1, 2906), (4, 3420)):
            with self.subTest(parallel=parallel):
                layout = self.layout(parallel)
                lines = self.lines(layout, parallel)
                evidence = qwen4.start_evidence(layout, "", "\n".join(lines))
                self.assertEqual(evidence["parallel"], parallel)
                self.assertEqual(evidence["vram_reserve_mib"], reserve)
                self.assertEqual(evidence["ple_ram_line"], lines[-3])
                self.assertEqual(evidence["usage_profile_line"],
                                 "q4lite tier: the placement starts from the usage profile <path> (1000 tokens)")
                self.assertEqual(evidence["kv_growth_lines"], [lines[-1]])
                # No ladder note or saved usage profile need be present; K/V may first grow after readiness.
                cold = [line for i, line in enumerate(lines) if i not in (5, 8, 9)]
                evidence = qwen4.start_evidence(layout, "", "\n".join(cold))
                self.assertEqual(evidence["vram_reserve_mib"], 1536)
                self.assertIsNone(evidence["usage_profile_line"])
                self.assertEqual(evidence["kv_growth_lines"], [])

    def test_start_records_the_ple_placement_mode_and_stock_plan_notes(self):
        # 0.1.75.1 q4_main.cpp:516-529 and q4_mtp_reserve.hpp:66-71: one PLE placement line, plan notes on stderr.
        layout = self.layout(4)
        lines = self.lines(layout, 4)
        chunk = ("strata-q4-lite: note: prefill chunk 1024 -> 256 (--parallel 4 with the drafter decodes slower on "
                 "this tier with a bigger chunk)")
        evidence = qwen4.start_evidence(layout, "", "\n".join([*lines, chunk]))
        self.assertEqual(evidence["ple_placement"], "locked")
        self.assertEqual(evidence["engine_notes"], [lines[5], chunk])
        drive = ("PLE table: stays on the drive (20.3 GiB needs more than the 12.0 GiB of the RAM budget left after "
                 "the experts)")
        failed = "PLE table: the lock in RAM failed (C:\\private\\Qwen4-35B-A3B-PLE-Q8_0.gguf: 1450): reading rows from the drive"
        for line, mode, kept in ((drive, "drive", drive), (failed, "drive-lock-failed", None)):
            with self.subTest(mode=mode):
                changed = [line if old.startswith("PLE table: locked") else old for old in lines]
                evidence = qwen4.start_evidence(layout, "", "\n".join(changed))
                self.assertEqual(evidence["ple_placement"], mode)
                self.assertEqual(evidence["ple_ram_line"], kept)
        with self.assertRaisesRegex(ValueError, "PLE placement"):
            qwen4.start_evidence(layout, "", "\n".join([*lines, drive]))

    def test_start_refuses_wrong_argv_slot_count_and_each_fallback(self):
        layout = self.layout()
        lines = self.lines(layout, 4)
        for argv in (lines[0].removesuffix(" --parallel 4"), lines[0].replace("--parallel 4", "--parallel 2")):
            with self.subTest(argv=argv), self.assertRaisesRegex(ValueError, "pinned standalone start"):
                qwen4.start_evidence(layout, "", "\n".join([argv, *lines[1:]]))
        single = self.layout(1)
        solo = self.lines(single, 1)
        with self.assertRaisesRegex(ValueError, "pinned standalone start"):
            qwen4.start_evidence(single, "", "\n".join([solo[0] + " --parallel 1", *solo[1:]]))
        for mixer in ([], [lines[6].replace("4 slot(s)", "3 slot(s)")], [lines[6], lines[6]]):
            with self.subTest(mixer=mixer), self.assertRaisesRegex(ValueError, "mixers"):
                qwen4.start_evidence(layout, "", "\n".join([*lines[:6], *mixer, *lines[7:]]))
        for note, problem in (
                ("strata-q4-lite: note: parallel 4 -> 2 (the card's 20000 MiB free memory cannot hold more slots "
                 "with the drafter)", "slot cut"),
                ("strata-q4-lite: note: MTP drafter off (the card's 20000 MiB free memory cannot hold it beside "
                 "the trunk at chunk 256)", "MTP drafter off"),
                ("q4lite tier: 13 experts (0.1 %) stay in the model file (RAM budget 22000 MiB): read through a "
                 "pinned ring of 4 slots when a layer selects them", "drive expert tier")):
            with self.subTest(note=note), self.assertRaisesRegex(ValueError, problem):
                qwen4.start_evidence(layout, "", "\n".join([*lines, note]))
        for note, problem in (
                ("[strata] parallel requests: 4 asked, the engine runs 2 (its log says why)", "parallel request count"),
                ("[strata] Qwen4-35B-A3B: 4 requests at once: each reply gets slower.", "feature fallback")):
            with self.subTest(note=note), self.assertRaisesRegex(ValueError, problem):
                qwen4.start_evidence(layout, note, "\n".join(lines))

    def test_authenticated_props_must_report_the_exact_slot_count(self):
        for count in (1, 4):
            layout = self.layout(count)
            cfg = generated_config(layout)
            health = {"api_key": True, "model": cfg["model_name"], "loaded": True, "max_context": 1048576}
            props = {"default_generation_settings": {"n_ctx": 1048576}, "model_path": cfg["args"][1],
                     "build_info": "Strata strata-q4-lite-serve-0"}
            for reported in (count, 2, float(count), True, None):
                if reported is not None:
                    props["total_slots"] = reported
                else:
                    del props["total_slots"]
                replies = [(200, health), (401, {}), (200, {"data": [{"id": cfg["model_name"]}]}), (200, props),
                           (200, {"shared": False, "defaults": {}})]
                with self.subTest(count=count, reported=reported), patch.object(lifecycle, "http_json", side_effect=replies):
                    result = lifecycle.runtime_checks(layout, "fixture-key")
                    if type(reported) is int and reported == count:
                        self.assertTrue(result["ready"], result["problems"])
                    else:
                        self.assertFalse(result["ready"])
                        self.assertTrue(any("/props total_slots" in problem for problem in result["problems"]))

    def test_serve_isolates_the_usage_profile_and_records_its_bytes_before_spawn(self):
        for case in ("legacy", "fresh", "warm"):
            with self.subTest(case=case):
                profile = load(draft_path("rtxpro6000")) if case == "legacy" else self.layout().profile
                layout = Layout(self.root / case, profile)
                home = layout.state / "strata-home"
                usage = home / "q4lite-usage/Qwen4-35B-A3B-Ultra.strata.bin"
                if case == "warm":
                    usage.parent.mkdir(parents=True)
                    usage.write_bytes(b"previous run")
                atomic_write_json(layout.run_record, {"state": "launching", "launch_id": case,
                                                       "profile_fingerprint": profile.fingerprint})
                wrapper = lifecycle.procs.ProcInfo(101, 100, "wrapper-created", "python.exe")
                server = lifecycle.procs.ProcInfo(102, 101, "server-created", "python.exe")

                def spawn(*_args, env, **_kwargs):
                    if case == "legacy":
                        self.assertNotIn("STRATA_HOME", env)
                        self.assertFalse(home.exists())
                    else:
                        self.assertEqual(env.get("STRATA_HOME"), str(home))
                        self.assertTrue(home.is_dir())
                        usage.parent.mkdir(exist_ok=True)
                        usage.write_bytes(b"written after spawn")
                    return SimpleNamespace(pid=server.pid, wait=lambda: 0)

                with patch.dict(os.environ, {"STRATA_HOME": str(self.root / "ambient")}), \
                        patch.object(lifecycle, "read_key", return_value="fixture-key"), \
                        patch.object(lifecycle.procs, "info", side_effect=[wrapper, server]), \
                        patch.object(lifecycle.subprocess, "Popen", side_effect=spawn):
                    lifecycle.serve(layout, log_path=layout.logs / "server.log", launch_id=case)
                record = read_json(layout.run_record)
                if case == "legacy":
                    self.assertNotIn("qwen4_usage_profile", record)
                else:
                    digest = hashlib.sha256(b"previous run").hexdigest() if case == "warm" else None
                    self.assertEqual(record["qwen4_usage_profile"], {"existed_at_start": case == "warm", "sha256": digest})
