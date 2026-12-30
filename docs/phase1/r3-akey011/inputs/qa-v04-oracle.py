"""QA-only stdlib rule oracle for R3 Trusted Backup draft v0.4.

Pure TEST_ONLY rule/synthetic-DER parity. No runtime import, real key, CNG/TPM
provider, external ACL/custody, durability or runtime execution is performed.
"""
from __future__ import annotations
import base64, hashlib, hmac, json, re
from typing import Any
from qa.m7_v21 import r3_akey011_v03_oracle as V3

DRAFT_PATH="C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.4.md"
DRAFT_BYTES=34612
DRAFT_SHA="67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5"
MATRIX_PATH="C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-ambiguity-resolution-v0.4.json"
MATRIX_BYTES=19684
MATRIX_SHA="21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17"
COVER_PATH="C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-v0.4-qa-review-cover.md"
COVER_BYTES=5542
COVER_SHA="6a6fab3c09aa9fb8161223a7a8ef00d4dd66a5528b32e179b2d5d01f6e82dde0"
CORRECTION_PATH="C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-v0.4-metadata-correction.md"
CORRECTION_BYTES=2635
CORRECTION_SHA="81f523d4f8b8554c318d37405e551981196ab8dac5a8c1384b7df81ff060f82d"
MANIFEST_PATH="C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.4-manifest.json"
MANIFEST_BYTES=5866
MANIFEST_SHA="29710ab8e27fcc86074c7dd9cebd0b992769338c29732ab3d3e1668316421418"
STATUS="DRAFT_V0_4_FINAL_TECHNICAL_TEXT_FOR_QA_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY"
PURPOSES=["LEGACY_90C_MIGRATION","PRE_R1_KEY_UPGRADE"]
OLD_AUTH_LEN="authorization_evidence_byte_length"
NEW_AUTH_LEN="authorization_evidence_record_byte_length"
C05_FLAGS={"automatic_recovery","old_proof_reconstruction","consumption_release_on_recovery"}
POLICY_FIELD="owner_recovery_policy"
POLICY_VALUE="OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1"
sha=V3.sha256_hex
sha256_hex=sha
canonical=V3.canonical_v1_bytes

def owner_actor_binding_digest_test_only(sid: str) -> str:
    return sha(b"adbflow.authorization.owner_actor_binding.v1\x00"+sid.encode("ascii"))

def issuer_anchor_binding_digest(entry: dict[str,Any]) -> str:
    obj={"schema_version":"owner_pre_r1_issuer_anchor.v1","anchor_id":entry["anchor_id"],"owner_actor_binding_digest":entry["owner_actor_binding_digest"],"owner_principal_id":entry["owner_principal_id"],"allowed_actor_kind":"STATE_ROOT_OWNER","allowed_authorization_source":"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","qa_harness_ref":None,"issuer_role":"PRE_R1_KEY_UPGRADE_ISSUER"}
    return sha(b"adbflow.trust.owner_pre_r1_issuer_anchor.v1\x00"+canonical(obj))
def backup_source_anchor_binding_digest(entry: dict[str,Any]) -> str:
    obj={"schema_version":"owner_backup_source_anchor.v1","anchor_id":entry["anchor_id"],"owner_actor_binding_digest":entry["owner_actor_binding_digest"],"owner_principal_id":entry["owner_principal_id"],"allowed_actor_kind":"STATE_ROOT_OWNER","allowed_authorization_source":"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","qa_harness_ref":None,"backup_source_kind":"OWNER_TRUSTED_DURABLE_BACKUP","owner_source_key_id":entry["owner_source_key_id"],"signature_algorithm":"ECDSA_P256_SHA256_DER"}
    return sha(b"adbflow.trust.owner_backup_source_anchor.v1\x00"+canonical(obj))

def strict_b64url(value: object, *, min_bytes: int=1) -> bytes|None:
    if type(value) is not str or not value or "=" in value or V3.b64url_decode(value) is None:
        return None
    raw=V3.b64url_decode(value)
    return raw if raw is not None and len(raw)>=min_bytes and V3.b64url_encode(raw)==value else None

