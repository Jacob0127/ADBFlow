"""Independent, standard-library-only reference calculations for M7 v2.1.

The formulas below are transcribed from the archived frozen contract and its
published conformance vectors. This module is a QA oracle, never a product
runtime and never evidence that a candidate runtime behaves correctly.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
from datetime import date
from pathlib import PurePosixPath
from typing import Any, Iterable


CONTRACT_ID = "adbflow-phase1-v2-hardened-r1"
SCHEMA_VERSION = "2.1"
AUTHORITY_COMMIT = "5b650c9122ea00ec695f8596ef7fb967d375467a"
AUTHORITY_TREE = "0258de812450f0782a76f10add8bbe48f1eb0f79"
V1_RAW_LF_SHA256 = "3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e"
FROZEN_90C_FIXTURE_SHA256 = "f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f"

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
UUID4_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
RFC3339_RE = re.compile(
    r"^(?P<year>000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})"
    r"-(?P<month>0[1-9]|1[0-2])-(?P<day>0[1-9]|[12][0-9]|3[01])"
    r"[Tt](?P<hour>[01][0-9]|2[0-3]):(?P<minute>[0-5][0-9]):(?P<second>[0-5][0-9])"
    r"(?:\.(?P<fraction>[0-9]{1,6}))?"
    r"(?P<zone>[Zz]|(?P<sign>[+-])(?P<offhour>[01][0-9]|2[0-3]):(?P<offminute>[0-5][0-9]))$"
)

DOMAIN_CANONICAL = b"adbflow.lock.v1:usb:"
DOMAIN_DEVICE_REF = b"adbflow.install.device_ref.v1\x00"
DOMAIN_COMMITMENT = b"adbflow.install.key_commitment.v1\x00"
DOMAIN_DISPLAY = b"adbflow.install.identity.v2\x00"

VECTOR_RAW_SERIAL = "ADBFLOW-VECTOR-01"
VECTOR_KEY = bytes.fromhex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")
VECTOR_SECOND_KEY = bytes.fromhex("ff" * 32)
VECTOR_CANONICAL = "29642c54d6459dc63e0ecea11f6dc606efa05167b06f72eb54fd57cb95bdf3eb"
VECTOR_DEVICE_REF = "593ad053ec3c382af5262de0d85121394f52002049ff73827a756f2bf47263af"
VECTOR_SECOND_DEVICE_REF = "6aa6746e4276707a503e83f67e6e6c6a7b7129d33cb810c94a8154138fa6a803"
VECTOR_COMMITMENT = "50fb91a8129dd3179fe391356b8acba5bb69ae119b2a6f789acea14ae9d285f3"
VECTOR_DISPLAY_DIGEST = "6e60d45661b15376f638413d1d270ec1a70864bc93aaabfb203b20b540616dcc"
VECTOR_ALIAS = "device-f638413d1d"
VECTOR_MASKED = "[REDACTED_HMAC_6e60d45661b15376]"

FROZEN_90C_VECTOR = {
    "schema_version": "1.0",
    "canonical_device_key": VECTOR_CANONICAL,
    "operation": "wifi.connect.open",
    "intent_id": "22222222-2222-4222-8222-222222222222",
    "phase": "armed",
    "created_at": "2026-12-28T00:00:00+00:00",
}


class OracleReject(ValueError):
    """A controlled rejection with a fixed, non-sensitive reason code."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def require(condition: bool, code: str) -> None:
    if not condition:
        raise OracleReject(code)


def is_exact_hex64(value: object) -> bool:
    return type(value) is str and HEX64_RE.fullmatch(value) is not None


def is_uuid4_shape(value: object) -> bool:
    return type(value) is str and UUID4_RE.fullmatch(value) is not None


def validate_install_key(key: object) -> bytes:
    require(type(key) is bytes, "KEY_TYPE_REJECTED")
    require(len(key) == 32, "KEY_LENGTH_REJECTED")
    return key


def synthetic_key_from_byte(value: int) -> bytes:
    """Deterministic one-time test key; never use this as production entropy."""
    require(type(value) is int and 0 <= value <= 255, "SYNTHETIC_KEY_VALUE_REJECTED")
    return bytes([value]) * 32


def synthetic_random_key() -> bytes:
    """Fresh 32-byte test-only key from the OS CSPRNG wrapper."""
    return secrets.token_bytes(32)


def validate_canonical(value: object) -> str:
    require(is_exact_hex64(value), "CANONICAL_SHAPE_REJECTED")
    return value


