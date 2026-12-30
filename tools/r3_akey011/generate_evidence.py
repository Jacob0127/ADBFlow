#!/usr/bin/env python3
"""Generate machine crosswalks from frozen 6dea and the exact v0.4 input matrix."""
from __future__ import annotations
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/phase1/r3-akey011"
BASE = "6dea75f225b86252130b02be914828727a85187a"
TREE = "51632f327fa57d524b8c77ea8644e310954906c1"

def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")

matrix = json.loads((DOCS / "inputs/v04-matrix.json").read_text(encoding="utf-8"))
resolutions = matrix["resolutions"]
assert len(resolutions) == 45
frozen_raw = subprocess.check_output(["git", "show", f"{BASE}:src/adbflow/contract_v2.json"], cwd=ROOT)
frozen = json.loads(frozen_raw)
evidence_required = frozen["migration_backup_evidence_schema"]["required"]
phase_enum = frozen["legacy_migration_journal_schema"]["properties"]["phase"]["enum"]
rollback_enum = frozen["legacy_migration_journal_schema"]["properties"]["rollback_step"]["enum"]
raw_roles = frozen["raw_output_pin_schema"]["properties"]["output_role"]["enum"]
six_roles = ["LEGACY_ACTIVE_SLOT", "MIGRATED_PENDING", "R1_LOCATOR", "PAIR_GENERATION_MANIFEST",
             "PAIR_COMMIT_POINTER", "DEVICE_REF_CURRENT_POINTER"]
assert len(evidence_required) == 32 and len(phase_enum) == 13 and len(rollback_enum) == 11 and len(raw_roles) == 24

clause_map = {
    "R3-TB-001": (["T_UUID", "T_HEX64", "T_TIME", "T_SID"], ["canonical.VALID_PRIMITIVE", "validator.validate_primitive_fields"], ["VEC-P-001..003", "VEC-P-009..012"], "C/§2"),
    "R3-TB-002": (["T_TIME", "creation_receipt", "manifest"], ["validator.validate_record.time_order"], ["VEC-P-009..012", "VEC-X-006"], "C/§3.2"),
    "R3-TB-003": (["owner_trusted_backup_manifest"], ["validator.validate_record", "validator.validate_copy_pins"], ["VEC-W-001..012"], "C/§5"),
    "R3-TB-004": (["logical_payload_pre_r1", "logical_payload_legacy", "owner_trusted_backup_wrapped_payload"], ["validator.validate_wrapped_payload", "canonical.strict_b64url_decode"], ["VEC-W-001..012", "VEC-D-001..008"], "C/§6"),
    "R3-TB-005": (["owner_trusted_backup_registry", "registry_entry_*", "owner_backup_key_custody_evidence"], ["validator.validate_registry"], ["VEC-R-001..012", "VEC-R-001..012"], "C/§7"),
    "R3-TB-006": (["owner_trusted_backup_compiled_pin", "owner_backup_build_input_manifest"], ["validator.validate_record", "oracle.allowed_purposes_ok"], ["VEC-P-004..008", "VEC-W-009..012"], "C/§8"),
    "R3-TB-007": (["artifact_copy_pin", "artifact_pins", "owner_trusted_backup_creation_receipt", "durability_observation"], ["validator.validate_artifact_pins", "validator.validate_copy_pins"], ["VEC-A-001..010"], "C/§9"),
    "R3-TB-008": (["protected_reason_exit", "protected_result"], ["schema.protected_result", "oracle state/reason mapping"], ["VEC-X-001..006"], "C/§14"),
    "R3-TB-009": (["pre_r1_key_upgrade_proof", "local_operator_authorization_evidence"], ["validator.validate_record", "validator.validate_artifact_pins"], ["VEC-D-001..008"], "C/§10"),
    "R3-TB-010": (["trust_consumption_record", "protected_pre_r1_key_upgrade_journal"], ["validator.validate_record", "oracle.authorization_replay_ok"], ["VEC-N-001..010", "VEC-A-001..010"], "C/§11"),
    "R3-TB-011": (["migration_backup_evidence", "legacy-6dea-diff.json"], ["validator.validate_record", "tests legacy 32/13/11/6/24"], ["VEC-L-001..008"], "C/§12"),
    "R3-TB-012": (["protected_result", "protected_reason_exit", "artifact_pins"], ["validator.validate_artifact_pins"], ["VEC-X-001..006"], "C/§14"),
    "R3-TB-013": (["owner_backup_source_root_descriptor", "owner_trusted_backup_retirement_record", "owner_trusted_backup_recovery_record"], ["validator.validate_record", "oracle.retirement_ok", "oracle.recovery_pair_ok"], ["VEC-T-001..006", "VEC-RC-001..006"], "C/§7-13"),
    "R3-TB-014": (["protected_pre_r1_key_upgrade_journal", "migration_backup_evidence", "owner_backup_lineage_entry"], ["validator.validate_record", "oracle.lineage_chain_ok"], ["VEC-A-001..010", "VEC-L-001..008"], "C/§11-13"),
    "R3-TB-015": (["owner_recovery_policy consts", "owner_backup_source_root_descriptor"], ["oracle.c05_policy_ok"], ["VEC-P-009..012"], "C/§3.4"),
    "R3-TB-016": (["candidate-manifest", "candidate-review-report", "crosswalk.json"], ["tools/r3_akey011/check_candidate.py"], ["VEC-L-008"], "C/§16"),
}
resolved = []
for row in resolutions:
    schemas, rules, vectors, clause = clause_map[row["clause_id"]]
    resolved.append({"id": row["id"], "clause_id": row["clause_id"], "schema_paths": schemas, "validator_or_oracle_rules": rules,
        "positive_and_negative_vectors": vectors, "candidate_document_clauses": clause,
        "status": "DELIVERED_IN_DRAFT_CANDIDATE_PENDING_QA_AND_ARCHITECTURE_REVIEW"})

