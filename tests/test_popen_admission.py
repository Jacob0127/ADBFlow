from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from adbflow.auth import AuthorizationStore
from adbflow.certified import CertifiedMatrix
from adbflow.clock import CancelToken, SystemClock
from adbflow.contracts import Request
from adbflow.intents import IntentStore
from adbflow.redaction import canonical_device_key
from adbflow.state import SecureStateRoot, StateSecurityError
from adbflow.transport import ResultStatus, SubprocessAdbTransport
from adbflow.workflow import AdbFlowService
from tests.helpers import SERIAL, SSID, pending_device
from tests.validators import validate_envelope


ROOT = Path(__file__).resolve().parents[1]
FAKE = ROOT / "tests" / "fake_adb.py"
def identity_args() -> list[tuple[list[str], str]]:
    return [
        (["-s", SERIAL, "get-state"], "device\n"),
        (["-s", SERIAL, "shell", "id", "-u"], "2000\n"),
        (["-s", SERIAL, "shell", "getprop", "ro.build.version.sdk"], "34\n"),
        (["-s", SERIAL, "shell", "getprop", "ro.build.version.release"], "14\n"),
        (["-s", SERIAL, "shell", "getprop", "ro.product.manufacturer"], "LabOEM\n"),
        (["-s", SERIAL, "shell", "getprop", "ro.product.brand"], "Lab\n"),
        (["-s", SERIAL, "shell", "getprop", "ro.product.model"], "LabModel\n"),
        (["-s", SERIAL, "shell", "getprop", "ro.product.name"], "LabProduct\n"),
        (["-s", SERIAL, "shell", "getprop", "ro.product.device"], "labdev\n"),
    ]


def write_fixture(path: Path, log: Path, *, mutation_sleep: float = 0.0) -> None:
    responses = [
        {"match": argv, "returncode": 0, "stdout": stdout, "stderr": ""}
        for argv, stdout in identity_args()
    ]
    extras = [
        (["-s", SERIAL, "shell", "cmd", "wifi", "help"], "status\nconnect-network <ssid> open|wpa2\n"),
        (["-s", SERIAL, "shell", "cmd", "wifi", "status"], "Wifi is enabled\nWifiInfo: SSID: <unknown ssid>, IP: /0.0.0.0, Supplicant state: DISCONNECTED\n"),
        (["-s", SERIAL, "shell", "settings", "get", "global", "airplane_mode_on"], "0\n"),
        (["-s", SERIAL, "shell", "settings", "get", "global", "http_proxy"], "null\n"),
        (["-s", SERIAL, "shell", "settings", "get", "global", "global_http_proxy_host"], "null\n"),
        (["-s", SERIAL, "shell", "dumpsys", "connectivity"], "NetworkAgentInfo transports: WIFI\nVPN transport: CLEAR\nCaptive portal: CLEAR\n"),
    ]
    responses.extend(
        {"match": argv, "returncode": 0, "stdout": stdout, "stderr": ""}
        for argv, stdout in extras
    )
    responses.append({
        "match": ["-s", SERIAL, "shell", "cmd", "wifi", "connect-network", SSID, "open"],
        "returncode": 0, "stdout": "Connection initiated\n", "stderr": "", "sleep": mutation_sleep,
    })
    path.write_text(json.dumps({"log_path": str(log), "responses": responses}), encoding="ascii")


def make_real_service(temp: Path, *, mutation_sleep: float = 0.0):
    root = SecureStateRoot(temp / "state")
    clock = SystemClock()
    store = AuthorizationStore(root)
    store.register(
        serial=SERIAL, alias="lab-a", ttl_minutes=60, purpose="phase1-acceptance",
        actions=["check", "wifi_open_apply"],
        observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"},
        now=clock.now(),
    )
    fixture = temp / "fixture.json"
    log = temp / "fake.log"
    write_fixture(fixture, log, mutation_sleep=mutation_sleep)
    transport = SubprocessAdbTransport(Path(sys.executable), leading_args=[str(FAKE), str(fixture)])
    store.approve_open(SERIAL, SSID, "admitted", clock.now())
    service = AdbFlowService(
        transport=transport, clock=clock, state_root=root,
        certified=CertifiedMatrix.for_tests([{"sdk": 34, "oem": "LabOEM"}]),
        cancel=CancelToken(),
    )
    return service, transport, root, log


