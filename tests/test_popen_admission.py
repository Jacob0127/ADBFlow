from __future__ import annotations

import json
import ctypes
import io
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
    path.write_text(json.dumps({
        "log_path": str(log), "history_path": str(log) + ".history", "responses": responses,
    }), encoding="ascii")


def make_real_service(temp: Path, *, mutation_sleep: float = 0.0):
    root = SecureStateRoot(temp / "state")
    clock = SystemClock()
    store = AuthorizationStore(root)
    from adbflow.m7 import commitment_sidecar
    installation_key = bytes(range(32))
    root.atomic_bytes_new("auth", "authority-map.key", installation_key)
    root.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(installation_key, created_at=clock.now()))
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


def connect_history(path: Path) -> list[dict[str, object]]:
    history = Path(str(path) + ".history")
    if not history.exists():
        return []
    records = [json.loads(line) for line in history.read_text(encoding="ascii").splitlines() if line]
    return [record for record in records if "connect-network" in record.get("adb_args", [])]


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
        self.assertIs(result.status, ResultStatus.NOT_STARTED)
        self.assertFalse(result.initiated)
        self.assertTrue(result.admission_failed)
        self.assertFalse(log.exists())

    def test_gate_primary_fault_recovers_and_resumes_with_persisted_dispatch(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="popen-recover-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        with mock.patch.object(service.intents, "mark_dispatched", side_effect=RuntimeError("dispatch persistence fault")):
            outcome = service.execute(apply_request())
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
        self.assertTrue(env["write_dispatched"])
        self.assertFalse(env["verified"])
        self.assertTrue(env["observations"]["state_commit_failed"])
        self.assertIsNone(service.intents.pending(canonical_device_key(SERIAL)))
        history = root.directory("intent-history") / f"{env['pending_intent_id']}.mismatch.json"
        self.assertTrue(history.exists())
        stored = json.loads(history.read_text(encoding="ascii"))
        self.assertEqual(stored["phase"], "dispatched")
        self.assertTrue(stored["write_dispatched"])
        self.assertEqual(stored["original_device"], env["device"])
        self.assertEqual(len(connect_history(log)), 1)

    def test_gate_post_replace_fault_confirms_disk_before_resume(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="popen-post-replace-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        original_mark = service.intents.mark_dispatched

        def persist_then_raise(record, now, *, lock=None):
            original_mark(record, now, lock=lock)
            raise RuntimeError("fault surfaced after atomic replace")

        with mock.patch.object(service.intents, "mark_dispatched", side_effect=persist_then_raise), \
             mock.patch.object(service.intents, "recover_dispatched", side_effect=StateSecurityError("must not be needed")) as recover:
            outcome = service.execute(apply_request())
        recover.assert_not_called()
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
        self.assertTrue(env["write_dispatched"])
        self.assertIs(env["verified"], False)
        self.assertFalse(env["observations"]["state_commit_failed"])
        self.assertEqual(len(connect_history(log)), 1)
        stored = json.loads((
            root.directory("intent-history") / f"{env['pending_intent_id']}.mismatch.json"
        ).read_text(encoding="ascii"))
        self.assertEqual(stored["phase"], "dispatched")
        self.assertIs(stored["write_dispatched"], True)
        self.assertEqual(stored["intent_id"], env["pending_intent_id"])
        self.assertEqual(stored["original_device"], env["device"])

    def test_lost_resume_admission_stops_suspended_child_before_any_dispatch_commit(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="popen-admission-loss-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        key = canonical_device_key(SERIAL)
        with mock.patch.object(service.intents, "resume_admission_confirmed", return_value=False), \
             mock.patch.object(service.intents, "mark_dispatched") as mark, \
             mock.patch.object(service.intents, "recover_dispatched") as recover:
            outcome = service.execute(apply_request())
        mark.assert_not_called()
        recover.assert_not_called()
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "WRITE_NOT_DISPATCHED")
        self.assertFalse(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        self.assertTrue(env["observations"]["state_commit_failed"])
        pending = IntentStore(root).pending(key)
        self.assertEqual(pending["phase"], "armed")
        self.assertFalse(pending["write_dispatched"])
        self.assertEqual(pending["intent_id"], env["pending_intent_id"])
        self.assertEqual(pending["original_device"], env["device"])
        self.assertEqual(connect_history(log), [])
        admission = json.loads((root.directory("intents") / f"{key}.admission").read_text(encoding="ascii"))
        self.assertEqual(admission["resume_state"], "admitted")

    def test_gate_sidecar_confirmed_then_raised_still_resumes(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="popen-recover-post-write-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        original_recover = service.intents.recover_dispatched

        def persist_then_raise(record, now, *, lock):
            original_recover(record, now, lock=lock)
            raise StateSecurityError("fault surfaced after durable recovery")

        with mock.patch.object(service.intents, "mark_dispatched", side_effect=RuntimeError("primary failed")), \
             mock.patch.object(service.intents, "recover_dispatched", side_effect=persist_then_raise):
            outcome = service.execute(apply_request())
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
        self.assertTrue(env["write_dispatched"])
        self.assertIs(env["verified"], False)
        self.assertTrue(env["observations"]["state_commit_failed"])
        self.assertEqual(len(connect_history(log)), 1)
        stored = json.loads((
            root.directory("intent-history") / f"{env['pending_intent_id']}.mismatch.json"
        ).read_text(encoding="ascii"))
        self.assertIs(stored["write_dispatched"], True)
        self.assertEqual(stored["original_device"], env["device"])

    def test_post_resume_commit_and_recovery_faults_use_execution_journal_without_replay(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="popen-double-fault-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        key = canonical_device_key(SERIAL)
        calls = {"mark": 0, "recover": 0}
        def fail_mark(*_args, **_kwargs):
            calls["mark"] += 1
            raise RuntimeError("dispatch fault")
        def fail_recover(*_args, **_kwargs):
            calls["recover"] += 1
            raise StateSecurityError("recovery fault")
        with mock.patch.object(service.intents, "mark_dispatched", side_effect=fail_mark), \
             mock.patch.object(service.intents, "recover_dispatched", side_effect=fail_recover):
            outcome = service.execute(apply_request())
        self.assertEqual(calls, {"mark": 1, "recover": 1})
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
        self.assertTrue(env["write_dispatched"])
        self.assertIs(env["verified"], False)
        self.assertTrue(env["observations"]["state_commit_failed"])
        self.assertEqual(len(connect_history(log)), 1)
        self.assertIsNone(service.intents.pending(key))
        self.assertFalse((root.directory("intents") / f"{key}.admission").exists())
        history = root.directory("intent-history") / f"{env['pending_intent_id']}.mismatch.json"
        stored = json.loads(history.read_text(encoding="ascii"))
        self.assertEqual(stored["phase"], "dispatched")
        self.assertIs(stored["write_dispatched"], True)
        self.assertEqual(stored["intent_id"], env["pending_intent_id"])
        self.assertEqual(stored["original_device"], env["device"])
        self.assertEqual(calls, {"mark": 1, "recover": 1})
        self.assertEqual(len(connect_history(log)), 1)

    def test_nt_resume_failure_keeps_child_unexecuted_and_pre_dispatch_armed(self) -> None:
        if os.name != "nt":
            self.skipTest("CREATE_SUSPENDED/NtResumeProcess is Windows-only")
        temp = tempfile.TemporaryDirectory(prefix="popen-resume-fault-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        key = canonical_device_key(SERIAL)
        ntdll = mock.MagicMock()
        ntdll.NtResumeProcess.return_value = -1
        with mock.patch("adbflow.transport.ctypes.WinDLL", return_value=ntdll):
            outcome = service.execute(apply_request())
        ntdll.NtResumeProcess.assert_called_once()
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "WRITE_NOT_DISPATCHED")
        self.assertFalse(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        self.assertTrue(env["observations"]["state_commit_failed"])
        pending = IntentStore(root).pending(key)
        self.assertEqual(pending["phase"], "armed")
        self.assertFalse(pending["write_dispatched"])
        self.assertIsNone(pending["verified"])
        self.assertEqual(pending["intent_id"], env["pending_intent_id"])
        self.assertEqual(pending["original_device"], env["device"])
        disk = json.loads((root.directory("intents") / f"{key}.json").read_text(encoding="ascii"))
        self.assertEqual(disk, pending)
        admission = json.loads((root.directory("intents") / f"{key}.admission").read_text(encoding="ascii"))
        self.assertEqual(admission["resume_state"], "admitted")
        self.assertFalse((root.directory("intents") / f"{key}.dispatch").exists())
        self.assertEqual(connect_history(log), [])
        listed = service.execute(Request("intent.list", "local_read_only"))
        self.assertEqual(listed.envelope()["reason_code"], "INTENT_LISTED")
        self.assertEqual(listed.envelope()["data"]["intents"], [pending])
        after = service.execute(apply_request())
        self.assertEqual(after.envelope()["reason_code"], "PENDING_INTENT")
        self.assertEqual(after.envelope()["pending_intent_id"], pending["intent_id"])
        self.assertEqual(connect_history(log), [])

    def test_nt_resume_pre_execution_base_exceptions_never_claim_dispatch(self) -> None:
        if os.name != "nt":
            self.skipTest("CREATE_SUSPENDED/NtResumeProcess is Windows-only")
        exceptions = (
            KeyboardInterrupt(), SystemExit(), GeneratorExit(), BaseException("base"),
            RuntimeError("runtime"), OSError("os"), Exception("exception"),
        )
        for injected in exceptions:
            with self.subTest(exception=type(injected).__name__):
                temp = tempfile.TemporaryDirectory(prefix="popen-resume-exception-")
                self.addCleanup(temp.cleanup)
                service, transport, root, log = make_real_service(Path(temp.name))
                key = canonical_device_key(SERIAL)
                ntdll = mock.MagicMock()
                ntdll.NtResumeProcess.side_effect = injected
                with mock.patch("adbflow.transport.ctypes.WinDLL", return_value=ntdll), \
                     mock.patch.object(service.intents, "mark_dispatched") as mark, \
                     mock.patch.object(service.intents, "recover_dispatched") as recover, \
                     mock.patch.object(service.intents, "record_resume_success") as resumed:
                    outcome = service.execute(apply_request())
                ntdll.NtResumeProcess.assert_called_once()
                mark.assert_not_called()
                recover.assert_not_called()
                resumed.assert_not_called()
                env = outcome.envelope()
                validate_envelope(env)
                self.assertEqual(env["reason_code"], "WRITE_NOT_DISPATCHED")
                self.assertFalse(env["write_dispatched"])
                self.assertIsNone(env["verified"])
                self.assertTrue(env["observations"]["state_commit_failed"])
                pending = IntentStore(root).pending(key)
                self.assertEqual(pending["phase"], "armed")
                self.assertFalse(pending["write_dispatched"])
                self.assertIsNone(pending["verified"])
                self.assertEqual(pending["intent_id"], env["pending_intent_id"])
                self.assertEqual(pending["original_device"], env["device"])
                raw = json.loads((root.directory("intents") / f"{key}.json").read_text(encoding="ascii"))
                self.assertEqual(raw, pending)
                admission = json.loads((root.directory("intents") / f"{key}.admission").read_text(encoding="ascii"))
                self.assertEqual(admission["resume_state"], "admitted")
                self.assertFalse((root.directory("intents") / f"{key}.dispatch").exists())
                self.assertEqual(list(root.directory("intent-history").glob("*.json")), [])
                self.assertEqual(connect_history(log), [])
                listed = service.execute(Request("intent.list", "local_read_only"))
                self.assertEqual(listed.envelope()["reason_code"], "INTENT_LISTED")
                self.assertEqual(listed.envelope()["data"]["intents"], [pending])
                after = service.execute(apply_request())
                self.assertEqual(after.envelope()["reason_code"], "PENDING_INTENT")
                self.assertEqual(after.envelope()["pending_intent_id"], pending["intent_id"])
                self.assertEqual(connect_history(log), [])

    def test_workflow_propagated_pre_dispatch_base_exceptions_do_not_recover(self) -> None:
        for injected in (KeyboardInterrupt(), SystemExit(), BaseException("pre-dispatch")):
            with self.subTest(exception=type(injected).__name__):
                temp = tempfile.TemporaryDirectory(prefix="popen-workflow-exception-")
                self.addCleanup(temp.cleanup)
                service, transport, root, log = make_real_service(Path(temp.name))
                key = canonical_device_key(SERIAL)
                original_run = transport.run_device

                def fail_connect(serial, args, **kwargs):
                    if "connect-network" in args:
                        raise injected
                    return original_run(serial, args, **kwargs)

                with mock.patch.object(transport, "run_device", side_effect=fail_connect), \
                     mock.patch.object(service.intents, "mark_dispatched") as mark, \
                     mock.patch.object(service.intents, "recover_dispatched") as recover:
                    outcome = service.execute(apply_request())
                mark.assert_not_called()
                recover.assert_not_called()
                env = outcome.envelope()
                validate_envelope(env)
                self.assertEqual(env["reason_code"], "WRITE_NOT_DISPATCHED")
                self.assertFalse(env["write_dispatched"])
                self.assertIsNone(env["verified"])
                self.assertTrue(env["observations"]["state_commit_failed"])
                pending = IntentStore(root).pending(key)
                self.assertEqual(pending["phase"], "armed")
                self.assertFalse(pending["write_dispatched"])
                self.assertEqual(pending["intent_id"], env["pending_intent_id"])
                self.assertEqual(pending["original_device"], env["device"])
                self.assertEqual(connect_history(log), [])

    def test_posix_gate_zero_partial_and_full_write_boundaries_are_consistent(self) -> None:
        for mode in ("zero", "partial", "full"):
            with self.subTest(mode=mode):
                temp = tempfile.TemporaryDirectory(prefix=f"posix-gate-{mode}-")
                self.addCleanup(temp.cleanup)
                service, transport, root, log = make_real_service(Path(temp.name))
                key = canonical_device_key(SERIAL)
                original_run = transport.run_device
                proc = mock.MagicMock()
                proc.stdout = io.BytesIO(b"Connection initiated\n")
                proc.stderr = io.BytesIO(b"")
                proc.poll.return_value = 0
                proc.returncode = 0

                def write_gate(descriptor, payload):
                    self.assertEqual(payload, b"1\n")
                    if mode == "zero":
                        raise BrokenPipeError("zero bytes written")
                    if mode == "partial":
                        return 1
                    with open(str(log) + ".history", "a", encoding="ascii") as history:
                        history.write(json.dumps({
                            "adb_args": ["adbflow-popen-gate", "-s", SERIAL, "shell", "cmd", "wifi", "connect-network", SSID, "open"],
                        }) + "\n")
                    return 3

                def posix_run(serial, args, **kwargs):
                    if "connect-network" not in args:
                        return original_run(serial, args, **kwargs)
                    with mock.patch("adbflow.transport.os.name", "posix"), \
                         mock.patch("adbflow.transport.subprocess.Popen", return_value=proc), \
                         mock.patch("adbflow.transport.os.write", side_effect=write_gate):
                        return original_run(serial, args, **kwargs)

                with mock.patch.object(transport, "run_device", side_effect=posix_run):
                    outcome = service.execute(apply_request())
                env = outcome.envelope()
                validate_envelope(env)
                pending = IntentStore(root).pending(key)
                if mode == "zero":
                    self.assertEqual(env["reason_code"], "WRITE_NOT_DISPATCHED")
                    self.assertFalse(env["write_dispatched"])
                    self.assertIsNone(env["verified"])
                    self.assertTrue(env["observations"]["state_commit_failed"])
                    self.assertEqual(pending["phase"], "armed")
                    self.assertFalse(pending["write_dispatched"])
                    self.assertEqual(pending["intent_id"], env["pending_intent_id"])
                    self.assertEqual(pending["original_device"], env["device"])
                    raw = json.loads((root.directory("intents") / f"{key}.json").read_text(encoding="ascii"))
                    self.assertEqual(raw, pending)
                    admission = json.loads((root.directory("intents") / f"{key}.admission").read_text(encoding="ascii"))
                    self.assertEqual(admission["resume_state"], "admitted")
                    self.assertFalse((root.directory("intents") / f"{key}.dispatch").exists())
                    self.assertEqual(connect_history(log), [])
                    listed = service.execute(Request("intent.list", "local_read_only"))
                    self.assertEqual(listed.envelope()["data"]["intents"], [pending])
                    after = service.execute(apply_request())
                    self.assertEqual(after.envelope()["reason_code"], "PENDING_INTENT")
                    self.assertEqual(connect_history(log), [])
                elif mode == "partial":
                    self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
                    self.assertEqual(env["state"], "BLOCKED")
                    self.assertTrue(env["write_dispatched"])
                    self.assertIsNone(env["verified"])
                    self.assertEqual(pending["phase"], "dispatched")
                    self.assertTrue(pending["write_dispatched"])
                    self.assertEqual(pending["intent_id"], env["pending_intent_id"])
                    self.assertEqual(pending["original_device"], env["device"])
                    self.assertEqual(connect_history(log), [])
                else:
                    self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
                    self.assertTrue(env["write_dispatched"])
                    self.assertIs(env["verified"], False)
                    self.assertEqual(len(connect_history(log)), 1)
                    stored = json.loads((
                        root.directory("intent-history") / f"{env['pending_intent_id']}.mismatch.json"
                    ).read_text(encoding="ascii"))
                    self.assertEqual(stored["phase"], "dispatched")
                    self.assertIs(stored["write_dispatched"], True)
                    self.assertEqual(stored["intent_id"], env["pending_intent_id"])
                    self.assertEqual(stored["original_device"], env["device"])

    def test_posix_gate_cleanup_closes_fds_and_unresumed_child_on_base_exceptions_and_cancel(self) -> None:
        cases = (
            ("normal", None),
            ("system_exit", SystemExit("close gate read")),
            ("keyboard", KeyboardInterrupt()),
            ("base_exception", BaseException("close gate read")),
            ("cancel_after_confirm", None),
        )
        for mode, injected in cases:
            with self.subTest(mode=mode):
                temp = tempfile.TemporaryDirectory(prefix=f"posix-cleanup-{mode}-")
                self.addCleanup(temp.cleanup)
                service, transport, root, log = make_real_service(Path(temp.name))
                key = canonical_device_key(SERIAL)
                original_run = transport.run_device
                original_pipe = os.pipe
                original_close = os.close
                opened: list[int] = []
                closed: list[int] = []
                fault_raised = {"value": False}
                proc = mock.MagicMock()
                proc.stdout = io.BytesIO(b"Connection initiated\n")
                proc.stderr = io.BytesIO(b"")
                proc.poll.return_value = 0
                proc.returncode = 0

                def record_pipe():
                    read_fd, write_fd = original_pipe()
                    opened.extend((read_fd, write_fd))
                    return read_fd, write_fd

                def fallback_close(descriptor):
                    original_close(descriptor)
                    closed.append(descriptor)

                def interposed_close(descriptor):
                    if descriptor in opened and injected is not None and not fault_raised["value"]:
                        fault_raised["value"] = True
                        raise injected
                    original_close(descriptor)
                    closed.append(descriptor)

                def write_gate(descriptor, payload):
                    with open(str(log) + ".history", "a", encoding="ascii") as history:
                        history.write(json.dumps({
                            "adb_args": ["adbflow-popen-gate", "-s", SERIAL, "shell", "cmd", "wifi", "connect-network", SSID, "open"],
                        }) + "\n")
                    return 3

                def posix_run(serial, args, **kwargs):
                    if "connect-network" not in args:
                        return original_run(serial, args, **kwargs)
                    with mock.patch("adbflow.transport.os.name", "posix"), \
                         mock.patch("adbflow.transport.os.pipe", side_effect=record_pipe), \
                         mock.patch("adbflow.transport.os.write", side_effect=write_gate), \
                         mock.patch("adbflow.transport.os.close", side_effect=interposed_close), \
                         mock.patch("adbflow.transport._ORIGINAL_OS_CLOSE", side_effect=fallback_close), \
                         mock.patch("adbflow.transport.subprocess.Popen", return_value=proc):
                        return original_run(serial, args, **kwargs)

                with mock.patch.object(transport, "run_device", side_effect=posix_run):
                    if mode == "cancel_after_confirm":
                        original_confirm = service.intents.resume_admission_confirmed

                        def confirm_then_cancel(record):
                            confirmed = original_confirm(record)
                            service.cancel.cancel()
                            return confirmed

                        with mock.patch.object(
                            service.intents, "resume_admission_confirmed", side_effect=confirm_then_cancel,
                        ):
                            outcome = service.execute(apply_request())
                    else:
                        outcome = service.execute(apply_request())

                self.assertEqual(set(closed), set(opened))
                for descriptor in opened:
                    with self.assertRaises(OSError):
                        os.fstat(descriptor)
                self.assertTrue(proc.stdout.closed)
                self.assertTrue(proc.stderr.closed)
                env = outcome.envelope()
                validate_envelope(env)
                if mode == "normal":
                    self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
                    self.assertTrue(env["write_dispatched"])
                    self.assertIs(env["verified"], False)
                    self.assertEqual(len(connect_history(log)), 1)
                    proc.terminate.assert_not_called()
                elif mode == "cancel_after_confirm":
                    self.assertEqual(env["reason_code"], "USER_CANCELLED")
                    self.assertFalse(env["write_dispatched"])
                    self.assertIsNone(env["verified"])
                    self.assertIsNone(IntentStore(root).pending(key))
                    self.assertEqual(connect_history(log), [])
                    proc.terminate.assert_called()
                    proc.kill.assert_called()
                    proc.wait.assert_called()
                else:
                    self.assertEqual(env["reason_code"], "WRITE_NOT_DISPATCHED")
                    self.assertFalse(env["write_dispatched"])
                    self.assertIsNone(env["verified"])
                    self.assertTrue(env["observations"]["state_commit_failed"])
                    pending = IntentStore(root).pending(key)
                    self.assertEqual(pending["phase"], "armed")
                    self.assertFalse(pending["write_dispatched"])
                    self.assertEqual(pending["intent_id"], env["pending_intent_id"])
                    self.assertEqual(pending["original_device"], env["device"])
                    self.assertEqual(connect_history(log), [])
                    proc.terminate.assert_called()
                    proc.kill.assert_called()
                    proc.wait.assert_called()

    def test_cancel_after_popen_return_blocks_admission_and_resume(self) -> None:
        if os.name != "nt":
            self.skipTest("CREATE_SUSPENDED/NtResumeProcess is Windows-only")
        temp = tempfile.TemporaryDirectory(prefix="popen-cancel-after-return-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        key = canonical_device_key(SERIAL)
        original_run = transport.run_device
        original_popen = subprocess.Popen
        ntdll = mock.MagicMock()

        def popen_then_cancel(*args, **kwargs):
            proc = original_popen(*args, **kwargs)
            service.cancel.cancel()
            return proc

        def run_at_popen_return(serial, args, **kwargs):
            if "connect-network" not in args:
                return original_run(serial, args, **kwargs)
            with mock.patch("adbflow.transport.subprocess.Popen", side_effect=popen_then_cancel), \
                 mock.patch("adbflow.transport.ctypes.WinDLL", return_value=ntdll):
                return original_run(serial, args, **kwargs)

        with mock.patch.object(transport, "run_device", side_effect=run_at_popen_return), \
             mock.patch.object(service.intents, "mark_dispatched") as mark, \
             mock.patch.object(service.intents, "recover_dispatched") as recover:
            outcome = service.execute(apply_request())
        ntdll.NtResumeProcess.assert_not_called()
        mark.assert_not_called()
        recover.assert_not_called()
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "USER_CANCELLED")
        self.assertFalse(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        self.assertIsNone(IntentStore(root).pending(key))
        aborted = root.directory("intent-history") / f"{env['pending_intent_id']}.aborted.json"
        stored = json.loads(aborted.read_text(encoding="ascii"))
        self.assertEqual(stored["phase"], "armed")
        self.assertFalse(stored["write_dispatched"])
        self.assertEqual(stored["intent_id"], env["pending_intent_id"])
        self.assertEqual(stored["original_device"], env["device"])
        self.assertEqual(IntentStore(root).list_safe(), [])
        self.assertEqual(connect_history(log), [])
        after = service.execute(apply_request())
        self.assertEqual(after.envelope()["reason_code"], "USER_CANCELLED")
        self.assertEqual(len(list(root.directory("intent-history").glob("*.json"))), 1)
        self.assertEqual(connect_history(log), [])

    def test_cancel_during_resume_admission_confirmation_blocks_resume(self) -> None:
        if os.name != "nt":
            self.skipTest("CREATE_SUSPENDED/NtResumeProcess is Windows-only")
        temp = tempfile.TemporaryDirectory(prefix="popen-cancel-after-confirm-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        key = canonical_device_key(SERIAL)
        original_confirm = service.intents.resume_admission_confirmed
        ntdll = mock.MagicMock()

        def confirm_then_cancel(record):
            confirmed = original_confirm(record)
            service.cancel.cancel()
            return confirmed

        with mock.patch.object(service.intents, "resume_admission_confirmed", side_effect=confirm_then_cancel), \
             mock.patch("adbflow.transport.ctypes.WinDLL", return_value=ntdll), \
             mock.patch.object(service.intents, "mark_dispatched") as mark, \
             mock.patch.object(service.intents, "recover_dispatched") as recover:
            outcome = service.execute(apply_request())
        ntdll.NtResumeProcess.assert_not_called()
        mark.assert_not_called()
        recover.assert_not_called()
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "USER_CANCELLED")
        self.assertFalse(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        self.assertIsNone(IntentStore(root).pending(key))
        aborted = root.directory("intent-history") / f"{env['pending_intent_id']}.aborted.json"
        stored = json.loads(aborted.read_text(encoding="ascii"))
        self.assertEqual(stored["phase"], "armed")
        self.assertFalse(stored["write_dispatched"])
        self.assertEqual(stored["intent_id"], env["pending_intent_id"])
        self.assertEqual(stored["original_device"], env["device"])
        self.assertEqual(IntentStore(root).list_safe(), [])
        self.assertEqual(connect_history(log), [])
        after = service.execute(apply_request())
        self.assertEqual(after.envelope()["reason_code"], "USER_CANCELLED")
        self.assertEqual(len(list(root.directory("intent-history").glob("*.json"))), 1)
        self.assertEqual(connect_history(log), [])

    def test_nt_resume_success_is_the_boundary_that_enables_dispatch_commit(self) -> None:
        if os.name != "nt":
            self.skipTest("CREATE_SUSPENDED/NtResumeProcess is Windows-only")
        temp = tempfile.TemporaryDirectory(prefix="popen-resume-positive-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        key = canonical_device_key(SERIAL)
        observed: dict[str, object] = {}
        ntdll = mock.MagicMock()
        real_ntdll = ctypes.WinDLL("ntdll")
        real_resume = real_ntdll.NtResumeProcess
        real_resume.argtypes = (ctypes.c_void_p,)
        real_resume.restype = ctypes.c_long

        def resume(handle):
            observed["pending"] = IntentStore(root).pending(key)
            admission = json.loads((root.directory("intents") / f"{key}.admission").read_text(encoding="ascii"))
            observed["resume_state"] = admission["resume_state"]
            return real_resume(handle)

        ntdll.NtResumeProcess.side_effect = resume
        with mock.patch("adbflow.transport.ctypes.WinDLL", return_value=ntdll):
            outcome = service.execute(apply_request())
        ntdll.NtResumeProcess.assert_called_once()
        self.assertEqual(observed["pending"]["phase"], "armed")
        self.assertFalse(observed["pending"]["write_dispatched"])
        self.assertEqual(observed["resume_state"], "admitted")
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
        self.assertTrue(env["write_dispatched"])
        self.assertIs(env["verified"], False)
        self.assertEqual(len(connect_history(log)), 1)
        stored = json.loads((
            root.directory("intent-history") / f"{env['pending_intent_id']}.mismatch.json"
        ).read_text(encoding="ascii"))
        self.assertEqual(stored["phase"], "dispatched")
        self.assertIs(stored["write_dispatched"], True)
        self.assertEqual(stored["intent_id"], env["pending_intent_id"])
        self.assertEqual(stored["original_device"], env["device"])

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
                self.assertEqual(len(connect_history(log)), 1)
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
                self.assertEqual(len(connect_history(log)), 1)
                self.assertEqual(service.execute(apply_request()).envelope()["reason_code"], "PENDING_INTENT")

    def test_primary_intent_replace_fault_keeps_dispatched_sidecar_fact(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="dispatch-sidecar-")
        self.addCleanup(temp.cleanup)
        service, transport, root, log = make_real_service(Path(temp.name))
        key = canonical_device_key(SERIAL)
        original_atomic = root.atomic_bytes
        primary_writes = {"count": 0}
        def original_or_fail(directory, name, payload):
            if directory == "intents" and name == f"{key}.json":
                primary_writes["count"] += 1
                if primary_writes["count"] > 1:
                    raise StateSecurityError("primary replace fault")
            return original_atomic(directory, name, payload)
        with mock.patch.object(root, "atomic_bytes", side_effect=original_or_fail):
            outcome = service.execute(apply_request())
        env = outcome.envelope()
        validate_envelope(env)
        self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
        self.assertTrue(env["write_dispatched"])
        self.assertFalse(env["verified"])
        self.assertTrue(env["observations"]["state_commit_failed"])
        self.assertIsNone(service.intents.pending(key))
        history = root.directory("intent-history") / f"{env['pending_intent_id']}.mismatch.json"
        stored = json.loads(history.read_text(encoding="ascii"))
        self.assertEqual(stored["phase"], "dispatched")
        self.assertTrue(stored["write_dispatched"])
        self.assertEqual(stored["intent_id"], env["pending_intent_id"])
        self.assertEqual(stored["original_device"], env["device"])
        self.assertEqual(len(connect_history(log)), 1)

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
        self.assertEqual(connect_history(log), [])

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
                try:
                    pending_record = IntentStore(root).pending(canonical_device_key(SERIAL))
                except Exception:
                    pending_record = None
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
