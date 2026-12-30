#!/usr/bin/env python3
"""Materialize the identical 57-definition closed bundle for candidate v0.4.3."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/phase1/r3-akey011/schemas"
SOURCE = DOCS / "r3-akey011-v0.4.1.schema.json"
OUT = DOCS / "r3-akey011-v0.4.3.schema.json"

bundle = json.loads(SOURCE.read_text(encoding="utf-8"))
bundle["$id"] = "https://adbflow.invalid/contracts/r3-akey011/v0.4.3/r3-akey011-v0.4.3.schema.json"
bundle["title"] = "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.3 closed machine schemas"
OUT.write_text(json.dumps(bundle, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
print(f"generated {OUT.relative_to(ROOT)} definitions={len(bundle['$defs'])}")
