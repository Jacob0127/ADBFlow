#!/usr/bin/env python3
"""Materialize the v0.4.5 legacy-6dea diff artifact from frozen Git objects."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/phase1/r3-akey011"
BASE = "6dea75f225b86252130b02be914828727a85187a"
SOURCE = DOCS / "legacy-6dea-diff-v0.4.1.json"
SCHEMA = DOCS / "schemas/r3-akey011-v0.4.5.schema.json"
OUT = DOCS / "legacy-6dea-diff-v0.4.5.json"

def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def main() -> int:
    legacy = json.loads(SOURCE.read_text(encoding="utf-8"))
    frozen_raw = subprocess.check_output(["git", "show", f"{BASE}:src/adbflow/contract_v2.json"], cwd=ROOT)
    frozen = json.loads(frozen_raw)
    schema_raw = SCHEMA.read_bytes()
    bundle = json.loads(schema_raw)
    evidence_required = frozen["migration_backup_evidence_schema"]["required"]
    phase_enum = frozen["legacy_migration_journal_schema"]["properties"]["phase"]["enum"]
    rollback_enum = frozen["legacy_migration_journal_schema"]["properties"]["rollback_step"]["enum"]
    raw_roles = frozen["raw_output_pin_schema"]["properties"]["output_role"]["enum"]
    six_roles = list(frozen["recoverable_migration_transition_policy"]["rollback"]["role_set"])
    counts = {"evidence_fields": len(evidence_required), "phases": len(phase_enum),
              "rollback_steps": len(rollback_enum), "six_roles": len(six_roles), "raw_roles": len(raw_roles)}
    if counts != {"evidence_fields": 32, "phases": 13, "rollback_steps": 11, "six_roles": 6, "raw_roles": 24}:
        raise SystemExit(f"frozen count mismatch: {counts}")
    baseline = legacy["frozen_baseline"]
    if baseline["contract_sha256"] != sha(frozen_raw) or baseline["contract_bytes"] != len(frozen_raw):
        raise SystemExit("frozen contract baseline mismatch")
    r3_required = bundle["$defs"]["migration_backup_evidence"]["required"]
    common = ({name for name in evidence_required if name != "authorization_evidence_sha256"}
              | {"authorization_evidence_record_byte_length", "authorization_evidence_record_sha256"})
    output = dict(legacy)
    output["candidate_id"] = "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5"
    output["record_type"] = "adbflow_r3_akey011_legacy_6dea_diff_v0.4.5"
    output["status"] = "DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED"
    output["frozen_baseline"] = baseline
    output["legacy_counts"] = counts
    output["migration_backup_evidence"] = dict(legacy["migration_backup_evidence"])
    output["migration_backup_evidence"].update({
        "frozen_required_count": len(evidence_required),
        "r3_current_required_count": len(r3_required),
        "r3_added_required_fields": [name for name in r3_required if name not in common],
        "old_alias_forbidden_in_r3": ["authorization_evidence_sha256", "authorization_evidence_byte_length"],
    })
    output["schema_binding"] = {"path": "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json",
                                "bytes": len(schema_raw), "sha256": sha(schema_raw)}
    output["r3_crosswalk"] = {"path": "docs/phase1/r3-akey011/crosswalk-v0.4.5.json",
                             "clause_rows": 53, "binding_note": "Crosswalk binds this legacy diff by exact path/bytes/SHA."}
    output["verification"] = {"frozen_git_object_recomputed": True, "counts": counts,
                              "no_frozen_file_modified": True, "test_only": True}
    OUT.write_text(json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"wrote": str(OUT.relative_to(ROOT)), "bytes": OUT.stat().st_size, "sha256": sha(OUT.read_bytes()),
                      "counts": counts}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
