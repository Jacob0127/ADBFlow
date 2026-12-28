from __future__ import annotations

import tempfile
import threading
import time
import unittest
from pathlib import Path

from adbflow.clock import CancelToken
from adbflow.intents import IntentStore
from adbflow.locking import CanonicalLockManager, LockInfrastructureError
from adbflow.state import SecureStateRoot, StateSecurityError
from adbflow.transport import ResultStatus, SubprocessAdbTransport

from tests.helpers import FakeClock, ok
from tests.p0_harness import (
    CR_SERIAL, FAKE_ADB, FaultIntentStore, Gate, OnceFailingRelease,
    ProcessFixtureBuilder, make_p0_harness, marker_events,
)


class ProcessFixtureTests(unittest.TestCase):
    def make_transport(self, builder: ProcessFixtureBuilder) -> SubprocessAdbTransport:
        fixture = builder.write()
        return SubprocessAdbTransport(Path(__import__("sys").executable), leading_args=(str(FAKE_ADB), str(fixture)))

    def test_raw_bytes_and_chunked_stdout_preserved(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-p0-harness-") as temporary:
            builder = ProcessFixtureBuilder(Path(temporary))
            chunks = [b"\xff\x00partial", b"-second\r\n"]
            builder.add(["version"], stdout_chunks=chunks, stderr=b"\x80raw", chunk_delay=0.005)
            result = self.make_transport(builder).run_host(["version"], timeout_seconds=2.0, cancel=CancelToken())
            self.assertEqual(b"".join(chunks), b"\xff\x00partial-second\r\n")
            self.assertEqual(result.status, ResultStatus.EXITED)
            self.assertTrue(result.initiated)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"".join(chunks))
            self.assertTrue(result.stderr_present)

    def test_permission_marker_crosses_chunk_boundary(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-p0-harness-") as temporary:
            builder = ProcessFixtureBuilder(Path(temporary))
            chunks = [b"prefix Permi", b"ssion Denial suffix"]
            builder.add(["devices", "-l"], stdout_chunks=chunks, chunk_delay=0.005)
            result = self.make_transport(builder).run_host(["devices", "-l"], timeout_seconds=2.0, cancel=CancelToken())
            self.assertEqual(result.status, ResultStatus.EXITED)
            self.assertEqual(result.stdout, b"prefix Permission Denial suffix")
            self.assertTrue(result.permission_denied)

    def test_blocked_partial_response_times_out_without_partial_pass(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-p0-harness-") as temporary:
            builder = ProcessFixtureBuilder(Path(temporary))
            builder.add(["version"], stdout_chunks=[b"partial-prefix"], trailing_sleep=5.0)
            started = time.monotonic()
            result = self.make_transport(builder).run_host(["version"], timeout_seconds=0.12, cancel=CancelToken())
            elapsed = time.monotonic() - started
            self.assertEqual(result.status, ResultStatus.TIMEOUT)
            self.assertTrue(result.initiated)
            self.assertEqual(result.stdout, b"")
            self.assertLess(elapsed, 2.0)

    def test_cancel_during_blocked_process_is_initiated_cancel(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-p0-harness-") as temporary:
            builder = ProcessFixtureBuilder(Path(temporary))
            builder.add(["version"], sleep=5.0)
            token = CancelToken()

            def cancel_soon() -> None:
                time.sleep(0.06)
                token.cancel()

            caller = threading.Thread(target=cancel_soon, daemon=True)
            caller.start()
            result = self.make_transport(builder).run_host(["version"], timeout_seconds=2.0, cancel=token)
            caller.join(timeout=1.0)
            self.assertEqual(result.status, ResultStatus.CANCELLED)
            self.assertTrue(result.initiated)
            self.assertEqual(result.stdout, b"")

    def test_grandchild_holds_pipe_until_exit_markers_then_releases(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-p0-harness-") as temporary:
            builder = ProcessFixtureBuilder(Path(temporary))
            builder.add(
                ["version"], stdout=b"held-prefix", hold_stdout=1.75,
                exit_marker="parent-exited", grandchild_exit_marker="grandchild-released",
            )
            started = time.monotonic()
            result = self.make_transport(builder).run_host(["version"], timeout_seconds=4.0, cancel=CancelToken())
            elapsed = time.monotonic() - started
            events = marker_events(builder.marker_path)
            deadline = time.monotonic() + 0.75
            while "grandchild-released" not in events and time.monotonic() < deadline:
                time.sleep(0.02)
                events = marker_events(builder.marker_path)
            self.assertEqual(result.status, ResultStatus.EXITED)
            self.assertTrue(result.initiated)
            self.assertEqual(result.stdout, b"held-prefix")
            self.assertGreaterEqual(elapsed, 1.5)
            self.assertEqual(events, ["parent-exited", "grandchild-released"])


class BarrierAndFaultTests(unittest.TestCase):
    def test_cli_barrier_pauses_and_resumes_in_process_call(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        gate = Gate()

        def blocked(serial, args, cancel):
            if not gate.enter(timeout=5.0):
                raise RuntimeError("barrier timeout")
            return ok("device\n")

        harness.transport.always("get-state", blocked)
        observed: dict[str, object] = {}

        def call() -> None:
            observed["result"] = harness.cli(["check", "--serial", CR_SERIAL])

        worker = threading.Thread(target=call, daemon=True)
        worker.start()
        self.assertTrue(gate.wait_reached(timeout=2.0))
        self.assertTrue(worker.is_alive())
        gate.release()
        worker.join(timeout=5.0)
        self.assertFalse(worker.is_alive())
        rc, envelope, _, stderr = observed["result"]  # type: ignore[assignment]
        self.assertEqual(rc, 0)
        self.assertEqual(envelope["reason_code"], "DEVICE_BASELINE_VERIFIED")
        self.assertEqual(stderr, "")

    def test_intent_store_one_shot_faults_are_observable_and_temporary(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-p0-fault-") as temporary:
            root = SecureStateRoot(Path(temporary))
            clock = FakeClock()
            store = FaultIntentStore(root, fault="mark_dispatched")
            record = store.arm("cr-harness-only-key", clock.now())
            with self.assertRaises(StateSecurityError):
                store.mark_dispatched(record)
            pending = store.pending("cr-harness-only-key")
            self.assertEqual(pending and pending["intent_id"], record["intent_id"])
            self.assertEqual(pending and pending["phase"], "armed")
            dispatched = store.mark_dispatched(record)
            self.assertEqual(dispatched["phase"], "dispatched")

            store.fault = "archive"
            with self.assertRaises(StateSecurityError):
                store.archive(dispatched, "rejected")
            still_pending = store.pending("cr-harness-only-key")
            self.assertEqual(still_pending and still_pending["intent_id"], record["intent_id"])
            store.archive(dispatched, "rejected")
            self.assertIsNone(IntentStore(root).pending("cr-harness-only-key"))

    def test_lock_release_fault_is_one_shot_and_recovers_handle(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-p0-fault-") as temporary:
            root = SecureStateRoot(Path(temporary))
            manager = CanonicalLockManager(root, FakeClock())
            manager._os_lock = OnceFailingRelease(manager._os_lock)  # noqa: SLF001
            with self.assertRaises(LockInfrastructureError):
                with manager.acquire(CR_SERIAL, 0):
                    pass
            second = manager.acquire(CR_SERIAL, 0)
            second.release()


if __name__ == "__main__":
    unittest.main()
