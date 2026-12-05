#!/usr/bin/env python3
"""Discover one frozen Strata release; track, but never run, each host's qualification.

Usage: python3 scripts/campaign.py open --release v0.1.45
       python3 scripts/campaign.py status [--release v0.1.45]
       python3 scripts/campaign.py add-first --release TAG --omp-tag TAG --profile ID --reason TEXT
       python3 scripts/campaign.py set-host --release v0.1.45 --profile ID --status queued

Exit 0 = recorded/read, 2 = refused, 4 = unavailable metadata (never no update).
"""
from __future__ import annotations

import argparse
import contextlib
import json
from pathlib import Path
import re
import sys
import threading

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from omp_strata import lifecycle
from omp_strata.common import atomic_write_json, canonical_json, prerelease_tag, read_json, sha256_bytes, utc_now
from omp_strata.profile import PROFILE_ID
from omp_strata.receipts import schema_errors
from scripts.upstream_watch import (API, Incomplete, REPOS, assert_same_release, auth_token, campaign_name,
                                   client_matches, discover_release, version)
from scripts.verify_release import verify

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas/release-campaign.schema.json"
# Lanes, not version pins. Only qualified release manifests select their predecessors.
# One derived row per lane. A lane lists its stock variants' profile families (each a profile of its own, AGENTS.md); its
# predecessor is the newest qualified profile across them, and the next candidate keeps that variant. Several qualified
# variants at the same Strata and OMP release rank by this order, the lane's current variant last.
LANES = (
    (("win11-rtxpro6000-iq3s-262k-slots4-parking",
      "win11-rtxpro6000-iq3s-262k-slots4-pledirect-parking",
      "win11-rtxpro6000-iq3s-262k-slots4-batchmtp-parking",
      "win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking",
      "win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking",
      "win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpgt-parking",
      "win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking",
      "win11-rtxpro6000-iq3s-262k-slots4-df2conf055-pledirect-kvvram-envpg-parking",
      "win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking"),
     "rtxpro6000-win-a", "server"),
    # IQ3_S low-RAM families rank below the Coder: the 131K one is a qualified non-current alternate (owner,
    # 2026-11-09), the 262K one a draft screen, so neither becomes a lane's predecessor while the Coder qualifies.
    (("win11-rtx5090-iq3s-131k-lowram", "win11-rtx5090-coder-iq1m-131k"), "rtx5090-win-a", "server"),
    (("win11-rtx5090-iq3s-262k-lowram-kvvram-kvgrow-envg",
      "win11-rtx5090-coder-iq1m-262k", "win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow",
      "win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt",
      "win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgc",
      "win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg"), "rtx5090-win-a", "server"),
    (("win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking",
      "win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking",
      "win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking",
      "win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking",
      "win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking",
      "win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gw",
      "win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking",
      "win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gts",
      "win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt",
      "win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt"),
     "rtx3090-win-a", "server"),
    (("client-rtxpro6000-262k", "client-rtxpro6000-262k-batchmtp-pledirect",
      "client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg", "client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg",
      "client-rtxpro6000-262k-df2-pledirect-kvvram-envpgt", "client-rtxpro6000-262k-df2-pledirect-kvvram-envpg"),
     "mac-studio-client", "client-route"),
)
PROFILE_TUPLE_SUFFIX = r"-strata[0-9.]+-omp[0-9.]+"
TRANSITIONS = {
    "pending": {"queued", "blocked"}, "queued": {"running", "blocked"},
    "running": {"qualified", "failed", "blocked"}, "failed": {"queued", "blocked"},
    "blocked": {"queued"}, "qualified": set(),
}


def state(hosts):
    live = [row for row in hosts if "superseded_by" not in row]
    if not live:
        return "superseded"
    if all(row["status"] == "qualified" for row in live):
        return "complete"
    return "running" if any(row["status"] in ("running", "qualified", "failed") for row in live) else "pending"


