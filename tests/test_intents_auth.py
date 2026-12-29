from __future__ import annotations

import json
import unittest

from adbflow.contracts import CONTRACT, Request
from adbflow.intents import IntentStore, PendingIntentPresent
from adbflow.redaction import canonical_device_key
from adbflow.state import StateSecurityError
from tests.helpers import SERIAL, SSID, make_harness, ok, pending_device, wifi_status_text
from tests.test_workflow import WorkflowBase


class IntentTests(WorkflowBase):
    def test_arm_requires_caller_supplied_keyed_device_not_canonical_fallback(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        with self.assertRaises(StateSecurityError):
            h.service.intents.arm(key, h.clock.now())
        self.assertIsNone(h.service.intents.pending(key))

    def test_pending_schema_has_no_serial_ssid_or_credentials(self) -> None:
        h = self.make()
        record = h.service.intents.arm(canonical_device_key(SERIAL), h.clock.now(), pending_device(h))
        self.assertEqual(set(record), set(CONTRACT["pending_intent_schema"]["required"]))
        self.assertEqual(record["operation"], "wifi.connect.open")
        self.assertEqual(record["phase"], "armed")
        self.assertFalse(record["write_dispatched"])
        self.assertIsNone(record["verified"])
        raw = json.dumps(record)
        for forbidden in (SERIAL, SSID, "password", "SSID", "raw_output", "token"):
            self.assertNotIn(forbidden, raw)
        with self.assertRaises(PendingIntentPresent):
            h.service.intents.arm(canonical_device_key(SERIAL), h.clock.now(), pending_device(h))

    def test_f10_lock_release_does_not_clear_pending_intent(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        with h.service.locks.acquire(SERIAL):
            h.service.intents.arm(key, h.clock.now(), pending_device(h))
        self.assertEqual(h.service.intents.pending(key)["phase"], "armed")

    def test_resume_journal_distinguishes_admitted_from_resumed_and_recovers_dispatch(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        store = IntentStore(h.root)
        with h.service.locks.acquire(SERIAL) as lock:
            record = store.arm(key, h.clock.now(), pending_device(h), lock=lock)
            admission = store.admit_popen(record, h.clock.now(), lock=lock)
            self.assertEqual(admission["resume_state"], "admitted")
            self.assertIsNone(admission["resumed_at"])
            self.assertEqual(store.pending(key), record)
            resumed = store.record_resume_success(record, h.clock.now(), lock=lock)
            self.assertEqual(resumed["resume_state"], "resumed")
            self.assertIsNotNone(resumed["resumed_at"])
            projected = store.pending(key)
            self.assertEqual(projected["phase"], "dispatched")
            self.assertIs(projected["write_dispatched"], True)
            self.assertEqual(projected["created_at"], record["created_at"])
            self.assertEqual(projected["updated_at"], resumed["resumed_at"])
            raw = json.loads((h.root.directory("intents") / f"{key}.json").read_text(encoding="ascii"))
            self.assertEqual(raw["phase"], "armed")
            self.assertFalse(raw["write_dispatched"])
            self.assertEqual(store.list_safe(), [projected])
            recovered = store.recover_dispatched(record, h.clock.now(), lock=lock)
            self.assertEqual(recovered["phase"], "dispatched")
            self.assertIs(recovered["write_dispatched"], True)
            self.assertFalse((h.root.directory("intents") / f"{key}.admission").exists())
            self.assertEqual(store.pending(key), recovered)
            materialized = json.loads((h.root.directory("intents") / f"{key}.json").read_text(encoding="ascii"))
            self.assertEqual(materialized["phase"], "dispatched")
            self.assertIs(materialized["write_dispatched"], True)

    def test_wifi_recover_fresh_target_cannot_confirm_pending(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        record = h.service.intents.arm(key, h.clock.now(), pending_device(h))
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="10.7.7.7")))
        outcome = h.service.execute(Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_outcome(outcome, "BLOCKED", 20, "PENDING_INTENT")
        self.assertIsNone(outcome.verified)
        self.assertFalse(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)
        self.assertEqual(h.service.intents.list_safe()[0]["intent_id"], record["intent_id"])
        history = h.root.directory("intent-history") / f"{record['intent_id']}.verified.json"
        self.assertFalse(history.exists())
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_wifi_recover_finalizes_only_durable_verified_fact(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        with h.service.locks.acquire(SERIAL) as lock:
            record = h.service.intents.arm(key, h.clock.now(), pending_device(h))
            h.service.intents.mark_dispatched(record, h.clock.now(), lock=lock)
            h.service.intents.record_terminal(
                record, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP",
                observed_transition=True, now=h.clock.now(), lock=lock,
            )
        outcome = h.service.execute(Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_outcome(outcome, "PASS", 0, "INTENT_VERIFIED_SATISFIED")
        self.assertTrue(outcome.verified)
        self.assertFalse(outcome.write_dispatched)
        history = h.root.directory("intent-history") / f"{record['intent_id']}.verified.json"
        self.assertTrue(history.is_file())
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_wifi_recover_not_satisfied_preserves_pending(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        record = h.service.intents.arm(key, h.clock.now(), pending_device(h))
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        outcome = h.service.execute(Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_outcome(outcome, "BLOCKED", 20, "PENDING_INTENT")
        self.assertEqual(h.service.intents.pending(key)["intent_id"], record["intent_id"])

    def test_recover_without_pending_is_not_run_zero_target_calls(self) -> None:
        h = self.make()
        outcome = h.service.execute(Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_outcome(outcome, "NOT_RUN", 40, "NO_PENDING_INTENT")
        self.assertEqual(h.transport.calls, [])

    def test_connect_existing_pending_cannot_use_new_target_observation(self) -> None:
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        key = canonical_device_key(SERIAL)
        record = h.service.intents.arm(key, h.clock.now(), pending_device(h))
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="10.7.7.7")))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "BLOCKED", 20, "PENDING_INTENT")
        self.assertIsNone(outcome.verified)
        self.assertFalse(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)
        self.assertEqual(h.transport.mutation_calls(), [])
        self.assertFalse((h.root.directory("intent-history") / f"{record['intent_id']}.verified.json").exists())

    def test_explicit_local_disposition_archives_without_adb(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        record = h.service.intents.arm(key, h.clock.now(), pending_device(h))
        outcome = h.service.execute(Request("intent.dispose", "local_mutation", serial=SERIAL, intent_id=record["intent_id"], confirm_local_disposition=True))
        self.assert_outcome(outcome, "PASS", 0, "LOCAL_DISPOSITION_RECORDED")
        self.assertFalse(outcome.write_dispatched)
        self.assertIsNone(outcome.verified)
        self.assertEqual(outcome.verified_scope, "LOCAL_INTENT_METADATA")
        self.assertEqual(h.transport.calls, [])
        history = h.root.directory("intent-history") / f"{record['intent_id']}.local-disposition-recorded.json"
        self.assertTrue(history.is_file())
        self.assertEqual(outcome.data["dispositions"][0]["original_pending"], record)

    def test_dispose_wrong_id_does_not_remove_existing_intent(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        record = h.service.intents.arm(key, h.clock.now(), pending_device(h))
        outcome = h.service.execute(Request("intent.dispose", "local_mutation", serial=SERIAL, intent_id="00000000-0000-4000-8000-000000000000", confirm_local_disposition=True))
        self.assert_outcome(outcome, "NOT_RUN", 40, "NO_PENDING_INTENT")
        self.assertEqual(h.service.intents.pending(key)["intent_id"], record["intent_id"])
        self.assertEqual(h.transport.calls, [])

    def test_intent_list_only_exposes_secret_free_pending_metadata(self) -> None:
        h = self.make()
        record = h.service.intents.arm(canonical_device_key(SERIAL), h.clock.now(), pending_device(h))
        outcome = h.service.execute(Request("intent.list", "local_read_only"))
        self.assert_outcome(outcome, "PASS", 0, "INTENT_LISTED")
        self.assertEqual(outcome.data["intents"], [record])
        self.assertNotIn(SERIAL, json.dumps(outcome.envelope()))
        self.assertNotIn(SSID, json.dumps(outcome.envelope()))


class AuthorizationAndInventoryTests(WorkflowBase):
    HOST_VERSION = "Android Debug Bridge version 1.0.41\nVersion 37.0.3-16887417\n"

    def host_responses(self, h, inventory: str) -> None:
        h.transport.always("version", ok(self.HOST_VERSION))
        h.transport.always("devices -l", ok(inventory))

    def test_inventory_is_host_level_sanitized_and_never_authorizes_target(self) -> None:
        h = self.make(register_serial=None)
        self.host_responses(h, f"List of devices attached\n{SERIAL}\tdevice usb:1-1 product:LabProduct model:LabModel device:labdev transport_id:1\nOFFLINE-SYNTHETIC\toffline\n")
        outcome = h.service.execute(Request("inventory", "read_only"))
        self.assert_outcome(outcome, "PASS", 0, "INVENTORY_OBSERVED")
        self.assertEqual(outcome.verified_scope, "HOST_INVENTORY")
        serialized = json.dumps(outcome.envelope())
        self.assertNotIn(SERIAL, serialized)
        self.assertNotIn("OFFLINE-SYNTHETIC", serialized)
        self.assertEqual(len(outcome.data["items"]), 2)
        self.assertEqual(outcome.device, None)
        self.assertEqual(h.transport.device_calls, [])
        self.assertEqual(h.transport.host_calls, [("version",), ("devices", "-l")])

    def test_authorization_register_requires_connected_exact_usb_and_redacts_output(self) -> None:
        h = self.make(register_serial=None)
        from adbflow.m7 import commitment_sidecar
        installation_key = bytes(range(32))
        h.root.atomic_bytes_new("auth", "authority-map.key", installation_key)
        h.root.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(installation_key, created_at=h.clock.now()))
        self.host_responses(h, f"List of devices attached\n{SERIAL}\tdevice usb:1-1 product:LabProduct model:LabModel device:labdev transport_id:1\n")
        req = Request("auth.register", "local_mutation", serial=SERIAL, alias="lab-a", ttl_minutes=30, purpose="phase1-acceptance", actions=("check", "wifi_open_apply"))
        outcome = h.service.execute(req)
        self.assert_outcome(outcome, "PASS", 0, "AUTHORIZATION_REGISTERED")
        self.assertEqual(outcome.verified_scope, "AUTHORIZATION_METADATA")
        serialized = json.dumps(outcome.envelope())
        self.assertNotIn(SERIAL, serialized)
        key = canonical_device_key(SERIAL)
        auth_file = h.root.directory("auth") / f"{key}.json"
        stored = json.loads(auth_file.read_text(encoding="ascii"))
        self.assertEqual(stored["canonical_device_key"], key)
        self.assertNotIn("serial", stored)
        self.assertTrue(stored["masked_serial"].startswith("[REDACTED_HMAC_"))
        self.assertNotEqual(stored["alias"], "lab-a")
        self.assertEqual(stored["actions"], ["check", "wifi_open_apply"])
        self.assertTrue(stored["not_timeprice"])
        device = outcome.envelope()["device"]
        self.assertIsNotNone(device)
        self.assertEqual(device["transport"], "usb")
        self.assertEqual(device["alias"], stored["alias"])
        self.assertEqual(device["masked_serial"], stored["masked_serial"])
        self.assertFalse(device["identity_verified"])
        for path in h.root.directory("auth").iterdir():
            self.assertNotIn(SERIAL, path.read_bytes().decode("latin-1"))
            self.assertNotIn("lab-a", path.read_bytes().decode("latin-1"))

    def test_authorization_register_refuses_offline_unauthorized_network_and_unknown(self) -> None:
        cases = (
            f"List of devices attached\n{SERIAL}\toffline\n",
            f"List of devices attached\n{SERIAL}\tunauthorized\n",
            "List of devices attached\n192.0.2.1:5555\tdevice model:x\n",
            "List of devices attached\n",
        )
        for inventory in cases:
            with self.subTest(inventory=inventory):
                h = self.make(register_serial=None)
                self.host_responses(h, inventory)
                outcome = h.service.execute(Request("auth.register", "local_mutation", serial=SERIAL, alias="lab-a", ttl_minutes=30, purpose="phase1-acceptance", actions=("check",)))
                self.assert_outcome(outcome, "BLOCKED", 20, "TRANSPORT_DISCONNECTED")
                self.assertEqual(list(h.root.directory("auth").glob("*.json")), [])
                h.close()

    def test_initial_authorization_expiry_blocks_before_target_and_revoke_takes_effect(self) -> None:
        h = self.make()
        h.store.register(serial=SERIAL, alias="lab-a", ttl_minutes=1, purpose="phase1-readonly", actions=["check"], observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"}, now=h.clock.now())
        h.clock.advance(120)
        expired = h.service.execute(Request("check", "read_only", serial=SERIAL))
        self.assert_outcome(expired, "BLOCKED", 20, "AUTHORIZATION_EXPIRED")
        self.assertEqual(h.transport.calls, [])
        h.clock.advance(-120)
        revoked = h.service.execute(Request("auth.revoke", "local_mutation", serial=SERIAL))
        self.assert_outcome(revoked, "PASS", 0, "AUTHORIZATION_REVOKED")
        rejected = h.service.execute(Request("check", "read_only", serial=SERIAL))
        self.assert_outcome(rejected, "BLOCKED", 20, "AUTHORIZATION_EXPIRED")
        self.assertEqual(h.transport.calls, [])

    def test_authorization_list_never_contains_raw_serial_or_approval_digest(self) -> None:
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        outcome = h.service.execute(Request("auth.list", "local_read_only"))
        self.assert_outcome(outcome, "PASS", 0, "AUTHORIZATION_LISTED")
        text = json.dumps(outcome.envelope())
        for forbidden in (SERIAL, SSID, "digest", "open-approval.key"):
            self.assertNotIn(forbidden, text)
        self.assertEqual(outcome.data["authorizations"][0]["approved_open_refs"], ["lab-approved"])

    def test_open_approval_is_bound_to_ssid_without_storing_raw_value(self) -> None:
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        _, allowed = h.store.allows_open(SERIAL, SSID, h.clock.now())
        _, wrong = h.store.allows_open(SERIAL, "different-open-network", h.clock.now())
        self.assertTrue(allowed)
        self.assertFalse(wrong)
        for path in h.root.directory("auth").iterdir():
            if path.suffix in (".json", ".key"):
                self.assertNotIn(SSID, path.read_bytes().decode("latin-1", errors="ignore"))


if __name__ == "__main__":
    unittest.main()
