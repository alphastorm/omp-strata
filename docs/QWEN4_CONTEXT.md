# Qwen4: 1M-context and parallel-slot results

**Status: qualified (2026-12-06).** All three 1,048,576-token (1M) Qwen4-35B-A3B profiles and the RTX PRO 6000 Mac
Studio route passed every gate on stock Strata `v0.2.28` (`strata-q4-lite` `0.1.75.1`) with stock OMP `19.4.5`. Since
2026-12-07 the RTX PRO 6000's current lane and Studio route are the tuned OpenUncensored Qwen4-35B-A3B `Q8_0` GGUF
profile (`win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5`, the same 1M
four-slot contract; ledgers draft) and its route; the Ultra 1M four-slot profile and route below are their rollback, in
turn rolling back to `v0.2.27` 131K ([decision](DECISION.md#update-2026-12-07-openuncensored-qwen4-35b-a3b-q8_0-becomes-current-on-the-rtx-pro-6000-and-studio-route-tuned-with-three-stock-settings)).
On the RTX 5090 and RTX 3090, the 1M profiles are **qualified alternates** for long-context work:
their `v0.2.27` 131K Qwen4 profiles stay current because a 1M window moves experts to pinned host RAM and slows
decoding there ([decision](DECISION.md); [measurements](MEASUREMENTS.md#strata-v0228-windows-2026-12-06-stock-omp-1945-qwen4-1m)).

## Tuple

Stock Strata `v0.2.28`'s stable feed delivers the Windows CUDA 13 engine component `strata-q4-lite` **0.1.75.1**. Stock
turns on the 1,048,576-token context and parallel request slots for an installed engine `0.1.75` or newer
(`ENGINE_FEATURE_MIN` in `terminal/strata_control/qwen4_family.py` at the `v0.2.28` tag); engine `0.1.74` stops at
524,288 tokens and one request at a time. The qualified 1M profiles pin:

- Strata tag `v0.2.28` (annotated tag object `ea6895db0092dc6fbc6c08c2b8fe5e8cab3fee30` -> commit
  `e654c31512de7dce66cd767c210ffb28d8e26fb9`, Control `0.1.75.0`, published `2026-12-05T09:01:02Z`) and the `v0.2.28`
  release's `strata-q4-lite-0.1.75.1-windows-x86_64-cuda-cuda13.tar.gz` (`613,451,733` bytes, SHA-256
  `09c07620d847c1baa2b82956fbd83fad15fd3d1831e06f42c0945c7934c5ab10`, `engine-component.json` SHA-256
  `88c1672f600cb39c937aad4e8f1650341429a460cfb89294616ceb8b5e03a68b`, public build `ecd2427a19c2+cuda13.0`, newer than
  the tag; reviewed in [UPSTREAM.md](UPSTREAM.md#stock-strata-v0228-qwen4));
- the same model revision, per-layer embedding (PLE) `Q8_0` table, multi-token prediction (MTP) sidecar and Windows
  wheel lock as the `v0.2.27` 131K profiles, int8 K/V, stock MTP Auto (`--spec 2`), Loop and vision off, and
  `--vram-reserve 1536` requested;
- stock OMP `19.4.5` (tag `v19.4.5` -> `0c829830874b67f7e2a7759126e42890ca4d44c3`, published `2026-12-05T20:09:08Z`).

## Roles

| Host | Build | Profile | Context | Slots | Role | Ledger |
|---|---|---|---|---|---|---|
| RTX PRO 6000 (`rtxpro6000-win-a`) | Ultra | [`win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`](../profiles/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json) | 1,048,576 | 4 | **rollback** of the tuned OpenUncensored current since 2026-12-07 (its own rollback: `v0.2.27` 131K); Studio route [`client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`](../routes/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json) | [21 pass, 3 n/a](../releases/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5/qualification.json) · [route G23 pass](../releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5/qualification.json) |
| RTX 5090 (`rtx5090-win-a`) | Ultra | [`win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5`](../profiles/win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5.json) | 1,048,576 | 1 | **qualified alternate** (`v0.2.27` 131K stays current) | [21 pass, 3 n/a](../releases/win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5/qualification.json) |
| RTX 3090 (`rtx3090-win-a`, 3090 alone) | Balanced | [`win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5`](../profiles/win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5.json) | 1,048,576 | 1 | **qualified alternate** (`v0.2.27` 131K stays current) | [21 pass, 3 n/a](../releases/win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5/qualification.json) |

Batch slots are pinned in the stock config (`parallel`): 4 on the RTX PRO 6000, 1 on the RTX 5090 and RTX 3090.
The one-slot PRO comparison profile and the RTX 5090 / RTX 3090 512K fallbacks were never needed and were removed
(`780dddb`): the 1M profiles started and passed on every host.

## Measured results (2026-12-06)

### Capacity ladder

Cold unique prompts, 512 output tokens, one request at a time. "TTFT" = time to first token.

RTX PRO 6000, 1M, four slots:

| Prompt tokens | TTFT s | Prompt reading tok/s | Decode tok/s |
|---|---|---|---|
| 8,192 | 1.4 | 5,807 | 304.2 |
| 32,768 | 5.6 | 5,875 | 308.2 |
| 102,400 | 18.0 | 5,725 | 292.3 |
| 204,800 | 36.9 | 5,573 | 263.8 |
| 409,600 | 78.0 | 5,270 | 242.8 |
| 819,200 | 174.8 | 4,702 | 199.4 |
| 1,048,056 | 239.7 | 4,389 | 181.3 |

RTX 5090, 1M:

| Prompt tokens | TTFT s | Prompt reading tok/s | Decode tok/s |
|---|---|---|---|
| 8,192 | 1.0 | 7,863 | 224.0 |
| 32,768 | 4.2 | 7,829 | 201.9 |
| 102,400 | 15.0 | 6,890 | 163.7 |
| 204,800 | 35.9 | 5,732 | 120.4 |
| 409,600 | 104.5 | 3,935 | 85.3 |
| 819,200 | 290.6 | 2,834 | 50.3 |
| 1,048,056 | 413.4 | 2,547 | 38.8 |

RTX 3090, 1M:

| Prompt tokens | TTFT s | Prompt reading tok/s | Decode tok/s |
|---|---|---|---|
| 8,192 | 6.7 | 1,221 | 46.4 |
| 32,768 | 24.6 | 1,337 | 41.1 |
| 102,400 | 85.9 | 1,196 | 36.1 |
| 204,800 | 196.6 | 1,045 | 24.5 |
| 409,600 | 471.3 | 872 | 15.6 |
| 819,200 | 1,426.6 | 575 | 9.6 |
| 1,048,056 | 2,169.3 | 484 | 8.1 |

### Paired comparison against each host's 131K Qwen4 profile

Interleaved cold-start pairs `A1 B1 B2 A2` (`A` = 131K `v0.2.27`, `B` = 1M `v0.2.28`; geometric mean of the two `B/A` pairs; reported, not gated):

| Host | TTFT B/A at 8K / 32K / 100K | Prompt reading B/A at 8K / 32K / 100K | Decode B/A at 8K / 32K / 100K |
|---|---|---|---|
| RTX PRO 6000 | 0.645 / 0.647 / 0.622 | 1.553 / 1.546 / 1.609 | 1.040 / 1.021 / 1.156 |
| RTX 5090 | 0.444 / 0.438 / 0.480 | 2.282 / 2.289 / 2.088 | 0.764 / 0.709 / 0.607 |
| RTX 3090 | 1.018 / 0.954 / 1.001 | 0.980 / 1.049 / 0.999 | 0.335 / 0.325 / 0.332 |

Decode in tokens/s at 8K (`A` pairs -> `B` pairs): PRO `301.6 / 301.3 -> 310.3 / 316.6`; RTX 5090
`306.5 / 278.6 -> 220.7 / 226.0`; RTX 3090 `136.1 / 137.5 -> 45.9 / 45.8`. A 1M window moves experts to RAM on the
32 GB and 24 GB cards, which is why decoding slows there at every depth and why 131K stays current on those two hosts.

### Concurrency on the RTX PRO 6000

512 output tokens per request; unique prompts sent at the same moment (the engine admits a request only after the
previous prompt has been read; aggregate output tok/s divides total output tokens by wall time from first dispatch to
last valid SSE end):

| Requests | Prompt | Per-request decode tok/s | Per-request TTFT s | Aggregate output tok/s |
|---|---|---|---|---|
| 1 | 8K | 300.1 | 1.8 | 144.4 |
| 2 | 8K | 86.4, 70.9 | 3.0, 1.4 | 114.1 |
| 4 | 8K | 58.6, 45.7, 51.0, 70.2 | 6.0, 1.4, 4.3, 7.7 | 136.2 |
| 1 | 32K | 308.7 | 5.7 | 69.8 |
| 2 | 32K | 46.6, 89.8 | 5.7, 17.3 | 44.6 |
| 4 | 32K | 41.2, 29.1, 23.1, 77.0 | 19.0, 12.2, 5.8, 26.0 | 62.7 |

All requests overlapped (the engine ran 2 and 4 at once). Four slots let four sessions progress together but do not
raise total throughput: overlapping requests decode without the MTP drafter
([#8220](https://github.com/Niko1221/Strata/issues/8220): `"speculative windows run in slot 0 only"`). One request
alone is faster than on the 131K profile (per the paired table). In G19, the controlled continuation re-read `47`
tokens on the four-slot PRO (each session kept its own slot) versus `9045` on the one-slot RTX 5090 and `8995` on the
one-slot RTX 3090.

## What to expect

- **Observed placement at start.**
  - RTX PRO 6000: `"experts: 10240 in VRAM (23.27 GiB), 0 in pinned host memory (0.00 GiB)"`; `"PLE table: locked in RAM
    (20.3 GiB; RAM budget 189.7 GiB, experts pinned 23.3 GiB)"`; `"prefill chunk 1024 -> 256 (--parallel 4 with the
    drafter decodes slower on this tier with a bigger chunk)"`; `"VRAM reserve 1536 -> 3420 MiB for the MTP drafter"`;
    mixers state arena `6,869.7 MiB` for 4 slots.
  - RTX 5090: `"experts: 9468 in VRAM (21.89 GiB), 772 in pinned host memory (1.38 GiB)"`; `"PLE table: locked in RAM
    (20.3 GiB; RAM budget 45.2 GiB, experts pinned 11.6 GiB)"`; `"VRAM reserve 1536 -> 2906 MiB for the MTP drafter"`.
  - RTX 3090: `"experts: 7675 in VRAM (14.44 GiB), 2565 in pinned host memory (3.76 GiB)"`; `"PLE table: locked in RAM
    (20.3 GiB; RAM budget 125.7 GiB, experts pinned 14.0 GiB)"`; `"VRAM reserve 1536 -> 2906 MiB for the MTP drafter"`.
  - The upstream risk [#8171](https://github.com/Niko1221/Strata/issues/8171) (1M with the drafter on 32 GB) did not
    occur: the 1M starts with MTP succeeded on both the 32 GB and 24 GB cards.
- **Slots and conversations.** The slot count is pinned in the stock config (`parallel`): 4 on the PRO, 1 elsewhere.
  OMP's in-flight limit equals the slot count, so subagents run concurrently on the PRO. No profile claims kept
  conversations. The engine keeps its expert usage profile under the integration root (`STRATA_HOME`), never in the
  user's home directory.
- **Restart time and deep context.** At 1M a restart takes longer: readiness about `29 s` on the PRO (`G16 29.1 s`,
  `G20 28.5 s`, `G21 28.7 s`) and `32 s` on the RTX 5090 (`G16 31.6 s`, `G20 31.6 s`, `G21 31.9 s`) versus about
  `8 s` and `7 s` at 131K, and about `47 s` on the RTX 3090 (`G16 47.2 s`, `G20 47.2 s`, `G21 47.5 s`) versus `16 s`
  at 131K. The near-limit G17 task reads a much larger prompt (`150.6 s` on PRO, `226.6 s` on RTX 5090, `1393.0 s` on
  RTX 3090, versus `39.4 s`, `38.7 s`, `114.3 s` at 131K).
- **OMP.** OMP sees the window minus 1,024 tokens (`1,047,552` at 1M) and, like stock OMP `19.3.0` and newer, compacts
  a default session at `690,000` tokens on a 1M window (`b5044c4` caps the gates' default compaction trigger at that
  ceiling). Output stays capped at `32,768` tokens per request.
- **Scored evaluation (G24).** All three 1M lanes scored `15/18` (pilot `5/6` on PRO and RTX 3090, `6/6` on RTX 5090):
  `bugfix-a`, `bugfix-b`, `multifile-regression`, `long-context` and `continuation` `3/3`, `tool-loop` `0/3` (the same
  task the 131K qualifications failed: PRO `0/3`, RTX 3090 `0/3`, RTX 5090 `1/3`).

## Measurement before qualification

Before any gate ran, each host ran `--capacity-ladder` on its installed, running server; the four-slot RTX PRO 6000
also ran `--concurrency 1,2,4` and `--slot-probe` (which require more than one batch slot):

```text
python scripts/perf_probe.py --profile profiles/<id>.json --root <integration-root> \
    --capacity-ladder --warm-depth 32K --max-tokens 512 --timeout 3600
# Four-slot RTX PRO 6000 only:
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
