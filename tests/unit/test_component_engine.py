"""Stock engine component inspection and staging, including published archives when available locally."""
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from omp_strata import engine_component as ec
from omp_strata import dsv41
from omp_strata.common import IntegrityError

VERSION = "0.1.46"
NAME = ec.archive_name(VERSION, "windows-x86_64", "cuda", "cuda13")
BUILD = {"version": VERSION, "source": "f-021-rel", "commit": "a7bdbfdabc9a", "archs": [75, 86, 89, 120],
         "ptx": True, "cuda": "13.0", "portable": True}
PAYLOAD = {"strata.exe": b"engine", "strata_kq.dll": b"kq", "cublas64_13.dll": b"cublas"}


def manifest_for(files: dict[str, bytes], **override) -> dict:
    data = {"schema_version": 2, "id": "strata-engine", "name": "strata-engine", "version": VERSION,
            "platform": "windows-x86_64", "backend": "cuda", "variant": "cuda13", "archs": ["sm_86", "sm_120"],
            "min_driver": {"nvidia": "580.65"}, "build_id": "a7bdbfdabc9a+cuda13.0", "entrypoint": "strata.exe",
            "files": [{"path": n, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)} for n, b in files.items()],
            "signature": {"alg": "ed25519", "key_id": "k", "value": "unverified"}}
    data.update(override)
    return data


def write_archive(path: Path, members: dict[str, bytes], *, links: tuple[str, ...] = (),
                  directories: tuple[str, ...] = ()) -> dict:
    with tarfile.open(path, "w:gz") as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        for name in links:
            info = tarfile.TarInfo(name)
            info.type = tarfile.SYMTYPE
            info.linkname = "strata.exe"
            tar.addfile(info)
        for name in directories:
            info = tarfile.TarInfo(name)
            info.type = tarfile.DIRTYPE
            tar.addfile(info)
    raw = path.read_bytes()
    return {"url": f"https://github.com/Niko1221/Strata/releases/download/v0.2.1/{path.name}", "file": path.name,
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "sha256_source": "test"}


def members(build=BUILD, payload=PAYLOAD, **manifest_override) -> dict[str, bytes]:
    files = {**payload, "BUILD.json": json.dumps(build).encode()}
    return {**files, ec.MANIFEST: json.dumps(manifest_for(files, **manifest_override)).encode()}


class ArchiveCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.archive = self.dir / NAME

    def build(self, contents, **kw) -> dict:
        return write_archive(self.archive, contents, **kw)


class ComponentArchive(ArchiveCase):
    def test_inspection_derives_the_profile_pin_from_the_manifest_and_build(self):
        contents = members()
        artifact = self.build(contents)
        found = ec.inspect_archive(self.archive, artifact)
        self.assertEqual(found["engine_version"], VERSION)
        self.assertEqual(found["pin"], {"format": "tar.gz", "platform": "windows-x86_64", "backend": "cuda",
                                        "variant": "cuda13",
                                        "manifest_sha256": hashlib.sha256(contents[ec.MANIFEST]).hexdigest(),
                                        "build_id": "a7bdbfdabc9a+cuda13.0", "build_source": "f-021-rel",
                                        "build_commit": "a7bdbfdabc9a"})
        self.assertEqual(found["min_driver"], {"nvidia": "580.65"})

    def test_archive_bytes_must_match_the_artifact_pin(self):
        artifact = self.build(members())
        with self.assertRaises(IntegrityError):
            ec.inspect_archive(self.archive, {**artifact, "sha256": "0" * 64})

    def test_members_must_be_exactly_the_manifest_files(self):
        unlisted = members()
        unlisted["extra.dll"] = b"not in the manifest"
        listed_missing = members()
        del listed_missing["strata_kq.dll"]
        for contents in (unlisted, listed_missing):
            with self.subTest(names=sorted(contents)), self.assertRaises(IntegrityError):
                ec.inspect_archive(self.archive, self.build(contents))

    def test_member_bytes_must_match_the_manifest(self):
        contents = members()
        contents["strata.exe"] = b"tampered"  # same manifest, different bytes
        with self.assertRaises(IntegrityError):
            ec.inspect_archive(self.archive, self.build(contents))

    def test_links_nested_paths_and_case_folded_duplicates_are_refused(self):
        cases = {"link": dict(contents=members(), links=("evil.dll",)),
                 "nested": dict(contents={**members(), "sub/strata.exe": b"x"}),
                 "traversal": dict(contents={**members(), "../strata.exe": b"x"}),
                 "case": dict(contents={**members(), "STRATA.EXE": b"x"})}
        for label, case in cases.items():
            with self.subTest(label), self.assertRaises(IntegrityError):
                ec.inspect_archive(self.archive, self.build(case["contents"], links=case.get("links", ())))

    def test_license_paths_must_form_a_unique_flat_directory(self):
        for paths in (("licenses/deep/notice.txt",), ("licenses/../notice.txt",), (r"licenses\notice.txt",),
                      ("docs/notice.txt",), ("licenses/notice.txt", "licenses/NOTICE.txt"),
                      ("LICENSES", "licenses/notice.txt")):
            with self.subTest(paths=paths), self.assertRaises(IntegrityError):
                contents = members(payload=PAYLOAD | dict.fromkeys(paths, b"license"))
                ec.inspect_archive(self.archive, self.build(contents))
        contents = members(payload=PAYLOAD | {"licenses": b"", "licenses/notice.txt": b"license"})
        del contents["licenses"]
        with self.assertRaises(IntegrityError):
            ec.inspect_archive(self.archive, self.build(contents, directories=("licenses",)))

    def test_manifest_refuses_case_collisions_without_relying_on_the_tar_listing(self):
        manifest = manifest_for(PAYLOAD | {"BUILD.json": b"{}", "licenses/notice.txt": b"a",
                                           "licenses/NOTICE.txt": b"b"})
        with self.assertRaises(IntegrityError):
            ec._manifest_files(manifest, platform="windows-x86_64", backend="cuda", variant="cuda13")

    def test_build_and_manifest_identity_outside_the_lane_are_refused(self):
        cases = {"local build": members(build={**BUILD, "source": "local"}),
                 "build version": members(build={**BUILD, "version": "0.1.45"}),
                 "variant": members(variant="cuda12"),
                 "control runtime": members(min_runtime="0.1.46"),
                 "entrypoint": members(entrypoint="strata-vision.exe")}
        for label, contents in cases.items():
            with self.subTest(label), self.assertRaises(IntegrityError):
                ec.inspect_archive(self.archive, self.build(contents))

    def test_artifact_file_name_must_name_the_component_version(self):
        artifact = self.build(members())
        with self.assertRaises(IntegrityError):
            ec.inspect_archive(self.archive, {**artifact, "file": ec.archive_name("0.1.45", "windows-x86_64",
                                                                                  "cuda", "cuda13")})


