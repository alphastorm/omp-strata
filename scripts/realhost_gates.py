#!/usr/bin/env python3
"""Real-host acceptance probes for the local route (run ON the GPU host, against the running integration).

Each subcommand writes <root>/evidence/<run_id>/result.json and prints it: derived facts only (counts, statuses,
timings, token counts, booleans). Raw material (event streams, sessions, ETW traces) stays in the evidence
directory and never enters the repository. A result is an observation for a receipt; `pass_observed` is the
probe's own reading of the gate condition, never a substitute for review.

  g10  host preflight, pinned identity, loopback listener, exclusive GPU ownership, measured headroom
  g12  engine-reported prefix reuse on same-session continuations (tracer run ids as input)
  g13  auth matrix, launcher key refusal, wrong key, dead endpoint, ETW egress observation, route census
  g14  cancellation while generating and while queued, client loss, no duplicate side effect, failed tool
  g14q minimal reproduction of the stale-cancel engine exit after a queued client disconnects
  g15  engine killed idle and mid-generation under one surviving RPC-mode OMP client
  g16  client restart, then client plus full server restart, on one persisted session
  g17  tokenizer-measured context boundary, near-limit tool follow-up, explicit overflow
  g18  real OMP compaction at a reduced threshold, then a typed tool turn that needs a pre-compaction fact
  g18l long-session compaction at the production threshold, then the same typed tool turn
  g19  A-B-A interleaving, resume by session file, and an RPC branch canary
  g20  lifecycle stop/start/restart, orphans, preservation of unrelated host state
  g21  resource and stability record (disk, peak memory, startup, engine failures)
"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
import random
import re
import secrets
import socket
import struct
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from omp_strata import dsv41, hostrun, lifecycle, ompcfg, procs, qwen4, transcript  # noqa: E402
from omp_strata.common import release_version  # noqa: E402
from omp_strata.layout import Layout, default_root  # noqa: E402
from omp_strata.profile import load  # noqa: E402

WINDOWS = sys.platform == "win32"
DEVNULL = subprocess.DEVNULL
CTX_SLACK = 8  # stock serve/server.py: prompt + max_tokens + 8 must fit the engine context (verified by g17)
# Stock arithmetic and provenance cases live in tests/fixtures/omp-compaction-thresholds.json.
OMP_DEFAULT_RESERVE_TOKENS = 16_384
# Stock OMP 19.3.0+ stops the bare default trigger here (`DEFAULT_THRESHOLD_CEILING_TOKENS`,
# packages/agent/src/compaction/compaction.ts): 1M-class windows compact at 690,000, not at 85% of the window.
OMP_DEFAULT_THRESHOLD_CEILING_TOKENS = 690_000
G18L_DOC_TOKENS = 6_400  # lower bound of one g18l read turn's growth (280 filler lines; ~7.8K observed)
G17_BOUNDARY_TOKENS = 100_000
G17_HTTP_TIMEOUT_S = 3600
UNSCALED_PREFILL_LIMIT = 512 * 1024
COLD_PREFILL_FLOOR_TOKENS_S = 400


def cold_prefill_budget(size: int, tokens: int) -> int:
    """Extra seconds for one cold read at 400 tok/s; leave tested <=512K budgets alone.

    This is a planning floor, not a throughput claim. Qwen4 measured ~1,170 tok/s at
    100K on an RTX 3090; we have no deeper measurement to extrapolate from.
    """
    return math.ceil(tokens / COLD_PREFILL_FLOOR_TOKENS_S) if size > UNSCALED_PREFILL_LIMIT else 0


def omp_window(profile: dict) -> int:
    return profile["omp"]["context_window"] - ompcfg.CONTEXT_SAFETY_TOKENS


def omp_compaction_threshold(window: int, *, omp_version: str, model_entry: int | str | None = None,
                             threshold_tokens: int = -1, threshold_percent: float = -1,
                             reserve_tokens: int | None = None) -> int:
    """Stock trigger; model token entries become a policy base in OMP 18.8.8+, not an exact trigger.

    The production lane supplies no overrides. Optional settings reproduce source-backed reserve, percentage,
    and f<tokens> cases without mistaking floor(85% * window) for window - floor(15% * window).
    """
    version = release_version(omp_version)
    if version is None:
        raise ValueError("a pinned OMP release version is required")
    modern = version >= (18, 8, 8)
    base_window = window
    scaled = False
    if model_entry is not None:
        if type(model_entry) is int and model_entry > 0:
            if modern:
                base_window, threshold_tokens, scaled = min(window, model_entry), -1, True
            else:
                threshold_tokens = model_entry
        elif isinstance(model_entry, str) and re.fullmatch(r"[fF][1-9][0-9]*", model_entry) and modern:
            threshold_tokens, threshold_percent = int(model_entry[1:]), -1
        elif isinstance(model_entry, str) and re.fullmatch(r"\d+(?:\.\d+)?%", model_entry):
            threshold_percent, threshold_tokens = float(model_entry[:-1]), -1
            if not 0 < threshold_percent <= 100:
                raise ValueError("invalid model compaction percentage")
        else:
            raise ValueError("invalid model compaction entry for pinned OMP")

    def budget(context: int) -> int:
        reserve = max(math.floor(context * 0.15),
                      OMP_DEFAULT_RESERVE_TOKENS if reserve_tokens is None else reserve_tokens)
        if not modern:
            return context - reserve  # preserve existing single-card lane fixture arithmetic
        proportional = max(1, math.floor(context * 0.15))
        if (reserve_tokens is None and reserve >= context - proportional) or reserve >= context:
            reserve = proportional
        return max(0, min(context - 1, context - reserve))

    if threshold_tokens > 0:
        if modern and threshold_tokens >= window:
            return budget(window)
        return min(window - 1, max(1, threshold_tokens))
    if math.isfinite(threshold_percent) and threshold_percent > 0:
        return math.floor(base_window * (min(99, max(1, threshold_percent)) / 100))
    threshold = budget(base_window)
    if not scaled and version >= (19, 3, 0):  # a model entry's base window is never capped
        threshold = min(threshold, OMP_DEFAULT_THRESHOLD_CEILING_TOKENS)
    return threshold


def g17_near_limit_tokens(window: int, *, omp_version: str) -> int:
    """g17's near-limit OMP prompt: 5% under the compaction threshold (105,013 tokens in a 130,048 window)."""
    return int(0.95 * omp_compaction_threshold(window, omp_version=omp_version))


# Stock v0.2.0-beta (engine 0.1.45.3) answers a request whose prompt fits but whose prompt + max_tokens does not with
# max_tokens cut to the room left (serve/server.py fit_max_tokens, now the default); earlier servers refuse it with 400.
# A prompt that alone leaves no room is refused by both.
G17_SHORTENS_OVER_CAP_SINCE = (0, 1, 45, 3)


def g17_shortens_over_cap(engine_version: str) -> bool:
    return tuple(int(part) for part in engine_version.split(".")) >= G17_SHORTENS_OVER_CAP_SINCE


def g18l_doc_size(threshold: int) -> tuple[int, int]:
    """Document lines and the lower token bound per read, doubled when 280 lines would take >40 turns."""
    return (560, 2 * G18L_DOC_TOKENS) if 1.15 * threshold > 40 * G18L_DOC_TOKENS else (280, G18L_DOC_TOKENS)


def g18l_doc_count(window: int, *, omp_version: str) -> int:
    """g18l's read turns: enough to pass the compaction threshold with 15% to spare (20 at 130,048, 40 at 261,120)."""
    threshold = omp_compaction_threshold(window, omp_version=omp_version)
    _, doc_tokens = g18l_doc_size(threshold)
    return max(20, math.ceil(1.15 * threshold / doc_tokens))


def g17_timeouts(context: int, near_tokens: int) -> tuple[int, int, int]:
    """Near-limit OMP, boundary HTTP, and whole-step deadlines in seconds."""
    near = cold_prefill_budget(context, near_tokens)
    raw = cold_prefill_budget(context, G17_BOUNDARY_TOKENS)
    # The outer cap adds the near-limit read and all three boundary requests to the existing allowance.
    return 1800 + near, G17_HTTP_TIMEOUT_S + raw, 3600 + near + 3 * raw


def g18l_timeouts(context: int, threshold: int, docs: int) -> tuple[int, int, int]:
    """Ordinary/compacting turn, final turn, and whole-step deadlines in seconds."""
    # OMP's summary can reread almost the entire pre-compaction history as a new prompt.
    cold = cold_prefill_budget(context, threshold)
    # At >512K also budget two minutes per doc for client startup, live reads and replies,
    # and allow a second cold read around the transition to the post-compaction turn.
    return 600 + cold, 900 + cold, 3600 + (120 * docs + 2 * cold if cold else 0)


