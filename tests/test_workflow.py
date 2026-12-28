from __future__ import annotations

import json
import unittest
from pathlib import Path

from adbflow.contracts import CONTRACT, Request, exit_code, reason_allowed, reason_state
from adbflow.transport import ResultStatus

from tests.helpers import (
    OTHER_SERIAL, SERIAL, SSID, conflict_responses, make_harness, ok, result, wifi_status_text,
)
from tests.validators import validate_envelope, validate_outcome


class WorkflowBase(unittest.TestCase):
    def make(self, **kwargs):
        harness = make_harness(**kwargs)
        self.addCleanup(harness.close)
        return harness

    def assert_outcome(self, outcome, state: str, code: int, reason: str) -> None:
        envelope = outcome.envelope()
        validate_outcome(outcome, envelope)
        self.assertEqual(envelope["state"], state)
        self.assertEqual(exit_code(outcome.reason), code)
        self.assertEqual(envelope["reason_code"], reason)
        self.assertEqual(envelope["ok"], state == "PASS")
        self.assertEqual(reason_state(outcome.reason).value, state)
        self.assertTrue(reason_allowed(outcome.operation, reason))
        if state in ("BLOCKED", "FAIL"):
            self.assertEqual(envelope["error"]["code"], reason)
            self.assertEqual(envelope["error"]["sanitized_message"], CONTRACT["reason_definitions"][reason]["message"])
        else:
            self.assertIsNone(envelope["error"])


