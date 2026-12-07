"""The candidate profile the suite exercises: `OMP_STRATA_PROFILE` (exported by `dev-env`), else the current one,
and which upstream fixes its pinned components carry."""

from __future__ import annotations

import json
import os
import unittest
from pathlib import Path

from omp_strata import qwen4
from omp_strata.profile import gpu_requirements

REPO = Path(__file__).resolve().parents[1]
CURRENT = "win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5"
# The PRO's qualified Qwen3.8 alternate: the Flash-Next base for subjects a Qwen4 candidate cannot construct.
QWEN38_CURRENT = "win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4"
PROFILE = Path(os.environ.get("OMP_STRATA_PROFILE") or REPO / "profiles" / f"{CURRENT}.json").resolve()
CANDIDATE = PROFILE.stem


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


_PINS = json.loads(PROFILE.read_text(encoding="utf-8"))
# A subject that constructs a Flash-Next split, calibration, DFlash or GGUF option needs a Flash-Next model.
# Client, lifecycle, receipt and rendering subjects still exercise PROFILE.
QWEN38_BASE = REPO / "profiles" / f"{QWEN38_CURRENT}.json" if qwen4.is_pinned(_PINS) else PROFILE
# The G25 comparison fixtures build synthetic installations by replacing the model's files; a publisher-GGUF candidate
# admits exactly its pinned files, so those subjects use the PRO's native Qwen4 profile instead.
NATIVE_BASE = REPO / "profiles" / f"{CURRENT}.json" if qwen4.is_gguf(_PINS) else PROFILE


def protocol_engine(data):
    """The engine's INFO word: the standalone q4_lite program does not advertise its package version; the component's
    `strata` program that serves the publisher-GGUF lane does (`Strata 0.1.75.1`, qwen4_gguf.BUILD_LABELS)."""
    native_q4 = qwen4.is_pinned(data) and not qwen4.is_gguf(data)
    return "strata-q4-lite-serve-0" if native_q4 else data["strata"]["engine_version"]


MULTI_GPU = len(gpu_requirements(_PINS["host"])) > 1
single_gpu_lane = unittest.skipIf(MULTI_GPU, "G25 compares single-GPU profiles only; single-GPU lanes cover it")

# Strata#211/#231 (v0.1.31): an announced tool call the output ends inside stays unfinished - its JSON is not closed
# and the answer does not end in "tool_calls". Earlier releases closed the JSON and reported a complete call.
STRATA_REPORTS_UNFINISHED_CALLS = _version(_PINS["strata"]["engine_version"]) >= (0, 1, 31)
# can1357/oh-my-pi#13868 (18.4.10): a tool call whose argument JSON is cut off gets the parse error instead of running.
OMP_REFUSES_UNFINISHED_CALLS = _version(_PINS["omp"]["version"]) >= (18, 4, 10)
# Strata#4622 (v0.2.12): the config's "undeclared_tool_calls" decides what a well-formed call of a tool the request
# did not declare becomes: the answer's text (the default, as since v0.2.2) or, with "call", a tool call.
STRATA_UNDECLARED_CALL_POLICY = _version(_PINS["strata"]["tag"].removeprefix("v")) >= (0, 2, 12)


def expected_failure_unless(fixed: bool):
    """A test of a known upstream defect fails as expected until the pinned components carry the fix."""
    return (lambda test: test) if fixed else unittest.expectedFailure
