from __future__ import annotations

import json
import hashlib
import ctypes
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from adbflow.auth import AuthorizationStore, AuthStatus
from adbflow.clock import SystemClock
from adbflow.contracts import CONTRACT, Outcome, Reason, Request
from adbflow.intents import IntentStore
from adbflow.locking import (
    CanonicalLockManager, DeviceLocked, LockInfrastructureError,
    LockOwnershipLost, LockReleaseError,
)
from adbflow.parsers import parse_inventory, parse_wifi_status
from adbflow.redaction import canonical_device_key, masked_serial
from adbflow.runtime_contract import fixed_diagnostics, validate_envelope_dict
from adbflow.state import SecureStateRoot, StateSecurityError, _windows_dacl_state, _windows_sid
from adbflow.transport import AdbTrustError, ResultStatus, TransportResult

from tests.helpers import (
    OTHER_SERIAL, SERIAL, SSID, make_harness, conflict_responses, ok, pending_device, result, wifi_status_text,
)


HOST_VERSION = "Android Debug Bridge version 1.0.41\nVersion 37.0.3-16887417\n"


def commit_consistent_revoke_fixture(h, key: str) -> None:
    """Test-only controlled writer: advance both authoritative files under the held lock."""
    record_path = h.root.directory("auth") / f"{key}.json"
    anchor_path = h.root.directory("auth") / f"{key}.anchor.json"
    ledger_path = h.root.directory("locks") / f"{key}.authority.json"
    record = json.loads(record_path.read_text(encoding="ascii"))
    anchor = json.loads(anchor_path.read_text(encoding="ascii"))
    record["revocation_epoch"] = max(record["revocation_epoch"], anchor["revocation_high_water"]) + 1
    record["authority_generation"] += 1
    record["revoked_at"] = h.clock.now().isoformat()
    anchor["revocation_high_water"] = record["revocation_epoch"]
    anchor["authority_generation"] = record["authority_generation"]
    anchor["authority_record_sha256"] = AuthorizationStore._digest(record)
    record_path.write_text(json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":")), encoding="ascii")
    anchor_path.write_text(json.dumps(anchor, ensure_ascii=True, sort_keys=True, separators=(",", ":")), encoding="ascii")
    ledger_path.write_text(json.dumps(anchor, ensure_ascii=True, sort_keys=True, separators=(",", ":")), encoding="ascii")


def workspace_env() -> dict[str, str]:
    env = os.environ.copy()
    source = Path(__file__).resolve().parents[1] / "src"
    env["PYTHONPATH"] = str(source) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return env


WORKER = r"""
import sys, time
from datetime import datetime, timezone
from pathlib import Path
from adbflow.auth import AuthorizationStore
from adbflow.locking import CanonicalLockManager
from adbflow.redaction import canonical_device_key
from adbflow.state import SecureStateRoot

root = SecureStateRoot(Path(sys.argv[1]))
serial, mode, gate, marker, hold = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], float(sys.argv[6])
store = AuthorizationStore(root)
if gate:
    while not Path(gate).exists():
        time.sleep(0.005)
if marker:
    Path(marker).write_text("ready", encoding="ascii")
now = datetime.now(timezone.utc)
if mode == "revoke_hold":
    manager = CanonicalLockManager(root)
    with manager.acquire(serial, 5000) as lock:
        if marker:
            Path(marker).write_text("holding", encoding="ascii")
        value = store.revoke_locked(lock, serial, now)
        print("RESULT " + ("ok" if value is not None else "none"), flush=True)
        time.sleep(hold)
elif mode == "revoke_wait":
    manager = CanonicalLockManager(root)
    with manager.acquire(serial, 5000) as lock:
        value = store.revoke_locked(lock, serial, now)
        print("RESULT " + ("ok" if value is not None else "none"), flush=True)
elif mode == "register":
    manager = CanonicalLockManager(root)
    try:
        with manager.acquire(serial, 5000) as lock:
            store.register_locked(lock, serial=serial, alias="race-a", ttl_minutes=30, purpose="phase1-open-wifi",
                                  actions=["check", "wifi_open_apply"],
                                  observed_inventory={"model": "model-a", "product": "product-a", "device": "device-a"}, now=now)
    except Exception:
        print("RESULT denied", flush=True)
    else:
        print("RESULT ok", flush=True)
elif mode == "approve_wait":
    manager = CanonicalLockManager(root)
    with manager.acquire(serial, 5000) as lock:
        value = store.approve_open_locked(lock, serial, "lab-open-network", "race-approved", now)
        print("RESULT " + ("ok" if value is not None else "none"), flush=True)
elif mode in ("anchor_corrupt", "anchor_missing", "anchor_mismatch"):
    manager = CanonicalLockManager(root)
    key = canonical_device_key(serial)
    path = root.directory("auth") / f"{key}.anchor.json"
    with manager.acquire(serial, 5000):
        if mode == "anchor_corrupt":
            path.write_text("{}", encoding="ascii")
        elif mode == "anchor_missing":
            path.unlink()
        else:
            import json
            anchor = json.loads(path.read_text(encoding="ascii"))
            anchor["authority_record_sha256"] = "0" * 64
            path.write_text(json.dumps(anchor), encoding="ascii")
        print("RESULT ok", flush=True)
"""


class SpawnedWorker:
    def __init__(self, test: unittest.TestCase, root: Path, mode: str, *, gate: Path | None = None,
                 marker: Path | None = None, hold: float = 0.0, serial: str = SERIAL) -> None:
        self.process = subprocess.Popen(
            [sys.executable, "-c", WORKER, str(root), serial, mode, str(gate or ""), str(marker or ""), str(hold)],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, env=workspace_env(),
        )
        test.addCleanup(self._stop)

    def _stop(self) -> None:
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait(timeout=5)
        for stream in (self.process.stdout, self.process.stderr):
            if stream:
                stream.close()

    def result(self) -> str:
        assert self.process.stdout is not None
        line = self.process.stdout.readline().strip()
        if not line:
            error = self.process.stderr.read() if self.process.stderr else ""
            raise AssertionError(error[-1000:])
        return line.removeprefix("RESULT ")