# ------------------------------------------------------------------------------------------------ helpers
def http(method: str, url: str, *, key: str | None = None, body: dict | None = None, x_api_key: bool = False,
         timeout: float = 30) -> tuple[int, object]:
    import urllib.error
    import urllib.request

    headers = {"User-Agent": "omp-strata-gates"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if key is not None:
        if x_api_key:
            headers["x-api-key"] = key
        else:
            headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, st = r.read(), r.status
    except urllib.error.HTTPError as e:
        raw, st = e.read(), e.code
    except (OSError, TimeoutError) as e:
        return 0, str(e)
    try:
        return st, json.loads(raw)
    except ValueError:
        return st, raw[:200].decode("utf-8", "replace")


def base(layout: Layout) -> str:
    return lifecycle.base_url(layout)


def status_json(layout: Layout) -> dict:
    """What the server is doing now: `busy`, tokens `generated`, requests `decoding` and `queued`.

    One request at a time, stock `/status` says it (authenticated since v0.1.28, Strata#212: it carries a tail of the
    generated text; the key never leaves the process). With batch slots (the config's "parallel") stock updates
    `/status` only when a request starts or ends, so the view comes from `/metrics` live instead: the decoding slots'
    tokens (or the lone request's on the solo path), and as queued every running request beyond the slots."""
    key = lifecycle.read_key(layout)
    slots = ompcfg.inflight_limit(layout.profile)
    if slots == 1:
        _, body = http("GET", base(layout) + "/status", key=key, timeout=5)
        s = body if isinstance(body, dict) else {}
        return {**s, "decoding": int(bool(s.get("busy")) and (s.get("generated") or 0) > 0)}
    _, body = http("GET", base(layout) + "/metrics", key=key, timeout=10)
    live = body.get("live") if isinstance(body, dict) else None
    if not isinstance(live, dict):
        return {}
    running = live.get("running") or 0
    busy = running > 0 or live.get("state") in ("reading", "generating")
    in_slots = [x for x in live.get("slots") or [] if x.get("state") != "idle"]
    generated = sum(x.get("generated") or 0 for x in in_slots) if in_slots else live.get("generated")
    decoding = (sum(1 for x in in_slots if x.get("state") == "decoding")
                or int(busy and (live.get("generated") or 0) > 0))
    return {"busy": busy, "generated": generated, "decoding": decoding, "running": running,
            "queued": (live.get("queued") or 0) + max(0, running - slots),
            "prompt_tokens": live.get("prompt_tokens"), "max_tokens": live.get("max_tokens")}


def wait_status(layout: Layout, predicate, timeout: float) -> tuple[dict, bool]:
    deadline = time.monotonic() + timeout
    s: dict = {}
    while time.monotonic() < deadline:
        s = status_json(layout)
        if predicate(s):
            return s, True
        time.sleep(0.25)
    return s, False


def engine_requests(layout: Layout, key: str, since: float) -> list[dict]:
    """Stock Strata's per-request records (engine-side truth) that started at or after `since` (host clock)."""
    st, body = http("GET", base(layout) + "/metrics?requests=all", key=key, timeout=10)
    rows = body.get("requests", []) if st == 200 and isinstance(body, dict) else []
    keep = ("finish", "prompt_tokens", "reused", "output_tokens", "prompt_ms", "decode_ms", "decode_tok_s",
            "duration_s")
    return [{k: r.get(k) for k in keep} for r in sorted(rows, key=lambda r: r.get("time") or 0)
            if (r.get("time") or 0) >= since]


def server_tree(layout: Layout) -> list[procs.ProcInfo]:
    run = json.loads(layout.run_record.read_text()) if layout.run_record.exists() else {}
    server = procs.matches(run.get("server"))
    return ([server] + procs.descendants(server.pid)) if server else []


def engine_proc(layout: Layout) -> procs.ProcInfo | None:
    return next((p for p in server_tree(layout) if Path(p.exe).name.lower().startswith("strata")), None)


def tree_memory(layout: Layout) -> list[dict]:
    return [{"process": Path(p.exe).name, **procs.process_memory(p.pid)} for p in server_tree(layout)]


def session_for(layout: Layout, workspace: Path) -> Path | None:
    return transcript.session_for(layout.omp_home, workspace)


def assistant_usages(session: Path | None) -> list[dict]:
    rows = []
    for e in (transcript.load(session) if session else []):
        m = e.get("message") or {}
        if e.get("type") == "message" and m.get("role") == "assistant":
            u = m.get("usage") or {}
            rows.append({"stop": m.get("stopReason"), "input": u.get("input"), "cacheRead": u.get("cacheRead"),
                         "output": u.get("output"), "provider": m.get("provider")})
    return rows


def count_runs(session: Path | None, script: str) -> int:
    """Tool calls in the session that run `script` with Python. Reading, listing or printing the file is not
    running it, so a model that inspects append.py before running it once still has exactly one run. Stock OMP 19.4's
    eval tool can run the same shell command from a cell (Qwen4 on the RTX PRO 6000, 2026-12-05:
    `await sh("python append.py", timeout=120)`), so eval code counts like a bash command."""
    run = re.compile(r"(?:^|[\s;&|(\"'`\\/])(?:python(?:3(?:\.\d+)?)?|py)(?:\.exe)?\s+(?:-\S+\s+)*[\"']?"
                     r"(?:[^\s\"']*[\\/])?" + re.escape(script) + r"\b")
    fields = {"bash": "command", "eval": "code"}
    cycles = transcript.tool_cycles(transcript.load(session)) if session else []
    return sum(1 for c in cycles if c.get("name") in fields
               and run.search(str((c.get("arguments") or {}).get(fields[c["name"]], ""))))


def kill_tree(pid: int) -> None:
    for p in procs.descendants(pid):
        try:
            procs.terminate(p, 10)
        except PermissionError:
            pass
    root = procs.info(pid)
    if root is not None:
        procs.terminate(root, 10)


def kill_gate_client(proc, watch):
    kill_tree(proc.pid)
    proc.wait(timeout=60)
    if WINDOWS and watch is not None:
        if Path(proc.args[0]).resolve() != watch.binary:
            raise RuntimeError("killed client did not use the gate executable")
        watch.killed_clients.append((proc.pid, *procs.windows_exited_lifetime(proc)))


def is_loopback(addr: str) -> bool:
    a = addr.strip().strip("[]").lower()
    return a.startswith("127.") or a in ("::1", "0:0:0:0:0:0:0:1") or a.startswith("::ffff:127.")


class Sampler:
    """GPU memory and available system RAM every `period` seconds while a gate runs."""

    def __init__(self, profile, period: float = 2.0):
        self.profile = profile
        self.cards = profile.gpu_requirements
        self.period = period
        self._peak = {"gpu_used_mib": 0, "min_available_ram_bytes": None}
        self._gpus = [{"gpu_index": card["gpu_index"], "pci_bus_id": card["pci_bus_id"],
                       "peak_gpu_used_mib": None, "samples": 0, "unavailable_samples": 0} for card in self.cards]
        self._sum_peak = None
        self._samples = 0
        self._ram_unavailable = 0
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _sample_once(self) -> None:
        values = {}
        try:
            run = subprocess.run(["nvidia-smi", "--query-gpu=index,pci.bus_id,memory.used",
                                  "--format=csv,noheader,nounits"], capture_output=True, text=True,
                                 stdin=DEVNULL, timeout=20)
            if run.returncode == 0:
                for line in run.stdout.splitlines():
                    try:
                        index, bus, used = (part.strip() for part in line.split(","))
                        index, used = int(index), int(used)
                        bus = lifecycle.canonical_pci_bus_id(bus)
                        if used < 0:
                            continue
                        # Ambiguous duplicate indices are unavailable rather than last-row-wins.
                        values[index] = None if index in values else (bus, used)
                    except ValueError:
                        continue
        except Exception:  # noqa: BLE001 - sampling must never break a gate run
            pass
        avail = None
        try:
            measured = procs.memory()["available"]
            if type(measured) is int and measured >= 0:
                avail = measured
        except Exception:  # noqa: BLE001
            pass
        with self._lock:
            self._samples += 1
            tick = []
            for required, card in zip(self.cards, self._gpus):
                row = values.get(required["gpu_index"])
                if row is None or (required["pci_bus_id"] is not None and row[0] != required["pci_bus_id"]):
                    card["unavailable_samples"] += 1
                    continue
                used = row[1]
                card["samples"] += 1
                peak = card["peak_gpu_used_mib"]
                card["peak_gpu_used_mib"] = used if peak is None else max(peak, used)
                tick.append(used)
            if len(tick) == len(self.cards):
                total = sum(tick)
                self._sum_peak = total if self._sum_peak is None else max(total, self._sum_peak)
            if not self.profile.multi_gpu and tick:
                self._peak["gpu_used_mib"] = max(self._peak["gpu_used_mib"], tick[0])
            if avail is not None:
                cur = self._peak["min_available_ram_bytes"]
                self._peak["min_available_ram_bytes"] = avail if cur is None else min(cur, avail)
            else:
                self._ram_unavailable += 1

    def snapshot(self) -> tuple[dict, int]:
        """Return independent state under one lock; unfinished shutdown cannot yield complete evidence."""
        with self._lock:
            if not self.profile.multi_gpu:
                return dict(self._peak), self._samples
            cards = [dict(card) for card in self._gpus]
            missing = [f"gpu.{card['gpu_index']}.samples" for card in cards
                       if not card["samples"] or card["unavailable_samples"]]
            if self._stop.is_set() and self._t.is_alive():
                missing.append("sampler_shutdown")
            if self._peak["min_available_ram_bytes"] is None or self._ram_unavailable:
                missing.append("available_ram")
            return {"gpus": cards, "gpu_used_mib_sum_peak": self._sum_peak,
                    "min_available_ram_bytes": self._peak["min_available_ram_bytes"],
                    "complete": not missing, "missing": missing}, self._samples

    @property
    def peak(self) -> dict:
        return self.snapshot()[0]

    @property
    def samples(self) -> int:
        return self.snapshot()[1]

    def _run(self) -> None:
        while not self._stop.is_set():
            self._sample_once()
            self._stop.wait(self.period)

    def __enter__(self) -> "Sampler":
        self._t.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._stop.set()
        self._t.join(timeout=30)


class NetTrace:
    """Test-scoped observation of every TCP/UDP event the kernel attributes to chosen processes (ETW provider
    Microsoft-Windows-Kernel-Network, via logman/tracerpt). Observation only: no firewall rule or global network
    policy is created or changed. Requires an elevated session; otherwise `started` is False and says why."""

    def __init__(self, ev: Path, name: str):
        self.etl = ev / f"{name}.etl"
        self.session = f"omp-strata-net-{secrets.token_hex(4)}"
        self.started = False
        self.error: str | None = None

    def __enter__(self) -> "NetTrace":
        r = subprocess.run(["logman", "start", self.session, "-p", "Microsoft-Windows-Kernel-Network",
                            "0xffffffffffffffff", "0xff", "-o", str(self.etl), "-ets"],
                           capture_output=True, text=True, stdin=DEVNULL, timeout=60)
        self.started = r.returncode == 0
        if not self.started:
            self.error = (r.stdout + r.stderr).strip()[-300:]
        return self

    def __exit__(self, *exc: object) -> None:
        if self.started:
            subprocess.run(["logman", "stop", self.session, "-ets"], capture_output=True, stdin=DEVNULL, timeout=60)

    def attribute(self, pids: set[int], raw_out: Path, *, worker_pids: set[int] | None = None) -> dict:
        if not self.started:
            return {"method": "etw-kernel-network", "started": False, "error": self.error}
        import xml.etree.ElementTree as ET

        xml = self.etl.with_suffix(".xml")
        subprocess.run(["tracerpt", str(self.etl), "-o", str(xml), "-of", "XML", "-y"], capture_output=True,
                       stdin=DEVNULL, timeout=900)
        total = attributed = worker_network_events = 0
        remote: dict[str, int] = {}
        loopback_ports: dict[str, int] = {}
        for _, el in ET.iterparse(xml, events=("end",)):
            if not el.tag.endswith("}Event"):
                continue
            total += 1
            # tracerpt pads numeric fields with spaces ("PID=   29652"); strip every value before use
            data = {d.get("Name"): (d.text or "").strip() for d in el.iter() if d.tag.endswith("}Data")}
            pid = data.get("PID", "")
            if pid.isdigit() and int(pid) in pids:
                attributed += 1
                if worker_pids and int(pid) in worker_pids:
                    worker_network_events += 1
                for k in ("daddr", "saddr"):
                    a = data.get(k)
                    if a and not is_loopback(a):
                        remote[a] = remote.get(a, 0) + 1
                if is_loopback(data.get("daddr", "")) and data.get("dport"):
                    loopback_ports[data["dport"]] = loopback_ports.get(data["dport"], 0) + 1
            el.clear()
        xml.unlink(missing_ok=True)
        hostrun.write_raw(raw_out.parent, raw_out.name, {"non_loopback": remote, "pids": sorted(pids)})
        return {"method": "etw-kernel-network", "started": True, "events_total": total,
                "events_attributed": attributed, "non_loopback_endpoints": len(remote),
                "non_loopback_events": sum(remote.values()), "loopback_dport_events": loopback_ports,
                "conclusive": attributed > 0,
                **({"provider_slot_network_events": worker_network_events} if worker_pids is not None else {})}


def watch_tree(proc: subprocess.Popen, pids: set[int]) -> None:
    while proc.poll() is None:
        pids.update(p.pid for p in procs.descendants(proc.pid))
        time.sleep(0.2)


@contextmanager
def omp_popen(layout: Layout, key: str, cwd: Path, out: Path, args: list[str], overrides: dict | None = None):
    ompcfg.install_profile_config(layout, overrides=overrides)
    env = ompcfg.isolated_env(layout, api_key=key)
    argv = ompcfg.omp_argv(layout, extra=args, supervise_print=False)
    with out.open("wb") as f, hostrun.watched_print(argv, ompcfg.omp_version(layout.profile), cwd=cwd, env=env,
                                                   stdin=DEVNULL, stdout=f, stderr=subprocess.STDOUT) as proc:
        yield proc


def filler(n_lines: int, facts: dict[int, str], seed: int, *, compact: bool = False) -> str:
    rng = random.Random(seed)
    vocab = ["river", "stone", "lantern", "harbor", "meadow", "copper", "signal", "orchard", "glacier", "cinder",
             "violet", "anchor", "saddle", "thistle", "compass", "ember", "quarry", "falcon", "ledger", "prism"]
    if compact:
        # At most 80 ASCII bytes per line (before CRLF conversion). The letter/digit boundary
        # keeps at least two Qwen tokens per item (stock tools/strata_tokenizer.py's QWEN35_PATTERN),
        # even without the read tool's own line prefixes.
        vocab = [f"{word[:4]}{i % 10}" for i, word in enumerate(vocab)]
    lines = []
    for i in range(1, n_lines + 1):
        lines.append(facts[i] if i in facts else f"{i:06d} " + " ".join(rng.choice(vocab) for _ in range(12)) + ".")
    return "\n".join(lines) + "\n"


def nonce_fixture(layout: Layout, tag: str) -> tuple[Path, str]:
    nonce = f"{tag.upper()}-" + secrets.token_hex(5).upper()
    ws = hostrun.git_fixture(layout.work / f"{tag}-{secrets.token_hex(3)}", {"NONCE.txt": nonce + "\n"})
    return ws, nonce


SEED = "Read NONCE.txt with your read tool and reply with exactly `NONCE: <contents>`."
RECALL = ("Do not call any tools. From this conversation only: what exact string did NONCE.txt contain when you "
          "read it earlier? Reply with exactly `NONCE: <value>`.")
# After G15 interrupts an essay turn the transcript holds an essay request with no answer, and the model may deliver it
# before answering anything else (seen on the fourth tuple: the first recall after the kill wrote the whole essay, the
# next one recalled the nonce). Withdrawing the essay keeps the recall a test of what the transcript retained.
RECALL_AFTER_INTERRUPT = "Do not write the essay. " + RECALL
APPEND_PY = ("import pathlib\np = pathlib.Path('log.txt')\n"
             "p.write_text((p.read_text() if p.exists() else '') + 'ran\\n')\nprint('appended')\n")


# ------------------------------------------------------------------------------------------------ gates
def _count(value) -> bool:
    return type(value) is int and value >= 0


def _stage_order(layout: Layout) -> dict:
    # status binds the recorded startup observation to the currently owned engine generation.
    observation = lifecycle.status(layout).get("gpu_stage_order") or {}
    configured = list(layout.profile.gpu_indices)
    staged = observation.get("staged")
    event = observation.get("event", "unavailable")
    complete = (observation.get("complete") is True and observation.get("configured") == configured
                and isinstance(staged, list) and len(staged) == len(configured)
                and all(type(index) is int for index in staged) and sorted(staged) == sorted(configured)
                and event in ("reordered", "kept_1576", "kept_configured"))
    return {"configured": configured, "staged": staged if complete else None,
            "event": event if complete else "unavailable", "complete": complete}


def _card_identity(required: dict, observed: dict, missing: list[str], *, stopped: bool = False) -> dict:
    prefix = f"gpu.{required['gpu_index']}"
    # Identity labels select the profile's cards; missing observations never replace these labels with another GPU.
    card = {key: required[key] for key in ("gpu_index", "gpu_model", "arch", "pci_bus_id")}
    card["display_attached"] = required["display_attached"]
    if any(observed.get(key) != required[key] for key in ("gpu_index", "gpu_model", "arch", "pci_bus_id")):
        missing.append(prefix + ".identity")
    problems = observed.get("problems", ["unavailable"])
    if stopped:
        problems = [problem for problem in problems if problem != "owned engine not observed on card"]
    if problems:
        missing.append(prefix + ".observation")
    return card


def _exclusive(observed: dict, required: dict) -> bool:
    return (observed.get("foreign_compute_count") == 0 and _count(observed.get("graphics_client_count"))
            and (required["display_attached"] or observed["graphics_client_count"] == 0))


def _gpu_record(layout: Layout, gate: str, cards: list[dict], missing: list[str], *, stage_order=None,
                **summary) -> dict:
    if gate != "G21" and not (stage_order or {}).get("complete"):
        missing.append("stage_order")
    return {"schema_version": 1, "record_type": "gpu_qualification", "gate": gate,
            "profile_id": layout.profile.id, "profile_fingerprint": layout.profile.fingerprint,
            "runtime_identity_sha256": json.loads(layout.install_record.read_text())["runtime_identity_sha256"],
            "cards": cards, "stage_order": stage_order, "complete": not missing,
            "missing": sorted(set(missing)), **summary}


def g10_gpu_record(layout: Layout, owned_pids: set[int]) -> dict:
    observations = {row["gpu_index"]: row for row in lifecycle.card_observations(layout.profile, owned_pids=owned_pids)}
    cards, missing = [], []
    for required in layout.profile.gpu_requirements:
        row = observations.get(required["gpu_index"], {})
        card = _card_identity(required, row, missing)
        for key in ("memory_total_mib", "driver_version", "memory_used_mib", "owned_count",
                    "foreign_compute_count", "graphics_client_count"):
            card[key] = row.get(key)
        card["exclusive"] = _exclusive(row, required)
        valid = (all(_count(card[key]) for key in ("memory_total_mib", "memory_used_mib", "owned_count",
                                                 "foreign_compute_count", "graphics_client_count"))
                 and card["memory_total_mib"] >= required["min_gpu_vram_mib"] and card["owned_count"] > 0
                 and bool(card["driver_version"]) and card["exclusive"])
        if not valid:
            missing.append(f"gpu.{required['gpu_index']}.serving")
        cards.append(card)
    return _gpu_record(layout, "G10", cards, missing, stage_order=_stage_order(layout))


def g20_gpu_record(layout: Layout, before: list[dict], stopped: list[dict], restarted: list[dict]) -> dict:
    phases = [{row["gpu_index"]: row for row in rows} for rows in (before, stopped, restarted)]
    cards, missing = [], []
    for required in layout.profile.gpu_requirements:
        index = required["gpu_index"]
        rows = [phase.get(index, {}) for phase in phases]
        card = _card_identity(required, rows[0], missing)
        for name, row in zip(("before_stop", "after_stop", "after_restart"), rows):
            _card_identity(required, row, missing, stopped=name == "after_stop")
            card[name] = {key: row.get(key) for key in ("memory_used_mib", "owned_count", "foreign_compute_count")}
            if not all(_count(value) for value in card[name].values()) or not _exclusive(row, required):
                missing.append(f"gpu.{index}.{name}")
        before_ok = _count(rows[0].get("owned_count")) and rows[0]["owned_count"] > 0
        stop = card["after_stop"]
        card["released"] = (stop["owned_count"] == 0 and stop["foreign_compute_count"] == 0
                            and _count(stop["memory_used_mib"])
                            and stop["memory_used_mib"] < lifecycle.gpu_idle_mib(required["display_attached"])
                            and _exclusive(rows[1], required))
        card["restarted_owned"] = (_count(rows[2].get("owned_count")) and rows[2]["owned_count"] > 0
                                   and _exclusive(rows[2], required))
        if not before_ok or not card["released"] or not card["restarted_owned"]:
            missing.append(f"gpu.{index}.lifecycle")
        cards.append(card)
    return _gpu_record(layout, "G20", cards, missing, stage_order=_stage_order(layout))


# MIB_TCPROW_OWNER_PID: state, local address, local port, remote address, remote port, owning pid (DWORDs; the
# addresses and the low 16 bits of the ports in network byte order).
_TCP_ROW_OWNER_PID = struct.Struct("<6I")
_TCP_TABLE_OWNER_PID_LISTENER = 3


def listener_rows(table: bytes, port: int) -> list[tuple[str, int]]:
    """(local "address:port", owning pid) for `port` in a TCP_TABLE_OWNER_PID_LISTENER table (dwNumEntries + rows).

    The table lists listening sockets only, so the row state is never read: Windows 11 build 26300.9818 (the 2026-10
    preview update) reports a serving listener's state as FIN_WAIT1 there (RTX 5090 host, 2026-10-30)."""
    (count,) = struct.unpack_from("<I", table)
    rows = []
    for i in range(count):
        _state, address, local_port, _remote, _remote_port, pid = _TCP_ROW_OWNER_PID.unpack_from(
            table, 4 + i * _TCP_ROW_OWNER_PID.size)
        if socket.ntohs(local_port & 0xFFFF) == port:
            rows.append((f"{socket.inet_ntoa(struct.pack('<I', address))}:{port}", pid))
    return rows


def port_listeners(port: int) -> list[tuple[str, int]]:
    """IPv4 listening sockets on `port` from GetExtendedTcpTable's listener class, not netstat: on build 26300.9818
    netstat drops the serving listener and prints closing loopback connections as PID-0 LISTENING rows."""
    get = ctypes.windll.iphlpapi.GetExtendedTcpTable
    size = ctypes.c_ulong(0)
    for _ in range(3):  # the table can grow between the size query and the read
        buffer = ctypes.create_string_buffer(max(size.value, 4))
        rc = get(buffer, ctypes.byref(size), False, socket.AF_INET, _TCP_TABLE_OWNER_PID_LISTENER, 0)
        if rc == 0:
            return listener_rows(buffer.raw, port)
        if rc != 122:  # ERROR_INSUFFICIENT_BUFFER: size now holds the needed length
            raise OSError(rc, "GetExtendedTcpTable failed")
    raise OSError(122, "GetExtendedTcpTable: the listener table kept growing")


def g10(layout: Layout, key: str, ev: Path, deep: bool) -> dict:
    from omp_strata import fetch as fetch_mod

    doc = lifecycle.doctor(layout)
    st = lifecycle.status(layout)
    rt = lifecycle.runtime_checks(layout, key)
    port = layout.profile.data["server"]["port"]
    tree = server_tree(layout)
    tree_pids = {p.pid for p in tree}
    listeners = port_listeners(port)
    multi = layout.profile.multi_gpu
    qualification = g10_gpu_record(layout, tree_pids) if multi else None
    gpu = {} if multi else lifecycle.gpu_facts(layout.profile.data["host"]["gpu_index"])
    display = bool(layout.profile.data["host"].get("display_attached", False))
    gpu_procs = gpu.get("processes") or []
    owned_gpu = [p["type"] for p in gpu_procs if p["pid"] in tree_pids]
    foreign_compute = [p for p in gpu_procs if p["pid"] not in tree_pids and p["type"] not in ("G", "C+G")]
    display_clients = [p for p in gpu_procs if p["pid"] not in tree_pids and p["type"] in ("G", "C+G")]
    logon_screen = gpu.get("logon_screen_apps", 0)  # never a tenant, also on a headless card (lifecycle.gpu_busy)
    mem = procs.memory()
    t0 = time.monotonic()
    deep_problems = fetch_mod.verify(layout, deep=True, log=lambda _m: None) if deep else None
    record = json.loads(layout.install_record.read_text())
    import shutil

    result = {
        "doctor_ok": doc["ok"], "doctor_failed": [c.get("check") for c in doc.get("checks", []) if not c.get("ok")],
        "status": st["state"], "runtime_ready": rt["ready"], "runtime_problems": rt["problems"],
        "build_info": rt.get("build_info"), "n_ctx": rt.get("n_ctx"), "modalities": rt.get("modalities"),
        "listeners": [{"local": l, "owned": pid in tree_pids} for l, pid in listeners],
        "listener_loopback_only": bool(listeners) and all(l.startswith("127.0.0.1:") for l, _ in listeners),
        "listener_owned": bool(listeners) and all(pid in tree_pids for _, pid in listeners),
        "gpu": {k: gpu.get(k) for k in ("name", "memory_total_mib", "memory_used_mib", "driver")},
        "gpu_owned_process_types": owned_gpu, "gpu_foreign_compute_processes": len(foreign_compute),
        "gpu_display_clients": len(display_clients), "gpu_logon_screen_clients": logon_screen, "display_attached": display,
        "gpu_exclusive": not foreign_compute and (display or len(display_clients) == logon_screen),
        "ram_total_bytes": mem["total"], "ram_available_bytes": mem["available"],
        "commit_limit_bytes": mem["commit_limit"], "commit_available_bytes": mem["commit_available"],
        "disk_free_bytes": shutil.disk_usage(layout.root).free,
        # Each problem names the artifact file and what differed (fetch.verify messages carry no paths), so a failure
        # that does not reproduce later still says which file it was.
        "deep_artifact_verification": None if deep_problems is None else {"ok": deep_problems == [],
                                                                           "problems": len(deep_problems),
                                                                           "messages": deep_problems,
                                                                           "seconds": round(time.monotonic() - t0)},
        "runtime_identity_sha256": record["runtime_identity_sha256"],
        "pip_freeze_sha256": record.get("pip_freeze_sha256"),
        "server_tree": [Path(p.exe).name for p in tree],
    }
    result["pass_observed"] = bool(doc["ok"] and st["state"] == "healthy" and rt["ready"]
                                   and result["listener_loopback_only"] and result["listener_owned"]
                                   and (qualification["complete"] if multi else result["gpu_exclusive"] and owned_gpu)
                                   and (deep_problems is None or deep_problems == []))
    if multi:
        for name in ("gpu", "gpu_owned_process_types", "gpu_foreign_compute_processes", "gpu_display_clients",
                     "gpu_logon_screen_clients", "display_attached", "gpu_exclusive"):
            result.pop(name)
        result["gpu_qualification"] = qualification
    return result


def g12(layout: Layout, key: str, ev: Path, runs: list[str]) -> dict:
    per = {}
    for rid in runs:
        s = layout.root / "evidence" / rid / "session.jsonl"
        per[rid] = assistant_usages(s) if s.exists() else None
    continuations = [r for rows in per.values() if rows for r in rows[1:]]
    nonzero = [r for r in continuations if (r.get("cacheRead") or 0) > 0]
    summaries = {}
    for rid in runs:
        f = layout.root / "evidence" / rid / "summary.json"
        if f.exists():
            s = json.loads(f.read_text())
            summaries[rid] = {"protocol_pass": s.get("protocol_pass"), "task_pass": s.get("task_pass")}
    return {"runs": list(per), "per_request": per, "run_results": summaries, "continuations": len(continuations),
            "continuations_with_reuse": len(nonzero),
            "pass_observed": (len(nonzero) >= 3 and len(nonzero) == len(continuations)
                              and all(v["protocol_pass"] and v["task_pass"] for v in summaries.values())
                              and len(summaries) == len(runs))}


def route_census(layout: Layout) -> dict:
    providers, models, apis, sessions = set(), set(), set(), 0
    for path in transcript.find_sessions(layout.omp_home):
        s = transcript.summarize(path)
        sessions += 1
        providers.update(s["providers"])
        models.update(s["models"])
        apis.update(s["apis"])
    return {"sessions": sessions, "providers": sorted(providers), "models": sorted(models), "apis": sorted(apis)}


# Stock Strata's HTTP surface as G13 probes it (serve/server.py through v0.2.9). tests/unit/test_strata_surface.py
# fails when the pinned server routes a path that is in none of these sets.
G13_PROTECTED_GET = ("/v1/models", "/models", "/props", "/metrics", "/settings", "/slots", "/v1/status", "/status",
                     "/mcp", "/config", "/metrics/prometheus", "/v1/telemetry", "/api/expert-heat")
# A release's new GET route is probed only on servers at least that new: an older server answers an unrouted GET
# with 404 before any key check, which is not an authentication result.
G13_GET_SINCE = {
    "/config": (0, 1, 39),  # reads the run config's settings keys
    "/metrics/prometheus": (0, 1, 42),  # authenticated text counters/gauges; no loopback key exemption
    # v0.2.0-beta's (engine 0.1.45.3) metrics snapshot: the API key, or a read-only telemetry key from the environment
    # (scrubbed) or the config's telemetry_read_key (refused by install)
    "/v1/telemetry": (0, 1, 45, 3),
    "/tool-media/": (0, 1, 52),  # v0.2.7's authenticated MCP image files; MCP remains unconfigured
    "/api/expert-heat": (0, 1, 62),  # v0.2.16 checks auth before reporting its unconfigured heat view
}
G13_KEY_ONLY_GET = ("/tool-media/",)
G13_MODEL_PREFIXES = ("/v1/models/", "/models/")
G13_PROTECTED_POST = ("/v1/chat/completions", "/v1/messages")
# Controls, token counting and routes OMP never calls: only missing and wrong keys are sent, since a correct one would
# change settings or VRAM, (un)load the model, run inference OMP does not use (v0.1.39's stateless Responses API,
# v0.2.0-beta's /v1/v1/ aliases of the Anthropic routes for clients whose base URL already ends in /v1, and v0.2.27's
# Hy4-Flash native /completion), or save/restore held conversations to/from slot files (v0.1.40.1's /slots/ prefix,
# opt-in and off in this profile). v0.2.27's foreign-page guard names the whole /v1/ prefix as a POST target.
# Stock answers 401 before it routes any POST, so the set holds on releases without a route.
G13_KEY_ONLY_POST = ("/settings", "/load", "/unload", "/v1/load", "/v1/unload", "/v1/messages/count_tokens",
                     "/config", "/v1/vram", "/v1/responses", "/v1/responses/", "/slots/", "/v1/images/generations",
                     "/v1/v1/messages", "/v1/v1/messages/count_tokens", "/completion", "/v1/")
G13_PUBLIC_GET = ("/health", "/api/health", "/")
# The web app's own files (prefixes), including v0.2.7's whitelisted translations and vendored KaTeX subtrees.
G13_PUBLIC_STATIC = ("/web/", "/fonts/", "/web/locales/", "/web/vendor/")  # public by design, not probed
# v0.1.32's opt-in request monitor (config key api_monitor, which install rejects): absent even with the key
G13_ABSENT_GET = ("/api-monitor", "/api/requests", "/v1/images/files/", "/tool-media/")
G13_FILE_NAMES = {"/v1/images/files/": "0" * 32 + ".png", "/tool-media/": "0" * 64 + ".png"}
# v0.1.44's image generation is present but unconfigured: authorized POST is 404 images_not_set_up.
# An empty body cannot generate an image even if a foreign config enabled it; a non-404 then fails G13.
G13_ABSENT_POST = ("/v1/images/generations",)


def g13_protected_get(engine_version: str) -> tuple[str, ...]:
    """The protected GET routes G13 probes on a server of this stock engine version."""
    engine = tuple(int(part) for part in engine_version.split("."))
    return tuple(p for p in G13_PROTECTED_GET if engine >= G13_GET_SINCE.get(p, (0,)))


def g13_key_only_get(url: str, wrong: str, engine_version: str) -> dict:
    """Unconfigured protected files: reject missing/wrong keys; a correct key belongs to the absence probe."""
    engine = tuple(int(part) for part in engine_version.split("."))
    return {f"GET {path}": {
        "none": http("GET", url + path + G13_FILE_NAMES[path])[0],
        "wrong": http("GET", url + path + G13_FILE_NAMES[path], key=wrong)[0],
        "wrong_x_api_key": http("GET", url + path + G13_FILE_NAMES[path], key=wrong, x_api_key=True)[0],
    } for path in G13_KEY_ONLY_GET if engine >= G13_GET_SINCE[path]}


def g13_model_retrieval(url: str, key: str, wrong: str, profile) -> tuple[dict, dict]:
    """The stock retrieve routes authorize before looking up the decoded model id."""
    if release_version(profile.data["strata"]["engine_version"]) < (0, 1, 69):
        return {}, {}
    model = quote(profile.data["strata"]["model_name"], safe="")
    rows, absent = {}, {}
    for prefix in G13_MODEL_PREFIXES:
        endpoint = url + prefix + model
        rows[f"GET {prefix}{{id}}"] = {"none": http("GET", endpoint)[0], "wrong": http("GET", endpoint, key=wrong)[0],
                                      "wrong_x_api_key": http("GET", endpoint, key=wrong, x_api_key=True)[0],
                                      "correct": http("GET", endpoint, key=key)[0]}
        absent[prefix + "no-such-model"] = http("GET", url + prefix + "no-such-model", key=key)[0]
    return rows, absent


def g13_key_only_post(url: str, wrong: str) -> dict:
    """Control routes: preserve the observed missing/wrong-key statuses; never send an authorized request."""
    matrix = {}
    for path in G13_KEY_ONLY_POST:
        # /slots/ names a prefix; slot 0 is its actual endpoint after stock strips a trailing slash.
        endpoint = path + "0" if path == "/slots/" else path
        body = {"temperature": 2} if path == "/settings" else {}
        matrix[f"POST {path}"] = {"none": http("POST", url + endpoint, body=body)[0],
                                  "wrong": http("POST", url + endpoint, key=wrong, body=body)[0]}
    return matrix


def g13_absent_routes(url: str, key: str) -> dict:
    """Opt-in endpoints remain unavailable with the correct key; file prefixes get an actual filename."""
    absent = {path: http("GET", url + path + G13_FILE_NAMES.get(path, ""), key=key)[0]
              for path in G13_ABSENT_GET}
    absent.update({f"POST {path}": http("POST", url + path, key=key, body={})[0] for path in G13_ABSENT_POST})
    return absent


def cors_preflight(url: str) -> dict:
    """A foreign page's CORS preflight. Stock answers it without a key (v0.1.32+: 204) and sends CORS headers only
    for origins listed in cors_origins, a config key install rejects."""
    import urllib.error
    import urllib.request

    req = urllib.request.Request(url, method="OPTIONS", headers={
        "User-Agent": "omp-strata-gates", "Origin": "https://foreign.invalid", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization, content-type"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status, headers = r.status, r.headers
    except urllib.error.HTTPError as e:
        status, headers = e.code, e.headers
    except (OSError, TimeoutError) as e:
        return {"status": 0, "error": str(e), "allow_origin": None}
    return {"status": status, "allow_origin": headers.get("Access-Control-Allow-Origin")}


# (forced threshold, dense digit rows): ceil1K(1.25 * fixed / .8), then measure the Qwen tool turn.
FORCED_COMPACTION = {(19, 0, 0): (10_000, 112), (19, 2, 0): (11_000, 120),
                     (19, 3, 0): (12_000, 133), (19, 4, 0): (13_000, 144)}

# G17's instruction and one-word attachment: Qwen overhead plus ~300 tokens of slack. The 19.3 and 19.4
# estimates scale the 19.2.1 overhead by Darwin first-body bytes; qualification measures native token counts.
G17_OVERHEAD = {(0,): 7_300, (19, 2, 0): 7_900, (19, 3, 0): 8_346, (19, 4, 0): 8_896}


def forced_compaction(profile) -> tuple[int, int]:
    version = ompcfg.omp_version(profile)
    return FORCED_COMPACTION[max(key for key in FORCED_COMPACTION if key <= version)]


FIXED_CONTEXT_WARNING = "Compaction cannot create headroom"
CRASH_LOOP = re.compile(r"^\[strata\] the engine stopped \d+ times in 10 minutes \(exit code [^)\n]+\); "
                        r"not starting it again for now\.", re.MULTILINE)
DEAD_RESTART = re.compile(r"^\[strata\] the engine had stopped \(exit code [^)\n]+\); starting it again ", re.MULTILINE)


def server_generation(layout):
    """The start-offset excludes a previous server even when the log filename was reused."""
    if not layout.run_record.is_file():
        return None
    run = json.loads(layout.run_record.read_text())
    if not isinstance(run.get("log"), str):
        raise RuntimeError("server generation log unavailable")
    path = (layout.root / run["log"]).resolve()
    offset = run.get("log_start_offset")
    if not path.is_relative_to(layout.logs.resolve()) or type(offset) is not int or not 0 <= offset <= path.stat().st_size:
        raise RuntimeError("server generation log unavailable")
    return path, offset


def generation_contains(generation, pattern):
    if generation is None:
        return False
    path, offset = generation
    with path.open("rb") as stream:
        stream.seek(offset)
        return any(pattern.match(line.decode("utf-8", errors="replace")) for line in stream)


def prior_engine_deaths(layout, *, interval=None):
    if release_version(layout.profile.data["strata"]["engine_version"]) < (0, 1, 69):
        return 0
    generation = interval or server_generation(layout)
    if not generation:
        raise RuntimeError("server generation unavailable before G15")
    path, offset = generation
    # Stock's restart lines have no timestamps. An entirely stale log is outside the 600 s window;
    # otherwise a counted death in this generation requires a fresh server before either kill.
    if time.time() - path.stat().st_mtime >= 600:
        return 0
    count = 0
    with path.open("rb") as stream:
        stream.seek(offset)
        for line in stream:
            text = line.decode("utf-8", errors="replace")
            if CRASH_LOOP.match(text):
                return 3
            if DEAD_RESTART.match(text):
                count += 1
    return count


def reset_before_engine_kills(layout):
    """G15 deliberately kills twice. Its CLI and every requalification driver share this precondition."""
    if not prior_engine_deaths(layout):
        return False
    lifecycle.stop(layout, log=lambda _m: None)
    lifecycle.start(layout, tool_argv=lifecycle.tool_argv(), log=lambda _m: None)
    return True


def refuse_fixed_context_dead_end(events) -> None:
    for event in events:
        if (isinstance(event, dict) and event.get("type") == "notice" and event.get("source") == "compaction"
                and str(event.get("message", "")).startswith(FIXED_CONTEXT_WARNING)):
            raise RuntimeError("omp_fixed_context_dead_end: " + FIXED_CONTEXT_WARNING)


def daemon_worker_count(binary: Path) -> int:
    """Stock compiled workers exec the same binary with one selector (worker-client.ts). A gate root
    owns a dedicated binary: even another HOME using that same copy is conservatively a failed census.
    Do not inspect secrets in worker environments, connect to the daemon, or terminate any process."""
    worker = "__omp_worker_daemon"
    if WINDOWS:
        script = """
$ErrorActionPreference = 'Stop'
$count = 0
foreach ($p in (Get-CimInstance Win32_Process -Filter "Name = 'omp-windows-x64.exe'")) {
    if (!$p.ExecutablePath) { throw 'cannot identify OMP executable' }
    if ($p.ExecutablePath -ne $env:OMP_GATE_EXE) { continue }
    if (!$p.CommandLine) { throw 'cannot read OMP worker selector' }
    if ($p.CommandLine -match '\\s"?__omp_worker_daemon"?\\s*$') { $count++ }
}
Write-Output $count
"""
        observed = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                                  stdin=DEVNULL, capture_output=True, text=True, timeout=30, check=True,
                                  env={**os.environ, "OMP_GATE_EXE": str(binary.resolve())})
        return int(observed.stdout.strip())
    observed = subprocess.run(["ps", "-Aww", "-o", "command="], stdin=DEVNULL, capture_output=True,
                              text=True, errors="replace", timeout=30, check=True)
    commands = {f"{path} {worker}" for path in (binary.absolute(), binary.resolve())}
    return sum(line.strip() in commands for line in observed.stdout.splitlines())


def _slot_worker(binary: Path, pid: int) -> bool | None:
    """Identify the sole allowed survivor, without reading any worker environment or contacting its endpoint."""
    if WINDOWS:
        script = r"""
$ErrorActionPreference = 'Stop'
$n = [int]$env:OMP_GATE_PID
$p = Get-CimInstance Win32_Process -Filter "ProcessId = $n"
if (!$p) { 'gone'; exit }
if ($p.ExecutablePath -ne $env:OMP_GATE_EXE -or
    $p.CommandLine -notmatch ('^"?' + [regex]::Escape($env:OMP_GATE_EXE) + '"?\s+"?__omp_worker_daemon"?$')) {
    'other'; exit
}
$tcp = Get-NetTCPConnection | Where-Object OwningProcess -eq $n
$udp = Get-NetUDPEndpoint | Where-Object OwningProcess -eq $n
if ($tcp -or $udp) { 'network' } else { 'daemon' }
"""
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                             stdin=DEVNULL, capture_output=True, text=True, timeout=15, check=True,
                             env={**os.environ, "OMP_GATE_PID": str(pid), "OMP_GATE_EXE": str(binary)})
        state = out.stdout.strip()
        return None if state == "gone" else state == "daemon"
    out = subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True,
                         errors="replace", timeout=5, stdin=DEVNULL)
    if out.returncode == 1 and not out.stdout.strip():
        return None
    if out.returncode or out.stdout.strip() != f"{binary} __omp_worker_daemon":
        return False
    # Linux CI has procfs; qualify its sampled socket inodes against the process network namespace's inet tables.
    fd = Path(f"/proc/{pid}/fd")
    if sys.platform.startswith("linux"):
        try:
            sockets = set()
            for entry in fd.iterdir():
                try:
                    sockets.add(os.readlink(entry))
                except FileNotFoundError:
                    pass
            net = fd.parent / "net"
            return not any(f"socket:[{line.split()[9]}]" in sockets
                           for proto in ("tcp", "tcp6", "udp", "udp6") if (net / proto).exists()
                           for line in (net / proto).read_text().splitlines()[1:])
        except FileNotFoundError:
            return None
    out = subprocess.run(["lsof", "-nP", "-a", "-p", str(pid), "-i"], capture_output=True,
                         stdin=DEVNULL, timeout=5)
    return out.returncode == 1 and not out.stdout and not out.stderr


