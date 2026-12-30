#!/usr/bin/env python3
"""Full v0.4.5 TEST_ONLY validation CLI (schema + semantics + vectors + traceability)."""
from __future__ import annotations
import argparse, base64, json, os, subprocess, sys, tempfile
from pathlib import Path
from types import MappingProxyType
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/"src"))
from adbflow.r3_akey011.canonical import ValidationFailure, canonical_v1_bytes, parse_json
from adbflow.r3_akey011.oracle import oracle_record_ok
from adbflow.r3_akey011.schema import SchemaChecker, load_bundle
from adbflow.r3_akey011.validator import SUPPORTED_RECORD_TYPES, validate_canonical_raw

def run(cmd):
    env=dict(os.environ); env["PYTHONPATH"]=str(ROOT/"src")
    p=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,env=env)
    return {"command":" ".join(cmd),"rc":p.returncode,"stdout":p.stdout.strip(),"stderr":p.stderr.strip()}

MATRIX_FIXTURES = {
    "owner_trusted_backup_registry": "registry",
    "owner_trusted_backup_manifest": "manifest",
    "owner_trusted_backup_logical_payload": "logical_pre",
    "owner_trusted_backup_wrapped_payload": "wrapped",
    "owner_trusted_backup_creation_receipt": "receipt",
    "artifact_copy_pin": "copy_pin",
    "artifact_pins": "artifact_pins",
    "durability_observation": "durability",
    "owner_backup_key_custody_evidence": "custody",
    "owner_trusted_backup_compiled_pin": "compiled_pin",
    "owner_backup_build_input_manifest": "build_input",
    "owner_trusted_backup_custody_audit_entry": "audit_1",
    "owner_pre_r1_authorization_decision": "decision",
    "owner_authorization_nonce_ledger_entry": "nonce_1",
    "authorization_decision_use_record": "state_use",
    "local_operator_authorization_evidence": "local_auth",
    "pre_r1_key_upgrade_proof": "proof",
    "trust_consumption_record": "consumption_proof",
    "protected_pre_r1_key_upgrade_journal": "journal_r5",
    "migration_backup_evidence": "migration",
    "owner_backup_lineage_entry": "lineage_1",
    "owner_trusted_backup_retirement_record": "retire",
    "owner_trusted_backup_recovery_record": "recovery_record",
    "owner_backup_recovery_nonce_ledger_entry": "recovery_claim",
    "protected_result": "result",
}

