"""Stock Qwen4 .strata builds on the standalone q4_lite CUDA program (not the GGUF engine)."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .common import IntegrityError, read_json, sha256_file, verify_file

FAMILY = "qwen4-35b-a3b"
TAG = "v0.2.27"
COMPONENT_ID = "strata-q4-lite"
PROGRAM = "strata-q4-lite.exe"
# Both the solo and batch servers in 0.1.75.1 retain the 0.1.74 INFO engine label.
BUILD_LABELS = frozenset({"Strata strata-q4-lite-serve-0"})
REPO = "strata-engine/Qwen4-35B-A3B-Strata"
REVISION = "e41f3637798568c4e0f7844bf14c217bbbe0f69e"
LICENSE = "Qwen base model terms (Qwen/Qwen4-35B-A3B)"
CONTEXT = 131072
# The released .strata engine admits 512K. 1M and batching require an independently
# admitted engine >= 0.1.75; a newer control-app tag alone does not unlock them.
CONTEXTS = (CONTEXT, 262144, 524288)
EFFORT = {"off": "off", "low": "low", "medium": "high", "high": "high"}
CARDS = {
    "NVIDIA GeForce RTX 5090": ("Ultra", 0, False),
    "NVIDIA RTX PRO 6000 Blackwell Workstation Edition": ("Ultra", 0, True),
    "NVIDIA GeForce RTX 3090": ("Balanced", 1, False),
}
PLE = "Qwen4-35B-A3B-PLE-Q8_0.gguf"
MTP = "Qwen4-35B-A3B-MTP.strata"
MODEL_PINS = {
    "Qwen4-35B-A3B-Ultra.strata": (28078309376, "63c6473c4e561457590e9b209ad6b0366011a60fdec12f6d74781e2bb2205438"),
    "Qwen4-35B-A3B-Balanced.strata": (22636199936, "8f2ee55fe78b42653909e2d21caa8a120e7e9cf055b4af30506b2beca1340be7"),
    PLE: (21760423792, "d40e5a44c5859d1a9c215c219feb1108d212898f8f3b74565703e3147d7bbf56"),
    MTP: (375226368, "a88c15d27b271bb379ff03755c49bea761d5c17ec55ddb0b3ef36e1a3eebcbc2"),
    "tokenizer/tokenizer.json": (13305274, "acfb8b5f1aefe5b6705cb33f4bd82e0525efcd6c26658f26a15397696983262e"),
    "tokenizer/tokenizer_config.json": (8645, "316eca8075beddb07a7b31357de252d0a208b9e550d44ec723459e46c8dafda9"),
    "tokenizer/chat_template.jinja": (11897, "33d8fe1cbc49b3320af4afe54b00b9cb14dbf26745e2284fa601bbf46eb958e0"),
    "tokenizer/generation_config.json": (201, "fd7aeda4b1c5c23c80381ab32a06bde66a1da9a0266a3ae75eff7395c83a09fc"),
}
TOKENIZER_OUTPUTS = {"tokenizer.json", "merges.txt", "token_type.json", "vocab.json", "chat_template.jinja"}
VRAM_RESERVE_MIB = 1536


@dataclass(frozen=True)
class TupleRow:
    commit: str
    engine_version: str
    package_dir: str
    package: str
    component: dict[str, str]
    artifacts: dict[str, dict[str, str | int]]
    contexts: tuple[int, ...]
    slots: bool
    python_locks: tuple[str, ...]
    build_labels: frozenset[str]


def _pinned_tuple(tag, *, commit, engine_version, manifest_sha256, build_commit, engine_archive, feed, feed_sig,
                  contexts, slots):
    from .profile import engine_release_tag
    package_dir = engine_version + "-windows-x86_64-cuda-cuda13"
    package = COMPONENT_ID + "-" + package_dir + ".tar.gz"
    component = {"format": "tar.gz", "platform": "windows-x86_64", "backend": "cuda", "variant": "cuda13",
                 "manifest_sha256": manifest_sha256, "build_id": build_commit + "+cuda13.0",
                 "build_source": "packaging/build_cuda_windows.py", "build_commit": build_commit}
    pins = {
        "engine_archive": (engine_release_tag(tag, COMPONENT_ID), package, *engine_archive),
        "feed": (tag, "strata-feed.json", *feed),
        "feed_sig": (tag, "strata-feed.json.sig", *feed_sig),
    }
    artifacts = {
        key: {"file": name, "bytes": size, "sha256": digest, "sha256_source": f"Strata {release} release SHA256SUMS",
              "url": f"https://github.com/Niko1221/Strata/releases/download/{release}/{name}"}
        for key, (release, name, size, digest) in pins.items()
    }
    return TupleRow(commit, engine_version, package_dir, package, component, artifacts, contexts, slots,
                    ("locks/strata-python-cp313-win_amd64-strata0.2.27.txt",), BUILD_LABELS)


TUPLES: dict[str, TupleRow] = {
    TAG: _pinned_tuple(
        TAG, commit="117c554a849ee34b46be7055de552d32fb1aa2b1", engine_version="0.1.74",
        manifest_sha256="1ab1d4cbf27461095b14be2b67c2f92e7f17ca3905c09524f70d04bba4fc19b4",
        build_commit="4b13772d7b0a",
        engine_archive=(590268886, "11ed1b77d2142d684bb708d76c8168f39290473fb99845c8091d799025c708dd"),
        feed=(58080, "6e3e21da0cbf69b7087ecf35910ca8aad78819c7306054e213eb06167751427d"),
        feed_sig=(151, "aba670c7f7a6f48994c3fab8c1a03eb4b930ea407dbc3697d83e51c97f09f2a7"),
        contexts=CONTEXTS, slots=False,
    ),
    "v0.2.28": _pinned_tuple(
        "v0.2.28", commit="e654c31512de7dce66cd767c210ffb28d8e26fb9", engine_version="0.1.75.1",
        manifest_sha256="88c1672f600cb39c937aad4e8f1650341429a460cfb89294616ceb8b5e03a68b",
        build_commit="ecd2427a19c2",
        engine_archive=(613451733, "09c07620d847c1baa2b82956fbd83fad15fd3d1831e06f42c0945c7934c5ab10"),
        feed=(57920, "faf45cef2e30c58305066096976109a3376e6dc5317f13f417eaabfce4ccdae6"),
        feed_sig=(151, "154131f3bfc6dca69b423c027931f8a5a74d237ad859731834386c740c53ac50"),
        contexts=(*CONTEXTS, 1048576), slots=True,
    ),
}
COMMIT, ENGINE_VERSION, COMPONENT = TUPLES[TAG].commit, TUPLES[TAG].engine_version, TUPLES[TAG].component


def tuple_row(data_or_tag: dict | str) -> TupleRow:
    tag = data_or_tag["strata"].get("tag") if isinstance(data_or_tag, dict) else data_or_tag
    if not isinstance(tag, str) or tag not in TUPLES:
        raise ValueError(f"strata.tag: no reviewed Qwen4 tuple for {tag!r}")
    return TUPLES[tag]


def is_pinned(data):
    """Any reviewed Qwen4-35B-A3B lane: a stock .strata build, or the hash-pinned GGUF route (is_gguf)."""
    return data.get("strata", {}).get("setup_args", {}).get("family") == FAMILY


def is_gguf(data):
    """The publisher-GGUF lane on the component's `strata` program (omp_strata/qwen4_gguf.py)."""
    from . import qwen4_gguf
    return qwen4_gguf.is_build(data)