def _exited_posix(pid: int) -> bool:
    """A zombie has exited and has no descriptors. A missing/abbreviated ps image alone proves nothing."""
    if WINDOWS:
        return False
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], stdin=DEVNULL,
                           capture_output=True, text=True, timeout=5)
    return ((state.returncode == 0 and state.stdout.strip().startswith("Z")) or
            (state.returncode == 1 and not state.stdout.strip() and not state.stderr.strip()))


class SlotWatch:
    """Remember identities seen below this run's stock OMP clients while the parent edges still exist."""

    def __init__(self, binary):
        self.binary = Path(binary).resolve()
        self.seen = set()
        self.images = set()
        self.workers = set()
        self.killed_clients = []
        self.error = None
        self.stop = threading.Event()
        self.thread = None

    def pinned(self, row):
        image = Path(row.exe)
        if image == self.binary:
            return True
        if image.name == self.binary.name and image.is_absolute():
            # Darwin ps may report the argv path (/tmp) for a client and the canonical path (/private/tmp)
            # for its worker. Never identify by basename, inode or command prefix alone.
            return image.resolve() == self.binary
        return False

    def sample(self, rows):
        children = {}
        for row in rows.values():
            children.setdefault(row.ppid, []).append(row)
        pending = [(os.getpid(), False, False)]
        visited = {os.getpid()}
        has_client = False
        while pending:
            parent, in_client, parent_is_binary = pending.pop()
            for row in children.get(parent, ()):
                if row.pid in visited:
                    continue
                visited.add(row.pid)
                identity = (row.pid, row.created)
                pinned = self.pinned(row)
                if pinned:
                    self.images.add(identity)
                elif row.exe in ("<defunct>", f"({self.binary.name})") and identity in self.images:
                    pinned = True  # exiting Darwin client lost its ps pathname but not its identity
                if pinned or in_client:
                    self.seen.add(identity)
                    has_client |= pinned
                    if pinned and parent_is_binary:
                        self.workers.add(identity)
                pending.append((row.pid, in_client or pinned, pinned))
        return has_client

    def _from_killed_client(self, row):
        if not self.killed_clients or not self.pinned(row):
            return False
        born = int(row.created)
        parents = {pid for pid, start, end in self.killed_clients if start < born < end}
        if not parents:
            return False
        # Toolhelp retains the original parent PID; the accounted table intentionally drops
        # sub-second edges. Bracket a fresh raw PPID and the selector below with the child's FILETIME.
        raw = procs.info(row.pid)
        return raw is not None and raw.created == row.created and self.pinned(raw) and raw.ppid in parents

    def await_retired(self):
        """Start only once no earlier client's worker of this binary is alive. Stock clients that share an OMP home
        join a live worker, so a client started inside an unwatched predecessor's idle grace (the tracer runs OMP
        without a watch) would use a worker this watch never saw start."""
        started = time.monotonic()
        while any(self.pinned(row) for row in procs.table().identified.values()):
            if time.monotonic() - started >= ompcfg.PROVIDER_SLOT_EXIT_S:
                raise RuntimeError("omp_worker_daemon_survived: a predecessor's worker outlived the stock idle deadline")
            time.sleep(.1)

    def sample_live(self):
        # The accounted Windows snapshot deliberately drops sub-second parent edges. Use
        # the live descendant walk (including its creation-order check) *before* reparenting;
        # finish still uses the accounted table to establish absence.
        rows = ({p.pid: p for p in procs.descendants(os.getpid())} if WINDOWS else procs.table().identified)
        return self.sample(rows)

    def run(self):
        try:
            while not self.stop.is_set():
                active = self.sample_live()
                self.stop.wait(.025 if active and not self.workers else .2)
        except Exception as exc:
            self.error = exc

    def finish(self, home):
        started = time.monotonic()
        self.stop.set()
        if self.thread is not None:
            self.thread.join()
        if self.error is not None:
            raise RuntimeError("client tree census unavailable") from self.error
        tracked = {pid for pid, _ in self.seen}
        admitted = None
        awaiting_proof = False
        while True:
            table = procs.table()
            unreadable = tracked & table.unidentified
            confirmed_unreadable = 0
            unresolved = False
            if WINDOWS:
                for pid in unreadable:
                    # A Toolhelp PID can outlive its process or already have another birth stamp.
                    # An unreadable image alone proves neither death nor a permitted daemon.
                    try:
                        identity = pid, procs.windows_live_creation(pid)
                        if identity in self.seen:
                            if admitted and identity != admitted:
                                raise RuntimeError("omp_worker_daemon_survived: worker identity changed")
                            confirmed_unreadable += 1
                            unresolved = True
                    except OSError:
                        unresolved = True
            elif any(not _exited_posix(pid) for pid in unreadable):
                raise RuntimeError("client tree census unavailable: survivor identity unreadable")
            survivors = [(p.pid, p.created) for p in table.identified.values() if (self.pinned(p)
                         or (p.pid, p.created) in self.seen) and
                         (Path(p.exe).is_absolute() or not _exited_posix(p.pid))]
            awaiting_proof |= unresolved
            if awaiting_proof and time.monotonic() - started >= ompcfg.PROVIDER_SLOT_EXIT_S:
                raise RuntimeError("client tree census unavailable: survivor identity unresolved by stock idle deadline")
            if admitted and time.monotonic() - started >= ompcfg.PROVIDER_SLOT_EXIT_S:
                raise RuntimeError("omp_worker_daemon_survived: stock idle deadline")
            if confirmed_unreadable + len(survivors) > 1:
                raise RuntimeError("unexpected client tree survivor(s)")
            if not survivors:
                if unresolved:
                    time.sleep(.1)
                    continue
                break
            pid, created = survivors[0]
            late = WINDOWS and (pid, created) not in self.workers and self._from_killed_client(table.identified[pid])
            if (pid, created) not in self.seen and not late:
                raise RuntimeError("unexpected client tree survivor(s)")
            if not self.pinned(table.identified[pid]):
                raise RuntimeError("unexpected client tree survivor image")
            if admitted is None:
                if (pid, created) not in self.workers and not late:
                    raise RuntimeError("unexpected client tree survivor")
                state = _slot_worker(self.binary, pid)
                if state is None and not late:
                    if WINDOWS:
                        awaiting_proof = True
                        time.sleep(.1)
                        continue  # CIM lost the row; get a fresh identity/absence proof on the same deadline.
                    if procs.table().observe(table.identified[pid].as_dict()) is procs.Presence.ABSENT:
                        continue  # exited during inspection
                if state is not True:
                    raise RuntimeError("unexpected client tree survivor or worker network socket")
                if late:
                    if procs.windows_live_creation(pid) != created:
                        raise RuntimeError("client tree census unavailable: replacement identity changed")
                    self.workers.add((pid, created))
                    self.seen.add((pid, created))
                    tracked.add(pid)
                admitted = (pid, created)
            if admitted != (pid, created) or time.monotonic() - started >= ompcfg.PROVIDER_SLOT_EXIT_S:
                raise RuntimeError("omp_worker_daemon_survived: stock idle deadline or identity changed")
            time.sleep(.1)
        return {"omp_daemon_survivors": 0, "provider_slot_daemon": {
            "observed": bool(self.workers), "exit_after_s": round(time.monotonic() - started, 3) if admitted else None},
            "daemon_socket_in_root": (None if WINDOWS else
                                      ompcfg.direct_daemon_socket(home.resolve() / ".omp/run/daemon") is not None)}


