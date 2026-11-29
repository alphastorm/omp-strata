"""Stock v0.2.23 planning and review boundaries; no stock imports or network."""
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import upstream_watch as watch
from tests.unit.test_component_engine import BUILD, members, write_archive
from tests.unit.test_upstream_watch_0216 import FIXTURES, fixture


class StockPlan0223(unittest.TestCase):
    def plan(self, version="23", *, source=None, **options):
        return watch.stock_plan(fixture("plan.py", version) if source is None else source, **({
            "family": "coder", "model": "IQ1_M", "ram": 45, "vram": 31.8, "context": 131072,
            "engine_version": (0, 1, 70 if version == "23" else 69), "strata_tag": f"v0.2.{version}",
            "setup_config_source": fixture("setup_config.py", "22"),
        } | options))

    def test_stock_plans_keep_all_four_lanes_byte_identical(self):
        inventory = json.loads((FIXTURES / "strata_0_1_42_gpu_inventory.json").read_text())
        for lane, options in (
            ("131K", {}),
            ("262K", {"context": 262144, "kv_streaming": "off"}),
            ("PRO", dict(family="qwen", model="IQ3_S", context=262144, ram=192, vram=95.5,
                         parallel=4, cpu_cores=(8, 16), kv_streaming="off")),
            ("pair", dict(family="qwen", model="IQ3_S", context=262144, ram=128, vram=None,
                          gpu_roles={0: "main", 1: "helper"}, layer_split="24", gpu_inventory=inventory)),
        ):
            with self.subTest(lane=lane):
                self.assertEqual(watch.json_bytes(self.plan("22", **options)), watch.json_bytes(self.plan(**options)))

    def test_refuses_drift_in_the_official_local_file_and_fresh_write_paths(self):
        source = fixture("plan.py", "23")
        for before, after, refusal in (
            ('_CUSTOM: dict = {}', '_CUSTOM: dict = {"label": "unexpected"}', "staged-input path"),
            ('_OWN_FIRST: Path | None = None', '_OWN_FIRST: Path | None = Path("other.gguf")', "staged-input path"),
            ('    if not custom_requested(a):\n        return official',
             '    if False:\n        return official', "staged-input path"),
            ('    first = folder / model_file(fam, model, 1)',
             '    first = folder / model_file(fam, model, 2)', "staged-input path"),
            ('if first.exists() and not _CUSTOM else None', 'if not first.exists() else None', "staged-input path"),
            ('    add_custom_fields(cfg)', '    add_custom_fields({})', "fresh-config write_setup_config"),
        ):
            with self.subTest(change=before):
                self.assertIn(before, source)
                with self.assertRaisesRegex(watch.Incomplete, refusal):
                    self.plan(source=source.replace(before, after, 1))

    def test_reviewed_prescan_pin_is_not_permission_to_evaluate_family_sizes(self):
        # Simulate a later reviewer pinning a changed guard. Exercise the planner, not the sentinel in isolation.
        tree = ast.parse(fixture("plan.py", "23"))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        guard = next(n for n in main.body if isinstance(n, ast.If)
                     and any(isinstance(p, ast.Name) and p.id == "sizes_of_family" for p in ast.walk(n.test)))
        digest = lambda n: watch.reviewed_hash(ast.Module(body=[n], type_ignores=[]))
        original_digest = digest(guard)
        guard.test = ast.parse("sizes_of_family({})", mode="eval").body
        changed_source = ast.unparse(tree)
        review = watch.TERMINAL_SETUP_REVIEWS[(0, 2, 23)]
        changed = review | {
            "entry": (watch.reviewed_hash(main), review["entry"][1]),
            "guards": {k: v for k, v in review["guards"].items() if k != original_digest}
            | {digest(guard): "feed pre-scan"},
        }
        with patch.dict(watch.TERMINAL_SETUP_REVIEWS, {(0, 2, 23): changed}), \
                self.assertRaisesRegex(watch.Incomplete, "feed pre-scan reached sizes_of_family"):
            self.plan(source=changed_source)


