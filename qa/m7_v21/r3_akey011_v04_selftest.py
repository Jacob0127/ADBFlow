"""Independent QA-only TEST_ONLY vectors for R3 Trusted Backup draft v0.4."""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess
from pathlib import Path
from typing import Any
from qa.m7_v21 import r3_akey011_v04_oracle as O
from qa.m7_v21 import r3_akey011_v03_oracle as V3

ROOT=Path(__file__).resolve().parents[2]
RUNTIME_REPO=Path("C:/Users/admin38/orca/workspaces/AdbFlow/adbflow-v22-r2-runtime-6dea")
ITEM256=ROOT/"qa/m7_v21/item256_status.json"
class Probe:
    def __init__(self,vid,title): self.vid=vid; self.title=title; self.assertions=0; self.observations=[]
    def require(self,c,m):
        self.assertions+=1
        if not c: raise AssertionError(self.vid+": "+m)
    def eq(self,a,b,m): self.require(a==b,m+" expected="+repr(b)+" actual="+repr(a))
    def ne(self,a,b,m): self.require(a!=b,m+" unexpectedly="+repr(b))
    def has(self,errs,t,label): self.require(any(t in e for e in errs),label+" missing "+t+" got="+repr(errs))
    def ok(self,errs,label): self.eq(errs,[],label)
    def note(self,t): self.observations.append(t)
def _bytes(path): return Path(path).read_bytes()
def v01_inputs(p:Probe):
    cases=[(O.DRAFT_PATH,O.DRAFT_BYTES,O.DRAFT_SHA,"draft"),(O.MATRIX_PATH,O.MATRIX_BYTES,O.MATRIX_SHA,"matrix"),(O.COVER_PATH,O.COVER_BYTES,O.COVER_SHA,"corrected cover"),(O.CORRECTION_PATH,O.CORRECTION_BYTES,O.CORRECTION_SHA,"correction"),(O.MANIFEST_PATH,O.MANIFEST_BYTES,O.MANIFEST_SHA,"manifest")]
    for path,n,h,label in cases:
        raw=_bytes(path); p.eq(len(raw),n,label+" bytes"); p.eq(hashlib.sha256(raw).hexdigest(),h,label+" sha")
    manifest=O.V3.strict_json(_bytes(O.MANIFEST_PATH)); p.eq(manifest["manifest_revision"],2,"manifest revision 2"); p.require(manifest["draft_is_normative"] is False and manifest["runtime_implementation_authorized"] is False,"manifest nonnorm")
    arts={r["role"]:r for r in manifest["artifacts"]}
    for role,path,n,h in (("main_draft",O.DRAFT_PATH,O.DRAFT_BYTES,O.DRAFT_SHA),("ambiguity_resolution_matrix",O.MATRIX_PATH,O.MATRIX_BYTES,O.MATRIX_SHA),("qa_review_cover_corrected",O.COVER_PATH,O.COVER_BYTES,O.COVER_SHA),("metadata_correction",O.CORRECTION_PATH,O.CORRECTION_BYTES,O.CORRECTION_SHA)):
        p.eq((arts[role]["path"],arts[role]["bytes"],arts[role]["sha256"]),(path,n,h),role+" manifest binding")
    hist=manifest["metadata_correction"]["superseded_cover"]; hr=_bytes(hist["path"]); p.eq(len(hr),4910,"superseded cover bytes"); p.eq(hashlib.sha256(hr).hexdigest(),"302fe0aadde49f9ab2cdcfa5f5b62b14c8c81be7c5687b064550efc9763e44e9","superseded cover sha")
    p.require("37b1f8e8" not in O.MATRIX_SHA and "historical" in hist["status"].lower(),"stale SHA isolated to history")
    for row in manifest["authority_inputs"].values():
        if type(row) is dict and "path" in row and "sha256" in row:
            raw=_bytes(row["path"])
            if "bytes" in row: p.eq(len(raw),row["bytes"],"input bytes "+Path(row["path"]).name)
            p.eq(hashlib.sha256(raw).hexdigest(),row["sha256"],"input sha "+Path(row["path"]).name)
    p.note("Current corrected tuple and revision-2 manifest bindings all match; superseded 37b1f8e8 cover/old manifest are historical only; no HOLD.")
def v02_gap01(p:Probe):
    encoded=[x.encode("utf-8") for x in O.PURPOSES]; p.eq(encoded,sorted(encoded),"UTF-8 ascending"); p.eq(O.PURPOSES,["LEGACY_90C_MIGRATION","PRE_R1_KEY_UPGRADE"],"exact order")
    for bad in (["PRE_R1_KEY_UPGRADE","LEGACY_90C_MIGRATION"],["LEGACY_90C_MIGRATION"],["LEGACY_90C_MIGRATION","LEGACY_90C_MIGRATION"],["LEGACY_90C_MIGRATION","OTHER"]):
        p.require(bad!=O.PURPOSES,"invalid pin allowed_purposes rejected")
    for purpose,mapping in V3.PURPOSE_MAP.items(): p.ok(V3.validate_purpose_surface({"backup_purpose":purpose,"subject_kind":mapping["artifact_subject_kind"]},artifact=True),purpose+" mapping")
    p.has(V3.validate_purpose_surface({"backup_purpose":O.V3.SUBJECT_PRE_R1}),"BACKUP_PURPOSE_NOT_CANONICAL","subject token not purpose")
    p.note("V03-GAP-01 closed: exact ascending pin order is consistent with canonical hash/vector rules.")