@contextmanager
def watch_slot(layout, binary=None):
    if ompcfg.omp_version(layout.profile) < ompcfg.PROVIDER_SLOT_SINCE:
        yield None
        return
    watch = SlotWatch(binary or layout.omp_binary())
    watch.await_retired()
    watch.thread = threading.Thread(target=watch.run, daemon=True)
    watch.thread.start()
    try:
        yield watch
    finally:
        watch.stop.set()
        watch.thread.join()


def daemon_exit_evidence(layout: Layout, watch=None) -> dict:
    if watch is not None:
        return watch.finish(layout.omp_home)
    if ompcfg.omp_version(layout.profile) < (19, 0, 0):
        return {}
    time.sleep(5)  # v19 daemon/server.ts exits after a 3 s grace unless a live unit holds it
    count = daemon_worker_count(layout.omp_binary())
    if count:
        raise RuntimeError(f"omp_worker_daemon_survived: {count} root worker(s) five seconds after client exit")
    return {"omp_daemon_survivors": count}


def g13_egress_probe(layout: Layout, key: str, ev: Path) -> dict:
    """Observe egress across the typed tool turn and the continuation that forces auxiliary compaction."""
    v19 = ompcfg.omp_version(layout.profile) >= (19, 0, 0)
    if v19:
        threshold, note_lines = forced_compaction(layout.profile)
        note = "egress probe\n" + "".join(f"{i:03d}," + "0,1,2,3,4,5,6,7,8,9," * 2 + "\n"
                                          for i in range(1, note_lines + 1))
    else:
        # A one-line note left less history than keepRecent (pair, 2026-11-06); no summary would reduce it.
        threshold = 6_000
        note = "egress probe\n" + "".join(f"{i:03d} filler line that makes the tool turn larger than the compaction "
                                          "keeps\n" for i in range(1, 161))
    ws = hostrun.git_fixture(layout.work / f"g13b-{secrets.token_hex(3)}", {"note.txt": note})
    pids = {p.pid for p in server_tree(layout)}
    compact = {"compaction": {"enabled": True, "thresholdTokens": threshold, "keepRecentTokens": 1_000}}
    exits = []
    with ExitStack() as cleanup, NetTrace(ev, "egress") as trace, watch_slot(layout) as watch:
        cleanup.callback(ompcfg.install_profile_config, layout)
        for name, args, overrides in (
                ("egress-tool", ["-p", "--mode", "json", "--auto-approve", "--max-time", "300s",
                                 "Read note.txt with your read tool, then run `git status --short` with your shell "
                                 "tool, and reply with the first word of note.txt."], None),
                ("egress-compaction", ["-p", "--mode", "json", "--auto-approve", "--max-time", "600s", "--continue",
                                       "Reply with just OK."], compact)):
            events = ev / f"{name}.events.jsonl"
            with omp_popen(layout, key, ws, events, args, overrides=overrides) as proc:
                pids.add(proc.pid)
                watch_tree(proc, pids)
                exits.append(proc.wait())
            if v19:
                with events.open(encoding="utf-8", errors="replace") as lines:
                    refuse_fixed_context_dead_end(json.loads(line) for line in lines
                                                  if line.startswith("{") and FIXED_CONTEXT_WARNING in line)
        daemon = daemon_exit_evidence(layout, watch)
    if watch:
        pids.update(pid for pid, _ in watch.seen)
    egress = trace.attribute(pids, ev / "egress.detail.json", worker_pids={pid for pid, _ in watch.workers} if watch else None)
    sess = session_for(layout, ws)
    compactions = sum(1 for e in (transcript.load(sess) if sess else []) if e.get("type") == "compaction")
    return {"exits": exits, "compactions_observed": compactions, **egress, **daemon}