class V2EnvelopeAndTrustTests(unittest.TestCase):
    def test_envelope_validator_fails_closed_and_preserves_fixed_diagnostics(self) -> None:
        illegal = Outcome("inventory", "read_only", Reason.DEVICE_UNAUTHORIZED)
        envelope = illegal.envelope()
        validate_envelope_dict(envelope)
        self.assertEqual(envelope["schema_version"], "2.1")
        self.assertEqual(envelope["contract_id"], "adbflow-phase1-v2-hardened-r1")
        self.assertEqual(envelope["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(envelope["verified"])
        self.assertEqual(envelope["observations"], fixed_diagnostics(state_commit_failed=True))

        bad_data = Outcome(
            "inventory", "read_only", Reason.INVENTORY_OBSERVED,
            verified=True, verified_scope="HOST_INVENTORY", data={"items": []},
            observations={"transport_calls": float("nan")},
        )
        recovered = bad_data.envelope()
        self.assertEqual(recovered["reason_code"], "INVENTORY_OBSERVED")
        self.assertEqual(recovered["observations"], {})
        self.assertEqual(recovered["data"], {"items": []})
        validate_envelope_dict(recovered)
        with self.assertRaises(Exception):
            validate_envelope_dict(dict(recovered, verified=False))
        old = CONTRACT["v1_preservation_and_mapping"]["reason_mapping"]
        self.assertEqual(old["VERIFY_UNAVAILABLE"]["v2_reason_code"], "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(old["VERIFY_UNAVAILABLE"]["v2_verified"])
        self.assertEqual(old["INTENT_DISPOSED"]["v2_reason_code"], "LOCAL_DISPOSITION_RECORDED")
        self.assertIsNone(old["INTENT_DISPOSED"]["v2_verified"])

    def test_trust_pin_failure_is_reachable_for_all_nine_operations_without_write(self) -> None:
        cases = [
            ("inventory", Request("inventory", "read_only")),
            ("check", Request("check", "read_only", serial=SERIAL)),
            ("auth.register", Request("auth.register", "local_mutation", serial=SERIAL, alias="lab-a", ttl_minutes=30, purpose="phase1-acceptance", actions=("check",))),
            ("wifi.status", Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID)),
            ("wifi.connect", Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)),
            ("wifi.manual", Request("wifi.manual", "manual_report", serial=SERIAL, security="wpa2", human_report="completed", target_ssid=SSID)),
            ("wifi.recover", Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=SSID)),
            ("google.guide", Request("google.guide", "read_only", serial=SERIAL)),
            ("google.verify", Request("google.verify", "manual_report", serial=SERIAL, human_report="completed")),
        ]
        for operation, request in cases:
            with self.subTest(operation=operation):
                h = make_harness(register_serial=None if operation in ("inventory", "auth.register") else SERIAL)
                self.addCleanup(h.close)
                if operation == "wifi.connect":
                    h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
                h.transport.verify_trust_error = AdbTrustError("pin")
                outcome = h.service.execute(request)
                env = outcome.envelope()
                self.assertEqual(env["reason_code"], "PRODUCTION_ADB_UNTRUSTED")
                self.assertFalse(env["verified"])
                self.assertFalse(env["write_dispatched"])
                self.assertEqual(env["verified_scope"], "NONE")
                self.assertIsNone(env["device"])
                self.assertEqual(h.transport.mutation_calls(), [])

    def test_protected_apply_and_dry_run_do_not_call_pin(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        protected = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="wpa3"))
        self.assertEqual(protected.envelope()["reason_code"], "CREDENTIAL_CHANNEL_UNAVAILABLE")
        self.assertEqual(h.transport.verify_count, 0)
        dry = h.cli(["wifi", "connect", "--serial", SERIAL, "--security", "open"])[1]
        self.assertEqual(dry["reason_code"], "PLAN_ONLY")
        self.assertIsNone(dry["verified"])
        self.assertIsNone(dry["device"])
        self.assertEqual(h.transport.verify_count, 0)

    def test_usb_eligibility_requires_host_physical_evidence_not_serial_shape(self) -> None:
        no_evidence = b"List of devices attached\nSYNTHETIC-SERIAL-01\tdevice model:LabModel\n"
        self.assertFalse(parse_inventory(no_evidence)[0].usb_eligible)
        ambiguous = b"List of devices attached\nSYNTHETIC-SERIAL-01\tdevice usb:1-2 usb:2-1\n"
        self.assertFalse(parse_inventory(ambiguous)[0].usb_eligible)
        h = make_harness(register_serial=None)
        self.addCleanup(h.close)
        h.transport.always("version", ok(HOST_VERSION))
        h.transport.always("devices -l", ok(no_evidence.decode("ascii")))
        outcome = h.service.execute(Request(
            "auth.register", "local_mutation", serial=SERIAL, alias="lab-a",
            ttl_minutes=30, purpose="phase1-acceptance", actions=("check",),
        ))
        self.assertEqual(outcome.envelope()["reason_code"], "TRANSPORT_DISCONNECTED")
        self.assertFalse(outcome.envelope()["verified"])
        self.assertIsNone(outcome.envelope()["device"])
        self.assertEqual(list(h.root.directory("auth").glob("*.json")), [])

    def test_anomalous_stderr_is_unknown_and_never_dispatched(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.transport.on("get-state", TransportResult(
            ResultStatus.EXITED, True, returncode=0, stdout=b"device\n",
            stderr_present=True, stderr_anomalous=True,
        ))
        outcome = h.service.execute(Request("check", "read_only", serial=SERIAL))
        env = outcome.envelope()
        self.assertEqual(env["reason_code"], "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(env["verified"])
        self.assertFalse(env["write_dispatched"])
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_post_write_associating_or_completed_without_address_is_unknown_not_negative(self) -> None:
        variants = [
            wifi_status_text(SSID, ip=None),
            'Wifi is enabled\nWifiInfo: SSID: "lab-open-network", IP: /0.0.0.0, Supplicant state: COMPLETED\n',
        ]
        for post_text in variants:
            with self.subTest(post=post_text):
                h = make_harness()
                self.addCleanup(h.close)
                h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
                conflict_responses(h.transport)
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.always(("shell", "cmd", "wifi", "status"), ok(post_text))
                h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
                outcome = h.service.execute(Request(
                    "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
                ))
                env = outcome.envelope()
                validate_envelope_dict(env)
                self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
                self.assertIsNone(env["verified"])
                self.assertTrue(env["write_dispatched"])
                self.assertFalse(env["observed_transition"])
                pending = h.service.intents.list_safe()
                self.assertEqual(len(pending), 1)
                self.assertEqual(pending[0]["phase"], "dispatched")
                self.assertIsNone(pending[0]["verified"])
                self.assertEqual(list(h.root.directory("intent-history").glob("*.json")), [])

    def test_mixed_disconnected_and_associating_post_samples_remain_unknown(self) -> None:
        samples = [wifi_status_text(), wifi_status_text(SSID, ip=None)]
        contradictory = (
            'Wifi is enabled\nSupplicant state: DISCONNECTED\n'
            'Supplicant state: ASSOCIATING\nIP: /0.0.0.0\n'
        )
        for case_name, post_samples in (
            ("two-sample-mix", samples),
            ("contradictory-same-sample", [contradictory, contradictory]),
        ):
            with self.subTest(case=case_name):
                h = make_harness()
                self.addCleanup(h.close)
                h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
                conflict_responses(h.transport)
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                for post_sample in post_samples:
                    h.transport.on(("shell", "cmd", "wifi", "status"), ok(post_sample))
                h.transport.always(("shell", "cmd", "wifi", "status"), ok(post_samples[-1]))
                h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
                outcome = h.service.execute(Request(
                    "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
                ))
                env = outcome.envelope()
                self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
                self.assertIsNone(env["verified"])
                self.assertTrue(env["write_dispatched"])
                self.assertFalse(env["observed_transition"])
                pending = h.service.intents.pending(canonical_device_key(SERIAL))
                self.assertEqual(pending["phase"], "dispatched")
                self.assertIsNone(pending["verified"])
                self.assertEqual(list(h.root.directory("intent-history").glob("*.json")), [])

    def test_enabled_disabled_power_conflicts_are_unknown_before_and_after_write(self) -> None:
        contradictions = [
            "Wifi is enabled\nWifi is disabled\n",
            "Wifi is enabled\nWifi is disabled\nSupplicant state: COMPLETED\nSSID: lab-open-network\nIP: /10.2.3.4\n",
            "Wifi is disabled\nSupplicant state: COMPLETED\nSSID: lab-open-network\nIP: /10.2.3.4\n",
        ]
        for text in contradictions:
            snapshot = parse_wifi_status(text.encode("utf-8"), SSID)
            self.assertIsNotNone(snapshot)
            self.assertTrue(snapshot.intermediate)
            self.assertFalse(snapshot.observable)
        positive_disabled = parse_wifi_status(wifi_status_text(enabled=False).encode(), SSID)
        self.assertTrue(positive_disabled.observable and not positive_disabled.intermediate)
        enabled_disconnected = parse_wifi_status(wifi_status_text().encode(), SSID)
        self.assertTrue(enabled_disconnected.observable and not enabled_disconnected.intermediate)

        h = make_harness()
        self.addCleanup(h.close)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(contradictions[0]))
        status = h.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assertEqual(status.envelope()["reason_code"], "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(status.envelope()["verified"])
        self.assertEqual(h.transport.mutation_calls(), [])

        h2 = make_harness()
        self.addCleanup(h2.close)
        h2.store.approve_open(SERIAL, SSID, "lab-approved", h2.clock.now())
        conflict_responses(h2.transport)
        h2.transport.always(("shell", "cmd", "wifi", "status"), ok(contradictions[2]))
        pre = h2.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assertEqual(pre.envelope()["reason_code"], "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(pre.envelope()["verified"])
        self.assertEqual(h2.transport.mutation_calls(), [])
        self.assertEqual(h2.service.intents.list_safe(), [])

        for contradiction in contradictions:
            with self.subTest(post=contradiction):
                h3 = make_harness()
                self.addCleanup(h3.close)
                h3.store.approve_open(SERIAL, SSID, "lab-approved", h3.clock.now())
                conflict_responses(h3.transport)
                h3.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h3.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h3.transport.always(("shell", "cmd", "wifi", "status"), ok(contradiction))
                h3.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
                post = h3.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assertEqual(post.envelope()["reason_code"], "OUTCOME_UNKNOWN")
                self.assertIsNone(post.envelope()["verified"])
                self.assertTrue(post.envelope()["write_dispatched"])
                self.assertFalse(post.envelope()["observed_transition"])
                pending = h3.service.intents.pending(canonical_device_key(SERIAL))
                self.assertEqual(pending["phase"], "dispatched")
                self.assertIsNone(pending["verified"])
                self.assertEqual(list(h3.root.directory("intent-history").glob("*.json")), [])

    def test_empty_or_incomplete_auxiliary_evidence_blocks_as_unknown_not_clear(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(
            h.transport,
            connectivity="NetworkAgentInfo transports: WIFI\n",
        )
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        incomplete = h.service.execute(Request(
            "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
        ))
        self.assertEqual(incomplete.envelope()["reason_code"], "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(incomplete.envelope()["verified"])
        self.assertFalse(incomplete.envelope()["write_dispatched"])
        self.assertEqual(h.transport.mutation_calls(), [])

        h_conflict = make_harness()
        self.addCleanup(h_conflict.close)
        h_conflict.store.approve_open(SERIAL, SSID, "lab-approved", h_conflict.clock.now())
        conflict_responses(
            h_conflict.transport,
            connectivity=(
                "NetworkAgentInfo transports: WIFI\n"
                "VPN transport: CLEAR\n"
                "VPN transport: ACTIVE\n"
                "Captive portal: CLEAR\n"
            ),
        )
        h_conflict.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        contradictory = h_conflict.service.execute(Request(
            "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
        ))
        self.assertEqual(contradictory.envelope()["reason_code"], "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(contradictory.envelope()["verified"])
        self.assertEqual(h_conflict.transport.mutation_calls(), [])

        h2 = make_harness()
        self.addCleanup(h2.close)
        h2.store.approve_open(SERIAL, SSID, "lab-approved", h2.clock.now())
        conflict_responses(h2.transport, proxy="")
        h2.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        empty_proxy = h2.service.execute(Request(
            "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
        ))
        self.assertEqual(empty_proxy.envelope()["reason_code"], "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(empty_proxy.envelope()["verified"])
        self.assertEqual(h2.transport.mutation_calls(), [])

        h3 = make_harness()
        self.addCleanup(h3.close)
        for package in ("com.google.android.gms", "com.google.android.gsf", "com.android.vending"):
            h3.transport.always(("shell", "pm", "list", "packages", package), ok(""))
        empty_packages = h3.service.execute(Request("google.guide", "read_only", serial=SERIAL))
        self.assertEqual(empty_packages.envelope()["reason_code"], "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(empty_packages.envelope()["verified"])

    def test_cancel_is_reachable_pre_popen_and_post_popen_is_unknown(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.cancel.cancel()
        cancelled = h.service.execute(Request("check", "read_only", serial=SERIAL))
        env = cancelled.envelope()
        self.assertEqual(env["reason_code"], "USER_CANCELLED")
        self.assertIsNone(env["verified"])
        self.assertFalse(env["write_dispatched"])
        self.assertEqual(h.transport.device_calls, [])

        h2 = make_harness()
        self.addCleanup(h2.close)
        h2.store.approve_open(SERIAL, SSID, "lab-approved", h2.clock.now())
        conflict_responses(h2.transport)
        h2.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        original_arm = h2.service.intents.arm
        def arm_then_cancel(*args, **kwargs):
            record = original_arm(*args, **kwargs)
            h2.cancel.cancel()
            return record
        with mock.patch.object(h2.service.intents, "arm", side_effect=arm_then_cancel):
            pre = h2.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assertEqual(pre.envelope()["reason_code"], "USER_CANCELLED")
        self.assertIsNone(pre.envelope()["verified"])
        self.assertFalse(pre.envelope()["write_dispatched"])
        self.assertEqual(h2.transport.mutation_calls(), [])
        self.assertEqual(h2.service.intents.list_safe(), [])
        self.assertEqual(len(list(h2.root.directory("intent-history").glob("*.aborted.json"))), 1)

        h3 = make_harness()
        self.addCleanup(h3.close)
        h3.store.approve_open(SERIAL, SSID, "lab-approved", h3.clock.now())
        conflict_responses(h3.transport)
        h3.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h3.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            lambda _s, _a, _c: h3.cancel.cancel() or result(ResultStatus.CANCELLED, initiated=True),
        )
        post = h3.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        env = post.envelope()
        self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
        self.assertTrue(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        pending = h3.service.intents.list_safe()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["phase"], "dispatched")

    def test_cancel_token_does_not_add_reasons_to_local_only_operations(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.cancel.cancel()
        self.assertEqual(h.service.execute(Request("auth.list", "local_read_only")).reason, Reason.AUTHORIZATION_LISTED)
        self.assertEqual(h.service.execute(Request("intent.list", "local_read_only")).reason, Reason.INTENT_LISTED)
        revoked = h.service.execute(Request("auth.revoke", "local_mutation", serial=SERIAL))
        self.assertEqual(revoked.reason, Reason.AUTHORIZATION_REVOKED)
        record = IntentStore(h.root).arm(canonical_device_key(SERIAL), h.clock.now(), pending_device(h))
        disposed = h.service.execute(Request(
            "intent.dispose", "local_mutation", serial=SERIAL,
            intent_id=record["intent_id"], confirm_local_disposition=True,
        ))
        self.assertEqual(disposed.reason, Reason.LOCAL_DISPOSITION_RECORDED)
        self.assertIsNone(disposed.verified)

    def test_auth_mask_and_alias_are_per_install_keyed_and_no_raw_serial_is_persisted(self) -> None:
        first = make_harness()
        second = make_harness()
        self.addCleanup(first.close)
        self.addCleanup(second.close)
        key = canonical_device_key(SERIAL)
        for h in (first, second):
            h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
            with h.service.locks.acquire(SERIAL) as lock:
                h.service.intents.arm(key, h.clock.now(), pending_device(h))
        first_record = first.store.raw_lookup(SERIAL)
        second_record = second.store.raw_lookup(SERIAL)
        self.assertNotEqual(first_record["masked_serial"], second_record["masked_serial"])
        self.assertNotEqual(first_record["alias"], second_record["alias"])
        self.assertNotEqual(first_record["masked_serial"], masked_serial(SERIAL))
        self.assertNotIn(SERIAL, first_record["masked_serial"])
        for h in (first, second):
            for path in h.root.root.rglob("*"):
                if path.is_file():
                    self.assertNotIn(SERIAL, path.read_bytes().decode("latin-1"))
        envelope = first.service.execute(Request("check", "read_only", serial=SERIAL)).envelope()
        self.assertEqual(envelope["device"]["masked_serial"], first_record["masked_serial"])
        self.assertEqual(envelope["device"]["alias"], first_record["alias"])
        self.assertNotIn(SERIAL, json.dumps(envelope))
        self.assertNotIn(hashlib.sha256(SERIAL.encode()).hexdigest()[:12], json.dumps(envelope))

    def test_existing_authority_never_regenerates_deleted_installation_mapping_key(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.transport.always("version", ok(HOST_VERSION))
        h.transport.always("devices -l", ok(
            f"List of devices attached\n{SERIAL}\tdevice usb:1-1 product:LabProduct model:LabModel device:labdev\n"
        ))
        mapping_key = h.root.directory("auth") / "authority-map.key"
        before = h.store.raw_lookup(SERIAL)
        mapping_key.unlink()
        outcome = h.service.execute(Request(
            "auth.register", "local_mutation", serial=SERIAL, alias="replace-alias",
            ttl_minutes=30, purpose="phase1-acceptance", actions=("check", "wifi_open_apply"),
        ))
        self.assertEqual(outcome.envelope()["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(outcome.envelope()["verified"])
        self.assertFalse(mapping_key.exists())
        after = h.store.raw_lookup(SERIAL)
        self.assertEqual(after, before)
        self.assertEqual(after["masked_serial"], before["masked_serial"])
        self.assertEqual(after["alias"], before["alias"])

    def test_missing_or_corrupt_authority_key_blocks_same_and_different_serial_register(self) -> None:
        for corruption in ("missing", "short", "long"):
            with self.subTest(corruption=corruption):
                h = make_harness()
                self.addCleanup(h.close)
                h.transport.always("version", ok(HOST_VERSION))
                h.transport.always("devices -l", ok(
                    f"List of devices attached\n"
                    f"{SERIAL}\tdevice usb:1-1 product:LabProduct model:LabModel device:labdev\n"
                    f"{OTHER_SERIAL}\tdevice usb:1-2 product:LabProduct model:LabModel device:labdev\n"
                ))
                key_dir = h.root.directory("auth")
                mapping = key_dir / "authority-map.key"
                before_raw = h.store.raw_lookup(SERIAL)
                if corruption == "missing":
                    mapping.unlink()
                elif corruption == "short":
                    mapping.write_bytes(b"short")
                else:
                    mapping.write_bytes(b"x" * 33)
                before_files = {p.name: p.read_bytes() for p in key_dir.iterdir()}
                for serial in (SERIAL, OTHER_SERIAL):
                    with self.subTest(serial=serial):
                        outcome = h.service.execute(Request(
                            "auth.register", "local_mutation", serial=serial, alias="replacement",
                            ttl_minutes=30, purpose="phase1-acceptance",
                            actions=("check", "wifi_open_apply"),
                        ))
                        env = outcome.envelope()
                        validate_envelope_dict(env)
                        self.assertEqual(env["reason_code"], "INTERNAL_ERROR")
                        self.assertIsNone(env["verified"])
                        self.assertFalse(env["write_dispatched"])
                        self.assertTrue(env["observations"]["state_commit_failed"])
                        self.assertEqual({p.name: p.read_bytes() for p in key_dir.iterdir()}, before_files)
                        self.assertEqual(h.store.raw_lookup(SERIAL), before_raw)
                        self.assertIsNone(h.store.raw_lookup(OTHER_SERIAL))
                approval_attempt = h.service.execute(Request(
                    "auth.approve-open", "local_mutation", serial=SERIAL,
                    security="open", target_ssid=SSID, approval_ref="blocked-approval",
                ))
                approval_env = approval_attempt.envelope()
                validate_envelope_dict(approval_env)
                self.assertEqual(approval_env["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(approval_env["verified"])
                self.assertTrue(approval_env["observations"]["state_commit_failed"])
                self.assertEqual({p.name: p.read_bytes() for p in key_dir.iterdir()}, before_files)

    def test_cross_process_other_serial_cannot_recreate_deleted_installation_key(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        key_dir = h.root.directory("auth")
        before = {p.name: p.read_bytes() for p in key_dir.iterdir()}
        (key_dir / "authority-map.key").unlink()
        denied_worker = SpawnedWorker(
            self, Path(h.temp.name), "register", serial=OTHER_SERIAL,
        )
        self.assertEqual(denied_worker.result(), "denied")
        self.assertFalse((key_dir / "authority-map.key").exists())
        self.assertEqual((key_dir / "open-approval.key").read_bytes(), before["open-approval.key"])
        self.assertIsNone(h.store.raw_lookup(OTHER_SERIAL))
        after = {p.name: p.read_bytes() for p in key_dir.iterdir() if p.name != "authority-map.key"}
        self.assertEqual(after, {name: data for name, data in before.items() if name != "authority-map.key"})

    def test_approval_key_is_installation_lifecycle_bound_and_never_regenerated(self) -> None:
        for key_name in ("authority-map.key", "open-approval.key"):
            for corruption in ("missing", "short", "long"):
                with self.subTest(key_name=key_name, corruption=corruption):
                    h = make_harness()
                    self.addCleanup(h.close)
                    h.transport.always("version", ok(HOST_VERSION))
                    h.transport.always("devices -l", ok(
                        f"List of devices attached\n"
                        f"{SERIAL}\tdevice usb:1-1 product:LabProduct model:LabModel device:labdev\n"
                        f"{OTHER_SERIAL}\tdevice usb:1-2 product:LabProduct model:LabModel device:labdev\n"
                    ))
                    h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
                    key_dir = h.root.directory("auth")
                    approval_key = key_dir / key_name
                    self.assertEqual(len(approval_key.read_bytes()), 32)
                    raw_before = h.store.raw_lookup(SERIAL)
                    if corruption == "missing":
                        approval_key.unlink()
                    elif corruption == "short":
                        approval_key.write_bytes(b"short")
                    else:
                        approval_key.write_bytes(b"x" * 33)
                    files_before = {p.name: p.read_bytes() for p in key_dir.iterdir()}
                    requests = (
                        Request(
                            "auth.register", "local_mutation", serial=SERIAL, alias="replace-a",
                            ttl_minutes=30, purpose="phase1-acceptance", actions=("check",),
                        ),
                        Request(
                            "auth.register", "local_mutation", serial=OTHER_SERIAL, alias="replace-b",
                            ttl_minutes=30, purpose="phase1-acceptance", actions=("check",),
                        ),
                        Request(
                            "auth.approve-open", "local_mutation", serial=SERIAL,
                            security="open", target_ssid="different-open-network", approval_ref="new-approved",
                        ),
                    )
                    for request in requests:
                        with self.subTest(operation=request.operation, serial=request.serial):
                            outcome = h.service.execute(request)
                            env = outcome.envelope()
                            validate_envelope_dict(env)
                            self.assertEqual(env["reason_code"], "INTERNAL_ERROR")
                            self.assertIsNone(env["verified"])
                            self.assertFalse(env["write_dispatched"])
                            self.assertTrue(env["observations"]["state_commit_failed"])
                            self.assertEqual({p.name: p.read_bytes() for p in key_dir.iterdir()}, files_before)
                            self.assertEqual(h.store.raw_lookup(SERIAL), raw_before)
                            self.assertIsNone(h.store.raw_lookup(OTHER_SERIAL))
                    with self.assertRaises(StateSecurityError):
                        h.store.allows_open(SERIAL, SSID, h.clock.now())
                    self.assertEqual({p.name: p.read_bytes() for p in key_dir.iterdir()}, files_before)

    def test_virgin_install_initializes_both_keys_once_and_reuses_them(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="adbflow-virgin-install-")
        self.addCleanup(temp.cleanup)
        root = SecureStateRoot(Path(temp.name))
        store = AuthorizationStore(root)
        now = datetime.now(timezone.utc)
        from adbflow.m7 import commitment_sidecar
        installation_key = bytes(range(32))
        root.atomic_bytes_new("auth", "authority-map.key", installation_key)
        root.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(installation_key, created_at=now))
        self.assertEqual(sorted(path.name for path in root.directory("auth").iterdir()), ["authority-map.commitment.json", "authority-map.key"])
        first = store.register(
            serial=SERIAL, alias="virgin-a", ttl_minutes=30, purpose="phase1-acceptance",
            actions=["check", "wifi_open_apply"],
            observed_inventory={"model": "Pixel 9 Pro", "product": "Pixel 9 Pro", "device": "Pixel 9 Pro"},
            now=now,
        )
        key_dir = root.directory("auth")
        mapping = (key_dir / "authority-map.key").read_bytes()
        approval = (key_dir / "open-approval.key").read_bytes()
        self.assertEqual(len(mapping), 32)
        self.assertEqual(len(approval), 32)
        self.assertEqual(len(store.approve_open(SERIAL, SSID, "virgin-approved", now)["approved_open_refs"]), 1)
        second = store.register(
            serial=OTHER_SERIAL, alias="virgin-b", ttl_minutes=30, purpose="phase1-acceptance",
            actions=["check"],
            observed_inventory={"model": "Pixel 9 Pro", "product": "Pixel 9 Pro", "device": "Pixel 9 Pro"},
            now=now,
        )
        self.assertEqual((key_dir / "authority-map.key").read_bytes(), mapping)
        self.assertEqual((key_dir / "open-approval.key").read_bytes(), approval)
        self.assertNotEqual(first["alias"], second["alias"])
        self.assertNotEqual(first["masked_serial"], second["masked_serial"])
        decision, allowed = store.allows_open(SERIAL, SSID, now)
        self.assertIs(decision.status, AuthStatus.OK)
        self.assertTrue(allowed)

    def test_orphan_anchor_or_epoch_ledger_never_allows_key_reseed(self) -> None:
        for retained in ("anchor", "ledger"):
            with self.subTest(retained=retained):
                h = make_harness()
                self.addCleanup(h.close)
                key = canonical_device_key(SERIAL)
                auth_dir = h.root.directory("auth")
                lock_dir = h.root.directory("locks")
                main = auth_dir / f"{key}.json"
                anchor = auth_dir / f"{key}.anchor.json"
                ledger = lock_dir / f"{key}.authority.json"
                (auth_dir / "authority-map.key").unlink()
                main.unlink()
                if retained == "anchor":
                    ledger.unlink()
                else:
                    anchor.unlink()
                auth_before = {p.name: p.read_bytes() for p in auth_dir.iterdir()}
                ledger_before = {p.name: p.read_bytes() for p in lock_dir.glob("*.authority.json")}
                with self.assertRaises(StateSecurityError):
                    h.store.register(
                        serial=OTHER_SERIAL, alias="must-not-seed", ttl_minutes=30,
                        purpose="phase1-acceptance", actions=["check"],
                        observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"},
                        now=h.clock.now(),
                    )
                self.assertFalse((auth_dir / "authority-map.key").exists())
                self.assertEqual({p.name: p.read_bytes() for p in auth_dir.iterdir()}, auth_before)
                self.assertEqual(
                    {p.name: p.read_bytes() for p in lock_dir.glob("*.authority.json")},
                    ledger_before,
                )
                self.assertIsNone(h.store.raw_lookup(OTHER_SERIAL))


class B3CrossProcessAndFaultTests(unittest.TestCase):
    def test_real_cross_process_revokes_commit_epoch_exactly_once(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        gate = Path(h.temp.name) / "go"
        workers = [
            SpawnedWorker(self, Path(h.temp.name), "revoke_wait", gate=gate)
            for _ in range(4)
        ]
        gate.write_text("go", encoding="ascii")
        results = [worker.result() for worker in workers]
        self.assertEqual(results.count("ok"), 1)
        self.assertEqual(results.count("none"), 3)
        final = h.store.raw_lookup(SERIAL)
        self.assertIsNotNone(final)
        self.assertEqual(final["revocation_epoch"], 1)
        self.assertEqual(final["authority_generation"], 1)

    def test_real_cross_process_approve_and_revoke_preserve_epoch_and_revocation(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        gate = Path(h.temp.name) / "race-go"
        approver = SpawnedWorker(self, Path(h.temp.name), "approve_wait", gate=gate)
        revoker = SpawnedWorker(self, Path(h.temp.name), "revoke_wait", gate=gate)
        gate.write_text("go", encoding="ascii")
        approver.result()
        revoker.result()
        final = h.store.raw_lookup(SERIAL)
        self.assertIsNotNone(final)
        self.assertEqual(final["revocation_epoch"], 1)
        self.assertIsNotNone(final["revoked_at"])
        self.assertGreaterEqual(final["authority_generation"], 1)
        decision = h.store.decision(SERIAL, "wifi_open_apply", datetime.now(timezone.utc))
        self.assertIs(decision.status, AuthStatus.EXPIRED)

    def test_revoke_before_popen_waits_for_real_lock_and_blocks_all_writes(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.service.locks._clock = SystemClock()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        marker = Path(h.temp.name) / "holding"
        worker = SpawnedWorker(self, Path(h.temp.name), "revoke_hold", marker=marker, hold=0.35)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and (
            not marker.exists() or marker.read_text(encoding="ascii") != "holding"
        ):
            time.sleep(0.01)
        self.assertEqual(marker.read_text(encoding="ascii"), "holding")
        outcome = h.service.execute(Request(
            "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
            lock_wait_ms=2000,
        ))
        self.assertEqual(worker.result(), "ok")
        env = outcome.envelope()
        self.assertEqual(env["reason_code"], "AUTHORIZATION_EXPIRED")
        self.assertFalse(env["verified"])
        self.assertFalse(env["write_dispatched"])
        self.assertEqual(h.transport.mutation_calls(), [])
        self.assertEqual(h.store.raw_lookup(SERIAL)["revocation_epoch"], 1)

    def test_revoke_after_fake_popen_is_blocked_then_preserves_dispatch_fact(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        entered, release = threading.Event(), threading.Event()
        def paused_popen(_serial, _args, _cancel):
            entered.set()
            if not release.wait(5):
                raise RuntimeError("test coordination timeout")
            return result(ResultStatus.EXITED, initiated=True, returncode=0, stdout=b"Connection initiated\n")
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), paused_popen)
        holder: list[object] = []
        errors: list[BaseException] = []
        def apply() -> None:
            try:
                holder.append(h.service.execute(Request(
                    "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
                )))
            except BaseException as exc:
                errors.append(exc)
        thread = threading.Thread(target=apply, daemon=True)
        thread.start()
        self.assertTrue(entered.wait(5))
        marker = Path(h.temp.name) / "revoke-ready"
        worker = SpawnedWorker(self, Path(h.temp.name), "revoke_wait", marker=marker)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not marker.exists():
            time.sleep(0.01)
        self.assertTrue(marker.exists())
        time.sleep(0.15)
        self.assertIsNone(worker.process.poll())
        release.set()
        thread.join(timeout=10)
        self.assertFalse(errors)
        self.assertEqual(len(holder), 1)
        outcome = holder[0]
        env = outcome.envelope()
        self.assertTrue(env["write_dispatched"])
        self.assertFalse(env["observed_transition"])
        self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
        self.assertEqual(worker.result(), "ok")
        self.assertEqual(h.store.raw_lookup(SERIAL)["revocation_epoch"], 1)
        before = len(h.transport.mutation_calls())
        blocked = h.service.execute(Request(
            "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
        ))
        self.assertEqual(blocked.envelope()["reason_code"], "AUTHORIZATION_EXPIRED")
        self.assertFalse(blocked.envelope()["write_dispatched"])
        self.assertEqual(len(h.transport.mutation_calls()), before)

    def test_revoked_authorization_cannot_be_reactivated_by_existing_operations(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.transport.always("version", ok(HOST_VERSION))
        h.transport.always("devices -l", ok(
            f"List of devices attached\n{SERIAL}\tdevice usb:1-1 product:LabProduct model:LabModel device:labdev\n"
        ))
        key = canonical_device_key(SERIAL)
        revoked = h.service.execute(Request("auth.revoke", "local_mutation", serial=SERIAL))
        self.assertEqual(revoked.envelope()["reason_code"], "AUTHORIZATION_REVOKED")
        authority = h.root.directory("auth") / f"{key}.json"
        anchor = h.root.directory("auth") / f"{key}.anchor.json"
        persisted = (authority.read_bytes(), anchor.read_bytes())
        reregister = h.service.execute(Request(
            "auth.register", "local_mutation", serial=SERIAL, alias="new-alias",
            ttl_minutes=30, purpose="phase1-acceptance", actions=("check", "wifi_open_apply"),
        ))
        self.assertEqual(reregister.envelope()["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(reregister.envelope()["verified"])
        self.assertEqual((authority.read_bytes(), anchor.read_bytes()), persisted)
        raw = h.store.raw_lookup(SERIAL)
        self.assertIsNotNone(raw["revoked_at"])
        self.assertEqual(raw["revocation_epoch"], 1)
        approve = h.service.execute(Request(
            "auth.approve-open", "local_mutation", serial=SERIAL,
            security="open", target_ssid=SSID, approval_ref="new-approved",
        ))
        self.assertEqual(approve.envelope()["reason_code"], "AUTHORIZATION_EXPIRED")
        self.assertNotIn("new-approved", json.dumps(h.store.raw_lookup(SERIAL)))

    def test_higher_legal_revoke_after_popen_preserves_primary_and_blocks_future_write(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        key = canonical_device_key(SERIAL)
        def wrote_and_advanced(_serial, _args, _cancel):
            commit_consistent_revoke_fixture(h, key)
            return ok("Connection initiated\n")
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), wrote_and_advanced)
        outcome = h.service.execute(Request(
            "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
        ))
        env = outcome.envelope()
        self.assertTrue(env["write_dispatched"])
        self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
        self.assertFalse(env["verified"])
        self.assertEqual(h.store.raw_lookup(SERIAL)["revocation_epoch"], 1)
        before = len(h.transport.mutation_calls())
        blocked = h.service.execute(Request(
            "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
        ))
        self.assertEqual(blocked.envelope()["reason_code"], "AUTHORIZATION_EXPIRED")
        self.assertEqual(len(h.transport.mutation_calls()), before)

    def test_restored_old_authority_snapshot_cannot_lower_epoch_or_clear_revocation(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        key = canonical_device_key(SERIAL)
        record_path = h.root.directory("auth") / f"{key}.json"
        old_record = record_path.read_bytes()
        self.assertTrue(h.store.revoke(SERIAL, h.clock.now()))
        self.assertEqual(h.store.raw_lookup(SERIAL)["revocation_epoch"], 1)
        record_path.write_bytes(old_record)
        failed = h.service.execute(Request("check", "read_only", serial=SERIAL))
        self.assertEqual(failed.envelope()["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(failed.envelope()["verified"])
        self.assertEqual(h.transport.calls, [])

    def test_restoring_old_authority_and_anchor_pair_cannot_rollback_monotonic_root(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.transport.always("version", ok(HOST_VERSION))
        h.transport.always("devices -l", ok(
            f"List of devices attached\n{SERIAL}\tdevice usb:1-1 product:LabProduct model:LabModel device:labdev\n"
        ))
        key = canonical_device_key(SERIAL)
        authority = h.root.directory("auth") / f"{key}.json"
        anchor = h.root.directory("auth") / f"{key}.anchor.json"
        old_pair = (authority.read_bytes(), anchor.read_bytes())
        self.assertTrue(h.store.revoke(SERIAL, h.clock.now()))
        authority.write_bytes(old_pair[0])
        anchor.write_bytes(old_pair[1])
        ledger = h.root.directory("locks") / f"{key}.authority.json"
        high_water = json.loads(ledger.read_text(encoding="ascii"))["revocation_high_water"]
        self.assertEqual(high_water, 1)
        for request in (
            Request("check", "read_only", serial=SERIAL),
            Request("auth.register", "local_mutation", serial=SERIAL, alias="again", ttl_minutes=30, purpose="phase1-acceptance", actions=("check", "wifi_open_apply")),
            Request("auth.approve-open", "local_mutation", serial=SERIAL, security="open", target_ssid=SSID, approval_ref="again"),
            Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID),
        ):
            with self.subTest(operation=request.operation):
                outcome = h.service.execute(request)
                self.assertEqual(outcome.envelope()["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(outcome.envelope()["verified"])
                self.assertFalse(outcome.envelope()["write_dispatched"])
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_valid_old_record_after_popen_is_inconsistent_unknown_and_not_archived(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        key = canonical_device_key(SERIAL)
        record_path = h.root.directory("auth") / f"{key}.json"
        old_record = record_path.read_bytes()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        def rollback_after_start(_serial, _args, _cancel):
            record_path.write_bytes(old_record)
            return ok("Connection initiated\n")
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), rollback_after_start)
        outcome = h.service.execute(Request(
            "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
        ))
        env = outcome.envelope()
        self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
        self.assertTrue(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        pending = h.service.intents.pending(key)
        self.assertEqual(pending["phase"], "dispatched")
        self.assertIsNone(pending["verified"])
        self.assertEqual(list(h.root.directory("intent-history").glob("*.json")), [])

    def test_anchor_rename_failure_after_popen_is_unknown_and_future_work_fails_closed(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        key = canonical_device_key(SERIAL)
        held: list[object] = []
        original_acquire = h.service.locks.acquire
        def capture(*args, **kwargs):
            lock = original_acquire(*args, **kwargs)
            held.append(lock)
            return lock
        original_replace = os.replace
        def fail_anchor_rename(source, target):
            if str(target).endswith(".anchor.json"):
                raise OSError("rename fault")
            return original_replace(source, target)
        def wrote_then_revoke(_serial, _args, _cancel):
            h.store.revoke_locked(held[0], SERIAL, h.clock.now())
            return ok("Connection initiated\n")
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), wrote_then_revoke)
        with mock.patch.object(h.service.locks, "acquire", side_effect=capture), \
             mock.patch("adbflow.state.os.replace", side_effect=fail_anchor_rename):
            outcome = h.service.execute(Request(
                "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
            ))
        env = outcome.envelope()
        self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
        self.assertTrue(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        pending = h.service.intents.pending(key)
        self.assertEqual(pending["phase"], "dispatched")
        self.assertTrue(pending["write_dispatched"])
        self.assertEqual(pending["intent_id"], env["pending_intent_id"])
        self.assertEqual(pending["original_device"], env["device"])
        self.assertIsNone(pending["verified"])
        before = len(h.transport.calls)
        failed = h.service.execute(Request("check", "read_only", serial=SERIAL))
        self.assertEqual(failed.envelope()["reason_code"], "INTERNAL_ERROR")
        self.assertEqual(len(h.transport.calls), before)

    def test_final_popen_start_recheck_consumes_committed_epoch_without_write(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        original_arm = h.service.intents.arm
        key = canonical_device_key(SERIAL)
        def arm_then_commit_revocation(*args, **kwargs):
            record = original_arm(*args, **kwargs)
            commit_consistent_revoke_fixture(h, key)
            return record
        with mock.patch.object(h.service.intents, "arm", side_effect=arm_then_commit_revocation):
            outcome = h.service.execute(Request(
                "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
            ))
        env = outcome.envelope()
        self.assertEqual(env["reason_code"], "AUTHORIZATION_EXPIRED_BEFORE_WRITE")
        self.assertFalse(env["verified"])
        self.assertFalse(env["write_dispatched"])
        self.assertEqual(h.transport.mutation_calls(), [])
        self.assertEqual(h.service.intents.list_safe(), [])

    def test_corrupt_epoch_fails_closed_and_recovered_dispatch_keeps_terminal_result(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        key = canonical_device_key(SERIAL)
        auth_path = h.root.directory("auth") / f"{key}.json"
        current = json.loads(auth_path.read_text(encoding="ascii"))
        current["revocation_epoch"] = -1
        auth_path.write_text(json.dumps(current), encoding="ascii")
        failed = h.service.execute(Request("check", "read_only", serial=SERIAL))
        self.assertEqual(failed.envelope()["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(failed.envelope()["verified"])
        self.assertEqual(h.transport.calls, [])

        h2 = make_harness()
        self.addCleanup(h2.close)
        h2.store.approve_open(SERIAL, SSID, "lab-approved", h2.clock.now())
        conflict_responses(h2.transport)
        h2.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h2.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            ok("Connection initiated\n"),
        )
        with mock.patch.object(h2.service.intents, "mark_dispatched", side_effect=StateSecurityError("commit")):
            outcome = h2.service.execute(Request(
                "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
            ))
        env = outcome.envelope()
        self.assertEqual(env["reason_code"], "VERIFICATION_MISMATCH")
        self.assertTrue(env["write_dispatched"])
        self.assertIs(env["verified"], False)
        self.assertTrue(env["observations"]["state_commit_failed"])
        self.assertIsNone(h2.service.intents.pending(key))
        history = h2.root.directory("intent-history") / f"{env['pending_intent_id']}.mismatch.json"
        stored = json.loads(history.read_text(encoding="ascii"))
        self.assertEqual(stored["phase"], "dispatched")
        self.assertTrue(stored["write_dispatched"])
        self.assertEqual(stored["intent_id"], env["pending_intent_id"])
        self.assertEqual(stored["original_device"], env["device"])
        self.assertIs(stored["verified"], False)
        self.assertEqual(len(h2.transport.mutation_calls()), 1)

    def test_real_cross_process_register_and_revoke_preserve_monotonic_epoch(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        gate = Path(h.temp.name) / "register-race"
        registrar = SpawnedWorker(self, Path(h.temp.name), "register", gate=gate)
        revoker = SpawnedWorker(self, Path(h.temp.name), "revoke_wait", gate=gate)
        gate.write_text("go", encoding="ascii")
        try:
            register_result = registrar.result()
        except AssertionError:
            register_result = "rejected-after-revoke"
        if register_result == "denied":
            register_result = "rejected-after-revoke"
        self.assertIn(register_result, ("ok", "rejected-after-revoke"))
        self.assertEqual(revoker.result(), "ok")
        final = h.store.raw_lookup(SERIAL)
        self.assertIsNotNone(final)
        self.assertEqual(final["revocation_epoch"], 1)
        self.assertEqual(final["authority_generation"], 2 if register_result == "ok" else 1)
        self.assertIsNotNone(final["revoked_at"])

    def test_positive_fact_and_archive_faults_retain_verified_true(self) -> None:
        for fault in ("fact", "archive"):
            with self.subTest(fault=fault):
                h = make_harness()
                self.addCleanup(h.close)
                h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
                conflict_responses(h.transport)
                for text in (
                    wifi_status_text(), wifi_status_text(),
                    wifi_status_text(SSID, ip="10.2.3.4"), wifi_status_text(SSID, ip="10.2.3.4"),
                ):
                    h.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
                h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
                target = "record_terminal" if fault == "fact" else "archive"
                with mock.patch.object(h.service.intents, target, side_effect=StateSecurityError(fault)):
                    outcome = h.service.execute(Request(
                        "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
                    ))
                env = outcome.envelope()
                self.assertEqual(env["reason_code"], "WIFI_ASSOCIATION_AND_IP_OBSERVED")
                self.assertTrue(env["verified"])
                self.assertTrue(env["observed_transition"])
                self.assertTrue(env["write_dispatched"])
                self.assertTrue(env["observations"]["state_commit_failed"])
                pending = h.service.intents.pending(canonical_device_key(SERIAL))
                self.assertEqual(pending["phase"], "dispatched")
                if fault == "fact":
                    self.assertIsNone(pending["verified"])
                else:
                    self.assertTrue(pending["verified"])
                    recovered = h.service.execute(Request(
                        "wifi.recover", "read_only", serial=SERIAL, target_ssid=SSID,
                    ))
                    self.assertEqual(recovered.envelope()["reason_code"], "INTENT_VERIFIED_SATISFIED")
                    self.assertIsNone(h.service.intents.pending(canonical_device_key(SERIAL)))

    def test_ownership_loss_before_popen_blocks_write_with_armed_pending(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        held: list[object] = []
        original_acquire = h.service.locks.acquire
        def capture(*args, **kwargs):
            lock = original_acquire(*args, **kwargs)
            held.append(lock)
            return lock
        original_arm = h.service.intents.arm
        def arm_then_lose(*args, **kwargs):
            record = original_arm(*args, **kwargs)
            held[0]._fence = ""
            return record
        with mock.patch.object(h.service.locks, "acquire", side_effect=capture), \
             mock.patch.object(h.service.intents, "arm", side_effect=arm_then_lose):
            outcome = h.service.execute(Request(
                "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
            ))
        env = outcome.envelope()
        self.assertEqual(env["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(env["verified"])
        self.assertFalse(env["write_dispatched"])
        self.assertEqual(h.transport.mutation_calls(), [])
        self.assertEqual(len(h.service.intents.list_safe()), 1)
        self.assertEqual(h.service.intents.list_safe()[0]["phase"], "armed")

    def test_ownership_loss_after_popen_is_unknown_and_keeps_armed_dispatch_fact(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        held: list[object] = []
        original_acquire = h.service.locks.acquire
        def capture(*args, **kwargs):
            lock = original_acquire(*args, **kwargs)
            held.append(lock)
            return lock
        def lose_after_start(_serial, _args, _cancel):
            held[0]._fence = ""
            return ok("Connection initiated\n")
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), lose_after_start)
        with mock.patch.object(h.service.locks, "acquire", side_effect=capture):
            outcome = h.service.execute(Request(
                "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
            ))
        env = outcome.envelope()
        self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
        self.assertTrue(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        self.assertTrue(env["observations"]["state_commit_failed"])
        pending = h.service.intents.pending(canonical_device_key(SERIAL))
        self.assertEqual(pending["phase"], "armed")
        admission = h.root.directory("intents") / f"{canonical_device_key(SERIAL)}.admission"
        self.assertTrue(admission.exists())
        admission_record = json.loads(admission.read_text(encoding="ascii"))
        self.assertEqual(admission_record["intent_id"], env["pending_intent_id"])
        self.assertEqual(admission_record["original_device"], env["device"])

    def test_release_failure_does_not_rewrite_result_and_blocks_future_work(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="10.2.3.4")))
        held: list[object] = []
        original_acquire = h.service.locks.acquire
        def capture(*args, **kwargs):
            lock = original_acquire(*args, **kwargs)
            held.append(lock)
            return lock
        try:
            with mock.patch.object(h.service.locks, "acquire", side_effect=capture), \
                 mock.patch.object(h.service.locks._os_lock, "release", side_effect=RuntimeError("release")):
                outcome = h.service.execute(Request(
                    "wifi.status", "read_only", serial=SERIAL, target_ssid=SSID,
                ))
            env = outcome.envelope()
            self.assertEqual(env["reason_code"], "WIFI_ASSOCIATION_AND_IP_OBSERVED")
            self.assertTrue(env["verified"])
            self.assertTrue(env["observations"]["lock_release_failed"])
            self.assertTrue(env["observations"]["lock_ownership_lost"])
            before = len(h.transport.calls)
            blocked = h.service.execute(Request(
                "wifi.status", "read_only", serial=SERIAL, target_ssid=SSID,
            ))
            self.assertEqual(blocked.envelope()["reason_code"], "INTERNAL_ERROR")
            self.assertIsNone(blocked.envelope()["verified"])
            self.assertEqual(len(h.transport.calls), before)
        finally:
            if held:
                h.service.locks._os_lock.release(held[0]._os_handle)

    def test_local_dispose_does_not_resurrect_or_change_revocation_epoch(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        key = canonical_device_key(SERIAL)
        record = IntentStore(h.root).arm(key, h.clock.now(), pending_device(h))
        revoked = h.service.execute(Request("auth.revoke", "local_mutation", serial=SERIAL))
        self.assertEqual(revoked.reason, Reason.AUTHORIZATION_REVOKED)
        before = h.store.raw_lookup(SERIAL)
        self.assertEqual(before["revocation_epoch"], 1)
        transport_calls = len(h.transport.calls)
        disposed = h.service.execute(Request(
            "intent.dispose", "local_mutation", serial=SERIAL,
            intent_id=record["intent_id"], confirm_local_disposition=True,
        ))
        env = disposed.envelope()
        self.assertEqual(env["reason_code"], "LOCAL_DISPOSITION_RECORDED")
        self.assertIsNone(env["verified"])
        self.assertFalse(env["write_dispatched"])
        self.assertEqual(len(h.transport.calls), transport_calls)
        after = h.store.raw_lookup(SERIAL)
        self.assertEqual(after["revocation_epoch"], before["revocation_epoch"])
        self.assertEqual(after["authority_generation"], before["authority_generation"])
        self.assertIsNotNone(after["revoked_at"])

    def test_dispose_rejects_cross_process_anchor_corruption_missing_or_mismatch(self) -> None:
        for mode in ("anchor_corrupt", "anchor_missing", "anchor_mismatch"):
            with self.subTest(mode=mode):
                h = make_harness()
                self.addCleanup(h.close)
                key = canonical_device_key(SERIAL)
                pending = IntentStore(h.root).arm(key, h.clock.now(), pending_device(h))
                worker = SpawnedWorker(self, Path(h.temp.name), mode)
                self.assertEqual(worker.result(), "ok")
                outcome = h.service.execute(Request(
                    "intent.dispose", "local_mutation", serial=SERIAL,
                    intent_id=pending["intent_id"], confirm_local_disposition=True,
                ))
                env = outcome.envelope()
                validate_envelope_dict(env)
                self.assertEqual(env["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(env["verified"])
                self.assertFalse(env["write_dispatched"])
                self.assertEqual(env["pending_intent_id"], pending["intent_id"])
                self.assertEqual(h.service.intents.pending(key)["intent_id"], pending["intent_id"])
                self.assertEqual(list(h.root.directory("intent-history").glob("*.json")), [])

    def test_dispose_allows_intact_absent_local_authorization(self) -> None:
        h = make_harness(register_serial=None)
        self.addCleanup(h.close)
        key = canonical_device_key(SERIAL)
        device = {
            "device_ref": "d" * 64,
            "alias": "device-0123456789",
            "masked_serial": "[REDACTED_HMAC_0123456789abcdef]",
            "transport": "usb", "model": None, "identity_verified": False,
        }
        pending = IntentStore(h.root).arm(key, h.clock.now(), device, epoch_state="UNINITIALIZED_VERIFIED", epoch_pin=None)
        outcome = h.service.execute(Request(
            "intent.dispose", "local_mutation", serial=SERIAL,
            intent_id=pending["intent_id"], confirm_local_disposition=True,
        ))
        self.assertEqual(outcome.envelope()["reason_code"], "LOCAL_DISPOSITION_RECORDED")
        self.assertIsNone(outcome.envelope()["verified"])
        self.assertIsNone(h.store.raw_lookup(SERIAL))

    def test_corrupt_epoch_after_popen_is_unknown_with_dispatch_preserved(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        key = canonical_device_key(SERIAL)
        auth_path = h.root.directory("auth") / f"{key}.json"
        def corrupt_after_start(_serial, _args, _cancel):
            current = json.loads(auth_path.read_text(encoding="ascii"))
            current["revocation_epoch"] = "unknown"
            auth_path.write_text(json.dumps(current), encoding="ascii")
            return ok("Connection initiated\n")
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), corrupt_after_start)
        outcome = h.service.execute(Request(
            "wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID,
        ))
        env = outcome.envelope()
        self.assertEqual(env["reason_code"], "OUTCOME_UNKNOWN")
        self.assertTrue(env["write_dispatched"])
        self.assertIsNone(env["verified"])
        pending = h.service.intents.pending(key)
        self.assertEqual(pending["phase"], "dispatched")
        self.assertTrue(pending["write_dispatched"])

    def test_hostile_everyone_ace_is_removed_and_reopen_does_not_rewrite_strict_dacl(self) -> None:
        if os.name != "nt":
            self.skipTest("Windows DACL regression")
        temp = tempfile.TemporaryDirectory(prefix="adbflow-acl-")
        self.addCleanup(temp.cleanup)
        path = Path(temp.name)
        granted = subprocess.run(
            [r"C:\Windows\System32\icacls.exe", str(path), "/grant:r", r"*S-1-1-0:(OI)(CI)F"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=10, check=False, shell=False,
        )
        self.assertEqual(granted.returncode, 0)
        sid = _windows_sid()
        before, allow, _deny = _windows_dacl_state(path, sid)
        self.assertFalse(before)
        self.assertIn("S-1-1-0", allow)
        SecureStateRoot(path)
        after, allow, deny = _windows_dacl_state(path, sid)
        self.assertTrue(after)
        self.assertNotIn("S-1-1-0", allow | deny)
        with mock.patch("adbflow.state.subprocess.run", side_effect=AssertionError("ACL rewrite")):
            reopened = SecureStateRoot(path)
        self.assertTrue(_windows_dacl_state(reopened.root, sid)[0])

    def test_real_windows_closehandle_failure_quarantines_ownership_until_cleanup(self) -> None:
        if os.name != "nt":
            self.skipTest("Windows handle semantics")
        h = make_harness()
        self.addCleanup(h.close)
        key = canonical_device_key(SERIAL)
        with h.service.locks.acquire(SERIAL) as lock:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
            kernel32.CloseHandle.restype = ctypes.c_int
            self.assertTrue(kernel32.CloseHandle(ctypes.c_void_p(lock._os_handle.value)))
            with self.assertRaises(LockOwnershipLost):
                lock.assert_owned(key)
            with self.assertRaises(LockReleaseError):
                lock.release()
        quarantine = h.service.locks._quarantine_handles.get(key)
        self.assertIsNotNone(quarantine)
        try:
            with self.assertRaises(LockInfrastructureError):
                h.service.locks.acquire(SERIAL)
            with self.assertRaises(DeviceLocked):
                CanonicalLockManager(h.root).acquire(SERIAL)
        finally:
            if quarantine is not None:
                h.service.locks._os_lock.release(quarantine)
