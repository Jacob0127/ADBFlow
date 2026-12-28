from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from adbflow.auth import AuthorizationStore
from adbflow.certified import CertifiedMatrix
from adbflow.clock import CancelToken, SystemClock
from adbflow.contracts import Request, exit_code, reason_state
from adbflow.parsers import (
    ObservationTruth,
    WifiObservationKind,
    WifiObservationSubtype,
    WifiSnapshot,
    parse_connectivity_conflicts,
    parse_package_presence,
    parse_proxy_setting,
    parse_wifi_status,
)
from adbflow.redaction import canonical_device_key
from adbflow.state import SecureStateRoot
from adbflow.transport import ResultStatus, SubprocessAdbTransport
from adbflow.workflow import AdbFlowService

from tests.helpers import SERIAL, SSID, conflict_responses, make_harness, ok, result, wifi_status_text
from tests.validators import validate_envelope


FAKE_ADB = Path(__file__).with_name("fake_adb.py")


def status_with_route() -> str:
    return (
        "Wifi is enabled\n"
        f'WifiInfo: SSID: "{SSID}", BSSID: 02:00:00:00:00:01, IP: /0.0.0.0, '
        "Route:/192.0.2.10, Supplicant state: COMPLETED\n"
    )


def mixed_saved_current_status() -> str:
    return (
        "Wifi is enabled\n"
        f'SavedNetwork: SSID: "{SSID}", security: OPEN\n'
        "WifiInfo: SSID: <unknown ssid>, IP: /0.0.0.0, Route:/192.0.2.10, Supplicant state: COMPLETED\n"
    )


def status_with_current_ip(ip: str) -> str:
    return (
        "Wifi is enabled\n"
        f'WifiInfo: SSID: "{SSID}", IP: /{ip}, Supplicant state: COMPLETED\n'
    )


def pending_id(harness) -> str | None:
    pending = harness.service.intents.list_safe()
    return pending[0]["intent_id"] if pending else None


def quoted_field_injection_cases() -> tuple[tuple[str, str], ...]:
    spoof_target = f"{SSID}, Supplicant state: COMPLETED, IP: /192.0.2.10"
    fake_ip_target = "IP:192.0.2.10, harmless"
    fake_state_target = "X,Supplicant state:COMPLETED"
    return (
        (
            fake_ip_target,
            f'Wifi is enabled\nWifiInfo: SSID: "{fake_ip_target}", Supplicant state: COMPLETED\n',
        ),
        (
            fake_state_target,
            f'Wifi is enabled\nWifiInfo: SSID: "{fake_state_target}", IP: /192.0.2.10\n',
        ),
        (
            spoof_target,
            f'Wifi is enabled\nWifiInfo: SSID: "{spoof_target}"\n',
        ),
        (
            SSID,
            f'Wifi is enabled\nWifiInfo: SSID: "{SSID}", Note: "IP: /192.0.2.10, Supplicant state: COMPLETED, harmless"\n',
        ),
        (
            SSID,
            f'Wifi is enabled\nWifiInfo: SSID: "{SSID}", Gateway: "IP: /192.0.2.10, Supplicant state: COMPLETED"\n',
        ),
        (
            SSID,
            f'Wifi is enabled\nWifiInfo: SSID: "{SSID}", BSSID: "02:00:00:00:00:01, Supplicant state: COMPLETED, IP: /192.0.2.10, harmless"\n',
        ),
        (
            SSID,
            'Wifi is enabled\nWifiInfo: SSID: "lab-open-network\\", Supplicant state: COMPLETED, IP: /192.0.2.10, harmless"\n',
        ),
    )


def invalid_address_cases() -> tuple[tuple[str, str], ...]:
    prefix = f'Wifi is enabled\nWifiInfo: SSID: "{SSID}", '
    return (
        ("ip_percent_scope", prefix + "IP: /192.0.2.10%wlan0, Supplicant state: COMPLETED\n"),
        ("ip_trailing_percent", prefix + "IP: /192.0.2.10%, Supplicant state: COMPLETED\n"),
        ("ip_cidr_percent", prefix + "IP: /192.0.2.10/24%wlan0, Supplicant state: COMPLETED\n"),
        ("ip_trailing_garbage", prefix + "IP: /192.0.2.10 garbage, Supplicant state: COMPLETED\n"),
        ("ip_truncated", prefix + "IP: /192.0.2., Supplicant state: COMPLETED\n"),
        ("ip_quoted_garbage", prefix + 'IP: "/192.0.2.10, trailing", Supplicant state: COMPLETED\n'),
        ("route_percent_scope", prefix + "IP: /192.0.2.10, Route: /192.0.2.10%wlan0, Supplicant state: COMPLETED\n"),
        ("route_trailing_percent", prefix + "IP: /192.0.2.10, Routes: /192.0.2.10%, Supplicant state: COMPLETED\n"),
        ("route_trailing_garbage", prefix + "IP: /192.0.2.10, RouteInfo: /192.0.2.10 garbage, Supplicant state: COMPLETED\n"),
        ("route_truncated", prefix + "IP: /192.0.2.10, Route: /192.0.2., Supplicant state: COMPLETED\n"),
        ("route_quoted_garbage", prefix + 'IP: /192.0.2.10, Route: "/192.0.2.10, trailing", Supplicant state: COMPLETED\n'),
    )


def security_guard_cases() -> tuple[tuple[str, str, str], ...]:
    quoted = quoted_field_injection_cases()
    addresses = dict(invalid_address_cases())
    return (
        ("fake_ip_inside_ssid", quoted[0][0], quoted[0][1]),
        ("fake_state_inside_ssid", quoted[1][0], quoted[1][1]),
        ("ip_trailing_percent", SSID, addresses["ip_trailing_percent"]),
        ("route_trailing_percent", SSID, addresses["route_trailing_percent"]),
        ("ip_trailing_garbage", SSID, addresses["ip_trailing_garbage"]),
        ("route_trailing_garbage", SSID, addresses["route_trailing_garbage"]),
    )