gap_map = {
    "V03-GAP-01": (["owner_trusted_backup_compiled_pin.properties.allowed_purposes"], ["const exact UTF-8 ascending", "oracle.allowed_purposes_ok"], ["VEC-P-045..056"], "C/§8.2"),
    "V03-GAP-02": (["owner_trusted_backup_custody_audit_entry", "artifact_copy_pin"], ["validator.validate_audit", "validator.validate_copy_pins"], ["VEC-A-001..010"], "C/§9.3"),
    "V03-GAP-03": (["owner_trusted_backup_wrapped_payload"], ["canonical.strict_b64url_decode", "validator.validate_wrapped_payload"], ["VEC-D-001..008"], "C/§6.2"),
    "V03-GAP-04": (["registry_entry_issuer", "registry_entry_backup_source", "registry_entry_owner_admin", "registry_entry_wrap_key", "owner_backup_key_custody_evidence"], ["validator.validate_registry", "canonical.validate_ec_p256_spki", "canonical.validate_rsa3072_spki"], ["VEC-R-001..012"], "C/§7"),
    "V03-GAP-05": (["artifact_copy_pin", "artifact_pins"], ["validator.validate_artifact_pins", "validator.validate_record.old_auth_alias"], ["VEC-A-001..010", "VEC-M-010..012"], "C/§9"),
    "V03-GAP-06": (["T_SIG_DER_B64URL", "owner_authorization_nonce_ledger_entry", "authorization_decision_use_record"], ["canonical.parse_der_ecdsa_signature", "oracle.nonce_ledger_chain_ok", "oracle.state_use_shape_ok"], ["VEC-P-069..076", "VEC-N-001..010", "VEC-X-001..006"], "C/§10"),
    "V03-GAP-07": (["T_RELROOT", "owner_recovery_policy const placement"], ["canonical.validate_t_relroot", "oracle.c05_policy_ok"], ["VEC-P-009..012", "VEC-X-001..006"], "C/§3.4"),
    "V03-GAP-08": (["owner_backup_lineage_entry", "owner_trusted_backup_retirement_record", "owner_backup_recovery_nonce_ledger_entry", "owner_trusted_backup_recovery_record"], ["oracle.lineage_chain_ok", "oracle.retirement_ok", "oracle.recovery_pair_ok"], ["VEC-LI-001..006", "VEC-T-001..006", "VEC-RC-001..006"], "C/§12-13"),
}
obligations = [
    ("Q-R3-TB-011-01", ["migration_backup_evidence", "legacy-6dea-diff.json"], "legacy 32-field and machine diff delivered"),
    ("Q-R3-TB-011-02", ["crosswalk.json", "vectors.json"], "45-ID + 8-gap crosswalk and positive/negative vectors delivered"),
    ("Q-R3-TB-011-03", ["r3-akey011-v0.4.0.schema.json", "validator.py", "oracle.py"], "closed schemas and executable independent rules delivered"),
    ("Q-R3-TB-014-03", ["protected_pre_r1_key_upgrade_journal", "validator.py", "oracle.py"], "journal/consumption/lineage/recovery replay schemas and rules delivered"),
    ("Q-R3-TB-016-01", ["candidate-manifest.json", "candidate-review-report.md", "tests/r3_akey011"], "exact-commit evidence and clean-tree audit envelope delivered; independent QA remains pending"),
]
crosswalk = {
    "record_type": "adbflow_r3_akey011_machine_crosswalk",
    "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.0",
    "status": "DRAFT_FOR_QA_REVIEW_GAP09_MACHINE_DELIVERED_NOT_FROZEN_NOT_QA_SIGNED",
    "technical_input": {"path": "docs/phase1/r3-akey011/inputs/v04-matrix.json", "bytes": len((DOCS/"inputs/v04-matrix.json").read_bytes()), "sha256": sha((DOCS/"inputs/v04-matrix.json").read_bytes())},
    "summary": {"ids": len(resolved), "v03_gap_groups": 8, "gap09_machine_obligations": 5, "exact_residual_ids": 0,
                "claim": "GAP-09 machine delivery is present in this candidate; it is not QA acceptance, freeze, nor runtime authorization."},
    "resolutions": resolved,
    "v03_gap_crosswalk": [{"id": key, "v04_section": int(key[-2:]), "schema_paths": val[0], "validator_or_oracle_rules": val[1], "vectors": val[2], "candidate_document_clauses": val[3],
                           "status": "V04_TEXT_CLOSED_PENDING_QA_AND_MACHINE_REVIEW"} for key, val in gap_map.items()],
    "gap09_obligations": [{"id": item[0], "artifacts": item[1], "delivery": item[2], "status": "DELIVERED_PENDING_INDEPENDENT_REVIEW"} for item in obligations],
}
write_json(DOCS / "crosswalk.json", crosswalk)

