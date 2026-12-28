"""Offline synthetic-byte self-tests; this module never starts ADB or touches state."""

from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import unittest


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import diagnostic_parser as parser  # noqa: E402
import probe  # noqa: E402


def capture(
    stdout: bytes = b"",
    stderr: bytes = b"",
    *,
    status: str = "exited",
    returncode: int | None = 0,
    overflow: bool = False,
    duration: str = "<50ms",
    collector_error: bool = False,
) -> parser.RawCapture:
    return parser.RawCapture(
        status, True, returncode, stdout, stderr, len(stdout), len(stderr),
        overflow, duration, collector_error,
    )


def evidence_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True)


class TransportSanitizerTests(unittest.TestCase):
    def test_rc20_empty_stdout_nonempty_stderr_keeps_only_counts_and_class(self) -> None:
        raw = b"opaque diagnostic content that is never evidence"
        record, safe = parser.sanitize_transport_result(capture(stderr=raw, returncode=20))
        self.assertTrue(safe)
        self.assertEqual(record["status"], "exited")
        self.assertEqual(record["returncode"], 20)
        self.assertEqual(record["stdout_bytes"], 0)
        self.assertEqual(record["stderr_bytes"], len(raw))
        self.assertEqual(record["diagnostic_classes"], ["UNCLASSIFIED_DISCARD"])
        self.assertNotIn("opaque diagnostic", evidence_json(record))

    def test_permission_clue(self) -> None:
        record, _ = parser.sanitize_transport_result(capture(stderr=b"Permission denial: requires android.permission.X", returncode=1))
        self.assertIn("PERMISSION_DENIED_CLUE", record["diagnostic_classes"])
        self.assertNotIn("Permission denial", evidence_json(record))

    def test_service_unavailable_clue(self) -> None:
        record, _ = parser.sanitize_transport_result(capture(stderr=b"Can't find service: wifi", returncode=20))
        self.assertEqual(record["diagnostic_classes"], ["SERVICE_UNAVAILABLE_CLUE"])

    def test_selinux_clue(self) -> None:
        record, _ = parser.sanitize_transport_result(capture(stderr=b"avc: denied { connect } scontext=u:r:shell:s0", returncode=13))
        self.assertIn("SELINUX_CLUE", record["diagnostic_classes"])

    def test_syntax_clue(self) -> None:
        record, _ = parser.sanitize_transport_result(capture(stderr=b"usage: cmd wifi status [--help]", returncode=20))
        self.assertIn("SYNTAX_CLUE", record["diagnostic_classes"])

    def test_not_found_clue(self) -> None:
        record, _ = parser.sanitize_transport_result(capture(stderr=b"cmd: not found", returncode=127))
        self.assertIn("NOT_FOUND", record["diagnostic_classes"])

    def test_invalid_encoding_is_flagged_and_not_parsed(self) -> None:
        raw = b"device\xff\xfe"
        record, safe = parser.sanitize_transport_result(capture(raw))
        self.assertFalse(safe)
        self.assertIn("INVALID_UTF8", record["byte_discard_flags"])
        self.assertEqual(record["diagnostic_classes"], [])
        self.assertIsNone(parser.parse_transport_state(raw))

    def test_nul_is_flagged_and_not_parsed(self) -> None:
        raw = b"device\x00hidden"
        record, safe = parser.sanitize_transport_result(capture(raw))
        self.assertFalse(safe)
        self.assertIn("NUL_PRESENT", record["byte_discard_flags"])
        self.assertIsNone(parser.parse_transport_state(raw))
        self.assertNotIn("hidden", evidence_json(record))

    def test_ansi_is_flagged_and_not_parsed(self) -> None:
        raw = b"\x1b[31mEnforcing\x1b[0m"
        record, safe = parser.sanitize_transport_result(capture(raw))
        self.assertFalse(safe)
        self.assertIn("ANSI_PRESENT", record["byte_discard_flags"])
        self.assertIn("CONTROL_PRESENT", record["byte_discard_flags"])
        self.assertIsNone(parser.parse_enforce(raw))

    def test_timeout_discards_partial_payload(self) -> None:
        raw = b"SERIAL SHOULD NEVER ESCAPE"
        record, safe = parser.sanitize_transport_result(capture(raw, status="timeout", returncode=None, duration=">=1000ms"))
        self.assertFalse(safe)
        self.assertEqual(record["status"], "timeout")
        self.assertIsNone(record["returncode"])
        self.assertEqual(record["duration_bucket"], ">=1000ms")
        self.assertEqual(record["diagnostic_classes"], [])
        self.assertNotIn("SERIAL", evidence_json(record))

    def test_output_limit_discards_payload_and_never_parses(self) -> None:
        raw = b"device"
        record, safe = parser.sanitize_transport_result(capture(raw, returncode=0, overflow=True))
        self.assertFalse(safe)
        self.assertEqual(record["status"], "output_limit")
        self.assertTrue(record["output_limit_hit"])
        self.assertNotIn("device", evidence_json(record).replace('"status": "output_limit"', ""))

    def test_collector_error_has_fixed_exception_status(self) -> None:
        record, safe = parser.sanitize_transport_result(capture(b"secret", collector_error=True))
        self.assertFalse(safe)
        self.assertEqual(record["status"], "exception")
        self.assertNotIn("secret", evidence_json(record))

    def test_bounded_drain_keeps_counts_and_drops_overflow_buffer(self) -> None:
        box: dict[str, object] = {}
        parser_probe_limit = 16
        probe._drain_pipe(io.BytesIO(b"0123456789abcdef-extra"), parser_probe_limit, box)
        self.assertEqual(box["total"], 22)
        self.assertTrue(box["overflow"])
        self.assertEqual(box["data"], b"")
        self.assertFalse(box["error"])

    def test_duration_bucket_boundaries(self) -> None:
        self.assertEqual(parser.duration_bucket(0.049), "<50ms")
        self.assertEqual(parser.duration_bucket(0.050), "50-249ms")
        self.assertEqual(parser.duration_bucket(0.250), "250-999ms")
        self.assertEqual(parser.duration_bucket(1.000), ">=1000ms")


