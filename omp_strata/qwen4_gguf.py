"""OpenUncensored Qwen4-35B-A3B GGUF on stock Strata's GGUF route: the q4_lite component's `strata` program.

Stock v0.2.28 runs a Qwen4 GGUF on the q4_lite component's `strata` program after three preparations
(docs/QWEN4_35B.md, setup.py qwen4_gguf_prepare): tools/qwen4_split_gguf.py writes the 40-block trunk view (llama.cpp's
merged tensors split as byte-exact row slices, the PLE table left in the original file), tools/iq_pack.py --compat-bf16
writes the native pack (experts as stored, the float projections in the engine's form, the tokenizer and chat template
exported from the GGUF) and qwen4_family.write_uniform_profile writes the 40 x 256 expert profile. The drafter is the
publisher's Q8_0 MTP sidecar converted by stock tools/qwen4_mtp_rt.py --experts native.

Install runs exactly those stock tools on the hash-pinned publisher files and pins every derived file. The run config
comes from stock qwen4_family.gguf_engine_args. The model keeps the publisher's identity: its model name is never a
stock build's, so the wrapper's stock-build keys (qwen4_mtp, the GGUF build table) are not used; the drafter is the
explicit `--mtp <runtime> --spec 3 --spec-min-p 0.5` with `"drafting": "mtp"`, and `"parallel"` is stock's generic
`--batch N`.

A tuned profile adds exactly the measured tuning (TUNED_USER_ARGS, TUNED_ENGINE_ENV) through stock's own mechanisms: the
flags as the config's "user_args" (the person's options stock server.py merges over the generated args at every start)
and the switches as strata.engine_env (the config's "env", which the stock server hands to the engine).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import qwen4
from .common import IntegrityError, read_json, sha256_file, verify_file

FAMILY = qwen4.FAMILY
TAG = "v0.2.28"
PROGRAM = "strata.exe"
REPO = "OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF"
REVISION = "81a0b3d826fcfb27cdc3a04ee91df94218a451d7"
LICENSE = "Apache-2.0 (publisher model card; base model Qwen/Qwen4-35B-A3B)"
VARIANT = "qwen4-35b-a3b-openuncensored"
CARD = "NVIDIA RTX PRO 6000 Blackwell Workstation Edition"
CONTEXT = 1048576
SPEC_K = 3
# Stock gpu_fit.unsloth_kv_resident_default: 32768 cells for any card above 24.5 GB at a context of 128K or more.
KV_RESIDENT = 32768
# Measured on the RTX PRO 6000 (diag sweep, 2026-12-06, engine 0.1.75.1; ratios against stock at 8K / 128K / 512K / 1M):
# --prefill auto:32768 (stock's own printed tip, settled at 32,768-token chunks) reads 1.03 / 1.28 / 1.36 / 1.38x faster;
# STRATA_TOPK_SPLIT=1 (stock's Turing default, kernels/cuda/qsa_select.cu:2755-2800; identical selected cells by
# construction) decodes 0.99 / 1.06 / 1.22 / 1.36x; STRATA_SELECT_TWO_PASS=1 (exact, same cells) adds 1.06-1.10x to prompt
# reads from 512K.
TUNED_USER_ARGS = ["--prefill", "auto:32768"]
TUNED_ENGINE_ENV = {"STRATA_SELECT_TWO_PASS": "1", "STRATA_TOPK_SPLIT": "1"}
PIN_SOURCE = f"Hugging Face LFS SHA-256 at {REPO}@{REVISION}"
MTP_SOURCE = "mtp-Qwen4-35B-A3B-Uncensored-Q8_0.gguf"
PROFILE_FILE = "expert-profile-40x256.bin"
PROFILE_PIN = (81944, "2d2b771dcf90d3a9d56b0ebb4180717eade94adbf4392308dfe90782040a292c")
MTP_RT = "mtp-rt"
MTP_RT_PINS = {
    "dense.bin": (67713024, "7d17fdf733ad443c54a986f203799f801f24c268563131068c7be267a1f50ad6"),
    "dense.txt": (1660, "e6be583a122872803dd3c02b476ca5a31de32e9c3a882c254b43a5d8830aad83"),
    "experts.bin": (855638016, "1a5c664e05796ecb46cf2dccf53f0c8b7725862798f740b88df5fae4ee9b067b"),
    "experts.txt": (93, "a691c21d8f93d6a5474799799bcf17c1cfa7002dab09d00da1227d9b2cd9c8fc"),
}
# iq_pack writes the trunk's absolute path into compat-bf16.json; that file is checked by content, not bytes.
COMPAT_BF16 = "compat-bf16.json"
TOKENIZER_OUTPUTS = qwen4.TOKENIZER_OUTPUTS


@dataclass(frozen=True)
class Build:
    quant: str
    label: str
    source: tuple[str, int, str]
    trunk: tuple[int, str]
    pack: dict[str, tuple[int, str]]
    compat_bf16: tuple[tuple[str, str, int], ...]

    @property
    def trunk_name(self) -> str:
        return f"trunk40-ou-{self.label}.gguf"


BUILDS: dict[str, Build] = {
    "OpenUncensored-Q8_0": Build(
        quant="Q8_0", label="q8_0",
        source=("Qwen4-35B-A3B-Uncensored-Q8_0.gguf", 59402710592,
                "5bfd1e957ebb901c1737ba6253f1fa1aa4bf1047355a06c4903d48028eb3580f"),
        trunk=(37642231360, "d0021feaf02187678f70ccf94b6f958e195b9e8fa8a4176c236cf52a59bc5825"),
        pack={
            "conversions.json": (28075, "01d85562fdc58224c082eb41c3ba8a74b0b5d93172b9e20a1506d3fbcbee7d99"),
            "dense.bin": (776098304, "e8a353db02838c4bb18e71bf0de24d13dac915ad2ec953e3ba46d2d6a9154500"),
            "index.txt": (77064, "19ebbbc97ca39c26694bbc9c2a15dcdcfa72cfd672930e004ce0afbfde475a91"),
            "native_experts.txt": (2667, "f9d46459d8782549c8b0d7f07445373d12985c7fdad5da4dbe3e0a74a2e0ba82"),
            "tokenizer/chat_template.jinja": (11670, "fa5c7fb06ab489f810663114f507c0473460162d89721c3b6b85081a1b65da4f"),
            "tokenizer/merges.txt": (3600844, "080cf95432173729d160346b7882bd2a644b07f7a3813a3eb73f4e66787bfde9"),
            "tokenizer/token_type.json": (744960, "4b6efcb1612066847b5ad7522d44908d311484f022bd521f470daa621c29db36"),
            "tokenizer/tokenizer.json": (536, "3fb7a67360ce4d41c7092eb6411f8f4925bed65ea99cbe57ed19f2ffe4ae7ea5"),
            "tokenizer/vocab.json": (5737005, "4ba64f0332abcfb0b600b7df1537d1e836e68009d5fb7cdb77339738dc6365c4"),
        },
        compat_bf16=(("blk.1.ple_conv1d.weight", "BF16", 65536), ("blk.1.ple_value.weight", "Q8_0", 8388608)),
    ),
}
MTP_PIN = (MTP_SOURCE, 2018664608, "44d2cfd56bbfc06edadb1252c1cac610a91fd341d169e42ee2e3b831b3d599c3")
# Engine 0.1.75.1 serves the GGUF route under the generic Strata INFO label (observed /props build_info).
BUILD_LABELS = frozenset({"Strata 0.1.75.1"})


def is_build(data: dict) -> bool:
    setup = data.get("strata", {}).get("setup_args", {})
    return setup.get("family") == FAMILY and setup.get("model") in BUILDS


def build_of(data: dict) -> Build:
    return BUILDS[data["strata"]["setup_args"]["model"]]


def model_name(build: str) -> str:
    return FAMILY + "-" + build.lower()


def model_pin(build: str) -> dict:
    b = BUILDS[build]
    return {"variant": VARIANT, "quantization": b.quant, "repository": REPO, "revision": REVISION, "license": LICENSE,
            "files": [{"path": name, "bytes": size, "sha256": digest, "sha256_source": PIN_SOURCE}
                      for name, size, digest in (b.source, MTP_PIN)]}


def setup_args(build: str, gpu: int, parallel: int) -> dict:
    return {"family": FAMILY, "model": build, "context": CONTEXT, "kv": "int8", "vision": "no", "mtp": "on",
            "loop": "off", "effort": "high", "gpu": gpu, "parallel": parallel}


def stock_flags() -> list[str]:
    return ["--max-context", str(CONTEXT), "--kv", "int8", "--mtp", "--spec", str(SPEC_K), "--batch"]


def validate(data: dict) -> list[str]:
    from .profile import _check_engine_component, _check_python_lock
    strata, host = data["strata"], data.get("host") or {}
    if strata.get("tag") != TAG:
        return [f"strata.tag: the OpenUncensored GGUF route is reviewed on {TAG} only"]
    row = qwen4.tuple_row(TAG)
    setup = strata["setup_args"]
    build = setup.get("model")
    if (host.get("gpu_model") != CARD or host.get("gpu_index") != 0 or type(host.get("gpu_index")) is not int
            or "gpus" in host or host.get("route") != "native-windows" or host.get("os") != "windows"
            or host.get("display_attached") is not True):
        return ["host: the OpenUncensored GGUF lane is reviewed on the display-attached RTX PRO 6000 only"]
    problems = []
    parallel = setup.get("parallel")
    if type(parallel) is not int or not 1 <= parallel <= 8:
        problems.append("strata.setup_args.parallel: stock's generic --batch takes an integer from 1 to 8")
    elif setup != setup_args(build, 0, parallel) or any(type(setup[key]) is not int for key in ("gpu", "context")):
        # Dict equality alone would admit 0.0 or 1048576.0; stock's config builder needs integers (int(str(0.0)) fails).
        problems.append("strata.setup_args: not the reviewed GGUF build, GPU, 1M context, KV, MTP, Loop and effort")
    expected = {"tag": TAG, "commit": row.commit, "repository": "https://github.com/Niko1221/Strata.git",
                "engine_version": row.engine_version, "engine_component": row.component, "artifacts": row.artifacts,
                "model_name": model_name(build), "undeclared_tool_calls": "call", "drafting": "mtp",
                "expected_engine_flags": stock_flags()}
    tuned = "user_args" in strata or "engine_env" in strata
    if set(strata) != expected.keys() | {"python_lock", "setup_args"} | ({"user_args", "engine_env"} if tuned else set()):
        problems.append("strata: unreviewed keys for the OpenUncensored GGUF route")
    if tuned and (strata.get("user_args") != TUNED_USER_ARGS or strata.get("engine_env") != TUNED_ENGINE_ENV):
        problems.append("strata.user_args / strata.engine_env: only the measured OpenUncensored tuning is reviewed")
    for key, want in expected.items():
        if strata.get(key) != want:
            problems.append(f"strata.{key}: not the reviewed OpenUncensored GGUF pin")
    if data.get("model") != model_pin(build):
        problems.append("model: exactly the pinned publisher GGUF and its Q8_0 MTP sidecar required")
    _check_engine_component(problems, strata.get("engine_component"), strata, host, prefix=qwen4.COMPONENT_ID)
    lock = strata.get("python_lock")
    _check_python_lock(problems, lock, data.get("status"))
    if isinstance(lock, dict) and lock.get("path") not in row.python_locks:
        problems.append("strata.python_lock.path: not a reviewed lock for this Qwen4 tuple")
    return problems


# ---------------------------------------------------------------------------------------------- paths in the root
def prepared_dir(layout) -> Path:
    """Stock's folder for the prepared files of a GGUF build from a person's own files (setup.py qwen4_prepared_folder)."""
    return layout.data / "models" / FAMILY / "prepared" / layout.profile.data["strata"]["setup_args"]["model"]


def source_path(layout) -> Path:
    return layout.models_dir / build_of(layout.profile.data).source[0]


def mtp_source_path(layout) -> Path:
    return layout.models_dir / MTP_SOURCE


def trunk_path(layout) -> Path:
    return prepared_dir(layout) / build_of(layout.profile.data).trunk_name


def profile_path(layout) -> Path:
    return prepared_dir(layout) / PROFILE_FILE


def mtp_rt_dir(layout) -> Path:
    return prepared_dir(layout) / MTP_RT


def pack_dir(layout) -> Path:
    """Stock writes a GGUF build's pack to <data>/packs/<run tag> (setup.py install_qwen4_gguf)."""
    return layout.data / "packs" / layout.profile.data["strata"]["model_name"]


