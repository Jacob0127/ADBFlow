"""Complete deterministic TEST_ONLY synthetic records and trusted test contexts.

Nothing in this module accesses a key provider, credential, real owner root,
filesystem ACL, durable volume, runtime state, or device.
"""
from __future__ import annotations

import copy
from types import MappingProxyType
from typing import Any

from . import fixtures as f
from .canonical import b64url_encode, canonical_v1_bytes, domain_hash, sha256_hex, strict_b64url_decode
from .synthetic import sign_record

CTX_VERSION = "adbflow.r3.akey011.verification_context.v1"
NOW = "2026-12-30T09:30:00.000000Z"
INSTALLATION = f.h("installation")

def raw(obj: dict[str, Any]) -> bytes:
    return canonical_v1_bytes(obj)

def digest(label: str) -> str:
    return f.h(label)

def decision_token(decision: dict[str, Any]) -> str:
    return domain_hash("adbflow.owner_backup.authorization_decision_token.v1", raw(decision))

def active_entry(registry: dict[str, Any], kind: str) -> dict[str, Any]:
    return next(row for row in registry["entries"] if row["anchor_kind"] == kind and row["status"] == "ACTIVE")

def local_auth_evidence(decision: dict[str, Any], registry: dict[str, Any]) -> dict[str, Any]:
    registry_raw = raw(registry)
    return {
        "record_type": "local_operator_authorization_evidence", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "authorization_record_id": f.uid(2201),
        "operation_scope": "R1_KEY_COMMITMENT_UPGRADE", "actor_kind": "STATE_ROOT_OWNER",
        "actor_binding_digest": decision["actor_binding_digest"], "state_root_binding_digest": decision["state_root_binding_digest"],
        "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None,
        "explicit_local_selection": True, "single_transaction": True,
        "authorization_decision_token_sha256": decision_token(decision),
        "authorization_decision_ref_token": "r3auth:" + decision["authorization_decision_id"],
        "issued_at": "2026-12-30T08:40:00.000000Z", "never_public": True,
        "actor_trust_anchor_id": f.ISSUER_ANCHOR, "trust_anchor_registry_id": registry["registry_id"],
        "trust_anchor_registry_byte_length": len(registry_raw), "trust_anchor_registry_sha256": sha256_hex(registry_raw),
    }

def custody_evidence() -> dict[str, Any]:
    return {
        "record_type": "owner_backup_key_custody_evidence", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "evidence_id": f.uid(1701), "key_id": f.ADMIN_KEY,
        "key_role": "OWNER_ADMIN", "provider": "WINDOWS_CNG_NONEXPORTABLE",
        "provider_profile": "WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1", "public_key_der_spki_sha256": sha256_hex(f.ADMIN_SPKI),
        "private_key_exportable": False, "private_key_readable_by_runtime": False,
        "provider_attestation_type": "WINDOWS_CNG_NONEXPORTABLE_POLICY", "provider_attestation_byte_length": 12,
        "provider_attestation_sha256": f.h("att"), "issued_at": "2026-12-01T00:00:00.000000Z",
        "valid_until": "2027-01-01T00:00:00.000000Z", "never_public": True,
    }

def logical_pre() -> dict[str, Any]:
    key = bytes(range(32))
    return {
        "record_type": "owner_trusted_backup_logical_payload", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "backup_fact_id": f.FACT,
        "backup_purpose": "PRE_R1_KEY_UPGRADE", "subject_original_byte_length": 32,
        "subject_original_sha256": sha256_hex(key), "never_public": True, "key_byte_length": 32,
        "key_material_b64url": b64url_encode(key), "key_sha256": sha256_hex(key),
    }

def logical_legacy() -> dict[str, Any]:
    body = b"legacy-raw"
    return {
        "record_type": "owner_trusted_backup_logical_payload", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "backup_fact_id": f.FACT,
        "backup_purpose": "LEGACY_90C_MIGRATION", "subject_original_byte_length": len(body),
        "subject_original_sha256": sha256_hex(body), "never_public": True,
        "legacy_raw_b64url": b64url_encode(body),
    }

def wrapped_payload() -> dict[str, Any]:
    return f.wrapped_payload()

def durability_observation(copy: dict[str, Any]) -> dict[str, Any]:
    return {
        "copy_id": copy["copy_id"], "volume_or_medium_token": copy["volume_or_medium_token"],
        "payload_write_completed": True, "payload_file_fsync_observed": True,
        "directory_metadata_flush_observed": True, "reopen_read_byte_length": copy["stored_payload_byte_length"],
        "reopen_read_sha256": copy["stored_payload_sha256"], "reopen_identity_match": True,
        "medium_profile": "OWNER_APPROVED_WRAPPED_MEDIUM_V1",
    }

def compiled_pin(registry: dict[str, Any]) -> dict[str, Any]:
    registry_raw = raw(registry)
    source, admin, wrap = active_entry(registry, "BACKUP_SOURCE"), active_entry(registry, "OWNER_ADMIN"), active_entry(registry, "WRAP_KEY")
    source_root_id = f.uid(1501)
    return {
        "schema_version": "owner_trusted_backup_compiled_pin.v1", "contract_id": "adbflow-phase1-v2-hardened-r3",
        "owner_trust_registry_id": registry["registry_id"], "owner_trust_registry_byte_length": len(registry_raw),
        "owner_trust_registry_sha256": sha256_hex(registry_raw),
        "fixed_config_root_id": "WINDOWS_LOCALAPPDATA_ADBFLOW_TRUST_CONFIG_V1",
        "fixed_config_root_relative_components": ["AdbFlow", "trust-config"],
        "relative_path": "trust-anchors.registry.json", "owner_backup_source_root_id": source_root_id,
        "owner_backup_source_root_descriptor_byte_length": 128,
        "owner_backup_source_root_descriptor_sha256": f.h("source-root-descriptor"),
        "owner_backup_source_fixed_volume_token": "r3vol:" + f.uid(601),
        "owner_backup_source_fixed_relative_root": "AdbFlow/owner-backup",
        "owner_backup_source_root_binding_digest": f.h("source-root-binding"),
        "owner_backup_source_policy_id": "OWNER_TRUSTED_BACKUP_POLICY_V1", "owner_backup_source_policy_version": "1.0",
        "allowed_purposes": ["LEGACY_90C_MIGRATION", "PRE_R1_KEY_UPGRADE"],
        "storage_protection_profile": "OWNER_APPROVED_WRAPPED_MEDIUM_V1",
        "wrapping_profile_id": "OWNER_CNG_PROTECTED_PAYLOAD_V1", "wrapping_profile_version": "1.0",
        "wrapping_algorithm": "RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1",
        "owner_admin_key_id": admin["owner_admin_key_id"],
        "owner_admin_public_key_der_spki_b64url": admin["owner_admin_key_der_spki_b64url"],
        "allowed_source_anchors": [{"anchor_id": source["anchor_id"], "anchor_binding_digest": source["anchor_binding_digest"],
                                    "owner_source_key_id": source["owner_source_key_id"]}],
        "allowed_wrap_keys": [{"anchor_id": wrap["anchor_id"], "anchor_binding_digest": wrap["anchor_binding_digest"],
                               "owner_wrap_key_id": wrap["owner_wrap_key_id"],
                               "owner_wrap_public_key_der_spki_b64url": wrap["owner_wrap_public_key_der_spki_b64url"],
                               "key_protection_profile": wrap["key_protection_profile"]}],
        "owner_wrap_key_id": wrap["owner_wrap_key_id"],
        "owner_wrap_public_key_der_spki_b64url": wrap["owner_wrap_public_key_der_spki_b64url"],
        "allowed_copy_volume_tokens": sorted(["r3vol:" + f.uid(601), "r3vol:" + f.uid(602)]),
        "build_code_identity": f.h("build-code-identity"), "deployment_binding_digest": f.h("deployment-binding"),
        "owner_recovery_policy": "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1",
    }

def build_input_manifest() -> dict[str, Any]:
    return {
        "record_type": "owner_backup_build_input_manifest", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "source_commit": "1" * 40, "source_tree": "2" * 40,
        "source_tree_inventory": [
            {"relative_path": "src/adbflow/r3_akey011/canonical.py", "byte_length": 100, "sha256": f.h("src-canonical")},
            {"relative_path": "src/adbflow/r3_akey011/fixtures.py", "byte_length": 120, "sha256": f.h("src-fixtures")},
        ],
        "build_recipe_id": "ADBFLOW_OWNER_BACKUP_BUILD_V1", "build_recipe_version": "1.0",
        "generated_pin_module_path": "adbflow/_compiled_owner_backup_pin.py",
        "generated_pin_module_byte_length": 256, "generated_pin_module_sha256": f.h("generated-pin-module"),
        "pin_core_byte_length": 128, "pin_core_sha256": f.h("pin-core"), "build_code_identity": f.h("build-code-identity"),
        "wheel_basename": "adbflow-1.0.0-py3-none-any.whl", "wheel_byte_length": 4096, "wheel_sha256": f.h("wheel"),
    }

