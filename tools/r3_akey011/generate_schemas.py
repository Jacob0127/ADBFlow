#!/usr/bin/env python3
"""Generate the closed JSON Schema 2020-12 bundle for candidate v0.4.0."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.1.schema.json"
CONTRACT = "adbflow-phase1-v2-hardened-r3"
VERSION = "2.3"
TOOL = "r3"
UUID = r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
HEX64 = r"^[0-9a-f]{64}$"
SHA1 = r"^[0-9a-f]{40}$"
TIME = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}Z$"
SID = r"^S-1-5-21-[0-9]+-[0-9]+-[0-9]+-[0-9]+$"
B64URL = r"^[A-Za-z0-9_-]+$"
U = "[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"

def ref(name: str) -> dict[str, str]:
    return {"$ref": f"#/$defs/{name}"}

def const(value: Any) -> dict[str, Any]:
    return {"const": value}

def enum(*values: str) -> dict[str, Any]:
    return {"enum": list(values)}

def array(items: Any, *, minimum: int | None = None, maximum: int | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"type": "array", "items": items}
    if minimum is not None:
        result["minItems"] = minimum
    if maximum is not None:
        result["maxItems"] = maximum
    if minimum is not None and minimum > 1:
        result["uniqueItems"] = True
    return result

def nullable(schema: Any) -> dict[str, Any]:
    return {"oneOf": [schema, {"type": "null"}]}

def obj(properties: dict[str, Any], *, required: list[str] | None = None) -> dict[str, Any]:
    return {"type": "object", "properties": properties,
            "required": list(properties) if required is None else required,
            "additionalProperties": False}

defs: dict[str, Any] = {}
def add(name: str, schema: dict[str, Any]) -> None:
    defs[name] = schema

def common(record_type: str, *, tool_id: str | None = None) -> dict[str, Any]:
    data = {"record_type": const(record_type), "schema_version": const(VERSION), "contract_id": const(CONTRACT)}
    if tool_id:
        data["tool_id"] = const(tool_id)
        data["tool_version"] = const(TOOL)
    return data

# Primitive definitions. Structural DER/base64url/SPKI rules that regex alone
# cannot express are also executable in canonical.py.
add("T_UUID", {"type": "string", "pattern": UUID})
add("T_HEX64", {"type": "string", "pattern": HEX64})
add("T_SHA1", {"type": "string", "pattern": SHA1})
add("T_TIME", {"type": "string", "pattern": TIME})
add("T_SID", {"type": "string", "pattern": SID})
add("T_LEN", {"type": "integer", "minimum": 0})
add("T_POS_INT", {"type": "integer", "minimum": 1})
add("T_B64URL_BYTES", {"type": "string", "pattern": B64URL, "minLength": 2, "contentEncoding": "base64url"})
add("T_B64URL12", {"type": "string", "pattern": B64URL, "minLength": 16, "maxLength": 16, "contentEncoding": "base64url"})
add("T_B64URL16", {"type": "string", "pattern": B64URL, "minLength": 22, "maxLength": 22, "contentEncoding": "base64url"})
add("T_B64URL32", {"type": "string", "pattern": B64URL, "minLength": 43, "maxLength": 43, "contentEncoding": "base64url"})
add("T_B64URL384", {"type": "string", "pattern": B64URL, "minLength": 512, "maxLength": 512, "contentEncoding": "base64url"})
add("T_SIG_DER_B64URL", {"type": "string", "pattern": B64URL, "minLength": 11, "maxLength": 96,
    "contentEncoding": "base64url", "x-adbflow-der-profile": "single canonical DER ECDSA-Sig-Value; two positive minimal INTEGERs r,s in 1..n-1 for P-256"})
add("T_EC_P256_SPKI_B64URL", {"type": "string", "pattern": B64URL, "contentEncoding": "base64url", "x-adbflow-der-spki": "id-ecPublicKey/secp256r1, 65-byte uncompressed point on P-256"})
add("T_RSA3072_SPKI_B64URL", {"type": "string", "pattern": B64URL, "contentEncoding": "base64url", "x-adbflow-der-spki": "rsaEncryption,NULL,3072-bit modulus,65537"})
add("T_VOLUME", {"type": "string", "pattern": rf"^r3vol:{U}$"})
add("T_RELROOT", {"type": "string", "minLength": 1, "maxLength": 519, "x-adbflow-rule": "T_RELROOT_V04_ASCII_RESERVED"})
add("T_AUDIT_REF", {"type": "string", "pattern": rf"^r3audit:{U}$"})

def record(name: str, properties: dict[str, Any], *, required: list[str] | None = None, extra: list[dict[str, Any]] | None = None) -> None:
    schema = obj(properties, required=required)
    if extra:
        schema["allOf"] = extra
    add(name, schema)

RULE_POLICY = const("OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1")
PROFILE = const("OWNER_APPROVED_WRAPPED_MEDIUM_V1")
WRAP_ID = const("OWNER_CNG_PROTECTED_PAYLOAD_V1")
WRAP_VER = const("1.0")
WRAP_ALG = const("RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1")
RETENTION = const("OWNER_OFFLINE_AUDITED_RETENTION_V1")

def pre_props() -> dict[str, Any]:
    return {"key_byte_length": const(32), "key_sha256": ref("T_HEX64"),
        "canonical_device_key_internal": ref("T_HEX64"), "expected_device_ref": ref("T_HEX64"),
        "expected_existing_keyed_alias": {"type": "string", "pattern": r"^device-[0-9a-f]{10}$"},
        "expected_existing_keyed_masked_serial": {"type": "string", "pattern": r"^\[REDACTED_HMAC_[0-9a-f]{16}\]$"},
        "display_domain_version": const("OWNER_TRUSTED_BACKUP_DISPLAY_V1"),
        "display_formula_version": const("OWNER_TRUSTED_BACKUP_DISPLAY_V1")}

def legacy_props() -> dict[str, Any]:
    return {"source_intent_id": ref("T_UUID"), "source_record_type": enum("pending_write_intent", "frozen_90c_runtime_intent_v1"),
        "source_contract_id": {"type": "string", "minLength": 1}, "source_schema_version": enum("1.0", "2.0")}

PRE = set(pre_props())
LEG = set(legacy_props())
manifest = {
    **common("owner_trusted_backup_manifest", tool_id="adbflow.protected.owner_trusted_backup_manifest"),
    "backup_fact_id": ref("T_UUID"), "archive_fact_id": ref("T_UUID"),
    "backup_purpose": enum("PRE_R1_KEY_UPGRADE", "LEGACY_90C_MIGRATION"),
    "subject_kind": enum("PRE_R1_KEY_WITHOUT_VERIFIER", "LEGACY_90C_MIGRATION"),
    "manifest_generated_at": ref("T_TIME"), "owner_actor_binding_digest": ref("T_HEX64"),
    "owner_source_anchor_id": ref("T_UUID"), "owner_source_binding_digest": ref("T_HEX64"),
    "owner_trust_registry_id": ref("T_UUID"), "owner_trust_registry_byte_length": ref("T_POS_INT"),
    "owner_trust_registry_sha256": ref("T_HEX64"), "owner_source_key_id": ref("T_HEX64"),
    "signature_algorithm": const("ECDSA_P256_SHA256_DER"), "manifest_signature_b64url": ref("T_SIG_DER_B64URL"),
    "subject_contract_id": {"type": "string", "minLength": 1}, "subject_schema_version": {"type": "string", "minLength": 1},
    "subject_original_byte_length": ref("T_POS_INT"), "subject_original_sha256": ref("T_HEX64"),
    "logical_payload_format": const("OWNER_TRUSTED_BACKUP_LOGICAL_PAYLOAD_V1"),
    "logical_payload_byte_length": ref("T_POS_INT"), "logical_payload_sha256": ref("T_HEX64"),
    "stored_payload_byte_length": ref("T_POS_INT"), "stored_payload_sha256": ref("T_HEX64"),
    "storage_protection_profile": PROFILE, "backup_source_role": const("OWNER_CUSTODY_READ_ONLY_BACKUP"),
    "bundle_ref_token": {"type": "string", "pattern": rf"^r3backup:{U}:stored-payload$"},
    "creation_receipt_ref_token": {"type": "string", "pattern": rf"^r3backup:{U}:creation-receipt$"},
    "creation_receipt_byte_length": ref("T_POS_INT"), "creation_receipt_sha256": ref("T_HEX64"),
    "wrapping_profile_id": WRAP_ID, "wrapping_profile_version": WRAP_VER, "wrapping_algorithm": WRAP_ALG,
    "owner_wrap_key_id": ref("T_HEX64"), "ceremony_id": ref("T_UUID"), "ceremony_nonce": ref("T_B64URL32"),
    "ceremony_sequence": ref("T_POS_INT"), "source_snapshot_at": ref("T_TIME"), "durable_copy_generation": ref("T_POS_INT"),
    "backup_policy_id": const("OWNER_TRUSTED_BACKUP_POLICY_V1"), "backup_policy_version": const("1.0"),
    "source_cutoff_policy_version": const("OWNER_TRUSTED_BACKUP_SOURCE_CUTOFF_V1"),
    "audit_entry_ref_token": ref("T_AUDIT_REF"), "audit_entry_byte_length": ref("T_POS_INT"), "audit_entry_sha256": ref("T_HEX64"),
    "backup_lineage_id": ref("T_UUID"), "backup_rotation_generation": ref("T_POS_INT"),
    "previous_backup_fact_id": nullable(ref("T_UUID")), "previous_backup_manifest_sha256": nullable(ref("T_HEX64")),
    "minimum_independent_copies": const(2), "artifact_copy_pins": array(ref("artifact_copy_pin"), minimum=2),
    "copy_set_digest": ref("T_HEX64"), "retention_policy_id": RETENTION, "retention_not_before": ref("T_TIME"),
    "retire_requires_owner_confirmation": const(True), "destruction_authority": const("OWNER_OFFLINE_AUDITED_DESTRUCTION_ONLY"),
    "owner_recovery_policy": RULE_POLICY, "never_public": const(True), **pre_props(), **legacy_props(),
}
record("owner_trusted_backup_manifest", manifest, required=sorted(set(manifest) - PRE - LEG), extra=[
    {"if": {"properties": {"backup_purpose": const("PRE_R1_KEY_UPGRADE")}, "required": ["backup_purpose"]},
     "then": {"required": sorted(PRE), "properties": {"subject_kind": const("PRE_R1_KEY_WITHOUT_VERIFIER")},
              "allOf": [{"not": {"anyOf": [{"required": [field]} for field in sorted(LEG)]}}]}},
    {"if": {"properties": {"backup_purpose": const("LEGACY_90C_MIGRATION")}, "required": ["backup_purpose"]},
     "then": {"required": sorted(LEG), "properties": {"subject_kind": const("LEGACY_90C_MIGRATION")},
              "allOf": [{"not": {"anyOf": [{"required": [field]} for field in sorted(PRE)]}}]}},
])

logical = {**common("owner_trusted_backup_logical_payload"), "backup_fact_id": ref("T_UUID"),
    "backup_purpose": enum("PRE_R1_KEY_UPGRADE", "LEGACY_90C_MIGRATION"), "subject_original_byte_length": ref("T_POS_INT"),
    "subject_original_sha256": ref("T_HEX64"), "never_public": const(True)}
record("logical_payload_pre_r1", {**logical, "backup_purpose": const("PRE_R1_KEY_UPGRADE"), "key_byte_length": const(32), "key_material_b64url": ref("T_B64URL32"), "key_sha256": ref("T_HEX64")})
record("logical_payload_legacy", {**logical, "backup_purpose": const("LEGACY_90C_MIGRATION"), "legacy_raw_b64url": ref("T_B64URL_BYTES")})
add("owner_trusted_backup_logical_payload", {"oneOf": [ref("logical_payload_pre_r1"), ref("logical_payload_legacy")]})

record("owner_trusted_backup_wrapped_payload", {
    **common("owner_trusted_backup_wrapped_payload"), "backup_fact_id": ref("T_UUID"), "archive_fact_id": ref("T_UUID"),
    "backup_purpose": enum("PRE_R1_KEY_UPGRADE", "LEGACY_90C_MIGRATION"), "storage_protection_profile": PROFILE,
    "wrapping_profile_id": WRAP_ID, "wrapping_profile_version": WRAP_VER, "wrapping_algorithm": WRAP_ALG,
    "owner_wrap_key_id": ref("T_HEX64"), "nonce_b64url": ref("T_B64URL12"), "wrapped_dek_b64url": ref("T_B64URL384"),
    "ciphertext_b64url": ref("T_B64URL_BYTES"), "tag_b64url": ref("T_B64URL16"),
    "logical_payload_byte_length": ref("T_POS_INT"), "logical_payload_sha256": ref("T_HEX64"),
    "stored_payload_format": const("OWNER_WRAPPED_BACKUP_PAYLOAD_V1"), "never_public": const(True)})

record("durability_observation", {"copy_id": ref("T_UUID"), "volume_or_medium_token": ref("T_VOLUME"),
    "payload_write_completed": {"type": "boolean"}, "payload_file_fsync_observed": {"type": "boolean"},
    "directory_metadata_flush_observed": {"type": "boolean"}, "reopen_read_byte_length": ref("T_LEN"),
    "reopen_read_sha256": ref("T_HEX64"), "reopen_identity_match": {"type": "boolean"}, "medium_profile": PROFILE})

record("artifact_copy_pin", {"copy_id": ref("T_UUID"), "copy_role": enum("PRIMARY", "SECONDARY_REDUNDANT"),
    "volume_or_medium_token": ref("T_VOLUME"),
    "manifest_ref_token": {"type": "string", "pattern": rf"^r3backup-copy:{U}:{U}:manifest$"},
    "creation_receipt_ref_token": {"type": "string", "pattern": rf"^r3backup-copy:{U}:{U}:creation-receipt$"},
    "stored_payload_ref_token": {"type": "string", "pattern": rf"^r3backup-copy:{U}:{U}:stored-payload$"},
    "copy_audit_entry_ref_token": {"type": "string", "pattern": rf"^r3backup-copy:{U}:{U}:audit-entry$"},
    "custody_audit_entry_ref_token": ref("T_AUDIT_REF"), "stored_payload_byte_length": ref("T_POS_INT"),
    "stored_payload_sha256": ref("T_HEX64")})

record("artifact_pins", {"wrapped_payload_profile_id": WRAP_ID, "wrapped_payload_profile_version": WRAP_VER,
    "wrapped_payload_algorithm": WRAP_ALG, "owner_wrap_key_id": ref("T_HEX64"),
    "owner_wrap_public_key_der_spki_b64url": ref("T_RSA3072_SPKI_B64URL"),
    "artifact_copy_pins": array(ref("artifact_copy_pin"), minimum=2), "copy_set_digest": ref("T_HEX64"),
    "custody_audit_entry_ref_token": ref("T_AUDIT_REF"), "audit_entry_byte_length": ref("T_POS_INT"),
    "audit_entry_sha256": ref("T_HEX64"), "lineage_entry_ref_token": {"type": "string", "pattern": rf"^r3lineage:{U}:{U}$"},
    "lineage_entry_byte_length": ref("T_POS_INT"), "lineage_entry_sha256": ref("T_HEX64"),
    "owner_admin_key_id": ref("T_HEX64"), "owner_trust_registry_signature_sha256": ref("T_HEX64")})

receipt = {
    **common("owner_trusted_backup_creation_receipt", tool_id="adbflow.protected.owner_trusted_backup_writer"),
    "receipt_id": ref("T_UUID"), "backup_fact_id": ref("T_UUID"), "archive_fact_id": ref("T_UUID"),
    "backup_purpose": enum("PRE_R1_KEY_UPGRADE", "LEGACY_90C_MIGRATION"),
    "subject_kind": enum("PRE_R1_KEY_WITHOUT_VERIFIER", "LEGACY_90C_MIGRATION"),
    "subject_contract_id": {"type": "string", "minLength": 1}, "subject_schema_version": {"type": "string", "minLength": 1},
    "subject_original_byte_length": ref("T_POS_INT"), "subject_original_sha256": ref("T_HEX64"),
    "owner_actor_binding_digest": ref("T_HEX64"), "owner_source_anchor_id": ref("T_UUID"),
    "owner_source_binding_digest": ref("T_HEX64"), "owner_source_key_id": ref("T_HEX64"),
    "signature_algorithm": const("ECDSA_P256_SHA256_DER"), "created_at": ref("T_TIME"),
    "source_snapshot_at": ref("T_TIME"), "payload_write_completed_at": ref("T_TIME"),
    "logical_payload_byte_length": ref("T_POS_INT"), "logical_payload_sha256": ref("T_HEX64"),
    "stored_payload_byte_length": ref("T_POS_INT"), "stored_payload_sha256": ref("T_HEX64"),
    "storage_protection_profile": PROFILE, "wrapping_profile_id": WRAP_ID, "wrapping_profile_version": WRAP_VER,
    "wrapping_algorithm": WRAP_ALG, "owner_wrap_key_id": ref("T_HEX64"), "ceremony_id": ref("T_UUID"),
    "ceremony_nonce": ref("T_B64URL32"), "ceremony_sequence": ref("T_POS_INT"),
    "audit_ledger_role": const("OWNER_BACKUP_SOURCE_CUSTODY_AUDIT_LEDGER"),
    "previous_audit_entry_sha256": nullable(ref("T_HEX64")),
    "durability_observations": array(ref("durability_observation"), minimum=2),
    "backup_lineage_id": ref("T_UUID"), "backup_rotation_generation": ref("T_POS_INT"),
    "previous_backup_fact_id": nullable(ref("T_UUID")), "previous_backup_manifest_sha256": nullable(ref("T_HEX64")),
    "minimum_independent_copies": const(2), "artifact_copy_pins": array(ref("artifact_copy_pin"), minimum=2),
    "copy_set_digest": ref("T_HEX64"), "retention_policy_id": RETENTION, "retention_not_before": ref("T_TIME"),
    "retire_requires_owner_confirmation": const(True), "destruction_authority": const("OWNER_OFFLINE_AUDITED_DESTRUCTION_ONLY"),
    "owner_recovery_policy": RULE_POLICY, "owner_source_signature_b64url": ref("T_SIG_DER_B64URL"), "never_public": const(True),
}
record("owner_trusted_backup_creation_receipt", receipt, extra=[
    {"if": {"properties": {"backup_purpose": const("PRE_R1_KEY_UPGRADE")}, "required": ["backup_purpose"]},
     "then": {"properties": {"subject_kind": const("PRE_R1_KEY_WITHOUT_VERIFIER")}}},
    {"if": {"properties": {"backup_purpose": const("LEGACY_90C_MIGRATION")}, "required": ["backup_purpose"]},
     "then": {"properties": {"subject_kind": const("LEGACY_90C_MIGRATION")}}},
])

# Four closed registry roles.
COMMON_ENTRY = {"anchor_id": ref("T_UUID"), "owner_actor_binding_digest": ref("T_HEX64"),
    "owner_principal_id": ref("T_SID"), "allowed_actor_kind": const("STATE_ROOT_OWNER"),
    "allowed_authorization_source": const("REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP"), "qa_harness_ref": {"type": "null"},
    "active_from": ref("T_TIME"), "active_until": ref("T_TIME"), "status": enum("ACTIVE", "RETIRED"),
    "anchor_binding_digest": ref("T_HEX64"), "never_public": const(True)}
record("registry_entry_issuer", {**COMMON_ENTRY, "anchor_kind": const("ISSUER"),
    "issuer_role": const("PRE_R1_KEY_UPGRADE_ISSUER"), "owner_source_key_id": {"type": "null"},
    "owner_source_key_der_spki_b64url": {"type": "null"}, "owner_admin_key_id": {"type": "null"},
    "owner_admin_key_der_spki_b64url": {"type": "null"}, "owner_wrap_key_id": {"type": "null"},
    "owner_wrap_public_key_der_spki_b64url": {"type": "null"}, "signature_algorithm": {"type": "null"},
    "wrapping_algorithm": {"type": "null"}, "key_usage": {"type": "null"}, "key_protection_profile": {"type": "null"},
    "private_key_exportable": {"type": "null"}, "private_key_readable_by_runtime": {"type": "null"},
    "custody_evidence_id": {"type": "null"}, "custody_evidence_byte_length": {"type": "null"}, "custody_evidence_sha256": {"type": "null"}})
record("registry_entry_backup_source", {**COMMON_ENTRY, "anchor_kind": const("BACKUP_SOURCE"),
    "owner_source_key_id": ref("T_HEX64"), "owner_source_key_der_spki_b64url": ref("T_EC_P256_SPKI_B64URL"),
    "signature_algorithm": const("ECDSA_P256_SHA256_DER"),
    "key_usage": const("BACKUP_SOURCE_MANIFEST_RECEIPT_SIGNING_ONLY"),
    "key_protection_profile": enum("WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"),
    "private_key_exportable": const(False), "private_key_readable_by_runtime": const(False),
    "custody_evidence_id": ref("T_UUID"), "custody_evidence_byte_length": ref("T_POS_INT"), "custody_evidence_sha256": ref("T_HEX64")})
record("registry_entry_owner_admin", {**COMMON_ENTRY, "anchor_kind": const("OWNER_ADMIN"),
    "owner_admin_key_id": ref("T_HEX64"), "owner_admin_key_der_spki_b64url": ref("T_EC_P256_SPKI_B64URL"),
    "signature_algorithm": const("ECDSA_P256_SHA256_DER"), "key_usage": const("OWNER_ADMIN_REGISTRY_AND_CEREMONY_SIGNING_ONLY"),
    "key_protection_profile": enum("WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"),
    "private_key_exportable": const(False), "private_key_readable_by_runtime": const(False),
    "custody_evidence_id": ref("T_UUID"), "custody_evidence_byte_length": ref("T_POS_INT"), "custody_evidence_sha256": ref("T_HEX64")})
record("registry_entry_wrap_key", {**COMMON_ENTRY, "anchor_kind": const("WRAP_KEY"),
    "owner_wrap_key_id": ref("T_HEX64"), "owner_wrap_public_key_der_spki_b64url": ref("T_RSA3072_SPKI_B64URL"),
    "wrapping_algorithm": WRAP_ALG, "signature_algorithm": {"type": "null"}, "key_usage": const("WRAP_KEY_DEK_UNWRAP_ONLY"),
    "key_protection_profile": enum("WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"),
    "private_key_exportable": const(False), "private_key_readable_by_runtime": const(False),
    "custody_evidence_id": ref("T_UUID"), "custody_evidence_byte_length": ref("T_POS_INT"), "custody_evidence_sha256": ref("T_HEX64")})
add("registry_entry", {"oneOf": [ref("registry_entry_issuer"), ref("registry_entry_backup_source"),
    ref("registry_entry_owner_admin"), ref("registry_entry_wrap_key")]})

record("owner_trusted_backup_registry", {
    **common("owner_trusted_backup_registry"), "registry_id": ref("T_UUID"), "registry_generation": ref("T_POS_INT"),
    "configured_at": ref("T_TIME"), "configured_by": const("STATE_ROOT_OWNER"), "entries": array(ref("registry_entry"), minimum=1),
    "source_binding_digest": ref("T_HEX64"), "never_public": const(True), "owner_admin_key_id": ref("T_HEX64"),
    "owner_admin_public_key_der_spki_b64url": ref("T_EC_P256_SPKI_B64URL"),
    "registry_signature_algorithm": const("ECDSA_P256_SHA256_DER"), "registry_signature_b64url": ref("T_SIG_DER_B64URL")})

record("owner_backup_key_custody_evidence", {
    **common("owner_backup_key_custody_evidence"), "evidence_id": ref("T_UUID"), "key_id": ref("T_HEX64"),
    "key_role": enum("OWNER_ADMIN", "BACKUP_SOURCE", "WRAP_KEY"),
    "provider": enum("WINDOWS_CNG_NONEXPORTABLE", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE"),
    "provider_profile": enum("WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1", "WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"),
    "public_key_der_spki_sha256": ref("T_HEX64"), "private_key_exportable": const(False),
    "private_key_readable_by_runtime": const(False),
    "provider_attestation_type": enum("TPM_KEY_ATTESTATION", "WINDOWS_CNG_NONEXPORTABLE_POLICY", "APPROVED_SERVICE_ATTESTATION"),
    "provider_attestation_byte_length": ref("T_POS_INT"), "provider_attestation_sha256": ref("T_HEX64"),
    "issued_at": ref("T_TIME"), "valid_until": ref("T_TIME"), "never_public": const(True)})

record("owner_backup_source_root_descriptor", {
    "record_type": const("owner_backup_source_root_descriptor"), "schema_version": const("OWNER_PROTECTED_FIXED_LOCAL_BACKUP_ROOT_V1"),
    "contract_id": const(CONTRACT), "owner_backup_source_root_id": ref("T_UUID"),
    "owner_backup_source_root_profile": const("OWNER_PROTECTED_FIXED_LOCAL_BACKUP_ROOT_V1"),
    "owner_backup_source_fixed_volume_token": ref("T_VOLUME"), "owner_backup_source_fixed_relative_root": ref("T_RELROOT"),
    "runtime_access": const("READ_ONLY"), "owner_acl_only": const(True), "independent_of_runtime_state_root": const(True),
    "minimum_independent_copies": const(2), "retention_policy_id": RETENTION, "owner_recovery_policy": RULE_POLICY,
    "never_public": const(True), "owner_admin_key_id": ref("T_HEX64"), "owner_admin_signature_b64url": ref("T_SIG_DER_B64URL")})

record("allowed_source_anchor", {"anchor_id": ref("T_UUID"), "anchor_binding_digest": ref("T_HEX64"), "owner_source_key_id": ref("T_HEX64")})
record("allowed_wrap_key", {"anchor_id": ref("T_UUID"), "anchor_binding_digest": ref("T_HEX64"),
    "owner_wrap_key_id": ref("T_HEX64"), "owner_wrap_public_key_der_spki_b64url": ref("T_RSA3072_SPKI_B64URL"),
    "key_protection_profile": enum("WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1")})

record("owner_trusted_backup_compiled_pin", {
    "schema_version": const("owner_trusted_backup_compiled_pin.v1"), "contract_id": const(CONTRACT),
    "owner_trust_registry_id": ref("T_UUID"), "owner_trust_registry_byte_length": ref("T_POS_INT"),
    "owner_trust_registry_sha256": ref("T_HEX64"), "fixed_config_root_id": const("WINDOWS_LOCALAPPDATA_ADBFLOW_TRUST_CONFIG_V1"),
    "fixed_config_root_relative_components": const(["AdbFlow", "trust-config"]), "relative_path": const("trust-anchors.registry.json"),
    "owner_backup_source_root_id": ref("T_UUID"), "owner_backup_source_root_descriptor_byte_length": ref("T_POS_INT"),
    "owner_backup_source_root_descriptor_sha256": ref("T_HEX64"), "owner_backup_source_fixed_volume_token": ref("T_VOLUME"),
    "owner_backup_source_fixed_relative_root": ref("T_RELROOT"), "owner_backup_source_root_binding_digest": ref("T_HEX64"),
    "owner_backup_source_policy_id": const("OWNER_TRUSTED_BACKUP_POLICY_V1"), "owner_backup_source_policy_version": const("1.0"),
    "allowed_purposes": const(["LEGACY_90C_MIGRATION", "PRE_R1_KEY_UPGRADE"]), "storage_protection_profile": PROFILE,
    "wrapping_profile_id": WRAP_ID, "wrapping_profile_version": WRAP_VER, "wrapping_algorithm": WRAP_ALG,
    "owner_admin_key_id": ref("T_HEX64"), "owner_admin_public_key_der_spki_b64url": ref("T_EC_P256_SPKI_B64URL"),
    "allowed_source_anchors": array(ref("allowed_source_anchor"), minimum=1),
    "allowed_wrap_keys": array(ref("allowed_wrap_key"), minimum=1), "owner_wrap_key_id": ref("T_HEX64"),
    "owner_wrap_public_key_der_spki_b64url": ref("T_RSA3072_SPKI_B64URL"),
    "allowed_copy_volume_tokens": array(ref("T_VOLUME"), minimum=2), "build_code_identity": ref("T_HEX64"),
    "deployment_binding_digest": ref("T_HEX64"), "owner_recovery_policy": RULE_POLICY})

record("build_inventory_row", {"relative_path": {"type": "string", "minLength": 1}, "byte_length": ref("T_LEN"), "sha256": ref("T_HEX64")})
record("owner_backup_build_input_manifest", {
    **common("owner_backup_build_input_manifest"), "source_commit": ref("T_SHA1"), "source_tree": ref("T_SHA1"),
    "source_tree_inventory": array(ref("build_inventory_row"), minimum=1),
    "build_recipe_id": const("ADBFLOW_OWNER_BACKUP_BUILD_V1"), "build_recipe_version": const("1.0"),
    "generated_pin_module_path": const("adbflow/_compiled_owner_backup_pin.py"),
    "generated_pin_module_byte_length": ref("T_POS_INT"), "generated_pin_module_sha256": ref("T_HEX64"),
    "pin_core_byte_length": ref("T_POS_INT"), "pin_core_sha256": ref("T_HEX64"),
    "build_code_identity": ref("T_HEX64"), "wheel_basename": {"type": "string", "pattern": r"^adbflow-[A-Za-z0-9._+!-]+-[A-Za-z0-9_.]+-[A-Za-z0-9_.]+-[A-Za-z0-9_.]+\.whl$"},
    "wheel_byte_length": ref("T_POS_INT"), "wheel_sha256": ref("T_HEX64")})

AUDIT_COMMON = {**common("owner_trusted_backup_custody_audit_entry"), "audit_entry_id": ref("T_UUID"),
    "audit_action": enum("BACKUP_CREATED", "RETIREMENT_RECORDED", "RECOVERY_RECORDED"),
    "owner_source_anchor_id": ref("T_UUID"), "owner_admin_key_id": ref("T_HEX64"), "ceremony_id": ref("T_UUID"),
    "ceremony_nonce": ref("T_B64URL32"), "ceremony_sequence": ref("T_POS_INT"), "audit_sequence": ref("T_POS_INT"),
    "previous_audit_entry_ref_token": nullable(ref("T_AUDIT_REF")), "previous_audit_entry_sha256": nullable(ref("T_HEX64")),
    "appended_at": ref("T_TIME"), "owner_admin_signature_b64url": ref("T_SIG_DER_B64URL"), "never_public": const(True)}
BACKUP_FIELDS = ["backup_fact_id", "archive_fact_id", "backup_lineage_id", "backup_rotation_generation", "creation_receipt_id",
    "creation_receipt_byte_length", "creation_receipt_sha256", "copy_set_digest", "artifact_copy_pins"]
RETIRE_FIELDS = ["retirement_id", "retirement_record_ref_token", "retirement_record_byte_length", "retirement_record_sha256"]
RECOVERY_FIELDS = ["recovery_id", "recovery_record_ref_token", "recovery_record_byte_length", "recovery_record_sha256"]
audit_props = {**AUDIT_COMMON,
    "backup_fact_id": ref("T_UUID"), "archive_fact_id": ref("T_UUID"), "backup_lineage_id": ref("T_UUID"),
    "backup_rotation_generation": ref("T_POS_INT"), "creation_receipt_id": ref("T_UUID"),
    "creation_receipt_byte_length": ref("T_POS_INT"), "creation_receipt_sha256": ref("T_HEX64"),
    "copy_set_digest": ref("T_HEX64"), "artifact_copy_pins": array(ref("artifact_copy_pin"), minimum=2),
    "retirement_id": ref("T_UUID"), "retirement_record_ref_token": {"type": "string", "pattern": rf"^r3retire:{U}$"},
    "retirement_record_byte_length": ref("T_POS_INT"), "retirement_record_sha256": ref("T_HEX64"),
    "recovery_id": ref("T_UUID"), "recovery_record_ref_token": {"type": "string", "pattern": rf"^r3recovery:{U}$"},
    "recovery_record_byte_length": ref("T_POS_INT"), "recovery_record_sha256": ref("T_HEX64")}
def forbid(fields: list[str]) -> dict[str, Any]:
    return {"not": {"anyOf": [{"required": [field]} for field in fields]}}
record("owner_trusted_backup_custody_audit_entry", audit_props, required=sorted(AUDIT_COMMON), extra=[
    {"if": {"properties": {"audit_action": const("BACKUP_CREATED")}, "required": ["audit_action"]},
     "then": {"required": BACKUP_FIELDS, "allOf": [forbid(RETIRE_FIELDS), forbid(RECOVERY_FIELDS)]}},
    {"if": {"properties": {"audit_action": const("RETIREMENT_RECORDED")}, "required": ["audit_action"]},
     "then": {"required": RETIRE_FIELDS, "allOf": [forbid(BACKUP_FIELDS), forbid(RECOVERY_FIELDS)]}},
    {"if": {"properties": {"audit_action": const("RECOVERY_RECORDED")}, "required": ["audit_action"]},
     "then": {"required": RECOVERY_FIELDS, "allOf": [forbid(BACKUP_FIELDS), forbid(RETIRE_FIELDS)]}},
])

record("owner_pre_r1_authorization_decision", {
    **common("owner_pre_r1_authorization_decision"), "schema_version": const("owner_pre_r1_authorization_decision.v1"),
    "authorization_decision_id": ref("T_UUID"), "decision_nonce": ref("T_B64URL32"), "actor_kind": const("STATE_ROOT_OWNER"),
    "actor_binding_digest": ref("T_HEX64"), "state_root_binding_digest": ref("T_HEX64"),
    "installation_binding_digest": ref("T_HEX64"), "authorization_source": const("REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP"),
    "operation_scope": const("R1_KEY_COMMITMENT_UPGRADE"), "qa_harness_ref": {"type": "null"}, "single_transaction": const(True),
    "confirmation_text": const("CONFIRM_OWNER_PRE_R1_AUTHORIZATION_DECISION"), "issued_at": ref("T_TIME"),
    "expires_at": ref("T_TIME"), "never_public": const(True), "owner_admin_key_id": ref("T_HEX64"),
    "owner_admin_signature_b64url": ref("T_SIG_DER_B64URL")})

record("owner_authorization_nonce_ledger_entry", {
    **common("owner_authorization_nonce_ledger_entry"), "schema_version": const("owner_authorization_nonce_ledger_entry.v1"),
    "ledger_sequence": ref("T_POS_INT"), "authorization_decision_id": ref("T_UUID"), "decision_nonce_sha256": ref("T_HEX64"),
    "nonce_fingerprint": ref("T_HEX64"), "authorization_decision_token_sha256": ref("T_HEX64"),
    "owner_actor_binding_digest": ref("T_HEX64"), "authorization_source": const("REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP"),
    "operation_scope": const("R1_KEY_COMMITMENT_UPGRADE"), "owner_admin_key_id": ref("T_HEX64"), "recorded_at": ref("T_TIME"),
    "previous_ledger_entry_path": nullable({"type": "string", "pattern": r"^owner-authorization/nonces/[0-9a-f]{64}\.json$"}),
    "previous_ledger_entry_sha256": nullable(ref("T_HEX64")), "owner_admin_signature_b64url": ref("T_SIG_DER_B64URL"),
    "never_public": const(True)})

record("authorization_decision_use_record", {
    **common("authorization_decision_use_record"), "authorization_decision_token_sha256": ref("T_HEX64"),
    "authorization_decision_id": ref("T_UUID"), "authorization_record_id": ref("T_UUID"), "journal_id": ref("T_UUID"),
    "actor_binding_digest": ref("T_HEX64"), "state_root_binding_digest": ref("T_HEX64"),
    "installation_binding_digest": ref("T_HEX64"), "authority_epoch_state": enum("PINNED", "UNINITIALIZED_VERIFIED"),
    "authority_epoch_pin": nullable({"type": "integer", "minimum": 0}), "owner_admin_key_id": ref("T_HEX64"),
    "owner_trust_registry_id": ref("T_UUID"), "owner_trust_registry_sha256": ref("T_HEX64"),
    "used_at": ref("T_TIME"), "never_public": const(True)}, extra=[
    {"if": {"properties": {"authority_epoch_state": const("PINNED")}, "required": ["authority_epoch_state"]},
     "then": {"properties": {"authority_epoch_pin": {"type": "integer", "minimum": 0}}}},
    {"if": {"properties": {"authority_epoch_state": const("UNINITIALIZED_VERIFIED")}, "required": ["authority_epoch_state"]},
     "then": {"properties": {"authority_epoch_pin": {"type": "null"}}}}])

record("local_operator_authorization_evidence", {
    **common("local_operator_authorization_evidence"), "authorization_record_id": ref("T_UUID"),
    "operation_scope": const("R1_KEY_COMMITMENT_UPGRADE"), "actor_kind": const("STATE_ROOT_OWNER"),
    "actor_binding_digest": ref("T_HEX64"), "state_root_binding_digest": ref("T_HEX64"),
    "authorization_source": const("REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP"), "qa_harness_ref": {"type": "null"},
    "explicit_local_selection": const(True), "single_transaction": const(True),
    "authorization_decision_token_sha256": ref("T_HEX64"),
    "authorization_decision_ref_token": {"type": "string", "pattern": rf"^r3auth:{U}$"},
    "issued_at": ref("T_TIME"), "never_public": const(True), "actor_trust_anchor_id": ref("T_UUID"),
    "trust_anchor_registry_id": ref("T_UUID"), "trust_anchor_registry_byte_length": ref("T_POS_INT"),
    "trust_anchor_registry_sha256": ref("T_HEX64")})

record("pre_r1_key_upgrade_proof", {
    **common("pre_r1_key_upgrade_proof"), "proof_id": ref("T_UUID"), "proof_kind": const("TRUSTED_BACKUP_SOURCE"),
    "issuer_kind": const("STATE_ROOT_OWNER"), "issuer_binding_digest": ref("T_HEX64"),
    "actor_binding_digest": ref("T_HEX64"), "state_root_binding_digest": ref("T_HEX64"),
    "authorization_source": const("REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP"), "qa_harness_ref": {"type": "null"},
    "authorization_evidence_ref_token": {"type": "string", "pattern": rf"^r3auth-evidence:{U}$"},
    "authorization_evidence_record_byte_length": ref("T_POS_INT"), "authorization_evidence_record_sha256": ref("T_HEX64"),
    "authorization_decision_token_sha256": ref("T_HEX64"), "key_byte_length": const(32), "key_sha256": ref("T_HEX64"),
    "canonical_device_key_internal": ref("T_HEX64"), "expected_device_ref": ref("T_HEX64"),
    "expected_existing_keyed_alias": {"type": "string", "pattern": r"^device-[0-9a-f]{10}$"},
    "expected_existing_keyed_masked_serial": {"type": "string", "pattern": r"^\[REDACTED_HMAC_[0-9a-f]{16}\]$"},
    "display_domain_version": const("OWNER_TRUSTED_BACKUP_DISPLAY_V1"), "display_formula_version": const("OWNER_TRUSTED_BACKUP_DISPLAY_V1"),
    "backup_fact_id": ref("T_UUID"), "backup_purpose": const("PRE_R1_KEY_UPGRADE"),
    "backup_manifest_format": const("OWNER_TRUSTED_BACKUP_MANIFEST_V1"),
    "backup_manifest_ref_token": {"type": "string", "pattern": rf"^r3backup:{U}:manifest$"},
    "backup_manifest_byte_length": ref("T_POS_INT"), "backup_manifest_sha256": ref("T_HEX64"),
    "creation_receipt_ref_token": {"type": "string", "pattern": rf"^r3backup:{U}:creation-receipt$"},
    "creation_receipt_byte_length": ref("T_POS_INT"), "creation_receipt_sha256": ref("T_HEX64"),
    "logical_payload_byte_length": ref("T_POS_INT"), "logical_payload_sha256": ref("T_HEX64"),
    "stored_payload_byte_length": ref("T_POS_INT"), "stored_payload_sha256": ref("T_HEX64"),
    "owner_source_anchor_id": ref("T_UUID"), "owner_source_binding_digest": ref("T_HEX64"),
    "owner_source_key_id": ref("T_HEX64"), "owner_trust_registry_id": ref("T_UUID"),
    "owner_trust_registry_byte_length": ref("T_POS_INT"), "owner_trust_registry_sha256": ref("T_HEX64"),
    "issuer_anchor_id": ref("T_UUID"), "issuer_anchor_binding_digest": ref("T_HEX64"),
    "compiled_pin_sha256": ref("T_HEX64"), "deployment_binding_digest": ref("T_HEX64"),
    "ceremony_id": ref("T_UUID"), "ceremony_nonce": ref("T_B64URL32"), "ceremony_sequence": ref("T_POS_INT"),
    "source_snapshot_at": ref("T_TIME"), "source_cutoff_policy_version": const("OWNER_TRUSTED_BACKUP_SOURCE_CUTOFF_V1"),
    "verified_at": ref("T_TIME"), "not_after": ref("T_TIME"), "trusted_source_policy_id": const("OWNER_TRUSTED_BACKUP_PRE_R1_V1"),
    "trusted_source_policy_version": const("R3"), "verification_result": const("VERIFIED_OWNER_TRUSTED_BACKUP_MATCH"),
    "verification_tool_id": const("adbflow.protected.owner_trusted_backup_verify"), "verification_tool_version": const("R3"),
    "single_use": const(True), "never_public": const(True), "artifact_pins": ref("artifact_pins"),
    "owner_recovery_policy": RULE_POLICY})

consume_common = {
    **common("trust_consumption_record"), "consumption_event_id": ref("T_UUID"), "subject_id": ref("T_UUID"),
    "subject_raw_byte_length": ref("T_POS_INT"), "subject_raw_sha256": ref("T_HEX64"),
    "subject_digest_input": enum("EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256", "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256"),
    "journal_id": ref("T_UUID"), "operation_kind": enum("R1_KEY_COMMITMENT_UPGRADE", "LEGACY_2_0_MIGRATION"),
    "subject_kind": enum("PRE_R1_KEY_UPGRADE_PROOF", "MIGRATION_BACKUP_EVIDENCE"), "consumed_at": ref("T_TIME"),
    "actor_kind": const("STATE_ROOT_OWNER"), "actor_binding_digest": ref("T_HEX64"),
    "state_root_binding_digest": ref("T_HEX64"), "installation_binding_digest": ref("T_HEX64"),
    "qa_harness_ref": {"type": "null"}, "authorization_evidence_ref_token": {"type": "string", "pattern": rf"^r3auth-evidence:{U}$"},
    "authorization_evidence_record_byte_length": ref("T_POS_INT"), "authorization_evidence_record_sha256": ref("T_HEX64"),
    "authorization_decision_token_sha256": ref("T_HEX64"), "trust_anchor_registry_id": ref("T_UUID"),
    "trust_anchor_registry_byte_length": ref("T_POS_INT"), "trust_anchor_registry_sha256": ref("T_HEX64"),
    "actor_trust_anchor_id": ref("T_UUID"), "owner_source_anchor_id": ref("T_UUID"),
    "authority_epoch_state": enum("PINNED", "UNINITIALIZED_VERIFIED"),
    "authority_epoch_pin": nullable({"type": "integer", "minimum": 0}), "rollback_releases_consumption": const(False),
    "never_public": const(True)}
record("trust_consumption_record", consume_common, extra=[
    {"oneOf": [
        {"properties": {"subject_kind": const("PRE_R1_KEY_UPGRADE_PROOF"), "operation_kind": const("R1_KEY_COMMITMENT_UPGRADE"),
                        "subject_digest_input": const("EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256")}},
        {"properties": {"subject_kind": const("MIGRATION_BACKUP_EVIDENCE"), "operation_kind": const("LEGACY_2_0_MIGRATION"),
                        "subject_digest_input": const("EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256")}}]},
    {"if": {"properties": {"authority_epoch_state": const("PINNED")}, "required": ["authority_epoch_state"]},
     "then": {"properties": {"authority_epoch_pin": {"type": "integer", "minimum": 0}}}},
    {"if": {"properties": {"authority_epoch_state": const("UNINITIALIZED_VERIFIED")}, "required": ["authority_epoch_state"]},
     "then": {"properties": {"authority_epoch_pin": {"type": "null"}}}}])

record("previous_journal_pin", {"journal_id": ref("T_UUID"), "revision": ref("T_POS_INT"),
    "journal_revision_ref": {"type": "string", "pattern": rf"^auth/journal-revisions/{U}/[1-9][0-9]*-[0-9a-f]{{64}}\.json$"},
    "raw_byte_length": ref("T_POS_INT"), "raw_sha256": ref("T_HEX64")})

raw_pin_present = {"properties": {"presence": const("PRESENT")}, "required": ["output_ref", "raw_byte_length", "raw_sha256"]}
raw_pin_absent = {"properties": {"presence": const("ABSENT"), "output_ref": {"type": "null"},
    "raw_byte_length": {"type": "null"}, "raw_sha256": {"type": "null"}}}
record("r3_raw_output_pin", {"output_role": enum("AUTH_KEY", "AUTHORITY_VERIFIER", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"),
    "presence": enum("PRESENT", "ABSENT"), "output_ref": nullable({"type": "string", "minLength": 1}),
    "raw_byte_length": nullable(ref("T_POS_INT")), "raw_sha256": nullable(ref("T_HEX64")),
    "digest_input": const("EXACT_RAW_BYTES_SHA256_V1")}, extra=[{"oneOf": [raw_pin_present, raw_pin_absent]}])

journal = {
    **common("protected_pre_r1_key_upgrade_journal", tool_id="adbflow.protected.pre_r1_key_upgrade"),
    "journal_id": ref("T_UUID"), "upgrade_fact_id": ref("T_UUID"),
    "requested_action": enum("PRE_R1_UPGRADE", "RECOVER_PRE_R1_UPGRADE", "ROLLBACK_PRE_R1_UPGRADE"),
    "actor_kind": const("STATE_ROOT_OWNER"), "actor_binding_digest": ref("T_HEX64"),
    "state_root_binding_digest": ref("T_HEX64"), "installation_binding_digest": ref("T_HEX64"),
    "owner_source_anchor_id": ref("T_UUID"), "owner_source_binding_digest": ref("T_HEX64"),
    "issuer_anchor_id": ref("T_UUID"), "issuer_anchor_binding_digest": ref("T_HEX64"),
    "owner_trust_registry_id": ref("T_UUID"), "owner_trust_registry_byte_length": ref("T_POS_INT"),
    "owner_trust_registry_sha256": ref("T_HEX64"), "compiled_pin_sha256": ref("T_HEX64"),
    "deployment_binding_digest": ref("T_HEX64"), "epoch_state": enum("PINNED", "UNINITIALIZED_VERIFIED"),
    "epoch_pin": nullable({"type": "integer", "minimum": 0}),
    "authorization_evidence_ref_token": {"type": "string", "pattern": rf"^r3auth-evidence:{U}$"},
    "authorization_evidence_record_byte_length": ref("T_POS_INT"), "authorization_evidence_record_sha256": ref("T_HEX64"),
    "authorization_decision_token_sha256": ref("T_HEX64"), "backup_fact_id": ref("T_UUID"),
    "backup_purpose": const("PRE_R1_KEY_UPGRADE"),
    "backup_manifest_ref_token": {"type": "string", "pattern": rf"^r3backup:{U}:manifest$"},
    "backup_manifest_byte_length": ref("T_POS_INT"), "backup_manifest_sha256": ref("T_HEX64"),
    "creation_receipt_ref_token": {"type": "string", "pattern": rf"^r3backup:{U}:creation-receipt$"},
    "creation_receipt_byte_length": ref("T_POS_INT"), "creation_receipt_sha256": ref("T_HEX64"),
    "logical_payload_byte_length": ref("T_POS_INT"), "logical_payload_sha256": ref("T_HEX64"),
    "stored_payload_byte_length": ref("T_POS_INT"), "stored_payload_sha256": ref("T_HEX64"),
    "ceremony_id": ref("T_UUID"), "ceremony_nonce": ref("T_B64URL32"), "ceremony_sequence": ref("T_POS_INT"),
    "source_snapshot_at": ref("T_TIME"), "proof_id": ref("T_UUID"),
    "proof_ref_token": {"type": "string", "pattern": rf"^r3proof:{U}$"},
    "proof_raw_byte_length": ref("T_POS_INT"), "proof_sha256": ref("T_HEX64"),
    "key_path": const("auth/authority-map.key"), "key_byte_length": const(32), "key_sha256": ref("T_HEX64"),
    "observed_key_sha256": nullable(ref("T_HEX64")), "canonical_device_key_internal": ref("T_HEX64"),
    "expected_device_ref": ref("T_HEX64"), "expected_existing_keyed_alias": {"type": "string", "pattern": r"^device-[0-9a-f]{10}$"},
    "expected_existing_keyed_masked_serial": {"type": "string", "pattern": r"^\[REDACTED_HMAC_[0-9a-f]{16}\]$"},
    "display_domain_version": const("OWNER_TRUSTED_BACKUP_DISPLAY_V1"), "display_formula_version": const("OWNER_TRUSTED_BACKUP_DISPLAY_V1"),
    "verifier_path": const("auth/authority-map.commitment.json"), "planned_verifier_byte_length": ref("T_POS_INT"),
    "planned_verifier_sha256": ref("T_HEX64"), "observed_verifier_byte_length": nullable(ref("T_POS_INT")),
    "observed_verifier_sha256": nullable(ref("T_HEX64")),
    "consumption_binding_state": enum("PLANNED_BEFORE_CONSUMPTION", "CONSUMPTION_WRITE_PENDING", "CONSUMPTION_AUTHORED"),
    "planned_consumption_event_id": ref("T_UUID"),
    "planned_consumption_ref": {"type": "string", "pattern": rf"^r3consumption:{U}$"},
    "planned_consumption_byte_length": ref("T_POS_INT"), "planned_consumption_sha256": ref("T_HEX64"),
    "planned_consumption_digest_input": const("EXACT_COMMITTED_CONSUMPTION_JSON_V1_BYTES_SHA256"),
    "authored_consumption_event_id": nullable(ref("T_UUID")),
    "authored_consumption_ref": nullable({"type": "string", "pattern": rf"^r3consumption:{U}$"}),
    "authored_consumption_byte_length": nullable(ref("T_POS_INT")), "authored_consumption_sha256": nullable(ref("T_HEX64")),
    "backup_consumed_at": nullable(ref("T_TIME")),
    "phase": enum("PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED", "CONSUMPTION_WRITE_PENDING",
        "CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED",
        "COMPLETED", "ROLLBACK_REQUIRED", "ROLLED_BACK"),
    "rollback_step": enum("NONE", "ROLLBACK_PLAN_PERSISTED", "ROLLBACK_VERIFIER_ABSENT_VERIFIED", "ROLLBACK_FACTS_VERIFIED"),
    "revision": ref("T_POS_INT"), "previous_journal_pin": nullable(ref("previous_journal_pin")),
    "journal_revision_ref": {"type": "string", "pattern": rf"^auth/journal-revisions/{U}/[1-9][0-9]*-[0-9a-f]{{64}}\.json$"},
    "planned_transition_id": ref("T_HEX64"), "planned_old_outputs": array(ref("r3_raw_output_pin"), minimum=4, maximum=4),
    "planned_new_outputs": array(ref("r3_raw_output_pin"), minimum=4, maximum=4), "created_at": ref("T_TIME"),
    "updated_at": ref("T_TIME"), "never_public": const(True), "artifact_pins": ref("artifact_pins"),
    "owner_recovery_policy": RULE_POLICY}
add("protected_pre_r1_key_upgrade_journal", {**obj(journal), "allOf": [
    {"if": {"properties": {"consumption_binding_state": const("CONSUMPTION_AUTHORED")}, "required": ["consumption_binding_state"]},
     "then": {"required": ["authored_consumption_event_id", "authored_consumption_ref", "authored_consumption_byte_length",
                            "authored_consumption_sha256", "backup_consumed_at"]}},
    {"if": {"properties": {"consumption_binding_state": enum("PLANNED_BEFORE_CONSUMPTION", "CONSUMPTION_WRITE_PENDING")},
             "required": ["consumption_binding_state"]},
     "then": {"properties": {"authored_consumption_event_id": {"type": "null"}, "authored_consumption_ref": {"type": "null"},
                              "authored_consumption_byte_length": {"type": "null"}, "authored_consumption_sha256": {"type": "null"},
                              "backup_consumed_at": {"type": "null"}}}},
]})

migration = {
    **common("migration_backup_evidence"),
    "evidence_id": ref("T_UUID"), "issuer_kind": const("STATE_ROOT_OWNER"), "issuer_binding_digest": ref("T_HEX64"),
    "actor_binding_digest": ref("T_HEX64"), "state_root_binding_digest": ref("T_HEX64"),
    "authorization_source": const("REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP"), "qa_harness_ref": {"type": "null"},
    "authorization_evidence_record_byte_length": ref("T_POS_INT"), "authorization_evidence_record_sha256": ref("T_HEX64"),
    "authorization_decision_token_sha256": ref("T_HEX64"),
    "authorization_evidence_ref_token": {"type": "string", "pattern": rf"^r3auth-evidence:{U}$"},
    "backup_fact_id": ref("T_UUID"), "backup_source_kind": const("OWNER_TRUSTED_DURABLE_BACKUP"),
    "backup_source_binding_digest": ref("T_HEX64"), "backup_manifest_sha256": ref("T_HEX64"),
    "backup_manifest_byte_length": ref("T_POS_INT"), "backup_manifest_format": const("OWNER_TRUSTED_BACKUP_MANIFEST_V1"),
    "subject_intent_id": ref("T_UUID"), "subject_contract_id": {"type": "string", "minLength": 1},
    "subject_schema_version": {"type": "string", "minLength": 1}, "subject_original_bytes_sha256": ref("T_HEX64"),
    "subject_original_byte_length": ref("T_POS_INT"), "subject_kind": const("MIGRATION_BACKUP_EVIDENCE"),
    "operation_kind": const("LEGACY_2_0_MIGRATION"), "backup_purpose": const("LEGACY_90C_MIGRATION"),
    "verification_result": const("VERIFIED_OWNER_TRUSTED_BACKUP_MATCH"),
    "verification_tool_id": const("adbflow.protected.owner_trusted_backup_verify"),
    "verification_tool_version": const("R3"), "verified_at": ref("T_TIME"), "not_after": ref("T_TIME"),
    "single_use": const(True), "never_public": const(True), "backup_source_anchor_id": ref("T_UUID"),
    "trust_anchor_registry_id": ref("T_UUID"), "trust_anchor_registry_byte_length": ref("T_POS_INT"),
    "trust_anchor_registry_sha256": ref("T_HEX64"), "issuer_anchor_id": ref("T_UUID"),
    "creation_receipt_ref_token": {"type": "string", "pattern": rf"^r3backup:{U}:creation-receipt$"},
    "creation_receipt_byte_length": ref("T_POS_INT"), "creation_receipt_sha256": ref("T_HEX64"),
    "logical_payload_byte_length": ref("T_POS_INT"), "logical_payload_sha256": ref("T_HEX64"),
    "stored_payload_byte_length": ref("T_POS_INT"), "stored_payload_sha256": ref("T_HEX64"),
    "storage_protection_profile": PROFILE, "wrapping_profile_id": WRAP_ID, "wrapping_profile_version": WRAP_VER,
    "wrapping_algorithm": WRAP_ALG, "owner_wrap_key_id": ref("T_HEX64"), "owner_source_key_id": ref("T_HEX64"),
    "owner_source_signature_verified": {"type": "boolean"}, "compiled_pin_sha256": ref("T_HEX64"),
    "deployment_binding_digest": ref("T_HEX64"), "source_cutoff_at": ref("T_TIME"),
    "source_snapshot_at": ref("T_TIME"), "ceremony_id": ref("T_UUID"), "ceremony_nonce": ref("T_B64URL32"),
    "ceremony_sequence": ref("T_POS_INT"), "audit_entry_ref_token": ref("T_AUDIT_REF"),
    "audit_entry_byte_length": ref("T_POS_INT"), "audit_entry_sha256": ref("T_HEX64"),
    "artifact_pins": ref("artifact_pins"), "owner_recovery_policy": RULE_POLICY,
    "backup_lineage_id": ref("T_UUID"), "backup_rotation_generation": ref("T_POS_INT"),
    "previous_backup_fact_id": nullable(ref("T_UUID")), "previous_backup_manifest_sha256": nullable(ref("T_HEX64")),
}
add("migration_backup_evidence", obj(migration))

record("owner_backup_lineage_entry", {
    "record_type": const("owner_backup_lineage_entry"), "schema_version": const("owner_backup_lineage_entry.v1"),
    "contract_id": const(CONTRACT), "backup_lineage_id": ref("T_UUID"), "backup_rotation_generation": ref("T_POS_INT"),
    "backup_fact_id": ref("T_UUID"), "previous_backup_fact_id": nullable(ref("T_UUID")),
    "previous_backup_manifest_sha256": nullable(ref("T_HEX64")), "manifest_byte_length": ref("T_POS_INT"),
    "manifest_sha256": ref("T_HEX64"), "creation_receipt_id": ref("T_UUID"),
    "creation_receipt_byte_length": ref("T_POS_INT"), "creation_receipt_sha256": ref("T_HEX64"),
    "copy_set_digest": ref("T_HEX64"), "owner_admin_key_id": ref("T_HEX64"), "recorded_at": ref("T_TIME"),
    "owner_admin_signature_b64url": ref("T_SIG_DER_B64URL"), "never_public": const(True)})

record("owner_trusted_backup_retirement_record", {
    "retirement_id": ref("T_UUID"), "schema_version": const("owner_trusted_backup_retirement_record.v1"),
    "contract_id": const(CONTRACT), "action": enum("RETIRE_FACT", "DESTROY_COPY"), "backup_fact_id": ref("T_UUID"),
    "copy_id": nullable(ref("T_UUID")), "ceremony_id": ref("T_UUID"), "ceremony_nonce": ref("T_B64URL32"),
    "recorded_at": ref("T_TIME"), "retention_policy_id": RETENTION, "retention_not_before": ref("T_TIME"),
    "confirmation_text": enum("CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT", "CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION"),
    "owner_admin_key_id": ref("T_HEX64"), "owner_admin_signature_b64url": ref("T_SIG_DER_B64URL"),
    "audit_entry_ref_token": ref("T_AUDIT_REF"), "never_public": const(True)}, extra=[
    {"if": {"properties": {"action": const("RETIRE_FACT")}, "required": ["action"]},
     "then": {"properties": {"copy_id": {"type": "null"}, "confirmation_text": const("CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT")}}},
    {"if": {"properties": {"action": const("DESTROY_COPY")}, "required": ["action"]},
     "then": {"properties": {"copy_id": ref("T_UUID"), "confirmation_text": const("CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION")}}},
])

record("owner_backup_recovery_nonce_ledger_entry", {
    **common("owner_backup_recovery_nonce_ledger_entry"),
    "schema_version": const("owner_backup_recovery_nonce_ledger_entry.v1"), "recovery_id": ref("T_UUID"),
    "recovery_authorization_nonce_sha256": ref("T_HEX64"), "nonce_fingerprint": ref("T_HEX64"),
    "prior_backup_fact_id": ref("T_UUID"), "new_backup_fact_id": ref("T_UUID"), "new_backup_lineage_id": ref("T_UUID"),
    "new_backup_rotation_generation": ref("T_POS_INT"), "owner_admin_key_id": ref("T_HEX64"),
    "recorded_at": ref("T_TIME"), "owner_admin_signature_b64url": ref("T_SIG_DER_B64URL"), "never_public": const(True)})

record("owner_trusted_backup_recovery_record", {
    "recovery_id": ref("T_UUID"), "schema_version": const("owner_trusted_backup_recovery_record.v1"),
    "contract_id": const(CONTRACT), "prior_backup_fact_id": ref("T_UUID"), "new_backup_fact_id": ref("T_UUID"),
    "new_backup_lineage_id": ref("T_UUID"), "new_backup_rotation_generation": ref("T_POS_INT"),
    "recovery_authorization_nonce_sha256": ref("T_HEX64"), "recovery_authorization_nonce": ref("T_B64URL32"),
    "reason": enum("OWNER_KEY_LOST", "OWNER_ACCOUNT_CHANGED", "COPY_CORRUPTED", "OWNER_DISASTER_RECOVERY"),
    "confirmation_text": const("CONFIRM_OWNER_OFFLINE_BACKUP_RECOVERY_REAUTHORIZATION"),
    "ceremony_id": ref("T_UUID"), "ceremony_nonce": ref("T_B64URL32"), "authorized_at": ref("T_TIME"),
    "owner_admin_key_id": ref("T_HEX64"), "owner_admin_signature_b64url": ref("T_SIG_DER_B64URL"),
    "audit_entry_ref_token": ref("T_AUDIT_REF"), "never_public": const(True)})

REASONS = {
    "OK": (0, ["COMPLETED"], [True, False]), "ROLLBACK_OK": (0, ["ROLLED_BACK"], [None]),
    "IDEMPOTENT_OK": (0, ["IDEMPOTENT_TERMINAL"], [True, False]), "INVALID_REQUEST": (40, ["NOT_RUN"], [None]),
    "MODE_NOT_ALLOWED": (30, ["FAIL"], [None]), "BACKUP_SOURCE_NOT_FOUND": (30, ["FAIL"], [None]),
    "BACKUP_SOURCE_AMBIGUOUS": (30, ["FAIL"], [None]), "BACKUP_VERIFICATION_FAILED": (30, ["FAIL"], [None]),
    "OWNER_TRUST_CONFIGURATION_INVALID": (30, ["FAIL"], [None]), "STATE_INTEGRITY_FAILURE": (30, ["FAIL"], [None]),
    "CONSUMPTION_CONFLICT": (30, ["FAIL"], [None]), "ROLLBACK_NOT_ALLOWED": (30, ["FAIL"], [None]),
    "RECOVERY_REQUIRED": (30, ["FAIL"], [None]), "INTERNAL_ERROR": (30, ["FAIL"], [None]),
}
add("protected_reason_exit", {"type": "object", "additionalProperties": False,
    "required": ["reason_code", "exit_code", "result_state", "verified"],
    "properties": {"reason_code": enum(*REASONS), "exit_code": enum(0, 30, 40),
        "result_state": enum("NOT_RUN", "FAIL", "COMPLETED", "ROLLED_BACK", "IDEMPOTENT_TERMINAL"),
        "verified": {"type": ["boolean", "null"]}},
    "oneOf": [{"properties": {"reason_code": const(reason), "exit_code": const(code),
                               "result_state": enum(*states), "verified": enum(*verified)}}
              for reason, (code, states, verified) in REASONS.items()]})

protected = {
    "schema_version": enum("owner_trusted_backup_writer_result.v1", "pre_r1_key_upgrade_result.v1", "migration_backup_verification_result.v1"),
    "contract_id": const(CONTRACT), "request_id": ref("T_UUID"), "action": {"type": "string", "minLength": 1},
    "result_state": enum("NOT_RUN", "FAIL", "COMPLETED", "ROLLED_BACK", "IDEMPOTENT_TERMINAL"),
    "reason_code": enum(*REASONS), "exit_code": enum(0, 30, 40), "verified": {"type": ["boolean", "null"]},
    "verified_scope": enum("NONE", "KEY_VERIFIER"), "write_dispatched": {"type": "boolean"},
    "observed_transition": {"type": "boolean"}, "idempotent_replay": {"type": "boolean"},
    "recovery_required": {"type": "boolean"}, "never_public": const(True),
    # Closed optional fields from the two v0.2 protected result ABIs; all are
    # declared so the shared result schema remains a closed union.
    "backup_fact_id": nullable(ref("T_UUID")), "manifest_byte_length": nullable(ref("T_POS_INT")),
    "manifest_sha256": nullable(ref("T_HEX64")), "creation_receipt_byte_length": nullable(ref("T_POS_INT")),
    "creation_receipt_sha256": nullable(ref("T_HEX64")), "logical_payload_byte_length": nullable(ref("T_POS_INT")),
    "logical_payload_sha256": nullable(ref("T_HEX64")), "stored_payload_byte_length": nullable(ref("T_POS_INT")),
    "stored_payload_sha256": nullable(ref("T_HEX64")), "storage_protection_profile": nullable(PROFILE),
    "durability_observation_verified": {"type": "boolean"}, "created_new": {"type": "boolean"},
    "verified_existing": {"type": "boolean"}, "journal_id": nullable(ref("T_UUID")),
    "journal_revision_ref": nullable({"type": "string"}), "phase": nullable({"type": "string"}),
    "key_material_changed": const(False), "verifier_published": {"type": "boolean"},
    "consumption_event_id": nullable(ref("T_UUID")), "proof_id": nullable(ref("T_UUID")),
    "proof_raw_byte_length": nullable(ref("T_POS_INT")), "proof_raw_sha256": nullable(ref("T_HEX64")),
}
PROTECTED_OPTIONAL = {"backup_fact_id", "manifest_byte_length", "manifest_sha256", "creation_receipt_byte_length",
    "creation_receipt_sha256", "logical_payload_byte_length", "logical_payload_sha256", "stored_payload_byte_length",
    "stored_payload_sha256", "storage_protection_profile", "durability_observation_verified", "created_new",
    "verified_existing", "journal_id", "journal_revision_ref", "phase", "key_material_changed", "verifier_published",
    "consumption_event_id", "proof_id", "proof_raw_byte_length", "proof_raw_sha256"}
add("protected_result", {**obj(protected, required=[key for key in protected if key not in PROTECTED_OPTIONAL]), "allOf": [
    {"if": {"properties": {"reason_code": const(reason)}, "required": ["reason_code"]},
     "then": {"properties": {"exit_code": const(code), "result_state": enum(*states), "verified": enum(*verified)}}}
    for reason, (code, states, verified) in REASONS.items()
]})

bundle = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "https://adbflow.invalid/contracts/r3-akey011/v0.4.0/r3-akey011-v0.4.0.schema.json",
    "title": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.1 closed machine schemas",
    "description": "DRAFT_FOR_QA_REVIEW. Candidate semantics only; not frozen, not runtime authorization. TEST_ONLY synthetic evidence; no real key/CNG/TPM/RSA/AES/ACL/durability authority.",
    "x-adbflow-base-commit": "6dea75f225b86252130b02be914828727a85187a",
    "x-adbflow-status": "DRAFT_FOR_QA_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED",
    "oneOf": [ref(name) for name in [
        "owner_trusted_backup_registry", "owner_trusted_backup_manifest", "owner_trusted_backup_logical_payload",
        "owner_trusted_backup_wrapped_payload", "owner_trusted_backup_creation_receipt", "artifact_copy_pin", "artifact_pins",
        "durability_observation", "owner_backup_key_custody_evidence", "owner_trusted_backup_compiled_pin",
        "owner_backup_build_input_manifest", "owner_trusted_backup_custody_audit_entry", "owner_pre_r1_authorization_decision",
        "owner_authorization_nonce_ledger_entry", "authorization_decision_use_record", "local_operator_authorization_evidence",
        "pre_r1_key_upgrade_proof", "trust_consumption_record", "protected_pre_r1_key_upgrade_journal", "migration_backup_evidence",
        "owner_backup_lineage_entry", "owner_trusted_backup_retirement_record", "owner_trusted_backup_recovery_record",
        "owner_backup_recovery_nonce_ledger_entry", "protected_result"]],
    "$defs": defs,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(bundle, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
print(f"generated {OUT.relative_to(ROOT)} definitions={len(defs)}")
