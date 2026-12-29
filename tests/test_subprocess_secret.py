from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from adbflow.auth import AuthorizationStore
from adbflow.certified import CertifiedMatrix
from adbflow.cli import CLIContext, run_cli
from adbflow.clock import CancelToken, SystemClock
from adbflow.state import SecureStateRoot
from adbflow.transport import (
    PINNED_ADB_SHA256, WINDOWS_ADB_PATH, ResultStatus, SubprocessAdbTransport,
    pinned_binary_is_trusted, production_transport, safe_child_env,
)
from adbflow.workflow import AdbFlowService
from tests.helpers import PASSWORD_SENTINEL, SERIAL, SSID, TOKEN_SENTINEL, conflict_responses, make_harness, ok, wifi_status_text


FAKE_SCRIPT = Path(__file__).with_name("fake_adb.py")


class RealSubprocessBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="adbflow-blackbox-")
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.fixture = self.work / "fixture.json"
        self.log = self.work / "fake-log.json"
        self.transport = SubprocessAdbTransport(Path(sys.executable), leading_args=[str(FAKE_SCRIPT), str(self.fixture)])

    def write_fixture(self, responses: list[dict[str, object]], default: dict[str, object] | None = None) -> None:
        self.fixture.write_text(json.dumps({"log_path": str(self.log), "responses": responses, "default": default or {}}, ensure_ascii=True), encoding="ascii")

    def test_real_pipeline_check_has_structured_argv_bounded_stderr_and_zero_sentinel(self) -> None:
        identity = [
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
        self.write_fixture([{"match": argv, "returncode": 0, "stdout": text, "stderr": f"{PASSWORD_SENTINEL} {TOKEN_SENTINEL}\n"} for argv, text in identity])
        root = SecureStateRoot(self.work / "state")
        store = AuthorizationStore(root)
        clock = SystemClock()
        from adbflow.m7 import commitment_sidecar
        installation_key = bytes(range(32))
        root.atomic_bytes_new("auth", "authority-map.key", installation_key)
        root.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(installation_key, created_at=clock.now()))
        store.register(serial=SERIAL, alias="lab-a", ttl_minutes=30, purpose="phase1-acceptance", actions=["check"], observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"}, now=clock.now())
        service = AdbFlowService(transport=self.transport, clock=clock, state_root=root, certified=CertifiedMatrix.for_tests([{"sdk": 34, "oem": "LabOEM"}]), cancel=CancelToken())
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {"ANDROID_SERIAL": "SYNTHETIC-OTHER", "ADB_SERVER_SOCKET": "tcp:127.0.0.1:5037", "ADB_TRACE": PASSWORD_SENTINEL, "ADBFLOW_TEST_SSID_LEAK": SSID}, clear=False):
            rc = run_cli(["check", "--serial", SERIAL], context=CLIContext(service, clock), stdin=io.StringIO(), stdout=out, stderr=err)
        envelope = json.loads(out.getvalue())
        self.assertEqual(rc, 0)
        self.assertEqual(envelope["reason_code"], "DEVICE_BASELINE_VERIFIED")
        self.assertEqual(envelope["operation"], "check")
        self.assertEqual(err.getvalue(), "")
        self.assertEqual(len(out.getvalue().strip().splitlines()), 1)
        for sentinel in (PASSWORD_SENTINEL, TOKEN_SENTINEL):
            self.assertNotIn(sentinel, out.getvalue() + err.getvalue())
        logged = json.loads(self.log.read_text(encoding="ascii"))
        self.assertEqual(logged["adb_args"][0], "-s")
        self.assertEqual(logged["adb_args"][1], SERIAL)
        for forbidden in ("ANDROID_SERIAL", "ADB_SERVER_SOCKET", "ADB_TRACE"):
            self.assertNotIn(forbidden, logged["env"])
        self.assertNotIn(PASSWORD_SENTINEL, json.dumps(logged))
        self.assertNotIn(SSID, json.dumps(logged))

    def test_real_pipeline_output_limit_discards_truncated_text(self) -> None:
        self.write_fixture([{"match": ["-s", SERIAL, "get-state"], "returncode": 0, "stdout": "device\n" + "X" * 5000, "stderr": ""}])
        result = self.transport.run_device(SERIAL, ["get-state"], timeout_seconds=2.0, cancel=CancelToken(), output_limit=128)
        self.assertEqual(result.status, ResultStatus.OUTPUT_LIMIT)
        self.assertEqual(result.stdout, b"")
        self.assertTrue(result.initiated)

    def test_real_pipeline_timeout_and_cancel_distinguish_initiated(self) -> None:
        self.write_fixture([{"match": ["-s", SERIAL, "shell", "sleep-test"], "sleep": 5.0, "returncode": 0, "stdout": "never\n"}])
        timed = self.transport.run_device(SERIAL, ["shell", "sleep-test"], timeout_seconds=0.05, cancel=CancelToken())
        self.assertEqual(timed.status, ResultStatus.TIMEOUT)
        self.assertTrue(timed.initiated)
        self.assertEqual(timed.stdout, b"")
        token = CancelToken()
        token.cancel()
        pre = self.transport.run_device(SERIAL, ["shell", "sleep-test"], timeout_seconds=1.0, cancel=token)
        self.assertEqual(pre.status, ResultStatus.CANCELLED)
        self.assertFalse(pre.initiated)
        started = CancelToken()
        import threading
        def stop_soon() -> None:
            time.sleep(0.03)
            started.cancel()
        threading.Thread(target=stop_soon, daemon=True).start()
        cancelled = self.transport.run_device(SERIAL, ["shell", "sleep-test"], timeout_seconds=2.0, cancel=started)
        self.assertEqual(cancelled.status, ResultStatus.CANCELLED)
        self.assertTrue(cancelled.initiated)

    def test_production_root_is_fixed_and_cannot_be_switched_by_environment_or_cwd(self) -> None:
        self.assertEqual(production_transport()._program, str(WINDOWS_ADB_PATH))
        self.assertEqual(production_transport()._required_hash, PINNED_ADB_SHA256)
        self.assertEqual(production_transport()._leading_args, ())
        self.assertTrue(pinned_binary_is_trusted(WINDOWS_ADB_PATH))
        clean = safe_child_env({"PATH": "untrusted", "ADB_TRACE": PASSWORD_SENTINEL, "ANDROID_SERIAL": "SYNTHETIC-OTHER", "ADB_SERVER_SOCKET": "bad", "ADB_VENDOR_KEYS": "trusted-usb-key-path", "SystemRoot": "C:\\Windows"})
        self.assertNotIn("PATH", clean)
        self.assertNotIn("ADB_TRACE", clean)
        self.assertNotIn("ANDROID_SERIAL", clean)
        self.assertNotIn("ADB_SERVER_SOCKET", clean)
        self.assertEqual(clean["ADB_VENDOR_KEYS"], "trusted-usb-key-path")


