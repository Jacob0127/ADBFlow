#!/usr/bin/env python3
"""CLI for the standard-library candidate validator; TEST_ONLY."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from adbflow.r3_akey011.canonical import ValidationFailure, canonical_v1_bytes, parse_json
from adbflow.r3_akey011.schema import SchemaChecker, load_bundle
from adbflow.r3_akey011.validator import validate_canonical_raw, validate_record

def main() -> int:
    ap=argparse.ArgumentParser(); ap.add_argument("--record-file"); ap.add_argument("--record-type"); ap.add_argument("--schema-check",action="store_true")
    args=ap.parse_args()
    try:
        if args.schema_check:
            errs=SchemaChecker(load_bundle()).check_bundle()
            if errs: raise ValidationFailure("SCHEMA_BUNDLE_INVALID","; ".join(errs))
        if args.record_file:
            if not args.record_type: ap.error("--record-type required with --record-file")
            raw=Path(args.record_file).read_bytes(); record=validate_canonical_raw(raw,args.record_type)
            if canonical_v1_bytes(record)!=raw: raise ValidationFailure("CANONICAL_V1_MISMATCH","raw")
        print(json.dumps({"status":"PASS","scope":"TEST_ONLY_STRUCTURAL_RULE_VALIDATION","real_crypto_runtime":"NOT_RUN"}))
        return 0
    except (ValidationFailure,OSError,KeyError) as exc:
        print(json.dumps({"status":"FAIL","error":str(exc),"scope":"TEST_ONLY"})); return 30
if __name__=="__main__": raise SystemExit(main())
