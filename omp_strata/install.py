"""Transparent pinned materialization of stock Strata into the integration root.

Stock `setup.py` is executed unmodified, but only after every input it would fetch from a mutable location is
already present and verified locally:

* engine: `--prebuilt <root>/downloads/strata/<tag>` (a local folder holding the hash-verified release asset); a
  component release's engine tarball is instead verified and staged into the native `engine/` folder first
  (`engine_component.py`), so setup's "ready-made engine already installed" path reuses it;
* model:  `--gguf-dir <root>/models/<variant>-<quant>` (revision-pinned, hash-verified shards);
* llama.cpp (before v0.2.16 only): the hash-verified archive staged where `setup.get_llama_cpp()` looks, then extracted by stock code;
* MTP draft layer: stock `tools/mtp_fetch.py` with its `REPO` constant pointed at a pinned revision instead of
  `main`, then stock `mtp_pack.py`/`mtp_rt.py` with setup.py's exact argv, so setup.py skips its own fetch;
* Python packages: a hash-locked wheel set installed before setup.py, whose unpinned `pip install` then finds
  every requirement already satisfied;
* per-user settings: APPDATA / XDG_CONFIG_HOME point into the root, so `%APPDATA%\\Strata` is never touched.

Nothing here starts a server; `--no-start` is always passed.
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Mapping

from . import dflash2, dsv41, engine_component, nvfp4, qwen4, qwen4_gguf
from . import fetch as fetch_mod
from .common import IntegrityError, atomic_write_bytes, atomic_write_json, canonical_json, engine_labels, flag_pairs, \
    read_json, release_version, sha256_bytes, sha256_file, utc_now, verify_file
from .layout import Layout, host_platform, stock_relpath
from .profile import BUDGET_MODELS, engine_env_union, start_path_sources

Log = Callable[[str], None]
SECRET_ENV_MARKERS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL")
# The top-level keys every pinned setup.py (v0.1.27 through v0.1.36, including Unsloth Q4) writes. Any other key is a
# server option that changes serving - Strata-side agents, sampling, output fitting, GPU sharing, the AMD backend,
# and since v0.1.32 CORS, a request monitor, lazy loading and model aliases - so a release that starts writing one
# fails verification until the key is reviewed.
GENERATED_CONFIG_KEYS = frozenset({"args", "cwd", "exe", "gpu", "gpus_asked", "host", "lib_dirs", "log", "model_name",
                                   "port", "tokenizer"})
# Stock finds the PLE table from shard 1 for both the three- and four-shard Unsloth files.
PLE_IN_GGUF_MODELS = BUDGET_MODELS


def generated_config_keys(setup_args: dict, *, args_written: bool = False,
                          setup_env: bool = False) -> frozenset[str]:
    """Exact stock setup keys for the profile, including only its explicit opt-ins. `args_written`: stock setup
    v0.2.x records its own args there (strata_control/user_args.stamp)."""
    keys = GENERATED_CONFIG_KEYS | ({"args_written"} if args_written else set())
    if setup_env:
        keys = keys | {"env"}
    if "gpus" in setup_args:
        keys = keys | {"layer_split"}
    if "gpu_roles" in setup_args:
        keys = keys | {"gpu_roles", "gpu_order"}
    if "parallel" in setup_args:
        keys = keys | {"parallel"}
    return keys


class InstallError(RuntimeError):
    pass


def repo_root(layout: Layout) -> Path:
    return layout.profile.path.resolve().parent.parent


def run(cmd: list[str], *, log: Log, cwd: Path | None = None, env: dict[str, str] | None = None,
        timeout: float | None = None, capture: bool = False) -> subprocess.CompletedProcess:
    """argv-only subprocess (never a shell string); stdin closed; the argv is logged, the environment is not."""
    log("$ " + " ".join(str(c) for c in cmd))
    proc = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, stdin=subprocess.DEVNULL, timeout=timeout,
                          capture_output=capture, text=capture, encoding="utf-8" if capture else None,
                          errors="replace" if capture else None)
    if proc.returncode != 0:
        tail = ((proc.stdout or "")[-2000:] + (proc.stderr or "")[-2000:]) if capture else ""
        raise InstallError(f"command failed ({proc.returncode}): {cmd[0]} {cmd[1] if len(cmd) > 1 else ''}\n{tail}")
    return proc


def scrubbed_env(environ: Mapping[str, str]) -> dict[str, str]:
    """The caller's environment minus secrets, every STRATA_* knob and the CUDA device selectors (setup and tools)."""
    return {k: v for k, v in environ.items() if not any(m in k.upper() for m in SECRET_ENV_MARKERS)
            and not k.upper().startswith(("STRATA_", "DS4_")) and k.upper() not in ("CUDA_VISIBLE_DEVICES", "CUDA_DEVICE_ORDER")}


def stock_state_env(layout: Layout) -> dict[str, str]:
    if layout.terminal_layout and os.name != "nt":
        return {"XDG_STATE_HOME": str(layout.localappdata / "state"), "XDG_CACHE_HOME": str(layout.localappdata / "cache")}
    return {}


def build_env(layout: Layout, extra: dict[str, str] | None = None) -> dict[str, str]:
    """The environment for stock setup/tools: the caller's minus secrets, per-user config redirected into the root."""
    env = scrubbed_env(os.environ)
    layout.appdata.mkdir(parents=True, exist_ok=True)
    env["APPDATA"] = str(layout.appdata)
    env["XDG_CONFIG_HOME"] = str(layout.appdata)
    env.update(stock_state_env(layout))
    env["PYTHONUTF8"] = "1"
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env.pop("PYTHONPATH", None)
    env.pop("PIP_INDEX_URL", None)
    env.pop("PIP_EXTRA_INDEX_URL", None)
    if extra:
        env.update(extra)
    if layout.profile.pins_runtime_dir:
        layout.strata_runtime.mkdir(parents=True, exist_ok=True)
        layout.localappdata.mkdir(parents=True, exist_ok=True)
        env["STRATA_RUNTIME_DIR"] = str(layout.strata_runtime.resolve())
        # serve/lifeline -> procs writes beside runtime through paths.state_base, not runtime_dir.
        env["LOCALAPPDATA"] = str(layout.localappdata.resolve())
    return env


