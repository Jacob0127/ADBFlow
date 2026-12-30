#!/usr/bin/env python3
"""Execute every replayable v0.4.1 vector through validator and oracle."""
from __future__ import annotations
import argparse, copy, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/"src"))
from adbflow.r3_akey011 import fixtures as f
from adbflow.r3_akey011.canonical import ValidationFailure, canonical_v1_bytes, parse_json, parse_der_ecdsa_signature, sha256_hex, strict_b64url_decode
from adbflow.r3_akey011.oracle import allowed_purposes_ok, relroot_ok
from adbflow.r3_akey011.synthetic import sign_record
from adbflow.r3_akey011.validator import registry_source_binding, validate_record
VECTORS=ROOT/"tests/r3_akey011/vectors-v0.4.1.json"

def custody(): return {"record_type":"owner_backup_key_custody_evidence","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","evidence_id":f.uid(1701),"key_id":f.ADMIN_KEY,"key_role":"OWNER_ADMIN","provider":"WINDOWS_CNG_NONEXPORTABLE","provider_profile":"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1","public_key_der_spki_sha256":sha256_hex(f.ADMIN_SPKI),"private_key_exportable":False,"private_key_readable_by_runtime":False,"provider_attestation_type":"WINDOWS_CNG_NONEXPORTABLE_POLICY","provider_attestation_byte_length":12,"provider_attestation_sha256":f.h("att"),"issued_at":"2026-12-01T00:00:00.000000Z","valid_until":"2027-01-01T00:00:00.000000Z","never_public":True}
def logical_pre():
    raw=bytes(range(32)); return {"record_type":"owner_trusted_backup_logical_payload","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","backup_fact_id":f.FACT,"backup_purpose":"PRE_R1_KEY_UPGRADE","subject_original_byte_length":32,"subject_original_sha256":sha256_hex(raw),"never_public":True,"key_byte_length":32,"key_material_b64url":f.b64url_encode(raw),"key_sha256":sha256_hex(raw)}
def logical_legacy():
    raw=b"legacy-raw"; return {"record_type":"owner_trusted_backup_logical_payload","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","backup_fact_id":f.FACT,"backup_purpose":"LEGACY_90C_MIGRATION","subject_original_byte_length":len(raw),"subject_original_sha256":sha256_hex(raw),"never_public":True,"legacy_raw_b64url":f.b64url_encode(raw)}
def protected_ok(): return {"schema_version":"pre_r1_key_upgrade_result.v1","contract_id":"adbflow-phase1-v2-hardened-r3","request_id":f.uid(1901),"action":"PRE_R1_UPGRADE","result_state":"COMPLETED","reason_code":"OK","exit_code":0,"verified":True,"verified_scope":"KEY_VERIFIER","write_dispatched":True,"observed_transition":True,"idempotent_replay":False,"recovery_required":False,"never_public":True}
def state_use(): return {"record_type":"authorization_decision_use_record","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","authorization_decision_token_sha256":f.h("token"),"authorization_decision_id":f.uid(2001),"authorization_record_id":f.uid(2002),"journal_id":f.uid(2003),"actor_binding_digest":f.h("actor"),"state_root_binding_digest":f.h("root"),"installation_binding_digest":f.h("installation"),"authority_epoch_state":"PINNED","authority_epoch_pin":1,"owner_admin_key_id":f.ADMIN_KEY,"owner_trust_registry_id":f.uid(2004),"owner_trust_registry_sha256":f.h("registry"),"used_at":"2026-12-30T09:00:00.000000Z","never_public":True}
def consumption(): return {"record_type":"trust_consumption_record","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","consumption_event_id":f.uid(2101),"subject_id":f.uid(2102),"subject_raw_byte_length":0,"subject_raw_sha256":"","subject_digest_input":"EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256","journal_id":f.uid(2103),"operation_kind":"R1_KEY_COMMITMENT_UPGRADE","subject_kind":"PRE_R1_KEY_UPGRADE_PROOF","consumed_at":"2026-12-30T09:00:00.000000Z","actor_kind":"STATE_ROOT_OWNER","actor_binding_digest":f.h("actor"),"state_root_binding_digest":f.h("root"),"installation_binding_digest":f.h("installation"),"qa_harness_ref":None,"authorization_evidence_ref_token":"r3auth-evidence:"+f.uid(2104),"authorization_evidence_record_byte_length":10,"authorization_evidence_record_sha256":f.h("auth"),"authorization_decision_token_sha256":f.h("token"),"trust_anchor_registry_id":f.uid(2105),"trust_anchor_registry_byte_length":10,"trust_anchor_registry_sha256":f.h("registry"),"actor_trust_anchor_id":f.uid(2106),"owner_source_anchor_id":f.SOURCE_ANCHOR,"authority_epoch_state":"PINNED","authority_epoch_pin":1,"rollback_releases_consumption":False,"never_public":True}

