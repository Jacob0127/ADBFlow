from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from adbflow.clock import SystemClock
from adbflow.intents import IntentStore
from adbflow.locking import CanonicalLockManager, DeviceLocked
from adbflow.redaction import canonical_device_key
from adbflow.state import SecureStateRoot
from tests.helpers import SERIAL, OTHER_SERIAL


WORKER = r"""
import sys, time
from datetime import datetime, timezone
from pathlib import Path
from adbflow.state import SecureStateRoot
from adbflow.locking import CanonicalLockManager
from adbflow.intents import IntentStore
from adbflow.redaction import canonical_device_key
root = SecureStateRoot(Path(sys.argv[1]))
serial = sys.argv[2]
with CanonicalLockManager(root).acquire(serial):
    if sys.argv[3] == 'intent':
        IntentStore(root).arm(
            canonical_device_key(serial), datetime.now(timezone.utc),
            {"device_ref": "d" * 64, "alias": "device-0123456789", "masked_serial": "[REDACTED_HMAC_0123456789abcdef]",
             "transport": "usb", "model": None, "identity_verified": False},
        )
    print('READY', flush=True)
    time.sleep(30)
"""


class CanonicalLockTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="adbflow-lock-g1-")
        self.addCleanup(self.temp.cleanup)
        self.root = SecureStateRoot(Path(self.temp.name))
        self.manager = CanonicalLockManager(self.root, SystemClock())

    def start_worker(self, serial: str, mode: str = "plain") -> subprocess.Popen[str]:
        env = os.environ.copy()
        source = Path(__file__).resolve().parents[1] / "src"
        env["PYTHONPATH"] = str(source) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        child = subprocess.Popen(
            [sys.executable, "-c", WORKER, self.temp.name, serial, mode],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, env=env,
        )
        self.addCleanup(self._stop_child, child)
        assert child.stdout is not None
        ready = child.stdout.readline().strip()
        if ready != "READY":
            error = child.stderr.read() if child.stderr else ""
            self.fail("lock worker failed to become ready: " + error[-500:])
        return child

    @staticmethod
    def _stop_child(child: subprocess.Popen[str]) -> None:
        if child.poll() is None:
            child.kill()
        child.wait(timeout=5)
        for stream in (child.stdout, child.stderr):
            if stream:
                stream.close()

    def test_f10_same_process_mutex_second_manager_is_blocked(self) -> None:
        second = CanonicalLockManager(self.root, SystemClock())
        with self.manager.acquire(SERIAL):
            with self.assertRaises(DeviceLocked):
                second.acquire(SERIAL)

    def test_f10_cross_process_contention_and_kill_release(self) -> None:
        child = self.start_worker(SERIAL)
        with self.assertRaises(DeviceLocked):
            self.manager.acquire(SERIAL)
        child.kill()
        child.wait(timeout=5)
        with self.manager.acquire(SERIAL) as lock:
            self.assertEqual(lock.device_key, canonical_device_key(SERIAL))
        lock_file = self.root.directory("locks") / f"{canonical_device_key(SERIAL)}.lock"
        self.assertTrue(lock_file.exists())
        self.assertNotIn(SERIAL, lock_file.name)

    def test_f10_strong_kill_preserves_pending_intent_and_allows_only_lock_reacquire(self) -> None:
        key = canonical_device_key(SERIAL)
        child = self.start_worker(SERIAL, "intent")
        with self.assertRaises(DeviceLocked):
            self.manager.acquire(SERIAL)
        child.kill()
        child.wait(timeout=5)
        with self.manager.acquire(SERIAL):
            pending = IntentStore(self.root).pending(key)
            self.assertIsNotNone(pending)
            self.assertEqual(pending["phase"], "armed")
        self.assertIsNotNone(IntentStore(self.root).pending(key))

    def test_f11_different_canonical_identities_run_concurrently(self) -> None:
        child = self.start_worker(OTHER_SERIAL)
        with self.manager.acquire(SERIAL) as lock:
            self.assertEqual(lock.device_key, canonical_device_key(SERIAL))
            self.assertIsNone(child.poll())
        self.assertIsNone(child.poll())

    def test_f10_bounded_wait_succeeds_after_holder_releases(self) -> None:
        release = threading.Event()
        entered = threading.Event()
        def holder() -> None:
            with self.manager.acquire(SERIAL):
                entered.set()
                release.wait(1.0)
        thread = threading.Thread(target=holder, daemon=True)
        thread.start()
        self.assertTrue(entered.wait(1.0))
        def release_soon() -> None:
            time.sleep(0.04)
            release.set()
        threading.Thread(target=release_soon, daemon=True).start()
        with self.manager.acquire(SERIAL, wait_ms=1000):
            thread.join(timeout=1.0)
            self.assertFalse(thread.is_alive())

    def test_f16_bounded_wait_timeout_is_device_locked(self) -> None:
        with self.manager.acquire(SERIAL):
            with self.assertRaises(DeviceLocked):
                CanonicalLockManager(self.root, SystemClock()).acquire(SERIAL, wait_ms=20)


if __name__ == "__main__":
    unittest.main()
