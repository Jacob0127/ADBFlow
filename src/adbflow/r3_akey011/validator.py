"""Standard-library executable validator for candidate v0.4.0.

This validates artifacts and synthetic records. It performs no real ECDSA,
CNG/TPM/RSA/AES provider call, ACL read, fsync, recovery, or runtime dispatch.
"""
from __future__ import annotations

import base64
import copy
import re
from typing import Any, Callable

from .canonical import (ValidationFailure, canonical_v1_bytes, domain_hash, is_hex64, is_uuid,
    nonnegative_int, parse_der_ecdsa_signature, parse_json, positive_int, sha256_hex,
    strict_b64url_decode, utc_time, validate_ec_p256_spki, validate_rsa3072_spki, validate_t_relroot)
from .schema import SchemaChecker

CHECKER = SchemaChecker()
C05 = {"automatic_recovery", "old_proof_reconstruction", "consumption_release_on_recovery"}
SIGNED = {
    "manifest_signature_b64url": "adbflow.owner_trusted_backup.manifest.v1",
    "owner_source_signature_b64url": "adbflow.owner_trusted_backup.receipt.v1",
    "owner_admin_signature_b64url": None,
    "registry_signature_b64url": "adbflow.trust.owner_backup_registry.admin.v1",
}

def _assert(condition: bool, code: str, message: str) -> None:
    if not condition:
        raise ValidationFailure(code, message)

def check_schema(record: Any, record_type: str) -> None:
    errors = CHECKER.check(record, record_type)
    _assert(not errors, "SCHEMA_INVALID", "; ".join(errors[:5]))

def owner_actor_binding_digest(sid: str) -> str:
    return domain_hash("adbflow.authorization.owner_actor_binding.v1", sid.encode("ascii"))