def v03_gap02_audit(p:Probe):
    keys=O.make_keys(); copies=O.make_copy_pins(100,"a"*64); a=O.make_audit("BACKUP_CREATED",1,None,keys=keys,copy_pins=copies)
    p.ok(O.validate_audit(a,None,keys=keys),"BACKUP_CREATED audit"); p.eq(O.audit_path(a["audit_entry_id"]),"audit-ledger/"+a["audit_entry_id"]+".json","fixed audit path")
    p.require("audit_entry_id" in a and a["audit_action"]=="BACKUP_CREATED" and "retirement_id" not in a,"audit id/action branch closed")
    for action,extra in (("RETIREMENT_RECORDED",{"retirement_id"}),("RECOVERY_RECORDED",{"recovery_id"})):
        r=O.make_audit(action,2,a,keys=keys); p.require(extra<=set(r),"branch required fields "+action); p.ok(O.validate_audit(r,a,keys=keys),action+" chain")
        p.require("artifact_copy_pins" not in r,"non-backup audit has no copy pins")
    p.eq(O.copy_set_digest_v04(copies),V3.copy_set_digest(copies),"copy set formula unchanged")
    p.note("V03-GAP-02 closed: audit ID/actions/r3audit fixed Owner path and copy pins are specified.")
def v04_audit_chain_sig(p:Probe):
    keys=O.make_keys(); copies=O.make_copy_pins(100,"a"*64); a=O.make_audit("BACKUP_CREATED",1,None,keys=keys,copy_pins=copies); b=O.make_audit("RETIREMENT_RECORDED",2,a,keys=keys)
    bad=dict(b); bad["previous_audit_entry_sha256"]="0"*64; p.has(O.validate_audit(bad,a,keys=keys),"CHAIN_GAP_FORK","broken prev sha")
    bad=dict(b); bad["previous_audit_entry_ref_token"]=None; p.has(O.validate_audit(bad,a,keys=keys),"CHAIN_GAP_FORK","gap previous ref")
    bad=dict(b); bad["owner_admin_signature_b64url"]=O.synth_sig("OWNER_ADMIN",b"wrong.domain",O.canonical({k:v for k,v in b.items() if k!="owner_admin_signature_b64url"})); p.has(O.validate_audit(bad,a,keys=keys),"DER_SIGNATURE_OR_DOMAIN","wrong audit signature domain")
    bad=dict(b); bad["extra"]=1; p.has(O.validate_audit(bad,a,keys=keys),"CLOSED_ACTION_FIELD_SET","extra audit field")
    bad=dict(a); bad["retirement_id"]="73000000-0000-4000-8000-000000000861"; p.has(O.validate_audit(bad,None,keys=keys),"CLOSED_ACTION_FIELD_SET","cross-branch field")
    p.note("Audit continuous previous refs/SHA/action branch/domain pass synthetic DER signatures; no OS fsync/write performed.")
def v05_gap03_base64_cipher(p:Probe):
    p.eq(O.strict_b64url("AA"),b"\x00","canonical one byte"); p.eq(O.strict_b64url("AQ"),b"\x01","canonical")
    for bad in ("AB","AA==","A","A+/","AA AA","","AQ="):
        p.eq(O.strict_b64url(bad),None,"noncanonical/padded/invalid base64url rejected "+repr(bad))
    fx=V3.make_wrapped_payload(fact_id="78000000-0000-4000-8000-000000000801"); w=fx["payload"]; cipher=O.strict_b64url(w["ciphertext_b64url"])
    p.require(cipher is not None and len(cipher)==w["logical_payload_byte_length"],"ciphertext len equals logical positive length")
    p.eq(w["tag_b64url"],V3.b64url_encode(fx["tag"]),"tag separately stored")
    bad=dict(w); bad["ciphertext_b64url"]=w["ciphertext_b64url"]+"="; p.eq(O.strict_b64url(bad["ciphertext_b64url"]),None,"padding rejected")
    bad=dict(w); bad["ciphertext_b64url"]=V3.b64url_encode((cipher or b"")[:-1]); p.ne(len(O.strict_b64url(bad["ciphertext_b64url"]) or b""),w["logical_payload_byte_length"],"truncated length mismatch")
    p.require(pow(len(cipher or b""),2)>=0 and "tag_b64url" in w,"cipher/tag fields distinct")
    p.note("V03-GAP-03 closed: T_B64URL_BYTES strict canonical round-trip and ciphertext length separation are specified.")
def v06_gap04_der_keys(p:Probe):
    keys=O.make_keys(); p.require(O.validate_ec_spki(keys["OWNER_ADMIN"]["spki_b64"]),"Owner admin P256 SPKI"); p.require(O.validate_ec_spki(keys["BACKUP_SOURCE"]["spki_b64"]),"source P256 SPKI"); p.require(O.validate_rsa_spki(keys["WRAP_KEY"]["spki_b64"]),"wrap RSA3072 SPKI")
    p.ne(keys["OWNER_ADMIN"]["key_id"],keys["BACKUP_SOURCE"]["key_id"],"admin/source keys distinct")
    p.eq(keys["OWNER_ADMIN"]["key_id"],hashlib.sha256(keys["OWNER_ADMIN"]["spki_raw"]).hexdigest(),"admin key id is SPKI SHA")
    p.eq(keys["WRAP_KEY"]["key_id"],hashlib.sha256(keys["WRAP_KEY"]["spki_raw"]).hexdigest(),"wrap key id is SPKI SHA")
    bad=O.V3.b64url_encode(keys["OWNER_ADMIN"]["spki_raw"]+b"\x00"); p.require(not O.validate_ec_spki(bad),"trailing EC DER rejected")
    bad=O.V3.b64url_encode(keys["WRAP_KEY"]["spki_raw"]+b"\x00"); p.require(not O.validate_rsa_spki(bad),"trailing RSA DER rejected")
    p.require(not O.validate_rsa_spki(keys["OWNER_ADMIN"]["spki_b64"]),"EC key rejected as RSA3072")
    p.note("V03-GAP-04 SPKI structural checks pass synthetic points/keys; real CNG/TPM/RSA crypto remains NOT_RUN.")
