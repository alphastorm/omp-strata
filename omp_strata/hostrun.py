"""Real-host helpers shared by the tracer, gate runner and evaluation: run stock OMP in the isolated profile
against the verified local Strata server, snapshot server counters, and keep raw evidence under the root.

Raw material (event streams, transcripts, server logs) never leaves `<root>/evidence/<run_id>/`; public receipts
carry only derived facts (counts, ids well-formed, verifier results, timings) chosen by the caller.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "omp_strata"

from . import lifecycle, procs
from .common import atomic_write_json, utc_now
from .layout import Layout


PRINT_CHILDREN_SINCE = (19, 4, 0)
_ATTEMPT_ENV = "OMP_STRATA_CLIENT_ATTEMPT"


def attempt_argv(argv: list[str], version: tuple[int, ...]) -> list[str]:
    """Contain a bounded print launch without changing the frozen phase runner or the stock argv."""
    if version < PRINT_CHILDREN_SINCE:
        return argv
    return [sys.executable, "-B", str(Path(__file__).resolve()), "phase", *argv]


def _group_members(group):
    # The reaped leader's PID can be reused. Do not count another leader's group as ours.
    try:
        os.kill(group, 0)
        return set()
    except PermissionError:
        return set()
    except ProcessLookupError:
        pass
    group_rows = subprocess.run(["ps", "-A", "-o", "pid=,pgid=,stat="], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=5, check=True).stdout
    return {int(pid) for pid, pgid, state in (line.split() for line in group_rows.splitlines())
            if int(pgid) == group and not state.startswith("Z")}


def _marked_posix_children(token):
    """Find reparented descendants by the exact per-attempt marker, without retaining environment text."""
    marker = f"{_ATTEMPT_ENV}={token}"
    if sys.platform == "darwin":
        # SIP can hide an Apple-signed child's environment. The live descendant sampler covers observed children.
        rows = subprocess.run(["ps", "-Eww", "-A", "-o", "pid=,lstart=,command="], stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, errors="replace", timeout=5, check=True).stdout
        for line in rows.splitlines():
            fields = line.split(maxsplit=6)
            if len(fields) == 7 and fields[0].isdecimal() and marker in fields[6].split():
                row = procs.info(int(fields[0]))
                if row is not None and row.created == " ".join(fields[1:6]):
                    yield row
    else:
        needle = marker.encode()
        for path in Path("/proc").glob("[0-9]*/environ"):
            try:
                if needle in path.read_bytes().split(b"\0"):
                    row = procs.info(int(path.parent.name))
                    if row is not None and needle in path.read_bytes().split(b"\0"):
                        yield row
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue  # exited, or owned by another OS account


class _AttemptTree:
    """Keep custody of a print process after its parent edge disappears."""

    def __init__(self, argv, *, env, preserve_worker=False, **kwargs):
        self.token = secrets.token_hex(16)
        self.binary = Path(argv[0]).resolve() if preserve_worker else None
        self.seen = {}
        self.marker_unavailable = False
        self.stop = threading.Event()
        self.proc = subprocess.Popen(argv, env={**env, _ATTEMPT_ENV: self.token},
                                     start_new_session=os.name != "nt", **kwargs)
        self.thread = threading.Thread(target=self._sample, daemon=True)
        self.thread.start()

    def _sample(self):
        while self.proc.returncode is None and not self.stop.is_set():
            for row in procs.descendants(self.proc.pid):
                self.seen[row.pid, row.created] = row
            self.stop.wait(.1)

    def _survivors(self):
        seen = self.seen.copy()
        if os.name == "nt":
            # Windows preserves the dead parent's PID. Use the original handle to exclude re-used parents.
            born, exited = procs.windows_exited_lifetime(self.proc)
            for pid in procs.children(self.proc.pid):
                row = procs.info(pid)
                if row is not None and row.ppid == self.proc.pid and born <= int(row.created) <= exited:
                    seen[row.pid, row.created] = row
                    for child in procs.descendants(pid):
                        seen[child.pid, child.created] = child
        elif not self.marker_unavailable:
            try:
                for row in _marked_posix_children(self.token):
                    seen[row.pid, row.created] = row
            except (OSError, subprocess.SubprocessError):
                if sys.platform != "darwin":
                    raise
                self.marker_unavailable = True  # Use group + observed identities; never guess on hidden children.
        for old in seen.values():
            row = procs.info(old.pid)
            if row is not None and (row.created, row.exe) == (old.created, old.exe):
                # The shared-root gate census, not attempt cleanup, judges any surviving OMP image.
                # A genuine slot worker can serve another live client in the same HOME.
                if self.binary is None or not Path(row.exe).is_absolute() or Path(row.exe).resolve() != self.binary:
                    yield row

    def close(self):
        self.stop.set()
        self.thread.join()
        if self.proc.poll() is None:
            for row in procs.descendants(self.proc.pid):
                self.seen[row.pid, row.created] = row
            self.proc.kill()
            self.proc.wait(timeout=5)
        killed = set()
        try:
            for row in self._survivors():
                if os.name == "nt":
                    if not procs.terminate(row, 2):
                        raise RuntimeError("owned print descendant survived termination")
                else:
                    try:
                        os.kill(row.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        continue
                killed.add(row.pid)
        finally:
            if os.name != "nt":
                from .remote import _signal_owned_group
                try:
                    killed.update(_group_members(self.proc.pid))
                finally:
                    _signal_owned_group(self.proc, signal.SIGKILL)

        def remaining():
            pids = {row.pid for row in self._survivors()}
            if os.name != "nt":
                pids.update(_group_members(self.proc.pid))
            return pids

        result = _await_cleanup(remaining, len(killed), "owned-process census")
        if os.name != "nt":
            result["marker_scan"] = ("unavailable" if self.marker_unavailable else
                                     "readable processes only" if sys.platform == "darwin" else "procfs")
        return result


def _await_cleanup(survivors, killed, method):
    deadline = time.monotonic() + 3
    while True:
        remaining = len(survivors())
        if not remaining or time.monotonic() >= deadline:
            return {"type": "omp_strata_attempt_cleanup", "method": method,
                    "terminated_descendants": killed, "remaining_descendants": remaining}
        time.sleep(.05)


def _record_cleanup(result, stream):
    line = json.dumps(result) + "\n"
    if stream is None:
        sys.stderr.write(line)
        sys.stderr.flush()
    else:
        stream.write(line.encode())
        stream.flush()
    if result["remaining_descendants"]:
        raise RuntimeError("owned print descendants survived attempt cleanup")


@contextmanager
def watched_print(argv, version, **kwargs):
    """Use the real pinned PID for a gate's independent census, preserving its natural slot worker."""
    if version < PRINT_CHILDREN_SINCE:
        yield subprocess.Popen(argv, **kwargs)
        return
    attempt = _AttemptTree(argv, preserve_worker=True, **kwargs)
    try:
        yield attempt.proc
    finally:
        stream = kwargs["stdout"] if kwargs["stderr"] == subprocess.STDOUT else kwargs["stderr"]
        _record_cleanup(attempt.close(), stream)


