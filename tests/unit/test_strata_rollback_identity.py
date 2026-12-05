"""Derived Strata identities for profiles committed before the current admission."""
import json
from pathlib import Path
import unittest

from omp_strata import dsv41
from omp_strata.common import canonical_json, release_version, sha256_bytes
from omp_strata.lifecycle import STAGE_ORDER_REVIEWED_ENGINES, start_fallback_lines
from omp_strata.profile import engine_env_group_values, engine_env_groups, load, runtime_build_labels, start_path_sources


REPO = Path(__file__).resolve().parents[2]


def rollback_identity(*, since=(0,), before=(0, 2, 23)):
    profiles, engines = {}, {}
    for path in sorted((REPO / "profiles").glob("*.json")):
        profile = load(path)
        strata = profile.data["strata"]
        if not since <= release_version(strata["tag"]) < before:
            continue
        version = strata["engine_version"]
        if version not in engines:
            engines[version] = {
                "start_path_sources": list(start_path_sources(version)),
                "engine_env_group_values": {},
                "stage_order_reviewed": version.lstrip("v") in STAGE_ORDER_REVIEWED_ENGINES,
                "start_fallback_lines": [[name, marker] for name, marker in start_fallback_lines(version).items()],
            }
        # The legacy DeepSeek lane has its own pinned env rather than Qwen engine groups.
        groups = (sorted(engine_env_groups(strata["engine_env"], version))
                  if "engine_env" in strata and not dsv41.is_pinned(profile.data) else [])
        if groups:
            tables = engine_env_group_values(version)
            engines[version]["engine_env_group_values"].update((name, tables[name]) for name in groups)
        profiles[path.name] = {
            "fingerprint": profile.fingerprint,
            "engine_version": version,
            "engine_env_groups": groups,
            "runtime_build_labels": sorted(runtime_build_labels(strata)),
        }
    return {"profiles": profiles, "engines": engines}


class StrataRollbackIdentityTests(unittest.TestCase):
    def test_rollback_identity_matches_pre_admission(self):
        golden = json.loads((REPO / "tests/fixtures/strata-rollback-identity.json").read_text(encoding="utf-8"))
        self.assertEqual(golden, rollback_identity())

    def test_0223_rollback_identity_matches_pre_admission(self):
        # Four v0.2.23 profiles added since the earlier golden; computed at be420ae.
        snapshot = rollback_identity(since=(0, 2, 23), before=(0, 2, 27))
        self.assertEqual("958e8d13a1cf5481bc51d8ba449d20c336d83140810471ec731f367ed1734e10",
                         sha256_bytes(canonical_json(snapshot)))