def _der_len(n: int) -> bytes:
    if n < 128: return bytes([n])
    body=n.to_bytes((n.bit_length()+7)//8,"big")
    return bytes([0x80|len(body)])+body

def _tlv(tag: int, body: bytes) -> bytes:
    return bytes([tag])+_der_len(len(body))+body

def _positive_int(raw: bytes) -> bytes:
    if not raw: raise ValueError("EMPTY_INTEGER")
    if raw[0] & 0x80: raw=b"\x00"+raw
    if len(raw)>1 and raw[0]==0 and not (raw[1]&0x80): raw=raw[1:]
    return _tlv(0x02,raw)

def _parse_tlv(data: bytes, off: int=0) -> tuple[int,bytes,int]:
    if off+2>len(data): raise ValueError("DER_TRUNCATED")
    tag=data[off]; first=data[off+1]; off+=2
    if first<128: n=first
    else:
        k=first&0x7f
        if k==0 or k>4 or off+k>len(data): raise ValueError("DER_LENGTH")
        length_bytes=data[off:off+k]; off+=k
        if length_bytes[0]==0: raise ValueError("DER_NONCANONICAL_LENGTH")
        n=int.from_bytes(length_bytes,"big")
        if n<128: raise ValueError("DER_NONCANONICAL_LENGTH")
    if off+n>len(data): raise ValueError("DER_TRUNCATED")
    return tag,data[off:off+n],off+n

def _parse_int(raw: bytes) -> int:
    tag,body,off=_parse_tlv(raw)
    if tag!=0x02 or off!=len(raw) or not body: raise ValueError("DER_INTEGER")
    if body[0]&0x80: raise ValueError("DER_NEGATIVE_INTEGER")
    if len(body)>1 and body[0]==0 and not (body[1]&0x80): raise ValueError("DER_NONCANONICAL_INTEGER")
    return int.from_bytes(body,"big")

def validate_der_sig(value: object) -> tuple[int,int]|None:
    raw=strict_b64url(value,min_bytes=8)
    if raw is None: return None
    try:
        tag,body,end=_parse_tlv(raw)
        if tag!=0x30 or end!=len(raw): return None
        t1,r,o1=_parse_tlv(body); t2,s,o2=_parse_tlv(body,o1)
        if t1!=0x02 or t2!=0x02 or o2!=len(body): return None
        rv=_parse_int(_tlv(t1,r)); sv=_parse_int(_tlv(t2,s))
        return (rv,sv) if 0<rv and 0<sv else None
    except ValueError:
        return None

def synth_sig(label: str, domain: bytes, raw: bytes) -> str:
    digest=hmac.new(b"ITEM270_TEST_ONLY_SIGNING_KEY\x00"+label.encode(),domain+b"\x00"+raw,hashlib.sha256).digest()
    r=int.from_bytes(digest[:16],"big") | 1; s=int.from_bytes(digest[16:],"big") | 1
    return V3.b64url_encode(_tlv(0x30,_positive_int(r.to_bytes((r.bit_length()+7)//8,"big"))+_positive_int(s.to_bytes((s.bit_length()+7)//8,"big"))))

def verify_synth_sig(label: str, domain: bytes, raw: bytes, value: object) -> bool:
    return type(value) is str and validate_der_sig(value) is not None and hmac.compare_digest(str(value),synth_sig(label,domain,raw))

# Synthetic P-256 public points and SPKI DER. No secret or production key is stored.
P=0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
A=P-3
B=0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
G=(0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
N=0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
def _inv(x:int)->int: return pow(x,P-2,P)
def _add(a:tuple[int,int]|None,b:tuple[int,int]|None)->tuple[int,int]|None:
    if a is None: return b
    if b is None: return a
    x1,y1=a; x2,y2=b
    if x1==x2 and (y1+y2)%P==0: return None
    m=((3*x1*x1+A)*_inv(2*y1))%P if a==b else ((y2-y1)*_inv(x2-x1))%P
    x3=(m*m-x1-x2)%P; return (x3,(m*(x1-x3)-y1)%P)
def _mul(k:int,pt=G):
    out=None
    while k:
        if k&1: out=_add(out,pt)
        pt=_add(pt,pt); k>>=1
    return out
def _oid(raw: bytes) -> bytes: return _tlv(0x06,raw)
def p256_spki(label: str) -> tuple[str,bytes]:
    d=(int.from_bytes(hashlib.sha256(b"ITEM270_TEST_ONLY_EC\x00"+label.encode()).digest(),"big")%(N-1))+1
    x,y=_mul(d); point=b"\x04"+x.to_bytes(32,"big")+y.to_bytes(32,"big")
    alg=_tlv(0x30,_oid(bytes.fromhex("2a8648ce3d0201"))+_oid(bytes.fromhex("2a8648ce3d030107")))
    spki=_tlv(0x30,alg+_tlv(0x03,b"\x00"+point)); return V3.b64url_encode(spki),spki
def validate_ec_spki(value: object) -> bool:
    raw=strict_b64url(value,min_bytes=70)
    if raw is None: return False
    try:
        tag,body,end=_parse_tlv(raw)
        if tag!=0x30 or end!=len(raw): return False
        t1,a,o1=_parse_tlv(body); t2,b,o2=_parse_tlv(body,o1)
        if t1!=0x30 or t2!=0x03 or o2!=len(body) or not b or b[0]!=0 or len(b)!=66: return False
        ta,a1,x1=_parse_tlv(a); tb,a2,x2=_parse_tlv(a,x1)
        if ta!=0x06 or tb!=0x06 or x2!=len(a): return False
        if a1!=bytes.fromhex("2a8648ce3d0201") or a2!=bytes.fromhex("2a8648ce3d030107"): return False
        point=b[1:]; px=int.from_bytes(point[1:33],"big"); py=int.from_bytes(point[33:],"big")
        return point[0]==4 and (py*py-(px*px*px+A*px+B))%P==0
    except ValueError: return False
def rsa3072_spki(label: str) -> tuple[str,bytes]:
    raw=bytearray(hashlib.sha256(b"ITEM270_TEST_ONLY_RSA\x00"+label.encode()).digest()*12); raw[0]|=0x80
    modulus=bytes(raw); rsa=_tlv(0x30,_positive_int(modulus)+_positive_int((65537).to_bytes(3,"big")))
    alg=_tlv(0x30,_oid(bytes.fromhex("2a8648ce3d0201").replace(bytes.fromhex("2a8648ce3d0201"),bytes.fromhex("2a864886f70d010101")))+b"\x05\x00")
    spki=_tlv(0x30,alg+_tlv(0x03,b"\x00"+rsa)); return V3.b64url_encode(spki),spki
def validate_rsa_spki(value: object) -> bool:
    raw=strict_b64url(value,min_bytes=400)
    if raw is None: return False
    try:
        tag,body,end=_parse_tlv(raw)
        if tag!=0x30 or end!=len(raw): return False
        t1,a,o1=_parse_tlv(body); t2,b,o2=_parse_tlv(body,o1)
        if t1!=0x30 or t2!=0x03 or o2!=len(body) or not b or b[0]!=0 or len(b)<2: return False
        ta,a1,x1=_parse_tlv(a); tb,a2,x2=_parse_tlv(a,x1)
        if ta!=0x06 or tb!=0x05 or a2!=b"" or x2!=len(a) or a1!=bytes.fromhex("2a864886f70d010101"): return False
        tr,rsa,r_end=_parse_tlv(b[1:])
        if tr!=0x30 or r_end!=len(b)-1: return False
        tn,nb,n_end=_parse_tlv(rsa); te,eb,e_end=_parse_tlv(rsa,n_end)
        if tn!=0x02 or te!=0x02 or e_end!=len(rsa): return False
        n=_parse_int(_tlv(tn,nb)); e=_parse_int(_tlv(te,eb))
        return n.bit_length()==3072 and e==65537
    except ValueError: return False

OWNER_SID="S-1-5-21-2700000000-2700000001-2700000002-1001"
def make_keys() -> dict[str,Any]:
    admin_b64,admin_raw=p256_spki("admin"); source_b64,source_raw=p256_spki("source"); wrap_b64,wrap_raw=rsa3072_spki("wrap")
    return {
        "OWNER_ADMIN":{"key_id":sha(admin_raw),"spki_b64":admin_b64,"spki_raw":admin_raw,"profile":"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1"},
        "BACKUP_SOURCE":{"key_id":sha(source_raw),"spki_b64":source_b64,"spki_raw":source_raw,"profile":"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1"},
        "WRAP_KEY":{"key_id":sha(wrap_raw),"spki_b64":wrap_b64,"spki_raw":wrap_raw,"profile":"WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1"},
    }
ENTRY_COMMON={"anchor_id","anchor_kind","owner_actor_binding_digest","owner_principal_id","allowed_actor_kind","allowed_authorization_source","qa_harness_ref","active_from","active_until","status","anchor_binding_digest","never_public"}
ISSUER_NULL_FIELDS={"owner_source_key_id","owner_source_key_der_spki_b64url","owner_admin_key_id","owner_admin_key_der_spki_b64url","owner_wrap_key_id","owner_wrap_public_key_der_spki_b64url","signature_algorithm","wrapping_algorithm","key_usage","key_protection_profile","private_key_exportable","private_key_readable_by_runtime","custody_evidence_id","custody_evidence_byte_length","custody_evidence_sha256"}
ROLE_SPECIFIC={
 "ISSUER":set(),
 "BACKUP_SOURCE":{"owner_source_key_id","owner_source_key_der_spki_b64url","signature_algorithm","key_usage","key_protection_profile","private_key_exportable","private_key_readable_by_runtime","custody_evidence_id","custody_evidence_byte_length","custody_evidence_sha256"},
 "OWNER_ADMIN":{"owner_admin_key_id","owner_admin_key_der_spki_b64url","signature_algorithm","key_usage","key_protection_profile","private_key_exportable","private_key_readable_by_runtime","custody_evidence_id","custody_evidence_byte_length","custody_evidence_sha256"},
 "WRAP_KEY":{"owner_wrap_key_id","owner_wrap_public_key_der_spki_b64url","signature_algorithm","wrapping_algorithm","key_usage","key_protection_profile","private_key_exportable","private_key_readable_by_runtime","custody_evidence_id","custody_evidence_byte_length","custody_evidence_sha256"},
}
def make_custody(role: str,key: dict[str,Any],eid: str) -> tuple[dict[str,Any],bytes,bytes]:
    att=b"ITEM270_TEST_ONLY_OPAQUE_ATTESTATION\x00"+role.encode()
    profile="WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1" if role=="WRAP_KEY" else "WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1"
    rec={"evidence_id":eid,"record_type":"owner_backup_key_custody_evidence","schema_version":"owner_backup_key_custody_evidence.v1","contract_id":V3.R3_CONTRACT_ID,"key_id":key["key_id"],"key_role":role,"provider":"WINDOWS_CNG_NONEXPORTABLE","provider_profile":profile,"public_key_der_spki_sha256":sha(key["spki_raw"]),"private_key_exportable":False,"private_key_readable_by_runtime":False,"provider_attestation_type":"WINDOWS_CNG_NONEXPORTABLE_POLICY","provider_attestation_byte_length":len(att),"provider_attestation_sha256":sha(att),"issued_at":"2026-12-30T00:00:00.000000Z","valid_until":"2027-12-30T00:00:00.000000Z","never_public":True}
    return rec,att,canonical(rec)
def custody_paths(eid: str) -> tuple[str,str]: return "custody-evidence/"+eid+".json","custody-attestation/"+eid+".bin"
def make_entry(role: str,keys: dict[str,Any],index: int,admin_b64: str|None=None,wrap_b64: str|None=None) -> tuple[dict[str,Any],dict[str,Any],bytes,bytes]:
    anchor=f"71000000-0000-4000-8000-00000000080{index}"
    common={"anchor_id":anchor,"anchor_kind":role,"owner_actor_binding_digest":owner_actor_binding_digest_test_only(OWNER_SID),"owner_principal_id":OWNER_SID,"allowed_actor_kind":"STATE_ROOT_OWNER","allowed_authorization_source":"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","qa_harness_ref":None,"active_from":"2026-12-30T00:00:00.000000Z","active_until":"2027-12-30T00:00:00.000000Z","status":"ACTIVE","anchor_binding_digest":"","never_public":True}
    if role=="ISSUER":
        entry={**common,"issuer_role":"PRE_R1_KEY_UPGRADE_ISSUER",**{k:None for k in ISSUER_NULL_FIELDS}}
        entry["anchor_binding_digest"]=issuer_anchor_binding_digest(entry)
        return entry,{},b"",b""
    eid=f"72000000-0000-4000-8000-00000000080{index}"; ev,att,ev_raw=make_custody(role,keys[role],eid)
    entry={**common,**{k:None for k in ROLE_SPECIFIC[role]}}
    entry.update({"private_key_exportable":False,"private_key_readable_by_runtime":False,"custody_evidence_id":eid,"custody_evidence_byte_length":len(ev_raw),"custody_evidence_sha256":sha(ev_raw)})
    if role=="BACKUP_SOURCE":
        k=keys[role]; entry.update({"owner_source_key_id":k["key_id"],"owner_source_key_der_spki_b64url":k["spki_b64"],"signature_algorithm":"ECDSA_P256_SHA256_DER","key_usage":"BACKUP_SOURCE_MANIFEST_RECEIPT_SIGNING_ONLY","key_protection_profile":k["profile"]})
        entry["anchor_binding_digest"]=backup_source_anchor_binding_digest(entry)
    elif role=="OWNER_ADMIN":
        k=keys[role]; entry.update({"owner_admin_key_id":k["key_id"],"owner_admin_key_der_spki_b64url":k["spki_b64"],"signature_algorithm":"ECDSA_P256_SHA256_DER","key_usage":"OWNER_ADMIN_REGISTRY_AND_CEREMONY_SIGNING_ONLY","key_protection_profile":k["profile"]})
        o={"schema_version":"owner_admin_anchor.v1","anchor_id":anchor,"owner_actor_binding_digest":entry["owner_actor_binding_digest"],"owner_principal_id":OWNER_SID,"allowed_actor_kind":"STATE_ROOT_OWNER","allowed_authorization_source":"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","qa_harness_ref":None,"owner_admin_key_id":k["key_id"],"owner_admin_key_der_spki_b64url":k["spki_b64"],"signature_algorithm":"ECDSA_P256_SHA256_DER"}
        entry["anchor_binding_digest"]=sha(b"adbflow.trust.owner_admin_anchor.v1\x00"+canonical(o))
    elif role=="WRAP_KEY":
        k=keys[role]; entry.update({"owner_wrap_key_id":k["key_id"],"owner_wrap_public_key_der_spki_b64url":k["spki_b64"],"signature_algorithm":None,"wrapping_algorithm":V3.WRAP_ALGORITHM,"key_usage":"WRAP_KEY_DEK_UNWRAP_ONLY","key_protection_profile":k["profile"]})
        o={"schema_version":"owner_wrap_key.v1","anchor_id":anchor,"owner_actor_binding_digest":entry["owner_actor_binding_digest"],"owner_principal_id":OWNER_SID,"allowed_actor_kind":"STATE_ROOT_OWNER","allowed_authorization_source":"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","qa_harness_ref":None,"owner_wrap_key_id":k["key_id"],"owner_wrap_public_key_der_spki_b64url":k["spki_b64"],"wrapping_algorithm":V3.WRAP_ALGORITHM,"key_usage":"WRAP_KEY_DEK_UNWRAP_ONLY"}
        entry["anchor_binding_digest"]=sha(b"adbflow.trust.owner_wrap_key.v1\x00"+canonical(o))
    return entry,ev,att,ev_raw
def validate_entry(entry: object,role: str,keys: dict[str,Any],evidence: dict[str,Any]|None,att: bytes|None,ev_raw: bytes|None) -> list[str]:
    errors=[]; expected=ENTRY_COMMON|({"issuer_role"}|ISSUER_NULL_FIELDS if role=="ISSUER" else ROLE_SPECIFIC[role])
    if type(entry) is not dict or set(entry)!=expected: return ["ENTRY_ROLE_CLOSED_FIELD_SET_INVALID"]
    if entry.get("anchor_kind")!=role or entry.get("owner_actor_binding_digest")!=owner_actor_binding_digest_test_only(OWNER_SID) or entry.get("allowed_actor_kind")!="STATE_ROOT_OWNER" or entry.get("allowed_authorization_source")!="REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP" or entry.get("qa_harness_ref") is not None or entry.get("never_public") is not True: errors.append("ENTRY_COMMON_OWNER_BOUNDARY_INVALID")
    if role=="ISSUER":
        if any(entry.get(k) is not None for k in ISSUER_NULL_FIELDS) or entry.get("issuer_role")!="PRE_R1_KEY_UPGRADE_ISSUER": errors.append("ISSUER_NULL_OR_ROLE_INVALID")
        return sorted(set(errors))
    key=keys[role]; id_field={"BACKUP_SOURCE":"owner_source_key_id","OWNER_ADMIN":"owner_admin_key_id","WRAP_KEY":"owner_wrap_key_id"}[role]; spki_field={"BACKUP_SOURCE":"owner_source_key_der_spki_b64url","OWNER_ADMIN":"owner_admin_key_der_spki_b64url","WRAP_KEY":"owner_wrap_public_key_der_spki_b64url"}[role]
    if entry.get(id_field)!=key["key_id"] or entry.get(spki_field)!=key["spki_b64"]: errors.append("ENTRY_KEY_ID_OR_SPKI_MISMATCH")
    if role=="WRAP_KEY":
        if not validate_rsa_spki(entry.get(spki_field)) or entry.get("wrapping_algorithm")!=V3.WRAP_ALGORITHM or entry.get("signature_algorithm") is not None or entry.get("key_usage")!="WRAP_KEY_DEK_UNWRAP_ONLY": errors.append("WRAP_ROLE_ALGORITHM_USAGE_INVALID")
    else:
        if not validate_ec_spki(entry.get(spki_field)) or entry.get("signature_algorithm")!="ECDSA_P256_SHA256_DER" or entry.get("key_usage")!=("BACKUP_SOURCE_MANIFEST_RECEIPT_SIGNING_ONLY" if role=="BACKUP_SOURCE" else "OWNER_ADMIN_REGISTRY_AND_CEREMONY_SIGNING_ONLY"): errors.append("ECDSA_ROLE_ALGORITHM_USAGE_INVALID")
    if entry.get("private_key_exportable") is not False or entry.get("private_key_readable_by_runtime") is not False or entry.get("key_protection_profile")!=key["profile"]: errors.append("ENTRY_PROTECTION_OR_PRIVATE_FLAGS_INVALID")
    if evidence is None or att is None or ev_raw is None or entry.get("custody_evidence_id")!=evidence.get("evidence_id") or entry.get("custody_evidence_byte_length")!=len(ev_raw) or entry.get("custody_evidence_sha256")!=sha(ev_raw): errors.append("ENTRY_CUSTODY_RAW_PINS_INVALID")
    else:
        evp,atp=custody_paths(entry["custody_evidence_id"])
        if evp!="custody-evidence/"+entry["custody_evidence_id"]+".json" or atp!="custody-attestation/"+entry["custody_evidence_id"]+".bin": errors.append("CUSTODY_LOCATOR_INVALID")
        if evidence.get("provider_attestation_byte_length")!=len(att) or evidence.get("provider_attestation_sha256")!=sha(att) or evidence.get("key_role")!=role or evidence.get("key_id")!=key["key_id"] or evidence.get("private_key_exportable") is not False or evidence.get("private_key_readable_by_runtime") is not False: errors.append("CUSTODY_EVIDENCE_ROLE_KEY_PINS_INVALID")
    return sorted(set(errors))

FACT_ID="73000000-0000-4000-8000-000000000801"
LINEAGE_ID="73000000-0000-4000-8000-000000000802"
COPY_IDS=["73000000-0000-4000-8000-000000000811","73000000-0000-4000-8000-000000000812"]
VOLUMES=["r3vol:73000000-0000-4000-8000-000000000821","r3vol:73000000-0000-4000-8000-000000000822"]
AUDIT_ID="73000000-0000-4000-8000-000000000831"
LINEAGE_ENTRY="r3lineage:"+LINEAGE_ID+":"+FACT_ID

def make_copy_pins(payload_len: int,payload_sha: str,audit_id: str=AUDIT_ID) -> list[dict[str,Any]]:
    rows=[]
    for i,(cid,vol) in enumerate(zip(COPY_IDS,VOLUMES)):
        rows.append({"copy_id":cid,"copy_role":"PRIMARY" if i==0 else "SECONDARY_REDUNDANT","volume_or_medium_token":vol,"manifest_ref_token":f"r3backup-copy:{FACT_ID}:{cid}:manifest","creation_receipt_ref_token":f"r3backup-copy:{FACT_ID}:{cid}:creation-receipt","stored_payload_ref_token":f"r3backup-copy:{FACT_ID}:{cid}:stored-payload","copy_audit_entry_ref_token":f"r3backup-copy:{FACT_ID}:{cid}:audit-entry","custody_audit_entry_ref_token":"r3audit:"+audit_id,"stored_payload_byte_length":payload_len,"stored_payload_sha256":payload_sha})
    return sorted(rows,key=lambda r:r["copy_id"].encode())

COPY_PIN_FIELDS={"copy_id","copy_role","volume_or_medium_token","manifest_ref_token","creation_receipt_ref_token","stored_payload_ref_token","copy_audit_entry_ref_token","custody_audit_entry_ref_token","stored_payload_byte_length","stored_payload_sha256"}

def validate_copy_pins(rows: object) -> list[str]:
    errors=[]
    if type(rows) is not list or len(rows)<2: return ["ARTIFACT_COPY_PINS_MIN_TWO"]
    ids=[r.get("copy_id") for r in rows if type(r) is dict]
    if ids!=sorted(ids,key=lambda x:str(x).encode()) or len(ids)!=len(set(ids)): errors.append("COPY_PIN_ID_ORDER_OR_UNIQUE_INVALID")
    if sum(type(r) is dict and r.get("copy_role")=="PRIMARY" for r in rows)!=1: errors.append("COPY_PIN_REQUIRES_ONE_PRIMARY")
    vols=[r.get("volume_or_medium_token") for r in rows if type(r) is dict]
    if len(vols)!=len(set(vols)) or any(V3.VOLUME_RE.fullmatch(str(v)) is None for v in vols): errors.append("COPY_PIN_VOLUME_UNIQUE_OR_GRAMMAR_INVALID")
    for r in rows:
        if type(r) is not dict or set(r)!=COPY_PIN_FIELDS: errors.append("ARTIFACT_COPY_PIN_CLOSED_SCHEMA_INVALID"); continue
        cid=str(r["copy_id"]); exp={"manifest_ref_token":f"r3backup-copy:{FACT_ID}:{cid}:manifest","creation_receipt_ref_token":f"r3backup-copy:{FACT_ID}:{cid}:creation-receipt","stored_payload_ref_token":f"r3backup-copy:{FACT_ID}:{cid}:stored-payload","copy_audit_entry_ref_token":f"r3backup-copy:{FACT_ID}:{cid}:audit-entry"}
        if any(r.get(k)!=v for k,v in exp.items()) or V3.AUDIT_REF_RE.fullmatch(str(r.get("custody_audit_entry_ref_token"))) is None: errors.append("COPY_PIN_ROLE_TOKEN_MISMATCH")
    return sorted(set(errors))

def copy_set_digest_v04(rows: list[dict[str,Any]]) -> str:
    return sha(b"adbflow.owner_backup.copy_set.v1\x00"+canonical(sorted(rows,key=lambda r:r["copy_id"].encode())))

ARTIFACT_PIN_FIELDS={"wrapped_payload_profile_id","wrapped_payload_profile_version","wrapped_payload_algorithm","owner_wrap_key_id","owner_wrap_public_key_der_spki_b64url","artifact_copy_pins","copy_set_digest","custody_audit_entry_ref_token","audit_entry_byte_length","audit_entry_sha256","lineage_entry_ref_token","lineage_entry_byte_length","lineage_entry_sha256","owner_admin_key_id","owner_trust_registry_signature_sha256"}

def make_artifact_pins(keys: dict[str,Any],copy_pins: list[dict[str,Any]],audit_raw: bytes,lineage_raw: bytes) -> dict[str,Any]:
    return {"wrapped_payload_profile_id":V3.WRAP_PROFILE,"wrapped_payload_profile_version":"1.0","wrapped_payload_algorithm":V3.WRAP_ALGORITHM,"owner_wrap_key_id":keys["WRAP_KEY"]["key_id"],"owner_wrap_public_key_der_spki_b64url":keys["WRAP_KEY"]["spki_b64"],"artifact_copy_pins":copy_pins,"copy_set_digest":copy_set_digest_v04(copy_pins),"custody_audit_entry_ref_token":"r3audit:"+AUDIT_ID,"audit_entry_byte_length":len(audit_raw),"audit_entry_sha256":sha(audit_raw),"lineage_entry_ref_token":LINEAGE_ENTRY,"lineage_entry_byte_length":len(lineage_raw),"lineage_entry_sha256":sha(lineage_raw),"owner_admin_key_id":keys["OWNER_ADMIN"]["key_id"],"owner_trust_registry_signature_sha256":"e"*64}

def validate_artifact_pins(value: object,keys: dict[str,Any]) -> list[str]:
    errors=[]
    if type(value) is not dict or set(value)!=ARTIFACT_PIN_FIELDS: return ["ARTIFACT_PINS_CLOSED_SCHEMA_INVALID"]
    if value.get("wrapped_payload_profile_id")!=V3.WRAP_PROFILE or value.get("wrapped_payload_profile_version")!="1.0" or value.get("wrapped_payload_algorithm")!=V3.WRAP_ALGORITHM: errors.append("ARTIFACT_PINS_WRAP_PROFILE_INVALID")
    if value.get("owner_wrap_key_id")!=keys["WRAP_KEY"]["key_id"] or value.get("owner_wrap_public_key_der_spki_b64url")!=keys["WRAP_KEY"]["spki_b64"] or not validate_rsa_spki(value.get("owner_wrap_public_key_der_spki_b64url")): errors.append("ARTIFACT_PINS_WRAP_KEY_INVALID")
    if value.get("owner_admin_key_id")!=keys["OWNER_ADMIN"]["key_id"] or not V3.is_hex64(value.get("owner_trust_registry_signature_sha256")): errors.append("ARTIFACT_PINS_ADMIN_OR_REGISTRY_SIG_INVALID")
    errors.extend(validate_copy_pins(value.get("artifact_copy_pins")))
    if type(value.get("artifact_copy_pins")) is list and value.get("copy_set_digest")!=copy_set_digest_v04(value["artifact_copy_pins"]): errors.append("COPY_SET_DIGEST_MISMATCH")
    if value.get("custody_audit_entry_ref_token")!="r3audit:"+AUDIT_ID or V3.AUDIT_REF_RE.fullmatch(str(value.get("custody_audit_entry_ref_token"))) is None: errors.append("CUSTODY_AUDIT_REF_INVALID")
    if not V3.is_hex64(value.get("audit_entry_sha256")) or type(value.get("audit_entry_byte_length")) is not int or value.get("audit_entry_byte_length",0)<1: errors.append("AUDIT_RAW_PIN_INVALID")
    if not isinstance(value.get("lineage_entry_ref_token"),str) or not value["lineage_entry_ref_token"].startswith("r3lineage:") or not V3.is_hex64(value.get("lineage_entry_sha256")): errors.append("LINEAGE_PIN_INVALID")
    return sorted(set(errors))

AUDIT_COMMON={"record_type","schema_version","contract_id","audit_entry_id","audit_action","owner_source_anchor_id","owner_admin_key_id","ceremony_id","ceremony_nonce","ceremony_sequence","audit_sequence","previous_audit_entry_ref_token","previous_audit_entry_sha256","appended_at","owner_admin_signature_b64url","never_public"}
AUDIT_BRANCH={
 "BACKUP_CREATED":{"backup_fact_id","archive_fact_id","backup_lineage_id","backup_rotation_generation","creation_receipt_id","creation_receipt_byte_length","creation_receipt_sha256","copy_set_digest","artifact_copy_pins"},
 "RETIREMENT_RECORDED":{"retirement_id","retirement_record_ref_token","retirement_record_byte_length","retirement_record_sha256"},
 "RECOVERY_RECORDED":{"recovery_id","recovery_record_ref_token","recovery_record_byte_length","recovery_record_sha256"},
}
AUDIT_DOMAIN=b"adbflow.owner_trusted_backup.custody_audit_entry.v1"

def make_audit(action: str,seq: int,prev:dict[str,Any]|None,*,keys:dict[str,Any],copy_pins:list[dict[str,Any]]|None=None) -> dict[str,Any]:
    rid=AUDIT_ID if action=="BACKUP_CREATED" else f"73000000-0000-4000-8000-0000000008{40+seq}"
    r={"record_type":"owner_trusted_backup_custody_audit_entry","schema_version":V3.R3_SCHEMA_VERSION,"contract_id":V3.R3_CONTRACT_ID,"audit_entry_id":rid,"audit_action":action,"owner_source_anchor_id":"71000000-0000-4000-8000-000000000802","owner_admin_key_id":keys["OWNER_ADMIN"]["key_id"],"ceremony_id":"73000000-0000-4000-8000-000000000841","ceremony_nonce":V3.b64url_encode(hashlib.sha256(b"ITEM270_TEST_ONLY_CEREMONY").digest()),"ceremony_sequence":seq,"audit_sequence":seq,"previous_audit_entry_ref_token":None if prev is None else "r3audit:"+prev["audit_entry_id"],"previous_audit_entry_sha256":None if prev is None else sha(canonical(prev)),"appended_at":"2026-12-30T09:00:00.000000Z","owner_admin_signature_b64url":"","never_public":True}
    if action=="BACKUP_CREATED":
        r.update({"backup_fact_id":FACT_ID,"archive_fact_id":FACT_ID,"backup_lineage_id":LINEAGE_ID,"backup_rotation_generation":1,"creation_receipt_id":"73000000-0000-4000-8000-000000000851","creation_receipt_byte_length":200,"creation_receipt_sha256":"a"*64,"copy_set_digest":copy_set_digest_v04(copy_pins or []),"artifact_copy_pins":copy_pins or []})
    elif action=="RETIREMENT_RECORDED":
        r.update({"retirement_id":"73000000-0000-4000-8000-000000000861","retirement_record_ref_token":"r3retire:73000000-0000-4000-8000-000000000861","retirement_record_byte_length":300,"retirement_record_sha256":"b"*64})
    else:
        r.update({"recovery_id":"73000000-0000-4000-8000-000000000871","recovery_record_ref_token":"r3recovery:73000000-0000-4000-8000-000000000871","recovery_record_byte_length":300,"recovery_record_sha256":"c"*64})
    core={k:v for k,v in r.items() if k!="owner_admin_signature_b64url"}; r["owner_admin_signature_b64url"]=synth_sig("OWNER_ADMIN",AUDIT_DOMAIN,canonical(core)); return r

def validate_audit(r: object,prev:dict[str,Any]|None=None,*,keys:dict[str,Any]) -> list[str]:
    if type(r) is not dict: return ["AUDIT_NOT_OBJECT"]
    errors=[]; action=r.get("audit_action")
    if action not in AUDIT_BRANCH or set(r)!=AUDIT_COMMON|AUDIT_BRANCH.get(action,set()): return ["AUDIT_CLOSED_ACTION_FIELD_SET_INVALID"]
    if r.get("record_type")!="owner_trusted_backup_custody_audit_entry" or r.get("schema_version")!=V3.R3_SCHEMA_VERSION or r.get("contract_id")!=V3.R3_CONTRACT_ID or r.get("never_public") is not True or r.get("owner_admin_key_id")!=keys["OWNER_ADMIN"]["key_id"]: errors.append("AUDIT_IDENTITY_OWNER_FIELDS_INVALID")
    seq=r.get("audit_sequence"); expect_prev_ref=None if prev is None else "r3audit:"+prev["audit_entry_id"]; expect_prev_sha=None if prev is None else sha(canonical(prev))
    if type(seq) is not int or seq<1 or r.get("previous_audit_entry_ref_token")!=expect_prev_ref or r.get("previous_audit_entry_sha256")!=expect_prev_sha: errors.append("AUDIT_CHAIN_GAP_FORK_OR_PREVIOUS_MISMATCH")
    if not V3.is_uuid4(r.get("audit_entry_id")) or r.get("ceremony_sequence")!=seq: errors.append("AUDIT_ID_OR_CEREMONY_SEQUENCE_INVALID")
    if action=="BACKUP_CREATED":
        if r.get("archive_fact_id")!=r.get("backup_fact_id") or r.get("copy_set_digest")!=copy_set_digest_v04(r.get("artifact_copy_pins",[])): errors.append("BACKUP_AUDIT_FACT_OR_COPY_SET_INVALID")
        errors.extend(validate_copy_pins(r.get("artifact_copy_pins")))
    core={k:v for k,v in r.items() if k!="owner_admin_signature_b64url"}
    if not verify_synth_sig("OWNER_ADMIN",AUDIT_DOMAIN,canonical(core),r.get("owner_admin_signature_b64url")): errors.append("AUDIT_DER_SIGNATURE_OR_DOMAIN_INVALID")
    return sorted(set(errors))

def audit_path(audit_id: str) -> str: return "audit-ledger/"+audit_id+".json"
def validate_auth_length_record(r: dict[str,Any]) -> list[str]:
    errors=[]
    if OLD_AUTH_LEN in r: errors.append("OLD_AUTHORIZATION_EVIDENCE_BYTE_LENGTH_FORBIDDEN")
    if type(r.get(NEW_AUTH_LEN)) is not int or r.get(NEW_AUTH_LEN,0)<1: errors.append("AUTHORIZATION_EVIDENCE_RECORD_BYTE_LENGTH_INVALID")
    return errors

def nonce_fingerprint(decision: dict[str,Any]) -> str:
    raw=V3.b64url_decode(decision.get("decision_nonce"))
    if raw is None: raise ValueError("NONCE_BAD")
    return sha(b"adbflow.owner_backup.authorization_nonce_fingerprint.v1\x00"+raw)

def nonce_ledger_path(decision: dict[str,Any]) -> str:
    return "owner-authorization/nonces/"+V3.decision_nonce_sha256(decision)+".json"

NONCE_LEDGER_FIELDS={"record_type","schema_version","contract_id","ledger_sequence","authorization_decision_id","decision_nonce_sha256","nonce_fingerprint","authorization_decision_token_sha256","owner_actor_binding_digest","authorization_source","operation_scope","owner_admin_key_id","recorded_at","previous_ledger_entry_path","previous_ledger_entry_sha256","owner_admin_signature_b64url","never_public"}
NONCE_LEDGER_DOMAIN=b"adbflow.owner_backup.authorization_nonce_ledger_entry.v1"

def make_nonce_ledger(decision: dict[str,Any],seq:int,prev:dict[str,Any]|None,keys:dict[str,Any]) -> dict[str,Any]:
    r={"record_type":"owner_authorization_nonce_ledger_entry","schema_version":"owner_authorization_nonce_ledger_entry.v1","contract_id":V3.R3_CONTRACT_ID,"ledger_sequence":seq,"authorization_decision_id":decision["authorization_decision_id"],"decision_nonce_sha256":V3.decision_nonce_sha256(decision),"nonce_fingerprint":nonce_fingerprint(decision),"authorization_decision_token_sha256":V3.decision_token_sha256(decision),"owner_actor_binding_digest":decision["actor_binding_digest"],"authorization_source":decision["authorization_source"],"operation_scope":decision["operation_scope"],"owner_admin_key_id":keys["OWNER_ADMIN"]["key_id"],"recorded_at":"2026-12-30T09:00:00.000000Z","previous_ledger_entry_path":None if prev is None else nonce_ledger_path({"decision_nonce":None,"authorization_decision_id":None}) if False else prev["_path"],"previous_ledger_entry_sha256":None if prev is None else sha(canonical({k:v for k,v in prev.items() if k!="_path"})),"owner_admin_signature_b64url":"","never_public":True}
    core={k:v for k,v in r.items() if k not in {"owner_admin_signature_b64url","_path"}}; r["owner_admin_signature_b64url"]=synth_sig("OWNER_ADMIN",NONCE_LEDGER_DOMAIN,canonical(core)); return r

def validate_nonce_ledger(r: object,*,expected_seq:int,prev:dict[str,Any]|None,keys:dict[str,Any]) -> list[str]:
    if type(r) is not dict or set(r)!=NONCE_LEDGER_FIELDS: return ["OWNER_NONCE_LEDGER_CLOSED_SCHEMA_INVALID"]
    errors=[]; prev_path=None if prev is None else prev["_path"]; prev_sha=None if prev is None else sha(canonical({k:v for k,v in prev.items() if k!="_path"}))
    if r.get("record_type")!="owner_authorization_nonce_ledger_entry" or r.get("schema_version")!="owner_authorization_nonce_ledger_entry.v1" or r.get("contract_id")!=V3.R3_CONTRACT_ID or r.get("never_public") is not True: errors.append("NONCE_LEDGER_IDENTITY_INVALID")
    if r.get("ledger_sequence")!=expected_seq or r.get("previous_ledger_entry_path")!=prev_path or r.get("previous_ledger_entry_sha256")!=prev_sha: errors.append("NONCE_LEDGER_SEQUENCE_OR_PREVIOUS_CHAIN_INVALID")
    if prev_path is not None and not re.fullmatch(r"owner-authorization/nonces/[0-9a-f]{64}\.json",prev_path): errors.append("NONCE_LEDGER_PREVIOUS_PATH_INVALID")
    if r.get("owner_admin_key_id")!=keys["OWNER_ADMIN"]["key_id"] or not V3.is_hex64(r.get("nonce_fingerprint")) or not V3.is_hex64(r.get("decision_nonce_sha256")): errors.append("NONCE_LEDGER_KEY_OR_FINGERPRINT_INVALID")
    core={k:v for k,v in r.items() if k!="owner_admin_signature_b64url"}
    if not verify_synth_sig("OWNER_ADMIN",NONCE_LEDGER_DOMAIN,canonical(core),r.get("owner_admin_signature_b64url")): errors.append("NONCE_LEDGER_DER_SIGNATURE_OR_DOMAIN_INVALID")
    return sorted(set(errors))

STATE_USE_FIELDS={"record_type","schema_version","contract_id","authorization_decision_token_sha256","authorization_decision_id","authorization_record_id","journal_id","actor_binding_digest","state_root_binding_digest","installation_binding_digest","authority_epoch_state","authority_epoch_pin","owner_admin_key_id","owner_trust_registry_id","owner_trust_registry_sha256","used_at","never_public"}
def make_state_use(decision: dict[str,Any],keys:dict[str,Any],journal_id:str,record_id:str,epoch_state="PINNED",epoch_pin=1) -> dict[str,Any]:
    return {"record_type":"authorization_decision_use_record","schema_version":V3.R3_SCHEMA_VERSION,"contract_id":V3.R3_CONTRACT_ID,"authorization_decision_token_sha256":V3.decision_token_sha256(decision),"authorization_decision_id":decision["authorization_decision_id"],"authorization_record_id":record_id,"journal_id":journal_id,"actor_binding_digest":decision["actor_binding_digest"],"state_root_binding_digest":decision["state_root_binding_digest"],"installation_binding_digest":decision["installation_binding_digest"],"authority_epoch_state":epoch_state,"authority_epoch_pin":epoch_pin,"owner_admin_key_id":keys["OWNER_ADMIN"]["key_id"],"owner_trust_registry_id":"74000000-0000-4000-8000-000000000801","owner_trust_registry_sha256":"f"*64,"used_at":"2026-12-30T09:00:00.000000Z","never_public":True}
def validate_state_use(r: object,*,decision:dict[str,Any],keys:dict[str,Any]) -> list[str]:
    if type(r) is not dict or set(r)!=STATE_USE_FIELDS: return ["STATE_USE_CLOSED_SCHEMA_INVALID"]
    errors=[]
    if r.get("record_type")!="authorization_decision_use_record" or r.get("schema_version")!=V3.R3_SCHEMA_VERSION or r.get("contract_id")!=V3.R3_CONTRACT_ID or r.get("never_public") is not True: errors.append("STATE_USE_IDENTITY_INVALID")
    if r.get("authorization_decision_token_sha256")!=V3.decision_token_sha256(decision) or r.get("authorization_decision_id")!=decision["authorization_decision_id"] or r.get("owner_admin_key_id")!=keys["OWNER_ADMIN"]["key_id"]: errors.append("STATE_USE_DECISION_OR_KEY_MISMATCH")
    if r.get("authority_epoch_state") not in {"PINNED","UNINITIALIZED_VERIFIED"}: errors.append("STATE_USE_EPOCH_STATE_INVALID")
    elif r.get("authority_epoch_state")=="PINNED" and (type(r.get("authority_epoch_pin")) is not int or r.get("authority_epoch_pin",-1)<0): errors.append("STATE_USE_PINNED_EPOCH_PIN_INVALID")
    elif r.get("authority_epoch_state")=="UNINITIALIZED_VERIFIED" and r.get("authority_epoch_pin") is not None: errors.append("STATE_USE_UNINITIALIZED_EPOCH_PIN_MUST_BE_NULL")
    for k in ("authorization_record_id","journal_id","owner_trust_registry_id"):
        if not V3.is_uuid4(r.get(k)): errors.append("STATE_USE_UUID_INVALID:"+k)
    return sorted(set(errors))

RESERVED_RE=re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.[A-Za-z0-9._-]*)?$",re.IGNORECASE)
SEGMENT_RE=re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
def validate_relroot_v04(value: object) -> list[str]:
    if type(value) is not str or not value or value.startswith("/") or value.endswith("/") or "\\" in value or ":" in value or any(ch.isspace() or ord(ch)>127 for ch in value): return ["T_RELROOT_ASCII_PATH_GRAMMAR_INVALID"]
    parts=value.split("/")
    if not 1<=len(parts)<=8 or any(not p for p in parts): return ["T_RELROOT_SEGMENT_COUNT_OR_EMPTY_INVALID"]
    errors=[]
    for p in parts:
        if SEGMENT_RE.fullmatch(p) is None or p.endswith(".") or RESERVED_RE.fullmatch(p): errors.append("T_RELROOT_SEGMENT_OR_RESERVED_INVALID:"+p)
    return errors
def validate_c05_policy(location: str,record:dict[str,Any]) -> list[str]:
    errors=[]
    if any(k in record for k in C05_FLAGS): errors.append("C05_BOOLEAN_MUST_NOT_BE_JSON_KEY")
    required={"compiled_pin_core","manifest","creation_receipt","proof","pre_r1_journal","migration_backup_evidence"}
    if location in required and record.get(POLICY_FIELD)!=POLICY_VALUE: errors.append("OWNER_RECOVERY_POLICY_REQUIRED_CONST_MISMATCH")
    return errors

LINEAGE_FIELDS={"record_type","schema_version","contract_id","backup_lineage_id","backup_rotation_generation","backup_fact_id","previous_backup_fact_id","previous_backup_manifest_sha256","manifest_byte_length","manifest_sha256","creation_receipt_id","creation_receipt_byte_length","creation_receipt_sha256","copy_set_digest","owner_admin_key_id","recorded_at","owner_admin_signature_b64url","never_public"}
LINEAGE_DOMAIN=b"adbflow.owner_backup.lineage_entry.v1"
def make_lineage(gen:int,fact:str,prev_fact:str|None,prev_sha:str|None,manifest_raw:bytes,keys:dict[str,Any]) -> dict[str,Any]:
    r={"record_type":"owner_backup_lineage_entry","schema_version":"owner_backup_lineage_entry.v1","contract_id":V3.R3_CONTRACT_ID,"backup_lineage_id":LINEAGE_ID,"backup_rotation_generation":gen,"backup_fact_id":fact,"previous_backup_fact_id":prev_fact,"previous_backup_manifest_sha256":prev_sha,"manifest_byte_length":len(manifest_raw),"manifest_sha256":sha(manifest_raw),"creation_receipt_id":"75000000-0000-4000-8000-000000000801","creation_receipt_byte_length":200,"creation_receipt_sha256":"a"*64,"copy_set_digest":"c"*64,"owner_admin_key_id":keys["OWNER_ADMIN"]["key_id"],"recorded_at":"2026-12-30T09:00:00.000000Z","owner_admin_signature_b64url":"","never_public":True}
    core={k:v for k,v in r.items() if k!="owner_admin_signature_b64url"}; r["owner_admin_signature_b64url"]=synth_sig("OWNER_ADMIN",LINEAGE_DOMAIN,canonical(core)); return r
def validate_lineage(r: object,*,keys:dict[str,Any],prev:dict[str,Any]|None=None) -> list[str]:
    if type(r) is not dict or set(r)!=LINEAGE_FIELDS: return ["LINEAGE_ENTRY_CLOSED_SCHEMA_INVALID"]
    errors=[]; gen=r.get("backup_rotation_generation")
    if r.get("record_type")!="owner_backup_lineage_entry" or r.get("schema_version")!="owner_backup_lineage_entry.v1" or r.get("contract_id")!=V3.R3_CONTRACT_ID or r.get("never_public") is not True: errors.append("LINEAGE_IDENTITY_INVALID")
    if gen==1:
        if r.get("previous_backup_fact_id") is not None or r.get("previous_backup_manifest_sha256") is not None: errors.append("GEN1_LINEAGE_PREVIOUS_MUST_BE_NULL")
    elif type(gen) is int and gen>1:
        if prev is None or prev.get("backup_rotation_generation")!=gen-1 or r.get("previous_backup_fact_id")!=prev.get("backup_fact_id") or r.get("previous_backup_manifest_sha256")!=prev.get("manifest_sha256"): errors.append("LINEAGE_CONTINUOUS_PREVIOUS_FACT_OR_MANIFEST_MISMATCH")
    else: errors.append("LINEAGE_GENERATION_INVALID")
    if r.get("owner_admin_key_id")!=keys["OWNER_ADMIN"]["key_id"] or not V3.is_hex64(r.get("manifest_sha256")) or type(r.get("manifest_byte_length")) is not int or r.get("manifest_byte_length",0)<1: errors.append("LINEAGE_MANIFEST_OR_KEY_PIN_INVALID")
    core={k:v for k,v in r.items() if k!="owner_admin_signature_b64url"}
    if not verify_synth_sig("OWNER_ADMIN",LINEAGE_DOMAIN,canonical(core),r.get("owner_admin_signature_b64url")): errors.append("LINEAGE_DER_SIGNATURE_OR_DOMAIN_INVALID")
    return sorted(set(errors))
def lineage_path(r:dict[str,Any]) -> str: return f"lineage/{r['backup_lineage_id']}/{r['backup_rotation_generation']}-{r['backup_fact_id']}.json"

RETIRE_CONFIRM={"RETIRE_FACT":"CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT","DESTROY_COPY":"CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION"}
RETIRE_DOMAIN=b"adbflow.owner_backup.retirement_record.v1"
def make_retirement(action:str,copy_id:str|None,keys:dict[str,Any]) -> dict[str,Any]:
    rid="76000000-0000-4000-8000-000000000801"; aid="76000000-0000-4000-8000-000000000811"
    r={"retirement_id":rid,"schema_version":"owner_trusted_backup_retirement_record.v1","contract_id":V3.R3_CONTRACT_ID,"action":action,"backup_fact_id":FACT_ID,"copy_id":copy_id,"ceremony_id":"76000000-0000-4000-8000-000000000821","ceremony_nonce":V3.b64url_encode(hashlib.sha256(b"ITEM270_RETIRE").digest()),"recorded_at":"2027-01-03T00:00:00.000000Z","retention_policy_id":V3.POLICY["retention_policy_id"],"retention_not_before":"2027-01-02T00:00:00.000000Z","confirmation_text":RETIRE_CONFIRM[action],"owner_admin_key_id":keys["OWNER_ADMIN"]["key_id"],"owner_admin_signature_b64url":"","audit_entry_ref_token":"r3audit:"+aid,"never_public":True}
    core={k:v for k,v in r.items() if k!="owner_admin_signature_b64url"}; r["owner_admin_signature_b64url"]=synth_sig("OWNER_ADMIN",RETIRE_DOMAIN,canonical(core)); return r
def validate_retirement(r:object,*,keys:dict[str,Any],now="2027-01-03T00:00:01.000000Z") -> list[str]:
    fields={"retirement_id","schema_version","contract_id","action","backup_fact_id","copy_id","ceremony_id","ceremony_nonce","recorded_at","retention_policy_id","retention_not_before","confirmation_text","owner_admin_key_id","owner_admin_signature_b64url","audit_entry_ref_token","never_public"}
    if type(r) is not dict or set(r)!=fields: return ["RETIREMENT_CLOSED_SCHEMA_INVALID"]
    errors=[]; action=r.get("action")
    if action not in RETIRE_CONFIRM or r.get("confirmation_text")!=RETIRE_CONFIRM.get(action): errors.append("RETIREMENT_ACTION_CONFIRMATION_MAP_INVALID")
    if action=="RETIRE_FACT" and r.get("copy_id") is not None: errors.append("RETIRE_FACT_COPY_ID_MUST_BE_NULL")
    if action=="DESTROY_COPY" and not V3.is_uuid4(r.get("copy_id")): errors.append("DESTROY_COPY_REQUIRES_COPY_ID")
    if r.get("retention_policy_id")!=V3.POLICY["retention_policy_id"] or r.get("owner_admin_key_id")!=keys["OWNER_ADMIN"]["key_id"] or r.get("audit_entry_ref_token")!="r3audit:"+r["audit_entry_ref_token"].split(":")[-1]: errors.append("RETIREMENT_POLICY_KEY_OR_AUDIT_REF_INVALID")
    try:
        if V3.utc_micro(r.get("recorded_at"))<V3.utc_micro(r.get("retention_not_before")) or V3.utc_micro(now)<V3.utc_micro(r.get("retention_not_before")): errors.append("RETIREMENT_BEFORE_RETENTION")
    except Exception: errors.append("RETIREMENT_TIME_INVALID")
    core={k:v for k,v in r.items() if k!="owner_admin_signature_b64url"}
    if not verify_synth_sig("OWNER_ADMIN",RETIRE_DOMAIN,canonical(core),r.get("owner_admin_signature_b64url")): errors.append("RETIREMENT_DER_SIGNATURE_OR_DOMAIN_INVALID")
    return sorted(set(errors))

RECOVERY_NONCE_DOMAIN=b"adbflow.owner_backup.recovery_authorization_nonce.v1"
RECOVERY_NONCE_LEDGER_DOMAIN=b"adbflow.owner_backup.recovery_nonce_ledger_entry.v1"
RECOVERY_DOMAIN=b"adbflow.owner_backup.recovery_record.v1"
RECOVERY_FIELDS_V04={"recovery_id","schema_version","contract_id","prior_backup_fact_id","new_backup_fact_id","new_backup_lineage_id","new_backup_rotation_generation","recovery_authorization_nonce_sha256","recovery_authorization_nonce","reason","confirmation_text","ceremony_id","ceremony_nonce","authorized_at","owner_admin_key_id","owner_admin_signature_b64url","audit_entry_ref_token","never_public"}
def recovery_nonce_sha(nonce_b64:str) -> str:
    raw=V3.b64url_decode(nonce_b64)
    if raw is None: raise ValueError("BAD_NONCE")
    return sha(RECOVERY_NONCE_DOMAIN+b"\x00"+raw)
def recovery_nonce_fp(nonce_b64:str) -> str:
    raw=V3.b64url_decode(nonce_b64)
    if raw is None: raise ValueError("BAD_NONCE")
    return sha(b"adbflow.owner_backup.authorization_nonce_fingerprint.v1\x00"+raw)
def make_recovery_claim(nonce_b64:str,keys:dict[str,Any]) -> tuple[dict[str,Any],str]:
    rid="77000000-0000-4000-8000-000000000801"; old="77000000-0000-4000-8000-000000000811"; new="77000000-0000-4000-8000-000000000812"; nsha=recovery_nonce_sha(nonce_b64)
    r={"record_type":"owner_backup_recovery_nonce_ledger_entry","schema_version":"owner_backup_recovery_nonce_ledger_entry.v1","contract_id":V3.R3_CONTRACT_ID,"recovery_id":rid,"recovery_authorization_nonce_sha256":nsha,"nonce_fingerprint":recovery_nonce_fp(nonce_b64),"prior_backup_fact_id":old,"new_backup_fact_id":new,"new_backup_lineage_id":LINEAGE_ID,"new_backup_rotation_generation":2,"owner_admin_key_id":keys["OWNER_ADMIN"]["key_id"],"recorded_at":"2026-12-30T09:00:00.000000Z","owner_admin_signature_b64url":"","never_public":True}
    core={k:v for k,v in r.items() if k!="owner_admin_signature_b64url"}; r["owner_admin_signature_b64url"]=synth_sig("OWNER_ADMIN",RECOVERY_NONCE_LEDGER_DOMAIN,canonical(core)); return r,"recovery-nonces/"+nsha+".json"
def make_recovery_record(nonce_b64:str,keys:dict[str,Any]) -> dict[str,Any]:
    rid="77000000-0000-4000-8000-000000000801"; old="77000000-0000-4000-8000-000000000811"; new="77000000-0000-4000-8000-000000000812"
    r={"recovery_id":rid,"schema_version":"owner_trusted_backup_recovery_record.v1","contract_id":V3.R3_CONTRACT_ID,"prior_backup_fact_id":old,"new_backup_fact_id":new,"new_backup_lineage_id":LINEAGE_ID,"new_backup_rotation_generation":2,"recovery_authorization_nonce_sha256":recovery_nonce_sha(nonce_b64),"recovery_authorization_nonce":nonce_b64,"reason":"OWNER_KEY_LOST","confirmation_text":"CONFIRM_OWNER_OFFLINE_BACKUP_RECOVERY_REAUTHORIZATION","ceremony_id":"77000000-0000-4000-8000-000000000821","ceremony_nonce":V3.b64url_encode(hashlib.sha256(b"ITEM270_RECOVERY_CEREMONY").digest()),"authorized_at":"2026-12-30T09:00:00.000000Z","owner_admin_key_id":keys["OWNER_ADMIN"]["key_id"],"owner_admin_signature_b64url":"","audit_entry_ref_token":"r3audit:77000000-0000-4000-8000-000000000831","never_public":True}
    core={k:v for k,v in r.items() if k!="owner_admin_signature_b64url"}; r["owner_admin_signature_b64url"]=synth_sig("OWNER_ADMIN",RECOVERY_DOMAIN,canonical(core)); return r
def validate_recovery_claim_and_record(claim:object,record:object,*,keys:dict[str,Any]) -> list[str]:
    cf={"record_type","schema_version","contract_id","recovery_id","recovery_authorization_nonce_sha256","nonce_fingerprint","prior_backup_fact_id","new_backup_fact_id","new_backup_lineage_id","new_backup_rotation_generation","owner_admin_key_id","recorded_at","owner_admin_signature_b64url","never_public"}
    if type(claim) is not dict or set(claim)!=cf: return ["RECOVERY_CLAIM_CLOSED_SCHEMA_INVALID"]
    errors=[]
    if type(record) is not dict or set(record)!=RECOVERY_FIELDS_V04: return ["RECOVERY_RECORD_CLOSED_SCHEMA_INVALID"]
    if claim.get("prior_backup_fact_id")==claim.get("new_backup_fact_id") or claim.get("owner_admin_key_id")!=keys["OWNER_ADMIN"]["key_id"]: errors.append("RECOVERY_CLAIM_FACTS_OR_KEY_INVALID")
    if record.get("recovery_id")!=claim.get("recovery_id") or record.get("prior_backup_fact_id")!=claim.get("prior_backup_fact_id") or record.get("new_backup_fact_id")!=claim.get("new_backup_fact_id") or record.get("new_backup_lineage_id")!=claim.get("new_backup_lineage_id") or record.get("new_backup_rotation_generation")!=claim.get("new_backup_rotation_generation"): errors.append("RECOVERY_RECORD_DISAGREES_WITH_NONCE_CLAIM")
    nsha=recovery_nonce_sha(record.get("recovery_authorization_nonce",""))
    if record.get("recovery_authorization_nonce_sha256")!=nsha or claim.get("recovery_authorization_nonce_sha256")!=nsha or claim.get("nonce_fingerprint")!=recovery_nonce_fp(record["recovery_authorization_nonce"]): errors.append("RECOVERY_NONCE_HASH_OR_FINGERPRINT_MISMATCH")
    if record.get("owner_admin_key_id")!=keys["OWNER_ADMIN"]["key_id"] or record.get("audit_entry_ref_token")!="r3audit:"+record["audit_entry_ref_token"].split(":")[-1]: errors.append("RECOVERY_KEY_OR_AUDIT_REF_INVALID")
    for obj,domain in ((claim,RECOVERY_NONCE_LEDGER_DOMAIN),(record,RECOVERY_DOMAIN)):
        core={k:v for k,v in obj.items() if k!="owner_admin_signature_b64url"}
        if not verify_synth_sig("OWNER_ADMIN",domain,canonical(core),obj.get("owner_admin_signature_b64url")): errors.append("RECOVERY_DER_SIGNATURE_OR_DOMAIN_INVALID")
    return sorted(set(errors))

def path_for_record(kind:str,rid:str) -> str:
    if kind=="retire": return "records/retirements/"+rid+".json"
    if kind=="recovery": return "records/recoveries/"+rid+".json"
    if kind=="lineage": raise ValueError("lineage needs fact/gen")
    raise ValueError("unknown fixed record kind")