def validate(record):
    errors = schema_errors(record, read_json(SCHEMA))
    if errors:
        raise ValueError("invalid campaign: " + "; ".join(errors))
    if len({a["name"] for a in record["assets"]}) != len(record["assets"]):
        raise ValueError("duplicate campaign asset")
    if record["schema_version"] >= 2:
        if len({a["id"] for a in record["assets"]}) != len(record["assets"]):
            raise ValueError("duplicate campaign asset id")
        if record["prerelease"] != (prerelease_tag(record["tag"]) or record["github_prerelease"]):
            raise ValueError("campaign prerelease classification does not match its source")
        for asset in record["assets"]:
            expected = f"https://github.com/{record['repository']}/releases/download/{record['tag']}/{asset['name']}"
            if asset["url"] != expected:
                raise ValueError("campaign asset URL does not match its source")
    if record["schema_version"] == 3:
        omp = record["omp_release"]
        if (omp["tag"] != record["omp_tag"] or omp["prerelease"]
                or omp["github_prerelease"] or prerelease_tag(omp["tag"])):
            raise ValueError("campaign OMP snapshot must match its stable OMP tag")
        if len({a["id"] for a in omp["assets"]}) != len(omp["assets"]) or len(
                {a["name"] for a in omp["assets"]}) != len(omp["assets"]):
            raise ValueError("duplicate OMP campaign asset")
        for asset in omp["assets"]:
            if asset["url"] != f"https://github.com/{REPOS['omp']}/releases/download/{omp['tag']}/{asset['name']}":
                raise ValueError("OMP campaign asset URL does not match its source")
        if any(not row["profile_id"].endswith("-omp" + record["omp_tag"].removeprefix("v"))
               for row in record["hosts"]):
            raise ValueError("campaign host OMP tag mismatch")
    if len({h["profile_id"] for h in record["hosts"]}) != len(record["hosts"]):
        raise ValueError("duplicate campaign host profile")
    if record["status"] != state(record["hosts"]):
        raise ValueError("campaign status does not match its host rows")
    for row in record["hosts"]:
        if "superseded_by" in row:
            target = row["superseded_by"].split("+omp")
            newer = ((version(target[0]), version(target[1])) > campaign_tuple(record)
                     if len(target) == 2 else version(target[0]) > version(record["tag"]))
            if row["status"] != "pending" or record.get("prerelease", False) or prerelease_tag(target[0]) or not newer:
                raise ValueError("only pending host rows may be superseded by a newer release tuple")
    return record


def campaign_client(record):
    """The client tag a campaign's tuple orders by: its frozen OMP tag, else its newest host row's own pin."""
    return record.get("omp_tag") or max((row["profile_id"].rsplit("-omp", 1)[1] for row in record["hosts"]),
                                        key=version)


def campaign_tuple(record):
    return version(record["tag"]), version(campaign_client(record))


def campaign_path(root, tag, omp_tag=None):
    """The identity alone names the file, in one spelling whichever way either tag is written."""
    return root / "releases" / "campaigns" / campaign_name(tag, omp_tag)


_HELD = threading.local()  # The roots whose campaign lock this thread holds.


def _held_roots():
    if not hasattr(_HELD, "roots"):
        _HELD.roots = set()
    return _HELD.roots


@contextlib.contextmanager
def campaign_lock(root):
    """One campaign writer at a time under `root`: each reads, compares and writes campaign files while holding it.
    It is an OS file lock on an open descriptor: closing it, including when the holder dies, releases the lock, and
    the lock file left on disk is not a held lock. It is not re-entrant: a thread that already holds it is refused."""
    held, key = _held_roots(), Path(root).resolve()
    if key in held:
        raise ValueError("this thread already holds the campaign lock; nested acquisition refused, nothing was written")
    lock = lifecycle.FileLock(root / "local" / "campaigns.lock", timeout=60)
    try:
        lock.__enter__()
    except lifecycle.LifecycleError:
        raise ValueError("another campaign writer holds the campaign lock; nothing was written") from None
    held.add(key)
    try:
        yield
    finally:
        held.discard(key)
        lock.__exit__(None, None, None)


def _keeps_terminal(stored, row):
    if "superseded_by" in stored:
        return row == stored
    if stored["status"] == "qualified":
        return row["status"] == "qualified" and set(stored["result_refs"]) <= set(row["result_refs"])
    return True


