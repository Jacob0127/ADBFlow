#!/usr/bin/env python3
"""Check LF-only v0.4.5 authored artifacts, declared legacy exceptions, and git diff --check."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "6dea75f225b86252130b02be914828727a85187a"
PRIOR_V044 = "528b2665b9ec49881ccd105838a4e1c96b696a14"
CANDIDATE_PREFIXES = ("docs/phase1/r3-akey011/", "src/adbflow/r3_akey011/", "tests/r3_akey011/", "tools/r3_akey011/")
ALLOWED_EXCEPTIONS = {
    "docs/phase1/r3-akey011/inputs/v04-main-draft.md",
    "docs/phase1/r3-akey011/inputs/v04-manifest.json",
    "docs/phase1/r3-akey011/inputs/v04-matrix.json",
    "docs/phase1/r3-akey011/inputs/v04-cover.md",
    "docs/phase1/r3-akey011/inputs/v04-metadata-correction.md",
    "docs/phase1/r3-akey011/inputs/qa-v04-feedback.json",
    "docs/phase1/r3-akey011/inputs/qa-v04-vectors.json",
    "docs/phase1/r3-akey011/inputs/qa-v04-oracle.py",
    "docs/phase1/r3-akey011/inputs/qa-v04-review.md",
    "docs/phase1/r3-akey011/candidate-manifest-v0.4.2.json",
    "docs/phase1/r3-akey011/candidate-review-report-v0.4.2.md",
    "docs/phase1/r3-akey011/candidate-review-report.md",
    "docs/phase1/r3-akey011/contract-candidate-v0.4.3.md",
    "docs/phase1/r3-akey011/contract-candidate-v0.4.4.md",
    "docs/phase1/r3-akey011/legacy-6dea-diff-v0.4.1.json",
    "src/adbflow/r3_akey011/__init__.py",
    "src/adbflow/r3_akey011/canonical.py",
    "src/adbflow/r3_akey011/synthetic.py",
    "tests/r3_akey011/vector-run-results-v0.4.1.json",
    "tests/r3_akey011/vector-run-results-v0.4.2.json",
    "tools/r3_akey011/build_evidence_enclosure.py",
}
ORIGINAL_INPUTS = {
    "docs/phase1/r3-akey011/inputs/v04-main-draft.md": "67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5",
    "docs/phase1/r3-akey011/inputs/v04-matrix.json": "21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17",
    "docs/phase1/r3-akey011/inputs/v04-cover.md": "6a6fab3c09aa9fb8161223a7a8ef00d4dd66a5528b32e179b2d5d01f6e82dde0",
    "docs/phase1/r3-akey011/inputs/v04-metadata-correction.md": "81f523d4f8b8554c318d37405e551981196ab8dac5a8c1384b7df81ff060f82d",
    "docs/phase1/r3-akey011/inputs/v04-manifest.json": "29710ab8e27fcc86074c7dd9cebd0b992769338c29732ab3d3e1668316421418",
    "docs/phase1/r3-akey011/inputs/qa-v04-feedback.json": "a9384bbe82566b3c719ac41737f3c79def69317d44fc1b559aa5522a142d29df",
    "docs/phase1/r3-akey011/inputs/qa-v04-vectors.json": "c7af1525596549ff2f3be05e202e1ce766dfa6be80c27c80bb0b7af619405508",
    "docs/phase1/r3-akey011/inputs/qa-v04-oracle.py": "9af0c6c520c166e577580d179f91fd2bf5a73ea15fb970de9ba1bf479594933e",
    "docs/phase1/r3-akey011/inputs/qa-v04-review.md": "11bfcd2f0d965fd3a2de0deb5175c30f666f1b7fbe19e799c1e05645183a4994",
}

def git(*args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True)

def main() -> int:
    errors: list[str] = []
    diff = git("diff", "--check", f"{BASE}..HEAD")
    diagnostics = (diff.stdout + diff.stderr).decode("utf-8", errors="replace").splitlines()
    if diff.returncode != 0:
        errors.append(f"git diff --check base..HEAD rc={diff.returncode}")
    diff_new = git("diff", "--check", f"{PRIOR_V044}..HEAD")
    if diff_new.returncode != 0:
        errors.append(f"git diff --check v0.4.4..HEAD rc={diff_new.returncode}")
    attr = git("cat-file", "blob", "HEAD:.gitattributes")
    declared = set()
    if attr.returncode != 0:
        errors.append("root .gitattributes absent at HEAD")
    else:
        for line in attr.stdout.decode("utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            path, attributes = line.split(" ", 1)
            if attributes == "whitespace=-blank-at-eol,-blank-at-eof,-space-before-tab":
                declared.add(path)
    if declared != ALLOWED_EXCEPTIONS:
        errors.append(f"whitespace exception set mismatch: declared={sorted(declared)}")
    unchanged = git("diff", "--name-only", PRIOR_V044, "HEAD", "--", *sorted(ALLOWED_EXCEPTIONS)).stdout.decode().splitlines()
    if unchanged:
        errors.append(f"governance-exception legacy files changed: {unchanged}")
    input_rows = []
    for path, expected in ORIGINAL_INPUTS.items():
        blob = git("cat-file", "blob", f"HEAD:{path}")
        digest = hashlib.sha256(blob.stdout).hexdigest() if blob.returncode == 0 else None
        ok = digest == expected
        input_rows.append({"path": path, "bytes": len(blob.stdout), "sha256": digest, "ok": ok})
        if not ok:
            errors.append(f"original input pin mismatch: {path}")
    authored = git("diff", "--name-only", PRIOR_V044, "HEAD").stdout.decode().splitlines()
    authored = [path for path in authored if path.startswith(CANDIDATE_PREFIXES)]
    crlf: list[str] = []
    trailing: list[str] = []
    for path in authored:
        raw = git("cat-file", "blob", f"HEAD:{path}").stdout
        if b"\r" in raw:
            crlf.append(path)
        if any(line.endswith((b" ", b"\t")) for line in raw.split(b"\n")):
            trailing.append(path)
    if crlf:
        errors.append(f"v0.4.5 authored paths contain CR: {crlf}")
    if trailing:
        errors.append(f"v0.4.5 authored paths contain trailing whitespace: {trailing}")
    out = {"scope": "V045_WHITESPACE_DIFF_CHECK_AND_BYTE_GOVERNANCE",
           "base": BASE, "prior_v044": PRIOR_V044,
           "diff_check_base_tip": {"command": f"git diff --check {BASE}..HEAD", "rc": diff.returncode,
                                   "diagnostics": len(diagnostics)},
           "diff_check_v044_tip": {"rc": diff_new.returncode, "diagnostics": len((diff_new.stdout + diff_new.stderr).decode(errors="replace").splitlines())},
           "legacy_whitespace_exceptions": sorted(declared), "exceptions_unchanged_from_v044": not unchanged,
           "original_inputs": input_rows, "v045_authored_paths_checked": len(authored),
           "v045_authored_crlf_paths": crlf, "v045_authored_trailing_whitespace_paths": trailing,
           "errors": errors, "rc": 0 if not errors else 1}
    print(json.dumps(out, sort_keys=True))
    return out["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