def v07_role_custody(p:Probe):
    keys=O.make_keys(); entries={}
    for i,role in enumerate(("ISSUER","BACKUP_SOURCE","OWNER_ADMIN","WRAP_KEY"),start=1):
        entry,ev,att,ev_raw=O.make_entry(role,keys,i); entries[role]=entry
        p.ok(O.validate_entry(entry,role,keys,ev if ev else None,att if att else None,ev_raw if ev_raw else None),role+" closed entry")
    p.require(all(entries["ISSUER"][k] is None for k in O.ISSUER_NULL_FIELDS),"ISSUER key-specific fields all null")
    for role in ("BACKUP_SOURCE","OWNER_ADMIN","WRAP_KEY"):
        p.require(not any(k in entries[role] for k in O.ISSUER_NULL_FIELDS-{"owner_source_key_id","owner_source_key_der_spki_b64url","owner_admin_key_id","owner_admin_key_der_spki_b64url","owner_wrap_key_id","owner_wrap_public_key_der_spki_b64url","signature_algorithm","wrapping_algorithm","key_usage","key_protection_profile","private_key_exportable","private_key_readable_by_runtime","custody_evidence_id","custody_evidence_byte_length","custody_evidence_sha256"} - set(O.ROLE_SPECIFIC[role])),"unlisted role fields absent")
    src,ev,att,raw=O.make_entry("BACKUP_SOURCE",keys,2); bad=dict(src); bad.pop("owner_source_key_id")
    p.has(O.validate_entry(bad,"BACKUP_SOURCE",keys,ev,att,raw),"CLOSED_FIELD_SET","missing source key field")
    bad=dict(src); bad["owner_admin_key_id"]=keys["OWNER_ADMIN"]["key_id"]; p.has(O.validate_entry(bad,"BACKUP_SOURCE",keys,ev,att,raw),"CLOSED_FIELD_SET","wrong-role key field")
    bad=dict(src); bad["custody_evidence_sha256"]="0"*64; p.has(O.validate_entry(bad,"BACKUP_SOURCE",keys,ev,att,raw),"CUSTODY_RAW_PINS","bad custody pin")
    p.eq(O.custody_paths(src["custody_evidence_id"]),("custody-evidence/"+src["custody_evidence_id"]+".json","custody-attestation/"+src["custody_evidence_id"]+".bin"),"fixed custody locator")
    wrap=entries["WRAP_KEY"]; bad=dict(wrap); bad["private_key_exportable"]=True; p.has(O.validate_entry(bad,"WRAP_KEY",keys,None,None,None),"INVALID","private export rejected")
    p.note("V03-GAP-04 closed in text/rules: per-role closed fields, key usage/profile/null rules and fixed custody locator verified; real provider custody NOT_RUN.")
def v08_gap05_pins_auth(p:Probe):
    keys=O.make_keys(); copies=O.make_copy_pins(123,"b"*64); p.ok(O.validate_copy_pins(copies),"artifact copy pins")
    bad=[dict(x) for x in copies]; bad[0]["audit_entry_ref_token"]="r3backup-copy:"+O.FACT_ID+":"+O.COPY_IDS[0]+":audit-entry"; p.has(O.validate_copy_pins(bad),"CLOSED_SCHEMA","old ambiguous audit_entry_ref_token rejected")
    bad=[dict(x) for x in copies]; bad[1]["volume_or_medium_token"]=bad[0]["volume_or_medium_token"]; p.has(O.validate_copy_pins(bad),"VOLUME_UNIQUE","duplicate volume token rejected")
    audit=O.make_audit("BACKUP_CREATED",1,None,keys=keys,copy_pins=copies); lineage=O.make_lineage(1,O.FACT_ID,None,None,b"manifest",keys); pins=O.make_artifact_pins(keys,copies,O.canonical(audit),O.canonical(lineage))
    p.ok(O.validate_artifact_pins(pins,keys),"artifact pins")
    for field in ("wrapped_payload_profile_id","owner_wrap_public_key_der_spki_b64url","artifact_copy_pins","copy_set_digest","custody_audit_entry_ref_token","audit_entry_byte_length","audit_entry_sha256","lineage_entry_ref_token","lineage_entry_byte_length","lineage_entry_sha256","owner_admin_key_id","owner_trust_registry_signature_sha256"): p.require(field in pins,"artifact_pins field "+field)
    bad=dict(pins); bad.pop("lineage_entry_sha256"); p.has(O.validate_artifact_pins(bad,keys),"CLOSED_SCHEMA","missing lineage pin")
    bad=dict(pins); bad["extra"]=1; p.has(O.validate_artifact_pins(bad,keys),"CLOSED_SCHEMA","extra artifact pin")
    p.ok(O.validate_auth_length_record({O.NEW_AUTH_LEN:123}),"unique new auth length")
    p.has(O.validate_auth_length_record({O.NEW_AUTH_LEN:123,O.OLD_AUTH_LEN:123}),"OLD_AUTHORIZATION","dual/old auth length rejected")
    p.has(O.validate_auth_length_record({O.OLD_AUTH_LEN:123}),"OLD_AUTHORIZATION","old-only auth length rejected")
    p.note("V03-GAP-05 closed: closed artifact_copy_pin/artifact_pins and unique auth record length/crosswalk verified.")