def _receipt(fact: str, purpose: str, receipt_id: str, payload: bytes, created_at: str = "2026-12-30T08:00:00.000000Z") -> tuple[dict[str, Any], bytes]:
    rows = f.copy_pins(fact, payload)
    subject_kind = "PRE_R1_KEY_WITHOUT_VERIFIER" if purpose == "PRE_R1_KEY_UPGRADE" else "LEGACY_90C_MIGRATION"
    logical_sha = f.h("logical-" + fact)
    record = {
        "record_type": "owner_trusted_backup_creation_receipt", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "tool_id": "adbflow.protected.owner_trusted_backup_writer", "tool_version": "r3",
        "receipt_id": receipt_id, "backup_fact_id": fact, "archive_fact_id": fact, "backup_purpose": purpose,
        "subject_kind": subject_kind, "subject_contract_id": "adbflow-phase1-v2-hardened-r3",
        "subject_schema_version": "owner_trusted_backup_subject.v1", "subject_original_byte_length": 32,
        "subject_original_sha256": f.h("subject-" + fact), "owner_actor_binding_digest": f.h("actor"),
        "owner_source_anchor_id": f.SOURCE_ANCHOR, "owner_source_binding_digest": active_entry(f.registry(), "BACKUP_SOURCE")["anchor_binding_digest"],
        "owner_source_key_id": f.SOURCE_KEY, "signature_algorithm": "ECDSA_P256_SHA256_DER", "created_at": created_at,
        "source_snapshot_at": "2026-12-30T07:50:00.000000Z", "payload_write_completed_at": "2026-12-30T07:55:00.000000Z",
        "logical_payload_byte_length": 32, "logical_payload_sha256": logical_sha,
        "stored_payload_byte_length": len(payload), "stored_payload_sha256": sha256_hex(payload),
        "storage_protection_profile": "OWNER_APPROVED_WRAPPED_MEDIUM_V1",
        "wrapping_profile_id": "OWNER_CNG_PROTECTED_PAYLOAD_V1", "wrapping_profile_version": "1.0",
        "wrapping_algorithm": "RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1",
        "owner_wrap_key_id": f.WRAP_KEY, "ceremony_id": f.uid(4001), "ceremony_nonce": f.nonce("backup-" + fact),
        "ceremony_sequence": 1, "audit_ledger_role": "OWNER_BACKUP_SOURCE_CUSTODY_AUDIT_LEDGER",
        "previous_audit_entry_sha256": None, "durability_observations": [durability_observation(row) for row in rows],
        "backup_lineage_id": f.LINEAGE, "backup_rotation_generation": 1, "previous_backup_fact_id": None,
        "previous_backup_manifest_sha256": None, "minimum_independent_copies": 2, "artifact_copy_pins": rows,
        "copy_set_digest": f.copy_digest(rows), "retention_policy_id": "OWNER_OFFLINE_AUDITED_RETENTION_V1",
        "retention_not_before": "2027-01-02T00:00:00.000000Z", "retire_requires_owner_confirmation": True,
        "destruction_authority": "OWNER_OFFLINE_AUDITED_DESTRUCTION_ONLY",
        "owner_recovery_policy": "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1", "never_public": True,
    }
    sign_record(record, "owner_source_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.receipt.v1")
    return record, raw(record)

