#!/usr/bin/env python3
"""Explicit 25-type x 7 forbidden-key oracle closed-gate matrix check."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VECTORS = ROOT / "tests/r3_akey011/vectors-v0.4.5.json"
RESULTS = ROOT / "tests/r3_akey011/vector-run-results-v0.4.5.json"
KEYS = ("unexpected_extra_field", "authorization_evidence_byte_length", "authorization_evidence_sha256",
        "durable_copies", "automatic_recovery", "old_proof_reconstruction", "consumption_release_on_recovery")

def main() -> int:
    data = json.loads(VECTORS.read_text(encoding="utf-8"))
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in results["results"]}
    vector_by_id = {row["id"]: row for row in data["vectors"]}
    errors = []
    types = sorted({row.get("record_type") for row in results["results"] if row.get("record_type")})
    matrix = {}
    top_count = 0
    for kind in types:
        cells = {}
        for key in KEYS:
            matches = []
            for vector_id, result in by_id.items():
                if result.get("family") != "CLOSED_SCHEMA" or result.get("record_type") != kind:
                    continue
                vector = vector_by_id[vector_id]
                mutations = vector.get("exact_mutation", [])
                if (len(mutations) == 1 and mutations[0].get("op") == "set" and mutations[0].get("path") == [key]
                        and result["pass"] and result.get("validator_failure_code") == "SCHEMA_INVALID"
                        and result.get("oracle_ok") is False
                        and "validator.validate_record" in result["rule_calls"]
                        and "oracle.oracle_closed_gate_v045" in result["rule_calls"]):
                    matches.append(vector_id)
            cells[key] = matches
            if matches:
                top_count += 1
            else:
                errors.append(f"missing closed gate cell: {kind}:{key}")
        matrix[kind] = cells
    nested = []
    for vector_id, result in by_id.items():
        if result.get("family") != "CLOSED_SCHEMA" or not result["pass"]:
            continue
        mutations = vector_by_id[vector_id].get("exact_mutation", [])
        if len(mutations) == 1 and mutations[0].get("op") == "set" and len(mutations[0].get("path", [])) > 1:
            nested.append(vector_id)
            if "oracle.oracle_closed_gate_v045" not in result["rule_calls"]:
                errors.append(f"nested gate call missing: {vector_id}")
    accepts = [row for row in results["results"] if row["expected"] == "ACCEPT" and row.get("record_type") is not None]
    accept_gate_calls = sum("oracle.oracle_closed_gate_v045" in row["rule_calls"] for row in accepts)
    if len(types) != 25 or top_count != 175 or len(nested) < 10:
        errors.append(f"matrix counts invalid: types={len(types)} top={top_count} nested={len(nested)}")
    if accept_gate_calls != len(accepts) or len(accepts) != 45:
        errors.append(f"object ACCEPT controls did not all invoke gate: {accept_gate_calls}/{len(accepts)}")
    out = {"scope": "V045_GENERIC_CLOSED_AND_FORBIDDEN_KEY_ORACLE_MATRIX",
           "record_types": len(types), "forbidden_keys_per_type": len(KEYS), "top_level_cases": top_count,
           "nested_cases": len(nested), "total_cases": top_count + len(nested),
           "accept_controls": len(accepts), "accept_controls_with_oracle_gate_call": accept_gate_calls,
           "oracle_rule_symbol": "oracle.oracle_closed_gate_v045", "matrix": matrix, "nested_vector_ids": nested,
           "errors": errors, "rc": 0 if not errors else 1}
    print(json.dumps(out, sort_keys=True))
    return out["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