def apply_request() -> Request:
    return Request("wifi.connect", "apply", serial=SERIAL, target_ssid=SSID, security="open")


def patched_run_then_raise(original, exception):
    def run(serial, args, **kwargs):
        result = original(serial, args, **kwargs)
        if "connect-network" in args:
            raise exception
        return result
    return run


PARENT_WORKER = r"""
import sys
from pathlib import Path
from adbflow.certified import CertifiedMatrix
from adbflow.clock import CancelToken, SystemClock
from adbflow.state import SecureStateRoot
from adbflow.transport import SubprocessAdbTransport
from adbflow.workflow import AdbFlowService
from tests.test_popen_admission import FAKE, apply_request

work = Path(sys.argv[1])
service = AdbFlowService(
    transport=SubprocessAdbTransport(Path(sys.executable), leading_args=[str(FAKE), str(work / "fixture.json")]),
    clock=SystemClock(), state_root=SecureStateRoot(work / "state"),
    certified=CertifiedMatrix.for_tests([{"sdk": 34, "oem": "LabOEM"}]), cancel=CancelToken(),
)
outcome = service.execute(apply_request())
print(outcome.reason.value, flush=True)
"""


def wait_for_connect_log(path: Path, timeout: float = 8.0) -> dict[str, object]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            try:
                value = json.loads(path.read_text(encoding="ascii"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                value = {}
            if "connect-network" in value.get("adb_args", []):
                return value
        time.sleep(0.01)
    raise AssertionError("real fake ADB mutation was not admitted")


class PopenAdmissionTests(unittest.TestCase):
    def test_real_subprocess_gate_persists_before_child_executes(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="adbflow-gate-")
        self.addCleanup(temp.cleanup)
        work = Path(temp.name)
        fixture, log = work / "fixture.json", work / "fake.log"
        write_fixture(fixture, log, mutation_sleep=0.05)
        transport = SubprocessAdbTransport(Path(sys.executable), leading_args=[str(FAKE), str(fixture)])
        transport.set_popen_admission(lambda: self.assertFalse(log.exists()))
        result = transport.run_device(
            SERIAL, ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            timeout_seconds=2.0, cancel=CancelToken(),
        )
        transport.set_popen_admission(None)
        self.assertIs(result.status, ResultStatus.EXITED)
        self.assertTrue(result.initiated)
        self.assertTrue(log.exists())
        self.assertEqual(json.loads(log.read_text(encoding="ascii"))["adb_args"][-5:],
                         ["cmd", "wifi", "connect-network", SSID, "open"])

    def test_real_subprocess_admission_failure_prevents_execution(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="adbflow-gate-fail-")
        self.addCleanup(temp.cleanup)
        work = Path(temp.name)
        fixture, log = work / "fixture.json", work / "fake.log"
        write_fixture(fixture, log)
        transport = SubprocessAdbTransport(Path(sys.executable), leading_args=[str(FAKE), str(fixture)])
        def deny():
            raise RuntimeError("persistence before exec failed")
        transport.set_popen_admission(deny)
        result = transport.run_device(
            SERIAL, ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            timeout_seconds=2.0, cancel=CancelToken(),
        )
        transport.set_popen_admission(None)
        self.assertIs(result.status, ResultStatus.LAUNCH_ERROR)
        self.assertTrue(result.initiated)
        self.assertFalse(log.exists())

    def test_gate_commit_fault_recovers_dispatched_fact_without_child_execution(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="popen-recover-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        original_mark = service.intents.mark_dispatched
        calls = {"count": 0}
        def commit_fault(record, now, *, lock=None):
            calls["count"] += 1
            if calls["count"] <= 2:
                raise RuntimeError("primary persisted dispatch fault")
            return original_mark(record, now, lock=lock)
        with mock.patch.object(service.intents, "mark_dispatched", side_effect=commit_fault):
            outcome = service.execute(apply_request())
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
        self.assertTrue(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        self.assertTrue(env["observations"]["state_commit_failed"])
        pending = service.intents.pending(next(iter([canonical_device_key(SERIAL)])))
        self.assertIsNotNone(pending)
        self.assertEqual(pending["phase"], "dispatched")
        self.assertTrue(pending["write_dispatched"])
        self.assertEqual(pending["intent_id"], env["pending_intent_id"])
        self.assertEqual(pending["original_device"], env["device"])
        self.assertIsNone(pending["verified"])
        self.assertNotIn("connect-network", json.loads(log.read_text(encoding="ascii"))["adb_args"])
        blocked = service.execute(apply_request())
        self.assertEqual(blocked.envelope()["reason_code"], "PENDING_INTENT")

    def test_post_popen_runtime_and_keyboard_exceptions_keep_dispatched_fact(self) -> None:
        for exception in (RuntimeError("post-pop"), KeyboardInterrupt()):
            with self.subTest(exception=type(exception).__name__):
                temp = tempfile.TemporaryDirectory(prefix="post-popen-exc-")
                self.addCleanup(temp.cleanup)
                service, transport, root, log = make_real_service(Path(temp.name))
                original_run = transport.run_device
                with mock.patch.object(transport, "run_device", side_effect=patched_run_then_raise(original_run, exception)):
                    outcome = service.execute(apply_request())
                env = outcome.envelope()
                validate_envelope(env)
                self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
                self.assertTrue(env["write_dispatched"])
                self.assertIsNone(env["verified"])
                self.assertFalse(env["observations"]["state_commit_failed"])
                pending = IntentStore(root).pending(canonical_device_key(SERIAL))
                self.assertEqual(pending["phase"], "dispatched")
                self.assertEqual(pending["intent_id"], env["pending_intent_id"])
                self.assertEqual(pending["original_device"], env["device"])
                self.assertIn("connect-network", log.read_text(encoding="ascii"))
                self.assertEqual(service.execute(apply_request()).envelope()["reason_code"], "PENDING_INTENT")

    def test_real_gate_cancel_timeout_and_child_kill_keep_dispatched_pending(self) -> None:
        for fault in ("cancel", "timeout", "child_kill"):
            with self.subTest(fault=fault):
                temp = tempfile.TemporaryDirectory(prefix=f"post-pop-{fault}-")
                self.addCleanup(temp.cleanup)
                service, transport, root, log = make_real_service(Path(temp.name), mutation_sleep=0.7)
                if fault == "cancel":
                    results: list[object] = []
                    errors: list[BaseException] = []
                    def run_cancel():
                        try:
                            results.append(service.execute(apply_request()))
                        except BaseException as exc:
                            errors.append(exc)
                    thread = threading.Thread(target=run_cancel, daemon=True)
                    thread.start()
                    wait_for_connect_log(log)
                    service.cancel.cancel()
                    thread.join(timeout=8)
                    self.assertFalse(errors)
                    outcome = results[0]
                elif fault == "timeout":
                    with mock.patch("adbflow.workflow._WRITE_TIMEOUT", 0.15):
                        outcome = service.execute(apply_request())
                    wait_for_connect_log(log)
                else:
                    original_run = transport.run_device
                    results = []
                    errors = []
                    def run_killed():
                        try:
                            results.append(service.execute(apply_request()))
                        except BaseException as exc:
                            errors.append(exc)
                    with mock.patch.object(
                        transport, "run_device",
                        side_effect=patched_run_then_raise(original_run, RuntimeError("child stopped")),
                    ):
                        thread = threading.Thread(target=run_killed, daemon=True)
                        thread.start()
                        record = wait_for_connect_log(log)
                        os.kill(int(record["pid"]), signal.SIGTERM)
                        thread.join(timeout=8)
                    self.assertFalse(errors)
                    outcome = results[0]
                env = outcome.envelope()
                validate_envelope(env)
                self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
                self.assertTrue(env["write_dispatched"])
                self.assertIsNone(env["verified"])
                pending = IntentStore(root).pending(canonical_device_key(SERIAL))
                self.assertEqual(pending["phase"], "dispatched")
                self.assertEqual(pending["intent_id"], env["pending_intent_id"])
                self.assertEqual(pending["original_device"], env["device"])
                self.assertIsNone(pending["verified"])
                self.assertEqual(list(root.directory("intent-history").glob("*.json")), [])
                self.assertEqual(service.execute(apply_request()).envelope()["reason_code"], "PENDING_INTENT")

    def test_primary_intent_replace_fault_keeps_dispatched_sidecar_fact(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="dispatch-sidecar-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        key = canonical_device_key(SERIAL)
        original_atomic = root.atomic_json
        primary_writes = {"count": 0}
        def original_or_fail(directory, name, value):
            if directory == "intents" and name == f"{key}.json":
                primary_writes["count"] += 1
                if primary_writes["count"] > 1:
                    raise StateSecurityError("primary replace fault")
            return original_atomic(directory, name, value)
        with mock.patch.object(root, "atomic_json", side_effect=original_or_fail):
            outcome = service.execute(apply_request())
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
        self.assertTrue(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        self.assertTrue(env["observations"]["state_commit_failed"])
        self.assertTrue((root.directory("intents") / f"{key}.dispatch").exists())
        pending = service.intents.pending(key)
        self.assertEqual(pending["phase"], "dispatched")
        self.assertTrue(pending["write_dispatched"])
        self.assertEqual(pending["intent_id"], env["pending_intent_id"])
        self.assertEqual(pending["original_device"], env["device"])
        self.assertIsNone(pending["verified"])
        self.assertNotIn("connect-network", json.loads(log.read_text(encoding="ascii"))["adb_args"])
        self.assertEqual(service.execute(apply_request()).envelope()["reason_code"], "PENDING_INTENT")

    def test_admission_commit_failure_happens_before_popen_and_does_not_claim_dispatch(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="admission-preflight-fault-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        key = canonical_device_key(SERIAL)
        original_atomic = root.atomic_json
        def original_or_fail(directory, name, value):
            if directory == "intents" and name == f"{key}.admission":
                raise StateSecurityError("admission replace fault")
            return original_atomic(directory, name, value)
        with mock.patch.object(root, "atomic_json", side_effect=original_or_fail):
            outcome = service.execute(apply_request())
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "INTERNAL_ERROR")
        self.assertFalse(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        self.assertTrue(env["observations"]["state_commit_failed"])
        pending = service.intents.pending(key)
        self.assertEqual(pending["phase"], "armed")
        self.assertFalse(pending["write_dispatched"])
        self.assertFalse((root.directory("intents") / f"{key}.dispatch").exists())
        self.assertNotIn("connect-network", json.loads(log.read_text(encoding="ascii"))["adb_args"])

    def test_forced_parent_death_keeps_durable_dispatch_and_blocks_replay(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="adbflow-kill-parent-")
        self.addCleanup(temp.cleanup)
        work = Path(temp.name)
        service, transport, root, log = make_real_service(work, mutation_sleep=1.5)
        env = os.environ.copy()
        source = str(ROOT / "src")
        env["PYTHONPATH"] = source + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        worker = subprocess.Popen(
            [sys.executable, "-c", PARENT_WORKER, str(work)],
            cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True,
        )
        child_pid: int | None = None
        try:
            deadline = time.monotonic() + 10
            pending_record = None
            while time.monotonic() < deadline:
                pending_record = IntentStore(root).pending(canonical_device_key(SERIAL))
                if pending_record is not None and pending_record["phase"] == "dispatched":
                    break
                time.sleep(0.01)
            self.assertIsNotNone(pending_record)
            self.assertEqual(pending_record["phase"], "dispatched")
            self.assertTrue(pending_record["write_dispatched"])
            record = wait_for_connect_log(log)
            child_pid = int(record["pid"])
            os.kill(child_pid, signal.SIGTERM)
            worker.kill()
            worker.wait(timeout=5)
            recovered = IntentStore(root).pending(canonical_device_key(SERIAL))
            self.assertEqual(recovered, pending_record)
            before_log = log.read_bytes()
            future = service.execute(apply_request())
            self.assertEqual(future.envelope()["reason_code"], "PENDING_INTENT")
            self.assertIsNone(future.envelope()["verified"])
            self.assertEqual(log.read_bytes(), before_log)
        finally:
            if worker.poll() is None:
                worker.kill()
                worker.wait(timeout=5)
            if child_pid is not None:
                try:
                    os.kill(child_pid, signal.SIGTERM)
                except OSError:
                    pass
            for stream in (worker.stdout, worker.stderr):
                if stream:
                    stream.close()


if __name__ == "__main__":
    unittest.main()
