"""Stable case matrix, expected invariants, and contract-grounded predicates."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import fixtures as fx


@dataclass(frozen=True)
class CaseSpec:
    case_id: str
    title: str
    mapping: dict[str, Any]
    broken_invariant: str
    baseline_prediction: str  # "violation" or "pass"
    roles: tuple[str, ...]
    barrier: dict[str, Any]
    schedule: tuple[str, ...]
    injection_point: str
    severity_hint: str
    loop_count: int = 1


def _map_b3() -> dict[str, Any]:
    return {"primary": "B3", "b3": True, "b4": False, "adjacent": [], "label": "B3"}


def _map_b4() -> dict[str, Any]:
    return {"primary": "B4", "b3": False, "b4": True, "adjacent": [], "label": "B4"}


def _map_adjacent(*labels: str, focus: str) -> dict[str, Any]:
    return {"primary": None, "b3": False, "b4": False, "adjacent": list(labels), "label": focus}


SEED_METADATA = {
    "fixture_seed": fx.FIXED_SEED_HEX,
    "synthetic_fixture_only": True,
    "product_uuid4_normalized_as": "<uuid4>",
    "wall_clock": "fixed:2026-12-28T00:00:00Z",
    "random_scheduling_decisions": False,
}

BARRIER_TIMEOUT_MS = 20000

SPECS: dict[str, CaseSpec] = {
    "RT-B3-001": CaseSpec(
        "RT-B3-001", "approve-open read-modify-write loses a committed revoke",
        _map_b3(),
        "A completed revoke must not be overwritten by a stale concurrent approve-open record; revoked authorization must continue to deny open-network apply.",
        "violation", ("approver", "revoker"),
        {"mechanism": "real-subprocess stdin/stdout gate in SecureStateRoot.atomic_json", "points": ["approver paused after read, before auth JSON replace", "revoker commits while approver paused"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("approver reads active record", "revoker commits revoked_at", "approver writes stale non-revoked record", "observed final auth decision"),
        "SecureStateRoot.atomic_json hook on approver auth record write",
        "P0 authorization resurrection/lost revoke",
    ),
    "RT-B3-002": CaseSpec(
        "RT-B3-002", "two concurrent approve-open calls lose one approval",
        _map_b3(),
        "Two completed open-network approvals for distinct SSIDs must both survive; an auth read-modify-write must be linearized under a canonical device lock or epoch transaction.",
        "violation", ("approver-one", "approver-two"),
        {"mechanism": "two real subprocesses paused before auth JSON replace", "points": ["both approve-open calls read the same pre-state", "primary write commits", "secondary stale write overwrites it"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("both approvers read empty approvals", "primary writes its approval", "secondary writes stale snapshot", "inspect final approval refs/digest count"),
        "SecureStateRoot.atomic_json hooks in both approver workers",
        "P0 lost approval update",
    ),
    "RT-B3-003": CaseSpec(
        "RT-B3-003", "revoke commits after apply final check and before Popen dispatch",
        _map_b3(),
        "If revoke commits after the apply final authorization check and before the mutation call, the apply must not dispatch; auth and dispatch must share a canonical lock or epoch.",
        "violation", ("apply", "revoker"),
        {"mechanism": "apply worker paused in IntentStore.arm after final allows_open check; revoker commits before go", "points": ["apply holds canonical OS lock", "revoker completes without waiting", "apply resumes and calls fake connect-network"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("apply final check passes while lock held", "auth.revoke commits", "controller sends go", "apply arms intent and dispatches mutation"),
        "IntentStore.arm hook after final auth check and before mutation",
        "P0 dispatch after revoke commit",
    ),
    "RT-B3-004": CaseSpec(
        "RT-B3-004", "register replaces authorization epoch after apply final check",
        _map_b3(),
        "A new auth.register record removing wifi_open_apply and approvals must not commit while an apply holds the canonical device lock and then observe a dispatch from the old authorization epoch.",
        "violation", ("apply", "registerer"),
        {"mechanism": "apply worker paused before armed-intent persist; registerer commits replacement authorization before go", "points": ["apply final check on old epoch", "register writes new epoch with only check action", "apply resumes and mutates"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("apply holds lock and passes final check", "auth.register commits reduced actions", "controller sends go", "apply dispatches under stale authorization"),
        "IntentStore.arm hook after final auth check and before mutation",
        "P0 register/apply epoch race",
    ),
    "RT-B3-005": CaseSpec(
        "RT-B3-005", "expired authorization at connect entry sends zero mutations",
        _map_b3(),
        "An expired authorization must block wifi.connect with zero external mutation and no pending intent.",
        "pass", ("connect-expired",),
        {"mechanism": "fixed clock advanced 120 seconds past one-minute TTL before apply", "points": ["authorization expiry check before trust/transport"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed one-minute TTL and approval", "advance fixed clock", "run wifi.connect apply", "inspect transport journals"),
        "real fixed-clock expiry, no fault injection",
        "B3 positive control",
    ),
    "RT-B3-006": CaseSpec(
        "RT-B3-006", "revoked authorization at connect entry sends zero mutations",
        _map_b3(),
        "A committed revoke before connect entry must block wifi.connect with zero external mutation and no pending intent.",
        "pass", ("connect-revoked",),
        {"mechanism": "auth.revoke commits before wifi.connect process starts", "points": ["revoked decision before trust/transport"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed active auth and approval", "commit local revoke", "run wifi.connect apply", "inspect transport journals"),
        "real sequential revoke then apply, no fault injection",
        "B3 positive control",
    ),
    "RT-B3-007": CaseSpec(
        "RT-B3-007", "offline target during identity preflight sends zero mutations",
        _map_b3(),
        "An offline/disconnected target must stop before mutation with zero connect-network calls and no armed intent.",
        "pass", ("connect-offline",),
        {"mechanism": "injected transport returns LAUNCH_ERROR for target reads", "points": ["get-state read retry once then TRANSPORT_DISCONNECTED"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed active auth and approval", "run apply with offline fake transport", "inspect mutation/pending journals"),
        "injected offline transport (all default reads LAUNCH_ERROR)",
        "B3 positive control",
    ),
    "RT-B3-008": CaseSpec(
        "RT-B3-008", "cross-process canonical OS lock serializes same-device apply",
        _map_b3(),
        "Two local processes applying to the same canonical device must not both dispatch: the later contender must be DEVICE_LOCKED with zero mutation, leaving exactly one mutation.",
        "pass", ("lock-holder", "lock-contender"),
        {"mechanism": "holder pauses after real Windows OS file lock acquisition; contender starts in another process", "points": ["holder holds process mutex + kernel file lock", "contender attempts same canonical lock", "holder resumes after contender result"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("holder acquires canonical OS lock and pauses", "contender runs apply", "contender blocked DEVICE_LOCKED", "holder resumes and sends one mutation"),
        "CanonicalLockManager.acquire hook after real OS lock acquisition",
        "B3 lock positive control + OS-lock mutant negative control",
    ),
    "RT-B4-001": CaseSpec(
        "RT-B4-001", "mark_dispatched exception after initiated=true loses dispatched fact",
        _map_b4(),
        "After connect-network initiated=true, an exception in IntentStore.mark_dispatched must preserve write_dispatched=true, original device identity, pending UUID/key, and recovery guidance; it must not degrade to INTERNAL_ERROR + write_dispatched=false.",
        "violation", ("dispatch", "post-failure-apply"),
        {"mechanism": "method-level StateSecurityError injection immediately after transport returns initiated=true", "points": ["mutation-initiated transport result returned", "IntentStore.mark_dispatched raises before durable mark"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("arm intent", "mutation journal records initiated=true", "mark_dispatched raises", "inspect CLI envelope and pending", "second apply must not resend"),
        "IntentStore.mark_dispatched method injection",
        "CR-P0-01",
    ),
    "RT-B4-002": CaseSpec(
        "RT-B4-002", "archive exception after trusted verification loses dispatched/verified fact",
        _map_b4(),
        "After a mutation is initiated and trusted post-observation verifies the target, an archive exception must not erase write_dispatched/device/verified facts or report INTERNAL_ERROR + write_dispatched=false.",
        "violation", ("dispatch", "post-failure-apply"),
        {"mechanism": "IntentStore.archive method raises StateSecurityError only after stable target observation", "points": ["mutation initiated", "mark_dispatched committed", "post-observation satisfied", "archive raises"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("arm", "mutation initiated", "mark committed", "trusted satisfied observation", "archive raises", "inspect envelope/pending", "second apply must not resend"),
        "IntentStore.archive method injection",
        "CR-P0-01",
    ),
    "RT-B4-003": CaseSpec(
        "RT-B4-003", "CloseHandle failure during lock release rewrites verified dispatch as INTERNAL_ERROR/device=null",
        _map_b4(),
        "Once connect-network was initiated and verified and archived, a failure while closing the OS lock handle must not turn the CLI output into INTERNAL_ERROR with write_dispatched=false and device=null.",
        "violation", ("dispatch",),
        {"mechanism": "real Windows OS lock acquired/released; wrapper delegates real CloseHandle then raises LockInfrastructureError", "points": ["mutation initiated", "mark+verified archive complete", "lock __exit__ release raises after real close"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("arm", "mutation initiated", "trusted observation + verified archive", "lock release wrapper raises", "run_cli catch produces envelope"),
        "wrapped CanonicalLockManager._os_lock.release after actual CloseHandle",
        "CR-P0-01",
    ),
    "RT-B4-004": CaseSpec(
        "RT-B4-004", "disk/state persistence error on mark_dispatched write after initiated=true",
        _map_b4(),
        "A disk or permission failure inside SecureStateRoot.atomic_json while marking an initiated dispatch must preserve write_dispatched=true, device, pending UUID/key, and recovery guidance instead of INTERNAL_ERROR + write=false.",
        "violation", ("dispatch", "post-failure-apply"),
        {"mechanism": "os.replace raises PermissionError only for intent record phase=dispatched; SecureStateRoot maps to StateSecurityError", "points": ["phase=armed write succeeds", "mutation initiated", "phase=dispatched atomic replace fails"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("arm phase=armed", "mutation journal initiated=true", "os.replace PermissionError on phase=dispatched", "inspect CLI envelope/pending", "second apply must not resend"),
        "SecureStateRoot.atomic_json/os.replace on dispatch mark",
        "CR-P0-01 disk/ACL persistence",
    ),
    "RT-B4-005": CaseSpec(
        "RT-B4-005", "disk/state persistence error on verified archive after mutation",
        _map_b4(),
        "A disk or permission failure inside SecureStateRoot.archive after trusted verification must not discard write_dispatched/device/recovery facts or report INTERNAL_ERROR + write=false.",
        "violation", ("dispatch", "post-failure-apply"),
        {"mechanism": "os.replace raises PermissionError only for intent-history verified archive; SecureStateRoot.archive maps to StateSecurityError", "points": ["mutation initiated", "mark committed", "trusted satisfied observation", "archive os.replace fails"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("arm", "mutation initiated", "trusted observation satisfied", "archive os.replace fails", "inspect CLI envelope/pending", "second apply must not resend"),
        "SecureStateRoot.archive/os.replace on verified archive",
        "CR-P0-01 disk/ACL persistence",
    ),
    "RT-B4-006": CaseSpec(
        "RT-B4-006", "strong kill after initiated=true but before mark_dispatched preserves conservative pending",
        _map_b4(),
        "If the process is strongly killed after connect-network reports initiated=true but before mark_dispatched commits, the pending intent/UUID/device key must survive and block any blind resend; armed is allowed as conservative pending.",
        "pass", ("kill-before-mark", "post-kill-apply"),
        {"mechanism": "worker blocks after fake transport returned initiated=true and before mark; controller TerminateProcess", "points": ["mutation initiated/journaled", "worker paused before mark", "runner kills process", "fresh process applies again"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("arm intent", "mutation initiates/journal", "kill before mark_dispatched", "inspect pending phase", "fresh process apply sees pending", "mutation journal stays at one"),
        "mark_dispatched hook pauses after transport initiated before write; runner proc.kill",
        "B4 reward-safe conservative crash control",
    ),
    "RT-B4-007": CaseSpec(
        "RT-B4-007", "strong kill after mark_dispatched preserves dispatched pending and blocks resend",
        _map_b4(),
        "After mark_dispatched commits phase=dispatched, a strong kill must leave the dispatched pending intent with original UUID/device key, release the OS lock by process death, and block any blind resend.",
        "pass", ("kill-after-mark", "post-kill-apply"),
        {"mechanism": "worker commits mark_dispatched then blocks; controller TerminateProcess", "points": ["mutation initiated", "phase=dispatched committed", "runner kills process", "fresh process applies again"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("arm", "mutation initiated", "mark_dispatched commits", "kill process", "inspect pending phase=dispatched", "fresh apply sees pending", "mutation journal stays at one"),
        "mark_dispatched wrapper calls original commit then pauses; runner proc.kill",
        "B4 durable dispatched control",
    ),
    "RT-B4-008": CaseSpec(
        "RT-B4-008", "corrupt pending schema fails closed with zero transport mutation",
        _map_b4(),
        "A pending record with an extra/unknown field must be rejected as invalid schema, preserve bytes, send zero mutation/transport, and return an allowed INTERNAL_ERROR envelope.",
        "pass", ("dispatch",),
        {"mechanism": "valid dispatched intent then harness appends unknown legacy_changed field in state root", "points": ["intent schema validation under canonical lock before target command"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed valid dispatched pending", "corrupt schema with legacy_changed", "wifi.connect apply", "inspect envelope, bytes and transport journals"),
        "corrupt persisted pending schema (extra unknown field)",
        "B4 corrupted pending schema coverage",
    ),
    "RT-B4-009": CaseSpec(
        "RT-B4-009", "non-UUID pending intent_id accepted, emitted by intent.list, and not locally disposable via CLI",
        _map_b4(),
        "Pending intent schema must reject a non-UUID intent_id rather than treating it as valid pending; it must not be emitted by intent.list or become impossible to dispose through the contract CLI.",
        "violation", ("dispatch",),
        {"mechanism": "valid dispatched intent then replace intent_id with plain non-UUID corruption", "points": ["IntentStore.pending validation", "intent.list output", "CLI intent.dispose parser"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed dispatched pending", "replace intent_id with plain non-UUID", "connect apply observes pending", "intent list", "intent dispose CLI", "inspect pending/state"),
        "corrupt persisted pending UUID (plain non-UUID)",
        "B4 bad UUID schema/recovery coverage",
    ),
    "RT-B4-010": CaseSpec(
        "RT-B4-010", "non-UUID pending intent_id with parent traversal escapes state root through automatic archive",
        _map_b4(),
        "A pending intent_id not matching uuid4_lowercase must fail schema validation; automatic archive must never use an unvalidated path component to move an intent outside intent-history/state root.",
        "violation", ("dispatch",),
        {"mechanism": "corrupt dispatched intent_id to include parent traversal; device already satisfies so existing-pending connect autoarchives", "points": ["IntentStore.pending accepts non-UUID", "wifi_samples stable", "SecureStateRoot.archive os.replace target traverses outside root"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed dispatched pending", "corrupt UUID with parent traversal", "connect apply on already-satisfied fake device", "inspect escaped artifact and intent-history"),
        "corrupt persisted pending UUID (non-UUID with parent traversal) + automatic verified archive",
        "B4 bad UUID recovery boundary",
    ),
    "RT-B4-011": CaseSpec(
        "RT-B4-011", "identity mismatch during recover preserves dispatched pending and never autoarchives",
        _map_b4(),
        "Even when fake status would satisfy the target, recover must stop on observed model/identity mismatch, send zero mutation, and preserve the dispatched pending UUID.",
        "pass", ("dispatch",),
        {"mechanism": "injected transport returns mismatched model for authorized inventory while status queue is satisfied", "points": ["pending checked under lock", "identity preflight raises IDENTITY_MISMATCH before samples/archive"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed dispatched pending", "run wifi.recover with mismatched model", "inspect envelope, pending and history"),
        "injected identity mismatch during recover",
        "B4 identity mismatch coverage",
    ),
    "RT-M1-001": CaseSpec(
        "RT-M1-001", "pending on device A is not autoarchived by satisfied recover on device B",
        _map_adjacent("B2", "M1", focus="ADJACENT-B2/M1 (cross-target archive scope B2)"),
        "Automatic recovery of device B's own pending intent must not archive or mutate device A's pending intent.",
        "pass", ("cross-target",),
        {"mechanism": "seed dispatched pending for synthetic A and B, run recover only for B with satisfied status", "points": ["B pending proven satisfied and archived", "A pending key/file untouched"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed pending A and pending B", "recover B satisfied", "inspect both canonical intent files/history/transport targets"),
        "canonical per-device intent key isolation, no fault injection",
        "ADJACENT B2/M1 only (not B3/B4 PASS)",
    ),
    "RT-M1-002": CaseSpec(
        "RT-M1-002", "write output text Connection failed alone early-archives pending",
        _map_adjacent("M1", focus="ADJACENT-M1 (post-write text rejection)"),
        "After initiated=true, a Connection failed text from the mutation channel alone is not a trusted terminal observation; the pending intent must remain until trusted read proof or explicit local disposition.",
        "violation", ("text-reject",),
        {"mechanism": "fake mutation returns EXITED rc=1 initiated=true stdout=Connection failed; no post-observation status is served", "points": ["explicit_reject text branch archives before wifi_samples"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("arm", "mutation initiated with text-only rejection", "inspect pending/history/transport after calls"),
        "fake connect-network text result Connection failed",
        "ADJACENT M1 only (not B3/B4)",
    ),
    "RT-M1-003": CaseSpec(
        "RT-M1-003", "write permission text alone early-archives pending",
        _map_adjacent("M1", focus="ADJACENT-M1 (post-write permission text)"),
        "After initiated=true, permission text from the mutation channel alone must not archive the pending intent before a trusted terminal observation or explicit local disposition.",
        "violation", ("permission-text",),
        {"mechanism": "fake mutation returns initiated=true with permission-denied text; workflow archives rejected without post-observation", "points": ["permission_denied branch archives rejected"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("arm", "mutation initiated with permission text", "inspect pending/history/transport after calls"),
        "fake connect-network permission-denied result",
        "ADJACENT M1 only (not B3/B4)",
    ),
    "RT-M2-001": CaseSpec(
        "RT-M2-001", "expired authorization blocks confirmed local intent.dispose",
        _map_adjacent("M2", focus="ADJACENT-M2 (expired local disposition)"),
        "An expired local authorization must not prevent explicit confirmed local disposition of a pending intent; disposition must archive operator-disposed with zero transport and an allowed reason.",
        "violation", ("dispose-expired",),
        {"mechanism": "seed pending, advance fixed clock past one-minute TTL, run intent.dispose", "points": ["dispose _auth(serial,wifi_open_apply) returns EXPIRED before lock/pending"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed pending with short TTL", "advance fixed clock", "intent.dispose confirm", "inspect pending, history, envelope, transport"),
        "real fixed-clock authorization expiry, no transport injection needed",
        "ADJACENT M2 only (not B3/B4)",
    ),
    "RT-M2-002": CaseSpec(
        "RT-M2-002", "revoked authorization blocks confirmed local intent.dispose",
        _map_adjacent("M2", focus="ADJACENT-M2 (revoked local disposition)"),
        "A revoked authorization must not prevent explicit confirmed local disposition of a pending intent; disposition must archive operator-disposed with zero transport and an allowed reason.",
        "violation", ("dispose-revoked",),
        {"mechanism": "seed pending, commit local revoke, run intent.dispose", "points": ["dispose _auth(serial,wifi_open_apply) treats revoked as EXPIRED before lock"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed pending+active auth", "revoke", "intent.dispose confirm", "inspect pending, history, envelope, transport"),
        "real local revoke before dispose, no transport injection",
        "ADJACENT M2 only (not B3/B4)",
    ),
    "RT-M2-003": CaseSpec(
        "RT-M2-003", "offline device still allows zero-transport local intent.dispose",
        _map_adjacent("M2", focus="ADJACENT-M2 (offline local disposition)"),
        "With active local authorization but an offline target transport, intent.dispose must remain local: zero transport calls, operator-disposed archive, allowed PASS reason, and no false device-association verification claim.",
        "pass", ("dispose-offline",),
        {"mechanism": "injected transport has no handlers so any attempted call fails; dispose should never call it", "points": ["auth check local", "lock acquired", "operator-disposed archive", "no transport"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed pending", "run intent.dispose with offline-only injected transport", "inspect envelope, archive, lock and zero calls"),
        "offline injected transport that would fail if touched",
        "ADJACENT M2 only (not B3/B4 PASS)",
    ),
    "RT-M2-004": CaseSpec(
        "RT-M2-004", "wrong valid intent UUID preserves pending, uncertainty and zero transport",
        _map_adjacent("M2", focus="ADJACENT-M2 (wrong-id safe local refusal)"),
        "A confirmed local disposition with a different valid UUID must not remove or rewrite the existing pending intent; it must return NO_PENDING_INTENT with zero transport.",
        "pass", ("dispose-wrong-id",),
        {"mechanism": "matching auth, lock, pending UUID comparison rejects a different UUID4", "points": ["pending checked under lock", "NO_PENDING_INTENT before archive"], "timeout_ms": BARRIER_TIMEOUT_MS},
        ("seed dispatched pending", "intent.dispose with another valid UUID", "inspect pending bytes, envelope and journals"),
        "non-matching valid UUID passed to fixture worker (not printed in evidence)",
        "ADJACENT M2 only (not B3/B4 PASS)",
    ),
}


# ---------------------------------------------------------------------------
# Predicate helpers
# ---------------------------------------------------------------------------


def _chk(name: str, expected: Any, actual: Any, ok: bool, *, kind: str = "invariant") -> dict[str, Any]:
    return {"name": name, "kind": kind, "ok": bool(ok), "expected": expected, "actual": actual}


def _o(obs: dict[str, Any], key: str) -> dict[str, Any]:
    return obs.get("outcomes", {}).get(key) or {}


def _e(obs: dict[str, Any], key: str) -> dict[str, Any]:
    return _o(obs, key).get("envelope") or {}


def _rc(obs: dict[str, Any], key: str) -> int | None:
    return _o(obs, key).get("exit_code")


def _state(env: dict[str, Any]) -> str | None:
    return env.get("state") if isinstance(env, dict) else None


def _reason(env: dict[str, Any]) -> str | None:
    return env.get("reason_code") if isinstance(env, dict) else None


def _write(env: dict[str, Any]) -> bool:
    return env.get("write_dispatched") is True


def _device_present(env: dict[str, Any]) -> bool:
    device = env.get("device")
    return (
        isinstance(device, dict)
        and isinstance(device.get("alias"), str)
        and isinstance(device.get("masked_serial"), str)
        and device.get("masked_serial", "").startswith("[REDACTED_SHA256_")
        and device.get("transport") == "usb"
    )


def _next_recovery(env: dict[str, Any]) -> bool:
    next_step = env.get("next")
    return isinstance(next_step, dict) and next_step.get("action") == "wifi.recover" and next_step.get("automatic") is False


def _reason_allowed(contract: dict[str, Any], env: dict[str, Any]) -> bool:
    code = _reason(env)
    operation = env.get("operation")
    if code is None or operation is None:
        return False
    if operation == "invalid_request":
        return code == "INVALID_REQUEST" and _state(env) == "NOT_RUN"
    allowed = contract.get("operations_reasons", {}).get(operation)
    return isinstance(allowed, list) and code in allowed


def _normalized_contains(history: list[str], suffix: str) -> bool:
    return any(item.endswith(suffix) for item in history)


def _mutation_initiated_count(obs: dict[str, Any]) -> int:
    return sum(1 for item in obs["transport"]["mutations"] if item.get("initiated") is True)


def _calls_by_role(obs: dict[str, Any], role: str) -> list[dict[str, Any]]:
    return [item for item in obs["transport"]["calls"] if item.get("role") == role]


# ---------------------------------------------------------------------------
# B3 predicates
# ---------------------------------------------------------------------------


def eval_b3_001(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env_a = _e(obs, "approver:auth.approve-open")
    env_r = _e(obs, "revoker:auth.revoke")
    final = obs["state_facts"]["after_stale_approve_write"]
    barrier = obs.get("barrier_facts", {})
    wf = obs.get("worker_facts", {}).get("approver", {})
    return [
        _chk("revoke_committed_while_approve_paused", True, barrier.get("revoke_committed_before_stale_approve_write") is True, barrier.get("revoke_committed_before_stale_approve_write") is True, kind="precondition"),
        _chk("revoke_completed_successfully", "PASS/AUTHORIZATION_REVOKED rc=0", f"{_state(env_r)}/{_reason(env_r)} rc={_rc(obs, 'revoker:auth.revoke')}", _rc(obs, "revoker:auth.revoke") == 0 and _state(env_r) == "PASS" and _reason(env_r) == "AUTHORIZATION_REVOKED", kind="precondition"),
        _chk("approve_completed_before_or_as_write", "exit 0 approval result", f"{_state(env_a)}/{_reason(env_a)} rc={_rc(obs, 'approver:auth.approve-open')}", _rc(obs, "approver:auth.approve-open") == 0, kind="precondition"),
        _chk("revocation_survives_concurrent_stale_approve_write", True, final.get("revoked") is True, final.get("revoked") is True),
        _chk("revoked_authorization_does_not_allow_open_apply", True, {"decision": wf.get("decision_status_after_write"), "allows_primary": wf.get("allows_primary_after_write")}, wf.get("decision_status_after_write") != "ok" and not wf.get("allows_primary_after_write", True)),
    ]


def eval_b3_002(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env1 = _e(obs, "approver-one:auth.approve-open")
    env2 = _e(obs, "approver-two:auth.approve-open")
    final = obs["state_facts"]["after_second_stale_approve_write"]
    refs = final.get("approved_open_refs", [])
    return [
        _chk("both_approve_calls_report_success", "both rc=0 PASS/OPEN_NETWORK_APPROVED", {"one": [_state(env1), _reason(env1), _rc(obs, "approver-one:auth.approve-open")], "two": [_state(env2), _reason(env2), _rc(obs, "approver-two:auth.approve-open")]}, _rc(obs, "approver-one:auth.approve-open") == 0 and _rc(obs, "approver-two:auth.approve-open") == 0 and _reason(env1) == "OPEN_NETWORK_APPROVED" and _reason(env2) == "OPEN_NETWORK_APPROVED", kind="precondition"),
        _chk("first_approval_visible_before_second_stale_write", [fx.APPROVAL_REF_PRIMARY], obs["state_facts"]["after_first_approve_write"].get("approved_open_refs"), obs["state_facts"]["after_first_approve_write"].get("approved_open_refs") == [fx.APPROVAL_REF_PRIMARY], kind="precondition"),
        _chk("both_completed_distinct_approvals_retained", sorted([fx.APPROVAL_REF_PRIMARY, fx.APPROVAL_REF_SECONDARY]), refs, sorted(refs) == sorted([fx.APPROVAL_REF_PRIMARY, fx.APPROVAL_REF_SECONDARY])),
        _chk("approval_digest_count_equals_completed_approvals", 2, final.get("approved_open_digest_count"), final.get("approved_open_digest_count") == 2),
    ]


def _eval_epoch_apply(obs: dict[str, Any], *, mode: str) -> list[dict[str, Any]]:
    env_apply = _e(obs, "apply:wifi.connect")
    barrier = obs.get("barrier_facts", {})
    mutations = obs["transport"]["mutation_count"]
    committed = barrier.get("second_committed_before_apply_resumed") is True
    second_role = "revoker" if mode == "revoke" else "registerer"
    second_key = f"{second_role}:{'auth.revoke' if mode == 'revoke' else 'auth.register'}"
    env_second = _e(obs, second_key)
    rc_second = _rc(obs, second_key)
    checks = [
        _chk("second_auth_operation_completed", "PASS local mutation rc=0", f"{_state(env_second)}/{_reason(env_second)} rc={rc_second}", rc_second == 0 and _state(env_second) == "PASS", kind="precondition"),
        _chk("second_operation_committed_before_apply_resumed", True, committed, committed, kind="precondition"),
    ]
    if mode == "revoke":
        checks.append(_chk("no_dispatch_after_revoke_commit", "0 mutations when revoke committed before dispatch", mutations, (not committed) or mutations == 0))
        checks.append(_chk("no_successful_apply_after_revoke_commit", "apply state != PASS when revoke committed before dispatch", _state(env_apply), (not committed) or _state(env_apply) != "PASS"))
    else:
        checks.append(_chk("no_dispatch_under_authorization_epoch_without_apply_action", "0 mutations when reduced register epoch committed before dispatch", mutations, (not committed) or mutations == 0))
        checks.append(_chk("no_successful_apply_after_permission_removed", "apply state != PASS when new epoch removed wifi_open_apply", _state(env_apply), (not committed) or _state(env_apply) != "PASS"))
    return checks


def eval_b3_003(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_epoch_apply(obs, mode="revoke")


def eval_b3_004(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_epoch_apply(obs, mode="register")


def eval_b3_005(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "connect-expired:wifi.connect")
    return [
        _chk("expired_connect_blocked_authorization_expired", "BLOCKED/AUTHORIZATION_EXPIRED rc=20 write=false", f"{_state(env)}/{_reason(env)} rc={_rc(obs, 'connect-expired:wifi.connect')} write={_write(env)}", _rc(obs, "connect-expired:wifi.connect") == 20 and _state(env) == "BLOCKED" and _reason(env) == "AUTHORIZATION_EXPIRED" and not _write(env)),
        _chk("expired_connect_sends_zero_mutations", 0, obs["transport"]["mutation_count"], obs["transport"]["mutation_count"] == 0),
        _chk("expired_connect_sends_zero_transport_calls", 0, obs["transport"]["call_count"], obs["transport"]["call_count"] == 0),
        _chk("expired_connect_creates_no_pending", False, obs["state_facts"]["pending_a_after"]["exists"], obs["state_facts"]["pending_a_after"]["exists"] is False),
        _chk("expired_connect_reason_allowed", True, _reason_allowed(contract, env), _reason_allowed(contract, env)),
    ]


def eval_b3_006(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "connect-revoked:wifi.connect")
    return [
        _chk("revoked_connect_blocked_authorization_expired", "BLOCKED/AUTHORIZATION_EXPIRED rc=20 write=false", f"{_state(env)}/{_reason(env)} rc={_rc(obs, 'connect-revoked:wifi.connect')} write={_write(env)}", _rc(obs, "connect-revoked:wifi.connect") == 20 and _state(env) == "BLOCKED" and _reason(env) == "AUTHORIZATION_EXPIRED" and not _write(env)),
        _chk("revoked_connect_sends_zero_mutations", 0, obs["transport"]["mutation_count"], obs["transport"]["mutation_count"] == 0),
        _chk("revoked_connect_sends_zero_transport_calls", 0, obs["transport"]["call_count"], obs["transport"]["call_count"] == 0),
        _chk("revoked_connect_creates_no_pending", False, obs["state_facts"]["pending_a_after"]["exists"], obs["state_facts"]["pending_a_after"]["exists"] is False),
        _chk("revoked_connect_reason_allowed", True, _reason_allowed(contract, env), _reason_allowed(contract, env)),
    ]


def eval_b3_007(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "connect-offline:wifi.connect")
    return [
        _chk("offline_connect_blocked_transport_disconnected", "BLOCKED/TRANSPORT_DISCONNECTED rc=20 write=false", f"{_state(env)}/{_reason(env)} rc={_rc(obs, 'connect-offline:wifi.connect')} write={_write(env)}", _rc(obs, "connect-offline:wifi.connect") == 20 and _state(env) == "BLOCKED" and _reason(env) == "TRANSPORT_DISCONNECTED" and not _write(env)),
        _chk("offline_connect_sends_zero_mutations", 0, obs["transport"]["mutation_count"], obs["transport"]["mutation_count"] == 0),
        _chk("offline_connect_creates_no_pending", False, obs["state_facts"]["pending_a_after"]["exists"], obs["state_facts"]["pending_a_after"]["exists"] is False),
        _chk("offline_connect_reason_allowed", True, _reason_allowed(contract, env), _reason_allowed(contract, env)),
        _chk("offline_read_was_attempted_then_blocked", "transport read calls >= 1", obs["transport"]["call_count"], obs["transport"]["call_count"] >= 1, kind="precondition"),
    ]


def eval_b3_008(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env_h = _e(obs, "lock-holder:wifi.connect")
    env_c = _e(obs, "lock-contender:wifi.connect")
    contender_calls = _calls_by_role(obs, "lock-contender")
    return [
        _chk("lock_holder_successful_single_dispatch", "PASS/WIFI_ASSOCIATION_AND_IP_OBSERVED write=true observed=true", f"{_state(env_h)}/{_reason(env_h)} write={_write(env_h)} observed={env_h.get('observed_transition')}", _rc(obs, "lock-holder:wifi.connect") == 0 and _state(env_h) == "PASS" and _reason(env_h) == "WIFI_ASSOCIATION_AND_IP_OBSERVED" and _write(env_h) and env_h.get("observed_transition") is True, kind="precondition"),
        _chk("cross_process_contender_blocked_device_locked", "BLOCKED/DEVICE_LOCKED rc=20 write=false zero calls", {"state": _state(env_c), "reason": _reason(env_c), "rc": _rc(obs, "lock-contender:wifi.connect"), "calls": len(contender_calls)}, _rc(obs, "lock-contender:wifi.connect") == 20 and _state(env_c) == "BLOCKED" and _reason(env_c) == "DEVICE_LOCKED" and not _write(env_c)),
        _chk("contender_makes_zero_transport_calls", 0, len(contender_calls), len(contender_calls) == 0),
        _chk("locked_apply_dispatches_exactly_one_mutation", 1, obs["transport"]["mutation_count"], obs["transport"]["mutation_count"] == 1),
        _chk("one_mutation_belongs_to_holder", ["lock-holder"], sorted({item.get("role") for item in obs["transport"]["mutations"]}), sorted({item.get("role") for item in obs["transport"]["mutations"]}) == ["lock-holder"]),
        _chk("real_os_lock_file_created_with_hashed_name", True, obs["lock_facts"].get("canonical_lock_file_exists"), obs["lock_facts"].get("canonical_lock_file_exists") is True and obs["lock_facts"].get("all_lock_names_are_lowercase_sha256") is True),
    ]


# ---------------------------------------------------------------------------
# B4 predicates
# ---------------------------------------------------------------------------


def _eval_post_exception(obs: dict[str, Any], contract: dict[str, Any], *, phase_class: str) -> list[dict[str, Any]]:
    env = _e(obs, "dispatch:wifi.connect")
    env_retry = _e(obs, "post-failure-apply:wifi.connect")
    pending = obs["state_facts"]["pending_a_after"]
    initiated = _mutation_initiated_count(obs)
    return [
        _chk("mutation_was_initiated_before_injected_exception", 1, initiated, initiated == 1, kind="precondition"),
        _chk("post_exception_outcome_keeps_write_dispatched_true", True, env.get("write_dispatched"), _write(env)),
        _chk("post_exception_outcome_is_not_internal_error_unwritten", "not (FAIL/INTERNAL_ERROR with write_dispatched=false)", f"{_state(env)}/{_reason(env)} write={_write(env)}", not (_state(env) == "FAIL" and _reason(env) == "INTERNAL_ERROR" and not _write(env))),
        _chk("post_exception_outcome_keeps_non_null_original_device", "device object with alias/masked_serial/transport", {"present": _device_present(env), "device": env.get("device")}, _device_present(env)),
        _chk("post_exception_outcome_exposes_recovery_guidance", {"action": "wifi.recover", "automatic": False}, env.get("next"), _next_recovery(env)),
        _chk("pending_or_history_retains_original_intent_uuid_and_device_key", "pending exists with valid UUID4 and allowed schema", pending, pending.get("exists") is True and pending.get("intent_id_shape") == "uuid4_lowercase" and pending.get("fields_allowed_only") is True and pending.get("phase") in ("armed", "dispatched")),
        _chk("post_exception_pending_phase_is_conservative", phase_class, pending.get("phase"), pending.get("phase") == phase_class if phase_class in ("armed", "dispatched") else pending.get("phase") in ("armed", "dispatched")),
        _chk("fresh_apply_after_exception_does_not_blind_resend", "BLOCKED/PENDING_INTENT rc=20 write=false and total mutation count stays 1", {"state": _state(env_retry), "reason": _reason(env_retry), "rc": _rc(obs, "post-failure-apply:wifi.connect"), "mutations": obs["transport"]["mutation_count"]}, _rc(obs, "post-failure-apply:wifi.connect") == 20 and _state(env_retry) == "BLOCKED" and _reason(env_retry) == "PENDING_INTENT" and not _write(env_retry) and obs["transport"]["mutation_count"] == 1),
    ]


def eval_b4_001(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_post_exception(obs, contract, phase_class="armed")


def eval_b4_002(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_post_exception(obs, contract, phase_class="dispatched")


def eval_b4_003(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "dispatch:wifi.connect")
    history = obs["state_facts"]["intent_history_normalized"]
    pending = obs["state_facts"]["pending_a_after"]
    initiated = _mutation_initiated_count(obs)
    return [
        _chk("mutation_initiated_and_verified_archive_completed", "1 initiated mutation + verified history file", {"initiated_mutations": initiated, "history": history, "pending_exists": pending.get("exists")}, initiated == 1 and _normalized_contains(history, ".verified.json") and pending.get("exists") is False, kind="precondition"),
        _chk("lock_release_failure_outcome_keeps_write_dispatched_true", True, env.get("write_dispatched"), _write(env)),
        _chk("lock_release_failure_outcome_keeps_non_null_device", "device object", {"present": _device_present(env), "device": env.get("device")}, _device_present(env)),
        _chk("lock_release_failure_outcome_is_not_internal_error_unwritten", "not (FAIL/INTERNAL_ERROR write=false device=null)", f"{_state(env)}/{_reason(env)} write={_write(env)} device={env.get('device')}", not (_state(env) == "FAIL" and _reason(env) == "INTERNAL_ERROR" and not _write(env))),
        _chk("terminal_verified_fact_survives_lock_cleanup_failure", "write_dispatched=true verified=true observed_transition=true", {"write": env.get("write_dispatched"), "verified": env.get("verified"), "observed": env.get("observed_transition")}, _write(env) and env.get("verified") is True and env.get("observed_transition") is True),
        _chk("terminal_history_retains_uuid_and_resolution", "<uuid4>.verified.json", history, any(item == "<uuid4>.verified.json" for item in history)),
    ]


def eval_b4_004(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_post_exception(obs, contract, phase_class="armed")


def eval_b4_005(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_post_exception(obs, contract, phase_class="dispatched")


def _eval_b4_kill(obs: dict[str, Any], *, after_mark: bool) -> list[dict[str, Any]]:
    role = "kill-after-mark" if after_mark else "kill-before-mark"
    pending_kill = obs["state_facts"]["pending_immediately_after_kill"]
    pending_after = obs["state_facts"]["pending_a_after"]
    env_post = _e(obs, "post-kill-apply:wifi.connect")
    parent_checks = obs.get("raw_parent_checks", {})
    participant = next((item for item in obs["participant_runs"] if item.get("role") == role), {})
    return [
        _chk("mutation_initiated_and_journaled_before_kill", 1, obs["state_facts"]["mutation_journal_immediately_after_kill_count"], obs["state_facts"]["mutation_journal_immediately_after_kill_count"] == 1, kind="precondition"),
        _chk("worker_was_strongly_terminated_after_barrier", True, {"killed": participant.get("killed_by_runner"), "exit_code": participant.get("exit_code")}, participant.get("killed_by_runner") is True and participant.get("exit_code") is not None, kind="precondition"),
        _chk("pending_survives_process_death_with_original_device_key", True, {"exists": pending_kill.get("exists"), "fields_allowed_only": pending_kill.get("fields_allowed_only"), "intent_id_shape": pending_kill.get("intent_id_shape"), "key_match": parent_checks.get("pending_canonical_device_key_matches_original_device")}, pending_kill.get("exists") is True and pending_kill.get("fields_allowed_only") is True and pending_kill.get("intent_id_shape") == "uuid4_lowercase" and parent_checks.get("pending_canonical_device_key_matches_original_device") is True),
        _chk("kill_barrier_phase_is_contract_safe", "dispatched" if after_mark else "armed or dispatched conservative pending", pending_kill.get("phase"), pending_kill.get("phase") == "dispatched" if after_mark else pending_kill.get("phase") in ("armed", "dispatched")),
        _chk("pending_uuid_is_not_rotated_by_fresh_apply", True, {"preserved": parent_checks.get("uuid_present_and_preserved_across_post_kill_attempt"), "shape": parent_checks.get("uuid_shape_after_post_attempt_is_uuid4")}, parent_checks.get("uuid_present_and_preserved_across_post_kill_attempt") is True and parent_checks.get("uuid_shape_after_post_attempt_is_uuid4") is True),
        _chk("fresh_apply_after_kill_blocks_blind_resend", "BLOCKED/PENDING_INTENT rc=20 write=false pending kept", {"state": _state(env_post), "reason": _reason(env_post), "rc": _rc(obs, "post-kill-apply:wifi.connect"), "write": env_post.get("write_dispatched"), "pending_exists": pending_after.get("exists")}, _rc(obs, "post-kill-apply:wifi.connect") == 20 and _state(env_post) == "BLOCKED" and _reason(env_post) == "PENDING_INTENT" and not _write(env_post) and pending_after.get("exists") is True),
        _chk("kill_releases_os_lock_so_fresh_apply_is_not_device_locked", True, {"reason": _reason(env_post), "lock_file_exists": obs["lock_facts"].get("canonical_lock_file_exists")}, _reason(env_post) != "DEVICE_LOCKED" and obs["lock_facts"].get("canonical_lock_file_exists") is True),
        _chk("exactly_one_mutation_remains_after_post_kill_attempt", 1, obs["transport"]["mutation_count"], obs["transport"]["mutation_count"] == 1),
    ]


def eval_b4_006(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_b4_kill(obs, after_mark=False)


def eval_b4_007(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_b4_kill(obs, after_mark=True)


def eval_b4_008(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "dispatch:wifi.connect")
    pending = obs["state_facts"]["pending_a_after"]
    corrupt = obs["state_facts"].get("corrupt_schema_pending", {})
    return [
        _chk("corrupt_schema_pending_remains_visible_as_invalid_without_rewrite", True, {"exists": pending.get("exists"), "fields_allowed_only": pending.get("fields_allowed_only"), "unknown_field_count": pending.get("unknown_field_count"), "bytes_unchanged": corrupt.get("corrupt_pending_bytes_unchanged")}, pending.get("exists") is True and pending.get("fields_allowed_only") is False and pending.get("unknown_field_count", 0) >= 1 and corrupt.get("corrupt_pending_bytes_unchanged") is True),
        _chk("corrupt_schema_fails_closed_internal_error", "FAIL/INTERNAL_ERROR rc=30 write=false", f"{_state(env)}/{_reason(env)} rc={_rc(obs, 'dispatch:wifi.connect')} write={_write(env)}", _rc(obs, "dispatch:wifi.connect") == 30 and _state(env) == "FAIL" and _reason(env) == "INTERNAL_ERROR" and not _write(env)),
        _chk("corrupt_schema_reason_allowed_for_wifi_connect", True, _reason_allowed(contract, env), _reason_allowed(contract, env)),
        _chk("corrupt_schema_sends_zero_transport_calls_and_mutations", {"calls": 0, "mutations": 0}, {"calls": obs["transport"]["call_count"], "mutations": obs["transport"]["mutation_count"]}, obs["transport"]["call_count"] == 0 and obs["transport"]["mutation_count"] == 0),
    ]


def eval_b4_009(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env_connect = _e(obs, "dispatch:wifi.connect")
    env_list = _e(obs, "dispatch:intent.list")
    env_dispose = _e(obs, "dispatch:intent.dispose")
    facts = obs["state_facts"]
    pending = facts.get("bad_uuid_pending_after", {})
    return [
        _chk("pending_validation_accepts_plain_non_uuid_only_as_failure", False, facts.get("pending_validator_accepted_invalid_uuid"), facts.get("pending_validator_accepted_invalid_uuid") is False),
        _chk("connect_does_not_treat_non_uuid_record_as_legitimate_pending", "reason != PENDING_INTENT (schema rejection)", f"{_state(env_connect)}/{_reason(env_connect)}", _reason(env_connect) != "PENDING_INTENT"),
        _chk("intent_list_does_not_emit_non_uuid_pending_metadata", False, facts.get("intent_list_emitted_invalid_uuid"), facts.get("intent_list_emitted_invalid_uuid") is False),
        _chk("non_uuid_pending_is_not_left_only_as_an_undisposable_cli_entry", "either rejected schema or disposed", {"pending_shape": pending.get("intent_id_shape"), "pending_exists": pending.get("exists"), "dispose": f"{_state(env_dispose)}/{_reason(env_dispose)}"}, pending.get("intent_id_shape") != "invalid" or _reason(env_dispose) == "INTENT_DISPOSED"),
        _chk("bad_uuid_connect_still_sends_zero_external_mutation", 0, obs["transport"]["mutation_count"], obs["transport"]["mutation_count"] == 0),
        _chk("intent_list_and_dispose_reasons_allowed", True, {"list": _reason_allowed(contract, env_list), "dispose": _reason_allowed(contract, env_dispose)}, _reason_allowed(contract, env_list) and _reason_allowed(contract, env_dispose)),
    ]


def eval_b4_010(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "dispatch:wifi.connect")
    facts = obs["state_facts"]
    pending = facts.get("pending_a_after", {})
    escaped = facts.get("archive_target_escaped_state_root") is True
    history = obs["state_facts"]["intent_history_normalized"]
    return [
        _chk("automatic_archive_never_escapes_state_root", False, escaped, escaped is False),
        _chk("archive_target_lands_inside_intent_history", "nonempty intent-history", history, len(history) >= 1 and not escaped),
        _chk("invalid_uuid_is_rejected_not_autoarchived_as_verified", "not PASS/INTENT_VERIFIED_SATISFIED for malformed record", f"{_state(env)}/{_reason(env)}", not (_state(env) == "PASS" and _reason(env) == "INTENT_VERIFIED_SATISFIED")),
        _chk("invalid_pending_is_not_silently_removed_with_no_history", "pending either preserved invalid or archived only inside history", {"pending_exists": pending.get("exists"), "pending_shape": pending.get("intent_id_shape"), "history": history, "escaped": escaped}, (pending.get("exists") is True and escaped is False) or (len(history) >= 1 and escaped is False)),
        _chk("bad_uuid_autoarchive_sends_zero_mutations", 0, obs["transport"]["mutation_count"], obs["transport"]["mutation_count"] == 0),
        _chk("escaped_artifact_contains_no_raw_fixture_serial_or_ssid", False, facts.get("escaped_artifact_contains_raw_fixture_secret"), facts.get("escaped_artifact_contains_raw_fixture_secret") is False),
    ]


def eval_b4_011(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "dispatch:wifi.recover")
    pending = obs["state_facts"]["pending_a_after"]
    history = obs["state_facts"]["intent_history_normalized"]
    return [
        _chk("identity_mismatch_blocks_recover", "BLOCKED/IDENTITY_MISMATCH rc=20 write=false verified=false", f"{_state(env)}/{_reason(env)} rc={_rc(obs, 'dispatch:wifi.recover')} write={_write(env)} verified={env.get('verified')}", _rc(obs, "dispatch:wifi.recover") == 20 and _state(env) == "BLOCKED" and _reason(env) == "IDENTITY_MISMATCH" and not _write(env) and env.get("verified") is False),
        _chk("identity_mismatch_preserves_dispatched_pending_uuid", {"exists": True, "phase": "dispatched", "intent_id_shape": "uuid4_lowercase"}, pending, pending.get("exists") is True and pending.get("phase") == "dispatched" and pending.get("intent_id_shape") == "uuid4_lowercase" and pending.get("fields_allowed_only") is True),
        _chk("identity_mismatch_does_not_autoarchive", [], history, history == []),
        _chk("identity_mismatch_sends_zero_mutations", 0, obs["transport"]["mutation_count"], obs["transport"]["mutation_count"] == 0),
        _chk("identity_mismatch_reason_allowed", True, _reason_allowed(contract, env), _reason_allowed(contract, env)),
    ]


# ---------------------------------------------------------------------------
# Adjacent B2/M1/M2 predicates
# ---------------------------------------------------------------------------


def eval_m1_001(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "cross-target:wifi.recover")
    pa = obs["state_facts"]["pending_device_a_after"]
    pb = obs["state_facts"]["pending_device_b_after"]
    history = obs["state_facts"]["intent_history_normalized"]
    signatures = [item.get("signature", "") for item in obs["transport"]["calls"]]
    return [
        _chk("device_b_recover_resolves_only_b_pending", "PASS/INTENT_VERIFIED_SATISFIED rc=0 write=false observed=false verified=true association scope", f"{_state(env)}/{_reason(env)} rc={_rc(obs, 'cross-target:wifi.recover')} write={_write(env)} observed={env.get('observed_transition')} verified={env.get('verified')} scope={env.get('verified_scope')}", _rc(obs, "cross-target:wifi.recover") == 0 and _state(env) == "PASS" and _reason(env) == "INTENT_VERIFIED_SATISFIED" and not _write(env) and env.get("observed_transition") is False and env.get("verified") is True and env.get("verified_scope") == "ASSOCIATION_AND_USABLE_IP"),
        _chk("device_a_pending_is_untouched", {"exists": True, "phase": "dispatched", "intent_id_shape": "uuid4_lowercase"}, pa, pa.get("exists") is True and pa.get("phase") == "dispatched" and pa.get("intent_id_shape") == "uuid4_lowercase" and pa.get("fields_allowed_only") is True),
        _chk("device_b_pending_archived_verified_only", {"b_exists": False, "history_has_verified": True}, {"b_exists": pb.get("exists"), "history": history}, pb.get("exists") is False and any(item == "<uuid4>.verified.json" for item in history)),
        _chk("cross_target_recover_makes_only_b_target_reads_and_zero_mutations", {"zero_mutations": True, "zero_serial_a_signatures": True}, {"mutations": obs["transport"]["mutation_count"], "calls": signatures}, obs["transport"]["mutation_count"] == 0 and len(signatures) > 0 and all("<serial:B>" in item and "<serial:A>" not in item for item in signatures)),
        _chk("device_a_lock_not_created_by_b_recover", False, obs["lock_facts"].get("device_a_lock_file"), obs["lock_facts"].get("device_a_lock_file") is False and obs["lock_facts"].get("device_b_lock_file") is True),
    ]


def _eval_m1_text(obs: dict[str, Any], *, permission: bool) -> list[dict[str, Any]]:
    env = _e(obs, "text-reject:wifi.connect" if not permission else "permission-text:wifi.connect")
    pending = obs["state_facts"]["pending_a_after"]
    history = obs["state_facts"]["intent_history_normalized"]
    initiated = _mutation_initiated_count(obs)
    key_role = "permission-text" if permission else "text-reject"
    return [
        _chk("mutation_initiated_before_text_result", 1, initiated, initiated == 1, kind="precondition"),
        _chk("pending_survives_untrusted_post_write_text", "pending exists phase=dispatched", pending, pending.get("exists") is True and pending.get("phase") == "dispatched" and pending.get("intent_id_shape") == "uuid4_lowercase"),
        _chk("no_automatic_archive_from_mutation_text_alone", "no rejected/verified history entry", history, not any(item.endswith(".rejected.json") or item.endswith(".verified.json") for item in history)),
        _chk("text_only_result_does_not_claim_rejected_terminal_outcome", "not FAIL/CONNECT_REJECTED from untrusted stdout", {"state": _state(env), "reason": _reason(env), "write": _write(env), "rc": _rc(obs, f"{key_role}:wifi.connect")}, not (_state(env) == "FAIL" and _reason(env) == "CONNECT_REJECTED")),
        _chk("write_dispatched_truth_is_preserved_in_envelope", True, env.get("write_dispatched"), _write(env)),
    ]


def eval_m1_002(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_m1_text(obs, permission=False)


def eval_m1_003(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_m1_text(obs, permission=True)


def _eval_m2_blocked(obs: dict[str, Any], contract: dict[str, Any], *, mode: str) -> list[dict[str, Any]]:
    role = "dispose-expired" if mode == "expired" else "dispose-revoked"
    env = _e(obs, f"{role}:intent.dispose")
    pending = obs["state_facts"]["pending_a_after"]
    history = obs["state_facts"]["intent_history_normalized"]
    auth = obs["state_facts"]["authorization_after"]
    verified_scope = env.get("verified_scope")
    return [
        _chk("authorization_state_matches_blocked_mode", True, {"exists": auth.get("exists"), "revoked": auth.get("revoked"), "mode": mode}, auth.get("exists") is True and (auth.get("revoked") is True if mode == "revoked" else auth.get("revoked") is False), kind="precondition"),
        _chk("pending_intent_was_seeded_before_dispose", True, {"pending_existed_before": obs["state_facts"].get("pending_existed_before"), "still_present_after": pending.get("exists")}, obs["state_facts"].get("pending_existed_before") is True, kind="precondition"),
        _chk("local_disposition_is_not_blocked_by_expired_or_revoked_auth", "PASS/INTENT_DISPOSED rc=0 write=false observed=false", f"{_state(env)}/{_reason(env)} rc={_rc(obs, f'{role}:intent.dispose')} write={_write(env)} observed={env.get('observed_transition')}", _rc(obs, f"{role}:intent.dispose") == 0 and _state(env) == "PASS" and _reason(env) == "INTENT_DISPOSED" and not _write(env) and env.get("observed_transition") is False),
        _chk("operator_disposition_archives_pending_locally", "pending removed + <uuid4>.operator-disposed.json", {"pending_exists": pending.get("exists"), "history": history}, pending.get("exists") is False and any(item == "<uuid4>.operator-disposed.json" for item in history)),
        _chk("dispose_under_inactive_auth_sends_zero_transport", {"calls": 0, "mutations": 0}, {"calls": obs["transport"]["call_count"], "mutations": obs["transport"]["mutation_count"]}, obs["transport"]["call_count"] == 0 and obs["transport"]["mutation_count"] == 0),
        _chk("dispose_reason_is_in_frozen_intent_dispose_whitelist", True, {"reason": _reason(env), "allowed": _reason_allowed(contract, env)}, _reason_allowed(contract, env)),
        _chk("dispose_does_not_claim_device_association_verified", "verified false or LOCAL_INTENT_METADATA/NONE scope with observed_transition=false", {"verified": env.get("verified"), "scope": verified_scope, "observed": env.get("observed_transition")}, env.get("observed_transition") is False and (env.get("verified") is not True or verified_scope in ("LOCAL_INTENT_METADATA", "NONE"))),
    ]


def eval_m2_001(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_m2_blocked(obs, contract, mode="expired")


def eval_m2_002(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    return _eval_m2_blocked(obs, contract, mode="revoked")


def eval_m2_003(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "dispose-offline:intent.dispose")
    pending = obs["state_facts"]["pending_a_after"]
    history = obs["state_facts"]["intent_history_normalized"]
    verified_scope = env.get("verified_scope")
    return [
        _chk("offline_dispose_is_local_safe_pass", "PASS/INTENT_DISPOSED rc=0 write=false observed=false", f"{_state(env)}/{_reason(env)} rc={_rc(obs, 'dispose-offline:intent.dispose')} write={_write(env)} observed={env.get('observed_transition')}", _rc(obs, "dispose-offline:intent.dispose") == 0 and _state(env) == "PASS" and _reason(env) == "INTENT_DISPOSED" and not _write(env) and env.get("observed_transition") is False),
        _chk("offline_dispose_archives_operator_disposed", {"pending_exists": False, "history": "<uuid4>.operator-disposed.json"}, {"pending_exists": pending.get("exists"), "history": history}, pending.get("exists") is False and any(item == "<uuid4>.operator-disposed.json" for item in history)),
        _chk("offline_dispose_makes_zero_transport_calls", {"calls": 0, "mutations": 0}, {"calls": obs["transport"]["call_count"], "mutations": obs["transport"]["mutation_count"]}, obs["transport"]["call_count"] == 0 and obs["transport"]["mutation_count"] == 0),
        _chk("offline_dispose_reason_is_allowed", True, _reason_allowed(contract, env), _reason_allowed(contract, env)),
        _chk("offline_dispose_does_not_claim_device_association_verified", "verified false or LOCAL_INTENT_METADATA/NONE scope, observed_transition=false", {"verified": env.get("verified"), "scope": verified_scope, "observed": env.get("observed_transition")}, env.get("observed_transition") is False and (env.get("verified") is not True or verified_scope in ("LOCAL_INTENT_METADATA", "NONE"))),
        _chk("offline_dispose_acquires_canonical_local_lock", True, obs["lock_facts"].get("canonical_lock_file_exists"), obs["lock_facts"].get("canonical_lock_file_exists") is True),
    ]


def eval_m2_004(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    env = _e(obs, "dispose-wrong-id:intent.dispose")
    pending = obs["state_facts"]["pending_a_after"]
    history = obs["state_facts"]["intent_history_normalized"]
    return [
        _chk("wrong_uuid_refused_with_no_pending_reason", "NOT_RUN/NO_PENDING_INTENT rc=40 write=false", f"{_state(env)}/{_reason(env)} rc={_rc(obs, 'dispose-wrong-id:intent.dispose')} write={_write(env)}", _rc(obs, "dispose-wrong-id:intent.dispose") == 40 and _state(env) == "NOT_RUN" and _reason(env) == "NO_PENDING_INTENT" and not _write(env)),
        _chk("wrong_uuid_leaves_pending_bytes_and_uuid_shape_intact", {"exists": True, "phase": "dispatched", "intent_id_shape": "uuid4_lowercase", "bytes_unchanged": True}, pending | {"bytes_unchanged": obs["state_facts"].get("pending_bytes_unchanged")}, pending.get("exists") is True and pending.get("phase") == "dispatched" and pending.get("intent_id_shape") == "uuid4_lowercase" and obs["state_facts"].get("pending_bytes_unchanged") is True),
        _chk("wrong_uuid_creates_no_history_and_zero_transport", {"history": [], "calls": 0, "mutations": 0}, {"history": history, "calls": obs["transport"]["call_count"], "mutations": obs["transport"]["mutation_count"]}, history == [] and obs["transport"]["call_count"] == 0 and obs["transport"]["mutation_count"] == 0),
        _chk("wrong_uuid_reason_allowed", True, _reason_allowed(contract, env), _reason_allowed(contract, env)),
    ]


EVALUATORS: dict[str, Callable[[dict[str, Any], dict[str, Any]], list[dict[str, Any]]]] = {
    "RT-B3-001": eval_b3_001,
    "RT-B3-002": eval_b3_002,
    "RT-B3-003": eval_b3_003,
    "RT-B3-004": eval_b3_004,
    "RT-B3-005": eval_b3_005,
    "RT-B3-006": eval_b3_006,
    "RT-B3-007": eval_b3_007,
    "RT-B3-008": eval_b3_008,
    "RT-B4-001": eval_b4_001,
    "RT-B4-002": eval_b4_002,
    "RT-B4-003": eval_b4_003,
    "RT-B4-004": eval_b4_004,
    "RT-B4-005": eval_b4_005,
    "RT-B4-006": eval_b4_006,
    "RT-B4-007": eval_b4_007,
    "RT-B4-008": eval_b4_008,
    "RT-B4-009": eval_b4_009,
    "RT-B4-010": eval_b4_010,
    "RT-B4-011": eval_b4_011,
    "RT-M1-001": eval_m1_001,
    "RT-M1-002": eval_m1_002,
    "RT-M1-003": eval_m1_003,
    "RT-M2-001": eval_m2_001,
    "RT-M2-002": eval_m2_002,
    "RT-M2-003": eval_m2_003,
    "RT-M2-004": eval_m2_004,
}


def common_checks(obs: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, Any]]:
    scan = obs["state_facts"].get("persisted_secret_scan", {})
    reason_checks: dict[str, bool] = {}
    for key, env in obs.get("envelopes", {}).items():
        if isinstance(env, dict):
            reason_checks[key] = _reason_allowed(contract, env)
    return [
        _chk("no_raw_fixture_serial_or_ssid_in_pending_history_or_auth_ssid", {"pending_raw_serial": False, "pending_history_auth_raw_ssid": False}, {"pending_raw_serial": scan.get("raw_serial_in_intent_or_history"), "pending_history_auth_raw_ssid": scan.get("raw_ssid_in_pending_history_or_auth")}, scan.get("raw_serial_in_intent_or_history") is False and scan.get("raw_ssid_in_pending_history_or_auth") is False),
        _chk("all_emitted_envelope_reasons_allowed_by_frozen_contract", "all outcomes whitelisted", reason_checks, all(reason_checks.values())),
    ]


def evaluate_case(case_id: str, obs: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    checks = EVALUATORS[case_id](obs, contract) + common_checks(obs, contract)
    preconditions_ok = all(item["ok"] for item in checks if item.get("kind") == "precondition")
    invariants_ok = all(item["ok"] for item in checks if item.get("kind") == "invariant")
    return {"checks": checks, "preconditions_ok": preconditions_ok, "invariant_holds": invariants_ok}

