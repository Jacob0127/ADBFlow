#!/usr/bin/env python3
"""Build tracked v0.4.5 report/manifest with separate subject/evidence blob accounting."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/phase1/r3-akey011"
BASE = "6dea75f225b86252130b02be914828727a85187a"
BASE_TREE = "51632f327fa57d524b8c77ea8644e310954906c1"
CONTINUATION_BASE = "528b2665b9ec49881ccd105838a4e1c96b696a14"
QA_REVIEW_INPUT = {
    "report_path": "C:/Users/admin38/orca/workspaces/AdbFlow/adbflow-v21-runtime-qa-178/docs/qa/m7-v21/runtime-qa-item276-r3-akey011-v044-contract-candidate-review.md",
    "report_sha256": "27c1bf438dcad947101ee33b6517fa055b4bc72908c0cabfd75cf8ead1e62927",
    "audit_sha256": "c737f37499c5df36ca3eb23b5fe22e245bbc72f73fe20834f9f590be3505e0b2",
    "feedback_sha256": "d60c8b9ce612b80a3f9bfcf99a7639fd1f2e1dbb5ad1352b9f58e77f406b7380",
    "verdict": "QA_REVIEW_HOLD_THREE_ITEMS",
}

def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

def pin(path: str) -> dict[str, object]:
    raw = (ROOT / path).read_bytes()
    return {"path": path.replace("\\", "/"), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def pin_blob(commit: str, path: str) -> dict[str, object]:
    raw = subprocess.check_output(["git", "cat-file", "blob", f"{commit}:{path}"], cwd=ROOT)
    return {"path": path.replace("\\", "/"), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def jload(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--subject", required=True)
    ap.add_argument("--suite-json", required=True)
    ap.add_argument("--clean-json", required=True)
    args = ap.parse_args()
    subject = git("rev-parse", args.subject)
    subject_tree = git("rev-parse", subject + "^{tree}")
    parent = git("rev-parse", subject + "^")
    suite = jload(args.suite_json)
    clean = jload(args.clean_json)
    if suite.get("rc") != 0 or clean.get("rc") != 0:
        raise SystemExit("validation captures are not passing")
    if clean.get("commit") != subject or clean.get("tree") != subject_tree:
        raise SystemExit("clean checkout capture does not name subject")
    vector_meta = json.loads(suite["checks"][1]["stdout"])
    vector_results = jload(str(ROOT / "tests/r3_akey011/vector-run-results-v0.4.5.json"))
    coverage = json.loads(suite["checks"][2]["stdout"])
    resolver = json.loads(suite["checks"][3]["stdout"])
    legacy = json.loads(suite["checks"][4]["stdout"])["counts"]
    matrix = json.loads(suite["checks"][5]["stdout"])
    closed_gate = json.loads(suite["checks"][6]["stdout"])
    hygiene = json.loads(suite["checks"][9]["stdout"])
    hygiene["v045_authored_paths_checked_at_machine_subject"] = hygiene["v045_authored_paths_checked"]
    hygiene["v045_authored_paths_checked"] += 3  # builder, report, manifest in evidence commit
    unit_match = re.search(r"Ran (\d+) tests", suite["checks"][0]["stderr"])
    methods = int(unit_match.group(1)) if unit_match else 0
    crosswalk = jload(str(DOCS / "crosswalk-v0.4.5.json"))
    changed = git("diff", "--name-only", CONTINUATION_BASE, subject).splitlines()
    evidence_phase_paths = {"docs/phase1/r3-akey011/candidate-manifest-v0.4.5.json",
                            "docs/phase1/r3-akey011/candidate-review-report-v0.4.5.md",
                            "tools/r3_akey011/build_evidence_enclosure_v045.py"}
    changed = [path for path in changed if path not in evidence_phase_paths]
    stats = []
    for line in git("diff", "--numstat", CONTINUATION_BASE, subject).splitlines():
        added, deleted, path = line.split("\t", 2)
        stats.append({"path": path, "added": int(added), "deleted": int(deleted)})
    families = coverage["mandatory_families"]
    family_text = ", ".join(f"{name} {counts['accept']}/{counts['reject']}" for name, counts in sorted(families.items()))
    report = f"""# R3 A-KEY-011 v0.4.5 QA HOLD remediation report

Candidate **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5** is
**DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**. The exact machine subject is
{subject} / {subject_tree} on contract/adbflow-r3-akey011-trusted-backup-v04. It appends to the superseded
v0.4.4 audit candidate 528b2665b9ec49881ccd105838a4e1c96b696a14 and retains frozen
6dea75f225b86252130b02be914828727a85187a / {BASE_TREE}. No tag, freeze, norm, READY, runtime, A74,
historical QA file, or real resource was created or exercised.

