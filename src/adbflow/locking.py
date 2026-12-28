"""Canonical per-device locks: process mutex plus kernel-held OS lock, no PID/TTL ownership."""

from __future__ import annotations

import ctypes
import os
import stat
import threading
from dataclasses import dataclass
from pathlib import Path

from .clock import Clock, SystemClock
from .redaction import canonical_device_key
from .state import SecureStateRoot


class DeviceLocked(Exception):
    pass


class LockInfrastructureError(Exception):
    pass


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


class _PosixFileLock:
    def try_acquire(self, path: Path) -> _OsHandle | None:
        import fcntl
        descriptor = os.open(
            path,
            os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise LockInfrastructureError("lock object type")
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


class ExclusiveDeviceLock:
    def __init__(self, manager: "CanonicalLockManager", key: str, process_lock: threading.Lock, os_handle: _OsHandle) -> None:
        self._manager = manager
        self._key = key
        self._process_lock = process_lock
        self._os_handle = os_handle
        self._released = False
        self._release_attempted = False

    @property
    def device_key(self) -> str:
        return self._key

    def release(self) -> None:
        if self._released:
            return
        if self._release_attempted:
            raise LockInfrastructureError("cleanup ownership uncertain")
        self._release_attempted = True
        try:
            self._manager._os_lock.release(self._os_handle)
        except Exception as exc:
            # Do not release the process mutex when OS ownership/cleanup is uncertain.
            raise LockInfrastructureError("cleanup ownership uncertain") from exc
        try:
            self._process_lock.release()
        except Exception as exc:
            raise LockInfrastructureError("process lock cleanup") from exc
        self._released = True

    def assert_owned(self) -> None:
        if (
            self._released
            or self._release_attempted
            or not self._process_lock.locked()
        ):
            raise LockInfrastructureError("lock ownership lost")

    def __enter__(self) -> "ExclusiveDeviceLock":
        return self

    def __exit__(self, *_args: object) -> None:
        self.release()


class CanonicalLockManager:
    def __init__(self, state: SecureStateRoot, clock: Clock | None = None) -> None:
        self._state = state
        self._directory = state.directory("locks")
        self._clock = clock or SystemClock()
        self._os_lock = _WindowsFileLock() if os.name == "nt" else _PosixFileLock()

    def acquire(self, serial: str, wait_ms: int = 0) -> ExclusiveDeviceLock:
        key = canonical_device_key(serial)
        local = _process_lock(key)
        deadline = self._clock.monotonic() + wait_ms / 1000.0
        while True:
            if local.acquire(blocking=False):
                handle: _OsHandle | None = None
                try:
                    path = self._state.lock_path(key)
                    handle = self._os_lock.try_acquire(path)
                except Exception:
                    local.release()
                    raise
                if handle is not None:
                    try:
                        self._state.lock_path(key)
                    except Exception:
                        try:
                            self._os_lock.release(handle)
                        except Exception:
                            pass
                        else:
                            local.release()
                        raise
                    return ExclusiveDeviceLock(self, key, local, handle)
                local.release()
            if self._clock.monotonic() >= deadline:
                raise DeviceLocked()
            self._clock.sleep(min(0.02, max(0.0, deadline - self._clock.monotonic())))