changes = {
    "schema_version": "updated to candidate 2.3", "contract_id": "updated to adbflow-phase1-v2-hardened-r3",
    "authorization_evidence_sha256": "split: authorization_evidence_record_sha256 + authorization_evidence_record_byte_length; decision token is a distinct field",
    "record_type": "same literal migration_backup_evidence", "evidence_id": "same role",
}
fields = []
for name in evidence_required:
    fields.append({"frozen_6dea_field": name, "position": len(fields)+1,
        "r3_mapping": changes.get(name, name), "status": "UPDATED_VALUE" if name in {"schema_version", "contract_id"} else ("RENAMED_SPLIT" if name == "authorization_evidence_sha256" else "PRESERVED_SAME_NAME_ROLE")})
legacy = {
    "record_type": "adbflow_r3_akey011_legacy_6dea_diff",
    "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.0",
    "frozen_baseline": {"commit": BASE, "tree": TREE, "tag": "adbflow-v2.2-r2-authoritative-freeze-corrected",
        "tag_object": "35c0b5b3387232746beeb76cb205cac3ca1d7cda", "contract_path": "src/adbflow/contract_v2.json",
        "contract_bytes": len(frozen_raw), "contract_sha256": sha(frozen_raw), "immutable": True},
    "migration_backup_evidence": {"frozen_required_count": 32, "exact_fields": fields,
        "r3_added_required_fields": [field for field in json.loads((DOCS/"schemas/r3-akey011-v0.4.0.schema.json").read_text(encoding="utf-8"))["$defs"]["migration_backup_evidence"]["required"]
            if field not in ({name for name in evidence_required if name != "authorization_evidence_sha256"} | {"authorization_evidence_record_byte_length", "authorization_evidence_record_sha256"})],
        "old_alias_forbidden_in_r3": ["authorization_evidence_sha256"],
        "crosswalk": {"r3_new_auth_fields": ["authorization_evidence_record_byte_length", "authorization_evidence_record_sha256", "authorization_decision_token_sha256"],
                      "historical_rule": "frozen 6dea records remain byte-for-byte historical; no in-place migration of old records"}},
    "migration_journal": {"phase_count": 13, "phases_in_order": phase_enum,
        "normal_forward_phase_count": 11, "terminal_and_rollback_phases": ["ROLLBACK_REQUIRED", "ROLLED_BACK"],
        "rollback_step_count": 11, "rollback_steps_in_order": rollback_enum,
        "six_closed_roles": six_roles, "raw_output_role_count": 24, "raw_output_roles_in_order": raw_roles,
        "semantics": {"active_switch_terminal": "ACTIVE_SWITCHED forbids rollback and reopen",
            "rollback_requires_authored_consumption": True, "rollback_never_releases_consumption": True,
            "armed_dispatched": "armed write_dispatched=false; dispatched preserves write_dispatched=true, updated_at=source created_at, observed_transition=false, verified=null, verified_scope=NONE and never reverts to armed",
            "raw_role_diff": "unchanged from frozen 6dea; r3 does not rename or collapse any of the 24 raw roles",
            "consumption_subject": "MIGRATION_BACKUP_EVIDENCE", "consumption_operation": "LEGACY_2_0_MIGRATION"}},
    "new_record_distinct_names": {"durable_copies": "artifact_copy_pins", "audit_entry_ref_token": "copy_audit_entry_ref_token + custody_audit_entry_ref_token",
        "authorization_evidence_byte_length": "authorization_evidence_record_byte_length",
        "policy_booleans": "automatic_recovery/old_proof_reconstruction/consumption_release_on_recovery forbidden as JSON keys; only owner_recovery_policy const is serialized"},
    "regression_command": "py -m unittest tests.r3_akey011.test_contract_candidate -v",
}
write_json(DOCS / "legacy-6dea-diff.json", legacy)
print(f"wrote crosswalks: {len(resolved)} IDs, {len(fields)} legacy fields, {len(phase_enum)} phases, {len(rollback_enum)} rollback steps, {len(raw_roles)} raw roles")
