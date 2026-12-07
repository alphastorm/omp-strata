#!/usr/bin/env python3
"""Compare profile variants on their own GPU host; never starts or changes the server.

  python scripts/perf_probe.py --profile profiles/<id>.json --root <integration-root>
  python scripts/perf_probe.py --profile profiles/<id>.json --root <integration-root> \
      --depths 0,8K,32K,64K,100K --warm-depth 32K --max-tokens 512 --timeout 600
  python scripts/perf_probe.py --profile profiles/<id>.json --root <integration-root> \
      --capacity-ladder --warm-depth 32K --max-tokens 512 --timeout 3600
  python scripts/perf_probe.py --profile profiles/<id>.json --root <integration-root> \
      --concurrency 1,2,4 --concurrency-depths 8K,32K --slot-probe

K means 1024 tokens. Depth is the target total rendered input (0 means the minimal
instruction). The authenticated count_tokens endpoint counts the same single-user,
thinking-disabled template without warming inference. Inputs are capped at window
minus output allowance minus Strata's 8-token slack. Actual usage is authoritative.
Each cold-prefix input starts with an independent nonce; the warm repeat deliberately
reuses one exact input immediately. This is live prefix reuse, NOT process-cold or
restart restoration. Even unique inputs share the unavoidable chat-template tokens.
--capacity-ladder adds 200K/400K/800K where they fit and the loaded profile's full
input budget. It measures capacity with the requested output reserve; it does not
replace G17/G18L's OMP compaction and full-output-budget acceptance.
Only capacity-ladder inputs above 512K can use a --timeout above 3600 seconds;
each such input adds its own 400 tok/s cold-read budget to that cap.

--concurrency adds one simultaneous unique-prefix batch per depth and level.
Its aggregate rate uses the window from first dispatch to last valid SSE end.
--slot-probe uses the server's slots to measure an A turn, slot pressure, an A
follow-up alone, another A turn with a peer, and a final A turn alone. Its
cached-token counts are observations, not a requirement that a prefix survived.

TTFT is dispatch to first content OR reasoning delta, excluding comments/empty deltas.
Client delta gaps are reported as inter-output-event p50/p95; they are NOT token
latencies (MTP and UTF-8/parser buffering can batch tokens). True inter-token latency
is unavailable. Prefill/decode rates use server timings only, never client wall time.
In Strata v0.2.12+, these sum yielded prefill legs and include slot-admission DONE
time in decode; unknown or draining admission legs stay unavailable, not zero.
MTP acceptance uses /metrics totals deltas; an exclusive idle server is required.
Queue wait is a /status queued>0 polling interval, with lower/upper bounds, excluding
unobserved transport time. It is not TTFT minus server prefill. Two requests must
complete and queuing must be observed, otherwise the run fails rather than inventing
an exact wait. Increase --max-tokens if the first request finishes before polling.

One JSON record goes to stdout and <root>/evidence/perf-<id>/result.json; a short table
goes to stderr. No prompts, responses, keys or raw endpoint bodies are retained.
Exit 1: protocol/identity failure; 124: bounded request timeout; 2: invalid arguments.
No GPU qualification gate or release ledger is changed by this exploratory probe.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import http.client
import json
import math
import secrets
import socket
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from omp_strata import dsv41, lifecycle, qwen4, qwen4_gguf
from omp_strata.common import atomic_write_json, utc_now
from omp_strata.layout import Layout
from omp_strata.profile import load
from scripts.realhost_gates import cold_prefill_budget

INSTRUCTION = "Write a complete Python thread-safe LRU cache with TTL, statistics and unit tests. Output code only."
REQUEST_CAP_S = 3600
SLOT_PROBE_DEPTH = 32 * 1024


class ProtocolError(RuntimeError):
    pass


class SlotLimitError(ValueError):
    def __init__(self, mode, requested, slots):
        super().__init__(f"{mode} needs {requested} simultaneous requests; /props total_slots is {slots}")


@dataclass
class StreamObservation:
    sent_at: float = 0
    ended_at: float = 0
    text: list[str] | None = None  # held only while building the next conversation turn, never emitted


def metric(name, value, unit, boundary, method):
    return dict(name=name, value=value, unit=unit, boundary=boundary,
                method=method if value is not None else "unavailable")


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def percentile(values, fraction):
    if not values:
        return None
    values = sorted(values)
    index = (len(values) - 1) * fraction
    lo, hi = math.floor(index), math.ceil(index)
    return values[lo] + (values[hi] - values[lo]) * (index - lo)


class Client:
    def __init__(self, base, key, model, timeout):
        url = urlsplit(base)
        if (url.scheme != "http" or url.hostname not in ("127.0.0.1", "::1") or url.path
                or url.username or url.password or url.query or url.fragment):
            raise ProtocolError("only the profile's loopback HTTP server is permitted")
        self.host, self.port = url.hostname, url.port
        self.key, self.model, self.timeout = key, model, timeout
        self.effort = "none"

    def request(self, path, body=None, stream=False, *, observe=None):
        """A timer interrupts even trickling responses: timeout is total, not inactivity."""
        connection = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)
        expired = threading.Event()
        active_socket = None

        def abort():
            expired.set()
            sock = active_socket or connection.sock
            if sock is not None:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        timer = threading.Timer(self.timeout, abort)
        timer.daemon = True
        started = time.monotonic()
        timer.start()
        try:
            payload = json.dumps(body).encode() if body is not None else None
            if observe is not None:
                started = observe.sent_at = time.monotonic()
            connection.request("POST" if body is not None else "GET", path, payload,
                               {"Authorization": "Bearer " + self.key, "Content-Type": "application/json"})
            active_socket = connection.sock
            response = connection.getresponse()
            if response.status != 200:
                raise ProtocolError(f"HTTP {response.status} on {path}")
            if stream:
                if response.getheader("Content-Type", "").split(";")[0] != "text/event-stream":
                    raise ProtocolError("chat response is not SSE")
                result = self.consume(response, started, observe=observe)
            else:
                raw = response.read(8 * 1024 * 1024 + 1)
                if len(raw) > 8 * 1024 * 1024:
                    raise ProtocolError("oversized JSON response")
                result = json.loads(raw)
                if not isinstance(result, dict) or "error" in result:
                    raise ProtocolError("invalid JSON response")
            if expired.is_set():
                raise TimeoutError
            return result
        except (OSError, http.client.HTTPException, ValueError, ProtocolError) as exc:
            if expired.is_set() or isinstance(exc, (TimeoutError, socket.timeout)):
                raise TimeoutError("request deadline exceeded") from None
            raise ProtocolError("invalid or interrupted HTTP response") from None
        finally:
            timer.cancel()
            connection.close()

    def consume(self, response, started, *, observe=None):
        times, first_event, first_reasoning, first_text = [], None, None, None
        usage, timings, finish, data = None, {}, None, []
        while True:
            raw = response.readline(1024 * 1024 + 1)
            if not raw or len(raw) > 1024 * 1024:
                raise ProtocolError("SSE ended without a valid final response")
            line = raw.decode("utf-8").rstrip("\r\n")
            if line.startswith(":"):
                continue
            if line.startswith("data:"):
                data.append(line[5:].lstrip(" "))
                continue
            if line or not data:
                continue
            payload, data = "\n".join(data), []
            clock = time.monotonic()
            now = (clock - started) * 1000
            if payload == "[DONE]":
                if finish not in ("stop", "length") or usage is None or not times:
                    raise ProtocolError("missing content, finish reason or usage")
                if observe is not None:
                    observe.ended_at = clock
                break
            event = json.loads(payload)
            if not isinstance(event, dict) or "error" in event:
                raise ProtocolError("invalid SSE event")
            if first_event is None:
                first_event = now
            choices = event.get("choices")
            if not isinstance(choices, list) or len(choices) > 1:
                raise ProtocolError("invalid SSE choices")
            for choice in choices:
                if not isinstance(choice, dict) or not isinstance(choice.get("delta"), dict):
                    raise ProtocolError("invalid SSE delta")
                delta = choice["delta"]
                for key in ("content", "reasoning_content"):
                    if delta.get(key) is not None and not isinstance(delta[key], str):
                        raise ProtocolError("invalid text delta")
                if delta.get("tool_calls"):
                    raise ProtocolError("unexpected tool call")
                if delta.get("content") or delta.get("reasoning_content"):
                    times.append(now)
                if delta.get("content"):
                    if first_text is None:
                        first_text = now
                    if observe is not None and observe.text is not None:
                        observe.text.append(delta["content"])
                if delta.get("reasoning_content") and first_reasoning is None:
                    first_reasoning = now
                if choice.get("finish_reason") is not None:
                    finish = choice["finish_reason"]
            if event.get("usage") is not None:
                usage = event["usage"]
                if not isinstance(usage, dict) or any(not number(usage.get(k)) for k in ("prompt_tokens", "completion_tokens")):
                    raise ProtocolError("invalid usage")
            if event.get("timings") is not None:
                timings = event["timings"]
                if not isinstance(timings, dict):
                    raise ProtocolError("invalid timings")
        gaps = [b - a for a, b in zip(times, times[1:])]
        metrics = [metric(name, value, "ms", boundary, "monotonic_wall_clock") for name, value, boundary in (
            ("request_wall_ms", now, "dispatch to valid final SSE response"),
            ("ttft_ms", times[0], "dispatch to first nonempty content or reasoning delta"),
            ("first_event_ms", first_event, "dispatch to first JSON SSE event, excluding comments"),
            ("first_reasoning_ms", first_reasoning, "dispatch to first nonempty reasoning delta"),
            ("first_visible_text_ms", first_text, "dispatch to first nonempty content delta"))]
        for p in (50, 95):
            metrics.append(metric(f"inter_output_event_latency_p{p}_ms", percentile(gaps, p / 100), "ms",
                                  "gaps between content/reasoning SSE events; not individual tokens", "calculated"))
            metrics.append(metric(f"inter_token_latency_p{p}_ms", None, "ms",
                                  "individual engine token timestamps are not exposed", "unavailable"))
        for name, count, duration in (("prefill_tokens_s", "prompt_n", "prompt_ms"),
                                       ("decode_tokens_s", "predicted_n", "predicted_ms")):
            n, ms = timings.get(count), timings.get(duration)
            if n is not None and not number(n) or ms is not None and not number(ms):
                raise ProtocolError("invalid server timing")
            accounting = ("v0.2.12+: summed yielded prefill legs" if duration == "prompt_ms" else
                          "v0.2.12+: decode includes slot-admission DONE time; draining legs unavailable")
            metrics.append(metric(name, n * 1000 / ms if number(n) and number(ms) and ms > 0 else None,
                                  "tokens/s", f"server timings {count} / {duration}; {accounting}; excludes client wall time",
                                  "calculated"))
            metrics.append(metric(duration, ms, "ms", "server-reported timing; " + accounting, "server_reported"))
        details = usage.get("prompt_tokens_details") or {}
        if not isinstance(details, dict):
            raise ProtocolError("invalid token details")
        cached = details.get("cached_tokens")
        if cached is not None and not number(cached):
            raise ProtocolError("invalid cached token count")
        for name, value in (("prompt_tokens", usage["prompt_tokens"]), ("completion_tokens", usage["completion_tokens"]),
                            ("cached_tokens", cached)):
            metrics.append(metric(name, value, "tokens", "server response usage", "server_reported"))
        if observe is not None:
            n = usage["completion_tokens"]
            metrics.append(metric("tpot_ms", (now - times[0]) / (n - 1) if n > 1 else None, "ms/token",
                                  "(final SSE response - first output delta) / (completion tokens - 1); client mean",
                                  "calculated"))
        return {"finish_reason": finish, "complete": True, "metrics": metrics}

    def count(self, text):
        result = self.request("/v1/messages/count_tokens", {"model": self.model,
                              "messages": [{"role": "user", "content": text}], "thinking": {"type": "disabled"}})
        count = result.get("input_tokens")
        if type(count) is not int or count <= 0:
            raise ProtocolError("invalid token count")
        return count

    def chat(self, text, max_tokens, *, observe=None):
        messages = [{"role": "user", "content": text}] if isinstance(text, str) else text
        return self.request("/v1/chat/completions", {"model": self.model, "stream": True,
                            "stream_options": {"include_usage": True}, "temperature": 0,
                            "reasoning_effort": self.effort, "max_tokens": max_tokens,
                            "messages": messages}, stream=True, observe=observe)


def value(row, name):
    return next(m["value"] for m in row["metrics"] if m["name"] == name)


def prompt_for(client, depth, budget, *, instruction=INSTRUCTION):
    # Nonce is the first user bytes, before any shared instruction or filler.
    head = secrets.token_hex(16) + "\n"
    tail = "\n" + instruction
    base = client.count(head + tail)
    if base > budget:
        raise ProtocolError("output allowance leaves no room for the minimal prompt")
    target = min(max(base, depth), budget)
    lo, hi = 0, target
    # Repeated simple words provide bounded, deterministic filler; never estimate tokens from bytes.
    best, tokens = head + tail, base
    while lo <= hi:
        mid = (lo + hi) // 2
        text = head + " datum" * mid + tail
        count = client.count(text)
        if count <= target:
            best, tokens, lo = text, count, mid + 1
        else:
            hi = mid - 1
    return best, tokens, target


def request_total_delta(before, after, expected):
    old, new = before.get("totals"), after.get("totals")
    if not isinstance(old, dict) or not isinstance(new, dict):
        raise ProtocolError("missing metrics totals")
    a, b = old.get("requests"), new.get("requests")
    if not number(a) or not number(b) or b - a != expected:
        raise ProtocolError("metrics request delta mismatch; use an exclusive idle server")
    return b - a


def acceptance(before, after, expected, *, mtp=True):
    request_total_delta(before, after, expected)
    if not mtp:
        return []
    old, new = before["totals"], after["totals"]
    counts = []
    for key in ("drafts_offered", "drafts_accepted"):
        a, b = old.get(key), new.get(key)
        if a is None or b is None:
            counts.append(None)
        elif not number(a) or not number(b) or b < a:
            raise ProtocolError("invalid draft counter delta")
        else:
            counts.append(b - a)
    offered, accepted = counts
    if offered is not None and accepted is not None and accepted > offered:
        raise ProtocolError("accepted drafts exceed offered drafts")
    return [metric("mtp_" + name, count, "tokens", "exclusive /metrics totals delta", "calculated")
            for name, count in zip(("drafts_offered", "drafts_accepted"), counts)] + [
        metric("mtp_acceptance", accepted / offered if offered and accepted is not None else None,
               "ratio", "accepted / offered draft counter deltas; zero offers is unavailable", "calculated")]


def queue_pair(client, first, second, max_tokens, *, mtp=True):
    before = client.request("/metrics")
    deadline = time.monotonic() + client.timeout
    samples = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(client.chat, first, max_tokens)
        while not client.request("/status").get("busy"):
            if a.done() or time.monotonic() >= deadline:
                raise ProtocolError("first queue request did not stay active")
            time.sleep(0.01)
        dispatched = time.monotonic()
        b = pool.submit(client.chat, second, max_tokens)
        while not b.done():
            start = time.monotonic()
            status = client.request("/status")
            end = time.monotonic()
            queued = status.get("queued")
            if type(queued) is not int or queued < 0 or queued > 1:
                raise ProtocolError("invalid or nonexclusive queue state")
            samples.append((start, end, queued))
            if time.monotonic() >= deadline:
                raise TimeoutError("queue deadline exceeded")
            time.sleep(0.01)
        rows = [a.result(), b.result()]
    queued = [i for i, (_, _, n) in enumerate(samples) if n == 1]
    if not queued:
        raise ProtocolError("queuing not observed; increase output allowance")
    first_i, last_i = queued[0], queued[-1]
    # Each response brackets an observation at some unknown instant inside its GET.
    lower = max(0, samples[last_i][0] - samples[first_i][1]) * 1000
    upper_end = samples[last_i + 1][1] if last_i + 1 < len(samples) else time.monotonic()
    upper = (upper_end - dispatched) * 1000
    rows[1]["metrics"] += [metric("queue_wait_lower_ms", lower, "ms", "observed queued interval, conservative lower bound", "monotonic_wall_clock"),
                           metric("queue_wait_upper_ms", upper, "ms", "dispatch to first poll after queue clears, upper bound", "monotonic_wall_clock")]
    return {"requests": rows, "both_complete": True, "queued_observed": True,
            "metrics": acceptance(before, client.request("/metrics"), 2, mtp=mtp)}


def live_parallel(metrics, total_slots):
    live = metrics.get("live")
    if not isinstance(live, dict):
        raise ProtocolError("missing /metrics live state")
    active_requests = live.get("running")
    if total_slots == 1 and active_requests is None:
        # Stock's single-request server exposes live.state but does not add the batch-only live.running field.
        state = live.get("state")
        if state in ("idle", "reading", "generating"):
            return int(state != "idle"), 0, "live.state"
    if type(active_requests) is not int or active_requests < 0:
        raise ProtocolError("invalid /metrics live.running")
    active = sum(slot.get("state") in ("reading", "decoding") for slot in live.get("slots", ()))
    return active_requests, active, "live.running"


def measure_batch(client, jobs, total_slots, *, first_observation=None):
    """Start together, using only the requests' actual send/DONE boundaries for the aggregate."""
    level = len(jobs)
    before = client.request("/metrics")
    observations = [first_observation or StreamObservation(), *(StreamObservation() for _ in range(level - 1))]
    barrier = threading.Barrier(level + 1, timeout=client.timeout)

    def fire(job, capture):
        barrier.wait()
        return client.chat(*job, observe=capture)

    running_samples, overlap_samples, peak_active_slots = {}, 0, 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=level) as pool:
        futures = [pool.submit(fire, job, obs) for job, obs in zip(jobs, observations)]
        pending = set(futures)
        try:
            barrier.wait()
        except threading.BrokenBarrierError:
            raise TimeoutError("workers did not reach the dispatch barrier") from None
        while pending:
            active_requests, active_slots, source = live_parallel(client.request("/metrics"), total_slots)
            if active_requests > level:
                raise ProtocolError("nonexclusive /metrics live state")
            key = str(active_requests)
            running_samples[key] = running_samples.get(key, 0) + 1
            peak_active_slots = max(peak_active_slots, active_slots)
            # A concurrent request can be waiting outside a slot; do not infer overlap from running alone.
            if active_requests == level and (level == 1 or active_slots == level):
                overlap_samples += 1
            _, pending = concurrent.futures.wait(pending, timeout=.025)
        rows = [f.result() for f in futures]

    requests_delta = request_total_delta(before, client.request("/metrics"), level)
    # Recorded, not required: q4-lite admits a request only after the previous prompt read ends, so N long reads
    # may never run together (Q4Serve0228). The aggregate rate stands either way; the samples say what happened.
    overlap_observed = overlap_samples > 0
    earliest = min(obs.sent_at for obs in observations)
    wall_ms = (max(obs.ended_at for obs in observations) - earliest) * 1000
    output_tokens = sum(value(row, "completion_tokens") for row in rows)
    for obs, row in zip(observations, rows):
        row["dispatch_offset_ms"] = (obs.sent_at - earliest) * 1000
    return {"level": level, "requests": rows, "aggregate_wall_ms": wall_ms,
            "aggregate_output_tokens": output_tokens, "aggregate_output_tokens_s": output_tokens * 1000 / wall_ms,
            "request_total_delta": requests_delta, "running_source": source, "running_samples": running_samples,
            "max_running": max(map(int, running_samples), default=0), "peak_active_slots": peak_active_slots,
            "overlap_samples": overlap_samples, "overlap_observed": overlap_observed}


