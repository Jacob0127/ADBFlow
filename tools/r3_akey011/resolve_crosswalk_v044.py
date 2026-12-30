#!/usr/bin/env python3
"""Resolve every v0.4.4 crosswalk vector, family, and actually-invoked symbol."""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
CW = ROOT / "docs/phase1/r3-akey011/crosswalk-v0.4.4.json"
RESULTS = ROOT / "tests/r3_akey011/vector-run-results-v0.4.4.json"

def main() -> int:
    cw = json.loads(CW.read_text(encoding="utf-8"))
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in results["results"]}
    errors: list[str] = []
    resolved_refs = 0
    checked_symbols = 0
    rows = cw["resolutions"] + cw["v03_gap_crosswalk"]
    if len(cw["resolutions"]) != 45 or len({r["id"] for r in cw["resolutions"]}) != 45:
        errors.append("resolution table is not exact 45 unique IDs")
    if len(cw["v03_gap_crosswalk"]) != 8 or len({r["id"] for r in cw["v03_gap_crosswalk"]}) != 8:
        errors.append("gap table is not exact 8 unique IDs")
    for row in rows:
        owner = row["id"]
        families = set(row["vector_families"])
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
    for obligation in cw["gap09_obligations"]:
        for path in obligation["implementation_paths"]:
            if not (ROOT / path).exists():
                errors.append(f"{obligation['id']}: missing implementation path {path}")
    out = {"scope": "V044_CROSSWALK_REAL_VECTOR_AND_RULE_CALL_RESOLVER",
           "resolutions": len(cw["resolutions"]), "gaps": len(cw["v03_gap_crosswalk"]),
           "vector_refs_resolved": resolved_refs, "rule_symbol_calls_checked": checked_symbols,
           "dangling": len(errors), "errors": errors, "rc": 0 if not errors else 1}
    print(json.dumps(out, sort_keys=True))
    return out["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