def program(data):
    """The engine program of the lane inside the shared q4_lite component folder."""
    from . import qwen4_gguf
    return qwen4_gguf.PROGRAM if is_gguf(data) else PROGRAM


def model_name(build):
    return FAMILY + "-" + build.lower()


def model_file(build):
    return f"Qwen4-35B-A3B-{build}.strata"


def model_pin(build):
    files = [model_file(build), PLE, MTP, *(name for name in MODEL_PINS if name.startswith("tokenizer/"))]
    return {"variant": FAMILY, "quantization": build, "repository": REPO, "revision": REVISION, "license": LICENSE,
            "files": [{"path": name, "bytes": MODEL_PINS[name][0], "sha256": MODEL_PINS[name][1],
                       "sha256_source": "Stock v0.2.27 qwen4_family pin and pinned Hugging Face SHA256SUMS"}
                      for name in files]}


def artifacts(data_or_tag=TAG):
    return {key: artifact.copy() for key, artifact in tuple_row(data_or_tag).artifacts.items()}


def setup_args(build, gpu, context=CONTEXT, parallel=None):
    args = {"family": FAMILY, "model": build, "context": context, "kv": "int8", "vision": "no",
            "ple": "q8", "mtp": "auto", "loop": "off", "effort": "high", "gpu": gpu}
    if parallel is not None:
        args["parallel"] = parallel
    return args