def tokenizer_dir(layout) -> Path:
    return pack_dir(layout) / "tokenizer"


def engine_program(layout) -> Path:
    return qwen4.engine_dir(layout) / PROGRAM


# ---------------------------------------------------------------------------------------------- install
def verify_inputs(layout, *, log) -> None:
    s = layout.profile.data["strata"]
    for row in layout.profile.data["model"]["files"]:
        verify_file(layout.model_file(row), row["bytes"], row["sha256"], source=row["sha256_source"], deep=True, log=log)
    for key in ("feed", "feed_sig"):
        row = s["artifacts"][key]
        verify_file(layout.engine_dir / row["file"], row["bytes"], row["sha256"], source=row["sha256_source"],
                    deep=True, log=log)
    qwen4.check_component_selection(layout)


def _derived_pins(layout) -> dict[Path, tuple[int, str]]:
    build = build_of(layout.profile.data)
    pins = {trunk_path(layout): build.trunk, profile_path(layout): PROFILE_PIN}
    pins.update({mtp_rt_dir(layout) / name: pin for name, pin in MTP_RT_PINS.items()})
    pins.update({pack_dir(layout) / name: pin for name, pin in build.pack.items()})
    return pins


def _pinned_tree(directory: Path, pins: dict[Path, tuple[int, str]], *, extra: frozenset[str] = frozenset()) -> None:
    found = {p for p in directory.rglob("*") if p.is_file() and not p.name.endswith(".verified.json")}
    expected = {p for p in pins if directory in p.parents} | {directory / name for name in extra}
    if found != expected:
        names = sorted(p.relative_to(directory).as_posix() for p in found ^ expected)
        raise IntegrityError(f"{directory.name}: unexpected or missing prepared files: {', '.join(names)}")