def _backup_audit(receipt: dict[str, Any], receipt_raw: bytes, ceremony_id: str, sequence: int,
                  previous: tuple[dict[str, Any], bytes] | None = None) -> tuple[dict[str, Any], bytes]:
    record = {
        "record_type": "owner_trusted_backup_custody_audit_entry", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "audit_entry_id": f.AUDIT_ID, "audit_action": "BACKUP_CREATED",
        "owner_source_anchor_id": f.SOURCE_ANCHOR, "owner_admin_key_id": f.ADMIN_KEY, "ceremony_id": ceremony_id,
        "ceremony_nonce": f.nonce("audit-" + receipt["backup_fact_id"]), "ceremony_sequence": sequence,
        "audit_sequence": sequence, "previous_audit_entry_ref_token": None if previous is None else "r3audit:" + previous[0]["audit_entry_id"],
        "previous_audit_entry_sha256": None if previous is None else sha256_hex(previous[1]),
        "appended_at": "2026-12-30T08:05:00.000000Z", "never_public": True,
        "backup_fact_id": receipt["backup_fact_id"], "archive_fact_id": receipt["archive_fact_id"],
        "backup_lineage_id": receipt["backup_lineage_id"], "backup_rotation_generation": receipt["backup_rotation_generation"],
        "creation_receipt_id": receipt["receipt_id"], "creation_receipt_byte_length": len(receipt_raw),
        "creation_receipt_sha256": sha256_hex(receipt_raw), "copy_set_digest": receipt["copy_set_digest"],
        "artifact_copy_pins": copy.deepcopy(receipt["artifact_copy_pins"]),
    }
    sign_record(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1")
    return record, raw(record)

def _manifest(receipt: dict[str, Any], receipt_raw: bytes, audit_raw: bytes, generated_at: str = "2026-12-30T08:10:00.000000Z") -> tuple[dict[str, Any], bytes]:
    purpose = receipt["backup_purpose"]
    common = {
        "record_type": "owner_trusted_backup_manifest", "schema_version": "2.3", "contract_id": "adbflow-phase1-v2-hardened-r3",
        "tool_id": "adbflow.protected.owner_trusted_backup_manifest", "tool_version": "r3",
        "backup_fact_id": receipt["backup_fact_id"], "archive_fact_id": receipt["archive_fact_id"], "backup_purpose": purpose,
        "subject_kind": receipt["subject_kind"], "manifest_generated_at": generated_at,
        "owner_actor_binding_digest": f.h("actor"), "owner_source_anchor_id": f.SOURCE_ANCHOR,
        "owner_source_binding_digest": active_entry(f.registry(), "BACKUP_SOURCE")["anchor_binding_digest"],
        "owner_trust_registry_id": f.registry()["registry_id"], "owner_trust_registry_byte_length": len(raw(f.registry())),
        "owner_trust_registry_sha256": sha256_hex(raw(f.registry())), "owner_source_key_id": f.SOURCE_KEY,
        "signature_algorithm": "ECDSA_P256_SHA256_DER", "subject_contract_id": receipt["subject_contract_id"],
        "subject_schema_version": receipt["subject_schema_version"], "subject_original_byte_length": receipt["subject_original_byte_length"],
        "subject_original_sha256": receipt["subject_original_sha256"],
        "logical_payload_format": "OWNER_TRUSTED_BACKUP_LOGICAL_PAYLOAD_V1",
        "logical_payload_byte_length": receipt["logical_payload_byte_length"], "logical_payload_sha256": receipt["logical_payload_sha256"],
        "stored_payload_byte_length": receipt["stored_payload_byte_length"], "stored_payload_sha256": receipt["stored_payload_sha256"],
        "storage_protection_profile": receipt["storage_protection_profile"], "backup_source_role": "OWNER_CUSTODY_READ_ONLY_BACKUP",
        "bundle_ref_token": "r3backup:" + receipt["backup_fact_id"] + ":stored-payload",
        "creation_receipt_ref_token": "r3backup:" + receipt["backup_fact_id"] + ":creation-receipt",
        "creation_receipt_byte_length": len(receipt_raw), "creation_receipt_sha256": sha256_hex(receipt_raw),
        "wrapping_profile_id": receipt["wrapping_profile_id"], "wrapping_profile_version": receipt["wrapping_profile_version"],
        "wrapping_algorithm": receipt["wrapping_algorithm"], "owner_wrap_key_id": receipt["owner_wrap_key_id"],
        "ceremony_id": receipt["ceremony_id"], "ceremony_nonce": receipt["ceremony_nonce"],
        "ceremony_sequence": receipt["ceremony_sequence"], "source_snapshot_at": receipt["source_snapshot_at"],
        "durable_copy_generation": 1, "backup_policy_id": "OWNER_TRUSTED_BACKUP_POLICY_V1", "backup_policy_version": "1.0",
        "source_cutoff_policy_version": "OWNER_TRUSTED_BACKUP_SOURCE_CUTOFF_V1",
        "audit_entry_ref_token": "r3audit:" + f.AUDIT_ID, "audit_entry_byte_length": len(audit_raw),
        "audit_entry_sha256": sha256_hex(audit_raw), "backup_lineage_id": receipt["backup_lineage_id"],
        "backup_rotation_generation": receipt["backup_rotation_generation"], "previous_backup_fact_id": None,
        "previous_backup_manifest_sha256": None, "minimum_independent_copies": 2,
        "artifact_copy_pins": copy.deepcopy(receipt["artifact_copy_pins"]), "copy_set_digest": receipt["copy_set_digest"],
        "retention_policy_id": receipt["retention_policy_id"], "retention_not_before": receipt["retention_not_before"],
        "retire_requires_owner_confirmation": True, "destruction_authority": receipt["destruction_authority"],
        "owner_recovery_policy": receipt["owner_recovery_policy"], "never_public": True,
    }
    if purpose == "PRE_R1_KEY_UPGRADE":
        common.update({
            "key_byte_length": 32, "key_sha256": f.h("key-" + receipt["backup_fact_id"]),
            "canonical_device_key_internal": f.h("canonical-key-" + receipt["backup_fact_id"]),
            "expected_device_ref": f.h("device-ref-" + receipt["backup_fact_id"]),
            "expected_existing_keyed_alias": "device-" + f.h("alias-" + receipt["backup_fact_id"])[:10],
            "expected_existing_keyed_masked_serial": "[REDACTED_HMAC_" + f.h("serial-" + receipt["backup_fact_id"])[:16] + "]",
            "display_domain_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1", "display_formula_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1",
        })
    else:
        common.update({"source_intent_id": f.uid(4301), "source_record_type": "pending_write_intent",
                       "source_contract_id": "adbflow-phase1-v2-hardened-r2", "source_schema_version": "2.0"})
    sign_record(common, "manifest_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.manifest.v1")
    return common, raw(common)

def _lineage(manifest: dict[str, Any], manifest_raw: bytes, receipt: dict[str, Any]) -> tuple[dict[str, Any], bytes]:
    record = {
        "record_type": "owner_backup_lineage_entry", "schema_version": "owner_backup_lineage_entry.v1",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "backup_lineage_id": manifest["backup_lineage_id"],
        "backup_rotation_generation": 1, "backup_fact_id": manifest["backup_fact_id"], "previous_backup_fact_id": None,
        "previous_backup_manifest_sha256": None, "manifest_byte_length": len(manifest_raw),
        "manifest_sha256": sha256_hex(manifest_raw), "creation_receipt_id": receipt["receipt_id"],
        "creation_receipt_byte_length": len(raw(receipt)), "creation_receipt_sha256": sha256_hex(raw(receipt)),
        "copy_set_digest": receipt["copy_set_digest"], "owner_admin_key_id": f.ADMIN_KEY,
        "recorded_at": "2026-12-30T08:15:00.000000Z", "never_public": True,
    }
    sign_record(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.lineage_entry.v1")
    return record, raw(record)

def backup_bundle(purpose: str = "PRE_R1_KEY_UPGRADE", fact: str = f.FACT, payload: bytes = b"stored-payload-pre",
                  receipt_id: str = f.uid(4002), ceremony_id: str = f.uid(4001)) -> dict[str, Any]:
    receipt, receipt_raw = _receipt(fact, purpose, receipt_id, payload)
    audit, audit_raw = _backup_audit(receipt, receipt_raw, ceremony_id, 1)
    manifest, manifest_raw = _manifest(receipt, receipt_raw, audit_raw)
    lineage, lineage_raw = _lineage(manifest, manifest_raw, receipt)
    pins = f.artifact_pins(fact, payload, audit_raw, lineage_raw)
    # The bundle's audit token is always f.AUDIT_ID and its lineage ID f.LINEAGE.
    return {"receipt": receipt, "receipt_raw": receipt_raw, "audit": audit, "audit_raw": audit_raw,
            "manifest": manifest, "manifest_raw": manifest_raw, "lineage": lineage, "lineage_raw": lineage_raw,
            "pins": pins, "receipt_ref": "r3backup:" + fact + ":creation-receipt", "manifest_ref": "r3backup:" + fact + ":manifest",
            "audit_ref": "r3audit:" + f.AUDIT_ID, "lineage_ref": f"r3lineage:{f.LINEAGE}:{fact}", "fact": fact, "payload": payload}

_PRE_BUNDLE = backup_bundle()
_LEGACY_BUNDLE = backup_bundle("LEGACY_90C_MIGRATION", f.uid(3001), b"stored-payload-legacy", f.uid(4502), f.uid(4501))

def receipt_variant_bundle(kind: str) -> dict[str, Any]:
    receipt, _ = _receipt(f.FACT, "PRE_R1_KEY_UPGRADE", f.uid(4002), b"stored-payload-pre")
    if kind == "observation_false":
        receipt["durability_observations"][0]["payload_file_fsync_observed"] = False
    elif kind == "wrap_mismatch":
        receipt["owner_wrap_key_id"] = "0" * 64
    elif kind == "auth_mismatch":
        receipt["owner_source_key_id"] = "0" * 64
    elif kind == "audit_split":
        receipt["artifact_copy_pins"][1]["custody_audit_entry_ref_token"] = "r3audit:" + f.uid(4999)
    else:
        raise AssertionError(kind)
    sign_record(receipt, "owner_source_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.receipt.v1")
    receipt_raw = raw(receipt)
    audit, audit_raw = _backup_audit(receipt, receipt_raw, f.uid(4001), 1)
    manifest, manifest_raw = _manifest(receipt, receipt_raw, audit_raw)
    lineage, lineage_raw = _lineage(manifest, manifest_raw, receipt)
    pins = f.artifact_pins(f.FACT, b"stored-payload-pre", audit_raw, lineage_raw)
    return {"receipt": receipt, "receipt_raw": receipt_raw, "audit": audit, "audit_raw": audit_raw,
            "manifest": manifest, "manifest_raw": manifest_raw, "lineage": lineage, "lineage_raw": lineage_raw,
            "pins": pins, "receipt_ref": "r3backup:" + f.FACT + ":creation-receipt",
            "manifest_ref": "r3backup:" + f.FACT + ":manifest", "audit_ref": "r3audit:" + f.AUDIT_ID,
            "lineage_ref": f"r3lineage:{f.LINEAGE}:{f.FACT}", "fact": f.FACT, "payload": b"stored-payload-pre"}

def context_receipt_variant(record: dict[str, Any]) -> dict[str, Any]:
    for kind in ("observation_false", "wrap_mismatch", "auth_mismatch", "audit_split"):
        bundle = receipt_variant_bundle(kind)
        if bundle["receipt"] == record:
            return context_bundle_maps(bundle)
    raise AssertionError("receipt variant not found")

def registry() -> dict[str, Any]:
    return f.registry()

def decision() -> dict[str, Any]:
    return f.decision()

def nonce_ledger(seq: int = 1) -> tuple[dict[str, Any], bytes]:
    if seq == 1:
        return f.nonce_ledger(1)
    first, first_raw = f.nonce_ledger(1)
    second, _ = f.nonce_ledger(2, (first, first_raw), {"decision_nonce": f.nonce("decision-2")})
    second["authorization_decision_id"] = f.uid(1002)
    sign_record(second, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.authorization_nonce_ledger_entry.v1")
    return second, raw(second)

def backup_audit(sequence: int = 1) -> tuple[dict[str, Any], bytes]:
    first, first_raw = _PRE_BUNDLE["audit"], _PRE_BUNDLE["audit_raw"]
    if sequence == 1:
        return copy.deepcopy(first), first_raw
    second, second_raw = _backup_audit(_PRE_BUNDLE["receipt"], _PRE_BUNDLE["receipt_raw"], f.uid(4601), 2, (first, first_raw))
    second["audit_entry_id"] = f.uid(4602)
    for row in second["artifact_copy_pins"]:
        row["custody_audit_entry_ref_token"] = "r3audit:" + second["audit_entry_id"]
    second["copy_set_digest"] = f.copy_digest(second["artifact_copy_pins"])
    second["appended_at"] = "2026-12-30T08:06:00.000000Z"
    sign_record(second, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1")
    return second, raw(second)

def artifact_pins() -> dict[str, Any]:
    return copy.deepcopy(_PRE_BUNDLE["pins"])

def artifact_copy_pin() -> dict[str, Any]:
    return copy.deepcopy(_PRE_BUNDLE["pins"]["artifact_copy_pins"][0])

def durability() -> dict[str, Any]:
    return durability_observation(artifact_copy_pin())

def logical_legacy_payload() -> dict[str, Any]:
    return logical_legacy()

def wrapped() -> dict[str, Any]:
    return wrapped_payload()

def receipt() -> dict[str, Any]:
    return copy.deepcopy(_PRE_BUNDLE["receipt"])

def manifest() -> dict[str, Any]:
    return copy.deepcopy(_PRE_BUNDLE["manifest"])

def legacy_receipt() -> dict[str, Any]:
    return copy.deepcopy(_LEGACY_BUNDLE["receipt"])

def lineage_gen1() -> dict[str, Any]:
    return copy.deepcopy(_PRE_BUNDLE["lineage"])

def lineage_gen2() -> dict[str, Any]:
    prior = _PRE_BUNDLE["lineage"]
    next_manifest = b"next-manifest-raw"
    record = {
        "record_type": "owner_backup_lineage_entry", "schema_version": "owner_backup_lineage_entry.v1",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "backup_lineage_id": prior["backup_lineage_id"],
        "backup_rotation_generation": 2, "backup_fact_id": f.uid(3002),
        "previous_backup_fact_id": prior["backup_fact_id"], "previous_backup_manifest_sha256": prior["manifest_sha256"],
        "manifest_byte_length": len(next_manifest), "manifest_sha256": sha256_hex(next_manifest),
        "creation_receipt_id": f.uid(4702), "creation_receipt_byte_length": 256, "creation_receipt_sha256": f.h("receipt-gen2"),
        "copy_set_digest": f.h("copy-set-gen2"), "owner_admin_key_id": f.ADMIN_KEY,
        "recorded_at": "2026-12-30T09:05:00.000000Z", "never_public": True,
    }
    sign_record(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.lineage_entry.v1")
    return record

def _plan_pin(role: str, label: str, present: bool = True) -> dict[str, Any]:
    if present:
        data = ("TEST_ONLY_OUTPUT:" + label).encode("utf-8")
        return {"output_role": role, "presence": "PRESENT", "output_ref": "auth/journal-output/" + label,
                "raw_byte_length": len(data), "raw_sha256": sha256_hex(data), "digest_input": "EXACT_RAW_BYTES_SHA256_V1"}
    return {"output_role": role, "presence": "ABSENT", "output_ref": None, "raw_byte_length": None, "raw_sha256": None,
            "digest_input": "EXACT_RAW_BYTES_SHA256_V1"}

def _journal_base() -> dict[str, Any]:
    registry = f.registry(); registry_raw = raw(registry)
    decision = f.decision(); token = decision_token(decision)
    auth = local_auth_evidence(decision, registry); auth_raw = raw(auth)
    bundle = _PRE_BUNDLE; proof = proof_record()
    roles = ["AUTH_KEY", "AUTHORITY_VERIFIER", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"]
    old_outputs = [_plan_pin(role, "old-" + role.lower()) for role in roles]
    new_outputs = [_plan_pin(role, "new-" + role.lower()) for role in roles]
    record = {
        "record_type": "protected_pre_r1_key_upgrade_journal", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "tool_id": "adbflow.protected.pre_r1_key_upgrade", "tool_version": "r3",
        "journal_id": f.uid(2202), "upgrade_fact_id": f.uid(2203), "requested_action": "PRE_R1_UPGRADE",
        "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": decision["actor_binding_digest"],
        "state_root_binding_digest": decision["state_root_binding_digest"], "installation_binding_digest": INSTALLATION,
        "owner_source_anchor_id": f.SOURCE_ANCHOR, "owner_source_binding_digest": active_entry(registry, "BACKUP_SOURCE")["anchor_binding_digest"],
        "issuer_anchor_id": f.ISSUER_ANCHOR, "issuer_anchor_binding_digest": active_entry(registry, "ISSUER")["anchor_binding_digest"],
        "owner_trust_registry_id": registry["registry_id"], "owner_trust_registry_byte_length": len(registry_raw),
        "owner_trust_registry_sha256": sha256_hex(registry_raw), "compiled_pin_sha256": proof["compiled_pin_sha256"],
        "deployment_binding_digest": proof["deployment_binding_digest"], "epoch_state": "PINNED", "epoch_pin": 1,
        "authorization_evidence_ref_token": "r3auth-evidence:" + auth["authorization_record_id"],
        "authorization_evidence_record_byte_length": len(auth_raw), "authorization_evidence_record_sha256": sha256_hex(auth_raw),
        "authorization_decision_token_sha256": token, "backup_fact_id": bundle["fact"], "backup_purpose": "PRE_R1_KEY_UPGRADE",
        "backup_manifest_ref_token": bundle["manifest_ref"], "backup_manifest_byte_length": len(bundle["manifest_raw"]),
        "backup_manifest_sha256": sha256_hex(bundle["manifest_raw"]), "creation_receipt_ref_token": bundle["receipt_ref"],
        "creation_receipt_byte_length": len(bundle["receipt_raw"]), "creation_receipt_sha256": sha256_hex(bundle["receipt_raw"]),
        "logical_payload_byte_length": proof["logical_payload_byte_length"], "logical_payload_sha256": proof["logical_payload_sha256"],
        "stored_payload_byte_length": proof["stored_payload_byte_length"], "stored_payload_sha256": proof["stored_payload_sha256"],
        "ceremony_id": proof["ceremony_id"], "ceremony_nonce": proof["ceremony_nonce"], "ceremony_sequence": proof["ceremony_sequence"],
        "source_snapshot_at": proof["source_snapshot_at"], "proof_id": proof["proof_id"], "proof_ref_token": "r3proof:" + proof["proof_id"],
        "proof_raw_byte_length": len(raw(proof)), "proof_sha256": sha256_hex(raw(proof)), "key_path": "auth/authority-map.key",
        "key_byte_length": 32, "key_sha256": proof["key_sha256"], "observed_key_sha256": None,
        "canonical_device_key_internal": proof["canonical_device_key_internal"], "expected_device_ref": proof["expected_device_ref"],
        "expected_existing_keyed_alias": proof["expected_existing_keyed_alias"],
        "expected_existing_keyed_masked_serial": proof["expected_existing_keyed_masked_serial"],
        "display_domain_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1", "display_formula_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1",
        "verifier_path": "auth/authority-map.commitment.json", "planned_verifier_byte_length": 64,
        "planned_verifier_sha256": f.h("planned-verifier"), "observed_verifier_byte_length": None, "observed_verifier_sha256": None,
        "consumption_binding_state": "PLANNED_BEFORE_CONSUMPTION", "planned_consumption_event_id": f.uid(2204),
        "planned_consumption_ref": "r3consumption:" + f.uid(2204), "planned_consumption_byte_length": 256,
        "planned_consumption_sha256": f.h("planned-consumption"), "planned_consumption_digest_input": "EXACT_COMMITTED_CONSUMPTION_JSON_V1_BYTES_SHA256",
        "authored_consumption_event_id": None, "authored_consumption_ref": None, "authored_consumption_byte_length": None,
        "authored_consumption_sha256": None, "backup_consumed_at": None, "phase": "PREPARED_ACL_ENFORCED", "rollback_step": "NONE",
        "revision": 1, "previous_journal_pin": None,
        "journal_revision_ref": f"auth/journal-revisions/{f.uid(2202)}/1-{f.h('journal-r1')}.json",
        "planned_transition_id": f.h("transition-1"), "planned_old_outputs": old_outputs, "planned_new_outputs": new_outputs,
        "created_at": "2026-12-30T08:45:00.000000Z", "updated_at": "2026-12-30T08:45:00.000000Z",
        "never_public": True, "artifact_pins": copy.deepcopy(_PRE_BUNDLE["pins"]),
        "owner_recovery_policy": "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1",
    }
    return record

def journal_revisions() -> list[tuple[dict[str, Any], bytes]]:
    phases = ["PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED", "CONSUMPTION_WRITE_PENDING",
              "CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"]
    revisions: list[tuple[dict[str, Any], bytes]] = []
    previous: dict[str, Any] | None = None; previous_raw: bytes | None = None
    for index, phase in enumerate(phases, 1):
        record = copy.deepcopy(_journal_base())
        record["phase"] = phase; record["revision"] = index
        record["journal_revision_ref"] = f"auth/journal-revisions/{record['journal_id']}/{index}-{f.h('journal-r' + str(index))}.json"
        record["planned_transition_id"] = f.h("transition-" + str(index))
        minute = 45 + index - 1
        record["updated_at"] = f"2026-12-30T08:{minute:02d}:00.000000Z"
        if previous is not None and previous_raw is not None:
            record["previous_journal_pin"] = {"journal_id": previous["journal_id"], "revision": previous["revision"],
                "journal_revision_ref": previous["journal_revision_ref"], "raw_byte_length": len(previous_raw),
                "raw_sha256": sha256_hex(previous_raw)}
        if index >= 5:
            record["consumption_binding_state"] = "CONSUMPTION_AUTHORED"
            record["authored_consumption_event_id"] = record["planned_consumption_event_id"]
            record["authored_consumption_ref"] = record["planned_consumption_ref"]
            record["authored_consumption_byte_length"] = record["planned_consumption_byte_length"]
            record["authored_consumption_sha256"] = record["planned_consumption_sha256"]
            record["backup_consumed_at"] = "2026-12-30T08:49:00.000000Z"
        elif index == 4:
            record["consumption_binding_state"] = "CONSUMPTION_WRITE_PENDING"
        if index >= 8:
            record["observed_verifier_byte_length"] = record["planned_verifier_byte_length"]
            record["observed_verifier_sha256"] = record["planned_verifier_sha256"]
            record["observed_key_sha256"] = record["key_sha256"]
        item_raw = raw(record)
        revisions.append((record, item_raw)); previous, previous_raw = record, item_raw
    return revisions

def journal(phase: str = "CONSUMPTION_AUTHORED") -> dict[str, Any]:
    return next(copy.deepcopy(record) for record, _ in journal_revisions() if record["phase"] == phase)

def rollback_journals() -> list[tuple[dict[str, Any], bytes]]:
    authored, authored_raw = next((r, b) for r, b in journal_revisions() if r["phase"] == "CONSUMPTION_AUTHORED")
    result: list[tuple[dict[str, Any], bytes]] = []
    previous, previous_raw = authored, authored_raw
    for step, phase, minute in (("ROLLBACK_PLAN_PERSISTED", "ROLLBACK_REQUIRED", 51),
                                ("ROLLBACK_VERIFIER_ABSENT_VERIFIED", "ROLLBACK_REQUIRED", 52),
                                ("ROLLBACK_FACTS_VERIFIED", "ROLLED_BACK", 53)):
        record = copy.deepcopy(previous)
        record["revision"] = previous["revision"] + 1; record["phase"] = phase; record["rollback_step"] = step
        record["previous_journal_pin"] = {"journal_id": previous["journal_id"], "revision": previous["revision"],
            "journal_revision_ref": previous["journal_revision_ref"], "raw_byte_length": len(previous_raw),
            "raw_sha256": sha256_hex(previous_raw)}
        record["journal_revision_ref"] = f"auth/journal-revisions/{record['journal_id']}/{record['revision']}-{f.h('rollback-' + step)}.json"
        record["planned_transition_id"] = f.h("transition-rollback-" + step)
        record["updated_at"] = f"2026-12-30T08:{minute}:00.000000Z"
        item_raw = raw(record); result.append((record, item_raw)); previous, previous_raw = record, item_raw
    return result

def proof_record() -> dict[str, Any]:
    registry = f.registry(); registry_raw = raw(registry); decision = f.decision(); auth = local_auth_evidence(decision, registry); auth_raw = raw(auth)
    bundle = _PRE_BUNDLE; manifest = bundle["manifest"]; pins = bundle["pins"]; source = active_entry(registry, "BACKUP_SOURCE"); issuer = active_entry(registry, "ISSUER")
    record = {
        "record_type": "pre_r1_key_upgrade_proof", "schema_version": "2.3", "contract_id": "adbflow-phase1-v2-hardened-r3",
        "proof_id": f.uid(2301), "proof_kind": "TRUSTED_BACKUP_SOURCE", "issuer_kind": "STATE_ROOT_OWNER",
        "issuer_binding_digest": decision["actor_binding_digest"], "actor_binding_digest": decision["actor_binding_digest"],
        "state_root_binding_digest": decision["state_root_binding_digest"], "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP",
        "qa_harness_ref": None, "authorization_evidence_ref_token": "r3auth-evidence:" + auth["authorization_record_id"],
        "authorization_evidence_record_byte_length": len(auth_raw), "authorization_evidence_record_sha256": sha256_hex(auth_raw),
        "authorization_decision_token_sha256": decision_token(decision), "key_byte_length": 32,
        "key_sha256": manifest["key_sha256"], "canonical_device_key_internal": manifest["canonical_device_key_internal"],
        "expected_device_ref": manifest["expected_device_ref"], "expected_existing_keyed_alias": manifest["expected_existing_keyed_alias"],
        "expected_existing_keyed_masked_serial": manifest["expected_existing_keyed_masked_serial"],
        "display_domain_version": manifest["display_domain_version"], "display_formula_version": manifest["display_formula_version"],
        "backup_fact_id": bundle["fact"], "backup_purpose": "PRE_R1_KEY_UPGRADE", "backup_manifest_format": "OWNER_TRUSTED_BACKUP_MANIFEST_V1",
        "backup_manifest_ref_token": bundle["manifest_ref"], "backup_manifest_byte_length": len(bundle["manifest_raw"]),
        "backup_manifest_sha256": sha256_hex(bundle["manifest_raw"]), "creation_receipt_ref_token": bundle["receipt_ref"],
        "creation_receipt_byte_length": len(bundle["receipt_raw"]), "creation_receipt_sha256": sha256_hex(bundle["receipt_raw"]),
        "logical_payload_byte_length": manifest["logical_payload_byte_length"], "logical_payload_sha256": manifest["logical_payload_sha256"],
        "stored_payload_byte_length": manifest["stored_payload_byte_length"], "stored_payload_sha256": manifest["stored_payload_sha256"],
        "owner_source_anchor_id": source["anchor_id"], "owner_source_binding_digest": source["anchor_binding_digest"],
        "owner_source_key_id": source["owner_source_key_id"], "owner_trust_registry_id": registry["registry_id"],
        "owner_trust_registry_byte_length": len(registry_raw), "owner_trust_registry_sha256": sha256_hex(registry_raw),
        "issuer_anchor_id": issuer["anchor_id"], "issuer_anchor_binding_digest": issuer["anchor_binding_digest"],
        "compiled_pin_sha256": f.h("compiled-pin"), "deployment_binding_digest": f.h("deployment"),
        "ceremony_id": manifest["ceremony_id"], "ceremony_nonce": manifest["ceremony_nonce"], "ceremony_sequence": manifest["ceremony_sequence"],
        "source_snapshot_at": manifest["source_snapshot_at"], "source_cutoff_policy_version": "OWNER_TRUSTED_BACKUP_SOURCE_CUTOFF_V1",
        "verified_at": "2026-12-30T08:50:00.000000Z", "not_after": "2026-12-30T10:30:00.000000Z",
        "trusted_source_policy_id": "OWNER_TRUSTED_BACKUP_PRE_R1_V1", "trusted_source_policy_version": "R3",
        "verification_result": "VERIFIED_OWNER_TRUSTED_BACKUP_MATCH",
        "verification_tool_id": "adbflow.protected.owner_trusted_backup_verify", "verification_tool_version": "R3",
        "single_use": True, "never_public": True, "artifact_pins": copy.deepcopy(pins),
        "owner_recovery_policy": "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1",
    }
    return record

def _consume_common(subject: dict[str, Any], subject_type: str, subject_id: str, subject_raw: bytes,
                    operation: str, digest_input: str, journal_id: str, consumed_at: str) -> dict[str, Any]:
    decision = f.decision(); registry = f.registry(); registry_raw = raw(registry)
    return {
        "record_type": "trust_consumption_record", "schema_version": "2.3", "contract_id": "adbflow-phase1-v2-hardened-r3",
        "consumption_event_id": subject_id if False else f.uid(2401), "subject_id": subject_id,
        "subject_raw_byte_length": len(subject_raw), "subject_raw_sha256": sha256_hex(subject_raw),
        "subject_digest_input": digest_input, "journal_id": journal_id, "operation_kind": operation,
        "subject_kind": subject_type, "consumed_at": consumed_at, "actor_kind": "STATE_ROOT_OWNER",
        "actor_binding_digest": subject["actor_binding_digest"], "state_root_binding_digest": subject["state_root_binding_digest"],
        "installation_binding_digest": INSTALLATION, "qa_harness_ref": None,
        "authorization_evidence_ref_token": subject["authorization_evidence_ref_token"],
        "authorization_evidence_record_byte_length": subject["authorization_evidence_record_byte_length"],
        "authorization_evidence_record_sha256": subject["authorization_evidence_record_sha256"],
        "authorization_decision_token_sha256": subject["authorization_decision_token_sha256"],
        "trust_anchor_registry_id": registry["registry_id"], "trust_anchor_registry_byte_length": len(registry_raw),
        "trust_anchor_registry_sha256": sha256_hex(registry_raw), "actor_trust_anchor_id": subject["issuer_anchor_id"],
        "owner_source_anchor_id": subject["owner_source_anchor_id"] if "owner_source_anchor_id" in subject else subject["backup_source_anchor_id"],
        "authority_epoch_state": "PINNED", "authority_epoch_pin": 1, "rollback_releases_consumption": False, "never_public": True,
    }

def consumption(subject_kind: str = "PRE_R1_KEY_UPGRADE_PROOF") -> dict[str, Any]:
    if subject_kind == "PRE_R1_KEY_UPGRADE_PROOF":
        subject = proof_record(); subject_raw = raw(subject)
        return _consume_common(subject, "PRE_R1_KEY_UPGRADE_PROOF", subject["proof_id"], subject_raw,
                               "R1_KEY_COMMITMENT_UPGRADE", "EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256", f.uid(2202), "2026-12-30T09:00:00.000000Z")
    subject = migration_record(); subject_raw = raw(subject)
    return _consume_common(subject, "MIGRATION_BACKUP_EVIDENCE", subject["evidence_id"], subject_raw,
                           "LEGACY_2_0_MIGRATION", "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256", f.uid(4801), "2026-12-30T09:05:00.000000Z")

def _legacy_journal(migration: dict[str, Any], auth_raw: bytes) -> tuple[dict[str, Any], bytes]:
    record = {
        "record_type": "legacy_migration_journal", "schema_version": "2.0", "contract_id": "adbflow-phase1-v2-hardened-r2",
        "journal_id": f.uid(4801), "migration_fact_id": migration["backup_fact_id"], "backup_evidence_id": migration["evidence_id"],
        "backup_evidence_byte_length": len(raw(migration)), "backup_evidence_sha256": sha256_hex(raw(migration)),
        "actor_binding_digest": migration["actor_binding_digest"], "state_root_binding_digest": migration["state_root_binding_digest"],
        "installation_binding_digest": INSTALLATION, "authorization_evidence_sha256": sha256_hex(auth_raw),
        "authorization_evidence_byte_length": len(auth_raw), "actor_kind": "STATE_ROOT_OWNER",
        "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None,
        "phase": "BACKUP_VERIFIED", "epoch_state": "PINNED", "epoch_pin": 1,
    }
    return record, raw(record)

def migration_record() -> dict[str, Any]:
    registry = f.registry(); decision = f.decision(); auth = local_auth_evidence(decision, registry); auth_raw = raw(auth); bundle = _LEGACY_BUNDLE
    source, issuer = active_entry(registry, "BACKUP_SOURCE"), active_entry(registry, "ISSUER")
    record = {
        "record_type": "migration_backup_evidence", "schema_version": "2.3", "contract_id": "adbflow-phase1-v2-hardened-r3",
        "evidence_id": f.uid(2501), "issuer_kind": "STATE_ROOT_OWNER", "issuer_binding_digest": decision["actor_binding_digest"],
        "actor_binding_digest": decision["actor_binding_digest"], "state_root_binding_digest": decision["state_root_binding_digest"],
        "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None,
        "authorization_evidence_record_byte_length": len(auth_raw), "authorization_evidence_record_sha256": sha256_hex(auth_raw),
        "authorization_decision_token_sha256": decision_token(decision), "authorization_evidence_ref_token": "r3auth-evidence:" + auth["authorization_record_id"],
        "backup_fact_id": bundle["fact"], "backup_source_kind": "OWNER_TRUSTED_DURABLE_BACKUP",
        "backup_source_binding_digest": source["anchor_binding_digest"], "backup_manifest_sha256": sha256_hex(bundle["manifest_raw"]),
        "backup_manifest_byte_length": len(bundle["manifest_raw"]), "backup_manifest_format": "OWNER_TRUSTED_BACKUP_MANIFEST_V1",
        "subject_intent_id": f.uid(2502), "subject_contract_id": "adbflow-phase1-v2-hardened-r2", "subject_schema_version": "2.0",
        "subject_original_bytes_sha256": f.h("legacy-subject"), "subject_original_byte_length": 64,
        "subject_kind": "MIGRATION_BACKUP_EVIDENCE", "operation_kind": "LEGACY_2_0_MIGRATION", "backup_purpose": "LEGACY_90C_MIGRATION",
        "verification_result": "VERIFIED_OWNER_TRUSTED_BACKUP_MATCH", "verification_tool_id": "adbflow.protected.owner_trusted_backup_verify",
        "verification_tool_version": "R3", "verified_at": "2026-12-30T08:55:00.000000Z", "not_after": "2026-12-30T10:30:00.000000Z",
        "single_use": True, "never_public": True, "backup_source_anchor_id": source["anchor_id"],
        "trust_anchor_registry_id": registry["registry_id"], "trust_anchor_registry_byte_length": len(raw(registry)),
        "trust_anchor_registry_sha256": sha256_hex(raw(registry)), "issuer_anchor_id": issuer["anchor_id"],
        "creation_receipt_ref_token": bundle["receipt_ref"], "creation_receipt_byte_length": len(bundle["receipt_raw"]),
        "creation_receipt_sha256": sha256_hex(bundle["receipt_raw"]), "logical_payload_byte_length": bundle["receipt"]["logical_payload_byte_length"],
        "logical_payload_sha256": bundle["receipt"]["logical_payload_sha256"], "stored_payload_byte_length": bundle["receipt"]["stored_payload_byte_length"],
        "stored_payload_sha256": bundle["receipt"]["stored_payload_sha256"], "storage_protection_profile": bundle["receipt"]["storage_protection_profile"],
        "wrapping_profile_id": bundle["receipt"]["wrapping_profile_id"], "wrapping_profile_version": bundle["receipt"]["wrapping_profile_version"],
        "wrapping_algorithm": bundle["receipt"]["wrapping_algorithm"], "owner_wrap_key_id": f.WRAP_KEY, "owner_source_key_id": f.SOURCE_KEY,
        "owner_source_signature_verified": True, "compiled_pin_sha256": f.h("compiled-pin"), "deployment_binding_digest": f.h("deployment"),
        "source_cutoff_at": "2026-12-30T07:52:00.000000Z", "source_snapshot_at": bundle["manifest"]["source_snapshot_at"],
        "ceremony_id": bundle["manifest"]["ceremony_id"], "ceremony_nonce": bundle["manifest"]["ceremony_nonce"], "ceremony_sequence": 1,
        "audit_entry_ref_token": bundle["audit_ref"], "audit_entry_byte_length": len(bundle["audit_raw"]), "audit_entry_sha256": sha256_hex(bundle["audit_raw"]),
        "artifact_pins": copy.deepcopy(bundle["pins"]), "owner_recovery_policy": "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1",
        "backup_lineage_id": bundle["manifest"]["backup_lineage_id"], "backup_rotation_generation": 1,
        "previous_backup_fact_id": None, "previous_backup_manifest_sha256": None,
    }
    return record

def legacy_journal() -> tuple[dict[str, Any], bytes]:
    migration = migration_record(); auth_raw = raw(local_auth_evidence(f.decision(), f.registry()))
    return _legacy_journal(migration, auth_raw)

def recovery_audit(recovery_raw: bytes, recovery_id: str, audit_id: str) -> tuple[dict[str, Any], bytes]:
    record = {
        "record_type": "owner_trusted_backup_custody_audit_entry", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "audit_entry_id": audit_id, "audit_action": "RECOVERY_RECORDED",
        "owner_source_anchor_id": f.SOURCE_ANCHOR, "owner_admin_key_id": f.ADMIN_KEY, "ceremony_id": f.uid(1306),
        "ceremony_nonce": f.nonce("recovery-audit"), "ceremony_sequence": 1, "audit_sequence": 1,
        "previous_audit_entry_ref_token": None, "previous_audit_entry_sha256": None,
        "appended_at": "2026-12-30T09:10:00.000000Z", "never_public": True, "recovery_id": recovery_id,
        "recovery_record_ref_token": "r3recovery:" + recovery_id, "recovery_record_byte_length": len(recovery_raw),
        "recovery_record_sha256": sha256_hex(recovery_raw),
    }
    sign_record(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1")
    return record, raw(record)

def recovery_pair(variant: str = "existing_lineage") -> tuple[dict[str, Any], dict[str, Any], tuple[dict[str, Any], bytes], dict[str, Any], bytes]:
    prior_entry, prior_raw = _PRE_BUNDLE["lineage"], _PRE_BUNDLE["lineage_raw"]
    if variant == "existing_lineage":
        lineage_id = f.LINEAGE; prior_gen = 1; prior_fact = prior_entry["backup_fact_id"]; new_fact = f.uid(1302); prior_entries = ((prior_entry, prior_raw),)
    elif variant == "new_lineage":
        lineage_id = f.uid(1350); prior_gen = 0; prior_fact = prior_entry["backup_fact_id"]; new_fact = f.uid(1302); prior_entries = ()
    elif variant == "bad_prior":
        lineage_id = f.LINEAGE; prior_gen = 1; prior_fact = f.uid(4986); new_fact = f.uid(1302); prior_entries = ((prior_entry, prior_raw),)
    elif variant == "bad_gen":
        lineage_id = f.LINEAGE; prior_gen = 2; prior_fact = prior_entry["backup_fact_id"]; new_fact = f.uid(1302); prior_entries = ((prior_entry, prior_raw),)
    elif variant == "bad_newgen":
        lineage_id = f.uid(1350); prior_gen = 1; prior_fact = prior_entry["backup_fact_id"]; new_fact = f.uid(1302); prior_entries = ()
    elif variant == "fact_reuse":
        lineage_id = f.LINEAGE; prior_gen = 1; prior_fact = prior_entry["backup_fact_id"]; new_fact = prior_fact; prior_entries = ((prior_entry, prior_raw),)
    else:
        raise AssertionError(variant)
    nonce = f.nonce("recovery-" + variant); nr = strict_b64url_decode(nonce, 32)
    nsha = domain_hash("adbflow.owner_backup.recovery_authorization_nonce.v1", nr)
    fp = domain_hash("adbflow.owner_backup.authorization_nonce_fingerprint.v1", nr)
    rid = f.uid(1303); audit_id = f.uid(1305)
    claim = {
        "record_type": "owner_backup_recovery_nonce_ledger_entry", "schema_version": "owner_backup_recovery_nonce_ledger_entry.v1",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "recovery_id": rid, "recovery_authorization_nonce_sha256": nsha,
        "nonce_fingerprint": fp, "prior_backup_fact_id": prior_fact, "new_backup_fact_id": new_fact,
        "new_backup_lineage_id": lineage_id, "new_backup_rotation_generation": prior_gen + 1, "owner_admin_key_id": f.ADMIN_KEY,
        "recorded_at": "2026-12-30T09:00:00.000000Z", "never_public": True,
    }
    sign_record(claim, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_nonce_ledger_entry.v1")
    recovery = {
        "recovery_id": rid, "schema_version": "owner_trusted_backup_recovery_record.v1", "contract_id": "adbflow-phase1-v2-hardened-r3",
        "prior_backup_fact_id": prior_fact, "new_backup_fact_id": new_fact, "new_backup_lineage_id": lineage_id,
        "new_backup_rotation_generation": prior_gen + 1, "recovery_authorization_nonce_sha256": nsha,
        "recovery_authorization_nonce": nonce, "reason": "OWNER_KEY_LOST",
        "confirmation_text": "CONFIRM_OWNER_OFFLINE_BACKUP_RECOVERY_REAUTHORIZATION", "ceremony_id": f.uid(1304),
        "ceremony_nonce": f.nonce("recovery-ceremony"), "authorized_at": "2026-12-30T09:00:00.000000Z",
        "owner_admin_key_id": f.ADMIN_KEY, "audit_entry_ref_token": "r3audit:" + audit_id, "never_public": True,
    }
    sign_record(recovery, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_record.v1")
    audit, audit_raw = recovery_audit(raw(recovery), rid, audit_id)
    return claim, recovery, prior_entries, audit, audit_raw

def retirement(action: str = "RETIRE_FACT") -> tuple[dict[str, Any], dict[str, Any], bytes]:
    record = f.retirement(action, f.COPY_A if action == "DESTROY_COPY" else None)
    audit_id = f.uid(1402)
    audit = {
        "record_type": "owner_trusted_backup_custody_audit_entry", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "audit_entry_id": audit_id, "audit_action": "RETIREMENT_RECORDED",
        "owner_source_anchor_id": f.SOURCE_ANCHOR, "owner_admin_key_id": f.ADMIN_KEY, "ceremony_id": f.uid(1403),
        "ceremony_nonce": f.nonce("retire-audit"), "ceremony_sequence": 1, "audit_sequence": 1,
        "previous_audit_entry_ref_token": None, "previous_audit_entry_sha256": None,
        "appended_at": "2027-01-03T00:00:05.000000Z", "never_public": True,
        "retirement_id": record["retirement_id"], "retirement_record_ref_token": "r3retire:" + record["retirement_id"],
        "retirement_record_byte_length": len(raw(record)), "retirement_record_sha256": sha256_hex(raw(record)),
    }
    sign_record(audit, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1")
    record["audit_entry_ref_token"] = "r3audit:" + audit_id
    sign_record(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.retirement_record.v1")
    audit["retirement_record_byte_length"] = len(raw(record)); audit["retirement_record_sha256"] = sha256_hex(raw(record))
    sign_record(audit, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1")
    return record, audit, raw(audit)

def protected_result() -> dict[str, Any]:
    return {
        "schema_version": "pre_r1_key_upgrade_result.v1", "contract_id": "adbflow-phase1-v2-hardened-r3", "request_id": f.uid(1901),
        "action": "PRE_R1_UPGRADE", "result_state": "COMPLETED", "reason_code": "OK", "exit_code": 0,
        "verified": True, "verified_scope": "KEY_VERIFIER", "write_dispatched": True, "observed_transition": True,
        "idempotent_replay": False, "recovery_required": False, "never_public": True,
    }

def _base(**fields: Any) -> dict[str, Any]:
    return {"context_version": CTX_VERSION, **fields}

def _registry_ctx(now: str = NOW) -> dict[str, Any]:
    return _base(now=now, owner_trust_registry=(f.registry(), raw(f.registry())))

def context_base() -> dict[str, Any]:
    return _base()

def context_audit(sequence: int = 1) -> dict[str, Any]:
    previous = None if sequence == 1 else backup_audit(1)
    return _base(now=NOW, previous_audit=previous, expected_source_anchor_id=f.SOURCE_ANCHOR,
                 expected_owner_admin_key_id=f.ADMIN_KEY, expected_lineage_id=f.LINEAGE)

def context_audit_retirement(record: dict[str, Any], audit_raw: bytes) -> dict[str, Any]:
    return _base(now="2027-01-03T00:00:10.000000Z", previous_audit=None,
                 expected_source_anchor_id=f.SOURCE_ANCHOR, expected_owner_admin_key_id=f.ADMIN_KEY,
                 raw_by_ref={"r3retire:" + record["retirement_id"]: raw(record)},
                 audit_raw_by_ref={record["audit_entry_ref_token"]: audit_raw})

def context_audit_recovery(recovery: dict[str, Any], audit_raw: bytes) -> dict[str, Any]:
    return _base(now=NOW, previous_audit=None, expected_source_anchor_id=f.SOURCE_ANCHOR,
                 expected_owner_admin_key_id=f.ADMIN_KEY, raw_by_ref={"r3recovery:" + recovery["recovery_id"]: raw(recovery)},
                 audit_raw_by_ref={recovery["audit_entry_ref_token"]: audit_raw})

def context_bundle_maps(bundle: dict[str, Any], **extra: Any) -> dict[str, Any]:
    return _base(now=NOW, previous_audit=None, expected_source_anchor_id=f.SOURCE_ANCHOR,
        expected_owner_admin_key_id=f.ADMIN_KEY, expected_lineage_id=f.LINEAGE,
        custody_audit_raw_by_ref={bundle["audit_ref"]: bundle["audit_raw"]},
        lineage_raw_by_ref={bundle["lineage_ref"]: bundle["lineage_raw"]},
        raw_by_ref={bundle["receipt_ref"]: bundle["receipt_raw"], bundle["manifest_ref"]: bundle["manifest_raw"]},
        previous_lineage_entry=None, previous_manifest_raw=None, prior_lineage_entries=(),
        owner_trust_registry=(f.registry(), raw(f.registry())), **extra)

def context_artifact_pins() -> dict[str, Any]:
    return context_bundle_maps(_PRE_BUNDLE)

def context_receipt() -> dict[str, Any]:
    return context_bundle_maps(_PRE_BUNDLE)

def context_manifest() -> dict[str, Any]:
    return context_bundle_maps(_PRE_BUNDLE)

def context_proof() -> dict[str, Any]:
    decision = f.decision(); auth = local_auth_evidence(decision, f.registry())
    journal_obj = journal("CONSUMPTION_AUTHORED")
    return context_bundle_maps(_PRE_BUNDLE, owner_decision=(decision, raw(decision)),
        authorization_evidence=(auth, raw(auth)), journal=(journal_obj, raw(journal_obj)))

def context_journal(record: dict[str, Any]) -> dict[str, Any]:
    revisions = journal_revisions()
    if record.get("rollback_step") in {"ROLLBACK_PLAN_PERSISTED", "ROLLBACK_VERIFIER_ABSENT_VERIFIED", "ROLLBACK_FACTS_VERIFIED"}:
        revisions = revisions[:5] + rollback_journals()
    previous_raw = next((item_raw for item, item_raw in revisions if item["revision"] == record["revision"] - 1), None)
    return context_bundle_maps(_PRE_BUNDLE, previous_journal_raw=previous_raw,
                               observed_journal_outputs=tuple(copy.deepcopy(record["planned_new_outputs"])))

def state_use_record(existing: bool = False) -> dict[str, Any]:
    decision = f.decision(); registry = f.registry(); registry_raw = raw(registry); auth = local_auth_evidence(decision, registry)
    journal_obj = journal("CONSUMPTION_AUTHORED")
    return {
        "record_type": "authorization_decision_use_record", "schema_version": "2.3",
        "contract_id": "adbflow-phase1-v2-hardened-r3", "authorization_decision_token_sha256": decision_token(decision),
        "authorization_decision_id": decision["authorization_decision_id"], "authorization_record_id": auth["authorization_record_id"],
        "journal_id": journal_obj["journal_id"], "actor_binding_digest": decision["actor_binding_digest"],
        "state_root_binding_digest": decision["state_root_binding_digest"], "installation_binding_digest": INSTALLATION,
        "authority_epoch_state": "PINNED", "authority_epoch_pin": 1, "owner_admin_key_id": registry["owner_admin_key_id"],
        "owner_trust_registry_id": registry["registry_id"], "owner_trust_registry_sha256": sha256_hex(registry_raw),
        "used_at": "2026-12-30T09:00:00.000000Z", "never_public": True,
    }

def context_state_use(record: dict[str, Any], existing: bool = False) -> dict[str, Any]:
    decision = f.decision(); registry = f.registry(); auth = local_auth_evidence(decision, registry); journal_obj = journal("CONSUMPTION_AUTHORED")
    return _base(now=NOW, owner_decision=(decision, raw(decision)), authorization_evidence=(auth, raw(auth)),
                 journal=(journal_obj, raw(journal_obj)), owner_trust_registry=(registry, raw(registry)),
                 epoch_state="PINNED", epoch_pin=1, existing_state_use_raw=raw(record) if existing else None)

def context_local_auth() -> dict[str, Any]:
    decision = f.decision(); return _base(now=NOW, owner_decision=(decision, raw(decision)),
                                           owner_trust_registry=(f.registry(), raw(f.registry())))

def context_decision() -> dict[str, Any]:
    return _base(now=NOW)

def nonce_second() -> tuple[dict[str, Any], bytes, tuple[dict[str, Any], bytes]]:
    first, first_raw = f.nonce_ledger(1)
    second, second_raw = nonce_ledger(2)
    return second, second_raw, (first, first_raw)

def context_nonce(seq: int = 1) -> dict[str, Any]:
    if seq == 1:
        return _base(previous_nonce_ledger=None, nonce_ledger_chain=(), cross_ledger_fingerprints=frozenset())
    _, _, first = nonce_second()
    return _base(previous_nonce_ledger=first, nonce_ledger_chain=(first,), cross_ledger_fingerprints=frozenset())

def context_consumption(record: dict[str, Any], existing: bool = False, subject_override: bytes | None = None) -> dict[str, Any]:
    if record["subject_kind"] == "PRE_R1_KEY_UPGRADE_PROOF":
        ctx = context_proof(); subject = proof_record()
    else:
        migration = migration_record(); legacy, _ = legacy_journal()
        ctx = context_bundle_maps(_LEGACY_BUNDLE, owner_decision=(f.decision(), raw(f.decision())),
            authorization_evidence=(local_auth_evidence(f.decision(), f.registry()), raw(local_auth_evidence(f.decision(), f.registry()))),
            journal=(legacy, raw(legacy)))
        subject = migration
    subject_raw = subject_override if subject_override is not None else raw(subject)
    ctx.update(subject_raw_by_ref={record["subject_id"]: subject_raw}, existing_consumption_raw=raw(record) if existing else None,
               epoch_state="PINNED", epoch_pin=1, expected_installation_binding_digest=INSTALLATION)
    return ctx

def context_migration() -> dict[str, Any]:
    legacy, _ = legacy_journal(); decision = f.decision(); auth = local_auth_evidence(decision, f.registry())
    return context_bundle_maps(_LEGACY_BUNDLE, owner_decision=(decision, raw(decision)),
        authorization_evidence=(auth, raw(auth)), journal=(legacy, raw(legacy)),
        expected_installation_binding_digest=INSTALLATION)

def context_lineage(gen: int = 1) -> dict[str, Any]:
    if gen == 1:
        return _base(now=NOW, previous_lineage_entry=None, previous_manifest_raw=None, prior_lineage_entries=(),
                     expected_owner_admin_key_id=f.ADMIN_KEY)
    prior = _PRE_BUNDLE["lineage"]; return _base(now=NOW, previous_lineage_entry=(prior, _PRE_BUNDLE["lineage_raw"]),
        previous_manifest_raw=_PRE_BUNDLE["manifest_raw"], prior_lineage_entries=((prior, _PRE_BUNDLE["lineage_raw"]),),
        expected_owner_admin_key_id=f.ADMIN_KEY)

def context_retirement(record: dict[str, Any], audit_raw: bytes) -> dict[str, Any]:
    return _base(now="2027-01-03T00:00:10.000000Z", fact_copy_ids=(f.COPY_A, f.COPY_B),
                 prior_retire=record["action"] == "DESTROY_COPY", expected_owner_admin_key_id=f.ADMIN_KEY,
                 expected_source_anchor_id=f.SOURCE_ANCHOR, previous_audit=None,
                 audit_raw_by_ref={record["audit_entry_ref_token"]: audit_raw},
                 raw_by_ref={"r3retire:" + record["retirement_id"]: raw(record)})

def context_recovery_claim(claim: dict[str, Any], recovery: dict[str, Any], entries: tuple[tuple[dict[str, Any], bytes], ...],
                           audit_raw: bytes, existing: bool = False, cross: frozenset[str] = frozenset()) -> dict[str, Any]:
    return _base(now=NOW, cross_ledger_fingerprints=cross, existing_recovery_claim_raw=raw(claim) if existing else None,
        recovery_record=(recovery, raw(recovery)), prior_lineage_entries=entries, audit_raw_by_ref={recovery["audit_entry_ref_token"]: audit_raw},
        raw_by_ref={"r3recovery:" + recovery["recovery_id"]: raw(recovery)}, previous_audit=None,
        expected_source_anchor_id=f.SOURCE_ANCHOR, expected_owner_admin_key_id=f.ADMIN_KEY)

def context_recovery_record(claim: dict[str, Any], recovery: dict[str, Any], entries: tuple[tuple[dict[str, Any], bytes], ...],
                            audit_raw: bytes, cross: frozenset[str] = frozenset()) -> dict[str, Any]:
    return _base(now=NOW, cross_ledger_fingerprints=cross, recovery_claim=(claim, raw(claim)), prior_lineage_entries=entries,
        audit_raw_by_ref={recovery["audit_entry_ref_token"]: audit_raw}, raw_by_ref={"r3recovery:" + recovery["recovery_id"]: raw(recovery)},
        previous_audit=None, expected_source_anchor_id=f.SOURCE_ANCHOR, expected_owner_admin_key_id=f.ADMIN_KEY)
