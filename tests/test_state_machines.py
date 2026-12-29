from __future__ import annotations

import json
import unittest

from adbflow.contracts import CONTRACT, Request
from adbflow.redaction import canonical_device_key
from adbflow.transport import ResultStatus

from tests.helpers import SERIAL, SSID, conflict_responses, make_harness, ok, pending_device, result, wifi_status_text
from tests.test_workflow import WorkflowBase


class ReliabilityTests(WorkflowBase):
    def prepared_apply(self):
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        return h

    def test_f07_read_timeout_retries_at_most_once_and_is_blocked_not_fail(self) -> None:
        h = self.make()
        h.transport.on("get-state", result(ResultStatus.TIMEOUT, initiated=True))
        h.transport.on("get-state", result(ResultStatus.TIMEOUT, initiated=True))
        outcome = h.service.execute(Request("check", "read_only", serial=SERIAL))
        self.assert_outcome(outcome, "BLOCKED", 20, "READ_TIMEOUT")
        self.assertEqual(len([call for call in h.transport.device_calls if "get-state" in call]), 2)
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_f06_write_timeout_is_outcome_unknown_and_pending_intent_blocks_rewrite(self) -> None:
        h = self.prepared_apply()
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), result(ResultStatus.TIMEOUT, initiated=True))
        first = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(first, "BLOCKED", 20, "OUTCOME_UNKNOWN")
        self.assertTrue(first.write_dispatched)
        self.assertIsNone(first.verified)
        self.assertFalse(first.observed_transition)
        self.assertEqual(first.next_step, {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": False})
        self.assertEqual(len(h.service.intents.list_safe()), 1)
        second = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(second, "BLOCKED", 20, "PENDING_INTENT")
        self.assertFalse(second.write_dispatched)
        self.assertEqual(len(h.transport.mutation_calls()), 1)

    def test_f06_not_started_proves_no_dispatch_and_archives_aborted(self) -> None:
        h = self.prepared_apply()
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), result(ResultStatus.NOT_STARTED, initiated=False))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "NOT_RUN", 40, "WRITE_NOT_DISPATCHED")
        self.assertFalse(outcome.write_dispatched)
        self.assertEqual(h.service.intents.list_safe(), [])
        history = list(h.root.directory("intent-history").glob("*.aborted.json"))
        self.assertEqual(len(history), 1)

    def test_f16_cancel_before_dispatch_is_not_run_and_after_dispatch_is_blocked(self) -> None:
        h = self.prepared_apply()
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), lambda _s, _a, _c: h.cancel.cancel() or result(ResultStatus.CANCELLED, initiated=True))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "BLOCKED", 20, "OUTCOME_UNKNOWN")
        self.assertTrue(outcome.write_dispatched)
        self.assertEqual(len(h.service.intents.list_safe()), 1)
        h2 = self.prepared_apply()
        h2.service.cancel.cancel()
        pre = h2.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(pre, "NOT_RUN", 40, "USER_CANCELLED")
        self.assertFalse(pre.write_dispatched)
        self.assertEqual(h2.transport.calls, [])
        h3 = self.prepared_apply()
        h3.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), result(ResultStatus.CANCELLED, initiated=False))
        unsent = h3.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(unsent, "NOT_RUN", 40, "USER_CANCELLED")
        self.assertFalse(unsent.write_dispatched)
        self.assertFalse(unsent.observed_transition)
        self.assertEqual(h3.service.intents.list_safe(), [])

    def test_initiated_write_without_trusted_terminal_observation_is_outcome_unknown(self) -> None:
        cases = {
            "read_timeout": result(ResultStatus.TIMEOUT, initiated=True),
            "read_disconnect": result(ResultStatus.NOT_STARTED, initiated=False),
            "read_cancel": result(ResultStatus.CANCELLED, initiated=False),
            "read_unobservable": result(ResultStatus.OUTPUT_LIMIT, initiated=True, returncode=0),
        }
        for name, post_read in cases.items():
            with self.subTest(phase=name):
                h = self.make()
                h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
                conflict_responses(h.transport)
                after_dispatch = {"value": False}
                def status_after_write(_serial, _args, _cancel, response=post_read, marker=after_dispatch):
                    return response if marker["value"] else ok(wifi_status_text())
                h.transport.always(("shell", "cmd", "wifi", "status"), status_after_write)
                def wrote(_serial, _args, _cancel, marker=after_dispatch):
                    marker["value"] = True
                    return result(ResultStatus.EXITED, initiated=True, returncode=0, stdout=b"Connection initiated\n")
                h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), wrote)
                outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assert_outcome(outcome, "BLOCKED", 20, "OUTCOME_UNKNOWN")
                self.assertTrue(outcome.write_dispatched)
                self.assertFalse(outcome.observed_transition)
                self.assertIsNone(outcome.verified)
                self.assertEqual(outcome.verified_scope, "NONE")
                self.assertEqual(outcome.next_step, {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": False})
                for key, value in {"pending_intent_count": 1}.items():
                    self.assertEqual(outcome.observations[key], value)
                self.assertEqual(len(h.service.intents.list_safe()), 1)
                self.assertEqual(len(h.transport.mutation_calls()), 1)
                h.close()

    def test_cancel_after_confirmed_write_receipt_during_verify_is_outcome_unknown(self) -> None:
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        for text in (wifi_status_text(), wifi_status_text(), wifi_status_text()):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        armed = {"value": False}
        def wrote(_serial, _args, _cancel):
            armed["value"] = True
            return result(ResultStatus.EXITED, initiated=True, returncode=0, stdout=b"Connection initiated\n")
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), wrote)
        def cancel_during_verify(_seconds):
            if armed["value"]:
                h.cancel.cancel()
        h.clock.on_sleep = cancel_during_verify
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "BLOCKED", 20, "OUTCOME_UNKNOWN")
        self.assertTrue(outcome.write_dispatched)
        self.assertIsNone(outcome.verified)
        self.assertEqual(len(h.service.intents.list_safe()), 1)
        self.assertEqual(len(h.transport.mutation_calls()), 1)

    def test_f08_ansi_and_fake_success_tokens_still_require_state(self) -> None:
        h = self.prepared_apply()
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("\x1b[32mConnection initiated\x1b[0m\nSUCCESS\n"))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "FAIL", 30, "VERIFICATION_MISMATCH")
        self.assertTrue(outcome.write_dispatched)

    def test_f08_nonzero_without_authenticated_receipt_is_not_rejection(self) -> None:
        h = self.prepared_apply()
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), result(ResultStatus.EXITED, initiated=True, returncode=1, stdout=b""))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "FAIL", 30, "VERIFICATION_MISMATCH")
        self.assertTrue(outcome.write_dispatched)
        self.assertEqual(len(h.transport.mutation_calls()), 1)

    def test_f08_truncated_read_is_never_parsed_as_success(self) -> None:
        h = self.make()
        h.transport.always("get-state", result(ResultStatus.OUTPUT_LIMIT, initiated=True, returncode=0))
        outcome = h.service.execute(Request("check", "read_only", serial=SERIAL))
        self.assert_outcome(outcome, "BLOCKED", 20, "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(outcome.verified)
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_output_limit_after_write_remains_outcome_unknown(self) -> None:
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        for text in (wifi_status_text(), wifi_status_text(), wifi_status_text(SSID, ip="10.2.2.3"), wifi_status_text(SSID, ip="10.2.2.3")):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), result(ResultStatus.OUTPUT_LIMIT, initiated=True, returncode=0))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "BLOCKED", 20, "OUTCOME_UNKNOWN")
        self.assertIsNone(outcome.verified)
        self.assertTrue(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)

    def test_explicit_connection_failed_marker_is_not_an_authenticated_receipt(self) -> None:
        h = self.prepared_apply()
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection failed\n"))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "FAIL", 30, "VERIFICATION_MISMATCH")
        self.assertEqual(len(h.transport.mutation_calls()), 1)