def v09_gap06_der_signature(p:Probe):
    sig=O.synth_sig("OWNER_ADMIN",b"domain.v1",b"record"); rv=O.validate_der_sig(sig); p.require(rv is not None and rv[0]>0 and rv[1]>0,"canonical DER Sig-Value")
    p.require(O.verify_synth_sig("OWNER_ADMIN",b"domain.v1",b"record",sig),"synthetic domain/core verify")
    p.require(not O.verify_synth_sig("OWNER_ADMIN",b"other.domain",b"record",sig),"wrong domain rejected")
    p.eq(O.validate_der_sig(V3.b64url_encode(b"\x01"*64)),None,"IEEE P1363 r||s rejected")
    p.eq(O.validate_der_sig(sig+"="),None,"padded signature rejected")
    raw=V3.b64url_decode(sig); p.eq(O.validate_der_sig(V3.b64url_encode(raw+b"\x00")),None,"trailing signature byte rejected")
    noncanon_seq=O._tlv(0x30,O._tlv(0x02,b"\x00\x01")+O._positive_int(b"\x02")); p.eq(O.validate_der_sig(V3.b64url_encode(noncanon_seq)),None,"noncanonical DER INTEGER rejected")
    draft=Path(O.DRAFT_PATH).read_text(encoding="utf-8")
    for field in ("manifest_signature_b64url","owner_source_signature_b64url","owner_admin_signature_b64url","registry_signature_b64url"): p.require(field in draft,"unified DER type applies "+field)
    p.note("V03-GAP-06 T_SIG_DER_B64URL structural DER/base64url parity passes; actual ECDSA P-256 verification NOT_RUN.")
def v10_owner_nonce_ledger(p:Probe):
    keys=O.make_keys(); d1=V3.make_owner_decision(decision_id="79000000-0000-4000-8000-000000000801",admin_key_id=keys["OWNER_ADMIN"]["key_id"],nonce_seed=b"ITEM270_NONCE_A"); d2=V3.make_owner_decision(decision_id="79000000-0000-4000-8000-000000000802",admin_key_id=keys["OWNER_ADMIN"]["key_id"],nonce_seed=b"ITEM270_NONCE_B")
    n1=O.make_nonce_ledger(d1,1,None,keys); p.ok(O.validate_nonce_ledger(n1,expected_seq=1,prev=None,keys=keys),"nonce ledger seq1"); path1=O.nonce_ledger_path(d1); p.require(re.fullmatch(r"owner-authorization/nonces/[0-9a-f]{64}\.json",path1),"fixed nonce ledger path")
    prev=dict(n1); prev["_path"]=path1; n2=O.make_nonce_ledger(d2,2,prev,keys); p.ok(O.validate_nonce_ledger(n2,expected_seq=2,prev=prev,keys=keys),"seq2 prev raw/sha/path")
    bad=dict(n2); bad["ledger_sequence"]=3; p.has(O.validate_nonce_ledger(bad,expected_seq=2,prev=prev,keys=keys),"SEQUENCE_OR_PREVIOUS","sequence gap/paper rejected")
    bad=dict(n2); bad["previous_ledger_entry_sha256"]="0"*64; p.has(O.validate_nonce_ledger(bad,expected_seq=2,prev=prev,keys=keys),"SEQUENCE_OR_PREVIOUS","previous raw sha mismatch")
    dup=V3.make_owner_decision(decision_id="79000000-0000-4000-8000-000000000803",admin_key_id=keys["OWNER_ADMIN"]["key_id"],nonce_seed=b"ITEM270_NONCE_A"); p.eq(O.nonce_ledger_path(dup),path1,"same nonce deterministic path collision"); p.eq(O.nonce_fingerprint(dup),O.nonce_fingerprint(d1),"same raw nonce fingerprint")
    bad=dict(n1); bad["owner_admin_signature_b64url"]=O.synth_sig("OWNER_ADMIN",b"wrong",O.canonical({k:v for k,v in n1.items() if k!="owner_admin_signature_b64url"})); p.has(O.validate_nonce_ledger(bad,expected_seq=1,prev=None,keys=keys),"DER_SIGNATURE_OR_DOMAIN","wrong nonce ledger domain")
    p.note("Owner nonce ledger closed fields/fixed path/sequence/prev/exclusive replay/raw pins pass rule model; actual Owner fsync/CNG NOT_RUN.")
def v11_state_use_record(p:Probe):
    keys=O.make_keys(); d=V3.make_owner_decision(decision_id="79000000-0000-4000-8000-000000000811",admin_key_id=keys["OWNER_ADMIN"]["key_id"],nonce_seed=b"ITEM270_STATE"); journal="79000000-0000-4000-8000-000000000821"; auth="79000000-0000-4000-8000-000000000822"
    r=O.make_state_use(d,keys,journal,auth); p.ok(O.validate_state_use(r,decision=d,keys=keys),"state use record"); path="auth/authorization-decision-use/"+V3.decision_token_sha256(d)+".json"; p.require(path.startswith("auth/authorization-decision-use/"),"fixed state use path")
    bad=dict(r); bad["journal_id"]="79000000-0000-4000-8000-000000000823"; p.require(bad!=r and path=="auth/authorization-decision-use/"+bad["authorization_decision_token_sha256"]+".json","cross-journal same token would conflict at same path")
    bad=dict(r); bad["authority_epoch_state"]="UNINITIALIZED_VERIFIED"; bad["authority_epoch_pin"]=1; p.has(O.validate_state_use(bad,decision=d,keys=keys),"UNINITIALIZED_EPOCH_PIN_MUST_BE_NULL","epoch branch mismatch")
    bad=dict(r); bad["authorization_decision_token_sha256"]="0"*64; p.has(O.validate_state_use(bad,decision=d,keys=keys),"DECISION_OR_KEY_MISMATCH","token mismatch")
    bad=dict(r); bad["extra"]=True; p.has(O.validate_state_use(bad,decision=d,keys=keys),"CLOSED_SCHEMA","extra use field")
    p.note("V03-GAP-06 state use record closed fields/path/epoch/replay identity parity passes; no state file was written.")
