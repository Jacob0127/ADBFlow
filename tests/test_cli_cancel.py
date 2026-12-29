from __future__ import annotations

import json
import io
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from adbflow.cli import CLIContext, run_cli
from adbflow.clock import CancelToken
from adbflow.transport import ResultStatus, SubprocessAdbTransport
from tests.helpers import SERIAL, make_harness
from tests.validators import validate_envelope


ROOT = Path(__file__).resolve().parents[1]
CHILD = r"""
import io, json, os, signal, sys, threading, time
from pathlib import Path
from adbflow.cli import CLIContext, run_cli
from adbflow.transport import ResultStatus
from tests.helpers import (
    SERIAL, SSID, conflict_responses, make_harness, ok, result, wifi_status_text,
)

mode, ready_path, evidence_path, signal_name, observed_path = sys.argv[1:6]
h = make_harness()
observed = Path(observed_path)
ready = Path(ready_path)

class ObservedCancel:
    def __init__(self):
        self._event = threading.Event()
        self.cancel_count = 0
    def cancel(self):
        self.cancel_count += 1
        self._event.set()
    def is_cancelled(self):
        if mode == "pre" and not ready.exists():
            ready.write_text("ready", encoding="ascii")
        return self._event.is_set()
    def wait(self, seconds=0.01):
        return self._event.wait(seconds)

h.service.cancel = ObservedCancel()
if signal_name.startswith("raise:"):
    requested = Path(ready_path + ".signal")
    target_name = signal_name.split(":", 1)[1]
    def raise_requested_signal():
        while not requested.exists():
            time.sleep(0.005)
        signal.raise_signal(getattr(signal, target_name))
    threading.Thread(target=raise_requested_signal, daemon=True).start()
if mode == "pre":
    def blocked_read(_serial, _args, cancel):
        deadline = time.monotonic() + 5
        while not cancel.wait(0.02) and time.monotonic() < deadline:
            pass
        return result(ResultStatus.CANCELLED, initiated=False)
    h.transport.always("get-state", blocked_read)
    argv = ["check", "--serial", SERIAL]
    stdin_text = ""
    expected_rc = 40
else:
    h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
    conflict_responses(h.transport)
    h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
    def blocked_write(_serial, _args, cancel):
        ready.write_text("at-popen", encoding="ascii")
        deadline = time.monotonic() + 5
        while not cancel.wait(0.02) and time.monotonic() < deadline:
            pass
        return result(ResultStatus.CANCELLED, initiated=True)
    h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), blocked_write)
    argv = ["wifi", "connect", "--serial", SERIAL, "--security", "open", "--mode", "apply", "--ssid-stdin"]
    stdin_text = SSID + "\n"
    expected_rc = 20

out, err = io.StringIO(), io.StringIO()
rc = run_cli(
    argv, context=CLIContext(h.service, h.clock),
    stdin=io.StringIO(stdin_text), stdout=out, stderr=err,
)
envelope = json.loads(out.getvalue())
evidence = {
    "rc": rc,
    "expected_rc": expected_rc,
    "stderr": err.getvalue(),
    "envelope": envelope,
    "device_calls": [list(call) for call in h.transport.device_calls],
    "mutation_calls": [list(call) for call in h.transport.mutation_calls()],
    "pending": h.service.intents.list_safe(),
    "cancel_count": h.service.cancel.cancel_count,
}
Path(evidence_path).write_text(json.dumps(evidence), encoding="utf-8")
h.close()
raise SystemExit(rc)
"""


