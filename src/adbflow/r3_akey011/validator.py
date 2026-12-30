"""Standard-library executable validator for candidate v0.4.0.

This validates artifacts and synthetic records. It performs no real ECDSA,
CNG/TPM/RSA/AES provider call, ACL read, fsync, recovery, or runtime dispatch.
"""
from __future__ import annotations

import base64
import copy
import re
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Mapping

from .canonical import (ValidationFailure, canonical_v1_bytes, domain_hash, fail, is_hex64, is_uuid,
    nonnegative_int, parse_der_ecdsa_signature, parse_json, positive_int, sha256_hex,
    strict_b64url_decode, utc_time, validate_ec_p256_spki, validate_rsa3072_spki, validate_t_relroot)
from .schema import SchemaChecker
from .synthetic import verify_synthetic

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

@dataclass(frozen=True)
class ValidationContext:
    """Trusted context supplied by a caller/loader, never by the candidate JSON."""
    context_version: str = "adbflow.r3.akey011.verification_context.v1"
    now: str | None = None
    previous_audit: tuple[dict[str, Any], bytes] | None = None
    expected_source_anchor_id: str | None = None
    expected_owner_admin_key_id: str | None = None
    expected_lineage_id: str | None = None
    previous_nonce_ledger: tuple[dict[str, Any], bytes] | None = None
    nonce_ledger_chain: tuple[tuple[dict[str, Any], bytes], ...] = ()
    cross_ledger_fingerprints: frozenset[str] = frozenset()
    custody_audit_raw_by_ref: Mapping[str, bytes] = field(default_factory=lambda: MappingProxyType({}))
    existing_state_use_raw: bytes | None = None
    expected_state_use_identity: Mapping[str, Any] | None = None
    subject_raw_by_ref: Mapping[str, bytes] = field(default_factory=lambda: MappingProxyType({}))
    existing_consumption_raw: bytes | None = None
    previous_journal_raw: bytes | None = None
    observed_journal_outputs: tuple[dict[str, Any], ...] = ()
    fact_copy_ids: tuple[str, ...] = ()
    prior_retire: bool = False
    existing_recovery_claim_raw: bytes | None = None
    previous_lineage_entry: tuple[dict[str, Any], bytes] | None = None
    previous_manifest_raw: bytes | None = None
    owner_decision: tuple[dict[str, Any], bytes] | None = None
    authorization_evidence: tuple[dict[str, Any], bytes] | None = None
    journal: tuple[dict[str, Any], bytes] | None = None
    owner_trust_registry: tuple[dict[str, Any], bytes] | None = None
    epoch_state: str | None = None
    epoch_pin: int | None = None
    recovery_record: tuple[dict[str, Any], bytes] | None = None
    recovery_claim: tuple[dict[str, Any], bytes] | None = None
    prior_lineage_entries: tuple[tuple[dict[str, Any], bytes], ...] = ()
    audit_raw_by_ref: Mapping[str, bytes] = field(default_factory=lambda: MappingProxyType({}))
    raw_by_ref: Mapping[str, bytes] = field(default_factory=lambda: MappingProxyType({}))
    lineage_raw_by_ref: Mapping[str, bytes] = field(default_factory=lambda: MappingProxyType({}))
    expected_installation_binding_digest: str | None = None

    @classmethod
    def from_mapping(cls, value: dict[str, Any] | None) -> "ValidationContext":
        if not isinstance(value, dict):
            fail("VALIDATION_CONTEXT_REQUIRED", "trusted ValidationContext/dict required")
        if value.get("context_version") != "adbflow.r3.akey011.verification_context.v1":
            fail("VERIFICATION_CONTEXT_VERSION_REQUIRED", "context_version=adbflow.r3.akey011.verification_context.v1")
        allowed = {"context_version", "now", "previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id",
            "expected_lineage_id", "previous_nonce_ledger", "nonce_ledger_chain", "cross_ledger_fingerprints",
            "custody_audit_raw_by_ref", "existing_state_use_raw", "expected_state_use_identity", "subject_raw_by_ref",
            "existing_consumption_raw", "previous_journal_raw", "observed_journal_outputs", "fact_copy_ids",
            "prior_retire", "existing_recovery_claim_raw", "previous_lineage_entry", "previous_manifest_raw",
            "owner_decision", "authorization_evidence", "journal", "owner_trust_registry", "epoch_state", "epoch_pin",
            "recovery_record", "recovery_claim", "prior_lineage_entries", "audit_raw_by_ref", "raw_by_ref",
            "lineage_raw_by_ref", "expected_installation_binding_digest"}
        extra = set(value) - allowed
        if extra: fail("VERIFICATION_CONTEXT_FIELDS_NOT_CLOSED", ",".join(sorted(extra)))
        try:
            normalized = dict(value)
            for key in ("nonce_ledger_chain", "prior_lineage_entries"):
                if key in normalized and isinstance(normalized[key], list):
                    normalized[key] = tuple(tuple(item) if isinstance(item, list) else item for item in normalized[key])
            if "observed_journal_outputs" in normalized and isinstance(normalized["observed_journal_outputs"], list):
                normalized["observed_journal_outputs"] = tuple(normalized["observed_journal_outputs"])
            if "fact_copy_ids" in normalized and isinstance(normalized["fact_copy_ids"], list):
                normalized["fact_copy_ids"] = tuple(normalized["fact_copy_ids"])
            if "cross_ledger_fingerprints" in normalized:
                normalized["cross_ledger_fingerprints"] = frozenset(normalized["cross_ledger_fingerprints"])
            result = cls(**normalized)
        except TypeError as exc:
            raise ValidationFailure("VALIDATION_CONTEXT_INVALID", str(exc)) from exc
        _validate_context_values(result)
        return result

def _pair(value: Any) -> bool:
    return isinstance(value, tuple) and len(value) == 2 and isinstance(value[0], dict) and isinstance(value[1], bytes)

def _validate_context_values(ctx: ValidationContext) -> None:
    """Reject malformed context fields even when a particular rule does not use them."""
    for key, expected in (("expected_source_anchor_id", "uuid"), ("expected_lineage_id", "uuid"),
                          ("expected_owner_admin_key_id", "hex"), ("expected_installation_binding_digest", "hex")):
        value = getattr(ctx, key)
        if value is not None and not (is_uuid(value) if expected == "uuid" else is_hex64(value)):
            fail("VALIDATION_CONTEXT_FIELD_INVALID", key)
    if ctx.now is not None:
        if type(ctx.now) is not str:
            fail("VALIDATION_CONTEXT_FIELD_INVALID", "now")
        utc_time(ctx.now, "now")
    for key in ("previous_audit", "previous_nonce_ledger", "previous_lineage_entry"):
        value = getattr(ctx, key)
        if value is not None and not _pair(value):
            fail("VALIDATION_CONTEXT_FIELD_INVALID", key)
    for key in ("owner_decision", "authorization_evidence", "journal", "owner_trust_registry", "recovery_record", "recovery_claim"):
        value = getattr(ctx, key)
        if value is not None and not _pair(value):
            fail("VALIDATION_CONTEXT_FIELD_INVALID", key)
    for key in ("nonce_ledger_chain", "prior_lineage_entries"):
        value = getattr(ctx, key)
        if not isinstance(value, tuple) or any(not _pair(item) for item in value):
            fail("VALIDATION_CONTEXT_FIELD_INVALID", key)
    if not isinstance(ctx.observed_journal_outputs, tuple) or any(not isinstance(item, dict) for item in ctx.observed_journal_outputs):
        fail("VALIDATION_CONTEXT_FIELD_INVALID", "observed_journal_outputs")
    if not isinstance(ctx.fact_copy_ids, tuple) or any(not is_uuid(item) for item in ctx.fact_copy_ids):
        fail("VALIDATION_CONTEXT_FIELD_INVALID", "fact_copy_ids")
    if type(ctx.prior_retire) is not bool:
        fail("VALIDATION_CONTEXT_FIELD_INVALID", "prior_retire")
    if ctx.epoch_pin is not None and (type(ctx.epoch_pin) is not int or ctx.epoch_pin < 0):
        fail("VALIDATION_CONTEXT_FIELD_INVALID", "epoch_pin")
    if ctx.epoch_state is not None and ctx.epoch_state not in {"PINNED", "UNINITIALIZED_VERIFIED"}:
        fail("VALIDATION_CONTEXT_FIELD_INVALID", "epoch_state")
    if not isinstance(ctx.cross_ledger_fingerprints, (set, frozenset)) or any(not is_hex64(item) for item in ctx.cross_ledger_fingerprints):
        fail("VALIDATION_CONTEXT_FIELD_INVALID", "cross_ledger_fingerprints")
    for key in ("custody_audit_raw_by_ref", "subject_raw_by_ref", "audit_raw_by_ref", "raw_by_ref", "lineage_raw_by_ref"):
        value = getattr(ctx, key)
        if not isinstance(value, Mapping) or any(type(k) is not str or not isinstance(v, bytes) for k, v in value.items()):
            fail("VALIDATION_CONTEXT_FIELD_INVALID", key)
    for key in ("existing_state_use_raw", "existing_consumption_raw", "previous_journal_raw", "existing_recovery_claim_raw",
                "previous_manifest_raw"):
        value = getattr(ctx, key)
        if value is not None and not isinstance(value, bytes):
            fail("VALIDATION_CONTEXT_FIELD_INVALID", key)

def _ctx(context: ValidationContext | dict[str, Any] | None, *, keys: tuple[str, ...]) -> ValidationContext:
    if isinstance(context, dict):
        missing = [key for key in keys if key not in context]
        if missing: fail("VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", ",".join(missing))
    ctx = context if isinstance(context, ValidationContext) else ValidationContext.from_mapping(context)
    _validate_context_values(ctx)
    nullable = {"previous_audit", "previous_nonce_ledger", "previous_journal_raw", "existing_state_use_raw",
                "existing_consumption_raw", "existing_recovery_claim_raw", "previous_lineage_entry", "previous_manifest_raw"}
    for key in keys:
        if key not in ctx.__dataclass_fields__:
            fail("VALIDATION_CONTEXT_INVALID", key)
        value = getattr(ctx, key)
        if value is None and key not in nullable:
            fail("VERIFICATION_CONTEXT_REQUIRED_FIELD_NULL", key)
    return ctx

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