def stock_flags(context=CONTEXT):
    return ["--max-ctx", str(context), "--kv", "int8"]


def validate(data):
    from .profile import _check_engine_component, _check_python_lock
    if is_gguf(data):
        from . import qwen4_gguf
        return qwen4_gguf.validate(data)
    strata, host = data["strata"], data.get("host") or {}
    tag = strata.get("tag")
    try:
        row = tuple_row(tag)
    except ValueError as exc:
        return [str(exc)]
    setup = strata["setup_args"]
    card = CARDS.get(str(host.get("gpu_model")))
    if (card is None or type(host.get("gpu_index")) is not int or "gpus" in host
            or host.get("route") != "native-windows" or host.get("os") != "windows"):
        return ["host: Qwen4 requires a reviewed single NVIDIA GPU on native Windows"]
    build, gpu, display = card
    problems = []
    if host["gpu_index"] != gpu or host.get("display_attached", False) is not display:
        problems.append("host: Qwen4 selected card index or display attachment differs from the reviewed lane")
    context = setup.get("context")
    if type(context) is not int or context not in row.contexts:
        contexts = ", ".join(map(str, row.contexts[:-1])) + f" or {row.contexts[-1]}"
        note = "" if row.slots else "; 1M requires a separately admitted released engine >= 0.1.75"
        problems.append(f"strata.setup_args.context: Qwen4 engine {row.engine_version} admits {contexts}{note}")
    parallel = setup.get("parallel") if row.slots else None
    if row.slots and (type(parallel) is not int or not 1 <= parallel <= 16):
        problems.append("strata.setup_args.parallel: this Qwen4 tuple requires an integer from 1 to 16")
    if setup != setup_args(build, gpu, context, parallel) or type(setup.get("gpu")) is not int:
        problems.append("strata.setup_args: not the reviewed .strata build, GPU, context, PLE, KV, MTP, Loop and effort")
    expected = {"tag": tag, "commit": row.commit, "repository": "https://github.com/Niko1221/Strata.git",
                "engine_version": row.engine_version, "engine_component": row.component, "artifacts": row.artifacts,
                "model_name": model_name(build), "undeclared_tool_calls": "call", "expected_engine_flags": stock_flags(context)}
    if set(strata) != expected.keys() | {"python_lock", "setup_args"}:
        problems.append("strata: unreviewed Qwen4 keys (no Flash-Next or hand-set engine options)")
    for key, want in expected.items():
        if strata.get(key) != want:
            problems.append(f"strata.{key}: not the reviewed Qwen4 pin")
    if data.get("model") != model_pin(build):
        problems.append("model: exactly the pinned build, PLE Q8_0, MTP and four tokenizer files required")
    _check_engine_component(problems, strata.get("engine_component"), strata, host, prefix=COMPONENT_ID)
    lock = strata.get("python_lock")
    _check_python_lock(problems, lock, data.get("status"))
    if row.slots and isinstance(lock, dict) and lock.get("path") not in row.python_locks:
        problems.append("strata.python_lock.path: not a reviewed lock for this Qwen4 tuple")
    return problems


def setup_argv(layout):
    s = layout.profile.data["strata"]["setup_args"]
    srv = layout.profile.data["server"]
    # Stock's Qwen4 setup ignores --parallel; install pins it in the finished config instead.
    return [str(layout.venv_python), "setup.py", *(word for k in setup_args(s["model"], s["gpu"], s["context"])
                                                  for word in ("--" + k, str(s[k]))),
            "--data-dir", str(layout.data), "--gguf-dir", str(layout.models_dir), "--feed", str(layout.engine_dir),
            "--port", str(srv["port"]), "--host", srv["listen_host"], "--yes", "--no-start"]


def engine_dir(layout):
    return layout.localappdata / "Strata/components/shapes/q4_lite/engine" / tuple_row(layout.profile.data).package_dir


def tokenizer_dir(layout):
    return layout.data / "packs" / layout.profile.data["strata"]["model_name"] / "tokenizer"


def check_component_selection(layout):
    # Stock's component reference resolves dynamically to the newest installed compatible version.
    directory = engine_dir(layout)
    if directory.parent.exists() and any(p != directory for p in directory.parent.iterdir() if p.is_dir()):
        raise IntegrityError("another q4_lite package could shadow this profile's verified engine")


