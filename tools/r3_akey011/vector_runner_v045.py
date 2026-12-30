#!/usr/bin/env python3
"""Execute and trace every v0.4.5 TEST_ONLY vector."""
from __future__ import annotations

import argparse
import base64
import copy
import inspect
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from adbflow.r3_akey011 import corpus as c
from adbflow.r3_akey011 import fixtures as f
from adbflow.r3_akey011 import canonical as canonical_module
from adbflow.r3_akey011 import oracle as oracle_module
from adbflow.r3_akey011 import validator as validator_module
from adbflow.r3_akey011.canonical import (ValidationFailure, canonical_v1_bytes,
    parse_der_ecdsa_signature, parse_json, strict_b64url_decode)
from adbflow.r3_akey011.synthetic import sign_record
from adbflow.r3_akey011.validator import registry_source_binding

VECTORS = ROOT / "tests/r3_akey011/vectors-v0.4.5.json"
TRACE_FILES = {
    str((ROOT / "src/adbflow/r3_akey011/validator.py").resolve()): "validator",
    str((ROOT / "src/adbflow/r3_akey011/oracle.py").resolve()): "oracle",
    str((ROOT / "src/adbflow/r3_akey011/canonical.py").resolve()): "canonical",
    str((ROOT / "src/adbflow/r3_akey011/synthetic.py").resolve()): "synthetic",
    str((ROOT / "src/adbflow/r3_akey011/schema.py").resolve()): "schema",
}

_ACTIVE_TRACES: list[set[str]] = []

def _install_trace_wrappers() -> None:
    for module, label in ((validator_module, "validator"), (oracle_module, "oracle"),
                          (canonical_module, "canonical")):
        originals = {name: obj for name, obj in vars(module).items()
                     if inspect.isfunction(obj) and obj.__module__ == module.__name__}
        for name, original in originals.items():
            if name.startswith("__"):
                continue
            def wrapper(*args, __original=original, __symbol=label + "." + name, **kwargs):
                for active in _ACTIVE_TRACES:
                    active.add(__symbol)
                return __original(*args, **kwargs)
            wrapper.__name__ = name
            wrapper.__qualname__ = name
            setattr(module, name, wrapper)
    for record_type, function in list(oracle_module._ORACLE_DISPATCH.items()):
        oracle_module._ORACLE_DISPATCH[record_type] = getattr(oracle_module, function.__name__)

_install_trace_wrappers()

def trace(call: Callable[[], Any]) -> tuple[Any, list[str]]:
    seen: set[str] = set()
    _ACTIVE_TRACES.append(seen)
    try:
        value = call()
    finally:
        _ACTIVE_TRACES.pop()
    return value, sorted(seen)

def apply_ops(value: dict[str, Any], ops: list[dict[str, Any]], *, context: dict[str, Any] | None = None,
              record: dict[str, Any] | None = None) -> None:
    current_record = record if record is not None else value
    for op in ops:
        kind = op["op"]
        target = context if op.get("target") == "context" else value
        if kind == "set":
            parent = target
            for key in op["path"][:-1]:
                parent = parent[key]
            value_to_set = base64.b64decode(op["value_b64"]) if "value_b64" in op else copy.deepcopy(op.get("value"))
            parent[op["path"][-1]] = value_to_set
        elif kind == "delete":
            parent = target
            for key in op["path"][:-1]:
                parent = parent[key]
            del parent[op["path"][-1]]
        elif kind == "merge":
            target.update(copy.deepcopy(op["value"]))
        elif kind == "reverse":
            parent = target
            for key in op["path"][:-1]:
                parent = parent[key]
            parent[op["path"][-1]].reverse()
        elif kind == "call":
            name = op["name"]
            if name == "resign":
                sign_record(current_record, op["field"], op["label"], op["domain"])
            elif name == "recompute_anchor":
                idx = op["index"]
                current_record["entries"][idx]["anchor_binding_digest"] = f.anchor_digest(current_record["entries"][idx])
            elif name == "recompute_registry_binding":
                current_record["source_binding_digest"] = registry_source_binding(current_record)
                sign_record(current_record, "registry_signature_b64url", "OWNER_ADMIN",
                            "adbflow.trust.owner_backup_registry.admin.v1")
            elif name == "refresh_pinned_raw":
                assert context is not None
                raw = canonical_v1_bytes(current_record)
                token = op["token"]
                context.setdefault("raw_by_ref", {})[token] = raw
                if "pair_context" in op:
                    context[op["pair_context"]] = (copy.deepcopy(current_record), raw)
                if op.get("audit_raw"):
                    context.setdefault("audit_raw_by_ref", {})[op["audit_ref"]] = raw
                    context.setdefault("custody_audit_raw_by_ref", {})[op["audit_ref"]] = raw
            elif name == "subject_canonical":
                assert context is not None
                context["subject_raw_by_ref"][current_record["subject_id"]] = canonical_v1_bytes(current_record)
            elif name == "subject_label_only":
                assert context is not None
                context["subject_raw_by_ref"][current_record["subject_id"]] = b'{"record_type":"pre_r1_key_upgrade_proof"}'
            elif name == "subject_other_variant":
                assert context is not None
                other = c.migration_record() if current_record["subject_kind"] == "PRE_R1_KEY_UPGRADE_PROOF" else c.proof_record()
                context["subject_raw_by_ref"][current_record["subject_id"]] = canonical_v1_bytes(other)
            elif name == "subject_noncanonical":
                assert context is not None
                context["subject_raw_by_ref"][current_record["subject_id"]] += b" "
            elif name == "rekey_subject":
                assert context is not None
                mapping = context["subject_raw_by_ref"]
                old_id = op["old_id"]
                mapping[current_record["subject_id"]] = mapping.pop(old_id)
            elif name == "corrupt_previous_journal":
                assert context is not None
                context["previous_journal_raw"] += b" "
            elif name == "set_previous_journal":
                assert context is not None
                if op["phase"].startswith("ROLLBACK:"):
                    prior = next(r for r, _ in c.rollback_journals() if r["rollback_step"] == op["phase"].split(":", 1)[1])
                else:
                    prior = c.journal(op["phase"])
                context["previous_journal_raw"] = canonical_v1_bytes(prior)
            elif name == "set_previous_journal_with_verifier":
                assert context is not None
                prior = copy.deepcopy(c.journal(op["phase"]))
                prior["observed_verifier_byte_length"] = prior["planned_verifier_byte_length"]
                prior["observed_verifier_sha256"] = prior["planned_verifier_sha256"]
                context["previous_journal_raw"] = canonical_v1_bytes(prior)
            else:
                raise AssertionError(name)
        else:
            raise AssertionError(kind)

