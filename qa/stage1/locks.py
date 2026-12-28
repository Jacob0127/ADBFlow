"""Per-device QA lock proof using an OS-held byte-range/file lock.

The lock file never stores ownership in a PID or payload. The OS releases the
lock when the owning process exits or is killed; a stale file may remain and is
reused safely.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import threading
import time
from typing import Any

from .fixtures import EventJournal, VirtualClock

if __import__("os").name == "nt":
    import msvcrt
else:  # pragma: no cover - current QA host is Windows
    import fcntl


class DeviceLocked(Exception):
    """The canonical device lock is held by another thread or process."""


def canonical_lock_key(namespace: str, transport_kind: str, exact_serial: str) -> str:
    """Return the frozen adbflow.lock.v1 key for exact serial bytes.

    The QA lock directory is the namespace boundary; the frozen key itself has
    no QA namespace prefix. Serial bytes have no trim, case fold, Unicode
    normalization, alias substitution, or transport-id component.
    """

    domain = b"adbflow.lock.v1:" + transport_kind.encode("ascii") + b":"
    return hashlib.sha256(domain + exact_serial.encode("utf-8")).hexdigest() + ".lock"


def canonical_device_key(exact_serial: str) -> str:
    return canonical_lock_key("", "usb", exact_serial).removesuffix(".lock")


@dataclass
class LockLease:
    manager: "DeviceLockManager"
    path: Path
    serial: str
    file_handle: Any
    released: bool = False

    def release(self) -> None:
        if self.released:
            return
        self.released = True
        try:
            self.file_handle.seek(0)
            if __import__("os").name == "nt":
                msvcrt.locking(self.file_handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:  # pragma: no cover
                fcntl.flock(self.file_handle.fileno(), fcntl.LOCK_UN)
        finally:
            self.file_handle.close()
            self.manager._release_process_lock(self.path)
            if self.manager.journal is not None:
                self.manager.journal.append("lock_release", self.serial)

    def __enter__(self) -> "LockLease":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.release()


class DeviceLockManager:
    """Reentrant-free mutex for threads plus an OS lock across processes."""

    _process_locks: dict[str, threading.Lock] = {}
    _process_guard = threading.Lock()

    def __init__(
        self,
        lock_dir: Path,
        namespace: str,
        *,
        transport_kind: str = "usb",
        journal: EventJournal | None = None,
    ) -> None:
        self.lock_dir = Path(lock_dir)
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        self.namespace = namespace
        self.transport_kind = transport_kind
        self.journal = journal

    def path_for(self, exact_serial: str) -> Path:
        return self.lock_dir / canonical_lock_key(
            self.namespace, self.transport_kind, exact_serial
        )

    @classmethod
    def _process_lock_for(cls, path: Path) -> threading.Lock:
        key = str(path)
        with cls._process_guard:
            lock = cls._process_locks.get(key)
            if lock is None:
                lock = threading.Lock()
                cls._process_locks[key] = lock
            return lock

    def _release_process_lock(self, path: Path) -> None:
        self._process_lock_for(path).release()

    def _try_acquire(self, exact_serial: str) -> LockLease | None:
        path = self.path_for(exact_serial)
        process_lock = self._process_lock_for(path)
        if not process_lock.acquire(blocking=False):
            return None

        handle = None
        try:
            handle = open(path, "a+b")
            handle.seek(0, 2)
            if handle.tell() == 0:
                handle.write(b"\x00")
                handle.flush()
            handle.seek(0)
            if __import__("os").name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:  # pragma: no cover
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return LockLease(self, path, exact_serial, handle)
        except (OSError, PermissionError):
            if handle is not None:
                handle.close()
            process_lock.release()
            return None

    def acquire(
        self,
        exact_serial: str,
        *,
        wait_budget_s: float = 0.0,
        poll_interval_s: float = 0.05,
        clock: VirtualClock | None = None,
        attempts: list[float] | None = None,
    ) -> LockLease:
        if wait_budget_s < 0 or poll_interval_s <= 0:
            raise ValueError("invalid bounded lock wait")

        now = (lambda: clock.now()) if clock is not None else time.monotonic
        sleep = (lambda seconds: clock.sleep(seconds)) if clock is not None else time.sleep
        started = now()
        deadline = started + wait_budget_s
        recorded_attempts = attempts if attempts is not None else []

        while True:
            elapsed = now() - started
            recorded_attempts.append(elapsed)
            if self.journal is not None:
                self.journal.append("lock_try", exact_serial)
            lease = self._try_acquire(exact_serial)
            if lease is not None:
                if self.journal is not None:
                    self.journal.append("lock_acquire", exact_serial)
                return lease

            current = now()
            if current >= deadline:
                if self.journal is not None:
                    self.journal.append("lock_busy", exact_serial)
                raise DeviceLocked(exact_serial)
            remaining = deadline - current
            sleep(min(poll_interval_s, remaining))


def try_acquire_now(
    manager: DeviceLockManager, exact_serial: str
) -> LockLease | None:
    """Non-throwing helper for lightweight lock probes."""

    try:
        return manager.acquire(exact_serial, wait_budget_s=0.0)
    except DeviceLocked:
        return None