def verify_inputs(layout, *, log):
    s = layout.profile.data["strata"]
    for row in layout.profile.data["model"]["files"]:
        verify_file(layout.model_file(row), row["bytes"], row["sha256"], source=row["sha256_source"], deep=True, log=log)
    for key in ("feed", "feed_sig"):
        row = s["artifacts"][key]
        verify_file(layout.engine_dir / row["file"], row["bytes"], row["sha256"], source=row["sha256_source"],
                    deep=True, log=log)
    check_component_selection(layout)
    # Stock reuses converted tokenizer output on only two existence checks, before reading the pinned sources.
    dest = tokenizer_dir(layout)
    if dest.exists():
        recorded = read_json(layout.install_record)["identity"]["files"] if layout.install_record.is_file() else {}
        if {p.name for p in dest.iterdir()} != TOKENIZER_OUTPUTS or any(
                not p.is_file() or recorded.get(p.relative_to(layout.root).as_posix(), {}).get("sha256") != sha256_file(p)
                for p in dest.iterdir()):
            raise IntegrityError("refusing unrecorded or changed converted Qwen4 tokenizer")


def config_args(layout):
    setup = layout.profile.data["strata"]["setup_args"]
    return ["--model", str(layout.models_dir / model_file(setup["model"])), "--ple-gguf", str(layout.models_dir / PLE),
            *stock_flags(setup["context"])]


def verify_generated(layout, cfg):
    s = layout.profile.data["strata"]
    args = config_args(layout)
    tok = tokenizer_dir(layout)
    expected = {"exe": "component:strata-q4-lite/strata-q4-lite", "args": args, "args_written": args,
                "cwd": str(layout.control_root), "tokenizer": str(tok), "model_name": s["model_name"],
                "arch": "qwen4exp_q4_lite", "log": str(layout.strata_config.with_suffix(".log")), "lib_dirs": [],
                "port": layout.profile.data["server"]["port"], "host": layout.profile.data["server"]["listen_host"],
                "drafting": "off", "effort": "high", "thinking": "on",
                "qwen4_mtp": str(layout.models_dir / MTP), "qwen4_mtp_mode": "auto", "gpu": s["setup_args"]["gpu"],
                "gpus_asked": True, "shape_title": "Qwen Qwen4-35B-A3B", "undeclared_tool_calls": "call"}
    if tuple_row(layout.profile.data).slots:
        expected.update(parallel=s["setup_args"]["parallel"], state_epoch=1)
    problems = [f"{key} differs from stock Qwen4 config" for key in sorted(expected.keys() | cfg.keys())
                if key not in cfg or key not in expected or type(cfg[key]) is not type(expected[key])
                or cfg[key] != expected[key]]
    if not tok.is_dir() or {p.name for p in tok.iterdir() if p.is_file()} != TOKENIZER_OUTPUTS:
        problems.append("Qwen4 converted tokenizer incomplete or unexpected")
    check_component_selection(layout)
    return problems