def g13(layout: Layout, key: str, ev: Path) -> dict:
    url = base(layout)
    wrong = "wrong-" + secrets.token_urlsafe(24)
    matrix, absent = g13_model_retrieval(url, key, wrong, layout.profile)
    for path in g13_protected_get(layout.profile.data["strata"]["engine_version"]):
        row = {"none": http("GET", url + path)[0], "wrong": http("GET", url + path, key=wrong)[0],
               "wrong_x_api_key": http("GET", url + path, key=wrong, x_api_key=True)[0]}
        status = http("GET", url + path, key=key)[0]
        if path == "/api/expert-heat":
            absent[path] = status  # 404 unless the run config explicitly sets expert_profile_save
        else:
            row["correct"] = status
        matrix[f"GET {path}"] = row
    matrix.update(g13_key_only_get(url, wrong, layout.profile.data["strata"]["engine_version"]))
    chat = {"model": "any", "messages": [{"role": "user", "content": "Reply with OK."}], "max_tokens": 8,
            "reasoning_effort": "none", "stream": False}
    anth = {"model": "any", "max_tokens": 8, "messages": [{"role": "user", "content": "Reply with OK."}]}
    bodies = {"/v1/chat/completions": chat, "/v1/messages": anth}
    for path in G13_PROTECTED_POST:
        body = bodies[path]
        matrix[f"POST {path}"] = {"none": http("POST", url + path, body=body)[0],
                                  "wrong": http("POST", url + path, key=wrong, body=body)[0],
                                  "wrong_x_api_key": http("POST", url + path, key=wrong, body=body, x_api_key=True)[0],
                                  "correct": http("POST", url + path, key=key, body=body, timeout=120)[0]}
    matrix.update(g13_key_only_post(url, wrong))
    public = {p: http("GET", url + p)[0] for p in G13_PUBLIC_GET}
    absent.update(g13_absent_routes(url, key))
    preflight = cors_preflight(url + "/v1/chat/completions")
    enforced = all(v["none"] == 401 and v["wrong"] == 401 and v.get("wrong_x_api_key", 401) == 401
                   for v in matrix.values())
    correct_ok = all(v.get("correct", 200) == 200 for v in matrix.values())
    settings_after = http("GET", url + "/settings", key=key)[1]

    refusals = {}
    for label, candidate in (("missing", None), ("empty", ""), ("blank", "   ")):
        try:
            ompcfg.isolated_env(layout, api_key=candidate)
            refusals[label] = "accepted"
        except ompcfg.LauncherError:
            refusals[label] = "refused_before_launch"

    ws = hostrun.git_fixture(layout.work / f"g13-{secrets.token_hex(3)}", {"README.md": "fixture\n"})
    since = time.time()
    with watch_slot(layout) as watch:
        wrong_run = hostrun.run_omp(layout, "Reply with OK.", cwd=ws, out_dir=ev, name="wrong-key", max_time_s=90,
                                    key=wrong)
        served_for_wrong = engine_requests(layout, key, since)
        with socket.socket() as reserved:
            # Bound but not listening for the whole run: connections are refused and no other process can claim it.
            reserved.bind(("127.0.0.1", 0))
            dead_run = hostrun.run_omp(layout, "Reply with OK.", cwd=ws, out_dir=ev, name="dead-endpoint", max_time_s=90,
                                       key=key, base_url=f"http://127.0.0.1:{reserved.getsockname()[1]}/v1")
        if watch:
            watch.finish(layout.omp_home)  # the egress trial must not inherit an unobserved worker from here
    ompcfg.install_profile_config(layout)  # restore the real endpoint for every later run

    egress = g13_egress_probe(layout, key, ev)
    census = route_census(layout)
    result = {
        "auth_matrix": matrix, "public_routes": public, "protected_routes_enforced": enforced,
        "protected_routes_correct_key_ok": correct_ok, "absent_routes": absent, "cors_preflight": preflight,
        "settings_unchanged": settings_after == {"shared": False, "defaults": {}},
        "launcher_refusals": refusals,
        "wrong_key_omp": {"exit": wrong_run.exit_code, "wall_ms": wrong_run.wall_ms,
                          "engine_requests": len(served_for_wrong)},
        "dead_endpoint_omp": {"exit": dead_run.exit_code, "wall_ms": dead_run.wall_ms,
                              "timed_out": dead_run.timed_out},
        "egress_probe": egress,
        "route_census": census,
    }
    result["pass_observed"] = bool(
        enforced and correct_ok and result["settings_unchanged"]
        and all(status == 404 for status in absent.values())
        and preflight["status"] != 0 and preflight["allow_origin"] is None
        and set(refusals.values()) == {"refused_before_launch"}
        and wrong_run.exit_code != 0 and not served_for_wrong and dead_run.exit_code != 0
        and egress["exits"] == [0, 0] and egress["compactions_observed"] >= 1
        and egress.get("conclusive") and egress.get("non_loopback_endpoints") == 0
        and (ompcfg.omp_version(layout.profile) < ompcfg.PROVIDER_SLOT_SINCE
             or egress["provider_slot_daemon"]["observed"] and egress.get("provider_slot_network_events") == 0)
        and census["providers"] == ["strata-local"] and len(census["models"]) == 1)
    return result