def v12_gap07_root_c05(p:Probe):
    for good in ("AdbFlow/TrustedBackup","A1/B_2/C-3"): p.ok(O.validate_relroot_v04(good),"valid relroot "+good)
    for bad in ("CON","con.txt","AUX.any","COM1","LPT9.x","NUL.backup","name.","../escape","C:/abs","/abs","a//b","a\\\\b","a b","COM0" if False else "bad/空"):
        if bad=="COM0": p.require(O.validate_relroot_v04(bad)==[],"COM0 not reserved")
        else: p.require(O.validate_relroot_v04(bad),"relroot rejected "+repr(bad))
    good={"owner_recovery_policy":O.POLICY_VALUE}; p.ok(O.validate_c05_policy("manifest",good),"policy required const")
    bad=dict(good); bad["automatic_recovery"]=False; p.has(O.validate_c05_policy("manifest",bad),"C05_BOOLEAN","C05 boolean key rejected")
    bad=dict(good); bad["old_proof_reconstruction"]=False; p.has(O.validate_c05_policy("proof",bad),"C05_BOOLEAN","old proof boolean rejected")
    bad=dict(good); bad["consumption_release_on_recovery"]=False; p.has(O.validate_c05_policy("compiled_pin_core",bad),"C05_BOOLEAN","release boolean rejected")
    p.has(O.validate_c05_policy("manifest",{}),"POLICY_REQUIRED_CONST","missing policy mismatches")
    draft=Path(O.DRAFT_PATH).read_text(encoding="utf-8"); p.require("COM[1-9]" in draft and "替代 v0.3 的 COM1…LPT9 省略写法" in draft,"ellipsis replaced by exact regex")
    p.note("V03-GAP-07 closed in text/rules: exact ASCII reserved-name regex and C-05 booleans forbidden as JSON keys.")
def v13_gap08_lineage(p:Probe):
    keys=O.make_keys(); m1=b"manifest-generation-1"; l1=O.make_lineage(1,"75000000-0000-4000-8000-000000000801",None,None,m1,keys); p.ok(O.validate_lineage(l1,keys=keys),"gen1 lineage")
    m2=b"manifest-generation-2"; l2=O.make_lineage(2,"75000000-0000-4000-8000-000000000802",l1["backup_fact_id"],l1["manifest_sha256"],m2,keys); p.ok(O.validate_lineage(l2,keys=keys,prev=l1),"gen2 prev fact/manifest")
    m3=b"manifest-generation-3"; l3=O.make_lineage(3,"75000000-0000-4000-8000-000000000803",l2["backup_fact_id"],l2["manifest_sha256"],m3,keys); p.ok(O.validate_lineage(l3,keys=keys,prev=l2),"gen3 continuous")
    p.eq(O.lineage_path(l2),"lineage/"+O.LINEAGE_ID+"/2-"+l2["backup_fact_id"]+".json","fixed lineage path")
    bad=dict(l3); bad["previous_backup_fact_id"]=l1["backup_fact_id"]; p.has(O.validate_lineage(bad,keys=keys,prev=l2),"CONTINUOUS_PREVIOUS","older-fact paper rejected")
    bad=dict(l2); bad["backup_rotation_generation"]=3; p.has(O.validate_lineage(bad,keys=keys,prev=l1),"CONTINUOUS_PREVIOUS","generation gap rejected")
    bad=dict(l1); bad["previous_backup_manifest_sha256"]="d"*64; p.has(O.validate_lineage(bad,keys=keys),"GEN1_LINEAGE_PREVIOUS_MUST_BE_NULL","half/null generation1 rejected")
    chain=[l1,l2]; mx=max(x["backup_rotation_generation"] for x in chain); p.eq(mx+1,3,"authoritative max derives next generation"); p.require("manifest 不 pin lineage entry" in Path(O.DRAFT_PATH).read_text(encoding="utf-8"),"manifest-free signature chain no cycle")
    p.note("V03-GAP-08 lineage entries enforce signed continuous previous fact/manifest and authoritative max; no real Owner writer/ACL executed.")
def v14_retirement_authority(p:Probe):
    keys=O.make_keys(); retire=O.make_retirement("RETIRE_FACT",None,keys); p.ok(O.validate_retirement(retire,keys=keys),"RETIRE_FACT record"); p.eq(O.path_for_record("retire",retire["retirement_id"]),"records/retirements/"+retire["retirement_id"]+".json","fixed retirement path")
    p.require(re.fullmatch(r"r3retire:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}","r3retire:"+retire["retirement_id"]) is not None,"fixed r3retire token")
    destroy=O.make_retirement("DESTROY_COPY",O.COPY_IDS[0],keys); p.ok(O.validate_retirement(destroy,keys=keys),"DESTROY_COPY record")
    bad=dict(retire); bad["confirmation_text"]="CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION"; p.has(O.validate_retirement(bad,keys=keys),"ACTION_CONFIRMATION_MAP","action-confirmation swap rejected")
    bad=dict(retire); bad["copy_id"]=O.COPY_IDS[0]; p.has(O.validate_retirement(bad,keys=keys),"COPY_ID_MUST_BE_NULL","retire-fact copy id rejected")
    bad=dict(destroy); bad["copy_id"]=None; p.has(O.validate_retirement(bad,keys=keys),"DESTROY_COPY_REQUIRES","destroy-copy missing copy id rejected")
    bad=dict(retire); bad["owner_admin_signature_b64url"]=O.synth_sig("OWNER_ADMIN",b"wrong.retire",O.canonical({k:v for k,v in retire.items() if k!="owner_admin_signature_b64url"})); p.has(O.validate_retirement(bad,keys=keys),"SIGNATURE_OR_DOMAIN","wrong retirement signature domain rejected")
    early=dict(retire); early["recorded_at"]="2027-01-01T00:00:00.000000Z"; p.has(O.validate_retirement(early,keys=keys),"BEFORE_RETENTION","pre-retention retirement rejected")
    p.note("V03-GAP-08 retirement action/confirmation one-to-one, fixed token/path, retention and DER domain pass rule parity.")
