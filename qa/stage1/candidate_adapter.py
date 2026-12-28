"""Fail-closed wiring gate for a future fixed AdbFlow implementation candidate.

QA fills this only from the coordinator's frozen candidate SHA and the
candidate's public test composition seam. It never guesses --adb and never
switches transports from an ordinary environment variable.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from typing import Sequence

from .process_support import safe_process_env


class CandidateWiringPending(Exception):
    """No proven public seam for QA's explicit fake-adb injection exists yet."""


class CandidateWiringRejected(Exception):
    """A proposed seam depends on forbidden ambient executable selection."""


@dataclass(frozen=True)
class FrozenCandidateWiring:
    candidate_commit: str | None
    candidate_entry: Path | None
    public_test_composition_ref: str | None
    injection_callable_ref: str | None
    documented_injection_evidence: Path | None
    production_unaffected_evidence: Path | None


def missing_wiring(wiring: FrozenCandidateWiring) -> tuple[str, ...]:
    missing: list[str] = []
    if not wiring.candidate_commit:
        missing.append("frozen_candidate_sha")
    if wiring.candidate_entry is None or not wiring.candidate_entry.is_file():
        missing.append("fixed_candidate_entry")
    if not wiring.public_test_composition_ref:
        missing.append("public_test_composition_ref")
    if not wiring.injection_callable_ref:
        missing.append("explicit_injection_callable_ref")
    if wiring.documented_injection_evidence is None or not wiring.documented_injection_evidence.is_file():
        missing.append("injection_documentation")
    if wiring.production_unaffected_evidence is None or not wiring.production_unaffected_evidence.is_file():
        missing.append("production_unaffected_evidence")
    return tuple(missing)


def require_wiring_ready(wiring: FrozenCandidateWiring) -> None:
    missing = missing_wiring(wiring)
    if missing:
        raise CandidateWiringPending("missing:" + ",".join(missing))
    forbidden = ("ADBFLOW_ADB", "PATH", "cwd", "--adb", "ANDROID_SERIAL")
    refs = (wiring.public_test_composition_ref or "", wiring.injection_callable_ref or "")
    if any(token.casefold() in ref.casefold() for token in forbidden for ref in refs):
        raise CandidateWiringRejected("seam depends on forbidden ambient selection")


@dataclass(repr=False)
class FixedCandidateInvocation:
    returncode: int | None
    stdout: bytes
    stderr: bytes
    timed_out: bool
    output_limit_exceeded: bool

    def __repr__(self) -> str:
        return f"<FixedCandidateInvocation returncode={self.returncode!r} surfaces_redacted>"


def invoke_frozen_candidate(
    wiring: FrozenCandidateWiring,
    cli_argv: Sequence[str],
    *,
    stdin_data: bytes | bytearray = b"",
    timeout_s: float = 10.0,
    max_output_bytes: int = 64 * 1024,
) -> FixedCandidateInvocation:
    """Run only the explicitly frozen executable with a sanitized environment."""

    require_wiring_ready(wiring)
    assert wiring.candidate_entry is not None
    process = subprocess.Popen(
        [str(wiring.candidate_entry), *map(str, cli_argv)],
        stdin=subprocess.PIPE if stdin_data else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=safe_process_env(),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0,
    )
    if stdin_data and process.stdin is not None:
        try:
            process.stdin.write(bytes(stdin_data))
            process.stdin.close()
        except OSError:
            pass
    deadline = time.monotonic() + timeout_s
    timed_out = False
    limit = False
    buffers = [bytearray(), bytearray()]

    def drain(stream: object, slot: int) -> None:
        fd = stream.fileno()
        while True:
            try:
                chunk = os.read(fd, 512)
            except OSError:
                break
            if not chunk:
                break
            total = len(buffers[0]) + len(buffers[1]) + len(chunk)
            if total > max_output_bytes:
                limit = True
                break
            buffers[slot].extend(chunk)

    threads = [
        threading.Thread(target=drain, args=(process.stdout, 0), daemon=True),
        threading.Thread(target=drain, args=(process.stderr, 1), daemon=True),
    ]
    for thread in threads:
        thread.start()
    while process.poll() is None:
        if limit:
            break
        if time.monotonic() >= deadline:
            timed_out = True
            break
        time.sleep(0.005)
    if process.poll() is None:
        process.kill()
        process.wait(timeout=2)
    for thread in threads:
        thread.join(timeout=1)
    return FixedCandidateInvocation(
        process.returncode, bytes(buffers[0]), bytes(buffers[1]), timed_out, limit
    )