class AllowlistParserTests(unittest.TestCase):
    def test_transport_uid_sdk_release_and_enforce_values(self) -> None:
        self.assertEqual(parser.parse_transport_state(b"device\n"), "device")
        self.assertEqual(parser.parse_uid(b"2000\n"), 2000)
        self.assertEqual(parser.parse_sdk(b"37\n"), 37)
        self.assertEqual(parser.parse_release(b"16\n"), "16")
        self.assertEqual(parser.parse_enforce(b"Enforcing\n"), "enforcing")
        self.assertIsNone(parser.parse_transport_state(b"unexpected text\n"))

    def test_fixed_command_basenames_and_known_system_bin_path(self) -> None:
        self.assertEqual(parser.COMMAND_BASENAMES, ("cmd", "wifi", "pm", "settings", "dumpsys", "getprop", "id", "getenforce"))
        result = parser.parse_command_path(b"/system/bin/cmd\n", "cmd")
        self.assertEqual(result["path_status"], "KNOWN_SYSTEM_BIN_BASENAME")
        self.assertEqual(result["normalized_system_dir"], "SYSTEM_BIN")
        self.assertNotIn("/system/bin/cmd", evidence_json(result))

    def test_command_v_empty_rc_zero_is_not_found_only_as_path_result(self) -> None:
        result = parser.parse_command_path(b"", "wifi")
        self.assertFalse(result["found"])
        self.assertEqual(result["path_status"], "NOT_FOUND")

    def test_unexpected_command_path_never_retains_path(self) -> None:
        raw = b"/data/local/tmp/private-wrapper\n"
        result = parser.parse_command_path(raw, "cmd")
        self.assertTrue(result["discarded"])
        self.assertEqual(result["path_status"], "UNEXPECTED_PATH_DISCARDED")
        self.assertEqual(result["found"], False)
        self.assertNotIn("private-wrapper", evidence_json(result))

    def test_wifi_help_reduces_to_capability_booleans(self) -> None:
        result = parser.parse_wifi_help(b"Usage: cmd wifi status\nconnect-network <ssid> open|wpa3|wep|owe|wpa2\n")
        self.assertTrue(result["status_option_observed"])
        self.assertTrue(result["connect_network_observed"])
        self.assertTrue(result["open_security_with_connect_observed"])
        self.assertNotIn("ssid", evidence_json(result).lower())

    def test_wifi_status_never_retains_ssid_bssid_or_ip(self) -> None:
        ssid, bssid, address = "private-lab-network", "aa:bb:cc:dd:ee:ff", "192.168.50.25"
        raw = (
            f"Wifi is enabled\nSupplicant state: COMPLETED\nSSID: \"{ssid}\"\n"
            f"BSSID: {bssid}\nIP address: {address}\n"
        ).encode()
        result = parser.parse_wifi_status(raw)
        self.assertTrue(result["wifi_enabled_observed"])
        self.assertTrue(result["completed_connection_marker_observed"])
        self.assertTrue(result["ssid_label_present"])
        self.assertTrue(result["bssid_label_present"])
        self.assertTrue(result["ip_label_present"])
        encoded = evidence_json(result)
        for value in (ssid, bssid, address):
            self.assertNotIn(value, encoded)
        self.assertEqual(parser.evidence_safety_violations(result), [])

    def test_settings_toggle_has_minimal_fixed_values(self) -> None:
        self.assertEqual(parser.parse_global_toggle(b"0\n"), "VALUE_0")
        self.assertEqual(parser.parse_global_toggle(b"1\n"), "VALUE_1")
        self.assertEqual(parser.parse_global_toggle(b"null\n"), "NULL_SETTING")
        self.assertIsNone(parser.parse_global_toggle(b"private-value\n"))

    def test_proxy_values_are_classified_not_copied(self) -> None:
        raw = b"proxy.lab.example:8080"
        result = parser.parse_proxy_setting(raw)
        self.assertEqual(result["setting_class"], "NONEMPTY_VALUE_REDACTED")
        self.assertFalse(result["value_retained"])
        self.assertNotIn("proxy.lab.example", evidence_json(result))
        self.assertEqual(parser.parse_proxy_setting(b"null\n")["setting_class"], "NULL_SETTING")
        self.assertEqual(parser.parse_proxy_setting(b":0\n")["setting_class"], "DISABLED_MARKER")

    def test_single_package_empty_output_does_not_infer_absence(self) -> None:
        result = parser.parse_single_package_query(b"", "com.google.android.gms")
        self.assertFalse(result["matching_package_line_observed"])
        self.assertFalse(result["absence_inferred"])
        found = parser.parse_single_package_query(b"package:com.google.android.gms\n", "com.google.android.gms")
        self.assertTrue(found["matching_package_line_observed"])
        self.assertFalse(found["absence_inferred"])

    def test_package_parser_discards_unexpected_package_lines(self) -> None:
        result = parser.parse_single_package_query(b"package:com.private.other\n", "com.google.android.gms")
        self.assertEqual(result["unexpected_lines_discarded_count"], 1)
        self.assertFalse(result["query_scope_consistent"])
        self.assertNotIn("com.private.other", evidence_json(result))

    def test_connectivity_and_account_dumps_keep_shape_only(self) -> None:
        connectivity = b"Wifi network: SSID: lab SSID: aa:bb:cc:dd:ee:ff IP address: 10.20.30.40\n"
        connectivity_result = parser.parse_connectivity(connectivity)
        self.assertTrue(connectivity_result["redacted_sensitive_field_marker_observed"])
        for value in ("10.20.30.40", "aa:bb:cc:dd:ee:ff", "lab"):
            self.assertNotIn(value, evidence_json(connectivity_result))

        account = b"person@example.test\nOtherAccount: 7\ncom.google: 2\n"
        account_result = parser.parse_google_account_checkin(account)
        self.assertEqual(account_result["google_type_count"], 2)
        self.assertTrue(account_result["format_recognized"])
        for value in ("person@example.test", "OtherAccount"):
            self.assertNotIn(value, evidence_json(account_result))

    def test_ordinary_account_dump_is_not_interpeted_as_absent(self) -> None:
        result = parser.parse_google_account_checkin(b"Accounts: 2\nAccount name: a@b.test\n")
        self.assertFalse(result["observable"])
        self.assertIsNone(result["google_type_count"])

    def test_synthetic_inventory_raw_serial_exists_only_in_parser_memory(self) -> None:
        serial = "FAKE-RESEARCH-SERIAL-0001"
        raw = (
            b"List of devices attached\n" + serial.encode() +
            b" device product:cmf_lab model:CMF_Lab device:cmf_lab transport_id:9\n"
        )
        rows = probe._parse_inventory(raw)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].raw_serial, serial)
        summary = probe._inventory_summary(rows)
        self.assertEqual(summary, {"device": 1})
        record = {"parsed": True, "rows_by_state": summary, "raw_serial_retained": False}
        self.assertNotIn(serial, evidence_json(record))
        self.assertEqual(parser.evidence_safety_violations(record, serial), [])
        bad = {"raw_serial": serial}
        self.assertIn("RAW_SERIAL_PRESENT", parser.evidence_safety_violations(bad, serial))

    def test_inventory_multiple_device_rows_are_observable_as_two(self) -> None:
        raw = (
            b"List of devices attached\n"
            b"FAKE-ONE device product:p model:Model device:d\n"
            b"FAKE-TWO device product:p model:Model device:d\n"
        )
        rows = probe._parse_inventory(raw)
        self.assertEqual(probe._inventory_summary(rows), {"device": 2})


