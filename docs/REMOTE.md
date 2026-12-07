# Remote clients and static fleet roles

This is a **client route**, not a second server installation. Stock [Oh My Pi](https://github.com/can1357/oh-my-pi)
(OMP) speaks OpenAI Chat Completions directly to stock [Strata](https://github.com/Niko1221/Strata) through an
authenticated SSH local forward. There is no request proxy, integration daemon, engine-state store or OMP fork. The server
continues to bind only `127.0.0.1` and requires its API key.

- **Current client route (owner's decision of 2026-12-06; G23 passed 2026-12-07; ledger `draft` until server suite/CI and not-applicable receipts are bound):**
  `routes/client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5.json` (local
  port `18193`) — one RTX PRO 6000 server, the current
  `win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5` (tuned
  OpenUncensored Qwen4-35B-A3B `Q8_0` GGUF on `strata.exe` / `strata-q4-lite` `0.1.75.1`, four batch slots,
  1,048,576-token context, int8 K/V, MTP `--spec 3`, `--prefill auto:32768`, `STRATA_TOPK_SPLIT=1`,
  `STRATA_SELECT_TWO_PASS=1`, effort high, thinking on, vision off), every chat role on it, with stock OMP `19.4.5` on
  the client. OMP's in-flight limit equals the slot count (4), so subagents run concurrently (overlapping requests
  decode without the MTP drafter per [Niko1221/Strata#8220](https://github.com/Niko1221/Strata/issues/8220)). The
  stock-settings OpenUncensored route
  `routes/client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json` (local port `18192`)
  also passed G23 on 2026-12-06 and stays `draft`. Rollback is the qualified `v0.2.28` Qwen4 Ultra 1M four-slot route
  below.
- **Qualified alternate client routes:**
  - `routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4.json` (qualified, 2026-12-05) — one
    262K RTX PRO 6000 server, the qualified `v0.2.27` Qwen3.8 alternate
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4` (four batch slots
    with per-slot stock DFlash2 drafters, direct per-layer embedding (PLE) reads, KV in VRAM `--kv-streaming off`,
    stock `parallel_stack` + `gdn_stack` in `strata.engine_env`, and Strata `"undeclared_tool_calls": "call"`), every
    chat role on it, with stock OMP `19.4.4` on the client (rolls back to `v0.2.23`).
  - `routes/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3.json` (qualified, 2026-11-09)
    — one 262K RTX PRO 6000 server, the qualified non-current alternate
    `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3` (stock's tuned
    DFlash2 release asset `qwen3.8-flash-next-dflash2.strata1.q4_0-selq4.pack` via `model.dflash2_source.tuned`, which
    stock v0.2.13 runs at `--spec 8` and `--draft-conf 0.55` on this card, on Strata v0.2.13 + OMP 18.18.3; an
    alternate route, not the rollback), every chat role on it
    ([ledger](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json);
    procedure in the collapsed earlier-routes section below).
- **Rollback client routes:**
  - `routes/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json` (qualified, 2026-12-06;
    local port `18191`; rollback for the current tuned OpenUncensored Qwen4 1M four-slot route) — one RTX PRO 6000
    server, the qualified rollback `win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`
    (Qwen4-35B-A3B Ultra on `strata-q4-lite` `0.1.75.1`, four batch slots, 1,048,576-token context, int8 K/V, PLE
    `Q8_0`, stock MTP Auto `--spec 2`, Loop and vision off, no conversation cache, `--vram-reserve 1536` asked), every
    chat role on it, with stock OMP `19.4.5` on the client.
  - `routes/client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4.json` (qualified, 2026-12-05; rollback
    for the Qwen4 Ultra 1M four-slot route) — one RTX PRO 6000 server, the rollback
    `win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4` (Qwen4-35B-A3B Ultra on `strata-q4-lite`
    `0.1.74`, one sequence, 131,072-token context, stock OMP `19.4.4`), every chat role on it.
  - `routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0.json` (qualified, 2026-11-29;
    rollback for the Qwen3.8 `v0.2.27` alternate route) — one 262K RTX PRO 6000 server, the rollback
    `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0` (the same
    standard-pack DFlash2 family on Strata v0.2.23 + OMP 19.3.0), every chat role on it.
- **Earlier qualified history:** earlier RTX PRO 6000 routes (`v0.2.22` `df2` at 262K, owner 2026-11-27; `v0.2.16`
  `df2` at 262K, owner 2026-11-19; `v0.2.13`
  `df2` at 262K, owner 2026-11-09; `v0.2.12` `df2` and `v0.2.12` `df2tuned` at 262K, owner 2026-11-08; `v0.2.11` `df2`
  and `v0.2.11`
  `batchmtp` `kvvram-envpg` at 262K, owner 2026-11-06; `v0.2.10` `kvvram-envpg` at 262K, owner 2026-11-03; `v0.2.9`
  `kvvram-envpg` and `v0.2.9` batch-MTP + PLE-direct base at 262K, owner 2026-11-02; `v0.2.8` batch-MTP + PLE-direct
  at 262K, owner 2026-10-31; `v0.2.8` `slots4-parking` at 262K, owner 2026-10-30; `v0.2.7` at 262K, owner 2026-10-28;
  `v0.2.3` at 262K, owner 2026-10-23; `v0.2.1` at 262K, owner 2026-10-21; `v0.1.44.1` at 262K, owner 2026-10-14;
  `v0.1.43.1` at 262K, owner 2026-10-13; `v0.1.43` and `v0.1.42` at 262K, owner 2026-10-12; `v0.1.41` at 131K, owner
  2026-10-09) remain qualified history, not the current server profile, its immediate rollback or its qualified
  alternates (details and receipts in the collapsed route sections below). These routes stay drafts, not qualified: the
  `v0.2.16` tuned-pack route
  `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0` (its server profile did not qualify,
  so G23 never ran), the `v0.2.12` two-pass route
  `client-rtxpro6000-262k-df2-pledirect-kvvram-envpgt-strata0.2.12-omp18.18.0` and the two `v0.2.9` model-candidate
  routes `client-rtxpro6000-262k-ud-iq4xs-strata0.2.9-omp18.15.0` and
  `client-rtxpro6000-262k-nvfp4qad-strata0.2.9-omp18.15.0`.
- **Fleet routes:** no fleet route is currently published or qualified; the Strata v0.1.36 drafts for the removed
  RTX 4090 (one single-host route and a three-GPU fleet) were retired.

The current Studio route targets only the PRO's current tuned OpenUncensored Qwen4 1M four-slot profile
(`win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5`, local port `18193`;
current by owner's decision of 2026-12-06; ledger `draft` until server suite/CI and not-applicable receipts are bound),
rolling back to the qualified Qwen4 Ultra 1M four-slot route
(`client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`, local port `18191`, targeting
`win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`, which rolls back in turn to the `v0.2.27`
131K Qwen4 route `client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`, targeting
`win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`). The qualified `v0.2.27` Qwen3.8 alternate route
`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4` targets the PRO's qualified 262K four-slot
DFlash2 `df2` alternate
(`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4`, rolling back to
`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0`), and the `v0.2.13`
alternate route `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3` targets the PRO's
qualified `df2tuned` tuned-pack alternate
(`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3`). The other
qualified server profiles (the RTX 5090 Qwen4 Ultra 131K current
`win11-rtx5090-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`, its `v0.2.28` 1M alternate
`win11-rtx5090-qwen4-ultra-pleq8-mtp-1m-strata0.2.28-omp19.4.5`, the RTX 5090 262K `kvvram-kvgrow-envg` `v0.2.27`
alternate `win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.27-omp19.4.4` rolling back to
`win11-rtx5090-coder-iq1m-262k-kvvram-kvgrow-envg-strata0.2.23-omp19.3.0`, the RTX 5090 131K Coder `v0.2.23` alternate
`win11-rtx5090-coder-iq1m-131k-strata0.2.23-omp19.3.0` rolling back to
`win11-rtx5090-coder-iq1m-131k-strata0.2.22-omp19.2.1`, the RTX 5090 full-model IQ3_S 131K low-RAM resident `v0.2.13`
alternate `win11-rtx5090-iq3s-131k-lowram-strata0.2.13-omp18.18.3`, the RTX 3090 Qwen4 Balanced 131K current
`win11-rtx3090-qwen4-balanced-pleq8-mtp-131k-strata0.2.27-omp19.4.4`, and its `v0.2.28` 1M alternate
`win11-rtx3090-qwen4-balanced-pleq8-mtp-1m-strata0.2.28-omp19.4.5`) are local-only and are not members of the Mac
Studio client route (`mac-studio-client`; [decision](DECISION.md)). Also local-only on `rtx3090-win-a`: the pair's
`v0.2.27` Qwen3.8 alternate
`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.27-omp19.4.4`
(RTX 4090 + RTX 3090, 262K, `--draft-conf 0.5` DFlash2), rolling back to
`win11-rtx3090-rtx4090-iq3s-262k-df2conf05-disp4090-roles-split24-trimweights-pledirect-env86gt-strata0.2.23-omp19.3.0`.

The current tuned OpenUncensored Qwen4 1M four-slot route's independent `releases/<route-id>/` ledger requires G23
(the authenticated remote-client route gate), which **passed on 2026-12-07** (`00:40Z`) from the Mac Studio client
(`mac-studio-client`;
[ledger](../releases/client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5/qualification.json)):
tunnel TTFT was `5.37 s` (first request right after a 1M ladder request), and resume took `0.58 s` (client restart),
`0.85 s` (tunnel reopen) and `0.92 s` (server restart); the ledger stays `draft` until its server profile's suite/CI
receipts (G00–G06) and not-applicable receipts (G22, G23 server-side, G25) are bound and the owner publishes it. (The
stock-settings OpenUncensored route on local port `18192` also passed G23 on `2026-12-06` at `22:03Z`, tunnel TTFT
`5.31 s`, and stays `draft`.) Its rollback, the qualified Qwen4 Ultra 1M four-slot route, **passed G23 on 2026-12-06**
(`04:02:43-04:04:16Z`; tunnel TTFT `0.253 s`) together with `launch-omp` smoke from the Mac Studio client
(`mac-studio-client`;
[ledger](../releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5/qualification.json),
[restored-state](../releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5/restored-state.json)).
Its own rollback, the `v0.2.27` Qwen4 131K route, passed G23 on `2026-12-05` (`06:08:32-06:09:16Z`) with `launch-omp`
smoke rc 0
([ledger](../releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4/qualification.json),
[restored-state](../releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4/restored-state.json)).
The `v0.2.27` Qwen3.8 alternate route's G23 first attempt (`04:22Z`) failed in `36 s` because the route's client root
had no pinned OMP client (a lead setup miss; `launch-omp` smoke said so); after fetching it, G23 **passed on
2026-12-05** (`04:35:52-04:36:47Z`) with stream TTFT through the tunnel `0.138 s` and `launch-omp` smoke rc 0
([ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4/qualification.json),
[restored-state](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4/restored-state.json));
it qualified under the owner's override of its server profile's 4-of-90 A/B miss against `v0.2.23`, then became a
qualified alternate when Qwen4 became current ([decision](DECISION.md)).
TTFT includes server work; these receipts establish neither SSH-only overhead nor a direct-path baseline. Each server
profile is qualified for local use on its own ledger; a route inherits none of that evidence, and every referenced
server retains its own independent profile, root and ledger. `capabilities.remote_client` remains false on server
profiles; true on a route means that G23 is in scope. `verify_release.py --require-ready` requires G23 **and**
independently qualified server manifests. The server owns its GPU only while it serves: on that host the operator
stops the GPU's other tenant before `start` and restores it after `stop` (see OPERATIONS.md, "Sharing the GPU").

## Identity and private state

A public client-route specification pins server **profile ids and canonical
fingerprints**, local ports, every chat model role, and named scout assignments.
It does not copy model artifacts or the roughly model-sized server root. A
changed measured route needs a new id and fresh ledger, just like a server.

Private bindings contain the SSH alias, absolute remote root and remote platform
(`windows` or `posix`). Their duplicated profile pins, ports and role map must
match the public route exactly; bindings cannot silently retarget a route. Keep
bindings outside the checkout in a user-only file. Never commit actual aliases,
remote paths, keys or raw logs. The committed example uses neutral labels only:
`examples/remote/bindings.example.json`.

A client root contains only its verified client download, private key files,
route identity, isolated OMP home/transcripts and raw proof artifacts. It contains
no local Strata install. Fetch, pull-key, launch and the proof scripts refuse a root already bound to
another route fingerprint or to a server install, before downloading or replacing
anything. A first fetch or key pull records the root identity under the client lock;
proofs also check and record each derived run root before copying keys or starting SSH.
Do not reuse a client root for a changed route.

For maintainers refreshing **unmeasured drafts only**, this command recomputes
server fingerprints, route fingerprint, ledger binding and neutral example:

```sh
python3 scripts/verify_release.py \
  --manifest releases/client-rtxpro6000-strata0.1.41-omp18.8.6/manifest.json \
  --refresh-route-draft --bindings-example examples/remote/bindings.example.json --json
```

For a fleet route, pass its own manifest and example. The refresh refuses any
non-draft route, measured gate or existing receipt history; it never rewrites a
receipt or inherits a predecessor's evidence. Already created private bindings
and client roots remain bound to the old fingerprint and must not be reused.

## Single remote client

### Current tuned OpenUncensored Qwen4 1M four-slot route

Use the Studio's current tuned OpenUncensored Qwen4 1M four-slot route (owner's decision of 2026-12-06; ledger `draft`
until server suite/CI and not-applicable receipts are bound) and a client root of its own. Its member,
`rtxpro6000-win-a`, uses local port **18193**. Do not reuse the `0.2.28` Qwen4 Ultra 1M four-slot rollback (port
**18191**), `0.2.28` stock-settings OpenUncensored route
(`client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-strata0.2.28-omp19.4.5`, port **18192**), `0.2.27` Qwen4 131K
rollback, `0.2.27` `df2` alternate, `0.2.23` `df2` rollback, `0.2.22` `df2`, `0.2.16` `df2`, `0.2.13` `df2`, `0.2.13`
`df2tuned`, `0.2.12` `df2`, `0.2.12` `df2tuned`, `0.2.11` `df2`, `0.2.11` `batchmtp`, `0.2.10` `kvvram-envpg`, `0.2.9`
`kvvram-envpg`, `0.2.9` `batchmtp-pledirect` base, `0.2.8` batch-MTP, `0.2.8` `slots4-parking`, `0.2.7`, `0.2.3`,
`0.2.1`, `0.1.44.1`, `0.1.43.1`, `0.1.43`, `0.1.42` or `0.1.41` client roots or their private bindings: they remain
bound to those routes' identities.

From the repository checkout on the **client**:

```sh
ROUTE=routes/client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5.json
ROOT="$HOME/omp-strata-client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
```

The committed example is a neutral **template bound to the earlier 0.1.41 route**, not configured current-route
bindings. In the new private copy, set these public identity fields **before fetch, key pull or launch**:

| Binding field | Current-route value |
|---|---|
| `route_id` | `client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5` |
| `route_fingerprint` | The `profile.fingerprint` in `releases/client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5/manifest.json` |
| `members[0].server_profile` | `win11-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5` |
| `members[0].server_fingerprint` | The `members[0].server_fingerprint` in `routes/client-rtxpro6000-qwen4-openuncensored-q8-mtp-1m-slots4-pa32k-topk-2pass-strata0.2.28-omp19.4.5.json` |
| `members[0].label` / `members[0].local_port` | `rtxpro6000-win-a` / `18193` |
| `roles` | The current route's complete role map, every role on `rtxpro6000-win-a` |

Then edit only `members[0].alias`, `members[0].remote_root` and `members[0].remote_platform` in that private copy to
match your installation. Ensure the matching server profile is installed, has generated its API key (`keygen`) and is
running on `rtxpro6000-win-a` ([OPERATIONS.md](OPERATIONS.md#choosing-a-lane-and-running-it)), and establish host-key
trust and noninteractive SSH access using your normal SSH configuration first. The launcher does not accept new host
keys automatically and will not prompt for an SSH password.

On a Windows client, copy the example to a root under `$env:USERPROFILE`, then
restrict the copy with `icacls /inheritance:r /grant:r "$($env:USERNAME):F"`.
Use ordinary PowerShell argv dispatch for the commands below; do not put a key
on a command line. `pull-key` restricts its own key files on both platforms.

```sh
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

Replace `rtxpro6000-win-a` in `--remote` with your SSH host alias from `members[0].alias` in your **private** binding;
the neutral example is not a configured host. `fetch` with a route can fetch only the current
client platform's pinned OMP binary. It never downloads the engine or model.
`--bindings FILE` selects a private binding file instead of the default
`<root>/state/bindings.json`.

For everyday work add `--dev` to `launch-omp`: OMP then loads the project's rules, skills, extensions, LSP and MCP
servers, offers the model's own reasoning efforts (on Qwen4 the lead starts at xhigh, task workers run at high and
scouts at low unless the lead asks for another level), writes up to 64K tokens per turn and compacts at 85% of the
window. The route, isolation and each role's model are unchanged;
[SECURITY.md](SECURITY.md#client-isolation-launch-omp) lists what the mode trades. Qualification gates never use it.

### Rollback: Qwen4 Ultra 1M four-slot route

Route `routes/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5.json` (qualified 2026-12-06;
local port **18191**) targets the PRO's qualified rollback profile
`win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`. Ensure that Ultra 1M server profile is
running on `rtxpro6000-win-a`, then follow the same `bindings.example.json`, `fetch --only omp`, `pull-key` and
`launch-omp` steps in its own client root
(`$HOME/omp-strata-client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`), setting `route_id`
`client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`, `route_fingerprint` from
`profile.fingerprint` in
`releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5/manifest.json`,
`members[0].server_profile` `win11-rtxpro6000-qwen4-ultra-pleq8-mtp-1m-slots4-strata0.2.28-omp19.4.5`,
`members[0].server_fingerprint` from the route file, and `members[0].local_port` `18191`.

### Qualified 0.2.27 Qwen4 131K rollback route

<details>
<summary>Rollback procedure and 2026-12-05 G23 receipt (Strata v0.2.27 + OMP 19.4.4, PRO Qwen4 131K rollback)</summary>

This route is the rollback for the Qwen4 Ultra 1M four-slot route. Its independent `releases/<route-id>/` ledger
passed G23 on `2026-12-05` (`06:08:32-06:09:16Z`) from the Mac Studio client (`mac-studio-client`;
[ledger](../releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4/qualification.json),
[restored-state](../releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4/restored-state.json)),
with `launch-omp` smoke rc 0. Start from the same template and set `route_id`
`client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`, `route_fingerprint` from
`releases/client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4/manifest.json`,
`members[0].server_profile` `win11-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4`, and
`members[0].server_fingerprint` from
`routes/client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4.json`, with the same member, port (`18191`)
and roles. Keep this root separate from the current 1M route root.

```sh
ROUTE=routes/client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4.json
ROOT="$HOME/omp-strata-client-rtxpro6000-qwen4-ultra-pleq8-mtp-131k-strata0.2.27-omp19.4.4"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

</details>

### Qualified 0.2.27 Qwen3.8 262K alternate route

Use this route instead of the Qwen4 route when you want the Qwen3.8-Flash-Next model with four batch slots, per-slot
DFlash2 drafters and conversation parking on `rtxpro6000-win-a`. Keep its root separate from the Qwen4 roots. The
Qwen3.8 and Ultra routes share local port **18191**, so run only one of them at a time. Set `route_id` `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4`,
`route_fingerprint` from
`releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4/manifest.json`,
`members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.27-omp19.4.4`, and
`members[0].server_fingerprint` from
`routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4.json`, with the same member, port
and roles:

```sh
ROUTE=routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.27-omp19.4.4"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

### Qualified 0.2.23 DFlash2 rollback route

<details>
<summary>Rollback procedure and 2026-11-29 G23 receipt (Strata v0.2.23 + OMP 19.3.0, PRO df2 DFlash2 rollback)</summary>

The rollback route's independent `releases/<route-id>/` ledger requires G23, which **passed on 2026-11-29**
(07:14-07:16Z) from the Mac Studio client (`mac-studio-client`, qualified in `68a0a52`;
[ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0/qualification.json)):
a missing key was refused before launch and a wrong key got HTTP 401; health RTT was 4.96-5.58 ms and stream TTFT
through the tunnel 0.138 s; a tunnel drop failed the turn in flight with the transcript preserved; nonce recall passed
after a server restart and a client restart; the session resumed in 0.63 s after the tunnel reopened, 0.52 s after the
client restarted and 1.12 s after the server restarted; OMP's provider-slot worker exited 3.195 s after the client
exited; and the `launch-omp` smoke exited with rc 0 (operator run context;
[restored-state](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0/restored-state.json)).
The v0.2.23 `df2` route qualified on 2026-11-29 under the owner's override of its server profile's 3-of-90 version A/B
miss against `v0.2.22`; its manifest has no blockers and `--require-ready` passes.

These commands belong to the PRO's qualified **262K v0.2.23 `df2` DFlash2 rollback profile** (rollback for the Qwen3.8
lane, not the current v0.2.28 Qwen4 1M four-slot profile). Start from the same template and set this route's identity before fetch,
key pull or launch: `route_id` `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0`,
`route_fingerprint` from
`releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0/manifest.json`,
`members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.23-omp19.3.0`, and
`members[0].server_fingerprint` from
`routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0.json`, with the same member, port and
roles. Keep this root separate from the other routes' roots. All routes use local port 18191, so run only one at a
time.

```sh
ROUTE=routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.23-omp19.3.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

</details>

### Qualified 0.1.42 route for the earlier 262K profile

<details>
<summary>Earlier 262K routes (v0.2.22 df2 on 2026-11-27, v0.2.16 df2 on 2026-11-19, v0.2.13 df2 and df2tuned on 2026-11-09, v0.2.12 df2 and df2tuned on 2026-11-08, v0.2.11 df2 and batch-MTP kvvram-envpg on 2026-11-06, v0.2.10 kvvram-envpg on 2026-11-03, v0.2.9 kvvram-envpg and batch-MTP base on 2026-11-02, v0.2.8 batch-MTP on 2026-10-31, v0.2.8 slots4-parking on 2026-10-30, v0.2.7 on 2026-10-28, v0.2.3 on 2026-10-23, v0.2.1 on 2026-10-21, v0.1.44.1 on 2026-10-14, v0.1.43.1 on 2026-10-13, v0.1.43 on 2026-10-12 and v0.1.42 on 2026-10-11) and v0.2.22 / v0.2.16 / v0.2.13 / v0.2.12 / v0.2.11 / v0.2.10 / v0.2.9 / v0.2.8 / v0.2.7 / v0.2.3 / v0.2.1 / v0.1.44.1 / v0.1.43.1 / v0.1.42 procedures</summary>

- `routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1.json` (qualified, earlier route,
  owner 2026-11-27): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1` (four batch slots
  with per-slot stock DFlash2 drafters, direct PLE reads, KV in VRAM `--kv-streaming off`, stock `parallel_stack` +
  `gdn_stack` in `strata.engine_env`, and Strata `"undeclared_tool_calls": "call"`), every chat role on it. Its ledger
  records G23 **passing on 2026-11-27** (15:54-15:56Z) from the Mac Studio client (`mac-studio-client`, qualified in
  `6917557`;
  [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1/qualification.json)):
  a missing key was refused before launch and a wrong key got HTTP 401; health RTT was 4.9-6.1 ms and stream TTFT
  through the tunnel 0.141 s; a tunnel drop failed the turn in flight with the transcript preserved; nonce recall passed
  after a server restart and a client restart; the session resumed in 0.59 s after the tunnel reopened, 0.65 s after the
  client restarted and 1.09 s after the server restarted; OMP's provider-slot worker exited 3.036 s after the client
  exited; and the `launch-omp` smoke exited with rc 0 (operator run context;
  [restored-state](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1/restored-state.json)).
  The v0.2.22 `df2` route qualified on 2026-11-27; its manifest has no blockers and `--require-ready` passes.
- `routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0.json` (qualified, earlier route,
  owner 2026-11-19): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0` (four batch slots
  with per-slot stock DFlash2 drafters, direct PLE reads, KV in VRAM `--kv-streaming off`, stock `parallel_stack` +
  `gdn_stack` in `strata.engine_env`, and Strata `"undeclared_tool_calls": "call"`), every chat role on it. Its ledger
  records G23 **passing on 2026-11-19** from the Mac Studio client (`mac-studio-client`, evidence published in
  `99ef483`;
  [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0/qualification.json)):
  a missing key was refused before launch and a wrong key got HTTP 401; health RTT was 4.8-5.2 ms and stream TTFT
  through the tunnel 0.179 s; a tunnel drop failed the turn in flight with the transcript preserved; nonce recall
  passed after a server restart and a client restart; and a one-turn `launch-omp` smoke answered `"ROUTE OK"`
  (operator run context;
  [restored-state](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0/restored-state.json)
  in `7b0c091`). The route's first G23 run never started because the Studio client root's private bindings (see
  [Identity and private state](#identity-and-private-state)) were incomplete; after they were completed and checked
  host-free, without contacting the server, the second run passed. The v0.2.16 `df2` route qualified on 2026-11-19;
  its manifest has no blockers and `--require-ready` passes.
- `routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3.json` (qualified, earlier route,
  owner 2026-11-09): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3` (four batch slots
  with per-slot stock DFlash2 drafters at stock v0.2.13's window 8 `--spec 8`, direct PLE reads, KV in VRAM
  `--kv-streaming off`, and stock `parallel_stack` + `gdn_stack` in `strata.engine_env`), every chat role on it. Its
  ledger records G23 **passing on 2026-11-09** from the Mac Studio client (`mac-studio-client`, evidence published in
  `2af52b8`;
  [ledger](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json)):
  a missing key was refused before launch and a wrong key got HTTP 401; health RTT was 5.8-7.7 ms and stream TTFT
  through the tunnel 0.217 s; a tunnel drop failed the turn in flight with the transcript preserved; and a one-turn
  `launch-omp` smoke answered `"ROUTE OK"` (operator run context;
  [restored-state](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/restored-state.json)
  in `ab96ab4`). The owner qualified the v0.2.13 `df2` route on 2026-11-09; its manifest has no blockers and
  `--require-ready` passes.
- `routes/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3.json` (qualified, non-current
  alternate route, owner 2026-11-09): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3` (stock's tuned
  DFlash2 release asset `qwen3.8-flash-next-dflash2.strata1.q4_0-selq4.pack` via `model.dflash2_source.tuned`, which
  stock v0.2.13 runs at `--spec 8` and `--draft-conf 0.55` on this card), every chat role on it. Its ledger records G23
  **passing on 2026-11-09** from the Mac Studio client (`mac-studio-client`, evidence published in `8ab88b0`;
  [ledger](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/qualification.json)):
  a missing key was refused before launch and a wrong key got HTTP 401; health RTT was 6.1-6.8 ms and stream TTFT
  through the tunnel 0.181 s; a tunnel drop failed the turn in flight with the transcript preserved; and a one-turn
  `launch-omp` smoke answered `"ROUTE OK"` (operator run context;
  [restored-state](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3/restored-state.json)
  in `ab96ab4`). The owner qualified the v0.2.13 `df2tuned` route on 2026-11-09 as a non-current alternate; its
  manifest has no blockers and `--require-ready` passes.
- `routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0.json` (qualified, earlier route,
  owner 2026-11-08): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0` (four batch slots
  with per-slot stock DFlash2 drafters, direct PLE reads, KV in VRAM `--kv-streaming off`, and stock `parallel_stack` +
  `gdn_stack` in `strata.engine_env`), every chat role on it. Its ledger records G23 **passing on 2026-11-07** from the
  Mac Studio client at implementation `243290e`
  ([receipt](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/receipts/6b5c7e35b9344a3c86767be8cb2321dc.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 5.9-7.4 ms and stream TTFT through
  the tunnel 0.247 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce recall passed
  after tunnel reopen (0.87 s), client restart (0.79 s) and verified server restart (2.56 s, changed server instance);
  and a one-turn `launch-omp` smoke answered `ROUTE OK` with owned stop (operator run context;
  [restored-state](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/restored-state.json)).
  The owner qualified the v0.2.12 `df2` route on 2026-11-08; its manifest has no blockers and `--require-ready` passes.
- `routes/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0.json` (qualified, earlier
  alternate route, owner 2026-11-08): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0` (stock v0.2.12's
  tuned DFlash2 release asset `qwen3.8-flash-next-dflash2.strata1.q4_0-selq4.pack` via `model.dflash2_source.tuned` on
  four batch slots, direct PLE reads, KV in VRAM `--kv-streaming off`, and stock `parallel_stack` + `gdn_stack` in
  `strata.engine_env`), every chat role on it. Its ledger records G23 **passing on 2026-11-08** from the Mac Studio
  client at implementation `2560f77`
  ([receipt](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/receipts/ca3919ced5684a61ba4d0a733eef10f1.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 12.1-16.1 ms and stream TTFT through
  the tunnel 0.317 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce recall passed
  after tunnel reopen (0.90 s), client restart (0.86 s) and verified server restart (1.61 s, changed server instance);
  and a one-turn `launch-omp` smoke answered `ROUTE OK` with owned stop (operator run context;
  [restored-state](../releases/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0/restored-state.json)).
  The owner qualified the v0.2.12 `df2tuned` route on 2026-11-08 as a non-current alternate; its manifest has no
  blockers and `--require-ready` passes.
- `routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json` (qualified, earlier route,
  owner 2026-11-06): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0` (four batch slots
  with per-slot stock DFlash2 drafters, direct PLE reads, KV in VRAM `--kv-streaming off`, and stock `parallel_stack` +
  `gdn_stack` in `strata.engine_env`), every chat role on it. Its ledger records G23 **passing on 2026-11-06** from the
  Mac Studio client at implementation `b812df9`
  ([receipt](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/receipts/89cd7d3991b843d195f2d1b4624e00ac.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 6.0-10.1 ms and stream TTFT through
  the tunnel 0.270 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce recall passed
  after tunnel reopen (1.83 s), client restart (1.11 s) and verified server restart (2.34 s, changed server instance);
  and a one-turn `launch-omp` smoke answered `ROUTE OK` with owned stop (operator run context;
  [restored-state](../releases/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/restored-state.json)).
  The owner qualified the v0.2.11 `df2` route on 2026-11-06; its manifest has no blockers and `--require-ready` passes.

- `routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json` (qualified, earlier
  route, owner 2026-11-06): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0` (four batch slots
  with per-slot MTP `--batch-mtp`, direct PLE reads, KV in VRAM `--kv-streaming off`, and stock `parallel_stack` +
  `gdn_stack` in `strata.engine_env`), every chat role on it. Its ledger records G23 **passing on 2026-11-06** from the
  Mac Studio client at implementation `9c6318b`
  ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/receipts/4fc016a3ebff4f41b89bd69189b938e0.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 5.3-6.5 ms and stream TTFT through
  the tunnel 0.174 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce recall passed
  after tunnel reopen (2.24 s), client restart (1.10 s) and verified server restart (2.30 s, changed server instance);
  and a one-turn `launch-omp` smoke answered `ROUTE OK` with owned stop (operator run context;
  [restored-state](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0/restored-state.json)).
  The owner qualified the v0.2.11 `batchmtp` `kvvram-envpg` route on 2026-11-06; its manifest has no blockers and
  `--require-ready` passes.
- `routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0.json` (qualified, earlier route,
  owner 2026-11-03): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0` (four batch slots
  with per-slot MTP, direct PLE reads, KV in VRAM `--kv-streaming off`, and stock `parallel_stack` + `gdn_stack` in
  `strata.engine_env`), every chat role on it. Its ledger records G23 **passing on 2026-11-03** from the Mac Studio
  client at implementation `9a06ec1`
  ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0/receipts/2a07609cb1f0410fa8d650ec59ee891f.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 21.9-24.4 ms and stream TTFT through
  the tunnel 0.219 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce recall passed
  after tunnel reopen (0.82 s), client restart (0.67 s) and verified server restart (1.41 s, changed server instance);
  and a one-turn `launch-omp` smoke answered `ROUTE OK` with owned stop. The owner qualified the v0.2.10 `kvvram-envpg`
  route on 2026-11-03; its manifest has no blockers and `--require-ready` passes.
- `routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0.json` (qualified, earlier route,
  owner 2026-11-02): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.9-omp18.15.0` (four batch slots
  with per-slot MTP, direct PLE reads, KV in VRAM `--kv-streaming off`, and stock `parallel_stack` + `gdn_stack` in
  `strata.engine_env`), every chat role on it. Its ledger records G23 **passing on 2026-11-02** from the Mac Studio
  client at implementation `acd7549`
  ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0/receipts/e433de1953c844e1a8fcd7f3fefe48a0.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 5.5-6.3 ms and stream TTFT through the
  tunnel 0.172 s; a tunnel drop failed the turn in flight with the prior transcript preserved; and nonce recall passed
  after tunnel reopen (0.81 s), client restart (0.67 s) and verified server restart (1.40 s, changed server instance).
  The owner qualified the v0.2.9 `kvvram-envpg` route on 2026-11-02; its manifest has no blockers and `--require-ready`
  passes.
- `routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0.json` (qualified, earlier route, owner
  2026-11-02): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0` (four batch slots with per-slot
  MTP and direct PLE reads), every chat role on it. Its ledger records G23 **passing on 2026-11-02** from the Mac Studio
  client at implementation `6fec79d`
  ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0/receipts/0042355d187c480780d38e7e3ee9b5ee.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 5.7-8.5 ms and stream TTFT through the
  tunnel 0.206 s; a tunnel drop failed the turn in flight with the prior transcript preserved; and nonce recall passed
  after tunnel reopen (0.91 s), client restart (1.04 s) and verified server restart (1.51 s, changed server instance).
  The owner qualified the v0.2.9 batch-MTP + PLE-direct base route on 2026-11-02; its manifest has no blockers and
  `--require-ready` passes.
- `routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0.json` (qualified, earlier route, owner
  2026-10-31): one 262K RTX PRO 6000 server,
  `win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0` (four batch slots with per-slot
  MTP and direct PLE reads), every chat role on it. Its ledger records G23 **passing on 2026-10-31** from the Mac Studio
  client at implementation `610be03`
  ([receipt](../releases/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0/receipts/ef6fcbc23ead437dae827704ce4d632f.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 5.1-8.8 ms and stream TTFT through the
  tunnel 0.278 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce recall passed after
  tunnel reopen (0.88 s), client restart (0.66 s) and verified server restart (1.62 s, changed server instance); and a
  one-turn `launch-omp` smoke answered `ROUTE OK`. The owner qualified the v0.2.8 batch-MTP + PLE-direct route on
  2026-10-31; its manifest has no blockers and `--require-ready` passes.
- `routes/client-rtxpro6000-262k-strata0.2.8-omp18.14.0.json` (qualified, earlier route, owner 2026-10-30): one
  262K RTX PRO 6000 server, `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.8-omp18.14.0` (four batch slots),
  every chat role on it. Its ledger records G23 **passing on 2026-10-30** from the Mac Studio client at
  implementation `4853ab3`
  ([receipt](../releases/client-rtxpro6000-262k-strata0.2.8-omp18.14.0/receipts/e0d2532492834f928703268e14bdd7b9.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 6.1-6.7 ms and stream TTFT
  through the tunnel 0.199 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce
  recall passed after tunnel reopen (0.85 s), client restart (0.75 s) and verified server restart (1.65 s,
  changed server instance). The owner qualified the v0.2.8 `slots4-parking` route on 2026-10-30; its manifest has no
  blockers and `--require-ready` passes.
- `routes/client-rtxpro6000-262k-strata0.2.7-omp18.13.2.json` (qualified, earlier route, owner 2026-10-28): one
  262K RTX PRO 6000 server, `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.7-omp18.13.2` (four batch slots),
  every chat role on it. Its ledger records G23 **passing on 2026-10-28** from the Mac Studio client at
  implementation `15c7426`
  ([receipt](../releases/client-rtxpro6000-262k-strata0.2.7-omp18.13.2/receipts/b394c29467ac49548f14c1abecf29c0a.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 8.0-41.4 ms and stream TTFT
  through the tunnel 0.316 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce
  recall passed after tunnel reopen (1.04 s), client restart (0.78 s) and verified server restart (1.60 s,
  changed server instance). The owner qualified the v0.2.7 route on 2026-10-28; its manifest has no blockers and
  `--require-ready` passes.
- `routes/client-rtxpro6000-262k-strata0.2.3-omp18.12.6.json` (qualified, earlier route, owner 2026-10-23): one
  262K RTX PRO 6000 server, `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.3-omp18.12.6` (four batch slots),
  every chat role on it. Its ledger records G23 **passing on 2026-10-23** from the Mac Studio client at
  implementation `de60693`
  ([receipt](../releases/client-rtxpro6000-262k-strata0.2.3-omp18.12.6/receipts/26f8ca50bad64aa796c4611452ae92da.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 4.6-5.2 ms and stream TTFT
  through the tunnel 0.171 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce
  recall passed after tunnel reopen (0.77 s), client restart (0.71 s) and verified server restart (2.67 s,
  changed server instance). The owner qualified the v0.2.3 route on 2026-10-23; its manifest has no blockers and
  `--require-ready` passes.
- `routes/client-rtxpro6000-262k-strata0.2.1-omp18.10.1.json` (qualified, earlier route, owner 2026-10-21): one
  262K RTX PRO 6000 server, `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.1-omp18.10.1` (four batch slots),
  every chat role on it. Its ledger records G23 **passing on 2026-10-21** from the Mac Studio client at
  implementation `3f52b65`
  ([receipt](../releases/client-rtxpro6000-262k-strata0.2.1-omp18.10.1/receipts/69fd6b56f3d34f2490285dbce19cfbc5.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 4.7-5.1 ms and stream TTFT
  through the tunnel 0.171 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce
  recall passed after tunnel reopen (0.81 s), client restart (0.68 s) and verified server restart (1.16 s,
  changed server instance). The owner qualified the v0.2.1 route on 2026-10-21; its manifest has no blockers and
  `--require-ready` passes.
- `routes/client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1.json` (qualified, earlier route, owner 2026-10-14): one
  262K RTX PRO 6000 server, `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.44.1-omp18.10.1` (four batch slots),
  every chat role on it. Its ledger records G23 **passing on 2026-10-14** from the Mac Studio client at
  implementation `78a26bf`
  ([receipt](../releases/client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1/receipts/07b3084bc2a846418c2e5b5696aae12a.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 4.8-5.2 ms and stream TTFT
  through the tunnel 0.189 s; a tunnel drop failed the turn in flight with the prior transcript preserved; nonce
  recall passed after tunnel reopen (0.76 s), client restart (0.78 s) and verified server restart (1.35 s,
  changed server instance). The owner qualified the v0.1.44.1 route on 2026-10-14; its manifest has no blockers and
  `--require-ready` passes.
- `routes/client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1.json` (qualified, earlier route, owner 2026-10-13): one
  262K RTX PRO 6000 server, `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43.1-omp18.10.1` (four batch slots),
  every chat role on it. Its ledger records G23 **passing on 2026-10-13** from the Mac Studio client at
  implementation `d2fac61`
  ([receipt](../releases/client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1/receipts/396f56907ffe4fc49b95a5edcf3919d0.json)):
  a missing key was refused before launch and a wrong key got 401; health RTT was 5.2-13.5 ms and stream TTFT
  through the tunnel 0.191 s; a tunnel drop failed the turn in flight with the transcript intact; the nonce was
  recalled after reopening the tunnel (0.76 s), restarting the client (0.91 s) and a verified server restart
  (1.39 s, changed server instance). A one-turn `launch-omp` smoke answered `ROUTE OK` (operator run context).
  The owner qualified the v0.1.43.1 route on 2026-10-13; its manifest has no blockers and `--require-ready` passes.
- `routes/client-rtxpro6000-262k-strata0.1.43-omp18.10.1.json` (qualified, earlier route, owner 2026-10-12): one 262K
  RTX PRO 6000 server, `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43-omp18.10.1` (four batch slots),
  every chat role on it. Its ledger records G23 **passing on 2026-10-12**
  ([receipt](../releases/client-rtxpro6000-262k-strata0.1.43-omp18.10.1/receipts/368c9143f3884b0f9df6ee47cb828966.json)):
  the same refusals and 401, health RTT 4.6-5.3 ms, stream TTFT 0.195 s, a tunnel drop failing the turn in flight
  with the transcript intact, and nonce recall after tunnel reopen (1.41 s), client restart (1.79 s) and verified
  server restart (2.18 s).
- `routes/client-rtxpro6000-262k-strata0.1.42-omp18.8.9.json` (qualified, earlier route, owner 2026-10-12): one 262K
  RTX PRO 6000 server, `win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.42-omp18.8.9` (four batch slots), every
  chat role on it. Its ledger records G23 **passing twice on 2026-10-11**
  ([first](../releases/client-rtxpro6000-262k-strata0.1.42-omp18.8.9/receipts/6b60de1bd6544a9fa142cc0730cbae6f.json),
  [second](../releases/client-rtxpro6000-262k-strata0.1.42-omp18.8.9/receipts/98a7433c697d4cef9d61a8c5f876508e.json)):
  the same refusals and 401, TTFT 0.196 s both times, transcript preservation on tunnel drop, and nonce recall
  after tunnel reopen (0.78-0.80 s), client restart (0.72-0.79 s) and verified server restart (1.35-1.48 s).

These commands belong to the PRO's qualified **earlier 262K v0.2.22 `df2` DFlash2 profile**, not its current v0.2.27
Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1`, `route_fingerprint`
`a45f7922f6d063c76c01a11c8e45efedd89f87932e12d16088644c0185494de0`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.22-omp19.2.1` and
`members[0].server_fingerprint` `6f20854e4d38ffe62ec130c0e4068d706100cbc38d12f5bc412ccfad0acf9ddb`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port 18191, so run
only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.22-omp19.2.1"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.16 `df2` DFlash2 profile**, not its current v0.2.27
Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0`, `route_fingerprint`
`edfcf2ec216d5008c9dd15e00c735ac143c9e0aee463af35723077b78caa8b2f`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.16-omp19.0.0` and
`members[0].server_fingerprint` `899a4ffa1078182ae326f0bf609a99ecc0d00b09538a9e127d2ec727f6e54dd4`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port 18191, so run
only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.16-omp19.0.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.13 `df2` DFlash2 profile**, not its current v0.2.27
Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3`, `route_fingerprint`
`84f29299b6c4129f3243e13d02aa007c424295306d8092e0185d6895067902a3`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3` and
`members[0].server_fingerprint` `777f087782be6d186cb1dbcdc349e0640c912eb3b46934ce968d9d010ec010b3`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port 18191, so run
only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **262K v0.2.13 `df2tuned` tuned-pack alternate profile**, not its
current v0.2.27 Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch:
`route_id` `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3`, `route_fingerprint`
`233f5d4a7f35ddc792706c7cd7a72e9fa0af259b8dd22dd3a1e2abe22ff6a86a`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.13-omp18.18.3` and
`members[0].server_fingerprint` `51c637fee04c3de0f7b19bfd65339cf6134e3e72e369cb348dc55b83af9cbecc`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port 18191, so run
only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.13-omp18.18.3"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.12 `df2` DFlash2 profile**, not its
current v0.2.27 Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch:
`route_id` `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0`, `route_fingerprint`
`71a5fc5bd7592c5e06cd12ac3f07b1482c9168a93c981e7a0318d5ebde600608`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0` and
`members[0].server_fingerprint` `67f439eb7e96a6c4650d615d26a8844b5799dd21a17a5db20c7f122a0fe6ca1d`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port 18191, so run
only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.12 `df2tuned` tuned-pack alternate profile**, not its
current v0.2.27 Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch:
`route_id` `client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0`, `route_fingerprint`
`95317eae7b0020d2074e8937a123ca5a76199d84af9f0b736654a691c24b9b31`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-df2tuned-pledirect-kvvram-envpg-parking-strata0.2.12-omp18.18.0` and
`members[0].server_fingerprint` `c5e00be6463c6854c292c33eea5dad337d7f524c3cb5f44a4ee42bdcf896357c`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port 18191, so run
only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-df2tuned-pledirect-kvvram-envpg-strata0.2.12-omp18.18.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.11 `df2` DFlash2 profile**, not its
current v0.2.27 Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch:
`route_id` `client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0`, `route_fingerprint`
`3709b6a90c57b73aa03c7f3da14a1edefe1fc577b7b77cec1cd5780f34d6848e`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-df2-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0` and
`members[0].server_fingerprint` `bc2c503183b7800efa12ecd1103072bcc963d5baef1be5bd9e183c7415468e24`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port 18191, so run
only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-df2-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.11 `batchmtp` `kvvram-envpg` profile**, not its
current v0.2.27 Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch:
`route_id` `client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0`, `route_fingerprint`
`0d5b7688efbdafb048462334253470b48d7651eb2a55b1d633708caf519b152c`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.11-omp18.16.0` and
`members[0].server_fingerprint` `c24c86c739b0a57cbbfe8c5418ca711200399b389e8ee133487afdc979d68238`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port
18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.11-omp18.16.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.10 `kvvram-envpg` profile**, not its
current v0.2.27 Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch:
`route_id` `client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0`, `route_fingerprint`
`976f9208ad60adcb3f2b0db71146d9e26ae585af786b437066d788f0bcfd93f9`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.10-omp18.16.0` and
`members[0].server_fingerprint` `29464f66c3d4e692d7fe779507f492d48044b7d27f610abaa0ec387da5e6535a`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port 18191,
so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.10-omp18.16.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.9 `kvvram-envpg` profile**, not its
current v0.2.27 Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch:
`route_id` `client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0`, `route_fingerprint`
`eb9ed6b98add6c219e5c14ca4048fe1ed86443c4931b1618ea88732de18718fc`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-kvvram-envpg-parking-strata0.2.9-omp18.15.0` and
`members[0].server_fingerprint` `c18797cf221bccc0d86dc0af3e3c9c082990b0b3949b39f32b9701b1ddbcaa89`, with the same
member, port and roles. Keep this root separate from the other routes' roots. All routes use local port 18191,
so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-batchmtp-pledirect-kvvram-envpg-strata0.2.9-omp18.15.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.9 batch-MTP + PLE-direct base profile**, not its
current v0.2.27 Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch:
`route_id` `client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0`, `route_fingerprint`
`d647865808eb4bb148977a9478f47e39bac1366680758691598f6f87420bc34a`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.9-omp18.15.0` and `members[0].server_fingerprint`
`00bc4e0d5370c9f8438dedc095668c7c03cf57605262f6fad2e2aea390d4bc79`, with the same member, port and roles. Keep this
root separate from the other routes' roots. All routes use local port 18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.9-omp18.15.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.8 batch-MTP + PLE-direct profile**, not its current
v0.2.27 Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0`, `route_fingerprint`
`9dfafc293621e80a7ba8129a652449da465223d8b1d46b84fa9d50728ace8d74`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-batchmtp-pledirect-parking-strata0.2.8-omp18.14.0` and `members[0].server_fingerprint`
`9f4a2da58a71a25236c54e177659295a662fcb477a73d868de8133650ffd96ff`, with the same member, port and roles. Keep this
root separate from the other routes' roots. All routes use local port 18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-batchmtp-pledirect-strata0.2.8-omp18.14.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.8 `slots4-parking` profile**, not its current v0.2.27
Qwen4 profile. Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-strata0.2.8-omp18.14.0`, `route_fingerprint`
`e33711b249dfc92363164cb8097abe32f30ebeff7b0d4c33c66fb957ee4666b9`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.8-omp18.14.0` and `members[0].server_fingerprint`
`5612e5970d1470b9a3bdd70b399e3a2a83946c4cc22bc37d8eb0165e13f883aa`, with the same member, port and roles. Keep this
root separate from the other routes' roots. All routes use local port 18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-strata0.2.8-omp18.14.0.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-strata0.2.8-omp18.14.0"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.7 profile**, not its current v0.2.27 Qwen4 profile.
Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-strata0.2.7-omp18.13.2`, `route_fingerprint`
`f65463389d3166b2e46566c7703d6d35b0ce5502009f888ddb5a4f6f9a0c99ce`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.7-omp18.13.2` and `members[0].server_fingerprint`
`6f8fc6b2683ef4e1118b36401b93517916b31a1da12949260cc96e85d9f47e3d`, with the same member, port and roles. Keep this
root separate from the other routes' roots. All routes use local port 18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-strata0.2.7-omp18.13.2.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-strata0.2.7-omp18.13.2"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.3 profile**, not its current v0.2.27 Qwen4 profile.
Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-strata0.2.3-omp18.12.6`, `route_fingerprint`
`cc0749cfdb5da0eebb9589c3b2190ec511f381b427d32955ffcdeae8daf4b089`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.3-omp18.12.6` and `members[0].server_fingerprint`
`349248ac0b60d278e37d607576a48148fb68ab052f32850c37680b2c659b2468`, with the same member, port and roles. Keep this
root separate from the other routes' roots. All routes use local port 18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-strata0.2.3-omp18.12.6.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-strata0.2.3-omp18.12.6"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.2.1 profile**, not its current v0.2.27 Qwen4 profile.
Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-strata0.2.1-omp18.10.1`, `route_fingerprint`
`1ec38fd6eb1f9e5d6c4bda07309bdf976d127167cb631e83661f17d6f12dcb8b`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.2.1-omp18.10.1` and `members[0].server_fingerprint`
`7b5d41632623fa8e3bbf78ff23d8413b3a17d7f1997d06f03f390eb38945b969`, with the same member, port and roles. Keep this
root separate from the other routes' roots. All routes use local port 18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-strata0.2.1-omp18.10.1.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-strata0.2.1-omp18.10.1"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.1.44.1 profile**, not its current v0.2.27 Qwen4 profile.
Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1`, `route_fingerprint`
`f0dbedcb73d94cd85432bb2e879ea71fefb4c037857b5603b3fa1cac86bbd202`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.44.1-omp18.10.1` and `members[0].server_fingerprint`
`80a6a9936a2972a7c7553b9bcef94315f1b2a863ccfc44654023643eb71b4042`, with the same member, port and roles. Keep this
root separate from the other routes' roots. All routes use local port 18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-strata0.1.44.1-omp18.10.1"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.1.43.1 profile**, not its current v0.2.27 Qwen4 profile.
Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1`, `route_fingerprint`
`547bbee99c4384ab6c56b2312f6313e64f66a2690591e6a0aebc1f38151598ef`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.43.1-omp18.10.1` and `members[0].server_fingerprint`
`eeaf4c597182a8dec8a681c975452bcc4c04970ed69086a72ae4fbf9fc8b8011`, with the same member, port and roles. Keep this
root separate from the other routes' roots. All routes use local port 18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-strata0.1.43.1-omp18.10.1"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

These commands belong to the PRO's qualified **earlier 262K v0.1.42 profile**, not its current v0.2.27 Qwen4 profile.
Start from the same template and set this route's identity before fetch, key pull or launch: `route_id`
`client-rtxpro6000-262k-strata0.1.42-omp18.8.9`, `route_fingerprint`
`c9c0eb9649f9c4703ac175ab086c8d1a80fe74089b4e65ef12fc17a92bb78145`, `members[0].server_profile`
`win11-rtxpro6000-iq3s-262k-slots4-parking-strata0.1.42-omp18.8.9` and `members[0].server_fingerprint`
`7ee9263ca729bf308ef3c14a0196e0608b216da93140ee9a5cd6be638a993660`, with the same member, port and roles. Keep this
root separate from the other routes' roots. All routes use local port 18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-262k-strata0.1.42-omp18.8.9.json
ROOT="$HOME/omp-strata-client-rtxpro6000-262k-strata0.1.42-omp18.8.9"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set this route's identity fields and the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

</details>

### Qualified 0.1.41 route for the earlier 131K profile

<details>
<summary>Earlier 131K route (v0.1.41 on 2026-10-09) and procedure</summary>

- `routes/client-rtxpro6000-strata0.1.41-omp18.8.6.json` (qualified, earlier route, owner 2026-10-09): one 131K RTX PRO
  6000 server (`win11-rtxpro6000-iq3s-131k-slots4-parking-strata0.1.41-omp18.8.6`, four batch slots), every chat role
  on it. Its ledger records G23 **passing on 2026-10-09** from a Mac Studio client
  ([receipt](../releases/client-rtxpro6000-strata0.1.41-omp18.8.6/receipts/cd43354d72c0421c8d21ab3c72257b51.json))
  with the same checks; stream TTFT through the tunnel was 0.19 s.

These commands belong to the PRO's qualified **earlier 131K v0.1.41 profile**, not its current 262K profile.
The committed example already pins this route; edit only its private `alias`, `remote_root` and
`remote_platform` fields. Keep this root separate from the other routes' roots. All routes use local port
18191, so run only one at a time.

```sh
ROUTE=routes/client-rtxpro6000-strata0.1.41-omp18.8.6.json
ROOT="$HOME/omp-strata-client-rtxpro6000-strata0.1.41-omp18.8.6"
mkdir -p "$ROOT/state"
install -m 600 examples/remote/bindings.example.json "$ROOT/state/bindings.json"
# Set the private binding fields before running the commands below.
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" --remote rtxpro6000-win-a
```

</details>

### Binding and key handling (every route)

`pull-key` reads `<remote-root>/state/strata-api-key` from SSH stdout with stdin
closed and `BatchMode=yes`. It refuses blank, short, non-ASCII or whitespace-
containing keys. A temporary file is restricted before secret bytes are written,
then atomically installed at `<client-root>/state/keys/<label>.key`. On POSIX the
mode is 0600; on Windows the existing current-user ACL helper is used. A failed
transfer does not replace an existing key. A sibling `<label>.key.json`, also
user-only, binds the key digest to the SSH alias, remote root and remote platform
used by `pull-key`. Changing any of those binding fields refuses launch before
network activity: `binding changed since pull-key; run pull-key again`. Missing
metadata or an interrupted key/metadata replacement also fails closed. Run
`pull-key` again; do not install a raw key file without its provenance. SSH output,
keys and response bodies are never included in launcher errors or receipts.

The forward is an argv-only child command, not a shell command:

```text
ssh -NT -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=3 -o BatchMode=yes -o ControlMaster=no -o ControlPath=none -o ForkAfterAuthentication=no -L 127.0.0.1:LOCAL_PORT:127.0.0.1:SERVER_PORT ALIAS
```

An occupied local listener is refused, not adopted. Closed-connection TIME_WAIT
is not mistaken for a running listener. Readiness and OMP startup require that
every listener on the port, on any address (including IPv4 and IPv6 wildcards),
belongs exclusively to the still-running SSH child. A listener sample does not
authorize a later connection: each key-bearing launcher/probe HTTP connection
connects without sending HTTP bytes, then verifies that the server half of that
exact established TCP four-tuple belongs exclusively to the live SSH child.
Only then may it send the request. Ownership is queried with macOS
`/usr/sbin/lsof`, Linux `/proc` TCP inode/descriptor tables, or Windows
`Get-NetTCPConnection` via `powershell.exe -NoProfile`. Missing, incomplete or
unavailable ownership data refuses credentials. A replacement listener cannot
inherit an already established TCP connection. Before OMP starts, the launcher checks
public `/health`, requires unauthenticated `/v1/models` to return 401, then checks
the model id, exact Strata build version, context and frozen empty shared
settings with the key. Missing keys, wrong keys, a wrong model/version, stopped
servers or failed tunnels fail closed. Preflight follows no HTTP redirects and
uses no inherited proxy, so it cannot forward the bearer key to another origin.

SSH lives in an owned POSIX session/process group, or a Windows kill-on-close job
assigned while the child is suspended. Normal exit, client error, Ctrl-C, SIGTERM
and partial fleet startup all unwind ownership. ProxyCommand descendants are
included. SIGINT/SIGTERM are deferred until a spawned child is published and
contained, and throughout teardown, so interruption cannot skip escalation or
lose the process handle. Cleanup attempts every owned OMP process and tunnel
even if one close fails; failed handles remain available for another close, and
the aggregate error is reported only after the other cleanup attempts.
Inherited multiplexing and background-after-authentication are explicitly
disabled so the foreground child cannot silently become an independently persistent
master. The SSH binary and the operator's SSH configuration remain trusted; this is
not a sandbox for a hostile ProxyCommand or model-generated tools.
On macOS a zombie-only process group can report EPERM rather than ESRCH; teardown
accepts that only after a read-only process-state snapshot finds no live member.
An actual permission failure against a live group is still an error.
After a leader has been reaped, a live process at its old PID prevents any group
signal: that PID has been reused. If no such process exists, descendant-group
cleanup remains enabled. Windows containment continues to use the job handle.
Native Windows job behavior still requires its real-client qualification gate.

OMP uses the same isolated HOME, named profile, credential allowlist, discovery-
off flags, `update.auto: false` and `startup.setupWizard: false` pins, retry/model-fallback settings and
closed-loopback proxy egress guard
as local launch. The guard is defense in depth, not an OS firewall. An SSH-exit
watcher immediately kills the owned OMP process group/job, without a transport
grace period or a provider switch. Stock OMP's documented HTTP transport retries
still exist; disabling retry settings is not a promise of zero transport resends.
The stock OMP transport is unmodified: its startup ownership check plus an exit watcher
are not an atomic per-request credential firewall against a hostile local
process. Host-free regressions exercise a squatter taking the port after the
readiness probe, a squatter rebinding immediately after SSH dies, and a stale
listener sample before launcher/probe connect; none receives an Authorization
header in those exercised races. Only launcher/probe HTTP connections have the
established-peer check; stock OMP retains the exit-to-kill window described above.

On OMP 19 routes the generated config also sets `composer.predictions: false` (no extra
request to Strata after each interactive answer), `launch.enabled: false` (no service-mode daemon outliving OMP) and
`spelling.autocomplete: off`, and disables the `ssh-json`, `ssh-config` and `custom-context` discovery providers;
the environment pins `PI_AI_CODEX_CLIENT_VERSION` to stock's compiled floor (`0.169.0` on 19.0–19.2.x,
`0.172.0` from 19.3.0), so OMP skips the npm registry
lookup of the Codex client version at startup (`6591bb2`). OMP 19.2.1 keeps 19.0.0's chat wire, rendered keys and
defaults. From OMP 19.3.0 every launch also runs with `OMP_AUTH_ENCRYPT=0`, because in auto mode a fresh OMP can read
or create a machine-wide key in the user's OS credential vault ([UPSTREAM.md](UPSTREAM.md#stock-omp-1930-surface)).
`launch-omp` refuses `--offline` on these routes, because it would restrict subagents to the active provider
(`3e1bbb2`). Routes on OMP 18.x, including the `v0.2.13` `df2tuned` alternate route, keep their earlier renders.

Since OMP 19.2.1, because the route config sets `providers.maxInFlightRequests`, every OMP run that reaches
Strata starts a per-user provider-slot worker. The worker exits about 3 s after its last client (3.0-3.1 s measured on
Windows with 19.2.1 and 2.98-3.08 s with 19.3.0; 3.195 s on the Mac Studio client in the v0.2.23 route's G23), and a
client that shares an OMP home with a running worker joins it instead of starting another. The gates wait for exactly
that worker's idle exit and allow no other process to survive ([UPSTREAM.md](UPSTREAM.md#stock-omp-1930-surface)).
From 19.4, stock can also probe the configured provider with GETs through the same owned forward before
or alongside the first turn. These requests are not inference calls and do not change the SSH or provider boundary
([UPSTREAM.md](UPSTREAM.md#stock-omp-1944-surface)).

To continue after an outage, deliberately launch again with the same root and
`-- --continue`. OMP's previously persisted transcript is authoritative. Immediate
termination can discard the unfinished turn and its unflushed tail; no final
aborted/error event is guaranteed. A new server does cold re-prefill; no GPU cache
or durable engine state is claimed restored. On Strata v0.2.16 the first answer after the server restarts a
stopped engine can ignore the conversation: in one RTX PRO 6000 G15 run the first recall after an engine kill
answered that the file holding the nonce was never read, and the next identical recall returned the nonce
([Niko1221/Strata#6316](https://github.com/Niko1221/Strata/issues/6316); [UPSTREAM.md](UPSTREAM.md#strata)). On
Strata v0.2.22, v0.2.23 and v0.2.27 restart recall (G15) passed on every lane that ran it, and this did not recur.

## Fleet roles

No fleet route is currently published or qualified; a fleet route remains a draft until its own G23 and all referenced
server manifests are qualified. This is how one is used once drafted:

<details>
<summary>Draft fleet route configuration and stock OMP subagent routing</summary>

Its neutral bindings example has one entry per member: copy it into a
**different** client root and edit each member's private binding. Then, with
`FLEET_ROUTE_ID` standing for the fleet route's id:

```sh
ROUTE=routes/FLEET_ROUTE_ID.json
ROOT="$HOME/omp-strata-FLEET_ROUTE_ID"
python3 scripts/omp_strata.py fetch --profile "$ROUTE" --root "$ROOT" --only omp
python3 scripts/omp_strata.py pull-key --profile "$ROUTE" --root "$ROOT"
python3 scripts/omp_strata.py launch-omp --profile "$ROUTE" --root "$ROOT" \
  --fleet "$ROOT/state/bindings.json"
```

One tunnel is opened and authenticated per member before OMP starts. A partial
startup failure closes every tunnel already opened. Every member becomes one
`strata-<label>` provider, `api: openai-completions`, with
`providers.maxInFlightRequests[provider]` equal to that server profile's batch
slots (stock setup `--parallel N`), else 1. Without slots each Strata server
executes one request at a time. This setting is not a global distributed
concurrency limiter; server FIFO history is the authority for measured service
overlap.

Every chat role is explicit. Main-session roles stay on the main member; task,
advisor and judge roles select a worker. `task.agentModelOverrides` pins the
stock `task` and `scout` to that worker without replacing their definitions:
stock prompts, tools, output schemas and thinking levels are preserved. These
two names are reserved and cannot be redefined in a public route. Additional
named scouts from a route's `agents` map use native user-agent
`model: strata-<label>/<model-id>` frontmatter and an explicit
`tools: read, find, grep, glob` allowlist; OMP supplies their result-submission
tool. No extension/plugin is installed.

Stock OMP 18.13.2 adds `ast_grep` to its bundled scout; it does not change this integration's explicit
allowlist for additional named scouts. The supplemental fan-out proof requires a nonempty named-agent map
and does not claim a fixed tool census for OMP's bundled scout.

**Observed with stock OMP 18.4.6, 18.4.8, 18.4.10 and 18.4.12:** model overrides
route the unmodified stock task/scout definitions, while native `model:`
frontmatter routes named scouts. `--no-extensions --no-skills --no-rules` does
**not** disable these native user agents. Real-binary mock tests require exact
worker results in the main transcript and exercise rejected named-scout
write/edit/bash calls. They answer native task-label and effort-judgment requests
separately: asynchronous auxiliary requests make a fixed parent HTTP-request
count an invalid routing proof. A route remains a draft until its independent
qualification is complete.

The pinned real-binary CLI-policy check also parses value-taking options and
short aliases from `--help`: every option must be blocked by the wrapper or
explicitly reviewed as safe. A new value-taking routing/configuration/extension
option cannot silently become a launcher escape on the next pinned upgrade.
OMP 18.13's `--warn-cost` and `--max-cost` are reviewed pass-through options:
stock v18.13.2 parses USD thresholds and applies only non-persisted session-cost
overrides. They neither select another provider/model nor load config or code;
the max-cost gate can stop new requests (print-mode exit 3), not cancel ones
already in flight. These local Strata providers declare zero token prices, so
the flags are not a host-resource or power-use limit. OMP 18.17's `--spinner-interval`, `--max-fps` and `--motion`
are also reviewed pass-through options (`243290e`), applying only ephemeral TUI display overrides for that run;
OMP 18.18.3's native CLI recheck (`44a3468`) found no top-level CLI flag change. OMP 19.0.0's pinned-help and
native-parser checks found no new value-taking root option (`6591bb2`); its `--offline`, `--no-judge` and
`--no-spotlight` are booleans, and the route launcher refuses `--offline` (see "Binding and key handling").
The real-binary probes also require glued short values, short clusters containing
a forbidden alias, and abbreviated forbidden long options (separate and `=`
values) to fail as unknown flags, in an isolated HOME/environment.

</details>

## G23 and fan-out evidence

Run probes only in an explicit operator-approved server window. They make real
inference requests; G23 also restarts each server using commands you supply.
Nothing here automatically contacts a host during validation or CI.

Create a private `restart-commands.json` object mapping **each route member label**
to a nonempty argv array for your known restart operation. It is run without a
shell, with stdin closed and stdout/stderr suppressed. Do not include secrets in
argv. The probe verifies a changed `/metrics` `totals.since` and rechecks identity,
so a no-op command cannot count as a restart.

```sh
python3 scripts/remote_gates.py --profile "$ROUTE" --root "$ROOT" \
  --bindings "$ROOT/state/bindings.json" \
  --restart-commands "$ROOT/state/restart-commands.json" \
  --output "$ROOT/proofs/g23-window" --implementation-commit "$(git rev-parse HEAD)"
python3 scripts/fanout_proof.py --profile "$ROUTE" --root "$ROOT" \
  --fleet "$ROOT/state/bindings.json" --scouts 4 \
  --output "$ROOT/proofs/fanout-window" --implementation-commit "$(git rev-parse HEAD)"
```

Use a new output directory each time. Raw OMP output and transcripts remain under
the client root; on OMP 19 that includes each session's `changes.jsonl` change
journal, which records shell calls and file writes. Only the scrubbed summary and
schema-valid receipt may be considered for export after the normal public-hygiene review.

`remote_gates.py` exercises every route member: no key refused before launch,
wrong key -> 401 and failed preflight, health RTT/stream TTFT through SSH,
mid-stream tunnel loss with a failed turn and preserved prior transcript, deliberate
reopen, client restart, and a verified server restart followed by exact nonce
recall from transcript replay. TTFT includes inference; without a direct-path
baseline it is not an isolated measurement of SSH overhead. The TTFT clock starts
after connect and established-peer verification. Metrics timing bounds include ownership-query
time and must be interpreted conservatively.

`fanout_proof.py` drives stock OMP's **task tool**, not independent fake clients,
first with every scout on one member and then with the fleet's model-bound
scouts. It requires the requested batch and exact completed scout results in the
persisted transcript, including stock `custom_message` / `async-result`
deliveries (not only `wait` results). Prompt echoes and parent-generated text do
not count. Authenticated `/metrics?requests=all` supplies each server's
`requests[].time` and `duration_s`, plus request-count/instance continuity. The
report records per-provider and combined overlap. Clocks are offset using the
metrics RTT midpoint; Strata durations are rounded to 0.1 seconds. Run with no
other clients and interpret small overlaps within those uncertainties cautiously.
History overflow, failed requests and server restart invalidate the comparison.
On OMP 19, `fanout_proof.py`'s default per-batch budget is 305 s (stock's five-second
first idle wait, its four-minute back-to-back wait and one minute for dispatch and
delivery, `3e1bbb2`); its `--timeout` option overrides it.

Both scripts emit `schemas/receipt.schema.json` receipts with gate G23.
`--host-free` can never produce a G23 pass. A live fan-out report is supplemental
and remains `blocked` for G23 because it does not replace the auth/drop/restart
probe. Neither script edits a release ledger automatically.