class RealCLISignalCancelTests(unittest.TestCase):
    def run_child(self, mode: str, *, delivery: str = "console", raised: str | None = None) -> tuple[int, dict[str, object]]:
        temporary = tempfile.TemporaryDirectory(prefix=f"adbflow-signal-{mode}-")
        self.addCleanup(temporary.cleanup)
        temp = Path(temporary.name)
        ready = temp / "ready"
        evidence = temp / "evidence.json"
        observed = temp / "observed"
        signal_name = ("raise:" + raised) if delivery == "raise" else ("SIGBREAK" if os.name == "nt" else "SIGINT")
        env = os.environ.copy()
        source = str(ROOT / "src")
        env["PYTHONPATH"] = source + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        kwargs: dict[str, object] = {
            "cwd": ROOT, "env": env, "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "text": True,
        }
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        child = subprocess.Popen(
            [sys.executable, "-c", CHILD, mode, str(ready), str(evidence), signal_name, str(observed)],
            **kwargs,
        )
        try:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and not ready.exists():
                if child.poll() is not None:
                    stdout, stderr = child.communicate(timeout=2)
                    self.fail(f"CLI child exited before signal setup: {child.returncode} {stdout} {stderr}")
                time.sleep(0.01)
            self.assertTrue(ready.exists(), "CLI signal handler was not installed")
            if delivery == "raise":
                Path(str(ready) + ".signal").write_text(raised or "", encoding="ascii")
            else:
                target = signal.CTRL_BREAK_EVENT if os.name == "nt" else signal.SIGINT
                child.send_signal(target)
            stdout, stderr = child.communicate(timeout=10)
            self.assertEqual(stderr, "")
            self.assertTrue(evidence.exists(), "CLI child did not finish its JSON outcome")
            parsed = json.loads(evidence.read_text(encoding="utf-8"))
            self.assertEqual(parsed["cancel_count"], 1)
            return child.returncode, parsed
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)

    def test_real_signal_before_popen_returns_user_cancelled(self) -> None:
        returncode, evidence = self.run_child("pre")
        self.assertEqual(returncode, 40, evidence)
        envelope = evidence["envelope"]
        validate_envelope(envelope)
        self.assertEqual(envelope["reason_code"], "USER_CANCELLED")
        self.assertEqual(envelope["state"], "NOT_RUN")
        self.assertIsNone(envelope["verified"])
        self.assertFalse(envelope["write_dispatched"])
        self.assertFalse(envelope["observed_transition"])
        self.assertEqual(evidence["mutation_calls"], [])
        self.assertEqual(evidence["pending"], [])
        self.assertIsNone(envelope["device"])

    def test_real_signal_after_fake_popen_is_outcome_unknown(self) -> None:
        returncode, evidence = self.run_child("post")
        self.assertEqual(returncode, 20)
        envelope = evidence["envelope"]
        validate_envelope(envelope)
        self.assertEqual(envelope["reason_code"], "OUTCOME_UNKNOWN")
        self.assertEqual(envelope["state"], "BLOCKED")
        self.assertIsNone(envelope["verified"])
        self.assertTrue(envelope["write_dispatched"])
        self.assertFalse(envelope["observed_transition"])
        self.assertEqual(len(evidence["mutation_calls"]), 1)
        self.assertEqual(len(evidence["pending"]), 1)
        pending = evidence["pending"][0]
        self.assertEqual(pending["phase"], "dispatched", evidence)
        self.assertTrue(pending["write_dispatched"])
        self.assertEqual(envelope["pending_intent_id"], pending["intent_id"])

    def test_keyboard_interrupt_is_structured_only_for_cancel_reachable_operation(self) -> None:
        for argv, expected_reason, expected_rc in (
            (["check", "--serial", SERIAL], "USER_CANCELLED", 40),
            (["auth", "list"], "INTERNAL_ERROR", 30),
        ):
            with self.subTest(argv=argv):
                h = make_harness()
                self.addCleanup(h.close)
                out, err = io.StringIO(), io.StringIO()
                with mock.patch.object(h.service, "execute", side_effect=KeyboardInterrupt()):
                    rc = run_cli(
                        argv, context=CLIContext(h.service, h.clock),
                        stdin=io.StringIO(), stdout=out, stderr=err,
                    )
                envelope = json.loads(out.getvalue())
                validate_envelope(envelope)
                self.assertEqual(envelope["reason_code"], expected_reason)
                self.assertIsNone(envelope["verified"])
                self.assertFalse(envelope["write_dispatched"])
                self.assertEqual(rc, expected_rc)
                self.assertEqual(err.getvalue(), "")

    def test_real_raised_signals_before_and_after_popen_use_same_cooperative_token(self) -> None:
        signal_names = ["SIGINT", "SIGTERM"]
        if hasattr(signal, "SIGBREAK"):
            signal_names.append("SIGBREAK")
        for signal_name in signal_names:
            with self.subTest(phase="pre", signal=signal_name):
                returncode, evidence = self.run_child("pre", delivery="raise", raised=signal_name)
                self.assertEqual(returncode, 40)
                envelope = evidence["envelope"]
                validate_envelope(envelope)
                self.assertEqual(envelope["reason_code"], "USER_CANCELLED")
                self.assertIsNone(envelope["verified"])
                self.assertFalse(envelope["write_dispatched"])
                self.assertEqual(evidence["mutation_calls"], [])
                self.assertEqual(evidence["pending"], [])
            with self.subTest(phase="post", signal=signal_name):
                returncode, evidence = self.run_child("post", delivery="raise", raised=signal_name)
                self.assertEqual(returncode, 20)
                envelope = evidence["envelope"]
                validate_envelope(envelope)
                self.assertEqual(envelope["reason_code"], "OUTCOME_UNKNOWN")
                self.assertIsNone(envelope["verified"])
                self.assertTrue(envelope["write_dispatched"])
                pending = evidence["pending"]
                self.assertEqual(len(pending), 1)
                self.assertEqual(pending[0]["phase"], "dispatched")
                self.assertEqual(envelope["pending_intent_id"], pending[0]["intent_id"])

    def test_cancel_between_last_sample_and_popen_is_never_pre_dispatch(self) -> None:
        token = CancelToken()
        class FakeProcess:
            def __init__(self):
                self.stdout = io.BytesIO(b"")
                self.stderr = io.BytesIO(b"")
                self.returncode = 0
            def poll(self):
                return None
            def terminate(self):
                pass
            def kill(self):
                pass
            def wait(self, timeout=None):
                return 0
        def popen_barrier(*_args, **_kwargs):
            # Exact narrow window: the transport's last pre-Popen sample returned
            # false, and cancellation arrives at the Popen admission boundary.
            token.cancel()
            return FakeProcess()
        transport = SubprocessAdbTransport(Path("synthetic-adb"))
        with mock.patch("adbflow.transport.subprocess.Popen", side_effect=popen_barrier):
            result = transport.run_device(SERIAL, ("shell", "synthetic"), timeout_seconds=1.0, cancel=token)
        self.assertIs(result.status, ResultStatus.CANCELLED)
        self.assertTrue(result.initiated)


if __name__ == "__main__":
    unittest.main()
