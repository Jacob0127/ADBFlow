"""Bounded real-process runner for the QA fake adb entry.

Only this QA-owned entry is launched. No real adb executable, server, device,
network endpoint, or account service is referenced.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from typing import Mapping, Sequence


@dataclass(repr=False)
class ProcessCapture:
    returncode: int | None
    stdout: bytes
    stderr: bytes
    timed_out: bool
    killed: bool
    output_limit_exceeded: bool
    wall_elapsed_s: float
    captured_stdout_bytes: int
    captured_stderr_bytes: int

    def __repr__(self) -> str:
        return (
            "<ProcessCapture redacted "
            f"returncode={self.returncode!r} timed_out={self.timed_out!r} "
            f"output_limit={self.output_limit_exceeded!r}>"
        )

    __str__ = __repr__


class BoundedProcessRunner:
    """Drain pipes with a byte cap and kill on deadline/output-limit."""

    def __init__(self, *, timeout_s: float = 1.0, max_capture_bytes: int = 4096) -> None:
        if timeout_s <= 0 or max_capture_bytes <= 0:
            raise ValueError("positive bounded process limits required")
        self.timeout_s = timeout_s
        self.max_capture_bytes = max_capture_bytes

    def run(
        self,
        argv: Sequence[str],
        *,
        stdin_data: bytes | bytearray = b"",
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
    ) -> ProcessCapture:
        started = time.monotonic()
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        process = subprocess.Popen(
            list(argv),
            stdin=subprocess.PIPE if stdin_data else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=dict(env) if env is not None else None,
            cwd=str(cwd) if cwd is not None else None,
            creationflags=creationflags,
        )
        buffers = [bytearray(), bytearray()]
        totals = [0, 0]
        limit_hit = threading.Event()
        threads: list[threading.Thread] = []

        def drain(fd: int | None, slot: int) -> None:
            if fd is None:
                return
            chunk_size = 256
            while True:
                try:
                    chunk = os.read(fd, chunk_size)
                except OSError:
                    break
                if not chunk:
                    break
                totals[slot] += len(chunk)
                remaining = self.max_capture_bytes - len(buffers[slot])
                if remaining > 0:
                    buffers[slot].extend(chunk[:remaining])
                if totals[slot] > self.max_capture_bytes:
                    limit_hit.set()

        for slot, stream in enumerate((process.stdout, process.stderr)):
            thread = threading.Thread(
                target=drain, args=(stream.fileno() if stream is not None else None, slot),
                daemon=True,
            )
            thread.start()
            threads.append(thread)

        if stdin_data and process.stdin is not None:
            try:
                process.stdin.write(bytes(stdin_data))
                process.stdin.flush()
            except (BrokenPipeError, OSError):
                pass
            try:
                process.stdin.close()
            except OSError:
                pass

        deadline = started + self.timeout_s
        timed_out = False
        killed = False
        while process.poll() is None:
            if limit_hit.is_set():
                break
            if time.monotonic() >= deadline:
                timed_out = True
                break
            time.sleep(0.003)

        if process.poll() is None:
            killed = True
            process.kill()
        try:
            process.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            killed = True
            process.kill()
            process.wait(timeout=2.0)
        for thread in threads:
            thread.join(timeout=1.0)
        for stream in (process.stdout, process.stderr):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
        elapsed = time.monotonic() - started
        return ProcessCapture(
            returncode=process.returncode,
            stdout=bytes(buffers[0]),
            stderr=bytes(buffers[1]),
            timed_out=timed_out,
            killed=killed,
            output_limit_exceeded=limit_hit.is_set(),
            wall_elapsed_s=elapsed,
            captured_stdout_bytes=totals[0],
            captured_stderr_bytes=totals[1],
        )


def safe_process_env() -> dict[str, str]:
    """Whitelisted host bootstrap variables for the QA Python fake entry only."""

    names = ("SystemRoot", "WINDIR", "COMSPEC", "TEMP", "TMP", "PATH")
    return {name: os.environ[name] for name in names if name in os.environ}


def fake_adb_argv(
    state_file: Path,
    calls_file: Path,
    adb_args: Sequence[str],
    *,
    fault: str = "none",
) -> list[str]:
    """Build an explicit test-seam argument vector; never resolves an adb name."""

    entry = Path(__file__).with_name("fake_adb.py")
    return [
        sys.executable,
        str(entry),
        "--state-file",
        str(state_file),
        "--calls-file",
        str(calls_file),
        "--fault",
        fault,
        "--",
        *map(str, adb_args),
    ]