def verify_synthetic_domain(record: dict[str, Any], field: str, domain: str) -> bool:
    return verify_synthetic(record, field, "OWNER_ADMIN", domain)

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
            if key.endswith("_time") or key in {"issued_at", "expires_at", "valid_until", "active_from", "active_until", "verified_at",
                    "not_after", "retention_not_before", "recorded_at", "used_at", "authorized_at", "appended_at", "created_at", "updated_at",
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

def validate_artifact_pins(pins: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(pins, "artifact_pins")
    ctx = _ctx(context, keys=("now", "previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id",
                              "expected_lineage_id", "custody_audit_raw_by_ref", "lineage_raw_by_ref",
                              "previous_lineage_entry", "previous_manifest_raw", "prior_lineage_entries"))
    validate_copy_pins(pins["artifact_copy_pins"])
    _assert(copy_set_digest(pins["artifact_copy_pins"]) == pins["copy_set_digest"], "COPY_SET_DIGEST_INVALID", "digest mismatch")
    _assert(pins["custody_audit_entry_ref_token"].startswith("r3audit:"), "AUDIT_TOKEN_INVALID", "r3audit")
    top_ref = pins["custody_audit_entry_ref_token"]
    _assert(all(row["custody_audit_entry_ref_token"] == top_ref for row in pins["artifact_copy_pins"]),
            "ARTIFACT_PINS_CUSTODY_AUDIT_IDENTITY_SPLIT", "all copies must name the same custody audit fact")
    _assert(top_ref in ctx.custody_audit_raw_by_ref, "ARTIFACT_PINS_AUDIT_RAW_CONTEXT_MISSING", top_ref)
    audit_raw = ctx.custody_audit_raw_by_ref[top_ref]
    _assert(sha256_hex(audit_raw) == pins["audit_entry_sha256"] and len(audit_raw) == pins["audit_entry_byte_length"],
            "ARTIFACT_PINS_AUDIT_RAW_PIN_MISMATCH", top_ref)
    audit_record = parse_canonical_audit_raw(audit_raw, top_ref)
    validate_audit(audit_record, context={
        "context_version": ctx.context_version, "now": ctx.now, "previous_audit": ctx.previous_audit,
        "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id,
        "expected_lineage_id": ctx.expected_lineage_id,
    })
    validate_rsa3072_spki(pins["owner_wrap_public_key_der_spki_b64url"])
    _assert(pins["owner_wrap_key_id"] == sha256_hex(validate_rsa3072_spki(pins["owner_wrap_public_key_der_spki_b64url"])),
            "ARTIFACT_PINS_WRAP_KEY_ID_MISMATCH", "wrap key id")
    _assert(audit_record["audit_action"] == "BACKUP_CREATED" and audit_record["backup_fact_id"] == next(
        row["manifest_ref_token"].split(":")[1] for row in pins["artifact_copy_pins"]),
        "ARTIFACT_PINS_AUDIT_BACKUP_BINDING_INVALID", "audit must pin the same backup fact")
    _assert(audit_record["copy_set_digest"] == pins["copy_set_digest"] and audit_record["artifact_copy_pins"] == pins["artifact_copy_pins"],
            "ARTIFACT_PINS_AUDIT_COPY_SET_MISMATCH", "audit copy pins")
    _assert(audit_record["owner_admin_key_id"] == pins["owner_admin_key_id"], "ARTIFACT_PINS_ADMIN_ID_MISMATCH", "admin")
    lineage_ref = pins["lineage_entry_ref_token"]
    _assert(lineage_ref in ctx.lineage_raw_by_ref, "ARTIFACT_PINS_LINEAGE_RAW_CONTEXT_MISSING", lineage_ref)
    lineage_raw = ctx.lineage_raw_by_ref[lineage_ref]
    _assert(len(lineage_raw) == pins["lineage_entry_byte_length"] and sha256_hex(lineage_raw) == pins["lineage_entry_sha256"],
            "ARTIFACT_PINS_LINEAGE_RAW_PIN_MISMATCH", lineage_ref)
    lineage = parse_json(lineage_raw)
    _assert(previous_raw_canonical(lineage, lineage_raw), "ARTIFACT_PINS_LINEAGE_RAW_NOT_CANONICAL", lineage_ref)
    validate_lineage_entry_v043(lineage, context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_lineage_entry": None if lineage["backup_rotation_generation"] == 1 else ctx.previous_lineage_entry,
        "previous_manifest_raw": ctx.previous_manifest_raw,
        "prior_lineage_entries": () if lineage["backup_rotation_generation"] == 1 else ctx.prior_lineage_entries,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id})
    _assert(lineage["backup_lineage_id"] == lineage_ref.split(":")[1]
            and lineage["backup_fact_id"] == lineage_ref.split(":")[2],
            "ARTIFACT_PINS_LINEAGE_IDENTITY_MISMATCH", lineage_ref)
    facts = {row["manifest_ref_token"].split(":")[1] for row in pins["artifact_copy_pins"]}
    _assert(len(facts) == 1 and next(iter(facts)) == lineage["backup_fact_id"],
            "ARTIFACT_PINS_COPY_FACT_SPLIT", "copies and lineage must name one backup fact")

def validate_registry(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_registry")
    ctx = _ctx(context, keys=("now",))
    _assert(ctx.now is not None, "REGISTRY_CURRENT_TIME_CONTEXT_REQUIRED", "now")
    validate_primitive_fields(record)
    _assert(verify_synthetic_domain(record, "registry_signature_b64url", "adbflow.trust.owner_backup_registry.admin.v1"),
            "REGISTRY_SIGNATURE_INVALID", "synthetic owner-admin signature/domain")
    _assert(record["configured_at"] <= ctx.now, "REGISTRY_CONFIGURED_IN_FUTURE", record["configured_at"])
    _assert(record["source_binding_digest"] == registry_source_binding(record), "REGISTRY_SOURCE_BINDING_INVALID", "digest")
    ids = [entry["anchor_id"] for entry in record["entries"]]
    _assert(len(ids) == len(set(ids)), "REGISTRY_ANCHOR_DUPLICATE", "anchor ids unique")
    active: dict[str, list[dict[str, Any]]] = {}
    for entry in record["entries"]:
        _assert(entry["anchor_binding_digest"] == anchor_binding_digest(entry), "ANCHOR_BINDING_INVALID", entry["anchor_id"])
        _assert(entry["active_from"] < entry["active_until"], "REGISTRY_WINDOW_INVALID", entry["anchor_id"])
        if entry["status"] == "ACTIVE":
            _assert(entry["active_from"] <= ctx.now < entry["active_until"], "REGISTRY_NOT_ACTIVE", entry["anchor_id"])
            active.setdefault(entry["anchor_kind"], []).append(entry)
    _assert(all(len(active.get(kind, [])) == 1 for kind in ("ISSUER", "BACKUP_SOURCE", "OWNER_ADMIN", "WRAP_KEY")),
            "REGISTRY_ACTIVE_ROLE_COUNT_INVALID", "one active per role")
    admin = active["OWNER_ADMIN"][0]; source = active["BACKUP_SOURCE"][0]; wrap = active["WRAP_KEY"][0]
    _assert(admin["owner_admin_key_id"] == sha256_hex(validate_ec_p256_spki(admin["owner_admin_key_der_spki_b64url"])),
            "REGISTRY_ADMIN_KEY_ID_DERIVATION_MISMATCH", admin["anchor_id"])
    _assert(source["owner_source_key_id"] == sha256_hex(validate_ec_p256_spki(source["owner_source_key_der_spki_b64url"])),
            "REGISTRY_SOURCE_KEY_ID_DERIVATION_MISMATCH", source["anchor_id"])
    _assert(wrap["owner_wrap_key_id"] == sha256_hex(validate_rsa3072_spki(wrap["owner_wrap_public_key_der_spki_b64url"])),
            "REGISTRY_WRAP_KEY_ID_DERIVATION_MISMATCH", wrap["anchor_id"])
    _assert(record["owner_admin_key_id"] == admin["owner_admin_key_id"], "REGISTRY_ADMIN_KEY_MISMATCH", "key id")
    _assert(record["owner_admin_public_key_der_spki_b64url"] == admin["owner_admin_key_der_spki_b64url"], "REGISTRY_ADMIN_SPKI_MISMATCH", "SPKI")
    material = [(admin["owner_admin_key_id"], admin["owner_admin_key_der_spki_b64url"]),
                (source["owner_source_key_id"], source["owner_source_key_der_spki_b64url"]),
                (wrap["owner_wrap_key_id"], wrap["owner_wrap_public_key_der_spki_b64url"])]
    _assert(len({x[0] for x in material}) == 3 and len({x[1] for x in material}) == 3, "REGISTRY_KEY_MATERIAL_REUSED", "pairwise distinct")

def validate_wrapped_payload(record: dict[str, Any]) -> None:
    check_schema(record, "owner_trusted_backup_wrapped_payload")
    validate_primitive_fields(record)
    _assert(record["archive_fact_id"] == record["backup_fact_id"], "WRAPPED_ARCHIVE_FACT_MISMATCH", "archive alias")
    nonce = strict_b64url_decode(record["nonce_b64url"], 12)
    dek = strict_b64url_decode(record["wrapped_dek_b64url"], 384)
    cipher = strict_b64url_decode(record["ciphertext_b64url"])
    tag = strict_b64url_decode(record["tag_b64url"], 16)
    _assert(len(nonce) == 12 and len(dek) == 384 and len(tag) == 16, "WRAPPED_COMPONENT_LENGTH_INVALID", "component length")
    _assert(len(cipher) == record["logical_payload_byte_length"], "CIPHERTEXT_LENGTH_MISMATCH", "GCM ciphertext excludes tag")

def validate_audit(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_custody_audit_entry")
    ctx = _ctx(context, keys=("now", "previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id"))
    _assert(ctx.expected_source_anchor_id is not None, "AUDIT_TRUSTED_SOURCE_ANCHOR_CONTEXT_REQUIRED", "expected_source_anchor_id")
    _assert(ctx.expected_owner_admin_key_id is not None, "AUDIT_TRUSTED_ADMIN_CONTEXT_REQUIRED", "expected_owner_admin_key_id")
    validate_primitive_fields(record)
    _assert(verify_synthetic_domain(record, "owner_admin_signature_b64url", "adbflow.owner_trusted_backup.custody_audit_entry.v1"),
            "AUDIT_SIGNATURE_INVALID", "synthetic owner-admin signature/domain")
    _assert(record["appended_at"] <= ctx.now, "AUDIT_APPENDED_IN_FUTURE", record["appended_at"])
    _assert(record["owner_source_anchor_id"] == ctx.expected_source_anchor_id, "AUDIT_SOURCE_ANCHOR_OWNERSHIP_MISMATCH", record["owner_source_anchor_id"])
    _assert(record["owner_admin_key_id"] == ctx.expected_owner_admin_key_id, "AUDIT_ADMIN_KEY_OWNERSHIP_MISMATCH", record["owner_admin_key_id"])
    if ctx.expected_lineage_id is not None and "backup_lineage_id" in record:
        _assert(record["backup_lineage_id"] == ctx.expected_lineage_id, "AUDIT_LINEAGE_OWNERSHIP_MISMATCH", record["backup_lineage_id"])
    seq = record["audit_sequence"]
    has_prev = record["previous_audit_entry_ref_token"] is not None and record["previous_audit_entry_sha256"] is not None
    _assert((seq == 1 and not has_prev) or (seq > 1 and has_prev), "AUDIT_SEQUENCE_PREVIOUS_MISMATCH", str(seq))
    if seq == 1:
        _assert(record["previous_audit_entry_ref_token"] is None and record["previous_audit_entry_sha256"] is None, "AUDIT_GENESIS_PREVIOUS_MUST_BE_NULL", "seq 1")
    if seq == 1:
        _assert(ctx.previous_audit is None, "AUDIT_GENESIS_UNEXPECTED_PREVIOUS_CONTEXT", "sequence 1 requires previous_audit=None")
    else:
        _assert(ctx.previous_audit is not None, "AUDIT_PREVIOUS_CONTEXT_REQUIRED", "sequence > 1 requires actual previous record+raw")
    if ctx.previous_audit is not None:
        previous = ctx.previous_audit
        _assert(isinstance(previous, tuple) and len(previous) == 2 and isinstance(previous[1], bytes),
                "AUDIT_PREVIOUS_CONTEXT_INVALID", "must be (record, raw_bytes)")
        prev, raw = previous
        _assert(previous_raw_canonical(prev, raw), "AUDIT_PREVIOUS_RAW_NOT_CANONICAL", "previous raw must be canonical V1")
        _assert(prev["owner_source_anchor_id"] == record["owner_source_anchor_id"], "AUDIT_CROSS_ROOT_SPLICE", "previous anchor differs")
        _assert(prev["owner_admin_key_id"] == record["owner_admin_key_id"], "AUDIT_CROSS_ADMIN_SPLICE", "previous admin differs")
        _assert(prev["appended_at"] <= record["appended_at"], "AUDIT_TIME_REGRESSION", "appended_at regressed")
        if "backup_lineage_id" in prev and "backup_lineage_id" in record:
            _assert(prev["backup_lineage_id"] == record["backup_lineage_id"], "AUDIT_CROSS_LINEAGE_SPLICE", "previous lineage differs")
        _assert(seq == prev["audit_sequence"] + 1, "AUDIT_SEQUENCE_GAP", "must be consecutive")
        _assert(record["previous_audit_entry_ref_token"] == "r3audit:" + prev["audit_entry_id"], "AUDIT_PREVIOUS_REF_MISMATCH", "ref")
        _assert(record["previous_audit_entry_sha256"] == sha256_hex(raw), "AUDIT_PREVIOUS_SHA_MISMATCH", "sha")
    if record["audit_action"] == "BACKUP_CREATED":
        _assert(ctx.expected_lineage_id is not None and record["backup_lineage_id"] == ctx.expected_lineage_id,
                "AUDIT_LINEAGE_OWNERSHIP_MISMATCH", "backup lineage context")
        validate_copy_pins(record["artifact_copy_pins"])
        _assert(record["archive_fact_id"] == record["backup_fact_id"], "AUDIT_ARCHIVE_FACT_MISMATCH", "archive alias")
        _assert(copy_set_digest(record["artifact_copy_pins"]) == record["copy_set_digest"], "AUDIT_COPY_SET_INVALID", "digest")
        _assert(all(row["custody_audit_entry_ref_token"] == "r3audit:" + record["audit_entry_id"] for row in record["artifact_copy_pins"]),
                "AUDIT_BACKUP_COPY_REF_MISMATCH", "copy pins must name this audit")
    elif record["audit_action"] == "RETIREMENT_RECORDED":
        token = record["retirement_record_ref_token"]
        _assert(token == "r3retire:" + record["retirement_id"], "AUDIT_RETIREMENT_REF_MISMATCH", token)
        _assert(token in ctx.raw_by_ref, "AUDIT_RETIREMENT_RAW_CONTEXT_MISSING", token)
        raw = ctx.raw_by_ref[token]
        retired = parse_json(raw)
        _assert(len(raw) == record["retirement_record_byte_length"] and sha256_hex(raw) == record["retirement_record_sha256"],
                "AUDIT_RETIREMENT_RAW_PIN_MISMATCH", token)
        _assert(previous_raw_canonical(retired, raw) and retired.get("retirement_id") == record["retirement_id"],
                "AUDIT_RETIREMENT_RAW_IDENTITY_MISMATCH", token)
    elif record["audit_action"] == "RECOVERY_RECORDED":
        token = record["recovery_record_ref_token"]
        _assert(token == "r3recovery:" + record["recovery_id"], "AUDIT_RECOVERY_REF_MISMATCH", token)
        _assert(token in ctx.raw_by_ref, "AUDIT_RECOVERY_RAW_CONTEXT_MISSING", token)
        raw = ctx.raw_by_ref[token]
        recovered = parse_json(raw)
        _assert(len(raw) == record["recovery_record_byte_length"] and sha256_hex(raw) == record["recovery_record_sha256"],
                "AUDIT_RECOVERY_RAW_PIN_MISMATCH", token)
        _assert(previous_raw_canonical(recovered, raw) and recovered.get("recovery_id") == record["recovery_id"],
                "AUDIT_RECOVERY_RAW_IDENTITY_MISMATCH", token)

def previous_raw_canonical(record: dict[str, Any], raw: bytes) -> bool:
    try:
        return parse_json(raw) == record and canonical_v1_bytes(record) == raw
    except ValidationFailure:
        return False

def parse_canonical_audit_raw(raw: bytes, ref: str, *, code: str = "AUDIT_RAW_NOT_CANONICAL_V1") -> dict[str, Any]:
    """Parse a custody-audit raw only when the exact bytes equal canonical V1."""
    record = parse_json(raw)
    _assert(previous_raw_canonical(record, raw), code, ref)
    return record

def validate_authorization(decision: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(decision, "owner_pre_r1_authorization_decision")
    ctx = _ctx(context, keys=("now",)); _assert(ctx.now is not None, "DECISION_CURRENT_TIME_CONTEXT_REQUIRED", "now")
    validate_primitive_fields(decision)
    _assert(decision["issued_at"] < decision["expires_at"], "DECISION_WINDOW_INVALID", "issued < expires")
    _assert(decision["issued_at"] <= ctx.now < decision["expires_at"], "DECISION_NOT_IN_WINDOW", "now outside window")

def validate_copy_and_replay(previous_raw: bytes | None, current_raw: bytes, *, code: str = "CONSUMPTION_CONFLICT") -> None:
    if previous_raw is not None:
        _assert(previous_raw == current_raw, code, "exclusive-create replay accepts exact raw only")

def validate_logical_payload(record: dict[str, Any]) -> None:
    check_schema(record, "owner_trusted_backup_logical_payload"); validate_primitive_fields(record)
    kind = "PRE_R1_KEY_UPGRADE" if "key_material_b64url" in record else "LEGACY_90C_MIGRATION"
    _assert(record["backup_purpose"] == kind, "LOGICAL_PAYLOAD_PURPOSE_VARIANT_MISMATCH", record["backup_purpose"])
    if kind == "PRE_R1_KEY_UPGRADE":
        _assert("legacy_raw_b64url" not in record, "LOGICAL_PAYLOAD_VARIANT_FIELDS_MIXED", "legacy raw in pre-r1")
        raw = strict_b64url_decode(record["key_material_b64url"], 32); digest = sha256_hex(raw)
        _assert(record["key_sha256"] == digest, "LOGICAL_PAYLOAD_KEY_SHA_MISMATCH", "key_sha256")
        _assert(record["subject_original_sha256"] == digest and record["subject_original_byte_length"] == 32,
                "LOGICAL_PAYLOAD_SUBJECT_PIN_MISMATCH", "pre-r1 subject pins must bind exact K")
    else:
        _assert(not ({"key_material_b64url", "key_sha256", "key_byte_length"} & set(record)),
                "LOGICAL_PAYLOAD_LEGACY_CARRIES_KEY_FIELDS", "legacy branch forbids K fields")
        raw = strict_b64url_decode(record["legacy_raw_b64url"])
        _assert(record["subject_original_sha256"] == sha256_hex(raw) and record["subject_original_byte_length"] == len(raw),
                "LOGICAL_PAYLOAD_SUBJECT_PIN_MISMATCH", "legacy subject pins")

def validate_nonce_ledger(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_authorization_nonce_ledger_entry")
    ctx = _ctx(context, keys=("previous_nonce_ledger", "nonce_ledger_chain", "cross_ledger_fingerprints"))
    validate_primitive_fields(record); seq = record["ledger_sequence"]; prefix = list(ctx.nonce_ledger_chain); previous = ctx.previous_nonce_ledger
    if seq == 1:
        _assert(previous is None and prefix == [], "NONCE_LEDGER_GENESIS_CONTEXT_INVALID", "sequence 1 requires empty chain")
        _assert(record["previous_ledger_entry_path"] is None and record["previous_ledger_entry_sha256"] is None, "NONCE_LEDGER_GENESIS_PREVIOUS_MISMATCH", "sequence 1 previous null")
    else:
        _assert(previous is not None and len(prefix) == seq - 1, "NONCE_LEDGER_CHAIN_CONTEXT_MISSING", "actual contiguous prefix required")
        _assert(prefix[-1] == previous, "NONCE_LEDGER_PREVIOUS_NOT_CHAIN_TAIL", "previous must equal chain tail")
        for index, (item, raw) in enumerate(prefix, 1):
            _assert(item.get("ledger_sequence") == index and previous_raw_canonical(item, raw), "NONCE_LEDGER_CHAIN_ENTRY_INVALID", str(index))
            if index > 1:
                prev_item, prev_raw = prefix[index - 2]
                _assert(item.get("previous_ledger_entry_path") == f"owner-authorization/nonces/{prev_item['decision_nonce_sha256']}.json" and item.get("previous_ledger_entry_sha256") == sha256_hex(prev_raw), "NONCE_LEDGER_CHAIN_LINK_INVALID", str(index))
        prev_record, prev_raw = previous
        _assert(seq == prev_record["ledger_sequence"] + 1, "NONCE_LEDGER_SEQUENCE_GAP", str(seq))
        _assert(record["previous_ledger_entry_path"] == f"owner-authorization/nonces/{prev_record['decision_nonce_sha256']}.json", "NONCE_LEDGER_PREVIOUS_PATH_INVALID", record["previous_ledger_entry_path"])
        _assert(record["previous_ledger_entry_sha256"] == sha256_hex(prev_raw), "NONCE_LEDGER_PREVIOUS_SHA_MISMATCH", "before-image raw SHA")
    seen = {item["nonce_fingerprint"] for item, _ in prefix}
    _assert(record["nonce_fingerprint"] not in seen and record["nonce_fingerprint"] not in ctx.cross_ledger_fingerprints, "NONCE_LEDGER_FINGERPRINT_REPLAY", record["nonce_fingerprint"])
    all_seqs = [item["ledger_sequence"] for item, _ in prefix] + [seq]; _assert(all_seqs == list(range(1, seq + 1)), "NONCE_LEDGER_SEQUENCE_CHAIN_INVALID", str(all_seqs))

def validate_state_use(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "authorization_decision_use_record"); validate_primitive_fields(record)
    ctx = _ctx(context, keys=("now","owner_decision","authorization_evidence","journal","owner_trust_registry","epoch_state","epoch_pin","existing_state_use_raw"))
    _assert(ctx.now is not None, "STATE_USE_CURRENT_TIME_CONTEXT_REQUIRED", "now")
    for name in ("owner_decision","authorization_evidence","journal","owner_trust_registry"):
        pair=getattr(ctx,name); _assert(isinstance(pair,tuple) and len(pair)==2 and isinstance(pair[0],dict) and isinstance(pair[1],bytes),"STATE_USE_BOUND_RECORD_CONTEXT_INVALID",name)
        _assert(previous_raw_canonical(pair[0],pair[1]),"STATE_USE_BOUND_RAW_NOT_CANONICAL",name)
    decision,decision_raw=ctx.owner_decision; auth,auth_raw=ctx.authorization_evidence; journal,journal_raw=ctx.journal; registry,registry_raw=ctx.owner_trust_registry
    validate_authorization(decision,context={"context_version":ctx.context_version,"now":ctx.now})
    token=decision_token_sha(decision); _assert(token==record["authorization_decision_token_sha256"],"STATE_USE_DECISION_TOKEN_MISMATCH","token must derive from signed bound decision")
    for key in ("authorization_decision_id","actor_binding_digest","state_root_binding_digest","installation_binding_digest","owner_admin_key_id"):
        _assert(record[key]==decision[key],"STATE_USE_DECISION_BINDING_MISMATCH",key)
    check_schema(auth,"local_operator_authorization_evidence"); validate_primitive_fields(auth)
    _assert(auth["authorization_decision_token_sha256"]==token and auth["authorization_decision_ref_token"]=="r3auth:"+decision["authorization_decision_id"],"STATE_USE_AUTH_EVIDENCE_DECISION_MISMATCH","auth decision binding")
    for key in ("actor_binding_digest","state_root_binding_digest"):
        _assert(auth[key]==decision[key]==record[key],"STATE_USE_AUTH_EVIDENCE_ACTOR_ROOT_MISMATCH",key)
    _assert(auth["authorization_record_id"]==record["authorization_record_id"],"STATE_USE_AUTH_RECORD_ID_MISMATCH","authorization_record_id")
    _assert(journal.get("record_type")=="protected_pre_r1_key_upgrade_journal" and journal.get("contract_id")=="adbflow-phase1-v2-hardened-r3","STATE_USE_JOURNAL_RECORD_TYPE_INVALID","journal")
    _assert(record["journal_id"]==journal["journal_id"] and journal["authorization_decision_token_sha256"]==token and journal["actor_binding_digest"]==record["actor_binding_digest"] and journal["state_root_binding_digest"]==record["state_root_binding_digest"] and journal["installation_binding_digest"]==record["installation_binding_digest"],"STATE_USE_JOURNAL_BINDING_MISMATCH","journal identity")
    validate_registry(registry,context={"context_version":ctx.context_version,"now":ctx.now})
    _assert(record["owner_trust_registry_id"]==registry["registry_id"] and record["owner_trust_registry_sha256"]==sha256_hex(registry_raw),"STATE_USE_REGISTRY_RAW_PIN_MISMATCH","registry id/raw SHA")
    _assert(record["owner_admin_key_id"]==registry["owner_admin_key_id"],"STATE_USE_ADMIN_KEY_REGISTRY_MISMATCH","admin key")
    _assert(record["authority_epoch_state"]==ctx.epoch_state==journal["epoch_state"] and record["authority_epoch_pin"]==ctx.epoch_pin==journal["epoch_pin"],"STATE_USE_EPOCH_BINDING_MISMATCH","epoch")
    _assert(decision["issued_at"]<=record["used_at"]<=ctx.now<decision["expires_at"],"STATE_USE_CURRENT_TIME_WINDOW_INVALID","used_at must lie in bound decision/current window")
    if ctx.existing_state_use_raw is not None: _assert(ctx.existing_state_use_raw == canonical_v1_bytes(record), "CONSUMPTION_CONFLICT", "state use exclusive-create accepts exact raw only")

def validate_trust_consumption(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "trust_consumption_record"); ctx = _ctx(context, keys=("subject_raw_by_ref", "existing_consumption_raw")); validate_primitive_fields(record)
    _assert("authorization_evidence_byte_length" not in record, "OLD_AUTH_LENGTH_ALIAS_FORBIDDEN", "authorization_evidence_byte_length")
    subject = ctx.subject_raw_by_ref.get(record["subject_id"]); _assert(subject is not None, "CONSUMPTION_SUBJECT_RAW_CONTEXT_MISSING", record["subject_id"])
    _assert(len(subject) == record["subject_raw_byte_length"] and sha256_hex(subject) == record["subject_raw_sha256"], "CONSUMPTION_SUBJECT_PIN_MISMATCH", record["subject_id"])
    subject_obj = parse_json(subject); expected_subject = subject_obj.get("record_type") if isinstance(subject_obj, dict) else None
    expected_record_type = {"PRE_R1_KEY_UPGRADE_PROOF": "pre_r1_key_upgrade_proof", "MIGRATION_BACKUP_EVIDENCE": "migration_backup_evidence"}[record["subject_kind"]]
    _assert(expected_subject == expected_record_type, "CONSUMPTION_SUBJECT_KIND_MISMATCH", str(expected_subject))
    _assert(record["rollback_releases_consumption"] is False, "CONSUMPTION_RELEASE_FORBIDDEN", "rollback never releases")
    if ctx.existing_consumption_raw is not None: _assert(ctx.existing_consumption_raw == canonical_v1_bytes(record), "CONSUMPTION_CONFLICT", "same subject path accepts exact raw only")

PHASE_ORDER = ["PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED", "CONSUMPTION_WRITE_PENDING", "CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"]
ROLLBACK_ORDER = ["ROLLBACK_PLAN_PERSISTED", "ROLLBACK_VERIFIER_ABSENT_VERIFIED", "ROLLBACK_FACTS_VERIFIED"]

def validate_journal(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "protected_pre_r1_key_upgrade_journal"); ctx = _ctx(context, keys=("previous_journal_raw", "observed_journal_outputs", "now", "custody_audit_raw_by_ref")); _assert(ctx.now is not None, "JOURNAL_CURRENT_TIME_CONTEXT_REQUIRED", "now"); validate_primitive_fields(record)
    validate_artifact_pins(record["artifact_pins"], context={"context_version": ctx.context_version, "custody_audit_raw_by_ref": ctx.custody_audit_raw_by_ref, "context_version": ctx.context_version, "now": ctx.now, "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id, "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id})
    expected_roles = ["AUTH_KEY", "AUTHORITY_VERIFIER", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"]
    _assert([row["output_role"] for row in record["planned_old_outputs"]] == expected_roles, "JOURNAL_OLD_ROLE_ORDER_INVALID", "roles"); _assert([row["output_role"] for row in record["planned_new_outputs"]] == expected_roles, "JOURNAL_NEW_ROLE_ORDER_INVALID", "roles")
    _assert(len(ctx.observed_journal_outputs) == 4 and tuple(row.get("output_role") for row in ctx.observed_journal_outputs) == tuple(expected_roles), "JOURNAL_OBSERVED_OUTPUTS_CONTEXT_INVALID", "four ordered raw observations required")
    _assert(list(ctx.observed_journal_outputs) == record["planned_new_outputs"], "JOURNAL_OBSERVED_PLAN_MISMATCH", "actual raw pins must equal planned new outputs")
    revision = record["revision"]; previous_raw = ctx.previous_journal_raw
    if revision == 1:
        _assert(previous_raw is None and record["previous_journal_pin"] is None, "JOURNAL_PREVIOUS_MISMATCH", "revision 1/null"); _assert(record["phase"] == "PREPARED_ACL_ENFORCED", "JOURNAL_INITIAL_PHASE_INVALID", record["phase"])
    else:
        _assert(previous_raw is not None, "JOURNAL_PREVIOUS_RAW_CONTEXT_REQUIRED", "revision > 1"); previous = parse_json(previous_raw); _assert(previous_raw_canonical(previous, previous_raw), "JOURNAL_PREVIOUS_RAW_NOT_CANONICAL", "previous")
        pin = record["previous_journal_pin"]; _assert(pin is not None, "JOURNAL_PREVIOUS_PIN_MISSING", "revision"); _assert(pin["journal_id"] == record["journal_id"] == previous["journal_id"] and pin["revision"] == revision - 1 == previous["revision"], "JOURNAL_PREVIOUS_ID_REVISION_MISMATCH", "chain")
        _assert(pin["raw_byte_length"] == len(previous_raw) and pin["raw_sha256"] == sha256_hex(previous_raw), "JOURNAL_PREVIOUS_RAW_PIN_MISMATCH", "previous raw"); _assert(previous["phase"] not in {"COMPLETED", "ROLLED_BACK"}, "JOURNAL_TERMINAL_REOPEN_FORBIDDEN", previous["phase"])
        if previous["phase"] != "ROLLBACK_REQUIRED" and record["phase"]=="ROLLBACK_REQUIRED":
            _assert(previous["phase"] in {"CONSUMPTION_AUTHORED","COMMITMENT_WRITE_PENDING"} and previous["consumption_binding_state"]=="CONSUMPTION_AUTHORED" and record["rollback_step"]=="ROLLBACK_PLAN_PERSISTED","JOURNAL_ROLLBACK_ENTRY_INVALID",f"{previous['phase']}->ROLLBACK_REQUIRED")
            _assert(previous["observed_verifier_byte_length"] is None and previous["observed_verifier_sha256"] is None,"JOURNAL_ROLLBACK_VERIFIER_MUST_BE_ABSENT","cannot rollback after verifier visible")
        elif previous["phase"] != "ROLLBACK_REQUIRED": _assert(record["phase"] in PHASE_ORDER and PHASE_ORDER.index(record["phase"]) == PHASE_ORDER.index(previous["phase"]) + 1, "JOURNAL_PHASE_TRANSITION_INVALID", f"{previous['phase']}->{record['phase']}")
        else: _assert(record["phase"] == "ROLLED_BACK" and record["rollback_step"] == "ROLLBACK_FACTS_VERIFIED", "JOURNAL_ROLLBACK_TERMINAL_INVALID", record["rollback_step"])
    authored = record["consumption_binding_state"] == "CONSUMPTION_AUTHORED"
    if record["phase"] in {"CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED", "ROLLBACK_REQUIRED", "ROLLED_BACK"}: _assert(authored, "JOURNAL_AUTHORED_CONSUMPTION_REQUIRED", record["phase"])
    if record["phase"] == "ROLLED_BACK": _assert(record["rollback_step"] == "ROLLBACK_FACTS_VERIFIED" and authored, "JOURNAL_ROLLED_BACK_FACTS_INVALID", "terminal rollback")
    elif record["phase"] != "ROLLBACK_REQUIRED": _assert(record["rollback_step"] == "NONE", "JOURNAL_ROLLBACK_STEP_OUTSIDE_ROLLBACK", record["rollback_step"])

def validate_protected_result(record: dict[str, Any]) -> None:
    check_schema(record,"protected_result"); validate_primitive_fields(record)
    reason=record["reason_code"]; actual=(record["result_state"],record["exit_code"],record["verified"],record["verified_scope"],record["write_dispatched"],record["observed_transition"],record["recovery_required"],record["idempotent_replay"])
    if reason=="IDEMPOTENT_OK": allowed={("IDEMPOTENT_TERMINAL",0,v,"KEY_VERIFIER" if v else "NONE",False,False,False,True) for v in (True,False)}
    elif reason in EXECUTION_FAILURES: allowed={("FAIL",30,None,"NONE",False,False,False,False),("FAIL",30,None,"NONE",True,False,False,False),("FAIL",30,None,"NONE",True,True,False,False)}
    else: allowed={FROZEN_REASON_TABLE[reason]}
    _assert(actual in allowed,"PROTECTED_RESULT_TUPLE_NOT_ALLOWED",f"{reason}:{actual}")
    if "key_material_changed" in record: _assert(record["key_material_changed"] is False,"PROTECTED_KEY_MATERIAL_CHANGED","r3 proof does not change K")

FROZEN_REASON_TABLE={
 "OK":("COMPLETED",0,True,"KEY_VERIFIER",True,True,False,False),"ROLLBACK_OK":("ROLLED_BACK",0,None,"NONE",True,True,False,False),
 "INVALID_REQUEST":("NOT_RUN",40,None,"NONE",False,False,False,False),"MODE_NOT_ALLOWED":("FAIL",30,None,"NONE",False,False,False,False),
 "BACKUP_SOURCE_NOT_FOUND":("FAIL",30,None,"NONE",False,False,False,False),"BACKUP_SOURCE_AMBIGUOUS":("FAIL",30,None,"NONE",False,False,False,False),
 "BACKUP_VERIFICATION_FAILED":("FAIL",30,None,"NONE",False,False,False,False),"OWNER_TRUST_CONFIGURATION_INVALID":("FAIL",30,None,"NONE",False,False,False,False),
 "STATE_INTEGRITY_FAILURE":("FAIL",30,None,"NONE",False,False,False,False),"CONSUMPTION_CONFLICT":("FAIL",30,None,"NONE",False,False,False,False),
 "ROLLBACK_NOT_ALLOWED":("FAIL",30,None,"NONE",False,False,False,False),"RECOVERY_REQUIRED":("FAIL",30,None,"NONE",False,False,True,False),
 "INTERNAL_ERROR":("FAIL",30,None,"NONE",False,False,False,False)}
EXECUTION_FAILURES={"BACKUP_VERIFICATION_FAILED","STATE_INTEGRITY_FAILURE","INTERNAL_ERROR"}

def validate_lineage_entry(record:dict[str,Any],*,context:ValidationContext|dict[str,Any]|None=None)->None:
    check_schema(record,"owner_backup_lineage_entry"); validate_primitive_fields(record)
    ctx=_ctx(context,keys=("previous_lineage_entry","previous_manifest_raw"))
    gen=record["backup_rotation_generation"]
    if gen==1:
        _assert(ctx.previous_lineage_entry is None and ctx.previous_manifest_raw is None,"LINEAGE_GEN1_PREVIOUS_CONTEXT_MUST_BE_NULL","authoritative initial generation has no predecessor")
        _assert(record["previous_backup_fact_id"] is None and record["previous_backup_manifest_sha256"] is None,"LINEAGE_GEN1_PREVIOUS_MUST_BE_NULL","generation 1")
    else:
        _assert(ctx.previous_lineage_entry is not None and ctx.previous_manifest_raw is not None,"LINEAGE_PREVIOUS_RECORD_AND_MANIFEST_CONTEXT_REQUIRED",str(gen))
        previous_pair=ctx.previous_lineage_entry
        _assert(isinstance(previous_pair,tuple) and len(previous_pair)==2 and isinstance(previous_pair[1],bytes),"LINEAGE_PREVIOUS_CONTEXT_INVALID","record+raw")
        previous,previous_raw=previous_pair
        _assert(previous_raw_canonical(previous,previous_raw),"LINEAGE_PREVIOUS_RAW_NOT_CANONICAL","previous raw")
        check_schema(previous,"owner_backup_lineage_entry")
        _assert(previous["backup_lineage_id"]==record["backup_lineage_id"],"LINEAGE_PREVIOUS_CROSS_LINEAGE","same lineage")
        _assert(previous["backup_rotation_generation"]==gen-1,"LINEAGE_GENERATION_GAP","previous generation must be current-1")
        _assert(record["previous_backup_fact_id"]==previous["backup_fact_id"],"LINEAGE_PREVIOUS_FACT_MISMATCH","previous fact")
        manifest_raw=ctx.previous_manifest_raw
        _assert(len(manifest_raw)==previous["manifest_byte_length"] and sha256_hex(manifest_raw)==previous["manifest_sha256"]==record["previous_backup_manifest_sha256"],"LINEAGE_PREVIOUS_MANIFEST_RAW_MISMATCH","previous manifest raw/SHA")
        _assert(previous["manifest_sha256"]!=record["manifest_sha256"],"LINEAGE_MANIFEST_NOT_NEW","rotation must pin a distinct manifest")
    _assert(record["owner_admin_key_id"]==ctx.expected_owner_admin_key_id or ctx.expected_owner_admin_key_id is None,"LINEAGE_OWNER_ADMIN_CONTEXT_MISMATCH","admin")

def validate_record(record: Any, record_type: str, *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, record_type)
    if record_type == "owner_trusted_backup_logical_payload": validate_logical_payload(record); return
    validate_primitive_fields(record)
    if record_type == "owner_trusted_backup_registry": validate_registry(record, context=context)
    elif record_type == "owner_trusted_backup_wrapped_payload": validate_wrapped_payload(record)
    elif record_type == "artifact_pins": validate_artifact_pins(record, context=context)
    elif record_type == "owner_trusted_backup_custody_audit_entry": validate_audit(record, context=context)
    elif record_type == "owner_backup_key_custody_evidence": _assert(record["issued_at"] < record["valid_until"], "CUSTODY_WINDOW_INVALID", "issued_at < valid_until")
    elif record_type == "owner_pre_r1_authorization_decision": validate_authorization(record, context=context)
    elif record_type == "owner_authorization_nonce_ledger_entry": validate_nonce_ledger(record, context=context)
    elif record_type == "authorization_decision_use_record": validate_state_use(record, context=context)
    elif record_type == "trust_consumption_record": validate_trust_consumption(record, context=context)
    elif record_type == "protected_pre_r1_key_upgrade_journal": validate_journal(record, context=context)
    elif record_type == "protected_result": validate_protected_result(record)
    elif record_type == "owner_backup_lineage_entry": validate_lineage_entry(record,context=context)
    elif record_type == "owner_backup_recovery_nonce_ledger_entry":
        ctx=_ctx(context,keys=("cross_ledger_fingerprints","existing_recovery_claim_raw","recovery_record","prior_lineage_entries")); _assert(isinstance(ctx.recovery_record,tuple) and len(ctx.recovery_record)==2 and ctx.recovery_record[0].get("recovery_id")==record["recovery_id"] and ctx.recovery_record[0].get("new_backup_fact_id")==record["new_backup_fact_id"] and ctx.recovery_record[0].get("prior_backup_fact_id")==record["prior_backup_fact_id"] and ctx.recovery_record[0].get("new_backup_rotation_generation")==record["new_backup_rotation_generation"],"RECOVERY_CLAIM_RECORD_PAIR_MISMATCH","pair"); same=[p[0] for p in ctx.prior_lineage_entries if p[0].get("backup_lineage_id")==record["new_backup_lineage_id"]]; _assert(record["new_backup_rotation_generation"]==(max(p["backup_rotation_generation"] for p in same)+1 if same else 1),"RECOVERY_LINEAGE_GENERATION_NOT_AUTHORITATIVE_MAX_PLUS_ONE","max"); _assert(record["prior_backup_fact_id"] != record["new_backup_fact_id"], "RECOVERY_FACT_REUSE", "new fact required"); _assert(record["nonce_fingerprint"] not in ctx.cross_ledger_fingerprints, "NONCE_LEDGER_FINGERPRINT_REPLAY", "cross-ledger recovery fingerprint repeated")
        if ctx.existing_recovery_claim_raw is not None: _assert(ctx.existing_recovery_claim_raw==canonical_v1_bytes(record),"CONSUMPTION_CONFLICT","same nonce path exact raw only")
    elif record_type == "owner_trusted_backup_recovery_record":
        ctx=_ctx(context,keys=("now","cross_ledger_fingerprints")); _assert(ctx.now is not None,"RECOVERY_TIME_CONTEXT_REQUIRED","now"); _assert(record["prior_backup_fact_id"] != record["new_backup_fact_id"], "RECOVERY_FACT_REUSE", "new fact required"); _assert(record["recovery_authorization_nonce_sha256"] == recovery_nonce_sha(record["recovery_authorization_nonce"]), "RECOVERY_NONCE_SHA_INVALID", "sha"); _assert(nonce_fingerprint(record["recovery_authorization_nonce"]) not in ctx.cross_ledger_fingerprints,"NONCE_LEDGER_FINGERPRINT_REPLAY","recovery nonce reused in authorization ledger"); _assert(record["authorized_at"] <= ctx.now,"RECOVERY_TIME_ORDER_INVALID","authorized_at > now")
    elif record_type in {"owner_trusted_backup_manifest", "owner_trusted_backup_creation_receipt"}:
        gen=record["backup_rotation_generation"]; prev=record["previous_backup_fact_id"] is not None and record["previous_backup_manifest_sha256"] is not None; _assert((gen==1 and not prev) or (gen>1 and prev),"LINEAGE_PREVIOUS_GENERATION_MISMATCH",str(gen))
        if record_type=="owner_trusted_backup_creation_receipt": mapping={"PRE_R1_KEY_UPGRADE":"PRE_R1_KEY_WITHOUT_VERIFIER","LEGACY_90C_MIGRATION":"LEGACY_90C_MIGRATION"}; _assert(record["subject_kind"]==mapping[record["backup_purpose"]],"RECEIPT_PURPOSE_SUBJECT_KIND_MISMATCH",record["backup_purpose"])
        if "artifact_copy_pins" in record: _assert(copy_set_digest(record["artifact_copy_pins"])==record["copy_set_digest"],"COPY_SET_DIGEST_INVALID","digest"); _assert(all(row["custody_audit_entry_ref_token"]==record["artifact_copy_pins"][0]["custody_audit_entry_ref_token"] for row in record["artifact_copy_pins"]),"COPY_CUSTODY_AUDIT_IDENTITY_SPLIT","copies disagree")
    elif record_type == "owner_trusted_backup_retirement_record":
        ctx=_ctx(context,keys=("now","fact_copy_ids","prior_retire")); _assert(ctx.now is not None,"RETIREMENT_TIME_CONTEXT_REQUIRED","now"); _assert(record["recorded_at"] >= record["retention_not_before"] and ctx.now >= record["retention_not_before"], "RETIREMENT_BEFORE_RETENTION", "retention")
        if record["action"]=="DESTROY_COPY": _assert(record["copy_id"] in ctx.fact_copy_ids and ctx.prior_retire,"RETIREMENT_DESTROY_COPY_AUTHORITY_INVALID","copy membership/prior retire")
    elif record_type == "pre_r1_key_upgrade_proof":
        _assert("authorization_evidence_byte_length" not in record,"OLD_AUTH_LENGTH_ALIAS_FORBIDDEN","authorization_evidence_byte_length"); _assert(record["source_snapshot_at"] <= record["verified_at"] < record["not_after"],"PROOF_TIME_ORDER_INVALID","cutoff"); validate_artifact_pins(record["artifact_pins"],context=context)
    elif record_type=="migration_backup_evidence":
        _assert("authorization_evidence_byte_length" not in record and "authorization_evidence_sha256" not in record,"OLD_AUTH_ALIAS_FORBIDDEN","legacy authorization names")
        validate_artifact_pins(record["artifact_pins"],context=context)

def validate_canonical_raw(raw: bytes, record_type: str, *, context: ValidationContext | dict[str, Any] | None = None) -> dict[str, Any]:
    record = parse_json(raw)
    _assert(canonical_v1_bytes(record) == raw, "CANONICAL_V1_MISMATCH", "raw bytes are not canonical V1")
    validate_record(record, record_type, context=context)
    return record

# ---------------------------------------------------------------------------
# v0.4.3 closed semantic rules.  These functions are the branches reached by
# validate_record; older helper names remain importable for supporting tests.
# ---------------------------------------------------------------------------

def _bound_pair(pair: tuple[dict[str, Any], bytes], name: str) -> tuple[dict[str, Any], bytes]:
    _assert(isinstance(pair, tuple) and len(pair) == 2 and isinstance(pair[0], dict) and isinstance(pair[1], bytes),
            "VERIFICATION_CONTEXT_BOUND_RECORD_INVALID", name)
    _assert(previous_raw_canonical(pair[0], pair[1]), "VERIFICATION_CONTEXT_BOUND_RAW_NOT_CANONICAL", name)
    return pair

def validate_authorization_v043(decision: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(decision, "owner_pre_r1_authorization_decision")
    ctx = _ctx(context, keys=("now",))
    validate_primitive_fields(decision)
    _assert(decision["issued_at"] < decision["expires_at"], "DECISION_WINDOW_INVALID", "issued < expires")
    _assert(verify_synthetic_domain(decision, "owner_admin_signature_b64url", "adbflow.owner_backup.authorization_decision.v1"),
            "DECISION_SIGNATURE_INVALID", "synthetic owner-admin signature/domain")
    _assert(decision["issued_at"] <= ctx.now < decision["expires_at"], "DECISION_NOT_IN_WINDOW", "now outside window")

def validate_local_auth_evidence_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "local_operator_authorization_evidence")
    ctx = _ctx(context, keys=("now", "owner_decision", "owner_trust_registry"))
    validate_primitive_fields(record)
    decision, _ = _bound_pair(ctx.owner_decision, "owner_decision")
    registry, registry_raw = _bound_pair(ctx.owner_trust_registry, "owner_trust_registry")
    validate_authorization_v043(decision, context={"context_version": ctx.context_version, "now": ctx.now})
    validate_registry(registry, context={"context_version": ctx.context_version, "now": ctx.now})
    token = decision_token_sha(decision)
    _assert(record["authorization_decision_token_sha256"] == token, "AUTH_EVIDENCE_DECISION_TOKEN_MISMATCH", "decision token")
    _assert(record["authorization_decision_ref_token"] == "r3auth:" + decision["authorization_decision_id"],
            "AUTH_EVIDENCE_DECISION_REF_MISMATCH", "decision ref")
    for key in ("actor_binding_digest", "state_root_binding_digest"):
        _assert(record[key] == decision[key], "AUTH_EVIDENCE_DECISION_BINDING_MISMATCH", key)
    _assert(record["authorization_record_id"] != decision["authorization_decision_id"], "AUTH_EVIDENCE_ID_REUSES_DECISION_ID", "distinct record id")
    _assert(record["trust_anchor_registry_id"] == registry["registry_id"]
            and record["trust_anchor_registry_byte_length"] == len(registry_raw)
            and record["trust_anchor_registry_sha256"] == sha256_hex(registry_raw),
            "AUTH_EVIDENCE_REGISTRY_PIN_MISMATCH", "registry raw pin")
    issuers = [entry for entry in registry["entries"] if entry.get("anchor_kind") == "ISSUER" and entry.get("status") == "ACTIVE"]
    _assert(len(issuers) == 1 and record["actor_trust_anchor_id"] == issuers[0]["anchor_id"],
            "AUTH_EVIDENCE_ISSUER_ANCHOR_MISMATCH", record["actor_trust_anchor_id"])
    _assert(decision["issued_at"] <= record["issued_at"] <= ctx.now < decision["expires_at"],
            "AUTH_EVIDENCE_TIME_WINDOW_INVALID", record["issued_at"])

def validate_state_use_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "authorization_decision_use_record")
    ctx = _ctx(context, keys=("now", "owner_decision", "authorization_evidence", "journal", "owner_trust_registry",
                              "epoch_state", "epoch_pin", "existing_state_use_raw"))
    validate_primitive_fields(record)
    decision, _ = _bound_pair(ctx.owner_decision, "owner_decision")
    auth, auth_raw = _bound_pair(ctx.authorization_evidence, "authorization_evidence")
    journal, _ = _bound_pair(ctx.journal, "journal")
    registry, registry_raw = _bound_pair(ctx.owner_trust_registry, "owner_trust_registry")
    validate_authorization_v043(decision, context={"context_version": ctx.context_version, "now": ctx.now})
    validate_local_auth_evidence_v043(auth, context={"context_version": ctx.context_version, "now": ctx.now,
        "owner_decision": (decision, canonical_v1_bytes(decision)), "owner_trust_registry": (registry, registry_raw)})
    validate_registry(registry, context={"context_version": ctx.context_version, "now": ctx.now})
    check_schema(journal, "protected_pre_r1_key_upgrade_journal")
    validate_primitive_fields(journal)
    token = decision_token_sha(decision)
    _assert(record["authorization_decision_token_sha256"] == token, "STATE_USE_DECISION_TOKEN_MISMATCH", "decision token")
    for key in ("authorization_decision_id", "actor_binding_digest", "state_root_binding_digest", "installation_binding_digest", "owner_admin_key_id"):
        _assert(record[key] == decision[key], "STATE_USE_DECISION_BINDING_MISMATCH", key)
    _assert(auth["authorization_decision_token_sha256"] == token
            and auth["authorization_decision_ref_token"] == "r3auth:" + decision["authorization_decision_id"]
            and auth["authorization_record_id"] == record["authorization_record_id"],
            "STATE_USE_AUTH_EVIDENCE_DECISION_MISMATCH", "auth decision binding")
    _assert(auth["actor_binding_digest"] == record["actor_binding_digest"] and auth["state_root_binding_digest"] == record["state_root_binding_digest"],
            "STATE_USE_AUTH_EVIDENCE_ACTOR_ROOT_MISMATCH", "auth/record identity")
    _assert(journal["record_type"] == "protected_pre_r1_key_upgrade_journal" and journal["contract_id"] == "adbflow-phase1-v2-hardened-r3",
            "STATE_USE_JOURNAL_RECORD_TYPE_INVALID", "journal")
    _assert(record["journal_id"] == journal["journal_id"]
            and journal["authorization_decision_token_sha256"] == token
            and journal["authorization_evidence_record_sha256"] == sha256_hex(auth_raw)
            and journal["authorization_evidence_record_byte_length"] == len(auth_raw)
            and journal["actor_binding_digest"] == record["actor_binding_digest"]
            and journal["state_root_binding_digest"] == record["state_root_binding_digest"]
            and journal["installation_binding_digest"] == record["installation_binding_digest"],
            "STATE_USE_JOURNAL_BINDING_MISMATCH", "journal identity/auth bindings")
    _assert(record["owner_trust_registry_id"] == registry["registry_id"]
            and record["owner_trust_registry_sha256"] == sha256_hex(registry_raw)
            and record["owner_admin_key_id"] == registry["owner_admin_key_id"],
            "STATE_USE_REGISTRY_RAW_PIN_MISMATCH", "registry id/raw/admin")
    _assert(record["authority_epoch_state"] == ctx.epoch_state == journal["epoch_state"]
            and record["authority_epoch_pin"] == ctx.epoch_pin == journal["epoch_pin"],
            "STATE_USE_EPOCH_BINDING_MISMATCH", "epoch")
    _assert(decision["issued_at"] <= journal["created_at"] <= record["used_at"] <= ctx.now < decision["expires_at"],
            "STATE_USE_CURRENT_TIME_WINDOW_INVALID", "used_at must lie in bound decision/current window")
    if ctx.existing_state_use_raw is not None:
        _assert(ctx.existing_state_use_raw == canonical_v1_bytes(record), "CONSUMPTION_CONFLICT", "state use exclusive-create accepts exact raw only")

def validate_nonce_ledger_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_authorization_nonce_ledger_entry")
    ctx = _ctx(context, keys=("previous_nonce_ledger", "nonce_ledger_chain", "cross_ledger_fingerprints"))
    validate_primitive_fields(record)
    seq = record["ledger_sequence"]
    prefix = list(ctx.nonce_ledger_chain)
    previous = ctx.previous_nonce_ledger
    _assert(verify_synthetic_domain(record, "owner_admin_signature_b64url", "adbflow.owner_backup.authorization_nonce_ledger_entry.v1"),
            "NONCE_LEDGER_SIGNATURE_INVALID", "signature/domain")
    if seq == 1:
        _assert(previous is None and prefix == [], "NONCE_LEDGER_GENESIS_CONTEXT_INVALID", "sequence 1 requires empty chain")
        _assert(record["previous_ledger_entry_path"] is None and record["previous_ledger_entry_sha256"] is None,
                "NONCE_LEDGER_GENESIS_PREVIOUS_MISMATCH", "sequence 1 previous null")
    else:
        _assert(previous is not None and len(prefix) == seq - 1, "NONCE_LEDGER_CHAIN_CONTEXT_MISSING", "actual contiguous prefix required")
        _assert(prefix[-1] == previous, "NONCE_LEDGER_PREVIOUS_NOT_CHAIN_TAIL", "previous must equal chain tail")
        for index, (item, raw) in enumerate(prefix, 1):
            check_schema(item, "owner_authorization_nonce_ledger_entry")
            _assert(item.get("ledger_sequence") == index and previous_raw_canonical(item, raw),
                    "NONCE_LEDGER_CHAIN_ENTRY_INVALID", str(index))
            _assert(verify_synthetic_domain(item, "owner_admin_signature_b64url", "adbflow.owner_backup.authorization_nonce_ledger_entry.v1"),
                    "NONCE_LEDGER_CHAIN_SIGNATURE_INVALID", str(index))
            if index > 1:
                prev_item, prev_raw = prefix[index - 2]
                _assert(item.get("previous_ledger_entry_path") == f"owner-authorization/nonces/{prev_item['decision_nonce_sha256']}.json"
                        and item.get("previous_ledger_entry_sha256") == sha256_hex(prev_raw),
                        "NONCE_LEDGER_CHAIN_LINK_INVALID", str(index))
        prev_record, prev_raw = previous
        _assert(seq == prev_record["ledger_sequence"] + 1, "NONCE_LEDGER_SEQUENCE_GAP", str(seq))
        _assert(record["previous_ledger_entry_path"] == f"owner-authorization/nonces/{prev_record['decision_nonce_sha256']}.json",
                "NONCE_LEDGER_PREVIOUS_PATH_INVALID", record["previous_ledger_entry_path"])
        _assert(record["previous_ledger_entry_sha256"] == sha256_hex(prev_raw), "NONCE_LEDGER_PREVIOUS_SHA_MISMATCH", "before-image raw SHA")
    fingers = [item["nonce_fingerprint"] for item, _ in prefix] + [record["nonce_fingerprint"]]
    _assert(len(set(fingers)) == len(fingers) and record["nonce_fingerprint"] not in ctx.cross_ledger_fingerprints,
            "NONCE_LEDGER_FINGERPRINT_REPLAY", record["nonce_fingerprint"])
    decisions = {item["authorization_decision_id"] for item, _ in prefix} | {record["authorization_decision_id"]}
    _assert(len(decisions) == len(prefix) + 1, "NONCE_LEDGER_DECISION_REPLAY", "decision id repeated")

PHASE_FORWARD = ["PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED", "CONSUMPTION_WRITE_PENDING",
                 "CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"]

def validate_journal_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "protected_pre_r1_key_upgrade_journal")
    ctx = _ctx(context, keys=("now", "previous_journal_raw", "observed_journal_outputs", "custody_audit_raw_by_ref",
                              "lineage_raw_by_ref", "previous_audit", "expected_source_anchor_id",
                              "expected_owner_admin_key_id", "expected_lineage_id", "previous_lineage_entry",
                              "previous_manifest_raw", "prior_lineage_entries", "owner_trust_registry"))
    validate_primitive_fields(record)
    validate_artifact_pins(record["artifact_pins"], context={"context_version": ctx.context_version,
        "now": ctx.now, "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id,
        "custody_audit_raw_by_ref": ctx.custody_audit_raw_by_ref, "lineage_raw_by_ref": ctx.lineage_raw_by_ref,
        "previous_lineage_entry": ctx.previous_lineage_entry, "previous_manifest_raw": ctx.previous_manifest_raw,
        "prior_lineage_entries": ctx.prior_lineage_entries})
    registry, registry_raw = _bound_pair(ctx.owner_trust_registry, "owner_trust_registry")
    validate_registry(registry, context={"context_version": ctx.context_version, "now": ctx.now})
    _assert(record["owner_trust_registry_id"] == registry["registry_id"]
            and record["owner_trust_registry_byte_length"] == len(registry_raw)
            and record["owner_trust_registry_sha256"] == sha256_hex(registry_raw),
            "JOURNAL_REGISTRY_RAW_PIN_MISMATCH", "registry")
    _assert(record["artifact_pins"]["owner_admin_key_id"] == registry["owner_admin_key_id"],
            "JOURNAL_ARTIFACT_ADMIN_BINDING_MISMATCH", "artifact pins")
    expected_roles = ["AUTH_KEY", "AUTHORITY_VERIFIER", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"]
    _assert([row["output_role"] for row in record["planned_old_outputs"]] == expected_roles, "JOURNAL_OLD_ROLE_ORDER_INVALID", "roles")
    _assert([row["output_role"] for row in record["planned_new_outputs"]] == expected_roles, "JOURNAL_NEW_ROLE_ORDER_INVALID", "roles")
    _assert(len(ctx.observed_journal_outputs) == 4 and [row.get("output_role") for row in ctx.observed_journal_outputs] == expected_roles,
            "JOURNAL_OBSERVED_OUTPUTS_CONTEXT_INVALID", "four ordered raw observations required")
    _assert(list(ctx.observed_journal_outputs) == record["planned_new_outputs"], "JOURNAL_OBSERVED_PLAN_MISMATCH", "actual raw pins must equal planned new outputs")
    _assert(record["created_at"] <= record["updated_at"] <= ctx.now, "JOURNAL_TIME_ORDER_INVALID", "created <= updated <= now")
    _assert(record["journal_revision_ref"].startswith(f"auth/journal-revisions/{record['journal_id']}/{record['revision']}-"),
            "JOURNAL_REVISION_REF_MISMATCH", record["journal_revision_ref"])
    revision = record["revision"]
    previous_raw = ctx.previous_journal_raw
    if revision == 1:
        _assert(previous_raw is None and record["previous_journal_pin"] is None, "JOURNAL_PREVIOUS_MISMATCH", "revision 1/null")
        _assert(record["phase"] == "PREPARED_ACL_ENFORCED", "JOURNAL_INITIAL_PHASE_INVALID", record["phase"])
    else:
        _assert(previous_raw is not None, "JOURNAL_PREVIOUS_RAW_CONTEXT_REQUIRED", "revision > 1")
        previous = parse_json(previous_raw)
        _assert(previous_raw_canonical(previous, previous_raw), "JOURNAL_PREVIOUS_RAW_NOT_CANONICAL", "previous")
        check_schema(previous, "protected_pre_r1_key_upgrade_journal")
        pin = record["previous_journal_pin"]
        _assert(pin is not None and pin["journal_id"] == record["journal_id"] == previous["journal_id"]
                and pin["revision"] == revision - 1 == previous["revision"],
                "JOURNAL_PREVIOUS_ID_REVISION_MISMATCH", "chain")
        _assert(pin["raw_byte_length"] == len(previous_raw) and pin["raw_sha256"] == sha256_hex(previous_raw),
                "JOURNAL_PREVIOUS_RAW_PIN_MISMATCH", "previous raw")
        _assert(pin["journal_revision_ref"] == previous["journal_revision_ref"], "JOURNAL_PREVIOUS_REVISION_REF_MISMATCH", "previous ref")
        _assert(record["created_at"] == previous["created_at"] and previous["updated_at"] <= record["updated_at"],
                "JOURNAL_REVISION_TIME_REGRESSION", "created fixed; updated monotonic")
        _assert(previous["phase"] not in {"COMPLETED", "ROLLED_BACK"}, "JOURNAL_TERMINAL_REOPEN_FORBIDDEN", previous["phase"])
        previous_phase, current_phase = previous["phase"], record["phase"]
        if previous_phase == "ROLLBACK_REQUIRED":
            if previous["rollback_step"] == "ROLLBACK_PLAN_PERSISTED":
                _assert(current_phase == "ROLLBACK_REQUIRED" and record["rollback_step"] == "ROLLBACK_VERIFIER_ABSENT_VERIFIED",
                        "JOURNAL_ROLLBACK_SEQUENCE_INVALID", f"{previous['rollback_step']}->{record['rollback_step']}")
            elif previous["rollback_step"] == "ROLLBACK_VERIFIER_ABSENT_VERIFIED":
                _assert(current_phase == "ROLLED_BACK" and record["rollback_step"] == "ROLLBACK_FACTS_VERIFIED",
                        "JOURNAL_ROLLBACK_SEQUENCE_INVALID", f"{previous['rollback_step']}->{record['rollback_step']}")
            else:
                fail("JOURNAL_ROLLBACK_TERMINAL_REOPEN_FORBIDDEN", previous["rollback_step"])
        elif current_phase == "ROLLBACK_REQUIRED":
            _assert(previous_phase in {"CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING"}
                    and previous["consumption_binding_state"] == "CONSUMPTION_AUTHORED"
                    and record["rollback_step"] == "ROLLBACK_PLAN_PERSISTED",
                    "JOURNAL_ROLLBACK_ENTRY_INVALID", f"{previous_phase}->{current_phase}")
            _assert(previous["observed_verifier_byte_length"] is None and previous["observed_verifier_sha256"] is None,
                    "JOURNAL_ROLLBACK_VERIFIER_MUST_BE_ABSENT", "cannot rollback after verifier visible")
        else:
            _assert(current_phase in PHASE_FORWARD and PHASE_FORWARD.index(current_phase) == PHASE_FORWARD.index(previous_phase) + 1,
                    "JOURNAL_PHASE_TRANSITION_INVALID", f"{previous_phase}->{current_phase}")
            _assert(record["rollback_step"] == "NONE", "JOURNAL_ROLLBACK_STEP_OUTSIDE_ROLLBACK", record["rollback_step"])
    phase = record["phase"]
    if phase in {"PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED"}:
        expected_binding = "PLANNED_BEFORE_CONSUMPTION"
    elif phase == "CONSUMPTION_WRITE_PENDING":
        expected_binding = "CONSUMPTION_WRITE_PENDING"
    else:
        expected_binding = "CONSUMPTION_AUTHORED"
    _assert(record["consumption_binding_state"] == expected_binding, "JOURNAL_CONSUMPTION_STATE_PHASE_MISMATCH",
            f"{phase}:{record['consumption_binding_state']}")
    authored = expected_binding == "CONSUMPTION_AUTHORED"
    if authored:
        _assert(record["authored_consumption_event_id"] == record["planned_consumption_event_id"]
                and record["authored_consumption_ref"] == record["planned_consumption_ref"]
                and record["authored_consumption_byte_length"] == record["planned_consumption_byte_length"]
                and record["authored_consumption_sha256"] == record["planned_consumption_sha256"]
                and record["backup_consumed_at"] is not None and record["created_at"] <= record["backup_consumed_at"] <= record["updated_at"],
                "JOURNAL_AUTHORED_CONSUMPTION_BINDING_MISMATCH", "authored == planned pins")
    if phase in {"VERIFIER_VERIFIED", "COMPLETED"}:
        _assert(record["observed_verifier_byte_length"] == record["planned_verifier_byte_length"]
                and record["observed_verifier_sha256"] == record["planned_verifier_sha256"],
                "JOURNAL_OBSERVED_VERIFIER_PIN_MISMATCH", phase)
    else:
        _assert(record["observed_verifier_byte_length"] is None and record["observed_verifier_sha256"] is None,
                "JOURNAL_VERIFIER_PRESENT_BEFORE_VISIBLE_PHASE", phase)
    _assert(record["observed_key_sha256"] in {None, record["key_sha256"]}, "JOURNAL_OBSERVED_KEY_MISMATCH", "observed key")
    if phase == "ROLLBACK_REQUIRED":
        _assert(record["rollback_step"] in {"ROLLBACK_PLAN_PERSISTED", "ROLLBACK_VERIFIER_ABSENT_VERIFIED"},
                "JOURNAL_ROLLBACK_REQUIRED_STEP_INVALID", record["rollback_step"])
    elif phase == "ROLLED_BACK":
        _assert(record["rollback_step"] == "ROLLBACK_FACTS_VERIFIED" and authored, "JOURNAL_ROLLED_BACK_FACTS_INVALID", "terminal rollback")
    else:
        _assert(record["rollback_step"] == "NONE", "JOURNAL_ROLLBACK_STEP_OUTSIDE_ROLLBACK", record["rollback_step"])

def _validate_lineage_prefix(entries: tuple[tuple[dict[str, Any], bytes], ...], lineage_id: str, expected_len: int,
                             expected_admin: str) -> dict[str, Any] | None:
    _assert(isinstance(entries, tuple) and len(entries) == expected_len, "LINEAGE_AUTHORITATIVE_PREFIX_LENGTH_INVALID", str(expected_len))
    previous: dict[str, Any] | None = None
    facts: set[str] = set()
    manifests: set[str] = set()
    for generation, (entry, raw) in enumerate(entries, 1):
        check_schema(entry, "owner_backup_lineage_entry")
        _assert(previous_raw_canonical(entry, raw), "LINEAGE_AUTHORITATIVE_PREFIX_RAW_NOT_CANONICAL", str(generation))
        _assert(entry["backup_rotation_generation"] == generation, "LINEAGE_AUTHORITATIVE_PREFIX_GENERATION_GAP", str(generation))
        _assert(entry["backup_lineage_id"] == lineage_id, "LINEAGE_AUTHORITATIVE_PREFIX_CROSS_LINEAGE", str(generation))
        _assert(entry["owner_admin_key_id"] == expected_admin, "LINEAGE_AUTHORITATIVE_PREFIX_ADMIN_MISMATCH", str(generation))
        _assert(verify_synthetic_domain(entry, "owner_admin_signature_b64url", "adbflow.owner_backup.lineage_entry.v1"),
                "LINEAGE_AUTHORITATIVE_PREFIX_SIGNATURE_INVALID", str(generation))
        if generation == 1:
            _assert(entry["previous_backup_fact_id"] is None and entry["previous_backup_manifest_sha256"] is None,
                    "LINEAGE_GEN1_PREVIOUS_MUST_BE_NULL", "generation 1")
        else:
            _assert(previous is not None and entry["previous_backup_fact_id"] == previous["backup_fact_id"]
                    and entry["previous_backup_manifest_sha256"] == previous["manifest_sha256"],
                    "LINEAGE_AUTHORITATIVE_PREFIX_LINK_INVALID", str(generation))
        _assert(entry["backup_fact_id"] not in facts and entry["manifest_sha256"] not in manifests,
                "LINEAGE_AUTHORITATIVE_PREFIX_REUSE", str(generation))
        facts.add(entry["backup_fact_id"]); manifests.add(entry["manifest_sha256"]); previous = entry
    return previous

def validate_lineage_entry_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_backup_lineage_entry")
    ctx = _ctx(context, keys=("now", "previous_lineage_entry", "previous_manifest_raw", "prior_lineage_entries",
                              "expected_owner_admin_key_id"))
    validate_primitive_fields(record)
    _assert(verify_synthetic_domain(record, "owner_admin_signature_b64url", "adbflow.owner_backup.lineage_entry.v1"),
            "LINEAGE_SIGNATURE_INVALID", "synthetic owner-admin signature/domain")
    _assert(record["owner_admin_key_id"] == ctx.expected_owner_admin_key_id, "LINEAGE_OWNER_ADMIN_CONTEXT_MISMATCH", "admin")
    _assert(record["recorded_at"] <= ctx.now, "LINEAGE_RECORDED_IN_FUTURE", record["recorded_at"])
    gen = record["backup_rotation_generation"]
    prefix = ctx.prior_lineage_entries
    if gen == 1:
        _assert(ctx.previous_lineage_entry is None and ctx.previous_manifest_raw is None and prefix == (),
                "LINEAGE_GEN1_PREVIOUS_CONTEXT_MUST_BE_NULL", "authoritative initial generation has no predecessor")
        _assert(record["previous_backup_fact_id"] is None and record["previous_backup_manifest_sha256"] is None,
                "LINEAGE_GEN1_PREVIOUS_MUST_BE_NULL", "generation 1")
        _validate_lineage_prefix((), record["backup_lineage_id"], 0, ctx.expected_owner_admin_key_id)
    else:
        _assert(ctx.previous_lineage_entry is not None and ctx.previous_manifest_raw is not None,
                "LINEAGE_PREVIOUS_RECORD_AND_MANIFEST_CONTEXT_REQUIRED", str(gen))
        previous, previous_raw = _bound_pair(ctx.previous_lineage_entry, "previous_lineage_entry")
        tail = _validate_lineage_prefix(prefix, record["backup_lineage_id"], gen - 1, ctx.expected_owner_admin_key_id)
        _assert(tail == previous and prefix[-1] == ctx.previous_lineage_entry, "LINEAGE_PREVIOUS_NOT_AUTHORITATIVE_MAX",
                "previous context must equal authoritative prefix tail")
        manifest_raw = ctx.previous_manifest_raw
        _assert(len(manifest_raw) == previous["manifest_byte_length"]
                and sha256_hex(manifest_raw) == previous["manifest_sha256"] == record["previous_backup_manifest_sha256"],
                "LINEAGE_PREVIOUS_MANIFEST_RAW_MISMATCH", "previous manifest raw/SHA")
        _assert(record["previous_backup_fact_id"] == previous["backup_fact_id"], "LINEAGE_PREVIOUS_FACT_MISMATCH", "previous fact")
        _assert(record["manifest_sha256"] != previous["manifest_sha256"], "LINEAGE_MANIFEST_NOT_NEW", "rotation must pin a distinct manifest")
        _assert(record["backup_fact_id"] not in {entry["backup_fact_id"] for entry, _ in prefix}, "LINEAGE_FACT_REUSE", "new fact required")

def validate_custody_evidence_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_backup_key_custody_evidence")
    _ctx(context, keys=())
    validate_primitive_fields(record)
    _assert(record["issued_at"] < record["valid_until"], "CUSTODY_WINDOW_INVALID", "issued_at < valid_until")
    _assert(record["key_id"] == record["public_key_der_spki_sha256"], "CUSTODY_KEY_ID_DIGEST_MISMATCH", "key id binds SPKI SHA")
    profiles = {"OWNER_ADMIN": {"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"},
                "BACKUP_SOURCE": {"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"},
                "WRAP_KEY": {"WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"}}
    _assert(record["provider_profile"] in profiles[record["key_role"]], "CUSTODY_PROFILE_ROLE_MISMATCH", record["provider_profile"])
    if record["provider"] == "WINDOWS_CNG_NONEXPORTABLE":
        _assert(record["provider_profile"].startswith("WINDOWS_CNG_") and record["provider_attestation_type"] == "WINDOWS_CNG_NONEXPORTABLE_POLICY",
                "CUSTODY_PROVIDER_PROFILE_MISMATCH", "CNG profile/attestation")
    else:
        _assert(record["provider_profile"] == "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1" and record["provider_attestation_type"] == "APPROVED_SERVICE_ATTESTATION",
                "CUSTODY_PROVIDER_PROFILE_MISMATCH", "equivalent service profile/attestation")

def validate_durability_observation_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "durability_observation")
    _ctx(context, keys=())
    validate_primitive_fields(record)
    _assert(is_uuid(record["copy_id"]) and record["volume_or_medium_token"].startswith("r3vol:"), "DURABILITY_IDENTITY_INVALID", "copy/volume")
    _assert(record["medium_profile"] == "OWNER_APPROVED_WRAPPED_MEDIUM_V1", "DURABILITY_MEDIUM_PROFILE_INVALID", record["medium_profile"])
    _assert(is_hex64(record["reopen_read_sha256"]) and type(record["reopen_read_byte_length"]) is int,
            "DURABILITY_REOPEN_PIN_INVALID", "reopen length/SHA")

def validate_artifact_copy_pin_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "artifact_copy_pin")
    _ctx(context, keys=())
    validate_primitive_fields(record)
    cid = record["copy_id"]
    for role, field in (("manifest", "manifest_ref_token"), ("creation-receipt", "creation_receipt_ref_token"),
                        ("stored-payload", "stored_payload_ref_token"), ("audit-entry", "copy_audit_entry_ref_token")):
        token = record[field]
        _assert(token.startswith("r3backup-copy:") and token.endswith(":" + cid + ":" + role),
                "ARTIFACT_COPY_TOKEN_ID_MISMATCH", token)
    _assert(record["custody_audit_entry_ref_token"].startswith("r3audit:"), "ARTIFACT_COPY_AUDIT_TOKEN_INVALID", "r3audit")
    _assert(type(record["stored_payload_byte_length"]) is int and record["stored_payload_byte_length"] > 0,
            "ARTIFACT_COPY_PAYLOAD_LENGTH_INVALID", "positive stored payload length")
    _assert(is_hex64(record["stored_payload_sha256"]), "ARTIFACT_COPY_PAYLOAD_SHA_INVALID", "payload SHA")

def validate_compiled_pin_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_compiled_pin")
    ctx = _ctx(context, keys=("now", "owner_trust_registry"))
    validate_primitive_fields(record)
    registry, registry_raw = _bound_pair(ctx.owner_trust_registry, "owner_trust_registry")
    validate_registry(registry, context={"context_version": ctx.context_version, "now": ctx.now})
    _assert(record["owner_trust_registry_id"] == registry["registry_id"]
            and record["owner_trust_registry_byte_length"] == len(registry_raw)
            and record["owner_trust_registry_sha256"] == sha256_hex(registry_raw),
            "COMPILED_PIN_REGISTRY_RAW_PIN_MISMATCH", "registry")
    active = {entry["anchor_kind"]: entry for entry in registry["entries"] if entry.get("status") == "ACTIVE"}
    source, admin, wrap = active["BACKUP_SOURCE"], active["OWNER_ADMIN"], active["WRAP_KEY"]
    _assert(record["owner_admin_key_id"] == admin["owner_admin_key_id"]
            and record["owner_admin_public_key_der_spki_b64url"] == admin["owner_admin_key_der_spki_b64url"],
            "COMPILED_PIN_ADMIN_BINDING_MISMATCH", "admin")
    _assert(record["owner_wrap_key_id"] == wrap["owner_wrap_key_id"]
            and record["owner_wrap_public_key_der_spki_b64url"] == wrap["owner_wrap_public_key_der_spki_b64url"],
            "COMPILED_PIN_WRAP_BINDING_MISMATCH", "wrap")
    _assert(record["allowed_purposes"] == ["LEGACY_90C_MIGRATION", "PRE_R1_KEY_UPGRADE"], "COMPILED_PIN_ALLOWED_PURPOSES_INVALID", "exact ascending")
    validate_t_relroot(record["owner_backup_source_fixed_relative_root"])
    source_rows = record["allowed_source_anchors"]; wrap_rows = record["allowed_wrap_keys"]; volumes = record["allowed_copy_volume_tokens"]
    _assert(source_rows == sorted(source_rows, key=lambda row: row["anchor_id"].encode("utf-8")) and len({row["anchor_id"] for row in source_rows}) == len(source_rows),
            "COMPILED_PIN_SOURCE_ANCHORS_NOT_SORTED_UNIQUE", "source anchors")
    _assert(wrap_rows == sorted(wrap_rows, key=lambda row: row["anchor_id"].encode("utf-8")) and len({row["anchor_id"] for row in wrap_rows}) == len(wrap_rows),
            "COMPILED_PIN_WRAP_ANCHORS_NOT_SORTED_UNIQUE", "wrap anchors")
    _assert(volumes == sorted(volumes) and len(set(volumes)) == len(volumes), "COMPILED_PIN_VOLUMES_NOT_SORTED_UNIQUE", "volumes")
    _assert({"anchor_id": source["anchor_id"], "anchor_binding_digest": source["anchor_binding_digest"],
             "owner_source_key_id": source["owner_source_key_id"]} in source_rows,
            "COMPILED_PIN_ACTIVE_SOURCE_MISSING", source["anchor_id"])
    _assert({"anchor_id": wrap["anchor_id"], "anchor_binding_digest": wrap["anchor_binding_digest"],
             "owner_wrap_key_id": wrap["owner_wrap_key_id"], "owner_wrap_public_key_der_spki_b64url": wrap["owner_wrap_public_key_der_spki_b64url"],
             "key_protection_profile": wrap["key_protection_profile"]} in wrap_rows,
            "COMPILED_PIN_ACTIVE_WRAP_MISSING", wrap["anchor_id"])
    _assert(not (set(record) & C05) and record["owner_recovery_policy"] == "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1",
            "COMPILED_PIN_RECOVERY_POLICY_INVALID", "C05")

def validate_build_input_manifest_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_backup_build_input_manifest")
    _ctx(context, keys=())
    validate_primitive_fields(record)
    rows = record["source_tree_inventory"]
    paths = [row["relative_path"] for row in rows]
    _assert(paths == sorted(paths, key=lambda item: item.encode("utf-8")) and len(set(paths)) == len(paths),
            "BUILD_INPUT_INVENTORY_NOT_SORTED_UNIQUE", "source inventory")
    for path in paths:
        _assert(path and not path.startswith(("/", "\\")) and "\\" not in path and ":" not in path
                and all(part not in {"", ".", ".."} for part in path.split("/")),
                "BUILD_INPUT_INVENTORY_PATH_INVALID", path)
    _assert(is_hex64(record["pin_core_sha256"]) and is_hex64(record["generated_pin_module_sha256"])
            and is_hex64(record["wheel_sha256"]),
            "BUILD_INPUT_PIN_DIGEST_INVALID", "digest")

def _validate_backup_copy_rows(rows: list[dict[str, Any]], *, fact_id: str, payload_length: int,
                               payload_sha256: str, audit_token: str, receipt_id: str | None = None) -> None:
    validate_copy_pins(rows)
    _assert(all(row["custody_audit_entry_ref_token"] == audit_token for row in rows), "COPY_CUSTODY_AUDIT_IDENTITY_SPLIT", "copies disagree")
    _assert(all(row["stored_payload_byte_length"] == payload_length and row["stored_payload_sha256"] == payload_sha256 for row in rows),
            "COPY_STORED_PAYLOAD_PIN_MISMATCH", "copy payload length/SHA")
    for row in rows:
        _assert(row["manifest_ref_token"].startswith(f"r3backup-copy:{fact_id}:"), "COPY_MANIFEST_FACT_MISMATCH", row["manifest_ref_token"])
        _assert(row["creation_receipt_ref_token"].startswith(f"r3backup-copy:{fact_id}:"), "COPY_RECEIPT_FACT_MISMATCH", row["creation_receipt_ref_token"])
        _assert(row["stored_payload_ref_token"].startswith(f"r3backup-copy:{fact_id}:"), "COPY_PAYLOAD_FACT_MISMATCH", row["stored_payload_ref_token"])
        _assert(row["copy_audit_entry_ref_token"].startswith(f"r3backup-copy:{fact_id}:"), "COPY_AUDIT_FACT_MISMATCH", row["copy_audit_entry_ref_token"])

def _active_registry_roles(registry: dict[str, Any]) -> dict[str, dict[str, Any]]:
    active: dict[str, dict[str, Any]] = {}
    for entry in registry["entries"]:
        if entry.get("status") == "ACTIVE":
            _assert(entry["anchor_kind"] not in active, "REGISTRY_ACTIVE_ROLE_AMBIGUOUS", entry["anchor_kind"])
            active[entry["anchor_kind"]] = entry
    _assert(set(active) == {"ISSUER", "BACKUP_SOURCE", "OWNER_ADMIN", "WRAP_KEY"}, "REGISTRY_ACTIVE_ROLES_INCOMPLETE", "four roles")
    return active

def validate_creation_receipt_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_creation_receipt")
    ctx = _ctx(context, keys=("now", "previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id",
                              "expected_lineage_id", "custody_audit_raw_by_ref", "raw_by_ref", "owner_trust_registry"))
    validate_primitive_fields(record)
    _assert(verify_synthetic(record, "owner_source_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.receipt.v1"),
            "RECEIPT_SIGNATURE_INVALID", "synthetic backup-source signature/domain")
    record_token = "r3backup:" + record["backup_fact_id"] + ":creation-receipt"
    _assert(record_token in ctx.raw_by_ref, "RECEIPT_RAW_CONTEXT_MISSING", record_token)
    record_raw = ctx.raw_by_ref[record_token]
    _assert(previous_raw_canonical(record, record_raw), "RECEIPT_RAW_CONTEXT_MISMATCH", record_token)
    _assert(record["archive_fact_id"] == record["backup_fact_id"], "RECEIPT_ARCHIVE_FACT_MISMATCH", "archive alias")
    _assert(record["source_snapshot_at"] <= record["payload_write_completed_at"] <= record["created_at"] <= ctx.now,
            "RECEIPT_TIME_ORDER_INVALID", "snapshot <= payload complete <= created <= now")
    mapping = {"PRE_R1_KEY_UPGRADE": "PRE_R1_KEY_WITHOUT_VERIFIER", "LEGACY_90C_MIGRATION": "LEGACY_90C_MIGRATION"}
    _assert(record["subject_kind"] == mapping[record["backup_purpose"]], "RECEIPT_PURPOSE_SUBJECT_KIND_MISMATCH", record["backup_purpose"])
    gen = record["backup_rotation_generation"]
    previous_null = record["previous_backup_fact_id"] is None and record["previous_backup_manifest_sha256"] is None
    _assert((gen == 1 and previous_null) or (gen > 1 and not previous_null), "RECEIPT_PREVIOUS_GENERATION_MISMATCH", str(gen))
    rows = record["artifact_copy_pins"]
    audit_tokens = {row["custody_audit_entry_ref_token"] for row in rows}
    _assert(len(audit_tokens) == 1, "RECEIPT_AUDIT_TOKEN_SPLIT", "exactly one custody audit")
    audit_token = next(iter(audit_tokens))
    _validate_backup_copy_rows(rows, fact_id=record["backup_fact_id"], payload_length=record["stored_payload_byte_length"],
                               payload_sha256=record["stored_payload_sha256"], audit_token=audit_token)
    _assert(copy_set_digest(rows) == record["copy_set_digest"], "RECEIPT_COPY_SET_DIGEST_INVALID", "copy_set_digest")
    _assert(audit_token in ctx.custody_audit_raw_by_ref, "RECEIPT_AUDIT_RAW_CONTEXT_MISSING", audit_token)
    audit_raw = ctx.custody_audit_raw_by_ref[audit_token]
    audit_record = parse_canonical_audit_raw(audit_raw, audit_token)
    validate_audit(audit_record, context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id,
        "raw_by_ref": ctx.raw_by_ref})
    _assert(audit_record["audit_action"] == "BACKUP_CREATED" and audit_record["backup_fact_id"] == record["backup_fact_id"]
            and audit_record["archive_fact_id"] == record["archive_fact_id"]
            and audit_record["backup_lineage_id"] == record["backup_lineage_id"]
            and audit_record["backup_rotation_generation"] == gen
            and audit_record["creation_receipt_id"] == record["receipt_id"]
            and audit_record["creation_receipt_byte_length"] == len(record_raw)
            and audit_record["creation_receipt_sha256"] == sha256_hex(record_raw)
            and audit_record["copy_set_digest"] == record["copy_set_digest"]
            and audit_record["artifact_copy_pins"] == rows,
            "RECEIPT_AUDIT_BINDING_MISMATCH", "audit must pin this receipt and copy set")
    observations = record["durability_observations"]
    obs_by_copy = {row["copy_id"]: row for row in observations}
    _assert(len(observations) == len(rows) and set(obs_by_copy) == {row["copy_id"] for row in rows},
            "RECEIPT_DURABILITY_COPY_SET_MISMATCH", "one observation per copy")
    for copy in rows:
        obs = obs_by_copy[copy["copy_id"]]
        _assert(obs["volume_or_medium_token"] == copy["volume_or_medium_token"]
                and obs["payload_write_completed"] is True and obs["payload_file_fsync_observed"] is True
                and obs["directory_metadata_flush_observed"] is True and obs["reopen_identity_match"] is True
                and obs["reopen_read_byte_length"] == copy["stored_payload_byte_length"]
                and obs["reopen_read_sha256"] == copy["stored_payload_sha256"],
                "RECEIPT_DURABILITY_OBSERVATION_INVALID", copy["copy_id"])
    registry, registry_raw = _bound_pair(ctx.owner_trust_registry, "owner_trust_registry")
    validate_registry(registry, context={"context_version": ctx.context_version, "now": ctx.now})
    roles = _active_registry_roles(registry)
    source, admin, wrap = roles["BACKUP_SOURCE"], roles["OWNER_ADMIN"], roles["WRAP_KEY"]
    _assert(record["owner_source_anchor_id"] == source["anchor_id"] == ctx.expected_source_anchor_id
            and record["owner_source_binding_digest"] == source["anchor_binding_digest"]
            and record["owner_source_key_id"] == source["owner_source_key_id"],
            "RECEIPT_SOURCE_AUTH_BINDING_MISMATCH", "registry source anchor/key")
    _assert(record["owner_actor_binding_digest"] == source["owner_actor_binding_digest"] == admin["owner_actor_binding_digest"],
            "RECEIPT_OWNER_ACTOR_BINDING_MISMATCH", "registry actor binding")
    _assert(record["owner_wrap_key_id"] == wrap["owner_wrap_key_id"], "RECEIPT_WRAP_KEY_REGISTRY_MISMATCH", "wrap key")
    _assert(record["storage_protection_profile"] == "OWNER_APPROVED_WRAPPED_MEDIUM_V1"
            and record["wrapping_profile_id"] == "OWNER_CNG_PROTECTED_PAYLOAD_V1"
            and record["wrapping_profile_version"] == "1.0"
            and record["wrapping_algorithm"] == "RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1",
            "RECEIPT_WRAP_PROFILE_INVALID", "P1 wrapping")
    _assert(record["retention_not_before"] > record["created_at"], "RECEIPT_RETENTION_WINDOW_INVALID", "retention_not_before")
    _assert(record["owner_recovery_policy"] == "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1" and not (set(record) & C05),
            "RECEIPT_RECOVERY_POLICY_INVALID", "C05")

def validate_manifest_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_manifest")
    ctx = _ctx(context, keys=("now", "previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id",
                              "expected_lineage_id", "custody_audit_raw_by_ref", "raw_by_ref", "owner_trust_registry"))
    validate_primitive_fields(record)
    _assert(verify_synthetic(record, "manifest_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.manifest.v1"),
            "MANIFEST_SIGNATURE_INVALID", "synthetic backup-source signature/domain")
    mapping = {"PRE_R1_KEY_UPGRADE": "PRE_R1_KEY_WITHOUT_VERIFIER", "LEGACY_90C_MIGRATION": "LEGACY_90C_MIGRATION"}
    _assert(record["subject_kind"] == mapping[record["backup_purpose"]], "MANIFEST_PURPOSE_SUBJECT_KIND_MISMATCH", record["backup_purpose"])
    _assert(record["archive_fact_id"] == record["backup_fact_id"], "MANIFEST_ARCHIVE_FACT_MISMATCH", "archive alias")
    gen = record["backup_rotation_generation"]
    previous_null = record["previous_backup_fact_id"] is None and record["previous_backup_manifest_sha256"] is None
    _assert((gen == 1 and previous_null) or (gen > 1 and not previous_null), "MANIFEST_PREVIOUS_GENERATION_MISMATCH", str(gen))
    receipt_token = "r3backup:" + record["backup_fact_id"] + ":creation-receipt"
    _assert(receipt_token in ctx.raw_by_ref, "MANIFEST_CREATION_RECEIPT_RAW_CONTEXT_MISSING", receipt_token)
    receipt_raw = ctx.raw_by_ref[receipt_token]
    receipt = parse_json(receipt_raw)
    _assert(previous_raw_canonical(receipt, receipt_raw), "MANIFEST_CREATION_RECEIPT_RAW_NOT_CANONICAL", receipt_token)
    validate_creation_receipt_v043(receipt, context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id,
        "custody_audit_raw_by_ref": ctx.custody_audit_raw_by_ref, "raw_by_ref": ctx.raw_by_ref,
        "owner_trust_registry": ctx.owner_trust_registry})
    _assert(len(receipt_raw) == record["creation_receipt_byte_length"] and sha256_hex(receipt_raw) == record["creation_receipt_sha256"],
            "MANIFEST_CREATION_RECEIPT_RAW_PIN_MISMATCH", receipt_token)
    for key in ("backup_fact_id", "archive_fact_id", "backup_purpose", "subject_kind", "subject_original_byte_length",
                "subject_original_sha256", "owner_actor_binding_digest", "owner_source_anchor_id", "owner_source_binding_digest",
                "owner_source_key_id", "logical_payload_byte_length", "logical_payload_sha256", "stored_payload_byte_length",
                "stored_payload_sha256", "storage_protection_profile", "wrapping_profile_id", "wrapping_profile_version",
                "wrapping_algorithm", "owner_wrap_key_id", "backup_lineage_id", "backup_rotation_generation",
                "previous_backup_fact_id", "previous_backup_manifest_sha256", "artifact_copy_pins", "copy_set_digest",
                "retention_policy_id", "retention_not_before", "owner_recovery_policy"):
        _assert(record[key] == receipt[key], "MANIFEST_RECEIPT_BINDING_MISMATCH", key)
    _assert(record["source_snapshot_at"] == receipt["source_snapshot_at"], "MANIFEST_RECEIPT_TIME_BINDING_MISMATCH", "source_snapshot_at")
    _assert(record["creation_receipt_ref_token"] == receipt_token, "MANIFEST_RECEIPT_TOKEN_MISMATCH", record["creation_receipt_ref_token"])
    _assert(receipt["created_at"] <= record["manifest_generated_at"] <= ctx.now, "MANIFEST_TIME_ORDER_INVALID", "receipt.created_at <= manifest_generated_at <= now")
    rows = record["artifact_copy_pins"]
    audit_token = record["audit_entry_ref_token"]
    _validate_backup_copy_rows(rows, fact_id=record["backup_fact_id"], payload_length=record["stored_payload_byte_length"],
                               payload_sha256=record["stored_payload_sha256"], audit_token=audit_token)
    _assert(copy_set_digest(rows) == record["copy_set_digest"], "MANIFEST_COPY_SET_DIGEST_INVALID", "copy_set_digest")
    _assert(audit_token in ctx.custody_audit_raw_by_ref, "MANIFEST_AUDIT_RAW_CONTEXT_MISSING", audit_token)
    audit_raw = ctx.custody_audit_raw_by_ref[audit_token]
    _assert(len(audit_raw) == record["audit_entry_byte_length"] and sha256_hex(audit_raw) == record["audit_entry_sha256"],
            "MANIFEST_AUDIT_RAW_PIN_MISMATCH", audit_token)
    audit_record = parse_canonical_audit_raw(audit_raw, audit_token)
    validate_audit(audit_record, context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id,
        "raw_by_ref": ctx.raw_by_ref})
    _assert(audit_record["audit_action"] == "BACKUP_CREATED" and audit_record["backup_fact_id"] == record["backup_fact_id"]
            and audit_record["archive_fact_id"] == record["archive_fact_id"]
            and audit_record["backup_lineage_id"] == record["backup_lineage_id"]
            and audit_record["backup_rotation_generation"] == gen
            and audit_record["creation_receipt_id"] == receipt["receipt_id"]
            and audit_record["creation_receipt_byte_length"] == len(receipt_raw)
            and audit_record["creation_receipt_sha256"] == sha256_hex(receipt_raw)
            and audit_record["copy_set_digest"] == record["copy_set_digest"]
            and audit_record["artifact_copy_pins"] == rows,
            "MANIFEST_AUDIT_BINDING_MISMATCH", "audit raw must pin manifest/receipt/copy set")
    _assert(record["bundle_ref_token"] == "r3backup:" + record["backup_fact_id"] + ":stored-payload",
            "MANIFEST_BUNDLE_TOKEN_MISMATCH", record["bundle_ref_token"])
    _assert(record["owner_source_anchor_id"] == ctx.expected_source_anchor_id, "MANIFEST_SOURCE_ANCHOR_CONTEXT_MISMATCH", "source anchor")
    registry, registry_raw = _bound_pair(ctx.owner_trust_registry, "owner_trust_registry")
    validate_registry(registry, context={"context_version": ctx.context_version, "now": ctx.now})
    roles = _active_registry_roles(registry)
    source, admin, wrap = roles["BACKUP_SOURCE"], roles["OWNER_ADMIN"], roles["WRAP_KEY"]
    _assert(record["owner_trust_registry_id"] == registry["registry_id"]
            and record["owner_trust_registry_byte_length"] == len(registry_raw)
            and record["owner_trust_registry_sha256"] == sha256_hex(registry_raw),
            "MANIFEST_REGISTRY_RAW_PIN_MISMATCH", "registry")
    _assert(record["owner_source_anchor_id"] == source["anchor_id"] and record["owner_source_binding_digest"] == source["anchor_binding_digest"]
            and record["owner_source_key_id"] == source["owner_source_key_id"]
            and record["owner_actor_binding_digest"] == source["owner_actor_binding_digest"] == admin["owner_actor_binding_digest"]
            and record["owner_wrap_key_id"] == wrap["owner_wrap_key_id"],
            "MANIFEST_REGISTRY_ROLE_BINDING_MISMATCH", "source/admin/wrap")
    _assert(record["retention_not_before"] > record["manifest_generated_at"], "MANIFEST_RETENTION_WINDOW_INVALID", "retention")
    _assert(record["owner_recovery_policy"] == "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1" and not (set(record) & C05),
            "MANIFEST_RECOVERY_POLICY_INVALID", "C05")

