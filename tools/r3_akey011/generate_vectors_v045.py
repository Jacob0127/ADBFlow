#!/usr/bin/env python3
"""Generate the executable v0.4.5 TEST_ONLY ACCEPT/REJECT vector set."""
from __future__ import annotations

import base64
import copy
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from adbflow.r3_akey011 import corpus as c
from adbflow.r3_akey011 import fixtures as f
from adbflow.r3_akey011.canonical import canonical_v1_bytes, sha256_hex
from adbflow.r3_akey011.synthetic import synthetic_sign

OUT = ROOT / "tests/r3_akey011/vectors-v0.4.5.json"
ROWS: list[dict[str, Any]] = []

def s(path: list[Any], value: Any) -> dict[str, Any]:
    return {"op": "set", "path": path, "value": value}

def cs(path: list[Any], value: Any) -> dict[str, Any]:
    return {"op": "set", "path": path, "value": value, "target": "context"}

def csb(path: list[Any], value: bytes) -> dict[str, Any]:
    return {"op": "set", "path": path, "value_b64": base64.b64encode(value).decode("ascii"), "target": "context"}

def cd(path: list[Any]) -> dict[str, Any]:
    return {"op": "delete", "path": path, "target": "context"}

def call(name: str, **kw: Any) -> dict[str, Any]:
    return {"op": "call", "name": name, **kw}

def resign(field: str, label: str, domain: str) -> dict[str, Any]:
    return call("resign", field=field, label=label, domain=domain)

def rec(family: str, fixture: str, mutations: list[dict[str, Any]], expected: str, code: str,
        context_mutations: list[dict[str, Any]] | None = None) -> None:
    index = sum(1 for row in ROWS if row["family"] == family) + 1
    if expected == "ACCEPT":
        assertions = [
            {"kind": "validator_outcome", "expected": True},
            {"kind": "oracle_outcome", "expected": True},
            {"kind": "validator_oracle_agreement", "expected": True},
        ]
        reason = "NO_ERROR"
    else:
        assertions = [
            {"kind": "validator_outcome", "expected": False},
            {"kind": "validator_failure_code", "expected": code},
            {"kind": "oracle_outcome", "expected": False},
            {"kind": "validator_oracle_agreement", "expected": True},
        ]
        reason = code
    ROWS.append({"id": f"V045-{family}-{index:03d}", "family": family, "fixture": fixture,
                 "input_identity": "corpus:" + fixture, "exact_mutation": mutations,
                 "context_exact_mutation": context_mutations or [], "expected": expected,
                 "expected_reason_or_error": reason, "assertions": assertions})

def prim(family: str, operation: str, value: Any, expected: str, code: str) -> None:
    index = sum(1 for row in ROWS if row["family"] == family) + 1
    ROWS.append({"id": f"V045-{family}-{index:03d}", "family": family, "fixture": "raw:" + operation,
                 "input_identity": f"raw:{operation}", "exact_mutation": {"operation_input": value},
                 "expected": expected, "expected_reason_or_error": "NO_ERROR" if expected == "ACCEPT" else code,
                 "assertions": [{"kind": "primitive_check", "expected": expected == "ACCEPT"}]})

for v, e, code in [
    (["LEGACY_90C_MIGRATION", "PRE_R1_KEY_UPGRADE"], "ACCEPT", ""),
    (["PRE_R1_KEY_UPGRADE", "LEGACY_90C_MIGRATION"], "REJECT", "PURPOSE_LIST_INVALID"),
]: prim("PRIMITIVE", "allowed_purposes", v, e, code)
for v, e, code in [("AdbFlow/trust-config", "ACCEPT", ""), ("CON", "REJECT", "T_RELROOT_INVALID")]:
    prim("PRIMITIVE", "relroot", v, e, code)
for v, e, code in [('{"a":1,"z":"雪"}', "ACCEPT", ""), ('{"a":1,"a":2}', "REJECT", "JSON_DUPLICATE_KEY")]:
    prim("PRIMITIVE", "canonical_json", v, e, code)
good_sig = synthetic_sign("OWNER_ADMIN", "adbflow.owner_backup.retirement_record.v1", b"synthetic")
for v, e, code in [(good_sig, "ACCEPT", ""), (good_sig + "=", "REJECT", "BASE64URL_CANONICAL_INVALID")]:
    prim("PRIMITIVE", "der_signature", v, e, code)
for v, e, code in [("cg", "ACCEPT", ""), ("cg==", "REJECT", "BASE64URL_CANONICAL_INVALID")]:
    prim("PRIMITIVE", "b64url_one_byte", v, e, code)