class SecretSurfaceTests(unittest.TestCase):
    def test_f14_exception_text_never_leaks(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        def explode(_serial, _args, _cancel):
            raise RuntimeError(PASSWORD_SENTINEL + " encoded")
        h.transport.on("get-state", explode)
        rc, env, stdout, stderr = h.cli(["check", "--serial", SERIAL])
        self.assertEqual((rc, env["state"], env["reason_code"]), (30, "FAIL", "INTERNAL_ERROR"))
        self.assertNotIn(PASSWORD_SENTINEL, stdout + stderr)
        self.assertNotIn("RuntimeError", stdout + stderr)

    def test_f14_producer_drops_encoded_sentinel_and_no_logs_retain_it(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        raw = ("LabOEM " + PASSWORD_SENTINEL + " " + TOKEN_SENTINEL + "\n").encode("utf-8")
        h.transport.always(("shell", "getprop", "ro.product.manufacturer"), ok(raw))
        rc, env, stdout, stderr = h.cli(["check", "--serial", SERIAL])
        self.assertEqual((rc, env["state"], env["reason_code"]), (20, "BLOCKED", "OBSERVATION_UNAVAILABLE"))
        self.assertNotIn(PASSWORD_SENTINEL, stdout + stderr)
        self.assertNotIn(TOKEN_SENTINEL, stdout + stderr)
        for path in Path(h.temp.name).rglob("*"):
            if path.is_file():
                content = path.read_bytes().decode("latin-1")
                self.assertNotIn(PASSWORD_SENTINEL, content)
                self.assertNotIn(TOKEN_SENTINEL, content)

    def test_f14_adapter_exception_during_write_is_unknown_and_preserves_intent_without_leak(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        def explode(*_args):
            raise RuntimeError(PASSWORD_SENTINEL)
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), explode)
        rc, env, stdout, stderr = h.cli(["wifi", "connect", "--serial", SERIAL, "--security", "open", "--mode", "apply", "--ssid-stdin"], stdin_text=SSID + "\n")
        self.assertEqual((rc, env["state"], env["reason_code"]), (20, "BLOCKED", "OUTCOME_UNKNOWN"))
        self.assertTrue(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        self.assertEqual(len(h.service.intents.list_safe()), 1)
        for secret in (PASSWORD_SENTINEL, TOKEN_SENTINEL, SSID):
            self.assertNotIn(secret, stdout + stderr)

    def test_f15_password_flag_zero_calls_and_new_factual_fields(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        rc, env, stdout, stderr = h.cli(["wifi", "connect", "--serial", SERIAL, "--security", "open", "--password", PASSWORD_SENTINEL])
        self.assertEqual(rc, 40)
        self.assertEqual(h.transport.calls, [])
        self.assertNotIn(PASSWORD_SENTINEL, stdout + stderr)
        self.assertNotIn("changed", env)
        self.assertIn("write_dispatch", {k.rsplit("ed", 1)[0] for k in env})
        self.assertIn("write_dispatched", env)
        self.assertIn("observed_transition", env)


if __name__ == "__main__":
    unittest.main()
