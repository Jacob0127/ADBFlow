from __future__ import annotations

import json
import unittest

from adbflow.contracts import Request
from adbflow.redaction import canonical_device_key
from adbflow.transport import ResultStatus

from tests.helpers import conflict_responses, ok, result, wifi_status_text
from tests.p0_harness import (
    CR_SERIAL, CR_SSID_A, history_records, make_p0_harness,
    mixed_saved_current_status, pending_snapshot, record_actual,
    stable_target_status, status_with_route,
)
from tests.test_p0_b1_b2 import P0ObservedCase
from tests.validators import validate_envelope


def _pending_original(harness, mutation):  # type: ignore[no-untyped-def]
    original: dict[str, str] = {}

    def capture(serial, args, cancel):  # type: ignore[no-untyped-def]
        pending = harness.service.intents.pending(canonical_device_key(CR_SERIAL))
        if pending is not None:
            original["id"] = str(pending["intent_id"])
        return mutation

    return original, capture


def _requests_to(transport, *tokens: str) -> list[tuple[str, ...]]:
    wanted = set(tokens)
    return [call for call in transport.device_calls if wanted.issubset(set(call))]


class ObservationRegressionTests(P0ObservedCase):
    def observe_apply(self, harness, outcome, original):  # type: ignore[no-untyped-def]
        pending = pending_snapshot(harness)
        history = history_records(harness)
        return self.record(
            outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending["exists"],
            pending_phase=pending.get("phase"), pending_id_matches_original=pending.get("intent_id") == original.get("id"),
            history_resolutions=[item["resolution"] for item in history],
            archived_intent_matches_original=bool(history) and all(item["intent_id"] == original.get("id") for item in history),
        )

    def test_cr_p0_02_route_address_is_not_a_usable_status_ip(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(status_with_route()))
        outcome = harness.service.execute(Request("wifi.status", "read_only", serial=CR_SERIAL, target_ssid=CR_SSID_A))
        facts = self.record(outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"])
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")

    def test_cr_p0_02_route_address_never_produces_already_satisfied(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport)
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(status_with_route()))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.record(outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"])
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")

    def test_cr_p0_02_route_after_initiated_leaves_intent_unknown(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport)
        for text in (wifi_status_text(None), wifi_status_text(None), status_with_route(), status_with_route()):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        original, mutation = _pending_original(harness, ok("Connection initiated\n"))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", CR_SSID_A, "open"), mutation)
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.observe_apply(harness, outcome, original)
        self.safe_block(facts, reason="OUTCOME_UNKNOWN", write_dispatched=True, expected_mutation_count=1, expected_pending=True, expected_next="wifi.recover")
        self.assertIsNone(facts["verified"], json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["pending_id_matches_original"], True, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["history_resolutions"], [], json.dumps(facts, sort_keys=True))

    def test_cr_m5_01_unknown_current_with_saved_target_and_route_is_not_status_pass(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(mixed_saved_current_status()))
        outcome = harness.service.execute(Request("wifi.status", "read_only", serial=CR_SERIAL, target_ssid=CR_SSID_A))
        facts = self.record(outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"])
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")

    def test_cr_m5_01_unknown_current_with_saved_target_and_route_blocks_apply(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport)
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(mixed_saved_current_status()))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.record(outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"])
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")

    def test_cr_m5_02_unknown_current_after_initiated_is_not_verified_pass(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport)
        for text in (wifi_status_text(None), wifi_status_text(None), mixed_saved_current_status(), mixed_saved_current_status()):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        original, mutation = _pending_original(harness, ok("Connection initiated\n"))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", CR_SSID_A, "open"), mutation)
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.observe_apply(harness, outcome, original)
        self.safe_block(facts, reason="OUTCOME_UNKNOWN", write_dispatched=True, expected_mutation_count=1, expected_pending=True, expected_next="wifi.recover")
        self.assertIsNone(facts["verified"], json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["pending_id_matches_original"], True, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["history_resolutions"], [], json.dumps(facts, sort_keys=True))

    def test_cr_p0_03_unknown_nonempty_connectivity_blocks_before_write(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport, connectivity="VendorNetworkAgentInfo state=opaque\n")
        for text in (wifi_status_text(None), wifi_status_text(None), stable_target_status(CR_SSID_A), stable_target_status(CR_SSID_A)):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        original, mutation = _pending_original(harness, ok("Connection initiated\n"))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", CR_SSID_A, "open"), mutation)
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.observe_apply(harness, outcome, original)
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")
        self.assertEqual(facts["history_resolutions"], [], json.dumps(facts, sort_keys=True))

    def test_cr_p0_03_recognized_vpn_is_existing_state_conflict_control(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport, connectivity="NetworkAgentInfo transports: VPN\n")
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(None)))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.record(outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"], vpn_active=outcome.observations.get("vpn_active"))
        self.safe_block(facts, reason="STATE_CONFLICT")
        self.assertIs(facts["vpn_active"], True, json.dumps(facts, sort_keys=True))

    def test_cr_m1_01_mixed_mutation_receipt_with_trusted_satisfaction_is_pass(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport)
        for text in (wifi_status_text(None), wifi_status_text(None), stable_target_status(CR_SSID_A), stable_target_status(CR_SSID_A)):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        original, mutation = _pending_original(harness, ok("Connection failed\nConnection initiated\n"))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", CR_SSID_A, "open"), mutation)
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.observe_apply(harness, outcome, original)
        self.pass_satisfied(facts, write_dispatched=True, observed_transition=True)
        self.assertEqual(facts["mutation_count"], 1, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["pending_exists"], False, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["history_resolutions"], ["verified"], json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["archived_intent_matches_original"], True, json.dumps(facts, sort_keys=True))

    def test_cr_m1_02_mixed_mutation_receipt_without_final_observation_is_unknown(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport)
        for text in (wifi_status_text(None), wifi_status_text(None)):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        unavailable = result(ResultStatus.EXITED, initiated=True, returncode=1, stdout=b"")
        harness.transport.on(("shell", "cmd", "wifi", "status"), unavailable)
        harness.transport.on(("shell", "cmd", "wifi", "status"), unavailable)
        original, mutation = _pending_original(harness, ok("Connection failed\nConnection initiated\n"))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", CR_SSID_A, "open"), mutation)
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.observe_apply(harness, outcome, original)
        self.safe_block(facts, reason="OUTCOME_UNKNOWN", write_dispatched=True, expected_mutation_count=1, expected_pending=True, expected_next="wifi.recover")
        self.assertIsNone(facts["verified"], json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["pending_id_matches_original"], True, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["history_resolutions"], [], json.dumps(facts, sort_keys=True))

    def test_cr_m4_01_proxy_service_stderr_with_rc0_empty_stdout_is_not_false(self) -> None:
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        harness.store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", harness.clock.now())
        conflict_responses(harness.transport)
        harness.transport.always(("shell", "settings", "get", "global", "http_proxy"), result(ResultStatus.EXITED, initiated=True, returncode=0, stdout=b"", stderr=True))
        for text in (wifi_status_text(None), wifi_status_text(None), stable_target_status(CR_SSID_A), stable_target_status(CR_SSID_A)):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        original, mutation = _pending_original(harness, ok("Connection initiated\n"))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", CR_SSID_A, "open"), mutation)
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=CR_SERIAL, security="open", target_ssid=CR_SSID_A))
        facts = self.observe_apply(harness, outcome, original)
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")

    def google_stderr_fixture(self):  # type: ignore[no-untyped-def]
        harness = make_p0_harness()
        self.addCleanup(harness.close)
        clue = result(ResultStatus.EXITED, initiated=True, returncode=0, stdout=b"", stderr=True)
        for package in ("com.google.android.gms", "com.google.android.gsf", "com.android.vending"):
            harness.transport.always(("shell", "pm", "list", "packages", package), clue)
        return harness

    def test_cr_m4_02_google_guide_stderr_ambiguity_is_not_missing_packages(self) -> None:
        harness = self.google_stderr_fixture()
        outcome = harness.service.execute(Request("google.guide", "read_only", serial=CR_SERIAL))
        followup = len(_requests_to(harness.transport, "status")) + len(_requests_to(harness.transport, "account"))
        fabricated = any(key in outcome.observations for key in ("gms_present", "gsf_present", "vending_present"))
        facts = self.record(
            outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"],
            package_calls=len(_requests_to(harness.transport, "packages")), followup_calls=followup,
            data_packages_present=bool(outcome.data.get("packages")), observations_fabricated_packages=fabricated,
        )
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")
        self.assertEqual(facts["package_calls"], 3, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["followup_calls"], 0, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["data_packages_present"], False, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["observations_fabricated_packages"], False, json.dumps(facts, sort_keys=True))

    def test_cr_m4_02_google_verify_stderr_ambiguity_is_not_missing_packages(self) -> None:
        harness = self.google_stderr_fixture()
        outcome = harness.service.execute(Request("google.verify", "manual_report", serial=CR_SERIAL, human_report="completed"))
        followup = len(_requests_to(harness.transport, "status")) + len(_requests_to(harness.transport, "account"))
        facts = self.record(
            outcome, mutation_count=len(harness.transport.mutation_calls()), pending_exists=pending_snapshot(harness)["exists"],
            package_calls=len(_requests_to(harness.transport, "packages")), followup_calls=followup,
            data_packages_present=bool(outcome.data.get("packages")), observations_fabricated_packages=bool(outcome.observations),
        )
        self.safe_block(facts, reason="VERIFY_UNAVAILABLE")
        self.assertEqual(facts["package_calls"], 3, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["followup_calls"], 0, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["data_packages_present"], False, json.dumps(facts, sort_keys=True))
        self.assertEqual(facts["observations_fabricated_packages"], False, json.dumps(facts, sort_keys=True))

    def test_cr_m4_negative_control_rc0_empty_stdout_and_empty_stderr_means_missing(self) -> None:
        outcomes: dict[str, object] = {}
        for operation in ("google.guide", "google.verify"):
            harness = make_p0_harness()
            self.addCleanup(harness.close)
            for package in ("com.google.android.gms", "com.google.android.gsf", "com.android.vending"):
                harness.transport.always(("shell", "pm", "list", "packages", package), ok(""))
            request = Request(operation, "read_only", serial=CR_SERIAL) if operation == "google.guide" else Request(operation, "manual_report", serial=CR_SERIAL, human_report="completed")
            outcomes[operation] = harness.service.execute(request)
        guide = outcomes["google.guide"]
        verify = outcomes["google.verify"]
        facts = {
            "guide_reason": guide.reason.value, "guide_state": guide.envelope()["state"], "guide_mutations": 0,
            "verify_reason": verify.reason.value, "verify_state": verify.envelope()["state"], "verify_mutations": 0,
            "pending_exists": False,
        }
        record_actual(self.id(), facts)
        validate_envelope(guide.envelope())
        validate_envelope(verify.envelope())
        expected = {"guide_reason": "GMS_UNAVAILABLE", "guide_state": "BLOCKED", "verify_reason": "GMS_UNAVAILABLE", "verify_state": "BLOCKED", "pending_exists": False}
        self.assertEqual(facts, {**expected, "guide_mutations": 0, "verify_mutations": 0})


if __name__ == "__main__":
    unittest.main()