def _subject_authorization_bindings(ctx: ValidationContext, actor: str, root: str, token: str,
                                    authorization_source: str) -> tuple[dict[str, Any], bytes, dict[str, Any], bytes, dict[str, Any]]:
    decision, _ = _bound_pair(ctx.owner_decision, "owner_decision")
    auth, auth_raw = _bound_pair(ctx.authorization_evidence, "authorization_evidence")
    registry, registry_raw = _bound_pair(ctx.owner_trust_registry, "owner_trust_registry")
    validate_authorization_v043(decision, context={"context_version": ctx.context_version, "now": ctx.now})
    validate_local_auth_evidence_v043(auth, context={"context_version": ctx.context_version, "now": ctx.now,
        "owner_decision": (decision, canonical_v1_bytes(decision)), "owner_trust_registry": (registry, registry_raw)})
    actual_token = decision_token_sha(decision)
    _assert(actual_token == token and auth["authorization_decision_token_sha256"] == token,
            "SUBJECT_AUTHORIZATION_TOKEN_MISMATCH", "decision token")
    _assert(auth["actor_binding_digest"] == actor and auth["state_root_binding_digest"] == root
            and decision["actor_binding_digest"] == actor and decision["state_root_binding_digest"] == root,
            "SUBJECT_ACTOR_ROOT_BINDING_MISMATCH", "decision/auth evidence")
    _assert(auth["authorization_source"] == authorization_source == decision["authorization_source"]
            and auth["operation_scope"] == decision["operation_scope"],
            "SUBJECT_AUTHORIZATION_SCOPE_MISMATCH", "source/scope")
    return decision, auth_raw, auth, registry_raw, registry

