from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render_contract_v2_doc import render, render_review  # noqa: E402


class ContractError(ValueError):
    pass


def require(condition: object, message: str) -> None:
    if not condition:
        raise ContractError(message)


def no_duplicate_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def strict_json(text: str, label: str) -> Any:
    try:
        return json.loads(text, object_pairs_hook=no_duplicate_object)
    except ContractError as exc:
        raise ContractError(f"{label}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ContractError(f"{label}: invalid JSON: {exc}") from exc


def json_type(value: object) -> str:
    if value is None:
        return "null"
    if type(value) is bool:
        return "boolean"
    if type(value) is int:
        return "integer"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


V1_SHA256 = "3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e"
V1_WORKTREE_CRLF_AUXILIARY_SHA256 = "ee9db2a122c5c5c76c6af1c7345e987cc501d4887334525d5ab5160829612b38"
SEMANTIC_PROJECTION_SHA256 = "5c392c04e0cab969cce2e2b10ee26ad6b7cbb8d9a8d6ea725c95d462b9a33e22"
UUID4 = "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"

VERIFIED_EXPECTED: dict[str, tuple[str, object]] = {
    "INVENTORY_OBSERVED": ("PASS", True), "DEVICE_BASELINE_VERIFIED": ("PASS", True),
    "WIFI_ASSOCIATION_AND_IP_OBSERVED": ("PASS", True), "ALREADY_SATISFIED": ("PASS", True),
    "GOOGLE_ACCOUNT_OBSERVED": ("PASS", True), "AUTHORIZATION_REGISTERED": ("PASS", True),
    "AUTHORIZATION_LISTED": ("PASS", True), "AUTHORIZATION_REVOKED": ("PASS", True),
    "OPEN_NETWORK_APPROVED": ("PASS", True), "INTENT_VERIFIED_SATISFIED": ("PASS", True),
    "INTENT_LISTED": ("PASS", True), "LOCAL_DISPOSITION_RECORDED": ("PASS", None),
    "WIFI_HUMAN_INPUT_REQUIRED": ("MANUAL_REQUIRED", None), "GOOGLE_HUMAN_GUIDANCE_REQUIRED": ("MANUAL_REQUIRED", None),
    "GOOGLE_HUMAN_REPORT_WAITING": ("MANUAL_REQUIRED", None), "UNVERIFIED_COMBO": ("BLOCKED", False),
    "UNSUPPORTED_OS": ("BLOCKED", None), "DEVICE_UNAUTHORIZED": ("BLOCKED", False),
    "AUTHORIZATION_EXPIRED": ("BLOCKED", False), "PERMISSION_DENIED": ("BLOCKED", False),
    "DEVICE_LOCKED": ("BLOCKED", None), "TRANSPORT_DISCONNECTED": ("BLOCKED", False),
    "PRODUCTION_ADB_UNTRUSTED": ("BLOCKED", False), "READ_TIMEOUT": ("BLOCKED", None),
    "OBSERVATION_UNAVAILABLE": ("BLOCKED", None), "STATE_CONFLICT": ("BLOCKED", False),
    "WIFI_DISABLED": ("BLOCKED", False), "GMS_UNAVAILABLE": ("BLOCKED", False),
    "NETWORK_UNAVAILABLE": ("BLOCKED", False), "GOOGLE_RISK_CONTROL": ("BLOCKED", False),
    "CREDENTIAL_CHANNEL_UNAVAILABLE": ("BLOCKED", None), "OUTCOME_UNKNOWN": ("BLOCKED", None),
    "IDENTITY_MISMATCH": ("BLOCKED", False), "PENDING_INTENT": ("BLOCKED", None),
    "CONNECT_REJECTED": ("FAIL", False), "VERIFICATION_MISMATCH": ("FAIL", False),
    "WRONG_ACCOUNT": ("FAIL", False), "ACCOUNT_NOT_OBSERVED": ("FAIL", False),
    "INTERNAL_ERROR": ("FAIL", None), "PLAN_ONLY": ("NOT_RUN", None),
    "INVALID_REQUEST": ("NOT_RUN", None), "USER_CANCELLED": ("NOT_RUN", None),
    "WRITE_NOT_DISPATCHED": ("NOT_RUN", None), "AUTHORIZATION_EXPIRED_BEFORE_WRITE": ("NOT_RUN", False),
    "NO_PENDING_INTENT": ("NOT_RUN", False), "HUMAN_REPORT_CANCELLED": ("NOT_RUN", None),
}

CANCELLABLE = ["auth.register", "check", "google.guide", "google.verify", "inventory", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
TRUST_PIN = ["auth.register", "check", "google.guide", "google.verify", "inventory", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
API_RANGE_READS = ["check", "google.guide", "google.verify", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
OBSERVATION_READS = ["auth.register", "check", "google.guide", "google.verify", "inventory", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
LIVE_AUTH_EXPIRED = ["auth.approve-open", "check", "google.guide", "google.verify", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
AUTH_DENIED = ["auth.approve-open", "auth.revoke", "check", "google.guide", "google.verify", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
DISPOSE_REASONS = {"DEVICE_LOCKED", "INTERNAL_ERROR", "LOCAL_DISPOSITION_RECORDED", "NO_PENDING_INTENT"}
BANNED_TARGET_FIELDS = {"target_binding_hmac", "binding_key_generation", "binding_hmac", "target_fingerprint", "ssid_digest", "target_digest", "ssid", "raw_ssid", "password", "credential", "raw_serial", "serial"}


def walk_property_names(value: object, path: str = "$root") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            found.append((path, key))
            found.extend(walk_property_names(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(walk_property_names(child, f"{path}[{index}]"))
    return found


def validate_catalog(contract: dict[str, Any], schema: dict[str, Any], v1: dict[str, Any], *, check_doc: bool = True) -> dict[str, object]:
    require(contract.get("contract_id") == "adbflow-phase1-v2-hardened", "contract_id")
    require(contract.get("schema_version") == "2.0", "schema_version")
    require(contract.get("status") == "APPROVED_FROZEN_AUTHORITATIVE", "frozen authoritative status")
    require(contract.get("authority", {}).get("normative_for_frozen_v2_contract") is True, "normative frozen contract")
    require("normative_for_this_candidate" not in contract["authority"], "stale candidate authority field")
    require(contract.get("authority", {}).get("final_authority") is True, "final authority signoff")
    require(contract.get("authority", {}).get("authoritative_runtime_contract") is True, "authoritative runtime contract")
    semantic_keys = [
        "supersedes", "state_exit", "modes", "operations", "exit_catalog", "reason_definitions", "catalog_axes",
        "pending_effects", "reachability_freeze", "envelope_fields", "envelope_json_schema_file", "observation_contract",
        "truth_model", "write_precondition_rules", "dispatch_policy", "marker_policy", "outcome_preservation_overlays",
        "pending_binding_policy", "pending_intent_schema", "local_disposition_policy", "local_disposition_audit_schema",
        "b3_authorization_linearization", "identifier_and_path_policy", "ssid_validation", "data_shapes", "operation_data",
        "manual_actions", "manual_action_allowed_operations", "next_action_allowed_operations", "next_automatic", "local_state_writes",
        "local_write_semantics", "global_parse_reason", "v1_preservation_and_mapping",
    ]
    projection = {key: contract[key] for key in semantic_keys}
    # The approved 5c392c... anchor was computed on signed candidate 6b421756.
    # v1 hash provenance is metadata corrected by the QA follow-up, not behavior.
    # Normalize only those provenance fields to the signed-candidate snapshot.
    projection_v1 = copy.deepcopy(projection["v1_preservation_and_mapping"])
    for metadata_key in ("v1_hash_basis", "v1_canonical_byte_length", "worktree_crlf_auxiliary_sha256", "v1_worktree_auxiliary_basis"):
        projection_v1.pop(metadata_key, None)
    projection_v1["v1_sha256"] = V1_WORKTREE_CRLF_AUXILIARY_SHA256
    projection["v1_preservation_and_mapping"] = projection_v1
    projection_sha = hashlib.sha256(json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    signoff = contract["architect_signoff"]
    require(signoff["signoff_status"] == "APPROVED_FROZEN_AUTHORITATIVE", "architect signoff status")
    require(signoff["signing_authority"] == "architect" and signoff["signoff_date"] == "2026-12-28", "architect signoff role/date")
    require(signoff["reviewed_candidate_commit"] == "6b42175667af180b807325bc9966b387db714469", "reviewed candidate source")
    require(signoff["reviewed_candidate_sha256"] == "dccd033d4a93a5e3aa1c5af9b08917ccf7ac0de7ef10b62d8d0382dbd57faf25", "reviewed candidate digest")
    require(signoff["reviewed_contract_id"] == contract["contract_id"] and signoff["reviewed_schema_version"] == contract["schema_version"], "reviewed contract identity")
    require(signoff["owner_decision"] == {"item": "Item105", "decision": "批准P0保守方案", "selected_pending_policy": "Option A", "zero_new_persistent_secret": True, "recorded_date": "2026-12-28"}, "Owner Item105 decision")
    semantic_summary = " ".join(signoff["approved_semantics"])
    require(len(signoff["approved_semantics"]) == 9 and any("P0/P1" in x and "Items100-105" in x for x in signoff["approved_semantics"]), "approved semantics summary")
    for token in ("POSITIVE/TRUSTED_NEGATIVE/UNKNOWN", "Option A", "verified=true", "text markers", "B3", "M2", "SSID", "UUIDv4", "API37"):
        require(token in semantic_summary, f"architect approved semantics missing {token}")
    require(signoff["development_baseline"] == {"h0": "1df61a00bd4ba8eb54853603d59335c385a6016a", "role": "DEVELOPMENT_BASELINE_ONLY_NOT_RELEASE_APPROVAL", "release_approved": False, "pass_inherited": False}, "development H0 boundary")
    release = signoff["release_confirmation"]
    require(release["status"] == "ARCHITECT_SEMANTIC_AND_RELEASE_CONFIRMATION_APPROVED" and release["confirmed_date"] == "2026-12-28", "architect release confirmation")
    require(release["confirmation_type"] == "PRE_RELEASE_CONDITIONAL_REVIEW_CONFIRMED_BY_REQUIRED_CORRECTIVE_COMMIT_AND_PASSING_VALIDATION", "architect conditional release confirmation basis")
    require(release["authorizes"] == "START_PRODUCTION_IMPLEMENTATION_UNDER_OWNER_APPROVAL_AND_THIS_ARCHITECT_RELEASE_CONFIRMATION", "architect implementation-start authority")
    require(release["does_not_authorize_or_claim"] == ["INDEPENDENT_QA_SIGNOFF", "PRODUCT_PASS", "REAL_DEVICE_WRITE", "REAL_DEVICE_LOGIN", "POSITIVE_VALIDATION", "CERTIFICATION", "API37_PRODUCTION"], "release confirmation non-claims")
    require(release["supersedes_freeze_commit"] == "c85afacfb8b8212dfe7d3c0d99036328bb498862" and release["supersedes_status"] == "PRIOR_FREEZE_ON_HOLD_AND_SUPERSEDED_BY_THIS_CORRECTIVE_COMMIT", "c85 supersession metadata")
    gates = signoff["release_gates"]
    require(gates == {
        "contract_semantic_freeze": "APPROVED_FROZEN_AUTHORITATIVE",
        "architect_semantic_signoff": "APPROVED_2026-12-28",
        "architect_release_confirmation": "APPROVED_2026-12-28",
        "this_freeze_commit_release_confirmation": "ARCHITECT_SEMANTIC_AND_RELEASE_CONFIRMATION_APPROVED_2026-12-28",
        "independent_qa_signoff": "PENDING_NOT_SIGNED",
        "product_pass": "PENDING_INDEPENDENT_QA_NOT_CLAIMED",
        "real_device_write": "FROZEN_NOT_AUTHORIZED",
        "real_device_login": "FROZEN_NOT_AUTHORIZED",
        "positive_validation": "FROZEN_NOT_AUTHORIZED",
        "certification": "FROZEN_NOT_AUTHORIZED",
        "api37_production": "NO_GO_NOT_AUTHORIZED",
        "production_implementation_start": "AUTHORIZED_BY_OWNER_AND_ARCHITECT_RELEASE_CONFIRMATION",
        "production_implementation_start_is_not_qa_or_product_pass": True,
    }, "release gates exact")

    mappings = contract["item_mappings"]
    require(mappings["mapping_status"] == "APPROVED_FROZEN_TRACKING_MAPPING" and mappings["tracking_items"] == [100, 101, 102, 103, 104, 105], "approved Items100-105 tracking range")
    require(mappings["priorities"]["P0"]["tracking_items"] == [100, 101, 102] and mappings["priorities"]["P0"]["contract_mapping"] == "APPROVED_FROZEN" and mappings["priorities"]["P0"]["implementation_and_qa_closure"] == "NOT_CLOSED_BY_CONTRACT_FREEZE", "P0 tracking/closure")
    require(mappings["priorities"]["P1"]["tracking_items"] == [103, 104] and mappings["priorities"]["P1"]["contract_mapping"] == "APPROVED_FROZEN" and mappings["priorities"]["P1"]["implementation_and_qa_closure"] == "PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED", "P1 tracking/closure")
    gate_group = mappings["owner_decision_and_release_gate"]
    require(gate_group["tracking_items"] == [105] and gate_group["bl_id"] is None and gate_group["role"] == "OWNER_DECISION_AND_RELEASE_GATE_NOT_AN_ADDITIONAL_BL_ITEM" and gate_group["closure"] == "RELEASE_AND_QA_GATES_PENDING", "Item105 decision/release gate")
    expected_items = [
        {"item": "Item100", "priority": "P0", "bl_id": "BL-01", "contract_areas": ["truth_model", "verified semantics", "two safe pre-write paths", "UNKNOWN/OBSERVATION_UNAVAILABLE"], "qa_defect_ids": ["QA-P0-OBSERVATION-TRUTH-01"], "closure": "NOT_CLOSED_BY_CONTRACT_FREEZE"},
        {"item": "Item101", "priority": "P0", "bl_id": "BL-02", "contract_areas": ["dispatch irreversibility", "Option A pending", "M2 local disposition", "UUID/path", "Popen marker boundary"], "qa_defect_ids": ["QA-P0-POSTDISPATCH-BOOKKEEPING-01", "QA-CONTRACT-M2-REASON-01", "QA-ARCH-B2-CROSS-TARGET-01", "QA-P0-PENDING-ID-PATH-01", "QA-P0-EARLY-REJECT-MARKER-01"], "closure": "NOT_CLOSED_BY_CONTRACT_FREEZE"},
        {"item": "Item102", "priority": "P0", "bl_id": "BL-03", "contract_areas": ["trust-pin reason whitelist", "verified tri-state", "B3 authorization/revocation linearization", "auth/transport/machine contract (M3/M7/N2/N3 primary ownership)"], "qa_defect_ids": ["QA-P0-TRUST-WHITELIST-01", "QA-P0-UNKNOWN-VERIFIED-01", "QA-P0-AUTH-RACE-01"], "closure": "NOT_CLOSED_BY_CONTRACT_FREEZE"},
        {"item": "Item103", "priority": "P1", "bl_id": "BL-04", "contract_areas": ["parsing trustworthiness M4", "protected SSID M6", "inventory/no-permissions N1", "contract/transition_rules deduplication N4", "machine contract convergence"], "qa_defect_ids": [], "closure": "PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED"},
        {"item": "Item104", "priority": "P1", "bl_id": "BL-05", "contract_areas": ["README/primary report/support-matrix wording M8", "historical 0 devices/current API37 blocking/future API30-36 unverified", "redacted read-only corpus plan"], "qa_defect_ids": [], "closure": "PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED"},
        {"item": "Item105", "priority": "OWNER_DECISION_AND_RELEASE_GATE", "bl_id": None, "contract_areas": ["Owner decision approving the conservative P0 plan", "architect frozen mapping", "remaining NOT_COVERED and release gates"], "qa_defect_ids": [], "closure": "RELEASE_AND_QA_GATES_PENDING"},
    ]
    require(mappings["items"] == expected_items, "Items100-105 authoritative mapping/closure drift")
    expected_qa_mappings = []
    for item in expected_items:
        for defect in item["qa_defect_ids"]:
            expected_qa_mappings.append({"qa_defect_id": defect, "item": item["item"], "bl_id": item["bl_id"], "closure": item["closure"]})
    require(len(expected_qa_mappings) == 9 and mappings["qa_defect_mappings"] == expected_qa_mappings, "nine QA defect join keys/items/closures")
    require(mappings["priorities"]["P0"]["tracking_items"] + mappings["priorities"]["P1"]["tracking_items"] + gate_group["tracking_items"] == [100, 101, 102, 103, 104, 105], "tracking partition exact")
    require("does not claim independent QA signoff" in mappings["policy"] and "Contract mapping freeze never changes" in mappings["closure_rule"], "item mapping non-closure policy")

    not_covered = contract["not_covered"]
    require(not_covered["status"] == "PENDING_NOT_COVERED_DOES_NOT_CLOSE_ON_FREEZE", "not-covered status")
    require(not_covered["freeze_does_not_close_not_covered_or_pending"] is True, "not-covered freeze boundary")
    require(not_covered["independent_qa_signoff"] == {"status": "PENDING_NOT_SIGNED", "independent_qa_required": True, "signed": False, "claimed_product_pass": False}, "independent QA must remain pending/unsigned")
    surface_ids = {x["id"] for x in not_covered["surfaces"]}
    require({"INDEPENDENT_QA_SIGNOFF", "P1", "BL-03", "BL-04", "BL-05", "API37_PRODUCTION_AND_CERTIFICATION", "REAL_DEVICE_WRITE_LOGIN_POSITIVE_VALIDATION", "V2_PRODUCT_AND_CERTIFICATION_ACCEPTANCE"} == surface_ids, "not-covered surfaces")
    require(all("PENDING" in x["status"] or "NOT_COVERED" in x["status"] for x in not_covered["surfaces"]), "not-covered surface falsely closed")
    require(not_covered["pending_cases_remain_pending"] is True and not_covered["release_no_go_until_required_gates"] is True, "pending/NO-GO boundaries")

    governance = contract["governance_boundaries"]
    require(governance["implementation_authorized_by_this_file"] is True and governance["implementation_start_authority"] == "OWNER_ITEM105_APPROVAL_AND_ARCHITECT_RELEASE_CONFIRMATION_2026-12-28" and governance["formal_decision_required_from"] == ["independent QA"], "production implementation start authority")
    require(contract["governance_boundaries"]["frozen"]["real_device_write_authorized"] is False, "write freeze")
    require(contract["governance_boundaries"]["frozen"]["real_device_login_authorized"] is False, "login freeze")
    require(contract["governance_boundaries"]["frozen"]["positive_validation_authorized"] is False, "positive validation freeze")
    require(contract["governance_boundaries"]["frozen"]["certification_authorized"] is False, "certification freeze")
    require(contract["governance_boundaries"]["frozen"]["api37_production_or_certification_authorized"] is False, "API37 boundary")
    require(contract["governance_boundaries"]["frozen"]["product_pass_claimed"] is False, "product PASS must not be claimed")
    require(contract["governance_boundaries"]["frozen"]["production_code_or_official_tests_changed_by_this_commit"] is False and contract["governance_boundaries"]["frozen"]["v1_or_historical_evidence_changed"] is False, "this commit scope freeze")
    require(contract["governance_boundaries"]["document_status"] == "APPROVED_FROZEN_AUTHORITATIVE", "governance document status")
    require("candidate_ready_for_review" not in contract["governance_boundaries"], "stale candidate readiness field")
    require(contract["governance_boundaries"]["architect_semantic_review_complete"] is True, "architect semantic review completion")
    require(contract["governance_boundaries"]["architect_release_confirmation"] == "APPROVED_2026-12-28" and contract["governance_boundaries"]["release_confirmation_status"] == "ARCHITECT_APPROVED_INDEPENDENT_QA_PENDING_NOT_SIGNED", "governance release confirmation")
    require(contract["governance_boundaries"]["authoritative_runtime_replacement"] is False, "no runtime replacement claimed")
    hold = contract["prior_freeze_hold"]
    require(hold["commit"] == "c85afacfb8b8212dfe7d3c0d99036328bb498862" and hold["status"] == "HOLD_SUPERSEDED_BY_CORRECTIVE_FREEZE" and hold["not_valid_as_final_authority_or_production_start"] is True, "c85 HOLD/supersession")
    require(hold["canonical_v1_sha256"] == V1_SHA256 and hold["old_worktree_crlf_auxiliary_sha256"] == V1_WORKTREE_CRLF_AUXILIARY_SHA256, "c85 canonical/auxiliary hash record")

    state_exit = contract["state_exit"]
    require(state_exit == {"PASS": 0, "MANUAL_REQUIRED": 10, "BLOCKED": 20, "FAIL": 30, "NOT_RUN": 40}, "state exit codes")
    require(contract["operations"] == v1["operations"], "v2 operations must preserve the inspected closed CLI/options")
    require(contract["modes"] == v1["modes"], "closed modes")
    public_ops = list(contract["operations"])
    catalog_ops = [*public_ops, "invalid_request"]

    reasons = contract["reason_definitions"]
    require(len(reasons) == 46, f"expected 46 v2 reasons, got {len(reasons)}")
    require(set(reasons) == set(VERIFIED_EXPECTED), "reason set mismatch")
    require("VERIFY_UNAVAILABLE" not in reasons and "INTENT_DISPOSED" not in reasons, "legacy-only reasons must not be emitted")
    require("OBSERVATION_UNAVAILABLE" in reasons and "LOCAL_DISPOSITION_RECORDED" in reasons, "new stable reasons missing")
    for name, spec in reasons.items():
        require(re.fullmatch(r"[A-Z][A-Z0-9_]{1,79}", name), f"invalid reason enum token {name}")
        expected_status, expected_verified = VERIFIED_EXPECTED[name]
        require(spec.get("state") == expected_status, f"reason status mismatch: {name}")
        require(spec.get("exit_code") == state_exit[expected_status], f"reason rc mismatch: {name}")
        require(spec.get("allowed_verified") == [expected_verified], f"reason verified mismatch: {name}")
        require(isinstance(spec.get("message"), str) and spec["message"], f"fixed message missing: {name}")

    axes = contract["catalog_axes"]
    rows = contract["exit_catalog"]
    require(isinstance(rows, list) and len(rows) == 230, f"expected 230 explicit exits, got {len(rows) if isinstance(rows, list) else 'not-list'}")
    require(set(axes) == {"phase", "state", "cancel", "fault", "status", "verified_scope", "pending_effect"}, "axis definitions")
    require(set(axes["status"]) == set(state_exit), "status enum")
    require(len(axes["status"]) == len(set(axes["status"])), "duplicate status enum")
    scopes = set(axes["verified_scope"])
    require(scopes == {"NONE", "HOST_INVENTORY", "DEVICE_BASELINE", "ASSOCIATION_AND_USABLE_IP", "ACCOUNT_PRESENCE_ONLY", "AUTHORIZATION_METADATA", "LOCAL_INTENT_METADATA", "PLAN_ONLY"}, "scope enum")
    pending_effects = set(contract["pending_effects"])
    require(pending_effects == set(axes["pending_effect"]), "pending effect enum mismatch")
    required_row_fields = {"id", "operation", "phase", "state", "cancel", "fault", "reason_code", "status", "exit_code", "verified", "verified_scope", "write_dispatched", "observed_transition", "pending_effect"}
    ids: set[str] = set()
    signatures: set[tuple[object, ...]] = set()
    derived_axes = {key: set() for key in ("phase", "state", "cancel", "fault", "pending_effect")}
    by_op: dict[str, list[dict[str, Any]]] = {op: [] for op in catalog_ops}

    for row in rows:
        require(isinstance(row, dict) and set(row) == required_row_fields, f"row field set: {row.get('id')}")
        rid = row["id"]
        require(isinstance(rid, str) and re.fullmatch(r"[a-z][a-z0-9_.-]{2,127}", rid), f"row id: {rid}")
        require(rid not in ids, f"duplicate row id: {rid}")
        ids.add(rid)
        op = row["operation"]
        require(op in catalog_ops, f"undeclared operation in row: {op}")
        by_op[op].append(row)
        for axis in ("phase", "state", "cancel", "fault"):
            require(isinstance(row[axis], str) and row[axis] in axes[axis], f"illegal {axis} enum in {rid}: {row[axis]}")
            derived_axes[axis].add(row[axis])
        require(row["pending_effect"] in pending_effects, f"illegal pending effect in {rid}")
        derived_axes["pending_effect"].add(row["pending_effect"])
        reason = row["reason_code"]
        require(reason in reasons, f"undeclared reason in {rid}: {reason}")
        status = row["status"]
        require(status in state_exit, f"illegal status in {rid}: {status}")
        require(reasons[reason]["state"] == status, f"reason/status contradiction in {rid}")
        require(type(row["exit_code"]) is int and row["exit_code"] == state_exit[status], f"rc contradiction in {rid}")
        require(row["verified"] is True or row["verified"] is False or row["verified"] is None, f"illegal verified in {rid}")
        require(row["verified"] == VERIFIED_EXPECTED[reason][1], f"verified/status/reason contradiction in {rid}")
        require(row["verified_scope"] in scopes, f"illegal scope in {rid}")
        require(type(row["write_dispatched"]) is bool and type(row["observed_transition"]) is bool, f"non-boolean dispatch fact in {rid}")
        signature = (op, row["phase"], row["state"], row["cancel"], row["fault"])
        require(signature not in signatures, f"duplicate operation/phase/axis combination in {rid}")
        signatures.add(signature)

    for axis in derived_axes:
        require(derived_axes[axis] == set(axes[axis]), f"axis enum {axis} is not exact derived set")
        require(len(axes[axis]) == len(set(axes[axis])), f"duplicate {axis} enum")
    require(all(by_op[op] for op in catalog_ops), "every declared operation needs exits")
    require(not any(row["reason_code"] == "INVALID_REQUEST" for op in public_ops for row in by_op[op]), "INVALID_REQUEST leaked into executable op")
    require(len(by_op["invalid_request"]) == 1 and by_op["invalid_request"][0]["reason_code"] == "INVALID_REQUEST", "global sentinel exit")

    derived_reasons_by_op = {op: {row["reason_code"] for row in by_op[op]} for op in catalog_ops}
    require(set(derived_reasons_by_op["invalid_request"]) == {"INVALID_REQUEST"}, "sentinel reason whitelist")
    require(derived_reasons_by_op["intent.dispose"] == DISPOSE_REASONS, f"dispose whitelist drift: {sorted(derived_reasons_by_op['intent.dispose'])}")
    require(all(not r.startswith("AUTHORIZATION_") and r not in {"DEVICE_UNAUTHORIZED", "OUTCOME_UNKNOWN", "OBSERVATION_UNAVAILABLE", "TRANSPORT_DISCONNECTED", "READ_TIMEOUT", "USER_CANCELLED"} for r in derived_reasons_by_op["intent.dispose"]), "live-auth/transport/cancel reason leaked into pure-local dispose")
    for reason in reasons:
        require(any(reason in allowed for allowed in derived_reasons_by_op.values()), f"unused reason definition: {reason}")
        if reason == "LOCAL_DISPOSITION_RECORDED":
            require([op for op in public_ops if reason in derived_reasons_by_op[op]] == ["intent.dispose"], "local disposition reason reach")
        if reason == "INVALID_REQUEST":
            require(not any(reason in derived_reasons_by_op[op] for op in public_ops), "invalid request executable reach")

    for row in rows:
        rid, reason = row["id"], row["reason_code"]
        wd, tr = row["write_dispatched"], row["observed_transition"]
        if tr:
            require(row["operation"] == "wifi.connect" and wd is True and reason == "WIFI_ASSOCIATION_AND_IP_OBSERVED" and row["verified"] is True and row["status"] == "PASS", f"dual-evidence transition contradiction in {rid}")
            require(row["verified_scope"] == "ASSOCIATION_AND_USABLE_IP", f"transition scope in {rid}")
            require("PRE_NEGATIVE" in row["state"] or "TRUSTED_PRE_NEGATIVE" in row["state"] or "TRUSTED_POST_POSITIVE" in row["state"], f"transition evidence axis in {rid}")
        if wd:
            require(row["operation"] == "wifi.connect" and reason in {"OUTCOME_UNKNOWN", "WIFI_ASSOCIATION_AND_IP_OBSERVED", "PERMISSION_DENIED", "CONNECT_REJECTED", "VERIFICATION_MISMATCH"}, f"uncontracted write in {rid}")
            require(row["pending_effect"] not in {"NONE", "EXISTING_UNCHANGED", "ABORTED_ARCHIVED"}, f"dispatched fact without intent effect in {rid}")
        if reason == "OUTCOME_UNKNOWN":
            require(row["operation"] == "wifi.connect" and wd is True and tr is False and row["verified"] is None and row["status"] == "BLOCKED", f"OUTCOME_UNKNOWN invariants in {rid}")
        if reason == "USER_CANCELLED":
            require(wd is False and tr is False and row["verified"] is None and row["status"] == "NOT_RUN" and row["cancel"].startswith("OBSERVED_BEFORE_POPEN"), f"USER_CANCELLED invariants in {rid}")
        if reason == "LOCAL_DISPOSITION_RECORDED":
            require(row["operation"] == "intent.dispose" and row["status"] == "PASS" and row["exit_code"] == 0 and row["verified"] is None and wd is False and tr is False and row["pending_effect"] == "LOCAL_DISPOSITION_ARCHIVED", f"local disposition invariants in {rid}")
        if reason == "INTERNAL_ERROR":
            require(row["verified"] is None and wd is False and tr is False and row["status"] == "FAIL", f"internal error invariants in {rid}")
        if reason == "PRODUCTION_ADB_UNTRUSTED":
            require(wd is False and tr is False and row["verified"] is False and row["status"] == "BLOCKED", f"trust pin invariants in {rid}")
        if reason == "UNSUPPORTED_OS":
            require(wd is False and tr is False and row["verified"] is None and row["status"] == "BLOCKED" and row["pending_effect"] in {"NONE", "EXISTING_UNCHANGED"}, f"UNSUPPORTED_OS/API37 invariants in {rid}")
        if reason == "AUTHORIZATION_EXPIRED_BEFORE_WRITE":
            require(row["operation"] == "wifi.connect" and wd is False and tr is False and row["verified"] is False and row["status"] == "NOT_RUN", f"pre-write expiration invariants in {rid}")
        if reason == "OBSERVATION_UNAVAILABLE" or reason == "READ_TIMEOUT":
            require(row["verified"] is None and wd is False and tr is False, f"UNKNOWN observation invariants in {rid}")
        if row["status"] == "PASS" and row["verified"] is None:
            require(reason == "LOCAL_DISPOSITION_RECORDED", f"PASS/null contradiction in {rid}")

    reach = contract["reachability_freeze"]
    expected_reach = {
        "USER_CANCELLED": CANCELLABLE, "PRODUCTION_ADB_UNTRUSTED": TRUST_PIN, "UNSUPPORTED_OS": API_RANGE_READS,
        "OBSERVATION_UNAVAILABLE": OBSERVATION_READS, "AUTHORIZATION_EXPIRED": LIVE_AUTH_EXPIRED,
        "AUTHORIZATION_EXPIRED_BEFORE_WRITE": ["wifi.connect"], "DEVICE_UNAUTHORIZED": AUTH_DENIED,
        "OUTCOME_UNKNOWN": ["wifi.connect"], "LOCAL_DISPOSITION_RECORDED": ["intent.dispose"],
        "INTERNAL_ERROR": sorted(public_ops),
    }
    for reason, expected_ops in expected_reach.items():
        actual = sorted(op for op in public_ops if reason in derived_reasons_by_op[op])
        require(actual == expected_ops, f"reachability drift for {reason}: {actual}")
        require(reach[reason]["operations"] == expected_ops, f"declared reachability drift for {reason}")
    require(len(CANCELLABLE) == 9 and len(TRUST_PIN) == 9 and len(API_RANGE_READS) == 7, "independent reachability oracle")

    pending = contract["pending_intent_schema"]
    expected_pending_fields = {"record_type", "schema_version", "contract_id", "canonical_device_key", "operation", "intent_id", "phase", "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope", "original_device"}
    require(pending.get("additionalProperties") is False, "pending schema must be closed")
    require(set(pending.get("properties", {})) == expected_pending_fields, "pending field set drift")
    require(set(pending.get("required", [])) == expected_pending_fields, "pending required field set drift")
    require(pending["properties"]["intent_id"]["pattern"] == UUID4, "pending canonical lowercase UUID4")
    require(pending["properties"]["phase"]["enum"] == ["armed", "dispatched"], "pending phases")
    require(pending["properties"]["schema_version"] == {"const": "2.0"}, "pending schema version")
    require(pending["properties"]["operation"] == {"const": "wifi.connect.open"}, "pending operation")
    require(len(pending.get("allOf", [])) == 5, "pending invariant condition count")
    pending_policy = contract["pending_binding_policy"]
    require(pending_policy["policy_id"] == "OPTION_A_NO_PERSISTENT_TARGET_BINDING" and pending_policy["sole_allowed_branch"] is True, "Option A branch not sole")
    for flag in ("persist_target_ssid", "persist_target_dependent_tag", "persist_new_secret", "cross_target_automatic_archive", "cross_target_automatic_verified"):
        require(pending_policy[flag] is False, f"Option A prohibition failed: {flag}")
    require(pending_policy["same_live_invocation_only"]["persisted"] is False and pending_policy["same_live_invocation_only"]["reusable_after_return_or_restart"] is False, "live-only association")
    require(pending_policy["unresolved_after_restart_unknown_or_other_target"]["verified"] is None and pending_policy["unresolved_after_restart_unknown_or_other_target"]["truth"] == "UNKNOWN", "unresolved pending truth")

    sensitive = {"target_binding_hmac", "binding_key_generation", "binding_hmac", "target_fingerprint", "ssid_digest", "target_digest", "option_b"}
    for label, value in (
        ("contract", contract), ("schema", schema),
        ("contract pending", contract["pending_intent_schema"]),
        ("contract disposition", contract["local_disposition_audit_schema"]),
        ("schema pending", schema["$defs"]["pending_intent"]),
        ("schema disposition", schema["$defs"]["local_disposition_audit"]),
    ):
        for path, key in walk_property_names(value):
            require(key.lower() not in sensitive, f"forbidden persistent target/Option B field {path}.{key}")
            if label.endswith("pending") or label.endswith("disposition"):
                require(key.lower() not in BANNED_TARGET_FIELDS, f"forbidden secret field {path}.{key}")
        serialized = json.dumps(value, ensure_ascii=False)
        require(not re.search(r"(?i)(target_binding_hmac|binding_key_generation|option[_ -]?b|\bhmac\b)", serialized), f"Option B/HMAC branch leaked into {label} JSON")

    local = contract["local_disposition_policy"]
    require(local["requires"][:2] == ["REQUIRED_VALUELESS_CONFIRM_LOCAL_DISPOSITION_SWITCH", "VALID_CANONICAL_LOWERCASE_UUID_V4"], "local confirmation/UUID")
    require(local["forbidden_dependencies"] == ["ADB", "DEVICE_TRANSPORT", "TARGET_READ", "CREDENTIAL_READ", "LIVE_AUTHORIZATION_OK", "TIMEOUT_OR_BACKGROUND_DISPOSAL"], "pure-local dependencies")
    for auth_state in ("OFFLINE", "EXPIRED", "REVOKED"):
        require(auth_state in local["allowed_local_auth_states"], f"local dispose missing state {auth_state}")
    for flag in ("no_authorization_revival", "no_authorization_extension", "no_device_write", "no_credential_or_target_read"):
        require(local[flag] is True, f"local dispose must set {flag}")
    require(local["outcome"] == {"reason_code": "LOCAL_DISPOSITION_RECORDED", "status": "PASS", "exit_code": 0, "verified": None, "verified_scope": "LOCAL_INTENT_METADATA", "write_dispatched": False, "observed_transition": False}, "local disposition outcome")
    commit = local["durable_commit"]
    require(commit["active_slot_after_commit"] == "CLEARED" and commit["history_filename"] == "intent-history/<intent-uuid>.local-disposition-recorded.json", "durable disposition commit")
    require("original write_dispatched" in commit["original_pending"] and "verified is JSON null" in commit["history_audit"], "original facts/outer null")
    require(local["reason_whitelist"] == ["LOCAL_DISPOSITION_RECORDED", "NO_PENDING_INTENT", "DEVICE_LOCKED", "INTERNAL_ERROR"], "local reason whitelist")
    audit = contract["local_disposition_audit_schema"]
    require(audit["additionalProperties"] is False, "audit schema closed")
    ld = audit["properties"]["local_disposition"]["properties"]
    require(ld["verified"] == {"type": "null"} and ld["status"] == {"const": "PASS"} and ld["reason_code"] == {"const": "LOCAL_DISPOSITION_RECORDED"}, "audit outer outcome")
    for counter in ("transport_calls", "device_read_calls", "credential_reads", "write_start_calls"):
        require(ld[counter] == {"const": 0}, f"audit counter {counter}")
    require(audit["properties"]["locally_confirmed"] == {"const": True} and audit["properties"]["confirmation_channel"] == {"const": "REQUIRED_VALUELESS_LOCAL_SWITCH"}, "confirmation audit")

    truth = contract["truth_model"]
    require(list(truth["values"]) == ["POSITIVE", "TRUSTED_NEGATIVE", "UNKNOWN"] and set(truth["verified"]) == {"true", "false", "null"}, "truth/verified enum")
    pre = contract["write_precondition_rules"]
    require([x["id"] for x in pre["safe_paths"]] == ["SAFE_NOOP_TWO_POSITIVE", "SAFE_ELIGIBLE_TWO_NEGATIVE"], "two safe write-precondition paths")
    require(pre["safe_paths"][0]["write_dispatched"] is False and pre["safe_paths"][0]["observed_transition"] is False and pre["safe_paths"][0]["verified"] is True, "safe no-op facts")
    require(pre["safe_paths"][1]["before_popen"]["write_dispatched"] is False and pre["safe_paths"][1]["after_popen_success"]["write_dispatched"] is True, "safe eligibility before/after facts")
    require("same invocation" in pre["observed_transition_true_only"] and "TRUSTED_NEGATIVE" in pre["observed_transition_true_only"] and "TRUSTED_POSITIVE" in pre["observed_transition_true_only"], "dual evidence rule")
    marker = contract["marker_policy"]
    require(marker["after_popen_success"]["default"] == "NO_TEXT_MARKER_EARLY_ARCHIVE" and marker["enabled_unauthenticated_exceptions"] == [], "no post-Popen unauthenticated marker exception")
    require(marker["after_popen_success"]["facts"]["verified"] is None and marker["after_popen_success"]["facts"]["write_dispatched"] is True, "marker facts")
    dispatch = contract["dispatch_policy"]
    require(dispatch["popen_success"]["monotonic"].startswith("write_dispatched changes false to true"), "irreversible dispatch fact")
    require(dispatch["state_commit_and_lock_release"]["separate"] is True, "commit/release separation")
    overlays = contract["outcome_preservation_overlays"]
    require([x["id"] for x in overlays] == ["REVOKE_COMMITTED_AFTER_POPEN_SUCCESS", "LOCK_RELEASE_OR_CLOSEHANDLE_FAILURE_AFTER_COMMIT", "OPTIONAL_RESULT_DIAGNOSTIC_SERIALIZATION_FAILURE"], "revoke/cleanup/serialization overlays")
    require(all("reason_code" in x["preserves"] and x["primary_row_requirement"] for x in overlays), "overlays must preserve primary outcome")

    b3 = contract["b3_authorization_linearization"]
    require(b3["candidate_mechanism"] == "ONE_CANONICAL_DEVICE_LOCK_PLUS_PERSISTED_MONOTONIC_REVOCATION_EPOCH", "B3 mechanism")
    require(all(any(token in item for item in b3["covered_transaction"]) for token in ("authorization RMW", "final authorization", "pending write-ahead arm", "Popen-start decision", "local disposition commit")), "B3 coverage")
    require(b3["epoch"]["persisted"] is True and b3["epoch"]["monotonic"] is True and b3["revocation_outcomes"]["revocation_never_resurrects"] is True, "B3 epoch monotonicity")
    require(all(k in b3["lock_failures"] for k in ("acquire_infrastructure", "ownership_or_fence_loss_before_popen", "CloseHandle_or_release_exception")), "B3 fail-closed failures")

    ssid = contract["ssid_validation"]
    open_v = ssid["validators"]["open_ssid_shell_safe"]
    protected_v = ssid["validators"]["protected_ssid_exact_bytes"]
    require(open_v["regex"] == "^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$" and open_v["byte_length"] == {"min": 1, "max": 32, "encoding": "ASCII subset of UTF-8"}, "open shell-safe validator")
    require("1 through 32" in protected_v["length"] and all(x in protected_v["preserve_exactly"] for x in ("letter case", "leading ordinary U+0020 spaces", "trailing ordinary U+0020 spaces", "internal ordinary U+0020 spaces")), "protected bytes length/preservation")
    require(all(x in protected_v["forbidden_transforms"] for x in ("strip or trim content", "Unicode normalization NFC/NFD/NFKC/NFKD", "casefold or lower/upper case")), "protected no normalization/casefold")
    for token in ("invalid UTF-8", "NUL U+0000", "remaining or embedded CR", "remaining or embedded LF", "empty", "more than 32 UTF-8 bytes"):
        require(token in protected_v["reject"], f"protected validator missing rejection {token}")
    for surface in ("ADB argv", "ADB environment", "stdin-to-ADB", "log or trace", "state", "pending", "history", "evidence", "error or diagnostic"):
        require(surface in protected_v["forbidden_surfaces"], f"protected secret surface {surface}")
    require(ssid["input_framing"]["framing_changes_content"] is False and "CRLF removes both" in ssid["input_framing"]["remove_only"], "input framing")
    expected_assignments = [
        ("wifi.connect", "open_ssid_shell_safe"), ("auth.approve-open", "open_ssid_shell_safe"),
        ("wifi.manual", "protected_ssid_exact_bytes"), ("wifi.status", "protected_ssid_exact_bytes"),
        ("wifi.recover", "protected_ssid_exact_bytes"),
    ]
    require([(x["operation"], x["validator"]) for x in ssid["assignments"]] == expected_assignments, "SSID validator assignment drift")

    paths = contract["identifier_and_path_policy"]
    require(paths["identifiers"]["request_id"]["pattern"] == UUID4 and paths["identifiers"]["pending_intent_id"]["pattern"] == UUID4, "UUID patterns")
    for token in ("absolute path", "drive-qualified or UNC path", "either slash direction", "dot or dotdot segment", "symlink", "junction or other reparse point"):
        require(token in paths["reject"], f"path rejection missing {token}")
    require(all(k in paths["canonical_root"] for k in ("selection", "acl", "allowed_subdirectories", "all_parent_components")), "canonical root policy")

    env_fields = contract["envelope_fields"]
    require(len(env_fields) == 20 and "pending_intent_id" in env_fields and "contract_id" in env_fields, "v2 envelope fields")
    require(contract["observation_contract"]["allowed_keys"] == CANDIDATE_OBSERVATION_TYPES, "observation key types")
    require(contract["data_shapes"]["object"]["properties"] == ["items", "packages", "authorizations", "intents", "dispositions"], "data root")
    require(contract["operation_data"]["intent.dispose"]["dispositions"]["present_on_reason_codes"] == ["LOCAL_DISPOSITION_RECORDED"], "disposition response shape")

    v1_hash_mode = validate_v1_mapping(contract, v1)
    require(signoff["approved_counts"] == {"reason_names": len(contract["reason_definitions"]), "exit_catalog_rows": len(contract["exit_catalog"]), "v1_operation_reason_mappings": len(contract["v1_preservation_and_mapping"]["operation_reason_audit"])}, "architect approved counts drift")
    require(signoff["approved_counts"] == {"reason_names": 46, "exit_catalog_rows": 230, "v1_operation_reason_mappings": 142}, "architect approved counts values")
    validate_schema(contract, schema, v1, rows)
    require(projection_sha == SEMANTIC_PROJECTION_SHA256, "frozen semantic projection changed from signed candidate 6b421756")
    if check_doc:
        expected_doc = render(contract)
        actual_doc = (ROOT / "docs/phase1/contract-v2.md").read_text(encoding="utf-8")
        require(actual_doc == expected_doc, "Markdown drift from authoritative JSON")
        actual_review = (ROOT / "docs/phase1/contract-v2-candidate-review.md").read_text(encoding="utf-8")
        require(actual_review == render_review(contract), "architect freeze report drift from authoritative JSON")
    return {
        "rows": len(rows), "reasons": len(reasons), "operations": len(public_ops),
        "v1_pairs": len(contract["v1_preservation_and_mapping"]["operation_reason_audit"]),
        "status": contract["status"], "independent_qa": contract["not_covered"]["independent_qa_signoff"]["status"],
        "semantic_projection_sha256": SEMANTIC_PROJECTION_SHA256,
        "v1_hash_mode": v1_hash_mode,
    }


CANDIDATE_OBSERVATION_TYPES = {
    "wifi_enabled": ["boolean", "null"], "airplane_mode_on": ["boolean", "null"],
    "proxy_active": ["boolean", "null"], "vpn_active": ["boolean", "null"],
    "portal_suspected": ["boolean", "null"], "associated_target": ["boolean", "null"],
    "has_usable_ip": ["boolean", "null"], "other_network_associated": ["boolean", "null"],
    "stable_samples": ["nonnegative_integer", "null"], "gms_present": ["boolean", "null"],
    "gsf_present": ["boolean", "null"], "vending_present": ["boolean", "null"],
    "google_type_count": ["nonnegative_integer", "null"], "pending_intent_count": ["nonnegative_integer", "null"],
    "saved_network_count_unknown": ["boolean", "null"], "state_commit_failed": ["boolean"],
    "lock_release_failed": ["boolean"], "lock_ownership_lost": ["boolean"],
    "transport_calls": ["nonnegative_integer"], "device_read_calls": ["nonnegative_integer"],
    "write_start_calls": ["nonnegative_integer"], "authorization_check_performed": ["boolean"],
    "local_disposition_confirmed": ["boolean"],
}


def validate_v1_mapping(contract: dict[str, Any], v1: dict[str, Any]) -> str:
    mapping = contract["v1_preservation_and_mapping"]
    require(v1["schema_version"] == "1.0" and v1["contract_id"] == "adbflow-phase1-v1-closed", "v1 identity")
    require(mapping["v1_sha256"] == V1_SHA256 and mapping["v1_hash_basis"] == "CANONICAL_ARCHIVE_LF_BYTES_FROM_IMMUTABLE_GIT_BLOB" and mapping["v1_canonical_byte_length"] == 46858, "frozen canonical LF v1 SHA/basis mismatch")
    require(mapping["worktree_crlf_auxiliary_sha256"] == V1_WORKTREE_CRLF_AUXILIARY_SHA256 and mapping["v1_worktree_auxiliary_basis"] == "WINDOWS_WORKTREE_CRLF_CHECKOUT_OBSERVATION_NOT_GATE_EVIDENCE", "worktree CRLF auxiliary hash metadata")
    historical = contract["governance_boundaries"]["historical_v1"]
    require(historical["sha256"] == V1_SHA256 and historical["hash_basis"] == "CANONICAL_ARCHIVE_LF_BYTES_FROM_IMMUTABLE_GIT_BLOB" and historical["canonical_byte_length"] == 46858 and historical["worktree_crlf_auxiliary_sha256"] == V1_WORKTREE_CRLF_AUXILIARY_SHA256, "governance canonical v1 hash metadata")
    raw = (ROOT / "src/adbflow/contract_v1.json").read_bytes()
    raw_hash = hashlib.sha256(raw).hexdigest()
    if raw_hash == V1_SHA256:
        hash_mode = "CANONICAL_ARCHIVE_RAW_LF_GATE"
    elif raw_hash == V1_WORKTREE_CRLF_AUXILIARY_SHA256:
        normalized = raw.replace(b"\r\n", b"\n")
        require(hashlib.sha256(normalized).hexdigest() == V1_SHA256 and len(normalized) == 46858, "worktree CRLF auxiliary content does not normalize to canonical v1")
        hash_mode = "WINDOWS_WORKTREE_CRLF_AUXILIARY_NOT_GATE_EVIDENCE"
    else:
        raise ContractError("contract_v1.json raw bytes are neither canonical LF nor the recorded Windows CRLF auxiliary checkout")
    require(mapping["v1_bytes_preserved"] is True and mapping["v1_pass_inherited"] is False and mapping["historical_evidence_reclassified_as_v2_pass"] is False, "v1 preservation flags")
    old_map = mapping["reason_mapping"]
    require(set(old_map) == set(v1["reasons"]) and len(old_map) == 46, "v1 reason mapping must include every old reason")
    for old, spec in old_map.items():
        require(spec["v1_status"] == v1["reasons"][old]["state"], f"v1 mapping status {old}")
        require(spec["v2_reason_code"] in contract["reason_definitions"], f"v1 mapping target {old}")
        new = contract["reason_definitions"][spec["v2_reason_code"]]
        require(spec["v2_status"] == new["state"] and spec["v2_verified"] == new["allowed_verified"][0], f"v1 mapping v2 facts {old}")
    require(old_map["VERIFY_UNAVAILABLE"]["v2_reason_code"] == "OBSERVATION_UNAVAILABLE" and old_map["VERIFY_UNAVAILABLE"]["v2_verified"] is None, "VERIFY mapping")
    require(old_map["INTENT_DISPOSED"]["v2_reason_code"] == "LOCAL_DISPOSITION_RECORDED" and old_map["INTENT_DISPOSED"]["v2_verified"] is None, "dispose mapping")
    require(old_map["INTENT_VERIFIED_SATISFIED"]["mapping_kind"] == "NARROWED_REACH", "recovery mapping narrowed")

    audit = mapping["operation_reason_audit"]
    expected_pairs = {(op, reason) for op, allowed in v1["operations_reasons"].items() for reason in allowed}
    actual_pairs = {(x["v1_operation"], x["v1_reason_code"]) for x in audit}
    require(len(audit) == len(expected_pairs) == 142 and actual_pairs == expected_pairs, "v1 operation/reason audit coverage")
    derived = {op: set() for op in contract["operations"]}
    for row in contract["exit_catalog"]:
        if row["operation"] in derived:
            derived[row["operation"]].add(row["reason_code"])
    not_carried: list[tuple[str, str]] = []
    for item in audit:
        old_op, old_reason = item["v1_operation"], item["v1_reason_code"]
        disposition = item["disposition"]
        require(disposition in {"CARRIED_OR_NARROWED_TO_V2_ROWS", "REPLACED_BY_V2_ROW", "NOT_CARRIED_NO_REACHABLE_V2_PATH"}, f"audit disposition {old_op}/{old_reason}")
        if disposition.startswith("NOT"):
            require(item["v2_reason_codes"] == [], f"not-carried v2 reasons {old_op}/{old_reason}")
            not_carried.append((old_op, old_reason))
        else:
            require(len(item["v2_reason_codes"]) == 1 and item["v2_reason_codes"][0] in derived[old_op], f"carried reason not in v2 rows {old_op}/{old_reason}")
    require(not_carried == [("check", "PENDING_INTENT"), ("google.guide", "PENDING_INTENT"), ("intent.dispose", "DEVICE_UNAUTHORIZED")], f"not-carried audit drift: {not_carried}")
    return hash_mode


def validate_schema(contract: dict[str, Any], schema: dict[str, Any], v1: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    require(schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema", "schema draft")
    require("APPROVED_FROZEN_AUTHORITATIVE" in schema.get("description", "") and "architect approved release confirmation" in schema.get("description", "") and "PENDING_NOT_SIGNED" in schema.get("description", ""), "schema authoritative release/QA description")
    require("x-candidate-validation" not in schema and "architect-approved frozen v2 contract and release-confirmed corrected freeze commit" in schema.get("x-authority", ""), "schema authority metadata")
    frozen_meta = schema.get("x-frozen-authority", {})
    require(frozen_meta.get("contract_status") == "APPROVED_FROZEN_AUTHORITATIVE" and frozen_meta.get("architect_signoff_date") == "2026-12-28", "schema signoff metadata")
    require(frozen_meta.get("architect_release_confirmation") == "APPROVED_2026-12-28" and frozen_meta.get("independent_qa_signoff") == "PENDING_NOT_SIGNED", "schema release-confirmed but QA-pending metadata")
    require(frozen_meta.get("freeze_commit_release_confirmation") == "ARCHITECT_SEMANTIC_AND_RELEASE_CONFIRMATION_APPROVED_2026-12-28" and frozen_meta.get("production_implementation_start") == "AUTHORIZED_BY_OWNER_AND_ARCHITECT_RELEASE_CONFIRMATION", "schema freeze/implementation metadata")
    require(frozen_meta.get("canonical_v1_lf_sha256") == V1_SHA256, "schema canonical v1 LF hash")
    require(schema.get("additionalProperties") is False, "envelope schema closed")
    require(set(schema["properties"]) == set(contract["envelope_fields"]), "schema/envelope property drift")
    require(set(schema["required"]) == set(contract["envelope_fields"]) and len(schema["required"]) == len(set(schema["required"])), "schema required field drift")
    props = schema["properties"]
    require(props["contract_id"] == {"const": contract["contract_id"]} and props["schema_version"] == {"const": contract["schema_version"]}, "schema contract constants")
    require(props["reason_code"] == {"enum": list(contract["reason_definitions"])}, "schema reason enum drift")
    require(set(props["operation"]["enum"]) == {*contract["operations"], "invalid_request"}, "schema operation enum drift")
    require(props["verified_scope"]["enum"] == contract["catalog_axes"]["verified_scope"], "schema scope enum drift")
    require(props["request_id"]["pattern"] == UUID4 and props["pending_intent_id"]["anyOf"][1]["pattern"] == UUID4, "schema UUID pattern")
    require(schema["$defs"]["pending_intent"]["properties"] == contract["pending_intent_schema"]["properties"], "schema pending property drift")
    require(schema["$defs"]["pending_intent"]["required"] == contract["pending_intent_schema"]["required"], "schema pending required drift")
    require(schema["$defs"]["local_disposition_audit"] == contract["local_disposition_audit_schema"], "schema audit drift")
    obs = schema["$defs"]["observation_record"]
    require(obs["allOf"][0]["if"]["properties"]["truth"] == {"const": "UNKNOWN"} and obs["allOf"][0]["then"]["properties"]["verified"] == {"const": None}, "UNKNOWN schema must force null")
    require(not any(name in obs["properties"] for name in BANNED_TARGET_FIELDS), "observation leaks target field")

    reason_constraints: dict[str, tuple[str, object]] = {}
    op_constraints: dict[str, set[str]] = {}
    for condition in schema["allOf"]:
        if "then" not in condition:
            continue
        if_data = condition["if"].get("properties", {})
        then_props = condition["then"].get("properties", {})
        if "reason_code" in if_data and isinstance(if_data["reason_code"], dict) and "const" in if_data["reason_code"] and "state" in then_props and "verified" in then_props:
            reason_constraints[if_data["reason_code"]["const"]] = (then_props["state"]["const"], then_props["verified"]["const"])
        if "operation" in if_data and isinstance(if_data["operation"], dict) and "const" in if_data["operation"] and "reason_code" in then_props:
            op_constraints[if_data["operation"]["const"]] = set(then_props["reason_code"]["enum"])
    require(set(reason_constraints) == set(contract["reason_definitions"]), "schema reason/state/verified constraints incomplete")
    for reason, spec in contract["reason_definitions"].items():
        require(reason_constraints[reason] == (spec["state"], spec["allowed_verified"][0]), f"schema reason/state/verified contradiction: {reason}")
    derived = {op: set() for op in contract["operations"]}
    for row in rows:
        if row["operation"] in derived:
            derived[row["operation"]].add(row["reason_code"])
    require(op_constraints == derived, "schema operation/reason whitelist drift")
    require(any("observed_transition" in x.get("if", {}).get("properties", {}) and x["then"]["properties"].get("write_dispatched") == {"const": True} for x in schema["allOf"]), "schema observed transition requires dispatch")


def self_test(contract: dict[str, Any], schema: dict[str, Any], v1: dict[str, Any]) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []

    def record(name: str, expected: str, observed: str) -> None:
        results.append({"name": name, "expected": expected, "observed": observed, "passed": expected in observed})

    def syntax_injection(name: str, fixture: str, expected: str) -> None:
        try:
            strict_json(fixture, name)
        except ContractError as exc:
            record(name, expected, str(exc))
        else:
            record(name, expected, "NO_EXCEPTION")

    syntax_injection("duplicate JSON key rejected by syntax parser", '{"reason":1,"reason":2}', "duplicate JSON object key: reason")
    syntax_injection("duplicate reason key rejected", '{"reason_definitions":{"INVENTORY_OBSERVED":{},"INVENTORY_OBSERVED":{}}}', "duplicate JSON object key: INVENTORY_OBSERVED")

    def run(name: str, expected: str, mutate: Callable[[dict[str, Any], dict[str, Any]], None]) -> None:
        c, s = copy.deepcopy(contract), copy.deepcopy(schema)
        mutate(c, s)
        try:
            validate_catalog(c, s, v1, check_doc=False)
        except ContractError as exc:
            record(name, expected, str(exc))
        else:
            record(name, expected, "NO_EXCEPTION")

    run("illegal row status enum rejected", "illegal status in global.closed_cli_rejection", lambda c, s: c["exit_catalog"][0].__setitem__("status", "SUCCESS"))
    run("illegal verified/status contradiction rejected", "verified/status/reason contradiction in inventory.unavailable", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "OBSERVATION_UNAVAILABLE").__setitem__("verified", False))
    run("undeclared operation rejected", "undeclared operation in row: phantom.operation", lambda c, s: c["exit_catalog"][0].__setitem__("operation", "phantom.operation"))
    run("undeclared phase enum rejected", "illegal phase enum in global.closed_cli_rejection: phantom_phase", lambda c, s: c["exit_catalog"][0].__setitem__("phase", "phantom_phase"))
    run("Option B persistent field rejected", "pending field set drift", lambda c, s: c["pending_intent_schema"]["properties"].__setitem__("target_binding_hmac", {"type": "string"}))
    run("schema target digest field rejected", "forbidden persistent target/Option B field $root.$defs.pending_intent.properties.ssid_digest", lambda c, s: s["$defs"]["pending_intent"]["properties"].__setitem__("ssid_digest", {"type": "string"}))
    run("UNKNOWN observation schema contradiction rejected", "UNKNOWN schema must force null", lambda c, s: s["$defs"]["observation_record"]["allOf"][0]["then"]["properties"].__setitem__("verified", {"type": "boolean"}))
    run("protected SSID rule weakening rejected", "protected bytes length/preservation", lambda c, s: c["ssid_validation"]["validators"]["protected_ssid_exact_bytes"]["preserve_exactly"].remove("leading ordinary U+0020 spaces"))
    run("Open/Protected validator conflation rejected", "SSID validator assignment drift", lambda c, s: c["ssid_validation"]["assignments"][2].__setitem__("validator", "open_ssid_shell_safe"))
    run("missing trust-pin whitelist row rejected", "reachability drift for PRODUCTION_ADB_UNTRUSTED", lambda c, s: next(r for r in c["exit_catalog"] if r["id"] == "inventory.trust_failure").__setitem__("reason_code", "TRANSPORT_DISCONNECTED"))
    run("USER_CANCELLED verified=true rejected", "verified/status/reason contradiction in inventory.cancelled", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "USER_CANCELLED").__setitem__("verified", True))
    run("API37 write=true rejected", "uncontracted write in check.unsupported", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "UNSUPPORTED_OS").__setitem__("write_dispatched", True))
    run("dispose live-auth reason rejected", "pure-local dependencies", lambda c, s: c["local_disposition_policy"]["forbidden_dependencies"].append("LIVE_AUTHORIZATION_OK"))
    run("LOCAL_DISPOSITION verified=true rejected", "local disposition outcome", lambda c, s: c["local_disposition_policy"]["outcome"].__setitem__("verified", True))
    run("OUTCOME_UNKNOWN with dispatch=false rejected", "OUTCOME_UNKNOWN invariants in wifi.connect.fact_commit_failed", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "OUTCOME_UNKNOWN").__setitem__("write_dispatched", False))
    run("transition without matching proof/dispatch rejected", "dual-evidence transition contradiction in wifi.connect.post_rejected", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "CONNECT_REJECTED").__setitem__("observed_transition", True))
    run("v1 old exit silently deleted rejected", "v1 operation/reason audit coverage", lambda c, s: c["v1_preservation_and_mapping"]["operation_reason_audit"].pop())
    run("schema reason mapping drift rejected", "schema reason enum drift", lambda c, s: s["properties"]["reason_code"]["enum"].remove("OBSERVATION_UNAVAILABLE"))
    run("pending schema opened to extra fields rejected", "pending schema must be closed", lambda c, s: c["pending_intent_schema"].__setitem__("additionalProperties", True))
    run("B3 disposal scope omitted rejected", "B3 coverage", lambda c, s: c["b3_authorization_linearization"]["covered_transaction"].pop())
    run("cross-target Option A flag changed rejected", "Option A prohibition failed: cross_target_automatic_archive", lambda c, s: c["pending_binding_policy"].__setitem__("cross_target_automatic_archive", True))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="inject corrupt contract/schema fixtures after normal validation")
    args = parser.parse_args()
    contract = strict_json((ROOT / "src/adbflow/contract_v2.json").read_text(encoding="utf-8"), "contract_v2.json")
    schema = strict_json((ROOT / "src/adbflow/contract_v2.schema.json").read_text(encoding="utf-8"), "contract_v2.schema.json")
    v1 = strict_json((ROOT / "src/adbflow/contract_v1.json").read_text(encoding="utf-8"), "contract_v1.json")
    require(isinstance(contract, dict) and isinstance(schema, dict) and isinstance(v1, dict), "top-level JSON types")
    summary = validate_catalog(contract, schema, v1, check_doc=True)
    print("VALIDATION_OK " + json.dumps(summary, sort_keys=True))
    print(f"V1_CANONICAL_AUTHORITY_SHA256 {V1_SHA256}")
    if summary["v1_hash_mode"] == "CANONICAL_ARCHIVE_RAW_LF_GATE":
        print(f"V1_CANONICAL_RAW_LF_GATE_OK {V1_SHA256}")
    else:
        print(f"V1_WORKTREE_CRLF_AUXILIARY_OBSERVED {V1_WORKTREE_CRLF_AUXILIARY_SHA256} (auxiliary only; not canonical raw gate evidence)")
    print("MARKDOWN_REPRODUCIBLE_OK docs/phase1/contract-v2.md")
    if args.self_test:
        print(f"SELF_TEST_BASELINE_OK 23 injections enabled; v1_hash_mode={summary['v1_hash_mode']}")
        tests = self_test(contract, schema, v1)
        failed = [item for item in tests if not item["passed"]]
        for item in tests:
            print(f"SELF_TEST {'PASS' if item['passed'] else 'FAIL'} {item['name']} | expected={item['expected']} | observed={item['observed']}")
        if failed:
            print(f"SELF_TESTS_FAILED {len(failed)}/{len(tests)}")
            return 1
        print(f"SELF_TESTS_OK {len(tests)}/{len(tests)}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    raise SystemExit(main())