def persist(path, record):
    """Write under the repository's campaign lock; preserve terminal rows and allow only a pending first-row append."""
    if path.parents[2].resolve() not in _held_roots():
        raise ValueError(f"{path.name}: writing a campaign requires holding the campaign lock; nothing was written")
    validate(record)
    if path.is_file():
        prior = read_campaign(path)
        stored, rows = prior["hosts"], record["hosts"]
        if len(rows) == len(stored) + 1:
            added = rows[-1]
            kept = (prior["status"] in ("pending", "running") and added["predecessor"] is None
                    and added["status"] == "pending" and "superseded_by" not in added
                    and all(old == row for old, row in zip(stored, rows)))
        else:
            kept = len(stored) == len(rows) and all(map(_keeps_terminal, stored, rows))
        if not kept:
            raise ValueError(f"{path.name}: a terminal host row cannot be replaced; nothing was written")
    atomic_write_json(path, record)


def refuse_alias(root, records, tag, omp_tag, key):
    """One file per release tuple: another identity that already records `key` is named, never redirected to."""
    path = campaign_path(root, tag, omp_tag)
    for prior in records:
        other = campaign_path(root, prior["tag"], prior.get("omp_tag"))
        if other != path and campaign_tuple(prior) == key:
            raise ValueError(f"{other.name} already records the same release tuple as {path.name}; refused")


def read_campaign(path):
    """Select a named campaign only after the entire stored set passes the common identity boundary."""
    for record in campaigns(path.parents[2]):
        if path.name == campaign_name(record["tag"], record.get("omp_tag")):
            return record
    raise ValueError(f"{path.name}: no such campaign")


def campaigns(root):
    """The only stored-campaign decoder: schema/fields, frozen client, canonical name and set-wide alias refusal.

    Readers select from this checked set, never decode an individual file themselves. Writers hold campaign_lock
    across this read and their dependent write; a read-only caller gets no multi-file transaction guarantee.
    """
    records = []
    for path in sorted((root / "releases/campaigns").glob("*.json")):
        try:
            record = validate(read_json(path))
        except ValueError as exc:
            raise ValueError(f"{path.name}: {exc}") from None
        if path.name != campaign_name(record["tag"], record.get("omp_tag")):
            raise ValueError(f"{path.name} does not hold the campaign its name identifies")
        refuse_alias(root, records, record["tag"], record.get("omp_tag"), campaign_tuple(record))
        records.append(record)
    return sorted(records, key=campaign_tuple)


def host_rows(root, tag, candidate_omp=None):
    """One pending row per lane, named from its newest qualified predecessor; `candidate_omp` moves every candidate
    to that stock OMP tag (each row still records its predecessor's own OMP pin)."""
    if candidate_omp is not None:
        version(candidate_omp)  # A stable release tag only; it becomes part of every candidate id.
    rows = []
    for families, host, kind in LANES:
        choices = []
        folder = "routes" if kind == "client-route" else "profiles"
        for rank, family in enumerate(families):
            for path in (root / folder).glob(family + "-strata*.json"):
                profile = read_json(path)
                identifier = profile["profile_id"]
                if not re.fullmatch(re.escape(family) + PROFILE_TUPLE_SUFFIX, identifier):
                    continue
                manifest_ref = f"releases/{identifier}/manifest.json"
                manifest = read_json(root / manifest_ref)
                if manifest.get("candidate_id") != identifier:
                    raise ValueError("predecessor manifest/profile identity mismatch")
                if manifest.get("status") != "qualified":
                    continue
                server = profile if kind == "server" else read_json(
                    root / "profiles" / (profile["members"][0]["server_profile"] + ".json"))
                strata_tag, omp_tag = server["strata"]["tag"], server["omp"]["tag"]
                choices.append(((version(strata_tag), version(omp_tag)), rank, identifier, manifest_ref, strata_tag,
                                omp_tag, family))
        if not choices:
            raise ValueError(f"no qualified predecessor for {families[0]}")
        _, _, identifier, manifest_ref, strata_tag, omp_tag, family = max(choices)
        if ((version(tag), version(candidate_omp or omp_tag)) <= (version(strata_tag), version(omp_tag))
                or candidate_omp is None and version(strata_tag) >= version(tag)):
            raise ValueError(f"{family}: campaign release tuple must be newer than qualified predecessor")
        candidate_id = (f"{family}-strata{tag.removeprefix('v')}"
                        f"-omp{(candidate_omp or omp_tag).removeprefix('v')}")
        notes = ["Prepared only; OP11 requires the host owner's window, a new reviewed profile and restoration evidence."]
        if family.endswith("262k") and host == "rtx5090-win-a":
            notes.append("Opt-in only; the 131K lane remains the default. Run sequentially on the same GPU.")
        if kind == "client-route":
            notes.append("Wait for the PRO server's qualification; independent G23, not requalify.py, consumes this route.")
        if host == "rtx3090-win-a":
            negative = ("releases/" + family + "-strata0.1.44.1-omp18.10.1/manifest.json")
            if (root / negative).is_file():
                notes.append("Negative evidence (draft, not a qualified predecessor): " + negative
                             + "; automatic split regression, Strata#2463. Preserve the 0.1.43.1 rollback.")
        rows.append({"profile_id": candidate_id, "host": host, "kind": kind,
                     "predecessor": {"profile_id": identifier, "strata_tag": strata_tag,
                                     "omp_tag": omp_tag, "manifest": manifest_ref},
                     "status": "pending", "result_refs": [], "restored_state_ref": None,
                     "disposition_notes": notes})
    return rows