# ------------------------------------------------------------------------------------------------ source
def checkout_strata(layout: Layout, *, log: Log) -> str:
    s = layout.profile.data["strata"]
    dest = layout.strata
    commit = s["commit"]
    git = ["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "-c", "advice.detachedHead=false"]
    if not (dest / ".git").is_dir():
        if dest.exists() and any(dest.iterdir()):
            raise InstallError(f"{dest} exists but is not a git checkout; refusing to overwrite it")
        dest.mkdir(parents=True, exist_ok=True)
        run([*git, "init", "-q", str(dest)], log=log)
        run([*git, "-C", str(dest), "config", "core.autocrlf", "false"], log=log)
        run([*git, "-C", str(dest), "fetch", "-q", "--depth", "1", s["repository"], commit], log=log, timeout=900)
        run([*git, "-C", str(dest), "checkout", "-q", "--detach", "FETCH_HEAD"], log=log)
    head = run(["git", "-C", str(dest), "rev-parse", "HEAD"], log=log, capture=True).stdout.strip()
    if head != commit:
        raise InstallError(f"Strata checkout is at {head}, the profile pins {commit}")
    dirty = run(["git", "-C", str(dest), "status", "--porcelain", "--untracked-files=no"], log=log,
                capture=True).stdout.strip()
    if dirty:
        raise InstallError(f"tracked Strata sources differ from {commit[:12]}:\n{dirty[:2000]}")
    check_stock_layout(layout)
    return head


def check_stock_layout(layout: Layout) -> None:
    flat_setup = layout.strata / "setup.py"
    terminal_setup = layout.strata / "terminal/setup.py"
    if layout.terminal_layout:
        if not terminal_setup.is_file() or flat_setup.exists() or not (layout.strata / "engine/CMakeLists.txt").is_file():
            raise InstallError("expected terminal/setup.py and engine/CMakeLists.txt, with no flat setup.py")
    elif not flat_setup.is_file() or terminal_setup.exists():
        raise InstallError("expected flat setup.py, with no terminal/setup.py")


def setup_constants(layout: Layout) -> dict[str, object]:
    """PY_PACKAGES / CUDA_WHEELS / MIN_ENGINE / LLAMA_CPP_COMMIT read (not executed) from the pinned setup.py."""
    tree = ast.parse((layout.control_root / "setup.py").read_text(encoding="utf-8"))
    out: dict[str, object] = {}
    required = {"PY_PACKAGES", "CUDA_WHEELS", "MIN_ENGINE"}
    if not layout.terminal_layout:
        required.add("LLAMA_CPP_COMMIT")
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in required:
                out[name] = ast.literal_eval(node.value)
    missing = required - out.keys()
    if missing:
        raise InstallError(f"pinned setup.py no longer defines {sorted(missing)}")
    return out


# ------------------------------------------------------------------------------------------------ python
def host_python() -> list[str]:
    """What stock START-HERE.bat would pick first on Windows (the py launcher, Python 3); python3 elsewhere."""
    return ["py", "-3"] if host_platform() == "windows-x64" else [sys.executable]


def ensure_venv(layout: Layout, *, log: Log) -> str:
    py = layout.venv_python
    if not py.exists():
        run([*host_python(), "-m", "venv", str(layout.control_root / ".venv")], log=log, timeout=600)
    version = run([str(py), "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])"], log=log,
                  capture=True).stdout.strip()
    return version


def python_lock_path(layout: Layout) -> Path:
    lock = layout.profile.data["strata"]["python_lock"]
    return repo_root(layout) / lock["path"]


def lock_python(layout: Layout, out: Path, *, log: Log) -> Path:
    """Maintainer step on the target host: resolve stock setup.py's packages once and freeze exact wheels. A pinned
    setup.py that ships requirements.txt (#214, Strata v0.1.31+) installs exactly those pins, so the lock resolves that
    file; an older one installs its unpinned PY_PACKAGES."""
    consts = setup_constants(layout)
    ensure_venv(layout, log=log)
    wheels = layout.wheels / "resolve"
    if wheels.exists():
        shutil.rmtree(wheels)
    wheels.mkdir(parents=True)
    pinned = layout.control_root / "requirements.txt"
    use_requirements = pinned.is_file()
    if layout.terminal_layout and not use_requirements:
        raise InstallError("pinned checkout lacks terminal/requirements.txt")
    packages = ["-r", str(pinned)] if use_requirements else [*consts["PY_PACKAGES"]]  # type: ignore[misc]
    monitor = layout.control_root / "requirements-monitor.txt"
    if layout.terminal_layout:
        packages += ["-r", str(monitor)]
    reqs = [*packages, *consts["CUDA_WHEELS"]]  # type: ignore[misc]
    run([str(layout.venv_python), "-m", "pip", "download", "--only-binary=:all:", "--dest", str(wheels), *reqs],
        log=log, env=build_env(layout), timeout=3600)
    shown = ["-r", "requirements.txt"] if use_requirements else packages      # no host path in a committed lock
    if layout.terminal_layout:
        shown += ["-r", monitor.name]
    lines = ["# Hash-locked wheels for stock Strata setup.py's packages + CUDA_WHEELS.",
             f"# Resolved {utc_now()} with `omp_strata.py lock-python` for this interpreter/platform only.",
             f"# Requested: {' '.join([*shown, *consts['CUDA_WHEELS']])}"]  # type: ignore[misc]
    for whl in sorted(wheels.glob("*.whl")):
        name, version = whl.name.split("-")[:2]
        lines.append(f"{name.replace('_', '-').lower()}=={version} --hash=sha256:{sha256_file(whl)}")
    atomic_write_bytes(out, ("\n".join(lines) + "\n").encode("utf-8"))
    return out


def install_python(layout: Layout, *, log: Log) -> dict[str, str]:
    lock = python_lock_path(layout)
    pin = layout.profile.data["strata"]["python_lock"]
    if not lock.is_file():
        raise InstallError(f"missing Python lock {pin['path']}; run lock-python on the target host first")
    if sha256_file(lock) != pin["sha256"]:
        raise IntegrityError(f"{pin['path']} does not match the profile's python_lock.sha256")
    version = ensure_venv(layout, log=log)
    if not version.startswith(pin["python"] + ".") and version != pin["python"]:
        raise InstallError(f"venv Python {version} does not match the lock's Python {pin['python']}")
    wheels = layout.wheels / "locked"
    wheels.mkdir(parents=True, exist_ok=True)
    env = build_env(layout)
    run([str(layout.venv_python), "-m", "pip", "download", "--require-hashes", "--only-binary=:all:", "--no-deps",
         "--dest", str(wheels), "-r", str(lock)], log=log, env=env, timeout=3600)
    run([str(layout.venv_python), "-m", "pip", "install", "--require-hashes", "--no-index", "--no-deps",
         "--find-links", str(wheels), "-r", str(lock)], log=log, env=env, timeout=3600)
    freeze = run([str(layout.venv_python), "-m", "pip", "freeze", "--all"], log=log, env=env,
                 capture=True).stdout
    return {"python": version, "lock_sha256": pin["sha256"], "pip_freeze_sha256": sha256_bytes(freeze.encode())}


def dev_python(layout: Layout, *, log: Log) -> Path:
    """Host-free tests only: the pinned source's Python env - setup.py's PY_PACKAGES at the lock's versions, in the
    lock's Python, without the CUDA wheels (GPU hosts only). The lock hashes win_amd64 wheels, so versions are pinned
    here but hashes are not checked; the qualified path stays install_python()."""
    pin = layout.profile.data["strata"]["python_lock"]
    consts = setup_constants(layout)
    packages, wheels = consts["PY_PACKAGES"], consts["CUDA_WHEELS"]
    if not (isinstance(packages, list) and isinstance(wheels, list)):
        raise InstallError("pinned setup.py PY_PACKAGES / CUDA_WHEELS are not lists")
    cuda = {str(wheel).split("==")[0] for wheel in wheels}
    pins = [line.split()[0] for line in python_lock_path(layout).read_text(encoding="utf-8").splitlines()
            if "==" in line and not line.startswith("#")]
    py = layout.dev_python
    venv = py.parent.parent
    if not py.exists():
        if host_platform() == "windows-x64":
            exe = ["py", f"-{pin['python']}"]
        else:
            found = shutil.which(f"python{pin['python']}")
            if found is None:
                raise InstallError(f"Python {pin['python']} (the lock's interpreter) is not on PATH")
            exe = [found]
        run([*exe, "-m", "venv", str(venv)], log=log, timeout=600)
    version = run([str(py), "-c", "import sys; print('%d.%d' % sys.version_info[:2])"], log=log,
                  capture=True).stdout.strip()
    if version != pin["python"]:
        raise InstallError(f"{venv} is Python {version}, the lock's is {pin['python']}; delete it to recreate it")
    constraints = venv / "lock-constraints.txt"
    atomic_write_bytes(constraints, "".join(p + "\n" for p in pins if p.split("==")[0] not in cuda).encode("utf-8"))
    run([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check", "-c", str(constraints),
         *map(str, packages)], log=log, env=build_env(layout), timeout=1800)
    return py


# ------------------------------------------------------------------------------------------------ llama.cpp
def stage_llama(layout: Layout, *, log: Log) -> None:
    consts = setup_constants(layout)
    art = layout.profile.data["strata"]["artifacts"]["llama_cpp_archive"]
    if str(consts["LLAMA_CPP_COMMIT"]) not in art["url"]:
        raise InstallError("the pinned llama.cpp archive is not the commit stock setup.py expects")
    extracted = layout.strata / "third_party" / "llama.cpp"
    if not ((extracted / "ggml" / "CMakeLists.txt").exists() and (extracted / "gguf-py").is_dir()):
        verify_file(layout.llama_archive, art["bytes"], art["sha256"], source=art["sha256_source"], log=log)
        target = layout.strata / "third_party" / f"llama.cpp-{str(consts['LLAMA_CPP_COMMIT'])[:7]}.zip"
        shutil.copyfile(layout.llama_archive, target)
        verify_file(target, art["bytes"], art["sha256"], source="copy of the verified archive", deep=True, log=log)
        target.with_name(target.name + ".done").write_text("omp-strata staged a verified archive", encoding="utf-8")
        _run_stock_snippet(layout, "import setup; print(setup.get_llama_cpp())", log=log, timeout=900)
    if not (extracted / "gguf-py").is_dir():
        raise InstallError("stock get_llama_cpp() did not produce third_party/llama.cpp/gguf-py")


# ------------------------------------------------------------------------------------------------ MTP layer
# Stock pinned() applies its SHA256 table only while REPO == PINNED, both derived from an ambient HF_ENDPOINT; setting
# both to the revision-pinned URL keeps stock's per-tensor checks whatever the environment says.
MTP_FETCH_PINNED = """
import sys
sys.path.insert(0, sys.argv[1])
import mtp_fetch
mtp_fetch.REPO = mtp_fetch.PINNED = sys.argv[2]
sys.argv = ["mtp_fetch.py", "fetch", "--out", sys.argv[3]]
mtp_fetch.main()
"""


def mtp_manifest_sha256(mtp_dir: Path) -> str:
    rows = read_json(mtp_dir / "mtp-manifest.json")
    return sha256_bytes(canonical_json(sorted((r["name"], r["bytes"], r["sha256"]) for r in rows)))


def mtp_pinned(layout: Layout, *, log: Log) -> str:
    src = layout.profile.data["model"]["mtp_source"]
    mtp = layout.data / "mtp"
    rt = mtp / "rt"
    env = build_env(layout, None if layout.terminal_layout else {
        "STRATA_GGUF_PY": str(layout.strata / "third_party" / "llama.cpp" / "gguf-py")})
    tools = layout.control_root / "tools"
    if not (rt / "experts.bin").exists():
        mtp.mkdir(parents=True, exist_ok=True)
        repo = f"https://huggingface.co/{src['repository']}/resolve/{src['revision']}/"
        _run_stock_snippet(layout, MTP_FETCH_PINNED, str(tools), repo, str(mtp), env=env, log=log,
                           timeout=6 * 3600, inherit_flat_cwd=True)
        digest = mtp_manifest_sha256(mtp)
        want = src.get("tensor_manifest_sha256")
        if want and digest != want:
            raise IntegrityError(f"MTP tensors {digest} differ from the pinned {want}")
        # setup.py step 6, verbatim argv
        run([str(layout.venv_python), str(tools / "mtp_pack.py"), "--src", str(mtp), "--experts", "q2_0",
             "--out", str(mtp / "mtp-q2_0.gguf")], cwd=layout.control_root if layout.terminal_layout else None, env=env, log=log, timeout=3600)
        run([str(layout.venv_python), str(tools / "mtp_rt.py"), "--gguf", str(mtp / "mtp-q2_0.gguf"),
             "--out", str(rt)], cwd=layout.control_root if layout.terminal_layout else None, env=env, log=log, timeout=3600)
    digest = mtp_manifest_sha256(mtp)
    want = src.get("tensor_manifest_sha256")
    if want and digest != want:
        raise IntegrityError(f"MTP tensors {digest} differ from the pinned {want}")
    return digest


# ------------------------------------------------------------------------------------------------ setup.py
def sibling_installs(layout: Layout, *, log: Log = print) -> list[Path]:
    """What stock setup.py's other_installs() would scan and possibly move files out of: must be empty."""
    if layout.terminal_layout:
        # Use stock's settings location and trash/nesting rules; refuse foreign settings entries even
        # when their setup.py has disappeared (they still record another installation).
        result = _run_stock_snippet(layout, "import json, setup; s = setup.load_settings(); "
                                    "print(json.dumps(list(map(str, setup.other_installs(s))) + s.get('installs', [])))",
                                    log=log, capture=True, timeout=60)
        home = layout.control_root.resolve()
        return list(dict.fromkeys(path for value in json.loads(result.stdout) if (path := Path(value).resolve()) != home))
    found = []
    root = layout.strata.resolve()
    for base in dict.fromkeys((root.parent, root.parent.parent)):
        if not base.is_dir():
            continue
        for d in base.iterdir():
            if d.is_dir() and d.name.lower().startswith("strata") and d.resolve() != root:
                found.append(d)
    settings = layout.appdata / "Strata" / "settings.json"
    if host_platform() != "windows-x64":
        settings = layout.appdata / "strata" / "settings.json"
    if settings.is_file():
        for p in read_json(settings).get("installs", []):
            if Path(p).resolve() != root:
                found.append(Path(p))
    return found


def setup_argv(layout: Layout) -> list[str]:
    if qwen4.is_pinned(layout.profile.data):
        return qwen4.setup_argv(layout)
    if dsv41.is_pinned(layout.profile.data):
        return dsv41.setup_argv(layout)
    s = layout.profile.data["strata"]["setup_args"]
    srv = layout.profile.data["server"]
    # Budget models use setup's automatic host/KV-derived budget, checked against the plan afterwards.
    # The unsloth family also selects stock iq_pack.py --compat-bf16; never prebuild a different pack here.
    # `--parallel N` is stock setup's own opt-in: it writes the config's "parallel" batch slots.
    return [str(layout.venv_python), "setup.py",
            "--family", s["family"], "--model", s["model"], "--context", str(s["context"]), "--kv", s["kv"],
            "--vision", s["vision"], "--experimental-speed-projection", s["experimental_speed_projection"],
            "--low-ram", s["low_ram"],
            *(["--gpu-roles", ",".join(f"{i}={role}" for i, role in s["gpu_roles"].items()),
               "--layer-split", s["layer_split"]] if "gpu_roles" in s
              else ["--gpus", ",".join(map(str, s["gpus"])), "--layer-split", s["layer_split"]] if "gpus" in s
              else ["--gpu", str(s["gpu"])]),
            "--data-dir", str(layout.data),
            "--models-dir" if nvfp4.is_local(layout.profile.data["model"]) else "--gguf-dir", str(layout.models_dir),
            "--prebuilt", str(layout.engine_dir), "--port", str(srv["port"]), "--host", srv["listen_host"],
            *(["--parallel", str(s["parallel"])] if s.get("parallel") else []),
            *(["--kv-streaming", "off"] if s.get("kv_streaming") == "off" else []),
            "--yes", "--no-start"]


def stage_engine(layout: Layout, *, log: Log) -> None:
    """A component profile's engine tarball, verified file by file, in the native engine folder before setup runs.
    Stock setup then takes its installed-engine path; refused here when that path would not apply, so setup never
    falls through to a download or a compile."""
    s = layout.profile.data["strata"]
    pin = s.get("engine_component")
    if pin is None:
        return
    if qwen4.is_pinned(layout.profile.data):
        directory = qwen4.engine_dir(layout)
        engine_component.stage(layout.engine_archive, directory, s["artifacts"]["engine_archive"], pin,
                               engine_version=s["engine_version"], format=engine_component.Q4LITE_FORMAT)
        log(f"staged Qwen4 component {pin['build_id']} in {directory}")
        return
    build = engine_component.stage(layout.engine_archive, layout.control_root / "engine", s["artifacts"]["engine_archive"],
                                   pin, engine_version=s["engine_version"])
    minimum = tuple(setup_constants(layout)["MIN_ENGINE"])  # type: ignore[arg-type]
    version = release_version(build["version"])
    if version is None or version < minimum:
        raise InstallError(f"engine {build['version']} is older than the pinned setup.py's MIN_ENGINE {minimum}")
    log(f"staged engine component {build['version']} ({pin['build_id']}) in {layout.control_root / 'engine'}")


def run_setup(layout: Layout, *, log: Log) -> None:
    if layout.terminal_layout:
        if not qwen4.is_pinned(layout.profile.data) and not (layout.data / "mtp/rt/experts.bin").is_file():
            raise InstallError("missing packed MTP layer; refusing stock drafter acquisition")
        dirty = run(["git", "-C", str(layout.strata), "status", "--porcelain", "--untracked-files=all", "--", "engine"],
                    log=log, capture=True).stdout.strip()
        if dirty:
            raise InstallError("refusing stock layout migration with changes under checkout engine/")
    others = sibling_installs(layout, log=log)
    if others:
        raise InstallError("stock setup.py would adopt/move files of other Strata folders: "
                           + ", ".join(p.name for p in others))
    # Stock's first pip_install needs to stamp even already-installed wheels. Permit that setup step,
    # but never index resolution: install_python has installed the hash-locked packages already.
    extra = {"PIP_NO_INDEX": "1"} if ("engine_component" in layout.profile.data["strata"]
                                    or dsv41.is_pinned(layout.profile.data)) else None
    run(setup_argv(layout), cwd=layout.control_root, env=build_env(layout, extra), log=log, timeout=6 * 3600)


# The end of stock setup.py's calibrate_config() without its measurement: the profile's pinned settings applied by
# stock calibrate.apply (each calibrated flag reset, then the kept value appended) and written by stock write_config.
# Only args changes: stock write_config preserves the ordered gpu list, layer_split and optional parallel key. A v0.2.x
# config records setup's own args as "args_written"; like stock's own writers, the step stamps its change there
# (strata_control/user_args.stamp) so it is not read as a hand edit.
STAMP_WRITTEN_ARGS = """
if "args_written" in cfg:
    from strata_control import user_args
    user_args.stamp(cfg)
"""
APPLY_CALIBRATION = """
import json, sys
from pathlib import Path
sys.path.insert(0, "tools")
import calibrate, setup
path = Path(sys.argv[1])
cfg = json.loads(path.read_text(encoding="utf-8-sig"))
cfg["args"] = calibrate.apply(cfg["args"], json.loads(sys.argv[2]))
""" + STAMP_WRITTEN_ARGS + """
setup.write_config(path, cfg)
"""


def _run_stock_snippet(layout, snippet, *argv, log, env=None, timeout=600, capture=False, runner=None,
                       inherit_flat_cwd=False):
    cwd = None if inherit_flat_cwd and not layout.terminal_layout else layout.control_root
    return (runner or run)([str(layout.venv_python), "-c", snippet, *argv], cwd=cwd,
                           env=env if env is not None else build_env(layout), log=log, timeout=timeout, **({"capture": True} if capture else {}))


def apply_calibration(layout: Layout, *, log: Log) -> None:
    cal = layout.profile.data["strata"].get("calibration")
    if cal is not None:
        _run_stock_snippet(layout, APPLY_CALIBRATION, str(layout.strata_config), json.dumps(cal["settings"]), log=log)


# Stock setup prints its host recommendations (bench_tips) as engine flags to put in the config's args. The profile pins
# the ones it takes; this step adds them (a value replaces stock's own, e.g. --prefill auto) and writes the config with
# stock write_config. Pipeline windows and PLE direct reads use the same value-replacing step; None appends a
# valueless batch-MTP, stage-weight-trim or KV-growth pin without duplicating it.
APPLY_PINNED_FLAGS = """
import json, sys
from pathlib import Path
import setup
path = Path(sys.argv[1])
cfg = json.loads(path.read_text(encoding="utf-8-sig"))
args = cfg["args"]
for flag, value in json.loads(sys.argv[2]).items():
    if value is None:
        if flag not in args:
            args.append(flag)
    elif flag in args[:-1]:
        args[args.index(flag) + 1] = value
    else:
        args += [flag, value]
""" + STAMP_WRITTEN_ARGS + """
setup.write_config(path, cfg)
"""


def apply_stock_tips(layout: Layout, *, log: Log) -> None:
    tips = layout.profile.data["strata"].get("stock_tips")
    if tips:
        _run_stock_snippet(layout, APPLY_PINNED_FLAGS, str(layout.strata_config), json.dumps(tips), log=log)


def apply_pipeline_windows(layout: Layout, *, log: Log) -> None:
    windows = layout.profile.data["strata"].get("pipeline_windows")
    if windows is not None:
        _run_stock_snippet(layout, APPLY_PINNED_FLAGS, str(layout.strata_config), json.dumps({"--pipeline-windows": str(windows)}), log=log)


def apply_ple_io(layout: Layout, *, log: Log) -> None:
    mode = layout.profile.data["strata"].get("ple_io")
    if mode is not None:
        _run_stock_snippet(layout, APPLY_PINNED_FLAGS, str(layout.strata_config), json.dumps({"--ple-io": mode}), log=log)


def apply_batch_mtp(layout: Layout, *, log: Log) -> None:
    if "batch_mtp" in layout.profile.data["strata"]:
        _run_stock_snippet(layout, APPLY_PINNED_FLAGS, str(layout.strata_config), json.dumps({"--batch-mtp": None}), log=log)


def apply_trim_stage_weights(layout: Layout, *, log: Log) -> None:
    if "trim_stage_weights" in layout.profile.data["strata"]:
        _run_stock_snippet(layout, APPLY_PINNED_FLAGS, str(layout.strata_config), json.dumps({"--trim-stage-weights": None}), log=log)


def apply_kv_grow(layout: Layout, *, log: Log) -> None:
    if "kv_grow" in layout.profile.data["strata"]:
        _run_stock_snippet(layout, APPLY_PINNED_FLAGS, str(layout.strata_config), json.dumps({"--kv-grow": None}), log=log)


# Env changes no args: preserve setup's stamp and merge only the pinned stock env and reviewed groups.
APPLY_ENGINE_ENV = """
import json, sys
from pathlib import Path
import setup
path = Path(sys.argv[1])
cfg = json.loads(path.read_text(encoding="utf-8-sig"))
pin = json.loads(sys.argv[2])
stock = json.loads(sys.argv[3])
if any(k in stock and stock[k] != v for k, v in pin.items()):
    raise SystemExit("setup_env and engine_env conflict on the same key")
union = stock | pin
# A reinstall reruns stock setup, whose carry_over keeps the env entries setup does not own from the previous config
# (part of this pin: setup owns STRATA_GDN_CONVL2 through its gfx1103 table). Only that leftover may be replaced.
old = cfg.get("env")
if (old is not None and not (isinstance(old, dict) and all(union.get(k) == v for k, v in old.items()))
        or any(not isinstance(old, dict) or old.get(k) != v for k, v in stock.items())):
    raise SystemExit("stock config env differs from the pinned setup_env and engine_env union")
cfg["env"] = union
setup.write_config(path, cfg)
"""


def apply_engine_env(layout: Layout, *, log: Log) -> None:
    env = layout.profile.data["strata"].get("engine_env")
    if env is not None:
        stock = layout.profile.data["strata"].get("setup_env", {})
        _run_stock_snippet(layout, APPLY_ENGINE_ENV, str(layout.strata_config), json.dumps(env), json.dumps(stock), log=log)


# Config-only choices: preserve setup's args_written stamp and refuse foreign carryover before writing either key.
APPLY_DRAFTING = """
import json, sys
from pathlib import Path
import setup
path = Path(sys.argv[1])
cfg = json.loads(path.read_text(encoding="utf-8-sig"))
pin = sys.argv[2]
if "drafting" in cfg and cfg["drafting"] != pin:
    raise SystemExit("stock config already has a different drafting choice")
cfg["drafting"] = pin
setup.write_config(path, cfg)
"""


APPLY_SERVER_CHOICES = """
import json, sys
from pathlib import Path
import setup
path = Path(sys.argv[1])
cfg = json.loads(path.read_text(encoding="utf-8-sig"))
pins = json.loads(sys.argv[2])
for key, value in pins.items():
    if key in cfg and cfg[key] != value:
        raise SystemExit(f"stock config already has a different {key} choice")
cfg.update(pins)
setup.write_config(path, cfg)
"""


def apply_server_choices(layout: Layout, *, log: Log) -> None:
    profile = layout.profile.data
    strata = profile["strata"]
    pins = {key: strata[key] for key in ("drafting", "undeclared_tool_calls") if key in strata}
    if qwen4.is_pinned(profile) and qwen4.tuple_row(profile).slots:
        pins["parallel"] = strata["setup_args"]["parallel"]
    if pins == {"drafting": "dflash2"}:
        _run_stock_snippet(layout, APPLY_DRAFTING, str(layout.strata_config), pins["drafting"], log=log)
    elif pins:
        _run_stock_snippet(layout, APPLY_SERVER_CHOICES, str(layout.strata_config), json.dumps(pins), log=log)


def apply_drafting_args(layout: Layout, *, log: Log) -> None:
    pin = dflash2.drafting_user_args(layout.profile.data)
    if pin is not None:
        _run_stock_snippet(layout, dsv41.APPLY_USER_ARGS, str(layout.strata_config), json.dumps(pin), log=log)


def check_setup_stamp(layout: Layout) -> None:
    """Right after a v0.2.x setup: only pinned user options, and setup's recorded args are its args. Checked before
    the pinned steps restamp, so a carried override can never hide behind a later stamp."""
    p = layout.profile.data
    deepseek = dsv41.is_pinned(p)
    if "engine_component" not in p["strata"] and not deepseek:
        return
    cfg = json.loads(layout.strata_config.read_text(encoding="utf-8-sig"))
    if deepseek:
        expected = dsv41.USER_ARGS
    elif qwen4.is_gguf(p):
        expected = p["strata"].get("user_args")  # the lane's config builder stamps the profile's own (qwen4_gguf)
    else:
        expected = dflash2.drafting_user_args(p)
    carried = "user_args" in cfg and (expected is None or cfg["user_args"] != expected)
    if carried or cfg.get("args_written") != cfg.get("args"):
        raise InstallError("stock setup carried user options into the config (user_args, or args_written != args)")



# ------------------------------------------------------------------------------------------------ verification
def setup_generated_args(args: list, pin: list[str] | None) -> list:
    """The engine options of "args" other than the pinned user options. A setup re-run over an installed root merges
    the earlier user_args into "args" (stock setup.py carry_user_args: user_args.merge, then stamp), and the pinned
    steps after setup append their own flags behind them; every start merges user_args the same way. A pinned option
    may therefore sit in "args" once, with exactly its pinned value; any other occurrence stays for the checks."""
    out = list(args)
    for flag, value in zip((pin or [])[0::2], (pin or [])[1::2]):
        at = [i for i, arg in enumerate(out) if arg == flag]
        if len(at) == 1 and out[at[0] + 1:at[0] + 2] == [value]:
            del out[at[0]:at[0] + 2]
    return out


def verify_generated(layout: Layout) -> dict:
    """The config stock setup.py wrote must be exactly the profile's choices, pointing only inside the root."""
    p = layout.profile.data
    cfg_path = layout.strata_config
    if not cfg_path.is_file():
        raise InstallError(f"setup.py did not write {cfg_path.name}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    if qwen4.is_pinned(p):
        problems = (qwen4_gguf if qwen4.is_gguf(p) else qwen4).verify_generated(layout, cfg)
        if problems:
            raise InstallError("generated Qwen4 config rejected:\n  " + "\n  ".join(problems))
        return cfg
    if dsv41.is_pinned(p):
        problems = dsv41.verify_generated(layout, cfg)
        if problems:
            raise InstallError("generated DeepSeek config rejected:\n  " + "\n  ".join(problems))
        return cfg
    problems = []
    args = cfg.get("args", [])
    generated = setup_generated_args(args, dflash2.drafting_user_args(p))
    pairs = flag_pairs(generated)
    want = flag_pairs(p["strata"]["expected_engine_flags"])
    setup = p["strata"]["setup_args"]
    model_choice = (setup["family"], setup["model"])
    budget_model = model_choice in BUDGET_MODELS
    for flag, value in want.items():
        if pairs.get(flag) != value:
            problems.append(f"engine flag {flag}: {pairs.get(flag)!r} != expected {value!r}")
    if "pipeline_windows" in p["strata"] and generated.count("--pipeline-windows") != 1:
        problems.append("strata.pipeline_windows: engine flag --pipeline-windows must appear exactly once")
    if "ple_io" in p["strata"] and generated.count("--ple-io") != 1:
        problems.append("strata.ple_io: engine flag --ple-io must appear exactly once")
    for field, flag in (("batch_mtp", "--batch-mtp"), ("trim_stage_weights", "--trim-stage-weights"),
                        ("kv_grow", "--kv-grow")):
        if field in p["strata"] and generated.count(flag) != 1:
            problems.append(f"strata.{field}: engine flag {flag} must appear exactly once")
    if p["strata"]["setup_args"].get("kv_streaming") == "off" and "--kv-resident" in pairs:
        problems.append("kv_streaming off: stock setup still wrote --kv-resident")
    for flag in p["strata"]["forbidden_engine_flags"]:
        if flag in pairs:
            problems.append(f"forbidden engine flag {flag} present")
    path_flags = {"--pack", "--native", "--expert-profile", "--mtp"}
    converted = nvfp4.is_local(p["model"])
    if converted:
        path_flags.add("--native-dense-gguf")
    if model_choice not in PLE_IN_GGUF_MODELS:
        path_flags.add("--ple-gguf")
    extra = set(pairs) - set(want) - path_flags
    if extra:
        problems.append(f"unexpected engine flags {sorted(extra)}")
    root = layout.root.resolve()
    for flag in path_flags - {"--expert-profile"}:
        v = pairs.get(flag)
        if not v or not Path(v).resolve().is_relative_to(root):
            problems.append(f"{flag} must point inside the integration root")
    if layout.terminal_layout:
        for key, path in (("cwd", layout.control_root), ("log", cfg_path.with_suffix(".log"))):
            if Path(cfg.get(key, "")).resolve() != path.resolve():
                problems.append(f"{key} must be the stock path under terminal/")
    prof = pairs.get("--expert-profile", "")
    if not prof or not Path(prof).resolve().is_relative_to(layout.control_root.resolve() / "data"):
        problems.append("--expert-profile must be the pinned source's data/ file")
    if converted:
        for flag, target in nvfp4.engine_paths(layout).items():
            if Path(pairs.get(flag, "")).resolve() != target.resolve():
                problems.append(f"{flag} is not the pinned NVFP4 prepared path")
    else:
        shard1 = layout.model_file(p["model"]["files"][0])
        if Path(pairs.get("--native", "")).resolve() != shard1.resolve():
            problems.append("--native is not the pinned first shard")
    if budget_model and pairs.get("--pack") and (Path(pairs["--pack"]) / "experts.bin").exists():
        problems.append("budget model pack must not contain experts.bin; experts are mapped from the pinned GGUF")
    if cfg.get("model_name") != p["strata"]["model_name"]:
        problems.append(f"model_name {cfg.get('model_name')!r} != {p['strata']['model_name']!r}")
    if Path(cfg.get("exe", "")).resolve() != (layout.control_root / "engine" / ("strata.exe" if host_platform() ==
                                                                         "windows-x64" else "strata")).resolve():
        problems.append("exe is not the staged stock engine")
    component = p["strata"].get("engine_component")
    keys = generated_config_keys(setup, args_written=component is not None, setup_env="setup_env" in p["strata"])
    if "engine_env" in p["strata"] or "setup_env" in p["strata"]:
        keys |= {"env"}
        try:
            if cfg.get("env") != engine_env_union(p["strata"]):
                problems.append("env in generated config != the profile's pinned setup_env and engine_env union")
        except ValueError as exc:
            problems.append(str(exc))
    if dflash2.is_pinned(p):
        keys |= {"drafting"}
        if cfg.get("drafting") != p["strata"]["drafting"]:
            problems.append("drafting in generated config != the profile's pinned drafting")
    if "undeclared_tool_calls" in p["strata"]:
        keys |= {"undeclared_tool_calls"}
        if cfg.get("undeclared_tool_calls") != "call":
            problems.append("undeclared_tool_calls in generated config must be the pinned 'call'")
    drafting_args = dflash2.drafting_user_args(p)
    if drafting_args is not None:
        keys |= {"user_args"}
        if cfg.get("user_args") != drafting_args:
            problems.append("user_args in generated config != the profile's pinned drafting_args")
    extra_keys = sorted(set(cfg) - keys)
    if extra_keys:
        problems.append(f"unexpected config keys {extra_keys}")
    if component is not None and (not isinstance(cfg.get("args_written"), list) or cfg["args_written"] != args):
        problems.append("args_written must record exactly the config's args (stock user_args.stamp)")
    if "gpus" in setup:
        # The layer-split lane requires stock's complete multi-card config. Single-card roots keep the checks every
        # qualified install already passed, so no existing root gains a refusal.
        missing_keys = sorted(keys - set(cfg))
        if missing_keys:
            problems.append(f"missing config keys {missing_keys}")
        actual = cfg.get("gpu")
        if type(actual) is not list or any(type(i) is not int for i in actual) or actual != setup["gpus"]:
            problems.append(f"gpu {actual!r} != the profile's ordered selection {setup['gpus']!r}")
        if cfg.get("gpus_asked") is not True:
            problems.append("gpus_asked must be true")
        if cfg.get("layer_split") != setup["layer_split"]:
            problems.append(f"layer_split {cfg.get('layer_split')!r} != the profile's {setup['layer_split']!r}")
        if "gpu_roles" in setup and (cfg.get("gpu_roles") != setup["gpu_roles"] or cfg.get("gpu_order") != "as_given"):
            problems.append("gpu_roles/gpu_order must be stock's mirror of the profile's roles (gpu_order as_given)")
        if type(cfg.get("port")) is not int or cfg["port"] != p["server"]["port"]:
            problems.append("config port is not the pinned listener")
    parallel = setup.get("parallel")
    if cfg.get("parallel") != parallel or parallel is not None and type(cfg.get("parallel")) is not int:
        problems.append(f"parallel {cfg.get('parallel')!r} != the profile's {parallel!r} (stock setup --parallel)")
    if cfg.get("host") != p["server"]["listen_host"]:
        problems.append("config host is not the loopback listener")
    if problems:
        raise InstallError("generated Strata config rejected:\n  " + "\n  ".join(problems))
    return cfg


def freeze_shared_settings(layout: Layout) -> None:
    path = layout.shared_settings
    if path.exists():
        data = read_json(path)
        if data != {}:
            raise InstallError(f"{path.name} holds non-default shared settings: {sorted(data)}")
        return
    atomic_write_bytes(path, b"{}\n")


def engine_build(layout: Layout) -> dict:
    if qwen4.is_pinned(layout.profile.data):
        row = qwen4.tuple_row(layout.profile.data)
        return engine_component.verify_tree(qwen4.engine_dir(layout), row.component,
                                            engine_version=row.engine_version, format=engine_component.Q4LITE_FORMAT)
    if dsv41.is_pinned(layout.profile.data):
        return dsv41.verify_engine_tree(layout)
    s = layout.profile.data["strata"]
    want = s["engine_version"]
    pin = s.get("engine_component")
    if pin is not None:  # the staged component, still exactly its pinned files after setup ran
        try:
            return engine_component.verify_tree(layout.control_root / "engine", pin, engine_version=want)
        except IntegrityError as exc:
            raise InstallError(f"staged engine component changed: {exc}") from None
    meta = read_json(layout.control_root / "engine" / "BUILD.json")
    if meta.get("version") not in engine_labels(want) or meta.get("source") != "release":
        raise InstallError(f"engine BUILD.json {meta.get('version')}/{meta.get('source')} is not release {want}")
    return meta


def _hash_tree(base: Path, root: Path, *, exclude: frozenset[str] = frozenset()) -> dict[str, dict]:
    out = {}
    for f in sorted(p for p in base.rglob("*") if p.is_file() and not p.name.endswith(".verified.json")):
        if f.relative_to(base).as_posix() in exclude:
            continue
        out[f.resolve().relative_to(root).as_posix()] = {"bytes": f.stat().st_size, "sha256": sha256_file(f)}
    return out


def runtime_sources(profile) -> tuple[str, ...]:
    """Stock sources under the Strata checkout that a profile's runtime identity hashes (paths relative to it)."""
    if dsv41.is_pinned(profile.data):
        return (*start_path_sources(profile.data["strata"]["engine_version"]), *dsv41.SERVER_SOURCES, dsv41.TEMPLATE)
    if profile.start_path_reviewed:
        sources = start_path_sources(profile.data["strata"]["engine_version"])
    else:
        sources = ("serve/server.py",) if "engine_env" in profile.data["strata"] else ()
    if dflash2.drafting_user_args(profile.data) is not None and "terminal/strata_control/user_args.py" not in sources:
        sources = (*sources, "strata_control/user_args.py")
    if qwen4.is_pinned(profile.data):
        from scripts.upstream_watch import qwen4_source_reviews
        tag = profile.data["strata"]["tag"]
        reviewed = qwen4_source_reviews(tag, gguf=qwen4.is_gguf(profile.data))
        return tuple(dict.fromkeys((*sources, *(stock_relpath(tag, rel) for rel in reviewed))))
    return tuple(stock_relpath(profile.data["strata"]["tag"], rel) for rel in sources)


def runtime_identity(layout: Layout, cfg: dict) -> dict:
    """Hashes of every nonsecret runtime input, keyed by path relative to the root.

    The normalized config and every file entry are the same in any root. The raw config file's hash embeds the
    root's absolute paths (it is the actual file the runtime reads), so the combined identity is root-specific.
    """
    root = layout.root.resolve()
    pairs = flag_pairs(cfg["args"])
    files: dict[str, dict] = {}
    deepseek = dsv41.is_pinned(layout.profile.data)
    standalone = qwen4.is_pinned(layout.profile.data)
    engine = (qwen4.engine_dir(layout) if standalone else layout.dsv41_engine_dir if deepseek
              else layout.control_root / "engine")
    if standalone:
        files.update(_hash_tree(engine, root))
    else:
        for f in engine.iterdir():
            if f.is_file():
                files[f.resolve().relative_to(root).as_posix()] = {"bytes": f.stat().st_size, "sha256": sha256_file(f)}
    for relative in runtime_sources(layout.profile):
        source = layout.strata / relative
        files[source.resolve().relative_to(root).as_posix()] = {"bytes": source.stat().st_size, "sha256": sha256_file(source)}
    gguf = qwen4.is_gguf(layout.profile.data)
    if gguf:
        # The pack's compat-bf16.json names the trunk view's absolute path; qwen4_gguf.verify_prepared checks it by
        # content, so the hashed entries stay the same in any root.
        files.update(_hash_tree(qwen4_gguf.pack_dir(layout), root, exclude=frozenset({qwen4_gguf.COMPAT_BF16})))
        files.update(_hash_tree(qwen4_gguf.mtp_rt_dir(layout), root))
        for f in (qwen4_gguf.trunk_path(layout), qwen4_gguf.profile_path(layout)):
            files[f.resolve().relative_to(root).as_posix()] = {"bytes": f.stat().st_size, "sha256": sha256_file(f)}
    else:
        files.update(_hash_tree(qwen4.tokenizer_dir(layout) if standalone else Path(pairs["--pack"]), root,
                                exclude=dsv41.PACK_MUTABLE_FILES if deepseek else frozenset()))
    if not deepseek and not standalone:
        files.update(_hash_tree(Path(pairs["--mtp"]), root))
    if dflash2.is_pinned(layout.profile.data):
        files.update(_hash_tree(layout.dflash2_dir, root))
    if nvfp4.is_local(layout.profile.data["model"]):
        nvfp4.verify_prepared(layout)
        files.update(_hash_tree(nvfp4.prepared_dir(layout), root))
    for entry in layout.profile.data["model"]["files"]:
        f = layout.model_file(entry)
        files[f.resolve().relative_to(root).as_posix()] = {"bytes": entry["bytes"], "sha256": entry["sha256"]}
    cfg_norm = json.loads(json.dumps(cfg).replace(json.dumps(str(root))[1:-1], "<root>"))
    return {"files": files, "config": cfg_norm, "config_file_sha256": sha256_file(layout.strata_config),
            "shared_settings_sha256": sha256_file(layout.shared_settings)}


def install(layout: Layout, *, log: Log) -> dict:
    if nvfp4.is_local(layout.profile.data["model"]):
        nvfp4.assert_isolated_tree(layout.root)
    if layout.install_record.exists():
        owner = read_json(layout.install_record)
        if not isinstance(owner, dict) or owner.get("profile_fingerprint") != layout.profile.fingerprint:
            raise InstallError("integration root belongs to another profile; use an isolated root")
    fetch_mod.fetch(layout, log=log)
    layout.state.mkdir(parents=True, exist_ok=True)
    commit = checkout_strata(layout, log=log)
    deepseek = dsv41.is_pinned(layout.profile.data)
    standalone = qwen4.is_pinned(layout.profile.data)
    if deepseek:
        from scripts.upstream_watch import dsv41_setup_review, dsv41_server_review
        dsv41_setup_review((layout.control_root / "setup.py").read_text(encoding="utf-8"))
        dsv41_server_review((layout.strata / "serve/server.py").read_text(encoding="utf-8"),
                            {path: (layout.strata / path).read_text(encoding="utf-8")
                             for path in runtime_sources(layout.profile) if path != "serve/server.py"})
        dsv41.verify_inputs(layout, log=log)
        dsv41.inspect_package(layout)
    else:
        if standalone:
            from scripts.upstream_watch import qwen4_source_review
            qwen4_source_review(layout.control_root, layout.profile.data["strata"]["tag"],
                                gguf=qwen4.is_gguf(layout.profile.data))
            (qwen4_gguf if qwen4.is_gguf(layout.profile.data) else qwen4).verify_inputs(layout, log=log)
        stage_engine(layout, log=log)
    py = install_python(layout, log=log)
    if not deepseek and not layout.terminal_layout:
        stage_llama(layout, log=log)
    if deepseek or standalone:
        mtp_digest = None
    elif nvfp4.is_local(layout.profile.data["model"]):
        pin = layout.profile.data["strata"]["conversion_lock"]
        lock = repo_root(layout) / pin["path"]
        if sha256_file(lock) != pin["sha256"]:
            raise IntegrityError("NVFP4 conversion Python lock changed")
        # Keep conversion's closure out of the hash-locked runtime venv.
        converter = nvfp4.conversion_python(layout)
        if not converter.exists():
            run([*host_python(), "-m", "venv", str(converter.parent.parent)], log=log, timeout=600)
        run([str(converter), "-m", "pip", "install", "--require-hashes", "--only-binary=:all:",
             "-r", str(lock)], log=log, env=build_env(layout), timeout=3600)
        receipt = nvfp4.prepare(layout, run=run, env=build_env(layout), log=log)
        mtp_digest = sha256_bytes(canonical_json({k: v for k, v in receipt["files"].items() if k.startswith("mtp/")}))
    else:
        mtp_digest = mtp_pinned(layout, log=log)
    if qwen4.is_gguf(layout.profile.data):
        # No stock setup run: setup's GGUF builds are Unsloth's pinned files; this lane runs stock's own preparation
        # tools and config builder on the publisher's pinned file (qwen4_gguf.prepare).
        qwen4_gguf.prepare(layout, run=run, env=build_env(layout), log=log)
    else:
        run_setup(layout, log=log)
    check_setup_stamp(layout)
    if deepseek:
        dsv41.apply_user_args(layout, run=run, env=build_env(layout), log=log)
        dsv41.check_pack_info(layout, run=run, env=build_env(layout), log=log)
    apply_calibration(layout, log=log)
    apply_stock_tips(layout, log=log)
    apply_pipeline_windows(layout, log=log)
    apply_ple_io(layout, log=log)
    apply_batch_mtp(layout, log=log)
    apply_trim_stage_weights(layout, log=log)
    apply_kv_grow(layout, log=log)
    apply_engine_env(layout, log=log)
    apply_server_choices(layout, log=log)
    apply_drafting_args(layout, log=log)
    drafting = (dflash2.prepare(layout, run=run, env=build_env(layout), log=log)
                if dflash2.is_pinned(layout.profile.data) else None)
    commit_after = checkout_strata(layout, log=log)          # setup.py must not have edited tracked sources
    cfg = verify_generated(layout)
    freeze_shared_settings(layout)
    build = engine_build(layout)
    ident = runtime_identity(layout, cfg)
    record = {
        "schema_version": 1,
        "profile_id": layout.profile.id,
        "profile_fingerprint": layout.profile.fingerprint,
        "installed_utc": utc_now(),
        "strata_commit": commit_after,
        "engine_build": build,
        "python": py,
        "mtp_tensor_manifest_sha256": mtp_digest,
        "runtime_identity_sha256": sha256_bytes(canonical_json(ident)),
        "identity": ident,
    }
    if drafting is not None:
        record["dflash2"] = drafting
    assert commit == commit_after
    atomic_write_json(layout.install_record, record)
    return record
