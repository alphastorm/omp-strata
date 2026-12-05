"""G01: reject unusable or silently expanded candidate configurations."""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch

from omp_strata.common import canonical_json, read_json, sha256_bytes
from omp_strata.layout import has_terminal_layout
from omp_strata.profile import (DFLASH2_START_FLAGS, ENGINE_ENV_GROUPS, Profile, _check_engine_component, engine_env_groups,
                                engine_env_group_values, engine_env_preconditions, gpu_requirements, load,
                                start_path_sources, validate)
from omp_strata.receipts import schema_errors

from tests.candidate import PROFILE, QWEN38_BASE


def plain_gguf_data(data, *, qwen_only=False):
    """Keep the selected tuple, using ordinary non-low-RAM GGUF (Qwen when required) for neutral subjects."""
    data = copy.deepcopy(data)
    strata = data["strata"]
    setup = strata["setup_args"]
    if setup.get("low_ram") == "on":
        setup["low_ram"] = "off"
        flags = strata.get("expected_engine_flags", [])
        flags[:] = [flag for flag in flags if flag not in ("--resident-experts", "--mmap-experts")]
    if setup.get("family") not in ("unsloth", "nvfp4") and not (qwen_only and setup.get("family") != "qwen"):
        return data
    reference = read_json(Path(__file__).resolve().parents[2] /
                          "profiles/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0.json")
    data["model"] = reference["model"]
    setup.update(family="qwen", model="IQ3_S", low_ram="off")
    strata["model_name"] = reference["strata"]["model_name"]
    for key in ("setup_env", "conversion_lock", "budget_plan"):
        strata.pop(key, None)
    flags = strata.get("expected_engine_flags", [])
    if "--resident-budget-gib" in flags:
        index = flags.index("--resident-budget-gib")
        del flags[index:index + 2]
    return data


def unpipelined_data():
    """Explicit default engine subject even when the selected lane pins reviewed stock engine options."""
    data = read_json(QWEN38_BASE)
    # Version-mutation tests need a coherent flat checkout even when CI selects a terminal-layout candidate.
    if has_terminal_layout(data["strata"]["tag"]):
        pins = read_json(Path(__file__).resolve().parents[2] /
                         "profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3.json")["strata"]
        data["strata"].update({k: pins[k] for k in ("tag", "commit", "engine_version", "engine_component", "artifacts")})
    flags = data["strata"]["expected_engine_flags"]
    for field, flag in (("pipeline_windows", "--pipeline-windows"), ("ple_io", "--ple-io")):
        data["strata"].pop(field, None)
        if flag in flags:
            index = flags.index(flag)
            del flags[index:index + 2]
    for field, flag in (("batch_mtp", "--batch-mtp"), ("trim_stage_weights", "--trim-stage-weights"),
                        ("kv_grow", "--kv-grow")):
        data["strata"].pop(field, None)
        flags[:] = [value for value in flags if value != flag]
    data["strata"].pop("engine_env", None)
    data["strata"].pop("undeclared_tool_calls", None)
    data["strata"]["setup_args"].pop("kv_streaming", None)
    data["strata"].pop("drafting", None)
    data["strata"].pop("drafting_args", None)
    data["model"].pop("dflash2_source", None)
    return data


def single_gpu_data():
    """Explicit scalar-card subject, even when the selected test lane uses a layer split or stock roles."""
    data = unpipelined_data()
    host = data["host"]
    card = gpu_requirements(host)[0]
    host.pop("gpus", None)
    host.update({key: card[key] for key in ("gpu_index", "gpu_model", "min_gpu_vram_mib", "display_attached")})
    setup = data["strata"]["setup_args"]
    for key in ("gpus", "layer_split", "gpu_roles"):
        setup.pop(key, None)
    setup["gpu"] = card["gpu_index"]
    return data


def multi_gpu_data():
    """Neutral two-card fixture in stock setup order, independent of observed host ordinals and the lane's roles."""
    data = plain_gguf_data(unpipelined_data())
    host = data["host"]
    for field in ("gpu_index", "gpu_model", "min_gpu_vram_mib", "display_attached", "cpu_cores"):
        host.pop(field, None)
    host["os"] = "windows"
    host["gpus"] = [
        {"gpu_index": 1, "gpu_model": "NVIDIA GeForce RTX 4090", "arch": "89",
         "pci_bus_id": "00000000:02:00.0", "min_gpu_vram_mib": 24000, "display_attached": False},
        {"gpu_index": 0, "gpu_model": "NVIDIA GeForce RTX 3090", "arch": "86",
         "pci_bus_id": "00000000:01:00.0", "min_gpu_vram_mib": 24000, "display_attached": True},
    ]
    setup = data["strata"]["setup_args"]
    for key in ("gpu", "gpu_roles"):
        setup.pop(key, None)
    setup.update(gpus=[1, 0], layer_split="auto", low_ram="off")
    # Bind the actor to the matching stock layout and archives, not the selected CI candidate's checkout.
    pins = read_json(Path(__file__).resolve().parents[2] /
                     "profiles/win11-rtx3090-rtx4090-iq3s-131k-strata0.1.42-omp18.8.9.json")["strata"]
    data["strata"].update({key: pins[key] for key in ("commit", "tag", "engine_version", "artifacts")})
    data["strata"].pop("engine_component", None)  # the reviewed v0.1.42 single-zip engine, whatever the lane ships
    flags = data["strata"]["expected_engine_flags"]
    if "--pool-workers" in flags:
        index = flags.index("--pool-workers")
        del flags[index:index + 2]
    return data


CALIBRATION_SETTINGS = {"--pcie-frac": "0.20", "--spec-min-p": "0.70", "--pool-workers": "6",
                        "--adapt-every": "1", "--adapt-swaps": "160", "--adapt-decay": "0.97"}

# v0.2.12 source-review exclusions: keep diagnostics, file writers, unrelated backends and unmeasured sub-arms out.
EXCLUDED_ENGINE_ENV_0_1_58 = frozenset({
    "STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_MIN", "STRATA_ADAPT_FETCH_MARGIN", "STRATA_ADAPT_FETCH_VERIFY",
    "STRATA_VNNI_TIER", "STRATA_NO_VBMI", "STRATA_NO_IQ4XS512", "STRATA_IQ4XS512_MIN",
    "STRATA_IQ512_FUSED_MAX", "STRATA_IQ512_FUSED_TYPES", "STRATA_NO_Q50_512", "STRATA_Q50_512_MIN",
    "STRATA_DF2_GATE", "STRATA_DF2_ROW_MS", "STRATA_SELECT_TWO_PASS_MIN", "STRATA_SELECT_TWO_PASS_CHECK",
    "STRATA_W4A8_CFG", "STRATA_PF_PEER_CPU", "STRATA_ADAPT_OVERLAP", "STRATA_HC_Q8_ALL_STAGES",
    "STRATA_PF_DM16", "STRATA_PF_FUSED_Q50", "STRATA_GDN_CHUNKED_MIN", "STRATA_FILE_TIER_HONEST",
    "STRATA_FILE_TIER_IDLE", "STRATA_MANIFEST", "STRATA_FOLLOW", "STRATA_FOLLOW_LOGPOS", "STRATA_ROUTE_DUMP",
    "STRATA_PF_ALLOC_TRACE", "STRATA_FORCE_FAULT", "STRATA_DFLASH2_TUNED_URL", "STRATA_UNDECLARED_TOOL_CALLS",
    "STRATA_W4A8_NT", "STRATA_TP_HD",
})


def calibrated_multi_gpu_data():
    data = multi_gpu_data()
    source = Profile(PROFILE, copy.deepcopy(data))
    strata = data["strata"]
    strata["calibration"] = {"settings": dict(CALIBRATION_SETTINGS), "measured_on": "fixture-win-a",
                             "date": "2026-10-10", "source_profile": source.id,
                             "source_fingerprint": source.fingerprint, "report": {"tok_s": 80.0}}
    flags = strata["expected_engine_flags"]
    for flag, value in CALIBRATION_SETTINGS.items():
        if flag in flags:
            index = flags.index(flag)
            del flags[index:index + 2]
        flags.extend([flag, value])
    strata["forbidden_engine_flags"] = [f for f in strata["forbidden_engine_flags"] if f not in CALIBRATION_SETTINGS]
    return data


# Stock Strata v0.2.1's Windows CUDA 13 engine component, as omp_strata.engine_component.inspect_archive pins it.
COMPONENT_PIN = {"format": "tar.gz", "platform": "windows-x86_64", "backend": "cuda", "variant": "cuda13",
                 "manifest_sha256": "d6ea7d4ae8dce1e646a55363d14c97f9659197f63d500da90efe0d4a8fd82d3e",
                 "build_id": "a7bdbfdabc9a+cuda13.0", "build_source": "f-021-rel", "build_commit": "a7bdbfdabc9a"}
COMPONENT_FILE = "strata-engine-0.1.46-windows-x86_64-cuda-cuda13.tar.gz"


def component_data():
    """A single-card profile whose engine is v0.2.1's component tarball (engine 0.1.46, versioned apart from the app)."""
    data = plain_gguf_data(single_gpu_data())
    strata = data["strata"]
    strata.update(tag="v0.2.1", commit="90767252f420e25223c739d604145ad15911d48b", engine_version="0.1.46",
                  engine_component=dict(COMPONENT_PIN))
    strata["artifacts"] = read_json(Path(__file__).resolve().parents[2] /
                                    "profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.1-omp18.10.1.json"
                                    )["strata"]["artifacts"]
    return data


