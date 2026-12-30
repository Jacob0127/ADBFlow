#!/usr/bin/env python3
"""Write the external v0.4.5 envelope from final-tip git blobs and validation captures."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "docs/phase1/r3-akey011/candidate-manifest-v0.4.5.json"
REPORT = "docs/phase1/r3-akey011/candidate-review-report-v0.4.5.md"
BUILDER = "tools/r3_akey011/build_evidence_enclosure_v045.py"
DEFAULT_OUT = Path.home() / ".orca/bots/bot-2/reports/adbflow-r3-akey011-contract-candidate-v0.4.5-review-envelope.json"

def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)

def blob(commit: str, path: str) -> bytes:
    return git("cat-file", "blob", f"{commit}:{path}")

def pin_blob(commit: str, path: str) -> dict[str, object]:
    raw = blob(commit, path)
    return {"path": path.replace("\\", "/"), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--final-tip", default="HEAD")
    ap.add_argument("--suite-json", type=Path, required=True)
    ap.add_argument("--clean-json", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    final_commit = git("rev-parse", args.final_tip).decode().strip()
    final_tree = git("rev-parse", args.final_tip + "^{tree}").decode().strip()
    manifest_raw = blob(final_commit, MANIFEST)
    manifest = json.loads(manifest_raw.decode("utf-8"))
    suite = json.loads(args.suite_json.read_text(encoding="utf-8-sig"))
    clean = json.loads(args.clean_json.read_text(encoding="utf-8-sig"))
    if suite.get("rc") != 0 or clean.get("rc") != 0:
        raise SystemExit("final validation captures are not passing")
    if clean.get("commit") != final_commit or clean.get("tree") != final_tree:
        raise SystemExit("final clean checkout capture does not name final tip")
    vector_results = json.loads(blob(final_commit, "tests/r3_akey011/vector-run-results-v0.4.5.json").decode("utf-8"))
    coverage = json.loads(suite["checks"][2]["stdout"])
    resolver = json.loads(suite["checks"][3]["stdout"])
    accounting = json.loads(suite["checks"][7]["stdout"])
    closed_gate = json.loads(suite["checks"][6]["stdout"])
    hygiene = json.loads(suite["checks"][9]["stdout"])
    method_match = re.search(r"Ran (\d+) tests", suite["checks"][0]["stderr"])
    unittest_methods = int(method_match.group(1)) if method_match else 0
    envelope = {
        "envelope_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5-EXTERNAL-REVIEW-ENVELOPE",
        "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5",
        "status": "DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED",
        "recorded_date": "2026-12-31",
        "branch": git("rev-parse", "--abbrev-ref", "HEAD").decode().strip(),
        "final_tip": {"commit": final_commit, "tree": final_tree},
        "machine_subject": manifest["machine_subject"],
        "superseded_candidate": manifest["continuation_base"],
        "frozen_base": manifest["base"],
        "qa_review_input": manifest["qa_review_input"],
        "tracked_review_inputs": {
            "manifest": pin_blob(final_commit, MANIFEST),
            "report": pin_blob(final_commit, REPORT),
            "builder": pin_blob(final_commit, BUILDER),
            "schema": pin_blob(final_commit, "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json"),
            "contract": pin_blob(final_commit, "docs/phase1/r3-akey011/contract-candidate-v0.4.5.md"),
            "crosswalk": pin_blob(final_commit, "docs/phase1/r3-akey011/crosswalk-v0.4.5.json"),
            "vectors": pin_blob(final_commit, "tests/r3_akey011/vectors-v0.4.5.json"),
            "vector_results": pin_blob(final_commit, "tests/r3_akey011/vector-run-results-v0.4.5.json"),
            "legacy_diff": pin_blob(final_commit, "docs/phase1/r3-akey011/legacy-6dea-diff-v0.4.5.json"),
        },
        "final_tip_revalidation": {
            "full_suite": {"command": "py tools/r3_akey011/validate_candidate.py --full-suite", "rc": suite["rc"],
                            "schema_definitions": suite["schema_definitions"],
                            "schema_record_types": suite["schema_record_types"],
                            "checks": [{"command": c["command"], "rc": c["rc"]} for c in suite["checks"]],
                            "unittest_methods": unittest_methods, "matrix_cli": suite["matrix_cli"], "counts": suite["counts"]},
            "schema_self_check": manifest["validation"]["schema_self_check"],
            "executable_vectors": {"total": vector_results["total"], "passed": vector_results["passed"],
                                    "accept": vector_results["accept"], "reject": vector_results["reject"],
                                    "assertions": vector_results["assertions"], "family_counts": vector_results["family_counts"],
                                    "rule_symbols_invoked": len(vector_results["rule_symbol_to_vector_ids"]),
                                    "self_test": vector_results["self_test"]},
            "record_type_matrix": {"complete": coverage["matrix_complete"],
                                    "supported_record_types": coverage["supported_record_types"],
                                    "mandatory_families": coverage["mandatory_families"]},
            "audit_raw_canonicality": coverage["audit_raw_canonicality"],
            "closed_schema_gate": closed_gate,
            "crosswalk_resolver": resolver,
            "legacy_regression": manifest["validation"]["legacy_regression"],
            "workspace_hygiene": hygiene,
            "manifest_accounting": accounting,
            "clean_checkout_bytes": clean,
        },
        "authority": manifest["authority"],
        "not_run": manifest["not_run"],
        "note": "The external envelope hash is reported in the completion message; a JSON file cannot contain its own hash.",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(envelope, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    raw = args.out.read_bytes()
    print(json.dumps({"path": str(args.out), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                      "commit": final_commit, "tree": final_tree}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
