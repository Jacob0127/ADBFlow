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



EXTERNAL_KILL_TAG = "QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY"
EXTERNAL_KILL_ALLOWED_A_IDS = frozenset({"E-LOCK-010", "D-FS-011"})
EXTERNAL_KILL_FORBIDDEN_TRUE_KEYS = {
    "b14_simulation_executed", "b14_or_c5_coverage_claimed", "b14_coverage_claimed",
    "c5_coverage_claimed", "real_power_loss_claimed", "real_windows_enospc_claimed",
    "physical_durability_claimed", "real_physical_durability_claimed", "storage_reorder_claimed",
    "hard_power_cut_claimed", "internal_microcutpoint_claimed", "internal_microcutpoint_hit_claimed",
    "fault_injection_seam_used", "candidate_cutpoint_used", "kill_after_n_hook_used",
}
EXTERNAL_KILL_FORBIDDEN_TEXT_RE = re.compile(r"(?i)\b(?:REAL_POWER_LOSS|REAL_WINDOWS_ENOSPC|REAL_PHYSICAL_DURABILITY|HARD_POWER_CUT|STORAGE_REORDER|SIMULATED_FAULT_INJECTION|B14_SIMULATION|C5_RESOURCE|PHYSICAL_DURABILITY)\b")
NEGATIVE_CLAIM_TEXT_RE = re.compile(r"(?i)\b(?:not|no|never|none|without|forbidden|pending|unclaimed|cannot|must not)\b")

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
        errors.append("REAL_A_FREEZE_TAG_OBJECT_INVALID")
    if authority.get("cryptographic_signature") is not False or authority.get("independent_qa_signoff") != "PENDING_NOT_SIGNED":
        errors.append("REAL_A_FREEZE_SIGNATURE_AND_QA_PENDING_BOUNDARY_INVALID")
    if (authority.get("raw_live_projection_sha256") != "76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d"
            or authority.get("reviewed_normalized_projection_sha256") != "d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f"
            or authority.get("nonstatus_semantic_payload_sha256") != "39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0"):
        errors.append("REAL_A_DUAL_PROJECTION_IDENTITY_INVALID")
    if delivery:
        for key in (
            "manifest_path", "manifest_bytes", "manifest_sha256", "preflight_record_path",
            "preflight_record_sha256", "preflight_id", "preflight_status", "readiness_status",
            "execution_ready", "adapter_binding_status", "adapter_spec", "candidate_branch",
            "candidate_commit", "candidate_tree", "archive_sha256", "archive_bytes",
            "actor_enrollment_addendum_sha256", "actor_binding_digest", "task_anchor",
            "compiled_pin_sha256", "actor_enrollment_status", "actor_kind", "owner_only_pin_used",
        ):
            if key not in delivery:
                errors.append("REAL_A_DELIVERY_BINDING_MISSING:" + key)
        if delivery.get("preflight_status") != "FINAL_READY_BOUND" or delivery.get("readiness_status") != "FINAL_READY_BOUND":
            errors.append("REAL_A_REQUIRES_FINAL_READY_BOUND_PREFLIGHT_NOT_PRELIMINARY")
        if delivery.get("execution_ready") is not True:
            errors.append("REAL_A_REQUIRES_EXECUTION_READY_TRUE")
        if delivery.get("adapter_binding_status") != "BOUND":
            errors.append("REAL_A_REQUIRES_QA_ADAPTER_BOUND")
        if delivery.get("actor_enrollment_status") != "VERIFIED_STAGE2_ENROLLED_FINAL_BUILD":
            errors.append("REAL_A_REQUIRES_VERIFIED_STAGE2_ACTOR_ENROLLMENT")
        if delivery.get("actor_kind") != "AUTHORIZED_QA_HARNESS_OPERATOR" or delivery.get("owner_only_pin_used") is not False:
            errors.append("REAL_A_REQUIRES_TASK_BOUND_QA_ACTOR_NOT_OWNER_ONLY_PIN")
        if candidate.get("sha") != delivery.get("candidate_commit") or candidate.get("tree") != delivery.get("candidate_tree"):
            errors.append("REAL_A_CANDIDATE_DISAGREES_WITH_DELIVERY_MANIFEST")
        if candidate.get("archive_sha256") != delivery.get("archive_sha256") or candidate.get("archive_bytes") != delivery.get("archive_bytes"):
            errors.append("REAL_A_ARCHIVE_DISAGREES_WITH_DELIVERY")
        adapter = candidate.get("adapter") if type(candidate.get("adapter")) is dict else {}
        if not adapter or adapter.get("candidate_sha") != candidate.get("sha") or adapter.get("candidate_tree") != candidate.get("tree"):
            errors.append("REAL_A_CANDIDATE_ADAPTER_BINDING_INCOMPLETE")
        if adapter.get("adapter") != delivery.get("adapter_spec"):
            errors.append("REAL_A_ADAPTER_SPEC_DISAGREES_WITH_DELIVERY_BINDING")
    else:
        errors.append("REAL_A_RUNTIME_CANDIDATE_DELIVERY_BINDING_MISSING")
    if preflight_record is not None:
        if type(preflight_record) is not dict:
            errors.append("REAL_A_PREFLIGHT_RECORD_NOT_DICT")
        else:
            errors.extend("PREFLIGHT:" + item for item in validate_preflight_record(preflight_record))
            if preflight_record.get("status") != "FINAL_READY_BOUND" or preflight_record.get("readiness_status") != "FINAL_READY_BOUND":
                errors.append("REAL_A_PREFLIGHT_RECORD_MUST_BE_FINAL_READY_BOUND_NOT_PRELIMINARY")
            if preflight_record.get("execution_ready") is not True or preflight_record.get("a74_execution_allowed") is not True:
                errors.append("REAL_A_PREFLIGHT_RECORD_NOT_EXECUTION_READY")
            if preflight_record.get("manifest", {}).get("sha256") != delivery.get("manifest_sha256"):
                errors.append("REAL_A_PREFLIGHT_MANIFEST_SHA_MISMATCH")
            if preflight_record.get("candidate", {}).get("commit") != candidate.get("sha") or preflight_record.get("candidate", {}).get("tree") != candidate.get("tree"):
                errors.append("REAL_A_PREFLIGHT_CANDIDATE_MISMATCH")
            if preflight_record.get("qa_only_adapter_binding", {}).get("adapter_spec") != delivery.get("adapter_spec"):
                errors.append("REAL_A_PREFLIGHT_ADAPTER_SPEC_MISMATCH")
            s2 = preflight_record.get("stage2_actor_enrollment") if isinstance(preflight_record.get("stage2_actor_enrollment"), dict) else {}
            if s2.get("addendum_sha256") != delivery.get("actor_enrollment_addendum_sha256") or s2.get("actor_binding_digest") != delivery.get("actor_binding_digest") or s2.get("task_anchor") != delivery.get("task_anchor") or s2.get("compiled_pin_sha256") != delivery.get("compiled_pin_sha256"):
                errors.append("REAL_A_PREFLIGHT_STAGE2_BINDING_MISMATCH")
    return sorted(set(errors))


