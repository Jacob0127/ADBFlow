"""Independent TEST_ONLY rule oracle for candidate v0.4.0.

It deliberately does not import validator.py or schema.py. Passing it proves
synthetic rule parity, not real cryptography, custody, ACLs, durability, runtime,
or device behavior.
"""
from __future__ import annotations
from typing import Any, Callable
from .canonical import (ValidationFailure, canonical_v1_bytes, domain_hash, is_hex64, is_uuid,
    parse_der_ecdsa_signature, parse_json, sha256_hex, strict_b64url_decode, utc_time,
    validate_ec_p256_spki, validate_rsa3072_spki, validate_t_relroot)
from .synthetic import verify_synthetic
from .oracle_closed_v045 import closed_schema_ok as _oracle_closed_schema_ok
from .oracle_closed_v045 import forbidden_keys_ok as _oracle_forbidden_keys_ok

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

def registry_key_derivation_ok(record: dict[str, Any]) -> bool:
    try:
        active = {entry["anchor_kind"]: entry for entry in record["entries"] if entry.get("status") == "ACTIVE"}
        admin, source, wrap = active["OWNER_ADMIN"], active["BACKUP_SOURCE"], active["WRAP_KEY"]
        role_ok = (admin.get("key_usage") == "OWNER_ADMIN_REGISTRY_AND_CEREMONY_SIGNING_ONLY" and source.get("key_usage") == "BACKUP_SOURCE_MANIFEST_RECEIPT_SIGNING_ONLY" and wrap.get("key_usage") == "WRAP_KEY_DEK_UNWRAP_ONLY" and all(active[kind].get("private_key_exportable") is False and active[kind].get("private_key_readable_by_runtime") is False for kind in ("OWNER_ADMIN","BACKUP_SOURCE","WRAP_KEY")))
        issuer = next(entry for entry in record["entries"] if entry.get("anchor_kind") == "ISSUER")
        issuer_null = all(issuer.get(field) is None for field in ("owner_source_key_id","owner_admin_key_id","owner_wrap_key_id","custody_evidence_id","custody_evidence_byte_length","custody_evidence_sha256","key_usage","key_protection_profile","private_key_exportable","private_key_readable_by_runtime"))
        return (role_ok and issuer_null and admin["owner_admin_key_id"] == sha256_hex(validate_ec_p256_spki(admin["owner_admin_key_der_spki_b64url"])) and
                source["owner_source_key_id"] == sha256_hex(validate_ec_p256_spki(source["owner_source_key_der_spki_b64url"])) and
                wrap["owner_wrap_key_id"] == sha256_hex(validate_rsa3072_spki(wrap["owner_wrap_public_key_der_spki_b64url"])) and
                len({admin["owner_admin_key_id"], source["owner_source_key_id"], wrap["owner_wrap_key_id"]}) == 3)
    except Exception:
        return False

def logical_payload_ok(record: dict[str, Any]) -> bool:
    try:
        if "key_material_b64url" in record:
            raw = strict_b64url_decode(record["key_material_b64url"], 32)
            return (record.get("backup_purpose") == "PRE_R1_KEY_UPGRADE" and "legacy_raw_b64url" not in record and
                    record.get("key_sha256") == sha256_hex(raw) and record.get("subject_original_sha256") == sha256_hex(raw) and
                    record.get("subject_original_byte_length") == 32 and record.get("key_byte_length") == 32)
        if not {"key_material_b64url", "key_sha256", "key_byte_length"} & set(record):
            raw = strict_b64url_decode(record["legacy_raw_b64url"])
            return (record.get("backup_purpose") == "LEGACY_90C_MIGRATION" and
                    record.get("subject_original_sha256") == sha256_hex(raw) and record.get("subject_original_byte_length") == len(raw))
        return False
    except Exception:
        return False

def protected_result_ok(record: dict[str, Any]) -> bool:
    reason = record.get("reason_code"); state = record.get("result_state"); code = record.get("exit_code")
    verified = record.get("verified"); scope = record.get("verified_scope"); dispatched = record.get("write_dispatched")
    observed = record.get("observed_transition")
    mapping = {"OK": (0, "COMPLETED"), "ROLLBACK_OK": (0, "ROLLED_BACK"), "IDEMPOTENT_OK": (0, "IDEMPOTENT_TERMINAL"), "INVALID_REQUEST": (40, "NOT_RUN")}
    if reason in mapping:
        if (code, state) != mapping[reason]: return False
        if reason == "OK": return verified is True and scope == "KEY_VERIFIER" and dispatched is True and observed is True and record.get("recovery_required") is False and record.get("idempotent_replay") is False
        if reason == "ROLLBACK_OK": return verified is None and scope == "NONE" and dispatched is True and observed is True and record.get("recovery_required") is False and record.get("idempotent_replay") is False
        if reason == "IDEMPOTENT_OK": return type(verified) is bool and scope == ("KEY_VERIFIER" if verified else "NONE") and dispatched is False and observed is False and record.get("recovery_required") is False and record.get("idempotent_replay") is True
        return verified is None and scope == "NONE" and dispatched is False and observed is False and record.get("recovery_required") is False and record.get("idempotent_replay") is False
    if reason not in {"MODE_NOT_ALLOWED","BACKUP_SOURCE_NOT_FOUND","BACKUP_SOURCE_AMBIGUOUS","BACKUP_VERIFICATION_FAILED","OWNER_TRUST_CONFIGURATION_INVALID","STATE_INTEGRITY_FAILURE","CONSUMPTION_CONFLICT","ROLLBACK_NOT_ALLOWED","RECOVERY_REQUIRED","INTERNAL_ERROR"}:
        return False
    if (code, state, verified, scope) != (30, "FAIL", None, "NONE") or record.get("idempotent_replay") is not False: return False
    recovery=record.get("recovery_required")
    if reason=="RECOVERY_REQUIRED": return recovery is True and dispatched is False and observed is False
    if recovery is not False: return False
    if reason in {"MODE_NOT_ALLOWED","BACKUP_SOURCE_NOT_FOUND","BACKUP_SOURCE_AMBIGUOUS","OWNER_TRUST_CONFIGURATION_INVALID","CONSUMPTION_CONFLICT","ROLLBACK_NOT_ALLOWED"}: return dispatched is False and observed is False
    return (dispatched,observed) in {(False,False),(True,False),(True,True)}