def _job_phase(argv):
    # The kernel job is non-breakaway. A Python child trampoline lets ProcessJob mark its launch
    # with -X, without passing an integration flag to the pinned OMP executable.
    job = lifecycle.ProcessJob(secrets.token_hex(16))
    try:
        proc = job.spawn([sys.executable, "-B", str(Path(__file__).resolve()), "child", *argv],
                         env=os.environ, stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)
        try:
            return proc.wait()
        finally:
            members = job.pids()
            if members and not job.kernel.TerminateJobObject(job.handle, 1):
                raise RuntimeError("cannot terminate the attempt job")
            _record_cleanup(_await_cleanup(job.pids, len(members), "Windows job"), None)
    finally:
        job.close()


def _guard_phase(lease, argv):
    import select

    attempt = _AttemptTree(argv, env=os.environ)
    try:
        while (code := attempt.proc.poll()) is None:
            if select.select([lease], [], [], .05)[0]:
                return 130  # The frozen runner killed its phase group, or its launcher lost its parent.
        return code
    finally:
        _record_cleanup(attempt.close(), None)


def _phase(argv):
    if os.name == "nt":
        return _job_phase(argv)
    lease, owned = os.pipe()
    try:
        # The guardian is outside the group the frozen evaluator can SIGKILL. Its lease is held
        # only by this launcher; the kernel closes it even when no Python finally block can run.
        parent = os.getppid()
        guardian = subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "guard", str(lease), *argv],
                                    pass_fds=(lease,), start_new_session=True)
        while os.getppid() == parent:
            try:
                return guardian.wait(timeout=.1)
            except subprocess.TimeoutExpired:
                continue
        return 130
    finally:
        os.close(owned)
        os.close(lease)


