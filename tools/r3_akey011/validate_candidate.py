#!/usr/bin/env python3
"""Full v0.4.1 TEST_ONLY validation CLI (schema + semantics + vectors + traceability)."""
from __future__ import annotations
import argparse, base64, json, os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/"src"))
from adbflow.r3_akey011.canonical import ValidationFailure, parse_json
from adbflow.r3_akey011.oracle import oracle_record_ok
from adbflow.r3_akey011.schema import SchemaChecker, load_bundle
from adbflow.r3_akey011.validator import validate_canonical_raw

def run(cmd):
    env=dict(os.environ); env["PYTHONPATH"]=str(ROOT/"src")
    p=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,env=env)
    return {"command":" ".join(cmd),"rc":p.returncode,"stdout":p.stdout.strip(),"stderr":p.stderr.strip()}

def full_suite():
    checks=[run([sys.executable,"-m","unittest","tests.r3_akey011.test_contract_candidate","-q"]),
            run([sys.executable,"tools/r3_akey011/vector_runner.py","--report","tests/r3_akey011/vector-run-results-v0.4.1.json"]),
            run([sys.executable,"tools/r3_akey011/resolve_crosswalk.py"]),
            run([sys.executable,"tools/r3_akey011/test_legacy_6dea.py"])]
    errors=SchemaChecker(load_bundle()).check_bundle(); rc=0 if not errors and all(x["rc"]==0 for x in checks) else 1
    return {"scope":"TEST_ONLY_FULL_SCHEMA_SEMANTIC_VECTOR_SUITE","schema_check_errors":errors,"checks":checks,"rc":rc}

def materialize_context(path):
    raw=json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw,dict): raise ValidationFailure("VALIDATION_CONTEXT_INVALID","object required")
    def dec(key):
        if raw.get(key) is not None: raw[key]=base64.b64decode(raw[key],validate=True)
    for key in ("existing_state_use_raw","existing_consumption_raw","previous_journal_raw","existing_recovery_claim_raw"): dec(key)
    for key in ("custody_audit_raw_by_ref","subject_raw_by_ref"):
        if key in raw: raw[key]={k:base64.b64decode(v,validate=True) for k,v in raw[key].items()}
    if "previous_audit" in raw and raw["previous_audit"] is not None:
        rec,encoded=raw["previous_audit"]; raw["previous_audit"]=(rec,base64.b64decode(encoded,validate=True))
    if "previous_nonce_ledger" in raw and raw["previous_nonce_ledger"] is not None:
        rec,encoded=raw["previous_nonce_ledger"]; raw["previous_nonce_ledger"]=(rec,base64.b64decode(encoded,validate=True))
    if "nonce_ledger_chain" in raw: raw["nonce_ledger_chain"]=tuple((rec,base64.b64decode(encoded,validate=True)) for rec,encoded in raw["nonce_ledger_chain"])
    if "cross_ledger_fingerprints" in raw: raw["cross_ledger_fingerprints"]=frozenset(raw["cross_ledger_fingerprints"])
    return raw

def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument("--full-suite",action="store_true"); ap.add_argument("--schema-check",action="store_true")
    ap.add_argument("--record-file"); ap.add_argument("--record-type"); ap.add_argument("--context-file")
    args=ap.parse_args(argv); out={}
    try:
        if args.record_file:
            if not args.record_type or not args.context_file: raise ValidationFailure("VALIDATION_CONTEXT_REQUIRED","record validation requires --record-type and --context-file")
            context=materialize_context(args.context_file); raw=Path(args.record_file).read_bytes(); record=validate_canonical_raw(raw,args.record_type,context=context)
            if not oracle_record_ok(args.record_type,record,context):
                if args.record_type in {"owner_trusted_backup_registry","owner_backup_key_custody_evidence","owner_trusted_backup_wrapped_payload","owner_trusted_backup_logical_payload","protected_result","owner_trusted_backup_custody_audit_entry","artifact_pins","owner_authorization_nonce_ledger_entry","owner_pre_r1_authorization_decision","authorization_decision_use_record","trust_consumption_record","owner_trusted_backup_retirement_record","owner_backup_lineage_entry"}: raise ValidationFailure("ORACLE_VALIDATOR_DISAGREEMENT",args.record_type)
            out={"status":"PASS","scope":"TEST_ONLY_CANONICAL_SCHEMA_SEMANTIC_AND_ORACLE","record_type":args.record_type}; code=0
        elif args.full_suite or (not args.schema_check and not args.record_file):
            out=full_suite(); code=out["rc"]
        elif args.schema_check:
            errors=SchemaChecker(load_bundle()).check_bundle(); out={"status":"PASS" if not errors else "FAIL","errors":errors,"scope":"TEST_ONLY_SCHEMA_STRUCTURAL"}; code=0 if not errors else 30
        else: code=2
    except (ValidationFailure,OSError,KeyError,ValueError) as exc:
        out={"status":"FAIL","error":str(exc),"scope":"TEST_ONLY"}; code=30
    print(json.dumps(out,ensure_ascii=False)); return code
if __name__=="__main__": raise SystemExit(main())