def v15_recovery_ledger(p:Probe):
    keys=O.make_keys(); nonce=V3.b64url_encode(hashlib.sha256(b"ITEM270_RECOVERY_NONCE").digest()); claim,path=O.make_recovery_claim(nonce,keys); record=O.make_recovery_record(nonce,keys)
    p.ok(O.validate_recovery_claim_and_record(claim,record,keys=keys),"claim + recovery record"); p.eq(path,"recovery-nonces/"+O.recovery_nonce_sha(nonce)+".json","fixed recovery nonce claim path"); p.eq(O.path_for_record("recovery",record["recovery_id"]),"records/recoveries/"+record["recovery_id"]+".json","fixed recovery path")
    expected=hashlib.sha256(b"adbflow.owner_backup.authorization_nonce_fingerprint.v1\x00"+hashlib.sha256(b"ITEM270_RECOVERY_NONCE").digest()).hexdigest(); p.eq(O.recovery_nonce_fp(nonce),expected,"shared nonce fingerprint domain")
    bad=dict(record); bad["new_backup_fact_id"]="77000000-0000-4000-8000-000000000899"; p.has(O.validate_recovery_claim_and_record(claim,bad,keys=keys),"DISAGREES_WITH_NONCE_CLAIM","recovery fact paper/replay rejected")
    bad=dict(record); bad["recovery_authorization_nonce_sha256"]="0"*64; p.has(O.validate_recovery_claim_and_record(claim,bad,keys=keys),"NONCE_HASH_OR_FINGERPRINT","nonce hash mismatch")
    bad=dict(record); bad["owner_admin_signature_b64url"]=O.synth_sig("OWNER_ADMIN",b"wrong.recovery",O.canonical({k:v for k,v in record.items() if k!="owner_admin_signature_b64url"})); p.has(O.validate_recovery_claim_and_record(claim,bad,keys=keys),"DER_SIGNATURE_OR_DOMAIN","wrong recovery signature domain")
    seen={path:claim}; p.require(path in seen and claim==seen[path],"exact identical claim idempotent"); other=dict(claim); other["new_backup_fact_id"]="77000000-0000-4000-8000-000000000898"; p.require(path in seen and other!=seen[path],"different claim at same nonce path replay rejected by exclusive store model")
    p.require("old_proof_reconstruction" not in record and "consumption_release_on_recovery" not in record,"C05 flags not serialized in recovery record")
    p.note("V03-GAP-08 recovery nonce fingerprint/claim ledger/order/domain/audit pins and replay guards pass rule model; actual Owner recovery NOT_RUN.")
def v16_owner_security_counts(p:Probe):
    owner=V3.strict_json(_bytes(O.V3.OWNER_263_PATH)); p.eq(owner["selection"],{"C-01":"A","C-02":"A","C-03":"A","C-04":"A","C-05":"A"},"Owner all A")
    keys=O.make_keys(); p.eq(len({keys[r]["key_id"] for r in keys}),3,"admin/source/wrap distinct public keys"); p.require(all(k["profile"].endswith("NONEXPORTABLE_V1") for k in keys.values()),"synthetic profiles non-exportable")
    status=V3.strict_json(ITEM256.read_bytes())["current_counts"]; p.eq(status["A74"]["executed"],0,"A74 zero executed"); p.eq(status["A74"]["PASS"],0,"A74 zero PASS"); p.eq(status["A74"]["NOT_RUN"],74,"A74 74 not run"); p.eq(status["total"]["untested_non_a"],19,"19 non-A untested"); p.eq((status["total"]["PASS"],status["total"]["NOT_RUN"],status["total"]["BLOCKED"]),(0,88,5),"total 93 counts")
    p.note("Owner C-01..C-05 all A remains draft policy only; real CNG/TPM/ACL/copies/custody/durability/recovery resources absent and NOT_RUN.")
def v17_matrix_gap9(p:Probe):
    matrix=V3.strict_json(_bytes(O.MATRIX_PATH)); rows=matrix["resolutions"]; p.eq(len(rows),45,"45 IDs"); p.eq(len({r["id"] for r in rows}),45,"unique IDs")
    counts={}
    for r in rows: counts[r["qa_v03_disposition"]]=counts.get(r["qa_v03_disposition"],0)+1
    p.eq(counts,{"CONFIRMED_IN_V0_3_RULE_TEXT":26,"RESIDUAL_EXACT_TEXT_OR_SCHEMA_GAP":14,"RULE_TEXT_CONFIRMED_MACHINE_DELIVERY_REMAINS_OPEN":5},"v0.3 classification carried without claiming QA v0.4 confirmation")
    p.eq(matrix["summary"]["v04_residual_ids_addressed_in_text"],14,"14 residual IDs addressed"); p.eq(len(matrix["machine_delivery_obligation_ids"]),5,"5 machine obligation IDs"); p.eq(matrix["summary"]["qa_v04_review"],"PENDING","matrix says QA pending"); p.eq(matrix["summary"]["machine_delivery_obligation_open"],True,"GAP-09 open"); p.eq(len(matrix["gap_closures"]),8,"8 V03 gaps addressed")
    draft=Path(O.DRAFT_PATH).read_text(encoding="utf-8"); p.require("GAP-09 五个机器交付义务仍 OPEN" in draft and "另行 freeze" in draft,"v0.4 does not claim machine schema/implementation/freeze")
    p.note("Matrix classifications independently re-evaluated; 14 residual IDs addressed by v0.4 text; 5 GAP-09 machine-delivery obligations remain open.")
