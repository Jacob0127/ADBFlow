"""QA-only stdlib rule oracle for Architecture R3 A-KEY-011 draft v0.1.

The reviewed Architecture input is explicitly DRAFT, not frozen authority and
not an implementation. This module therefore models only closed-shape, pin,
domain, cutoff, ordering, ledger, rollback and leak rules for independent QA
vectors. It does not import or execute runtime code, use real Owner keys,
create a real backup, or claim production cryptographic/OS/medium durability.

Synthetic signatures here are TEST_ONLY HMAC parity tags. Production
ECDSA-P256/CNG signature verification and physical durability remain
NOT_RUN/UNVERIFIED until an approved new authority and real resources exist.
"""

from __future__ import annotations

import base64
import binascii
import copy
import hashlib
import hmac
import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any


DRAFT_ID = "ADBFLOW-V22-R3-AKEY011-OWNER-TRUSTED-BACKUP-DRAFT-0.1"
DRAFT_STATUS = "DRAFT_FOR_GOVERNANCE_AND_QA_VECTOR_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY"
DRAFT_SHA256 = "22ff64e5f99935befa7d8a624dc3dfac2224100251fb2a3aec2b6685cda1744a"
DRAFT_BYTES = 41607
DRAFT_MANIFEST_SHA256 = "dafdd68bca1078539830906fb70fc508c6cef04d7c07716c1909f780bb75c633"
DRAFT_MANIFEST_BYTES = 3460

AUTHORITY_FREEZE = {
    "commit": "6dea75f225b86252130b02be914828727a85187a",
    "tree": "51632f327fa57d524b8c77ea8644e310954906c1",
    "tag": "adbflow-v2.2-r2-authoritative-freeze-corrected",
    "tag_object": "35c0b5b3387232746beeb76cb205cac3ca1d7cda",
}

# Test-only placeholder values. They must not be copied into a future frozen
# contract as though they were already approved R3 identifiers.
R3_SCHEMA_VERSION = "TEST_ONLY_R3_DRAFT_REVIEW_SCHEMA_v0_1"
R3_CONTRACT_ID = "adbflow-v22-r3-draft-review-only-not-authority"
R3_TOOL_VERSION = "TEST_ONLY_R3_DRAFT_REVIEW_TOOL_v0_1"
SYNTHETIC_SIGNATURE_ALGORITHM = "TEST_ONLY_SYNTHETIC_HMAC_SHA256_PARITY_ONLY"
PRODUCTION_SIGNATURE_STATUS = "NOT_RUN_UNVERIFIED_PRODUCTION_ECDSA_P256_CNG"
REAL_DURABILITY_STATUS = "NOT_RUN_UNVERIFIED_OWNER_CUSTODY_MEDIUM_OS_POWER_RESOURCES_ABSENT"

PURPOSE_PRE_R1 = "PRE_R1_KEY_UPGRADE"
PURPOSE_LEGACY = "LEGACY_90C_MIGRATION"
ALLOWED_PURPOSES = (PURPOSE_PRE_R1, PURPOSE_LEGACY)

PROFILE_P0 = "OWNER_ONLY_ACL_PROTECTED_MEDIUM_V1"
PROFILE_P1 = "OWNER_APPROVED_WRAPPED_MEDIUM_V1"
TEST_ONLY_P1_WRAP_PROFILE = "TEST_ONLY_WRAPPER_PARITY_ONLY_NOT_A_PRODUCTION_PROFILE"

OWNER_MODE = "OWNER_TRUSTED_BACKUP_SOURCE"
DISALLOWED_PRODUCTION_MODES = {
    "QA_HARNESS_BACKUP",
    "AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE",
    "PROTECTED_CANONICAL_CONSISTENCY",
    "PROOF_FREE_VIRGIN",
    "HASH_CURRENT_K",
}

TEST_ONLY_TIMESTAMP = "2026-12-30T07:00:00.000000Z"
TEST_ONLY_ACTIVE_FROM = "2026-12-30T07:00:00.000000Z"
TEST_ONLY_ACTIVE_UNTIL = "2027-01-30T07:00:00.000000Z"
TEST_ONLY_SOURCE_CREATED = "2026-12-30T07:50:00.000000Z"
TEST_ONLY_SOURCE_CUTOFF = "2026-12-30T07:55:00.000000Z"
TEST_ONLY_RECEIPT_CREATED = "2026-12-30T08:00:00.000000Z"
TEST_ONLY_MANIFEST_CREATED = "2026-12-30T08:00:01.000000Z"
TEST_ONLY_UPGRADE_NOW = "2026-12-30T09:00:00.000000Z"

UUID4_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
B64URL_RE = re.compile(r"^[A-Za-z0-9_-]+$")
UTC_MICRO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$")
ROLE_TOKEN_RE = re.compile(r"^r3backup:[0-9a-f-]{36}:(manifest|receipt|payload)$")
MAX_SMALL_TEXT = 4096


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_v1_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def strict_json(raw: bytes) -> Any:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                raise ValueError("DUPLICATE_JSON_KEY")
            result[key] = value
        return result

    def reject_constant(value: str) -> Any:
        raise ValueError("NONFINITE_JSON_CONSTANT:" + value)

    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=reject_constant)


def b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def b64url_decode(text: object) -> bytes | None:
    if type(text) is not str or not text or "=" in text or B64URL_RE.fullmatch(text) is None:
        return None
    try:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except (binascii.Error, ValueError):
        return None


def utc_microseconds(text: object) -> int:
    if type(text) is not str or UTC_MICRO_RE.fullmatch(text) is None:
        raise ValueError("STRICT_UTC_MICROSECOND_RFC3339_REQUIRED")
    parsed = datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (parsed - epoch) // timedelta(microseconds=1)


def is_uuid4(value: object) -> bool:
    return type(value) is str and UUID4_RE.fullmatch(value) is not None


def is_hex64(value: object) -> bool:
    return type(value) is str and HEX64_RE.fullmatch(value) is not None and value != "0" * 64


def _test_only_key_material(label: str) -> bytes:
    return hashlib.sha256(("ITEM256_TEST_ONLY_ONLY:" + label).encode("ascii")).digest()


def test_only_public_key_id(label: str) -> str:
    return sha256_hex(b"ITEM256_TEST_ONLY_PUBLIC_KEY_LABEL\x00" + label.encode("ascii") + _test_only_key_material(label))


def synth_sign(label: str, domain: str, core_bytes: bytes) -> str:
    payload = domain.encode("ascii") + b"\x00" + core_bytes
    return b64url_encode(hmac.new(_test_only_key_material(label), payload, hashlib.sha256).digest())


def synth_verify(label: str, domain: str, core_bytes: bytes, signature: object) -> bool:
    if type(signature) is not str:
        return False
    expected = synth_sign(label, domain, core_bytes)
    return hmac.compare_digest(expected, signature)


def _role_token(fact_id: str, role: str) -> str:
    return "r3backup:" + fact_id + ":" + role


def _verify_role_token(token: object, fact_id: str, role: str) -> bool:
    return token == _role_token(fact_id, role) and type(token) is str and ROLE_TOKEN_RE.fullmatch(token) is not None


