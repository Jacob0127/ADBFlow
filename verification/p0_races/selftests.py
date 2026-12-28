"""Harness self-tests and real source-mutant negative control."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any


def predicate_selftests(case_matrix: Any, contract: dict[str, Any]) -> list[dict[str, Any]]:
    tests: list[dict[str, Any]] = []

    good_b3 = {
        "outcomes": {
            "approver:auth.approve-open": {"exit_code": 0, "envelope": {"state": "PASS", "reason_code": "OPEN_NETWORK_APPROVED"}},
            "revoker:auth.revoke": {"exit_code": 0, "envelope": {"state": "PASS", "reason_code": "AUTHORIZATION_REVOKED"}},
        },
        "state_facts": {"after_stale_approve_write": {"revoked": True}},
        "barrier_facts": {"revoke_committed_before_stale_approve_write": True},
        "worker_facts": {"approver": {"decision_status_after_write": "expired", "allows_primary_after_write": False}},
    }
    bad_b3 = json.loads(json.dumps(good_b3))
    bad_b3["state_facts"]["after_stale_approve_write"]["revoked"] = False
    bad_b3["worker_facts"]["approver"] = {"decision_status_after_write": "ok", "allows_primary_after_write": True}
    good_checks = case_matrix.eval_b3_001(good_b3, contract)
    bad_checks = case_matrix.eval_b3_001(bad_b3, contract)
    good_ok = all(item["ok"] for item in good_checks)
    bad_ok = all(item["ok"] for item in bad_checks)
    failed_names = sorted(item["name"] for item in bad_checks if not item["ok"])
    tests.append(
        {
            "self_test_id": "ST-P0-001",
            "title": "B3 approve/revoke predicate accepts revoked terminal state and rejects stale resurrection",
            "expected": "PASS (good classified PASS; bad classified FAIL)",
            "actual": "PASS" if good_ok and not bad_ok else "FAIL",
            "status": "PASS" if good_ok and not bad_ok else "FAIL",
            "details": {"good_invariant_holds": good_ok, "bad_invariant_holds": bad_ok, "bad_failed_checks": failed_names},
        }
    )

    device = {"alias": "device-0000000000", "masked_serial": "[REDACTED_SHA256_000000000000]", "transport": "usb"}
    good_b4 = {
        "outcomes": {
            "dispatch:wifi.connect": {"exit_code": 20, "envelope": {"state": "BLOCKED", "reason_code": "OUTCOME_UNKNOWN", "write_dispatched": True, "next": {"action": "wifi.recover", "automatic": False}, "device": device}},
            "post-failure-apply:wifi.connect": {"exit_code": 20, "envelope": {"state": "BLOCKED", "reason_code": "PENDING_INTENT", "write_dispatched": False}},
        },
        "transport": {"mutation_count": 1, "mutations": [{"initiated": True, "role": "dispatch"}], "calls": []},
        "state_facts": {"pending_a_after": {"exists": True, "intent_id_shape": "uuid4_lowercase", "fields_allowed_only": True, "phase": "armed"}},
    }
    bad_b4 = json.loads(json.dumps(good_b4))
    bad_b4["outcomes"]["dispatch:wifi.connect"] = {"exit_code": 30, "envelope": {"state": "FAIL", "reason_code": "INTERNAL_ERROR", "write_dispatched": False, "next": None, "device": None}}
    good_b4_checks = case_matrix.eval_b4_001(good_b4, contract)
    bad_b4_checks = case_matrix.eval_b4_001(bad_b4, contract)
    good_b4_ok = all(item["ok"] for item in good_b4_checks)
    bad_b4_ok = all(item["ok"] for item in bad_b4_checks)
    failed_b4 = sorted(item["name"] for item in bad_b4_checks if not item["ok"])
    tests.append(
        {
            "self_test_id": "ST-P0-002",
            "title": "B4 post-Popen predicate accepts truthful OUTCOME_UNKNOWN and rejects INTERNAL_ERROR/write=false",
            "expected": "PASS (truthful classified PASS; losing outcome classified FAIL)",
            "actual": "PASS" if good_b4_ok and not bad_b4_ok else "FAIL",
            "status": "PASS" if good_b4_ok and not bad_b4_ok else "FAIL",
            "details": {"good_invariant_holds": good_b4_ok, "bad_invariant_holds": bad_b4_ok, "bad_failed_checks": failed_b4},
        }
    )

    good_m2 = {
        "outcomes": {"dispose-expired:intent.dispose": {"exit_code": 0, "envelope": {"operation": "intent.dispose", "state": "PASS", "reason_code": "INTENT_DISPOSED", "write_dispatched": False, "observed_transition": False, "verified": True, "verified_scope": "LOCAL_INTENT_METADATA"}}},
        "transport": {"call_count": 0, "mutation_count": 0},
        "state_facts": {"pending_a_after": {"exists": False}, "intent_history_normalized": ["<uuid4>.operator-disposed.json"], "authorization_after": {"exists": True, "revoked": False}, "pending_existed_before": True},
    }
    bad_m2 = {
        "outcomes": {"dispose-expired:intent.dispose": {"exit_code": 20, "envelope": {"operation": "intent.dispose", "state": "BLOCKED", "reason_code": "AUTHORIZATION_EXPIRED", "write_dispatched": False, "observed_transition": False, "verified": False, "verified_scope": "NONE"}}},
        "transport": {"call_count": 0, "mutation_count": 0},
        "state_facts": {"pending_a_after": {"exists": True}, "intent_history_normalized": [], "authorization_after": {"exists": True, "revoked": False}, "pending_existed_before": True},
    }
    good_m2_checks = case_matrix.eval_m2_001(good_m2, contract)
    bad_m2_checks = case_matrix.eval_m2_001(bad_m2, contract)
    good_m2_ok = all(item["ok"] for item in good_m2_checks)
    bad_m2_ok = all(item["ok"] for item in bad_m2_checks)
    failed_m2 = sorted(item["name"] for item in bad_m2_checks if not item["ok"])
    tests.append(
        {
            "self_test_id": "ST-P0-003",
            "title": "M2 local-dispose predicate accepts local PASS and rejects blocked unauthorized outcome",
            "expected": "PASS (safe local dispose classified PASS; auth-blocked classified FAIL)",
            "actual": "PASS" if good_m2_ok and not bad_m2_ok else "FAIL",
            "status": "PASS" if good_m2_ok and not bad_m2_ok else "FAIL",
            "details": {"good_invariant_holds": good_m2_ok, "bad_invariant_holds": bad_m2_ok, "bad_failed_checks": failed_m2},
        }
    )
    return tests


def os_lock_mutant_selftest(repo: Path, work_root: Path, case_runners: Any, case_matrix: Any, contract: dict[str, Any]) -> dict[str, Any]:
    selftest_root = work_root / "_selftest_os_lock"
    mutant_root = selftest_root / "mutant"
    mutant_work = selftest_root / "work"
    mutant_work.mkdir(parents=True, exist_ok=False)
    source = repo / "src" / "adbflow"
    destination = mutant_root / "src" / "adbflow"
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    locking = destination / "locking.py"
    text = locking.read_text(encoding="utf-8")
    old = "handle = self._os_lock.try_acquire(path)"
    new = "handle = _OsHandle(None)"
    anchor_count = text.count(old)
    if anchor_count != 1:
        return {
            "self_test_id": "ST-P0-004",
            "title": "real subprocess OS-lock mutant is killed by RT-B3-008 predicate",
            "expected": "PASS (mutant detected: no DeviceLocked and duplicate mutations observed)",
            "actual": "FAIL",
            "status": "FAIL",
            "details": {"anchor_count": anchor_count, "mutant_patched": False},
        }
    locking.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    ctx = case_runners.RunnerContext(repo_root=mutant_root, work_root=mutant_work)
    try:
        obs = case_runners.run_b3_008(ctx)
        evaluation = case_matrix.eval_b3_008(obs, contract)
        failed = sorted(item["name"] for item in evaluation if not item["ok"])
        invariant_holds = all(item["ok"] for item in evaluation if item.get("kind") == "invariant")
        preconditions_ok = all(item["ok"] for item in evaluation if item.get("kind") == "precondition")
        detected = (not invariant_holds) and obs["transport"]["mutation_count"] == 2
        return {
            "self_test_id": "ST-P0-004",
            "title": "real subprocess OS-lock mutant is killed by RT-B3-008 predicate",
            "expected": "PASS (mutant detected: no DeviceLocked and duplicate mutations observed)",
            "actual": "PASS" if detected else "FAIL",
            "status": "PASS" if detected else "FAIL",
            "details": {
                "anchor_count": anchor_count,
                "mutant_patched": True,
                "mutant_invariant_holds": invariant_holds,
                "mutant_preconditions_ok": preconditions_ok,
                "mutant_mutation_count": obs["transport"]["mutation_count"],
                "mutant_failed_checks": failed,
            },
        }
    except Exception as exc:
        return {
            "self_test_id": "ST-P0-004",
            "title": "real subprocess OS-lock mutant is killed by RT-B3-008 predicate",
            "expected": "PASS (mutant detected)",
            "actual": "FAIL",
            "status": "FAIL",
            "details": {"mutant_patched": True, "harness_exception_class": type(exc).__name__},
        }

