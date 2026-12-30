#!/usr/bin/env python3
"""Generate v0.4.1 crosswalk with only resolvable vector IDs, symbols, and files."""
from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; DOCS=ROOT/"docs/phase1/r3-akey011"
matrix=json.loads((DOCS/"inputs/v04-matrix.json").read_text(encoding="utf-8"))
V={
"purpose":["V041-PURPOSE-001..004"],"relroot":["V041-RELROOT-001..007"],"canon":["V041-CANONICAL-001..003"],
"der":["V041-DER-001..005"],"b64":["V041-B64URL-001..005"],"registry":["V041-REGISTRY-001..008"],
"custody":["V041-CUSTODY-001..006"],"audit":["V041-AUDIT-001..010"],"pins":["V041-PINS-001..008"],
"wrapped":["V041-WRAPPED-001..008"],"logical":["V041-LOGICAL-001..009"],"nonce":["V041-NONCE-001..007"],
"result":["V041-RESULT-001..015"],"state":["V041-STATEUSE-001..006"],"consumption":["V041-CONSUMPTION-001..007"]}
M={
"R3-TB-001":(["schema.T_UUID","schema.T_HEX64","schema.T_TIME","schema.T_SID"],["validator.validate_primitive_fields","canonical.utc_time"],V["canon"]+V["relroot"],"C/§2"),
"R3-TB-002":(["schema.T_TIME","schema.owner_trusted_backup_manifest"],["validator.validate_primitive_fields","oracle.decision_ok"],V["custody"]+V["result"],"C/§3"),
"R3-TB-003":(["schema.owner_trusted_backup_manifest"],["validator.validate_record","oracle.artifact_pins_semantic_ok"],V["audit"]+V["pins"],"C/§5"),
"R3-TB-004":(["schema.owner_trusted_backup_logical_payload","schema.owner_trusted_backup_wrapped_payload"],["validator.validate_logical_payload","validator.validate_wrapped_payload","oracle.wrapped_payload_ok"],V["logical"]+V["wrapped"],"C/§5-6"),
"R3-TB-005":(["schema.owner_trusted_backup_registry"],["validator.validate_registry","oracle.registry_key_derivation_ok","oracle.custody_evidence_ok"],V["registry"]+V["custody"],"C/§7"),
"R3-TB-006":(["schema.owner_trusted_backup_compiled_pin"],["canonical.validate_ec_p256_spki","canonical.validate_rsa3072_spki","oracle.allowed_purposes_ok"],V["purpose"]+V["der"],"C/§8"),
"R3-TB-007":(["schema.artifact_copy_pin","schema.artifact_pins","schema.owner_trusted_backup_creation_receipt"],["validator.validate_artifact_pins","oracle.artifact_pins_semantic_ok"],V["pins"],"C/§9"),
"R3-TB-008":(["schema.protected_result","schema.protected_reason_exit"],["validator.validate_protected_result","oracle.protected_result_ok"],V["result"],"C/§14"),
"R3-TB-009":(["schema.pre_r1_key_upgrade_proof","schema.local_operator_authorization_evidence"],["validator.validate_trust_consumption","oracle.trust_consumption_ok"],V["consumption"],"C/§11"),
"R3-TB-010":(["schema.trust_consumption_record","schema.protected_pre_r1_key_upgrade_journal"],["validator.validate_journal","oracle.state_use_replay_ok"],V["state"]+V["consumption"],"C/§10-11"),
"R3-TB-011":(["schema.migration_backup_evidence"],["validator.validate_record"],V["logical"],"C/§12"),
"R3-TB-012":(["schema.protected_result","schema.artifact_pins"],["validator.validate_protected_result","oracle.protected_result_ok"],V["result"]+V["pins"],"C/§14"),
"R3-TB-013":(["schema.owner_trusted_backup_retirement_record","schema.owner_trusted_backup_recovery_record"],["validator.validate_record","oracle.retirement_ok","oracle.recovery_pair_ok"],V["canon"]+V["audit"],"C/§7-13"),
"R3-TB-014":(["schema.protected_pre_r1_key_upgrade_journal","schema.migration_backup_evidence"],["validator.validate_journal","oracle.lineage_chain_ok"],V["audit"]+V["logical"],"C/§11-13"),
"R3-TB-015":(["schema.owner_trusted_backup_compiled_pin"],["oracle.c05_policy_ok"],V["purpose"]+V["result"],"C/§3"),
"R3-TB-016":(["schema.protected_result","schema.artifact_pins","schema.owner_trusted_backup_registry"],["validator.validate_protected_result","oracle.registry_key_derivation_ok","oracle.audit_ok"],V["result"]+V["registry"]+V["audit"],"C/§16"),}
res=[]
for row in matrix["resolutions"]:
    schemas,rules,vecs,clause=M[row["clause_id"]]
    res.append({"id":row["id"],"clause_id":row["clause_id"],"schema_paths":schemas,"rule_symbols":rules,"vector_refs":vecs,"candidate_document_clauses":clause,"status":"DELIVERED_IN_V041_PENDING_INDEPENDENT_REVIEW"})
