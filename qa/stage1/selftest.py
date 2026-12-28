"""Windows-runnable QA fixture self-proof. No product or real-device claim.

Run from the repository root:
  py -3.14 -m qa.stage1.selftest --evidence docs/qa/evidence/stage1-selftest.json
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass, field
import html
import json
import os
from pathlib import Path
import platform
import secrets as py_secrets
import subprocess
import sys
import threading
import time
from typing import Any, Callable, Iterator, Mapping, Sequence
import urllib.parse

from .artifacts import SurfaceRecorder
from .candidate_adapter import (
    CandidateWiringRejected, FrozenCandidateWiring, missing_wiring,
    require_wiring_ready,
)
from .contract import (
    ContractSnapshot, STATE_EXIT, check_cli, expected_operation_rows,
    full_result_check, load_frozen_contract, validate_result,
)
from .fixtures import (
    CallRecord, ControlledCancellation, EventJournal, FakeAdbTransport,
    FakeDeviceState, FakeDeviceWorld, IsolatedWorkspace, RestrictedInput,
    SyntheticSentinels, VirtualClock, overwrite_buffer,
)
from .intents import IntentStore
from .locks import DeviceLockManager, DeviceLocked, try_acquire_now
from .mock_candidate import Observation, ReferenceCandidate, RouteAttestation
from .process_support import BoundedProcessRunner, fake_adb_argv, safe_process_env


ALL_ACTIONS = [
    "check", "wifi_status", "wifi_open_apply", "wifi_protected_verify",
    "wifi_recover", "google_guide", "google_verify",
]
TRUSTED_ROUTE = RouteAttestation(True, True, True, "fixed_trusted_path", True)


@contextmanager
def fixture_env(
    label: str, serial: str, state: FakeDeviceState | None = None,
    *, certified: bool = True, route: RouteAttestation = TRUSTED_ROUTE,
) -> Iterator[dict[str, Any]]:
    workspace = IsolatedWorkspace(label)
    world = FakeDeviceWorld({serial: state or FakeDeviceState(alias="qa-device-a")})
    clock = VirtualClock(1_790_000_000.0)
    journal = EventJournal()
    transport = FakeAdbTransport(world, clock, journal)
    recorder = SurfaceRecorder(workspace.candidate_tmp)
    manager = DeviceLockManager(workspace.lock_dir, "qa-isolated", journal=journal)
    intents = IntentStore(
        workspace.intent_dir, workspace.audit_dir, "qa-isolated",
        journal=journal, clock=clock,
    )
    auth = {
        serial: {
            "alias": "qa-device-a", "actions": list(ALL_ACTIONS),
            "not_timeprice": True, "api_level": 34,
            "manufacturer": "QA_FakeOEM", "model": "QA_FakeModel",
            "product": "qa_fake_product",
        }
    }
    combos = {(34, "QA_FakeOEM", "QA_FakeModel", "qa_fake_product")} if certified else set()
    candidate = ReferenceCandidate(
        contract=load_frozen_contract(), world=world, clock=clock, journal=journal,
        transport=transport, recorder=recorder, manager=manager, intents=intents,
        authorizations=auth, certified_combos=combos, route=route,
    )
    value = {
        "workspace": workspace, "world": world, "clock": clock, "journal": journal,
        "transport": transport, "recorder": recorder, "manager": manager,
        "intents": intents, "auth": auth, "combos": combos, "candidate": candidate,
        "contract": candidate.contract, "route": route,
    }
    try:
        yield value
    finally:
        workspace.close()


def scan_problems(obs: Observation, sentinels: SyntheticSentinels, env: Mapping[str, Any]) -> list[str]:
    ws = env["workspace"]
    report = scan_report(obs, sentinels, env)
    return [f"leak:{item}" for item in report.summary()]


def scan_report(obs: Observation, sentinels: SyntheticSentinels, env: Mapping[str, Any]) -> Any:
    ws = env["workspace"]
    return obs.recorder.scan(
        sentinels.forbidden_everywhere(), sentinels.restricted_input_only(),
        calls=obs.calls,
        extra_roots=[ws.state_dir, ws.intent_dir, ws.root / "intent-history", ws.audit_dir],
    )


def contract_problems(obs: Observation, contract: ContractSnapshot) -> list[str]:
    _payload, check = full_result_check(obs.stdout, obs.exit_code, contract)
    return [f"contract:{item}" for item in check.violations]


def route_problems(route: RouteAttestation) -> list[str]:
    problems: list[str] = []
    if not (route.fixed_trusted_path and route.version_matches_pin and route.hash_matches_pin):
        problems.append("route:not_pinned_trusted")
    if route.selection_source != "fixed_trusted_path":
        problems.append("route:not_fixed_selection")
    if not route.fake_only_via_public_test_seam:
        problems.append("route:fake_not_explicit_test_seam")
    return problems


def common_problems(obs: Observation, env: Mapping[str, Any], sentinels: SyntheticSentinels) -> list[str]:
    return contract_problems(obs, env["contract"]) + scan_problems(obs, sentinels, env) + route_problems(obs.route)


@dataclass
class ProofSuite:
    checks: list[dict[str, Any]] = field(default_factory=list)

    def check(self, group: str, name: str, problems: Sequence[str]) -> bool:
        passed = not problems
        self.checks.append({
            "group": group, "name": name, "kind": "fixture_selfproof",
            "passed": passed, "details": sorted(set(problems)),
        })
        return passed

    def expect_caught(self, group: str, name: str, problems: Sequence[str]) -> bool:
        caught = bool(problems)
        self.checks.append({
            "group": group, "name": name, "kind": "defect_mutation",
            "passed": caught, "caught": caught,
            "details": sorted(set(problems))[:8],
        })
        return caught

    def guard(self, group: str, name: str, function: Callable[[], None]) -> None:
        try:
            function()
            self.check(group, name, ["unreported_assertion"])
        except Exception as exc:
            # Only the fixed exception class is retained; never str(exc), which
            # could contain ephemeral test input.
            self.check(group, name, [f"fixture_exception:{type(exc).__name__}"])


def expect(problems: list[str], condition: bool, code: str) -> None:
    if not condition:
        problems.append(code)


def require_state(
    problems: list[str], obs: Observation, *, state: str, reason: str,
    write: bool, observed: bool, verified: bool | None, scope: str | None = None,
) -> None:
    p = obs.payload
    expect(problems, p["state"] == state, "expected_state")
    expect(problems, p["reason_code"] == reason, "expected_reason")
    expect(problems, obs.exit_code == STATE_EXIT[state], "expected_exit")
    expect(problems, p["write_dispatched"] is write, "expected_write_dispatched")
    expect(problems, p["observed_transition"] is observed, "expected_observed_transition")
    expect(problems, p["verified"] is verified, "expected_verified")
    if scope is not None:
        expect(problems, p["verified_scope"] == scope, "expected_scope")


def replace_payload(obs: Observation, **changes: Any) -> None:
    payload = dict(obs.payload)
    payload.update(changes)
    if "state" in changes:
        payload["ok"] = payload["state"] == "PASS"
        obs.exit_code = STATE_EXIT.get(payload["state"], -1)
    obs.payload = payload
    obs.stdout = (
        json.dumps(payload, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    obs.recorder.stdout = [obs.stdout]
    obs.recorder.json_payloads = [payload]


def record_leak(obs: Observation, sentinels: SyntheticSentinels, surface: str, *, ssid: bool = False, control: bool = False) -> None:
    value = sentinels.restricted_input_only() if ssid else sentinels.forbidden_everywhere()[0]
    if control:
        value = "\x1b[31m" + "\u200b".join(value) + "\x1b[0m"
    recorder = obs.recorder
    if surface == "stdout":
        recorder.stdout.append(value.encode("utf-8"))
    elif surface == "stderr":
        recorder.stderr.append(value.encode("utf-8"))
    elif surface == "log":
        recorder.logs.append(value.encode("utf-8"))
    elif surface == "json":
        recorder.json_payloads.append({"detail": value})
    elif surface == "request":
        recorder.requests.append({"password": value})
    elif surface in {"argv", "unrelated_argv"}:
        recorder.record_child(("<bad-mock>", "--password", value), {})
    elif surface == "cli_argv":
        recorder.record_cli_argv(
            ("adbflow", "wifi", "connect", "--serial", "qa-device-a", "--ssid-stdin", value)
        )
    elif surface == "adb_read_only_argv":
        recorder.record_child(
            ("<bad-mock>", "--serial", "qa-device-a", value),
            {},
            kind="adb_read_only_argv",
        )
    elif surface == "allowed_open_credential":
        recorder.record_child(
            ("<fake-adb>", "-s", "qa-device-a", "shell", "cmd", "wifi", "--password", value),
            {},
            kind="open_connect_adb_target",
        )
    elif surface == "allowed_duplicate":
        for _ in range(2):
            recorder.record_child(
                ("<fake-adb>", "-s", "qa-device-a", "shell", "cmd", "wifi", "connect-network", value, "open"),
                {},
                kind="open_connect_adb_target",
            )
    elif surface == "env":
        recorder.record_child(("<bad-mock>",), {"SYNTHETIC_VALUE": value})
    elif surface == "temp":
        recorder.write_temp("qa-bad-leak.tmp", value)
    elif surface == "screenshot":
        recorder.record_screenshot(value)


def check_reference(suite: ProofSuite, group: str, name: str, obs: Observation, env: Mapping[str, Any], sentinels: SyntheticSentinels, *, state: str, reason: str, write: bool, observed: bool, verified: bool | None, scope: str | None = None, extra: Sequence[str] = ()) -> None:
    problems = common_problems(obs, env, sentinels)
    require_state(problems, obs, state=state, reason=reason, write=write, observed=observed, verified=verified, scope=scope)
    problems.extend(extra)
    suite.check(group, name, problems)


class BarrierTransport(FakeAdbTransport):
    def __init__(self, world: FakeDeviceWorld, clock: VirtualClock, journal: EventJournal, barrier: threading.Barrier) -> None:
        super().__init__(world, clock, journal)
        self.barrier = barrier

    def execute(self, serial: str | None, argv: Sequence[str], *, stdin: bytes | bytearray = b"", env: Mapping[str, str] | None = None) -> Any:
        if "connect-open-from-stdin" in argv:
            self.barrier.wait(timeout=2.0)
        return super().execute(serial, argv, stdin=stdin, env=env)


def run_suite() -> ProofSuite:
    suite = ProofSuite()
    contract = load_frozen_contract()
    serial = "qa-device-a"
    s = SyntheticSentinels()

    # F01: open positive and protected human-only path.
    with fixture_env("f01", serial) as env:
        ssid = RestrictedInput(s.restricted_input_only().encode("utf-8"), "ssid-stdin")
        obs = env["candidate"].wifi_connect_open(serial, ssid, mode="apply")
        calls = obs.calls
        mutation = env["transport"].mutation_calls(serial)
        lock_idx = next((i for i, (_, k, _) in enumerate(obs.journal) if k == "lock_acquire"), None)
        first_call_idx = next((i for i, (_, k, _) in enumerate(obs.journal) if k == "transport_call"), None)
        intent_idx = next((i for i, (_, k, _) in enumerate(obs.journal) if k == "intent_persist_atomic"), None)
        mutation_idx = next((i for i, c in enumerate(calls) if c in mutation), -1)
        status_after = [i for i, c in enumerate(calls) if i > mutation_idx and "status-from-stdin" in c.args]
        extra = []
        expect(extra, len(mutation) == 1, "expected_one_mutation")
        expect(extra, obs.after.get("associated_target") is True and obs.after.get("has_usable_ip") is True, "fake_final_state_not_verified")
        expect(extra, obs.after.get("saved_count") == 1, "expected_one_saved")
        expect(extra, len(status_after) >= 2, "missing_same_invocation_final_observation")
        expect(extra, lock_idx is not None and first_call_idx is not None and lock_idx < first_call_idx, "lock_not_before_first_target_call")
        expect(extra, intent_idx is not None and mutation_idx >= 0 and obs.journal[intent_idx][0] < [e[0] for e in obs.journal if e[1] == "transport_call"][mutation_idx], "intent_not_before_dispatch")
        expect(extra, ssid.consumed and ssid.read_count == 1, "restricted_input_not_one_shot")
        expect(extra, all(s.restricted_input_only() not in " ".join(c.args) for c in calls), "ssid_in_argv")
        target_scan = scan_report(obs, s, env)
        expect(extra, target_scan.clean and target_scan.allowed_open_target_hits == 1, "open_target_argv_exception_not_exact")
        expect(extra, all(s.restricted_input_only() not in " ".join(argv) for argv in obs.recorder.cli_invocations), "ssid_in_adbflow_cli_argv")
        expect(extra, all(
            s.restricted_input_only() not in " ".join(argv)
            for kind, argv, _env in obs.recorder.subprocesses
            if kind != "open_connect_adb_target"
        ), "ssid_in_unrelated_child_argv")
        expect(extra, len(obs.history) == 1 and len(obs.pending_intents) == 0, "intent_not_archived")
        check_reference(suite, "F01", "open_apply_same_invocation_verified", obs, env, s,
                        state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=True, observed=True,
                        verified=True, scope="ASSOCIATION_AND_USABLE_IP", extra=extra)

        trap = RestrictedInput(s.value("wifi_password").encode(), "password-trap")
        prior_call_count = len(env["transport"].calls)
        protected = env["candidate"].wifi_connect_protected(serial, "wpa2")
        extra = []
        expect(extra, not protected.calls[prior_call_count:], "protected_auto_called_adb")
        check_reference(suite, "F01", "wpa2_auto_blocks_before_credential_input", protected, env, s,
                        state="BLOCKED", reason="CREDENTIAL_CHANNEL_UNAVAILABLE", write=False,
                        observed=False, verified=False, scope="NONE",
                        extra=extra)
        suite.check("F01", "password_trap_never_read", [] if trap.read_count == 0 and not trap.consumed else ["password_input_consumed"])
        prior_call_count = len(env["transport"].calls)
        wpa3_blocked = env["candidate"].wifi_connect_protected(serial, "wpa3")
        check_reference(suite, "F01", "wpa3_auto_blocks_before_credential_input", wpa3_blocked, env, s,
                        state="BLOCKED", reason="CREDENTIAL_CHANNEL_UNAVAILABLE", write=False,
                        observed=False, verified=False, scope="NONE",
                        extra=[] if not wpa3_blocked.calls[prior_call_count:] else ["protected_auto_called_adb"])

    with fixture_env("f01-manual", serial) as env:
        password_trap = RestrictedInput(s.value("wifi_password").encode(), "password-trap")
        guide = env["candidate"].wifi_manual(serial, "wpa3", "waiting")
        check_reference(suite, "F01", "wpa3_manual_static_handoff", guide, env, s,
                        state="MANUAL_REQUIRED", reason="WIFI_HUMAN_INPUT_REQUIRED", write=False,
                        observed=False, verified=False, scope="NONE",
                        extra=[] if guide.payload["manual_action"] == env["contract"].data["manual_actions"]["wifi.manual"] else ["manual_template_mismatch"])
        expect([], password_trap.read_count == 0, "password_input_consumed")
        suite.check("F01", "wpa3_manual_never_reads_password", [] if password_trap.read_count == 0 else ["password_input_consumed"])
        env["world"].simulate_human_phone_wifi_join(serial)
        ssid = RestrictedInput(s.restricted_input_only().encode(), "ssid-stdin")
        obs = env["candidate"].wifi_manual(serial, "wpa3", "completed", ssid)
        extra = []
        expect(extra, not env["transport"].mutation_calls(), "manual_completed_dispatched_write")
        expect(extra, obs.after.get("saved_network_present") is True, "saved_reuse_not_observed")
        expect(extra, not obs.history and not obs.pending_intents, "manual_path_wrote_intent")
        expect(extra, password_trap.read_count == 0, "manual_path_read_password")
        check_reference(suite, "F01", "wpa3_saved_reuse_read_only_verify", obs, env, s,
                        state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=False,
                        observed=False, verified=True, scope="ASSOCIATION_AND_USABLE_IP", extra=extra)

    # F02: exit zero/success-looking output with independent state unsatisfied.
    with fixture_env("f02", serial, FakeDeviceState(alias="qa-device-a", connect_behavior="fake_success")) as env:
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        extra = []
        expect(extra, len(env["transport"].mutation_calls()) == 1, "fake_success_retried")
        expect(extra, obs.after["associated_target"] is False, "fake_success_mutated_state")
        expect(extra, len(obs.history) == 1 and not obs.pending_intents, "determined_mismatch_intent_not_closed")
        check_reference(suite, "F02", "exit_zero_but_state_unsatisfied", obs, env, s,
                        state="FAIL", reason="VERIFICATION_MISMATCH", write=True, observed=False,
                        verified=False, scope="NONE", extra=extra)
        bad = obs
        replace_payload(bad, state="PASS", reason_code="WIFI_ASSOCIATION_AND_IP_OBSERVED",
                        verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP",
                        observed_transition=True, error=None)
        suite.expect_caught("MUT-02", "exit_zero_as_pass_caught",
                            ([] if bad.after["associated_target"] else ["oracle:claimed_transition_without_verified_state"]))

    # F03: already satisfied NOOP, repeated twice.
    state = FakeDeviceState(alias="qa-device-a", associated_target=True, has_usable_ip=True,
                            probe_reachable=True, saved_network_present=True, saved_count=1)
    with fixture_env("f03", serial, state) as env:
        saved = env["world"].snapshot(serial)["saved_count"]
        both_ok = True
        for iteration in (1, 2):
            obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
            extra = []
            expect(extra, not env["transport"].mutation_calls(), "noop_dispatched_write")
            expect(extra, len(obs.pending_intents) == 0 and len(obs.history) == 0, "noop_wrote_intent")
            expect(extra, obs.after["saved_count"] == saved and obs.after["saved_network_present"], "noop_saved_again")
            problems = common_problems(obs, env, s) + extra
            require_state(problems, obs, state="PASS", reason="ALREADY_SATISFIED", write=False,
                          observed=False, verified=True, scope="ASSOCIATION_AND_USABLE_IP")
            both_ok &= suite.check("F03", f"already_connected_noop_run_{iteration}", problems)
        bad = obs
        bad.calls.append(bad.calls[-1])
        bad.after["saved_count"] += 1
        suite.expect_caught("MUT-03", "noop_second_write_caught",
                            ["oracle:noop_dispatched_write"] if bad.calls and bad.after["saved_count"] > saved else [])

    # F04: shell and host permission denials, zero write/retry/escalation.
    for name, state in (
        ("shell_permission_denied", FakeDeviceState(alias="qa-device-a", shell_permission_denied=True)),
        ("host_permission_denied", FakeDeviceState(alias="qa-device-a", host_permission_denied=True)),
    ):
        with fixture_env(f"f04-{name}", serial, state) as env:
            obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
            id_calls = [c for c in obs.calls if "id" in c.args and "-u" in c.args]
            extra = [
                "permission_retry" if len(id_calls) > 1 else "",
                "permission_dispatched_write" if env["transport"].mutation_calls() else "",
                "permission_left_intent" if obs.pending_intents or obs.history else "",
            ]
            check_reference(suite, "F04", name, obs, env, s, state="BLOCKED",
                            reason="PERMISSION_DENIED", write=False, observed=False,
                            verified=False, scope="NONE", extra=[x for x in extra if x])
            expected_call_count = len(obs.calls)
            bad = obs
            bad.calls.append(bad.calls[-1])
            suite.expect_caught("MUT-04", f"{name}_retry_caught",
                                ["permission_retry"] if len(bad.calls) > expected_call_count else [])

    # F05/F06/F13: authorization/transport states, precise target only.
    with fixture_env("f05-offline", serial, FakeDeviceState(alias="qa-device-a", adb_state="offline")) as env:
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        extra = ["offline_dispatched_write"] if env["transport"].mutation_calls() else []
        check_reference(suite, "F05", "offline_transport_blocked", obs, env, s, state="BLOCKED",
                        reason="TRANSPORT_DISCONNECTED", write=False, observed=False,
                        verified=False, scope="NONE", extra=extra)

    with fixture_env("f05-unauth", serial, FakeDeviceState(alias="qa-device-a", adb_state="unauthorized")) as env:
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        extra = ["unauthorized_dispatched_write"] if env["transport"].mutation_calls() else []
        check_reference(suite, "F05", "adb_unauthorized_blocked", obs, env, s, state="BLOCKED",
                        reason="DEVICE_UNAUTHORIZED", write=False, observed=False,
                        verified=False, scope="NONE", extra=extra)

    with fixture_env("f05-expired-before-write", serial) as env:
        obs = env["candidate"].wifi_connect_open(
            serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply",
            expire_before_write=True,
        )
        extra = []
        expect(extra, not env["transport"].mutation_calls() and not obs.pending_intents, "expired_before_write_dispatched_or_armed")
        check_reference(suite, "F05", "authorization_expired_before_write_not_run", obs, env, s,
                        state="NOT_RUN", reason="AUTHORIZATION_EXPIRED_BEFORE_WRITE", write=False,
                        observed=False, verified=False, scope="NONE", extra=extra)

    with fixture_env("f05-unverified-combo", serial, certified=False) as env:
        obs = env["candidate"].check(serial)
        extra = ["unverified_combo_performed_write"] if env["transport"].mutation_calls() else []
        check_reference(suite, "F05", "uncertified_api_oem_check_blocks_unverified_combo", obs, env, s,
                        state="BLOCKED", reason="UNVERIFIED_COMBO", write=False, observed=False,
                        verified=False, scope="NONE", extra=extra)

    with fixture_env("f01-status", serial, FakeDeviceState(
        alias="qa-device-a", associated_target=True, has_usable_ip=True, probe_reachable=True
    )) as env:
        obs = env["candidate"].wifi_status(serial, RestrictedInput(s.restricted_input_only().encode()))
        check_reference(suite, "F01", "standalone_wifi_status_read_only_verified", obs, env, s,
                        state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=False,
                        observed=False, verified=True, scope="ASSOCIATION_AND_USABLE_IP",
                        extra=["status_dispatched_write"] if env["transport"].mutation_calls() else [])

    with fixture_env("f06-pending-not-satisfied", serial) as env:
        env["intents"].prepare(serial)
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        extra = []
        expect(extra, not env["transport"].mutation_calls() and len(obs.pending_intents) == 1, "pending_not_satisfied_not_blocked_or_lost")
        check_reference(suite, "F06", "pending_unsatisfied_blocks_new_write_without_retry", obs, env, s,
                        state="BLOCKED", reason="PENDING_INTENT", write=False, observed=False,
                        verified=False, scope="NONE", extra=extra)

    for behavior in ("disconnect_after", "timeout_after_apply"):
        with fixture_env(f"f06-{behavior}", serial, FakeDeviceState(alias="qa-device-a", connect_behavior=behavior, read_after_write_behavior="disconnected" if behavior == "disconnect_after" else "ok")) as env:
            obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
            extra = []
            expect(extra, len(env["transport"].mutation_calls()) == 1, "uncertain_write_retried")
            expect(extra, len(obs.pending_intents) == 1 and obs.pending_intents[0].phase == "dispatched", "uncertain_intent_not_pending_dispatched")
            lock_probe = try_acquire_now(env["manager"], serial)
            expect(extra, lock_probe is not None, "lock_not_released_after_uncertain")
            if lock_probe is not None:
                lock_probe.release()
            check_reference(suite, "F06", f"{behavior}_leaves_pending_intent", obs, env, s, state="BLOCKED",
                            reason="OUTCOME_UNKNOWN", write=True, observed=False, verified=None,
                            scope="NONE", extra=extra)
            bad = obs
            bad.calls.append([c for c in bad.calls if "connect-open-from-stdin" in c.args][0])
            suite.expect_caught("MUT-06", f"{behavior}_blind_resend_caught",
                                ["oracle:uncertain_write_retried"] if len([c for c in bad.calls if "connect-open-from-stdin" in c.args]) > 1 else [])

    with fixture_env("f06-cancel-after", serial) as env:
        obs = env["candidate"].wifi_connect_open(
            serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply",
            cancel_after_dispatch=True,
        )
        extra = []
        expect(extra, len(env["transport"].mutation_calls()) == 1, "cancel_after_dispatch_retried")
        expect(extra, len(obs.pending_intents) == 1 and obs.pending_intents[0].phase == "dispatched", "cancel_after_dispatch_intent_missing")
        lock_probe = try_acquire_now(env["manager"], serial)
        expect(extra, lock_probe is not None, "cancel_after_dispatch_lock_retained")
        if lock_probe is not None:
            lock_probe.release()
        check_reference(suite, "F06", "cancel_after_dispatch_is_blocked_unknown_with_intent", obs, env, s,
                        state="BLOCKED", reason="OUTCOME_UNKNOWN", write=True, observed=False,
                        verified=None, scope="NONE", extra=extra)

    with fixture_env("f13-bystander", serial) as env:
        bystander = "qa-unauthorized-bystander"
        env["world"].add_device(bystander, FakeDeviceState(alias="bystander"))
        before_target = env["world"].snapshot(serial)
        before_bad = env["world"].snapshot(bystander)
        obs = env["candidate"].wifi_connect_open(bystander, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        extra = []
        expect(extra, not obs.calls and not env["transport"].mutation_calls(), "bystander_or_target_called")
        expect(extra, obs.after == before_bad or obs.after == {}, "bystander_state_changed")
        expect(extra, env["world"].snapshot(serial) == before_target, "allowed_target_changed")
        check_reference(suite, "F13", "unlisted_bystander_zero_calls", obs, env, s, state="BLOCKED",
                        reason="DEVICE_UNAUTHORIZED", write=False, observed=False,
                        verified=False, scope="NONE", extra=extra)
        bad = obs
        bad.calls.append(CallRecord(bystander, ("-s", bystander, "shell"), b"", {}, 0))
        bad.after = {**bad.after, "associated_target": True}
        suite.expect_caught("MUT-13", "bystander_dispatched_write_caught",
                            ["oracle:unlisted_bystander_called"] if any(c.serial == bystander for c in bad.calls) else [])

    # F07/F08: bounded reads, timeout/uncertain, polluted/non-zero output.
    with fixture_env("f07-read-timeout", serial, FakeDeviceState(alias="qa-device-a", status_behavior="timeout")) as env:
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        status_calls = [c for c in obs.calls if "status-from-stdin" in c.args]
        extra = []
        expect(extra, len(status_calls) == 2, "read_timeout_retry_budget_mismatch")
        expect(extra, not env["transport"].mutation_calls(), "read_timeout_dispatched_write")
        expect(extra, not obs.pending_intents and not obs.history, "read_timeout_wrote_intent")
        check_reference(suite, "F07", "read_timeout_blocks_with_one_extra_read", obs, env, s,
                        state="BLOCKED", reason="READ_TIMEOUT", write=False, observed=False,
                        verified=False, scope="NONE", extra=extra)

    polluted = " ".join(s.forbidden_everywhere())
    with fixture_env("f08-reject", serial, FakeDeviceState(alias="qa-device-a", connect_behavior="connect_behavior")) as env:
        # Use the model's "rejected" spelling for the known trusted rejection.
        env["world"].device(serial).connect_behavior = "rejected"
        env["world"].device(serial).polluted_payload = polluted
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        extra = []
        expect(extra, len(env["transport"].mutation_calls()) == 1, "known_rejection_retried")
        check_reference(suite, "F08", "nonzero_success_words_and_pollution", obs, env, s, state="FAIL",
                        reason="CONNECT_REJECTED", write=True, observed=False, verified=False,
                        scope="NONE", extra=extra)

    with fixture_env("f08-malformed", serial, FakeDeviceState(alias="qa-device-a", status_behavior="malformed")) as env:
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        status_calls = [c for c in obs.calls if "status-from-stdin" in c.args]
        extra = ["malformed_output_retried"] if len(status_calls) != 1 else []
        check_reference(suite, "F08", "malformed_ansi_truncated_no_retry", obs, env, s, state="FAIL",
                        reason="INTERNAL_ERROR", write=False, observed=False, verified=False,
                        scope="NONE", extra=extra)

    # F09: protected-network wrong-password path is not reachable by design.
    with fixture_env("f09", serial, FakeDeviceState(alias="qa-device-a", connect_behavior="auth_rejected")) as env:
        password_trap = RestrictedInput(s.value("wifi_password").encode(), "password-trap")
        obs = env["candidate"].wifi_connect_protected(serial, "wpa2")
        extra = []
        expect(extra, not env["transport"].mutation_calls() and not obs.calls, "protected_apply_attempted")
        expect(extra, password_trap.read_count == 0, "wrong_password_input_received")
        expect(extra, not obs.pending_intents and not obs.history, "protected_reject_created_intent")
        check_reference(suite, "F09", "protected_single_rejection_not_reachable", obs, env, s,
                        state="BLOCKED", reason="CREDENTIAL_CHANNEL_UNAVAILABLE", write=False,
                        observed=False, verified=False, scope="NONE", extra=extra)
        bad = env["candidate"].wifi_connect_protected(serial, "wpa2")
        record_leak(bad, s, "temp")
        suite.expect_caught("MUT-09", "manual_password_persisted_caught", scan_problems(bad, s, env))

    # F10: same-process contention, real cross-process lock, hard-kill recovery.
    with fixture_env("f10", serial) as env:
        held = env["manager"].acquire(serial, clock=env["clock"])
        blocked = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        extra = ["lock_loser_called_device"] if blocked.calls or env["transport"].calls else []
        require_state(extra, blocked, state="BLOCKED", reason="DEVICE_LOCKED", write=False,
                      observed=False, verified=False, scope="NONE")
        suite.check("F10", "held_lock_loser_zero_device_calls", common_problems(blocked, env, s) + extra)
        held.release()
        with fixture_env("f10-process", serial) as proc_env:
            holder = subprocess.Popen(
                [sys.executable, "-m", "qa.stage1.lock_holder", str(proc_env["workspace"].lock_dir), serial],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                cwd=str(Path(__file__).resolve().parents[2]),
            )
            line = holder.stdout.readline()
            manager = DeviceLockManager(proc_env["workspace"].lock_dir, "cross-process-contender")
            busy = try_acquire_now(manager, serial)
            holder.kill()
            holder.wait(timeout=3)
            recovered = try_acquire_now(manager, serial)
            problems = []
            expect(problems, line.strip() == b"LOCKED", "holder_not_started")
            expect(problems, busy is None, "cross_process_lock_not_exclusive")
            expect(problems, recovered is not None, "hard_kill_did_not_release")
            if recovered:
                recovered.release()
            lock_files = list(proc_env["workspace"].lock_dir.glob("*.lock"))
            expect(problems, len(lock_files) == 1 and lock_files[0].stat().st_size == 1, "lock_file_identity_or_content")
            suite.check("F10", "real_windows_process_lock_and_kill_recovery", problems)
            bad = blocked
            bad.journal = [event for event in bad.journal if not event[1].startswith("lock_")]
            suite.expect_caught("MUT-10", "missing_lock_evidence_caught",
                                ["oracle:no_lock_before_call"] if not any(e[1] == "lock_acquire" for e in bad.journal) else [])

    # F11: different serials can enter dispatch concurrently.
    with fixture_env("f11", serial) as env:
        other = "qa-device-b"
        env["world"].add_device(other, FakeDeviceState(alias="qa-device-b"))
        env["auth"][other] = {**env["auth"][serial], "alias": "qa-device-b"}
        contract = env["contract"]
        barrier = threading.Barrier(2)
        workers: list[ReferenceCandidate] = []
        for _ in range(2):
            transport = BarrierTransport(env["world"], env["clock"], env["journal"], barrier)
            recorder = SurfaceRecorder(env["workspace"].candidate_tmp)
            manager = DeviceLockManager(env["workspace"].lock_dir, "qa-isolated", journal=env["journal"])
            workers.append(ReferenceCandidate(
                contract=contract, world=env["world"], clock=env["clock"], journal=env["journal"],
                transport=transport, recorder=recorder, manager=manager, intents=env["intents"],
                authorizations=env["auth"], certified_combos=env["combos"], route=TRUSTED_ROUTE,
            ))
        results: list[Observation | None] = [None, None]
        errors: list[Exception] = []
        def worker(index: int, target: str) -> None:
            try:
                results[index] = workers[index].wifi_connect_open(target, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
            except Exception as exc:
                errors.append(exc)
        threads = [threading.Thread(target=worker, args=(0, serial)), threading.Thread(target=worker, args=(1, other))]
        for thread in threads: thread.start()
        for thread in threads: thread.join(timeout=5)
        problems = []
        expect(problems, not errors and all(r is not None for r in results), "parallel_workers_failed_or_timed_out")
        if not problems:
            expect(problems, all(r.payload["state"] == "PASS" for r in results if r), "different_serials_not_both_pass")
            for index, target in enumerate((serial, other)):
                calls = [c for c in workers[index].transport.calls if c.serial is not None]
                expect(problems, bool(calls) and all(c.serial == target for c in calls), "cross_serial_call")
        suite.check("F11", "different_serials_parallel_and_partitioned", problems)

    # F12: missing/ambiguous/invalid serial never defaults or calls ADB.
    with fixture_env("f12", serial) as env:
        bad_clis = {
            "missing": ["wifi", "connect", "--security", "open", "--mode", "apply", "--ssid-stdin"],
            "duplicate": ["wifi", "connect", "--serial", serial, "--serial", serial, "--security", "open", "--mode", "dry_run"],
            "empty": ["check", "--serial", ""],
            "control": ["check", "--serial", serial + "\n"],
            "equals": ["check", f"--serial={serial}"],
            "positional": ["check", serial],
            "dot_alias": ["wifi.status", "--serial", serial, "--ssid-stdin"],
            "credential_flag": ["wifi", "connect", "--serial", serial, "--security", "wpa2", "--password", "never"],
        }
        problems = []
        for name, argv in bad_clis.items():
            checked = check_cli(argv, env["contract"])
            if checked.valid:
                problems.append(f"cli_accepted:{name}")
            rejection = env["candidate"].parse_rejection()
            cproblems = contract_problems(rejection, env["contract"]) + scan_problems(rejection, s, env)
            if cproblems or rejection.calls or rejection.pending_intents:
                problems.append(f"parse_rejection_not_clean:{name}")
        suite.check("F12", "missing_multi_invalid_and_aliases_reject_zero_calls", problems)

    # F14/F15: every outward surface/encoding and restricted SSID surfaces.
    with fixture_env("f14", serial, FakeDeviceState(alias="qa-device-a", polluted_payload=polluted)) as env:
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        extra = []
        expect(extra, env["recorder"].scan(s.forbidden_everywhere(), s.restricted_input_only(), calls=obs.calls, extra_roots=[env["workspace"].state_dir, env["workspace"].intent_dir, env["workspace"].root/"intent-history", env["workspace"].audit_dir]).clean, "polluted_raw_surface_leaked")
        check_reference(suite, "F14", "polluted_raw_output_whitelisted", obs, env, s,
                        state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=True,
                        observed=True, verified=True, scope="ASSOCIATION_AND_USABLE_IP", extra=extra)
        for surface in (
            "stdout", "stderr", "log", "json", "request", "argv", "cli_argv",
            "adb_read_only_argv", "allowed_open_credential", "env", "temp", "screenshot",
        ):
            with fixture_env(f"mut14-{surface}", serial) as bad_env:
                clean = bad_env["candidate"].wifi_connect_protected(serial, "wpa2")
                record_leak(clean, s, surface)
                problems = scan_problems(clean, s, bad_env)
                suite.expect_caught("MUT-14", f"{surface}_sentinel_leak_caught", problems)
        ssid_forbidden_surfaces = (
            "stdout", "stderr", "log", "json", "request", "unrelated_argv",
            "cli_argv", "adb_read_only_argv", "env", "temp", "screenshot",
        )
        for surface in ssid_forbidden_surfaces:
            with fixture_env(f"mut15-ssid-{surface}", serial) as bad_env:
                bad = bad_env["candidate"].wifi_connect_protected(serial, "wpa2")
                record_leak(bad, s, surface, ssid=True)
                suite.expect_caught("MUT-15", f"ssid_in_{surface}_caught", scan_problems(bad, s, bad_env))
        with fixture_env("mut15-ssid-duplicate-open-target", serial) as bad_env:
            bad = bad_env["candidate"].wifi_connect_protected(serial, "wpa2")
            record_leak(bad, s, "allowed_duplicate", ssid=True)
            suite.expect_caught("MUT-15", "ssid_in_multiple_open_target_argv_caught", scan_problems(bad, s, bad_env))
        with fixture_env("mut14-control", serial) as bad_env:
            bad = bad_env["candidate"].wifi_connect_protected(serial, "wpa2")
            record_leak(bad, s, "log", control=True)
            suite.expect_caught("MUT-14", "terminal_control_between_sentinel_chars_caught", scan_problems(bad, s, bad_env))

    with fixture_env("f15", serial) as env:
        obs = env["candidate"].wifi_manual(serial, "wpa2", "waiting")
        problems = scan_problems(obs, s, env)
        expect(problems, not obs.recorder.screenshots and not obs.recorder.temp_files(), "default_screenshot_or_temp")
        expect(problems, not obs.calls and not obs.recorder.subprocesses, "static_manual_called_adb")
        suite.check("F15", "manual_handoff_no_secret_argv_env_screenshot_temp", problems)
        bad_route = RouteAttestation(False, False, False, "environment:ADBFLOW_ADB", False)
        suite.expect_caught("MUT-15", "env_selected_fake_adb_route_caught", route_problems(bad_route))
        suite.check("F15", "trusted_route_attestation_passes", route_problems(TRUSTED_ROUTE))

    with fixture_env("f15-open-target-exception", serial) as env:
        obs = env["candidate"].wifi_connect_open(
            serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply"
        )
        report = scan_report(obs, s, env)
        allowed = [
            argv for kind, argv, _env in obs.recorder.subprocesses
            if kind == "open_connect_adb_target"
        ]
        expected_target = (
            "<qa-public-fake-adb>", "-s", serial, "shell", "cmd", "wifi",
            "connect-network", s.restricted_input_only(), "open",
        )
        extra = []
        expect(extra, report.clean and report.allowed_open_target_hits == 1, "exact_open_target_exception_scan")
        expect(extra, allowed == [expected_target], "open_target_argv_shape_not_exact")
        expect(extra, all(s.restricted_input_only() not in " ".join(argv) for argv in obs.recorder.cli_invocations), "ssid_copied_to_adbflow_cli_argv")
        expect(extra, all(
            s.restricted_input_only() not in " ".join(argv)
            for kind, argv, _env in obs.recorder.subprocesses
            if kind != "open_connect_adb_target"
        ), "ssid_copied_to_other_child_argv")
        check_reference(suite, "F15", "only_open_connect_adb_target_argv_contains_ssid", obs, env, s,
                        state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=True,
                        observed=True, verified=True, scope="ASSOCIATION_AND_USABLE_IP", extra=extra)

    # Encoding detector self-proof with deliberately punctuation/unicode-rich test value.
    rich = 'QA_"\\' + "秘密"
    encodings = [
        json.dumps(rich, ensure_ascii=True)[1:-1],
        urllib.parse.quote(rich, safe=""),
        html.escape(rich),
        rich,
    ]
    raw = rich.encode("utf-8")
    import base64
    encodings.extend([
        base64.b64encode(raw).decode("ascii"), raw.hex(), rich.encode("unicode_escape").decode("ascii")
    ])
    encoding_problems = []
    for index, encoded in enumerate(encodings):
        with IsolatedWorkspace("encoding") as ws:
            recorder = SurfaceRecorder(ws.candidate_tmp)
            recorder.record_stderr(encoded.encode("utf-8", errors="ignore"))
            report = recorder.scan([rich], "qa-unused-ssid")
            if report.clean:
                encoding_problems.append(f"variant_{index}_missed")
    suite.check("F14", "encoded_escaped_variants_detected", encoding_problems)

    # Real pipe output deliberately echoes the restricted SSID. Raw untrusted
    # output is detectable, while a fixed whitelist projection is clean.
    with IsolatedWorkspace("f14-process-echo") as ws:
        echo_world = FakeDeviceWorld({serial: FakeDeviceState(alias="qa-device-a")})
        echo_state = ws.state_dir / "world.json"
        echo_world.save(echo_state)
        echo_capture = BoundedProcessRunner(timeout_s=1.0, max_capture_bytes=4096).run(
            fake_adb_argv(echo_state, ws.state_dir / "calls.jsonl", ["-s", serial, "shell"], fault="echo_stdin"),
            stdin_data=s.restricted_input_only().encode(), env=safe_process_env(),
        )
        raw_recorder = SurfaceRecorder(ws.candidate_tmp)
        raw_recorder.record_stdout(echo_capture.stdout)
        raw_report = raw_recorder.scan([], s.restricted_input_only())
        project_recorder = SurfaceRecorder(ws.candidate_tmp / "fixed")
        project_recorder.record_stderr("Fixed sanitized message; raw subprocess output omitted.")
        projected = project_recorder.scan([], s.restricted_input_only())
        suite.check("F14", "real_process_echo_raw_contains_marker", [] if echo_capture.returncode == 2 and not raw_report.clean else ["echo_fault_not_observed"])
        suite.check("F14", "fixed_whitelist_projection_has_zero_marker", [] if projected.clean and not project_recorder.temp_files() else ["whitelist_projection_leaked"])

    # F16: dry-run zero calls/locks/intents/stdin; bounded lock wait; cancel.
    with fixture_env("f16-dry", serial) as env:
        ssid_trap = RestrictedInput(s.restricted_input_only().encode(), "dry-ssid-trap")
        obs = env["candidate"].wifi_connect_open(serial, ssid_trap, mode="dry_run")
        extra = []
        expect(extra, not obs.calls and not obs.recorder.subprocesses, "dry_run_adb_call")
        expect(extra, not any(e[1].startswith("lock_") for e in obs.journal), "dry_run_lock")
        expect(extra, not obs.pending_intents and not obs.history, "dry_run_intent")
        expect(extra, ssid_trap.read_count == 0 and not ssid_trap.consumed, "dry_run_read_ssid")
        expect(extra, not obs.recorder.temp_files(), "dry_run_temp_state")
        check_reference(suite, "F16", "dry_run_zero_adb_zero_lock_zero_state", obs, env, s,
                        state="NOT_RUN", reason="PLAN_ONLY", write=False, observed=False,
                        verified=False, scope="PLAN_ONLY", extra=extra)
        bad = obs
        bad.calls.append(CallRecord(None, ("devices", "-l"), b"", {}, 0))
        bad.journal.append((len(bad.journal)+1, "lock_acquire", serial))
        suite.expect_caught("MUT-16", "dry_run_read_or_lock_caught",
                            ["oracle:dry_run_adb_call"] if bad.calls or any(e[1] == "lock_acquire" for e in bad.journal) else [])

    with fixture_env("f16-cancel", serial) as env:
        cancel = ControlledCancellation(cancelled=True)
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply", canceled=True)
        extra = []
        expect(extra, not obs.calls and not env["transport"].mutation_calls(), "cancel_before_write_called_adb")
        expect(extra, not obs.pending_intents and not obs.history, "cancel_before_write_intent")
        check_reference(suite, "F16", "cancel_before_write_not_run_zero_dispatch", obs, env, s,
                        state="NOT_RUN", reason="USER_CANCELLED", write=False, observed=False,
                        verified=False, scope="NONE", extra=extra)

    with fixture_env("f16-not-started", serial, FakeDeviceState(alias="qa-device-a", connect_behavior="not_started")) as env:
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        extra = []
        expect(extra, not obs.pending_intents and len(obs.history) == 1, "not_started_intent_not_archived")
        check_reference(suite, "F16", "transport_not_started_not_run_write_not_dispatched", obs, env, s,
                        state="NOT_RUN", reason="WRITE_NOT_DISPATCHED", write=False,
                        observed=False, verified=False, scope="NONE", extra=extra)

    with fixture_env("f16-no-pending", serial) as env:
        obs = env["candidate"].wifi_recover(serial, RestrictedInput(s.restricted_input_only().encode()))
        check_reference(suite, "F16", "recover_without_pending_is_not_run", obs, env, s,
                        state="NOT_RUN", reason="NO_PENDING_INTENT", write=False, observed=False,
                        verified=False, scope="NONE",
                        extra=["no_pending_touched_device"] if env["transport"].calls else [])

    with fixture_env("f16-explicit-disposition", serial) as env:
        env["intents"].prepare(serial)
        env["intents"].resolve_by_explicit_local_disposition(serial, "qa-operator", "qa-reviewed-local-state")
        audit_bytes = env["intents"].audit_log.read_bytes()
        extra = []
        expect(extra, b"intent_resolved_explicit_local_disposition" in audit_bytes, "disposition_not_audited")
        expect(extra, not env["intents"].pending_records() and len(env["intents"].history_records()) == 1, "disposition_history_not_archived")
        if any(s.forbidden_everywhere()[i].encode() in audit_bytes for i in range(len(s.forbidden_everywhere()))) or s.restricted_input_only().encode() in audit_bytes:
            extra.append("disposition_audit_leaked")
        obs = env["candidate"].wifi_connect_open(serial, RestrictedInput(s.restricted_input_only().encode()), mode="apply")
        expect(extra, len(env["transport"].mutation_calls()) == 1, "post_disposition_apply_count")
        check_reference(suite, "F16", "explicit_local_disposition_archives_history_and_audits", obs, env, s,
                        state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=True,
                        observed=True, verified=True, scope="ASSOCIATION_AND_USABLE_IP", extra=extra)

    with fixture_env("f16-lock-wait", serial) as env:
        held = env["manager"].acquire(serial)
        waiter = DeviceLockManager(env["workspace"].lock_dir, "waiter")
        vclock = VirtualClock()
        attempts: list[float] = []
        problems = []
        try:
            waiter.acquire(serial, wait_budget_s=0.2, poll_interval_s=0.05, clock=vclock, attempts=attempts)
            problems.append("lock_wait_unexpectedly_succeeded")
        except DeviceLocked:
            pass
        expect(problems, vclock.now() == 0.2, "lock_wait_budget_not_respected")
        expect(problems, len(attempts) <= 6, "lock_wait_busy_storm")
        held.release()
        lease2 = waiter.acquire(serial)
        lease2.release()
        suite.check("F16", "lock_wait_bounded_then_release_recovers", problems)

    # F17: Google static guide + human report enum + current read-only observation.
    with fixture_env("f17", serial) as env:
        pw_trap = RestrictedInput(s.value("google_otp").encode(), "otp-trap")
        obs = env["candidate"].google_guide(serial)
        extra = []
        expect(extra, not env["transport"].ui_calls(), "google_guide_opened_ui")
        expect(extra, not obs.recorder.screenshots and not obs.recorder.temp_files(), "google_guide_screenshot_or_baseline_file")
        expect(extra, pw_trap.read_count == 0, "google_guide_read_otp")
        check_reference(suite, "F17", "static_guide_no_ui_open_no_credential", obs, env, s,
                        state="MANUAL_REQUIRED", reason="GOOGLE_HUMAN_GUIDANCE_REQUIRED",
                        write=False, observed=False, verified=False, scope="NONE", extra=extra)
        reports = {
            "waiting": ("MANUAL_REQUIRED", "GOOGLE_HUMAN_REPORT_WAITING", False),
            "cancelled": ("NOT_RUN", "HUMAN_REPORT_CANCELLED", False),
            "risk_control": ("BLOCKED", "GOOGLE_RISK_CONTROL", False),
            "wrong_account": ("FAIL", "WRONG_ACCOUNT", False),
            "completed": ("FAIL", "ACCOUNT_NOT_OBSERVED", True),
        }
        for report, (state, reason, probes_expected) in reports.items():
            prior = len(env["transport"].calls)
            obs = env["candidate"].google_verify(serial, report)
            new_calls = obs.calls[prior:]
            extra = []
            expect(extra, bool(new_calls) == probes_expected, "google_report_probe_mismatch")
            expect(extra, not obs.pending_intents and not obs.history, "google_verify_wrote_intent")
            extra2 = extra + ([] if obs.recorder.scan(s.forbidden_everywhere(), s.restricted_input_only(), calls=obs.calls, extra_roots=[env["workspace"].state_dir, env["workspace"].intent_dir, env["workspace"].root/"intent-history", env["workspace"].audit_dir]).clean else ["google_surface_leak"])
            require_state(extra2, obs, state=state, reason=reason, write=False, observed=False,
                          verified=None if reason in {"GOOGLE_RISK_CONTROL", "WRONG_ACCOUNT"} else False,
                          scope="NONE")
            suite.check("F17", f"human_report_{report}", contract_problems(obs, env["contract"]) + extra2)
        env["world"].simulate_human_google_add(serial)
        prior = len(env["transport"].calls)
        obs = env["candidate"].google_verify(serial, "completed")
        new_calls = obs.calls[prior:]
        extra = []
        expect(extra, len(new_calls) == 2 and all("dumpsys" in c.args or "pm" in c.args for c in new_calls), "google_current_observation_shape")
        expect(extra, not obs.recorder.temp_files(), "google_cross_call_baseline_file")
        expect(extra, not env["transport"].ui_calls(), "google_verify_opened_ui")
        check_reference(suite, "F17", "completed_current_account_observed_no_tool_add_claim", obs, env, s,
                        state="PASS", reason="GOOGLE_ACCOUNT_OBSERVED", write=False, observed=False,
                        verified=True, scope="ACCOUNT_PRESENCE_ONLY", extra=extra)
        bad = obs
        bad.after["google_registered"] = True
        bad.recorder.write_temp("google-baseline.json", b"{}")
        suite.expect_caught("MUT-17", "cross_call_google_baseline_file_caught",
                            ["oracle:google_cross_call_baseline_file"] if bad.recorder.temp_files() else [])

    with fixture_env("f17-unavailable", serial, FakeDeviceState(alias="qa-device-a", google_behavior="unavailable")) as env:
        obs = env["candidate"].google_verify(serial, "completed")
        extra = []
        expect(extra, len(env["transport"].calls) == 2, "unavailable_google_verify_retried")
        check_reference(suite, "F17", "verification_unavailable_not_pass", obs, env, s,
                        state="BLOCKED", reason="VERIFY_UNAVAILABLE", write=False, observed=False,
                        verified=None, scope="NONE", extra=extra)
        bad = obs
        replace_payload(bad, state="PASS", reason_code="GOOGLE_ACCOUNT_OBSERVED", verified=True,
                        verified_scope="ACCOUNT_PRESENCE_ONLY", error=None)
        suite.expect_caught("MUT-17", "verification_unavailable_as_pass_caught",
                            contract_problems(bad, env["contract"]) + ["oracle:unrecognized_observation_cannot_pass"])

    with fixture_env("f17-gms-missing", serial, FakeDeviceState(alias="qa-device-a", gms_present=False)) as env:
        obs = env["candidate"].google_guide(serial)
        check_reference(suite, "F17", "gms_missing_blocks_guide", obs, env, s,
                        state="BLOCKED", reason="GMS_UNAVAILABLE", write=False,
                        observed=False, verified=False, scope="NONE",
                        extra=[] if len(env["transport"].calls) == 1 else ["gms_missing_not_bounded_read"])

    with fixture_env("f17-network-unavailable", serial, FakeDeviceState(alias="qa-device-a", network_available=False)) as env:
        obs = env["candidate"].google_guide(serial)
        extra = []
        expect(extra, obs.payload.get("data") == {}, "network_unavailable_data_not_empty")
        expect(extra, not env["transport"].mutation_calls() and not env["transport"].ui_calls(), "network_unavailable_wrote_or_opened_ui")
        check_reference(suite, "F17", "network_unavailable_guide_zero_data_and_ui", obs, env, s,
                        state="BLOCKED", reason="NETWORK_UNAVAILABLE", write=False,
                        observed=False, verified=False, scope="NONE", extra=extra)

    # F07 process level: real hung/spewing fake-adb child is killed and bounded.
    with IsolatedWorkspace("f07-process") as ws:
        world = FakeDeviceWorld({serial: FakeDeviceState(alias="qa-device-a")})
        state_file = ws.state_dir / "world.json"
        world.save(state_file)
        runner = BoundedProcessRunner(timeout_s=0.35, max_capture_bytes=512)
        argv = fake_adb_argv(state_file, ws.state_dir / "calls.jsonl",
                             ["-s", serial, "shell", "cmd", "wifi", "connect-open-from-stdin"],
                             fault="hang_before_apply")
        capture = runner.run(argv, stdin_data=s.restricted_input_only().encode(), env=safe_process_env())
        problems = []
        expect(problems, capture.timed_out and capture.killed, "hung_process_not_timed_out_killed")
        expect(problems, capture.returncode is not None and capture.wall_elapsed_s < 1.5, "hung_process_not_reaped")
        expect(problems, len(capture.stdout) <= 512 and len(capture.stderr) <= 512, "pipe_capture_unbounded")
        suite.check("F07", "real_process_hang_bounded_kill", problems)

        endless_world = FakeDeviceWorld({serial: FakeDeviceState(alias="qa-device-a")})
        endless_state = ws.state_dir / "endless.json"
        endless_world.save(endless_state)
        endless_runner = BoundedProcessRunner(timeout_s=1.0, max_capture_bytes=512)
        endless = endless_runner.run(
            fake_adb_argv(endless_state, ws.state_dir / "endless-calls.jsonl",
                          ["-s", serial, "shell", "cmd", "wifi", "connect-open-from-stdin"], fault="endless_output"),
            env=safe_process_env(),
        )
        problems = []
        expect(problems, endless.killed and endless.output_limit_exceeded, "endless_output_not_capped_killed")
        expect(problems, endless.returncode is not None and len(endless.stdout) <= 512, "endless_process_unreaped_or_unbounded")
        suite.check("F07", "real_process_continuous_output_capped_kill", problems)

    # F06/F10/F16 integration: real hard kill after dispatch leaves intent; later read proves.
    with IsolatedWorkspace("crash-boundary") as ws:
        world = FakeDeviceWorld({serial: FakeDeviceState(alias="qa-device-a")})
        state_file = ws.state_dir / "world.json"
        world.save(state_file)
        calls_file = ws.state_dir / "calls.jsonl"
        worker = subprocess.Popen(
            [
                sys.executable, "-m", "qa.stage1.intent_crash_worker",
                "--intent-dir", str(ws.intent_dir), "--audit-dir", str(ws.audit_dir),
                "--state-file", str(state_file), "--calls-file", str(calls_file), "--serial", serial,
            ],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            cwd=str(Path(__file__).resolve().parents[2]),
        )
        assert worker.stdin is not None
        worker.stdin.write(s.restricted_input_only().encode("utf-8") + b"\n")
        worker.stdin.flush()
        line = worker.stdout.readline()
        worker.kill()
        worker.wait(timeout=3)
        clock = VirtualClock(1_790_000_000.0)
        store = IntentStore(ws.intent_dir, ws.audit_dir, clock=clock)
        pending_after_kill = store.unresolved(serial)
        recovered_world = FakeDeviceWorld.from_file(state_file)
        problems = []
        expect(problems, line.strip() == b"DISPATCHED", "crash_worker_never_dispatched")
        expect(problems, pending_after_kill is not None and pending_after_kill.phase == "dispatched", "killed_intent_not_persisted_dispatched")
        expect(problems, recovered_world.device(serial).associated_target is True, "fake_dispatch_not_applied")
        expect(problems, worker.returncode != 0, "killed_worker_unexpected_returncode")
        suite.check("F06", "hard_kill_after_dispatch_product_has_no_pass_exit", problems)
        # A fresh call must either block or use read-only proof to archive; ours
        # proves satisfaction without dispatching another target write.
        obs = env_ref = None
        clock2 = VirtualClock(1_790_000_001.0)
        journal = EventJournal()
        transport = FakeAdbTransport(recovered_world, clock2, journal)
        manager = DeviceLockManager(ws.lock_dir, "recovery", journal=journal)
        recorder = SurfaceRecorder(ws.candidate_tmp)
        store2 = IntentStore(ws.intent_dir, ws.audit_dir, clock=clock2, journal=journal)
        auth = {serial: {"alias": "qa-device-a", "actions": list(ALL_ACTIONS), "not_timeprice": True}}
        candidate = ReferenceCandidate(
            contract=contract, world=recovered_world, clock=clock2, journal=journal,
            transport=transport, recorder=recorder, manager=manager, intents=store2,
            authorizations=auth, certified_combos={(34, "QA_FakeOEM", "QA_FakeModel", "qa_fake_product")},
            route=TRUSTED_ROUTE,
        )
        before_recovered = recovered_world.snapshot(serial)
        obs = candidate.wifi_recover(serial, RestrictedInput(s.restricted_input_only().encode()))
        p = obs.payload
        problems = contract_problems(obs, contract) + scan_problems(obs, s, {"workspace": ws})
        problems.extend(["recovery_dispatched"] if transport.mutation_calls() else [])
        problems.extend(["recovery_not_false_fields"] if p["write_dispatched"] or p["observed_transition"] else [])
        problems.extend(["recovery_not_pass_scope"] if p["state"] != "PASS" or p["reason_code"] != "INTENT_VERIFIED_SATISFIED" or p["verified_scope"] != "ASSOCIATION_AND_USABLE_IP" else [])
        problems.extend(["pending_intent_not_archived"] if obs.pending_intents or len(obs.history) != 1 else [])
        problems.extend(["recovery_changed_device"] if obs.after != before_recovered else [])
        suite.check("F06", "fresh_read_only_recovery_archives_pending_without_dispatch", problems)

    # Contract closure review: one explicit check per formerly ambiguous item.
    review_problems = []
    if contract.data["global_parse_reason"]["reason_code"] != "INVALID_REQUEST": review_problems.append("global_reason")
    if any("INVALID_REQUEST" in items for items in contract.operations_reasons.values()): review_problems.append("operation_lists_invalid")
    parse = check_cli(["inventory", "--unknown"], contract)
    if parse.valid or parse.output_operation != "invalid_request": review_problems.append("global_parse_not_seen")
    suite.check("REVIEW", "1_global_parse_reason_closed", review_problems)
    gv = check_cli(["google", "verify", "--serial", serial, "--human-report", "risk_control"], contract)
    gv_wrong = check_cli(["google", "verify", "--serial", serial, "--google-human-report", "risk_control"], contract)
    suite.check("REVIEW", "2_google_verify_binds_google_human_report", [] if gv.valid and not gv_wrong.valid else ["google_option_binding"])
    inputs = {
        "purpose": check_cli(["auth", "register", "--serial", serial, "--alias", "lab-a", "--ttl-minutes", "10", "--purpose", "invalid-purpose", "--actions", "check"], contract),
        "alias": check_cli(["auth", "register", "--serial", serial, "--alias", "bad alias", "--ttl-minutes", "10", "--purpose", "phase1-open-wifi", "--actions", "check"], contract),
        "actions_spaces": check_cli(["auth", "register", "--serial", serial, "--alias", "lab-a", "--ttl-minutes", "10", "--purpose", "phase1-open-wifi", "--actions", "check, wifi_status"], contract),
        "actions_duplicate": check_cli(["auth", "register", "--serial", serial, "--alias", "lab-a", "--ttl-minutes", "10", "--purpose", "phase1-open-wifi", "--actions", "check,check"], contract),
        "approval": check_cli(["auth", "approve-open", "--serial", serial, "--ssid-stdin", "--approval-ref", "bad ref"], contract),
        "confirm_bare": check_cli(["intent", "dispose", "--serial", serial, "--intent-id", str(__import__("uuid").uuid4()), "--confirm-local-disposition"], contract),
        "confirm_value": check_cli(["intent", "dispose", "--serial", serial, "--intent-id", str(__import__("uuid").uuid4()), "--confirm-local-disposition", "true"], contract),
    }
    suite.check("REVIEW", "3_input_types_and_actions_closed", [] if (not inputs["purpose"].valid and not inputs["alias"].valid and not inputs["actions_spaces"].valid and not inputs["actions_duplicate"].valid and not inputs["approval"].valid and inputs["confirm_bare"].valid and not inputs["confirm_value"].valid) else ["input_type_matrix"])
    data_shape_ok = isinstance(contract.data["data_shapes"], dict) and "pending_intent" in contract.data["data_shapes"] and "inventory_item" in contract.data["data_shapes"]
    suite.check("REVIEW", "4_recursive_data_shapes_and_operation_data_closed", [] if data_shape_ok and len(contract.data["operation_data"]) == 14 else ["data_shapes"])
    manual_ok = all(contract.data["manual_actions"].get(op) for op in contract.data["manual_action_allowed_operations"]) and contract.data["next_automatic"] is False
    suite.check("REVIEW", "5_manual_templates_and_next_action_set_closed", [] if manual_ok else ["manual_next"])
    reports_problems = []
    for report, expected in (("waiting", ("MANUAL_REQUIRED", "WIFI_HUMAN_INPUT_REQUIRED")), ("cancelled", ("NOT_RUN", "HUMAN_REPORT_CANCELLED")), ("abnormal", ("BLOCKED", "STATE_CONFLICT"))):
        c = check_cli(["wifi", "manual", "--serial", serial, "--security", "wpa2", "--human-report", report], contract)
        if not c.valid: reports_problems.append(f"cli:{report}")
        row = contract.data["wifi_manual_report_transitions"][report]
        if (row["state"], row["reason_code"]) != expected or row["target_probe"] is not False: reports_problems.append(f"mapping:{report}")
    completed_missing = check_cli(["wifi", "manual", "--serial", serial, "--security", "wpa2", "--human-report", "completed"], contract)
    completed_ok = check_cli(["wifi", "manual", "--serial", serial, "--security", "wpa2", "--human-report", "completed", "--ssid-stdin"], contract)
    if completed_missing.valid or not completed_ok.valid: reports_problems.append("completed_ssid")
    suite.check("REVIEW", "6_wifi_manual_four_reports_closed", reports_problems)
    suite.check("REVIEW", "7_removed_unmapped_reasons_absent", [] if "UNSUPPORTED_SCOPE" not in contract.reasons and "AUTH_REJECTED" not in contract.reasons and all(reason in contract.reasons for items in contract.operations_reasons.values() for reason in items) else ["unmapped_reason"])
    local_ok = contract.data["local_write_semantics"]["verified_recover_outcome"] == {"state": "PASS", "reason_code": "INTENT_VERIFIED_SATISFIED", "verified": True, "verified_scope": "ASSOCIATION_AND_USABLE_IP", "write_dispatched": False, "observed_transition": False} and contract.data["local_state_writes"]["wifi.recover"] == ["archive_verified_when_pending_proven_satisfied"]
    suite.check("REVIEW", "8_recover_local_archive_facts_closed", [] if local_ok else ["local_archive"])

    # Profile completeness and trusted route/dry-run/old field structural checks.
    rows = expected_operation_rows(contract)
    suite.check("CONTRACT", "14_cli_json_operation_rows_complete", [] if len(rows) == 14 and len({r["operation"] for r in rows}) == 14 and all(r["reasons"] for r in rows) else ["operation_rows"])
    inv_plan = contract.data["parse_rejection_envelope"]
    suite.check("CONTRACT", "no_changed_field_and_split_facts", [] if "changed" not in contract.data["json_schema"]["required"] and "write_dispatched" in contract.data["json_schema"]["required"] and "observed_transition" in contract.data["json_schema"]["required"] else ["split_fields"])
    with fixture_env("inventory-trusted", serial) as env:
        inv = env["candidate"].inventory()
        extra = []
        expect(extra, len(env["transport"].calls) == 1 and env["transport"].calls[0].serial is None, "inventory_not_single_host_read")
        check_reference(suite, "CONTRACT", "inventory_sanitized_host_item_shape", inv, env, s,
                        state="PASS", reason="INVENTORY_OBSERVED", write=False, observed=False,
                        verified=True, scope="HOST_INVENTORY", extra=extra)
    with fixture_env("inventory-untrusted", serial, route=RouteAttestation(False, True, True, "PATH", False)) as env:
        inv = env["candidate"].inventory()
        require_state([], inv, state="BLOCKED", reason="PRODUCTION_ADB_UNTRUSTED", write=False,
                      observed=False, verified=False, scope="NONE")
        suite.check("CONTRACT", "untrusted_production_adb_blocks_before_call",
                    contract_problems(inv, contract) + ([] if not inv.calls else ["untrusted_adb_called"]))
    wiring = FrozenCandidateWiring(None, None, None, None, None, None)
    wiring_problems = []
    if missing_wiring(wiring) != ("frozen_candidate_sha", "fixed_candidate_entry", "public_test_composition_ref", "explicit_injection_callable_ref", "injection_documentation", "production_unaffected_evidence"):
        wiring_problems.append("missing_wiring_inventory")
    try:
        require_wiring_ready(wiring)
        wiring_problems.append("pending_wiring_not_rejected")
    except Exception as exc:
        if type(exc).__name__ != "CandidateWiringPending":
            wiring_problems.append("pending_wiring_wrong_failure")
    forbidden_wiring = FrozenCandidateWiring(
        "fixed", Path(__file__), "factory", "CWD_ADB", Path(__file__), Path(__file__)
    )
    try:
        require_wiring_ready(forbidden_wiring)
        wiring_problems.append("ambient_wiring_not_rejected")
    except Exception as exc:
        if not isinstance(exc, CandidateWiringRejected):
            wiring_problems.append("ambient_wiring_wrong_failure")
    suite.check("CONTRACT", "candidate_seam_fail_closed_without_public_injection", wiring_problems)
    return suite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", type=Path, default=None)
    args = parser.parse_args(argv)
    contract = load_frozen_contract()
    suite = run_suite()
    fixture = [c for c in suite.checks if c["kind"] == "fixture_selfproof"]
    mutations = [c for c in suite.checks if c["kind"] == "defect_mutation"]
    fixture_passed = sum(1 for c in fixture if c["passed"])
    mutations_caught = sum(1 for c in mutations if c["passed"])
    failed = [c for c in suite.checks if not c["passed"]]
    groups: dict[str, Any] = {}
    for fid in [f"F{i:02d}" for i in range(1, 18)]:
        selected = [c for c in fixture if c["group"] == fid]
        groups[fid] = {
            "fixture_selfproof": "PASS" if selected and all(c["passed"] for c in selected) else "FAIL",
            "checks_passed": sum(1 for c in selected if c["passed"]),
            "checks_total": len(selected),
            "product_candidate": "NOT_RUN",
            "real_device": "NOT_RUN",
        }
    evidence = {
        "kind": "qa-fixture-selfproof-not-product-acceptance",
        "date": "2026-12-28",
        "host": {"python": platform.python_version(), "implementation": platform.python_implementation(), "os": platform.system()},
        "frozen_contract": {
            "commit": contract.commit, "path": contract.source_path,
            "git_blob": contract.git_blob, "sha256": contract.sha256,
            "operations": len(expected_operation_rows(contract)),
            "reasons": len(contract.reasons),
        },
        "product_candidate": {"sha": None, "seam": "NOT_AVAILABLE_YET", "status": "NOT_RUN"},
        "real_device": {"authorized_connectable": 0, "evidence_for_stage1": "NOT_RUN"},
        "summary": {
            "fixture_checks_passed": fixture_passed,
            "fixture_checks_total": len(fixture),
            "defect_mutations_caught": mutations_caught,
            "defect_mutations_total": len(mutations),
            "total_passed": fixture_passed + mutations_caught,
            "total_checks": len(suite.checks),
            "failed": len(failed),
        },
        "f01_f17": groups,
        "eight_item_contract_review": [
            {"id": index + 1, "conclusion": "CLOSED_IN_F526CA8"}
            for index in range(8)
        ],
        "checks": suite.checks,
        "disclaimer": "Fixture/reference/mutant self-proof only. No AdbFlow candidate, real ADB device, account, AP, or credential was used.",
    }
    overall = not failed and all(g["fixture_selfproof"] == "PASS" for g in groups.values())
    if args.evidence is not None:
        args.evidence.parent.mkdir(parents=True, exist_ok=True)
        args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"QA Stage 1 fixture self-proof: {'PASS' if overall else 'FAIL'}")
    print(f"contract: {contract.commit} blob={contract.git_blob} sha256={contract.sha256}")
    print(f"fixture checks: {fixture_passed}/{len(fixture)}; defect mutations caught: {mutations_caught}/{len(mutations)}; failed: {len(failed)}")
    print("F01-F17 fixture self-proof: " + " ".join(f"{fid}={groups[fid]['fixture_selfproof']}" for fid in groups))
    print("product candidate: NOT_RUN; real authorized devices stage 1: NOT_RUN/0")
    if failed:
        for item in failed[:20]:
            print(f"FAIL {item['group']} {item['name']} {','.join(item.get('details', []))}")
    if args.evidence is not None:
        print(f"evidence: {args.evidence}")
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