# Derived files at least this large keep a cached proof beside them (common.verify_file), like the model files; the
# smaller ones are rehashed, so the exported tokenizer folder holds only what stock wrote.
PROOF_MIN_BYTES = 64 << 20
PIN_NOTE = "OpenUncensored GGUF preparation pin (stock tools at v0.2.28)"


def _check(path: Path, size: int, digest: str, *, deep: bool, log) -> None:
    if size >= PROOF_MIN_BYTES:
        verify_file(path, size, digest, source=PIN_NOTE, deep=deep, log=log)
    elif not path.is_file() or path.stat().st_size != size or sha256_file(path) != digest:
        raise IntegrityError(f"{path.name}: not its pinned preparation output")


def proof_paths(layout) -> set[Path]:
    """The derived files checked by cached proof at a start (lifecycle.verify_install_fast)."""
    return {path for path, (size, _) in _derived_pins(layout).items() if size >= PROOF_MIN_BYTES}


def _check_compat(layout) -> None:
    try:
        compat = read_json(pack_dir(layout) / COMPAT_BF16)
    except (OSError, ValueError):
        compat = None
    want = {"source": str(trunk_path(layout)), "rounding": "nearest-even",
            "tensors": [{"name": n, "source_type": t, "bytes": b} for n, t, b in build_of(layout.profile.data).compat_bf16]}
    if compat != want:
        raise IntegrityError(f"{COMPAT_BF16}: not the pinned BF16 rounding record for this trunk view")


