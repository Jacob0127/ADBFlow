#!/usr/bin/env python3
"""Generate the oracle's own static closed-schema gate data from candidate v0.4.5."""
from __future__ import annotations

import json
import pprint
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json"
OUT = ROOT / "src/adbflow/r3_akey011/oracle_closed_v045.py"

def main() -> int:
    bundle = json.loads(SCHEMA.read_text(encoding="utf-8"))
    shapes = {"oneOf": bundle["oneOf"], "$defs": bundle["$defs"]}
    rendered = pprint.pformat(shapes, width=120, sort_dicts=True, compact=False)
    source = '''"""Independent oracle closed-object and forbidden-key gate for v0.4.5.

This module imports neither validator.py nor schema.py.  SHAPES is static data
generated from the candidate schema, and the evaluator below is an independent
implementation used only to reject malformed r3 records before semantic oracle
branches run.
"""
from __future__ import annotations

import json
import re
from typing import Any

FORBIDDEN_R3_KEYS = frozenset({
    "authorization_evidence_byte_length",
    "authorization_evidence_sha256",
    "durable_copies",
    "automatic_recovery",
    "old_proof_reconstruction",
    "consumption_release_on_recovery",
})

SHAPES: dict[str, Any] = ''' + rendered + '''

def forbidden_keys_ok(value: Any) -> bool:
    if isinstance(value, dict):
        if set(value) & FORBIDDEN_R3_KEYS:
            return False
        return all(forbidden_keys_ok(item) for item in value.values())
    if isinstance(value, list):
        return all(forbidden_keys_ok(item) for item in value)
    return True

def _same(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    return type(left) is type(right) and left == right

def _matches_type(value: Any, name: str) -> bool:
    return {
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": type(value) is str,
        "integer": type(value) is int,
        "number": type(value) in (int, float),
        "boolean": type(value) is bool,
        "null": value is None,
    }.get(name, False)

def _unique_json_items(values: list[Any]) -> bool:
    try:
        encoded = [json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
                   for item in values]
    except (TypeError, ValueError):
        return False
    return len(set(encoded)) == len(encoded)

def _eval(value: Any, schema: Any) -> bool:
    if schema is True:
        return True
    if schema is False or not isinstance(schema, dict):
        return False
    if "$ref" in schema:
        target = schema["$ref"]
        prefix = "#/$defs/"
        if not isinstance(target, str) or not target.startswith(prefix):
            return False
        name = target[len(prefix):]
        if name not in SHAPES["$defs"] or not _eval(value, SHAPES["$defs"][name]):
            return False
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_matches_type(value, name) for name in names):
            return False
    if "const" in schema and not _same(value, schema["const"]):
        return False
    if "enum" in schema and not any(_same(value, candidate) for candidate in schema["enum"]):
        return False
    if isinstance(value, str):
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            return False
        if "minLength" in schema and len(value) < schema["minLength"]:
            return False
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            return False
    if type(value) in (int, float):
        if "minimum" in schema and value < schema["minimum"]:
            return False
        if "maximum" in schema and value > schema["maximum"]:
            return False
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            return False
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            return False
        if schema.get("uniqueItems") is True and not _unique_json_items(value):
            return False
        if "items" in schema and not all(_eval(item, schema["items"]) for item in value):
            return False
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        if any(key not in value for key in schema.get("required", [])):
            return False
        for key, item in value.items():
            if key in properties:
                if not _eval(item, properties[key]):
                    return False
            elif schema.get("additionalProperties") is False:
                return False
            elif isinstance(schema.get("additionalProperties"), dict):
                if not _eval(item, schema["additionalProperties"]):
                    return False
    if "allOf" in schema and not all(_eval(value, child) for child in schema["allOf"]):
        return False
    if "anyOf" in schema and not any(_eval(value, child) for child in schema["anyOf"]):
        return False
    if "oneOf" in schema and sum(_eval(value, child) for child in schema["oneOf"]) != 1:
        return False
    if "not" in schema and _eval(value, schema["not"]):
        return False
    if "if" in schema:
        branch = schema.get("then") if _eval(value, schema["if"]) else schema.get("else")
        if branch is not None and not _eval(value, branch):
            return False
    return True

def closed_schema_ok(record_type: str, value: Any) -> bool:
    if not isinstance(value, dict) or record_type not in SHAPES["$defs"]:
        return False
    return _eval(value, SHAPES["$defs"][record_type])
'''
    OUT.write_text(source, encoding="utf-8", newline="\n")
    print(json.dumps({"wrote": str(OUT.relative_to(ROOT)), "bytes": len(source.encode("utf-8")),
                      "definitions": len(bundle["$defs"])}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
