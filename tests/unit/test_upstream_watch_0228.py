"""Host-free release review and draft regressions for stock Qwen4 on Strata v0.2.28."""
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from functools import partial
import io
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from omp_strata import qwen4
from omp_strata.engine_component import Q4LITE_FORMAT, inspect_archive
from omp_strata.profile import load_route
from scripts import upstream_watch as watch, verify_release
from tests.unit.test_component_engine import BUILD, members, write_archive
from tests.unit.test_upstream_watch import DownloadTransport, FixtureTransport
from tests.unit.test_upstream_watch_0216 import fixture

TAG, COMMIT = "v0.2.28", "e654c31512de7dce66cd767c210ffb28d8e26fb9"
ENGINE_VERSION, BUILD_COMMIT = "0.1.75.1", "ecd2427a19c2"
OMP_TAG, OMP_COMMIT = "v19.4.5", "0c829830874b67f7e2a7759126e42890ca4d44c3"
ARCHIVE = "strata-q4-lite-0.1.75.1-windows-x86_64-cuda-cuda13.tar.gz"
PREDECESSOR = "win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4"
SERVER = "win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5"
ROUTE = "client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5"
MATRIX = Path("docs/handoff/2026-09-30/acceptance_matrix.json")


def setup0228():
    """Only the exact upstream main/write changes are needed on top of the v0.2.27 projection fixture."""
    return (fixture("plan.py", "27")
            .replace('    ap.add_argument("--custom-label"',
                     '''    ap.add_argument("--gguf-file", action="append", metavar="ROLE=PATH",
                    help="with --gguf-dir (Qwen4 GGUF builds): a file of yours under a name of its own, by role (shard1, shard2, mmproj, mtp): "
                         "`strata scan` finds them by content and passes them. Used where it is: never copied, renamed or changed")
    ap.add_argument("--prepared-beside-files", action="store_true",
                    help="with --gguf-dir (Qwen4 GGUF builds): write the prepared files (the model view for the engine, the expert table, the draft layer's "
                         "runtime) next to your files; the default is Strata's own folder, so nothing is added to yours")
    ap.add_argument("--custom-label"''', 1)
            .replace('''                    help="where the model files come from: auto (default: Hugging Face), huggingface or modelscope "
                         "(mainland China: the same files, checked against ModelScope's published SHA-256; "
                         "STRATA_SOURCE)")''',
                     '''                    help="where the model files come from, for this run (the Download source setting is the default): auto (Hugging Face; for the Qwen4 "
                         "files that ModelScope holds too, the faster of the two, measured at the start), huggingface, or modelscope (the same files, "
                         "checked against the same pinned SHA-256; Hugging Face stays its fallback after an error); STRATA_SOURCE")
    ap.add_argument("--set-source", choices=SOURCES, default=None, metavar="SOURCE",
                    help="save the Download source setting (auto, huggingface or modelscope) for every later run, and stop")''', 1)
            .replace('    if a.source:\n        os.environ["STRATA_SOURCE"]',
                     '''    if a.set_source:
        path = download_source.save(source_home(), a.set_source)
        say(f"Download source saved: {a.set_source} ({path})")
        return 0
    if a.source:
        os.environ["STRATA_SOURCE"]''', 1)
            .replace('    elif not (pack / "native_experts.txt").exists()',
                     '''    else:
        prepared_again(pack, "iq_pack")
    if ready or (model == "Q2_0" and avx512 and family == "qwen"):
        pass
    elif not (pack / "native_experts.txt").exists()''', 1)
            .replace('    if low_ram and not ready and not (pack / "experts.bin").exists():',
                     '        prepared_files.stamp(pack, "iq_pack")\n'
                     '    if low_ram and not ready and not (pack / "experts.bin").exists():', 1)
            .replace('    user_args.stamp(cfg)', '    state_epoch.stamp(cfg)\n    user_args.stamp(cfg)', 1))