def audit_ok(record: dict[str, Any], *, previous: tuple[dict[str, Any], bytes] | None, expected_anchor: str | None,
             expected_admin: str | None, expected_lineage: str | None = None) -> bool:
    try:
        if not is_uuid(record.get("audit_entry_id")) or record.get("owner_source_anchor_id") != expected_anchor or record.get("owner_admin_key_id") != expected_admin: return False
        if expected_lineage is not None and "backup_lineage_id" in record and record.get("backup_lineage_id") != expected_lineage: return False
        if not verify_synthetic(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1"): return False
        seq = record.get("audit_sequence")
        if seq == 1: return previous is None and record.get("previous_audit_entry_ref_token") is None and record.get("previous_audit_entry_sha256") is None
        if previous is None or not isinstance(seq, int) or seq < 2: return False
        prior, raw = previous
        return (prior.get("owner_source_anchor_id") == expected_anchor and prior.get("owner_admin_key_id") == expected_admin and (expected_lineage is None or "backup_lineage_id" not in prior or prior.get("backup_lineage_id") == expected_lineage) and
                prior.get("audit_sequence") == seq - 1 and record.get("previous_audit_entry_ref_token") == "r3audit:" + prior.get("audit_entry_id", "") and
                record.get("previous_audit_entry_sha256") == sha256_hex(raw) and canonical_v1_bytes(prior) == raw)
    except Exception:
        return False

def artifact_pins_semantic_ok(pins: dict[str, Any], audit_raw_by_ref: dict[str, bytes], *, expected_anchor: str | None,
                              expected_admin: str | None) -> bool:
    try:
        rows = pins["artifact_copy_pins"]
        if not copy_pins_ok(rows) or copy_digest(rows) != pins["copy_set_digest"]: return False
        top = pins["custody_audit_entry_ref_token"]
        if any(row["custody_audit_entry_ref_token"] != top for row in rows): return False
        raw = audit_raw_by_ref[top]; audit = parse_canonical_audit_raw(raw, top)
        if len(raw) != pins["audit_entry_byte_length"] or sha256_hex(raw) != pins["audit_entry_sha256"]: return False
        return audit_ok(audit, previous=None, expected_anchor=expected_anchor, expected_admin=expected_admin) and audit.get("audit_action") == "BACKUP_CREATED"
    except Exception:
        return False

def state_use_replay_ok(existing_raw: bytes | None, record: dict[str, Any]) -> bool:
    fields={"record_type","schema_version","contract_id","authorization_decision_token_sha256","authorization_decision_id","authorization_record_id","journal_id","actor_binding_digest","state_root_binding_digest","installation_binding_digest","authority_epoch_state","authority_epoch_pin","owner_admin_key_id","owner_trust_registry_id","owner_trust_registry_sha256","used_at","never_public"}
    try: return set(record)==fields and state_use_shape_ok(record) and utc_time(record.get("used_at","")) is not None and (existing_raw is None or existing_raw == canonical_v1_bytes(record))
    except Exception: return False

def oracle_state_use_bound_ok(record:dict[str,Any],c:dict[str,Any])->bool:
    try:
        required=("now","owner_decision","authorization_evidence","journal","owner_trust_registry","epoch_state","epoch_pin","existing_state_use_raw")
        if any(k not in c for k in required) or not state_use_replay_ok(c["existing_state_use_raw"],record): return False
        decision,dbytes=c["owner_decision"]; auth,abytes=c["authorization_evidence"]; journal,jbytes=c["journal"]; registry,rbytes=c["owner_trust_registry"]
        for obj,raw in ((decision,dbytes),(auth,abytes),(journal,jbytes),(registry,rbytes)):
            if not isinstance(obj,dict) or not isinstance(raw,bytes) or canonical_v1_bytes(obj)!=raw: return False
        token=domain_hash("adbflow.owner_backup.authorization_decision_token.v1",canonical_v1_bytes(decision))
        if token!=record.get("authorization_decision_token_sha256") or not verify_synthetic(decision,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.authorization_decision.v1"): return False
        for k in ("authorization_decision_id","actor_binding_digest","state_root_binding_digest","installation_binding_digest","owner_admin_key_id"):
            if record.get(k)!=decision.get(k): return False
        if auth.get("authorization_decision_token_sha256")!=token or auth.get("authorization_decision_ref_token")!="r3auth:"+decision.get("authorization_decision_id","") or auth.get("authorization_record_id")!=record.get("authorization_record_id") or auth.get("actor_binding_digest")!=record.get("actor_binding_digest") or auth.get("state_root_binding_digest")!=record.get("state_root_binding_digest"): return False
        if journal.get("journal_id")!=record.get("journal_id") or journal.get("authorization_decision_token_sha256")!=token or journal.get("actor_binding_digest")!=record.get("actor_binding_digest") or journal.get("state_root_binding_digest")!=record.get("state_root_binding_digest") or journal.get("installation_binding_digest")!=record.get("installation_binding_digest"): return False
        if registry.get("registry_id")!=record.get("owner_trust_registry_id") or sha256_hex(rbytes)!=record.get("owner_trust_registry_sha256") or registry.get("owner_admin_key_id")!=record.get("owner_admin_key_id") or not registry_key_derivation_ok(registry): return False
        if record.get("authority_epoch_state")!=c["epoch_state"] or record.get("authority_epoch_pin")!=c["epoch_pin"] or journal.get("epoch_state")!=c["epoch_state"] or journal.get("epoch_pin")!=c["epoch_pin"]: return False
        return decision.get("issued_at","z")<=record.get("used_at","")<=c["now"]<decision.get("expires_at","")
    except Exception: return False

def trust_consumption_ok(record: dict[str, Any], subject_raw: bytes | None, existing_raw: bytes | None) -> bool:
    if subject_raw is None: return False
    try:
        subject = parse_json(subject_raw); expected = {"PRE_R1_KEY_UPGRADE_PROOF":"pre_r1_key_upgrade_proof","MIGRATION_BACKUP_EVIDENCE":"migration_backup_evidence"}[record["subject_kind"]]
        mapping = {("PRE_R1_KEY_UPGRADE_PROOF","R1_KEY_COMMITMENT_UPGRADE","EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256"), ("MIGRATION_BACKUP_EVIDENCE","LEGACY_2_0_MIGRATION","EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256")}
        return ((record["subject_kind"],record["operation_kind"],record["subject_digest_input"]) in mapping and subject.get("record_type")==expected and len(subject_raw)==record["subject_raw_byte_length"] and sha256_hex(subject_raw)==record["subject_raw_sha256"] and record.get("rollback_releases_consumption") is False and "authorization_evidence_byte_length" not in record and (existing_raw is None or existing_raw==canonical_v1_bytes(record)))
    except Exception:
        return False

def nonce_ledger_full_ok(record: dict[str, Any], *, previous: tuple[dict[str, Any], bytes] | None,
                          prefix: list[tuple[dict[str, Any], bytes]], cross_fingerprints: set[str]) -> bool:
    seq = record.get("ledger_sequence")
    if type(seq) is not int or seq < 1 or len(prefix) != seq - 1: return False
    if seq == 1:
        if previous is not None or prefix or record.get("previous_ledger_entry_path") is not None or record.get("previous_ledger_entry_sha256") is not None: return False
    else:
        if previous is None or not prefix or prefix[-1] != previous or previous[0].get("ledger_sequence") != seq - 1: return False
        prior, raw = previous
        if record.get("previous_ledger_entry_path") != f"owner-authorization/nonces/{prior.get('decision_nonce_sha256')}.json" or record.get("previous_ledger_entry_sha256") != sha256_hex(raw): return False
    if record.get("nonce_fingerprint") in cross_fingerprints or record.get("nonce_fingerprint") in {item.get("nonce_fingerprint") for item, _ in prefix}: return False
    return nonce_ledger_chain_ok(prefix + [(record, canonical_v1_bytes(record))])

RULES: dict[str, Callable[..., bool]] = {
    "allowed_purposes": allowed_purposes_ok, "der_signature": sig_der_ok, "ciphertext": ciphertext_ok,
    "copy_pins": copy_pins_ok, "relroot": relroot_ok, "c05_policy": c05_policy_ok,
    "nonce_fingerprint": nonce_fingerprint_ok, "nonce_ledger_chain": nonce_ledger_chain_ok,
    "authorization_replay": authorization_replay_ok, "state_use_shape": state_use_shape_ok,
    "lineage_chain": lineage_chain_ok, "retirement": retirement_ok, "recovery_pair": recovery_pair_ok,
    "canonical_self_hash": canonical_self_hash_forbidden,
    "registry_key_derivation": registry_key_derivation_ok, "logical_payload": logical_payload_ok,
    "protected_result": protected_result_ok, "state_use_replay": state_use_replay_ok,
    "trust_consumption": trust_consumption_ok, "nonce_ledger_full": nonce_ledger_full_ok,
}

def evaluate(rule: str, *args: Any, **kwargs: Any) -> bool:
    return bool(RULES[rule](*args, **kwargs))

def wrapped_payload_ok(record: dict[str, Any]) -> bool:
    try:
        nonce=strict_b64url_decode(record.get("nonce_b64url"),12); dek=strict_b64url_decode(record.get("wrapped_dek_b64url"),384)
        tag=strict_b64url_decode(record.get("tag_b64url"),16); cipher=strict_b64url_decode(record.get("ciphertext_b64url"))
        return len(nonce)==12 and len(dek)==384 and len(tag)==16 and type(record.get("logical_payload_byte_length")) is int and len(cipher)==record["logical_payload_byte_length"]
    except Exception: return False

def custody_evidence_ok(record: dict[str, Any]) -> bool:
    try:
        return record.get("private_key_exportable") is False and record.get("private_key_readable_by_runtime") is False and utc_time(record.get("issued_at","")) < utc_time(record.get("valid_until",""))
    except Exception: return False

def decision_ok(record: dict[str, Any], now: str) -> bool:
    try:
        return verify_synthetic(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.authorization_decision.v1") and utc_time(record.get("issued_at","")) <= utc_time(now) < utc_time(record.get("expires_at",""))
    except Exception: return False

def oracle_journal_ok(record:dict[str,Any],c:dict[str,Any])->bool:
    try:
        if "previous_journal_raw" not in c or "observed_journal_outputs" not in c or c.get("now") is None: return False
        utc_time(c["now"]); roles=[x.get("output_role") for x in c["observed_journal_outputs"]]
        if roles!=record.get("planned_new_outputs") or roles!=record.get("planned_old_outputs"): return False
        rev=record.get("revision"); prev_raw=c.get("previous_journal_raw"); phase=record.get("phase"); step=record.get("rollback_step")
        forward=["PREPARED_ACL_ENFORCED","PROOF_WRITE_PENDING","PROOF_VERIFIED","CONSUMPTION_WRITE_PENDING","CONSUMPTION_AUTHORED","COMMITMENT_WRITE_PENDING","COMMITMENT_COMMITTED","VERIFIER_VERIFIED","COMPLETED"]
        if rev==1: return prev_raw is None and record.get("previous_journal_pin") is None and phase=="PREPARED_ACL_ENFORCED" and step=="NONE"
        if not isinstance(prev_raw,bytes) or canonical_v1_bytes(parse_json(prev_raw))!=prev_raw: return False
        prior=parse_json(prev_raw); pin=record.get("previous_journal_pin") or {}
        if prior.get("journal_id")!=record.get("journal_id") or prior.get("revision")!=rev-1 or pin.get("raw_sha256")!=sha256_hex(prev_raw) or pin.get("raw_byte_length")!=len(prev_raw): return False
        if prior.get("phase") in {"COMPLETED","ROLLED_BACK"}: return False
        if phase=="ROLLBACK_REQUIRED": return prior.get("phase") in {"CONSUMPTION_AUTHORED","COMMITMENT_WRITE_PENDING"} and prior.get("consumption_binding_state")=="CONSUMPTION_AUTHORED" and step=="ROLLBACK_PLAN_PERSISTED" and prior.get("observed_verifier_byte_length") is None
        if prior.get("phase")=="ROLLBACK_REQUIRED": return phase=="ROLLED_BACK" and step=="ROLLBACK_FACTS_VERIFIED" and record.get("consumption_binding_state")=="CONSUMPTION_AUTHORED"
        if phase not in forward or forward.index(phase)!=forward.index(prior.get("phase"))+1 or step!="NONE": return False
        return phase not in forward[4:] or record.get("consumption_binding_state")=="CONSUMPTION_AUTHORED"
    except Exception: return False

def oracle_pinned_record_version_ok(record_type:str,record:dict[str,Any],c:dict[str,Any])->bool:
    try:
        if "authorization_evidence_byte_length" in record or "authorization_evidence_sha256" in record: return False
        pins=record["artifact_pins"]; rawmap=c.get("custody_audit_raw_by_ref",{})
        if not artifact_pins_semantic_ok(pins,rawmap,expected_anchor=c.get("expected_source_anchor_id"),expected_admin=c.get("expected_owner_admin_key_id")): return False
        if record_type=="pre_r1_key_upgrade_proof": return record.get("backup_purpose")=="PRE_R1_KEY_UPGRADE" and record.get("verification_result")=="VERIFIED_OWNER_TRUSTED_BACKUP_MATCH" and record.get("source_snapshot_at","z")<=record.get("verified_at","")<record.get("not_after","")
        if record_type=="migration_backup_evidence": return record.get("operation_kind")=="LEGACY_2_0_MIGRATION" and record.get("subject_kind")=="MIGRATION_BACKUP_EVIDENCE" and record.get("backup_purpose")=="LEGACY_90C_MIGRATION" and record.get("backup_manifest_format")=="OWNER_TRUSTED_BACKUP_MANIFEST_V1"
        return False
    except Exception: return False

def oracle_manifest_receipt_ok(record_type:str,record:dict[str,Any],c:dict[str,Any])->bool:
    try:
        mapping={"PRE_R1_KEY_UPGRADE":"PRE_R1_KEY_WITHOUT_VERIFIER","LEGACY_90C_MIGRATION":"LEGACY_90C_MIGRATION"}
        if mapping.get(record.get("backup_purpose"))!=record.get("subject_kind"): return False
        rows=record["artifact_copy_pins"]; top=record["audit_entry_ref_token"] if record_type=="owner_trusted_backup_manifest" else rows[0]["custody_audit_entry_ref_token"]
        if not copy_pins_ok(rows) or copy_digest(rows)!=record["copy_set_digest"] or any(r["custody_audit_entry_ref_token"]!=top for r in rows): return False
        audit_raw=c.get("custody_audit_raw_by_ref",{})[top]; audit=parse_canonical_audit_raw(audit_raw, top)
        if record_type=="owner_trusted_backup_manifest" and (len(audit_raw)!=record["audit_entry_byte_length"] or sha256_hex(audit_raw)!=record["audit_entry_sha256"]): return False
        return audit_ok(audit,previous=None,expected_anchor=c.get("expected_source_anchor_id"),expected_admin=c.get("expected_owner_admin_key_id")) and audit.get("audit_action")=="BACKUP_CREATED" and audit.get("backup_fact_id")==record.get("backup_fact_id")
    except Exception: return False

def oracle_recovery_ok(record_type:str,record:dict[str,Any],c:dict[str,Any])->bool:
    try:
        if record_type=="owner_backup_recovery_nonce_ledger_entry":
            pair=c.get("recovery_record")
            return pair is not None and recovery_pair_ok(record,pair[0]) and pair[0].get("new_backup_rotation_generation")==len(c.get("prior_lineage_entries",()))+1
        if record_type=="owner_trusted_backup_recovery_record":
            pair=c.get("recovery_claim")
            return pair is not None and recovery_pair_ok(pair[0],record)
        return False
    except Exception: return False

def oracle_record_ok(record_type: str, record: dict[str, Any], context: dict[str, Any] | None = None) -> bool:
    """Dispatch independently implemented semantic rules used by executable vectors."""
    if context is None: return False
    c = context
    if record_type == "owner_trusted_backup_registry":
        try:
            now=utc_time(c["now"])
            return registry_key_derivation_ok(record) and all(entry.get("status")!="ACTIVE" or utc_time(entry.get("active_from",""))<=now<utc_time(entry.get("active_until","")) for entry in record.get("entries",[]))
        except Exception: return False
    if record_type == "owner_backup_key_custody_evidence": return custody_evidence_ok(record)
    if record_type == "owner_trusted_backup_wrapped_payload": return wrapped_payload_ok(record)
    if record_type == "owner_trusted_backup_logical_payload": return logical_payload_ok(record)
    if record_type == "protected_result": return protected_result_ok(record)
    if record_type == "owner_trusted_backup_custody_audit_entry": return audit_ok(record,previous=c.get("previous_audit"),expected_anchor=c.get("expected_source_anchor_id"),expected_admin=c.get("expected_owner_admin_key_id"),expected_lineage=c.get("expected_lineage_id"))
    if record_type == "artifact_pins": return artifact_pins_semantic_ok(record,c.get("custody_audit_raw_by_ref",{}),expected_anchor=c.get("expected_source_anchor_id"),expected_admin=c.get("expected_owner_admin_key_id"))
    if record_type == "owner_authorization_nonce_ledger_entry": return nonce_ledger_full_ok(record,previous=c.get("previous_nonce_ledger"),prefix=list(c.get("nonce_ledger_chain",())),cross_fingerprints=set(c.get("cross_ledger_fingerprints",())))
    if record_type == "owner_pre_r1_authorization_decision": return decision_ok(record,c.get("now",""))
    if record_type == "authorization_decision_use_record": return oracle_state_use_bound_ok(record,c)
    if record_type == "trust_consumption_record": return trust_consumption_ok(record,c.get("subject_raw_by_ref",{}).get(record.get("subject_id")),c.get("existing_consumption_raw"))
    if record_type == "owner_trusted_backup_retirement_record": return retirement_ok(record,now=c.get("now",""),fact_copy_ids=c.get("fact_copy_ids"),prior_retire=c.get("prior_retire",False))
    if record_type == "owner_backup_lineage_entry":
        if "previous_lineage_entry" not in c or "previous_manifest_raw" not in c: return False
        gen=record.get("backup_rotation_generation")
        if gen==1: return c["previous_lineage_entry"] is None and c["previous_manifest_raw"] is None and record.get("previous_backup_fact_id") is None and record.get("previous_backup_manifest_sha256") is None
        pair=c["previous_lineage_entry"]; rawm=c["previous_manifest_raw"]
        if not isinstance(pair,tuple) or not isinstance(rawm,bytes): return False
        prior,raw=pair
        return (gen>1 and prior.get("backup_lineage_id")==record.get("backup_lineage_id") and prior.get("backup_rotation_generation")==gen-1 and record.get("previous_backup_fact_id")==prior.get("backup_fact_id") and len(rawm)==prior.get("manifest_byte_length") and sha256_hex(rawm)==prior.get("manifest_sha256")==record.get("previous_backup_manifest_sha256") and canonical_v1_bytes(prior)==raw and verify_synthetic(prior,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.lineage_entry.v1") and verify_synthetic(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.lineage_entry.v1"))
    if record_type=="protected_pre_r1_key_upgrade_journal": return oracle_journal_ok(record,c)
    if record_type in {"pre_r1_key_upgrade_proof","migration_backup_evidence"}: return oracle_pinned_record_version_ok(record_type,record,c)
    if record_type in {"owner_trusted_backup_manifest","owner_trusted_backup_creation_receipt"}: return oracle_manifest_receipt_ok(record_type,record,c)
    if record_type in {"owner_backup_recovery_nonce_ledger_entry","owner_trusted_backup_recovery_record"}: return oracle_recovery_ok(record_type,record,c)
    return False

# ---------------------------------------------------------------------------
# v0.4.3 complete independent oracle.  This code intentionally does not import
# validator.py or schema.py.  Each CLI-supported record type has its own rule
# branch; a missing branch is a rejection, never an implicit pass.
# ---------------------------------------------------------------------------

class _Reject(Exception):
    pass

def _need(value: Any, message: str = "rule rejected") -> None:
    if not value:
        raise _Reject(message)

def _canon(record: Any, raw: Any) -> bool:
    return isinstance(record, dict) and isinstance(raw, bytes) and parse_json(raw) == record and canonical_v1_bytes(record) == raw

def _bound(ctx: dict[str, Any], key: str) -> tuple[dict[str, Any], bytes]:
    pair = ctx[key]
    _need(isinstance(pair, tuple) and len(pair) == 2)
    _need(_canon(pair[0], pair[1]))
    return pair

def _sig(record: dict[str, Any], field: str, label: str, domain: str) -> bool:
    return verify_synthetic(record, field, label, domain)

def _hex(value: Any) -> bool:
    return is_hex64(value)

def _time(value: Any) -> str:
    utc_time(value)
    return value

def _copy_rows(rows: Any) -> bool:
    return copy_pins_ok(rows)

def _roles(registry: dict[str, Any]) -> dict[str, dict[str, Any]]:
    active: dict[str, dict[str, Any]] = {}
    for entry in registry["entries"]:
        if entry.get("status") == "ACTIVE":
            _need(entry["anchor_kind"] not in active)
            active[entry["anchor_kind"]] = entry
    _need(set(active) == {"ISSUER", "BACKUP_SOURCE", "OWNER_ADMIN", "WRAP_KEY"})
    return active

def _registry_source_ok(record: dict[str, Any]) -> bool:
    core = {k: v for k, v in record.items() if k not in {"source_binding_digest", "registry_signature_b64url"}}
    return record["source_binding_digest"] == _domain("adbflow.trust.owner_backup_registry_source_binding.v1", core)

def _registry_good(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    now = _time(ctx["now"])
    _need(_sig(record, "registry_signature_b64url", "OWNER_ADMIN", "adbflow.trust.owner_backup_registry.admin.v1"))
    _need(_registry_source_ok(record) and registry_key_derivation_ok(record))
    _need(record["configured_at"] <= now)
    entries = record["entries"]
    ids = [e["anchor_id"] for e in entries]
    _need(len(ids) == len(set(ids)))
    for entry in entries:
        _need(entry["anchor_binding_digest"] == _domain({
            "ISSUER": "adbflow.trust.owner_pre_r1_issuer_anchor.v1",
            "BACKUP_SOURCE": "adbflow.trust.owner_backup_source_anchor.v1",
            "OWNER_ADMIN": "adbflow.trust.owner_admin_anchor.v1",
            "WRAP_KEY": "adbflow.trust.owner_wrap_key.v1"}[entry["anchor_kind"]], _anchor_core(entry)))
        _need(entry["active_from"] < entry["active_until"])
        if entry["status"] == "ACTIVE":
            _need(_time(entry["active_from"]) <= now < _time(entry["active_until"]))
    active = _roles(record)
    admin, source, wrap, issuer = active["OWNER_ADMIN"], active["BACKUP_SOURCE"], active["WRAP_KEY"], active["ISSUER"]
    _need(admin["owner_admin_key_id"] == sha256_hex(validate_ec_p256_spki(admin["owner_admin_key_der_spki_b64url"])))
    _need(source["owner_source_key_id"] == sha256_hex(validate_ec_p256_spki(source["owner_source_key_der_spki_b64url"])))
    _need(wrap["owner_wrap_key_id"] == sha256_hex(validate_rsa3072_spki(wrap["owner_wrap_public_key_der_spki_b64url"])))
    _need(record["owner_admin_key_id"] == admin["owner_admin_key_id"])
    _need(record["owner_admin_public_key_der_spki_b64url"] == admin["owner_admin_key_der_spki_b64url"])
    _need(len({admin["owner_admin_key_id"], source["owner_source_key_id"], wrap["owner_wrap_key_id"]}) == 3)
    _need(len({admin["owner_admin_key_der_spki_b64url"], source["owner_source_key_der_spki_b64url"], wrap["owner_wrap_public_key_der_spki_b64url"]}) == 3)
    _need(all(issuer.get(field) is None for field in ("owner_source_key_id", "owner_admin_key_id", "owner_wrap_key_id",
        "custody_evidence_id", "custody_evidence_byte_length", "custody_evidence_sha256", "key_usage", "key_protection_profile",
        "private_key_exportable", "private_key_readable_by_runtime")))
    return True

def _anchor_core(entry: dict[str, Any]) -> dict[str, Any]:
    common = {"anchor_id": entry["anchor_id"], "owner_actor_binding_digest": entry["owner_actor_binding_digest"],
        "owner_principal_id": entry["owner_principal_id"], "allowed_actor_kind": "STATE_ROOT_OWNER",
        "allowed_authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None}
    kind = entry["anchor_kind"]
    if kind == "ISSUER":
        return {"schema_version": "owner_pre_r1_issuer_anchor.v1", **common, "issuer_role": "PRE_R1_KEY_UPGRADE_ISSUER"}
    if kind == "BACKUP_SOURCE":
        return {"schema_version": "owner_backup_source_anchor.v1", **common, "backup_source_kind": "OWNER_TRUSTED_DURABLE_BACKUP",
                "owner_source_key_id": entry["owner_source_key_id"], "signature_algorithm": "ECDSA_P256_SHA256_DER"}
    if kind == "OWNER_ADMIN":
        return {"schema_version": "owner_admin_anchor.v1", **common, "owner_admin_key_id": entry["owner_admin_key_id"],
                "owner_admin_key_der_spki_b64url": entry["owner_admin_key_der_spki_b64url"], "signature_algorithm": "ECDSA_P256_SHA256_DER"}
    return {"schema_version": "owner_wrap_key.v1", **common, "owner_wrap_key_id": entry["owner_wrap_key_id"],
            "owner_wrap_public_key_der_spki_b64url": entry["owner_wrap_public_key_der_spki_b64url"],
            "wrapping_algorithm": "RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1", "key_usage": "WRAP_KEY_DEK_UNWRAP_ONLY"}

def _token_fact(token: str) -> str:
    parts = token.split(":")
    _need(len(parts) in {3, 4} and is_uuid(parts[1]))
    return parts[1]

def _audit_good(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    now = _time(ctx["now"])
    _need(_sig(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_trusted_backup.custody_audit_entry.v1"))
    _need(record["owner_source_anchor_id"] == ctx["expected_source_anchor_id"])
    _need(record["owner_admin_key_id"] == ctx["expected_owner_admin_key_id"])
    _need(record["appended_at"] <= now)
    seq = record["audit_sequence"]
    prev_ctx = ctx["previous_audit"]
    if seq == 1:
        _need(prev_ctx is None and record["previous_audit_entry_ref_token"] is None and record["previous_audit_entry_sha256"] is None)
    else:
        _need(prev_ctx is not None and isinstance(prev_ctx, tuple) and len(prev_ctx) == 2)
        prior, prior_raw = prev_ctx
        _need(_canon(prior, prior_raw) and seq == prior["audit_sequence"] + 1)
        _need(record["previous_audit_entry_ref_token"] == "r3audit:" + prior["audit_entry_id"])
        _need(record["previous_audit_entry_sha256"] == sha256_hex(prior_raw))
        _need(prior["owner_source_anchor_id"] == record["owner_source_anchor_id"] and prior["owner_admin_key_id"] == record["owner_admin_key_id"])
        _need(prior["appended_at"] <= record["appended_at"])
        if "backup_lineage_id" in prior and "backup_lineage_id" in record:
            _need(prior["backup_lineage_id"] == record["backup_lineage_id"])
    action = record["audit_action"]
    if action == "BACKUP_CREATED":
        _need(record["backup_lineage_id"] == ctx["expected_lineage_id"])
        _need(_copy_rows(record["artifact_copy_pins"]) and copy_digest(record["artifact_copy_pins"]) == record["copy_set_digest"])
        _need(record["archive_fact_id"] == record["backup_fact_id"])
        _need(all(row["custody_audit_entry_ref_token"] == "r3audit:" + record["audit_entry_id"] for row in record["artifact_copy_pins"]))
    elif action == "RETIREMENT_RECORDED":
        token = record["retirement_record_ref_token"]
        _need(token == "r3retire:" + record["retirement_id"] and token in ctx["raw_by_ref"])
        raw = ctx["raw_by_ref"][token]; obj = parse_json(raw)
        _need(previous_raw_canonical(obj, raw) and obj.get("retirement_id") == record["retirement_id"])
        _need(len(raw) == record["retirement_record_byte_length"] and sha256_hex(raw) == record["retirement_record_sha256"])
    elif action == "RECOVERY_RECORDED":
        token = record["recovery_record_ref_token"]
        _need(token == "r3recovery:" + record["recovery_id"] and token in ctx["raw_by_ref"])
        raw = ctx["raw_by_ref"][token]; obj = parse_json(raw)
        _need(previous_raw_canonical(obj, raw) and obj.get("recovery_id") == record["recovery_id"])
        _need(len(raw) == record["recovery_record_byte_length"] and sha256_hex(raw) == record["recovery_record_sha256"])
    else:
        return False
    return True

def _artifact_good(pins: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(_copy_rows(pins["artifact_copy_pins"]) and copy_digest(pins["artifact_copy_pins"]) == pins["copy_set_digest"])
    top = pins["custody_audit_entry_ref_token"]
    _need(all(row["custody_audit_entry_ref_token"] == top for row in pins["artifact_copy_pins"]))
    _need(top in ctx["custody_audit_raw_by_ref"])
    raw = ctx["custody_audit_raw_by_ref"][top]; audit = parse_canonical_audit_raw(raw, top)
    _need(len(raw) == pins["audit_entry_byte_length"] and sha256_hex(raw) == pins["audit_entry_sha256"])
    _need(_audit_good(audit, ctx))
    _need(audit["audit_action"] == "BACKUP_CREATED" and audit["copy_set_digest"] == pins["copy_set_digest"])
    _need(audit["artifact_copy_pins"] == pins["artifact_copy_pins"])
    _need(audit["owner_admin_key_id"] == pins["owner_admin_key_id"])
    _need(sha256_hex(validate_rsa3072_spki(pins["owner_wrap_public_key_der_spki_b64url"])) == pins["owner_wrap_key_id"])
    facts = {_token_fact(row["manifest_ref_token"]) for row in pins["artifact_copy_pins"]}
    _need(len(facts) == 1 and audit["backup_fact_id"] == next(iter(facts)))
    token = pins["lineage_entry_ref_token"]
    _need(token in ctx["lineage_raw_by_ref"])
    lineage_raw = ctx["lineage_raw_by_ref"][token]; lineage = parse_json(lineage_raw)
    _need(len(lineage_raw) == pins["lineage_entry_byte_length"] and sha256_hex(lineage_raw) == pins["lineage_entry_sha256"])
    _need(previous_raw_canonical(lineage, lineage_raw))
    _need(token == f"r3lineage:{lineage['backup_lineage_id']}:{lineage['backup_fact_id']}")
    _need(lineage["backup_fact_id"] == next(iter(facts)))
    _need(_lineage_good(lineage, {"now": ctx["now"], "previous_lineage_entry": ctx.get("previous_lineage_entry"),
        "previous_manifest_raw": ctx.get("previous_manifest_raw"), "prior_lineage_entries": ctx.get("prior_lineage_entries", ()),
        "expected_owner_admin_key_id": ctx["expected_owner_admin_key_id"]}))
    return True

def oracle_registry_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _registry_good(record, ctx)

def oracle_custody_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(record["issued_at"] < record["valid_until"] and record["key_id"] == record["public_key_der_spki_sha256"])
    _need(record["private_key_exportable"] is False and record["private_key_readable_by_runtime"] is False)
    profiles = {"OWNER_ADMIN": {"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"},
                "BACKUP_SOURCE": {"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"},
                "WRAP_KEY": {"WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1"}}
    _need(record["provider_profile"] in profiles[record["key_role"]])
    if record["provider"] == "WINDOWS_CNG_NONEXPORTABLE":
        _need(record["provider_profile"].startswith("WINDOWS_CNG_") and record["provider_attestation_type"] == "WINDOWS_CNG_NONEXPORTABLE_POLICY")
    else:
        _need(record["provider_profile"] == "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1" and record["provider_attestation_type"] == "APPROVED_SERVICE_ATTESTATION")
    return True

def oracle_wrapped_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(record["archive_fact_id"] == record["backup_fact_id"])
    _need(wrapped_payload_ok(record))
    _need(is_hex64(record["owner_wrap_key_id"]) and is_hex64(record["logical_payload_sha256"]))
    return True

def oracle_logical_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return logical_payload_ok(record) and canonical_self_hash_forbidden(record)

def oracle_copy_pin_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    cid = record["copy_id"]
    for suffix, key in (("manifest", "manifest_ref_token"), ("creation-receipt", "creation_receipt_ref_token"),
                        ("stored-payload", "stored_payload_ref_token"), ("audit-entry", "copy_audit_entry_ref_token")):
        _need(record[key].startswith("r3backup-copy:") and record[key].endswith(f":{cid}:{suffix}") and _token_fact(record[key]))
    _need(record["custody_audit_entry_ref_token"].startswith("r3audit:"))
    _need(type(record["stored_payload_byte_length"]) is int and record["stored_payload_byte_length"] > 0 and is_hex64(record["stored_payload_sha256"]))
    return True

def oracle_durability_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(is_uuid(record["copy_id"]) and record["volume_or_medium_token"].startswith("r3vol:"))
    _need(record["medium_profile"] == "OWNER_APPROVED_WRAPPED_MEDIUM_V1")
    _need(type(record["reopen_read_byte_length"]) is int and record["reopen_read_byte_length"] >= 0 and is_hex64(record["reopen_read_sha256"]))
    _need(all(type(record[k]) is bool for k in ("payload_write_completed", "payload_file_fsync_observed", "directory_metadata_flush_observed", "reopen_identity_match")))
    return True

def oracle_artifact_pins_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _artifact_good(record, ctx)

def oracle_audit_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _audit_good(record, ctx)

def previous_raw_canonical(record: dict[str, Any], raw: bytes) -> bool:
    try:
        return parse_json(raw) == record and canonical_v1_bytes(record) == raw
    except Exception:
        return False

def parse_canonical_audit_raw(raw: bytes, ref: str) -> dict[str, Any]:
    """Independent oracle check: exact outer audit raw must re-encode as canonical V1."""
    _need(isinstance(raw, bytes), ref)
    record = parse_json(raw)
    _need(previous_raw_canonical(record, raw), ref)
    return record

def _decision_good(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    now = _time(ctx["now"])
    _need(record["issued_at"] < record["expires_at"])
    _need(_sig(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.authorization_decision.v1"))
    _need(record["issued_at"] <= now < record["expires_at"])
    return True

def _registry_bound(ctx: dict[str, Any]) -> tuple[dict[str, Any], bytes]:
    registry, raw = _bound(ctx, "owner_trust_registry")
    _registry_good(registry, ctx)
    return registry, raw

def _local_auth_good(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    decision, _ = _bound(ctx, "owner_decision")
    registry, registry_raw = _registry_bound(ctx)
    _decision_good(decision, ctx)
    token = _domain("adbflow.owner_backup.authorization_decision_token.v1", decision)
    _need(record["authorization_decision_token_sha256"] == token)
    _need(record["authorization_decision_ref_token"] == "r3auth:" + decision["authorization_decision_id"])
    _need(record["actor_binding_digest"] == decision["actor_binding_digest"] and record["state_root_binding_digest"] == decision["state_root_binding_digest"])
    _need(record["authorization_record_id"] != decision["authorization_decision_id"])
    _need(record["trust_anchor_registry_id"] == registry["registry_id"]
          and record["trust_anchor_registry_byte_length"] == len(registry_raw)
          and record["trust_anchor_registry_sha256"] == sha256_hex(registry_raw))
    _need(record["actor_trust_anchor_id"] == _roles(registry)["ISSUER"]["anchor_id"])
    _need(decision["issued_at"] <= record["issued_at"] <= ctx["now"] < decision["expires_at"])
    return True

def oracle_decision_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _decision_good(record, ctx)

def oracle_local_auth_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _local_auth_good(record, ctx)

def oracle_nonce_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    seq = record["ledger_sequence"]
    prefix = list(ctx["nonce_ledger_chain"]); previous = ctx["previous_nonce_ledger"]
    _need(_sig(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.authorization_nonce_ledger_entry.v1"))
    if seq == 1:
        _need(previous is None and prefix == [] and record["previous_ledger_entry_path"] is None and record["previous_ledger_entry_sha256"] is None)
    else:
        _need(previous is not None and len(prefix) == seq - 1 and prefix[-1] == previous)
        for index, (item, raw) in enumerate(prefix, 1):
            _need(item["ledger_sequence"] == index and previous_raw_canonical(item, raw))
            _need(_sig(item, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.authorization_nonce_ledger_entry.v1"))
            if index > 1:
                prev_item, prev_raw = prefix[index - 2]
                _need(item["previous_ledger_entry_path"] == f"owner-authorization/nonces/{prev_item['decision_nonce_sha256']}.json")
                _need(item["previous_ledger_entry_sha256"] == sha256_hex(prev_raw))
        prev, prev_raw = previous
        _need(seq == prev["ledger_sequence"] + 1)
        _need(record["previous_ledger_entry_path"] == f"owner-authorization/nonces/{prev['decision_nonce_sha256']}.json")
        _need(record["previous_ledger_entry_sha256"] == sha256_hex(prev_raw))
    fingers = [item["nonce_fingerprint"] for item, _ in prefix] + [record["nonce_fingerprint"]]
    _need(len(fingers) == len(set(fingers)) and record["nonce_fingerprint"] not in ctx["cross_ledger_fingerprints"])
    _need(len({item["authorization_decision_id"] for item, _ in prefix} | {record["authorization_decision_id"]}) == len(prefix) + 1)
    return True

def _journal_binding(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(record["record_type"] == "protected_pre_r1_key_upgrade_journal")
    _need(is_uuid(record["journal_id"]) and is_hex64(record["authorization_decision_token_sha256"])
          and is_hex64(record["actor_binding_digest"]) and is_hex64(record["state_root_binding_digest"])
          and is_hex64(record["installation_binding_digest"]) and isinstance(record["phase"], str))
    return True

def oracle_state_use_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _decision_good(_bound(ctx, "owner_decision")[0], ctx)
    decision, _ = _bound(ctx, "owner_decision")
    auth, auth_raw = _bound(ctx, "authorization_evidence")
    journal, _ = _bound(ctx, "journal")
    registry, registry_raw = _registry_bound(ctx)
    _local_auth_good(auth, ctx)
    _journal_binding(journal, ctx)
    token = _domain("adbflow.owner_backup.authorization_decision_token.v1", decision)
    _need(record["authorization_decision_token_sha256"] == token)
    for key in ("authorization_decision_id", "actor_binding_digest", "state_root_binding_digest", "installation_binding_digest", "owner_admin_key_id"):
        _need(record[key] == decision[key])
    _need(auth["authorization_decision_token_sha256"] == token and auth["authorization_record_id"] == record["authorization_record_id"])
    _need(auth["actor_binding_digest"] == record["actor_binding_digest"] and auth["state_root_binding_digest"] == record["state_root_binding_digest"])
    _need(record["journal_id"] == journal["journal_id"] and journal["authorization_decision_token_sha256"] == token)
    _need(journal["authorization_evidence_record_sha256"] == sha256_hex(auth_raw)
          and journal["authorization_evidence_record_byte_length"] == len(auth_raw))
    _need(journal["actor_binding_digest"] == record["actor_binding_digest"]
          and journal["state_root_binding_digest"] == record["state_root_binding_digest"]
          and journal["installation_binding_digest"] == record["installation_binding_digest"])
    _need(record["owner_trust_registry_id"] == registry["registry_id"] and record["owner_trust_registry_sha256"] == sha256_hex(registry_raw)
          and record["owner_admin_key_id"] == registry["owner_admin_key_id"])
    _need(record["authority_epoch_state"] == ctx["epoch_state"] == journal["epoch_state"]
          and record["authority_epoch_pin"] == ctx["epoch_pin"] == journal["epoch_pin"])
    _need(decision["issued_at"] <= journal["created_at"] <= record["used_at"] <= ctx["now"] < decision["expires_at"])
    if ctx["existing_state_use_raw"] is not None:
        _need(ctx["existing_state_use_raw"] == canonical_v1_bytes(record))
    return True

FORWARD_PHASES = ["PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED", "CONSUMPTION_WRITE_PENDING",
                  "CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"]

def oracle_journal_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    now = _time(ctx["now"])
    _artifact_good(record["artifact_pins"], ctx)
    registry, registry_raw = _registry_bound(ctx)
    _need(record["owner_trust_registry_id"] == registry["registry_id"]
          and record["owner_trust_registry_byte_length"] == len(registry_raw)
          and record["owner_trust_registry_sha256"] == sha256_hex(registry_raw))
    _need(record["artifact_pins"]["owner_admin_key_id"] == registry["owner_admin_key_id"])
    roles = ["AUTH_KEY", "AUTHORITY_VERIFIER", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"]
    _need([x["output_role"] for x in record["planned_old_outputs"]] == roles and [x["output_role"] for x in record["planned_new_outputs"]] == roles)
    observed = ctx["observed_journal_outputs"]
    _need(len(observed) == 4 and list(observed) == record["planned_new_outputs"])
    _need(record["created_at"] <= record["updated_at"] <= now)
    _need(record["journal_revision_ref"].startswith(f"auth/journal-revisions/{record['journal_id']}/{record['revision']}-"))
    rev = record["revision"]; prev_raw = ctx["previous_journal_raw"]
    if rev == 1:
        _need(prev_raw is None and record["previous_journal_pin"] is None and record["phase"] == "PREPARED_ACL_ENFORCED")
    else:
        _need(isinstance(prev_raw, bytes) and prev_raw is not None)
        prior = parse_json(prev_raw)
        _need(previous_raw_canonical(prior, prev_raw))
        pin = record["previous_journal_pin"]
        _need(pin is not None and pin["journal_id"] == record["journal_id"] == prior["journal_id"]
              and pin["revision"] == rev - 1 == prior["revision"] and pin["raw_byte_length"] == len(prev_raw)
              and pin["raw_sha256"] == sha256_hex(prev_raw) and pin["journal_revision_ref"] == prior["journal_revision_ref"])
        _need(record["created_at"] == prior["created_at"] and prior["updated_at"] <= record["updated_at"])
        _need(prior["phase"] not in {"COMPLETED", "ROLLED_BACK"})
        pphase, cphase = prior["phase"], record["phase"]
        if pphase == "ROLLBACK_REQUIRED":
            if prior["rollback_step"] == "ROLLBACK_PLAN_PERSISTED":
                _need(cphase == "ROLLBACK_REQUIRED" and record["rollback_step"] == "ROLLBACK_VERIFIER_ABSENT_VERIFIED")
            elif prior["rollback_step"] == "ROLLBACK_VERIFIER_ABSENT_VERIFIED":
                _need(cphase == "ROLLED_BACK" and record["rollback_step"] == "ROLLBACK_FACTS_VERIFIED")
            else:
                return False
        elif cphase == "ROLLBACK_REQUIRED":
            _need(pphase in {"CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING"}
                  and prior["consumption_binding_state"] == "CONSUMPTION_AUTHORED"
                  and record["rollback_step"] == "ROLLBACK_PLAN_PERSISTED"
                  and prior["observed_verifier_byte_length"] is None and prior["observed_verifier_sha256"] is None)
        else:
            _need(cphase in FORWARD_PHASES and FORWARD_PHASES.index(cphase) == FORWARD_PHASES.index(pphase) + 1
                  and record["rollback_step"] == "NONE")
    phase = record["phase"]
    expected = ("PLANNED_BEFORE_CONSUMPTION" if phase in {"PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED"}
                else "CONSUMPTION_WRITE_PENDING" if phase == "CONSUMPTION_WRITE_PENDING" else "CONSUMPTION_AUTHORED")
    _need(record["consumption_binding_state"] == expected and record["rollback_step"] == (
        record["rollback_step"] if phase in {"ROLLBACK_REQUIRED", "ROLLED_BACK"} else "NONE"))
    if expected == "CONSUMPTION_AUTHORED":
        _need(record["authored_consumption_event_id"] == record["planned_consumption_event_id"]
              and record["authored_consumption_ref"] == record["planned_consumption_ref"]
              and record["authored_consumption_byte_length"] == record["planned_consumption_byte_length"]
              and record["authored_consumption_sha256"] == record["planned_consumption_sha256"]
              and record["backup_consumed_at"] is not None and record["created_at"] <= record["backup_consumed_at"] <= record["updated_at"])
    if phase in {"VERIFIER_VERIFIED", "COMPLETED"}:
        _need(record["observed_verifier_byte_length"] == record["planned_verifier_byte_length"]
              and record["observed_verifier_sha256"] == record["planned_verifier_sha256"])
    else:
        _need(record["observed_verifier_byte_length"] is None and record["observed_verifier_sha256"] is None)
    _need(record["observed_key_sha256"] in {None, record["key_sha256"]})
    if phase == "ROLLBACK_REQUIRED":
        _need(record["rollback_step"] in {"ROLLBACK_PLAN_PERSISTED", "ROLLBACK_VERIFIER_ABSENT_VERIFIED"})
    elif phase == "ROLLED_BACK":
        _need(record["rollback_step"] == "ROLLBACK_FACTS_VERIFIED")
    else:
        _need(record["rollback_step"] == "NONE")
    return True

def _lineage_prefix(entries: tuple[tuple[dict[str, Any], bytes], ...], lineage_id: str, admin: str) -> dict[str, Any] | None:
    _need(isinstance(entries, tuple))
    prior = None; facts = set(); manifests = set()
    for generation, (entry, raw) in enumerate(entries, 1):
        _need(isinstance(entry, dict) and previous_raw_canonical(entry, raw))
        _need(_sig(entry, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.lineage_entry.v1"))
        _need(entry["backup_rotation_generation"] == generation and entry["backup_lineage_id"] == lineage_id and entry["owner_admin_key_id"] == admin)
        if generation == 1:
            _need(entry["previous_backup_fact_id"] is None and entry["previous_backup_manifest_sha256"] is None)
        else:
            _need(entry["previous_backup_fact_id"] == prior["backup_fact_id"] and entry["previous_backup_manifest_sha256"] == prior["manifest_sha256"])
        _need(entry["backup_fact_id"] not in facts and entry["manifest_sha256"] not in manifests)
        facts.add(entry["backup_fact_id"]); manifests.add(entry["manifest_sha256"]); prior = entry
    return prior

def _lineage_good(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(_sig(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.lineage_entry.v1"))
    _need(record["owner_admin_key_id"] == ctx["expected_owner_admin_key_id"])
    _need(record["recorded_at"] <= _time(ctx["now"]))
    gen = record["backup_rotation_generation"]; entries = ctx["prior_lineage_entries"]
    if gen == 1:
        _need(ctx["previous_lineage_entry"] is None and ctx["previous_manifest_raw"] is None and entries == ())
        _need(record["previous_backup_fact_id"] is None and record["previous_backup_manifest_sha256"] is None)
        _lineage_prefix((), record["backup_lineage_id"], ctx["expected_owner_admin_key_id"])
    else:
        _need(ctx["previous_lineage_entry"] is not None and ctx["previous_manifest_raw"] is not None)
        previous, previous_raw = ctx["previous_lineage_entry"]
        _need(len(entries) == gen - 1 and (_lineage_prefix(entries, record["backup_lineage_id"], ctx["expected_owner_admin_key_id"]) == previous))
        _need(entries[-1] == ctx["previous_lineage_entry"])
        manifest_raw = ctx["previous_manifest_raw"]
        _need(len(manifest_raw) == previous["manifest_byte_length"] and sha256_hex(manifest_raw) == previous["manifest_sha256"] == record["previous_backup_manifest_sha256"])
        _need(record["previous_backup_fact_id"] == previous["backup_fact_id"] and record["manifest_sha256"] != previous["manifest_sha256"])
        _need(record["backup_fact_id"] not in {entry["backup_fact_id"] for entry, _ in entries})
    return True

def oracle_lineage_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _lineage_good(record, ctx)

def oracle_compiled_pin_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    registry, raw = _registry_bound(ctx)
    _need(record["owner_trust_registry_id"] == registry["registry_id"]
          and record["owner_trust_registry_byte_length"] == len(raw)
          and record["owner_trust_registry_sha256"] == sha256_hex(raw))
    roles = _roles(registry); source, admin, wrap = roles["BACKUP_SOURCE"], roles["OWNER_ADMIN"], roles["WRAP_KEY"]
    _need(record["owner_admin_key_id"] == admin["owner_admin_key_id"]
          and record["owner_admin_public_key_der_spki_b64url"] == admin["owner_admin_key_der_spki_b64url"])
    _need(record["owner_wrap_key_id"] == wrap["owner_wrap_key_id"]
          and record["owner_wrap_public_key_der_spki_b64url"] == wrap["owner_wrap_public_key_der_spki_b64url"])
    _need(record["allowed_purposes"] == ["LEGACY_90C_MIGRATION", "PRE_R1_KEY_UPGRADE"] and relroot_ok(record["owner_backup_source_fixed_relative_root"]))
    sr = record["allowed_source_anchors"]; wr = record["allowed_wrap_keys"]; vols = record["allowed_copy_volume_tokens"]
    _need(sr == sorted(sr, key=lambda row: row["anchor_id"].encode("utf-8")) and len({r["anchor_id"] for r in sr}) == len(sr))
    _need(wr == sorted(wr, key=lambda row: row["anchor_id"].encode("utf-8")) and len({r["anchor_id"] for r in wr}) == len(wr))
    _need(vols == sorted(vols) and len(set(vols)) == len(vols))
    _need({"anchor_id": source["anchor_id"], "anchor_binding_digest": source["anchor_binding_digest"],
           "owner_source_key_id": source["owner_source_key_id"]} in sr)
    _need({"anchor_id": wrap["anchor_id"], "anchor_binding_digest": wrap["anchor_binding_digest"],
           "owner_wrap_key_id": wrap["owner_wrap_key_id"], "owner_wrap_public_key_der_spki_b64url": wrap["owner_wrap_public_key_der_spki_b64url"],
           "key_protection_profile": wrap["key_protection_profile"]} in wr)
    _need(c05_policy_ok(record))
    return True

def oracle_build_input_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    rows = record["source_tree_inventory"]
    paths = [row["relative_path"] for row in rows]
    _need(paths == sorted(paths, key=lambda p: p.encode("utf-8")) and len(set(paths)) == len(paths))
    for path in paths:
        _need(path and not path.startswith(("/", "\\")) and "\\" not in path and ":" not in path
              and all(part not in {"", ".", ".."} for part in path.split("/")))
    _need(is_hex64(record["pin_core_sha256"]) and is_hex64(record["generated_pin_module_sha256"]) and is_hex64(record["wheel_sha256"]))
    return True

def _subject_auth(ctx: dict[str, Any], actor: str, root: str, token: str, source: str) -> tuple[dict[str, Any], bytes, dict[str, Any], bytes, dict[str, Any]]:
    decision, _ = _bound(ctx, "owner_decision")
    auth, auth_raw = _bound(ctx, "authorization_evidence")
    registry, registry_raw = _registry_bound(ctx)
    _decision_good(decision, ctx); _local_auth_good(auth, ctx)
    _need(_domain("adbflow.owner_backup.authorization_decision_token.v1", decision) == token)
    _need(auth["authorization_decision_token_sha256"] == token and auth["actor_binding_digest"] == actor and auth["state_root_binding_digest"] == root)
    _need(decision["actor_binding_digest"] == actor and decision["state_root_binding_digest"] == root)
    _need(auth["authorization_source"] == source == decision["authorization_source"] and auth["operation_scope"] == decision["operation_scope"])
    return decision, auth_raw, auth, registry_raw, registry

def _receipt_good(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(_sig(record, "owner_source_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.receipt.v1"))
    token = "r3backup:" + record["backup_fact_id"] + ":creation-receipt"
    _need(token in ctx["raw_by_ref"] and previous_raw_canonical(record, ctx["raw_by_ref"][token]))
    _need(record["archive_fact_id"] == record["backup_fact_id"])
    _need(record["source_snapshot_at"] <= record["payload_write_completed_at"] <= record["created_at"] <= ctx["now"])
    mapping = {"PRE_R1_KEY_UPGRADE": "PRE_R1_KEY_WITHOUT_VERIFIER", "LEGACY_90C_MIGRATION": "LEGACY_90C_MIGRATION"}
    _need(record["subject_kind"] == mapping[record["backup_purpose"]])
    gen = record["backup_rotation_generation"]
    pn = record["previous_backup_fact_id"] is None and record["previous_backup_manifest_sha256"] is None
    _need((gen == 1 and pn) or (gen > 1 and not pn))
    rows = record["artifact_copy_pins"]
    _need(_copy_rows(rows) and copy_digest(rows) == record["copy_set_digest"])
    audit_tokens = {row["custody_audit_entry_ref_token"] for row in rows}
    _need(len(audit_tokens) == 1 and len(rows) == len(record["durability_observations"]))
    audit_token = next(iter(audit_tokens))
    for row in rows:
        for suffix, key in (("manifest", "manifest_ref_token"), ("creation-receipt", "creation_receipt_ref_token"),
                            ("stored-payload", "stored_payload_ref_token"), ("audit-entry", "copy_audit_entry_ref_token")):
            _need(row[key].startswith("r3backup-copy:" + record["backup_fact_id"] + ":") and row[key].endswith(":" + row["copy_id"] + ":" + suffix))
        _need(row["stored_payload_byte_length"] == record["stored_payload_byte_length"] and row["stored_payload_sha256"] == record["stored_payload_sha256"])
    _need(audit_token in ctx["custody_audit_raw_by_ref"])
    audit_raw = ctx["custody_audit_raw_by_ref"][audit_token]; audit = parse_canonical_audit_raw(audit_raw, audit_token)
    _need(_audit_good(audit, {**ctx, "expected_lineage_id": record["backup_lineage_id"]}))
    raw = canonical_v1_bytes(record)
    _need(audit["audit_action"] == "BACKUP_CREATED" and audit["backup_fact_id"] == record["backup_fact_id"]
          and audit["archive_fact_id"] == record["archive_fact_id"] and audit["backup_lineage_id"] == record["backup_lineage_id"]
          and audit["backup_rotation_generation"] == gen and audit["creation_receipt_id"] == record["receipt_id"]
          and audit["creation_receipt_byte_length"] == len(raw) and audit["creation_receipt_sha256"] == sha256_hex(raw)
          and audit["copy_set_digest"] == record["copy_set_digest"] and audit["artifact_copy_pins"] == rows)
    obs = {row["copy_id"]: row for row in record["durability_observations"]}
    _need(set(obs) == {row["copy_id"] for row in rows})
    for row in rows:
        o = obs[row["copy_id"]]
        _need(o["volume_or_medium_token"] == row["volume_or_medium_token"]
              and all(o[k] is True for k in ("payload_write_completed", "payload_file_fsync_observed", "directory_metadata_flush_observed", "reopen_identity_match"))
              and o["reopen_read_byte_length"] == row["stored_payload_byte_length"] and o["reopen_read_sha256"] == row["stored_payload_sha256"])
    registry, _ = _registry_bound(ctx); roles = _roles(registry); source, admin, wrap = roles["BACKUP_SOURCE"], roles["OWNER_ADMIN"], roles["WRAP_KEY"]
    _need(record["owner_source_anchor_id"] == source["anchor_id"] == ctx["expected_source_anchor_id"]
          and record["owner_source_binding_digest"] == source["anchor_binding_digest"] and record["owner_source_key_id"] == source["owner_source_key_id"])
    _need(record["owner_actor_binding_digest"] == source["owner_actor_binding_digest"] == admin["owner_actor_binding_digest"])
    _need(record["owner_wrap_key_id"] == wrap["owner_wrap_key_id"])
    _need(record["storage_protection_profile"] == "OWNER_APPROVED_WRAPPED_MEDIUM_V1")
    _need(record["wrapping_profile_id"] == "OWNER_CNG_PROTECTED_PAYLOAD_V1" and record["wrapping_profile_version"] == "1.0")
    _need(record["wrapping_algorithm"] == "RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1")
    _need(record["retention_not_before"] > record["created_at"] and c05_policy_ok(record))
    return True

def _manifest_good(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(_sig(record, "manifest_signature_b64url", "BACKUP_SOURCE", "adbflow.owner_trusted_backup.manifest.v1"))
    mapping = {"PRE_R1_KEY_UPGRADE": "PRE_R1_KEY_WITHOUT_VERIFIER", "LEGACY_90C_MIGRATION": "LEGACY_90C_MIGRATION"}
    _need(record["subject_kind"] == mapping[record["backup_purpose"]] and record["archive_fact_id"] == record["backup_fact_id"])
    token = "r3backup:" + record["backup_fact_id"] + ":creation-receipt"
    _need(token in ctx["raw_by_ref"])
    receipt_raw = ctx["raw_by_ref"][token]; receipt = parse_json(receipt_raw)
    _need(previous_raw_canonical(receipt, receipt_raw) and _receipt_good(receipt, ctx))
    _need(len(receipt_raw) == record["creation_receipt_byte_length"] and sha256_hex(receipt_raw) == record["creation_receipt_sha256"])
    for key in ("backup_fact_id", "archive_fact_id", "backup_purpose", "subject_kind", "subject_original_byte_length", "subject_original_sha256",
                "owner_actor_binding_digest", "owner_source_anchor_id", "owner_source_binding_digest", "owner_source_key_id",
                "logical_payload_byte_length", "logical_payload_sha256", "stored_payload_byte_length", "stored_payload_sha256",
                "storage_protection_profile", "wrapping_profile_id", "wrapping_profile_version", "wrapping_algorithm", "owner_wrap_key_id",
                "backup_lineage_id", "backup_rotation_generation", "previous_backup_fact_id", "previous_backup_manifest_sha256",
                "artifact_copy_pins", "copy_set_digest", "retention_policy_id", "retention_not_before", "owner_recovery_policy"):
        _need(record[key] == receipt[key])
    _need(record["creation_receipt_ref_token"] == token and record["source_snapshot_at"] == receipt["source_snapshot_at"])
    _need(receipt["created_at"] <= record["manifest_generated_at"] <= ctx["now"])
    audit_token = record["audit_entry_ref_token"]; _need(audit_token in ctx["custody_audit_raw_by_ref"])
    audit_raw = ctx["custody_audit_raw_by_ref"][audit_token]; audit = parse_canonical_audit_raw(audit_raw, audit_token)
    _need(len(audit_raw) == record["audit_entry_byte_length"] and sha256_hex(audit_raw) == record["audit_entry_sha256"])
    _need(_audit_good(audit, ctx))
    rows = record["artifact_copy_pins"]
    _need(_copy_rows(rows) and copy_digest(rows) == record["copy_set_digest"] and all(r["custody_audit_entry_ref_token"] == audit_token for r in rows))
    _need(all(r["stored_payload_byte_length"] == record["stored_payload_byte_length"] and r["stored_payload_sha256"] == record["stored_payload_sha256"] for r in rows))
    _need(audit["audit_action"] == "BACKUP_CREATED" and audit["backup_fact_id"] == record["backup_fact_id"]
          and audit["archive_fact_id"] == record["archive_fact_id"] and audit["backup_lineage_id"] == record["backup_lineage_id"]
          and audit["backup_rotation_generation"] == record["backup_rotation_generation"]
          and audit["creation_receipt_id"] == receipt["receipt_id"] and audit["creation_receipt_byte_length"] == len(receipt_raw)
          and audit["creation_receipt_sha256"] == sha256_hex(receipt_raw) and audit["copy_set_digest"] == record["copy_set_digest"]
          and audit["artifact_copy_pins"] == rows)
    registry, registry_raw = _registry_bound(ctx); roles = _roles(registry); source, admin, wrap = roles["BACKUP_SOURCE"], roles["OWNER_ADMIN"], roles["WRAP_KEY"]
    _need(record["owner_trust_registry_id"] == registry["registry_id"] and record["owner_trust_registry_byte_length"] == len(registry_raw)
          and record["owner_trust_registry_sha256"] == sha256_hex(registry_raw))
    _need(record["owner_source_anchor_id"] == source["anchor_id"] == ctx["expected_source_anchor_id"]
          and record["owner_source_binding_digest"] == source["anchor_binding_digest"] and record["owner_source_key_id"] == source["owner_source_key_id"])
    _need(record["owner_actor_binding_digest"] == source["owner_actor_binding_digest"] == admin["owner_actor_binding_digest"])
    _need(record["owner_wrap_key_id"] == wrap["owner_wrap_key_id"])
    _need(record["retention_not_before"] > record["manifest_generated_at"] and c05_policy_ok(record))
    gen = record["backup_rotation_generation"]
    pn = record["previous_backup_fact_id"] is None and record["previous_backup_manifest_sha256"] is None
    _need((gen == 1 and pn) or (gen > 1 and not pn))
    return True

def oracle_receipt_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _receipt_good(record, ctx)

def oracle_manifest_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _manifest_good(record, ctx)

def _proof_good(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(record["backup_purpose"] == "PRE_R1_KEY_UPGRADE" and record["issuer_kind"] == "STATE_ROOT_OWNER")
    _need(record["source_snapshot_at"] <= record["verified_at"] < record["not_after"]
          and record["verified_at"] <= ctx["now"] < record["not_after"])
    _artifact_good(record["artifact_pins"], ctx)
    decision, auth_raw, auth, registry_raw, registry = _subject_auth(ctx, record["actor_binding_digest"],
        record["state_root_binding_digest"], record["authorization_decision_token_sha256"], record["authorization_source"])
    _need(record["issuer_binding_digest"] == record["actor_binding_digest"] == decision["actor_binding_digest"])
    _need(record["authorization_evidence_ref_token"] == "r3auth-evidence:" + auth["authorization_record_id"]
          and record["authorization_evidence_record_byte_length"] == len(auth_raw)
          and record["authorization_evidence_record_sha256"] == sha256_hex(auth_raw))
    roles = _roles(registry); source, issuer, admin, wrap = roles["BACKUP_SOURCE"], roles["ISSUER"], roles["OWNER_ADMIN"], roles["WRAP_KEY"]
    _need(record["owner_source_anchor_id"] == source["anchor_id"] and record["owner_source_binding_digest"] == source["anchor_binding_digest"]
          and record["owner_source_key_id"] == source["owner_source_key_id"] and record["issuer_anchor_id"] == issuer["anchor_id"]
          and record["issuer_anchor_binding_digest"] == issuer["anchor_binding_digest"]
          and record["owner_trust_registry_id"] == registry["registry_id"] and record["owner_trust_registry_byte_length"] == len(registry_raw)
          and record["owner_trust_registry_sha256"] == sha256_hex(registry_raw))
    pins = record["artifact_pins"]
    _need(pins["owner_wrap_key_id"] == wrap["owner_wrap_key_id"] and pins["owner_admin_key_id"] == admin["owner_admin_key_id"]
          and pins["owner_wrap_public_key_der_spki_b64url"] == wrap["owner_wrap_public_key_der_spki_b64url"])
    journal, _ = _bound(ctx, "journal"); _journal_binding(journal, ctx)
    _need(journal["proof_id"] == record["proof_id"] and journal["backup_fact_id"] == record["backup_fact_id"]
          and journal["backup_purpose"] == record["backup_purpose"]
          and journal["authorization_decision_token_sha256"] == record["authorization_decision_token_sha256"]
          and journal["authorization_evidence_record_byte_length"] == len(auth_raw) and journal["authorization_evidence_record_sha256"] == sha256_hex(auth_raw)
          and journal["authorization_evidence_ref_token"] == record["authorization_evidence_ref_token"]
          and journal["actor_binding_digest"] == record["actor_binding_digest"] and journal["state_root_binding_digest"] == record["state_root_binding_digest"]
          and journal["owner_source_anchor_id"] == record["owner_source_anchor_id"] and journal["issuer_anchor_id"] == record["issuer_anchor_id"]
          and journal["key_sha256"] == record["key_sha256"] and journal["backup_manifest_ref_token"] == record["backup_manifest_ref_token"]
          and journal["backup_manifest_byte_length"] == record["backup_manifest_byte_length"] and journal["backup_manifest_sha256"] == record["backup_manifest_sha256"]
          and journal["creation_receipt_ref_token"] == record["creation_receipt_ref_token"] and journal["creation_receipt_byte_length"] == record["creation_receipt_byte_length"]
          and journal["creation_receipt_sha256"] == record["creation_receipt_sha256"]
          and journal["logical_payload_byte_length"] == record["logical_payload_byte_length"] and journal["logical_payload_sha256"] == record["logical_payload_sha256"]
          and journal["stored_payload_byte_length"] == record["stored_payload_byte_length"] and journal["stored_payload_sha256"] == record["stored_payload_sha256"]
          and journal["ceremony_id"] == record["ceremony_id"] and journal["ceremony_nonce"] == record["ceremony_nonce"]
          and journal["ceremony_sequence"] == record["ceremony_sequence"] and journal["compiled_pin_sha256"] == record["compiled_pin_sha256"]
          and journal["deployment_binding_digest"] == record["deployment_binding_digest"])
    manifest_token = record["backup_manifest_ref_token"]
    _need(manifest_token == "r3backup:" + record["backup_fact_id"] + ":manifest" and manifest_token in ctx["raw_by_ref"])
    manifest_raw = ctx["raw_by_ref"][manifest_token]; manifest = parse_json(manifest_raw)
    _need(previous_raw_canonical(manifest, manifest_raw) and _manifest_good(manifest, ctx))
    _need(len(manifest_raw) == record["backup_manifest_byte_length"] and sha256_hex(manifest_raw) == record["backup_manifest_sha256"])
    for key in ("backup_fact_id", "backup_purpose", "owner_source_anchor_id", "owner_source_binding_digest", "owner_source_key_id",
                "logical_payload_byte_length", "logical_payload_sha256", "stored_payload_byte_length", "stored_payload_sha256",
                "creation_receipt_ref_token", "creation_receipt_byte_length", "creation_receipt_sha256"):
        _need(record[key] == manifest[key])
    _need(manifest["manifest_generated_at"] <= record["verified_at"])
    receipt_token = record["creation_receipt_ref_token"]
    _need(receipt_token in ctx["raw_by_ref"] and receipt_token == "r3backup:" + record["backup_fact_id"] + ":creation-receipt")
    receipt_raw = ctx["raw_by_ref"][receipt_token]
    _need(len(receipt_raw) == record["creation_receipt_byte_length"] and sha256_hex(receipt_raw) == record["creation_receipt_sha256"])
    _need(_receipt_good(parse_json(receipt_raw), ctx))
    _need(pins["owner_admin_key_id"] == ctx["expected_owner_admin_key_id"])
    return True

def oracle_proof_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _proof_good(record, ctx)

def _migration_good(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(record["backup_purpose"] == "LEGACY_90C_MIGRATION" and record["operation_kind"] == "LEGACY_2_0_MIGRATION"
          and record["subject_kind"] == "MIGRATION_BACKUP_EVIDENCE" and record["issuer_kind"] == "STATE_ROOT_OWNER")
    _need(record["source_snapshot_at"] <= record["source_cutoff_at"] <= record["verified_at"] < record["not_after"]
          and record["verified_at"] <= ctx["now"] < record["not_after"] and record["owner_source_signature_verified"] is True)
    _artifact_good(record["artifact_pins"], ctx)
    pins = record["artifact_pins"]
    _need(record["audit_entry_ref_token"] == pins["custody_audit_entry_ref_token"]
          and record["audit_entry_byte_length"] == pins["audit_entry_byte_length"] and record["audit_entry_sha256"] == pins["audit_entry_sha256"])
    _need(record["creation_receipt_ref_token"] == "r3backup:" + record["backup_fact_id"] + ":creation-receipt")
    _, auth_raw, auth, registry_raw, registry = _subject_auth(ctx, record["actor_binding_digest"], record["state_root_binding_digest"],
        record["authorization_decision_token_sha256"], record["authorization_source"])
    _need(record["issuer_binding_digest"] == record["actor_binding_digest"])
    _need(record["authorization_evidence_ref_token"] == "r3auth-evidence:" + auth["authorization_record_id"]
          and record["authorization_evidence_record_byte_length"] == len(auth_raw) and record["authorization_evidence_record_sha256"] == sha256_hex(auth_raw))
    roles = _roles(registry); source, issuer, admin, wrap = roles["BACKUP_SOURCE"], roles["ISSUER"], roles["OWNER_ADMIN"], roles["WRAP_KEY"]
    _need(record["backup_source_anchor_id"] == source["anchor_id"] and record["backup_source_binding_digest"] == source["anchor_binding_digest"]
          and record["owner_source_key_id"] == source["owner_source_key_id"] and record["issuer_anchor_id"] == issuer["anchor_id"]
          and record["trust_anchor_registry_id"] == registry["registry_id"] and record["trust_anchor_registry_byte_length"] == len(registry_raw)
          and record["trust_anchor_registry_sha256"] == sha256_hex(registry_raw) and record["owner_wrap_key_id"] == wrap["owner_wrap_key_id"]
          and pins["owner_admin_key_id"] == admin["owner_admin_key_id"])
    _need(record["actor_binding_digest"] == source["owner_actor_binding_digest"] == admin["owner_actor_binding_digest"])
    gen = record["backup_rotation_generation"]; pn = record["previous_backup_fact_id"] is None and record["previous_backup_manifest_sha256"] is None
    _need((gen == 1 and pn) or (gen > 1 and not pn))
    receipt_token = record["creation_receipt_ref_token"]; _need(receipt_token in ctx["raw_by_ref"])
    receipt_raw = ctx["raw_by_ref"][receipt_token]; receipt = parse_json(receipt_raw)
    _need(previous_raw_canonical(receipt, receipt_raw) and _receipt_good(receipt, ctx))
    _need(len(receipt_raw) == record["creation_receipt_byte_length"] and sha256_hex(receipt_raw) == record["creation_receipt_sha256"])
    for key in ("backup_fact_id", "backup_purpose", "logical_payload_byte_length", "logical_payload_sha256",
                "stored_payload_byte_length", "stored_payload_sha256", "storage_protection_profile", "wrapping_profile_id",
                "wrapping_profile_version", "wrapping_algorithm", "owner_wrap_key_id", "backup_lineage_id", "backup_rotation_generation",
                "previous_backup_fact_id", "previous_backup_manifest_sha256"):
        _need(record[key] == receipt[key])
    _need(receipt["artifact_copy_pins"] == pins["artifact_copy_pins"] and receipt["created_at"] <= record["verified_at"])
    audit_token = record["audit_entry_ref_token"]; audit_raw = ctx["custody_audit_raw_by_ref"][audit_token]; audit = parse_canonical_audit_raw(audit_raw, audit_token)
    _need(audit.get("audit_action") == "BACKUP_CREATED" and audit["backup_fact_id"] == record["backup_fact_id"]
          and audit["backup_lineage_id"] == record["backup_lineage_id"] and audit["backup_rotation_generation"] == gen
          and audit["creation_receipt_id"] == receipt["receipt_id"] and audit["creation_receipt_byte_length"] == len(receipt_raw)
          and audit["creation_receipt_sha256"] == sha256_hex(receipt_raw) and audit["copy_set_digest"] == pins["copy_set_digest"]
          and audit["artifact_copy_pins"] == pins["artifact_copy_pins"])
    journal, _ = _bound(ctx, "journal")
    if journal.get("record_type") == "protected_pre_r1_key_upgrade_journal":
        _journal_binding(journal, ctx)
        _need(journal["authorization_decision_token_sha256"] == record["authorization_decision_token_sha256"]
              and journal["authorization_evidence_record_byte_length"] == len(auth_raw) and journal["authorization_evidence_record_sha256"] == sha256_hex(auth_raw)
              and journal["actor_binding_digest"] == record["actor_binding_digest"] and journal["state_root_binding_digest"] == record["state_root_binding_digest"]
              and journal["compiled_pin_sha256"] == record["compiled_pin_sha256"] and journal["deployment_binding_digest"] == record["deployment_binding_digest"])
        installation = journal["installation_binding_digest"]
    else:
        _need(journal.get("record_type") == "legacy_migration_journal" and is_uuid(journal.get("journal_id"))
              and journal.get("actor_binding_digest") == record["actor_binding_digest"]
              and journal.get("state_root_binding_digest") == record["state_root_binding_digest"]
              and journal.get("backup_evidence_id") == record["evidence_id"]
              and journal.get("backup_evidence_byte_length") == len(canonical_v1_bytes(record))
              and journal.get("backup_evidence_sha256") == sha256_hex(canonical_v1_bytes(record))
              and journal.get("qa_harness_ref") is None and isinstance(journal.get("phase"), str))
        installation = journal.get("installation_binding_digest", ctx.get("expected_installation_binding_digest"))
    if ctx.get("expected_installation_binding_digest") is not None:
        _need(installation == ctx["expected_installation_binding_digest"])
    return True

def oracle_migration_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return _migration_good(record, ctx)

def oracle_trust_consumption_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(record["qa_harness_ref"] is None and record["actor_kind"] == "STATE_ROOT_OWNER" and record["rollback_releases_consumption"] is False)
    subject_raw = ctx["subject_raw_by_ref"].get(record["subject_id"])
    _need(isinstance(subject_raw, bytes))
    subject = parse_json(subject_raw)
    _need(isinstance(subject, dict) and previous_raw_canonical(subject, subject_raw))
    _need(len(subject_raw) == record["subject_raw_byte_length"] and sha256_hex(subject_raw) == record["subject_raw_sha256"])
    branch = {"PRE_R1_KEY_UPGRADE_PROOF": ("pre_r1_key_upgrade_proof", "R1_KEY_COMMITMENT_UPGRADE", "EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256", "proof_id"),
              "MIGRATION_BACKUP_EVIDENCE": ("migration_backup_evidence", "LEGACY_2_0_MIGRATION", "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256", "evidence_id")}
    expected_type, operation, digest, id_field = branch[record["subject_kind"]]
    _need(record["operation_kind"] == operation and record["subject_digest_input"] == digest)
    _need(subject.get("record_type") == expected_type and subject.get(id_field) == record["subject_id"])
    if expected_type == "pre_r1_key_upgrade_proof":
        _proof_good(subject, ctx)
    else:
        _migration_good(subject, ctx)
    decision, auth_raw, auth, registry_raw, registry = _subject_auth(ctx, record["actor_binding_digest"],
        record["state_root_binding_digest"], record["authorization_decision_token_sha256"], subject["authorization_source"])
    _need(record["actor_binding_digest"] == subject["actor_binding_digest"] and record["state_root_binding_digest"] == subject["state_root_binding_digest"]
          and record["authorization_decision_token_sha256"] == subject["authorization_decision_token_sha256"]
          and record["authorization_evidence_ref_token"] == subject["authorization_evidence_ref_token"]
          and record["authorization_evidence_record_byte_length"] == subject["authorization_evidence_record_byte_length"] == len(auth_raw)
          and record["authorization_evidence_record_sha256"] == subject["authorization_evidence_record_sha256"] == sha256_hex(auth_raw)
          and record["authorization_evidence_ref_token"] == "r3auth-evidence:" + auth["authorization_record_id"])
    _need(record["actor_trust_anchor_id"] == subject["issuer_anchor_id"])
    roles = _roles(registry); issuer, source = roles["ISSUER"], roles["BACKUP_SOURCE"]
    _need(record["actor_trust_anchor_id"] == issuer["anchor_id"] and record["owner_source_anchor_id"] == source["anchor_id"]
          and record["trust_anchor_registry_id"] == registry["registry_id"] and record["trust_anchor_registry_byte_length"] == len(registry_raw)
          and record["trust_anchor_registry_sha256"] == sha256_hex(registry_raw))
    if expected_type == "pre_r1_key_upgrade_proof":
        _need(subject["owner_source_anchor_id"] == record["owner_source_anchor_id"] and subject["issuer_anchor_id"] == record["actor_trust_anchor_id"])
    else:
        _need(subject["issuer_anchor_id"] == record["actor_trust_anchor_id"] and subject["backup_source_anchor_id"] == record["owner_source_anchor_id"]
              and subject["owner_source_key_id"] == source["owner_source_key_id"])
    journal, _ = _bound(ctx, "journal")
    _need(record["journal_id"] == journal["journal_id"] and journal["actor_binding_digest"] == record["actor_binding_digest"]
          and journal["state_root_binding_digest"] == record["state_root_binding_digest"])
    if expected_type == "pre_r1_key_upgrade_proof":
        _journal_binding(journal, ctx)
        _need(journal["authorization_decision_token_sha256"] == record["authorization_decision_token_sha256"]
              and journal["authorization_evidence_record_byte_length"] == len(auth_raw) and journal["authorization_evidence_record_sha256"] == sha256_hex(auth_raw)
              and journal["proof_id"] == subject["proof_id"] and journal["backup_fact_id"] == subject["backup_fact_id"]
              and journal["installation_binding_digest"] == record["installation_binding_digest"]
              and journal["epoch_state"] == record["authority_epoch_state"] and journal["epoch_pin"] == record["authority_epoch_pin"])
        installation = journal["installation_binding_digest"]
    elif journal.get("record_type") == "protected_pre_r1_key_upgrade_journal":
        _journal_binding(journal, ctx)
        _need(journal["authorization_decision_token_sha256"] == record["authorization_decision_token_sha256"]
              and journal["epoch_state"] == record["authority_epoch_state"] and journal["epoch_pin"] == record["authority_epoch_pin"])
        installation = journal["installation_binding_digest"]
    else:
        _need(journal.get("record_type") == "legacy_migration_journal" and is_uuid(journal.get("journal_id"))
              and journal.get("backup_evidence_id") == record["subject_id"] and journal.get("backup_evidence_byte_length") == len(subject_raw)
              and journal.get("backup_evidence_sha256") == sha256_hex(subject_raw)
              and journal.get("epoch_state") == record["authority_epoch_state"] and journal.get("epoch_pin") == record["authority_epoch_pin"])
        installation = journal.get("installation_binding_digest")
    _need(record["installation_binding_digest"] == ctx["expected_installation_binding_digest"]
          and (installation is None or installation == record["installation_binding_digest"]))
    _need(record["authority_epoch_state"] == ctx["epoch_state"] and record["authority_epoch_pin"] == ctx["epoch_pin"])
    _need(decision["issued_at"] <= subject["verified_at"] <= record["consumed_at"] <= ctx["now"] < decision["expires_at"])
    if ctx["existing_consumption_raw"] is not None:
        _need(ctx["existing_consumption_raw"] == canonical_v1_bytes(record))
    return True

def oracle_retirement_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    _need(_sig(record, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.retirement_record.v1"))
    _need(record["owner_admin_key_id"] == ctx["expected_owner_admin_key_id"])
    _need(record["recorded_at"] >= record["retention_not_before"] and ctx["now"] >= record["retention_not_before"] and record["recorded_at"] <= ctx["now"])
    expected = {"RETIRE_FACT": "CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT", "DESTROY_COPY": "CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION"}
    _need(record["action"] in expected and record["confirmation_text"] == expected[record["action"]])
    if record["action"] == "RETIRE_FACT":
        _need(record["copy_id"] is None)
    else:
        _need(is_uuid(record["copy_id"]) and record["copy_id"] in ctx["fact_copy_ids"] and ctx["prior_retire"] is True)
    token = "r3retire:" + record["retirement_id"]
    _need(token in ctx["raw_by_ref"] and previous_raw_canonical(record, ctx["raw_by_ref"][token]))
    audit_token = record["audit_entry_ref_token"]; _need(audit_token in ctx["audit_raw_by_ref"])
    audit = parse_canonical_audit_raw(ctx["audit_raw_by_ref"][audit_token], audit_token)
    _need(_audit_good(audit, {**ctx, "expected_lineage_id": None}))
    _need(audit["audit_action"] == "RETIREMENT_RECORDED" and audit["retirement_id"] == record["retirement_id"]
          and audit["retirement_record_ref_token"] == token and audit["retirement_record_byte_length"] == len(canonical_v1_bytes(record))
          and audit["retirement_record_sha256"] == sha256_hex(canonical_v1_bytes(record)))
    return True

def _recovery_bindings(claim: dict[str, Any], recovery: dict[str, Any], ctx: dict[str, Any]) -> None:
    _need(_sig(claim, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_nonce_ledger_entry.v1"))
    _need(_sig(recovery, "owner_admin_signature_b64url", "OWNER_ADMIN", "adbflow.owner_backup.recovery_record.v1"))
    _need(claim["owner_admin_key_id"] == recovery["owner_admin_key_id"] == ctx["expected_owner_admin_key_id"])
    for key in ("recovery_id", "prior_backup_fact_id", "new_backup_fact_id", "new_backup_lineage_id", "new_backup_rotation_generation"):
        _need(claim[key] == recovery[key])
    raw_nonce = strict_b64url_decode(recovery["recovery_authorization_nonce"], 32)
    sha = domain_hash("adbflow.owner_backup.recovery_authorization_nonce.v1", raw_nonce)
    fingerprint = domain_hash("adbflow.owner_backup.authorization_nonce_fingerprint.v1", raw_nonce)
    _need(claim["recovery_authorization_nonce_sha256"] == recovery["recovery_authorization_nonce_sha256"] == sha
          and claim["nonce_fingerprint"] == fingerprint and claim["prior_backup_fact_id"] != claim["new_backup_fact_id"])
    entries = ctx["prior_lineage_entries"]
    for entry, raw in entries:
        _need(previous_raw_canonical(entry, raw) and entry["backup_lineage_id"] == recovery["new_backup_lineage_id"])
    tail = _lineage_prefix(entries, recovery["new_backup_lineage_id"], ctx["expected_owner_admin_key_id"])
    if entries:
        _need(recovery["new_backup_rotation_generation"] == len(entries) + 1 and recovery["prior_backup_fact_id"] == tail["backup_fact_id"])
    else:
        _need(recovery["new_backup_rotation_generation"] == 1)
    _need(recovery["new_backup_fact_id"] not in {entry["backup_fact_id"] for entry, _ in entries})
    _need(claim["nonce_fingerprint"] not in ctx["cross_ledger_fingerprints"])

def _recovery_audit(recovery: dict[str, Any], raw: bytes, ctx: dict[str, Any]) -> None:
    token = "r3recovery:" + recovery["recovery_id"]
    _need(token in ctx["raw_by_ref"] and ctx["raw_by_ref"][token] == raw and previous_raw_canonical(recovery, raw))
    audit_token = recovery["audit_entry_ref_token"]; _need(audit_token in ctx["audit_raw_by_ref"])
    audit = parse_canonical_audit_raw(ctx["audit_raw_by_ref"][audit_token], audit_token)
    _need(_audit_good(audit, {**ctx, "expected_lineage_id": None}))
    _need(audit["audit_action"] == "RECOVERY_RECORDED" and audit["recovery_id"] == recovery["recovery_id"]
          and audit["recovery_record_ref_token"] == token and audit["recovery_record_byte_length"] == len(raw)
          and audit["recovery_record_sha256"] == sha256_hex(raw))

def oracle_recovery_claim_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    recovery, raw = _bound(ctx, "recovery_record")
    _recovery_bindings(record, recovery, ctx); _recovery_audit(recovery, raw, ctx)
    _need(record["recorded_at"] <= ctx["now"] and record["recorded_at"] <= recovery["authorized_at"] <= ctx["now"])
    if ctx["existing_recovery_claim_raw"] is not None:
        _need(ctx["existing_recovery_claim_raw"] == canonical_v1_bytes(record))
    return True

def oracle_recovery_record_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    claim, _ = _bound(ctx, "recovery_claim")
    _recovery_bindings(claim, record, ctx)
    _need(record["authorized_at"] <= ctx["now"] and claim["recorded_at"] <= record["authorized_at"])
    _recovery_audit(record, canonical_v1_bytes(record), ctx)
    return True

def oracle_protected_result_v043(record: dict[str, Any], ctx: dict[str, Any]) -> bool:
    return protected_result_ok(record)

_ORACLE_DISPATCH: dict[str, Callable[[dict[str, Any], dict[str, Any]], bool]] = {
    "owner_trusted_backup_registry": oracle_registry_v043,
    "owner_trusted_backup_manifest": oracle_manifest_v043,
    "owner_trusted_backup_logical_payload": oracle_logical_v043,
    "owner_trusted_backup_wrapped_payload": oracle_wrapped_v043,
    "owner_trusted_backup_creation_receipt": oracle_receipt_v043,
    "artifact_copy_pin": oracle_copy_pin_v043,
    "artifact_pins": oracle_artifact_pins_v043,
    "durability_observation": oracle_durability_v043,
    "owner_backup_key_custody_evidence": oracle_custody_v043,
    "owner_trusted_backup_compiled_pin": oracle_compiled_pin_v043,
    "owner_backup_build_input_manifest": oracle_build_input_v043,
    "owner_trusted_backup_custody_audit_entry": oracle_audit_v043,
    "owner_pre_r1_authorization_decision": oracle_decision_v043,
    "owner_authorization_nonce_ledger_entry": oracle_nonce_v043,
    "authorization_decision_use_record": oracle_state_use_v043,
    "local_operator_authorization_evidence": oracle_local_auth_v043,
    "pre_r1_key_upgrade_proof": oracle_proof_v043,
    "trust_consumption_record": oracle_trust_consumption_v043,
    "protected_pre_r1_key_upgrade_journal": oracle_journal_v043,
    "migration_backup_evidence": oracle_migration_v043,
    "owner_backup_lineage_entry": oracle_lineage_v043,
    "owner_trusted_backup_retirement_record": oracle_retirement_v043,
    "owner_trusted_backup_recovery_record": oracle_recovery_record_v043,
    "owner_backup_recovery_nonce_ledger_entry": oracle_recovery_claim_v043,
    "protected_result": oracle_protected_result_v043,
}

_CONTEXT_FIELDS = {
    "context_version", "now", "previous_audit", "expected_source_anchor_id", "expected_owner_admin_key_id",
    "expected_lineage_id", "previous_nonce_ledger", "nonce_ledger_chain", "cross_ledger_fingerprints",
    "custody_audit_raw_by_ref", "existing_state_use_raw", "expected_state_use_identity", "subject_raw_by_ref",
    "existing_consumption_raw", "previous_journal_raw", "observed_journal_outputs", "fact_copy_ids", "prior_retire",
    "existing_recovery_claim_raw", "previous_lineage_entry", "previous_manifest_raw", "owner_decision",
    "authorization_evidence", "journal", "owner_trust_registry", "epoch_state", "epoch_pin", "recovery_record",
    "recovery_claim", "prior_lineage_entries", "audit_raw_by_ref", "raw_by_ref", "lineage_raw_by_ref",
    "expected_installation_binding_digest",
}

def oracle_record_ok_v043(record_type: str, record: dict[str, Any], context: dict[str, Any] | None = None) -> bool:
    try:
        if context is None or not isinstance(context, dict) or set(context) - _CONTEXT_FIELDS:
            return False
        if context.get("context_version") != "adbflow.r3.akey011.verification_context.v1":
            return False
        if record_type not in _ORACLE_DISPATCH or not isinstance(record, dict):
            return False
        if not oracle_closed_gate_v045(record_type, record):
            return False
        return bool(_ORACLE_DISPATCH[record_type](record, context))
    except Exception:
        return False

oracle_record_ok = oracle_record_ok_v043

def oracle_closed_gate_v045(record_type: str, record: dict[str, Any]) -> bool:
    """Independent recursive closed-object and forbidden-r3-key gate."""
    return _oracle_forbidden_keys_ok(record) and _oracle_closed_schema_ok(record_type, record)
