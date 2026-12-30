#!/usr/bin/env python3
"""Fail closed on record-type, mandatory-family, assertion, and rule-call coverage."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from adbflow.r3_akey011.schema import load_bundle
from adbflow.r3_akey011.validator import SUPPORTED_RECORD_TYPES

RESULTS = ROOT / "tests/r3_akey011/vector-run-results-v0.4.3.json"
VECTORS = ROOT / "tests/r3_akey011/vectors-v0.4.3.json"

MANDATORY_FAMILIES = ("LINEAGE", "JOURNAL", "RETIREMENT", "RECOVERY", "DECISION", "PROOF",
                       "MANIFEST", "RECEIPT", "MIGRATION", "TRUST_CONSUMPTION", "STATE_USE")

BRANCHES = {
    "owner_trusted_backup_registry": ("validator.validate_registry", "oracle.oracle_registry_v043"),
    "owner_trusted_backup_manifest": ("validator.validate_manifest_v043", "oracle.oracle_manifest_v043"),
    "owner_trusted_backup_logical_payload": ("validator.validate_logical_payload", "oracle.oracle_logical_v043"),
    "owner_trusted_backup_wrapped_payload": ("validator.validate_wrapped_payload", "oracle.oracle_wrapped_v043"),
    "owner_trusted_backup_creation_receipt": ("validator.validate_creation_receipt_v043", "oracle.oracle_receipt_v043"),
    "artifact_copy_pin": ("validator.validate_artifact_copy_pin_v043", "oracle.oracle_copy_pin_v043"),
    "artifact_pins": ("validator.validate_artifact_pins", "oracle.oracle_artifact_pins_v043"),
    "durability_observation": ("validator.validate_durability_observation_v043", "oracle.oracle_durability_v043"),
    "owner_backup_key_custody_evidence": ("validator.validate_custody_evidence_v043", "oracle.oracle_custody_v043"),
    "owner_trusted_backup_compiled_pin": ("validator.validate_compiled_pin_v043", "oracle.oracle_compiled_pin_v043"),
    "owner_backup_build_input_manifest": ("validator.validate_build_input_manifest_v043", "oracle.oracle_build_input_v043"),
    "owner_trusted_backup_custody_audit_entry": ("validator.validate_audit", "oracle.oracle_audit_v043"),
    "owner_pre_r1_authorization_decision": ("validator.validate_authorization_v043", "oracle.oracle_decision_v043"),
    "owner_authorization_nonce_ledger_entry": ("validator.validate_nonce_ledger_v043", "oracle.oracle_nonce_v043"),
    "authorization_decision_use_record": ("validator.validate_state_use_v043", "oracle.oracle_state_use_v043"),
    "local_operator_authorization_evidence": ("validator.validate_local_auth_evidence_v043", "oracle.oracle_local_auth_v043"),
    "pre_r1_key_upgrade_proof": ("validator.validate_proof_v043", "oracle.oracle_proof_v043"),
    "trust_consumption_record": ("validator.validate_trust_consumption_v043", "oracle.oracle_trust_consumption_v043"),
    "protected_pre_r1_key_upgrade_journal": ("validator.validate_journal_v043", "oracle.oracle_journal_v043"),
    "migration_backup_evidence": ("validator.validate_migration_evidence_v043", "oracle.oracle_migration_v043"),
    "owner_backup_lineage_entry": ("validator.validate_lineage_entry_v043", "oracle.oracle_lineage_v043"),
    "owner_trusted_backup_retirement_record": ("validator.validate_retirement_v043", "oracle.oracle_retirement_v043"),
    "owner_trusted_backup_recovery_record": ("validator.validate_recovery_record_v043", "oracle.oracle_recovery_record_v043"),
    "owner_backup_recovery_nonce_ledger_entry": ("validator.validate_recovery_claim_v043", "oracle.oracle_recovery_claim_v043"),
    "protected_result": ("validator.validate_protected_result", "oracle.oracle_protected_result_v043"),
}

def main() -> int:
    errors: list[str] = []
    data = json.loads(VECTORS.read_text(encoding="utf-8"))
    result = json.loads(RESULTS.read_text(encoding="utf-8"))
    bundle = load_bundle()
    cli_types = tuple(ref["$ref"].split("/")[-1] for ref in bundle["oneOf"])
    if cli_types != SUPPORTED_RECORD_TYPES:
        errors.append("CLI supported type tuple differs from schema oneOf")
    if set(BRANCHES) != set(cli_types):
        errors.append("coverage branch table differs from CLI supported types")
    if result.get("rc") != 0 or result.get("passed") != result.get("total") or result.get("total") != len(data["vectors"]):
        errors.append("vector results are incomplete or failing")
    if not result.get("self_test", {}).get("ok"):
        errors.append("vector self-test did not detect all tamper classes")
    rows = result.get("results", [])
    vector_by_id = {row["id"]: row for row in data["vectors"]}
    matrix: dict[str, dict[str, object]] = {}
    for kind in cli_types:
        hits = [row for row in rows if row.get("record_type") == kind]
        v_branch, o_branch = BRANCHES[kind]
        accepts = [row["id"] for row in hits if row["expected"] == "ACCEPT" and row["pass"]]
        rejects = [row["id"] for row in hits if row["expected"] == "REJECT" and row["pass"]]
        v_ids = [row["id"] for row in hits if v_branch in row["rule_calls"]]
        o_ids = [row["id"] for row in hits if o_branch in row["rule_calls"]]
        matrix[kind] = {"validator_branch": v_branch, "validator_branch_vector_ids": v_ids,
                        "oracle_branch": o_branch, "oracle_branch_vector_ids": o_ids,
                        "accept_vector_ids": accepts, "reject_vector_ids": rejects,
                        "complete": bool(accepts and rejects and v_ids and o_ids)}
        if not matrix[kind]["complete"]:
            errors.append(f"matrix incomplete: {kind}")
    family_counts = result.get("family_counts", {})
    families = {}
    for family in MANDATORY_FAMILIES:
        hits = [row for row in rows if row["family"] == family]
        accepts = sum(row["expected"] == "ACCEPT" for row in hits)
        rejects = sum(row["expected"] == "REJECT" for row in hits)
        families[family] = {"total": len(hits), "accept": accepts, "reject": rejects}
        if not accepts or not rejects:
            errors.append(f"mandatory family lacks ACCEPT or REJECT: {family}")
        if family_counts.get(family) != len(hits):
            errors.append(f"family count mismatch: {family}")
    # Every declared assertion is represented and passed in the report.
    assertion_total = 0
    recomputed_symbols: dict[str, list[str]] = {}
    for row in rows:
        assertion_total += len(row["assertions"])
        if not all(a["pass"] for a in row["assertions"]):
            errors.append(f"failed declared assertion: {row['id']}")
        for symbol in row["rule_calls"]:
            recomputed_symbols.setdefault(symbol, []).append(row["id"])
    if assertion_total != result.get("assertions"):
        errors.append("assertion count mismatch")
    if recomputed_symbols != result.get("rule_symbol_to_vector_ids"):
        errors.append("rule-symbol-to-vector index mismatch")
    for row in rows:
        if row["id"] not in vector_by_id:
            errors.append(f"result has unknown vector id: {row['id']}")
    out = {"scope": "TEST_ONLY_RECORD_TYPE_FAMILY_AND_RULE_CALL_COVERAGE",
           "supported_record_types": len(cli_types), "matrix": matrix,
           "matrix_complete": sum(x["complete"] for x in matrix.values()),
           "mandatory_families": families, "all_mandatory_families_accept_and_reject": not any(
               f"mandatory family" in error for error in errors),
           "assertions_executed": assertion_total, "rule_symbols_invoked": len(recomputed_symbols),
           "errors": errors, "rc": 0 if not errors else 1}
    print(json.dumps(out, sort_keys=True))
    return out["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