def _journal_raw(ctx: ValidationContext) -> tuple[dict[str, Any], bytes]:
    journal, journal_raw = _bound_pair(ctx.journal, "journal")
    validate_primitive_fields(journal)
    return journal, journal_raw

def validate_proof_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "pre_r1_key_upgrade_proof")
    ctx = _ctx(context, keys=("now", "previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id",
                              "expected_lineage_id", "custody_audit_raw_by_ref", "lineage_raw_by_ref", "raw_by_ref",
                              "previous_lineage_entry", "previous_manifest_raw", "prior_lineage_entries",
                              "owner_trust_registry", "authorization_evidence", "owner_decision", "journal"))
    validate_primitive_fields(record)
    _assert(record["backup_purpose"] == "PRE_R1_KEY_UPGRADE" and record["issuer_kind"] == "STATE_ROOT_OWNER",
            "PROOF_PURPOSE_ISSUER_INVALID", "pre-r1 owner proof")
    _assert(record["source_snapshot_at"] <= record["verified_at"] < record["not_after"]
            and record["verified_at"] <= ctx.now < record["not_after"],
            "PROOF_TIME_ORDER_INVALID", "snapshot <= verified <= now < not_after")
    validate_artifact_pins(record["artifact_pins"], context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id,
        "custody_audit_raw_by_ref": ctx.custody_audit_raw_by_ref, "lineage_raw_by_ref": ctx.lineage_raw_by_ref,
        "previous_lineage_entry": ctx.previous_lineage_entry, "previous_manifest_raw": ctx.previous_manifest_raw,
        "prior_lineage_entries": ctx.prior_lineage_entries})
    decision, auth_raw, auth, registry_raw, registry = _subject_authorization_bindings(
        ctx, record["actor_binding_digest"], record["state_root_binding_digest"],
        record["authorization_decision_token_sha256"], record["authorization_source"])
    _assert(record["issuer_binding_digest"] == record["actor_binding_digest"] == decision["actor_binding_digest"],
            "PROOF_ISSUER_BINDING_MISMATCH", "issuer/actor")
    _assert(record["authorization_evidence_ref_token"] == "r3auth-evidence:" + auth["authorization_record_id"]
            and record["authorization_evidence_record_byte_length"] == len(auth_raw)
            and record["authorization_evidence_record_sha256"] == sha256_hex(auth_raw),
            "PROOF_AUTHORIZATION_EVIDENCE_PIN_MISMATCH", "auth raw ref/length/SHA")
    roles = _active_registry_roles(registry)
    source, issuer, admin, wrap = roles["BACKUP_SOURCE"], roles["ISSUER"], roles["OWNER_ADMIN"], roles["WRAP_KEY"]
    _assert(record["owner_source_anchor_id"] == source["anchor_id"]
            and record["owner_source_binding_digest"] == source["anchor_binding_digest"]
            and record["owner_source_key_id"] == source["owner_source_key_id"]
            and record["issuer_anchor_id"] == issuer["anchor_id"]
            and record["issuer_anchor_binding_digest"] == issuer["anchor_binding_digest"]
            and record["owner_trust_registry_id"] == registry["registry_id"]
            and record["owner_trust_registry_byte_length"] == len(registry_raw)
            and record["owner_trust_registry_sha256"] == sha256_hex(registry_raw),
            "PROOF_REGISTRY_BINDING_MISMATCH", "source/issuer/registry")
    _assert(record["artifact_pins"]["owner_wrap_key_id"] == wrap["owner_wrap_key_id"]
            and record["artifact_pins"]["owner_admin_key_id"] == admin["owner_admin_key_id"]
            and record["artifact_pins"]["owner_wrap_public_key_der_spki_b64url"] == wrap["owner_wrap_public_key_der_spki_b64url"],
            "PROOF_ARTIFACT_REGISTRY_BINDING_MISMATCH", "artifact wrap/admin")
    journal, _ = _journal_raw(ctx)
    check_schema(journal, "protected_pre_r1_key_upgrade_journal")
    _assert(journal["proof_id"] == record["proof_id"]
            and journal["backup_fact_id"] == record["backup_fact_id"]
            and journal["backup_purpose"] == record["backup_purpose"]
            and journal["authorization_decision_token_sha256"] == record["authorization_decision_token_sha256"]
            and journal["authorization_evidence_record_byte_length"] == len(auth_raw)
            and journal["authorization_evidence_record_sha256"] == sha256_hex(auth_raw)
            and journal["authorization_evidence_ref_token"] == record["authorization_evidence_ref_token"]
            and journal["actor_binding_digest"] == record["actor_binding_digest"]
            and journal["state_root_binding_digest"] == record["state_root_binding_digest"]
            and journal["owner_source_anchor_id"] == record["owner_source_anchor_id"]
            and journal["issuer_anchor_id"] == record["issuer_anchor_id"]
            and journal["key_sha256"] == record["key_sha256"]
            and journal["backup_manifest_ref_token"] == record["backup_manifest_ref_token"]
            and journal["backup_manifest_byte_length"] == record["backup_manifest_byte_length"]
            and journal["backup_manifest_sha256"] == record["backup_manifest_sha256"]
            and journal["creation_receipt_ref_token"] == record["creation_receipt_ref_token"]
            and journal["creation_receipt_byte_length"] == record["creation_receipt_byte_length"]
            and journal["creation_receipt_sha256"] == record["creation_receipt_sha256"]
            and journal["logical_payload_byte_length"] == record["logical_payload_byte_length"]
            and journal["logical_payload_sha256"] == record["logical_payload_sha256"]
            and journal["stored_payload_byte_length"] == record["stored_payload_byte_length"]
            and journal["stored_payload_sha256"] == record["stored_payload_sha256"]
            and journal["ceremony_id"] == record["ceremony_id"]
            and journal["ceremony_nonce"] == record["ceremony_nonce"]
            and journal["ceremony_sequence"] == record["ceremony_sequence"]
            and journal["compiled_pin_sha256"] == record["compiled_pin_sha256"]
            and journal["deployment_binding_digest"] == record["deployment_binding_digest"],
            "PROOF_JOURNAL_BINDING_MISMATCH", "journal/backup/ceremony")
    manifest_token = record["backup_manifest_ref_token"]
    _assert(manifest_token == "r3backup:" + record["backup_fact_id"] + ":manifest"
            and manifest_token in ctx.raw_by_ref, "PROOF_MANIFEST_RAW_CONTEXT_MISSING", manifest_token)
    manifest_raw = ctx.raw_by_ref[manifest_token]
    manifest = parse_json(manifest_raw)
    _assert(previous_raw_canonical(manifest, manifest_raw), "PROOF_MANIFEST_RAW_NOT_CANONICAL", manifest_token)
    validate_manifest_v043(manifest, context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id,
        "custody_audit_raw_by_ref": ctx.custody_audit_raw_by_ref, "raw_by_ref": ctx.raw_by_ref,
        "owner_trust_registry": ctx.owner_trust_registry})
    _assert(len(manifest_raw) == record["backup_manifest_byte_length"] and sha256_hex(manifest_raw) == record["backup_manifest_sha256"],
            "PROOF_MANIFEST_RAW_PIN_MISMATCH", manifest_token)
    for key in ("backup_fact_id", "backup_purpose", "owner_source_anchor_id", "owner_source_binding_digest",
                "owner_source_key_id", "logical_payload_byte_length", "logical_payload_sha256",
                "stored_payload_byte_length", "stored_payload_sha256", "creation_receipt_ref_token",
                "creation_receipt_byte_length", "creation_receipt_sha256"):
        _assert(record[key] == manifest[key], "PROOF_MANIFEST_BINDING_MISMATCH", key)
    _assert(manifest["manifest_generated_at"] <= record["verified_at"], "PROOF_VERIFIES_BEFORE_MANIFEST", "manifest time")
    receipt_token = record["creation_receipt_ref_token"]
    _assert(receipt_token == "r3backup:" + record["backup_fact_id"] + ":creation-receipt"
            and receipt_token in ctx.raw_by_ref, "PROOF_RECEIPT_RAW_CONTEXT_MISSING", receipt_token)
    receipt_raw = ctx.raw_by_ref[receipt_token]
    _assert(len(receipt_raw) == record["creation_receipt_byte_length"] and sha256_hex(receipt_raw) == record["creation_receipt_sha256"],
            "PROOF_RECEIPT_RAW_PIN_MISMATCH", receipt_token)
    validate_creation_receipt_v043(parse_json(receipt_raw), context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id,
        "custody_audit_raw_by_ref": ctx.custody_audit_raw_by_ref, "raw_by_ref": ctx.raw_by_ref,
        "owner_trust_registry": ctx.owner_trust_registry})
    _assert(record["artifact_pins"]["owner_admin_key_id"] == ctx.expected_owner_admin_key_id,
            "PROOF_ADMIN_CONTEXT_MISMATCH", "artifact pins admin")

