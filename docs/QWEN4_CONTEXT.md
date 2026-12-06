# Qwen4: 1M-context and parallel-slot candidates

**Status: drafts.** No hardware qualification has run on these profiles, and nothing is inherited from the qualified
131,072-token Qwen4 profiles (Strata v0.2.27, engine `strata-q4-lite` 0.1.74, OMP 19.4.4), which stay current until the
owner decides otherwise.

## Why a new tuple

Stock Strata v0.2.28's stable feed delivers the Windows CUDA engine component `strata-q4-lite` **0.1.75.1**. Stock turns
on the 1,048,576-token context and parallel request slots for an installed engine 0.1.75 or newer
(`ENGINE_FEATURE_MIN` in `terminal/strata_control/qwen4_family.py` at the v0.2.28 tag); engine 0.1.74 stops at 524,288
tokens and one request at a time. The candidates pin:

- Strata tag `v0.2.28` (`e654c31512de7dce66cd767c210ffb28d8e26fb9`) and the v0.2.28 release's
  `strata-q4-lite-0.1.75.1-windows-x86_64-cuda-cuda13.tar.gz` (public build `ecd2427a19c2`, newer than the tag; reviewed
  in [UPSTREAM.md](UPSTREAM.md#stock-strata-v0228-qwen4));
- the same model revision, PLE Q8_0 table and MTP sidecar as the 131K profiles, int8 K/V, MTP Auto, Loop off, text only;
- stock OMP v19.4.5.

## Candidates

| Host | Build | Profile | Context | Slots | Role |
|---|---|---|---|---|---|
| RTX PRO 6000, 96 GB | Ultra | [1M, four slots](../profiles/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json) | 1,048,576 | 4 | candidate; Studio route [client route](../routes/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json) |
| RTX PRO 6000, 96 GB | Ultra | [1M, one slot](../profiles/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5.json) | 1,048,576 | 1 | comparison for the four-slot candidate |
| RTX 5090, 32 GB | Ultra | [1M](../profiles/win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5.json) | 1,048,576 | 1 | candidate |
| RTX 5090, 32 GB | Ultra | [512K](../profiles/win11-rtx5090-qwen4-ultra-pleq8-mtp-512k-strata0.2.28-omp19.4.5.json) | 524,288 | 1 | fallback if 1M does not start |
| RTX 3090, 24 GB | Balanced | [1M](../profiles/win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5.json) | 1,048,576 | 1 | candidate |
| RTX 3090, 24 GB | Balanced | [512K](../profiles/win11-rtx3090-qwen4-balanced-pleq8-mtp-512k-strata0.2.28-omp19.4.5.json) | 524,288 | 1 | fallback if 1M does not start |

Slots are pinned only where stock prints no warning about the count. Stock's own default at 1M is 6 slots on the
RTX PRO 6000 and 1 on the RTX 5090 and RTX 3090; more on those cards moves experts to RAM, and stock says so at start.

## What to expect

- **Memory (stock planning estimate, not a measurement).** int8 K/V plus the sparse-attention indexer take about
  11.6 GiB per slot at 1M (`kv_gib` in stock `qwen4_fit.py`), grown on demand rather than reserved: the engine takes
  free card memory first, then the coldest experts. The PRO's four 1M slots fit beside Ultra on the card by stock's
  estimate; on the RTX 5090 and RTX 3090 a long context moves experts to pinned RAM, which slows decoding as the
  context grows.
- **Slots.** The slot count is written into the stock config (`parallel`); without it stock picks its own. Only a
  request that runs alone can use the MTP drafter; requests that overlap in the slots decode without it (upstream
  [#8220](https://github.com/Niko1221/Strata/issues/8220): "speculative windows run in slot 0 only"). A slot keeps its sequence
  for the next request that extends it, but conversations taking turns keep nothing, so the profiles claim no kept
  conversations. OMP's in-flight limit equals the slot count, so subagents run concurrently on the four-slot PRO.
- **Start plan.** With the drafter the engine may raise the VRAM reserve above the 1,536 MiB stock asks for, and with
  slots it may cut the prefill chunk (for example 1024 to 256 tokens). Starts record these notes, the slot count, where
  the PLE table lives (locked in RAM or read from the drive) and the expert usage profile the engine keeps between
  starts. That file lives under the integration root (`STRATA_HOME`), never in the user's home directory.
- **Risk.** A 1M start with the drafter on a 32 GB card is unproven (upstream
  [#8171](https://github.com/Niko1221/Strata/issues/8171)); the 512K profiles exist for that case.
- **OMP.** OMP is given the window minus 1,024 tokens (1,047,552 at 1M) and, like stock OMP 19.3.0 and newer, compacts a
  default session at 690,000 tokens on a 1M window. Output stays capped at 32,768 tokens per request.

## Measurement before qualification

Each candidate's first window measures before any gate runs:

```text
python scripts/perf_probe.py --profile profiles/<id>.json --root <integration-root> \
    --capacity-ladder --warm-depth 32K --max-tokens 512 --timeout 3600
python scripts/perf_probe.py --profile profiles/<id>.json --root <integration-root> \
    --concurrency 1,2,4 --concurrency-depths 8K,32K --slot-probe
```

- `--capacity-ladder` reads cold unique prompts at 0, 8K, 32K, 64K, 100K, 200K, 400K and 800K tokens where they fit,
  then the profile's full input budget (1,048,056 tokens at 1M with 512 output tokens), plus a warm 32K repeat.
- `--concurrency` sends 1, 2 and 4 simultaneous unique prompts at each depth and records each request and the
  aggregate output rate; it records whether the requests really overlapped (the engine admits a request only after
  the previous prompt has been read).
- `--slot-probe` records how much of one conversation the engine reuses after other requests took slots.
- A paired comparison at shared depths (0/8K/32K/100K) against the same host's 131K profile shows what the larger
  context and the new engine cost at ordinary depths. It is reported, not gated.

Full qualification then runs every gate. At 1M the long-context gates take longer: G17 reads a cold prompt of about
655,500 tokens and G18L grows a session through 62 document reads to OMP's 690,000-token compaction; their time limits
scale with the window from a 400 tokens/s floor for cold reads (unchanged for windows up to 512K).
