#!/usr/bin/env python3
"""Build the v0.4.5 clause crosswalk from actual vector-family rule traces."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/phase1/r3-akey011"
RESULTS = ROOT / "tests/r3_akey011/vector-run-results-v0.4.5.json"
OUT = DOCS / "crosswalk-v0.4.5.json"

from crosswalk_contract_v045 import (CLAUSES, GAPS, SUPPLEMENTAL_FAMILIES,
    schema_pointers, gap_schema_pointers)


matrix = json.loads((DOCS / "inputs/v04-matrix.json").read_text(encoding="utf-8"))
results = json.loads(RESULTS.read_text(encoding="utf-8"))
rows = results["results"]

def selected(families: list[str]) -> list[dict]:
    return [row for row in rows if row["family"] in families]

def symbols(selected_rows: list[dict]) -> list[str]:
    names = set()
    for row in selected_rows:
        names.update(sym for sym in row["rule_calls"] if sym.startswith(("validator.", "oracle.")))
    return sorted(names)

resolved = []
for item in matrix["resolutions"]:
    clause = item["clause_id"]
    families, location = CLAUSES[clause]
    chosen = selected(families)
    resolved.append({"id": item["id"], "clause_id": clause, "vector_families": families,
                     "vector_refs": [row["id"] for row in chosen], "rule_symbols": symbols(chosen),
                     "schema_paths": schema_pointers(clause), "schema_pointers": schema_pointers(clause),
                     "candidate_document_clauses": location,
                     "status": "MAPPED_TO_EXECUTED_V045_CALL_TRACES_PENDING_INDEPENDENT_REVIEW"})

gaps = []
for gap_id, (families, location) in GAPS.items():
    chosen = selected(families)
    gaps.append({"id": gap_id, "vector_families": families, "vector_refs": [row["id"] for row in chosen],
                 "rule_symbols": symbols(chosen), "schema_paths": gap_schema_pointers(gap_id),
                 "schema_pointers": gap_schema_pointers(gap_id), "candidate_document_clauses": location,
                 "status": "MAPPED_TO_EXECUTED_V045_CALL_TRACES_PENDING_INDEPENDENT_REVIEW"})

obligations = [
    {"id": "Q-R3-TB-011-01", "implementation_paths": ["docs/phase1/r3-akey011/crosswalk-v0.4.5.json",
        "tools/r3_akey011/generate_crosswalk_v045.py"], "delivery": "45-ID and 8-gap machine crosswalk derived from real vector traces."},
    {"id": "Q-R3-TB-011-02", "implementation_paths": ["tests/r3_akey011/vectors-v0.4.5.json",
        "tests/r3_akey011/vector-run-results-v0.4.5.json"], "delivery": "Executable ACCEPT/REJECT vectors with declared assertions and results."},
    {"id": "Q-R3-TB-011-03", "implementation_paths": ["src/adbflow/r3_akey011/validator.py",
        "src/adbflow/r3_akey011/oracle.py", "src/adbflow/r3_akey011/oracle_closed_v045.py",
        "tools/r3_akey011/check_coverage_v045.py", "tools/r3_akey011/check_closed_gate_v045.py"],
        "delivery": "Closed schemas, validator, independent oracle, and 25-type matrix coverage gate."},
    {"id": "Q-R3-TB-014-03", "implementation_paths": ["src/adbflow/r3_akey011/corpus.py",
        "tests/r3_akey011/vectors-v0.4.5.json"], "delivery": "Complete synthetic journal/consumption/proof/migration/lineage/recovery chains."},
    {"id": "Q-R3-TB-016-01", "implementation_paths": ["docs/phase1/r3-akey011/candidate-manifest-v0.4.5.json",
        "docs/phase1/r3-akey011/candidate-review-report-v0.4.5.md", "tools/r3_akey011/check_clean_checkout_v045.py",
        "tools/r3_akey011/build_evidence_enclosure_v045.py", "tools/r3_akey011/check_manifest_accounting_v045.py",
        "tools/r3_akey011/check_noncanonical_audit_cli_v045.py", "tools/r3_akey011/build_review_envelope_v045.py",
        "tools/r3_akey011/check_workspace_hygiene_v045.py", "tools/r3_akey011/crosswalk_contract_v045.py",
        "tools/r3_akey011/generate_oracle_closed_v045.py", "tools/r3_akey011/generate_legacy_diff_v045.py"],
        "delivery": "Tracked manifest/report, blob accounting, clean-checkout recomputation, and external envelope; independent review remains pending."},
]

matrix_raw = (DOCS / "inputs/v04-matrix.json").read_bytes()
schema_path = DOCS / "schemas/r3-akey011-v0.4.5.schema.json"
owner_input_path = DOCS / "inputs/v04-manifest.json"
legacy_diff_path = DOCS / "legacy-6dea-diff-v0.4.5.json"
def binding(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

supplemental = []
for family, meta in sorted(SUPPLEMENTAL_FAMILIES.items()):
    chosen = selected([family])
    supplemental.append({"family": family, "purpose": meta["purpose"],
                         "related_clause_ids": meta["related_clause_ids"],
                         "coverage_requirement": meta["coverage_requirement"],
                         "vector_refs": [row["id"] for row in chosen], "rule_symbols": symbols(chosen),
                         "count": len(chosen)})

output = {
    "record_type": "adbflow_r3_akey011_machine_crosswalk",
    "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5",
    "status": "DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_QA_SIGNED",
    "technical_input": {"path": "docs/phase1/r3-akey011/inputs/v04-matrix.json", "bytes": len(matrix_raw),
                        "sha256": hashlib.sha256(matrix_raw).hexdigest()},
    "schema_binding": binding(schema_path),
    "owner_input_binding": binding(owner_input_path),
    "legacy_diff_binding": binding(legacy_diff_path),
    "input_bindings": {"v04_matrix": binding(DOCS / "inputs/v04-matrix.json"),
                       "owner_manifest_input": binding(owner_input_path),
                       "r3_schema": binding(schema_path),
                       "legacy_6dea_diff": binding(legacy_diff_path)},
    "summary": {"ids": len(resolved), "v03_gap_groups": len(gaps), "gap09_machine_obligations": len(obligations),
                "exact_residual_ids": 0, "vectors": len(rows), "schema_pointers": sum(len(row["schema_pointers"]) for row in resolved + gaps),
                "supplemental_families": len(supplemental),
                "claim": "Every clause and gap references real v0.4.5 vector IDs and symbols actually called in the recorded run."},
    "resolutions": resolved,
    "v03_gap_crosswalk": gaps,
    "supplemental_families": supplemental,
    "gap09_obligations": obligations,
}
OUT.write_text(json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"wrote": str(OUT.relative_to(ROOT)), "ids": len(resolved), "gaps": len(gaps),
                  "vector_refs": sum(len(row["vector_refs"]) for row in resolved),
                  "symbols": sum(len(row["rule_symbols"]) for row in resolved)}))