def tuple_generation(record):
    """Tuple campaigns (schema 3) and historical single-tag campaigns are never compared with each other."""
    return record["schema_version"] == 3


def _supersede_pending(record, newest):
    successor = newest["tag"] + ("+omp" + newest["omp_tag"].removeprefix("v") if tuple_generation(newest) else "")
    changed = False
    for row in record["hosts"]:
        if row["status"] == "pending" and "superseded_by" not in row:
            row["superseded_by"] = successor
            row["disposition_notes"].append("Pending qualification coalesced into " + successor)
            changed = True
    if changed:
        record["status"] = state(record["hosts"])
    return changed


def _newest_stable(records, intake):
    return next((prior for prior in reversed(records) if not prior.get("prerelease", False)
                 and tuple_generation(prior) == tuple_generation(intake)), None)


def coalesce(root, records, intake=None, *, write=True):
    """Settle older pending rows within the intake record's generation (default: the newest stable record's).
    Writing needs the campaign lock and `records` read under it (the writer refuses without the lock); `write=False`
    settles them in memory only."""
    stable = [record for record in records if not record.get("prerelease", False)]
    if not stable:
        return
    newest = _newest_stable(stable, intake or stable[-1])
    if newest is None:
        return
    for record in stable:
        if (record is newest or tuple_generation(record) != tuple_generation(newest)
                or record["status"] in ("complete", "superseded")):
            continue
        if _supersede_pending(record, newest) and write:
            persist(campaign_path(root, record["tag"], record.get("omp_tag")), record)


def open_campaign(api, root, tag, *, allow_prerelease=False, check=False, omp_tag=None):
    snapshot = discover_release(api, REPOS["strata"], tag, allow_prerelease=allow_prerelease)
    if snapshot.get("state") == "skipped":
        return snapshot
    path = campaign_path(root, tag, omp_tag)

    def refuse_new_alias(records):
        if omp_tag is not None and all(campaign_path(root, prior["tag"], prior.get("omp_tag")) != path
                                       for prior in records):
            refuse_alias(root, records, tag, omp_tag, (version(tag), version(omp_tag)))
    omp_snapshot = None
    if omp_tag is not None:
        refuse_new_alias(campaigns(root))  # Refused by name before client discovery; repeated under the lock.
        omp_snapshot = discover_release(api, REPOS["omp"], omp_tag)
        if omp_snapshot.get("state") == "skipped":
            raise Incomplete("campaign requires a stable published OMP release")
    # Release metadata is fetched first; stored campaigns are read, compared and written under the lock.
    with contextlib.nullcontext() if check else campaign_lock(root):
        records = campaigns(root)
        refuse_new_alias(records)
        # The returned record is the object coalescing settles, so the caller sees its durable state.
        existing = next((prior for prior in records
                         if campaign_path(root, prior["tag"], prior.get("omp_tag")) == path), None)
        for prior in records:
            if version(prior["tag"]) == version(tag):
                assert_same_release(prior, snapshot)
            # Every tuple campaign naming this client froze one identity, whichever engine it pairs with.
            if omp_tag is not None and tuple_generation(prior) and version(prior["omp_tag"]) == version(omp_tag):
                assert_same_release(prior["omp_release"], omp_snapshot)
        if existing is not None:
            record = existing
        else:
            if any(prior["release_id"] == snapshot["release_id"] and version(prior["tag"]) != version(tag)
                   for prior in records):
                raise Incomplete("release id reused with another tag; frozen campaigns were not modified")
            record = {"schema_version": 2, **snapshot, "discovered_at": utc_now(), "status": "pending",
                      "hosts": host_rows(root, tag, omp_tag), "disposition_notes": [
                          "Discovery is not qualification, host admission, promotion or a default-runtime switch."]}
            if omp_snapshot is not None:
                record.update(schema_version=3, omp_tag=omp_tag, omp_release=omp_snapshot)
            else:
                refuse_alias(root, records, tag, None, campaign_tuple(record))
            if not snapshot["prerelease"]:
                newest = _newest_stable(records, record)
                if newest is not None and campaign_tuple(record) < campaign_tuple(newest):
                    _supersede_pending(record, newest)  # Its first durable state must already be non-admissible.
            validate(record)
            if not check:
                persist(path, record)
            records.append(record)
            records.sort(key=campaign_tuple)
        if not snapshot["prerelease"]:
            # Check mode settles the same records in memory, so it returns the state `open` would write.
            coalesce(root, records, record, write=not check)
    return record


