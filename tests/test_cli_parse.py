from __future__ import annotations

import io
import json
import unittest
from pathlib import Path

from adbflow.cli import CLIContext, run_cli
from tests.helpers import PASSWORD_SENTINEL, SERIAL, SSID, TOKEN_SENTINEL, make_harness
from tests.validators import validate_envelope


class ClosedCLIParserTests(unittest.TestCase):
    def setUp(self) -> None:
        self.h = make_harness()
        self.addCleanup(self.h.close)

    def invoke(self, argv: list[str], stdin_text: str = "") -> tuple[int, dict[str, object], str, str]:
        out, err = io.StringIO(), io.StringIO()
        rc = run_cli(argv, context=CLIContext(self.h.service, self.h.clock), stdin=io.StringIO(stdin_text), stdout=out, stderr=err)
        return rc, json.loads(out.getvalue()), out.getvalue(), err.getvalue()

    def assert_invalid(self, argv: list[str], stdin_text: str = "") -> None:
        before_files = sorted(str(p.relative_to(self.h.temp.name)) for p in Path(self.h.temp.name).rglob("*"))
        before_calls = len(self.h.transport.calls)
        rc, env, stdout, stderr = self.invoke(argv, stdin_text)
        validate_envelope(env)
        self.assertEqual(rc, 40)
        self.assertEqual(env["operation"], "invalid_request")
        self.assertEqual(env["mode"], "invalid_request")
        self.assertEqual(env["state"], "NOT_RUN")
        self.assertEqual(env["reason_code"], "INVALID_REQUEST")
        self.assertFalse(env["ok"])
        self.assertFalse(env["write_dispatched"])
        self.assertFalse(env["observed_transition"])
        self.assertIsNone(env["verified"])
        self.assertEqual(env["observations"], {})
        self.assertEqual(env["data"], {})
        self.assertEqual(stderr, "")
        self.assertEqual(len(self.h.transport.calls), before_calls)
        after_files = sorted(str(p.relative_to(self.h.temp.name)) for p in Path(self.h.temp.name).rglob("*"))
        self.assertEqual(before_files, after_files)
        for value in (SERIAL, PASSWORD_SENTINEL, TOKEN_SENTINEL, SSID):
            self.assertNotIn(value, stdout + stderr)

    def test_f12_serial_missing_multiple_empty_and_positional_are_identical_rejection(self) -> None:
        cases = [
            ["check"],
            ["check", "--serial", SERIAL, "--serial", "SYNTHETIC-SERIAL-02"],
            ["check", "--serial", ""],
            ["check", "--serial", SERIAL, "extra"],
            ["check", "--serial", "SYNTHETIC SERIAL"],
            ["check", "--serial", "SYNTHETIC\nSERIAL"],
            ["check", "--serial", "192.0.2.1:5555"],
        ]
        for argv in cases:
            with self.subTest(argv=argv):
                self.assert_invalid(argv)

    def test_unknown_alias_fields_and_equals_syntax_are_rejected(self) -> None:
        for argv in (
            ["wifi.status", "--serial", SERIAL],
            ["wifi", "connect", "--serial", SERIAL, "--security", "open", "--mode=apply"],
            ["check", "--serial", SERIAL, "--network-ref", "old-contract"],
            ["check", "--serial", SERIAL, "--unknown", "value"],
            ["inventory", "--debug-raw"],
        ):
            with self.subTest(argv=argv):
                self.assert_invalid(argv)

    def test_f15_password_like_inputs_have_no_entrance_or_echo(self) -> None:
        for flag in ("--password", "--passphrase", "--otp", "--token", "--cookie", "--recovery-code", "--email"):
            self.assert_invalid(["wifi", "connect", "--serial", SERIAL, "--security", "open", flag, PASSWORD_SENTINEL])
            self.assert_invalid(["google", "verify", "--serial", SERIAL, "--human-report", "completed", flag, TOKEN_SENTINEL])

    def test_human_report_is_bound_per_operation(self) -> None:
        self.assert_invalid(["google", "verify", "--serial", SERIAL, "--human-report", "abnormal"])
        self.assert_invalid(["wifi", "manual", "--serial", SERIAL, "--security", "wpa2", "--human-report", "risk_control"])
        self.assert_invalid(["wifi", "manual", "--serial", SERIAL, "--security", "open"])

    def test_ssid_and_confirm_disposition_are_valueless_switches(self) -> None:
        self.assert_invalid(["wifi", "status", "--serial", SERIAL, "--ssid-stdin", SSID])
        self.assert_invalid(["intent", "dispose", "--serial", SERIAL, "--intent-id", "00000000-0000-4000-8000-000000000000", "--confirm-local-disposition", "true"])
        self.assert_invalid(["wifi", "status", "--serial", SERIAL, "--ssid-stdin", "--ssid-stdin"])

    def test_conditionally_forbidden_ssid_and_lock_wait_are_rejected(self) -> None:
        self.assert_invalid(["wifi", "connect", "--serial", SERIAL, "--security", "open", "--mode", "dry_run", "--ssid-stdin"], SSID + "\n")
        self.assert_invalid(["wifi", "connect", "--serial", SERIAL, "--security", "wpa2", "--mode", "apply", "--ssid-stdin"], SSID + "\n")
        self.assert_invalid(["wifi", "manual", "--serial", SERIAL, "--security", "wpa3", "--human-report", "cancelled", "--ssid-stdin"], SSID + "\n")
        self.assert_invalid(["wifi", "connect", "--serial", SERIAL, "--security", "open", "--lock-wait-ms", "10"])

    def test_actions_encoding_is_closed_comma_list(self) -> None:
        base = ["auth", "register", "--serial", SERIAL, "--alias", "lab-a", "--ttl-minutes", "30", "--purpose", "phase1-acceptance", "--actions"]
        for value in ("", "check,,google_guide", "check, check", "check,unknown", "check, google_guide", "check,timeprice"):
            self.assert_invalid(base + [value])

    def test_integer_formats_and_purpose_are_strict(self) -> None:
        for value in ("-1", "0", "481", "1.5", "+5", "1e2", "9999999999"):
            self.assert_invalid(["auth", "register", "--serial", SERIAL, "--alias", "lab-a", "--ttl-minutes", value, "--purpose", "phase1-acceptance", "--actions", "check"])
        for purpose in ("TimePrice", "phase1-timeprice", "anything-else"):
            self.assert_invalid(["auth", "register", "--serial", SERIAL, "--alias", "lab-a", "--ttl-minutes", "30", "--purpose", purpose, "--actions", "check"])

    def test_dry_run_valid_is_zero_calls_zero_state_and_no_stdin_read(self) -> None:
        before = sorted(str(p.relative_to(self.h.temp.name)) for p in Path(self.h.temp.name).rglob("*"))
        rc, env, stdout, stderr = self.invoke(["wifi", "connect", "--serial", SERIAL, "--security", "open"], SSID)
        after = sorted(str(p.relative_to(self.h.temp.name)) for p in Path(self.h.temp.name).rglob("*"))
        self.assertEqual((rc, env["state"], env["reason_code"]), (40, "NOT_RUN", "PLAN_ONLY"))
        self.assertIsNone(env["verified"])
        self.assertEqual(env["operation"], "wifi.connect")
        self.assertEqual(env["mode"], "dry_run")
        self.assertEqual(before, after)
        self.assertEqual(self.h.transport.calls, [])
        self.assertNotIn(SERIAL, stdout)
        self.assertNotIn(SSID, stdout)

    def test_wifi_apply_ssid_is_read_only_from_stdin_and_operation_is_stable(self) -> None:
        rc, env, stdout, stderr = self.invoke(["wifi", "connect", "--serial", "UNREGISTERED-SERIAL", "--security", "open", "--mode", "apply", "--ssid-stdin"], SSID + "\n")
        self.assertEqual((rc, env["state"], env["reason_code"], env["operation"], env["mode"]), (20, "BLOCKED", "DEVICE_UNAUTHORIZED", "wifi.connect", "apply"))
        self.assertNotIn(SSID, stdout + stderr)
        self.assertEqual(self.h.transport.calls, [])


if __name__ == "__main__":
    unittest.main()