def fixture(name: str) -> tuple[dict[str, Any], str, dict[str, Any]]:
    if name == "registry": return f.registry(), "owner_trusted_backup_registry", c.context_decision()
    if name == "manifest": return c.manifest(), "owner_trusted_backup_manifest", c.context_manifest()
    if name == "logical_pre": return c.logical_pre(), "owner_trusted_backup_logical_payload", c.context_base()
    if name == "logical_legacy": return c.logical_legacy(), "owner_trusted_backup_logical_payload", c.context_base()
    if name == "wrapped": return c.wrapped(), "owner_trusted_backup_wrapped_payload", c.context_base()
    if name == "receipt": return c.receipt(), "owner_trusted_backup_creation_receipt", c.context_receipt()
    if name.startswith("receipt_"):
        kind = name.removeprefix("receipt_")
        bundle = c.receipt_variant_bundle(kind)
        return bundle["receipt"], "owner_trusted_backup_creation_receipt", c.context_bundle_maps(bundle)
    if name == "copy_pin": return c.artifact_copy_pin(), "artifact_copy_pin", c.context_base()
    if name == "artifact_pins": return c.artifact_pins(), "artifact_pins", c.context_artifact_pins()
    if name == "durability": return c.durability(), "durability_observation", c.context_base()
    if name == "custody": return c.custody_evidence(), "owner_backup_key_custody_evidence", c.context_base()
    if name == "compiled_pin": return c.compiled_pin(f.registry()), "owner_trusted_backup_compiled_pin", c._registry_ctx()
    if name == "build_input": return c.build_input_manifest(), "owner_backup_build_input_manifest", c.context_base()
    if name == "audit_1": return c.backup_audit(1)[0], "owner_trusted_backup_custody_audit_entry", c.context_audit(1)
    if name == "audit_2": return c.backup_audit(2)[0], "owner_trusted_backup_custody_audit_entry", c.context_audit(2)
    if name == "decision": return f.decision(), "owner_pre_r1_authorization_decision", c.context_decision()
    if name == "nonce_1": return f.nonce_ledger(1)[0], "owner_authorization_nonce_ledger_entry", c.context_nonce(1)
    if name == "nonce_2": return c.nonce_second()[0], "owner_authorization_nonce_ledger_entry", c.context_nonce(2)
    if name in {"state_use", "state_use_existing"}:
        record = c.state_use_record(); return record, "authorization_decision_use_record", c.context_state_use(record, name.endswith("existing"))
    if name == "local_auth": return c.local_auth_evidence(f.decision(), f.registry()), "local_operator_authorization_evidence", c.context_local_auth()
    if name == "proof": return c.proof_record(), "pre_r1_key_upgrade_proof", c.context_proof()
    if name in {"consumption_proof", "consumption_migration"}:
        record = c.consumption("PRE_R1_KEY_UPGRADE_PROOF" if name.endswith("proof") else "MIGRATION_BACKUP_EVIDENCE")
        return record, "trust_consumption_record", c.context_consumption(record)
    if name.startswith("journal_r") and not name.startswith("journal_rb"):
        target = int(name.split("_r", 1)[1])
        record, _ = c.journal_revisions()[target - 1]
        return record, "protected_pre_r1_key_upgrade_journal", c.context_journal(record)
    if name.startswith("journal_rb"):
        target = int(name.split("_rb", 1)[1])
        record, _ = c.rollback_journals()[target - 1]
        return record, "protected_pre_r1_key_upgrade_journal", c.context_journal(record)
    if name == "migration": return c.migration_record(), "migration_backup_evidence", c.context_migration()
    if name == "lineage_1": return c.lineage_gen1(), "owner_backup_lineage_entry", c.context_lineage(1)
    if name == "lineage_2": return c.lineage_gen2(), "owner_backup_lineage_entry", c.context_lineage(2)
    if name in {"retire", "retire_destroy"}:
        record, _, audit_raw = c.retirement("DESTROY_COPY" if name.endswith("destroy") else "RETIRE_FACT")
        return record, "owner_trusted_backup_retirement_record", c.context_retirement(record, audit_raw)
    if name == "recovery_claim" or name.startswith("recovery_claim_"):
        variants = {"recovery_claim_existing": "existing_lineage", "recovery_claim_newlineage": "new_lineage",
                    "recovery_claim_bad_prior": "bad_prior", "recovery_claim_bad_gen": "bad_gen",
                    "recovery_claim_bad_newgen": "bad_newgen", "recovery_claim_fact_reuse": "fact_reuse"}
        variant = variants.get(name, "existing_lineage")
        claim, recovery, entries, _, audit_raw = c.recovery_pair(variant)
        return claim, "owner_backup_recovery_nonce_ledger_entry", c.context_recovery_claim(claim, recovery, entries, audit_raw, name.endswith("existing"))
    if name == "recovery_record" or name == "recovery_record_fact_reuse":
        claim, recovery, entries, _, audit_raw = c.recovery_pair("fact_reuse" if name.endswith("fact_reuse") else "existing_lineage")
        return recovery, "owner_trusted_backup_recovery_record", c.context_recovery_record(claim, recovery, entries, audit_raw)
    if name == "result": return c.protected_result(), "protected_result", c.context_base()
    raise AssertionError("unknown fixture " + name)

