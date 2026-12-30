#!/usr/bin/env python3
"""Build the v0.4.4 clause crosswalk from actual vector-family rule traces."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/phase1/r3-akey011"
RESULTS = ROOT / "tests/r3_akey011/vector-run-results-v0.4.4.json"
OUT = DOCS / "crosswalk-v0.4.4.json"

CLAUSES = {
    "R3-TB-001": (["DECISION", "LOCAL_AUTH", "STATE_USE", "TRUST_CONSUMPTION"], "C/§1,§10-11"),
    "R3-TB-002": (["MANIFEST", "RECEIPT", "PROOF", "JOURNAL", "MIGRATION"], "C/§3"),
    "R3-TB-003": (["AUDIT", "PINS", "MANIFEST", "RECEIPT"], "C/§9"),
    "R3-TB-004": (["WRAPPED", "LOGICAL", "RECEIPT"], "C/§5-6"),
    "R3-TB-005": (["REGISTRY", "CUSTODY", "COMPILED"], "C/§7"),
    "R3-TB-006": (["COMPILED", "PINS", "PROOF", "MANIFEST"], "C/§8-9"),
    "R3-TB-007": (["DECISION", "NONCE", "STATE_USE", "RETIREMENT", "RECOVERY"], "C/§10,§13"),
    "R3-TB-008": (["RESULT"], "C/§14"),
    "R3-TB-009": (["AUDIT", "PINS", "DECISION", "NONCE", "STATE_USE"], "C/§9-10"),
    "R3-TB-010": (["LOCAL_AUTH", "STATE_USE", "NONCE", "TRUST_CONSUMPTION", "JOURNAL"], "C/§10-11"),
    "R3-TB-011": (["MIGRATION", "TRUST_CONSUMPTION"], "C/§12"),
    "R3-TB-012": (["RESULT", "STATE_USE", "TRUST_CONSUMPTION", "JOURNAL"], "C/§11,§14"),
    "R3-TB-013": (["REGISTRY", "CUSTODY", "PINS", "LINEAGE", "RETIREMENT", "RECOVERY"], "C/§7,§12-13"),
    "R3-TB-014": (["JOURNAL", "MIGRATION", "LINEAGE", "TRUST_CONSUMPTION"], "C/§11-13"),
    "R3-TB-015": (["COMPILED", "PROOF", "MIGRATION", "JOURNAL"], "C/§3,§8,§11-13"),
    "R3-TB-016": (["PRIMITIVE", "TRUST_CONSUMPTION", "PROOF", "MANIFEST", "RECEIPT", "JOURNAL", "LINEAGE", "RECOVERY"],
                  "C/§14-16"),
}
GAPS = {
    "V03-GAP-01": (["COMPILED", "PRIMITIVE"], "C/§8.2"),
    "V03-GAP-02": (["AUDIT", "PINS"], "C/§9.3"),
    "V03-GAP-03": (["WRAPPED"], "C/§6.2"),
    "V03-GAP-04": (["REGISTRY", "CUSTODY"], "C/§7"),
    "V03-GAP-05": (["PINS", "MANIFEST", "RECEIPT", "PROOF"], "C/§9-11"),
    "V03-GAP-06": (["DECISION", "NONCE", "STATE_USE", "RECOVERY"], "C/§10,§13"),
    "V03-GAP-07": (["COMPILED", "PRIMITIVE"], "C/§3.4"),
    "V03-GAP-08": (["LINEAGE", "RETIREMENT", "RECOVERY"], "C/§12-13"),
}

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
                     "candidate_document_clauses": location,
                     "status": "MAPPED_TO_EXECUTED_V044_CALL_TRACES_PENDING_INDEPENDENT_REVIEW"})

gaps = []
for gap_id, (families, location) in GAPS.items():
    chosen = selected(families)
    gaps.append({"id": gap_id, "vector_families": families, "vector_refs": [row["id"] for row in chosen],
                 "rule_symbols": symbols(chosen), "candidate_document_clauses": location,
                 "status": "MAPPED_TO_EXECUTED_V044_CALL_TRACES_PENDING_INDEPENDENT_REVIEW"})

obligations = [
    {"id": "Q-R3-TB-011-01", "implementation_paths": ["docs/phase1/r3-akey011/crosswalk-v0.4.4.json",
        "tools/r3_akey011/generate_crosswalk_v044.py"], "delivery": "45-ID and 8-gap machine crosswalk derived from real vector traces."},
    {"id": "Q-R3-TB-011-02", "implementation_paths": ["tests/r3_akey011/vectors-v0.4.4.json",
        "tests/r3_akey011/vector-run-results-v0.4.4.json"], "delivery": "Executable ACCEPT/REJECT vectors with declared assertions and results."},
    {"id": "Q-R3-TB-011-03", "implementation_paths": ["src/adbflow/r3_akey011/validator.py",
        "src/adbflow/r3_akey011/oracle.py", "tools/r3_akey011/check_coverage_v044.py"],
        "delivery": "Closed schemas, validator, independent oracle, and 25-type matrix coverage gate."},
    {"id": "Q-R3-TB-014-03", "implementation_paths": ["src/adbflow/r3_akey011/corpus.py",
        "tests/r3_akey011/vectors-v0.4.4.json"], "delivery": "Complete synthetic journal/consumption/proof/migration/lineage/recovery chains."},
    {"id": "Q-R3-TB-016-01", "implementation_paths": ["docs/phase1/r3-akey011/candidate-manifest-v0.4.4.json",
        "docs/phase1/r3-akey011/candidate-review-report-v0.4.4.md", "tools/r3_akey011/check_clean_checkout_v044.py",
        "tools/r3_akey011/build_evidence_enclosure_v044.py", "tools/r3_akey011/check_manifest_accounting_v044.py",
        "tools/r3_akey011/check_noncanonical_audit_cli_v044.py", "tools/r3_akey011/build_review_envelope_v044.py"],
        "delivery": "Tracked manifest/report, blob accounting, clean-checkout recomputation, and external envelope; independent review remains pending."},
]

matrix_raw = (DOCS / "inputs/v04-matrix.json").read_bytes()
output = {
    "record_type": "adbflow_r3_akey011_machine_crosswalk",
    "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.4",
    "status": "DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_QA_SIGNED",
    "technical_input": {"path": "docs/phase1/r3-akey011/inputs/v04-matrix.json", "bytes": len(matrix_raw),
                        "sha256": hashlib.sha256(matrix_raw).hexdigest()},
    "summary": {"ids": len(resolved), "v03_gap_groups": len(gaps), "gap09_machine_obligations": len(obligations),
                "exact_residual_ids": 0, "vectors": len(rows),
                "claim": "Every clause and gap references real v0.4.4 vector IDs and symbols actually called in the recorded run."},
    "resolutions": resolved,
    "v03_gap_crosswalk": gaps,
    "gap09_obligations": obligations,
}
OUT.write_text(json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"wrote": str(OUT.relative_to(ROOT)), "ids": len(resolved), "gaps": len(gaps),
                  "vector_refs": sum(len(row["vector_refs"]) for row in resolved),
                  "symbols": sum(len(row["rule_symbols"]) for row in resolved)}))