def concurrency_probe(client, levels, depths, budget, max_tokens, total_slots):
    samples = []
    for depth in depths:
        for level in levels:
            prompts = [prompt_for(client, depth, budget) for _ in range(level)]
            sample = measure_batch(client, [(text, max_tokens) for text, _, _ in prompts], total_slots)
            sample["requested_depth"] = depth
            for row, (_, actual, target) in zip(sample["requests"], prompts):
                if value(row, "prompt_tokens") != actual or actual > budget:
                    raise ProtocolError("count_tokens and completion usage disagree")
                row["capped_target"] = target
            samples.append(sample)
    return {"total_slots": total_slots, "samples": samples}


def slot_cache_probe(client, total_slots, budget, max_tokens):
    # The seed leaves room for three continuation messages and their preceding assistant responses.
    # Use a shorter cap for A only; the independent peers keep the requested output length.
    a_cap = min(max_tokens, 128)
    a_text, a_count, a_target = prompt_for(client, SLOT_PROBE_DEPTH, budget + max_tokens - 4 * a_cap - 128,
                                          instruction="Reply with the single word READY.")
    pressure_jobs = [(prompt_for(client, SLOT_PROBE_DEPTH, budget)[0], max_tokens) for _ in range(total_slots - 1)]
    peer = prompt_for(client, SLOT_PROBE_DEPTH, budget)[0]
    history = [{"role": "user", "content": a_text}]

    def continue_a(observation, prompt):
        if not observation.text:
            raise ProtocolError("slot probe needs a visible reply to continue conversation A")
        history.extend(({"role": "assistant", "content": "".join(observation.text)},
                        {"role": "user", "content": prompt}))

    def a_alone(*, followed_by=None):
        before = client.request("/metrics")
        observation = StreamObservation(text=[] if followed_by else None)
        row = client.chat(history, a_cap, observe=observation)
        row["request_total_delta"] = request_total_delta(before, client.request("/metrics"), 1)
        if followed_by:
            continue_a(observation, followed_by)
        return row

    initial = a_alone(followed_by="Reply with the single word AGAIN.")
    if value(initial, "prompt_tokens") != a_count:
        raise ProtocolError("count_tokens and completion usage disagree")
    pressure = measure_batch(client, pressure_jobs, total_slots)
    alone = a_alone(followed_by="Explain cache design in detail, in at least five paragraphs.")
    observation = StreamObservation(text=[])
    overlap = measure_batch(client, [(history, a_cap), (peer, max_tokens)], total_slots,
                            first_observation=observation)
    continue_a(observation, "Reply with the single word DONE.")
    final = a_alone()
    return {"total_slots": total_slots, "requested_depth": SLOT_PROBE_DEPTH, "capped_target": a_target,
            "initial": initial, "slot_pressure": pressure, "follow_up_alone": alone,
            "follow_up_with_peer": overlap, "next_follow_up_alone": final}


