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
            "recovery_record", "recovery_claim", "prior_lineage_entries", "audit_raw_by_ref"}
        extra = set(value) - allowed
        if extra: fail("VERIFICATION_CONTEXT_FIELDS_NOT_CLOSED", ",".join(sorted(extra)))
        try:
            return cls(**value)
        except TypeError as exc:
            raise ValidationFailure("VALIDATION_CONTEXT_INVALID", str(exc)) from exc

def _ctx(context: ValidationContext | dict[str, Any] | None, *, keys: tuple[str, ...]) -> ValidationContext:
    if isinstance(context, dict):
        missing = [key for key in keys if key not in context]
        if missing: fail("VERIFICATION_CONTEXT_REQUIRED_FIELD_MISSING", ",".join(missing))
    ctx = context if isinstance(context, ValidationContext) else ValidationContext.from_mapping(context)
    for key in keys:
        if key not in ctx.__dataclass_fields__:
            fail("VALIDATION_CONTEXT_INVALID", key)
        value = getattr(ctx, key)
        if value is None and key in {"now", "previous_audit", "previous_nonce_ledger", "previous_journal_raw", "existing_state_use_raw"}:
            # None is meaningful for genesis/revision-1/exclusive-create. The
            # caller must explicitly construct the context; absence was rejected.
            continue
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
    ctx = _ctx(context, keys=("custody_audit_raw_by_ref",))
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
    audit_record = parse_json(audit_raw)
    validate_audit(audit_record, context={
        "context_version": ctx.context_version, "now": ctx.now, "previous_audit": ctx.previous_audit,
        "expected_source_anchor_id": ctx.expected_source_anchor_id,
        "expected_owner_admin_key_id": ctx.expected_owner_admin_key_id,
        "expected_lineage_id": ctx.expected_lineage_id,
    })
    validate_rsa3072_spki(pins["owner_wrap_public_key_der_spki_b64url"])

def validate_registry(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_registry")
    ctx = _ctx(context, keys=("now",))
    _assert(ctx.now is not None, "REGISTRY_CURRENT_TIME_CONTEXT_REQUIRED", "now")
    validate_primitive_fields(record)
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
    nonce = strict_b64url_decode(record["nonce_b64url"], 12)
    dek = strict_b64url_decode(record["wrapped_dek_b64url"], 384)
    cipher = strict_b64url_decode(record["ciphertext_b64url"])
    tag = strict_b64url_decode(record["tag_b64url"], 16)
    _assert(len(nonce) == 12 and len(dek) == 384 and len(tag) == 16, "WRAPPED_COMPONENT_LENGTH_INVALID", "component length")
    _assert(len(cipher) == record["logical_payload_byte_length"], "CIPHERTEXT_LENGTH_MISMATCH", "GCM ciphertext excludes tag")

def validate_audit(record: dict[str, Any], *, context: ValidationContext | dict[str, Any] | None = None) -> None:
    check_schema(record, "owner_trusted_backup_custody_audit_entry")
    ctx = _ctx(context, keys=("previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id"))
    _assert(ctx.expected_source_anchor_id is not None, "AUDIT_TRUSTED_SOURCE_ANCHOR_CONTEXT_REQUIRED", "expected_source_anchor_id")
    _assert(ctx.expected_owner_admin_key_id is not None, "AUDIT_TRUSTED_ADMIN_CONTEXT_REQUIRED", "expected_owner_admin_key_id")
    validate_primitive_fields(record)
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
        if "backup_lineage_id" in prev and "backup_lineage_id" in record:
            _assert(prev["backup_lineage_id"] == record["backup_lineage_id"], "AUDIT_CROSS_LINEAGE_SPLICE", "previous lineage differs")
        _assert(seq == prev["audit_sequence"] + 1, "AUDIT_SEQUENCE_GAP", "must be consecutive")
        _assert(record["previous_audit_entry_ref_token"] == "r3audit:" + prev["audit_entry_id"], "AUDIT_PREVIOUS_REF_MISMATCH", "ref")
        _assert(record["previous_audit_entry_sha256"] == sha256_hex(raw), "AUDIT_PREVIOUS_SHA_MISMATCH", "sha")
    if record["audit_action"] == "BACKUP_CREATED":
        validate_copy_pins(record["artifact_copy_pins"])
        _assert(record["archive_fact_id"] == record["backup_fact_id"], "AUDIT_ARCHIVE_FACT_MISMATCH", "archive alias")
        _assert(copy_set_digest(record["artifact_copy_pins"]) == record["copy_set_digest"], "AUDIT_COPY_SET_INVALID", "digest")

def previous_raw_canonical(record: dict[str, Any], raw: bytes) -> bool:
    try:
        return parse_json(raw) == record and canonical_v1_bytes(record) == raw
    except ValidationFailure:
        return False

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