class ObservationTruthParserTests(unittest.TestCase):
    def test_truth_adapter_is_explicit_and_unknown_has_no_boolean_default(self) -> None:
        self.assertIs(ObservationTruth.POSITIVE.to_optional_bool(), True)
        self.assertIs(ObservationTruth.TRUSTED_NEGATIVE.to_optional_bool(), False)
        self.assertIsNone(ObservationTruth.UNKNOWN.to_optional_bool())
        self.assertIs(ObservationTruth.from_optional_bool(True), ObservationTruth.POSITIVE)
        self.assertIs(ObservationTruth.from_optional_bool(False), ObservationTruth.TRUSTED_NEGATIVE)
        self.assertIs(ObservationTruth.from_optional_bool(None), ObservationTruth.UNKNOWN)
        with self.assertRaises(TypeError):
            bool(ObservationTruth.UNKNOWN)

    def test_ip_must_come_from_current_usable_wifiinfo_field(self) -> None:
        valid = parse_wifi_status(status_with_current_ip("192.0.2.10").encode("utf-8"), SSID)
        self.assertIsNotNone(valid)
        self.assertIs(valid.observation_kind, WifiObservationKind.TARGET_POSITIVE)
        self.assertIs(valid.has_usable_ip, ObservationTruth.POSITIVE)
        for address in ("0.0.0.0", "255.255.255.0", "255.255.255.255", "127.0.0.1", "169.254.2.3", "224.0.0.1", "240.0.0.1"):
            with self.subTest(address=address):
                parsed = parse_wifi_status(status_with_current_ip(address).encode("utf-8"), SSID)
                self.assertIsNotNone(parsed)
                self.assertIsNot(parsed.has_usable_ip, ObservationTruth.POSITIVE)
                if address != "0.0.0.0":
                    self.assertIs(parsed.observation_kind, WifiObservationKind.UNKNOWN)
        routed = parse_wifi_status(status_with_route().encode("utf-8"), SSID)
        self.assertIsNotNone(routed)
        self.assertIs(routed.observation_kind, WifiObservationKind.UNKNOWN)
        self.assertIs(routed.has_usable_ip, ObservationTruth.UNKNOWN)
        historical = (
            "Wifi is enabled\n"
            f'WifiInfo: SSID: "{SSID}", IP: /0.0.0.0, Supplicant state: COMPLETED, LastIp: /192.0.2.10\n'
        )
        parsed = parse_wifi_status(historical.encode("utf-8"), SSID)
        self.assertIsNot(parsed.observation_kind, WifiObservationKind.TARGET_POSITIVE)
        self.assertIs(parsed.has_usable_ip, ObservationTruth.TRUSTED_NEGATIVE)

    def test_ssid_is_bound_to_one_current_wifiinfo_record(self) -> None:
        saved = (
            "Wifi is enabled\n"
            f'SavedNetwork: SSID: "{SSID}", security: OPEN\n'
            'WifiInfo: SSID: "other-network", IP: /192.0.2.20, Supplicant state: COMPLETED\n'
        )
        parsed = parse_wifi_status(saved.encode("utf-8"), SSID)
        self.assertIs(parsed.associated_target, ObservationTruth.TRUSTED_NEGATIVE)
        self.assertIs(parsed.other_network_associated, ObservationTruth.POSITIVE)
        self.assertIs(parsed.observation_kind, WifiObservationKind.CONFLICT)
        mixed = parse_wifi_status(mixed_saved_current_status().encode("utf-8"), SSID)
        self.assertIs(mixed.observation_kind, WifiObservationKind.UNKNOWN)
        conflicting = (
            "Wifi is enabled\n"
            f'WifiInfo: SSID: "{SSID}", IP: /192.0.2.10, Supplicant state: COMPLETED\n'
            f'WifiInfo: SSID: "other-network", IP: /192.0.2.20, Supplicant state: COMPLETED\n'
        )
        self.assertIs(parse_wifi_status(conflicting.encode("utf-8"), SSID).observation_kind, WifiObservationKind.UNKNOWN)
        unknown_only = parse_wifi_status(b"Wifi is enabled\n", SSID)
        self.assertIs(unknown_only.observation_kind, WifiObservationKind.UNKNOWN)
        self.assertIsNone(unknown_only.associated_target.to_optional_bool())
        self.assertNotIn(SSID, repr(valid := parse_wifi_status(status_with_current_ip("192.0.2.10").encode("utf-8"), SSID)))
        self.assertNotIn("192.0.2.10", repr(valid))

    def test_route_field_is_fully_consumed_and_unique_address_must_match(self) -> None:
        def with_route(field: str) -> WifiSnapshot | None:
            raw = (
                "Wifi is enabled\n"
                f'WifiInfo: SSID: "{SSID}", IP: /192.0.2.10, {field}, Supplicant state: COMPLETED\n'
            )
            return parse_wifi_status(raw.encode("utf-8"), SSID)

        for label in ("Route", "Routes", "RouteInfo"):
            parsed = with_route(f"{label}:/192.0.2.10")
            self.assertIs(parsed.observation_kind, WifiObservationKind.TARGET_POSITIVE)
        invalid_routes = (
            "Route:/192.0.2.10,/192.0.2.10",
            "Route:/192.0.2.10;/192.0.2.10",
            "Route:/192.0.2.10, /192.0.2.11",
            "Route:/192.0.2.10, Route:/192.0.2.10",
            "Routes:/192.0.2.10, Routes:/192.0.2.10",
            "RouteInfo:/192.0.2.10, RouteInfo:/192.0.2.10",
            "RouteInfo:/192.0.2.10, Route:/192.0.2.10",
            "RouteInfo:/192.0.2.10, NextHop:/192.0.2.10",
            "Route:/192.0.2.10 trailing",
        )
        for field in invalid_routes:
            with self.subTest(route=field):
                parsed = with_route(field)
                self.assertIs(parsed.observation_kind, WifiObservationKind.UNKNOWN)
                self.assertIs(parsed.has_usable_ip, ObservationTruth.UNKNOWN)
                self.assertIs(parsed.associated_target, ObservationTruth.UNKNOWN)

    def test_ssid_escapes_and_nonstandard_quotes_are_unknown_while_unicode_is_exact(self) -> None:
        unicode_target = "实验室—café—“灯”"
        unicode_status = (
            "Wifi is enabled\n"
            f'WifiInfo: SSID: "{unicode_target}", IP: /192.0.2.30, Supplicant state: COMPLETED\n'
        )
        exact = parse_wifi_status(unicode_status.encode("utf-8"), unicode_target)
        self.assertIs(exact.observation_kind, WifiObservationKind.TARGET_POSITIVE)
        self.assertIs(exact.associated_target, ObservationTruth.POSITIVE)

        case_target = "Café"
        case_status = (
            "Wifi is enabled\n"
            'WifiInfo: SSID: "café", IP: /192.0.2.30, Supplicant state: COMPLETED\n'
        )
        not_casefolded = parse_wifi_status(case_status.encode("utf-8"), case_target)
        self.assertIs(not_casefolded.observation_kind, WifiObservationKind.CONFLICT)
        self.assertIs(not_casefolded.observation_subtype, WifiObservationSubtype.OTHER_NETWORK_ASSOCIATED)

        decomposed_target = "café"
        decomposed_status = (
            "Wifi is enabled\n"
            'WifiInfo: SSID: "cafe\u0301", IP: /192.0.2.30, Supplicant state: COMPLETED\n'
        )
        not_normalized = parse_wifi_status(decomposed_status.encode("utf-8"), decomposed_target)
        self.assertIs(not_normalized.observation_kind, WifiObservationKind.CONFLICT)

        malformed_ssids = (
            'SSID: "lab-open-network\\057"',
            'SSID: "\\u006c\\u0061\\u0062"',
            "SSID: 'lab-open-network'",
            "SSID: “lab-open-network”",
            "SSID: 「lab-open-network」",
            "SSID: \"lab-open-network",
            "SSID: lab-open-network\"",
            "SSID: 'lab-open-network\"",
        )
        for representation in malformed_ssids:
            with self.subTest(ssid=representation):
                raw = (
                    "Wifi is enabled\n"
                    f"WifiInfo: {representation}, IP: /192.0.2.30, Supplicant state: COMPLETED\n"
                )
                parsed = parse_wifi_status(raw.encode("utf-8"), SSID)
                self.assertIs(parsed.observation_kind, WifiObservationKind.UNKNOWN)
                self.assertIs(parsed.current_ssid_known, ObservationTruth.UNKNOWN)

    def test_quoted_and_escaped_text_is_never_tokenized_as_wifi_fields(self) -> None:
        for index, (target, raw) in enumerate(quoted_field_injection_cases()):
            with self.subTest(case=index):
                parsed = parse_wifi_status(raw.encode("utf-8"), target)
                self.assertIs(parsed.observation_kind, WifiObservationKind.UNKNOWN)
                self.assertIs(parsed.associated_target, ObservationTruth.UNKNOWN)
                self.assertIs(parsed.has_usable_ip, ObservationTruth.UNKNOWN)
                self.assertIsNot(parsed.associated_target, ObservationTruth.POSITIVE)

    def test_ip_and_route_tokens_reject_percent_trailing_garbage_and_truncation(self) -> None:
        for name, raw in invalid_address_cases():
            with self.subTest(case=name):
                parsed = parse_wifi_status(raw.encode("utf-8"), SSID)
                self.assertIs(parsed.observation_kind, WifiObservationKind.UNKNOWN)
                self.assertIs(parsed.has_usable_ip, ObservationTruth.UNKNOWN)
                self.assertIs(parsed.associated_target, ObservationTruth.UNKNOWN)

    def test_dependency_parsers_preserve_unknown_and_recognized_conflicts(self) -> None:
        clear = parse_connectivity_conflicts(b"NetworkAgentInfo transports: WIFI\n")
        self.assertIs(clear.vpn_active, ObservationTruth.TRUSTED_NEGATIVE)
        self.assertIs(clear.portal_suspected, ObservationTruth.TRUSTED_NEGATIVE)
        vpn = parse_connectivity_conflicts(b"NetworkAgentInfo transports: VPN\n")
        self.assertIs(vpn.vpn_active, ObservationTruth.POSITIVE)
        opaque = parse_connectivity_conflicts(b"VendorNetworkAgentInfo state=opaque\n")
        self.assertIs(opaque.vpn_active, ObservationTruth.UNKNOWN)
        self.assertIs(opaque.portal_suspected, ObservationTruth.UNKNOWN)
        malformed = parse_connectivity_conflicts(b"NetworkAgentInfo transports:\n")
        self.assertIs(malformed.vpn_active, ObservationTruth.UNKNOWN)
        portal = parse_connectivity_conflicts(b"CAPTIVE_PORTAL network\n")
        self.assertIs(portal.portal_suspected, ObservationTruth.POSITIVE)
        self.assertIs(portal.vpn_active, ObservationTruth.UNKNOWN)
        self.assertIs(parse_proxy_setting(b"null\n"), ObservationTruth.TRUSTED_NEGATIVE)
        self.assertIs(parse_proxy_setting(b"10.0.0.8:8080\n"), ObservationTruth.POSITIVE)
        self.assertIs(parse_proxy_setting(b""), ObservationTruth.UNKNOWN)
        self.assertIs(parse_proxy_setting(b"service unavailable\n"), ObservationTruth.UNKNOWN)

    def test_package_list_requires_nonempty_complete_auditable_evidence(self) -> None:
        for raw in (b"", b" \t\n", b"package:com.google.android.gms", b"package:com.google.android.gms\npackage:", b"service unavailable\n"):
            with self.subTest(raw=raw):
                self.assertIsNone(parse_package_presence(raw))
        self.assertEqual(parse_package_presence(b"package:com.example.other\n"), set())
        self.assertEqual(
            parse_package_presence(b"package:com.google.android.gms\npackage:com.example.other\npackage:com.android.vending\n"),
            {"com.google.android.gms", "com.android.vending"},
        )