class SetupAndSources0228(unittest.TestCase):
    def plan(self, source, tag=TAG):
        return watch.stock_plan(source, family="coder", model="IQ1_M", context=131072, ram=45, vram=32000 / 1024,
                                reviewed=False, setup_config_source=fixture("setup_config.py", "22"), strata_tag=tag)

    def test_reviewed_setup_changes_do_not_change_the_coder_projection(self):
        # The report's setup projection can finish; it still doesn't admit a v0.2.28 Flash-Next engine.
        old = self.plan(fixture("plan.py", "27"), "v0.2.27")
        new = self.plan(setup0228())
        self.assertEqual(old["expected_engine_flags"], new["expected_engine_flags"])
        self.assertEqual(old["config_keys"], new["config_keys"])

    def test_setup_projection_refuses_unreviewed_main_and_writer(self):
        source = setup0228()
        for old, new, message in (
            ("if a.set_source:", "if a.set_source or a.yes:", "stock terminal setup argv"),
            ("state_epoch.stamp(cfg)", "state_epoch.stamp({})", "stock fresh-config write_setup_config"),
        ):
            with self.subTest(boundary=message), self.assertRaisesRegex(watch.Incomplete, message):
                self.plan(source.replace(old, new, 1))

    def test_rejects_drift_in_the_newly_imported_epoch_module(self):
        epoch = "strata_control/state_epoch.py"
        source = fixture("state_epoch.py", "28")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / epoch
            path.parent.mkdir()
            path.write_text(source, encoding="utf-8")
            reviews = {epoch: watch.qwen4_source_reviews(TAG)[epoch]}
            with patch.dict(watch.QWEN4_SOURCE_REVIEWS, {TAG: reviews}):
                watch.qwen4_source_review(root, TAG)
                path.write_text(source.replace("CURRENT = 1", "CURRENT = 2"), encoding="utf-8")
                with self.assertRaisesRegex(watch.Incomplete, r"stock Qwen4 path changed: strata_control/state_epoch.py"):
                    watch.qwen4_source_review(root, TAG)
        with self.assertRaisesRegex(watch.Incomplete, "no reviewed stock Qwen4 sources"):
            watch.qwen4_source_reviews("v0.2.29")


ENGINE_TEXT = (b"q4lite: mixers state arena %.1f MiB for %d slot(s)\0"
               b"note: VRAM reserve %d -> %d MiB\0/q4lite-usage/%s.bin\0batch_slots=%d\0"
               b"PLE table: %s in RAM\0q4lite elastic: KV grows to %d cells (%d chunks from free card memory)\0"
               b"MTP drafter off\0the experts stay in the model file\0"
               b"forward_spec: speculative windows run in slot 0 only\0")
COMPONENT_KEY = ("0.2.28", "strata-q4-lite")


def component_fixture(root, text=ENGINE_TEXT):
    path = root / ARCHIVE
    payload = {name: b"runtime fixture" for name in ("strata.exe", "MSVCP140.dll", "VCRUNTIME140.dll", "VCRUNTIME140_1.dll")}
    payload["strata-q4-lite.exe"] = text
    build = BUILD | {"version": ENGINE_VERSION, "source": "packaging/build_cuda_windows.py", "commit": BUILD_COMMIT}
    pin = write_archive(path, members(build=build, payload=payload, version=ENGINE_VERSION, id="strata-q4-lite",
                                      shape="q4_lite", build_id=BUILD_COMMIT + "+cuda13.0"))
    pin["url"] = f"https://github.com/{watch.REPOS['strata']}/releases/download/{TAG}/{ARCHIVE}"
    component = inspect_archive(path, pin, format=Q4LITE_FORMAT)
    review = watch.COMPONENT_ENGINE_SOURCE_REVIEWS[COMPONENT_KEY] | {
        "archive_sha256": pin["sha256"], "manifest_sha256": component["pin"]["manifest_sha256"],
    }
    return pin, component, review


def stock_git(src, *args):
    if args[:1] == ("rev-parse",):
        return COMMIT + "\n"
    if args[:1] == ("diff",):
        return "engine/src/q4lite/q4_main.cpp\nengine/src/spec/suffix_drafter.cpp\nengine/tests/q4lite/q4_vision_gate.sh\n"
    if args[:1] == ("show",):
        return "2026-12-05\n"
    raise AssertionError(args)


