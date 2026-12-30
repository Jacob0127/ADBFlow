"""Small standard-library JSON Schema 2020-12 evaluator for this bundle."""
from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any
from .canonical import ValidationFailure, canonical_v1_bytes

ROOT = Path(__file__).resolve().parents[3]
BUNDLE_PATH = ROOT / "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.1.schema.json"

def load_bundle() -> dict[str, Any]:
    return json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))

def _same(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return type(a) is type(b) and a == b

def _matches_type(value: Any, name: str) -> bool:
    return {"object": isinstance(value, dict), "array": isinstance(value, list),
            "string": type(value) is str, "integer": type(value) is int,
            "number": type(value) in (int, float), "boolean": type(value) is bool,
            "null": value is None}.get(name, False)

class SchemaChecker:
    def __init__(self, bundle: dict[str, Any] | None = None):
        self.bundle = load_bundle() if bundle is None else bundle
        self.defs = self.bundle["$defs"]

    def _eval(self, value: Any, schema: dict[str, Any], path: str, errors: list[str]) -> None:
        if schema is True:
            return
        if schema is False:
            errors.append(f"{path}: false schema"); return
        if "$ref" in schema:
            target = schema["$ref"]; prefix = "#/$defs/"
            if not target.startswith(prefix) or target[len(prefix):] not in self.defs:
                errors.append(f"{path}: unresolved ref {target}"); return
            self._eval(value, self.defs[target[len(prefix):]], path, errors)
        if "type" in schema:
            names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
            if not any(_matches_type(value, name) for name in names):
                errors.append(f"{path}: expected type {names}, got {type(value).__name__}"); return
        if "const" in schema and not _same(value, schema["const"]):
            errors.append(f"{path}: const mismatch")
        if "enum" in schema and not any(_same(value, candidate) for candidate in schema["enum"]):
            errors.append(f"{path}: enum mismatch")
        if isinstance(value, str):
            if "pattern" in schema and re.search(schema["pattern"], value) is None:
                errors.append(f"{path}: pattern mismatch")
            if "minLength" in schema and len(value) < schema["minLength"]:
                errors.append(f"{path}: shorter than minLength")
            if "maxLength" in schema and len(value) > schema["maxLength"]:
                errors.append(f"{path}: longer than maxLength")
        if type(value) in (int, float):
            if "minimum" in schema and value < schema["minimum"]:
                errors.append(f"{path}: below minimum")
            if "maximum" in schema and value > schema["maximum"]:
                errors.append(f"{path}: above maximum")
        if isinstance(value, list):
            if "minItems" in schema and len(value) < schema["minItems"]:
                errors.append(f"{path}: fewer than minItems")
            if "maxItems" in schema and len(value) > schema["maxItems"]:
                errors.append(f"{path}: more than maxItems")
            if schema.get("uniqueItems"):
                try:
                    encoded = [canonical_v1_bytes(item) for item in value]
                    if len(set(encoded)) != len(encoded):
                        errors.append(f"{path}: duplicate array item")
                except ValidationFailure:
                    errors.append(f"{path}: non-JSON array item")
            if "items" in schema:
                for index, item in enumerate(value):
                    self._eval(item, schema["items"], f"{path}[{index}]", errors)
        if isinstance(value, dict):
            properties = schema.get("properties", {})
            for key in schema.get("required", []):
                if key not in value:
                    errors.append(f"{path}: missing required {key}")
            for key, item in value.items():
                if key in properties:
                    self._eval(item, properties[key], f"{path}.{key}", errors)
                elif schema.get("additionalProperties") is False:
                    errors.append(f"{path}: additional property {key}")
                elif isinstance(schema.get("additionalProperties"), dict):
                    self._eval(item, schema["additionalProperties"], f"{path}.{key}", errors)
        for child in schema.get("allOf", []):
            self._eval(value, child, path, errors)
        if "anyOf" in schema:
            matched = False
            for child in schema["anyOf"]:
                nested: list[str] = []; self._eval(value, child, path, nested); matched |= not nested
            if not matched:
                errors.append(f"{path}: anyOf failed")
        if "oneOf" in schema:
            matches = 0
            for child in schema["oneOf"]:
                nested_errors: list[str] = []; self._eval(value, child, path, nested_errors); matches += not nested_errors
            if matches != 1:
                errors.append(f"{path}: oneOf matched {matches}")
        if "not" in schema:
            nested_errors = []; self._eval(value, schema["not"], path, nested_errors)
            if not nested_errors:
                errors.append(f"{path}: not schema matched")
        if "if" in schema:
            nested_errors = []; self._eval(value, schema["if"], path, nested_errors)
            branch = schema.get("then") if not nested_errors else schema.get("else")
            if branch is not None:
                self._eval(value, branch, path, errors)

    def check(self, value: Any, definition: str) -> list[str]:
        if definition not in self.defs:
            raise KeyError(definition)
        errors: list[str] = []
        self._eval(value, self.defs[definition], "$", errors)
        return errors

    def check_bundle(self) -> list[str]:
        errors: list[str] = []
        if self.bundle.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
            errors.append("bundle: wrong dialect")
        if self.bundle.get("$defs") is not self.defs:
            errors.append("bundle: $defs missing")
        return errors