class ComponentEngineProfileTests(unittest.TestCase):
    def test_a_component_engine_is_pinned_apart_from_the_app_tag(self):
        self.assertEqual([], validate(component_data()))

    def test_component_url_must_use_the_exact_reviewed_release_for_app_and_component(self):
        # Q4 Lite uses the same pin validator as strata-engine, with a separate component id.
        for app_tag, prefix, version, asset_tag in (
            ("v0.2.27", "strata-engine", "0.1.73", "v0.2.25"),
            ("v0.2.27", "strata-q4-lite", "0.1.74", "v0.2.26"),
            ("v0.2.28", "strata-engine", "0.1.73", "v0.2.28"),
            ("v0.2.27", "other-engine", "0.1.73", "v0.2.27"),
        ):
            file = f"{prefix}-{version}-windows-x86_64-cuda-cuda13.tar.gz"
            for url_tag in sorted({"v0.2.25", "v0.2.26", "v0.2.27", asset_tag}):
                with self.subTest(app_tag=app_tag, prefix=prefix, url_tag=url_tag):
                    url = f"https://github.com/Niko1221/Strata/releases/download/{url_tag}/{file}"
                    strata = dict(tag=app_tag, engine_version=version, artifacts={"engine_archive": {"file": file, "url": url}})
                    problems = []
                    _check_engine_component(problems, COMPONENT_PIN, strata, {"os": "windows"}, prefix=prefix)
                    self.assertEqual(url_tag == asset_tag, not problems, problems)

    def test_terminal_setup_requires_a_staged_component_not_just_an_archive(self):
        data = component_data()
        data["strata"]["tag"] = "v0.2.16"
        del data["strata"]["engine_component"]
        self.assertTrue(any(p.startswith("strata.engine_component:") for p in validate(data)))

    def test_terminal_layout_requires_call_and_forbids_the_obsolete_llama_pin(self):
        data = component_data()
        strata = data["strata"]
        strata["tag"] = "v0.2.16"
        self.assertTrue(any("llama_cpp_archive" in p for p in validate(data)))
        for bad in (None, "text", False):
            if bad is not None:
                strata["undeclared_tool_calls"] = bad
            with self.subTest(bad=bad):
                self.assertTrue(any(p.startswith("strata.undeclared_tool_calls:") for p in validate(data)))
        strata["undeclared_tool_calls"] = "call"
        self.assertFalse(any(p.startswith("strata.undeclared_tool_calls:") for p in validate(data)))
        strata["tag"] = "v0.2.13"
        self.assertTrue(any(p.startswith("strata.undeclared_tool_calls:") for p in validate(data)))

    def test_component_pin_outside_the_reviewed_lane_or_release_is_refused(self):
        def changed(path, value):
            data = component_data()
            parent = data
            for key in path[:-1]:
                parent = parent[key]
            if value is None:
                del parent[path[-1]]
            else:
                parent[path[-1]] = value
            return data
        comp = ("strata", "engine_component")
        cases = {"variant": changed(comp + ("variant",), "cuda12"),
                 "format": changed(comp + ("format",), "zip"),
                 "local build": changed(comp + ("build_source",), "local"),
                 "manifest hash": changed(comp + ("manifest_sha256",), "d6ea7d4a"),
                 "missing key": changed(comp + ("build_id",), None),
                 "extra key": changed(comp + ("signature",), "unverified"),
                 "engine version is the app tag": changed(("strata", "engine_version"), "v0.2.1"),
                 "beta app tag": changed(("strata", "tag"), "v0.2.0-beta"),
                 "archive of another release": changed(("strata", "artifacts", "engine_archive", "url"),
                                                       "https://github.com/Niko1221/Strata/releases/download/"
                                                       f"v0.2.0-beta/{COMPONENT_FILE}"),
                 "archive of another engine": changed(("strata", "artifacts", "engine_archive", "file"),
                                                      COMPONENT_FILE.replace("0.1.46", "0.1.45.3"))}
        for label, data in cases.items():
            with self.subTest(label):
                self.assertTrue([p for p in validate(data) if "engine" in p or "strata.tag" in p], validate(data))


