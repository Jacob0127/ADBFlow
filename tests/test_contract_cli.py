from __future__ import annotations

import json
import unittest

from adbflow.cli import _GRAMMAR
from adbflow.contracts import (
    CONTRACT,
    OPERATION_REASONS,
    REASON_NAMES,
    Reason,
    exit_code,
    reason_state,
)
from adbflow.parsers import (
    parse_google_account_checkin,
    parse_inventory,
    parse_package_presence,
    parse_wifi_status,
)


class ContractTests(unittest.TestCase):
    def test_closed_v2_tables_are_consistent(self) -> None:
        self.assertEqual(len(CONTRACT["operations"]), 14)
        self.assertEqual(set(CONTRACT["operations"]), set(OPERATION_REASONS))
        for operation, reasons in OPERATION_REASONS.items():
            self.assertNotIn("INVALID_REQUEST", reasons)
            for reason in reasons:
                self.assertIn(reason, CONTRACT["reason_definitions"])
                state = CONTRACT["reason_definitions"][reason]["state"]
                self.assertIn(state, CONTRACT["state_exit"])
        used = {reason for reasons in OPERATION_REASONS.values() for reason in reasons}
        used.add("INVALID_REQUEST")
        self.assertEqual(REASON_NAMES, used)
        self.assertNotIn("VERIFY_UNAVAILABLE", REASON_NAMES)
        self.assertNotIn("INTENT_DISPOSED", REASON_NAMES)
        self.assertEqual(CONTRACT["global_parse_reason"]["reason_code"], "INVALID_REQUEST")
        self.assertEqual(CONTRACT["schema_version"], "2.0")
        self.assertEqual(CONTRACT["contract_id"], "adbflow-phase1-v2-hardened")

    def test_exit_mapping_is_five_state_fixed_points(self) -> None:
        expected = {"PASS": 0, "MANUAL_REQUIRED": 10, "BLOCKED": 20, "FAIL": 30, "NOT_RUN": 40}
        for reason in Reason:
            self.assertEqual(exit_code(reason), expected[reason_state(reason).value])

    def test_every_operation_has_independent_typed_options(self) -> None:
        for operation, spec in CONTRACT["operations"].items():
            for name, option in spec["options"].items():
                self.assertIn(option["type"], _GRAMMAR, (operation, name))
        self.assertEqual(CONTRACT["operations"]["google.verify"]["options"]["human-report"]["type"], "google-human-report")
        self.assertEqual(CONTRACT["operations"]["wifi.manual"]["options"]["human-report"]["type"], "wifi-human-report")
        self.assertEqual(CONTRACT["operations"]["wifi.manual"]["options"]["ssid-stdin"]["required_when"], {"human-report": ["completed"]})
        self.assertNotIn("--password", json.dumps(CONTRACT["operations"]).lower())

    def test_data_schema_is_closed(self) -> None:
        self.assertFalse(CONTRACT["data_shapes"]["object"]["additionalProperties"])
        pending = CONTRACT["pending_intent_schema"]
        self.assertFalse(pending["additionalProperties"])
        self.assertEqual(
            pending["required"],
            [
                "record_type",
                "schema_version",
                "contract_id",
                "canonical_device_key",
                "operation",
                "intent_id",
                "phase",
                "created_at",
                "updated_at",
                "write_dispatched",
                "observed_transition",
                "verified",
                "verified_scope",
                "original_device",
            ],
        )
        self.assertFalse(CONTRACT["data_shapes"]["authorization"]["additionalProperties"])
        self.assertFalse(CONTRACT["local_disposition_audit_schema"]["additionalProperties"])

    def test_manual_and_next_templates_are_closed(self) -> None:
        for template in CONTRACT["manual_actions"].values():
            self.assertEqual(set(template), {"checkpoint", "instructions_ref", "resume_command"})
            self.assertNotIn("password", template["resume_command"].lower())
        self.assertEqual(set(CONTRACT["manual_actions"]), set(CONTRACT["manual_action_allowed_operations"]))
        self.assertIn("wifi.status", CONTRACT["next_action_allowed_operations"])
        self.assertNotIn("wifi.connect", CONTRACT["next_action_allowed_operations"])
        self.assertIs(CONTRACT["next_automatic"], False)

    def test_ssid_rules_are_v2_and_split_by_assignment(self) -> None:
        rule = CONTRACT["ssid_validation"]
        self.assertEqual(rule["single_read_limit"].count("at most one"), 1)
        open_rule = rule["validators"]["open_ssid_shell_safe"]
        self.assertEqual(open_rule["regex"], "^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
        self.assertEqual(open_rule["byte_length"]["max"], 32)
        protected = rule["validators"]["protected_ssid_exact_bytes"]
        self.assertIn("letter case", protected["preserve_exactly"])
        self.assertIn("NUL U+0000", protected["reject"])
        assignments = {
            (item["operation"], item["branch"]): item["validator"]
            for item in rule["assignments"]
        }
        self.assertEqual(
            assignments[("wifi.connect", "mode=apply,security=open")],
            "open_ssid_shell_safe",
        )
        self.assertEqual(
            assignments[("wifi.recover", "memory-only diagnostic comparison without target-based pending verification")],
            "protected_ssid_exact_bytes",
        )
        self.assertIn("wifi.connect dry_run ssid-stdin", rule["forbidden_branches"])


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
        self.assertTrue(parsed.associated_target)
        self.assertTrue(parsed.has_usable_ip)
        self.assertNotIn("lab-open-network", repr(parsed))
        self.assertNotIn("10.1.2.3", repr(parsed))

    def test_account_checkin_discards_other_types(self) -> None:
        raw = b"Accounts: 3\ncom.google: 1\ncom.example.personal: 2\n"
        parsed = parse_google_account_checkin(raw)
        self.assertTrue(parsed.observable)
        self.assertEqual(parsed.google_type_count, 1)
        self.assertNotIn("personal", repr(parsed))
        normal = b"Accounts: 1\nAccount {name=person@example.test, type=com.google}\n"
        self.assertIsNone(parse_google_account_checkin(normal))

    def test_package_parser_keeps_only_candidates(self) -> None:
        raw = b"package:com.google.android.gms\npackage:com.example.unrelated\npackage:com.android.vending\n"
        self.assertEqual(parse_package_presence(raw), {"com.google.android.gms", "com.android.vending"})


if __name__ == "__main__":
    unittest.main()