G={
"V03-GAP-01":(["schema.owner_trusted_backup_compiled_pin"],["oracle.allowed_purposes_ok"],V["purpose"],"C/§8"),
"V03-GAP-02":(["schema.owner_trusted_backup_custody_audit_entry","schema.artifact_copy_pin"],["validator.validate_audit","oracle.audit_ok","oracle.artifact_pins_semantic_ok"],V["audit"]+V["pins"],"C/§9"),
"V03-GAP-03":(["schema.owner_trusted_backup_wrapped_payload"],["canonical.strict_b64url_decode","validator.validate_wrapped_payload","oracle.wrapped_payload_ok"],V["wrapped"]+V["b64"],"C/§6"),
"V03-GAP-04":(["schema.owner_trusted_backup_registry","schema.registry_entry_owner_admin","schema.registry_entry_backup_source","schema.registry_entry_wrap_key"],["validator.validate_registry","oracle.registry_key_derivation_ok","oracle.custody_evidence_ok"],V["registry"]+V["custody"],"C/§7"),
"V03-GAP-05":(["schema.artifact_copy_pin","schema.artifact_pins"],["validator.validate_artifact_pins","oracle.artifact_pins_semantic_ok"],V["pins"],"C/§9"),
"V03-GAP-06":(["schema.T_SIG_DER_B64URL","schema.owner_authorization_nonce_ledger_entry","schema.authorization_decision_use_record"],["canonical.parse_der_ecdsa_signature","validator.validate_nonce_ledger","oracle.nonce_ledger_full_ok","oracle.state_use_replay_ok"],V["der"]+V["nonce"]+V["state"],"C/§10"),
"V03-GAP-07":(["schema.T_RELROOT","schema.owner_trusted_backup_compiled_pin"],["canonical.validate_t_relroot","oracle.c05_policy_ok"],V["relroot"]+V["result"],"C/§3.4"),
"V03-GAP-08":(["schema.owner_backup_lineage_entry","schema.owner_trusted_backup_retirement_record","schema.owner_backup_recovery_nonce_ledger_entry"],["oracle.lineage_chain_ok","oracle.retirement_ok","oracle.recovery_pair_ok"],V["audit"]+V["canon"],"C/§12-13")}
OB=[
("Q-R3-TB-011-01",["docs/phase1/r3-akey011/legacy-6dea-diff-v0.4.1.json","tools/r3_akey011/test_legacy_6dea.py"],"legacy 32/13/11/6/24 machine diff and regression"),
("Q-R3-TB-011-02",["docs/phase1/r3-akey011/crosswalk-v0.4.1.json","tests/r3_akey011/vectors-v0.4.1.json"],"45-ID/8-gap crosswalk and executable vectors"),
("Q-R3-TB-011-03",["docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.1.schema.json","src/adbflow/r3_akey011/validator.py","src/adbflow/r3_akey011/oracle.py"],"closed schema, validator and independent oracle"),
("Q-R3-TB-014-03",["src/adbflow/r3_akey011/validator.py","tools/r3_akey011/vector_runner.py"],"journal/consumption/state-use replay vectors and rules"),
("Q-R3-TB-016-01",["tools/r3_akey011/validate_candidate.py","tools/r3_akey011/resolve_crosswalk.py","docs/phase1/r3-akey011/candidate-manifest-v0.4.1.json"],"full-suite CLI, dangling resolver, exact-envelope audit")]
out={"record_type":"adbflow_r3_akey011_machine_crosswalk","candidate_id":"ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.1","status":"DRAFT_FOR_QA_REVIEW_NOT_FROZEN_NOT_RUNTIME_AUTHORIZED","summary":{"ids":45,"v03_gap_groups":8,"gap09_machine_obligations":5,"exact_residual_ids":0,"executable_vector_count":108},"resolutions":res,"v03_gap_crosswalk":[{"id":k,"schema_paths":v[0],"rule_symbols":v[1],"vector_refs":v[2],"candidate_document_clauses":v[3],"status":"V041_TEXT_AND_MACHINE_DELIVERED_PENDING_INDEPENDENT_REVIEW"} for k,v in G.items()],"gap09_obligations":[{"id":a,"implementation_paths":b,"delivery":d,"status":"DELIVERED_PENDING_INDEPENDENT_REVIEW"} for a,b,d in OB]}
(DOCS/"crosswalk-v0.4.1.json").write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8",newline="\n")
print("wrote v0.4.1 crosswalk")