class EngineEnvProfileTests(unittest.TestCase):
    @staticmethod
    def pair_0222_data():
        path = Path(__file__).resolve().parents[2] / "profiles" / (
            "win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt"
            "-strata0.2.16-omp19.0.0.json")
        data = read_json(path)
        data["profile_id"] = data["profile_id"].replace("strata0.2.16", "strata0.2.22")
        strata = data["strata"]
        strata.update(tag="v0.2.22", engine_version="0.1.69", commit="b28ca95e3e6847f2d5e317994f253b66716deeaa")
        strata["engine_component"].update(build_commit="a5bfe0369bfb", build_id="a5bfe0369bfb+cuda13.0",
                                          manifest_sha256="7ac20626c8ac4f7e2300fb531632f9c1c57695182f51af508fa124bf46495834")
        archive = strata["artifacts"]["engine_archive"]
        archive.update(bytes=494711524, sha256="2da49e49c72fa845c33513ba674b5c6735c35a713b66d0305dd793011e0c59d3",
                       sha256_source="GitHub release asset digest for Niko1221/Strata v0.2.22",
                       file=archive["file"].replace("0.1.62", "0.1.69"),
                       url=archive["url"].replace("v0.2.16", "v0.2.22").replace("0.1.62", "0.1.69"))
        return data

    def test_env_and_start_path_rollback_goldens(self):
        # Canonical output digests at 25a6b02, including unreviewed versions between the pins.
        old_env = "c0268ebd799b5b23e370919f9b975b0971c3b2fd0eefcf608017dce13c2b07f8"
        env_062 = "6fbbf3a82891ed2618337db4ec895c1acf82fa1dfcb2db352d7c72e96026981c"
        start_paths = {
            0: "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
            56: "52437df476db319198a64cd65a524c04edce8290d889d012a16c6fe7d79e5851",
            57: "ef9d5c8f2f07e54fbf569952a7af18e12e3f8621c085408e8cec1d4977f4d1b8",
            59: "c63e6974fbaeb24934e1af49ae4c2e0035ca4a264a4528772802da860eeda118",
            62: "51371e16de9b674c8ed4b0b26730df65963c9a3339824a97091bc19900f89690",
        }
        for patch_version in range(69):
            version = f"0.1.{patch_version}"
            with self.subTest(engine=version):
                table = engine_env_group_values(version)
                if 55 <= patch_version <= 59 or patch_version == 62:
                    self.assertEqual(old_env if patch_version < 62 else env_062, sha256_bytes(canonical_json(table)))
                else:
                    self.assertEqual({}, table)
                self.assertEqual(start_paths[max(v for v in start_paths if v <= patch_version)],
                                 sha256_bytes(canonical_json(start_path_sources(version))))
        for version in ("0.1.40.1", "0.1.40.2", "0.1.40.3", "0.1.43.1", "0.1.44.1"):
            with self.subTest(engine=version):
                self.assertEqual({}, engine_env_group_values(version))
                self.assertEqual((), start_path_sources(version))

    def test_0169_sm86_group_requires_the_complete_table_and_each_card_over_16_gib(self):
        data = self.pair_0222_data()
        self.assertTrue(any("complete reviewed stock groups" in p for p in validate(data)))
        tables = engine_env_group_values("0.1.69")
        data["strata"]["engine_env"] = tables["sm86_table"] | tables["gdn_stack"] | tables["select_two_pass"]
        self.assertEqual([], validate(data))
        for card in data["host"]["gpus"]:
            with self.subTest(arch=card["arch"]):
                original = card["min_gpu_vram_mib"]
                card["min_gpu_vram_mib"] = 16385
                self.assertEqual([], validate(data))
                card["min_gpu_vram_mib"] = 16384
                self.assertIn("strata.engine_env: sm86_table requires more than 16 GiB VRAM on every card", validate(data))
                card["min_gpu_vram_mib"] = original

    def test_only_reviewed_engines_admit_the_three_env_shapes(self):
        profiles = Path(__file__).resolve().parents[2] / "profiles"
        lanes = (
            "rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking",
            "rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg",
            "rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt",
        )
        for lane in lanes:
            predecessor = read_json(profiles / f"win11-{lane}-strata0.2.22-omp19.2.1.json")
            for tag, version, asset_tag, reviewed in (
                ("v0.2.23", "0.1.70", "v0.2.23", True),
                ("v0.2.24", "0.1.71", "v0.2.24", False),
                ("v0.2.27", "0.1.73", "v0.2.25", True),
                ("v0.2.27", "0.1.74", "v0.2.25", False),
            ):
                with self.subTest(lane=lane, engine=version):
                    data = copy.deepcopy(predecessor)
                    data["profile_id"] = data["profile_id"].replace("strata0.2.22", f"strata{tag[1:]}")
                    strata = data["strata"]
                    strata.update(tag=tag, engine_version=version)
                    archive = strata["artifacts"]["engine_archive"]
                    archive["file"] = archive["file"].replace("0.1.69", version)
                    archive["url"] = archive["url"].replace("v0.2.22", asset_tag).replace("0.1.69", version)
                    expected = [] if reviewed else ["strata.engine_env: engine version outside the exact reviewed set"]
                    self.assertEqual(expected, validate(data))

    def test_0169_profile_cannot_pin_the_stock_start_minimum_tokens(self):
        data = self.pair_0222_data()
        data["strata"].pop("engine_env")
        flag = "--conversation-cache-min-tokens"
        data["strata"]["expected_engine_flags"].extend([flag, "1024"])
        self.assertIn(f"strata.expected_engine_flags: {flag} is owned by stock start", validate(data))

    def test_new_pair_requires_the_eight_stock_sm86_values_not_its_rollback_table(self):
        data = self.prompt_data("pair", "select_two_pass")
        strata = data["strata"]
        strata["engine_version"] = "0.1.62"
        self.assertTrue(any(p.startswith("strata.engine_env:") for p in validate(data)))
        del strata["engine_env"]["STRATA_ADAPT_NOWAIT"]
        self.assertEqual([], validate(data))
        strata["engine_env"]["STRATA_IQ4_W4A8"] = "2"
        self.assertTrue(any(p.startswith("strata.engine_env:") for p in validate(data)))
        del strata["engine_env"]["STRATA_IQ4_W4A8"]
        strata["engine_version"] = "0.1.59"
        self.assertTrue(any(p.startswith("strata.engine_env:") for p in validate(data)))

    def data(self, pair=False):
        data = multi_gpu_data() if pair else plain_gguf_data(single_gpu_data())
        data["strata"].pop("engine_component", None)
        data["strata"]["engine_version"] = "0.1.55"
        return data

    def prompt_data(self, lane, *groups):
        families = {
            "pro": "rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking",
            "5090": "rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg",
            "pair": "rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking",
        }
        path = Path(__file__).resolve().parents[2] / "profiles" / (
            f"win11-{families[lane]}-strata0.2.11-omp18.16.0.json")
        data = read_json(path)
        # The semantic env gate is independent of the separately pinned component archive.
        strata = data["strata"]
        strata.pop("engine_component")
        strata["engine_version"] = "0.1.58"
        for group in groups:
            strata["engine_env"].update(ENGINE_ENV_GROUPS[group])
        return data

    def test_engine_env_is_a_union_of_complete_reviewed_groups(self):
        for groups, pair in ((("gdn_stack",), False), (("parallel_stack", "gdn_stack"), False),
                              (("sm86_table", "gdn_stack"), True)):
            data = self.data(pair)
            data["strata"]["setup_args"]["parallel"] = 4
            env = {k: v for group in groups for k, v in ENGINE_ENV_GROUPS[group].items()}
            data["strata"]["engine_env"] = env
            with self.subTest(groups=groups):
                self.assertEqual(frozenset(groups), engine_env_groups(env))
                self.assertEqual([], validate(data))
        base = dict(ENGINE_ENV_GROUPS["gdn_stack"])
        invalid = [{}, {"STRATA_GDN_TC": "1"}, base | {"STRATA_UNREVIEWED": "1"},
                   base | {"STRATA_GDN_TC": "0"}, base | {"STRATA_GDN_TC": 1}, None, []]
        for env in invalid:
            data = self.data()
            data["strata"]["engine_env"] = env
            with self.subTest(env=env):
                self.assertIsNone(engine_env_groups(env))
                self.assertTrue(any(p.startswith("strata.engine_env:") for p in validate(data)))

    def test_0157_pro_environment_groups_are_reviewed(self):
        path = Path(__file__).resolve().parents[2] / (
            "profiles/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking"
            "-strata0.2.10-omp18.16.0.json")
        data = copy.deepcopy(load(path).data)
        # Isolate the env-group semantic gate from the separately inspected component archive identity.
        data["strata"].pop("engine_component", None)
        data["strata"]["engine_version"] = "0.1.57"
        self.assertEqual([], validate(data))

    def test_0157_refuses_new_prompt_groups_despite_global_env_review(self):
        for group in ("select_two_pass", "iq4nl_w4a8"):
            data = self.data(pair=group == "iq4nl_w4a8")
            data["strata"].update(engine_version="0.1.57", engine_env=dict(ENGINE_ENV_GROUPS[group]))
            with self.subTest(group=group):
                self.assertIn(f"strata.engine_env: {group} requires engine 0.1.58 or newer", validate(data))

    def test_new_prompt_groups_are_exact_and_compose_with_reviewed_groups(self):
        self.assertEqual({"STRATA_SELECT_TWO_PASS": "1"}, ENGINE_ENV_GROUPS["select_two_pass"])
        self.assertEqual({"STRATA_IQ4_W4A8": "2"}, ENGINE_ENV_GROUPS["iq4nl_w4a8"])
        for groups in (("select_two_pass",), ("iq4nl_w4a8",), ("gdn_stack", "select_two_pass"),
                       ("parallel_stack", "gdn_stack", "select_two_pass"),
                       ("sm86_table", "gdn_stack", "iq4nl_w4a8"),
                       ("sm86_table", "gdn_stack", "select_two_pass", "iq4nl_w4a8")):
            env = {k: v for group in groups for k, v in ENGINE_ENV_GROUPS[group].items()}
            with self.subTest(groups=groups):
                self.assertEqual(frozenset(groups), engine_env_groups(env))
        for env in ({"STRATA_SELECT_TWO_PASS": "0"}, {"STRATA_IQ4_W4A8": "1"},
                    {"STRATA_SELECT_TWO_PASS": "1", "STRATA_SELECT_TWO_PASS_MIN": "0"}):
            with self.subTest(env=env):
                self.assertIsNone(engine_env_groups(env))

    def test_two_pass_validates_on_each_reviewed_lane(self):
        for lane in ("pro", "5090", "pair"):
            with self.subTest(lane=lane):
                self.assertEqual([], validate(self.prompt_data(lane, "select_two_pass")))

    def test_spec_cost_validates_the_5090_mtp_lane(self):
        data = self.prompt_data("5090")
        data["strata"]["engine_version"] = "0.1.59"
        data["strata"]["engine_env"]["STRATA_SPEC_COST"] = "1"
        self.assertEqual([], validate(data))

    def test_spec_cost_is_exact_and_excludes_the_prompt_only_hc_upmix(self):
        self.assertEqual({"STRATA_SPEC_COST": "1"}, ENGINE_ENV_GROUPS["spec_cost"])
        self.assertEqual(frozenset({"gdn_stack", "spec_cost"}),
                         engine_env_groups(ENGINE_ENV_GROUPS["gdn_stack"] | {"STRATA_SPEC_COST": "1"}))
        for env in ({"STRATA_SPEC_COST": "0"}, {"STRATA_SPEC_COST": 1},
                    {"STRATA_SPEC_COST": "1", "STRATA_HC_UPMIX": "1"}):
            with self.subTest(env=env):
                self.assertIsNone(engine_env_groups(env))

    def test_spec_cost_requires_the_reviewed_serial_single_card_mtp_lane(self):
        for lane, field, value, message in (
                ("5090", "engine", "0.1.58", "spec_cost requires engine 0.1.59 or newer"),
                ("pair", None, None, "spec_cost requires one reviewed sm_120 card"),
                ("pro", None, None, "spec_cost requires one request at a time (no setup_args.parallel)"),
                ("5090", "drafting", "dflash2", "spec_cost requires the MTP drafter (stock Auto; no strata.drafting)"),
                ("5090", "gpu", "NVIDIA unreviewed card", "spec_cost requires one reviewed sm_120 card")):
            data = self.prompt_data(lane)
            strata = data["strata"]
            strata.update(engine_version="0.1.59")
            strata["engine_env"]["STRATA_SPEC_COST"] = "1"
            if field == "engine":
                strata["engine_version"] = value
            elif field == "drafting":
                strata["drafting"] = value
            elif field == "gpu":
                data["host"]["gpu_model"] = value
            with self.subTest(lane=lane, field=field):
                self.assertIn("strata.engine_env: " + message, validate(data))

    def test_engine_env_preconditions_require_kv_parallel_and_drafting_facts(self):
        facts = dict(engine_version="0.1.59", multi_gpu=False, archs=("120",),
                     family="coder", model="IQ1_M", env={"STRATA_SPEC_COST": "1"},
                     kv="int8", parallel=None, drafting=None)
        for required in ("kv", "parallel", "drafting"):
            with self.subTest(required=required), self.assertRaises(TypeError):
                engine_env_preconditions(frozenset({"spec_cost"}),
                                         **{key: value for key, value in facts.items() if key != required})

    def qsa_data(self):
        data = self.prompt_data("pair", "select_two_pass")
        strata = data["strata"]
        strata["engine_version"] = "0.1.59"
        strata["engine_env"]["STRATA_QSA_SPLIT_ATTN"] = "1"
        # Semantic validation is separate from archive inspection; keep the predecessor's CUDA component shape.
        path = Path(__file__).resolve().parents[2] / "profiles" / (
            "win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking"
            "-strata0.2.11-omp18.16.0.json")
        strata["engine_component"] = read_json(path)["strata"]["engine_component"]
        artifact = strata["artifacts"]["engine_archive"]
        artifact["file"] = artifact["file"].replace("0.1.57", "0.1.59")
        artifact["url"] = artifact["url"].replace("0.1.57", "0.1.59")
        return data

    def test_qsa_split_attention_validates_the_serial_dflash2_streamed_kv_pair(self):
        data = self.qsa_data()
        self.assertEqual("dflash2", data["strata"]["drafting"])
        self.assertEqual("24", data["strata"]["setup_args"]["layer_split"])
        self.assertIn("--kv-resident", data["strata"]["expected_engine_flags"])
        self.assertEqual([], validate(data))

    def test_qsa_split_attention_is_an_exact_single_member_group(self):
        self.assertEqual({"STRATA_QSA_SPLIT_ATTN": "1"}, ENGINE_ENV_GROUPS["qsa_split_attn"])
        for env in ({"STRATA_QSA_SPLIT_ATTN": "0"}, {"STRATA_QSA_SPLIT_ATTN": "2"},
                    {"STRATA_QSA_SPLIT_ATTN": 1}):
            with self.subTest(env=env):
                self.assertIsNone(engine_env_groups(env))

    def test_qsa_split_attention_refuses_unreviewed_arch_kv_engine_batch_and_backend(self):
        for field, value, message in (
                ("arch", "120", "requires sm_80–sm_89 on every card"),
                ("arch", "75", "requires sm_80–sm_89 on every card"),
                ("arch", "sm_86", "requires sm_80–sm_89 on every card"),
                ("arch", "", "requires sm_80–sm_89 on every card"),
                ("kv", "q4_0", "requires int8 KV"),
                ("kv", "k8v4", "requires int8 KV"),
                ("engine", "0.1.58", "requires engine 0.1.59 or newer"),
                ("parallel", 4, "requires one request at a time (no setup_args.parallel)"),
                ("backend", "hip", "requires a CUDA engine component"),
                ("backend", None, "requires a CUDA engine component")):
            data = self.qsa_data()
            strata = data["strata"]
            if field == "arch":
                data["host"]["gpus"][1]["arch"] = value
            elif field == "engine":
                strata["engine_version"] = value
            elif field == "backend":
                if value is None:
                    strata.pop("engine_component")
                else:
                    strata["engine_component"]["backend"] = value
            else:
                strata["setup_args"][field] = value
            with self.subTest(field=field, value=value):
                self.assertIn("strata.engine_env: qsa_split_attn " + message, validate(data))

    def test_qsa_split_attention_arch_scope_is_fail_closed_and_independent_of_drafter(self):
        for archs in ((), ("80", "89"), ("86", "120"), ("86", None), ("086",), ("90",)):
            for drafting in (None, "dflash2"):
                facts = dict(engine_version="0.1.59", multi_gpu=len(archs) > 1, archs=archs,
                             family="qwen", model="IQ3_S", env={"STRATA_QSA_SPLIT_ATTN": "1"},
                             kv="int8", parallel=None, drafting=drafting)
                with self.subTest(archs=archs, drafting=drafting):
                    problems = engine_env_preconditions(frozenset({"qsa_split_attn"}), **facts)
                    if archs == ("80", "89"):
                        self.assertEqual([], problems)
                    else:
                        self.assertIn("strata.engine_env: qsa_split_attn requires sm_80–sm_89 on every card", problems)

    def test_two_pass_refuses_unknown_or_ineligible_card_architectures(self):
        message = ("strata.engine_env: select_two_pass requires a reviewed CUDA sm_80+ architecture on every card")
        data = self.prompt_data("pro", "select_two_pass")
        data["host"]["gpu_model"] = "NVIDIA unreviewed card"
        self.assertIn(message, validate(data))
        for arch in ("75", "", "sm_86", None):
            data = self.prompt_data("pair", "select_two_pass")
            data["host"]["gpus"][1]["arch"] = arch
            with self.subTest(arch=arch):
                self.assertIn(message, validate(data))
        for archs in ((), ("75",), ("86", "75"), ("86", "")):
            with self.subTest(archs=archs):
                self.assertIn(message, engine_env_preconditions(
                    frozenset({"select_two_pass"}), engine_version="0.1.58", multi_gpu=len(archs) > 1,
                    archs=archs, family="qwen", model="IQ3_S", env={"STRATA_SELECT_TWO_PASS": "1"},
                    kv="int8", parallel=None, drafting=None))
        self.assertEqual([], engine_env_preconditions(
            frozenset({"select_two_pass"}), engine_version="0.1.58", multi_gpu=False,
            archs=("80",), family="coder", model="IQ1_M", env={"STRATA_SELECT_TWO_PASS": "1"},
            kv="int8", parallel=None, drafting=None))

    def test_two_pass_requires_qsa_warp_unset_in_the_complete_config_env(self):
        message = "strata.engine_env: STRATA_QSA_WARP must stay unset beside select_two_pass"
        for value in ("0", "1", ""):
            data = self.prompt_data("pro", "select_two_pass")
            data["strata"]["setup_env"] = {"STRATA_QSA_WARP": value}
            with self.subTest(value=value):
                self.assertIn(message, validate(data))
                self.assertIn(message, engine_env_preconditions(
                    frozenset({"select_two_pass"}), engine_version="0.1.58", multi_gpu=False,
                    archs=("120",), family="qwen", model="IQ3_S", env={"STRATA_QSA_WARP": value},
                    kv="int8", parallel=None, drafting=None))

    def test_w4a8_validates_only_on_the_reviewed_qwen_pair(self):
        self.assertEqual([], validate(self.prompt_data("pair", "iq4nl_w4a8")))
        self.assertEqual([], validate(self.prompt_data("pair", "select_two_pass", "iq4nl_w4a8")))
        message = ("strata.engine_env: iq4nl_w4a8 requires a multi-GPU layer split with an RTX 3090 (sm_86) stage")
        for lane in ("pro", "5090"):
            with self.subTest(lane=lane):
                self.assertIn(message, validate(self.prompt_data(lane, "iq4nl_w4a8")))
        for archs in ((), ("89", "120")):
            with self.subTest(archs=archs):
                self.assertIn(message, engine_env_preconditions(
                    frozenset({"iq4nl_w4a8"}), engine_version="0.1.58", multi_gpu=True,
                    archs=archs, family="qwen", model="IQ3_S", env={"STRATA_IQ4_W4A8": "2"},
                    kv="int8", parallel=None, drafting=None))
        for family, model in (("coder", "IQ1_M"), ("qwen", "IQ3_XXS"), ("unsloth", "IQ3_S")):
            with self.subTest(family=family, model=model):
                self.assertIn("strata.engine_env: iq4nl_w4a8 is reviewed only for the qwen IQ3_S pack "
                              "(IQ4_NL downs)", engine_env_preconditions(
                                  frozenset({"iq4nl_w4a8"}), engine_version="0.1.58", multi_gpu=True,
                                  archs=("86", "89"), family=family, model=model, env={"STRATA_IQ4_W4A8": "2"},
                                  kv="int8", parallel=None, drafting=None))

    def test_prompt_group_minima_fail_closed_without_a_numeric_engine_version(self):
        for version in (None, "unknown", "0.1.57"):
            for group in ("select_two_pass", "iq4nl_w4a8"):
                with self.subTest(version=version, group=group):
                    self.assertIn(f"strata.engine_env: {group} requires engine 0.1.58 or newer",
                                  engine_env_preconditions(
                                      frozenset({group}), engine_version=version, multi_gpu=True,
                                      archs=("86", "89"), family="qwen", model="IQ3_S", env={},
                                      kv="int8", parallel=None, drafting=None))

    def test_0212_excluded_variables_never_enter_any_reviewed_group(self):
        names = {name for values in ENGINE_ENV_GROUPS.values() for name in values}
        self.assertEqual(set(), names & EXCLUDED_ENGINE_ENV_0_1_58)

    def test_engine_env_groups_need_their_reviewed_engine_and_topology(self):
        for version in ("0.1.54", "0.1.60"):
            data = self.data()
            data["strata"].update(engine_version=version, engine_env=dict(ENGINE_ENV_GROUPS["gdn_stack"]))
            with self.subTest(version=version):
                self.assertTrue(any(p.startswith("strata.engine_env:") for p in validate(data)))
        data = self.data()
        data["strata"]["setup_args"].pop("parallel", None)
        data["strata"]["engine_env"] = dict(ENGINE_ENV_GROUPS["parallel_stack"])
        self.assertTrue(any(p.startswith("strata.engine_env:") for p in validate(data)))
        for archs in (None, ("86", "86"), ("89", "89")):
            data = self.data(archs is not None)
            if archs:
                for card, arch in zip(data["host"]["gpus"], archs):
                    card["arch"] = arch
            data["strata"]["engine_env"] = dict(ENGINE_ENV_GROUPS["sm86_table"])
            with self.subTest(archs=archs):
                self.assertTrue(any(p.startswith("strata.engine_env:") for p in validate(data)))

    def test_expected_flags_never_bypass_stock_drafting_on_any_engine_or_topology(self):
        for pair in (False, True):
            for version in ("0.1.55", "0.1.56", "0.1.57", "0.1.58", "0.1.59"):
                for flag in DFLASH2_START_FLAGS:
                    data = self.data(pair)
                    data["strata"]["engine_version"] = version
                    data["strata"]["expected_engine_flags"].extend([flag, "dflash2"])
                    with self.subTest(pair=pair, version=version, flag=flag):
                        self.assertTrue(any(p.startswith("strata.expected_engine_flags: start-time DFlash2")
                                            for p in validate(data)))

    def test_raw_config_env_is_refused_on_every_profile(self):
        for pair in (False, True):
            for block in ("strata", "setup_args"):
                data = self.data(pair)
                target = data["strata"] if block == "strata" else data["strata"]["setup_args"]
                target["env"] = dict(ENGINE_ENV_GROUPS["gdn_stack"])
                with self.subTest(pair=pair, block=block):
                    self.assertTrue(any(p.startswith(f"strata{'.setup_args' if block == 'setup_args' else ''}.env:")
                                        for p in validate(data)))

    def kv_off_data(self):
        data = self.data()
        strata = data["strata"]
        strata["setup_args"]["kv_streaming"] = "off"
        flags = strata["expected_engine_flags"]
        if "--kv-resident" in flags:
            i = flags.index("--kv-resident")
            del flags[i:i + 2]
        strata["forbidden_engine_flags"] = sorted(set(strata["forbidden_engine_flags"]) | {"--kv-resident"})
        return data

    def test_kv_streaming_off_only_on_one_card_without_kv_resident(self):
        base = self.kv_off_data()
        self.assertEqual([], validate(base))
        cases = []
        for mode in ("auto", "on", False, None):
            data = copy.deepcopy(base)
            data["strata"]["setup_args"]["kv_streaming"] = mode
            cases.append(data)
        data = self.data(True)
        data["strata"]["setup_args"]["kv_streaming"] = "off"
        cases.append(data)
        data = copy.deepcopy(base)
        data["strata"]["engine_version"] = "0.1.54"
        cases.append(data)
        data = copy.deepcopy(base)
        data["strata"]["expected_engine_flags"].extend(["--kv-resident", "32768"])
        cases.append(data)
        data = copy.deepcopy(base)
        data["strata"]["forbidden_engine_flags"].remove("--kv-resident")
        cases.append(data)
        for data in cases:
            with self.subTest(setup=data["strata"]["setup_args"]):
                self.assertTrue(any("kv_streaming" in p for p in validate(data)))

    def test_kv_grow_is_a_valueless_one_card_pin_beside_kv_streaming_off(self):
        base = self.kv_off_data()
        base["strata"]["kv_grow"] = True
        base["strata"]["expected_engine_flags"].append("--kv-grow")
        self.assertEqual([], validate(base))
        for field, value in (("kv_grow", False), ("kv_grow", 1), ("engine_version", "0.1.54"),
                              ("expected_engine_flags", base["strata"]["expected_engine_flags"] + ["--kv-grow"]),
                              ("expected_engine_flags", base["strata"]["expected_engine_flags"] + ["true"]),
                              ("expected_engine_flags", base["strata"]["expected_engine_flags"][:-1])):
            data = copy.deepcopy(base)
            data["strata"][field] = value
            with self.subTest(field=field, value=value):
                self.assertTrue(any("strata.kv_grow:" in p for p in validate(data)))
        for remove in ("kv_grow", "kv_streaming"):
            data = copy.deepcopy(base)
            (data["strata"] if remove == "kv_grow" else data["strata"]["setup_args"]).pop(remove)
            self.assertTrue(any("strata.kv_grow:" in p for p in validate(data)))
        data = self.data(True)
        data["strata"].update(kv_grow=True)
        data["strata"]["setup_args"]["kv_streaming"] = "off"
        data["strata"]["expected_engine_flags"].append("--kv-grow")
        self.assertTrue(any("strata.kv_grow:" in p for p in validate(data)))


