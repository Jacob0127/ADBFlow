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

RESULTS = ROOT / "tests/r3_akey011/vector-run-results-v0.4.5.json"
VECTORS = ROOT / "tests/r3_akey011/vectors-v0.4.5.json"

MANDATORY_FAMILIES = ("LINEAGE", "JOURNAL", "RETIREMENT", "RECOVERY", "DECISION", "PROOF",
                       "MANIFEST", "RECEIPT", "MIGRATION", "TRUST_CONSUMPTION", "STATE_USE")

AUDIT_RAW_CONSUMERS = {
    "artifact_pins": "PINS",
    "owner_trusted_backup_creation_receipt": "RECEIPT",
    "owner_trusted_backup_manifest": "MANIFEST",
    "pre_r1_key_upgrade_proof": "PROOF",
    "protected_pre_r1_key_upgrade_journal": "JOURNAL",
    "migration_backup_evidence": "MIGRATION",
    "owner_trusted_backup_retirement_record": "RETIREMENT",
    "owner_trusted_backup_recovery_record": "RECOVERY",
    "owner_backup_recovery_nonce_ledger_entry": "RECOVERY",
}

CLOSED_FORBIDDEN_KEYS = (
    "unexpected_extra_field", "authorization_evidence_byte_length", "authorization_evidence_sha256",
    "durable_copies", "automatic_recovery", "old_proof_reconstruction", "consumption_release_on_recovery",
)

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
    # H-01: every record type that consumes a custody-audit raw must have an
    # executable noncanonical-indented REJECT vector that actually called the
    # validator and oracle canonical-raw helpers. Direct parse_json(audit_raw)
    # calls are forbidden so a future consumer cannot silently bypass them.
    audit_matrix: dict[str, dict[str, object]] = {}
    for kind, family in AUDIT_RAW_CONSUMERS.items():
        hits = [row for row in rows
                if row.get("record_type") == kind
                and row.get("expected") == "REJECT"
                and row.get("expected_reason_or_error") == "AUDIT_RAW_NOT_CANONICAL_V1"
                and row.get("validator_failure_code") == "AUDIT_RAW_NOT_CANONICAL_V1"
                and row.get("oracle_ok") is False and row.get("pass")]
        helper_rows = [row for row in hits
                       if "validator.parse_canonical_audit_raw" in row["rule_calls"]
                       and "oracle.parse_canonical_audit_raw" in row["rule_calls"]
                       and "validator.previous_raw_canonical" in row["rule_calls"]
                       and "oracle.previous_raw_canonical" in row["rule_calls"]]
        audit_matrix[kind] = {
            "family": family,
            "vector_ids": [row["id"] for row in helper_rows],
            "validator_rule_symbol": "validator.parse_canonical_audit_raw",
            "oracle_rule_symbol": "oracle.parse_canonical_audit_raw",
            "exact_canonical_helper_called_by_both": bool(helper_rows),
        }
        if not helper_rows:
            errors.append(f"custody-audit canonical raw coverage missing: {kind}")
    validator_source = (ROOT / "src/adbflow/r3_akey011/validator.py").read_text(encoding="utf-8")
    oracle_source = (ROOT / "src/adbflow/r3_akey011/oracle.py").read_text(encoding="utf-8")
    direct_parse_count = validator_source.count("parse_json(audit_raw)") + oracle_source.count("parse_json(audit_raw)")
    if direct_parse_count:
        errors.append("direct parse_json(audit_raw) bypass found in validator/oracle")
    # QA-V044-HOLD-01: all 25 record types must reject seven generic root
    # mutations through the independent oracle closed gate, and representative
    # nested objects must enforce the same recursive gate.
    closed_rows = [row for row in rows if row["family"] == "CLOSED_SCHEMA" and row["pass"]]
    closed_matrix = {}
    top_case_count = 0
    for kind in cli_types:
        cases = {}
        for forbidden in CLOSED_FORBIDDEN_KEYS:
            matches = []
            for result_row in closed_rows:
                if result_row.get("record_type") != kind:
                    continue
                vector = vector_by_id[result_row["id"]]
                mutations = vector.get("exact_mutation", [])
                if (len(mutations) == 1 and mutations[0].get("op") == "set"
                        and mutations[0].get("path") == [forbidden]
                        and result_row.get("validator_failure_code") == "SCHEMA_INVALID"
                        and result_row.get("oracle_ok") is False
                        and "oracle.oracle_closed_gate_v045" in result_row["rule_calls"]):
                    matches.append(result_row["id"])
            cases[forbidden] = matches
            if matches:
                top_case_count += 1
            else:
                errors.append(f"generic closed/forbidden gate missing: {kind}:{forbidden}")
        closed_matrix[kind] = cases
    nested_rows = []
    for result_row in closed_rows:
        vector = vector_by_id[result_row["id"]]
        mutations = vector.get("exact_mutation", [])
        if len(mutations) == 1 and mutations[0].get("op") == "set" and len(mutations[0].get("path", [])) > 1:
            nested_rows.append(result_row["id"])
    if len(nested_rows) < 10:
        errors.append("nested closed-object negative coverage is fewer than 10")
    oracle_source_gate = oracle_source.count("if not oracle_closed_gate_v045(record_type, record):")
    closed_source = (ROOT / "src/adbflow/r3_akey011/oracle_closed_v045.py").read_text(encoding="utf-8")
    independent_source = ("import validator" not in closed_source and "from .validator" not in closed_source
                          and "import schema" not in closed_source and "from .schema" not in closed_source)
    if oracle_source_gate != 1 or not independent_source:
        errors.append("oracle closed gate integration or independence check failed")
    out = {"scope": "TEST_ONLY_RECORD_TYPE_FAMILY_AND_RULE_CALL_COVERAGE",
           "supported_record_types": len(cli_types), "matrix": matrix,
           "matrix_complete": sum(x["complete"] for x in matrix.values()),
           "mandatory_families": families, "all_mandatory_families_accept_and_reject": not any(
               f"mandatory family" in error for error in errors),
           "assertions_executed": assertion_total, "rule_symbols_invoked": len(recomputed_symbols),
           "audit_raw_canonicality": {"consumers": audit_matrix, "consumer_count": len(audit_matrix),
                                      "all_consumers_have_indented_reject_and_both_helpers": all(
                                          row["exact_canonical_helper_called_by_both"] for row in audit_matrix.values()),
                                      "direct_parse_json_audit_raw_count": direct_parse_count},
           "closed_schema_gate": {"record_types": len(closed_matrix), "forbidden_keys_per_type": len(CLOSED_FORBIDDEN_KEYS),
                                  "top_level_cases": top_case_count, "nested_cases": len(nested_rows),
                                  "total_cases": len(closed_rows), "nested_vector_ids": nested_rows,
                                  "matrix": closed_matrix, "oracle_rule_symbol": "oracle.oracle_closed_gate_v045",
                                  "oracle_gate_integration_count": oracle_source_gate,
                                  "oracle_gate_source_independent": independent_source,
                                  "all_types_all_forbidden_rejected": top_case_count == len(cli_types) * len(CLOSED_FORBIDDEN_KEYS)},
           "errors": errors, "rc": 0 if not errors else 1}
    print(json.dumps(out, sort_keys=True))
    return out["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