def primitive(vector: dict[str, Any]) -> tuple[bool, str | None, list[str]]:
    name = vector["fixture"].split(":", 1)[1]
    value = vector["exact_mutation"]["operation_input"]
    def call() -> tuple[bool, str | None]:
        try:
            if name == "allowed_purposes":
                ok = oracle_module.allowed_purposes_ok(value); return ok, None if ok else "PURPOSE_LIST_INVALID"
            if name == "relroot":
                ok = oracle_module.relroot_ok(value); return ok, None if ok else "T_RELROOT_INVALID"
            if name == "canonical_json":
                obj = canonical_module.parse_json(value); canonical_module.parse_json(canonical_module.canonical_v1_bytes(obj).decode()); return True, None
            if name == "der_signature":
                canonical_module.parse_der_ecdsa_signature(value); return True, None
            if name == "b64url_one_byte":
                canonical_module.strict_b64url_decode(value, 1); return True, None
            raise AssertionError(name)
        except ValidationFailure as exc:
            return False, exc.code
    (ok, code), calls = trace(call)
    calls = [x for x in calls if x.startswith(("canonical.", "oracle.", "validator."))]
    return ok, code, calls

def execute_record(vector: dict[str, Any]) -> dict[str, Any]:
    record, kind, context = fixture(vector["fixture"])
    record = copy.deepcopy(record)
    apply_ops(record, vector["exact_mutation"], context=context, record=record)
    apply_ops(context, vector.get("context_exact_mutation", []), context=context, record=record)
    calls: set[str] = set()
    def validator_call() -> Any:
        try:
            validator_module.validate_record(record, kind, context=context); return True, None
        except ValidationFailure as exc:
            return False, exc.code
    def oracle_call() -> Any:
        return oracle_module.oracle_record_ok(kind, record, context)
    (validator_ok, error_code), vcalls = trace(validator_call)
    oracle_ok, ocalls = trace(oracle_call)
    calls.update(vcalls); calls.update(ocalls)
    expected_accept = vector["expected"] == "ACCEPT"
    results: list[dict[str, Any]] = []
    for assertion in vector["assertions"]:
        kind_a = assertion["kind"]
        expected = assertion["expected"]
        if kind_a == "validator_outcome":
            actual = validator_ok
        elif kind_a == "validator_failure_code":
            actual = error_code
        elif kind_a == "oracle_outcome":
            actual = oracle_ok
        elif kind_a == "validator_oracle_agreement":
            actual = validator_ok == oracle_ok
        else:
            raise AssertionError(kind_a)
        results.append({"kind": kind_a, "expected": expected, "actual": actual, "pass": actual == expected})
    outcome_ok = (validator_ok == expected_accept and oracle_ok == expected_accept
                  and (error_code or "NO_ERROR") == vector["expected_reason_or_error"] and all(row["pass"] for row in results)
                  and len(results) == len(vector["assertions"]))
    return {"id": vector["id"], "family": vector["family"], "record_type": kind, "expected": vector["expected"],
            "expected_reason_or_error": vector["expected_reason_or_error"], "validator_ok": validator_ok,
            "oracle_ok": oracle_ok, "validator_failure_code": error_code, "assertions": results,
            "rule_calls": sorted(calls), "pass": outcome_ok}