def verify_prepared(layout, *, log, deep: bool = True) -> None:
    """Every derived file is exactly its pin; the pack and the drafter runtime hold nothing else."""
    pins = _derived_pins(layout)
    for path, (size, digest) in pins.items():
        _check(path, size, digest, deep=deep, log=log)
    _pinned_tree(mtp_rt_dir(layout), pins)
    _pinned_tree(pack_dir(layout), pins, extra=frozenset({COMPAT_BF16}))
    _check_compat(layout)


WRITE_CONFIG = """
import json, sys
from pathlib import Path
sys.path.insert(0, "tools")
from strata_control import qwen4_family, state_epoch, user_args
import setup
path, trunk, ple, pack, profile, mtp, tokenizer = (Path(a) for a in sys.argv[1:8])
fixed = json.loads(sys.argv[8])
args = qwen4_family.gguf_engine_args(trunk, ple, pack=pack, profile=profile, mtp_rt=mtp, ctx=fixed["ctx"], kv="int8",
                                     spec_k=fixed["spec_k"], vram_gb=fixed["vram_gb"], ram_gb=fixed["ram_gb"], backend="cuda")
cfg = {"exe": "component:" + qwen4_family.COMPONENT, "args": args, "cwd": str(Path.cwd()), "tokenizer": str(tokenizer),
       "model_name": fixed["model_name"], "arch": qwen4_family.ARCH, "log": str(path.with_suffix(".log")), "lib_dirs": [],
       "port": fixed["port"], "host": fixed["host"], "effort": fixed["effort"], "thinking": "on", "gpu": fixed["gpu"],
       "gpus_asked": True, "shape_title": qwen4_family.TITLE}
user_args.stamp(cfg, user=fixed["user_args"])
state_epoch.stamp(cfg)
setup.write_config(path, cfg)
"""


