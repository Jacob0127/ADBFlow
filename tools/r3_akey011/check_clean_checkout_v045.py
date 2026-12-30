#!/usr/bin/env python3
"""Recompute candidate bytes from a clean, detached core.autocrlf=true checkout."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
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

def git(*args: str, cwd: Path = ROOT, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True)

def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", default="HEAD")
    args = ap.parse_args(argv)
    commit = git("rev-parse", args.commit).stdout.decode().strip()
    tree = git("rev-parse", commit + "^{tree}").stdout.decode().strip()
    names = git("ls-tree", "-r", "--name-only", commit).stdout.decode("utf-8").splitlines()
    candidate_prefixes = ("docs/phase1/r3-akey011/", "src/adbflow/r3_akey011/", "tests/r3_akey011/", "tools/r3_akey011/")
    candidate_names = [name for name in names if name.startswith(candidate_prefixes) or name == ".gitattributes"]
    temp = Path(tempfile.mkdtemp(prefix="adbflow-r3043-clean-"))
    work = temp / "candidate"
    errors: list[str] = []
    mismatches: list[dict[str, str]] = []
    inputs: list[dict[str, object]] = []
    try:
        git("clone", "--quiet", "--no-hardlinks", "--no-checkout", str(ROOT), str(work), cwd=temp)
        git("config", "core.autocrlf", "true", cwd=work)
        git("checkout", "--quiet", "--detach", commit, cwd=work)
        status = git("status", "--porcelain", cwd=work).stdout
        if status:
            errors.append("default-autocrlf checkout is not clean")
        for name in candidate_names:
            expected = git("cat-file", "blob", f"{commit}:{name}").stdout
            actual_path = work / Path(name)
            if not actual_path.is_file():
                mismatches.append({"path": name, "error": "missing"})
                continue
            actual = actual_path.read_bytes()
            if expected != actual:
                mismatches.append({"path": name, "commit_sha256": sha(expected), "checkout_sha256": sha(actual)})
        if mismatches:
            errors.append(f"{len(mismatches)} checkout byte mismatches")
        for path, expected_hash in ORIGINAL_INPUTS.items():
            checkout = (work / Path(path)).read_bytes()
            commit_bytes = git("cat-file", "blob", f"{commit}:{path}").stdout
            digest = sha(checkout)
            ok = digest == expected_hash and checkout == commit_bytes
            inputs.append({"path": path, "bytes": len(checkout), "sha256": digest, "ok": ok})
            if not ok:
                errors.append(f"original input byte/hash mismatch: {path}")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    result = {"scope": "CLEAN_DETACHED_CHECKOUT_CORE_AUTOCRLF_TRUE_BYTE_RECOMPUTATION",
              "commit": commit, "tree": tree, "core_autocrlf": "true",
              "tracked_paths_checked": len(candidate_names), "mismatches": len(mismatches),
              "mismatch_details": mismatches[:10],
              "original_inputs": inputs, "original_inputs_checked": len(inputs),
              "errors": errors, "rc": 0 if not errors else 1}
    print(json.dumps(result, sort_keys=True))
    return result["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
