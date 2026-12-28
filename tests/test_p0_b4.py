from __future__ import annotations

import json
import unittest

from tests.helpers import wifi_status_text
from tests.p0_harness import (
    CR_SERIAL, CR_SSID_A, FaultIntentStore, add_process_conflicts,
    add_process_identity, history_records, install_service_intent_fault,
    install_service_release_fault, make_process_harness, marker_events,
    pending_snapshot, record_actual,
)
from tests.validators import validate_envelope


class B4PostDispatchFaultTests(unittest.TestCase):
    def prepare(self, fault: str):  # type: ignore[no-untyped-def]
        harness = make_process_harness()
        self.addCleanup(harness.close)
        builder = harness.builder
        add_process_identity(builder)
        add_process_conflicts(builder)
        normal_pre = wifi_status_text(None)
        builder.device("shell", "cmd", "wifi", "status", stdout=normal_pre)
        builder.device("shell", "cmd", "wifi", "status", stdout=normal_pre)
        builder.device(
            "shell", "cmd", "wifi", "connect-network", CR_SSID_A, "open",
            stdout="Connection initiated\n", start_marker="mutation-started",
        )
        if fault == "archive":
            incomplete = wifi_status_text(CR_SSID_A, ip=None)
            builder.device("shell", "cmd", "wifi", "status", stdout=incomplete)
            builder.device("shell", "cmd", "wifi", "status", stdout=incomplete)
        if fault == "release":
            builder.device("shell", "cmd", "wifi", "status", returncode=1)
            builder.device("shell", "cmd", "wifi", "status", returncode=1)
        harness.write_fixture()
        if fault == "release":
            store = FaultIntentStore(harness.root)
            harness.service.intents = store  # type: ignore[assignment]
            install_service_release_fault(harness.service)
        else:
            store = install_service_intent_fault(harness.service, harness.root, fault)
        return harness, store

    def facts_from_cli(self, harness, rc, envelope, *, store, expected_phase: str, stderr_empty: bool):  # type: ignore[no-untyped-def]
        pending = pending_snapshot(harness)
        history = history_records(harness)
        events = marker_events(harness.marker_path)
        original_id = store.armed_ids[0] if store.armed_ids else None
        facts = {
            "state": envelope["state"], "rc": rc, "reason": envelope["reason_code"],
            "write_dispatched": envelope["write_dispatched"], "observed_transition": envelope["observed_transition"],
            "verified": envelope["verified"], "verified_scope": envelope["verified_scope"],
            "manual": envelope["manual_action"], "next_action": envelope["next"]["action"] if envelope["next"] else None,
            "mutation_count": events.count("mutation-started"), "pending_count": envelope["observations"].get("pending_intent_count"),
            "pending_exists": pending["exists"], "pending_phase": pending.get("phase"),
            "pending_id_matches_original": pending.get("intent_id") == original_id,
            "pending_phase_matches_expected": pending.get("phase") == expected_phase,
            "history_resolutions": [item["resolution"] for item in history],
            "stderr_empty": stderr_empty,
        }
        record_actual(self.id(), facts)
        validate_envelope(envelope)
        return facts

    def expected_unknown(self, facts, *, expected_phase: str) -> None:
        expected = {
            "state": "BLOCKED", "rc": 20, "reason": "OUTCOME_UNKNOWN", "write_dispatched": True,
            "observed_transition": False, "verified": None, "verified_scope": "NONE",
            "manual": None, "next_action": "wifi.recover", "mutation_count": 1,
            "pending_exists": True, "pending_id_matches_original": True,
            "pending_phase_matches_expected": True, "history_resolutions": [], "stderr_empty": True,
        }
        message = f"actual={json.dumps(facts, ensure_ascii=True, sort_keys=True)}; expected={json.dumps(expected, sort_keys=True)}"
        for key, value in expected.items():
            self.assertEqual(facts.get(key), value, message)

    def apply_cli(self, harness):  # type: ignore[no-untyped-def]
        rc, envelope, stdout, stderr = harness.cli(
            ["wifi", "connect", "--serial", CR_SERIAL, "--security", "open", "--mode", "apply", "--ssid-stdin"],
            stdin_text=CR_SSID_A + "\n",
        )
        return rc, envelope, not bool(stderr)

    def test_cr_p0_01_mark_dispatched_exception_after_initiated_is_outcome_unknown(self) -> None:
        harness, store = self.prepare("mark_dispatched")
        rc, envelope, stderr_empty = self.apply_cli(harness)
        facts = self.facts_from_cli(harness, rc, envelope, store=store, expected_phase="armed", stderr_empty=stderr_empty)
        self.expected_unknown(facts, expected_phase="armed")

    def test_cr_p0_01_archive_exception_after_initiated_is_outcome_unknown(self) -> None:
        harness, store = self.prepare("archive")
        rc, envelope, stderr_empty = self.apply_cli(harness)
        facts = self.facts_from_cli(harness, rc, envelope, store=store, expected_phase="dispatched", stderr_empty=stderr_empty)
        self.expected_unknown(facts, expected_phase="dispatched")

    def test_cr_p0_01_release_exception_does_not_erase_unknown_dispatch_evidence(self) -> None:
        harness, store = self.prepare("release")
        rc, envelope, stderr_empty = self.apply_cli(harness)
        facts = self.facts_from_cli(harness, rc, envelope, store=store, expected_phase="dispatched", stderr_empty=stderr_empty)
        self.expected_unknown(facts, expected_phase="dispatched")


if __name__ == "__main__":
    unittest.main()