class RawStream:
    """A raw streaming chat request whose socket we can drop at will (a drain thread keeps TCP flowing)."""

    def __init__(self, layout: Layout, key: str, prompt: str, max_tokens: int, drain: bool = True):
        body = json.dumps({"model": "any", "stream": True, "max_tokens": max_tokens, "reasoning_effort": "none",
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        self.sock = socket.create_connection(("127.0.0.1", layout.profile.data["server"]["port"]), timeout=900)
        self.sock.sendall(b"POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                          b"Content-Type: application/json\r\n" + f"Authorization: Bearer {key}\r\n"
                          f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
        self.received = 0
        if drain:
            threading.Thread(target=self._drain, daemon=True).start()

    def _drain(self) -> None:
        try:
            while True:
                chunk = self.sock.recv(65536)
                if not chunk:
                    return
                self.received += len(chunk)
        except OSError:
            return

    def drop(self) -> None:
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()


FOLLOW_UP_WORDS = ("APPLE", "BRIDGE", "CANDLE", "DESERT", "ENGINE")


def fill_slots(layout: Layout, key: str, max_tokens: int) -> tuple[list[RawStream], bool]:
    """One long stream per batch slot (one without slots), each decoding before the next starts; the next request then
    waits behind them. Returns the streams and whether all of them were seen decoding."""
    streams, ok = [], True
    for i in range(ompcfg.inflight_limit(layout.profile)):
        # The stream label leads: a trailing "(3)" was read as "count to 3" on the PRO (2026-11-03, v0.2.10 G14), so
        # that slot stopped after 6 tokens and the next request never queued. A counting task is not used: Qwen4
        # declined "count from 1 to 3000" as pointless and stopped after 140-324 tokens (RTX PRO 6000, 2026-12-05).
        streams.append(RawStream(layout, key, f"Stream {i + 1}. Without using any tools, write a very long essay "
                                 "(at least 3000 words) about the history of bridges, in many sections.", max_tokens))
        _, seen = wait_status(layout, lambda s, n=i + 1: (s.get("decoding") or 0) >= n
                              and (s.get("generated") or 0) > 20, 180)
        ok = ok and seen
    return streams, ok


def g14(layout: Layout, key: str, ev: Path) -> dict:
    with watch_slot(layout) as watch:
        return _g14(layout, key, ev, watch)


def _g14(layout: Layout, key: str, ev: Path, watch) -> dict:
    out: dict = {}
    busy_gen = lambda n: (lambda s: bool(s.get("busy")) and (s.get("generated") or 0) > n)  # noqa: E731
    idle = lambda s: not s.get("busy") and not s.get("queued")  # noqa: E731

    # (a) the client dies mid-generation (abrupt transport loss from the server's point of view)
    ws = hostrun.git_fixture(layout.work / f"g14a-{secrets.token_hex(3)}", {"README.md": "fixture\n"})
    since = time.time()
    with omp_popen(layout, key, ws, ev / "g14a.events.jsonl",
                   ["-p", "--mode", "json", "--thinking", "low", "--max-time", "600s",
                    "Without using any tools, write a very long essay (at least 3000 words) about the history "
                    "of bridges, in many sections."]) as proc:
        s_busy, ok_busy = wait_status(layout, busy_gen(80), 240)
        t_kill = time.monotonic()
        kill_gate_client(proc, watch)
    _, went_idle = wait_status(layout, idle, 120)
    idle_ms = round((time.monotonic() - t_kill) * 1000)
    reqs = engine_requests(layout, key, since)
    out["client_killed_while_generating"] = {
        "was_generating": ok_busy, "generated_at_kill": s_busy.get("generated"), "server_idle": went_idle,
        "server_idle_after_ms": idle_ms if went_idle else None,
        "engine_finish": [r["finish"] for r in reqs], "engine_output_tokens": [r["output_tokens"] for r in reqs]}

    # (c) a completed side effect, then the client dies during the following generation; resume must not rerun it
    ws3 = hostrun.git_fixture(layout.work / f"g14c-{secrets.token_hex(3)}", {"append.py": APPEND_PY})
    with omp_popen(layout, key, ws3, ev / "g14c.events.jsonl",
                   ["-p", "--mode", "json", "--auto-approve", "--thinking", "low", "--max-time", "600s",
                    "Run `python append.py` exactly once with your shell tool. After it succeeds, write a very "
                    "long essay (at least 2000 words) about logging, without calling any more tools."]) as proc:
        deadline = time.monotonic() + 420
        while time.monotonic() < deadline and not (ws3 / "log.txt").exists() and proc.poll() is None:
            time.sleep(0.25)
        side_effect_seen = (ws3 / "log.txt").exists()
        _, gen_after = wait_status(layout, busy_gen(60), 240)
        kill_gate_client(proc, watch)
    wait_status(layout, idle, 120)
    lines_before = (ws3 / "log.txt").read_text().count("ran") if side_effect_seen else 0
    resumed = hostrun.run_omp(layout, "Continue from where you stopped. Do not run append.py again. Read log.txt "
                              "with your read tool and reply with its number of lines as `LINES: <n>`.", cwd=ws3,
                              out_dir=ev, name="g14c-resume", max_time_s=420, continue_session=True, key=key)
    lines_after = (ws3 / "log.txt").read_text().count("ran") if (ws3 / "log.txt").exists() else 0
    sess3 = session_for(layout, ws3)
    appends = count_runs(sess3, "append.py")
    out["side_effect_then_client_loss"] = {
        "side_effect_seen": side_effect_seen, "killed_during_generation": gen_after,
        "log_lines_before_resume": lines_before, "log_lines_after_resume": lines_after,
        "append_runs_in_transcript": appends, "resume_exit": resumed.exit_code,
        "resume_reports_one_line": "LINES: 1" in resumed.final_text().replace("**", "")}

    # (d) a tool fails, then the turn still completes validly
    ws4 = hostrun.git_fixture(layout.work / f"g14d-{secrets.token_hex(3)}", {"README.md": "fixture\n"})
    failing = hostrun.run_omp(layout, "Run `python -c \"import sys; sys.exit(3)\"` with your shell tool exactly once, "
                              "then report its exit code as `EXIT: <n>`.", cwd=ws4, out_dir=ev, name="g14d",
                              max_time_s=420, key=key)
    out.update(daemon_exit_evidence(layout, watch))
    sess4 = session_for(layout, ws4)
    out["failed_tool_then_valid_turn"] = {"exit": failing.exit_code,
                                          "reported": "EXIT: 3" in failing.final_text().replace("**", ""),
                                          "stops": [r["stop"] for r in assistant_usages(sess4)]}

    # (b) last, because its aftermath is itself under test: every slot generating (one request without batch slots),
    # one more queued behind them; the queued client disconnects, then the generating ones; then five ordinary
    # requests must all be served normally
    engine_before = engine_proc(layout)
    since = time.time()
    first, a_busy = fill_slots(layout, key, 8000)
    b = RawStream(layout, key, "Say hello.", 32, drain=False)
    _, queued = wait_status(layout, lambda s: (s.get("queued") or 0) >= 1, 30)
    b.drop()
    time.sleep(2)
    g1 = status_json(layout).get("generated") or 0
    time.sleep(3)
    s2 = status_json(layout)
    a_continued = bool(s2.get("busy")) and (s2.get("generated") or 0) > g1
    t_drop = time.monotonic()
    for a in first:
        a.drop()
    _, drained = wait_status(layout, idle, 180)
    drain_ms = round((time.monotonic() - t_drop) * 1000)
    follow_ups = []
    # Distinct words, not READY<n>: Qwen4 answers "Reply with the single word READY1." with "READY" on every try.
    for word in FOLLOW_UP_WORDS:
        st, resp = http("POST", base(layout) + "/v1/chat/completions", key=key, timeout=300,
                        body={"model": "any", "max_tokens": 16, "reasoning_effort": "none", "stream": False,
                              "messages": [{"role": "user", "content": f"Reply with the single word {word}."}]})
        text = ((resp.get("choices") or [{}])[0].get("message") or {}).get("content", "") \
            if isinstance(resp, dict) and st == 200 else ""
        err = public_engine_error(resp["error"].get("message", ""))[:160] if isinstance(resp, dict) and resp.get("error") else None
        follow_ups.append({"status": st, "correct": word in (text or "").upper(), "error": err})
    engine_after = engine_proc(layout)
    reqs = engine_requests(layout, key, since)
    out["queued_client_cancelled"] = {
        "slots": len(first), "first_generating": a_busy, "queued_observed": queued,
        "first_continued_after_queued_drop": a_continued,
        "idle_after_first_dropped": drained, "idle_after_ms": drain_ms if drained else None,
        "follow_up_requests": follow_ups,
        "engine_restarted_during_follow_ups": bool(engine_before and engine_after
                                                   and engine_after.pid != engine_before.pid),
        "engine_records": [{"finish": r["finish"], "output_tokens": r["output_tokens"]} for r in reqs]}
    c, q, s3, d = (out["client_killed_while_generating"], out["queued_client_cancelled"],
                   out["side_effect_then_client_loss"], out["failed_tool_then_valid_turn"])
    out["pass_observed"] = bool(c["was_generating"] and c["server_idle"] and q["queued_observed"]
                                and q["first_continued_after_queued_drop"] and q["idle_after_first_dropped"]
                                and all(x["status"] == 200 and x["correct"] for x in q["follow_up_requests"])
                                and not q["engine_restarted_during_follow_ups"]
                                and s3["side_effect_seen"] and s3["log_lines_before_resume"] == 1
                                and s3["log_lines_after_resume"] == 1 and s3["append_runs_in_transcript"] == 1
                                and s3["resume_exit"] == 0 and d["exit"] == 0 and d["reported"])
    return out


def g14q(layout: Layout, key: str, ev: Path) -> dict:
    """Minimal reproduction for the stale-cancel defect first seen in G14 attempt 1: after a queued request's
    client disconnects, the next long-prompt request fails with engine `ERR cancelled` and the engine exits."""
    idle = lambda s: not s.get("busy") and not s.get("queued")  # noqa: E731
    long_prompt = filler(350, {}, seed=1400) + "\n\nReply with the single word OK."  # ~8K tokens, several chunks

    def probe(label: str) -> dict:
        eng = engine_proc(layout)
        r = chat_raw(layout, key, long_prompt + f" ({label})", 8)
        after = engine_proc(layout)
        return {"status": r["status"], "error": public_engine_error(r["error"] or "")[:120] or None,
                "prompt_tokens": r["prompt_tokens"],
                "engine_replaced": bool(eng and after and eng.pid != after.pid) or (eng is not None and after is None)}

    def scenario(queue_b: bool, drop_a: bool) -> dict:
        wait_status(layout, idle, 120)
        streams, generating = fill_slots(layout, key, 400 if not drop_a else 8000)
        queued = False
        if queue_b:
            b = RawStream(layout, key, "Say hello.", 32, drain=False)
            _, queued = wait_status(layout, lambda s: (s.get("queued") or 0) >= 1, 30)
            b.drop()
            time.sleep(2)
        if drop_a:
            for a in streams:
                a.drop()
        wait_status(layout, idle, 300)
        if not drop_a:
            for a in streams:
                a.drop()
        first = probe("first")
        second = probe("second")
        return {"a_generating": generating, "b_queued": queued, "first_long_request": first,
                "second_long_request": second}

    out = {"control_drop_generating_only": scenario(queue_b=False, drop_a=True),
           "queued_drop_then_generating_drop": scenario(queue_b=True, drop_a=True),
           "queued_drop_generating_completes": scenario(queue_b=True, drop_a=False)}
    out["pass_observed"] = all(v["first_long_request"]["status"] == 200 and v["second_long_request"]["status"] == 200
                               for v in out.values() if isinstance(v, dict))
    return out


def close_rpc_client(omp, layout, watch):
    try:
        if watch is not None and ompcfg.omp_version(layout.profile) >= (19, 4, 0):
            # A fast RPC turn can return immediately after spawning the mesh/slot worker.
            # Capture the actual parent edge before sending EOF, not after the worker is orphaned.
            watch.sample_live()
    finally:
        rc = omp.close()
    return rc


def g15(layout: Layout, key: str, ev: Path, *, watch=None) -> dict:
    from omp_strata.rpc import RpcOmp

    restarted = reset_before_engine_kills(layout)
    interval = None
    if release_version(layout.profile.data["strata"]["engine_version"]) >= (0, 1, 69):
        path, _ = server_generation(layout)
        interval = path, path.stat().st_size
    essay = ("Without using any tools, write a very long essay (at least 3000 words) about {topic}, in many sections.")
    ws, nonce = nonce_fixture(layout, "g15")
    result: dict = {}
    if restarted:
        result["fresh_server_before_engine_kills"] = True
    omp = RpcOmp(layout, cwd=ws, stderr_path=ev / "g15.stderr.txt", key=key)
    try:
        seed = omp.prompt(SEED, timeout=600)
        state1 = omp.state()
        (ws / "NONCE.txt").write_text("ROTATED-" + secrets.token_hex(5).upper() + "\n")
        # 1. engine dies while idle; the next request makes stock Strata start it again
        if prior_engine_deaths(layout, interval=interval):
            raise RuntimeError("unexpected engine death during G15 seed; not inducing another death")
        eng = engine_proc(layout)
        killed_idle = bool(eng) and procs.terminate(eng, 30)
        since = time.time()
        r1 = omp.prompt(RECALL, timeout=900)
        new_eng = engine_proc(layout)
        reqs1 = engine_requests(layout, key, since)
        # 2. control: the client aborts a generation (no engine death): same interrupted-turn transcript shape
        t0 = omp.send_prompt(essay.format(topic="canals"))
        _, gen_c = wait_status(layout, lambda s: bool(s.get("busy")) and (s.get("generated") or 0) > 60, 300)
        omp.command("abort")
        aborted = omp.wait_end(t0, timeout=300)
        rc_ctl = omp.prompt(RECALL_AFTER_INTERRUPT, timeout=900)
        # 3. engine dies mid-generation; the turn must end as an error, not a false completion
        t0 = omp.send_prompt(essay.format(topic="lighthouses"))
        _, generating = wait_status(layout, lambda s: bool(s.get("busy")) and (s.get("generated") or 0) > 60, 300)
        if prior_engine_deaths(layout, interval=interval) > 1:
            raise RuntimeError("unexpected engine death during G15; not inducing a third death")
        eng2 = engine_proc(layout)
        killed_mid = bool(eng2) and procs.terminate(eng2, 30)
        cut = omp.wait_end(t0, timeout=300)
        since = time.time()
        r2 = omp.prompt(RECALL_AFTER_INTERRUPT, timeout=900)
        r3 = omp.prompt(RECALL_AFTER_INTERRUPT, timeout=900)  # diagnostic only: does a second continuation recover?
        reqs2 = engine_requests(layout, key, since)
        state2 = omp.state()
    finally:
        rc = close_rpc_client(omp, layout, watch)

    result.update({
        "seed": {"stop": stop_of(seed), "has_nonce": nonce in seed["answer"]},
        "idle_kill": {"engine_killed": killed_idle, "engine_restarted": bool(eng and new_eng and new_eng.pid != eng.pid),
                      "recall_stop": stop_of(r1), "recall_has_nonce": nonce in r1["answer"],
                      "recall_wall_ms": r1["wall_ms"], "engine_records": reqs1},
        "client_abort_control": {"was_generating": gen_c, "aborted_turn_stop": stop_of(aborted),
                                 "recall_stop": stop_of(rc_ctl), "recall_has_nonce": nonce in rc_ctl["answer"]},
        "mid_generation_kill": {"was_generating": generating, "engine_killed": killed_mid,
                                "cut_turn_stop": stop_of(cut), "cut_turn_not_completed": cut["stop"] != "stop",
                                "recall_stop": stop_of(r2), "recall_has_nonce": nonce in r2["answer"],
                                "second_recall_stop": stop_of(r3), "second_recall_has_nonce": nonce in r3["answer"],
                                "recall_wall_ms": r2["wall_ms"], "engine_records": reqs2},
        "same_session": bool(state1.get("session_id")) and state1.get("session_id") == state2.get("session_id"),
        "client_exit": rc,
    })
    result["pass_observed"] = bool(
        nonce in seed["answer"] and killed_idle and nonce in r1["answer"] and r1["stop"] == "stop"
        and generating and killed_mid and cut["stop"] != "stop" and nonce in r2["answer"] and r2["stop"] == "stop"
        and result["same_session"])
    return result


def public_engine_error(text: str) -> str:
    # Stock 0.1.69 appends private native stderr, sometimes inside a provider's prefixed error string.
    if "so it is not started again for now" in text and "The engine stopped " in text:
        return "stock crash-loop stop"
    start = text.find("the engine stopped unexpectedly (")
    if start >= 0 and (end := text.find("): ", start)) >= 0:
        return text[:end + 1]
    return text


def stop_of(r: dict) -> str | None:
    s = r["stop"]
    return public_engine_error(s)[:60] if isinstance(s, str) else s


def g16(layout: Layout, key: str, ev: Path, tool: list[str]) -> dict:
    ws = hostrun.git_fixture(layout.work / f"g16-{secrets.token_hex(3)}", {"append.py": APPEND_PY})
    nonce = "G16-" + secrets.token_hex(5).upper()
    (ws / "NONCE.txt").write_text(nonce + "\n")
    t1 = hostrun.run_omp(layout, "Run `python append.py` exactly once with your shell tool, then read NONCE.txt with "
                         "your read tool and reply with exactly `NONCE: <contents>`.", cwd=ws, out_dir=ev,
                         name="g16-t1", max_time_s=600, key=key)
    (ws / "NONCE.txt").write_text("ROTATED\n")
    t2 = hostrun.run_omp(layout, RECALL, cwd=ws, out_dir=ev, name="g16-t2-client-restart", max_time_s=600,
                         continue_session=True, key=key)
    stopped = lifecycle.stop(layout, log=lambda _m: None)
    started = lifecycle.start(layout, tool_argv=tool, log=lambda _m: None)
    since = time.time()
    t3 = hostrun.run_omp(layout, RECALL, cwd=ws, out_dir=ev, name="g16-t3-client-and-server-restart",
                         max_time_s=900, continue_session=True, key=key)
    reqs = engine_requests(layout, key, since)
    sess = session_for(layout, ws)
    appends = count_runs(sess, "append.py")
    lines = (ws / "log.txt").read_text().count("ran") if (ws / "log.txt").exists() else 0
    return {"t1": {"exit": t1.exit_code, "has_nonce": nonce in t1.final_text()},
            "t2_client_restart": {"exit": t2.exit_code, "has_nonce": nonce in t2.final_text(), "wall_ms": t2.wall_ms},
            "server_restart": {"stopped": stopped.get("stopped"), "ready_s": started.get("ready_s"),
                               "engine_found": started.get("engine_found")},
            "t3_client_and_server_restart": {"exit": t3.exit_code, "has_nonce": nonce in t3.final_text(),
                                             "wall_ms": t3.wall_ms, "engine_records": reqs},
            "per_request": assistant_usages(sess), "append_runs": appends, "log_lines": lines,
            "pass_observed": bool(t1.exit_code == 0 and nonce in t1.final_text() and t2.exit_code == 0
                                  and nonce in t2.final_text() and t3.exit_code == 0 and nonce in t3.final_text()
                                  and appends == 1 and lines == 1 and started.get("state") == "healthy")}


def chat_raw(layout: Layout, key: str, content: str | list[dict], max_tokens: int,
             *, timeout: int = G17_HTTP_TIMEOUT_S) -> dict:
    """One non-streamed chat request: a single user message, or a whole message list."""
    t0 = time.monotonic()
    messages = content if isinstance(content, list) else [{"role": "user", "content": content}]
    st, body = http("POST", base(layout) + "/v1/chat/completions", key=key, timeout=timeout,
                    body={"model": "any", "max_tokens": max_tokens, "stream": False, "reasoning_effort": "none",
                          "messages": messages})
    usage = body.get("usage") if isinstance(body, dict) else None
    err = (body.get("error") or {}).get("message") if isinstance(body, dict) and body.get("error") else None
    choice = (body.get("choices") or [{}])[0] if isinstance(body, dict) and st == 200 else {}
    return {"status": st, "prompt_tokens": (usage or {}).get("prompt_tokens"),
            "cached_tokens": ((usage or {}).get("prompt_tokens_details") or {}).get("cached_tokens"),
            "completion_tokens": (usage or {}).get("completion_tokens"), "error": err,
            "text": (choice.get("message") or {}).get("content") or "",
            "wall_ms": round((time.monotonic() - t0) * 1000)}


def g17(layout: Layout, key: str, ev: Path) -> dict:
    data = layout.profile.data
    ctx = data["strata"]["setup_args"]["context"]
    max_out = data["omp"]["max_tokens"]
    target_first = g17_near_limit_tokens(omp_window(data), omp_version=data["omp"]["version"])
    near_timeout, raw_timeout, _ = g17_timeouts(ctx, target_first)
    q = "\n\nReply with the single word OK."
    # 1. calibrate with the engine's own tokenizer (usage.prompt_tokens; max_tokens=1)
    c0 = chat_raw(layout, key, q.strip(), 1)
    c1 = chat_raw(layout, key, filler(1000, {}, seed=1701) + q, 1)
    per_line = (c1["prompt_tokens"] - c0["prompt_tokens"]) / 1000
    # 2. exact server boundary on a ~100K-token prompt (fresh seed, so the first request is a cold prefill)
    n = int((G17_BOUNDARY_TOKENS - c0["prompt_tokens"]) / per_line)
    big = filler(n, {}, seed=1702) + q
    probe = chat_raw(layout, key, big, 1, timeout=raw_timeout)
    p = probe["prompt_tokens"]
    fit = chat_raw(layout, key, big, ctx - CTX_SLACK - p, timeout=raw_timeout)
    over = chat_raw(layout, key, big, ctx - CTX_SLACK - p + 1, timeout=raw_timeout)
    shortens = g17_shortens_over_cap(layout.profile.data["strata"]["engine_version"])
    boundary = {"prompt_tokens": p, "cold_prefill_ms": probe["wall_ms"],
                "fit": {"max_tokens": ctx - CTX_SLACK - p, "status": fit["status"], "cached": fit["cached_tokens"]},
                "over": {"max_tokens": ctx - CTX_SLACK - p + 1, "status": over["status"],
                         "never_truncated_message": "never truncated" in (over["error"] or ""),
                         "expected": "shortened to the room left" if shortens else "refused",
                         "prompt_tokens": over["prompt_tokens"], "completion_tokens": over["completion_tokens"]}}
    if shortens:  # v0.2.0-beta+: answered with the cap cut to the room left; the prompt itself is never cut
        over_ok = (over["status"] == 200 and over["prompt_tokens"] == p
                   and (over["completion_tokens"] or 0) <= ctx - CTX_SLACK - p)
    else:
        over_ok = over["status"] == 400 and boundary["over"]["never_truncated_message"]
    # 3. OMP near-limit typed tool follow-up with the production configuration. Stock OMP fits each request's
    # max_tokens to the room it estimates is left, so the wire cap is sampled from /status, not assumed.
    version = ompcfg.omp_version(layout.profile)
    overhead = G17_OVERHEAD[max(key for key in G17_OVERHEAD if key <= version)]
    lines = int((target_first - overhead) / per_line)
    fa, fb = "ALPHA-" + secrets.token_hex(4).upper(), "OMEGA-" + secrets.token_hex(4).upper()
    corpus = filler(lines, {40: f"The first access code is {fa}.", lines - 12: f"The last access code is {fb}."},
                    seed=1703)
    ws = hostrun.git_fixture(layout.work / f"g17-{secrets.token_hex(3)}", {"corpus.txt": corpus})
    wire: list[tuple[int, int]] = []
    stop_sampling = threading.Event()

    def sample_wire() -> None:  # (prompt_tokens, max_tokens) of each request while it is being served
        while not stop_sampling.is_set():
            s = status_json(layout)
            if s.get("busy") and s.get("prompt_tokens") and s.get("max_tokens"):
                pair = (int(s["prompt_tokens"]), int(s["max_tokens"]))
                if pair not in wire:
                    wire.append(pair)
            stop_sampling.wait(0.1)

    sampler = threading.Thread(target=sample_wire, daemon=True)
    sampler.start()
    since = time.time()
    # stock OMP reads each `@file` MESSAGES argument as one path: the attachment must be its own argv element
    near = hostrun.run_omp(layout, "Using only the attached file, find the first access code and the last access "
                           "code. Then create answer.txt containing exactly those two codes on two lines, using your "
                           "write tool, and reply DONE.", cwd=ws, out_dir=ev, name="g17-near", extra=["@corpus.txt"],
                           max_time_s=near_timeout, key=key)
    stop_sampling.set()
    sampler.join(timeout=10)
    near_reqs = engine_requests(layout, key, since)
    answer = (ws / "answer.txt").read_text() if (ws / "answer.txt").exists() else ""
    sess = session_for(layout, ws)
    rows = assistant_usages(sess)
    compacted = sum(1 for e in (transcript.load(sess) if sess else []) if e.get("type") == "compaction")
    peak = max((r["prompt_tokens"] for r in near_reqs), default=0)
    # 4. OMP overflow with the production configuration: one attached prompt that cannot fit even the minimum
    # 1,024-token output cap stock OMP will request, so Strata must refuse it explicitly
    over_lines = int((ctx + 5_000 - overhead) / per_line)
    ws2 = hostrun.git_fixture(layout.work / f"g17o-{secrets.token_hex(3)}",
                              {"corpus.txt": filler(over_lines, {}, seed=1704)})
    since = time.time()
    t_over = hostrun.run_omp(layout, "Summarize the attached file in one sentence.", cwd=ws2, out_dir=ev,
                             name="g17-overflow", extra=["@corpus.txt"], max_time_s=900, key=key)
    over_reqs = engine_requests(layout, key, since)
    over_sess = session_for(layout, ws2)
    events_text = t_over.events_path.read_text(encoding="utf-8", errors="replace")
    ompcfg.install_profile_config(layout)
    result = {
        "context": ctx, "omp_max_tokens": max_out, "ctx_slack": CTX_SLACK,
        "tokens_per_filler_line": round(per_line, 3), "calibration_base_prompt_tokens": c0["prompt_tokens"],
        "boundary": boundary,
        "near_limit": {"engine_requests": near_reqs, "wire_prompt_and_max_tokens": wire,
                       "peak_prompt_tokens": peak,
                       "max_wire_prompt_plus_cap": max((p + m for p, m in wire), default=None),
                       "exit": near.exit_code, "facts_written": fa in answer and fb in answer,
                       "tool_follow_up": len(near_reqs) >= 2, "stops": [r["stop"] for r in rows],
                       "compactions": compacted, "wall_ms": near.wall_ms},
        "omp_overflow": {"exit": t_over.exit_code, "engine_requests_served": len(over_reqs),
                         "stops": [r["stop"] for r in assistant_usages(over_sess)],
                         "error_surfaced": "never truncated" in events_text or "exceeds the context" in events_text,
                         "wall_ms": t_over.wall_ms},
    }
    result["pass_observed"] = bool(
        fit["status"] == 200 and over_ok
        and near.exit_code == 0 and fa in answer and fb in answer and len(near_reqs) >= 2 and peak >= 100_000
        and wire and all(p + m + CTX_SLACK <= ctx for p, m in wire)
        and t_over.exit_code != 0 and not over_reqs and result["omp_overflow"]["error_surfaced"])
    return result


def g18(layout: Layout, key: str, ev: Path) -> dict:
    turn_timeout = dsv41.INVOCATION_TIMEOUT_S if dsv41.is_pinned(layout.profile.data) else 600
    final_timeout = dsv41.INVOCATION_TIMEOUT_S if dsv41.is_pinned(layout.profile.data) else 900
    v19 = ompcfg.omp_version(layout.profile) >= (19, 0, 0)
    threshold = forced_compaction(layout.profile)[0] if v19 else 12_000
    overrides = {"compaction": {"enabled": True, "thresholdTokens": threshold, "keepRecentTokens": 2_000}}
    if release_version(layout.profile.data["omp"]["version"]) >= (18, 8, 8):
        overrides["compaction"].pop("thresholdTokens")
        model = "strata-local/" + layout.profile.data["strata"]["model_name"]
        overrides["compaction"]["modelThresholds"] = {model: f"f{threshold}"}
    fact = "KEEP-" + secrets.token_hex(4).upper()
    files = {f"part{i}.txt": filler(150, {3: f"Section {i} marker."}, seed=180 + i) for i in range(1, 7)}
    files["calc.py"] = "def add(a, b):\n    return a - b\n"
    ws = hostrun.git_fixture(layout.work / f"g18-{secrets.token_hex(3)}", files)
    def turn(prompt, name, *, first=False, timeout=turn_timeout):
        run = hostrun.run_omp(layout, prompt, cwd=ws, out_dir=ev, name=name, max_time_s=timeout,
                              continue_session=not first, key=key, overrides=overrides)
        if v19:
            refuse_fixed_context_dead_end(run.events)
        return run

    runs = [turn(f"Remember this project code for later: {fact}. Reply with just OK.", "g18-t0", first=True)]
    for i in range(1, 7):
        # "all of", as in G18L: with stock 19.4's `path:-N` read selector, the RTX 5090 Coder model read only
        # `part<i>.txt:-5` for "Read part<i>.txt ...", so the session never reached the threshold (2026-12-05).
        runs.append(turn(f"Read all of part{i}.txt with your read tool and reply with its last line number only.",
                         f"g18-t{i}"))
    final = turn("Fix the bug in calc.py with your edit tool so that add returns the sum, then reply "
                 "with exactly `CODE: <the project code I asked you to remember>`.", "g18-final", timeout=final_timeout)
    sess = session_for(layout, ws)
    entries = transcript.load(sess) if sess else []
    compactions = [e for e in entries if e.get("type") == "compaction"]
    aux = [e for e in entries if e.get("type") == "model_usage" and e.get("purpose") != "discarded-turn"]
    fixed = "a + b" in (ws / "calc.py").read_text()
    s = transcript.summarize(sess) if sess else {}
    return {"threshold_tokens": threshold, "keep_recent_tokens": 2_000, "compactions": len(compactions),
            "compaction_tokens_before": [c.get("tokensBefore") for c in compactions],
            "auxiliary_calls": [{"provider": m.get("provider"), "model": m.get("model")} for m in aux],
            "providers": s.get("providers"), "tool_count": s.get("tool_count"),
            "calls_without_results": len(s.get("calls_without_results") or []),
            "turn_exits": [r.exit_code for r in runs],
            "final": {"exit": final.exit_code, "calc_fixed": fixed, "fact_retained": fact in final.final_text(),
                      "wall_ms": final.wall_ms},
            "pass_observed": bool(compactions and final.exit_code == 0 and fixed and fact in final.final_text()
                                  and s.get("providers") == ["strata-local"]
                                  and all(m.get("provider") == "strata-local" for m in aux)
                                  and all(r.exit_code == 0 for r in runs))}


def g18l(layout: Layout, key: str, ev: Path) -> dict:
    """Long-session compaction with the production configuration (the profile claims long sessions): a session
    grows through ordinary read-tool turns past stock OMP's default threshold, compacts, and must still finish
    a typed tool turn that needs a fact from before the compaction."""
    data = layout.profile.data
    window, version = omp_window(data), data["omp"]["version"]
    threshold = omp_compaction_threshold(window, omp_version=version)
    n_docs = g18l_doc_count(window, omp_version=version)
    lines, _ = g18l_doc_size(threshold)
    turn_timeout, final_timeout, _ = g18l_timeouts(data["omp"]["context_window"], threshold, n_docs)
    if dsv41.is_pinned(data):
        turn_timeout = final_timeout = dsv41.INVOCATION_TIMEOUT_S
    fact = "KEEP-" + secrets.token_hex(4).upper()
    files = {f"doc{i:02d}.txt": filler(lines, {5: f"Document {i} marker."}, seed=1800 + i, compact=lines == 560)
             for i in range(1, n_docs + 1)}
    files["calc.py"] = "def add(a, b):\n    return a - b\n"
    ws = hostrun.git_fixture(layout.work / f"g18l-{secrets.token_hex(3)}", files)
    since = time.time()
    runs = [hostrun.run_omp(layout, f"Remember this project code for later: {fact}. Reply with just OK.", cwd=ws,
                            out_dir=ev, name="g18l-t00", max_time_s=turn_timeout, key=key)]
    for i in range(1, n_docs + 1):
        runs.append(hostrun.run_omp(layout, f"Read all of doc{i:02d}.txt with your read tool and reply with its last "
                                    "line number only.", cwd=ws, out_dir=ev, name=f"g18l-t{i:02d}", max_time_s=turn_timeout,
                                    continue_session=True, key=key))
        sess = session_for(layout, ws)
        if sess and any(e.get("type") == "compaction" for e in transcript.load(sess)) and i >= 3:
            break  # compacted at the production threshold: the long-session transition happened
    final = hostrun.run_omp(layout, "Fix the bug in calc.py with your edit tool so that add returns the sum, then reply "
                            "with exactly `CODE: <the project code I asked you to remember>`.", cwd=ws, out_dir=ev,
                            name="g18l-final", max_time_s=final_timeout, continue_session=True, key=key)
    reqs = engine_requests(layout, key, since)
    sess = session_for(layout, ws)
    entries = transcript.load(sess) if sess else []
    compactions = [e for e in entries if e.get("type") == "compaction"]
    fixed = "a + b" in (ws / "calc.py").read_text()
    s = transcript.summarize(sess) if sess else {}
    return {"configuration": "production (no overrides)", "doc_turns": len(runs) - 1,
            "compactions": len(compactions),
            "compaction_tokens_before": [c.get("tokensBefore") for c in compactions],
            "compaction_tokens_after": [c.get("tokensAfter") for c in compactions],
            "peak_engine_prompt_tokens": max((r["prompt_tokens"] for r in reqs), default=None),
            "engine_request_finishes": sorted({r["finish"] for r in reqs}),
            "providers": s.get("providers"), "tool_count": s.get("tool_count"),
            "calls_without_results": len(s.get("calls_without_results") or []),
            "turn_exits": [r.exit_code for r in runs],
            "final": {"exit": final.exit_code, "calc_fixed": fixed, "fact_retained": fact in final.final_text(),
                      "wall_ms": final.wall_ms},
            "pass_observed": bool(compactions and final.exit_code == 0 and fixed and fact in final.final_text()
                                  and s.get("providers") == ["strata-local"]
                                  and all(r.exit_code == 0 for r in runs)
                                  and min(c.get("tokensBefore") or 0 for c in compactions) > 100_000)}


def kept_conversation(layout: Layout, key: str) -> dict:
    """A, then B, then A's follow-up, on raw prompts that each open with their own ~20K-token text, so B shares only a
    few template tokens with A. A profile that keeps conversations (stock's conversation cache, or a batch slot that
    holds one) serves A's follow-up from A's kept state: the engine reuses all of A's first prompt instead of reading
    it again. OMP prompts cannot show this: every OMP conversation opens with the same ~7.3K-token system prompt, so a
    follow-up re-reads only its own few hundred tokens either way."""
    q = "\n\nReply with the single word OK."
    a_text = f"Conversation {secrets.token_hex(4)}.\n" + filler(900, {}, seed=1901) + q
    b_text = f"Conversation {secrets.token_hex(4)}.\n" + filler(900, {}, seed=1902) + q
    a1 = chat_raw(layout, key, [{"role": "user", "content": a_text}], 16)
    b1 = chat_raw(layout, key, [{"role": "user", "content": b_text}], 16)
    a2 = chat_raw(layout, key, [{"role": "user", "content": a_text}, {"role": "assistant", "content": a1["text"]},
                                {"role": "user", "content": "Reply with the single word DONE."}], 16)
    _, metrics = http("GET", base(layout) + "/metrics", key=key, timeout=10)
    cache = metrics.get("conversation_cache") if isinstance(metrics, dict) else None
    turns = {name: {k: r[k] for k in ("status", "prompt_tokens", "cached_tokens", "wall_ms")}
             for name, r in (("a1", a1), ("b1", b1), ("a2", a2))}
    return {"turns": turns, "conversation_cache": cache,
            "a2_reused_a1": bool(a1["prompt_tokens"] and all(r["status"] == 200 for r in (a1, b1, a2))
                                 and (a2["cached_tokens"] or 0) >= 0.98 * a1["prompt_tokens"])}


def start_cache(layout: Layout, run: dict) -> dict | None:
    if (release_version(layout.profile.data["strata"]["engine_version"]) < (0, 1, 69)
            or dsv41.is_pinned(layout.profile.data) or qwen4.is_pinned(layout.profile.data)):
        return None
    cache = (run.get("stock_start") or {}).get("conversation_cache") or {}
    source, mib = cache.get("source"), cache.get("mib")
    if not (source == "engine" and mib is None or type(mib) is int and
            (source == "auto" and mib > 0 or source == "profile" and mib >= 0)):
        raise RuntimeError("missing or invalid stock start conversation cache fact")
    return {"source": source, "mib": mib}


def conversation_claim(layout: Layout, key: str) -> tuple[bool, dict | None]:
    """Whether this start keeps conversations: the profile's claim, or the stock Qwen3.8 automatic cache claim.

    For an automatically sized engine cache, only explicit evidence that it was left off withdraws the claim.
    Qwen4 slots do not claim to keep A across sequential A/B/A: a lone request always uses slot 0.
    """
    profile = layout.profile
    if profile.stock_start_defaults:
        cache = start_cache(layout, json.loads(layout.run_record.read_text()))
        if cache["source"] != "engine" or ompcfg.inflight_limit(profile) > 1:
            return bool(cache["mib"] or ompcfg.inflight_limit(profile) > 1), cache
        _, metrics = http("GET", base(layout) + "/metrics", key=key, timeout=10)
        enabled = (metrics.get("conversation_cache") or {}).get("enabled") if isinstance(metrics, dict) else None
        return enabled is not False, {**cache, "enabled": enabled}
    keeps = profile.keeps_conversations
    if keeps or not profile.parks_automatically:
        return keeps, None
    _, metrics = http("GET", base(layout) + "/metrics", key=key, timeout=10)
    cache = metrics.get("conversation_cache") if isinstance(metrics, dict) else None
    return not (isinstance(cache, dict) and cache.get("enabled") is False), cache


def g19(layout: Layout, key: str, ev: Path, *, watch=None) -> dict:
    from omp_strata.rpc import RpcOmp

    slots = ompcfg.inflight_limit(layout.profile)
    keeps, automatic = conversation_claim(layout, key)
    wa, na = nonce_fixture(layout, "g19a")
    wb, nb = nonce_fixture(layout, "g19b")
    if slots > 1:  # both first turns at once: two OMP processes in two batch slots
        with ThreadPoolExecutor(2) as pool:
            fa = pool.submit(hostrun.run_omp, layout, SEED, cwd=wa, out_dir=ev, name="a1", key=key)
            fb = pool.submit(hostrun.run_omp, layout, SEED, cwd=wb, out_dir=ev, name="b1", key=key)
            a1, b1 = fa.result(), fb.result()
    else:
        a1 = hostrun.run_omp(layout, SEED, cwd=wa, out_dir=ev, name="a1", key=key)
        b1 = hostrun.run_omp(layout, SEED, cwd=wb, out_dir=ev, name="b1", key=key)
    (wa / "NONCE.txt").write_text("ROTATED-A\n")
    (wb / "NONCE.txt").write_text("ROTATED-B\n")
    a2 = hostrun.run_omp(layout, RECALL, cwd=wa, out_dir=ev, name="a2", continue_session=True, key=key)
    b2 = hostrun.run_omp(layout, RECALL, cwd=wb, out_dir=ev, name="b2", continue_session=True, key=key)
    sa = session_for(layout, wa)
    a3 = hostrun.run_omp(layout, RECALL, cwd=wa, out_dir=ev, name="a3-resume", extra=["--resume", str(sa)],
                         key=key) if sa else None
    # branch canary: a fact added after the branch point must not exist on the branch
    wc, nc = nonce_fixture(layout, "g19c")
    codeword = "CW-" + secrets.token_hex(4).upper()
    omp = RpcOmp(layout, cwd=wc, stderr_path=ev / "g19c.stderr.txt", key=key)
    try:
        c1 = omp.prompt(SEED, timeout=600)
        c2 = omp.prompt(f"Remember this codeword: {codeword}. Reply with just OK.", timeout=600)
        original = omp.state()
        point = next((m for m in omp.branch_points() if codeword in (m.get("text") or "")), None)
        branched = omp.branch(point["entryId"]) if point else {}
        branch_state = omp.state()
        c3 = omp.prompt("Do not call any tools. Reply with exactly `NONCE: <the NONCE.txt contents you read>; "
                        "CODEWORD: <the codeword I gave you, or NONE if I never gave one>`.", timeout=600)
    finally:
        close_rpc_client(omp, layout, watch)
    orig_text = Path(original["session_file"]).read_text(encoding="utf-8") if original.get("session_file") else ""
    ta, tb, tc = a2.final_text(), b2.final_text(), c3["answer"]
    a3t = a3.final_text() if a3 else ""
    result: dict = {
        "interleave": {"a2_correct": na in ta and nb not in ta, "b2_correct": nb in tb and na not in tb,
                       "a3_resume_correct": na in a3t and nb not in a3t, "first_turns_concurrent": slots > 1,
                       "exits": [a1.exit_code, b1.exit_code, a2.exit_code, b2.exit_code, a3.exit_code if a3 else None],
                       "per_request_a": assistant_usages(session_for(layout, wa)),
                       "per_request_b": assistant_usages(session_for(layout, wb))},
        "branch": {"seed_ok": nc in c1["answer"], "codeword_turn_stop": public_engine_error(c2["stop"]) if c2["stop"] else c2["stop"],
                   "branch_point_found": bool(point),
                   "branched": bool(branched) and not branched.get("cancelled"),
                   "new_session_file": branch_state.get("session_file") != original.get("session_file"),
                   "branch_has_nonce": nc in tc, "branch_lacks_codeword": codeword not in tc,
                   "original_keeps_codeword": codeword in orig_text},
        # Run only when this start keeps conversations (None: not claimed, not run); conversation_claim decides.
        "automatic_conversation_cache": automatic,
        "kept_conversation": kept_conversation(layout, key) if keeps else None,
    }
    i, br, kept = result["interleave"], result["branch"], result["kept_conversation"]
    result["pass_observed"] = bool(i["a2_correct"] and i["b2_correct"] and i["a3_resume_correct"]
                                   and (kept is None or kept["a2_reused_a1"])
                                   and all(x == 0 for x in i["exits"]) and br["seed_ok"] and br["branched"]
                                   and br["branch_has_nonce"] and br["branch_lacks_codeword"]
                                   and br["original_keeps_codeword"])
    return result


def host_state(layout: Layout, since: float, since_source: str) -> dict:
    """Unrelated host state the integration must leave alone (derived facts only).

    `since` is the moment this integration's activity began: the requalify run's start, or the root's creation for a
    standalone G20. A shared host's other tenants may use the user's default ~/.omp between our exclusive holds (seen
    on the pair host 2026-11-03: stock OMP logs written there between holds), so the root's creation is only the
    baseline when no run start is known."""
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    appdata = Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming")
    omp_dir = home / ".omp"
    newest = 0.0
    if omp_dir.is_dir():
        for p in omp_dir.rglob("*"):
            try:
                newest = max(newest, p.stat().st_mtime)
            except OSError:
                pass
    tasks = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Get-ScheduledTask | Where-Object TaskName -like 'OMP-*' | "
                            "ForEach-Object { $_.TaskName + '=' + $_.State }"],
                           capture_output=True, text=True, stdin=DEVNULL, timeout=120).stdout.split()
    # Ready, Queued and Running are one enabled task between its own triggers (an owner's supervisor ran mid-G20 on
    # 2026-10-23); only its presence and Disabled/enabled setting are the host's configuration.
    settings = sorted(name + ("=Disabled" if state == "Disabled" else "=Enabled")
                      for name, _, state in (task.partition("=") for task in tasks))
    return {"stock_strata_appdata_absent": not (appdata / "Strata").exists(),
            "user_omp_dir_untouched_since_baseline": newest < since,
            "user_omp_baseline": {"utc": datetime.fromtimestamp(since, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                  "source": since_source},
            "scheduled_task_states": settings}


def g20(layout: Layout, key: str, ev: Path, tool: list[str], since: float | None = None) -> dict:
    baseline = (since, "requalify run start") if since is not None else (layout.root.stat().st_ctime, "root created")
    before_state = host_state(layout, *baseline)
    before = lifecycle.status(layout)
    tree_before = server_tree(layout)
    multi = layout.profile.multi_gpu
    owned_before = {p.pid for p in tree_before}
    cards_before = lifecycle.card_observations(layout.profile, owned_pids=owned_before) if multi else None
    s1 = lifecycle.stop(layout, log=lambda _m: None)
    after_stop = lifecycle.status(layout)
    leftovers = [Path(p.exe).name for p in tree_before if procs.matches(p.as_dict()) is not None]
    srv = layout.profile.data["server"]
    port_free = not lifecycle.port_in_use(srv["listen_host"], srv["port"])
    cards_stopped = lifecycle.card_observations(layout.profile, owned_pids=owned_before) if multi else None
    gpu_after_stop = {} if multi else lifecycle.gpu_facts(layout.profile.data["host"]["gpu_index"])
    s2 = lifecycle.stop(layout, log=lambda _m: None)
    t0 = time.monotonic()
    started = lifecycle.start(layout, tool_argv=tool, log=lambda _m: None)
    wall = round(time.monotonic() - t0, 1)
    healthy = lifecycle.status(layout)
    refused = None
    try:
        lifecycle.start(layout, tool_argv=tool, log=lambda _m: None)
    except lifecycle.LifecycleError as exc:
        refused = str(exc)[:120]
    ws, nonce = nonce_fixture(layout, "g20")
    with watch_slot(layout) as watch:
        smoke = hostrun.run_omp(layout, SEED, cwd=ws, out_dir=ev, name="g20-smoke", max_time_s=600, key=key)
        daemon = daemon_exit_evidence(layout, watch)
    cards_restarted = lifecycle.card_observations(layout.profile, owned_pids={p.pid for p in server_tree(layout)}) if multi else None
    after_state = host_state(layout, *baseline)
    result = {**daemon, "before": before["state"], "stopped": s1.get("stopped"), "after_stop": after_stop["state"],
            "orphans_after_stop": leftovers, "port_released": port_free,
            "gpu_after_stop": {"memory_used_mib": gpu_after_stop.get("memory_used_mib"),
                               "compute_apps": gpu_after_stop.get("compute_apps")},
            "repeat_stop": s2.get("state"), "restart": {"ready_s": started.get("ready_s"), "wall_s": wall,
                                                       "engine_found": started.get("engine_found")},
            "after_restart": healthy["state"], "second_start_refused": refused,
            "smoke_after_restart": {"exit": smoke.exit_code, "has_nonce": nonce in smoke.final_text()},
            "host_state_before": before_state, "host_state_after": after_state,
            "pass_observed": bool(before["state"] == "healthy" and after_stop["state"] == "stopped" and not leftovers
                                  and port_free and s2.get("state") == "stopped" and healthy["state"] == "healthy"
                                  and refused and smoke.exit_code == 0 and nonce in smoke.final_text()
                                  and before_state == after_state and after_state["stock_strata_appdata_absent"]
                                  and after_state["user_omp_dir_untouched_since_baseline"])}
    if multi:
        result.pop("gpu_after_stop")
        record = g20_gpu_record(layout, cards_before, cards_stopped, cards_restarted)
        result["gpu_qualification"] = record
        result["pass_observed"] = result["pass_observed"] and record["complete"]
    return result


def g21_gpu_record(layout: Layout, results: list[dict]) -> dict:
    """Aggregate only this installed identity's indexed samples; failures and missing ticks remain visible."""
    runtime = json.loads(layout.install_record.read_text())["runtime_identity_sha256"]
    matching = [row for row in results if row.get("profile_fingerprint") == layout.profile.fingerprint
                and row.get("runtime_identity_sha256") == runtime
                and row.get("profile_id", layout.profile.id) == layout.profile.id]
    observed = {row["gpu_index"]: row for row in lifecycle.card_observations(
        layout.profile, owned_pids={p.pid for p in server_tree(layout)})}
    cards, missing, sums, ram = [], [], [], []
    for required in layout.profile.gpu_requirements:
        index = required["gpu_index"]
        card = _card_identity(required, observed.get(index, {}), missing)
        peaks, samples, unavailable = [], 0, 0
        for result in matching:
            resources = result.get("resources") or {}
            rows = [row for row in resources.get("gpus", []) if row.get("gpu_index") == index]
            row = rows[0] if len(rows) == 1 else {}
            ticks = result.get("resource_samples")
            valid = (row.get("pci_bus_id") == required["pci_bus_id"] and _count(row.get("samples"))
                     and row["samples"] > 0 and _count(row.get("unavailable_samples"))
                     and _count(row.get("peak_gpu_used_mib")) and _count(ticks)
                     and row["samples"] + row["unavailable_samples"] == ticks)
            if valid:
                peaks.append(row["peak_gpu_used_mib"])
                samples += row["samples"]
                unavailable += row["unavailable_samples"]
            else:
                unavailable += max(1, ticks) if _count(ticks) else 1
            if not valid or row.get("unavailable_samples") != 0:
                missing.append(f"gpu.{index}.samples")
        card.update(peak_used_mib=max(peaks) if peaks else None, samples=samples, unavailable_samples=unavailable)
        if not samples:
            missing.append(f"gpu.{index}.samples")
        cards.append(card)
    for result in matching:
        resources = result.get("resources") or {}
        if resources.get("complete") is not True or resources.get("missing"):
            missing.append("sampling_incomplete")
        if _count(resources.get("gpu_used_mib_sum_peak")):
            sums.append(resources["gpu_used_mib_sum_peak"])
        else:
            missing.append("gpu_sum_peak")
        if _count(resources.get("min_available_ram_bytes")):
            ram.append(resources["min_available_ram_bytes"] / 1024**2)
        else:
            missing.append("available_ram")
    if not matching:
        missing.append("matching_resources")
    return _gpu_record(layout, "G21", cards, missing, gpu_used_mib_sum_peak=max(sums) if sums else None,
                       min_available_ram_mib=min(ram) if ram else None)


def g21(layout: Layout, key: str, ev: Path) -> dict:
    def size(p: Path) -> int:
        if p.is_file():
            return p.stat().st_size
        total = 0
        for f in p.rglob("*"):
            try:
                if f.is_file() and not f.is_symlink():
                    total += f.stat().st_size
            except OSError:
                pass
        return total

    disk = {d.name: size(d) for d in sorted(layout.root.iterdir()) if d.name not in ("evidence",)}
    results, raw_results = [], []
    multi = layout.profile.multi_gpu
    unavailable_results = False
    for f in sorted((layout.root / "evidence").glob("*/result.json")):
        try:
            r = json.loads(f.read_text())
            if multi and not isinstance(r, dict):
                raise ValueError("result JSON must be an object")
        except (ValueError, OSError) as exc:
            if not multi and isinstance(exc, OSError):
                raise  # retain the single-card gate's existing unreadable-file behavior
            unavailable_results = multi
            continue
        raw_results.append(r)
        results.append({"gate": r.get("gate"), "pass_observed": r.get("pass_observed"),
                        "error": bool(r.get("error")), "peak_gpu_used_mib": (r.get("resources") or {}).get("gpu_used_mib"),
                        "min_available_ram_bytes": (r.get("resources") or {}).get("min_available_ram_bytes")})
    logs = sorted(layout.logs.glob("server-*.log"))
    text = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in logs)
    engine_events = {  # stock serve/server.py messages; induced kills (G15) are included and named in the receipt
        "stopped_mid_request": text.count("the engine stopped unexpectedly"),
        "found_dead_and_restarted": text.count("the engine had stopped"),
        "engine_error_lines": text.count("the engine reported an error"),
        "requests_ended_error": text.count("(error, cancel="),
        "requests_ended_disconnect": text.count("(disconnect, cancel="),
    }
    run = json.loads(layout.run_record.read_text()) if layout.run_record.exists() else {}
    cache = start_cache(layout, run)
    if cache is not None:
        engine_events["crash_loop_stops"] = len(CRASH_LOOP.findall(text))
    result = {"disk_bytes": disk, "disk_total_bytes": sum(disk.values()), "server_tree_memory": tree_memory(layout),
            "current_ready_s": run.get("ready_s"), "gate_results": results, "server_logs": len(logs),
            "engine_events": engine_events, "pass_observed": None}
    if cache is not None:
        result["conversation_cache"] = cache
    if multi:
        result["gpu_qualification"] = g21_gpu_record(layout, raw_results)
        if unavailable_results:
            result["gpu_qualification"]["complete"] = False
            result["gpu_qualification"]["missing"] = sorted(
                {*result["gpu_qualification"]["missing"], "result_unavailable"})
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gate", choices=["g10", "g12", "g13", "g14", "g14q", "g15", "g16", "g17", "g18", "g18l", "g19",
                                     "g20", "g21"])
    ap.add_argument("--profile", required=True)
    ap.add_argument("--root")
    ap.add_argument("--deep", action="store_true", help="g10: rehash every pinned artifact")
    ap.add_argument("--runs", nargs="*", default=[], help="g12: tracer run ids")
    ap.add_argument("--since", type=float, help="g20: epoch seconds when this requalify run began (default: the "
                                                "root's creation)")
    a = ap.parse_args()
    layout = Layout(root=Path(a.root).resolve() if a.root else default_root().resolve(), profile=load(Path(a.profile)))
    crash_check = (a.gate in {"g15", "g16", "g21"} and
                   release_version(layout.profile.data["strata"]["engine_version"]) >= (0, 1, 69))
    # G16 replaces the server; preserve the first generation as well as the current one for its interval.
    initial_log = interval = None
    key = None if crash_check else lifecycle.ensure_healthy(layout)
    run_id = hostrun.new_run_id(a.gate)
    ev = hostrun.evidence_dir(layout, run_id)
    tool = lifecycle.tool_argv()
    t0 = time.monotonic()
    result: dict = {}
    with Sampler(layout.profile) as sampler:
        try:
            if crash_check:
                initial_log = server_generation(layout)
                if initial_log:
                    interval = initial_log[0], initial_log[0].stat().st_size
                key = lifecycle.ensure_healthy(layout)
            if a.gate == "g10":
                result = g10(layout, key, ev, a.deep)
            elif a.gate == "g12":
                result = g12(layout, key, ev, a.runs)
            elif a.gate == "g20":
                result = g20(layout, key, ev, tool, since=a.since)
            elif a.gate in {"g15", "g16", "g17", "g18", "g18l", "g19"}:
                with watch_slot(layout) as watch:
                    if a.gate == "g16":
                        result = g16(layout, key, ev, tool)
                    elif a.gate in {"g15", "g19"}:
                        result = globals()[a.gate](layout, key, ev, watch=watch)
                    else:
                        result = globals()[a.gate](layout, key, ev)
                    result.update(daemon_exit_evidence(layout, watch))
            else:
                result = globals()[a.gate](layout, key, ev)
        except Exception as exc:  # noqa: BLE001 - a crashed probe is a recorded failure, never a silent pass
            message = f"{type(exc).__name__}: {exc}"
            exported = public_engine_error(message)
            result = {"error": exported[:600], "pass_observed": False}
            if message == exported:
                result["traceback_tail"] = traceback.format_exc()[-1500:]
        if crash_check:
            try:
                current_log = server_generation(layout)
                logs = {interval}
                if current_log != initial_log or a.gate == "g21" or key is None:
                    logs.add(current_log)
                if any(generation_contains(log, CRASH_LOOP) for log in logs):
                    result.update(error="stock crash-loop stop", pass_observed=False)
                    result.pop("traceback_tail", None)
            except (OSError, ValueError, KeyError, RuntimeError):
                result.update(error="server generation log unavailable", pass_observed=False)
    resources, samples = sampler.snapshot()
    result.update({"run_id": run_id, "gate": a.gate.upper(), "utc": hostrun.utc_now(),
                   "wall_s": round(time.monotonic() - t0, 1), "resources": resources,
                   "resource_samples": samples, "server_tree_memory_end": tree_memory(layout),
                   "profile_fingerprint": layout.profile.fingerprint,
                   "runtime_identity_sha256": json.loads(layout.install_record.read_text())["runtime_identity_sha256"]})
    hostrun.write_raw(ev, "result.json", result)
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