def encode_context_value(value):
    if isinstance(value, bytes):
        return {"__adbflow_bytes_b64__": base64.b64encode(value).decode("ascii")}
    if isinstance(value, tuple):
        return [encode_context_value(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return [encode_context_value(item) for item in sorted(value)]
    if isinstance(value, MappingProxyType):
        value = dict(value)
    if isinstance(value, dict):
        return {str(key): encode_context_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [encode_context_value(item) for item in value]
    return value

def encode_context(context):
    return encode_context_value(context)

def matrix_cli_check():
    sys.path.insert(0, str(ROOT / "tools/r3_akey011"))
    import vector_runner_v045
    checks = []
    with tempfile.TemporaryDirectory(prefix="adbflow-r3044-matrix-") as directory:
        base = Path(directory)
        for kind in SUPPORTED_RECORD_TYPES:
            record, actual_kind, context = vector_runner_v045.fixture(MATRIX_FIXTURES[kind])
            if actual_kind != kind:
                raise AssertionError((kind, actual_kind))
            record_path = base / (kind + ".record.json")
            context_path = base / (kind + ".context.json")
            record_path.write_bytes(canonical_v1_bytes(record))
            context_path.write_text(json.dumps(encode_context(context), sort_keys=True), encoding="utf-8")
            result = run([sys.executable, "tools/r3_akey011/validate_candidate.py", "--record-file", str(record_path),
                          "--record-type", kind, "--context-file", str(context_path)])
            try:
                payload = json.loads(result["stdout"])
            except Exception:
                payload = {}
            result.update({"record_type": kind, "status": payload.get("status"), "scope": payload.get("scope")})
            checks.append(result)
    return {"scope": "TEST_ONLY_CLI_VALIDATOR_ORACLE_MATRIX", "record_types": len(checks),
            "passed": sum(row["rc"] == 0 and row["status"] == "PASS" for row in checks), "checks": checks,
            "rc": 0 if len(checks) == len(SUPPORTED_RECORD_TYPES) and all(row["rc"] == 0 and row["status"] == "PASS" for row in checks) else 1}

def full_suite():
    runner = run([sys.executable,"tools/r3_akey011/vector_runner_v045.py","--report","tests/r3_akey011/vector-run-results-v0.4.5.json"])
    checks=[run([sys.executable,"-m","unittest","discover","-s","tests","-p","test_*.py","-q"]), runner,
            run([sys.executable,"tools/r3_akey011/check_coverage_v045.py"]),
            run([sys.executable,"tools/r3_akey011/resolve_crosswalk_v045.py"]),
            run([sys.executable,"tools/r3_akey011/test_legacy_6dea.py"])]
    matrix = matrix_cli_check(); checks.append({"command":"py tools/r3_akey011/validate_candidate.py --matrix-check", "rc":matrix["rc"],
                                                "stdout":json.dumps({k:matrix[k] for k in ("scope","record_types","passed","rc")}),"stderr":""})
    checks.append(run([sys.executable,"tools/r3_akey011/check_closed_gate_v045.py"]))
    checks.append(run([sys.executable,"tools/r3_akey011/check_manifest_accounting_v045.py"]))
    checks.append(run([sys.executable,"tools/r3_akey011/check_noncanonical_audit_cli_v045.py"]))
    checks.append(run([sys.executable,"tools/r3_akey011/check_workspace_hygiene_v045.py"]))
    checks.append(run([sys.executable,"tools/r3_akey011/check_clean_checkout_v045.py","--commit","HEAD"]))
    errors=SchemaChecker(load_bundle()).check_bundle()
    bundle=load_bundle()
    if len(bundle.get("$defs",{})) != 57 or len(bundle.get("oneOf",[])) != 25:
        errors.append("schema bundle definition/record-type count changed")
    vector_result=json.loads((ROOT/"tests/r3_akey011/vector-run-results-v0.4.5.json").read_text(encoding="utf-8")) if runner["rc"]==0 else {}
    coverage=json.loads(checks[2]["stdout"]) if checks[2]["rc"]==0 else {}
    crosswalk=json.loads(checks[3]["stdout"]) if checks[3]["rc"]==0 else {}
    closed=json.loads(checks[6]["stdout"]) if checks[6]["rc"]==0 else {}
    hygiene=json.loads(checks[9]["stdout"]) if checks[9]["rc"]==0 else {}
    clean=json.loads(checks[10]["stdout"]) if checks[10]["rc"]==0 else {}
    rc=0 if not errors and all(x["rc"]==0 for x in checks) and matrix["rc"]==0 else 1
    return {"scope":"TEST_ONLY_FULL_SCHEMA_SEMANTIC_VECTOR_MATRIX_COVERAGE_SUITE","schema_check_errors":errors,
            "schema_definitions":len(bundle.get("$defs",{})),"schema_record_types":len(bundle.get("oneOf",[])),
            "checks":checks,"matrix_cli":{"record_types":matrix["record_types"],"passed":matrix["passed"],"rc":matrix["rc"]},
            "counts":{"vectors":vector_result.get("total",0),"vectors_passed":vector_result.get("passed",0),
                      "assertions":vector_result.get("assertions",0),"matrix_types":coverage.get("matrix_complete",0),
                      "crosswalk_dangling":crosswalk.get("dangling"),"family_count_keys":len(coverage.get("mandatory_families",{})),
                      "audit_raw_consumer_types":coverage.get("audit_raw_canonicality",{}).get("consumer_count",0),
                      "generic_closed_matrix_types":closed.get("record_types",0),"generic_closed_cases":closed.get("total_cases",0),
                      "schema_pointers_checked":crosswalk.get("schema_pointers_checked",0),
                      "silent_unreferenced_vectors":crosswalk.get("silent_unreferenced"),
                      "diff_check_rc":hygiene.get("diff_check_base_tip",{}).get("rc"),
                      "clean_checkout_paths":clean.get("tracked_paths_checked",0),"clean_checkout_mismatches":clean.get("mismatches")},
            "rc":rc}

def materialize_context(path):
    raw=json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw,dict): raise ValidationFailure("VALIDATION_CONTEXT_INVALID","object required")
    def decode(value):
        if isinstance(value,dict):
            if set(value)=={"__adbflow_bytes_b64__"}:
                return base64.b64decode(value["__adbflow_bytes_b64__"],validate=True)
            return {key:decode(item) for key,item in value.items()}
        if isinstance(value,list): return [decode(item) for item in value]
        return value
    raw = decode(raw)
    for key in ("previous_audit", "previous_nonce_ledger", "previous_lineage_entry", "owner_decision",
                "authorization_evidence", "journal", "owner_trust_registry", "recovery_record", "recovery_claim"):
        if raw.get(key) is not None and isinstance(raw[key], list):
            raw[key] = tuple(raw[key])
    for key in ("nonce_ledger_chain", "prior_lineage_entries"):
        if key in raw:
            raw[key] = tuple(tuple(item) for item in raw[key])
    for key in ("observed_journal_outputs", "fact_copy_ids"):
        if key in raw and isinstance(raw[key], list):
            raw[key] = tuple(raw[key])
    if "cross_ledger_fingerprints" in raw:
        raw["cross_ledger_fingerprints"] = frozenset(raw["cross_ledger_fingerprints"])
    return raw

def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument("--full-suite",action="store_true"); ap.add_argument("--schema-check",action="store_true")
    ap.add_argument("--matrix-check",action="store_true")
    ap.add_argument("--record-file"); ap.add_argument("--record-type"); ap.add_argument("--context-file")
    args=ap.parse_args(argv); out={}
    try:
        if args.record_file:
            if not args.record_type or not args.context_file: raise ValidationFailure("VALIDATION_CONTEXT_REQUIRED","record validation requires --record-type and --context-file")
            context=materialize_context(args.context_file); raw=Path(args.record_file).read_bytes(); record=validate_canonical_raw(raw,args.record_type,context=context)
            if not oracle_record_ok(args.record_type,record,context):
                raise ValidationFailure("ORACLE_VALIDATOR_DISAGREEMENT",args.record_type)
            out={"status":"PASS","scope":"TEST_ONLY_CANONICAL_SCHEMA_SEMANTIC_AND_ORACLE","record_type":args.record_type}; code=0
        elif args.matrix_check:
            out=matrix_cli_check(); code=out["rc"]
        elif args.full_suite or (not args.schema_check and not args.matrix_check and not args.record_file):
            out=full_suite(); code=out["rc"]
        elif args.schema_check:
            errors=SchemaChecker(load_bundle()).check_bundle(); out={"status":"PASS" if not errors else "FAIL","errors":errors,"scope":"TEST_ONLY_SCHEMA_STRUCTURAL"}; code=0 if not errors else 30
        else: code=2
    except (ValidationFailure,OSError,KeyError,ValueError) as exc:
        out={"status":"FAIL","error":str(exc),"scope":"TEST_ONLY"}; code=30
    print(json.dumps(out,ensure_ascii=False)); return code
if __name__=="__main__": raise SystemExit(main())
