from __future__ import annotations

import json
import unittest

from adbflow.contracts import CONTRACT, INPUT_OPTION_TYPES, REASON_NAMES, Reason, exit_code, reason_allowed, reason_state
from adbflow.parsers import (
    parse_google_account_checkin, parse_inventory, parse_package_presence, parse_wifi_status,
)


class ContractTests(unittest.TestCase):
    def test_v2_closed_tables_are_consistent(self) -> None:
        self.assertEqual(CONTRACT["contract_id"], "adbflow-phase1-v2-hardened-r1")
        self.assertEqual(CONTRACT["schema_version"], "2.1")
        self.assertEqual(len(CONTRACT["operations"]), 14)
        self.assertEqual(len(CONTRACT["reason_definitions"]), 46)
        self.assertEqual(len(CONTRACT["exit_catalog"]), 230)
        self.assertEqual(REASON_NAMES, set(CONTRACT["reason_definitions"]))
        self.assertIsNone(CONTRACT["global_parse_reason"]["envelope_identity"]["verified"])
        for operation, spec in CONTRACT["operations"].items():
            self.assertTrue(set(spec["modes"]).issubset(CONTRACT["modes"]))
            for name, option in spec["options"].items():
                self.assertIn(option["type"], INPUT_OPTION_TYPES, (operation, name))
        self.assertNotIn("--password", json.dumps(CONTRACT["operations"]).lower())

    def test_exit_mapping_is_five_state_fixed_points(self) -> None:
        expected = {"PASS": 0, "MANUAL_REQUIRED": 10, "BLOCKED": 20, "FAIL": 30, "NOT_RUN": 40}
        for reason in Reason:
            self.assertEqual(exit_code(reason), expected[reason_state(reason).value])

    def test_unknown_is_null_and_old_reason_names_are_not_in_v2(self) -> None:
        self.assertIn(Reason.OBSERVATION_UNAVAILABLE, Reason)
        self.assertIn(Reason.LOCAL_DISPOSITION_RECORDED, Reason)
        self.assertNotIn("VERIFY_UNAVAILABLE", Reason.__members__)
        self.assertNotIn("INTENT_DISPOSED", Reason.__members__)
        for row in CONTRACT["exit_catalog"]:
            if row["reason_code"] in (
                "OBSERVATION_UNAVAILABLE", "UNSUPPORTED_OS", "USER_CANCELLED",
                "OUTCOME_UNKNOWN", "INTERNAL_ERROR", "LOCAL_DISPOSITION_RECORDED",
            ):
                self.assertIsNone(row["verified"], row["id"])
        self.assertEqual(REASON_NAMES, {row["reason_code"] for row in CONTRACT["exit_catalog"]})

    def test_data_schema_is_closed(self) -> None:
        self.assertFalse(CONTRACT["data_shapes"]["object"]["additionalProperties"])
        pending = CONTRACT["pending_intent_schema"]
        self.assertFalse(pending["additionalProperties"])
        self.assertIn("original_device", pending["required"])
        self.assertNotIn("target_ssid", pending["properties"])
        self.assertFalse(CONTRACT["data_shapes"]["authorization"]["additionalProperties"])

    def test_manual_and_next_templates_are_closed(self) -> None:
        for template in CONTRACT["manual_actions"].values():
            self.assertEqual(set(template), {"checkpoint", "instructions_ref", "resume_command"})
            self.assertNotIn("password", template["resume_command"].lower())
        self.assertNotIn("wifi.connect", CONTRACT["next_action_allowed_operations"])
        self.assertIs(CONTRACT["next_automatic"], False)
        self.assertTrue(reason_allowed("wifi.connect", "OUTCOME_UNKNOWN"))


class ParserTests(unittest.TestCase):
    def test_inventory_requires_physical_usb_evidence_and_hides_serial(self) -> None:
        raw = b"List of devices attached\nSYNTHETIC-SERIAL-01\tdevice usb:1-1 product:LabProduct model:LabModel device:labdev transport_id:1\n"
        parsed = parse_inventory(raw)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed[0].raw_serial, "SYNTHETIC-SERIAL-01")
        safe = parsed[0].safe()
        self.assertNotIn("SYNTHETIC-SERIAL-01", json.dumps(safe))
        self.assertTrue(safe["usb_eligible"])

        for serial in ("emulator-5554", "adb-ABC._adb-tls-connect._tcp", "192.0.2.1:5555"):
            text = f"List of devices attached\n{serial}\tdevice usb:1-1 model:x\n".encode("ascii")
            self.assertFalse(parse_inventory(text)[0].usb_eligible, serial)
        no_evidence = b"List of devices attached\nSYNTHETIC-SERIAL-01\tdevice model:LabModel\n"
        self.assertFalse(parse_inventory(no_evidence)[0].usb_eligible)

    def test_wifi_parser_compares_ssid_only_in_memory(self) -> None:
        raw = b'Wifi is enabled\nWifiInfo: SSID: "lab-open-network", BSSID: 02:00:00:00:00:01, IP: /10.1.2.3, Supplicant state: COMPLETED\n'
        parsed = parse_wifi_status(raw, "lab-open-network")
        self.assertIsNotNone(parsed)
        self.assertTrue(parsed.associated_target)
        self.assertTrue(parsed.has_usable_ip)
        self.assertFalse(parsed.other_network_associated)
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

    def test_package_parser_keeps_only_candidates_and_rejects_noise(self) -> None:
        raw = b"package:com.google.android.gms\npackage:com.example.unrelated\npackage:com.android.vending\n"
        self.assertEqual(parse_package_presence(raw), {"com.google.android.gms", "com.android.vending"})
        self.assertIsNone(parse_package_presence(b"service failed without a package listing\n"))


if __name__ == "__main__":
    unittest.main()