def anchor_binding_digest(entry: dict[str, Any]) -> str:
    common = {"anchor_id": entry["anchor_id"], "owner_actor_binding_digest": entry["owner_actor_binding_digest"],
        "owner_principal_id": entry["owner_principal_id"], "allowed_actor_kind": "STATE_ROOT_OWNER",
        "allowed_authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None}
    kind = entry["anchor_kind"]
    if kind == "ISSUER":
        obj = {"schema_version": "owner_pre_r1_issuer_anchor.v1", **common, "issuer_role": "PRE_R1_KEY_UPGRADE_ISSUER"}
        domain = "adbflow.trust.owner_pre_r1_issuer_anchor.v1"
    elif kind == "BACKUP_SOURCE":
        obj = {"schema_version": "owner_backup_source_anchor.v1", **common,
               "backup_source_kind": "OWNER_TRUSTED_DURABLE_BACKUP", "owner_source_key_id": entry["owner_source_key_id"],
               "signature_algorithm": "ECDSA_P256_SHA256_DER"}
        domain = "adbflow.trust.owner_backup_source_anchor.v1"
    elif kind == "OWNER_ADMIN":
        obj = {"schema_version": "owner_admin_anchor.v1", **common, "owner_admin_key_id": entry["owner_admin_key_id"],
               "owner_admin_key_der_spki_b64url": entry["owner_admin_key_der_spki_b64url"],
               "signature_algorithm": "ECDSA_P256_SHA256_DER"}
        domain = "adbflow.trust.owner_admin_anchor.v1"
    else:
        obj = {"schema_version": "owner_wrap_key.v1", **common, "owner_wrap_key_id": entry["owner_wrap_key_id"],
               "owner_wrap_public_key_der_spki_b64url": entry["owner_wrap_public_key_der_spki_b64url"],
               "wrapping_algorithm": "RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1",
               "key_usage": "WRAP_KEY_DEK_UNWRAP_ONLY"}
        domain = "adbflow.trust.owner_wrap_key.v1"
    return domain_hash(domain, canonical_v1_bytes(obj))

def registry_source_binding(registry: dict[str, Any]) -> str:
    core = {k: v for k, v in registry.items() if k not in {"source_binding_digest", "registry_signature_b64url"}}
    return domain_hash("adbflow.trust.owner_backup_registry_source_binding.v1", canonical_v1_bytes(core))

def copy_set_digest(rows: list[dict[str, Any]]) -> str:
    ordered = sorted(rows, key=lambda row: row["copy_id"].encode("utf-8"))
    return domain_hash("adbflow.owner_backup.copy_set.v1", canonical_v1_bytes(ordered))

def decision_nonce_sha(nonce: str) -> str:
    raw = strict_b64url_decode(nonce, 32)
    return domain_hash("adbflow.owner_backup.decision_nonce.v1", raw)

def nonce_fingerprint(nonce: str) -> str:
    raw = strict_b64url_decode(nonce, 32)
    return domain_hash("adbflow.owner_backup.authorization_nonce_fingerprint.v1", raw)

def decision_token_sha(decision: dict[str, Any]) -> str:
    return domain_hash("adbflow.owner_backup.authorization_decision_token.v1", canonical_v1_bytes(decision))

def recovery_nonce_sha(nonce: str) -> str:
    return domain_hash("adbflow.owner_backup.recovery_authorization_nonce.v1", strict_b64url_decode(nonce, 32))

def validate_primitive_fields(record: Any) -> None:
    if isinstance(record, dict):
        _assert(not (set(record) & C05), "C05_FLAGS_FORBIDDEN_AS_JSON_KEYS", ",".join(sorted(set(record) & C05)))
        for key, value in record.items():
            if key in SIGNED and value is not None:
                parse_der_ecdsa_signature(value)
            if key in {"owner_source_key_der_spki_b64url", "owner_admin_key_der_spki_b64url"} and value is not None:
                validate_ec_p256_spki(value)
            if key in {"owner_wrap_public_key_der_spki_b64url", "owner_admin_public_key_der_spki_b64url"} and value is not None:
                (validate_ec_p256_spki if key.startswith("owner_admin_") else validate_rsa3072_spki)(value)
            if key.endswith("_time") or key in {"issued_at", "expires_at", "active_from", "active_until", "verified_at",
                    "not_after", "recorded_at", "used_at", "authorized_at", "appended_at", "created_at", "updated_at",
                    "configured_at", "manifest_generated_at", "payload_write_completed_at", "source_snapshot_at", "source_cutoff_at"} and value is not None:
                utc_time(value, key)
            if key in {"owner_backup_source_fixed_relative_root"}:
                validate_t_relroot(value)
            validate_primitive_fields(value)
    elif isinstance(record, list):
        for item in record:
            validate_primitive_fields(item)

def validate_copy_pins(rows: list[dict[str, Any]]) -> None:
    _assert(len(rows) >= 2, "COPY_COUNT_INVALID", "at least two copies")
    ids = [row["copy_id"] for row in rows]
    _assert(ids == sorted(ids, key=lambda item: item.encode("utf-8")), "COPY_ORDER_INVALID", "sort by copy_id UTF-8")
    _assert(len(set(ids)) == len(ids), "COPY_ID_DUPLICATE", "copy_id unique")
    _assert(sum(row["copy_role"] == "PRIMARY" for row in rows) == 1, "COPY_PRIMARY_COUNT_INVALID", "exactly one PRIMARY")
    _assert(len({row["volume_or_medium_token"] for row in rows}) == len(rows), "COPY_VOLUME_NOT_DISTINCT", "volume tokens distinct")
    for row in rows:
        check_schema(row, "artifact_copy_pin")
        copy_id = row["copy_id"]
        token_fields = (("manifest", "manifest_ref_token"), ("creation-receipt", "creation_receipt_ref_token"),
                        ("stored-payload", "stored_payload_ref_token"), ("audit-entry", "copy_audit_entry_ref_token"))
        for role, field in token_fields:
            token = row[field]
            _assert(token.endswith(":" + copy_id + ":" + role), "COPY_TOKEN_ID_MISMATCH", token)
        _assert(row["custody_audit_entry_ref_token"].startswith("r3audit:"), "COPY_AUDIT_TOKEN_INVALID", "r3audit")

def validate_artifact_pins(pins: dict[str, Any]) -> None:
    check_schema(pins, "artifact_pins")
    validate_copy_pins(pins["artifact_copy_pins"])
    _assert(copy_set_digest(pins["artifact_copy_pins"]) == pins["copy_set_digest"], "COPY_SET_DIGEST_INVALID", "digest mismatch")
    _assert(pins["custody_audit_entry_ref_token"].startswith("r3audit:"), "AUDIT_TOKEN_INVALID", "r3audit")
    validate_rsa3072_spki(pins["owner_wrap_public_key_der_spki_b64url"])

def validate_registry(record: dict[str, Any], *, now: str | None = None) -> None:
    check_schema(record, "owner_trusted_backup_registry")
    validate_primitive_fields(record)
    _assert(record["source_binding_digest"] == registry_source_binding(record), "REGISTRY_SOURCE_BINDING_INVALID", "digest")
    ids = [entry["anchor_id"] for entry in record["entries"]]
    _assert(len(ids) == len(set(ids)), "REGISTRY_ANCHOR_DUPLICATE", "anchor ids unique")
    active: dict[str, list[dict[str, Any]]] = {}
    for entry in record["entries"]:
        _assert(entry["anchor_binding_digest"] == anchor_binding_digest(entry), "ANCHOR_BINDING_INVALID", entry["anchor_id"])
        _assert(entry["active_from"] < entry["active_until"], "REGISTRY_WINDOW_INVALID", entry["anchor_id"])
        if entry["status"] == "ACTIVE":
            if now is not None:
                _assert(entry["active_from"] <= now < entry["active_until"], "REGISTRY_NOT_ACTIVE", entry["anchor_id"])
            active.setdefault(entry["anchor_kind"], []).append(entry)
    _assert(all(len(active.get(kind, [])) == 1 for kind in ("ISSUER", "BACKUP_SOURCE", "OWNER_ADMIN", "WRAP_KEY")),
            "REGISTRY_ACTIVE_ROLE_COUNT_INVALID", "one active per role")
    admin = active["OWNER_ADMIN"][0]; source = active["BACKUP_SOURCE"][0]; wrap = active["WRAP_KEY"][0]
    _assert(record["owner_admin_key_id"] == admin["owner_admin_key_id"], "REGISTRY_ADMIN_KEY_MISMATCH", "key id")
    _assert(record["owner_admin_public_key_der_spki_b64url"] == admin["owner_admin_key_der_spki_b64url"], "REGISTRY_ADMIN_SPKI_MISMATCH", "SPKI")
    material = [(admin["owner_admin_key_id"], admin["owner_admin_key_der_spki_b64url"]),
                (source["owner_source_key_id"], source["owner_source_key_der_spki_b64url"]),
                (wrap["owner_wrap_key_id"], wrap["owner_wrap_public_key_der_spki_b64url"])]
    _assert(len({x[0] for x in material}) == 3 and len({x[1] for x in material}) == 3, "REGISTRY_KEY_MATERIAL_REUSED", "pairwise distinct")

def validate_wrapped_payload(record: dict[str, Any]) -> None:
    check_schema(record, "owner_trusted_backup_wrapped_payload")
    validate_primitive_fields(record)
    nonce = strict_b64url_decode(record["nonce_b64url"], 12)
    dek = strict_b64url_decode(record["wrapped_dek_b64url"], 384)
    cipher = strict_b64url_decode(record["ciphertext_b64url"])
    tag = strict_b64url_decode(record["tag_b64url"], 16)
    _assert(len(nonce) == 12 and len(dek) == 384 and len(tag) == 16, "WRAPPED_COMPONENT_LENGTH_INVALID", "component length")
    _assert(len(cipher) == record["logical_payload_byte_length"], "CIPHERTEXT_LENGTH_MISMATCH", "GCM ciphertext excludes tag")

def validate_audit(record: dict[str, Any], previous: tuple[dict[str, Any], bytes] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_custody_audit_entry")
    validate_primitive_fields(record)
    seq = record["audit_sequence"]
    has_prev = record["previous_audit_entry_ref_token"] is not None and record["previous_audit_entry_sha256"] is not None
    _assert((seq == 1 and not has_prev) or (seq > 1 and has_prev), "AUDIT_SEQUENCE_PREVIOUS_MISMATCH", str(seq))
    if seq == 1:
        _assert(record["previous_audit_entry_ref_token"] is None and record["previous_audit_entry_sha256"] is None, "AUDIT_GENESIS_PREVIOUS_MUST_BE_NULL", "seq 1")
    if previous is not None:
        prev, raw = previous
        _assert(seq == prev["audit_sequence"] + 1, "AUDIT_SEQUENCE_GAP", "must be consecutive")
        _assert(record["previous_audit_entry_ref_token"] == "r3audit:" + prev["audit_entry_id"], "AUDIT_PREVIOUS_REF_MISMATCH", "ref")
        _assert(record["previous_audit_entry_sha256"] == sha256_hex(raw), "AUDIT_PREVIOUS_SHA_MISMATCH", "sha")
    if record["audit_action"] == "BACKUP_CREATED":
        validate_copy_pins(record["artifact_copy_pins"])
        _assert(record["archive_fact_id"] == record["backup_fact_id"], "AUDIT_ARCHIVE_FACT_MISMATCH", "archive alias")
        _assert(copy_set_digest(record["artifact_copy_pins"]) == record["copy_set_digest"], "AUDIT_COPY_SET_INVALID", "digest")

def validate_authorization(decision: dict[str, Any], *, now: str | None = None) -> None:
    check_schema(decision, "owner_pre_r1_authorization_decision")
    validate_primitive_fields(decision)
    _assert(decision["issued_at"] < decision["expires_at"], "DECISION_WINDOW_INVALID", "issued < expires")
    if now is not None:
        _assert(decision["issued_at"] <= now < decision["expires_at"], "DECISION_NOT_IN_WINDOW", "now outside window")

def validate_copy_and_replay(previous_raw: bytes | None, current_raw: bytes, *, code: str = "CONSUMPTION_CONFLICT") -> None:
    if previous_raw is not None:
        _assert(previous_raw == current_raw, code, "exclusive-create replay accepts exact raw only")

def validate_record(record: Any, record_type: str, *, now: str | None = None) -> None:
    check_schema(record, record_type)
    validate_primitive_fields(record)
    if record_type == "owner_trusted_backup_registry":
        validate_registry(record, now=now)
    elif record_type == "owner_trusted_backup_wrapped_payload":
        validate_wrapped_payload(record)
    elif record_type == "artifact_pins":
        validate_artifact_pins(record)
    elif record_type == "artifact_copy_pin":
        validate_copy_pins([record]) if False else check_schema(record, record_type)
    elif record_type == "owner_trusted_backup_custody_audit_entry":
        validate_audit(record)
    elif record_type == "owner_backup_key_custody_evidence":
        _assert(record["issued_at"] < record["valid_until"], "CUSTODY_WINDOW_INVALID", "issued_at < valid_until")
    elif record_type == "owner_pre_r1_authorization_decision":
        validate_authorization(record, now=now)
    elif record_type == "owner_authorization_nonce_ledger_entry":
        seq = record["ledger_sequence"]
        prev = record["previous_ledger_entry_path"] is not None and record["previous_ledger_entry_sha256"] is not None
        _assert((seq == 1 and not prev) or (seq > 1 and prev), "NONCE_LEDGER_SEQUENCE_PREVIOUS_MISMATCH", str(seq))
    elif record_type == "owner_backup_recovery_nonce_ledger_entry":
        _assert(record["prior_backup_fact_id"] != record["new_backup_fact_id"], "RECOVERY_FACT_REUSE", "new fact required")
    elif record_type == "owner_trusted_backup_recovery_record":
        _assert(record["prior_backup_fact_id"] != record["new_backup_fact_id"], "RECOVERY_FACT_REUSE", "new fact required")
        _assert(record["recovery_authorization_nonce_sha256"] == recovery_nonce_sha(record["recovery_authorization_nonce"]), "RECOVERY_NONCE_SHA_INVALID", "sha")
    elif record_type in {"owner_trusted_backup_manifest", "owner_trusted_backup_creation_receipt", "owner_backup_lineage_entry"}:
        gen = record["backup_rotation_generation"]
        prev = record["previous_backup_fact_id"] is not None and record["previous_backup_manifest_sha256"] is not None
        _assert((gen == 1 and not prev) or (gen > 1 and prev), "LINEAGE_PREVIOUS_GENERATION_MISMATCH", str(gen))
        if "artifact_copy_pins" in record:
            validate_copy_pins(record["artifact_copy_pins"])
            _assert(copy_set_digest(record["artifact_copy_pins"]) == record["copy_set_digest"], "COPY_SET_DIGEST_INVALID", "digest")
    elif record_type == "owner_trusted_backup_retirement_record":
        _assert(record["recorded_at"] >= record["retention_not_before"], "RETIREMENT_BEFORE_RETENTION", "recorded_at")
        if now is not None:
            _assert(now >= record["retention_not_before"], "RETIREMENT_BEFORE_RETENTION", "now")
    elif record_type in {"pre_r1_key_upgrade_proof", "trust_consumption_record", "protected_pre_r1_key_upgrade_journal"}:
        _assert("authorization_evidence_byte_length" not in record, "OLD_AUTH_LENGTH_ALIAS_FORBIDDEN", "authorization_evidence_byte_length")
        if record_type == "pre_r1_key_upgrade_proof":
            _assert(record["source_snapshot_at"] <= record["verified_at"] < record["not_after"], "PROOF_TIME_ORDER_INVALID", "cutoff")
            validate_artifact_pins(record["artifact_pins"])
        if record_type == "protected_pre_r1_key_upgrade_journal":
            validate_artifact_pins(record["artifact_pins"])
            _assert(record["revision"] == 1 and record["previous_journal_pin"] is None or
                    record["revision"] > 1 and record["previous_journal_pin"] is not None, "JOURNAL_PREVIOUS_MISMATCH", "revision")
            expected = ["AUTH_KEY", "AUTHORITY_VERIFIER", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"]
            _assert([row["output_role"] for row in record["planned_old_outputs"]] == expected, "JOURNAL_OLD_ROLE_ORDER_INVALID", "roles")
            _assert([row["output_role"] for row in record["planned_new_outputs"]] == expected, "JOURNAL_NEW_ROLE_ORDER_INVALID", "roles")

def validate_canonical_raw(raw: bytes, record_type: str) -> dict[str, Any]:
    record = parse_json(raw)
    _assert(canonical_v1_bytes(record) == raw, "CANONICAL_V1_MISMATCH", "raw bytes are not canonical V1")
    validate_record(record, record_type)
    return record