def validate_migration_evidence_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "migration_backup_evidence")
    ctx = _ctx(context, keys=("now", "previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id",
                              "expected_lineage_id", "custody_audit_raw_by_ref", "lineage_raw_by_ref", "raw_by_ref",
                              "previous_lineage_entry", "previous_manifest_raw", "prior_lineage_entries",
                              "owner_trust_registry", "authorization_evidence", "owner_decision", "journal"))
    validate_primitive_fields(record)
    _assert(record["backup_purpose"] == "LEGACY_90C_MIGRATION" and record["operation_kind"] == "LEGACY_2_0_MIGRATION"
            and record["subject_kind"] == "MIGRATION_BACKUP_EVIDENCE" and record["issuer_kind"] == "STATE_ROOT_OWNER",
            "MIGRATION_PURPOSE_ISSUER_INVALID", "legacy migration owner evidence")
    _assert(record["source_snapshot_at"] <= record["source_cutoff_at"] <= record["verified_at"] < record["not_after"]
            and record["verified_at"] <= ctx.now < record["not_after"],
            "MIGRATION_TIME_ORDER_INVALID", "snapshot <= cutoff <= verified <= now < not_after")
    _assert(record["owner_source_signature_verified"] is True, "MIGRATION_SOURCE_SIGNATURE_NOT_VERIFIED", "source signature flag")
    validate_artifact_pins(record["artifact_pins"], context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id,
        "custody_audit_raw_by_ref": ctx.custody_audit_raw_by_ref, "lineage_raw_by_ref": ctx.lineage_raw_by_ref,
        "previous_lineage_entry": ctx.previous_lineage_entry, "previous_manifest_raw": ctx.previous_manifest_raw,
        "prior_lineage_entries": ctx.prior_lineage_entries})
    pins = record["artifact_pins"]
    _assert(record["audit_entry_ref_token"] == pins["custody_audit_entry_ref_token"]
            and record["audit_entry_byte_length"] == pins["audit_entry_byte_length"]
            and record["audit_entry_sha256"] == pins["audit_entry_sha256"],
            "MIGRATION_AUDIT_PINS_SPLIT", "top-level and artifact audit pins must match")
    _assert(record["creation_receipt_ref_token"] == "r3backup:" + record["backup_fact_id"] + ":creation-receipt",
            "MIGRATION_RECEIPT_TOKEN_MISMATCH", record["creation_receipt_ref_token"])
    decision, auth_raw, auth, registry_raw, registry = _subject_authorization_bindings(
        ctx, record["actor_binding_digest"], record["state_root_binding_digest"],
        record["authorization_decision_token_sha256"], record["authorization_source"])
    _assert(record["issuer_binding_digest"] == record["actor_binding_digest"] == decision["actor_binding_digest"],
            "MIGRATION_ISSUER_BINDING_MISMATCH", "issuer/actor")
    _assert(record["authorization_evidence_ref_token"] == "r3auth-evidence:" + auth["authorization_record_id"]
            and record["authorization_evidence_record_byte_length"] == len(auth_raw)
            and record["authorization_evidence_record_sha256"] == sha256_hex(auth_raw),
            "MIGRATION_AUTHORIZATION_EVIDENCE_PIN_MISMATCH", "auth raw ref/length/SHA")
    roles = _active_registry_roles(registry)
    source, issuer, admin, wrap = roles["BACKUP_SOURCE"], roles["ISSUER"], roles["OWNER_ADMIN"], roles["WRAP_KEY"]
    _assert(record["backup_source_anchor_id"] == source["anchor_id"]
            and record["backup_source_binding_digest"] == source["anchor_binding_digest"]
            and record["owner_source_key_id"] == source["owner_source_key_id"]
            and record["issuer_anchor_id"] == issuer["anchor_id"]
            and record["trust_anchor_registry_id"] == registry["registry_id"]
            and record["trust_anchor_registry_byte_length"] == len(registry_raw)
            and record["trust_anchor_registry_sha256"] == sha256_hex(registry_raw)
            and record["owner_wrap_key_id"] == wrap["owner_wrap_key_id"]
            and pins["owner_admin_key_id"] == admin["owner_admin_key_id"],
            "MIGRATION_REGISTRY_BINDING_MISMATCH", "registry/source/issuer/wrap/admin")
    _assert(record["actor_binding_digest"] == source["owner_actor_binding_digest"] == admin["owner_actor_binding_digest"],
            "MIGRATION_OWNER_ACTOR_BINDING_MISMATCH", "registry actor")
    gen = record["backup_rotation_generation"]
    previous_null = record["previous_backup_fact_id"] is None and record["previous_backup_manifest_sha256"] is None
    _assert((gen == 1 and previous_null) or (gen > 1 and not previous_null), "MIGRATION_PREVIOUS_GENERATION_MISMATCH", str(gen))
    receipt_token = record["creation_receipt_ref_token"]
    _assert(receipt_token in ctx.raw_by_ref, "MIGRATION_RECEIPT_RAW_CONTEXT_MISSING", receipt_token)
    receipt_raw = ctx.raw_by_ref[receipt_token]
    receipt = parse_json(receipt_raw)
    _assert(previous_raw_canonical(receipt, receipt_raw), "MIGRATION_RECEIPT_RAW_NOT_CANONICAL", receipt_token)
    validate_creation_receipt_v043(receipt, context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": ctx.expected_lineage_id,
        "custody_audit_raw_by_ref": ctx.custody_audit_raw_by_ref, "raw_by_ref": ctx.raw_by_ref,
        "owner_trust_registry": ctx.owner_trust_registry})
    _assert(len(receipt_raw) == record["creation_receipt_byte_length"] and sha256_hex(receipt_raw) == record["creation_receipt_sha256"],
            "MIGRATION_RECEIPT_RAW_PIN_MISMATCH", receipt_token)
    for key in ("backup_fact_id", "backup_purpose", "logical_payload_byte_length", "logical_payload_sha256",
                "stored_payload_byte_length", "stored_payload_sha256",
                "storage_protection_profile", "wrapping_profile_id", "wrapping_profile_version", "wrapping_algorithm",
                "owner_wrap_key_id", "backup_lineage_id", "backup_rotation_generation", "previous_backup_fact_id",
                "previous_backup_manifest_sha256"):
        expected = receipt[key]
        _assert(record[key] == expected, "MIGRATION_RECEIPT_BINDING_MISMATCH", key)
    _assert(receipt["artifact_copy_pins"] == record["artifact_pins"]["artifact_copy_pins"],
            "MIGRATION_RECEIPT_COPY_PINS_MISMATCH", "artifact copy pins")
    _assert(receipt["created_at"] <= record["verified_at"], "MIGRATION_VERIFIES_BEFORE_RECEIPT", "receipt time")
    audit_token = record["audit_entry_ref_token"]
    audit_raw = ctx.custody_audit_raw_by_ref[audit_token]
    audit_record = parse_canonical_audit_raw(audit_raw, audit_token)
    _assert(audit_record.get("audit_action") == "BACKUP_CREATED" and audit_record.get("backup_fact_id") == record["backup_fact_id"],
            "MIGRATION_AUDIT_BACKUP_BINDING_INVALID", audit_token)
    _assert(audit_record["backup_lineage_id"] == record["backup_lineage_id"]
            and audit_record["backup_rotation_generation"] == gen
            and audit_record["creation_receipt_id"] == receipt["receipt_id"]
            and audit_record["creation_receipt_byte_length"] == len(receipt_raw)
            and audit_record["creation_receipt_sha256"] == sha256_hex(receipt_raw)
            and audit_record["copy_set_digest"] == record["artifact_pins"]["copy_set_digest"]
            and audit_record["artifact_copy_pins"] == record["artifact_pins"]["artifact_copy_pins"],
            "MIGRATION_AUDIT_BINDING_MISMATCH", "audit receipt/copy set")
    journal, journal_raw = _journal_raw(ctx)
    if journal.get("record_type") == "protected_pre_r1_key_upgrade_journal":
        check_schema(journal, "protected_pre_r1_key_upgrade_journal")
        _assert(journal["authorization_decision_token_sha256"] == record["authorization_decision_token_sha256"]
                and journal["authorization_evidence_record_byte_length"] == len(auth_raw)
                and journal["authorization_evidence_record_sha256"] == sha256_hex(auth_raw)
                and journal["actor_binding_digest"] == record["actor_binding_digest"]
                and journal["state_root_binding_digest"] == record["state_root_binding_digest"]
                and journal["compiled_pin_sha256"] == record["compiled_pin_sha256"]
                and journal["deployment_binding_digest"] == record["deployment_binding_digest"],
                "MIGRATION_JOURNAL_BINDING_MISMATCH", "R3 journal identity/auth")
        installation = journal["installation_binding_digest"]
    else:
        _assert(journal.get("record_type") == "legacy_migration_journal"
                and journal.get("schema_version") is not None and journal.get("contract_id") is not None
                and is_uuid(journal.get("journal_id"))
                and journal.get("actor_binding_digest") == record["actor_binding_digest"]
                and journal.get("state_root_binding_digest") == record["state_root_binding_digest"]
                and journal.get("backup_evidence_id") == record["evidence_id"]
                and journal.get("backup_evidence_sha256") == sha256_hex(canonical_v1_bytes(record))
                and journal.get("backup_evidence_byte_length") == len(canonical_v1_bytes(record))
                and journal.get("qa_harness_ref") is None and isinstance(journal.get("phase"), str),
                "MIGRATION_LEGACY_JOURNAL_BINDING_MISMATCH", "legacy journal must bind this evidence")
        installation = journal.get("installation_binding_digest")
        if installation is None:
            installation = ctx.expected_installation_binding_digest
    if ctx.expected_installation_binding_digest is not None:
        _assert(installation == ctx.expected_installation_binding_digest, "MIGRATION_INSTALLATION_BINDING_MISMATCH", "installation")

