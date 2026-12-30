#!/usr/bin/env python3
"""Resolve every v0.4.5 crosswalk vector, family, and actually-invoked symbol."""
from __future__ import annotations

import hashlib
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools/r3_akey011"))
from crosswalk_contract_v045 import schema_pointers, gap_schema_pointers
CW = ROOT / "docs/phase1/r3-akey011/crosswalk-v0.4.5.json"
RESULTS = ROOT / "tests/r3_akey011/vector-run-results-v0.4.5.json"
VECTORS = ROOT / "tests/r3_akey011/vectors-v0.4.5.json"

def binding_ok(binding: dict, errors: list[str], label: str) -> None:
    path = binding.get("path")
    if not isinstance(path, str):
        errors.append(f"{label}: missing path binding")
        return
    target = ROOT / path
    if not target.is_file():
        errors.append(f"{label}: missing bound file {path}")
        return
    raw = target.read_bytes()
    if len(raw) != binding.get("bytes") or hashlib.sha256(raw).hexdigest() != binding.get("sha256"):
        errors.append(f"{label}: bytes/SHA binding mismatch")

def resolve_pointer(document: object, pointer: str) -> object:
    if pointer == "#":
        return document
    if not isinstance(pointer, str) or not pointer.startswith("#/"):
        raise KeyError(pointer)
    current = document
    for raw in pointer[2:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict):
            current = current[token]
        elif isinstance(current, list):
            current = current[int(token)]
        else:
            raise KeyError(pointer)
    return current