def built_legacy_90c_raw() -> bytes:
    record = {
        "schema_version": "1.0",
        "canonical_device_key": sha256_hex(b"ITEM256_TEST_ONLY_LEGACY_DEVICE"),
        "operation": "ARM",
        "intent_id": "25600000-0000-4000-8000-000000000010",
        "phase": "ARMED",
        "created_at": "2026-12-30T07:40:00.000000Z",
    }
    return (json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def validate_legacy_90c_raw(raw: object) -> list[str]:
    if type(raw) is not bytes:
        return ["LEGACY_90C_RAW_NOT_BYTES"]
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n") or b"\r" in raw:
        return ["LEGACY_90C_RAW_MUST_BE_ONE_ASCII_LF_TERMINATED_RECORD"]
    try:
        obj = strict_json(raw)
        expected_fields = {"schema_version", "canonical_device_key", "operation", "intent_id", "phase", "created_at"}
        if type(obj) is not dict or set(obj) != expected_fields:
            return ["LEGACY_90C_RAW_CLOSED_SIX_FIELD_SCHEMA"]
        canonical = json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"
        errors: list[str] = []
        if canonical != raw:
            errors.append("LEGACY_90C_RAW_NOT_CANONICAL_ASCII_COMPACT_SORTED_LF")
        if obj.get("schema_version") != "1.0":
            errors.append("LEGACY_90C_RAW_SCHEMA_VERSION_NOT_1_0")
        if not is_hex64(obj.get("canonical_device_key")):
            errors.append("LEGACY_90C_RAW_DEVICE_KEY_INVALID")
        return errors
    except Exception as exc:
        return ["LEGACY_90C_RAW_JSON_INVALID:" + type(exc).__name__]


def owner_source_binding_digest_test_only(actor_digest: str, anchor_id: str, key_id: str) -> str:
    raw = canonical_v1_bytes({"actor": actor_digest, "anchor_id": anchor_id, "key_id": key_id})
    return sha256_hex(b"ITEM256_TEST_ONLY_OWNER_SOURCE_BINDING_ASSUMPTION\x00" + raw)


def registry_source_digest_test_only(registry_id: str, issuer_key_id: str, source_key_id: str) -> str:
    raw = canonical_v1_bytes({"registry_id": registry_id, "issuer_key_id": issuer_key_id, "source_key_id": source_key_id})
    return sha256_hex(b"ITEM256_TEST_ONLY_OWNER_REGISTRY_SOURCE_DIGEST_ASSUMPTION\x00" + raw)


def deployment_binding_digest_draft(proposed: dict[str, Any]) -> str:
    fields = {
        "owner_trust_registry_id": proposed["owner_trust_registry_id"],
        "owner_trust_registry_sha256": proposed["owner_trust_registry_sha256"],
        "fixed_config_root_id": proposed["fixed_config_root_id"],
        "relative_path": proposed["relative_path"],
        "owner_backup_source_root_id": proposed["owner_backup_source_root_id"],
        "owner_backup_source_policy_id": proposed["owner_backup_source_policy_id"],
        "owner_backup_source_policy_version": proposed["owner_backup_source_policy_version"],
        "allowed_purposes": proposed["allowed_purposes"],
        "storage_protection_profile": proposed["storage_protection_profile"],
        "build_code_identity": proposed["build_code_identity"],
    }
    return sha256_hex(b"adbflow.owner_backup.deployment_binding.v1\x00" + canonical_v1_bytes(fields))


MANIFEST_COMMON_FIELDS = {
    "record_type", "schema_version", "contract_id", "never_public",
    "backup_fact_id", "backup_purpose", "manifest_generated_at", "tool_id", "tool_version",
    "source_owner_actor_kind", "owner_actor_binding_digest", "owner_source_anchor_id",
    "owner_source_binding_digest", "owner_trust_registry_id", "owner_trust_registry_sha256",
    "owner_trust_registry_byte_length", "owner_source_key_id", "signature_algorithm",
    "manifest_signature_b64url", "subject_kind", "subject_contract_id", "subject_schema_version",
    "subject_original_byte_length", "subject_original_sha256", "logical_payload_format",
    "logical_payload_byte_length", "logical_payload_sha256", "stored_payload_byte_length",
    "stored_payload_sha256", "storage_protection_profile", "backup_source_role",
    "bundle_ref_token", "creation_receipt_ref_token", "creation_receipt_byte_length",
    "creation_receipt_sha256", "durable_copy_generation", "backup_policy_id",
    "backup_policy_version", "source_created_at", "source_cutoff_policy_version",
    "archive_fact_id", "source_prior_evidence_sha256", "manifest_digest_input",
}
PRE_R1_MANIFEST_FIELDS = {
    "key_byte_length", "key_sha256", "canonical_device_key_internal", "expected_device_ref",
    "expected_existing_keyed_alias", "expected_existing_keyed_masked_serial",
    "display_domain_version", "display_formula_version",
}
MIGRATION_MANIFEST_FIELDS = {
    "source_intent_id", "source_record_type", "source_contract_id", "source_schema_version",
}
P1_MANIFEST_FIELDS = {"wrapping_profile_id"}
LOGICAL_COMMON_FIELDS = {
    "record_type", "schema_version", "contract_id", "backup_fact_id", "backup_purpose",
    "subject_original_byte_length", "subject_original_sha256", "never_public",
}
LOGICAL_PRE_R1_FIELDS = {"key_byte_length", "key_material_b64url"}
LOGICAL_OPTIONAL_SNAPSHOT_FIELDS = {
    "canonical_device_key_internal", "expected_device_ref", "expected_existing_keyed_alias",
    "expected_existing_keyed_masked_serial", "display_domain_version", "display_formula_version",
}
LOGICAL_MIGRATION_FIELDS = {"legacy_raw_b64url"}
RECEIPT_FIELDS = {
    "record_type", "schema_version", "contract_id", "receipt_id", "backup_fact_id",
    "backup_purpose", "subject_original_byte_length", "subject_original_sha256",
    "logical_payload_byte_length", "logical_payload_sha256", "stored_payload_byte_length",
    "stored_payload_sha256", "backup_source_anchor_id", "backup_source_binding_digest",
    "owner_source_key_id", "created_at", "source_cutoff_at", "durability_observation",
    "backup_writer_tool_id", "backup_writer_tool_version", "owner_source_signature", "never_public",
}
DURABILITY_FIELDS = {
    "payload_write_completed", "payload_fsync_or_flush_ok", "directory_metadata_flush_ok",
    "reopen_read_length", "reopen_read_sha256", "identity_match", "medium_profile",
}
REGISTRY_TOP_FIELDS = {
    "record_type", "schema_version", "contract_id", "registry_id", "registry_version",
    "configured_at", "configured_by", "source_binding_digest", "entries", "never_public",
}
REGISTRY_ENTRY_FIELDS = {
    "anchor_id", "anchor_kind", "anchor_binding_digest", "allowed_actor_kind",
    "allowed_authorization_source", "qa_harness_ref", "backup_source_kind",
    "active_from", "active_until", "status", "never_public",
}
MISSING = object()


def make_test_only_fixture(
    *,
    purpose: str = PURPOSE_PRE_R1,
    profile: str = PROFILE_P0,
    backup_fact_id: str = "25600000-0000-4000-8000-000000000001",
    registry_id: str = "25600000-0000-4000-8000-000000000101",
    issuer_anchor_id: str = "25600000-0000-4000-8000-000000000201",
    source_anchor_id: str = "25600000-0000-4000-8000-000000000202",
) -> dict[str, Any]:
    """Build one closed TEST_ONLY synthetic bundle; never a real backup."""
    if purpose not in ALLOWED_PURPOSES or profile not in {PROFILE_P0, PROFILE_P1}:
        raise ValueError("TEST_ONLY_FIXTURE_ARGUMENT_INVALID")
    k_raw = _test_only_key_material("PRE_R1_INSTALLATION_KEY_32_BYTES")
    legacy_raw = built_legacy_90c_raw()
    subject_original = k_raw if purpose == PURPOSE_PRE_R1 else legacy_raw
    issuer_key_id = test_only_public_key_id("OWNER_ISSUER")
    source_key_id = test_only_public_key_id("OWNER_SOURCE")
    issuer_actor_binding = sha256_hex(b"ITEM256_TEST_ONLY_OWNER_ISSUER_ACTOR\x00" + issuer_key_id.encode("ascii"))
    source_binding = owner_source_binding_digest_test_only(issuer_actor_binding, source_anchor_id, source_key_id)
    registry = {
        "record_type": "configured_trust_anchor_registry",
        "schema_version": "2.2",
        "contract_id": "adbflow-phase1-v2-hardened-r2",
        "registry_id": registry_id,
        "registry_version": "r2",
        "configured_at": TEST_ONLY_TIMESTAMP,
        "configured_by": "STATE_ROOT_OWNER",
        "source_binding_digest": registry_source_digest_test_only(registry_id, issuer_key_id, source_key_id),
        "entries": [
            {
                "anchor_id": issuer_anchor_id, "anchor_kind": "ISSUER",
                "anchor_binding_digest": issuer_actor_binding, "allowed_actor_kind": "STATE_ROOT_OWNER",
                "allowed_authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP",
                "qa_harness_ref": None, "backup_source_kind": None,
                "active_from": TEST_ONLY_ACTIVE_FROM, "active_until": TEST_ONLY_ACTIVE_UNTIL,
                "status": "ACTIVE", "never_public": True,
            },
            {
                "anchor_id": source_anchor_id, "anchor_kind": "BACKUP_SOURCE",
                "anchor_binding_digest": source_binding, "allowed_actor_kind": "STATE_ROOT_OWNER",
                "allowed_authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP",
                "qa_harness_ref": None, "backup_source_kind": "OWNER_TRUSTED_DURABLE_BACKUP",
                "active_from": TEST_ONLY_ACTIVE_FROM, "active_until": TEST_ONLY_ACTIVE_UNTIL,
                "status": "ACTIVE", "never_public": True,
            },
        ],
        "never_public": True,
    }
    registry_raw = canonical_v1_bytes(registry)
    registry_sha = sha256_hex(registry_raw)
    payload: dict[str, Any] = {
        "record_type": "owner_trusted_backup_logical_payload",
        "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "backup_fact_id": backup_fact_id, "backup_purpose": purpose,
        "subject_original_byte_length": len(subject_original),
        "subject_original_sha256": sha256_hex(subject_original), "never_public": True,
    }
    if purpose == PURPOSE_PRE_R1:
        payload.update({"key_byte_length": 32, "key_material_b64url": b64url_encode(k_raw)})
    else:
        payload.update({"legacy_raw_b64url": b64url_encode(legacy_raw)})
    logical_raw = canonical_v1_bytes(payload)
    if profile == PROFILE_P0:
        stored_raw = logical_raw
    else:
        stored_raw = b"TEST_ONLY_WRAPPER_PARITY_ONLY\x00" + logical_raw
    receipt_base: dict[str, Any] = {
        "record_type": "owner_trusted_backup_creation_receipt",
        "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "receipt_id": "25600000-0000-4000-8000-000000000301",
        "backup_fact_id": backup_fact_id, "backup_purpose": purpose,
        "subject_original_byte_length": len(subject_original),
        "subject_original_sha256": sha256_hex(subject_original),
        "logical_payload_byte_length": len(logical_raw), "logical_payload_sha256": sha256_hex(logical_raw),
        "stored_payload_byte_length": len(stored_raw), "stored_payload_sha256": sha256_hex(stored_raw),
        "backup_source_anchor_id": source_anchor_id, "backup_source_binding_digest": source_binding,
        "owner_source_key_id": source_key_id, "created_at": TEST_ONLY_RECEIPT_CREATED,
        "source_cutoff_at": TEST_ONLY_SOURCE_CUTOFF,
        "durability_observation": {
            "payload_write_completed": True, "payload_fsync_or_flush_ok": True,
            "directory_metadata_flush_ok": True, "reopen_read_length": len(stored_raw),
            "reopen_read_sha256": sha256_hex(stored_raw), "identity_match": True,
            "medium_profile": profile,
        },
        "backup_writer_tool_id": "adbflow.protected.owner_trusted_backup.create.v1",
        "backup_writer_tool_version": R3_TOOL_VERSION, "never_public": True,
    }
    receipt_sig = synth_sign("OWNER_SOURCE", "adbflow.owner_trusted_backup.receipt.v1", canonical_v1_bytes(receipt_base))
    receipt = dict(receipt_base, owner_source_signature=receipt_sig)
    receipt_raw = canonical_v1_bytes(receipt)
    manifest: dict[str, Any] = {
        "record_type": "owner_trusted_backup_manifest",
        "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID, "never_public": True,
        "backup_fact_id": backup_fact_id, "backup_purpose": purpose,
        "manifest_generated_at": TEST_ONLY_MANIFEST_CREATED,
        "tool_id": "adbflow.test-only.r3-vector-builder", "tool_version": R3_TOOL_VERSION,
        "source_owner_actor_kind": "STATE_ROOT_OWNER", "owner_actor_binding_digest": issuer_actor_binding,
        "owner_source_anchor_id": source_anchor_id, "owner_source_binding_digest": source_binding,
        "owner_trust_registry_id": registry_id, "owner_trust_registry_sha256": registry_sha,
        "owner_trust_registry_byte_length": len(registry_raw), "owner_source_key_id": source_key_id,
        "signature_algorithm": SYNTHETIC_SIGNATURE_ALGORITHM,
        "subject_kind": "PRE_R1_KEY_WITHOUT_VERIFIER" if purpose == PURPOSE_PRE_R1 else "LEGACY_90C_MIGRATION",
        "subject_contract_id": "adbflow-phase1-v2-hardened-r2" if purpose == PURPOSE_PRE_R1 else "adbflow-phase1-v2-hardened-r1",
        "subject_schema_version": "2.2" if purpose == PURPOSE_PRE_R1 else "1.0",
        "subject_original_byte_length": len(subject_original), "subject_original_sha256": sha256_hex(subject_original),
        "logical_payload_format": "OWNER_TRUSTED_BACKUP_LOGICAL_PAYLOAD_V1",
        "logical_payload_byte_length": len(logical_raw), "logical_payload_sha256": sha256_hex(logical_raw),
        "stored_payload_byte_length": len(stored_raw), "stored_payload_sha256": sha256_hex(stored_raw),
        "storage_protection_profile": profile, "backup_source_role": "OWNER_CUSTODY_READ_ONLY_BACKUP",
        "bundle_ref_token": _role_token(backup_fact_id, "payload"),
        "creation_receipt_ref_token": _role_token(backup_fact_id, "receipt"),
        "creation_receipt_byte_length": len(receipt_raw), "creation_receipt_sha256": sha256_hex(receipt_raw),
        "durable_copy_generation": 1, "backup_policy_id": "TEST_ONLY_OWNER_BACKUP_POLICY",
        "backup_policy_version": "0.1-draft-review", "source_created_at": TEST_ONLY_SOURCE_CREATED,
        "source_cutoff_policy_version": "TEST_ONLY_SOURCE_CUTOFF_POLICY_v0_1",
        "archive_fact_id": backup_fact_id, "source_prior_evidence_sha256": None,
        "manifest_digest_input": "EXACT_MANIFEST_JSON_V1_BYTES_SHA256",
    }
    if purpose == PURPOSE_PRE_R1:
        manifest.update({
            "key_byte_length": 32, "key_sha256": sha256_hex(k_raw),
            "canonical_device_key_internal": sha256_hex(b"ITEM256_TEST_ONLY_CANONICAL_DEVICE_KEY"),
            "expected_device_ref": "TEST_ONLY_DEVICE_REF_256",
            "expected_existing_keyed_alias": "TEST_ONLY_KEYED_ALIAS_256",
            "expected_existing_keyed_masked_serial": "TEST-ONLY-MASK-0256",
            "display_domain_version": "TEST_ONLY_DISPLAY_DOMAIN_V1",
            "display_formula_version": "TEST_ONLY_DISPLAY_FORMULA_V1",
        })
    else:
        manifest.update({
            "source_intent_id": "25600000-0000-4000-8000-000000000401",
            "source_record_type": "arm_intent", "source_contract_id": "adbflow-phase1-v2-hardened-r1",
            "source_schema_version": "1.0",
        })
    if profile == PROFILE_P1:
        manifest["wrapping_profile_id"] = TEST_ONLY_P1_WRAP_PROFILE
    manifest_sig = synth_sign("OWNER_SOURCE", "adbflow.owner_trusted_backup.manifest.v1", canonical_v1_bytes(manifest))
    manifest["manifest_signature_b64url"] = manifest_sig
    manifest_raw = canonical_v1_bytes(manifest)
    build_code_identity = sha256_hex(b"ITEM256_TEST_ONLY_FINAL_BUILD_IMPORT_CLOSURE_DIGEST")
    pin_fields: dict[str, Any] = {
        "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "owner_trust_registry_id": registry_id, "owner_trust_registry_byte_length": len(registry_raw),
        "owner_trust_registry_sha256": registry_sha,
        "fixed_config_root_id": "TEST_ONLY_OWNER_ACL_CONFIG_ROOT_ID",
        "relative_path": "trust-anchors.registry.json",
        "owner_backup_source_root_id": "TEST_ONLY_OWNER_BACKUP_ROOT_ID",
        "owner_backup_source_policy_id": "TEST_ONLY_OWNER_BACKUP_POLICY",
        "owner_backup_source_policy_version": "0.1-draft-review",
        "allowed_purposes": list(ALLOWED_PURPOSES),
        "allowed_source_anchor_ids": [source_anchor_id],
        "allowed_source_anchor_bindings": {source_anchor_id: source_binding},
        "source_cutoff_policy_version": "TEST_ONLY_SOURCE_CUTOFF_POLICY_v0_1",
        "storage_protection_profile": profile, "build_code_identity": build_code_identity,
    }
    pin_fields["deployment_binding_digest"] = deployment_binding_digest_draft(pin_fields)
    pin_sha = sha256_hex(canonical_v1_bytes(pin_fields))
    compiled_pin = dict(pin_fields, pin_sha256=pin_sha)
    context = {
        "fixed_config_root_id": pin_fields["fixed_config_root_id"],
        "owner_backup_source_root_id": pin_fields["owner_backup_source_root_id"],
        "owner_backup_source_policy_id": pin_fields["owner_backup_source_policy_id"],
        "owner_backup_source_policy_version": pin_fields["owner_backup_source_policy_version"],
        "storage_protection_profile": profile, "build_code_identity": build_code_identity,
        "allowed_purpose": purpose, "backup_count": 1, "caller_override_used": False,
        "registry_observation_valid": True,
    }
    return {
        "test_only": True, "production_eligible": False,
        "purpose": purpose, "profile": profile, "k_raw": k_raw, "legacy_raw": legacy_raw,
        "subject_original": subject_original, "manifest": manifest, "manifest_raw": manifest_raw,
        "logical_payload": payload, "logical_raw": logical_raw, "stored_raw": stored_raw,
        "receipt": receipt, "receipt_raw": receipt_raw, "registry": registry, "registry_raw": registry_raw,
        "compiled_pin": compiled_pin, "pin_raw": canonical_v1_bytes(pin_fields), "pin_sha256": pin_sha,
        "context": context, "upgrade_now": TEST_ONLY_UPGRADE_NOW,
        "ids": {
            "backup_fact_id": backup_fact_id, "registry_id": registry_id,
            "owner_issuer_anchor_id": issuer_anchor_id, "owner_source_anchor_id": source_anchor_id,
            "owner_issuer_key_id": issuer_key_id, "owner_source_key_id": source_key_id,
            "owner_actor_binding_digest": issuer_actor_binding, "owner_source_binding_digest": source_binding,
        },
    }


def validate_test_only_marker(fixture: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if fixture.get("test_only") is not True or fixture.get("production_eligible") is not False:
        errors.append("TEST_ONLY_FIXTURE_MARKER_INVALID")
    return errors


def validate_fixture(fixture: dict[str, Any], *, allow_test_only: bool = False) -> list[str]:
    """Validate the synthetic bundle shape; never claimed as production crypto."""
    if not allow_test_only:
        return ["TEST_ONLY_SYNTHETIC_OWNER_FIXTURE_NOT_PRODUCTION_NORM"]
    errors = validate_test_only_marker(fixture)
    manifest, manifest_raw = fixture["manifest"], fixture["manifest_raw"]
    try:
        if strict_json(manifest_raw) != manifest or canonical_v1_bytes(manifest) != manifest_raw:
            errors.append("MANIFEST_RAW_NOT_CANONICAL_V1_OR_OBJECT_MISMATCH")
    except Exception:
        errors.append("MANIFEST_RAW_JSON_INVALID")
    errors.extend(validate_manifest(fixture))
    errors.extend(validate_payload(fixture))
    errors.extend(validate_receipt(fixture))
    errors.extend(validate_registry(fixture, now=TEST_ONLY_UPGRADE_NOW))
    errors.extend(validate_compiled_pin(fixture))
    return sorted(set(errors))


def validate_manifest(fixture: dict[str, Any]) -> list[str]:
    manifest = fixture["manifest"]
    purpose = fixture["purpose"]
    profile = fixture["profile"]
    errors: list[str] = []
    allowed = set(MANIFEST_COMMON_FIELDS)
    allowed |= PRE_R1_MANIFEST_FIELDS if purpose == PURPOSE_PRE_R1 else MIGRATION_MANIFEST_FIELDS
    if profile == PROFILE_P1:
        allowed |= P1_MANIFEST_FIELDS
    if set(manifest) != allowed:
        errors.append("MANIFEST_CLOSED_SCHEMA_OR_PURPOSE_FIELDS_MISMATCH")
    if manifest.get("record_type") != "owner_trusted_backup_manifest":
        errors.append("MANIFEST_RECORD_TYPE_INVALID")
    if manifest.get("schema_version") != R3_SCHEMA_VERSION or manifest.get("contract_id") != R3_CONTRACT_ID:
        errors.append("MANIFEST_DRAFT_VERSION_OR_CONTRACT_INVALID")
    if manifest.get("backup_purpose") != purpose or manifest.get("never_public") is not True:
        errors.append("MANIFEST_PURPOSE_OR_NEVER_PUBLIC_INVALID")
    for key in ("backup_fact_id", "owner_source_anchor_id", "owner_trust_registry_id", "archive_fact_id"):
        if not is_uuid4(manifest.get(key)):
            errors.append("MANIFEST_UUIDV4_INVALID:" + key)
    for key in ("owner_actor_binding_digest", "owner_source_binding_digest", "owner_trust_registry_sha256", "owner_source_key_id", "subject_original_sha256", "logical_payload_sha256", "stored_payload_sha256", "creation_receipt_sha256"):
        if not is_hex64(manifest.get(key)):
            errors.append("MANIFEST_NONZERO_DIGEST_INVALID:" + key)
    for key in ("manifest_generated_at", "source_created_at"):
        try:
            utc_microseconds(manifest.get(key))
        except Exception:
            errors.append("MANIFEST_UTC_MICROSECOND_INVALID:" + key)
    if not _verify_role_token(manifest.get("bundle_ref_token"), manifest.get("backup_fact_id", ""), "payload"):
        errors.append("MANIFEST_BUNDLE_ROLE_TOKEN_INVALID")
    if not _verify_role_token(manifest.get("creation_receipt_ref_token"), manifest.get("backup_fact_id", ""), "receipt"):
        errors.append("MANIFEST_RECEIPT_ROLE_TOKEN_INVALID")
    if manifest.get("durable_copy_generation") != 1 or type(manifest.get("durable_copy_generation")) is not int:
        errors.append("MANIFEST_FIRST_DURABLE_COPY_GENERATION_MUST_BE_ONE")
    if manifest.get("source_prior_evidence_sha256") is not None and not is_hex64(manifest.get("source_prior_evidence_sha256")):
        errors.append("MANIFEST_SOURCE_PRIOR_EVIDENCE_PIN_INVALID")
    if manifest.get("manifest_digest_input") != "EXACT_MANIFEST_JSON_V1_BYTES_SHA256":
        errors.append("MANIFEST_DIGEST_INPUT_ALGORITHM_TAG_INVALID")
    if manifest.get("signature_algorithm") != SYNTHETIC_SIGNATURE_ALGORITHM:
        errors.append("MANIFEST_PARITY_SIGNATURE_ALGORITHM_INVALID")
    core = {key: value for key, value in manifest.items() if key != "manifest_signature_b64url"}
    if not synth_verify("OWNER_SOURCE", "adbflow.owner_trusted_backup.manifest.v1", canonical_v1_bytes(core), manifest.get("manifest_signature_b64url")):
        errors.append("OWNER_SOURCE_MANIFEST_SIGNATURE_OR_DOMAIN_INVALID")
    if purpose == PURPOSE_PRE_R1:
        if manifest.get("subject_kind") != "PRE_R1_KEY_WITHOUT_VERIFIER" or manifest.get("key_byte_length") != 32:
            errors.append("PRE_R1_MANIFEST_SUBJECT_KIND_OR_KEY_LENGTH_INVALID")
        if manifest.get("key_sha256") != sha256_hex(fixture["k_raw"]):
            errors.append("PRE_R1_MANIFEST_KEY_SHA256_MISMATCH")
        for key in ("canonical_device_key_internal", "expected_device_ref", "expected_existing_keyed_alias", "expected_existing_keyed_masked_serial", "display_domain_version", "display_formula_version"):
            if type(manifest.get(key)) is not str or not manifest.get(key):
                errors.append("PRE_R1_MANIFEST_FIELD_MISSING:" + key)
    else:
        if manifest.get("subject_kind") != "LEGACY_90C_MIGRATION":
            errors.append("MIGRATION_MANIFEST_SUBJECT_KIND_INVALID")
        if not is_uuid4(manifest.get("source_intent_id")) or manifest.get("source_record_type") != "arm_intent":
            errors.append("MIGRATION_MANIFEST_SOURCE_FACTS_INVALID")
        if manifest.get("subject_original_byte_length") != len(fixture["legacy_raw"]) or manifest.get("subject_original_sha256") != sha256_hex(fixture["legacy_raw"]):
            errors.append("MIGRATION_MANIFEST_SUBJECT_RAW_PINS_MISMATCH")
        if manifest.get("subject_original_byte_length", 0) < 1:
            errors.append("MIGRATION_MANIFEST_SUBJECT_LENGTH_INVALID")
    if profile == PROFILE_P0:
        if "wrapping_profile_id" in manifest or manifest.get("storage_protection_profile") != PROFILE_P0:
            errors.append("P0_MANIFEST_PROFILE_INVALID")
    else:
        if manifest.get("wrapping_profile_id") != TEST_ONLY_P1_WRAP_PROFILE or manifest.get("storage_protection_profile") != PROFILE_P1:
            errors.append("P1_TEST_ONLY_WRAPPING_PROFILE_UNRESOLVED_OR_INVALID")
    if manifest.get("subject_original_byte_length") != len(fixture["subject_original"]) or manifest.get("subject_original_sha256") != sha256_hex(fixture["subject_original"]):
        errors.append("MANIFEST_SUBJECT_RAW_PIN_MISMATCH")
    if manifest.get("logical_payload_byte_length") != len(fixture["logical_raw"]) or manifest.get("logical_payload_sha256") != sha256_hex(fixture["logical_raw"]):
        errors.append("MANIFEST_LOGICAL_PAYLOAD_PIN_MISMATCH")
    if manifest.get("stored_payload_byte_length") != len(fixture["stored_raw"]) or manifest.get("stored_payload_sha256") != sha256_hex(fixture["stored_raw"]):
        errors.append("MANIFEST_STORED_PAYLOAD_PIN_MISMATCH")
    if manifest.get("creation_receipt_byte_length") != len(fixture["receipt_raw"]) or manifest.get("creation_receipt_sha256") != sha256_hex(fixture["receipt_raw"]):
        errors.append("MANIFEST_CREATION_RECEIPT_PIN_MISMATCH")
    return sorted(set(errors))


def validate_payload(fixture: dict[str, Any]) -> list[str]:
    payload, purpose = fixture["logical_payload"], fixture["purpose"]
    errors: list[str] = []
    allowed = set(LOGICAL_COMMON_FIELDS)
    if purpose == PURPOSE_PRE_R1:
        required = set(LOGICAL_COMMON_FIELDS) | LOGICAL_PRE_R1_FIELDS
        allowed = required | LOGICAL_OPTIONAL_SNAPSHOT_FIELDS
    else:
        required = set(LOGICAL_COMMON_FIELDS) | LOGICAL_MIGRATION_FIELDS
        allowed = required
    if not required <= set(payload) <= allowed:
        errors.append("LOGICAL_PAYLOAD_CLOSED_SCHEMA_OR_PURPOSE_FIELDS_INVALID")
    if payload.get("record_type") != "owner_trusted_backup_logical_payload" or payload.get("never_public") is not True:
        errors.append("LOGICAL_PAYLOAD_TYPE_OR_NEVER_PUBLIC_INVALID")
    if payload.get("backup_purpose") != purpose or payload.get("backup_fact_id") != fixture["manifest"].get("backup_fact_id"):
        errors.append("LOGICAL_PAYLOAD_FACT_OR_PURPOSE_MISMATCH")
    if canonical_v1_bytes(payload) != fixture["logical_raw"]:
        errors.append("LOGICAL_PAYLOAD_RAW_NOT_CANONICAL_V1")
    if purpose == PURPOSE_PRE_R1:
        decoded = b64url_decode(payload.get("key_material_b64url"))
        if payload.get("key_byte_length") != 32 or decoded is None or len(decoded) != 32:
            errors.append("PRE_R1_PAYLOAD_KEY_LENGTH_OR_UNPADDED_BASE64URL_INVALID")
        elif decoded != fixture["k_raw"] or payload.get("key_material_b64url") != b64url_encode(decoded):
            errors.append("PRE_R1_PAYLOAD_KEY_CANONICAL_OR_SHA_MISMATCH")
        if payload.get("subject_original_byte_length") != 32 or payload.get("subject_original_sha256") != sha256_hex(decoded or b""):
            errors.append("PRE_R1_PAYLOAD_SUBJECT_KEY_PINS_MISMATCH")
        for key in LOGICAL_OPTIONAL_SNAPSHOT_FIELDS & set(payload):
            if payload[key] != fixture["manifest"].get(key):
                errors.append("PRE_R1_PAYLOAD_SNAPSHOT_DISAGREES_WITH_MANIFEST:" + key)
    else:
        decoded = b64url_decode(payload.get("legacy_raw_b64url"))
        if decoded is None or validate_legacy_90c_raw(decoded):
            errors.append("MIGRATION_PAYLOAD_LEGACY_90C_RAW_OR_BASE64URL_INVALID")
        if payload.get("subject_original_byte_length") != len(decoded or b"") or payload.get("subject_original_sha256") != sha256_hex(decoded or b""):
            errors.append("MIGRATION_PAYLOAD_SUBJECT_RAW_PINS_MISMATCH")
        if decoded != fixture["legacy_raw"]:
            errors.append("MIGRATION_PAYLOAD_LEGACY_RAW_CHANGED")
    if fixture["profile"] == PROFILE_P0 and fixture["stored_raw"] != fixture["logical_raw"]:
        errors.append("P0_STORED_PAYLOAD_MUST_EQUAL_LOGICAL_RAW")
    if fixture["profile"] == PROFILE_P1:
        if not fixture["stored_raw"].startswith(b"TEST_ONLY_WRAPPER_PARITY_ONLY\x00"):
            errors.append("P1_TEST_ONLY_WRAPPER_MARKER_MISSING")
        try:
            if fixture["stored_raw"].split(b"\x00", 1)[1] != fixture["logical_raw"]:
                errors.append("P1_TEST_ONLY_UNWRAP_LOGICAL_PAYLOAD_MISMATCH")
        except IndexError:
            errors.append("P1_TEST_ONLY_UNWRAP_INVALID")
    return sorted(set(errors))


def validate_receipt(fixture: dict[str, Any]) -> list[str]:
    receipt, purpose = fixture["receipt"], fixture["purpose"]
    errors: list[str] = []
    if set(receipt) != RECEIPT_FIELDS:
        errors.append("CREATION_RECEIPT_CLOSED_SCHEMA_INVALID")
    if receipt.get("record_type") != "owner_trusted_backup_creation_receipt" or receipt.get("never_public") is not True:
        errors.append("CREATION_RECEIPT_TYPE_OR_NEVER_PUBLIC_INVALID")
    if not is_uuid4(receipt.get("receipt_id")) or receipt.get("backup_purpose") != purpose:
        errors.append("CREATION_RECEIPT_ID_OR_PURPOSE_INVALID")
    if receipt.get("backup_fact_id") != fixture["manifest"].get("backup_fact_id"):
        errors.append("CREATION_RECEIPT_FACT_MISMATCH")
    for key in ("subject_original_byte_length", "logical_payload_byte_length", "stored_payload_byte_length"):
        if type(receipt.get(key)) is not int or receipt.get(key) <= 0:
            errors.append("CREATION_RECEIPT_BYTE_LENGTH_INVALID:" + key)
    for key in ("subject_original_sha256", "logical_payload_sha256", "stored_payload_sha256", "backup_source_binding_digest", "owner_source_key_id"):
        if not is_hex64(receipt.get(key)):
            errors.append("CREATION_RECEIPT_NONZERO_DIGEST_INVALID:" + key)
    if receipt.get("logical_payload_sha256") != sha256_hex(fixture["logical_raw"]) or receipt.get("stored_payload_sha256") != sha256_hex(fixture["stored_raw"]):
        errors.append("CREATION_RECEIPT_PAYLOAD_PIN_MISMATCH")
    if receipt.get("subject_original_sha256") != sha256_hex(fixture["subject_original"]):
        errors.append("CREATION_RECEIPT_SUBJECT_PIN_MISMATCH")
    try:
        created, cutoff = utc_microseconds(receipt.get("created_at")), utc_microseconds(receipt.get("source_cutoff_at"))
        if cutoff > created:
            errors.append("CREATION_RECEIPT_SOURCE_CUTOFF_AFTER_CREATION")
    except Exception:
        errors.append("CREATION_RECEIPT_UTC_MICROSECOND_TIME_INVALID")
    durability = receipt.get("durability_observation")
    if type(durability) is not dict or set(durability) != DURABILITY_FIELDS:
        errors.append("DURABILITY_OBSERVATION_CLOSED_SCHEMA_INVALID")
    else:
        for key in ("payload_write_completed", "payload_fsync_or_flush_ok", "directory_metadata_flush_ok", "identity_match"):
            if durability.get(key) is not True:
                errors.append("DURABILITY_STATIC_OBSERVATION_NOT_TRUE:" + key)
        if durability.get("reopen_read_length") != len(fixture["stored_raw"]) or durability.get("reopen_read_sha256") != sha256_hex(fixture["stored_raw"]):
            errors.append("DURABILITY_REOPEN_READ_PINS_MISMATCH")
        if durability.get("medium_profile") != fixture["profile"]:
            errors.append("DURABILITY_MEDIUM_PROFILE_MISMATCH")
    core = {key: value for key, value in receipt.items() if key != "owner_source_signature"}
    if not synth_verify("OWNER_SOURCE", "adbflow.owner_trusted_backup.receipt.v1", canonical_v1_bytes(core), receipt.get("owner_source_signature")):
        errors.append("OWNER_SOURCE_RECEIPT_SIGNATURE_OR_DOMAIN_INVALID")
    if receipt.get("backup_source_anchor_id") != fixture["manifest"].get("owner_source_anchor_id") or receipt.get("backup_source_binding_digest") != fixture["manifest"].get("owner_source_binding_digest"):
        errors.append("CREATION_RECEIPT_SOURCE_ANCHOR_BINDING_MISMATCH")
    return sorted(set(errors))


def validate_registry(fixture: dict[str, Any], *, now: str = TEST_ONLY_UPGRADE_NOW) -> list[str]:
    registry = fixture["registry"]
    errors: list[str] = []
    if set(registry) != REGISTRY_TOP_FIELDS:
        errors.append("OWNER_TRUST_REGISTRY_CLOSED_SCHEMA_INVALID")
    try:
        if canonical_v1_bytes(registry) != fixture["registry_raw"]:
            errors.append("OWNER_TRUST_REGISTRY_RAW_NOT_CANONICAL_OR_MISMATCH")
    except Exception:
        errors.append("OWNER_TRUST_REGISTRY_CANONICALIZATION_FAILED")
    if registry.get("configured_by") != "STATE_ROOT_OWNER" or registry.get("never_public") is not True:
        errors.append("OWNER_TRUST_REGISTRY_OWNER_ONLY_OR_NEVER_PUBLIC_INVALID")
    entries = registry.get("entries")
    if type(entries) is not list or len(entries) != 2:
        return sorted(set(errors + ["OWNER_TRUST_REGISTRY_MUST_HAVE_OWNER_ISSUER_AND_BACKUP_SOURCE"]))
    ids: set[str] = set()
    kinds: set[str] = set()
    for entry in entries:
        if type(entry) is not dict or set(entry) != REGISTRY_ENTRY_FIELDS:
            errors.append("OWNER_TRUST_REGISTRY_ENTRY_CLOSED_SCHEMA_INVALID")
            continue
        if not is_uuid4(entry.get("anchor_id")) or entry.get("anchor_id") in ids:
            errors.append("OWNER_TRUST_REGISTRY_ANCHOR_ID_INVALID_OR_DUPLICATE")
        ids.add(entry.get("anchor_id"))
        kinds.add(entry.get("anchor_kind"))
        if not is_hex64(entry.get("anchor_binding_digest")):
            errors.append("OWNER_TRUST_REGISTRY_ANCHOR_BINDING_INVALID")
        if entry.get("allowed_actor_kind") != "STATE_ROOT_OWNER":
            errors.append("R3_PRODUCTION_POSITIVE_MUST_BE_OWNER_ONLY_NO_QA_BL03_OR_OTHER_ACTOR")
        if entry.get("allowed_authorization_source") != "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP" or entry.get("qa_harness_ref") is not None:
            errors.append("OWNER_TRUST_REGISTRY_AUTHORIZATION_SOURCE_OR_QA_TASK_INVALID")
        if entry.get("status") != "ACTIVE" or entry.get("never_public") is not True:
            errors.append("OWNER_TRUST_REGISTRY_ENTRY_NOT_ACTIVE_OR_PUBLIC")
        try:
            af, au, current = utc_microseconds(entry.get("active_from")), utc_microseconds(entry.get("active_until")), utc_microseconds(now)
            if not (af <= current < au):
                errors.append("OWNER_TRUST_REGISTRY_ANCHOR_OUTSIDE_HALF_OPEN_WINDOW")
        except Exception:
            errors.append("OWNER_TRUST_REGISTRY_UTC_TIME_INVALID")
        if entry.get("anchor_kind") == "ISSUER" and entry.get("backup_source_kind") is not None:
            errors.append("OWNER_ISSUER_FORBIDDEN_BACKUP_SOURCE_KIND")
        if entry.get("anchor_kind") == "BACKUP_SOURCE" and entry.get("backup_source_kind") != "OWNER_TRUSTED_DURABLE_BACKUP":
            errors.append("OWNER_BACKUP_SOURCE_KIND_INVALID")
    if kinds != {"ISSUER", "BACKUP_SOURCE"}:
        errors.append("OWNER_TRUST_REGISTRY_REQUIRES_ISSUER_AND_DISTINCT_BACKUP_SOURCE")
    source_entries = [entry for entry in entries if type(entry) is dict and entry.get("anchor_kind") == "BACKUP_SOURCE"]
    manifest = fixture["manifest"]
    if len(source_entries) != 1:
        errors.append("OWNER_BACKUP_SOURCE_ANCHOR_NOT_UNIQUE")
    else:
        source = source_entries[0]
        if source.get("anchor_id") != manifest.get("owner_source_anchor_id") or source.get("anchor_binding_digest") != manifest.get("owner_source_binding_digest"):
            errors.append("MANIFEST_OWNER_SOURCE_ANCHOR_OR_BINDING_MISMATCH")
        expected_source_binding = owner_source_binding_digest_test_only(
            manifest.get("owner_actor_binding_digest", ""),
            fixture["ids"]["owner_source_anchor_id"],
            fixture["ids"]["owner_source_key_id"],
        )
        if manifest.get("owner_source_binding_digest") != expected_source_binding:
            errors.append("OWNER_SOURCE_BINDING_QA_ASSUMPTION_MISMATCH")
    if len(source_entries) == 1 and source_entries[0].get("anchor_id") == next((entry.get("anchor_id") for entry in entries if type(entry) is dict and entry.get("anchor_kind") == "ISSUER"), None):
        errors.append("OWNER_ISSUER_AND_SOURCE_ANCHOR_MUST_DIFFER")
    if manifest.get("owner_trust_registry_byte_length") != len(fixture["registry_raw"]) or manifest.get("owner_trust_registry_sha256") != sha256_hex(fixture["registry_raw"]):
        errors.append("MANIFEST_OWNER_TRUST_REGISTRY_RAW_PIN_MISMATCH")
    return sorted(set(errors))


def validate_compiled_pin(fixture: dict[str, Any]) -> list[str]:
    pin = fixture["compiled_pin"]
    errors: list[str] = []
    expected_fields = {
        "schema_version", "contract_id", "owner_trust_registry_id",
        "owner_trust_registry_byte_length", "owner_trust_registry_sha256",
        "fixed_config_root_id", "relative_path", "owner_backup_source_root_id",
        "owner_backup_source_policy_id", "owner_backup_source_policy_version",
        "allowed_purposes", "allowed_source_anchor_ids", "allowed_source_anchor_bindings",
        "source_cutoff_policy_version", "storage_protection_profile", "build_code_identity",
        "deployment_binding_digest", "pin_sha256",
    }
    if set(pin) != expected_fields:
        errors.append("COMPILED_PIN_CLOSED_SCHEMA_INVALID")
        return sorted(set(errors))
    core = {key: value for key, value in pin.items() if key != "pin_sha256"}
    if canonical_v1_bytes(core) != fixture["pin_raw"]:
        errors.append("COMPILED_PIN_RAW_NOT_CANONICAL_OR_MISMATCH")
    if pin.get("pin_sha256") != sha256_hex(canonical_v1_bytes(core)) or pin.get("pin_sha256") != fixture["pin_sha256"]:
        errors.append("COMPILED_PIN_SHA256_NOT_SELF_EXCLUDED_CANONICAL_CORE")
    try:
        if pin.get("deployment_binding_digest") != deployment_binding_digest_draft(pin):
            errors.append("COMPILED_PIN_DEPLOYMENT_BINDING_DIGEST_MISMATCH")
    except Exception:
        errors.append("COMPILED_PIN_DEPLOYMENT_BINDING_FIELDS_INVALID")
    if pin.get("relative_path") != "trust-anchors.registry.json":
        errors.append("COMPILED_PIN_RELATIVE_PATH_INVALID")
    if pin.get("owner_trust_registry_id") != fixture["ids"]["registry_id"]:
        errors.append("COMPILED_PIN_REGISTRY_ID_MISMATCH")
    if pin.get("owner_trust_registry_byte_length") != len(fixture["registry_raw"]) or pin.get("owner_trust_registry_sha256") != sha256_hex(fixture["registry_raw"]):
        errors.append("COMPILED_PIN_REGISTRY_RAW_PIN_MISMATCH")
    if pin.get("allowed_purposes") != list(ALLOWED_PURPOSES):
        errors.append("COMPILED_PIN_ALLOWED_PURPOSES_INVALID")
    if fixture["ids"]["owner_source_anchor_id"] not in pin.get("allowed_source_anchor_ids", []) or pin.get("allowed_source_anchor_bindings", {}).get(fixture["ids"]["owner_source_anchor_id"]) != fixture["ids"]["owner_source_binding_digest"]:
        errors.append("COMPILED_PIN_ALLOWED_SOURCE_ANCHOR_OR_BINDING_INVALID")
    if pin.get("storage_protection_profile") != fixture["profile"]:
        errors.append("COMPILED_PIN_STORAGE_PROFILE_MISMATCH")
    if pin.get("schema_version") != R3_SCHEMA_VERSION or pin.get("contract_id") != R3_CONTRACT_ID:
        errors.append("COMPILED_PIN_DRAFT_VERSION_OR_CONTRACT_INVALID")
    return sorted(set(errors))


def validate_loader_context(fixture: dict[str, Any], context: dict[str, Any] | None = None) -> list[str]:
    pin = fixture["compiled_pin"]
    ctx = copy.deepcopy(fixture["context"] if context is None else context)
    errors: list[str] = []
    if ctx.get("caller_override_used") is not False:
        errors.append("OWNER_BACKUP_LOADER_CALLER_OVERRIDE_FORBIDDEN")
    pairs = (
        ("fixed_config_root_id", "fixed_config_root_id"),
        ("owner_backup_source_root_id", "owner_backup_source_root_id"),
        ("owner_backup_source_policy_id", "owner_backup_source_policy_id"),
        ("owner_backup_source_policy_version", "owner_backup_source_policy_version"),
        ("storage_protection_profile", "storage_protection_profile"),
        ("build_code_identity", "build_code_identity"),
    )
    for ctx_key, pin_key in pairs:
        if ctx.get(ctx_key) != pin.get(pin_key):
            errors.append("COMPILED_OWNER_BACKUP_PIN_CONTEXT_MISMATCH:" + ctx_key)
    if ctx.get("allowed_purpose") not in pin.get("allowed_purposes", []) or ctx.get("allowed_purpose") != fixture["purpose"]:
        errors.append("OWNER_BACKUP_LOADER_PURPOSE_NOT_ALLOWED_OR_CROSS_PURPOSE")
    if ctx.get("backup_count") != 1:
        errors.append("OWNER_BACKUP_SOURCE_MISSING_OR_AMBIGUOUS_MULTIPLE")
    if ctx.get("registry_observation_valid") is not True:
        errors.append("OWNER_REGISTRY_ACL_OR_IDENTITY_OBSERVATION_INVALID")
    return sorted(set(errors))


CUSTODY_OBSERVATION_FIELDS = {
    "owner_controlled_medium", "non_state_root", "acl_current_user_or_owner_only",
    "regular_file", "no_ads", "hardlink_count", "reparse_point", "root_escape",
    "toctou_identity_match", "medium_profile",
}


def validate_custody_observation_model(observation: object, expected_profile: str) -> list[str]:
    """Static parity model only; it does not perform or prove real OS ACL/durability."""
    if type(observation) is not dict or set(observation) != CUSTODY_OBSERVATION_FIELDS:
        return ["CUSTODY_OBSERVATION_CLOSED_SCHEMA_INVALID"]
    errors: list[str] = []
    for key in (
        "owner_controlled_medium", "non_state_root", "acl_current_user_or_owner_only",
        "regular_file", "no_ads", "toctou_identity_match",
    ):
        if observation.get(key) is not True:
            errors.append("CUSTODY_STATIC_OBSERVATION_INVALID:" + key)
    if observation.get("hardlink_count") != 1:
        errors.append("CUSTODY_HARDLINK_COUNT_NOT_ONE")
    if observation.get("reparse_point") is not False:
        errors.append("CUSTODY_REPARSE_POINT_FORBIDDEN")
    if observation.get("root_escape") is not False:
        errors.append("CUSTODY_ROOT_ESCAPE_FORBIDDEN")
    if observation.get("medium_profile") != expected_profile:
        errors.append("CUSTODY_MEDIUM_PROFILE_MISMATCH")
    return sorted(set(errors))


def make_test_only_custody_observation(profile: str = PROFILE_P0) -> dict[str, Any]:
    return {
        "owner_controlled_medium": True, "non_state_root": True,
        "acl_current_user_or_owner_only": True, "regular_file": True, "no_ads": True,
        "hardlink_count": 1, "reparse_point": False, "root_escape": False,
        "toctou_identity_match": True, "medium_profile": profile,
    }


def validate_source_cutoff(fixture: dict[str, Any], upgrade_now: str = TEST_ONLY_UPGRADE_NOW) -> list[str]:
    manifest, receipt = fixture["manifest"], fixture["receipt"]
    errors: list[str] = []
    try:
        source_created = utc_microseconds(manifest.get("source_created_at"))
        cutoff = utc_microseconds(receipt.get("source_cutoff_at"))
        receipt_created = utc_microseconds(receipt.get("created_at"))
        manifest_created = utc_microseconds(manifest.get("manifest_generated_at"))
        now = utc_microseconds(upgrade_now)
        if cutoff < source_created:
            errors.append("SOURCE_CUTOFF_PRECEDES_SOURCE_CREATION")
        if receipt_created < cutoff:
            errors.append("CREATION_RECEIPT_PRECEDES_SOURCE_CUTOFF")
        if manifest_created < receipt_created:
            errors.append("MANIFEST_PRECEDES_RECEIPT")
        if not (manifest_created < now and receipt_created < now):
            errors.append("BACKUP_NOT_STRICTLY_BEFORE_UPGRADE_PREPARED_OR_NOW")
    except Exception:
        errors.append("SOURCE_CUTOFF_OR_BACKUP_TIME_INVALID")
    return sorted(set(errors))


WRITER_REQUEST_FIELDS = {"request_id", "action", "confirmation", "purpose"}
WRITER_ACTIONS = {"CREATE_BACKUP", "VERIFY_DURABLE"}
UPGRADE_ACTIONS = {"PRE_R1_UPGRADE", "RECOVER_PRE_R1_UPGRADE", "ROLLBACK_PRE_R1_UPGRADE"}
UPGRADE_COMMON_FIELDS = {"request_id", "action", "confirmation"}
UPGRADE_JOURNAL_SELECTOR_FIELDS = {"journal_id", "journal_revision_ref", "journal_pin"}
CALLER_OVERRIDE_TOKENS = {
    "raw_k", "key_material", "key_material_b64url", "backup_raw", "backup_path",
    "user_path", "actor", "actor_kind", "task", "qa_harness_ref", "anchor_id",
    "registry", "registry_raw", "expected_sha256", "expected_digest", "callback",
    "policy", "authority", "authority_flags", "owner_source_root_path", "env",
    "cli", "config_root", "state_root", "proof", "proof_signature", "kx",
}


def _forbidden_field_errors(request: object, allowed: set[str]) -> list[str]:
    if type(request) is not dict:
        return ["REQUEST_NOT_CLOSED_OBJECT"]
    errors: list[str] = []
    for key in sorted(set(request) - allowed):
        if key in CALLER_OVERRIDE_TOKENS or any(token in key.lower() for token in ("raw_k", "backup_path", "expected", "callback", "authority", "policy", "actor", "anchor", "registry")):
            errors.append("CALLER_OVERRIDE_OR_AUTHORITY_FIELD_FORBIDDEN:" + key)
        else:
            errors.append("REQUEST_FIELD_NOT_IN_CLOSED_BUSINESS_SCHEMA:" + key)
    return errors


def validate_writer_request(request: object) -> list[str]:
    if type(request) is not dict:
        return ["WRITER_REQUEST_NOT_OBJECT"]
    errors = _forbidden_field_errors(request, WRITER_REQUEST_FIELDS)
    if "request_id" not in request or not is_uuid4(request.get("request_id")):
        errors.append("WRITER_REQUEST_ID_UUIDV4_REQUIRED")
    if request.get("action") not in WRITER_ACTIONS:
        errors.append("WRITER_ACTION_NOT_IN_DRAFT_REVIEW_ENUM")
    if request.get("confirmation") is not True:
        errors.append("OWNER_EXPLICIT_CONFIRMATION_REQUIRED_OR_WEAK")
    if request.get("purpose") not in ALLOWED_PURPOSES:
        errors.append("WRITER_PURPOSE_INVALID")
    return sorted(set(errors))


def simulate_writer_test_only(fixture: dict[str, Any], request: object) -> dict[str, Any]:
    errors = validate_writer_request(request)
    if errors:
        return {"status": "INVALID_REQUEST", "errors": errors, "writes": 0, "waits_for_item256": False}
    if request.get("purpose") != fixture["purpose"]:
        return {"status": "REJECTED", "errors": ["WRITER_PURPOSE_DISAGREES_WITH_TEST_ONLY_FIXTURE"], "writes": 0}
    return {
        "status": "TEST_ONLY_RULE_ACCEPTED_NO_REAL_WRITE",
        "request_id": request["request_id"], "action": request["action"],
        "backup_fact_id": fixture["ids"]["backup_fact_id"],
        "manifest_raw_byte_length": len(fixture["manifest_raw"]),
        "manifest_raw_sha256": sha256_hex(fixture["manifest_raw"]),
        "receipt_raw_byte_length": len(fixture["receipt_raw"]),
        "receipt_raw_sha256": sha256_hex(fixture["receipt_raw"]),
        "key_material_emitted": False, "k_modified": False,
        "upgrade_proof_or_consumption_created": False, "never_public": True,
    }


def validate_upgrade_request(request: object) -> list[str]:
    if type(request) is not dict:
        return ["UPGRADE_REQUEST_NOT_OBJECT"]
    action = request.get("action")
    if action not in UPGRADE_ACTIONS:
        allowed = UPGRADE_COMMON_FIELDS
    elif action == "RECOVER_PRE_R1_UPGRADE" or action == "ROLLBACK_PRE_R1_UPGRADE":
        allowed = UPGRADE_COMMON_FIELDS | UPGRADE_JOURNAL_SELECTOR_FIELDS
    else:
        allowed = UPGRADE_COMMON_FIELDS
    errors = _forbidden_field_errors(request, allowed)
    if action not in UPGRADE_ACTIONS:
        errors.append("UPGRADE_ACTION_INVALID")
    if "request_id" not in request or not is_uuid4(request.get("request_id")):
        errors.append("UPGRADE_REQUEST_ID_UUIDV4_REQUIRED")
    if request.get("confirmation") is not True:
        errors.append("UPGRADE_EXPLICIT_OWNER_CONFIRMATION_REQUIRED")
    if action in {"RECOVER_PRE_R1_UPGRADE", "ROLLBACK_PRE_R1_UPGRADE"}:
        if not is_uuid4(request.get("journal_id")):
            errors.append("RECOVER_ROLLBACK_JOURNAL_ID_REQUIRED_FOR_QA_PARITY_MODEL")
        if type(request.get("journal_revision_ref")) is not int or request.get("journal_revision_ref", 0) < 1:
            errors.append("RECOVER_ROLLBACK_JOURNAL_REVISION_REQUIRED_FOR_QA_PARITY_MODEL")
        if not is_hex64(request.get("journal_pin")):
            errors.append("RECOVER_ROLLBACK_JOURNAL_PIN_REQUIRED_FOR_QA_PARITY_MODEL")
    return sorted(set(errors))


def make_authorization_evidence(fixture: dict[str, Any], issued_at: str = "2026-12-30T08:30:00.000000Z") -> dict[str, Any]:
    ids = fixture["ids"]
    record = {
        "record_type": "local_operator_authorization_evidence",
        "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "actor_kind": "STATE_ROOT_OWNER",
        "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP",
        "authorization_scope": "R1_KEY_COMMITMENT_UPGRADE",
        "actor_binding_digest": ids["owner_actor_binding_digest"],
        "state_root_binding_digest": sha256_hex(b"ITEM256_TEST_ONLY_STATE_ROOT_BINDING"),
        "installation_binding_digest": sha256_hex(b"ITEM256_TEST_ONLY_INSTALLATION_BINDING"),
        "owner_trust_registry_id": ids["registry_id"],
        "owner_trust_registry_byte_length": len(fixture["registry_raw"]),
        "owner_trust_registry_sha256": sha256_hex(fixture["registry_raw"]),
        "issuer_anchor_id": ids["owner_issuer_anchor_id"], "owner_issuer_key_id": ids["owner_issuer_key_id"],
        "source_anchor_id": ids["owner_source_anchor_id"], "source_binding_digest": ids["owner_source_binding_digest"],
        "explicit_local_selection": True, "single_transaction": True,
        "issued_at": issued_at, "not_after": "2026-12-30T10:00:00.000000Z", "never_public": True,
    }
    raw = canonical_v1_bytes(record)
    token = sha256_hex(b"ITEM256_TEST_ONLY_UPSTREAM_AUTHORIZATION_DECISION_TOKEN\x00" + raw)
    return {"record": record, "raw": raw, "record_sha256": sha256_hex(raw), "decision_token_sha256": token}


PROOF_FIELDS = {
    "record_type", "schema_version", "contract_id", "proof_id", "proof_kind", "issuer_kind",
    "authorization_source", "qa_harness_ref", "key_byte_length", "key_sha256",
    "canonical_device_key_internal", "expected_device_ref", "expected_existing_keyed_alias",
    "expected_existing_keyed_masked_serial", "display_formula_version", "backup_fact_id",
    "backup_purpose", "backup_manifest_format", "backup_manifest_ref",
    "backup_manifest_raw_byte_length", "backup_manifest_sha256",
    "logical_payload_byte_length", "logical_payload_sha256", "stored_payload_byte_length",
    "stored_payload_sha256", "creation_receipt_ref", "creation_receipt_byte_length",
    "creation_receipt_sha256", "backup_source_anchor_id", "backup_source_binding_digest",
    "issuer_anchor_id", "issuer_anchor_binding_digest", "owner_trust_registry_id",
    "owner_trust_registry_byte_length", "owner_trust_registry_sha256",
    "authorization_evidence_record_sha256", "authorization_evidence_record_byte_length",
    "authorization_decision_token_sha256", "verified_at", "not_after", "single_use",
    "never_public", "trusted_source_policy_id", "trusted_source_policy_version",
    "verification_result", "verification_tool_id", "verification_tool_version",
    "owner_source_signature_verified",
}


def make_proof(
    fixture: dict[str, Any],
    auth: dict[str, Any],
    *,
    proof_id: str = "25600000-0000-4000-8000-000000000501",
    verified_at: str = "2026-12-30T08:45:00.000000Z",
) -> dict[str, Any]:
    manifest = fixture["manifest"]
    ids = fixture["ids"]
    proof = {
        "record_type": "pre_r1_key_upgrade_proof",
        "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "proof_id": proof_id, "proof_kind": "TRUSTED_BACKUP_SOURCE", "issuer_kind": "STATE_ROOT_OWNER",
        "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None,
        "key_byte_length": manifest["key_byte_length"], "key_sha256": manifest["key_sha256"],
        "canonical_device_key_internal": manifest["canonical_device_key_internal"],
        "expected_device_ref": manifest["expected_device_ref"],
        "expected_existing_keyed_alias": manifest["expected_existing_keyed_alias"],
        "expected_existing_keyed_masked_serial": manifest["expected_existing_keyed_masked_serial"],
        "display_formula_version": manifest["display_formula_version"],
        "backup_fact_id": manifest["backup_fact_id"], "backup_purpose": manifest["backup_purpose"],
        "backup_manifest_format": "OWNER_TRUSTED_BACKUP_MANIFEST_V1",
        "backup_manifest_ref": manifest["bundle_ref_token"],
        "backup_manifest_raw_byte_length": len(fixture["manifest_raw"]),
        "backup_manifest_sha256": sha256_hex(fixture["manifest_raw"]),
        "logical_payload_byte_length": len(fixture["logical_raw"]),
        "logical_payload_sha256": sha256_hex(fixture["logical_raw"]),
        "stored_payload_byte_length": len(fixture["stored_raw"]),
        "stored_payload_sha256": sha256_hex(fixture["stored_raw"]),
        "creation_receipt_ref": manifest["creation_receipt_ref_token"],
        "creation_receipt_byte_length": len(fixture["receipt_raw"]),
        "creation_receipt_sha256": sha256_hex(fixture["receipt_raw"]),
        "backup_source_anchor_id": ids["owner_source_anchor_id"],
        "backup_source_binding_digest": ids["owner_source_binding_digest"],
        "issuer_anchor_id": ids["owner_issuer_anchor_id"],
        "issuer_anchor_binding_digest": ids["owner_actor_binding_digest"],
        "owner_trust_registry_id": ids["registry_id"],
        "owner_trust_registry_byte_length": len(fixture["registry_raw"]),
        "owner_trust_registry_sha256": sha256_hex(fixture["registry_raw"]),
        "authorization_evidence_record_sha256": auth["record_sha256"],
        "authorization_evidence_record_byte_length": len(auth["raw"]),
        "authorization_decision_token_sha256": auth["decision_token_sha256"],
        "verified_at": verified_at, "not_after": "2026-12-30T10:00:00.000000Z",
        "single_use": True, "never_public": True,
        "trusted_source_policy_id": "TEST_ONLY_OWNER_TRUSTED_BACKUP_POLICY",
        "trusted_source_policy_version": "0.1-draft-review",
        "verification_result": "VERIFIED_OWNER_TRUSTED_BACKUP_MATCH",
        "verification_tool_id": "adbflow.protected.owner_trusted_backup_verify",
        "verification_tool_version": R3_TOOL_VERSION,
        "owner_source_signature_verified": True,
    }
    raw = canonical_v1_bytes(proof)
    return {"proof": proof, "raw": raw, "sha256": sha256_hex(raw)}


def validate_proof(fixture: dict[str, Any], proof: dict[str, Any], auth: dict[str, Any], *, now: str = TEST_ONLY_UPGRADE_NOW) -> list[str]:
    errors: list[str] = []
    if set(proof) != PROOF_FIELDS:
        errors.append("PROOF_CLOSED_QA_REVIEW_SCHEMA_INVALID")
    if not is_uuid4(proof.get("proof_id")):
        errors.append("PROOF_ID_UUIDV4_REQUIRED")
    if proof.get("proof_kind") != "TRUSTED_BACKUP_SOURCE" or proof.get("issuer_kind") != "STATE_ROOT_OWNER":
        errors.append("PROOF_MUST_BE_OWNER_TRUSTED_BACKUP_SOURCE_NOT_VIRGIN_OR_OTHER_SOURCE")
    if proof.get("authorization_source") != "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP" or proof.get("qa_harness_ref") is not None:
        errors.append("PROOF_OWNER_ONLY_SOURCE_OR_QA_TASK_INVALID")
    manifest = fixture["manifest"]
    ids = fixture["ids"]
    comparisons = {
        "key_byte_length": 32, "key_sha256": manifest.get("key_sha256"),
        "backup_fact_id": manifest.get("backup_fact_id"), "backup_purpose": PURPOSE_PRE_R1,
        "backup_manifest_raw_byte_length": len(fixture["manifest_raw"]),
        "backup_manifest_sha256": sha256_hex(fixture["manifest_raw"]),
        "logical_payload_byte_length": len(fixture["logical_raw"]),
        "logical_payload_sha256": sha256_hex(fixture["logical_raw"]),
        "stored_payload_byte_length": len(fixture["stored_raw"]),
        "stored_payload_sha256": sha256_hex(fixture["stored_raw"]),
        "creation_receipt_byte_length": len(fixture["receipt_raw"]),
        "creation_receipt_sha256": sha256_hex(fixture["receipt_raw"]),
        "backup_source_anchor_id": ids["owner_source_anchor_id"],
        "backup_source_binding_digest": ids["owner_source_binding_digest"],
        "issuer_anchor_id": ids["owner_issuer_anchor_id"],
        "issuer_anchor_binding_digest": ids["owner_actor_binding_digest"],
        "owner_trust_registry_id": ids["registry_id"],
        "owner_trust_registry_byte_length": len(fixture["registry_raw"]),
        "owner_trust_registry_sha256": sha256_hex(fixture["registry_raw"]),
        "authorization_evidence_record_sha256": auth["record_sha256"],
        "authorization_evidence_record_byte_length": len(auth["raw"]),
        "authorization_decision_token_sha256": auth["decision_token_sha256"],
    }
    for key, expected in comparisons.items():
        if proof.get(key) != expected:
            errors.append("PROOF_PIN_OR_BOUNDARY_MISMATCH:" + key)
    if proof.get("authorization_evidence_record_sha256") == proof.get("authorization_decision_token_sha256"):
        errors.append("AUTH_RAW_RECORD_HASH_AND_UPSTREAM_TOKEN_MUST_BE_SEPARATE")
    if proof.get("verification_result") != "VERIFIED_OWNER_TRUSTED_BACKUP_MATCH" or proof.get("single_use") is not True or proof.get("never_public") is not True:
        errors.append("PROOF_RESULT_SINGLE_USE_OR_NEVER_PUBLIC_INVALID")
    if proof.get("owner_source_signature_verified") is not True:
        errors.append("PROOF_RESULT_BOOLEAN_INCONSISTENT_NOT_INPUT_AUTHORITY")
    if proof.get("verification_tool_id") != "adbflow.protected.owner_trusted_backup_verify":
        errors.append("PROOF_VERIFICATION_TOOL_ID_INVALID")
    try:
        if not (utc_microseconds(proof.get("verified_at")) <= utc_microseconds(now) < utc_microseconds(proof.get("not_after"))):
            errors.append("PROOF_OUTSIDE_HALF_OPEN_VALIDITY_WINDOW")
    except Exception:
        errors.append("PROOF_TIME_INVALID")
    if proof.get("proof_kind") == "PROOF_FREE_VIRGIN":
        errors.append("PROOF_FREE_VIRGIN_CANNOT_SUBSTITUTE")
    return sorted(set(errors))


CONSUMPTION_RECORD_FIELDS = {
    "subject_id", "subject_kind", "operation", "journal_id", "state", "event_id",
    "proof_id", "proof_raw_byte_length", "proof_raw_sha256", "actor_binding_digest",
    "state_root_binding_digest", "installation_binding_digest", "epoch_pin",
    "authorization_source", "owner_source_anchor_id", "owner_trust_registry_id",
    "backup_fact_id", "manifest_raw_sha256", "digest_input", "never_public",
}


def make_consumption_record(
    fixture: dict[str, Any],
    proof_bundle: dict[str, Any],
    journal_id: str,
    *,
    state: str = "CONSUMPTION_AUTHORED",
    event_id: str = "25600000-0000-4000-8000-000000000601",
) -> dict[str, Any]:
    ids = fixture["ids"]
    proof = proof_bundle["proof"]
    return {
        "subject_id": proof["proof_id"], "subject_kind": "PRE_R1_KEY_UPGRADE_PROOF",
        "operation": "R1_KEY_COMMITMENT_UPGRADE", "journal_id": journal_id, "state": state,
        "event_id": event_id, "proof_id": proof["proof_id"],
        "proof_raw_byte_length": len(proof_bundle["raw"]), "proof_raw_sha256": proof_bundle["sha256"],
        "actor_binding_digest": ids["owner_actor_binding_digest"],
        "state_root_binding_digest": sha256_hex(b"ITEM256_TEST_ONLY_STATE_ROOT_BINDING"),
        "installation_binding_digest": sha256_hex(b"ITEM256_TEST_ONLY_INSTALLATION_BINDING"),
        "epoch_pin": 1, "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP",
        "owner_source_anchor_id": ids["owner_source_anchor_id"],
        "owner_trust_registry_id": ids["registry_id"],
        "backup_fact_id": ids["backup_fact_id"],
        "manifest_raw_sha256": sha256_hex(fixture["manifest_raw"]),
        "digest_input": sha256_hex(b"ITEM256_TEST_ONLY_R1_KEY_COMMITMENT_UPGRADE\x00" + proof_bundle["sha256"].encode("ascii")),
        "never_public": True,
    }


class TestOnlyConsumptionLedger:
    """In-memory create-if-absent append-only model; no delete/release/rollback."""

    def __init__(self) -> None:
        self._records: dict[str, dict[str, Any]] = {}

    def read(self, subject_id: str) -> dict[str, Any] | None:
        return None if subject_id not in self._records else copy.deepcopy(self._records[subject_id])

    def consume(self, record: object) -> dict[str, Any]:
        if type(record) is not dict or set(record) != CONSUMPTION_RECORD_FIELDS:
            return {"status": "REJECTED", "reason": "CONSUMPTION_CLOSED_SCHEMA_INVALID", "writes": 0}
        if record.get("state") != "CONSUMPTION_AUTHORED" or record.get("subject_kind") != "PRE_R1_KEY_UPGRADE_PROOF" or record.get("operation") != "R1_KEY_COMMITMENT_UPGRADE":
            return {"status": "REJECTED", "reason": "CONSUMPTION_STATE_SUBJECT_OR_OPERATION_INVALID", "writes": 0}
        subject = record["subject_id"]
        existing = self._records.get(subject)
        if existing is None:
            self._records[subject] = copy.deepcopy(record)
            return {"status": "CREATED", "reason": "FIRST_CONSUMPTION", "writes": 1}
        if existing["journal_id"] != record["journal_id"]:
            return {"status": "REJECTED", "reason": "CROSS_JOURNAL_REPLAY_REJECTED", "writes": 0}
        for key in sorted(CONSUMPTION_RECORD_FIELDS - {"subject_id"}):
            if existing.get(key) != record.get(key):
                return {"status": "REJECTED", "reason": "CONSUMPTION_BINDING_MISMATCH:" + key, "writes": 0}
        return {"status": "IDEMPOTENT_REPLAY", "reason": "SAME_JOURNAL_EXACT_REPLAY", "writes": 0}


FORWARD_PHASES = (
    "PREPARED_ACL_ENFORCED",
    "PROOF_VERIFIED",
    "CONSUMPTION_WRITE_PENDING",
    "CONSUMPTION_AUTHORED",
    "COMMITMENT_WRITE_PENDING",
    "COMMITMENT_COMMITTED",
    "VERIFIER_VERIFIED",
    "COMPLETED",
)
TERMINAL_PHASES = {"COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"}
ROLLBACK_ALLOWED_PHASES = {"CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING"}


class TestOnlyJournal:
    def __init__(self, journal_id: str = "25600000-0000-4000-8000-000000000701", journal_kind: str = "R1_PRE_R1_KEY_UPGRADE") -> None:
        self.journal_id = journal_id
        self.journal_kind = journal_kind
        self.entries: list[dict[str, Any]] = []
        self.raw_entries: list[bytes] = []

    def append(self, phase: str, payload: dict[str, Any]) -> dict[str, Any]:
        revision = 1 if not self.entries else self.entries[-1]["revision"] + 1
        previous_pin = None if not self.entries else sha256_hex(self.raw_entries[-1])
        entry = {
            "journal_kind": self.journal_kind, "journal_id": self.journal_id,
            "phase": phase, "revision": revision,
            "previous_journal_pin": previous_pin, "payload": copy.deepcopy(payload),
            "never_public": True,
        }
        raw = canonical_v1_bytes(entry)
        self.entries.append(entry)
        self.raw_entries.append(raw)
        return entry


def validate_journal_chain(entries: list[dict[str, Any]]) -> list[str]:
    if not entries:
        return ["JOURNAL_EMPTY"]
    errors: list[str] = []
    previous_raw: bytes | None = None
    previous_revision = 0
    for entry in entries:
        if entry.get("revision") != previous_revision + 1:
            errors.append("JOURNAL_REVISION_NOT_CONSECUTIVE")
        expected_prev = None if previous_raw is None else sha256_hex(previous_raw)
        if entry.get("previous_journal_pin") != expected_prev:
            errors.append("JOURNAL_PREVIOUS_RAW_PIN_MISMATCH")
        previous_revision = entry.get("revision", -1)
        previous_raw = canonical_v1_bytes(entry)
    return sorted(set(errors))


def _failure_result(request_id: str, reason: str, exit_code: int = 30) -> dict[str, Any]:
    return {
        "record_type": "protected_pre_r1_key_upgrade_result",
        "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "request_id": request_id if is_uuid4(request_id) else "25600000-0000-4000-8000-000000009999",
        "status": "FAIL_CLOSED", "journal_id": None, "phase": None,
        "reason_code": reason, "exit_code": exit_code,
        "write_dispatched": False, "observed_transition": "NONE",
        "verified": None, "verified_scope": "NONE", "key_material_changed": False,
        "verifier_published": False, "consumption_event_id": None,
        "backup_fact_id": None, "manifest_raw_byte_length": None,
        "manifest_raw_sha256": None, "proof_id": None, "proof_raw_byte_length": None,
        "proof_raw_sha256": None, "installation_binding_digest": None, "never_public": True,
    }


def simulate_forward_upgrade_test_only(
    fixture: dict[str, Any],
    request: object,
    *,
    existing_verifier: str | None = None,
    loader_context: dict[str, Any] | None = None,
    upgrade_now: str = TEST_ONLY_UPGRADE_NOW,
) -> dict[str, Any]:
    """Rule-level synthetic forward run; it executes no runtime implementation."""
    req = request if type(request) is dict else {}
    req_id = req.get("request_id", "")
    errors = validate_upgrade_request(request)
    if errors:
        return {"result": _failure_result(req_id, "QA_DRAFT_PROVISIONAL_INVALID_REQUEST"), "errors": errors, "journal": None, "ledger": None}
    if req.get("action") != "PRE_R1_UPGRADE":
        return {"result": _failure_result(req_id, "QA_DRAFT_PROVISIONAL_ONLY_FORWARD_IN_SIMULATOR"), "errors": ["SIMULATOR_ONLY_FORWARD_ACTION"], "journal": None, "ledger": None}
    if existing_verifier in {"PRESENT_VALID", "PRESENT_WRONG", "CORRUPT"}:
        return {"result": _failure_result(req_id, "QA_DRAFT_PROVISIONAL_EXISTING_VERIFIER_CONFLICT"), "errors": ["EXISTING_VERIFIER_MUST_NOT_BE_OVERWRITTEN"], "journal": None, "ledger": None}
    loader_errors = validate_loader_context(fixture, loader_context)
    if not loader_errors:
        loader_errors = validate_source_cutoff(fixture, upgrade_now)
    if not loader_errors:
        loader_errors = validate_fixture(fixture, allow_test_only=True)
    if loader_errors:
        return {"result": _failure_result(req_id, "QA_DRAFT_PROVISIONAL_OWNER_BACKUP_NOT_READY"), "errors": loader_errors, "journal": None, "ledger": None}

    auth = make_authorization_evidence(fixture)
    proof_bundle = make_proof(fixture, auth)
    proof_errors = validate_proof(fixture, proof_bundle["proof"], auth, now=upgrade_now)
    if proof_errors:
        return {"result": _failure_result(req_id, "QA_DRAFT_PROVISIONAL_PROOF_INVALID"), "errors": proof_errors, "journal": None, "ledger": None}
    journal = TestOnlyJournal()
    ledger = TestOnlyConsumptionLedger()
    k_before = bytes(fixture["k_raw"])
    journal.append("PREPARED_ACL_ENFORCED", {"request_id": req["request_id"], "k_sha256": sha256_hex(k_before)})
    journal.append("PROOF_VERIFIED", {"proof_raw_sha256": proof_bundle["sha256"], "proof_raw_byte_length": len(proof_bundle["raw"])})
    journal.append("CONSUMPTION_WRITE_PENDING", {"planned_subject_id": proof_bundle["proof"]["proof_id"], "proof_raw_sha256": proof_bundle["sha256"]})
    consumption = make_consumption_record(fixture, proof_bundle, journal.journal_id)
    ledger_result = ledger.consume(consumption)
    journal.append("CONSUMPTION_AUTHORED", {"consumption": consumption, "ledger_result": ledger_result})
    journal.append("COMMITMENT_WRITE_PENDING", {"planned_verifier_published": False})
    journal.append("COMMITMENT_COMMITTED", {"verifier_published": False})
    journal.append("VERIFIER_VERIFIED", {"consumption_event_id": consumption["event_id"], "verifier_published": True})
    journal.append("COMPLETED", {"key_material_changed": False, "verified_scope": "KEY_VERIFIER"})
    k_after = bytes(fixture["k_raw"])
    result = {
        "record_type": "protected_pre_r1_key_upgrade_result",
        "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "request_id": req["request_id"], "status": "COMPLETED",
        "journal_id": journal.journal_id, "phase": "COMPLETED", "reason_code": "COMPLETED",
        "exit_code": 0, "write_dispatched": True, "observed_transition": "COMPLETED",
        "verified": True, "verified_scope": "KEY_VERIFIER", "key_material_changed": False,
        "verifier_published": True, "consumption_event_id": consumption["event_id"],
        "backup_fact_id": fixture["ids"]["backup_fact_id"],
        "manifest_raw_byte_length": len(fixture["manifest_raw"]),
        "manifest_raw_sha256": sha256_hex(fixture["manifest_raw"]),
        "proof_id": proof_bundle["proof"]["proof_id"],
        "proof_raw_byte_length": len(proof_bundle["raw"]),
        "proof_raw_sha256": proof_bundle["sha256"],
        "installation_binding_digest": sha256_hex(b"ITEM256_TEST_ONLY_INSTALLATION_BINDING"),
        "never_public": True,
    }
    return {
        "result": result, "errors": [], "journal": journal, "ledger": ledger,
        "k_before": k_before, "k_after": k_after, "proof": proof_bundle, "auth": auth,
        "consumption": consumption,
    }


def simulate_rollback_test_only(simulation: dict[str, Any], *, actor_context: dict[str, Any] | None = None) -> dict[str, Any]:
    journal: TestOnlyJournal | None = simulation.get("journal")
    ledger: TestOnlyConsumptionLedger | None = simulation.get("ledger")
    result = simulation.get("result", {})
    if journal is None or ledger is None:
        return {"status": "REJECTED", "reason": "NO_TEST_ONLY_FORWARD_SIMULATION", "consumption_preserved": False}
    phase = journal.entries[-1]["phase"]
    proof_id = simulation.get("proof", {}).get("proof", {}).get("proof_id")
    existing_consumption = ledger.read(proof_id) if isinstance(proof_id, str) else None
    if existing_consumption is None:
        return {"status": "REJECTED", "reason": "ROLLBACK_REQUIRES_EXACT_AUTHORED_CONSUMPTION", "phase": phase, "consumption_preserved": False}
    if phase in TERMINAL_PHASES:
        return {"status": "REJECTED", "reason": "TERMINAL_STATE_ROLLBACK_FORBIDDEN", "phase": phase, "consumption_preserved": True}
    if phase not in ROLLBACK_ALLOWED_PHASES:
        return {"status": "REJECTED", "reason": "ROLLBACK_ONLY_PRE_SWITCH_RECOVERY_AND_QA_ASSUMPTION", "phase": phase, "consumption_preserved": True}
    original_author = {
        "actor_binding_digest": simulation["consumption"]["actor_binding_digest"],
        "state_root_binding_digest": simulation["consumption"]["state_root_binding_digest"],
        "installation_binding_digest": simulation["consumption"]["installation_binding_digest"],
        "epoch_pin": simulation["consumption"]["epoch_pin"],
        "owner_source_anchor_id": simulation["consumption"]["owner_source_anchor_id"],
        "backup_fact_id": simulation["consumption"]["backup_fact_id"],
    }
    if actor_context is not None and any(actor_context.get(key) != value for key, value in original_author.items()):
        return {"status": "REJECTED", "reason": "RECOVERY_MUST_BE_SAME_AUTHOR_ROOT_INSTALLATION_EPOCH_SOURCE_MANIFEST", "consumption_preserved": True}
    return {
        "status": "TEST_ONLY_ROLLBACK_RULE_ACCEPTED", "phase": phase,
        "consumption_preserved": True, "consumption_record": existing_consumption,
        "verifier_published": False, "key_material_changed": False,
        "qa_assumption": "R3-TB-014 authored-consumption prerequisite applied to pre-r1; clarify against R3-TB-009 wording",
    }


PROTECTED_RESULT_FIELDS = {
    "record_type", "schema_version", "contract_id", "request_id", "status", "journal_id",
    "phase", "reason_code", "exit_code", "write_dispatched", "observed_transition",
    "verified", "verified_scope", "key_material_changed", "verifier_published",
    "consumption_event_id", "backup_fact_id", "manifest_raw_byte_length",
    "manifest_raw_sha256", "proof_id", "proof_raw_byte_length", "proof_raw_sha256",
    "installation_binding_digest", "never_public",
}
PROTECTED_RESULT_STATUSES = {"FAIL_CLOSED", "COMPLETED", "IDEMPOTENT_COMPLETED"}
PROTECTED_RESULT_SCOPES = {"NONE", "KEY_VERIFIER"}


def validate_protected_result(result: object, fixture: dict[str, Any] | None = None) -> list[str]:
    if type(result) is not dict:
        return ["PROTECTED_RESULT_NOT_OBJECT"]
    errors: list[str] = []
    if set(result) != PROTECTED_RESULT_FIELDS:
        errors.append("PROTECTED_RESULT_CLOSED_SCHEMA_INVALID")
    if result.get("record_type") != "protected_pre_r1_key_upgrade_result" or result.get("never_public") is not True:
        errors.append("PROTECTED_RESULT_TYPE_OR_NEVER_PUBLIC_INVALID")
    if result.get("schema_version") != R3_SCHEMA_VERSION or result.get("contract_id") != R3_CONTRACT_ID:
        errors.append("PROTECTED_RESULT_DRAFT_VERSION_OR_CONTRACT_INVALID")
    if not is_uuid4(result.get("request_id")):
        errors.append("PROTECTED_RESULT_REQUEST_ID_UUIDV4_INVALID")
    if result.get("status") not in PROTECTED_RESULT_STATUSES or result.get("verified_scope") not in PROTECTED_RESULT_SCOPES:
        errors.append("PROTECTED_RESULT_STATUS_OR_SCOPE_ENUM_INVALID")
    if result.get("key_material_changed") is not False:
        errors.append("PROTECTED_PRE_R1_UPGRADE_MUST_NOT_REWRITE_KEY_MATERIAL")
    if type(result.get("write_dispatched")) is not bool or type(result.get("verifier_published")) is not bool or type(result.get("exit_code")) is not int:
        errors.append("PROTECTED_RESULT_TYPES_INVALID")
    if result.get("verified") is not None and type(result.get("verified")) is not bool:
        errors.append("PROTECTED_RESULT_VERIFIED_MUST_BE_BOOL_OR_NULL")
    if result.get("status") == "FAIL_CLOSED":
        if result.get("write_dispatched") is not False or result.get("verified") is not None or result.get("verifier_published") is not False or result.get("consumption_event_id") is not None:
            errors.append("FAIL_CLOSED_RESULT_MUST_NOT_WRITE_VERIFY_OR_CONSUME")
    if result.get("status") == "COMPLETED":
        if result.get("verified") is not True or result.get("verified_scope") != "KEY_VERIFIER" or result.get("verifier_published") is not True:
            errors.append("COMPLETED_RESULT_MUST_VERIFY_AND_PUBLISH_ONCE")
        for key in ("backup_fact_id", "manifest_raw_sha256", "proof_id", "proof_raw_sha256"):
            if key not in result or result.get(key) in {None, ""}:
                errors.append("COMPLETED_RESULT_MISSING_SAFE_PIN:" + key)
    if "envelope_version" in result or "public_result_21_fields" in result:
        errors.append("PROTECTED_RESULT_MUST_NOT_WEAR_PUBLIC_21_FIELD_ENVELOPE")
    if fixture is not None:
        errors.extend(scan_secret_leaks(result, fixture))
    return sorted(set(errors))


def scan_secret_leaks(surface: object, fixture: dict[str, Any]) -> list[str]:
    """Scan a proposed public/log/evidence DTO for forbidden test secrets."""
    try:
        text = json.dumps(surface, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except Exception:
        text = str(surface)
    k_raw = fixture.get("k_raw", b"")
    legacy_raw = fixture.get("legacy_raw", b"")
    tokens = {
        "raw_k_hex": k_raw.hex(),
        "raw_k_base64url": b64url_encode(k_raw),
        "raw_k_base64": base64.b64encode(k_raw).decode("ascii"),
        "raw_k_field_name": "key_material_b64url",
        "legacy_raw_base64url": b64url_encode(legacy_raw),
        "private_owner_path": "authority-map.key",
    }
    errors: list[str] = []
    for name, token in tokens.items():
        if token and token in text:
            errors.append("PUBLIC_OR_PROTECTED_DTO_SECRET_OR_PRIVATE_PATH_LEAK:" + name)
    return sorted(set(errors))


MIGRATION_EVIDENCE_FIELDS = {
    "record_type", "schema_version", "contract_id", "backup_evidence_id",
    "backup_purpose", "owner_backup_manifest_format", "owner_backup_manifest_ref",
    "owner_backup_manifest_raw_byte_length", "owner_backup_manifest_raw_sha256",
    "logical_payload_byte_length", "logical_payload_sha256", "stored_payload_byte_length",
    "stored_payload_sha256", "creation_receipt_ref", "creation_receipt_byte_length",
    "creation_receipt_sha256", "owner_trust_registry_id", "owner_trust_registry_byte_length",
    "owner_trust_registry_sha256", "owner_issuer_anchor_id", "owner_issuer_anchor_binding_digest",
    "owner_source_anchor_id", "owner_source_binding_digest", "subject_original_byte_length",
    "subject_original_sha256", "verification_result", "verifier_tool_id", "verifier_tool_version",
    "never_public",
}


def make_r3_migration_evidence_model(fixture: dict[str, Any]) -> dict[str, Any]:
    """QA parity subset only; the draft does not enumerate all 32 legacy fields."""
    if fixture["purpose"] != PURPOSE_LEGACY:
        raise ValueError("MIGRATION_EVIDENCE_REQUIRES_LEGACY_90C_FIXTURE")
    manifest, ids = fixture["manifest"], fixture["ids"]
    return {
        "record_type": "migration_backup_evidence",
        "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "backup_evidence_id": "25600000-0000-4000-8000-000000000801",
        "backup_purpose": PURPOSE_LEGACY,
        "owner_backup_manifest_format": "OWNER_TRUSTED_BACKUP_MANIFEST_V1",
        "owner_backup_manifest_ref": manifest["bundle_ref_token"],
        "owner_backup_manifest_raw_byte_length": len(fixture["manifest_raw"]),
        "owner_backup_manifest_raw_sha256": sha256_hex(fixture["manifest_raw"]),
        "logical_payload_byte_length": len(fixture["logical_raw"]),
        "logical_payload_sha256": sha256_hex(fixture["logical_raw"]),
        "stored_payload_byte_length": len(fixture["stored_raw"]),
        "stored_payload_sha256": sha256_hex(fixture["stored_raw"]),
        "creation_receipt_ref": manifest["creation_receipt_ref_token"],
        "creation_receipt_byte_length": len(fixture["receipt_raw"]),
        "creation_receipt_sha256": sha256_hex(fixture["receipt_raw"]),
        "owner_trust_registry_id": ids["registry_id"],
        "owner_trust_registry_byte_length": len(fixture["registry_raw"]),
        "owner_trust_registry_sha256": sha256_hex(fixture["registry_raw"]),
        "owner_issuer_anchor_id": ids["owner_issuer_anchor_id"],
        "owner_issuer_anchor_binding_digest": ids["owner_actor_binding_digest"],
        "owner_source_anchor_id": ids["owner_source_anchor_id"],
        "owner_source_binding_digest": ids["owner_source_binding_digest"],
        "subject_original_byte_length": len(fixture["legacy_raw"]),
        "subject_original_sha256": sha256_hex(fixture["legacy_raw"]),
        "verification_result": "VERIFIED_OWNER_TRUSTED_BACKUP_MATCH",
        "verifier_tool_id": "adbflow.protected.owner_trusted_backup_verify",
        "verifier_tool_version": R3_TOOL_VERSION, "never_public": True,
    }


def validate_r3_migration_evidence_model(evidence: object, fixture: dict[str, Any]) -> list[str]:
    if type(evidence) is not dict:
        return ["MIGRATION_EVIDENCE_NOT_OBJECT"]
    errors: list[str] = []
    if set(evidence) != MIGRATION_EVIDENCE_FIELDS:
        errors.append("MIGRATION_EVIDENCE_R3_PARITY_SUBSET_CLOSED_SCHEMA_INVALID")
    if fixture["purpose"] != PURPOSE_LEGACY:
        errors.append("CROSS_PURPOSE_PRE_R1_KEY_BACKUP_CANNOT_BE_MIGRATION_EVIDENCE")
        return sorted(set(errors))
    if evidence.get("record_type") != "migration_backup_evidence" or evidence.get("backup_purpose") != PURPOSE_LEGACY:
        errors.append("MIGRATION_EVIDENCE_TYPE_OR_PURPOSE_INVALID")
    if evidence.get("record_type") in {"ADBFLOW_90C_V1_DURABLE_BACKUP_V1", "owner_trusted_backup_manifest"}:
        errors.append("PRIVATE_OR_RUNTIME_BACKUP_RECORD_NOT_R3_MIGRATION_EVIDENCE")
    expected = make_r3_migration_evidence_model(fixture)
    for key in sorted(MIGRATION_EVIDENCE_FIELDS - {"record_type", "schema_version", "contract_id", "backup_evidence_id", "backup_purpose"}):
        if evidence.get(key) != expected.get(key):
            errors.append("MIGRATION_EVIDENCE_PIN_OR_BOUNDARY_MISMATCH:" + key)
    if evidence.get("never_public") is not True:
        errors.append("MIGRATION_EVIDENCE_NEVER_PUBLIC_REQUIRED")
    return sorted(set(errors))


def simulate_migration_rollback_model(
    *,
    consumption_authored: bool,
    active_switched: bool,
    completed: bool,
    ledger: TestOnlyConsumptionLedger | None = None,
    subject_id: str = "migration-test-only-subject",
) -> dict[str, Any]:
    """Rule-level guard for existing 6dea armed/dispatched ten-step semantics."""
    if active_switched or completed:
        return {"status": "REJECTED", "reason": "ACTIVE_SWITCHED_OR_TERMINAL_ROLLBACK_FORBIDDEN", "preserve_consumption": True, "ten_step_semantics_changed": False}
    if not consumption_authored or ledger is None or ledger.read(subject_id) is None:
        return {"status": "REJECTED", "reason": "ROLLBACK_REQUIRES_EXACT_AUTHORED_CONSUMPTION", "preserve_consumption": True, "ten_step_semantics_changed": False}
    return {"status": "TEST_ONLY_ROLLBACK_GUARD_ACCEPTED", "preserve_consumption": True, "consumption_record": ledger.read(subject_id), "ten_step_semantics_changed": False}


def select_proof_mode(mode: str) -> dict[str, Any]:
    if mode == OWNER_MODE:
        return {
            "accepted_for_test_only_owner_vectors": True, "proof_mode": OWNER_MODE,
            "draft_only": True, "runtime_or_norm_authorized": False,
            "item256_qa_actor_resources_available": False,
        }
    if mode in DISALLOWED_PRODUCTION_MODES:
        return {
            "accepted_for_test_only_owner_vectors": False, "proof_mode": mode,
            "errors": ["NO_FALLBACK_TO_QA_HARNESS_BL03_PROTECTED_CANONICAL_VIRGIN_OR_HASH_CURRENT_K"],
        }
    return {"accepted_for_test_only_owner_vectors": False, "proof_mode": mode, "errors": ["UNKNOWN_PROOF_MODE"]}


def item256_effective_status() -> dict[str, Any]:
    """Machine projection of Owner Item256; never a technical PASS."""
    return {
        "owner_resource_status": "OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION",
        "final_a74_task_bound_qa_status": "NOT_RUN_UNVERIFIED",
        "qa_actor_enrollment": "NOT_ENROLLED",
        "adapter_binding": "NOT_BOUND",
        "ask_or_wait_for_owner_resources": False,
        "runtime_executed": False,
        "a74_executed": 0, "a74_PASS": 0, "a74_FAIL": 0, "a74_NOT_RUN": 74, "a74_BLOCKED": 0,
        "technical_pass": False, "not_a_waiver": True,
        "allowed_continue": [
            "Stage1 preliminary static ABI review",
            "QA-only schema/validator/static oracle",
            "local TEST_ONLY synthetic vectors",
        ],
        "b14": "DEFERRED_BY_OWNER/NOT_RUN_NO_SEAMS",
        "c5": "UNTESTED_UNCLOSED_RESOURCE_UNAVAILABLE/BLOCKED",
        "untested_non_a": 19,
        "formal_independent_qa_signoff": "PENDING_NOT_SIGNED",
    }