def _tool(layout, name: str) -> list[str]:
    return [str(layout.venv_python), "-B", str(layout.control_root / "tools" / name)]


def prepare(layout, *, run, env, log) -> None:
    """Stock's GGUF preparation on the pinned publisher files, then stock's run config. Each step is skipped only when
    its outputs already match their pins (an interrupted install re-runs the step from scratch)."""
    from .install import _run_stock_snippet
    pins = _derived_pins(layout)
    prepared_dir(layout).mkdir(parents=True, exist_ok=True)

    def done(paths, tree: Path | None = None, extra: frozenset[str] = frozenset()) -> bool:
        try:
            for p in paths:
                _check(p, *pins[p], deep=False, log=log)
            if tree is not None:
                _pinned_tree(tree, pins, extra=extra)
            if COMPAT_BF16 in extra:
                _check_compat(layout)
            return True
        except IntegrityError:
            return False

    trunk = trunk_path(layout)
    if not done([trunk]):
        trunk.unlink(missing_ok=True)
        run([*_tool(layout, "qwen4_split_gguf.py"), "--gguf", str(source_path(layout)), "--out", str(trunk)],
            cwd=layout.control_root, env=env, log=log, timeout=3600)
    pack = pack_dir(layout)
    if not done([p for p in pins if pack in p.parents], pack, frozenset({COMPAT_BF16})):
        _remove_tree(pack)
        run([*_tool(layout, "iq_pack.py"), "--gguf", str(trunk), "--out", str(pack), "--compat-bf16"],
            cwd=layout.control_root, env=env, log=log, timeout=3600)
    rt = mtp_rt_dir(layout)
    if not done([p for p in pins if rt in p.parents], rt):
        _remove_tree(rt)
        run([*_tool(layout, "qwen4_mtp_rt.py"), "--gguf", str(mtp_source_path(layout)), "--out", str(rt),
             "--experts", "native"], cwd=layout.control_root, env=env, log=log, timeout=3600)
    profile = profile_path(layout)
    if not done([profile]):
        _run_stock_snippet(layout, "from strata_control import qwen4_family\nimport sys\n"
                                   "qwen4_family.write_uniform_profile(sys.argv[1])\n", str(profile), log=log, env=env)
    verify_prepared(layout, log=log)
    p = layout.profile.data
    host, server = p["host"], p["server"]
    fixed = {"ctx": CONTEXT, "spec_k": SPEC_K, "vram_gb": host["min_gpu_vram_mib"] / 1024,
             "ram_gb": host["min_total_ram_gib"], "model_name": p["strata"]["model_name"], "port": server["port"],
             "host": server["listen_host"], "effort": p["strata"]["setup_args"]["effort"],
             "gpu": p["strata"]["setup_args"]["gpu"], "user_args": p["strata"].get("user_args", [])}
    _run_stock_snippet(layout, WRITE_CONFIG, str(layout.strata_config), str(trunk), str(source_path(layout)), str(pack),
                       str(profile), str(rt), str(tokenizer_dir(layout)), json.dumps(fixed), log=log, env=env)