def main() -> int:
    cw = json.loads(CW.read_text(encoding="utf-8"))
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in results["results"]}
    errors: list[str] = []
    resolved_refs = 0
    checked_symbols = 0
    vectors = json.loads(VECTORS.read_text(encoding="utf-8"))
    vector_ids = {row["id"] for row in vectors["vectors"]}
    rows = cw["resolutions"] + cw["v03_gap_crosswalk"]
    if set(by_id) != vector_ids:
        errors.append("vector and result ID sets differ")
    if len(cw["resolutions"]) != 45 or len({r["id"] for r in cw["resolutions"]}) != 45:
        errors.append("resolution table is not exact 45 unique IDs")
    if len(cw["v03_gap_crosswalk"]) != 8 or len({r["id"] for r in cw["v03_gap_crosswalk"]}) != 8:
        errors.append("gap table is not exact 8 unique IDs")
    # Bind the current machine schema, matrix, Owner input, and legacy artifact.
    for label in ("technical_input", "schema_binding", "owner_input_binding", "legacy_diff_binding"):
        binding_ok(cw.get(label, {}), errors, label)
    for label, binding in cw.get("input_bindings", {}).items():
        binding_ok(binding, errors, "input_bindings." + label)
    schema_raw = (ROOT / cw["schema_binding"]["path"]).read_bytes()
    schema = json.loads(schema_raw)
    if cw["schema_binding"]["path"] != "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json":
        errors.append("schema_binding does not name current v0.4.5 schema")
    if cw["input_bindings"].get("r3_schema") != cw["schema_binding"]:
        errors.append("r3_schema binding is inconsistent")
    if cw["input_bindings"].get("v04_matrix") != cw["technical_input"]:
        errors.append("v04_matrix binding is inconsistent")
    if cw["input_bindings"].get("owner_manifest_input") != cw["owner_input_binding"]:
        errors.append("owner_manifest_input binding is inconsistent")
    if cw["input_bindings"].get("legacy_6dea_diff") != cw["legacy_diff_binding"]:
        errors.append("legacy_6dea_diff binding is inconsistent")
    legacy = json.loads((ROOT / cw["legacy_diff_binding"]["path"]).read_text(encoding="utf-8"))
    if (legacy.get("candidate_id") != cw["candidate_id"]
            or legacy.get("record_type") != "adbflow_r3_akey011_legacy_6dea_diff_v0.4.5"
            or legacy.get("legacy_counts") != {"evidence_fields": 32, "phases": 13, "rollback_steps": 11,
                                               "six_roles": 6, "raw_roles": 24}
            or legacy.get("schema_binding") != cw["schema_binding"]
            or legacy.get("r3_crosswalk", {}).get("path") != "docs/phase1/r3-akey011/crosswalk-v0.4.5.json"):
        errors.append("legacy-6dea-diff-v0.4.5 binding/count/content mismatch")
    pointers_checked = 0
    referenced_ids: set[str] = set()
    for row in rows:
        owner = row["id"]
        families = set(row["vector_families"])
        if len(row["vector_refs"]) != len(set(row["vector_refs"])):
            errors.append(f"{owner}: duplicate vector reference")
        referenced_ids.update(row["vector_refs"])
        chosen = []
        for vector_id in row["vector_refs"]:
            resolved_refs += 1
            result = by_id.get(vector_id)
            if result is None:
                errors.append(f"{owner}: missing vector result {vector_id}")
                continue
            if not result["pass"]:
                errors.append(f"{owner}: vector is not passing {vector_id}")
            if result["family"] not in families:
                errors.append(f"{owner}: wrong-family vector {vector_id} ({result['family']})")
            chosen.append(result)
        if not chosen:
            errors.append(f"{owner}: no executable vector refs")
            continue
        if not any(r["expected"] == "ACCEPT" for r in chosen) or not any(r["expected"] == "REJECT" for r in chosen):
            errors.append(f"{owner}: does not map both ACCEPT and REJECT")
        invoked = set().union(*(set(r["rule_calls"]) for r in chosen))
        for symbol in row["rule_symbols"]:
            checked_symbols += 1
            if symbol not in invoked:
                errors.append(f"{owner}: symbol was mapped but not invoked by refs: {symbol}")
            module_name, attr = symbol.split(".", 1)
            if module_name not in {"validator", "oracle"} or not callable(getattr(importlib.import_module("adbflow.r3_akey011." + module_name), attr, None)):
                errors.append(f"{owner}: dangling rule symbol {symbol}")
        expected_pointers = (schema_pointers(row["clause_id"]) if owner.startswith("Q-R3-TB-")
                             else gap_schema_pointers(owner))
        if row.get("schema_paths") != expected_pointers or row.get("schema_pointers") != expected_pointers:
            errors.append(f"{owner}: schema path/pointer mapping differs from relevant clause contract")
        if not expected_pointers:
            errors.append(f"{owner}: no schema pointers")
        for pointer in expected_pointers:
            pointers_checked += 1
            try:
                target = resolve_pointer(schema, pointer)
            except (KeyError, IndexError, TypeError, ValueError):
                errors.append(f"{owner}: dangling schema pointer {pointer}")
                continue
            if not isinstance(target, (dict, list)):
                errors.append(f"{owner}: schema pointer does not resolve to a schema node: {pointer}")

    supplemental = cw.get("supplemental_families", [])
    supplemental_families = set()
    supplemental_rows_checked = 0
    for spec in supplemental:
        family = spec["family"]
        if family in supplemental_families:
            errors.append(f"duplicate supplemental family: {family}")
        supplemental_families.add(family)
        expected = [row["id"] for row in results["results"] if row["family"] == family]
        if spec.get("vector_refs") != expected or spec.get("count") != len(expected):
            errors.append(f"supplemental family vector set mismatch: {family}")
        if not spec.get("purpose") or not spec.get("coverage_requirement"):
            errors.append(f"supplemental family lacks purpose/coverage: {family}")
        for clause_id in spec.get("related_clause_ids", []):
            if clause_id not in {r["clause_id"] for r in cw["resolutions"]}:
                errors.append(f"supplemental family has unknown related clause: {family}:{clause_id}")
        invoked = set().union(*(set(by_id[vid]["rule_calls"]) for vid in expected)) if expected else set()
        for symbol in spec.get("rule_symbols", []):
            if symbol not in invoked:
                errors.append(f"supplemental family symbol not invoked: {family}:{symbol}")
        referenced_ids.update(expected)
        supplemental_rows_checked += len(expected)
    mapped_families = set()
    for row in rows:
        mapped_families.update(row["vector_families"])
    actual_families = {row["family"] for row in results["results"]}
    unclassified_families = sorted(actual_families - mapped_families - supplemental_families)
    if unclassified_families:
        errors.append(f"families neither crosswalk-mapped nor supplemental: {unclassified_families}")
    unreferenced = sorted(vector_ids - referenced_ids)
    if unreferenced:
        errors.append(f"silent unreferenced vectors: {unreferenced}")
    stale_refs = sorted(referenced_ids - vector_ids)
    if stale_refs:
        errors.append(f"references to missing vectors: {stale_refs}")
    for obligation in cw["gap09_obligations"]:
        for path in obligation["implementation_paths"]:
            if not (ROOT / path).exists():
                errors.append(f"{obligation['id']}: missing implementation path {path}")
    out = {"scope": "V045_CROSSWALK_REAL_VECTOR_AND_RULE_CALL_RESOLVER",
           "resolutions": len(cw["resolutions"]), "gaps": len(cw["v03_gap_crosswalk"]),
           "vector_refs_resolved": resolved_refs, "rule_symbol_calls_checked": checked_symbols,
           "schema_pointers_checked": pointers_checked, "schema_pointer_rows": len(rows),
           "schema_binding": cw["schema_binding"], "owner_input_binding": cw["owner_input_binding"],
           "legacy_diff_binding": cw["legacy_diff_binding"],
           "supplemental_families": sorted(supplemental_families),
           "supplemental_vectors": supplemental_rows_checked,
           "vectors_classified": len(referenced_ids), "silent_unreferenced": len(unreferenced),
           "dangling": len(errors), "errors": errors, "rc": 0 if not errors else 1}
    print(json.dumps(out, sort_keys=True))
    return out["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