def execute(vector: dict[str, Any]) -> dict[str, Any]:
    if vector["fixture"].startswith("raw:"):
        ok, code, calls = primitive(vector)
        assertion_results = [{"kind": "primitive_check", "expected": vector["expected"] == "ACCEPT", "actual": ok,
                              "pass": ok == (vector["expected"] == "ACCEPT")}]
        passed = (assertion_results[0]["pass"] and (code or "NO_ERROR") == vector["expected_reason_or_error"]
                  and len(vector["assertions"]) == 1 and vector["assertions"][0]["kind"] == "primitive_check")
        return {"id": vector["id"], "family": vector["family"], "record_type": None, "expected": vector["expected"],
                "expected_reason_or_error": vector["expected_reason_or_error"], "primitive_ok": ok,
                "primitive_failure_code": code, "assertions": assertion_results, "rule_calls": calls, "pass": passed}
    return execute_record(vector)

def _tamper_checks(data: dict[str, Any]) -> dict[str, Any]:
    accept = next(v for v in data["vectors"] if v["expected"] == "ACCEPT" and not v["fixture"].startswith("raw:"))
    reject = next(v for v in data["vectors"] if v["expected"] == "REJECT" and not v["fixture"].startswith("raw:"))
    checks = {}
    changed = copy.deepcopy(accept)
    changed["exact_mutation"] = list(changed["exact_mutation"]) + [{"op": "set", "path": ["never_public"], "value": False}]
    checks["input_mutation_tamper_detected"] = not execute(changed)["pass"]
    changed = copy.deepcopy(reject); changed["expected"] = "ACCEPT"
    checks["expected_tamper_detected"] = not execute(changed)["pass"]
    changed = copy.deepcopy(reject)
    changed["assertions"] = copy.deepcopy(changed["assertions"])
    changed["assertions"][0]["expected"] = not changed["assertions"][0]["expected"]
    checks["assertion_tamper_detected"] = not execute(changed)["pass"]
    return {"passed": sum(checks.values()), "total": len(checks), "checks": checks, "ok": all(checks.values())}

def run(path: Path = VECTORS, *, self_test: bool = True) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [execute(vector) for vector in data["vectors"]]
    families: dict[str, int] = {}
    by_symbol: dict[str, list[str]] = {}
    for row in rows:
        families[row["family"]] = families.get(row["family"], 0) + 1
        for symbol in row["rule_calls"]:
            by_symbol.setdefault(symbol, []).append(row["id"])
    assertion_count = sum(len(row["assertions"]) for row in rows)
    selftest = _tamper_checks(data) if self_test else {"ok": True, "skipped": True}
    rc = 0 if all(row["pass"] for row in rows) and selftest["ok"] else 1
    return {"kind": "TEST_ONLY_EXECUTABLE_VECTOR_RESULT_V045", "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5",
            "total": len(rows), "passed": sum(bool(row["pass"]) for row in rows),
            "accept": sum(row["expected"] == "ACCEPT" for row in rows), "reject": sum(row["expected"] == "REJECT" for row in rows),
            "assertions": assertion_count, "primitive_assertions_single_counted": sum(1 for v in data["vectors"] if v["fixture"].startswith("raw:")),
            "family_counts": dict(sorted(families.items())), "rule_symbol_to_vector_ids": dict(sorted(by_symbol.items())),
            "self_test": selftest, "rc": rc, "results": rows}

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vectors", type=Path, default=VECTORS)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--no-self-test", action="store_true")
    args = ap.parse_args(argv)
    result = run(args.vectors, self_test=not args.no_self_test)
    if args.report:
        args.report.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: result[k] for k in ("kind", "total", "passed", "accept", "reject", "assertions", "rc")}))
    return result["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