class Engine0228(unittest.TestCase):
    def test_review_accepts_the_published_build_but_refuses_unlisted_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, component, review = component_fixture(root)
            with patch.object(watch, "git", side_effect=stock_git):
                report = watch.review_component_engine(root, TAG, COMMIT, component, root / ARCHIVE,
                                                       reviews={COMPONENT_KEY: review}, component_id="strata-q4-lite")
            self.assertEqual(report["status"], "source-diff-reviewed")

            def drift(src, *args):
                result = stock_git(src, *args)
                return result + "engine/unreviewed.cpp\n" if args[0] == "diff" else result

            with patch.object(watch, "git", side_effect=drift), self.assertRaisesRegex(watch.Incomplete, "engine sources"):
                watch.review_component_engine(root, TAG, COMMIT, component, root / ARCHIVE,
                                              reviews={COMPONENT_KEY: review}, component_id="strata-q4-lite")

    def test_review_refuses_binary_missing_slot_marker_even_with_matching_archive_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, component, review = component_fixture(root, ENGINE_TEXT.replace(b"mixers state arena", b"arena"))
            with patch.object(watch, "git", side_effect=stock_git), self.assertRaisesRegex(
                    watch.Incomplete, "marker missing or changed: mixers state arena"):
                watch.review_component_engine(root, TAG, COMMIT, component, root / ARCHIVE,
                                              reviews={COMPONENT_KEY: review}, component_id="strata-q4-lite")