def validate_trust_consumption_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "trust_consumption_record")
    ctx = _ctx(context, keys=("now", "subject_raw_by_ref", "existing_consumption_raw", "owner_decision",
                              "authorization_evidence", "journal", "owner_trust_registry", "epoch_state", "epoch_pin",
                              "expected_installation_binding_digest", "custody_audit_raw_by_ref", "lineage_raw_by_ref",
                              "raw_by_ref", "previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id",
                              "expected_lineage_id", "previous_lineage_entry", "previous_manifest_raw",
                              "prior_lineage_entries"))
    validate_primitive_fields(record)
    _assert("authorization_evidence_byte_length" not in record, "OLD_AUTH_LENGTH_ALIAS_FORBIDDEN", "authorization_evidence_byte_length")
    subject_raw = ctx.subject_raw_by_ref.get(record["subject_id"])
    _assert(subject_raw is not None, "CONSUMPTION_SUBJECT_RAW_CONTEXT_MISSING", record["subject_id"])
    subject = parse_json(subject_raw)
    _assert(isinstance(subject, dict) and previous_raw_canonical(subject, subject_raw),
            "CONSUMPTION_SUBJECT_RAW_NOT_CANONICAL_V1", record["subject_id"])
    _assert(len(subject_raw) == record["subject_raw_byte_length"] and sha256_hex(subject_raw) == record["subject_raw_sha256"],
            "CONSUMPTION_SUBJECT_PIN_MISMATCH", record["subject_id"])
    branch = {"PRE_R1_KEY_UPGRADE_PROOF": ("pre_r1_key_upgrade_proof", "R1_KEY_COMMITMENT_UPGRADE", "EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256"),
              "MIGRATION_BACKUP_EVIDENCE": ("migration_backup_evidence", "LEGACY_2_0_MIGRATION", "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256")}
    expected_type, expected_operation, expected_digest = branch[record["subject_kind"]]
    _assert((record["operation_kind"], record["subject_digest_input"]) == (expected_operation, expected_digest),
            "CONSUMPTION_BRANCH_MAPPING_MISMATCH", f"{record['subject_kind']}:{record['operation_kind']}")
    _assert(subject.get("record_type") == expected_type, "CONSUMPTION_SUBJECT_KIND_MISMATCH", str(subject.get("record_type")))
    subject_id_field = "proof_id" if expected_type == "pre_r1_key_upgrade_proof" else "evidence_id"
    _assert(subject.get(subject_id_field) == record["subject_id"], "CONSUMPTION_SUBJECT_INTERNAL_ID_MISMATCH",
            f"{subject_id_field} != subject_id")
    subject_context = {"context_version": ctx.context_version, "now": ctx.now, "previous_audit": ctx.previous_audit,
        "expected_source_anchor_id": ctx.expected_source_anchor_id, "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id,
        "expected_lineage_id": ctx.expected_lineage_id, "custody_audit_raw_by_ref": ctx.custody_audit_raw_by_ref,
        "lineage_raw_by_ref": ctx.lineage_raw_by_ref, "raw_by_ref": ctx.raw_by_ref,
        "previous_lineage_entry": ctx.previous_lineage_entry, "previous_manifest_raw": ctx.previous_manifest_raw,
        "prior_lineage_entries": ctx.prior_lineage_entries, "owner_trust_registry": ctx.owner_trust_registry,
        "authorization_evidence": ctx.authorization_evidence, "owner_decision": ctx.owner_decision, "journal": ctx.journal}
    if expected_type == "pre_r1_key_upgrade_proof":
        validate_proof_v043(subject, context=subject_context)
    else:
        validate_migration_evidence_v043(subject, context=subject_context)
    decision, auth_raw, auth, registry_raw, registry = _subject_authorization_bindings(
        ctx, record["actor_binding_digest"], record["state_root_binding_digest"],
        record["authorization_decision_token_sha256"], subject["authorization_source"])
    _assert(record["actor_kind"] == "STATE_ROOT_OWNER" and record["qa_harness_ref"] is None,
            "CONSUMPTION_OWNER_TASK_BINDING_INVALID", "owner actor and null task/harness")
    _assert(record["actor_binding_digest"] == subject["actor_binding_digest"]
            and record["state_root_binding_digest"] == subject["state_root_binding_digest"]
            and record["authorization_decision_token_sha256"] == subject["authorization_decision_token_sha256"]
            and record["authorization_evidence_ref_token"] == subject["authorization_evidence_ref_token"]
            and record["authorization_evidence_record_byte_length"] == subject["authorization_evidence_record_byte_length"] == len(auth_raw)
            and record["authorization_evidence_record_sha256"] == subject["authorization_evidence_record_sha256"] == sha256_hex(auth_raw),
            "CONSUMPTION_SUBJECT_AUTHORIZATION_BINDING_MISMATCH", "actor/root/auth evidence")
    _assert(record["authorization_evidence_ref_token"] == "r3auth-evidence:" + auth["authorization_record_id"],
            "CONSUMPTION_AUTH_EVIDENCE_REF_MISMATCH", record["authorization_evidence_ref_token"])
    _assert(record["actor_trust_anchor_id"] == subject["issuer_anchor_id"],
            "CONSUMPTION_ISSUER_ANCHOR_MISMATCH", "actor trust/issuer anchor")
    roles = _active_registry_roles(registry)
    issuer, source = roles["ISSUER"], roles["BACKUP_SOURCE"]
    _assert(record["actor_trust_anchor_id"] == issuer["anchor_id"]
            and record["owner_source_anchor_id"] == source["anchor_id"]
            and record["trust_anchor_registry_id"] == registry["registry_id"]
            and record["trust_anchor_registry_byte_length"] == len(registry_raw)
            and record["trust_anchor_registry_sha256"] == sha256_hex(registry_raw),
            "CONSUMPTION_REGISTRY_ANCHOR_BINDING_MISMATCH", "registry/anchors")
    if expected_type == "pre_r1_key_upgrade_proof":
        _assert(subject["owner_source_anchor_id"] == record["owner_source_anchor_id"]
                and subject["issuer_anchor_id"] == record["actor_trust_anchor_id"],
                "CONSUMPTION_PROOF_ANCHOR_BINDING_MISMATCH", "proof anchors")
    else:
        _assert(subject["issuer_anchor_id"] == record["actor_trust_anchor_id"]
                and subject["backup_source_anchor_id"] == record["owner_source_anchor_id"]
                and subject["owner_source_key_id"] == source["owner_source_key_id"],
                "CONSUMPTION_MIGRATION_ANCHOR_BINDING_MISMATCH", "migration anchors")
    journal, _ = _journal_raw(ctx)
    _assert(record["journal_id"] == journal["journal_id"]
            and journal["actor_binding_digest"] == record["actor_binding_digest"]
            and journal["state_root_binding_digest"] == record["state_root_binding_digest"],
            "CONSUMPTION_JOURNAL_IDENTITY_MISMATCH", "journal/actor/root")
    if expected_type == "pre_r1_key_upgrade_proof":
        check_schema(journal, "protected_pre_r1_key_upgrade_journal")
        _assert(journal["authorization_decision_token_sha256"] == record["authorization_decision_token_sha256"]
                and journal["authorization_evidence_record_byte_length"] == len(auth_raw)
                and journal["authorization_evidence_record_sha256"] == sha256_hex(auth_raw)
                and journal["proof_id"] == subject["proof_id"] and journal["backup_fact_id"] == subject["backup_fact_id"]
                and journal["installation_binding_digest"] == record["installation_binding_digest"]
                and journal["epoch_state"] == record["authority_epoch_state"]
                and journal["epoch_pin"] == record["authority_epoch_pin"],
                "CONSUMPTION_JOURNAL_BINDING_MISMATCH", "journal auth/proof/backup/epoch/installation")
        installation = journal["installation_binding_digest"]
    else:
        if journal.get("record_type") == "protected_pre_r1_key_upgrade_journal":
            check_schema(journal, "protected_pre_r1_key_upgrade_journal")
            _assert(journal["authorization_decision_token_sha256"] == record["authorization_decision_token_sha256"]
                    and journal["epoch_state"] == record["authority_epoch_state"]
                    and journal["epoch_pin"] == record["authority_epoch_pin"],
                    "CONSUMPTION_MIGRATION_JOURNAL_BINDING_MISMATCH", "R3 journal auth/epoch")
            installation = journal["installation_binding_digest"]
        else:
            _assert(journal.get("record_type") == "legacy_migration_journal"
                    and is_uuid(journal.get("journal_id"))
                    and journal.get("backup_evidence_id") == record["subject_id"]
                    and journal.get("backup_evidence_byte_length") == len(subject_raw)
                    and journal.get("backup_evidence_sha256") == sha256_hex(subject_raw)
                    and journal.get("epoch_state") == record["authority_epoch_state"]
                    and journal.get("epoch_pin") == record["authority_epoch_pin"],
                    "CONSUMPTION_MIGRATION_JOURNAL_BINDING_MISMATCH", "legacy journal evidence/epoch")
            installation = journal.get("installation_binding_digest")
    _assert(record["installation_binding_digest"] == ctx.expected_installation_binding_digest
            and (installation is None or installation == record["installation_binding_digest"]),
            "CONSUMPTION_INSTALLATION_BINDING_MISMATCH", "installation")
    _assert(record["authority_epoch_state"] == ctx.epoch_state and record["authority_epoch_pin"] == ctx.epoch_pin,
            "CONSUMPTION_EPOCH_CONTEXT_MISMATCH", "trusted epoch")
    _assert(decision["issued_at"] <= subject["verified_at"] <= record["consumed_at"] <= ctx.now < decision["expires_at"],
            "CONSUMPTION_TIME_ORDER_INVALID", "issued <= verified <= consumed <= now < expires")
    _assert(record["rollback_releases_consumption"] is False, "CONSUMPTION_RELEASE_FORBIDDEN", "rollback never releases")
    if ctx.existing_consumption_raw is not None:
        _assert(ctx.existing_consumption_raw == canonical_v1_bytes(record), "CONSUMPTION_CONFLICT", "same subject path accepts exact raw only")