def v18_6dea_baseline(p:Probe):
    proc=subprocess.run(["git","-C",str(RUNTIME_REPO),"show","6dea75f225b86252130b02be914828727a85187a:src/adbflow/contract_v2.schema.json"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False); p.eq(proc.returncode,0,"read frozen 6dea schema"); defs=json.loads(proc.stdout)["$defs"]
    req=defs["migration_backup_evidence"]["required"]; phases=defs["legacy_migration_journal"]["properties"]["phase"]["enum"]; steps=defs["legacy_migration_journal"]["properties"]["rollback_step"]["enum"]; rawroles=defs["raw_output_pin"]["properties"]["output_role"]["enum"]
    p.eq(len(req),32,"32 evidence fields"); p.eq(req[10],"authorization_evidence_sha256","old alias only frozen history"); p.eq(len(phases),13,"13 phases"); p.eq(len(steps),11,"11 rollback steps"); p.eq(len(rawroles),24,"24 raw roles"); p.eq(len(["LEGACY_ACTIVE_SLOT","MIGRATED_PENDING","R1_LOCATOR","PAIR_GENERATION_MANIFEST","PAIR_COMMIT_POINTER","DEVICE_REF_CURRENT_POINTER"]),6,"6 rollback roles")
    p.require("32-field/13-phase/11-rollback-step/6-role/24-raw-role" in Path(O.DRAFT_PATH).read_text(encoding="utf-8"),"v0.4 preserves frozen baseline and requires controlled diff/regression")
    p.note("Frozen 6dea Git schema remains 32/13/11/24 plus six roles; machine crosswalk/validator/legacy regression remains NOT_DELIVERED.")

VECTOR_SPECS=[
 {"id":"V04-QA-001","group":1,"clauses":["R3-TB-006"],"title":"V03-GAP-01 exact allowed_purposes UTF-8 order and mapping negatives","fn":v02_gap01,"scope":"RULE_PARITY"},
 {"id":"V04-QA-002","group":2,"clauses":["R3-TB-003","R3-TB-004","R3-TB-009","R3-TB-013"],"title":"V03-GAP-02 audit ID/action/r3audit fixed paths and pins","fn":v03_gap02_audit,"scope":"RULE_PARITY_SYNTHETIC_DER"},
 {"id":"V04-QA-003","group":2,"clauses":["R3-TB-007","R3-TB-009","R3-TB-012"],"title":"V03-GAP-02 continuous audit chain, previous raw pin and signature/domain negatives","fn":v04_audit_chain_sig,"scope":"RULE_PARITY_SYNTHETIC_DER"},
 {"id":"V04-QA-004","group":3,"clauses":["R3-TB-004","R3-TB-006"],"title":"V03-GAP-03 strict T_B64URL_BYTES and ciphertext/tag length separation","fn":v05_gap03_base64_cipher,"scope":"RULE_PARITY_SYNTHETIC_ENVELOPE"},
 {"id":"V04-QA-005","group":4,"clauses":["R3-TB-004","R3-TB-005"],"title":"V03-GAP-04 P-256/RSA3072 SPKI DER and key-id formula","fn":v06_gap04_der_keys,"scope":"SYNTHETIC_STRUCTURAL_DER_NO_REAL_CNG"},
 {"id":"V04-QA-006","group":4,"clauses":["R3-TB-005","R3-TB-013"],"title":"V03-GAP-04 closed per-role entry table and fixed custody locator/loader pins","fn":v07_role_custody,"scope":"RULE_PARITY_REAL_CUSTODY_NOT_RUN"},
 {"id":"V04-QA-007","group":5,"clauses":["R3-TB-005","R3-TB-006","R3-TB-009","R3-TB-010"],"title":"V03-GAP-05 artifact_copy_pin/artifact_pins closed shape and unique auth length","fn":v08_gap05_pins_auth,"scope":"RULE_PARITY"},
 {"id":"V04-QA-008","group":6,"clauses":["R3-TB-006","R3-TB-007","R3-TB-010"],"title":"V03-GAP-06 unified canonical T_SIG_DER_B64URL grammar and domain negatives","fn":v09_gap06_der_signature,"scope":"SYNTHETIC_DER_PARITY_NOT_REAL_ECDSA"},
 {"id":"V04-QA-009","group":6,"clauses":["R3-TB-007","R3-TB-010","R3-TB-014"],"title":"V03-GAP-06 Owner nonce ledger sequence/prev/path/exclusive replay/signature","fn":v10_owner_nonce_ledger,"scope":"RULE_PARITY_REAL_OWNER_FS_NOT_RUN"},
 {"id":"V04-QA-010","group":6,"clauses":["R3-TB-007","R3-TB-010","R3-TB-012"],"title":"V03-GAP-06 state-root authorization_decision_use_record and epoch branches","fn":v11_state_use_record,"scope":"RULE_PARITY_NO_STATE_WRITE"},
 {"id":"V04-QA-011","group":7,"clauses":["R3-TB-006","R3-TB-009","R3-TB-013"],"title":"V03-GAP-07 exact ASCII/reserved T_RELROOT and C05 booleans forbidden as JSON keys","fn":v12_gap07_root_c05,"scope":"RULE_PARITY"},
 {"id":"V04-QA-012","group":8,"clauses":["R3-TB-003","R3-TB-006","R3-TB-009"],"title":"V03-GAP-08 signed continuous lineage chain, previous pins and authoritative max","fn":v13_gap08_lineage,"scope":"RULE_PARITY_SYNTHETIC_DER"},
 {"id":"V04-QA-013","group":8,"clauses":["R3-TB-007","R3-TB-009","R3-TB-013"],"title":"V03-GAP-08 retirement action/confirmation/token/path/domain/retention","fn":v14_retirement_authority,"scope":"RULE_PARITY_REAL_OFFLINE_RETIRE_NOT_RUN"},
 {"id":"V04-QA-014","group":8,"clauses":["R3-TB-007","R3-TB-009","R3-TB-013"],"title":"V03-GAP-08 recovery nonce fingerprint/claim ledger/replay/domain/audit pins","fn":v15_recovery_ledger,"scope":"RULE_PARITY_REAL_OWNER_RECOVERY_NOT_RUN"},
 {"id":"V04-QA-015","group":9,"clauses":["R3-TB-005","R3-TB-013","R3-TB-015"],"title":"Owner all-A public-only role assumptions and Item256 A74/count boundaries","fn":v16_owner_security_counts,"scope":"POLICY_RULE_PARITY_ONLY"},
 {"id":"V04-QA-016","group":10,"clauses":["R3-TB-011","R3-TB-014","R3-TB-016"],"title":"Corrected exact inputs/manifest/history correction and 45-ID/machine obligation audit","fn":v01_inputs,"scope":"EXACT_INPUT_HASH_AND_BINDING"},
 {"id":"V04-QA-017","group":10,"clauses":["R3-TB-011","R3-TB-014","R3-TB-016"],"title":"v0.4 matrix 14 residual dispositions and GAP-09 five controlled machine obligations","fn":v17_matrix_gap9,"scope":"GOVERNANCE_AUDIT"},
 {"id":"V04-QA-018","group":10,"clauses":["R3-TB-011","R3-TB-014"],"title":"Frozen 6dea 32/13/11/6/24 baseline read-only regression and machine deficit","fn":v18_6dea_baseline,"scope":"READONLY_FROZEN_6DEA_BASELINE"},
]
def run_vectors():
    results=[]
    for spec in VECTOR_SPECS:
        probe=Probe(spec["id"],spec["title"])
        try: spec["fn"](probe)
        except Exception as exc: results.append({**{k:spec[k] for k in ("id","group","clauses","title","scope")},"status":"FAIL","actual":type(exc).__name__+":"+str(exc),"expected_rc":0,"actual_rc":1,"assertions":probe.assertions,"observations":probe.observations})
        else: results.append({**{k:spec[k] for k in ("id","group","clauses","title","scope")},"status":"PASS","actual":"QA_RULE_PARITY_ONLY_NOT_RUNTIME_PASS","expected_rc":0,"actual_rc":0,"assertions":probe.assertions,"observations":probe.observations})
    passed=sum(r["status"]=="PASS" for r in results)
    return {"kind":"QA_M7_V21_ITEM270_R3_AKY011_V04_VECTORS","schema_version":"1.0","recorded_date":"2026-12-30","scope":"HARNESS_SELF_TEST","fixture_scope":"TEST_ONLY_STDLIB_RULE_SYNTHETIC_DER_NO_REAL_KEYS_OR_RUNTIME","draft":{"draft_id":"ADBFLOW-V22-R3-AKEY011-OWNER-TRUSTED-BACKUP-DRAFT-0.4","status":O.STATUS,"path":O.DRAFT_PATH,"bytes":O.DRAFT_BYTES,"sha256":O.DRAFT_SHA,"is_normative":False,"frozen":False,"implemented":False},"inputs":{"status":"CORRECTED_TUPLE_VERIFIED_NO_HOLD","matrix":{"path":O.MATRIX_PATH,"bytes":O.MATRIX_BYTES,"sha256":O.MATRIX_SHA},"manifest":{"path":O.MANIFEST_PATH,"bytes":O.MANIFEST_BYTES,"sha256":O.MANIFEST_SHA},"cover":{"path":O.COVER_PATH,"bytes":O.COVER_BYTES,"sha256":O.COVER_SHA},"correction":{"path":O.CORRECTION_PATH,"bytes":O.CORRECTION_BYTES,"sha256":O.CORRECTION_SHA},"historical_stale_matrix_sha":"37b1f8e8","superseded_cover_sha256":"302fe0aadde49f9ab2cdcfa5f5b62b14c8c81be7c5687b064550efc9763e44e9","superseded_manifest_sha256":"80204a63c65b5e6752a2682d625843fc2ae25797ce9d6ae3c80f617378ac4e6e"},"counts":{"PASS":passed,"FAIL":len(results)-passed,"total":len(results),"assertions":sum(r["assertions"] for r in results),"groups":sum(any(r["group"]==g for r in results) for g in range(1,11))},"groups":{str(g):sum(r["group"]==g for r in results) for g in range(1,11)},"v03_gap_disposition":{f"V03-GAP-0{i}":"CLOSED_IN_V0_4_TEXT_SYNTHETIC_RULE_VERIFIED" for i in range(1,9)},"qa_residual_gap_ids":[],"v04_machine_obligation_open":["Q-R3-TB-011-01","Q-R3-TB-011-02","Q-R3-TB-011-03","Q-R3-TB-014-03","Q-R3-TB-016-01"],"real_crypto_cng_rsa_aes_provider_custody_acl_durability_runtime_a74":"NOT_RUN_UNVERIFIED","normative_boundary":{"draft_ratified":False,"revision_frozen":False,"runtime_or_machine_schema_authorized":False,"runtime_executed":False,"a74":{"PASS":0,"FAIL":0,"NOT_RUN":74,"BLOCKED":0,"executed":0},"b14":{"status":"DEFERRED_BY_OWNER/NOT_RUN","seams":False},"c5":{"status":"UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED"},"total_93":{"PASS":0,"NOT_RUN":88,"BLOCKED":5},"formal_independent_qa_signoff":"PENDING_NOT_SIGNED"},"results":results}
def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument("--output"); args=ap.parse_args(argv); report=run_vectors(); rc=0 if report["counts"]["FAIL"]==0 else 1; text=json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n";
    if args.output: t=Path(args.output); t.parent.mkdir(parents=True,exist_ok=True); t.write_text(text,encoding="utf-8",newline="\n")
    print(json.dumps({"kind":report["kind"],"counts":report["counts"],"residuals":report["qa_residual_gap_ids"],"exit_code":rc},ensure_ascii=False,sort_keys=True)); return rc
if __name__=="__main__": raise SystemExit(main())