def evidence_path(root, ref):
    path = Path(ref)
    if path.is_absolute() or ".." in path.parts or "\\" in ref or ":" in ref:
        raise ValueError("evidence references must be public repository-relative paths")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
        raise ValueError("evidence reference is unavailable or outside repository")
    return resolved


def lane_variant(row_id, candidate_id):
    """True when `candidate_id` names another stock variant of `row_id`'s lane at the same Strata and OMP release."""
    pattern = rf"(.+)({PROFILE_TUPLE_SUFFIX})"
    row, other = re.fullmatch(pattern, row_id), re.fullmatch(pattern, candidate_id or "")
    return bool(row and other and row[2] == other[2] and row[1] != other[1]
                and any(row[1] in families and other[1] in families for families, _, _ in LANES))


def candidate_clients(root, profile_path, kind):
    """The OMP pins a candidate runs: a server's own, or for a client route each member server profile's."""
    profile = read_json(profile_path)
    if kind != "client-route":
        return [profile["omp"]]
    return [read_json(root / "profiles" / (member["server_profile"] + ".json"))["omp"]
            for member in profile["members"]]


def _edit_record(root, records, tag, omp_tag):
    """Select from the checked records; report an alternate identity rather than redirecting the write."""
    name = campaign_name(tag, omp_tag)
    for prior in records:
        if campaign_name(prior["tag"], prior.get("omp_tag")) == name:
            return prior
    if omp_tag is not None:
        refuse_alias(root, records, tag, omp_tag, (version(tag), version(omp_tag)))
    raise ValueError(f"{name}: no such campaign")


def _qualified_predecessor(root, record, family):
    families = next((families for families, _, _ in LANES if family in families), (family,))
    for row in record["hosts"]:
        predecessor = row["predecessor"]
        if predecessor is not None and predecessor["profile_id"].rsplit("-strata", 1)[0] in families:
            return predecessor["profile_id"]
    # Also look outside LANES: a previously qualified but unregistered family is not a first qualification.
    for sibling in families:
        for path in (root / "releases").glob(f"{sibling}-strata*-omp*/manifest.json"):
            identifier = path.parent.name
            if not re.fullmatch(re.escape(sibling) + PROFILE_TUPLE_SUFFIX, identifier):
                continue
            manifest = read_json(path)
            if manifest["candidate_id"] != identifier:
                raise ValueError("predecessor manifest/profile identity mismatch")
            if manifest["status"] == "qualified":
                return identifier
    return None


