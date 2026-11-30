"""Compile-and-run sandboxes.

Two backends behind one interface:

  SubprocessSandbox - temp dir + timeouts (+ rlimits on Linux). Works on Linux, WSL, macOS,
                      Kaggle/Colab, and native Windows with a portable gcc (e.g. w64devkit).
                      Fast; weaker isolation. Use it for training on Kaggle.
  DockerSandbox     - one throw-away container per run: no network, read-only sources,
                      CPU/memory/pids limits, non-root user, all capabilities dropped.
                      Slower; strong isolation. Use it for evals and anything you publish.

Both return the same RunResult, so scores are comparable across backends.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

# Calling an undeclared function (e.g. printf without <stdio.h>) is a hard error, not a warning.
CFLAGS = ["-std=c11", "-O1", "-fno-strict-aliasing", "-Werror=implicit-function-declaration",
          "-Werror=implicit-int", "-Wno-unused-variable", "-Wno-unused-function"]
STRICT_FLAGS = ["-fsanitize=undefined", "-fno-sanitize-recover=all"]
COMPILE_FAILED_MARK = "__ECENV_COMPILE_FAILED__"
MAX_OUTPUT = 64 * 1024


@dataclass
class RunResult:
    compile_ok: bool
    compile_log: str = ""
    timed_out: bool = False
    returncode: int | None = None
    stdout: str = ""
    stderr: str = ""


class Sandbox(ABC):
    def __init__(self, compile_timeout: float = 20.0, run_timeout: float = 2.0, strict: bool = False):
        self.compile_timeout = compile_timeout
        self.run_timeout = run_timeout
        self.strict = strict  # UB sanitizer: undefined behaviour = test failure

    def cflags(self) -> list[str]:
        return CFLAGS + (STRICT_FLAGS if self.strict else [])

    @abstractmethod
    def build_and_run(self, files: dict[str, str], sources: list[str], defines: dict[str, str],
                      args: list[str]) -> RunResult:
        """Write `files` into a fresh dir, compile `sources` with -D`defines`, run with `args`."""


def _write_files(d: Path, files: dict[str, str]) -> None:
    for name, content in files.items():
        (d / name).write_text(content, encoding="utf-8")


def _limit_resources() -> None:  # runs in the child on POSIX only
    import resource
    mb = 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (512 * mb, 512 * mb))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1 * mb, 1 * mb))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    os.setsid()


class SubprocessSandbox(Sandbox):
    def __init__(self, cc: str | None = None, **kw):
        super().__init__(**kw)
        self.cc = cc or os.environ.get("CC", "gcc")
        if shutil.which(self.cc) is None:
            raise RuntimeError(f"C compiler '{self.cc}' not found on PATH")
        self.is_windows = sys.platform.startswith("win")
        if self.is_windows:
            self.strict = False  # UBSan is not available with MinGW

    def build_and_run(self, files, sources, defines, args) -> RunResult:
        with tempfile.TemporaryDirectory(prefix="ecenv_") as tmp:
            d = Path(tmp)
            _write_files(d, files)
            exe = d / ("prog.exe" if self.is_windows else "prog")
            cmd = [self.cc, *self.cflags(), *[f"-D{k}={v}" for k, v in defines.items()],
                   f"-I{d}", *[str(d / s) for s in sources], "-o", str(exe), "-lm"]
            try:
                cp = subprocess.run(cmd, capture_output=True, text=True, timeout=self.compile_timeout, cwd=d)
            except subprocess.TimeoutExpired:
                return RunResult(compile_ok=False, compile_log="compile timeout")
            if cp.returncode != 0:
                return RunResult(compile_ok=False, compile_log=(cp.stderr or cp.stdout)[-4000:])

            preexec = None if self.is_windows else _limit_resources
            try:
                rp = subprocess.run([str(exe), *args], capture_output=True, timeout=self.run_timeout,
                                    cwd=d, preexec_fn=preexec, stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired:
                return RunResult(compile_ok=True, timed_out=True)
            return RunResult(
                compile_ok=True,
                returncode=rp.returncode,
                stdout=rp.stdout[:MAX_OUTPUT].decode("utf-8", "replace"),
                stderr=rp.stderr[:MAX_OUTPUT].decode("utf-8", "replace"),
            )


class DockerSandbox(Sandbox):
    """Build the image first:  docker build -t ecenv-sandbox docker/"""

    def __init__(self, image: str = "ecenv-sandbox", docker: str = "docker", **kw):
        super().__init__(**kw)
        self.image = image
        self.docker = docker
        if shutil.which(docker) is None:
            raise RuntimeError("docker not found on PATH")

    def build_and_run(self, files, sources, defines, args) -> RunResult:
        with tempfile.TemporaryDirectory(prefix="ecenv_") as tmp:
            d = Path(tmp)
            _write_files(d, files)
            os.chmod(d, 0o755)
            for f in d.iterdir():
                os.chmod(f, 0o644)
            flags = " ".join(self.cflags())
            defs = " ".join(f"-D{k}={v}" for k, v in defines.items())
            srcs = " ".join(f"/src/{s}" for s in sources)
            t = self.run_timeout
            script = (
                f"gcc {flags} {defs} -I/src {srcs} -o /work/prog -lm 2>/work/cc.log "
                f"|| {{ echo {COMPILE_FAILED_MARK}; tail -c 4000 /work/cc.log; exit 101; }}; "
                f'exec timeout -s KILL {t} /work/prog "$@"'
            )
            cmd = [
                self.docker, "run", "--rm", "-i",
                "--network", "none",
                "--cpus", "1", "--memory", "256m", "--memory-swap", "256m",
                "--pids-limit", "64",
                "--read-only",
                "--tmpfs", "/work:rw,exec,size=32m,mode=1777",
                "--tmpfs", "/tmp:rw,size=16m,mode=1777",
                "--user", "65534:65534",
                "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges",
                "-v", f"{d}:/src:ro",
                "-w", "/work",
                self.image, "sh", "-c", script, "sh", *args,
            ]
            try:
                p = subprocess.run(cmd, capture_output=True, timeout=self.compile_timeout + t + 30,
                                   stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired:
                return RunResult(compile_ok=True, timed_out=True)
            out = p.stdout[:MAX_OUTPUT].decode("utf-8", "replace")
            err = p.stderr[:MAX_OUTPUT].decode("utf-8", "replace")
            if p.returncode == 101 and COMPILE_FAILED_MARK in out:
                return RunResult(compile_ok=False, compile_log=out.split(COMPILE_FAILED_MARK, 1)[1].strip())
            if p.returncode in (124, 137):
                return RunResult(compile_ok=True, timed_out=True, returncode=p.returncode, stdout=out, stderr=err)
            if p.returncode == 125:  # docker itself failed (image missing, daemon down, ...)
                raise RuntimeError(f"docker run failed: {err.strip()}")
            return RunResult(compile_ok=True, returncode=p.returncode, stdout=out, stderr=err)


def make_sandbox(kind: str = "auto", **kw) -> Sandbox:
    """kind: 'subprocess', 'docker', or 'auto' (docker if its daemon answers, else subprocess)."""
    if kind == "docker":
        return DockerSandbox(**kw)
    if kind == "subprocess":
        return SubprocessSandbox(**kw)
    if kind == "auto":
        if shutil.which("docker"):
            ok = subprocess.run(["docker", "image", "inspect", kw.get("image", "ecenv-sandbox")],
                                capture_output=True).returncode == 0
            if ok:
                return DockerSandbox(**kw)
        kw.pop("image", None)
        return SubprocessSandbox(**kw)
    raise ValueError(kind)
