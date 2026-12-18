<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/logo-light.svg">
  <img src="assets/logo-light.svg" alt="" width="72" height="72">
</picture>

# OMP Strata

**Stock Oh My Pi on a stock, local Strata server. Nothing forked, everything pinned.**

**Current: stock OMP `19.4.5` with stock Strata `v0.2.28` (`strata-q4-lite` `0.1.75.1`) running the tuned OpenUncensored Qwen4-35B-A3B `Q8_0` GGUF profile at 1,048,576-token (1M) context with four batch slots on the RTX PRO 6000 and Mac Studio route (owner's decision of 2026-12-06; ledgers draft until suite/CI and not-applicable receipts are bound; rolling back to the qualified Qwen4-35B-A3B Ultra 1M four-slot profile and route), while qualified `v0.2.27` + OMP `19.4.4` Qwen4 131K stays current on the RTX 5090 (Ultra) and RTX 3090 (Balanced) with their `v0.2.28` 1M profiles qualified as long-context alternates. The qualified Qwen3.8 `v0.2.27` lanes (PRO four-slot DFlash2 and Studio route, RTX 5090 262K Coder, RTX 4090 + RTX 3090 pair `--draft-conf 0.5` DFlash2; `v0.2.23` rollbacks) plus the `v0.2.23` 131K Coder alternate (`v0.2.22` rollback) and `v0.2.13` alternates (`df2tuned` PRO profile and route, RTX 5090 IQ3_S 131K low-RAM) stay qualified. No fork, no proxy, no cloud fallback.**

Keep using [Oh My Pi](https://github.com/can1357/oh-my-pi) in your terminal. OMP Strata pins and verifies every
download, installs [Strata](https://github.com/Niko1221/Strata) with its own unmodified `setup.py` from verified
local inputs, starts it on loopback behind an API key, and launches stock OMP in an isolated profile where every
model role points at that server: one Windows 11 + RTX host, one GPU you own, and real-host acceptance evidence
for every claim.

**[Get started](docs/QUICKSTART.md)** · **[How it works](#how-it-works)** ·
**[Security model](docs/SECURITY.md)** · **[Measurements](docs/MEASUREMENTS.md)** ·
**[Decision](docs/DECISION.md)** · **[Website](https://alphastorm.github.io/omp-strata/)**

[![CI][ci-badge]][ci]
[![Strata pin][strata-badge]][profile]
[![OMP pin][omp-badge]][profile]
[![License][license-badge]][license]

[ci]: https://github.com/alphastorm/omp-strata/actions/workflows/ci.yml
[ci-badge]: https://img.shields.io/github/actions/workflow/status/alphastorm/omp-strata/ci.yml?branch=main&label=CI&labelColor=0B0E11
[profile]: profiles/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json
[strata-badge]: https://img.shields.io/badge/Strata-v0.2.28-37C4CB?labelColor=0B0E11
[omp-badge]: https://img.shields.io/badge/OMP-19.4.5-1C232B?labelColor=0B0E11
[license]: LICENSE
[license-badge]: https://img.shields.io/github/license/alphastorm/omp-strata?color=1C232B&labelColor=0B0E11

<sub><strong>Private by design:</strong> loopback-only server · API key required · isolated OMP profile ·
no cloud fallback · every byte hash-pinned</sub>

</div>

## Qualified now

Updated on 2026-12-07 ([decision](docs/DECISION.md); [Qwen4 1M results](docs/QWEN4_CONTEXT.md)). On the **RTX PRO 6000**,
the tuned OpenUncensored Qwen4-35B-A3B `Q8_0` GGUF profile (`strata.exe` GGUF route on `strata-q4-lite` `0.1.75.1`,
stock Strata `v0.2.28`, stock OMP `19.4.5`, **1,048,576-token (1M) context**, **four batch slots** `parallel: 4`) and
its Mac Studio route are **current** (owner's decision of 2026-12-06; ledgers stay `draft` until
suite/CI receipts G00–G06 and not-applicable receipts G22, G23 server-side and G25 are bound). The qualified
Qwen4-35B-A3B Ultra 1M four-slot profile (`.strata` quantization, `strata-q4-lite.exe`, which remains the host-free test
suite's default candidate in `tests/candidate.py`) and its Mac Studio route are the **rollback**, rolling back in turn to
`v0.2.27` 131K. On the
**RTX 5090** and **RTX 3090**, the `v0.2.27` 131K Qwen4 profiles stay **current** by default because 1M slows decoding
there, and their `v0.2.28` 1M profiles are **qualified alternates** for long-context work. The Qwen3.8 `v0.2.27` lanes
stay qualified alternates (rolling back to `v0.2.23`). Every qualified local ledger below has 21 pass and 3 not
applicable; the route ledgers passed their own G23.

| Host | Model and context | Strata · OMP | Ledger | Rollback |
|---|---|---|---|---|
| RTX PRO 6000, **current** | OpenUncensored Qwen4-35B-A3B `Q8_0` GGUF (`OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF` + Q8 MTP drafter; `strata.exe` GGUF route on `strata-q4-lite` `0.1.75.1`), 1,048,576 tokens (1M), **4 batch slots** (`parallel: 4`; OMP subagents run concurrently; overlapping requests decode without the MTP drafter per [#8220](https://github.com/Niko1221/Strata/issues/8220)), int8 K/V, MTP (`--spec 3`), effort high, thinking on, vision off, tuned with `--prefill auto:32768`, `STRATA_TOPK_SPLIT=1` and `STRATA_SELECT_TWO_PASS=1` (1M cold read 110.3 s, 274.0 tokens/s decode at 1M, G24 13/18) | v0.2.28 · 19.4.5 | [draft (G10–G21, G24 13/18, G26 pass)](releases/win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5/qualification.json) | [v0.2.28 Qwen4 Ultra 1M 4-slot](releases/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5/qualification.json) |
| Mac Studio → RTX PRO 6000, **current** | SSH local forward (port 18193) to the PRO's tuned OpenUncensored Qwen4-35B-A3B `Q8_0` 1M four-slot profile ([`docs/REMOTE.md`](docs/REMOTE.md)). Use `launch-omp --dev` for everyday coding with project rules, skills, extensions, LSP and MCP enabled. | v0.2.28 · 19.4.5 | [draft (G23 pass, 2026-12-07)](releases/client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5/qualification.json) | [v0.2.28 Qwen4 Ultra 1M 4-slot route](releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5/qualification.json) |
| RTX 5090, **current** | Qwen4-35B-A3B Ultra, 131,072 tokens, all 10,240 experts resident in VRAM (23.27 GiB), int8 K/V, PLE table `Q8_0`, stock MTP Auto (`--spec 2`), Loop and vision off, one live sequence (no conversation cache), standalone `strata-q4-lite.exe` (`strata-q4-lite` `0.1.74`), `--vram-reserve 1536` on WDDM | v0.2.27 · 19.4.4 | [21 pass, 3 n/a](releases/win11-rtx5090-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4/qualification.json) | first qualification (no rollback) |
| RTX 5090, qualified alternate (Qwen4 1M) | Qwen4-35B-A3B Ultra, 1,048,576 tokens (1M), 1 slot, 9,468 experts in VRAM (21.89 GiB) and 772 in pinned host memory (1.38 GiB), PLE table `Q8_0` locked in RAM (20.3 GiB), int8 K/V, stock MTP Auto (`--spec 2`), Loop and vision off, no conversation cache, `strata-q4-lite` `0.1.75.1`, `--vram-reserve 1536` asked (engine raises to 2906 MiB); 131K stays current because 1M slows decoding here | v0.2.28 · 19.4.5 | [21 pass, 3 n/a](releases/win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5/qualification.json) | alternate (131K stays current) |
| RTX 3090 (on the pair host), **current** | Qwen4-35B-A3B Balanced on the RTX 3090 alone (the RTX 4090 is not used by this lane), 131,072 tokens, 9,994 experts in VRAM (17.85 GiB) and 246 in pinned host memory (0.35 GiB), int8 K/V, PLE table `Q8_0`, stock MTP Auto (`--spec 2`), Loop and vision off, one live sequence (no conversation cache), standalone `strata-q4-lite.exe` (`strata-q4-lite` `0.1.74`), `--vram-reserve 1536` on WDDM | v0.2.27 · 19.4.4 | [21 pass, 3 n/a](releases/win11-rtx3090-qwen4-balanced-pleq8-mtp-131k-strata0.2.27-omp19.4.4/qualification.json) | first qualification (no rollback) |
| RTX 3090 (on the pair host), qualified alternate (Qwen4 1M) | Qwen4-35B-A3B Balanced on the RTX 3090 alone (the RTX 4090 is not used by this lane), 1,048,576 tokens (1M), 1 slot, 7,675 experts in VRAM (14.44 GiB) and 2,565 in pinned host memory (3.76 GiB), PLE table `Q8_0` locked in RAM (20.3 GiB), int8 K/V, stock MTP Auto (`--spec 2`), Loop and vision off, no conversation cache, `strata-q4-lite` `0.1.75.1`, `--vram-reserve 1536` asked (engine raises to 2906 MiB); 131K stays current because 1M slows decoding here | v0.2.28 · 19.4.5 | [21 pass, 3 n/a](releases/win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5/qualification.json) | alternate (131K stays current) |
| RTX PRO 6000, qualified alternate | Qwen3.8-Flash-Next IQ3_S, 262,144 tokens, every expert in VRAM; 4 batch slots with per-slot stock DFlash2 drafters (`strata.drafting: "dflash2"`, packed offline from pinned `incoai/Qwen3.8-Flash-Next-DFlash2` files; qualified under the owner's override of its 4/90 A/B misses against `v0.2.23`; the `v0.2.13` tuned-pack alternate [`slots4-df2tuned`](releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/qualification.json) stays qualified), direct per-layer embedding (PLE) reads (`--ple-io direct`), KV in VRAM (`--kv-streaming off`, 78 GiB available-RAM start floor), stock `parallel_stack` + `gdn_stack` in `strata.engine_env`, conversation parking (48,896 MiB RAM conversation cache in G19, sized by stock's server), undeclared tool calls kept as tool calls (`"undeclared_tool_calls": "call"`) | v0.2.27 · 19.4.4 | [21 pass, 3 n/a](releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4/qualification.json) | [v0.2.23 DFlash2](releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0/qualification.json) |
| RTX 5090, qualified alternate (262K) | Coder IQ1_M at stock's re-pinned model revision, 262,144 tokens, KV in VRAM (`--kv-streaming off`), elastic KV growth (`--kv-grow`), stock `gdn_stack` in `strata.engine_env`; 34 GiB available-RAM start floor; automatic conversation cache (4,096 MiB in G19; requires the host's Docker Desktop and WSL, which run its production NInfer container, to be stopped; after WSL restarts, that container must be recreated by the owner's pinned relaunch script or returned through the owner's fleet controller); qualified under the owner's override of its 5/88 A/B misses against `v0.2.23`, with every gate passing | v0.2.27 · 19.4.4 | [21 pass, 3 n/a](releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.27-omp19.4.4/qualification.json) | [v0.2.23 262K envg](releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0/qualification.json) |
| RTX 5090, qualified alternate (131K) | Coder IQ1_M at the same re-pinned revision, 131,072 tokens (`v0.2.23`; not requalified on `v0.2.27`); 34 GiB available-RAM start floor; automatic conversation cache (3,584 MiB in G19); starts with Docker Desktop and WSL running (production container stopped by the fleet controller); the full-model IQ3_S 131,072-token low-RAM resident alternate [`iq3s-131k-lowram`](releases/win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3/qualification.json) (`v0.2.13`; stock's planner pick for this host, 11,616 expert slots in VRAM at 22.04 GiB, 29.77 GiB of experts page-locked in RAM, engine's 2,304 MiB automatic conversation cache) also stays qualified | v0.2.23 · 19.3.0 | [21 pass, 3 n/a](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0/qualification.json) | [v0.2.22 131K](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1/qualification.json) |
| Mac Studio → RTX PRO 6000, qualified alternate | SSH local forward to the PRO's 262K DFlash2 `df2` profile ([`docs/REMOTE.md`](docs/REMOTE.md); the `v0.2.13` tuned-pack alternate route [`df2tuned`](releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json) also stays qualified) | v0.2.27 · 19.4.4 | [G23 pass](releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4/qualification.json), 2026-12-05 | [v0.2.23 DFlash2 route](releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0/qualification.json) |
| RTX 4090 + RTX 3090 pair, qualified alternate | Qwen3.8-Flash-Next IQ3_S on both cards, 262,144 tokens, stock DFlash2 drafter at `--draft-conf 0.5` (`df2conf05`), RAM conversation cache (25,344 MiB in G19); qualified under the owner's override of its 1/96 A/B miss against `v0.2.23`, with every gate passing; the RTX 3090 Qwen4 Balanced profile stays current on this host | v0.2.27 · 19.4.4 | [21 pass, 3 n/a](releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.27-omp19.4.4/qualification.json) | [v0.2.23 pair profile](releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0/qualification.json) |

Profiles and route, with the host labels the ledgers use:

- RTX PRO 6000, `rtxpro6000-win-a`:
  [`win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5`](profiles/win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5.json)
  (**current** by owner's decision of 2026-12-06; ledger `draft` until suite/CI receipts G00–G06 and not-applicable receipts G22, G23 server-side and G25 are bound; OpenUncensored Qwen4-35B-A3B `Q8_0` GGUF + Q8 MTP drafter on `strata.exe` / `strata-q4-lite` `0.1.75.1` and OMP `19.4.5`, 1,048,576 tokens, 4 batch slots, int8 K/V, MTP `--spec 3`, `--prefill auto:32768`, `STRATA_TOPK_SPLIT=1`, `STRATA_SELECT_TWO_PASS=1`; 1M cold read 110.3 s, 274.0 tokens/s decode at 1M, G24 13/18; stock-settings alternate candidate [`win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-strata0.2.28-omp19.4.5`](profiles/win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json) also passed real-host G10–G21, G26 and stays `draft`; rollback
  [`win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`](profiles/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json),
  the qualified Qwen4-35B-A3B Ultra 1M four-slot profile from 2026-12-06 — which remains the host-free test suite's default candidate in `tests/candidate.py` — rolling back in turn to
  [`win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`](profiles/win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4.json)),
  [`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4.json)
  (**qualified alternate** for four concurrent slots and 262K context; the `v0.2.23` four-slot DFlash2 choices on stock `v0.2.27` and engine `0.1.73` — `strata.drafting: "dflash2"` on all four batch slots, packed offline from pinned `incoai/Qwen3.8-Flash-Next-DFlash2` files, `strata.ple_io: "direct"`, `--ple-io direct`, `setup_args.kv_streaming: "off"`, `--kv-streaming off`, `strata.engine_env` `parallel_stack` + `gdn_stack` and `"undeclared_tool_calls": "call"`; qualified on 2026-12-05 under the owner's override (`"Override the 4/90 miss: v0.2.27 PRO and route become current; v0.2.23 becomes the rollback"`) of its 4/90 A/B misses against `v0.2.23`, with every gate of its requalify chain passing, then placed as qualified alternate when the owner made Qwen4 current; rollback
  [`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0.json),
  the `v0.2.23` + `19.3.0` four-slot DFlash2 profile; the `v0.2.13` tuned-pack alternate
  [`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3.json)
  ([ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/qualification.json))
  stays qualified as a non-current alternate (owner decision 2026-11-27: `"List it again as a qualified PRO alternate"`); the `v0.2.16` tuned-pack draft
  [`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0.json)
  missed 17 of 90 checks against the `v0.2.13` tuned pack, was not overridden, and stays unqualified with a `"Not qualified"` blocker (`b8b6f6b`); the `v0.2.22`, `v0.2.16` and `v0.2.13` four-slot DFlash2 profiles
  [`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1.json),
  [`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0.json)
  and [`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3.json)
  and the `v0.2.12` four-slot DFlash2 and tuned-pack profiles
  [`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0.json)
  and [`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0.json)
  join the `v0.2.11` four-slot DFlash2 and batch-MTP profiles in earlier qualified history; the `v0.2.13` standard-pack `--draft-conf 0.55` draft (`df2conf055`, withdrawn before install with a `"Not qualified"` blocker at `b2e9730`), the `v0.2.12` two-pass arm
  [`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpgt-parking-strata0.2.12-omp18.18.0`](profiles/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpgt-parking-strata0.2.12-omp18.18.0.json),
  the `v0.2.11` quality-first one-slot `IQ3_S`, one-slot `UD-Q5_K_XL` and six-expert `DeepSeek V4.1-Flash IQ2_XS` drafts, the `v0.2.11` four-slot `UD-Q4_K_XL` screen and the `v0.2.9` `UD-IQ4_XS` / `NVFP4-QAD` model candidates stay unqualified drafts)
- RTX 5090, `rtx5090-win-a`:
  [`win11-rtx5090-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`](profiles/win11-rtx5090-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4.json)
  (**current**; unchanged from 2026-12-05 — Qwen4-35B-A3B Ultra on stock `v0.2.27` with `strata-q4-lite` `0.1.74` and OMP `19.4.4`, 131,072 tokens, int8 K/V, PLE `Q8_0`, MTP Auto `--spec 2`, Loop and vision off, one live sequence with no conversation cache, `--vram-reserve 1536`; first qualification, no rollback),
  [`win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5`](profiles/win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5.json)
  (**qualified alternate** for 1M context on stock `v0.2.28` with `strata-q4-lite` `0.1.75.1` and OMP `19.4.5`, 1 slot; qualified 2026-12-06; 131K stays current because 1M slows decoding here),
  [`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.27-omp19.4.4`](profiles/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.27-omp19.4.4.json)
  (**qualified alternate** for 262K context; the `v0.2.23` 262K choices on stock `v0.2.27` and engine `0.1.73` — `setup_args.kv_streaming: "off"`, `strata.kv_grow: true`, `--kv-grow`, `strata.engine_env` `gdn_stack` and a 34 GiB available-RAM start floor — with the Coder model at revision `bba88856f8c3c0c9e40e45f82d05e228b814ac43`; qualified on 2026-12-05 under the owner's override (`"Override the 5/88 miss: v0.2.27 262K becomes current; v0.2.23 262K becomes the rollback; the v0.2.23 131K stays the qualified alternate"`) of its 5/88 A/B misses against `v0.2.23`, with every gate passing after G10 and G18/G18L reruns, then placed as qualified alternate when the owner made Qwen4 current; the host's Docker Desktop and WSL, which run its production NInfer container, must be stopped, and after WSL restarts that container must be recreated by the owner's pinned relaunch script or returned through the owner's fleet controller; rollback
  [`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0`](profiles/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0.json),
  the `v0.2.23` + `19.3.0` 262K profile, while the `v0.2.22`, `v0.2.13` and `v0.2.12` 262K profiles
  [`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1`](profiles/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1.json),
  [`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3`](profiles/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3.json)
  (which passed all 88 checks in its version A/B against `v0.2.12` and published at `d3c96fb`) and
  [`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0`](profiles/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0.json) join earlier qualified history; the `v0.2.13` `STRATA_SPEC_COST=1` (`spec_cost`, `...-envgc-...`) arm missed 3 of 88 checks against `v0.2.13` `envg` and 2 of 88 in three replacement pairs with about one 4x largest-gap spike per three cold starts, was not adopted by the owner, and stays an unqualified draft with a `"Not qualified"` blocker at `b2e9730`, alongside the `v0.2.12` two-pass arm
  [`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0`](profiles/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0.json),
  which failed G18 when its long-session session never compacted in 40 read turns, and the uninstalled `v0.2.9` fallback `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-strata0.2.9-omp18.15.0`; the `v0.2.16` 262K draft
  [`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.16-omp19.0.0`](profiles/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.16-omp19.0.0.json)
  failed G15 after the owner overrode its 10/88 A/B misses against `v0.2.13`, so the owner kept `v0.2.13` current at the time (`"Keep v0.2.13 262K as the 5090's current release; v0.2.16 131K qualifies as an alternate"`) and the draft stays unqualified with a `"Not qualified"` blocker at `b8b6f6b`),
  [`win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0`](profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0.json)
  (qualified 131K Coder alternate on stock `v0.2.23` — not requalified on `v0.2.27`; the `v0.2.27` 131K Coder draft stays a draft; starts with Docker Desktop and WSL running, production container stopped by the fleet controller; rollback
  [`win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1`](profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1.json), while [`win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0`](profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0.json), [`win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3`](profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3.json), [`win11-rtx5090-coder-iq1m-131k-strata0.2.12-omp18.18.0`](profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.12-omp18.18.0.json) and [`win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0`](profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0.json) are earlier qualified history and [`win11-rtx5090-coder-iq1m-131k-strata0.2.11-omp18.16.0`](profiles/win11-rtx5090-coder-iq1m-131k-strata0.2.11-omp18.16.0.json) stays an unqualified draft after failing G15 twice) and
  [`win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3`](profiles/win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3.json)
  (qualified, non-current full-model IQ3_S 131K low-RAM resident alternate; stock's planner pick for this host, keeping 11,616 expert slots in VRAM at 22.04 GiB and 29.77 GiB of experts page-locked in RAM; in its report-only screen against `v0.2.13` Coder IQ1_M 131K it measured cold decode `1.046` at 8K, `1.093` at 32K, `1.071` at 100K and `1.094` on warm 32K vs `0.763` at the empty prompt, queue decode `1.086 / 1.086`, per-request `1.134 / 1.129`, TPOT p50 `0.881 / 0.885`, throughput `w1` `1.059` and `w3` `0.917`, TTFT p50 `1.528` at 512 tokens and `1.122` at 32K, and prefill `0.61-0.95`, with `58/60` vs Coder `54/60` on the earlier private quality set, then passed every gate in its owner-decided requalify chain at `6e2dda2` (`"Qualify full-model IQ3_S 131K: prune old [rtx5090-win-a] roots for disk, then run its main gates"`) after deleting five superseded RTX 5090 roots for disk (`C:` `98.1 -> 156.6 GiB` free); the full-model IQ3_S 262K low-RAM screen draft `...-iq3s-262k-lowram-kvvram-kvgrow-envg-...` (`"Also screen IQ3_S at 262K"`) passed install and was refused on first start with `"strata.kv_grow: elastic K/V line absent from this start's engine-log interval"`, staying an unqualified draft with a `"Not qualified"` blocker at `b2e9730`)
- RTX 3090 + RTX 4090, `rtx3090-win-a`:
  [`win11-rtx3090-qwen4-balanced-pleq8-mtp-131k-strata0.2.27-omp19.4.4`](profiles/win11-rtx3090-qwen4-balanced-pleq8-mtp-131k-strata0.2.27-omp19.4.4.json)
  (**current**; unchanged from 2026-12-05 — Qwen4-35B-A3B Balanced on the RTX 3090 alone, the RTX 4090 is not used by this lane, on stock `v0.2.27` with `strata-q4-lite` `0.1.74` and OMP `19.4.4`, 131,072 tokens, int8 K/V, PLE `Q8_0`, MTP Auto `--spec 2`, Loop and vision off, one live sequence with no conversation cache, `--vram-reserve 1536`; first qualification, no rollback),
  [`win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5`](profiles/win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5.json)
  (**qualified alternate** for 1M context on the RTX 3090 alone on stock `v0.2.28` with `strata-q4-lite` `0.1.75.1` and OMP `19.4.5`, 1 slot; qualified 2026-12-06; 131K stays current because 1M slows decoding here). Pair Qwen3.8 262K alternate and rollback:
  [`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.27-omp19.4.4`](profiles/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.27-omp19.4.4.json)
  (qualified alternate; Qwen3.8 IQ3_S on the RTX 4090 + RTX 3090 at 262K with the `--draft-conf 0.5` DFlash2 drafter on stock `v0.2.27`; qualified on 2026-12-05 under the owner's override of its 1/96 A/B miss against `v0.2.23`, with every gate of its requalify chain passing), rollback
  [`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0`](profiles/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0.json);
  the `v0.2.16` `--draft-conf 0.5` profile
  [`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0`](profiles/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0.json)
  moves to earlier qualified history.
  Earlier pair history on `rtx3090-win-a`: the `v0.2.22` draft
  [`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.22-omp19.2.1`](profiles/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.22-omp19.2.1.json)
  missed 38 of 96 A/B checks against the `v0.2.16` profile and stays not qualified, with a `"Not qualified"` blocker and no gate run; the `v0.2.13` `df2conf05` profile
  [`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`](profiles/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3.json)
  and the `v0.2.12` `env86gt` and `env86g` profiles
  [`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0`](profiles/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0.json)
  and [`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.12-omp18.18.0`](profiles/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.12-omp18.18.0.json),
  the `v0.2.11` and `v0.2.10` `df2` profiles and the `v0.2.10` `pw2` `env86g` MTP profile are earlier qualified history; the `v0.2.13` `env86gt` and `env86gts` drafts carry `"Not qualified"` blockers at `b2e9730` and stay unqualified alongside the `v0.2.12` W4A8 arm
  [`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gw-strata0.2.12-omp18.18.0`](profiles/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gw-strata0.2.12-omp18.18.0.json)
  and the `v0.2.8` stock-residency roles draft.
- Mac Studio client:
  [`client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5`](routes/client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5.json)
  (**current** by owner's decision of 2026-12-06; local port 18193; G23 passed 2026-12-07; ledger `draft` until its server profile's suite/CI and not-applicable receipts are bound; stock-settings route
  [`client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-strata0.2.28-omp19.4.5`](routes/client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json)
  on local port 18192 also passed G23 on 2026-12-06 and stays `draft`; rollback
  [`client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`](routes/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json),
  qualified 2026-12-06 on local port 18191, rolling back in turn to
  [`client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`](routes/client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4.json)),
  [`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4.json)
  (**qualified alternate** for the PRO's four-slot 262K DFlash2 profile; rollback
  [`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0.json);
  the `v0.2.13` `df2tuned` alternate route
  [`client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3`](routes/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3.json)
  ([ledger](releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json))
  stays qualified; the `v0.2.16` tuned-pack route
  [`client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0`](routes/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0.json)
  never ran G23 because its server profile did not qualify, and carries a `"Not qualified"` blocker at `b8b6f6b`; the `v0.2.22`, `v0.2.16` and `v0.2.13` `df2` routes
  [`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1.json),
  [`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0.json)
  and [`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3.json),
  the `v0.2.12` `df2` and `df2tuned` routes and the `v0.2.11` `df2` route are earlier qualified history; the `v0.2.12` two-pass route draft
  [`client-rtxpro6000-262k-df2-pledirect-kvvram-envpgt-strata0.2.12-omp18.18.0`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpgt-strata0.2.12-omp18.18.0.json)
  stays unqualified)

What these ledgers establish, and what they do not:

- **New-release discovery is separate.** The [v0.2.28 + OMP 19.4.5 campaign](releases/campaigns/v0.2.28+omp19.4.5.json)
  stays `running`: its four Qwen4 1M rows (PRO 1M four-slot, Studio→PRO 1M four-slot route, RTX 5090 1M and RTX 3090
  1M) are `qualified`, and its five Qwen3.8 rows are `blocked` ("not requalified": this tuple requalified only the
  Qwen4 1M lanes, so the `v0.2.27` Qwen3.8 lanes stay the qualified alternates).
  The [v0.2.27 + OMP 19.4.4 campaign](releases/campaigns/v0.2.27+omp19.4.4.json)
  qualifies the three 131K Qwen4-35B-A3B lanes (RTX PRO 6000 Ultra, RTX 5090 Ultra, RTX 3090 Balanced), the 131K Qwen4
  Mac Studio route, the PRO `slots4-df2` DFlash2 lane, the RTX 5090 262K `kvvram-kvgrow-envg` lane, the Studio→PRO
  `df2` route and the pair `df2conf05` lane; its RTX 5090 131K Coder draft row stays blocked (not requalified, by
  decision).
  The [v0.2.23 + OMP 19.3.0 campaign](releases/campaigns/v0.2.23+omp19.3.0.json)
  is `complete`: its PRO `slots4-df2` DFlash2, RTX 5090 262K `kvvram-kvgrow-envg`, RTX 5090 131K Coder, pair
  `df2conf05` and Studio→PRO `df2` route rows are all `qualified` (`68a0a52`). The
  [v0.2.22 + OMP 19.2.1 campaign](releases/campaigns/v0.2.22+omp19.2.1.json) stays `running` with four of its five rows
  qualified (`6917557`; its pair row failed its A/B); stock `v0.2.17`-`v0.2.21` were never drafted here. The
  [v0.2.16 + OMP 19.0.0 campaign](releases/campaigns/v0.2.16+omp19.0.0.json) stays `running` with four of its five rows
  qualified (its RTX 5090 262K row failed G15); stock `v0.2.14` and `v0.2.15` were never drafted here. The
  [v0.2.13 campaign](releases/campaigns/v0.2.13.json) and the
  [v0.2.12 campaign](releases/campaigns/v0.2.12.json) (`916f1d9`) are `complete` across all five rows, the
  [v0.2.11 campaign](releases/campaigns/v0.2.11.json) stays `running` with four of its five rows qualified (`01b4d9b`;
  its RTX 5090 131K row failed G15 twice), while earlier campaigns
  ([v0.2.10](releases/campaigns/v0.2.10.json), [v0.2.9](releases/campaigns/v0.2.9.json),
  [v0.2.8](releases/campaigns/v0.2.8.json), [v0.2.7](releases/campaigns/v0.2.7.json),
  [v0.2.3](releases/campaigns/v0.2.3.json) and [v0.2.1](releases/campaigns/v0.2.1.json)) are complete across all five
  rows; the next campaign drafts each lane from the newest qualified profile across its listed variant families in
  `scripts/campaign.py` `LANES` (`610be03`, `f3fed60`, `c7ba6c4`, `d10e538`, `01b4d9b`, `916f1d9`). See the
  [campaign lifecycle and prepared host commands](docs/OPERATIONS.md#release-campaigns-op10-discovery--op11-host-owned-qualification).
- **Ledger counts and receipts.** Each qualified local ledger has 21 pass and 3 not applicable (the OpenUncensored Qwen4 server ledgers stay `draft` until suite/CI receipts G00–G06 and not-applicable receipts G22, G23 server-side and G25 are bound; their route ledgers stay `draft` until those server ledgers qualify);
  G22 (images), G23 (remote clients) and G25 (runtime comparison) are not applicable to these local, text-only
  profiles. The `v0.2.28` + `19.4.5` Qwen4 1M commits (`9a3bb75`, `216147a`, `b5044c4`, `e735e78`, `6e1f858`,
  `83e1c1e`, `397b170`, `3b51488`, `b09a3c4`, `10f556e`, window fixes `2107f0c` and `1102888`, `c661605` campaign,
  `780dddb` dropping the unrun 512K fallback and one-slot drafts, `b09f00f` and `debd80f` publication, `12dff86`
  qualification; hosted CI at `780dddb`, run `47611359465`) are on PR
  [alphastorm/omp-strata#109](https://github.com/alphastorm/omp-strata/pull/109)
  ([measurements](docs/MEASUREMENTS.md#strata-v0228-windows-2026-12-06-stock-omp-1945-qwen4-1m),
  [decision](docs/DECISION.md), [Qwen4 1M results](docs/QWEN4_CONTEXT.md)). The `v0.2.27` + `19.4.4` admission commits
  (`f9c244b`, `27290b0`, `69f8819`, `55229b3`, `6642cf4`, `37ef867`, `dcd9f95`, `4b885e7`, `9f4f4cd`, `b4f04db`,
  `24fad7b`, `a56c4d4`, `7f07f45`, `c102faf`, `659c71a`, `ce51872`, `e26d91f`) and window fixes (`0740838` + `ac1a4ff`,
  `1905be2`, `8c684db`, `7d74f26`, `d16faa7`, `260ac6b`, `57da483` + `e7c6194`, `231545f`, each with a regression test
  that fails without it) are on PR
  [alphastorm/omp-strata#107](https://github.com/alphastorm/omp-strata/pull/107) ([measurements](docs/MEASUREMENTS.md), [decision](docs/DECISION.md); the `v0.2.23` runs
  at `a8707cb`, qualified at `68a0a52`, the `v0.2.22` runs, qualified at `6917557`, the `v0.2.16` runs at `395aefa`,
  `99ef483` and `7b0c091`, qualified at `fd65c73`, and the `v0.2.13` runs at `2af52b8`, `8ab88b0`, `d3c96fb`,
  `d0c2e28`, `6e2dda2` and `440fa1b` stay in their ledgers). Each Qwen3.8 lane ran three interleaved cold-start pairs
  (`A1 B1 B2 A2 A3 B3`, reporting `B / A` geometric means, with `A` the lane's `v0.2.23` profile). The owner's rule
  makes a profile current only if every real-host gate passes and no paired metric is more than 5% worse; overrides
  are explicit owner decisions, quoted verbatim. The Qwen4 lanes are first qualifications (no predecessor, no A/B): a
  complete same-session measurement, then the main chain. Before the windows (2026-12-05 03:06Z) the lead decided that
  after a clean paired version miss the PRO window would still run its main chain and the Studio route's G23, and the
  RTX 5090 window its 262K main, in the same hold or custody; the miss stays the record and promotion needs the owner's
  override. The pair was outside that decision, and the RTX 5090 131K Coder lane was not requalified (`v0.2.23` 131K
  stays the qualified alternate). Each requalify run exits 1 when any coding-evaluator attempt fails; gate verdicts
  are separate. A complete-gate rerun (same installed root, its own chain name) supplies new evidence for the named
  gates; the failed receipts stay published.
  - **2026-12-06 Qwen4 1M windows (`v0.2.28` + OMP `19.4.5`; owner authorized all three hosts at once):**
    - **RTX PRO 6000 (`rtxpro6000-win-a`; host lock; the owner's console session stayed signed in and untouched; the
      voice tenant's and OCR containers already exited, left as found):** measurement (02:58-03:18Z) put all 10,240
      experts in VRAM (23.27 GiB), PLE table locked in RAM (20.3 GiB), prefill chunk `1024 -> 256`, VRAM reserve
      `1536 -> 3420 MiB`, mixers state arena `6,869.7 MiB` for 4 slots; reached `1,048,056` prompt tokens (`239.7 s`
      TTFT, `4,389` tok/s prompt reading, `181.3` tok/s decode). Paired comparison against 131K (03:18-03:23Z, report
      only) beat 131K on prompt reading (`1.553 / 1.546 / 1.609` at 8K / 32K / 100K) and single-request decode
      (`1.040 / 1.021 / 1.156`); 2 and 4 concurrent requests overlapped (decoding without the MTP drafter per
      [Niko1221/Strata#8220](https://github.com/Niko1221/Strata/issues/8220)). Requalify chain (03:25-04:01Z) passed
      every gate except G19 (the Windows multi-slot config-write race, fixed at `2107f0c`); Studio route G23 and
      `launch-omp` smoke passed (04:02:43-04:04:16Z); after another tenant's host-lock hold, the G19 complete-gate
      rerun passed (04:43:49-04:44:55Z, `47` uncached tokens). Scored G24 `15/18`, pilot `5/6`. Owner decision
      2026-12-06: `"1M four-slot becomes current with its Studio route; [the owner's Studio launcher] moves to that
      route (today's route stays as the rollback)"`.
    - **RTX 5090 (`rtx5090-win-a`; one fleet-custody window; production NInfer down 02:59:28Z-04:46:25Z; full
      restoration verified 04:48:40Z: new `"WSL integration ... provisioned"` line at 04:31:01Z, fleet return to
      Fleet/unreserved generation 29, production health 200; no session before or after):** measurement (03:00-03:22Z)
      put `9468` experts in VRAM (`21.89 GiB`) and `772` in pinned host memory (`1.38 GiB`), PLE locked in RAM
      (`20.3 GiB`), VRAM reserve `1536 -> 2906 MiB` (upstream risk
      [Niko1221/Strata#8171](https://github.com/Niko1221/Strata/issues/8171) did not occur); reached `1,048,056` prompt
      tokens (`413.4 s` TTFT, `2,547` tok/s prompt reading, `38.8` tok/s decode). Paired comparison (03:22-03:28Z)
      showed faster prompt reading (`2.282 / 2.289 / 2.088`) and slower decode (`0.764 / 0.709 / 0.607`). Requalify
      chain (03:29-04:24Z) passed every gate; scored G24 `15/18`, pilot `6/6`. Owner decision 2026-12-06: `"Alternate;
      131K stays current (keeps today's decoding speed)"`.
    - **RTX 3090 (`rtx3090-win-a`; host lock; no session before or after; RTX 4090 unused):** measurement
      (03:01-04:29Z) put `7675` experts in VRAM (`14.44 GiB`) and `2565` in pinned host memory (`3.76 GiB`), PLE locked
      in RAM (`20.3 GiB`), VRAM reserve `1536 -> 2906 MiB`; reached `1,048,056` prompt tokens (`2,169.3 s` TTFT, `484`
      tok/s prompt reading, `8.1` tok/s decode). Paired comparison (04:29-04:46Z) showed decode at about a third of
      131K (`0.335 / 0.325 / 0.332`). Requalify chain (04:48-08:11Z, `3 h 24 min`: G17 cold read `29 min`, G18L
      `62 min`, G24 `65 min`) passed every gate; scored G24 `15/18`, pilot `5/6`. Owner decision 2026-12-06:
      `"Alternate; 131K stays current"`.
    - **G24 per task on all three 1M lanes:** `bugfix-a`, `bugfix-b`, `multifile-regression`, `long-context` and
      `continuation` `3/3`; `tool-loop` `0/3` (the same task the 131K qualifications failed: PRO `0/3`, RTX 3090 `0/3`,
      RTX 5090 `1/3`).
  - **RTX PRO 6000 (`rtxpro6000-win-a`; host lock).** A first window (03:08Z) ended when the host bugchecked (`0x139`)
    during stock `tools/mtp_pack.py` in the install step; the owner approved a retry, which installed cleanly. Nobody
    was signed in for the retry windows; the voice tenant's Docker engine was down and stayed as found.
    - **Qwen4 Ultra (current, first qualification):** measurement (04:37-04:44Z) put all 10,240 experts resident in
      VRAM (23.27 GiB) with PLE `Q8_0` 160,003,086 rows; prompt reading was `3,768 / 3,810 / 3,546` tokens/s at
      8K / 32K / 100K and decode `288.8 / 304.3 / 241.4` tokens/s; a repeated 32K prompt was read again in full
      (8.65 s). The main chain (04:46-05:15Z) passed every gate except G14 (the counting prompt and the eval-tool side-effect check, fixed
      at `7d74f26` and `d16faa7`); the G14 complete-gate rerun passed (05:25:43-05:26:43Z). Scored G24 was `15/18`;
      pilot `5/6`. The Qwen4 Studio route passed G23 (06:08:32-06:09:16Z, `launch-omp` smoke rc 0).
    - **Four-slot DFlash2 `v0.2.27` vs `v0.2.23` (qualified alternate):** A/B (ended 04:02:35Z) missed 4 of 90 checks:
      four concurrent short requests time to first token p50 `1.852` `[1.507, 2.055, 2.049]` (`0.309 s -> 0.579 s`)
      while p95 (`1.196 / 1.218 s`) and max (`1.399 / 1.408 s`) held; two-request TPOT max `1.058`; four-request
      largest output gap p95 `1.129` and max `1.257` (one pair). Level: throughput `0.9998 / 0.9950 / 0.9985`
      (`c1/c2/c4`), per-request `0.975-1.023`, TTFT p50 `c1/c2` `0.998 / 0.995`, TPOT p50 `0.976-1.028`, cold prefill
      8K / 32K / 100K `0.998 / 0.998 / 0.998`, request walls `0.963-1.005`. Owner decision 2026-12-05: `"Override the
      4/90 miss: v0.2.27 PRO and route become current; v0.2.23 becomes the rollback"`; then Qwen4 became current, so
      this lane is a qualified alternate. Its requalify chain (04:03-04:22Z) passed every gate (G10, the tracer, G12,
      G13, G14, G14q, G15, G16-G20 with G18L, G26 and G21); scored G24 was `14/18`, pilot `5/6`. The Qwen3.8 Studio
      route's first G23 attempt (04:22Z) failed in 36 s because its client root had no pinned OMP client; after
      fetching it, G23 passed (04:35:52-04:36:47Z): tunnel TTFT `0.138 s`, `launch-omp` smoke rc 0.
  - **RTX 5090 (`rtx5090-win-a`; one fleet-custody window).** Production NInfer was down 03:32:29Z-05:58:58Z and
    restored fully: a new `"WSL integration ... provisioned"` line at 05:57:19Z, fleet return straight to
    Fleet/unreserved generation 19, and production health 200 at 05:58:58Z (no session before or after).
    - **Qwen4 Ultra (current, first qualification):** measurement (04:59-05:03Z) put all 10,240 experts resident
      (23.27 GiB); prompt reading `3,415 / 3,444 / 3,324` tokens/s at 8K / 32K / 100K, decode `306.2 / 302.3 / 255.8`
      tokens/s. The main chain (05:04-05:34Z) passed every gate except G14 and G20 (a smoke reply without the nonce);
      the G14/G14q/G20 complete-gate rerun passed (05:41-05:43Z). Scored G24 was `15/18`; pilot `6/6`.
    - **262K `envg` `v0.2.27` vs `v0.2.23` (qualified alternate):** A/B (03:50:59-04:00:21Z) missed 5 of 88 checks:
      single-request largest output gap p50 `1.222` `[0.995, 1.737, 1.055]`, p95 `1.432`, max `1.451`
      (`12.9-13.2 ms -> 16.3-19.8 ms`; three concurrent requests `0.998-1.004`); a repeated 32K prompt's first token
      `1.081` (A `55.1 / 66.9 / 53.7 ms`, B `67.4 / 55.0 / 67.4 ms`; prompt time `38-40 ms` in both). Level:
      throughput `w1` `1.0075` / `w3` `1.0012`, per-request `1.0097 / 0.9969`, TTFT p50 `1.0245 / 0.9980`, TPOT p50
      `0.9902 / 1.0029`, cold prefill 8K / 32K / 100K `0.9997 / 1.0076 / 0.9994`. Owner decision 2026-12-05: `"Override
      the 5/88 miss: v0.2.27 262K becomes current; v0.2.23 262K becomes the rollback; the v0.2.23 131K stays the
      qualified alternate"`; then Qwen4 became current, so this lane is a qualified alternate. Requalify chains: the
      first (04:02-04:24Z) passed every gate except G10 (the logon-screen `LogonUI.exe` / `dwm.exe` graphics clients,
      fixed at `0740838` + `ac1a4ff`); the second (04:35-04:56Z) passed every gate except G18 (0 compactions from
      partial reads, fixed at `260ac6b`); of three G18/G18L complete-gate reruns, the first failed G18 again, the
      second (after `260ac6b`) passed G18 and failed G18L (`calc.py` not fixed after compaction), and the third
      (05:51:33-05:55:53Z) passed both. Scored G24 was `17/18` (second chain); pilot `5/6`.
  - **RTX 3090 + RTX 4090 (`rtx3090-win-a`; host lock; no session).**
    - **Qwen4 Balanced on the RTX 3090 (current, first qualification):** the first measurement's start was refused by
      the tier check (lowercase `tier balanced`, fixed at `8c684db`); measurement (04:43-04:51Z) put 9,994 experts in
      VRAM (17.85 GiB) and 246 in pinned host memory (0.35 GiB); prompt reading `1,263.5 / 1,270.1 / 1,175.7` tokens/s
      at 8K / 32K / 100K, decode `133.9 / 131.4 / 106.0` tokens/s. The main chain (04:53-06:04Z) passed every gate
      except G14; the G14 complete-gate rerun passed (06:06:57-06:09:11Z). Scored G24 was `15/18`; pilot `5/6`.
    - **Pair `--draft-conf 0.5` `v0.2.27` vs `v0.2.23`:** engine `0.1.73`'s stage order and start lines were measured
      first (03:24-03:41Z; configured order kept, layers 0-23 / 24-47, `"cards in stage order: GPU 1, then GPU 0"`,
      admitted at `1905be2`). A/B (03:50-04:17Z) missed 1 of 96 checks: single-request largest output gap p50 `1.063`
      `[0.691, 1.222, 1.419]` (`32.8 -> 35.3 ms`; its p95 and max improved, `48.2 -> 44.2` and `50.0 -> 45.1 ms`).
      Level: throughput `0.986 / 1.003`, TTFT p50 `0.998 / 0.998`, TPOT p50 `1.012 / 0.989`, cold prefill
      8K / 32K / 100K / 200K `0.996 / 0.998 / 0.9995 / 0.9996`. Owner decision 2026-12-05: `"Override the 1/96 miss:
      run the v0.2.27 pair main now (about 45–70 min); it becomes current only if every gate passes"`.
      The pair requalify chain under that override (06:12-06:57Z) passed every gate (G10, the tracer, G12, G13, G14,
      G14q, G15, G16-G20 with G18L, G26 and G21); scored G24 was `17/18`; pilot `5/6`. No session before or after; idle
      census at the end (GPU 185 / 0 MiB, 120.1 GiB available). The `v0.2.27` pair profile is the pair host's qualified
      Qwen3.8 alternate; the RTX 3090 Qwen4 Balanced profile stays current there.

  The `v0.2.16` windows filed [Niko1221/Strata#6308](https://github.com/Niko1221/Strata/issues/6308) (the pair's cold
  prompt reads 6-12% slower after the MMQ kernels' removal) and
  [Niko1221/Strata#6316](https://github.com/Niko1221/Strata/issues/6316) (the first answer after the server restarts a
  stopped engine can ignore the conversation); nothing in engine `0.1.73` addresses [Niko1221/Strata#6583](https://github.com/Niko1221/Strata/issues/6583) (the pair's cold-prefill gap), `#6308` or `#6316`.
- **Stock `v0.2.28` (Qwen4 1M) and OMP `19.4.5`.** Stock `v0.2.28` (annotated tag object
  `ea6895db0092dc6fbc6c08c2b8fe5e8cab3fee30` -> commit `e654c31512de7dce66cd767c210ffb28d8e26fb9`, Control `0.1.75.0`,
  published `2026-12-05T09:01:02Z`), Windows CUDA 13 engine component
  `strata-q4-lite-0.1.75.1-windows-x86_64-cuda-cuda13.tar.gz` (`613,451,733` bytes, SHA-256
  `09c07620d847c1baa2b82956fbd83fad15fd3d1831e06f42c0945c7934c5ab10`, `engine-component.json` SHA-256
  `88c1672f600cb39c937aad4e8f1650341429a460cfb89294616ceb8b5e03a68b`, public build `ecd2427a19c2+cuda13.0`, reviewed by
  its 38-path source diff in [UPSTREAM.md](docs/UPSTREAM.md#stock-strata-v0228-qwen4)), and stock OMP `19.4.5` (tag
  `v19.4.5` -> `0c829830874b67f7e2a7759126e42890ca4d44c3`, published `2026-12-05T20:09:08Z`; `windows-x64` `321,810,176`
  bytes, `darwin-arm64` `292,868,400` bytes):
  - **1M context and slots.** Stock gates `1,048,576`-token context and parallel slots on installed engine `0.1.75` or
    newer. Model, PLE `Q8_0` table, MTP sidecar and Windows wheel lock are unchanged from `v0.2.27`. Batch slots are
    pinned in the stock config (`parallel`: 4 on PRO, 1 elsewhere; OMP's in-flight limit equals the slot count);
    overlapping requests decode without the MTP drafter
    ([Niko1221/Strata#8220](https://github.com/Niko1221/Strata/issues/8220)); the engine keeps its expert usage profile
    under the integration root (`STRATA_HOME`).
  - **OMP `19.4.5`.** Changes nothing this integration renders or relies on: request wire, compaction settings,
    provider slots, subagent routing and every rendered config key and CLI flag are as in `19.4.4` (only
    browser/computer tool prompt text changed; [UPSTREAM.md](docs/UPSTREAM.md#stock-omp-1945-surface)). Like stock OMP
    `19.3.0` and newer, OMP compacts a default session at `690,000` tokens on a 1M window (`b5044c4`).
  - **Window fixes (each with a regression test that fails without it).** `2107f0c` (G19 starts its first two turns at
    once on multi-slot profiles; on Windows the second client's rewrite of the shared isolated OMP configuration raced
    the first with `"WinError 5"` on replace; configuration installs now take one lock and skip files whose bytes are
    already current) and `1102888` (private host paths are redacted in every separator spelling so tracebacks referencing
    the host's Python cannot trip hygiene). The unrun one-slot PRO comparison profile and the RTX 5090 / RTX 3090 512K
    fallbacks were removed (`780dddb`).
- **Stock `v0.2.27`, Qwen4-35B-A3B and OMP `19.4.4`.** Stock `v0.2.27` (annotated tag object
  `34cc0545e31fbb88199d5c4df54ca1b42ac39350` -> commit `117c554a849ee34b46be7055de552d32fb1aa2b1`, published
  2026-12-04T20:03:19Z) and stock OMP `19.4.4` (tag `v19.4.4` -> `a9fcb2a51bc7fc9f35796d872ade47c9298e114e`, published
  2026-12-04T19:07:14Z; `windows-x64` 321,485,568 bytes, `darwin-arm64` 292,505,904 bytes) were still the newest stable
  releases at 2026-12-05 03:55Z ([UPSTREAM.md](docs/UPSTREAM.md#stock-strata-v0227),
  [UPSTREAM.md](docs/UPSTREAM.md#stock-qwen4-35b-a3b-family-strata-v0227),
  [UPSTREAM.md](docs/UPSTREAM.md#stock-omp-1944-surface)):
  - **Qwen4-35B-A3B (`strata-q4-lite` `0.1.74`).** The standalone stock program `strata-q4-lite.exe` (published on
    `v0.2.26`; build `4b13772d7b0a`, 590,268,886 bytes, SHA-256 `11ed1b77…`) serves `strata-engine/Qwen4-35B-A3B-Strata`
    at revision `e41f3637798568c4e0f7844bf14c217bbbe0f69e` on one card with one live sequence, 131,072-token context,
    int8 K/V, PLE table `Q8_0`, stock MTP Auto (`--spec 2`), Loop and vision off and `--vram-reserve 1536` on WDDM.
  - **Qwen3.8 (`strata-engine` `0.1.73`).** Windows CUDA 13 `strata-engine` `0.1.73` (published on `v0.2.25`; build
    `5fc48465d8f7+cuda13.0`, `strata-engine-0.1.73-windows-x86_64-cuda-cuda13.tar.gz`, 513,439,435 bytes, SHA-256
    `565f9ef0…`) behaves like `0.1.70` on every path these lanes use; setup writes the same config as `v0.2.23`, and
    drafting, draft packs, draft vocabulary, model pins and server start lines are unchanged.
  - **OMP `19.4.4`.** The wire, transport attempts, session fields and `agent_end` are unchanged. Stock now probes the
    loopback provider with `GET /v1/models` before a turn (not an inference turn); the fixed context grew to 7,829
    tokens on macOS, so G13 and G18 force compaction at 13,000 tokens and G17 reserves 8,896 tokens of overhead; stock
    no longer reaps a print invocation's `cmd &` jobs, so bounded evaluation phases own their process tree. G24 is
    reported on this client, not like-for-like with `19.3.0`.
  - **Window fixes.** `0740838` + `ac1a4ff` (headless logon-screen `LogonUI.exe` / `dwm.exe` full-path match no longer
    counted as a tenant; any other graphics client still is), `1905be2` (engine `0.1.73` stage-order contract),
    `8c684db` (Qwen4 lowercase `tier balanced` start check), `7d74f26` (G14/G16 count OMP `eval` tool runs of the
    side-effect script), `d16faa7` (G14 slot-fill and follow-up prompts), `260ac6b` (G18 asks to `"Read all of"` each
    part so 19.4's `path:-N` selector does not leave reads short of compaction), `57da483` + `e7c6194` (first-qualification
    client route and Qwen4 Studio route draft) and `231545f` (G21 publication counts `strata-q4-lite.exe` for engine
    memory peaks).
- **Stock `v0.2.23` and OMP `19.3.0` change how OMP is isolated, not the lanes' choices.** Each `v0.2.23` profile
  keeps its predecessor's stock setup choices on stock `v0.2.23` (annotated tag object
  `3cc9d598dcf98b7e7efd3cc706d818c97fceb292` -> commit `4560d03793482ef367294cfbd86a4df8d5679e72`, published
  2026-11-27T18:43:32Z; app 0.2.23, Control and the Windows and Mac `strata-engine` 0.1.70) and stock OMP `19.3.0`
  (`828ffec8b1250c7da95df78d6ce27857ae9a8df7`, published 2026-11-29T00:31:19Z); both were still the newest stable
  releases at 2026-11-29 08:01Z ([UPSTREAM.md](docs/UPSTREAM.md#stock-strata-v0223),
  [UPSTREAM.md](docs/UPSTREAM.md#stock-omp-1930-surface)):
  - **Setup and start.** Setup writes the same config as `v0.2.22` on all four lanes, and the server start contract
    is unchanged for these lanes (argv, environment, both conversation-cache flag rules, readiness, endpoints, API key
    and the crash-loop stop at three deaths in 600 s).
  - **Engine `0.1.70`.** The Windows CUDA 13 component (build `ebda56cbaa19+cuda13.0`,
    `strata-engine-0.1.70-windows-x86_64-cuda-cuda13.tar.gz`, 494,708,298 bytes) is `0.1.69` plus a CPU `dot_x4`
    default, the Windows GGUF-in-place resident stage-pool fix, an opt-in fused-expert diagnostic (off) and an `sm_75`
    default; NVIDIA defaults, arch defaults, fused-tile rules and every pinned environment group are byte-identical.
    Its build commit does not resolve in the public upstream, so the source review is not a source-to-binary
    attestation and native startup observations remain required. Every drafting and model pin is unchanged.
  - **OMP `19.3.0`.** The wire, transport attempts, provider-slot worker protocol and 3 s grace, natives extraction
    path, print/RPC end signal and session format are unchanged. In auto mode a fresh OMP can read or create a
    machine-wide credential key in the user's OS vault, so every OMP launch now runs with `OMP_AUTH_ENCRYPT=0`
    ([SECURITY.md](docs/SECURITY.md)); `--preset` is refused, and the Codex floor is `0.172.0`. The fixed context grew
    to 7,228 tokens on macOS, so G13 and G18 force compaction at 12,000 tokens and G17 reserves 8,346 tokens of
    overhead. Stock's `async.printWake: true` (print waits for its own background jobs) is accepted, so G24, pilot and
    quickstart figures are reported, not like-for-like with `19.2.1`.
- **Stock `v0.2.22` changes how start proves each lane, not the lanes' choices.** Each `v0.2.22` profile keeps its
  `v0.2.16` or `v0.2.13` predecessor's stock setup choices on stock `v0.2.22` (tag object
  `a6f14f067fc4a2be660284039b33234937cbf555` peeling to `b28ca95e3e6847f2d5e317994f253b66716deeaa`, published
  2026-11-25T18:52:49Z; app 0.2.22, Control and engines 0.1.69) and stock OMP `19.2.1`
  (`b55cd1bb664d8ab46ddc77f2a34eb47555dbf1ac`, published 2026-11-25T17:10:03Z). Layout and setup invocation are
  unchanged since `v0.2.16`, and every lane's stock-generated config is unchanged
  ([UPSTREAM.md](docs/UPSTREAM.md#stock-strata-v0222), [UPSTREAM.md](docs/UPSTREAM.md#stock-omp-1921-surface)):
  - **Start.** Stock's server now sizes a RAM conversation cache when the config sets none; no lane pins
    `--conversation-cache-mib`, so the PRO gets 48,640 MiB and the pair 25,344 MiB, while on the RTX 5090 the stock
    size stays under 8,192 MiB and the engine keeps its own default (4,352 MiB at 262K, 3,584 MiB at 131K). The server
    also sets `STRATA_ROUTE_TAIL_SKIP=0` when the config env does not name it and `OMP_NUM_THREADS` to the pool workers
    on the PRO. The start checks admit exactly these stock values.
  - **Engine `0.1.69`.** The Windows CUDA 13 component (build `a5bfe0369bfb+cuda13.0`,
    `strata-engine-0.1.69-windows-x86_64-cuda-cuda13.tar.gz`, 494,711,524 bytes) keeps the stage order. For the pair's
    `v0.2.22` draft, the `sm_86` table is stock's 18 variables (the id keeps `env86gt`); two-card splits arm a CPU prefill share by default,
    and fused prompt kernels start at 3,072-token chunks (1,024 before). Three engine deaths within 600 s on one server
    process now stop restarts (HTTP 503); the gate sequences stay below that, and G15 reruns use a fresh server. New
    key-checked routes `/v1/models/{id}` and `/models/{id}` are probed by G13 (no key or wrong key 401, correct key
    200). The DFlash2 drafter, window, confidence, packs, vocabulary and start lines are unchanged.
  - **RTX 5090 Coder re-pin.** Stock moved the Coder model to revision `bba88856f8c3c0c9e40e45f82d05e228b814ac43`
    (shard 1 29,608,446,496 bytes with a new sha256; shard 2 unchanged), and the `v0.2.22` RTX 5090 profiles follow it.
  - **OMP `19.2.1`.** The chat wire, rendered keys and defaults are unchanged. HTTP 500 is no longer replayed after
    transport retries (6 requests, not 12). The fixed context grew to 6,793 tokens, so G13 and G18 force compaction at
    11,000 tokens and G17 allows 7,900 tokens of overhead. Because the launcher sets `providers.maxInFlightRequests`,
    every OMP run that reaches Strata starts a per-user provider-slot worker that exits about 3 s after its last client
    (3.0-3.1 s measured on Windows); clients sharing an OMP home join a live worker, and the gates allow exactly that
    worker and nothing else.
- **Stock `v0.2.16` changes how install and start prove each lane, not the lanes' choices.** Each `v0.2.16` profile
  keeps its `v0.2.13` predecessor's stock setup choices on stock `v0.2.16` (tag `acdcf162fd4af0e566b4d4bbc49f71c4c14e350a`
  peeling to `64524fb9fc82222ddce554c0643b64f056ec8366`, published 2026-11-18T21:57:34Z) and stock OMP `19.0.0`
  (`57771ae562b9345e0579bceb2d68d585e3e6927e`, published 2026-11-19T00:02:14Z)
  ([UPSTREAM.md](docs/UPSTREAM.md#strata-v0216-setup-and-start-path-review-engine-0162),
  [UPSTREAM.md](docs/UPSTREAM.md#stock-omp-1900-surface)):
  - **Layout.** Stock moved into `engine/ app/ terminal/ docs/ tools/`: setup is `terminal/setup.py`, the server
    `terminal/serve/server.py` and the engine folder `terminal/engine`. `install` materializes the terminal layout for
    `v0.2.16` profiles and keeps `v0.2.13` and older rollback roots flat.
  - **Setup.** Stock setup's own package install needs its offline stamp, so setup now runs without
    `STRATA_NO_ACQUIRE`; pip stays offline through `PIP_NO_INDEX`, and the engine/MTP guards and the DFlash2
    prohibition stay (`ad7f00c`). Setup no longer uses llama.cpp, so `v0.2.16` profiles pin no llama.cpp archive.
  - **Engine `0.1.62`.** The Windows CUDA 13 component (build `1d295787b365+cuda13.0`,
    `strata-engine-0.1.62-windows-x86_64-cuda-cuda13.tar.gz`, 487,452,901 bytes) runs prompt experts on Strata's own
    fused int8 kernels on every NVIDIA card class these lanes use; llama.cpp's MMQ kernels are gone from the Windows archive, and the pair's
    `sm_86`/`sm_89` cards joined that class. Stock's `sm_86` table dropped `STRATA_ADAPT_NOWAIT` for repeatable output,
    so the pair's `env86gt` group follows the `0.1.62` table (8 variables) plus the GDN stack and two-pass selection.
    Engine env pins are reviewed per engine release (`ENGINE_ENV_REVIEWED_ENGINES` now includes `0.1.62`), and GDN
    tensor-core numerics are not bit-exact upstream.
  - **Start.** Four-slot PRO starts print `[strata] Drafting: DFlash2, one guess window per request slot (spare rows
    only)`, and every DFlash2 start prints the draft vocabulary line. The start check requires the exact set of lines
    (with `draft_vocab.bin (the default)` on these English-locale hosts) and reads `--draft-conf` from the engine's
    `engine started:` argv.
  - **Undeclared tool calls.** New `v0.2.16` profiles pin `"undeclared_tool_calls": "call"` (owner decision
    2026-11-12). `install` writes it with stock `write_config` and verifies the generated config. Stock exposes the
    setting on neither `/config` nor `/props`, so the proof is the config file's identity.
  - **Display GPU.** A profile-declared display GPU now tolerates up to 4,096 MiB of foreign use (owner decision,
    `014090a`); every other GPU keeps the 1,500 MiB limit, and compute processes stay refused.
  - **OMP `19.0.0`.** The chat wire is unchanged. The launcher renders `composer.predictions` false (interactive answers
    would otherwise send an extra request per turn), `launch.enabled` false (no service-mode daemon outliving OMP),
    `spelling.autocomplete` off and a fixed `PI_AI_CODEX_CLIENT_VERSION` (which stops a startup npm version fetch), and
    disables the foreign providers `ssh-json` and `ssh-config`. OMP keeps a per-session change journal,
    `changes.jsonl`, beside each session.

  The `v0.2.13` RTX 5090 262K profile qualified on 2026-11-09 at `d3c96fb` (every gate passing including G15 and
  G18L, G24 **16/18**) is earlier qualified history, and the full-model IQ3_S 131K low-RAM alternate stays the
  `v0.2.13` profile qualified at `6e2dda2` (**11,616** expert slots in VRAM at **22.04 GiB** and **29.77 GiB** of
  experts page-locked in RAM; [UPSTREAM.md](docs/UPSTREAM.md#rtx-5090-low-ram-screen-planning)). Each rollback's
  per-gate figures are in the table below.
- **The pair keeps stock roles with the RTX 4090 as Main, manual split 24 with stage weight trim, direct PLE reads, `--draft-conf 0.5` and two-pass selection on engine `0.1.73`.**
  On `rtx3090-win-a`, engine `0.1.62` keeps the configured stage order under `--gpu-roles` (measured 07:23-07:30Z on
  2026-11-19 and admitted at `b43b2bd`, following `0.1.59` at `6eb9f05`): `--gpu-roles 0=main,1=helper` stages the
  RTX 3090 (GPU 1) first on layers 0-23 and the RTX 4090 (GPU 0) last on layers 24-47 at pinned manual split 24
  (`strata.setup_args.layer_split: "24"`), with `strata.trim_stage_weights: true` (`--trim-stage-weights`,
  [OPERATIONS.md](docs/OPERATIONS.md#stock-stage-weight-trim)), `strata.ple_io: "direct"` (`--ple-io direct`, keeping
  the 26.8 GiB PLE table on direct SSD reads and the conversation cache enabled),
  `strata.engine_env` `env86gt` ([Niko1221/Strata#3313](https://github.com/Niko1221/Strata/issues/3313)), stock DFlash2
  drafting alone (`strata.drafting: "dflash2"`, packed offline during `install` by stock `dflash2_pack.py` from the
  pinned `incoai/Qwen3.8-Flash-Next-DFlash2` revision `a22a1744e85c17364dcc54a6a420af7135d4c7f6` `config.json` and
  `model.safetensors`, with no start-time fetch or silent MTP fallback;
  [UPSTREAM.md](docs/UPSTREAM.md#stock-dflash2-pair-arm-v0210--0156)), and `strata.drafting_args` pinning
  `{"--draft-conf": "0.5"}` (`df2conf05`, stock's slot-step value for the pair's per-card slots, which stock cannot
  compute on a split; [UPSTREAM.md](docs/UPSTREAM.md#reviewed-dflash2-confidence-pins)). The pair's first `v0.2.16`
  start refused with `"stock drafting: exactly one --draft required in the started engine argv"` because the
  started-argv parser consumed the space after the valueless `--trim-stage-weights`; `e730509` fixed the parser with a
  regression test. The owner's console session was logged off with consent at 07:15:29Z for that window. The
  rollback is the `v0.2.16` `df2conf05` profile; the `v0.2.13` `df2conf05` profile (`440fa1b` at `7c2d25e`), the
  `v0.2.12` `env86gt` and `env86g-parking` profiles, the `v0.2.11` and `v0.2.10` `df2` profiles and the `v0.2.10`
  `pw2` `env86g` MTP profile are earlier qualified history. The `v0.2.22` `df2conf05` draft (missed 38/96 A/B checks;
  no gate ran), the `v0.2.13` `env86gt` and `env86gts` (`STRATA_QSA_SPLIT_ATTN=1`) drafts (`b2e9730`), the `v0.2.12`
  `env86gw` (`STRATA_IQ4_W4A8=2`) draft, the `v0.2.8` stock-residency draft, the held `v0.2.7` roles draft (PLE in
  RAM), the unmeasured `v0.2.7` default-split draft, and the `v0.2.3` default and split-32 drafts stay unqualified
  ([decision](docs/DECISION.md)). For `v0.2.23`, engine `0.1.70`'s stage order and start lines were measured first
  (2026-11-29 06:30-06:36Z): configured order kept, CUDA0 (RTX 3090) layers 0-23 with an 18.73 GiB expert cache and
  CUDA1 (RTX 4090) 24-47 with 17.14 GiB, 77% of the experts resident, DFlash2 alone with `--draft-conf 0.5` and the
  default draft vocabulary, conversation cache 25,344 MiB of 128 GiB, tail skip at the stock default 0, the split's
  CPU prefill share armed and fused prompt kernels from 3,072-token chunks, all identical to `v0.2.22`.
  For `v0.2.27`, engine `0.1.73`'s stage order and start lines were measured first (2026-12-05 03:24-03:41Z; admitted
  at `1905be2`): configured order kept, layers 0-23 / 24-47, with the stock line `"cards in stage order: GPU 1, then
  GPU 0"`.
- **Remote use.** Through the tunnel on the current tuned OpenUncensored Qwen4 Studio route
  (`client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5`, port 18193; G23
  passed on 2026-12-07 at 00:40Z, tunnel TTFT (time to first token) 5.37 s for the first request right after a 1M ladder request, resume 0.58 s client / 0.85 s tunnel /
  0.92 s server restart; ledger `draft`), on its qualified `v0.2.28` Qwen4 Ultra 1M four-slot rollback route
  (`client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`, port 18191; G23 passed on 2026-12-06,
  04:02:43-04:04:16Z, tunnel TTFT 0.253 s, `launch-omp` smoke rc 0), on the Ultra 1M route's `v0.2.27` 131K Qwen4
  rollback route (`client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`; G23 passed on 2026-12-05,
  06:08:32-06:09:16Z, `launch-omp` smoke rc 0) and on the qualified `v0.2.27` Qwen3.8 four-slot DFlash2 alternate route
  (`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4`; first attempt at 04:22Z failed in 36 s
  because the client root had no pinned OMP client; after fetching it, G23 passed 04:35:52-04:36:47Z with tunnel TTFT
  **0.138 s** and `launch-omp` smoke rc 0). Its qualified `v0.2.23` DFlash2 rollback route (G23 on 2026-11-29,
  07:14-07:16Z: missing key refused before launch, wrong key HTTP 401, health RTT 4.96-5.58 ms, tunnel TTFT **0.138 s**,
  a tunnel drop failing the turn in flight, server and client restart recall, resume 0.63 s (tunnel) / 0.52 s (client)
  / 1.12 s (server), the provider-slot worker exiting 3.195 s after the client, and a `launch-omp` smoke returning rc
  0) and the `v0.2.13` tuned-pack alternate route (G23 on 2026-11-09, published `8ab88b0`: health RTT 6.1-6.8 ms,
  stream TTFT **0.181 s**, and `ROUTE OK` smoke) stay qualified; the `v0.2.22` DFlash2 route (G23 on 2026-11-27,
  15:54-15:56Z, tunnel TTFT `0.141 s`), `v0.2.16` DFlash2 route (`99ef483`, tunnel TTFT `0.179 s`), `v0.2.13` DFlash2
  route (`2af52b8`, stream TTFT `0.217 s`), `v0.2.12` `df2` route (`243290e`, stream TTFT `0.247 s`), `v0.2.12`
  `df2tuned` route (`2560f77`, stream TTFT `0.317 s`) and `v0.2.11` `df2` route (`b812df9`, stream TTFT `0.270 s`) are
  earlier qualified history ([`docs/REMOTE.md`](docs/REMOTE.md)).
- **Quality-first comparison drafts only.** On the PRO, the one-slot `IQ3_S`
  ([`win11-rtxpro6000-iq3s-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0`](profiles/win11-rtxpro6000-iq3s-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0.json)),
  one-slot Unsloth `UD-Q5_K_XL` quantization
  ([`win11-rtxpro6000-ud-q5kxl-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0`](profiles/win11-rtxpro6000-ud-q5kxl-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0.json))
  and six-expert `DeepSeek-V4.1-Flash-1017` `IQ2_XS`
  ([`win11-rtxpro6000-dsv41-iq2xs-262k-experts6-strata0.2.11-omp18.16.0`](profiles/win11-rtxpro6000-dsv41-iq2xs-262k-experts6-strata0.2.11-omp18.16.0.json),
  separate pinned `strata-dsv41` engine archive, one text conversation and no disk conversation cache) profiles stay
  comparison-only drafts after the 2026-11-06–07 22-task quality-first comparison kept the four-slot `IQ3_S` DFlash2
  incumbent; no gate receipt or inherited qualification is claimed
  ([decision](docs/DECISION.md#update-2026-11-07-quality-first-comparison-on-the-pro-keeps-the-four-slot-iq3_s-incumbent),
  [DeepSeek review](docs/UPSTREAM.md#deepseek-v41-flash-comparison-admission),
  [Qwen one-slot review](docs/UPSTREAM.md#pro-quality-first-one-slot-comparison-admissions)).
- **Not supported.** Images, servers on other operating systems, durable engine state, multiple tenants, fleets
  (no fleet route is published), other DeepSeek sets/layouts and other client routes; every profile other than the qualified ones above remains
  a draft or a rollback installation. Beside the `v0.2.27` RTX 5090 131K Coder draft (not requalified, by decision) and
  the three `v0.2.11` quality-first PRO drafts above, the `v0.2.22` pair
  drafts carrying `"Not qualified"` blockers (`b8b6f6b` — the RTX 5090 262K `envg` draft that failed G15, the PRO
  `df2tuned` tuned-pack draft that missed 17/90 A/B checks and was not overridden, and its Studio `df2tuned` route,
  which never ran G23), the five `v0.2.13`
  drafts carrying `"Not qualified"` blockers (`b2e9730` — the pair `env86gt` draft that missed 6/96 A/B checks on one
  32K request and `env86gts` `STRATA_QSA_SPLIT_ATTN=1` draft that missed 2/96 checks with targeted cold decode at
  `1.003 < 1.02`, the RTX 5090 `envgc` `STRATA_SPEC_COST=1` draft that missed 3/88 checks and 2/88 in replacement pairs
  and the full-model IQ3_S 262K low-RAM `...-iq3s-262k-lowram-kvvram-kvgrow-envg-...` draft whose first start refused
  when `--kv-grow`'s elastic K/V line was absent, and the PRO `df2conf055` `--draft-conf 0.55` standard-pack draft
  withdrawn before install), the `v0.2.12` PRO two-pass server and route drafts (`envpgt`, missed 3/96 A/B checks), the
  `v0.2.12` RTX 5090 two-pass draft (`envgt`, failed G18), the `v0.2.12` pair W4A8 draft (`env86gw`, missed cold TTFT,
  32K decode and inter-token gap in its A/B), the PRO `v0.2.11` `UD-Q4_K_XL` comparison screen (slower than the v0.2.11
  IQ3_S profile in every measured workload: single-request decode 0.85-0.91x, total throughput 0.73-0.84x) and `v0.2.9`
  `UD-IQ4_XS` and `NVFP4-QAD` model candidates (and their routes, while a 30-task Terminal-Bench comparison has not run),
  the `v0.2.11` RTX 5090 131K profile (failed G15 twice), and the RTX 5090 `v0.2.9` `kvvram-kvgrow` fallback
  (uninstalled) stay unqualified drafts.

### Current profile results

Per gate, for the Qwen4-35B-A3B 1M (`v0.2.28`), Qwen4-35B-A3B 131K (`v0.2.27`) and qualified Qwen3.8 alternate local
lanes ([measurements](docs/MEASUREMENTS.md),
[2026-12-06 Qwen4 1M measurements](docs/MEASUREMENTS.md#strata-v0228-windows-2026-12-06-stock-omp-1945-qwen4-1m),
[2026-12-05 windows measurements](docs/MEASUREMENTS.md#strata-v0227-windows-2026-12-05-stock-omp-1944),
[2026-11-29 windows measurements](docs/MEASUREMENTS.md#strata-v0223-windows-2026-11-29-stock-omp-1930),
[2026-11-26 windows measurements](docs/MEASUREMENTS.md#strata-v0222-windows-2026-11-26-stock-omp-1921),
[2026-11-19 windows measurements](docs/MEASUREMENTS.md#strata-v0216-windows-2026-11-19-stock-omp-1900),
[2026-11-09 windows measurements](docs/MEASUREMENTS.md#strata-v0213-windows-2026-11-09-stock-omp-18183),
[decision](docs/DECISION.md)). Figures come from each release's published receipts and evidence (including
complete-gate reruns where those ran).

#### Qwen4 1M (`v0.2.28` + OMP `19.4.5`, 2026-12-06)

| Area | RTX PRO 6000, Qwen4 Ultra 1M 4-slot (`v0.2.28`; rollback) | RTX 5090, Qwen4 Ultra 1M (`v0.2.28`; qualified alternate) | RTX 3090, Qwen4 Balanced 1M (`v0.2.28`; qualified alternate) |
|---|---|---|---|
| Typed tool loop (read/glob/edit/bash) through stock OMP → stock Strata | pass | pass | pass |
| Live prefix reuse in a session (lost on engine restart) | pass: 13 continuations with engine-reported reuse | pass: 12 continuations with engine-reported reuse | pass: 12 continuations with engine-reported reuse |
| Interleaved conversations | pass: A resumes after B; 47 uncached tokens on the controlled continuation (each session kept its own slot), no conversation cache, not an exact-output claim | pass: A resumes after B; 9045 uncached tokens on the controlled continuation, no conversation cache (one slot), not an exact-output claim | pass: A resumes after B; 8995 uncached tokens on the controlled continuation, no conversation cache (one slot), not an exact-output claim |
| Requests at once | 4 batch slots (`parallel: 4`; OMP subagents run concurrently; overlapping requests decode without the MTP drafter per [Niko1221/Strata#8220](https://github.com/Niko1221/Strata/issues/8220)) | 1 slot (`parallel: 1`; OMP subagents queue) | 1 slot (`parallel: 1`; OMP subagents queue) |
| Loopback, API key, fail-closed client, local-only routing, with an egress guard for OMP's startup catalog fetch | pass (0 non-loopback / 4,670 ETW events, 1 compaction) | pass (0 non-loopback / 3,936 ETW events, 1 compaction) | pass (0 non-loopback / 4,436 ETW events, 1 compaction) |
| Engine or client restart, then continue from OMP's transcript (an engine restart re-prefills it; no state restoration) | pass, including G15 and G18L (G16 29.1 s, G20 28.5 s, G21 28.7 s, lowest available RAM 134.51 GiB in G19 / 133.24 GiB in G18L, G15 recall 28.7 s (idle kill), 29.0 s (mid-generation kill), G10 133.69 GiB available RAM, 118.74 GiB Windows commit headroom of a 219.70 GiB limit) | pass, including G15 and G18L (G16 31.6 s, G20 31.6 s, G21 31.9 s, lowest available RAM 6.75 GiB in G19 / 5.98 GiB in G18L, G15 recall 32.1 s (idle kill), 31.0 s (mid-generation kill), G10 7.29 GiB available RAM, 5.77 GiB Windows commit headroom of a 77.15 GiB limit) | pass, including G15 and G18L (G16 47.2 s, G20 47.2 s, G21 47.5 s, lowest available RAM 84.22 GiB in G19 / 83.43 GiB in G18L, G15 recall 54.8 s (idle kill), 55.3 s (mid-generation kill), G10 84.49 GiB available RAM, 69.42 GiB Windows commit headroom of a 135.69 GiB limit) |
| Context window (1,048,576 tokens; OMP sees 1,047,552): exact limit, near-limit tool turns, explicit overflow (G17) | pass (near-limit task 150.6 s) | pass (near-limit task 226.6 s) | pass (near-limit task 1393.0 s) |
| OMP compaction (reduced threshold and production long session, G18; default 690,000-token ceiling at 1M) | pass, with OMP's speculative compaction off (production 1 / reduced-threshold 6 compactions) | pass, with OMP's speculative compaction off (production 1 / reduced-threshold 6 compactions) | pass, with OMP's speculative compaction off (production 1 / reduced-threshold 6 compactions) |
| Cancelling a *queued* request | pass | pass | pass |
| Tool call cut off mid-arguments (G04) | pass: stock Strata and stock OMP refuse the unfinished call | pass: stock Strata and stock OMP refuse the unfinished call | pass: stock Strata and stock OMP refuse the unfinished call |
| Six-task coding evaluation, 18 scored attempts (G24; reported on OMP `19.4.5`) | 15/18 (pilot 5/6, batch wall 745 s; `tool-loop` 0/3) | 15/18 (pilot 6/6, batch wall 1218 s; `tool-loop` 0/3) | 15/18 (pilot 5/6, batch wall 3919 s; `tool-loop` 0/3) |
| Guarded install and QUICKSTART example alongside earlier tuples (G26) | pass (install 55.3 s, start 30.9 s) | pass (install 36.5 s, start 34.7 s) | pass (install 111.0 s, start 51.2 s) |

#### Qwen4 131K (`v0.2.27` + OMP `19.4.4`, 2026-12-05)

| Area | RTX PRO 6000, Qwen4-35B-A3B Ultra (`v0.2.27`; rollback of Ultra 1M) | RTX 5090, Qwen4-35B-A3B Ultra (`v0.2.27`; **current**) | RTX 3090, Qwen4-35B-A3B Balanced (`v0.2.27`; **current**) |
|---|---|---|---|
| Typed tool loop (read/glob/edit/bash) through stock OMP → stock Strata | pass | pass | pass |
| Live prefix reuse in a session (lost on engine restart) | pass: 12 continuations with engine-reported reuse | pass: 12 continuations with engine-reported reuse | pass: 12 continuations with engine-reported reuse |
| Interleaved conversations | pass: A resumes after B; 9044 uncached tokens on the controlled continuation, no conversation cache (one sequence; read again in full), not an exact-output claim | pass: A resumes after B; 9047 uncached tokens on the controlled continuation, no conversation cache (one sequence; read again in full), not an exact-output claim | pass: A resumes after B; 8986 uncached tokens on the controlled continuation, no conversation cache (one sequence; read again in full), not an exact-output claim |
| Requests at once | one at a time (no batch slots; OMP subagents queue) | one at a time (no batch slots; OMP subagents queue) | one at a time (no batch slots; OMP subagents queue) |
| Loopback, API key (including `/status`, `/v1/telemetry`, `/tool-media/`, `/v1/models/{id}`, `/models/{id}` and the `v0.2.27` `/completion` and `/v1/` POST targets), fail-closed client, local-only routing, with an egress guard for OMP's startup catalog fetch | pass (0 non-loopback / 4,228 ETW events, 1 compaction) | pass (0 non-loopback / 5,608 ETW events, 1 compaction) | pass (0 non-loopback / 3,611 ETW events, 1 compaction) |
| Engine or client restart, then continue from OMP's transcript (an engine restart re-prefills it; no state restoration) | pass, including G15 and G18L (G16 8.4 s, G20 8.4 s, G21 8.6 s, lowest available RAM 179.12 GiB in G19 / 179.12 GiB in G18L, G15 recall 9.4 s (idle kill), 9.5 s (mid-generation kill), G10 179.61 GiB available RAM, 176.23 GiB Windows commit headroom of a 219.70 GiB limit) | pass, including G15 and G18L (G16 7.2 s, G20 7.2 s, G21 7.4 s, lowest available RAM 37.51 GiB in G19 / 37.52 GiB in G18L, G15 recall 10.1 s (idle kill), 8.6 s (mid-generation kill), G10 38.03 GiB available RAM, 36.51 GiB Windows commit headroom of a 77.15 GiB limit) | pass, including G15 and G18L (G16 16.2 s, G20 15.7 s, G21 16.1 s, lowest available RAM 117.43 GiB in G19 / 117.45 GiB in G18L, G15 recall 20.7 s (idle kill), 20.5 s (mid-generation kill), G10 117.87 GiB available RAM, 102.59 GiB Windows commit headroom of a 135.69 GiB limit) |
| Context window (131,072 tokens on all three Qwen4 lanes): exact limit, near-limit tool turns, explicit overflow (G17; on OMP `19.4.4` G17 reserves 8,896 tokens of overhead) | pass (near-limit task 39.4 s) | pass (near-limit task 38.7 s) | pass (near-limit task 114.3 s) |
| OMP compaction (reduced threshold and production long session, G18; on OMP `19.4.4` the fixed context grew to 7,829 tokens on macOS, so G13 and G18 force compaction at 13,000 tokens) | pass, with OMP's speculative compaction off (production 1 / reduced-threshold 7 compactions) | pass, with OMP's speculative compaction off (production 1 / reduced-threshold 5 compactions) | pass, with OMP's speculative compaction off (production 1 / reduced-threshold 6 compactions) |
| Cancelling a *queued* request | pass | pass | pass |
| Tool call cut off mid-arguments (G04) | pass: stock Strata and stock OMP refuse the unfinished call | pass: stock Strata and stock OMP refuse the unfinished call | pass: stock Strata and stock OMP refuse the unfinished call |
| Six-task coding evaluation, 18 scored attempts (G24; reported on OMP `19.4.4`, not like-for-like with `19.3.0`) | 15/18 (pilot 5/6, batch wall 738 s) | 15/18 (pilot 6/6, batch wall 773 s) | 15/18 (pilot 5/6, batch wall 1554 s) |
| Guarded install and QUICKSTART example alongside earlier tuples (G26) | pass (install 49.3 s, start 12.7 s) | pass (install 36.6 s, start 12.8 s) | pass (install 108.9 s, start 22.8 s) |

#### Qualified Qwen3.8 alternate results

| Area | RTX PRO 6000, 4-slot DFlash2 (`df2`) + PLE direct + KV VRAM + envpg (`v0.2.27`, 2026-12-05; `v0.2.23` `df2` rollback and `v0.2.13` `df2tuned` alternate in parens) | RTX 5090, 262K Coder, KV VRAM + KV grow + envg (`v0.2.27`, 2026-12-05; `v0.2.23` rollback in parens) | RTX 5090, 131K Coder alternate (`v0.2.23`, 2026-11-29) and full-model IQ3_S 131K low-RAM alternate (`v0.2.13`, 2026-11-09); `v0.2.22` Coder rollback in parens |
|---|---|---|---|
| Typed tool loop (read/glob/edit/bash) through stock OMP → stock Strata | pass | pass | pass (Coder and IQ3_S low-RAM alternate) |
| Live prefix reuse in a session (lost on engine restart) | pass: 12 continuations with engine-reported reuse (`v0.2.23` `df2` rollback: 12; `v0.2.13` `df2tuned` alternate: 12) | pass: 12 continuations with engine-reported reuse (`v0.2.23` rollback: 13) | pass: 13 continuations, engine-reported on Coder (IQ3_S low-RAM alternate: 12; `v0.2.22` Coder rollback: 13) |
| Interleaved conversations | pass: A resumes after B; 48 uncached tokens on the controlled continuation, 23 parks (48,896 MiB conversation cache sized by stock's server; `v0.2.23` `df2` rollback: 48 uncached tokens, 35 parks, 48,384 MiB cache; `v0.2.13` `df2tuned` alternate: 48 uncached tokens, 34 parks), not an exact-output claim | pass: A resumes after B; 48 uncached tokens on the controlled continuation, 17 parks (4,096 MiB conversation cache; `v0.2.23` rollback: 48 uncached tokens, 28 parks, 4,096 MiB cache), not an exact-output claim | pass: A resumes after B; 48 uncached tokens on the controlled continuation, 41 parks on Coder (3,584 MiB cache on Coder; IQ3_S low-RAM alternate: 46 uncached tokens, 29 parks, 2,304 MiB cache; `v0.2.22` Coder rollback: 48 uncached tokens, 31 parks, 3,584 MiB cache), not an exact-output claim |
| Requests at once | up to 4, decoded together with per-slot DFlash2 drafters (`strata.drafting: "dflash2"`; tuned pack at `--draft-conf 0.55` on the `v0.2.13` `df2tuned` alternate) | one at a time | one at a time |
| Loopback, API key (including `/status`, `/v1/telemetry`, `/tool-media/`, `/v1/models/{id}`, `/models/{id}` and the `v0.2.27` `/completion` and `/v1/` POST targets), fail-closed client, local-only routing, with an egress guard for OMP's startup catalog fetch | pass (0 non-loopback / 2,096 ETW events, 1 compaction; `v0.2.23` `df2` rollback: 0 non-loopback / 2,953 ETW events, 1 compaction; `v0.2.13` `df2tuned` alternate: 0 non-loopback / 6,068 ETW events, 2 compactions) | pass (0 non-loopback / 3,429 ETW events, 1 compaction; `v0.2.23` rollback: 0 non-loopback / 2,497 ETW events, 1 compaction) | pass (0 non-loopback / 2,575 ETW events, 1 compaction on Coder; IQ3_S low-RAM alternate: 0 non-loopback / 3,737 ETW events, 2 compactions; `v0.2.22` Coder rollback: 0 non-loopback / 4,490 ETW events, 1 compaction) |
| Engine or client restart, then continue from OMP's transcript (an engine restart re-prefills it; no state restoration) | pass, including G15 and G18L (G16 18.5 s, G20 18.5 s, G21 18.8 s, lowest available RAM 116.50 GiB in G19 / 117.42 GiB in G18L, G15 recall 17.4 s (idle kill), 17.2 s (mid-generation kill), G10 130.60 GiB available RAM, 86.16 GiB Windows commit headroom of a 219.70 GiB limit, PLE on direct SSD reads, KV in VRAM; `v0.2.23` `df2` rollback: G16 18.8 s, G20 18.8 s, G21 19.1 s, G15 recall 18.1 s (idle kill), 17.8 s (mid-generation kill), G10 124.98 GiB available RAM, 77.96 GiB Windows commit headroom; `v0.2.13` `df2tuned` alternate: readiness 31.1-31.3 s, G15 recall 44.5 s (idle kill), 44.5 s (mid-generation kill), G10 127.83 GiB available RAM, 83.85 GiB Windows commit headroom) | pass, including G15 and G18L (G16 15.5 s, G20 16.1 s, G21 15.7 s, lowest available RAM 7.86 GiB in G19 / 8.61 GiB in G18L, G15 recall 17.3 s (idle kill), 14.9 s (mid-generation kill), G10 12.28 GiB available RAM, 11.48 GiB Windows commit headroom of a 77.15 GiB limit; `v0.2.23` rollback: G16 15.2 s, G20 15.6 s, G21 15.4 s, G15 recall 15.3 s (idle kill), 13.7 s (mid-generation kill), G10 12.63 GiB available RAM, 10.88 GiB Windows commit headroom) | pass on Coder and IQ3_S low-RAM alternate, including G15 and G18L (G16 14.7 s, G20 14.6 s, G21 14.9 s, lowest available RAM 6.88 GiB in G19 / 7.12 GiB in G18L, G15 recall 26.4 s (idle kill), 26.8 s (mid-generation kill), G10 10.93 GiB available RAM, 10.57 GiB Windows commit headroom of a 77.15 GiB limit on Coder; IQ3_S low-RAM alternate: readiness 25.4-27.7 s, G15 recall 22.4 s (idle kill), 20.8 s (mid-generation kill), G10 8.34 GiB available RAM, 10.41 GiB Windows commit headroom; `v0.2.22` Coder rollback: G16 14.6 s, G20 14.6 s, G21 14.8 s, G15 recall 27.6 s (idle kill), 25.4 s (mid-generation kill), G10 11.17 GiB available RAM, 10.74 GiB Windows commit headroom) |
| Context window (262,144 tokens on the RTX PRO 6000 and RTX 5090 262K; 131,072 on the RTX 5090 131K alternates): exact limit, near-limit tool turns, explicit overflow (G17; 8,896 tokens of overhead on OMP `19.4.4`, 8,346 on `19.3.0`) | pass (near-limit task 22.9 s; `v0.2.23` `df2` rollback: 22.1 s; `v0.2.13` `df2tuned` alternate: 24.9 s) | pass (near-limit task 28.0 s; `v0.2.23` rollback: 25.7 s) | pass (near-limit task 14.0 s on Coder; IQ3_S low-RAM alternate: 16.7 s; `v0.2.22` Coder rollback: 14.5 s) |
| OMP compaction (reduced threshold and production long session, G18; 13,000 tokens on OMP `19.4.4` (7,829-token fixed context), 12,000 on `19.3.0` (7,228), 11,000 on `19.2.1` (6,793) and 10,000 on `19.0.0` (5,940)) | pass, with OMP's speculative compaction off (production 1 / reduced-threshold 1 compaction; `v0.2.23` `df2` rollback: production 1 / reduced-threshold 6 compactions; `v0.2.13` `df2tuned` alternate: production 1 / reduced-threshold 6 compactions) | pass, with OMP's speculative compaction off (production 1 / reduced-threshold 7 compactions; `v0.2.23` rollback: production 1 / reduced-threshold 5 compactions) | pass on Coder and IQ3_S low-RAM alternate, with OMP's speculative compaction off (production 1 / reduced-threshold 7 compactions on Coder; IQ3_S low-RAM alternate: production 1 / reduced-threshold 6 compactions; `v0.2.22` Coder rollback: production 1 / reduced-threshold 6 compactions) |
| Cancelling a *queued* request | pass, with all four slots generating | pass | pass |
| Tool call cut off mid-arguments (G04) | pass: stock Strata and stock OMP refuse the unfinished call | pass: stock Strata and stock OMP refuse the unfinished call | pass: stock Strata and stock OMP refuse the unfinished call |
| Six-task coding evaluation, 18 scored attempts (G24; reported on OMP `19.4.4`, not like-for-like with `19.3.0`) | 14/18 (pilot 5/6, batch wall 455 s; `v0.2.23` `df2` rollback: 15/18, tool-loop 0/3, pilot 5/6, batch wall 359 s; `v0.2.13` `df2tuned` alternate: 15/18, tool-loop 1/3, pilot 5/6, batch wall 485 s) | 17/18 (pilot 5/6, batch wall 547 s; `v0.2.23` rollback: 14/18, tool-loop 0/3, multifile-regression 2/3, pilot 6/6, batch wall 490 s) | 17/18 on Coder (tool-loop 2/3, pilot 4/6, batch wall 509 s) and 16/18 (tool-loop 1/3, pilot 6/6, batch wall 716 s) on IQ3_S low-RAM alternate (`v0.2.22` Coder rollback: 16/18, pilot 5/6, batch wall 550 s) |
| Guarded install and QUICKSTART example alongside earlier tuples (G26) | pass (install 13.5 s, start 22.9 s; `v0.2.23` `df2` rollback: install 14.2 s, start 23.4 s; `v0.2.13` `df2tuned` alternate: install 27.9 s, start 52.8 s; first install on v0.2.8 took 1,063.2 s) | pass (install 10.2 s, start 18.8 s; `v0.2.23` rollback: install 10.0 s, start 18.5 s; first install on v0.2.8 took 365.6 s) | pass (install 10.4 s, start 30.1 s on Coder; IQ3_S low-RAM alternate: install 37.6 s, start 57.5 s; `v0.2.22` Coder rollback: install 12.3 s, start 17.7 s; first install on v0.2.8 took 297.8 s) |

Pair Qwen3.8 262K (`rtx3090-win-a`) per-gate figures; every gate passed (G10, the tracer, G12, G13, G14, G14q, G15,
G16-G20 with G18L, G26 and G21):

| Gate | RTX 4090 + RTX 3090, 262K `df2conf05` (`v0.2.27`, 2026-12-05; qualified alternate) |
|---|---|
| Available RAM and commit headroom (G10) | 64.89 GiB available RAM, 28.70 GiB Windows commit headroom of a 135.69 GiB limit |
| Live prefix reuse (G12) | 12 continuations with engine-reported reuse |
| Loopback (G13) | 0 non-loopback / 2,468 ETW events, 1 compaction |
| Recall after an engine kill (G15) | 48.4 s (idle kill), 49.4 s (mid-generation kill) |
| Restart readiness | G16 41.2 s, G20 43.2 s, G21 40.7 s |
| Near-limit task (G17) | 72.7 s |
| OMP compaction (G18) | production 1 / reduced-threshold 5 compactions |
| Interleaved conversations (G19) | 48 uncached tokens on the controlled continuation, 28 parks, conversation cache 25,344 MiB |
| Lowest available RAM | 51.03 GiB in G19 / 50.52 GiB in G18L |
| Six-task coding evaluation (G24) | 17/18, pilot 5/6, batch wall 863 s |
| Guarded install (G26) | install 31.6 s, start 70.9 s |

<details>
<summary><strong>Earlier qualified profiles and rollbacks</strong></summary>

Every profile and client route ledger is listed in [`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md); the owner's
qualification decisions, retained failures, the G15 probe correction, the G16 predicate fix, the G18 fixture fix
and the OMP speculative-compaction setting are in [`docs/DECISION.md`](docs/DECISION.md), with full figures in
[`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md).

- **2026-11-29 — Strata `v0.2.23` + OMP `19.3.0` (`rtxpro6000-win-a` DFlash2, `rtx5090-win-a` 262K and 131K Coder, `rtx3090-win-a` pair `df2conf05`, Mac Studio route):**
  rollbacks for the `v0.2.27` Qwen3.8 alternates on the PRO (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0/qualification.json);
  G24 15/18, pilot 5/6, batch wall 359 s, G15 recall 18.1 s (idle kill) and 17.8 s (mid-generation kill), restart
  readiness G16 18.8 s, G20 18.8 s and G21 19.1 s, 124.98 GiB available RAM and 77.96 GiB G10 commit headroom), the
  RTX 5090 262K Coder (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0/qualification.json); G24
  14/18, pilot 6/6, batch wall 490 s, 34 GiB start floor, 4,096 MiB cache, G15 recall 15.3 s (idle kill) and 13.7 s
  (mid-generation kill), restart readiness G16 15.2 s, G20 15.6 s and G21 15.4 s, 12.63 GiB available RAM and
  10.88 GiB G10 commit headroom) and the Mac Studio client route
  ([`0.2.23 df2 route`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0.json),
  [ledger](releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0/qualification.json),
  tunnel TTFT 0.138 s); the same window's RTX 5090 131K Coder profile
  (`win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0/qualification.json); G24 17/18, pilot 4/6,
  batch wall 509 s, 34 GiB start floor, 3,584 MiB cache, G15 recall 26.4 s (idle kill) and 26.8 s (mid-generation
  kill), restart readiness G16 14.7 s, G20 14.6 s and G21 14.9 s, 10.93 GiB available RAM and 10.57 GiB G10 commit
  headroom) stays a qualified alternate on `rtx5090-win-a`, and its pair `df2conf05` profile
  (`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0/qualification.json);
  G24 15/18, pilot 5/6, batch wall 792 s, G15 recall 59.0 s (idle kill) and 57.0 s (mid-generation kill), restart
  readiness G16 51.9 s, G20 52.3 s and G21 52.1 s, 65.43 GiB available RAM and 29.13 GiB G10 commit headroom) is
  the rollback of the `v0.2.27` pair alternate, recorded under the `v0.2.23` windows
  ([measurements](docs/MEASUREMENTS.md#strata-v0223-windows-2026-11-29-stock-omp-1930),
  [decision](docs/DECISION.md#update-2026-11-29-strata-v0223-with-omp-1930-qualifies-on-every-host-and-the-studio-route-under-owner-overrides)).
- **2026-11-27 — Strata `v0.2.22` + OMP `19.2.1` (`rtxpro6000-win-a` DFlash2, `rtx5090-win-a` 262K and 131K Coder, Mac Studio route):**
  earlier qualified history on the PRO (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1/qualification.json);
  G24 15/18, pilot 5/6, batch wall 399 s, G15 recall 17.7 s (idle kill) and 17.6 s (mid-generation kill), restart
  readiness G16 18.8 s, G20 18.9 s and G21 19.3 s, 125.88 GiB available RAM and 78.75 GiB G10 commit headroom), the
  RTX 5090 262K Coder (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1`,
  [ledger](releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1/qualification.json); G24
  14/18, pilot 5/6, batch wall 448 s, 34 GiB start floor, 4,352 MiB cache, G15 recall 15.9 s (idle kill) and 13.9 s
  (mid-generation kill), restart readiness G16 14.6 s, G20 15.1 s and G21 15.3 s, 12.64 GiB available RAM and
  11.98 GiB G10 commit headroom) and the Mac Studio client route
  ([`0.2.22 df2 route`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1.json),
  [ledger](releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1/qualification.json),
  tunnel TTFT 0.141 s); the RTX 5090 131K Coder profile
  (`win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1`,
  [ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1/qualification.json); G24 16/18, pilot 5/6,
  batch wall 550 s, 34 GiB start floor, 3,584 MiB cache, G15 recall 27.6 s (idle kill) and 25.4 s (mid-generation
  kill), restart readiness G16 14.6 s, G20 14.6 s and G21 14.8 s, 11.17 GiB available RAM and 10.74 GiB G10 commit
  headroom) stays the rollback of the `v0.2.23` 131K Coder alternate; the same windows' pair draft missed its A/B and
  stays unqualified;
  [measurements](docs/MEASUREMENTS.md#strata-v0222-windows-2026-11-26-stock-omp-1921) and
  [decision](docs/DECISION.md#update-2026-11-27-strata-v0222-with-omp-1921-qualifies-on-the-pro-the-rtx-5090-262k-default-and-131k-alternative-and-the-studio-route-the-pair-stays-on-v0216).
- **2026-11-19 — Strata `v0.2.16` + OMP `19.0.0` (`rtxpro6000-win-a` DFlash2, `rtx5090-win-a` 131K Coder, `rtx3090-win-a` pair `df2conf05`, Mac Studio route):**
  earlier qualified history on the PRO (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0/qualification.json);
  G24 15/18, pilot 6/6, batch wall 395 s, G15 recall 20.4 s (idle kill) and 20.5 s (mid-generation kill) on its
  rerun, restart readiness G16 19.8 s, G20 23.0 s and G21 20.1 s, 113.52 GiB available RAM and 65.27 GiB G10 commit
  headroom), the RTX 5090 131K Coder alternative
  (`win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0/qualification.json); G24 15/18, pilot 5/6,
  batch wall 648 s, 34 GiB start floor, 3,584 MiB cache, G15 recall 30.4 s (idle kill) and 28.7 s (mid-generation
  kill), restart readiness G16 14.7 s, G20 14.7 s and G21 14.9 s, 10.96 GiB available RAM and 14.25 GiB G10 commit
  headroom) and the Mac Studio client route
  ([`0.2.16 df2 route`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0.json),
  [ledger](releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0/qualification.json),
  tunnel TTFT 0.179 s); the same window's pair `df2conf05` profile
  (`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0/qualification.json);
  G24 16/18, pilot 5/6, batch wall 774 s, restart readiness G16 43.2 s, G20 43.1 s and G21 43.4 s, 65.96 GiB
  available RAM and 28.29 GiB G10 commit headroom) is earlier qualified history;
  [measurements](docs/MEASUREMENTS.md#strata-v0216-windows-2026-11-19-stock-omp-1900) and
  [decision](docs/DECISION.md#update-2026-11-19-strata-v0216-with-omp-1900-qualifies-on-the-pro-the-rtx-5090-131k-alternative-the-pair-and-the-studio-route-the-rtx-5090-262k-default-stays-on-v0213).
- **2026-11-09 — Strata `v0.2.13` + OMP `18.18.3` (`rtxpro6000-win-a` DFlash2 and tuned-DFlash2 alternate, `rtx5090-win-a` 131K Coder, `rtx3090-win-a` pair `df2conf05`, Mac Studio routes):**
  earlier qualified history on the PRO (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/qualification.json);
  G24 15/18, pilot 5/6, batch wall 491 s, G15 recall 44.8 s, restart readiness 31.1-31.4 s, 127.53 GiB available
  RAM and 83.66 GiB G10 commit headroom; alongside the `v0.2.13` tuned-pack alternate, which stays a qualified alternate
  `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/qualification.json);
  G24 15/18, pilot 5/6, batch wall 485 s, G15 recall 44.5 s, restart readiness 31.1-31.3 s, 127.83 GiB available RAM
  and 83.85 GiB G10 commit headroom), the RTX 5090 131K Coder alternative
  (`win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3`,
  [ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3/qualification.json); G24 16/18, pilot 5/6,
  batch wall 624 s, 34 GiB start floor, 4,096 MiB cache, G15 recall 31.7 s, restart readiness 16.6-16.8 s,
  12.63 GiB available RAM and 15.39 GiB G10 commit headroom), the pair
  (`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3/qualification.json);
  G24 16/18, pilot 5/6, batch wall 952 s, restart readiness 43.1-43.4 s, 65.95 GiB available RAM and 28.29 GiB G10
  commit headroom) and the Mac Studio client route
  ([`0.2.13 df2 route`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3.json),
  [ledger](releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json),
  stream TTFT 0.217 s; alongside the [`0.2.13 df2tuned route`](routes/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3.json),
  [ledger](releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json),
  stream TTFT 0.181 s); the same window's RTX 5090 262K default is earlier qualified history, and its PRO tuned-pack
  alternate, its `df2tuned` alternate route and its RTX 5090 full-model IQ3_S 131K
  low-RAM alternate are still qualified alternates (above);
  [measurements](docs/MEASUREMENTS.md#strata-v0213-windows-2026-11-09-stock-omp-18183) and
  [decision](docs/DECISION.md#update-2026-11-09-strata-v0213-with-omp-18183-qualifies-on-every-host-and-the-studio-routes-the-pair-adopts-dflash2-confidence-05-and-the-rtx-5090-qualifies-full-model-iq3_s-131k-low-ram-as-an-alternate).
- **2026-11-07 and 2026-11-08 — Strata `v0.2.12` + OMP `18.18.0` (`rtxpro6000-win-a` DFlash2 and tuned-DFlash2 alternate, `rtx5090-win-a` 262K and 131K, `rtx3090-win-a` pair two-pass and `env86g` DFlash2, Mac Studio routes):**
  earlier qualified history on the PRO (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0/qualification.json);
  G24 15/18, pilot 6/6, batch wall 522 s, G15 recall 44.2-44.4 s, restart readiness 31.1-31.3 s, 126.94 GiB available
  RAM and 83.13 GiB G10 commit headroom; alongside the qualified `v0.2.12` tuned-pack alternate
  `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0/qualification.json);
  G24 15/18, pilot 5/6, batch wall 581 s, G15 recall 29.0 s, restart readiness 31.0-31.4 s, 126.99 GiB available RAM
  and 83.24 GiB G10 commit headroom), the RTX 5090 262K default
  (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0/qualification.json); G24
  15/18, pilot 6/6, batch wall 787 s, 34 GiB start floor, 4,096 MiB cache, restart readiness 19.1-19.3 s, 13.05 GiB
  available RAM and 19.53 GiB G10 commit headroom) and 131K alternative
  (`win11-rtx5090-coder-iq1m-131k-strata0.2.12-omp18.18.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.12-omp18.18.0/qualification.json); G24 15/18, pilot 5/6,
  batch wall 726 s, 34 GiB start floor, 3,584 MiB cache, G15 recall 30.9-32.0 s, restart readiness 16.6-18.9 s,
  11.37 GiB available RAM and 18.72 GiB G10 commit headroom), the pair
  (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0/qualification.json);
  G24 15/18, pilot 6/6, batch wall 968 s, restart readiness 55.3-55.5 s, 19.40 / 17.90 GiB expert caches, 65.74 GiB
  available RAM and 28.21 GiB G10 commit headroom; alongside the qualified `v0.2.12` `env86g` base profile
  `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.12-omp18.18.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.12-omp18.18.0/qualification.json);
  G24 15/18, pilot 5/6, batch wall 906 s, restart readiness 55.2-55.6 s, 65.66 GiB available RAM and 28.18 GiB G10
  commit headroom) and the Mac Studio client route
  ([`0.2.12 df2 route`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0.json),
  [ledger](releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/qualification.json),
  stream TTFT 0.247 s; alongside the [`0.2.12 df2tuned route`](routes/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0.json),
  [ledger](releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/qualification.json),
  stream TTFT 0.317 s);
  [measurements](docs/MEASUREMENTS.md#strata-v0212-windows-2026-11-07-stock-omp-18180) and
  [decision](docs/DECISION.md#update-2026-11-0708-strata-v0212-with-omp-18180-qualifies-on-every-host-and-the-studio-routes-the-pair-adopts-two-pass-selection-and-the-pro-qualifies-the-tuned-dflash2-pack-as-an-alternate).
- **2026-11-06 — Strata `v0.2.11` + OMP `18.16.0` (`rtxpro6000-win-a` DFlash2 and batch-MTP, `rtx5090-win-a` 262K, `rtx3090-win-a` pair DFlash2, Mac Studio routes):**
  earlier qualified history on the PRO (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/qualification.json);
  G24 15/18, pilot 5/6, batch wall 627 s, complete G15 rerun at `b812df9` with 29.2-29.3 s recall, restart readiness
  31.0-35.7 s, 127.14 GiB available RAM and 83.55 GiB G10 commit headroom; alongside the qualified `v0.2.11` batch-MTP
  profile `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/qualification.json);
  G24 16/18, pilot 5/6, batch wall 549 s, restart readiness 30.9-31.4 s, 127.23 GiB available RAM and 81.73 GiB G10
  commit headroom), the RTX 5090 262K default
  (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.11-omp18.16.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.11-omp18.16.0/qualification.json); G24
  17/18, pilot 6/6, batch wall 843 s, 34 GiB start floor, 4,352 MiB cache, restart readiness 18.5-19.3 s, 13.47 GiB
  available RAM and 20.30 GiB G10 commit headroom; the `v0.2.11` 131K draft failed G15 twice and stays unqualified),
  the Mac Studio client route
  ([`0.2.11 df2 route`](routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json),
  [ledger](releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/qualification.json),
  stream TTFT 0.270 s; alongside the [`0.2.11 batch-MTP route`](routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json),
  [ledger](releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/qualification.json),
  stream TTFT 0.174 s) and the pair
  (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.11-omp18.16.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.11-omp18.16.0/qualification.json);
  G24 15/18, pilot 5/6, batch wall 896 s, complete G13 rerun at `611c342`, restart readiness 40.5-40.8 s, 19.41 /
  17.90 GiB expert caches, 66.35 GiB available RAM and 28.70 GiB G10 commit headroom);
  [measurements](docs/MEASUREMENTS.md#strata-v0211-windows-2026-11-06-stock-omp-18160) and
  [decision](docs/DECISION.md#update-2026-11-06-strata-v0211-with-omp-18160-qualifies-on-the-pro-rtx-5090-262k-pair-and-studio-route-131k-stays-on-v0210).
- **2026-11-03 — Strata `v0.2.10` + OMP `18.16.0` (`rtxpro6000-win-a`, `rtx5090-win-a` 262K and 131K, `rtx3090-win-a` pair DFlash2 and `env86g`, Mac Studio route):**
  earlier qualified history on the RTX 5090 131K alternative (`win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0/qualification.json); G24 16/18, pilot 6/6,
  34 GiB start floor, 3,584 MiB cache, restart readiness 18.7-18.9 s), on the RTX 5090
  262K default
  (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.10-omp18.16.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.10-omp18.16.0/qualification.json); G24
  18/18, pilot 5/6, 34 GiB start floor, 4,352 MiB cache, restart readiness 19.2-19.5 s, 13.41 GiB available RAM and
  20.31 GiB G10 commit headroom), on the pair
  (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/qualification.json);
  G24 17/18, pilot 5/6, restart readiness 43.1-43.4 s, 19.41 / 18.31 GiB expert caches, 65.65 GiB available RAM and
  27.51 GiB G10 commit headroom; alongside the older qualified `v0.2.10` `pw2` `env86g` MTP alternative
  `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/qualification.json);
  G24 16/18, pilot 5/6, G20 rerun at `837bc89`, restart readiness 55.3 / 43.2 / 55.7 s, 19.14 / 17.75 GiB expert caches,
  65.37 GiB available RAM and 27.54 GiB commit headroom), on the PRO
  (`win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0/qualification.json);
  G24 16/18, pilot 5/6, G14 rerun at `7971a1a`, restart readiness 31.0-31.3 s, 129.12 GiB available RAM and 83.05 GiB
  G10 commit headroom) and on the Mac Studio client route
  ([`0.2.10 kvvram-envpg route`](routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0.json),
  [ledger](releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0/qualification.json);
  stream TTFT 0.219 s);
  [measurements](docs/MEASUREMENTS.md#strata-v0210-windows-2026-11-03-stock-omp-18160) and
  [decision](docs/DECISION.md#update-2026-11-03-strata-v0210-with-omp-18160-qualifies-on-every-host-and-the-studio-route).
- **2026-11-02 and 2026-11-03 — Strata `v0.2.9` + OMP `18.15.0` (`rtxpro6000-win-a`, `rtx5090-win-a` 262K and 131K, `rtx3090-win-a` pair, Mac Studio route):**
  earlier qualified history on the RTX 5090 131K alternative (`win11-rtx5090-coder-iq1m-131k-strata0.2.9-omp18.15.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.9-omp18.15.0/qualification.json); G24 14/18, pilot 5/6,
  34 GiB start floor, 3,840 MiB cache, restart readiness 16.1-26.8 s), across the PRO
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.9-omp18.15.0/qualification.json);
  G24 16/18, pilot 5/6, restart readiness 31.0-31.3 s, 129.57 GiB available RAM and 83.35 GiB G10 commit headroom;
  alongside the morning 2026-11-02 base profile
  `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0/qualification.json);
  G24 16/18, pilot 5/6, restart readiness 35.1-39.7 s, 112.58 GiB available RAM and 81.28 GiB G10 commit headroom; both
  `v0.2.9` PRO host roots were pruned on 2026-11-06 with the owner's approval), the RTX 5090 262K default
  (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.9-omp18.15.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.9-omp18.15.0/qualification.json); G24
  17/18, pilot 5/6, 34 GiB start floor, 4,352 MiB cache, restart readiness 18.6-18.9 s; alongside the morning base
  profile `win11-rtx5090-coder-iq1m-262k-strata0.2.9-omp18.15.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-262k-strata0.2.9-omp18.15.0/qualification.json); G24 16/18, pilot 6/6,
  36 GiB start floor, 3,072 MiB cache, restart readiness 16.6-16.8 s), the pair
  (`win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.9-omp18.15.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.9-omp18.15.0/qualification.json);
  G24 15/18, pilot 5/6, restart readiness 43.5-43.9 s, 65.68 GiB available RAM and 27.77 GiB G10 commit headroom; and
  its morning base profile
  `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.9-omp18.15.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.9-omp18.15.0/qualification.json);
  G24 15/18, pilot 5/6, restart readiness 55.4-55.6 s, 19.15 / 17.76 GiB expert caches, 65.67 GiB available RAM and
  27.74 GiB G10 commit headroom; both `v0.2.9` pair host roots were pruned on 2026-11-06 with the owner's approval), and
  the Mac Studio client route
  ([`0.2.9 kvvram-envpg route`](routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0.json),
  [ledger](releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0/qualification.json);
  stream TTFT 0.172 s; alongside the morning base
  [`0.2.9 batch-MTP route`](routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0.json),
  [ledger](releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0/qualification.json); stream TTFT
  0.206 s);
  [tuning measurements](docs/MEASUREMENTS.md#stock-tuning-pins-on-strata-v029-2026-11-02-stock-omp-18150),
  [windows measurements](docs/MEASUREMENTS.md#strata-v029-windows-2026-11-02-stock-omp-18150),
  [tuning decision](docs/DECISION.md#update-2026-11-02-evening-the-v029-tuning-profiles-on-the-pro-and-rtx-5090-and-the-studios-tuned-route-qualify) and
  [morning decision](docs/DECISION.md#update-2026-11-02-strata-v029-with-omp-18150-qualifies-on-every-host-and-the-studio-route).
- **2026-10-30 and 2026-10-31 — Strata `v0.2.8` + OMP `18.14.0` (`rtxpro6000-win-a`, `rtx5090-win-a` 262K and 131K, `rtx3090-win-a` pair, Mac Studio route):**
  earlier qualified history across all lanes: on the PRO
  (`win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0/qualification.json);
  G24 15/18, pilot 6/6, restart readiness 35.5-51.5 s; alongside the earlier qualified PLE-direct-only alternative
  `win11-rtxpro6000-iq3s-262k-slots4-pledirect-parking-strata0.2.8-omp18.14.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-pledirect-parking-strata0.2.8-omp18.14.0/qualification.json), G24
  15/18, pilot 6/6, restart readiness 35.0-51.4 s, and the initial 2026-10-30 `slots4-parking` profile
  `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.8-omp18.14.0`,
  [ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.8-omp18.14.0/qualification.json), G24 16/18,
  pilot 5/6, restart readiness 73.6-88.2 s), the RTX 5090 262K default
  (`win11-rtx5090-coder-iq1m-262k-strata0.2.8-omp18.14.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-262k-strata0.2.8-omp18.14.0/qualification.json); G24 17/18, pilot 6/6,
  G10 rerun at `f9e8c74` retained beside main-chain listener failure on Windows build 26300.9818) and 131K alternative
  (`win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0`,
  [ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0/qualification.json); G24 18/18, pilot 5/6,
  G10 rerun at `f9e8c74`), the pair split-24 trim + PLE-direct profile
  (`win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.8-omp18.14.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.8-omp18.14.0/qualification.json);
  G24 15/18, pilot 5/6, 19.15 / 17.76 GiB expert caches, 27.8 GiB G10 commit headroom; alongside the initial 2026-10-30
  `roles-pledirect` profile
  `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.8-omp18.14.0`,
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.8-omp18.14.0/qualification.json),
  G24 15/18, pilot 5/6, 17.35 / 16.01 GiB expert caches, 27.9 GiB commit headroom), and the Mac Studio client route
  ([`0.2.8 batch-MTP route`](routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0.json),
  [ledger](releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0/qualification.json), alongside the
  initial [`0.2.8 slots4-parking route`](routes/client-rtxpro6000-262k-strata0.2.8-omp18.14.0.json),
  [ledger](releases/client-rtxpro6000-262k-strata0.2.8-omp18.14.0/qualification.json));
  [2026-10-31 measurements](docs/MEASUREMENTS.md#stock-tuning-pins-on-strata-v028-2026-10-31-stock-omp-18140),
  [2026-10-30 measurements](docs/MEASUREMENTS.md#strata-v028-windows-2026-10-30-stock-omp-18140) and
  [decision](docs/DECISION.md#update-2026-10-31-stock-v028-tuning-profiles-and-the-studio-batch-mtp-route-qualify).
- **2026-10-28 — Strata `v0.2.7` + OMP `18.13.2` (`rtxpro6000-win-a`, `rtx5090-win-a` 262K and 131K, `rtx3090-win-a` pair PLE-direct, Mac Studio route):**
  earlier qualified history across all lanes: on the PRO
  ([ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.7-omp18.13.2/qualification.json); G24
  15/18), the RTX 5090 262K default
  ([ledger](releases/win11-rtx5090-coder-iq1m-262k-strata0.2.7-omp18.13.2/qualification.json); G24 16/18, afternoon
  rerun with Docker Desktop/WSL stopped retained beside morning failures), the RTX 5090 131K alternative
  ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.7-omp18.13.2/qualification.json); G24 16/18, G15 rerun
  retained beside main-run failure), the RTX 4090 + RTX 3090 pair in its PLE-direct stock-roles variant (`--ple-io direct`,
  8,192 MiB automatic conversation cache, 27.3 GiB G10 commit headroom;
  [ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.7-omp18.13.2/qualification.json);
  G24 17/18; the `v0.2.7` roles draft with PLE in RAM stays held on 1.03 GiB commit headroom,
  [Strata#4518](https://github.com/Niko1221/Strata/issues/4518)), and the Mac Studio client route
  ([`0.2.7 route`](routes/client-rtxpro6000-262k-strata0.2.7-omp18.13.2.json),
  [ledger](releases/client-rtxpro6000-262k-strata0.2.7-omp18.13.2/qualification.json));
  [measurements](docs/MEASUREMENTS.md#strata-v027-windows-2026-10-28-stock-omp-18132) and
  [decision](docs/DECISION.md#update-2026-10-28-afternoon-the-pairs-ple-direct-and-rtx-5090-262k-strata-v027-profiles-qualify).
- **2026-10-23 — Strata `v0.2.3` + OMP `18.12.6` (`rtxpro6000-win-a`, `rtx5090-win-a` 131K and 262K, `rtx3090-win-a` pair roles, Mac Studio route):**
  earlier qualified history on the PRO
  ([ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.3-omp18.12.6/qualification.json); G24
  17/18, G10 rerun retained beside main-run deep-verification count), the RTX 5090 131K profile
  ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.3-omp18.12.6/qualification.json); G24 17/18, G20
  rerun retained beside main-run failure) and 262K profile
  ([ledger](releases/win11-rtx5090-coder-iq1m-262k-strata0.2.3-omp18.12.6/qualification.json); G24 14/18, G19
  rerun retained beside main-run failure; both `v0.2.3` RTX 5090 integration roots were removed on 2026-11-02 with the
  owner's approval, while their ledgers and receipts stay in the repository), the RTX 4090 + RTX 3090 pair in its
  stock-roles variant with the engine's 8 GiB automatic conversation cache
  ([ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.3-omp18.12.6/qualification.json);
  G24 14/18, G18 rerun retained beside main-run failure), and the Mac Studio client route
  ([`0.2.3 route`](routes/client-rtxpro6000-262k-strata0.2.3-omp18.12.6.json),
  [ledger](releases/client-rtxpro6000-262k-strata0.2.3-omp18.12.6/qualification.json));
  [measurements](docs/MEASUREMENTS.md#strata-v023-windows-2026-10-23-stock-omp-18126) and
  [decision](docs/DECISION.md#update-2026-10-23-strata-v023-with-omp-18126-qualifies-on-every-host).
- **2026-10-21 — Strata `v0.2.1` + OMP `18.10.1` (`rtxpro6000-win-a`, `rtx5090-win-a` 131K and 262K opt-in, `rtx3090-win-a` pair, Mac Studio route):**
  earlier qualified history across all lanes (v0.2.1 integration roots on the hosts were removed on 2026-10-28, while
  their ledgers and receipts stay in the repository): on the PRO
  ([ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.1-omp18.10.1/qualification.json); G24
  17/18), the RTX 5090 131K default
  ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.2.1-omp18.10.1/qualification.json); G24 17/18, G17 and
  G18 reruns retained beside main-run failures), the RTX 5090 262K opt-in
  ([ledger](releases/win11-rtx5090-coder-iq1m-262k-strata0.2.1-omp18.10.1/qualification.json); G24 15/18), the pair
  in its default automatic-split variant
  ([ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.2.1-omp18.10.1/qualification.json);
  G24 16/18, G17 rerun retained beside main-run failure), and the Mac Studio client route
  ([`0.2.1 route`](routes/client-rtxpro6000-262k-strata0.2.1-omp18.10.1.json),
  [ledger](releases/client-rtxpro6000-262k-strata0.2.1-omp18.10.1/qualification.json));
  [measurements](docs/MEASUREMENTS.md#all-three-hosts-every-gate-2026-10-21-stock-strata-v021-stock-omp-18101) and
  [decision](docs/DECISION.md#update-2026-10-21-strata-v021-with-omp-18101-qualifies-on-every-host).
- **2026-10-14 (262K opt-in 2026-10-15) — Strata `v0.1.44.1` + OMP `18.10.1` (`rtxpro6000-win-a`, `rtx5090-win-a` 131K and 262K opt-in, Mac Studio route):**
  earlier qualified history on the PRO
  ([ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.44.1-omp18.10.1/qualification.json)), the
  RTX 5090 131K default
  ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.1.44.1-omp18.10.1/qualification.json)), the RTX 5090
  262K opt-in
  ([ledger](releases/win11-rtx5090-coder-iq1m-262k-strata0.1.44.1-omp18.10.1/qualification.json); failed G26
  receipt retained beside passing same-root rerun), and the Mac Studio client route
  ([`0.1.44.1 route`](routes/client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1.json),
  [ledger](releases/client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1/qualification.json)); the pair's `v0.1.44.1`
  release stays a draft (not qualified, not a rollback) after its K=45 split regression;
  [262K opt-in measurements](docs/MEASUREMENTS.md#rtx-5090-coder-262k-qualified-opt-in-2026-10-15) and
  [decision](docs/DECISION.md#update-2026-10-14-strata-v01441-with-omp-18101-qualifies-on-the-pro-and-rtx-5090-the-pair-stays-on-v01431).
- **2026-10-13 — Strata `v0.1.43.1` + OMP `18.10.1` (`rtx3090-win-a` pair, `rtxpro6000-win-a`, `rtx5090-win-a`, Mac Studio route):**
  earlier qualified history on the RTX 4090 + RTX 3090 pair at 262K and parking
  ([ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.1.43.1-omp18.10.1/qualification.json);
  G24 15/18, including one malformed-arguments counter on its unsuccessful third multifile-regression attempt),
  the PRO
  ([ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43.1-omp18.10.1/qualification.json)), the
  RTX 5090 ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.1.43.1-omp18.10.1/qualification.json)), and
  the Mac Studio client route
  ([`0.1.43.1 route`](routes/client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1.json));
  [measurements](docs/MEASUREMENTS.md#all-three-hosts-every-gate-2026-10-13-stock-strata-v01431-stock-omp-18101).
- **2026-10-12 — Strata `v0.1.43` + OMP `18.10.1` (`rtx3090-win-a` pair, `rtxpro6000-win-a`, `rtx5090-win-a`, Mac Studio route):**
  earlier qualified history on the RTX 4090 + RTX 3090 pair at 262K and parking
  ([ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.1.43-omp18.10.1/qualification.json)),
  the PRO
  ([ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43-omp18.10.1/qualification.json)), the
  RTX 5090 ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.1.43-omp18.10.1/qualification.json); failed G18
  receipt retained beside passing full rerun), and the Mac Studio 262K route;
  [measurements](docs/MEASUREMENTS.md#all-three-hosts-every-gate-2026-10-12-stock-strata-v0143-stock-omp-18101).
- **2026-10-11 — Strata `v0.1.42` + OMP `18.8.9`, pair at 262K with parking (`rtx3090-win-a`):** earlier
  qualified history, display on the RTX 4090
  ([ledger](releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.1.42-omp18.8.9/qualification.json),
  [measurements](docs/MEASUREMENTS.md#earlier-qualification-262k-with-stock-conversation-parking-display-on-the-rtx-4090-2026-10-11)).
- **2026-10-11 — Strata `v0.1.42` + OMP `18.8.9`, pair at 131K with display on RTX 4090 (`rtx3090-win-a`):**
  earlier qualified history; retains its original startup refusal, pre-G16 degraded status and recovery, and
  failed G26 receipt beside the passing repeat
  ([ledger](releases/win11-rtx3090-rtx4090-iq3s-131k-pw2-disp4090-strata0.1.42-omp18.8.9/qualification.json),
  [measurements](docs/MEASUREMENTS.md#rtx-4090--rtx-3090-every-gate-2026-10-11-stock-strata-v0142-stock-omp-1889)).
- **2026-10-11 — Strata `v0.1.42` + OMP `18.8.9`, pair at 131K with display on RTX 3090 (`rtx3090-win-a`):**
  earlier qualified predecessor; requires moving the display back to the RTX 3090
  ([ledger](releases/win11-rtx3090-rtx4090-iq3s-131k-pw2-strata0.1.42-omp18.8.9/qualification.json),
  [measurements](docs/MEASUREMENTS.md#rtx-4090--rtx-3090-every-gate-2026-10-11-stock-strata-v0142-stock-omp-1889)).
- **2026-10-11 — Strata `v0.1.42` + OMP `18.8.9` (`rtxpro6000-win-a` at 262K, `rtx5090-win-a` at 131K, Mac Studio 262K route):**
  earlier qualified history on the PRO
  ([ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.42-omp18.8.9/qualification.json)), the
  RTX 5090 ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.1.42-omp18.8.9/qualification.json)), and the
  Mac Studio 262K route;
  [measurements](docs/MEASUREMENTS.md#rtx-pro-6000-at-262k-and-rtx-5090-every-gate-2026-10-11-stock-strata-v0142-stock-omp-1889).
- **2026-10-10 — Strata `v0.1.41` + OMP `18.8.6`, PRO at 262K (`rtxpro6000-win-a`):** earlier qualified history;
  retains its first G18 failure from 131K-sized fixtures beside the passing window-sized rerun
  ([ledger](releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.41-omp18.8.6/qualification.json),
  [measurements](docs/MEASUREMENTS.md#rtx-pro-6000-at-262k-every-gate-2026-10-10-stock-strata-v0141-stock-omp-1886)).
- **2026-10-09 — Strata `v0.1.41` + OMP `18.8.6`, RTX 5090 at 131K (`rtx5090-win-a`):** earlier qualified history
  ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.1.41-omp18.8.6/qualification.json),
  [measurements](docs/MEASUREMENTS.md#rtx-5090-every-gate-2026-10-09-stock-strata-v0141-stock-omp-1886)).
- **2026-10-08 — Strata `v0.1.41` + OMP `18.8.6`, PRO at 131K (`rtxpro6000-win-a`, plus Mac Studio 131K route 2026-10-09):**
  earlier qualified history
  ([ledger](releases/win11-rtxpro6000-iq3s-131k-slots4-parking-strata0.1.41-omp18.8.6/qualification.json),
  [measurements](docs/MEASUREMENTS.md#rtx-pro-6000-every-gate-2026-10-08-stock-strata-v0141-stock-omp-1886),
  [`docs/REMOTE.md`](docs/REMOTE.md)).
- **2026-10-08 — Strata `v0.1.40.3` + OMP `18.8.4` (`rtxpro6000-win-a`, `rtx5090-win-a`, single-card `rtx3090-win-a`):**
  earlier qualified history on the PRO at 131K (G16 predicate-fix rerun;
  [ledger](releases/win11-rtxpro6000-iq3s-131k-slots4-parking-strata0.1.40.3-omp18.8.4/qualification.json)) and
  the RTX 5090
  ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.1.40.3-omp18.8.4/qualification.json)); the single-card
  RTX 3090 Coder profile
  ([ledger](releases/win11-rtx3090-coder-iq1m-131k-strata0.1.40.3-omp18.8.4/qualification.json); 3/3 tracer, 16/16
  live prefix reuse, 15/18 evaluation) stays qualified for single-card hosts, but is not a rollback while both
  cards are installed because single-card profiles name GPU 0, now the RTX 4090;
  [measurements](docs/MEASUREMENTS.md#three-gpus-every-gate-2026-10-08-stock-strata-v01403-stock-omp-1884).
- **2026-10-07 — Strata `v0.1.40.3` + OMP `18.8.3`, PRO at 131K with slots and parking (`rtxpro6000-win-a`):**
  earlier qualified history
  ([ledger](releases/win11-rtxpro6000-iq3s-131k-slots4-parking-strata0.1.40.3-omp18.8.3/qualification.json)).
- **2026-10-07 — Strata `v0.1.40.2` + OMP `18.8.0`, PRO at 131K without slots and parking (`rtxpro6000-win-a`):**
  earlier qualified history; first profile to turn OMP's speculative compaction off
  ([ledger](releases/win11-rtxpro6000-iq3s-131k-strata0.1.40.2-omp18.8.0/qualification.json),
  [`docs/UPSTREAM.md`](docs/UPSTREAM.md) OMP item 12).
- **2026-10-02 (G15 repeats 2026-10-03) — Fourth tuple, Strata `v0.1.34` + OMP `18.4.10`, Coder IQ1_M at 131K:**
  first tuple to pass G04 on stock releases; qualified on the RTX 5090
  ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.1.34-omp18.4.10/qualification.json)), the single-card
  RTX 3090 ([ledger](releases/win11-rtx3090-coder-iq1m-131k-strata0.1.34-omp18.4.10/qualification.json); not a
  rollback while both cards are installed), and the RTX 4090 in 32 GiB stock low-RAM mode
  ([ledger](releases/win11-rtx4090-coder-iq1m-131k-lowram-strata0.1.34-omp18.4.10/qualification.json); failed
  reduced-threshold G18 probe retained beside passing rerun).
- **2026-09-30 to 2026-10-01 — Earlier unqualified rollback installations (G04 failed before both upstream fixes shipped):**
  first RTX 5090 candidate on Strata `v0.1.27` + OMP `18.4.0`
  ([ledger](releases/win11-rtx5090-coder-iq1m-131k/qualification.json)), second RTX 5090 candidate on Strata
  `v0.1.30` + OMP `18.4.6`
  ([ledger](releases/win11-rtx5090-coder-iq1m-131k-strata0.1.30-omp18.4.6/qualification.json)), and third-tuple
  Strata `v0.1.31` + OMP `18.4.8` on the 64 GiB RTX 3090
  ([ledger](releases/win11-rtx3090-coder-iq1m-131k-strata0.1.31-omp18.4.8/qualification.json)) and 32 GiB low-RAM
  RTX 4090 ([ledger](releases/win11-rtx4090-coder-iq1m-131k-lowram-strata0.1.31-omp18.4.8/qualification.json)).
- **2026-10-02 to 2026-10-06 — Unqualified comparison and variant-selection drafts (gates not run, except the G25 comparisons):** Strata
  `v0.1.36` + OMP `18.4.12` (128 GB RTX 3090 model, calibration and 262K/524K context probes; client and fleet
  route drafts), Strata `v0.1.38` + OMP `18.5.0` (G25 same-host NInfer comparisons on the RTX 5090, 192 GB RTX
  4090 and RTX 3090; [`docs/G25.md`](docs/G25.md)), and Strata `v0.1.39` / `v0.1.40.1` + OMP `18.5.0` (RTX PRO
  6000 model and Terminal-Bench screens); see [`docs/DECISION.md`](docs/DECISION.md) and
  [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md).

</details>

## Bounded experiments (comparison-only)

`scripts/experiment_loop.py` freezes two checked-in RTX 5090 or RTX PRO 6000 profiles, their artifact/model/template/configuration
identities, harness file digests, workload, repetitions, stop limits and the predecessor restoration target.
It does not qualify a release, change defaults or route development work to a local model.

```sh
python3 scripts/experiment_loop.py plan \
  --baseline win11-rtx5090-coder-iq1m-131k-strata0.2.3-omp18.12.6 \
  --candidate win11-rtx5090-coder-iq1m-262k-strata0.2.3-omp18.12.6 \
  --rationale "Compare the separately qualified opt-in context without changing model or quantization" \
  --repetitions 3 --out <private-manifest.json>
python3 scripts/experiment_loop.py report --directory releases/experiments/<key>
python3 scripts/experiment_loop.py next --directory releases/experiments/<key> \
  --candidate <another-checked-in-5090-profile-id>
```

`plan` refuses identities already recorded under `releases/experiments/`, including blocked or failed trials.
Changing repetitions, workload or prose does not evade the source/model/quant/configuration dedupe key.
`next` writes exactly one validated proposal to `queue.json`; it **never executes the queue**.
An authorized retry of a blocked trial uses `plan --baseline ... --candidate ... --retry-of <blocked-key>`.
The referenced receipt must be either an unstarted blocked trial or a failed trial with a successfully restored
predecessor; it remains untouched, and the retry has a distinct append-only key. Completed trials cannot retry.
`--resume-candidate` can reuse a failed trial's complete baseline only when no candidate repetition started and
the workload/repetition count still match. Every reused measurement names its source receipt; it is not a new run.
`--host-profile rtxpro6000-win-a` selects the PRO host contract, requiring both profiles to name that GPU;
it never rewrites a 5090 profile's identity. The comparison-only PRO Coder profiles keep the same model and
131K/262K contexts, with their own host floors and stock hybrid-CPU worker setting; neither is qualified.

For an explicitly authorized exclusive window, sync the frozen tooling to the GPU host and launch
`python scripts/experiment_loop.py run --manifest <private-manifest.json> --bindings <private-bindings.json>`
through `scripts/windows/launch-detached.ps1`, not a foreground SSH process. Bindings contain
`roots.baseline`, `roots.candidate` (distinct integration roots) and `host_lock_id`, the same private host
identifier used by `eval_taskset`'s `HOST_LOCKS` on that machine. Keep a corresponding client-side host claim
for the whole detached window if other client schedulers share this host: PID-file locks are machine-local,
not a distributed lease. Poll the four JSON records with bounded waits; a disconnect is not permission to
start another worker or delete a claim. An existing claim, including an ambiguous stale one, is refused.
`python scripts/experiment_loop.py preflight --manifest <file> --bindings <file>` prints the loop's admission
JSON without installing or starting either arm. Display-attached profiles tolerate graphics clients under the
existing idle-VRAM ceiling, but never tolerate foreign compute processes.

Admission requires the predecessor's installed fingerprint, an idle GPU, no competing tenant or occupied
server port, and RAM/disk above both profiles' floors. A currently serving predecessor must first be
released by its owner; the experiment will not evict it to satisfy admission. The candidate installs in
isolation using existing pinned lifecycle tooling. Both arms run `perf_probe.py` for every repetition;
disk/owned-GPU checks continue during probes. The wall/failure limits stop new work and terminate the
owned probe tree. Restoration runs in `finally` with a separate bounded safety budget: stop owned arms,
start the predecessor, then require G10 and authenticated healthy status. Raw child logs stay private.
Each public write goes through the existing publication scrubber; missing measurements remain missing.
After releasing the baseline, a read-only RAM-settle check polls at five-second intervals for at most 90 seconds
inside the trial's existing wall budget. It never lowers either profile's floor or changes host services.

The probe records TTFT, server-reported prefill/decode rates and two-request FIFO bounds where available.
It does **not** score task correctness (`eval_taskset.py` remains the separate macOS sandboxed task evaluator)
or expose true inter-token latency. Reports therefore hold adoption pending paired task-quality evidence,
never select on throughput alone, and refuse `--engine-only` when model, quantization, template, protocol,
harness or configuration changed. `record-blocked --manifest <file> --observation <file>` can preserve a
read-only failed preflight without starting any runtime; it cannot authorize a run or manufacture a
restoration pass. The initial 262K trial was blocked by occupancy and available RAM. The stale queue's
predecessor-engine proposal was not executed: both arms retain Strata 0.1.44.1 and OMP 18.10.1.

**Authorized context comparison, 2026-10-16 (three repetitions per arm).** Both hosts completed the
Coder IQ1_M 131K-versus-262K workload, passed predecessor restoration G10, then stopped the experiment
roots and restored the same original serving containers with healthy endpoints. The RTX 5090 baseline
comes from the preserved failed attempt: an externally reactivated owned CPU encoder exhausted the
36 GiB admission floor before the candidate started. Its candidate-only retry explicitly references
the original baseline measurements; the temporary encoder pause was removed and its health restored.
That host-state difference makes small deltas descriptive, not a causal performance claim.

Values below are **median / p95**, with p95 linearly interpolated across the three repetitions.
TTFT/prefill/decode use the 102,400-token unique-prefix samples; FIFO bounds use the separate two-request
queue probe. Full depth and warm-repeat results, preflight, failures, exact scrubbed execution references
and restoration identities are in the
[RTX 5090 receipt](releases/experiments/eea79d52bbfdcbac68696b82e48081ef371baee9d110205c497d2bcae47a2a1a/summary.json)
and [RTX PRO 6000 receipt](releases/experiments/c32b665f029fbc093477a9b6570784998c4dfe50a1cc0797c8b5c256d04d79ff/summary.json).

| Host | Metric | 131K baseline | 262K candidate |
|---|---|---:|---:|
| RTX 5090 | TTFT, ms | 13,718.77 / 13,770.88 | 13,696.39 / 13,697.49 |
| RTX 5090 | Prefill, tokens/s | 7,503.26 / 7,516.30 | 7,521.34 / 7,521.78 |
| RTX 5090 | Decode, tokens/s | 229.02 / 238.38 | 225.12 / 238.33 |
| RTX 5090 | FIFO lower bound, ms | 2,261.47 / 2,262.14 | 2,233.47 / 2,277.33 |
| RTX 5090 | FIFO upper bound, ms | 2,331.94 / 2,359.19 | 2,302.83 / 2,360.18 |
| RTX PRO 6000 | TTFT, ms | 12,522.93 / 12,543.47 | 12,558.12 / 12,568.19 |
| RTX PRO 6000 | Prefill, tokens/s | 8,221.66 / 8,256.22 | 8,193.31 / 8,221.03 |
| RTX PRO 6000 | Decode, tokens/s | 215.20 / 228.64 | 216.39 / 234.65 |
| RTX PRO 6000 | FIFO lower bound, ms | 2,371.90 / 2,375.97 | 2,347.23 / 2,358.74 |
| RTX PRO 6000 | FIFO upper bound, ms | 2,437.83 / 2,467.51 | 2,374.17 / 2,418.26 |

These probes stop below the baseline's context limit and do not measure task quality. No existing profile,
qualification or default selection changes; the queue contains no automatic follow-up.

Host-free regression command (standard library only):
`python3 -m unittest discover -s tests -t . -v`.
Real-client/frontend tests require the documented `dev-env` prerequisites below; skips are not live gates.

## How it works

*Oh My Pi (coding-agent client) → OMP Strata (profile, lifecycle tool, evidence) → Strata (inference engine) →
Qwen4-35B-A3B (current on all three hosts: tuned OpenUncensored `Q8_0` GGUF on the RTX PRO 6000 with Ultra 1M as rollback, Ultra 131K on the RTX 5090, Balanced 131K on the RTX 3090) or
Qwen3.8-Flash-Next (qualified alternates: IQ3_S on the RTX PRO 6000 and the RTX 4090 + RTX 3090 pair, Coder IQ1_M on
the RTX 5090 and the fourth tuple's GPUs).* Stock OMP talks directly to stock Strata over OpenAI Chat Completions on
`127.0.0.1:18090`. OMP owns transcripts, tools, compaction and resume; Strata owns inference, templating and its
live cache. After any restart OMP's transcript is authoritative and the engine re-prefills it; nothing claims
restored GPU state.

[`docs/QUICKSTART.md`](docs/QUICKSTART.md) has the exact tested commands:
`fetch` → `install` → `keygen` → `start` → `launch-omp` → `stop`.

- `profiles/<id>.json` is the single nonsecret source of truth: host expectations, stock setup choices, every
  artifact pinned by URL, size and SHA-256, and the OMP route. A changed component or setting is a new profile
  with its own integration root and release ledger; the predecessor stays as the rollback installation.
- `fetch` downloads the pinned OMP binary, the Strata engine archive (plus a llama.cpp archive where a profile pins
  one; `v0.2.16`, `v0.2.22`, `v0.2.23`, `v0.2.27` and `v0.2.28` profiles pin none) and model shards, resumable, and verifies every byte before anything is used.
- `install` runs stock Strata's own `setup.py` from those local inputs only, with its data folder redirected into
  the integration root, and checks the generated engine flags against the profile.
- `keygen` writes a random API key to a user-only file under the root; `start` binds Strata to loopback with that
  key, refuses to start when the port, GPU or RAM budget is not free, and returns once authenticated identity
  checks pass.
- `launch-omp` runs the pinned stock OMP binary with an isolated home and the `omp-strata` profile: every model
  role on the local server, as many requests in flight as the server has batch slots (one without slots), discovery
  off, retries, model fallback and speculative compaction off, ambient provider credentials scrubbed, and OMP's
  startup catalog fetch held to loopback by the launcher's proxy settings.
- Gate probes, a tracer and a frozen six-task evaluation run on the real host; scrubbed receipts under
  `releases/<profile>/` bind each result to the exact profile fingerprint.

## Documents

### Operate

- [`docs/QUICKSTART.md`](docs/QUICKSTART.md): install, start, use, stop
- [`docs/OPERATIONS.md`](docs/OPERATIONS.md): lifecycle, recovery, logs, upgrades
- [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md): the tooling's error messages, their causes and fixes
- [`docs/REMOTE.md`](docs/REMOTE.md): the qualified Mac-to-RTX PRO 6000 client route over SSH, fleets, and the G23 probe
- [`docs/SECURITY.md`](docs/SECURITY.md): what is and is not isolated, observed egress, known defects

### Verify

- [`docs/DECISION.md`](docs/DECISION.md): integration readiness, usefulness, further investment
- [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md): resources, throughput, context, restart cost, evaluation results
- [`docs/QWEN4_CONTEXT.md`](docs/QWEN4_CONTEXT.md): Qwen4 1M-context and parallel-slot results, capacity ladders and paired comparisons
- [`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md): every profile and client route with its recorded gate outcomes (generated)
- [`docs/BASELINE.md`](docs/BASELINE.md): the frozen component tuple and why it was chosen
- [`docs/UPSTREAM.md`](docs/UPSTREAM.md): findings reported to Strata and Oh My Pi, and what each release fixed
- [`docs/G25.md`](docs/G25.md): the controlled same-host comparison with NInfer (run on the RTX 5090, RTX 4090 and RTX 3090)
- [`docs/BRAND.md`](docs/BRAND.md): the visual identity, artwork sources and the public site
- [`docs/handoff/2026-09-30/`](docs/handoff/2026-09-30/): the execution packet this work implements

## Layout

| Path | Purpose |
|---|---|
| `profiles/` | The server profiles (current, first, and every later tuple's candidates and drafts): every artifact pinned by URL, size and SHA-256 |
| `routes/`, `examples/` | Client routes (server profile ids and fingerprints, ports, roles) and a neutral private-binding example |
| `locks/` | Hash-locked Python wheels for stock `setup.py` |
| `omp_strata/` | Stdlib-only tooling: fetch/verify, install, lifecycle, OMP configuration, SSH client routes, transcripts |
| `scripts/omp_strata.py` | The operator CLI |
| `scripts/tracer.py`, `scripts/realhost_gates.py`, `scripts/requalify.py` | Real-host qualification probes and the unattended sequence that runs them (on the GPU host) |
| `scripts/evaluate.py`, `eval/` | The frozen six-task evaluation |
| `scripts/pull_run.py`, `scripts/publish_run.py` | Copy a finished run's results from the GPU host, then scrub them into receipts, ledger and manifest |
| `scripts/verify_release.py` | Checks that the profile or route, ledger and receipts bind together |
| `scripts/upstream_watch.py`, `upstream-watch.json` | New Strata/OMP releases, tracked upstream issues, and drafting the next tuple's profiles |
| `scripts/remote_gates.py`, `scripts/fanout_proof.py` | G23 probe for a client route, and the subagent fan-out proof for a fleet (from the client) |
| `scripts/perf_probe.py` | Prefill, decode, TTFT and draft acceptance by context depth, to compare variants on one host |
| `scripts/compare_g25.py`, `omp_strata/comparison*.py` | G25: the frozen evaluation on Strata and on NInfer in alternating exclusive windows, paired and scored |
| `scripts/g25_host.py`, `scripts/g25_host_probe.py`, `scripts/probe_g25_speed.py` | G25 on a Windows host: prepare, engine switches and the read-only host probe; plus a client-side speed probe for both engines |
| `scripts/render_compatibility.py`, `scripts/documented_route.py` | Generate `docs/COMPATIBILITY.md`; check QUICKSTART's commands against the CLI |
| `releases/<profile or route>/` | Manifest, gate ledger, receipts and scrubbed evidence |
| `tests/` | Host-free unit tests and mock-tier tests with the real stock OMP client |
| `assets/`, `scripts/render_assets.py` | The mark, artwork sources and their rendered PNGs ([`docs/BRAND.md`](docs/BRAND.md)) |
| `site/` | The one-page public site, deployed by `.github/workflows/pages.yml` |

Host-free checks (no GPU). The type gate uses uv to check `omp_strata/` and `scripts/` for diagnostics not already
in `ty-baseline.json`; it does not need `dev-env`. See [Contributing](CONTRIBUTING.md) for the full local gate.

`dev-env` provides what the client and composed tests need: this platform's pinned OMP
binary, the pinned Strata source, and a Python 3.13 env (the lock's interpreter, which must be on `PATH`) with stock
`setup.py`'s packages at the lock's versions. The CUDA wheels are left out, and versions are pinned but not
hash-checked because the lock hashes Windows wheels. It prints the `OMP_STRATA_*` variables, or runs a command with
them set; CI runs the same command. Without those variables the client and composed tests skip explicitly.

```sh
uv run --no-project --isolated --with ty==1.5.0 -- ty check
python3 scripts/omp_strata.py dev-env --profile profiles/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43-omp18.10.1.json -- \
  python3 -m unittest discover -s tests -t .
python3 scripts/verify_release.py --manifest releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43-omp18.10.1/manifest.json
```

## The OMP family

- [OMP NInfer](https://github.com/alphastorm/omp-ninfer): durable local inference, session state that survives an engine restart
- [OMP Session Gateway](https://github.com/alphastorm/omp-session-gateway): every live session, one private mobile page
- [OMP Oracle](https://github.com/alphastorm/omp-oracle): asynchronous web oracles for hard questions

## License

MIT. See [LICENSE](LICENSE). Oh My Pi, Strata, llama.cpp and the model retain their own licenses and notices.

Community project; not affiliated with or endorsed by the Oh My Pi maintainers, the Strata maintainer, Qwen or
NVIDIA.