def at(value,path):
    for key in path[:-1]: value=value[key]
    return value,path[-1]
def apply_ops(record,ops):
    for op in ops:
        kind=op["op"]
        if kind=="set": parent,key=at(record,op["path"]); parent[key]=copy.deepcopy(op["value"])
        elif kind=="delete": parent,key=at(record,op["path"]); del parent[key]
        elif kind=="merge": record.update(copy.deepcopy(op["value"]))
        elif kind=="reverse": parent,key=at(record,op["path"]); parent[key].reverse()
        elif kind=="call":
            name=op["name"]
            if name=="recompute_anchor": idx=op["index"]; record["entries"][idx]["anchor_binding_digest"]=f.anchor_digest(record["entries"][idx])
            elif name=="recompute_registry_binding": record["source_binding_digest"]=registry_source_binding(record); sign_record(record,"registry_signature_b64url","OWNER_ADMIN","adbflow.trust.owner_backup_registry.admin.v1")
            elif name=="resign_audit": sign_record(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_trusted_backup.custody_audit_entry.v1")
            elif name=="resign_nonce": sign_record(record,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.authorization_nonce_ledger_entry.v1")
            elif name=="recompute_copy_set": record["copy_set_digest"]=f.copy_digest(record["artifact_copy_pins"])
            else: raise AssertionError(name)
        else: raise AssertionError(kind)
    return record

def fixture(name):
    if name=="registry": return f.registry(),"owner_trusted_backup_registry",{"now":"2026-12-30T00:00:00.000000Z"}
    if name=="custody": return custody(),"owner_backup_key_custody_evidence",{}
    if name=="wrapped": return f.wrapped_payload(),"owner_trusted_backup_wrapped_payload",{}
    if name=="logical_pre": return logical_pre(),"owner_trusted_backup_logical_payload",{}
    if name=="logical_legacy": return logical_legacy(),"owner_trusted_backup_logical_payload",{}
    if name in {"audit_genesis","audit_seq2"}:
        first,first_raw=f.audit_backup()
        if name=="audit_genesis": return first,"owner_trusted_backup_custody_audit_entry",{"now":"2026-12-30T10:00:00.000000Z","previous_audit":None,"expected_source_anchor_id":f.SOURCE_ANCHOR,"expected_owner_admin_key_id":f.ADMIN_KEY,"expected_lineage_id":f.LINEAGE}
        second,_=f.audit_backup(2,(first,first_raw)); second["audit_entry_id"]=f.uid(1401); sign_record(second,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_trusted_backup.custody_audit_entry.v1")
        return second,"owner_trusted_backup_custody_audit_entry",{"now":"2026-12-30T10:00:00.000000Z","previous_audit":(first,first_raw),"expected_source_anchor_id":f.SOURCE_ANCHOR,"expected_owner_admin_key_id":f.ADMIN_KEY,"expected_lineage_id":f.LINEAGE}
    if name=="artifact_pins":
        _,audit_raw=f.audit_backup(); pins=f.artifact_pins(); return pins,"artifact_pins",{"now":"2026-12-30T10:00:00.000000Z","previous_audit":None,"expected_source_anchor_id":f.SOURCE_ANCHOR,"expected_owner_admin_key_id":f.ADMIN_KEY,"expected_lineage_id":f.LINEAGE,"custody_audit_raw_by_ref":{"r3audit:"+f.AUDIT_ID:audit_raw}}
    if name in {"nonce1","nonce2","nonce_cross"}:
        first,raw=f.nonce_ledger(1)
        if name=="nonce1": return first,"owner_authorization_nonce_ledger_entry",{"previous_nonce_ledger":None,"nonce_ledger_chain":(),"cross_ledger_fingerprints":frozenset()}
        if name=="nonce_cross": return first,"owner_authorization_nonce_ledger_entry",{"previous_nonce_ledger":None,"nonce_ledger_chain":(),"cross_ledger_fingerprints":frozenset({first["nonce_fingerprint"]})}
        second,_=f.nonce_ledger(2,(first,raw),{"decision_nonce":f.nonce("decision-2")}); return second,"owner_authorization_nonce_ledger_entry",{"previous_nonce_ledger":(first,raw),"nonce_ledger_chain":((first,raw),),"cross_ledger_fingerprints":frozenset()}
    if name=="protected_ok": return protected_ok(),"protected_result",{}
    if name in {"state_use","state_use_existing"}:
        from adbflow.r3_akey011.canonical import domain_hash
        decision=f.decision(); registry=f.registry(); registry_raw=canonical_v1_bytes(registry); token=domain_hash("adbflow.owner_backup.authorization_decision_token.v1",canonical_v1_bytes(decision))
        auth={"record_type":"local_operator_authorization_evidence","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","authorization_record_id":f.uid(2201),"operation_scope":"R1_KEY_COMMITMENT_UPGRADE","actor_kind":"STATE_ROOT_OWNER","actor_binding_digest":decision["actor_binding_digest"],"state_root_binding_digest":decision["state_root_binding_digest"],"authorization_source":"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","qa_harness_ref":None,"explicit_local_selection":True,"single_transaction":True,"authorization_decision_token_sha256":token,"authorization_decision_ref_token":"r3auth:"+decision["authorization_decision_id"],"issued_at":"2026-12-30T08:40:00.000000Z","never_public":True,"actor_trust_anchor_id":f.ISSUER_ANCHOR,"trust_anchor_registry_id":registry["registry_id"],"trust_anchor_registry_byte_length":len(registry_raw),"trust_anchor_registry_sha256":sha256_hex(registry_raw)}
        journal={"record_type":"protected_pre_r1_key_upgrade_journal","contract_id":"adbflow-phase1-v2-hardened-r3","journal_id":f.uid(2202),"authorization_decision_token_sha256":token,"actor_binding_digest":decision["actor_binding_digest"],"state_root_binding_digest":decision["state_root_binding_digest"],"installation_binding_digest":decision["installation_binding_digest"],"epoch_state":"PINNED","epoch_pin":1}
        record=state_use(); record.update({"authorization_decision_token_sha256":token,"authorization_decision_id":decision["authorization_decision_id"],"authorization_record_id":auth["authorization_record_id"],"journal_id":journal["journal_id"],"actor_binding_digest":decision["actor_binding_digest"],"state_root_binding_digest":decision["state_root_binding_digest"],"installation_binding_digest":decision["installation_binding_digest"],"owner_admin_key_id":registry["owner_admin_key_id"],"owner_trust_registry_id":registry["registry_id"],"owner_trust_registry_sha256":sha256_hex(registry_raw)})
        return record,"authorization_decision_use_record",{"now":"2026-12-30T09:30:00.000000Z","owner_decision":(decision,canonical_v1_bytes(decision)),"authorization_evidence":(auth,canonical_v1_bytes(auth)),"journal":(journal,canonical_v1_bytes(journal)),"owner_trust_registry":(registry,registry_raw),"epoch_state":"PINNED","epoch_pin":1,"existing_state_use_raw":canonical_v1_bytes(record) if name=="state_use_existing" else None}
    if name in {"consumption","consumption_conflict"}:
        record=consumption(); subject=canonical_v1_bytes({"record_type":"pre_r1_key_upgrade_proof"}); record["subject_raw_byte_length"]=len(subject); record["subject_raw_sha256"]=sha256_hex(subject)
        return record,"trust_consumption_record",{"subject_raw_by_ref":{record["subject_id"]:subject},"existing_consumption_raw":b"{}" if name=="consumption_conflict" else None}
    raise AssertionError(name)

def primitive(vector):
    op=vector["fixture"].split(":",1)[1]; value=vector["exact_mutation"]["input"]
    if op=="allowed_purposes": ok=allowed_purposes_ok(value); return ok,ok
    if op=="relroot": ok=relroot_ok(value); return ok,ok
    if op=="canonical_json":
        try: obj=parse_json(value); parse_json(canonical_v1_bytes(obj).decode()); ok=True
        except ValidationFailure: ok=False
        return ok,ok
    if op=="der_signature":
        try: parse_der_ecdsa_signature(value); ok=True
        except ValidationFailure: ok=False
        return ok,ok
    if op=="b64url_one_byte":
        try: strict_b64url_decode(value,1); ok=True
        except ValidationFailure: ok=False
        return ok,ok
    raise AssertionError(op)

def run():
    data=json.loads(VECTORS.read_text(encoding="utf-8")); results=[]; assertions=0
    from adbflow.r3_akey011.oracle import oracle_record_ok
    for vector in data["vectors"]:
        expected=vector["expected"]=="ACCEPT"
        if vector["fixture"].startswith("raw:"): validator_ok,oracle_ok=primitive(vector)
        else:
            record,kind,context=fixture(vector["fixture"]); record=apply_ops(record,vector["exact_mutation"])
            if isinstance(context,dict): context.setdefault("context_version","adbflow.r3.akey011.verification_context.v1")
            try: validate_record(record,kind,context=context); validator_ok=True
            except ValidationFailure: validator_ok=False
            oracle_ok=oracle_record_ok(kind,record,context)
        ok=validator_ok==expected and oracle_ok==expected; assertions+=len(vector["assertions"])
        results.append({"id":vector["id"],"expected":vector["expected"],"validator_ok":validator_ok,"oracle_ok":oracle_ok,"pass":ok})
    return {"kind":"TEST_ONLY_EXECUTABLE_VECTOR_RESULT","total":len(results),"passed":sum(x["pass"] for x in results),"assertions":assertions,"rc":0 if all(x["pass"] for x in results) else 1,"results":results}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--report"); args=ap.parse_args(); result=run()
    if args.report: Path(args.report).write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("kind","total","passed","assertions","rc")})); return result["rc"]
if __name__=="__main__": raise SystemExit(main())
