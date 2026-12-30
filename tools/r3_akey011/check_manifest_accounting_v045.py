#!/usr/bin/env python3
"""Verify v0.4.5 subject/evidence blob pins without mixing commits."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "docs/phase1/r3-akey011/candidate-manifest-v0.4.5.json"
REPORT = "docs/phase1/r3-akey011/candidate-review-report-v0.4.5.md"
BUILDER = "tools/r3_akey011/build_evidence_enclosure_v045.py"
ENVELOPE = Path.home() / ".orca/bots/bot-2/reports/adbflow-r3-akey011-contract-candidate-v0.4.5-review-envelope.json"

def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)

def rev(name: str) -> str:
    return git("rev-parse", name).decode().strip()

def blob(commit: str, path: str) -> bytes:
    return git("cat-file", "blob", f"{commit}:{path}")

def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--final-tip", default="HEAD")
    ap.add_argument("--envelope", type=Path)
    args = ap.parse_args(argv)
    errors: list[str] = []
    final_commit = rev(args.final_tip); final_tree = rev(args.final_tip + "^{tree}")
    try:
        manifest_raw = blob(final_commit, MANIFEST)
    except subprocess.CalledProcessError:
        print(json.dumps({"scope": "V045_MANIFEST_SUBJECT_EVIDENCE_BLOB_ACCOUNTING", "errors": ["manifest absent at final tip"], "rc": 1}))
        return 1
    manifest = json.loads(manifest_raw.decode("utf-8"))
    subject = manifest.get("machine_subject", {}).get("commit")
    subject_tree = manifest.get("machine_subject", {}).get("tree")
    if subject is None or rev(subject) != subject or rev(subject + "^{tree}") != subject_tree:
        errors.append("machine_subject commit/tree mismatch")
    lineage = subprocess.run(["git", "merge-base", "--is-ancestor", subject or "", final_commit], cwd=ROOT)
    if lineage.returncode != 0:
        errors.append("machine subject is not an ancestor of final tip")
    subject_rows = manifest.get("subject_artifacts", [])
    subject_paths = set()
    subject_results = []
    evidence_roles = {MANIFEST, REPORT, BUILDER}
    for row in subject_rows:
        path = row["path"]
        subject_paths.add(path)
        try:
            raw = blob(subject, path)
            match = len(raw) == row.get("bytes") and sha(raw) == row.get("sha256")
        except subprocess.CalledProcessError:
            match = False
        if path in evidence_roles:
            errors.append(f"evidence-phase path misclassified as subject artifact: {path}")
        if not match:
            errors.append(f"subject artifact blob pin mismatch: {path}")
        subject_results.append({"path": path, "match_at_machine_subject": match})
    if len(subject_paths) != len(subject_rows):
        errors.append("duplicate subject artifact path")
    evidence_rows = manifest.get("evidence_files", [])
    evidence_paths = set()
    evidence_results = []
    required_evidence = {REPORT, BUILDER}
    for row in evidence_rows:
        path = row["path"]
        evidence_paths.add(path)
        try:
            raw = blob(final_commit, path)
            match = len(raw) == row.get("bytes") and sha(raw) == row.get("sha256")
        except subprocess.CalledProcessError:
            match = False
        if not match:
            errors.append(f"evidence artifact final-tip blob pin mismatch: {path}")
        evidence_results.append({"path": path, "match_at_final_tip": match})
    if evidence_paths != required_evidence:
        errors.append(f"evidence_files must be exactly {sorted(required_evidence)}")
    if subject_paths & evidence_paths:
        errors.append("subject/evidence artifact sets overlap")
    record = manifest.get("manifest_evidence_record", {})
    if record.get("path") != MANIFEST or record.get("pin_location") != "external_review_envelope.tracked_review_inputs.manifest":
        errors.append("manifest self-pin location record invalid")
    envelope_path = args.envelope or ENVELOPE
    envelope_check = {"path": str(envelope_path), "present": False, "manifest_self_pin_match": False}
    if envelope_path.exists():
        envelope = json.loads(envelope_path.read_text(encoding="utf-8"))
        pin = envelope.get("tracked_review_inputs", {}).get("manifest", {})
        tip = envelope.get("final_tip", {})
        envelope_check["present"] = True
        envelope_check["final_tip_match"] = tip.get("commit") == final_commit and tip.get("tree") == final_tree
        envelope_check["manifest_self_pin_match"] = (pin.get("path") == MANIFEST and pin.get("bytes") == len(manifest_raw)
                                                     and pin.get("sha256") == sha(manifest_raw))
        if not envelope_check["final_tip_match"]:
            errors.append("external envelope final tip/tree mismatch")
        if not envelope_check["manifest_self_pin_match"]:
            errors.append("external envelope manifest self-pin mismatch")
        expected_inputs = {
            "manifest": MANIFEST, "report": REPORT, "builder": BUILDER,
            "schema": "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json",
            "contract": "docs/phase1/r3-akey011/contract-candidate-v0.4.5.md",
            "crosswalk": "docs/phase1/r3-akey011/crosswalk-v0.4.5.json",
            "vectors": "tests/r3_akey011/vectors-v0.4.5.json",
            "vector_results": "tests/r3_akey011/vector-run-results-v0.4.5.json",
            "legacy_diff": "docs/phase1/r3-akey011/legacy-6dea-diff-v0.4.5.json",
        }
        matched_inputs = {}
        for key, path in expected_inputs.items():
            candidate_pin = envelope.get("tracked_review_inputs", {}).get(key, {})
            try:
                raw = blob(final_commit, path)
                matched_inputs[key] = (candidate_pin.get("path") == path and candidate_pin.get("bytes") == len(raw)
                                       and candidate_pin.get("sha256") == sha(raw))
            except subprocess.CalledProcessError:
                matched_inputs[key] = False
            if not matched_inputs[key]:
                errors.append(f"external envelope tracked input mismatch: {key}")
        envelope_check["tracked_review_inputs_match"] = matched_inputs
    elif args.envelope is not None:
        errors.append("explicit envelope path absent")
    out = {"scope": "V045_MANIFEST_SUBJECT_EVIDENCE_BLOB_ACCOUNTING",
           "final_tip": {"commit": final_commit, "tree": final_tree},
           "machine_subject": {"commit": subject, "tree": subject_tree},
           "manifest_blob": {"path": MANIFEST, "bytes": len(manifest_raw), "sha256": sha(manifest_raw)},
           "subject_artifacts_checked": len(subject_rows), "subject_artifacts": subject_results,
           "evidence_files_checked": len(evidence_rows), "evidence_files": evidence_results,
           "manifest_evidence_record": record, "envelope_self_pin": envelope_check,
           "errors": errors, "rc": 0 if not errors else 1}
    print(json.dumps(out, sort_keys=True))
    return out["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
