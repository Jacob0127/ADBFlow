"""Bounded ADB subprocess boundary with a pinned production client."""

from __future__ import annotations

import hashlib
import ctypes
import errno
import os
import subprocess
import threading
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable, Protocol, Sequence

from .clock import CancelToken, Clock, SystemClock
from .redaction import valid_serial


WINDOWS_ADB_PATH = Path(r"C:\Program Files\Adb\platform-tools\adb.exe")
PINNED_ADB_SHA256 = "bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee"
PINNED_ADB_SIZE = 8659608
PINNED_ADB_VERSION_LINE = "Version 37.0.3-16887417"
HOST_OUTPUT_LIMIT = 256 * 1024
DEVICE_OUTPUT_LIMIT = 2 * 1024 * 1024
_PERMISSION_MARKERS = (b"permission denial", b"securityexception", b"requires android.permission")
_ORIGINAL_OS_CLOSE = os.close
_ANOMALOUS_STDERR_MARKERS = (
    b"error", b"exception", b"failed", b"failure", b"timeout", b"denied",
    b"invalid", b"unavailable", b"corrupt", b"panic", b"fatal",
)


class AdbTrustError(Exception):
    """Fixed internal signal; no file content or exception text is exposed."""


class ResultStatus(str, Enum):
    EXITED = "exited"
    NOT_STARTED = "not_started"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    OUTPUT_LIMIT = "output_limit"
    LAUNCH_ERROR = "launch_error"


@dataclass(frozen=True)
class TransportResult:
    status: ResultStatus
    initiated: bool
    returncode: int | None = None
    stdout: bytes = b""
    permission_denied: bool = False
    stderr_present: bool = False
    stderr_anomalous: bool = False
    admission_failed: bool = False
    resume_failed: bool = False

    @property
    def exited_ok(self) -> bool:
        return self.status is ResultStatus.EXITED and self.returncode == 0


class AdbTransport(Protocol):
    def run_host(
        self,
        args: Sequence[str],
        *,
        timeout_seconds: float,
        cancel: CancelToken,
        output_limit: int = HOST_OUTPUT_LIMIT,
    ) -> TransportResult: ...

    def run_device(
        self,
        serial: str,
        args: Sequence[str],
        *,
        timeout_seconds: float,
        cancel: CancelToken,
        output_limit: int = DEVICE_OUTPUT_LIMIT,
    ) -> TransportResult: ...

    def verify_trust(self) -> None: ...


def safe_child_env(parent: dict[str, str] | None = None) -> dict[str, str]:
    """Allow only OS process essentials; target selectors and trace variables cannot cross."""
    source = os.environ if parent is None else parent
    names = (
        "SystemRoot",
        "SYSTEMROOT",
        "WINDIR",
        "ComSpec",
        "TEMP",
        "TMP",
        "USERPROFILE",
        "HOMEDRIVE",
        "HOMEPATH",
        "APPDATA",
        "LOCALAPPDATA",
        "NUMBER_OF_PROCESSORS",
        "OS",
        "PROCESSOR_ARCHITECTURE",
        "HOME",
        "LANG",
        "LC_ALL",
    )
    clean = {name: source[name] for name in names if name in source}
    # This documented USB key lookup is retained so normal USB authorization keeps working.
    if "ADB_VENDOR_KEYS" in source:
        clean["ADB_VENDOR_KEYS"] = source["ADB_VENDOR_KEYS"]
    return clean


def pinned_binary_is_trusted(path: Path) -> bool:
    try:
        stat = path.stat()
        if not path.is_file() or stat.st_size != PINNED_ADB_SIZE:
            return False
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest() == PINNED_ADB_SHA256
    except OSError:
        return False


