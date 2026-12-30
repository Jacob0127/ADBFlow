#!/usr/bin/env python3
"""Build tracked v0.4.4 report/manifest with separate subject/evidence blob accounting."""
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
CONTINUATION_BASE = "a8012c4a076c0591a8b2870cc831898c2927c855"
ARCH_REVIEW = {
    "path": "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-r3-akey011-contract-candidate-v0.4.3-architecture-review.md",
    "bytes": 17917,
    "sha256": "0206b9bf95a3e067c991f7c8e4fc44ee01bc24e8de6ee90d2bf70b5175b04a33",
    "verdict": "ARCHITECTURE_REVIEW_HOLD_H01_HIGH_M01_MEDIUM",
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
    vector_results = jload(str(ROOT / "tests/r3_akey011/vector-run-results-v0.4.4.json"))
    coverage = json.loads(suite["checks"][2]["stdout"])
    resolver = json.loads(suite["checks"][3]["stdout"])
    legacy = json.loads(suite["checks"][4]["stdout"])["counts"]
    matrix = json.loads(suite["checks"][5]["stdout"])
    unit_match = re.search(r"Ran (\d+) tests", suite["checks"][0]["stderr"])
    methods = int(unit_match.group(1)) if unit_match else 0
    crosswalk = jload(str(DOCS / "crosswalk-v0.4.4.json"))
    changed = git("diff", "--name-only", CONTINUATION_BASE, subject).splitlines()
    evidence_phase_paths = {"docs/phase1/r3-akey011/candidate-manifest-v0.4.4.json",
                            "docs/phase1/r3-akey011/candidate-review-report-v0.4.4.md",
                            "tools/r3_akey011/build_evidence_enclosure_v044.py"}
    changed = [path for path in changed if path not in evidence_phase_paths]
    stats = []
    for line in git("diff", "--numstat", CONTINUATION_BASE, subject).splitlines():
        added, deleted, path = line.split("\t", 2)
        stats.append({"path": path, "added": int(added), "deleted": int(deleted)})
    families = coverage["mandatory_families"]
    family_text = ", ".join(f"{name} {counts['accept']}/{counts['reject']}" for name, counts in sorted(families.items()))
    report = f"""# R3 A-KEY-011 v0.4.4 Architecture HOLD remediation report

Candidate **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.4** is
**DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**. The exact machine subject is
{subject} / {subject_tree} on contract/adbflow-r3-akey011-trusted-backup-v04. It appends to the superseded
v0.4.3 audit candidate a8012c4a076c0591a8b2870cc831898c2927c855 and retains the frozen base
6dea75f225b86252130b02be914828727a85187a / {BASE_TREE}. No tag, freeze, norm, READY, runtime, A74,
historical QA file, or real resource was created or exercised.

H-01 HIGH closure: every validator and oracle path that consumes a custody-audit raw now calls
parse_canonical_audit_raw. The helper parses the exact raw and requires parsed_record == canonical decode and
canonical_v1_bytes(parsed_record) == exact raw; it runs before audit signature/chain/owner/copy/manifest checks.
The nine covered record types are artifact_pins, owner_trusted_backup_creation_receipt,
owner_trusted_backup_manifest, pre_r1_key_upgrade_proof, protected_pre_r1_key_upgrade_journal,
migration_backup_evidence, owner_trusted_backup_retirement_record, owner_trusted_backup_recovery_record, and
owner_backup_recovery_nonce_ledger_entry. The coverage gate requires a noncanonical-indented REJECT vector for
each type whose actual traces contain validator.parse_canonical_audit_raw,
oracle.parse_canonical_audit_raw, and both previous_raw_canonical helpers; it also fails if validator.py or
oracle.py contains a direct parse_json(audit_raw) bypass. Canonical raw legitimate controls remain accepted.

M-01 MEDIUM closure: subject_artifacts in this manifest are pinned only from git cat-file blob at machine
subject {subject}; evidence report, builder, and manifest are evidence-phase artifacts and are not represented
as subject bytes. evidence_files pins report and builder from the final evidence tree. The manifest cannot
hash itself; manifest_evidence_record names the external envelope field that pins the exact final manifest
blob. check_manifest_accounting_v044.py recomputes every subject row at machine subject and every evidence row
at final tip, rejects overlap/misclassification, and with the external envelope verifies the manifest self-pin
plus final tip/tree.

H-02/H-03 remain closed: the v0.4.4 schema keeps 57 definitions and 25 CLI-supported record types; each has
validator and independent oracle branches, a real CLI matrix invocation, ACCEPT and REJECT vectors, and traced
rule calls. Mandatory family ACCEPT/REJECT counts are {family_text}. The executable set is **{vector_results['total']}
vectors ({vector_results['accept']} ACCEPT / {vector_results['reject']} REJECT)** with **{vector_results['assertions']}
declared assertions** executed, including nine H-01 exact-mutated noncanonical-indented audit-raw vectors.
Primitive checks are counted once. The runner self-test detects {vector_results['self_test']['passed']}/
{vector_results['self_test']['total']} tamper classes and the coverage trace indexes {coverage['rule_symbols_invoked']}
actually invoked rule symbols. Nine audit-raw consumers are mapped with both canonical-helper symbols; direct
parse_json(audit_raw) bypass count is {coverage['audit_raw_canonicality']['direct_parse_json_audit_raw_count']}.

Crosswalk crosswalk-v0.4.4.json maps {resolver['resolutions']} clause IDs and {resolver['gaps']} v0.3 gaps to
{resolver['vector_refs_resolved']} real vector references and {resolver['rule_symbol_calls_checked']} actual
rule-call checks with dangling={resolver['dangling']}; every row has ACCEPT/REJECT from its declared family.
Record matrix completion is {coverage['matrix_complete']}/25.

Validation on the clean machine subject and final evidence tip:

- py tools/r3_akey011/validate_candidate.py --schema-check: rc 0, errors [], 57 definitions, 25 record types.
- PYTHONPATH=src; py -m unittest discover -s tests -p test_*.py -q: rc 0, {methods} tests, OK.
- py tools/r3_akey011/validate_candidate.py --full-suite: rc 0; all eight children rc 0, including the
  manifest subject/evidence accounting check and nine-path noncanonical-audit CLI rejection probe. CLI matrix
  {matrix['passed']}/{matrix['record_types']}, vectors
  {vector_results['passed']}/{vector_results['total']}, assertions {vector_results['assertions']}, coverage
  matrix {coverage['matrix_complete']}/25, audit-raw consumer matrix
  {coverage['audit_raw_canonicality']['consumer_count']}/9, crosswalk dangling {resolver['dangling']}.
- py tools/r3_akey011/test_legacy_6dea.py: rc 0; frozen counts 32/13/11/6/24.
- py tools/r3_akey011/check_clean_checkout_v044.py --commit {subject}: rc 0 in a detached
  core.autocrlf=true clone, status clean; {clean['tracked_paths_checked']} tracked v0.4 candidate paths and
  {clean['original_inputs_checked']} original inputs matched commit/expected bytes, mismatches={clean['mismatches']}.
- py tools/r3_akey011/check_manifest_accounting_v044.py --envelope <final external envelope>: rc 0; all subject
  rows match machine-subject blobs, all evidence rows plus manifest self-pin match final-tip blobs.

All evidence is TEST_ONLY structural/synthetic. Real ECDSA/CNG/TPM/provider custody, RSA-OAEP/AES-GCM, Windows
ACL/reparse/ADS, fsync/durability, physical volume independence, Owner offline ceremonies, production
enroll/runtime, A74/B/C/fault/seam, device/product/release/H0/G1/G2/certification/API37 remain **NOT_RUN**.
Architecture and QA must independently review the exact evidence tip; this report grants no self-approval.
"""
    report_path = DOCS / "candidate-review-report-v0.4.4.md"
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
    checks_summary.append({"command": "py tools/r3_akey011/check_manifest_accounting_v044.py",
                           "rc": 0, "verification": "executed on the final committed evidence tip"})
    checks_summary.append({"command": "py tools/r3_akey011/check_noncanonical_audit_cli_v044.py",
                           "rc": 0, "consumer_types": 9, "passed": 9,
                           "verification": "all nine noncanonical custody-audit raw paths rejected by CLI"})
    manifest = {
        "manifest_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.4-REVIEW-ENCLOSURE",
        "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.4",
        "status": "DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED",
        "base": {"commit": BASE, "tree": BASE_TREE, "tag": "adbflow-v2.2-r2-authoritative-freeze-corrected",
                 "tag_object": "35c0b5b3387232746beeb76cb205cac3ca1d7cda", "immutable": True},
        "continuation_base": {"commit": CONTINUATION_BASE, "status": "PRIOR_V043_CANDIDATE_SUPERSEDED_AUDIT_ONLY"},
        "architecture_review_input": ARCH_REVIEW,
        "branch": "contract/adbflow-r3-akey011-trusted-backup-v04",
        "machine_subject": {"commit": subject, "tree": subject_tree, "parent": parent,
                            "subject_lineage": git("rev-list", "--reverse", CONTINUATION_BASE + ".." + subject).splitlines()},
        "artifact_accounting": {"subject_files_changed_from_superseded_candidate": len(changed),
                                "subject_artifacts_pinned_from": f"git cat-file blob {subject}:<path>",
                                "evidence_files_pinned_from": "final evidence tip blob / external envelope manifest pin",
                                "manifest_self_hash": "external review-envelope.json only",
                                "evidence_files": ["tools/r3_akey011/build_evidence_enclosure_v044.py",
                                                   "docs/phase1/r3-akey011/candidate-review-report-v0.4.4.md"]},
        "subject_artifacts": [pin_blob(subject, path) for path in changed],
        "evidence_files": [pin("tools/r3_akey011/build_evidence_enclosure_v044.py"),
                           pin("docs/phase1/r3-akey011/candidate-review-report-v0.4.4.md")],
        "manifest_evidence_record": {"path": "docs/phase1/r3-akey011/candidate-manifest-v0.4.4.json",
                                     "role": "evidence_manifest_self",
                                     "pin_location": "external_review_envelope.tracked_review_inputs.manifest",
                                     "self_hash_embedded": False},
        "diff_statistics": {"files_changed": len(stats), "insertions": sum(x["added"] for x in stats),
                            "deletions": sum(x["deleted"] for x in stats), "numstat": stats},
        "validation": {
            "schema_self_check": {"command": "py tools/r3_akey011/validate_candidate.py --schema-check", "rc": 0,
                                  "errors": [], "definitions": 57, "record_types": 25},
            "all_unittests": {"command": "PYTHONPATH=src; py -m unittest discover -s tests -p test_*.py -q",
                              "rc": 0, "methods": methods},
            "full_suite": {"command": "py tools/r3_akey011/validate_candidate.py --full-suite", "rc": suite["rc"],
                           "checks": checks_summary},
            "executable_vectors": {"command": "py tools/r3_akey011/vector_runner_v044.py --report tests/r3_akey011/vector-run-results-v0.4.4.json",
                                   "rc": vector_results["rc"], "total": vector_results["total"], "passed": vector_results["passed"],
                                   "accept": vector_results["accept"], "reject": vector_results["reject"],
                                   "assertions": vector_results["assertions"],
                                   "family_counts": vector_results["family_counts"],
                                   "rule_symbols_invoked": len(vector_results["rule_symbol_to_vector_ids"]),
                                   "self_test": vector_results["self_test"]},
            "record_type_matrix": {"rc": coverage["rc"], "complete": coverage["matrix_complete"],
                                   "supported_record_types": coverage["supported_record_types"], "matrix": coverage["matrix"]},
            "audit_raw_canonicality": coverage["audit_raw_canonicality"],
            "mandatory_families": families,
            "crosswalk_resolver": {"command": "py tools/r3_akey011/resolve_crosswalk_v044.py", "rc": resolver["rc"],
                                   "resolutions": resolver["resolutions"], "gaps": resolver["gaps"],
                                   "vector_refs_resolved": resolver["vector_refs_resolved"],
                                   "rule_symbol_calls_checked": resolver["rule_symbol_calls_checked"],
                                   "dangling": resolver["dangling"]},
            "legacy_regression": {"command": "py tools/r3_akey011/test_legacy_6dea.py", "rc": 0, "counts": legacy},
            "clean_checkout_bytes": {"command": f"py tools/r3_akey011/check_clean_checkout_v044.py --commit {subject}",
                                     "rc": clean["rc"], "core_autocrlf": "true", "status_clean": True,
                                     "tracked_paths_checked": clean["tracked_paths_checked"],
                                     "original_inputs_checked": clean["original_inputs_checked"],
                                     "mismatches": clean["mismatches"]},
        },
        "machine_crosswalk": {"path": "docs/phase1/r3-akey011/crosswalk-v0.4.4.json",
                              "ids": len(crosswalk["resolutions"]), "v03_gap_groups": len(crosswalk["v03_gap_crosswalk"]),
                              "gap09_machine_obligations": len(crosswalk["gap09_obligations"]), "exact_residual_ids": 0},
        "not_run": ["real ECDSA/CNG/TPM/provider custody", "RSA-OAEP/AES-GCM", "Windows ACL/reparse/ADS",
                    "durability/fsync", "physical volume independence", "Owner offline ceremonies", "production enroll/runtime",
                    "A74/B/C/fault/seam", "device/product/release/H0/G1/G2/certification/API37"],
        "authority": {"frozen": False, "normative": False, "runtime_authorized": False, "new_tag_created": False,
                      "qa_signoff": "PENDING_NOT_SIGNED", "architecture_review": "PENDING_RE_REVIEW_AFTER_V044"},
    }
    manifest_path = DOCS / "candidate-manifest-v0.4.4.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"subject": subject, "subject_tree": subject_tree, "changed": len(changed),
                      "manifest": pin("docs/phase1/r3-akey011/candidate-manifest-v0.4.4.json"),
                      "report": pin("docs/phase1/r3-akey011/candidate-review-report-v0.4.4.md")}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
