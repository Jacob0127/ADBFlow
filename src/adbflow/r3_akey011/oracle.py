"""Independent TEST_ONLY rule oracle for candidate v0.4.0.

It deliberately does not import validator.py or schema.py. Passing it proves
synthetic rule parity, not real cryptography, custody, ACLs, durability, runtime,
or device behavior.
"""
from __future__ import annotations
from typing import Any, Callable
from .canonical import (ValidationFailure, canonical_v1_bytes, domain_hash, is_hex64, is_uuid,
    parse_der_ecdsa_signature, sha256_hex, strict_b64url_decode, utc_time, validate_t_relroot)
from .synthetic import verify_synthetic

ORACLE_SCOPE = "TEST_ONLY_SYNTHETIC_RULE_PARITY_NOT_PRODUCTION_AUTHORITY"

def _domain(domain: str, obj: Any) -> str:
    return domain_hash(domain, canonical_v1_bytes(obj))

def allowed_purposes_ok(value: Any) -> bool:
    return value == ["LEGACY_90C_MIGRATION", "PRE_R1_KEY_UPGRADE"]

def sig_der_ok(value: Any) -> bool:
    try:
        parse_der_ecdsa_signature(value); return True
    except ValidationFailure:
        return False

def ciphertext_ok(value: Any, logical_length: Any) -> bool:
    try:
        return type(logical_length) is int and logical_length > 0 and len(strict_b64url_decode(value)) == logical_length
    except ValidationFailure:
        return False

def copy_pins_ok(rows: Any) -> bool:
    if not isinstance(rows, list) or len(rows) < 2:
        return False
    ids = [row.get("copy_id") for row in rows if isinstance(row, dict)]
    if len(ids) != len(rows) or ids != sorted(ids, key=lambda item: str(item).encode("utf-8")):
        return False
    if len(set(ids)) != len(ids) or sum(row.get("copy_role") == "PRIMARY" for row in rows) != 1:
        return False
    if len({row.get("volume_or_medium_token") for row in rows}) != len(rows):
        return False
    for row in rows:
        if set(row) & {"audit_entry_ref_token", "durable_copies"}:
            return False
        cid = row.get("copy_id")
        tokens = [row.get(key, "") for key in ("manifest_ref_token", "creation_receipt_ref_token", "stored_payload_ref_token", "copy_audit_entry_ref_token")]
        roles = ("manifest", "creation-receipt", "stored-payload", "audit-entry")
        if any(not token.endswith(":" + str(cid) + ":" + role) for token, role in zip(tokens, roles)):
            return False
        if not is_hex64(row.get("stored_payload_sha256")) or type(row.get("stored_payload_byte_length")) is not int:
            return False
    return True

def copy_digest(rows: list[dict[str, Any]]) -> str:
    return _domain("adbflow.owner_backup.copy_set.v1", rows)

def relroot_ok(value: Any) -> bool:
    try:
        validate_t_relroot(value); return True
    except ValidationFailure:
        return False

def c05_policy_ok(record: dict[str, Any], *, required: bool = True) -> bool:
    if set(record) & {"automatic_recovery", "old_proof_reconstruction", "consumption_release_on_recovery"}:
        return False
    return not required or record.get("owner_recovery_policy") == "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1"

def nonce_fingerprint_ok(nonce: Any, fingerprint: Any) -> bool:
    try:
        return fingerprint == domain_hash("adbflow.owner_backup.authorization_nonce_fingerprint.v1", strict_b64url_decode(nonce, 32))
    except ValidationFailure:
        return False