rec("REGISTRY", "registry", [], "ACCEPT", "")
rec("MANIFEST", "manifest", [], "ACCEPT", "")
rec("LOGICAL", "logical_pre", [], "ACCEPT", "")
rec("LOGICAL", "logical_legacy", [], "ACCEPT", "")
rec("WRAPPED", "wrapped", [], "ACCEPT", "")
rec("RECEIPT", "receipt", [], "ACCEPT", "")
rec("PINS", "copy_pin", [], "ACCEPT", "")
rec("PINS", "artifact_pins", [], "ACCEPT", "")
rec("DURABILITY", "durability", [], "ACCEPT", "")
rec("CUSTODY", "custody", [], "ACCEPT", "")
rec("COMPILED", "compiled_pin", [], "ACCEPT", "")
rec("BUILD", "build_input", [], "ACCEPT", "")
rec("AUDIT", "audit_1", [], "ACCEPT", "")
rec("AUDIT", "audit_2", [], "ACCEPT", "")
rec("DECISION", "decision", [], "ACCEPT", "")
rec("NONCE", "nonce_1", [], "ACCEPT", "")
rec("NONCE", "nonce_2", [], "ACCEPT", "")
rec("STATE_USE", "state_use", [], "ACCEPT", "")
rec("STATE_USE", "state_use_existing", [], "ACCEPT", "")
rec("LOCAL_AUTH", "local_auth", [], "ACCEPT", "")
rec("PROOF", "proof", [], "ACCEPT", "")
rec("TRUST_CONSUMPTION", "consumption_proof", [], "ACCEPT", "")
rec("TRUST_CONSUMPTION", "consumption_migration", [], "ACCEPT", "")
for i in range(1, 10):
    rec("JOURNAL", f"journal_r{i}", [], "ACCEPT", "")
for i in range(1, 4):
    rec("JOURNAL", f"journal_rb{i}", [], "ACCEPT", "")
rec("MIGRATION", "migration", [], "ACCEPT", "")
rec("LINEAGE", "lineage_1", [], "ACCEPT", "")
rec("LINEAGE", "lineage_2", [], "ACCEPT", "")
rec("RETIREMENT", "retire", [], "ACCEPT", "")
rec("RETIREMENT", "retire_destroy", [], "ACCEPT", "")
rec("RECOVERY", "recovery_claim", [], "ACCEPT", "")
rec("RECOVERY", "recovery_claim_existing", [], "ACCEPT", "")
rec("RECOVERY", "recovery_claim_newlineage", [], "ACCEPT", "")
rec("RECOVERY", "recovery_record", [], "ACCEPT", "")
rec("RESULT", "result", [], "ACCEPT", "")

rec("REGISTRY", "registry", [s(["registry_generation"], 2)], "REJECT", "REGISTRY_SIGNATURE_INVALID")
rec("REGISTRY", "registry", [s(["entries", 2, "owner_source_key_id"], "0" * 64), call("recompute_anchor", index=2),
                             call("recompute_registry_binding")], "REJECT", "REGISTRY_SOURCE_KEY_ID_DERIVATION_MISMATCH")
rec("REGISTRY", "registry", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["now"])])

rec("MANIFEST", "manifest", [s(["audit_entry_sha256"], "0" * 64),
                             resign("manifest_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.manifest.v1")],
    "REJECT", "MANIFEST_AUDIT_RAW_PIN_MISMATCH")
rec("MANIFEST", "manifest", [s(["audit_entry_ref_token"], "r3audit:" + f.uid(4998)),
                             resign("manifest_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.manifest.v1")],
    "REJECT", "COPY_CUSTODY_AUDIT_IDENTITY_SPLIT")
rec("MANIFEST", "manifest", [s(["manifest_generated_at"], "2026-12-30T07:59:00.000000Z"),
                             resign("manifest_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.manifest.v1")],
    "REJECT", "MANIFEST_TIME_ORDER_INVALID")
rec("MANIFEST", "manifest", [], "REJECT", "MANIFEST_CREATION_RECEIPT_RAW_CONTEXT_MISSING",
    [cd(["raw_by_ref", "r3backup:" + f.FACT + ":creation-receipt"])])
rec("MANIFEST", "manifest", [s(["backup_fact_id"], f.uid(3999))], "REJECT", "MANIFEST_SIGNATURE_INVALID")

for fixture, code in [
    ("receipt_observation_false", "RECEIPT_DURABILITY_OBSERVATION_INVALID"),
    ("receipt_wrap_mismatch", "RECEIPT_WRAP_KEY_REGISTRY_MISMATCH"),
    ("receipt_auth_mismatch", "RECEIPT_SOURCE_AUTH_BINDING_MISMATCH"),
    ("receipt_audit_split", "RECEIPT_AUDIT_TOKEN_SPLIT"),
]:
    rec("RECEIPT", fixture, [], "REJECT", code)
