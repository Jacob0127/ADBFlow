"""Dependency-free closed-schema and timestamp runtime for contract v2.1."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any


SCHEMA_PATH = Path(__file__).with_name("contract_v2.schema.json")
SCHEMA: dict[str, Any] = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
RFC3339 = re.compile(
    r"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-"
    r"(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt]"
    r"(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]"
    r"(?:\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"
)


class SchemaError(ValueError):
    """A fixed failure signal; schema input is never included."""


def json_equal(left: object, right: object) -> bool:
    if type(left) is bool or type(right) is bool:
        return type(left) is type(right) and left == right
    if type(left) in {int, float} and type(right) in {int, float}:
        return left == right
    if type(left) is list and type(right) is list:
        return len(left) == len(right) and all(json_equal(a, b) for a, b in zip(left, right))
    if type(left) is dict and type(right) is dict:
        return set(left) == set(right) and all(json_equal(left[key], right[key]) for key in left)
    return type(left) is type(right) and left == right


def json_type(value: object) -> str:
    if value is None:
        return "null"
    if type(value) is bool:
        return "boolean"
    if type(value) is int:
        return "integer"
    if type(value) is float:
        return "number"
    if type(value) is str:
        return "string"
    if type(value) is list:
        return "array"
    if type(value) is dict:
        return "object"
    return "invalid"


def parse_rfc3339(value: object) -> datetime:
    if type(value) is not str or RFC3339.fullmatch(value) is None:
        raise SchemaError("timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00").replace("z", "+00:00"))
        if parsed.tzinfo is None:
            raise SchemaError("timestamp")
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise SchemaError("timestamp") from exc


def utc_now(value: object) -> datetime:
    if type(value) is not datetime or value.tzinfo is None:
        raise SchemaError("now")
    try:
        return value.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise SchemaError("now") from exc


def canonical_v1_bytes(record: dict[str, Any]) -> bytes:
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _resolve_ref(ref: str, root: dict[str, Any]) -> dict[str, Any] | None:
    if not ref.startswith("#/"):
        return None
    target: object = root
    for part in ref[2:].split("/"):
        if not isinstance(target, dict) or part not in target:
            return None
        target = target[part]
    return target if isinstance(target, dict) else None


def schema_instance_valid(value: object, schema: dict[str, Any], root: dict[str, Any] = SCHEMA) -> bool:
    """Validate the closed Draft 2020-12 subset used by contract_v2.schema.json."""
    if "$ref" in schema:
        target = _resolve_ref(schema["$ref"], root)
        if target is None or not schema_instance_valid(value, target, root):
            return False
    if "type" in schema:
        expected = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        actual = json_type(value)
        if actual not in expected and not (actual == "integer" and "number" in expected):
            return False
    if "const" in schema and not json_equal(value, schema["const"]):
        return False
    if "enum" in schema and not any(json_equal(value, option) for option in schema["enum"]):
        return False
    if type(value) is str:
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            return False
        if "minLength" in schema and len(value) < schema["minLength"]:
            return False
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            return False
        if schema.get("format") == "date-time":
            try:
                parse_rfc3339(value)
            except SchemaError:
                return False
    if type(value) in {int, float}:
        if "minimum" in schema and value < schema["minimum"]:
            return False
        if "maximum" in schema and value > schema["maximum"]:
            return False
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            return False
        if "exclusiveMaximum" in schema and value >= schema["exclusiveMaximum"]:
            return False
        if "multipleOf" in schema:
            divisor = schema["multipleOf"]
            if type(divisor) not in {int, float} or divisor <= 0:
                return False
            quotient = value / divisor
            if abs(quotient - round(quotient)) > 1e-9:
                return False
    if type(value) is list:
        if "minItems" in schema and len(value) < schema["minItems"]:
            return False
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            return False
        if schema.get("uniqueItems") is True:
            if len({json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for item in value}) != len(value):
                return False
        prefix_length = 0
        if "prefixItems" in schema:
            prefix = schema["prefixItems"]
            if not isinstance(prefix, list):
                return False
            prefix_length = min(len(prefix), len(value))
            for index in range(prefix_length):
                if not schema_instance_valid(value[index], prefix[index], root):
                    return False
        if "items" in schema:
            item_schema = schema["items"]
            for item in value[prefix_length:]:
                if item_schema is False:
                    return False
                if isinstance(item_schema, dict) and not schema_instance_valid(item, item_schema, root):
                    return False
    if "oneOf" in schema and sum(schema_instance_valid(value, child, root) for child in schema["oneOf"]) != 1:
        return False
    if "allOf" in schema and not all(schema_instance_valid(value, child, root) for child in schema["allOf"]):
        return False
    if "anyOf" in schema and not any(schema_instance_valid(value, child, root) for child in schema["anyOf"]):
        return False
    if "not" in schema and schema_instance_valid(value, schema["not"], root):
        return False
    if "if" in schema:
        condition = schema_instance_valid(value, schema["if"], root)
        if condition and "then" in schema and not schema_instance_valid(value, schema["then"], root):
            return False
        if not condition and "else" in schema and not schema_instance_valid(value, schema["else"], root):
            return False
    if type(value) is dict:
        if any(type(key) is not str for key in value):
            return False
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        if any(key not in value for key in required):
            return False
        if "minProperties" in schema and len(value) < schema["minProperties"]:
            return False
        if "maxProperties" in schema and len(value) > schema["maxProperties"]:
            return False
        if schema.get("additionalProperties") is False and any(key not in properties for key in value):
            return False
        for key, child in properties.items():
            if key in value and not schema_instance_valid(value[key], child, root):
                return False
    return True


@lru_cache(maxsize=64)
def _definition(name: str) -> dict[str, Any] | None:
    schema = SCHEMA.get("$defs", {}).get(name)
    return schema if isinstance(schema, dict) else None


def definition_valid(record: object, name: str) -> bool:
    schema = _definition(name)
    return schema is not None and schema_instance_valid(record, schema, SCHEMA)


def require_definition(record: object, name: str) -> None:
    if not definition_valid(record, name):
        raise SchemaError(name)


def exact_json_tree(value: object, *, depth: int = 0) -> bool:
    if depth > 64:
        return False
    kind = type(value)
    if value is None or kind in (bool, int, str):
        return True
    if kind is list:
        return all(exact_json_tree(item, depth=depth + 1) for item in value)
    if kind is dict:
        return all(type(key) is str and exact_json_tree(item, depth=depth + 1) for key, item in value.items())
    return False
