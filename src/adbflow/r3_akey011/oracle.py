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
        raw = audit_raw_by_ref[top]; audit = parse_json(raw)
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
        audit_raw=c.get("custody_audit_raw_by_ref",{})[top]; audit=parse_json(audit_raw)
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