def canonical_device_key(raw_serial: object) -> str:
    require(type(raw_serial) is str, "RAW_SERIAL_TYPE_REJECTED")
    require("\x00" not in raw_serial, "RAW_SERIAL_CONTAINS_NUL")
    try:
        encoded = raw_serial.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise OracleReject("RAW_SERIAL_UTF8_REJECTED") from exc
    return hashlib.sha256(DOMAIN_CANONICAL + encoded).hexdigest()


def device_ref(key: object, canonical: object) -> str:
    key_bytes = validate_install_key(key)
    canonical_value = validate_canonical(canonical)
    return hmac.new(key_bytes, DOMAIN_DEVICE_REF + canonical_value.encode("ascii"), hashlib.sha256).hexdigest()


def key_commitment(key: object) -> str:
    key_bytes = validate_install_key(key)
    return hmac.new(key_bytes, DOMAIN_COMMITMENT, hashlib.sha256).hexdigest()


def keyed_identity_digest(key: object, raw_serial: object) -> str:
    key_bytes = validate_install_key(key)
    require(type(raw_serial) is str, "RAW_SERIAL_TYPE_REJECTED")
    try:
        encoded = raw_serial.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise OracleReject("RAW_SERIAL_UTF8_REJECTED") from exc
    return hmac.new(key_bytes, DOMAIN_DISPLAY + encoded, hashlib.sha256).hexdigest()


def keyed_display(key: object, raw_serial: object) -> dict[str, str]:
    """Calculate planned r1 display fields.

    The frozen static conformance example identifies the masked slice as
    digest[0:16] and the alias suffix as digest[16:26].
    """
    digest = keyed_identity_digest(key, raw_serial)
    return {
        "alias": "device-" + digest[16:26],
        "masked_serial": "[REDACTED_HMAC_" + digest[:16] + "]",
    }


def utc_microseconds(text: object) -> int:
    """Strict 1--6 fractional second RFC3339 profile, normalized to UTC."""
    require(type(text) is str, "RFC3339_TYPE_REJECTED")
    match = RFC3339_RE.fullmatch(text)
    require(match is not None, "RFC3339_SHAPE_REJECTED")
    parts = match.groupdict()
    year, month, day = int(parts["year"]), int(parts["month"]), int(parts["day"])
    try:
        ordinal = date(year, month, day).toordinal()
    except ValueError as exc:
        raise OracleReject("RFC3339_CALENDAR_REJECTED") from exc
    fraction = parts["fraction"] or ""
    micros = int(fraction.ljust(6, "0")) if fraction else 0
    local_us = (
        (ordinal - 1) * 86_400_000_000
        + int(parts["hour"]) * 3_600_000_000
        + int(parts["minute"]) * 60_000_000
        + int(parts["second"]) * 1_000_000
        + micros
    )
    offset_us = 0
    if parts["sign"]:
        offset_minutes = int(parts["offhour"]) * 60 + int(parts["offminute"])
        offset_us = offset_minutes * 60_000_000 * (1 if parts["sign"] == "+" else -1)
    utc_us = local_us - offset_us
    minimum = 0
    maximum = ((date(9999, 12, 31).toordinal() - 1) * 86_400 + 86_399) * 1_000_000 + 999_999
    require(minimum <= utc_us <= maximum, "RFC3339_UTC_RANGE_REJECTED")
    return utc_us


def utc_microseconds_to_rfc3339(utc_us: int) -> str:
    require(type(utc_us) is int and utc_us >= 0, "UTC_MICROSECONDS_REJECTED")
    day_index, within = divmod(utc_us, 86_400_000_000)
    try:
        calendar_day = date.fromordinal(day_index + 1)
    except (ValueError, OverflowError) as exc:
        raise OracleReject("UTC_MICROSECONDS_RANGE_REJECTED") from exc
    seconds, micros = divmod(within, 1_000_000)
    hour, seconds = divmod(seconds, 3_600)
    minute, second = divmod(seconds, 60)
    base = f"{calendar_day.isoformat()}T{hour:02d}:{minute:02d}:{second:02d}"
    if micros:
        base += f".{micros:06d}"
    return base + "Z"


def json_v1_bytes(record: object) -> bytes:
    """Exact M7 JSON V1 bytes: UTF-8, sorted keys, compact, no newline."""
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    require(type(data) is bytes, "DIGEST_INPUT_TYPE_REJECTED")
    return hashlib.sha256(data).hexdigest()