def _remove_tree(path: Path) -> None:
    import shutil
    if path.is_dir():
        shutil.rmtree(path)


def config_args(layout) -> list[str]:
    """Stock qwen4_family.gguf_engine_args for this root (v0.2.28 terminal/strata_control/qwen4_family.py:889-905)."""
    trunk = str(trunk_path(layout))
    return ["--pack", str(pack_dir(layout)), "--native", trunk, "--native-dense-gguf", trunk,
            "--ple-gguf", str(source_path(layout)), "--expert-profile", str(profile_path(layout)),
            "--expert-cache", "auto", "--prefill", "4096", "--vram-reserve-mib", "512", "--kv", "int8",
            "--mtp", str(mtp_rt_dir(layout)), "--spec", str(SPEC_K), "--spec-min-p", "0.5",
            "--max-context", str(CONTEXT), "--kv-resident", str(KV_RESIDENT)]


def _groups(args: list[str]) -> list[list[str]]:
    """Stock strata_control/user_args.py groups: an option and the values after it, up to the next option."""
    out: list[list[str]] = []
    for arg in args:
        if arg.startswith("--") or not out:
            out.append([arg])
        else:
            out[-1].append(arg)
    return out


def started_args(layout) -> list[str]:
    """The engine arguments stock server.py starts from: the config's args with the profile's user_args merged over them
    (user_args.py merge: every group whose option the person set is dropped, the person's groups come last)."""
    mine = _groups(layout.profile.data["strata"].get("user_args", []))
    flags = {group[0] for group in mine}
    kept = [group for group in _groups(config_args(layout)) if group[0] not in flags]
    return [arg for group in kept + mine for arg in group]


def verify_generated(layout, cfg: dict) -> list[str]:
    s = layout.profile.data["strata"]
    args = config_args(layout)
    expected = {"exe": "component:strata-q4-lite", "args": args, "args_written": args,
                "cwd": str(layout.control_root), "tokenizer": str(tokenizer_dir(layout)), "model_name": s["model_name"],
                "arch": "qwen4exp_q4_lite", "log": str(layout.strata_config.with_suffix(".log")), "lib_dirs": [],
                "port": layout.profile.data["server"]["port"], "host": layout.profile.data["server"]["listen_host"],
                "drafting": "mtp", "effort": "high", "thinking": "on", "gpu": s["setup_args"]["gpu"],
                "gpus_asked": True, "shape_title": "Qwen Qwen4-35B-A3B", "undeclared_tool_calls": "call",
                "parallel": s["setup_args"]["parallel"], "state_epoch": 1,
                **({"user_args": s["user_args"]} if "user_args" in s else {}),
                **({"env": s["engine_env"]} if "engine_env" in s else {})}
    problems = [f"{key} differs from the reviewed OpenUncensored GGUF config" for key in sorted(expected.keys() | cfg.keys())
                if key not in cfg or key not in expected or type(cfg[key]) is not type(expected[key])
                or cfg[key] != expected[key]]
    tok = tokenizer_dir(layout)
    if not tok.is_dir() or {p.name for p in tok.iterdir() if p.is_file()} != TOKENIZER_OUTPUTS:
        problems.append("OpenUncensored exported tokenizer incomplete or unexpected")
    qwen4.check_component_selection(layout)
    return problems