class OutOfRangeIdentityScopeTests(WorkflowBase):
    def test_api37_out_of_range_identity_reason_is_operation_bounded(self) -> None:
        h = self.make()
        h.transport.always(("shell", "getprop", "ro.build.version.sdk"), ok("37\n"))

        check = h.service.execute(Request("check", "read_only", serial=SERIAL))
        self.assert_outcome(check, "BLOCKED", 20, "UNSUPPORTED_OS")
        self.assertFalse(check.write_dispatched)
        self.assertFalse(check.observed_transition)
        self.assertEqual(check.data, {})

        status = h.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_outcome(status, "BLOCKED", 20, "UNSUPPORTED_OS")
        self.assertIsNone(status.verified)
        self.assertFalse(status.write_dispatched)
        self.assertFalse(status.observed_transition)
        self.assertEqual(status.data, {})
        for key in ("state_commit_failed", "lock_release_failed", "lock_ownership_lost", "transport_calls", "device_read_calls", "write_start_calls"):
            self.assertIn(key, status.observations)
        self.assertNotIn("wifi_enabled", status.observations)

        guide = h.service.execute(Request("google.guide", "read_only", serial=SERIAL))
        self.assert_outcome(guide, "BLOCKED", 20, "UNSUPPORTED_OS")
        self.assertIsNone(guide.verified)
        self.assertFalse(guide.write_dispatched)
        self.assertFalse(guide.observed_transition)
        self.assertEqual(guide.data, {})
        self.assertNotIn("wifi_enabled", guide.observations)

        # Audit the other identity-preflight entry points with the same API37 boundary.
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        other_cases = (
            ("wifi.connect", Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)),
            ("wifi.manual", Request("wifi.manual", "manual_report", serial=SERIAL, security="wpa2", human_report="completed", target_ssid=SSID)),
            ("google.verify", Request("google.verify", "manual_report", serial=SERIAL, human_report="completed")),
        )
        for name, request in other_cases:
            with self.subTest(operation=name):
                outcome = h.service.execute(request)
                self.assert_outcome(outcome, "BLOCKED", 20, "UNSUPPORTED_OS")
                self.assertIsNone(outcome.verified)
                self.assertFalse(outcome.write_dispatched)
                self.assertFalse(outcome.observed_transition)
                self.assertEqual(outcome.data, {})
                self.assertIn("transport_calls", outcome.observations)
                self.assertNotIn("wifi_enabled", outcome.observations)
                self.assertNotIn(SSID, json.dumps(outcome.envelope()))
                self.assertNotIn(SERIAL, json.dumps(outcome.envelope()))

        pending = h.service.intents.arm(canonical_device_key(SERIAL), h.clock.now(), pending_device(h))
        recover = h.service.execute(Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_outcome(recover, "BLOCKED", 20, "UNSUPPORTED_OS")
        self.assertIsNone(recover.verified)
        self.assertFalse(recover.write_dispatched)
        self.assertFalse(recover.observed_transition)
        self.assertEqual(h.service.intents.pending(canonical_device_key(SERIAL))["intent_id"], pending["intent_id"])
        self.assertEqual(h.transport.mutation_calls(), [])


class HumanAndGoogleTests(WorkflowBase):
    def test_wifi_manual_report_matrix_and_zero_probe_reports(self) -> None:
        h = self.make()
        expected = {
            "waiting": ("MANUAL_REQUIRED", 10, "WIFI_HUMAN_INPUT_REQUIRED"),
            "cancelled": ("NOT_RUN", 40, "HUMAN_REPORT_CANCELLED"),
            "abnormal": ("BLOCKED", 20, "STATE_CONFLICT"),
        }
        for report, triple in expected.items():
            before = len(h.transport.calls)
            outcome = h.service.execute(Request("wifi.manual", "manual_report", serial=SERIAL, security="wpa2", human_report=report))
            self.assert_outcome(outcome, *triple)
            self.assertEqual(len(h.transport.calls), before)
            if report == "waiting":
                self.assertEqual(outcome.manual_action, CONTRACT["manual_actions"]["wifi.manual"])

    def test_f09_wrong_password_report_is_only_observed_conflict_not_auth_attribution(self) -> None:
        h = self.make()
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text("lab-other-network", ip="10.4.4.4")))
        outcome = h.service.execute(Request("wifi.manual", "manual_report", serial=SERIAL, security="wpa2", human_report="completed", target_ssid=SSID))
        self.assert_outcome(outcome, "BLOCKED", 20, "STATE_CONFLICT")
        self.assertNotEqual(outcome.reason.value, "AUTH_REJECTED")
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_wifi_manual_completed_pass_only_covers_target_association_and_ip(self) -> None:
        h = self.make()
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="10.4.4.4")))
        outcome = h.service.execute(Request("wifi.manual", "manual_report", serial=SERIAL, security="wpa2", human_report="completed", target_ssid=SSID))
        self.assert_outcome(outcome, "PASS", 0, "WIFI_ASSOCIATION_AND_IP_OBSERVED")
        self.assertEqual(outcome.verified_scope, "ASSOCIATION_AND_USABLE_IP")
        self.assertFalse(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)

    def install_google(self, packages=True, account=b"Accounts: 1\ncom.google: 1\n"):
        h = self.make()
        for package in ("com.google.android.gms", "com.google.android.gsf", "com.android.vending"):
            data = "package:" + package + "\n" if packages else "package:com.example.unrelated\n"
            h.transport.always(("shell", "pm", "list", "packages", package), ok(data))
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="10.8.8.8")))
        if account is not None:
            h.transport.always(("shell", "dumpsys", "account", "--checkin"), ok(account))
        return h

    def test_f17_google_guide_is_static_manual_without_opening_or_credentials(self) -> None:
        h = self.install_google(account=None)
        outcome = h.service.execute(Request("google.guide", "read_only", serial=SERIAL))
        self.assert_outcome(outcome, "MANUAL_REQUIRED", 10, "GOOGLE_HUMAN_GUIDANCE_REQUIRED")
        self.assertEqual(outcome.manual_action, CONTRACT["manual_actions"]["google.guide"])
        self.assertEqual(outcome.data, {})
        self.assertFalse(outcome.write_dispatched)
        forbidden = ("am", "start", "screencap", "input", "uiautomator", "clipboard")
        self.assertTrue(all(not any(token in call for token in forbidden) for call in h.transport.device_calls))

    def test_f17_google_guide_unavailable_branches_have_empty_data(self) -> None:
        self.assertEqual(CONTRACT["operation_data"]["google.guide"], {})
        h_missing = self.install_google(packages=False, account=None)
        missing = h_missing.service.execute(Request("google.guide", "read_only", serial=SERIAL))
        self.assert_outcome(missing, "BLOCKED", 20, "GMS_UNAVAILABLE")
        self.assertEqual(missing.data, {})
        h_network = self.install_google(account=None)
        h_network.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(enabled=False)))
        offline = h_network.service.execute(Request("google.guide", "read_only", serial=SERIAL))
        self.assert_outcome(offline, "BLOCKED", 20, "NETWORK_UNAVAILABLE")
        self.assertEqual(offline.data, {})

    def test_f17_google_verify_reports_risk_cancel_wait_wrong_do_zero_probe(self) -> None:
        h = self.make()
        cases = {
            "waiting": ("MANUAL_REQUIRED", 10, "GOOGLE_HUMAN_REPORT_WAITING"),
            "cancelled": ("NOT_RUN", 40, "HUMAN_REPORT_CANCELLED"),
            "risk_control": ("BLOCKED", 20, "GOOGLE_RISK_CONTROL"),
            "wrong_account": ("FAIL", 30, "WRONG_ACCOUNT"),
        }
        for report, triple in cases.items():
            outcome = h.service.execute(Request("google.verify", "manual_report", serial=SERIAL, human_report=report))
            self.assert_outcome(outcome, *triple)
        self.assertEqual(h.transport.calls, [])

    def test_f17_google_completed_is_fresh_presence_only_and_uses_only_checkin(self) -> None:
        raw = b"Accounts: 3\ncom.google: 1\ncom.example.other_person: 2\n"
        h = self.install_google(account=raw)
        outcome = h.service.execute(Request("google.verify", "manual_report", serial=SERIAL, human_report="completed"))
        self.assert_outcome(outcome, "PASS", 0, "GOOGLE_ACCOUNT_OBSERVED")
        self.assertEqual(outcome.verified_scope, "ACCOUNT_PRESENCE_ONLY")
        self.assertEqual(outcome.observations["google_type_count"], 1)
        self.assertFalse(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)
        account_calls = [call for call in h.transport.device_calls if "account" in call]
        self.assertEqual(len(account_calls), 1)
        self.assertEqual(account_calls[0][-2:], ("account", "--checkin"))
        self.assertNotIn("other_person", json.dumps(outcome.envelope()))
        self.assertNotIn("added", json.dumps(outcome.envelope()).lower())

    def test_f17_google_verify_missing_package_and_no_account_type_are_blocked_or_fail(self) -> None:
        h = self.install_google(packages=False, account=None)
        outcome = h.service.execute(Request("google.verify", "manual_report", serial=SERIAL, human_report="completed"))
        self.assert_outcome(outcome, "BLOCKED", 20, "GMS_UNAVAILABLE")
        h2 = self.install_google(account=b"Accounts: 1\ncom.example.other: 1\n")
        second = h2.service.execute(Request("google.verify", "manual_report", serial=SERIAL, human_report="completed"))
        self.assert_outcome(second, "FAIL", 30, "ACCOUNT_NOT_OBSERVED")

    def test_f17_unavailable_account_dump_is_blocked_not_success(self) -> None:
        h = self.install_google(account=None)
        h.transport.always(("shell", "dumpsys", "account", "--checkin"), result(ResultStatus.OUTPUT_LIMIT, initiated=True, returncode=0))
        outcome = h.service.execute(Request("google.verify", "manual_report", serial=SERIAL, human_report="completed"))
        self.assert_outcome(outcome, "BLOCKED", 20, "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(outcome.verified)


if __name__ == "__main__":
    unittest.main()
