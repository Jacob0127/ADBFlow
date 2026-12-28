"""Child-process helper that holds a real ADB-flow QA device lock until killed.

Invoke with: python -m qa.stage1.lock_holder LOCK_DIR SERIAL
The fixed LOCKED line is a control signal, never product evidence.
"""

from __future__ import annotations

from pathlib import Path
import sys

from .locks import DeviceLockManager


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        return 64
    lock_dir, serial = args
    manager = DeviceLockManager(Path(lock_dir), "qa-cross-process-proof")
    try:
        lease = manager.acquire(serial, wait_budget_s=0.0)
    except Exception:
        print("LOCK_BUSY", flush=True)
        return 20

    try:
        print("LOCKED", flush=True)
        # Wait for an explicit release byte or EOF. The selftest forces a hard
        # process kill to prove the OS, not this Python cleanup block, releases.
        sys.stdin.buffer.read(1)
        return 0
    finally:
        lease.release()


if __name__ == "__main__":
    raise SystemExit(main())