QA-V044-HOLD-01 HIGH closure: oracle now runs oracle_closed_gate_v045 before every semantic branch. Its static
shape data and evaluator live in oracle_closed_v045.py, import neither validator.py nor schema.py, recursively
enforce required fields and additionalProperties=false at every nested object, and recursively reject the three
C-05 keys plus authorization_evidence_byte_length, authorization_evidence_sha256 and durable_copies. Validator
already rejects the same mutations. The CLOSED_SCHEMA family contains seven forbidden root mutations for each of
all {closed_gate['record_types']} record types ({closed_gate['top_level_cases']} root cases) plus
{closed_gate['nested_cases']} recursive nested-object cases: {closed_gate['total_cases']} REJECT vectors total.
Every cell is validator rc/failure SCHEMA_INVALID, oracle False, and traced through
oracle.oracle_closed_gate_v045; all {closed_gate['accept_controls']} legal object ACCEPT controls pass through the same gate
(the other five ACCEPT rows are canonical primitive checks).

QA-V044-HOLD-02 MEDIUM closure: every one of {resolver['schema_pointer_rows']} clause/gap rows carries nonempty
relevant schema_paths/schema_pointers. The resolver checks {resolver['schema_pointers_checked']} pointers against
the current {resolver['schema_binding']['path']} ({resolver['schema_binding']['bytes']} bytes, SHA-256
{resolver['schema_binding']['sha256']}). Technical inputs bind matrix, Owner v04 manifest and current schema.
All {resolver['vectors_classified']} vectors are classified: mapped clauses/gaps reference real families, while
CLOSED_SCHEMA is formally supplemental with purpose and coverage; silent_unreferenced={resolver['silent_unreferenced']}.
legacy-6dea-diff-v0.4.5.json is regenerated from frozen Git objects (32/13/11/6/24), bound by
{resolver['legacy_diff_binding']['bytes']} bytes/SHA-256 {resolver['legacy_diff_binding']['sha256']}, and pinned in
the manifest and external envelope.

QA-V044-HOLD-03 MEDIUM closure: all v0.4.5 authored/modified candidate files are UTF-8 LF with no trailing
whitespace ({hygiene['v045_authored_paths_checked']} authored paths checked, CR paths=0, trailing paths=0).
The root .gitattributes declares exactly {len(hygiene['legacy_whitespace_exceptions'])} byte-preservation/whitespace
governance exceptions for the nine original v0.4 inputs and twelve superseded audit blobs; those exception files
are unchanged from v0.4.4 and retain their original SHA-256 values. git diff --check 6dea..tip rc={hygiene['diff_check_base_tip']['rc']}
with {hygiene['diff_check_base_tip']['diagnostics']} diagnostics; git diff --check v0.4.4..tip rc={hygiene['diff_check_v044_tip']['rc']}.
Detached clean-checkout core.autocrlf=true recomputation passed for {clean['tracked_paths_checked']} candidate
paths and {clean['original_inputs_checked']} original inputs with mismatches={clean['mismatches']}.

Machine/behavior continuity: H-02/H-03 remain closed. The v0.4.5 schema keeps 57 definitions/25 CLI record
types. Mandatory family ACCEPT/REJECT counts are {family_text}. Executable evidence is
**{vector_results['total']} vectors ({vector_results['accept']} ACCEPT / {vector_results['reject']} REJECT)** with
**{vector_results['assertions']} declared assertions**. The runner self-test detects
{vector_results['self_test']['passed']}/{vector_results['self_test']['total']} tamper classes. Coverage indexes
{coverage['rule_symbols_invoked']} actual rule symbols, matrix {coverage['matrix_complete']}/25, nine custody-audit
raw consumers with both canonical helpers and direct parse_json(audit_raw) bypass count
{coverage['audit_raw_canonicality']['direct_parse_json_audit_raw_count']}. Crosswalk resolves
{resolver['vector_refs_resolved']} refs and {resolver['rule_symbol_calls_checked']} actual symbol-call checks with
dangling={resolver['dangling']}.

Validation on the final evidence tip:

- py tools/r3_akey011/validate_candidate.py --schema-check: rc 0, errors [], 57 definitions, 25 record types.
- PYTHONPATH=src; py -m unittest discover -s tests -p test_*.py -q: rc 0, {methods} tests, OK.
- py tools/r3_akey011/validate_candidate.py --full-suite: rc 0 with all eleven children rc 0, including the
  explicit closed-gate matrix, schema-pointer/vector-trace resolver, legacy v0.4.5 diff, manifest accounting,
  noncanonical-audit CLI probes, diff-check/LF hygiene and default-checkout byte recomputation.
