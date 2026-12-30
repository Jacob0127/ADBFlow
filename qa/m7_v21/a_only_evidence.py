"""QA-only semantic guards for future REAL_UNPRIVILEGED_WINDOWS A74 evidence.

The schema pins the confirmed corrected freeze and the runtime delivery binding.
This module cross-checks result/report identities, counts, old-object rejection,
and forbidden claims that a JSON schema alone cannot compare.
"""

from __future__ import annotations

import re
from typing import Any

from .runtime_candidate_delivery import (
    FREEZE_COMMIT,
    FREEZE_TREE,
    FREEZE_CONTRACT_ID,
    FREEZE_SCHEMA_VERSION,
    FREEZE_TAG_REF,
    FREEZE_TAG_OBJECT,
    OLD_CFC_ARCHIVE_SHA256,
    OLD_CFC_COMMIT,
    OLD_CFC_TREE,
    REJECTED_OLD_TAG_OBJECT,
    REJECTED_OLD_TREE,
    REJECTED_PARENT,
    validate_preflight_record,
)

A74_IDS = frozenset({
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
B14_IDS = frozenset({
    "A-KEY-009", "C-FACT-004", "C-FACT-005", "F-DUR-001", "F-DUR-003", "F-DUR-004", "F-DUR-006", "F-DUR-007",
    "F-DUR-009", "F-DUR-010", "F-DUR-014", "G-BOOT-007", "G-BOOT-008", "G-BOOT-009",
})
C5_IDS = frozenset({"A-KEY-007", "D-FS-004", "D-FS-010", "F-DUR-008", "F-DUR-011"})
ALL_IDS = A74_IDS | B14_IDS | C5_IDS
REQUIRED_COUNTS = ("PASS", "FAIL", "BLOCKED", "NOT_RUN")
FORBIDDEN_TRUE_KEYS = {
    "full_runtime_pass", "full_runtime_gate_satisfied", "full_gate_pass", "runtime_pass",
    "m7_runtime_pass", "product_pass", "product_runtime_pass", "h0_pass", "release_pass",
    "certification_pass", "api37_pass", "device_pass", "real_device_pass", "all_93_pass",
    "all_93_pass_claimed", "environment_ready", "qa_pass_claimed", "independent_qa_signed",
}
FORBIDDEN_CLAIM_KEY_RE = re.compile(r"(?i)^(?:full|m7|runtime|all[_ -]?93|93|product|h0|release|certification|api37|device|environment|independent[_ -]?qa).*(?:pass|ready|signed)(?:[_ -]?claimed)?$")
FORBIDDEN_TEXT_RE = re.compile(r"(?i)\b(?:all[_ -]?93[_ -]?pass|93[_ /-]?93[_ -]?pass|full[_ -]?runtime[_ -]?pass|m7[_ -]?runtime[_ -]?pass|all[_ -]?74[_ -]?a[_ -]?pass|product[_ -]?pass|h0[_ -]?pass|release[_ -]?pass|certification[_ -]?pass|api37[_ -]?pass|environment[_ -]?ready|independent[_ -]?qa[_ -]?signed)\b")
NEGATIVE_TEXT_RE = re.compile(r"(?i)\b(?:no|not|never|without|pending|unclaimed|forbidden|none|cannot|must not)\b")


def _walk(value: object, path: str = "$", depth: int = 0):
    yield path, value
    if depth > 32:
        return
    if type(value) is dict:
        for key, child in value.items():
            yield from _walk(child, path + "." + str(key), depth + 1)
    elif type(value) is list:
        for index, child in enumerate(value):
            yield from _walk(child, f"{path}[{index}]", depth + 1)


def _forbidden_old_refs(report: object) -> list[str]:
    errors: list[str] = []
    for path, value in _walk(report):
        if type(value) is dict:
            for key, child in value.items():
                key_text = str(key)
                if child is True and (key_text in FORBIDDEN_TRUE_KEYS or FORBIDDEN_CLAIM_KEY_RE.match(key_text)):
                    errors.append("FORBIDDEN_TRUE_CLAIM_KEY:" + path + "." + key_text)
            continue
        if type(value) is str:
            if value == REJECTED_PARENT and path != "$.authority.sole_parent":
                errors.append("OLD_9B702_REFERENCED_OUTSIDE_AUDIT_ONLY_FREEZE_PARENT")
            if value in {REJECTED_OLD_TREE, REJECTED_OLD_TAG_OBJECT}:
                errors.append("REJECTED_OLD_FREEZE_OBJECT_REFERENCED_IN_A_EVIDENCE")
            if value in {OLD_CFC_COMMIT, OLD_CFC_TREE, OLD_CFC_ARCHIVE_SHA256}:
                errors.append("OLD_CFC_OBJECT_REFERENCED_IN_A_EVIDENCE")
            if FORBIDDEN_TEXT_RE.search(value) and not NEGATIVE_TEXT_RE.search(value):
                errors.append("FORBIDDEN_FULL_93_PRODUCT_OR_ENVIRONMENT_CLAIM_TEXT")
    return sorted(set(errors))


def validate_preflight_binding(report: dict[str, Any], preflight_record: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    delivery = report.get("runtime_candidate_delivery") if type(report.get("runtime_candidate_delivery")) is dict else {}
    candidate = report.get("candidate") if type(report.get("candidate")) is dict else {}
    authority = report.get("authority") if type(report.get("authority")) is dict else {}
    if authority.get("contract_id") != FREEZE_CONTRACT_ID or authority.get("schema_version") != FREEZE_SCHEMA_VERSION:
        errors.append("REAL_A_REQUIRES_CONFIRMED_R2_FREEZE_CONTRACT_2_2")
    if authority.get("commit") != FREEZE_COMMIT or authority.get("tree") != FREEZE_TREE:
        errors.append("REAL_A_REQUIRES_EXACT_CONFIRMED_FREEZE_COMMIT_TREE")
    if authority.get("status") != "APPROVED_FROZEN_AUTHORITATIVE" or authority.get("final_authority") is not True or authority.get("authoritative_runtime_contract") is not True:
        errors.append("REAL_A_FREEZE_AUTHORITY_FLAGS_INVALID")
    if authority.get("annotated_tag_ref") != FREEZE_TAG_REF or authority.get("annotated_tag_object") != FREEZE_TAG_OBJECT:
        errors.append("REAL_A_FREEZE_TAG_IDENTITY_INVALID")
    if authority.get("cryptographic_signature") is not False or authority.get("independent_qa_signoff") != "PENDING_NOT_SIGNED":
        errors.append("REAL_A_FREEZE_SIGNATURE_AND_QA_PENDING_BOUNDARY_INVALID")
    if (authority.get("raw_live_projection_sha256") != "76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d"
            or authority.get("reviewed_normalized_projection_sha256") != "d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f"
            or authority.get("nonstatus_semantic_payload_sha256") != "39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0"):
        errors.append("REAL_A_DUAL_PROJECTION_IDENTITY_INVALID")
    if delivery:
        for key in (
            "manifest_path", "manifest_bytes", "manifest_sha256", "preflight_record_path",
            "preflight_record_sha256", "preflight_id", "preflight_status",
            "adapter_binding_status", "adapter_spec", "candidate_branch",
            "candidate_commit", "candidate_tree", "archive_sha256", "archive_bytes",
        ):
            if key not in delivery:
                errors.append("REAL_A_DELIVERY_BINDING_MISSING:" + key)
        if delivery.get("preflight_status") != "READY_FOR_A_ONLY" or delivery.get("adapter_binding_status") != "BOUND":
            errors.append("REAL_A_REQUIRES_READY_PREFLIGHT_AND_BOUND_QA_ADAPTER")
        if candidate.get("sha") != delivery.get("candidate_commit") or candidate.get("tree") != delivery.get("candidate_tree"):
            errors.append("REAL_A_CANDIDATE_DISAGREES_WITH_DELIVERY_MANIFEST")
        if candidate.get("archive_sha256") != delivery.get("archive_sha256") or candidate.get("archive_bytes") != delivery.get("archive_bytes"):
            errors.append("REAL_A_ARCHIVE_IDENTITY_DISAGREES_WITH_DELIVERY")
        adapter = candidate.get("adapter") if type(candidate.get("adapter")) is dict else {}
        if not adapter or adapter.get("candidate_sha") != candidate.get("sha") or adapter.get("candidate_tree") != candidate.get("tree"):
            errors.append("REAL_A_CANDIDATE_ADAPTER_BINDING_INCOMPLETE")
        if adapter.get("adapter") != delivery.get("adapter_spec"):
            errors.append("REAL_A_ADAPTER_SPEC_DISAGREES_WITH_DELIVERY_BINDING")
    else:
        errors.append("REAL_A_RUNTIME_CANDIDATE_DELIVERY_BINDING_MISSING")
    if preflight_record is not None:
        if type(preflight_record) is not dict:
            errors.append("REAL_A_PREFLIGHT_RECORD_NOT_OBJECT")
        else:
            errors.extend("PREFLIGHT:" + item for item in validate_preflight_record(preflight_record))
            if preflight_record.get("manifest", {}).get("sha256") != delivery.get("manifest_sha256"):
                errors.append("REAL_A_PREFLIGHT_MANIFEST_SHA_MISMATCH")
            if preflight_record.get("candidate", {}).get("commit") != candidate.get("sha") or preflight_record.get("candidate", {}).get("tree") != candidate.get("tree"):
                errors.append("REAL_A_PREFLIGHT_CANDIDATE_MISMATCH")
            if preflight_record.get("qa_only_adapter_binding", {}).get("adapter_spec") != delivery.get("adapter_spec"):
                errors.append("REAL_A_PREFLIGHT_ADAPTER_SPEC_MISMATCH")
    return sorted(set(errors))


def validate_report(report: object, preflight_record: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    if type(report) is not dict:
        return ["REAL_A_REPORT_NOT_OBJECT"]
    if report.get("scope") != "REAL_UNPRIVILEGED_WINDOWS":
        return []
    errors.extend(validate_preflight_binding(report, preflight_record))
    if report.get("product_runtime_pass") is not False:
        errors.append("PRODUCT_RUNTIME_PASS_FORBIDDEN")
    if report.get("full_runtime_gate_satisfied") is not False or report.get("no_93_pass_claim") is not True:
        errors.append("REAL_A_REPORT_MUST_DISCLAIM_FULL_GATE_AND_93_PASS")
    delivery = report.get("runtime_candidate_delivery") if type(report.get("runtime_candidate_delivery")) is dict else {}
    candidate = report.get("candidate") if type(report.get("candidate")) is dict else {}
    results = report.get("results") if type(report.get("results")) is list else []
    if not results:
        errors.append("REAL_A_REPORT_HAS_NO_RESULTS")
    seen: set[str] = set()
    tally = {name: 0 for name in REQUIRED_COUNTS}
    for item in results:
        if type(item) is not dict:
            errors.append("REAL_A_RESULT_NOT_OBJECT")
            continue
        test_id = item.get("test_id")
        if test_id in B14_IDS:
            errors.append("B14_RESULT_FORBIDDEN_IN_REAL_A_REPORT:" + str(test_id))
        elif test_id in C5_IDS:
            errors.append("C5_RESULT_FORBIDDEN_IN_REAL_A_REPORT:" + str(test_id))
        elif test_id not in A74_IDS:
            errors.append("UNKNOWN_TEST_ID_IN_REAL_A_REPORT:" + str(test_id))
        if test_id in seen:
            errors.append("DUPLICATE_TEST_RESULT:" + str(test_id))
        seen.add(str(test_id))
        status = item.get("status")
        if status in tally:
            tally[status] += 1
        if item.get("candidate_sha") != candidate.get("sha") or item.get("candidate_tree") != candidate.get("tree"):
            errors.append("REAL_A_RESULT_CANDIDATE_IDENTITY_MISMATCH:" + str(test_id))
        if item.get("authoritative_freeze_commit") != FREEZE_COMMIT or item.get("authoritative_freeze_tree") != FREEZE_TREE:
            errors.append("REAL_A_RESULT_FREEZE_IDENTITY_MISSING_OR_WRONG:" + str(test_id))
        if item.get("runtime_candidate_commit") != candidate.get("sha") or item.get("runtime_candidate_tree") != candidate.get("tree"):
            errors.append("REAL_A_RESULT_RUNTIME_CANDIDATE_BINDING_MISMATCH:" + str(test_id))
        if item.get("delivery_manifest_sha256") != delivery.get("manifest_sha256"):
            errors.append("REAL_A_RESULT_MANIFEST_HASH_MISMATCH:" + str(test_id))
        if item.get("preflight_record_sha256") != delivery.get("preflight_record_sha256"):
            errors.append("REAL_A_RESULT_PREFLIGHT_HASH_MISMATCH:" + str(test_id))
        actual = item.get("actual") if type(item.get("actual")) is dict else {}
        evidence = item.get("evidence") if type(item.get("evidence")) is dict else {}
        invoked = actual.get("runtime_process_invoked") is True or evidence.get("runtime_process_invoked") is True
        if status == "PASS":
            if not invoked:
                errors.append("PASS_WITHOUT_RUNTIME_PROCESS_INVOCATION:" + str(test_id))
            if type(item.get("rc")) is not int:
                errors.append("PASS_WITHOUT_INTEGER_CANDIDATE_RC:" + str(test_id))
            if actual.get("not_run") is True or actual.get("unexecuted") is True or evidence.get("not_run") is True:
                errors.append("NOT_RUN_OR_UNEXECUTED_ITEM_COUNTED_AS_PASS:" + str(test_id))
        if actual.get("not_run") is True and status == "PASS":
            errors.append("NOT_RUN_ITEM_CANNOT_BE_PASS:" + str(test_id))
    counts = report.get("counts") if type(report.get("counts")) is dict else {}
    for name in REQUIRED_COUNTS:
        if counts.get(name) != tally[name]:
            errors.append("COUNTS_DO_NOT_EQUAL_STATUS_TALLY:" + name)
    if report.get("a_only_scope_pass") is True or report.get("all_74_a_pass_claimed") is True:
        if tally["PASS"] != 74 or tally["FAIL"] or tally["BLOCKED"] or tally["NOT_RUN"] or len(seen) != 74 or seen != A74_IDS:
            errors.append("A_ONLY_FULL_SCOPE_PASS_CLAIM_REQUIRES_EXACT_74_EXECUTED_A_PASS")
    if report.get("a_only_scope_pass") is False:
        pass
    errors.extend(_forbidden_old_refs(report))
    return sorted(set(errors))
