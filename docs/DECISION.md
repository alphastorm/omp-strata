# Decision (2026-12-07)

Scope: stock Oh My Pi (OMP) → stock Strata on Windows 11, single user per host over authenticated local loopback,
plus the separately qualified Mac Studio SSH local-forward route to the RTX PRO 6000.

| Host or route | Current | Qualified alternates | Rollback |
|---|---|---|---|
| `rtxpro6000-win-a` (RTX PRO 6000; the suite's default candidate in `tests/candidate.py` stays the Ultra 1M rollback) | `win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5` (Strata v0.2.28, `strata-q4-lite` 0.1.75.1 `strata.exe` + OMP 19.4.5; the publisher's OpenUncensored Qwen4-35B-A3B Q8_0 GGUF and Q8 MTP drafter on stock's GGUF route, 1,048,576-token (1M) context, 4 batch slots; stock `--prefill auto:32768`, `STRATA_TOPK_SPLIT=1`, `STRATA_SELECT_TWO_PASS=1`; G10–G21, G24 `13/18` and G26 pass; ledger draft until its suite, CI and not-applicable receipts are bound) | `win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-strata0.2.28-omp19.4.5` (the same lane with stock settings; G10–G21 and G26 pass, G24 not run; ledger draft); `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4` (Strata v0.2.27, `strata-engine` 0.1.73 + OMP 19.4.4; Qwen3.8-Flash-Next IQ3_S, 4 batch slots, 262,144-token context; its rollback stays `v0.2.23`); `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3` (v0.2.13 tuned-pack alternate, unchanged) | `win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5` (the previous current: Qwen4-35B-A3B Ultra, 1M, 4 batch slots, G24 `15/18`; its own rollback stays `win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`) |
| `mac-studio-client` (Mac Studio SSH client route to `rtxpro6000-win-a`) | `client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5` (stock OMP 19.4.5 over SSH local forward to the PRO's tuned OpenUncensored lane, local port 18193; G23 passed; the owner's launcher starts it with `launch-omp --dev`; ledger draft) | `client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-strata0.2.28-omp19.4.5` (the stock-settings OpenUncensored lane, port 18192; G23 passed); `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4` (pins the PRO's v0.2.27 4-slot 262K Qwen3.8 alternate; G23 passed, tunnel TTFT 0.138 s, `launch-omp` smoke rc 0; its rollback stays `v0.2.23`); `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3` (v0.2.13 tuned-pack alternate route, unchanged) | `client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5` (the previous current route, port 18191; its own rollback stays `client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`) |
| `rtx5090-win-a` (RTX 5090) | `win11-rtx5090-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (Strata v0.2.27, `strata-q4-lite` 0.1.74 + OMP 19.4.4; Qwen4-35B-A3B Ultra, one sequence, 131,072-token context; unchanged) | `win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5` (Strata v0.2.28, `strata-q4-lite` 0.1.75.1 + OMP 19.4.5; Qwen4-35B-A3B Ultra, 1,048,576-token context, 1 slot); 262K Coder `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.27-omp19.4.4` (262,144-token context); 131K Coder `win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0` (not requalified on v0.2.27); `win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3` (v0.2.13 full-model IQ3_S 131K low-RAM alternate, unchanged) | `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0` (`win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1` for the 131K Coder alternate; no Qwen4 rollback for the 131K current) |
| `rtx3090-win-a` (RTX 3090 alone for Qwen4; RTX 4090 + RTX 3090 pair for Qwen3.8) | `win11-rtx3090-qwen4-balanced-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (Strata v0.2.27, `strata-q4-lite` 0.1.74 + OMP 19.4.4; Qwen4-35B-A3B Balanced on the RTX 3090 alone — the 4090 is not used by this lane; one sequence, 131,072-token context; unchanged) | `win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5` (Strata v0.2.28, `strata-q4-lite` 0.1.75.1 + OMP 19.4.5; Qwen4-35B-A3B Balanced on the RTX 3090 alone, 1,048,576-token context, 1 slot); `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.27-omp19.4.4` (Qwen3.8-Flash-Next IQ3_S on the RTX 4090 + RTX 3090, `--draft-conf 0.5` DFlash2, 262,144-token context; every gate passed, G24 `17/18`) | `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0` (no Qwen4 rollback for the 131K current) |

On the **RTX PRO 6000**, Qwen4-35B-A3B now serves **four requests at once at 1,048,576-token (1M) context** (so OMP
subagents run concurrently) and becomes current together with its Mac Studio route, rolling back to `v0.2.27` 131K. On
the **RTX 5090** and **RTX 3090**, the `v0.2.27` 131K Qwen4 profiles stay current by default because 1M moves experts
to pinned host RAM and slows decoding there; their `v0.2.28` 1M profiles are qualified alternates for long-context
work. The Qwen3.8 `v0.2.27` lanes stay qualified alternates (rolling back to `v0.2.23`). See
[QWEN4_CONTEXT.md](QWEN4_CONTEXT.md) for the 1M results,
[OPERATIONS.md](OPERATIONS.md#choosing-a-lane-and-running-it) to install, start and stop any lane, and
[MEASUREMENTS.md](MEASUREMENTS.md) for the full measurements.

**What the current set accepts and what is not authorized:**

- **Qwen4-35B-A3B at 1M context qualifies on all three hosts on Strata v0.2.28 (`strata-q4-lite` 0.1.75.1) + OMP 19.4.5 — four-slot current on the RTX PRO 6000 and Studio route, alternates on the RTX 5090 and RTX 3090 (owner decision 2026-12-06):**
  following the owner's 2026-12-05 direction (`"build a new Qwen4 setup on Strata v0.2.28 with the 0.1.75.1 engine and
  OMP 19.4.5. Use 1M context where it fits and parallel request slots (test 1, then 2, then 4 concurrent requests on
  the RTX PRO 6000)."`), all three 1,048,576-token profiles and the Studio route passed every gate on 2026-12-06
  ([UPSTREAM.md](UPSTREAM.md#stock-strata-v0228-qwen4); [QWEN4_CONTEXT.md](QWEN4_CONTEXT.md)). Each profile pins stock
  Strata `v0.2.28` (`ea6895db0092dc6fbc6c08c2b8fe5e8cab3fee30` -> `e654c31512de7dce66cd767c210ffb28d8e26fb9`, Control
  `0.1.75.0`, published `2026-12-05T09:01:02Z`), Windows CUDA 13 `strata-q4-lite` `0.1.75.1`
  (`strata-q4-lite-0.1.75.1-windows-x86_64-cuda-cuda13.tar.gz`, `613,451,733` bytes, SHA-256
  `09c07620d847c1baa2b82956fbd83fad15fd3d1831e06f42c0945c7934c5ab10`, `engine-component.json` SHA-256
  `88c1672f600cb39c937aad4e8f1650341429a460cfb89294616ceb8b5e03a68b`, build `ecd2427a19c2+cuda13.0`), stock OMP `19.4.5`
  (`0c829830874b67f7e2a7759126e42890ca4d44c3`, published `2026-12-05T20:09:08Z`), the unchanged `v0.2.27` model
  revision, PLE `Q8_0` table, MTP sidecar and Windows wheel lock, int8 K/V, stock MTP Auto (`--spec 2`), Loop and
  vision off, `--vram-reserve 1536` asked (raised by the engine for the drafter), context `1,048,576` (OMP sees
  `1,047,552`, compacts a default session at `690,000` tokens, output capped at `32,768`), batch slots pinned in the
  stock config (`parallel`: 4 on PRO, 1 elsewhere), and no kept conversations claimed. After reviewing the capacity
  ladder, paired comparison against each host's 131K profile (reported, not gated) and PRO concurrency results, the
  owner decided on 2026-12-06:
  - RTX PRO 6000 (`rtxpro6000-win-a`; `tests/candidate.py` `CURRENT`) and Studio route (`mac-studio-client`): `"1M
    four-slot becomes current with its Studio route; [the owner's Studio launcher] moves to that route (today's route
    stays as the rollback)"`. All `10,240` experts stay in VRAM (`23.27 GiB`), paired single-request decode beat 131K
    (`B/A` `1.040 / 1.021 / 1.156` at 8K / 32K / 100K; 8K decode `301.6 / 301.3 -> 310.3 / 316.6` tok/s), prompt
    reading was faster (`1.553 / 1.546 / 1.609`), the single-request ladder reached `1,048,056` prompt tokens at
    `181.3` tok/s decode, and 2 and 4 concurrent requests overlapped (overlapping requests decode without the MTP
    drafter per [Niko1221/Strata#8220](https://github.com/Niko1221/Strata/issues/8220)). G19 re-read `47`
    uncached tokens (each session kept its own slot) after the multi-slot Windows config-write race fix (`2107f0c`);
    scored G24 **15/18**, pilot **5/6**. The Studio route `client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`
    passed G23 and `launch-omp` smoke (`04:02:43-04:04:16Z`). Rollback is the `v0.2.27` 131K profile and route.
  - RTX 5090 (`rtx5090-win-a`): `"Alternate; 131K stays current (keeps today's decoding speed)"`.
    `win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5` passed every gate (scored G24 **15/18**, pilot
    **6/6**; `9468` experts in VRAM `21.89 GiB` and `772` in pinned host memory `1.38 GiB`), and upstream risk
    [Niko1221/Strata#8171](https://github.com/Niko1221/Strata/issues/8171) (1M with the drafter on 32 GB) did not occur, but 1M slowed decoding at every depth (`B/A` `0.764 / 0.709 / 0.607`; 8K
    `306.5 / 278.6 -> 220.7 / 226.0` tok/s; `38.8` tok/s at `1,048,056` prompt tokens).
  - RTX 3090 (`rtx3090-win-a`, RTX 3090 alone): `"Alternate; 131K stays current"`.
    `win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5` passed every gate (scored G24 **15/18**, pilot
    **5/6**; `7675` experts in VRAM `14.44 GiB` and `2565` in pinned host memory `3.76 GiB`), but 1M slowed decoding
    to about a third of 131K (`B/A` `0.335 / 0.325 / 0.332`; 8K `136.1 / 137.5 -> 45.9 / 45.8` tok/s; `8.1` tok/s at
    `1,048,056` prompt tokens).
  - The `v0.2.28+omp19.4.5` campaign (`releases/campaigns/v0.2.28+omp19.4.5.json`) stays `running`: the four Qwen4
    rows are `qualified` and the five Qwen3.8 rows are `blocked` ("not requalified"). The one-slot PRO comparison
    profile and the RTX 5090 / RTX 3090 512K fallbacks were never needed and were removed (`780dddb`).
- **Qwen4-35B-A3B 131K on Strata v0.2.27 + OMP 19.4.4 stays current on the RTX 5090 and RTX 3090 and becomes the PRO rollback (owner decision 2026-12-05, updated 2026-12-06):**
  for the first time on 2026-12-05, the current lane on every host moved from Qwen3.8 to Qwen4-35B-A3B under the
  owner's decision `"Qwen4 current on all three hosts. Build and qualify a Qwen4 Studio route now […]. The Qwen3.8
  v0.2.27 lanes become qualified alternates, with v0.2.23 as their rollbacks."` After the 2026-12-06 1M qualifications,
  the `v0.2.27` 131K lanes stay current on the RTX 5090 and RTX 3090 (keeping 131K decoding speed) and serve as the
  rollback for the PRO 1M four-slot profile and Studio route. Stock Strata's own `.strata` quantization of
  **Qwen4-35B-A3B** (`strata-engine/Qwen4-35B-A3B-Strata` at revision `e41f3637798568c4e0f7844bf14c217bbbe0f69e`) runs
  on one card
  lane runs one card and one live sequence (no batch slots, no layer split, no conversation cache or parking; a
  controlled continuation is read again in full), 131,072-token context, int8 K/V, PLE table Q8_0, stock MTP Auto
  (`--spec 2`), Loop and vision off, the standalone stock program `strata-q4-lite.exe` from `strata-q4-lite` `0.1.74`
  (published on the `v0.2.26` release; build `4b13772d7b0a`; `590,268,886` bytes, SHA-256 `11ed1b77…`), and
  `--vram-reserve 1536` on WDDM ([UPSTREAM.md](UPSTREAM.md#stock-qwen4-35b-a3b-family-strata-v0227)). Because these
  are first qualifications with no predecessor, each ran a complete same-session measurement and then its main chain
  with no version A/B and no Qwen4 rollback:
  - RTX PRO 6000 (`rtxpro6000-win-a`; rollback for the `v0.2.28` 1M four-slot current):
    `win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (Ultra; all `10,240` experts resident in VRAM,
    `23.27 GiB`, PLE Q8_0 `160,003,086` rows; prompt reading `3,768 / 3,810 / 3,546` tokens/s at 8K / 32K / 100K,
    decode `288.8 / 304.3 / 241.4` tokens/s; a repeated 32K prompt was read again in full in `8.65 s`; G14 passed on a
    complete-gate rerun after `7d74f26` and `d16faa7`; scored G24 **15/18**, pilot **5/6**), plus its Mac Studio route
    `client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (G23 passed, `launch-omp` smoke rc 0).
  - RTX 5090 (`rtx5090-win-a`):
    `win11-rtx5090-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (Ultra; all `10,240` experts resident,
    `23.27 GiB`; prompt reading `3,415 / 3,444 / 3,324` tokens/s at 8K / 32K / 100K, decode `306.2 / 302.3 / 255.8`
    tokens/s; G14/G14q/G20 passed on a complete-gate rerun; scored G24 **15/18**, pilot **6/6**).
  - RTX 3090 (`rtx3090-win-a`):
    `win11-rtx3090-qwen4-balanced-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (Balanced on the RTX 3090 alone; the 4090 is
    not used by this lane; `9,994` experts in VRAM `17.85 GiB` and `246` in pinned host memory `0.35 GiB`; prompt
    reading `1,263.5 / 1,270.1 / 1,175.7` tokens/s at 8K / 32K / 100K, decode `133.9 / 131.4 / 106.0` tokens/s; G14
    passed on a complete-gate rerun; scored G24 **15/18**, pilot **5/6**).

- **Quality-first comparison on the PRO keeps the four-slot `IQ3_S` DFlash2 incumbent (2026-11-06–07):** the three PRO
  quality-first drafts — one-slot `IQ3_S`
  (`win11-rtxpro6000-iq3s-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0`), one-slot Unsloth
  `UD-Q5_K_XL` (`win11-rtxpro6000-ud-q5kxl-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0`), and
  six-expert `DeepSeek-V4.1-Flash-1017` ISTA-DASLab `IQ2_XS` on stock `strata-dsv41` `0.1.57`
  (`win11-rtxpro6000-dsv41-iq2xs-262k-experts6-strata0.2.11-omp18.16.0`, four-shard inputs, DSpark `auto` declined at
  load, one conversation, disk-slot persistence off) — inherit no receipts and change no current lane. On 22 frozen
  private coding tasks (`16` hard + `6` base, latency treated as a practical constraint rather than a `<= 2x`
  warm-turn/agent-time bar or the 5% same-model version non-regression rule, pre-registered `+3` paired-net replacement
  threshold), neither candidate beat the four-slot `IQ3_S` DFlash2 incumbent (`21/22` vs `20/22` on `UD-Q5_K_XL`, and
  `5/7` on `DeepSeek IQ2_XS` when the owner stopped its trial after `7` of `22` tasks, its best reachable paired net
  being `-1`), and the owner kept four batch slots (`"Skip second trials"`, `"We don't need to artificially restrict it
  to 1 session, C=4 is fine."`;
  [2026-11-07 update](#update-2026-11-07-quality-first-comparison-on-the-pro-keeps-the-four-slot-iq3_s-incumbent),
  [DeepSeek admission](UPSTREAM.md#deepseek-v41-flash-comparison-admission),
  [Qwen one-slot admissions](UPSTREAM.md#pro-quality-first-one-slot-comparison-admissions)). Other DeepSeek sets,
  six-shard layouts, vision, `--parallel` on DeepSeek and OMP config-rendering changes stay out of scope.
- **The PRO Qwen3.8 four-slot DFlash2 lane on Strata v0.2.27 + OMP 19.4.4 is the qualified alternate for parallel work and 262K context:**
  on `rtxpro6000-win-a`, `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4`
  (engine `strata-engine` `0.1.73`, published on `v0.2.25`, build `5fc48465d8f7+cuda13.0`) is a qualified alternate
  rolling back to its `v0.2.23` four-slot DFlash2 predecessor
  `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0`, while the `v0.2.13`
  tuned-pack profile `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`
  stays a qualified non-current alternate (`"List it again as a qualified PRO alternate"`; not the rollback; the
  `v0.2.22` `df2` profile moves to earlier qualified history). Setup writes the same config as `v0.2.23`, and the
  server start contract, drafting pins, model pins, `strata.ple_io: "direct"`, `setup_args.kv_streaming: "off"`,
  `parallel_stack` + `gdn_stack` in `strata.engine_env`, and `"undeclared_tool_calls": "call"` are unchanged
  ([UPSTREAM.md](UPSTREAM.md#stock-strata-v0227)). Across three paired cold starts against `v0.2.23`, 4 of 90 checks
  missed: four concurrent short requests TTFT p50 `1.852` `[1.507, 2.055, 2.049]` (`0.309 s -> 0.579 s`) while p95
  (`1.196 / 1.218 s`) and max (`1.399 / 1.408 s`) held; two-request TPOT max `1.058`; and four-request largest output
  gap p95 `1.129` and max `1.257` (one pair). Throughput (`0.9998 / 0.9950 / 0.9985` c1/c2/c4), per-request rate
  (`0.975-1.023`), TTFT p50 c1/c2 (`0.998 / 0.995`), TPOT p50 (`0.976-1.028`), cold prefill 8K / 32K / 100K
  (`0.998 / 0.998 / 0.998`), and request walls (`0.963-1.005`) were level. The owner overrode the miss (`"Override the
  4/90 miss: v0.2.27 PRO and route become current; v0.2.23 becomes the rollback"`), and then made Qwen4 current, so
  this lane and its Studio route become qualified alternates. Its requalification chain passed every gate (G24
  **14/18**, pilot **5/6**, conversation cache `48,896 MiB` in G19;
  [2026-12-05 update](#update-2026-12-05-strata-v0227-with-omp-1944-qwen4-35b-a3b-becomes-current-on-every-host-and-the-studio-route-with-qwen38-v0227-alternates)).
  Its Mac Studio route `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4` passed G23 after the
  client root fetched its pinned OMP client (`tunnel TTFT 0.138 s`, `launch-omp` smoke rc 0), rolling back to the
  `v0.2.23` route; the `v0.2.13` `df2tuned` alternate route stays qualified for the tuned-pack alternate. The `v0.2.16`
  tuned-pack draft and route, the `v0.2.13` `df2conf055` draft, the `v0.2.12` two-pass drafts and the `v0.2.11` and
  `v0.2.9` comparison-only drafts stay unqualified. Risks: GDN tensor-core prompt numerics are not bit-exact upstream;
  four-request short-prompt TTFT p50 is slower than on `v0.2.23`; and `strata.engine_env` and DFlash2 pins require a
  fresh source review at the next engine release.
- **The RTX 5090 262K Coder lane on Strata v0.2.27 + OMP 19.4.4, the 131K Coder lane on v0.2.23 + OMP 19.3.0, and the full-model IQ3_S 131K low-RAM lane on v0.2.13 are qualified alternates:**
  on `rtx5090-win-a`, Qwen4 Ultra is current, and
  `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.27-omp19.4.4` (engine `0.1.73`) is the qualified 262K
  Coder alternate rolling back to `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0` (the
  `v0.2.22` 262K profile moves to earlier qualified history). It keeps `strata.engine_env` `gdn_stack`,
  `setup_args.kv_streaming: "off"` (34 GiB available-RAM start floor), `strata.kv_grow: true`, Strata
  `"undeclared_tool_calls": "call"` and stock's Coder model revision `bba88856f8c3c0c9e40e45f82d05e228b814ac43`.
  Across three paired cold starts against `v0.2.23`, 5 of 88 checks missed: single-request largest output gap p50
  `1.222` `[0.995, 1.737, 1.055]`, p95 `1.432`, max `1.451` (`12.9-13.2 ms -> 16.3-19.8 ms`; three concurrent requests
  `0.998-1.004`), and a repeated 32K prompt's first token `1.081` (A `55.1 / 66.9 / 53.7 ms`, B `67.4 / 55.0 / 67.4 ms`;
  prompt time `38-40 ms` in both). Throughput (`w1 1.0075 / w3 1.0012`), per-request (`1.0097 / 0.9969`), TTFT p50
  (`1.0245 / 0.9980`), TPOT p50 (`0.9902 / 1.0029`) and cold prefill 8K / 32K / 100K (`0.9997 / 1.0076 / 0.9994`) were
  level. The owner overrode the miss (`"Override the 5/88 miss: v0.2.27 262K becomes current; v0.2.23 262K becomes the
  rollback; the v0.2.23 131K stays the qualified alternate"`), and then made Qwen4 current, so this lane becomes a
  qualified alternate. Its requalification passed every gate after fixes for headless logon-screen graphics clients
  (`0740838` + `ac1a4ff`) and G18 partial reads under OMP `19.4`'s `path:-N` selector (`260ac6b`), with G18/G18L
  passing on the third complete-gate rerun (scored G24 **17/18**, pilot **5/6**). The RTX 5090 131K Coder lane was not
  requalified on `v0.2.27` by decision: `win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0` stays the qualified
  131K Coder alternate (rolling back to `win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1`), and the `v0.2.27` 131K
  Coder draft stays a draft (campaign row blocked: not requalified, by decision). The full-model IQ3_S 131K low-RAM
  resident profile `win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3` keeps its role as a qualified alternate.
  Operating condition for the 262K Coder lane is unchanged: the host's Docker Desktop and WSL (which run its production
  NInfer container) must be stopped, and after WSL restarts that container is returned through the owner's fleet
  controller or recreated by the owner's pinned relaunch script.
- **The RTX 4090 + RTX 3090 pair Qwen3.8 lane qualifies on Strata v0.2.27 + OMP 19.4.4 as the pair host's alternate for 262K context:**
  on `rtx3090-win-a`, Qwen4 Balanced runs on the RTX 3090 alone as the host's current lane. For the two-card Qwen3.8
  `--draft-conf 0.5` two-pass DFlash2 profile
  (`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.27-omp19.4.4`,
  engine `0.1.73`), setup and start pins are unchanged from `v0.2.23`, and nothing in engine `0.1.73` addresses
  Niko1221/Strata#6583, #6308 or #6316. Engine `0.1.73`'s stage order and start lines were measured first: configured
  order `[1, 0]` is kept with layers 0-23 / 24-47 (`1905be2`) and the stock line `"cards in stage order: GPU 1, then
  GPU 0"`. Across three paired cold starts against `v0.2.23`, 1 of 96 checks missed: single-request largest output gap
  p50 `1.063` `[0.691, 1.222, 1.419]` (`32.8 -> 35.3 ms`; its p95 and max improved, `48.2 -> 44.2` and `50.0 -> 45.1 ms`),
  while throughput (`0.986 / 1.003`), TTFT p50 (`0.998 / 0.998`), TPOT p50 (`1.012 / 0.989`) and cold prefill
  8K / 32K / 100K / 200K (`0.996 / 0.998 / 0.9995 / 0.9996`) were level. The owner decided `"Override the 1/96 miss:
  run the v0.2.27 pair main now (about 45–70 min); it becomes current only if every gate passes"`.
  Its requalification chain under that override (`06:12-06:57Z`) passed every gate (G10, the tracer, G12, G13, G14,
  G14q, G15, G16-G20 with G18L, G26 and G21; scored G24 **17/18**, pilot **5/6**). Because Qwen4 Balanced is current on
  this host, the profile is the pair host's qualified Qwen3.8 alternate (RTX 4090 + RTX 3090, 262K, `--draft-conf 0.5`
  DFlash2), rolling back to the `v0.2.23` pair profile
  `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0`;
  the `v0.2.16` pair profile
  `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0`
  moves to earlier qualified history.
  The `v0.2.10` `pw2` `env86g` MTP profile stays an older qualified pair alternative, and the `v0.2.22` pair draft,
  `v0.2.13` `env86gt` and `env86gts` drafts, `v0.2.12` W4A8 draft, `v0.2.8` stock-residency draft and held `v0.2.7`
  drafts stay unqualified. Stated risks: GDN numerics are not bit-exact; the two-card cold-prefill gap
  (Niko1221/Strata#6583) is unchanged in engine `0.1.73`; DFlash2 output arrives in verified bursts; and engine-env,
  DFlash2 and `strata.drafting_args` pins need a fresh source review at the next engine release.
- **Integration qualification ≠ task quality ≠ runtime comparison ≠ default replacement:** each local ledger's
  21 pass and 3 not applicable (G22, G23 and G25) establishes integration correctness within stated limits, not
  perfection on coding tasks (G24 scored `15/18` on all three `v0.2.28` Qwen4 1M lanes — PRO Ultra 1M four-slot,
  RTX 5090 Ultra 1M and RTX 3090 Balanced 1M, all with `bugfix-a`, `bugfix-b`, `multifile-regression`, `long-context`
  and `continuation` `3/3` and `tool-loop` `0/3`, reported on OMP `19.4.5` — `15/18` on all three `v0.2.27` Qwen4 131K
  lanes — PRO Ultra, RTX 5090 Ultra and RTX 3090 Balanced — `14/18` on the `v0.2.27` PRO Qwen3.8 alternate and `17/18`
  on the `v0.2.27` RTX 5090 262K Coder and pair `df2conf05` alternates, versus `15/18` on the `v0.2.23` PRO `df2` and
  pair `df2conf05`, `14/18` on the `v0.2.23` RTX 5090 262K and `17/18` on the `v0.2.23` RTX 5090 131K Coder, `15/18` on
  the `v0.2.22` PRO `df2`, `14/18` on the `v0.2.22` RTX 5090 262K and `16/18` on the `v0.2.22` RTX 5090 131K Coder,
  `15/18` on the `v0.2.16` PRO `df2` and RTX 5090 131K Coder and `16/18` on the `v0.2.16` pair `df2conf05` and the
  `v0.2.16` RTX 5090 262K draft that failed G15, `15/18` on the `v0.2.13` PRO `df2` and `df2tuned`, `16/18` on the
  `v0.2.13` RTX 5090 262K `envg`, 131K Coder, full-model `IQ3_S` 131K low-RAM and pair `df2conf05`, `15/18` across all
  six qualified `v0.2.12` + OMP `18.18.0` server chains, `15–17/18` on `v0.2.11`, `16–18/18` on `v0.2.10` and `14/18`
  on `v0.2.9`, with task failures retained in the denominator; `v0.2.27` G24 is reported on OMP `19.4.4`, not
  like-for-like with `19.3.0`; OMP `19.3.0`'s `async.printWake: true`, OMP `19.0.0`'s system-prompt rewrite, and OMP
  `18.18.3`'s and `18.17`'s agent-surface changes also make G24 not comparable across OMP versions) and not runtime
  superiority. Each requalify run exits 1 when any coding-evaluator attempt fails; gate verdicts are separate.
- **Follow-up work packages (status):** the `v0.2.28+omp19.4.5` campaign (`releases/campaigns/v0.2.28+omp19.4.5.json`)
  stays `running` with its four Qwen4 1M rows `qualified` and its five Qwen3.8 rows `blocked` ("not requalified": the
  `v0.2.27` Qwen3.8 lanes stay the qualified alternates); the unrun one-slot PRO comparison profile and the RTX 5090 /
  RTX 3090 512K fallbacks were removed (`780dddb`). The `v0.2.27` RTX 5090 131K Coder draft stays a draft (campaign row
  blocked: not requalified, by decision); the `v0.2.22` pair draft
  (`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.22-omp19.2.1`,
  38 of 96 A/B checks missed, `"Keep v0.2.16 conf05 current"`, no gate ran) and the two `v0.2.16` drafts, the PRO
  tuned DFlash2 pack
  (`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0`, 17 of 90 A/B
  checks missed, not overridden; its Studio route never ran G23) and the RTX 5090 262K profile
  (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.16-omp19.0.0`, G15 failure), stay unqualified with
  `"Not qualified"` blockers recorded in their manifests; the G15 restart fault (the first answer after the server
  restarts a stopped engine can ignore the conversation;
  [Strata#6316](https://github.com/Niko1221/Strata/issues/6316); it did not recur on `v0.2.22`, `v0.2.23` or `v0.2.27`)
  and the pair's slower cold prompt reads ([Strata#6308](https://github.com/Niko1221/Strata/issues/6308); the two-card
  gap is discussed in Niko1221/Strata#6583; nothing in engine `0.1.73` addresses #6583, #6308 or #6316) are reported
  upstream. The five `v0.2.13` drafts — pair `env86gt`
  (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`,
  6 of 96 A/B checks missed on one 32K request), pair `STRATA_QSA_SPLIT_ATTN`
  (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gts-strata0.2.13-omp18.18.3`,
  2 of 96 checks missed, targeted cold decode `1.003 < 1.02`), RTX 5090 `STRATA_SPEC_COST`
  (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgc-strata0.2.13-omp18.18.3`, 3 of 88 and 2 of 88 checks missed, cold
  decode `1.012 < 1.02`, not adopted), RTX 5090 full-model `IQ3_S` 262K low-RAM screen
  (`win11-rtx5090-iq3s-262k-lowram-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3`, first start refused on missing elastic
  K/V line) and PRO standard-pack `--draft-conf 0.55`
  (`win11-rtxpro6000-iq3s-262k-slots4-df2conf055-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`, withdrawn
  before install) — stay unqualified drafts with `"Not qualified"` blockers recorded in their manifests (`b2e9730`), and
  `STRATA_HC_UPMIX` (prompt-only), the PLE/dense side group and `STRATA_PF_FUSED_NT` / `PF_BATCH` (no stock value,
  unverified on `sm_120`), `HC_UPMIX` on four slots, two-pass on the PRO and RTX 5090 (`v0.2.12` results stand), `--spec`
  pins (deferred) and OMP `ask.enabled: false` are not adopted; the `v0.2.12` PRO two-pass server and Studio route drafts
  (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpgt-parking-strata0.2.12-omp18.18.0` and
  `client-rtxpro6000-262k-df2-pledirect-kvvram-envpgt-strata0.2.12-omp18.18.0`, 3 of 96 A/B checks missed, `"Keep the
  base"`), the `v0.2.12` RTX 5090 two-pass draft
  (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0`, published failing ledger on G18, `"Keep
  envg current"`), and the `v0.2.12` pair W4A8 draft
  (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gw-strata0.2.12-omp18.18.0`,
  no cold-TTFT gain, 32K decode `0.917x`) stay unqualified drafts with their reasons recorded in their manifests
  (`1011368`); the PRO `v0.2.11` quality-first comparison drafts
  (`win11-rtxpro6000-iq3s-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0`,
  `win11-rtxpro6000-ud-q5kxl-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0` and
  `win11-rtxpro6000-dsv41-iq2xs-262k-experts6-strata0.2.11-omp18.16.0`) stay comparison-only drafts after the
  2026-11-06–07 22-task comparison kept the four-slot `IQ3_S` DFlash2 incumbent, the PRO `v0.2.11` `UD-Q4_K_XL`
  comparison screen
  (`win11-rtxpro6000-ud-q4kxl-262k-slots4-batchmtp-pledirect-parking-strata0.2.11-omp18.16.0`: slower than the `v0.2.11`
  four-slot IQ3_S batch-MTP profile in every measured workload: single-request decode 0.85–0.91x, total throughput
  0.73–0.84x) and the PRO `v0.2.9` model candidates (`win11-rtxpro6000-ud-iq4xs-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0`
  and `win11-rtxpro6000-nvfp4-qad-262k-slots4-batchmtp-strata0.2.9-omp18.15.0`, plus their Mac Studio routes) stay
  comparison-only drafts while a 30-task Terminal-Bench comparison has not run, and the `v0.2.11` RTX 5090 131K profile
  (`win11-rtx5090-coder-iq1m-131k-strata0.2.11-omp18.16.0`) stays an unqualified draft after failing G15 twice.
- **Undeclared `xd://` device calls (owner decision 2026-11-12, adopted on 2026-11-19):** before OMP 19.1.0,
  launch-omp sessions mount `ast_edit` and `debug` under `xd://` without declaring them. Under stock Strata's default
  `undeclared_tool_calls: "text"`, a model that calls either by name ends its run with exit 0 and the work undone
  ([finding](UPSTREAM.md#stock-xd-devices-and-stratas-undeclared-call-policy)). The owner decided that new profiles pin
  `"undeclared_tool_calls": "call"`, and every `v0.2.16`, `v0.2.22`, `v0.2.23` and `v0.2.27` Qwen3.8 profile does:
  install writes it with stock `write_config` and verifies the generated config. Stock exposes the setting on neither
  `/config` nor `/props`, so the proof is the config file's identity. Every `v0.2.13` or older profile, including the
  PRO tuned-pack and RTX
  5090 IQ3_S 131K low-RAM alternates, keeps `"text"`. From OMP 19.1.0, mounted tools are bash commands instead of
  `xd://` devices ([OMP 19.2.1 surface](UPSTREAM.md#stock-omp-1921-surface)). Reported upstream as
  [Strata#5888](https://github.com/Niko1221/Strata/issues/5888).
- **G25 kept NInfer:** paired single-GPU G25 runs on 2026-10-03 met neither frozen superiority threshold (more
  completions or faster joint successes), so NInfer stays where it runs and no host switched its default runtime.
- **Boundaries that remain fixed:** no cloud fallback (every chat role routes to the pinned Strata provider); no
  durable engine state (after any engine restart OMP replays and cold-prefills the transcript); client routes
  inherit no server evidence and qualify no fleet or other client platform; each profile keeps its own root and
  ledger without repairing or replacing earlier ledgers; and qualification does not authorize a default switch or
  release publication.

<details>
<summary>Earlier qualified lineage and single-card / display rollback restrictions</summary>

On the RTX PRO 6000 and Mac Studio route, the current tuned OpenUncensored `Q8_0` lane (2026-12-07) rolls back to the
Ultra 1M four-slot lane (`v0.2.28` + OMP `19.4.5`), which rolls back to the 2026-12-05 Qwen4 131K profile and route
(`win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`
and `client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`). On the RTX 5090 and RTX 3090, the current
Qwen4 131K lanes (`v0.2.27` + OMP `19.4.4`) remain first qualifications with no Qwen4 rollback, while the `v0.2.28` 1M
profiles are qualified alternates. The Qwen3.8 rollbacks keep the same models, contexts and display placement as
their qualified alternates: on the PRO and the Mac Studio route, their 2026-11-29 Strata v0.2.23 with OMP 19.3.0
four-slot DFlash2 predecessors
(`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0` and
`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0`; while the 2026-11-09 Strata v0.2.13 with
OMP 18.18.3 tuned-pack profile `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`
and route `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3` stay qualified non-current
alternates, not rollbacks); on the RTX 5090 262K Coder alternate, its 2026-11-29 Strata v0.2.23 with OMP 19.3.0
predecessor (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0`); on the RTX 5090 131K Coder
alternate (`v0.2.23`, not requalified on `v0.2.27`), its 2026-11-27 Strata v0.2.22 with OMP 19.2.1 predecessor
(`win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1`; while the 2026-11-09 Strata v0.2.13 with OMP 18.18.3
full-model IQ3_S 131K low-RAM resident profile `win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3` is a qualified
non-current alternate, not a rollback); and on the pair's `v0.2.27` Qwen3.8 alternate, its 2026-11-29 Strata v0.2.23
with OMP 19.3.0 `--draft-conf 0.5` DFlash2 predecessor
(`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0`,
with the `v0.2.10` `pw2` `env86g` MTP profile kept as an older qualified pair alternative).
Earlier history stays qualified in its own roots and ledgers: the 2026-11-27 Strata v0.2.22 with OMP 19.2.1 PRO
four-slot DFlash2 (`slots4-df2-pledirect-kvvram-envpg-parking`), RTX 5090 262K (`coder-iq1m-262k-kvvram-kvgrow-envg`)
and Studio DFlash2 (`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1`) profiles; the 2026-11-19
Strata v0.2.16 with OMP 19.0.0 PRO
four-slot DFlash2 (`slots4-df2-pledirect-kvvram-envpg-parking`), RTX 5090 131K (`coder-iq1m-131k`), pair `--draft-conf 0.5`
DFlash2 (`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0`)
and Studio DFlash2
(`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0`) profiles; the 2026-11-09 Strata v0.2.13
with OMP 18.18.3 PRO four-slot DFlash2 (`slots4-df2-pledirect-kvvram-envpg-parking`), RTX 5090 262K
(`coder-iq1m-262k-kvvram-kvgrow-envg`) and 131K (`coder-iq1m-131k`), pair `--draft-conf 0.5` DFlash2
(`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`)
and Studio DFlash2 (`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3`) profiles; the
2026-11-07–08 Strata
v0.2.12 with OMP 18.18.0 PRO four-slot DFlash2 (`slots4-df2-pledirect-kvvram-envpg-parking`) and tuned-pack
(`slots4-df2tuned-pledirect-kvvram-envpg-parking`), RTX 5090 262K (`coder-iq1m-262k-kvvram-kvgrow-envg`) and 131K
(`coder-iq1m-131k`), pair two-pass DFlash2
(`df2-disp4090-roles-split24-trimweights-pledirect-env86gt`) and DFlash2 base
(`df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking`) and Studio DFlash2 and tuned-pack
(`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0` and
`client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0`) profiles; the 2026-11-06 Strata
v0.2.11 with OMP 18.16.0 PRO four-slot DFlash2 (`slots4-df2-pledirect-kvvram-envpg-parking`) and batch-MTP
(`slots4-batchmtp-pledirect-kvvram-envpg-parking`), RTX 5090 262K (`coder-iq1m-262k-kvvram-kvgrow-envg`), pair DFlash2
(`df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking`) and Studio DFlash2 and batch-MTP
(`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0` and
`client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0`) profiles; the 2026-11-03 Strata v0.2.10
with OMP 18.16.0 PRO (`slots4-batchmtp-pledirect-kvvram-envpg-parking`), RTX 5090 262K (`coder-iq1m-262k-kvvram-kvgrow-envg`)
and 131K (`coder-iq1m-131k`; five superseded RTX 5090 roots were deleted on 2026-11-09 with the owner's approval),
pair DFlash2 (`df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking`) and Studio route
(`client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0`) profiles; the v0.2.9 with OMP 18.15.0
profiles (`slots4-batchmtp-pledirect-kvvram-envpg-parking` and `slots4-batchmtp-pledirect-parking` on the PRO,
`coder-iq1m-262k-kvvram-kvgrow-envg`, `coder-iq1m-262k` and `coder-iq1m-131k` on the RTX 5090,
`roles-split24-trimweights-pledirect-env86g-parking` and `roles-split24-trimweights-pledirect-parking` on the pair, and
`client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0` and
`client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0` on the Studio route); v0.2.8 with OMP 18.14.0 on the
PRO (`slots4-batchmtp-pledirect-parking`, `slots4-pledirect-parking` and `slots4-parking`), the RTX 5090
(`coder-iq1m-262k` and `coder-iq1m-131k`), the pair (`roles-split24-trimweights-pledirect-parking` and
`roles-pledirect-parking`), and the Studio route (`client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0` and
`client-rtxpro6000-262k-strata0.2.8-omp18.14.0`);
v0.2.7 with OMP 18.13.2 on all three hosts (the PRO `slots4-parking`, the RTX 5090 262K and 131K
profiles, and the pair `roles-pledirect-parking`) and the Studio route; v0.2.3 with OMP 18.12.6 on all three hosts
(including both the 131K and 262K RTX 5090 profiles, whose host integration roots were removed on 2026-11-02 with the
owner's approval, and the PRO and pair `v0.2.3–v0.2.9` superseded roots pruned on 2026-11-06 with the owner's approval,
plus the pair's stock-roles profile
`win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.3-omp18.12.6`) and the Studio route; v0.2.1 with
OMP 18.10.1 on all three hosts and the Studio route (on 2026-10-28 the v0.2.1 integration roots were removed on every
host, so v0.2.1 profiles are earlier qualified history in their ledgers, no longer installed rollbacks); v0.1.44.1 with
OMP 18.10.1 on the PRO and RTX 5090 (including the 262K profile) and v0.1.43.1 on the pair; the PRO and RTX 5090
profiles on v0.1.43.1 and v0.1.43 with OMP 18.10.1, and the pair's v0.1.43 profile; each host's same 262K or 131K
profile on Strata v0.1.42 with OMP 18.8.9, then on the pair,
`win11-rtx3090-rtx4090-iq3s-131k-pw2-disp4090-strata0.1.42-omp18.8.9` keeps the same display placement on the RTX 4090,
while the earlier `win11-rtx3090-rtx4090-iq3s-131k-pw2-strata0.1.42-omp18.8.9` requires moving the display back to the
RTX 3090. On the PRO and RTX 5090, earlier history stays qualified: on the PRO, Strata v0.1.41 with OMP 18.8.6 and the
same choices at 262,144 tokens, then at 131,072 tokens, then Strata v0.1.40.3 with OMP 18.8.4, then OMP 18.8.3, and
before it OMP 18.8.0 with Strata v0.1.40.2; on the RTX 5090, Strata v0.1.41 with OMP 18.8.6 and the same Coder IQ1_M,
then Strata v0.1.40.3 with OMP 18.8.4, then the fourth tuple (OMP 18.4.10, Strata v0.1.34, Coder IQ1_M), which also
remains the qualified record of the RTX 4090 in stock low-RAM mode (`rtx4090-win-a`). The single-card RTX 3090 profiles,
`win11-rtx3090-coder-iq1m-131k-strata0.1.40.3-omp18.8.4` and the fourth tuple's, stay qualified for single-card RTX
3090 hosts, but are not rollbacks on `rtx3090-win-a` while both cards are installed: those profiles name GPU 0, now the
RTX 4090. On the Mac Studio, the 0.2.22 DFlash2, 0.2.16 DFlash2, 0.2.13 DFlash2, 0.2.12 DFlash2 and tuned-pack, 0.2.11
DFlash2 and batch-MTP, 0.2.10 `kvvram-envpg`, 0.2.9 `kvvram-envpg` and batch-MTP base, 0.2.8 batch-MTP and
`slots4-parking`, 0.2.7, 0.2.3, 0.2.1, 0.1.44.1, 0.1.43.1, 0.1.43 and 0.1.42 262K routes and the 0.1.41 131K route
remain earlier qualified history.

</details>

| Date | What was decided | Section |
|---|---|---|
| 2026-12-07 | Under the owner's packet (`"The user selected **OpenUncensored** for the lead and explicitly requires matching the functionality and performance of the already working 1M lead."`), the publisher's **OpenUncensored Qwen4-35B-A3B Q8_0** GGUF with its Q8 MTP drafter becomes the RTX PRO 6000's current lane and Studio route on stock Strata v0.2.28 (`strata-q4-lite` 0.1.75.1 `strata.exe`, stock's GGUF route) + OMP 19.4.5, keeping the 1M four-slot contract, tuned with three measured stock settings (`--prefill auto:32768`, `STRATA_TOPK_SPLIT=1`, `STRATA_SELECT_TWO_PASS=1`). Against the Ultra 1M lead it reads a 1M-token prompt in `110.3 s` instead of `239.7 s` and decodes at `274.0` instead of `181.3` tokens/s there; G24 is `13/18` against the Ultra's `15/18` (tool-loop `0/3` on both). The Ultra 1M profile and route become the rollback; ledgers stay draft until their suite, CI and not-applicable receipts are bound. `launch-omp --dev` adds the everyday development session. | [Update, 2026-12-07: OpenUncensored Qwen4 Q8_0 lead](#update-2026-12-07-openuncensored-qwen4-35b-a3b-q8_0-becomes-current-on-the-rtx-pro-6000-and-studio-route-tuned-with-three-stock-settings) |
| 2026-12-06 | Strata v0.2.28 (`strata-q4-lite` 0.1.75.1) + OMP 19.4.5 ([campaign](../releases/campaigns/v0.2.28+omp19.4.5.json), PR `alphastorm/omp-strata#109`): Qwen4-35B-A3B at 1,048,576-token (1M) context passes every gate on all three hosts (G24 15/18 each) and the Studio route. On the RTX PRO 6000, the 1M four-slot profile and Studio route become **current** (`"1M four-slot becomes current with its Studio route; [the owner's Studio launcher] moves to that route (today's route stays as the rollback)"`), rolling back to `v0.2.27` 131K. On the RTX 5090 (`"Alternate; 131K stays current (keeps today's decoding speed)"`) and RTX 3090 (`"Alternate; 131K stays current"`), the 1M profiles are **qualified alternates** while `v0.2.27` 131K stays current. Qwen3.8 lanes were not requalified on `v0.2.28`; the `v0.2.27` Qwen3.8 lanes stay the qualified alternates. | [Update, 2026-12-06: Strata v0.2.28 with OMP 19.4.5, Qwen4 1M](#update-2026-12-06-strata-v0228-with-omp-1945-qwen4-35b-a3b-1m-four-slot-becomes-current-on-the-rtx-pro-6000-and-studio-route-with-1m-alternates-on-the-rtx-5090-and-rtx-3090) |
| 2026-12-05 | Strata v0.2.27 (`strata-q4-lite` 0.1.74 for Qwen4, `strata-engine` 0.1.73 for Qwen3.8) + OMP 19.4.4 ([campaign](../releases/campaigns/v0.2.27+omp19.4.4.json), PR `alphastorm/omp-strata#107`): under `"Qwen4 current on all three hosts. Build and qualify a Qwen4 Studio route now […]. The Qwen3.8 v0.2.27 lanes become qualified alternates, with v0.2.23 as their rollbacks."`, **Qwen4-35B-A3B** becomes the current lane on all three hosts (PRO Ultra, RTX 5090 Ultra, RTX 3090 Balanced on the 3090 alone; first qualifications, G24 15/18 each) and on the Studio route (G23 pass, `launch-omp` smoke rc 0), serving one request at a time with 131K context; the Qwen3.8 v0.2.27 lanes for parallel work and 262K context become qualified alternates rolling back to v0.2.23 — PRO four-slot DFlash2 (G24 14/18) and Studio route (G23 pass, tunnel TTFT 0.138 s) under `"Override the 4/90 miss: v0.2.27 PRO and route become current; v0.2.23 becomes the rollback"`, RTX 5090 262K Coder (G24 17/18) under `"Override the 5/88 miss: v0.2.27 262K becomes current; v0.2.23 262K becomes the rollback; the v0.2.23 131K stays the qualified alternate"`, and the RTX 4090 + RTX 3090 pair `df2conf05` (1-of-96 A/B miss; every gate passed, G24 17/18) under `"Override the 1/96 miss: run the v0.2.27 pair main now (about 45–70 min); it becomes current only if every gate passes"`; RTX 5090 131K Coder was not requalified (v0.2.23 stays qualified alternate; v0.2.27 131K draft blocked); v0.2.22 PRO, RTX 5090 262K and Studio route and the v0.2.16 pair move to earlier qualified history | [Update, 2026-12-05: Strata v0.2.27 + OMP 19.4.4, Qwen4-35B-A3B current with Qwen3.8 alternates](#update-2026-12-05-strata-v0227-with-omp-1944-qwen4-35b-a3b-becomes-current-on-every-host-and-the-studio-route-with-qwen38-v0227-alternates) |
| 2026-11-29 | Strata v0.2.23 (engine 0.1.70) + OMP 19.3.0 qualifies on every host and the Studio route after windows on 2026-11-29 ([campaign](../releases/campaigns/v0.2.23+omp19.3.0.json), complete; qualification `68a0a52`, publication `a8707cb`, CI matrix `3b3c22c`); every lane's version A/B missed, so every promotion rests on an owner override: PRO four-slot DFlash2 `df2` current under `"Override the 3/90 miss: v0.2.23 PRO and Studio route become current. v0.2.22 stays as the rollback."` for its 3-of-90 miss in very short prompt reads (G24 15/18, Studio route G23 pass at 0.138 s tunnel TTFT, rolling back to v0.2.22 `df2`); RTX 5090 262K `envg` default under `"Override the 8/88 miss: 262K becomes current and 131K a qualified alternate. v0.2.22 262K stays as the rollback."` (G24 14/18, rolling back to v0.2.22 262K) and 131K Coder alternative (follows the 262K A/B, G24 17/18, rolling back to v0.2.22 131K); pair `df2conf05` current under `"Override: run the pair's main gates now (about 25 min), then make it current only if every gate passes"` for its 45-of-96 cold-prefill miss against v0.2.16 (Niko1221/Strata#6583; every gate passed, G24 15/18, rolling back to v0.2.16 `df2conf05`); every OMP launch runs with `OMP_AUTH_ENCRYPT=0`; G15 passed on every lane, and no defect was found during the windows | [Update, 2026-11-29: v0.2.23 + OMP 19.3.0 on every host and the Studio route](#update-2026-11-29-strata-v0223-with-omp-1930-qualifies-on-every-host-and-the-studio-route-under-owner-overrides) |
| 2026-11-27 | Strata v0.2.22 (engine 0.1.69) + OMP 19.2.1 qualifies on the PRO, the RTX 5090 262K default and 131K alternative and the Studio route after windows on 2026-11-26 and 2026-11-27 ([campaign](../releases/campaigns/v0.2.22+omp19.2.1.json), qualification `6917557`, CI matrix `c591334`): PRO four-slot DFlash2 `df2` current under `"Override: run main + Studio G23 now"` for its 8-of-90 version A/B miss in very short prompt reads (G24 15/18 in the complete-gate rerun at `8a3584b`, Studio route G23 pass at 0.141 s tunnel TTFT, rolling back to v0.2.16 `df2`); RTX 5090 262K `envg` default on stock's re-pinned Coder revision under `"Override: one more window runs the 262K and 131K mains (production down about 1 to 1.5 h, then restored)"` for its 6-of-88 miss, then `"Include it, with its one allowed G18l rerun. If G18l fails again, 262K stays on v0.2.13."` after a G18 failure (G24 14/18, rolling back to v0.2.13 262K); RTX 5090 131K Coder alternative (follows the 262K window, G24 16/18, rolling back to v0.2.16 131K); the pair stays on v0.2.16 under `"Keep v0.2.16 conf05 current"` after its v0.2.22 draft missed 38 of 96 checks (no gate ran); two harness defects fixed in the third fix round (`8a3584b`, `b46516d`) under `"Allow one more fix round for these two defects (with regression tests), then rerun as described"`; G15 passed on every lane that ran it (Strata#6316 did not recur) | [Update, 2026-11-27: v0.2.22 + OMP 19.2.1 on the PRO, RTX 5090 262K and 131K and Studio route; pair stays on v0.2.16](#update-2026-11-27-strata-v0222-with-omp-1921-qualifies-on-the-pro-the-rtx-5090-262k-default-and-131k-alternative-and-the-studio-route-the-pair-stays-on-v0216) |
| 2026-11-19 | Strata v0.2.16 (engine 0.1.62) + OMP 19.0.0 qualifies on the PRO, the RTX 5090 131K alternative, the pair and the Studio route after windows on 2026-11-19 ([campaign](../releases/campaigns/v0.2.16+omp19.0.0.json)): PRO four-slot DFlash2 `df2` current under `"Override the DFlash2 lane's miss: run its main + Studio G23 as the new current release."` for its 15-of-90 version A/B miss, after a G15 failure and the owner-approved complete G15 rerun passed (G24 15/18, Studio route G23 pass at 0.179 s tunnel TTFT + `"ROUTE OK"`, rolling back to v0.2.13 `df2`); RTX 5090 131K Coder alternative (follows the 262K window, G15 pass, G24 15/18, rolling back to v0.2.13 131K); pair `df2conf05` current under `"Override the miss and qualify it."` for its 30-of-96 version A/B miss (cold prompt reads 6-12% slower, Strata#6308; G24 16/18; five more G15 runs passed), rolling back to v0.2.13 `df2conf05`; the RTX 5090 262K default stays on v0.2.13 under `"Keep v0.2.13 262K as the 5090's current release; v0.2.16 131K qualifies as an alternate"` after the overridden v0.2.16 262K draft failed G15 (Strata#6316); the v0.2.16 PRO tuned pack (17/90 A/B misses, not overridden) and its Studio route stay drafts with `"Not qualified"` blockers; display-attached GPUs tolerate 4,096 MiB of foreign use (`014090a`), and every v0.2.16 profile pins `"undeclared_tool_calls": "call"` | [Update, 2026-11-19: v0.2.16 + OMP 19.0.0 on the PRO, RTX 5090 131K, pair and Studio route; 262K stays on v0.2.13](#update-2026-11-19-strata-v0216-with-omp-1900-qualifies-on-the-pro-the-rtx-5090-131k-alternative-the-pair-and-the-studio-route-the-rtx-5090-262k-default-stays-on-v0213) |
| 2026-11-09 | Strata v0.2.13 (engine 0.1.59) + OMP 18.18.3 qualifies on every host and the Studio routes after exclusive windows on 2026-11-09: PRO four-slot DFlash2 `df2` current (window 8 `--spec 8`, G24 15/18, Studio route G23 pass at 0.217 s TTFT + `"ROUTE OK"`, published in `2af52b8`, rolling back to v0.2.12 `df2`) and PRO stock tuned DFlash2 pack (`df2tuned` at `--draft-conf 0.55`, G24 15/18, Studio route G23 pass at 0.181 s TTFT + `"ROUTE OK"`, published in `8ab88b0`) qualified as a non-current alternate under `"Override the base as current, and also qualify the tuned pack as an alternate"`; RTX 5090 262K `envg` default (88/88 A/B pass, G24 16/18, published in `d3c96fb`, rolling back to v0.2.12 `envg`), 131K Coder alternative (follows 262K pass, G24 16/18, published in `d0c2e28`, rolling back to v0.2.12 131K), and full-model IQ3_S 131K low-RAM resident profile (`win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3`, G24 16/18, published in `6e2dda2` after pruning five superseded RTX 5090 roots) qualified as a non-current alternate under `"Qualify full-model IQ3_S 131K: prune old [rtx5090-win-a] roots for disk, then run its main gates"`; pair `df2conf05` (`strata.drafting_args: {"--draft-conf": "0.5"}`, 96/96 plain A/B pass with targeted cold decode `1.021`, G24 16/18, published in `440fa1b` after `fb8740a` fixed setup re-run `carry_user_args`) adopted as current under `"Run the --draft-conf 0.5 main; it becomes current if every gate passes"` over its v0.2.12 `env86gt` rollback; pair `env86gt` (6/96 misses) and `env86gts` (`STRATA_QSA_SPLIT_ATTN`, 2/96 misses, cold decode `1.003 < 1.02`), RTX 5090 `envgc` (`STRATA_SPEC_COST`, 3/88 and 2/88 misses, cold decode `1.012 < 1.02`, not adopted) and IQ3_S 262K low-RAM screen (`"Also screen IQ3_S at 262K"`, start refused on missing elastic K/V line), and PRO `df2conf055` (withdrawn before install) stay drafts with `"Not qualified"` blockers (`b2e9730`) | [Update, 2026-11-09: v0.2.13 + OMP 18.18.3 on every host and the Studio routes](#update-2026-11-09-strata-v0213-with-omp-18183-qualifies-on-every-host-and-the-studio-routes-the-pair-adopts-dflash2-confidence-05-and-the-rtx-5090-qualifies-full-model-iq3_s-131k-low-ram-as-an-alternate) |
| 2026-11-08 | Strata v0.2.12 (engine 0.1.58) + OMP 18.18.0 qualifies on every host and the Studio routes (`916f1d9`, CI matrix `50d00a1`) after exclusive windows (`2026-11-07 17:53Z` to `2026-11-08 00:30Z`, session logoffs `"Log off session 3 now"` on the PRO host and `"Log off session 2 now"` on the RTX 5090 host): PRO four-slot DFlash2 `df2` current (G24 15/18, Studio route G23 pass at 0.247 s TTFT, under `"Override: main + G23 after tuned arm"` for the 1-of-90 max-TPOT `1.057` version A/B miss, rolling back to v0.2.11 `df2`), with the PRO stock tuned DFlash2 pack (`df2tuned`, slower one request at a time at `0.942` throughput / `1.062` TPOT p50 and faster with two at `1.165` / `0.873` vs v0.2.12 `df2` after `"Measure tuned vs v0.2.12 base first"`) and its Studio route (G23 pass at 0.317 s TTFT) qualified as non-current alternates under `"Override: qualify tuned as alternate"`; RTX 5090 262K `envg` default (88/88 A/B pass, G24 15/18, rolling back to v0.2.11 `envg`) and 131K alternative (qualified on the same window's passing 262K A/B, G15 pass, G24 15/18, rolling back to v0.2.10); pair `env86gt` (`STRATA_SELECT_TWO_PASS=1`, 96/96 A/B pass with 200K cold TTFT `0.976`, G24 15/18) adopted as current over its qualified v0.2.12 `env86g` DFlash2 rollback (G24 15/18 under `"Override: main, then the arms"` for its 7-of-88 version A/B misses); PRO two-pass (3/96 A/B misses, `"Keep the base"`), RTX 5090 two-pass (96/96 A/B pass, G18 failure at 207,269 peak tokens without compaction, `"Keep envg current"`) and pair W4A8 (`STRATA_IQ4_W4A8=2`, cold-TTFT geomean `1.000`, 32K decode `0.917`) stay drafts (`1011368`); RTX 5090 fleet return completed with health 200 after an owner-approved host reboot | [Update, 2026-11-07–08: v0.2.12 + OMP 18.18.0 on every host and the Studio routes](#update-2026-11-0708-strata-v0212-with-omp-18180-qualifies-on-every-host-and-the-studio-routes-the-pair-adopts-two-pass-selection-and-the-pro-qualifies-the-tuned-dflash2-pack-as-an-alternate) |
| 2026-11-07 | Quality-first comparison on `rtxpro6000-win-a` keeps the four-slot `IQ3_S` DFlash2 incumbent (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0`, re-verified at `f9f9680`: 21 pass, 3 not applicable) and its Mac Studio route (`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0`, G23 pass) unchanged: on 22 frozen private tasks (`16` hard + `6` base, one attempt per arm via `scripts/eval_taskset.py`, pre-registered `+3` paired-net replacement bar), the incumbent passed `21/22` (`215.4 s` median, `5,498.6 s` total, 1 critical mid-run empty reply on a passing task, capping any candidate's paired net at `+1`), one-slot Unsloth `UD-Q5_K_XL` passed `20/22` (`278.9 s` median, `6,437.9 s` total, paired net `-1`, exact sign test `p = 1.0`, median wall ratio `1.26`), and six-expert `DeepSeek-V4.1-Flash-1017` `IQ2_XS` on stock `strata-dsv41` `0.1.57` passed `5/7` before the owner stopped its trial after `7` of `22` tasks (`"Let's be pragmatic: Yes, it's safe to stop now."`; paired net `-2` over those `7`, `p = 0.5`, median wall ratio `3.9`, best reachable net `-1`); owner decisions `"Skip second trials"` and `"We don't need to artificially restrict it to 1 session, C=4 is fine."` keep four slots current and leave one-slot `IQ3_S`, one-slot `UD-Q5_K_XL` and six-expert `DeepSeek IQ2_XS` as comparison-only drafts (unscreened `UD-Q6_K_XL`, `Q8_0` and one-slot `UD-Q4_K_XL` drafts dropped at `80431b2` and `f9f9680`) | [Update, 2026-11-07: quality-first comparison on the PRO keeps the four-slot IQ3_S incumbent](#update-2026-11-07-quality-first-comparison-on-the-pro-keeps-the-four-slot-iq3_s-incumbent) |
| 2026-11-06 | Strata v0.2.11 (engine 0.1.57) + OMP 18.16.0 qualifies on the PRO (four-slot DFlash2 `df2` current at +20–26% single-request decode, G24 15/18, G15 rerun pass at `b812df9`, under the owner's override `"Override: qualify DFlash2 as PRO current"`, with the qualified v0.2.11 batch-MTP profile at G24 16/18 under `"Override: chain + route, then arms"` as its rollback), the RTX 5090 262K default (`kvvram-kvgrow-envg`, G24 17/18, under `"Override: accept it, run the chains"` for engine 0.1.57's 32,768-token bare `--prefill auto` `w3` A/B miss, with v0.2.10 as rollback), the pair DFlash2 (`df2`, G24 15/18, G13 note fix `611c342` + rerun, under `"Override: run the main chain"`, with v0.2.10 `df2` as rollback and v0.2.10 `pw2` `env86g` MTP as an older alternative), and the Studio route (`df2` current, G23 pass + `ROUTE OK` smoke at `b812df9`, with the v0.2.11 batch-MTP route at G23 pass + `ROUTE OK` smoke as its rollback; `01b4d9b`, CI matrix `69de6d2`), while the RTX 5090 131K alternative stays on v0.2.10 after the v0.2.11 131K draft failed G15 twice (including the owner-approved short-window G15 rerun), the PRO `UD-Q4_K_XL` screen (slower than the v0.2.11 IQ3_S profile in every measured workload: single-request decode 0.85–0.91x, total throughput 0.73–0.84x) stays comparison-only, and seven old PRO and three old pair roots are pruned with the owner's approval | [Update, 2026-11-06: v0.2.11 + OMP 18.16.0 on the PRO, RTX 5090 262K, pair and Studio route; 131K stays on v0.2.10](#update-2026-11-06-strata-v0211-with-omp-18160-qualifies-on-the-pro-rtx-5090-262k-pair-and-studio-route-131k-stays-on-v0210) |
| 2026-11-03 | Strata v0.2.10 (engine 0.1.56) + OMP 18.16.0 qualifies on every host and the Studio route under the 5% non-regression rule and sub-1 ms / first-SSE-frame resolution floor (`8a2c9ec`, CI matrix `f115173`): RTX 5090 262K (`kvvram-kvgrow-envg`, G24 18/18) and 131K (G24 16/18) qualify with v0.2.9 as rollback; PRO (`kvvram-envpg`, G24 16/18, G14 prompt fix `7971a1a` + rerun) and Studio route (`client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0`, G23 pass + `ROUTE OK` smoke) qualify under the owner's override (`"Override: chain + G23"`) of the PRO concurrent short-prompt TTFT A/B miss (`w2/c2` p50 `1.052` / p95 `1.136`, `w2/c4` p50 `1.326`) with v0.2.9 as rollback; pair DFlash2 arm (`df2`, `strata.drafting: "dflash2"`, dropping `--pipeline-windows 2`; +8.2% to +13.6% cold decode vs `env86g` v0.2.10, meeting the +3% bar; chain at `837bc89`, published in `1f2d483`, G24 17/18, pilot 5/6, 915.6 s vs 1,044.7 s, G16/G20/G21 43.1/43.2/43.4 s) qualifies and becomes current under the owner's override (`"Run chain, make DFlash2 current"`) of its 6-token-window inter-event gap and queued-prefill A/B misses, with the qualified pair `env86g` (`pw2`) v0.2.10 profile (G24 16/18, G20 baseline fix `837bc89` + rerun) as its rollback; no upstream issue filed now | [Update, 2026-11-03: v0.2.10 + OMP 18.16.0 on every host and the Studio route](#update-2026-11-03-strata-v0210-with-omp-18160-qualifies-on-every-host-and-the-studio-route) |
| 2026-11-03 (morning) | Under the owner's override (`"Yes approved: Yes, if you approve an override. There's nothing in the pair profile to fix."`) of the `w1` 512/512 single-request A/B miss (`1.039` vs `>= 1.05`), the pair `v0.2.9` `env86g` tuning profile (`roles-split24-trimweights-pledirect-env86g-parking`, pinning `sm86_table` + `gdn_stack` in `strata.engine_env`) passes its 14-gate requalification chain (`d0a1254`; G24 15/18, pilot 5/6, 821.8 s vs 974.9 s; G16/G20/G21 43.5/43.6/43.9 s vs 55.4/55.5/55.6 s) and qualifies and becomes current (PR #74, CI run 41597184710 at `6b972fa`, receipts `1f699b4`, qualification `8bbf9a8`, CI matrix `98d8c32`), with the 2026-11-02 `v0.2.9` pair base profile as its rollback (`v0.2.8` split-24 trim moves to earlier qualified history) | [Update, 2026-11-02 (evening) and 2026-11-03: v0.2.9 tuning profiles and Studio route](#update-2026-11-02-evening-the-v029-tuning-profiles-on-the-pro-and-rtx-5090-and-the-studios-tuned-route-qualify) |
| 2026-11-02 (evening) | Stock v0.2.9 tuning profiles on the PRO (`kvvram-envpg`) and RTX 5090 262K (`kvvram-kvgrow-envg`) and the Studio's tuned route qualify and become current (`"Qualify and make current"`, PR #73, CI run 41499865044, commit `b802d5f`), with the 2026-11-02 v0.2.9 base profiles as rollbacks; pair `env86g` variant missed the 512/512 single-request A/B bar (`1.039` vs `>= 1.05`) before the owner overrode that bar (qualified 2026-11-03 above); PRO `UD-IQ4_XS` and `NVFP4-QAD` model candidates stay comparison-only drafts | [Update, 2026-11-02 (evening): v0.2.9 tuning profiles and Studio route](#update-2026-11-02-evening-the-v029-tuning-profiles-on-the-pro-and-rtx-5090-and-the-studios-tuned-route-qualify) |
| 2026-11-02 | Strata v0.2.9 + OMP 18.15.0 qualifies on the PRO (batch-MTP + PLE-direct), RTX 5090 (262K default and 131K alternative), pair (split-24 trim + PLE-direct) and Studio route (`"Push, PR, qualify on green CI"`, PR #72, CI run 41457827645, commit `4bb634d`); v0.2.8 is the rollback across all lanes; v0.2.3 RTX 5090 roots removed; feature-arm pins and UD-IQ4_XS / NVFP4-QAD Terminal-Bench preparation approved as follow-up work packages | [Update, 2026-11-02: v0.2.9 + OMP 18.15.0 on every host and the Studio route](#update-2026-11-02-strata-v029-with-omp-18150-qualifies-on-every-host-and-the-studio-route) |
| 2026-10-31 | Stock v0.2.8 tuning profiles and Studio route qualify (`"Qualify all; make PRO batch-MTP and pair trim current"`): PRO batch-MTP + PLE-direct (`--batch-mtp --ple-io direct`) becomes current with PLE-direct as qualified alternative and yesterday's `slots4-parking` as rollback; pair split-24 stage-weight trim + PLE-direct (`--layer-split 24 --trim-stage-weights --ple-io direct`) becomes current with yesterday's `roles-pledirect` as rollback; Studio route `client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0` qualifies with G23 and becomes current with yesterday's `v0.2.8` route as rollback | [Update, 2026-10-31: v0.2.8 tuning profiles and Studio route](#update-2026-10-31-stock-v028-tuning-profiles-and-the-studio-batch-mtp-route-qualify) |
| 2026-10-30 | Strata v0.2.8 + OMP 18.14.0 qualifies on the PRO, RTX 5090 (262K becomes the default; 131K stays the qualified alternative), pair PLE-direct and Studio route; v0.2.7 is the rollback across all lanes; G10 listener check fixed for Windows build 26300.9818 (`f9e8c74`); Strata#4518 fix measured on Windows | [Update, 2026-10-30: v0.2.8 + OMP 18.14.0 and RTX 5090 262K default](#update-2026-10-30-strata-v028-with-omp-18140-qualifies-on-every-host-and-the-studio-route-the-rtx-5090-262k-profile-becomes-its-default) |
| 2026-10-28 (afternoon) | Pair PLE-direct (`--ple-io direct`) and RTX 5090 262K opt-in (with Docker Desktop and WSL stopped) qualify on Strata v0.2.7 + OMP 18.13.2; v0.2.3 is the rollback across all lanes; v0.2.1 host roots pruned; pair PLE-in-RAM issue filed as [Niko1221/Strata#4518](https://github.com/Niko1221/Strata/issues/4518) | [Update, 2026-10-28 (afternoon): pair PLE-direct and 5090 262K qualify](#update-2026-10-28-afternoon-the-pairs-ple-direct-and-rtx-5090-262k-strata-v027-profiles-qualify) |
| 2026-10-28 | Morning post-landing correction (superseded for the pair's current selection above): pair v0.2.7 roles returned to draft on measured commit headroom | [Update, 2026-10-28: pair commit-headroom hold](#update-2026-10-28-post-landing-correction--the-pair-stays-on-v023-roles) |
| 2026-10-28 | Initial Strata v0.2.7 + OMP 18.13.2 qualification on the PRO, RTX 5090 131K, pair roles and Studio route (pair and 5090 262K dispositions superseded above); pair default-split draft held | [Initial update, 2026-10-28: qualified selections and held drafts](#update-2026-10-28-strata-v027-with-omp-18132-qualified-selections-and-held-drafts) |
| 2026-10-23 | Mac Studio route `client-rtxpro6000-262k-strata0.2.3-omp18.12.6` qualifies with G23 | [Update, 2026-10-23: Mac Studio route for v0.2.3](#update-2026-10-23-the-mac-studio-client-route-qualifies-for-the-pros-v023-profile) |
| 2026-10-23 | Strata v0.2.3 + OMP 18.12.6 qualifies on the PRO, the RTX 5090 (131K default, 262K opt-in) and the pair, which moves to stock roles with the RTX 4090 as Main | [Update, 2026-10-23: v0.2.3 on every host](#update-2026-10-23-strata-v023-with-omp-18126-qualifies-on-every-host) |
| 2026-10-21 | Mac Studio route `client-rtxpro6000-262k-strata0.2.1-omp18.10.1` qualifies with G23 | [Update, 2026-10-21: Mac Studio route for v0.2.1](#update-2026-10-21-the-mac-studio-client-route-qualifies-for-the-pros-v021-profile) |
| 2026-10-21 | Strata v0.2.1 + OMP 18.10.1 qualifies on the PRO, the RTX 5090 (131K default, 262K opt-in) and the pair; the pair accepted although slower | [Update, 2026-10-21: v0.2.1 on every host](#update-2026-10-21-strata-v021-with-omp-18101-qualifies-on-every-host) |
| 2026-10-15 | RTX 5090 Coder 262K (`…-strata0.1.44.1-omp18.10.1`) qualifies as opt-in; 131K stays current/default | [Update, 2026-10-15: RTX 5090 Coder 262K](#update-2026-10-15-rtx-5090-coder-262k-qualifies-as-opt-in-not-the-default) |
| 2026-10-14 | Mac Studio route `client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1` qualifies with G23 | [Update, 2026-10-14: Mac Studio route for v0.1.44.1](#update-2026-10-14-the-mac-studio-client-route-qualifies-for-the-pros-v01441-profile) |
| 2026-10-14 | Strata v0.1.44.1 + OMP 18.10.1 qualifies on PRO and RTX 5090; pair held on v0.1.43.1 over split regression | [Update, 2026-10-14: v0.1.44.1 on PRO and 5090; pair stays v0.1.43.1](#update-2026-10-14-strata-v01441-with-omp-18101-qualifies-on-the-pro-and-rtx-5090-the-pair-stays-on-v01431) |
| 2026-10-13 | Mac Studio route `client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1` qualifies (now rollback) | [Update, 2026-10-13: Mac Studio route for v0.1.43.1](#update-2026-10-13-the-mac-studio-client-route-qualifies-for-the-pros-v01431-profile) |
| 2026-10-13 | Strata v0.1.43.1 + OMP 18.10.1 qualifies on all three hosts (still current on pair; PRO/5090 rollback) | [Update, 2026-10-13: v0.1.43.1 on all three hosts](#update-2026-10-13-strata-v01431-with-omp-18101-qualifies-on-all-three-hosts) |
| 2026-10-12 | Mac Studio route `client-rtxpro6000-262k-strata0.1.43-omp18.10.1` qualifies | [Update, 2026-10-12: Mac Studio route for v0.1.43](#update-2026-10-12-the-mac-studio-client-route-qualifies-for-the-pros-v0143-profile) |
| 2026-10-12 | Strata v0.1.43 + OMP 18.10.1 qualifies on all three hosts (still the pair's rollback) | [Update, 2026-10-12: v0.1.43 on all three hosts](#update-2026-10-12-strata-v0143-with-omp-18101-qualifies-on-all-three-hosts) |
| 2026-10-12 | Mac Studio route `client-rtxpro6000-262k-strata0.1.42-omp18.8.9` qualifies | [Update, 2026-10-12: Mac Studio route for v0.1.42 262K](#update-2026-10-12-the-mac-studio-client-route-qualifies-for-the-pros-current-262k-profile) |
| 2026-10-11 | Pair qualifies at 262K with 8 GiB conversation parking on v0.1.42 + OMP 18.8.9 | [Update, 2026-10-11: pair at 262K with parking](#update-2026-10-11-the-pair-qualifies-at-262k-with-stock-conversation-parking) |
| 2026-10-11 | Pair qualifies at 131K with display on RTX 4090 on v0.1.42 + OMP 18.8.9 | [Update, 2026-10-11: pair with display on RTX 4090 (131K)](#update-2026-10-11-the-pair-qualifies-with-the-display-on-the-rtx-4090-131k-rollback) |
| 2026-10-11 | Strata v0.1.42 + OMP 18.8.9 qualifies on RTX PRO 6000 (262K) and RTX 5090 (131K) | [Update, 2026-10-11: v0.1.42 on PRO and RTX 5090](#update-2026-10-11-strata-v0142-with-omp-1889-qualifies-on-the-rtx-pro-6000-and-rtx-5090) |
| 2026-10-11 | Pair qualifies at 131K with pipeline windows 2 and display on RTX 3090 | [Update, 2026-10-11: pair with display on RTX 3090](#update-2026-10-11-the-pair-with-the-display-on-the-rtx-3090-qualifies-predecessor) |
| 2026-10-10 | RTX PRO 6000 qualifies at 262K context on Strata v0.1.41 + OMP 18.8.6 | [Update, 2026-10-10: PRO at 262K](#update-2026-10-10-the-rtx-pro-6000-qualifies-at-262k-context) |
| 2026-10-09 | PRO v0.1.41 + OMP 18.8.6 passes 23/30 on Terminal-Bench 2.1; profiles unchanged | [Update, 2026-10-09: PRO Terminal-Bench 23/30](#update-2026-10-09-on-terminal-bench-the-pros-strata-v0141-profile-passes-23-of-30) |
| 2026-10-09 | First Mac Studio remote client route (`client-rtxpro6000-strata0.1.41-omp18.8.6`) qualifies | [Update, 2026-10-09: PRO remote route from Mac](#update-2026-10-09-the-rtx-pro-6000-is-qualified-for-remote-use-from-a-mac) |
| 2026-10-09 | Strata v0.1.41 + OMP 18.8.6 qualifies on RTX 5090 | [Update, 2026-10-09: v0.1.41 on RTX 5090](#update-2026-10-09-strata-v0141-with-omp-1886-qualifies-on-the-rtx-5090) |
| 2026-10-08 | Strata v0.1.41 + OMP 18.8.6 qualifies on RTX PRO 6000 (131K) | [Update, 2026-10-08 (night): v0.1.41 on PRO](#update-2026-10-08-night-strata-v0141-with-omp-1886-qualifies-on-the-rtx-pro-6000) |
| 2026-10-08 | Strata v0.1.40.3 + OMP 18.8.4 qualifies on RTX PRO 6000, RTX 5090 and single-card RTX 3090 | [Update, 2026-10-08: v0.1.40.3 + OMP 18.8.4 on three GPUs](#update-2026-10-08-strata-v01403-with-omp-1884-qualifies-on-the-rtx-pro-6000-rtx-5090-and-rtx-3090) |
| 2026-10-07 | RTX PRO 6000 qualifies with four batch slots, parking and 32K chunks on v0.1.40.3 + OMP 18.8.3 | [Update, 2026-10-07 (evening): PRO slots and parking](#update-2026-10-07-evening-the-rtx-pro-6000-qualifies-with-batch-slots-and-conversation-parking) |
| 2026-10-07 | First RTX PRO 6000 qualification on v0.1.40.2 + OMP 18.8.0, with `compaction.asyncEnabled: false` | [Update, 2026-10-07 (later): PRO v0.1.40.2 + OMP 18.8.0](#update-2026-10-07-later-the-rtx-pro-6000-tuple-qualifies-with-omps-speculative-compaction-off) |
| 2026-10-07 | UD-Q4_K_XL ties IQ3_S (19/30) on Terminal-Bench; IQ3_S stays the PRO's model | [Update, 2026-10-07: UD-Q4_K_XL vs IQ3_S on Terminal-Bench](#update-2026-10-07-on-terminal-bench-the-largest-stock-build-ties-iq3_s-iq3_s-stays-the-pros-model) |
| 2026-10-06 | IQ3_S passes 55/60 private tasks on PRO; UD-Q4_K_XL costs prompt speed | [Update, 2026-10-06 (later): IQ3_S stays on PRO](#update-2026-10-06-later-iq3_s-stays-the-pros-model-the-largest-stock-build-costs-prompt-speed) |
| 2026-10-06 | RTX PRO 6000 runs IQ3_S 2.2-2.3x faster than RTX 4090 with all experts in VRAM | [Update, 2026-10-06: PRO vs RTX 4090 on IQ3_S](#update-2026-10-06-an-rtx-pro-6000-runs-iq3_s-22-23x-faster-than-the-rtx-4090-every-expert-in-vram) |
| 2026-10-05 | Strata v0.1.39 decodes faster on RTX 3090; hybrid-CPU `--pool-workers 15` within noise | [Update, 2026-10-05: Strata v0.1.39 vs v0.1.38](#update-2026-10-05-strata-v0139-decodes-faster-on-the-rtx-3090-its-hybrid-cpu-change-shows-no-clear-gain) |
| 2026-10-04 | Private 60-task evaluation: IQ3_S (58/60) where RAM holds it, Coder IQ1_M on 47 GiB RTX 5090 | [Update, 2026-10-04: Flash-Next vs 27B on 60-task set](#update-2026-10-04-on-the-owners-kind-of-work-flash-next-beats-the-27b) |
| 2026-10-03 | Paired G25 comparison against NInfer: keep NInfer, switch nothing; do not port durability | [Update, 2026-10-03: Strata against NInfer (G25)](#update-2026-10-03-strata-against-ninfer--keep-ninfer-switch-nothing) |
| 2026-10-03 | Fourth tuple (Strata v0.1.34 + OMP 18.4.10) qualifies on RTX 5090, RTX 3090 and RTX 4090 low-RAM | [Update, 2026-10-03: fourth tuple qualifies](#update-2026-10-03-the-fourth-tuple-qualifies-on-three-gpus) |
| 2026-10-03 | Stock calibration keeps Coder defaults; IQ3_S on RTX 3090 pins `--pcie-frac 0.20 --spec-min-p 0.70` draft | [Update, 2026-10-03: stock calibration](#update-2026-10-03-stratas-own-calibration-changes-nothing-for-the-coder) |
| 2026-10-03 | RTX 3090 128 GB long-context drafts: 262K trained context and 524K experimental YaRN | [Update, 2026-10-03: longer RTX 3090 contexts](#update-2026-10-03-longer-contexts-for-the-coder-on-the-rtx-3090) |
| 2026-10-02 | RTX 3090 128 GB model comparison: IQ3_S unlocked by RAM, Coder kept for coding, UD-Q4_K_XL rejected | [Update, 2026-10-02: RTX 3090 128 GB model selection](#update-2026-10-02-which-model-the-rtx-3090-should-run-with-128-gb) |
| 2026-10-01 | Third tuple (Strata v0.1.31 + OMP 18.4.8) draft runs on RTX 3090 and RTX 4090; only OMP half of G04 open | [Update, later on 2026-10-01: third tuple on 24 GB hosts](#update-later-on-2026-10-01-the-third-tuple-on-two-24-gb-hosts) |
| 2026-10-01 | Original second-candidate assessment: integration readiness, usefulness and engine-state durability | [1. Integration readiness](#1-integration-readiness-working-candidate-one-upstream-blocker-left) · [2. Usefulness](#2-usefulness-keep-as-an-optional-local-coding-backend) · [3. Durability](#3-further-investment-in-engine-state-durability-not-justified-now) |

## Update, 2026-12-07: OpenUncensored Qwen4-35B-A3B Q8_0 becomes current on the RTX PRO 6000 and Studio route, tuned with three stock settings

- **Owner direction (2026-12-06).** `"The user selected **OpenUncensored** for the lead and explicitly requires matching
  the functionality and performance of the already working 1M lead."` and `"Keep the current service available as
  rollback until the replacement passes."` Later the same day: `"max performance; we can exclusively use this PC/all
  resources if necessary"` and `"we want a usable development session, not a crippled one"`.
- **Tuple and profile shape.** Stock Strata `v0.2.28` and stock OMP `19.4.5`, unchanged from the Ultra 1M lead. The model
  is the publisher's GGUF `OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF` at revision
  `81a0b3d826fcfb27cdc3a04ee91df94218a451d7`: `Qwen4-35B-A3B-Uncensored-Q8_0.gguf` (SHA-256
  `5bfd1e957ebb901c1737ba6253f1fa1aa4bf1047355a06c4903d48028eb3580f`) and the Q8 MTP drafter
  `mtp-Qwen4-35B-A3B-Uncensored-Q8_0.gguf` (SHA-256 `44d2cfd56bbfc06edadb1252c1cac610a91fd341d169e42ee2e3b831b3d599c3`),
  served as `qwen4-35b-a3b-openuncensored-q8_0`. It runs on the `strata-q4-lite` component's `strata.exe` program through
  stock's GGUF route; stock tools build the trunk view, the pack (`iq_pack.py --compat-bf16`), the expert profile and
  the MTP runtime, and `omp_strata/qwen4_gguf.py` pins every input and derived file by hash. The contract is the Ultra
  1M lead's: 1,048,576 tokens per slot, 4 batch slots (OMP in-flight 4), int8 K/V, MTP, effort high, OMP window
  `1,047,552`, output `32,768`, stock default compaction, every chat role on the PRO, vision off.
- **Tuning.** A diagnostic root on the PRO measured stock settings one at a time against the stock configuration
  ([measurements](MEASUREMENTS.md#openuncensored-qwen4-lead-on-the-rtx-pro-6000-2026-12-07)). Three exact or stock-advised
  settings entered a profile of their own: `--prefill auto:32768` (stock's printed tip, carried as the config's
  `user_args`), `STRATA_TOPK_SPLIT=1` and `STRATA_SELECT_TWO_PASS=1` (reviewed `engine_env` groups for engine `0.1.75.1`
  only). KV prefetch, spec 2 and 4, batch-MTP, a larger resident KV window, direct PLE reads and a CUDA clock override
  were measured and rejected.
- **Outcomes on `rtxpro6000-win-a`.** The tuned profile passed G10–G21 and the second-root G26 (`2026-12-07`), G24
  `13/18` (bugfix-a `2/3`, multifile-regression `2/3`, tool-loop `0/3`; the Ultra 1M lead scored `15/18` with tool-loop
  `0/3`), and its Studio route passed G23. The stock-settings profile passed G10–G21 and G26 (`2026-12-06`) and its
  route passed G23; it stays an alternate. Against the Ultra 1M lead the tuned lane reads 8K / 410K / 1M tokens in
  `0.67` / `29.85` / `110.34 s` (Ultra `1.4` / `78.0` / `239.7 s`) and decodes at `330` / `302` / `274` tokens/s (Ultra
  `304` / `243` / `181`); four overlapping requests produce `224.3` (8K) and `129.6` (32K) aggregate tokens/s (Ultra
  `136.2` and `62.7`).
- **Development sessions.** `launch-omp --dev` keeps the route, isolation and refused flags and turns on stock discovery
  (project rules, skills, extensions, LSP, project MCP) and, on Qwen4, the template's efforts (low, high, xhigh; off as
  `reasoning_effort: none`), 64K output and compaction at 85% of the window. Qualification launches never use it.
  Efforts follow the owner (`2026-12-07`): `"We want the lead to be on the highest level, subagents can use different
  levels if more appropriate"`. A new lead session, the reviewers and any agent without a level of its own start at
  xhigh, the model's default; task workers run at high in place of stock's per-prompt `auto` judgment; scout, sonic and
  quick commit messages run at low; the lead may ask for low, high or xhigh per spawn (`task.enableEffort`). The Qwen4
  template opens every prompt with its effort, so a conversation that changes level re-reads its whole prompt.
- **Rollback and open items.** Rollback is the Ultra 1M profile and route (whose own rollback stays `v0.2.27` 131K). The
  suite's default candidate stays the Ultra 1M profile; with a GGUF candidate the G25 comparison subjects build their
  synthetic installations on it. The new ledgers stay draft until their suite, CI and not-applicable receipts are bound.

## Update, 2026-12-06: Strata v0.2.28 with OMP 19.4.5, Qwen4-35B-A3B 1M four-slot becomes current on the RTX PRO 6000 and Studio route, with 1M alternates on the RTX 5090 and RTX 3090

- **Owner direction (2026-12-05) and decisions (2026-12-06).**
  - Direction (`2026-12-05`): `"build a new Qwen4 setup on Strata v0.2.28 with the 0.1.75.1 engine and OMP 19.4.5. Use
    1M context where it fits and parallel request slots (test 1, then 2, then 4 concurrent requests on the RTX PRO
    6000)."` All three hosts ran in parallel windows on `2026-12-06` on the owner's authorization.
  - Decisions (`2026-12-06`, after capacity ladders, paired comparisons against each host's 131K profile and PRO
    concurrency results):
    - RTX PRO 6000 (`rtxpro6000-win-a`) and Studio route (`mac-studio-client`): `"1M four-slot becomes current with its
      Studio route; [the owner's Studio launcher] moves to that route (today's route stays as the rollback)"`.
    - RTX 5090 (`rtx5090-win-a`): `"Alternate; 131K stays current (keeps today's decoding speed)"`.
    - RTX 3090 (`rtx3090-win-a`): `"Alternate; 131K stays current"`.
- **Tuple and profile shape.** Stock Strata `v0.2.28` (annotated tag object `ea6895db0092dc6fbc6c08c2b8fe5e8cab3fee30`
  -> commit `e654c31512de7dce66cd767c210ffb28d8e26fb9`, Control `0.1.75.0`, published `2026-12-05T09:01:02Z`), Windows
  CUDA 13 engine component `strata-q4-lite-0.1.75.1-windows-x86_64-cuda-cuda13.tar.gz` (`613,451,733` bytes, SHA-256
  `09c07620d847c1baa2b82956fbd83fad15fd3d1831e06f42c0945c7934c5ab10`, `engine-component.json` SHA-256
  `88c1672f600cb39c937aad4e8f1650341429a460cfb89294616ceb8b5e03a68b`, public build `ecd2427a19c2+cuda13.0`, reviewed by
  its 38-path source diff in [UPSTREAM.md](UPSTREAM.md#stock-strata-v0228-qwen4)), and stock OMP `19.4.5` (tag `v19.4.5`
  -> `0c829830874b67f7e2a7759126e42890ca4d44c3`, published `2026-12-05T20:09:08Z`; `windows-x64` `321,810,176` bytes,
  `darwin-arm64` `292,868,400` bytes). Stock gates 1M and slots on installed engine `0.1.75` or newer. Model, PLE
  `Q8_0` table, MTP sidecar and Windows wheel lock are unchanged from `v0.2.27`. OMP `19.4.5` changes nothing this
  integration renders or relies on (only browser/computer tool prompt text changed); like stock OMP `19.3.0` and newer,
  it compacts a default session at `690,000` tokens on a 1M window (`b5044c4` caps the gates' default compaction trigger
  at that ceiling). All three profiles run Qwen4-35B-A3B,
  int8 K/V, PLE `Q8_0`, stock MTP Auto (`--spec 2`), Loop and vision off, `--vram-reserve 1536` asked (raised by the
  engine for the drafter), context `1,048,576` (OMP sees `1,047,552`, output capped at `32,768`), batch slots pinned in
  the stock config (`parallel`: 4 on PRO, 1 elsewhere; OMP's in-flight limit equals the slot count), no kept
  conversations claimed, and the engine's expert usage profile kept under the integration root (`STRATA_HOME`).
- **Per-host outcomes (`2026-12-06`).**
  - **RTX PRO 6000 (`rtxpro6000-win-a`; host lock; the owner's console session stayed signed in and untouched; the voice
    tenant's and OCR containers already exited, left as found):**
    `win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5` (Ultra, 1M, 4 slots). Start facts:
    `"experts: 10240 in VRAM (23.27 GiB), 0 in pinned host memory (0.00 GiB)"`, `"PLE table: locked in RAM (20.3 GiB;
    RAM budget 189.7 GiB, experts pinned 23.3 GiB)"`, `"prefill chunk 1024 -> 256 (--parallel 4 with the drafter decodes
    slower on this tier with a bigger chunk)"`, `"VRAM reserve 1536 -> 3420 MiB for the MTP drafter"`, mixers state
    arena `6,869.7 MiB` for 4 slots. Measurement (`02:58-03:18Z`) reached `1,048,056` prompt tokens (`239.7 s` TTFT,
    `4,389` tok/s prompt reading, `181.3` tok/s decode); paired comparison against 131K (`03:18-03:23Z`, report only)
    showed faster prompt reads (`1.553 / 1.546 / 1.609` at 8K / 32K / 100K) and faster single-request decode
    (`1.040 / 1.021 / 1.156`; 8K `301.6 / 301.3 -> 310.3 / 316.6` tok/s); 2 and 4 concurrent requests overlapped
    (decoding without the MTP drafter per Niko1221/Strata#8220: `"speculative windows run in slot 0 only"`). Requalify
    chain (`03:25-04:01Z`) passed every gate except G19 (the Windows multi-slot config-write race, fixed at `2107f0c`);
    Studio route `client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5` passed G23 and `launch-omp`
    smoke (`04:02:43-04:04:16Z`); after another tenant's host-lock hold, the G19 complete-gate rerun with the fix
    passed (`04:43:49-04:44:55Z`, `47` uncached tokens on the controlled continuation). Scored G24 **15/18**, pilot
    **5/6**. **Current** (rolls back to `v0.2.27` 131K profile and route).
  - **RTX 5090 (`rtx5090-win-a`; one fleet-custody window; production NInfer down `02:59:28Z-04:46:25Z`; full
    restoration verified `04:48:40Z`: a new `"WSL integration ... provisioned"` line at `04:31:01Z`, fleet return to
    Fleet/unreserved generation `29`, production health `200`; no session before or after):**
    `win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5` (Ultra, 1M, 1 slot). Start facts: `"experts: 9468
    in VRAM (21.89 GiB), 772 in pinned host memory (1.38 GiB)"`, `"PLE table: locked in RAM (20.3 GiB; RAM budget
    45.2 GiB, experts pinned 11.6 GiB)"`, `"VRAM reserve 1536 -> 2906 MiB for the MTP drafter"`. Upstream risk
    [Niko1221/Strata#8171](https://github.com/Niko1221/Strata/issues/8171) (1M with the drafter on 32 GB) did not occur.
    Measurement (`03:00-03:22Z`) reached `1,048,056` prompt tokens (`413.4 s` TTFT,
    `2,547` tok/s prompt reading, `38.8` tok/s decode); paired comparison (`03:22-03:28Z`) showed faster prompt reads
    (`2.282 / 2.289 / 2.088`) but slower decode at every depth (`0.764 / 0.709 / 0.607`; 8K `306.5 / 278.6 ->
    220.7 / 226.0` tok/s). Requalify chain (`03:29-04:24Z`) passed every gate; scored G24 **15/18**, pilot **6/6**.
    **Qualified alternate** (`v0.2.27` 131K stays current).
  - **RTX 3090 (`rtx3090-win-a`; host lock; no session before or after; the RTX 4090 unused by this lane):**
    `win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5` (Balanced, 1M, 1 slot). Start facts: `"experts:
    7675 in VRAM (14.44 GiB), 2565 in pinned host memory (3.76 GiB)"`, `"PLE table: locked in RAM (20.3 GiB; RAM budget
    125.7 GiB, experts pinned 14.0 GiB)"`, `"VRAM reserve 1536 -> 2906 MiB for the MTP drafter"`. Measurement
    (`03:01-04:29Z`) reached `1,048,056` prompt tokens (`2,169.3 s` TTFT, `484` tok/s prompt reading, `8.1` tok/s
    decode); paired comparison (`04:29-04:46Z`) showed level prompt reads (`0.980 / 1.049 / 0.999`) and decode at about
    a third of 131K (`0.335 / 0.325 / 0.332`; 8K `136.1 / 137.5 -> 45.9 / 45.8` tok/s). Requalify chain
    (`04:48-08:11Z`, `3 h 24 min`: G17's cold read `29 min`, G18L `62 min`, scored evaluation `65 min`) passed every
    gate; scored G24 **15/18**, pilot **5/6**. **Qualified alternate** (`v0.2.27` 131K stays current).
  - **G24 per task on all three 1M lanes:** `bugfix-a`, `bugfix-b`, `multifile-regression`, `long-context` and
    `continuation` `3/3`; `tool-loop` `0/3` (the same task the 131K qualifications failed: PRO `0/3`, RTX 3090 `0/3`,
    RTX 5090 `1/3`).
- **Window fixes, branch commits and campaign (PR `alphastorm/omp-strata#109`).**
  - Fixes found during the windows (each with a regression test that fails without it): `2107f0c` (G19 starts its first
    two turns at once when a profile has batch slots; on Windows the second client's rewrite of the shared isolated OMP
    configuration raced the first with `"WinError 5"` on replace; configuration installs now take one lock and skip
    files whose bytes are already current) and `1102888` (publishing that failed G19 receipt was refused by the hygiene
    check because its traceback named the host's Python outside the integration root in an escaped spelling; private
    host paths are now redacted in every separator spelling).
  - Branch commits: `9a3bb75`, `216147a` (from superseded PR `#108`: 512K candidates and capacity probes), `b5044c4`,
    `e735e78`, `6e1f858`, `83e1c1e`, `397b170`, `3b51488`, `b09a3c4`, `10f556e`, `2107f0c`, `1102888`, `c661605`
    campaign, `780dddb` (remove unrun one-slot PRO comparison profile and 512K fallbacks), `b09f00f` and `debd80f`
    publication, `12dff86` qualification. Hosted CI at `780dddb` (run `47611359465`) bound the operator receipts.
  - Campaign `releases/campaigns/v0.2.28+omp19.4.5.json` stays `running`: the four Qwen4 rows are `qualified`; the five
    Qwen3.8 rows are `blocked` ("not requalified").

## Update, 2026-12-05: Strata v0.2.27 with OMP 19.4.4, Qwen4-35B-A3B becomes current on every host and the Studio route with Qwen3.8 v0.2.27 alternates

- **Owner decisions (verbatim overrides and Qwen4-current decision, 2026-12-05).**
  - Windows and acceptance rule: ratios are `B / A` geometric means over three interleaved cold-start pairs
    (`A1 B1 B2 A2 A3 B3`), with `A` = each lane's `v0.2.23` profile. Under the owner rule, a profile becomes current
    only if every real-host gate passes and no paired metric is more than 5% worse; overrides are explicit owner
    decisions, quoted verbatim:
    - PRO (`rtxpro6000-win-a`) and the Studio route: `"Override the 4/90 miss: v0.2.27 PRO and route become current;
      v0.2.23 becomes the rollback"`.
    - RTX 5090 (`rtx5090-win-a`): `"Override the 5/88 miss: v0.2.27 262K becomes current; v0.2.23 262K becomes the
      rollback; the v0.2.23 131K stays the qualified alternate"`.
    - Pair (`rtx3090-win-a`): `"Override the 1/96 miss: run the v0.2.27 pair main now (about 45–70 min); it becomes
      current only if every gate passes"`.
    - PRO install retry: after the first PRO window (`03:08Z`) ended when the host bugchecked (`0x139`) during stock
      `tools/mtp_pack.py` in the install step, the owner approved a retry, which installed cleanly.
  - Qwen4-current decision: after being shown the trade-off — Qwen4 serves one request at a time, so OMP subagents
    queue on it where the PRO's Qwen3.8 lane serves four in parallel, and Qwen4's context is 131K, not 262K — the owner
    decided `"Qwen4 current on all three hosts. Build and qualify a Qwen4 Studio route now […]. The
    Qwen3.8 v0.2.27 lanes become qualified alternates, with v0.2.23 as their rollbacks."` Qwen4 runs Ultra on the RTX
    PRO 6000 and the RTX 5090 and Balanced on the RTX 3090 alone (the 4090 is not used by this lane). The `v0.2.13`
    tuned-pack PRO profile and route and the `v0.2.13` IQ3_S 131K low-RAM profile stay listed as qualified alternates.
- **Lead decisions before the windows (`2026-12-05 03:06Z`).**
  - Evidence-main decision: after a clean paired version miss, the PRO window still ran its main chain and the Studio
    route's G23, and the RTX 5090 window its 262K main, in the same hold or custody; the miss stays the record and
    promotion needs the owner's override. The pair is outside that decision.
  - First-qualification decision: the Qwen4 lanes are first qualifications (no predecessor, no A/B): each ran a complete
    same-session measurement, then its main chain.
  - 131K not-requalified decision: the RTX 5090 131K Coder lane was not requalified on `v0.2.27`. The `v0.2.23` 131K
    profile stays the qualified alternate (rolling back to `v0.2.22` 131K), and the `v0.2.27` 131K Coder draft stays a
    draft (campaign row blocked: not requalified, by decision).
- **Per-lane outcomes and requalifications.** Each requalify run exits 1 when any coding-evaluator attempt fails; gate
  verdicts are separate. A complete-gate rerun (same installed root, its own chain name) supplies new evidence for the
  named gates; failed receipts stay published.
  - RTX PRO 6000 (`rtxpro6000-win-a`):
    - Four-slot DFlash2 `v0.2.27` vs `v0.2.23` (ended `04:02:35Z`;
      `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4`): missed 4 of 90.
      Four concurrent short requests: TTFT p50 `1.852` `[1.507, 2.055, 2.049]` (`0.309 s -> 0.579 s`) while p95
      (`1.196 / 1.218 s`) and max (`1.399 / 1.408 s`) held; two-request TPOT max `1.058`; four-request largest output
      gap p95 `1.129` and max `1.257` (one pair). Level: throughput `0.9998 / 0.9950 / 0.9985` (c1/c2/c4), per-request
      `0.975-1.023`, TTFT p50 c1/c2 `0.998 / 0.995`, TPOT p50 `0.976-1.028`, cold prefill 8K / 32K / 100K
      `0.998 / 0.998 / 0.998`, request walls `0.963-1.005`. Overridden by the owner; then qualified alternate once
      Qwen4 became current.
    - PRO Qwen3.8 requalify (`04:03-04:22Z`): every gate passed (G10, the tracer, G12, G13, G14, G14q, G15, G16-G20
      with G18L, G26 and G21); scored G24 **14/18**, pilot **5/6**.
    - PRO Qwen3.8 Studio route G23 (`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4`): the
      first attempt (`04:22Z`) failed in `36 s` because the route's client root had no pinned OMP client (a lead setup
      miss; `launch-omp` smoke said so); after fetching it, G23 passed (`04:35:52-04:36:47Z`): tunnel TTFT `0.138 s`,
      `launch-omp` smoke rc 0. Qualified alternate route.
    - Qwen4 Ultra first qualification (`win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`):
      measurement (`04:37-04:44Z`) all `10,240` experts resident in VRAM (`23.27 GiB`), PLE Q8_0 `160,003,086` rows;
      prompt reading `3,768 / 3,810 / 3,546` tokens/s at 8K / 32K / 100K and decode `288.8 / 304.3 / 241.4` tokens/s; a
      repeated 32K prompt was read again in full (`8.65 s`). Main chain (`04:46-05:15Z`): every gate passed except G14
      (the counting prompt and the eval-tool count fixed in `7d74f26` and `d16faa7`); G14 complete-gate rerun passed
      (`05:25:43-05:26:43Z`). Scored G24 **15/18**, pilot **5/6**. Current.
    - Qwen4 Studio route G23 (`client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`): passed
      (`06:08:32-06:09:16Z`), `launch-omp` smoke rc 0. Current.
  - RTX 5090 (`rtx5090-win-a`):
    - 262K `envg` `v0.2.27` vs `v0.2.23` (`03:50:59-04:00:21Z`;
      `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.27-omp19.4.4`): missed 5 of 88. Single-request
      largest output gap p50 `1.222` `[0.995, 1.737, 1.055]`, p95 `1.432`, max `1.451` (`12.9-13.2 ms -> 16.3-19.8 ms`;
      three concurrent requests `0.998-1.004`); a repeated 32K prompt's first token `1.081` (A `55.1 / 66.9 / 53.7 ms`,
      B `67.4 / 55.0 / 67.4 ms`; prompt time `38-40 ms` in both). Level: throughput `w1 1.0075 / w3 1.0012`,
      per-request `1.0097 / 0.9969`, TTFT p50 `1.0245 / 0.9980`, TPOT p50 `0.9902 / 1.0029`, cold prefill
      8K / 32K / 100K `0.9997 / 1.0076 / 0.9994`. Overridden by the owner; then qualified alternate once Qwen4 became
      current.
    - 262K requalify chains: the first (`04:02-04:24Z`) passed every gate except G10 (logon-screen clients); the second
      (`04:35-04:56Z`) passed every gate except G18 (0 compactions from partial reads); on G18/G18L complete-gate
      reruns, the first failed G18 again, the second (after `260ac6b`) passed G18 and failed G18L (`calc.py` not fixed
      after compaction), and the third (`05:51:33-05:55:53Z`) passed both. Scored G24 **17/18** (second chain), pilot
      **5/6**. Qualified alternate.
    - Qwen4 Ultra first qualification (`win11-rtx5090-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`): measurement
      (`04:59-05:03Z`) all `10,240` experts resident (`23.27 GiB`); prompt reading `3,415 / 3,444 / 3,324` tokens/s at
      8K / 32K / 100K, decode `306.2 / 302.3 / 255.8` tokens/s. Main chain (`05:04-05:34Z`): every gate passed except
      G14 and G20 (a smoke reply without the nonce); G14/G14q/G20 complete-gate rerun passed (`05:41-05:43Z`). Scored
      G24 **15/18**, pilot **6/6**. Current.
  - RTX 3090 + RTX 4090 pair (`rtx3090-win-a`):
    - Qwen4 Balanced on the RTX 3090 alone (`win11-rtx3090-qwen4-balanced-pleq8-mtp-131k-strata0.2.27-omp19.4.4`; first
      qualification): the first measurement's start was refused by the tier check (`8c684db`); the second measured
      cleanly before a parser fix; the third (`04:43-04:51Z`) placed `9,994` experts in VRAM (`17.85 GiB`) and `246` in
      pinned host memory (`0.35 GiB`), with prompt reading `1,263.5 / 1,270.1 / 1,175.7` tokens/s at 8K / 32K / 100K
      and decode `133.9 / 131.4 / 106.0` tokens/s. Main chain (`04:53-06:04Z`): every gate passed except G14; G14
      complete-gate rerun passed (`06:06:57-06:09:11Z`). Scored G24 **15/18**, pilot **5/6**. Current.
    - Engine `0.1.73` stage order and start lines measured first (`03:24-03:41Z`): configured order `[1, 0]` kept,
      layers 0-23 / 24-47 (`1905be2`), stock line `"cards in stage order: GPU 1, then GPU 0"`.
    - `--draft-conf 0.5` `v0.2.27` vs `v0.2.23` (`03:50-04:17Z`;
      `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.27-omp19.4.4`):
      missed 1 of 96: single-request largest output gap p50 `1.063` `[0.691, 1.222, 1.419]` (`32.8 -> 35.3 ms`; its p95
      and max improved, `48.2 -> 44.2` and `50.0 -> 45.1 ms`). Level: throughput `0.986 / 1.003`, TTFT p50
      `0.998 / 0.998`, TPOT p50 `1.012 / 0.989`, cold prefill 8K / 32K / 100K / 200K
      `0.996 / 0.998 / 0.9995 / 0.9996`. Overridden by the owner.
    - Requalify under that override (`06:12-06:57Z`): every gate passed (G10, the tracer, G12, G13, G14, G14q, G15,
      G16-G20 with G18L, G26 and G21); scored G24 **17/18**, pilot **5/6**. No session before or after; idle census at
      the end (GPU `185 / 0 MiB`, `120.1 GiB` available). Qualified alternate (Qwen4 Balanced is current on this host),
      with the `v0.2.23` `--draft-conf 0.5` profile as its rollback.
- **Qualified selections, alternates, rollbacks and kept drafts.** Stock Strata `v0.2.27` (annotated tag object
  `34cc0545e31fbb88199d5c4df54ca1b42ac39350` → commit `117c554a849ee34b46be7055de552d32fb1aa2b1`, published
  `2026-12-04T20:03:19Z`), Windows CUDA 13 `strata-engine` `0.1.73` for Qwen3.8 (published on `v0.2.25`; build
  `5fc48465d8f7+cuda13.0`; archive `strata-engine-0.1.73-windows-x86_64-cuda-cuda13.tar.gz`, `513,439,435` bytes,
  SHA-256 `565f9ef0…`), `strata-q4-lite` `0.1.74` for Qwen4 (published on `v0.2.26`; build `4b13772d7b0a`;
  `590,268,886` bytes, SHA-256 `11ed1b77…`), Qwen4 model `strata-engine/Qwen4-35B-A3B-Strata` at revision
  `e41f3637798568c4e0f7844bf14c217bbbe0f69e`, and stock OMP `19.4.4` (tag `v19.4.4` →
  `a9fcb2a51bc7fc9f35796d872ade47c9298e114e`, published `2026-12-04T19:07:14Z`; windows-x64 `321,485,568` bytes,
  darwin-arm64 `292,505,904` bytes). Strata `v0.2.27` and OMP `19.4.4` were both still the newest stable releases at
  `2026-12-05 03:55Z`. Campaign:
  [`releases/campaigns/v0.2.27+omp19.4.4.json`](../releases/campaigns/v0.2.27+omp19.4.4.json):
  - PRO (`rtxpro6000-win-a`) **current**: `win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`
    (`tests/candidate.py` `CURRENT`; first qualification, no rollback); **qualified alternates**:
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4` (rolling back to
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0`) and the `v0.2.13`
    tuned-pack profile
    `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3` (unchanged).
  - Studio route (`mac-studio-client`) **current**:
    `client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (first qualification, no rollback);
    **qualified alternates**: `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4` (rolling back
    to `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0`) and the `v0.2.13` tuned-pack route
    `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3` (unchanged).
  - RTX 5090 (`rtx5090-win-a`) **current**: `win11-rtx5090-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (first
    qualification, no rollback); **qualified alternates**: 262K Coder
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.27-omp19.4.4` (rolling back to
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0`), 131K Coder
    `win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0` (rolling back to
    `win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1`; `v0.2.27` 131K Coder draft stays a draft, campaign row
    blocked by decision), and the `v0.2.13` IQ3_S 131K low-RAM profile
    `win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3` (unchanged).
  - RTX 3090 + RTX 4090 (`rtx3090-win-a`) **current**:
    `win11-rtx3090-qwen4-balanced-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (RTX 3090 only; first qualification, no
    rollback); **qualified alternate**:
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.27-omp19.4.4`
    (RTX 4090 + RTX 3090, 262K, `--draft-conf 0.5` DFlash2; rolling back to
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0`);
    the `v0.2.10` `pw2` `env86g` MTP profile stays the older qualified MTP alternative. The campaign's pair row is
    qualified with the other rows.
  - Earlier qualified history (ledgers stay qualified; nothing is deleted): the `v0.2.22` PRO
    (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1`), RTX 5090 262K
    (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1`) and Studio route
    (`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1`) profiles and the `v0.2.16` pair profile
    (`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0`)
    move to earlier qualified history.
- **What stock v0.2.27 and OMP 19.4.4 change on these lanes.** Source reviews:
  [Stock Strata v0.2.27](UPSTREAM.md#stock-strata-v0227),
  [Stock Qwen4-35B-A3B family (Strata v0.2.27)](UPSTREAM.md#stock-qwen4-35b-a3b-family-strata-v0227) and
  [Stock OMP 19.4.4 surface](UPSTREAM.md#stock-omp-1944-surface).
  - Qwen3.8 lanes: setup writes the same config as `v0.2.23` for all four Qwen3.8 plans; drafting, draft packs, draft
    vocabulary and every model pin are unchanged. The server start contract is unchanged (argv, env,
    conversation-cache flags, readiness, routes, crash-loop policy; every parsed start line is printed byte-identically).
    Engine `0.1.73` behaves like `0.1.70` on every path these lanes use; nothing in it addresses Niko1221/Strata#6583,
    #6308 or #6316.
  - OMP `19.4.4`: wire, transport attempts, session fields and `agent_end` are unchanged. Stock now probes the loopback
    provider with `GET /v1/models` before a turn (not an inference turn). The fixed context grew to `7,829` tokens on
    macOS, so G13/G18 force compaction at `13,000` tokens and G17 reserves `8,896` tokens of overhead. Stock no longer
    reaps a print invocation's `cmd &` jobs, so bounded evaluation phases own their process tree. G24 is reported on
    this client, not like-for-like with `19.3.0`.
- **Admission and fixes.** Branch `feat/strata-0227-omp-1944`
  ([alphastorm/omp-strata#107](https://github.com/alphastorm/omp-strata/pull/107)), in order: `f9c244b` freeze
  `v0.2.23` rollback identities; `27290b0` admit `v0.2.27` engine components; `69f8819` admit `v0.2.27` Qwen3.8 drafts;
  `55229b3` admit stock `19.4.4` clients; `6642cf4` record the stock `19.4.4` surface; `37ef867` drafts (three Qwen3.8
  hosts and the Studio route, campaign `releases/campaigns/v0.2.27+omp19.4.4.json`); `dcd9f95` CI; `4b885e7` campaign
  first-qualification rows; `9f4f4cd` compatibility render; `b4f04db` G13 probes the `v0.2.27` `/completion` and `/v1/`
  POST targets; `24fad7b` admit the standalone stock Qwen4 CUDA family; `a56c4d4` draft three stock Qwen4 lanes;
  `7f07f45`, `c102faf`, `659c71a` tests; `ce51872` Qwen4 campaign rows; `e26d91f` CI. Fixes found during the windows
  (each with a regression test that fails without it): `0740838` + `ac1a4ff` exclude full-path `LogonUI.exe` and
  `dwm.exe` from headless GPU graphics-client tenant refusal (any other graphics client still refuses); `1905be2` admit
  engine `0.1.73`'s pair stage-order contract `[1, 0]` with layers 0-23 / 24-47; `8c684db` accept Qwen4's lowercase
  `tier balanced` start line; `7d74f26` count OMP eval-tool runs alongside bash runs in G14/G16 side-effect checks;
  `d16faa7` adjust G14 prompts so every admitted model follows them (slot fills use the bridges essay, follow-ups echo
  distinct words; checks unchanged); `260ac6b` ask G18 to `"Read all of"` each part as G18L does (preventing partial
  `path:-N` reads under OMP `19.4`); `57da483` + `e7c6194` admit a first-qualification client route and draft the Qwen4
  Studio route; `231545f` count `strata-q4-lite.exe` for G21 engine memory peaks. Hosted CI at the final head is
  recorded on PR `#107`.
- **Restorations.**
  - RTX 5090: one fleet-custody window; production NInfer down `03:32:29Z-05:58:58Z`; full restoration with a new
    `"WSL integration ... provisioned"` line at `05:57:19Z`, fleet return straight to Fleet/unreserved generation `19`,
    and production health `200` at `05:58:58Z`; no session before or after.
  - PRO: host lock; nobody was signed in for the retry windows; the voice tenant's Docker engine was down and stayed as
    found.
  - Pair: host lock; no session.

## Update, 2026-11-29: Strata v0.2.23 with OMP 19.3.0 qualifies on every host and the Studio route under owner overrides

- **Owner decisions (verbatim answers and approvals, 2026-11-29).**
  - Windows and acceptance rule: the windows ran on `2026-11-29` (UTC). Ratios are `B / A` geometric means over three
    interleaved cold-start pairs (`A1 B1 B2 A2 A3 B3`), with `A` = each lane's current profile. Under the owner rule, a
    profile becomes current only if every real-host gate passes and no paired metric is more than 5% worse; overrides
    are explicit owner decisions. Every gate of every main chain passed, but each version A/B (PRO, RTX 5090 262K and
    pair; the 131K Coder and the Studio route follow their host's A/B) missed, so every promotion rests on an owner
    override:
    - PRO (`rtxpro6000-win-a`) and the Studio route: `"Override the 3/90 miss: v0.2.23 PRO and Studio route become
      current. v0.2.22 stays as the rollback."`
    - RTX 5090 (`rtx5090-win-a`): `"Override the 8/88 miss: 262K becomes current and 131K a qualified alternate.
      v0.2.22 262K stays as the rollback."`
    - Pair (`rtx3090-win-a`): `"Override: run the pair's main gates now (about 25 min), then make it current only if
      every gate passes"`.
  - Run plan set before the windows (`06:11Z`): if a version A/B ran cleanly but missed, the PRO window still ran its
    main chain and the Studio route's G23, and the RTX 5090 window both main chains, inside the same host lock (PRO)
    or fleet custody (RTX 5090), one window per host; the miss stayed the record, and promotion still needed the
    owner's override. The pair was not part of that plan; its main chain ran later under the owner's decision above.
  - Per-lane A/B outcomes and requalifications:
    - RTX PRO 6000 (`rtxpro6000-win-a`):
      - Install tracer (`06:08-06:34Z`): link, fetch, install, key generation and reinstall; no server start. The first
        engine `0.1.70` start (install chain) ran the DFlash2 drafter with 4 slot drafters, a 48,384 MiB conversation
        cache of 192 GiB, `OMP_NUM_THREADS` 15 from the pool workers, tail skip at the stock default 0 and prompt
        kernels from 1,024-token chunks.
      - Four-slot DFlash2 `v0.2.23` vs `v0.2.22` (`06:41-06:55Z`;
        `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0`): missed 3 of 90
        checks, all in very short prompt reads: a first prompt's prefill tokens/s `0.945` `[0.937, 0.993, 0.905]` (A
        read 65/64/65 tokens in 328/324/327 ms, B 61/64/62 tokens in 328/327/345 ms); a repeated 32K prompt with 7 new
        tokens prefill `0.898` and prompt time `1.114` (37-43 ms -> 43-47 ms). Level: 1,000-token throughput
        `1.003 / 0.996 / 0.994` (c1/c2/c4), four concurrent 32K requests `1.006`, per-request rate `0.999-1.016`, TTFT
        p50 `0.986-1.022`, TPOT p50 `0.985-1.001`, cold prefill 8K / 32K / 100K `0.997 / 0.999 / 0.998`, request wall
        `0.992-1.024`. Overridden by the owner.
      - Requalify (`06:56-07:13Z`): G10, the tracer, G12, G13, G14, G14q, G15, G16-G20, G26 (quickstart) and G21
        passed; scored G24 **15/18** (`tool-loop` failed all three attempts; no protocol errors, timeouts or
        compactions). Pilot **5/6**. Current.
      - Studio route G23 (`07:14-07:16Z`): missing key refused before launch, wrong key HTTP 401, health RTT
        `4.96-5.58 ms`, tunnel TTFT `0.138 s`, a tunnel drop failed the turn in flight, server and client restart
        recall, resume `0.63 s` (tunnel) / `0.52 s` (client) / `1.12 s` (server), and the provider-slot worker exited
        `3.195 s` after the client; `launch-omp` smoke rc 0. Current; the Studio route follows.
    - RTX 5090 (`rtx5090-win-a`):
      - Install chains (link, fetch, install, key, start, probe, stop): 262K `06:41-06:47Z`, 131K `06:50-06:56Z`.
      - 262K `envg` `v0.2.23` vs `v0.2.22` (`06:57-07:08Z`;
        `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0`): missed 8 of 88 checks, mostly
        single-pair outliers: largest output gap p95 `1.108` `[0.984, 1.392, 0.993]` and max `1.119`
        `[0.984, 1.436, 0.992]`; the second queued request's prefill `0.927` `[0.848, 0.938, 1.000]`; a first prompt's
        prefill `0.949` (A 63/62/64 tokens in 316/317/319 ms, B 66/60/59 tokens in 346/316/319 ms); a repeated 32K
        prompt with 7 new tokens TTFT `1.291` `[1.526, 1.298, 1.085]`, prefill `0.899` and prompt time `1.112` (A
        37/37/38 ms, B 50/39/38 ms). Level: throughput `w1 0.978 / w3 0.998`, per-request `0.974 / 1.006`, TTFT p50
        `1.006 / 1.004`, TPOT p50 `1.026 / 0.994`, cold prefill 8K / 32K / 100K `1.001 / 1.000 / 0.999`, request
        walls `0.98-1.02`. Overridden by the owner.
      - 262K requalify (`07:10-07:30Z`): every gate passed (G10-G21, G26, G18 with G18L); scored G24 **14/18**
        (`tool-loop` 0/3, `multifile-regression` 2/3). Pilot **6/6**. Current.
      - 131K Coder `v0.2.23` (`win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0`): no separate A/B (it follows
        the 262K A/B). Requalify (`07:32-07:53Z`): every gate passed; scored G24 **17/18** (`tool-loop` 2/3). Pilot
        **4/6**. Qualified alternate.
    - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`):
      - Engine `0.1.70`'s stage order and start lines were measured first (`06:30-06:36Z`): configured order kept,
        CUDA0 (RTX 3090) layers 0-23 with an 18.73 GiB expert cache and CUDA1 (RTX 4090) 24-47 with 17.14 GiB, 77% of
        the experts resident, DFlash2 alone with `--draft-conf 0.5` and the default draft vocabulary, conversation cache
        25,344 MiB of 128 GiB, tail skip at the stock default 0, the split's CPU prefill share armed, and fused prompt
        kernels from 3,072-token chunks: all identical to `v0.2.22`.
      - `--draft-conf 0.5` `v0.2.23` vs `v0.2.16` (`06:38-07:07Z`;
        `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0`):
        missed 45 of 96 checks. Cold prompt reads were slower at every depth (prompt tokens/s 8K `0.883`, 32K `0.870`,
        100K `0.867`, 200K `0.878`; TTFT and prompt time `1.13-1.15`; request wall `1.11-1.14`), decode right after a
        short prompt was `0.878` (8K `0.949`) and a single 32K request `0.892` (TTFT `1.127`); single-request
        throughput `0.974`, per-request `0.96-0.97`, TTFT p50 `0.871`, TPOT p50 `1.03-1.04` and repeated prompts
        (prefill `1.019`, wall `1.023`) stayed within the bar. This is the same shape as `v0.2.22` (8K / 32K / 100K /
        200K `0.873` / `0.872` / `0.865` / `0.876`): the two-card cold-prefill gap discussed in Niko1221/Strata#6583 is
        unchanged in engine `0.1.70`. Overridden by the owner, on condition that every gate passes.
      - Requalify under that override (`15:24-16:06Z`): every gate passed (G10, the tracer, G12, G13, G14, G14q, G15,
        G16-G20 with G18L, G26 and G21); scored G24 **15/18** (`tool-loop` 0/3; no protocol errors, timeouts or
        compactions). Pilot **5/6**. Current, with the `v0.2.16` `--draft-conf 0.5` profile as its rollback, despite
        the recorded 45-of-96 cold-prefill miss.
    - Restart recall (G15) passed on every lane. Each requalify run exits 1 when any coding-evaluator attempt fails;
      gate verdicts are separate.
- **Qualified selections, alternates, rollbacks and kept drafts.** Stock Strata `v0.2.23` (annotated tag object
  `3cc9d598dcf98b7e7efd3cc706d818c97fceb292` → commit `4560d03793482ef367294cfbd86a4df8d5679e72`, published
  `2026-11-27T18:43:32Z`; app `0.2.23`, Control and the Windows and Mac `strata-engine` `0.1.70`), Windows CUDA 13
  engine component `0.1.70` (build `ebda56cbaa19+cuda13.0`, archive
  `strata-engine-0.1.70-windows-x86_64-cuda-cuda13.tar.gz`, `494,708,298` bytes), and stock OMP `19.3.0` (tag
  `v19.3.0` → `828ffec8b1250c7da95df78d6ce27857ae9a8df7`, published `2026-11-29T00:31:19Z`; windows-x64 binary
  `267,431,936` bytes, darwin-arm64 `238,214,448` bytes; [UPSTREAM.md](UPSTREAM.md#stock-strata-v0223),
  [OMP 19.3.0 surface](UPSTREAM.md#stock-omp-1930-surface)). Both were still the newest stable releases at
  `2026-11-29 08:01Z`. The campaign
  [`releases/campaigns/v0.2.23+omp19.3.0.json`](../releases/campaigns/v0.2.23+omp19.3.0.json) records every row (PRO,
  Studio route, RTX 5090 262K and 131K, pair) as qualified and is complete (qualification commit `68a0a52`, publication
  `a8707cb`); `3b3c22c` sets the CI matrix to these currents, rollbacks and alternates:
  - PRO (`rtxpro6000-win-a`) **current**:
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0`
    ([manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0/qualification.json)),
    `tests/candidate.py` `CURRENT`, rolling back to the `v0.2.22` four-slot DFlash2 profile
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1`, while the `v0.2.13`
    tuned-pack profile `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`
    ([ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/qualification.json))
    stays a **qualified non-current alternate** (unchanged; not the rollback).
  - RTX 5090 (`rtx5090-win-a`) 262K **default**:
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0/qualification.json)),
    rolling back to the `v0.2.22` 262K profile `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1`.
  - RTX 5090 (`rtx5090-win-a`) 131K **qualified alternatives**:
    `win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0/qualification.json)) is the current 131K
    Coder alternative, rolling back to the `v0.2.22` 131K profile
    `win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1`, while the `v0.2.13` full-model `IQ3_S` 131K low-RAM
    profile `win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3` keeps its role as a **qualified non-current
    alternate** (unchanged; the Coder stays the default).
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current**:
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0`
    ([manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0/qualification.json)),
    rolling back to the `v0.2.16` `--draft-conf 0.5` profile
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0`;
    the `v0.2.10` MTP profile
    `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0`
    stays the older qualified MTP alternative, and the `v0.2.22` pair draft stays not qualified.
  - Mac Studio → PRO route **current**:
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0`
    ([manifest](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0/qualification.json)),
    rolling back to the `v0.2.22` route `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1`,
    while the `v0.2.13` `df2tuned` route `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3`
    stays the **qualified alternate route** for the tuned-pack alternate (unchanged); the `v0.2.16` tuned-pack route
    stays a draft.
  - Earlier qualified history (ledgers stay qualified; nothing is deleted): the `v0.2.16` PRO profile and route, the
    `v0.2.13` RTX 5090 262K profile, the `v0.2.16` 131K Coder profile and the `v0.2.13` pair profile
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`.
- **What stock v0.2.23 and OMP 19.3.0 change on these lanes.** The source reviews are in
  [UPSTREAM.md](UPSTREAM.md#stock-strata-v0223) and [OMP 19.3.0 surface](UPSTREAM.md#stock-omp-1930-surface); the
  credential-vault isolation is in [SECURITY.md](SECURITY.md#client-isolation-launch-omp).
  - Setup writes the same config as `v0.2.22` on all four lanes (requirements, launchers, tools, model tables, setup
    config, `user_args`, engine component and drafting helpers unchanged); `main` gained `--custom-label` handling that
    our argv never selects.
  - Server start: the contract is unchanged for our Qwen lanes (argv, environment including stock's start defaults and
    `OMP_NUM_THREADS`, both conversation-cache flag rules, readiness, endpoints, API key, and the crash-loop stop at
    three deaths in 600 s); the server's engine-death note is reworded (Strata #7245; no parser reads it).
  - Engine `0.1.70` is `0.1.69` plus a CPU `dot_x4` default (Strata #7075), the Windows GGUF-in-place resident
    stage-pool fix (Strata #7131/#7155/#7206), an opt-in fused-expert diagnostic (`STRATA_PF_SYNC_DEBUG`, off) and an
    `sm_75` default.
    NVIDIA defaults, arch defaults, fused-tile rules and every pinned environment group (`parallel_stack`,
    `gdn_stack`, the pair's 18-variable `sm_86` table, two-pass selection) are byte-identical. Its build commit does
    not resolve in the public upstream, so the source review is not a source-to-binary attestation and native startup
    observations remain required.
  - Drafting and models: every pin is unchanged (IQ3_S `ed59f920`, Coder `bba88856` with shard 1 cross-checked, MTP
    `de4b8e4d`, DFlash2 `a22a1744` and packs).
  - OMP 19.3.0: the wire, transport attempts, provider-slot worker protocol and 3 s grace, natives extraction path,
    print/RPC end signal and session format are unchanged. In auto mode a fresh OMP can read or create the
    machine-wide `sh.omp.agent/credential-key` in the user's OS vault, so every OMP launch now runs with
    `OMP_AUTH_ENCRYPT=0` (the Strata key still comes from the integration root). `enabledProviders` is gone (rendered
    only for older OMP; `disabledProviders` covers the 14 non-native discovery ids); `--preset` is refused (it selects
    role models); the pinned Codex client version (`PI_AI_CODEX_CLIENT_VERSION`) floor is `0.172.0`. The fixed context
    grew to 7,228 tokens on macOS, so G13/G18 force
    compaction at 12,000 tokens and G17 reserves 8,346 tokens of overhead. Stock's `async.printWake: true` (print waits
    for its own background jobs) is accepted, so G24, pilot and quickstart figures are reported, not like-for-like with
    `19.2.1`.
  - Observed on Windows before the windows (stock OMP 19.3.0 against a loopback scripted server on `rtx5090-win-a`, in
    both an SSH context and a session-0 process context): fixed context 7,188 tokens (tool schemas 4,173), under the
    7,680 that would raise the 12,000 threshold; the provider-slot worker exited 2.98-3.08 s after its client with 0
    survivors; after a client kill the replacement worker (parent = the client) was attributed and retired 3.13 s
    after the kill; a client arriving while a refused client's worker was still alive waited about 1.7 s for it;
    `cmdkey /list` showed no visible target before or after in either context (those logons cannot see the user's
    Credential Manager, so no G20 vault check was added).
- **Admission and fixes.** Admission commits on branch `feat/strata-0223-omp-1930`
  ([alphastorm/omp-strata#106](https://github.com/alphastorm/omp-strata/pull/106)): `ebcc93d` freeze pre-admission
  rollback identities; `70d4ea5` admit the 0.1.70 startup contract; `912b37b` freeze rollback renders and isolated
  environments through 19.2.x; `2398b4f` isolate the 19.3 credential store and pin every shared client; `0846f24`
  calibrate compaction and probe stock 19.3 client behavior; `3939f7e` record stock 19.3 isolation and measured gate
  budgets; `c0fe04f` select stock setup reviews by release family; `baf0759` admit stock strata v0.2.23 drafts;
  `5a8ed84` keep reviewed server files equal to the engine start identity; `c882bbb` drafts (four profiles, the Studio
  route, the campaign); `f4b82d4` fit mounted-tool turns inside the byte-token window (on Linux CI, two stock-MockEngine
  tests' default-tool turn overflowed the 32,768-byte window once 19.3.0's fixed context grew; the 19.3+ fixture uses
  the short system prompt the other frontend probes use). Hosted CI run 46233559732 at `f4b82d4`: every job green. No
  defect was found during the windows; every window ran the `f4b82d4` tooling.
- **Restorations.**
  - RTX 5090 ([262K restored-state](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0/restored-state.json),
    [131K Coder restored-state](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0/restored-state.json)):
    one fleet-custody window, with production NInfer down `06:38-07:57Z` and full restoration: a new
    `"WSL integration ... provisioned"` line at `07:55:43Z`, fleet return to Fleet/unreserved generation 13,
    production health `200` at `07:56:57Z`, and the lane healthy at `07:57:29Z`; no session before or after.
  - PRO ([DFlash2 server](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0/restored-state.json),
    [DFlash2 route](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0/restored-state.json)):
    host lock; the owner kept his console session signed in. The voice tenant's containers were already exited and
    stayed as found; nothing from omp-strata serves there between windows.
  - Pair ([restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0/restored-state.json)):
    host lock; no session.

## Update, 2026-11-27: Strata v0.2.22 with OMP 19.2.1 qualifies on the PRO, the RTX 5090 262K default and 131K alternative and the Studio route; the pair stays on v0.2.16

- **Owner decisions (verbatim answers and approvals, 2026-11-27).**
  - Windows and acceptance rule: the windows ran on `2026-11-26` and `2026-11-27` (UTC). Ratios are `B / A` geometric
    means over three interleaved cold-start pairs (`A1 B1 B2 A2 A3 B3`), with `A` = each lane's current profile. Under
    the owner rule, a profile becomes current only if every real-host gate passes and no paired metric is more than 5%
    worse; overrides are explicit owner decisions:
    - PRO (`rtxpro6000-win-a`): `"Override: run main + Studio G23 now"`, and for the `v0.2.13` tuned-pack profile and
      its Studio route, `"List it again as a qualified PRO alternate"`.
    - RTX 5090 (`rtx5090-win-a`): `"Override: one more window runs the 262K and 131K mains (production down about 1 to
      1.5 h, then restored)"` and, after the 262K requalify failed G18, `"Include it, with its one allowed G18l rerun.
      If G18l fails again, 262K stays on v0.2.13."`
    - Pair (`rtx3090-win-a`): `"Keep v0.2.16 conf05 current"`.
    - Harness defects in the PRO and RTX 5090 chains (the third fix round): `"Allow one more fix round for these two
      defects (with regression tests), then rerun as described"`.
  - Per-lane A/B outcomes and requalifications:
    - RTX PRO 6000 (`rtxpro6000-win-a`):
      - Four-slot DFlash2 `v0.2.22` vs `v0.2.16` (`2026-11-26 23:35-23:51Z`;
        `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1`): missed 8 of 90
        checks, all in very short prompt reads: a 61-token prompt's TTFT `1.082` and prompt tokens/s `0.916`; a
        repeated 32K prompt with 7 new tokens TTFT `1.335` and prompt time `1.488` (25-28 ms -> 38 ms), whole request
        `1.037`. Better or level: 1,000-token throughput `1.022 / 1.050 / 1.036` (c1/c2/c4), four concurrent 32K
        requests `1.081`, per-request rate `1.00-1.09`, TTFT p50 `0.86-0.95`, TPOT p50 `0.92-1.00`, cold prefill
        8K / 32K / 100K `1.05 / 1.05 / 1.04`, request wall `0.96-1.00`. Overridden by the owner.
      - Requalify (`2026-11-27 15:43-15:54Z`): G10, the tracer, G12, G14q, G15 and G16-G20 passed; G13 and G14 failed
        and the run stopped after the pilot (the two harness defects below). Complete-gate rerun at `8a3584b`
        (`17:41-17:50Z`): G13, G14, G24 (**15/18**), G26 and G21 passed. Pilot **5/6**.
      - Studio route G23 (`15:54-15:56Z`): missing key refused before launch, wrong key HTTP 401, health RTT
        `4.9-6.1 ms`, tunnel TTFT `0.141 s`, a tunnel drop failed the turn in flight with the transcript preserved,
        server and client restart recall, resume `0.59 s` (tunnel) / `0.65 s` (client) / `1.09 s` (server), and the
        provider-slot worker exited `3.036 s` after the client; `launch-omp` smoke rc 0. Current; the Studio route
        follows.
    - RTX 5090 (`rtx5090-win-a`):
      - 262K `envg` `v0.2.22` vs `v0.2.13` (`23:57-00:08Z`;
        `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1`): missed 6 of 88 checks: one pair's
        largest output gap p95 `1.173` `[1.473, 1.082, 1.011]` and max `1.187`; the first queued request's TTFT
        `1.085` and prefill `0.911` (its request wall `0.968`). Better: throughput `w1 1.092 / w3 1.121`, per-request
        `1.105 / 1.100`, TTFT p50 `0.838 / 0.890`, TPOT p50 `0.905 / 0.906`, cold prefill `1.108` (8K) / `1.084`
        (32K) / `1.119` (100K) / `1.224` (depth 0), repeated 32K prompt prefill `5.73x`, request walls `0.87-0.97`.
        The A/B mixes a model and an engine change (stock's Coder re-pin, below). Overridden by the owner.
      - Requalify (`15:45-15:59Z`): every gate passed except G18 (after compaction the final turn repeated the earlier
        document-reading pattern and never fixed calc.py or gave the remembered code), and the run stopped after the
        pilot. Complete-gate rerun at `8a3584b` (`18:06-18:18Z`): G18 (with G18L), G24 (**14/18**), G26 and G21
        passed. Pilot **5/6**. Current.
      - 131K Coder `v0.2.22` (`win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1`): no separate A/B (it follows
        the 262K window). Requalify (`15:59-16:10Z`): G10-G20 passed (G15 and G18L included), and the run stopped after
        the pilot. Complete-gate rerun (`18:20-18:31Z`): G24 (**16/18**), G26 and G21 passed. Pilot **5/6**.
        Qualified alternate.
    - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`):
      - Engine `0.1.69`'s stage order and start lines were measured first (`2026-11-26 22:51-22:57Z`): configured
        order kept, CUDA0 layers 0-23 and CUDA1 24-47, DFlash2 alone with `--draft-conf 0.5`, conversation cache
        25,344 MiB of 128 GiB, tail skip at the stock default 0, and the split's CPU prefill share armed.
      - `--draft-conf 0.5` `v0.2.22` vs `v0.2.16` (`23:35-00:02Z`;
        `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.22-omp19.2.1`):
        missed 38 of 96 checks. Cold prompt reads were slower at every depth (prompt tokens/s 8K `0.873`, 32K `0.872`,
        100K `0.865`, 200K `0.876`; TTFT `1.14-1.16`; 32K 10,844 -> 12,478 ms, 200K 59,266 -> 67,752 ms), decode
        right after a short prompt was `0.881` (8K `0.949`) and a single 32K request `0.893`; TTFT p50 was `0.862` and
        repeated prompts were level. The engine logs show 77% of experts resident (80% before), the stock tail skip
        off, the CPU prefill share on and the fused kernels from 3,072-token chunks. The owner kept `v0.2.16`; the
        draft carries a `"Not qualified"` blocker, and no gate ran.
    - Restart recall (G15) passed on every lane that ran it;
      [Niko1221/Strata#6316](https://github.com/Niko1221/Strata/issues/6316) did not recur.
- **Qualified selections, alternates, rollbacks and kept drafts.** Stock Strata `v0.2.22` (annotated tag object
  `a6f14f067fc4a2be660284039b33234937cbf555` → commit `b28ca95e3e6847f2d5e317994f253b66716deeaa`, published
  `2026-11-25T18:52:49Z`; app `0.2.22`, Control and engines `0.1.69`; `v0.2.17`-`v0.2.21` were never drafted here),
  Windows CUDA 13 engine component `0.1.69` (build `a5bfe0369bfb+cuda13.0`, archive
  `strata-engine-0.1.69-windows-x86_64-cuda-cuda13.tar.gz`, `494,711,524` bytes), and stock OMP `19.2.1` (tag
  `v19.2.1` → `b55cd1bb664d8ab46ddc77f2a34eb47555dbf1ac`, published `2026-11-25T17:10:03Z`; windows-x64 binary
  `265,980,416` bytes, darwin-arm64 `237,273,392` bytes; [UPSTREAM.md](UPSTREAM.md#stock-strata-v0222),
  [OMP 19.2.1 surface](UPSTREAM.md#stock-omp-1921-surface)). The campaign
  [`releases/campaigns/v0.2.22+omp19.2.1.json`](../releases/campaigns/v0.2.22+omp19.2.1.json) records the PRO, Studio
  route, RTX 5090 262K and 131K rows as qualified and the pair row as failed (the owner kept `v0.2.16`, so no gate ran;
  qualification commit `6917557`);
  `c591334` sets the CI matrix to these currents, rollbacks and alternates:
  - PRO (`rtxpro6000-win-a`) **current**:
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1`
    ([manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1/qualification.json)),
    `tests/candidate.py` `CURRENT`, rolling back to the `v0.2.16` four-slot DFlash2 profile
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0`, while the `v0.2.13`
    tuned-pack profile `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`
    ([ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/qualification.json))
    stays a **qualified non-current alternate** (`"List it again as a qualified PRO alternate"`).
  - RTX 5090 (`rtx5090-win-a`) 262K **default**:
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1/qualification.json)),
    rolling back to the `v0.2.13` 262K profile `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3`.
  - RTX 5090 (`rtx5090-win-a`) 131K **qualified alternatives**:
    `win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1/qualification.json)) is the current 131K
    Coder alternative, rolling back to the `v0.2.16` 131K profile
    `win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0`, while the `v0.2.13` full-model `IQ3_S` 131K low-RAM
    profile `win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3` keeps its role as a **qualified non-current
    alternate** (the Coder stays the default).
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current, unchanged**:
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0`,
    rolling back to the `v0.2.13` `--draft-conf 0.5` profile
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`,
    while the `v0.2.22` draft
    ([manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.22-omp19.2.1/manifest.json))
    remains `draft` with a `"Not qualified"` blocker.
  - Mac Studio → PRO route **current**:
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1`
    ([manifest](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1/qualification.json)),
    rolling back to the `v0.2.16` route `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0`,
    while the `v0.2.13` `df2tuned` route `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3`
    ([ledger](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json))
    stays the **qualified alternate route** for the tuned-pack alternate.
- **What stock v0.2.22 and OMP 19.2.1 change on these lanes.** The source reviews are in
  [UPSTREAM.md](UPSTREAM.md#stock-strata-v0222) and [OMP 19.2.1 surface](UPSTREAM.md#stock-omp-1921-surface).
  - Layout and setup invocation are unchanged since `v0.2.16`; every lane's stock-generated config is unchanged.
  - Server start: stock now sizes a RAM conversation cache when the config sets none
    (`[strata] conversation cache: N MiB of this PC's T GiB of RAM ...`). No lane pins `--conversation-cache-mib`, so
    the PRO got 48,640 MiB (G19 evidence) and the pair's `v0.2.22` draft 25,344 MiB (measured start, 128 GiB host); on the RTX 5090 the
    stock size stays under 8,192 MiB, so the server adds nothing and the engine keeps its own default (G19: 4,352 MiB
    at 262K, 3,584 MiB at 131K). The server also sets `STRATA_ROUTE_TAIL_SKIP=0` when the config env does not name it
    (the pair's `v0.2.16` engine skipped at rank 7 by default) and `OMP_NUM_THREADS` to the pool workers on the PRO.
    Our start checks admit exactly these stock values.
  - Engine `0.1.69`: the pair's `sm_86` table is stock's 18 variables (17 literals plus `STRATA_VERIFY_DEVICE_HITS=1`
    for cards over 16 GiB; the id keeps `env86gt`); two-card splits arm a CPU prefill share by default; fused prompt
    kernels start at 3,072-token chunks (1,024 before); the stage order is unchanged.
  - Crash-loop stop: three engine deaths within 600 s on one server process make the server answer 503 and stop
    restarting the engine. The gate sequences stay below it (G15 reruns use a fresh server).
  - New key-checked routes `/v1/models/{id}` and `/models/{id}`: G13 probes them (no key or a wrong key gets 401, the
    correct key 200).
  - The DFlash2 drafter, window, confidence, packs, vocabulary and start lines are unchanged.
  - Coder re-pin: stock moved the RTX 5090 Coder model revision to `bba88856f8c3c0c9e40e45f82d05e228b814ac43` (shard 1
    29,608,446,496 bytes with a new SHA-256; shard 2 unchanged). The `v0.2.22` RTX 5090 profiles follow stock, so
    the 262K A/B mixes a model and an engine change.
  - OMP 19.2.1: the chat wire, rendered keys and defaults are unchanged. HTTP 500 is not replayed after transport
    retries (6 requests, not 12); the change journal has no `call` record (from 19.1.0); staged previews finalize
    through a bash `resolve` command (`xd://` devices were replaced in 19.1.0); the fixed context grew to 6,793
    tokens, so G13/G18 force compaction at 11,000 tokens and G17 allows 7,900 tokens of overhead. Because we set
    `providers.maxInFlightRequests`, every OMP run that reaches Strata starts a per-user provider-slot worker that exits
    about 3 s after its last client (measured 3.0-3.1 s on Windows); clients sharing an OMP home join a live worker.
    The gates census it: exactly that worker for its idle exit, nothing else
    ([`omp_worker_daemon_survived`](TROUBLESHOOTING.md#omp_worker_daemon_survived)).
- **Admission and fixes.** Admission commits on branch `feat/strata-0222-omp-1921`
  ([alphastorm/omp-strata#105](https://github.com/alphastorm/omp-strata/pull/105)): `4b41399` 0.1.69 start contract;
  `8f17edd` stock start evidence for engine 0.1.69; `c52051b` upstream watch admits v0.2.22 drafts; `68e6eba` legacy
  planning review calls; `e26bfa6` drafts (four profiles, the Studio route, the campaign); `2098878` OMP 19.2.1 client
  and gate behaviour; `98eea6d`, `993a84d` daemon retirement census. Fixes found before and during the windows, each
  with a regression test:
  - `b17b462`, `7b18d3a`, `2d89a04`, `28fa632`: a Windows OMP tracer on the PRO host (print, resume, kill, resume, RPC)
    caught the provider-slot census misreading exiting workers and a killed client's replacement worker before any
    window.
  - `8a3584b` + `b46516d` (the third fix round): the native-addon cleanup searched one directory level, but OMP 19.2.1
    extracts to `natives/<version>/embedded-<hash>/`, so it skipped the worker wait and deleted the addon under the
    last attempt's worker (WinError 5 after every pilot, so G24, G26 and G21 never ran in the main chains); and the
    tracer runs OMP without the worker watch, so G13's clients joined its still-running worker (PRO G13 and G14 failed
    with `"unexpected client tree survivor(s)"`). Both were reproduced on the PRO host and proven fixed with the real
    binary before the reruns.
- **Restorations.**
  - RTX 5090 ([262K restored-state](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.22-omp19.2.1/restored-state.json),
    [131K Coder restored-state](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1/restored-state.json)):
    three fleet-custody windows, with production NInfer down `23:38-00:12Z`, `15:43-16:17Z` and `18:03-18:37Z` and
    full restoration each time (a new `"WSL integration ... provisioned"` line, fleet return, and production health
    `200`). Before the first window the host's fleet had been Blocked since its 11-24 reboot (WSL integration stayed
    unprovisioned under the live production container); the first restoration cleared it.
  - PRO ([DFlash2 server](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1/restored-state.json),
    [DFlash2 route](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1/restored-state.json)):
    host lock; the owner kept his console session signed in. The voice tenant's five containers were already exited
    and stayed as found; nothing from omp-strata serves there between windows.
  - Pair: host lock; no session.

## Update, 2026-11-19: Strata v0.2.16 with OMP 19.0.0 qualifies on the PRO, the RTX 5090 131K alternative, the pair and the Studio route; the RTX 5090 262K default stays on v0.2.13

- **Owner decisions (verbatim answers and approvals, 2026-11-19).**
  - Windows and acceptance rule: all windows ran on `2026-11-19` (UTC). Ratios are `B / A` geometric means over three
    interleaved cold-start pairs (`A1 B1 B2 A2 A3 B3`), with `A` = each lane's qualified `v0.2.13` profile. Under the
    owner rule, a profile becomes current only if every real-host gate passes and no paired metric is more than 5%
    worse; overrides are explicit owner decisions:
    - RTX 5090 (`rtx5090-win-a`): `"Override the miss and qualify both lanes. One more window runs the 262K and 131K
      mains, with NInfer down about 1.5 h, then restored to health 200."` and, after the 262K requalify failed G15,
      `"Keep v0.2.13 262K as the 5090's current release; v0.2.16 131K qualifies as an alternate"`.
    - PRO (`rtxpro6000-win-a`): `"Raise the 1,500 MiB limit to 4 GiB on display-attached GPUs and run with my session
      as it is."`, `"Override the DFlash2 lane's miss: run its main + Studio G23 as the new current release."` and,
      after the requalify failed G15, `"One complete G15 rerun on the PRO (start, G15, stop; [the voice tenant] down about 20
      min). The PRO becomes current if it passes; otherwise it stays on v0.2.13."`
    - Pair (`rtx3090-win-a`): `"Log off console session 3 when the pair window starts (open apps close)"` and
      `"Override the miss and qualify it."`
    - Undeclared tool calls (owner decision 2026-11-12): new `v0.2.16` profiles pin Strata
      `"undeclared_tool_calls": "call"`.
  - Per-lane A/B outcomes and requalifications (`2026-11-19`):
    - RTX 5090 (`rtx5090-win-a`):
      - 262K `envg` `v0.2.16` vs `v0.2.13`
        (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.16-omp19.0.0`): missed 10 of 88 checks (misses:
        queued-request TTFT `1.097` and prefill `0.921`, single-request largest gap p95 `1.220`). Throughput was
        `w1 1.050 / w3 1.101`, per-request `1.039 / 1.080`, TTFT p50 `0.823 / 0.905`, TPOT p50 `0.963 / 0.926`, cold
        prefill `1.06-1.36`, decode `0.975-1.039`, and repeated 32K prompt TTFT `0.292` (prefill `5.13x`). After the
        owner's override, its requalify chain passed every gate except G15: after the induced engine kill the model
        answered that the earlier file read had come back truncated and never gave the nonce. G24 **16/18**. It stays a
        draft with a `"Not qualified"` blocker.
      - 131K Coder `v0.2.16` (`win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0`): no separate A/B (it follows
        the 262K window); every gate passed including G15; G24 **15/18**. Qualified as the 131K alternative.
    - RTX PRO 6000 (`rtxpro6000-win-a`):
      - The first window (`07:33-07:43Z`) failed closed at its idle GPU check: with the voice tenant (the other service
        whose five containers use the PRO's GPU) stopped, the signed-in desktop held 3,115 MiB in 21 WDDM graphics
        clients, over the 1,500 MiB limit. The owner's decision
        above became `014090a`.
      - Four-slot DFlash2 `v0.2.16` vs `v0.2.13`
        (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0`): missed 15 of
        90 checks. 1,000-token throughput was `1.153 / 1.076 / 1.078` (c1/c2/c4), TTFT p50 `0.786 / 0.835 / 0.569`,
        cold prefill 8K-100K `1.025-1.044` and repeated 32K prompt TTFT `0.227`; four concurrent 32K requests ran at
        aggregate throughput `0.940`, TPOT p95 `1.257` and largest gap p95 `1.350`, and empty-prompt prefill was
        `0.884`. Overridden by the owner.
      - Its requalify chain passed every gate except G15: after the mid-generation engine kill the first recall
        answered `"No such string exists in this conversation - NONCE.txt was never read here ..."`, and the next
        identical recall returned the nonce. The owner-approved complete G15 rerun passed (every recall returned the
        nonce). G24 **15/18**. Its Studio route passed G23 (missing key refused before launch, wrong key HTTP 401,
        health RTT `4.8-5.2 ms`, tunnel TTFT `0.179 s`, tunnel drop failed the turn in flight with the transcript
        preserved, server and client restart recall) and smoke `"ROUTE OK"`. Current; the Studio route follows.
      - Tuned DFlash2 pack `v0.2.16` vs `v0.2.13`
        (`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0`): missed
        17 of 90 checks (four concurrent 32K requests `0.905` in every pair, TPOT p95 `1.403`, largest gap p95
        `1.537`; four-request 1,000-token TTFT p50 `1.388`). Not overridden. It stays a draft with a `"Not qualified"`
        blocker, and its Studio route never ran G23.
    - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`):
      - The owner's console session was logged off with consent at `07:15:29Z`. Engine `0.1.62`'s stage order was
        measured (`07:23-07:30Z`), then admitted (`b43b2bd`).
      - `--draft-conf 0.5` `v0.2.16` vs `v0.2.13`
        (`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0`):
        missed 30 of 96 checks. Cold prompt reads were slower at every depth (prompt tokens/s 8K `0.939`, 32K `0.896`,
        100K `0.885`, 200K `0.876`; TTFT `1.06-1.14`), and the 32K single request was `0.928`. Decode was mostly
        better (TPOT p50 `0.917 / 0.944`, cold decode `0.994-1.065`, per-request `1.090 / 1.056`), and repeated 32K
        prompt TTFT was `0.148`. Overridden by the owner.
      - Its requalify chain passed every gate; G24 **16/18**. Current. Five more G15 runs, which the owner approved to
        reproduce the G15 restart fault (Strata#6316), all passed.
- **Qualified selections, alternates, rollbacks and kept drafts.** Stock Strata `v0.2.16` (annotated tag object
  `acdcf162fd4af0e566b4d4bbc49f71c4c14e350a` → commit `64524fb9fc82222ddce554c0643b64f056ec8366`, published
  `2026-11-18T21:57:34Z`; app `0.2.16`, Control and engines `0.1.62`; `v0.2.14` and `v0.2.15` were never drafted
  here), Windows CUDA 13 engine component `0.1.62` (build `1d295787b365+cuda13.0`, archive
  `strata-engine-0.1.62-windows-x86_64-cuda-cuda13.tar.gz`, `487,452,901` bytes; the only engine source change after
  the build commit is inside Metal branches, so the binary matches the tag's CUDA sources), and stock OMP `19.0.0`
  (lightweight tag → `57771ae562b9345e0579bceb2d68d585e3e6927e`, published `2026-11-19T00:02:14Z`; windows-x64 binary
  `257,196,032` bytes, darwin-arm64 `228,719,760` bytes;
  [UPSTREAM.md](UPSTREAM.md#strata-v0216-setup-and-start-path-review-engine-0162),
  [OMP 19.0.0 surface](UPSTREAM.md#stock-omp-1900-surface)). The campaign
  [`releases/campaigns/v0.2.16+omp19.0.0.json`](../releases/campaigns/v0.2.16+omp19.0.0.json) records the PRO, RTX 5090
  131K, pair and Studio route rows as qualified and the RTX 5090 262K row as failed:
  - PRO (`rtxpro6000-win-a`) **current**:
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0`
    ([manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0/qualification.json)),
    `tests/candidate.py` `CURRENT`, rolling back to
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3` (its `v0.2.13`
    tuned-pack alternate stays qualified), while the `v0.2.16` tuned-pack draft
    `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0`
    ([manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0/manifest.json))
    remains `draft` with a `"Not qualified"` blocker.
  - RTX 5090 (`rtx5090-win-a`) 262K **default**, unchanged:
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3`, rolling back to
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0`, while the `v0.2.16` 262K draft
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.16-omp19.0.0`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.16-omp19.0.0/manifest.json))
    remains `draft` with a `"Not qualified"` blocker.
  - RTX 5090 (`rtx5090-win-a`) 131K **qualified alternatives**:
    `win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0/qualification.json)) is the current 131K
    Coder alternative, rolling back to `win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3`, while the full-model
    `IQ3_S` 131K low-RAM resident profile `win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3` keeps its role as a
    **qualified non-current alternate** (the Coder stays the default).
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current**:
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0`
    ([manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0/qualification.json)),
    rolling back to its qualified `v0.2.13` `--draft-conf 0.5` predecessor
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`.
  - Mac Studio → PRO route **current**:
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0`
    ([manifest](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0/qualification.json)),
    whose member `rtxpro6000-win-a` pins the PRO `v0.2.16` `df2` profile on local port `18191`, rolling back to
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3`, while the `v0.2.16` tuned-pack route
    `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0`
    ([manifest](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0/manifest.json))
    remains `draft` because its server did not qualify and G23 never ran.
- **What stock v0.2.16 and OMP 19.0.0 change on these lanes.**
  - Layout: the Strata repository moved into `engine/ app/ terminal/ docs/ tools/`. Setup is `terminal/setup.py`, the
    server is `terminal/serve/server.py`, and the engine folder is `terminal/engine`. Install materializes the terminal
    layout for `v0.2.16` profiles and keeps `v0.2.13` and older rollback roots flat.
  - Setup: stock setup's own package install needs its offline stamp, so setup now runs without `STRATA_NO_ACQUIRE`.
    pip stays offline through `PIP_NO_INDEX`, and the engine/MTP guards and the DFlash2 prohibition stay. Setup no
    longer uses llama.cpp, so `v0.2.16` profiles drop its archive pin.
  - Engine: `0.1.62` runs prompt experts on Strata's own fused int8 kernels on every NVIDIA card class we use (MMQ is
    gone from the Windows archive); the pair's `sm_86` / `sm_89` cards joined that class. Stock's `sm_86` table lost
    `STRATA_ADAPT_NOWAIT` in `0.2.15` (for repeatable output), so the pair's `env86gt` group follows the `0.1.62` table
    (8 variables) plus the GDN stack and two-pass selection. Engine `0.1.62` keeps the configured stage order under
    `--gpu-roles` (`b43b2bd`, measured on the pair).
  - DFlash2 starts: four-slot PRO starts print `[strata] Drafting: DFlash2, one guess window per request slot (spare
    rows only)`, and every DFlash2 start prints the draft vocabulary line. The start check requires the exact set of
    lines (with `draft_vocab.bin (the default)` on these English-locale hosts) and reads `--draft-conf` from the
    engine's `engine started:` argv. The tuned pack's licence file reference changed, so each release pins its own
    NOTICE digest.
  - Undeclared tool calls: install writes `"undeclared_tool_calls": "call"` with stock `write_config` and verifies the
    generated config. Stock exposes the setting on neither `/config` nor `/props`, so the proof is the config file's
    identity.
  - OMP 19.0.0: the chat wire is unchanged. Version-gated rendering sets `composer.predictions` false (interactive
    answers would otherwise send an extra request per turn), `launch.enabled` false (no service-mode daemon outliving
    OMP) and `spelling.autocomplete` off, fixes `PI_AI_CODEX_CLIENT_VERSION` (stops a startup npm version fetch), and
    disables the foreign providers `ssh-json` and `ssh-config`. OMP 19 refuses a threshold compaction when its fixed
    context (system prompt and tool schemas, measured 5,940 tokens) exceeds 80% of the threshold, so G13/G18 use a
    10,000-token threshold on OMP 19. A per-session change journal `changes.jsonl` sits beside each session. G24 and
    task-set scores are not comparable with OMP 18.18.3 (system prompt rewritten).
- **Admission and fixes.** Admission commits on branch `feat/strata-0216-omp-1900`
  ([alphastorm/omp-strata#104](https://github.com/alphastorm/omp-strata/pull/104)): `6316e20` versioned layout and
  engine contracts; `ba42441` terminal install; `41719fc` terminal frontend dev-env test; `e9163a2` terminal startup and
  per-slot DFlash2 evidence; `f63a25e` undeclared tool calls pinned and verified through stock config; `bdca29a` retired
  models and unpinned terminal setup choices refused; `aba9cc5`, `5b6c8dd`, `7dfc86f` rollback and tuned-pack isolation
  tests; `c37a9fd` terminal layout guard and start binding; `0b8ff4f` AGENTS.md; `e79988c`..`ef4d261` upstream watch
  reviews at pinned revisions (24-file start identity, setup engine floor); `cba68b2` UPSTREAM.md v0.2.16 section;
  `6591bb2` OMP 19.0.0 isolated gates; `3e1bbb2` measured OMP 19 session boundaries; `6cd3db0` campaign schema test;
  `73c4293` drafts (five profiles, two Studio routes, the campaign); `83208a2` OMP 19 change-journal test. Fixes made
  during the windows, each with a regression test:
  - `ad7f00c` fix(install): stock setup's offline package stamp (above).
  - `e730509` fix(lifecycle): the started-argv parser consumed the space after the valueless `--trim-stage-weights`,
    so the pair's first start refused (`"stock drafting: exactly one --draft required in the started engine argv"`).
  - `b43b2bd` feat(lifecycle): engine 0.1.62's measured pair stage order admitted.
  - `014090a` feat(lifecycle): a profile-declared display GPU tolerates up to 4,096 MiB of foreign use (owner
    decision); every other GPU keeps 1,500 MiB; compute processes stay refused.
  - `c2991f8` test(gates): the OMP 19 stock-mock G13 probe fits the mock's 32K window on Linux CI.
  - Outside code: the Studio client root's private bindings were incomplete, so the route's first G23 never started;
    they were fixed and checked host-free before the second.
- **Upstream reports.** [Niko1221/Strata#6308](https://github.com/Niko1221/Strata/issues/6308) (the pair's cold prompt
  reads 6-12% slower after the MMQ removal) and [Niko1221/Strata#6316](https://github.com/Niko1221/Strata/issues/6316)
  (the first answer after the server restarts a stopped engine can ignore the conversation).
- **Restorations.**
  - RTX 5090 ([131K Coder restored-state](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.16-omp19.0.0/restored-state.json)):
    two fleet-custody windows, with production NInfer down `07:35-08:12Z` and `15:28-16:33Z` and full restoration each
    time (a new `"WSL integration ... provisioned"` line, fleet return, and production health `200`).
  - PRO ([DFlash2 server](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0/restored-state.json),
    [DFlash2 route](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0/restored-state.json)):
    host lock; the owner kept his console session signed in, and each window stopped and restored the voice tenant's
    five containers. Nothing from omp-strata serves on the PRO during these windows (the voice tenant holds its GPU).
  - Pair ([`--draft-conf 0.5` restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.16-omp19.0.0/restored-state.json)):
    host lock; the owner's console session was logged off with consent at `07:15:29Z`.

## Update, 2026-11-09: Strata v0.2.13 with OMP 18.18.3 qualifies on every host and the Studio routes; the pair adopts DFlash2 confidence 0.5 and the RTX 5090 qualifies full-model IQ3_S 131K low-RAM as an alternate

- **Owner decisions (verbatim answers and approvals, 2026-11-09).**
  - Windows, acceptance rule and one Ask after the RTX 5090 returned to production from its first window (`2026-11-09 ~18:13Z` UTC): all
    windows ran on `2026-11-09` (UTC), with `B / A` geometric means over three interleaved cold-start pairs
    (`A1 B1 B2 A2 A3 B3`, `A` = each lane's qualified `v0.2.12` profile unless stated). Under the owner rule, a profile
    becomes current only if every real-host gate passes and no paired metric is more than 5% worse, with overrides by
    explicit owner decision:
    - PRO (`rtxpro6000-win-a`): `"Override the base as current, and also qualify the tuned pack as an alternate"`.
    - Pair (`rtx3090-win-a`): `"Run the --draft-conf 0.5 main; it becomes current if every gate passes"`.
    - RTX 5090 (`rtx5090-win-a`): `"Qualify full-model IQ3_S 131K: prune old [rtx5090-win-a] roots for disk, then run
      its main gates"` and `"Also screen IQ3_S at 262K"`.
    - `STRATA_SPEC_COST`: not adopted (left unchecked).
  - Per-lane A/B outcomes and feature arms (`2026-11-09`):
    - RTX 5090 (`rtx5090-win-a`):
      - 262K `envg` `v0.2.13` vs `v0.2.12`
        (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3`): passed all 88 checks (throughput
        `w1 1.006 / w3 0.995`, per-request `1.024 / 0.975`, TTFT p50 `0.989 / 1.002`, TPOT p50 `0.975 / 1.023`, cold
        decode `0.986–1.018`, prefill `0.998–1.075`). The 131K Coder profile
        (`win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3`) followed the 262K pass without a separate A/B, as in
        `v0.2.12`.
      - `STRATA_SPEC_COST` arm (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgc-strata0.2.13-omp18.18.3`, `B` =
        `v0.2.13` `envg` + `{"STRATA_SPEC_COST": "1"}`, `A` = `v0.2.13` `envg`;
        [UPSTREAM.md](UPSTREAM.md#engine-0159-opt-in-groups)): missed 3 of 88 checks (one-request window `1.119`,
        largest gap p95 `1.711`, max `1.771`); three replacement pairs missed 2 of 88 checks (largest gap p95 `1.197`,
        max `1.212`; targeted cold decode `1.012 < 1.02`). Throughput and TPOT were 3–5% better in every pair, with
        about one 4x largest-gap spike per three cold starts. Not adopted by the owner; remains a draft with a `"Not
        qualified"` blocker (`b2e9730`).
      - Full-model `IQ3_S` 131K low-RAM resident (`win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3`, stock's
        planner pick for this host; `11,616` expert slots in VRAM `22.04 GiB`, `29.77 GiB` of experts page-locked in
        RAM; [UPSTREAM.md](UPSTREAM.md#rtx-5090-low-ram-screen-planning)): in the report-only screen (`B` = `IQ3_S` vs
        `A` = Coder `IQ1_M` 131K, both `v0.2.13`), cold decode was `1.046` (8K), `1.093` (32K), `1.071` (100K) and
        `1.094` (warm 32K) vs `0.763` at the empty prompt; queue decode was `1.086 / 1.086`; per-request
        `1.134 / 1.129`; TPOT p50 `0.881 / 0.885`; throughput `w1 1.059`, `w3 0.917`; TTFT p50 `1.528` (512-token
        prompt) and `1.122` (32K); and prefill `0.61–0.95` (earlier private quality set: `IQ3_S` `58/60` vs Coder
        `54/60`). Qualified in the second window as a non-current alternate (the Coder stays the default) under
        `"Qualify full-model IQ3_S 131K: prune old [rtx5090-win-a] roots for disk, then run its main gates"` after
        deleting five superseded RTX 5090 roots (`C:` `98.1` → `156.6 GiB` free).
      - Full-model `IQ3_S` 262K low-RAM screen
        (`win11-rtx5090-iq3s-262k-lowram-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3`, `"Also screen IQ3_S at 262K"`):
        `install` passed, and its first `start` refused with `"strata.kv_grow: elastic K/V line absent from this
        start's engine-log interval"` (the draft pins `--kv-grow`, and this low-RAM resident start did not print
        stock's elastic K/V line). No A/B ran; remains a draft with a `"Not qualified"` blocker (`b2e9730`).
    - RTX PRO 6000 (`rtxpro6000-win-a`):
      - Four-slot DFlash2 `v0.2.13` vs `v0.2.12`
        (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`): missed 11 of
        90 checks because stock `v0.2.13` runs DFlash2 window 8 (was 6, engine cap 8) on one `sm_120` card of 48 GB or
        more ([UPSTREAM.md](UPSTREAM.md#big-blackwell-dflash2-defaults)) — inter-output-event latency p95
        `1.171–1.188` at every depth, `w2/c1` largest gap p95 `1.173`, `w2/c4` TTFT p95 `1.118`, and `w2/c4` TPOT max
        `1.067` — while throughput was `0.986–0.999`, per-request `0.964–1.015`, TTFT p50 `1.009–1.036`, TPOT p50
        `0.981–1.033`, and server decode reported `0.958–1.015`. Overridden as current by the owner (`"Override the
        base as current, and also qualify the tuned pack as an alternate"`).
      - Tuned DFlash2 pack `v0.2.13` vs `v0.2.12`
        (`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`, which
        stock `v0.2.13` runs at `--draft-conf 0.55` instead of `0.35` on this card): missed 15 of 90 checks on the same
        window-8 burstiness (inter-output p95 `1.169–1.172`, `w2/c1` largest gap p95 `2.151`, `w2/c4` TTFT p50 `1.129`)
        with `w2/c2` per-request `1.084` and TPOT p50 `0.928`. Qualified as a non-current alternate under `"Override
        the base as current, and also qualify the tuned pack as an alternate"`.
      - Standard pack + `--draft-conf 0.55`
        (`win11-rtxpro6000-iq3s-262k-slots4-df2conf055-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`,
        `df2conf055`): withdrawn before install because the window-8 burstiness is not a confidence effect (the tuned
        pack at `0.55` showed it too); remains a draft with a `"Not qualified"` blocker (`b2e9730`).
    - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`):
      - Engine `0.1.59` stage order was measured and admitted (`6eb9f05`).
      - `env86gt` `v0.2.13` vs `v0.2.12`
        (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`):
        missed 6 of 96 checks, all on one 32K request (`w3/c1` TPOT p50 `1.054`, p95 `1.069`, max `1.070`; largest gap
        p50 `1.119`, p95 `1.239`, max `1.252`), while everything else passed; remains a draft with a `"Not qualified"`
        blocker (`b2e9730`).
      - `STRATA_QSA_SPLIT_ATTN` arm
        (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gts-strata0.2.13-omp18.18.3`,
        `qsa_split_attn = {"STRATA_QSA_SPLIT_ATTN": "1"}`;
        [UPSTREAM.md](UPSTREAM.md#engine-0159-opt-in-groups)): missed 2 of 96 checks (`w1` largest gap p95 `1.075`, max
        `1.092`), with targeted cold decode at 32K / 100K / 200K `1.003 < 1.02`; remains a draft with a `"Not
        qualified"` blocker (`b2e9730`).
      - `--draft-conf 0.5`
        (`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`,
        `strata.drafting_args: {"--draft-conf": "0.5"}`, stock's slot-step value for the pair's per-card slots, which
        stock cannot compute on a split, written to stock `user_args` with stock `write_config`;
        [UPSTREAM.md](UPSTREAM.md#reviewed-dflash2-confidence-pins)): passed all 96 plain checks against `v0.2.12`, with
        targeted cold decode `1.021 [1.020, 1.049, 0.993]` (neutral: one pair below `1.00`), throughput `1.016 / 0.998`,
        per-request `1.027 / 0.993`, TTFT p50 `1.005 / 1.001`, TPOT p50 `0.973 / 1.009`, and decode `1.061` at 100K,
        `1.054` on warm 32K and `1.044` at 32K. Its first requalify refused at `install` because a stock `v0.2.13` setup
        re-run over an installed root merges the earlier `user_args` into `args` (`carry_user_args`); after `fb8740a`
        fixed `install` verification to remove each pinned option only when it occurs once with its pinned value
        (DeepSeek's carried `--experts 6` handled the same way) and `7c2d25e`, `a7762aa` restricted `v0.2.13` draft
        ledgers to their own receipts, its requalify passed under `"Run the --draft-conf 0.5 main; it becomes current if
        every gate passes"` and it became the current pair profile.
    - Not adopted in `v0.2.13`: `STRATA_HC_UPMIX` (prompt path only, never decode), PLE/dense side group and
      `STRATA_PF_FUSED_NT` / `PF_BATCH` (no stock value, unverified on `sm_120`), `HC_UPMIX` on four slots, two-pass on
      the PRO and RTX 5090 (`v0.2.12` results stand), `--spec` pins (deferred), and OMP `ask.enabled: false`.
- **Qualified selections, alternates, rollbacks and kept drafts (`e2332b6`–`b2e9730`).** Stock Strata `v0.2.13`
  (annotated tag object `fb57f7472c2ab4d176c216b30ed1d6b5e6132ef0` → commit `d2f096475817d4666c364c820b0ca830f751cfc5`,
  published `2026-11-09T12:46:51Z`; app `0.2.13`, Control/engine `0.1.59`), Windows CUDA 13 engine component `0.1.59`
  (build `712fec6b4297+cuda13.0`, source `f-0213-rc`, archive `630,783,433` bytes, SHA-256
  `3f071a7ccbbf3dcdefed8bff777896d8dd0b580417a078154a7d2c2402ec4158`; its engine, server, Control and setup sources
  equal the tag's: `712fec6b..d2f09647` changes only `packaging/make_model_release.py` and its test), reused Python
  wheel lock `locks/strata-python-cp313-win_amd64-strata0.2.11.txt`, and stock OMP `18.18.3` (lightweight tag →
  `21f1188cf88b2f534c092181968cd5a4d1a9c296`, published `2026-11-09T03:59:10Z`, with `18.18.1` and `18.18.2` in between;
  [UPSTREAM.md](UPSTREAM.md#strata-v0213-setup-and-start-path-review-engine-0159),
  [OMP 18.18.3 surface](UPSTREAM.md#stock-omp-18183-surface)):
  - PRO (`rtxpro6000-win-a`) **current** (four-slot stock standard DFlash2 pack, window 8):
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`
    ([manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/qualification.json)),
    `tests/candidate.py` `CURRENT`, rolling back to its qualified `v0.2.12` DFlash2 predecessor
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0` (while
    `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`,
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/qualification.json),
    is a **qualified non-current alternate** — stock `v0.2.13` runs the tuned pack at `--draft-conf 0.55` on this card,
    and it is not the rollback — and the PRO standard-pack `--draft-conf 0.55` draft
    `win11-rtxpro6000-iq3s-262k-slots4-df2conf055-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`,
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2conf055-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/manifest.json),
    remains `draft` with a `"Not qualified"` blocker at `b2e9730`).
  - RTX 5090 (`rtx5090-win-a`) 262K **default**:
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3/qualification.json)),
    rolling back to `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0` (while the
    `STRATA_SPEC_COST` draft `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgc-strata0.2.13-omp18.18.3`,
    [manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgc-strata0.2.13-omp18.18.3/manifest.json), and
    the full-model `IQ3_S` 262K low-RAM screen
    `win11-rtx5090-iq3s-262k-lowram-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3`,
    [manifest](../releases/win11-rtx5090-iq3s-262k-lowram-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3/manifest.json),
    remain `draft` with `"Not qualified"` blockers at `b2e9730`).
  - RTX 5090 (`rtx5090-win-a`) 131K **qualified alternatives**:
    `win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3/qualification.json)) is the current 131K
    Coder alternative, rolling back to `win11-rtx5090-coder-iq1m-131k-strata0.2.12-omp18.18.0`, while the full-model
    `IQ3_S` 131K low-RAM resident profile `win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3`
    ([manifest](../releases/win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3/manifest.json),
    [ledger](../releases/win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3/qualification.json)) is a **qualified
    non-current alternate** (the Coder stays the default).
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current** (`--draft-conf 0.5` in `strata.drafting_args` + two-pass QSA
    block selection + stock DFlash2 drafter):
    `win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`
    ([manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3/qualification.json)),
    rolling back to its qualified `v0.2.12` two-pass `env86gt` DFlash2 predecessor
    `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0`
    ([manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0/qualification.json);
    while the `v0.2.13` `env86gt` draft
    `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3`,
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3/manifest.json),
    and the `v0.2.13` `STRATA_QSA_SPLIT_ATTN` draft
    `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gts-strata0.2.13-omp18.18.3`,
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gts-strata0.2.13-omp18.18.3/manifest.json),
    remain `draft` with `"Not qualified"` blockers at `b2e9730`).
  - Mac Studio → PRO route **current**:
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3`
    ([manifest](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json)),
    whose member `rtxpro6000-win-a` pins the PRO `v0.2.13` `df2` profile on local port `18191`, rolling back to
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0`
    ([manifest](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/qualification.json)),
    while `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3` (pinning the PRO `v0.2.13`
    tuned-pack alternate;
    [manifest](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json))
    is a **qualified non-current alternate** route.
- **Paired cold-start A/Bs, gates, kept failures, and G24 coding evaluation** ([measurements](MEASUREMENTS.md)):
  - **PRO four-slot DFlash2 current (published in `2af52b8`) and tuned-pack alternate (published in `8ab88b0`):**
    on the PRO `v0.2.13` DFlash2 chain, every gate passed including G15, G17 and G18L, and G24 scored **15/18**
    (`tool-loop` `0/3`, as `v0.2.12`). On the PRO tuned-pack chain, every gate passed and G24 scored **15/18**
    (`tool-loop` `1/3`).
  - **RTX 5090 262K `envg` default (published in `d3c96fb`), 131K Coder alternative (published in `d0c2e28`), and full-model `IQ3_S` 131K low-RAM alternate (published in `6e2dda2`):**
    on the 262K `envg` default chain, every gate passed including G15 and G18L, and G24 scored **16/18** (`tool-loop`
    `1/3`). On the 131K Coder alternative chain, every gate passed and G24 scored **16/18**. On the full-model `IQ3_S`
    131K low-RAM resident chain, every gate passed including G15, G17, G18 and G18L, and G24 scored **16/18**
    (`tool-loop` `1/3`).
  - **Pair `--draft-conf 0.5` current (`18:43–19:26Z` at `7c2d25e`, published in `440fa1b`):**
    after engine `0.1.59`'s stage order was measured and admitted (`6eb9f05`) and `fb8740a` fixed `install` verification
    for stock `v0.2.13` setup re-runs carrying `user_args` into `args` (`carry_user_args`), the `--draft-conf 0.5` chain
    passed every gate including G15, G17, G18 and G18L, and G24 scored **16/18** (`tool-loop` `1/3`).
  - **Studio → PRO routes G23 (`2af52b8`, `8ab88b0`):** on the Studio `v0.2.13` DFlash2 current route
    ([ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json)),
    G23 passed (missing key refused before launch, wrong key HTTP 401, health RTT `5.8–7.7 ms`, stream TTFT **0.217 s**,
    a tunnel drop failed the turn in flight with the transcript preserved, and smoke `"ROUTE OK"`). On the Studio
    `v0.2.13` tuned-pack alternate route
    ([ledger](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json)),
    G23 passed (health RTT `6.1–6.8 ms`, stream TTFT **0.181 s**, and smoke `"ROUTE OK"`).
- **Restorations (`ab96ab4`).**
  - PRO ([DFlash2 server](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/restored-state.json),
    [DFlash2 route](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/restored-state.json),
    [tuned-pack server](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3/restored-state.json),
    [tuned-pack route](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/restored-state.json)):
    host lock; the `v0.2.12` incumbent served between windows and after them.
  - RTX 5090 ([262K restored-state](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.13-omp18.18.3/restored-state.json),
    [131K Coder restored-state](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.13-omp18.18.3/restored-state.json),
    [131K IQ3_S low-RAM restored-state](../releases/win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3/restored-state.json)):
    two fleet-custody windows, with production NInfer down `~15:32–18:09Z` and `~18:25–19:19Z` and full restoration each
    time (new `"WSL integration ... provisioned"` line, `fleet return`, and health `200`).
  - Pair ([`--draft-conf 0.5` restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.13-omp18.18.3/restored-state.json)):
    host lock.

## Update, 2026-11-07–08: Strata v0.2.12 with OMP 18.18.0 qualifies on every host and the Studio routes; the pair adopts two-pass selection and the PRO qualifies the tuned DFlash2 pack as an alternate

- **Owner decisions (verbatim answers and approvals, 2026-11-07–08).**
  - Exclusive windows, session logoffs, scope and feature arms: the owner granted exclusive use of the fleet for the
    Windows runs (`2026-11-07 17:53Z` to `2026-11-08 00:30Z` UTC) and approved logging off disconnected owner console
    sessions on the two single-GPU hosts — `"Log off session 3 now"` on the PRO host (`rtxpro6000-win-a`, logged off at
    about `17:44Z`) and `"Log off session 2 now"` on the RTX 5090 host (`rtx5090-win-a`, after the first 262K install
    chain's start refused at `18:08Z` because a disconnected session held 12 graphics clients on the GPU, resuming the
    same custody at `18:17Z`). Scope: qualify every lane (`rtxpro6000-win-a`, `rtx5090-win-a` 262K default and 131K
    alternative, `rtx3090-win-a` pair) and the Mac Studio routes on stock Strata `v0.2.12` (engine `0.1.58`) + stock OMP
    `18.18.0` (`18.17.0` in between), and evaluate four feature arms — stock's tuned DFlash2 pack
    (`qwen3.8-flash-next-dflash2.strata1.q4_0-selq4.pack`, `339,694,592` bytes) on the PRO
    (`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0` and Studio
    route `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0`), exact two-pass QSA block
    selection `STRATA_SELECT_TWO_PASS=1` (group `select_two_pass`, id token `t`, targeting long-prompt TTFT with an
    at-most-`0.98` 200K cold-TTFT bar) on the PRO
    (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpgt-parking-strata0.2.12-omp18.18.0` and Studio route
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpgt-strata0.2.12-omp18.18.0`), RTX 5090 262K
    (`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0`) and pair
    (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0`),
    and `STRATA_IQ4_W4A8=2` (group `iq4nl_w4a8`, id token `w`, RTX 3090 stage only, with a required at-most-`0.98`
    cold-TTFT geomean over 8K / 32K / 100K) on the pair
    (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gw-strata0.2.12-omp18.18.0`).
  - Version A/B overrides (`2026-11-07 ~18:51Z`):
    - PRO `v0.2.12` vs `v0.2.11` (four-slot DFlash2, `"Override: main + G23 after tuned arm"`): 1 of 90 checks missed —
      two concurrent short requests, maximum time per output token `1.057 [0.978, 0.976, 1.239]` (third pair only). On
      the same workload, p95 TPOT was `1.037` and max latency `0.957`; total throughput was `1.015 / 1.007 / 1.015` at
      one / two / four requests and `0.993` for four 32K requests; TTFT p50 at four requests was `0.867`; and cold
      prefill was `0.994–1.007`. Server decode fields are reported, not gated, on this four-slot lane (`v0.2.12` counts
      slot admission in decode time).
    - Pair `v0.2.12` vs `v0.2.11` (DFlash2 `env86g`, `"Override: main, then the arms"`): 7 of 88 checks missed — cold
      8K decode `0.943 [0.967, 0.917, 0.947]` and its server decode time `1.060`; depth-0 decode while a second request
      waits `0.937 [0.929, 0.935, 0.946]` and its decode time `1.068`; 32K prompt longest gap p95 `1.050` and max
      `1.051`; and depth-0 p95 gap between output events `1.052` — while throughput `1.006 / 0.994`, TTFT p50
      `1.003 / 1.004`, cold 32K decode `1.084`, 100K `1.005` and warm 32K `1.012` passed.
    - RTX 5090 262K `v0.2.12` vs `v0.2.11` (`kvvram-kvgrow-envg`): passed all 88 checks (throughput `1.000 / 0.997`,
      TTFT p50 `1.005 / 1.001`, decode `0.980–1.012`, prefill `0.983–1.063`), and the 131K alternative qualified the
      same way `v0.2.10` did: on the same window's passing 262K A/B, without an A/B of its own.
  - Feature-arm decisions and RTX 5090 host reboot (`2026-11-07–08`):
    - PRO tuned DFlash2 pack (`"Measure tuned vs v0.2.12 base first"`, then `"Override: qualify tuned as alternate"`):
      in A/B against the `v0.2.11` DFlash2 profile, `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0`
      missed 6 of 90 checks (`two requests TPOT p95 1.162 [1.153, 1.175, 1.157] and max 1.211 [1.200, 1.224, 1.209]`,
      `two requests latency p95 1.055 [1.083, 1.135, 0.956] and max 1.080 [1.126, 1.173, 0.954]`, `four 32K requests
      per-request throughput p50 0.941 [0.921, 0.998, 0.907] and TPOT p50 1.062 [1.085, 1.001, 1.101]`, while TTFT p50
      at two / four requests was `0.745 / 0.684`). Under `"Measure tuned vs v0.2.12 base first"`, its A/B against the
      `v0.2.12` standard-pack profile missed 3 of 90 checks (`one request per-request throughput p50 0.942 [0.936,
      0.935, 0.955] and TPOT p50 1.062 [1.068, 1.070, 1.048]`, `four requests TTFT p50 1.138 [1.484, 1.399, 0.711]`),
      while two concurrent requests were faster (`per-request throughput p50 1.165 [1.023, 1.230, 1.258]`, `TPOT p50
      0.873 [0.978, 0.828, 0.820]`), showing the TTFT gains against `v0.2.11` came from `v0.2.12` itself, not from the
      pack. Under `"Override: qualify tuned as alternate"`, the owner qualified the tuned-pack server and its Studio
      route as non-current alternates (not the rollback).
    - PRO two-pass (`"Keep the base"`): `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpgt-parking-strata0.2.12-omp18.18.0`
      against the `v0.2.12` profile missed 3 of 96 checks (`four requests TTFT p50 1.114 [0.988, 1.038, 1.345]`, `two
      requests TPOT p95 1.056 [1.016, 1.161, 0.998] and max 1.076 [1.017, 1.216, 1.008]`), while the targeted 200K cold
      TTFT `0.978 [0.982, 0.975, 0.977]` passed its at-most-`0.98` bar; the owner kept the base (`"Keep the base"`), and
      it was not adopted.
    - RTX 5090 262K two-pass (`"Keep envg current"`): `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0`
      against the `v0.2.12` `envg` profile passed all 96 checks (`200K cold TTFT 0.971 [0.969, 0.971, 0.974]`; its
      product with the version A/B also passed all 88 checks against `v0.2.11`), but its requalify chain failed G18 —
      the long-session gate's session never compacted in 40 read turns (peak engine prompt `207,269` tokens) because
      from the 21st turn the model read only the first 100 and last 3 lines of each document — while every other gate
      passed (G24 `17/18`, `multifile-regression` `2/3`). The owner kept `envg` current (`"Keep envg current"`).
    - Pair two-pass (adopted) and W4A8 (not adopted): `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0`
      against the `v0.2.12` pair profile passed all 96 checks (`200K cold TTFT 0.976 [0.981, 0.977, 0.970]`), passed
      every gate in its requalify chain, and is adopted as the pair's current profile. The pair `STRATA_IQ4_W4A8=2` arm
      (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gw-strata0.2.12-omp18.18.0`)
      missed its A/B — cold-TTFT geomean over 8K / 32K / 100K `1.000 (1.001, 1.003, 0.998)` against the required at
      most `0.98`, 32K decode `0.917 [0.926, 0.932, 0.894]` (server decode time `1.089`), and one-request max
      inter-token gap p50 `1.153 [1.027, 1.378, 1.084]` (the kernel ran about `6.8K` IQ4_NL products per block and
      declined about `11.2K` for architecture) — so no chain ran and the planned combined two-pass + W4A8 arm did not
      run.
    - RTX 5090 host reboot for restoration (`2026-11-08 ~02:36Z`): after the host supervisor's three WSL-integration
      repairs failed (`Docker Desktop's wsl.exe whoami: Wsl/Service/0x8007274c`), the owner approved an immediate reboot
      of the RTX 5090 host (`"Reboot [the RTX 5090 host] now"`), after which `fleet return` completed with health `200`.
    - Qualification and CI matrix (`916f1d9`, `50d00a1`): commit `916f1d9` qualifies the six `v0.2.12` server profiles
      and both `v0.2.12` Studio routes (ranking the pair `env86gt` family last in `campaign.py` `LANES` and completing
      [`releases/campaigns/v0.2.12.json`](../releases/campaigns/v0.2.12.json)), and `50d00a1` updates
      `.github/workflows/ci.yml` to run the current `v0.2.12` profiles with their rollbacks and alternates.
- **Qualified selections, alternates, rollbacks and kept drafts (`c45bbc5`–`50d00a1`).** Stock Strata `v0.2.12`
  (annotated tag object `123bad4acd5fd3fe70f02ad4c938e0c360efe5e5` → commit `146df3c468739147f520ac3816de806f71232571`,
  published `2026-11-07T08:54:40Z`, release `437439232`; app `0.2.12`, Control/engine `0.1.58`), Windows CUDA 13 engine
  component `0.1.58` (build `8a42a9457db6+cuda13.0`, source `f-0212-rc`,
  `strata-engine-0.1.58-windows-x86_64-cuda-cuda13.tar.gz`, `630,769,464` bytes, SHA-256
  `3311443ba9172154adc99c48668c4187d60864e3b6cafe5d9aa39b035e4f9f34`, manifest SHA-256
  `d4964abd777ce53e518abf78f0af1882ad779a225550e1480a2267486ea055a0`; its engine source differs from the tag only by a
  pre-`sm_70` `#if` in `src/kernels/cuda/qsa_select.cu`, which our archs `75/86/89/120` never compile), reused Python
  wheel lock `locks/strata-python-cp313-win_amd64-strata0.2.11.txt` (passed explicitly when drafting the 131K lane from
  `v0.2.10`), and stock OMP `18.18.0` (lightweight tag → `b5a6b2f7e5b6606b6562e678ead83f21738f34a0`, published
  `2026-11-07T01:49:16Z`;
  [UPSTREAM.md](UPSTREAM.md#strata-v0212-setup-and-start-path-review-engine-0158)):
  - PRO (`rtxpro6000-win-a`) **current** (four-slot stock standard DFlash2 pack):
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0` (fingerprint
    `67f439eb7e96a6c4650d615d26a8844b5799dd21a17a5db20c7f122a0fe6ca1d`;
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0/qualification.json)),
    `tests/candidate.py` `CURRENT`, rolling back to its qualified `v0.2.11` DFlash2 predecessor
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0` (while
    `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0`, fingerprint
    `c5e00be6463c6854c292c33eea5dad337d7f524c3cb5f44a4ee42bdcf896357c`,
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0/qualification.json),
    is a **qualified non-current alternate** — faster with two concurrent requests, slower one at a time, and not the
    rollback — and the PRO two-pass draft
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpgt-parking-strata0.2.12-omp18.18.0`, fingerprint
    `1cc1f7f386f1ca6e5887f204891a4cf949324b7de61f9a2dd7461ea856770dfc`,
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpgt-parking-strata0.2.12-omp18.18.0/manifest.json),
    remains `draft`).
  - RTX 5090 (`rtx5090-win-a`) 262K **default**:
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0` (fingerprint
    `83cc077e087e9776d9fb14c3176740197d14c582216c17f0891544eac728520a`;
    [manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0/qualification.json)),
    rolling back to `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.11-omp18.16.0` (while the two-pass
    draft `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0`, fingerprint
    `d45dc199ca8bcba521164bbd470626d62bb1e3743f041c65c4fabb556789537b`,
    [manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0/qualification.json),
    keeps its G18 failure and remains `draft`).
  - RTX 5090 (`rtx5090-win-a`) 131K **qualified alternative**:
    `win11-rtx5090-coder-iq1m-131k-strata0.2.12-omp18.18.0` (fingerprint
    `99941a03bfbf8aaa533d8fc0e0aee87657f15d2212c6b7482ccc6c49d12e7644`;
    [manifest](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.12-omp18.18.0/qualification.json)), rolling back to
    `win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0` (the `v0.2.11` 131K draft
    `win11-rtx5090-coder-iq1m-131k-strata0.2.11-omp18.16.0` failed G15 twice on 2026-11-06 and remains `draft`).
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current** (two-pass QSA block selection + stock DFlash2 drafter):
    `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0`
    (fingerprint `4e57eb83412445ed09954498c4183ef5b55db972a38aa355f60e88e7406b01b7`;
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0/qualification.json)),
    rolling back to its qualified `v0.2.12` `env86g` DFlash2 base profile
    `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.12-omp18.18.0`
    (fingerprint `4099e2443d372b91ae1bb71be3f372e4d3dc93e82008d307ed435f6b730ba811`;
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.12-omp18.18.0/qualification.json);
    the `env86gt` id drops `-parking` only to stay within 120 characters while keeping the same stock tips; the pair
    W4A8 draft
    `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gw-strata0.2.12-omp18.18.0`,
    fingerprint `d0f38180b991ae9bd0ad1e65739156d46537c4036292c50692d16c93e0cc0553`,
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gw-strata0.2.12-omp18.18.0/manifest.json),
    remains `draft`).
  - Mac Studio → PRO route **current**:
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0` (route fingerprint
    `71a5fc5bd7592c5e06cd12ac3f07b1482c9168a93c981e7a0318d5ebde600608`;
    [manifest](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/qualification.json)),
    whose member `rtxpro6000-win-a` pins the PRO `v0.2.12` `df2` profile and `members[0].server_fingerprint`
    `67f439eb7e96a6c4650d615d26a8844b5799dd21a17a5db20c7f122a0fe6ca1d` on local port `18191`, rolling back to
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0`
    ([manifest](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/qualification.json)),
    while `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0` (route fingerprint
    `95317eae7b0020d2074e8937a123ca5a76199d84af9f0b736654a691c24b9b31`, pinning the PRO `v0.2.12` tuned-pack
    alternate `c5e00be6463c6854c292c33eea5dad337d7f524c3cb5f44a4ee42bdcf896357c`;
    [manifest](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/qualification.json))
    is a **qualified non-current alternate** route, and the two-pass route
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpgt-strata0.2.12-omp18.18.0` (route fingerprint
    `b76ea01c257044bad486c67ca73129dfc115ea1a0633258d7e4ac99b503831ed`;
    [manifest](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpgt-strata0.2.12-omp18.18.0/manifest.json))
    remains `draft`.
- **Paired cold-start A/Bs, gates, kept failures, and G24 coding evaluation** ([measurements](MEASUREMENTS.md)):
  - **PRO four-slot DFlash2 current (`243290e`, published in `575188b`) and tuned-pack alternate (`2560f77`, published in `30d1ed5`):**
    on the PRO `v0.2.12` DFlash2 chain (`19:21–19:46Z`), every gate passed (G10–G21, G26; G10 `73526 MiB` GPU memory;
    G13 `0` non-loopback / `4664` ETW events, `2` compactions; G16 / G20 / G21 `31.1 / 31.2 / 31.3 s`; G17 100K cold
    prefill `10704 ms`; G19 `8,192 MiB` cache, `24` parks; pilot passed **6/6**; G24 **15/18**, `tool-loop` `0/3`, the
    other five tasks `3/3`; G26 `install` `25.629 s`, `start` `54.188 s`). On the PRO tuned-pack
    chain (`23:48Z–00:14Z`), every gate passed (G10 `73452 MiB` GPU memory; G13 `0` non-loopback / `4148` ETW events,
    `2` compactions; G16 / G20 / G21 `31.1 / 31.0 / 31.4 s`; G17 100K cold prefill `10720 ms`; pilot **5/6**; G24
    **15/18**, `tool-loop` `0/3`; G26 `install` `33.079 s`, `start` `38.889 s`).
  - **RTX 5090 262K `envg` default (`243290e`, published in `3462f00`), 131K alternative (`243290e`, published in `5634c6e`), and 262K two-pass `envgt` kept G18 failure (`57dcd18`, published in `953a31f`):**
    on the 262K `envg` default chain (`18:43–19:09Z`), every gate passed (G10 `30778 MiB` GPU memory; G13 `0`
    non-loopback / `9775` ETW events; G16 / G20 / G21 `19.2 / 19.1 / 19.3 s`; G17 100K cold prefill `11894 ms`; G19
    `4,352 MiB` cache; pilot **6/6**; G24 **15/18**, `tool-loop` `0/3`; G26 `install` `12.655 s`,
    `start` `22.424 s`). On the 131K alternative chain (`19:11–19:36Z`), every gate passed, including G15, which had
    failed twice on `v0.2.11` (G10 `30952 MiB` GPU memory; G13 `0` non-loopback / `6461` ETW events; G16 / G20 / G21
    `16.6 / 16.6 / 18.9 s`; G17 100K cold prefill `12896 ms`; pilot **5/6**; G24 **15/18**, `bugfix-a` `2/3`,
    `tool-loop` `1/3`; G26 `install` `12.733 s`, `start` `35.976 s`). On the 262K two-pass
    `envgt` draft chain (`20:04–20:29Z`), G10–G17, G19–G21, G24 (**17/18**, `multifile-regression` `2/3`, pilot **5/6**)
    and G26 (`install` `11.976 s`, `start` `22.374 s`) passed, while G18 failed
    ([receipt](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0/receipts/g18l-20261107T200931Z-324185.json))
    and is retained in its published draft ledger.
  - **Pair two-pass `env86gt` current (`57dcd18`, published in `953a31f`) and `env86g` rollback (`57dcd18`, published in `2323c13`):**
    after the pair `df2` measurement start (`17:54–18:23Z`) confirmed engine `0.1.58` stage order `[1, 0]` (RTX 3090
    first, RTX 4090 last, layers 0–23 / 24–47, expert caches `19.40 / 17.90 GiB` vs `19.41 / 17.90 GiB` on `v0.2.11`;
    admitted in `a5989fe`), the `env86g` base chain (`18:53–19:36Z`) passed every gate (G10 `[22892, 22999] MiB` GPU
    memory on cards `1, 0`; G13 `0` non-loopback / `5135` ETW events; G16 / G20 / G21 `55.2 / 55.3 / 55.6 s`; G17 100K
    cold prefill `26084 ms`; G19 `8,192 MiB` cache; pilot **5/6**; G24 **15/18**, `tool-loop` `0/3`;
    G26 `install` `33.243 s`, `start` `67.035 s`). On the pair two-pass `env86gt` chain (`20:27–21:13Z`),
    every gate passed (G10 `[22892, 22999] MiB` GPU memory on cards `1, 0`; G13 `0` non-loopback / `4163` ETW events;
    G16 / G20 / G21 `55.4 / 55.3 / 55.5 s`; G17 100K cold prefill `25903 ms`; G19 `8,192 MiB` cache; pilot passed
    **6/6**; G24 **15/18**, `bugfix-b` `2/3`, `tool-loop` `1/3`; G26 `install` `33.438 s`,
    `start` `67.029 s`). Engagement was proven in every arm `B` block from the engine's own log lines (two-pass ON line
    and statistics with no `"not used"` line; W4A8 ON line and exit counters).
  - **Host-free receipts (`G00–G06`, `916f1d9`) and Studio → PRO routes G23 (`575188b`, `30d1ed5`):** `G00` and `G06`
    bind to `1011368` and hosted CI run `42440417156` on pull request #80, and `G01–G05` bind to the 1121-test
    host-free suite at `1011368`. Every qualified server ledger has 21 pass and 3 not applicable (G22, G23, G25). On the
    Studio `v0.2.12` DFlash2 current route (`19:46–19:49Z`), G23 passed at `243290e` (published in `575188b`,
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/qualification.json)):
    missing key refused before launch, wrong key HTTP 401, health RTT `5.9–7.4 ms`, stream TTFT **0.247 s**, a tunnel
    drop failed the turn in flight with the transcript kept, the nonce was recalled after tunnel (`0.87 s`), client
    (`0.79 s`) and verified server (`2.56 s`, new instance) restarts, and the `launch-omp` smoke answered. On the Studio
    `v0.2.12` tuned-pack alternate route (`00:15–00:17Z` on 2026-11-08), G23 passed at `2560f77` (published in `30d1ed5`,
    [ledger](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/qualification.json)):
    health RTT `12.1–16.1 ms`, stream TTFT **0.317 s**, recalls `0.90 / 0.86 / 1.61 s`, and the same failure, recall and
    `launch-omp` smoke checks.
- **Restorations (`90fe5a8`).**
  - PRO ([DFlash2 server](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0/restored-state.json),
    [DFlash2 route](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/restored-state.json),
    [tuned-pack server](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0/restored-state.json),
    [tuned-pack route](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/restored-state.json)):
    the host's incumbent `v0.2.11` four-slot DFlash2 server was stopped before the first window (at about `17:42Z`), the
    disconnected owner session was logged off with the owner's consent (`"Log off session 3 now"` at about `17:44Z`),
    each of the six host-lock windows found and left the host idle (`GPU 467 MiB`, no user session, both OCR tenant
    containers exited as found), and after the last window the incumbent `v0.2.11` DFlash2 server was restarted and
    verified healthy (`2026-11-08 02:49Z`, `73450 MiB` GPU, `127.5 GiB` available RAM).
  - RTX 5090 ([262K restored-state](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.12-omp18.18.0/restored-state.json),
    [131K restored-state](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.12-omp18.18.0/restored-state.json),
    [262K two-pass restored-state](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envgt-strata0.2.12-omp18.18.0/restored-state.json)):
    one WSL-down fleet custody from an unreserved Fleet phase (generation `5`, reserved `17:58Z`) covering the 262K and
    131K chains and the two-pass arm; the production NInfer container was down from about `17:59Z` to `02:46Z` because
    the host supervisor's three WSL-integration repairs failed (`Docker Desktop's wsl.exe whoami:
    Wsl/Service/0x8007274c`), so after an owner-approved reboot of the RTX 5090 host (`boot 2026-11-08 02:38:42Z`), the
    host supervisor provisioned the lane distro integration (`02:41:51Z`) and `fleet return` completed at generation `7`
    (`02:45Z`) with health `200`, `30398 MiB` GPU, scheduled tasks `Ready` and pause markers removed.
  - Pair ([two-pass restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.12-omp18.18.0/restored-state.json),
    [DFlash2 base restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.12-omp18.18.0/restored-state.json)):
    five exclusive host-lock windows (`17:54–18:23Z` stage-order measurement, `18:25–18:47Z` version A/B, `18:52–19:36Z`
    `env86g` chain, `19:37–21:14Z` `env86gt` two-pass install + A/B + chain, `23:48Z–00:28Z` `env86gw` W4A8 install +
    A/B), idle before and after each window with no user session, no engine process, `[185, 0] MiB` GPU memory on the
    RTX 4090 / RTX 3090 and `119.9–120.7 GiB` available RAM.

## Update, 2026-11-07: quality-first comparison on the PRO keeps the four-slot IQ3_S incumbent

- **Owner decisions (pre-registered rule and verbatim answers, 2026-11-06–07).**
  - Pre-registered quality-first scope and decision rule (set before any candidate outcome): test whether a
    higher-fidelity model on `rtxpro6000-win-a` beats the qualified four-slot `IQ3_S` DFlash2 incumbent
    (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0`, fingerprint
    `bc2c503183b7800e`) on the owner's coding work when latency is only a practical constraint, using 22 frozen tasks
    from the private task set (`16` hard + `6` base, each task's own budgets, one attempt per task and arm via
    `scripts/eval_taskset.py` through real stock OMP `18.16.0` sessions over an SSH loopback tunnel, after a fairness
    check before trial 1); run a second trial for the top two arms only if their trial-1 pass counts are within 2
    passes, and replace the incumbent only when a candidate achieves a paired net of at least **`+3`** passes with a
    critical-failure count no more than the incumbent's count **`+ 2`** (otherwise the incumbent stays). Screen Unsloth
    `UD-Q5_K_XL` (one slot) and `DeepSeek-V4.1-Flash-1017` ISTA-DASLab `IQ2_XS` (all six routed experts, stock
    `strata-dsv41` `0.1.57`) alongside the incumbent's one-slot form; keep one-slot `UD-Q4_K_XL` only as a fallback if
    `UD-Q5_K_XL` failed fit or fell below ~`127 tok/s` 32K decode, and leave `UD-Q6_K_XL` and `Q8_0` unscreened.
  - Verbatim owner decisions during and after trial 1 (2026-11-07):
    - Second trials: `"Skip second trials"` — the incumbent failed one task in trial 1 (`21/22`), so no candidate could
      exceed `+1` paired net.
    - One-slot vs four-slot `IQ3_S` (`404.4` vs `379.7 tok/s` single-request 32K decode): `"We don't need to
      artificially restrict it to 1 session, C=4 is fine."`
    - Stopping the DeepSeek trial after `7` of `22` tasks, when both of its misses were tasks the incumbent passed and its
      best reachable paired net was `-1`: `"Let's be pragmatic: Yes, it's safe to stop now."`
- **Unchanged current selection and comparison-only drafts (`e4741c9`–`f9f9680`).**
  - **Current and rollback selections stay unchanged** (re-verified at `f9f9680`): on `rtxpro6000-win-a`,
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0` (21 pass, 3 not
    applicable;
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/qualification.json))
    and the Mac Studio route
    `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0` (G23 pass;
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/qualification.json))
    stay current, rolling back to their qualified `v0.2.11` batch-MTP siblings
    `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0` and
    `client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0` (stock OMP `18.17.0`, released
    `2026-11-06T05:12:54Z`, was out of scope of this comparison).
  - **Comparison-only drafts retained (`releases/<id>/`, every gate `not_run`, no CI or campaign row):**
    - One-slot incumbent form:
      [`win11-rtxpro6000-iq3s-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0`](../profiles/win11-rtxpro6000-iq3s-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0.json)
      (fingerprint `ab60b81c833c3839`, `83,617,662,656` model bytes;
      [ledger](../releases/win11-rtxpro6000-iq3s-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0/qualification.json)).
    - One-slot Unsloth `UD-Q5_K_XL`:
      [`win11-rtxpro6000-ud-q5kxl-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0`](../profiles/win11-rtxpro6000-ud-q5kxl-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0.json)
      (fingerprint `81cd556548451fe3`, `158,286,406,650` model bytes at `unsloth/Qwen3.8-Flash-Next-GGUF` revision
      `38bb39ee97821de2c9009abb7e93950eec396e66`;
      [ledger](../releases/win11-rtxpro6000-ud-q5kxl-262k-df2-pledirect-kvvram-envg-parking-strata0.2.11-omp18.16.0/qualification.json);
      [Qwen one-slot admissions](UPSTREAM.md#pro-quality-first-one-slot-comparison-admissions)).
    - Six-expert `DeepSeek-V4.1-Flash-1017` ISTA-DASLab `IQ2_XS`:
      [`win11-rtxpro6000-dsv41-iq2xs-262k-experts6-strata0.2.11-omp18.16.0`](../profiles/win11-rtxpro6000-dsv41-iq2xs-262k-experts6-strata0.2.11-omp18.16.0.json)
      (fingerprint `51642761f608b94c`, `273,803,809,901` model bytes across seven pinned files, separate package
      `strata-dsv41-0.1.57-windows-x86_64-cuda-cuda13.tar.gz` `422,613,464` bytes, SHA-256
      `bc1cbecc7553c3022e369bc1e0ed4f360ea26daf5dfc386dd0dde75be417941e`;
      [ledger](../releases/win11-rtxpro6000-dsv41-iq2xs-262k-experts6-strata0.2.11-omp18.16.0/qualification.json);
      [DeepSeek admission](UPSTREAM.md#deepseek-v41-flash-comparison-admission)).
  - **Untested Qwen quantizations (dropped unscreened at `80431b2` and `f9f9680`):** one-slot `UD-Q4_K_XL` (draft
    fingerprint `811590f6eaa867b9`, `111,334,654,784` bytes; not needed after `UD-Q5_K_XL` passed fit and speed),
    `UD-Q6_K_XL` and `Q8_0` were not screened or evaluated on tasks. Stock Strata
    [`docs/QUANTS.md` at `v0.2.11`](https://github.com/Niko1221/Strata/blob/c3b3f5035506f3e966f1b4b7b188aeaabae92f1d/docs/QUANTS.md)
    reports teacher-forced accuracy against `Q8_0` (`4.052` perplexity) on one AMD machine — **not task quality** — at
    `94.61%` same top token / `0.033` mean KL / `4.020` perplexity (`UD-Q6_K_XL`), `94.55%` / `0.038` / `4.024`
    (`UD-Q5_K_XL`), `93.09%` / `0.056` / `4.068` (`UD-Q4_K_XL`), and `87.69%` / `0.144` / `4.097` (`IQ3_S`); stock
    [`docs/DETAILS.md` at `v0.2.11`](https://github.com/Niko1221/Strata/blob/c3b3f5035506f3e966f1b4b7b188aeaabae92f1d/docs/DETAILS.md)
    reports n-gram (`PLE` / Engram) table mean KL against `BF16` at `0.0125` (`Q8_0`) vs `0.0146` (`IQ4_NL`) with
    perplexity within `1%` either way (`UD-Q5_K_XL` and larger already carry the `Q8_0` table, and a separate `Q8_0`
    n-gram table for `UD-Q4_K_XL` is not a stock setup choice).
- **Screens, 22-task trial 1 and long-session checks**
  ([measurements](MEASUREMENTS.md#quality-first-comparison-on-the-pro-2026-11-06-stock-strata-v0211-stock-omp-18160)):
  - **Screens (`rtxpro6000-win-a`, 3/3 typed-tool tracers on each draft, single-sample `perf` per depth):** against the
    incumbent's `v0.2.11` DFlash2 single-request reference (`379.7 tok/s` decode and `9,165 tok/s` prefill at 32K, TTFT
    `3.62 s` / `11.04 s` at 32K / 100K), one-slot `IQ3_S` started in `71 s` and decoded at `404.4 tok/s` at 32K
    (`8,610 tok/s` prefill, TTFT `3.86 s` / `11.56 s`, `58,278 MiB` GPU, `129.3 GiB` min available RAM, `99.42 GiB`
    commit headroom, `8,192 MiB` cache); one-slot `UD-Q5_K_XL` started in `85.7 s`, passed unrecorded `g14`/`g14q`
    screen checks (ledger stays `not_run`), and decoded at `296.7 tok/s` at 32K (`7,712 tok/s` prefill, TTFT `4.29 s` /
    `12.83 s`, `22,209` of `24,576` experts in `82.80 GiB` VRAM at `98.4–99.9%` decode hit rate, `95,794 MiB` GPU,
    `83.6 GiB` min available RAM, `17.12 GiB` commit headroom, `5,888 MiB` cache, K-quant prompt kernels active); and
    six-expert `DeepSeek IQ2_XS` started in `54.8 s`, passed unrecorded `g14`/`g14q` screen checks (ledger stays
    `not_run`), and decoded at `45.7 tok/s` at 32K (`2,655 tok/s` prefill, TTFT `12.4 s` / `32.4 s`, DSpark declined
    under `auto`, `9,344` of `15,360` experts in `91.05 GB` VRAM, `6,016` CPU-lane experts copied into `58.4 GB` RAM, no
    disk slots, `95,692 MiB` GPU, `114.0 GiB` min available RAM, `52.70 GiB` commit headroom, server-logged thinking cap
    `24,576` of `32,768` tokens under stock OMP `18.16.0` `reasoning_effort: "high"` = template value `75`).
  - **Trial 1 (`scripts/eval_taskset.py`, 22 tasks = 16 hard + 6 base):** the four-slot `IQ3_S` DFlash2 incumbent passed
    **21/22** (`215.4 s` median agent time, `5,498.6 s` total, `1` critical mid-run empty reply on a task that passed,
    `0` aborts, `0` protocol errors); one-slot `UD-Q5_K_XL` passed **20/22** (`278.9 s` median, `6,437.9 s` total, `0`
    critical, `0` aborts, `0` protocol errors; paired with the incumbent: both `19`, incumbent-only `2`, candidate-only
    `1`, neither `0`, net **`-1`**, exact sign test `p = 1.0`, median wall ratio `1.26`, both misses hidden-verifier
    failures); and six-expert `DeepSeek IQ2_XS` passed **`5/7`** before the owner stopped its trial after `7` of `22`
    tasks (`1,259.0 s` median, `11,174.5 s` total over the `7`, `1` critical: a passing attempt reached its task time
    budget, so OMP's deadline abort ended its last turn with exit `1` and one `stop_reason_aborted` protocol counter;
    `0` runner aborts; paired with the incumbent over those `7`: both `5`, incumbent-only `2`, candidate-only `0`, net
    **`-2`**, exact sign test `p = 0.5`, median wall ratio `3.9`, both misses hidden-verifier failures on tasks the
    incumbent passed, so its best reachable net over `22` tasks was `-1`; the interrupted eighth attempt is unscored).
  - **Long sessions on the incumbent (client reconnect on every turn):** `L64` (`9` docs, `64,341` peak prompt, `2/2`
    recall, `21.7 s`), `L128` (`18` docs, `125,557` peak prompt, `3/3` recall, `43.8 s`), `L200` (`29` docs, `199,621`
    peak prompt, `4/4` recall, `72.2 s`) and `LC` (`33` docs, `219,899` peak prompt, compaction `222,486 -> 25,396`,
    `4/4` recall, `122.6 s`) all passed their final edit (including code from turn 1 after compaction).
- **Final client checks and restoration (2026-11-07).** Across the exclusive owner-granted window series on
  `rtxpro6000-win-a`, the host's optical character recognition (OCR) tenant containers were left exited as found. In the
  last window, run from the Mac Studio with no serving engine and the GPU idle, the launcher on the qualified route failed
  explicitly (`tunnel endpoint health check failed; server stopped or unavailable`, exit `4`). The qualified four-slot
  `IQ3_S` DFlash2 server was then started through its supported controller. A typed tool turn and a forced-compaction
  turn through the route (exits `0`/`0`, `2` compactions, only the route's provider and model) showed only loopback
  flows from OMP, and the only non-loopback flow was the SSH forward's own connection to the host (`nettop` 1 s samples,
  process attribution by `ps` ancestry). A launcher smoke answered `ROUTE OK`, and the server was left serving
  (`healthy`) as the current selection. The comparison roots were deleted afterwards at the owner's request.

## Update, 2026-11-06: Strata v0.2.11 with OMP 18.16.0 qualifies on the PRO, RTX 5090 262K, pair and Studio route; 131K stays on v0.2.10

- **Owner decisions (verbatim answers and approvals, 2026-11-06).**
  - Scope, arms, acceptance rule and root pruning: qualify every lane (`rtxpro6000-win-a`, `rtx5090-win-a` 262K default
    and 131K alternative, `rtx3090-win-a` pair) and the Mac Studio route on stock Strata `v0.2.11` (engine `0.1.57`) +
    stock OMP `18.16.0`; add two PRO arms — a four-slot DFlash2 profile
    (`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0`, pinning
    `strata.drafting: "dflash2"` with `--parallel 4` and dropping `--batch-mtp`, with a pre-registered **+3% decode**
    bar against `v0.2.11` batch-MTP) and a comparison-only `UD-Q4_K_XL` prompt-kernel screen
    (`win11-rtxpro6000-ud-q4kxl-262k-slots4-batchmtp-pledirect-parking-strata0.2.11-omp18.16.0`; not chosen: a 5090
    `STRATA_NV_CHUNK=0` contingency and a PRO `UD-IQ4_XS` requalification); make a lane current when every gate passes
    and no paired cold-start A/B metric regresses more than **5%** (`throughput/decode >= 0.95`, `latency <= 1.05`),
    with first-SSE-frame timings and latencies under 1 ms reported below the resolution floor rather than gated; and
    prune seven superseded `v0.2.3–v0.2.9` IQ3_S roots on `rtxpro6000-win-a` (`E:` `115.5 → 202.5 GiB` free) and three
    superseded `v0.2.8`/`v0.2.9` roots on `rtx3090-win-a` (`C:` `94.8 → 128.7 GiB` free).
  - Version A/B overrides (~03:45Z):
    - PRO `v0.2.11` vs `v0.2.10` (`batch-MTP` `kvvram-envpg`, `"Override: chain + route, then arms"`): 3 of 100 gated
      checks missed (`17` below resolution), all at two concurrent short requests (`w2` `c=2`: per-request throughput
      p50 `0.923 [0.987, 0.979, 0.813]`, TPOT p50 `1.070 [1.013, 1.022, 1.182]`, longest gap p50 `1.232 [1.020, 1.055,
      1.736]`), driven by the third baseline block `A3` (`TPOT` p50 `8.86 ms` and longest gap `0.253 s`, against
      `10.4–10.6 ms` and `0.43–0.49 s` in every other `A` and `B` block, while `B` blocks matched `A1/A2` within ~1–2%
      and aggregate throughput `0.983–1.011`, decode `0.975–1.011`, TTFT ~`1.00` and prefill `0.997–1.029` passed).
    - RTX 5090 262K `v0.2.11` vs `v0.2.10` (`kvvram-kvgrow-envg`, `"Override: accept it, run the chains"`): 11 of 88
      gated checks missed (`13` below resolution), all on the 32K-prompt single-request `w3` workload (`agg_tps` `0.917
      [0.915, 0.924, 0.911]`, `window_s` `1.091`, `ttft_p50` `1.097 [1.099, 1.092, 1.100]`, `ttft_p95/max` `1.097`,
      `tpot_p50` `1.051`, `tpot_p95/max` `1.052`, `latency_p50/p95/max` `1.091`) because engine `0.1.57`'s bare
      `--prefill auto` chunks prompts at up to 32,768 tokens on this card where `v0.2.10` printed `prompt chunk auto:
      8192` (`A` blocks TTFT `4.36–4.39 s` and `25.2–25.6 tok/s`, `B` blocks `4.77–4.83 s` and `23.0–23.4 tok/s`), while
      `w1` throughput `1.011`, TTFT `0.970`, decode `0.965–1.008`, prefill `0.988–1.138` and 100K TTFT `0.969` passed.
    - Pair DFlash2 `v0.2.11` vs `v0.2.10` (`df2`, `"Override: run the main chain"`): 4 of 88 gated checks missed (`13`
      below resolution), burstiness only (`w1/c1/max_gap_p50/p95/max` `1.125 / 1.126 / 1.126`, `A` `33–43 ms` vs `B`
      `41 ms`, and `perf/unique_prefix/0/inter_output_event_latency_p95_ms` `1.096`), while `w1` throughput `1.008`,
      `w3` `0.999`, TTFT `0.939–1.016` (`0.985–1.016` on cold unique prefixes, `0.939` on warm 32K), TPOT `0.981–0.987`, decode `0.966–1.022` and prefill `0.988–1.062` passed.
  - PRO four-slot DFlash2 override and RTX 5090 131K G15 rerun (~05:10Z):
    - PRO four-slot DFlash2 (`df2` vs `v0.2.11` `batchmtp`, `"Override: qualify DFlash2 as PRO current"`): after the
      four-slot DFlash2 arm met the owner's +3% decode bar on single requests (**+20.1%** at depth 0, `1.201`;
      **+25.8%** at 8K, `1.258`; **+20.3%** at 32K, `1.203`; **+14.2%** at 100K, `1.142`; **+21.6%** on warm 32K,
      `1.216`; TTFT `0.942–1.029`) while missing 35 of 100 checks on concurrent short-request throughput/latency
      (`w2/c2` total throughput `0.885` and per-request `0.794`, TPOT `1.242`; `w2/c4` total `0.937` and per-request
      `0.919`, TPOT `1.089`; latency +7–20%; `4 × 32K` `0.995`) and output-burst spacing (one-request longest gap
      `1.124–1.129`, p95 inter-event gap `1.072–1.122`), the owner approved qualifying DFlash2 as PRO current (and
      drafting and qualifying its Studio route), with `v0.2.11` batch-MTP (and its Studio route) as the qualified
      rollback.
    - RTX 5090 131K G15 rerun (~05:10Z, `"Rerun G15 in a short WSL-down window"`) and PRO DFlash2 G15 rerun (~06:40Z,
      `"Rerun G15 once on the PRO"`): after the 131K main chain failed G15 (first recall after mid-generation engine
      kill rewrote the interrupted 8,028-token essay despite `"Do not write the essay"`, while the diagnostic second
      recall returned the nonce), the owner approved one complete G15 rerun (`start, g15, stop`) in a short WSL-down
      window; that rerun also failed (both recalls after the mid-generation kill ended in OMP's thinking-loop guard
      without the nonce), so the `v0.2.11` 131K profile is not qualified and the 131K lane keeps its `v0.2.10` profile.
      On the PRO DFlash2 chain (`06:05–06:34Z`), every gate passed except G15 (where the first recall after the
      mid-generation engine kill wrote the interrupted 11,178-token essay without the nonce, while the diagnostic second
      recall returned the nonce at 126 tokens); the owner approved one complete G15 rerun (`06:41–06:44Z`, `start, g15,
      stop`), which passed with both post-kill recalls returning the nonce (58 and 28 tokens).
    - Qualification and CI matrix (`01b4d9b`, `69de6d2`): commit `01b4d9b` qualifies the four `v0.2.11` server profiles
      and both `v0.2.11` Studio routes (keeping the campaign PRO and Studio route rows on the batch-MTP profile/route
      with notes naming DFlash2 as current, ranking the PRO `slots4-df2` and Studio `df2` route families last in
      `campaign.py` `LANES`, and leaving [`releases/campaigns/v0.2.11.json`](../releases/campaigns/v0.2.11.json) status `running` because the 131K row is `failed`), and
      `69de6d2` updates `.github/workflows/ci.yml` to these current and rollback server profiles.
- **Qualified selections and rollbacks (`cf0100b`–`69de6d2`).** Stock Strata `v0.2.11` (annotated tag
  `4a4160162e4a402e082f41aa0a88e6eed629d913` → commit `c3b3f5035506f3e966f1b4b7b188aeaabae92f1d`, published
  `2026-11-05T12:49:59Z`, release `435171031`), Windows CUDA 13 engine component `0.1.57` (`0bdcef4682c5+cuda13.0`,
  `strata-engine-0.1.57-windows-x86_64-cuda-cuda13.tar.gz`, `627,812,560` bytes, SHA-256
  `0cdf191f0fb39b90edbb902f4d096b90f2ee90a4542deb8aef24985b22407c0f`, engine source identical to the tag), Python
  wheel lock `locks/strata-python-cp313-win_amd64-strata0.2.11.txt` (Pillow `13.0.0`), and stock OMP `18.16.0`
  (`650f3a108229ee11bf68ba3377f4e8c3391cd424`;
  [UPSTREAM.md](UPSTREAM.md#strata-v0211-setup-and-start-path-review-engine-0157)):
  - PRO (`rtxpro6000-win-a`) **current** (four-slot stock DFlash2 drafters):
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0` (fingerprint
    `bc2c503183b7800efa12ecd1103072bcc963d5baef1be5bd9e183c7415468e24`;
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/qualification.json)),
    `tests/candidate.py` `CURRENT`, rolling back to its qualified `v0.2.11` batch-MTP sibling
    `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0` (fingerprint
    `c24c86c739b0a57cbbfe8c5418ca711200399b389e8ee133487afdc979d68238`;
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/qualification.json);
    the `v0.2.10` `kvvram-envpg` profile moves to earlier qualified history).
  - RTX 5090 (`rtx5090-win-a`) 262K **default**:
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.11-omp18.16.0` (fingerprint
    `fcd6086ac97e88a510292d93e69490b277db87bffbcdf4172c8c3449a1d8e427`;
    [manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.11-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.11-omp18.16.0/qualification.json)),
    rolling back to `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.10-omp18.16.0` (the `v0.2.9`
    `kvvram-kvgrow-envg` profile moves to earlier qualified history).
  - RTX 5090 (`rtx5090-win-a`) 131K **qualified alternative** (stays on `v0.2.10`):
    `win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0` (fingerprint
    `4e1877a9e638609235bc592984a49ce2e9d1b8d31f7a5f4adef581177414160c`;
    [manifest](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0/qualification.json)), rolling back to
    `win11-rtx5090-coder-iq1m-131k-strata0.2.9-omp18.15.0` (the `v0.2.11` 131K draft
    `win11-rtx5090-coder-iq1m-131k-strata0.2.11-omp18.16.0`, fingerprint
    `39fadbbebd8e4b90a1106dc97500c41249d1db374e43fda964c73a95246078b9`,
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.11-omp18.16.0/qualification.json), failed G15 twice and
    remains `draft`).
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current** (stock DFlash2 drafter):
    `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.11-omp18.16.0`
    (fingerprint `576dd271abfcbc881ba245580e3cd373db0d0d2649129d5f7a3d2ad3262a2020`;
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.11-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.11-omp18.16.0/qualification.json)),
    rolling back to its qualified `v0.2.10` `df2` DFlash2 predecessor
    `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0`
    (while `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0`
    remains qualified as an older MTP alternative).
  - Mac Studio → PRO route **current**:
    [`routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json`](../routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json)
    (route fingerprint `3709b6a90c57b73aa03c7f3da14a1edefe1fc577b7b77cec1cd5780f34d6848e`;
    [manifest](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/qualification.json)),
    whose member `rtxpro6000-win-a` pins the PRO `v0.2.11` `df2` profile and `members[0].server_fingerprint`
    `bc2c503183b7800efa12ecd1103072bcc963d5baef1be5bd9e183c7415468e24` on local port `18191`, rolling back to
    [`routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json`](../routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json)
    (route fingerprint `0d5b7688efbdafb048462334253470b48d7651eb2a55b1d633708caf519b152c`, pinning the PRO `v0.2.11`
    batch-MTP rollback `c24c86c739b0a57cbbfe8c5418ca711200399b389e8ee133487afdc979d68238`;
    [manifest](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/qualification.json);
    the `0.2.10` `kvvram-envpg` route moves to earlier qualified history).
- **Paired cold-start A/Bs, gates, kept failures, and G24 coding evaluation**
  ([measurements](MEASUREMENTS.md#strata-v0211-windows-2026-11-06-stock-omp-18160)):
  - **PRO four-slot DFlash2 current (`b812df9`, published in `f3a8a77` and `637b616`) and batch-MTP rollback (`9c6318b`, published in `8b97dc4`):**
    on the PRO four-slot DFlash2 chain (`06:05–06:34Z`, `b812df9`, start logging `drafting: DFlash2 alone`,
    `STRATA_BATCH_DF2: 4 slot drafters on CUDA0 (85 MiB ...)`, `70.22 GiB` free VRAM, and `4 slot drafters ready`), G10–G14,
    G16–G21, G24 and G26 passed on the first run (G10 `127.14 GiB` available RAM and `83.55 GiB` commit headroom of
    `219.70 GiB`, `73,496 MiB` GPU memory; G13 `0` non-loopback / `4,916` ETW events, `2` compactions; G16 / G20 / G21
    `31.0 / 31.0 / 35.7 s`, lowest available RAM `118.67 GiB` in G18L; G17 100K cold prefill `10,847 ms` and near-limit
    task `26.1 s`; G19 `8,192 MiB` cache, 32 parks; G24 **15/18**, `tool-loop` `0/3`, others `3/3`, pilot **5/6**, batch
    wall `627.259 s`; G26 `install` `25.801 s`, `start` `56.277 s`). In G15, the initial attempt
    ([`g15-20261106T061220Z-57a97f.json`](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/receipts/g15-20261106T061220Z-57a97f.json))
    failed because after the mid-generation engine kill the first recall wrote the interrupted essay (`11,178` output
    tokens, no nonce), while the diagnostic second recall returned the nonce (`126` tokens) and the idle-kill recall and
    client-abort control both passed; the owner-approved complete G15 rerun (`06:41–06:44Z`, `start, g15, stop` at
    `b812df9`,
    [`g15-20261106T064239Z-02cfa4.json`](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/receipts/g15-20261106T064239Z-02cfa4.json))
    passed with the cut turn ending as an error and both post-kill recalls returning the nonce (`58` and `28` output
    tokens, `29.3 s` and `29.2 s` recall walls). Across `v0.2.11`, this first recall after the mid-generation kill
    failed in 3 of 6 G15 runs (RTX 5090 131K twice and PRO DFlash2 once) and passed in the other three (PRO batch-MTP,
    RTX 5090 262K, pair DFlash2), with identical cut-turn stop text across versions. On the `v0.2.11` batch-MTP
    rollback chain (`9c6318b`), all 14 measured gates passed on the first run (G10 `127.23 GiB` available RAM and
    `81.73 GiB` commit headroom of `219.70 GiB`, `74,918 MiB` GPU memory; G13 `0` non-loopback / `9,365` ETW events; G15
    kill recall `45.4` and `44.5 s`; G16 / G20 / G21 `31.1 / 30.9 / 31.4 s`, lowest available RAM `118.42 GiB` in G18L;
    G17 near-limit task `25.8 s`; G19 `8,192 MiB` cache, 35 parks; G24 **16/18**, `tool-loop` `1/3`, others `3/3`, pilot
    **5/6**, batch wall `549.360 s`; G26 `install` `21.603 s`, `start` `52.855 s`). On the comparison-only PRO
    `UD-Q4_K_XL` screen (`win11-rtxpro6000-ud-q4kxl-262k-slots4-batchmtp-pledirect-parking-strata0.2.11-omp18.16.0`,
    four shards, `111,334,654,784` bytes fetched and verified on `E:` with `86.6 GiB` free after the screen; engine
    `0.1.57` printed `a model with K-quant experts (Unsloth UD-Q4/Q5/Q6_K_XL) reads its prompt on llama.cpp's MMQ
    kernels` and loaded `strata_kq.dll (STRATA_MMQ_KQ=1)`, so the K-quant prompt kernels were active on Windows), the
    report-only three-pair cold-start screen (`06:45–07:24Z`, `tuple-0211-pro-udq4-20261106T064547Z-20261106T0724Z`)
    against the `v0.2.11` IQ3_S batch-MTP profile was slower in every measured workload: `B/A` by depth (`0 / 8K / 32K /
    100K`) was cold single-request TTFT `1.243 / 1.267 / 1.195 / 1.168`, prefill `0.799 / 0.789 / 0.835 / 0.855` and
    decode `0.899 / 0.915 / 0.883 / 0.848` (Rule-4 decode at 32K `0.883`; warm 32K repeat TTFT `1.003`, prefill `0.961`,
    decode `0.894`), total output throughput `w2` `c1 0.844`, `c2 0.766`, `c4 0.731` and `w3` `c4 0.815`, TTFT p50 `w2`
    `c1 1.211`, `c2 1.235`, `c4 2.490` and `w3` `c4 1.188`, and TPOT p50 `w2` `c1 1.159`, `c2 1.308`, `c4 1.324` and `w3`
    `c4 1.216`; it stays comparison-only (never a main chain or current profile, with no CI or campaign row, and any
    switch would still need Terminal-Bench).
  - **RTX 5090 262K default and 131K kept G15 failures (`9c6318b`, published in `8b4d24a` and `8f94b85`):** on the 262K
    default chain, all 14 measured gates passed (G10 `13.47 GiB` available RAM and `20.30 GiB` commit headroom of
    `85.15 GiB`, `30,776 MiB` GPU memory; G13 `0` non-loopback / `6,493` ETW events; G15 kill recall `18.3` and `17.9 s`;
    G16 / G20 / G21 `18.5 / 19.0 / 19.3 s`, lowest available RAM `8.57 GiB` in G18L; G17 100K cold prefill `11,769 ms`
    and near-limit task `29.3 s`; G19 `4,352 MiB` cache, 17 parks; G24 **17/18**, `tool-loop` `2/3`, others `3/3`, pilot
    **6/6**, batch wall `843.136 s`; G26 `install` `11.880 s`, `start` `22.331 s`). On the `v0.2.11` 131K draft, G10–G14,
    G16–G21, G24 (**15/18**, `tool-loop` `0/3`, pilot **6/6**, batch wall `758.318 s`) and G26 (`install` `12.356 s`,
    `start` `35.926 s`) passed, while G15 failed in the main chain
    ([receipt](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.11-omp18.16.0/receipts/g15-20261106T042306Z-1bd536.json))
    and again in the owner-approved complete rerun
    ([receipt](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.11-omp18.16.0/receipts/g15-20261106T051727Z-74b8db.json));
    both failures are retained and 131K stays on `v0.2.10`.
  - **Pair DFlash2 (`772a418`, published in `ba574d5`) and G13 rerun (`611c342`, published in `3144675`):** after the
    pair `df2` measurement start confirmed engine `0.1.57` stage order `[1, 0]` (`19.41 / 17.90 GiB` expert caches on the
    RTX 3090 / RTX 4090 at pinned split 24; admitted to `STAGE_ORDER_REVIEWED_ENGINES` in `772a418`), the requalification
    chain passed G10–G12 and G14–G26 (G10 `66.35 GiB` available RAM and `28.70 GiB` commit headroom of `135.69 GiB`,
    `[22,892, 23,000] MiB` GPU memory on cards `1, 0`; G15 kill recall `46.9` and `44.3 s`; G16 / G20 / G21 `40.5 / 40.5 / 40.8 s`,
    lowest available RAM `57.63 GiB` in G18L; G17 100K cold prefill `25,946 ms` and near-limit task `61.1 s`; G19
    `8,192 MiB` cache, 12 parks; G24 **15/18**, `tool-loop` `0/3`, others `3/3`, pilot **5/6**, batch wall `896.425 s`;
    G26 `install` `37.002 s`, `start` `52.578 s`). In G13, the initial attempt
    ([receipt](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.11-omp18.16.0/receipts/g13-20261106T035408Z-94c443.json))
    failed only because OMP declined the forced compaction six times (`"would not reduce context"`) after the gate's
    one-line tool note left ~200 tokens of history; commit `611c342` grew the note to 160 lines (~3K tokens, above OMP's
    1,000-token `keepRecentTokens`), and the complete rerun (`start, g13, stop`,
    [receipt](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.11-omp18.16.0/receipts/g13-20261106T043454Z-8c6c25.json))
    passed with two compactions and `0` non-loopback events among `3,436` attributed ETW events.
  - **Host-free receipts (`G00–G06`, `fba7d65`) and Studio → PRO routes G23:** `G00` and `G06` bind to `d2877e3` and
    hosted CI run `42168098090` on pull request #77, and `G01–G05` bind to the 1,015-test host-free suite at `d2877e3`.
    On the Studio `v0.2.11` DFlash2 current route (`06:34–06:37Z`), G23 passed at `b812df9`
    ([receipt](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/receipts/89cd7d3991b843d195f2d1b4624e00ac.json),
    published in `f3a8a77`): missing key refused before launch, wrong key 401, health RTT `6.0–10.1 ms`, stream TTFT
    **0.270 s**, tunnel drop failing the in-flight turn with prior transcript preserved, nonce recall from transcript
    replay after tunnel reopen (`1.83 s`), client restart (`1.11 s`) and verified server restart (`2.34 s`, changed
    server instance) all true, plus a one-turn `launch-omp` smoke answering `ROUTE OK` with owned stop; on the Studio
    `v0.2.11` batch-MTP rollback route, G23 passed at `9c6318b`
    ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/receipts/4fc016a3ebff4f41b89bd69189b938e0.json),
    published in `8b97dc4`): RTT `5.3–6.5 ms`, stream TTFT **0.174 s**, recalls `2.24 / 1.10 / 2.30 s`, and `ROUTE OK`
    smoke.
- **Restorations.**
  - RTX 5090 ([262K restored-state](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.11-omp18.16.0/restored-state.json),
    [131K restored-state](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.11-omp18.16.0/restored-state.json)):
    three WSL-down fleet windows (production NInfer down about `02:49–03:30Z` for install + A/B, where `fleet return`
    failed closed with `docker.exe exited 128`, the owner's pinned relaunch recreated the container, retired controller
    state was kept, and the host commissioned at generation `1` with health `200`; about `03:47–04:56Z` for both chains,
    returning via `fleet return` at generation `3`; and about `05:14–05:25Z` for the 131K G15 rerun, returning via
    `fleet return` at generation `5` with health `200`, tasks `Ready` and pause markers removed after the host supervisor
    reprovisioned the lane distro's WSL integration before each return).
  - PRO ([DFlash2 server](../releases/win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/restored-state.json),
    [DFlash2 route](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/restored-state.json),
    [batch-MTP server](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0/restored-state.json),
    [batch-MTP route](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/restored-state.json)):
    across the five qualification host-lock windows (`02:49–03:26Z` version A/B, `03:47–04:17Z` batch-MTP chain + route
    G23, `04:17–04:53Z` DFlash2 install + A/B, `06:05–06:37Z` DFlash2 chain + route G23, `06:40–06:44Z` DFlash2 G15
    rerun; `96af37e`), the pruning host-lock window (`05:01–05:02Z`, pruning seven old IQ3_S roots with the owner's
    approval, `E:` `115.5 → 202.5 GiB` free), and the two `UD-Q4_K_XL` host-lock windows (`05:02–06:05Z` download stopped
    before install when the download fell from ~35 MB/s to 2.8 MB/s, with the remaining shards fetched by a separate
    fetch-only process `06:08–06:35Z` beside the DFlash2 chain window, and `06:45–07:24Z` install + comparison screen,
    leaving the `UD-Q4_K_XL` root installed on `E:` with `86.6 GiB` free), every window began and ended idle with both
    optical character recognition (OCR) tenant containers exited as found, no user signed in, and all `omp-strata` roots
    stopped with GPU at `433 MiB` idle
    (`178.4–179.1 GiB` available RAM).
  - Pair ([DFlash2 restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.11-omp18.16.0/restored-state.json)):
    four exclusive host-lock windows (stage-order measurement `02:45–03:07Z`, version A/B `03:17–03:37Z`, DFlash2 chain
    `03:47–04:30Z`, complete G13 rerun `04:32–04:37Z`), after pruning three `v0.2.8`/`v0.2.9` roots with the owner's
    approval (`C:` `94.8 → 128.7 GiB` free); each start and end census found no user session, no engine process and idle
    GPUs (`186 MiB` on the display-attached RTX 4090 and `0 MiB` on the RTX 3090, `120.7–120.9 GiB` available RAM).

## Update, 2026-11-03: Strata v0.2.10 with OMP 18.16.0 qualifies on every host and the Studio route

- **Owner decisions (verbatim answers and approvals, 2026-11-03).**
  - Scope, DFlash2 arm and acceptance rule: qualify every lane (`rtxpro6000-win-a`, `rtx5090-win-a` 262K default and
    131K alternative, `rtx3090-win-a` pair) and the Mac Studio route on stock Strata `v0.2.10` (engine `0.1.56`) + stock
    OMP `18.16.0`, including one WSL-down fleet window on `rtx5090-win-a`; add a pair DFlash2 arm
    (`win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0`,
    pinning `strata.drafting: "dflash2"` and dropping `--pipeline-windows 2`) with a pre-registered **+3% decode** bar
    against `env86g` `v0.2.10`; make a lane current when every gate passes and no paired cold-start A/B metric regresses
    more than **5%** (`throughput/decode >= 0.95`, `latency <= 1.05`); and file no upstream issue now.
  - Measurement resolution floor (2026-11-03): first-SSE-frame timings and latencies under 1 ms are reported, not gated
    (sub-millisecond resolution floor); each lane's strict first verdict is retained beside its final verdict (`strict
    first verdict pass=False` on the PRO, RTX 5090 262K and pair `env86g` version A/Bs; after applying the resolution
    floor, `final verdict pass=True` on RTX 5090 262K and pair `env86g`, `pass=False` on the PRO and on the pair DFlash2
    vs `env86g` A/B).
  - PRO concurrent-TTFT override (~19:50Z: `"Override: chain + G23"`): after the PRO `v0.2.10` vs `v0.2.9` `kvvram-envpg`
    paired cold-start A/B raised decode +3.9% to +6.2% with aggregate throughput parity (`w2` `0.969–1.008`, `w3` `1.032`)
    and identical startup lines (`24,576` expert-cache slots, prompt path borrows `5,542`), but missed the 5% rule on
    concurrent short-prompt (`w2` 1,000-token) TTFT (`w2/c2` TTFT p50 `1.052` and p95 `1.136`, per-pair p95
    `1.127 / 1.137 / 1.144`; `w2/c4` TTFT p50 `1.326`, per-pair `1.559 / 1.524 / 0.981`, while `w2/c4` TTFT p95 was
    `0.988` and `w3/c4` 32K TTFT p50/p95 was `0.976 / 0.968`), the owner overrode that regression so the PRO chain and
    Studio route G23 proceed; the regression is accepted and recorded, not hidden.
  - Pair DFlash2 burstiness override (~21:28Z: `"Run chain, make DFlash2 current"`): after the pair DFlash2 (`df2`) vs
    `env86g` (`pw2`) `v0.2.10` paired cold-start A/B met the owner's +3% decode bar at every depth (**+8.2%** at 8K,
    `1.082`; **+9.3%** at 100K, `1.093`; **+10.1% / +13.6% / +7.7%** at `0 / 32K / warm-32K`; `1.104 / 1.164` on queue
    requests 0 / 1; TTFT at 8K–100K `0.955–0.980`; `w1` throughput `1.001`, `w3` `1.033`) while missing the 5% rule on
    output-burst metrics (`w3` longest stall between tokens `max_gap` p50/p95/max `1.112 / 1.078 / 1.075`, p95 gap between
    output events `1.122–1.170` at every depth, a queued request's prefill `0.802` / prompt time `1.227`, and empty-prompt
    TTFT `1.052`, caused by DFlash2 emitting verified windows of up to 6 tokens so output arrives in larger bursts), the
    owner approved running the DFlash2 requalification chain and making DFlash2 current on the pair, with `env86g` `v0.2.10`
    (`pw2`) as its qualified rollback.
- **Qualified selections and rollbacks (`e8dffe9`–`f115173`).** Stock Strata `v0.2.10` (annotated tag
  `db0500a53119a349fa44497099d6e28a83ded34a` → commit `ffa80d73133ea5c548aefe57889a16e8085a938f`, published
  `2026-11-02T23:52:47Z`, release `432079269`), Windows CUDA 13 engine component `0.1.56` (`06698c674673+cuda13.0`,
  `strata-engine-0.1.56-windows-x86_64-cuda-cuda13.tar.gz`, `627,806,827` bytes, SHA-256
  `5336671c55bc1b819d076104608522147227001d1711378f35ea5d524bc866ec`), and stock OMP `18.16.0`
  (`650f3a108229ee11bf68ba3377f4e8c3391cd424`, request path byte-identical to `18.15.0`;
  [UPSTREAM.md](UPSTREAM.md#strata-v0210-setup-review-component-engine)):
  - PRO (`rtxpro6000-win-a`) **current**:
    `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0` (fingerprint
    `29464f66c3d4e692d7fe779507f492d48044b7d27f610abaa0ec387da5e6535a`;
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0/qualification.json)),
    `tests/candidate.py` `CURRENT`, rolling back to
    `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.9-omp18.15.0` (the `v0.2.9`
    `slots4-batchmtp-pledirect-parking` base profile moves to earlier qualified history).
  - RTX 5090 (`rtx5090-win-a`) 262K **default**:
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.10-omp18.16.0` (fingerprint
    `9e7738f3a3e20a2eddd34e4da95c38cca6df50025e6fdbee8f82685847359563`;
    [manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.10-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.10-omp18.16.0/qualification.json)),
    rolling back to `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.9-omp18.15.0` (the `v0.2.9`
    `coder-iq1m-262k` base profile moves to earlier qualified history).
  - RTX 5090 (`rtx5090-win-a`) 131K **qualified alternative**:
    `win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0` (fingerprint
    `4e1877a9e638609235bc592984a49ce2e9d1b8d31f7a5f4adef581177414160c`;
    [manifest](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0/qualification.json)), rolling back to
    `win11-rtx5090-coder-iq1m-131k-strata0.2.9-omp18.15.0` (`v0.2.8` 131K moves to earlier qualified history).
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current** (stock DFlash2 drafter):
    `win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0`
    (fingerprint `555d7d258e11af0b9818d51c79fd461a90a2643c3d73ff222a7e60f267535082`;
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/qualification.json)),
    rolling back to its qualified `v0.2.10` `pw2` `env86g` MTP sibling
    `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0`
    (fingerprint `546036d88eb5d9439c8c107dfcfb6c17f04bfe69fdba9757b41e21a880c1ac61`;
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/qualification.json);
    the `v0.2.9` `env86g` and `v0.2.9` split-24 trim + PLE-direct base profiles move to earlier qualified history).
  - Mac Studio → PRO route **current**:
    [`routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0.json`](../routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0.json)
    (route fingerprint `976f9208ad60adcb3f2b0db71146d9e26ae585af786b437066d788f0bcfd93f9`;
    [manifest](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0/qualification.json)),
    whose member `rtxpro6000-win-a` pins the PRO `v0.2.10` `kvvram-envpg` profile and `members[0].server_fingerprint`
    `29464f66c3d4e692d7fe779507f492d48044b7d27f610abaa0ec387da5e6535a` on local port `18191`, rolling back to
    [`routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0.json`](../routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0.json)
    (the `0.2.9` batch-MTP + PLE-direct base route moves to earlier qualified history).
- **Paired cold-start A/Bs, gates, kept failures with complete-gate reruns, and G24 coding evaluation**
  ([measurements](MEASUREMENTS.md#strata-v0210-windows-2026-11-03-stock-omp-18160)):
  - **RTX 5090 262K (`v0.2.10` vs `v0.2.9` `kvvram-kvgrow-envg`):** passed (`final verdict pass=True`, `strict first
    verdict pass=False` on 13 sub-resolution metrics; `w1` 512/512 throughput `1.033 [1.051, 1.025, 1.022]`, `w3` 32K
    `1.013`, decode `+1.2%` to `+3.6%`, TTFT `0.936–1.020`, cold-start ready `31.2–35.2 s` vs `20.1–25.2 s`). In the
    requalification chain at `9a06ec1` (`08e7032`), G24 scored **18/18** (pilot **5/6**, batch wall `738.713 s`; vs
    `17/18`, pilot `5/6`, `791.111 s` on `v0.2.9`); G16 / G20 / G21 restart readiness was **19.3 / 19.2 / 19.5 s** (lowest
    available RAM `7.82 GiB` in G18L); G10 measured `13.41 GiB` available RAM and `20.31 GiB` commit headroom of
    `85.15 GiB`; G19 sized a `4,352 MiB` automatic conversation cache (22 parks); and G26 passed (`install` `11.686 s`,
    `start` `22.394 s`). On the 131K alternative (`08e7032`), G24 scored **16/18** (`tool-loop` `1/3`, others `3/3`; pilot
    **6/6**, batch wall `741.670 s`; vs `14/18`, pilot `5/6`, `763 s` on `v0.2.9`), with G16 / G20 / G21 readiness
    **18.7 / 18.7 / 18.9 s**, `3,584 MiB` cache (29 parks), G10 `11.52 GiB` available RAM and `18.56 GiB` commit headroom,
    and G26 `install` `10.744 s` / `start` `36.210 s`.
  - **Pair `env86g` (`pw2`, `v0.2.10` vs `v0.2.9`) and stage-order admission (`7b338d9`):** after the pair `env86g`
    measurement start confirmed engine `0.1.56` automatic stage order `[1, 0]` (RTX 3090 first on layers `0–23`, RTX 4090
    last on layers `24–47` at pinned split 24, one engine generation; admitted to `STAGE_ORDER_REVIEWED_ENGINES` in
    `7b338d9`), the paired cold-start A/B passed (`final verdict pass=True`, `strict first verdict pass=False` on 13
    sub-resolution metrics; `w1` throughput `1.020 [1.017, 1.015, 1.028]`, `w3` `1.009 [1.013, 1.010, 1.004]`, TTFT
    `0.979–1.000`, decode `0.996–1.036`, `45.1 s` to ready on all three `v0.2.10` blocks). In the requalification chain at
    `7b338d9` (`9d01e33`), G20 initially failed only on `user_omp_dir_untouched_since_root_created`
    ([receipt](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/receipts/g20-20261103T191639Z-c63bb9.json),
    `55.4 s` restart ready) because another tenant's stock OMP wrote the host user's `~/.omp` between our exclusive holds;
    `837bc89` baselined that check at the requalify run start, and the complete-gate rerun (`start`, `g20`, `stop`,
    [receipt](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/receipts/g20-20261103T204350Z-559436.json),
    published in `e300b27`) passed at **43.2 s** restart ready (G16 `55.3 s`, G21 `55.7 s`; G10 `65.37 GiB` available RAM
    and `27.54 GiB` commit headroom of `135.69 GiB`; G17 near-limit task `59.9 s`; G19 `8,192 MiB` cache, 32 parks; G24
    **16/18**, `tool-loop` `1/3`, others `3/3`, pilot **5/6**, batch wall `1,044.723 s`; G26 `install` `27.021 s`, `start`
    `66.812 s`).
  - **PRO (`v0.2.10` vs `v0.2.9` `kvvram-envpg`) and G14 rerun (`7971a1a`):** under the owner's concurrent-TTFT override,
    the requalification chain at `9a06ec1` (`e300b27`) passed G10–G13 and G15–G26 (G10 `129.12 GiB` available RAM and
    `83.05 GiB` commit headroom of `219.70 GiB`; G16 / G20 / G21 `31.1 / 31.0 / 31.3 s`; G17 near-limit task `25.9 s`;
    G19 `8,192 MiB` cache, 30 parks; G24 **16/18**, `tool-loop` `1/3`, others `3/3`, pilot **5/6**, batch wall `569.579 s`;
    G26 `install` `22.011 s`, `start` `50.268 s`). In G14, the initial attempt
    ([receipt](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0/receipts/g14-20261103T201019Z-78990a.json))
    failed because the third slot-filling stream read its trailing `"(3)"` as `"count to 3"` and stopped after 6 tokens,
    so the fifth request was served instead of queued; `7971a1a` led the prompt with its stream label, and the
    complete-gate rerun (`start`, `g14`, `g14q`, `stop`,
    [receipt](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0/receipts/g14-20261103T213214Z-9417d2.json),
    published in `8b534b8`) passed (`88 ms` generating cancel to idle, `263 ms` queued-drop-then-active-drop to idle,
    `4/4` `g14q`).
  - **Pair DFlash2 (`df2` vs `pw2` `env86g`, both `v0.2.10`):** in three paired cold starts against `pw2` `env86g`
    (`45.0–45.1 s` to ready, `65.65–65.66 GiB` available RAM at ready, `31.4 GiB` startup commit headroom of `135.7 GiB`),
    beat the owner's +3% decode bar at every depth (**+8.2%** at 8K, `1.082 [1.091, 1.080, 1.075]`; **+9.3%** at 100K,
    `1.093 [1.144, 1.076, 1.062]`; **+10.1% / +13.6% / +7.7%** at `0 / 32K / warm-32K`; `1.104 / 1.164` on queue requests
    0 / 1; TTFT at 8K–100K `0.955–0.980`; `w1` throughput `1.001`, `w3` `1.033`), while missing the 5% rule on
    output-burst metrics (`w3` max inter-token gap p50/p95/max `1.112 / 1.078 / 1.075`, p95 inter-event gap `1.122–1.170`
    at every depth, queued prefill `0.802` / prompt time `1.227`, and empty-prompt TTFT `1.052`) because DFlash2 emits
    verified windows of up to 6 tokens. Under the owner's burstiness override (`"Run chain, make DFlash2 current"`), the
    requalification chain on 2026-11-03 (21:45–22:28Z, tooling `837bc89`, published in `1f2d483`, qualified in `8a2c9ec`)
    passed all 14 measured gates, with every start logging stock's
    `[strata] drafting: DFlash2 alone (--draft dflash2, --draft-conf 0.35)` and `strata serve: DFlash2 drafter on`: G24
    scored **17/18** (pilot **5/6**, batch wall **915.637 s** vs `1,044.723 s` on the `pw2` `env86g` rollback; miss:
    `tool-loop` x1 on attempt 3 at `62.1 s`, every other task `3/3`); restart readiness G16 / G20 / G21 was
    **43.1 / 43.2 / 43.4 s** (vs `55.3 / 43.2 / 55.7 s` on `pw2` and `43.5 / 43.6 / 43.9 s` on `v0.2.9` `env86g`; G15
    kill recall `49.0 / 49.2 s` vs `63.2 / 57.7 s` on `pw2`; G17 100K cold prefill `25,910 ms`, `3,860.7 tok/s`, and
    near-limit task **59.0 s** vs `26,765 ms` and `59.9 s` on `pw2`); G10 measured **65.65 GiB** available RAM (minimum
    sampled `65.61 GiB`) and **27.51 GiB** commit headroom of `135.69 GiB` (`[22,892, 23,418] MiB` GPU memory on cards
    `1, 0` vs `65.37 / 65.35 / 27.54 GiB` and `[22,762, 23,160] MiB` on `pw2`); G13 recorded `0` non-loopback events among
    `2,981` attributed ETW events (`9,344` on `pw2`); G19 kept the **8,192 MiB** automatic conversation cache (`25` parks
    in `kept_conversation`, `15` in `automatic_conversation_cache`; kept-conversation `a2` `456 ms` at `20,680 / 20,700`
    reused tokens vs `7,695 ms` cold `a1`; lowest available RAM `56.87 GiB` in G18L vs `56.62 GiB` on `pw2`); G21 measured
    `60.1 GB` peak working set, `109.8 GB` peak private commit and `97.8 GB` root disk (`95.7 GB` on `pw2`); and G26
    passed (`install` `33.144 s`, `start` `74.292 s` vs `27.021 s` and `66.812 s` on `pw2`).
  - **Host-free receipts (`G00–G06`, `6e795bb` on PRO, RTX 5090 262K/131K and pair `pw2`; `1f2d483` on pair `df2`):**
    `G00` and `G06` bind to `74c0ff1` on the four initial `v0.2.10` profiles and `428e1a7` on the pair `df2` profile, and
    `G01–G05` bind to the 948-test host-free suite at `8b534b8` (`29` skipped on the two pair profiles, `4` skipped on
    each single-GPU lane; qualified in `8a2c9ec`, CI matrix updated in `f115173`).
  - **Studio → PRO route G23:** passed on 2026-11-03 at implementation `9a06ec1`
    ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0/receipts/2a07609cb1f0410fa8d650ec59ee891f.json),
    published in `e300b27`): missing key refused before launch, wrong key 401, health RTT 21.9–24.4 ms, stream TTFT
    **0.219 s**, tunnel drop and reopen (0.82 s), client restart (0.67 s) and verified server restart (1.41 s, changed
    server instance) recovery all true, plus a one-turn `launch-omp` smoke answering `ROUTE OK` with owned stop.
- **Restorations.**
  - RTX 5090 ([262K restored-state](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.10-omp18.16.0/restored-state.json),
    [131K restored-state](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.10-omp18.16.0/restored-state.json)):
    ran one WSL-down fleet window (production NInfer down about 17:54–19:36Z); when the fleet return script failed closed
    after the host supervisor restarted Docker Desktop and provisioned WSL integration at 19:32Z, the owner's pinned
    relaunch recreated the production container with the same image and configuration, retired controller state was kept,
    and the host recommissioned in `Fleet` at generation 1 with authenticated health 200 and `unless-stopped` restart
    policy.
  - PRO ([server](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0/restored-state.json),
    [route](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0/restored-state.json)):
    across three exclusive host-lock windows (install + A/B 17:53–18:29Z, requalify chain + Studio G23 20:05–20:48Z, G14
    rerun 21:31–21:33Z), both unrelated optical character recognition (OCR) tenant containers stayed exited as found; no
    console user session before or after; all Strata processes stopped, GPU at 433 MiB idle (179.5 GiB available RAM).
  - Pair ([`env86g`](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/restored-state.json),
    [DFlash2](../releases/win11-rtx3090-rtx4090-iq3s-262k-df2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.10-omp18.16.0/restored-state.json)):
    six exclusive host-lock windows (stage-order measurement 17:55–18:19Z, `env86g` A/B 18:26–18:46Z, `env86g` chain
    18:53–19:41Z, DFlash2 install + A/B 19:47–20:27Z, `env86g` G20 rerun 20:41–20:45Z, DFlash2 chain 21:44–22:29Z),
    serialized with another tenant's exclusive GPU work between them; each start and end census found no user session,
    no engine process and idle GPUs (180 / 0 MiB at the end, 120.2 GiB available RAM), with both `v0.2.10` roots
    stopped.

## Update, 2026-11-02 (evening): the v0.2.9 tuning profiles on the PRO and RTX 5090 and the Studio's tuned route qualify

- **Owner decisions (verbatim answers, 2026-11-02).**
  - Window and preparation approvals: `"All three hosts"` for tuning and `"Prepare both for Terminal-Bench"` for the two
    PRO model candidates (~12:15Z), and `"When the kit is ready today"` for the `rtx5090-win-a` window (~15:20Z).
  - Qualification and default selection (~21:50Z) and pair override (~23:20Z): `"Qualify and make current"` for the PRO
    variant, its Mac Studio route and the RTX 5090 262K variant, with the 2026-11-02 `v0.2.9` base profiles as their
    rollbacks. For the pair variant, the owner initially pre-authorized qualification (~21:50Z: `"Qualify it in the same
    sweep"`) conditional on passing every pre-registered A/B bar; after it missed the single-request `w1` 512/512 bar
    (`1.039` vs `>= 1.05`) while passing every decode and TTFT bar, the owner overrode that one bar (~23:20Z: `"Yes
    approved: Yes, if you approve an override. There's nothing in the pair profile to fix."`) and approved running the
    requalification chain on 2026-11-03 so the real gates decide.
- **Qualified selections, rollbacks and drafts (`7411d03`, `cbe3ada`, `61250a9`, `e347fb6`, `f3fed60`, `e281687`, `acd7549`, `2804c1d`, `d05f660`, `343fab3`, `b802d5f`, `b770db0`; pair override `d0a1254`, `f7f82aa`, `6b972fa`, `1f699b4`, `8bbf9a8`, `98d8c32`).**
  Same component tuple as the morning 2026-11-02 qualification: stock Strata `v0.2.9` (engine `0.1.55`) with stock OMP
  `18.15.0`; every change is a stock engine or setup option pinned in a new profile id:
  - PRO (`rtxpro6000-win-a`) **current**:
    `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.9-omp18.15.0` (fingerprint
    `c18797cf221bccc0d86dc0af3e3c9c082990b0b3949b39f32b9701b1ddbcaa89`;
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.9-omp18.15.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.9-omp18.15.0/qualification.json)),
    now `tests/candidate.py` `CURRENT`. Pins the 2026-11-02 PRO 262K `slots4-batchmtp-pledirect-parking` choices plus
    `strata.engine_env` with stock `serve/server.py`'s Linux-only nine-switch parallel-slot stack (`PARALLEL_STACK_ENV`)
    and two-switch GDN tensor-core prompt stack (`GDN_STACK_CUDA`), and `setup_args.kv_streaming: "off"`
    (`--kv-streaming off`, keeping KV in VRAM and dropping `--kv-resident 32768`; 78 GiB available-RAM start floor).
  - PRO **rollback**: `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0` (the morning
    2026-11-02 `v0.2.9` base profile; the `v0.2.8` batch-MTP profile moves to earlier qualified history in its ledger).
  - RTX 5090 (`rtx5090-win-a`) 262K **default**:
    `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.9-omp18.15.0` (fingerprint
    `d28141f5a51d668194ad41b59f3239811a09f923a6914bd4dd73717ae8e44c57`;
    [manifest](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.9-omp18.15.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.9-omp18.15.0/qualification.json)).
    Pins the 2026-11-02 RTX 5090 262K choices plus `strata.engine_env` `gdn_stack` (`GDN_STACK_CUDA`),
    `setup_args.kv_streaming: "off"` (`--kv-streaming off`, lowering the setup-derived available-RAM start floor from
    36 GiB to 34 GiB) and `strata.kv_grow: true` (`--kv-grow`). Operating condition unchanged: Docker Desktop and WSL
    (which run the production NInfer container) must be stopped, and after WSL restarts that container is recreated by
    the owner's pinned relaunch script and re-registered with the owner's fleet controller (a WSL-up start was refused
    at 7.3 GiB available RAM while another of the owner's agents held host memory; untested on an idle host).
  - RTX 5090 262K **rollback**: `win11-rtx5090-coder-iq1m-262k-strata0.2.9-omp18.15.0` (the morning 2026-11-02 `v0.2.9`
    base profile; the `v0.2.8` 262K profile moves to earlier qualified history in its ledger). The unpinned-GDN fallback
    draft `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-strata0.2.9-omp18.15.0` (fingerprint
    `884d940cdba61b52e4201a821f87982045891a00620490704e54f9e95c462b4d`) was prepared and never installed. The 131K
    qualified alternative (`win11-rtx5090-coder-iq1m-131k-strata0.2.9-omp18.15.0`, rolling back to
    `win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0`) is unchanged.
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current** (qualified 2026-11-03 under the owner's override):
    `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.9-omp18.15.0`
    (fingerprint `45363f01e58127f3065340c861da826e868d7624737c13d1a89370fda5ffab3f`;
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.9-omp18.15.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.9-omp18.15.0/qualification.json)).
    Pins the 2026-11-02 pair `roles-split24-trimweights-pledirect-parking` choices plus `strata.engine_env` with the
    engine's `sm_86` default table (`sm86_table`, skipped by default on the mixed `sm_86` + `sm_89` pair;
    [Niko1221/Strata#3313](https://github.com/Niko1221/Strata/issues/3313)) and stock `gdn_stack` (`GDN_STACK_CUDA`).
  - Pair **rollback**:
    `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.9-omp18.15.0`
    (the morning 2026-11-02 `v0.2.9` base profile; the `v0.2.8` split-24 trim profile
    `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.8-omp18.14.0`
    leaves the CI matrix and moves to earlier qualified history in its ledger).
  - Mac Studio → PRO route **current**:
    [`routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0.json`](../routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0.json)
    (route fingerprint `eb9ed6b98add6c219e5c14ca4048fe1ed86443c4931b1618ea88732de18718fc`;
    [manifest](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0/qualification.json)),
    whose member `rtxpro6000-win-a` pins the PRO current profile and `members[0].server_fingerprint`
    `c18797cf221bccc0d86dc0af3e3c9c082990b0b3949b39f32b9701b1ddbcaa89` on local port `18191`, rolling back to
    [`routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0.json`](../routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0.json)
    (which pins the PRO `v0.2.9` base rollback; the `0.2.8` batch-MTP route moves to earlier qualified history).
  - PRO model candidates:
    `win11-rtxpro6000-ud-iq4xs-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0` and
    `win11-rtxpro6000-nvfp4-qad-262k-slots4-batchmtp-strata0.2.9-omp18.15.0` (with stock PLE in RAM on the hard-disk
    root via `--ple-io stock`) and their Mac Studio routes (`client-rtxpro6000-262k-ud-iq4xs-strata0.2.9-omp18.15.0`
    and `client-rtxpro6000-262k-nvfp4qad-strata0.2.9-omp18.15.0`) stay comparison-only drafts; a 30-task Terminal-Bench
    comparison is prepared and has not run.
  - Campaign [`releases/campaigns/v0.2.9.json`](../releases/campaigns/v0.2.9.json) stays as recorded (`complete`),
    `scripts/campaign.py` `LANES` lists the new current variants last (`f3fed60`), and the CI `suite` matrix (`b770db0`,
    updated in `98d8c32` for the pair `env86g` current and `v0.2.9` base rollback rows) runs the eight current and
    rollback server profiles.
  - Risks: GDN tensor-core prompt numerics are not bit-exact upstream, and `strata.engine_env` pins are reviewed per
    engine release (`ENGINE_ENV_REVIEWED_ENGINES`, engine `0.1.55` only;
    [UPSTREAM.md](UPSTREAM.md#stock-engine-environment-v029--0155)), so the next engine needs a fresh review.
- **Cold-start A/B against the v0.2.9 base, gates and G24 coding evaluation.** Each new server ledger has **21 pass, 3 not applicable**
  (G22, G23, G25), with 0 timeouts and 0 protocol counters
  ([measurements](MEASUREMENTS.md#stock-tuning-pins-on-strata-v029-2026-11-02-stock-omp-18150)):
  - **PRO (`slots4-batchmtp-pledirect-kvvram-envpg`):** in three paired cold starts against the `v0.2.9` base, total
    output at 1,000-token prompts (`w2`) rose **+11.3%** at 1 request (`1.113`, 135.82 vs 122.02 tok/s), **+29.3%** at 2
    (`1.293`, 139.32 vs 107.81 tok/s) and **+34.8%** at 4 (`1.348 [1.316, 1.376]`, 156.09 vs 115.81 tok/s), `4 × 32K`
    (`w3`) rose **+13.1%** (`1.131`), single-request TTFT p95 dropped **-19.6%** (`0.804`, 0.439 vs 0.546 s), cold
    decode stayed at `1.000` (depth 0) and **+2.2%** (`1.022`, 326.56 vs 319.56 tok/s at 100K), and stock greedy output
    matched the base byte-for-byte in every block (`ALL IDENTICAL`). In the requalification chain at `acd7549`, G24
    scored **16/18** (pilot **5/6**, batch wall 631.201 s; misses: `tool-loop` x2 on attempts 1 and 3, tying 16/18,
    pilot 5/6, 576.248 s on the `v0.2.9` base rollback); restart readiness G16 / G20 / G21 was **31.0 / 31.0 / 31.3 s**
    (base 35.1 / 35.1 / 39.7 s; G15 kill recall 45.4 / 44.7 s vs 49.4 / 48.7 s); G10 measured **129.57 GiB** available
    RAM and **83.35 GiB** commit headroom of 219.70 GiB (base 112.58 / 81.28 GiB; GPU 74,906 MiB vs 59,712 MiB); G19
    kept the 8,192 MiB automatic conversation cache (34 parks); and G26 passed (`install` 21.3 s, `start` 53.1 s).
  - **RTX 5090 262K (`coder-iq1m-262k-kvvram-kvgrow-envg`):** in three paired cold starts against the `v0.2.9` base with
    Docker Desktop and WSL stopped, cold TTFT dropped **-8.6%** at 32K (`0.914`, 3,924.72 vs 4,291.73 ms) and **-8.9%**
    at 100K (`0.911`, 12,488.78 vs 13,708.09 ms), 100K decode was **-2.7%** (`0.973`, 240.23 vs 246.79 tok/s, above its
    `0.97` bar), 512/512 single-request output (`w1`) rose **+2.5%** (`1.025`), and 32K output (`w3`) rose **+8.4%**
    (`1.084`). After `acd7549` fixed reinstall carry-over of stock config `env` entries, the requalification chain at
    `acd7549` scored G24 **17/18** (pilot **5/6**, batch wall 791.111 s; miss: `tool-loop` x1 on attempt 2, versus
    16/18, pilot 6/6, 840.387 s on the `v0.2.9` base rollback); G16 / G20 / G21 restart readiness was
    **18.7 / 18.6 / 18.9 s** (base 16.6 / 16.7 / 16.8 s; lowest available RAM 8.61 GiB in G17 vs 6.56 GiB on the base);
    G10 measured **13.35 GiB** available RAM and **20.10 GiB** commit headroom of 85.15 GiB (base 10.55 / 17.55 GiB);
    G19 sized a **4,352 MiB** automatic conversation cache (23 parks, vs 3,072 MiB on the base); and G26 passed
    (`install` 12.4 s, `start` 23.9 s).
  - **Pair variant (`roles-split24-trimweights-pledirect-env86g`, qualified 2026-11-03 under the owner's override):**
    in three paired cold starts against the `v0.2.9` base, passed cold decode (**+6.5%** at 8K, `1.065`; **+11.4%** at
    100K, `1.114`) and every TTFT bar (`0.948–0.996`), while missing the pre-registered 512/512 single-request (`w1`)
    bar (`1.039 [1.033, 1.045]` vs `>= 1.05`). After the owner overrode that one bar on 2026-11-02 (~23:20Z), the
    requalification chain on 2026-11-03 (06:45–07:27Z, tooling `d0a1254`, published in `f7f82aa`) passed all 14
    measured gates: G24 scored **15/18** (pilot **5/6**, batch wall **821.8 s** vs 974.9 s on the `v0.2.9` base
    rollback; misses: `tool-loop` x3 on attempts 1, 2 and 3, matching the base's 15/18 with `tool-loop` x3 and pilot
    5/6); restart readiness G16 / G20 / G21 was **43.5 / 43.6 / 43.9 s** (base 55.4 / 55.5 / 55.6 s; G15 kill recall
    50.1 / 47.1 s vs 63.5 / 58.9 s; G17 100K cold prefill 26,582 ms and near-limit task 59.8 s vs 26,865 ms and
    60.4 s); G10 measured **65.68 GiB** available RAM (minimum sampled 65.62 GiB) and **27.77 GiB** commit headroom of
    135.69 GiB (base 65.67 / 65.64 / 27.74 GiB; GPUs 22,762 / 23,166 MiB on both); G19 kept the **8,192 MiB** automatic
    conversation cache (23 parks vs 20; kept-conversation `a2` 499 ms vs 7,899 ms cold `a1`, base 466 ms vs 7,950 ms;
    lowest available RAM 56.47 GiB in G18L vs 56.96 GiB); and G26 passed (`install` 29.7 s, `start` 70.4 s vs 25.9 s and
    54.5 s on the base).
  - **Host-free receipts (`G00–G06`, `343fab3` on PRO and RTX 5090; `1f699b4` on the pair):** `G00` binds to `f3fed60`;
    on the PRO and RTX 5090, `G01–G05` bind to the 903-test host-free suite at `d05f660` (`4` skips on each single-GPU
    lane) and `G06` cites green PR #73
    [CI run 41499865044](https://github.com/alphastorm/omp-strata/actions/runs/41499865044) at `d05f660`; on the pair
    `env86g` profile, `G01–G05` bind to the 903-test host-free suite at `6b972fa` (`29` skipped) and `G06` cites green
    PR #74 [CI run 41597184710](https://github.com/alphastorm/omp-strata/actions/runs/41597184710) at `6b972fa`
    (qualified in `8bbf9a8`).
  - **Studio → PRO route G23:** passed on 2026-11-02 at implementation `acd7549`
    ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0/receipts/e433de1953c844e1a8fcd7f3fefe48a0.json)):
    missing key refused before launch, wrong key 401, health RTT 5.5–6.3 ms, stream TTFT **0.172 s** (vs 0.206 s on the
    `v0.2.9` base route), tunnel drop and reopen (0.81 s), client restart (0.67 s) and verified server restart (1.40 s,
    new server instance) recovery all true.
- **Restorations.**
  - PRO ([server](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.9-omp18.15.0/restored-state.json),
    [route](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0/restored-state.json)):
    both OCR containers stayed exited as found; no signed-in user before or after; variant and model-candidate roots
    stopped, port 18090 closed, GPU at 433 MiB idle (180.5 GiB available RAM).
  - RTX 5090 ([restored-state](../releases/win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.9-omp18.15.0/restored-state.json)):
    after the 15:53Z reservation joined a reservation another of the owner's agents had taken at 15:51Z (window scripts
    now require an unreserved controller phase before reserving and refuse a joined reservation), the production NInfer
    container was down 15:51Z / 15:53Z–17:01Z, then recreated and recommissioned in the `Fleet` controller phase at
    generation 1 with authenticated health 200 and `unless-stopped` restart policy at 17:03Z.
  - Pair ([restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-env86g-parking-strata0.2.9-omp18.15.0/restored-state.json)):
    across both the A/B window (2026-11-02 21:45–22:24Z) and the requalification chain window (2026-11-03 06:44–07:28Z,
    after another of the owner's workloads held the host lock 22:25–06:44Z), no user session before or after either
    window; variant root stopped after each window, port 18090 closed, GPUs at 186 MiB on the display-attached RTX
    4090 and 0 MiB on the RTX 3090 (120.3–120.4 GiB available RAM).

## Update, 2026-11-02: Strata v0.2.9 with OMP 18.15.0 qualifies on every host and the Studio route

- **Owner decisions (verbatim answers and approvals, 2026-11-02).**
  - Window and screen approvals: tuple `v0.2.9` + `18.15.0` (`"latest stable of both"`); PRO
    `"Full: A/B + chain + arms + G23"` (the host's two unrelated optical character recognition (OCR) containers left
    exited as found); pair window scheduled before the owner's queued NInfer job on `rtx3090-win-a`; RTX 5090
    `"Tonight"` window after the owner's NInfer window with Docker Desktop and WSL stopped and production NInfer
    downtime authorized; comparison-only model screens for `UD-IQ4_XS` on the PRO
    and pair, `NVFP4-QAD` on the PRO, and `DeepSeek V4.1 IST-DAS 2.25` on the PRO.
  - Qualification and follow-up approvals: `"Push, PR, qualify on green CI"` (PR #72; hosted
    [CI run 41457827645](https://github.com/alphastorm/omp-strata/actions/runs/41457827645); qualification commit
    `4bb634d`), removing the `v0.2.3` RTX 5090 integration roots on `rtx5090-win-a`, and follow-up work packages (not
    part of the current profiles) to pin the comparison-only `v0.2.9` feature-arm winners on all three hosts and prepare
    `UD-IQ4_XS` and `NVFP4-QAD` for his Terminal-Bench run.
- **Qualified selections and rollbacks (`6fec79d`, `8002c77`, `276bbaa`, `4bb634d`, `fa57d8c`).** All five `v0.2.9`
  (engine `0.1.55`) + OMP `18.15.0` candidates qualify and become current, rolling back to their `v0.2.8` (engine
  `0.1.54`) + OMP `18.14.0` predecessors (`v0.2.7` + OMP `18.13.2` on the RTX 5090 and the earlier `v0.2.8` variants on
  the PRO, pair and Studio route move to earlier qualified history):
  - PRO (`rtxpro6000-win-a`) **current**:
    `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0` (fingerprint
    `00bc4e0d5370c9f8438dedc095668c7c03cf57605262f6fad2e2aea390d4bc79`;
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0/qualification.json)),
    now `tests/candidate.py` `CURRENT`, rolling back to
    `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0`.
  - RTX 5090 (`rtx5090-win-a`) **default**:
    `win11-rtx5090-coder-iq1m-262k-strata0.2.9-omp18.15.0` (fingerprint
    `bf4f1a94783ec0dd4fa2835bff79f135254bfe2a3d1eef1329b54692cdd2c580`;
    [manifest](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.9-omp18.15.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.9-omp18.15.0/qualification.json)), rolling back to
    `win11-rtx5090-coder-iq1m-262k-strata0.2.8-omp18.14.0`. Requires Docker Desktop and WSL stopped for its unchanged
    36 GiB start floor, with the production NInfer container recreated and re-registered after WSL restarts.
  - RTX 5090 (`rtx5090-win-a`) **qualified alternative**:
    `win11-rtx5090-coder-iq1m-131k-strata0.2.9-omp18.15.0` (fingerprint
    `82c7d990060408e7be7847a8087eeeea2a8676fd812d172188037ba3f0a0e9f0`;
    [manifest](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.9-omp18.15.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.9-omp18.15.0/qualification.json)), rolling back to
    `win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0`.
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current**:
    `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.9-omp18.15.0`
    (fingerprint `f047ce69d596a00b1776292187fa2d13e98c682654c323487d069c09cfe73527`;
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.9-omp18.15.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.9-omp18.15.0/qualification.json)),
    rolling back to
    `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.8-omp18.14.0`.
  - Mac Studio → PRO route **current**:
    [`routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0.json`](../routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0.json)
    (route fingerprint `d647865808eb4bb148977a9478f47e39bac1366680758691598f6f87420bc34a`;
    [manifest](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0/qualification.json)), whose
    member `rtxpro6000-win-a` pins the PRO `v0.2.9` current profile and `members[0].server_fingerprint`
    `00bc4e0d5370c9f8438dedc095668c7c03cf57605262f6fad2e2aea390d4bc79` on local port `18191`, rolling back to
    [`routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0.json`](../routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0.json)
    (the `0.2.8` `slots4-parking` route moves to earlier qualified history).
  - Campaign [`releases/campaigns/v0.2.9.json`](../releases/campaigns/v0.2.9.json) is `complete` across all five rows
    (`4bb634d`), and the CI `suite` matrix (`fa57d8c`) runs the eight current `v0.2.9` and rollback `v0.2.8` server
    profiles.
- **Version A/B, gates and G24 coding evaluation per lane versus v0.2.8.** Cold-start version A/B (`A B B A A B`, where
  `A` is the `v0.2.8` current root and `B` is the `v0.2.9` root) showed `par_analyze` aggregate output `tok/s` `B/A`
  ratios of **0.996–1.012** on the PRO, **0.999–1.001** on the RTX 5090 262K and **1.003** on the pair, with overlapping
  `perf_probe` TTFT and decode ranges (the initial ready-time gap on the freshly installed PRO and RTX 5090 roots came
  from cold Windows file cache and disappeared once file-cache-warm: 35.1 s in G16/G20 on the PRO and 16.6–16.8 s in
  G16/G20/G21 on the RTX 5090 262K). Every current server ledger has **21 pass, 3 not applicable** (G22, G23, G25), with
  0 timeouts and 0 protocol counters
  ([measurements](MEASUREMENTS.md#strata-v029-windows-2026-11-02-stock-omp-18150)):
  - **PRO (`slots4-batchmtp-pledirect`):** G24 scored **16/18** (pilot **5/6**, batch wall 576.248 s; misses:
    `tool-loop` x2 on attempts 2 and 3) versus **15/18** (pilot 6/6, 634.630 s) on `v0.2.8`; main chain at tooling
    `6fec79d`, G10 112.58 GiB available RAM and 81.28 GiB commit headroom of 219.70 GiB, G16/G20 restart readiness
    35.1 s (G21 39.7 s), G19 8,192 MiB cache (28 parks), G26 in a second root (`install` 21.4 s, `start` 56.9 s).
  - **RTX 5090 262K (default):** G24 scored **16/18** (pilot **6/6**, batch wall 840.387 s; misses: `tool-loop` x2 on
    attempts 1 and 2) versus **17/18** (pilot 6/6, 864.890 s) on `v0.2.8`; main chain at `6fec79d` with Docker Desktop
    and WSL stopped, G10 10.55 GiB available RAM and 17.55 GiB commit headroom of 85.15 GiB, G16/G20/G21 restart
    readiness 16.6–16.8 s (lowest available RAM 6.56 GiB in G17), G19 3,072 MiB cache (21 parks), G26 (`install` 10.9 s,
    `start` 19.8 s).
  - **RTX 5090 131K (qualified alternative):** G24 scored **14/18** (pilot **5/6**, batch wall 762.536 s; misses:
    `tool-loop` x3, `bugfix-a` x1 on attempt 2) versus **18/18** (pilot 5/6, 967.658 s) on `v0.2.8`; main chain at
    `6fec79d` (ran in the same Docker Desktop/WSL-stopped window as the 262K chain; the profile's 34 GiB start floor
    also allows starting with Docker Desktop and WSL running), G10 12.03 GiB available RAM and 18.78 GiB commit headroom
    of 85.15 GiB, G16/G20/G21 restart readiness 26.8 / 16.1 / 16.3 s (lowest available RAM 7.52 GiB in G17), G19
    3,840 MiB cache (31 parks), G26 (`install` 12.0 s, `start` 35.4 s).
  - **Pair (`roles-split24-trimweights-pledirect`):** G24 scored **15/18** (pilot **5/6**, batch wall 974.881 s; misses:
    `tool-loop` x3) versus **15/18** (pilot 5/6, 941.725 s) on `v0.2.8`; main chain at `8002c77` after admitting engine
    `0.1.55`'s stage order, G10 65.67 GiB available RAM and 27.74 GiB commit headroom of 135.69 GiB, G16/G20/G21 restart
    readiness 55.4–55.6 s (45.1 s in the A/B blocks), G17 near-limit task wall 60.4 s, G19 8,192 MiB cache (30 parks),
    G26 (`install` 25.9 s, `start` 54.5 s).
  - **Host-free receipts (`G00–G06`, `276bbaa`):** `G00` binds to `6fec79d`, `G01–G05` bind to the 866-test host-free
    suite at `2ccea3c` (`4` skips on each single-GPU lane, `29` on the pair), and `G06` cites green PR #72
    [CI run 41457827645](https://github.com/alphastorm/omp-strata/actions/runs/41457827645) at `2ccea3c`.
  - **Studio → PRO route G23:** passed on 2026-11-02 at implementation `6fec79d`
    ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0/receipts/0042355d187c480780d38e7e3ee9b5ee.json)):
    missing key refused before launch, wrong key 401, health RTT 5.7–8.5 ms, stream TTFT 0.206 s, tunnel drop and
    reopen (0.91 s), client restart (1.04 s) and verified server restart (1.51 s, new server instance) recovery all
    true.
- **Admissions, comparison-only feature arms and PRO model screens.** Commit `7ea7f12` admits `v0.2.9`'s multi-GPU
  setup-planning block (slicing off the unreachable replica-profile and HIP four-card sub-statements and checking the
  replica guard against `install.scrubbed_env`); `2a4aae9` pins the NVFP4 conversion recipe per profile and admits
  `v0.2.7+`'s `tools/nvfp4_local_pack.py` (`0fbbf068`); and `8002c77` admits engine `0.1.55`'s stage order after all six
  pair A/B starts parsed `kept_configured` (RTX 3090 first on layers 0–23, RTX 4090 last on layers 24–47 at pinned
  manual split 24). In comparison-only feature arms on the `v0.2.9` roots, enabling stock's Linux-gated parallel stack,
  GDN tensor-core stack and `--kv-streaming off` together on the PRO raised four-concurrent `w2` throughput +35%,
  `4 × 32K` +15% and prefill +15–18% while cutting 32K–100K TTFT 13% and ready time 14% (+17 GiB available RAM); on the
  RTX 5090 262K, GDN cut 8K–100K TTFT 7–9% and `--kv-streaming off --kv-grow` freed +3.25 GiB available RAM at ready; and
  on the pair, setting the engine's `sm_86` defaults + GDN via config `env` raised `w1` +10% and decode +6–14%
  ([Niko1221/Strata#3313](https://github.com/Niko1221/Strata/issues/3313)). On the PRO model screens, `UD-IQ4_XS`
  (273.1 tok/s at 32K, warm turn 1.21 s vs 1.085 s on IQ3_S, 1.115×, quality 2/2) and `NVFP4-QAD` served with PLE in RAM
  (307.4 tok/s at 32K, warm turn 1.96 s vs 1.015 s, 1.931×, quality 2/2; its `--ple-io direct` draft profile
  `win11-rtxpro6000-nvfp4-qad-262k-slots4-batchmtp-pledirect-strata0.2.9-omp18.15.0` was placement-limited on an HDD
  volume and stays an unqualified draft) entered rule 4 of the model-selection plan (32K decode $\ge 25\text{ tok/s}$
  and median warm 32K tool turn $\le 2\times$ same-window IQ3_S), while `DeepSeek V4.1 IST-DAS 2.25` (41.7 tok/s, warm
  turn 9.08 s, 6.801×) did not ([details](MEASUREMENTS.md#model-screens-on-the-pro)). Pinning the feature-arm winners and
  preparing `UD-IQ4_XS` and `NVFP4-QAD` for the owner's Terminal-Bench run are follow-up work packages.
- **Restorations.**
  - PRO ([server](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0/restored-state.json),
    [route](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0/restored-state.json)): both OCR
    containers already exited and left as found; no signed-in user before or after; every `v0.2.9` root and comparison
    engine stopped, port 18090 closed, GPU at 433 MiB idle (180.9 GiB available RAM).
  - Pair ([restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.9-omp18.15.0/restored-state.json)):
    no user session before or after; `v0.2.9` and `v0.2.8` roots stopped, port 18090 closed, GPUs at 186 MiB on the
    display-attached RTX 4090 and 0 MiB on the RTX 3090 (120.6 GiB available RAM).
  - RTX 5090 ([262K](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.9-omp18.15.0/restored-state.json),
    [131K](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.9-omp18.15.0/restored-state.json)): production NInfer
    container down 06:48–08:34Z (UTC, 2026-11-02); recreated by the owner's pinned relaunch script after WSL restart,
    stuck controller state retired (kept), commissioned at a new controller generation at 08:38Z with authenticated
    health 200 and `unless-stopped` restart policy; `v0.2.3` integration roots removed with the owner's approval.

## Update, 2026-10-31: stock v0.2.8 tuning profiles and the Studio batch-MTP route qualify

- **Owner decisions (verbatim answers, 2026-10-31).**
  - Window and admission approvals: `"Draft, then run pair arms"`, `"run everything on the PRO and approved"`,
    `"PRO: admit --batch-mtp + requalify"`, and `"Pair: admit trim + requalify"`.
  - Qualification and default selection: `"Qualify all; make PRO batch-MTP and pair trim current"`.
- **Qualified selections and rollbacks (`0e4912c`, `610be03`, `1afe412`).** Same component tuple as 2026-10-30: stock
  Strata `v0.2.8` (engine `0.1.54`) with stock OMP `18.14.0`; every change is a stock Strata option pinned in a new
  profile id:
  - PRO (`rtxpro6000-win-a`) **current**:
    `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0` (fingerprint
    `9f4a2da58a71a25236c54e177659295a662fcb477a73d868de8133650ffd96ff`;
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0/qualification.json)),
    now `tests/candidate.py` `CURRENT`. Pins yesterday's PRO 262K `slots4-parking` choices plus `--ple-io direct`
    (`strata.ple_io: "direct"`, reading the 26.8 GiB PLE table from the model file instead of making it RAM-resident at
    start) and `--batch-mtp` (`strata.batch_mtp: true`, admitted at `c4956ef`: each of the 4 batch slots gets its own
    MTP drafter state, sharing the drafter weights; stock's own app enables `--batch-mtp` for one card of 24 GB+ with
    2+ slots in `apps/host/server/native-parallel.mjs`, while stock setup never writes it).
  - PRO (`rtxpro6000-win-a`) **qualified alternative**:
    `win11-rtxpro6000-iq3s-262k-slots4-pledirect-parking-strata0.2.8-omp18.14.0` (fingerprint
    `0c5ba5d66d825ca7a68fe7b198ffef0bf586de0abdddb9c368753aef31a21837`;
    [manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-pledirect-parking-strata0.2.8-omp18.14.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-pledirect-parking-strata0.2.8-omp18.14.0/qualification.json)),
    pinning PLE direct reads only (`strata.ple_io: "direct"`, without `--batch-mtp`).
  - PRO **rollback**: `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.8-omp18.14.0` (yesterday's 2026-10-30
    current profile; its root stays installed; the `v0.2.7` PRO profile moves to earlier qualified history in its
    ledger).
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`) **current**:
    `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.8-omp18.14.0`
    (fingerprint `d35781251f4535919b54571def7c36b86cb150f264a82552ae2eefd8be344752`;
    [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.8-omp18.14.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.8-omp18.14.0/qualification.json)).
    Pins yesterday's pair `roles-pledirect` choices plus stock's manual split point 24 (the layer the automatic planner
    chose; `strata.setup_args.layer_split: "24"` beside the unchanged stock roles `--gpu-roles 0=main,1=helper`, RTX
    4090 as Main staged last) and `--trim-stage-weights` (`strata.trim_stage_weights: true`, admitted at `c35254b`: each
    card loads only its own stage's dense weights).
  - Pair **rollback**: `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.8-omp18.14.0`
    (yesterday's 2026-10-30 current profile; the `v0.2.7` pair PLE-direct profile moves to earlier qualified history in
    its ledger).
  - RTX 5090 (`rtx5090-win-a`): unchanged (`win11-rtx5090-coder-iq1m-262k-strata0.2.8-omp18.14.0` default and
    `win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0` qualified alternative, rolling back to their `v0.2.7`
    predecessors).
  - Mac Studio → PRO route **current**:
    [`routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0.json`](../routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0.json)
    (route fingerprint `9dfafc293621e80a7ba8129a652449da465223d8b1d46b84fa9d50728ace8d74`;
    [manifest](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0/qualification.json)), whose
    member `rtxpro6000-win-a` pins the PRO current profile and `members[0].server_fingerprint`
    `9f4a2da58a71a25236c54e177659295a662fcb477a73d868de8133650ffd96ff` on local port `18191`, rolling back to
    [`routes/client-rtxpro6000-262k-strata0.2.8-omp18.14.0.json`](../routes/client-rtxpro6000-262k-strata0.2.8-omp18.14.0.json)
    (which pins the PRO `slots4-parking` rollback; the `0.2.7` route moves to earlier qualified history).
  - Campaign [`releases/campaigns/v0.2.8.json`](../releases/campaigns/v0.2.8.json) stays as recorded (`complete`),
    `scripts/campaign.py` `LANES` ranks variants qualified at the same release by lane order with the current variant
    last (`610be03`), and the CI `suite` matrix (`1afe412`) runs all nine current, qualified-alternative and rollback
    server profiles.
- **Gates, G24 coding evaluation and headline measurements.** Each new server ledger has **21 pass, 3 not applicable**
  (G22, G23, G25), with 0 timeouts and 0 protocol counters
  ([measurements](MEASUREMENTS.md#stock-tuning-pins-on-strata-v028-2026-10-31-stock-omp-18140)):
  - **PRO batch-MTP + PLE-direct (current) and PLE-direct (alternative):** G24 scored **15/18** on each (pilot **6/6**
    on each; batch walls 634.630 s on batch-MTP and 569.254 s on PLE-direct; every miss is `tool-loop`'s known
    exact-money assertion, against 16/18, pilot 5/6, 788.171 s on yesterday's `slots4-parking` rollback; G24 cannot
    rank them). Headline wins: restart readiness G20 **35.0 s** (PLE direct) / **51.5 s** (batch-MTP) versus 88.2 s on
    `slots4-parking`; G16 **51.4 s** on both versus 85.6 s; G15 kill recall **49.5 / 49.2 s** (PLE direct) and
    **49.9 / 50.6 s** (batch-MTP) versus 92.5 / 84.9 s; G10 Windows commit headroom **81.29 GiB** (batch-MTP) and
    **82.79–82.91 GiB** (PLE direct) versus 55.37 GiB of 219.70 GiB; G26 in a new root on batch-MTP (`install`
    1,063.2 s, `start` 58.3 s vs 97.6 s). In back-to-back arms on the qualified root, `--batch-mtp` raised total output
    **+22.5%** at 2 concurrent requests (218.1–219.9 vs 177.6–179.1 tok/s), **+8%** at 4 × 2K (238.7–241.6 vs
    220.1–225.0 tok/s) and **+40%** summed decode at 4 × 40K prompts (288.6 vs 202.1–206.7 tok/s), neutral with one
    request. The first PLE-direct chain at `a92801a` stopped at start before any gate (`strata.ple_io: 'engine_log'`:
    single-card engine log was not captured); `2ae400d` fixed it with a regression test, a start and G10 probe passed
    before the full `2ae400d` chain (`fb31b6a`, `2531ae8`), and the batch-MTP chain ran at `d594b5f`.
  - **Pair split-24 trim + PLE-direct (current):** G24 scored **15/18** (pilot **5/6**, batch wall 941.725 s; misses:
    `tool-loop` x3, tying 15/18, pilot 5/6, 926.029 s on yesterday's `roles-pledirect` rollback). Headline wins: in
    arms on the qualified root, `--layer-split 24 --trim-stage-weights` grew each card's expert cache by **+1.8 GiB**
    (**19.15 / 17.76 GiB** on RTX 3090 / RTX 4090 vs 17.35 / 16.01 GiB), cut time to first token **-12%** at 32K–100K
    (10.1 / 17.8 / 27.5 s at 32K / 64K / 100K vs 11.4 / 20.1–20.4 / 31.0–31.7 s) with decode flat at 8K/100K, and cut
    gate G17's near-limit task wall to **60.8 s** versus 67.0 s (G16 / G20 restart readiness 43.1 / 44.2 s vs 43.7 /
    44.2 s; G10 commit headroom 27.84 GiB of 135.69 GiB; G26 in a new root: `install` 820.3 s, `start` 59.0 s; chain at
    `d594b5f`).
  - **Host-free receipts (G00–G06):** G01–G05 bind to the 857-test host-free suite at `681d504` (`2bf516a`), and G06
    cites green PR #70 [CI run 41224900293](https://github.com/alphastorm/omp-strata/actions/runs/41224900293) at
    `681d504`.
  - **Studio → PRO route G23:** passed on 2026-10-31 at implementation `610be03`
    ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0/receipts/ef6fcbc23ead437dae827704ce4d632f.json)):
    missing key refused before launch, wrong key 401, health RTT 5.1–8.8 ms, stream TTFT 0.278 s, tunnel drop and
    reopen (0.88 s), client restart (0.66 s) and verified server restart (1.62 s, changed server instance) recovery all
    true, and a one-turn `launch-omp` smoke answered `"ROUTE OK"`.
- **Restorations.**
  - PRO ([batch-MTP](../releases/win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0/restored-state.json),
    [PLE-direct](../releases/win11-rtxpro6000-iq3s-262k-slots4-pledirect-parking-strata0.2.8-omp18.14.0/restored-state.json),
    [route](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0/restored-state.json)): both OCR
    containers were already exited before the first window and left as found; no signed-in user before or after; both
    new `v0.2.8` roots stopped and port 18090 closed (GPU at 433 MiB logon screen).
  - Pair ([restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-split24-trimweights-pledirect-parking-strata0.2.8-omp18.14.0/restored-state.json)):
    empty console session logged off at 13:25Z before the knob arms to free the login-screen desktop's 1,740 MiB on the
    RTX 4090; after: no user session, split-24 trim root stopped, port 18090 closed, GPUs at 186 MiB on the
    display-attached RTX 4090 and 0 MiB on the RTX 3090.

## Update, 2026-10-30: Strata v0.2.8 with OMP 18.14.0 qualifies on every host and the Studio route; the RTX 5090 262K profile becomes its default

- **Owner decisions (verbatim answers, 2026-10-30).**
  - Window approvals: PRO `"Run now, leave OCR as found"`; RTX 5090 `"131K + 262K with Docker/WSL down"`; pair
    `"Sign out now: both variants, then the main chain"`; G10 diagnostic `"Run the diagnostic now"`.
  - `"Which v0.2.8 + OMP 18.14.0 candidates should I qualify and land on PR #69?"` → `"PRO, 5090 131K, pair, route"`.
  - `"RTX 5090 262K opt-in: rerun G10 with Docker/WSL stopped ..., or keep the opt-in on v0.2.7?"` →
    `"Let's make it the default we want the bgiger context"`.
- **Qualified selections and the RTX 5090 default switch.** All five `v0.2.8` (engine `0.1.54`) + OMP `18.14.0`
  candidates qualify and become current, rolling back to their `v0.2.7` (engine `0.1.52`) + OMP `18.13.2`
  predecessors (`v0.2.3` + OMP `18.12.6` moves to earlier qualified history):
  - PRO (`rtxpro6000-win-a`):
    `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.8-omp18.14.0`
    ([manifest](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.8-omp18.14.0/manifest.json),
    [ledger](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.8-omp18.14.0/qualification.json)), now
    `tests/candidate.py` `CURRENT`.
  - RTX 5090 (`rtx5090-win-a`) **default**:
    `win11-rtx5090-coder-iq1m-262k-strata0.2.8-omp18.14.0`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.8-omp18.14.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.8-omp18.14.0/qualification.json)), rolling back to
    `win11-rtx5090-coder-iq1m-262k-strata0.2.7-omp18.13.2`. Operating condition (unchanged): 36 GiB available-RAM
    start floor; the host's Docker Desktop and WSL (which run its production NInfer container) must be stopped; after
    WSL restarts, that container must be recreated by the owner's pinned relaunch script and re-registered with the
    owner's fleet controller.
  - RTX 5090 (`rtx5090-win-a`) **qualified alternative**:
    `win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0`
    ([manifest](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0/manifest.json),
    [ledger](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0/qualification.json)), rolling back to
    `win11-rtx5090-coder-iq1m-131k-strata0.2.7-omp18.13.2`. Keeps its 34 GiB start floor and starts with Docker
    Desktop and WSL running (production container stopped by the fleet controller); qualified, no longer the default.
  - RTX 4090 + RTX 3090 pair (`rtx3090-win-a`):
    `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.8-omp18.14.0`
    ([manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.8-omp18.14.0/manifest.json),
    [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.8-omp18.14.0/qualification.json)),
    rolling back to `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.7-omp18.13.2`.
  - Mac Studio → PRO route:
    [`routes/client-rtxpro6000-262k-strata0.2.8-omp18.14.0.json`](../routes/client-rtxpro6000-262k-strata0.2.8-omp18.14.0.json)
    ([manifest](../releases/client-rtxpro6000-262k-strata0.2.8-omp18.14.0/manifest.json),
    [ledger](../releases/client-rtxpro6000-262k-strata0.2.8-omp18.14.0/qualification.json)), rolling back to
    `routes/client-rtxpro6000-262k-strata0.2.7-omp18.13.2.json`.
  - Campaign [`releases/campaigns/v0.2.8.json`](../releases/campaigns/v0.2.8.json) is `complete` across all five rows,
    and the CI `suite` matrix runs the eight current and rollback server profiles.
- **Gates and G24 coding evaluation per lane versus v0.2.7.** Every current server ledger has **21 pass, 3 not
  applicable** (G22, G23, G25), with 0 timeouts and 0 protocol counters:
  - **PRO:** G24 scored **16/18** (pilot **5/6**, batch wall 788.171 s; misses: tool-loop x2) versus **15/18** on
    `v0.2.7`; main chain at tooling `278e53c`, operator receipts at `4853ab3` (833 tests, 4 skips; green PR #69
    [CI run 40989725083](https://github.com/alphastorm/omp-strata/actions/runs/40989725083) at `4853ab3`).
  - **RTX 5090 262K (default):** G24 scored **17/18** (pilot **6/6**, batch wall 864.890 s; miss: tool-loop x1) versus
    **16/18** on `v0.2.7`; main chain at `278e53c` (where G10 failed on the listener check below), G10 rerun pass and
    operator receipts at `f9e8c74` (835 tests, 4 skips; green
    [CI run 40996143852](https://github.com/alphastorm/omp-strata/actions/runs/40996143852) at `f9e8c74`, Docker
    Desktop and WSL stopped).
  - **RTX 5090 131K (alternative):** G24 scored **18/18** (pilot **5/6**, batch wall 967.658 s; all six tasks 3/3)
    versus **16/18** on `v0.2.7`; main chain at `278e53c` (ran in the Docker Desktop/WSL-stopped window; G10 failed
    there), G10 rerun pass at `f9e8c74` with Docker Desktop and WSL running, and operator receipts at `f9e8c74`.
  - **Pair PLE-direct:** G24 scored **15/18** (pilot **5/6**, batch wall 926.029 s; misses: tool-loop x3) versus
    **17/18** on `v0.2.7`; main chain and operator receipts at `4853ab3` (833 tests, 29 skips) after engine `0.1.54`
    stage-order admission.
  - **Studio → PRO route G23:** passed at `4853ab3`
    ([receipt](../releases/client-rtxpro6000-262k-strata0.2.8-omp18.14.0/receipts/e0d2532492834f928703268e14bdd7b9.json)):
    missing key refused before launch, wrong key 401, health RTT 6.1–6.7 ms, stream TTFT 0.199 s, tunnel drop and
    reopen (0.85 s), client restart (0.75 s) and verified server restart (1.65 s) recovery all true.
- **G10 listener check on Windows build 26300.9818 (`f9e8c74`).** On `rtx5090-win-a` (which installed the 2026-10
  Windows 11 preview update, build 26300.9818, on 2026-10-29; the PRO and pair hosts run 26300.9711), both main chains
  at `278e53c` passed every gate except G10, where `netstat` stopped listing the serving listener on
  `127.0.0.1:18090` and printed closing loopback connections as `LISTENING` rows owned by PID 0 while the server
  answered every request (reproduced on the host with a plain `ThreadingHTTPServer`: 0 of 20 checks in `netstat` versus
  20 of 20 checks in `GetExtendedTcpTable`'s listener class, which reported the listener's state as `FIN_WAIT1`). Commit
  `f9e8c74`
  reads `GetExtendedTcpTable`'s listener class while keeping ownership and loopback rules unchanged; both G10 reruns
  passed ([131K](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0/receipts/g10-20261030T032320Z-cd9473.json)
  with Docker/WSL up, [262K](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.8-omp18.14.0/receipts/g10-20261030T033442Z-92efcf.json)
  with Docker/WSL stopped), and the failed main-chain G10 receipts remain in the ledgers
  ([details](MEASUREMENTS.md#rtx-5090-g10s-listener-check-on-windows-build-263009818)).
- **Pair stage order, the Strata#4518 measurement on Windows, and why the pair keeps PLE direct.** Engine `0.1.54`'s
  stage order was admitted at `4853ab3` after all 4 starts across the PLE-direct candidate and the measurement-only
  stock-residency draft (`win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.8-omp18.14.0`,
  [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.8-omp18.14.0/manifest.json))
  parsed complete: RTX 3090 first on layers 0–23 with a 17.35 GiB expert cache, RTX 4090 last on layers 24–47 with
  16.01 GiB (auto K=24). On the stock-residency draft, [Niko1221/Strata#4518](https://github.com/Niko1221/Strata/issues/4518)'s
  upstream fix locked the 26.8 GiB PLE table (33.9–34.0 s), then gave the lock back on both starts and sized the
  automatic conversation cache at **4,864 MiB** (106–112 s to ready), against **8,192 MiB** and 61–63 s to ready
  (43.7–44.4 s on chain restarts, **27.9 GiB** G10 commit headroom of 135.7 GiB) with `--ple-io direct` at matching
  100K-token TTFT (31.2 s with PLE direct versus 30.9 s with stock residency;
  [details](MEASUREMENTS.md#rtx-4090--rtx-3090-stage-order-and-strata4518-on-engine-0154)). The pair therefore keeps
  `--ple-io direct`, and the stock-residency draft stays unqualified.
- **Restorations.**
  - PRO ([server](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.8-omp18.14.0/restored-state.json),
    [route](../releases/client-rtxpro6000-262k-strata0.2.8-omp18.14.0/restored-state.json)): OCR containers already
    exited and left as found; console signed out before and after; fleet-managed Strata lane not running and untouched.
  - Pair ([restored-state](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.8-omp18.14.0/restored-state.json)):
    owner's console session signed out at window start with his consent; after: no session, GPUs at 185 MiB on the display-attached RTX 4090 and 0 MiB on the RTX 3090.
  - RTX 5090 ([262K](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.8-omp18.14.0/restored-state.json),
    [131K](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.8-omp18.14.0/restored-state.json)): production NInfer
    container down 01:24–02:40Z, 02:49–02:56Z, 03:13–03:24Z and 03:32–03:39Z (UTC, 2026-10-30). Both Docker/WSL-down
    windows ended with the container recreated by the owner's pinned relaunch script and re-registered with the fleet
    controller (stuck controller state retired, kept); the two WSL-up windows returned the same container.
    Authenticated health 200 after each.
  [Measurements and methods](MEASUREMENTS.md#strata-v028-windows-2026-10-30-stock-omp-18140).

## Update, 2026-10-28 (afternoon): the pair's PLE-direct and RTX 5090 262K Strata v0.2.7 profiles qualify

- **Owner decisions (verbatim answers, 2026-10-28).**
  - `"File the Strata issue I drafted about the RAM table switching off the conversation cache and eating commit headroom?"` → `"Yes"`. Filed upstream as [Niko1221/Strata#4518](https://github.com/Niko1221/Strata/issues/4518).
  - `"Let two-GPU profiles keep that table on disk, then requalify the pair on v0.2.7?"` → `"Yes"`.
  - `"Run the 5090 262K qualification with Docker/WSL stopped?"` → `"Yes"`.
  - `"Keep or delete the PRO's 256 GiB of DeepSeek files, and prune the v0.2.1 installs?"` → `"Keep for now and then prune old"` (private host housekeeping; the v0.2.1 integration roots were deleted on every host, so v0.2.1 profiles are earlier qualified history in their ledgers, no longer installed rollbacks).
  - `"Qualify the reruns and land PR #68?"` → `"Qualify both and land"`.
- **The pair qualifies on v0.2.7 with direct PLE reads; v0.2.3 roles is the rollback.**
  `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.7-omp18.13.2`
  ([manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.7-omp18.13.2/manifest.json),
  [ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.7-omp18.13.2/qualification.json))
  pins `strata.ple_io: "direct"` (stock engine flag `--ple-io direct` on engine 0.1.52, keeping the 26.8 GiB PLE
  table on direct SSD reads instead of automatic RAM residency; profile IDs now allow 3–120 characters, and an
  engine flag is used because launch strips inherited `STRATA_*` variables and multi-GPU profiles refuse `env`
  overrides). In the 2026-10-28 18:35–19:22Z requalification run on a fresh root (model shards linked from the
  v0.2.3 roles root) at tooling `7f7b16d`, every measured gate (G10–G21, G24, G26) and operator receipt (G00–G06
  at `8c1ae59`: 827 tests, 29 skips, no failures; green PR #68
  [CI run 40745659264](https://github.com/alphastorm/omp-strata/actions/runs/40745659264) at `f3ba668`) passed
  (21 pass, 3 not applicable: G22, G23, G25). With the engine serving,
  [G10](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.7-omp18.13.2/evidence/g10-20261028T183648Z-4f70e0.json)
  measured **27.3 GiB** (`29,328,113,664 B`) Windows commit headroom of a **135.7 GiB** (`145,695,096,832 B`)
  commit limit and **65.1 GiB** (`69,902,020,608 B`) available RAM (versus 1.03 GiB on the held v0.2.7 roles draft
  and 27.3 GiB on v0.2.3 roles). Across all 16 starts of this root (main chain plus a perf pass), every start
  logged `PLE direct read probe: N rows/s (fine)`, none logged a residency-policy line, and every start sized the
  automatic conversation cache at **8,192 MiB** (up to 4 parked conversations; 20 parks during G19). G24 scored
  **17/18** (pilot **5/6**, batch wall 1,029.479 s; tool-loop 2/3, every other task 3/3), versus 14/18 on v0.2.3
  roles and 13/18 on the held v0.2.7 roles draft. Its rollback is
  `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.3-omp18.12.6`. The profile was drafted
  against the v0.2.7 campaign's frozen release inventory; upstream later added its 0.2.7.1 assets (Control 0.1.53,
  ARM64 and macOS DeepSeek packages) to the same GitHub release while the pinned Windows CUDA 13 engine asset
  remained unchanged.
- **The RTX 5090 262K opt-in qualifies on v0.2.7; v0.2.3 262K is the rollback, and 131K stays the default.**
  `win11-rtx5090-coder-iq1m-262k-strata0.2.7-omp18.13.2`
  ([manifest](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.7-omp18.13.2/manifest.json),
  [ledger](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.7-omp18.13.2/qualification.json)) reran on
  2026-10-28 17:04–17:30Z on the same root as the failed morning run at tooling `1914e84`, with the host's Docker
  Desktop and WSL stopped. Every measured gate and G00–G06 (818 tests, 4 skips at `1914e84`; green
  [CI run 40745659264](https://github.com/alphastorm/omp-strata/actions/runs/40745659264)) passed (21 pass, 3 not
  applicable); the morning's failed receipts stay in the ledger. With Docker Desktop and WSL stopped, the host has
  **39.8 GiB** available RAM against the profile's unchanged **36 GiB** start floor, whereas with the production
  NInfer VM resident the host shows **35.7–36.2 GiB** and starts and restarts refuse. Operating condition: the
  host's Docker Desktop and WSL, which also run its production NInfer container, must be stopped; after WSL
  restarts that container must be recreated (same image and configuration; the qualified v0.2.3 262K rollback has
  the same constraint now because the newer NInfer VM is larger). With the engine serving, G10 measured
  **9.98 GiB** (`10,720,952,320 B`) available RAM and **6.92 GiB** (`7,427,244,032 B`) commit headroom of a
  **75.2 GiB** (`80,696,807,424 B`) commit limit; G16 restart reached readiness in **16.7 s** (lowest available RAM
  during G16: **8.46 GiB**); and G19 had the automatic conversation cache on at **1,792 MiB** with **16 parks**
  (v0.2.3 262K: cache off). G24 scored **16/18** (pilot **5/6**, batch wall 755.239 s; tool-loop 1/3, every other
  task 3/3), versus 14/18 on v0.2.3 262K and 15/18 on v0.2.1. Its rollback is
  `win11-rtx5090-coder-iq1m-262k-strata0.2.3-omp18.12.6`.
- **Held drafts, campaign completion and restoration.** The pair's v0.2.7 roles draft
  ([manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.7-omp18.13.2/manifest.json),
  PLE in RAM) stays a held draft; its blocker records that the PLE-direct variant cleared it for the lane. The
  pair's v0.2.7 default-split draft
  ([manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.2.7-omp18.13.2/manifest.json))
  stays unmeasured. In [`releases/campaigns/v0.2.7.json`](../releases/campaigns/v0.2.7.json), the qualified pair row
  was renamed to the PLE-direct variant before the RTX 5090 262K row qualified, completing the v0.2.7 campaign
  across all five rows (`status: "complete"`). Restoration is recorded in
  [pair PLE-direct](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-pledirect-parking-strata0.2.7-omp18.13.2/restored-state.json)
  (stopped at 185 MiB on the display-attached RTX 4090 and 0 MiB on the RTX 3090, signed out) and
  [RTX 5090 262K](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.7-omp18.13.2/restored-state.json)
  (production NInfer container recreated with the same image and configuration after WSL restarted, returning
  authenticated health 200). [Measurements and methods](MEASUREMENTS.md#strata-v027-windows-2026-10-28-stock-omp-18132).

## Update, 2026-10-28: post-landing correction — the pair stays on v0.2.3 roles

**Historical morning record; the pair's current selection, its rollback (now v0.2.3 roles after v0.2.1 integration
roots were removed), and the RTX 5090 262K opt-in are superseded by the afternoon qualification above, while the
v0.2.7 roles draft (PLE in RAM) itself stays held.**

- **Lead decision under the owner's overnight authority.** After PR #66 landed at
  `0162b67f4bf47d812da5045227366069a8b02c8e`, the lead returns the pair's current selection to
  `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.3-omp18.12.6`, whose qualified root
  is intact. Its rollback remains `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.2.1-omp18.10.1`
  (default split), as before PR #66. The owner's authority is unchanged: "You have exclusive access to the fleet
  overnight just FYI so authorized to do whatever". This corrects the initial pair qualification below, not the
  PRO, RTX 5090 131K default or independently qualified Studio route.
- **Measured blocker, not a failed-gate rewrite.** The pair's v0.2.7 roles
  [manifest](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.7-omp18.13.2/manifest.json)
  returns to **draft**. With the engine serving, its
  [G10 record](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.7-omp18.13.2/evidence/g10-20261028T102119Z-7ef761.json)
  has **1,109,463,040 B (1.03 GiB)** Windows commit available, against
  [v0.2.3 roles' G10](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.3-omp18.12.6/evidence/g10-20261023T135342Z-801f98.json)
  **29,320,192,000 B (27.3 GiB)** at the same **145,695,096,832 B (135.7 GiB)** commit limit. A later v0.2.7
  pair bench independently sampled **0.632–1.331 GiB** headroom. These are observations, not proof of an
  allocation failure; integration gate passes do not make that narrow margin acceptable for the current selection.
  All receipts and the 21-pass, 3-not-applicable qualification ledger remain unchanged as evidence.
- **Cause and clearance.** Engine 0.1.52's per-layer embedding (PLE) residency policy locks the **26.8 GiB**
  table in RAM and leaves the automatic conversation cache off on this 128 GB host. A throwaway
  `STRATA_PLE_AUTO_RAM=0` arm on the same v0.2.7 root restored the **8,192 MiB** cache, with 100K-token TTFT
  **31.15 s versus 30.40 s** for stock residency. Multi-GPU profiles cannot set engine environment overrides,
  and inherited `STRATA_*` variables are scrubbed; this arm is not a selectable qualified profile. Clear the hold
  with an engine fix, or a profile capability that keeps the PLE table on direct reads for multi-GPU profiles,
  followed by measured requalification showing adequate commit headroom and conversation caching. No page-file,
  RAM-floor or environment workaround is authorized by this correction.
- **Unaffected lanes.** The PRO's v0.2.7 G10 retains **53,679,923,200 B (53.7 GB)** commit headroom; the RTX 5090
  131K root does not lock the PLE table because the policy declines on its 47 GiB host. Both current profiles and
  the Studio→PRO route remain qualified on v0.2.7. The RTX 5090 262K opt-in stays on v0.2.3 for its separate
  startup-RAM blocker. [Measurements and methods](MEASUREMENTS.md#strata-v027-windows-2026-10-28-stock-omp-18132).
- **Campaign tooling limit.** `scripts/campaign.py` makes `qualified` terminal (`TRANSITIONS["qualified"]` is
  empty), so `set-host` cannot change the pair row to `blocked`. The
  [v0.2.7 campaign](../releases/campaigns/v0.2.7.json) retains its landing-time row and restoration reference;
  this dated decision and the current release manifest record the correction, as the per-lane decision precedent
  in PR #27 does. `verify_release.py` permits a draft with measured receipts and requires no new restored-state
  note for this metadata correction. No receipts, ledger or restoration evidence are deleted or rewritten.

## Update, 2026-10-28: Strata v0.2.7 with OMP 18.13.2 qualified selections and held drafts

**Landing-time record; the pair's qualification and current/rollback selection are superseded by the
post-landing correction above.** The other lane decisions and all measured evidence remain unchanged.

- **Authority and lead disposition.** On 2026-10-28 the owner asked to "qualify across the fleet (with the latest
  OMP version)", then authorized "You have exclusive access to the fleet overnight just FYI so authorized to do
  whatever" and "Including logging out - just do it without asking me". Under that authority, the qualification
  lead selects the PRO, RTX 5090 131K default, pair stock-roles profile and Studio route above as qualified, with
  no manifest blockers. This is a per-lane evidence decision, not blanket approval of every draft or a
  default-runtime replacement.
- **The three server ledgers have 21 pass and 3 not applicable** (G22, G23 and G25). The PRO main run passes;
  the RTX 5090 131K main G15 failure remains beside its passing same-root rerun; the pair's complete
  `requalify-20261028T101905772830Z` main run passes every measured gate at tooling `15c7426` ([measurements](MEASUREMENTS.md#strata-v027-windows-2026-10-28-stock-omp-18132)).
  Ledgers: [PRO](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.7-omp18.13.2/qualification.json),
  [RTX 5090 131K](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.7-omp18.13.2/qualification.json),
  [pair roles](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.7-omp18.13.2/qualification.json).
- **Quality is bounded, not inferred from integration passes.** G24 scored PRO **15/18** versus v0.2.3's 17/18,
  RTX 5090 131K **16/18** versus 17/18, and pair roles **13/18** versus 14/18 (pair pilot **6/6**).
  The lead accepts these recorded task failures for integration qualification; all unsuccessful attempts remain
  in the denominator. No engine-only comparison, quality superiority or cause for the score changes is claimed.
- **The pair's conversation cache is explicitly off.** Engine 0.1.52 locked the **26.8 GiB PLE table in RAM**
  and left its automatic conversation cache disabled on this host; the published G19 evidence reports
  `automatic_conversation_cache.enabled: false` and `budget_mib: 0`. G19 tests transcript behavior against that
  engine-reported state rather than requiring parking the engine left disabled. The profile's historical
  `parking` name is not a guarantee of an enabled cache. This is consistent with qualifying the v0.2.3 RTX 5090
  262K opt-in with the engine's cache off. No cache size, RAM floor or stock default was overridden to get a pass.
- **The Studio route qualifies independently.** Its [G23 ledger](../releases/client-rtxpro6000-262k-strata0.2.7-omp18.13.2/qualification.json)
  passes from tooling `15c7426` (`scripts/remote_gates.py`); the `launch-omp` smoke returned 0. Missing key was
  refused before launch, wrong key returned 401, health RTT was 8.0–41.4 ms and tunnel stream TTFT 0.316 s.
  A tunnel drop failed the turn with the prior transcript preserved; recall passed after tunnel reopen
  (1.04 s), client restart (0.78 s) and verified server restart (1.60 s, changed instance). TTFT includes server
  work, not SSH-only overhead, and cold transcript re-prefill is expected.
- **Held drafts are not qualified.** The [RTX 5090 262K draft](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.7-omp18.13.2/manifest.json)
  remains blocked on host RAM headroom: restarts saw 35.x GiB against the unchanged 36 GiB floor
  (G16 evidence: 35.8 GiB), with failed later gates. The v0.2.3 262K profile stays the qualified opt-in with its v0.2.1
  rollback. The [pair default-split measurement draft](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.2.7-omp18.13.2/manifest.json)
  was stopped during download: no start or measurement ran and the roles profile's evidence does not apply to it.
- **Restoration is recorded, not inferred from qualification.** On the PRO, both OCR tenant containers were
  already exited and the fleet-managed Strata lane already down by owner decision; both stay as found. The
  v0.2.7 root is stopped, port 18090 closed, the GPU is about 600 MiB display-only, and the owner's initially
  signed-in console is signed out for him to sign in himself. On the RTX 5090, `fleet use` reserved the owner's
  production NInfer container at 08:20Z (Ready, generation 6); `fleet return` restored the same container at
  10:19Z (generation 7, authenticated health 200, GPU 30.4 GB). His disconnected session was signed out at
  08:21Z. The pair had no user session before or after, stayed signed out all night and ended at 180 MiB on the display-attached RTX 4090 and 0 MiB on the RTX 3090.
  Route G23 ran inside the PRO window and its v0.2.7 server root was stopped afterwards. Records:
  [PRO](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.7-omp18.13.2/restored-state.json),
  [RTX 5090](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.7-omp18.13.2/restored-state.json),
  [pair](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.7-omp18.13.2/restored-state.json),
  [route](../releases/client-rtxpro6000-262k-strata0.2.7-omp18.13.2/restored-state.json).
- **Rollbacks and campaign.** The three current server profiles and current route roll back to their v0.2.3
  predecessors; the qualified RTX 5090 262K opt-in stays on v0.2.3. The
  [v0.2.7 campaign](../releases/campaigns/v0.2.7.json) records four qualified rows with release/restoration
  references and the 262K row blocked. It is not a fully qualified five-row campaign. Earlier profiles,
  receipts and roots remain independent; no NInfer default or shared OMP installation changes.

## Update, 2026-10-23: the Mac Studio client route qualifies for the PRO's v0.2.3 profile

- **The owner qualified `client-rtxpro6000-262k-strata0.2.3-omp18.12.6` as the Studio's current route.** Ask
  answered on 2026-10-23: "Run G23; qualify if it passes". Stock OMP 18.12.6 reaches
  `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.3-omp18.12.6` through the SSH local forward owned by foreground
  `launch-omp`. Its independent ledger has G23 passing, no manifest blockers, and `verify_release.py --require-ready`
  passes. [Ledger](../releases/client-rtxpro6000-262k-strata0.2.3-omp18.12.6/qualification.json).
- **G23 passed from the Mac Studio client on 2026-10-23 at `de60693`.** Missing key refused before launch, wrong key
  refused with 401, health RTT 4.6-5.2 ms and stream TTFT 0.171 s through the tunnel. A tunnel drop failed the turn
  in flight with the prior transcript preserved; nonce recall passed after tunnel reopen (0.77 s), client restart
  (0.71 s) and verified server restart (2.67 s, changed server instance). The first attempt stopped before G23: the
  private engine switcher still listed a pruned PRO root and could not stop it; it now skips a placement whose root
  is gone.
- **`client-rtxpro6000-262k-strata0.2.1-omp18.10.1` is its qualified rollback**, pinned to the PRO's v0.2.1 262K
  rollback. Every route keeps its own identity and ledger and inherits no server evidence.

## Update, 2026-10-23: Strata v0.2.3 with OMP 18.12.6 qualifies on every host

- **The owner qualified all four server profiles and selected them as current.** Ask answered on 2026-10-23:
  "Qualify all three" (PRO, RTX 5090 131K and 262K opt-in) and, for the pair, "Rerun; qualify if it passes" after
  choosing "Roles chain (4090 Main)". Each ledger has 21 pass and 3 not applicable (G22, G23 and G25), the manifests
  have no blockers, and `verify_release.py --require-ready` passes. Ledgers:
  [RTX PRO 6000, 262K](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.3-omp18.12.6/qualification.json),
  [RTX 5090, 131K](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.3-omp18.12.6/qualification.json),
  [RTX 5090, 262K opt-in](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.3-omp18.12.6/qualification.json),
  [RTX 4090 + RTX 3090, roles](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-roles-parking-strata0.2.3-omp18.12.6/qualification.json).
- **Engine 0.1.48 sizes its own conversation cache** (Strata#3493), so profiles no longer pin stock's 8 GiB parking
  tip. It chose 8,192 MiB on the PRO and the pair, 1,024-1,280 MiB on the RTX 5090 131K root and none on the 262K
  root; G19 follows the engine's report. Stock plans, model pins and RAM floors are otherwise unchanged; the PRO and
  pair disk floors rise from 90 to 91 GiB for the MTP drafter fetch ([UPSTREAM.md](UPSTREAM.md)).
- **The pair moves to stock roles.** Engine 0.1.48's stage order was admitted after measuring the default, roles and
  split-32 drafts on the pair ([#48](https://github.com/alphastorm/omp-strata/issues/48),
  [measurements](MEASUREMENTS.md#strata-v023-windows-2026-10-23-stock-omp-18126)); the owner
  picked roles with the RTX 4090 as Main. The default and split-32 drafts stay unqualified measurement profiles.
- **Scored evaluation (G24):** PRO 17/18 (v0.2.1: 17/18), RTX 5090 131K 17/18 (17/18), 262K 14/18 (15/18), pair 14/18
  (v0.2.1: 16/18). Task failures remain counted.
- **Retained failures:** each beside its passing rerun on fixed tooling. The PRO's G10 rehash counted one artifact
  problem while the server ran, unnamed by the old record and not reproduced with the server stopped; the RTX 5090
  131K G20 compared scheduled tasks' run states while two of the host's own tasks ran; the 262K G19 expected
  parking the engine had left off; the pair's G18 final answer lost the remembered code after compaction at 222K
  tokens and kept it on the same-root rerun.
- **Rollbacks:** each host's previous current profile, v0.2.1 with OMP 18.10.1 (the pair's default-variant
  profile). No earlier receipt is inherited or replaced.
- Qualification is integration correctness, not a claim that every coding task passes, runtime superiority,
  or a default-runtime replacement decision. The Mac route requires its own independent G23 qualification.

## Update, 2026-10-21: the Mac Studio client route qualifies for the PRO's v0.2.1 profile

- **The owner qualified `client-rtxpro6000-262k-strata0.2.1-omp18.10.1` as the Studio's current route.**
  Ask answered on 2026-10-21 at approximately 02:29Z: "Qualify PRO, 5090 131K, 262K opt-in and route".
  Stock OMP 18.10.1 reaches `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.1-omp18.10.1` through the SSH local
  forward owned by foreground `launch-omp`. Its independent ledger has G23 passing, no manifest blockers,
  and `verify_release.py --require-ready` passes.
  [Ledger](../releases/client-rtxpro6000-262k-strata0.2.1-omp18.10.1/qualification.json).
- **G23 passed from the Mac Studio client on 2026-10-21 at `3f52b65`.** Missing key refused before launch,
  wrong key refused with 401, health RTT 4.7-5.1 ms and stream TTFT 0.171 s through the tunnel. A tunnel drop
  failed the turn in flight with the prior transcript preserved; nonce recall passed after tunnel reopen
  (0.81 s), client restart (0.68 s) and verified server restart (1.16 s, changed server instance).
  TTFT includes server work, not SSH-only overhead; cold transcript re-prefill is expected.
- **`client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1` is its qualified rollback**, pinned to the PRO's
  v0.1.44.1 262K rollback. The 0.1.43.1, 0.1.43 and 0.1.42 262K routes and the 0.1.41 131K route remain earlier
  qualified history. Every route keeps its own identity and ledger and inherits no server evidence.

## Update, 2026-10-21: Strata v0.2.1 with OMP 18.10.1 qualifies on every host

- **The owner qualified all four server profiles and selected them as current.** Ask answered on 2026-10-21 at
  approximately 02:29Z: "Qualify PRO, 5090 131K, 262K opt-in and route" and, for the pair, "Qualify 0.2.1 anyway".
  Each ledger has 21 pass and 3 not applicable (G22, G23 and G25), the manifests have no blockers, and
  `verify_release.py --require-ready` passes. Ledgers:
  [RTX PRO 6000, 262K](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.1-omp18.10.1/qualification.json),
  [RTX 5090, 131K](../releases/win11-rtx5090-coder-iq1m-131k-strata0.2.1-omp18.10.1/qualification.json),
  [RTX 5090, 262K opt-in](../releases/win11-rtx5090-coder-iq1m-262k-strata0.2.1-omp18.10.1/qualification.json),
  [RTX 4090 + RTX 3090](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.2.1-omp18.10.1/qualification.json).
- **v0.2.1 ships its engine as a component.** It publishes no `strata-windows-x64.zip`; each profile pins the CUDA 13
  engine tarball (engine 0.1.46, versioned apart from the app) and its manifest identity, and `install` stages the
  verified files where stock setup reuses them ([OPERATIONS.md](OPERATIONS.md#upgrades)). Stock setup plans, model pins,
  engine flags and host floors are unchanged from each predecessor; the generated config adds only `args_written`.
- **Scored evaluation (G24):** PRO 17/18 (v0.1.44.1: 15/18), RTX 5090 131K 17/18 (15/18), 262K 15/18 (15/18), pair 16/18
  (v0.1.43.1: 15/18). Task failures remain counted.
- **Retained failures:** G17 failed on every host's main run because v0.2.0-beta made stock's server shorten a
  one-token-over `max_tokens` to the room left instead of answering 400; a prompt that alone leaves no room is still
  refused. G17 now expects that and passed on each host's rerun. G18 failed once on the RTX 5090 131K run (the final
  turn after compaction neither fixed the file nor recalled the fact) and passed on its same-root rerun. Both failures
  stay in the ledgers beside the newer passes.
- **The pair is slower than its rollback, accepted by the owner.** The automatic split moves to layers 0-24 / 25-47
  (v0.1.43.1: 0-31 / 32-47; the unqualified v0.1.44.1: 0-44 / 45-47). Back to back on the same host: decode 141-158
  against 170-201 tok/s, prompt reading at 64K-100K tokens 2,838-2,853 against 3,508-3,594 tok/s, 100K-token TTFT
  36.0 s against 28.6 s. Upstream closed Strata#2463 without a change to the link pricing.
- **Rollbacks:** each host's previous current profile (v0.1.44.1 on the PRO and RTX 5090, including the 262K opt-in;
  v0.1.43.1 on the pair). No earlier receipt is inherited or replaced.
- Qualification is integration correctness, not a claim that every coding task passes, runtime superiority,
  or a default-runtime replacement decision. The Mac route requires its own independent G23 qualification.

## Update, 2026-10-15: RTX 5090 Coder 262K qualifies as opt-in, not the default

- **The owner chose "Qualify as opt-in profile"** on 2026-10-15 at approximately 22:45Z for
  `win11-rtx5090-coder-iq1m-262k-strata0.1.44.1-omp18.10.1`. The RTX 5090's 131K profile remains current/default;
  no default profile, client route or `tests/candidate.py` CURRENT changes.
- **The opt-in ledger has 21 pass and 3 not applicable**, with G22, G23 and G25 disabled. Same stock Strata
  v0.1.44.1, stock OMP 18.10.1 and model pins as the 131K profile; configured context and provider window rise
  to 262,144 tokens, and available RAM required at startup rises from 34 to 36 GiB. It keeps its own root and
  [ledger](../releases/win11-rtx5090-coder-iq1m-262k-strata0.1.44.1-omp18.10.1/qualification.json).
- **G26's earlier failure remains recorded.** The original main run omitted installation from its summary;
  a same-root install/start/quickstart rerun passed with the same bound runtime identity. G24 scored 15/18
  and pilot 5/6, matching the 131K release; tool-loop remains 0/3 scored and 0/1 pilot.
  [Measurements](MEASUREMENTS.md). Qualification establishes integration correctness, not better task quality
  or runtime superiority, and does not authorize a default switch or release publication.

## Update, 2026-10-14: the Mac Studio client route qualifies for the PRO's v0.1.44.1 profile

- **The owner qualified `client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1` as the Studio's current route.**
  Ask answered on 2026-10-14 at approximately 15:30Z: "Qualify PRO, 5090, route; pair stays 0.1.43.1".
  Stock OMP 18.10.1 reaches `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.44.1-omp18.10.1` through the SSH local
  forward owned by foreground `launch-omp`. Its independent ledger has G23 passing, no manifest blockers,
  and `verify_release.py --require-ready` passes.
  [Ledger](../releases/client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1/qualification.json).
- **G23 passed from the Mac Studio client on 2026-10-14 at `78a26bf`.** Missing key refused before launch,
  wrong key refused with 401, health RTT 4.8-5.2 ms and stream TTFT 0.189 s through the tunnel. A tunnel drop
  failed the turn in flight with the prior transcript preserved; nonce recall passed after tunnel reopen
  (0.76 s), client restart (0.78 s) and verified server restart (1.35 s, changed server instance).
  TTFT includes server work, not SSH-only overhead; cold transcript re-prefill is expected.
- **`client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1` is its qualified rollback**, pinned to the PRO's
  v0.1.43.1 262K rollback. The 0.1.43 and 0.1.42 262K routes and the 0.1.41 131K route remain earlier
  qualified history. Every route keeps its own identity and ledger and inherits no server evidence.

## Update, 2026-10-14: Strata v0.1.44.1 with OMP 18.10.1 qualifies on the PRO and RTX 5090; the pair stays on v0.1.43.1

- **The owner qualified the PRO and RTX 5090 profiles and selected them as current.** Ask answered on
  2026-10-14 at approximately 15:30Z: "Qualify PRO, 5090, route; pair stays 0.1.43.1".
  Each ledger has 21 pass and 3 not applicable (G22, G23 and G25, with those capabilities or claims off),
  the manifests have no blockers, and `verify_release.py --require-ready` passes. Ledgers:
  [RTX PRO 6000, 262K](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.44.1-omp18.10.1/qualification.json),
  [RTX 5090](../releases/win11-rtx5090-coder-iq1m-131k-strata0.1.44.1-omp18.10.1/qualification.json).
- **Their v0.1.43.1 + OMP 18.10.1 profiles are the qualified rollbacks.** Stock setup plans, model pins,
  engine flags and host floors are unchanged; each release keeps its own root and ledger. No earlier receipt
  is inherited or replaced, and task failures remain counted.
- **The RTX 4090 + RTX 3090 pair stays qualified and current on v0.1.43.1 with OMP 18.10.1.** Its
  v0.1.44.1 release is not qualified: the automatic layer split moves from layers 0-31 / 32-47 to 0-44 / 45-47
  on the RTX 4090 / RTX 3090. Measured back to back on the same host, decode falls from 184-206 to 148-154 tok/s
  and prompt reading to 0.52-0.77x; 100K-token TTFT is 55.0 s against 28.6 s. Its v0.1.43 rollback is unchanged.
  [Current pair ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.1.43.1-omp18.10.1/qualification.json).
- Qualification is integration correctness, not a claim that every coding task passes, runtime superiority,
  or a default-runtime replacement decision. The Mac route requires its own independent G23 qualification.

## Update, 2026-10-13: the Mac Studio client route qualifies for the PRO's v0.1.43.1 profile

([REMOTE.md](REMOTE.md))

- **The owner qualified `client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1` as the Studio's current route.** Stock
  OMP 18.10.1 reaches `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43.1-omp18.10.1` through an SSH local
  forward owned by the foreground `launch-omp`. The independent ledger has G23 passing, the manifest has no
  blockers, and `verify_release.py --require-ready` passes.
  [Ledger](../releases/client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1/qualification.json).
- **G23 passed from the Mac Studio client on 2026-10-13 at `d2fac61`.** Missing key refused before launch,
  wrong key refused with 401, health RTT 5.2-13.5 ms and stream TTFT 0.191 s through the tunnel. A tunnel drop
  failed the turn in flight with the transcript intact; the nonce was recalled after tunnel reopen (0.76 s),
  client restart (0.91 s) and verified server restart (1.39 s, changed server instance). A one-turn route smoke
  answered `ROUTE OK` (operator run context). TTFT includes server work, not SSH-only overhead.
- **`client-rtxpro6000-262k-strata0.1.43-omp18.10.1` is its rollback**, pinned to the PRO's v0.1.43
  262K rollback. Its G23 on 2026-10-12 recorded RTT 4.6-5.3 ms, TTFT 0.195 s, tunnel reopen 1.41 s, client
  restart 1.79 s and server restart 2.18 s. The 0.1.42 262K route and 0.1.41 131K route remain earlier
  qualified history. Every route keeps its own root, identity and ledger and inherits no server evidence.

## Update, 2026-10-13: Strata v0.1.43.1 with OMP 18.10.1 qualifies on all three hosts

([MEASUREMENTS.md](MEASUREMENTS.md#all-three-hosts-every-gate-2026-10-13-stock-strata-v01431-stock-omp-18101))

- **The owner qualified all three profiles and selected them as current.** Each ledger has 21 pass and
  3 not applicable (G22, G23 and G25, with their capabilities or claims off), and
  `verify_release.py --require-ready` passes. Ledgers:
  [RTX PRO 6000, 262K](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43.1-omp18.10.1/qualification.json),
  [RTX 5090](../releases/win11-rtx5090-coder-iq1m-131k-strata0.1.43.1-omp18.10.1/qualification.json),
  [RTX 4090 + RTX 3090, 262K and parking](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.1.43.1-omp18.10.1/qualification.json).
- **Only stock Strata's engine/archive and source pin move, to v0.1.43.1 (`a0116b2`).** Stock OMP 18.10.1
  (`5d0aaff`), the model pins, llama.cpp archive, Python lock, stock setup plans, engine flags and host floors
  are unchanged from v0.1.43. G00 records the quoted `</tool_call>` fix (#2026), fenced JSON tool-call recovery
  (#2037), prompt-loan fix (#2090), warning-only PLE direct-read probe (#1984), Windows watchdog disk-read
  allowance, pinned bounce buffers (#1996) and low-VRAM warning (#2065). All these Qwen3.8-Flash-Next packs
  carry the n-gram table. Batch-slot refusal handling (#1994) reaches only the PRO's four slots; parking
  progress (#2049) reaches the PRO and pair. Windows NVIDIA decode defaults remain unchanged. Upstream reports
  answers byte-identical to v0.1.43 apart from a quoted `</tool_call>`; that is an upstream report, not a
  measured answer-parity result from these runs.
- **All three hosts passed every measured gate in their first full run at `d2fac61`.** The PRO scored 15/18
  (tool-loop 0/3), against v0.1.43's 16/18 (1/3); its pilot passed 6/6 against 4/6, without the earlier OMP
  thinking-loop abort. The RTX 5090 scored 15/18 (tool-loop 0/3) and pilot 5/6, unchanged. Its full G18
  (g18 + g18l) passed the first time, with five reduced-threshold compactions; the rollback's original failed
  G18, rate probes and passing full rerun remain recorded.
- **The pair's G10 stage order is complete (`kept_1576`, both cards in configured order).** Scored 15/18
  against v0.1.43 run 2's 16/18: multifile-regression 2/3 and tool-loop 1/3; pilot 5/6 on both. The failed
  multifile-regression attempt records one malformed-arguments counter despite OMP exiting 0 and its verifier
  passing; the evaluator counts that attempt as unsuccessful. Client execution failures are zero in the new
  scored batches and pilots. Protocol counters are zero except that one pair scored attempt; qualification
  retains it, rather than claiming every counter or coding task passed.
- **Timing remains bounded run evidence, not a runtime-superiority claim.** The PRO's scored batch took
  555 s against 590 s. The RTX 5090 took 858 s against 658 s while doing more work
  (315 versus 277 tool calls, 154,887 versus 107,725 reported output tokens); batch wall per reported output
  token is 5.5 versus 6.1 ms, not isolated decode latency. The pair's reduced G18 took 125.4 s with six
  compactions against 44.7 s with one; G16/G21 readiness remains 54.7/55.0 s on both tuples. G26 first-start
  wall is 65.747 s; the runner's restart before G16 is about 70 s (about 69 s on v0.1.43 run 2), a different
  boundary from G16's verified-readiness metric. No new file-cache cause is inferred.
- **Hosted CI on PR #26 passed 26/26 at `d2fac61`.**
  [38328220748](https://github.com/alphastorm/omp-strata/actions/runs/38328220748) is the G06 audit's run.
  Each host's v0.1.43 + OMP 18.10.1 profile is its rollback; v0.1.42 and earlier qualified profiles keep their
  own roots and ledgers as history. The Mac Studio route followed in its own same-day G23 update above;
  local ledgers qualify no client route.
  Qualification is integration correctness, not task quality or a default-runtime replacement decision.

## Update, 2026-10-12: the Mac Studio client route qualifies for the PRO's v0.1.43 profile

([REMOTE.md](REMOTE.md))

- **The owner qualified `client-rtxpro6000-262k-strata0.1.43-omp18.10.1` as the Studio's current route.** Stock
  OMP 18.10.1 reaches `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43-omp18.10.1` through an SSH local
  forward owned by the foreground `launch-omp`. The route's independent ledger has G23 passing, its manifest has no
  blockers, and `verify_release.py --require-ready` passes.
  [Ledger](../releases/client-rtxpro6000-262k-strata0.1.43-omp18.10.1/qualification.json).
- **G23 passed from the same Mac Studio client on 2026-10-12**, in one operator window on the PRO whose other GPU
  tenant yielded and was restored. The run refused a missing key before launch and a wrong key with 401, measured
  health RTT 4.6-5.3 ms and stream TTFT 0.195 s through the tunnel, failed the turn in flight when the tunnel
  dropped while preserving the transcript, and recalled the nonce after tunnel reopen (1.41 s), client restart
  (1.79 s) and verified server restart (2.18 s). A one-turn `launch-omp` through the route answered as asked. TTFT
  includes server work; this is not an SSH-only overhead claim.
- **`client-rtxpro6000-262k-strata0.1.42-omp18.8.9` is the route's rollback**, with the PRO's v0.1.42 262K
  profile; `client-rtxpro6000-strata0.1.41-omp18.8.6` stays qualified for the PRO's earlier 131K profile. Each
  route keeps its own ledger and inherits no server evidence.
- **`fix(remote)`:** with bindings that match the route, a `--remote` naming anything but the bound SSH alias now
  fails with that reason instead of the false "private bindings do not match the public route identity".

## Update, 2026-10-12: Strata v0.1.43 with OMP 18.10.1 qualifies on all three hosts

([MEASUREMENTS.md](MEASUREMENTS.md#all-three-hosts-every-gate-2026-10-12-stock-strata-v0143-stock-omp-18101))

- **The owner qualified all three profiles and selected them as current.** Each ledger has 21 pass and
  3 not applicable (G22, G23 and G25, with their capabilities or claims off), and
  `verify_release.py --require-ready` passes. Ledgers:
  [RTX PRO 6000, 262K](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43-omp18.10.1/qualification.json),
  [RTX 5090](../releases/win11-rtx5090-coder-iq1m-131k-strata0.1.43-omp18.10.1/qualification.json),
  [RTX 4090 + RTX 3090, 262K and parking](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.1.43-omp18.10.1/qualification.json).
- **Stock Strata v0.1.43 (`7695859`) and stock OMP 18.10.1 (`5d0aaff`) replace only the upstream pins.**
  Each release's G00 source audit records unchanged model pins, llama.cpp archive, Python lock and stock setup
  plan. The pair's host RAM floors are 86 GiB total and 78 GiB available at start, following stock setup's
  conversation-cache tip; its v0.1.42 262K profile had retained its 131K predecessor's 78/66 GiB floors.
  On Windows/NVIDIA, v0.1.43 keeps v0.1.42's decode defaults; G00 records the NaN guard, parallel expert reads,
  tail-skip change and request-timing fixes, not a runtime-superiority claim. For this provider the audited
  host-free multi-turn/tool/reasoning/forced-compaction capture has byte-identical OMP request bodies on
  18.10.1 and 18.8.9; that is a bounded capture, not a claim about every OMP request.
- **The PRO passed every measured gate in one run at `f6fa4d0`.** Scored evaluation 16/18, unchanged from
  v0.1.42; pilot 4/6 against 5/6. The pilot failed tool-loop and one bugfix-b attempt: the latter ended on OMP's
  thinking-loop detector, a client-side abort, not an engine failure. Both remain counted.
- **The RTX 5090's first run at `f6fa4d0` passed every measured gate except G18.** Its final fact-retention
  reply ended at `CODE: KEEP` with a normal stop, although its reasoning named the whole code. G00 records
  repeated G18 probes outside qualification runs: v0.1.43 passed 4/5 then 10/10; v0.1.42 passed 5/5 then 9/10,
  failing the same way. Both rates are 14/15, a pre-existing behavior of this IQ1_M model on this gate, not
  a new-release failure rate. One full G18 rerun (g18 and g18l) at `8bb1d54` passed and is the newest receipt;
  the failed receipt stays. Scored evaluation 15/18 (tool-loop 0/3) against v0.1.42's 16/18; pilot 5/6 on both.
- **The pair's first run at `f6fa4d0` failed G10-G21 and G26 on an integration admission error.** Lifecycle
  admitted multi-GPU stage-order inference only for v0.1.42 and reported the engine degraded: "startup stage
  order unavailable". `967086e` reviewed v0.1.43's unchanged stock `gpu_list`, `layer_split_value` and
  `ordered_gpus` digest and admitted it; a real start parses complete, layers 0-31 on the RTX 4090 and 32-47 on
  the RTX 3090. A host-free test now requires every multi-GPU profile to pin a reviewed release. Run 2 at
  `967086e` passed every measured gate, scored 16/18 against v0.1.42's 15/18, pilot 5/6 and quickstart pass.
  Both runs' receipts stay published; the newest receipt wins, without erasing the first run.
- **The pair's slower restart readiness is a measured host file-cache effect, not an engine change.** Receipts
  record 54.7-55.0 s against v0.1.42's 40.7-43.0 s. The operator's inspection of private engine startup logs
  records every start from G15 onward reading the 51.1 GiB expert pack unbuffered at 2.33-2.95 GiB/s, versus
  7.33-8.02 GiB/s through the Windows file cache before G15. The v0.1.42 root also read unbuffered on 2 of its
  12 starts on 2026-10-11. These are engine-log observations, not G21 load-rate metrics; the logs stay private,
  and no cause for the cache eviction is claimed. Single-GPU G16 readiness is unchanged within these runs:
  PRO 20.6 → 20.1 s, RTX 5090 12.1 → 11.6 s.
- **Hosted CI on PR #24 passed at each implementation checkpoint.**
  [38212474606](https://github.com/alphastorm/omp-strata/actions/runs/38212474606) at `f6fa4d0`,
  [38288518084](https://github.com/alphastorm/omp-strata/actions/runs/38288518084) at `967086e`, and
  [38294442014](https://github.com/alphastorm/omp-strata/actions/runs/38294442014) at `9729fb7`.
  Besides the stage-order fix, `9729fb7` makes `pull_run.py` refuse a requalify log naming more than one run.
- **Each host's v0.1.42 + OMP 18.8.9 profile is its rollback.** Earlier qualified profiles keep their own roots
  and ledgers as history. The Mac Studio client route followed the same day in its own update (above).
  Qualification is integration correctness, not task quality or a runtime-superiority decision.

## Update, 2026-10-12: the Mac Studio client route qualifies for the PRO's current 262K profile

([REMOTE.md](REMOTE.md))

- **The owner qualified `client-rtxpro6000-262k-strata0.1.42-omp18.8.9` as the Studio's current route.** Stock
  OMP 18.8.9 reaches `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.42-omp18.8.9` through an SSH local
  forward owned by the foreground `launch-omp`. The route's independent ledger has G23 passing, its manifest
  has no blockers, and `verify_release.py --require-ready` passes.
  [Ledger](../releases/client-rtxpro6000-262k-strata0.1.42-omp18.8.9/qualification.json).
- **G23 passed twice from the same Mac Studio client on 2026-10-11.** Both runs refused a missing key before
  launch and a wrong key with 401, recorded stream TTFT 0.196 s through the tunnel, failed the turn in flight
  when the tunnel dropped while preserving the transcript, and recalled the nonce after tunnel reopen
  (0.78-0.80 s), client restart (0.72-0.79 s) and verified server restart (1.35-1.48 s). TTFT includes server work,
  not an SSH-only overhead measurement. No new host run or receipt was needed for this qualification.
- **The 0.1.41 route remains qualified for the PRO's 131K rollback profile.**
  `client-rtxpro6000-strata0.1.41-omp18.8.6`, its server profile and both routes' pins and receipts stay unchanged.
  Each server retains its independent qualification; neither route qualifies a fleet or another client platform.

## Update, 2026-10-11: the pair qualifies at 262K with stock conversation parking

- **The owner selected 262K plus parking as current on `rtx3090-win-a`.** The new
  `win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.1.42-omp18.8.9` ledger has 21 pass and
  3 not applicable (G22, G23 and G25); `verify_release.py --require-ready` passes.
  [Ledger](../releases/win11-rtx3090-rtx4090-iq3s-262k-pw2-disp4090-parking-strata0.1.42-omp18.8.9/qualification.json).
- **One root, one raw canonical run, no inherited receipts.** The unchanged runner completed install, start,
  G10-G21, the frozen evaluation and G26 on the profile's probe installation, whose fingerprint and generated
  files match. G26's install/start/QUICKSTART/tests all pass in that same summary. Stock flags and gate tolerances
  did not change; the RTX PRO 6000 remains the default candidate.
- **Only context and stock conversation parking change from the 131K display-on-RTX-4090 profile.** The same
  pins, layer split and pipeline windows 2 run at 262,144 tokens with `--conversation-cache-mib 8192`; no batch
  slots, calibration or prefill-chunk override. G19 restored 20,672 tokens after an intervening conversation,
  with a 491 ms follow-up. This is not an exact-output fidelity claim: the initial strict token-parity probe
  failed and a diagnostic live repeat itself differed. Those results remain separate from qualification.
- **Failures remain counted.** Pilot 5/6, scored 15/18, tool-loop 0/3; its exact-money verifier failures remain
  in the denominator. G24 passed the complete reporting experiment, not every coding task. Pre-G16 status
  returned 1, the runner restart returned 0 and G16 passed. The closing census found the root stopped, no
  engine or listener, and GPU memory back to 182/0 MiB.
- **The qualified 131K display-on-RTX-4090 profile is the rollback.** Its root and ledger stay unchanged.

## Update, 2026-10-11: the pair qualifies with the display on the RTX 4090 (131K rollback)

- **The owner qualified `win11-rtx3090-rtx4090-iq3s-131k-pw2-disp4090-strata0.1.42-omp18.8.9`.** It is now the 131K rollback on `rtx3090-win-a`; its ledger has 21 pass and 3 not applicable (G22, G23 and G25), and `verify_release.py --require-ready` passes. Ledger:
  [RTX 4090 + RTX 3090, display on RTX 4090](../releases/win11-rtx3090-rtx4090-iq3s-131k-pw2-disp4090-strata0.1.42-omp18.8.9/qualification.json).
- **Only display placement changes.** Pins, IQ3_S at 131,072 tokens, stock layer split and pipeline windows 2 stay
  unchanged. The RTX 4090 is display-attached; the RTX 3090 is not. The original startup refusal at 1,601 MiB of
  display-GPU memory remains recorded; no ownership guard or tuning flag changed.
- **Failures remain in the evidence.** The continuation's degraded pre-G16 status was recovered by the runner
  restart, then G16 passed. Its first G26 receipt failed because that raw summary had no install row. A later
  install/start/quickstart/stop run on the same root passed G26 in one summary with the unchanged manifest
  runtime identity; no raw summaries were combined. The scored evaluation was 14/18, pilot 5/6, against 15/18
  and 6/6 on the display-on-RTX-3090 predecessor; all failed attempts count.
- **The predecessor remains qualified, not current.** Rollback to the display-on-RTX-3090 pw2 profile requires
  restoring that display placement. Single-card RTX 3090 profiles still do not apply while both cards are installed.

## Update, 2026-10-11: Strata v0.1.42 with OMP 18.8.9 qualifies on the RTX PRO 6000 and RTX 5090

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-pro-6000-at-262k-and-rtx-5090-every-gate-2026-10-11-stock-strata-v0142-stock-omp-1889))

- **The owner qualified both profiles.** Each ledger has 21 pass and 3 not applicable (G22, G23 and G25, with their
  capabilities or claims off), and `verify_release.py --require-ready` passes. Ledgers:
  [RTX PRO 6000, 262K](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.42-omp18.8.9/qualification.json),
  [RTX 5090](../releases/win11-rtx5090-coder-iq1m-131k-strata0.1.42-omp18.8.9/qualification.json).
- **Only Strata and OMP change, and every measured gate passed on its first run.** The model pins, the llama.cpp
  archive, the Python lock and the stock setup plans are the v0.1.41 profiles', which are now their rollbacks. All
  three hosts' current profiles are on this tuple.
- **The coding evaluation is within one attempt of the v0.1.41 profiles:** scored 16/18 on both cards (17/18 on the
  PRO's v0.1.41 profile, 15/18 on the RTX 5090's), pilot 5/6 on both and the tool-loop task at 1/3 on both.
  Qualification is about integration correctness, not task quality.
- **The ledgers' speed and resource figures are unchanged:** 100K-token cold prefill 12.6 s on the PRO and 13.8 s on
  the RTX 5090, GPU peaks within 205 MiB of the v0.1.41 profiles. v0.1.42's new decode default, the route tail skip,
  does not apply on either card: both hold every expert in VRAM, and the PRO also runs batch slots. A comparison-only
  probe found prefill unchanged on both cards and decode unchanged on the PRO and, up to 32K tokens, on the RTX 5090;
  at 64K and 100K the RTX 5090 decoded 2-3% slower, within the variation of fifteen rounds.
- **The Studio's current route now pins this 262K v0.1.42 profile.** The new route's own ledger records two G23
  passes; the qualified 0.1.41 route stays with the PRO's 131K rollback profile (2026-10-12 update above).

## Update, 2026-10-11: the pair with the display on the RTX 3090 qualifies (predecessor)

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-4090--rtx-3090-every-gate-2026-10-11-stock-strata-v0142-stock-omp-1889))

- **The owner qualified the pair's pipeline-windows profile.** Its ledger has 21 pass and 3 not applicable (G22
  images, G23 remote clients and G25 runtime comparison, which compares single-GPU profiles only), and
  `verify_release.py --require-ready` passes. Ledger:
  [RTX 4090 + RTX 3090](../releases/win11-rtx3090-rtx4090-iq3s-131k-pw2-strata0.1.42-omp18.8.9/qualification.json).
- **Stock layer split, plus stock's pipeline windows 2.** Stock Strata v0.1.42 with stock OMP 18.8.9 runs
  Qwen3.8-Flash-Next IQ3_S at 131,072 tokens across both cards (`--gpus all`, `--layer-split auto`,
  `--pipeline-windows 2`; profile field `strata.pipeline_windows`), without batch slots. The RTX 4090 (GPU 0) runs
  layers 0-31; the desktop-driving RTX 3090 (GPU 1) runs layers 32-47 and the head. The 2026-10-10 measurements
  found pipeline windows 2 decoding 9-13% faster than the plain split, with prefill unchanged.
- **Every measured gate passed on its first run.** G10-G21, G24 and G26 passed in one requalify run on a fresh
  root (2026-10-11, 01:01-01:56Z), with model shards linked from the measurement root; this was G26's second root.
  G10 and G20 record both cards completely, and `start` passed its check for stock's decode-capable pipeline line.
- **The scored coding evaluation matches the RTX 3090 alone's first IQ3_S ledger:** 15/18, with tool-loop 0/3
  as on that Strata v0.1.31 ledger. The non-scored pilot was 6/6. Qualification is about integration correctness,
  not task quality; all attempts and their failures count.
- **At that qualification there was no earlier two-card rollback.** The qualified single-card RTX 3090
  profiles name GPU 0, now the RTX 4090; single-card `start` checks only that GPU 0 is free and would run there,
  although `doctor` reports the model mismatch. Those profiles stay qualified for an RTX 3090 host with one card.
  The pair's Coder IQ1_M, IQ3_XXS, plain IQ3_S and calibrated slots4-tips profiles stay drafts.

## Update, 2026-10-10: the RTX PRO 6000 qualifies at 262K context

<details>
<summary>2026-10-10 decision details (Strata v0.1.41 + OMP 18.8.6 on RTX PRO 6000 at 262K)</summary>

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-pro-6000-at-262k-every-gate-2026-10-10-stock-strata-v0141-stock-omp-1886))

- **The owner qualified the 262K RTX PRO 6000 profile.** Its ledger has 21 pass and 3 not applicable (G22, G23 and
  G25, with their capabilities or claims off), and `verify_release.py --require-ready` passes. Ledger:
  [RTX PRO 6000, 262K](../releases/win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.41-omp18.8.6/qualification.json).
- **Only the context changes.** Stock setup's plan at 262,144 tokens, the model's trained context, sets
  `--max-context 262144` and keeps KV streaming, four batch slots, parking and 32K prompt chunks; OMP is given
  261,120 tokens and the RAM floor at start rises from 72 to 74 GiB. The 131K profile with the same tuple is its
  rollback.
- **G18 first failed on a fixture sized for 131K windows.** Its production long session was a fixed 20 documents,
  which peaked at 162,071 tokens, under this window's 221,952-token compaction threshold, so OMP never compacted.
  The gate fixtures now follow the profile's window; the rerun passed G17 (a 211,806-token session) and G18
  (compaction at 222,868 tokens), and the failure stays in the ledger. Every other gate passed on the first run.
- **The coding evaluation is at least the 131K profile's:** pilot 5/6 and scored 17/18 (15/18 on the 131K profile),
  with the tool-loop task at 2/3. Qualification is about integration correctness, not task quality.
- **The 0.1.41 Mac client route remains qualified for the 131K rollback profile.** The Studio's current route
  has its own ledger and two G23 passes for the current 262K v0.1.42 profile (2026-10-12 update above).

</details>

## Update, 2026-10-09: on Terminal-Bench the PRO's Strata v0.1.41 profile passes 23 of 30

<details>
<summary>2026-10-09 decision details (PRO Terminal-Bench 23/30 on Strata v0.1.41 + OMP 18.8.6)</summary>

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-pro-6000-every-gate-2026-10-08-stock-strata-v0141-stock-omp-1886))

- **Four more than the 18.8.3 profile and none fewer.** On the same 30 Terminal-Bench 2.1 tasks, one attempt each,
  the current PRO profile passed 23 against 19 (21 against 17 on the earlier 28): both passed 19 and only this
  profile passed 4 (exact McNemar p = 0.125), at a median 1.04x the agent time on the 19 both passed. Strata
  (v0.1.40.3 to v0.1.41) and the harness's OMP (18.8.3 to 18.8.6) changed together, so neither takes the credit alone.
- **It meets the bar set beforehand for an improvement claim** (four more of 30 at no more than twice the agent
  time), but on one attempt the difference is not significant. It is no regression: every trial has a verdict, and
  the failures are four agent time limits, all of which also timed out before, and three wrong or incomplete results.
- **The profiles do not change.** The v0.1.41 profile stays current; qualification is about integration
  correctness, not task quality.

</details>

## Update, 2026-10-09: the RTX PRO 6000 is qualified for remote use from a Mac

<details>
<summary>2026-10-09 decision details (first Mac Studio remote route to RTX PRO 6000, v0.1.41 + OMP 18.8.6)</summary>

([REMOTE.md](REMOTE.md))

- **The owner qualified the client route `client-rtxpro6000-strata0.1.41-omp18.8.6`.** Stock OMP 18.8.6 on a Mac
  Studio reaches the then-current 131K RTX PRO 6000 profile through an SSH local forward that the foreground
  `launch-omp` owns. This route remains qualified for that profile as a rollback.
  Its own ledger has G23 passing, and `verify_release.py --require-ready` passes.
- **What G23 covered:** a missing key refused before launch, a wrong key refused with 401, stream TTFT 0.19 s through
  the tunnel, a dropped tunnel failing only the turn in flight, and nonce recall after tunnel, client and server
  restarts. A plain `launch-omp` turn from the Mac answered as instructed.
- **The GPU is still shared with another tenant on that host.** The operator stops it before `start` and restores
  it after `stop`; the integration's exclusive-GPU check is unchanged. The route qualifies neither a fleet nor another
  client platform, and the retired RTX 4090 route drafts are gone.

</details>

## Update, 2026-10-09: Strata v0.1.41 with OMP 18.8.6 qualifies on the RTX 5090

<details>
<summary>2026-10-09 decision details (Strata v0.1.41 + OMP 18.8.6 on RTX 5090)</summary>

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-5090-every-gate-2026-10-09-stock-strata-v0141-stock-omp-1886))

- **The owner qualified the RTX 5090 profile.** Its ledger has 21 pass and 3 not applicable (G22, G23 and G25, with
  their capabilities or claims off), and `verify_release.py --require-ready` passes. Ledger:
  [RTX 5090](../releases/win11-rtx5090-coder-iq1m-131k-strata0.1.41-omp18.8.6/qualification.json).
- **Only Strata and OMP change.** The Coder IQ1_M pins, the llama.cpp archive, the Python lock and the stock setup
  plan are the 18.8.4 profile's, which is now its rollback, with the fourth tuple before it.
- **The coding evaluation is within one attempt of the 18.8.4 profile:** pilot 6/6 (5/6 before) and scored 15/18
  (16/18 before), with the tool-loop task at 1/3 on both and one multifile-regression attempt failing.
  Qualification is about integration correctness, not task quality.
- **Speed and resources are unchanged:** readiness 11.7 s, 105K-token cold prefill 14.5 s, GPU peak 30,836 MiB.
- **The RTX 3090 stays on Strata v0.1.40.3 with OMP 18.8.4;** this tuple's profile for it is a draft with no runs.

</details>

## Update, 2026-10-08 (night): Strata v0.1.41 with OMP 18.8.6 qualifies on the RTX PRO 6000

<details>
<summary>2026-10-08 (night) decision details (Strata v0.1.41 + OMP 18.8.6 on RTX PRO 6000 at 131K)</summary>

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-pro-6000-every-gate-2026-10-08-stock-strata-v0141-stock-omp-1886))

- **The owner qualified the RTX PRO 6000 profile.** Its ledger has 21 pass and 3 not applicable (G22, G23 and G25,
  with their capabilities or claims off), every measured gate passed on its first run, and
  `verify_release.py --require-ready` passes. Ledger:
  [RTX PRO 6000](../releases/win11-rtxpro6000-iq3s-131k-slots4-parking-strata0.1.41-omp18.8.6/qualification.json).
- **Strata and OMP both change; the PRO's choices do not.** It keeps IQ3_S, four batch slots, parking and 32K prompt
  chunks, and the stock setup plan is the 18.8.4 profile's, including `--parallel 4` and both stock
  recommendations. The 18.8.4 profile is its rollback, with the 18.8.3 and v0.1.40.2 profiles before it.
- **The coding evaluation matches the 18.8.4 profile:** pilot 5/6 and scored 15/18, with the tool-loop task failing
  all three scored attempts on both. Qualification is about integration correctness, not task quality.
- **The RTX 5090 and RTX 3090 stay on Strata v0.1.40.3 with OMP 18.8.4.** The tuple's profiles for them are drafts
  with no runs; every gate in their ledgers is not run.

</details>

## Update, 2026-10-08: Strata v0.1.40.3 with OMP 18.8.4 qualifies on the RTX PRO 6000, RTX 5090 and RTX 3090

<details>
<summary>2026-10-08 decision details (Strata v0.1.40.3 + OMP 18.8.4 on RTX PRO 6000, RTX 5090 and RTX 3090)</summary>

([MEASUREMENTS.md](MEASUREMENTS.md#three-gpus-every-gate-2026-10-08-stock-strata-v01403-stock-omp-1884))

- **The owner qualified all three profiles.** Each ledger has 21 pass and 3 not applicable (G22, G23 and G25, with
  their capabilities or claims off), and `verify_release.py --require-ready` passes. Ledgers:
  [RTX PRO 6000](../releases/win11-rtxpro6000-iq3s-131k-slots4-parking-strata0.1.40.3-omp18.8.4/qualification.json),
  [RTX 5090](../releases/win11-rtx5090-coder-iq1m-131k-strata0.1.40.3-omp18.8.4/qualification.json),
  [RTX 3090](../releases/win11-rtx3090-coder-iq1m-131k-strata0.1.40.3-omp18.8.4/qualification.json).
- **On the PRO only OMP changes.** The stock setup plan is the 18.8.3 profile's, including `--parallel 4` and both
  stock recommendations. The 18.8.3 profile is its rollback, with the v0.1.40.2 profile before it.
- **The RTX 5090 and RTX 3090 move from the fourth tuple to the current one,** with the same Coder IQ1_M at
  131,072 tokens. The fourth tuple's profiles stay qualified as their rollbacks and as the RTX 4090's record.
- **One gate needed a rerun on the PRO.** G16's predicate counted mentions of `append.py`, not its runs. After the
  fix (`2c32e2b`) the rerun passed; the failed receipt stays in the ledger.
- **The coding evaluation is within one attempt of the predecessors:** 15 of 18 on the PRO (16 on 18.8.3; the
  tool-heavy task 0/3 against 1/3), 16 on the RTX 5090 and 15 on the RTX 3090 (as on the fourth tuple).
  Qualification is about integration correctness, not task quality.

</details>

## Update, 2026-10-07 (evening): the RTX PRO 6000 qualifies with batch slots and conversation parking

<details>
<summary>2026-10-07 (evening) decision details (RTX PRO 6000 with batch slots and parking, v0.1.40.3 + OMP 18.8.3)</summary>

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-pro-6000-with-batch-slots-and-parking-every-gate-2026-10-07-stock-strata-v01403-stock-omp-1883))

- **Strata v0.1.40.3 with OMP 18.8.3 qualifies on the RTX PRO 6000, with three stock setup choices pinned.**
  `--parallel 4` is stock's recommendation for this card: up to four requests decode together, and OMP may send the
  server four at once. `--conversation-cache-mib 8192` parks up to four conversations in host RAM.
  `--prefill auto:32768` reads prompts in 32K chunks. Every applicable gate passed at the first attempt (21 pass;
  G22, G23 and G25 not applicable);
  [ledger](../releases/win11-rtxpro6000-iq3s-131k-slots4-parking-strata0.1.40.3-omp18.8.3/qualification.json).
- **What it buys, measured.** Four overlapping requests decode 19% faster in total, and each slot's tokens equal
  its solo run. A conversation interleaved with another comes back from its parked or held state instead of being
  read again (G19: 20,669 of 20,698 tokens reused, 0.34 s instead of 3.3 s). Long prompts read 8-24% faster (G17).
  The coding evaluation is unchanged at 16 of 18.
- **What it costs.** 2.9 GB more VRAM in use, 11 GB more engine commit (the parking budget and the slots), and 2 s
  more to readiness. A request alone gains nothing from the slots.
- **Terminal-Bench: 19 of 30 on this profile,** with the OMP 18.8.3 harness (17 of the earlier 28). The earlier PRO
  runs used OMP 18.5.0, so they are context, not a paired comparison: v0.1.40.1 passed 21 (exact McNemar p = 0.73)
  and v0.1.39 19. Trials ran one at a time, so the slots stayed idle. Qualification is about integration
  correctness, not task quality.
- **The v0.1.40.2 profile stays qualified,** and its root is the rollback installation.

</details>

## Update, 2026-10-07 (later): the RTX PRO 6000 tuple qualifies, with OMP's speculative compaction off

<details>
<summary>2026-10-07 (later) decision details (RTX PRO 6000 on v0.1.40.2 + OMP 18.8.0, speculative compaction off)</summary>

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-pro-6000-every-gate-2026-10-07-stock-strata-v01402-stock-omp-1880))

- **Strata v0.1.40.2 with OMP 18.8.0 qualifies on the RTX PRO 6000.** The owner's rule for a qualification is the
  newest stable release of both components. Every applicable gate passed at the first attempt: 21 pass, and G22,
  G23 and G25 are not applicable. The profile serves IQ3_S at 131,072 tokens with every expert in VRAM;
  [ledger](../releases/win11-rtxpro6000-iq3s-131k-strata0.1.40.2-omp18.8.0/qualification.json).
- **The integration turns OMP's speculative compaction off.** Near its compaction threshold OMP 18.8.0 sent the
  engine a background summary. With one sequence and one in-flight request, that held the next turn for 17 s and
  evicted the 105K-token live prefix. The owner held the profile as a candidate until it was fixed. The rendered
  settings now set `compaction.asyncEnabled: false` (OMP still compacts at the threshold), and a host-free test fails
  if the speculation reaches the engine. G17, G18 and G24 then passed again on the PRO, and the near-limit session
  took 20.7 s instead of 50.7 s.
- **Terminal-Bench has not measured this pair.** Its 20 of 28 belongs to Strata v0.1.40.1 with OMP 18.5.0, the
  result that made IQ3_S on v0.1.40.x the PRO's candidate. Qualification is about integration correctness, not task
  quality.
- **The earlier PRO drafts keep their ledgers, with no gate run;** the installed v0.1.39 and v0.1.40.1 roots remain as
  rollback installations.

</details>

## Update, 2026-10-07: on Terminal-Bench the largest stock build ties IQ3_S; IQ3_S stays the PRO's model

<details>
<summary>2026-10-07 decision details (UD-Q4_K_XL vs IQ3_S on Terminal-Bench, drafts only)</summary>

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-pro-6000-against-the-rtx-4090-2026-10-06-stock-strata-v0139-stock-omp-1850))
Drafts only: no gate ran.

- **UD-Q4_K_XL's higher fidelity bought no task quality.** On 30 Terminal-Bench 2.1 tasks, one attempt each, both
  builds passed 19, and each passed 3 that the other failed. The bar set beforehand for replacing IQ3_S was 4 more
  tasks, so IQ3_S stays and its prompt-speed lead decides.
- **One failure class has two causes, each fixed upstream.** In 3 of the 22 failures (2 with IQ3_S, 1 with
  UD-Q4_K_XL) the last turn ended its reasoning with a complete tool call that v0.1.39 returns as reasoning text. OMP
  retries such a stop, but 18.5.0 drops the retry once the run has restarted, as all three had, so they ended
  mid-task. Strata v0.1.40 and v0.1.40.1 turn such a call into a real one, and OMP 18.5.1 keeps the retry; neither has
  been measured on these tasks.
- **Two tasks fail for any model that leaves its server to OMP.** The benchmark harness runs `omp --print`, and OMP's
  service broker stops its services 3 s after omp exits, before the task's checks connect. Absolute scores here
  understate the model; the paired comparison is unaffected. Stock `OMP_DAEMON_IDLE_GRACE_MS` lengthens that grace
  (scripted check), so a harness can keep the services for every arm without changing what the model sees.

</details>

## Update, 2026-10-06 (later): IQ3_S stays the PRO's model; the largest stock build costs prompt speed

<details>
<summary>2026-10-06 (later) decision details (IQ3_S vs UD-Q4_K_XL on RTX PRO 6000, drafts only)</summary>

([MEASUREMENTS.md](MEASUREMENTS.md#rtx-pro-6000-against-the-rtx-4090-2026-10-06-stock-strata-v0139-stock-omp-1850))
Drafts only: no gate ran.

- **IQ3_S on the PRO passed 55 of the 60 private tasks**, three of its misses 0.99 near-passes, in 0.39x the
  4090's time. It remains the PRO's model.
- **Stock UD-Q4_K_XL fits the PRO's VRAM** (all experts resident) and decodes at 0.85-0.90x IQ3_S. Its prefill is
  0.43-0.73x, so an agent turn on a long cached prompt takes about twice as long (3.1 s against 1.4 s). Whether its
  higher fidelity buys task quality is being measured on a harder, public task set before any profile change.
- **Larger open models that do not fit 96 GB of VRAM are not practical on one card here.** Comparison-only
  llama.cpp runs that spilled experts into system RAM decoded at 10-17 tokens/s, bound by CPU-side expert work.

</details>

## Update, 2026-10-06: an RTX PRO 6000 runs IQ3_S 2.2-2.3x faster than the RTX 4090, every expert in VRAM

<details>
<summary>2026-10-06 decision details (RTX PRO 6000 vs RTX 4090 on IQ3_S, draft only)</summary>

The RTX PRO 6000 replaced the RTX 4090 in its host and ran the same IQ3_S model on Strata v0.1.39
([MEASUREMENTS.md](MEASUREMENTS.md#rtx-pro-6000-against-the-rtx-4090-2026-10-06-stock-strata-v0139-stock-omp-1850)).
Draft only: no gate ran.

- **IQ3_S belongs on the PRO.** Decode 258-271 tokens/s at 8K-100K against 115-116, prefill 1.6-1.9x, and time to
  first token at 100K 13.6 s against 25.3 s, with all 24,576 experts in VRAM where the 4090 fetched its cache misses
  over PCIe. It passed all 12 screen tasks (10 on the 4090), one attempt each; the 60-task run comes next.
- **Keep the stock flags.** Stock setup plans the 4090's flags for 96 GB, and `--expert-cache auto` already makes
  every expert resident; about 40 GB stays free for longer contexts or a second model, which would be a new profile.
- **The card's host requirements are firmware, not tuning:** Re-Size BAR off for POST on this board, and the card's
  own power adapter. Sustained agent work held about 450 W and 79 °C on the core with no slowdown.

</details>

## Update, 2026-10-05: Strata v0.1.39 decodes faster on the RTX 3090; its hybrid-CPU change shows no clear gain

<details>
<summary>2026-10-05 decision details (Strata v0.1.39 vs v0.1.38 on RTX 3090 and RTX 4090, drafts only)</summary>

Strata v0.1.39 with stock OMP 18.5.0 ran beside v0.1.38 on the RTX 3090 and the RTX 4090, same model files, versions
alternating on each card ([MEASUREMENTS.md](MEASUREMENTS.md#strata-v0139-against-v0138-2026-10-05-stock-omp-1850)).
Drafts only: no gate ran.

- **Use v0.1.39 for the next Strata profiles.** On the RTX 3090 it decodes 3-7% (IQ3_S) and 5-10% (Coder) faster
  than v0.1.38 at 8K-100K tokens, with the same flags; prefill is unchanged. On agent work the Coder kept its
  outcomes (42/44 base tasks against 43/44) and took a median 0.84× the time on the tasks both passed; IQ3_S passed
  10 of the 12 screen tasks against 11, within the hard tier's attempt-to-attempt flips.
- **Stock's new `--pool-workers 15` for the RTX 4090 host's hybrid i9-14900K brought 2-4%, within run-to-run
  spread**, not the large gain upstream measured on an i9-14900KF. The profile pins stock's value; no hand tuning.

</details>

## Update, 2026-10-04: on the owner's kind of work, Flash-Next beats the 27B

<details>
<summary>2026-10-04 decision details (private 60-task evaluation: IQ3_S, Coder IQ1_M and NInfer 27B)</summary>

The frozen evaluation cannot rank models: five of its six tasks pass for every model and the sixth fails for every
one. A private 60-task set shaped like the owner's local work now informs model choice: development in a private
TypeScript monorepo, and analysis, spreadsheets, repair, statement programs and judgment over synthetic financial
documents, one attempt per model and task
([MEASUREMENTS.md](MEASUREMENTS.md#the-models-on-the-owners-kind-of-work-2026-10-04-a-private-60-task-set)). It is
comparison evidence only; no gate or ledger changes.

- **The original Flash-Next at IQ3_S is the strongest local model: 58/60**, against 54/60 for the Coder IQ1_M and
  49/60 for Qwen3.8 27B on NInfer. It passed every task the 27B passed and nine more (exact McNemar p = 0.004);
  its lead over the Coder (5 to 1) is within chance at this size.
- **Run IQ3_S, not the Coder, wherever the RAM holds it, coding included.** "For coding the Coder stays the choice"
  (2026-10-02) rested on the frozen evaluation's tie; here IQ3_S passed all 26 development tasks against the
  Coder's 23. The RTX 4090 with 192 GB ran it; the RTX 3090's calibrated 128 GB draft is the same model, not
  measured on this set. It is the slowest arm: on the RTX 4090, a median 1.5-1.9× the 27B's RTX 5090 time.
- **On the RTX 5090, whose 47 GiB cannot hold IQ3_S, the Coder on Strata leads the 27B on NInfer for agent work,
  though not significantly.** Over two attempts of every task (the second all on that GPU; the Coder's first base
  attempts ran on the RTX 3090) it passed 107 of 120 against 99: better on 11 tasks, worse on 5 (sign test p = 0.21;
  mean pass rate 89% against 83%, task-bootstrap 95% interval -0.8 to +14 points), in a median 0.90× of the 27B's
  time per task on the RTX 5090. Each model's two attempts disagree on 9-11 of the 60 tasks. The 27B's malformed tool
  calls returned as text (four of 29 hard attempts in the first round) did not recur in its second; three of the
  Coder's 120 attempts ended in OMP's thinking-loop detector. The 2026-10-03 "keep NInfer" rested on the frozen
  evaluation; switching the production lane is the owner's decision, and NInfer still restores saved sessions after a
  restart where Strata re-reads the transcript.
- **A lead with subagents does not pay off on this work.** Neither lead delegates on its own, with stock prompts or
  when its system prompt says to. Asked in every request to use its subagents, the Coder lead on the RTX 5090
  delegated in 12 of 13 hard tasks, mostly read-only `scout` runs on the RTX 3090, and passed 7 against the 8 it
  passed alone, taking a median 1.54× as long. Run single-model sessions, and ask for subagents in a request only
  when the work splits into independent pieces.

</details>

## Update, 2026-10-03: Strata against NInfer — keep NInfer, switch nothing

<details>
<summary>2026-10-03 decision details (G25 paired comparison against NInfer and durability review)</summary>

The first real G25 runs put the fifth-tuple drafts (stock Strata v0.1.38, stock OMP 18.5.0, Coder IQ1_M 131K)
against what each host already runs, through the same frozen evaluation and one pinned OMP binary
([MEASUREMENTS.md](MEASUREMENTS.md#paired-coding-evaluation-against-ninfer-g25)):

- **RTX 5090: keep omp-ninfer v0.10.0.** Strata 15/18, NInfer 14/18, but NInfer was faster: Strata's paired median
  task took 1.39× NInfer's and its summed wall 839 s against 733 s. NInfer decodes faster at the tasks' contexts;
  Strata's 3× faster long-prompt reading and 2.4× faster restart do not make up for it here.
- **RTX 3090: no reason to switch.** 15/18 each with the same three tool-loop failures, paired median ratio 0.98,
  summed wall 1,905 s against 2,028 s. Strata restarts in 25 s against 114 s and reads a 100K prompt in 41 s against
  160 s; NInfer brings saved sessions back after a restart. The RTX 3090 serves no fleet route.
- **RTX 4090 with 192 GB: no reason to switch.** After a memory fix (DDR5-5200 with Intel's default CPU power
  settings; DDR5-5600 failed under load), the Coder against the host's native NInfer v0.6.10 lane: 15/18 each with
  the same three tool-loop failures, paired median ratio 0.98, summed wall 1,133 s against 1,231 s. Strata reads a
  100K prompt in 19 s against 62 s and restarts in 15-18 s against 34-75 s. Unlike on the other hosts, stock
  calibration keeps a lower PCIe share here, worth up to 13% decode (one probe each): the best measured settings are
  calibrated IQ3_XXS (stock setup's model choice, 164-174 tokens/s) for decode, the calibrated Coder for long
  prompts and coding, and the Coder 262K beyond 131K tokens (no cost below 100K). A decode up to 13% faster would
  not bring the 0.98 ratio near the 0.80 that "faster" requires (an estimate; the comparison was not rerun
  calibrated).

Neither frozen claim, more completions or faster joint successes, holds on any GPU, so the condition for
switching a host to Strata (clearly better) is not met.

**Durability: do not port NInfer's.** Stock Strata v0.1.38 already has a native prompt cache, an engine-silence
watchdog and opt-in RAM conversation parking (`--conversation-cache-mib`, `--conversation-cache-slots`: alternating
conversations keep their KV in a bounded host-RAM cache), which covers what NInfer's host KV pool does for one user.
It has no disk-persisted sessions, no Responses `previous_response_id`, and runs one sequence at a time. Porting
NInfer's disk checkpoints would be a large change and would need AGENTS.md's no-durable-engine-state boundary
lifted; with cold restarts of 14-26 s and a 100K re-read of 14 s (RTX 5090) to 41 s (RTX 3090), section 3's
conclusion stands. If parking is wanted, it is a stock flag: a new profile id, not a port.

</details>

## Update, 2026-10-03: the fourth tuple qualifies on three GPUs

<details>
<summary>2026-10-03 decision details (fourth tuple qualification on RTX 5090, RTX 3090 and RTX 4090 low-RAM)</summary>

All 21 applicable gates pass in each fourth-tuple ledger; G22 (images), G23 (remote clients) and G25 (runtime
comparison) are not applicable to these local, text-only profiles. Evidence and scrubbed results:
[RTX 5090](../releases/win11-rtx5090-coder-iq1m-131k-strata0.1.34-omp18.4.10/qualification.json),
[RTX 3090](../releases/win11-rtx3090-coder-iq1m-131k-strata0.1.34-omp18.4.10/qualification.json),
[RTX 4090, low-RAM](../releases/win11-rtx4090-coder-iq1m-131k-lowram-strata0.1.34-omp18.4.10/qualification.json);
figures and measurement boundaries in [MEASUREMENTS.md](MEASUREMENTS.md).

- **G04 passes for the first time on all three GPUs' profiles.** Stock Strata v0.1.34 includes the unfinished-call
  fix shipped in v0.1.31; stock OMP 18.4.10 includes its corresponding fix. A call cut off mid-arguments is refused,
  not executed with partial arguments. No fork or locally patched binary is needed.
- **G15's failures remain recorded, and its probe correction is explicit.** The RTX 5090 failed
  `g15-20261002T025312Z-8c4047` and `g15-20261002T032432Z-3a4126` with the earlier probe. Commit `cb31418`
  changes the recall prompt after interruption to withdraw the interrupted essay first (`RECALL_AFTER_INTERRUPT`);
  it changes neither the engine nor the requirement to recall the transcript's fact on the next turn. The corrected
  probe passed as `g15-20261003T032448Z-de222a`, published on 2026-10-03. The RTX 4090 had already passed and
  passed the corrected repeat, `g15-20261003T032520Z-78f0cc`. The RTX 3090's earlier probe failed once and then
  passed `g15-20261002T032128Z-191f17`; its corrected repeat passed as `g15-20261003T043756Z-122117`. None of this
  is durable engine-state restoration: a restart replays the transcript and cold-prefills it.
- **The RTX 4090's compaction rerun is not a clean first pass.** Its reduced-threshold G18 probe failed once;
  the repeat passed. Both the failed combined receipt `g18l-20261002T023456Z-79336a` and passing
  `g18l-20261002T030838Z-c64d0c` stay in the ledger. Production long-session compaction itself passed both runs.
- **Integration qualification is not a perfect coding score.** The frozen evaluation verified 16/18 attempts on
  the RTX 5090 and 15/18 on each 24 GB GPU. The tool-heavy task scored 1/3, 0/3 and 0/3 respectively; every other
  task scored 3/3. G24 requires complete, independently verified reporting, with failed tasks in the denominator,
  not quality superiority. The RTX 4090's 32 GiB low-RAM fit leaves just 0.44 GB available at its worst sample;
  qualification is for that tested configuration, not a claim of capacity for other workloads.
- **Use the fourth tuple; retain the earlier installations for rollback.** The first and second RTX 5090
  candidates and third-tuple 24 GB profiles keep their original, unqualified ledgers and roots. Fifth-tuple drafts,
  larger-model/context variants and remote-client routes gain no qualification from this result. Durable state,
  multi-tenancy and comparison with other runtimes remain outside this decision.

</details>

## Update, 2026-10-03: Strata's own calibration changes nothing for the Coder

<details>
<summary>2026-10-03 decision details (stock calibration on RTX 5090, RTX 4090 low-RAM and RTX 3090)</summary>

Stock setup ends an interactive install by offering its calibration (`tools/calibrate.py`, default yes); `--yes`
installs and the guarded install skip it, so every earlier measurement ran with the engine's defaults. Run unchanged
on each installed root, the stock tool keeps every default for the Coder on the RTX 5090, the RTX 4090 (low-RAM)
and the RTX 3090: the qualified profiles already are Strata's calibrated configuration. Only IQ3_S on the RTX
3090's Gen3 x8 link keeps `--pcie-frac 0.20 --spec-min-p 0.70`. Pinned as a draft and measured beside the
uncalibrated root, it decodes 4-5% faster up to 8K tokens, no faster from 32K, and scores the same 15/18, so the
IQ3_S configuration for work outside coding is the calibrated draft. Profiles may now pin such a stock result
(`strata.calibration`, a new profile id that install applies with stock `calibrate.apply`); setup never calibrates
on its own. Evidence: `docs/MEASUREMENTS.md`.

</details>

## Update, 2026-10-03: longer contexts for the Coder on the RTX 3090

<details>
<summary>2026-10-03 decision details (262K and 524K long-context drafts on 128 GB RTX 3090)</summary>

The Coder's trained 262K context is the long-context configuration to use on the 128 GB RTX 3090: it decodes as at
131K up to 100K tokens, 81-89 tokens/s at 200K-250K, and a cold 250K-token prompt takes 2.3 min. Stock setup's
experimental yarn scaling to 524K also runs (a cold 512,000-token prompt: 6.7 min, then 72 tokens/s) at 3-5% lower
decode below 100K, but it changes the model at every position and its coding evaluation is still owed, so it stays
a draft for work that needs more than 262K. Evidence: `docs/MEASUREMENTS.md`.

</details>

The two updates and original three-part assessment below are retained as dated 2026-09-30 / 2026-10-01 history, not
today's verdict or blocker list.

## Update, 2026-10-02: which model the RTX 3090 should run with 128 GB

<details>
<summary>2026-10-02 decision details (128 GB RTX 3090 model selection, drafts only)</summary>

After its RAM upgrade (128 GB of DDR4-3200) the RTX 3090 ran three models with stock Strata v0.1.36 and stock OMP
18.4.12 as draft profiles, measured for variant selection only (`scripts/perf_probe.py` and the frozen evaluation;
no gate ran, every ledger stays draft): the Coder IQ1_M, the original model's IQ3_S, and Unsloth's experimental
UD-Q4_K_XL with every expert in RAM. Evidence: `docs/MEASUREMENTS.md`.

- **The most capable model the RAM unlocks is the original Flash-Next at IQ3_S**, which Strata's notes say matches
  the full BF16 model. It now decodes 93-96 tokens/s (56-66 at 64 GiB), within 10% of the Coder, because stock setup
  streams its KV cache to RAM; prefill stays at half the Coder's (88 s against 43 s for a 100K-token prompt).
- **For coding the Coder stays the choice.** On the frozen evaluation IQ3_S scores the Coder's 15/18 and fails the
  same exact-money assertion, with a 29% longer median task. Candidate profiles keep the Coder IQ1_M; the IQ3_S
  drafts are the configuration to use when work outside coding matters. Its 262K draft (the model's trained
  context) still decodes 84 tokens/s at 250K tokens; a cold 256K-token prompt takes about 4 min.
- **UD-Q4_K_XL is not worth running on this host.** It runs at half IQ3_S's speed, restarts in 2-2.5 min (past the
  frozen evaluation's 120 s restart hook, which ended its batch), and gained nothing on the tasks it completed.
- **More RAM leaves the Coder unchanged**: the same flags, and a 100K-token cold prefill within 2% (43.2 s against
  44.0 s).

</details>

## Update, later on 2026-10-01: the third tuple on two 24 GB hosts

<details>
<summary>2026-10-01 (later) decision details (third tuple drafts on RTX 3090 and RTX 4090)</summary>

Stock Strata v0.1.31 and stock OMP 18.4.8 ran the complete real-host sequence on an RTX 3090 host with 64 GiB of
RAM and on an RTX 4090 host with 32 GiB of RAM (stock low-RAM mode), as draft profiles in fresh roots, without
touching the RTX 5090 or its other tenant. Evidence: `releases/win11-rtx3090-coder-iq1m-131k-strata0.1.31-omp18.4.8/`,
`releases/win11-rtx4090-coder-iq1m-131k-lowram-strata0.1.31-omp18.4.8/` and `docs/MEASUREMENTS.md`. The decisions
below stand for the RTX 5090 candidate; this update changes what blocks qualification and where the route can run.

- **G04 is the only failing gate on both hosts, and now only OMP's half is open.** Strata v0.1.31 no longer
  presents an unfinished call as complete (Strata#231); stock OMP 18.4.8 still runs it. A binary built from
  can1357/oh-my-pi#13868's head answers it with an error result and writes nothing; #13868 was merged on
  2026-10-01, after OMP 18.4.9 was published, so no release carries it yet. The suite now holds a cut-off call to
  the contract it already applied to a length cut: the call never runs, and the client may fail the turn or answer
  with an error. An OMP release carrying that fix will turn the composed reproducer into an unexpected success;
  qualification then needs that release in a profile and a host-free G04 run, plus the real-host gates on
  whichever host the profile names.
- **Every other gate passes on both hosts.** Evaluation 17/18 on the RTX 3090 and 15/18 on the RTX 4090 (the
  tool-heavy task 2/3 and 1/3; 4 of 12 across the four scored batches of this model). Decode runs at 79-113 tokens/s
  (RTX 3090) and 104-126 tokens/s (RTX 4090) against 148-206 on the RTX 5090; a 100K-token cold prefill takes 44 s
  and 21 s against 16 s.
- **The route no longer needs the RTX 5090.** Its costs move to the choice of host: slower prefill on the RTX 3090
  (PCIe Gen3 x8), and on the 32 GiB RTX 4090 almost no RAM reserve (0.37 GB available at the worst sample). Both
  hosts are getting more RAM (128 GB and 192 GB); the RTX 4090's low-RAM-off profile
  (`win11-rtx4090-coder-iq1m-131k-strata0.1.31-omp18.4.8`) is ready for that, and the RTX 3090 profile is unchanged
  by it (its setup choices do not depend on RAM above 35 GiB). Which host the route should live on is the owner's
  choice; until then the RTX 5090 profile stays the current candidate.
- **The larger original model does not fix the task the Coder fails.** An exploratory run of Strata's
  best-quality size of the original Flash-Next (IQ3_S) on the RTX 3090 scored 15/18 with the tool-heavy task
  0/3, every attempt on the same exact-money assertion, at about half the Coder's speed and with 0.72 GB of commit
  to spare on 64 GiB. Every candidate profile keeps the Coder IQ1_M.

</details>

> **Historical baseline assessment (2026-09-30 / 2026-10-01):** Sections 1–3 below record the original assessment of
> the second RTX 5090 candidate (`win11-rtx5090-coder-iq1m-131k-strata0.1.30-omp18.4.6`, Strata v0.1.30 + OMP
> 18.4.6) on 2026-10-01, before G04 was resolved upstream and qualified in the fourth tuple on 2026-10-03. They are
> preserved as the baseline record; for today's qualified profiles and boundaries, see the summary at the top of
> this document.

## 1. Integration readiness: working candidate, one upstream blocker left

<details>
<summary>Original 2026-10-01 assessment of section 1 (Strata v0.1.30 + OMP 18.4.6, when G04 was still open)</summary>

**Passed.** These capabilities are supported within the limits stated. The last row is host-free; every other row
ran on the real host on 2026-10-01.

| Gate | Result |
|---|---|
| G10 | Pinned identity on the actual host (deep re-hash of every artifact), and exclusive GPU use |
| G11 | Typed read/glob/edit/bash tool loops through the real stock client: 3/3 tracer runs |
| G12 | Live prefix reuse inside a session: 12/12 continuations |
| G13 | Loopback only, with authentication on every model and control route including `/status`. The launcher fails closed on a missing key. All model roles, including compaction, route locally; 0 non-loopback events with the guard. |
| G14 | Cancellation while generating, while queued, failed tools and transport loss: the next turn is valid. **The queued-cancel engine crash of the first candidate is fixed** (Strata v0.1.28+; `g14q` passes 3/3 scenarios). |
| G15, G16 | Continuing after an engine, client or full server restart from OMP's own transcript: replay with a full re-prefill, never state restoration |
| G17 | The 131,072 window: exact server limit, near-limit tool turns, explicit overflow |
| G18 | OMP compaction at a reduced threshold, and at the production threshold in a long session |
| G19 | Interleaved sessions, resume and branch |
| G20 | Controlled lifecycle with no orphans, the first candidate's root and the host's unrelated state preserved |
| G21 | A measured resource fit: no watchdog stop, OOM or CUDA error in 521 logged requests |
| G26 | Every `docs/QUICKSTART.md` command into a second root, the documented `launch-omp` example included; 15 of 17 generated files byte-identical to the first root, only the engine differs |
| G00–G03, G05, G06 | Source audit, pins, client isolation, real OMP 18.4.6 against scripted streams and the real v0.1.30 frontend, lifecycle edge cases, public CI |

**Failed, release-blocking (upstream defect; details in `docs/UPSTREAM.md`).**

- **G04.** When the model's turn ends inside a tool call, Strata v0.1.30 still reports `tool_calls` with closed
  partial arguments, and OMP 18.4.6 still executes the truncated call: a partial file write happens and the run
  exits 0. No supported setting avoids it. Fixes are proposed for both halves (Strata#231, planned by the
  maintainer for v0.1.31; can1357/oh-my-pi#13868, open).

**Still worked around in this integration.**

- Stock OMP fetches its public model catalog at every start. The launcher's proxy guard stopped this in
  observation (first candidate, unguarded trace), but it is not enforcement.
- The declared window stays 1,024 tokens below the engine's. OMP 18.4.4+ has its own 64-token headway; the margin
  was kept rather than re-tested.

**Not supported.** Images (G22), remote clients (G23), comparative claims (G25), durable engine state and
multi-tenant use.

**Verdict.** The route works end to end for single-user local coding and is one upstream fix away from
qualification: G04 needs Strata#231 (or equivalent) **and** oh-my-pi#13868 (or equivalent) in stock releases,
then a third candidate with G04 requalified host-free and the affected real-host gates rerun. An explicit
acceptance of the truncated-tool-call risk by the owner would be the only other way to call it qualified.

</details>

## 2. Usefulness: keep as an optional local coding backend

<details>
<summary>Original 2026-10-01 assessment of section 2 (usefulness and single-card RTX 5090 costs)</summary>

- **Observed outcome.** 15/18 verified passes on the bounded six-task evaluation: five tasks 3/3, the tool-heavy
  settlement task 0/3 (every attempt passed the visible tests and failed the same hidden test). The first
  candidate scored 16/18 with the same task at 1/3; with three attempts per task the difference is noise, not a
  regression signal. There were no protocol errors, timeouts or aborts. Median task wall time was 46 s, including
  tools and verification.
- **Why it is useful.** It covers bug fixes, a multi-file regression, retrieval from a large archive, and
  continuation across a client and server restart; it now also survives a cancelled queued request.
- **Costs** (unchanged in substance from the first candidate).
  - The RTX 5090 is fully occupied: 30,742-30,838 of 32,607 MiB of VRAM.
  - The engine holds about 30.5 GB of RAM resident at peak and commits about 63 GB, which needs a page file on a
    47 GiB host. About 8.5-9.7 GB of RAM stays available while serving.
  - 69 GB of disk per candidate root (the second root shares nothing with the first on disk; the shards were
    copied).
  - About 15 s to start or to restart the engine.
  - One engine serves one request at a time (FIFO).
  - Operationally: the G04 defect, the egress guard, and the need to release the GPU from any other tenant.
- **Recommendation.** Keep it as an optional backend for local, private, single-user coding sessions. Do not make
  it a default or a replacement for anything until G04 is fixed upstream. The evaluation is a small smoke of
  usefulness, not a benchmark. No quality threshold was set in advance, and none is claimed.

</details>

## 3. Further investment in engine-state durability: not justified now

<details>
<summary>Original 2026-10-01 assessment of section 3 (why durable engine-state restoration is not justified)</summary>

Restart pain was measured again and is unchanged:
- An engine reload takes about 14 s.
- Replaying a transcript costs a cold prefill at about 4K tokens/s for small prompts and 6.4K tokens/s at 100K
  tokens: about 2 s for a typical 7K-token coding session and about 16 s at the largest prompts that fit.
- Client restarts keep the live cache.
- Continuation after a full server restart passed 3/3 in the evaluation and in G16.

The one failure class left is an upstream protocol defect, not missing state. A durable engine-state design would
save at most those seconds per restart, at a large correctness and maintenance cost.

**Recommendation.** Do not start a durability subsystem. Spend the next effort on:
1. Landing the two G04 fixes upstream (Strata#231, oh-my-pi#13868) and the reproducible-setup fix (Strata#324).
2. A third candidate on the releases that carry them, requalifying G04 (host-free) and the affected real-host
   gates with the sequence in `docs/OPERATIONS.md` ("Requalifying a new tuple").
3. Asking OMP for an offline switch for the catalog refresh (can1357/oh-my-pi#10934).

Revisit durability only if real use shows long sessions restarting often enough for re-prefill time to matter.

</details>