class ServerReview0223(unittest.TestCase):
    server = ("CONVERSATION_CACHE_MIN_TOKENS_DEFAULT = 1024\n"
              "def child_env(cfg):\n"
              "    env, pw = {}, cfg['workers']\n"
              "    env['OMP_NUM_THREADS'] = str(pw)\n"
              "    return env\n")
    speed = "strata_control/speed_switches.py"
    cache = "strata_control/conversation_cache_size.py"
    custom = "strata_control/custom_models.py"

    def setUp(self):
        self.files = {
            "serve/server.py": self.server,
            self.speed: 'ENGINE_START_DEFAULTS = {"STRATA_ROUTE_TAIL_SKIP": "0"}',
            self.cache: "ENGINE_AUTO_CAP_MIB = 8192\nCEILING_MIB = 131072\nSTEP_MIB = 256\nSHARE_OF_TOTAL = 0.25",
        }

    def row(self, engine, paths):
        return {
            "engine": engine, "roots": ("child_env",), "imports": None, "modules": {}, "env_constants": {},
            "functions": {"child_env": watch.reviewed_hash(ast.parse(self.server).body[1])},
            "sources": {path: watch.reviewed_hash(ast.parse(self.files[path])) for path in paths},
        }

    def review(self, tag, engine, reviews):
        def show(_, operation, spec):
            self.assertEqual(operation, "show")
            path = spec.removeprefix("commit:")
            return "" if path == "engine/" + watch.SM86_HEADER else self.files[path.removeprefix("terminal/")]
        with patch.dict(watch.SERVER_REVIEWS, reviews, clear=True), \
                patch.object(watch, "git_blob", side_effect=lambda src, commit, path:
                             self.files.get(path.removeprefix("terminal/"))), \
                patch.object(watch, "git", side_effect=show):
            return watch.source_server_review(None, "commit", engine, (), strata_tag=tag)

    def test_missing_later_pin_keeps_the_predecessor_review_a_match(self):
        self.files[self.custom] = "CUSTOM = None"
        reviews = {
            "0.2.22": self.row("0.1.69", (self.speed, self.cache)),
            "0.2.23": self.row("0.1.70", (self.speed, self.cache, self.custom)),
        }
        del self.files[self.custom]
        self.assertEqual("0.2.22", self.review("v0.2.22", "0.1.69", reviews))
        with self.assertRaisesRegex(watch.Incomplete, r"terminal/strata_control/custom_models\.py"):
            self.review("v0.2.23", "0.1.70", reviews)

    def test_matching_0223_source_still_has_to_agree_with_the_start_constants(self):
        self.files[self.custom] = "CUSTOM = None"
        predecessor = self.row("0.1.69", (self.custom,))
        del self.files[self.custom]

        def review():
            return self.review("v0.2.23", "0.1.70", {
                "0.2.22": predecessor,
                "0.2.23": self.row("0.1.70", (self.speed, self.cache)),
            })
        self.assertEqual("0.2.23", review())
        self.files[self.speed] = self.files[self.speed].replace('"0"', '"7"')
        with self.assertRaisesRegex(watch.Incomplete, "stock start constant ENGINE_START_DEFAULTS"):
            review()


class ReleaseAssets0223(unittest.TestCase):
    def test_post_reupload_inkling_assets_do_not_change_native_qwen_selection(self):
        names = json.loads((FIXTURES / "strata_0_2_23_assets.json").read_text())
        selected = watch.select_strata_assets({"assets": [{"name": name} for name in names]}, variant="cuda13")
        self.assertEqual(("0.1.70", "strata-engine-0.1.70-windows-x86_64-cuda-cuda13.tar.gz"),
                         (selected["component_version"], selected["engine"]["name"]))


