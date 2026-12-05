# Qwen4: 512K capacity and performance candidates

The existing 131,072-token Qwen4 profiles record the first qualified configuration,
not the model's or released engine's maximum. This integration previously fixed
131,072 in both profile validation and the expected stock engine argv. The same
pinned Strata `v0.2.27` / `strata-q4-lite` **0.1.74** admits **524,288 tokens**.
The new 262K and 512K profiles remove that downstream restriction while retaining
the exact model, engine, PLE Q8_0, int8 KV, MTP Auto, Loop-off and OMP pins.

**All six new candidates are unqualified drafts.** Their fresh ledgers contain no
receipts or inherited passes. The 131K qualified profiles and routes remain intact.
Start with the PRO 6000's 512K target; use the 262K intermediate step to locate any
capacity, memory or latency failure on each GPU.

## What the released runtime can do

The source of truth is the engine component, not the control-app version:

| Capability | Pinned Windows `.strata` lane |
|---|---|
| 262,144 / 524,288 total context tokens | Admitted by stock 0.1.74; new hardware qualification required |
| 1,048,576 total context tokens | Blocked for this pin; upstream enables it at engine 0.1.75 |
| Concurrent inference slots | One live sequence; OMP requests queue |
| MTP | Stock Auto, observed `--spec 2`; retain it while measuring |
| Live prefix reuse | Measure G12 tool turns and exact prompt repetition separately |
| Parked conversations / restart KV restoration | No claim on this lane; transcript replay is separate |
| Loop | Off; enabling it changes the graph/MTP path and is not a free speed gain |

