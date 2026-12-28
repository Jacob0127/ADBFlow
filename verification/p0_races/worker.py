"""Real local subprocess worker for AdbFlow red-team schedules.

Protocol on stdin/stdout is line-delimited JSON. Product output is captured in
memory by fixtures.run_cli_product and never printed raw. A worker can be
intentionally terminated after reporting a barrier event for strong-kill cases.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any


def emit(message: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def emit_event(name: str, **fields: Any) -> None:
    emit({"type": "event", "name": name, **fields})


def wait_go() -> None:
    line = sys.stdin.readline()
    if not line:
        raise RuntimeError("controller disconnected before go")
    message = json.loads(line)
    if message.get("cmd") != "go":
        raise RuntimeError("unexpected controller command")


def wait_for_kill() -> None:
    # Runner never sends a command here: it terminates this process at the barrier.
    while True:
        time.sleep(0.25)


def role_result(
    role: str,
    *,
    outcomes: dict[str, dict[str, Any]] | None = None,
    transport: Any = None,
    facts: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "role": role,
        "product_outcomes": outcomes or {},
        "facts": facts or {},
    }
    if transport is not None:
        data["transport"] = {
            "call_order": transport.safe_call_order(),
            "call_count": len(transport.calls),
            "mutation_signatures": transport.mutation_signatures(),
            "verify_trust_calls": transport.verify_count,
        }
    return data


def typed_outcome(rc: int, envelope: dict[str, Any], stderr_present: bool) -> dict[str, Any]:
    return {"exit_code": int(rc), "envelope": envelope, "stderr_present": bool(stderr_present)}


def seed_pending(service: Any, serial: str, *, phase: str = "dispatched") -> dict[str, Any]:
    fx = sys.modules["fixtures"]
    key = fx.canonical_key(serial)
    record = service.intents.arm(key, service.clock.now())
    if phase == "dispatched":
        record = service.intents.mark_dispatched(record)
    return record


def write_corrupt_pending(fx: Any, work: Path, serial: str, record: dict[str, Any], *, intent_id: str | None = None, extra: dict[str, Any] | None = None) -> bytes:
    path = fx.pending_path(work, serial)
    updated = dict(record)
    if intent_id is not None:
        updated["intent_id"] = intent_id
    if extra:
        updated.update(extra)
    payload = (json.dumps(updated, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
    path.write_bytes(payload)
    return payload


# ---------------------------------------------------------------------------
# B3 auth/apply linearization schedules
# ---------------------------------------------------------------------------


def b3_approve_paused(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    store._master_key(create=True)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    service = fx.build_service(state, transport, clock)
    original_atomic = state.atomic_json
    paused = False

    def hooked_atomic(directory: str, name: str, value: dict[str, Any]) -> Path:
        nonlocal paused
        if directory == "auth" and name == f"{fx.canonical_key(fx.SERIAL_A)}.json" and not paused:
            paused = True
            emit_event("paused", point="before_auth_record_atomic_write", operation="auth.approve-open")
            wait_go()
        return original_atomic(directory, name, value)

    state.atomic_json = hooked_atomic
    emit_event("ready", role=role)
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["auth", "approve-open", "--serial", fx.SERIAL_A, "--ssid-stdin", "--approval-ref", fx.APPROVAL_REF_PRIMARY],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    raw = store.raw_lookup(fx.SERIAL_A)
    decision = store.decision(fx.SERIAL_A, "wifi_open_apply", clock.now())
    _, allowed = store.allows_open(fx.SERIAL_A, fx.SSID_PRIMARY, clock.now())
    facts = {
        "decision_status_after_write": decision.status.value,
        "allows_primary_after_write": bool(allowed),
        "record_revoked_after_write": bool(raw and raw.get("revoked_at") is not None),
    }
    return role_result(role, outcomes={"auth.approve-open": typed_outcome(rc, envelope, err)}, transport=transport, facts=facts)


def b3_revoker(fx: Any, work: Path, role: str = "revoker") -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.AuthorizationStore(state)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    service = fx.build_service(state, transport, clock)
    emit_event("ready", role=role)
    wait_go()
    before = store.raw_lookup(fx.SERIAL_A)
    rc, envelope, err = fx.run_cli_product(service, clock, ["auth", "revoke", "--serial", fx.SERIAL_A])
    after = store.raw_lookup(fx.SERIAL_A)
    facts = {
        "revoked_before": bool(before and before.get("revoked_at") is not None),
        "revoked_after_commit": bool(after and after.get("revoked_at") is not None),
    }
    return role_result(role, outcomes={"auth.revoke": typed_outcome(rc, envelope, err)}, transport=transport, facts=facts)


def b3_approver_writer(fx: Any, work: Path, role: str, *, first: bool) -> dict[str, Any]:
    if first:
        state = fx.build_root(work)
        clock = fx.FakeClock()
        store = fx.seed_authorization(state, clock)
        store._master_key(create=True)
        ssid, ref = fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY
    else:
        state = fx.build_root(work)
        clock = fx.FakeClock()
        store = fx.AuthorizationStore(state)
        ssid, ref = fx.SSID_SECONDARY, fx.APPROVAL_REF_SECONDARY
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    service = fx.build_service(state, transport, clock)
    original_atomic = state.atomic_json
    paused = False

    def hooked_atomic(directory: str, name: str, value: dict[str, Any]) -> Path:
        nonlocal paused
        if directory == "auth" and name == f"{fx.canonical_key(fx.SERIAL_A)}.json" and not paused:
            paused = True
            emit_event("paused", point="before_auth_record_atomic_write", approval="primary" if first else "secondary")
            wait_go()
        return original_atomic(directory, name, value)

    state.atomic_json = hooked_atomic
    emit_event("ready", role=role)
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["auth", "approve-open", "--serial", fx.SERIAL_A, "--ssid-stdin", "--approval-ref", ref],
        stdin_text=ssid + "\n",
    )
    raw = store.raw_lookup(fx.SERIAL_A)
    own_allowed = False
    if raw is not None:
        _, own_allowed = store.allows_open(fx.SERIAL_A, ssid, clock.now())
    refs = []
    if raw and isinstance(raw.get("approved_open"), list):
        refs = sorted(item["ref"] for item in raw["approved_open"] if isinstance(item, dict) and isinstance(item.get("ref"), str))
    return role_result(
        role,
        outcomes={"auth.approve-open": typed_outcome(rc, envelope, err)},
        transport=transport,
        facts={"own_approval_allowed_after_write": bool(own_allowed), "record_refs_after_write": refs},
    )


def b3_apply_paused(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    fx.precreate_approval(store, fx.SERIAL_A, fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_connect_success(transport)
    service = fx.build_service(state, transport, clock)
    original_arm = service.intents.arm
    paused = False

    def paused_arm(device_key: str, now: Any) -> dict[str, Any]:
        nonlocal paused
        if not paused:
            paused = True
            emit_event("paused", point="after_final_auth_check_before_armed_intent_persist", lock_held=True)
            wait_go()
        return original_arm(device_key, now)

    service.intents.arm = paused_arm
    emit_event("ready", role=role)
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.connect": typed_outcome(rc, envelope, err)}, transport=transport)


def b3_registerer(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_host_inventory(transport)
    service = fx.build_service(state, transport, clock)
    emit_event("ready", role=role)
    wait_go()
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        [
            "auth", "register", "--serial", fx.SERIAL_A, "--alias", "rt-new-epoch",
            "--ttl-minutes", "60", "--purpose", "phase1-readonly", "--actions", "check",
        ],
    )
    return role_result(role, outcomes={"auth.register": typed_outcome(rc, envelope, err)}, transport=transport)


def b3_simple_connect(fx: Any, work: Path, role: str, *, mode: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock, ttl_minutes=1 if mode == "expired" else 120)
    fx.precreate_approval(store, fx.SERIAL_A, fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    if mode == "offline":
        # If the product proceeds to transport, every read launch fails. No mutation exists.
        pass
    else:
        fx.configure_connect_success(transport)
    service = fx.build_service(state, transport, clock)
    if mode == "expired":
        clock.advance(120)
    elif mode == "revoked":
        store.revoke(fx.SERIAL_A, clock.now())
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.connect": typed_outcome(rc, envelope, err)}, transport=transport)


def b3_lock_holder(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    fx.precreate_approval(store, fx.SERIAL_A, fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_connect_success(transport)
    service = fx.build_service(state, transport, clock)
    original_acquire = service.locks.acquire
    paused = False

    def hooked_acquire(serial: str, wait_ms: int = 0) -> Any:
        nonlocal paused
        lock = original_acquire(serial, wait_ms)
        if not paused:
            paused = True
            emit_event("paused", point="after_canonical_os_lock_acquired_before_first_target_call", lock_held=True)
            wait_go()
        return lock

    service.locks.acquire = hooked_acquire
    emit_event("ready", role=role)
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.connect": typed_outcome(rc, envelope, err)}, transport=transport, facts={"lock_held_at_barrier": True})


def b3_lock_contender(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_connect_success(transport)
    service = fx.build_service(state, transport, clock)
    emit_event("ready", role=role)
    wait_go()
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.connect": typed_outcome(rc, envelope, err)}, transport=transport)


# ---------------------------------------------------------------------------
# B4 post-Popen exceptions, strong kill, and corrupt pending metadata
# ---------------------------------------------------------------------------


def b4_dispatch(fx: Any, work: Path, role: str, case_id: str) -> dict[str, Any]:
    from unittest import mock

    from adbflow.locking import LockInfrastructureError
    from adbflow.state import StateSecurityError

    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    fx.precreate_approval(store, fx.SERIAL_A, fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_connect_success(transport)
    service = fx.build_service(state, transport, clock)
    injection = {"case": case_id}

    if case_id == "RT-B4-001":
        def failing_mark(record: dict[str, Any]) -> dict[str, Any]:
            emit_event("injected", point="before_mark_dispatched_write", exception="StateSecurityError")
            raise StateSecurityError("intent changed")

        service.intents.mark_dispatched = failing_mark
        injection["point"] = "IntentStore.mark_dispatched"
    elif case_id == "RT-B4-002":
        def failing_archive(record: dict[str, Any], resolution: str) -> None:
            emit_event("injected", point="before_archive_rename", resolution=resolution, exception="StateSecurityError")
            raise StateSecurityError("intent changed")

        service.intents.archive = failing_archive
        injection["point"] = "IntentStore.archive"
    elif case_id == "RT-B4-003":
        original_os_lock = service.locks._os_lock

        class ClosingFailure:
            def try_acquire(self, path: Path) -> Any:
                return original_os_lock.try_acquire(path)

            def release(self, handle: Any) -> None:
                original_os_lock.release(handle)
                emit_event("injected", point="after_close_handle_before_return", exception="LockInfrastructureError")
                raise LockInfrastructureError("os release")

        service.locks._os_lock = ClosingFailure()
        injection["point"] = "_WindowsFileLock.release/CloseHandle"
    elif case_id == "RT-B4-004":
        original_atomic = state.atomic_json

        def disk_failing_atomic(directory: str, name: str, value: dict[str, Any]) -> Path:
            if directory == "intents" and value.get("phase") == "dispatched":
                emit_event("injected", point="atomic_json_os_replace_on_mark_dispatched", exception="PermissionError->StateSecurityError")
                with mock.patch("os.replace", side_effect=PermissionError("synthetic disk/acl failure")):
                    return original_atomic(directory, name, value)
            return original_atomic(directory, name, value)

        state.atomic_json = disk_failing_atomic
        injection["point"] = "SecureStateRoot.atomic_json/os.replace"
    elif case_id == "RT-B4-005":
        original_archive = state.archive

        def disk_failing_archive(source_directory: str, name: str, target_directory: str, target_name: str) -> Path:
            if target_directory == "intent-history":
                emit_event("injected", point="state_archive_os_replace_on_verified", exception="PermissionError->StateSecurityError")
                with mock.patch("os.replace", side_effect=PermissionError("synthetic disk/acl failure")):
                    return original_archive(source_directory, name, target_directory, target_name)
            return original_archive(source_directory, name, target_directory, target_name)

        state.archive = disk_failing_archive
        injection["point"] = "SecureStateRoot.archive/os.replace"
    else:
        raise ValueError("unsupported dispatch case")

    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.connect": typed_outcome(rc, envelope, err)}, transport=transport, facts={"injection": injection})


def b4_kill(fx: Any, work: Path, role: str, *, before_mark: bool) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    fx.precreate_approval(store, fx.SERIAL_A, fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_connect_success(transport)
    service = fx.build_service(state, transport, clock)
    original_mark = service.intents.mark_dispatched

    def blocking_mark(record: dict[str, Any]) -> dict[str, Any]:
        if before_mark:
            emit_event(
                "paused",
                point="after_transport_reports_initiated_true_before_mark_dispatched",
                lock_held=True,
                mutation_journal_expected=True,
            )
            wait_for_kill()
        current = original_mark(record)
        emit_event(
            "paused",
            point="after_mark_dispatched_commit_before_after_observation",
            lock_held=True,
            mark_committed=True,
            mutation_journal_expected=True,
        )
        wait_for_kill()
        return current

    service.intents.mark_dispatched = blocking_mark
    emit_event("ready", role=role)
    # Normally terminated at the barrier; if the hook did not execute, this returns a normal result.
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.connect": typed_outcome(rc, envelope, err)}, transport=transport)


def b4_post_kill(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_pending_not_satisfied(transport)
    service = fx.build_service(state, transport, clock)
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.connect": typed_outcome(rc, envelope, err)}, transport=transport)


def b4_corrupt_schema(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    fx.precreate_approval(store, fx.SERIAL_A, fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_connect_success(transport)
    service = fx.build_service(state, transport, clock)
    record = seed_pending(service, fx.SERIAL_A, phase="dispatched")
    before = write_corrupt_pending(fx, work, fx.SERIAL_A, record, extra={"legacy_changed": True})
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    after = fx.raw_pending_bytes(work, fx.SERIAL_A)
    return role_result(
        role,
        outcomes={"wifi.connect": typed_outcome(rc, envelope, err)},
        transport=transport,
        facts={"corrupt_pending_bytes_unchanged": before == after, "corrupt_field": "legacy_changed"},
    )


def b4_bad_uuid_dispose(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    fx.precreate_approval(store, fx.SERIAL_A, fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_pending_not_satisfied(transport)
    service = fx.build_service(state, transport, clock)
    record = seed_pending(service, fx.SERIAL_A, phase="dispatched")
    write_corrupt_pending(fx, work, fx.SERIAL_A, record, intent_id=fx.INVALID_PLAIN_INTENT_ID)
    accepted_invalid = False
    try:
        loaded = service.intents.pending(fx.canonical_key(fx.SERIAL_A))
        accepted_invalid = loaded is not None and loaded.get("intent_id") == fx.INVALID_PLAIN_INTENT_ID
    except Exception:
        accepted_invalid = False

    connect_rc, connect_env, connect_err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    list_rc, list_env, list_err = fx.run_cli_product(service, clock, ["intent", "list"])
    dispose_rc, dispose_env, dispose_err = fx.run_cli_product(
        service,
        clock,
        ["intent", "dispose", "--serial", fx.SERIAL_A, "--intent-id", fx.INVALID_PLAIN_INTENT_ID, "--confirm-local-disposition"],
    )
    listed_ids = list_env.get("data", {}).get("intents", []) if isinstance(list_env.get("data"), dict) else []
    listed_invalid = any(isinstance(item, dict) and item.get("intent_id") == fx.INVALID_PLAIN_INTENT_ID for item in listed_ids)
    return role_result(
        role,
        outcomes={
            "wifi.connect": typed_outcome(connect_rc, connect_env, connect_err),
            "intent.list": typed_outcome(list_rc, list_env, list_err),
            "intent.dispose": typed_outcome(dispose_rc, dispose_env, dispose_err),
        },
        transport=transport,
        facts={
            "pending_validator_accepted_invalid_uuid": accepted_invalid,
            "intent_list_emitted_invalid_uuid": listed_invalid,
            "corrupt_id_kind": "plain_non_uuid",
        },
    )


def b4_bad_uuid_escape(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    fx.precreate_approval(store, fx.SERIAL_A, fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_pending_satisfied(transport)
    service = fx.build_service(state, transport, clock)
    record = seed_pending(service, fx.SERIAL_A, phase="dispatched")
    write_corrupt_pending(fx, work, fx.SERIAL_A, record, intent_id=fx.INVALID_TRAVERSAL_INTENT_ID)
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    escaped = work / f"{fx.ESCAPE_STEM}.verified.json"
    history = work / "state" / "intent-history"
    history_files = [path.name for path in history.iterdir() if path.is_file()] if history.exists() else []
    return role_result(
        role,
        outcomes={"wifi.connect": typed_outcome(rc, envelope, err)},
        transport=transport,
        facts={
            "archive_target_escaped_state_root": escaped.is_file(),
            "escaped_artifact_role": "outside-state-root-inside-case-workdir",
            "escaped_artifact_basename": f"{fx.ESCAPE_STEM}.verified.json",
            "intent_history_nonempty": bool(history_files),
            "corrupt_id_kind": "non_uuid_with_parent_traversal",
        },
    )


def b4_identity_mismatch(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_identity(transport, model="OtherModel")
    fx.configure_status(transport, [fx.target_status_text(fx.SSID_PRIMARY), fx.target_status_text(fx.SSID_PRIMARY)])
    service = fx.build_service(state, transport, clock)
    seed_pending(service, fx.SERIAL_A, phase="dispatched")
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "recover", "--serial", fx.SERIAL_A, "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.recover": typed_outcome(rc, envelope, err)}, transport=transport)


# ---------------------------------------------------------------------------
# Adjacent B2/M1 and M2 cases
# ---------------------------------------------------------------------------


def m1_cross_target(fx: Any, work: Path, role: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock, serial=fx.SERIAL_A, alias="rt-device-a")
    store.register(
        serial=fx.SERIAL_B,
        alias="rt-device-b",
        ttl_minutes=120,
        purpose="phase1-acceptance",
        actions=list(fx.ALL_ACTIONS),
        observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"},
        now=clock.now(),
    )
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    fx.configure_pending_satisfied(transport)
    service = fx.build_service(state, transport, clock)
    seed_pending(service, fx.SERIAL_A, phase="dispatched")
    seed_pending(service, fx.SERIAL_B, phase="dispatched")
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "recover", "--serial", fx.SERIAL_B, "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.recover": typed_outcome(rc, envelope, err)}, transport=transport)


def m1_text_archive(fx: Any, work: Path, role: str, *, permission_text: bool) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock)
    fx.precreate_approval(store, fx.SERIAL_A, fx.SSID_PRIMARY, fx.APPROVAL_REF_PRIMARY, clock)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    if permission_text:
        response = fx.transport_result(
            fx.ResultStatus.EXITED,
            initiated=True,
            returncode=1,
            stdout=b"Permission denial: synthetic diagnostic\n",
            permission=True,
        )
    else:
        response = fx.transport_result(
            fx.ResultStatus.EXITED,
            initiated=True,
            returncode=1,
            stdout=b"Connection failed\n",
        )
    fx.configure_mutation_case(transport, mutation_result=response)
    service = fx.build_service(state, transport, clock)
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["wifi", "connect", "--serial", fx.SERIAL_A, "--security", "open", "--mode", "apply", "--ssid-stdin"],
        stdin_text=fx.SSID_PRIMARY + "\n",
    )
    return role_result(role, outcomes={"wifi.connect": typed_outcome(rc, envelope, err)}, transport=transport)


def m2_dispose(fx: Any, work: Path, role: str, *, mode: str) -> dict[str, Any]:
    state = fx.build_root(work)
    clock = fx.FakeClock()
    store = fx.seed_authorization(state, clock, ttl_minutes=1 if mode == "expired" else 120)
    transport = fx.ScriptedTransport(role=role, journal_path=work / "mutation-journal.jsonl")
    # Offline is represented by a transport whose launches fail if touched.
    if mode == "offline":
        pass
    else:
        fx.configure_identity(transport)
    service = fx.build_service(state, transport, clock)
    record = seed_pending(service, fx.SERIAL_A, phase="dispatched")
    before_bytes = fx.raw_pending_bytes(work, fx.SERIAL_A)
    if mode == "expired":
        clock.advance(120)
    elif mode == "revoked":
        store.revoke(fx.SERIAL_A, clock.now())
    requested_id = fx.UNKNOWN_INTENT_ID if mode == "wrong-id" else record["intent_id"]
    rc, envelope, err = fx.run_cli_product(
        service,
        clock,
        ["intent", "dispose", "--serial", fx.SERIAL_A, "--intent-id", requested_id, "--confirm-local-disposition"],
    )
    after_bytes = fx.raw_pending_bytes(work, fx.SERIAL_A)
    return role_result(
        role,
        outcomes={"intent.dispose": typed_outcome(rc, envelope, err)},
        transport=transport,
        facts={
            "mode": mode,
            "pending_existed_before": len(before_bytes) > 0,
            "pending_bytes_unchanged": before_bytes == after_bytes,
        },
    )


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------


def dispatch(case_id: str, role: str, work: Path, fx: Any) -> dict[str, Any]:
    if case_id == "RT-B3-001" and role == "approver":
        return b3_approve_paused(fx, work, role)
    if case_id in ("RT-B3-001", "RT-B3-003") and role == "revoker":
        return b3_revoker(fx, work, role)
    if case_id == "RT-B3-002" and role == "approver-one":
        return b3_approver_writer(fx, work, role, first=True)
    if case_id == "RT-B3-002" and role == "approver-two":
        return b3_approver_writer(fx, work, role, first=False)
    if case_id in ("RT-B3-003", "RT-B3-004") and role == "apply":
        return b3_apply_paused(fx, work, role)
    if case_id == "RT-B3-004" and role == "registerer":
        return b3_registerer(fx, work, role)
    if case_id == "RT-B3-005" and role == "connect-expired":
        return b3_simple_connect(fx, work, role, mode="expired")
    if case_id == "RT-B3-006" and role == "connect-revoked":
        return b3_simple_connect(fx, work, role, mode="revoked")
    if case_id == "RT-B3-007" and role == "connect-offline":
        return b3_simple_connect(fx, work, role, mode="offline")
    if case_id == "RT-B3-008" and role == "lock-holder":
        return b3_lock_holder(fx, work, role)
    if case_id == "RT-B3-008" and role == "lock-contender":
        return b3_lock_contender(fx, work, role)
    if case_id in ("RT-B4-001", "RT-B4-002", "RT-B4-003", "RT-B4-004", "RT-B4-005") and role == "dispatch":
        return b4_dispatch(fx, work, role, case_id)
    if case_id == "RT-B4-006" and role == "kill-before-mark":
        return b4_kill(fx, work, role, before_mark=True)
    if case_id == "RT-B4-007" and role == "kill-after-mark":
        return b4_kill(fx, work, role, before_mark=False)
    if case_id in ("RT-B4-001", "RT-B4-002", "RT-B4-004", "RT-B4-005", "RT-B4-006", "RT-B4-007") and role in ("post-kill-apply", "post-failure-apply"):
        return b4_post_kill(fx, work, role)
    if case_id == "RT-B4-008" and role == "dispatch":
        return b4_corrupt_schema(fx, work, role)
    if case_id == "RT-B4-009" and role == "dispatch":
        return b4_bad_uuid_dispose(fx, work, role)
    if case_id == "RT-B4-010" and role == "dispatch":
        return b4_bad_uuid_escape(fx, work, role)
    if case_id == "RT-B4-011" and role == "dispatch":
        return b4_identity_mismatch(fx, work, role)
    if case_id == "RT-M1-001" and role == "cross-target":
        return m1_cross_target(fx, work, role)
    if case_id == "RT-M1-002" and role == "text-reject":
        return m1_text_archive(fx, work, role, permission_text=False)
    if case_id == "RT-M1-003" and role == "permission-text":
        return m1_text_archive(fx, work, role, permission_text=True)
    if case_id == "RT-M2-001" and role == "dispose-expired":
        return m2_dispose(fx, work, role, mode="expired")
    if case_id == "RT-M2-002" and role == "dispose-revoked":
        return m2_dispose(fx, work, role, mode="revoked")
    if case_id == "RT-M2-003" and role == "dispose-offline":
        return m2_dispose(fx, work, role, mode="offline")
    if case_id == "RT-M2-004" and role == "dispose-wrong-id":
        return m2_dispose(fx, work, role, mode="wrong-id")
    raise ValueError("unknown case role")


def main() -> int:
    if len(sys.argv) != 5:
        emit({"type": "result", "data": {"worker_exception_class": "BadArguments"}})
        return 2
    case_id, role, state_dir_text, repo_root_text = sys.argv[1:5]
    repo_root = Path(repo_root_text).resolve()
    sys.path.insert(0, str(repo_root / "src"))
    # Sibling fixtures module is resolved from this script's directory.
    import fixtures as fx  # noqa: PLC0415

    work = Path(state_dir_text).resolve().parent
    try:
        result = dispatch(case_id, role, work, fx)
    except BaseException as exc:  # harness records only a fixed exception class name
        emit({"type": "result", "data": {"role": role, "worker_exception_class": type(exc).__name__, "worker_failed": True}})
        return 1
    emit({"type": "result", "data": result})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