def validate_external_process_death_evidence(actual: dict[str, Any], evidence: dict[str, Any], test_id: str, tags: object) -> list[str]:
    errors: list[str] = []
    tag_list = tags if type(tags) is list else []
    if tag_list and test_id not in EXTERNAL_KILL_ALLOWED_A_IDS:
        errors.append("EXTERNAL_PROCESS_DEATH_TAG_FORBIDDEN_FOR_THIS_A_CASE:" + test_id)
    obj = actual.get("qa_external_os_process_death_recovery") if type(actual.get("qa_external_os_process_death_recovery")) is dict else evidence.get("qa_external_os_process_death_recovery")
    if tag_list:
        required = {
            "performed_by": "QA_ONLY_ADAPTER_STAGE3",
            "candidate_process_started": True,
            "external_os_termination_performed": True,
            "recovery_abi_called": True,
            "candidate_test_hook_or_seam_used": False,
            "b14_simulation_or_c5_resource_evidence": False,
            "proves_only_process_death_recovery_state_machine": True,
            "real_power_loss_enospc_physical_durability_reorder_claimed": False,
            "internal_microcutpoint_hit_claimed": False,
        }
        if type(obj) is not dict:
            errors.append("EXTERNAL_PROCESS_DEATH_EVIDENCE_STRUCTURE_MISSING")
        else:
            for key, value in required.items():
                if obj.get(key) != value:
                    errors.append("EXTERNAL_PROCESS_DEATH_EVIDENCE_STRUCTURE_INVALID:" + key)
            if not isinstance(obj.get("candidate_pid"), int) or isinstance(obj.get("candidate_pid"), bool):
                errors.append("EXTERNAL_PROCESS_DEATH_EVIDENCE_PID_MISSING")
            if "candidate_exit_status" not in obj:
                errors.append("EXTERNAL_PROCESS_DEATH_EVIDENCE_EXIT_STATUS_MISSING")
    elif type(obj) is dict and obj.get("external_os_termination_performed") is True:
        errors.append("EXTERNAL_PROCESS_DEATH_ACTION_REQUIRES_QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY_TAG")
    for container_name, container in (("actual", actual), ("evidence", evidence)):
        for path, value in _walk(container, "$." + container_name):
            if type(value) is dict:
                for key, child in value.items():
                    if child is True and str(key) in EXTERNAL_KILL_FORBIDDEN_TRUE_KEYS:
                        errors.append("EXTERNAL_KILL_OR_C5_B14_COVERAGE_CLAIM_FORBIDDEN:" + path + "." + str(key))
            elif type(value) is str and EXTERNAL_KILL_FORBIDDEN_TEXT_RE.search(value) and not NEGATIVE_CLAIM_TEXT_RE.search(value):
                errors.append("EXTERNAL_KILL_CANNOT_COVER_PHYSICAL_POWER_ENOSPC_REORDER_OR_B14_C5")
            if type(value) is dict and not tag_list:
                for key, child in value.items():
                    if child is True and str(key) in {"external_os_termination_performed", "external_kill_performed", "qa_external_os_process_death_recovery_performed"}:
                        errors.append("EXTERNAL_PROCESS_DEATH_ACTION_REQUIRES_QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY_TAG")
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
            errors.append("REAL_A_UNKNOWN_TEST_ID:" + str(test_id))
        if test_id in seen:
            errors.append("REAL_A_DUPLICATE_TEST_RESULT:" + str(test_id))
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
        if item.get("actor_enrollment_addendum_sha256") != delivery.get("actor_enrollment_addendum_sha256"):
            errors.append("REAL_A_RESULT_STAGE2_ADDENDUM_HASH_MISMATCH:" + str(test_id))
        if item.get("compiled_pin_sha256") != delivery.get("compiled_pin_sha256"):
            errors.append("REAL_A_RESULT_COMPILED_PIN_HASH_MISMATCH:" + str(test_id))
        actual = item.get("actual") if type(item.get("actual")) is dict else {}
        evidence = item.get("evidence") if type(item.get("evidence")) is dict else {}
        errors.extend(validate_external_process_death_evidence(actual, evidence, str(test_id), item.get("qa_os_action_tags")))
        invoked = actual.get("runtime_process_invoked") is True or evidence.get("runtime_process_invoked") is True
        if status == "PASS":
            if not invoked:
                errors.append("PASS_WITHOUT_RUNTIME_PROCESS_INVOCATION:" + str(test_id))
            if type(item.get("rc")) is not int:
                errors.append("PASS_WITHOUT_INTEGER_RUNTIME_RC:" + str(test_id))
            if actual.get("not_run") is True or actual.get("unexecuted") is True or evidence.get("not_run") is True:
                errors.append("NOT_RUN_OR_UNEXECUTED_ITEM_CANNOT_BE_PASS:" + str(test_id))
        if actual.get("not_run") is True and status == "PASS":
            errors.append("NOT_RUN_ITEM_CANNOT_BE_PASS:" + str(test_id))
    counts = report.get("counts") if isinstance(report.get("counts"), dict) else {}
    for name in REQUIRED_COUNTS:
        if counts.get(name) != tally[name]:
            errors.append("COUNTS_DO_NOT_EQUAL_STATUS_TALLY:" + name)
    if report.get("a_only_scope_pass") is True or report.get("all_74_a_pass_claimed") is True:
        if tally["PASS"] != 74 or tally["FAIL"] or tally["BLOCKED"] or tally["NOT_RUN"] or len(seen) != 74 or seen != A74_IDS:
            errors.append("A_ONLY_FULL_SCOPE_PASS_CLAIM_REQUIRES_74_OK")
    errors.extend(_forbidden_old_refs(report))
    from .item249_gate import validate_unfrozen_extension_claims as gate_ext
    errors.extend(gate_ext(report))
    return sorted(set(errors))