rec("RECEIPT", "receipt", [s(["created_at"], "2026-12-30T08:01:00.000000Z")], "REJECT", "RECEIPT_SIGNATURE_INVALID")
rec("RECEIPT", "receipt", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["now"])])

rec("LOGICAL", "logical_pre", [s(["key_sha256"], "0" * 64)], "REJECT", "LOGICAL_PAYLOAD_KEY_SHA_MISMATCH")
rec("LOGICAL", "logical_legacy", [s(["subject_original_sha256"], "0" * 64)], "REJECT", "LOGICAL_PAYLOAD_SUBJECT_PIN_MISMATCH")
rec("LOGICAL", "logical_pre", [s(["backup_purpose"], "LEGACY_90C_MIGRATION")], "REJECT", "SCHEMA_INVALID")
rec("WRAPPED", "wrapped", [s(["logical_payload_byte_length"], 6)], "REJECT", "CIPHERTEXT_LENGTH_MISMATCH")
rec("WRAPPED", "wrapped", [s(["tag_b64url"], "A")], "REJECT", "SCHEMA_INVALID")
rec("WRAPPED", "wrapped", [s(["archive_fact_id"], f.uid(3998))], "REJECT", "WRAPPED_ARCHIVE_FACT_MISMATCH")

rec("PINS", "copy_pin", [s(["manifest_ref_token"], "r3backup-copy:" + f.FACT + ":" + f.uid(999) + ":manifest")],
    "REJECT", "ARTIFACT_COPY_TOKEN_ID_MISMATCH")
rec("PINS", "copy_pin", [s(["stored_payload_byte_length"], 0)], "REJECT", "SCHEMA_INVALID")
rec("PINS", "artifact_pins", [s(["audit_entry_sha256"], "0" * 64)], "REJECT", "ARTIFACT_PINS_AUDIT_RAW_PIN_MISMATCH")
rec("PINS", "artifact_pins", [{"op": "reverse", "path": ["artifact_copy_pins"]}], "REJECT", "COPY_ORDER_INVALID")
rec("PINS", "artifact_pins", [s(["lineage_entry_sha256"], "0" * 64)], "REJECT", "ARTIFACT_PINS_LINEAGE_RAW_PIN_MISMATCH")
rec("DURABILITY", "durability", [s(["reopen_read_sha256"], "A" * 64)], "REJECT", "SCHEMA_INVALID")
rec("DURABILITY", "durability", [s(["medium_profile"], "OTHER")], "REJECT", "SCHEMA_INVALID")
rec("CUSTODY", "custody", [s(["key_id"], "0" * 64)], "REJECT", "CUSTODY_KEY_ID_DIGEST_MISMATCH")
rec("CUSTODY", "custody", [s(["valid_until"], "2026-12-01T00:00:00.000000Z")], "REJECT", "CUSTODY_WINDOW_INVALID")

rec("COMPILED", "compiled_pin", [s(["owner_trust_registry_sha256"], "0" * 64)], "REJECT", "COMPILED_PIN_REGISTRY_RAW_PIN_MISMATCH")
rec("COMPILED", "compiled_pin", [s(["owner_backup_source_fixed_relative_root"], "CON")], "REJECT", "T_RELROOT_INVALID")
rec("COMPILED", "compiled_pin", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["owner_trust_registry"])])
rec("BUILD", "build_input", [{"op": "reverse", "path": ["source_tree_inventory"]}], "REJECT", "BUILD_INPUT_INVENTORY_NOT_SORTED_UNIQUE")
rec("BUILD", "build_input", [s(["source_tree_inventory", 0, "relative_path"], "../escape")], "REJECT", "BUILD_INPUT_INVENTORY_PATH_INVALID")
rec("BUILD", "build_input", [s(["wheel_sha256"], "A" * 64)], "REJECT", "SCHEMA_INVALID")

