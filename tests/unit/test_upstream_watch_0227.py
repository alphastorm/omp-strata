"""Plan and admit the stock v0.2.27 Flash-Next lanes without a GPU or a network."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from omp_strata.profile import engine_env_group_values
from scripts import upstream_watch as watch
from tests.unit.test_component_engine import BUILD, members, write_archive
from tests.unit.test_upstream_watch import DownloadTransport, FixtureTransport
from tests.unit.test_upstream_watch_0216 import FIXTURES, fixture

APP_TAG = "v0.2.27"
ENGINE_TAG = "v0.2.25"
ENGINE_RELEASE = "781d7d55abe30e99eb9394a8601f68536cf99f6c"
ARCHIVE = "strata-engine-0.1.73-windows-x86_64-cuda-cuda13.tar.gz"
LOCK = "locks/strata-python-cp313-win_amd64-strata0.2.27.txt"


class StockPlan0227(unittest.TestCase):
    def plan(self, version="27", *, source=None, **options):
        return watch.stock_plan(fixture("plan.py", version) if source is None else source, **({
            "family": "coder", "model": "IQ1_M", "ram": 45, "vram": 31.8, "context": 131072,
            "engine_version": (0, 1, 73 if version == "27" else 70), "strata_tag": f"v0.2.{version}",
            "setup_config_source": fixture("setup_config.py", "22"),
        } | options))

    def test_stock_plans_match_all_four_predecessors_byte_for_byte(self):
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
                self.assertEqual(watch.json_bytes(self.plan("23", **options)), watch.json_bytes(self.plan(**options)))

    def test_refuses_changed_engine_routing_or_shape_write(self):
        source = fixture("plan.py", "27")
        for before, after, refusal in (
            ('return "component:strata-engine" if CONTROL else str(eng / EXE)',
             'return "component:strata-engine"', "engine_exe"),
            ('if SHAPE_ENGINE.get("title") and SHAPE_ENGINE.get("shape")',
             'if not SHAPE_ENGINE.get("title") and SHAPE_ENGINE.get("shape")', "fresh-config write_setup_config"),
            ("elif not a.gguf_dir:\n        fetch_gguf_shards(",
             "elif a.gguf_dir:\n        fetch_gguf_shards(", "staged-input path"),
        ):
            with self.subTest(refusal=refusal), self.assertRaisesRegex(watch.Incomplete, refusal):
                self.plan(source=source.replace(before, after, 1))

    def test_new_lock_requires_zstandard_alongside_monitor_and_cuda_pins(self):
        # Both stock releases keep the same runtime_packages helpers and native pip caller as v0.2.16.
        runtime_source = fixture("plan.py", "16")
        req = fixture("requirements.txt", "27")
        prior_req = "\n".join(line for line in req.splitlines() if not line.startswith("zstandard=="))
        monitor = fixture("requirements_monitor.txt", "13")
        files = {"old:terminal/requirements.txt": prior_req, "new:terminal/requirements.txt": req,
                 "old:terminal/requirements-monitor.txt": monitor, "new:terminal/requirements-monitor.txt": monitor}
        names = ("CUDA_WHEELS", "PY_PACKAGES")
        constants, prior = (watch.literal_constants(fixture("plan.py", v), names) for v in ("27", "23"))
        lock = (watch.ROOT / LOCK).read_text()
        with patch.object(watch, "git", side_effect=lambda _src, _op, spec: files[spec]):
            def review(text):
                return watch.dependency_review(None, "old", "new", constants, prior, new_lock=(LOCK, text, "3.13"),
                                               source=runtime_source, prior_source=runtime_source,
                                               old_tag="v0.2.23", candidate_tag=APP_TAG)
            self.assertEqual(["zstandard==0.25.0"], review(lock)["added"])
            with self.assertRaisesRegex(watch.Incomplete, "does not pin exactly stock runtime requirements"):
                review((watch.ROOT / LOCK.replace("0.2.27", "0.2.11")).read_text())


class Sm86Table0227(unittest.TestCase):
    def review(self, source, *, vram=24 * 1024):
        expected = engine_env_group_values("0.1.70")["sm86_table"]
        watch._check_engine_env_table("0.2.27", "sm86_table", expected, {
            "src/core/nv_defaults.cpp": source, watch.SM86_HEADER: fixture("nv_defaults.hpp", "22"),
        }, vram)

    def test_keeps_the_flash_next_table_only_above_the_vram_boundary(self):
        source = fixture("nv_defaults.cpp", "27")
        self.review(source, vram=16 * 1024 + 1)
        with self.assertRaisesRegex(watch.Incomplete, "over 16 GiB"):
            self.review(source, vram=16 * 1024)

    def test_refuses_missing_repeated_or_changed_conditional_and_changed_flash_next_tail(self):
        source = fixture("nv_defaults.cpp", "27")
        start = source.index("#ifdef STRATA_Q4_OPT")
        stop = source.index("#endif", start) + len("#endif")
        guarded = source[start:stop]
        for before, after in (
            (guarded, ""), (guarded, guarded + "\n" + guarded),
            ("#ifdef STRATA_Q4_OPT", "#ifndef STRATA_Q4_OPT"),
            ('{"STRATA_SMALL_UNR", "3"}', '{"STRATA_SMALL_UNR", "2"}'),
            ('{"STRATA_VERIFY_DEVICE_HITS", "1"}', '{"STRATA_VERIFY_DEVICE_HITS", "0"}'),
        ):
            with self.subTest(before=before.splitlines()[0]), self.assertRaisesRegex(watch.Incomplete, "sm_86 table"):
                self.review(source.replace(before, after, 1))


class MappedReleaseAssets0227(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.names = json.loads(fixture("assets.json", "27"))
        self.base = f"{watch.GITHUB}/repos/{watch.REPOS['strata']}"

    def api(self, release_commit=ENGINE_RELEASE):
        responses = {}
        for release_id, (tag, commit) in enumerate(((APP_TAG, "a" * 40), (ENGINE_TAG, release_commit)), 1):
            assets = [{"name": name, "state": "uploaded", "id": i, "size": 1, "digest": "sha256:" + "c" * 64,
                       "browser_download_url": f"https://github.com/{watch.REPOS['strata']}/releases/download/{tag}/{name}"}
                      for i, name in enumerate(self.names[tag], 1)]
            row = {"tag_name": tag, "id": release_id, "assets": assets, "draft": False,
                   "prerelease": False, "immutable": False, "published_at": "2026-12-04T20:03:19Z"}
            responses.update({
                f"{self.base}/releases/tags/{tag}": (row, {}),
                f"{self.base}/releases/{release_id}": (row, {}),
                f"{self.base}/releases/{release_id}/assets?per_page=100": (assets, {}),
                f"{self.base}/git/ref/tags/{tag}": ({"object": {"type": "commit", "sha": commit}}, {}),
            })
        return watch.API(FixtureTransport(responses))

    def check(self, **kwargs):
        return watch.draft(self.api(**kwargs), self.root, None, strata_tag=APP_TAG, omp_tag=None,
                           profile_id=None, strata_src=None, variant="cuda13", check=True)

    def test_check_uses_mapped_release_not_the_later_control_or_another_engine_version(self):
        self.names[ENGINE_TAG].append(ARCHIVE.replace("0.1.73", "0.1.72"))
        result = self.check()
        self.assertEqual(APP_TAG, result["source_release"]["tag"])
        self.assertIn("strata-control-0.1.74.4-windows-x86_64.zip",
                      {row["name"] for row in result["source_release"]["assets"]})
        self.assertEqual(ENGINE_TAG, result["engine_source_release"]["tag"])
        self.assertEqual("0.1.73", result["assets"]["component_version"])
        self.assertEqual(f"https://github.com/{watch.REPOS['strata']}/releases/download/{ENGINE_TAG}/{ARCHIVE}",
                         result["assets"]["engine"]["url"])

    def test_app_asset_is_not_a_fallback_if_the_mapped_asset_is_missing_or_tag_moves(self):
        with self.assertRaisesRegex(watch.Incomplete, "mapped engine release differs"):
            self.check(release_commit="b" * 40)
        self.names[APP_TAG].append(ARCHIVE)
        self.names[ENGINE_TAG].remove(ARCHIVE)
        with self.assertRaisesRegex(watch.Incomplete, "component tarball is missing"):
            self.check()

    def test_checksum_discovery_verifies_the_archive_from_only_the_mapped_inventory(self):
        repo = watch.REPOS["strata"]
        url = f"https://github.com/{repo}/releases/download/"
        body = b"component archive fixture"
        digest = watch.sha256_bytes(body)
        docs = {}
        for tag in (APP_TAG, ENGINE_TAG):
            manifest = watch.json_bytes({"version": tag.removeprefix("v"), "platforms": {},
                                         "pub_date": "2026-12-04T20:03:19Z"})
            prefix = f"{url}{tag}/"
            docs[prefix + "latest.json"] = manifest
            sums = f"{watch.sha256_bytes(manifest)} *latest.json\n"
            if tag == ENGINE_TAG:
                sums += f"{digest} *{ARCHIVE}\n"
                docs[prefix + ARCHIVE] = body
            docs[prefix + "SHA256SUMS.txt"] = sums.encode()
        transport = DownloadTransport(docs)
        downloads = watch.DownloadInventory(
            self.root, variant="cuda13", opener=transport.open,
            resolve_tag=lambda _repo, tag: (ENGINE_RELEASE if tag == ENGINE_TAG else "a" * 40, None))
        app, engine, selected = watch._strata_release_assets(
            watch.API(FixtureTransport({}), allow_github=False), APP_TAG,
            platform="windows-x86_64", backend="cuda", variant="cuda13", downloads=downloads)
        self.assertEqual((APP_TAG, ENGINE_TAG), (app["tag"], engine["tag"]))
        pin = watch.artifact_pin(engine, selected["engine"])
        self.assertEqual((len(body), digest, f"{url}{ENGINE_TAG}/{ARCHIVE}"),
                         (pin["bytes"], pin["sha256"], pin["url"]))
        self.assertEqual(body, downloads.archive_path.read_bytes())


class ComponentReview0227(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.src = self.root / "source"
        self.src.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.com")
        self.git("config", "user.name", "Fixture")
        self.ling = self.src / "engine/src/ling32/ling32_main.cpp"
        self.ling.parent.mkdir(parents=True)
        self.ling.write_text("int ling_layers = 10;\n")
        self.build = self.commit_tree()[:12]
        self.ling.write_text("int ling_layers = 12;\n")
        self.release = self.commit_tree()
        self.git("tag", ENGINE_TAG)
        self.other = self.src / "engine/another_entrypoint.cpp"
        self.other.write_text("int runtime_major = 13;\n")
        self.app = self.commit_tree()
        self.archive = self.root / ARCHIVE

    def git(self, *args):
        return watch.git(self.src, *args).strip()

    def commit_tree(self):
        self.git("add", ".")
        self.git("-c", "core.hooksPath=/dev/null", "commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def review(self, payload, **pin_changes):
        build_id = f"{self.build}+cuda13.0"
        files = members(build=BUILD | {"version": "0.1.73", "commit": self.build},
                        payload={"strata.exe": payload, "helper.dll": b"old-flag"},
                        version="0.1.73", build_id=build_id)
        artifact = write_archive(self.archive, files)
        component = watch.inspect_archive(self.archive, artifact)
        key = ("0.2.27", "strata-engine")
        row = watch.COMPONENT_ENGINE_SOURCE_REVIEWS[key] | {
            "build_commit": self.build, "build_id": build_id, "release_commit": self.release,
            "archive_sha256": artifact["sha256"], "manifest_sha256": component["pin"]["manifest_sha256"],
            "present": {"reviewed startup": 2}, "absent": ("old-flag",),
        } | pin_changes
        return watch.review_component_engine(self.src, APP_TAG, self.app, component, self.archive, reviews={key: row})

    def test_diff_is_against_mapped_release_and_still_requires_archive_markers(self):
        payload = b"reviewed startup\0reviewed startup"
        self.assertEqual("source-diff-reviewed", self.review(payload)["status"])
        for bad in (b"reviewed startup", payload + b"\0old-flag"):
            with self.subTest(payload=bad), self.assertRaisesRegex(watch.Incomplete, "marker missing or changed"):
                self.review(bad)
        self.git("tag", "-f", ENGINE_TAG, self.app)
        with self.assertRaisesRegex(watch.Incomplete, "mapped engine tag differs"):
            self.review(payload)
        with self.assertRaisesRegex(watch.Incomplete, "differ in reviewed engine sources"):
            self.review(payload, release_commit=self.app)
