"""QA-only Item249 three-stage gate, Stage2 actor addendum and external-kill policy.

This module validates metadata and synthetic fixtures only. It never writes an
adapter, imports a runtime candidate, starts a candidate process, or executes A74.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from . import oracle

PACKAGE_ROOT = Path(__file__).resolve().parent
ACTOR_SCHEMA_PATH = PACKAGE_ROOT / "runtime_actor_enrollment.schema.json"
EXTENSIONS_PATH = PACKAGE_ROOT / "item249_new_contract_extensions.json"

STAGE1_MANIFEST = "STAGE1_TENTATIVE_EXACT_MANIFEST"
STAGE_FINAL_MANIFEST = "FINAL_POST_STAGE2_EXACT_BUILD_MANIFEST"
STAGE1_STATUS = "DELIVERED_FOR_QA_PRELIMINARY_PREFLIGHT"
STAGE_FINAL_STATUS = "DELIVERED_FOR_QA_FINAL_PREFLIGHT"
PRELIMINARY_STATUS = "PRELIMINARY_ABI_ONLY"
FINAL_BOUND_STATUS = "FINAL_READY_BOUND"
BLOCKED_STATUS = "PREFLIGHT_BLOCKED"
FAIL_STATUS = "PREFLIGHT_FAIL"
QA_ACTOR_KIND = "AUTHORIZED_QA_HARNESS_OPERATOR"
EXTERNAL_KILL_TAG = "QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY"
EXTERNAL_KILL_ALLOWED_A_CASES = frozenset({"E-LOCK-010", "D-FS-011"})
EXTENSION_IDS = [
    "BACKUP_MANIFEST_AND_DURABLE_VERIFIER_FORMAT",
    "ROLLBACK_WORDING",
    "COMPLETE_21_FIELD_PROTECTED_PUBLIC_RESULT",
    "MACHINE_WIDE_SINGLE_PENDING",
    "QA_ACTOR_ENROLLMENT_RULES",
]
EXTENSION_REQUIRED_STATUS = "NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE"
REQUIRED_STAGE2_ADDENDUM_FIELDS = [
    "addendum_id", "recorded_at", "status", "ratifying_parties", "trust_boundary", "qa_actor_kind",
    "actor_binding_digest", "actor_binding_digest_generation", "actor_binding_digest_proof", "task_anchor",
    "anchor_assignment", "qa_registry_entry", "revocation_rotation_policy", "compiled_pin_sha256",
    "compiled_pin_injection_point", "owner_only_pin_status", "owner_only_pin_used",
    "owner_only_pin_can_satisfy_stage2", "late_enrollment_on_existing_compiled_pin_allowed",
    "compiled_pin_must_be_part_of_final_build_before_archive", "identity_change_requires_new_addendum_and_final_build",
    "final_build_identity", "final_manifest_binding",
]
REQUIRED_PREFLIGHT_CHECKS_V2 = {
    "FREEZE_OBJECT_AND_TAG_IDENTITY", "CANDIDATE_IDENTITY_BRANCH_CLEAN", "ANCESTRY_AND_NO_CFC_ABSORPTION",
    "FROZEN_BLOB_IDENTITY", "DELTA_FILE_LIST_AND_DIFF", "ARCHIVE_REPRODUCTION_TAR_ZIP",
    "MEMBER_HASHES_AND_SAFE_UNPACK", "ABI_SIGNATURE_AND_ENTRY_SURFACE",
    "PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY", "LOCAL_EVIDENCE_AND_TEST_ONLY_IMPORT_EXCLUSION",
    "QA_ADAPTER_BINDING", "A74_NOT_RUN_AT_PREFLIGHT",
}
TEST_ONLY_TOKEN_RE = re.compile(r"(?i)(?:^|[_.:/-])(?:recovery_child|config_root|test_only_config(?:_root)?|kill_after(?:_n)?|kill_at|kill_delay|fault_inject|cutpoint|schedule_inject|test_seam|test_hook)(?:$|[_.:/-])")
TEST_ONLY_PARAM_RE = re.compile(r"(?i)\b[a-z0-9_]*(?:recovery_child|config_root|kill_after|kill_at|kill_delay|fault_inject|cutpoint|schedule_inject|test_seam|test_hook)[a-z0-9_]*\b")
EXTENSION_TRUE_KEY_RE = re.compile(r"(?i)(?:satisfied_by_6dea|extension_claim_under_6dea|waiver_or_violation_cleared|extension_waiver_claimed|new_contract_extension_waived_by_6dea|cleared_by_6dea|satisfied_under_6dea)")
EXTENSION_BAD_TEXT_RE = re.compile(r"(?i)\b(?:SATISFIED_BY_6DEA|WAIVED_BY_6DEA|CLEARED_BY_6DEA|APPROVED_BY_6DEA_ALONE|WAIVER_GRANTED_BY_6DEA|EXTENSION_WAIVER_GRANTED)\b")
NEGATIVE_TEXT_RE = re.compile(r"(?i)\b(?:no|not|never|without|pending|unclaimed|forbidden|none|cannot|must not|required|not_authorized)\b")
CORE_MANIFEST_RULE = "SHA-256 of canonical compact UTF-8 JSON of final manifest with stage2_actor_enrollment_ref.addendum_sha256 replaced by null, sort_keys=true, ensure_ascii=false, separators=(comma,colon)"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def validate_unfrozen_extension_claims(value: object, path: str = "$", depth: int = 0) -> list[str]:
    """Reject any claim that a new extension is satisfied/waived by 6dea alone."""
    errors: list[str] = []
    if depth > 40:
        return ["EXTENSION_CLAIM_SCAN_DEPTH_LIMIT"]
    if type(value) is dict:
        for key, child in value.items():
            key_text = str(key)
            if child is True and EXTENSION_TRUE_KEY_RE.search(key_text):
                errors.append("UNFROZEN_EXTENSION_SATISFIED_OR_WAIVER_CLAIM_FORBIDDEN:" + path + "." + key_text)
            if key_text in EXTENSION_IDS and isinstance(child, dict):
                status = child.get("status")
                if status is not None and status != EXTENSION_REQUIRED_STATUS:
                    errors.append("UNFROZEN_EXTENSION_STATUS_NOT_NEW_CONTRACT_REQUIRED:" + path + "." + key_text)
                for flag in ("satisfied_by_6dea", "waiver_granted", "satisfied", "violation_cleared"):
                    if child.get(flag) is True:
                        errors.append("UNFROZEN_EXTENSION_SATISFIED_OR_WAIVER_CLAIM_FORBIDDEN:" + path + "." + key_text + "." + flag)
            errors.extend(validate_unfrozen_extension_claims(child, path + "." + key_text, depth + 1))
    elif type(value) is list:
        for index, child in enumerate(value[:512]):
            errors.extend(validate_unfrozen_extension_claims(child, f"{path}[{index}]", depth + 1))
    elif type(value) is str:
        if EXTENSION_BAD_TEXT_RE.search(value) and not NEGATIVE_TEXT_RE.search(value):
            errors.append("UNFROZEN_EXTENSION_SATISFIED_OR_WAIVER_CLAIM_FORBIDDEN:" + path)
    return errors


def _list_text(row: object, keys: tuple[str, ...]) -> str:
    if type(row) is dict:
        return " ".join(str(row.get(key, "")) for key in keys if type(row.get(key)) is str)
    return str(row) if type(row) is str else ""


def validate_test_only_impurity(manifest: dict[str, Any]) -> list[str]:
    """Check recovery_child / test-only CONFIG_ROOT cannot enter production closure or QA entry."""
    errors: list[str] = []
    abi = manifest.get("runtime_abi") if type(manifest.get("runtime_abi")) is dict else {}
    production_paths: set[str] = set()
    for row in abi.get("import_closure") if type(abi.get("import_closure")) is list else []:
        text = _list_text(row, ("module", "source_path"))
        if type(row) is dict and type(row.get("source_path")) is str:
            production_paths.add(row["source_path"])
        if TEST_ONLY_TOKEN_RE.search(text) or re.search(r"(?i)(?:recovery_child|config_root|test_only_config|kill_after)", text):
            errors.append("PRODUCTION_IMPORT_CLOSURE_CONTAINS_RECOVERY_CHILD_OR_TEST_ONLY_CONFIG_OR_INJECTION:" + str(row.get("module", "entry") if type(row) is dict else "entry"))
    for row in abi.get("wheel_or_package_inventory") if type(abi.get("wheel_or_package_inventory")) is list else []:
        text = _list_text(row, ("path", "packages"))
        if type(row) is dict and type(row.get("path")) is str:
            production_paths.add(row["path"])
        if TEST_ONLY_TOKEN_RE.search(text) or re.search(r"(?i)(?:recovery_child|config_root|test_only_config|kill_after)", text):
            errors.append("PRODUCTION_WHEEL_OR_PACKAGE_INVENTORY_CONTAINS_RECOVERY_CHILD_OR_TEST_ONLY_CONFIG_OR_INJECTION")
    for group in ("public_entries", "protected_entries"):
        for row in abi.get(group) if type(abi.get(group)) is list else []:
            text = _list_text(row, ("entry_id", "entry_api", "symbol_or_command", "signature"))
            if TEST_ONLY_TOKEN_RE.search(text) or TEST_ONLY_PARAM_RE.search(text):
                errors.append("QA_ENTRY_EXPOSES_RECOVERY_CHILD_TEST_CONFIG_ROOT_KILL_AFTER_OR_INJECTION:" + str(row.get("entry_id") if type(row) is dict else "entry"))
    ib = manifest.get("injection_boundary") if type(manifest.get("injection_boundary")) is dict else {}
    local_paths = ib.get("local_evidence_only_paths") if type(ib.get("local_evidence_only_paths")) is list else []
    overlap = set(local_paths) & production_paths
    if overlap:
        errors.append("LOCAL_EVIDENCE_ONLY_PATH_OVERLAPS_PRODUCTION_IMPORT_OR_WHEEL_CLOSURE")
    # Explicit declarations are schema constraints; repeat here for pure semantic callers.
    expected = {
        "candidate_local_selftest_or_restart_is_local_evidence_only": True,
        "recovery_child_in_production_wheel_or_import_closure": False,
        "test_only_config_root_in_production_or_qa_entry": False,
        "qa_entry_exposes_recovery_child_or_test_only_config_root": False,
        "kill_after_n_or_test_injection_entry_exposed": False,
        "qa_owns_external_os_process_death_only": True,
        "external_kill_evidence_tag": EXTERNAL_KILL_TAG,
        "external_kill_counts_as_b14_or_c5": False,
        "external_kill_proves_only_process_death_recovery": True,
        "external_kill_does_not_prove_power_loss_enospc_physical_durability_or_reorder": True,
    }
    for key, value in expected.items():
        if ib.get(key) != value:
            errors.append("INJECTION_OR_EXTERNAL_KILL_BOUNDARY_INVALID:" + key)
    return errors


def validate_manifest_extensions(manifest: object) -> list[str]:
    errors: list[str] = []
    if type(manifest) is not dict:
        return ["MANIFEST_EXTENSION_NOT_OBJECT"]
    stage = manifest.get("delivery_stage")
    status = manifest.get("delivery_status")
    if stage == STAGE1_MANIFEST:
        if status != STAGE1_STATUS:
            errors.append("STAGE1_MANIFEST_DELIVERY_STATUS_MUST_BE_PRELIMINARY")
        if manifest.get("stage2_actor_enrollment_ref") is not None:
            errors.append("STAGE1_TENTATIVE_MANIFEST_CANNOT_CLAIM_STAGE2_ACTOR_ENROLLMENT")
    elif stage == STAGE_FINAL_MANIFEST:
        if status != STAGE_FINAL_STATUS:
            errors.append("FINAL_MANIFEST_DELIVERY_STATUS_MUST_BE_FINAL")
        ref = manifest.get("stage2_actor_enrollment_ref")
        if type(ref) is not dict:
            errors.append("FINAL_MANIFEST_REQUIRES_STAGE2_ACTOR_ENROLLMENT_REF")
        else:
            for key, value in {
                "qa_actor_kind": QA_ACTOR_KIND,
                "owner_only_pin_used": False,
            }.items():
                if ref.get(key) != value:
                    errors.append("FINAL_MANIFEST_STAGE2_REF_INVALID:" + key)
            for key in ("addendum_id", "addendum_sha256", "actor_binding_digest", "task_anchor", "compiled_pin_sha256"):
                if key not in ref:
                    errors.append("FINAL_MANIFEST_STAGE2_REF_MISSING:" + key)
    else:
        errors.append("DELIVERY_STAGE_UNKNOWN")
    abi_stability = manifest.get("abi_stability") if type(manifest.get("abi_stability")) is dict else {}
    expected_abi = {
        "stable_abi_for_qa_adapter_stage3": True,
        "candidate_supplies_qa_adapter_source_or_hash": False,
        "qa_adapter_authoring_stage": "STAGE3_QA_ONLY_AFTER_FINAL_BUILD",
        "breaking_abi_change_requires_new_stage1_manifest": True,
    }
    for key, value in expected_abi.items():
        if abi_stability.get(key) != value:
            errors.append("STAGE1_STABLE_ABI_STABILITY_INVALID:" + key)
    ext = manifest.get("unfrozen_extensions") if type(manifest.get("unfrozen_extensions")) is dict else {}
    if ext.get("tracked_extension_ids") != EXTENSION_IDS or ext.get("status") != EXTENSION_REQUIRED_STATUS:
        errors.append("UNFROZEN_EXTENSIONS_TRACKING_INVALID")
    for key in ("satisfied_by_6dea", "extension_claim_under_6dea", "waiver_or_violation_cleared"):
        if ext.get(key) is not False:
            errors.append("UNFROZEN_EXTENSION_SATISFIED_OR_WAIVER_CLAIM_FORBIDDEN:" + key)
    errors.extend(validate_test_only_impurity(manifest))
    errors.extend(validate_unfrozen_extension_claims(manifest))
    return sorted(set(errors))


def compute_manifest_core_sha256(manifest: dict[str, Any]) -> str:
    clone = copy.deepcopy(manifest)
    ref = clone.get("stage2_actor_enrollment_ref")
    if type(ref) is dict:
        ref["addendum_sha256"] = None
    return _sha256_bytes(_canonical_bytes(clone))


def build_identity_from_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    candidate = manifest.get("candidate") if type(manifest.get("candidate")) is dict else {}
    archives = manifest.get("archives") if type(manifest.get("archives")) is dict else {}
    abi = manifest.get("runtime_abi") if type(manifest.get("runtime_abi")) is dict else {}
    archive_set = {}
    for key in ("raw_tar", "prefixed_tar", "git_zip"):
        item = archives.get(key) if type(archives.get(key)) is dict else {}
        archive_set[key] = {
            "format": item.get("format"), "bytes": item.get("bytes"), "sha256": item.get("sha256"),
            "prefix": item.get("prefix"), "git_archive_commit": item.get("git_archive_commit"),
        }
    wheel_inventory = abi.get("wheel_or_package_inventory") if type(abi.get("wheel_or_package_inventory")) is list else []
    return {
        "candidate_commit": candidate.get("commit"),
        "candidate_tree": candidate.get("tree"),
        "wheel_or_package_inventory_sha256": _sha256_bytes(_canonical_bytes(wheel_inventory)),
        "archive_set_digest": _sha256_bytes(_canonical_bytes(archive_set)),
        "raw_tar_sha256": (archives.get("raw_tar") or {}).get("sha256") if type(archives.get("raw_tar")) is dict else None,
        "prefixed_tar_sha256": (archives.get("prefixed_tar") or {}).get("sha256") if type(archives.get("prefixed_tar")) is dict else None,
        "git_zip_sha256": (archives.get("git_zip") or {}).get("sha256") if type(archives.get("git_zip")) is dict else None,
    }


def validate_actor_enrollment_addendum(addendum: object, addendum_sha256: str | None = None) -> list[str]:
    """Pure Stage2 actor enrollment schema + cross-field and lifecycle checks."""
    schema = json.loads(ACTOR_SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = sorted({f"SCHEMA:{code}" for code, _path in oracle.schema_errors(addendum, schema, schema)})
    if type(addendum) is not dict:
        return errors
    if addendum_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", addendum_sha256):
        errors.append("ADDENDUM_FILE_SHA256_INVALID")
    if addendum.get("qa_actor_kind") != QA_ACTOR_KIND:
        errors.append("STAGE2_REQUIRES_AUTHORIZED_QA_HARNESS_OPERATOR_ACTOR")
    if addendum.get("owner_only_pin_used") is not False or addendum.get("owner_only_pin_can_satisfy_stage2") is not False:
        errors.append("OWNER_ONLY_COMPILED_PIN_CANNOT_SATISFY_STAGE2_QA_ACTOR_GATE")
    if addendum.get("owner_only_pin_status") not in {"CURRENT_OWNER_READINESS_ONLY", "NOT_QA_TASK_BOUND_ACTOR"}:
        errors.append("OWNER_ONLY_PIN_STATUS_INVALID")
    if addendum.get("late_enrollment_on_existing_compiled_pin_allowed") is not False:
        errors.append("LATE_ACTOR_ENROLLMENT_ON_EXISTING_COMPILED_PIN_FORBIDDEN")
    if addendum.get("compiled_pin_must_be_part_of_final_build_before_archive") is not True:
        errors.append("COMPILED_PIN_MUST_BE_PART_OF_FINAL_BUILD_BEFORE_ARCHIVE")
    if addendum.get("identity_change_requires_new_addendum_and_final_build") is not True:
        errors.append("IDENTITY_CHANGE_MUST_REQUIRE_NEW_ADDENDUM_AND_FINAL_BUILD")
    registry = addendum.get("qa_registry_entry") if type(addendum.get("qa_registry_entry")) is dict else {}
    if registry.get("actor_kind") != QA_ACTOR_KIND or registry.get("task_anchor") != addendum.get("task_anchor") or registry.get("entry_status") != "ENROLLED":
        errors.append("STAGE2_QA_REGISTRY_ENTRY_MUST_BE_ENROLLED_TASK_BOUND_QA_ACTOR")
    anchor = addendum.get("anchor_assignment") if type(addendum.get("anchor_assignment")) is dict else {}
    if anchor.get("allowed_actor_kind") != QA_ACTOR_KIND:
        errors.append("STAGE2_ANCHOR_MUST_ALLOW_AUTHORIZED_QA_HARNESS_OPERATOR")
    lifecycle = anchor.get("lifecycle") if type(anchor.get("lifecycle")) is dict else {}
    try:
        start = oracle.utc_microseconds(lifecycle.get("active_from"))
        end = oracle.utc_microseconds(lifecycle.get("active_until"))
        if start >= end:
            errors.append("STAGE2_ANCHOR_LIFECYCLE_ACTIVE_WINDOW_INVALID")
    except Exception:
        errors.append("STAGE2_ANCHOR_LIFECYCLE_TIME_INVALID")
    policy = addendum.get("revocation_rotation_policy") if type(addendum.get("revocation_rotation_policy")) is dict else {}
    for key in ("revocation_requires_new_final_build", "rotation_requires_new_final_build", "old_pin_invalidated_on_revocation_or_rotation"):
        if policy.get(key) is not True:
            errors.append("STAGE2_REVOCATION_ROTATION_POLICY_INCOMPLETE:" + key)
    injection = addendum.get("compiled_pin_injection_point") if type(addendum.get("compiled_pin_injection_point")) is dict else {}
    if injection.get("injected_pin_sha256") != addendum.get("compiled_pin_sha256"):
        errors.append("STAGE2_COMPILED_PIN_INJECTION_DIGEST_MISMATCH")
    if injection.get("qa_registry_entry_sha256") != registry.get("registry_entry_sha256"):
        errors.append("STAGE2_COMPILED_PIN_REGISTRY_ENTRY_DIGEST_MISMATCH")
    if injection.get("injection_verification_result") != "VERIFIED" or injection.get("injected_into_final_production_build") is not True:
        errors.append("STAGE2_COMPILED_PIN_INJECTION_NOT_VERIFIED_IN_FINAL_BUILD")
    if type(addendum.get("actor_binding_digest_generation")) is not str or len(addendum.get("actor_binding_digest_generation", "")) < 1:
        errors.append("STAGE2_ACTOR_BINDING_DIGEST_GENERATION_MISSING")
    if addendum.get("actor_binding_digest_proof", {}).get("verification_result") != "VERIFIED":
        errors.append("STAGE2_ACTOR_BINDING_DIGEST_PROOF_NOT_VERIFIED")
    manifest_binding = addendum.get("final_manifest_binding") if type(addendum.get("final_manifest_binding")) is dict else {}
    if manifest_binding.get("binding_rule") != CORE_MANIFEST_RULE:
        errors.append("STAGE2_FINAL_MANIFEST_BINDING_RULE_INVALID")
    if not re.fullmatch(r"[0-9a-f]{64}", str(manifest_binding.get("manifest_core_sha256", ""))):
        errors.append("STAGE2_FINAL_MANIFEST_CORE_SHA256_INVALID")
    errors.extend(validate_unfrozen_extension_claims(addendum))
    return sorted(set(errors))


def validate_stage2_binding(manifest: dict[str, Any], addendum: Any, addendum_sha256: str) -> list[str]:
    errors = validate_actor_enrollment_addendum(addendum, addendum_sha256)
    if type(addendum) is not dict:
        return sorted(set(errors + ["STAGE2_ADDENDUM_ROOT_NOT_OBJECT"]))
    ref = manifest.get("stage2_actor_enrollment_ref")
    if type(ref) is not dict:
        return sorted(set(errors + ["FINAL_MANIFEST_MISSING_STAGE2_ACTOR_ENROLLMENT_REF"]))
    expected_ref = {
        "addendum_id": addendum.get("addendum_id"),
        "addendum_sha256": addendum_sha256,
        "actor_binding_digest": addendum.get("actor_binding_digest"),
        "task_anchor": addendum.get("task_anchor"),
        "qa_actor_kind": addendum.get("qa_actor_kind"),
        "compiled_pin_sha256": addendum.get("compiled_pin_sha256"),
        "owner_only_pin_used": addendum.get("owner_only_pin_used"),
    }
    for key, value in expected_ref.items():
        if ref.get(key) != value:
            errors.append("STAGE2_MANIFEST_REF_DISAGREES_WITH_ADDENDUM:" + key)
    actual_core = compute_manifest_core_sha256(manifest)
    binding = addendum.get("final_manifest_binding") if type(addendum.get("final_manifest_binding")) is dict else {}
    if actual_core != binding.get("manifest_core_sha256"):
        errors.append("POST_STAGE2_MANIFEST_CHANGED_REQUIRES_NEW_FINAL_BUILD_AND_ADDENDUM")
    actual_build = build_identity_from_manifest(manifest)
    if actual_build != addendum.get("final_build_identity"):
        errors.append("POST_STAGE2_IDENTITY_CHANGED_REQUIRES_NEW_FINAL_BUILD_AND_ADDENDUM")
    return sorted(set(errors))


def _stage2_summary_public(addendum: dict[str, Any], addendum_sha256: str) -> dict[str, Any]:
    injection = addendum.get("compiled_pin_injection_point") if type(addendum.get("compiled_pin_injection_point")) is dict else {}
    registry = addendum.get("qa_registry_entry") if type(addendum.get("qa_registry_entry")) is dict else {}
    policy = addendum.get("revocation_rotation_policy") if type(addendum.get("revocation_rotation_policy")) is dict else {}
    proof = addendum.get("actor_binding_digest_proof") if type(addendum.get("actor_binding_digest_proof")) is dict else {}
    binding = addendum.get("final_manifest_binding") if type(addendum.get("final_manifest_binding")) is dict else {}
    return {
        "addendum_id": addendum.get("addendum_id"),
        "addendum_sha256": addendum_sha256,
        "actor_binding_digest": addendum.get("actor_binding_digest"),
        "actor_binding_digest_proof_sha256": proof.get("proof_sha256"),
        "task_anchor": addendum.get("task_anchor"),
        "qa_registry_entry_sha256": registry.get("registry_entry_sha256"),
        "qa_actor_kind": addendum.get("qa_actor_kind"),
        "compiled_pin_sha256": addendum.get("compiled_pin_sha256"),
        "compiled_pin_injection_point_sha256": _sha256_bytes(_canonical_bytes(injection)),
        "revocation_rotation_policy_sha256": policy.get("policy_sha256"),
        "final_manifest_core_sha256": binding.get("manifest_core_sha256"),
        "trust_boundary": addendum.get("trust_boundary"),
        "ratifying_parties": addendum.get("ratifying_parties"),
        "owner_only_pin_used": addendum.get("owner_only_pin_used"),
        "owner_only_pin_can_satisfy_stage2": addendum.get("owner_only_pin_can_satisfy_stage2"),
        "final_build_identity": addendum.get("final_build_identity"),
        "identity_matches_final_candidate": True,
        "late_enrollment_on_existing_pin_forbidden": True,
    }


def _local_evidence_state(manifest: dict[str, Any]) -> dict[str, Any]:
    abi = manifest.get("runtime_abi") if type(manifest.get("runtime_abi")) is dict else {}
    ib = manifest.get("injection_boundary") if type(manifest.get("injection_boundary")) is dict else {}
    local_paths = ib.get("local_evidence_only_paths") if type(ib.get("local_evidence_only_paths")) is list else []
    production_paths = set()
    for row in abi.get("import_closure") if type(abi.get("import_closure")) is list else []:
        if type(row) is dict and type(row.get("source_path")) is str:
            production_paths.add(row["source_path"])
    for row in abi.get("wheel_or_package_inventory") if type(abi.get("wheel_or_package_inventory")) is list else []:
        if type(row) is dict and type(row.get("path")) is str:
            production_paths.add(row["path"])
    disjoint = not (set(local_paths) & production_paths)
    scan_errors = validate_test_only_impurity(manifest)
    return {
        "candidate_local_evidence_only_paths": list(local_paths),
        "declared_paths_disjoint_from_production_and_qa_entry": disjoint,
        "scan_result": "PASS" if not scan_errors else "FAIL",
        "checked": True,
        "detail": "AUTOMATED_MANIFEST_SCAN_CLEAR_QA_STATIC_REVIEW_IS_SEPARATE" if not scan_errors else "AUTOMATED_MANIFEST_SCAN_REJECTED_TEST_ONLY_OR_FORBIDDEN_BOUNDARY",
    }


def _reviewer_new_complete(reviewer: dict[str, Any] | None) -> bool:
    return bool(reviewer and reviewer.get("production_import_closure_excludes_recovery_child_and_test_only_config_root") is True and reviewer.get("candidate_local_evidence_excluded_from_production_and_qa_entry") is True)


def preflight_v2(
    manifest_path: str | Path,
    repo_root: str | Path,
    *,
    addendum_path: str | Path | None = None,
    delivery_root: str | Path | None = None,
    output_path: str | Path | None = None,
    reviewer: dict[str, Any] | None = None,
    adapter_spec: str | None = None,
) -> dict[str, Any]:
    """Closed three-stage preflight: Stage1 preliminary only, or Stage3 final readies A74."""
    from . import runtime_candidate_delivery as RD
    manifest_file = Path(manifest_path).resolve()
    repo = Path(repo_root).resolve()
    delivery = Path(delivery_root).resolve() if delivery_root is not None else repo
    started = RD.utc_now()
    manifest, manifest_bytes, manifest_sha = RD.load_manifest(manifest_file)
    stage = manifest.get("delivery_stage")
    addendum: dict[str, Any] | None = None
    addendum_sha: str | None = None
    if stage == STAGE1_MANIFEST:
        if addendum_path is not None or adapter_spec is not None:
            raise RD.DeliveryRejected("STAGE1_PRELIMINARY_CANNOT_BIND_STAGE2_OR_ADAPTER")
    elif stage == STAGE_FINAL_MANIFEST:
        if addendum_path is None:
            raise RD.DeliveryRejected("STAGE3_FINAL_READY_BOUND_REQUIRES_STAGE2_ACTOR_ENROLLMENT_ADDENDUM")
        addendum_file = Path(addendum_path).resolve()
        addendum_bytes = addendum_file.read_bytes()
        addendum_sha = RD._sha256_bytes(addendum_bytes)
        try:
            addendum = json.loads(addendum_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RD.DeliveryRejected("STAGE2_ACTOR_ENROLLMENT_ADDENDUM_JSON_INVALID") from exc
        if not isinstance(addendum, dict):
            raise RD.DeliveryRejected("STAGE2_ACTOR_ENROLLMENT_ADDENDUM_NOT_OBJECT")
        stage2_errors = validate_stage2_binding(manifest, addendum, addendum_sha)
        if stage2_errors:
            raise RD.DeliveryRejected(";".join(stage2_errors[:12]))
    else:
        raise RD.DeliveryRejected("UNKNOWN_DELIVERY_STAGE")
    manifest["_manifest_bytes_for_preflight"] = manifest_bytes
    manifest["_manifest_sha256_for_preflight"] = manifest_sha
    manifest["_manifest_relpath_for_preflight"] = manifest_file.relative_to(delivery).as_posix() if manifest_file.is_relative_to(delivery) else manifest_file.name
    manifest["_started_at"] = started
    reviewer_for_base = reviewer if reviewer and reviewer.get("abi_static_review_completed") is True else None
    base = RD._verify_manifest_against_git(manifest, repo, delivery, reviewer_for_base, adapter_spec)
    build_identity = build_identity_from_manifest(manifest)
    local_state = _local_evidence_state(manifest)
    stage2_summary = _stage2_summary_public(addendum, addendum_sha) if addendum is not None and addendum_sha is not None else None
    checks: list[dict[str, Any]] = []
    for check in base.get("checks", []):
        if not isinstance(check, dict):
            continue
        cid = check.get("id")
        if cid in {"ABI_SIGNATURE_AND_ENTRY_SURFACE", "PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY"}:
            reviewed = bool(reviewer_for_base and _reviewer_new_complete(reviewer))
            status_c = "PASS" if reviewed else "NOT_RUN"
            if stage == STAGE1_MANIFEST:
                detail_c = "STAGE1_PRELIMINARY_ABI_REVIEW_ONLY_NOT_STAGE3_FINAL" if reviewed else "STAGE1_PRELIMINARY_STATIC_REVIEW_PENDING"
            else:
                detail_c = "STAGE3_STATIC_ABI_AND_NO_INJECTION_REVIEW_PASS" if reviewed else "STAGE3_STATIC_ABI_AND_NO_INJECTION_REVIEW_PENDING"
        else:
            status_c, detail_c = check.get("status"), check.get("detail")
        checks.append({"id": cid, "status": status_c, "detail": detail_c})
    new_review = _reviewer_new_complete(reviewer)
    checks.append({"id": "LOCAL_EVIDENCE_AND_TEST_ONLY_IMPORT_EXCLUSION", "status": "PASS" if new_review else "NOT_RUN", "detail": "QA_REVIEW_CONFIRMED_LOCAL_AND_PRODUCTION_EXCLUSION" if new_review else "QA_STATIC_LOCAL_EVIDENCE_EXCLUSION_REVIEW_PENDING"})
    abi_review = dict(base.get("abi_review", {}))
    abi_review.update({
        "production_import_closure_excludes_recovery_child_and_test_only_config_root": new_review,
        "candidate_local_evidence_excluded_from_production_and_qa_entry": new_review,
        "status": "PASS" if new_review and abi_review.get("status") == "PASS" else "NOT_RUN",
    })
    adapter_info = dict(base.get("qa_only_adapter_binding", {}))
    adapter_bound = adapter_info.get("status") == "BOUND" and isinstance(adapter_info.get("adapter_spec"), str)
    if stage == STAGE1_MANIFEST:
        phase, status_value, readiness = "STAGE1_PRELIMINARY_ABI_PREFLIGHT", PRELIMINARY_STATUS, "NOT_READY"
        execution_ready, allowed = False, False
        actor_status = "NOT_ENROLLED_STAGE1_PRELIMINARY"
        adapter_info.update({"status": "NOT_BOUND", "adapter_spec": None})
        stage2_summary = None
    else:
        phase = "STAGE3_FINAL_READY_BOUND_PREFLIGHT"
        actor_status = "VERIFIED_STAGE2_ENROLLED_FINAL_BUILD"
        if adapter_bound and new_review and abi_review.get("status") == "PASS":
            status_value, readiness, execution_ready, allowed = FINAL_BOUND_STATUS, FINAL_BOUND_STATUS, True, True
            adapter_info.update({"status": "BOUND"})
        else:
            status_value, readiness, execution_ready, allowed = BLOCKED_STATUS, "NOT_READY", False, False
            adapter_info.update({"status": "BOUND" if adapter_bound else "NOT_BOUND", "adapter_spec": adapter_spec if adapter_bound else None})
    manifest_rec = dict(base.get("manifest", {}))
    manifest_rec["delivery_stage"] = stage
    candidate_rec = dict(base.get("candidate", {}))
    candidate_rec.update({"wheel_or_package_inventory_sha256": build_identity["wheel_or_package_inventory_sha256"], "archive_set_digest": build_identity["archive_set_digest"]})
    ext = manifest.get("unfrozen_extensions") if type(manifest.get("unfrozen_extensions")) is dict else {}
    record = {
        "kind": "QA_M7_V21_RUNTIME_CANDIDATE_PREFLIGHT",
        "schema_version": "1.0",
        "preflight_id": base.get("preflight_id"),
        "started_at": base.get("started_at", started),
        "finished_at": RD.utc_now(),
        "preflight_phase": phase,
        "status": status_value,
        "readiness_status": readiness,
        "execution_ready": execution_ready,
        "a74_execution_allowed": allowed,
        "actor_enrollment_status": actor_status,
        "result_scope": "PREFLIGHT_ONLY_NO_RUNTIME_TESTS_NO_A74_RESULTS",
        "runtime_execution_performed": False,
        "manifest": manifest_rec,
        "freeze": base.get("freeze"),
        "candidate": candidate_rec,
        "checks": checks,
        "archive_verification": base.get("archive_verification"),
        "abi_review": abi_review,
        "local_evidence_exclusion": local_state,
        "stage2_actor_enrollment": stage2_summary,
        "qa_only_adapter_binding": adapter_info,
        "current_a74": {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0},
        "unfrozen_extensions": {"status": ext.get("status"), "tracked_extension_ids": ext.get("tracked_extension_ids"), "satisfied_by_6dea": ext.get("satisfied_by_6dea"), "waiver_or_violation_cleared": ext.get("waiver_or_violation_cleared")},
        "claims": {"all_93_pass_claimed": False, "full_runtime_gate_satisfied": False, "product_pass": False, "h0_pass": False, "release_pass": False, "certification_pass": False, "api37_pass": False, "independent_qa_signed": False},
    }
    record_errors = RD._schema_errors(record, RD.PREFLIGHT_SCHEMA_PATH)
    if record_errors:
        raise RD.DeliveryRejected("PREFLIGHT_RECORD_SCHEMA_INVALID:" + ",".join(record_errors[:8]))
    if output_path is not None:
        target = Path(output_path).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        temp_target = target.with_name("." + target.name + ".tmp")
        temp_target.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        target.replace(temp_target)
    return record


def validate_preflight_semantics(record: object, manifest: dict[str, Any] | None = None, addendum: dict[str, Any] | None = None, addendum_sha256: str | None = None) -> list[str]:
    errors: list[str] = []
    if type(record) is not dict:
        return ["PREFLIGHT_RECORD_NOT_OBJECT"]
    status = record.get("status")
    phase = record.get("preflight_phase")
    checks = record.get("checks") if type(record.get("checks")) is list else []
    ids = [c.get("id") for c in checks if type(c) is dict]
    if len(ids) != len(set(ids)) or set(ids) != REQUIRED_PREFLIGHT_CHECKS_V2 or len(checks) != len(REQUIRED_PREFLIGHT_CHECKS_V2):
        errors.append("PREFLIGHT_CHECK_SET_NOT_EXACT_12")
    if record.get("runtime_execution_performed") is not False or record.get("current_a74") != {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}:
        errors.append("PREFLIGHT_MUST_NOT_RUN_OR_COUNT_A74")
    expected_claims = {"all_93_pass_claimed": False, "full_runtime_gate_satisfied": False, "product_pass": False, "h0_pass": False, "release_pass": False, "certification_pass": False, "api37_pass": False, "independent_qa_signed": False}
    if record.get("claims") != expected_claims:
        errors.append("PREFLIGHT_FORBIDDEN_CLAIM")
    ext = record.get("unfrozen_extensions") if type(record.get("unfrozen_extensions")) is dict else {}
    if ext.get("status") != EXTENSION_REQUIRED_STATUS or ext.get("tracked_extension_ids") != EXTENSION_IDS or ext.get("satisfied_by_6dea") is not False or ext.get("waiver_or_violation_cleared") is not False:
        errors.append("PREFLIGHT_UNFROZEN_EXTENSION_CLAIM_OR_STATUS_INVALID")
    errors.extend(validate_unfrozen_extension_claims(record))
    if status == PRELIMINARY_STATUS:
        if phase != "STAGE1_PRELIMINARY_ABI_PREFLIGHT":
            errors.append("PRELIMINARY_MUST_BE_STAGE1_PRELIMINARY_ABI_PREFLIGHT")
        if record.get("readiness_status") != "NOT_READY" or record.get("execution_ready") is not False or record.get("a74_execution_allowed") is not False:
            errors.append("PRELIMINARY_MUST_BE_NOT_READY_EXECUTION_FALSE_A74_FORBIDDEN")
        if record.get("actor_enrollment_status") != "NOT_ENROLLED_STAGE1_PRELIMINARY" or record.get("stage2_actor_enrollment") is not None:
            errors.append("PRELIMINARY_CANNOT_BIND_OR_CLAIM_STAGE2_ACTOR_ENROLLMENT")
        binding = record.get("qa_only_adapter_binding") if type(record.get("qa_only_adapter_binding")) is dict else {}
        if binding.get("status") != "NOT_BOUND" or binding.get("adapter_spec") is not None:
            errors.append("PRELIMINARY_ADAPTER_BINDING_MUST_BE_NOT_BOUND")
        if any(type(c) is dict and c.get("id") == "QA_ADAPTER_BINDING" and c.get("status") == "PASS" for c in checks):
            errors.append("PRELIMINARY_CANNOT_HAVE_PASSING_ADAPTER_CHECK")
    elif status == FINAL_BOUND_STATUS:
        if phase != "STAGE3_FINAL_READY_BOUND_PREFLIGHT":
            errors.append("FINAL_READY_BOUND_MUST_BE_STAGE3_PREFLIGHT")
        if record.get("readiness_status") != FINAL_BOUND_STATUS or record.get("execution_ready") is not True or record.get("a74_execution_allowed") is not True:
            errors.append("FINAL_READY_BOUND_REQUIRES_EXECUTION_READY_AND_A74_ALLOWED")
        if record.get("actor_enrollment_status") != "VERIFIED_STAGE2_ENROLLED_FINAL_BUILD" or type(record.get("stage2_actor_enrollment")) is not dict:
            errors.append("FINAL_READY_BOUND_REQUIRES_VERIFIED_STAGE2_ACTOR_ENROLLMENT")
        binding = record.get("qa_only_adapter_binding") if type(record.get("qa_only_adapter_binding")) is dict else {}
        if binding.get("status") != "BOUND" or not binding.get("adapter_spec"):
            errors.append("FINAL_READY_BOUND_REQUIRES_QA_ONLY_ADAPTER_BOUND")
        abi = record.get("abi_review") if type(record.get("abi_review")) is dict else {}
        if abi.get("status") != "PASS" or abi.get("production_import_closure_and_wheel_inventory_reviewed") is not True or abi.get("production_import_closure_excludes_recovery_child_and_test_only_config_root") is not True or abi.get("candidate_local_evidence_excluded_from_production_and_qa_entry") is not True:
            errors.append("FINAL_READY_BOUND_REQUIRES_STATIC_ABI_NO_INJECTION_AND_LOCAL_EXCLUSION_REVIEW_PASS")
        loc = record.get("local_evidence_exclusion") if type(record.get("local_evidence_exclusion")) is dict else {}
        if loc.get("scan_result") != "PASS" or loc.get("checked") is not True or loc.get("declared_paths_disjoint_from_production_and_qa_entry") is not True:
            errors.append("FINAL_READY_BOUND_REQUIRES_LOCAL_EVIDENCE_EXCLUSION_PASS")
        if any(type(c) is not dict or c.get("status") != "PASS" for c in checks):
            errors.append("FINAL_READY_BOUND_REQUIRES_ALL_12_CHECKS_PASS")
        if type(record.get("stage2_actor_enrollment")) is dict:
            s2 = record["stage2_actor_enrollment"]
            if s2.get("qa_actor_kind") != QA_ACTOR_KIND or s2.get("owner_only_pin_used") is not False or s2.get("owner_only_pin_can_satisfy_stage2") is not False or s2.get("identity_matches_final_candidate") is not True:
                errors.append("FINAL_READY_BOUND_STAGE2_SUMMARY_INVALID_OR_OWNER_ONLY_PIN")
    elif status in {BLOCKED_STATUS, FAIL_STATUS}:
        if record.get("readiness_status") == FINAL_BOUND_STATUS or record.get("execution_ready") is not False or record.get("a74_execution_allowed") is not False:
            errors.append("BLOCKED_OR_FAIL_PREFLIGHT_CANNOT_BE_READY_OR_ALLOW_A74")
    else:
        errors.append("UNKNOWN_PREFLIGHT_STATUS")
    if manifest is not None:
        if type(manifest) is not dict:
            errors.append("MANIFEST_NOT_OBJECT_FOR_PREFLIGHT_CHECK")
        else:
            rec = record.get("manifest") if type(record.get("manifest")) is dict else {}
            if rec.get("delivery_stage") != manifest.get("delivery_stage"):
                errors.append("PREFLIGHT_MANIFEST_STAGE_MISMATCH")
            if status == PRELIMINARY_STATUS and manifest.get("delivery_stage") != STAGE1_MANIFEST:
                errors.append("PRELIMINARY_CANNOT_BIND_FINAL_MANIFEST")
            if status == FINAL_BOUND_STATUS and manifest.get("delivery_stage") != STAGE_FINAL_MANIFEST:
                errors.append("FINAL_READY_BOUND_REQUIRES_FINAL_POST_STAGE2_MANIFEST")
            actual_build = build_identity_from_manifest(manifest)
            candidate = record.get("candidate") if type(record.get("candidate")) is dict else {}
            record_build = {
                "candidate_commit": candidate.get("commit"), "candidate_tree": candidate.get("tree"),
                "wheel_or_package_inventory_sha256": candidate.get("wheel_or_package_inventory_sha256"),
                "archive_set_digest": candidate.get("archive_set_digest"), "raw_tar_sha256": candidate.get("raw_tar_sha256"),
                "prefixed_tar_sha256": candidate.get("prefixed_tar_sha256"), "git_zip_sha256": candidate.get("git_zip_sha256"),
            }
            for key in ("candidate_commit", "candidate_tree", "wheel_or_package_inventory_sha256", "archive_set_digest", "raw_tar_sha256", "prefixed_tar_sha256", "git_zip_sha256"):
                if record_build.get(key) != actual_build.get(key):
                    errors.append("PREFLIGHT_CANDIDATE_BUILD_IDENTITY_DISAGREES_WITH_MANIFEST:" + key)
            if status == FINAL_BOUND_STATUS:
                core = compute_manifest_core_sha256(manifest)
                s2 = record.get("stage2_actor_enrollment") if type(record.get("stage2_actor_enrollment")) is dict else {}
                if s2.get("final_manifest_core_sha256") != core:
                    errors.append("POST_STAGE2_MANIFEST_CHANGED_REQUIRES_NEW_FINAL_BUILD_AND_ADDENDUM")
    if addendum is not None:
        errors.extend(validate_actor_enrollment_addendum(addendum, addendum_sha256))
        if status == PRELIMINARY_STATUS:
            errors.append("ADDENDUM_CANNOT_BE_ATTACHED_TO_PRELIMINARY_RECORD")
        s2 = record.get("stage2_actor_enrollment") if type(record.get("stage2_actor_enrollment")) is dict else {}
        if addendum_sha256 is not None and s2.get("addendum_sha256") != addendum_sha256:
            errors.append("PREFLIGHT_ADDENDUM_SHA256_MISMATCH")
        for key in ("addendum_id", "actor_binding_digest", "task_anchor", "compiled_pin_sha256", "qa_actor_kind"):
            if s2.get(key) != addendum.get(key):
                errors.append("PREFLIGHT_STAGE2_SUMMARY_DISAGREES_WITH_ADDENDUM:" + key)
        binding = addendum.get("final_manifest_binding") if type(addendum.get("final_manifest_binding")) is dict else {}
        if s2.get("final_manifest_core_sha256") != binding.get("manifest_core_sha256"):
            errors.append("PREFLIGHT_STAGE2_CORE_MANIFEST_SHA_DISAGREES_WITH_ADDENDUM")
        if manifest is not None and type(manifest) is dict:
            if addendum.get("final_build_identity") != build_identity_from_manifest(manifest):
                errors.append("POST_STAGE2_IDENTITY_CHANGED_REQUIRES_NEW_FINAL_BUILD_AND_ADDENDUM")
            if compute_manifest_core_sha256(manifest) != binding.get("manifest_core_sha256"):
                errors.append("POST_STAGE2_MANIFEST_CHANGED_REQUIRES_NEW_FINAL_BUILD_AND_ADDENDUM")
    return sorted(set(errors))
