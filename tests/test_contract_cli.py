from __future__ import annotations

import json
import unittest

from adbflow.contracts import CONTRACT, REASON_NAMES, V2_CONTRACT, Reason, exit_code, reason_state
from adbflow.parsers import (
    ObservationTruth, parse_google_account_checkin, parse_inventory, parse_package_presence, parse_wifi_status,
)


class ContractTests(unittest.TestCase):
    def test_closed_tables_are_consistent(self) -> None:
        self.assertEqual(len(CONTRACT["operations"]), 14)
        self.assertEqual(set(CONTRACT["operations"]), set(CONTRACT["operations_reasons"]))
        for operation, reasons in CONTRACT["operations_reasons"].items():
            self.assertNotIn("INVALID_REQUEST", reasons)
            for reason in reasons:
                self.assertIn(reason, CONTRACT["reasons"])
                state = CONTRACT["reasons"][reason]["state"]
                self.assertIn(state, CONTRACT["state_exit"])
        used = {reason for reasons in CONTRACT["operations_reasons"].values() for reason in reasons}
        used.add("INVALID_REQUEST")
        self.assertEqual(REASON_NAMES, used | frozenset(V2_CONTRACT["reason_definitions"]))
        self.assertNotIn("UNSUPPORTED_SCOPE", CONTRACT["reasons"])
        self.assertNotIn("AUTH_REJECTED", CONTRACT["reasons"])
        self.assertEqual(CONTRACT["parse_rejection_envelope"]["reason_code"], "INVALID_REQUEST")
        self.assertEqual(set(CONTRACT["parse_rejection_envelope"]), set(CONTRACT["envelope_fields"]))

    def test_exit_mapping_is_five_state_fixed_points(self) -> None:
        expected = {"PASS": 0, "MANUAL_REQUIRED": 10, "BLOCKED": 20, "FAIL": 30, "NOT_RUN": 40}
        for reason in Reason:
            self.assertEqual(exit_code(reason), expected[reason_state(reason).value])

    def test_every_operation_has_independent_typed_options(self) -> None:
        for operation, spec in CONTRACT["operations"].items():
            for name, option in spec["options"].items():
                self.assertIn(option["type"], CONTRACT["option_types"], (operation, name))
        self.assertEqual(CONTRACT["operations"]["google.verify"]["options"]["human-report"]["type"], "google-human-report")
        self.assertEqual(CONTRACT["operations"]["wifi.manual"]["options"]["human-report"]["type"], "wifi-human-report")
        self.assertEqual(CONTRACT["operations"]["wifi.manual"]["options"]["ssid-stdin"]["required_when"], {"human-report": ["completed"]})
        self.assertNotIn("--password", json.dumps(CONTRACT["operations"]).lower())

    def test_data_schema_is_closed(self) -> None:
        self.assertFalse(CONTRACT["data_shapes"]["object"]["additionalProperties"])
        pending = CONTRACT["data_shapes"]["pending_intent"]
        self.assertFalse(pending["additionalProperties"])
        self.assertEqual(pending["required"], ["schema_version", "canonical_device_key", "operation", "intent_id", "phase", "created_at"])
        self.assertFalse(CONTRACT["data_shapes"]["authorization"]["additionalProperties"])

    def test_manual_and_next_templates_are_closed(self) -> None:
        for template in CONTRACT["manual_actions"].values():
            self.assertEqual(set(template), {"checkpoint", "instructions_ref", "resume_command"})
            self.assertNotIn("password", template["resume_command"].lower())
        self.assertEqual(CONTRACT["wifi_manual_report_transitions"]["abnormal"]["reason_code"], "STATE_CONFLICT")
        self.assertEqual(CONTRACT["wifi_manual_report_transitions"]["cancelled"]["reason_code"], "HUMAN_REPORT_CANCELLED")
        self.assertIn("wifi.status", CONTRACT["next_action_allowed_operations"])
        self.assertNotIn("wifi.connect", CONTRACT["next_action_allowed_operations"])

    def test_raw_ssid_has_zero_own_surfaces_and_one_lower_adb_exception(self) -> None:
        rule = CONTRACT["ssid_handling"]
        self.assertEqual(set(rule["own_surfaces_zero_raw_ssid"]), {"cli_argv", "environment", "stdout", "stderr", "logs", "json", "state", "evidence", "temporary_files", "disk"})
        self.assertEqual(rule["unique_exception"]["operations"], ["wifi.connect"])
        self.assertEqual(rule["unique_exception"]["modes"], ["apply"])
        self.assertEqual(rule["unique_exception"]["security"], ["open"])
        self.assertIn("cmd wifi connect-network", rule["unique_exception"]["consumer"])


class ParserTests(unittest.TestCase):
    def test_inventory_never_returns_raw_serial_in_safe_view(self) -> None:
        raw = b"List of devices attached\nSYNTHETIC-SERIAL-01\tdevice product:LabProduct model:LabModel device:labdev transport_id:1\n"
        parsed = parse_inventory(raw)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed[0].raw_serial, "SYNTHETIC-SERIAL-01")
        safe = parsed[0].safe()
        self.assertNotIn("SYNTHETIC-SERIAL-01", json.dumps(safe))
        self.assertTrue(safe["usb_eligible"])

    def test_wifi_parser_compares_ssid_only_in_memory(self) -> None:
        raw = b'Wifi is enabled\nWifiInfo: SSID: "lab-open-network", BSSID: 02:00:00:00:00:01, IP: /10.1.2.3, Supplicant state: COMPLETED\n'
        parsed = parse_wifi_status(raw, "lab-open-network")
        self.assertIsNotNone(parsed)
        self.assertIs(parsed.associated_target, ObservationTruth.POSITIVE)
        self.assertIs(parsed.has_usable_ip, ObservationTruth.POSITIVE)
        self.assertNotIn("lab-open-network", repr(parsed))
        self.assertNotIn("10.1.2.3", repr(parsed))

    def test_account_checkin_discards_other_types(self) -> None:
        raw = b"Accounts: 3\ncom.google: 1\ncom.example.personal: 2\n"
        parsed = parse_google_account_checkin(raw)
        self.assertIs(parsed.observable, ObservationTruth.POSITIVE)
        self.assertEqual(parsed.google_type_count, 1)
        self.assertNotIn("personal", repr(parsed))
        normal = b"Accounts: 1\nAccount {name=person@example.test, type=com.google}\n"
        self.assertIsNone(parse_google_account_checkin(normal))

    def test_package_parser_keeps_only_candidates(self) -> None:
        raw = b"package:com.google.android.gms\npackage:com.example.unrelated\npackage:com.android.vending\n"
        self.assertEqual(parse_package_presence(raw), {"com.google.android.gms", "com.android.vending"})


if __name__ == "__main__":
    unittest.main()