def capacity_request_cap(depth):
    return REQUEST_CAP_S + cold_prefill_budget(depth, depth)


def run(layout, depths, warm_depth, max_tokens, timeout, *, capacity_ladder=False,
        concurrency=(), concurrency_depths=(8192, 32768), slot_probe=False):
    profile = layout.profile
    standalone = qwen4.is_pinned(profile.data)
    gguf = qwen4.is_gguf(profile.data)
    # The GGUF route's `strata` program reports draft counters in /metrics totals; the standalone .strata host does not.
    mtp_counters = gguf or not (standalone or dsv41.is_pinned(profile.data))
    window = profile.data["strata"]["setup_args"]["context"]
    budget = window - max_tokens - 8
    url, key = lifecycle.base_url(layout), lifecycle.read_key(layout)
    client = Client(url, key, profile.data["strata"]["model_name"], min(timeout, REQUEST_CAP_S))
    family_evidence = {}
    if standalone:
        client.effort = "off"
        engine = client.request("/metrics").get("engine") or {}
        spec = engine.get("spec")
        if gguf:
            # `spec` is the verify window there; the drafter depth is mtp_max (`--spec 3` with `--mtp <runtime>`).
            if engine.get("mtp_max") != qwen4_gguf.SPEC_K:
                raise ProtocolError("Qwen4 GGUF engine did not report its MTP drafter depth")
        elif spec != "mtp":
            raise ProtocolError("standalone Qwen4 engine did not report spec=mtp")
        family_evidence = {"model_family": qwen4.FAMILY, "engine_spec": spec, "requested_effort": client.effort,
                           "draft_acceptance_reported": gguf}
        if gguf:
            family_evidence["engine_mtp_max"] = engine["mtp_max"]
    elif not mtp_counters:
        family_evidence = {"model_family": dsv41.FAMILY}
    health = client.request("/health")
    if health.get("status") != "ok" or health.get("max_context") != window or health.get("model") != client.model or health.get("api_key") is not True or health.get("loaded") is False:
        raise ProtocolError("health does not match the authenticated loaded profile")
    status = client.request("/status")
    if status.get("busy") is not False or status.get("queued") != 0:
        raise ProtocolError("server must be idle and exclusive")
    if concurrency or slot_probe:
        total_slots = client.request("/props").get("total_slots")
        if type(total_slots) is not int or total_slots < 1:
            raise ProtocolError("missing or invalid /props total_slots")
        if concurrency and max(concurrency) > total_slots:
            raise SlotLimitError("--concurrency", max(concurrency), total_slots)
        if slot_probe and total_slots < 2:
            raise SlotLimitError("--slot-probe", 2, total_slots)
    rows = []
    for depth in dict.fromkeys([*depths, warm_depth]):
        sample_client = client
        if capacity_ladder and depth in depths:
            depth_timeout = min(timeout, capacity_request_cap(min(depth, budget)))
            if depth_timeout != client.timeout:
                sample_client = Client(url, key, client.model, depth_timeout)
                sample_client.effort = client.effort
        text, actual, target = prompt_for(sample_client, depth, budget)
        for label in (["unique_prefix", "warm_repeat"] if depth == warm_depth else ["unique_prefix"]):
            before = client.request("/metrics")
            row = sample_client.chat(text, max_tokens)
            if value(row, "prompt_tokens") != actual or actual > budget:
                raise ProtocolError("count_tokens and completion usage disagree")
            row.update(scenario=label, requested_depth=depth, capped_target=target)
            row["metrics"] += acceptance(before, client.request("/metrics"), 1, mtp=mtp_counters)
            rows.append(row)
    slots = profile.data["strata"]["setup_args"].get("parallel") or 1
    if slots > 1:
        # Batch slots run a second request beside the first instead of queuing it; a lone request still takes the
        # single-request path (stock docs/BATCHING.md), so the samples above stand and the FIFO pair does not apply.
        queue = {"skipped": f"{slots} batch slots: concurrent requests run together instead of queuing"}
    else:
        first, _, _ = prompt_for(client, 0, budget)
        second, _, _ = prompt_for(client, 0, budget)
        queue = (queue_pair(client, first, second, max_tokens, mtp=False) if not mtp_counters
                 else queue_pair(client, first, second, max_tokens))
    result = {"samples": rows, "queue": queue, "context_window": window, "max_tokens": max_tokens,
              **family_evidence}
    partial = []

    def extra(name, probe):
        # A failed extra probe must not discard the ladder above (a 1M ladder costs most of an hour). Keep only the
        # error class: endpoint texts and paths may be private.
        try:
            result[name] = probe()
        except (ProtocolError, TimeoutError, OSError) as exc:
            result[name] = {"error": type(exc).__name__}
            partial.append(name)

    if concurrency:
        extra("concurrency", lambda: concurrency_probe(client, concurrency, concurrency_depths, budget, max_tokens,
                                                       total_slots))
    if slot_probe:
        extra("slot_probe", lambda: slot_cache_probe(client, total_slots, budget, max_tokens))
    if partial:
        result["partial"] = partial
    return result


