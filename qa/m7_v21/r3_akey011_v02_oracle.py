"""QA-only stdlib rule oracle for Architecture R3 A-KEY-011 Trusted Backup draft v0.2.

This is an independent TEST_ONLY parity model. It does not import or execute runtime,
does not use real Windows/CNG keys, and never treats v0.2 as a frozen norm.
Architecture input bytes/metadata are recorded verbatim; the 10,317-byte
resolution matrix is intentionally reported as QA_HOLD against the requested
10,315-byte publication value.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import hmac
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


DRAFT_V02_ID = "ADBFLOW-V22-R3-AKEY011-OWNER-TRUSTED-BACKUP-DRAFT-0.2"
DRAFT_V02_STATUS = "DRAFT_FOR_GOVERNANCE_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY"
DRAFT_V02_SHA256 = "1d930adfa3fabc9508d0179075b5b82fc3b2e35b4468b655077925289606ee7d"
DRAFT_V02_BYTES = 51128
DRAFT_V02_PATH = "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.2.md"

RESOLUTION_ID = "ADBFLOW-V22-R3-AKEY011-AMBIGUITY-RESOLUTION-0.2"
RESOLUTION_SHA256 = "60d9e47b84bc234657251fee38c097ad606eb0a59c9b5f6353b4f7f8bfbd3b18"
RESOLUTION_REQUESTED_BYTES = 10315
RESOLUTION_ACTUAL_BYTES = 10317
RESOLUTION_PATH = "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-ambiguity-resolution-v0.2.json"

OWNER_BRIEF_PATH = "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-owner-custody-decision-brief.md"
OWNER_BRIEF_SHA256 = "2939e558087fe6df31c9ebd5956d3c92911ae3e591e1308543f92a4ed25f8a1c"
OWNER_BRIEF_BYTES = 3763

OWNER_POLICY_SELECTION = "OWNER_SELECTED_A_ITEM263_E2690"
OWNER_POLICY = {
    "selection": OWNER_POLICY_SELECTION,
    "C-01": "OWNER_DEDICATED_PROTECTED_FIXED_LOCAL_BACKUP_DIRECTORY_RUNTIME_READ_ONLY",
    "C-02": "P1_OWNER_NONEXPORTABLE_WINDOWS_CNG_KEY_WRAPPED_ENCRYPTED_BACKUP_PAYLOAD",
    "C-03": "AT_LEAST_TWO_INDEPENDENT_DURABLE_COPIES_NEW_FACT_ON_ROTATION_OFFLINE_AUDITED_DESTRUCTION",
    "C-04": "DEDICATED_NONEXPORTABLE_OWNER_BACKUP_SOURCE_CNG_ECDSA_P256_KEY_PLUS_INDEPENDENT_ADMIN_KEY_AND_IDENTITY_RUNTIME_PUBLIC_MEMBERSHIP_ONLY",
    "C-05": "DEFAULT_FAIL_CLOSED_OFFLINE_OWNER_RECOVERY_NEW_BACKUP_FACT_REAUTHORIZATION_NO_AUTO_REBUILD_NO_CONSUMPTION_RELEASE",
    "is_v02_normative": False,
    "v03_incorporation_required": True,
}

AUTHORITY_FREEZE = {
    "commit": "6dea75f225b86252130b02be914828727a85187a",
    "tree": "51632f327fa57d524b8c77ea8644e310954906c1",
    "tag": "adbflow-v2.2-r2-authoritative-freeze-corrected",
    "tag_object": "35c0b5b3387232746beeb76cb205cac3ca1d7cda",
}

R3_CONTRACT_ID = "adbflow-phase1-v2-hardened-r3"
R3_SCHEMA_VERSION = "2.3"
R3_TOOL_VERSION = "r3"

OWNER_TRUSTED_BACKUP_MODE = "OWNER_TRUSTED_BACKUP_SOURCE"
FORBIDDEN_V02_MODES = {
    "QA_HARNESS_BACKUP", "AUTHORIZED_BL03", "PROTECTED_CANONICAL_CONSISTENCY",
    "VIRGIN_PROOF_FREE", "HASH_CURRENT_KEY", "FALLBACK", "LEGACY_90C_MIGRATION",
}

PURPOSE_PRE_R1_MANIFEST = "PRE_R1_KEY_UPGRADE"
PURPOSE_PRE_R1_PIN = "PRE_R1_KEY_WITHOUT_VERIFIER"
PURPOSE_LEGACY = "LEGACY_90C_MIGRATION"
SUBJECT_PRE_R1 = "PRE_R1_KEY_WITHOUT_VERIFIER"
SUBJECT_LEGACY = "LEGACY_90C_MIGRATION"
PROFILE_P0 = "OWNER_ONLY_ACL_PROTECTED_MEDIUM_V1"
PROFILE_P1 = "OWNER_APPROVED_WRAPPED_MEDIUM_V1"
WRAP_SYNTHETIC_PROFILE = "TEST_ONLY_OWNER_P1_WRAP_PROFILE_NOT_APPROVED_NORM"
WRAP_SYNTHETIC_VERSION = "TEST_ONLY_0.2"
WRAP_SYNTHETIC_ALGORITHM = "TEST_ONLY_CNG_WRAP_PARITY_ONLY"

UUID4_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
RFC3339_MICRO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$")
SID_RE = re.compile(r"^S-1-[0-9]{1,12}(?:-[0-9]{1,12}){1,14}$")
B64URL_RE = re.compile(r"^[A-Za-z0-9_-]+$")
V02_ROLE_TOKEN_GRAMMAR = re.compile(r"^r3backup:[0-9a-f-]{36}:(manifest|creation-receipt|stored-payload|audit-entry)$")
STRICT_ROLE_TOKEN_GRAMMAR = re.compile(r"^r3backup:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}:(manifest|creation-receipt|stored-payload|audit-entry)$")

TEST_ONLY_SOURCE_KEY = "OWNER_SOURCE"
TEST_ONLY_ADMIN_KEY = "OWNER_ADMIN"
TEST_ONLY_WRAP_KEY = "OWNER_WRAP"
TEST_ONLY_KEY_LABEL = "ITEM262_TEST_ONLY_SYNTHETIC_P256_PARITY_KEY"

T_SOURCE_SNAPSHOT = "2026-12-30T07:50:00.000000Z"
T_PAYLOAD_WRITE = "2026-12-30T07:55:00.000000Z"
T_RECEIPT = "2026-12-30T08:00:00.000000Z"
T_MANIFEST = "2026-12-30T08:00:01.000000Z"
T_PREPARED = "2026-12-30T09:00:00.000000Z"
T_NOW = "2026-12-30T09:00:00.000000Z"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_owner_mode(mode: object) -> list[str]:
    return [] if mode == OWNER_TRUSTED_BACKUP_MODE else ["V02_MODE_NOT_ALLOWED_FAIL_CLOSED_ZERO_WRITE"]


def canonical_v1_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def strict_json(raw: bytes) -> Any:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, value in items:
            if key in obj:
                raise ValueError("DUPLICATE_JSON_KEY")
            obj[key] = value
        return obj

    def reject(value: str) -> Any:
        raise ValueError("NONFINITE_JSON_CONSTANT:" + value)

    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=reject)


def utc_micro(text: object) -> int:
    if type(text) is not str or RFC3339_MICRO_RE.fullmatch(text) is None:
        raise ValueError("CANONICAL_UTC_MICROSECOND_TIMESTAMP_REQUIRED")
    dt = datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
    return int((dt - datetime(1970, 1, 1, tzinfo=timezone.utc)) // timedelta(microseconds=1))


def b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def b64url_decode(text: object) -> bytes | None:
    if type(text) is not str or not text or "=" in text or B64URL_RE.fullmatch(text) is None:
        return None
    try:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except Exception:
        return None


def is_uuid4(value: object) -> bool:
    return type(value) is str and UUID4_RE.fullmatch(value) is not None


def is_hex64(value: object) -> bool:
    return type(value) is str and HEX64_RE.fullmatch(value) is not None and value != "0" * 64


def test_key_id(label: str) -> str:
    return sha256_hex(b"ITEM262_TEST_ONLY_PUBLIC_SPKI_LABEL\x00" + label.encode("ascii"))


def test_spki_b64(label: str) -> str:
    return b64url_encode((TEST_ONLY_KEY_LABEL + ":" + label).encode("ascii") + b"\x00" + hashlib.sha256(label.encode("ascii")).digest())


def test_sign(label: str, domain: str, core: bytes) -> str:
    key = hashlib.sha256((TEST_ONLY_KEY_LABEL + ":" + label).encode("ascii")).digest()
    return b64url_encode(hmac.new(key, domain.encode("ascii") + b"\x00" + core, hashlib.sha256).digest())


def test_verify(label: str, domain: str, core: bytes, signature: object) -> bool:
    return type(signature) is str and hmac.compare_digest(test_sign(label, domain, core), signature)


def owner_actor_binding_digest_test_only(owner_sid: str) -> str:
    return sha256_hex(b"adbflow.authorization.owner_actor_binding.v1\x00" + owner_sid.encode("ascii"))


def issuer_anchor_binding_digest(entry: dict[str, Any]) -> str:
    payload = {
        "schema_version": "owner_pre_r1_issuer_anchor.v1",
        "anchor_id": entry["anchor_id"], "owner_actor_binding_digest": entry["owner_actor_binding_digest"],
        "owner_principal_id": entry["owner_principal_id"], "allowed_actor_kind": "STATE_ROOT_OWNER",
        "allowed_authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP",
        "qa_harness_ref": None, "issuer_role": "PRE_R1_KEY_UPGRADE_ISSUER",
    }
    return sha256_hex(b"adbflow.trust.owner_pre_r1_issuer_anchor.v1\x00" + canonical_v1_bytes(payload))


def backup_source_anchor_binding_digest(entry: dict[str, Any]) -> str:
    payload = {
        "schema_version": "owner_backup_source_anchor.v1",
        "anchor_id": entry["anchor_id"], "owner_actor_binding_digest": entry["owner_actor_binding_digest"],
        "owner_principal_id": entry["owner_principal_id"], "allowed_actor_kind": "STATE_ROOT_OWNER",
        "allowed_authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP",
        "qa_harness_ref": None, "backup_source_kind": "OWNER_TRUSTED_DURABLE_BACKUP",
        "owner_source_key_id": entry["owner_source_key_id"], "signature_algorithm": "ECDSA_P256_SHA256_DER",
    }
    return sha256_hex(b"adbflow.trust.owner_backup_source_anchor.v1\x00" + canonical_v1_bytes(payload))


def registry_source_binding_digest(registry: dict[str, Any]) -> str:
    core = {k: v for k, v in registry.items() if k != "source_binding_digest"}
    return sha256_hex(b"adbflow.trust.owner_backup_registry_source_binding.v1\x00" + canonical_v1_bytes(core))


def source_root_binding_digest(pin: dict[str, Any], volume_token: str) -> str:
    p1_fields = None
    if pin.get("storage_protection_profile") == PROFILE_P1:
        p1_fields = {
            "wrapping_profile_id": pin.get("wrapping_profile_id"),
            "wrapping_profile_version": pin.get("wrapping_profile_version"),
            "wrapping_algorithm": pin.get("wrapping_algorithm"),
            "owner_wrap_key_id": pin.get("owner_wrap_key_id"),
        }
    payload = {
        "schema_version": "owner_backup_source_root_binding.v1",
        "owner_backup_source_root_id": pin["owner_backup_source_root_id"],
        "fixed_config_root_id": pin["fixed_config_root_id"],
        "owner_backup_source_policy_id": pin["owner_backup_source_policy_id"],
        "owner_backup_source_policy_version": pin["owner_backup_source_policy_version"],
        "storage_protection_profile": pin["storage_protection_profile"],
        "p1_wrapping_fields_if_any": p1_fields,
        "volume_or_medium_token": volume_token,
    }
    return sha256_hex(b"adbflow.owner_backup.source_root_binding.v1\x00" + canonical_v1_bytes(payload))


def build_code_identity(file_inventory: list[dict[str, str]]) -> str:
    ordered = sorted(file_inventory, key=lambda row: row["relative_path"])
    return sha256_hex(canonical_v1_bytes(ordered))


def deployment_binding_digest(pin: dict[str, Any]) -> str:
    p1_fields = None
    if pin.get("storage_protection_profile") == PROFILE_P1:
        p1_fields = {
            "wrapping_profile_id": pin.get("wrapping_profile_id"),
            "wrapping_profile_version": pin.get("wrapping_profile_version"),
            "wrapping_algorithm": pin.get("wrapping_algorithm"),
            "owner_wrap_key_id": pin.get("owner_wrap_key_id"),
        }
    payload = {
        "schema_version": "owner_backup_deployment_binding.v1",
        "owner_trust_registry_id": pin["owner_trust_registry_id"],
        "owner_trust_registry_byte_length": pin["owner_trust_registry_byte_length"],
        "owner_trust_registry_sha256": pin["owner_trust_registry_sha256"],
        "fixed_config_root_id": pin["fixed_config_root_id"],
        "fixed_config_root_relative_components": pin["fixed_config_root_relative_components"],
        "relative_path": pin["relative_path"],
        "owner_backup_source_root_id": pin["owner_backup_source_root_id"],
        "owner_backup_source_root_binding_digest": pin["owner_backup_source_root_binding_digest"],
        "owner_backup_source_policy_id": pin["owner_backup_source_policy_id"],
        "owner_backup_source_policy_version": pin["owner_backup_source_policy_version"],
        "allowed_purposes": pin["allowed_purposes"],
        "storage_protection_profile": pin["storage_protection_profile"],
        "p1_wrapping_fields_if_any": p1_fields,
        "allowed_source_anchors": pin["allowed_source_anchors"],
        "build_code_identity": pin["build_code_identity"],
    }
    return sha256_hex(b"adbflow.owner_backup.deployment_binding.v1\x00" + canonical_v1_bytes(payload))


REGISTRY_TOP_KEYS = {
    "record_type", "schema_version", "contract_id", "registry_id", "registry_generation",
    "configured_at", "configured_by", "entries", "source_binding_digest", "never_public",
}
REGISTRY_ENTRY_KEYS = {
    "anchor_id", "anchor_kind", "owner_actor_binding_digest", "owner_principal_id",
    "allowed_actor_kind", "allowed_authorization_source", "qa_harness_ref",
    "backup_source_kind", "owner_source_key_id", "owner_source_key_der_spki_b64url",
    "signature_algorithm", "anchor_binding_digest", "active_from", "active_until",
    "status", "never_public",
}

MANIFEST_COMMON_FIELDS = {
    "record_type", "schema_version", "contract_id", "backup_fact_id", "archive_fact_id",
    "backup_purpose", "subject_kind", "subject_contract_id", "subject_schema_version",
    "subject_original_byte_length", "subject_original_sha256", "manifest_generated_at",
    "tool_id", "tool_version", "owner_actor_binding_digest", "owner_source_anchor_id",
    "owner_source_binding_digest", "owner_trust_registry_id", "owner_trust_registry_byte_length",
    "owner_trust_registry_sha256", "owner_source_key_id", "signature_algorithm",
    "manifest_signature_b64url", "logical_payload_format", "logical_payload_byte_length",
    "logical_payload_sha256", "stored_payload_byte_length", "stored_payload_sha256",
    "storage_protection_profile", "backup_source_role", "bundle_ref_token",
    "creation_receipt_ref_token", "creation_receipt_byte_length", "creation_receipt_sha256",
    "wrapping_profile_id", "wrapping_profile_version", "wrapping_algorithm", "owner_wrap_key_id",
    "ceremony_id", "ceremony_nonce", "ceremony_sequence", "source_snapshot_at",
    "durable_copy_generation", "backup_policy_id", "backup_policy_version",
    "source_cutoff_policy_version", "audit_entry_byte_length", "audit_entry_sha256",
    "never_public",
}
MANIFEST_PRE_R1_FIELDS = {
    "key_byte_length", "key_sha256", "canonical_device_key_internal", "expected_device_ref",
    "expected_existing_keyed_alias", "expected_existing_keyed_masked_serial",
    "display_domain_version", "display_formula_version",
}
MANIFEST_LEGACY_FIELDS = {
    "source_intent_id", "source_record_type", "source_contract_id", "source_schema_version",
}
PAYLOAD_COMMON_FIELDS = {
    "record_type", "schema_version", "contract_id", "backup_fact_id", "backup_purpose",
    "subject_original_byte_length", "subject_original_sha256", "never_public",
}
PAYLOAD_PRE_R1_FIELDS = {"key_byte_length", "key_material_b64url", "key_sha256"}
PAYLOAD_LEGACY_FIELDS = {"legacy_raw_b64url"}
RECEIPT_FIELDS = {
    "record_type", "schema_version", "contract_id", "receipt_id", "backup_fact_id",
    "archive_fact_id", "backup_purpose", "subject_kind", "subject_contract_id",
    "subject_schema_version", "subject_original_byte_length", "subject_original_sha256",
    "owner_actor_binding_digest", "owner_source_anchor_id", "owner_source_binding_digest",
    "owner_source_key_id", "signature_algorithm", "created_at", "source_snapshot_at",
    "payload_write_completed_at", "logical_payload_byte_length", "logical_payload_sha256",
    "stored_payload_byte_length", "stored_payload_sha256", "storage_protection_profile",
    "wrapping_profile_id", "wrapping_profile_version", "wrapping_algorithm", "owner_wrap_key_id",
    "ceremony_id", "ceremony_nonce", "ceremony_sequence", "backup_writer_tool_id",
    "backup_writer_tool_version", "audit_ledger_role", "previous_audit_entry_sha256",
    "durability_observation", "owner_source_signature_b64url", "never_public",
}
DURABILITY_FIELDS = {
    "payload_write_completed", "payload_file_fsync_observed", "directory_metadata_flush_observed",
    "reopen_read_byte_length", "reopen_read_sha256", "reopen_identity_match", "medium_profile",
}
AUDIT_ENTRY_FIELDS = {
    "record_type", "schema_version", "contract_id", "source_anchor_id", "ceremony_id",
    "ceremony_nonce", "ceremony_sequence", "receipt_id", "receipt_byte_length",
    "receipt_sha256", "previous_audit_entry_sha256", "audit_sequence", "appended_at",
    "never_public",
}
PIN_CORE_FIELDS = {
    "schema_version", "contract_id", "owner_trust_registry_id", "owner_trust_registry_byte_length",
    "owner_trust_registry_sha256", "fixed_config_root_id", "fixed_config_root_relative_components",
    "relative_path", "owner_backup_source_root_id", "owner_backup_source_root_binding_digest",
    "owner_backup_source_policy_id", "owner_backup_source_policy_version", "allowed_purposes",
    "storage_protection_profile", "wrapping_profile_id", "wrapping_profile_version",
    "wrapping_algorithm", "owner_wrap_key_id", "allowed_source_anchors", "build_code_identity",
    "deployment_binding_digest",
}

ROLE_TOKEN_STRICT_TEST = re.compile(r"^r3backup:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}:(manifest|creation-receipt|stored-payload|audit-entry)$")


def _role(fact_id: str, role: str) -> str:
    return "r3backup:" + fact_id + ":" + role


def _valid_role(value: object, fact_id: str, role: str) -> bool:
    return value == _role(fact_id, role) and type(value) is str and ROLE_TOKEN_STRICT_TEST.fullmatch(value) is not None


def make_v02_test_only_fixture(
    *,
    purpose: str = PURPOSE_PRE_R1_MANIFEST,
    profile: str = PROFILE_P1,
    backup_fact_id: str = "26200000-0000-4000-8000-000000000001",
    registry_id: str = "26200000-0000-4000-8000-000000000101",
    issuer_anchor_id: str = "26200000-0000-4000-8000-000000000201",
    source_anchor_id: str = "26200000-0000-4000-8000-000000000202",
    owner_sid: str = "S-1-5-21-2620000000-2620000001-2620000002-1001",
) -> dict[str, Any]:
    k_raw = hashlib.sha256(b"ITEM262_TEST_ONLY_PRE_R1_KEY_NEVER_REAL").digest()
    legacy_raw = b'{"canonical_device_key":"' + hashlib.sha256(b"ITEM262_TEST_ONLY_LEGACY_DEVICE").hexdigest().encode() + b'","created_at":"2026-12-30T07:40:00.000000Z","intent_id":"26200000-0000-4000-8000-000000000010","operation":"ARM","phase":"ARMED","schema_version":"1.0"}\n'
    subject_original = k_raw if purpose == PURPOSE_PRE_R1_MANIFEST else legacy_raw
    subject_kind = SUBJECT_PRE_R1 if purpose == PURPOSE_PRE_R1_MANIFEST else SUBJECT_LEGACY
    owner_actor_digest = owner_actor_binding_digest_test_only(owner_sid)
    source_key_id, source_spki = test_key_id(TEST_ONLY_SOURCE_KEY), test_spki_b64(TEST_ONLY_SOURCE_KEY)
    admin_key_id = test_key_id(TEST_ONLY_ADMIN_KEY)
    wrap_key_id = test_key_id(TEST_ONLY_WRAP_KEY)
    issuer_entry = {
        "anchor_id": issuer_anchor_id, "anchor_kind": "ISSUER", "owner_actor_binding_digest": owner_actor_digest,
        "owner_principal_id": owner_sid, "allowed_actor_kind": "STATE_ROOT_OWNER",
        "allowed_authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None,
        "backup_source_kind": None, "owner_source_key_id": None, "owner_source_key_der_spki_b64url": None,
        "signature_algorithm": None, "anchor_binding_digest": "", "active_from": "2026-12-30T07:00:00.000000Z",
        "active_until": "2027-01-30T07:00:00.000000Z", "status": "ACTIVE", "never_public": True,
    }
    issuer_entry["anchor_binding_digest"] = issuer_anchor_binding_digest(issuer_entry)
    source_entry = {
        "anchor_id": source_anchor_id, "anchor_kind": "BACKUP_SOURCE", "owner_actor_binding_digest": owner_actor_digest,
        "owner_principal_id": owner_sid, "allowed_actor_kind": "STATE_ROOT_OWNER",
        "allowed_authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None,
        "backup_source_kind": "OWNER_TRUSTED_DURABLE_BACKUP", "owner_source_key_id": source_key_id,
        "owner_source_key_der_spki_b64url": source_spki, "signature_algorithm": "ECDSA_P256_SHA256_DER",
        "anchor_binding_digest": "", "active_from": "2026-12-30T07:00:00.000000Z",
        "active_until": "2027-01-30T07:00:00.000000Z", "status": "ACTIVE", "never_public": True,
    }
    source_entry["anchor_binding_digest"] = backup_source_anchor_binding_digest(source_entry)
    registry = {
        "record_type": "owner_trusted_backup_registry", "schema_version": R3_SCHEMA_VERSION,
        "contract_id": R3_CONTRACT_ID, "registry_id": registry_id, "registry_generation": 1,
        "configured_at": "2026-12-30T07:00:00.000000Z", "configured_by": "STATE_ROOT_OWNER",
        "entries": [issuer_entry, source_entry], "source_binding_digest": "", "never_public": True,
    }
    registry["source_binding_digest"] = registry_source_binding_digest(registry)
    registry_raw = canonical_v1_bytes(registry)
    registry_sha = sha256_hex(registry_raw)
    payload: dict[str, Any] = {
        "record_type": "owner_trusted_backup_logical_payload", "schema_version": R3_SCHEMA_VERSION,
        "contract_id": R3_CONTRACT_ID, "backup_fact_id": backup_fact_id, "backup_purpose": purpose,
        "subject_original_byte_length": len(subject_original), "subject_original_sha256": sha256_hex(subject_original),
        "never_public": True,
    }
    if purpose == PURPOSE_PRE_R1_MANIFEST:
        payload.update({"key_byte_length": 32, "key_material_b64url": b64url_encode(k_raw), "key_sha256": sha256_hex(k_raw)})
    else:
        payload.update({"legacy_raw_b64url": b64url_encode(legacy_raw)})
    logical_raw = canonical_v1_bytes(payload)
    if profile == PROFILE_P0:
        stored_raw = logical_raw
        wrap_fields = {"wrapping_profile_id": None, "wrapping_profile_version": None, "wrapping_algorithm": None, "owner_wrap_key_id": None}
    else:
        stored_raw = b"TEST_ONLY_CNG_WRAPPER_PARITY_ONLY\x00" + logical_raw
        wrap_fields = {
            "wrapping_profile_id": WRAP_SYNTHETIC_PROFILE, "wrapping_profile_version": WRAP_SYNTHETIC_VERSION,
            "wrapping_algorithm": WRAP_SYNTHETIC_ALGORITHM, "owner_wrap_key_id": wrap_key_id,
        }
    audit_entry = {
        "record_type": "owner_trusted_backup_custody_audit_entry", "schema_version": R3_SCHEMA_VERSION,
        "contract_id": R3_CONTRACT_ID, "source_anchor_id": source_anchor_id,
        "ceremony_id": "26200000-0000-4000-8000-000000000301", "ceremony_nonce": b64url_encode(hashlib.sha256(b"ITEM262_TEST_ONLY_CEREMONY_NONCE").digest()),
        "ceremony_sequence": 1, "receipt_id": "26200000-0000-4000-8000-000000000401",
        "receipt_byte_length": 0, "receipt_sha256": "0" * 64, "previous_audit_entry_sha256": None,
        "audit_sequence": 1, "appended_at": T_RECEIPT, "never_public": True,
    }
    # Receipt is built after the audit placeholder pins are known.
    receipt_base: dict[str, Any] = {
        "record_type": "owner_trusted_backup_creation_receipt", "schema_version": R3_SCHEMA_VERSION,
        "contract_id": R3_CONTRACT_ID, "receipt_id": audit_entry["receipt_id"], "backup_fact_id": backup_fact_id,
        "archive_fact_id": backup_fact_id, "backup_purpose": purpose, "subject_kind": subject_kind,
        "subject_contract_id": "adbflow-phase1-v2-hardened-r2", "subject_schema_version": "2.2",
        "subject_original_byte_length": len(subject_original), "subject_original_sha256": sha256_hex(subject_original),
        "owner_actor_binding_digest": owner_actor_digest, "owner_source_anchor_id": source_anchor_id,
        "owner_source_binding_digest": source_entry["anchor_binding_digest"], "owner_source_key_id": source_key_id,
        "signature_algorithm": "ECDSA_P256_SHA256_DER", "created_at": T_RECEIPT,
        "source_snapshot_at": T_SOURCE_SNAPSHOT, "payload_write_completed_at": T_PAYLOAD_WRITE,
        "logical_payload_byte_length": len(logical_raw), "logical_payload_sha256": sha256_hex(logical_raw),
        "stored_payload_byte_length": len(stored_raw), "stored_payload_sha256": sha256_hex(stored_raw),
        "storage_protection_profile": profile, **wrap_fields,
        "ceremony_id": audit_entry["ceremony_id"], "ceremony_nonce": audit_entry["ceremony_nonce"],
        "ceremony_sequence": 1, "backup_writer_tool_id": "adbflow.protected.owner_trusted_backup_writer",
        "backup_writer_tool_version": R3_TOOL_VERSION, "audit_ledger_role": "OWNER_CUSTODY_AUDIT_LEDGER",
        "previous_audit_entry_sha256": None,
        "durability_observation": {
            "payload_write_completed": True, "payload_file_fsync_observed": True,
            "directory_metadata_flush_observed": True, "reopen_read_byte_length": len(stored_raw),
            "reopen_read_sha256": sha256_hex(stored_raw), "reopen_identity_match": True, "medium_profile": profile,
        },
        "owner_source_signature_b64url": "", "never_public": True,
    }
    receipt_core = {k: v for k, v in receipt_base.items() if k != "owner_source_signature_b64url"}
    receipt_base["owner_source_signature_b64url"] = test_sign(TEST_ONLY_SOURCE_KEY, "adbflow.owner_trusted_backup.receipt.v1", canonical_v1_bytes(receipt_core))
    receipt_raw = canonical_v1_bytes(receipt_base)
    audit_entry["receipt_byte_length"] = len(receipt_raw)
    audit_entry["receipt_sha256"] = sha256_hex(receipt_raw)
    audit_raw = canonical_v1_bytes(audit_entry)
    manifest: dict[str, Any] = {
        "record_type": "owner_trusted_backup_manifest", "schema_version": R3_SCHEMA_VERSION,
        "contract_id": R3_CONTRACT_ID, "backup_fact_id": backup_fact_id, "archive_fact_id": backup_fact_id,
        "backup_purpose": purpose, "subject_kind": subject_kind,
        "subject_contract_id": receipt_base["subject_contract_id"], "subject_schema_version": receipt_base["subject_schema_version"],
        "subject_original_byte_length": len(subject_original), "subject_original_sha256": sha256_hex(subject_original),
        "manifest_generated_at": T_MANIFEST, "tool_id": "adbflow.protected.owner_trusted_backup_manifest", "tool_version": R3_TOOL_VERSION,
        "owner_actor_binding_digest": owner_actor_digest, "owner_source_anchor_id": source_anchor_id,
        "owner_source_binding_digest": source_entry["anchor_binding_digest"], "owner_trust_registry_id": registry_id,
        "owner_trust_registry_byte_length": len(registry_raw), "owner_trust_registry_sha256": registry_sha,
        "owner_source_key_id": source_key_id, "signature_algorithm": "ECDSA_P256_SHA256_DER",
        "manifest_signature_b64url": "", "logical_payload_format": "OWNER_TRUSTED_BACKUP_LOGICAL_PAYLOAD_V1",
        "logical_payload_byte_length": len(logical_raw), "logical_payload_sha256": sha256_hex(logical_raw),
        "stored_payload_byte_length": len(stored_raw), "stored_payload_sha256": sha256_hex(stored_raw),
        "storage_protection_profile": profile, "backup_source_role": "OWNER_CUSTODY_READ_ONLY_BACKUP",
        "bundle_ref_token": _role(backup_fact_id, "stored-payload"), "creation_receipt_ref_token": _role(backup_fact_id, "creation-receipt"),
        "creation_receipt_byte_length": len(receipt_raw), "creation_receipt_sha256": sha256_hex(receipt_raw),
        **wrap_fields, "ceremony_id": audit_entry["ceremony_id"], "ceremony_nonce": audit_entry["ceremony_nonce"],
        "ceremony_sequence": audit_entry["ceremony_sequence"], "source_snapshot_at": T_SOURCE_SNAPSHOT,
        "durable_copy_generation": 2, "backup_policy_id": "TEST_ONLY_OWNER_BACKUP_POLICY",
        "backup_policy_version": "0.2-draft-review", "source_cutoff_policy_version": "TEST_ONLY_SOURCE_CUTOFF_POLICY_v0_2",
        "audit_entry_byte_length": len(audit_raw), "audit_entry_sha256": sha256_hex(audit_raw), "never_public": True,
    }
    if purpose == PURPOSE_PRE_R1_MANIFEST:
        manifest.update({
            "key_byte_length": 32, "key_sha256": sha256_hex(k_raw),
            "canonical_device_key_internal": sha256_hex(b"ITEM262_TEST_ONLY_CANONICAL_DEVICE_KEY"),
            "expected_device_ref": "TEST_ONLY_DEVICE_REF_262",
            "expected_existing_keyed_alias": "device-TESTALIAS262",
            "expected_existing_keyed_masked_serial": "[REDACTED_HMAC_0123456789abcdef]",
            "display_domain_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1",
            "display_formula_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1",
        })
    else:
        manifest.update({
            "source_intent_id": "26200000-0000-4000-8000-000000000010",
            "source_record_type": "arm_intent", "source_contract_id": "adbflow-phase1-v2-hardened-r1",
            "source_schema_version": "1.0",
        })
    manifest_core = {k: v for k, v in manifest.items() if k != "manifest_signature_b64url"}
    manifest["manifest_signature_b64url"] = test_sign(TEST_ONLY_SOURCE_KEY, "adbflow.owner_trusted_backup.manifest.v1", canonical_v1_bytes(manifest_core))
    manifest_raw = canonical_v1_bytes(manifest)
    policy_files = [
        {"relative_path": "adbflow/__init__.py", "sha256": sha256_hex(b"TEST_ONLY_INIT")},
        {"relative_path": "adbflow/runtime_core.py", "sha256": sha256_hex(b"TEST_ONLY_RUNTIME_CORE")},
    ]
    build_identity = build_code_identity(policy_files)
    pin_core: dict[str, Any] = {
        "schema_version": "owner_trusted_backup_compiled_pin.v1", "contract_id": R3_CONTRACT_ID,
        "owner_trust_registry_id": registry_id, "owner_trust_registry_byte_length": len(registry_raw),
        "owner_trust_registry_sha256": registry_sha,
        "fixed_config_root_id": "WINDOWS_LOCALAPPDATA_ADBFLOW_TRUST_CONFIG_V1",
        "fixed_config_root_relative_components": ["AdbFlow", "trust-config"], "relative_path": "trust-anchors.registry.json",
        "owner_backup_source_root_id": "26200000-0000-4000-8000-000000000501",
        "owner_backup_source_root_binding_digest": "", "owner_backup_source_policy_id": "TEST_ONLY_OWNER_BACKUP_POLICY",
        "owner_backup_source_policy_version": "0.2-draft-review",
        "allowed_purposes": [PURPOSE_PRE_R1_PIN, PURPOSE_LEGACY],
        "storage_protection_profile": profile, **wrap_fields,
        "allowed_source_anchors": [{"anchor_id": source_anchor_id, "anchor_binding_digest": source_entry["anchor_binding_digest"], "owner_source_key_id": source_key_id}],
        "build_code_identity": build_identity, "deployment_binding_digest": "",
    }
    pin_core["owner_backup_source_root_binding_digest"] = source_root_binding_digest(pin_core, "TEST_ONLY_LOCALAPPDATA_PROTECTED_BACKUP_DIR")
    pin_core["deployment_binding_digest"] = deployment_binding_digest(pin_core)
    pin_sha = sha256_hex(canonical_v1_bytes(pin_core))
    return {
        "test_only": True, "production_eligible": False,
        "purpose": purpose, "profile": profile, "k_raw": k_raw, "legacy_raw": legacy_raw,
        "manifest": manifest, "manifest_raw": manifest_raw, "logical_payload": payload, "logical_raw": logical_raw,
        "stored_raw": stored_raw, "receipt": receipt_base, "receipt_raw": receipt_raw, "audit_entry": audit_entry,
        "audit_raw": audit_raw, "registry": registry, "registry_raw": registry_raw, "registry_sha256": registry_sha,
        "pin_core": pin_core, "pin_raw": canonical_v1_bytes(pin_core),
        "pin_sha256": pin_sha, "build_files": policy_files, "build_input_manifest_sha256": sha256_hex(b"TEST_ONLY_FINAL_BUILD_INPUT_MANIFEST"),
        "owner_policy": copy.deepcopy(OWNER_POLICY),
        "journal_prepared_at": T_PREPARED, "now": T_NOW,
        "ids": {"owner_sid": owner_sid, "owner_actor_binding_digest": owner_actor_digest,
                "owner_source_anchor_id": source_anchor_id, "owner_issuer_anchor_id": issuer_anchor_id,
                "owner_source_key_id": source_key_id, "owner_wrap_key_id": wrap_key_id, "backup_fact_id": backup_fact_id, "registry_id": registry_id},
    }


def validate_test_only_marker(fx: dict[str, Any]) -> list[str]:
    return [] if fx.get("test_only") is True and fx.get("production_eligible") is False else ["TEST_ONLY_V02_FIXTURE_MARKER_INVALID"]


def validate_registry_v02(fx: dict[str, Any], *, now: str = T_NOW) -> list[str]:
    reg = fx["registry"]
    errors: list[str] = []
    if set(reg) != REGISTRY_TOP_KEYS:
        errors.append("V02_REGISTRY_CLOSED_SCHEMA_INVALID")
    if canonical_v1_bytes(reg) != fx["registry_raw"]:
        errors.append("V02_REGISTRY_RAW_CANONICAL_OR_PIN_MISMATCH")
    if reg.get("record_type") != "owner_trusted_backup_registry" or reg.get("schema_version") != R3_SCHEMA_VERSION or reg.get("contract_id") != R3_CONTRACT_ID:
        errors.append("V02_REGISTRY_TYPE_VERSION_CONTRACT_INVALID")
    if not is_uuid4(reg.get("registry_id")) or type(reg.get("registry_generation")) is not int or reg.get("registry_generation", 0) < 1:
        errors.append("V02_REGISTRY_ID_OR_GENERATION_INVALID")
    if reg.get("configured_by") != "STATE_ROOT_OWNER" or reg.get("never_public") is not True:
        errors.append("V02_REGISTRY_OWNER_OR_NEVER_PUBLIC_INVALID")
    try:
        utc_micro(reg.get("configured_at"))
    except Exception:
        errors.append("V02_REGISTRY_CONFIGURED_AT_NOT_CANONICAL_UTC_MICROSECOND")
    if reg.get("source_binding_digest") != registry_source_binding_digest(reg):
        errors.append("V02_REGISTRY_SOURCE_BINDING_DIGEST_MISMATCH")
    entries = reg.get("entries")
    if type(entries) is not list or not entries or len(entries) != len({e.get("anchor_id") for e in entries if isinstance(e, dict)}):
        errors.append("V02_REGISTRY_ENTRIES_OR_ANCHOR_UNIQUENESS_INVALID")
        return sorted(set(errors))
    active_roles: set[tuple[str, str, str, str | None]] = set()
    active_source_keys: set[str] = set()
    for entry in entries:
        if type(entry) is not dict or set(entry) != REGISTRY_ENTRY_KEYS:
            errors.append("V02_REGISTRY_ENTRY_CLOSED_SCHEMA_INVALID")
            continue
        if not is_uuid4(entry.get("anchor_id")) or not is_hex64(entry.get("anchor_binding_digest")):
            errors.append("V02_REGISTRY_ENTRY_ANCHOR_OR_BINDING_INVALID")
        if entry.get("allowed_actor_kind") != "STATE_ROOT_OWNER" or entry.get("allowed_authorization_source") != "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP" or entry.get("qa_harness_ref") is not None or entry.get("never_public") is not True:
            errors.append("V02_REGISTRY_ENTRY_OWNER_TRUSTED_BACKUP_BOUNDARY_INVALID")
        try:
            if entry.get("owner_actor_binding_digest") != owner_actor_binding_digest_test_only(str(entry.get("owner_principal_id", ""))):
                errors.append("V02_REGISTRY_OWNER_ACTOR_BINDING_MISMATCH")
            if type(entry.get("owner_principal_id")) is not str or SID_RE.fullmatch(entry["owner_principal_id"]) is None:
                errors.append("V02_REGISTRY_OWNER_PRINCIPAL_SID_INVALID")
        except Exception:
            errors.append("V02_REGISTRY_OWNER_BINDING_COMPUTE_FAILED")
        try:
            af, au, cur = utc_micro(entry.get("active_from")), utc_micro(entry.get("active_until")), utc_micro(now)
            if not af < au:
                errors.append("V02_REGISTRY_ENTRY_WINDOW_NOT_INCREASING")
            if entry.get("status") == "ACTIVE" and not (af <= cur < au):
                errors.append("V02_REGISTRY_ACTIVE_ENTRY_OUTSIDE_WINDOW")
        except Exception:
            errors.append("V02_REGISTRY_ENTRY_TIME_NOT_CANONICAL_UTC_MICROSECOND")
        if entry.get("status") not in {"ACTIVE", "RETIRED"}:
            errors.append("V02_REGISTRY_ENTRY_STATUS_INVALID")
        if entry.get("anchor_kind") == "ISSUER":
            if any(entry.get(k) is not None for k in ("backup_source_kind", "owner_source_key_id", "owner_source_key_der_spki_b64url", "signature_algorithm")):
                errors.append("V02_REGISTRY_ISSUER_HAS_BACKUP_SOURCE_FIELDS")
            if entry.get("anchor_binding_digest") != issuer_anchor_binding_digest(entry):
                errors.append("V02_REGISTRY_ISSUER_ANCHOR_FORMULA_MISMATCH")
        elif entry.get("anchor_kind") == "BACKUP_SOURCE":
            if entry.get("backup_source_kind") != "OWNER_TRUSTED_DURABLE_BACKUP" or entry.get("signature_algorithm") != "ECDSA_P256_SHA256_DER":
                errors.append("V02_REGISTRY_BACKUP_SOURCE_KIND_OR_ALGORITHM_INVALID")
            if not is_hex64(entry.get("owner_source_key_id")) or b64url_decode(entry.get("owner_source_key_der_spki_b64url")) is None:
                errors.append("V02_REGISTRY_BACKUP_SOURCE_KEY_MEMBERSHIP_INVALID")
            if entry.get("anchor_binding_digest") != backup_source_anchor_binding_digest(entry):
                errors.append("V02_REGISTRY_BACKUP_SOURCE_ANCHOR_FORMULA_MISMATCH")
            if entry.get("owner_source_key_id") != test_key_id(TEST_ONLY_SOURCE_KEY):
                errors.append("V02_REGISTRY_BACKUP_SOURCE_KEY_ID_NOT_SYNTHETIC_MEMBERSHIP_PIN")
            active_source_keys.add(str(entry.get("owner_source_key_id")))
        else:
            errors.append("V02_REGISTRY_ANCHOR_KIND_INVALID")
        if entry.get("status") == "ACTIVE":
            shape = (str(entry.get("anchor_kind")), str(entry.get("allowed_actor_kind")), str(entry.get("allowed_authorization_source")), entry.get("backup_source_kind"))
            if shape in active_roles:
                errors.append("V02_REGISTRY_DUPLICATE_ACTIVE_ROLE_SOURCE_KIND")
            active_roles.add(shape)
    if sum(1 for e in entries if e.get("status") == "ACTIVE" and e.get("anchor_kind") == "BACKUP_SOURCE") != 1:
        errors.append("V02_REGISTRY_REQUIRES_ONE_ACTIVE_BACKUP_SOURCE")
    if sum(1 for e in entries if e.get("status") == "ACTIVE" and e.get("anchor_kind") == "ISSUER") != 1:
        errors.append("V02_REGISTRY_REQUIRES_ONE_ACTIVE_OWNER_ISSUER")
    return sorted(set(errors))


def validate_manifest_v02(fx: dict[str, Any]) -> list[str]:
    m = fx["manifest"]
    purpose = fx["purpose"]
    profile = fx["profile"]
    errors: list[str] = []
    allowed = set(MANIFEST_COMMON_FIELDS) | (MANIFEST_PRE_R1_FIELDS if purpose == PURPOSE_PRE_R1_MANIFEST else MANIFEST_LEGACY_FIELDS)
    if set(m) != allowed:
        errors.append("V02_MANIFEST_CLOSED_SCHEMA_OR_PURPOSE_FIELDS_INVALID")
    if m.get("record_type") != "owner_trusted_backup_manifest" or m.get("schema_version") != R3_SCHEMA_VERSION or m.get("contract_id") != R3_CONTRACT_ID or m.get("never_public") is not True:
        errors.append("V02_MANIFEST_IDENTITY_VERSION_OR_NEVER_PUBLIC_INVALID")
    if m.get("tool_id") != "adbflow.protected.owner_trusted_backup_manifest" or m.get("tool_version") != R3_TOOL_VERSION or m.get("signature_algorithm") != "ECDSA_P256_SHA256_DER" or m.get("logical_payload_format") != "OWNER_TRUSTED_BACKUP_LOGICAL_PAYLOAD_V1" or m.get("backup_source_role") != "OWNER_CUSTODY_READ_ONLY_BACKUP":
        errors.append("V02_MANIFEST_TOOL_FORMAT_SIGNATURE_OR_SOURCE_ROLE_INVALID")
    if "manifest_digest_input" in m:
        errors.append("V02_MANIFEST_SELF_HASH_FIELD_FORBIDDEN")
    expected_subject = SUBJECT_PRE_R1 if purpose == PURPOSE_PRE_R1_MANIFEST else SUBJECT_LEGACY
    if m.get("backup_purpose") != purpose or m.get("subject_kind") != expected_subject:
        errors.append("V02_MANIFEST_PURPOSE_SUBJECT_MAPPING_INVALID")
    if m.get("archive_fact_id") != m.get("backup_fact_id") or not is_uuid4(m.get("backup_fact_id")):
        errors.append("V02_MANIFEST_ARCHIVE_FACT_MUST_EQUAL_BACKUP_FACT_UUIDV4")
    for key in ("owner_actor_binding_digest", "owner_source_binding_digest", "owner_trust_registry_sha256", "owner_source_key_id", "subject_original_sha256", "logical_payload_sha256", "stored_payload_sha256", "creation_receipt_sha256", "audit_entry_sha256"):
        if not is_hex64(m.get(key)):
            errors.append("V02_MANIFEST_DIGEST_PIN_INVALID:" + key)
    source_entries = [e for e in fx["registry"].get("entries", []) if e.get("anchor_id") == m.get("owner_source_anchor_id") and e.get("anchor_kind") == "BACKUP_SOURCE"]
    if len(source_entries) != 1 or m.get("owner_source_binding_digest") != source_entries[0].get("anchor_binding_digest"):
        errors.append("V02_MANIFEST_OWNER_SOURCE_BINDING_MISMATCH")
    if m.get("owner_trust_registry_id") != fx["registry"].get("registry_id") or m.get("owner_actor_binding_digest") != fx["registry"]["entries"][0].get("owner_actor_binding_digest"):
        errors.append("V02_MANIFEST_OWNER_OR_REGISTRY_ID_MISMATCH")
    if m.get("owner_trust_registry_byte_length") != len(fx["registry_raw"]) or m.get("owner_trust_registry_sha256") != sha256_hex(fx["registry_raw"]):
        errors.append("V02_MANIFEST_REGISTRY_RAW_PIN_MISMATCH")
    if m.get("owner_source_key_id") != fx["ids"]["owner_source_key_id"]:
        errors.append("V02_MANIFEST_OWNER_SOURCE_KEY_ID_MISMATCH")
    if m.get("manifest_signature_b64url") in {"", None} or not test_verify(TEST_ONLY_SOURCE_KEY, "adbflow.owner_trusted_backup.manifest.v1", canonical_v1_bytes({k: v for k, v in m.items() if k != "manifest_signature_b64url"}), m.get("manifest_signature_b64url")):
        errors.append("V02_MANIFEST_SIGNATURE_CORE_INVALID")
    if canonical_v1_bytes(m) != fx["manifest_raw"]:
        errors.append("V02_MANIFEST_RAW_NOT_CANONICAL_OR_MISMATCH")
    for key in ("manifest_generated_at", "source_snapshot_at"):
        try:
            utc_micro(m.get(key))
        except Exception:
            errors.append("V02_MANIFEST_TIME_NOT_CANONICAL_UTC_MICROSECOND:" + key)
    for key, role in (("bundle_ref_token", "stored-payload"), ("creation_receipt_ref_token", "creation-receipt")):
        if not _valid_role(m.get(key), m.get("backup_fact_id", ""), role):
            errors.append("V02_ROLE_TOKEN_INVALID:" + key)
    if m.get("storage_protection_profile") not in {PROFILE_P0, PROFILE_P1}:
        errors.append("V02_STORAGE_PROFILE_INVALID")
    if profile == PROFILE_P0:
        if any(m.get(k) is not None for k in ("wrapping_profile_id", "wrapping_profile_version", "wrapping_algorithm", "owner_wrap_key_id")):
            errors.append("V02_P0_WRAPPING_FIELDS_MUST_BE_NULL")
    else:
        if any(not isinstance(m.get(k), str) or not m.get(k) for k in ("wrapping_profile_id", "wrapping_profile_version", "wrapping_algorithm", "owner_wrap_key_id")):
            errors.append("V02_P1_WRAPPING_FIELDS_MUST_BE_NONNULL")
        if not is_hex64(m.get("owner_wrap_key_id")):
            errors.append("V02_P1_OWNER_WRAP_KEY_ID_INVALID")
    if purpose == PURPOSE_PRE_R1_MANIFEST:
        if m.get("key_byte_length") != 32 or m.get("key_sha256") != m.get("subject_original_sha256") or m.get("display_domain_version") != "OWNER_TRUSTED_BACKUP_DISPLAY_V1" or m.get("display_formula_version") != "OWNER_TRUSTED_BACKUP_DISPLAY_V1":
            errors.append("V02_PRE_R1_SUBJECT_CONSTANTS_INVALID")
        if m.get("expected_existing_keyed_alias") != "device-TESTALIAS262" or m.get("expected_existing_keyed_masked_serial") != "[REDACTED_HMAC_0123456789abcdef]":
            errors.append("V02_PRE_R1_DISPLAY_VECTOR_INVALID")
    elif set(m) & MANIFEST_PRE_R1_FIELDS:
        errors.append("V02_LEGACY_BRANCH_CONTAINS_PRE_R1_FIELDS")
    return sorted(set(errors))


def validate_payload_receipt_audit(fx: dict[str, Any]) -> list[str]:
    payload, receipt, audit = fx["logical_payload"], fx["receipt"], fx["audit_entry"]
    purpose, profile = fx["purpose"], fx["profile"]
    errors: list[str] = []
    allowed_payload = set(PAYLOAD_COMMON_FIELDS) | (PAYLOAD_PRE_R1_FIELDS if purpose == PURPOSE_PRE_R1_MANIFEST else PAYLOAD_LEGACY_FIELDS)
    if set(payload) != allowed_payload:
        errors.append("V02_PAYLOAD_CLOSED_ONE_OF_INVALID")
    if canonical_v1_bytes(payload) != fx["logical_raw"]:
        errors.append("V02_PAYLOAD_RAW_NOT_CANONICAL")
    if purpose == PURPOSE_PRE_R1_MANIFEST:
        decoded = b64url_decode(payload.get("key_material_b64url"))
        if payload.get("key_byte_length") != 32 or decoded is None or len(decoded) != 32 or payload.get("key_sha256") != sha256_hex(decoded or b"") or payload.get("subject_original_sha256") != sha256_hex(decoded or b""):
            errors.append("V02_PRE_R1_PAYLOAD_KEY_LEN_SHA_OR_BASE64URL_INVALID")
        if "legacy_raw_b64url" in payload:
            errors.append("V02_PRE_R1_PAYLOAD_CONTAINS_LEGACY_RAW")
    else:
        decoded = b64url_decode(payload.get("legacy_raw_b64url"))
        if decoded != fx["legacy_raw"] or payload.get("subject_original_sha256") != sha256_hex(decoded or b"") or payload.get("subject_original_byte_length") != len(decoded or b""):
            errors.append("V02_LEGACY_PAYLOAD_RAW_PINS_INVALID")
        if "key_material_b64url" in payload:
            errors.append("V02_LEGACY_PAYLOAD_CONTAINS_KEY_MATERIAL")
    if profile == PROFILE_P0 and fx["stored_raw"] != fx["logical_raw"]:
        errors.append("V02_P0_STORED_MUST_EQUAL_LOGICAL")
    if profile == PROFILE_P1 and not fx["stored_raw"].startswith(b"TEST_ONLY_CNG_WRAPPER_PARITY_ONLY\x00"):
        errors.append("V02_P1_TEST_ONLY_WRAPPER_MARKER_MISSING")
    if set(receipt) != RECEIPT_FIELDS:
        errors.append("V02_RECEIPT_CLOSED_SCHEMA_INVALID")
    if receipt.get("record_type") != "owner_trusted_backup_creation_receipt" or receipt.get("never_public") is not True:
        errors.append("V02_RECEIPT_TYPE_OR_NEVER_PUBLIC_INVALID")
    if receipt.get("archive_fact_id") != receipt.get("backup_fact_id") or receipt.get("backup_fact_id") != fx["manifest"].get("backup_fact_id"):
        errors.append("V02_RECEIPT_FACT_ID_MISMATCH")
    if receipt.get("owner_source_signature_b64url") in {"", None} or not test_verify(TEST_ONLY_SOURCE_KEY, "adbflow.owner_trusted_backup.receipt.v1", canonical_v1_bytes({k: v for k, v in receipt.items() if k != "owner_source_signature_b64url"}), receipt.get("owner_source_signature_b64url")):
        errors.append("V02_RECEIPT_SIGNATURE_CORE_INVALID")
    if canonical_v1_bytes(receipt) != fx["receipt_raw"]:
        errors.append("V02_RECEIPT_RAW_NOT_CANONICAL_OR_MISMATCH")
    if receipt.get("storage_protection_profile") != profile or receipt.get("owner_source_binding_digest") != fx["manifest"].get("owner_source_binding_digest") or receipt.get("owner_source_anchor_id") != fx["manifest"].get("owner_source_anchor_id"):
        errors.append("V02_RECEIPT_SOURCE_PROFILE_MISMATCH")
    if receipt.get("logical_payload_sha256") != sha256_hex(fx["logical_raw"]) or receipt.get("stored_payload_sha256") != sha256_hex(fx["stored_raw"]) or receipt.get("logical_payload_byte_length") != len(fx["logical_raw"]) or receipt.get("stored_payload_byte_length") != len(fx["stored_raw"]):
        errors.append("V02_RECEIPT_PAYLOAD_PIN_MISMATCH")
    try:
        snap, written, created, generated, prepared, now = map(utc_micro, (receipt.get("source_snapshot_at"), receipt.get("payload_write_completed_at"), receipt.get("created_at"), fx["manifest"].get("manifest_generated_at"), fx["journal_prepared_at"], fx["now"]))
        if not (snap <= written <= created <= generated < prepared <= now):
            errors.append("V02_ZERO_SKEW_SOURCE_CUTOFF_ORDERING_VIOLATION")
    except Exception:
        errors.append("V02_TIME_ORDER_CANONICAL_UTC_MICROSECOND_INVALID")
    dur = receipt.get("durability_observation")
    if type(dur) is not dict or set(dur) != DURABILITY_FIELDS:
        errors.append("V02_DURABILITY_OBSERVATION_CLOSED_SCHEMA_INVALID")
    else:
        if dur.get("payload_write_completed") is not True or dur.get("reopen_identity_match") is not True:
            errors.append("V02_DURABILITY_REQUIRED_TRUE_OBSERVATIONS_INVALID")
        if dur.get("reopen_read_byte_length") != len(fx["stored_raw"]) or dur.get("reopen_read_sha256") != sha256_hex(fx["stored_raw"]) or dur.get("medium_profile") != profile:
            errors.append("V02_DURABILITY_REOPEN_PINS_OR_PROFILE_MISMATCH")
        if type(dur.get("payload_file_fsync_observed")) is not bool or type(dur.get("directory_metadata_flush_observed")) is not bool:
            errors.append("V02_DURABILITY_BOOLEAN_OBSERVATIONS_INVALID")
    if set(audit) != AUDIT_ENTRY_FIELDS:
        errors.append("V02_AUDIT_ENTRY_CLOSED_SCHEMA_INVALID")
    if audit.get("record_type") != "owner_trusted_backup_custody_audit_entry" or audit.get("receipt_byte_length") != len(fx["receipt_raw"]) or audit.get("receipt_sha256") != sha256_hex(fx["receipt_raw"]):
        errors.append("V02_AUDIT_ENTRY_RECEIPT_PIN_MISMATCH")
    if audit.get("ceremony_id") != receipt.get("ceremony_id") or audit.get("ceremony_nonce") != receipt.get("ceremony_nonce") or audit.get("ceremony_sequence") != receipt.get("ceremony_sequence"):
        errors.append("V02_AUDIT_ENTRY_CEREMONY_PIN_MISMATCH")
    if canonical_v1_bytes(audit) != fx["audit_raw"] or fx["manifest"].get("audit_entry_sha256") != sha256_hex(fx["audit_raw"]) or fx["manifest"].get("audit_entry_byte_length") != len(fx["audit_raw"]):
        errors.append("V02_AUDIT_ENTRY_RAW_OR_MANIFEST_PIN_MISMATCH")
    if fx["manifest"].get("creation_receipt_sha256") != sha256_hex(fx["receipt_raw"]) or fx["manifest"].get("creation_receipt_byte_length") != len(fx["receipt_raw"]):
        errors.append("V02_MANIFEST_RECEIPT_PIN_MISMATCH")
    return sorted(set(errors))


def validate_pin_v02(fx: dict[str, Any]) -> list[str]:
    pin = fx["pin_core"]
    errors: list[str] = []
    if set(pin) != PIN_CORE_FIELDS:
        errors.append("V02_PIN_CORE_CLOSED_SCHEMA_INVALID")
        return sorted(set(errors))
    if canonical_v1_bytes(pin) != fx["pin_raw"] or fx["pin_sha256"] != sha256_hex(fx["pin_raw"]):
        errors.append("V02_PIN_SHA_EXTERNAL_OR_CANONICAL_CORE_MISMATCH")
    if pin.get("schema_version") != "owner_trusted_backup_compiled_pin.v1" or pin.get("contract_id") != R3_CONTRACT_ID:
        errors.append("V02_PIN_VERSION_OR_CONTRACT_INVALID")
    if pin.get("owner_trust_registry_id") != fx["ids"]["registry_id"] or pin.get("owner_trust_registry_byte_length") != len(fx["registry_raw"]) or pin.get("owner_trust_registry_sha256") != sha256_hex(fx["registry_raw"]):
        errors.append("V02_PIN_REGISTRY_PIN_MISMATCH")
    if pin.get("fixed_config_root_id") != "WINDOWS_LOCALAPPDATA_ADBFLOW_TRUST_CONFIG_V1" or pin.get("fixed_config_root_relative_components") != ["AdbFlow", "trust-config"] or pin.get("relative_path") != "trust-anchors.registry.json":
        errors.append("V02_PIN_FIXED_CONFIG_ROOT_OR_RELATIVE_PATH_INVALID")
    if pin.get("allowed_purposes") != [PURPOSE_PRE_R1_PIN, PURPOSE_LEGACY]:
        errors.append("V02_PIN_ALLOWED_PURPOSES_NOT_EXACT_ORDERED_FULL_SET")
    wrap_keys = ("wrapping_profile_id", "wrapping_profile_version", "wrapping_algorithm", "owner_wrap_key_id")
    if pin.get("storage_protection_profile") == PROFILE_P0:
        if any(pin.get(k) is not None for k in wrap_keys):
            errors.append("V02_PIN_P0_WRAPPING_FIELDS_MUST_BE_NULL")
    elif pin.get("storage_protection_profile") == PROFILE_P1:
        if any(not isinstance(pin.get(k), str) or not pin.get(k) for k in wrap_keys) or not is_hex64(pin.get("owner_wrap_key_id")):
            errors.append("V02_PIN_P1_WRAPPING_FIELDS_MUST_BE_NONNULL_WITH_64HEX_KEY_ID")
    else:
        errors.append("V02_PIN_STORAGE_PROFILE_INVALID")
    if pin.get("allowed_source_anchors") != sorted(pin.get("allowed_source_anchors", []), key=lambda x: x.get("anchor_id", "")) or len(pin.get("allowed_source_anchors", [])) < 1:
        errors.append("V02_PIN_ALLOWED_SOURCE_ANCHORS_NOT_SORTED_OR_EMPTY")
    registry_active_sources = [e for e in fx["registry"]["entries"] if e.get("status") == "ACTIVE" and e.get("anchor_kind") == "BACKUP_SOURCE"]
    expected_anchors = sorted(({"anchor_id": e["anchor_id"], "anchor_binding_digest": e["anchor_binding_digest"], "owner_source_key_id": e["owner_source_key_id"]} for e in registry_active_sources), key=lambda x: x["anchor_id"])
    if pin.get("allowed_source_anchors") != expected_anchors:
        errors.append("V02_PIN_ALLOWED_SOURCE_ANCHORS_DISAGREE_WITH_REGISTRY_ACTIVE_BACKUP_SOURCE")
    expected_build = build_code_identity(fx["build_files"])
    if pin.get("build_code_identity") != expected_build:
        errors.append("V02_PIN_BUILD_CODE_IDENTITY_FORMULA_MISMATCH")
    if pin.get("owner_backup_source_root_binding_digest") != source_root_binding_digest(pin, "TEST_ONLY_LOCALAPPDATA_PROTECTED_BACKUP_DIR"):
        errors.append("V02_PIN_SOURCE_ROOT_BINDING_DIGEST_MISMATCH")
    if pin.get("deployment_binding_digest") != deployment_binding_digest(pin):
        errors.append("V02_PIN_DEPLOYMENT_BINDING_DIGEST_MISMATCH")
    if pin.get("owner_backup_source_root_id") != "26200000-0000-4000-8000-000000000501":
        errors.append("V02_PIN_SOURCE_ROOT_ID_CHANGED")
    return sorted(set(errors))


WRITER_REQUEST_FIELDS = {"schema_version", "contract_id", "request_id", "action", "backup_purpose", "backup_fact_id", "confirmation"}
WRITER_ACTIONS = {"CREATE_OWNER_TRUSTED_BACKUP", "VERIFY_DURABLE_OWNER_TRUSTED_BACKUP"}
WRITER_CONFIRMATIONS = {
    "CREATE_OWNER_TRUSTED_BACKUP": "CONFIRM_OWNER_TRUSTED_BACKUP_CREATE",
    "VERIFY_DURABLE_OWNER_TRUSTED_BACKUP": "CONFIRM_OWNER_TRUSTED_BACKUP_VERIFY",
}
WRITER_RESULT_FIELDS = {
    "schema_version", "contract_id", "request_id", "action", "result_state", "reason_code",
    "exit_code", "write_dispatched", "observed_transition", "backup_fact_id",
    "manifest_byte_length", "manifest_sha256", "creation_receipt_byte_length",
    "creation_receipt_sha256", "logical_payload_byte_length", "logical_payload_sha256",
    "stored_payload_byte_length", "stored_payload_sha256", "storage_protection_profile",
    "durability_observation_verified", "created_new", "verified_existing", "never_public",
}
UPGRADE_REQUEST_FIELDS = {"schema_version", "contract_id", "request_id", "action", "confirmation", "journal_id", "journal_revision_ref", "journal_pin_sha256"}
UPGRADE_ACTIONS = {"PRE_R1_UPGRADE", "RECOVER_PRE_R1_UPGRADE", "ROLLBACK_PRE_R1_UPGRADE"}
UPGRADE_CONFIRMATIONS = {
    "PRE_R1_UPGRADE": "CONFIRM_PRE_R1_KEY_UPGRADE",
    "RECOVER_PRE_R1_UPGRADE": "CONFIRM_RECOVER_PRE_R1_KEY_UPGRADE",
    "ROLLBACK_PRE_R1_UPGRADE": "CONFIRM_ROLLBACK_PRE_R1_KEY_UPGRADE",
}
UPGRADE_RESULT_FIELDS = {
    "schema_version", "contract_id", "request_id", "action", "result_state", "reason_code",
    "exit_code", "journal_id", "journal_revision_ref", "phase", "verified", "verified_scope",
    "write_dispatched", "observed_transition", "key_material_changed", "verifier_published",
    "consumption_event_id", "backup_fact_id", "backup_manifest_byte_length", "backup_manifest_sha256",
    "proof_id", "proof_raw_byte_length", "proof_raw_sha256", "recovery_required",
    "idempotent_replay", "never_public",
}
RESULT_STATES = {"NOT_RUN", "FAIL", "COMPLETED", "ROLLED_BACK", "IDEMPOTENT_TERMINAL"}
REASON_MAP = {
    "OK": (0, "COMPLETED", True), "ROLLBACK_OK": (0, "ROLLED_BACK", None),
    "IDEMPOTENT_OK": (0, "IDEMPOTENT_TERMINAL", "by_terminal"),
    "INVALID_REQUEST": (40, "NOT_RUN", None), "MODE_NOT_ALLOWED": (30, "FAIL", None),
    "BACKUP_SOURCE_NOT_FOUND": (30, "FAIL", None), "BACKUP_SOURCE_AMBIGUOUS": (30, "FAIL", None),
    "BACKUP_VERIFICATION_FAILED": (30, "FAIL", None), "OWNER_TRUST_CONFIGURATION_INVALID": (30, "FAIL", None),
    "STATE_INTEGRITY_FAILURE": (30, "FAIL", None), "CONSUMPTION_CONFLICT": (30, "FAIL", None),
    "ROLLBACK_NOT_ALLOWED": (30, "FAIL", None), "RECOVERY_REQUIRED": (30, "FAIL", None),
    "INTERNAL_ERROR": (30, "FAIL", None),
}
FORBIDDEN_CALLER_TOKENS = {
    "raw_k", "raw_key", "key_material", "backup_raw", "backup_path", "user_path", "actor",
    "actor_kind", "task", "anchor_id", "registry", "registry_raw", "expected_digest",
    "expected_sha256", "callback", "policy", "authority", "authority_flags", "config_root",
    "state_root", "env", "path", "now", "proof_signature",
}


def _request_closed_errors(request: object, allowed: set[str]) -> list[str]:
    if type(request) is not dict:
        return ["REQUEST_NOT_CLOSED_OBJECT"]
    errors = []
    for k in sorted(set(request) - allowed):
        errors.append(("CALLER_FORBIDDEN_FIELD:" + k) if k in FORBIDDEN_CALLER_TOKENS else ("REQUEST_FIELD_NOT_IN_CLOSED_SCHEMA:" + k))
    return errors


def validate_writer_request_v02(req: object) -> list[str]:
    if type(req) is not dict:
        return ["V02_WRITER_REQUEST_NOT_OBJECT"]
    errors = _request_closed_errors(req, WRITER_REQUEST_FIELDS)
    if req.get("schema_version") != "owner_trusted_backup_writer_request.v1" or req.get("contract_id") != R3_CONTRACT_ID:
        errors.append("V02_WRITER_REQUEST_TYPE_VERSION_INVALID")
    if not is_uuid4(req.get("request_id")):
        errors.append("V02_WRITER_REQUEST_ID_UUIDV4_REQUIRED")
    action = req.get("action")
    if action not in WRITER_ACTIONS:
        errors.append("V02_WRITER_ACTION_INVALID")
    elif req.get("confirmation") != WRITER_CONFIRMATIONS[action]:
        errors.append("V02_WRITER_EXACT_CONFIRMATION_REQUIRED")
    if action == "CREATE_OWNER_TRUSTED_BACKUP":
        if req.get("backup_fact_id") is not None or req.get("backup_purpose") not in {SUBJECT_PRE_R1, SUBJECT_LEGACY}:
            errors.append("V02_WRITER_CREATE_FACT_NULL_AND_SUBJECT_PURPOSE_REQUIRED")
    elif action == "VERIFY_DURABLE_OWNER_TRUSTED_BACKUP":
        if not is_uuid4(req.get("backup_fact_id")) or req.get("backup_purpose") not in {SUBJECT_PRE_R1, SUBJECT_LEGACY}:
            errors.append("V02_WRITER_VERIFY_FACT_AND_SUBJECT_PURPOSE_REQUIRED")
    return sorted(set(errors))


def validate_upgrade_request_v02(req: object) -> list[str]:
    if type(req) is not dict:
        return ["V02_UPGRADE_REQUEST_NOT_OBJECT"]
    errors = _request_closed_errors(req, UPGRADE_REQUEST_FIELDS)
    if req.get("schema_version") != "pre_r1_key_upgrade_request.v1" or req.get("contract_id") != R3_CONTRACT_ID:
        errors.append("V02_UPGRADE_REQUEST_TYPE_VERSION_INVALID")
    if not is_uuid4(req.get("request_id")):
        errors.append("V02_UPGRADE_REQUEST_ID_UUIDV4_REQUIRED")
    action = req.get("action")
    if action not in UPGRADE_ACTIONS:
        errors.append("V02_UPGRADE_ACTION_INVALID")
    elif req.get("confirmation") != UPGRADE_CONFIRMATIONS[action]:
        errors.append("V02_UPGRADE_EXACT_CONFIRMATION_REQUIRED")
    selectors = (req.get("journal_id"), req.get("journal_revision_ref"), req.get("journal_pin_sha256"))
    if action == "PRE_R1_UPGRADE":
        if any(x is not None for x in selectors):
            errors.append("V02_FRESH_PRE_R1_SELECTORS_MUST_BE_NULL")
    elif action in {"RECOVER_PRE_R1_UPGRADE", "ROLLBACK_PRE_R1_UPGRADE"}:
        if not is_uuid4(selectors[0]) or type(selectors[1]) is not str or not selectors[1] or not is_hex64(selectors[2]):
            errors.append("V02_RECOVER_ROLLBACK_EXPLICIT_SELECTORS_REQUIRED")
    return sorted(set(errors))


def validate_result_v02(result: object, kind: str) -> list[str]:
    fields = WRITER_RESULT_FIELDS if kind == "writer" else UPGRADE_RESULT_FIELDS
    schema_ver = "owner_trusted_backup_writer_result.v1" if kind == "writer" else "pre_r1_key_upgrade_result.v1"
    if type(result) is not dict or set(result) != fields or result.get("schema_version") != schema_ver or result.get("contract_id") != R3_CONTRACT_ID:
        return ["V02_PROTECTED_RESULT_CLOSED_SCHEMA_INVALID:" + kind]
    errors: list[str] = []
    reason = result.get("reason_code")
    if reason not in REASON_MAP:
        errors.append("V02_RESULT_REASON_ENUM_INVALID")
    else:
        exit_code, state, verified = REASON_MAP[reason]
        if result.get("exit_code") != exit_code or result.get("result_state") != state:
            errors.append("V02_RESULT_REASON_EXIT_STATE_MAPPING_MISMATCH")
        if result.get("result_state") not in RESULT_STATES:
            errors.append("V02_RESULT_STATE_ENUM_INVALID")
        if kind == "upgrade" and verified != "by_terminal" and result.get("verified") != verified:
            errors.append("V02_RESULT_VERIFIED_MAPPING_MISMATCH")
    if result.get("never_public") is not True or result.get("key_material_changed") not in (None, False):
        errors.append("V02_RESULT_NEVER_PUBLIC_OR_KEY_MATERIAL_MUTATION_INVALID")
    if kind == "writer" and result.get("result_state") == "COMPLETED":
        if reason == "OK" and result.get("action") == "CREATE_OWNER_TRUSTED_BACKUP" and (result.get("write_dispatched") is not True or result.get("created_new") is not True):
            errors.append("V02_WRITER_CREATE_SUCCESS_FLAGS_INVALID")
        if reason == "OK" and result.get("action") == "VERIFY_DURABLE_OWNER_TRUSTED_BACKUP" and (result.get("write_dispatched") is not False or result.get("verified_existing") is not True):
            errors.append("V02_WRITER_VERIFY_READ_ONLY_FLAGS_INVALID")
    if kind == "upgrade":
        if result.get("key_material_changed") is not False:
            errors.append("V02_PRE_R1_MUST_NOT_CHANGE_KEY_MATERIAL")
        if reason == "ROLLBACK_OK" and (result.get("verified") is not None or result.get("verified_scope") != "NONE" or result.get("verifier_published") is not False):
            errors.append("V02_PRE_R1_ROLLBACK_RESULT_FLAGS_INVALID")
        if reason == "OK" and (result.get("verified") is not True or result.get("verified_scope") != "KEY_VERIFIER" or result.get("verifier_published") is not True):
            errors.append("V02_PRE_R1_COMPLETED_RESULT_FLAGS_INVALID")
        if "installation_binding_digest" in result:
            errors.append("V02_RESULT_INSTALLATION_BINDING_FORBIDDEN")
    return sorted(set(errors))


PROOF_FIELDS_V02 = {
    "record_type", "schema_version", "contract_id", "proof_id", "proof_kind", "issuer_kind",
    "issuer_binding_digest", "actor_binding_digest", "state_root_binding_digest",
    "authorization_source", "qa_harness_ref", "authorization_evidence_ref_token",
    "authorization_evidence_record_sha256", "authorization_evidence_byte_length",
    "authorization_decision_token_sha256", "key_byte_length", "key_sha256",
    "canonical_device_key_internal", "expected_device_ref", "expected_existing_keyed_alias",
    "expected_existing_keyed_masked_serial", "display_domain_version", "display_formula_version",
    "backup_fact_id", "backup_purpose", "backup_manifest_format", "backup_manifest_ref_token",
    "backup_manifest_byte_length", "backup_manifest_sha256", "creation_receipt_ref_token",
    "creation_receipt_byte_length", "creation_receipt_sha256", "logical_payload_byte_length",
    "logical_payload_sha256", "stored_payload_byte_length", "stored_payload_sha256",
    "owner_source_anchor_id", "owner_source_binding_digest", "owner_source_key_id",
    "owner_trust_registry_id", "owner_trust_registry_byte_length", "owner_trust_registry_sha256",
    "issuer_anchor_id", "issuer_anchor_binding_digest", "compiled_pin_sha256",
    "deployment_binding_digest", "ceremony_id", "ceremony_nonce", "ceremony_sequence",
    "source_snapshot_at", "source_cutoff_policy_version", "verified_at", "not_after",
    "trusted_source_policy_id", "trusted_source_policy_version", "verification_result",
    "verification_tool_id", "verification_tool_version", "single_use", "never_public",
}
PROOF_SIGNATURE_FORBIDDEN = {"proof_signature", "issuer_signature_b64url"}


def make_synthetic_auth_and_proof(fx: dict[str, Any]) -> dict[str, Any]:
    auth = {
        "record_type": "local_operator_authorization_evidence", "schema_version": R3_SCHEMA_VERSION,
        "contract_id": R3_CONTRACT_ID, "authorization_record_id": "26200000-0000-4000-8000-000000000601",
        "operation_scope": "R1_KEY_COMMITMENT_UPGRADE", "actor_kind": "STATE_ROOT_OWNER",
        "actor_binding_digest": fx["ids"]["owner_actor_binding_digest"],
        "state_root_binding_digest": sha256_hex(b"ITEM262_TEST_ONLY_STATE_ROOT"),
        "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None,
        "explicit_local_selection": True, "single_transaction": True,
        "authorization_decision_token_sha256": sha256_hex(b"ITEM262_TEST_ONLY_OWNER_DECISION_RECORD_NONCE"),
        "issued_at": "2026-12-30T08:30:00.000000Z", "never_public": True,
        "actor_trust_anchor_id": fx["ids"]["owner_issuer_anchor_id"],
        "trust_anchor_registry_id": fx["ids"]["registry_id"],
        "trust_anchor_registry_byte_length": len(fx["registry_raw"]),
        "trust_anchor_registry_sha256": fx["registry_sha256"],
    }
    auth_raw = canonical_v1_bytes(auth)
    proof = {k: None for k in PROOF_FIELDS_V02}
    proof.update({
        "record_type": "pre_r1_key_upgrade_proof", "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "proof_id": "26200000-0000-4000-8000-000000000602", "proof_kind": "TRUSTED_BACKUP_SOURCE",
        "issuer_kind": "STATE_ROOT_OWNER", "issuer_binding_digest": fx["registry"]["entries"][0]["anchor_binding_digest"],
        "actor_binding_digest": fx["ids"]["owner_actor_binding_digest"],
        "state_root_binding_digest": auth["state_root_binding_digest"],
        "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None,
        "authorization_evidence_ref_token": "approvals/owner-pre-r1-authorization/" + auth["authorization_record_id"] + ".json",
        "authorization_evidence_record_sha256": sha256_hex(auth_raw), "authorization_evidence_byte_length": len(auth_raw),
        "authorization_decision_token_sha256": auth["authorization_decision_token_sha256"],
        "key_byte_length": 32, "key_sha256": sha256_hex(fx["k_raw"]), "canonical_device_key_internal": fx["manifest"]["canonical_device_key_internal"],
        "expected_device_ref": fx["manifest"]["expected_device_ref"], "expected_existing_keyed_alias": fx["manifest"]["expected_existing_keyed_alias"],
        "expected_existing_keyed_masked_serial": fx["manifest"]["expected_existing_keyed_masked_serial"],
        "display_domain_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1", "display_formula_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1",
        "backup_fact_id": fx["ids"]["backup_fact_id"], "backup_purpose": SUBJECT_PRE_R1,
        "backup_manifest_format": "OWNER_TRUSTED_BACKUP_MANIFEST_V1", "backup_manifest_ref_token": _role(fx["ids"]["backup_fact_id"], "manifest"),
        "backup_manifest_byte_length": len(fx["manifest_raw"]), "backup_manifest_sha256": sha256_hex(fx["manifest_raw"]),
        "creation_receipt_ref_token": _role(fx["ids"]["backup_fact_id"], "creation-receipt"),
        "creation_receipt_byte_length": len(fx["receipt_raw"]), "creation_receipt_sha256": sha256_hex(fx["receipt_raw"]),
        "logical_payload_byte_length": len(fx["logical_raw"]), "logical_payload_sha256": sha256_hex(fx["logical_raw"]),
        "stored_payload_byte_length": len(fx["stored_raw"]), "stored_payload_sha256": sha256_hex(fx["stored_raw"]),
        "owner_source_anchor_id": fx["ids"]["owner_source_anchor_id"], "owner_source_binding_digest": fx["manifest"]["owner_source_binding_digest"],
        "owner_source_key_id": fx["ids"]["owner_source_key_id"], "owner_trust_registry_id": fx["ids"]["registry_id"],
        "owner_trust_registry_byte_length": len(fx["registry_raw"]), "owner_trust_registry_sha256": fx["registry_sha256"],
        "issuer_anchor_id": fx["ids"]["owner_issuer_anchor_id"], "issuer_anchor_binding_digest": fx["registry"]["entries"][0]["anchor_binding_digest"],
        "compiled_pin_sha256": fx["pin_sha256"], "deployment_binding_digest": fx["pin_core"]["deployment_binding_digest"],
        "ceremony_id": fx["manifest"]["ceremony_id"], "ceremony_nonce": fx["manifest"]["ceremony_nonce"], "ceremony_sequence": fx["manifest"]["ceremony_sequence"],
        "source_snapshot_at": fx["manifest"]["source_snapshot_at"], "source_cutoff_policy_version": fx["manifest"]["source_cutoff_policy_version"],
        "verified_at": "2026-12-30T08:30:00.000000Z", "not_after": "2026-12-30T10:00:00.000000Z",
        "trusted_source_policy_id": "OWNER_TRUSTED_BACKUP_PRE_R1_V1", "trusted_source_policy_version": R3_TOOL_VERSION,
        "verification_result": "VERIFIED_OWNER_TRUSTED_BACKUP_MATCH", "verification_tool_id": "adbflow.protected.owner_trusted_backup_verify", "verification_tool_version": R3_TOOL_VERSION,
        "single_use": True, "never_public": True,
    })
    return {"auth": auth, "auth_raw": auth_raw, "proof": proof, "proof_raw": canonical_v1_bytes(proof)}


def validate_proof_v02(fx: dict[str, Any], synth: dict[str, Any], *, now: str = T_NOW) -> list[str]:
    proof, auth = synth["proof"], synth["auth"]
    errors: list[str] = []
    if set(proof) != PROOF_FIELDS_V02 or any(k in proof for k in PROOF_SIGNATURE_FORBIDDEN):
        errors.append("V02_PROOF_CLOSED_SCHEMA_OR_OPTIONAL_SIGNATURE_FIELD_INVALID")
    if proof.get("proof_kind") != "TRUSTED_BACKUP_SOURCE" or proof.get("issuer_kind") != "STATE_ROOT_OWNER" or proof.get("authorization_source") != "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP" or proof.get("qa_harness_ref") is not None:
        errors.append("V02_PROOF_SOURCE_OR_OWNER_CONTEXT_INVALID")
    expected = {
        "record_type": "pre_r1_key_upgrade_proof", "schema_version": R3_SCHEMA_VERSION, "contract_id": R3_CONTRACT_ID,
        "issuer_kind": "STATE_ROOT_OWNER", "actor_binding_digest": fx["ids"]["owner_actor_binding_digest"],
        "state_root_binding_digest": auth.get("state_root_binding_digest"),
        "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None,
        "authorization_evidence_ref_token": "approvals/owner-pre-r1-authorization/" + str(auth.get("authorization_record_id")) + ".json",
        "authorization_evidence_record_sha256": sha256_hex(synth["auth_raw"]),
        "authorization_evidence_byte_length": len(synth["auth_raw"]),
        "authorization_decision_token_sha256": auth["authorization_decision_token_sha256"],
        "key_byte_length": 32, "key_sha256": sha256_hex(fx["k_raw"]),
        "canonical_device_key_internal": fx["manifest"].get("canonical_device_key_internal"),
        "expected_device_ref": fx["manifest"].get("expected_device_ref"),
        "expected_existing_keyed_alias": fx["manifest"].get("expected_existing_keyed_alias"),
        "expected_existing_keyed_masked_serial": fx["manifest"].get("expected_existing_keyed_masked_serial"),
        "display_domain_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1", "display_formula_version": "OWNER_TRUSTED_BACKUP_DISPLAY_V1",
        "backup_fact_id": fx["ids"]["backup_fact_id"], "backup_purpose": SUBJECT_PRE_R1,
        "backup_manifest_format": "OWNER_TRUSTED_BACKUP_MANIFEST_V1",
        "backup_manifest_ref_token": _role(fx["ids"]["backup_fact_id"], "manifest"),
        "backup_manifest_byte_length": len(fx["manifest_raw"]), "backup_manifest_sha256": sha256_hex(fx["manifest_raw"]),
        "creation_receipt_ref_token": _role(fx["ids"]["backup_fact_id"], "creation-receipt"),
        "creation_receipt_byte_length": len(fx["receipt_raw"]), "creation_receipt_sha256": sha256_hex(fx["receipt_raw"]),
        "logical_payload_byte_length": len(fx["logical_raw"]), "logical_payload_sha256": sha256_hex(fx["logical_raw"]),
        "stored_payload_byte_length": len(fx["stored_raw"]), "stored_payload_sha256": sha256_hex(fx["stored_raw"]),
        "owner_trust_registry_byte_length": len(fx["registry_raw"]), "owner_trust_registry_sha256": fx["registry_sha256"],
        "owner_source_anchor_id": fx["ids"]["owner_source_anchor_id"], "owner_source_binding_digest": fx["manifest"]["owner_source_binding_digest"],
        "issuer_anchor_id": fx["ids"]["owner_issuer_anchor_id"], "issuer_anchor_binding_digest": fx["registry"]["entries"][0]["anchor_binding_digest"],
        "compiled_pin_sha256": fx["pin_sha256"], "deployment_binding_digest": fx["pin_core"]["deployment_binding_digest"],
        "ceremony_id": fx["manifest"]["ceremony_id"], "ceremony_nonce": fx["manifest"]["ceremony_nonce"], "ceremony_sequence": fx["manifest"]["ceremony_sequence"],
        "source_snapshot_at": fx["manifest"]["source_snapshot_at"], "source_cutoff_policy_version": fx["manifest"]["source_cutoff_policy_version"],
        "trusted_source_policy_id": "OWNER_TRUSTED_BACKUP_PRE_R1_V1", "trusted_source_policy_version": R3_TOOL_VERSION,
        "verification_tool_id": "adbflow.protected.owner_trusted_backup_verify", "verification_tool_version": R3_TOOL_VERSION,
        "single_use": True, "never_public": True,
    }
    for key, value in expected.items():
        if proof.get(key) != value:
            errors.append("V02_PROOF_PIN_MISMATCH:" + key)
    if proof.get("authorization_evidence_record_sha256") == proof.get("authorization_decision_token_sha256"):
        errors.append("V02_AUTH_RECORD_SHA_AND_DECISION_TOKEN_MUST_SPLIT")
    if not is_uuid4(proof.get("proof_id")):
        errors.append("V02_PROOF_ID_UUIDV4_REQUIRED")
    if any(k in auth for k in ("authorization_evidence_sha256", "authorization_evidence_record_sha256", "authorization_evidence_byte_length", "authorization_evidence_ref_token")):
        errors.append("V02_AUTH_HASH_SPLIT_OR_OLD_ALIAS_INVALID")
    if proof.get("verification_result") != "VERIFIED_OWNER_TRUSTED_BACKUP_MATCH" or proof.get("verification_tool_id") != "adbflow.protected.owner_trusted_backup_verify" or proof.get("single_use") is not True or proof.get("never_public") is not True:
        errors.append("V02_PROOF_RESULT_OR_TOOL_INVALID")
    try:
        verified_at, not_after = utc_micro(proof["verified_at"]), utc_micro(proof["not_after"])
        if not (verified_at <= utc_micro(now) < not_after):
            errors.append("V02_PROOF_VERIFIED_WINDOW_INVALID")
    except Exception:
        errors.append("V02_PROOF_TIME_INVALID")
    return sorted(set(errors))


AUTH_FIELDS_V02 = {
    "record_type", "schema_version", "contract_id", "authorization_record_id", "operation_scope",
    "actor_kind", "actor_binding_digest", "state_root_binding_digest", "authorization_source",
    "qa_harness_ref", "explicit_local_selection", "single_transaction",
    "authorization_decision_token_sha256", "issued_at", "never_public", "actor_trust_anchor_id",
    "trust_anchor_registry_id", "trust_anchor_registry_byte_length", "trust_anchor_registry_sha256",
}


def validate_authorization_v02(fx: dict[str, Any], auth: object) -> list[str]:
    if type(auth) is not dict:
        return ["V02_AUTHORIZATION_NOT_OBJECT"]
    errors: list[str] = []
    if set(auth) != AUTH_FIELDS_V02:
        errors.append("V02_AUTHORIZATION_CLOSED_SCHEMA_INVALID")
    if "authorization_evidence_sha256" in auth:
        errors.append("V02_AUTHORIZATION_OLD_ALIAS_FORBIDDEN")
    if auth.get("record_type") != "local_operator_authorization_evidence" or auth.get("schema_version") != R3_SCHEMA_VERSION or auth.get("contract_id") != R3_CONTRACT_ID:
        errors.append("V02_AUTHORIZATION_IDENTITY_VERSION_INVALID")
    if not is_uuid4(auth.get("authorization_record_id")):
        errors.append("V02_AUTHORIZATION_RECORD_ID_UUIDV4_REQUIRED")
    if auth.get("operation_scope") != "R1_KEY_COMMITMENT_UPGRADE" or auth.get("actor_kind") != "STATE_ROOT_OWNER" or auth.get("authorization_source") != "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP" or auth.get("qa_harness_ref") is not None:
        errors.append("V02_AUTHORIZATION_OWNER_ONLY_SCOPE_INVALID")
    if auth.get("explicit_local_selection") is not True or auth.get("single_transaction") is not True or auth.get("never_public") is not True:
        errors.append("V02_AUTHORIZATION_FLAGS_INVALID")
    if auth.get("actor_binding_digest") != fx["ids"]["owner_actor_binding_digest"] or auth.get("actor_trust_anchor_id") != fx["ids"]["owner_issuer_anchor_id"]:
        errors.append("V02_AUTHORIZATION_ACTOR_OR_ANCHOR_MISMATCH")
    for key in ("authorization_decision_token_sha256", "actor_binding_digest", "state_root_binding_digest", "trust_anchor_registry_sha256"):
        if not is_hex64(auth.get(key)):
            errors.append("V02_AUTHORIZATION_DIGEST_INVALID:" + key)
    try:
        utc_micro(auth.get("issued_at"))
    except Exception:
        errors.append("V02_AUTHORIZATION_ISSUED_AT_NOT_CANONICAL")
    return sorted(set(errors))


CONSUMPTION_FIELDS_V02 = {
    "record_type", "schema_version", "contract_id", "consumption_event_id", "subject_kind",
    "subject_id", "subject_raw_byte_length", "subject_raw_sha256", "subject_digest_input",
    "journal_id", "operation_kind", "consumed_at", "actor_kind", "actor_binding_digest",
    "state_root_binding_digest", "installation_binding_digest", "qa_harness_ref",
    "authorization_evidence_record_sha256", "authorization_decision_token_sha256",
    "trust_anchor_registry_id", "trust_anchor_registry_byte_length", "trust_anchor_registry_sha256",
    "actor_trust_anchor_id", "owner_source_anchor_id", "authority_epoch_state",
    "authority_epoch_pin", "rollback_releases_consumption", "never_public",
}


def make_consumption_v02(fx: dict[str, Any], proof: dict[str, Any], journal_id: str, *, subject_kind: str = "PRE_R1_KEY_UPGRADE_PROOF") -> dict[str, Any]:
    subject_raw = canonical_v1_bytes(proof)
    return {
        "record_type": "trust_consumption_record", "schema_version": R3_SCHEMA_VERSION,
        "contract_id": R3_CONTRACT_ID, "consumption_event_id": "26200000-0000-4000-8000-000000000701",
        "subject_kind": subject_kind, "subject_id": proof["proof_id"],
        "subject_raw_byte_length": len(subject_raw), "subject_raw_sha256": sha256_hex(subject_raw),
        "subject_digest_input": "EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256" if subject_kind == "PRE_R1_KEY_UPGRADE_PROOF" else "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256",
        "journal_id": journal_id, "operation_kind": "R1_KEY_COMMITMENT_UPGRADE" if subject_kind == "PRE_R1_KEY_UPGRADE_PROOF" else "LEGACY_2_0_MIGRATION",
        "consumed_at": "2026-12-30T08:50:00.000000Z", "actor_kind": "STATE_ROOT_OWNER",
        "actor_binding_digest": fx["ids"]["owner_actor_binding_digest"],
        "state_root_binding_digest": sha256_hex(b"ITEM262_TEST_ONLY_STATE_ROOT"),
        "installation_binding_digest": sha256_hex(b"ITEM262_TEST_ONLY_INSTALLATION_BINDING"),
        "qa_harness_ref": None, "authorization_evidence_record_sha256": proof["authorization_evidence_record_sha256"],
        "authorization_decision_token_sha256": proof["authorization_decision_token_sha256"],
        "trust_anchor_registry_id": fx["ids"]["registry_id"], "trust_anchor_registry_byte_length": len(fx["registry_raw"]),
        "trust_anchor_registry_sha256": fx["registry_sha256"], "actor_trust_anchor_id": fx["ids"]["owner_issuer_anchor_id"],
        "owner_source_anchor_id": fx["ids"]["owner_source_anchor_id"], "authority_epoch_state": "PINNED",
        "authority_epoch_pin": 1, "rollback_releases_consumption": False, "never_public": True,
    }


def validate_consumption_v02(fx: dict[str, Any], record: object) -> list[str]:
    if type(record) is not dict:
        return ["V02_CONSUMPTION_NOT_OBJECT"]
    errors: list[str] = []
    if set(record) != CONSUMPTION_FIELDS_V02:
        errors.append("V02_CONSUMPTION_CLOSED_SCHEMA_INVALID")
    if "authorization_evidence_sha256" in record:
        errors.append("V02_CONSUMPTION_OLD_AUTH_ALIAS_FORBIDDEN")
    if record.get("record_type") != "trust_consumption_record" or record.get("schema_version") != R3_SCHEMA_VERSION or record.get("contract_id") != R3_CONTRACT_ID:
        errors.append("V02_CONSUMPTION_IDENTITY_VERSION_INVALID")
    if not is_uuid4(record.get("consumption_event_id")) or not is_uuid4(record.get("subject_id")) or not is_uuid4(record.get("journal_id")):
        errors.append("V02_CONSUMPTION_UUID4_FIELDS_INVALID")
    combos = {
        ("PRE_R1_KEY_UPGRADE_PROOF", "EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256", "R1_KEY_COMMITMENT_UPGRADE"),
        ("MIGRATION_BACKUP_EVIDENCE", "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256", "LEGACY_2_0_MIGRATION"),
    }
    if (record.get("subject_kind"), record.get("subject_digest_input"), record.get("operation_kind")) not in combos:
        errors.append("V02_CONSUMPTION_SUBJECT_DIGEST_OPERATION_COMBO_INVALID")
    if record.get("actor_kind") != "STATE_ROOT_OWNER" or record.get("qa_harness_ref") is not None or record.get("rollback_releases_consumption") is not False or record.get("never_public") is not True:
        errors.append("V02_CONSUMPTION_OWNER_ONLY_NO_RELEASE_BOUNDARY_INVALID")
    if record.get("actor_binding_digest") != fx["ids"]["owner_actor_binding_digest"] or record.get("trust_anchor_registry_sha256") != fx["registry_sha256"]:
        errors.append("V02_CONSUMPTION_ACTOR_OR_REGISTRY_MISMATCH")
    if record.get("authorization_evidence_record_sha256") == record.get("authorization_decision_token_sha256"):
        errors.append("V02_CONSUMPTION_AUTH_RECORD_AND_TOKEN_MUST_SPLIT")
    return sorted(set(errors))


class TestOnlyConsumptionLedgerV02:
    def __init__(self) -> None:
        self._records: dict[str, dict[str, Any]] = {}

    @staticmethod
    def path(subject_id: str) -> str:
        if not is_uuid4(subject_id):
            raise ValueError("SUBJECT_ID_UUID_REQUIRED")
        return "auth/trust-consumption/" + subject_id + ".json"

    def read(self, subject_id: str) -> dict[str, Any] | None:
        return None if subject_id not in self._records else copy.deepcopy(self._records[subject_id])

    def consume(self, record: object) -> dict[str, Any]:
        if type(record) is not dict or set(record) != CONSUMPTION_FIELDS_V02:
            return {"status": "REJECTED", "reason": "CONSUMPTION_CLOSED_SCHEMA_INVALID", "writes": 0}
        subject_id = str(record.get("subject_id"))
        existing = self._records.get(subject_id)
        if existing is None:
            self._records[subject_id] = copy.deepcopy(record)
            return {"status": "CREATED", "reason": "FIRST_CONSUMPTION", "writes": 1}
        if existing.get("journal_id") != record.get("journal_id"):
            return {"status": "REJECTED", "reason": "CROSS_JOURNAL_REPLAY_REJECTED", "writes": 0}
        for key in ("subject_kind", "subject_id", "subject_raw_sha256", "operation_kind", "actor_binding_digest", "state_root_binding_digest", "authority_epoch_pin"):
            if existing.get(key) != record.get(key):
                return {"status": "REJECTED", "reason": "CONSUMPTION_BINDING_MISMATCH:" + key, "writes": 0}
        if record.get("rollback_releases_consumption") is not False:
            return {"status": "REJECTED", "reason": "ROLLBACK_RELEASE_FORBIDDEN", "writes": 0}
        return {"status": "IDEMPOTENT_REPLAY", "reason": "SAME_JOURNAL_EXACT_REPLAY", "writes": 0}


PRE_R1_PHASES_11 = (
    "PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED",
    "CONSUMPTION_WRITE_PENDING", "CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING",
    "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED", "ROLLBACK_REQUIRED", "ROLLED_BACK",
)
PRE_R1_FORWARD_9 = PRE_R1_PHASES_11[:9]
PRE_R1_ROLLBACK_STEPS_4 = ("NONE", "ROLLBACK_PLAN_PERSISTED", "ROLLBACK_VERIFIER_ABSENT_VERIFIED", "ROLLBACK_FACTS_VERIFIED")
RAW_OUTPUT_ROLES_4 = ("AUTH_KEY", "AUTHORITY_VERIFIER", "UPGRADE_PROOF", "CONSUMPTION_LEDGER")
MIGRATION_PHASES_13 = (
    "PREPARED_ACL_ENFORCED", "QUARANTINE_RAW_WRITE_PENDING", "QUARANTINE_RAW_WRITTEN",
    "QUARANTINE_MANIFEST_WRITE_PENDING", "QUARANTINE_MANIFEST_WRITTEN", "MIGRATION_PENDING_WRITE_PENDING",
    "MIGRATION_PENDING_WRITTEN", "LOCATOR_WRITE_PENDING", "LOCATOR_WRITTEN",
    "ACTIVE_SWITCH_WRITE_PENDING", "ACTIVE_SWITCHED", "ROLLBACK_REQUIRED", "ROLLED_BACK",
)
MIGRATION_FORWARD_11 = MIGRATION_PHASES_13[:11]
MIGRATION_ROLLBACK_STEPS_11 = (
    "NONE", "ROLLBACK_PLAN_PERSISTED", "ROLLBACK_NEW_PENDING_CLEAR_PENDING", "ROLLBACK_NEW_PENDING_CLEARED",
    "ROLLBACK_NEW_LOCATOR_CLEAR_PENDING", "ROLLBACK_NEW_LOCATOR_CLEARED",
    "ROLLBACK_OLD_ACTIVE_RESTORE_PENDING", "ROLLBACK_OLD_ACTIVE_RESTORED",
    "ROLLBACK_LEGACY_ACTIVE_RESTORE_PENDING", "ROLLBACK_LEGACY_ACTIVE_RESTORED", "ROLLBACK_FACTS_VERIFIED",
)
MIGRATION_ROLLBACK_ROLES_6 = (
    "LEGACY_ACTIVE_SLOT", "MIGRATED_PENDING", "R1_LOCATOR",
    "PAIR_GENERATION_MANIFEST", "PAIR_COMMIT_POINTER", "DEVICE_REF_CURRENT_POINTER",
)

# Read independently from 6dea:src/adbflow/contract_v2.schema.json
# ($defs.raw_output_pin.properties.output_role.enum; blob d6339e03...).
FROZEN_6DEA_RAW_OUTPUT_ROLES_24 = (
    "QUARANTINE_RAW", "QUARANTINE_MANIFEST", "MIGRATED_PENDING", "R1_LOCATOR",
    "ACTIVE_PENDING", "ACTIVE_LOCATOR", "HISTORY_AUDIT", "HISTORY_RECEIPT",
    "TOMBSTONE", "TRUST_CONSUMPTION_RECORD", "JOURNAL_REVISION", "PAIR_COMMIT_POINTER",
    "PAIR_GENERATION_MANIFEST", "AUTH_KEY", "KEY_COMMITMENT", "LEGACY_BOOTSTRAP_RAW",
    "LEGACY_BOOTSTRAP_MANIFEST", "LEGACY_BOOTSTRAP_LOCATOR", "LEGACY_BOOTSTRAP_RECEIPT",
    "LEGACY_ACTIVE_SLOT", "KEY_TEMP_STAGING", "COMMITMENT_TEMP_STAGING", "FACT_INDEX_ENTRY",
    "DEVICE_REF_CURRENT_POINTER",
)


def pre_r1_present_roles(phase: str, side: str = "new") -> set[str] | None:
    table = {
        "PREPARED_ACL_ENFORCED": ({"AUTH_KEY"}, {"AUTH_KEY"}),
        "PROOF_WRITE_PENDING": ({"AUTH_KEY"}, {"AUTH_KEY", "UPGRADE_PROOF"}),
        "PROOF_VERIFIED": ({"AUTH_KEY"}, {"AUTH_KEY", "UPGRADE_PROOF"}),
        "CONSUMPTION_WRITE_PENDING": ({"AUTH_KEY", "UPGRADE_PROOF"}, {"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"}),
        "CONSUMPTION_AUTHORED": ({"AUTH_KEY", "UPGRADE_PROOF"}, {"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"}),
        "COMMITMENT_WRITE_PENDING": ({"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"}, {"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER", "AUTHORITY_VERIFIER"}),
        "COMMITMENT_COMMITTED": ({"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER", "AUTHORITY_VERIFIER"}, {"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER", "AUTHORITY_VERIFIER"}),
        "VERIFIER_VERIFIED": ({"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER", "AUTHORITY_VERIFIER"}, {"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER", "AUTHORITY_VERIFIER"}),
        "COMPLETED": ({"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER", "AUTHORITY_VERIFIER"}, {"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER", "AUTHORITY_VERIFIER"}),
        "ROLLBACK_REQUIRED": ({"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"}, {"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"}),
        "ROLLED_BACK": ({"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"}, {"AUTH_KEY", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"}),
    }
    pair = table.get(phase)
    return None if pair is None else set(pair[0 if side == "old" else 1])


def pre_r1_consumption_state(phase: str) -> str | None:
    mapping = {
        "PREPARED_ACL_ENFORCED": "PLANNED_BEFORE_CONSUMPTION", "PROOF_WRITE_PENDING": "PLANNED_BEFORE_CONSUMPTION",
        "PROOF_VERIFIED": "PLANNED_BEFORE_CONSUMPTION", "CONSUMPTION_WRITE_PENDING": "CONSUMPTION_WRITE_PENDING",
        "CONSUMPTION_AUTHORED": "CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING": "CONSUMPTION_AUTHORED",
        "COMMITMENT_COMMITTED": "CONSUMPTION_AUTHORED", "VERIFIER_VERIFIED": "CONSUMPTION_AUTHORED",
        "COMPLETED": "CONSUMPTION_AUTHORED", "ROLLBACK_REQUIRED": "CONSUMPTION_AUTHORED", "ROLLED_BACK": "CONSUMPTION_AUTHORED",
    }
    return mapping.get(phase)


def pre_r1_rollback_allowed(phase: str, *, consumption_state: str, verifier_present: bool, temp_present: bool) -> dict[str, Any]:
    if phase in {"COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED", "ROLLED_BACK"}:
        return {"allowed": False, "reason": "TERMINAL_OR_COMMITTED_ROLLBACK_FORBIDDEN"}
    if phase not in {"CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING"}:
        return {"allowed": False, "reason": "ROLLBACK_ONLY_AFTER_CONSUMPTION_AUTHORED_AND_BEFORE_COMMITTED"}
    if consumption_state != "CONSUMPTION_AUTHORED":
        return {"allowed": False, "reason": "ROLLBACK_REQUIRES_EXACT_AUTHORED_CONSUMPTION"}
    if verifier_present or temp_present:
        return {"allowed": False, "reason": "ROLLBACK_REQUIRES_VERIFIER_AND_TEMP_ABSENT"}
    return {"allowed": True, "reason": "PRE_SWITCH_RECOVERY_ALLOWED", "consumption_released": False}


def validate_state_constants_v02() -> list[str]:
    errors: list[str] = []
    if len(PRE_R1_PHASES_11) != 11 or len(set(PRE_R1_PHASES_11)) != 11 or len(PRE_R1_FORWARD_9) != 9:
        errors.append("V02_PRE_R1_PHASE_ENUM_COUNT_OR_ORDER_INVALID")
    if len(PRE_R1_ROLLBACK_STEPS_4) != 4 or len(set(PRE_R1_ROLLBACK_STEPS_4)) != 4:
        errors.append("V02_PRE_R1_ROLLBACK_STEP_ENUM_INVALID")
    if len(RAW_OUTPUT_ROLES_4) != 4 or len(set(RAW_OUTPUT_ROLES_4)) != 4:
        errors.append("V02_PRE_R1_RAW_OUTPUT_ROLES_INVALID")
    if len(MIGRATION_PHASES_13) != 13 or len(set(MIGRATION_PHASES_13)) != 13 or len(MIGRATION_FORWARD_11) != 11:
        errors.append("V02_MIGRATION_PHASE_ENUM_COUNT_OR_ORDER_INVALID")
    if len(MIGRATION_ROLLBACK_STEPS_11) != 11 or len(set(MIGRATION_ROLLBACK_STEPS_11)) != 11:
        errors.append("V02_MIGRATION_ROLLBACK_STEP_ENUM_INVALID")
    if len(MIGRATION_ROLLBACK_ROLES_6) != 6 or len(set(MIGRATION_ROLLBACK_ROLES_6)) != 6:
        errors.append("V02_MIGRATION_ROLLBACK_ROLES_INVALID")
    return errors


MIGRATION_BACKUP_EVIDENCE_32 = [
    "record_type", "schema_version", "contract_id", "evidence_id", "issuer_kind", "issuer_binding_digest",
    "actor_binding_digest", "state_root_binding_digest", "authorization_source", "qa_harness_ref",
    "authorization_evidence_record_sha256", "backup_fact_id", "backup_source_kind", "backup_source_binding_digest",
    "backup_manifest_sha256", "backup_manifest_byte_length", "subject_intent_id", "subject_contract_id",
    "subject_schema_version", "subject_original_bytes_sha256", "subject_original_byte_length",
    "verification_result", "verification_tool_id", "verification_tool_version", "verified_at", "not_after",
    "single_use", "never_public", "backup_source_anchor_id", "trust_anchor_registry_id",
    "trust_anchor_registry_sha256", "issuer_anchor_id",
]
R3_MIGRATION_ADDITIONS = {
    "authorization_evidence_byte_length", "authorization_decision_token_sha256",
    "owner_trust_registry_byte_length", "backup_manifest_format", "creation_receipt_ref_token",
    "creation_receipt_byte_length", "creation_receipt_sha256", "logical_payload_byte_length",
    "logical_payload_sha256", "stored_payload_byte_length", "stored_payload_sha256",
    "storage_protection_profile", "wrapping_profile_id", "wrapping_profile_version",
    "wrapping_algorithm", "owner_wrap_key_id", "owner_source_key_id",
    "owner_source_signature_verified", "compiled_pin_sha256", "deployment_binding_digest",
    "source_cutoff_at", "source_snapshot_at", "ceremony_id", "ceremony_nonce", "ceremony_sequence",
    "audit_entry_byte_length", "audit_entry_sha256", "subject_kind", "operation_kind",
}


def validate_crosswalk_model_v02(model: dict[str, Any] | None = None) -> list[str]:
    fields = list(MIGRATION_BACKUP_EVIDENCE_32) if model is None else model.get("required_32", [])
    additions = set(R3_MIGRATION_ADDITIONS) if model is None else set(model.get("r3_additions", []))
    errors: list[str] = []
    if len(fields) != 32 or len(set(fields)) != 32:
        errors.append("V02_MIGRATION_32_FIELD_COUNT_OR_UNIQUENESS_INVALID")
    if fields != MIGRATION_BACKUP_EVIDENCE_32:
        errors.append("V02_MIGRATION_32_FIELD_NAMES_OR_ORDER_DRIFT")
    if "authorization_evidence_sha256" in fields or "authorization_evidence_sha256" in additions:
        errors.append("V02_OLD_AUTH_ALIAS_MUST_NOT_APPEAR_IN_R3_NEW_RECORD")
    if additions != R3_MIGRATION_ADDITIONS:
        errors.append("V02_R3_MIGRATION_ADDITIONS_DRIFT")
    if len(FROZEN_6DEA_RAW_OUTPUT_ROLES_24) != 24 or len(set(FROZEN_6DEA_RAW_OUTPUT_ROLES_24)) != 24:
        errors.append("V02_FROZEN_6DEA_RAW_OUTPUT_ROLE_REFERENCE_DRIFT")
    return sorted(set(errors))


def resolution_matrix_audit_v02() -> dict[str, Any]:
    # The authoritative file is read by the feedback/evidence tooling; this static
    # selector lists the exact Q IDs whose claimed resolution needs a v0.3 gap.
    gap_by_id = {
        "Q-R3-TB-001-01": "RESOLVED_IN_TEXT; owner_actor_binding formula present",
        "Q-R3-TB-003-03": "RESIDUAL_GAP: backup_purpose uses PRE_R1_KEY_UPGRADE in manifest/receipt but PRE_R1_KEY_WITHOUT_VERIFIER in pin/writer/proof/journal; v0.3 must unify enum/mapping",
        "Q-R3-TB-003-04": "RESIDUAL_GAP: role-token regex [0-9a-f-]{36} admits non-UUIDv4 hyphen placements despite lowercase UUIDv4 prose; freeze strict UUIDv4 regex",
        "Q-R3-TB-004-01": "CONDITIONAL: P1 fields present but Owner-selected P1 approved wrapping profile/algorithm/key enum not in v0.2; v0.3 incorporate C-02 A",
        "Q-R3-TB-004-03": "RESIDUAL_GAP: durability_observation allows fsync/flush booleans false without defining successful-receipt acceptance/failure semantics",
        "Q-R3-TB-005-02": "OWNER_SELECTED_A_ITEM263_E2690 policy input; v0.2 still OPEN_OWNER_DECISION and lacks independent admin/trust-admin public membership/key fields and non-exportability attestation; v0.3 incorporate",
        "Q-R3-TB-006-01": "RESIDUAL_GAP: generated pin module relative path/name and build_input_manifest_sha256 schema/formula not frozen; exclude-self formula present",
        "Q-R3-TB-006-02": "RESIDUAL_GAP: volume_or_medium_token canonical encoding/enum and exact generated module exclusion boundary need v0.3 machine schema",
        "Q-R3-TB-006-03": "CONDITIONAL: allowed_purposes uses subject-kind PRE_R1_KEY_WITHOUT_VERIFIER versus manifest backup_purpose PRE_R1_KEY_UPGRADE; P1 approved suite not in v0.2; v0.3 incorporate C-02 A",
        "Q-R3-TB-007-01": "RESIDUAL_GAP: writer backup_purpose uses PRE_R1_KEY_WITHOUT_VERIFIER while manifest field uses PRE_R1_KEY_UPGRADE; unify cross-schema enum",
        "Q-R3-TB-009-02": "RESIDUAL_GAP: journal header list uses several slash shorthands (owner/source anchor/binding, registry id/byte_length/sha, planned consumption fields) rather than a fully enumerated machine field table",
        "Q-R3-TB-010-02": "RESIDUAL_GAP: authorization_decision_token_sha256 says Owner decision record/business nonce SHA256 but no exact Owner decision schema/nonce canonicalization; proof uses subject-kind purpose token",
        "Q-R3-TB-010-03": "RESIDUAL_GAP: planned_consumption_event_id/ref/byte_length/sha256 and journal proof/auth slash headers need exact machine field names/types in v0.3",
        "Q-R3-TB-011-01": "RESIDUAL_GAP: 32-field crosswalk is prose; subject_original_bytes_sha256/byte_length mapping to manifest subject_original_sha256/byte_length is not explicit; v0.2 says candidate must publish machine schema/diff/regression",
        "Q-R3-TB-011-02": "RESIDUAL_GAP: 13/11 phase and 11 rollback step names are listed, but raw_output_pin 24-role frozen definition is only referenced, not copied into v0.2 machine schema",
        "Q-R3-TB-013-01": "OWNER_SELECTED_A_ITEM263_E2690 policy input; v0.2 still OPEN_OWNER_DECISION; C-01 A fixed protected directory/volume token exact encoding missing; v0.3 incorporate",
        "Q-R3-TB-013-02": "OWNER_SELECTED_A_ITEM263_E2690 policy input selects P1; v0.2 still OPEN_OWNER_DECISION; exact approved CNG wrap profile/algorithm/key custody enum and blob format missing; v0.3 incorporate",
        "Q-R3-TB-013-03": "OWNER_SELECTED_A_ITEM263_E2690 policy input selects >=2 independent copies/retention/rotation/destruction; v0.2 schema only has durable_copy_generation>=1 and lacks copy-count/retention/retirement/destruction audit fields; v0.3 incorporate",
        "Q-R3-TB-013-04": "OWNER_SELECTED_A_ITEM263_E2690 policy input selects offline fail-closed recovery and dedicated Owner keys; v0.2 still OPEN_OWNER_DECISION and lacks offline recovery ceremony/approval/audit and admin-key field schema; v0.3 incorporate",
        "Q-R3-TB-014-03": "RESIDUAL_GAP: E-04 machine diff/crosswalk/legacy regression is explicitly deferred to contract-author candidate, not resolved by v0.2 prose",
        "Q-R3-TB-016-01": "RESIDUAL_GAP: v0.2 calls technical core closed but machine schemas/diff/validator remain for candidate; exact remaining enum/shorthand/owner-A gaps above must be resolved before v0.3 freeze",
    }
    return {
        "matrix_counts": {"TOTAL": 45, "RESOLVED_IN_DRAFT_V0.2": 38, "CONDITIONAL_SCHEMA_OWNER_CHOICE_OPEN": 2, "OPEN_OWNER_DECISION": 5},
        "qa_gap_overrides": gap_by_id,
        "input_hold": {
            "reason": "RESOLUTION_MATRIX_BYTES_MISMATCH", "requested_bytes": RESOLUTION_REQUESTED_BYTES,
            "actual_bytes": RESOLUTION_ACTUAL_BYTES, "sha256_matches_requested": True,
            "action": "QA_HOLD; do not claim v0.2 approved/frozen/norm", "owner_policy_input": OWNER_POLICY_SELECTION,
        },
        "owner_policy_input": OWNER_POLICY,
    }


def draft_gap_findings_v02() -> list[dict[str, str]]:
    return [
        {"id": "V02-HOLD-01", "severity": "QA_HOLD", "area": "input metadata", "finding": "resolution matrix is 10,317 bytes, not requested 10,315; SHA matches requested 60d9e47b...", "required_action": "Architecture/PM correct byte declaration or publish exact-byte replacement; QA does not ratify v0.2 while mismatch persists"},
        {"id": "V02-GAP-01", "severity": "HIGH", "area": "R3-TB-003/006/007/010 enum", "finding": "backup_purpose uses PRE_R1_KEY_UPGRADE in manifest/receipt but PRE_R1_KEY_WITHOUT_VERIFIER in pin/writer/proof/journal and allowed_purposes", "required_action": "Freeze one canonical purpose enum and explicit purpose<->subject_kind mapping in v0.3 machine schema"},
        {"id": "V02-GAP-02", "severity": "MEDIUM", "area": "R3-TB-003-04/004-02 role tokens", "finding": "role regex r3backup:[0-9a-f-]{36}:role is looser than lowercase UUIDv4 prose", "required_action": "Freeze strict UUIDv4 token regex and reject malformed hyphen placements"},
        {"id": "V02-GAP-03", "severity": "HIGH", "area": "R3-TB-006 build identity", "finding": "build_code_identity exclusion boundary for generated pin module and build_input_manifest_sha256 schema/formula is not explicit", "required_action": "Name exact generated module path, excluded dist-info files, file list ordering and build input manifest schema/formula"},
        {"id": "V02-GAP-04", "severity": "HIGH", "area": "R3-TB-009/010 journal/proof headers", "finding": "several closed journal/proof/consumption header lists are slash shorthand and authorization_decision_token_sha256 lacks exact Owner-decision nonce/record schema", "required_action": "Publish machine field tables/types/patterns and exact token formula in v0.3"},
        {"id": "V02-GAP-05", "severity": "HIGH", "area": "R3-TB-011 crosswalk", "finding": "32-field crosswalk is prose; old subject_original_bytes_* mapping and 24-role raw-output pin reference need explicit machine diff/schema", "required_action": "Publish candidate machine schema/diff/crosswalk and legacy regression; clarify exact subject field equality"},
        {"id": "V02-GAP-06", "severity": "MEDIUM", "area": "R3-TB-004 durability schema", "finding": "durability observation allows fsync/flush booleans false without an explicit success/failure acceptance rule", "required_action": "Define whether false is allowed on successful receipt and map false to FAIL/durability observation semantics"},
        {"id": "V02-GAP-07", "severity": "POLICY_INPUT", "area": "Owner Item263 e2690 / C-01..C-05", "finding": "Owner selected all A as v0.3 policy input, but v0.2 text still says OPEN_OWNER_DECISION and lacks exact approved P1 profile/algorithm/key custody, fixed local root token, >=2 copy/retention/destruction fields, independent admin key/identity membership and offline recovery ceremony schema", "required_action": "Architecture v0.3 must formally incorporate Owner A selection and exact policy enums; no v0.2/v0.3 norm, real resource, or production profile is authorized yet"},
        {"id": "V02-GAP-08", "severity": "CANDIDATE_OBLIGATION", "area": "R3-TB-014-03/016-01 E-04 machine diff", "finding": "v0.2 states closed technical core but explicitly defers executable machine schema/diff/validator/crosswalk to contract-author candidate", "required_action": "Contract worker must create separate controlled candidate with machine diff/crosswalk/independent oracle and QA/architecture review before freeze/implementation"},
    ]