rec("AUDIT", "audit_1", [s(["audit_sequence"], 2),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1")],
    "REJECT", "AUDIT_SEQUENCE_PREVIOUS_MISMATCH")
rec("AUDIT", "audit_2", [s(["audit_sequence"], 4),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1")],
    "REJECT", "AUDIT_SEQUENCE_GAP")
rec("AUDIT", "audit_1", [s(["previous_audit_entry_ref_token"], "r3audit:" + f.uid(4997)),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1")],
    "REJECT", "AUDIT_GENESIS_PREVIOUS_MUST_BE_NULL")
rec("AUDIT", "audit_2", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["expected_owner_admin_key_id"])])
rec("DECISION", "decision", [s(["expires_at"], "2026-12-30T07:00:00.000000Z")], "REJECT", "DECISION_WINDOW_INVALID")
rec("DECISION", "decision", [], "REJECT", "DECISION_NOT_IN_WINDOW", [cs(["now"], "2026-12-30T10:01:00.000000Z")])
rec("DECISION", "decision", [s(["decision_nonce"], f.nonce("tampered"))], "REJECT", "DECISION_SIGNATURE_INVALID")
rec("NONCE", "nonce_2", [s(["previous_ledger_entry_sha256"], "0" * 64),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.authorization_nonce_ledger_entry.v1")],
    "REJECT", "NONCE_LEDGER_PREVIOUS_SHA_MISMATCH")
rec("NONCE", "nonce_2", [s(["ledger_sequence"], 3),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.authorization_nonce_ledger_entry.v1")],
    "REJECT", "NONCE_LEDGER_CHAIN_CONTEXT_MISSING")
rec("NONCE", "nonce_2", [s(["previous_ledger_entry_path"], "owner-authorization/nonces/" + "0" * 64 + ".json"),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.authorization_nonce_ledger_entry.v1")],
    "REJECT", "NONCE_LEDGER_PREVIOUS_PATH_INVALID")
rec("NONCE", "nonce_2", [], "REJECT", "NONCE_LEDGER_FINGERPRINT_REPLAY",
    [cs(["cross_ledger_fingerprints"], [c.nonce_second()[0]["nonce_fingerprint"]])])

rec("STATE_USE", "state_use", [s(["authorization_decision_token_sha256"], "0" * 64)], "REJECT", "STATE_USE_DECISION_TOKEN_MISMATCH")
rec("STATE_USE", "state_use", [s(["installation_binding_digest"], "0" * 64)], "REJECT", "STATE_USE_DECISION_BINDING_MISMATCH")
rec("STATE_USE", "state_use", [s(["owner_trust_registry_sha256"], "0" * 64)], "REJECT", "STATE_USE_REGISTRY_RAW_PIN_MISMATCH")
rec("STATE_USE", "state_use_existing", [s(["used_at"], "2026-12-30T09:01:00.000000Z")], "REJECT", "CONSUMPTION_CONFLICT")
rec("STATE_USE", "state_use", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["now"])])
rec("STATE_USE", "state_use", [s(["authority_epoch_pin"], 2)], "REJECT", "STATE_USE_EPOCH_BINDING_MISMATCH")

rec("LOCAL_AUTH", "local_auth", [s(["authorization_decision_token_sha256"], "0" * 64)], "REJECT", "AUTH_EVIDENCE_DECISION_TOKEN_MISMATCH")
rec("LOCAL_AUTH", "local_auth", [s(["actor_trust_anchor_id"], f.uid(4996))], "REJECT", "AUTH_EVIDENCE_ISSUER_ANCHOR_MISMATCH")

rec("PROOF", "proof", [s(["artifact_pins", "audit_entry_sha256"], "0" * 64)], "REJECT", "ARTIFACT_PINS_AUDIT_RAW_PIN_MISMATCH")
rec("PROOF", "proof", [s(["actor_binding_digest"], "0" * 64)], "REJECT", "SUBJECT_ACTOR_ROOT_BINDING_MISMATCH")
rec("PROOF", "proof", [s(["backup_manifest_sha256"], "0" * 64)], "REJECT", "PROOF_JOURNAL_BINDING_MISMATCH")
rec("PROOF", "proof", [s(["issuer_anchor_id"], f.uid(4995))], "REJECT", "PROOF_REGISTRY_BINDING_MISMATCH")
rec("PROOF", "proof", [s(["proof_id"], f.uid(4994))], "REJECT", "PROOF_JOURNAL_BINDING_MISMATCH")
rec("PROOF", "proof", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["authorization_evidence"])])

label_raw = b'{"record_type":"pre_r1_key_upgrade_proof"}'
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["subject_raw_byte_length"], len(label_raw)),
    s(["subject_raw_sha256"], sha256_hex(label_raw)), call("subject_label_only")], "REJECT", "CONSUMPTION_SUBJECT_INTERNAL_ID_MISMATCH")
other_raw = canonical_v1_bytes(c.migration_record())
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["subject_raw_byte_length"], len(other_raw)),
    s(["subject_raw_sha256"], sha256_hex(other_raw)), call("subject_other_variant")], "REJECT", "CONSUMPTION_SUBJECT_KIND_MISMATCH")