class ObservationTruthWorkflowTests(unittest.TestCase):
    def make(self):
        harness = make_harness()
        self.addCleanup(harness.close)
        return harness

    def prepare_apply(self):
        return self.prepare_apply_target(SSID)

    def prepare_apply_target(self, target: str):
        harness = self.make()
        harness.store.approve_open(SERIAL, target, "bl01-approval", harness.clock.now())
        conflict_responses(harness.transport)
        return harness

    def assert_zero_write_block(self, harness, outcome, reason: str, *, verified: bool | None) -> None:
        envelope = outcome.envelope()
        validate_envelope(envelope)
        self.assertEqual(envelope["state"], "BLOCKED")
        self.assertEqual(exit_code(outcome.reason), 20)
        self.assertEqual(envelope["reason_code"], reason)
        self.assertEqual(reason_state(outcome.reason).value, "BLOCKED")
        self.assertIs(envelope["verified"], verified)
        self.assertFalse(envelope["write_dispatched"])
        self.assertFalse(envelope["observed_transition"])
        self.assertEqual(harness.transport.mutation_calls(), [])
        self.assertEqual(harness.service.intents.list_safe(), [])
        self.assertEqual(list(harness.root.directory("intent-history").glob("*.json")), [])

    def test_cr_b1_01_unknown_only_status_never_passes_or_writes(self) -> None:
        harness = self.prepare_apply()
        harness.transport.on(("shell", "cmd", "wifi", "status"), ok("Wifi is enabled\n"))
        harness.transport.on(("shell", "cmd", "wifi", "status"), ok("Wifi is enabled\n"))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
        apply = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(harness, apply, "OBSERVATION_UNAVAILABLE", verified=None)
        read = self.make()
        read.transport.always(("shell", "cmd", "wifi", "status"), ok("Wifi is enabled\n"))
        status = read.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_zero_write_block(read, status, "OBSERVATION_UNAVAILABLE", verified=None)

    def test_cr_b1_02_sample_drift_never_passes_or_writes(self) -> None:
        harness = self.prepare_apply()
        for text in ("Wifi is enabled\n", wifi_status_text(SSID, ip="192.0.2.10")):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
        apply = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(harness, apply, "OBSERVATION_UNAVAILABLE", verified=None)
        read = self.make()
        read.transport.on(("shell", "cmd", "wifi", "status"), ok("Wifi is enabled\n"))
        read.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="192.0.2.10")))
        status = read.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_zero_write_block(read, status, "OBSERVATION_UNAVAILABLE", verified=None)

    def test_cr_p0_02_route_ip_is_not_usable_or_already(self) -> None:
        harness = self.make()
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(status_with_route()))
        status = harness.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_zero_write_block(harness, status, "OBSERVATION_UNAVAILABLE", verified=None)
        apply_harness = self.prepare_apply()
        apply_harness.transport.always(("shell", "cmd", "wifi", "status"), ok(status_with_route()))
        apply = apply_harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(apply_harness, apply, "OBSERVATION_UNAVAILABLE", verified=None)

    def test_cr_p0_02_route_after_initiated_retains_unknown_pending(self) -> None:
        harness = self.prepare_apply()
        for text in (wifi_status_text(None), wifi_status_text(None), status_with_route(), status_with_route()):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        original: dict[str, str | None] = {}
        def mutate(_serial, _args, _cancel):
            original["id"] = pending_id(harness)
            return ok("Connection initiated\n")
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), mutate)
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        envelope = outcome.envelope()
        validate_envelope(envelope)
        self.assertEqual((envelope["state"], envelope["reason_code"], exit_code(outcome.reason)), ("BLOCKED", "OUTCOME_UNKNOWN", 20))
        self.assertTrue(envelope["write_dispatched"])
        self.assertFalse(envelope["observed_transition"])
        self.assertIsNone(envelope["verified"])
        self.assertEqual(pending_id(harness), original["id"])
        self.assertEqual(len(harness.transport.mutation_calls()), 1)
        self.assertEqual(list(harness.root.directory("intent-history").glob("*.json")), [])

    def test_cr_m5_01_saved_target_and_route_cannot_be_stitched(self) -> None:
        harness = self.make()
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(mixed_saved_current_status()))
        status = harness.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
        self.assert_zero_write_block(harness, status, "OBSERVATION_UNAVAILABLE", verified=None)
        apply_harness = self.prepare_apply()
        apply_harness.transport.always(("shell", "cmd", "wifi", "status"), ok(mixed_saved_current_status()))
        apply = apply_harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(apply_harness, apply, "OBSERVATION_UNAVAILABLE", verified=None)

    def test_cr_m5_02_mixed_unknown_after_initiated_is_unknown(self) -> None:
        harness = self.prepare_apply()
        for text in (wifi_status_text(None), wifi_status_text(None), mixed_saved_current_status(), mixed_saved_current_status()):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        original: dict[str, str | None] = {}
        def mutate(_serial, _args, _cancel):
            original["id"] = pending_id(harness)
            return ok("Connection initiated\n")
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), mutate)
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assertEqual(outcome.reason.value, "OUTCOME_UNKNOWN")
        self.assertIsNone(outcome.verified)
        self.assertTrue(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)
        self.assertEqual(pending_id(harness), original["id"])
        self.assertEqual(len(harness.transport.mutation_calls()), 1)

    def test_cr_p0_03_unknown_connectivity_and_clear_references(self) -> None:
        harness = self.prepare_apply()
        conflict_responses(harness.transport, connectivity="VendorNetworkAgentInfo state=opaque\n")
        for text in (wifi_status_text(None), wifi_status_text(None), wifi_status_text(SSID, ip="192.0.2.10"), wifi_status_text(SSID, ip="192.0.2.10")):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(harness, outcome, "OBSERVATION_UNAVAILABLE", verified=None)
        control = self.prepare_apply()
        conflict_responses(control.transport, connectivity="NetworkAgentInfo transports: VPN\n")
        control.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(None)))
        recognized = control.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(control, recognized, "STATE_CONFLICT", verified=False)
        self.assertIs(recognized.observations["vpn_active"], True)

    def test_cr_m4_01_proxy_service_stderr_without_stdout_is_unknown(self) -> None:
        harness = self.prepare_apply()
        harness.transport.always(("shell", "settings", "get", "global", "http_proxy"), result(ResultStatus.EXITED, initiated=True, returncode=0, stdout=b"", stderr=True))
        for text in (wifi_status_text(None), wifi_status_text(None), wifi_status_text(SSID, ip="192.0.2.10"), wifi_status_text(SSID, ip="192.0.2.10")):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(harness, outcome, "OBSERVATION_UNAVAILABLE", verified=None)

    def test_cr_m4_02_google_untrusted_package_lists_are_not_missing_packages(self) -> None:
        cases = (
            ("empty", ok("")),
            ("whitespace", ok(" \t\n")),
            ("missing_line_end", ok("package:com.google.android.gms")),
            ("truncated_line", ok("package:com.google.android.gms\npackage:")),
            ("abnormal_stderr", result(ResultStatus.EXITED, initiated=True, returncode=0, stdout=b"package:com.google.android.gms\n", stderr=True)),
        )
        for operation, mode in (("google.guide", "read_only"), ("google.verify", "manual_report")):
            for name, response in cases:
                with self.subTest(operation=operation, case=name):
                    harness = self.make()
                    harness.transport.always(("shell", "pm", "list", "packages"), response)
                    kwargs = {"human_report": "completed"} if operation == "google.verify" else {}
                    outcome = harness.service.execute(Request(operation, mode, serial=SERIAL, **kwargs))
                    self.assert_zero_write_block(harness, outcome, "OBSERVATION_UNAVAILABLE", verified=None)
                    package_calls = [call for call in harness.transport.device_calls if "packages" in call]
                    self.assertEqual(len(package_calls), 1)
                    self.assertFalse(any("account" in call or call[-1] == "status" for call in harness.transport.device_calls))
                    self.assertEqual(outcome.data, {})
                    self.assertEqual(outcome.observations, {})

    def test_complete_nonempty_package_list_is_trusted_negative_evidence(self) -> None:
        for operation, mode in (("google.guide", "read_only"), ("google.verify", "manual_report")):
            with self.subTest(operation=operation):
                harness = self.make()
                harness.transport.always(("shell", "pm", "list", "packages"), ok("package:com.example.other\npackage:com.example.another\n"))
                kwargs = {"human_report": "completed"} if operation == "google.verify" else {}
                outcome = harness.service.execute(Request(operation, mode, serial=SERIAL, **kwargs))
                envelope = outcome.envelope()
                validate_envelope(envelope)
                self.assertEqual((envelope["state"], outcome.reason.value, envelope["verified"]), ("BLOCKED", "GMS_UNAVAILABLE", False))
                self.assertFalse(outcome.write_dispatched)
                self.assertEqual(harness.transport.mutation_calls(), [])
                if operation == "google.guide":
                    self.assertEqual(outcome.observations, {"gms_present": False, "gsf_present": False, "vending_present": False})
                else:
                    self.assertEqual(set(outcome.data), {"packages"})
                    self.assertTrue(all(item["present"] is False for item in outcome.data["packages"].values()))

    def test_safe_noop_requires_two_fresh_complete_positives(self) -> None:
        harness = self.prepare_apply()
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="192.0.2.10")))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assertEqual((outcome.envelope()["state"], outcome.reason.value), ("PASS", "ALREADY_SATISFIED"))
        self.assertIs(outcome.verified, True)
        self.assertFalse(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)
        self.assertEqual(harness.transport.mutation_calls(), [])
        self.assertEqual(len([call for call in harness.transport.device_calls if "wifi" in call and "status" in call]), 2)
        self.assertEqual(harness.service.intents.list_safe(), [])

    def test_rc0_empty_scanned_list_and_unstable_positive_are_not_already(self) -> None:
        cases = [
            ok(""),
            ok("Wifi is enabled\nScanned network: " + SSID + "\n"),
            ok('SavedNetwork: SSID: "' + SSID + '"\n'),
        ]
        for response in cases:
            with self.subTest(response=response.stdout):
                harness = self.prepare_apply()
                harness.transport.always(("shell", "cmd", "wifi", "status"), response)
                outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assert_zero_write_block(harness, outcome, "OBSERVATION_UNAVAILABLE", verified=None)
        drift = self.prepare_apply()
        drift.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="192.0.2.10")))
        drift.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        outcome = drift.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(drift, outcome, "OBSERVATION_UNAVAILABLE", verified=None)

    def test_mixed_positive_negative_to_positive_and_inconsistent_negatives_cannot_write(self) -> None:
        cases = (
            ("mixed_positive", (wifi_status_text(SSID, ip="192.0.2.10"), wifi_status_text("other-network", ip="192.0.2.20"))),
            ("negative_to_positive", (wifi_status_text(), wifi_status_text(SSID, ip="192.0.2.10"))),
            ("negative_to_unknown", (wifi_status_text(), "Wifi is enabled\n")),
            ("disabled_to_disconnected", (wifi_status_text(enabled=False), wifi_status_text())),
        )
        for name, samples in cases:
            with self.subTest(case=name):
                harness = self.prepare_apply()
                for sample in samples:
                    harness.transport.on(("shell", "cmd", "wifi", "status"), ok(sample))
                harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
                outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assert_zero_write_block(harness, outcome, "OBSERVATION_UNAVAILABLE", verified=None)

    def test_conflict_subtypes_and_full_predicate_drift_are_never_stable(self) -> None:
        other_with_ip = wifi_status_text("other-network", ip="192.0.2.20")
        other_without_ip = wifi_status_text("other-network", ip="0.0.0.0")
        target_without_ip = status_with_current_ip("0.0.0.0")
        other_parsed = parse_wifi_status(other_with_ip.encode("utf-8"), SSID)
        target_parsed = parse_wifi_status(target_without_ip.encode("utf-8"), SSID)
        self.assertIs(other_parsed.observation_kind, WifiObservationKind.CONFLICT)
        self.assertIs(target_parsed.observation_kind, WifiObservationKind.CONFLICT)
        self.assertIs(other_parsed.observation_subtype, WifiObservationSubtype.OTHER_NETWORK_ASSOCIATED)
        self.assertIs(target_parsed.observation_subtype, WifiObservationSubtype.TARGET_ASSOCIATED_WITHOUT_USABLE_IP)
        self.assertNotEqual(other_parsed.evidence_signature, target_parsed.evidence_signature)

        cases = (
            ("other_to_target_no_ip", (other_with_ip, target_without_ip)),
            ("target_no_ip_to_other", (target_without_ip, other_with_ip)),
            ("other_ip_to_other_no_ip", (other_with_ip, other_without_ip)),
        )
        for name, samples in cases:
            with self.subTest(phase="status", case=name):
                read = self.make()
                for sample in samples:
                    read.transport.on(("shell", "cmd", "wifi", "status"), ok(sample))
                outcome = read.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
                self.assert_zero_write_block(read, outcome, "OBSERVATION_UNAVAILABLE", verified=None)
            with self.subTest(phase="prewrite", case=name):
                pre = self.prepare_apply()
                for sample in samples:
                    pre.transport.on(("shell", "cmd", "wifi", "status"), ok(sample))
                pre.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
                outcome = pre.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assert_zero_write_block(pre, outcome, "OBSERVATION_UNAVAILABLE", verified=None)
            with self.subTest(phase="postwrite", case=name):
                post = self.prepare_apply()
                post.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                post.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                for sample in samples:
                    post.transport.on(("shell", "cmd", "wifi", "status"), ok(sample))
                original: dict[str, str | None] = {}
                def mutate(_serial, _args, _cancel):
                    original["id"] = pending_id(post)
                    return ok("Connection initiated\n")
                post.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), mutate)
                outcome = post.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assertEqual(outcome.reason.value, "OUTCOME_UNKNOWN")
                self.assertTrue(outcome.write_dispatched)
                self.assertFalse(outcome.observed_transition)
                self.assertIsNone(outcome.verified)
                self.assertEqual(pending_id(post), original["id"])
                self.assertEqual(list(post.root.directory("intent-history").glob("*.json")), [])

    def test_fake_wifi_status_quoted_field_injection_never_passes(self) -> None:
        for index, (target, raw) in enumerate(quoted_field_injection_cases()):
            with self.subTest(case=index):
                harness = self.make()
                harness.transport.always(("shell", "cmd", "wifi", "status"), ok(raw))
                outcome = harness.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=target))
                self.assert_zero_write_block(harness, outcome, "OBSERVATION_UNAVAILABLE", verified=None)
                self.assertNotEqual(outcome.envelope()["state"], "PASS")
                self.assertIsNot(outcome.envelope()["verified"], True)

    def test_fake_wifi_status_invalid_ip_or_route_tokens_never_pass(self) -> None:
        for name, raw in invalid_address_cases():
            with self.subTest(case=name):
                harness = self.make()
                harness.transport.always(("shell", "cmd", "wifi", "status"), ok(raw))
                outcome = harness.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
                self.assert_zero_write_block(harness, outcome, "OBSERVATION_UNAVAILABLE", verified=None)
                self.assertNotEqual(outcome.envelope()["state"], "PASS")
                self.assertIsNot(outcome.envelope()["verified"], True)

    def test_field_injection_and_bad_address_tokens_block_prewrite(self) -> None:
        for name, target, raw in security_guard_cases():
            with self.subTest(case=name):
                harness = self.prepare_apply_target(target)
                harness.transport.always(("shell", "cmd", "wifi", "status"), ok(raw))
                outcome = harness.service.execute(
                    Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=target)
                )
                self.assert_zero_write_block(harness, outcome, "OBSERVATION_UNAVAILABLE", verified=None)

    def test_field_injection_and_bad_address_tokens_stay_unknown_postwrite(self) -> None:
        for name, target, raw in security_guard_cases():
            with self.subTest(case=name):
                harness = self.prepare_apply_target(target)
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(None)))
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(None)))
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(raw))
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(raw))
                original: dict[str, str | None] = {}
                def mutate(_serial, _args, _cancel):
                    original["id"] = pending_id(harness)
                    return ok("Connection initiated\n")
                harness.transport.on(("shell", "cmd", "wifi", "connect-network", target, "open"), mutate)
                outcome = harness.service.execute(
                    Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=target)
                )
                envelope = outcome.envelope()
                validate_envelope(envelope)
                self.assertEqual(
                    (envelope["state"], envelope["reason_code"], exit_code(outcome.reason), envelope["verified"]),
                    ("BLOCKED", "OUTCOME_UNKNOWN", 20, None),
                )
                self.assertTrue(envelope["write_dispatched"])
                self.assertFalse(envelope["observed_transition"])
                self.assertEqual(outcome.next_step, {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": False})
                observations = envelope["observations"]
                self.assertEqual(observations["pending_intent_count"], 1)
                for key in ("wifi_enabled", "associated_target", "has_usable_ip"):
                    self.assertIsNone(observations[key])
                self.assertEqual(pending_id(harness), original["id"])
                self.assertEqual(harness.service.intents.list_safe()[0]["phase"], "dispatched")
                self.assertEqual(list(harness.root.directory("intent-history").glob("*.json")), [])
                self.assertEqual(len(harness.transport.mutation_calls()), 1)

    def test_escaped_or_pathological_ssid_representation_blocks_status_and_apply(self) -> None:
        malformed = (
            'SSID: "lab-open-network\\057"',
            "SSID: 'lab-open-network'",
            "SSID: “lab-open-network”",
            "SSID: 「lab-open-network」",
            'SSID: "lab-open-network',
        )
        for representation in malformed:
            text = (
                "Wifi is enabled\n"
                f"WifiInfo: {representation}, IP: /192.0.2.30, Supplicant state: COMPLETED\n"
            )
            with self.subTest(phase="status", ssid=representation):
                read = self.make()
                read.transport.always(("shell", "cmd", "wifi", "status"), ok(text))
                outcome = read.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
                self.assert_zero_write_block(read, outcome, "OBSERVATION_UNAVAILABLE", verified=None)
            with self.subTest(phase="apply", ssid=representation):
                apply_harness = self.prepare_apply()
                apply_harness.transport.always(("shell", "cmd", "wifi", "status"), ok(text))
                outcome = apply_harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assert_zero_write_block(apply_harness, outcome, "OBSERVATION_UNAVAILABLE", verified=None)

    def test_trusted_negative_status_matrix_has_exact_non_pass_reasons(self) -> None:
        cases = (
            ("disconnected", wifi_status_text(), "FAIL", "VERIFICATION_MISMATCH", False, 30),
            ("disabled", wifi_status_text(enabled=False), "BLOCKED", "WIFI_DISABLED", False, 20),
            ("other", wifi_status_text("other-network", ip="192.0.2.20"), "BLOCKED", "STATE_CONFLICT", False, 20),
            ("target_without_ip", status_with_current_ip("0.0.0.0"), "BLOCKED", "STATE_CONFLICT", False, 20),
        )
        for name, text, state, reason, verified, code in cases:
            with self.subTest(case=name):
                harness = self.make()
                harness.transport.always(("shell", "cmd", "wifi", "status"), ok(text))
                outcome = harness.service.execute(Request("wifi.status", "read_only", serial=SERIAL, target_ssid=SSID))
                envelope = outcome.envelope()
                validate_envelope(envelope)
                self.assertEqual((envelope["state"], exit_code(outcome.reason), outcome.reason.value), (state, code, reason))
                self.assertIs(outcome.verified, verified)
                self.assertEqual(outcome.verified_scope, "ASSOCIATION_AND_USABLE_IP")
                self.assertFalse(outcome.write_dispatched)
                self.assertFalse(outcome.observed_transition)
                self.assertEqual(harness.transport.mutation_calls(), [])

    def test_invalid_encoding_output_limit_and_timeout_are_unknown_before_write(self) -> None:
        cases = (
            ("invalid_encoding", ok(b"\xff\xfe"), "OBSERVATION_UNAVAILABLE"),
            ("output_limit", result(ResultStatus.OUTPUT_LIMIT, initiated=True, returncode=0), "OBSERVATION_UNAVAILABLE"),
            ("timeout", result(ResultStatus.TIMEOUT, initiated=True), "READ_TIMEOUT"),
        )
        for name, response, reason in cases:
            with self.subTest(case=name):
                harness = self.prepare_apply()
                harness.transport.always(("shell", "cmd", "wifi", "status"), response)
                outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assert_zero_write_block(harness, outcome, reason, verified=None)

    def test_two_negative_samples_write_only_with_trusted_clear_dependencies(self) -> None:
        cases = [
            ("opaque", "VendorNetworkAgentInfo state=opaque\n", "OBSERVATION_UNAVAILABLE", None),
            ("vpn", "NetworkAgentInfo transports: VPN\n", "STATE_CONFLICT", False),
            ("portal", "CAPTIVE_PORTAL network\n", "STATE_CONFLICT", False),
        ]
        for name, connectivity, reason, verified in cases:
            with self.subTest(case=name):
                harness = self.prepare_apply()
                conflict_responses(harness.transport, connectivity=connectivity)
                harness.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assert_zero_write_block(harness, outcome, reason, verified=verified)
        for setting, expected_reason, expected_verified in (
            ("1", "STATE_CONFLICT", False),
            ("", "OBSERVATION_UNAVAILABLE", None),
        ):
            with self.subTest(setting=setting):
                harness = self.prepare_apply()
                conflict_responses(harness.transport, airplane=setting)
                harness.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assert_zero_write_block(harness, outcome, expected_reason, verified=expected_verified)
        proxy = self.prepare_apply()
        conflict_responses(proxy.transport)
        proxy.transport.always(("shell", "settings", "get", "global", "http_proxy"), ok("10.0.0.8:8080"))
        proxy.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        outcome = proxy.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(proxy, outcome, "STATE_CONFLICT", verified=False)
        write = self.prepare_apply()
        for text in (wifi_status_text(), wifi_status_text(), wifi_status_text(SSID, ip="192.0.2.10"), wifi_status_text(SSID, ip="192.0.2.10")):
            write.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        write.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
        result_outcome = write.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assertEqual(result_outcome.reason.value, "WIFI_ASSOCIATION_AND_IP_OBSERVED")
        self.assertTrue(result_outcome.write_dispatched)
        self.assertTrue(result_outcome.observed_transition)
        self.assertIs(result_outcome.verified, True)
        self.assertEqual(len(write.transport.mutation_calls()), 1)

    def test_known_conflict_is_not_erased_by_a_later_unreadable_dependency(self) -> None:
        harness = self.prepare_apply()
        conflict_responses(harness.transport, airplane="1")
        harness.transport.always(
            ("shell", "settings", "get", "global", "http_proxy"),
            result(ResultStatus.EXITED, initiated=True, returncode=0, stdout=b"", stderr=True),
        )
        harness.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assert_zero_write_block(harness, outcome, "STATE_CONFLICT", verified=False)
        self.assertIs(outcome.observations["airplane_mode_on"], True)
        self.assertFalse(any("http_proxy" in call for call in harness.transport.device_calls))

    def test_initiated_non_exited_write_status_stays_unknown_after_two_would_be_positives(self) -> None:
        cases = (
            ("output_limit", result(ResultStatus.OUTPUT_LIMIT, initiated=True, returncode=0)),
            ("launch_error_after_initiation", result(ResultStatus.LAUNCH_ERROR, initiated=True)),
            ("not_started_but_initiated", result(ResultStatus.NOT_STARTED, initiated=True)),
            ("timeout_after_initiation", result(ResultStatus.TIMEOUT, initiated=True)),
            ("cancelled_after_initiation", result(ResultStatus.CANCELLED, initiated=True)),
        )
        for name, mutation_result in cases:
            with self.subTest(case=name):
                harness = self.prepare_apply()
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="192.0.2.10")))
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text(SSID, ip="192.0.2.10")))
                original: dict[str, str | None] = {}
                def mutate(_serial, _args, _cancel):
                    original["id"] = pending_id(harness)
                    return mutation_result
                harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), mutate)
                outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                envelope = outcome.envelope()
                validate_envelope(envelope)
                self.assertEqual(
                    (envelope["state"], envelope["reason_code"], exit_code(outcome.reason), envelope["verified"]),
                    ("BLOCKED", "OUTCOME_UNKNOWN", 20, None),
                )
                self.assertTrue(envelope["write_dispatched"])
                self.assertFalse(envelope["observed_transition"])
                self.assertEqual(outcome.next_step, {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": False})
                self.assertEqual(envelope["observations"], {"pending_intent_count": 1})
                self.assertEqual(pending_id(harness), original["id"])
                self.assertEqual(harness.service.intents.list_safe()[0]["phase"], "dispatched")
                self.assertEqual(list(harness.root.directory("intent-history").glob("*.json")), [])
                wifi_status_calls = [call for call in harness.transport.device_calls if "wifi" in call and "status" in call]
                self.assertEqual(len(wifi_status_calls), 2)

        control = self.prepare_apply()
        for text in (wifi_status_text(), wifi_status_text(), wifi_status_text(SSID, ip="192.0.2.10"), wifi_status_text(SSID, ip="192.0.2.10")):
            control.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        control.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
        outcome = control.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        envelope = outcome.envelope()
        validate_envelope(envelope)
        self.assertEqual(
            (envelope["state"], envelope["reason_code"], envelope["verified"], envelope["write_dispatched"], envelope["observed_transition"]),
            ("PASS", "WIFI_ASSOCIATION_AND_IP_OBSERVED", True, True, True),
        )
        self.assertEqual(control.service.intents.list_safe(), [])
        self.assertEqual(len(control.transport.mutation_calls()), 1)
        self.assertEqual(len([call for call in control.transport.device_calls if "wifi" in call and "status" in call]), 4)

    def test_observed_transition_needs_same_invocation_negative_then_stable_positive(self) -> None:
        for label, after_texts in (
            ("negative_to_positive_drift", (wifi_status_text(), wifi_status_text(SSID, ip="192.0.2.10"))),
            ("positive_to_negative_drift", (wifi_status_text(SSID, ip="192.0.2.10"), wifi_status_text())),
            ("empty_stdout", (None, None)),
        ):
            with self.subTest(case=label):
                harness = self.prepare_apply()
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                harness.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                for text in after_texts:
                    harness.transport.on(("shell", "cmd", "wifi", "status"), ok("") if text is None else ok(text))
                original: dict[str, str | None] = {}
                def mutate(_serial, _args, _cancel):
                    original["id"] = pending_id(harness)
                    return ok("Connection initiated\n")
                harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), mutate)
                outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
                self.assertEqual(outcome.reason.value, "OUTCOME_UNKNOWN")
                self.assertTrue(outcome.write_dispatched)
                self.assertFalse(outcome.observed_transition)
                self.assertIsNone(outcome.verified)
                self.assertEqual(pending_id(harness), original["id"])
                self.assertEqual(len(harness.transport.mutation_calls()), 1)

    def test_two_trusted_negative_post_samples_are_fail_without_transition(self) -> None:
        harness = self.prepare_apply()
        for _ in range(4):
            harness.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        harness.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), ok("Connection initiated\n"))
        outcome = harness.service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assertEqual((outcome.envelope()["state"], outcome.reason.value), ("FAIL", "VERIFICATION_MISMATCH"))
        self.assertTrue(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)
        self.assertIs(outcome.verified, False)
        self.assertEqual(harness.service.intents.list_safe(), [])
        self.assertEqual(len(list(harness.root.directory("intent-history").glob("*.mismatch.json"))), 1)


class FakeAdbObservationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="adbflow-bl01-fake-")
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.fixture = self.work / "fixture.json"
        self.log = self.work / "fake-adb-log.json"
        self.transport = SubprocessAdbTransport(Path(sys.executable), leading_args=[str(FAKE_ADB), str(self.fixture)])

    def identity(self) -> list[tuple[list[str], str]]:
        return [
            (["-s", SERIAL, "get-state"], "device\n"),
            (["-s", SERIAL, "shell", "id", "-u"], "2000\n"),
            (["-s", SERIAL, "shell", "getprop", "ro.build.version.sdk"], "34\n"),
            (["-s", SERIAL, "shell", "getprop", "ro.build.version.release"], "14\n"),
            (["-s", SERIAL, "shell", "getprop", "ro.product.manufacturer"], "LabOEM\n"),
            (["-s", SERIAL, "shell", "getprop", "ro.product.brand"], "Lab\n"),
            (["-s", SERIAL, "shell", "getprop", "ro.product.model"], "LabModel\n"),
            (["-s", SERIAL, "shell", "getprop", "ro.product.name"], "LabProduct\n"),
            (["-s", SERIAL, "shell", "getprop", "ro.product.device"], "labdev\n"),
        ]

    def run_service(self):
        root = SecureStateRoot(self.work / "state")
        store = AuthorizationStore(root)
        clock = SystemClock()
        store.register(
            serial=SERIAL,
            alias="bl01-fake",
            ttl_minutes=30,
            purpose="phase1-acceptance",
            actions=["wifi_status", "wifi_open_apply"],
            observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"},
            now=clock.now(),
        )
        store.approve_open(SERIAL, SSID, "bl01-fake-approval", clock.now())
        return AdbFlowService(
            transport=self.transport,
            clock=clock,
            state_root=root,
            certified=CertifiedMatrix.for_tests([{"sdk": 34, "oem": "LabOEM"}]),
            cancel=CancelToken(),
        )

    def test_fake_adb_unknown_status_blocks_before_mutation(self) -> None:
        responses = [{"match": argv, "returncode": 0, "stdout": text, "stderr": ""} for argv, text in self.identity()]
        responses.extend([
            {"match": ["-s", SERIAL, "shell", "cmd", "wifi", "help"], "returncode": 0, "stdout": "status\nconnect-network <ssid> open\n", "stderr": ""},
            {"match": ["-s", SERIAL, "shell", "cmd", "wifi", "status"], "returncode": 0, "stdout": "Wifi is enabled\n", "stderr": ""},
        ])
        self.fixture.write_text(json.dumps({"log_path": str(self.log), "responses": responses, "default": {"returncode": 1, "stdout": "", "stderr": ""}}), encoding="ascii")
        service = self.run_service()
        outcome = service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assertEqual((outcome.reason.value, outcome.verified, outcome.write_dispatched, outcome.observed_transition), ("OBSERVATION_UNAVAILABLE", None, False, False))
        logged = json.loads(self.log.read_text(encoding="ascii"))
        self.assertEqual(logged["adb_args"][:4], ["-s", SERIAL, "shell", "cmd"])
        self.assertNotIn(SSID, json.dumps(logged))
        self.assertEqual(service.intents.list_safe(), [])

    def test_fake_adb_proxy_stderr_is_observation_unavailable(self) -> None:
        responses = [{"match": argv, "returncode": 0, "stdout": text, "stderr": ""} for argv, text in self.identity()]
        responses.extend([
            {"match": ["-s", SERIAL, "shell", "cmd", "wifi", "help"], "returncode": 0, "stdout": "status\nconnect-network <ssid> open\n", "stderr": ""},
            {"match": ["-s", SERIAL, "shell", "cmd", "wifi", "status"], "returncode": 0, "stdout": wifi_status_text(), "stderr": ""},
            {"match": ["-s", SERIAL, "shell", "settings", "get", "global", "airplane_mode_on"], "returncode": 0, "stdout": "0\n", "stderr": ""},
            {"match": ["-s", SERIAL, "shell", "settings", "get", "global", "http_proxy"], "returncode": 0, "stdout": "", "stderr": "Settings provider unavailable\n"},
        ])
        self.fixture.write_text(json.dumps({"log_path": str(self.log), "responses": responses, "default": {"returncode": 1, "stdout": "", "stderr": ""}}), encoding="ascii")
        service = self.run_service()
        outcome = service.execute(Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID))
        self.assertEqual((outcome.reason.value, outcome.verified, outcome.write_dispatched, outcome.observed_transition), ("OBSERVATION_UNAVAILABLE", None, False, False))
        logged = json.loads(self.log.read_text(encoding="ascii"))
        self.assertEqual(logged["adb_args"][-2:], ["global", "http_proxy"])
        self.assertNotIn(SSID, json.dumps(logged))
        self.assertEqual(service.intents.list_safe(), [])


if __name__ == "__main__":
    unittest.main()