@dataclass
class OmpRun:
    argv_summary: list[str]
    exit_code: int
    wall_ms: float
    events_path: Path
    stderr_path: Path
    timed_out: bool
    events: list[dict] = field(default_factory=list)

    def final_text(self) -> str:
        """Text of the last assistant message in the event stream (print-mode json)."""
        for ev in reversed(self.events):
            msg = ev.get("message") if isinstance(ev, dict) else None
            if isinstance(msg, dict) and msg.get("role") == "assistant":
                parts = [c.get("text", "") for c in msg.get("content", []) if isinstance(c, dict)
                         and c.get("type") == "text"]
                if parts:
                    return "".join(parts)
        return ""


def new_run_id(prefix: str) -> str:
    return f"{prefix}-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{secrets.token_hex(3)}"


def evidence_dir(layout: Layout, run_id: str) -> Path:
    d = layout.root / "evidence" / run_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def run_omp(layout: Layout, prompt: str, *, cwd: Path, out_dir: Path, name: str, max_time_s: int = 900,
            continue_session: bool = False, thinking: str | None = None, extra: list[str] | None = None,
            key: str | None = None, base_url: str | None = None, overrides: dict | None = None) -> OmpRun:
    """One print-mode OMP invocation (stdin closed; json events captured to a file).

    The isolated profile config is rewritten for every run, so `base_url`/`overrides` apply to this run only."""
    from . import ompcfg                                   # lazy: only real/mock client paths need it

    key = key if key is not None else lifecycle.read_key(layout)
    ompcfg.install_profile_config(layout, base_url=base_url, overrides=overrides)
    env = ompcfg.isolated_env(layout, api_key=key)
    args = ["-p", "--mode", "json", "--auto-approve", "--max-time", f"{max_time_s}s"]
    if continue_session:
        args.append("--continue")
    if thinking:
        args += ["--thinking", thinking]
    args += list(extra or [])
    args.append(prompt)
    argv = ompcfg.omp_argv(layout, extra=args, supervise_print=False)
    events_path = out_dir / f"{name}.events.jsonl"
    stderr_path = out_dir / f"{name}.stderr.txt"
    t0 = time.monotonic()
    timed_out = False
    with open(events_path, "wb") as out, open(stderr_path, "wb") as err, \
         watched_print(argv, ompcfg.omp_version(layout.profile), cwd=cwd, env=env,
                       stdin=subprocess.DEVNULL, stdout=out, stderr=err) as proc:
        try:
            rc = proc.wait(timeout=max_time_s + 120)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            rc = proc.wait()
    wall_ms = (time.monotonic() - t0) * 1000
    events = []
    for line in events_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
    summary = [a for a in argv[1:] if a.startswith("-")]
    return OmpRun(argv_summary=summary, exit_code=rc, wall_ms=round(wall_ms, 1), events_path=events_path,
                  stderr_path=stderr_path, timed_out=timed_out, events=events)


def strata_metrics(layout: Layout, key: str) -> dict:
    """Server counters (authenticated /metrics); 'totals' carries requests, prompt tokens and reused tokens."""
    st, body = lifecycle.http_json(lifecycle.base_url(layout) + "/metrics", key=key, timeout=10)
    return body if st == 200 and isinstance(body, dict) else {}


def git_fixture(path: Path, files: dict[str, str]) -> Path:
    """A fresh disposable git repository with the given files committed (no hooks, no remotes)."""
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    for rel, text in files.items():
        f = path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8", newline="\n")
    env = dict(os.environ, GIT_AUTHOR_NAME="fixture", GIT_AUTHOR_EMAIL="fixture@example.com",
               GIT_COMMITTER_NAME="fixture", GIT_COMMITTER_EMAIL="fixture@example.com")
    for cmd in (["git", "init", "-q"], ["git", "-c", "core.autocrlf=false", "add", "-A"],
                ["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture"]):
        subprocess.run(cmd, cwd=path, env=env, check=True, stdin=subprocess.DEVNULL, capture_output=True)
    return path


def write_raw(out_dir: Path, name: str, value: object) -> Path:
    path = out_dir / name
    atomic_write_json(path, value)
    return path


__all__ = ["OmpRun", "evidence_dir", "git_fixture", "new_run_id", "run_omp", "strata_metrics", "utc_now",
           "write_raw"]


if __name__ == "__main__":
    mode, *command = sys.argv[1:]
    if mode == "child":
        raise SystemExit(subprocess.call(command))
    if mode == "guard":
        raise SystemExit(_guard_phase(int(command[0]), command[1:]))
    if mode == "phase":
        raise SystemExit(_phase(command))
    raise SystemExit("expected a print attempt launcher mode")