def start_evidence(layout, server, engine):
    """Exact, generation-bounded evidence. Never serialize the absolute argv, which contains private paths."""
    if "[strata] Qwen4-35B-A3B:" in server or "accepted and ignored" in engine or "SSD tier" in engine:
        raise ValueError("Qwen4: refused feature fallback, ignored flag, or SSD expert tier")
    lines = engine.splitlines()
    setup = layout.profile.data["strata"]["setup_args"]
    slots = tuple_row(layout.profile.data).slots
    if slots:
        parallel = setup["parallel"]
        if "[strata] parallel requests:" in server:
            raise ValueError("Qwen4: server reported a different parallel request count")
        if any(line.startswith(("strata-q4-lite: note: parallel ", "strata-q4-lite: note: MTP drafter off "))
               for line in lines):
            raise ValueError("Qwen4: refused slot cut or MTP drafter off")
        if any(re.match(r"q4lite tier: \d+ experts \(\d+\.\d %\) stay in the model file ", line) for line in lines):
            raise ValueError("Qwen4: refused drive expert tier")
    started = [line.split("engine started: ", 1)[1] for line in lines if "engine started: " in line]
    # Stock joins argv with spaces, not shell quoting. Compare the actual joined pins; don't split paths on spaces.
    argv = [str(engine_dir(layout) / PROGRAM), "--serve", *config_args(layout), "--mtp", str(layout.models_dir / MTP),
            "--spec", "2", "--vram-reserve", str(VRAM_RESERVE_MIB)]
    if slots and parallel > 1:
        argv += ["--parallel", str(parallel)]
    if started != [" ".join(argv)]:
        raise ValueError("Qwen4: expected one pinned standalone start with MTP spec 2 and the WDDM reserve")
    def one(prefix, pattern, *, optional=False):
        candidates = [line for line in lines if line.startswith(prefix)]
        if not candidates and optional:
            return None
        match = re.fullmatch(pattern, candidates[0]) if len(candidates) == 1 else None
        if not match:
            raise ValueError(f"Qwen4: expected one matching {prefix} line")
        return match
    tier = setup["model"]
    # Engine 0.1.74 prints its lowercase tier id (RTX 3090, 2026-12-05: `... tier balanced format strata_v1.2 ...`).
    one("model ", rf"model .+ tier {re.escape(tier.lower())} format \S+ geometry \S+, [1-9]\d* trunk tensors")
    ple = one("PLE table ", r"PLE table Q8_0: ([1-9]\d*) rows")
    one("MTP: weights ", r"MTP: weights [1-9]\d* MiB \(fp32\), experts \d+ MiB, scratch \+ KV \d+ MiB, load \d+\.\d s")
    placement = one("experts: ", r"experts: (\d+) in VRAM \(\d+\.\d{2} GiB\), (\d+) in pinned host memory "
                    r"\(\d+\.\d{2} GiB\), ranked by .+; card free before \d+\.\d{2} GiB(?: \(elastic\))?")
    vram, host = map(int, placement.groups())
    evidence = {"build": tier, "ple_rows": int(ple[1]), "mtp": True, "spec": 2, "vram_reserve_mib": VRAM_RESERVE_MIB,
                "placement": "hybrid" if host else "resident", "vram_experts": vram, "host_experts": host,
                "experts_line": placement[0]}
    if slots:
        mixers = one("q4lite: mixers state arena ", r"q4lite: mixers state arena (\d+\.\d) MiB for (\d+) slot\(s\)")
        if int(mixers[2]) != parallel:
            raise ValueError("Qwen4: mixers slot count differs from setup_args.parallel")
        suffix = "slots" if parallel > 1 else "slot"
        reserve = one("strata-q4-lite: note: VRAM reserve ",
                      rf"strata-q4-lite: note: VRAM reserve {VRAM_RESERVE_MIB} -> (\d+) MiB for the MTP drafter "
                      rf"\(prefill chunk \d+, context {setup['context']}, {parallel} {suffix}\)", optional=True)
        # 0.1.75.1 q4_main.cpp:516-529: the PLE table is locked (or mapped) in RAM when it fits the RAM budget left
        # after the pinned experts, else its rows are read from the drive. Record the mode; the lock-failure line
        # carries an OS error text, so only its mode is kept.
        ple_modes = {"PLE table: locked in RAM ": "locked", "PLE table: mapped in RAM ": "mapped",
                     "PLE table: stays on the drive ": "drive", "PLE table: the lock in RAM failed ": "drive-lock-failed"}
        ple_lines = [(mode, line) for line in lines for prefix, mode in ple_modes.items() if line.startswith(prefix)]
        if len(ple_lines) > 1:
            raise ValueError("Qwen4: expected at most one PLE placement line")
        ple_mode, ple_line = ple_lines[0] if ple_lines else (None, None)
        usage_prefix = "q4lite tier: the placement starts from the usage profile "
        usage = one(usage_prefix, usage_prefix + r".+ \((\d+) tokens\)", optional=True)
        growth = r"q4lite elastic: KV grows to \d+ cells \(\d+ chunks from free card memory, \d+ taken from the experts\)"
        evidence.update(parallel=parallel, mixers_state_mib=float(mixers[1]),
                        vram_reserve_mib=int(reserve[1]) if reserve else VRAM_RESERVE_MIB,
                        ple_placement=ple_mode, ple_ram_line=None if ple_mode == "drive-lock-failed" else ple_line,
                        # Stock's start plan notes (prefill chunk cuts, the MTP reserve): numbers only, no paths.
                        engine_notes=[line for line in lines if line.startswith("strata-q4-lite: note: ")],
                        usage_profile_line=f"{usage_prefix}<path> ({usage[1]} tokens)" if usage else None,
                        kv_growth_lines=[line for line in lines if re.fullmatch(growth, line)])
    return evidence
