# omp-strata — decisions for agents

Authoritative scope: `docs/handoff/2026-09-30/HANDOFF.md` (execution packet, verified by its `SHA256SUMS`).
This file records the decisions that later work must not undo. Keep it short; evidence lives in
`docs/BASELINE.md`, `releases/` and `docs/MEASUREMENTS.md`.

## Shape

- Thin sibling integration: **stock** OMP (can1357/oh-my-pi; v18.4.10 in the current qualified tuple, v18.4.0 in the
  first) talks directly to **stock** Strata (Niko1221/Strata; v0.1.34 current, v0.1.27 first) over OpenAI Chat
  Completions (`api: openai-completions`). No OMP fork, no request proxy, no Responses shim, no durable
  engine-state subsystem, no integration daemon, no plugin/framework layer. OMP 19.2+ can run its own stock
  transient provider-slot daemon.
- OMP owns transcripts, tools, compaction and resume. Strata owns inference, templating and its live cache.
  After any restart OMP's transcript is authoritative and cold re-prefill is expected; nothing claims
  restored GPU state (`durable_engine_state` is false in v0.1 regardless of evidence).
- Python standard library only (runtime and `unittest` tests). Thin PowerShell only where Windows process
  behavior requires it (`scripts/windows/`).
- Engine environment switches only as `strata.engine_env`: complete reviewed groups of stock's own values,
  including a stock default table's values for another card class as an opt-in group with its own preconditions,
  written to the config's `env` with stock `write_config`, never from the process environment.
- From engine 0.1.69, stock's start-time engine environment defaults and RAM-sized conversation-cache budget
  are admitted and recorded in `run.json` `stock_start`, not pinned. Ambient `OMP_NUM_THREADS` does not override
  stock's configured pool limit.