class DraftQwen40228(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(directory)
        for folder in ("profiles", "releases", "routes", str(MATRIX.parent)):
            (self.root / folder).mkdir(parents=True)
        shutil.copyfile(watch.ROOT / MATRIX, self.root / MATRIX)
        self.predecessor = watch.ROOT / "profiles" / (PREDECESSOR + ".json")
        self.archive_pin, self.component, review = component_fixture(self.root)
        self.enterContext(patch.dict(watch.COMPONENT_ENGINE_SOURCE_REVIEWS, {COMPONENT_KEY: review}))
        self.enterContext(patch.object(watch, "git", side_effect=stock_git))
        self.enterContext(patch.object(watch, "qwen4_source_review"))  # Covered by real stock ASTs above and in admission.
        self.enterContext(patch.object(watch, "ROOT", self.root))
        self.use_fixture_tuple()
        self.omp = {"windows-x64": ("omp-windows-x64.exe", b"windows"),
                    "darwin-arm64": ("omp-darwin-arm64", b"darwin"),
                    "linux-x64": ("omp-linux-x64", b"linux")}
        repo = watch.REPOS["omp"]
        self.download_base = f"https://github.com/{repo}/releases/download/{OMP_TAG}/"
        self.downloads = {self.download_base + name: body for name, body in self.omp.values()}
        self.downloads[self.download_base + "SHA256SUMS.txt"] = "".join(
            f"{watch.sha256_bytes(body)}  {name}\n" for name, body in self.omp.values()).encode()
        gh = f"{watch.GITHUB}/repos/{repo}"
        self.api = watch.API(transport=FixtureTransport({
            f"{gh}/git/ref/tags/{OMP_TAG}": ({"object": {"type": "commit", "sha": OMP_COMMIT}}, {}),
            f"{gh}/releases/tags/{OMP_TAG}": (
                {"id": 42, "draft": False, "prerelease": False, "tag_name": OMP_TAG}, {}),
            f"{gh}/releases/42/assets?per_page=100": ([
                {"name": name, "size": len(body), "digest": "sha256:" + watch.sha256_bytes(body),
                 "browser_download_url": self.download_base + name} for name, body in self.omp.values()
            ], {}),
        }))

    def use_fixture_tuple(self):
        if hasattr(qwen4, "tuple_row"):
            row = qwen4.tuple_row(TAG)
            self.enterContext(patch.dict(qwen4.TUPLES, {TAG: replace(
                row, component=self.component["pin"], artifacts=row.artifacts | {"engine_archive": self.archive_pin})}))
            return
        # While the two worktrees are separate, stub only the forthcoming Qwen4 tuple contract.
        old_setup, old_artifacts, old_validate = qwen4.setup_args, qwen4.artifacts, qwen4.validate
        self.enterContext(patch.object(qwen4, "tuple_row", create=True, return_value=SimpleNamespace(
            commit=COMMIT, engine_version=ENGINE_VERSION, package=ARCHIVE, component=self.component["pin"],
            slots=True, contexts=(131072, 262144, 524288, 1048576))))
        self.enterContext(patch.object(qwen4, "artifacts", side_effect=lambda tag=qwen4.TAG:
                                        old_artifacts() if tag == qwen4.TAG else {"engine_archive": self.archive_pin}))

        def setup_args(build, gpu, context=131072, parallel=None):
            setup = old_setup(build, gpu, context)
            return setup if parallel is None else setup | {"parallel": parallel}

        self.enterContext(patch.object(qwen4, "setup_args", side_effect=setup_args))
        self.enterContext(patch.object(qwen4, "validate", side_effect=lambda data:
                                       old_validate(data) if data["strata"]["tag"] == qwen4.TAG else []))

    def cli(self, *args, direct=False):
        argv = ["draft-qwen4", "--anonymous", "--from", str(self.predecessor), "--strata-tag", TAG,
                "--omp-tag", OMP_TAG, "--strata-src", str(self.root), "--engine-archive", str(self.root / ARCHIVE),
                "--context", "1048576", "--parallel", "4", *args]
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            if direct:
                opener = DownloadTransport(self.downloads).open
                inventory = watch.DownloadInventory(self.root, opener=opener, resolve_tag=lambda *_: (OMP_COMMIT, None))
                # A direct draft must not discover credentials or fall back to REST.
                with patch.object(watch, "DownloadInventory", return_value=inventory), patch.object(
                        watch, "auth_token", side_effect=AssertionError("credentials are out of bounds")):
                    code = watch.main([*argv, "--no-github-api"])
            else:
                with patch.object(watch, "API", return_value=self.api):
                    code = watch.main(argv)
        return code, json.loads(out.getvalue())

    def test_cli_binds_slotted_profile_and_studio_route_without_qualification(self):
        code, result = self.cli("--studio-route")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["predecessor"], PREDECESSOR)
        self.assertEqual(result["profile"], f"profiles/{SERVER}.json")
        manifest = self.root / result["manifest"]
        self.assertEqual(verify_release.verify(manifest)["errors"], [])
        self.assertTrue(verify_release.verify(manifest, require_ready=True)["errors"])
        self.assertEqual(result["route"], f"routes/{ROUTE}.json")
        route = load_route(self.root / result["route"], profiles_dir=self.root / "profiles")
        profile = route.main
        self.assertEqual(profile.data["strata"]["setup_args"]["parallel"], 4)
        self.assertEqual(profile.data["omp"]["context_window"], 1048576)
        self.assertIn("1,048,576-token context, 4 request slots", profile.data["description"])
        self.assertEqual(profile.data["omp"]["source_commit"], OMP_COMMIT)
        for platform, (_, body) in self.omp.items():
            self.assertEqual(profile.data["omp"]["artifacts"][platform]["sha256"], watch.sha256_bytes(body))
        with patch.object(verify_release, "load_route", partial(load_route, profiles_dir=self.root / "profiles")):
            receipt_state = verify_release.verify(self.root / result["route_manifest"])
        self.assertEqual(receipt_state["errors"], [])
        self.assertEqual(receipt_state["gates"], {"not_run": 1})

    def test_no_api_produces_the_same_draft_without_overwriting_it(self):
        created, first = self.cli()
        retried, direct = self.cli(direct=True)
        self.assertEqual((created, retried), (0, 0), (first, direct))
        self.assertEqual(first, direct)

    def test_no_api_refuses_corrupt_omp_bytes_before_writing_a_profile(self):
        self.downloads[self.download_base + "omp-darwin-arm64"] = b"not its published bytes"
        code, result = self.cli(direct=True)
        self.assertEqual(code, 2, result)
        self.assertIn("OMP omp-darwin-arm64 bytes differ from SHA256SUMS.txt", result["error"])
        self.assertFalse((self.root / "profiles" / (SERVER + ".json")).exists())

    def test_route_conflict_leaves_server_and_existing_route_untouched(self):
        route = self.root / "routes" / (ROUTE + ".json")
        route.write_bytes(b"an existing route")
        code, result = self.cli("--studio-route")
        self.assertEqual(code, 2, result)
        self.assertIn("nothing overwritten", result["error"])
        self.assertEqual(route.read_bytes(), b"an existing route")
        self.assertFalse((self.root / "profiles" / (SERVER + ".json")).exists())