def add_first(root, tag, profile_id, reason, *, omp_tag):
    """Lead-only admission of one exact draft without a qualified predecessor; never qualifies it. A client route is
    admitted only when every member's server profile is already a row of this campaign."""
    reason = reason.strip()
    if not reason:
        raise ValueError("first qualification requires a nonblank reason")
    if not PROFILE_ID.fullmatch(profile_id):
        raise ValueError("invalid profile id")
    with campaign_lock(root):
        records = campaigns(root)
        record = _edit_record(root, records, tag, omp_tag)
        if not tuple_generation(record) or record["prerelease"]:
            raise ValueError("first qualification requires a stable tuple campaign")
        if record["status"] in ("complete", "superseded"):
            raise ValueError("superseded/complete campaign evidence is immutable")
        if _newest_stable(records, record) is not record:
            raise ValueError("first qualification requires the newest stable tuple campaign")
        if any(row["profile_id"] == profile_id for row in record["hosts"]):
            raise ValueError(f"{profile_id} is already a row in this campaign")

        strata_tag, client_tag = (record[key].removeprefix("v") for key in ("tag", "omp_tag"))
        family = profile_id.removesuffix(f"-strata{strata_tag}-omp{client_tag}")
        if family == profile_id:
            raise ValueError("profile id does not name the campaign release tuple")
        route = profile_id.startswith("client-")
        if route:
            host, kind = next((host, kind) for _, host, kind in LANES if kind == "client-route")
            profile_path = root / "routes" / f"{profile_id}.json"
        else:
            # A deployment label is given by the public Windows profile prefix, not a particular GPU model.
            host = next((host for _, host, kind in LANES if kind == "server"
                         and family.startswith(f"win11-{host.removesuffix('-win-a')}-")), None)
            kind = "server"
            profile_path = root / "profiles" / f"{profile_id}.json"
        if host is None:
            raise ValueError("profile id does not name a campaign host")
        manifest_path = root / "releases" / profile_id / "manifest.json"
        if not profile_path.is_file():
            raise ValueError(f"{profile_id}: profile is missing")
        profile = read_json(profile_path)
        if profile["status"] != "draft":
            raise ValueError(f"{profile_id}: profile is not a draft")
        if route:
            rows = {row["profile_id"] for row in record["hosts"] if "superseded_by" not in row}
            if not profile.get("members") or any(member["server_profile"] not in rows for member in profile["members"]):
                raise ValueError("every route member's server profile must be a row of this campaign")
        else:
            client = profile["omp"]
            if profile["strata"]["tag"] not in (strata_tag, f"v{strata_tag}") or client["tag"] not in (
                    client_tag, f"v{client_tag}"):
                raise ValueError("profile pins do not match the campaign release tuple")
            if not client_matches(record["omp_release"], client.get("source_commit"), client.get("artifacts")):
                raise ValueError("draft's OMP client differs from the campaign's frozen client snapshot")
        if not manifest_path.is_file():
            raise ValueError(f"{profile_id}: release manifest is missing")
        manifest = read_json(manifest_path)
        if manifest["status"] != "draft":
            raise ValueError(f"{profile_id}: release manifest is not a draft")
        if (profile["profile_id"] != profile_id or manifest["candidate_id"] != profile_id
                or (manifest.get("kind") == "client-route") != route
                or (manifest_path.parent / manifest["profile"]["path"]).resolve() != profile_path.resolve()
                or manifest["profile"]["fingerprint"] != sha256_bytes(canonical_json(profile))):
            raise ValueError("draft manifest/profile identity mismatch")
        predecessor = _qualified_predecessor(root, record, family)
        if predecessor is not None:
            raise ValueError(f"{profile_id} has qualified predecessor {predecessor}; use the normal lane")
        record["hosts"].append({"profile_id": profile_id, "host": host, "kind": kind, "predecessor": None,
                                "first_qualification": {"reason": reason, "added_utc": utc_now()}, "status": "pending",
                                "result_refs": [], "restored_state_ref": None, "disposition_notes": []})
        persist(campaign_path(root, tag, omp_tag), record)
        return record