- Stock DFlash2 drafting only as `strata.drafting: "dflash2"` with a pinned `model.dflash2_source`: install packs the
  pinned Hugging Face files offline with stock's own `tools/dflash2_pack.py` and drafting helpers (never stock
  `drafting_fetch.ensure`, which can reach the network, and never setup `--drafter`), and a start must show stock's
  DFlash2 ON lines (an explicit choice, so no silent Auto retry to MTP). Stock's tuned pack (v0.2.12+) only as a
  pinned release asset in `model.dflash2_source.tuned`, copied and marked offline with stock `drafting.tuned_ok`
  (never `drafting_fetch`), on a profile of its own; a start must name that pack. Stock's DFlash2 confidence only as
  `strata.drafting_args` (engine 0.1.59+): one `--draft-conf` value stock's own CUDA rules emit, written to stock's
  `user_args` with stock `write_config` after setup (the person's setting stock `drafting.apply` keeps), never in the
  config's args. Through v0.2.13 the server ON line shows it. From v0.2.16 every DFlash2 start must show the
  default `draft_vocab.bin` and one matching engine argv; slot starts announce per-slot drafting, not confidence.
  `--spec`, `--draft-cap` and every other drafter flag stay stock's.
- One current candidate at a time: `profiles/<profile_id>.json` is the single nonsecret source of truth (host
  expectations, stock setup choices, every pin, OMP route). A changed component or setting is a new
  profile id with its own integration root and release ledger; it invalidates nothing in a predecessor's ledger
  and inherits nothing from it. The predecessor's profile, root and evidence stay as the rollback installation.
- Several GPUs on one host are stock setup's own layer split, pinned like any other setup choice: `host.gpus` and
  `setup_args.gpus` in stock setup's order with `"layer_split": "auto"`. The server's automatic stage order is
  observed at start (`run.json` `gpu_stage_order`), never pinned. Stock Main/Helper roles (`gpu_roles`, `gpu_order`),
  a manual split point (alone or together with roles), per-slot MTP (`batch_mtp`), stage weight trim
  (`trim_stage_weights`), replicas, helper caches, reserve overrides and `STRATA_ARENA_PIN_GIB` each need a profile
  of their own. Engine 0.1.62 trims by default with a split; an explicit trim pin still requires its startup
  evidence. A manual split keeps the configured stage order. G25 stays single-GPU.
- A client on another machine reaches a host's loopback server only through an SSH local forward that the
  foreground `launch-omp` owns and tears down (no daemon, no proxy). A client route (`routes/<id>.json`) pins
  server profile ids and fingerprints and has its own ledger requiring G23; private bindings (SSH alias, remote
  root) and client keys stay in the client root, never in the repository. A fleet is one forward and one
  `strata-<label>` provider per host; stock `task.agentModelOverrides` sends the unmodified stock task/scout agents
  to a worker (`modelRoles.task` alone did not route subagents); never replace stock agent definitions.

## Non-negotiable boundaries

- Never modify the user's default OMP install/config (`~/.omp`), omp-ninfer, NInfer runtimes or their
  checkpoint stores. Stock OMP runs with an isolated HOME/USERPROFILE under the integration root plus the
  named profile `omp-strata`; provider id `strata-local`.
- From OMP 19.3.0, pin `OMP_AUTH_ENCRYPT=0`: isolated roots must not use the user's OS credential vault.
- Everything this tool creates lives under one integration root (default `%USERPROFILE%\omp-strata` or
  `~/omp-strata`). Never write `%APPDATA%\Strata`; stock `setup.py` runs with APPDATA redirected into the
  root and only with local, pre-verified inputs (`--prebuilt <folder>`, `--gguf-dir`, pinned MTP revision).
  From v0.2.16 stock runs under `terminal/` with its bundled GGUF reader; only flat releases stage llama.cpp.
- Never run `START-HERE.bat`, `setup.sh`, `UPDATE.bat`, `update.sh` or an unguarded `setup.py` start: they fetch
  `releases/latest`, HF `main`, or `git pull`, and may update an installed engine in place.
- Strata binds 127.0.0.1 only, always with a nonblank `STRATA_API_KEY` (an empty key disables its auth).
  The key lives in a user-only file under `<root>/state/`, never in argv, committed config, logs or receipts.
- Stock OMP (18.4.0 and 18.4.6) does **not** refuse a missing `apiKey` env var: it sends the variable *name* as the
  bearer token. `launch-omp` refuses a missing/blank key before OMP starts; the server rejects the literal name.
- Text-only profile: vision off, Strata-side MCP never configured, experimental speed projection off, low-RAM
  mode explicit. Calibration is off unless a profile pins what stock `tools/calibrate.py` kept on the measured
  install (`strata.calibration`, a new profile id; install applies it with stock `calibrate.apply`, never
  measures). Tuning flags are profile changes, never silent fixes. Batch slots and stock setup's printed host
  recommendations are off unless a profile pins them (`setup_args.parallel`, passed to stock setup as `--parallel`
  and refused where stock warns about the count; `strata.stock_tips`, added with stock `write_config`). A server's
  slots are OMP's in-flight limit for it; without slots the limit stays 1.
- No cloud fallback: `retry.enabled/modelFallback` false, every chat role pinned to an omp-strata Strata provider
  (`strata-local`, or a `strata-<label>` provider reached through an authenticated loopback-to-loopback SSH
  tunnel), never a non-Strata provider; external discovery disabled, ambient provider credentials scrubbed from
  the OMP environment.
- The G25 comparison harness (`scripts/compare_g25.py`) is a separate, comparison-only tool: its NInfer arm
  renders NInfer's documented local Responses provider (native 3090/4090 lanes, or the 5090's Docker lane) in its
  own isolated HOME during an exclusive window. It never changes `launch-omp`'s Strata-only routing, never writes
  NInfer state, and `engine_only_comparison` stays false (engine, model, quantization and protocol all differ).
  Its operator driver (`scripts/g25_host.py`) starts and stops engines only through each installation's supported
  controller (or `docker start/stop` of the installed 5090 container) inside an exclusive window.
- The task-set evaluator (`scripts/eval_taskset.py`) is comparison-only on the same terms: stock OMP runs on a
  client in a sandbox (no writes in the home directory outside its attempt, loopback-only network) and reaches
  each engine through an owned SSH loopback tunnel; engines switch only through their supported controllers. Task
  sets, arms files and attempts derived from private repositories stay outside this repository; only aggregate
  counts are published.
- Mocks never satisfy a real-host gate. `pass` needs evidence; `blocked` is not a pass. Keep failures.

## Public repository hygiene

- Public text never contains hostnames, machine names, user names in paths, private IPs, tailnet names,
  GPU UUIDs, serials, keys, tokens, transcripts or raw logs. Use neutral labels (`host: rtx5090-win-a`).
- `scripts/check_public_hygiene.py` must pass before every commit (`.githooks/pre-commit`) and in CI.
  Private terms go in an untracked denylist (`~/.config/omp-strata/hygiene-denylist.txt`).
- Raw evidence stays under the integration root on the host; only scrubbed exports enter `releases/`.
- Commits follow Conventional Commits. No force-push, tag, release or publication without the owner.
