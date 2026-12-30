#!/usr/bin/env python3
"""Read-only 6dea legacy regression: 32/13/11/6/24."""
from __future__ import annotations
import json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
raw=subprocess.check_output(["git","show","6dea75f225b86252130b02be914828727a85187a:src/adbflow/contract_v2.json"],cwd=ROOT)
c=json.loads(raw)
checks={"evidence_fields":len(c["migration_backup_evidence_schema"]["required"]),"phases":len(c["legacy_migration_journal_schema"]["properties"]["phase"]["enum"]),"rollback_steps":len(c["legacy_migration_journal_schema"]["properties"]["rollback_step"]["enum"]),"six_roles":len(c["recoverable_migration_transition_policy"]["rollback"]["role_set"]),"raw_roles":len(c["raw_output_pin_schema"]["properties"]["output_role"]["enum"])}
assert checks=={"evidence_fields":32,"phases":13,"rollback_steps":11,"six_roles":6,"raw_roles":24},checks
print(json.dumps({"scope":"READONLY_FROZEN_6DEA","counts":checks,"rc":0}))