def set_host(root, tag, profile_id, status, *, result=None, restored_state=None, note=None, omp_tag=None):
    with campaign_lock(root):
        record = _edit_record(root, campaigns(root), tag, omp_tag)
        row = next((row for row in record["hosts"] if row["profile_id"] == profile_id), None)
        if row is None:
            raise ValueError("profile is not a member of this campaign")
        if "superseded_by" in row or record["status"] == "complete":
            raise ValueError("superseded/complete campaign evidence is immutable")
        if status != row["status"] and status not in TRANSITIONS[row["status"]]:
            raise ValueError(f"invalid host transition: {row['status']} -> {status}")
        if result:
            path = evidence_path(root, result)
        if restored_state:
            evidence_path(root, restored_state)
        selected = profile_id
        if status == "qualified":
            if not result or not (restored_state or row["restored_state_ref"]):
                raise ValueError("qualified requires a verified release manifest and restored-state reference")
            # The reference the qualified row will carry must name an existing public file now, stored or new.
            evidence_path(root, restored_state or row["restored_state_ref"])
            manifest = read_json(path)
            checked = verify(path, require_ready=True)
            selected = manifest.get("candidate_id")
            if ((selected != profile_id and (row["predecessor"] is None or not lane_variant(profile_id, selected)))
                    or checked["status"] != "qualified" or checked["errors"]):
                raise ValueError("result is not this profile's ready qualified release manifest")
            if (manifest.get("kind") == "client-route") != (row["kind"] == "client-route"):
                raise ValueError("result's kind differs from this host row's kind")
            if tuple_generation(record) and not all(
                    client.get("tag") is not None and version(client["tag"]) == version(record["omp_tag"])
                    and client_matches(record["omp_release"], client.get("source_commit"), client.get("artifacts"))
                    for client in candidate_clients(root, path.parent / manifest["profile"]["path"], row["kind"])):
                raise ValueError("result's OMP client differs from the campaign's frozen client snapshot")
        if status in ("failed", "blocked") and not (result or note):
            raise ValueError("failed/blocked requires a result or disposition note")
        row["status"] = status
        if result and result not in row["result_refs"]:
            row["result_refs"].append(result)
        if restored_state:
            row["restored_state_ref"] = restored_state
        if selected != profile_id:  # the owner qualified another stock variant of this lane: the row now names it
            row["profile_id"] = selected
            note = ((note + " " if note else "")
                    + f"Qualified stock variant {selected} in place of the prepared {profile_id}.")
        if note and note not in row["disposition_notes"]:
            row["disposition_notes"].append(note)
        record["status"] = state(record["hosts"])
        persist(campaign_path(root, tag, omp_tag), record)
        return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    opening = commands.add_parser("open")
    opening.add_argument("--release", required=True)
    opening.add_argument("--allow-prerelease", action="store_true", help="explicit owner-selected beta metadata intake")
    opening.add_argument("--check", action="store_true", help="print inventory without writing or coalescing campaigns")
    opening.add_argument("--omp-tag", help="stock OMP tag for every candidate (default: each predecessor's own)")
    status = commands.add_parser("status")
    status.add_argument("--release")
    status.add_argument("--omp-tag")
    first = commands.add_parser("add-first", help="lead only: add one draft with no qualified predecessor")
    first.add_argument("--release", required=True)
    first.add_argument("--omp-tag", required=True)
    first.add_argument("--profile", required=True)
    first.add_argument("--reason", required=True)
    update = commands.add_parser("set-host")
    update.add_argument("--release", required=True)
    update.add_argument("--profile", required=True)
    update.add_argument("--status", required=True, choices=tuple(TRANSITIONS))
    update.add_argument("--result")
    update.add_argument("--restored-state")
    update.add_argument("--note")
    update.add_argument("--omp-tag")
    args = parser.parse_args(argv)
    try:
        if args.command == "open":
            result = open_campaign(API(token=auth_token()), ROOT, args.release, allow_prerelease=args.allow_prerelease,
                                   check=args.check, omp_tag=args.omp_tag)
            if prerelease_tag(args.release):
                note = ("Beta metadata only; runnable component-profile drafts are not supported; "
                        "see docs/UPSTREAM-BETA.md.")
                if result.get("state") == "skipped":
                    print(json.dumps({"state": "refused", "reason": "--allow-prerelease is required. " + note}))
                    return 2
                if not args.check:
                    print(json.dumps({"state": "blocked", "reason": note, "campaign": result}, indent=2))
                    return 2
                result = {**result, "check": True, "install_supported": False, "install_note": note}
        elif args.command == "status":
            if args.omp_tag and not args.release:
                raise ValueError("--omp-tag requires --release")
            result = read_campaign(campaign_path(ROOT, args.release, args.omp_tag)) if args.release else campaigns(ROOT)
        elif args.command == "add-first":
            result = add_first(ROOT, args.release, args.profile, args.reason, omp_tag=args.omp_tag)
        else:
            result = set_host(ROOT, args.release, args.profile, args.status, result=args.result,
                              restored_state=args.restored_state, note=args.note, omp_tag=args.omp_tag)
    except Incomplete as exc:
        print(json.dumps({"state": "unavailable", "reason": str(exc)}))
        return 4
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"state": "refused", "reason": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