class ComponentEngineReview0223(unittest.TestCase):
    tag = "v0.2.23"
    archive_name = "strata-engine-0.1.70-windows-x86_64-cuda-cuda13.tar.gz"
    build_commit = "ebda56cbaa19"

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.archive = root / self.archive_name
        self.src = root / "source"
        self.src.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.com")
        self.git("config", "user.name", "Fixture")
        self.engine = self.src / "engine"
        self.engine.mkdir()
        (self.engine / "launch.cpp").write_text("const int workers = 4;\n")
        self.commit = self.commit_tree()

    def git(self, *args):
        return watch.git(self.src, *args).strip()

    def commit_tree(self):
        self.git("add", ".")
        self.git("-c", "core.hooksPath=/dev/null", "commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def build(self, payload, *, build_commit=build_commit):
        build_id = f"{build_commit}+cuda13.0"
        files = members(build=BUILD | {"version": "0.1.70", "commit": build_commit},
                        payload={"strata.exe": payload, "other.dll": b"mark\0mark"}, version="0.1.70", build_id=build_id)
        pin = write_archive(self.archive, files)
        component = watch.inspect_archive(self.archive, pin)
        row = {"kind": "unpublished", "build_commit": build_commit, "build_id": build_id, "archive": self.archive.name,
               "archive_sha256": pin["sha256"], "manifest_sha256": component["pin"]["manifest_sha256"],
               "member": "strata.exe", "present": {"mark": 2}, "absent": ("engine=0.1.69",),
               "diff_allowed_if_resolved": set()}
        return component, row

    def review(self, component, row, commit=None):
        return watch.review_component_engine(self.src, self.tag, commit or self.commit, component, self.archive,
                                             reviews={"0.2.23": row})

    def test_real_review_refuses_a_predecessor_build_and_an_unknown_future_tag(self):
        component, _ = self.build(b"mark\0mark", build_commit="a5bfe0369bfb")
        for tag, refusal in ((self.tag, "not the reviewed unpublished build"),
                             ("v0.2.24", r"no reviewed component engine source review for v0\.2\.24")):
            with self.subTest(tag=tag), self.assertRaisesRegex(watch.Incomplete, refusal):
                watch.review_component_engine(self.src, tag, self.commit, component, self.archive)

    def test_unpublished_review_requires_both_digests_and_reports_the_boundary(self):
        component, row = self.build(b"mark\0mark")
        result = self.review(component, row)
        self.assertEqual("unpublished-build-reviewed", result["status"])
        self.assertEqual(2, result["markers_checked"])
        self.assertIn("not a source-to-binary attestation", result["note"])
        for field, refusal in (("archive_sha256", "archive SHA-256"), ("manifest_sha256", "manifest SHA-256")):
            with self.subTest(field=field), self.assertRaisesRegex(watch.Incomplete, refusal):
                self.review(component, row | {field: "0" * 64})

    def test_marker_removed_duplicated_or_forbidden_refuses_even_with_matching_digests(self):
        for payload, marker in ((b"mark", "mark"), (b"mark\0mark\0mark", "mark"),
                                (b"mark\0mark\0engine=0.1.69", r"engine=0\.1\.69")):
            with self.subTest(payload=payload):
                component, row = self.build(payload)
                with self.assertRaisesRegex(watch.Incomplete, f"marker missing or changed: {marker}"):
                    self.review(component, row)

    def test_resolved_build_requires_an_exact_engine_tree_and_still_checks_archive(self):
        component, row = self.build(b"mark\0mark", build_commit=self.commit[:12])
        (self.src / "README.md").write_text("Outside the engine tree.\n")
        outside_change = self.commit_tree()
        resolved = self.review(component, row, outside_change)
        self.assertEqual("source-diff-reviewed (build commit resolved)", resolved["status"])
        self.assertIn("update UPSTREAM.md", resolved["note"])
        with self.assertRaisesRegex(watch.Incomplete, "archive SHA-256"):
            self.review(component, row | {"archive_sha256": "0" * 64}, outside_change)
        (self.engine / "launch.cpp").write_text("const int workers = 2;\n")
        with self.assertRaisesRegex(watch.Incomplete, r"now resolves and engine/ differs from v0\.2\.23"):
            self.review(component, row, self.commit_tree())

    def test_streaming_counts_each_occurrence_once_and_only_in_the_engine_member(self):
        self.build(b"aaa\0mark\0long marker\0mark")
        with patch.object(watch, "CHUNK", 2):
            self.assertEqual({"aa": 1, "mark": 3, "long marker": 1, "absent": 0},
                             watch.archive_member_marker_counts(self.archive, "strata.exe",
                                                                ("aa", "mark", "long marker", "absent")))