def frozen_90c_atomic_json_bytes(record: object) -> bytes:
    """Exact 90c IntentStore serializer: compact ASCII sorted JSON plus LF."""
    return (json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def build_frozen_90c_pending(
    canonical: object,
    *,
    operation: object,
    intent_id: object,
    phase: object,
    created_at: object,
) -> dict[str, str]:
    validate_canonical(canonical)
    require(type(operation) is str and bool(operation), "LEGACY_OPERATION_REJECTED")
    require(is_uuid4_shape(intent_id), "LEGACY_INTENT_ID_REJECTED")
    require(phase in {"armed", "dispatched"}, "LEGACY_PHASE_REJECTED")
    utc_microseconds(created_at)
    return {
        "schema_version": "1.0",
        "canonical_device_key": canonical,
        "operation": operation,
        "intent_id": intent_id,
        "phase": phase,
        "created_at": created_at,
    }


def frozen_90c_vector_bytes() -> bytes:
    return frozen_90c_atomic_json_bytes(FROZEN_90C_VECTOR)


def _json_equal(left: object, right: object) -> bool:
    if type(left) is bool or type(right) is bool:
        return type(left) is type(right) and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(_json_equal(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(_json_equal(a, b) for a, b in zip(left, right, strict=True))
    return left == right


def _type_matches(instance: object, expected: str) -> bool:
    if expected == "object":
        return type(instance) is dict
    if expected == "array":
        return type(instance) is list
    if expected == "string":
        return type(instance) is str
    if expected == "integer":
        return type(instance) is int
    if expected == "number":
        return type(instance) in {int, float}
    if expected == "boolean":
        return type(instance) is bool
    if expected == "null":
        return instance is None
    return False


def _resolve_ref(root: dict[str, Any], reference: str) -> dict[str, Any]:
    require(type(reference) is str and reference.startswith("#/"), "SCHEMA_REF_REJECTED")
    node: Any = root
    for raw_part in reference[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        require(type(node) is dict and part in node, "SCHEMA_REF_UNRESOLVED")
        node = node[part]
    require(type(node) is dict, "SCHEMA_REF_NOT_SCHEMA")
    return node


def schema_errors(instance: object, node: object, root: dict[str, Any] | None = None) -> list[tuple[str, str]]:
    """Independent validator for the closed JSON Schema subset frozen in M7.

    Error records contain only a fixed keyword code and a schema-derived path;
    they never echo instance values or untrusted property names.
    """
    if type(node) is bool:
        return [] if node else [("SCHEMA_FALSE", "$")]
    if type(node) is not dict:
        return [("SCHEMA_NODE_INVALID", "$")]
    if root is None:
        root = node
    if "$ref" in node:
        target = _resolve_ref(root, node["$ref"])
        errors = schema_errors(instance, target, root)
        if errors:
            return errors

    errors: list[tuple[str, str]] = []
    expected_type = node.get("type")
    if type(expected_type) is str:
        if not _type_matches(instance, expected_type):
            return [("TYPE_MISMATCH", "$")]
    elif type(expected_type) is list:
        if not any(type(x) is str and _type_matches(instance, x) for x in expected_type):
            return [("TYPE_MISMATCH", "$")]
    if "const" in node and not _json_equal(instance, node["const"]):
        errors.append(("CONST_MISMATCH", "$"))
    if type(node.get("enum")) is list and not any(_json_equal(instance, x) for x in node["enum"]):
        errors.append(("ENUM_MISMATCH", "$"))

    if type(instance) is str:
        if type(node.get("pattern")) is str and re.search(node["pattern"], instance) is None:
            errors.append(("PATTERN_MISMATCH", "$"))
        if node.get("format") == "date-time":
            try:
                utc_microseconds(instance)
            except OracleReject:
                errors.append(("FORMAT_DATE_TIME_REJECTED", "$"))
        if type(node.get("minLength")) is int and len(instance) < node["minLength"]:
            errors.append(("MIN_LENGTH", "$"))
        if type(node.get("maxLength")) is int and len(instance) > node["maxLength"]:
            errors.append(("MAX_LENGTH", "$"))

    if type(instance) in {int, float} and type(instance) is not bool:
        if "minimum" in node and instance < node["minimum"]:
            errors.append(("MINIMUM", "$"))
        if "maximum" in node and instance > node["maximum"]:
            errors.append(("MAXIMUM", "$"))
        if "exclusiveMinimum" in node and instance <= node["exclusiveMinimum"]:
            errors.append(("EXCLUSIVE_MINIMUM", "$"))
        if "exclusiveMaximum" in node and instance >= node["exclusiveMaximum"]:
            errors.append(("EXCLUSIVE_MAXIMUM", "$"))
        if type(node.get("multipleOf")) in {int, float}:
            quotient = instance / node["multipleOf"]
            if abs(quotient - round(quotient)) > 1e-9:
                errors.append(("MULTIPLE_OF", "$"))

    if type(instance) is list:
        if type(node.get("minItems")) is int and len(instance) < node["minItems"]:
            errors.append(("MIN_ITEMS", "$"))
        if type(node.get("maxItems")) is int and len(instance) > node["maxItems"]:
            errors.append(("MAX_ITEMS", "$"))
        if node.get("uniqueItems") is True:
            for i, left in enumerate(instance):
                if any(_json_equal(left, right) for right in instance[i + 1 :]):
                    errors.append(("UNIQUE_ITEMS", f"$[{i}]"))
                    break
        item_schema = node.get("items", True)
        if item_schema is False:
            if instance:
                errors.append(("ITEMS_FALSE", "$[*]"))
        elif type(item_schema) is dict:
            for index, item in enumerate(instance):
                for code, _ in schema_errors(item, item_schema, root):
                    errors.append((code, f"$[{index}]"))

    if type(instance) is dict:
        properties = node.get("properties") if type(node.get("properties")) is dict else {}
        required = node.get("required") if type(node.get("required")) is list else []
        for name in required:
            if type(name) is str and name not in instance:
                safe = name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "*"
                errors.append(("REQUIRED", f"$.{safe}"))
        for name, child in properties.items():
            if name in instance and type(child) in {dict, bool}:
                safe = name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "*"
                for code, _ in schema_errors(instance[name], child, root):
                    errors.append((code, f"$.{safe}"))
        extras = [name for name in instance if name not in properties]
        additional = node.get("additionalProperties", True)
        if additional is False and extras:
            errors.append(("ADDITIONAL_PROPERTY", "$.*"))
        elif type(additional) is dict:
            for name in extras:
                for code, _ in schema_errors(instance[name], additional, root):
                    errors.append((code, "$.*"))

    if type(node.get("allOf")) is list:
        for child in node["allOf"]:
            errors.extend(schema_errors(instance, child, root))
    if type(node.get("anyOf")) is list:
        if not any(not schema_errors(instance, child, root) for child in node["anyOf"]):
            errors.append(("ANY_OF", "$"))
    if type(node.get("oneOf")) is list:
        if sum(not schema_errors(instance, child, root) for child in node["oneOf"]) != 1:
            errors.append(("ONE_OF", "$"))
    if "not" in node and not schema_errors(instance, node["not"], root):
        errors.append(("NOT", "$"))
    if "if" in node:
        condition = not schema_errors(instance, node["if"], root)
        branch = node.get("then") if condition else node.get("else")
        if type(branch) in {dict, bool}:
            errors.extend(schema_errors(instance, branch, root))
    return errors


def schema_valid(instance: object, node: object, root: dict[str, Any] | None = None) -> bool:
    return not schema_errors(instance, node, root)


SENSITIVE_FIELD_NAMES = frozenset(
    {
        "canonical_device_key",
        "canonical_device_key_internal",
        "raw_serial",
        "k_install",
        "authority_map_key",
        "key_commitment",
        "commitment_hex",
        "key_sha256",
        "original_pending_canonical_sha256",
    }
)


def secret_variants(secret: object) -> tuple[str, ...]:
    """Return likely textual encodings of a synthetic secret for scanner tests."""
    require(type(secret) is bytes and len(secret) >= 8, "SCANNER_SECRET_REJECTED")
    hex_lower = secret.hex()
    variants = {
        hex_lower,
        hex_lower.upper(),
        base64.b64encode(secret).decode("ascii"),
        base64.b64encode(secret).decode("ascii").rstrip("="),
        base64.urlsafe_b64encode(secret).decode("ascii"),
        base64.urlsafe_b64encode(secret).decode("ascii").rstrip("="),
    }
    return tuple(sorted(variants))


def scan_public_surface(
    surface: object,
    *,
    forbidden_values: Iterable[bytes | str] = (),
) -> list[dict[str, str]]:
    """Find forbidden fields/material without returning the sensitive value."""
    tokens: set[str] = set()
    raw_tokens: list[bytes] = []
    for item in forbidden_values:
        if type(item) is bytes:
            raw_tokens.append(item)
            tokens.update(secret_variants(item))
        elif type(item) is str and len(item) >= 8:
            tokens.add(item)
            tokens.add(item.lower())
        else:
            raise OracleReject("SCANNER_TOKEN_REJECTED")
    findings: list[dict[str, str]] = []

    def visit(value: object, path: str, depth: int) -> None:
        if depth > 64:
            findings.append({"kind": "DEPTH_LIMIT", "path": path})
            return
        if type(value) is dict:
            for raw_key, child in value.items():
                key = str(raw_key)
                if key.lower() in SENSITIVE_FIELD_NAMES:
                    findings.append({"kind": "FORBIDDEN_KEY", "path": path})
                elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", key):
                    visit(child, f"{path}.{key}", depth + 1)
                else:
                    visit(child, f"{path}.*", depth + 1)
        elif type(value) is list:
            for index, child in enumerate(value):
                visit(child, f"{path}[{index}]", depth + 1)
        elif type(value) is str:
            folded = value.lower()
            if any(token.lower() in folded for token in tokens):
                findings.append({"kind": "FORBIDDEN_MATERIAL", "path": path})
        elif type(value) is bytes:
            if any(token in value for token in raw_tokens):
                findings.append({"kind": "FORBIDDEN_BYTES", "path": path})

    visit(surface, "$", 0)
    return sorted(findings, key=lambda finding: (finding["path"], finding["kind"]))


def is_safe_relative_record_path(path: object) -> bool:
    """Conservative outcome-free check for a contract-derived relative path."""
    if type(path) is not str or not path or "\\" in path or ":" in path:
        return False
    parts = path.split("/")
    candidate = PurePosixPath(path)
    return not candidate.is_absolute() and all(part not in {"", ".", ".."} for part in parts)


def uuid4_source_observations(values: Iterable[object]) -> dict[str, object]:
    """Summarize real outputs; this deliberately makes no entropy proof claim."""
    samples = list(values)
    shape_ok = all(is_uuid4_shape(value) for value in samples)
    return {
        "count": len(samples),
        "shape_and_version_ok": shape_ok,
        "distinct": len(set(samples)),
        "duplicate_count": len(samples) - len(set(samples)),
        "entropy_proven_by_output": False,
        "requires_source_audit": True,
    }

FACT_ID_MAX_FRESH_ATTEMPTS = 8
CLEANUP_PHASE_OUTPUT_MATRIX = {
    "PREPARED_ACL_ENFORCED": ((1, 1, 0, 0),),
    "HISTORY_WRITTEN": ((1, 1, 1, 0),),
    "LOCATOR_TOMBSTONE_COMMITTED": ((1, 1, 1, 1),),
    "CLEARED": ((0, 0, 1, 1),),
    "ROLLBACK_REQUIRED": ((1, 1, 0, 0), (1, 1, 1, 0), (1, 1, 1, 1)),
    "ROLLED_BACK": ((1, 1, 0, 0),),
}


def select_fresh_fact_id(candidates: Iterable[object], existing: Iterable[object]) -> str | None:
    """Model the bounded fresh-ID selection rule without generating runtime IDs.

    The caller supplies real outputs observed from the runtime. Existing index
    entries and already-seen candidates are skipped. At most eight fresh UUIDv4
    values may be considered; failure returns None and no candidate is reused.
    """
    occupied = set(existing)
    seen: set[str] = set()
    considered = 0
    for value in candidates:
        if considered >= FACT_ID_MAX_FRESH_ATTEMPTS:
            break
        if not is_uuid4_shape(value):
            raise OracleReject("FACT_ID_SHAPE_REJECTED")
        considered += 1
        if value in occupied or value in seen:
            seen.add(value)
            continue
        seen.add(value)
        return value
    return None


def cleanup_output_pair_allowed(phase: object, counts: object) -> bool:
    """Compare one observed (pending, locator, history, tombstone) output tuple."""
    if type(phase) is not str or phase not in CLEANUP_PHASE_OUTPUT_MATRIX:
        return False
    if type(counts) is not tuple or len(counts) != 4 or any(type(item) is not int for item in counts):
        return False
    if any(item not in {0, 1} for item in counts):
        return False
    return counts in CLEANUP_PHASE_OUTPUT_MATRIX[phase]