def validate_retirement_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_retirement_record")
    ctx = _ctx(context, keys=("now", "fact_copy_ids", "prior_retire", "expected_owner_admin_key_id",
                              "expected_source_anchor_id", "previous_audit", "audit_raw_by_ref", "raw_by_ref"))
    validate_primitive_fields(record)
    _assert(verify_synthetic_domain(record, "owner_admin_signature_b64url", "adbflow.owner_backup.retirement_record.v1"),
            "RETIREMENT_SIGNATURE_INVALID", "synthetic owner-admin signature/domain")
    _assert(record["owner_admin_key_id"] == ctx.expected_owner_admin_key_id, "RETIREMENT_ADMIN_CONTEXT_MISMATCH", "owner admin")
    _assert(record["recorded_at"] >= record["retention_not_before"] and ctx.now >= record["retention_not_before"]
            and record["recorded_at"] <= ctx.now,
            "RETIREMENT_BEFORE_RETENTION", "retention/current-time order")
    action = record["action"]
    expected_confirmation = {"RETIRE_FACT": "CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT",
                             "DESTROY_COPY": "CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION"}[action]
    _assert(record["confirmation_text"] == expected_confirmation, "RETIREMENT_CONFIRMATION_ACTION_MISMATCH", action)
    if action == "RETIRE_FACT":
        _assert(record["copy_id"] is None, "RETIREMENT_FACT_COPY_ID_MUST_BE_NULL", "RETIRE_FACT")
    else:
        _assert(is_uuid(record["copy_id"]) and record["copy_id"] in ctx.fact_copy_ids and ctx.prior_retire is True,
                "RETIREMENT_DESTROY_COPY_AUTHORITY_INVALID", "copy membership/prior retire")
    raw_token = "r3retire:" + record["retirement_id"]
    _assert(raw_token in ctx.raw_by_ref and previous_raw_canonical(record, ctx.raw_by_ref[raw_token]),
            "RETIREMENT_RAW_CONTEXT_MISMATCH", raw_token)
    audit_token = record["audit_entry_ref_token"]
    _assert(audit_token in ctx.audit_raw_by_ref, "RETIREMENT_AUDIT_RAW_CONTEXT_MISSING", audit_token)
    audit_raw = ctx.audit_raw_by_ref[audit_token]
    audit_record = parse_canonical_audit_raw(audit_raw, audit_token)
    validate_audit(audit_record, context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": None,
        "raw_by_ref": ctx.raw_by_ref})
    _assert(audit_record["audit_action"] == "RETIREMENT_RECORDED" and audit_record["retirement_id"] == record["retirement_id"]
            and audit_record["retirement_record_ref_token"] == raw_token
            and audit_record["retirement_record_byte_length"] == len(canonical_v1_bytes(record))
            and audit_record["retirement_record_sha256"] == sha256_hex(canonical_v1_bytes(record)),
            "RETIREMENT_AUDIT_BINDING_MISMATCH", "audit must pin this retirement record")