class SubprocessAdbTransport:
    """Structured argv plus bounded pipes.

    The production context always supplies the fixed Windows path and frozen pin. The explicit
    constructor seam is used only when a test composition root supplies a fake executable.
    """

    def __init__(
        self,
        program: Path,
        *,
        leading_args: Sequence[str] = (),
        required_hash: str | None = None,
        clock: Clock | None = None,
    ) -> None:
        self._program = str(program)
        self._leading_args = tuple(leading_args)
        self._required_hash = required_hash
        self._clock = clock or SystemClock()
        self._popen_admission: Callable[[], None] | None = None
        self._popen_resume_commit: Callable[[], None] | None = None

    def set_popen_admission(self, callback: Callable[[], None] | None) -> None:
        """Install the pre-resume gate that confirms durable admission."""
        self._popen_admission = callback

    def set_popen_resume_commit(self, callback: Callable[[], None] | None) -> None:
        """Install the post-resume commit for the actual dispatch fact."""
        self._popen_resume_commit = callback

    @staticmethod
    def _close_gate_fd(descriptor: int) -> tuple[bool, bool]:
        """Close one gate descriptor even if its first close is interrupted."""
        try:
            os.close(descriptor)
            return True, False
        except BaseException:
            try:
                _ORIGINAL_OS_CLOSE(descriptor)
                return True, True
            except OSError as exc:
                return exc.errno == errno.EBADF, True
            except BaseException:
                return False, True

    def verify_trust(self) -> None:
        if self._required_hash is None:
            return
        if self._program != str(WINDOWS_ADB_PATH):
            raise AdbTrustError("fixed program")
        if not pinned_binary_is_trusted(WINDOWS_ADB_PATH):
            raise AdbTrustError("pin mismatch")
        if self._required_hash != PINNED_ADB_SHA256:
            raise AdbTrustError("pin mismatch")

    @staticmethod
    def _validate_device_args(serial: str, args: Sequence[str]) -> tuple[str, ...]:
        if not valid_serial(serial):
            raise ValueError("invalid serial")
        items = tuple(args)
        if not items or any(item in ("-d", "-e", "-a") for item in items):
            raise ValueError("invalid device command")
        return items

    @staticmethod
    def _validate_host_args(args: Sequence[str]) -> tuple[str, ...]:
        items = tuple(args)
        if items not in (("version",), ("devices", "-l")):
            raise ValueError("invalid host command")
        return items

    def run_host(
        self,
        args: Sequence[str],
        *,
        timeout_seconds: float,
        cancel: CancelToken,
        output_limit: int = HOST_OUTPUT_LIMIT,
    ) -> TransportResult:
        validated = self._validate_host_args(args)
        return self._run(validated, timeout_seconds, cancel, output_limit)

    def run_device(
        self,
        serial: str,
        args: Sequence[str],
        *,
        timeout_seconds: float,
        cancel: CancelToken,
        output_limit: int = DEVICE_OUTPUT_LIMIT,
    ) -> TransportResult:
        validated = self._validate_device_args(serial, args)
        return self._run(("-s", serial, *validated), timeout_seconds, cancel, output_limit)

    def _run(
        self,
        adb_args: tuple[str, ...],
        timeout_seconds: float,
        cancel: CancelToken,
        output_limit: int,
    ) -> TransportResult:
        if cancel.is_cancelled():
            return TransportResult(ResultStatus.CANCELLED, initiated=False)
        try:
            self.verify_trust()
        except AdbTrustError:
            return TransportResult(ResultStatus.LAUNCH_ERROR, initiated=False)
        # Sample cooperative cancellation at the actual Popen boundary.
        if cancel.is_cancelled():
            return TransportResult(ResultStatus.CANCELLED, initiated=False)
        argv = [self._program, *self._leading_args, *adb_args]
        admission = self._popen_admission
        resume_commit = self._popen_resume_commit
        popen_kwargs: dict[str, object] = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "shell": False,
            "close_fds": True,
            "env": safe_child_env(),
        }
        gate_write: int | None = None
        gate_read: int | None = None
        gate_read_interrupted = False
        gate_read_closed = True
        if admission is not None and os.name == "nt":
            popen_kwargs["creationflags"] = 0x00000004  # CREATE_SUSPENDED
        elif admission is not None:
            gate_read, gate_write = os.pipe()
            def keep_gate_fd() -> None:
                os.dup2(gate_read, 3)
            argv = [
                "/bin/sh", "-c",
                'IFS= read -r _ <&3 || exit 125; exec "$@"',
                "adbflow-popen-gate", *argv,
            ]
            popen_kwargs["pass_fds"] = (gate_read,)
            popen_kwargs["preexec_fn"] = keep_gate_fd
        try:
            proc = subprocess.Popen(argv, **popen_kwargs)
        except BaseException:
            # Exception text may contain arbitrary paths or encoded input and is discarded.
            if gate_read is not None:
                self._close_gate_fd(gate_read)
                gate_read = None
            if gate_write is not None:
                self._close_gate_fd(gate_write)
                gate_write = None
            return TransportResult(ResultStatus.LAUNCH_ERROR, initiated=False)
        finally:
            if gate_read is not None:
                gate_read_closed, gate_read_interrupted = self._close_gate_fd(gate_read)

        if gate_read_interrupted or not gate_read_closed:
            if gate_write is not None:
                self._close_gate_fd(gate_write)
            self._discard_unresumed(proc)
            return TransportResult(
                ResultStatus.NOT_STARTED, initiated=False, admission_failed=True,
            )

        # A cancellation may arrive while Popen is returning. Recheck before
        # admission, gate write, or NtResumeProcess can resume the child.
        if admission is not None and cancel.is_cancelled():
            if gate_write is not None:
                self._close_gate_fd(gate_write)
            self._discard_unresumed(proc)
            return TransportResult(ResultStatus.CANCELLED, initiated=False)

        if admission is not None:
            gate_confirmed = False
            try:
                admission()
                gate_confirmed = True
            except BaseException:
                gate_confirmed = False
            if not gate_confirmed:
                if gate_write is not None:
                    self._close_gate_fd(gate_write)
                self._discard_unresumed(proc)
                return TransportResult(ResultStatus.NOT_STARTED, initiated=False, admission_failed=True)
            # Admission persistence can block. Cancel observed after it returns
            # still takes priority over opening the gate / resuming the child.
            if cancel.is_cancelled():
                if gate_write is not None:
                    self._close_gate_fd(gate_write)
                self._discard_unresumed(proc)
                return TransportResult(ResultStatus.CANCELLED, initiated=False)
            resumed = False
            partial_gate_write = False
            if gate_write is not None:
                gate_written = 0
                try:
                    count = os.write(gate_write, b"1\n")
                    if type(count) is int:
                        gate_written = count
                except BaseException:
                    gate_written = 0
                finally:
                    self._close_gate_fd(gate_write)
                resumed = gate_written == 3
                partial_gate_write = 0 < gate_written < 3
            else:
                try:
                    ntdll = ctypes.WinDLL("ntdll")
                    ntdll.NtResumeProcess.argtypes = (ctypes.c_void_p,)
                    ntdll.NtResumeProcess.restype = ctypes.c_long
                    status = ntdll.NtResumeProcess(ctypes.c_void_p(proc._handle))
                    resumed = status == 0
                except BaseException:
                    resumed = False
            if not resumed:
                self._discard_unresumed(proc)
                if partial_gate_write:
                    # Bytes reached the gate pipe, so execution can no longer
                    # be excluded without observing the child. Keep this
                    # ambiguous path conservative; zero-byte failures remain
                    # pre-dispatch below.
                    return TransportResult(ResultStatus.LAUNCH_ERROR, initiated=True)
                return TransportResult(
                    ResultStatus.NOT_STARTED, initiated=False, resume_failed=True,
                )
            # OS execution has now begun. A persistence fault here cannot turn
            # that fact back into pre-dispatch; workflow retains OUTCOME_UNKNOWN.
            if resume_commit is not None:
                try:
                    resume_commit()
                except BaseException:
                    pass

        out_box: dict[str, object] = {}
        err_box: dict[str, object] = {}
        stdout_thread = threading.Thread(
            target=self._drain, args=(proc.stdout, output_limit, True, out_box), daemon=True
        )
        stderr_thread = threading.Thread(
            target=self._drain, args=(proc.stderr, 4096, False, err_box), daemon=True
        )
        stdout_thread.start()
        stderr_thread.start()

        started = self._clock.monotonic()
        interrupted: ResultStatus | None = None
        while proc.poll() is None:
            if cancel.is_cancelled():
                interrupted = ResultStatus.CANCELLED
                break
            if self._clock.monotonic() - started >= timeout_seconds:
                interrupted = ResultStatus.TIMEOUT
                break
            self._clock.sleep(0.01)
        if interrupted is not None:
            self._stop_process(proc)
        stdout_thread.join(timeout=2.0)
        stderr_thread.join(timeout=2.0)
        if proc.poll() is None:
            self._stop_process(proc)
            stdout_thread.join(timeout=1.0)
            stderr_thread.join(timeout=1.0)
            interrupted = interrupted or ResultStatus.TIMEOUT

        overflow = bool(out_box.get("overflow", False))
        permission = bool(out_box.get("permission", False) or err_box.get("permission", False))
        stderr_present = bool(err_box.get("present", False))
        stderr_anomalous = bool(err_box.get("anomalous", False))
        if interrupted is not None:
            return TransportResult(
                interrupted, initiated=True, stdout=b"",
                permission_denied=permission, stderr_present=stderr_present,
                stderr_anomalous=stderr_anomalous,
            )
        if overflow:
            return TransportResult(
                ResultStatus.OUTPUT_LIMIT, initiated=True, returncode=proc.returncode,
                stdout=b"", permission_denied=permission, stderr_present=stderr_present,
                stderr_anomalous=stderr_anomalous,
            )
        return TransportResult(
            ResultStatus.EXITED, initiated=True, returncode=proc.returncode,
            stdout=bytes(out_box.get("data", b"")), permission_denied=permission,
            stderr_present=stderr_present,
            stderr_anomalous=stderr_anomalous,
        )

    @staticmethod
    def _drain(pipe: object, limit: int, collect: bool, box: dict[str, object]) -> None:
        data = bytearray()
        overflow = False
        present = False
        permission = False
        anomalous = False
        rolling = bytearray()
        try:
            while True:
                chunk = pipe.read(4096)  # type: ignore[attr-defined]
                if not chunk:
                    break
                present = True
                combined = (bytes(rolling[-48:]) + chunk).lower()
                if any(marker in combined for marker in _PERMISSION_MARKERS):
                    permission = True
                if not collect and any(marker in combined for marker in _ANOMALOUS_STDERR_MARKERS):
                    anomalous = True
                rolling = bytearray(chunk[-64:])
                if collect:
                    if len(data) + len(chunk) > limit:
                        overflow = True
                    elif not overflow:
                        data.extend(chunk)
        except Exception:
            pass
        finally:
            try:
                pipe.close()  # type: ignore[attr-defined]
            except Exception:
                pass
        box.update(data=bytes(data), overflow=overflow, present=present, permission=permission, anomalous=anomalous)

    @staticmethod
    def _stop_process(proc: subprocess.Popen[bytes]) -> None:
        try:
            proc.terminate()
        except BaseException:
            pass

    @staticmethod
    def _close_streams(proc: subprocess.Popen[bytes]) -> None:
        for stream in (proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except BaseException:
                    pass
        try:
            proc.kill()
        except BaseException:
            pass
        try:
            proc.wait(timeout=1.0)
        except BaseException:
            pass

    @classmethod
    def _discard_unresumed(cls, proc: subprocess.Popen[bytes]) -> None:
        """Best-effort cleanup that cannot be bypassed by a pre-resume BaseException."""
        try:
            cls._stop_process(proc)
        except BaseException:
            pass
        try:
            cls._close_streams(proc)
        except BaseException:
            pass


def production_transport() -> SubprocessAdbTransport:
    return SubprocessAdbTransport(WINDOWS_ADB_PATH, required_hash=PINNED_ADB_SHA256)