Stock `v0.2.27` [context admission and fit estimator](https://github.com/Niko1221/Strata/blob/117c554a849ee34b46be7055de552d32fb1aa2b1/terminal/strata_control/qwen4_fit.py)
limits `.strata` contexts to 512K. In `v0.2.28`,
[context admission](https://github.com/Niko1221/Strata/blob/e654c31512de7dce66cd767c210ffb28d8e26fb9/terminal/strata_control/qwen4_fit.py)
and [engine feature gates](https://github.com/Niko1221/Strata/blob/e654c31512de7dce66cd767c210ffb28d8e26fb9/terminal/strata_control/qwen4_family.py)
permit 1M and parallel serving only at `0.1.75`; the
[`v0.2.28` release](https://github.com/Niko1221/Strata/releases/tag/v0.2.28) still uses
the Windows CUDA `0.1.74` component. Updating the app tag alone does not unlock them,
so these context candidates retain the already admitted `v0.2.27` tuple.

## Per-GPU candidates and memory budget

| Host | Model | 262K step | 512K target | Performance question |
|---|---|---|---|---|
| RTX PRO 6000, 96 GB | Ultra | [profile](../profiles/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-262k-strata0.2.27-omp19.4.4.json) | [profile](../profiles/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-512k-strata0.2.27-omp19.4.4.json) | Does the full-depth cache preserve resident experts and interactive decode? |
| RTX 5090, 32 GB | Ultra | [profile](../profiles/win11-rtx5090-qwen4-ultra-pleq8-mtp-262k-strata0.2.27-omp19.4.4.json) | [profile](../profiles/win11-rtx5090-qwen4-ultra-pleq8-mtp-512k-strata0.2.27-omp19.4.4.json) | How much expert residency and decode are lost as KV grows? |
| RTX 3090, 24 GB | Balanced | [profile](../profiles/win11-rtx3090-qwen4-balanced-pleq8-mtp-262k-strata0.2.27-omp19.4.4.json) | [profile](../profiles/win11-rtx3090-qwen4-balanced-pleq8-mtp-512k-strata0.2.27-omp19.4.4.json) | Does additional host expert traffic make deep sessions impractical? |

Stock's **planning estimate**, not measured total VRAM, is
`(context * (10560 + 1280) + 62914560) / 2**30` GiB for int8 KV:

| Configured context | KV + indexer + estimated GDN state | Extra versus 131K |
|---|---:|---:|
| 131,072 | 1.504 GiB | — |
| 262,144 | 2.949 GiB | 1.445 GiB |
| 524,288 | 5.840 GiB | 4.336 GiB |
| 1,048,576, future engine | 11.621 GiB | 10.117 GiB |

This excludes model weights, PLE handling, MTP, scratch space, allocator overhead,
driver/display allocations and other processes. The existing 131K
[G21 measurements](MEASUREMENTS.md) peaked at 31,174 MiB / 30,548 MiB / 22,842 MiB
on PRO / 5090 / 3090 respectively. These are workload peaks, not full-context
capacity proofs. In particular, Ultra's 23.27 GiB **expert storage** is not total
VRAM consumption. Stock's elastic allocation can trade GPU expert storage for KV
as requests grow. Measure the depth-dependent GPU/host placement and memory peaks;
do not assume every 512K candidate keeps its 131K residency or decode rate.

The candidates retain the reviewed host RAM floors and WDDM reserve. They introduce
no speculative KV quantization, manual cache allocation, RoPE/YaRN scaling or
unsupported batching flags. If a card cannot sustain a useful 512K session, retain
the measured faster capacity as an explicit alternate and record the bottleneck.

## OMP receives the larger usable window

Context is checked consistently across `setup_args.context`, expected `--max-ctx`,
generated stock configuration, start argv, runtime health and `omp.context_window`.
A silently clamped stock configuration fails verification.

OMP advertises the engine window minus the existing 1,024-token safety allowance:
261,120 for the 262K candidate and 523,264 for 512K. The maximum output remains
32,768 tokens; stock OMP fits each request's output budget to its remaining context.
There is no fixed 131K compaction override. With OMP 19.4.4's default reserve policy,
the compaction triggers are 221,952 and 444,775 tokens respectively. Async compaction
stays off because a background summary competes with the sole live sequence and
can replace its reusable prefix. This is checked by the existing
[context and compaction gates](../scripts/realhost_gates.py), not inferred from a
successful HTTP request.

## Run the capacity ladder on a GPU host

Acquire the host's GPU window through the existing operating procedure first.
Run one profile at a time in its own root. The commands below are PowerShell and
select the PRO 512K candidate; change only the profile ID to select another table
entry. Fetching and qualification use the existing stock tooling.

```powershell
$QwenCandidate = 'win11-rtxpro6000-qwen4-ultra-pleq8-mtp-512k-strata0.2.27-omp19.4.4'
$QwenProfile = "profiles/$QwenCandidate.json"
$QwenRoot = "C:/omp-strata/$QwenCandidate"

function Invoke-QwenPython {
    & python @args
    if ($LASTEXITCODE -ne 0) { throw "Qwen4 command failed with exit code $LASTEXITCODE" }
}

Invoke-QwenPython scripts/omp_strata.py validate --profile $QwenProfile
Invoke-QwenPython scripts/requalify.py --profile $QwenProfile --root $QwenRoot --dry-run
Invoke-QwenPython scripts/omp_strata.py fetch --profile $QwenProfile --root $QwenRoot
try {
    Invoke-QwenPython scripts/requalify.py --profile $QwenProfile --root $QwenRoot --only install,keygen,start,g10 --keep-running
    Invoke-QwenPython scripts/perf_probe.py --profile $QwenProfile --root $QwenRoot --capacity-ladder --warm-depth 32K --max-tokens 512 --timeout 3600
} finally {
    Invoke-QwenPython scripts/omp_strata.py stop --profile $QwenProfile --root $QwenRoot
}
```

The helper stops the sequence on a failed command; `finally` attempts cleanup even
when start or the probe fails. `--capacity-ladder` uses the
loaded profile's budget. For 512K / 512 output tokens it targets 0, 8K, 32K, 64K,
100K, 200K, 400K and **523,768 rendered input tokens**. The authenticated stock
tokenizer selects the actual input; response usage must agree. The JSON records
requested depths, actual input/output, TTFT, visible-text latency, server prefill
and decode rates, cached tokens and observed two-request queue bounds. The 32K
input is immediately repeated exactly. Qwen4's draft acceptance remains
unavailable because this engine does not expose the required counters.

Run the same probe on the original 131K and new 262K profiles as controls, with
fresh server starts and at least three paired repetitions on the same GPU. Compare
shared 8K/32K/100K depths before judging the larger window by its deepest result.
The probe's unique prefix is not a process-cold start; exact repetition also does
not prove conversation parking, restart restoration or useful tool-turn reuse.
Retain start/engine logs privately with the measurements so changes in expert
placement can explain a latency regression. Capture resource peaks at the deep
steps as well as through G21's qualification workload.

After a candidate completes the capacity screen, run its full qualification in
that same isolated root:

```powershell
Invoke-QwenPython scripts/requalify.py --profile $QwenProfile --root $QwenRoot
```

G12 tests live tool-turn reuse; G17 tests token accounting, output fitting and
boundary rejection; G18/G18L exercise compaction at the enlarged production
threshold; G19 verifies the actual cache/replay semantics; G21 records resource
ceilings; G24 measures completed coding tasks. The perf ladder is a selection
measurement, not a qualification receipt or a long-context retrieval-quality
benchmark. Before promotion, also verify tasks that need information from the
beginning, middle and end of a deep session. Report failures and task completion
alongside throughput. A larger accepted window alone is not a performance win.

## Admission path to 1M and concurrent serving

When a Windows CUDA `strata-q4-lite` **0.1.75 or later** component is actually
released, admit its pinned feed, artifact hashes, source and setup/start behavior
as a new tuple. Then create new immutable 1M candidates, add the 800K and near-1M
ladder steps, and rerun the same output/compaction/cache/resource/quality gates.
Test parallel admission separately at 1/2/4 concurrent requests: upstream's new
parallel path restricts MTP to one active slot, so aggregate throughput and
single-request latency need separate measurements. RAM conversation cache and
parking require their own explicit evidence.

The upstream Qwen4 GGUF engine has a separate 1M path with a resident KV window and
host KV. Moving to it changes the runtime, model format, placement and cache
semantics; it needs a separate admitted profile, not a flag copied onto this
`.strata` lane. Likewise, a selectable Qwen4 DFlash2 pack does not demonstrate that
the current CUDA runtime supports its geometry. Keep these admission decisions
separate from the immediately usable 512K context change. Upstream's
[Qwen4 runtime guide](https://github.com/Niko1221/Strata/blob/e654c31512de7dce66cd767c210ffb28d8e26fb9/docs/QWEN4_35B.md)
describes those distinct paths and drafting limits.