def depth_arg(text):
    try:
        value = int(text[:-1]) * 1024 if text.lower().endswith("k") else int(text)
        if not 0 <= value <= 1048576:
            raise ValueError
        return value
    except ValueError:
        raise argparse.ArgumentTypeError("depth must be 0..1048576 tokens, optionally suffixed K") from None


def capacity_depths(window, max_tokens):
    """Shared comparison depths plus this profile's actual near-capacity input."""
    budget = window - max_tokens - 8
    if budget <= 0:
        raise ProtocolError("output allowance exceeds context window")
    return sorted({0, *(k * 1024 for k in (8, 32, 64, 100, 200, 400, 800) if k * 1024 < budget), budget})


def concurrency_levels(text):
    try:
        levels = [int(part) for part in text.split(",")]
        if min(levels) < 1 or len(levels) != len(set(levels)):
            raise ValueError
        return levels
    except ValueError:
        raise argparse.ArgumentTypeError("concurrency must be a comma list of distinct positive levels") from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--root", required=True, type=Path)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--depths", default="0,8K,32K,64K,100K")
    selection.add_argument("--capacity-ladder", action="store_true",
                           help="shared depths and near-capacity input from the loaded profile")
    parser.add_argument("--warm-depth", type=depth_arg, default=32768)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument("--concurrency", type=concurrency_levels, metavar="LEVELS")
    parser.add_argument("--concurrency-depths", default="8K,32K")
    parser.add_argument("--slot-probe", action="store_true")
    args = parser.parse_args(argv)
    try:
        depths = [depth_arg(d) for d in args.depths.split(",")]
        parallel_depths = [depth_arg(d) for d in args.concurrency_depths.split(",")] if args.concurrency else ()
    except argparse.ArgumentTypeError as exc:
        parser.error(str(exc))
    if (not 1 <= len(depths) <= 32 or len(parallel_depths) > 32 or args.max_tokens <= 0
            or not math.isfinite(args.timeout) or args.timeout <= 0):
        parser.error("use 1..32 depths, positive output allowance and a positive finite timeout")
    if args.timeout > REQUEST_CAP_S and not args.capacity_ladder:
        parser.error("timeout above 3600 requires --capacity-ladder and input deeper than 512K")
    record = dict(schema_version=1, run_id="perf-" + secrets.token_hex(8), timestamp_utc=utc_now(),
                  purpose="variant-selection measurement; not a qualification receipt", status="error")
    try:
        profile = load(args.profile)
        record.update(profile_id=profile.id, identity_fingerprint=profile.fingerprint)
        layout = Layout(args.root.resolve(), profile)
        if args.max_tokens + 8 >= profile.data["strata"]["setup_args"]["context"]:
            raise ProtocolError("output allowance exceeds context window")
        window = profile.data["strata"]["setup_args"]["context"]
        if args.capacity_ladder:
            depths = capacity_depths(window, args.max_tokens)
            cap = capacity_request_cap(depths[-1])
            if args.timeout > cap:
                parser.error(f"timeout exceeds this capacity ladder's {cap} s request cap")
        record["depth_plan"] = {"kind": "capacity_ladder" if args.capacity_ladder else "explicit_depths",
                                "depths": depths, "warm_depth": args.warm_depth,
                                "input_budget": window - args.max_tokens - 8}
        result = run(layout, depths, args.warm_depth, args.max_tokens, args.timeout,
                     capacity_ladder=args.capacity_ladder, concurrency=args.concurrency,
                     concurrency_depths=parallel_depths, slot_probe=args.slot_probe)
        record.update(result, status="partial" if result.get("partial") else "complete")
        rc = 1 if result.get("partial") else 0
    except SlotLimitError as exc:
        record["error"] = str(exc)
        print(record["error"], file=sys.stderr)
        rc = 2
    except TimeoutError:
        record["error"] = "request deadline exceeded"
        rc = 124
    except (ProtocolError, ValueError, OSError, lifecycle.LifecycleError):
        # Deliberately do not print arbitrary exception text: endpoint bodies and paths may be private.
        record["error"] = "protocol, profile, key or server-state failure"
        rc = 1
    atomic_write_json(args.root.resolve() / "evidence" / record["run_id"] / "result.json", record)
    print(json.dumps(record, allow_nan=False))
    has_counters = (record.get("model_family") not in (qwen4.FAMILY, dsv41.FAMILY)
                    or record.get("draft_acceptance_reported") is True)
    print("scenario       input   TTFT ms   prefill tok/s   decode tok/s" + ("   MTP acceptance" if has_counters else ""),
          file=sys.stderr)
    for row in record.get("samples", []):
        names = ("prompt_tokens", "ttft_ms", "prefill_tokens_s", "decode_tokens_s") + (("mtp_acceptance",) if has_counters else ())
        fields = [value(row, name) for name in names]
        print(row["scenario"] + "  " + "  ".join("unavailable" if v is None else f"{v:.2f}" for v in fields), file=sys.stderr)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