proof_raw = canonical_v1_bytes(c.proof_record())
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["subject_raw_byte_length"], len(proof_raw) + 1),
    s(["subject_raw_sha256"], sha256_hex(proof_raw + b" ")), call("subject_noncanonical")], "REJECT", "CONSUMPTION_SUBJECT_RAW_NOT_CANONICAL_V1")
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["subject_id"], f.uid(4993)), call("rekey_subject", old_id=f.uid(2301))],
    "REJECT", "CONSUMPTION_SUBJECT_INTERNAL_ID_MISMATCH")
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["subject_raw_sha256"], "0" * 64)], "REJECT", "CONSUMPTION_SUBJECT_PIN_MISMATCH")
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["consumed_at"], "2026-12-30T09:01:00.000000Z")], "REJECT", "CONSUMPTION_CONFLICT",
    [csb(["existing_consumption_raw"], c.raw(c.consumption("PRE_R1_KEY_UPGRADE_PROOF")))])
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["actor_binding_digest"], "0" * 64)], "REJECT", "SUBJECT_ACTOR_ROOT_BINDING_MISMATCH")
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["journal_id"], f.uid(4992))], "REJECT", "CONSUMPTION_JOURNAL_IDENTITY_MISMATCH")
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["installation_binding_digest"], "0" * 64)], "REJECT", "CONSUMPTION_JOURNAL_BINDING_MISMATCH")
rec("TRUST_CONSUMPTION", "consumption_proof", [s(["authorization_decision_token_sha256"], "0" * 64)], "REJECT", "SUBJECT_AUTHORIZATION_TOKEN_MISMATCH")
rec("TRUST_CONSUMPTION", "consumption_proof", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["subject_raw_by_ref"])])
rec("TRUST_CONSUMPTION", "consumption_migration", [s(["subject_id"], f.uid(4991)), call("rekey_subject", old_id=f.uid(2501))],
    "REJECT", "CONSUMPTION_SUBJECT_INTERNAL_ID_MISMATCH")
rec("TRUST_CONSUMPTION", "consumption_migration", [s(["subject_raw_byte_length"], len(label_raw)),
    s(["subject_raw_sha256"], sha256_hex(label_raw)), call("subject_label_only")], "REJECT", "CONSUMPTION_SUBJECT_KIND_MISMATCH")

rec("JOURNAL", "journal_r2", [s(["previous_journal_pin", "raw_sha256"], "0" * 64)], "REJECT", "JOURNAL_PREVIOUS_RAW_PIN_MISMATCH")
rec("JOURNAL", "journal_r2", [s(["previous_journal_pin", "journal_id"], f.uid(4990))], "REJECT", "JOURNAL_PREVIOUS_ID_REVISION_MISMATCH")
rec("JOURNAL", "journal_r5", [s(["phase"], "ROLLED_BACK")], "REJECT", "JOURNAL_PHASE_TRANSITION_INVALID")
rec("JOURNAL", "journal_r1", [s(["phase"], "PROOF_WRITE_PENDING")], "REJECT", "JOURNAL_INITIAL_PHASE_INVALID")
rec("JOURNAL", "journal_r2", [], "REJECT", "JOURNAL_PREVIOUS_RAW_NOT_CANONICAL", [call("corrupt_previous_journal")])
rec("JOURNAL", "journal_rb2", [s(["phase"], "COMMITMENT_COMMITTED"), s(["rollback_step"], "NONE")], "REJECT", "JOURNAL_ROLLBACK_SEQUENCE_INVALID")
rec("JOURNAL", "journal_rb3", [s(["phase"], "ROLLBACK_REQUIRED"), s(["rollback_step"], "ROLLBACK_FACTS_VERIFIED")], "REJECT", "JOURNAL_ROLLBACK_SEQUENCE_INVALID")
prior_visible = copy.deepcopy(c.journal("COMMITMENT_WRITE_PENDING"))
prior_visible["observed_verifier_byte_length"] = prior_visible["planned_verifier_byte_length"]
prior_visible["observed_verifier_sha256"] = prior_visible["planned_verifier_sha256"]
prior_visible_raw = canonical_v1_bytes(prior_visible)
rec("JOURNAL", "journal_rb1", [s(["revision"], prior_visible["revision"] + 1),
    s(["journal_revision_ref"], f"auth/journal-revisions/{prior_visible['journal_id']}/{prior_visible['revision'] + 1}-{f.h('verifier-lock')}.json"),
    s(["previous_journal_pin"], {"journal_id": prior_visible["journal_id"], "revision": prior_visible["revision"],
    "journal_revision_ref": prior_visible["journal_revision_ref"], "raw_byte_length": len(prior_visible_raw),
    "raw_sha256": sha256_hex(prior_visible_raw)})], "REJECT", "JOURNAL_ROLLBACK_VERIFIER_MUST_BE_ABSENT",
    [call("set_previous_journal_with_verifier", phase="COMMITMENT_WRITE_PENDING")])
rec("JOURNAL", "journal_r8", [s(["observed_verifier_sha256"], "0" * 64)], "REJECT", "JOURNAL_OBSERVED_VERIFIER_PIN_MISMATCH")
rec("JOURNAL", "journal_r5", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["observed_journal_outputs"])])