class ProfileGuardTests(unittest.TestCase):
    def test_device_command_inventory_is_fixed_and_complete(self) -> None:
        expected = [
            "GET_STATE", "GETPROP_SDK", "GETPROP_RELEASE", "ID_U", "GETENFORCE",
            "COMMAND_V_CMD", "COMMAND_V_WIFI", "COMMAND_V_PM", "COMMAND_V_SETTINGS",
            "COMMAND_V_DUMPSYS", "COMMAND_V_GETPROP", "COMMAND_V_ID", "COMMAND_V_GETENFORCE",
            "CMD_WIFI_HELP", "CMD_WIFI_STATUS", "SETTINGS_AIRPLANE", "SETTINGS_HTTP_PROXY",
            "SETTINGS_GLOBAL_HTTP_PROXY_HOST", "PM_LIST_GMS", "PM_LIST_GSF", "PM_LIST_VENDING",
            "DUMPSYS_CONNECTIVITY", "DUMPSYS_ACCOUNT_CHECKIN",
        ]
        self.assertEqual([command.argv_id for command in probe.DEVICE_COMMANDS], expected)
        self.assertEqual(len(probe.DEVICE_COMMANDS), 23)
        flat = [token.lower() for command in probe.DEVICE_COMMANDS for token in command.args]
        for prohibited in ("apply", "connect", "toggle", "reconnect", "root", "input", "am", "screenshot", "scan-results"):
            self.assertNotIn(prohibited, flat)
        self.assertEqual(flat.count("wifi"), 3)  # fixed basename lookup + help token + status token

    def test_fixed_binary_pin_constants(self) -> None:
        self.assertEqual(str(probe.FIXED_ADB_PATH), r"C:\Program Files\Adb\platform-tools\adb.exe")
        self.assertEqual(probe.PINNED_ADB_SIZE, 8659608)
        self.assertEqual(probe.PINNED_ADB_SHA256, "bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee")
        self.assertEqual(probe.TIMEOUT_SECONDS, 3.0)
        self.assertEqual(probe.OUTPUT_LIMIT_BYTES, 65536)

    def test_masked_and_opaque_identity_never_contains_raw_serial(self) -> None:
        serial = "FAKE-RESEARCH-SERIAL-IDENTITY"
        self.assertNotIn(serial, probe._masked_serial(serial))
        self.assertNotIn(serial, probe._opaque_alias(serial))
        self.assertRegex(probe._canonical_device_key(serial), r"^[0-9a-f]{64}$")

    def test_acl_shape_accepts_only_protected_full_access_known_principals(self) -> None:
        sid = "S-1-5-21-1-2-3-1001"
        good = f"D:PAI(A;OICI;FA;;;OW)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;{sid})"
        self.assertTrue(probe._restricted_directory_sddl(good, sid))
        other = good + "(A;OICI;FA;;;WD)"
        self.assertFalse(probe._restricted_directory_sddl(other, sid))
        unprotected = good.replace("D:PAI", "D:AI")
        self.assertFalse(probe._restricted_directory_sddl(unprotected, sid))

    def test_final_evidence_guard_detects_common_secret_shapes(self) -> None:
        self.assertIn("MAC_LIKE_VALUE_PRESENT", parser.evidence_safety_violations({"x": "aa:bb:cc:dd:ee:ff"}))
        self.assertIn("IPV4_LIKE_VALUE_PRESENT", parser.evidence_safety_violations({"x": "10.20.30.40"}))
        self.assertIn("EMAIL_LIKE_VALUE_PRESENT", parser.evidence_safety_violations({"x": "person@example.test"}))
        self.assertIn("SENSITIVE_FIELD_VALUE_PRESENT", parser.evidence_safety_violations({"x": "SSID: private"}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