def _validate_recovery_bindings(claim: dict[str, Any], recovery: dict[str, Any], ctx: ValidationContext) -> None:
    check_schema(claim, "owner_backup_recovery_nonce_ledger_entry")
    check_schema(recovery, "owner_trusted_backup_recovery_record")
    validate_primitive_fields(claim); validate_primitive_fields(recovery)
    _assert(verify_synthetic_domain(claim, "owner_admin_signature_b64url", "adbflow.owner_backup.recovery_nonce_ledger_entry.v1"),
            "RECOVERY_CLAIM_SIGNATURE_INVALID", "claim signature/domain")
    _assert(verify_synthetic_domain(recovery, "owner_admin_signature_b64url", "adbflow.owner_backup.recovery_record.v1"),
            "RECOVERY_RECORD_SIGNATURE_INVALID", "record signature/domain")
    _assert(claim["owner_admin_key_id"] == recovery["owner_admin_key_id"] == ctx.expected_owner_admin_key_id,
            "RECOVERY_ADMIN_CONTEXT_MISMATCH", "owner admin")
    for key in ("recovery_id", "prior_backup_fact_id", "new_backup_fact_id", "new_backup_lineage_id", "new_backup_rotation_generation"):
        _assert(claim[key] == recovery[key], "RECOVERY_CLAIM_RECORD_PAIR_MISMATCH", key)
    nonce_raw = strict_b64url_decode(recovery["recovery_authorization_nonce"], 32)
    nonce_sha = domain_hash("adbflow.owner_backup.recovery_authorization_nonce.v1", nonce_raw)
    fingerprint = domain_hash("adbflow.owner_backup.authorization_nonce_fingerprint.v1", nonce_raw)
    _assert(claim["recovery_authorization_nonce_sha256"] == recovery["recovery_authorization_nonce_sha256"] == nonce_sha,
            "RECOVERY_NONCE_SHA_INVALID", "claim/record nonce SHA")
    _assert(claim["nonce_fingerprint"] == fingerprint, "RECOVERY_NONCE_FINGERPRINT_INVALID", "fingerprint")
    _assert(recovery["prior_backup_fact_id"] != recovery["new_backup_fact_id"], "RECOVERY_FACT_REUSE", "new fact required")
    entries = ctx.prior_lineage_entries
    for entry, raw in entries:
        check_schema(entry, "owner_backup_lineage_entry")
        _assert(previous_raw_canonical(entry, raw), "RECOVERY_LINEAGE_PREFIX_RAW_NOT_CANONICAL", entry.get("backup_lineage_id", "?"))
        _assert(entry["backup_lineage_id"] == recovery["new_backup_lineage_id"],
                "RECOVERY_LINEAGE_PREFIX_WRONG_LINEAGE", entry["backup_lineage_id"])
    tail = _validate_lineage_prefix(entries, recovery["new_backup_lineage_id"], len(entries), ctx.expected_owner_admin_key_id)
    if entries:
        _assert(recovery["new_backup_rotation_generation"] == len(entries) + 1,
                "RECOVERY_LINEAGE_GENERATION_NOT_AUTHORITATIVE_MAX_PLUS_ONE", str(recovery["new_backup_rotation_generation"]))
        _assert(recovery["prior_backup_fact_id"] == tail["backup_fact_id"],
                "RECOVERY_PRIOR_FACT_NOT_AUTHORITATIVE_MAX", recovery["prior_backup_fact_id"])
    else:
        _assert(recovery["new_backup_rotation_generation"] == 1,
                "RECOVERY_NEW_LINEAGE_GENERATION_MUST_BE_ONE", str(recovery["new_backup_rotation_generation"]))
    _assert(recovery["new_backup_fact_id"] not in {entry["backup_fact_id"] for entry, _ in entries},
            "RECOVERY_NEW_FACT_REUSES_LINEAGE_FACT", recovery["new_backup_fact_id"])
    _assert(claim["nonce_fingerprint"] not in ctx.cross_ledger_fingerprints,
            "NONCE_LEDGER_FINGERPRINT_REPLAY", "recovery fingerprint reused in authorization ledger")

def _validate_recovery_audit(recovery: dict[str, Any], recovery_raw: bytes, ctx: ValidationContext) -> None:
    token = "r3recovery:" + recovery["recovery_id"]
    _assert(token in ctx.raw_by_ref and previous_raw_canonical(recovery, recovery_raw)
            and ctx.raw_by_ref[token] == recovery_raw,
            "RECOVERY_AUDIT_RAW_CONTEXT_MISMATCH", token)
    audit_token = recovery["audit_entry_ref_token"]
    _assert(audit_token in ctx.audit_raw_by_ref, "RECOVERY_AUDIT_RAW_CONTEXT_MISSING", audit_token)
    audit_raw = ctx.audit_raw_by_ref[audit_token]
    audit_record = parse_canonical_audit_raw(audit_raw, audit_token)
    validate_audit(audit_record, context={"context_version": ctx.context_version, "now": ctx.now,
        "previous_audit": ctx.previous_audit, "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id, "expected_lineage_id": None,
        "raw_by_ref": ctx.raw_by_ref})
    _assert(audit_record["audit_action"] == "RECOVERY_RECORDED" and audit_record["recovery_id"] == recovery["recovery_id"]
            and audit_record["recovery_record_ref_token"] == token
            and audit_record["recovery_record_byte_length"] == len(recovery_raw)
            and audit_record["recovery_record_sha256"] == sha256_hex(recovery_raw),
            "RECOVERY_AUDIT_RAW_PIN_MISMATCH", audit_token)

def validate_recovery_claim_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_backup_recovery_nonce_ledger_entry")
    ctx = _ctx(context, keys=("now", "cross_ledger_fingerprints", "existing_recovery_claim_raw", "recovery_record",
                              "prior_lineage_entries", "audit_raw_by_ref", "raw_by_ref", "previous_audit",
                              "expected_source_anchor_id", "expected_owner_admin_key_id"))
    recovery, recovery_raw = _bound_pair(ctx.recovery_record, "recovery_record")
    _validate_recovery_bindings(record, recovery, ctx)
    _validate_recovery_audit(recovery, recovery_raw, ctx)
    _assert(record["recorded_at"] <= ctx.now and record["recorded_at"] <= recovery["authorized_at"] <= ctx.now,
            "RECOVERY_TIME_ORDER_INVALID", "claim recorded <= record authorized <= now")
    if ctx.existing_recovery_claim_raw is not None:
        _assert(ctx.existing_recovery_claim_raw == canonical_v1_bytes(record),
                "CONSUMPTION_CONFLICT", "same nonce path exact raw only")

def validate_recovery_record_v043(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_recovery_record")
    ctx = _ctx(context, keys=("now", "cross_ledger_fingerprints", "recovery_claim", "prior_lineage_entries",
                              "audit_raw_by_ref", "raw_by_ref", "previous_audit", "expected_source_anchor_id",
                              "expected_owner_admin_key_id"))
    claim, _ = _bound_pair(ctx.recovery_claim, "recovery_claim")
    _validate_recovery_bindings(claim, record, ctx)
    recovery_raw = canonical_v1_bytes(record)
    _assert(record["authorized_at"] <= ctx.now, "RECOVERY_TIME_ORDER_INVALID", "authorized_at > now")
    _assert(claim["recorded_at"] <= record["authorized_at"], "RECOVERY_CLAIM_RECORD_TIME_REVERSED", "claim before record")
    _validate_recovery_audit(record, recovery_raw, ctx)

SUPPORTED_RECORD_TYPES = (
    "owner_trusted_backup_registry", "owner_trusted_backup_manifest", "owner_trusted_backup_logical_payload",
    "owner_trusted_backup_wrapped_payload", "owner_trusted_backup_creation_receipt", "artifact_copy_pin", "artifact_pins",
    "durability_observation", "owner_backup_key_custody_evidence", "owner_trusted_backup_compiled_pin",
    "owner_backup_build_input_manifest", "owner_trusted_backup_custody_audit_entry", "owner_pre_r1_authorization_decision",
    "owner_authorization_nonce_ledger_entry", "authorization_decision_use_record", "local_operator_authorization_evidence",
    "pre_r1_key_upgrade_proof", "trust_consumption_record", "protected_pre_r1_key_upgrade_journal",
    "migration_backup_evidence", "owner_backup_lineage_entry", "owner_trusted_backup_retirement_record",
    "owner_trusted_backup_recovery_record", "owner_backup_recovery_nonce_ledger_entry", "protected_result",
)

def validate_record(record: Any, record_type: str, *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    _assert(record_type in SUPPORTED_RECORD_TYPES, "RECORD_TYPE_NOT_SUPPORTED", str(record_type))
    # Every CLI record invocation has a closed, versioned context, including
    # records whose semantic rules consume no additional trust context.
    _ctx(context, keys=())
    check_schema(record, record_type)
    if record_type == "owner_trusted_backup_registry":
        validate_registry(record, context=context)
    elif record_type == "owner_trusted_backup_manifest":
        validate_manifest_v043(record, context=context)
    elif record_type == "owner_trusted_backup_logical_payload":
        validate_logical_payload(record)
    elif record_type == "owner_trusted_backup_wrapped_payload":
        validate_wrapped_payload(record)
    elif record_type == "owner_trusted_backup_creation_receipt":
        validate_creation_receipt_v043(record, context=context)
    elif record_type == "artifact_copy_pin":
        validate_artifact_copy_pin_v043(record, context=context)
    elif record_type == "artifact_pins":
        validate_artifact_pins(record, context=context)
    elif record_type == "durability_observation":
        validate_durability_observation_v043(record, context=context)
    elif record_type == "owner_backup_key_custody_evidence":
        validate_custody_evidence_v043(record, context=context)
    elif record_type == "owner_trusted_backup_compiled_pin":
        validate_compiled_pin_v043(record, context=context)
    elif record_type == "owner_backup_build_input_manifest":
        validate_build_input_manifest_v043(record, context=context)
    elif record_type == "owner_trusted_backup_custody_audit_entry":
        validate_audit(record, context=context)
    elif record_type == "owner_pre_r1_authorization_decision":
        validate_authorization_v043(record, context=context)
    elif record_type == "owner_authorization_nonce_ledger_entry":
        validate_nonce_ledger_v043(record, context=context)
    elif record_type == "authorization_decision_use_record":
        validate_state_use_v043(record, context=context)
    elif record_type == "local_operator_authorization_evidence":
        validate_local_auth_evidence_v043(record, context=context)
    elif record_type == "pre_r1_key_upgrade_proof":
        validate_proof_v043(record, context=context)
    elif record_type == "trust_consumption_record":
        validate_trust_consumption_v043(record, context=context)
    elif record_type == "protected_pre_r1_key_upgrade_journal":
        validate_journal_v043(record, context=context)
    elif record_type == "migration_backup_evidence":
        validate_migration_evidence_v043(record, context=context)
    elif record_type == "owner_backup_lineage_entry":
        validate_lineage_entry_v043(record, context=context)
    elif record_type == "owner_trusted_backup_retirement_record":
        validate_retirement_v043(record, context=context)
    elif record_type == "owner_trusted_backup_recovery_record":
        validate_recovery_record_v043(record, context=context)
    elif record_type == "owner_backup_recovery_nonce_ledger_entry":
        validate_recovery_claim_v043(record, context=context)
    elif record_type == "protected_result":
        validate_protected_result(record)
