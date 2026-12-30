from __future__ import annotations
import copy
import json
import subprocess
import unittest
from pathlib import Path

from adbflow.r3_akey011 import fixtures as f
from adbflow.r3_akey011.canonical import (ValidationFailure, canonical_v1_bytes, encode_der_ecdsa_signature,
    parse_der_ecdsa_signature, parse_json, sha256_hex, strict_b64url_decode)
from adbflow.r3_akey011.oracle import *
from adbflow.r3_akey011.schema import SchemaChecker, load_bundle
from adbflow.r3_akey011.synthetic import sign_record, synthetic_sign, verify_synthetic
from adbflow.r3_akey011.validator import validate_artifact_pins, validate_audit, validate_record

ROOT = Path(__file__).resolve().parents[2]

class CandidateTests(unittest.TestCase):
    def context(self, kind, record, **kw):
        now=kw.get("now","2027-01-03T00:00:01.000000Z")
        if kind=="owner_trusted_backup_registry": return {"now":now}
        if kind=="artifact_pins":
            _,raw=f.audit_backup(); return {"now":now,"previous_audit":None,"expected_source_anchor_id":f.SOURCE_ANCHOR,"expected_owner_admin_key_id":f.ADMIN_KEY,"expected_lineage_id":f.LINEAGE,"custody_audit_raw_by_ref":{"r3audit:"+f.AUDIT_ID:raw}}
        if kind=="owner_trusted_backup_custody_audit_entry":
            if record["audit_sequence"]==1: prev=None
            else:
                first,first_raw=f.audit_backup(); prev=(first,first_raw)
            return {"now":now,"previous_audit":prev,"expected_source_anchor_id":f.SOURCE_ANCHOR,"expected_owner_admin_key_id":f.ADMIN_KEY,"expected_lineage_id":f.LINEAGE}
        if kind=="owner_pre_r1_authorization_decision": return {"now":now}
        if kind=="owner_authorization_nonce_ledger_entry":
            if record["ledger_sequence"]==1: return {"previous_nonce_ledger":None,"nonce_ledger_chain":(),"cross_ledger_fingerprints":frozenset()}
            first,raw=f.nonce_ledger(1); return {"previous_nonce_ledger":(first,raw),"nonce_ledger_chain":((first,raw),),"cross_ledger_fingerprints":frozenset()}
        if kind=="owner_trusted_backup_retirement_record": return {"now":now,"fact_copy_ids":(f.COPY_A,f.COPY_B),"prior_retire":record["action"]=="RETIRE_FACT" or bool(kw.get("prior_retire",False))}
        if kind=="owner_backup_recovery_nonce_ledger_entry": return {"cross_ledger_fingerprints":frozenset(),"existing_recovery_claim_raw":None}
        if kind=="owner_trusted_backup_recovery_record": return {"now":now,"cross_ledger_fingerprints":frozenset()}
        if kind=="protected_result": return {}
        return None
    def accept(self, record, kind, **kw):
        context=kw.pop("context",None); context=self.context(kind,record,**kw) if context is None else context
        context.setdefault("context_version","adbflow.r3.akey011.verification_context.v1") if isinstance(context,dict) else None; validate_record(record, kind, context=context)
    def reject(self, record, kind, **kw):
        context=kw.pop("context",None); context=self.context(kind,record,**kw) if context is None else context
        with self.assertRaises(ValidationFailure): context.setdefault("context_version","adbflow.r3.akey011.verification_context.v1") if isinstance(context,dict) else None; validate_record(record, kind, context=context)

    def test_01_bundle_and_closed_schemas(self):
        self.assertEqual(SchemaChecker(load_bundle()).check_bundle(), [])
        bundle = load_bundle(); self.assertEqual(len(bundle["$defs"]), 57)
        for name in ("owner_trusted_backup_manifest", "pre_r1_key_upgrade_proof", "protected_pre_r1_key_upgrade_journal",
                     "migration_backup_evidence", "owner_backup_lineage_entry", "owner_trusted_backup_recovery_record"):
            self.assertFalse(bundle["$defs"][name].get("additionalProperties", True))
        self.assertNotIn("authorization_evidence_byte_length", bundle["$defs"]["pre_r1_key_upgrade_proof"]["properties"])
        self.assertIn("authorization_evidence_record_byte_length", bundle["$defs"]["pre_r1_key_upgrade_proof"]["required"])
        self.assertNotIn("authorization_evidence_sha256", bundle["$defs"]["migration_backup_evidence"]["properties"])

    def test_02_canonical_json(self):
        self.assertEqual(canonical_v1_bytes({"z":"雪","a":1}),'{"a":1,"z":"雪"}'.encode())
        for raw in ('{"a":1,"a":2}', '{"a":NaN}'):
            with self.assertRaises(ValidationFailure): parse_json(raw)

    def test_03_allowed_purposes(self):
        good=["LEGACY_90C_MIGRATION","PRE_R1_KEY_UPGRADE"]; self.assertTrue(allowed_purposes_ok(good))
        for value in (good[:1],good[::-1],good+["ALIAS"],[good[0],good[0]]): self.assertFalse(allowed_purposes_ok(value))

    def test_04_wrapped_ciphertext(self):
        good=f.wrapped_payload(5); self.accept(good,"owner_trusted_backup_wrapped_payload")
        padded=copy.deepcopy(good); padded["ciphertext_b64url"]+="="
        wronglen=copy.deepcopy(good); wronglen["logical_payload_byte_length"]=6
        trunc=copy.deepcopy(good); trunc["ciphertext_b64url"]=trunc["ciphertext_b64url"][:-1]
        badchar=copy.deepcopy(good); badchar["ciphertext_b64url"]="!!!!!"
        badtag=copy.deepcopy(good); badtag["tag_b64url"]="!"*22
        for bad in (padded,wronglen,trunc,badchar,badtag): self.reject(bad,"owner_trusted_backup_wrapped_payload")
        self.assertFalse(ciphertext_ok("B",1))
        with self.assertRaises(ValidationFailure): strict_b64url_decode("B",1)

    def test_05_registry_roles_and_mutations(self):
        good=f.registry(); self.accept(good,"owner_trusted_backup_registry",now="2026-12-30T00:00:00.000000Z")
        reused=copy.deepcopy(good); reused["entries"][2]["owner_source_key_id"]=reused["entries"][0]["owner_admin_key_id"]; reused["entries"][2]["anchor_binding_digest"]=f.anchor_digest(reused["entries"][2]); self.reject(reused,"owner_trusted_backup_registry")
        extra=copy.deepcopy(good); extra["entries"][1]["custody_evidence_id"]=f.uid(999); self.reject(extra,"owner_trusted_backup_registry")
        duplicate=copy.deepcopy(good); duplicate["entries"].append(copy.deepcopy(good["entries"][2])); duplicate["entries"][-1]["anchor_id"]=f.uid(990); self.reject(duplicate,"owner_trusted_backup_registry")
        window=copy.deepcopy(good); window["entries"][1]["active_until"]=window["entries"][1]["active_from"]; window["entries"][1]["anchor_binding_digest"]=f.anchor_digest(window["entries"][1]); self.reject(window,"owner_trusted_backup_registry")
        mismatch=copy.deepcopy(good); mismatch["owner_admin_public_key_der_spki_b64url"]=f.SOURCE_SPKI_B64; self.reject(mismatch,"owner_trusted_backup_registry")

    def test_06_custody_evidence(self):
        good={"record_type":"owner_backup_key_custody_evidence","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","evidence_id":f.uid(1501),"key_id":f.ADMIN_KEY,"key_role":"OWNER_ADMIN","provider":"WINDOWS_CNG_NONEXPORTABLE","provider_profile":"WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1","public_key_der_spki_sha256":sha256_hex(f.ADMIN_SPKI),"private_key_exportable":False,"private_key_readable_by_runtime":False,"provider_attestation_type":"WINDOWS_CNG_NONEXPORTABLE_POLICY","provider_attestation_byte_length":12,"provider_attestation_sha256":f.h("att"),"issued_at":"2026-12-01T00:00:00.000000Z","valid_until":"2027-01-01T00:00:00.000000Z","never_public":True}
        self.accept(good,"owner_backup_key_custody_evidence")
        bad=copy.deepcopy(good); bad["private_key_readable_by_runtime"]=True; self.reject(bad,"owner_backup_key_custody_evidence")
        bad=copy.deepcopy(good); bad["valid_until"]=good["issued_at"]; self.reject(bad,"owner_backup_key_custody_evidence")

    def test_07_artifact_pins_closed_alias(self):
        good=f.artifact_pins(); validate_artifact_pins(good,context=self.context("artifact_pins",good))
        old=copy.deepcopy(good); old["artifact_copy_pins"][0]["audit_entry_ref_token"]="r3audit:"+f.AUDIT_ID
        self.assertFalse(copy_pins_ok(old["artifact_copy_pins"])); self.assertNotEqual(SchemaChecker().check(old,"artifact_pins"),[])
        missing=copy.deepcopy(good); del missing["custody_audit_entry_ref_token"]; self.assertNotEqual(SchemaChecker().check(missing,"artifact_pins"),[])
        reverse=copy.deepcopy(good); reverse["artifact_copy_pins"].reverse(); self.reject(reverse,"artifact_pins")
        two=copy.deepcopy(good); two["artifact_copy_pins"][1]["copy_role"]="PRIMARY"; self.reject(two,"artifact_pins")
        alias=copy.deepcopy(good); alias["authorization_evidence_byte_length"]=1; self.assertNotEqual(SchemaChecker().check(alias,"artifact_pins"),[])

    def test_08_audit_branches_and_chain(self):
        first,first_raw=f.audit_backup(); self.accept(first,"owner_trusted_backup_custody_audit_entry")
        next_id=f.uid(1401); retire={"record_type":"owner_trusted_backup_custody_audit_entry","schema_version":"2.3","contract_id":"adbflow-phase1-v2-hardened-r3","audit_entry_id":next_id,"audit_action":"RETIREMENT_RECORDED","owner_source_anchor_id":f.SOURCE_ANCHOR,"owner_admin_key_id":f.ADMIN_KEY,"ceremony_id":f.uid(1402),"ceremony_nonce":f.nonce("audit2"),"ceremony_sequence":2,"audit_sequence":2,"previous_audit_entry_ref_token":"r3audit:"+first["audit_entry_id"],"previous_audit_entry_sha256":sha256_hex(first_raw),"appended_at":"2026-12-30T09:01:00.000000Z","retirement_id":f.uid(1403),"retirement_record_ref_token":"r3retire:"+f.uid(1403),"retirement_record_byte_length":100,"retirement_record_sha256":f.h("retire"),"never_public":True}
        sign_record(retire,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_trusted_backup.custody_audit_entry.v1"); validate_audit(retire,context={"previous_audit":(first,first_raw),"expected_source_anchor_id":f.SOURCE_ANCHOR,"expected_owner_admin_key_id":f.ADMIN_KEY,"expected_lineage_id":f.LINEAGE,"now":"2027-01-03T00:00:01.000000Z"})
        gap=copy.deepcopy(retire); gap["audit_sequence"]=3; sign_record(gap,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_trusted_backup.custody_audit_entry.v1")
        with self.assertRaises(ValidationFailure): validate_audit(gap,context={"previous_audit":(first,first_raw),"expected_source_anchor_id":f.SOURCE_ANCHOR,"expected_owner_admin_key_id":f.ADMIN_KEY,"expected_lineage_id":f.LINEAGE,"now":"2027-01-03T00:00:01.000000Z"})
        mixed=copy.deepcopy(retire); mixed["backup_fact_id"]=f.FACT; self.assertNotEqual(SchemaChecker().check(mixed,"owner_trusted_backup_custody_audit_entry"),[])
        genesis=copy.deepcopy(first); genesis["previous_audit_entry_ref_token"]="r3audit:"+next_id; self.reject(genesis,"owner_trusted_backup_custody_audit_entry")

    def test_09_der_and_synthetic_domain(self):
        good=encode_der_ecdsa_signature(1,2); self.assertTrue(sig_der_ok(good)); self.assertEqual(parse_der_ecdsa_signature(good),(1,2))
        for bad in ("",good+"=","AAAA","MEUCIQAB","AAAAA"): self.assertFalse(sig_der_ok(bad))
        domain="adbflow.owner_backup.retirement_record.v1"; record={"x":1}; sign_record(record,"s","OWNER_ADMIN",domain)
        self.assertTrue(verify_synthetic(record,"s","OWNER_ADMIN",domain)); self.assertFalse(verify_synthetic({"x":2,"s":record["s"]},"s","OWNER_ADMIN",domain)); self.assertFalse(verify_synthetic(record,"s","OWNER_ADMIN","adbflow.wrong"))

    def test_10_relroot_and_c05(self):
        for good in ("AdbFlow/trust-config","A/Long-directory_1.2","backup"): self.assertTrue(relroot_ok(good))
        for bad in ("","a/../b","/a","a/","a//b","CON","Lpt9.txt","a/CON/b","a/b.","C:/a","a\\b","雪","a/"+"x"*65): self.assertFalse(relroot_ok(bad))
        policy={"owner_recovery_policy":"OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1"}
        self.assertTrue(c05_policy_ok(policy)); self.assertFalse(c05_policy_ok({**policy,"automatic_recovery":False})); self.assertFalse(c05_policy_ok({}))

    def test_11_nonce_state_use_replay(self):
        first,raw=f.nonce_ledger(1); self.assertTrue(nonce_fingerprint_ok(f.decision()["decision_nonce"],first["nonce_fingerprint"])); self.accept(first,"owner_authorization_nonce_ledger_entry")
        second,raw2=f.nonce_ledger(2,(first,raw),{"decision_nonce":f.nonce("decision-2")}); self.accept(second,"owner_authorization_nonce_ledger_entry")
        self.assertTrue(evaluate("nonce_ledger_chain",[(first,raw),(second,raw2)]))
        wrong=copy.deepcopy(second); wrong["previous_ledger_entry_sha256"]="0"*64; self.assertFalse(evaluate("nonce_ledger_chain",[(first,raw),(wrong,raw2)]))
        self.assertTrue(authorization_replay_ok(first,raw,first,raw)); self.assertFalse(authorization_replay_ok(first,raw,second,raw2)); self.assertFalse(authorization_replay_ok(None,None,second,raw2,cross_ledger_fingerprints={second["nonce_fingerprint"]}))
        self.assertTrue(state_use_shape_ok({"authority_epoch_state":"PINNED","authority_epoch_pin":2})); self.assertTrue(state_use_shape_ok({"authority_epoch_state":"UNINITIALIZED_VERIFIED","authority_epoch_pin":None})); self.assertFalse(state_use_shape_ok({"authority_epoch_state":"UNINITIALIZED_VERIFIED","authority_epoch_pin":0}))

    def test_12_lineage_authoritative_max(self):
        raws=[b"manifest-one",b"manifest-two"]; one=f.lineage_entry(1,f.uid(1601),raws[0]); two=f.lineage_entry(2,f.uid(1602),raws[1],one)
        self.accept(one,"owner_backup_lineage_entry"); self.accept(two,"owner_backup_lineage_entry")
        bysha={sha256_hex(raw):raw for raw in raws}; self.assertTrue(lineage_chain_ok([one,two],bysha)); self.assertEqual(authoritative_next_generation([one,two]),3)
        broken=copy.deepcopy(two); broken["previous_backup_fact_id"]=f.uid(1699); sign_record(broken,"owner_admin_signature_b64url","OWNER_ADMIN","adbflow.owner_backup.lineage_entry.v1")
        self.assertFalse(lineage_chain_ok([one,broken],bysha)); self.assertIsNone(authoritative_next_generation([one,broken])); self.assertEqual(authoritative_next_generation([]),1)

    def test_13_retirement_mapping_retention(self):
        retire=f.retirement(); self.accept(retire,"owner_trusted_backup_retirement_record"); self.assertTrue(retirement_ok(retire,now="2027-01-03T00:00:01.000000Z")); self.assertFalse(retirement_ok(retire,now="2027-01-01T00:00:00.000000Z"))
        wrong=copy.deepcopy(retire); wrong["confirmation_text"]="CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION"; self.reject(wrong,"owner_trusted_backup_retirement_record")
        destroy=f.retirement("DESTROY_COPY",f.COPY_A); self.accept(destroy,"owner_trusted_backup_retirement_record",prior_retire=True)
        self.assertTrue(retirement_ok(destroy,now="2027-01-03T00:00:01.000000Z",fact_copy_ids=[f.COPY_A,f.COPY_B],prior_retire=True)); self.assertFalse(retirement_ok(destroy,now="2027-01-03T00:00:01.000000Z",fact_copy_ids=[f.COPY_A,f.COPY_B],prior_retire=False)); self.assertFalse(retirement_ok(destroy,now="2027-01-03T00:00:01.000000Z",fact_copy_ids=[f.COPY_B],prior_retire=True))

    def test_14_recovery_nonce_and_domains(self):
        claim,record=f.recovery_pair(); self.accept(claim,"owner_backup_recovery_nonce_ledger_entry"); self.accept(record,"owner_trusted_backup_recovery_record"); self.assertTrue(recovery_pair_ok(claim,record))
        wrong=copy.deepcopy(record); wrong["new_backup_fact_id"]=f.uid(1799); self.assertFalse(recovery_pair_ok(claim,wrong))
        wrong=copy.deepcopy(claim); wrong["nonce_fingerprint"]="0"*64; self.assertFalse(recovery_pair_ok(wrong,record))
        replay=copy.deepcopy(claim); replay["audit_entry_ref_token"]="r3audit:"+f.uid(1800); self.assertFalse(authorization_replay_ok(claim,canonical_v1_bytes(claim),replay,canonical_v1_bytes(replay))); self.assertFalse(recovery_pair_ok(claim,{**record,"recovery_authorization_nonce_sha256":"f"*64}))

    def test_15_protected_result_and_names(self):
        schema=load_bundle()["$defs"]; good={"schema_version":"pre_r1_key_upgrade_result.v1","contract_id":"adbflow-phase1-v2-hardened-r3","request_id":f.uid(1901),"action":"PRE_R1_UPGRADE","result_state":"NOT_RUN","reason_code":"INVALID_REQUEST","exit_code":40,"verified":None,"verified_scope":"NONE","write_dispatched":False,"observed_transition":False,"idempotent_replay":False,"recovery_required":False,"never_public":True}
        self.accept(good,"protected_result"); bad=copy.deepcopy(good); bad["exit_code"]=30; self.reject(bad,"protected_result")
        self.accept({"reason_code":"BACKUP_VERIFICATION_FAILED","exit_code":30,"result_state":"FAIL","verified":None},"protected_reason_exit")
        self.assertIn("authorization_evidence_record_byte_length",schema["pre_r1_key_upgrade_proof"]["properties"]); self.assertNotIn("authorization_evidence_byte_length",schema["pre_r1_key_upgrade_proof"]["properties"]); self.assertIn("artifact_pins",schema["protected_pre_r1_key_upgrade_journal"]["properties"]); self.assertIn("artifact_pins",schema["migration_backup_evidence"]["properties"]); self.assertNotIn("automatic_recovery",schema["owner_trusted_backup_manifest"]["properties"])

    def test_16_self_hash_and_time(self):
        self.assertTrue(canonical_self_hash_forbidden({"manifest_sha256":"external-pin"})); self.assertFalse(canonical_self_hash_forbidden({"self_sha256":"cycle"}))
        bad=f.wrapped_payload(); bad["logical_payload_sha256"]="A"*64; self.reject(bad,"owner_trusted_backup_wrapped_payload")
        bad=f.audit_backup()[0]; bad["appended_at"]="2026-12-30T09:00:00Z"; self.reject(bad,"owner_trusted_backup_custody_audit_entry")

    def test_17_legacy_6dea_machine_regression(self):
        raw=subprocess.check_output(["git","show","6dea75f225b86252130b02be914828727a85187a:src/adbflow/contract_v2.json"],cwd=ROOT); c=json.loads(raw)
        self.assertEqual(len(c["migration_backup_evidence_schema"]["required"]),32); self.assertEqual(len(c["legacy_migration_journal_schema"]["properties"]["phase"]["enum"]),13); self.assertEqual(len(c["legacy_migration_journal_schema"]["properties"]["rollback_step"]["enum"]),11); self.assertEqual(len(c["raw_output_pin_schema"]["properties"]["output_role"]["enum"]),24); self.assertIn("authorization_evidence_sha256",c["migration_backup_evidence_schema"]["required"])
        diff=json.loads((ROOT/"docs/phase1/r3-akey011/legacy-6dea-diff.json").read_text(encoding="utf-8")); self.assertEqual(len(diff["migration_backup_evidence"]["exact_fields"]),32); self.assertEqual(len(diff["migration_journal"]["phases_in_order"]),13); self.assertEqual(len(diff["migration_journal"]["rollback_steps_in_order"]),11); self.assertEqual(len(diff["migration_journal"]["six_closed_roles"]),6); self.assertEqual(len(diff["migration_journal"]["raw_output_roles_in_order"]),24); self.assertEqual(diff["frozen_baseline"]["contract_sha256"],sha256_hex(raw))

    def test_18_crosswalk_and_input_binding(self):
        cw=json.loads((ROOT/"docs/phase1/r3-akey011/crosswalk.json").read_text(encoding="utf-8")); self.assertEqual(len(cw["resolutions"]),45); self.assertEqual(len(cw["v03_gap_crosswalk"]),8); self.assertEqual(len(cw["gap09_obligations"]),5); self.assertEqual(len({row["id"] for row in cw["resolutions"]}),45)
        expected={"v04-main-draft.md":"67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5","qa-v04-feedback.json":"a9384bbe82566b3c719ac41737f3c79def69317d44fc1b559aa5522a142d29df","qa-v04-oracle.py":"9af0c6c520c166e577580d179f91fd2bf5a73ea15fb970de9ba1bf479594933e"}
        for name,digest in expected.items(): self.assertEqual(sha256_hex((ROOT/"docs/phase1/r3-akey011/inputs"/name).read_bytes()),digest)

if __name__ == "__main__": unittest.main()
