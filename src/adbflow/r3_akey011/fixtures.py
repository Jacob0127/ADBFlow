"""Deterministic TEST_ONLY synthetic fixtures. No real key or Owner resource."""
from __future__ import annotations
import hashlib
from typing import Any
from .canonical import (P256_B, P256_P, b64url_encode, canonical_v1_bytes, domain_hash,
    sha256_hex, strict_b64url_decode, validate_ec_p256_spki, validate_rsa3072_spki)
from .synthetic import sign_record

def uid(n: int) -> str:
    return f"{n:08x}-0000-4000-8000-{n:012x}"
def h(label: str) -> str:
    return sha256_hex(("TEST_ONLY:" + label).encode("utf-8"))
def nonce(label: str) -> str:
    return b64url_encode(hashlib.sha256(("TEST_ONLY_NONCE:" + label).encode("ascii")).digest())
def _tlv(tag: int, body: bytes) -> bytes:
    length = len(body); enc = bytes([length]) if length < 128 else bytes([0x80 | ((length.bit_length()+7)//8)]) + length.to_bytes((length.bit_length()+7)//8, "big")
    return bytes([tag]) + enc + body
def _int(value: int) -> bytes:
    raw = value.to_bytes(max(1, (value.bit_length()+7)//8), "big")
    return _tlv(0x02, b"\x00" + raw if raw[0] & 0x80 else raw)
def p256_spki(label: str) -> tuple[str, bytes]:
    x = 1 + int(h("curve-" + label)[:8], 16)
    while True:
        rhs = (pow(x, 3, P256_P) - 3*x + P256_B) % P256_P
        y = pow(rhs, (P256_P+1)//4, P256_P)
        if y*y % P256_P == rhs: break
        x += 1
    point = b"\x04" + x.to_bytes(32,"big") + y.to_bytes(32,"big")
    alg = _tlv(0x30, bytes.fromhex("06072a8648ce3d0201") + bytes.fromhex("06082a8648ce3d030107"))
    raw = _tlv(0x30, alg + _tlv(0x03, b"\x00"+point)); validate_ec_p256_spki(b64url_encode(raw)); return b64url_encode(raw), raw
def rsa3072_spki() -> tuple[str, bytes]:
    modulus = (1<<3071) | int(h("rsa")[:32],16) | 1
    alg = _tlv(0x30, bytes.fromhex("06092a864886f70d010101") + b"\x05\x00")
    pub = _tlv(0x30, _int(modulus) + _int(65537)); raw = _tlv(0x30, alg + _tlv(0x03,b"\x00"+pub))
    validate_rsa3072_spki(b64url_encode(raw)); return b64url_encode(raw), raw

ADMIN_SPKI_B64, ADMIN_SPKI = p256_spki("admin"); SOURCE_SPKI_B64, SOURCE_SPKI = p256_spki("source"); WRAP_SPKI_B64, WRAP_SPKI = rsa3072_spki()
ADMIN_KEY = sha256_hex(ADMIN_SPKI); SOURCE_KEY = sha256_hex(SOURCE_SPKI); WRAP_KEY = sha256_hex(WRAP_SPKI)
FACT = uid(101); COPY_A, COPY_B = uid(201), uid(202); LINEAGE = uid(301); AUDIT_ID = uid(401)
ADMIN_ANCHOR, SOURCE_ANCHOR, WRAP_ANCHOR, ISSUER_ANCHOR = uid(501), uid(502), uid(503), uid(504)

def copy_pins(fact: str=FACT, payload: bytes=b"payload") -> list[dict[str,Any]]:
    rows=[]
    for index,cid in enumerate((COPY_A,COPY_B)):
        rows.append({"copy_id":cid,"copy_role":"PRIMARY" if index==0 else "SECONDARY_REDUNDANT","volume_or_medium_token":"r3vol:"+uid(601+index),
            "manifest_ref_token":f"r3backup-copy:{fact}:{cid}:manifest","creation_receipt_ref_token":f"r3backup-copy:{fact}:{cid}:creation-receipt",
            "stored_payload_ref_token":f"r3backup-copy:{fact}:{cid}:stored-payload","copy_audit_entry_ref_token":f"r3backup-copy:{fact}:{cid}:audit-entry",
            "custody_audit_entry_ref_token":"r3audit:"+AUDIT_ID,"stored_payload_byte_length":len(payload),"stored_payload_sha256":sha256_hex(payload)})
    return rows
def copy_digest(rows:list[dict[str,Any]])->str:
    return domain_hash("adbflow.owner_backup.copy_set.v1",canonical_v1_bytes(rows))
def artifact_pins(fact:str=FACT,payload:bytes=b"payload",audit_raw:bytes|None=None,lineage_raw:bytes=b'{"TEST_ONLY":"lineage"}')->dict[str,Any]:
    if audit_raw is None: audit_raw=canonical_v1_bytes(audit_backup()[0])
    rows=copy_pins(fact,payload)
    return {"wrapped_payload_profile_id":"OWNER_CNG_PROTECTED_PAYLOAD_V1","wrapped_payload_profile_version":"1.0",
        "wrapped_payload_algorithm":"RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1","owner_wrap_key_id":WRAP_KEY,
        "owner_wrap_public_key_der_spki_b64url":WRAP_SPKI_B64,"artifact_copy_pins":rows,"copy_set_digest":copy_digest(rows),
        "custody_audit_entry_ref_token":"r3audit:"+AUDIT_ID,"audit_entry_byte_length":len(audit_raw),"audit_entry_sha256":sha256_hex(audit_raw),
        "lineage_entry_ref_token":f"r3lineage:{LINEAGE}:{fact}","lineage_entry_byte_length":len(lineage_raw),"lineage_entry_sha256":sha256_hex(lineage_raw),
        "owner_admin_key_id":ADMIN_KEY,"owner_trust_registry_signature_sha256":h("registry-signature-bytes")}

def _common_entry(kind:str,anchor:str)->dict[str,Any]:
    return {"anchor_id":anchor,"anchor_kind":kind,"owner_actor_binding_digest":h("actor"),"owner_principal_id":"S-1-5-21-1000-2000-3000-500",
        "allowed_actor_kind":"STATE_ROOT_OWNER","allowed_authorization_source":"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","qa_harness_ref":None,
        "active_from":"2026-12-01T00:00:00.000000Z","active_until":"2027-12-01T00:00:00.000000Z","status":"ACTIVE","never_public":True}
def anchor_digest(entry:dict[str,Any])->str:
    common={k:entry[k] for k in ("anchor_id","owner_actor_binding_digest","owner_principal_id","allowed_actor_kind","allowed_authorization_source","qa_harness_ref")}
    kind=entry["anchor_kind"]
    if kind=="ISSUER": obj={"schema_version":"owner_pre_r1_issuer_anchor.v1",**common,"issuer_role":"PRE_R1_KEY_UPGRADE_ISSUER"}; domain="adbflow.trust.owner_pre_r1_issuer_anchor.v1"
    elif kind=="BACKUP_SOURCE": obj={"schema_version":"owner_backup_source_anchor.v1",**common,"backup_source_kind":"OWNER_TRUSTED_DURABLE_BACKUP","owner_source_key_id":entry["owner_source_key_id"],"signature_algorithm":"ECDSA_P256_SHA256_DER"}; domain="adbflow.trust.owner_backup_source_anchor.v1"
    elif kind=="OWNER_ADMIN": obj={"schema_version":"owner_admin_anchor.v1",**common,"owner_admin_key_id":entry["owner_admin_key_id"],"owner_admin_key_der_spki_b64url":entry["owner_admin_key_der_spki_b64url"],"signature_algorithm":"ECDSA_P256_SHA256_DER"}; domain="adbflow.trust.owner_admin_anchor.v1"
    else: obj={"schema_version":"owner_wrap_key.v1",**common,"owner_wrap_key_id":entry["owner_wrap_key_id"],"owner_wrap_public_key_der_spki_b64url":entry["owner_wrap_public_key_der_spki_b64url"],"wrapping_algorithm":"RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1","key_usage":"WRAP_KEY_DEK_UNWRAP_ONLY"}; domain="adbflow.trust.owner_wrap_key.v1"
    return domain_hash(domain,canonical_v1_bytes(obj))
def registry_entries()->list[dict[str,Any]]:
    issuer={**_common_entry("ISSUER",ISSUER_ANCHOR),"issuer_role":"PRE_R1_KEY_UPGRADE_ISSUER","owner_source_key_id":None,"owner_source_key_der_spki_b64url":None,"owner_admin_key_id":None,"owner_admin_key_der_spki_b64url":None,"owner_wrap_key_id":None,"owner_wrap_public_key_der_spki_b64url":None,"signature_algorithm":None,"wrapping_algorithm":None,"key_usage":None,"key_protection_profile":None,"private_key_exportable":None,"private_key_readable_by_runtime":None,"custody_evidence_id":None,"custody_evidence_byte_length":None,"custody_evidence_sha256":None}
    source={**_common_entry("BACKUP_SOURCE",SOURCE_ANCHOR),"owner_source_key_id":SOURCE_KEY,"owner_source_key_der_spki_b64url":SOURCE_SPKI_B64,"signature_algorithm":"ECDSA_P256_SHA256_DER","key_usage":"BACKUP_SOURCE_MANIFEST_RECEIPT_SIGNING_ONLY","key_protection_profile":"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1","private_key_exportable":False,"private_key_readable_by_runtime":False,"custody_evidence_id":uid(701),"custody_evidence_byte_length":100,"custody_evidence_sha256":h("custody-source")}
    admin={**_common_entry("OWNER_ADMIN",ADMIN_ANCHOR),"owner_admin_key_id":ADMIN_KEY,"owner_admin_key_der_spki_b64url":ADMIN_SPKI_B64,"signature_algorithm":"ECDSA_P256_SHA256_DER","key_usage":"OWNER_ADMIN_REGISTRY_AND_CEREMONY_SIGNING_ONLY","key_protection_profile":"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1","private_key_exportable":False,"private_key_readable_by_runtime":False,"custody_evidence_id":uid(702),"custody_evidence_byte_length":100,"custody_evidence_sha256":h("custody-admin")}
    wrap={**_common_entry("WRAP_KEY",WRAP_ANCHOR),"owner_wrap_key_id":WRAP_KEY,"owner_wrap_public_key_der_spki_b64url":WRAP_SPKI_B64,"wrapping_algorithm":"RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1","signature_algorithm":None,"key_usage":"WRAP_KEY_DEK_UNWRAP_ONLY","key_protection_profile":"WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1","private_key_exportable":False,"private_key_readable_by_runtime":False,"custody_evidence_id":uid(703),"custody_evidence_byte_length":100,"custody_evidence_sha256":h("custody-wrap")}
    for entry in (issuer,source,admin,wrap): entry["anchor_binding_digest"]=anchor_digest(entry)
    return [admin,issuer,source,wrap]
def registry()->dict[str,Any]:
    record={"record_type":"owner_trusted_backup_registry","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","registry_id":uid(801),"registry_generation":1,"configured_at":"2026-12-01T00:00:00.000000Z","configured_by":"STATE_ROOT_OWNER","entries":registry_entries(),"never_public":True,"owner_admin_key_id":ADMIN_KEY,"owner_admin_public_key_der_spki_b64url":ADMIN_SPKI_B64,"registry_signature_algorithm":"ECDSA_P256_SHA256_DER"}
    record["source_binding_digest"]=domain_hash("adbflow.trust.owner_backup_registry_source_binding.v1",canonical_v1_bytes(record))
    return sign_record(record,"registry_signature_b64url","OWNER_ADMIN","adbflow.trust.owner_backup_registry.admin.v1")
def wrapped_payload(length:int=5)->dict[str,Any]:
    return {"record_type":"owner_trusted_backup_wrapped_payload","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","backup_fact_id":FACT,"archive_fact_id":FACT,"backup_purpose":"PRE_R1_KEY_UPGRADE","storage_protection_profile":"OWNER_APPROVED_WRAPPED_MEDIUM_V1","wrapping_profile_id":"OWNER_CNG_PROTECTED_PAYLOAD_V1","wrapping_profile_version":"1.0","wrapping_algorithm":"RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1","owner_wrap_key_id":WRAP_KEY,"nonce_b64url":b64url_encode(b"n"*12),"wrapped_dek_b64url":b64url_encode(b"d"*384),"ciphertext_b64url":b64url_encode(b"c"*length),"tag_b64url":b64url_encode(b"t"*16),"logical_payload_byte_length":length,"logical_payload_sha256":h("logical"),"stored_payload_format":"OWNER_WRAPPED_BACKUP_PAYLOAD_V1","never_public":True}

def audit_backup(seq:int=1,previous:tuple[dict[str,Any],bytes]|None=None)->tuple[dict[str,Any],bytes]:
    rows=copy_pins()
    record={"record_type":"owner_trusted_backup_custody_audit_entry","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","audit_entry_id":AUDIT_ID,"audit_action":"BACKUP_CREATED","owner_source_anchor_id":SOURCE_ANCHOR,"owner_admin_key_id":ADMIN_KEY,"ceremony_id":uid(901),"ceremony_nonce":nonce("audit"),"ceremony_sequence":1,"audit_sequence":seq,"previous_audit_entry_ref_token":None if previous is None else "r3audit:"+previous[0]["audit_entry_id"],"previous_audit_entry_sha256":None if previous is None else sha256_hex(previous[1]),"appended_at":"2026-12-30T09:00:00.000000Z","never_public":True,"backup_fact_id":FACT,"archive_fact_id":FACT,"backup_lineage_id":LINEAGE,"backup_rotation_generation":1,"creation_receipt_id":uid(902),"creation_receipt_byte_length":200,"creation_receipt_sha256":h("receipt"),"copy_set_digest":copy_digest(rows),"artifact_copy_pins":rows}
    sign_record(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_trusted_backup.custody_audit_entry.v1")
    return record,canonical_v1_bytes(record)
def decision()->dict[str,Any]:
    record={"record_type":"owner_pre_r1_authorization_decision","schema_version":"owner_pre_r1_authorization_decision.v1","contract_id":"adbflow-phase1-v2-hardened-r3","authorization_decision_id":uid(1001),"decision_nonce":nonce("decision"),"actor_kind":"STATE_ROOT_OWNER","actor_binding_digest":h("actor"),"state_root_binding_digest":h("root"),"installation_binding_digest":h("installation"),"authorization_source":"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","operation_scope":"R1_KEY_COMMITMENT_UPGRADE","qa_harness_ref":None,"single_transaction":True,"confirmation_text":"CONFIRM_OWNER_PRE_R1_AUTHORIZATION_DECISION","issued_at":"2026-12-30T08:00:00.000000Z","expires_at":"2026-12-30T10:00:00.000000Z","never_public":True,"owner_admin_key_id":ADMIN_KEY}
    return sign_record(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.authorization_decision.v1")
def nonce_ledger(seq:int,previous:tuple[dict[str,Any],bytes]|None=None,value:dict[str,Any]|None=None)->tuple[dict[str,Any],bytes]:
    d=decision(); d["decision_nonce"]=nonce("decision") if value is None else value["decision_nonce"]; token=domain_hash("adbflow.owner_backup.authorization_decision_token.v1",canonical_v1_bytes(d)); raw=strict_b64url_decode(d["decision_nonce"],32); nonce_sha=domain_hash("adbflow.owner_backup.decision_nonce.v1",raw); fp=domain_hash("adbflow.owner_backup.authorization_nonce_fingerprint.v1",raw)
    record={"record_type":"owner_authorization_nonce_ledger_entry","schema_version":"owner_authorization_nonce_ledger_entry.v1","contract_id":"adbflow-phase1-v2-hardened-r3","ledger_sequence":seq,"authorization_decision_id":d["authorization_decision_id"],"decision_nonce_sha256":nonce_sha,"nonce_fingerprint":fp,"authorization_decision_token_sha256":token,"owner_actor_binding_digest":h("actor"),"authorization_source":"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","operation_scope":"R1_KEY_COMMITMENT_UPGRADE","owner_admin_key_id":ADMIN_KEY,"recorded_at":"2026-12-30T08:30:00.000000Z","previous_ledger_entry_path":None if previous is None else f"owner-authorization/nonces/{previous[0]['decision_nonce_sha256']}.json","previous_ledger_entry_sha256":None if previous is None else sha256_hex(previous[1]),"never_public":True}
    sign_record(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.authorization_nonce_ledger_entry.v1")
    return record,canonical_v1_bytes(record)
def lineage_entry(gen:int,fact:str,manifest_raw:bytes,previous:dict[str,Any]|None=None)->dict[str,Any]:
    record={"record_type":"owner_backup_lineage_entry","schema_version":"owner_backup_lineage_entry.v1","contract_id":"adbflow-phase1-v2-hardened-r3","backup_lineage_id":LINEAGE,"backup_rotation_generation":gen,"backup_fact_id":fact,"previous_backup_fact_id":None if previous is None else previous["backup_fact_id"],"previous_backup_manifest_sha256":None if previous is None else previous["manifest_sha256"],"manifest_byte_length":len(manifest_raw),"manifest_sha256":sha256_hex(manifest_raw),"creation_receipt_id":uid(1100+gen),"creation_receipt_byte_length":200,"creation_receipt_sha256":h("receipt-"+str(gen)),"copy_set_digest":h("copyset-"+str(gen)),"owner_admin_key_id":ADMIN_KEY,"recorded_at":"2026-12-30T09:00:00.000000Z","never_public":True}
    return sign_record(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.lineage_entry.v1")
def retirement(action:str="RETIRE_FACT",copy_id:str|None=None)->dict[str,Any]:
    record={"retirement_id":uid(1201),"schema_version":"owner_trusted_backup_retirement_record.v1","contract_id":"adbflow-phase1-v2-hardened-r3","action":action,"backup_fact_id":FACT,"copy_id":copy_id,"ceremony_id":uid(1202),"ceremony_nonce":nonce("retire"),"recorded_at":"2027-01-03T00:00:00.000000Z","retention_policy_id":"OWNER_OFFLINE_AUDITED_RETENTION_V1","retention_not_before":"2027-01-02T00:00:00.000000Z","confirmation_text":"CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT" if action=="RETIRE_FACT" else "CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION","owner_admin_key_id":ADMIN_KEY,"audit_entry_ref_token":"r3audit:"+AUDIT_ID,"never_public":True}
    return sign_record(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.retirement_record.v1")
def recovery_pair()->tuple[dict[str,Any],dict[str,Any]]:
    value=nonce("recovery"); raw=strict_b64url_decode(value,32); sha=domain_hash("adbflow.owner_backup.recovery_authorization_nonce.v1",raw); fp=domain_hash("adbflow.owner_backup.authorization_nonce_fingerprint.v1",raw); old_fact,new_fact,rid=uid(1301),uid(1302),uid(1303)
    claim={"record_type":"owner_backup_recovery_nonce_ledger_entry","schema_version":"owner_backup_recovery_nonce_ledger_entry.v1","contract_id":"adbflow-phase1-v2-hardened-r3","recovery_id":rid,"recovery_authorization_nonce_sha256":sha,"nonce_fingerprint":fp,"prior_backup_fact_id":old_fact,"new_backup_fact_id":new_fact,"new_backup_lineage_id":LINEAGE,"new_backup_rotation_generation":2,"owner_admin_key_id":ADMIN_KEY,"recorded_at":"2026-12-30T09:00:00.000000Z","never_public":True}
    record={"recovery_id":rid,"schema_version":"owner_trusted_backup_recovery_record.v1","contract_id":"adbflow-phase1-v2-hardened-r3","prior_backup_fact_id":old_fact,"new_backup_fact_id":new_fact,"new_backup_lineage_id":LINEAGE,"new_backup_rotation_generation":2,"recovery_authorization_nonce_sha256":sha,"recovery_authorization_nonce":value,"reason":"OWNER_KEY_LOST","confirmation_text":"CONFIRM_OWNER_OFFLINE_BACKUP_RECOVERY_REAUTHORIZATION","ceremony_id":uid(1304),"ceremony_nonce":nonce("recovery-ceremony"),"authorized_at":"2026-12-30T09:00:00.000000Z","owner_admin_key_id":ADMIN_KEY,"audit_entry_ref_token":"r3audit:"+uid(1305),"never_public":True}
    sign_record(claim,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.recovery_nonce_ledger_entry.v1"); sign_record(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.recovery_record.v1")
    return claim,record