class MultiGpuProfileTests(unittest.TestCase):
    def test_pipeline_windows_accepts_only_the_pinned_multi_card_option(self):
        data = multi_gpu_data()
        data["strata"]["setup_args"].pop("parallel", None)
        data["strata"]["pipeline_windows"] = 2
        data["strata"]["expected_engine_flags"].extend(["--pipeline-windows", "2"])
        self.assertEqual([], validate(data))
        self.assertNotIn("parallel", data["strata"]["setup_args"])
        manual = copy.deepcopy(data)
        manual["strata"]["setup_args"]["layer_split"] = "32"  # the pipeline runs on a pinned manual split too
        self.assertEqual([], validate(manual))

        def single_card(changed):
            changed["host"] = single_gpu_data()["host"]
            changed["strata"]["setup_args"] = single_gpu_data()["strata"]["setup_args"]

        def without_flag(changed):
            flags = changed["strata"]["expected_engine_flags"]
            index = flags.index("--pipeline-windows")
            del flags[index:index + 2]

        def different_flag_value(changed):
            flags = changed["strata"]["expected_engine_flags"]
            flags[flags.index("--pipeline-windows") + 1] = "1"

        cases = [(f"value {value!r}", lambda d, value=value: d["strata"].update(pipeline_windows=value))
                 for value in (1, 3, True, None)]
        cases += [("single card", single_card),
                  ("batch slots", lambda d: d["strata"]["setup_args"].update(parallel=4)),
                  ("flag without field", lambda d: d["strata"].pop("pipeline_windows")),
                  ("field without flag", without_flag),
                  ("different flag value", different_flag_value),
                  ("duplicate flag", lambda d: d["strata"]["expected_engine_flags"].extend(
                      ["--pipeline-windows", "2"]))]
        for name, change in cases:
            with self.subTest(name=name):
                changed = copy.deepcopy(data)
                change(changed)
                self.assertTrue(any("strata.pipeline_windows" in p for p in validate(changed)), validate(changed))

    def test_pinned_stock_calibration_and_budget_refusal(self):
        data = calibrated_multi_gpu_data()
        self.assertEqual([], validate(data))
        for change in (lambda d: d["strata"].update(budget_plan={}),
                       lambda d: d["strata"]["setup_args"].update(family="unsloth", model="UD-Q4_K_XL")):
            changed = copy.deepcopy(data)
            change(changed)
            self.assertIn("strata: budget lanes are not supported for multi-GPU", validate(changed))
        for flag in CALIBRATION_SETTINGS:
            with self.subTest(flag=flag):
                changed = copy.deepcopy(data)
                changed["strata"]["calibration"]["settings"].pop(flag)
                self.assertTrue(validate(changed))
        for swaps in ("80", "160"):
            changed = copy.deepcopy(data)
            changed["strata"]["calibration"]["settings"]["--adapt-swaps"] = swaps
            flags = changed["strata"]["expected_engine_flags"]
            flags[flags.index("--adapt-swaps") + 1] = swaps
            self.assertEqual([], validate(changed))

    def test_existing_profiles_still_load_and_gpu_selection_matches(self):
        paths = sorted((Path(__file__).resolve().parents[2] / "profiles").glob("*.json"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(profile=path.name):
                profile = load(path)
                if not profile.multi_gpu:
                    self.assertEqual(profile.data["host"]["gpu_index"], profile.data["strata"]["setup_args"]["gpu"])

    def test_valid_multi_and_single_adapters_are_fresh(self):
        data = multi_gpu_data()
        self.assertEqual([], validate(data))
        profile = Profile(PROFILE, data)
        self.assertTrue(profile.multi_gpu)
        self.assertEqual((1, 0), profile.gpu_indices)
        profile.gpu_requirements[0]["gpu_model"] = "changed"
        self.assertEqual("NVIDIA GeForce RTX 4090", profile.gpu_requirements[0]["gpu_model"])
        single = Profile(PROFILE, single_gpu_data())
        self.assertEqual([], validate(single.data))
        self.assertFalse(single.multi_gpu)
        self.assertEqual((single.data["host"]["gpu_index"],), single.gpu_indices)
        self.assertIsNone(single.gpu_requirements[0]["arch"])
        self.assertIsNone(single.gpu_requirements[0]["pci_bus_id"])
        single.gpu_requirements[0]["gpu_model"] = "changed"
        self.assertEqual(single.data["host"]["gpu_model"], single.gpu_requirements[0]["gpu_model"])
        host = dict(single.data["host"])
        host.pop("display_attached", None)
        self.assertFalse(gpu_requirements(host)[0]["display_attached"])

    def test_invalid_card_identity_types_uniqueness_and_shape(self):
        changes = [lambda d: d["host"].update(gpu_index=0),
                   lambda d: d["host"].update(gpus=[]),
                   lambda d: d["host"].update(gpus=d["host"]["gpus"][:1]),
                   lambda d: d["host"]["gpus"].__setitem__(0, None),
                   lambda d: d["host"]["gpus"][1].update(gpu_index=1),
                   lambda d: d["host"]["gpus"][1].update(pci_bus_id="00000000:02:00.0")]
        for key, value in (("gpu_index", True), ("gpu_index", -1), ("gpu_model", "AMD card"), ("arch", "61"),
                           ("arch", 89), ("pci_bus_id", "0000:02:00.0"), ("pci_bus_id", "00000000:AA:00.0"),
                           ("min_gpu_vram_mib", 0), ("min_gpu_vram_mib", 24000.0), ("display_attached", 0)):
            changes.append(lambda d, k=key, v=value: d["host"]["gpus"][0].update({k: v}))
        changes.append(lambda d: d["host"]["gpus"][0].update(unreviewed=True))
        for change in changes:
            data = multi_gpu_data()
            change(data)
            self.assertTrue(validate(data), data["host"])

    def test_invalid_selection_and_unreviewed_lanes(self):
        cases = [("host", "os", "linux"), ("strata", "calibration", {}), ("strata", "budget_plan", {}),
                 ("strata", "gpu_order", "as_given"), ("strata", "env", {"STRATA_ARENA_PIN_GIB": "0"})]
        for key, value in (("gpu", 1), ("gpus", [0, 1]), ("gpus", [True, 0]), ("layer_split", "0"),
                           ("layer_split", "24,36"), ("layer_split", 24), ("layer_split", None),
                           ("low_ram", "on"), ("replicas", 2), ("peer_device", 1), ("reserve_mib", 0)):
            cases.append(("setup", key, value))
        for block, key, value in cases:
            with self.subTest(block=block, key=key):
                data = multi_gpu_data()
                target = data["strata"]["setup_args"] if block == "setup" else data[block]
                target[key] = value
                self.assertTrue(validate(data))
        for flag in ("--layer-split", "--batch", "--peer-device", "--remote-expert-opt"):
            data = multi_gpu_data()
            data["strata"]["expected_engine_flags"].extend([flag, "auto"])
            self.assertTrue(validate(data))

    def test_stock_roles_and_manual_split_are_pinned_exactly(self):
        manual = multi_gpu_data()
        manual["strata"]["setup_args"]["layer_split"] = "32"
        self.assertEqual([], validate(manual))
        roles = multi_gpu_data()  # the 4090 (card 1) as Main: Helpers by number, Main last
        roles["host"]["gpus"].reverse()
        roles["strata"]["setup_args"].update(gpus=[0, 1], gpu_roles={"0": "helper", "1": "main"})
        self.assertEqual([], validate(roles))
        combined = copy.deepcopy(roles)
        combined["strata"]["setup_args"]["layer_split"] = "24"
        combined["strata"]["trim_stage_weights"] = True
        combined["strata"]["expected_engine_flags"].append("--trim-stage-weights")
        self.assertEqual([], validate(combined))
        combined["strata"]["setup_args"]["layer_split"] = "auto"
        self.assertTrue(any(p.startswith("strata.trim_stage_weights:") for p in validate(combined)))
        for name, change in (
                ("main not last", lambda s: s.update(gpu_roles={"0": "main", "1": "helper"})),
                ("card off", lambda s: s.update(gpu_roles={"0": "off", "1": "main"})),
                ("integer keys", lambda s: s.update(gpu_roles={0: "helper", 1: "main"})),
                ("missing card", lambda s: s.update(gpu_roles={"1": "main"}))):
            with self.subTest(name=name):
                changed = copy.deepcopy(roles)
                changed["strata"]["setup_args"]["layer_split"] = "24"
                change(changed["strata"]["setup_args"])
                self.assertTrue(validate(changed))
        single = single_gpu_data()
        single["strata"]["setup_args"]["gpu_roles"] = {"0": "main"}
        self.assertTrue(validate(single))

    def test_single_card_cannot_claim_multi_setup_or_mismatched_selection(self):
        baseline = single_gpu_data()
        self.assertEqual([], validate(baseline))
        for key, value in (("gpus", [0, 1]), ("layer_split", "auto"), ("gpu", baseline["host"]["gpu_index"] + 1)):
            with self.subTest(key=key):
                data = copy.deepcopy(baseline)
                data["strata"]["setup_args"][key] = value
                self.assertTrue(validate(data))


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.data = read_json(PROFILE)

    def test_neutral_gguf_projection_drops_low_ram_variants_without_changing_the_source(self):
        path = Path(__file__).resolve().parents[2] / (
            "profiles/win11-rtx4090-coder-iq1m-131k-lowram-strata0.1.34-omp18.4.10.json")
        for variant in ("--resident-experts", "--mmap-experts"):
            selected = read_json(path)
            flags = selected["strata"]["expected_engine_flags"]
            flags[:] = [flag for flag in flags if flag not in ("--resident-experts", "--mmap-experts")]
            flags.append(variant)
            selected["strata"]["forbidden_engine_flags"] = [
                flag for flag in selected["strata"]["forbidden_engine_flags"] if flag != variant]
            before = copy.deepcopy(selected)
            with self.subTest(variant=variant):
                self.assertEqual([], validate(selected))
                data = plain_gguf_data(selected)
                self.assertEqual("off", data["strata"]["setup_args"]["low_ram"])
                self.assertFalse({"--resident-experts", "--mmap-experts"}
                                 & set(data["strata"]["expected_engine_flags"]))
                self.assertEqual([], validate(data))
                self.assertEqual(before, selected)

    def test_default_subject_helpers_drop_drafting_without_changing_the_selected_profile(self):
        selected = read_json(QWEN38_BASE)
        selected["strata"]["drafting"] = "dflash2"
        selected["strata"]["drafting_args"] = {"--draft-conf": "0.5"}
        selected["model"]["dflash2_source"] = {"fixture": "selected drafter"}
        before = copy.deepcopy(selected)
        original_read = read_json

        def selected_read(path):
            return copy.deepcopy(selected) if path == QWEN38_BASE else original_read(path)

        with patch("tests.unit.test_profile.read_json", side_effect=selected_read):
            for helper in (unpipelined_data, single_gpu_data, multi_gpu_data, calibrated_multi_gpu_data, component_data):
                with self.subTest(helper=helper.__name__):
                    data = helper()
                    self.assertNotIn("drafting", data["strata"])
                    self.assertNotIn("drafting_args", data["strata"])
                    self.assertNotIn("dflash2_source", data["model"])
                    self.assertEqual(selected["omp"], data["omp"])
        self.assertEqual(before, selected)
        self.assertEqual(self.data, original_read(PROFILE))

    def test_batch_mtp_accepts_only_a_true_single_card_slot_pin_on_engine_0154_or_newer(self):
        data = single_gpu_data()
        strata = data["strata"]
        strata.pop("engine_component", None)
        strata.update(engine_version="0.1.54", batch_mtp=True)
        strata["setup_args"]["parallel"] = 4
        strata["expected_engine_flags"].append("--batch-mtp")
        strata["forbidden_engine_flags"] = [f for f in strata["forbidden_engine_flags"] if f != "--batch-mtp"]
        for version in ("0.1.54", "0.1.54.1", "0.1.55"):
            with self.subTest(version=version):
                strata["engine_version"] = version
                self.assertEqual([], validate(data))
        cases = [(f"value {value!r}", lambda d, value=value: d["strata"].update(batch_mtp=value))
                 for value in (False, 1, "true", None)]
        cases += [("missing flag", lambda d: d["strata"]["expected_engine_flags"].remove("--batch-mtp")),
                  ("raw flag", lambda d: d["strata"].pop("batch_mtp")),
                  ("duplicate flag", lambda d: d["strata"]["expected_engine_flags"].append("--batch-mtp")),
                  ("valued flag", lambda d: d["strata"]["expected_engine_flags"].append("true")),
                  ("no slots", lambda d: d["strata"]["setup_args"].pop("parallel")),
                  ("one slot", lambda d: d["strata"]["setup_args"].update(parallel=1)),
                  ("boolean slots", lambda d: d["strata"]["setup_args"].update(parallel=True)),
                  ("older engine", lambda d: d["strata"].update(engine_version="0.1.53")),
                  ("old measured engine", lambda d: d["strata"].update(engine_version="0.1.40.2")),
                  ("unknown engine", lambda d: d["strata"].update(engine_version="unversioned"))]
        for name, change in cases:
            with self.subTest(name=name):
                changed = copy.deepcopy(data)
                change(changed)
                problems = validate(changed)
                self.assertTrue(any(p.startswith("strata.batch_mtp:") for p in problems), problems)
        pair = multi_gpu_data()
        pair["strata"].update(engine_version="0.1.54", batch_mtp=True)
        pair["strata"]["setup_args"]["parallel"] = 4
        pair["strata"]["expected_engine_flags"].append("--batch-mtp")
        problems = validate(pair)
        self.assertIn("strata.batch_mtp: requires a single-card profile", problems)
        self.assertTrue(any("runtime split/batch" in p for p in problems), problems)

    def test_trim_stage_weights_accepts_only_a_true_manual_two_card_split_pin(self):
        data = multi_gpu_data()
        strata = data["strata"]
        strata.update(engine_version="0.1.54", trim_stage_weights=True)
        strata["setup_args"]["layer_split"] = "24"
        strata["expected_engine_flags"].append("--trim-stage-weights")
        strata["forbidden_engine_flags"] = [f for f in strata["forbidden_engine_flags"] if f != "--trim-stage-weights"]
        self.assertEqual([], validate(data))
        cases = [(f"value {value!r}", lambda d, value=value: d["strata"].update(trim_stage_weights=value))
                 for value in (False, 1, "true", None)]
        cases += [("missing flag", lambda d: d["strata"]["expected_engine_flags"].remove("--trim-stage-weights")),
                  ("raw flag", lambda d: d["strata"].pop("trim_stage_weights")),
                  ("duplicate flag", lambda d: d["strata"]["expected_engine_flags"].append("--trim-stage-weights")),
                  ("valued flag", lambda d: d["strata"]["expected_engine_flags"].append("true")),
                  ("auto split", lambda d: d["strata"]["setup_args"].update(layer_split="auto")),
                  ("absent split", lambda d: d["strata"]["setup_args"].pop("layer_split")),
                  ("integer split", lambda d: d["strata"]["setup_args"].update(layer_split=24))]
        for name, change in cases:
            with self.subTest(name=name):
                changed = copy.deepcopy(data)
                change(changed)
                problems = validate(changed)
                self.assertTrue(any(p.startswith("strata.trim_stage_weights:") for p in problems), problems)
        single = single_gpu_data()
        single["strata"]["trim_stage_weights"] = True
        single["strata"]["expected_engine_flags"].append("--trim-stage-weights")
        self.assertIn("strata.trim_stage_weights: requires a multi-card layer-split profile", validate(single))

    def test_ple_io_pins_only_stock_direct_reads(self):
        pair = multi_gpu_data()
        pair["profile_id"] = ("win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking"
                              "-strata0.2.7-omp18.13.2")
        pair["strata"]["setup_args"].pop("parallel", None)
        pair["strata"].update(engine_version="0.1.52", pipeline_windows=2, ple_io="direct")
        pair["strata"]["expected_engine_flags"].extend(["--pipeline-windows", "2", "--ple-io", "direct"])
        self.assertEqual([], validate(pair))
        single = single_gpu_data()
        single["strata"].pop("engine_component", None)
        single["strata"].update(engine_version="0.1.52", ple_io="direct")
        single["strata"]["expected_engine_flags"].extend(["--ple-io", "direct"])
        self.assertEqual([], validate(single))
        newer = copy.deepcopy(single)
        newer["strata"]["engine_version"] = "0.1.53"
        self.assertEqual([], validate(newer))

        def without_flag(data):
            flags = data["strata"]["expected_engine_flags"]
            index = flags.index("--ple-io")
            del flags[index:index + 2]

        def ram_flag(data):
            flags = data["strata"]["expected_engine_flags"]
            flags[flags.index("--ple-io") + 1] = "ram"

        cases = [(f"value {value!r}", lambda d, value=value: d["strata"].update(ple_io=value))
                 for value in ("ram", "Direct", True, None)]
        cases += [("field without flag", without_flag),
                  ("flag without field", lambda d: d["strata"].pop("ple_io")),
                  ("ram flag with field", ram_flag),
                  ("duplicate flag", lambda d: d["strata"]["expected_engine_flags"].extend(["--ple-io", "direct"])),
                  ("older engine", lambda d: d["strata"].update(engine_version="0.1.51")),
                  ("unknown engine", lambda d: d["strata"].update(engine_version="unversioned"))]
        for name, change in cases:
            with self.subTest(name=name):
                changed = copy.deepcopy(pair)
                change(changed)
                problems = validate(changed)
                self.assertTrue(any(p.startswith("strata.ple_io:") for p in problems), problems)
        old_component = component_data()
        old_component["strata"]["ple_io"] = "direct"
        old_component["strata"]["expected_engine_flags"].extend(["--ple-io", "direct"])
        self.assertTrue(any(p.startswith("strata.ple_io:") for p in validate(old_component)))
        stock_ram = copy.deepcopy(pair)
        stock_ram["strata"].pop("ple_io")
        ram_flag(stock_ram)
        self.assertEqual([], validate(stock_ram))

    def test_profile_ids_leave_room_for_lane_variants(self):
        pair_id = ("win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking"
                   "-strata0.2.7-omp18.13.2")
        self.assertEqual(91, len(pair_id))
        route = read_json(Path(__file__).resolve().parents[2] / "schemas/client-route.schema.json")
        schemas = [route["properties"]["profile_id"],
                   route["properties"]["members"]["items"]["properties"]["server_profile"]]
        batch_id = "win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0"
        trim_id = ("win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking"
                   "-strata0.2.8-omp18.14.0")
        env_id = ("win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking"
                  "-strata0.2.9-omp18.15.0")
        self.assertEqual(118, len(env_id))
        for identifier, accepted in ((pair_id, True), (batch_id, True), (trim_id, True),
                                     (env_id, True),
                                     ("a" * 120, True), ("a" * 121, False)):
            with self.subTest(length=len(identifier)):
                self.data["profile_id"] = identifier
                problems = [p for p in validate(self.data) if p.startswith("profile_id:")]
                self.assertEqual(accepted, not problems, problems)
                for schema in schemas:
                    self.assertEqual(accepted, not schema_errors(identifier, schema))

    def test_committed_profile_and_canonical_fingerprint(self):
        profile = load(PROFILE)
        self.assertEqual([], validate(self.data))
        from omp_strata.profile import Profile
        reordered = dict(reversed(list(self.data.items())))
        self.assertEqual(profile.fingerprint, Profile(PROFILE, reordered).fingerprint)
        changed = copy.deepcopy(self.data)
        changed["omp"]["max_tokens"] -= 1
        self.assertNotEqual(profile.fingerprint, Profile(PROFILE, changed).fingerprint)

    def test_missing_component_pins(self):
        cases = [("strata", "commit"), ("omp", "source_commit"), ("model", "revision"),
                 ("omp", "artifacts"), ("model", "files"), ("strata", "artifacts", "engine_archive")]
        if "mtp_source" in self.data["model"]:
            cases.append(("model", "mtp_source", "revision"))
        for keys in cases:
            with self.subTest(keys=keys):
                data = copy.deepcopy(self.data)
                parent = data
                for key in keys[:-1]:
                    parent = parent[key]
                del parent[keys[-1]]
                self.assertTrue(validate(data))
        legacy = component_data()
        del legacy["strata"]["artifacts"]["llama_cpp_archive"]
        self.assertIn("strata.artifacts.llama_cpp_archive: missing artifact pin", validate(legacy))
        for key in ("sha256", "bytes", "url", "sha256_source"):
            with self.subTest(artifact_pin=key):
                data = copy.deepcopy(self.data)
                del data["omp"]["artifacts"]["linux-x64"][key]
                self.assertTrue(validate(data))

    def test_artifact_urls_are_immutable_https(self):
        for url in ("http://example.com/pinned", "https://example.com/releases/latest/binary",
                    "https://example.com/resolve/main/model"):
            with self.subTest(url=url):
                self.data["omp"]["artifacts"]["linux-x64"]["url"] = url
                self.assertTrue(validate(self.data))

    def test_sentinels_cannot_reach_launch(self):
        for value in ("RESOLVE_" + "MODEL", "TO" + "DO", "<" + "placeholder>"):
            with self.subTest(value=value):
                self.data["strata"]["model_name"] = value
                self.assertTrue(validate(self.data))

    def test_budgets_route_key_policy_and_setup(self):
        changes = [("strata", "setup_args", "context", 100000),
                   ("omp", "context_window", 8192),
                   ("omp", "max_tokens", self.data["omp"]["context_window"] // 2 + 1),
                   ("server", "listen_host", "0.0.0.0"),
                   ("server", "api_key_env", ""),
                   ("strata", "setup_args", "low_ram", "auto"),
                   ("strata", "setup_args", "vision", "yes"),
                   ("strata", "setup_args", "experimental_speed_projection", "on")]
        for *keys, value in changes:
            with self.subTest(keys=keys):
                data = copy.deepcopy(self.data)
                parent = data
                for key in keys[:-1]:
                    parent = parent[key]
                parent[keys[-1]] = value
                self.assertTrue(validate(data))

    def test_unsupported_capabilities_and_tuning(self):
        for capability in ("vision", "remote_client", "durable_engine_state", "multi_tenant"):
            with self.subTest(capability=capability):
                data = copy.deepcopy(self.data)
                data["capabilities"][capability] = True
                self.assertTrue(validate(data))
        for flag in ("--pcie-frac", "--pool-workers", "--spec-min-p-tuned", "--adapt-every"):
            with self.subTest(flag=flag):
                data = copy.deepcopy(self.data)
                data["strata"]["expected_engine_flags"].extend([flag, "1"])
                self.assertTrue(validate(data))
        flash = read_json(QWEN38_BASE)
        flash["strata"]["forbidden_engine_flags"].append("--max-context")
        self.assertTrue(validate(flash))

    def test_tuning_flags_need_the_exact_pinned_stock_calibration(self):
        calibrated = read_json(Path(__file__).resolve().parents[2] /
                               "profiles/win11-rtx3090-iq3s-131k-calibrated-strata0.1.36-omp18.4.12.json")
        self.assertEqual([], validate(calibrated))

        def flags(data, flag, value):
            out = data["strata"]["expected_engine_flags"]
            out[out.index(flag) + 1] = value

        cases = [("calibration removed", lambda d: d["strata"].pop("calibration"), "must stay off unless"),
                 ("stock default kept", lambda d: flags(d, "--spec-min-p", "0.5"), "--spec-min-p must be"),
                 ("unpinned value", lambda d: flags(d, "--pcie-frac", "0.35"), "--pcie-frac must be"),
                 ("unpinned tuning flag", lambda d: d["strata"]["expected_engine_flags"].extend(["--pool-workers", "6"]),
                  "--pool-workers must be"),
                 ("non-calibration flag", lambda d: d["strata"]["calibration"]["settings"].update({"--adapt-every": "8"}),
                  "not a stock calibration setting"),
                 ("nothing kept", lambda d: d["strata"]["calibration"].update(settings={}), "nonempty settings"),
                 ("no provenance", lambda d: d["strata"]["calibration"].pop("source_fingerprint"), "source_profile")]
        for name, change, error in cases:
            with self.subTest(name):
                data = copy.deepcopy(calibrated)
                change(data)
                self.assertTrue(any(error in p for p in validate(data)), validate(data))

    def test_slots_and_stock_tips_only_as_stock_setup_writes_and_recommends_them(self):
        base = read_json(Path(__file__).resolve().parents[2] /
                         "profiles/win11-rtxpro6000-iq3s-131k-strata0.1.40.2-omp18.8.0.json")
        tips = {"--conversation-cache-mib": "8192", "--prefill": "auto:32768"}

        def variant(parallel=4, pinned=None, flags=()):
            data = copy.deepcopy(base)
            if parallel is not None:
                data["strata"]["setup_args"]["parallel"] = parallel
            if pinned is not None:
                data["strata"]["stock_tips"] = pinned
            out = data["strata"]["expected_engine_flags"]
            for flag, value in flags:  # as stock's tip says: a value replaced, else the flag added
                if flag in out:
                    out[out.index(flag) + 1] = value
                else:
                    out += [flag, value]
            return data

        applied = list(tips.items())
        self.assertEqual([], validate(variant(pinned=tips, flags=applied)))
        cases = [("one slot", variant(parallel=1), "setup_args.parallel"),
                 ("past the engine's batch", variant(parallel=9), "setup_args.parallel"),
                 ("not a count", variant(parallel=True), "setup_args.parallel"),
                 ("not stock's value", variant(pinned={"--conversation-cache-mib": "16384"},
                                               flags=[("--conversation-cache-mib", "16384")]), "strata.stock_tips"),
                 ("pinned, not applied", variant(pinned=tips, flags=applied[:1]), "--prefill must be the pinned"),
                 ("cache without its tip", variant(flags=applied[:1]), "only as stock setup's pinned tip"),
                 ("unrecommended cache flag", variant(pinned=tips, flags=applied + [("--conversation-cache-slots", "8")]),
                  "--conversation-cache-slots only as"),
                 ("prefill without its tip", variant(flags=applied[1:]), "--prefill other than")]
        for name, data, error in cases:
            with self.subTest(name):
                self.assertTrue(any(error in p for p in validate(data)), validate(data))

    def test_engine_0148_parks_automatically_unless_a_cache_flag_is_pinned(self):
        # Batch slots and stock's parking tip pin keeping; engine 0.1.48 without --conversation-cache-mib sizes its own
        # cache from the RAM free after load (Strata #3493), and an explicit flag (0 included) replaces that.
        base = read_json(Path(__file__).resolve().parents[2] /
                         "profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.2-omp18.10.1.json")

        def kinds(engine, parallel=None, tip=False, flag=None):
            data = copy.deepcopy(base)
            data["strata"]["engine_version"] = engine
            if parallel:
                data["strata"]["setup_args"]["parallel"] = parallel
            if tip:
                data["strata"]["stock_tips"] = {"--conversation-cache-mib": "8192"}
                data["strata"]["expected_engine_flags"] += ["--conversation-cache-mib", "8192"]
            if flag is not None:
                data["strata"]["expected_engine_flags"] += ["--conversation-cache-mib", flag]
            profile = Profile(Path("profile.json"), data)
            return profile.keeps_conversations, profile.parks_automatically

        cases = {("0.1.47",): (False, False), ("0.1.47", 4): (True, False), ("0.1.47", None, True): (True, False),
                 ("0.1.48",): (False, True), ("0.1.48.1",): (False, True), ("0.1.48", 4): (True, True),
                 ("0.1.48", None, True): (True, False), ("0.1.48", None, False, "0"): (False, False)}
        for arguments, expected in cases.items():
            with self.subTest(arguments=arguments):
                self.assertEqual(expected, kinds(*arguments))

    def test_pool_workers_only_as_stock_setups_hybrid_cpu_recommendation(self):
        profiles = Path(__file__).resolve().parents[2] / "profiles"
        current = read_json(profiles / "win11-rtx3090-iq3s-131k-strata0.1.39-omp18.5.0.json")
        older = read_json(profiles / "win11-rtx3090-iq3s-131k-strata0.1.38-omp18.5.0.json")
        calibrated = read_json(profiles / "win11-rtx3090-iq3s-131k-calibrated-strata0.1.36-omp18.4.12.json")

        def variant(base, cores, workers):
            data = copy.deepcopy(base)
            if cores is not None:
                data["host"]["cpu_cores"] = cores
            if workers is not None:  # as the draft does: a planned flag leaves the forbidden list
                data["strata"]["expected_engine_flags"] += ["--pool-workers", workers]
                data["strata"]["forbidden_engine_flags"] = [
                    f for f in data["strata"]["forbidden_engine_flags"] if f != "--pool-workers"]
            return data

        hotfix = copy.deepcopy(current)  # a hotfix release (v0.1.40.1) keeps its base's stock recommendation
        hotfix["strata"].update(tag="v0.1.39.1", engine_version="0.1.39.1")
        for base, cores, workers in ((current, [8, 16], "15"), (current, [8, 8], None), (current, None, None),
                                     (hotfix, [8, 16], "15")):
            with self.subTest(valid=(base["strata"]["engine_version"], cores, workers)):
                self.assertEqual([], validate(variant(base, cores, workers)))
        cases = [("missing on a hybrid CPU", current, [8, 16], None, "recommendation 15"),
                 ("another count", current, [8, 16], "23", "recommendation 15"),
                 ("not more efficiency cores", current, [8, 8], "15", "must stay off unless"),
                 ("stock 0.1.38 writes none", older, [8, 16], "15", "must stay off unless"),
                 ("one count", current, [8], None, "host.cpu_cores"),
                 ("zero cores", current, [8, 0], None, "host.cpu_cores"),
                 ("strings", current, ["8", "16"], None, "host.cpu_cores")]
        for name, base, cores, workers, error in cases:
            with self.subTest(name):
                problems = validate(variant(base, cores, workers))
                self.assertTrue(any(error in p for p in problems), problems)
        data = variant(current, [8, 16], "15")
        data["strata"]["calibration"] = calibrated["strata"]["calibration"]
        self.assertTrue(any("calibration on a hybrid CPU is unreviewed" in p for p in validate(data)))

    def test_context_past_the_trained_length_needs_exactly_stock_yarn(self):
        profiles = Path(__file__).resolve().parents[2] / "profiles"
        scaled = read_json(profiles / "win11-rtx3090-coder-iq1m-524k-strata0.1.36-omp18.4.12.json")
        trained = read_json(profiles / "win11-rtx3090-coder-iq1m-262k-strata0.1.36-omp18.4.12.json")
        self.assertEqual([], validate(scaled))
        self.assertEqual([], validate(trained))

        def without_rope(data):
            flags = data["strata"]["expected_engine_flags"]
            i = flags.index("--rope-scaling")
            del flags[i:i + 4]

        def rope_scale(data, value):
            flags = data["strata"]["expected_engine_flags"]
            flags[flags.index("--rope-scale") + 1] = value

        cases = [(scaled, without_rope), (scaled, lambda d: rope_scale(d, "1.5")),
                 (trained, lambda d: d["strata"]["expected_engine_flags"].extend(
                     ["--rope-scaling", "yarn", "--rope-scale", "1"]))]
        for base, change in cases:
            with self.subTest(context=base["strata"]["setup_args"]["context"]):
                data = copy.deepcopy(base)
                change(data)
                self.assertTrue(any("rope scaling must be stock setup's" in p for p in validate(data)), validate(data))

    def test_python_lock_null_is_draft_only(self):
        for status in ("draft", "candidate", "qualified"):
            for digest in (None, "a" * 64, "a" * 63):
                with self.subTest(status=status, digest=digest):
                    data = copy.deepcopy(self.data)
                    data["status"] = status
                    data["strata"]["python_lock"]["sha256"] = digest
                    problems = validate(data)
                    expected_valid = digest == "a" * 64 or (digest is None and status == "draft")
                    self.assertEqual(expected_valid, not problems, problems)

    def test_budget_flag_cannot_enable_budget_mode_for_another_model(self):
        self.data = plain_gguf_data(read_json(QWEN38_BASE))
        self.data["strata"]["forbidden_engine_flags"] = []
        self.data["strata"]["expected_engine_flags"].extend(["--resident-budget-gib", "71"])
        self.assertTrue(any("only for stock budget models" in p for p in validate(self.data)))

    def test_budget_model_requires_its_planned_budget_without_low_ram_flags(self):
        data = read_json(Path(__file__).resolve().parents[2] /
                         "profiles/win11-rtx3090-ud-q4kxl-131k-strata0.1.36-omp18.4.12.json")
        self.assertEqual([], validate(data))
        for budget in ("40", "", "71.5"):
            with self.subTest(budget=budget):
                changed = copy.deepcopy(data)
                flags = changed["strata"]["expected_engine_flags"]
                flags[flags.index("--resident-budget-gib") + 1] = budget
                self.assertTrue(any("must equal" in p for p in validate(changed)))
        for low_ram, flag in (("on", None), ("off", "--mmap-experts"), ("off", "--resident-experts"),
                              ("off", "--experts")):
            with self.subTest(low_ram=low_ram, flag=flag):
                changed = copy.deepcopy(data)
                changed["strata"]["setup_args"]["low_ram"] = low_ram
                if flag:
                    changed["strata"]["expected_engine_flags"].append(flag)
                self.assertTrue(any("map GGUF experts in place" in p for p in validate(changed)))

    def test_legacy_budget_models_are_exactly_the_reviewed_unsloth_pair(self):
        data = read_json(Path(__file__).resolve().parents[2] /
                         "profiles/win11-rtx3090-ud-q4kxl-131k-strata0.1.36-omp18.4.12.json")
        for family, model, valid in (("unsloth", "UD-Q4_K_XL", True), ("unsloth", "UD-IQ4_XS", True),
                                      ("qwen", "UD-IQ4_XS", False), ("unsloth", "Q8_0", False),
                                      ("unsloth", "UD-Q5_K_XL", False)):
            changed = copy.deepcopy(data)
            changed["strata"]["setup_args"].update(family=family, model=model)
            with self.subTest(family=family, model=model):
                self.assertEqual(valid, not validate(changed), validate(changed))
        for model in ("UD-Q4_K_XL", "UD-IQ4_XS"):
            changed = multi_gpu_data()
            changed["strata"]["setup_args"].update(family="unsloth", model=model)
            self.assertIn("strata: budget lanes are not supported for multi-GPU", validate(changed))

    def test_stock_resident_unsloth_environment_is_exact_and_not_an_engine_env_pin(self):
        from omp_strata.profile import unsloth_resident_setup_env
        data = plain_gguf_data(single_gpu_data())
        strata = data["strata"]
        strata["setup_args"].update(family="unsloth", model="UD-IQ4_XS")
        # Stock's exact env for the candidate's engine: 0.1.59+ leaves STRATA_HC_Q8 to the engine.
        strata["setup_env"] = unsloth_resident_setup_env("UD-IQ4_XS", strata["engine_version"])
        self.assertEqual([], validate(data))
        for env in (None, {}, {"STRATA_HC_Q8": "1"}, {"STRATA_HC_Q8": 1, "STRATA_ROUTE_TAIL_SKIP": "0"},
                    {"STRATA_HC_Q8": "1", "STRATA_ROUTE_TAIL_SKIP": "1"},
                    strata["setup_env"] | {"STRATA_OTHER": "1"}):
            changed = copy.deepcopy(data)
            changed["strata"]["setup_env"] = env
            with self.subTest(env=env):
                self.assertTrue(validate(changed))
        # Composition is supported only on a reviewed engine, independently of
        # the older tuple selected by dev-env for this test invocation.
        combined = plain_gguf_data(read_json(Path(__file__).resolve().parents[2] /
            "profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3.json"))
        combined["strata"]["setup_args"].update(family="unsloth", model="UD-IQ4_XS")
        combined["strata"]["setup_env"] = unsloth_resident_setup_env("UD-IQ4_XS", "0.1.59")
        combined["strata"]["engine_env"] = dict(ENGINE_ENV_GROUPS["gdn_stack"])
        self.assertEqual([], validate(combined))
        older = plain_gguf_data(read_json(Path(__file__).resolve().parents[2] /
            "profiles/win11-rtx5090-coder-iq1m-131k-strata0.1.30-omp18.4.6.json"))
        older["strata"]["setup_args"].update(family="unsloth", model="UD-IQ4_XS")
        older["strata"]["setup_env"] = unsloth_resident_setup_env("UD-IQ4_XS", "0.1.30")
        older["strata"]["engine_env"] = dict(ENGINE_ENV_GROUPS["gdn_stack"])
        self.assertEqual(["strata.engine_env: engine version outside the exact reviewed set"], validate(older))
        for change in (lambda s: s.update(engine_env={"STRATA_GDN_TC": "1", "STRATA_GDN_CONVL2": "3"}),
                       lambda s: s.pop("setup_env"),
                       lambda s: s.update(budget_plan={"resident_budget_gib": 55}),
                       lambda s: s["expected_engine_flags"].extend(["--resident-budget-gib", "55"]),
                       lambda s: s["setup_args"].update(family="qwen", model="IQ3_S"),
                       lambda s: s["setup_args"].update(model="UD-Q5_K_XL")):
            changed = copy.deepcopy(data)
            change(changed["strata"])
            self.assertTrue(validate(changed))

    def test_stock_resident_ud_q4_k_xl_environment_validates_without_a_ram_budget(self):
        from omp_strata.profile import unsloth_resident_setup_env
        data = plain_gguf_data(single_gpu_data())
        strata = data["strata"]
        strata["setup_args"].update(family="unsloth", model="UD-Q4_K_XL")
        strata["setup_env"] = unsloth_resident_setup_env("UD-Q4_K_XL", strata["engine_version"])
        self.assertEqual([], validate(data))
        for change in (lambda s: s.pop("setup_env"),
                       lambda s: s.update(setup_env={"STRATA_HC_Q8": "1", "STRATA_ROUTE_TAIL_SKIP": "1"}),
                       lambda s: s.update(engine_env={"STRATA_GDN_TC": "1", "STRATA_GDN_CONVL2": "3"}),
                       lambda s: s["expected_engine_flags"].extend(["--resident-budget-gib", "71"])):
            changed = copy.deepcopy(data)
            change(changed["strata"])
            self.assertTrue(validate(changed))
