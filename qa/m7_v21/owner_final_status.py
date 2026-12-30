"""QA-only validator for the Owner final A-only degraded decision."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import oracle

PACKAGE_ROOT = Path(__file__).resolve().parent
STATUS_SCHEMA_PATH = PACKAGE_ROOT / "owner_final_status.schema.json"
EVIDENCE_SCHEMA_PATH = PACKAGE_ROOT / "evidence.schema.json"

A_IDS = frozenset({
    "A-KEY-001", "A-KEY-002", "A-KEY-003", "A-KEY-004", "A-KEY-005", "A-KEY-006", "A-KEY-008", "A-KEY-010", "A-KEY-011", "A-KEY-012",
    "B-HMAC-001", "B-HMAC-002", "B-HMAC-003", "B-HMAC-004", "B-HMAC-005", "B-HMAC-006", "B-HMAC-007", "B-HMAC-008", "B-HMAC-009", "B-HMAC-010",
    "C-FACT-001", "C-FACT-002", "C-FACT-003", "C-FACT-006", "C-FACT-007", "C-FACT-008", "C-FACT-009",
    "D-FS-001", "D-FS-002", "D-FS-003", "D-FS-005", "D-FS-006", "D-FS-007", "D-FS-008", "D-FS-009", "D-FS-011",
    "E-LOCK-001", "E-LOCK-002", "E-LOCK-003", "E-LOCK-004", "E-LOCK-005", "E-LOCK-006", "E-LOCK-007", "E-LOCK-008", "E-LOCK-009", "E-LOCK-010",
    "F-DUR-002", "F-DUR-005", "F-DUR-012", "F-DUR-013",
    "G-BOOT-001", "G-BOOT-002", "G-BOOT-003", "G-BOOT-004", "G-BOOT-005", "G-BOOT-006", "G-BOOT-010", "G-BOOT-011", "G-BOOT-012",
    "H-MIG-001", "H-MIG-002", "H-MIG-003", "H-MIG-004", "H-MIG-005", "H-MIG-006", "H-TIME-001", "H-TIME-002", "H-TIME-003",
    "H-CONS-001", "H-CONS-002", "H-PUB-001", "H-CLEAN-001", "H-CLEAN-002", "H-KEY-001",
})
B_IDS = frozenset({
    "A-KEY-009", "C-FACT-004", "C-FACT-005", "F-DUR-001", "F-DUR-003", "F-DUR-004", "F-DUR-006", "F-DUR-007",
    "F-DUR-009", "F-DUR-010", "F-DUR-014", "G-BOOT-007", "G-BOOT-008", "G-BOOT-009",
})
C_IDS = frozenset({"A-KEY-007", "D-FS-004", "D-FS-010", "F-DUR-008", "F-DUR-011"})
ALL_IDS = A_IDS | B_IDS | C_IDS
EXPECTED_COUNTS = {
    "A_authorized_future_real_only": 74,
    "B_deferred_by_owner": 14,
    "C_untested_unclosed_resource_unavailable": 5,
    "total": 93,
    "owner_untested_non_a_count": 19,
    "A_current_not_run": 74,
    "B_current_not_run": 14,
    "current_not_run_total": 88,
    "C_current_blocked": 5,
    "current_not_passed_total": 93,
}
FALSE_FLAGS = ("full_runtime_gate_satisfied", "full_runtime_pass", "product_runtime_pass", "product_pass", "h0_pass", "release_pass", "certification_pass", "api37_pass", "real_device_authorization")


def _schema(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _class_of(test_id: str) -> str | None:
    if test_id in A_IDS:
        return "A"
    if test_id in B_IDS:
        return "B"
    if test_id in C_IDS:
        return "C"
    return None


def validate_owner_status(status: object, *, matrix: dict[str, Any] | None = None) -> list[str]:
    errors = [f"SCHEMA:{code}" for code, _path in oracle.schema_errors(status, _schema(STATUS_SCHEMA_PATH), _schema(STATUS_SCHEMA_PATH))]
    if type(status) is not dict:
        return sorted(set(errors))
    if status.get("overall_status") != "DEGRADED_OWNER_APPROVED_A_ONLY":
        errors.append("OVERALL_STATUS_MUST_BE_DEGRADED_OWNER_APPROVED_A_ONLY")
    for name in FALSE_FLAGS:
        if status.get(name) is not False:
            errors.append("FORBIDDEN_TRUE_FLAG:" + name)
    if status.get("no_93_pass_claim") is not True:
        errors.append("NO_93_PASS_CLAIM_MUST_BE_TRUE")
    counts = status.get("counts") if type(status.get("counts")) is dict else {}
    for name, expected in EXPECTED_COUNTS.items():
        if counts.get(name) != expected:
            errors.append("COUNT_MISMATCH:" + name)
    sets = status.get("sets") if type(status.get("sets")) is dict else {}
    for name, expected in (("A", A_IDS), ("B", B_IDS), ("C", C_IDS)):
        value = sets.get(name)
        if type(value) is not list or len(value) != len(set(value)) or set(value) != expected:
            errors.append("SET_MISMATCH:" + name)
    union = set(sets.get("A", [])) | set(sets.get("B", [])) | set(sets.get("C", []))
    if union != ALL_IDS or len(union) != 93:
        errors.append("A_B_C_UNION_MUST_BE_EXACT_93")
    items = status.get("items") if type(status.get("items")) is list else []
    item_ids = [item.get("id") for item in items if type(item) is dict]
    if len(items) != 93 or len(set(item_ids)) != 93 or set(item_ids) != ALL_IDS:
        errors.append("ITEM_SET_MUST_BE_EXACT_93_UNIQUE")
    for item in items:
        if type(item) is not dict:
            continue
        test_id = item.get("id")
        cls = _class_of(str(test_id))
        if item.get("owner_final_class") != cls:
            errors.append("ITEM_CLASS_MISMATCH:" + str(test_id))
        if item.get("current_pass") is not False:
            errors.append("ITEM_CANNOT_PASS_NOW:" + str(test_id))
        if cls == "A":
            if item.get("owner_final_status") != "AUTHORIZED_FUTURE_REAL_A_ONLY" or item.get("execution_status") != "NOT_RUN" or item.get("authorized_future_real_execution") is not True or item.get("authorization_condition") != "FINAL_FREEZE_CONFIRMATION_AND_EXACT_NEW_RUNTIME_SHA":
                errors.append("A_FINAL_STATE_INVALID:" + str(test_id))
            if item.get("simulation_approved") is True or item.get("simulation_executed") is True:
                errors.append("A_CANNOT_HAVE_SIMULATION_EXECUTION:" + str(test_id))
        elif cls == "B":
            if item.get("owner_final_status") != "DEFERRED_BY_OWNER" or item.get("execution_status") != "NOT_RUN" or item.get("authorized_future_real_execution") is not False:
                errors.append("B_DEFERRED_STATE_INVALID:" + str(test_id))
            if item.get("simulation_authorization") != "WITHDRAWN_AND_STOPPED_BY_OWNER_LATEST_INSTRUCTION":
                errors.append("B_SIMULATION_AUTHORIZATION_NOT_WITHDRAWN:" + str(test_id))
            for flag in ("simulation_approved", "simulation_executed", "fault_seam_authorized", "fault_seam_implemented"):
                if item.get(flag) is not False:
                    errors.append("B_FORBIDDEN_FLAG:" + flag + ":" + str(test_id))
            if item.get("prior_e2432_simulation_approval") != "SUPERSEDED_WITHDRAWN_STOPPED":
                errors.append("B_PRIOR_APPROVAL_NOT_SUPERSEDED:" + str(test_id))
        elif cls == "C":
            if item.get("owner_final_status") != "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE" or item.get("execution_status") != "BLOCKED" or item.get("authorized_future_real_execution") is not False:
                errors.append("C_UNAVAILABLE_STATE_INVALID:" + str(test_id))
            if item.get("resource_available") is not False or item.get("forbidden_substitute_pass") is not True or item.get("unclosed") is not True:
                errors.append("C_RESOURCE_OR_SUBSTITUTE_CLAIM_INVALID:" + str(test_id))
    if matrix is not None:
        cases = matrix.get("cases", []) if type(matrix) is dict else []
        if len(cases) != 93 or {case.get("id") for case in cases} != ALL_IDS:
            errors.append("ACTIVE_MATRIX_SET_MISMATCH")
        if matrix.get("overall_status") != "DEGRADED_OWNER_APPROVED_A_ONLY" or matrix.get("product_runtime_pass") is not False:
            errors.append("ACTIVE_MATRIX_OVERALL_INVALID")
        for case in cases:
            test_id = case.get("id")
            cls = _class_of(str(test_id))
            expected_status = "BLOCKED" if cls == "C" else "NOT_RUN"
            if case.get("owner_final_class") != cls or case.get("execution_status") != expected_status or case.get("current_pass") is not False:
                errors.append("ACTIVE_MATRIX_CASE_INVALID:" + str(test_id))
            if cls == "A" and (case.get("owner_final_status") != "AUTHORIZED_FUTURE_REAL_A_ONLY" or case.get("authorized_future_real_execution") is not True):
                errors.append("ACTIVE_MATRIX_A_INVALID:" + str(test_id))
            if cls == "B" and (case.get("owner_final_status") != "DEFERRED_BY_OWNER" or case.get("simulation_approved") is not False or case.get("simulation_executed") is not False or case.get("fault_seam_authorized") is not False or case.get("fault_seam_implemented") is not False):
                errors.append("ACTIVE_MATRIX_B_INVALID:" + str(test_id))
            if cls == "C" and (case.get("owner_final_status") != "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE" or case.get("resource_available") is not False):
                errors.append("ACTIVE_MATRIX_C_INVALID:" + str(test_id))
    return sorted(set(errors))


def validate_evidence_report(report: object) -> list[str]:
    schema = _schema(EVIDENCE_SCHEMA_PATH)
    errors = [f"SCHEMA:{code}" for code, _path in oracle.schema_errors(report, schema, schema)]
    if type(report) is not dict:
        return sorted(set(errors))
    scope = report.get("scope")
    results = report.get("results") if type(report.get("results")) is list else []
    if report.get("product_runtime_pass") is not False:
        errors.append("PRODUCT_RUNTIME_PASS_FORBIDDEN")
    if scope == "REAL_UNPRIVILEGED_WINDOWS":
        if report.get("full_runtime_gate_satisfied") is not False or report.get("no_93_pass_claim") is not True:
            errors.append("REAL_A_REPORT_MUST_DISCLAIM_FULL_GATE_AND_93_PASS")
        for item in results:
            if type(item) is not dict:
                continue
            test_id = item.get("test_id")
            if test_id in B_IDS or test_id in C_IDS:
                errors.append("B_OR_C_FORBIDDEN_IN_REAL_A_REPORT:" + str(test_id))
            if item.get("evidence_label") != "REAL_UNPRIVILEGED_WINDOWS":
                errors.append("REAL_A_EVIDENCE_LABEL_REQUIRED:" + str(test_id))
    historical_pre_owner = scope == "RUNTIME_FAKE_ROOT_CANDIDATE" and all(type(item) is not dict or ("owner_final_class" not in item and "evidence_label" not in item) for item in results)
    for item in results:
        if type(item) is not dict:
            continue
        test_id = item.get("test_id")
        if historical_pre_owner:
            continue
        if test_id in B_IDS and item.get("status") == "PASS":
            errors.append("B14_PASS_FORBIDDEN:" + str(test_id))
        if test_id in C_IDS and item.get("status") == "PASS":
            errors.append("C5_PASS_FORBIDDEN:" + str(test_id))
    if scope == "REAL_UNPRIVILEGED_WINDOWS":
        from . import a_only_evidence
        errors.extend(a_only_evidence.validate_report(report))
    return sorted(set(errors))
