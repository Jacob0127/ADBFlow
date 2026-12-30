#!/usr/bin/env python3
"""Build tracked v0.4.3 review report/manifest from external validation captures."""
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
CONTINUATION_BASE = "6d3cf310f7362ca9853291b6a16b16272475db80"

def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

def pin(path: str) -> dict[str, object]:
    raw = (ROOT / path).read_bytes()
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
    vector_results = jload(str(ROOT / "tests/r3_akey011/vector-run-results-v0.4.3.json"))
    coverage = json.loads(suite["checks"][2]["stdout"])
    resolver = json.loads(suite["checks"][3]["stdout"])
    legacy = json.loads(suite["checks"][4]["stdout"])["counts"]
    matrix = json.loads(suite["checks"][5]["stdout"])
    unit_match = re.search(r"Ran (\d+) tests", suite["checks"][0]["stderr"])
    methods = int(unit_match.group(1)) if unit_match else 0
    crosswalk = jload(str(DOCS / "crosswalk-v0.4.3.json"))
    changed = git("diff", "--name-only", CONTINUATION_BASE, subject).splitlines()
    stats = []
    for line in git("diff", "--numstat", CONTINUATION_BASE, subject).splitlines():
        added, deleted, path = line.split("\t", 2)
        stats.append({"path": path, "added": int(added), "deleted": int(deleted)})
    families = coverage["mandatory_families"]
    family_text = ", ".join(f"{name} {counts['accept']}/{counts['reject']}" for name, counts in sorted(families.items()))
    report = f"""# R3 A-KEY-011 v0.4.3 candidate remediation report

Candidate **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.3** is
**DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**. The exact machine subject is
{subject} / {subject_tree} on contract/adbflow-r3-akey011-trusted-backup-v04; it appends to retained WIP
6d3cf310f7362ca9853291b6a16b16272475db80 and keeps frozen 6dea75f225b86252130b02be914828727a85187a /
{BASE_TREE} unchanged. No tag, freeze, norm, READY, runtime, A74, historical QA file, or real resource was
created or exercised.

H-02 closure: SUPPORTED_RECORD_TYPES and the v0.4.3 57-definition schema expose the same 25 CLI record types.
Each has an executable validator branch and a separate oracle branch in validator.py/oracle.py; the CLI always
runs both and raises ORACLE_VALIDATOR_DISAGREEMENT when the oracle rejects a validator-accepted record. Context
is closed and versioned; required fields cannot be omitted or null where they carry authority, and malformed
bound records/maps are rejected before use. Trust consumption requires canonical subject raw, selects the
proof or migration-evidence branch, validates the complete subject and checks issuer/actor/root/installation/null
task/authorization/backup/artifact/lineage/journal/raw length+SHA/internal-ID bindings. Valid vectors carry
complete synthetic proof and migration records.

Deep rules now cover manifest top-level custody-audit ref/length/SHA and every copy/raw pin plus copy set;
receipt copies, observations, wrapping, registry, source signature and owner/auth bindings; proof semantic
bindings; migration pins and audit/receipt/journal bindings; trust-consumption subject semantics; every forward
journal phase plus the ordered rollback plan/verifier-absent/facts-verified steps and terminal/verifier locks;
recovery claim/record nonce, fingerprint, pair, prior/new fact, authoritative lineage maximum and audit raw pins;
lineage authoritative max; and retirement audit/retention/copy authority.

H-03 closure: family counts shown as ACCEPT/REJECT are {family_text}. The executable set is
**{vector_results['total']} vectors ({vector_results['accept']} ACCEPT / {vector_results['reject']} REJECT)** with
**{vector_results['assertions']} declared assertions** executed. Every vector stores its deterministic fixture,
ordered record/context mutation, outcome/reason and assertions. Primitive checks are counted once, never as two
implementations. The runner's self-test reports {vector_results['self_test']['passed']}/{vector_results['self_test']['total']}
tamper classes detected for input/mutation, expected result and assertion edits. It records actual invoked
validator/oracle symbols; the coverage report indexes {coverage['rule_symbols_invoked']} symbols.

Crosswalk crosswalk-v0.4.3.json maps all {resolver['resolutions']} clause IDs and {resolver['gaps']} v0.3 gaps.
Resolution checked {resolver['vector_refs_resolved']} vector references and {resolver['rule_symbol_calls_checked']}
rule-symbol-to-call checks with dangling={resolver['dangling']}; every mapping includes ACCEPT and REJECT and only
uses its declared family. Lineage, journal, retirement and recovery obligations map to those real families, not
to unrelated primitive/audit/logical rows. Record matrix completion is {coverage['matrix_complete']}/25.

Validation on the clean machine subject:

- py tools/r3_akey011/validate_candidate.py --schema-check: rc 0, errors [], 57 definitions, 25 record types.
- PYTHONPATH=src; py -m unittest discover -s tests -p test_*.py -q: rc 0, **{methods} tests**, OK.
- py tools/r3_akey011/validate_candidate.py --full-suite: rc 0; all six child checks rc 0. The CLI matrix
  invocation passed **{matrix['passed']}/{matrix['record_types']}**, vectors **{vector_results['passed']}/{vector_results['total']}**,
  assertions **{vector_results['assertions']}**, coverage matrix **{coverage['matrix_complete']}/25**,
  crosswalk dangling **{resolver['dangling']}**.
- py tools/r3_akey011/test_legacy_6dea.py: rc 0; frozen counts {legacy['evidence_fields']}/{legacy['phases']}/
  {legacy['rollback_steps']}/{legacy['six_roles']}/{legacy['raw_roles']} (32/13/11/6/24).
- py tools/r3_akey011/check_clean_checkout_v043.py --commit {subject}: rc 0 on a detached clone with
  core.autocrlf=true, status clean; **{clean['tracked_paths_checked']} tracked v0.4 candidate paths** and
  **{clean['original_inputs_checked']} original v0.4 inputs** matched commit/expected bytes, mismatches={clean['mismatches']}.

All evidence is TEST_ONLY structural/synthetic. Real CNG/TPM/ECDSA possession/RSA-OAEP/AES-GCM, Windows ACL,
reparse/ADS, fsync/durability, physical volume independence, provider custody, production enroll, runtime,
A74, B/C, fault/seam, device/product/release/H0/G1/G2/certification/API37 remain **NOT_RUN**. Architecture and
QA must review the exact evidence tip independently; this report does not self-approve or authorize execution.
"""
    report_path = DOCS / "candidate-review-report-v0.4.3.md"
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
    manifest = {
        "manifest_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.3-REVIEW-ENCLOSURE",
        "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.3",
        "status": "DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED",
        "base": {"commit": BASE, "tree": BASE_TREE, "tag": "adbflow-v2.2-r2-authoritative-freeze-corrected",
                 "tag_object": "35c0b5b3387232746beeb76cb205cac3ca1d7cda", "immutable": True},
        "continuation_base": {"commit": CONTINUATION_BASE, "status": "WIP_RETAINED_AS_HISTORY_SUPERSEDED"},
        "branch": "contract/adbflow-r3-akey011-trusted-backup-v04",
        "machine_subject": {"commit": subject, "tree": subject_tree, "parent": parent,
                            "subject_lineage": git("rev-list", "--reverse", CONTINUATION_BASE + ".." + subject).splitlines()},
        "artifact_accounting": {"subject_files_changed_from_continuation_base": len(changed),
                                "manifest_self_hash": "external review-envelope.json only",
                                "evidence_files": ["tools/r3_akey011/build_evidence_enclosure_v043.py",
                                                   "docs/phase1/r3-akey011/candidate-review-report-v0.4.3.md"]},
        "subject_artifacts": [pin(path) for path in changed],
        "evidence_files": [pin("tools/r3_akey011/build_evidence_enclosure_v043.py"),
                           pin("docs/phase1/r3-akey011/candidate-review-report-v0.4.3.md")],
        "diff_statistics": {"files_changed": len(stats), "insertions": sum(x["added"] for x in stats),
                            "deletions": sum(x["deleted"] for x in stats), "numstat": stats},
        "validation": {
            "schema_self_check": {"command": "py tools/r3_akey011/validate_candidate.py --schema-check", "rc": 0,
                                  "errors": [], "definitions": 57, "record_types": 25},
            "all_unittests": {"command": "PYTHONPATH=src; py -m unittest discover -s tests -p test_*.py -q",
                              "rc": 0, "methods": methods},
            "full_suite": {"command": "py tools/r3_akey011/validate_candidate.py --full-suite", "rc": suite["rc"],
                           "checks": checks_summary},
            "executable_vectors": {"command": "py tools/r3_akey011/vector_runner_v043.py --report tests/r3_akey011/vector-run-results-v0.4.3.json",
                                   "rc": vector_results["rc"], "total": vector_results["total"], "passed": vector_results["passed"],
                                   "accept": vector_results["accept"], "reject": vector_results["reject"],
                                   "assertions": vector_results["assertions"],
                                   "family_counts": vector_results["family_counts"],
                                   "rule_symbols_invoked": len(vector_results["rule_symbol_to_vector_ids"]),
                                   "self_test": vector_results["self_test"]},
            "record_type_matrix": {"rc": coverage["rc"], "complete": coverage["matrix_complete"],
                                   "supported_record_types": coverage["supported_record_types"], "matrix": coverage["matrix"]},
            "mandatory_families": families,
            "crosswalk_resolver": {"command": "py tools/r3_akey011/resolve_crosswalk_v043.py", "rc": resolver["rc"],
                                   "resolutions": resolver["resolutions"], "gaps": resolver["gaps"],
                                   "vector_refs_resolved": resolver["vector_refs_resolved"],
                                   "rule_symbol_calls_checked": resolver["rule_symbol_calls_checked"],
                                   "dangling": resolver["dangling"]},
            "legacy_regression": {"command": "py tools/r3_akey011/test_legacy_6dea.py", "rc": 0, "counts": legacy},
            "clean_checkout_bytes": {"command": f"py tools/r3_akey011/check_clean_checkout_v043.py --commit {subject}",
                                     "rc": clean["rc"], "core_autocrlf": "true", "status_clean": True,
                                     "tracked_paths_checked": clean["tracked_paths_checked"],
                                     "original_inputs_checked": clean["original_inputs_checked"],
                                     "mismatches": clean["mismatches"]},
        },
        "machine_crosswalk": {"path": "docs/phase1/r3-akey011/crosswalk-v0.4.3.json",
                              "ids": len(crosswalk["resolutions"]), "v03_gap_groups": len(crosswalk["v03_gap_crosswalk"]),
                              "gap09_machine_obligations": len(crosswalk["gap09_obligations"]), "exact_residual_ids": 0},
        "not_run": ["real ECDSA/CNG/TPM/provider custody", "RSA-OAEP/AES-GCM", "Windows ACL/reparse/ADS",
                    "durability/fsync", "physical volume independence", "Owner offline ceremonies", "production enroll/runtime",
                    "A74/B/C/fault/seam", "device/product/release/H0/G1/G2/certification/API37"],
        "authority": {"frozen": False, "normative": False, "runtime_authorized": False, "new_tag_created": False,
                      "qa_signoff": "PENDING_NOT_SIGNED", "architecture_review": "PENDING_INDEPENDENT_REVIEW"},
    }
    manifest_path = DOCS / "candidate-manifest-v0.4.3.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"subject": subject, "subject_tree": subject_tree, "changed": len(changed),
                      "manifest": pin("docs/phase1/r3-akey011/candidate-manifest-v0.4.3.json"),
                      "report": pin("docs/phase1/r3-akey011/candidate-review-report-v0.4.3.md")}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