rec("MIGRATION", "migration", [s(["owner_source_signature_verified"], False)], "REJECT", "MIGRATION_SOURCE_SIGNATURE_NOT_VERIFIED")
rec("MIGRATION", "migration", [s(["audit_entry_sha256"], "0" * 64)], "REJECT", "MIGRATION_AUDIT_PINS_SPLIT")
rec("MIGRATION", "migration", [s(["backup_source_anchor_id"], f.uid(4989))], "REJECT", "MIGRATION_REGISTRY_BINDING_MISMATCH")
rec("MIGRATION", "migration", [s(["source_cutoff_at"], "2026-12-30T07:49:00.000000Z")], "REJECT", "MIGRATION_TIME_ORDER_INVALID")
rec("MIGRATION", "migration", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["journal"])])

rec("LINEAGE", "lineage_2", [s(["previous_backup_fact_id"], f.uid(4988)),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.lineage_entry.v1")], "REJECT", "LINEAGE_PREVIOUS_FACT_MISMATCH")
rec("LINEAGE", "lineage_2", [s(["previous_backup_manifest_sha256"], "0" * 64),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.lineage_entry.v1")], "REJECT", "LINEAGE_PREVIOUS_MANIFEST_RAW_MISMATCH")
rec("LINEAGE", "lineage_2", [s(["backup_rotation_generation"], 3),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.lineage_entry.v1")], "REJECT", "LINEAGE_AUTHORITATIVE_PREFIX_LENGTH_INVALID")
rec("LINEAGE", "lineage_2", [s(["backup_fact_id"], f.FACT),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.lineage_entry.v1")], "REJECT", "LINEAGE_FACT_REUSE")
rec("LINEAGE", "lineage_2", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["previous_lineage_entry"])])

rec("RETIREMENT", "retire", [], "REJECT", "RETIREMENT_BEFORE_RETENTION", [cs(["now"], "2027-01-01T00:00:00.000000Z")])
rec("RETIREMENT", "retire_destroy", [], "REJECT", "RETIREMENT_DESTROY_COPY_AUTHORITY_INVALID", [cs(["prior_retire"], False)])
rec("RETIREMENT", "retire_destroy", [s(["copy_id"], f.uid(4987)),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.retirement_record.v1")],
    "REJECT", "RETIREMENT_DESTROY_COPY_AUTHORITY_INVALID")
rt = c.retirement("RETIRE_FACT")[0]
rec("RETIREMENT", "retire", [s(["recorded_at"], "2027-01-03T00:00:09.000000Z"),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.retirement_record.v1"),
    call("refresh_pinned_raw", token="r3retire:" + rt["retirement_id"])], "REJECT", "AUDIT_RETIREMENT_RAW_PIN_MISMATCH")
rec("RETIREMENT", "retire", [], "REJECT", "RETIREMENT_RAW_CONTEXT_MISMATCH", [cd(["raw_by_ref", "r3retire:" + rt["retirement_id"]])])

rec("RECOVERY", "recovery_claim_bad_prior", [], "REJECT", "RECOVERY_PRIOR_FACT_NOT_AUTHORITATIVE_MAX")
rec("RECOVERY", "recovery_claim_bad_gen", [], "REJECT", "RECOVERY_LINEAGE_GENERATION_NOT_AUTHORITATIVE_MAX_PLUS_ONE")
rec("RECOVERY", "recovery_claim_bad_newgen", [], "REJECT", "RECOVERY_NEW_LINEAGE_GENERATION_MUST_BE_ONE")
claim0, recovery0, _, _, _ = c.recovery_pair()
rec("RECOVERY", "recovery_claim", [s(["nonce_fingerprint"], "0" * 64),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_nonce_ledger_entry.v1")],
    "REJECT", "RECOVERY_NONCE_FINGERPRINT_INVALID")
rec("RECOVERY", "recovery_claim", [s(["recovery_authorization_nonce_sha256"], "0" * 64),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_nonce_ledger_entry.v1")],
    "REJECT", "RECOVERY_NONCE_SHA_INVALID")
rec("RECOVERY", "recovery_claim", [s(["new_backup_fact_id"], f.uid(4985)),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_nonce_ledger_entry.v1")],
    "REJECT", "RECOVERY_CLAIM_RECORD_PAIR_MISMATCH")
rec("RECOVERY", "recovery_claim", [], "REJECT", "NONCE_LEDGER_FINGERPRINT_REPLAY",
    [cs(["cross_ledger_fingerprints"], [claim0["nonce_fingerprint"]])])
rec("RECOVERY", "recovery_claim_existing", [s(["recorded_at"], "2026-12-30T08:59:00.000000Z"),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_nonce_ledger_entry.v1")],
    "REJECT", "CONSUMPTION_CONFLICT")
rec("RECOVERY", "recovery_record", [s(["recovery_authorization_nonce_sha256"], "0" * 64),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_record.v1"),
    call("refresh_pinned_raw", token="r3recovery:" + recovery0["recovery_id"])], "REJECT", "RECOVERY_NONCE_SHA_INVALID")
rec("RECOVERY", "recovery_record_fact_reuse", [], "REJECT", "RECOVERY_FACT_REUSE")
rec("RECOVERY", "recovery_record", [s(["audit_entry_ref_token"], "r3audit:" + f.uid(4984)),
    resign("owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_record.v1"),
    call("refresh_pinned_raw", token="r3recovery:" + recovery0["recovery_id"])], "REJECT", "RECOVERY_AUDIT_RAW_CONTEXT_MISSING")
rec("RECOVERY", "recovery_record", [], "REJECT", "VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", [cd(["recovery_claim"])])

rec("RESULT", "result", [s(["verified_scope"], "NONE")], "REJECT", "PROTECTED_RESULT_TUPLE_NOT_ALLOWED")
rec("RESULT", "result", [{"op": "merge", "value": {"reason_code": "RECOVERY_REQUIRED", "result_state": "FAIL", "exit_code": 30,
    "verified": None, "verified_scope": "NONE", "write_dispatched": False, "observed_transition": False,
    "idempotent_replay": False, "recovery_required": False}}], "REJECT", "PROTECTED_RESULT_TUPLE_NOT_ALLOWED")
rec("RESULT", "result", [{"op": "merge", "value": {"reason_code": "ROLLBACK_OK", "result_state": "ROLLED_BACK", "exit_code": 0,
    "verified": True, "verified_scope": "NONE", "write_dispatched": True, "observed_transition": True,
    "idempotent_replay": False, "recovery_required": False}}], "REJECT", "SCHEMA_INVALID")

# v0.4.5 H-01: exact custody-audit bytes must re-encode as canonical V1.
audit_raw = c.backup_audit(1)[1]
audit_indented = (json.dumps(json.loads(audit_raw), ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
assert audit_indented != audit_raw and json.loads(audit_indented) == json.loads(audit_raw)
audit_ref = "r3audit:" + f.AUDIT_ID
audit_pin_len = len(audit_indented)
audit_pin_sha = sha256_hex(audit_indented)

rec("PINS", "artifact_pins", [s(["audit_entry_byte_length"], audit_pin_len),
    s(["audit_entry_sha256"], audit_pin_sha)], "REJECT", "AUDIT_RAW_NOT_CANONICAL_V1",
    [csb(["custody_audit_raw_by_ref", audit_ref], audit_indented)])
rec("RECEIPT", "receipt", [], "REJECT", "AUDIT_RAW_NOT_CANONICAL_V1",
    [csb(["custody_audit_raw_by_ref", audit_ref], audit_indented)])
rec("MANIFEST", "manifest", [s(["audit_entry_byte_length"], audit_pin_len),
    s(["audit_entry_sha256"], audit_pin_sha),
    resign("manifest_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.manifest.v1")],
    "REJECT", "AUDIT_RAW_NOT_CANONICAL_V1",
    [csb(["custody_audit_raw_by_ref", audit_ref], audit_indented)])
rec("PROOF", "proof", [s(["artifact_pins", "audit_entry_byte_length"], audit_pin_len),
    s(["artifact_pins", "audit_entry_sha256"], audit_pin_sha)], "REJECT", "AUDIT_RAW_NOT_CANONICAL_V1",
    [csb(["custody_audit_raw_by_ref", audit_ref], audit_indented)])
rec("JOURNAL", "journal_r5", [s(["artifact_pins", "audit_entry_byte_length"], audit_pin_len),
    s(["artifact_pins", "audit_entry_sha256"], audit_pin_sha)], "REJECT", "AUDIT_RAW_NOT_CANONICAL_V1",
    [csb(["custody_audit_raw_by_ref", audit_ref], audit_indented)])
rec("MIGRATION", "migration", [s(["audit_entry_byte_length"], audit_pin_len),
    s(["audit_entry_sha256"], audit_pin_sha),
    s(["artifact_pins", "audit_entry_byte_length"], audit_pin_len),
    s(["artifact_pins", "audit_entry_sha256"], audit_pin_sha)], "REJECT", "AUDIT_RAW_NOT_CANONICAL_V1",
    [csb(["custody_audit_raw_by_ref", audit_ref], audit_indented)])
retirement_record, retirement_audit, _ = c.retirement()
retirement_audit_indented = (json.dumps(retirement_audit, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
rec("RETIREMENT", "retire", [], "REJECT", "AUDIT_RAW_NOT_CANONICAL_V1",
    [csb(["audit_raw_by_ref", retirement_record["audit_entry_ref_token"]], retirement_audit_indented)])
recovery_claim, recovery_record, recovery_entries, recovery_audit_obj, _ = c.recovery_pair()
recovery_audit_indented = (json.dumps(recovery_audit_obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
rec("RECOVERY", "recovery_record", [], "REJECT", "AUDIT_RAW_NOT_CANONICAL_V1",
    [csb(["audit_raw_by_ref", recovery_record["audit_entry_ref_token"]], recovery_audit_indented)])
rec("RECOVERY", "recovery_claim", [], "REJECT", "AUDIT_RAW_NOT_CANONICAL_V1",
    [csb(["audit_raw_by_ref", recovery_record["audit_entry_ref_token"]], recovery_audit_indented)])

# v0.4.5 QA-V044-HOLD-01: generic top-level closed-schema and forbidden-key
# matrix across all 25 record types, plus representative nested-object probes.
ACCEPT_FIXTURE_BY_TYPE = {
    "owner_trusted_backup_registry": "registry",
    "owner_trusted_backup_manifest": "manifest",
    "owner_trusted_backup_logical_payload": "logical_pre",
    "owner_trusted_backup_wrapped_payload": "wrapped",
    "owner_trusted_backup_creation_receipt": "receipt",
    "artifact_copy_pin": "copy_pin",
    "artifact_pins": "artifact_pins",
    "durability_observation": "durability",
    "owner_backup_key_custody_evidence": "custody",
    "owner_trusted_backup_compiled_pin": "compiled_pin",
    "owner_backup_build_input_manifest": "build_input",
    "owner_trusted_backup_custody_audit_entry": "audit_1",
    "owner_pre_r1_authorization_decision": "decision",
    "owner_authorization_nonce_ledger_entry": "nonce_1",
    "authorization_decision_use_record": "state_use",
    "local_operator_authorization_evidence": "local_auth",
    "pre_r1_key_upgrade_proof": "proof",
    "trust_consumption_record": "consumption_proof",
    "protected_pre_r1_key_upgrade_journal": "journal_r5",
    "migration_backup_evidence": "migration",
    "owner_backup_lineage_entry": "lineage_1",
    "owner_trusted_backup_retirement_record": "retire",
    "owner_trusted_backup_recovery_record": "recovery_record",
    "owner_backup_recovery_nonce_ledger_entry": "recovery_claim",
    "protected_result": "result",
}
GENERIC_FORBIDDEN = {
    "unexpected_extra_field": 1,
    "authorization_evidence_byte_length": 1,
    "authorization_evidence_sha256": "0" * 64,
    "durable_copies": [],
    "automatic_recovery": True,
    "old_proof_reconstruction": True,
    "consumption_release_on_recovery": True,
}
for record_type, fixture_name in sorted(ACCEPT_FIXTURE_BY_TYPE.items()):
    for forbidden_key, value in GENERIC_FORBIDDEN.items():
        rec("CLOSED_SCHEMA", fixture_name, [s([forbidden_key], value)], "REJECT", "SCHEMA_INVALID")

for fixture_name, path, value in [
    ("registry", ["entries", 0, "authorization_evidence_sha256"], "0" * 64),
    ("manifest", ["artifact_copy_pins", 0, "old_proof_reconstruction"], True),
    ("receipt", ["durability_observations", 0, "automatic_recovery"], True),
    ("artifact_pins", ["artifact_copy_pins", 0, "durable_copies"], []),
    ("artifact_pins", ["artifact_copy_pins", 0, "unexpected_nested_extra_field"], 1),
    ("compiled_pin", ["allowed_source_anchors", 0, "unexpected_nested_extra_field"], 1),
    ("build_input", ["source_tree_inventory", 0, "durable_copies"], []),
    ("proof", ["artifact_pins", "artifact_copy_pins", 0, "consumption_release_on_recovery"], True),
    ("journal_r5", ["planned_old_outputs", 0, "authorization_evidence_byte_length"], 1),
    ("migration", ["artifact_pins", "artifact_copy_pins", 0, "old_proof_reconstruction"], True),
]:
    rec("CLOSED_SCHEMA", fixture_name, [s(path, value)], "REJECT", "SCHEMA_INVALID")

output = {
    "kind": "TEST_ONLY_EXECUTABLE_VECTOR_DATA_V045",
    "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5",
    "format": "Named deterministic synthetic fixture plus exact ordered record/context mutation recipes; runner executes every declared assertion and reason.",
    "counts": {"total": len(ROWS), "accept": sum(r["expected"] == "ACCEPT" for r in ROWS),
               "reject": sum(r["expected"] == "REJECT" for r in ROWS)},
    "not_run": ["real cryptography/providers/ACL/durability/runtime/A74"],
    "vectors": ROWS,
}
OUT.write_text(json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"wrote": str(OUT.relative_to(ROOT)), "counts": output["counts"]}))
