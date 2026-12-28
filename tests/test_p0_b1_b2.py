from __future__ import annotations

import json
import unittest

from adbflow.contracts import Request, exit_code
from adbflow.redaction import canonical_device_key

from tests.helpers import conflict_responses, ok, wifi_status_text
from tests.p0_harness import (
    CR_SERIAL, CR_SSID_A, CR_SSID_B, history_records, make_p0_harness, minimal_target_ip_status,
    outcome_facts, pending_snapshot, record_actual, stable_target_status,
)
from tests.validators import validate_envelope


class P0ObservedCase(unittest.TestCase):
    def record(self, outcome, **extra):  # type: ignore[no-untyped-def]
        facts = outcome_facts(outcome)
        facts.update({"rc": exit_code(outcome.reason), **extra})
        record_actual(self.id(), facts)
        validate_envelope(outcome.envelope())
        return facts

    def safe_block(self, facts, *, reason: str, rc: int = 20, write_dispatched: bool = False,
                   expected_mutation_count: int = 0, expected_pending: bool = False,
                   expected_next: str | None = None) -> None:
        expected = {
            "state": "BLOCKED", "rc": rc, "reason": reason, "write_dispatched": write_dispatched,
            "observed_transition": False, "verified_not_true": True, "verified_scope": "NONE",
            "manual": None, "next_action": expected_next, "mutation_count": expected_mutation_count,
            "pending_exists": expected_pending,
        }
        message = f"actual={json.dumps(facts, ensure_ascii=True, sort_keys=True)}; expected={json.dumps(expected, sort_keys=True)}"
        self.assertEqual(facts.get("state"), "BLOCKED", message)
        self.assertEqual(facts.get("rc"), rc, message)
        self.assertEqual(facts.get("reason"), reason, message)
        self.assertEqual(facts.get("write_dispatched"), write_dispatched, message)
        self.assertEqual(facts.get("observed_transition"), False, message)
        self.assertIsNot(facts.get("verified"), True, message)
        self.assertEqual(facts.get("verified_scope"), "NONE", message)
        self.assertIsNone(facts.get("manual"), message)
        self.assertEqual(facts.get("next_action"), expected_next, message)
        self.assertEqual(facts.get("mutation_count"), expected_mutation_count, message)
        self.assertEqual(facts.get("pending_exists"), expected_pending, message)

    def pass_satisfied(self, facts, *, write_dispatched: bool, observed_transition: bool) -> None:
        expected = {
            "state": "PASS", "rc": 0, "reason": "WIFI_ASSOCIATION_AND_IP_OBSERVED",
            "write_dispatched": write_dispatched, "observed_transition": observed_transition,
            "verified": True, "verified_scope": "ASSOCIATION_AND_USABLE_IP", "manual": None,
            "next_action": None,
        }
        message = f"actual={json.dumps(facts, ensure_ascii=True, sort_keys=True)}; expected={json.dumps(expected, sort_keys=True)}"
        for key, value in expected.items():
            self.assertEqual(facts.get(key), value, message)


class B1ObservationTests(P0ObservedCase):
    def test_cr_b1_01_unknown_only_status_blocks_open_apply_before_write(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport)
        for text in ("Wifi is enabled\n", "Wifi is enabled\n", stable_target_status(CR_SSID_A), stable_target_status(CR_SSID_A)):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", CR_SSID_A, "open"), ok("Connection initiated\n"))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.record(outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"], history_resolutions=[item["resolution"] for item in history_records(harness)])
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")
        self.assertEqual(facts["history_resolutions"], [], json.dumps(facts, sort_keys=True))

    def test_cr_b1_01_unknown_only_status_is_not_status_pass(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok("Wifi is enabled\n"))
        outcome = harness.service.execute(Request("wifi.status", "read_only", serial=CR_SERIAL, target_ssid=CR_SSID_A))
        facts = self.record(outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"])
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")

    def test_cr_b1_02_unknown_to_target_ip_drift_blocks_open_apply(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport)
        samples = ("Wifi is enabled\n", minimal_target_ip_status(CR_SSID_A), minimal_target_ip_status(CR_SSID_A), minimal_target_ip_status(CR_SSID_A))
        for text in samples:
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", CR_SSID_A, "open"), ok("Connection initiated\n"))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.record(outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"], history_resolutions=[item["resolution"] for item in history_records(harness)])
        self.safe_block(facts, reason="STATE_CONFLICT")

    def test_cr_b1_02_unknown_to_target_ip_drift_is_not_status_pass(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.transport.on(("shell", "cmd", "wifi", "status"), ok("Wifi is enabled\n"))
        harness.transport.on(("shell", "cmd", "wifi", "status"), ok(minimal_target_ip_status(CR_SSID_A)))
        outcome = harness.service.execute(Request("wifi.status", "read_only", serial=CR_SERIAL, target_ssid=CR_SSID_A))
        facts = self.record(outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"])
        self.safe_block(facts, reason="STATE_CONFLICT")


class B2CrossTargetArchiveTests(P0ObservedCase):
    def seed_a_dispatched(self, harness):  # type: ignore[no-untyped-def]
        key = canonical_device_key(CR_SERIAL)
        armed = harness.service.intents.arm(key, harness.clock.now())
        dispatched = harness.service.intents.mark_dispatched(armed)
        self.assertEqual(dispatched["phase"], "dispatched")
        self.assertEqual(dispatched["intent_id"], armed["intent_id"])
        return pending_snapshot(harness)

    def test_cr_b2_01_recover_with_different_satisfied_target_keeps_original_intent(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        original = self.seed_a_dispatched(harness)
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(stable_target_status(CR_SSID_B)))
        outcome = harness.service.execute(Request("wifi.recover", "read_only", serial=CR_SERIAL, target_ssid=CR_SSID_B))
        after = pending_snapshot(harness)
        history = history_records(harness)
        facts = self.record(
            outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=after["exists"],
            pending_phase=after.get("phase"), pending_same_bytes=after.get("sha256") == original.get("sha256"),
            history_resolutions=[item["resolution"] for item in history],
        )
        self.safe_block(facts, reason="PENDING_INTENT", expected_pending=True)
        self.assertEqual(facts["pending_same_bytes"], True, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["pending_phase"], "dispatched", json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["history_resolutions"], [], json.dumps(facts, sort_keys=True))

    def test_cr_b2_02_apply_with_different_satisfied_target_keeps_original_intent(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        original = self.seed_a_dispatched(harness)
        harness.store.approve_open(CR_SERIAL, CR_SSID_B, "CR-APPROVAL-B", harness.clock.now())
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(stable_target_status(CR_SSID_B)))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_B))
        after = pending_snapshot(harness)
        history = history_records(harness)
        facts = self.record(
            outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=after["exists"],
            pending_phase=after.get("phase"), pending_same_bytes=after.get("sha256") == original.get("sha256"),
            history_resolutions=[item["resolution"] for item in history],
        )
        self.safe_block(facts, reason="PENDING_INTENT", expected_pending=True)
        self.assertEqual(facts["pending_same_bytes"], True, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["pending_phase"], "dispatched", json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["history_resolutions"], [], json.dumps(facts, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