def nonce_ledger_chain_ok(records: list[tuple[dict[str, Any], bytes]]) -> bool:
    previous_raw: bytes | None = None
    previous: dict[str, Any] | None = None
    for index, (record, raw) in enumerate(records, 1):
        if record.get("ledger_sequence") != index:
            return False
        if index == 1:
            if record.get("previous_ledger_entry_path") is not None or record.get("previous_ledger_entry_sha256") is not None:
                return False
        else:
            if previous_raw is None or previous is None or record.get("previous_ledger_entry_path") != f"owner-authorization/nonces/{previous.get('decision_nonce_sha256')}.json":
                return False
            if record.get("previous_ledger_entry_sha256") != sha256_hex(previous_raw):
                return False
        if not verify_synthetic(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.authorization_nonce_ledger_entry.v1"):
            return False
        previous, previous_raw = record, raw
    return True

def authorization_replay_ok(old_record: dict[str, Any] | None, old_raw: bytes | None,
                            new_record: dict[str, Any], new_raw: bytes, *,
                            cross_ledger_fingerprints: set[str] | None = None) -> bool:
    if cross_ledger_fingerprints and new_record.get("nonce_fingerprint") in cross_ledger_fingerprints:
        return False
    if old_record is None:
        return old_raw is None
    return old_record == new_record and old_raw == new_raw

def state_use_shape_ok(record: dict[str, Any]) -> bool:
    state = record.get("authority_epoch_state"); pin = record.get("authority_epoch_pin")
    if state == "PINNED":
        return type(pin) is int and pin >= 0
    return state == "UNINITIALIZED_VERIFIED" and pin is None

def lineage_chain_ok(entries: list[dict[str, Any]], manifest_raw_by_sha: dict[str, bytes]) -> bool:
    previous: dict[str, Any] | None = None
    for generation, entry in enumerate(entries, 1):
        if entry.get("backup_rotation_generation") != generation:
            return False
        if not verify_synthetic(entry, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.lineage_entry.v1"):
            return False
        if generation == 1:
            if entry.get("previous_backup_fact_id") is not None or entry.get("previous_backup_manifest_sha256") is not None:
                return False
        else:
            if previous is None or entry.get("previous_backup_fact_id") != previous.get("backup_fact_id"):
                return False
            if entry.get("previous_backup_manifest_sha256") != previous.get("manifest_sha256"):
                return False
        raw = manifest_raw_by_sha.get(entry.get("manifest_sha256"))
        if raw is None or len(raw) != entry.get("manifest_byte_length") or sha256_hex(raw) != entry.get("manifest_sha256"):
            return False
        previous = entry
    return True

def authoritative_next_generation(entries: list[dict[str, Any]]) -> int | None:
    for generation, entry in enumerate(entries, 1):
        if entry.get("backup_rotation_generation") != generation:
            return None
        if generation > 1 and (entry.get("previous_backup_fact_id") != entries[generation - 2].get("backup_fact_id") or
                              entry.get("previous_backup_manifest_sha256") != entries[generation - 2].get("manifest_sha256")):
            return None
    return len(entries) + 1

def retirement_ok(record: dict[str, Any], *, now: str, fact_copy_ids: list[str] | None = None,
                  prior_retire: bool = False) -> bool:
    action = record.get("action")
    expected = {"RETIRE_FACT": "CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT",
                "DESTROY_COPY": "CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION"}
    if action not in expected or record.get("confirmation_text") != expected[action]:
        return False
    if action == "RETIRE_FACT":
        if record.get("copy_id") is not None:
            return False
    elif not is_uuid(record.get("copy_id")) or (fact_copy_ids is not None and record["copy_id"] not in fact_copy_ids) or not prior_retire:
        return False
    try:
        if record.get("recorded_at", "") < record.get("retention_not_before", "") or now < record.get("retention_not_before", ""):
            return False
        utc_time(record["recorded_at"]); utc_time(record["retention_not_before"])
    except Exception:
        return False
    return verify_synthetic(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.retirement_record.v1")

def recovery_pair_ok(claim: dict[str, Any], recovery: dict[str, Any]) -> bool:
    if any(claim.get(key) != recovery.get(key) for key in
           ["recovery_id", "prior_backup_fact_id", "new_backup_fact_id", "new_backup_lineage_id", "new_backup_rotation_generation"]):
        return False
    try:
        raw = strict_b64url_decode(recovery.get("recovery_authorization_nonce"), 32)
        sha = domain_hash("adbflow.owner_backup.recovery_authorization_nonce.v1", raw)
        fingerprint = domain_hash("adbflow.owner_backup.authorization_nonce_fingerprint.v1", raw)
    except ValidationFailure:
        return False
    if claim.get("recovery_authorization_nonce_sha256") != sha or recovery.get("recovery_authorization_nonce_sha256") != sha:
        return False
    if claim.get("nonce_fingerprint") != fingerprint or claim.get("prior_backup_fact_id") == claim.get("new_backup_fact_id"):
        return False
    return (verify_synthetic(claim, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_nonce_ledger_entry.v1") and
            verify_synthetic(recovery, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_record.v1"))

def canonical_self_hash_forbidden(record: dict[str, Any]) -> bool:
    return not (set(record) & {"self_sha256", "record_sha256", "own_raw_sha256"})

RULES: dict[str, Callable[..., bool]] = {
    "allowed_purposes": allowed_purposes_ok, "der_signature": sig_der_ok, "ciphertext": ciphertext_ok,
    "copy_pins": copy_pins_ok, "relroot": relroot_ok, "c05_policy": c05_policy_ok,
    "nonce_fingerprint": nonce_fingerprint_ok, "nonce_ledger_chain": nonce_ledger_chain_ok,
    "authorization_replay": authorization_replay_ok, "state_use_shape": state_use_shape_ok,
    "lineage_chain": lineage_chain_ok, "retirement": retirement_ok, "recovery_pair": recovery_pair_ok,
    "canonical_self_hash": canonical_self_hash_forbidden,
}

def evaluate(rule: str, *args: Any, **kwargs: Any) -> bool:
    return bool(RULES[rule](*args, **kwargs))
