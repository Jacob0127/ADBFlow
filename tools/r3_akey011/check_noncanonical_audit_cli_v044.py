#!/usr/bin/env python3
"""Exercise the record-file CLI on all nine noncanonical custody-audit raw paths."""
from __future__ import annotations

import base64
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools/r3_akey011"))
import vector_runner_v044 as runner
from adbflow.r3_akey011.canonical import canonical_v1_bytes

def encode(value):
    if isinstance(value, bytes):
        return {"__adbflow_bytes_b64__": base64.b64encode(value).decode("ascii")}
    if isinstance(value, (tuple, list)):
        return [encode(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return [encode(item) for item in sorted(value)]
    if isinstance(value, dict):
        return {str(key): encode(item) for key, item in value.items()}
    return value

def main() -> int:
    data = json.loads((ROOT / "tests/r3_akey011/vectors-v0.4.4.json").read_text(encoding="utf-8"))
    vectors = [row for row in data["vectors"]
               if row.get("expected_reason_or_error") == "AUDIT_RAW_NOT_CANONICAL_V1"]
    rows = []
    with tempfile.TemporaryDirectory(prefix="adbflow-r3044-audit-cli-") as directory:
        base = Path(directory)
        for vector in vectors:
            record, kind, context = runner.fixture(vector["fixture"])
            record = copy.deepcopy(record)
            runner.apply_ops(record, vector["exact_mutation"], context=context, record=record)
            runner.apply_ops(context, vector.get("context_exact_mutation", []), context=context, record=record)
            record_path = base / (vector["id"] + ".record.json")
            context_path = base / (vector["id"] + ".context.json")
            record_path.write_bytes(canonical_v1_bytes(record))
            context_path.write_text(json.dumps(encode(context), sort_keys=True), encoding="utf-8")
            proc = subprocess.run([sys.executable, "tools/r3_akey011/validate_candidate.py",
                                   "--record-file", str(record_path), "--record-type", kind,
                                   "--context-file", str(context_path)], cwd=ROOT, text=True, capture_output=True)
            try:
                output = json.loads(proc.stdout)
            except Exception:
                output = {}
            passed = proc.returncode != 0 and output.get("status") == "FAIL" and "AUDIT_RAW_NOT_CANONICAL_V1" in output.get("error", "")
            rows.append({"id": vector["id"], "record_type": kind, "family": vector["family"], "rc": proc.returncode,
                         "status": output.get("status"), "error": output.get("error"), "pass": passed})
    out = {"scope": "V044_CLI_NONCANONICAL_CUSTODY_AUDIT_RAW_REJECTS", "consumer_types": len(rows),
           "passed": sum(row["pass"] for row in rows), "checks": rows, "rc": 0 if rows and all(row["pass"] for row in rows) else 1}
    print(json.dumps(out, sort_keys=True))
    return out["rc"]

if __name__ == "__main__":
    raise SystemExit(main())