class ConnectStateMachineTests(WorkflowBase):
    def test_f01_open_apply_closes_loop_with_verified_transition(self) -> None:
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        for text in (wifi_status_text(), wifi_status_text(), wifi_status_text(SSID, ip="10.2.3.4"), wifi_status_text(SSID, ip="10.2.3.4")):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
        req = Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
        outcome = h.service.execute(req)
        self.assert_outcome(outcome, "PASS", 0, "WIFI_ASSOCIATION_AND_IP_OBSERVED")
        env = outcome.envelope()
        self.assertTrue(env["write_dispatched"])
        self.assertTrue(env["observed_transition"])
        self.assertTrue(env["verified"])
        self.assertEqual(env["verified_scope"], "ASSOCIATION_AND_USABLE_IP")
        self.assertEqual(len(h.transport.mutation_calls()), 1)
        self.assertIn(SSID, h.transport.mutation_calls()[-1][-2])
        self.assertNotIn(SSID, json.dumps(env))
        self.assertNotIn("10.2.3.4", json.dumps(env))
        self.assertEqual(h.transport.mutation_calls()[-1][0:2], ("-s", SERIAL))
        self.assertEqual(h.service.intents.list_safe(), [])
        all_calls_with_ssid = [call for call in h.transport.device_calls if SSID in call]
        self.assertEqual(all_calls_with_ssid, h.transport.mutation_calls())
        self.assertEqual(len(all_calls_with_ssid), 1)
        for path in Path(h.temp.name).rglob("*"):
            if path.is_file():
                self.assertNotIn(SSID, path.read_bytes().decode("latin-1"))

    def test_f02_exit_zero_and_initiated_text_are_not_success_by_themselves(self) -> None:
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "FAIL", 30, "VERIFICATION_MISMATCH")
        self.assertTrue(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)
        self.assertEqual(len(h.transport.mutation_calls()), 1)

    def test_f03_already_satisfied_is_idempotent_noop(self) -> None:
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="10.2.3.4")))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "PASS", 0, "ALREADY_SATISFIED")
        self.assertFalse(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)
        self.assertEqual(h.transport.mutation_calls(), [])
        self.assertEqual(h.service.intents.list_safe(), [])

    def test_f01_wpa2_wpa3_auto_apply_never_accepts_secret_or_dispatches(self) -> None:
        for security in ("wpa2", "wpa3"):
            with self.subTest(security=security):
                h = self.make()
                outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security=security))
                self.assert_outcome(outcome, "BLOCKED", 20, "CREDENTIAL_CHANNEL_UNAVAILABLE")
                self.assertEqual(outcome.manual_action, CONTRACT["manual_actions"]["wifi.connect"])
                self.assertFalse(outcome.write_dispatched)
                self.assertEqual(h.transport.calls, [])
                h.close()

    def test_f04_permission_denial_is_blocked_not_success(self) -> None:
        h = self.make()
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.on(("shell", "cmd", "wifi", "status"), result(ResultStatus.EXITED, initiated=True, returncode=1, permission=True, stdout=b"Permission Denial: requires android.permission.NETWORK_SETTINGS"))
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "BLOCKED", 20, "PERMISSION_DENIED")
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_f05_unauthorized_observer_has_zero_target_calls(self) -> None:
        h = self.make(register_serial=SERIAL)
        outcome = h.service.execute(Request("check", "read_only", serial=OTHER_SERIAL))
        self.assert_outcome(outcome, "BLOCKED", 20, "DEVICE_UNAUTHORIZED")
        self.assertEqual(h.transport.calls, [])

    def test_f05_offline_target_is_blocked_disconnected(self) -> None:
        h = self.make()
        h.transport.always("get-state", ok("offline\n"))
        outcome = h.service.execute(Request("check", "read_only", serial=SERIAL))
        self.assert_outcome(outcome, "BLOCKED", 20, "TRANSPORT_DISCONNECTED")

    def test_f16_dry_run_is_zero_calls_zero_lock_zero_state(self) -> None:
        h = self.make()
        before = sorted(str(p.relative_to(h.temp.name)) for p in Path(h.temp.name).rglob("*"))
        rc, env, stdout, stderr = h.cli(["wifi", "connect", "--serial", SERIAL, "--security", "open"])
        after = sorted(str(p.relative_to(h.temp.name)) for p in Path(h.temp.name).rglob("*"))
        self.assertEqual(rc, 40)
        self.assertEqual(env["reason_code"], "PLAN_ONLY")
        self.assertEqual(env["state"], "NOT_RUN")
        self.assertFalse(env["write_dispatched"])
        self.assertEqual(h.transport.calls, [])
        self.assertEqual(before, after)
        self.assertEqual(stderr, "")
        self.assertNotIn(SSID, stdout)

    def test_authorization_expiry_after_precheck_is_not_run_before_dispatch(self) -> None:
        h = self.make()
        h.store.register(serial=SERIAL, alias="lab-a", ttl_minutes=1, purpose="phase1-acceptance", actions=["check", "wifi_open_apply"], observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"}, now=h.clock.now())
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        conflict_responses(h.transport)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.clock.on_sleep = lambda _seconds: h.clock.advance(90)
        outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_outcome(outcome, "NOT_RUN", 40, "AUTHORIZATION_EXPIRED_BEFORE_WRITE")
        self.assertFalse(outcome.write_dispatched)
        self.assertEqual(h.transport.mutation_calls(), [])
        self.assertEqual(h.service.intents.list_safe(), [])

    def test_disabled_airplane_other_vpn_proxy_portal_are_blocked_without_write(self) -> None:
        cases = [
            ({"enabled": False}, "WIFI_DISABLED"),
            ({"airplane": "1"}, "STATE_CONFLICT"),
            ({"connectivity": "NetworkAgentInfo transports: VPN\nVPN transport: ACTIVE\nCaptive portal: CLEAR\n"}, "STATE_CONFLICT"),
            ({"proxy": "10.0.0.8:8080"}, "STATE_CONFLICT"),
            ({"connectivity": "NetworkAgentInfo transports: WIFI\nVPN transport: CLEAR\nCAPTIVE_PORTAL: SUSPECTED\n"}, "STATE_CONFLICT"),
            ({"other": True}, "STATE_CONFLICT"),
        ]
        for case, expected in cases:
            with self.subTest(case=case):
                h = self.make()
                h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
                conflict_responses(h.transport, airplane=case.get("airplane", "0"), proxy=case.get("proxy", "null"), connectivity=case.get("connectivity", "NetworkAgentInfo transports: WIFI\nVPN transport: CLEAR\nCaptive portal: CLEAR\n"))
                text = wifi_status_text(enabled=False) if case.get("enabled") is False else wifi_status_text("lab-other-network", ip="10.9.9.9") if case.get("other") else wifi_status_text()
                h.transport.always(("shell", "cmd", "wifi", "status"), ok(text))
                outcome = h.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assertEqual(reason_state(outcome.reason).value, "BLOCKED")
                self.assertEqual(outcome.reason.value, expected)
                self.assertEqual(h.transport.mutation_calls(), [])
                h.close()


if __name__ == "__main__":
    unittest.main()
