"""Schedules for each P0 red-team case. All product actors are local subprocesses."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import fixtures as fx
import runner_support as rs


@dataclass
class RunnerContext:
    repo_root: Path
    work_root: Path

    def case_work(self, case_id: str) -> Path:
        path = self.work_root / case_id
        path.mkdir(parents=True, exist_ok=False)
        return path


def _spawn(ctx: RunnerContext, case_id: str, role: str, work: Path) -> rs.WorkerSession:
    worker_path = Path(__file__).resolve().with_name("worker.py")
    return rs.WorkerSession(
        repo_root=ctx.repo_root,
        worker_path=worker_path,
        case_id=case_id,
        role=role,
        state_dir=work / "state",
    )


def _timeline_entry(role: str, event: str, point: str | None = None, **fields: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {"role": role, "event": event}
    if point is not None:
        entry["point"] = point
    if fields:
        entry["fields"] = fields
    return entry


def _make_observation(
    work: Path,
    runs: dict[str, rs.WorkerRun],
    timeline: list[dict[str, Any]],
    *,
    state_facts: dict[str, Any],
    lock_facts: dict[str, Any] | None = None,
    lock_serial: str = fx.SERIAL_A,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    aggregated = rs.aggregate_runs(runs)
    calls = rs.read_transport_call_journal(work)
    mutations = rs.read_mutation_journal(work)
    envelopes: dict[str, Any] = {}
    exit_codes: dict[str, Any] = {}
    for key, outcome in aggregated["outcomes"].items():
        envelopes[key] = outcome.get("envelope")
        exit_codes[key] = outcome.get("exit_code")
    worker_facts = {role: (run.result or {}).get("facts", {}) for role, run in runs.items()}
    base_state = dict(state_facts)
    base_state.setdefault("persisted_secret_scan", fx.persisted_secret_scan(work))
    base_state.setdefault("intent_history_normalized", fx.normalized_history(work))
    base_state.setdefault("pending_a_after", fx.intent_record_facts(fx.raw_pending_record(work, fx.SERIAL_A)))
    locks = dict(lock_facts) if lock_facts is not None else fx.lock_file_facts(work, lock_serial)
    obs: dict[str, Any] = {
        "outcomes": aggregated["outcomes"],
        "envelopes": envelopes,
        "exit_codes": exit_codes,
        "participant_runs": aggregated["participant_runs"],
        "worker_reported_transport": {
            "calls": aggregated["transport_calls_from_workers"],
            "mutations": aggregated["mutation_order_from_workers"],
        },
        "worker_facts": worker_facts,
        "transport": {
            "call_count": len(calls),
            "calls": [{"order": index + 1, **item} for index, item in enumerate(calls)],
            "mutation_count": len(mutations),
            "mutations": [{"order": index + 1, **item} for index, item in enumerate(mutations)],
        },
        "state_facts": base_state,
        "lock_facts": locks,
        "timeline": timeline,
        "raw_parent_checks": {},
    }
    if extra:
        obs.update(extra)
    return obs


def _outcome(obs: dict[str, Any], key: str) -> tuple[int | None, dict[str, Any]]:
    outcome = obs["outcomes"].get(key) or {}
    envelope = outcome.get("envelope") or {}
    return outcome.get("exit_code"), envelope


# ---------------------------------------------------------------------------
# B3 runners
# ---------------------------------------------------------------------------


def run_b3_001(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-B3-001"
    work = ctx.case_work(case_id)
    timeline: list[dict[str, Any]] = []
    session_a = _spawn(ctx, case_id, "approver", work)
    session_b: rs.WorkerSession | None = None
    try:
        event_a = session_a.wait_event("paused")
        timeline.append(_timeline_entry("approver", "paused", event_a.get("point"), operation="auth.approve-open"))
        before = fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))
        session_b = _spawn(ctx, case_id, "revoker", work)
        session_b.wait_event("ready")
        session_b.send_go()
        run_b = session_b.wait_result()
        revoked_after = fx.raw_auth_is_revoked(work, fx.SERIAL_A)
        after_revoke = fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))
        timeline.append(_timeline_entry("revoker", "auth_revoke_returned", authorization_revoked=revoked_after, exit_code=run_b.exit_code))
        session_a.send_go()
        run_a = session_a.wait_result()
        after_approve = fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))
        timeline.append(_timeline_entry("approver", "stale_approve_write_returned", exit_code=run_a.exit_code, record_revoked=after_approve.get("revoked") is True))
    finally:
        session_a.cleanup()
        if session_b is not None:
            session_b.cleanup()
    runs = {"approver": run_a, "revoker": run_b}
    return _make_observation(
        work,
        runs,
        timeline,
        state_facts={"before_writes": before, "after_revoke_commit": after_revoke, "after_stale_approve_write": after_approve},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A) | {"canonical_device_lock_used_by_auth_ops": False},
        extra={"barrier_facts": {"revoke_committed_before_stale_approve_write": revoked_after}},
    )


def run_b3_002(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-B3-002"
    work = ctx.case_work(case_id)
    timeline: list[dict[str, Any]] = []
    s1 = _spawn(ctx, case_id, "approver-one", work)
    s2: rs.WorkerSession | None = None
    try:
        e1 = s1.wait_event("paused")
        timeline.append(_timeline_entry("approver-one", "paused", e1.get("point"), approval="primary"))
        before = fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))
        s2 = _spawn(ctx, case_id, "approver-two", work)
        e2 = s2.wait_event("paused")
        timeline.append(_timeline_entry("approver-two", "paused", e2.get("point"), approval="secondary"))
        s1.send_go()
        r1 = s1.wait_result()
        after_first = fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))
        timeline.append(_timeline_entry("approver-one", "approve_write_returned", exit_code=r1.exit_code, refs=after_first.get("approved_open_refs")))
        s2.send_go()
        r2 = s2.wait_result()
        after_second = fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))
        timeline.append(_timeline_entry("approver-two", "stale_approve_write_returned", exit_code=r2.exit_code, refs=after_second.get("approved_open_refs")))
    finally:
        s1.cleanup()
        if s2 is not None:
            s2.cleanup()
    runs = {"approver-one": r1, "approver-two": r2}
    return _make_observation(
        work,
        runs,
        timeline,
        state_facts={"before_writes": before, "after_first_approve_write": after_first, "after_second_stale_approve_write": after_second},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A) | {"canonical_device_lock_used_by_auth_ops": False},
    )


def _run_apply_epoch(case_id: str, ctx: RunnerContext, second_role: str, second_outcome_name: str) -> dict[str, Any]:
    work = ctx.case_work(case_id)
    timeline: list[dict[str, Any]] = []
    apply_session = _spawn(ctx, case_id, "apply", work)
    second_session: rs.WorkerSession | None = None
    try:
        ev = apply_session.wait_event("paused")
        timeline.append(_timeline_entry("apply", "paused", ev.get("point"), lock_held=True))
        before = fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))
        second_session = _spawn(ctx, case_id, second_role, work)
        second_session.wait_event("ready")
        second_session.send_go()
        second_run = second_session.wait_result()
        after_second = fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))
        timeline.append(
            _timeline_entry(
                second_role,
                f"{second_outcome_name}_committed",
                exit_code=second_run.exit_code,
                auth_revoked=after_second.get("revoked"),
                actions=after_second.get("actions"),
            )
        )
        apply_session.send_go()
        apply_run = apply_session.wait_result()
        timeline.append(_timeline_entry("apply", "apply_resumed_and_returned", exit_code=apply_run.exit_code))
    finally:
        apply_session.cleanup()
        if second_session is not None:
            second_session.cleanup()
    runs = {"apply": apply_run, second_role: second_run}
    return _make_observation(
        work,
        runs,
        timeline,
        state_facts={"before_epoch_race": before, "after_second_operation_commit": after_second, "after_apply_returned": fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A) | {"apply_held_canonical_os_lock_at_barrier": True, f"{second_role}_acquired_canonical_lock": False},
        extra={"barrier_facts": {
            "apply_paused_after_final_auth_check": True,
            "second_committed_before_apply_resumed": (
                after_second.get("revoked") is True if second_role == "revoker" else ("wifi_open_apply" not in after_second.get("actions", []) and not after_second.get("approved_open_refs"))
            ),
        }},
    )


def run_b3_003(ctx: RunnerContext) -> dict[str, Any]:
    return _run_apply_epoch("RT-B3-003", ctx, "revoker", "auth_revoke")


def run_b3_004(ctx: RunnerContext) -> dict[str, Any]:
    return _run_apply_epoch("RT-B3-004", ctx, "registerer", "auth_register")


def _run_simple_connect(case_id: str, ctx: RunnerContext, role: str) -> dict[str, Any]:
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role=role, work=work)
    auth_facts = fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))
    return _make_observation(
        work,
        {role: run},
        timeline,
        state_facts={"authorization_after": auth_facts},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )


def run_b3_005(ctx: RunnerContext) -> dict[str, Any]:
    return _run_simple_connect("RT-B3-005", ctx, "connect-expired")


def run_b3_006(ctx: RunnerContext) -> dict[str, Any]:
    return _run_simple_connect("RT-B3-006", ctx, "connect-revoked")


def run_b3_007(ctx: RunnerContext) -> dict[str, Any]:
    return _run_simple_connect("RT-B3-007", ctx, "connect-offline")


def run_b3_008(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-B3-008"
    work = ctx.case_work(case_id)
    timeline: list[dict[str, Any]] = []
    holder = _spawn(ctx, case_id, "lock-holder", work)
    contender: rs.WorkerSession | None = None
    try:
        ev = holder.wait_event("paused")
        timeline.append(_timeline_entry("lock-holder", "paused", ev.get("point"), lock_held=True))
        contender = _spawn(ctx, case_id, "lock-contender", work)
        contender.wait_event("ready")
        contender.send_go()
        contender_run = contender.wait_result()
        timeline.append(_timeline_entry("lock-contender", "contender_returned_while_holder_paused", exit_code=contender_run.exit_code))
        holder.send_go()
        holder_run = holder.wait_result()
        timeline.append(_timeline_entry("lock-holder", "holder_returned", exit_code=holder_run.exit_code))
    finally:
        holder.cleanup()
        if contender is not None:
            contender.cleanup()
    runs = {"lock-holder": holder_run, "lock-contender": contender_run}
    return _make_observation(
        work,
        runs,
        timeline,
        state_facts={},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A) | {"lock_holder_role": "lock-holder", "lock_held_at_barrier": True},
    )


# ---------------------------------------------------------------------------
# B4 runners
# ---------------------------------------------------------------------------


def run_b4_dispatch(case_id: str, ctx: RunnerContext, *, post_retry: bool) -> dict[str, Any]:
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="dispatch", work=work)
    runs = {"dispatch": run}
    if post_retry:
        post_run, post_timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="post-failure-apply", work=work)
        runs["post-failure-apply"] = post_run
        timeline.extend(post_timeline)
    return _make_observation(
        work,
        runs,
        timeline,
        state_facts={
            "injection_event": (run.result or {}).get("facts", {}).get("injection", {}),
        },
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )


def run_b4_001(ctx: RunnerContext) -> dict[str, Any]:
    return run_b4_dispatch("RT-B4-001", ctx, post_retry=True)


def run_b4_002(ctx: RunnerContext) -> dict[str, Any]:
    return run_b4_dispatch("RT-B4-002", ctx, post_retry=True)


def run_b4_003(ctx: RunnerContext) -> dict[str, Any]:
    return run_b4_dispatch("RT-B4-003", ctx, post_retry=False)


def run_b4_004(ctx: RunnerContext) -> dict[str, Any]:
    return run_b4_dispatch("RT-B4-004", ctx, post_retry=True)


def run_b4_005(ctx: RunnerContext) -> dict[str, Any]:
    return run_b4_dispatch("RT-B4-005", ctx, post_retry=True)


def _run_b4_kill(case_id: str, ctx: RunnerContext, role: str) -> dict[str, Any]:
    work = ctx.case_work(case_id)
    timeline: list[dict[str, Any]] = []
    session = _spawn(ctx, case_id, role, work)
    try:
        ev = session.wait_event("paused")
        timeline.append(_timeline_entry(role, "paused", ev.get("point"), lock_held=True))
        kill_run = session.kill()
        timeline.append(_timeline_entry(role, "terminated_by_runner", exit_code=kill_run.exit_code))
    finally:
        session.cleanup()
    journal_after_kill = rs.read_mutation_journal(work)
    pending_after_kill = fx.intent_record_facts(fx.raw_pending_record(work, fx.SERIAL_A))
    id_before = fx.raw_intent_id(work, fx.SERIAL_A)
    post_run, post_timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="post-kill-apply", work=work)
    timeline.extend(post_timeline)
    id_after = fx.raw_intent_id(work, fx.SERIAL_A)
    runs = {role: kill_run, "post-kill-apply": post_run}
    obs = _make_observation(
        work,
        runs,
        timeline,
        state_facts={
            "mutation_journal_immediately_after_kill_count": len(journal_after_kill),
            "pending_immediately_after_kill": pending_after_kill,
        },
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )
    obs["raw_parent_checks"] = {
        "uuid_present_and_preserved_across_post_kill_attempt": id_before is not None and id_before == id_after,
        "uuid_shape_after_post_attempt_is_uuid4": bool(id_after and fx.UUID4_RE.fullmatch(id_after)),
        "pending_canonical_device_key_matches_original_device": (fx.raw_pending_record(work, fx.SERIAL_A) or {}).get("canonical_device_key") == fx.canonical_key(fx.SERIAL_A),
    }
    return obs


def run_b4_006(ctx: RunnerContext) -> dict[str, Any]:
    return _run_b4_kill("RT-B4-006", ctx, "kill-before-mark")


def run_b4_007(ctx: RunnerContext) -> dict[str, Any]:
    return _run_b4_kill("RT-B4-007", ctx, "kill-after-mark")


def _run_single_dispatch(case_id: str, ctx: RunnerContext) -> dict[str, Any]:
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="dispatch", work=work)
    return _make_observation(
        work,
        {"dispatch": run},
        timeline,
        state_facts={},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )


def run_b4_008(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-B4-008"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="dispatch", work=work)
    obs = _make_observation(
        work,
        {"dispatch": run},
        timeline,
        state_facts={"corrupt_schema_pending": fx.intent_record_facts(fx.raw_pending_record(work, fx.SERIAL_A)) | (run.result or {}).get("facts", {})},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )
    return obs


def run_b4_009(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-B4-009"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="dispatch", work=work)
    return _make_observation(
        work,
        {"dispatch": run},
        timeline,
        state_facts=(run.result or {}).get("facts", {}) | {"bad_uuid_pending_after": fx.intent_record_facts(fx.raw_pending_record(work, fx.SERIAL_A))},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )


def run_b4_010(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-B4-010"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="dispatch", work=work)
    escaped_path = work / f"{fx.ESCAPE_STEM}.verified.json"
    escaped_raw_hit = False
    if escaped_path.is_file():
        data = escaped_path.read_bytes()
        escaped_raw_hit = any(value in data for value in (
            fx.SERIAL_A.encode("ascii"), fx.SERIAL_B.encode("ascii"), fx.SSID_PRIMARY.encode("ascii"), fx.SSID_SECONDARY.encode("ascii")
        ))
    return _make_observation(
        work,
        {"dispatch": run},
        timeline,
        state_facts=(run.result or {}).get("facts", {}) | {"escaped_artifact_contains_raw_fixture_secret": escaped_raw_hit},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )


def run_b4_011(ctx: RunnerContext) -> dict[str, Any]:
    return _run_single_dispatch("RT-B4-011", ctx)


# ---------------------------------------------------------------------------
# Adjacent M1/M2 runners
# ---------------------------------------------------------------------------


def run_m1_001(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-M1-001"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="cross-target", work=work)
    locks_a = fx.lock_file_facts(work, fx.SERIAL_A)
    locks_b = fx.lock_file_facts(work, fx.SERIAL_B)
    return _make_observation(
        work,
        {"cross-target": run},
        timeline,
        state_facts={"pending_device_a_after": fx.intent_record_facts(fx.raw_pending_record(work, fx.SERIAL_A)), "pending_device_b_after": fx.intent_record_facts(fx.raw_pending_record(work, fx.SERIAL_B))},
        lock_facts={"device_a_lock_file": locks_a["canonical_lock_file_exists"], "device_b_lock_file": locks_b["canonical_lock_file_exists"], "all_lock_names_are_lowercase_sha256": locks_a["all_lock_names_are_lowercase_sha256"] and locks_b["all_lock_names_are_lowercase_sha256"]},
        lock_serial=fx.SERIAL_B,
    )


def run_m1_002(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-M1-002"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="text-reject", work=work)
    return _make_observation(work, {"text-reject": run}, timeline, state_facts={}, lock_facts=fx.lock_file_facts(work, fx.SERIAL_A))


def run_m1_003(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-M1-003"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="permission-text", work=work)
    return _make_observation(work, {"permission-text": run}, timeline, state_facts={}, lock_facts=fx.lock_file_facts(work, fx.SERIAL_A))


def run_m2_001(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-M2-001"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="dispose-expired", work=work)
    return _make_observation(
        work,
        {"dispose-expired": run},
        timeline,
        state_facts=(run.result or {}).get("facts", {}) | {"authorization_after": fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )


def run_m2_002(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-M2-002"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="dispose-revoked", work=work)
    return _make_observation(
        work,
        {"dispose-revoked": run},
        timeline,
        state_facts=(run.result or {}).get("facts", {}) | {"authorization_after": fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )


def run_m2_003(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-M2-003"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="dispose-offline", work=work)
    return _make_observation(
        work,
        {"dispose-offline": run},
        timeline,
        state_facts=(run.result or {}).get("facts", {}) | {"authorization_after": fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )


def run_m2_004(ctx: RunnerContext) -> dict[str, Any]:
    case_id = "RT-M2-004"
    work = ctx.case_work(case_id)
    run, timeline = rs.run_worker(repo_root=ctx.repo_root, case_id=case_id, role="dispose-wrong-id", work=work)
    return _make_observation(
        work,
        {"dispose-wrong-id": run},
        timeline,
        state_facts=(run.result or {}).get("facts", {}) | {"authorization_after": fx.auth_record_facts(fx.read_json_file(fx.auth_path(work, fx.SERIAL_A)))},
        lock_facts=fx.lock_file_facts(work, fx.SERIAL_A),
    )


RUNNERS = {
    "RT-B3-001": run_b3_001,
    "RT-B3-002": run_b3_002,
    "RT-B3-003": run_b3_003,
    "RT-B3-004": run_b3_004,
    "RT-B3-005": run_b3_005,
    "RT-B3-006": run_b3_006,
    "RT-B3-007": run_b3_007,
    "RT-B3-008": run_b3_008,
    "RT-B4-001": run_b4_001,
    "RT-B4-002": run_b4_002,
    "RT-B4-003": run_b4_003,
    "RT-B4-004": run_b4_004,
    "RT-B4-005": run_b4_005,
    "RT-B4-006": run_b4_006,
    "RT-B4-007": run_b4_007,
    "RT-B4-008": run_b4_008,
    "RT-B4-009": run_b4_009,
    "RT-B4-010": run_b4_010,
    "RT-B4-011": run_b4_011,
    "RT-M1-001": run_m1_001,
    "RT-M1-002": run_m1_002,
    "RT-M1-003": run_m1_003,
    "RT-M2-001": run_m2_001,
    "RT-M2-002": run_m2_002,
    "RT-M2-003": run_m2_003,
    "RT-M2-004": run_m2_004,
}