def start_evidence(layout, server: str, engine: str) -> dict:
    """Exact, generation-bounded evidence of a GGUF-route start. Never serialize the absolute argv (private paths)."""
    for refusal in ("[strata] Qwen4-35B-A3B:", "accepted and ignored", "MTP is off", "draft layer is not complete"):
        if refusal in server or refusal in engine:
            raise ValueError("Qwen4 GGUF: refused feature fallback or ignored flag")
    lines = engine.splitlines()
    setup = layout.profile.data["strata"]["setup_args"]
    parallel = setup["parallel"]
    started = [line.split("engine started: ", 1)[1] for line in lines if "engine started: " in line]
    base = " ".join([str(engine_program(layout)), "--serve", *started_args(layout)])
    batch = f" --batch {parallel}" if parallel > 1 else ""
    match = re.fullmatch(re.escape(base + batch) + r" --conversation-cache-mib (\d+)", started[0]) if len(started) == 1 else None
    if match is None:
        raise ValueError("Qwen4 GGUF: expected one pinned `strata --serve` start with MTP, 1M context and the slots")
    if "[strata] Drafting: MTP" not in server:
        raise ValueError("Qwen4 GGUF: the server did not choose the MTP drafter")

    def matches(pattern):
        return [m for m in (re.fullmatch(pattern, line) for line in lines) if m]

    def one(pattern, what):
        found = matches(pattern)
        if len(found) != 1:
            raise ValueError(f"Qwen4 GGUF: expected one {what} line")
        return found[0]

    # Engine 0.1.75.1 (ecd2427a19c2) start lines, observed on the RTX PRO 6000 on 2026-12-06.
    mtp = one(r"strata mtp: draft layer loaded \(native Q8_0/Q8_0\), (\d+) MiB of VRAM .+", "MTP drafter")
    if parallel > 1:
        sessions = one(r"strata generate: --batch: (\d+) slot sessions on CUDA0 \(\d+\.\d+ GiB each\); .+", "slot sessions")
        if int(sessions[1]) != parallel:
            raise ValueError("Qwen4 GGUF: slot session count differs from setup_args.parallel")
    kv = one(rf"strata generate: KV streaming: {KV_RESIDENT} of {CONTEXT} cells per QSA layer in VRAM, "
             r"the K/V in (\d+\.\d+) GiB of pinned RAM", "1M K/V")
    cache = one(r"strata generate: expert cache (\d+) slots, (\d+\.\d+) GiB of VRAM; policy is", "expert cache")
    one(r"strata generate: PLE table locked in RAM \(.+\) in \d+\.\d s", "PLE table in RAM")
    free = matches(r"strata serve: (\d+) MiB of VRAM free with everything loaded")
    return {"build": setup["model"], "program": PROGRAM, "mtp": True, "spec": SPEC_K, "parallel": parallel,
            "conversation_cache_mib": int(match[1]), "mtp_vram_mib": int(mtp[1]),
            "kv_resident_cells": KV_RESIDENT, "kv_pinned_gib_per_slot": float(kv[1]),
            "expert_slots": int(cache[1]), "expert_cache_gib": float(cache[2]), "ple_placement": "locked",
            "vram_free_mib_loaded": int(free[0][1]) if len(free) == 1 else None}