class Staging(ArchiveCase):
    def setUp(self):
        super().setUp()
        self.artifact = self.build(members())
        self.pin = ec.inspect_archive(self.archive, self.artifact)["pin"]
        self.engine = self.dir / "root/runtime/strata/engine"

    def stage(self, pin=None):
        return ec.stage(self.archive, self.engine, self.artifact, pin or self.pin, engine_version=VERSION)

    def test_stage_writes_exactly_the_component_files_and_reuses_them(self):
        build = self.stage()
        self.assertEqual(build["source"], "f-021-rel")
        self.assertEqual(sorted(p.name for p in self.engine.iterdir()), sorted(members()))
        self.assertEqual((self.engine / "strata.exe").read_bytes(), b"engine")
        self.assertEqual(self.stage(), build)
        self.assertEqual(sorted(p.name for p in self.engine.parent.iterdir()), ["engine"])

    def test_a_pin_the_archive_does_not_match_stages_nothing(self):
        for key, value in (("manifest_sha256", "0" * 64), ("build_commit", "0123456"), ("build_id", "other")):
            with self.subTest(key), self.assertRaises(IntegrityError):
                self.stage({**self.pin, key: value})
            self.assertFalse(self.engine.exists())
        self.assertEqual(list(self.engine.parent.iterdir()) if self.engine.parent.exists() else [], [])

    def test_staged_licenses_are_hashed_and_matched_by_full_path(self):
        contents = members(payload=PAYLOAD | {"notice.txt": b"root", "licenses/NOTICE.txt": b"terms"})
        self.artifact = self.build(contents)
        self.pin = ec.inspect_archive(self.archive, self.artifact)["pin"]
        self.assertEqual(BUILD, self.stage())
        license_file = self.engine / "licenses/NOTICE.txt"
        self.assertEqual(b"terms", license_file.read_bytes())
        self.assertEqual(b"root", (self.engine / "notice.txt").read_bytes())
        self.assertEqual(BUILD, self.stage())

        license_file.write_bytes(b"other")
        with self.assertRaises(IntegrityError):
            self.stage()
        license_file.write_bytes(b"terms")
        (license_file.parent / "nested").mkdir()
        with self.assertRaises(IntegrityError):
            self.stage()

    def test_flat_component_does_not_allow_an_extra_empty_licenses_directory(self):
        self.stage()
        (self.engine / "licenses").mkdir()
        with self.assertRaises(IntegrityError):
            self.stage()

    def test_foreign_or_changed_engine_folder_content_is_refused_not_repaired(self):
        self.stage()
        (self.engine / "strata.exe").write_bytes(b"changed")
        with self.assertRaises(IntegrityError):
            self.stage()
        self.assertEqual((self.engine / "strata.exe").read_bytes(), b"changed")
        other = self.dir / "other/engine"
        other.mkdir(parents=True)
        (other / "strata.exe").write_bytes(b"an older single-zip engine")
        with self.assertRaises(IntegrityError):
            ec.stage(self.archive, other, self.artifact, self.pin, engine_version=VERSION)