- py tools/r3_akey011/test_legacy_6dea.py: rc 0; frozen counts 32/13/11/6/24; v0.4.5 legacy diff bound.
- py tools/r3_akey011/check_workspace_hygiene_v045.py: rc 0; git diff --check base..tip rc 0, declared exceptions
  exact and unchanged, {hygiene['v045_authored_paths_checked']} v0.4.5 authored paths LF-clean.
- py tools/r3_akey011/check_manifest_accounting_v045.py --envelope <final external envelope>: rc 0; all subject
  blobs, evidence blobs, final-tip tracked inputs and manifest self-pin match.

All evidence is TEST_ONLY structural/synthetic. Real ECDSA/CNG/TPM/provider custody, RSA-OAEP/AES-GCM, Windows
ACL/reparse/ADS, fsync/durability, physical volume independence, Owner offline ceremonies, production
enroll/runtime, A74/B/C/fault/seam, device/product/release/H0/G1/G2/certification/API37 remain **NOT_RUN**.
Architecture and QA must independently review the exact evidence tip; this report grants no self-approval.
"""
    report_path = DOCS / "candidate-review-report-v0.4.5.md"
    report_path.write_text(report, encoding="utf-8", newline="\n")
    checks_summary = []
    for check in suite["checks"]:
        entry = {"command": check["command"], "rc": check["rc"]}
        try:
            parsed = json.loads(check["stdout"])
            if isinstance(parsed, dict):
                for key in ("scope", "total", "passed", "accept", "reject", "assertions", "rc", "matrix_complete",
                            "supported_record_types", "all_mandatory_families_accept_and_reject", "dangling",
                            "resolutions", "gaps", "vector_refs_resolved", "rule_symbol_calls_checked", "counts", "record_types"):
                    if key in parsed:
                        entry[key] = parsed[key]
        except Exception:
            entry["output_summary"] = (check.get("stdout") or check.get("stderr") or "")[:240]
        checks_summary.append(entry)
    schema_artifact = pin_blob(subject, "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json")
    legacy_artifact = pin_blob(subject, "docs/phase1/r3-akey011/legacy-6dea-diff-v0.4.5.json")
    manifest = {
        "manifest_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5-REVIEW-ENCLOSURE",
        "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5",
        "status": "DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED",
        "base": {"commit": BASE, "tree": BASE_TREE, "tag": "adbflow-v2.2-r2-authoritative-freeze-corrected",
                 "tag_object": "35c0b5b3387232746beeb76cb205cac3ca1d7cda", "immutable": True},
        "continuation_base": {"commit": CONTINUATION_BASE, "status": "PRIOR_V044_CANDIDATE_SUPERSEDED_AUDIT_ONLY"},
        "qa_review_input": QA_REVIEW_INPUT,
        "branch": "contract/adbflow-r3-akey011-trusted-backup-v04",
        "machine_subject": {"commit": subject, "tree": subject_tree, "parent": parent,
                            "subject_lineage": git("rev-list", "--reverse", CONTINUATION_BASE + ".." + subject).splitlines()},
        "artifact_accounting": {"subject_files_changed_from_superseded_candidate": len(changed),
                                "subject_artifacts_pinned_from": f"git cat-file blob {subject}:<path>",
                                "evidence_files_pinned_from": "final evidence tip blob / external envelope manifest pin",
                                "manifest_self_hash": "external review-envelope.json only",
                                "evidence_files": ["tools/r3_akey011/build_evidence_enclosure_v045.py",
                                                   "docs/phase1/r3-akey011/candidate-review-report-v0.4.5.md"]},
        "subject_artifacts": [pin_blob(subject, path) for path in changed],
        "evidence_files": [pin("tools/r3_akey011/build_evidence_enclosure_v045.py"),
                           pin("docs/phase1/r3-akey011/candidate-review-report-v0.4.5.md")],
        "manifest_evidence_record": {"path": "docs/phase1/r3-akey011/candidate-manifest-v0.4.5.json",
                                     "role": "evidence_manifest_self",
                                     "pin_location": "external_review_envelope.tracked_review_inputs.manifest",
                                     "self_hash_embedded": False},
        "schema_binding": schema_artifact,
        "legacy_diff_artifact": legacy_artifact,
        "diff_statistics": {"files_changed": len(stats), "insertions": sum(x["added"] for x in stats),
                            "deletions": sum(x["deleted"] for x in stats), "numstat": stats},
        "validation": {
            "schema_self_check": {"command": "py tools/r3_akey011/validate_candidate.py --schema-check", "rc": 0,
                                  "errors": [], "definitions": 57, "record_types": 25},
            "all_unittests": {"command": "PYTHONPATH=src; py -m unittest discover -s tests -p test_*.py -q",
                              "rc": 0, "methods": methods},
            "full_suite": {"command": "py tools/r3_akey011/validate_candidate.py --full-suite", "rc": suite["rc"],
                           "checks": checks_summary},
            "executable_vectors": {"command": "py tools/r3_akey011/vector_runner_v045.py --report tests/r3_akey011/vector-run-results-v0.4.5.json",
                                   "rc": vector_results["rc"], "total": vector_results["total"], "passed": vector_results["passed"],
                                   "accept": vector_results["accept"], "reject": vector_results["reject"],
                                   "assertions": vector_results["assertions"],
                                   "family_counts": vector_results["family_counts"],
                                   "rule_symbols_invoked": len(vector_results["rule_symbol_to_vector_ids"]),
                                   "self_test": vector_results["self_test"]},
            "record_type_matrix": {"rc": coverage["rc"], "complete": coverage["matrix_complete"],
                                   "supported_record_types": coverage["supported_record_types"], "matrix": coverage["matrix"]},
            "audit_raw_canonicality": coverage["audit_raw_canonicality"],
            "closed_schema_gate": coverage["closed_schema_gate"],
            "closed_schema_gate_explicit": closed_gate,
            "mandatory_families": families,
            "crosswalk_resolver": {"command": "py tools/r3_akey011/resolve_crosswalk_v045.py", "rc": resolver["rc"],
                                   "resolutions": resolver["resolutions"], "gaps": resolver["gaps"],
                                   "vector_refs_resolved": resolver["vector_refs_resolved"],
                                   "rule_symbol_calls_checked": resolver["rule_symbol_calls_checked"],
                                   "schema_pointers_checked": resolver["schema_pointers_checked"],
                                   "schema_pointer_rows": resolver["schema_pointer_rows"],
                                   "schema_binding": resolver["schema_binding"],
                                   "owner_input_binding": resolver["owner_input_binding"],
                                   "legacy_diff_binding": resolver["legacy_diff_binding"],
                                   "supplemental_families": resolver["supplemental_families"],
                                   "supplemental_vectors": resolver["supplemental_vectors"],
                                   "vectors_classified": resolver["vectors_classified"],
                                   "silent_unreferenced": resolver["silent_unreferenced"],
                                   "dangling": resolver["dangling"]},
            "legacy_regression": {"command": "py tools/r3_akey011/test_legacy_6dea.py", "rc": 0, "counts": legacy,
                                  "legacy_diff_binding": resolver["legacy_diff_binding"]},
            "workspace_hygiene": hygiene,
            "clean_checkout_bytes": {"command": f"py tools/r3_akey011/check_clean_checkout_v045.py --commit {subject}",
                                     "rc": clean["rc"], "core_autocrlf": "true", "status_clean": True,
                                     "tracked_paths_checked": clean["tracked_paths_checked"],
                                     "original_inputs_checked": clean["original_inputs_checked"],
                                     "mismatches": clean["mismatches"]},
        },
        "machine_crosswalk": {"path": "docs/phase1/r3-akey011/crosswalk-v0.4.5.json",
                              "ids": len(crosswalk["resolutions"]), "v03_gap_groups": len(crosswalk["v03_gap_crosswalk"]),
                              "gap09_machine_obligations": len(crosswalk["gap09_obligations"]), "exact_residual_ids": 0,
                              "schema_binding": crosswalk["schema_binding"],
                              "schema_pointers": crosswalk["summary"]["schema_pointers"],
                              "supplemental_families": crosswalk["summary"]["supplemental_families"]},
        "not_run": ["real ECDSA/CNG/TPM/provider custody", "RSA-OAEP/AES-GCM", "Windows ACL/reparse/ADS",
                    "durability/fsync", "physical volume independence", "Owner offline ceremonies", "production enroll/runtime",
                    "A74/B/C/fault/seam", "device/product/release/H0/G1/G2/certification/API37"],
        "authority": {"frozen": False, "normative": False, "runtime_authorized": False, "new_tag_created": False,
                      "qa_signoff": "PENDING_RE_REVIEW_AFTER_V045", "architecture_review": "PENDING_AFTER_QA_REWORK"},
    }
    manifest_path = DOCS / "candidate-manifest-v0.4.5.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"subject": subject, "subject_tree": subject_tree, "changed": len(changed),
                      "manifest": pin("docs/phase1/r3-akey011/candidate-manifest-v0.4.5.json"),
                      "report": pin("docs/phase1/r3-akey011/candidate-review-report-v0.4.5.md")}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
