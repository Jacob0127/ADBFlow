"""Canonical per-device locks: process mutex plus kernel-held OS lock, no PID/TTL ownership."""

from __future__ import annotations

import ctypes
import os
import threading
from uuid import uuid4
from dataclasses import dataclass
from pathlib import Path

from .clock import Clock, SystemClock
from .redaction import canonical_device_key
from .state import SecureStateRoot


class DeviceLocked(Exception):
    pass


class LockInfrastructureError(Exception):
    pass


class LockOwnershipLost(LockInfrastructureError):
    """The held handle or local fence no longer proves ownership."""


class LockReleaseError(LockInfrastructureError):
    """Cleanup failed; ownership is conservatively treated as uncertain."""


_REGISTRY_GUARD = threading.Lock()
_PROCESS_LOCKS: dict[str, threading.Lock] = {}


def _process_lock(key: str) -> threading.Lock:
    with _REGISTRY_GUARD:
        return _PROCESS_LOCKS.setdefault(key, threading.Lock())


@dataclass(frozen=True)
class _OsHandle:
    value: int | None = None


class _WindowsFileLock:
    def try_acquire(self, path: Path) -> _OsHandle | None:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateFileW.argtypes = (
            ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
            ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
        )
        kernel32.CreateFileW.restype = ctypes.c_void_p
        kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
        kernel32.CloseHandle.restype = ctypes.c_int
        handle = kernel32.CreateFileW(
            str(path), 0x80000000 | 0x40000000, 0,
            None, 4, 0x80 | 0x00200000, None,
        )
        invalid = ctypes.c_void_p(-1).value
        if handle is None or handle == invalid:
            error = ctypes.get_last_error()
            if error in (5, 32, 33):
                return None
            raise LockInfrastructureError("os lock")
        return _OsHandle(int(handle))

    def release(self, handle: _OsHandle) -> None:
        if handle.value is None:
            return
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
        kernel32.CloseHandle.restype = ctypes.c_int
        if not kernel32.CloseHandle(ctypes.c_void_p(handle.value)):
            raise LockInfrastructureError("os release")

    def is_valid(self, handle: _OsHandle) -> bool:
        if handle.value is None:
            return False
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetHandleInformation.argtypes = (
            ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32),
        )
        kernel32.GetHandleInformation.restype = ctypes.c_int
        flags = ctypes.c_uint32()
        return bool(kernel32.GetHandleInformation(ctypes.c_void_p(handle.value), ctypes.byref(flags)))


class _PosixFileLock:
    def try_acquire(self, path: Path) -> _OsHandle | None:
        import fcntl
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(descriptor)
            return None
        except Exception as exc:
            os.close(descriptor)
            raise LockInfrastructureError("os lock") from exc
        return _OsHandle(descriptor)

    def release(self, handle: _OsHandle) -> None:
        if handle.value is None:
            return
        descriptor = handle.value
        try:
            import fcntl
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        finally:
            os.close(descriptor)

    def is_valid(self, handle: _OsHandle) -> bool:
        if handle.value is None:
            return False
        try:
            import fcntl
            flags = fcntl.fcntl(handle.value, fcntl.F_GETFD)
            return flags >= 0
        except OSError:
            return False


class ExclusiveDeviceLock:
    def __init__(self, manager: "CanonicalLockManager", key: str, process_lock: threading.Lock, os_handle: _OsHandle) -> None:
        self._manager = manager
        self._key = key
        self._process_lock = process_lock
        self._os_handle = os_handle
        self._released = False
        self._fence = uuid4().hex

    @property
    def device_key(self) -> str:
        return self._key

    @property
    def fence(self) -> str:
        return self._fence

    def assert_owned(self, expected_key: str | None = None) -> None:
        if (
            self._released
            or expected_key is not None
            and expected_key != self._key
            or len(self._fence) != 32
            or not self._manager._os_lock.is_valid(self._os_handle)
        ):
            raise LockOwnershipLost("lock ownership or fence")

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        try:
            self._manager._os_lock.release(self._os_handle)
        except Exception as exc:
            self._manager._record_release_failure(self._key)
            raise LockReleaseError("lock release") from exc
        finally:
            self._process_lock.release()

    def __enter__(self) -> "ExclusiveDeviceLock":
        return self

    def __exit__(self, exc_type: object, exc: object, _traceback: object) -> bool:
        try:
            self.release()
        except LockReleaseError:
            # A cleanup fault cannot replace an already committed body result.
            # If the body itself raised, that product exception remains primary.
            return exc is None
        return False


class CanonicalLockManager:
    def __init__(self, state: SecureStateRoot, clock: Clock | None = None) -> None:
        self._directory = state.directory("locks")
        self._clock = clock or SystemClock()
        self._os_lock = _WindowsFileLock() if os.name == "nt" else _PosixFileLock()
        self._cleanup_faults: dict[str, dict[str, bool]] = {}
        self._uncertain: set[str] = set()
        self._quarantine_handles: dict[str, _OsHandle] = {}

    def pop_cleanup_faults(self, key: str) -> dict[str, bool]:
        return self._cleanup_faults.pop(key, {})

    def _record_release_failure(self, key: str) -> None:
        self._cleanup_faults[key] = {
            "lock_release_failed": True,
            "lock_ownership_lost": True,
        }
        self._uncertain.add(key)
        if key not in self._quarantine_handles:
            # A still-live handle already blocks every process. If the old
            # handle was invalid, retain a fresh exclusive OS handle instead.
            try:
                candidate = self._os_lock.try_acquire(self._directory / f"{key}.lock")
            except Exception:
                candidate = None
            if candidate is not None:
                self._quarantine_handles[key] = candidate

    def acquire(self, serial: str, wait_ms: int = 0) -> ExclusiveDeviceLock:
        return self.acquire_key(canonical_device_key(serial), wait_ms)

    def acquire_key(self, key: str, wait_ms: int = 0) -> ExclusiveDeviceLock:
        if len(key) != 64 or any(ch not in "0123456789abcdef" for ch in key):
            raise LockInfrastructureError("canonical lock key")
        if key in self._uncertain:
            raise LockInfrastructureError("uncertain previous ownership")
        local = _process_lock(key)
        path = self._directory / f"{key}.lock"
        deadline = self._clock.monotonic() + wait_ms / 1000.0
        while True:
            if local.acquire(blocking=False):
                handle: _OsHandle | None = None
                try:
                    handle = self._os_lock.try_acquire(path)
                except Exception:
                    local.release()
                    raise
                if handle is not None:
                    return ExclusiveDeviceLock(self, key, local, handle)
                local.release()
            if self._clock.monotonic() >= deadline:
                raise DeviceLocked()
            self._clock.sleep(min(0.02, max(0.0, deadline - self._clock.monotonic())))