class SeparateComponent(ArchiveCase):
    def test_deepseek_format_does_not_change_the_qwen_defaults(self):
        fmt = dsv41.component_format()
        self.archive = self.dir / ec.archive_name(VERSION, "windows-x86_64", "cuda", "cuda13", format=fmt)
        contents = members(payload={dsv41.ENTRYPOINT: b"deepseek", "cublas64_13.dll": b"cublas"},
                           entrypoint=dsv41.ENTRYPOINT)
        artifact = self.build(contents)
        found = ec.inspect_archive(self.archive, artifact, format=fmt)
        with self.assertRaises(IntegrityError):
            ec.inspect_archive(self.archive, artifact)
        tree = self.dir / "engine-dsv41" / "package"
        self.assertEqual(ec.stage(self.archive, tree, artifact, found["pin"], engine_version=VERSION, format=fmt), BUILD)
        self.assertEqual(ec.verify_tree(tree, found["pin"], engine_version=VERSION, format=fmt), BUILD)
        self.assertEqual(ec.QWEN_FORMAT, ec.ComponentFormat())
        self.assertEqual(ec.archive_name(VERSION, "windows-x86_64", "cuda", "cuda13"), NAME)
        self.assertEqual(ec.QWEN_FORMAT.entrypoint, "strata.exe")

    def test_component_bounds_and_identity_fail_closed(self):
        artifact = self.build(members())
        for fmt in (ec.ComponentFormat(max_members=1), ec.ComponentFormat(max_total_bytes=1),
                    ec.ComponentFormat(component_id="other"), ec.ComponentFormat(prefix="other")):
            with self.subTest(fmt=fmt), self.assertRaises(IntegrityError):
                ec.inspect_archive(self.archive, artifact, format=fmt)

    def test_q4_lite_manifest_requires_the_shape_and_runtime_files(self):
        version = "0.1.74"
        fmt = ec.Q4LITE_FORMAT
        self.archive = self.dir / ec.archive_name(version, "windows-x86_64", "cuda", "cuda13", format=fmt)
        self.assertEqual("strata-q4-lite-0.1.74-windows-x86_64-cuda-cuda13.tar.gz", self.archive.name)
        required = ("strata-q4-lite.exe", "MSVCP140.dll", "VCRUNTIME140.dll", "VCRUNTIME140_1.dll")
        payload = {"strata.exe": b"engine"} | dict.fromkeys(required, b"runtime file")
        build = dict(BUILD, version=version)

        def inspect(files, shape):
            artifact = self.build(members(build=build, payload=files, version=version, id="strata-q4-lite", shape=shape))
            return ec.inspect_archive(self.archive, artifact, format=fmt)

        self.assertEqual(version, inspect(payload, "q4_lite")["engine_version"])
        with self.assertRaises(IntegrityError):
            inspect(payload, "qwen4exp")
        for name in required:
            with self.subTest(missing=name), self.assertRaises(IntegrityError):
                inspect({k: data for k, data in payload.items() if k != name}, "q4_lite")


class StockComponentArchives(unittest.TestCase):
    def inspect_stock(self, version, size, digest, commit, format):
        file = ec.archive_name(version, "windows-x86_64", "cuda", "cuda13", format=format)
        source = Path.home() / "omp-strata-evals/tuple-0227-1944/planning/engine" / file
        if not source.is_file():
            self.skipTest(f"local stock archive not present: {file}")
        # Inspect the original bytes without copying the archive or leaving a verification marker in the cache.
        with tempfile.TemporaryDirectory(dir=source.parent) as directory:
            archive = Path(directory) / file
            archive.hardlink_to(source)
            found = ec.inspect_archive(archive, {"file": file, "bytes": size, "sha256": digest}, format=format)
        self.assertEqual((version, commit), (found["engine_version"], found["pin"]["build_commit"]))

    def test_0173_strata_engine(self):
        self.inspect_stock("0.1.73", 513439435, "565f9ef08481ea807edc19f9ea6f9b30356758089c0eb2bf6265e84c3379b186",
                           "5fc48465d8f7", ec.QWEN_FORMAT)

    def test_0174_strata_q4_lite(self):
        self.inspect_stock("0.1.74", 590268886, "11ed1b77d2142d684bb708d76c8168f39290473fb99845c8091d799025c708dd",
                           "4b13772d7b0a", ec.Q4LITE_FORMAT)


if __name__ == "__main__":
    unittest.main()
