#!/usr/bin/env python3
"""Read-only 6dea regression plus the current v0.4.5 legacy diff binding."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "6dea75f225b86252130b02be914828727a85187a"
raw = subprocess.check_output(["git", "show", f"{BASE}:src/adbflow/contract_v2.json"], cwd=ROOT)
frozen = json.loads(raw)
counts = {
    "evidence_fields": len(frozen["migration_backup_evidence_schema"]["required"]),
    "phases": len(frozen["legacy_migration_journal_schema"]["properties"]["phase"]["enum"]),
    "rollback_steps": len(frozen["legacy_migration_journal_schema"]["properties"]["rollback_step"]["enum"]),
    "six_roles": len(frozen["recoverable_migration_transition_policy"]["rollback"]["role_set"]),
    "raw_roles": len(frozen["raw_output_pin_schema"]["properties"]["output_role"]["enum"]),
}
assert counts == {"evidence_fields": 32, "phases": 13, "rollback_steps": 11, "six_roles": 6, "raw_roles": 24}, counts
diff_path = ROOT / "docs/phase1/r3-akey011/legacy-6dea-diff-v0.4.5.json"
diff_raw = diff_path.read_bytes()
diff = json.loads(diff_raw)
schema_path = ROOT / "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json"
schema_raw = schema_path.read_bytes()
assert diff["candidate_id"] == "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5"
assert diff["record_type"] == "adbflow_r3_akey011_legacy_6dea_diff_v0.4.5"
assert diff["legacy_counts"] == counts
assert diff["frozen_baseline"]["contract_sha256"] == hashlib.sha256(raw).hexdigest()
assert diff["schema_binding"] == {
    "path": "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json",
    "bytes": len(schema_raw), "sha256": hashlib.sha256(schema_raw).hexdigest()}
assert diff["r3_crosswalk"]["path"] == "docs/phase1/r3-akey011/crosswalk-v0.4.5.json"
print(json.dumps({"scope": "READONLY_FROZEN_6DEA_V045_DIFF_BOUND", "counts": counts,
                  "legacy_diff": {"path": diff_path.relative_to(ROOT).as_posix(),
                                  "bytes": len(diff_raw), "sha256": hashlib.sha256(diff_raw).hexdigest()},
                  "schema_binding": diff["schema_binding"], "rc": 0}))
