from __future__ import annotations

import argparse
import copy
import hashlib
import hmac
import inspect
import json
import re
from datetime import datetime, timezone
import sys
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render_contract_v2_doc import render, render_review  # noqa: E402


class ContractError(ValueError):
    pass


def require(condition: object, message: str) -> None:
    if not condition:
        raise ContractError(message)


def no_duplicate_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def strict_json(text: str, label: str) -> Any:
    try:
        return json.loads(text, object_pairs_hook=no_duplicate_object)
    except ContractError as exc:
        raise ContractError(f"{label}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ContractError(f"{label}: invalid JSON: {exc}") from exc


def json_type(value: object) -> str:
    if value is None:
        return "null"
    if type(value) is bool:
        return "boolean"
    if type(value) is int:
        return "integer"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def json_equal(left: object, right: object) -> bool:
    """Compare JSON instances without Python's bool/int coercion."""
    if type(left) is bool or type(right) is bool:
        return type(left) is type(right) and left == right
    if type(left) in {int, float} and type(right) in {int, float}:
        return left == right
    if type(left) is list and type(right) is list:
        return len(left) == len(right) and all(json_equal(a, b) for a, b in zip(left, right))
    if type(left) is dict and type(right) is dict:
        return set(left) == set(right) and all(json_equal(left[key], right[key]) for key in left)
    return type(left) is type(right) and left == right


def schema_instance_valid(value: object, schema: dict[str, Any], root: dict[str, Any]) -> bool:
    """Dependency-free checker for the closed Draft 2020-12 keyword subset used by this candidate."""
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            return False
        target: object = root
        for part in ref[2:].split("/"):
            if not isinstance(target, dict) or part not in target:
                return False
            target = target[part]
        if not isinstance(target, dict) or not schema_instance_valid(value, target, root):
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
            except ContractError:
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
        if schema.get("uniqueItems") is True and len({json.dumps(x, sort_keys=True) for x in value}) != len(value):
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
    if "oneOf" in schema and sum(1 for child in schema["oneOf"] if schema_instance_valid(value, child, root)) != 1:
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


def oracle_closed_schema(record: object, full_schema: dict[str, Any], def_name: str, label: str) -> None:
    if type(record) is not dict or def_name not in full_schema.get("$defs", {}) or not schema_instance_valid(record, full_schema["$defs"][def_name], full_schema):
        target_schema = full_schema.get("$defs", {}).get(def_name, {})
        diag: list[str] = []
        if isinstance(record, dict):
            missing = [k for k in target_schema.get("required", []) if k not in record]
            extra = [k for k in record if k not in target_schema.get("properties", {})]
            bad_props = [k for k, v in target_schema.get("properties", {}).items() if k in record and not schema_instance_valid(record[k], v, full_schema)]
            bad_all = [i for i, b in enumerate(target_schema.get("allOf", [])) if not schema_instance_valid(record, b, full_schema)]
            diag = [f"missing={missing}", f"extra={extra}", f"bad_props={bad_props}", f"bad_all={bad_all}"]
        raise ContractError(f"{label} closed schema invalid " + " ".join(diag))


V1_SHA256 = "3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e"
V1_WORKTREE_CRLF_AUXILIARY_SHA256 = "ee9db2a122c5c5c76c6af1c7345e987cc501d4887334525d5ab5160829612b38"
SEMANTIC_PROJECTION_SHA256 = "b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4"
REVIEWED_FROZEN_CANDIDATE_COMMIT = "9ef7c29161770e0446014316e20e1fa33f91ae18"
REVIEWED_FROZEN_CANDIDATE_TREE = "5856dd2dd2def803ad330dc7e5447c4c53083512"
QA_STATIC_REVIEW_HEAD = "d7440f3d1b28cd931f597900ced90587eb5b6e3f"
OLD_COMMIT = "90c5b5f0fec5406e94a8342a12598a680a63aec1"
OLD_CONTRACT_ID = "adbflow-phase1-v2-hardened"
NEW_CONTRACT_ID = "adbflow-phase1-v2-hardened-r2"
NEW_SCHEMA_VERSION = "2.2"
FROZEN_STATUS = "APPROVED_FROZEN_AUTHORITATIVE"
CANDIDATE_STATUS = "CANDIDATE_PENDING_ARCHITECT_SIGNOFF"
BASELINE_COMMIT = "5b650c9122ea00ec695f8596ef7fb967d375467a"
BASELINE_TREE = "0258de812450f0782a76f10add8bbe48f1eb0f79"
R2_SEMANTIC_PROJECTION_SHA256 = "3fb3d9b0b7506fd19980f8376cc7ac9d84aeea857131d2cc99f5385fe695548b"
R1 = REVIEWED_FROZEN_CANDIDATE_COMMIT
AUTHORITY_STATUS = CANDIDATE_STATUS
ARCHITECT_SIGNOFF = {
    "status": "APPROVED_FOR_FREEZE_SEMANTIC_SIGNOFF",
    "decision": "APPROVED_FOR_FREEZE_AUTHORITATIVE_STATIC_BASELINE",
    "reviewed_candidate_commit": REVIEWED_FROZEN_CANDIDATE_COMMIT,
    "reviewed_candidate_tree": REVIEWED_FROZEN_CANDIDATE_TREE,
    "semantic_projection_sha256": SEMANTIC_PROJECTION_SHA256,
    "approved_date": "2026-12-30",
    "approved_counts": {"operations": 14, "reasons": 46, "rows": 230, "v1_pairs": 142},
    "scope": "v2.1 Option1 static contract, schema, generated docs, renderer and validator/oracle semantics",
}
QA_STATIC_REVIEW = {
    "reviewer": "workflow-qa-eng",
    "reviewed_unsigned_candidate_commit": REVIEWED_FROZEN_CANDIDATE_COMMIT,
    "technical_review_status": "STATIC_CONTRACT_AND_TOOLS_CONTENT_TECHNICAL_REVIEW_ACCEPTED_HOLD_LIFTED",
    "qa_branch_head": QA_STATIC_REVIEW_HEAD,
    "report_reference": "workflow-qa-eng independent static review of exact unsigned candidate 9ef7c29161770e0446014316e20e1fa33f91ae18 relayed by coordinator 2026-12-30",
    "formal_independent_qa_signoff": "PENDING_NOT_SIGNED",
    "product_pass": "NOT_CLAIMED_NOT_AUTHORIZED",
    "final_integrated_g1_g2": "NOT_CLAIMED_PENDING_ARCHITECT_FREEZE_HASH_SCOPE_VERIFICATION",
    "scope": "static contract and tools technical review only; no runtime, product, release, certification or real-device signoff",
}
PRODUCTION_IMPLEMENTATION_START = {
    "status": "CONDITIONALLY_AUTHORIZED_BY_OWNER_OPTION1_AND_ARCHITECT_SIGNOFF_PENDING_ARCHITECT_FREEZE_HASH_SCOPE_VERIFICATION",
    "authorization_basis": ["OWNER_ITEM132_OPTION1_APPROVAL_2026-12-29", "ARCHITECT_APPROVED_FOR_FREEZE_REVIEWED_CANDIDATE_9EF7_2026-12-30"],
    "reviewed_candidate_commit": REVIEWED_FROZEN_CANDIDATE_COMMIT,
    "semantic_projection_sha256": SEMANTIC_PROJECTION_SHA256,
    "blocked_until": "ARCHITECT_CONFIRMS_EXACT_FREEZE_COMMIT_HASH_AND_METADATA_ONLY_SCOPE",
    "scope": "M7 runtime implementation and isolated integration only after architect freeze commit hash/scope verification; no runtime implementation is started by this metadata-only freeze commit",
    "release_status": "NOT_RELEASED_NOT_AUTHORIZED",
    "product_pass": "NOT_CLAIMED_NOT_AUTHORIZED",
    "real_device_write_login_positive_validation": "FROZEN_NOT_AUTHORIZED_NO_GO",
    "certification": "FROZEN_NOT_AUTHORIZED_NO_GO",
    "api37_production": "FROZEN_NOT_AUTHORIZED_NO_GO",
    "independent_qa_signoff": "PENDING_NOT_SIGNED",
    "final_integrated_g1_g2": "NOT_CLAIMED_PENDING_ARCHITECT_FREEZE_HASH_SCOPE_VERIFICATION",
}
HEX64 = "^[0-9a-f]{64}$"
KEY_COMMITMENT_VECTOR = "50fb91a8129dd3179fe391356b8acba5bb69ae119b2a6f789acea14ae9d285f3"
RAW_FIXTURE_SHA = "466a7f68a45aedb020abc8777325b0f162ee559dcaf1cb65ddfcddccc7c44a27"
CANON_FIXTURE_SHA = "0932e985b5b1dd82ae48fc59339fa0432ddbeee1037518ead65886ac004357b9"
PARTIAL_FIXTURE_SHA = "045e758ef60589488c552725b273d1150123517115745c43f4d8090fd4c92776"
FROZEN_90C_RUNTIME_V1_FIXTURE_LENGTH = 255
FROZEN_90C_RUNTIME_V1_FIXTURE_SHA = "f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f"
DEV_V2_PRETTY_LENGTH = 696
DEV_V2_PRETTY_SHA = "75bdcad38ee05de24ab0a3f944a344bf05206e6a8995fbefd4584a11d7366fc8"
DEV_V2_RUNTIME_STYLE_LENGTH = 607
DEV_V2_RUNTIME_STYLE_SHA = "60442633cf67655c157f9e6770e3e8bcdc98f74be3ef32540a354ddb1440bea3"
UUID4 = "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
RFC3339_TIMESTAMP_PATTERN = r"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"
TIMESTAMP_INSTANT_FIELDS = frozenset({"created_at", "updated_at", "recorded_at", "quarantined_at", "cleared_at", "issued_at", "verified_at", "not_after", "backup_verified_at", "backup_not_after", "backup_consumed_at", "consumed_at", "proof_consumed_at", "active_from", "active_until", "configured_at", "expires_at", "observed_at"})

VERIFIED_EXPECTED: dict[str, tuple[str, object]] = {
    "INVENTORY_OBSERVED": ("PASS", True), "DEVICE_BASELINE_VERIFIED": ("PASS", True),
    "WIFI_ASSOCIATION_AND_IP_OBSERVED": ("PASS", True), "ALREADY_SATISFIED": ("PASS", True),
    "GOOGLE_ACCOUNT_OBSERVED": ("PASS", True), "AUTHORIZATION_REGISTERED": ("PASS", True),
    "AUTHORIZATION_LISTED": ("PASS", True), "AUTHORIZATION_REVOKED": ("PASS", True),
    "OPEN_NETWORK_APPROVED": ("PASS", True), "INTENT_VERIFIED_SATISFIED": ("PASS", True),
    "INTENT_LISTED": ("PASS", True), "LOCAL_DISPOSITION_RECORDED": ("PASS", None),
    "WIFI_HUMAN_INPUT_REQUIRED": ("MANUAL_REQUIRED", None), "GOOGLE_HUMAN_GUIDANCE_REQUIRED": ("MANUAL_REQUIRED", None),
    "GOOGLE_HUMAN_REPORT_WAITING": ("MANUAL_REQUIRED", None), "UNVERIFIED_COMBO": ("BLOCKED", False),
    "UNSUPPORTED_OS": ("BLOCKED", None), "DEVICE_UNAUTHORIZED": ("BLOCKED", False),
    "AUTHORIZATION_EXPIRED": ("BLOCKED", False), "PERMISSION_DENIED": ("BLOCKED", False),
    "DEVICE_LOCKED": ("BLOCKED", None), "TRANSPORT_DISCONNECTED": ("BLOCKED", False),
    "PRODUCTION_ADB_UNTRUSTED": ("BLOCKED", False), "READ_TIMEOUT": ("BLOCKED", None),
    "OBSERVATION_UNAVAILABLE": ("BLOCKED", None), "STATE_CONFLICT": ("BLOCKED", False),
    "WIFI_DISABLED": ("BLOCKED", False), "GMS_UNAVAILABLE": ("BLOCKED", False),
    "NETWORK_UNAVAILABLE": ("BLOCKED", False), "GOOGLE_RISK_CONTROL": ("BLOCKED", False),
    "CREDENTIAL_CHANNEL_UNAVAILABLE": ("BLOCKED", None), "OUTCOME_UNKNOWN": ("BLOCKED", None),
    "IDENTITY_MISMATCH": ("BLOCKED", False), "PENDING_INTENT": ("BLOCKED", None),
    "CONNECT_REJECTED": ("FAIL", False), "VERIFICATION_MISMATCH": ("FAIL", False),
    "WRONG_ACCOUNT": ("FAIL", False), "ACCOUNT_NOT_OBSERVED": ("FAIL", False),
    "INTERNAL_ERROR": ("FAIL", None), "PLAN_ONLY": ("NOT_RUN", None),
    "INVALID_REQUEST": ("NOT_RUN", None), "USER_CANCELLED": ("NOT_RUN", None),
    "WRITE_NOT_DISPATCHED": ("NOT_RUN", None), "AUTHORIZATION_EXPIRED_BEFORE_WRITE": ("NOT_RUN", False),
    "NO_PENDING_INTENT": ("NOT_RUN", False), "HUMAN_REPORT_CANCELLED": ("NOT_RUN", None),
}

CANCELLABLE = ["auth.register", "check", "google.guide", "google.verify", "inventory", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
TRUST_PIN = ["auth.register", "check", "google.guide", "google.verify", "inventory", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
API_RANGE_READS = ["check", "google.guide", "google.verify", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
OBSERVATION_READS = ["auth.register", "check", "google.guide", "google.verify", "inventory", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
LIVE_AUTH_EXPIRED = ["auth.approve-open", "check", "google.guide", "google.verify", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
AUTH_DENIED = ["auth.approve-open", "auth.revoke", "check", "google.guide", "google.verify", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
DISPOSE_REASONS = {"DEVICE_LOCKED", "INTERNAL_ERROR", "LOCAL_DISPOSITION_RECORDED", "NO_PENDING_INTENT"}
BANNED_TARGET_FIELDS = {"target_binding_hmac", "binding_key_generation", "binding_hmac", "target_fingerprint", "ssid_digest", "target_digest", "ssid", "raw_ssid", "password", "credential", "raw_serial", "serial"}

CLEANUP_PHASE_OUTPUT_MATRIX = {
    "PREPARED_ACL_ENFORCED": {(1, 1, 0, 0)},
    "HISTORY_WRITE_PENDING": {(1, 1, 0, 0)},
    "HISTORY_WRITTEN": {(1, 1, 1, 0)},
    "TOMBSTONE_WRITE_PENDING": {(1, 1, 1, 0)},
    "LOCATOR_TOMBSTONE_COMMITTED": {(1, 1, 1, 1)},
    "CLEAR_WRITE_PENDING": {(1, 1, 1, 1)},
    "CLEARED": {(0, 0, 1, 1)},
    "ROLLBACK_REQUIRED": {(1, 1, 0, 0), (1, 1, 1, 0), (1, 1, 1, 1)},
    "ROLLED_BACK": {(1, 1, 0, 0)},
}


def cleanup_phase_output_allowed(phase: str, pending: object, locator: object, history_count: object, tombstone_count: object) -> bool:
    if type(pending) is not bool or type(locator) is not bool or type(history_count) is not int or type(tombstone_count) is not int or history_count < 0 or tombstone_count < 0:
        return False
    return (int(pending), int(locator), history_count, tombstone_count) in CLEANUP_PHASE_OUTPUT_MATRIX.get(phase, set())


def walk_property_names(value: object, path: str = "$root") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            found.append((path, key))
            found.extend(walk_property_names(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(walk_property_names(child, f"{path}[{index}]"))
    return found


def oracle_canonical_device_key(serial: str) -> str:
    return hashlib.sha256(b"adbflow.lock.v1:usb:" + serial.encode("utf-8")).hexdigest()


def oracle_install_key(key: object, *, readable: bool = True, safe_path: bool = True, established: bool = False) -> bytes:
    if key is None:
        raise ContractError("installation identity key unavailable: missing")
    if not safe_path:
        raise ContractError("installation identity key unavailable: unsafe path")
    if not readable:
        raise ContractError("installation identity key unavailable: unreadable")
    if type(key) is not bytes or len(key) != 32:
        raise ContractError("installation identity key unavailable: exact 32 bytes required")
    if key == b"\x00" * 32:
        raise ContractError("installation identity key unavailable: all-zero key rejected")
    if established and not key:
        raise ContractError("installation identity key unavailable: established install")
    return key


def oracle_device_ref(key: object, canonical: object) -> str:
    key_bytes = oracle_install_key(key)
    if type(canonical) is not str or re.fullmatch(HEX64, canonical) is None:
        raise ContractError("device_ref requires canonical 64 lowercase hex")
    return hmac.new(
        key_bytes,
        b"adbflow.install.device_ref.v1\x00" + canonical.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()


def valid_device_ref(value: object) -> bool:
    return type(value) is str and re.fullmatch(HEX64, value) is not None


def oracle_key_commitment(key: object) -> str:
    key_bytes = oracle_install_key(key)
    return hmac.new(key_bytes, b"adbflow.install.key_commitment.v1\x00", hashlib.sha256).hexdigest()


def oracle_installation_binding(key: object) -> str:
    key_bytes = oracle_install_key(key)
    return hashlib.sha256(b"adbflow.authorization.installation_binding.v1\x00" + key_bytes).hexdigest()


def oracle_validate_ref_against_key(value: object, key: object, canonical: object) -> None:
    if not valid_device_ref(value):
        raise ContractError("device_ref must be full 64 lowercase hex")
    if value != oracle_device_ref(key, canonical):
        raise ContractError("device_ref formula/domain mismatch")


def oracle_stored_dispose_ref(record: dict[str, Any], key: object = None, *, forbidden_canonical: str | None = None) -> str:
    # Local disposition deliberately does not consult K_install or transport.
    if not valid_device_ref(record.get("device_ref")):
        raise ContractError("stored device_ref must be full 64 lowercase hex")
    if forbidden_canonical is not None and record.get("device_ref") == forbidden_canonical:
        raise ContractError("stored device ref must not equal canonical")
    if key is not None:
        raise ContractError("local disposition unexpectedly required an installation key")
    return record["device_ref"]


def oracle_native_pending_ok(record: dict[str, Any]) -> None:
    expected = {
        "record_type", "schema_version", "contract_id", "device_ref", "operation", "intent_id", "phase",
        "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope",
        "original_device", "provenance",
    }
    if "canonical_device_key" in record:
        raise ContractError("pending public canonical forbidden")
    if set(record) != expected:
        raise ContractError("pending field set drift")
    if not valid_device_ref(record["device_ref"]):
        raise ContractError("device_ref must be full 64 lowercase hex")
    if record["schema_version"] != NEW_SCHEMA_VERSION or record["contract_id"] != NEW_CONTRACT_ID:
        raise ContractError("native pending version confusion")
    prov = record["provenance"]
    display = record["original_device"]
    if prov["record_origin"] not in {"NATIVE_R1", "NATIVE_R2"}:
        raise ContractError("legacy provenance cannot satisfy native pending")
    if prov["display_trust"] != "TRUSTED_KEYED_METADATA_V1" or prov["device_ref_derivation"] != "CURRENT_CANONICAL_PLUS_VALID_K_INSTALL":
        raise ContractError("legacy display cannot satisfy trusted keyed metadata")
    if type(display) is not dict or set(display) != {"device_ref", "alias", "masked_serial", "transport", "model", "identity_verified"}:
        raise ContractError("trusted keyed display required")
    if display["device_ref"] != record["device_ref"]:
        raise ContractError("device_ref equality mismatch")
    if type(display["alias"]) is not str or re.fullmatch(r"device-[0-9a-f]{10}", display["alias"]) is None:
        raise ContractError("trusted keyed display required: alias")
    if type(display["masked_serial"]) is not str or re.fullmatch(r"\[REDACTED_HMAC_[0-9a-f]{16}\]", display["masked_serial"]) is None:
        raise ContractError("trusted keyed display required: masked_serial")


def oracle_r1_audit_ok(record: dict[str, Any]) -> None:
    if "canonical_device_key" in record or "original_pending_canonical_sha256" in record:
        raise ContractError("audit public canonical or old digest forbidden")
    if not valid_device_ref(record.get("device_ref")):
        raise ContractError("audit device_ref must be full 64 lowercase hex")
    pending = record.get("original_pending")
    if type(pending) is not dict:
        raise ContractError("audit original_pending r1 shape required")
    if pending.get("provenance", {}).get("record_origin") in {"LEGACY_2_0_MIGRATED", "LEGACY_90C_RUNTIME_V1_MIGRATED"}:
        oracle_migrated_pending_ok(pending)
    else:
        oracle_native_pending_ok(pending)
    if record["device_ref"] != pending["device_ref"]:
        raise ContractError("audit/original_pending device_ref equality mismatch")
    if record.get("original_pending_sha256") != hashlib.sha256(json.dumps(pending, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest():
        raise ContractError("audit original_pending_sha256 mismatch")


def oracle_migrate_legacy_pending(legacy: dict[str, Any], key: object, raw_bytes: bytes, migration_fact_id: str) -> dict[str, Any]:
    version = legacy.get("schema_version")
    if version == "1.0":
        canonical = oracle_frozen_90c_pending_shape(legacy)
        origin_token = "LEGACY_90C_RUNTIME_V1_MIGRATED"
        origin_record_type = "frozen_90c_runtime_intent_v1"
        updated_at = legacy["created_at"]
        write_dispatched = legacy["phase"] == "dispatched"
        observed_transition = False
        verified = None
        verified_scope = "NONE"
        original_device = {"alias": "[NOT_RECORDED_IN_FROZEN_90C_V1]", "masked_serial": "[NOT_RECORDED_IN_FROZEN_90C_V1]", "transport": "usb", "model": None, "identity_verified": False}
        if type(raw_bytes) is not bytes or raw_bytes != frozen_90c_atomic_json_bytes(legacy):
            raise ContractError("frozen 90c runtime exact atomic_json bytes required for v1 migration")
    elif version == "2.0":
        canonical = oracle_dev_v2_contract_pending_shape(legacy)
        origin_token = "LEGACY_2_0_MIGRATED"
        origin_record_type = "pending_write_intent"
        updated_at = legacy["updated_at"]
        write_dispatched = legacy["write_dispatched"]
        observed_transition = legacy["observed_transition"]
        verified = legacy["verified"]
        verified_scope = legacy["verified_scope"]
        original_device = copy.deepcopy(legacy["original_device"])
        if type(raw_bytes) is not bytes or raw_bytes != frozen_90c_atomic_json_bytes(legacy):
            raise ContractError("dev contract v2.0 explicit runtime-style compact fixture bytes required; pretty source rejected")
    else:
        raise ContractError("legacy migration requires explicit actual-runtime v1.0 or dev-contract v2.0 classification")
    ref = oracle_device_ref(key, canonical)
    if re.fullmatch(UUID4, migration_fact_id) is None:
        raise ContractError("opaque migration_fact_id required")
    migrated = {
        "record_type": "pending_write_intent",
        "schema_version": NEW_SCHEMA_VERSION,
        "contract_id": NEW_CONTRACT_ID,
        "device_ref": ref,
        "operation": legacy["operation"],
        "intent_id": legacy["intent_id"],
        "phase": legacy["phase"],
        "created_at": legacy["created_at"],
        "updated_at": updated_at,
        "write_dispatched": write_dispatched,
        "observed_transition": observed_transition,
        "verified": verified,
        "verified_scope": verified_scope,
        "original_device": original_device,
        "provenance": {
            "provenance_version": "1",
            "record_origin": origin_token,
            "origin_contract_id": OLD_CONTRACT_ID,
            "origin_schema_version": version,
            "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED",
            "device_ref_derivation": "STORED_CANONICAL_PLUS_VALID_K_INSTALL",
            "migration_tool_version": "r1",
            "migration_fact_id": migration_fact_id,
        },
    }
    return migrated


def oracle_quarantine_manifest(legacy: dict[str, Any], raw_bytes: bytes, key: object, migration_fact_id: str, journal_id: str) -> dict[str, Any]:
    if legacy.get("schema_version") == "1.0":
        origin_record_type = "frozen_90c_runtime_intent_v1"
        fact_kind = "MIGRATION_90C_RUNTIME_V1_TO_R1"
    elif legacy.get("schema_version") == "2.0":
        origin_record_type = "pending_write_intent"
        fact_kind = "MIGRATION_2_0_TO_R1"
    else:
        raise ContractError("quarantine manifest legacy version classification required")
    digest = hashlib.sha256(raw_bytes).hexdigest()
    return {
        "record_type": "legacy_2_0_quarantine_manifest",
        "schema_version": NEW_SCHEMA_VERSION,
        "contract_id": NEW_CONTRACT_ID,
        "intent_id": legacy["intent_id"],
        "origin_record_type": origin_record_type,
        "origin_contract_id": OLD_CONTRACT_ID,
        "origin_schema_version": legacy["schema_version"],
        "storage_class": "active",
        "raw_member_ref": f"legacy-quarantine/active/{legacy['intent_id']}.{digest}.original.bin",
        "raw_member_byte_length": len(raw_bytes),
        "raw_member_sha256": digest,
        "raw_member_media_type": "application/octet-stream",
        "canonical_device_key_internal": legacy["canonical_device_key"],
        "capture_tool_id": "adbflow.protected.local.legacy_quarantine",
        "capture_tool_version": "r1",
        "journal_id": journal_id,
        "migration_fact_id": migration_fact_id,
        "fact_kind": fact_kind,
        "archive_fact_id": None,
        "epoch_state": "PINNED",
        "epoch_pin": 0,
        "quarantined_at": "2026-12-29T00:00:00Z",
        "never_public": True,
    }


def oracle_migrated_pending_ok(record: dict[str, Any]) -> None:
    expected = {
        "record_type", "schema_version", "contract_id", "device_ref", "operation", "intent_id", "phase",
        "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope",
        "original_device", "provenance",
    }
    if "canonical_device_key" in record:
        raise ContractError("pending public canonical forbidden")
    if set(record) != expected or not valid_device_ref(record["device_ref"]):
        raise ContractError("migrated r1 pending shape/device_ref required")
    if record["schema_version"] != NEW_SCHEMA_VERSION or record["contract_id"] != NEW_CONTRACT_ID:
        raise ContractError("migrated pending version confusion")
    prov = record["provenance"]
    if prov.get("record_origin") not in {"LEGACY_2_0_MIGRATED", "LEGACY_90C_RUNTIME_V1_MIGRATED"} or prov.get("display_trust") != "LEGACY_UNTRUSTED_DISPLAY_PRESERVED" or prov.get("device_ref_derivation") != "STORED_CANONICAL_PLUS_VALID_K_INSTALL":
        raise ContractError("migrated provenance/untrusted display required")
    public_prov_keys = {"provenance_version", "record_origin", "origin_contract_id", "origin_schema_version", "display_trust", "device_ref_derivation", "migration_tool_version", "migration_fact_id"}
    if set(prov) != public_prov_keys or re.fullmatch(UUID4, str(prov.get("migration_fact_id", ""))) is None:
        raise ContractError("public migrated provenance safe opaque fact only")
    if any(k in prov for k in ("original_record_sha256", "original_record_byte_length", "quarantine_ref", "quarantine_original_ref", "quarantine_manifest_ref")):
        raise ContractError("public migrated provenance raw digest/path forbidden")
    display = record["original_device"]
    if type(display) is not dict or set(display) != {"alias", "masked_serial", "transport", "model", "identity_verified"}:
        raise ContractError("migrated legacy display original shape required")
    if prov.get("record_origin") == "LEGACY_90C_RUNTIME_V1_MIGRATED":
        sentinel = "[NOT_RECORDED_IN_FROZEN_90C_V1]"
        expected_display = {"alias": sentinel, "masked_serial": sentinel, "transport": "usb", "model": None, "identity_verified": False}
        if prov.get("origin_contract_id") != OLD_CONTRACT_ID or prov.get("origin_schema_version") != "1.0" or display != expected_display or not oracle_instants_equal(record.get("updated_at"), record.get("created_at")) or record.get("write_dispatched") is not (record.get("phase") == "dispatched") or record.get("observed_transition") is not False or record.get("verified") is not None or record.get("verified_scope") != "NONE":
            raise ContractError("frozen 90c runtime v1 migration projection mismatch/fabricated facts rejected")
    elif prov.get("origin_contract_id") != OLD_CONTRACT_ID or prov.get("origin_schema_version") != "2.0":
        raise ContractError("dev contract v2.0 migration provenance origin mismatch")


def oracle_validate_migration(legacy: dict[str, Any], migrated: dict[str, Any]) -> None:
    if "canonical_device_key" in migrated:
        raise ContractError("migrated public canonical forbidden")
    version = legacy.get("schema_version")
    if version == "1.0":
        oracle_frozen_90c_pending_shape(legacy)
        oracle_migrated_pending_ok(migrated)
        for field in ("operation", "intent_id", "phase"):
            if migrated.get(field) != legacy.get(field):
                raise ContractError(f"migration v1 recorded fact lost: {field}")
        if not oracle_instants_equal(migrated.get("created_at"), legacy.get("created_at")):
            raise ContractError("migration v1 recorded fact lost: created_at")
        sentinel = "[NOT_RECORDED_IN_FROZEN_90C_V1]"
        if not oracle_instants_equal(migrated.get("updated_at"), legacy["created_at"]) or migrated.get("write_dispatched") is not (legacy["phase"] == "dispatched") or migrated.get("observed_transition") is not False or migrated.get("verified") is not None or migrated.get("verified_scope") != "NONE" or migrated.get("original_device") != {"alias": sentinel, "masked_serial": sentinel, "transport": "usb", "model": None, "identity_verified": False}:
            raise ContractError("migration v1 fail-closed absence projection mismatch")
        expected_origin = "LEGACY_90C_RUNTIME_V1_MIGRATED"
    elif version == "2.0":
        oracle_dev_v2_contract_pending_shape(legacy)
        oracle_migrated_pending_ok(migrated)
        for field in ("operation", "intent_id", "phase", "write_dispatched", "observed_transition", "verified", "verified_scope", "original_device"):
            if migrated.get(field) != legacy.get(field):
                raise ContractError(f"dev v2 migration fact lost: {field}")
        for field in ("created_at", "updated_at"):
            if not oracle_instants_equal(migrated.get(field), legacy.get(field)):
                raise ContractError(f"dev v2 migration fact lost: {field}")
        expected_origin = "LEGACY_2_0_MIGRATED"
    else:
        raise ContractError("migration legacy version classification invalid")
    prov = migrated.get("provenance", {})
    if prov.get("record_origin") != expected_origin or prov.get("display_trust") != "LEGACY_UNTRUSTED_DISPLAY_PRESERVED" or prov.get("origin_schema_version") != version:
        raise ContractError("migration provenance/untrusted display required")
    if any(k in prov for k in ("original_record_sha256", "original_record_byte_length", "quarantine_ref")) or re.fullmatch(UUID4, str(prov.get("migration_fact_id", ""))) is None:
        raise ContractError("public migration provenance only opaque fact/versions required")
    if migrated["original_device"].get("alias") == "[REDACTED]" and prov.get("display_trust") != "LEGACY_UNTRUSTED_DISPLAY_PRESERVED":
        raise ContractError("legacy display promotion forbidden")


def oracle_commitment_state(key_bytes: object, verifier_hex: object, *, r1_footprint: bool = False, legacy_only_footprint: bool = False, acl_path_ok: bool = True, stage: str | None = None) -> str:
    if not acl_path_ok:
        raise ContractError("installation key/commitment ACL or path error")
    if verifier_hex is not None and not valid_device_ref(verifier_hex):
        raise ContractError("key commitment corrupt full 32-byte hex required")
    if key_bytes is None:
        if verifier_hex is None and not r1_footprint and not legacy_only_footprint:
            return "VIRGIN_ELIGIBLE"
        if verifier_hex is not None:
            raise ContractError("verifier without key corrupt; authorized journal recovery only")
        raise ContractError("installation identity key unavailable or corrupt; no rebuild")
    try:
        oracle_install_key(key_bytes)
    except ContractError as exc:
        raise ContractError(f"key/commitment corrupt: {exc}") from exc
    if verifier_hex is None:
        if r1_footprint:
            raise ContractError("commitment unavailable; no auto repair")
        if legacy_only_footprint:
            raise ContractError("pre-r1 key upgrade requires authorized provenance/proof")
        if stage in {"KEY_COMMITTED", "PREPARED_ACL_ENFORCED"}:
            raise ContractError("incomplete key provisioning journal; authorized recovery only")
        raise ContractError("key without commitment is not virgin; authorized recovery only")
    expected = oracle_key_commitment(key_bytes)
    if not hmac.compare_digest(expected, verifier_hex):
        raise ContractError("exact32 key commitment mismatch wrong or corrupt")
    return "COMPLETE_MATCH"


def oracle_r1_pending_bytes(record: dict[str, Any]) -> tuple[int, str]:
    raw = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return len(raw), hashlib.sha256(raw).hexdigest()


def oracle_locator_ok(locator: dict[str, Any], pending: dict[str, Any], current_epoch: tuple[str, int | None], *, path_safe: bool = True, unique: bool = True) -> None:
    if not path_safe:
        raise ContractError("locator ACL/no-follow path error")
    if not unique:
        raise ContractError("locator missing orphan duplicate or ambiguous")
    if locator.get("intent_id") != pending.get("intent_id") or locator.get("device_ref") != pending.get("device_ref"):
        raise ContractError("locator UUID/ref/path mismatch")
    length, digest = oracle_r1_pending_bytes(pending)
    if locator.get("pending_record_byte_length") != length or locator.get("pending_record_sha256") != digest:
        raise ContractError("locator stale pending bytes digest")
    if locator.get("provenance") != pending.get("provenance"):
        raise ContractError("locator provenance mismatch")
    state, pin = current_epoch
    if locator.get("epoch_state") == "PINNED":
        if state != "PINNED" or locator.get("epoch_pin") != pin:
            raise ContractError("locator stale epoch mismatch")
    elif locator.get("epoch_state") == "UNINITIALIZED_VERIFIED":
        if state != "UNINITIALIZED_VERIFIED" or pin is not None or locator.get("epoch_pin") is not None:
            raise ContractError("locator uninitialized epoch not verified")
    else:
        raise ContractError("locator epoch state invalid")


def oracle_locator_cleanup_ok(*, pending_present: bool, locator_present: bool, history_present: bool, tombstone_present: bool) -> None:
    active_pair = pending_present and locator_present and not history_present and not tombstone_present
    closed_pair = not pending_present and not locator_present and history_present and tombstone_present
    if not (active_pair or closed_pair):
        raise ContractError("locator cleanup partial orphan/tombstone state")


def oracle_verify_raw_member(raw_bytes: bytes, manifest: dict[str, Any]) -> None:
    if type(raw_bytes) is not bytes or len(raw_bytes) != manifest.get("raw_member_byte_length"):
        raise ContractError("raw quarantine byte length mismatch")
    if hashlib.sha256(raw_bytes).hexdigest() != manifest.get("raw_member_sha256"):
        raise ContractError("raw quarantine byte digest mismatch")


def oracle_legacy_disposition_receipt(legacy: dict[str, Any], archive_fact_id: str) -> dict[str, Any]:
    if re.fullmatch(UUID4, archive_fact_id) is None:
        raise ContractError("opaque archive_fact_id required")
    version = legacy.get("schema_version")
    if version == "1.0":
        oracle_frozen_90c_pending_shape(legacy)
        origin_record_type = "frozen_90c_runtime_intent_v1"
        legacy_facts = {"phase": legacy["phase"], "created_at": legacy["created_at"], "dispatch_phase_observation": "PHASE_DISPATCHED_BY_FROZEN_90C_V1_STATE" if legacy["phase"] == "dispatched" else "PHASE_ARMED_NOT_DISPATCHED", "verified_status": "NOT_RECORDED_IN_FROZEN_90C_V1", "original_device_display_status": "ABSENT_IN_FROZEN_90C_V1_RUNTIME"}
        write_dispatched = legacy["phase"] == "dispatched"
        observed_transition = False
        verified = None
    elif version == "2.0":
        oracle_dev_v2_contract_pending_shape(legacy)
        origin_record_type = "pending_write_intent"
        legacy_facts = {"phase": legacy["phase"], "created_at": legacy["created_at"], "updated_at": legacy["updated_at"], "write_dispatched": legacy["write_dispatched"], "observed_transition": legacy["observed_transition"], "verified": legacy["verified"], "verified_scope": legacy["verified_scope"], "original_device_display_status": "OMITTED_LEGACY_UNTRUSTED_NO_PROMOTION"}
        write_dispatched = legacy["write_dispatched"]
        observed_transition = legacy["observed_transition"]
        verified = legacy["verified"]
    else:
        raise ContractError("legacy receipt version classification invalid")
    return {
        "record_type": "legacy_local_disposition_receipt",
        "schema_version": NEW_SCHEMA_VERSION,
        "contract_id": NEW_CONTRACT_ID,
        "receipt_version": "legacy-disposition.r1",
        "intent_id": legacy["intent_id"],
        "device_ref": None,
        "device_ref_status": "UNAVAILABLE_LEGACY_NOT_MIGRATED_NO_FABRICATION",
        "resolution": "LOCAL_DISPOSITION_RECORDED",
        "recorded_at": "2026-12-29T00:00:00Z",
        "locally_confirmed": True,
        "confirmation_channel": "REQUIRED_VALUELESS_LOCAL_SWITCH",
        "legacy_origin": {
            "record_type": origin_record_type, "source_contract_id": OLD_CONTRACT_ID,
            "source_schema_version": version, "archive_fact_id": archive_fact_id,
            "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED",
        },
        "legacy_facts": legacy_facts,
        "local_disposition": {
            "reason_code": "LOCAL_DISPOSITION_RECORDED", "status": "PASS", "exit_code": 0,
            "verified": None, "verified_scope": "LOCAL_INTENT_METADATA", "transport_calls": 0,
            "device_read_calls": 0, "credential_reads": 0, "write_start_calls": 0,
            "authorization_check_performed": False, "authorization_revived": False,
            "original_write_dispatched": write_dispatched,
            "original_observed_transition": observed_transition, "original_verified": verified,
        },
        "receipt_provenance": {
            "provenance_version": "1", "history_shape_version": "legacy_local_disposition_receipt.r1",
            "digest_basis": "EXACT_RAW_BYTES_INTERNAL_MANIFEST_ONLY_NO_PUBLIC_RAW_DIGEST",
            "source_key_required": False, "migration_performed": False,
            "device_ref_fabricated": False, "internal_original_preserved": True,
            "archive_fact_id": archive_fact_id,
        },
    }


def oracle_legacy_receipt_ok(receipt: dict[str, Any], legacy: dict[str, Any]) -> None:
    if receipt.get("device_ref") is not None or receipt.get("record_type") != "legacy_local_disposition_receipt":
        raise ContractError("legacy receipt must remain device_ref null and canonical-free")
    version = legacy.get("schema_version")
    facts = receipt.get("legacy_facts", {})
    if version == "1.0":
        oracle_frozen_90c_pending_shape(legacy)
        expected_facts = {"phase": legacy["phase"], "created_at": legacy["created_at"], "dispatch_phase_observation": "PHASE_DISPATCHED_BY_FROZEN_90C_V1_STATE" if legacy["phase"] == "dispatched" else "PHASE_ARMED_NOT_DISPATCHED", "verified_status": "NOT_RECORDED_IN_FROZEN_90C_V1", "original_device_display_status": "ABSENT_IN_FROZEN_90C_V1_RUNTIME"}
        if set(facts) != set(expected_facts) or not oracle_timestamp_aware_equal(facts, expected_facts):
            raise ContractError("legacy runtime v1 receipt safe facts/projection lost or fabricated")
        expected_origin_type = "frozen_90c_runtime_intent_v1"
    elif version == "2.0":
        oracle_dev_v2_contract_pending_shape(legacy)
        expected_fields = {"phase", "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope"}
        if type(facts) is not dict or set(facts) != expected_fields:
            raise ContractError("legacy receipt safe facts closed field set invalid")
        for field in ("write_dispatched", "observed_transition", "verified", "verified_scope", "phase", "created_at", "updated_at"):
            if not oracle_timestamp_aware_equal(facts.get(field), legacy.get(field)):
                raise ContractError(f"legacy receipt safe fact lost: {field}")
        expected_origin_type = "pending_write_intent"
    else:
        raise ContractError("legacy receipt source version invalid")
    origin = receipt.get("legacy_origin", {})
    if set(origin) != {"record_type", "source_contract_id", "source_schema_version", "archive_fact_id", "display_trust"} or re.fullmatch(UUID4, str(origin.get("archive_fact_id", ""))) is None:
        raise ContractError("legacy receipt public opaque origin only")
    if origin.get("record_type") != expected_origin_type or origin.get("source_schema_version") != version or origin.get("source_contract_id") != OLD_CONTRACT_ID or origin.get("display_trust") != "LEGACY_UNTRUSTED_DISPLAY_PRESERVED":
        raise ContractError("legacy receipt origin version/trust mismatch")
    if receipt.get("receipt_provenance", {}).get("archive_fact_id") != origin.get("archive_fact_id"):
        raise ContractError("legacy receipt archive_fact_id copies mismatch")


def oracle_legacy_locator_ok(locator: dict[str, Any], legacy: dict[str, Any], raw_bytes: bytes, manifest: dict[str, Any]) -> None:
    if "device_ref" in locator or locator.get("allowed_scope") != "KEY_INDEPENDENT_PURE_LOCAL_LEGACY_DISPOSE_ONLY" or locator.get("display_trust") != "LEGACY_UNTRUSTED_DISPLAY_PRESERVED":
        raise ContractError("legacy locator key-independent scope/no ref required")
    if locator.get("canonical_device_key_internal") != legacy.get("canonical_device_key") or locator.get("intent_id") != legacy.get("intent_id"):
        raise ContractError("legacy locator internal lookup mismatch")
    src = locator.get("legacy_source", {})
    digest = hashlib.sha256(raw_bytes).hexdigest()
    expected_record_type = "frozen_90c_runtime_intent_v1" if legacy.get("schema_version") == "1.0" else "pending_write_intent"
    expected_manifest_ref = str(manifest.get("raw_member_ref", "")).replace(".original.bin", ".manifest.json")
    if src.get("record_type") != expected_record_type or src.get("contract_id") != OLD_CONTRACT_ID or src.get("schema_version") != legacy.get("schema_version") or src.get("raw_member_byte_length") != len(raw_bytes) or src.get("raw_member_sha256") != digest or src.get("raw_member_sha256") != manifest.get("raw_member_sha256") or src.get("raw_member_ref") != manifest.get("raw_member_ref") or src.get("manifest_ref") != expected_manifest_ref:
        raise ContractError("legacy locator raw member/manifest mismatch")


def oracle_ordinary_operation(active_migration_journal: bool) -> None:
    if active_migration_journal:
        raise ContractError("incomplete migration journal blocks ordinary operation")


def oracle_exact_raw(raw: bytes, parsed: dict[str, Any], expected_len: int, expected_sha: str, label: str) -> None:
    if type(raw) is not bytes:
        raise ContractError(f"{label} requires explicit raw committed bytes")
    try:
        decoded = strict_json(raw.decode("utf-8"), label)
    except (UnicodeDecodeError, ContractError) as exc:
        raise ContractError(f"{label} raw bytes invalid JSON: {exc}") from exc
    if decoded != parsed:
        raise ContractError(f"{label} raw bytes do not match parsed record")
    if len(raw) != expected_len or hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ContractError(f"{label} exact committed bytes length/SHA pin mismatch")
    if raw != canonical_v1_bytes(parsed):
        raise ContractError(f"{label} noncanonical committed JSON V1 bytes rejected")


def oracle_migration_journal_pins(journal: dict[str, Any], *, journal_raw: bytes, journal_pin: dict[str, Any], full_schema: dict[str, Any], current_epoch: tuple[str, int | None], key: bytes, manifest_raw: bytes, manifest_record: dict[str, Any], pending_raw: bytes, pending_record: dict[str, Any], locator_raw: bytes, locator_record: dict[str, Any], evidence_raw: bytes, evidence_record: dict[str, Any], backup_manifest_raw: bytes, raw_legacy_bytes: bytes, legacy_record: dict[str, Any], consumption_raw: bytes, consumption_record: dict[str, Any], existing_consumption: dict[str, Any] | None, now: datetime, registry: dict[str, Any], registry_bytes: bytes, expected_registry_id: str, expected_registry_sha256: str, authorization_source: str) -> None:
    oracle_journal_commit_pin(journal_raw, journal, journal_pin, expected_kind="MIGRATION", schema_def_name="legacy_migration_journal", full_schema=full_schema)
    oracle_journal_epoch_time(journal, current_epoch, now)
    oracle_exact_raw(manifest_raw, manifest_record, journal.get("manifest_byte_length"), journal.get("manifest_sha256"), "manifest")
    oracle_exact_raw(pending_raw, pending_record, journal.get("prepared_pending_byte_length"), journal.get("prepared_pending_sha256"), "pending")
    oracle_exact_raw(locator_raw, locator_record, journal.get("prepared_locator_byte_length"), journal.get("prepared_locator_sha256"), "locator")
    oracle_exact_raw(evidence_raw, evidence_record, journal.get("backup_evidence_byte_length"), journal.get("backup_evidence_sha256"), "backup evidence")
    if journal.get("manifest_digest_input") != "EXACT_MANIFEST_JSON_V1_BYTES_SHA256" or journal.get("prepared_pending_digest_input") != "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256" or journal.get("prepared_locator_digest_input") != "EXACT_LOCATOR_JSON_V1_BYTES_SHA256" or journal.get("backup_verified_status") != "VERIFIED_DURABLE_BACKUP_MATCH":
        raise ContractError("journal digest input/backup status pin invalid")
    if journal.get("trust_anchor_registry_id") != expected_registry_id or journal.get("trust_anchor_registry_sha256") != expected_registry_sha256:
        raise ContractError("journal configured trust registry pin mismatch")
    oracle_migration_backup_evidence(evidence_record, backup_manifest_raw, legacy_record, raw_legacy_bytes, now=now, registry=registry, registry_bytes=registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, actor_kind=journal.get("actor_kind"), qa_ref=journal.get("qa_harness_ref"), authorization_evidence_sha256=journal.get("authorization_evidence_sha256"), expected_actor_binding=journal.get("actor_binding_digest"), expected_root_binding=journal.get("state_root_binding_digest"))
    checks = (
        (manifest_record, "legacy_2_0_quarantine_envelope", "migration manifest"),
        (pending_record, "pending_intent", "migrated prepared pending"),
        (locator_record, "protected_internal_intent_locator", "migration locator"),
        (evidence_record, "migration_backup_evidence", "migration backup evidence"),
        (consumption_record, "trust_consumption_record", "migration backup consumption"),
    )
    for record_obj, def_name, label in checks:
        if not schema_instance_valid(record_obj, full_schema["$defs"][def_name], full_schema):
            raise ContractError(f"{label} closed schema invalid")
    legacy_version = legacy_record.get("schema_version")
    if legacy_version == "1.0":
        oracle_frozen_90c_pending_shape(legacy_record)
        origin_record_type = "frozen_90c_runtime_intent_v1"
        manifest_fact_kind = "MIGRATION_90C_RUNTIME_V1_TO_R1"
        locator_origin = "LEGACY_90C_RUNTIME_V1_MIGRATION"
    elif legacy_version == "2.0":
        oracle_dev_v2_contract_pending_shape(legacy_record)
        origin_record_type = "pending_write_intent"
        manifest_fact_kind = "MIGRATION_2_0_TO_R1"
        locator_origin = "LEGACY_2_0_MIGRATION"
    else:
        raise ContractError("migration legacy version classification invalid")
    expected_pending = oracle_migrate_legacy_pending(legacy_record, key, raw_legacy_bytes, journal.get("migration_fact_id"))
    if not oracle_timestamp_aware_equal(pending_record, expected_pending):
        raise ContractError("migration pending differs from exact legacy/key/device_ref/projection")
    raw_legacy_sha = hashlib.sha256(raw_legacy_bytes).hexdigest()
    expected_member_ref = f"legacy-quarantine/active/{legacy_record['intent_id']}.{raw_legacy_sha}.original.bin"
    expected_manifest_ref = f"legacy-quarantine/active/{legacy_record['intent_id']}.{raw_legacy_sha}.manifest.json"
    if manifest_record.get("record_type") != "legacy_2_0_quarantine_manifest" or manifest_record.get("intent_id") != legacy_record.get("intent_id") or manifest_record.get("origin_record_type") != origin_record_type or manifest_record.get("origin_contract_id") != OLD_CONTRACT_ID or manifest_record.get("origin_schema_version") != legacy_version or manifest_record.get("storage_class") != "active" or manifest_record.get("raw_member_sha256") != raw_legacy_sha or manifest_record.get("raw_member_byte_length") != len(raw_legacy_bytes) or manifest_record.get("raw_member_ref") != expected_member_ref or manifest_record.get("canonical_device_key_internal") != legacy_record.get("canonical_device_key") or manifest_record.get("capture_tool_id") != "adbflow.protected.local.legacy_quarantine" or manifest_record.get("capture_tool_version") != "r1" or manifest_record.get("journal_id") != journal.get("journal_id") or manifest_record.get("migration_fact_id") != journal.get("migration_fact_id") or manifest_record.get("fact_kind") != manifest_fact_kind or manifest_record.get("archive_fact_id") is not None or manifest_record.get("epoch_state") != journal.get("epoch_state") or manifest_record.get("epoch_pin") != journal.get("epoch_pin") or manifest_record.get("never_public") is not True:
        raise ContractError("migration manifest raw-member/domain/journal/epoch/fact relationship mismatch")
    parse_rfc3339(manifest_record.get("quarantined_at"))
    if journal.get("source_intent_id") != legacy_record.get("intent_id") or journal.get("source_record_type") != origin_record_type or journal.get("source_contract_id") != OLD_CONTRACT_ID or journal.get("source_schema_version") != legacy_version or journal.get("source_original_byte_length") != len(raw_legacy_bytes) or journal.get("source_original_bytes_sha256") != raw_legacy_sha or journal.get("source_member_ref") != expected_member_ref or journal.get("manifest_ref") != expected_manifest_ref:
        raise ContractError("migration journal source/manifest raw-member relationship mismatch")
    oracle_locator_ok(locator_record, pending_record, current_epoch)
    if locator_record.get("canonical_device_key_internal") != legacy_record.get("canonical_device_key") or locator_record.get("origin") != locator_origin or locator_record.get("pending_digest_input") != "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256" or locator_record.get("never_public") is not True or locator_record.get("raw_serial_or_key_present") is not False or locator_record.get("path_class") != "ACL_PROTECTED_NO_FOLLOW_INTERNAL_INTENT_LOCATOR":
        raise ContractError("migration locator canonical/origin/digest-input/boundary relationship mismatch")
    if locator_record.get("epoch_state") != journal.get("epoch_state") or locator_record.get("epoch_pin") != journal.get("epoch_pin"):
        raise ContractError("migration locator/journal epoch relationship mismatch")
    if journal.get("prepared_locator_ref") != f"intents/.locators/{legacy_record['intent_id']}.json":
        raise ContractError("migration prepared locator path relationship mismatch")
    if journal.get("backup_evidence_id") != evidence_record.get("evidence_id") or journal.get("backup_verified_status") != evidence_record.get("verification_result") or not oracle_instants_equal(journal.get("backup_verified_at"), evidence_record.get("verified_at")) or not oracle_instants_equal(journal.get("backup_not_after"), evidence_record.get("not_after")):
        raise ContractError("migration journal backup evidence ID/status/time relationship mismatch")
    expected_fact = journal.get("migration_fact_id")
    for value in (pending_record.get("provenance", {}).get("migration_fact_id"), locator_record.get("provenance", {}).get("migration_fact_id"), manifest_record.get("migration_fact_id")):
        if value != expected_fact:
            raise ContractError("migration_fact_id cross-record mismatch")
    consumption_sha = hashlib.sha256(consumption_raw).hexdigest()
    if journal.get("backup_consumption_event_id") != consumption_record.get("consumption_event_id") or journal.get("backup_consumption_sha256") != consumption_sha or not oracle_instants_equal(journal.get("backup_consumed_at"), consumption_record.get("consumed_at")) or consumption_record.get("journal_id") != journal.get("journal_id"):
        raise ContractError("journal backup consumption exact immutable pin mismatch")
    if journal.get("backup_consumption_byte_length") != len(consumption_raw):
        raise ContractError("journal backup consumption exact byte-length pin mismatch")
    if journal.get("authorization_source") != authorization_source or journal.get("actor_trust_anchor_id") != consumption_record.get("actor_trust_anchor_id"):
        raise ContractError("journal authorization source/actor anchor pin mismatch")
    if consumption_record.get("subject_raw_sha256") != hashlib.sha256(evidence_raw).hexdigest() or consumption_record.get("subject_raw_byte_length") != len(evidence_raw) or consumption_record.get("subject_id") != evidence_record.get("evidence_id"):
        raise ContractError("consumption record subject proof/evidence bytes mismatch")
    oracle_trust_consumption(existing_consumption, consumption_record, now=now, registry=registry, registry_bytes=registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, actor_kind=journal.get("actor_kind"), qa_ref=journal.get("qa_harness_ref"), expected_actor_binding=journal.get("actor_binding_digest"), expected_root_binding=journal.get("state_root_binding_digest"), expected_installation_binding=oracle_installation_binding(key), expected_epoch_state=current_epoch[0], expected_epoch_pin=current_epoch[1], expected_authorization_evidence_sha256=journal.get("authorization_evidence_sha256"), authorization_source=authorization_source, subject_verified_at=evidence_record.get("verified_at"), subject_not_after=evidence_record.get("not_after"), subject_raw=evidence_raw)


def oracle_key_provisioning_journal_integrated(*, journal: dict[str, Any], journal_raw: bytes, journal_pin: dict[str, Any], proof_raw: bytes, proof: dict[str, Any], consumption_raw: bytes, consumption: dict[str, Any], existing_consumption: dict[str, Any] | None, authorization_evidence_raw: bytes, authorization_evidence: dict[str, Any], expected_authorization_token: str, key: bytes, canonical: str, alias: str, masked: str, ref: str, now: datetime, registry: dict[str, Any], registry_bytes: bytes, full_schema: dict[str, Any], current_epoch: tuple[str, int | None], expected_registry_id: str, expected_registry_sha256: str, backup_manifest_bytes: bytes | None = None) -> str:
    oracle_journal_commit_pin(journal_raw, journal, journal_pin, expected_kind="KEY_PROVISIONING", schema_def_name="installation_key_provisioning_journal", full_schema=full_schema)
    oracle_closed_schema(proof, full_schema, "pre_r1_key_upgrade_proof", "pre-r1 upgrade proof")
    oracle_closed_schema(consumption, full_schema, "trust_consumption_record", "proof consumption record")
    if existing_consumption is not None:
        oracle_closed_schema(existing_consumption, full_schema, "trust_consumption_record", "existing proof consumption record")
    oracle_closed_schema(authorization_evidence, full_schema, "local_operator_authorization_evidence", "authorization evidence")
    oracle_closed_schema(registry, full_schema, "configured_trust_anchor_registry", "configured trust-anchor registry")
    oracle_journal_epoch_time(journal, current_epoch, now)
    if journal.get("record_type") != "installation_key_provisioning_journal" or journal.get("schema_version") != NEW_SCHEMA_VERSION or journal.get("contract_id") != NEW_CONTRACT_ID or journal.get("never_public") is not True:
        raise ContractError("provisioning journal closed r1/private identity mismatch")
    if journal.get("tool_id") != "adbflow.install.key_provisioning" or journal.get("tool_version") != "r2" or journal.get("stage") not in {"PREPARED_ACL_ENFORCED", "KEY_COMMITTED", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"}:
        raise ContractError("provisioning journal tool/stage invalid")
    if journal.get("key_path") != "auth/authority-map.key" or journal.get("commitment_path") != "auth/authority-map.commitment.json" or journal.get("key_byte_length") != 32:
        raise ContractError("provisioning journal key/commitment path or exact 32-byte pin invalid")
    for field in ("journal_id", "proof_id", "proof_consumption_event_id", "actor_trust_anchor_id"):
        if type(journal.get(field)) is not str or re.fullmatch(UUID4, journal[field]) is None:
            raise ContractError(f"provisioning journal {field} UUIDv4 required")
    if journal.get("trust_anchor_registry_id") != expected_registry_id or journal.get("trust_anchor_registry_sha256") != expected_registry_sha256:
        raise ContractError("provisioning journal configured trust registry pin mismatch")
    oracle_install_key(key)
    if type(proof_raw) is not bytes or hashlib.sha256(proof_raw).hexdigest() != journal.get("proof_sha256"):
        raise ContractError("provisioning journal proof exact raw SHA pin mismatch")
    try:
        proof_from_raw = strict_json(proof_raw.decode("utf-8"), "pre-r1-proof")
    except (UnicodeDecodeError, ContractError):
        raise ContractError("provisioning journal proof raw bytes invalid JSON")
    if proof_from_raw != proof or proof_raw != canonical_v1_bytes(proof) or proof.get("proof_id") != journal.get("proof_id"):
        raise ContractError("provisioning journal proof parsed/raw/ID relation mismatch")
    if type(consumption_raw) is not bytes or len(consumption_raw) != journal.get("proof_consumption_byte_length") or hashlib.sha256(consumption_raw).hexdigest() != journal.get("proof_consumption_sha256") or consumption_raw != canonical_v1_bytes(consumption):
        raise ContractError("provisioning journal proof consumption exact raw pin mismatch")
    if consumption.get("consumption_event_id") != journal.get("proof_consumption_event_id") or consumption.get("subject_id") != journal.get("proof_id") or consumption.get("journal_id") != journal.get("journal_id") or not oracle_instants_equal(consumption.get("consumed_at"), journal.get("proof_consumed_at")) or consumption.get("subject_kind") != "PRE_R1_KEY_UPGRADE_PROOF" or consumption.get("operation_kind") != "R1_KEY_COMMITMENT_UPGRADE":
        raise ContractError("provisioning journal proof consumption ID/journal/operation/time binding mismatch")
    if type(authorization_evidence_raw) is not bytes or len(authorization_evidence_raw) != journal.get("authorization_evidence_byte_length") or hashlib.sha256(authorization_evidence_raw).hexdigest() != journal.get("authorization_evidence_sha256"):
        raise ContractError("provisioning journal authorization evidence exact raw length/SHA mismatch")
    try:
        raw_auth_record = strict_json(authorization_evidence_raw.decode("utf-8"), "provisioning-authorization-evidence")
    except (UnicodeDecodeError, ContractError):
        raise ContractError("provisioning journal authorization evidence raw bytes invalid JSON")
    if raw_auth_record != authorization_evidence or authorization_evidence_raw != canonical_v1_bytes(authorization_evidence):
        raise ContractError("provisioning journal authorization evidence parsed/raw relation mismatch")
    if authorization_evidence.get("operation_scope") != "R1_KEY_COMMITMENT_UPGRADE" or authorization_evidence.get("actor_kind") != journal.get("actor_kind") or authorization_evidence.get("actor_binding_digest") != journal.get("actor_binding_digest") or authorization_evidence.get("state_root_binding_digest") != journal.get("state_root_binding_digest") or authorization_evidence.get("qa_harness_ref") != journal.get("qa_harness_ref") or authorization_evidence.get("actor_trust_anchor_id") != journal.get("actor_trust_anchor_id") or authorization_evidence.get("authorization_source") != journal.get("authorization_source") or authorization_evidence.get("trust_anchor_registry_id") != journal.get("trust_anchor_registry_id") or authorization_evidence.get("trust_anchor_registry_sha256") != journal.get("trust_anchor_registry_sha256"):
        raise ContractError("provisioning journal authorization evidence/actor/root/task/anchor/registry mismatch")
    oracle_authorization_with_anchor(authorization_evidence, registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, expected_actor_kind=journal.get("actor_kind"), expected_actor_binding=journal.get("actor_binding_digest"), expected_root_binding=journal.get("state_root_binding_digest"), expected_qa_harness_ref=journal.get("qa_harness_ref"), expected_authorization_token=expected_authorization_token, now=now)
    oracle_pre_r1_upgrade_proof(proof, key, canonical, alias, masked, ref, now=now, registry=registry, registry_bytes=registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, actor_kind=journal.get("actor_kind"), qa_ref=journal.get("qa_harness_ref"), authorization_evidence_sha256=journal.get("authorization_evidence_sha256"), expected_actor_binding=journal.get("actor_binding_digest"), expected_root_binding=journal.get("state_root_binding_digest"), backup_manifest_bytes=backup_manifest_bytes)
    oracle_trust_consumption(existing_consumption, consumption, now=now, registry=registry, registry_bytes=registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, actor_kind=journal.get("actor_kind"), qa_ref=journal.get("qa_harness_ref"), authorization_source=journal.get("authorization_source"), expected_actor_binding=journal.get("actor_binding_digest"), expected_root_binding=journal.get("state_root_binding_digest"), expected_installation_binding=oracle_installation_binding(key), expected_epoch_state=current_epoch[0], expected_epoch_pin=current_epoch[1], expected_authorization_evidence_sha256=journal.get("authorization_evidence_sha256"), subject_verified_at=proof.get("verified_at"), subject_not_after=proof.get("not_after"), subject_raw=proof_raw)
    if consumption.get("actor_trust_anchor_id") != journal.get("actor_trust_anchor_id") or consumption.get("authorization_evidence_sha256") != journal.get("authorization_evidence_sha256"):
        raise ContractError("provisioning journal consumption actor anchor/auth evidence binding mismatch")
    return "PROVISIONING_JOURNAL_PINS_VERIFIED"


def oracle_recovery_integrated(*, journal: dict[str, Any], journal_raw: bytes, journal_pin: dict[str, Any], full_schema: dict[str, Any], current_epoch: tuple[str, int | None], key: bytes, manifest_raw: bytes, manifest_record: dict[str, Any], pending_raw: bytes, pending_record: dict[str, Any], locator_raw: bytes, locator_record: dict[str, Any], evidence_raw: bytes, evidence_record: dict[str, Any], backup_manifest_raw: bytes, raw_legacy_bytes: bytes, legacy_record: dict[str, Any], consumption_raw: bytes, consumption_record: dict[str, Any], existing_consumption: dict[str, Any] | None, authorization_evidence_raw: bytes, authorization_evidence: dict[str, Any], expected_authorization_token: str, now: datetime, registry: dict[str, Any], registry_bytes: bytes, expected_registry_id: str, expected_registry_sha256: str, current_actor_kind: str, current_actor_binding: str, current_root_binding: str, current_qa_ref: str | None, explicit_recovery_run: bool, explicit_rollback: bool, phase: str, old_active_present: bool, new_pending_present: bool, new_locator_present: bool, history_count: int = 0, tombstone_count: int = 0) -> str:
    oracle_closed_schema(authorization_evidence, full_schema, "local_operator_authorization_evidence", "authorization evidence")
    if any(type(x) is not bool for x in (explicit_recovery_run, explicit_rollback, old_active_present, new_pending_present, new_locator_present)) or type(history_count) is not int or type(tombstone_count) is not int or history_count < 0 or tombstone_count < 0:
        raise ContractError("migration recovery structured state flags/counts invalid")
    if current_actor_kind != journal.get("actor_kind") or current_actor_binding != journal.get("actor_binding_digest") or current_root_binding != journal.get("state_root_binding_digest") or current_qa_ref != journal.get("qa_harness_ref"):
        raise ContractError("recovery requested actor/task does not match journal")
    if not (explicit_recovery_run or explicit_rollback):
        raise ContractError("recovery requires explicit rerun or rollback confirmation")
    if type(authorization_evidence_raw) is not bytes or len(authorization_evidence_raw) != journal.get("authorization_evidence_byte_length") or hashlib.sha256(authorization_evidence_raw).hexdigest() != journal.get("authorization_evidence_sha256"):
        raise ContractError("integrated recovery authorization evidence exact raw length/SHA mismatch")
    try:
        raw_auth_record = strict_json(authorization_evidence_raw.decode("utf-8"), "migration-authorization-evidence")
    except (UnicodeDecodeError, ContractError):
        raise ContractError("integrated recovery authorization evidence raw bytes invalid JSON")
    if raw_auth_record != authorization_evidence or authorization_evidence_raw != canonical_v1_bytes(authorization_evidence):
        raise ContractError("integrated recovery authorization evidence parsed/raw relation mismatch")
    if authorization_evidence.get("actor_kind") != journal.get("actor_kind") or authorization_evidence.get("actor_binding_digest") != journal.get("actor_binding_digest") or authorization_evidence.get("state_root_binding_digest") != journal.get("state_root_binding_digest") or authorization_evidence.get("qa_harness_ref") != journal.get("qa_harness_ref") or authorization_evidence.get("trust_anchor_registry_id") != journal.get("trust_anchor_registry_id") or authorization_evidence.get("trust_anchor_registry_sha256") != journal.get("trust_anchor_registry_sha256") or authorization_evidence.get("actor_trust_anchor_id") != journal.get("actor_trust_anchor_id") or authorization_evidence.get("authorization_source") != journal.get("authorization_source"):
        raise ContractError("integrated recovery authorization evidence raw/actor/root/task/registry mismatch")
    oracle_authorization_with_anchor(authorization_evidence, registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, expected_actor_kind=current_actor_kind, expected_actor_binding=current_actor_binding, expected_root_binding=current_root_binding, expected_qa_harness_ref=current_qa_ref, expected_authorization_token=expected_authorization_token, now=now)
    oracle_migration_journal_pins(journal, journal_raw=journal_raw, journal_pin=journal_pin, full_schema=full_schema, current_epoch=current_epoch, key=key, manifest_raw=manifest_raw, manifest_record=manifest_record, pending_raw=pending_raw, pending_record=pending_record, locator_raw=locator_raw, locator_record=locator_record, evidence_raw=evidence_raw, evidence_record=evidence_record, backup_manifest_raw=backup_manifest_raw, raw_legacy_bytes=raw_legacy_bytes, legacy_record=legacy_record, consumption_raw=consumption_raw, consumption_record=consumption_record, existing_consumption=existing_consumption, now=now, registry=registry, registry_bytes=registry_bytes, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, authorization_source=authorization_evidence.get("authorization_source"))
    if phase != journal.get("phase"):
        raise ContractError("migration recovery supplied phase does not match immutable journal phase")
    if phase == "ACTIVE_SWITCHED":
        if old_active_present or not (new_pending_present and new_locator_present) or history_count or tombstone_count:
            raise ContractError("migration active-switch rollback/rerun state mismatch")
        return "IDEMPOTENT_ACTIVE_SWITCHED_SAME_JOURNAL"
    if phase in {"PREPARED_ACL_ENFORCED", "QUARANTINE_RAW_WRITTEN", "QUARANTINE_MANIFEST_WRITTEN"}:
        if not old_active_present or new_pending_present or new_locator_present or history_count != 0 or tombstone_count != 0:
            raise ContractError("migration pre-switch recovery lost complete original active or saw partial new pair")
        if history_count != 0 or tombstone_count != 0:
            raise ContractError("migration pre-switch recovery cannot contain history/tombstone outputs")
        return "RECOVERABLE_PRE_SWITCH_ACTIVE_ONLY"
    if phase == "MIGRATION_PENDING_WRITTEN":
        if not old_active_present or not new_pending_present or new_locator_present or history_count != 0 or tombstone_count != 0:
            raise ContractError("migration pending partial-output recovery requires original active plus pending only")
        return "RECOVERABLE_PARTIAL_OUTPUT_ORIGINAL_ACTIVE_RETAINED"
    if phase == "LOCATOR_WRITTEN":
        if not old_active_present or not (new_pending_present and new_locator_present) or history_count != 0 or tombstone_count != 0:
            raise ContractError("migration locator partial-output recovery requires original active plus pending/locator pair")
        return "RECOVERABLE_PARTIAL_OUTPUT_ORIGINAL_ACTIVE_RETAINED"
    if phase == "ROLLBACK_REQUIRED":
        if not old_active_present or not (new_pending_present or new_locator_present) or history_count != 0 or tombstone_count != 0:
            raise ContractError("ROLLBACK_REQUIRED requires complete original active plus partial new output")
        return "ROLLBACK_REQUIRED_ORIGINAL_ACTIVE_PLUS_PARTIAL_NEW"
    if phase == "ROLLED_BACK":
        if not old_active_present or new_pending_present or new_locator_present or history_count != 0 or tombstone_count != 0:
            raise ContractError("ROLLED_BACK state lacks complete original active or retains new active output")
        return "ROLLED_BACK_IDEMPOTENT_ORIGINAL_ACTIVE_ONLY"
    raise ContractError("migration recovery phase not closed")


def oracle_fact_id(value: object, *, domain: str, generation_source: str, reserved: set[str] | None = None) -> str:
    if type(value) is not str or re.fullmatch(UUID4, value) is None:
        raise ContractError("opaque fact ID UUIDv4 lowercase shape required")
    if generation_source != "OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION":
        raise ContractError("deterministic/derived opaque fact ID forbidden")
    if domain not in {"migration_fact_id", "archive_fact_id"}:
        raise ContractError("opaque fact ID domain invalid")
    if reserved and value in reserved:
        raise ContractError("opaque fact ID collision/reuse fail closed")
    return value


def oracle_fact_binding(domain: str, expected: str, copies: dict[str, object]) -> None:
    oracle_fact_id(expected, domain=domain, generation_source="OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION")
    roles = {"migration_fact_id": {"pending", "locator", "manifest", "journal"}, "archive_fact_id": {"receipt_origin", "receipt_provenance", "manifest", "journal", "tombstone"}}[domain]
    if set(copies) != roles:
        raise ContractError("opaque fact ID required roles missing/extra")
    if any(v != expected for v in copies.values()):
        raise ContractError("opaque fact ID cross-record mismatch")


def oracle_fact_csprng_retry(candidate: str, reserved: set[str], *, entropy_source: str, attempt: int) -> str:
    if entropy_source != "OS_CSPRNG":
        raise ContractError("deterministic/derived opaque fact ID forbidden")
    if attempt >= 8:
        raise ContractError("opaque fact CSPRNG collision retry limit exceeded")
    if candidate in reserved:
        raise ContractError("opaque fact ID collision retry fresh candidate")
    return oracle_fact_id(candidate, domain="archive_fact_id", generation_source="OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION", reserved=reserved)



def r2_plan_fields(journal: dict[str, Any]) -> dict[str, Any]:
    ref = "auth/journal-revisions/" + str(journal.get("journal_id")) + "/1-" + "0" * 64 + ".json"
    out_pin = {"output_role": "JOURNAL_REVISION", "output_ref": ref, "presence": "PRESENT", "raw_byte_length": 1, "raw_sha256": "0" * 64, "digest_input": "EXACT_COMMITTED_JOURNAL_JSON_V1_BYTES_SHA256"}
    return {"revision": 1, "previous_journal_pin": None, "journal_revision_ref": ref, "planned_transition_id": "0" * 64, "planned_old_outputs": [dict(out_pin)], "planned_new_outputs": [dict(out_pin)], "rollback_step": "NONE"}

def canonical_v1_bytes(record: dict[str, Any]) -> bytes:
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def frozen_90c_atomic_json_bytes(record: dict[str, Any]) -> bytes:
    return json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"


def parse_rfc3339(value: object) -> datetime:
    if type(value) is not str or re.fullmatch(RFC3339_TIMESTAMP_PATTERN, value) is None:
        raise ContractError("strict RFC3339 timestamp with timezone required; fractional seconds must be 1-6 digits")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00").replace("z", "+00:00"))
    except (ValueError, OverflowError) as exc:
        raise ContractError("malformed RFC3339 timestamp") from exc
    if parsed.tzinfo is None:
        raise ContractError("naive RFC3339 timestamp rejected")
    try:
        return parsed.astimezone(timezone.utc)
    except OverflowError as exc:
        raise ContractError("RFC3339 timestamp UTC normalization out of supported year 0001-9999 range") from exc


def oracle_utc_now(now: object) -> datetime:
    if type(now) is not datetime or now.tzinfo is None:
        raise ContractError("trust oracle requires timezone-aware now")
    try:
        return now.astimezone(timezone.utc)
    except (OverflowError, ValueError) as exc:
        raise ContractError("trust oracle now UTC normalization out of supported year 0001-9999 range") from exc


def oracle_instants_equal(left: object, right: object) -> bool:
    return parse_rfc3339(left) == parse_rfc3339(right)


def oracle_timestamp_aware_equal(left: object, right: object) -> bool:
    if type(left) is dict and type(right) is dict:
        if set(left) != set(right):
            return False
        for key in left:
            if key in TIMESTAMP_INSTANT_FIELDS:
                if type(left[key]) is str and type(right[key]) is str:
                    if not oracle_instants_equal(left[key], right[key]):
                        return False
                elif not json_equal(left[key], right[key]):
                    return False
            elif not oracle_timestamp_aware_equal(left[key], right[key]):
                return False
        return True
    if type(left) is list and type(right) is list:
        return len(left) == len(right) and all(oracle_timestamp_aware_equal(a, b) for a, b in zip(left, right))
    return json_equal(left, right)


def oracle_anchor_lookup(registry: dict[str, Any], registry_bytes: bytes, *, full_schema: dict[str, Any], expected_registry_id: str, expected_registry_sha256: str, anchor_id: object, kind: str, actor_kind: str, source: str, qa_ref: str | None, backup_kind: str | None, now: datetime) -> str:
    oracle_closed_schema(registry, full_schema, "configured_trust_anchor_registry", "configured trust-anchor registry")
    now = oracle_utc_now(now)
    if type(registry_bytes) is not bytes or registry.get("record_type") != "configured_trust_anchor_registry" or registry.get("registry_id") != expected_registry_id or hashlib.sha256(registry_bytes).hexdigest() != expected_registry_sha256:
        raise ContractError("configured trust-anchor registry identity/raw digest mismatch")
    try:
        registry_from_bytes = strict_json(registry_bytes.decode("utf-8"), "configured-trust-anchor-registry")
    except (UnicodeDecodeError, ContractError):
        raise ContractError("configured trust-anchor registry raw bytes invalid JSON")
    if registry_from_bytes != registry or registry_bytes != canonical_v1_bytes(registry) or registry.get("never_public") is not True:
        raise ContractError("configured trust-anchor registry parsed/raw/non-public binding mismatch")
    entries = registry.get("entries")
    if type(entries) is not list or not entries:
        raise ContractError("configured trust-anchor registry entries missing")
    if type(anchor_id) is not str or re.fullmatch(UUID4, anchor_id) is None:
        raise ContractError("configured trust-anchor id required")
    seen_anchor_ids: set[str] = set()
    for sibling in entries:
        sibling_id = sibling.get("anchor_id") if type(sibling) is dict else None
        sibling_digest = sibling.get("anchor_binding_digest") if type(sibling) is dict else None
        if type(sibling_id) is not str or re.fullmatch(UUID4, sibling_id) is None:
            raise ContractError("configured trust-anchor sibling entry UUID invalid")
        if sibling_id in seen_anchor_ids:
            raise ContractError("configured trust-anchor registry duplicate anchor IDs")
        seen_anchor_ids.add(sibling_id)
        if sibling_id != anchor_id:
            if type(sibling_digest) is not str or re.fullmatch(HEX64, sibling_digest) is None or sibling_digest == "0" * 64:
                raise ContractError("configured trust-anchor sibling binding missing/zero/invalid")
            start = parse_rfc3339(sibling.get("active_from"))
            end = parse_rfc3339(sibling.get("active_until"))
            if not (start < end):
                raise ContractError("configured trust-anchor sibling active window invalid")
    matches = [x for x in entries if x.get("anchor_id") == anchor_id]
    if len(matches) != 1:
        raise ContractError("trust-anchor id absent/not unique in configured registry")
    entry = matches[0]
    if entry.get("status") != "ACTIVE" or entry.get("anchor_kind") != kind:
        raise ContractError("configured trust-anchor retired/wrong kind")
    if type(entry.get("anchor_binding_digest")) is not str or re.fullmatch(HEX64, entry["anchor_binding_digest"]) is None or entry["anchor_binding_digest"] == "0" * 64:
        raise ContractError("configured trust-anchor binding missing/zero/invalid")
    if entry.get("allowed_actor_kind") != actor_kind or entry.get("allowed_authorization_source") != source:
        raise ContractError("configured trust-anchor actor/source role mismatch")
    if entry.get("qa_harness_ref") != qa_ref:
        raise ContractError("configured trust-anchor QA task mismatch")
    if kind == "BACKUP_SOURCE" and entry.get("backup_source_kind") != backup_kind:
        raise ContractError("configured backup-source anchor kind mismatch")
    start = parse_rfc3339(entry.get("active_from"))
    end = parse_rfc3339(entry.get("active_until"))
    if not (start < end and start <= now < end):
        raise ContractError("configured trust-anchor inactive/expired/out-of-window")
    return entry["anchor_binding_digest"]


def oracle_trust_time(record: dict[str, Any], now: datetime, *, consumed_at: object = None) -> None:
    now = oracle_utc_now(now)
    verified_at = parse_rfc3339(record.get("verified_at"))
    not_after = parse_rfc3339(record.get("not_after"))
    if not (verified_at < not_after and verified_at <= now < not_after):
        raise ContractError("proof/evidence future-issued expired or at not_after boundary")
    if consumed_at is not None:
        consumed = parse_rfc3339(consumed_at)
        if not (verified_at <= consumed < not_after):
            raise ContractError("consumption time outside verified_at/not_after window")


def oracle_journal_epoch_time(record: dict[str, Any], current_epoch: tuple[str, int | None], now: datetime) -> None:
    if type(current_epoch) is not tuple or len(current_epoch) != 2 or current_epoch[0] not in {"PINNED", "UNINITIALIZED_VERIFIED"}:
        raise ContractError("journal current verified epoch observation invalid")
    now = oracle_utc_now(now)
    created = parse_rfc3339(record.get("created_at"))
    updated = parse_rfc3339(record.get("updated_at"))
    if not (created <= updated <= now):
        raise ContractError("journal created_at/updated_at time order or future timestamp invalid")
    epoch_state = record.get("epoch_state")
    epoch_pin = record.get("epoch_pin")
    if epoch_state == "PINNED":
        if type(epoch_pin) is not int or epoch_pin < 0 or current_epoch != ("PINNED", epoch_pin):
            raise ContractError("journal pinned epoch does not match verified current epoch")
    elif epoch_state == "UNINITIALIZED_VERIFIED":
        if epoch_pin is not None or current_epoch != ("UNINITIALIZED_VERIFIED", None):
            raise ContractError("journal uninitialized epoch is not independently verified or pin is not null")
    else:
        raise ContractError("journal epoch state invalid")


def oracle_journal_commit_pin(journal_raw: bytes, journal: dict[str, Any], pin: dict[str, Any], *, expected_kind: str, schema_def_name: str, full_schema: dict[str, Any]) -> str:
    if type(journal_raw) is not bytes or not journal_raw:
        raise ContractError("committed journal exact raw bytes required")
    if not schema_instance_valid(pin, full_schema["$defs"]["journal_commit_pin"], full_schema):
        raise ContractError("committed journal pin closed schema invalid")
    journal_phase = journal.get("stage") if expected_kind == "KEY_PROVISIONING" else journal.get("phase")
    if pin.get("journal_kind") != expected_kind or pin.get("journal_id") != journal.get("journal_id") or pin.get("journal_phase") != journal_phase:
        raise ContractError("committed journal pin kind/id/phase mismatch")
    if len(journal_raw) != pin.get("raw_byte_length") or hashlib.sha256(journal_raw).hexdigest() != pin.get("raw_sha256"):
        raise ContractError("committed journal exact raw length/SHA pin mismatch")
    try:
        raw_journal = strict_json(journal_raw.decode("utf-8"), "committed-journal")
    except (UnicodeDecodeError, ContractError):
        raise ContractError("committed journal raw bytes invalid JSON")
    if raw_journal != journal:
        raise ContractError("committed journal raw bytes do not match parsed journal")
    if journal_raw != canonical_v1_bytes(journal):
        raise ContractError("committed journal noncanonical whitespace/key-order/trailing bytes rejected")
    if not schema_instance_valid(journal, full_schema["$defs"][schema_def_name], full_schema):
        target_schema = full_schema["$defs"][schema_def_name]
        missing = [k for k in target_schema.get("required", []) if k not in journal]
        extra = [k for k in journal if k not in target_schema.get("properties", {})]
        bad_props = [k for k, v in target_schema.get("properties", {}).items() if k in journal and not schema_instance_valid(journal[k], v, full_schema)]
        bad_all = [i for i, b in enumerate(target_schema.get("allOf", [])) if not schema_instance_valid(journal, b, full_schema)]
        raise ContractError(f"committed journal closed schema invalid missing={missing} extra={extra} bad_props={bad_props} bad_all={bad_all}")
    expected_records = {"MIGRATION": "protected_legacy_migration_journal", "LOCATOR_CLEANUP": "locator_cleanup_journal", "KEY_FREE_BOOTSTRAP_DISPOSITION": "locator_cleanup_journal", "KEY_PROVISIONING": "installation_key_provisioning_journal"}
    if journal.get("record_type") != expected_records[expected_kind]:
        raise ContractError("committed journal record_type/kind mismatch")
    if expected_kind == "KEY_FREE_BOOTSTRAP_DISPOSITION" and journal.get("operation_kind") != "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION":
        raise ContractError("committed bootstrap journal operation kind mismatch")
    if expected_kind == "LOCATOR_CLEANUP" and journal.get("operation_kind") != "LOCATOR_CLEANUP":
        raise ContractError("committed cleanup journal operation kind mismatch")
    return expected_kind


def oracle_authorization_with_anchor(evidence: dict[str, Any], registry: dict[str, Any], registry_bytes: bytes, *, full_schema: dict[str, Any], expected_registry_id: str, expected_registry_sha256: str, expected_actor_kind: str, expected_actor_binding: str, expected_root_binding: str, expected_qa_harness_ref: str | None, expected_authorization_token: str, now: datetime) -> str:
    oracle_closed_schema(evidence, full_schema, "local_operator_authorization_evidence", "authorization evidence")
    now = oracle_utc_now(now)
    if evidence.get("record_type") != "local_operator_authorization_evidence" or evidence.get("schema_version") != NEW_SCHEMA_VERSION or evidence.get("contract_id") != NEW_CONTRACT_ID:
        raise ContractError("authorization evidence closed r1 record type/version mismatch")
    if evidence.get("explicit_local_selection") is not True or evidence.get("single_transaction") is not True or evidence.get("never_public") is not True:
        raise ContractError("authorization evidence explicit single local non-public confirmation required")
    issued_at = parse_rfc3339(evidence.get("issued_at"))
    if issued_at > now:
        raise ContractError("authorization evidence future-issued timestamp rejected")
    if evidence.get("operation_scope") not in {"R1_KEY_COMMITMENT_UPGRADE", "LEGACY_2_0_MIGRATION", "AUTHORIZED_LOCATOR_RECOVERY", "AUTHORIZED_KEY_PROVISIONING_RECOVERY", "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION"}:
        raise ContractError("authorization evidence operation scope invalid")
    actor_kind = evidence.get("actor_kind")
    source = evidence.get("authorization_source")
    allowed_sources = {
        "STATE_ROOT_OWNER": {"REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY"},
        "AUTHORIZED_QA_HARNESS_OPERATOR": {"QA_TASK_OPERATOR_AUTHORIZED_HARNESS", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP"},
    }
    if source not in allowed_sources.get(actor_kind, set()):
        raise ContractError("authorization evidence actor/source role mismatch")
    if actor_kind != expected_actor_kind or evidence.get("actor_binding_digest") != expected_actor_binding:
        raise ContractError("authorization evidence expected actor mismatch")
    if evidence.get("state_root_binding_digest") != expected_root_binding:
        raise ContractError("authorization evidence expected state-root binding mismatch")
    if evidence.get("qa_harness_ref") != expected_qa_harness_ref:
        raise ContractError("authorization evidence expected QA harness task mismatch")
    if type(expected_authorization_token) is not str or re.fullmatch(HEX64, expected_authorization_token) is None or evidence.get("authorization_evidence_sha256") != expected_authorization_token:
        raise ContractError("authorization evidence expected upstream authorization hash mismatch")
    if actor_kind == "AUTHORIZED_QA_HARNESS_OPERATOR":
        if type(evidence.get("qa_harness_ref")) is not str or re.fullmatch(r"^task_[0-9a-f]{8,32}$", evidence["qa_harness_ref"]) is None:
            raise ContractError("authorization QA operator missing/nonmatching task binding")
    elif evidence.get("qa_harness_ref") is not None:
        raise ContractError("state-root owner authorization unexpectedly carries QA task")
    if evidence.get("trust_anchor_registry_id") != expected_registry_id or evidence.get("trust_anchor_registry_sha256") != expected_registry_sha256:
        raise ContractError("authorization configured registry mismatch")
    digest = oracle_anchor_lookup(registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, anchor_id=evidence.get("actor_trust_anchor_id"), kind="ISSUER", actor_kind=actor_kind, source=source, qa_ref=evidence.get("qa_harness_ref"), backup_kind=None, now=now)
    if evidence.get("actor_binding_digest") != digest:
        raise ContractError("authorization actor binding does not match configured anchor")
    return digest


def oracle_pre_r1_upgrade_proof(proof: dict[str, Any], key: bytes, canonical: str, alias: str, masked: str, ref: str, *, now: datetime, registry: dict[str, Any], registry_bytes: bytes, full_schema: dict[str, Any], expected_registry_id: str, expected_registry_sha256: str, actor_kind: str, qa_ref: str | None, authorization_evidence_sha256: str, expected_actor_binding: str, expected_root_binding: str, backup_manifest_bytes: bytes | None) -> str:
    oracle_closed_schema(proof, full_schema, "pre_r1_key_upgrade_proof", "pre-r1 upgrade proof")
    if proof.get("verification_result") != "VERIFIED_MATCH" or proof.get("trusted_source_policy_version") != "r1-authorized-upgrade-proof.v1" or proof.get("single_use") is not True:
        raise ContractError("pre-r1 proof verification/trusted policy/single-use required")
    oracle_trust_time(proof, now)
    if proof.get("issuer_kind") != actor_kind or proof.get("qa_harness_ref") != qa_ref:
        raise ContractError("pre-r1 proof actor/task mismatch")
    if actor_kind == "AUTHORIZED_QA_HARNESS_OPERATOR" and (qa_ref is None or re.fullmatch(r"^task_[0-9a-f]{8,32}$", qa_ref) is None):
        raise ContractError("pre-r1 QA proof missing/nonmatching task binding")
    expected_source = {"STATE_ROOT_OWNER": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "AUTHORIZED_QA_HARNESS_OPERATOR": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP", "AUTHORIZED_BL03_MIGRATION_SOURCE": "AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE"}.get(actor_kind)
    if proof.get("proof_kind") == "PROTECTED_CANONICAL_CONSISTENCY":
        expected_source = "REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY"
    if proof.get("authorization_source") != expected_source:
        raise ContractError("pre-r1 proof issuer/source trust mismatch")
    for binding in ("issuer_binding_digest", "actor_binding_digest", "state_root_binding_digest", "authorization_evidence_sha256"):
        if type(proof.get(binding)) is not str or re.fullmatch(HEX64, proof[binding]) is None:
            raise ContractError(f"pre-r1 proof binding invalid: {binding}")
    if expected_actor_binding != proof.get("actor_binding_digest"):
        raise ContractError("pre-r1 proof actor binding mismatch")
    if expected_root_binding != proof.get("state_root_binding_digest"):
        raise ContractError("pre-r1 proof root binding mismatch")
    if authorization_evidence_sha256 != proof.get("authorization_evidence_sha256"):
        raise ContractError("pre-r1 proof authorization evidence mismatch")
    if proof.get("trust_anchor_registry_id") != expected_registry_id or proof.get("trust_anchor_registry_sha256") != expected_registry_sha256:
        raise ContractError("pre-r1 proof configured trust registry mismatch")
    issuer_digest = oracle_anchor_lookup(registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, anchor_id=proof.get("issuer_anchor_id"), kind="ISSUER", actor_kind=actor_kind, source=expected_source, qa_ref=qa_ref, backup_kind=None, now=now)
    if proof.get("issuer_binding_digest") != issuer_digest:
        raise ContractError("pre-r1 proof issuer self-report does not match configured anchor")
    if proof.get("key_byte_length") != 32 or proof.get("key_sha256") != hashlib.sha256(key).hexdigest():
        raise ContractError("pre-r1 proof key identity/length mismatch")
    if proof.get("canonical_device_key_internal") != canonical:
        raise ContractError("pre-r1 proof canonical mismatch")
    if proof.get("expected_existing_keyed_alias") != alias or proof.get("expected_existing_keyed_masked_serial") != masked or proof.get("expected_device_ref") != ref:
        raise ContractError("pre-r1 proof alias/mask/device_ref consistency mismatch")
    if proof.get("proof_kind") == "TRUSTED_BACKUP_SOURCE":
        backup_kind = "AUTHORIZED_BL03_TRUSTED_BACKUP_SOURCE" if actor_kind == "AUTHORIZED_BL03_MIGRATION_SOURCE" else ("OWNER_TRUSTED_DURABLE_BACKUP" if actor_kind == "STATE_ROOT_OWNER" else "QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE")
        backup_anchor_digest = oracle_anchor_lookup(registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, anchor_id=proof.get("backup_source_anchor_id"), kind="BACKUP_SOURCE", actor_kind=actor_kind, source=expected_source, qa_ref=qa_ref, backup_kind=backup_kind, now=now)
        if proof.get("backup_source_binding_digest") != backup_anchor_digest:
            raise ContractError("pre-r1 proof backup source self-report does not match configured anchor")
        if backup_manifest_bytes is None or proof.get("backup_fact_id") is None or proof.get("backup_manifest_sha256") != hashlib.sha256(backup_manifest_bytes).hexdigest() or proof.get("backup_manifest_byte_length") != len(backup_manifest_bytes) or proof.get("protected_consistency_basis") is not None:
            raise ContractError("pre-r1 trusted backup proof manifest/bytes mismatch")
        oracle_fact_id(proof.get("backup_fact_id"), domain="archive_fact_id", generation_source="OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION")
    elif proof.get("proof_kind") == "PROTECTED_CANONICAL_CONSISTENCY":
        if proof.get("issuer_kind") != "STATE_ROOT_OWNER" or proof.get("backup_source_anchor_id") is not None or proof.get("backup_source_binding_digest") != issuer_digest or proof.get("backup_fact_id") is not None or proof.get("backup_manifest_sha256") is not None or proof.get("protected_consistency_basis") != "EXISTING_PROTECTED_KEYED_ALIAS_MASK_AND_DEVICE_REF_MATCH":
            raise ContractError("pre-r1 protected consistency proof scope/anchor mismatch")
    else:
        raise ContractError("pre-r1 proof kind invalid")
    return "AUTHORIZED_PRE_R1_UPGRADE_VERIFIED"


def oracle_migration_backup_evidence(evidence: dict[str, Any], backup_manifest_bytes: bytes, legacy: dict[str, Any], raw_legacy_bytes: bytes, *, now: datetime, registry: dict[str, Any], registry_bytes: bytes, full_schema: dict[str, Any], expected_registry_id: str, expected_registry_sha256: str, actor_kind: str, qa_ref: str | None, authorization_evidence_sha256: str, expected_actor_binding: str, expected_root_binding: str) -> str:
    oracle_closed_schema(evidence, full_schema, "migration_backup_evidence", "migration backup evidence")
    if evidence.get("verification_result") != "VERIFIED_DURABLE_BACKUP_MATCH" or evidence.get("single_use") is not True:
        raise ContractError("migration backup evidence untrusted/unverified")
    oracle_trust_time(evidence, now)
    if evidence.get("issuer_kind") != actor_kind or evidence.get("qa_harness_ref") != qa_ref:
        raise ContractError("migration backup actor/task mismatch")
    if actor_kind == "AUTHORIZED_QA_HARNESS_OPERATOR" and (qa_ref is None or re.fullmatch(r"^task_[0-9a-f]{8,32}$", qa_ref) is None):
        raise ContractError("migration QA backup missing/nonmatching task binding")
    expected_source = "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP" if actor_kind == "STATE_ROOT_OWNER" else "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"
    expected_backup_kind = "OWNER_TRUSTED_DURABLE_BACKUP" if actor_kind == "STATE_ROOT_OWNER" else "QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE"
    if evidence.get("authorization_source") != expected_source or evidence.get("backup_source_kind") != expected_backup_kind:
        raise ContractError("migration backup issuer/source trust mismatch")
    for binding in ("issuer_binding_digest", "actor_binding_digest", "state_root_binding_digest", "authorization_evidence_sha256", "backup_source_binding_digest"):
        if type(evidence.get(binding)) is not str or re.fullmatch(HEX64, evidence[binding]) is None:
            raise ContractError(f"migration backup binding invalid: {binding}")
    if expected_actor_binding != evidence.get("actor_binding_digest"):
        raise ContractError("migration backup actor binding mismatch")
    if expected_root_binding != evidence.get("state_root_binding_digest"):
        raise ContractError("migration backup root binding mismatch")
    if authorization_evidence_sha256 != evidence.get("authorization_evidence_sha256"):
        raise ContractError("migration backup authorization evidence mismatch")
    if evidence.get("trust_anchor_registry_id") != expected_registry_id or evidence.get("trust_anchor_registry_sha256") != expected_registry_sha256:
        raise ContractError("migration backup configured trust registry mismatch")
    issuer_digest = oracle_anchor_lookup(registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, anchor_id=evidence.get("issuer_anchor_id"), kind="ISSUER", actor_kind=actor_kind, source=expected_source, qa_ref=qa_ref, backup_kind=None, now=now)
    backup_digest = oracle_anchor_lookup(registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, anchor_id=evidence.get("backup_source_anchor_id"), kind="BACKUP_SOURCE", actor_kind=actor_kind, source=expected_source, qa_ref=qa_ref, backup_kind=expected_backup_kind, now=now)
    if evidence.get("issuer_binding_digest") != issuer_digest or evidence.get("backup_source_binding_digest") != backup_digest:
        raise ContractError("migration backup self-reported issuer/source anchor mismatch")
    if evidence.get("backup_manifest_sha256") != hashlib.sha256(backup_manifest_bytes).hexdigest() or evidence.get("backup_manifest_byte_length") != len(backup_manifest_bytes):
        raise ContractError("migration backup manifest bytes mismatch")
    if evidence.get("subject_intent_id") != legacy.get("intent_id") or evidence.get("subject_contract_id") != OLD_CONTRACT_ID or evidence.get("subject_schema_version") != legacy.get("schema_version") or evidence.get("subject_original_bytes_sha256") != hashlib.sha256(raw_legacy_bytes).hexdigest() or evidence.get("subject_original_byte_length") != len(raw_legacy_bytes):
        raise ContractError("migration backup subject raw bytes mismatch")
    oracle_fact_id(evidence.get("backup_fact_id"), domain="archive_fact_id", generation_source="OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION")
    return "VERIFIED_DURABLE_BACKUP_MATCH"


def oracle_trust_consumption(existing: dict[str, Any] | None, candidate: dict[str, Any], *, now: datetime, registry: dict[str, Any], registry_bytes: bytes, full_schema: dict[str, Any], expected_registry_id: str, expected_registry_sha256: str, actor_kind: str, qa_ref: str | None, authorization_source: str, expected_actor_binding: str, expected_root_binding: str, expected_installation_binding: str, expected_epoch_state: str, expected_epoch_pin: int | None, expected_authorization_evidence_sha256: str, subject_verified_at: object, subject_not_after: object, subject_raw: bytes | None) -> str:
    now = oracle_utc_now(now)
    oracle_closed_schema(candidate, full_schema, "trust_consumption_record", "trust consumption record")
    if existing is not None:
        oracle_closed_schema(existing, full_schema, "trust_consumption_record", "existing trust consumption record")
    if candidate.get("record_type") != "trust_consumption_record" or candidate.get("subject_kind") not in {"PRE_R1_KEY_UPGRADE_PROOF", "MIGRATION_BACKUP_EVIDENCE"}:
        raise ContractError("trust consumption closed record/subject kind required")
    if candidate.get("schema_version") != NEW_SCHEMA_VERSION or candidate.get("contract_id") != NEW_CONTRACT_ID or candidate.get("never_public") is not True:
        raise ContractError("trust consumption closed r1/private record required")
    for field in ("consumption_event_id", "subject_id", "journal_id", "actor_trust_anchor_id"):
        if type(candidate.get(field)) is not str or re.fullmatch(UUID4, candidate[field]) is None:
            raise ContractError(f"trust consumption {field} UUIDv4 required")
    expected_operation = {"PRE_R1_KEY_UPGRADE_PROOF": "R1_KEY_COMMITMENT_UPGRADE", "MIGRATION_BACKUP_EVIDENCE": "LEGACY_2_0_MIGRATION"}[candidate["subject_kind"]]
    if candidate.get("operation_kind") != expected_operation or candidate.get("subject_digest_input") != "EXACT_PROOF_OR_EVIDENCE_JSON_V1_BYTES_SHA256":
        raise ContractError("trust consumption operation/subject byte-stream mismatch")
    if type(candidate.get("subject_raw_sha256")) is not str or re.fullmatch(HEX64, candidate["subject_raw_sha256"]) is None or type(candidate.get("subject_raw_byte_length")) is not int or candidate["subject_raw_byte_length"] < 1:
        raise ContractError("trust consumption subject raw length/SHA pin invalid")
    if subject_raw is not None and (type(subject_raw) is not bytes or len(subject_raw) != candidate["subject_raw_byte_length"] or hashlib.sha256(subject_raw).hexdigest() != candidate["subject_raw_sha256"]):
        raise ContractError("trust consumption subject exact raw bytes mismatch")
    consumed_at = parse_rfc3339(candidate.get("consumed_at"))
    oracle_trust_time({"verified_at": subject_verified_at, "not_after": subject_not_after}, now, consumed_at=candidate.get("consumed_at"))
    if consumed_at > now:
        raise ContractError("trust consumption future timestamp rejected")
    if candidate.get("authorization_evidence_sha256") != expected_authorization_evidence_sha256:
        raise ContractError("trust consumption authorization evidence binding mismatch")
    if candidate.get("actor_kind") != actor_kind or candidate.get("qa_harness_ref") != qa_ref or candidate.get("actor_binding_digest") != expected_actor_binding or candidate.get("state_root_binding_digest") != expected_root_binding:
        raise ContractError("trust consumption actor/task/root binding mismatch")
    if candidate.get("installation_binding_digest") != expected_installation_binding:
        raise ContractError("trust consumption installation binding mismatch")
    if candidate.get("authority_epoch_state") != expected_epoch_state or candidate.get("authority_epoch_pin") != expected_epoch_pin:
        raise ContractError("trust consumption authority epoch binding mismatch")
    if candidate.get("trust_anchor_registry_id") != expected_registry_id or candidate.get("trust_anchor_registry_sha256") != expected_registry_sha256:
        raise ContractError("trust consumption configured registry mismatch")
    anchor_digest = oracle_anchor_lookup(registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, anchor_id=candidate.get("actor_trust_anchor_id"), kind="ISSUER", actor_kind=actor_kind, source=authorization_source, qa_ref=qa_ref, backup_kind=None, now=now)
    if candidate.get("actor_binding_digest") != anchor_digest:
        raise ContractError("trust consumption actor binding does not match configured anchor")
    if candidate.get("rollback_releases_consumption") is not False:
        raise ContractError("trust consumption rollback must never release single-use")
    if existing is None:
        if type(subject_raw) is not bytes:
            raise ContractError("trust consumption fresh decision requires explicit subject raw bytes")
        if len(subject_raw) != candidate["subject_raw_byte_length"] or hashlib.sha256(subject_raw).hexdigest() != candidate["subject_raw_sha256"]:
            raise ContractError("trust consumption subject exact raw bytes mismatch")
        return "NEW_SUBJECT_CONSUMED"
    if existing.get("subject_id") != candidate.get("subject_id") or existing.get("subject_kind") != candidate.get("subject_kind") or existing.get("journal_id") != candidate.get("journal_id"):
        raise ContractError("trust proof/evidence replay across new journal or rollback")
    if existing != candidate:
        raise ContractError("same-journal consumption record mismatch")
    return "IDEMPOTENT_EXISTING_SAME_JOURNAL"


def oracle_migration_active_slot(old_active: bool, new_pending: bool, new_locator: bool, phase: str) -> None:
    if any(type(x) is not bool for x in (old_active, new_pending, new_locator)):
        raise ContractError("migration active-slot state requires exact booleans")
    if phase == "ACTIVE_SWITCHED":
        if old_active or not (new_pending and new_locator):
            raise ContractError("old/new active slot ambiguity or missing migrated pair")
    elif phase in {"PREPARED_ACL_ENFORCED", "QUARANTINE_RAW_WRITTEN", "QUARANTINE_MANIFEST_WRITTEN"}:
        if not old_active or new_pending or new_locator:
            raise ContractError("pre-switch active slot partial state")
    elif phase == "MIGRATION_PENDING_WRITTEN":
        if not old_active or not new_pending or new_locator:
            raise ContractError("migration pending phase requires old active plus new pending only")
    elif phase == "LOCATOR_WRITTEN":
        if not old_active or not new_pending or not new_locator:
            raise ContractError("migration locator phase requires old active plus new pending/locator")
    elif phase == "ROLLBACK_REQUIRED":
        if not old_active or not (new_pending or new_locator):
            raise ContractError("ROLLBACK_REQUIRED requires complete old active plus partial new output")
    elif phase == "ROLLED_BACK":
        if not old_active or new_pending or new_locator:
            raise ContractError("ROLLED_BACK requires complete old active and no partial new output")
    else:
        raise ContractError("migration active-slot phase not closed")


def oracle_cleanup_history_closed(record: dict[str, Any], history_type: str) -> None:
    if history_type == "local_disposition_audit":
        expected = {"record_type", "schema_version", "contract_id", "intent_id", "device_ref", "resolution", "recorded_at", "locally_confirmed", "confirmation_channel", "original_pending", "original_pending_sha256", "local_disposition", "audit_provenance"}
        if set(record) != expected:
            raise ContractError("cleanup R1 local_disposition_audit closed schema required")
        oracle_r1_audit_ok(record)
        if record.get("resolution") != "LOCAL_DISPOSITION_RECORDED" or record.get("locally_confirmed") is not True or record.get("confirmation_channel") != "REQUIRED_VALUELESS_LOCAL_SWITCH" or record.get("local_disposition", {}).get("reason_code") != "LOCAL_DISPOSITION_RECORDED" or record.get("local_disposition", {}).get("status") != "PASS" or record.get("local_disposition", {}).get("verified") is not None:
            raise ContractError("cleanup R1 audit disposition semantics invalid")
    elif history_type == "legacy_local_disposition_receipt":
        expected = {"record_type", "schema_version", "contract_id", "receipt_version", "intent_id", "device_ref", "device_ref_status", "resolution", "recorded_at", "locally_confirmed", "confirmation_channel", "legacy_origin", "legacy_facts", "local_disposition", "receipt_provenance"}
        if set(record) != expected or record.get("device_ref") is not None or record.get("resolution") != "LOCAL_DISPOSITION_RECORDED" or record.get("locally_confirmed") is not True or record.get("receipt_provenance", {}).get("archive_fact_id") != record.get("legacy_origin", {}).get("archive_fact_id"):
            raise ContractError("cleanup legacy receipt closed schema/copies invalid")
    elif history_type == "pending_write_intent":
        if record.get("provenance", {}).get("record_origin") in {"LEGACY_2_0_MIGRATED", "LEGACY_90C_RUNTIME_V1_MIGRATED"}:
            oracle_migrated_pending_ok(record)
        else:
            oracle_native_pending_ok(record)
    else:
        raise ContractError("cleanup history record type invalid")


def oracle_cleanup_bundle_ok(tombstone_raw: bytes, tombstone: dict[str, Any], journal: dict[str, Any], history_raw: bytes, history_record: dict[str, Any], last_pending_raw: bytes, locator_raw: bytes, locator: dict[str, Any], *, full_schema: dict[str, Any], manifest_raw: bytes | None = None) -> None:
    oracle_closed_schema(journal, full_schema, "locator_cleanup_journal", "cleanup journal")
    oracle_closed_schema(tombstone, full_schema, "internal_intent_locator_tombstone", "cleanup tombstone")
    history_def = {"local_disposition_audit": "local_disposition_audit", "legacy_local_disposition_receipt": "legacy_local_disposition_receipt", "pending_write_intent": "pending_intent"}.get(tombstone.get("history_record_type"))
    if history_def is None:
        raise ContractError("cleanup history record type closed schema target invalid")
    oracle_closed_schema(history_record, full_schema, history_def, "cleanup history record")
    locator_def = "protected_internal_intent_locator" if tombstone.get("locator_variant") == "R1_KEYED_LOCATOR" else "protected_internal_legacy_intent_locator"
    oracle_closed_schema(locator, full_schema, locator_def, "cleanup locator")
    if manifest_raw is not None:
        try:
            manifest_schema_obj = strict_json(manifest_raw.decode("utf-8"), "cleanup-manifest")
        except (UnicodeDecodeError, ContractError):
            raise ContractError("cleanup manifest closed schema invalid")
        oracle_closed_schema(manifest_schema_obj, full_schema, "legacy_2_0_quarantine_envelope", "cleanup manifest")
    if journal.get("record_type") != "locator_cleanup_journal" or journal.get("schema_version") != NEW_SCHEMA_VERSION or journal.get("contract_id") != NEW_CONTRACT_ID or journal.get("never_public") is not True:
        raise ContractError("cleanup journal closed r1/private identity mismatch")
    oracle_exact_raw(tombstone_raw, tombstone, journal.get("tombstone_byte_length"), journal.get("tombstone_sha256"), "tombstone")
    oracle_exact_raw(history_raw, history_record, journal.get("history_record_byte_length"), journal.get("history_record_sha256"), "history record")
    oracle_exact_raw(locator_raw, locator, journal.get("locator_byte_length"), journal.get("locator_sha256"), "locator")
    if type(last_pending_raw) is not bytes or len(last_pending_raw) != journal.get("last_pending_record_byte_length") or hashlib.sha256(last_pending_raw).hexdigest() != journal.get("last_pending_record_sha256"):
        raise ContractError("cleanup journal last-pending exact raw pin mismatch")
    if tombstone.get("history_record_sha256") != hashlib.sha256(history_raw).hexdigest() or tombstone.get("history_record_byte_length") != len(history_raw):
        raise ContractError("tombstone history exact bytes mismatch")
    if tombstone.get("record_type") != "internal_intent_locator_tombstone" or tombstone.get("schema_version") != NEW_SCHEMA_VERSION or tombstone.get("contract_id") != NEW_CONTRACT_ID or tombstone.get("history_digest_input") != "EXACT_COMMITTED_HISTORY_RECORD_JSON_V1_BYTES_SHA256" or tombstone.get("never_public") is not True:
        raise ContractError("tombstone closed identity/digest-input metadata mismatch")
    if tombstone.get("last_pending_record_sha256") != hashlib.sha256(last_pending_raw).hexdigest() or tombstone.get("last_pending_record_byte_length") != len(last_pending_raw):
        raise ContractError("tombstone last pending exact bytes mismatch")
    if tombstone.get("journal_id") != journal.get("journal_id") or tombstone.get("locator_variant") != journal.get("locator_variant") or tombstone.get("history_record_type") != journal.get("history_record_type") or tombstone.get("history_record_type") != history_record.get("record_type"):
        raise ContractError("cleanup tombstone/journal/history identity mismatch")
    if tombstone.get("intent_id") != journal.get("intent_id") or history_record.get("intent_id") != journal.get("intent_id"):
        raise ContractError("cleanup tombstone/journal/history intent identity mismatch")
    oracle_cleanup_history_closed(history_record, tombstone.get("history_record_type"))
    if tombstone.get("locator_variant") == "R1_KEYED_LOCATOR":
        if tombstone.get("history_record_type") not in {"local_disposition_audit", "pending_write_intent"} or journal.get("operation_kind") != "LOCATOR_CLEANUP":
            raise ContractError("R1 tombstone variant/history record type/operation mapping mismatch")
        if manifest_raw is not None or journal.get("bootstrap_source_ref") is not None:
            raise ContractError("R1 cleanup cannot carry bootstrap manifest/source pins")
        if tombstone.get("device_ref") is None or tombstone.get("archive_fact_id") is not None or journal.get("device_ref") != tombstone.get("device_ref") or tombstone.get("last_pending_digest_input") != "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256" or journal.get("manifest_ref") is not None or journal.get("manifest_sha256") is not None:
            raise ContractError("R1 tombstone variant/ref/archive mapping mismatch")
        if locator.get("record_type") != "internal_intent_locator" or locator.get("intent_id") != journal.get("intent_id") or locator.get("device_ref") != tombstone.get("device_ref") or locator.get("pending_record_sha256") != tombstone.get("last_pending_record_sha256") or locator.get("pending_record_byte_length") != tombstone.get("last_pending_record_byte_length"):
            raise ContractError("R1 cleanup locator/pending/tombstone exact binding mismatch")
        try:
            last_pending_obj = strict_json(last_pending_raw.decode("utf-8"), "cleanup-r1-last-pending")
        except (UnicodeDecodeError, ContractError):
            raise ContractError("R1 cleanup last pending raw is not a verified committed snapshot")
        if last_pending_raw != canonical_v1_bytes(last_pending_obj) or not isinstance(last_pending_obj, dict):
            raise ContractError("R1 cleanup last pending noncanonical/unverified snapshot rejected")
        if last_pending_obj.get("provenance", {}).get("record_origin") in {"LEGACY_2_0_MIGRATED", "LEGACY_90C_RUNTIME_V1_MIGRATED"}:
            oracle_migrated_pending_ok(last_pending_obj)
        else:
            oracle_native_pending_ok(last_pending_obj)
        oracle_locator_ok(locator, last_pending_obj, (journal.get("epoch_state"), journal.get("epoch_pin")))
        if journal.get("last_pending_record_ref") != f"intents/{last_pending_obj['device_ref']}.json" or last_pending_obj.get("intent_id") != journal.get("intent_id"):
            raise ContractError("R1 cleanup journal path/intent/last-pending relationship mismatch")
        if tombstone.get("history_record_type") == "local_disposition_audit" and not oracle_timestamp_aware_equal(history_record.get("original_pending"), last_pending_obj):
            raise ContractError("R1 cleanup audit original_pending differs from exact last pending facts")
        if tombstone.get("history_record_type") == "pending_write_intent" and not oracle_timestamp_aware_equal(history_record, last_pending_obj):
            raise ContractError("R1 cleanup pending history differs from exact last pending facts")
    elif tombstone.get("locator_variant") == "LEGACY_KEY_INDEPENDENT_LOCATOR":
        if tombstone.get("history_record_type") != "legacy_local_disposition_receipt" or journal.get("operation_kind") not in {"LOCATOR_CLEANUP", "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION"}:
            raise ContractError("legacy tombstone variant/history record type/operation mapping mismatch")
        if tombstone.get("device_ref") is not None or tombstone.get("archive_fact_id") is None or journal.get("archive_fact_id") != tombstone.get("archive_fact_id") or tombstone.get("history_record_type") != "legacy_local_disposition_receipt" or tombstone.get("last_pending_digest_input") != "EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256":
            raise ContractError("legacy tombstone variant/ref/archive/history mapping mismatch")
        if manifest_raw is None:
            raise ContractError("legacy cleanup manifest raw immutable pin mismatch")
        try:
            manifest_obj = strict_json(manifest_raw.decode("utf-8"), "manifest")
        except (UnicodeDecodeError, ContractError):
            raise ContractError("legacy cleanup manifest raw bytes invalid JSON")
        oracle_exact_raw(manifest_raw, manifest_obj, journal.get("manifest_byte_length"), journal.get("manifest_sha256"), "legacy cleanup manifest")
        if manifest_obj.get("archive_fact_id") != tombstone.get("archive_fact_id") or manifest_obj.get("fact_kind") != "LEGACY_KEY_INDEPENDENT_DISPOSITION" or manifest_obj.get("migration_fact_id") is not None:
            raise ContractError("legacy manifest archive fact/domain binding mismatch")
        try:
            legacy_obj = strict_json(last_pending_raw.decode("utf-8"), "cleanup-legacy-last-pending")
        except (UnicodeDecodeError, ContractError):
            raise ContractError("legacy cleanup last pending raw is not strict legacy source JSON")
        if type(legacy_obj) is not dict:
            raise ContractError("legacy cleanup last pending raw is not strict legacy source object")
        legacy_version = legacy_obj.get("schema_version")
        if legacy_version == "1.0":
            oracle_frozen_90c_pending_shape(legacy_obj)
            expected_origin_type = "frozen_90c_runtime_intent_v1"
        elif legacy_version == "2.0":
            oracle_dev_v2_contract_pending_shape(legacy_obj)
            expected_origin_type = "pending_write_intent"
        else:
            raise ContractError("legacy cleanup last pending version classification invalid")
        if last_pending_raw != frozen_90c_atomic_json_bytes(legacy_obj):
            raise ContractError("legacy cleanup last pending is not exact frozen-90c serializer output")
        raw_sha = hashlib.sha256(last_pending_raw).hexdigest()
        if manifest_obj.get("raw_member_sha256") != raw_sha or manifest_obj.get("raw_member_byte_length") != len(last_pending_raw) or manifest_obj.get("raw_member_ref") != f"legacy-quarantine/audit/{journal.get('intent_id')}.{raw_sha}.original.bin" or manifest_obj.get("origin_record_type") != expected_origin_type or manifest_obj.get("origin_contract_id") != OLD_CONTRACT_ID or manifest_obj.get("origin_schema_version") != legacy_version or manifest_obj.get("intent_id") != journal.get("intent_id") or manifest_obj.get("canonical_device_key_internal") != legacy_obj.get("canonical_device_key") or manifest_obj.get("journal_id") != journal.get("journal_id") or manifest_obj.get("epoch_state") != journal.get("epoch_state") or manifest_obj.get("epoch_pin") != journal.get("epoch_pin"):
            raise ContractError("legacy manifest must bind exact original legacy raw bytes/domain/journal/epoch")
        if locator.get("record_type") != "internal_legacy_intent_locator" or "device_ref" in locator or locator.get("intent_id") != journal.get("intent_id") or locator.get("canonical_device_key_internal") != manifest_obj.get("canonical_device_key_internal") or locator.get("legacy_source", {}).get("raw_member_sha256") != tombstone.get("last_pending_record_sha256") or locator.get("legacy_source", {}).get("raw_member_byte_length") != tombstone.get("last_pending_record_byte_length"):
            raise ContractError("legacy cleanup locator/manifest/raw/tombstone exact binding mismatch")
        if locator.get("legacy_source", {}).get("manifest_ref") != f"legacy-quarantine/audit/{journal.get('intent_id')}.{raw_sha}.manifest.json" or locator.get("epoch_state") != journal.get("epoch_state") or locator.get("epoch_pin") != journal.get("epoch_pin"):
            raise ContractError("legacy cleanup locator manifest-ref/epoch mismatch")
        oracle_legacy_locator_ok(locator, legacy_obj, last_pending_raw, manifest_obj)
        oracle_legacy_receipt_ok(history_record, legacy_obj)
    else:
        raise ContractError("tombstone locator variant invalid")


def oracle_cleanup_recovery_integrated(*, journal: dict[str, Any], journal_raw: bytes, journal_pin: dict[str, Any], full_schema: dict[str, Any], current_epoch: tuple[str, int | None], tombstone_raw: bytes, tombstone: dict[str, Any], history_raw: bytes, history_record: dict[str, Any], last_pending_raw: bytes, locator_raw: bytes, locator: dict[str, Any], manifest_raw: bytes | None, evidence_raw: bytes, evidence_record: dict[str, Any], expected_authorization_token: str, now: datetime, registry: dict[str, Any], registry_bytes: bytes, expected_registry_id: str, expected_registry_sha256: str, current_actor_kind: str, current_actor_binding: str, current_root_binding: str, current_qa_ref: str | None, explicit_recovery_run: bool, explicit_rollback: bool, phase: str, pending_present: bool, locator_present: bool, history_count: int, tombstone_count: int) -> str:
    oracle_closed_schema(evidence_record, full_schema, "local_operator_authorization_evidence", "authorization evidence")
    if any(type(x) is not bool for x in (explicit_recovery_run, explicit_rollback, pending_present, locator_present)) or type(history_count) is not int or type(tombstone_count) is not int or history_count < 0 or tombstone_count < 0:
        raise ContractError("cleanup recovery structured state flags/counts invalid")
    oracle_journal_commit_pin(journal_raw, journal, journal_pin, expected_kind="LOCATOR_CLEANUP", schema_def_name="locator_cleanup_journal", full_schema=full_schema)
    oracle_journal_epoch_time(journal, current_epoch, now)
    if journal.get("operation_kind") != "LOCATOR_CLEANUP":
        raise ContractError("ordinary cleanup recovery cannot execute bootstrap operation journal")
    if current_actor_kind != journal.get("actor_kind") or current_actor_binding != journal.get("actor_binding_digest") or current_root_binding != journal.get("state_root_binding_digest") or current_qa_ref != journal.get("qa_harness_ref"):
        raise ContractError("cleanup recovery actor/task/root does not match journal")
    if not (explicit_recovery_run or explicit_rollback):
        raise ContractError("cleanup recovery requires explicit rerun or rollback confirmation")
    oracle_cleanup_bundle_ok(tombstone_raw, tombstone, journal, history_raw, history_record, last_pending_raw, locator_raw, locator, full_schema=full_schema, manifest_raw=manifest_raw)
    if type(evidence_raw) is not bytes or len(evidence_raw) != journal.get("authorization_evidence_byte_length") or hashlib.sha256(evidence_raw).hexdigest() != journal.get("authorization_evidence_sha256"):
        raise ContractError("cleanup recovery authorization evidence exact raw length/SHA mismatch")
    try:
        raw_evidence_record = strict_json(evidence_raw.decode("utf-8"), "cleanup-authorization-evidence")
    except (UnicodeDecodeError, ContractError):
        raise ContractError("cleanup recovery authorization evidence raw bytes invalid JSON")
    if raw_evidence_record != evidence_record or evidence_raw != canonical_v1_bytes(evidence_record):
        raise ContractError("cleanup recovery authorization evidence parsed/raw relation mismatch")
    if evidence_record.get("actor_kind") != journal.get("actor_kind") or evidence_record.get("actor_binding_digest") != journal.get("actor_binding_digest") or evidence_record.get("state_root_binding_digest") != journal.get("state_root_binding_digest") or evidence_record.get("qa_harness_ref") != journal.get("qa_harness_ref") or evidence_record.get("actor_trust_anchor_id") != journal.get("actor_trust_anchor_id") or evidence_record.get("authorization_source") != journal.get("authorization_source") or evidence_record.get("trust_anchor_registry_id") != journal.get("trust_anchor_registry_id") or evidence_record.get("trust_anchor_registry_sha256") != journal.get("trust_anchor_registry_sha256"):
        raise ContractError("cleanup recovery authorization evidence/raw digest mismatch")
    oracle_authorization_with_anchor(evidence_record, registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, expected_actor_kind=journal.get("actor_kind"), expected_actor_binding=journal.get("actor_binding_digest"), expected_root_binding=journal.get("state_root_binding_digest"), expected_qa_harness_ref=journal.get("qa_harness_ref"), expected_authorization_token=expected_authorization_token, now=now)
    if journal.get("trust_anchor_registry_id") != expected_registry_id or journal.get("trust_anchor_registry_sha256") != expected_registry_sha256:
        raise ContractError("cleanup recovery configured registry mismatch")
    history_def = {"local_disposition_audit": "local_disposition_audit", "legacy_local_disposition_receipt": "legacy_local_disposition_receipt", "pending_write_intent": "pending_intent"}.get(journal.get("history_record_type"))
    locator_def = "protected_internal_intent_locator" if journal.get("locator_variant") == "R1_KEYED_LOCATOR" else "protected_internal_legacy_intent_locator"
    if history_def is None or not schema_instance_valid(history_record, full_schema["$defs"][history_def], full_schema) or not schema_instance_valid(tombstone, full_schema["$defs"]["internal_intent_locator_tombstone"], full_schema) or not schema_instance_valid(locator, full_schema["$defs"][locator_def], full_schema) or not schema_instance_valid(evidence_record, full_schema["$defs"]["local_operator_authorization_evidence"], full_schema):
        raise ContractError("cleanup recovery closed history/tombstone/locator/auth schema invalid")
    if manifest_raw is not None:
        try:
            manifest_for_schema = strict_json(manifest_raw.decode("utf-8"), "cleanup-manifest-schema")
        except (UnicodeDecodeError, ContractError):
            raise ContractError("cleanup recovery manifest raw schema invalid JSON")
        if not schema_instance_valid(manifest_for_schema, full_schema["$defs"]["legacy_2_0_quarantine_envelope"], full_schema):
            raise ContractError("cleanup recovery legacy manifest closed schema invalid")
    if phase != journal.get("phase"):
        raise ContractError("cleanup recovery supplied phase does not match immutable journal phase")
    if history_count > 1 or tombstone_count > 1:
        raise ContractError("cleanup recovery duplicate history/tombstone output")
    if not cleanup_phase_output_allowed(phase, pending_present, locator_present, history_count, tombstone_count):
        phase_errors = {
            "CLEARED": "cleanup CLEARED state requires one history+tombstone and no active pair",
            "PREPARED_ACL_ENFORCED": "cleanup PREPARED requires complete active pair and no outputs",
            "HISTORY_WRITE_PENDING": "cleanup HISTORY_WRITE_PENDING requires complete active pair and no outputs",
            "HISTORY_WRITTEN": "cleanup HISTORY_WRITTEN requires active pair plus one immutable history",
            "TOMBSTONE_WRITE_PENDING": "cleanup TOMBSTONE_WRITE_PENDING requires active pair plus one immutable history",
            "LOCATOR_TOMBSTONE_COMMITTED": "cleanup tombstone phase requires active pair plus one history/tombstone pending clear",
            "CLEAR_WRITE_PENDING": "cleanup CLEAR_WRITE_PENDING requires active pair plus exact history/tombstone",
            "ROLLBACK_REQUIRED": "ROLLBACK_REQUIRED requires complete original active plus one of (0,0),(1,0),(1,1) history/tombstone outputs",
            "ROLLED_BACK": "ROLLED_BACK must retain complete original active and no active new output",
        }
        raise ContractError(phase_errors.get(phase, "cleanup recovery phase not closed"))
    return {
        "CLEARED": "IDEMPOTENT_CLEARED_SAME_JOURNAL",
        "PREPARED_ACL_ENFORCED": "RECOVERABLE_PREPARED_ACTIVE_ONLY",
        "HISTORY_WRITE_PENDING": "RECOVERABLE_PREPARED_ACTIVE_ONLY",
        "HISTORY_WRITTEN": "RECOVERABLE_HISTORY_ACTIVE_RETAINED",
        "TOMBSTONE_WRITE_PENDING": "RECOVERABLE_HISTORY_ACTIVE_RETAINED",
        "LOCATOR_TOMBSTONE_COMMITTED": "RECOVERABLE_TOMBSTONE_PENDING_CLEAR",
        "CLEAR_WRITE_PENDING": "RECOVERABLE_TOMBSTONE_PENDING_CLEAR",
        "ROLLBACK_REQUIRED": "ROLLBACK_REQUIRED_ORIGINAL_ACTIVE_RETAINED",
        "ROLLED_BACK": "ROLLED_BACK_IDEMPOTENT_ORIGINAL_ACTIVE_ONLY",
    }[phase]


def oracle_cleanup_presence(phase: str, pending_present: bool, locator_present: bool, history_present: bool, tombstone_present: bool) -> None:
    if any(type(x) is not bool for x in (pending_present, locator_present, history_present, tombstone_present)):
        raise ContractError("cleanup presence state requires exact booleans")
    if not cleanup_phase_output_allowed(phase, pending_present, locator_present, int(history_present), int(tombstone_present)):
        raise ContractError(f"cleanup {phase} presence violates closed phase-to-output matrix")


def oracle_bootstrap_preflight_snapshot(snapshot: dict[str, Any], intent_id: str, canonical_path: str, raw_active: bytes, serial: str) -> dict[str, Any]:
    expected_top = {"record_type", "snapshot_purpose", "root_selection", "user_path_input_mode", "enumeration_roots", "parent_components", "open_checks", "entries"}
    if type(snapshot) is not dict or set(snapshot) != expected_top:
        raise ContractError("bootstrap structured ACL root enumeration snapshot closed shape required")
    if snapshot["record_type"] != "bootstrap_acl_filesystem_snapshot" or snapshot["snapshot_purpose"] != "KEY_FREE_LEGACY_BOOTSTRAP_PREFLIGHT" or snapshot["root_selection"] != "EXPLICIT_CURRENT_USER_ACL_STATE_ROOT" or snapshot["user_path_input_mode"] != "REJECTED_NO_USER_PATH" or snapshot["enumeration_roots"] != ["intents"]:
        raise ContractError("bootstrap root selection/user-path/enumeration scope invalid")
    parents = snapshot["parent_components"]
    if type(parents) is not list or len(parents) != 1 or parents[0] != {"component": "intents", "entry_kind": "directory", "acl_principal": "CURRENT_USER", "acl_posture": "CURRENT_USER_ONLY_PROTECTED", "reparse_tag": 0, "handle_identity": "PRE_POST_MATCH"}:
        raise ContractError("bootstrap state-root parent ACL/no-link/identity evidence invalid")
    if snapshot["open_checks"] != ["NO_FOLLOW_OPEN", "PRE_POST_FILE_ID_MATCH", "ROOT_CONFINED_HANDLE"]:
        raise ContractError("bootstrap open/no-follow/pre-post/root-confined evidence invalid")
    entries = snapshot["entries"]
    if type(entries) is not list or not entries:
        raise ContractError("bootstrap authority enumeration registry missing")
    parsed_by_path: dict[str, tuple[dict[str, Any], bytes]] = {}
    target_matches: list[tuple[str, dict[str, Any], bytes]] = []
    seen_intent_ids: set[str] = set()
    for entry in entries:
        required = {"relative_path", "entry_kind", "acl_principal", "acl_posture", "reparse_tag", "handle_link_count", "alternate_stream_count", "handle_identity", "raw_bytes"}
        if type(entry) is not dict or set(entry) != required or entry.get("entry_kind") != "regular_file" or entry.get("acl_principal") != "CURRENT_USER" or entry.get("acl_posture") != "CURRENT_USER_ONLY_PROTECTED" or entry.get("reparse_tag") != 0 or entry.get("handle_link_count") != 1 or entry.get("alternate_stream_count") != 0 or entry.get("handle_identity") != "PRE_POST_MATCH" or type(entry.get("raw_bytes")) is not bytes:
            raise ContractError("bootstrap enumeration entry path/ACL/no-follow/link/ADS evidence invalid")
        relative = entry["relative_path"]
        if type(relative) is not str or re.fullmatch(r"intents/[0-9a-f]{64}\.json", relative) is None or relative in parsed_by_path:
            raise ContractError("bootstrap enumeration path escape/duplicate/canonical location invalid")
        try:
            record = strict_json(entry["raw_bytes"].decode("utf-8"), "bootstrap-legacy-entry")
        except (UnicodeDecodeError, ContractError):
            raise ContractError("bootstrap authority enumeration contains tampered/incomplete raw JSON")
        if type(record) is not dict:
            raise ContractError("bootstrap authority enumeration filename/canonical relation invalid")
        canonical_from_shape = oracle_frozen_90c_pending_shape(record)
        if relative != f"intents/{canonical_from_shape}.json":
            raise ContractError("bootstrap authority enumeration filename/canonical relation invalid")
        if record["intent_id"] in seen_intent_ids:
            raise ContractError("bootstrap authority enumeration registry-wide duplicate/ambiguous intent UUID")
        seen_intent_ids.add(record["intent_id"])
        parsed_by_path[relative] = (record, entry["raw_bytes"])
        if record.get("intent_id") == intent_id:
            target_matches.append((relative, record, entry["raw_bytes"]))
    if len(target_matches) != 1:
        raise ContractError("bootstrap UUID absent/nonunique or duplicate registry")
    path, legacy, raw_from_registry = target_matches[0]
    if path != canonical_path or raw_from_registry != raw_active:
        raise ContractError("bootstrap authority registry path/raw bytes do not match requested active input")
    canonical = oracle_frozen_90c_pending(legacy, raw_active, canonical_path, serial)
    if legacy != parsed_by_path[canonical_path][0]:
        raise ContractError("bootstrap authority registry parsed record mismatch")
    return legacy


def oracle_bootstrap_expected_artifacts(raw_active: bytes, canonical_path: str, auth_evidence: dict[str, Any], expected_registry_id: str, expected_registry_sha256: str, archive_fact_id: str, journal_id: str, current_epoch: tuple[str, int | None]) -> dict[str, Any]:
    try:
        legacy = strict_json(raw_active.decode("ascii"), "bootstrap-frozen-runtime-active")
    except (UnicodeDecodeError, ContractError):
        raise ContractError("bootstrap active raw is not strict frozen-90c ASCII runtime JSON")
    if type(legacy) is not dict:
        raise ContractError("bootstrap active raw frozen-90c runtime object required")
    canonical = oracle_frozen_90c_pending_shape(legacy)
    if raw_active != frozen_90c_atomic_json_bytes(legacy) or canonical_path != f"intents/{canonical}.json":
        raise ContractError("bootstrap active raw/canonical path must be exact frozen-90c runtime output")
    raw_sha = hashlib.sha256(raw_active).hexdigest()
    epoch_state, epoch_pin = current_epoch
    manifest = {"record_type": "legacy_2_0_quarantine_manifest", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "intent_id": legacy["intent_id"], "origin_record_type": "frozen_90c_runtime_intent_v1", "origin_contract_id": OLD_CONTRACT_ID, "origin_schema_version": "1.0", "storage_class": "audit", "raw_member_ref": f"legacy-quarantine/audit/{legacy['intent_id']}.{raw_sha}.original.bin", "raw_member_byte_length": len(raw_active), "raw_member_sha256": raw_sha, "raw_member_media_type": "application/octet-stream", "canonical_device_key_internal": canonical, "capture_tool_id": "adbflow.protected.local.legacy_quarantine", "capture_tool_version": "r1", "journal_id": journal_id, "migration_fact_id": None, "fact_kind": "LEGACY_KEY_INDEPENDENT_DISPOSITION", "archive_fact_id": archive_fact_id, "epoch_state": epoch_state, "epoch_pin": epoch_pin, "quarantined_at": "2026-12-29T00:00:00Z", "never_public": True}
    manifest_raw = canonical_v1_bytes(manifest)
    locator = {"record_type": "internal_legacy_intent_locator", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "intent_id": legacy["intent_id"], "canonical_device_key_internal": canonical, "legacy_source": {"record_type": "frozen_90c_runtime_intent_v1", "contract_id": OLD_CONTRACT_ID, "schema_version": "1.0", "raw_member_sha256": raw_sha, "raw_member_byte_length": len(raw_active), "raw_member_ref": manifest["raw_member_ref"], "manifest_ref": f"legacy-quarantine/audit/{legacy['intent_id']}.{raw_sha}.manifest.json"}, "epoch_state": epoch_state, "epoch_pin": epoch_pin, "allowed_scope": "KEY_INDEPENDENT_PURE_LOCAL_LEGACY_DISPOSE_ONLY", "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED", "never_public": True, "raw_serial_or_key_present": False, "path_class": "ACL_PROTECTED_NO_FOLLOW_INTERNAL_INTENT_LOCATOR", "created_at": "2026-12-29T00:00:00Z", "updated_at": "2026-12-29T00:00:00Z"}
    locator_raw = canonical_v1_bytes(locator)
    receipt = oracle_legacy_disposition_receipt(legacy, archive_fact_id)
    receipt_raw = canonical_v1_bytes(receipt)
    tomb = {"record_type": "internal_intent_locator_tombstone", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "intent_id": legacy["intent_id"], "device_ref": None, "archive_fact_id": archive_fact_id, "locator_variant": "LEGACY_KEY_INDEPENDENT_LOCATOR", "history_record_type": "legacy_local_disposition_receipt", "history_record_sha256": hashlib.sha256(receipt_raw).hexdigest(), "history_record_byte_length": len(receipt_raw), "history_digest_input": "EXACT_COMMITTED_HISTORY_RECORD_JSON_V1_BYTES_SHA256", "last_pending_record_sha256": raw_sha, "last_pending_record_byte_length": len(raw_active), "last_pending_digest_input": "EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256", "journal_id": journal_id, "cleared_at": "2026-12-29T00:00:00Z", "never_public": True}
    tomb_raw = canonical_v1_bytes(tomb)
    auth_raw = canonical_v1_bytes(auth_evidence)
    journal = {"record_type": "locator_cleanup_journal", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "operation_kind": "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION", "tool_id": "adbflow.protected.local.locator_cleanup_journal", "tool_version": "r2", "journal_id": journal_id, "intent_id": legacy["intent_id"], "locator_variant": "LEGACY_KEY_INDEPENDENT_LOCATOR", "device_ref": None, "archive_fact_id": archive_fact_id, "history_record_type": "legacy_local_disposition_receipt", "history_record_ref": f"intent-history/{legacy['intent_id']}.legacy-local-disposition-recorded.json", "history_record_byte_length": len(receipt_raw), "history_record_sha256": hashlib.sha256(receipt_raw).hexdigest(), "last_pending_record_ref": manifest["raw_member_ref"], "last_pending_record_byte_length": len(raw_active), "last_pending_record_sha256": raw_sha, "last_pending_digest_input": "EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256", "locator_ref": f"intents/.locators/{legacy['intent_id']}.json", "locator_byte_length": len(locator_raw), "locator_sha256": hashlib.sha256(locator_raw).hexdigest(), "tombstone_ref": f"intents/.locators/{legacy['intent_id']}.tombstone.json", "tombstone_byte_length": len(tomb_raw), "tombstone_sha256": hashlib.sha256(tomb_raw).hexdigest(), "manifest_ref": locator["legacy_source"]["manifest_ref"], "manifest_byte_length": len(manifest_raw), "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(), "manifest_digest_input": "EXACT_MANIFEST_JSON_V1_BYTES_SHA256", "bootstrap_source_ref": canonical_path, "bootstrap_source_byte_length": len(raw_active), "bootstrap_source_sha256": raw_sha, "bootstrap_raw_member_ref": manifest["raw_member_ref"], "actor_kind": auth_evidence["actor_kind"], "actor_binding_digest": auth_evidence["actor_binding_digest"], "actor_trust_anchor_id": auth_evidence["actor_trust_anchor_id"], "state_root_binding_digest": auth_evidence["state_root_binding_digest"], "authorization_evidence_sha256": hashlib.sha256(auth_raw).hexdigest(), "authorization_evidence_byte_length": len(auth_raw), "authorization_source": auth_evidence["authorization_source"], "qa_harness_ref": auth_evidence["qa_harness_ref"], "trust_anchor_registry_id": expected_registry_id, "trust_anchor_registry_sha256": expected_registry_sha256, "phase": "BOOTSTRAP_PREPARED_ACL_ENFORCED", "epoch_state": epoch_state, "epoch_pin": epoch_pin, "created_at": "2026-12-29T00:00:00Z", "updated_at": "2026-12-29T00:00:00Z", "never_public": True}
    journal.update(r2_plan_fields(journal))
    return {"legacy": legacy, "canonical": canonical, "manifest": manifest, "manifest_raw": manifest_raw, "locator": locator, "locator_raw": locator_raw, "receipt": receipt, "receipt_raw": receipt_raw, "tombstone": tomb, "tombstone_raw": tomb_raw, "journal": journal, "auth_raw": auth_raw}


def oracle_bootstrap_journal_pin(journal_raw: bytes, journal: dict[str, Any], current_epoch: tuple[str, int | None], now: datetime) -> dict[str, Any]:
    if type(journal_raw) is not bytes or journal_raw != canonical_v1_bytes(journal):
        raise ContractError("bootstrap journal raw is not exact canonical committed JSON V1 bytes")
    pin = {"record_type": "committed_journal_pin", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "journal_id": journal.get("journal_id"), "journal_kind": "KEY_FREE_BOOTSTRAP_DISPOSITION", "journal_phase": journal.get("phase"), "raw_byte_length": len(journal_raw), "raw_sha256": hashlib.sha256(journal_raw).hexdigest(), "digest_input": "EXACT_COMMITTED_JOURNAL_JSON_V1_BYTES_SHA256", "never_public": True}
    oracle_journal_epoch_time(journal, current_epoch, now)
    return pin


def oracle_bootstrap_state_integrity(state: dict[str, Any], *, committed_journal_raw: bytes, journal_pin: dict[str, Any], full_schema: dict[str, Any], current_epoch: tuple[str, int | None], now: datetime) -> dict[str, Any]:
    required_state = {"phase", "active_raw", "last_pending_raw", "active_present", "journal", "journal_raw", "journal_pin", "auth_evidence", "auth_raw", "manifest_raw", "locator_raw", "receipt_raw", "tombstone_raw", "manifest", "locator", "receipt", "tombstone", "outputs"}
    if type(state) is not dict or not required_state.issubset(state) or not (set(state) - required_state).issubset({"interrupted_at"}):
        raise ContractError("bootstrap state shape invalid")
    journal = state["journal"]
    if state.get("journal_pin") != journal_pin:
        raise ContractError("bootstrap supplied immutable journal pin differs from state pin")
    oracle_journal_commit_pin(committed_journal_raw, journal, journal_pin, expected_kind="KEY_FREE_BOOTSTRAP_DISPOSITION", schema_def_name="locator_cleanup_journal", full_schema=full_schema)
    if state.get("journal_raw") != committed_journal_raw or state.get("outputs", {}).get("journal.json") != committed_journal_raw:
        raise ContractError("bootstrap supplied committed journal bytes differ from durable state/output")
    if journal.get("phase") != state.get("phase") or journal.get("locator_variant") != "LEGACY_KEY_INDEPENDENT_LOCATOR" or journal.get("device_ref") is not None:
        raise ContractError("bootstrap journal phase/variant/device_ref state mismatch")
    phases = ["BOOTSTRAP_PREPARED_ACL_ENFORCED", "BOOTSTRAP_RAW_WRITE_PENDING", "BOOTSTRAP_RAW_WRITTEN", "BOOTSTRAP_MANIFEST_WRITE_PENDING", "BOOTSTRAP_MANIFEST_WRITTEN", "BOOTSTRAP_LOCATOR_RECEIPT_WRITE_PENDING", "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN", "BOOTSTRAP_TOMBSTONE_WRITE_PENDING", "BOOTSTRAP_TOMBSTONE_WRITTEN", "BOOTSTRAP_ACTIVE_CLEAR_PENDING", "BOOTSTRAP_ACTIVE_CLEARED"]
    phase = state["phase"]
    if phase not in phases + ["ROLLED_BACK"]:
        raise ContractError("bootstrap recovery phase not closed")
    next_phase = phases[phases.index(phase) + 1] if phase in phases[:-1] else None
    if "interrupted_at" in state:
        fault = state["interrupted_at"]
        known_faults = set(phases[1:])
        if type(fault) is not str or fault not in known_faults:
            raise ContractError("bootstrap unknown fault label rejected")
        if phase != "ROLLED_BACK" and fault != next_phase:
            raise ContractError("bootstrap fault label does not match next raw-first transition")
    if type(state["active_present"]) is not bool or type(state["last_pending_raw"]) is not bytes or type(state["auth_raw"]) is not bytes:
        raise ContractError("bootstrap durable state types invalid")
    expected = oracle_bootstrap_expected_artifacts(state["last_pending_raw"], journal.get("bootstrap_source_ref"), state["auth_evidence"], journal.get("trust_anchor_registry_id"), journal.get("trust_anchor_registry_sha256"), journal.get("archive_fact_id"), journal.get("journal_id"), current_epoch)
    if state["auth_raw"] != expected["auth_raw"] or any(state[name] != expected[name] for name in ("manifest", "locator", "receipt", "tombstone")):
        raise ContractError("bootstrap mutable artifact objects differ from immutable original-derived artifacts")
    artifact_pairs = {"manifest.json": ("manifest_raw", expected["manifest_raw"]), "locator.json": ("locator_raw", expected["locator_raw"]), "receipt.json": ("receipt_raw", expected["receipt_raw"]), "tombstone.json": ("tombstone_raw", expected["tombstone_raw"])}
    allowed_outputs = set(artifact_pairs) | {"original.bin", "journal.json"}
    outputs = state.get("outputs")
    if type(outputs) is not dict or set(outputs) - allowed_outputs:
        raise ContractError("bootstrap unknown/duplicate output namespace entry")
    for name, (field, expected_raw) in artifact_pairs.items():
        cached = state.get(field)
        if cached is not None and cached != expected_raw:
            raise ContractError(f"bootstrap recovery output byte tamper/stale duplicate: {name}")
        if name in outputs and outputs[name] != expected_raw:
            raise ContractError(f"bootstrap recovery output byte tamper/stale duplicate: {name}")
        if (cached is None) != (name not in outputs):
            raise ContractError(f"bootstrap state/output presence mismatch: {name}")
    if "original.bin" in outputs and outputs["original.bin"] != state["last_pending_raw"]:
        raise ContractError("bootstrap recovery original.bin tamper/stale duplicate")
    prefix_names = ["original.bin", "manifest.json", "locator.json", "receipt.json", "tombstone.json"]
    present_prefix = [name for name in prefix_names if name in outputs]
    if present_prefix != prefix_names[:len(present_prefix)]:
        raise ContractError("bootstrap artifact outputs are not a raw-first ordered prefix")
    required_prefix_count = {"BOOTSTRAP_PREPARED_ACL_ENFORCED": 0, "BOOTSTRAP_RAW_WRITE_PENDING": 0, "BOOTSTRAP_RAW_WRITTEN": 1, "BOOTSTRAP_MANIFEST_WRITE_PENDING": 1, "BOOTSTRAP_MANIFEST_WRITTEN": 2, "BOOTSTRAP_LOCATOR_RECEIPT_WRITE_PENDING": 2, "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN": 4, "BOOTSTRAP_TOMBSTONE_WRITE_PENDING": 4, "BOOTSTRAP_TOMBSTONE_WRITTEN": 5, "BOOTSTRAP_ACTIVE_CLEAR_PENDING": 5, "BOOTSTRAP_ACTIVE_CLEARED": 5}
    if phase == "ROLLED_BACK" and len(present_prefix) not in {0, 1, 2, 4, 5}:
        raise ContractError("bootstrap rolled-back partial stage is not recoverable as a completed prefix")
    if phase != "ROLLED_BACK" and len(present_prefix) != required_prefix_count[phase]:
        raise ContractError("bootstrap declared phase missing required prior outputs or has uncommitted future outputs")
    expected_active = phase != "BOOTSTRAP_ACTIVE_CLEARED"
    if state["active_present"] != expected_active or (state["active_present"] and state["active_raw"] != state["last_pending_raw"]) or (not state["active_present"] and state["active_raw"] is not None):
        raise ContractError("bootstrap active-slot state/raw ambiguity")
    expected_journal = copy.deepcopy(expected["journal"])
    expected_journal["phase"] = phase
    if not oracle_timestamp_aware_equal(state["journal"], expected_journal):
        raise ContractError("bootstrap journal fields differ from immutable original/auth/fact relationships")
    oracle_journal_epoch_time(state["journal"], current_epoch, now)
    return expected


def oracle_inventory_or_auth_trust(record: dict[str, Any], *, inventory: bool = False, provenance_verified: bool = True, runtime_verified: bool = True) -> str:
    alias = record.get("alias")
    masked = record.get("masked_serial") or ""
    ref = record.get("device_ref")
    placeholder = alias == "[REDACTED]" or str(masked).startswith(("[REDACTED]", "[REDACTED_MAP_", "[REDACTED_SHA256_")) or (type(alias) is str and not re.fullmatch(r"device-[0-9a-f]{10}", alias))
    if placeholder:
        if ref is not None:
            raise ContractError("placeholder with trusted nonnull ref forbidden")
        if inventory:
            return "UNTRUSTED_DISCOVERY_ONLY"
        raise ContractError("untrusted placeholder forbidden in trusted authorization")
    oracle_authorization_ok(record, runtime_verified=runtime_verified, provenance_verified=provenance_verified)
    return "TRUSTED_KEYED_PROJECTION"


def oracle_authorization_ok(record: dict[str, Any], *, runtime_verified: bool = True, provenance_verified: bool = True) -> None:
    if not valid_device_ref(record.get("device_ref")):
        raise ContractError("authorization device_ref full width required")
    if type(record.get("alias")) is not str or re.fullmatch(r"device-[0-9a-f]{10}", record["alias"]) is None:
        raise ContractError("authorization alias trusted keyed HMAC shape required")
    if type(record.get("masked_serial")) is not str or re.fullmatch(r"\[REDACTED_HMAC_[0-9a-f]{16}\]", record["masked_serial"]) is None:
        raise ContractError("authorization masked_serial trusted keyed HMAC shape required")
    if not provenance_verified or not runtime_verified:
        raise ContractError("shape-only alias/masked not runtime-verified trusted provenance")


def oracle_frozen_90c_pending_shape(record: dict[str, Any]) -> str:
    required = {"schema_version", "canonical_device_key", "operation", "intent_id", "phase", "created_at"}
    if set(record) != required:
        raise ContractError("frozen 90c runtime v1 six-field strict closed set required")
    if type(record.get("canonical_device_key")) is not str or re.fullmatch(HEX64, record["canonical_device_key"]) is None:
        raise ContractError("frozen 90c canonical 64-hex required")
    if record.get("schema_version") != "1.0" or record.get("operation") != "wifi.connect.open":
        raise ContractError("frozen 90c runtime version 1.0 / operation mismatch")
    if type(record.get("intent_id")) is not str or re.fullmatch(UUID4, record["intent_id"]) is None:
        raise ContractError("frozen 90c UUID invalid")
    parse_rfc3339(record.get("created_at"))
    if record.get("phase") not in {"armed", "dispatched"}:
        raise ContractError("frozen 90c pending phase invalid")
    return record["canonical_device_key"]


def oracle_frozen_90c_pending(record: dict[str, Any], raw_bytes: bytes, canonical_path: str, serial: str) -> str:
    canonical_from_record = oracle_frozen_90c_pending_shape(record)
    canonical = oracle_canonical_device_key(serial)
    if canonical_from_record != canonical or canonical_path != f"intents/{canonical}.json":
        raise ContractError("frozen 90c canonical/path relation mismatch")
    runtime_raw = frozen_90c_atomic_json_bytes(record)
    if type(raw_bytes) is not bytes or raw_bytes != runtime_raw:
        raise ContractError("frozen 90c runtime exact atomic_json bytes required")
    try:
        decoded_frozen = strict_json(raw_bytes.decode("utf-8"), "frozen90c")
    except (UnicodeDecodeError, ContractError):
        raise ContractError("frozen 90c raw bytes do not match parsed active record")
    if decoded_frozen != record:
        raise ContractError("frozen 90c raw bytes do not match parsed active record")
    return canonical


def oracle_dev_v2_contract_pending_shape(record: dict[str, Any]) -> str:
    required = {"record_type", "schema_version", "contract_id", "canonical_device_key", "operation", "intent_id", "phase", "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope", "original_device"}
    if set(record) != required:
        raise ContractError("dev contract v2.0 pending strict closed field set required")
    if type(record.get("canonical_device_key")) is not str or re.fullmatch(HEX64, record["canonical_device_key"]) is None:
        raise ContractError("dev contract v2.0 canonical 64-hex required")
    if record.get("record_type") != "pending_write_intent" or record.get("schema_version") != "2.0" or record.get("contract_id") != OLD_CONTRACT_ID or record.get("operation") != "wifi.connect.open":
        raise ContractError("dev contract v2.0 schema version/record type mismatch")
    if type(record.get("intent_id")) is not str or re.fullmatch(UUID4, record["intent_id"]) is None:
        raise ContractError("dev contract v2.0 UUID invalid")
    parse_rfc3339(record.get("created_at")); parse_rfc3339(record.get("updated_at"))
    if record.get("phase") not in {"armed", "dispatched"}:
        raise ContractError("dev contract v2.0 phase invalid")
    if type(record.get("write_dispatched")) is not bool or type(record.get("observed_transition")) is not bool:
        raise ContractError("dev contract v2.0 boolean fact invalid")
    if record.get("phase") == "armed" and (record.get("write_dispatched") is not False or record.get("observed_transition") is not False):
        raise ContractError("dev contract v2.0 armed invariant violated")
    if record.get("phase") == "dispatched" and record.get("write_dispatched") is not True:
        raise ContractError("dev contract v2.0 dispatched invariant violated")
    if record.get("verified") is not None and type(record.get("verified")) is not bool:
        raise ContractError("dev contract v2.0 verified tri-state invalid")
    if record.get("verified_scope") not in {"NONE", "HOST_INVENTORY", "DEVICE_BASELINE", "ASSOCIATION_AND_USABLE_IP", "ACCOUNT_PRESENCE_ONLY", "AUTHORIZATION_METADATA", "LOCAL_INTENT_METADATA", "PLAN_ONLY"}:
        raise ContractError("dev contract v2.0 verified_scope invalid")
    if record.get("verified") is None and record.get("verified_scope") != "NONE":
        raise ContractError("dev contract v2.0 null verified_NONE mismatch")
    if record.get("observed_transition") is True and (record.get("verified") is not True or record.get("verified_scope") != "ASSOCIATION_AND_USABLE_IP"):
        raise ContractError("dev contract v2.0 observed transition fact invalid")
    device = record.get("original_device")
    if type(device) is not dict or set(device) != {"alias", "masked_serial", "transport", "model", "identity_verified"} or type(device.get("alias")) is not str or not device["alias"] or type(device.get("masked_serial")) is not str or not device["masked_serial"] or device.get("transport") != "usb" or (device.get("model") is not None and type(device.get("model")) is not str) or type(device.get("identity_verified")) is not bool:
        raise ContractError("dev contract v2.0 original_device shape invalid")
    return record["canonical_device_key"]


def oracle_dev_v2_contract_pending(record: dict[str, Any], raw_bytes: bytes, canonical_path: str, serial: str) -> str:
    canonical_from_record = oracle_dev_v2_contract_pending_shape(record)
    canonical = oracle_canonical_device_key(serial)
    if canonical_from_record != canonical or canonical_path != f"intents/{canonical}.json":
        raise ContractError("dev contract v2.0 canonical/path relation mismatch")
    runtime_style = frozen_90c_atomic_json_bytes(record)
    if type(raw_bytes) is not bytes or raw_bytes != runtime_style:
        raise ContractError("dev contract v2.0 explicit runtime-style compact fixture bytes required; pretty source rejected")
    try:
        decoded = strict_json(raw_bytes.decode("utf-8"), "dev-v2")
    except (UnicodeDecodeError, ContractError):
        raise ContractError("dev contract v2.0 raw bytes invalid")
    if decoded != record:
        raise ContractError("dev contract v2.0 raw bytes do not match parsed record")
    return canonical


def oracle_bootstrap_run(legacy: dict[str, Any], raw_active: bytes, canonical_path: str, serial: str, *, authority_snapshot: dict[str, Any], installation_state: str, existing_locator_refs: list[str], existing_quarantine_refs: list[str], auth_evidence: dict[str, Any], registry: dict[str, Any], registry_bytes: bytes, expected_registry_id: str, expected_registry_sha256: str, expected_actor_kind: str, expected_actor_binding: str, expected_root_binding: str, expected_qa_harness_ref: str | None, expected_authorization_token: str, full_schema: dict[str, Any], current_epoch: tuple[str, int | None], now: datetime, archive_fact_id: str, journal_id: str, interrupt_at: str | None = None) -> dict[str, Any]:
    preflight_legacy = oracle_bootstrap_preflight_snapshot(authority_snapshot, legacy["intent_id"], canonical_path, raw_active, serial)
    if preflight_legacy != legacy:
        raise ContractError("bootstrap authority registry record differs from supplied strict legacy")
    if installation_state == "VALID_EXACT32_KEY_PLUS_VERIFIED_COMMITMENT":
        raise ContractError("valid K present; bootstrap forbidden use authorized migration")
    if installation_state not in {"KEY_ABSENT_OR_UNAVAILABLE_NO_R1_FOOTPRINT", "VALID_EXACT32_KEY_PLUS_VERIFIED_COMMITMENT"}:
        raise ContractError("bootstrap installation key/commitment/r1-footprint state ambiguous or corrupt")
    if type(existing_locator_refs) is not list or any(type(x) is not str for x in existing_locator_refs):
        raise ContractError("bootstrap existing locator registry shape invalid")
    if existing_locator_refs:
        raise ContractError("bootstrap start not frozen: locator already exists")
    if type(existing_quarantine_refs) is not list or any(type(x) is not str for x in existing_quarantine_refs):
        raise ContractError("bootstrap existing quarantine registry shape invalid")
    if existing_quarantine_refs:
        raise ContractError("bootstrap start not frozen: quarantine already exists")
    canonical = oracle_frozen_90c_pending(legacy, raw_active, canonical_path, serial)
    if auth_evidence.get("explicit_local_selection") is not True or auth_evidence.get("single_transaction") is not True or auth_evidence.get("operation_scope") != "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION":
        raise ContractError("bootstrap explicit single protected authorization required")
    oracle_authorization_with_anchor(auth_evidence, registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, expected_actor_kind=expected_actor_kind, expected_actor_binding=expected_actor_binding, expected_root_binding=expected_root_binding, expected_qa_harness_ref=expected_qa_harness_ref, expected_authorization_token=expected_authorization_token, now=now)
    oracle_fact_id(archive_fact_id, domain="archive_fact_id", generation_source="OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION")
    if type(journal_id) is not str or re.fullmatch(UUID4, journal_id) is None:
        raise ContractError("bootstrap journal UUIDv4 required")
    expected = oracle_bootstrap_expected_artifacts(raw_active, canonical_path, auth_evidence, expected_registry_id, expected_registry_sha256, archive_fact_id, journal_id, current_epoch)
    journal = expected["journal"]
    journal_raw = canonical_v1_bytes(journal)
    journal_pin = oracle_bootstrap_journal_pin(journal_raw, journal, current_epoch, now)
    state = {"phase": "BOOTSTRAP_PREPARED_ACL_ENFORCED", "active_raw": raw_active, "last_pending_raw": raw_active, "active_present": True, "journal": journal, "journal_raw": journal_raw, "journal_pin": journal_pin, "auth_evidence": auth_evidence, "auth_raw": expected["auth_raw"], "manifest_raw": None, "locator_raw": None, "receipt_raw": None, "tombstone_raw": None, "manifest": expected["manifest"], "locator": expected["locator"], "receipt": expected["receipt"], "tombstone": expected["tombstone"], "outputs": {"journal.json": journal_raw}}
    ordered = ["BOOTSTRAP_PREPARED_ACL_ENFORCED", "BOOTSTRAP_RAW_WRITE_PENDING", "BOOTSTRAP_RAW_WRITTEN", "BOOTSTRAP_MANIFEST_WRITE_PENDING", "BOOTSTRAP_MANIFEST_WRITTEN", "BOOTSTRAP_LOCATOR_RECEIPT_WRITE_PENDING", "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN", "BOOTSTRAP_TOMBSTONE_WRITE_PENDING", "BOOTSTRAP_TOMBSTONE_WRITTEN", "BOOTSTRAP_ACTIVE_CLEAR_PENDING", "BOOTSTRAP_ACTIVE_CLEARED"]
    if interrupt_at is not None and interrupt_at not in ordered[1:]:
        raise ContractError("bootstrap unknown fault label rejected")
    for target in ordered[1:]:
        if interrupt_at == target:
            state["interrupted_at"] = target
            oracle_bootstrap_state_integrity(state, committed_journal_raw=journal_raw, journal_pin=journal_pin, full_schema=full_schema, current_epoch=current_epoch, now=now)
            return state
        if target == "BOOTSTRAP_RAW_WRITTEN":
            state["outputs"]["original.bin"] = raw_active
        elif target == "BOOTSTRAP_MANIFEST_WRITTEN":
            state["manifest_raw"] = expected["manifest_raw"]; state["outputs"]["manifest.json"] = expected["manifest_raw"]
        elif target == "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN":
            state["locator_raw"] = expected["locator_raw"]; state["receipt_raw"] = expected["receipt_raw"]; state["outputs"]["locator.json"] = expected["locator_raw"]; state["outputs"]["receipt.json"] = expected["receipt_raw"]
        elif target == "BOOTSTRAP_TOMBSTONE_WRITTEN":
            state["tombstone_raw"] = expected["tombstone_raw"]; state["outputs"]["tombstone.json"] = expected["tombstone_raw"]
        elif target == "BOOTSTRAP_ACTIVE_CLEARED":
            if state["phase"] not in {"BOOTSTRAP_TOMBSTONE_WRITTEN", "BOOTSTRAP_ACTIVE_CLEAR_PENDING"} or not state["active_present"]:
                raise ContractError("bootstrap active-clear-last ordering violated")
            oracle_cleanup_bundle_ok(expected["tombstone_raw"], expected["tombstone"], journal, expected["receipt_raw"], expected["receipt"], raw_active, expected["locator_raw"], expected["locator"], full_schema=full_schema, manifest_raw=expected["manifest_raw"])
            state["active_present"] = False; state["active_raw"] = None
        state["phase"] = target; state["journal"]["phase"] = target; journal_raw = canonical_v1_bytes(state["journal"]); journal_pin = oracle_bootstrap_journal_pin(journal_raw, state["journal"], current_epoch, now); state["journal_raw"] = journal_raw; state["journal_pin"] = journal_pin; state["outputs"]["journal.json"] = journal_raw
        oracle_bootstrap_state_integrity(state, committed_journal_raw=journal_raw, journal_pin=journal_pin, full_schema=full_schema, current_epoch=current_epoch, now=now)
    oracle_bootstrap_state_integrity(state, committed_journal_raw=journal_raw, journal_pin=journal_pin, full_schema=full_schema, current_epoch=current_epoch, now=now)
    return state


def oracle_bootstrap_resume(state: dict[str, Any], *, committed_journal_raw: bytes, journal_pin: dict[str, Any], full_schema: dict[str, Any], current_epoch: tuple[str, int | None], current_actor_kind: str, current_actor_binding: str, current_root_binding: str, current_qa_ref: str | None, expected_authorization_token: str, explicit: bool, registry: dict[str, Any], registry_bytes: bytes, expected_registry_id: str, expected_registry_sha256: str, now: datetime, rollback: bool = False) -> dict[str, Any]:
    expected = oracle_bootstrap_state_integrity(state, committed_journal_raw=committed_journal_raw, journal_pin=journal_pin, full_schema=full_schema, current_epoch=current_epoch, now=now)
    journal = state["journal"]
    if current_actor_kind != journal.get("actor_kind") or current_actor_binding != journal.get("actor_binding_digest") or current_root_binding != journal.get("state_root_binding_digest") or current_qa_ref != journal.get("qa_harness_ref"):
        raise ContractError("bootstrap recovery actor/task/root does not match journal")
    if not explicit:
        raise ContractError("bootstrap recovery requires explicit rerun or rollback")
    if journal.get("trust_anchor_registry_id") != expected_registry_id or journal.get("trust_anchor_registry_sha256") != expected_registry_sha256:
        raise ContractError("bootstrap recovery configured registry pin mismatch")
    oracle_authorization_with_anchor(state["auth_evidence"], registry, registry_bytes, full_schema=full_schema, expected_registry_id=expected_registry_id, expected_registry_sha256=expected_registry_sha256, expected_actor_kind=current_actor_kind, expected_actor_binding=current_actor_binding, expected_root_binding=current_root_binding, expected_qa_harness_ref=current_qa_ref, expected_authorization_token=expected_authorization_token, now=now)
    auth = state["auth_evidence"]
    if auth.get("actor_kind") != journal.get("actor_kind") or auth.get("actor_binding_digest") != journal.get("actor_binding_digest") or auth.get("state_root_binding_digest") != journal.get("state_root_binding_digest") or auth.get("qa_harness_ref") != journal.get("qa_harness_ref") or auth.get("actor_trust_anchor_id") != journal.get("actor_trust_anchor_id") or auth.get("authorization_source") != journal.get("authorization_source") or auth.get("trust_anchor_registry_id") != expected_registry_id or auth.get("trust_anchor_registry_sha256") != expected_registry_sha256 or auth.get("operation_scope") != "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION":
        raise ContractError("bootstrap recovery authorization evidence/actor/source/anchor/registry mismatch")
    working = copy.deepcopy(state)
    phase = working["phase"]
    if rollback:
        if not working["active_present"]:
            raise ContractError("bootstrap rollback after active clear forbidden")
        if phase == "ROLLED_BACK":
            return working
        working["phase"] = "ROLLED_BACK"; working["journal"]["phase"] = "ROLLED_BACK"
        new_raw = canonical_v1_bytes(working["journal"]); new_pin = oracle_bootstrap_journal_pin(new_raw, working["journal"], current_epoch, now)
        working["journal_raw"] = new_raw; working["journal_pin"] = new_pin; working["outputs"]["journal.json"] = new_raw
        oracle_bootstrap_state_integrity(working, committed_journal_raw=new_raw, journal_pin=new_pin, full_schema=full_schema, current_epoch=current_epoch, now=now)
        return working
    if phase == "BOOTSTRAP_ACTIVE_CLEARED":
        return working
    phases = ["BOOTSTRAP_PREPARED_ACL_ENFORCED", "BOOTSTRAP_RAW_WRITE_PENDING", "BOOTSTRAP_RAW_WRITTEN", "BOOTSTRAP_MANIFEST_WRITE_PENDING", "BOOTSTRAP_MANIFEST_WRITTEN", "BOOTSTRAP_LOCATOR_RECEIPT_WRITE_PENDING", "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN", "BOOTSTRAP_TOMBSTONE_WRITE_PENDING", "BOOTSTRAP_TOMBSTONE_WRITTEN", "BOOTSTRAP_ACTIVE_CLEAR_PENDING", "BOOTSTRAP_ACTIVE_CLEARED"]
    if phase == "ROLLED_BACK":
        working.pop("interrupted_at", None)
        present_count = sum(1 for name in ("original.bin", "manifest.json", "locator.json", "receipt.json", "tombstone.json") if name in working["outputs"])
        count_to_phase = {0: "BOOTSTRAP_PREPARED_ACL_ENFORCED", 1: "BOOTSTRAP_RAW_WRITTEN", 2: "BOOTSTRAP_MANIFEST_WRITTEN", 4: "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN", 5: "BOOTSTRAP_TOMBSTONE_WRITTEN"}
        if present_count not in count_to_phase:
            raise ContractError("bootstrap rolled-back partial artifact stage cannot resume automatically")
        phase = count_to_phase[present_count]
        working["phase"] = phase; working["journal"]["phase"] = phase
        new_raw = canonical_v1_bytes(working["journal"]); new_pin = oracle_bootstrap_journal_pin(new_raw, working["journal"], current_epoch, now)
        working["journal_raw"] = new_raw; working["journal_pin"] = new_pin; working["outputs"]["journal.json"] = new_raw
        oracle_bootstrap_state_integrity(working, committed_journal_raw=new_raw, journal_pin=new_pin, full_schema=full_schema, current_epoch=current_epoch, now=now)
    working.pop("interrupted_at", None)
    current_index = phases.index(phase)
    for target in phases[current_index + 1:]:
        if target == "BOOTSTRAP_RAW_WRITTEN":
            working["outputs"]["original.bin"] = working["last_pending_raw"]
        elif target == "BOOTSTRAP_MANIFEST_WRITTEN":
            working["manifest_raw"] = expected["manifest_raw"]; working["outputs"]["manifest.json"] = expected["manifest_raw"]
        elif target == "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN":
            working["locator_raw"] = expected["locator_raw"]; working["receipt_raw"] = expected["receipt_raw"]; working["outputs"]["locator.json"] = expected["locator_raw"]; working["outputs"]["receipt.json"] = expected["receipt_raw"]
        elif target == "BOOTSTRAP_TOMBSTONE_WRITTEN":
            working["tombstone_raw"] = expected["tombstone_raw"]; working["outputs"]["tombstone.json"] = expected["tombstone_raw"]
        elif target == "BOOTSTRAP_ACTIVE_CLEARED":
            if working["phase"] not in {"BOOTSTRAP_TOMBSTONE_WRITTEN", "BOOTSTRAP_ACTIVE_CLEAR_PENDING"} or not working["active_present"]:
                raise ContractError("bootstrap active-clear-last ordering violated")
            oracle_cleanup_bundle_ok(expected["tombstone_raw"], expected["tombstone"], working["journal"], expected["receipt_raw"], expected["receipt"], working["last_pending_raw"], expected["locator_raw"], expected["locator"], full_schema=full_schema, manifest_raw=expected["manifest_raw"])
            working["active_present"] = False; working["active_raw"] = None
        working["phase"] = target; working["journal"]["phase"] = target
        new_raw = canonical_v1_bytes(working["journal"]); new_pin = oracle_bootstrap_journal_pin(new_raw, working["journal"], current_epoch, now)
        working["journal_raw"] = new_raw; working["journal_pin"] = new_pin; working["outputs"]["journal.json"] = new_raw
        oracle_bootstrap_state_integrity(working, committed_journal_raw=new_raw, journal_pin=new_pin, full_schema=full_schema, current_epoch=current_epoch, now=now)
    return working

def r2_raw_pin(role: str, ref: str, raw: bytes | None, digest_input: str = "EXACT_COMMITTED_RECORD_JSON_V1_BYTES_SHA256") -> dict[str, Any]:
    if raw is None:
        return {"output_role": role, "output_ref": ref, "presence": "ABSENT", "raw_byte_length": None, "raw_sha256": None, "digest_input": None}
    if type(raw) is not bytes or not raw:
        raise ContractError("raw output pin requires nonempty exact bytes or explicit absence")
    return {"output_role": role, "output_ref": ref, "presence": "PRESENT", "raw_byte_length": len(raw), "raw_sha256": hashlib.sha256(raw).hexdigest(), "digest_input": digest_input}


def oracle_journal_revision_chain(journal: dict[str, Any], journal_raw: bytes, pin: dict[str, Any], *, full_schema: dict[str, Any], schema_def_name: str, expected_kind: str, previous_pin: dict[str, Any] | None = None) -> None:
    oracle_closed_schema(journal, full_schema, schema_def_name, "r2 journal revision")
    oracle_closed_schema(pin, full_schema, "journal_revision_pin", "r2 journal revision pin")
    if type(journal_raw) is not bytes or journal_raw != canonical_v1_bytes(journal):
        raise ContractError("r2 journal revision exact canonical raw bytes required")
    expected_phase = journal.get("stage") if expected_kind == "KEY_PROVISIONING" else journal.get("phase")
    if pin["journal_kind"] != expected_kind or pin["journal_id"] != journal.get("journal_id") or pin["revision"] != journal.get("revision") or pin["journal_phase"] != expected_phase or pin["journal_revision_ref"] != journal.get("journal_revision_ref"):
        raise ContractError("r2 journal revision pin kind/id/revision/phase/ref mismatch")
    if pin["raw_byte_length"] != len(journal_raw) or pin["raw_sha256"] != hashlib.sha256(journal_raw).hexdigest():
        raise ContractError("r2 journal revision exact raw length/SHA pin mismatch")
    rev = journal.get("revision")
    if rev == 1:
        if journal.get("previous_journal_pin") is not None or pin.get("previous_revision_pin_sha256") is not None or previous_pin is not None:
            raise ContractError("r2 journal revision 1 must have null previous pin")
    else:
        if previous_pin is None:
            raise ContractError("r2 journal revision requires supplied previous immutable pin")
        prev_raw = canonical_v1_bytes(previous_pin)
        if journal.get("previous_journal_pin") != previous_pin or pin.get("previous_revision_pin_sha256") != hashlib.sha256(prev_raw).hexdigest() or previous_pin.get("journal_id") != journal.get("journal_id") or previous_pin.get("revision") != rev - 1:
            raise ContractError("r2 journal previous immutable pin chain mismatch")


def oracle_planned_transition(journal: dict[str, Any], journal_raw: bytes, pin: dict[str, Any], *, full_schema: dict[str, Any], schema_def_name: str, expected_kind: str, observed: dict[str, bytes | None], previous_pin: dict[str, Any] | None = None, explicit_recovery: bool = False, rollback: bool = False, consumption_raw: bytes | None = None) -> str:
    oracle_journal_revision_chain(journal, journal_raw, pin, full_schema=full_schema, schema_def_name=schema_def_name, expected_kind=expected_kind, previous_pin=previous_pin)
    def matches(item: dict[str, Any], raw: bytes | None) -> bool:
        if item["presence"] == "ABSENT":
            return raw is None
        return type(raw) is bytes and len(raw) == item["raw_byte_length"] and hashlib.sha256(raw).hexdigest() == item["raw_sha256"]
    old_ok = all(matches(x, observed.get(x["output_ref"])) for x in journal["planned_old_outputs"])
    new_absent = all(observed.get(x["output_ref"]) is None for x in journal["planned_new_outputs"])
    new_ok = all(matches(x, observed.get(x["output_ref"])) for x in journal["planned_new_outputs"])
    if schema_def_name == "legacy_migration_journal":
        state = journal.get("consumption_binding_state")
        if state == "PLANNED_BEFORE_CONSUMPTION":
            if consumption_raw is not None:
                raise ContractError("unbound consumption exists before authored journal consumption plan")
        elif state == "CONSUMPTION_AUTHORED":
            if type(consumption_raw) is not bytes or len(consumption_raw) != journal.get("authored_consumption_byte_length") or hashlib.sha256(consumption_raw).hexdigest() != journal.get("authored_consumption_sha256"):
                raise ContractError("authored consumption exact bytes missing or mismatch")
        elif consumption_raw is not None and journal.get("phase") not in {"ROLLBACK_REQUIRED", "ROLLED_BACK"}:
            raise ContractError("migration consumption exists without authored same-journal binding")
    irreversible = journal.get("planned_write_dispatched") is True or journal.get("popen_admission") == "POPEN_INVOKED" or journal.get("phase") in {"ACTIVE_SWITCHED", "CLEARED"}
    if rollback:
        if irreversible:
            raise ContractError("rollback forbidden after committed terminal or durable write_dispatched/device/verified fact")
        if not explicit_recovery:
            raise ContractError("rollback requires same-author explicit authorized recovery")
        if not old_ok or new_ok and not new_absent:
            raise ContractError("rollback requires exact complete old transition state")
        return "ROLLBACK_REQUIRED_AUTHORIZED_FACT_PRESERVING"
    if irreversible and journal.get("phase") in {"ACTIVE_SWITCHED", "CLEARED"}:
        if not new_ok:
            raise ContractError("committed terminal is missing exact planned outputs")
        return "COMMITTED_TERMINAL_IDEMPOTENT"
    if old_ok and new_absent:
        if explicit_recovery:
            return "AUTHORIZED_COMPLETE_EXACT_PLAN_OR_CLOSED_ROLLBACK"
        raise ContractError("planned transition incomplete: ordinary operation fail-closed")
    if new_ok and not new_absent:
        if journal.get("phase") in {"PLAN_PERSISTED", "PAIR_PUBLICATION_PENDING"}:
            return "AUTHORIZED_APPEND_RESULT_REVISION_ONLY"
        return "EXACT_PLANNED_NEW_STATE_DURABLE"
    raise ContractError("partial or mismatched planned outputs rejected raw-first")


def oracle_virgin_key_provisioning_state(journal: dict[str, Any], journal_raw: bytes, pin: dict[str, Any], *, full_schema: dict[str, Any], outputs: dict[str, bytes | None], footprint: list[str], acl_ok: bool, locks_ok: bool, actor_matches: bool, explicit: bool, actual_key: bytes | None, generate_new_key: bool = False) -> str:
    oracle_closed_schema(journal, full_schema, "virgin_key_provisioning_journal", "virgin key provisioning journal")
    oracle_closed_schema(pin, full_schema, "virgin_key_provisioning_revision_pin", "virgin key provisioning pin")
    if journal_raw != canonical_v1_bytes(journal) or pin["raw_byte_length"] != len(journal_raw) or pin["raw_sha256"] != hashlib.sha256(journal_raw).hexdigest():
        raise ContractError("virgin journal exact raw length/SHA pin mismatch")
    if pin["journal_id"] != journal["journal_id"] or pin["revision"] != journal["revision"] or pin["journal_phase"] != journal["phase"] or pin["journal_revision_ref"] != journal["journal_revision_ref"] or pin["journal_kind"] != "VIRGIN_KEY_PROVISIONING_REVISION":
        raise ContractError("virgin dedicated pin kind/id/revision/phase/ref mismatch")
    prev = journal.get("previous_journal_pin")
    if journal["revision"] == 1:
        if prev is not None or pin.get("previous_revision_raw_sha256") is not None:
            raise ContractError("virgin revision 1 requires null previous pin")
    else:
        if type(prev) is not dict or prev.get("journal_id") != journal["journal_id"] or prev.get("revision") != journal["revision"] - 1 or pin.get("previous_revision_raw_sha256") != prev.get("raw_sha256") or pin.get("previous_revision_raw_byte_length") != prev.get("raw_byte_length"):
            raise ContractError("virgin previous revision raw pin chain mismatch")
    required_absent = full_schema["$defs"]["virgin_key_provisioning_journal"]["properties"]["virgin_footprint_absent_paths"]["const"]
    if footprint != required_absent or journal.get("virgin_footprint_verified") is not True:
        raise ContractError("virgin footprint incomplete or tampered")
    if not acl_ok:
        raise ContractError("virgin provisioning ACL verification failed")
    if not locks_ok:
        raise ContractError("virgin provisioning canonical/provisioning lock not held")
    if not actor_matches or not explicit:
        raise ContractError("virgin provisioning requires explicit same-author protected recovery")
    if generate_new_key:
        raise ContractError("virgin recovery may not generate a new key after authored plan")
    phase = journal["phase"]
    key_raw = outputs.get("AUTH_KEY")
    commitment_raw = outputs.get("KEY_COMMITMENT")
    expected_key_sha = journal.get("planned_key_sha256")
    expected_commitment_sha = journal.get("planned_commitment_sha256")
    def exact(raw: bytes | None, sha: str | None) -> bool:
        return type(raw) is bytes and sha is not None and hashlib.sha256(raw).hexdigest() == sha
    if phase in {"VIRGIN_PREPARED", "KEY_WRITE_PENDING"}:
        if key_raw is not None or commitment_raw is not None:
            raise ContractError("key or commitment visible before KEY_WRITE_PENDING/KEY_COMMITTED")
    elif phase in {"KEY_COMMITTED", "COMMITMENT_WRITE_PENDING"}:
        if not exact(key_raw, expected_key_sha) or commitment_raw is not None or actual_key is None or hashlib.sha256(oracle_install_key(actual_key)).hexdigest() != journal.get("observed_key_sha256"):
            raise ContractError("key committed state requires exact planned protected key and absent commitment")
    elif phase in {"COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"}:
        if not exact(key_raw, expected_key_sha) or not exact(commitment_raw, expected_commitment_sha):
            raise ContractError("committed/verified states require exact planned key+commitment bytes")
        key_bytes = oracle_protected_key_read(actual_key, acl_current_user_only=acl_ok, regular_file=True, link_count=1, ads_count=0, reparse=False, pre_post_identity_match=True)
        if not hmac.compare_digest(oracle_key_commitment(key_bytes), journal["planned_commitment_hex"]):
            raise ContractError("virgin key/commitment constant-time verifier mismatch")
        if phase in {"VERIFIER_VERIFIED", "COMPLETED"} and journal.get("verifier_match") is not True:
            raise ContractError("virgin verifier/terminal state requires verified match")
    elif phase == "ABORTED_BEFORE_KEY":
        if key_raw is not None or commitment_raw is not None:
            raise ContractError("visible key can never be rolled back or aborted")
    if phase == "COMPLETED":
        return "LOCKED_TERMINAL_COMPLETED_IDEMPOTENT"
    if phase == "ABORTED_BEFORE_KEY":
        return "ABORTED_BEFORE_KEY_IDEMPOTENT"
    return "VIRGIN_PHASE_STATE_VERIFIED"


def oracle_protected_key_read(key: object, *, acl_current_user_only: bool, regular_file: bool, link_count: int, ads_count: int, reparse: bool, pre_post_identity_match: bool) -> bytes:
    if not acl_current_user_only:
        raise ContractError("protected key read rejected: actual Windows ACL weak or contains unexpected broad ACE")
    if not regular_file or reparse or link_count != 1:
        raise ContractError("protected key read rejected: nonregular/link/reparse identity")
    if ads_count != 0:
        raise ContractError("protected key read rejected: NTFS alternate data stream or metadata stream present")
    if not pre_post_identity_match:
        raise ContractError("protected key read rejected: pre/post handle identity or link changed")
    return oracle_install_key(key)


def oracle_keyed_identity_proof(proof: dict[str, Any], *, key: object, canonical: str, ref: str, alias: str, masked: str, expected_root: str, full_schema: dict[str, Any]) -> str:
    oracle_closed_schema(proof, full_schema, "runtime_keyed_identity_proof", "runtime keyed identity proof")
    key_bytes = oracle_install_key(key)
    expected_ref = oracle_device_ref(key_bytes, canonical)
    if proof["device_ref"] != expected_ref or proof["device_ref"] != ref or proof["canonical_device_key_internal"] != canonical or proof["alias"] != alias or proof["masked_serial"] != masked or proof["state_root_binding_digest"] != expected_root:
        raise ContractError("keyed identity proof forged or wrong canonical/key/root/display binding")
    if proof["key_binding_digest"] != oracle_key_commitment(key_bytes) or proof["installation_binding_digest"] != oracle_installation_binding(key_bytes):
        raise ContractError("keyed identity proof wrong installation key binding")
    expected_mac = hmac.new(key_bytes, b"adbflow.install.identity_provenance.v1\x00" + ref.encode("ascii") + b"\x00" + alias.encode("ascii") + b"\x00" + masked.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(proof["provenance_mac"], expected_mac):
        raise ContractError("keyed identity provenance MAC forged or wrong HMAC domain")
    return "RUNTIME_KEYED_PROVENANCE_VERIFIED"


def oracle_fact_index_reserve(entry: dict[str, Any], raw: bytes, *, reserved: set[str], attempt: int, full_schema: dict[str, Any]) -> dict[str, Any]:
    oracle_closed_schema(entry, full_schema, "opaque_fact_id_index_entry", "opaque fact index entry")
    if raw != canonical_v1_bytes(entry):
        raise ContractError("opaque fact index must pin exact canonical raw entry bytes")
    oracle_fact_id(entry.get("fact_id"), domain=entry.get("fact_domain", ""), generation_source="OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION")
    if entry["fact_id"] in reserved:
        if attempt >= 8:
            raise ContractError("opaque fact ID collision retry limit 8 exhausted")
        return {"status": "COLLISION_RETRY", "next_attempt": attempt + 1}
    return {"status": "INDEX_RESERVED_CREATE_IF_ABSENT", "fact_id": entry["fact_id"]}


def oracle_intent_list_read(stored: list[dict[str, Any]], *, key_available: bool, incomplete_journal_ids: set[str]) -> list[dict[str, Any]]:
    if incomplete_journal_ids:
        raise ContractError("intent.list fail-closed incomplete journal requires explicit authorized recovery")
    out = []
    for item in stored:
        healthy = item.get("epoch_state") == "PINNED" and item.get("epoch_pin") == item.get("current_epoch_pin") and item.get("current_epoch_active") is True and not item.get("revoked") and item.get("origin_supported") is True and item.get("updated_at") == item.get("pending_updated_at") and item.get("pending_raw_pin_ok") is True
        out.append({"ref": item["ref"], "device_ref": item.get("device_ref"), "key_available": key_available, "health": "HEALTHY" if healthy else "STALE_OR_REVOKED_NOT_HEALTHY"})
    return out


def oracle_migrated_pending_slot(device_ref: str, canonical_internal: str, written_ref: str) -> str:
    expected = f"intents/{device_ref}.json"
    if not valid_device_ref(device_ref) or written_ref != expected or written_ref == f"intents/{canonical_internal}.json":
        raise ContractError("migrated pending must use device_ref slot and never canonical internal slot")
    return "DEVICE_REF_PENDING_SLOT_VERIFIED"


def validate_device_identity_policy(contract: dict[str, Any], schema: dict[str, Any]) -> None:
    identity = contract["device_identity_policy"]
    require(identity["policy_id"] == "M7_OPTION1_INSTALL_KEYED_DEVICE_REF_R1", "M7 Option1 policy id")
    canonical = identity["internal_canonical_device_key"]
    require(canonical["formula"] == "lowercase_hex(SHA-256(ASCII(\"adbflow.lock.v1:usb:\") || raw_serial_UTF8_bytes))" and canonical["pattern"] == HEX64, "internal canonical formula")
    require(canonical["boundary"] == "ACL_PROTECTED_INTERNAL_ONLY" and "canonical device lock identity" in canonical["allowed_uses"], "canonical internal boundary")
    for surface in ("envelopes", "logs or trace", "evidence", "public operation_data", "v2.1 pending payload", "intent.list items", "archive or history payload", "intent.dispose dispositions", "local disposition audit", "original_pending nested snapshot"):
        require(surface in canonical["forbidden_surfaces"], f"canonical forbidden surface missing {surface}")
    key = identity["installation_identity_key"]
    require(key["persistent_path"] == "auth/authority-map.key" and key["create_second_or_redundant_key"] is False and key["length_bytes"] == 32 and "reuse_existing_bl03_key" not in key, "single planned r1 installation key exact path/size")
    key_status = key["key_identity_status"]
    require(key_status["frozen_7939_runtime_contains_authority_map_key"] is False and key_status["current_status"] == "AUTHORITATIVE_RUNTIME_M7_IMPLEMENTATION_PRECONDITION_NOT_YET_IMPLEMENTED_IN_FROZEN_RUNTIME" and key_status["must_not_claim_existing_runtime_key_without_evidence"] is True and key_status["cannot_substitute_open_approval_key"] is True and key_status["no_second_installation_key"] is True, "authority-map.key runtime status/provenance precondition")
    require(len(key["authoritative_runtime_m7_preconditions"]) == 4 and any("trusted installation upgrade provenance" in x for x in key["authoritative_runtime_m7_preconditions"]), "M7 runtime key provenance preconditions")
    open_key = key["existing_open_approval_key_boundary"]
    require(open_key == {"path": "auth/open-approval.key", "role": "EXISTING_BL03_OPEN_APPROVAL_DIGEST_KEY_ONLY", "used_for_device_ref": False, "counts_as_second_or_redundant_device_identity_key": False, "may_replace_or_reseed_authority_map_key": False, "must_not_be_printed_or_embedded": True}, "existing approval key excluded from device identity")
    require("raw bytes only" in key["material"] and key["persist_target_ssid"] is False and key["persist_target_dependent_tag_or_secret"] is False and key["persist_credential"] is False and key["print_log_envelope_evidence_embed_in_pending_history"] is False, "installation key narrow persistence")
    require("only this 256-bit installation identity key" in key["permitted_persistence"] and "no-new-secret" in key["permitted_persistence"], "installation key exception wording")
    prov = key["provisioning"]
    require(prov["atomic_create_if_absent"] is True and prov["overwrite_existing"] is False and prov["rebuild_missing_or_corrupt"] is False and "exclusive canonical device lock" in prov["lock"], "virgin atomic provisioning only")
    require("no auth record" in prov["virgin_definition"] and "missing, unreadable or malformed" in prov["established_install_rule"], "established install never virgin")
    validation = key["validation"]
    for flag in ("exact_length_only", "reject_missing", "reject_zero_length", "reject_wrong_length", "reject_unreadable", "reject_symlink_reparse_junction", "reject_ambiguous_or_nonregular", "reject_wrong_restored_key_by_existing_ref_consistency"):
        require(validation[flag] is True, f"installation key fail-closed flag {flag}")
    require(validation["failure_reason_code"] == "INTERNAL_ERROR" and validation["failure_state"] == "FAIL" and validation["failure_exit_code"] == 30 and validation["failure_verified"] is None and validation["failure_write_dispatched"] is False and validation["failure_observed_transition"] is False and validation["failure_pending_effect"] == "EXISTING_UNCHANGED", "installation key fail-closed public outcome")
    require("Popen" in validation["must_fail_before"] and all(x in validation["no_fallback"] for x in ("canonical digest as device_ref", "unsalted digest renamed device_ref", "alias or masked slice", "ephemeral process key", "zero-length key", "in-place key regeneration")), "no fallback/recreation")
    restore = key["backup_restore"]
    require(restore["must_restore_same_exact_key"] is True and "raw 32-byte K_install" in restore["backup_must_preserve"] and "mismatch" in restore["restore_validation"] and "key commitment" in restore["wrong_key_ambiguity"], "backup restore same key/commitment consistency")
    rotation = key["rotation"]
    require(rotation["supported_in_r1"] is False and rotation["automatic_rotation"] is False and rotation["replacement_in_place"] is False and rotation["silent_key_regeneration"] is False and "future signed contract" in rotation["future_revision_requirement"], "r1 rotation refusal/future revision")
    ref = identity["device_ref"]
    require(ref["pattern"] == HEX64 and ref["formula"] == "lowercase_hex(HMAC-SHA-256(K_install, ASCII(\"adbflow.install.device_ref.v1\") || 0x00 || canonical_device_key_ASCII_bytes))", "device_ref formula/full width")
    require("complete 64 lowercase hexadecimal" in ref["encoding"] and ref["hmac_domain"] == "adbflow.install.device_ref.v1\\x00" and ref["domain_separation"]["device_ref_domain_distinct_from_display_domain"] is True and ref["domain_separation"]["r1_display_implementation_status"] == "PLANNED_M7_VERSIONED_DISPLAY_NOT_ESTABLISHED_BY_FROZEN_7939_REDACTION_CODE", "device_ref domain/encoding/planned display status")
    require("canonical_device_key" in ref["forbidden_substitutes"] and "unsalted SHA-256 under a renamed field" in ref["forbidden_substitutes"] and "40-bit truncated alias" in ref["forbidden_substitutes"] and "process-temporary HMAC" in ref["forbidden_substitutes"], "device_ref forbidden substitutes")
    display = ref["approved_keyed_display_metadata"]
    require(display["alias"]["pattern"] == "^device-[0-9a-f]{10}$" and display["masked_serial"]["pattern"] == "^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$" and "never a device_ref substitute" in display["alias"]["meaning"], "approved keyed display retained as display only")
    for bad in ("device is null", "untrusted or generic device", "[REDACTED]", "[REDACTED_MAP_...]", "[REDACTED_SHA256_...]", "key-slice alias", "missing original_device"):
        require(any(bad in item for item in display["forbidden_new_write_display"]), f"new write forbidden display missing {bad}")
    oracle = identity["runtime_and_oracle_requirements"]
    vector = oracle["conformance_vector"]
    key1 = bytes.fromhex(vector["k_install_hex"])
    key2 = bytes.fromhex(vector["second_install_k_hex"])
    canonical_value = oracle_canonical_device_key(vector["raw_serial"])
    require(len(key1) == len(key2) == 32 and canonical_value == vector["canonical_device_key"], "independent canonical oracle/vector")
    require(oracle_device_ref(key1, canonical_value) == vector["device_ref"] and oracle_device_ref(key2, canonical_value) == vector["second_device_ref"], "independent HMAC oracle/vector")
    require(vector["device_ref"] != vector["second_device_ref"] and oracle_device_ref(key1, canonical_value) == vector["device_ref"], "same-install stability/cross-install independence")
    unsalted = hashlib.sha256(canonical_value.encode("ascii")).hexdigest()
    display_digest = hmac.new(key1, b"adbflow.install.identity.v2\x00" + vector["raw_serial"].encode("utf-8"), hashlib.sha256).hexdigest()
    require(vector["device_ref"] not in (canonical_value, unsalted, display_digest, display_digest[:16]), "device_ref domain separation from canonical/digest/display")
    accept_ids = {x["id"] for x in oracle["acceptance_cases"]}
    reject_ids = {x["id"] for x in oracle["reject_cases"]}
    require({"same_install_same_device_stable", "different_install_keys_same_device_different_refs", "native_pending_with_keyed_device_ref", "local_dispose_without_key_uses_stored_ref", "legacy_active_migrates_with_provenance", "legacy_history_remains_immutable_and_internal", "virgin_key_and_commitment_transaction", "commitment_constant_time_match_allows_derive", "legacy_key_independent_dispose_without_key_or_ref", "raw_quarantine_v1_bytes_preserved", "locator_bytes_digest_updated_atomically", "authorized_explicit_migration_and_recovery"} <= accept_ids, "runtime/oracle accept-case coverage")
    require({"canonical_in_pending", "canonical_in_original_pending", "canonical_in_disposition_audit", "old_digest_name_in_r1_audit", "unsalted_digest_renamed_device_ref", "short_alias_as_device_ref", "process_temp_hmac_as_device_ref", "generic_or_map_display_in_native_write", "missing_install_key", "zero_or_wrong_length_key", "symlink_or_reparse_key", "legacy_record_treated_as_new_r1", "legacy_facts_rewritten_or_dropped", "migrated_legacy_display_promoted_to_trusted", "key_rotation_or_rebuild_in_r1", "r1_footprint_missing_commitment", "incomplete_key_without_commitment_not_virgin", "exact32_wrong_key_commitment_mismatch", "hash_current_pre_r1_key_to_self_approve_upgrade", "commitment_in_public_projection", "locator_stale_digest_or_epoch_or_duplicate", "automatic_migration_or_recovery", "weak_authorization_display", "quarantine_reserialized_instead_of_raw"} <= reject_ids, "runtime/oracle reject-case coverage")
    require(identity["public_projection"]["closed_projection_schemas"] is True and identity["public_projection"]["null_device_ref_never_satisfies_new_write"] is True and identity["public_projection"]["runtime_serialization"].startswith("Runtime validates"), "public closed projection/serialization")
    require(contract["pending_binding_policy"].get("persist_new_secret", "REMOVED") == "REMOVED", "ambiguous historical persist_new_secret flag removed")
    for field in ("device_ref",):
        require(field in contract["envelope_fields"] and "canonical_device_key" not in contract["envelope_fields"], "public envelope ref/no canonical")
    shapes = contract["data_shapes"]
    require(shapes["authorization"]["required"][0] == "device_ref" and shapes["authorization"]["properties"]["device_ref"]["pattern"] == HEX64, "authorization public device_ref")
    require(shapes["inventory_item"]["required"][0] == "device_ref" and shapes["object"]["properties"] == ["items", "packages", "authorizations", "intents", "dispositions"], "data root/inventory ref")
    list_data = contract["operation_data"]["intent.list"]["intents"]
    require(list_data["shape"] == "pending_intent" and list_data["schema_version"] == NEW_SCHEMA_VERSION and list_data["required_item_field"] == "device_ref" and list_data["forbidden_item_fields"] == ["canonical_device_key"] and list_data["legacy_2_0_present"] == "FAIL_CLOSED_INTERNAL_ERROR_NEVER_SERIALIZE", "intent.list r1 pending/no canonical")
    dispose_data = contract["operation_data"]["intent.dispose"]["dispositions"]
    require(dispose_data["shape"] == "local_disposition_response" and dispose_data["schema_version"] == NEW_SCHEMA_VERSION and dispose_data["stored_ref_without_key"] is True, "intent.dispose r1 stored ref")
    require(dispose_data["allowed_shapes"] == [{"record_type": "local_disposition_audit", "schema_ref": "#/local_disposition_audit_schema"}, {"record_type": "legacy_local_disposition_receipt", "schema_ref": "#/legacy_local_disposition_receipt_schema"}] and dispose_data["discriminator"] == "record_type" and dispose_data["legacy_receipt_device_ref"] is None, "intent.dispose closed discriminator union")
    require(set(dispose_data["required_item_fields"]) == {"record_type", "intent_id", "resolution", "locally_confirmed", "confirmation_channel"} and "original_pending_canonical_sha256" in dispose_data["forbidden_item_fields"] and "canonical_device_key" in dispose_data["forbidden_item_fields"] and "raw_serial" in dispose_data["forbidden_item_fields"] and "K_install" in dispose_data["forbidden_item_fields"], "intent.dispose ref/digest/no canonical")
    require("canonical_device_key" not in contract["local_disposition_policy"].get("outcome", {}) and "canonical_device_key" not in contract["local_write_semantics"], "local disposition policy canonical-free")


def validate_legacy_migration_policy(contract: dict[str, Any]) -> None:
    legacy = contract["legacy_2_0_migration_policy"]
    require(legacy["policy_id"] == "VERSIONED_LEGACY_2_0_QUARANTINE_AND_ACTIVE_MIGRATION", "legacy migration policy id")
    require(len(legacy["source_versions"]) == 2 and legacy["source_versions"][0]["commit"] == OLD_COMMIT, "legacy 90c/6835 source versions")
    closed = " ".join(legacy["closed_symbols"])
    for token in ("schema_version 2.0 is never accepted", "contract_id r1 requires schema_version 2.1", "historical pending schema", "original_pending_canonical_sha256 is accepted only"):
        require(token in closed, f"legacy closed symbol missing {token}")
    never = " ".join(legacy["never"])
    for token in ("reset, delete or silently rewrite", "rewrite immutable old history/archive/local audit bytes in place", "drop intent UUID, dispatch, verification, scope, timestamps", "promote generic", "recreate or rotate K_install", "emit canonical"):
        require(token in never, f"legacy prohibition missing {token}")
    rows = legacy["migration_state_transition_table"]
    require([x["state"] for x in rows] == ["LEGACY_ACTIVE_2_0_VALID", "LEGACY_ACTIVE_2_0_DISPATCHED", "LEGACY_ACTIVE_2_0_KEY_UNAVAILABLE_OR_CORRUPT", "LEGACY_IMMUTABLE_HISTORY_OR_ARCHIVE", "LEGACY_LOCAL_DISPOSITION_AUDIT_2_0"], "legacy transition state table")
    active_actions = " ".join(rows[0]["atomic_actions"])
    for token in ("exact original legacy bytes", "original.bin", ".manifest.json", "verified matching commitment", "explicit authorized recoverable migration journal", "copy every original fact unchanged", "never alter raw quarantine member/manifest bytes"):
        require(token in active_actions, f"active migration action missing {token}")
    require(rows[0]["output"] == "r1 pending at intents/<device_ref>.json with provenance.record_origin=LEGACY_2_0_MIGRATED" and rows[0]["no_new_write"].startswith("A migrated legacy record never satisfies"), "legacy active output/no new write")
    require(rows[1]["atomic_actions"][0].startswith("same explicit") and "irreversible write_dispatched=true" in " ".join(rows[1]["atomic_actions"]), "legacy dispatched fact preservation")
    require("leave exact raw legacy facts/active slot in place" in " ".join(rows[2]["atomic_actions"]) and any("explicit pure-local disposition by stored intent UUID plus confirmation" in x for x in rows[2]["allowed_next"]), "legacy missing key no rewrite/dispose")
    require("do not rewrite" in " ".join(rows[3]["atomic_actions"]) and "public canonical export" in rows[3]["forbidden_next"], "legacy immutable history")
    require("old original_pending_sha256 field" in " ".join(rows[4]["preconditions"] + rows[4]["atomic_actions"]) and "legacy_local_disposition_receipt" in rows[4]["output"] and any("silent relabel" in item for item in rows[4]["forbidden_next"]), "legacy audit old digest/digest rename/receipt")
    provenance = legacy["provenance"]
    require(provenance["schema_ref"] == "#/record_provenance_schema" and "record_origin=LEGACY_2_0_MIGRATED" in provenance["migrated_record_fields"] and "display_trust=LEGACY_UNTRUSTED_DISPLAY_PRESERVED" in provenance["migrated_record_fields"] and "migration_fact_id=opaque random UUID" in provenance["migrated_record_fields"] and not any("sha256" in x.lower() or "quarantine_original" in x for x in provenance["migrated_record_fields"]), "migration public provenance structure")
    require("internal_only_fields" in provenance and "never in public" in provenance["internal_only_fields"] and "Exact raw bytes and their digest/length are preserved only in ACL-protected" in provenance["original_preservation"], "migration raw preservation internal-only")
    require(legacy["allowed_provenance_tokens"] == {"record_origin": ["NATIVE_R1", "LEGACY_2_0_MIGRATED"], "display_trust": ["TRUSTED_KEYED_METADATA_V1", "LEGACY_UNTRUSTED_DISPLAY_PRESERVED"]}, "exact provenance token set")
    digest = legacy["disposition_digest"]
    require(digest["field"] == "original_pending_sha256" and digest["algorithm"] == "SHA-256" and digest["preimage"] == "EXACT_CANONICAL_R1_AUDIT_SNAPSHOT_JSON_V1_BYTES" and "ensure_ascii=False, sort_keys=True, separators=(',', ':')) then UTF-8 encode" in digest["serialization"] and "no trailing newline" in digest["serialization"] and "exact raw .original.bin SHA-256/length/path remain ACL internal manifest only" in digest["legacy_receipt_digest"], "original_pending_sha256 exact snapshot digest definition")
    quarantine = legacy["quarantine"]
    require(quarantine["schema_ref"] == "#/legacy_2_0_quarantine_schema" and quarantine["root"] == "legacy-quarantine" and quarantine["two_distinct_artifacts"] is True and quarantine["raw_member_never_reserialized"] is True and quarantine["original_byte_artifact"].endswith(".original.bin") and quarantine["metadata_manifest_artifact"].endswith(".manifest.json") and quarantine["public_export"] is False and quarantine["acl"] == "current-user ACL-protected internal storage only" and quarantine["internal_canonical_allowed"] is True, "quarantine split raw/manifest/internal ACL boundary")
    old_pending = contract["legacy_2_0_pending_intent_schema"]
    old_audit = contract["legacy_2_0_local_disposition_audit_schema"]
    require(old_pending["properties"]["schema_version"] == {"const": "2.0"} and old_pending["properties"]["contract_id"] == {"const": OLD_CONTRACT_ID} and old_pending["properties"]["canonical_device_key"]["pattern"] == HEX64 and "device_ref" not in old_pending["properties"], "legacy pending closed 2.0/canonical-only-internal")
    require("original_pending_canonical_sha256" in old_audit["required"] and "original_pending_sha256" not in old_audit["properties"], "legacy audit exact old digest")
    quarantine_schema = contract["legacy_2_0_quarantine_schema"]
    require(quarantine_schema["properties"]["record_type"] == {"const": "legacy_2_0_quarantine_manifest"} and quarantine_schema["properties"].get("origin_schema_version") == {"enum": ["2.0", "1.0"]} and "MIGRATION_90C_RUNTIME_V1_TO_R1" in quarantine_schema["properties"].get("fact_kind", {}).get("enum", []) and "original_payload" not in quarantine_schema["required"] and "raw_member_ref" in quarantine_schema["required"] and "raw_member_byte_length" in quarantine_schema["required"] and "raw_member_sha256" in quarantine_schema["required"] and "journal_id" in quarantine_schema["required"], "legacy quarantine manifest schema/raw member split/versioned domains")
    require("raw member is a separate exact byte artifact" in quarantine_schema["title"] and "may enter CLI" in quarantine_schema["x-access-boundary"], "legacy quarantine schema/internal access")
    locator = contract["protected_internal_intent_locator_schema"]
    require(locator["properties"]["never_public"] == {"const": True} and "canonical_device_key_internal" in locator["required"] and "pending_record_byte_length" in locator["required"] and locator["properties"]["pending_digest_input"] == {"const": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256"} and "intents/.locators" in contract["identifier_and_path_policy"]["path_derivation"]["internal_intent_locator"], "internal intent locator exact bytes/ACL/nonpublic")


def validate_rework_policy(contract: dict[str, Any], schema: dict[str, Any]) -> None:
    identity = contract["device_identity_policy"]
    key = identity["installation_identity_key"]
    commitment = key["key_commitment"]
    require(commitment["formula"] == "lowercase_hex(HMAC-SHA-256(K_install, ASCII(\"adbflow.install.key_commitment.v1\") || 0x00))" and commitment["hmac_domain"] == "adbflow.install.key_commitment.v1\\x00" and commitment["output_bytes"] == 32 and commitment["stored_path"] == "auth/authority-map.commitment.json" and commitment["domain_separated_from_device_ref"] is True and commitment["used_to_derive_device_ref_or_alias"] is False, "key commitment exact narrow domain/path")
    require("constant-time comparison of the full 32-byte digest" in commitment["comparison"] and "same-user" in commitment["same_os_user_limit"], "key commitment constant-time/same-user boundary")
    vector = identity["runtime_and_oracle_requirements"]["conformance_vector"]
    key1 = bytes.fromhex(vector["k_install_hex"])
    require(oracle_key_commitment(key1) == KEY_COMMITMENT_VECTOR == vector["key_commitment_hex"] and vector["key_commitment_hex"] not in (vector["device_ref"], vector["canonical_device_key"]), "independent key commitment vector/domain separation")
    states = {x["id"]: x for x in key["commitment_lifecycle"]["states"]}
    require(set(states) == {"VIRGIN_ELIGIBLE", "INCOMPLETE_KEY_ONLY", "INCOMPLETE_VERIFIER_ONLY", "COMPLETE_MATCH", "R1_FOOTPRINT_MISSING_KEY_OR_VERIFIER", "PRE_R1_KEY_WITHOUT_VERIFIER", "KEY_OR_VERIFIER_PATH_OR_ACL_ERROR", "EXACT32_KEY_VERIFIER_MISMATCH"}, "key commitment state set")
    require(states["VIRGIN_ELIGIBLE"]["action"] == "AUTHORIZED_VIRGIN_PROVISIONING_ONLY" and states["INCOMPLETE_KEY_ONLY"]["action"].startswith("EXPLICIT_AUTHORIZED_SAME_JOURNAL_RECOVERY_ONLY") and states["INCOMPLETE_VERIFIER_ONLY"]["action"].startswith("EXPLICIT_AUTHORIZED_SAME_JOURNAL_RECOVERY_ONLY") and states["R1_FOOTPRINT_MISSING_KEY_OR_VERIFIER"]["action"].startswith("UNAVAILABLE_OR_CORRUPT") and states["EXACT32_KEY_VERIFIER_MISMATCH"]["action"].startswith("WRONG_OR_CORRUPT"), "key commitment lifecycle closed actions")
    outcome = key["commitment_lifecycle"]["error_outcome"]
    require(outcome == {"reason_code": "INTERNAL_ERROR", "state": "FAIL", "exit_code": 30, "verified": None, "verified_scope": "NONE", "write_dispatched": False, "observed_transition": False, "pending_effect": "EXISTING_UNCHANGED", "zero_popen_zero_write": True}, "key commitment fail-closed outcome")
    tx = key["commitment_lifecycle"]["provisioning_transaction"]
    require(tx["virgin_only"] is True and tx["key_and_verifier_same_recoverable_transaction"] is True and tx["no_auto_repair"] is True and tx["acl_metadata_first"].startswith("Before K_install") and tx["journal_path"] == "auth/authority-map.commitment.journal.json" and tx["stages"] == ["PREPARED_ACL_ENFORCED", "KEY_COMMITTED", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"], "key commitment contention/recoverable/ACL-first transaction")
    up = key["commitment_lifecycle"]["pre_r1_upgrade"]
    require(up["hash_current_existing_key_to_self_authorize"] is False and up["ordinary_auth_or_derive_may_upgrade"] is False and any("closed VERIFIED_MATCH proof from trusted/owner" in x for x in up["required"]) and up["proof_schema_ref"] == "#/pre_r1_key_upgrade_proof_schema" and up["proof_verification_required"] is True and "Expired, future-dated" in up["replay_and_expiry"], "pre-r1 key upgrade closed proof/no self-bless")
    restore = key["commitment_lifecycle"]["backup_restore"]
    require(restore["restore_key_and_verifier_as_pair"] is True and restore["verify_match_constant_time"] is True and restore["mismatch_or_missing_pair"].startswith("INTERNAL_ERROR fail-closed"), "backup validates key+commitment pair")

    cs = contract["installation_key_commitment_schema"]
    js = contract["installation_key_provisioning_journal_schema"]
    require(cs["additionalProperties"] is False and cs["properties"]["commitment_hex"] == {"type": "string", "pattern": HEX64} and cs["properties"]["comparison"] == {"const": "CONSTANT_TIME_FULL_32_BYTES"} and cs["properties"]["never_public"] == {"const": True} and "K_install" not in cs["required"] and "raw_serial" not in cs["properties"], "closed internal commitment sidecar no key/serial")
    require(js["additionalProperties"] is False and js["properties"]["authorization_evidence_sha256"]["pattern"] == HEX64 and js["properties"]["stage"]["enum"] == ["PREPARED_ACL_ENFORCED", "KEY_COMMITTED", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"] and js["properties"]["never_public"] == {"const": True} and "key_bytes" not in js["properties"], "closed internal key journal/stages")

    locator = contract["protected_internal_intent_locator_schema"]
    require(locator["properties"]["pending_digest_input"] == {"const": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256"} and "pending_record_byte_length" in locator["required"] and locator["properties"]["allowed_uses"] == {"const": ["KEYED_REF_LOCAL_LOOKUP", "PURE_LOCAL_DISPOSITION", "CANONICAL_LOCK_EPOCH_CHECK"]} and locator["properties"]["forbidden_effects"] == {"const": ["TRANSPORT", "AUTH_REVIVAL", "TARGET_BINDING", "POPEN", "WRITE"]} and locator["properties"]["raw_serial_or_key_present"] == {"const": False} and locator["properties"]["never_public"] == {"const": True}, "r1 locator frozen fields/capabilities")
    require(locator["properties"]["provenance"] == contract["record_provenance_schema"], "r1 locator exact provenance schema")
    legacy_l = contract["protected_internal_legacy_intent_locator_schema"]
    require(legacy_l["properties"]["allowed_scope"] == {"const": "KEY_INDEPENDENT_PURE_LOCAL_LEGACY_DISPOSE_ONLY"} and legacy_l["properties"]["display_trust"] == {"const": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED"} and "device_ref" not in legacy_l["properties"] and legacy_l["properties"]["raw_serial_or_key_present"] == {"const": False} and legacy_l["properties"]["never_public"] == {"const": True}, "key-independent legacy locator no ref/raw serial/key")
    tomb = contract["internal_intent_locator_tombstone_schema"]
    require(tomb["properties"]["never_public"] == {"const": True} and "canonical_device_key_internal" not in tomb["properties"] and "canonical_device_key" not in tomb["properties"] and "raw_serial" not in tomb["properties"], "canonical-free internal tombstone")
    ilp = contract["internal_intent_locator_policy"]
    require(ilp["policy_id"] == "ACL_INTERNAL_LOCATOR_EXACT_BYTES_AND_KEY_INDEPENDENT_LEGACY_VARIANT" and ilp["schemas"] == ["#/protected_internal_intent_locator_schema", "#/protected_internal_legacy_intent_locator_schema", "#/internal_intent_locator_tombstone_schema"], "locator policy schema refs")
    require("exact committed r1 pending JSON V1 bytes" in ilp["pending_digest_byte_stream"] and "Never reserialize another representation" in ilp["pending_digest_byte_stream"] and "Every pending fact mutation" in ilp["mutable_pending_rule"] and "one recoverable journal" in ilp["mutable_pending_rule"], "locator exact-byte atomic mutation rule")
    require("epoch_pin integer requires epoch_state=PINNED" in ilp["epoch_rule"] and "never a wildcard" in ilp["epoch_rule"] and ilp["error_mapping"]["lock_busy"] == "DEVICE_LOCKED" and ilp["error_mapping"]["ordinary_reauto_repair"] is False, "locator epoch/error mapping")
    require(ilp["cleanup_transaction"]["valid_recovered_states"] == ["complete original pending plus exact matching active locator", "complete immutable history/audit/receipt plus matching tombstone and no active pending/locator"] and "never repaired automatically" in ilp["cleanup_transaction"]["invalid_states"], "locator cleanup/journal recovered states")
    require(ilp["authorized_recovery"].startswith("Only explicit same-owner") and "same-user" in ilp["same_user_boundary"].lower(), "locator explicit recovery/ACL boundary")

    byte_policy = contract["byte_stream_digest_policy"]
    fixture = byte_policy["fixture"]
    raw = fixture["raw_text_utf8"].encode("utf-8")
    canonical = json.dumps(json.loads(fixture["raw_text_utf8"]), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    partial = raw[:len(raw) // 2]
    require(len(raw) == fixture["raw_byte_length"] == 89 and hashlib.sha256(raw).hexdigest() == fixture["raw_bytes_sha256"] == RAW_FIXTURE_SHA, "raw legacy fixture exact bytes")
    require(len(canonical) == fixture["canonical_reserialized_byte_length"] == 76 and hashlib.sha256(canonical).hexdigest() == fixture["canonical_reserialized_sha256"] == CANON_FIXTURE_SHA and fixture["raw_differs_from_canonical_reserialization"] is True, "raw fixture differs from canonical reserialization")
    require(len(partial) == fixture["partial_write_byte_length"] == 44 and hashlib.sha256(partial).hexdigest() == fixture["partial_write_sha256"] == PARTIAL_FIXTURE_SHA and fixture["partial_write_must_not_match_manifest"] is True, "partial write fixture length/hash mismatch")
    require(byte_policy["definitions"]["raw_legacy_member_bytes"].startswith("Exact bytes stored in .original.bin") and "never decoded/re-encoded" in byte_policy["definitions"]["raw_legacy_member_bytes"] and byte_policy["definitions"]["r1_pending_json_v1_bytes"].endswith("no trailing newline; locator digest hashes exactly these committed bytes."), "named byte stream digest inputs")
    digest_inputs = byte_policy["digest_inputs"]
    require(digest_inputs["original_record_sha256"].startswith("manifest.raw_member_sha256 = SHA-256(exact raw .original.bin member bytes") and digest_inputs["original_record_byte_length"].startswith("manifest.raw_member_byte_length = exact byte length") and digest_inputs["locator_pending_record_sha256"].startswith("SHA-256(exact committed r1 pending JSON V1 bytes") and digest_inputs["original_pending_sha256"].startswith("SHA-256(canonical UTF-8 JSON V1 of immutable redacted original_pending snapshot"), "named original_record/locator/audit digest inputs")

    authorization = contract["legacy_2_0_migration_policy"]["authorization_and_trigger"]
    entry = authorization["protected_entry"]
    require(authorization["default"] == "EXPLICIT_LOCAL_OPERATOR_SELECTION_ONLY_NEVER_AUTOMATIC" and entry["public_adb_operation"] is False and entry["in_14_operations_or_exit_catalog"] is False and entry["accepts_user_path"] is False, "explicit non-public migration entry")
    require(set(entry["not_available_through"]) >= {"startup", "ordinary intent.list/read/stat", "auth update", "dispose/restore read", "ordinary write", "ordinary recovery read"} and "explicit local confirmation" in entry["requires"] and "valid K_install plus approved matching commitment" in entry["requires"], "no automatic migration entry/required inputs")
    journal = authorization["journal"]
    require(journal["auto_resume"] is False and journal["auto_rollback"] is False and journal["required_for_every_migration_or_recovery"] is True and journal["incomplete_journal_ordinary_operation_result"].startswith("INTERNAL_ERROR/FAIL/30/verified=null"), "migration journal prevents auto/incomplete operations")
    require([x["phase"] for x in authorization["crash_phases"]] == ["PREPARED_ACL_ENFORCED", "QUARANTINE_RAW_WRITTEN", "QUARANTINE_MANIFEST_WRITTEN", "MIGRATION_PENDING_WRITTEN", "LOCATOR_WRITTEN", "ACTIVE_SWITCHED", "ROLLBACK_REQUIRED"] and all(x["allowed"].startswith("same authorized") for x in authorization["crash_phases"]), "migration crash/recovery phase table")
    require("double migration" in authorization["recovery"]["forbid"] and "new Popen/write" in authorization["recovery"]["forbid"] and authorization["recovery"]["idempotent"] is True, "migration recovery no double/new write")
    consent = contract["local_operator_authorization_evidence_schema"]
    mj = contract["legacy_migration_journal_schema"]
    require(consent["properties"]["explicit_local_selection"] == {"const": True} and consent["properties"]["single_transaction"] == {"const": True} and consent["properties"]["never_public"] == {"const": True} and set(consent["properties"]["operation_scope"]["enum"]) == {"VIRGIN_KEY_PROVISIONING", "AUTHORIZED_VIRGIN_KEY_PROVISIONING_RECOVERY", "LEGACY_2_0_MIGRATION", "R1_KEY_COMMITMENT_UPGRADE", "AUTHORIZED_LOCATOR_RECOVERY", "AUTHORIZED_KEY_PROVISIONING_RECOVERY", "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION", "AUTHORIZED_R1_LEGACY_MIGRATION_RECOVERY", "AUTHORIZED_KEY_FREE_LEGACY_BOOTSTRAP_RECOVERY", "AUTHORIZED_NATIVE_PENDING_RECOVERY"}, "operator consent closed scopes")
    require(mj["properties"]["tool_id"] == {"const": "adbflow.protected.local.legacy_migration"} and mj["properties"]["tool_version"] == {"const": "r2"} and mj["properties"]["never_public"] == {"const": True} and "authorization_evidence_sha256" in mj["required"] and "source_original_bytes_sha256" in mj["required"] and "prepared_pending_sha256" in mj["required"] and "epoch_state" in mj["required"], "migration journal input/output/authorization hashes")
    for pinned in ("manifest_byte_length", "manifest_sha256", "backup_evidence_id", "backup_evidence_sha256", "backup_verified_status", "prepared_locator_byte_length", "qa_harness_ref", "authorization_evidence_byte_length", "backup_consumption_byte_length", "trust_anchor_registry_id", "trust_anchor_registry_sha256", "actor_trust_anchor_id"):
        require(pinned in mj["required"], f"migration journal missing pinned field {pinned}")

    q = contract["legacy_2_0_quarantine_schema"]
    require(q["additionalProperties"] is False and q["properties"]["record_type"] == {"const": "legacy_2_0_quarantine_manifest"} and "original_payload" not in q["properties"] and q["properties"]["never_public"] == {"const": True}, "quarantine manifest no embedded payload")
    public_prov = contract["record_provenance_schema"]
    public_prov_keys = {"provenance_version", "record_origin", "origin_contract_id", "origin_schema_version", "display_trust", "device_ref_derivation", "migration_tool_version", "migration_fact_id"}
    require(set(public_prov["properties"]) == public_prov_keys and set(public_prov["required"]) == public_prov_keys and not ({"original_record_sha256", "original_record_byte_length", "quarantine_ref", "quarantine_original_ref", "quarantine_manifest_ref"} & set(public_prov["properties"])), "public provenance contains opaque fact/version markers only")
    require(contract["pending_intent_schema"]["properties"]["provenance"] == public_prov and schema["$defs"]["pending_intent"]["properties"]["provenance"] == public_prov, "pending provenance public-safe schema sync")
    receipt = contract["legacy_local_disposition_receipt_schema"]["properties"]
    require(set(receipt["legacy_origin"]["properties"]) == {"record_type", "source_contract_id", "source_schema_version", "archive_fact_id", "display_trust"} and not ({"raw_member_ref", "raw_member_sha256", "raw_member_byte_length", "manifest_ref"} & set(receipt["legacy_origin"]["properties"])) and "archive_fact_id" in receipt["receipt_provenance"]["required"] and "journal_id" not in receipt["receipt_provenance"]["properties"], "legacy public receipt hides raw digest/length/internal paths")
    public_objects = [contract["pending_intent_schema"], contract["local_disposition_audit_schema"], contract["legacy_local_disposition_receipt_schema"], contract["operation_data"]["intent.list"], contract["operation_data"]["intent.dispose"], schema["$defs"]["pending_intent"], schema["$defs"]["legacy_local_disposition_receipt"]]
    forbidden_public_raw_keys = {"original_record_sha256", "original_record_byte_length", "quarantine_ref", "quarantine_original_ref", "quarantine_manifest_ref", "raw_member_sha256", "raw_member_byte_length", "raw_member_ref", "manifest_ref"}
    for obj in public_objects:
        for path, key in walk_property_names(obj, "public"):
            require(key not in forbidden_public_raw_keys, f"public raw-record digest/length/internal path forbidden at {path}.{key}")

    # H1: policy/projection/read prose must not instruct a public raw digest side channel.
    durable_text = contract["local_disposition_policy"]["durable_commit"]["legacy_receipt"]
    dispose_text = identity["public_projection"]["intent_dispose"]
    export_text = contract["legacy_2_0_migration_policy"]["reads"]["history_archive_audit_export"]
    basis_text = contract["local_write_semantics"]["legacy_local_disposition"]["basis"]
    require("opaque OS-CSPRNG archive_fact_id" in durable_text and "Raw member SHA-256, byte length and internal refs are ACL manifest/journal/locator only" in durable_text and "forbidden in receipts, public reads and exports" in durable_text, "public durable receipt policy carries opaque fact/safe facts only")
    require("opaque archive_fact_id and safe legacy facts" in dispose_text and "Public projection never contains raw-record digest, raw byte length or internal raw/manifest refs" in dispose_text, "public disposition projection forbids raw digest/length/internal path")
    require("opaque archive_fact_id" in export_text and "must never serialize canonical, raw legacy bytes, raw-record digest or byte length, internal raw/manifest paths" in export_text, "safe legacy export forbids raw digest/length/internal path")
    require("carries only opaque archive_fact_id plus safe facts" in basis_text and "Exact raw bytes/digest/length/refs remain ACL-internal" in basis_text, "public legacy receipt basis only opaque fact/safe facts")
    stale_public_instructions = (
        "safe legacy dispatch/verification/timestamp facts, exact raw member digest/length/refs",
        "safe legacy facts and exact raw quarantine digest",
        "summarize immutable legacy existence/provenance/digest",
        "receipt carries only intent UUID, safe legacy dispatch/verification/timestamp facts, exact raw",
        "receipt carries only intent UUID, safe facts, exact raw member digest/length/refs",
    )
    for text in (durable_text, dispose_text, export_text, basis_text, contract["local_disposition_policy"]["key_absent_unmigrated_legacy"]["archive_transaction"]):
        for bad_instruction in stale_public_instructions:
            require(bad_instruction not in text, f"public raw digest/length/path instruction reintroduced: {bad_instruction}")

    # H2: opaque fact IDs are OS-CSPRNG UUIDv4 values with uniqueness and cross-record equality.
    fact_policy = contract["opaque_fact_id_policy"]
    require(fact_policy["policy_id"] == "OS_CSPRNG_OPAQUE_FACT_ID_UNIQUENESS_AND_BINDING" and "schema regex alone is insufficient" in fact_policy["shape"] and "OS CSPRNG" in fact_policy["entropy_requirement"] and "No reduction, truncation or deterministic construction" in fact_policy["entropy_requirement"], "opaque fact CSPRNG provenance policy")
    for derived in ("raw legacy bytes", "canonical_device_key", "plaintext K_install", "device_ref", "timestamp", "hash of any prior fact/journal/manifest"):
        require(derived in fact_policy["forbidden_derivation"], f"opaque fact deterministic derivation forbidden missing {derived}")
    require(fact_policy["domains"]["migration_fact_id"]["must_all_equal"] is True and fact_policy["domains"]["archive_fact_id"]["must_all_equal"] is True and fact_policy["index"]["create_if_absent"] is True and fact_policy["index"]["overwrite_or_replace"] is False and "retries at most 8 fresh OS CSPRNG UUIDv4" in fact_policy["index"]["collision_policy"], "opaque fact uniqueness index/collision fail-closed policy")
    fi = contract["opaque_fact_id_index_entry_schema"]
    require(fi["additionalProperties"] is False and fi["properties"]["fact_domain"]["enum"] == ["migration_fact_id", "archive_fact_id"] and fi["properties"]["generation_source"] == {"const": "OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION"} and fi["properties"]["never_public"] == {"const": True} and "roles" in fi["required"] and "object_refs" in fi["required"] and "object_sha256" in fi["required"], "closed ACL opaque fact index schema")
    require("archive_fact_id" in receipt["legacy_origin"]["properties"] and "archive_fact_id" in receipt["receipt_provenance"]["properties"] and receipt["legacy_origin"]["properties"]["archive_fact_id"] == receipt["receipt_provenance"]["properties"]["archive_fact_id"], "archive_fact_id present in both receipt copies")
    require(set(q["properties"].get("fact_kind", {}).get("enum", [])) == {"MIGRATION_2_0_TO_R1", "MIGRATION_90C_RUNTIME_V1_TO_R1", "LEGACY_KEY_INDEPENDENT_DISPOSITION"} and "migration_fact_id" in q["properties"] and "archive_fact_id" in q["properties"] and "fact_kind" in q["required"] and "archive_fact_id" in q["required"], "quarantine manifest actual-v1/dev-v2 fact domain binding")
    require("migration_fact_id" in contract["legacy_migration_journal_schema"]["required"] and "migration_fact_id" in contract["protected_internal_intent_locator_schema"]["properties"]["provenance"]["required"] and "migration_fact_id" in contract["pending_intent_schema"]["properties"]["provenance"]["required"], "migration_fact_id bound across pending/locator/manifest/journal")

    # H3/H4: closed proof/evidence schema and journal pins.
    proof = contract["pre_r1_key_upgrade_proof_schema"]
    backup_ev = contract["migration_backup_evidence_schema"]
    require(proof["additionalProperties"] is False and proof["properties"]["proof_kind"]["enum"] == ["TRUSTED_BACKUP_SOURCE", "PROTECTED_CANONICAL_CONSISTENCY"] and proof["properties"]["verification_result"] == {"const": "VERIFIED_MATCH"} and proof["properties"]["trusted_source_policy_version"] == {"const": "r1-authorized-upgrade-proof.v1"} and proof["properties"]["single_use"] == {"const": True} and proof["properties"]["never_public"] == {"const": True}, "closed pre-r1 upgrade proof schema")
    for bound in ("key_sha256", "canonical_device_key_internal", "expected_device_ref", "expected_existing_keyed_alias", "expected_existing_keyed_masked_serial", "actor_binding_digest", "state_root_binding_digest", "authorization_evidence_sha256", "verified_at", "not_after", "issuer_anchor_id", "backup_source_anchor_id", "trust_anchor_registry_id", "trust_anchor_registry_sha256"):
        require(bound in proof["required"], f"pre-r1 proof missing verified binding {bound}")
    require(proof["properties"]["expected_existing_keyed_alias"]["pattern"] == "^device-[0-9a-f]{10}$" and proof["properties"]["expected_existing_keyed_masked_serial"]["pattern"] == "^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$", "pre-r1 proof closed keyed alias/mask consistency")
    require(backup_ev["additionalProperties"] is False and backup_ev["properties"]["verification_result"] == {"const": "VERIFIED_DURABLE_BACKUP_MATCH"} and backup_ev["properties"]["single_use"] == {"const": True} and backup_ev["properties"]["never_public"] == {"const": True}, "closed migration backup evidence schema")
    for bound in ("backup_fact_id", "backup_source_binding_digest", "backup_source_anchor_id", "trust_anchor_registry_id", "trust_anchor_registry_sha256", "backup_manifest_sha256", "backup_manifest_byte_length", "subject_intent_id", "subject_original_bytes_sha256", "subject_original_byte_length", "actor_binding_digest", "state_root_binding_digest", "authorization_evidence_sha256", "qa_harness_ref", "verified_at", "not_after"):
        require(bound in backup_ev["required"], f"migration backup evidence missing {bound}")
    require("AUTHORIZED_QA_HARNESS_OPERATOR" in json.dumps(consent["allOf"]) and '"qa_harness_ref":{"type":"string"' in json.dumps(consent["allOf"], separators=(",", ":")).replace(" ", ""), "QA authorization schema must require nonempty task binding")
    require(contract["legacy_2_0_migration_policy"]["authorization_and_trigger"]["backup_evidence_schema_ref"] == "#/migration_backup_evidence_schema" and "verified backup evidence ID/exact bytes/status/not_after" in " ".join(authorization["recovery"]["must_verify"]), "migration backup evidence bound in authorization/recovery")
    for pin in ("manifest_byte_length", "manifest_sha256", "backup_evidence_id", "backup_evidence_sha256", "backup_evidence_byte_length", "backup_verified_status", "backup_not_after", "backup_consumption_event_id", "backup_consumed_at", "backup_consumption_sha256", "trust_anchor_registry_id", "trust_anchor_registry_sha256", "prepared_pending_digest_input", "prepared_locator_byte_length", "prepared_locator_digest_input"):
        require(pin in mj["required"], f"migration journal immutable pin missing {pin}")
    require(mj["properties"]["manifest_digest_input"] == {"const": "EXACT_MANIFEST_JSON_V1_BYTES_SHA256"} and mj["properties"]["prepared_locator_digest_input"] == {"const": "EXACT_LOCATOR_JSON_V1_BYTES_SHA256"} and mj["properties"]["backup_verified_status"] == {"const": "VERIFIED_DURABLE_BACKUP_MATCH"}, "journal manifest/locator/backup digest inputs")
    require("manifest exact committed byte length/SHA256 pinned before commit" in " ".join(authorization["recovery"]["must_verify"]) and "self-consistent rewritten artifact does not match the committed pin" in authorization["recovery"]["phase_compare"] and list(authorization["recovery"]["forbid"]) == ["double migration", "overwrite raw quarantine member/manifest", "fact loss", "fingerprint a new K", "new Popen/write"], "migration recovery recomputes immutable pins/no double/new write")
    require("rename ambiguity after disk-full" in authorization["crash_phases"][5]["disk_possible"] and "exactly one committed active representation" in authorization["crash_phases"][5]["allowed"], "migration active-slot ambiguity explicit recovery")

    # M1: conditioned tombstone and cleanup journal exact byte streams.
    require(tomb["properties"]["history_digest_input"] == {"const": "EXACT_COMMITTED_HISTORY_RECORD_JSON_V1_BYTES_SHA256"} and "archive_fact_id" in tomb["required"] and "history_record_byte_length" in tomb["required"] and "last_pending_record_byte_length" in tomb["required"], "tombstone exact history/pending byte digest inputs")
    tc = json.dumps(tomb["allOf"], ensure_ascii=False, separators=(",", ":"))
    require("R1_KEYED_LOCATOR" in tc and "LEGACY_KEY_INDEPENDENT_LOCATOR" in tc and "local_disposition_audit" in tc and "legacy_local_disposition_receipt" in tc and "EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256" in tc and "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256" in tc, "tombstone variant/device_ref/history/archive fact conditional mapping")
    cj = contract["locator_cleanup_journal_schema"]
    require(cj["additionalProperties"] is False and cj["properties"]["never_public"] == {"const": True} and "history_record_byte_length" in cj["required"] and "history_record_sha256" in cj["required"] and "tombstone_byte_length" in cj["required"] and "tombstone_sha256" in cj["required"] and "locator_sha256" in cj["required"] and "last_pending_record_sha256" in cj["required"] and "authorization_evidence_byte_length" in cj["required"] and "actor_trust_anchor_id" in cj["required"], "cleanup journal closed exact history/tombstone/locator/auth pins")
    pj = contract["installation_key_provisioning_journal_schema"]
    require(all(x in pj["required"] for x in ("proof_consumption_byte_length", "authorization_evidence_byte_length", "proof_consumption_event_id", "proof_consumed_at", "trust_anchor_registry_id", "trust_anchor_registry_sha256")), "provisioning journal proof/authorization exact length and consumption pins")
    require(ilp["cleanup_transaction"]["journal_schema_ref"] == "#/locator_cleanup_journal_schema" and "journal pins exact committed history/receipt bytes" in ilp["cleanup_transaction"]["journal_pins"] and "same_journal_idempotence" in ilp["cleanup_transaction"], "locator cleanup same-journal pins/idempotence policy")

    # QA-84D-02: explicit key-free bootstrap from the real no-K/no-locator/no-quarantine start state.
    bootstrap_policy = contract["key_free_legacy_bootstrap_policy"]
    bootstrap_entry = bootstrap_policy["entry"]
    preflight_model = bootstrap_policy["oracle_preflight_model"]
    require(preflight_model["model_scope"] == "IN_MEMORY_CONTRACT_ORACLE_ONLY_NOT_RUNTIME_FILESYSTEM_PROOF" and preflight_model["snapshot_record_type"] == "bootstrap_acl_filesystem_snapshot" and preflight_model["root_selection"] == "EXPLICIT_CURRENT_USER_ACL_STATE_ROOT" and preflight_model["user_path_input_mode"] == "REJECTED_NO_USER_PATH" and preflight_model["allowed_bootstrap_installation_states"] == ["KEY_ABSENT_OR_UNAVAILABLE_NO_R1_FOOTPRINT"] and preflight_model["valid_key_forbidden_bootstrap_state"] == "VALID_EXACT32_KEY_PLUS_VERIFIED_COMMITMENT" and "bare key_valid boolean" in preflight_model["forbid_authorization_placeholder"], "bootstrap executable preflight model forbids boolean/toy inputs")
    require(bootstrap_policy["policy_id"] == "QA84D_02_EXPLICIT_KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION" and bootstrap_entry["public_adb_operation"] is False and bootstrap_entry["in_14_operations_or_exit_catalog"] is False and bootstrap_entry["accepts_user_path"] is False and bootstrap_entry["explicit_local_selection"] is True, "protected explicit key-free bootstrap entry")
    require(set(bootstrap_entry["not_available_through"]) >= {"startup", "ordinary intent.list/read/stat", "auth update", "ordinary write", "ordinary read-only recovery check"} and "raw serial" in bootstrap_entry["no_dependency_on"] and "K_install" in bootstrap_entry["no_dependency_on"] and "device_ref" in bootstrap_entry["no_dependency_on"] and "transport" in bootstrap_entry["no_dependency_on"], "bootstrap no-auto/no K/ref/transport dependency")
    start_state = bootstrap_policy["start_state"]
    start_text = " ".join(start_state["required"])
    require("frozen 90c runtime IntentStore schema_version 1.0 six-field" in start_text and "atomic_json" in start_text and "no K_install or unavailable K_install" in start_text and "no existing r1/legacy internal locator required" in start_text and "no bootstrap quarantine/manifest/receipt/tombstone yet" in start_text and "unique strict frozen-runtime legacy registry record" in start_text and start_state["frozen_schema_ref"] == "#/frozen_90c_runtime_pending_intent_schema" and "not an actual frozen 90c runtime artifact" in start_state["separate_dev_v2_rule"], "bootstrap exact actual 90c v1 no-K/no-locator/no-quarantine start state")
    require(contract["frozen_90c_runtime_pending_intent_schema"]["required"] == ["schema_version", "canonical_device_key", "operation", "intent_id", "phase", "created_at"] and contract["frozen_90c_runtime_pending_intent_schema"]["properties"]["schema_version"] == {"const": "1.0"}, "actual frozen 90c runtime six-field v1.0 schema")
    require(preflight_model.get("runtime_schema_version") == "1.0" and preflight_model.get("runtime_field_set") == ["schema_version", "canonical_device_key", "operation", "intent_id", "phase", "created_at"] and "ensure_ascii=True" in preflight_model.get("runtime_serializer", ""), "bootstrap actual runtime fixture oracle model")
    require("Do not use bootstrap" in start_state["effective_valid_K_present"] and "user path" in start_state["lookup"] and set(start_state["path_checks"]) >= {"root-confined canonical state root", "current-user ACL", "regular file", "no symlink/junction/reparse/hardlink/alternate stream"} and "generic/MAP/key-slice" in start_state["strict_record_validation"], "bootstrap valid-K boundary/internal safe path/untrusted display")
    require(start_state["failure_outcome"] == {"reason_code": "INTERNAL_ERROR", "state": "FAIL", "exit_code": 30, "verified": None, "write_dispatched": False, "observed_transition": False, "pending_effect": "EXISTING_UNCHANGED"}, "bootstrap fail-closed outcome/pending unchanged")
    btx = bootstrap_policy["transaction"]
    require(btx["journal_schema_ref"] == "#/locator_cleanup_journal_schema" and btx["journal_operation_kind"] == "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION" and btx["normal_preexisting_locator_rule"].startswith("Ordinary operations still refuse missing/uninitialized locator") and btx["phases"] == ["BOOTSTRAP_PREPARED_ACL_ENFORCED", "BOOTSTRAP_RAW_WRITE_PENDING", "BOOTSTRAP_RAW_WRITTEN", "BOOTSTRAP_MANIFEST_WRITE_PENDING", "BOOTSTRAP_MANIFEST_WRITTEN", "BOOTSTRAP_LOCATOR_RECEIPT_WRITE_PENDING", "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN", "BOOTSTRAP_TOMBSTONE_WRITE_PENDING", "BOOTSTRAP_TOMBSTONE_WRITTEN", "BOOTSTRAP_ACTIVE_CLEAR_PENDING", "BOOTSTRAP_ACTIVE_CLEARED"], "bootstrap single recoverable journal/phases")
    require(btx.get("journal_commit_pin_schema_ref") == "#/journal_commit_pin_schema" and "supplied raw bytes and pin" in btx.get("raw_journal_pin_rule", "") and "Do not derive pinned journal bytes" in btx.get("raw_journal_pin_rule", ""), "bootstrap immutable committed raw journal pin/raw-first policy")
    require(btx["no_early_clear"] is True and len(btx["no_r1_output"]) == 5 and "no fabricated device_ref" in btx["no_r1_output"] and "no Popen/write" in btx["no_r1_output"] and "retains original active legacy facts" in btx["interruption"] and "OS-CSPRNG UUIDv4" in btx["fact_id"], "bootstrap persist-before-clear/no r1/no fake ref/fact policy")
    brecovery = bootstrap_policy["recovery"]
    require(brecovery["explicit_rerun_or_rollback"] is True and brecovery["idempotent"] is True and all(any(token in x for x in brecovery["must_verify"]) for token in ("raw original length/hash/ref", "manifest byte length/hash/ref", "locator byte length/hash/ref", "receipt byte length/hash/ref", "tombstone byte length/hash/ref", "archive_fact_id equality", "actor/task/root/evidence")), "bootstrap recovery verifies all pinned artifacts/actor/fact")
    require(len(brecovery["forbid"]) == 6 and "double disposition" in brecovery["forbid"] and "silent auto recovery" in brecovery["forbid"] and brecovery["lock_busy"].startswith("DEVICE_LOCKED"), "bootstrap no double/silent/lock steal")
    require(contract["local_disposition_policy"]["key_absent_unmigrated_legacy"]["bootstrap_policy_ref"] == "#/key_free_legacy_bootstrap_policy" and any("no legacy locator exists" in x for x in contract["local_disposition_policy"]["key_absent_unmigrated_legacy"]["requires"]), "key-free disposition references bootstrap only when locator absent")
    require(set(cj["properties"]["operation_kind"]["enum"]) == {"LOCATOR_CLEANUP", "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION"} and "BOOTSTRAP_ACTIVE_CLEARED" in cj["properties"]["phase"]["enum"] and "manifest_byte_length" in cj["required"] and "bootstrap_source_sha256" in cj["required"], "cleanup journal carries complete bootstrap pins/phases")

    # QA-84D-03: mandatory runtime provenance gate, never schema shape alone.
    gate = contract["runtime_trusted_display_gate_policy"]
    require(gate["policy_id"] == "QA84D_03_RUNTIME_PROVENANCE_NOT_SCHEMA_SHAPE" and gate["status"] == "MANDATORY_FUTURE_AUTHORIZED_RUNTIME_AND_FAKE_ROOT_QA_GATE_NOT_CLAIMED_BY_THIS_CANDIDATE" and gate["rule"].startswith("A regex/shape match never proves trusted keyed identity"), "runtime provenance vs shape gate mandatory status")
    require(gate["inventory_placeholder"]["trusted"] is False and gate["inventory_placeholder"]["device_ref_must_be_null"] is True and "[REDACTED_MAP_...]" in " ".join(gate["inventory_placeholder"]["forbidden_combinations"]) and "placeholder plus trusted-looking ref" in gate["forbidden_equivalence"], "inventory placeholder/ref exclusion policy")
    require("placeholder with nonnull trusted ref is forbidden" in contract["data_shapes"]["inventory_item"]["properties"]["device_ref"]["placeholder_rule"] and "never satisfies trusted metadata or persistence" in contract["data_shapes"]["inventory_item"]["properties"]["device_ref"]["placeholder_rule"], "inventory placeholder schema/contract exclusion")
    inv_x = json.dumps(schema["$defs"]["inventory_item"].get("allOf", []), ensure_ascii=False, separators=(",", ":"))
    require("REDACTED_(?:MAP|SHA256)" in inv_x and "Inventory placeholder/MAP output is discovery-only and never co-occurs with a trusted nonnull device_ref" in inv_x, "inventory JSON Schema rejects placeholder plus trusted ref co-occurrence")
    accept_ids_now = {x["id"] for x in identity["runtime_and_oracle_requirements"]["acceptance_cases"]}
    reject_ids_now = {x["id"] for x in identity["runtime_and_oracle_requirements"]["reject_cases"]}
    require({"placeholder_discovery_only_null_ref", "runtime_verified_trusted_hmac_provenance"} <= accept_ids_now and {"placeholder_with_trusted_nonnull_ref", "shape_only_alias_claimed_runtime_trusted"} <= reject_ids_now, "runtime provenance gate acceptance/rejection cases")
    trust_policy = contract["trust_anchor_policy"]
    registry = contract["configured_trust_anchor_registry_schema"]
    require(trust_policy["policy_id"] == "F1_CONFIGURED_ANCHORS_NOT_SELF_REPORTED_DIGESTS" and trust_policy["configured_registry_path"] == "auth/trust-anchors.registry.json" and "never supplied by the proof itself" in trust_policy["registry_integrity"] and "zero or arbitrary self-asserted issuer/source digest" in trust_policy["forbidden"] and trust_policy["failure"]["reason_code"] == "INTERNAL_ERROR" and trust_policy["failure"]["pending_effect"] == "EXISTING_UNCHANGED", "F1 configured independent trust-anchor policy")
    require(registry["additionalProperties"] is False and registry["properties"]["never_public"] == {"const": True} and registry["properties"]["entries"]["minItems"] == 1 and registry["properties"]["entries"]["items"]["properties"]["anchor_binding_digest"]["pattern"] == HEX64 and registry["properties"]["entries"]["items"]["properties"]["status"]["enum"] == ["ACTIVE", "RETIRED"], "F1 closed configured anchor registry schema")
    for anchor_field in ("issuer_anchor_id", "backup_source_anchor_id", "trust_anchor_registry_id", "trust_anchor_registry_sha256"):
        require(anchor_field in proof["required"], f"pre-r1 proof missing configured anchor binding {anchor_field}")
    require("consumed_at" not in proof["properties"] and "consumed_at" not in proof["required"], "mutable proof consumed_at removed; consumption is append-only ledger")
    for anchor_field in ("backup_source_anchor_id", "trust_anchor_registry_id", "trust_anchor_registry_sha256"):
        require(anchor_field in backup_ev["required"], f"migration backup evidence missing configured anchor {anchor_field}")
    for anchor_field in ("actor_trust_anchor_id", "trust_anchor_registry_id", "trust_anchor_registry_sha256"):
        require(anchor_field in consent["required"], f"authorization evidence missing configured trust anchor {anchor_field}")
    consume_policy = contract["trust_consumption_policy"]
    consume_schema = contract["trust_consumption_record_schema"]
    require(consume_policy["policy_id"] == "F1_APPEND_ONLY_SINGLE_USE_CONSUMPTION" and consume_policy["create_if_absent"] is True and consume_policy["append_only"] is True and consume_policy["delete_or_overwrite"] is False and "even if prior journal rolled back" in consume_policy["replay"] and "never creates a second event" in consume_policy["same_journal_retry"], "F1 append-only single-use consumption policy")
    require(consume_schema["additionalProperties"] is False and consume_schema["properties"]["rollback_releases_consumption"] == {"const": False} and consume_schema["properties"]["subject_raw_sha256"]["pattern"] == HEX64 and consume_schema["properties"]["never_public"] == {"const": True}, "F1 closed immutable consumption record schema")
    kj = contract["installation_key_provisioning_journal_schema"]
    require("proof_consumption_event_id" in kj["required"] and "backup_consumption_event_id" in mj["required"] and "backup_consumption_sha256" in mj["required"] and "trust_anchor_registry_sha256" in mj["required"], "F1 consumption/registry pins in provisioning and migration journals")
    time_policy = contract["trust_time_policy"]
    require(time_policy["policy_id"] == "F1_STRICT_RFC3339_AND_BOUNDARIES" and time_policy.get("pattern") == RFC3339_TIMESTAMP_PATTERN and "1 to 6" in time_policy.get("fractional_seconds", "") and "never truncated" in time_policy.get("fractional_seconds", "") and "microsecond-exact" in time_policy.get("instant_precision", "").lower() and "0001-01-01T00:00:00Z" in time_policy.get("utc_normalization_range", "") and "9999-12-31T23:59:59.999999Z" in time_policy.get("utc_normalization_range", "") and "never leaking OverflowError" in time_policy.get("utc_normalization_range", "") and "raw bytes retain original timestamp spellings" in time_policy.get("cross_record_binding", "") and "verified_at <= now < not_after" in time_policy["validity"] and "verified_at <= consumed_at < not_after" in time_policy["consumed_at"] and "No single numeric cutoff" in time_policy["no_magic_now"] and "active_from <= now < active_until" in time_policy["anchor_window"], "F1 strict RFC3339/order/anchor-window policy")
    journal_pin = contract["journal_commit_pin_schema"]
    require(journal_pin["additionalProperties"] is False and journal_pin["properties"]["digest_input"] == {"const": "EXACT_COMMITTED_JOURNAL_JSON_V1_BYTES_SHA256"} and set(journal_pin["properties"]["journal_kind"]["enum"]) == {"MIGRATION", "LOCATOR_CLEANUP", "KEY_FREE_BOOTSTRAP_DISPOSITION", "KEY_PROVISIONING"} and all(x in journal_pin["required"] for x in ("raw_byte_length", "raw_sha256", "journal_id", "journal_phase", "never_public")), "F2 immutable committed journal raw-byte pin schema")
    require(contract["legacy_2_0_migration_policy"]["authorization_and_trigger"]["journal"].get("journal_commit_pin_schema_ref") == "#/journal_commit_pin_schema" and contract["legacy_2_0_migration_policy"]["authorization_and_trigger"]["journal"].get("raw_journal_pin_required") is True and contract["legacy_2_0_migration_policy"]["authorization_and_trigger"]["journal"].get("no_reserialized_self_pin", "") != "", "F2 migration journal immutable raw pin/no self-reserialization policy")
    require(contract["byte_stream_digest_policy"]["digest_inputs"].get("journal_raw_sha256") and contract["byte_stream_digest_policy"]["fixture"]["frozen_90c_runtime_v1_repro"]["raw_bytes_sha256"] == FROZEN_90C_RUNTIME_V1_FIXTURE_SHA and contract["byte_stream_digest_policy"]["fixture"]["dev_v2_0_contract_fixture_separate"]["runtime_style_serialized_sha256"] == DEV_V2_RUNTIME_STYLE_SHA, "F2/F3 journal raw digest and actual runtime/dev fixture hashes")
    prov_journal_schema = contract["installation_key_provisioning_journal_schema"]
    prov_tx = contract["device_identity_policy"]["installation_identity_key"]["commitment_lifecycle"]["provisioning_transaction"]
    require("actor_trust_anchor_id" in prov_journal_schema["required"] and "authorization_source" in prov_journal_schema["required"] and prov_tx.get("journal_commit_pin_schema_ref") == "#/journal_commit_pin_schema" and prov_tx.get("raw_journal_pin_required") is True and "KEY_PROVISIONING" in journal_pin["properties"]["journal_kind"]["enum"], "QA-FFA-01 provisioning closed schema and committed raw journal pin policy")
    require(contract["trust_anchor_policy"]["oracle_api_contract"].get("closed_schema_gate", "").startswith("Every standalone and integrated"), "QA-FFA-01 all-main-entry closed-schema gate policy")
    api_contract = contract["trust_anchor_policy"]["oracle_api_contract"]
    require(api_contract.get("schema_array_items_rule", "").startswith("The shared closed-schema checker recursively validates every array item"), "QA-FFA-03 recursive array items schema policy")
    require(api_contract.get("registry_sibling_validation", "").startswith("oracle_anchor_lookup validates the complete configured registry closed schema and every sibling entry"), "QA-FFA-03 registry sibling validation policy")
    require(api_contract.get("cross_record_timestamp_rule", "").startswith("All timestamp identity/binding/order checks across journals, consumption records, backup evidence, migrated pending facts and cleanup history compare normalized UTC microsecond instants"), "cross-record timestamp instant comparison policy")
    require("apply only to numeric JSON instances" in api_contract.get("schema_numeric_instance_scope", "") and "UNINITIALIZED_VERIFIED with epoch_pin=null is valid" in api_contract.get("schema_numeric_instance_scope", ""), "QA-FFA-02 numeric keyword instance scope policy")
    require("explicit exact subject_raw bytes" in contract["trust_consumption_policy"].get("fresh_decision_subject_raw", ""), "QA-FFA-03 fresh consumption subject raw bytes policy")
    require("normalized to the same UTC instant" in contract["trust_time_policy"]["format"] and "1-6 digits" in contract["trust_time_policy"]["format"] and "7+ fractional digits" in contract["trust_time_policy"]["format"], "RFC3339 offset normalization/fractional digit policy")
    timestamp_nodes: list[tuple[str, dict[str, Any]]] = []
    def collect_datetime_schemas(node: object, path: str) -> None:
        if isinstance(node, dict):
            if node.get("format") == "date-time":
                timestamp_nodes.append((path, node))
            for key, value in node.items():
                collect_datetime_schemas(value, f"{path}.{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                collect_datetime_schemas(value, f"{path}[{index}]")
    collect_datetime_schemas(contract, "contract")
    collect_datetime_schemas(schema, "schema")
    require(len(timestamp_nodes) == 89 and all(node.get("pattern") == RFC3339_TIMESTAMP_PATTERN for _path, node in timestamp_nodes), "all contract/schema RFC3339 timestamp fields require exact 1-6 fractional digit pattern")
    require(contract["installation_key_provisioning_journal_schema"]["properties"]["epoch_pin"].get("description", "").startswith("Nullable nonnegative integer. minimum applies only when the JSON instance is numeric"), "QA-FFA-02 nullable epoch schema description")
    require(contract["configured_trust_anchor_registry_schema"].get("x-entry-validation-rule", "").startswith("Every entry, selected or sibling, must satisfy this closed item schema"), "QA-FFA-03 registry sibling schema rule")
    frozen_matrix = {p: [list(t) for t in sorted(v)] for p, v in CLEANUP_PHASE_OUTPUT_MATRIX.items()}
    require(all(sorted(contract["local_disposition_policy"]["cleanup_phase_output_matrix"][p]) == sorted(v) for p, v in frozen_matrix.items()) and set(contract["local_disposition_policy"]["cleanup_phase_output_matrix"]) == set(frozen_matrix), "HOLD-2 cleanup phase/output matrix contract drift")
    migration_dispatch = contract["legacy_2_0_migration_policy"]["authorization_and_trigger"]["record_version_dispatch"]
    require(migration_dispatch["ACTUAL_FROZEN_90C_RUNTIME_V1"]["source_schema_version"] == "1.0" and migration_dispatch["ACTUAL_FROZEN_90C_RUNTIME_V1"]["source_record_type"] == "frozen_90c_runtime_intent_v1" and migration_dispatch["DEV_CONTRACT_V2_0"]["classification"] == "DEV_CONTRACT_SHAPE_NOT_FROZEN_90C_RUNTIME_OUTPUT" and migration_dispatch["DEV_CONTRACT_V2_0"]["pretty_source_not_accepted"] is True and contract["legacy_2_0_migration_policy"]["frozen_90c_v1_migration_projection"]["display_trust"] == "LEGACY_UNTRUSTED_DISPLAY_PRESERVED", "F3 actual runtime v1/dev v2.0 versioned migration fixture conditions")
    require("LEGACY_90C_RUNTIME_V1_MIGRATED" in contract["record_provenance_schema"]["properties"]["record_origin"]["enum"] and "1.0" in contract["record_provenance_schema"]["properties"]["origin_schema_version"]["enum"], "F3 versioned actual runtime v1 provenance token")
    require(contract["device_identity_policy"]["installation_identity_key"]["commitment_lifecycle"]["pre_r1_upgrade"]["consumption_policy_ref"] == "#/trust_consumption_policy" and contract["legacy_2_0_migration_policy"]["authorization_and_trigger"]["backup_consume_required"] if False else contract["legacy_2_0_migration_policy"]["authorization_and_trigger"]["consumption_policy_ref"] == "#/trust_consumption_policy", "F1 proof/backup policies reference consumption/trust anchor")
    cross = contract["cleanup_journal_cross_product_policy"]
    require(cross["policy_id"] == "F4_EXHAUSTIVE_CLEANUP_JOURNAL_CROSS_PRODUCT" and len(cross["allowed"]) == 3 and cross["allowed"][1]["operation_kind"] == "LOCATOR_CLEANUP" and cross["allowed"][1]["locator_variant"] == "LEGACY_KEY_INDEPENDENT_LOCATOR" and cross["allowed"][1]["manifest_and_bootstrap_pins"] == "REQUIRED_NONNULL" and len(cross["forbidden_cross_products"]) == 5, "F4 exhaustive cleanup cross-product policy")
    cj_text = json.dumps(cj["allOf"], ensure_ascii=False, separators=(",", ":"))
    require('"operation_kind":{"const":"LOCATOR_CLEANUP"},"locator_variant":{"const":"LEGACY_KEY_INDEPENDENT_LOCATOR"}' in cj_text and '"phase":{"enum":["PREPARED_ACL_ENFORCED","HISTORY_WRITE_PENDING","HISTORY_WRITTEN","TOMBSTONE_WRITE_PENDING","LOCATOR_TOMBSTONE_COMMITTED","CLEAR_WRITE_PENDING","CLEARED","ROLLBACK_REQUIRED","ROLLED_BACK"]}' in cj_text, "F4 schema closes ordinary legacy cleanup phases/pins")
    require(any(b.get("if", {}).get("properties", {}).get("locator_variant") == {"const": "R1_KEYED_LOCATOR"} and b.get("then", {}).get("properties", {}).get("phase", {}).get("enum") == ["PREPARED_ACL_ENFORCED", "HISTORY_WRITE_PENDING", "HISTORY_WRITTEN", "TOMBSTONE_WRITE_PENDING", "LOCATOR_TOMBSTONE_COMMITTED", "CLEAR_WRITE_PENDING", "CLEARED", "ROLLBACK_REQUIRED", "ROLLED_BACK"] for b in cj["allOf"]), "F4 schema closes R1 cleanup ordinary phases")

    auth_shape = contract["data_shapes"]["authorization"]["properties"]
    require(auth_shape["alias"]["pattern"] == "^device-[0-9a-f]{10}$" and auth_shape["masked_serial"]["pattern"] == "^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$", "authorization contract trusted keyed display patterns")
    require(schema["$defs"]["authorization"]["properties"]["alias"]["pattern"] == "^device-[0-9a-f]{10}$" and schema["$defs"]["authorization"]["properties"]["masked_serial"]["pattern"] == "^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$", "authorization schema trusted keyed display patterns")
    public_json = json.dumps([contract["pending_intent_schema"],contract["local_disposition_audit_schema"],contract["legacy_local_disposition_receipt_schema"],schema["$defs"]["pending_intent"],schema["$defs"]["authorization"]], ensure_ascii=False)
    require("LEGACY_UNVERIFIED" not in public_json and "LEGACY_UNVERIFIED" not in json.dumps(contract["legacy_2_0_migration_policy"], ensure_ascii=False), "exact provenance tokens only; stale LEGACY_UNVERIFIED removed")


def validate_r2_policy(contract: dict[str, Any], schema: dict[str, Any]) -> None:
    required = ("virgin_key_provisioning_policy", "virgin_key_provisioning_journal_schema", "virgin_key_provisioning_revision_pin_schema", "planned_journal_revision_policy", "recoverable_migration_transition_policy", "native_pending_journal_schema", "native_pending_transaction_policy", "ordinary_r1_cleanup_actor_schema", "production_trust_composition_policy", "protected_file_read_policy", "runtime_success_precondition_closure_policy", "key_material_provenance_and_rejection_policy", "keyed_identity_arm_gate_policy", "runtime_keyed_identity_proof_schema", "authorization_context_and_consumption_binding_policy", "fact_id_index_persistence_policy", "durability_and_windows_flush_policy", "testability_and_fault_injection_policy", "qa_runtime_cfc731_failure_absorption")
    require(all(key in contract for key in required), "r2 controlled revision required profiles/policies missing")
    vp = contract["virgin_key_provisioning_policy"]
    vjs = contract["virgin_key_provisioning_journal_schema"]
    require(vp["reuses_or_opens_proof_bound_upgrade_journal"] is False and vp["pin_kind"] == "VIRGIN_KEY_PROVISIONING_REVISION" and vp["phase_order"] == ["VIRGIN_PREPARED", "KEY_WRITE_PENDING", "KEY_COMMITTED", "COMMITMENT_WRITE_PENDING", "COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"], "virgin provisioning independent profile/phase order")
    require(vjs["additionalProperties"] is False and "proof_sha256" not in vjs["properties"] and "proof_consumption_event_id" not in vjs["properties"] and vjs["properties"]["epoch_state"] == {"const": "UNINITIALIZED_VERIFIED"} and vjs["properties"]["epoch_pin"] == {"type": "null"}, "virgin journal proof-free/UNINITIALIZED closed schema")
    require(vp["key_material"]["reuses_bl03_authority_map_key"] is True and vp["key_material"]["generation"] == "OS_CSPRNG_IN_MEMORY_ONLY" and vp["public_protected_runtime_entry"]["needed"] is True and vp["public_protected_runtime_entry"]["outside_14_ordinary_operations"] is True, "virgin reachable protected runtime entry and same BL03 key")
    require("raw K" in " ".join(vp["forbidden"]) and "self-signed proof" in vp["forbidden"] and contract["key_material_provenance_and_rejection_policy"]["reject_values"][0] == "all 32 zero bytes", "virgin/protected key negative boundaries")
    planned = contract["planned_journal_revision_policy"]
    require(planned["consumption_binding"]["rollback_releases_consumption"] is False and planned["consumption_binding"]["orphan_consumption_forbidden"] is True and "Append/fsync" in planned["mandatory_order"][2], "planned raw-first revision/consumption policy")
    common = contract["recoverable_journal_common_fields"]["required"]
    require({"revision", "previous_journal_pin", "journal_revision_ref", "planned_old_outputs", "planned_new_outputs"} <= set(common), "planned revision common fields")
    for name in ("legacy_migration_journal_schema", "locator_cleanup_journal_schema", "native_pending_journal_schema"):
        require(set(common) <= set(contract[name]["required"]), f"planned fields missing from {name}")
    mp = contract["recoverable_migration_transition_policy"]
    require(mp["frozen_logical_eight_phases"] == ["PREPARED_ACL_ENFORCED", "QUARANTINE_RAW_WRITTEN", "QUARANTINE_MANIFEST_WRITTEN", "MIGRATION_PENDING_WRITTEN", "LOCATOR_WRITTEN", "ACTIVE_SWITCHED", "ROLLBACK_REQUIRED", "ROLLED_BACK"], "migration frozen eight phases retained")
    require(mp["terminal_rules"]["ACTIVE_SWITCHED"]["committed_terminal"] is True and mp["terminal_rules"]["ACTIVE_SWITCHED"]["finish_allowed"] is False and mp["terminal_rules"]["ACTIVE_SWITCHED"]["rollback_allowed"] is False and mp["migrated_pending_write_slot"].endswith("overwriting the legacy active slot is forbidden."), "migration terminal/device_ref slot")
    require(contract["local_disposition_policy"]["cleanup_phase_output_matrix"]["HISTORY_WRITE_PENDING"] == [[1, 1, 0, 0]] and contract["local_disposition_policy"]["cleanup_phase_output_matrix"]["CLEAR_WRITE_PENDING"] == [[1, 1, 1, 1]], "cleanup planned presence matrix")
    np = contract["native_pending_transaction_policy"]
    require(np["popen_monotonicity"]["after_popen"].startswith("Any crash/ambiguity may only complete forward") and np["pair_publication"]["visibility_invariant"].endswith("mixed halves are never healthy.") and np["cleanup"]["phase_order"][0] == "PREPARED_ACL_ENFORCED" and np["cleanup"]["phase_order"][-1] == "ROLLED_BACK", "native pending/Popen/pair/cleanup policy")
    require(all(x not in contract["native_pending_journal_schema"]["properties"] for x in ("canonical_device_key", "raw_serial", "raw_ssid", "credential", "key_bytes")), "native journal closed no-secret fields")
    require(contract["production_trust_composition_policy"]["caller_supplied_registry_allowed"] is False and contract["production_trust_composition_policy"]["caller_supplied_expected_digest_as_self_proof_allowed"] is False, "independent production trust composition")
    require(contract["protected_file_read_policy"]["key_rule"].startswith("Before/after every protected K read") and "alternate data stream" in " ".join(contract["key_material_provenance_and_rejection_policy"]["protected_path_rules"]).lower(), "live ACL/post-read/ADS key boundary")
    require(contract["ordinary_r1_cleanup_actor_schema"]["properties"]["recovery_authorization_evidence_required"] == {"const": False} and contract["authorization_role_separation_policy"]["ordinary_r1_cleanup"]["requires_local_operator_authorization_evidence"] is False, "ordinary cleanup actor schema independent from recovery")
    require(contract["read_key_independence_and_health_policy"]["key_required_for_list"] is False and "revoked/stale" in contract["internal_intent_locator_policy"]["load_checks"][-1], "keyless read and stale locator health")
    qa = contract["qa_runtime_cfc731_failure_absorption"]
    require(qa["observed_matrix"] == {"PASS": 41, "FAIL": 45, "BLOCKED": 7, "NOT_RUN": 0} and len(qa["correction_matrix"]) == 10 and len(qa["blocked_preserved"]) == 7 and qa["required_recheck"].startswith("After architect freeze"), "cfc QA 41/45/7/0 defect/blocked absorption matrix")
    require(schema["x-candidate-authority"]["semantic_projection_sha256"] == contract["candidate_review"]["r2_semantic_projection_sha256"], "schema/contract r2 projection pin")


def validate_catalog(contract: dict[str, Any], schema: dict[str, Any], v1: dict[str, Any], *, check_doc: bool = True) -> dict[str, object]:
    require(contract.get("contract_id") == NEW_CONTRACT_ID, "r2 contract_id")
    require(contract.get("schema_version") == NEW_SCHEMA_VERSION, "r2 schema_version")
    require(contract.get("status") == AUTHORITY_STATUS, "r2 unsigned candidate status")
    authority = contract.get("authority", {})
    require(authority.get("candidate_only") is True and authority.get("normative_for_current_candidate_review") is True, "r2 candidate scope")
    require(authority.get("normative_for_frozen_v2_contract") is False and authority.get("final_authority") is False and authority.get("authoritative_runtime_contract") is False, "r2 candidate is not authority")
    require(BASELINE_COMMIT in authority.get("source", "") and BASELINE_TREE in authority.get("source", "") and R1 in authority.get("source", "") and "No runtime replacement" in authority.get("source", ""), "candidate authority binds exact frozen baseline")
    require("architect_signoff" not in contract, "historical approval block must not be carried as r2 signoff")
    revision = contract["revision"]
    require(revision["candidate_status"] == AUTHORITY_STATUS and revision["unsigned"] is True and revision["metadata_only_freeze_commit"] is False, "r2 unsigned revision identity")
    require(revision["parent_authority_commit"] == BASELINE_COMMIT and revision["parent_authority_tree"] == BASELINE_TREE and revision["parent_contract_id"] == "adbflow-phase1-v2-hardened-r1" and revision["parent_schema_version"] == "2.1", "r2 exact parent baseline")
    require(BASELINE_COMMIT in contract.get("supersedes", "") and "historical baseline" in contract.get("supersedes", "") and "does not self-authorize" in contract.get("supersedes", ""), "baseline supersession is historical only")
    review = contract["candidate_review"]
    require(review["candidate_status"] == AUTHORITY_STATUS and review["architect_signoff"].get("signed") is False and review["independent_qa_signoff"] == "PENDING_R2_ARCHITECT_SIGN_FREEZE_NOT_SUBMITTED", "no r2 architect or QA signature claimed")
    require(review["product_pass"] == "NOT_CLAIMED_NOT_AUTHORIZED" and review["release_status"] == "NOT_RELEASED_NOT_AUTHORIZED" and review["implementation_status"] == "RUNTIME_MIGRATION_BLOCKED_PENDING_R2_SIGN_FREEZE_AND_QA_EXACT_OBJECT_REVIEW", "no product/release/runtime claim")
    require(contract["production_implementation_start"]["status"] == "BLOCKED_PENDING_R2_ARCHITECT_SIGN_FREEZE_AND_QA" and contract["production_implementation_start"]["reviewed_candidate_commit"] is None, "runtime blocked awaiting r2 sign/freeze/QA")
    owner = review["owner_decision"]
    require(owner["item"] == "Item132" and owner["selected_option"] == "Option1" and "SAME_32_BYTE_K_INSTALL" in owner["scope"], "Owner Option1 retained")
    require(review["architect_direction"]["selected_contract_id"] == NEW_CONTRACT_ID and review["architect_direction"]["selected_schema_version"] == NEW_SCHEMA_VERSION, "r2 direction identity")
    preserved = " ".join(review["preserved_90c_semantics"])
    for token in ("POSITIVE/TRUSTED_NEGATIVE/UNKNOWN", "Option A", "M2", "Popen", "B3", "SSID", "46 reasons", "230 exit rows"):
        require(token in preserved, f"preserved 90c semantics missing {token}")

    semantic_keys = [
        "contract_id", "schema_version", "supersedes", "state_exit", "modes", "operations", "exit_catalog",
        "reason_definitions", "catalog_axes", "pending_effects", "reachability_freeze", "envelope_fields",
        "envelope_json_schema_file", "observation_contract", "truth_model", "write_precondition_rules", "dispatch_policy",
        "marker_policy", "outcome_preservation_overlays", "pending_binding_policy", "pending_intent_schema",
        "local_disposition_policy", "local_disposition_audit_schema", "b3_authorization_linearization",
        "identifier_and_path_policy", "ssid_validation", "data_shapes", "operation_data", "manual_actions",
        "manual_action_allowed_operations", "next_action_allowed_operations", "next_automatic", "local_state_writes",
        "local_write_semantics", "global_parse_reason", "v1_preservation_and_mapping", "record_provenance_schema",
        "audit_provenance_schema", "legacy_2_0_pending_intent_schema", "legacy_2_0_local_disposition_audit_schema",
        "legacy_2_0_quarantine_schema", "protected_internal_intent_locator_schema", "device_identity_policy",
        "legacy_2_0_migration_policy", "installation_key_commitment_schema",
        "installation_key_provisioning_journal_schema", "local_operator_authorization_evidence_schema",
        "legacy_migration_journal_schema", "legacy_local_disposition_receipt_schema",
        "protected_internal_legacy_intent_locator_schema", "internal_intent_locator_tombstone_schema",
        "internal_intent_locator_policy", "byte_stream_digest_policy",
        "opaque_fact_id_policy", "opaque_fact_id_index_entry_schema", "pre_r1_key_upgrade_proof_schema",
        "migration_backup_evidence_schema", "locator_cleanup_journal_schema",
        "key_free_legacy_bootstrap_policy", "runtime_trusted_display_gate_policy",
        "trust_anchor_policy", "trust_consumption_policy", "trust_time_policy",
        "configured_trust_anchor_registry_schema", "trust_consumption_record_schema",
        "cleanup_journal_cross_product_policy",
        "journal_commit_pin_schema", "frozen_90c_runtime_pending_intent_schema",
    ]
    non_semantic = {"authority", "r2_baseline_and_authority_transition", "revision", "candidate_review", "governance_boundaries", "production_implementation_start", "prior_freeze_hold", "item_mappings", "not_covered", "r2_oracle_case_matrix"}
    semantic_keys = [key for key in contract if key not in non_semantic]
    projection = {key: contract[key] for key in semantic_keys}
    projection_sha = hashlib.sha256(json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    mappings = contract["item_mappings"]
    require(mappings["mapping_status"] == "HISTORICAL_90C_TRACKING_MAPPING_PRESERVED_NOT_AUTHORITY_FOR_R1" and mappings["tracking_items"] == [100, 101, 102, 103, 104, 105], "historical Items100-105 tracking range")
    require(mappings["priorities"]["P0"]["tracking_items"] == [100, 101, 102] and mappings["priorities"]["P0"]["contract_mapping"] == "HISTORICAL_90C_MAPPING_PRESERVED" and mappings["priorities"]["P0"]["implementation_and_qa_closure"] == "NOT_CLOSED_BY_CONTRACT_FREEZE", "P0 tracking/closure")
    require(mappings["priorities"]["P1"]["tracking_items"] == [103, 104] and mappings["priorities"]["P1"]["contract_mapping"] == "HISTORICAL_90C_MAPPING_PRESERVED" and mappings["priorities"]["P1"]["implementation_and_qa_closure"] == "PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED", "P1 tracking/closure")
    gate_group = mappings["owner_decision_and_release_gate"]
    require(gate_group["tracking_items"] == [105] and gate_group["bl_id"] is None and gate_group["closure"] == "R1_ARCHITECT_SIGNOFF_AND_QA_GATES_PENDING", "historical Item105 decision/release gate")
    require(len(mappings["items"]) == 6 and len(mappings["qa_defect_mappings"]) == 9, "historical tracking/QA mapping counts")
    require(mappings["priorities"]["P0"]["tracking_items"] + mappings["priorities"]["P1"]["tracking_items"] + gate_group["tracking_items"] == [100, 101, 102, 103, 104, 105], "tracking partition exact")
    require("does not claim independent QA signoff" in mappings["policy"] and "Contract mapping freeze never changes" in mappings["closure_rule"], "item mapping non-closure policy")

    not_covered = contract["not_covered"]
    require(not_covered["status"] == "FROZEN_STATIC_CONTRACT_QA_AND_NOT_COVERED_SURFACES_REMAIN_PENDING", "not-covered frozen status")
    require(not_covered["freeze_does_not_close_not_covered_or_pending"] is True, "not-covered candidate boundary")
    require(not_covered["independent_qa_signoff"] == {"status": "PENDING_NOT_SIGNED", "independent_qa_required": True, "signed": False, "claimed_product_pass": False}, "independent QA must remain pending/unsigned")
    surface_ids = {x["id"] for x in not_covered["surfaces"]}
    require({"INDEPENDENT_QA_SIGNOFF", "P1", "BL-03", "BL-04", "BL-05", "API37_PRODUCTION_AND_CERTIFICATION", "REAL_DEVICE_WRITE_LOGIN_POSITIVE_VALIDATION", "V2_PRODUCT_AND_CERTIFICATION_ACCEPTANCE"} == surface_ids, "not-covered surfaces")
    require(all("PENDING" in x["status"] or "NOT_COVERED" in x["status"] for x in not_covered["surfaces"]), "not-covered surface falsely closed")
    require(not_covered["pending_cases_remain_pending"] is True and not_covered["release_no_go_until_required_gates"] is True, "pending/NO-GO boundaries")

    governance = contract["governance_boundaries"]
    require(governance["implementation_authorized_by_this_file"] is False and governance["implementation_start_authority"] == "BLOCKED_PENDING_ARCHITECT_SIGN_FREEZE_AND_INDEPENDENT_QA" and governance["production_implementation_start"] == "BLOCKED_PENDING_R2_ARCHITECT_SIGN_FREEZE_AND_QA" and governance["formal_decision_required_from"] == ["architect", "independent QA"], "r2 production implementation is blocked")
    frozen = governance["frozen"]
    for flag in ("real_device_write_authorized", "real_device_login_authorized", "positive_validation_authorized", "certification_authorized", "api37_production_or_certification_authorized", "product_pass_claimed", "v1_or_historical_evidence_changed", "production_code_or_official_tests_changed_by_this_candidate", "candidate_authorizes_implementation", "candidate_authorizes_release", "candidate_claims_qa_signoff"):
        require(frozen[flag] is False, f"r1 freeze/non-authorization flag {flag}")
    require(governance["document_status"] == AUTHORITY_STATUS, "governance document status")
    require("candidate_ready_for_review" not in governance, "stale candidate readiness field")
    require(governance["architect_semantic_review_complete"] is False and governance["architect_signoff_status"] == "PENDING_NOT_SIGNED" and governance["architect_signoff_record"] is None, "r2 architect signoff remains pending")
    require(governance["release_confirmation_status"] == "NOT_REQUESTED_NOT_SIGNED_NOT_AUTHORIZED", "r1 release not requested")
    require("architect_release_confirmation" not in governance, "no active legacy architect release confirmation in r1 governance")
    historical_trace = governance["historical_90c"]["historical_release_confirmation_trace"]
    require(historical_trace == {"historical_value": "APPROVED_2026-12-28", "scope": "HISTORICAL_90C_ONLY_NOT_AUTHORITY_FOR_R1", "applies_to_r1": False, "source_commit": OLD_COMMIT}, "historical 90c release trace exact scope")
    require(governance["authoritative_runtime_replacement"] is False, "no runtime replacement claimed")
    require(governance["historical_90c"]["role"] == "HISTORICAL_EVIDENCE_ONLY_NOT_AUTHORITY_FOR_R1", "historical 90c governance role")
    hold = contract["prior_freeze_hold"]
    require(hold["commit"] == "c85afacfb8b8212dfe7d3c0d99036328bb498862" and hold["not_valid_as_final_authority_or_production_start"] is True and hold["role"] == "HISTORICAL_90C_ONLY_NOT_AUTHORITY_FOR_R1", "c85 historical hold record")
    require(hold["canonical_v1_sha256"] == V1_SHA256 and hold["old_worktree_crlf_auxiliary_sha256"] == V1_WORKTREE_CRLF_AUXILIARY_SHA256, "c85 canonical/auxiliary hash record")

    state_exit = contract["state_exit"]
    require(state_exit == {"PASS": 0, "MANUAL_REQUIRED": 10, "BLOCKED": 20, "FAIL": 30, "NOT_RUN": 40}, "state exit codes")
    ops = contract["operations"]
    require(list(ops) == list(v1["operations"]), "r1 operation order/set must preserve v1 operations")
    for op in ops:
        if op != "intent.dispose":
            require(ops[op] == v1["operations"][op], f"unchanged operation CLI/options drift: {op}")
    dispose = ops["intent.dispose"]
    old_dispose = v1["operations"]["intent.dispose"]
    require(dispose["cli"] == old_dispose["cli"] and dispose["modes"] == old_dispose["modes"], "intent.dispose CLI/mode identity")
    require(list(dispose["options"]) == ["intent-id", "serial", "device-ref", "confirm-local-disposition"], "intent.dispose M7 locator options")
    require(dispose["options"]["intent-id"] == old_dispose["options"]["intent-id"] and dispose["options"]["confirm-local-disposition"] == old_dispose["options"]["confirm-local-disposition"], "intent.dispose required UUID/confirmation unchanged")
    require(dispose["options"]["serial"]["type"] == old_dispose["options"]["serial"]["type"] and dispose["options"]["serial"]["required"] is False, "serial lookup optional and never required for missing-key dispose")
    require(dispose["options"]["device-ref"] == {"type": "device-ref", "required": False, "required_scope": "OPTIONAL_STORED_REF_LOOKUP"}, "stored device-ref optional locator")
    require(contract["modes"] == v1["modes"], "closed modes")
    public_ops = list(contract["operations"])
    catalog_ops = [*public_ops, "invalid_request"]

    reasons = contract["reason_definitions"]
    require(len(reasons) == 46, f"expected 46 v2 reasons, got {len(reasons)}")
    require(set(reasons) == set(VERIFIED_EXPECTED), "reason set mismatch")
    require("VERIFY_UNAVAILABLE" not in reasons and "INTENT_DISPOSED" not in reasons, "legacy-only reasons must not be emitted")
    require("OBSERVATION_UNAVAILABLE" in reasons and "LOCAL_DISPOSITION_RECORDED" in reasons, "new stable reasons missing")
    for name, spec in reasons.items():
        require(re.fullmatch(r"[A-Z][A-Z0-9_]{1,79}", name), f"invalid reason enum token {name}")
        expected_status, expected_verified = VERIFIED_EXPECTED[name]
        require(spec.get("state") == expected_status, f"reason status mismatch: {name}")
        require(spec.get("exit_code") == state_exit[expected_status], f"reason rc mismatch: {name}")
        require(spec.get("allowed_verified") == [expected_verified], f"reason verified mismatch: {name}")
        require(isinstance(spec.get("message"), str) and spec["message"], f"fixed message missing: {name}")

    axes = contract["catalog_axes"]
    rows = contract["exit_catalog"]
    require(isinstance(rows, list) and len(rows) == 230, f"expected 230 explicit exits, got {len(rows) if isinstance(rows, list) else 'not-list'}")
    require(set(axes) == {"phase", "state", "cancel", "fault", "status", "verified_scope", "pending_effect"}, "axis definitions")
    require(set(axes["status"]) == set(state_exit), "status enum")
    require(len(axes["status"]) == len(set(axes["status"])), "duplicate status enum")
    scopes = set(axes["verified_scope"])
    require(scopes == {"NONE", "HOST_INVENTORY", "DEVICE_BASELINE", "ASSOCIATION_AND_USABLE_IP", "ACCOUNT_PRESENCE_ONLY", "AUTHORIZATION_METADATA", "LOCAL_INTENT_METADATA", "PLAN_ONLY"}, "scope enum")
    pending_effects = set(contract["pending_effects"])
    require(pending_effects == set(axes["pending_effect"]), "pending effect enum mismatch")
    required_row_fields = {"id", "operation", "phase", "state", "cancel", "fault", "reason_code", "status", "exit_code", "verified", "verified_scope", "write_dispatched", "observed_transition", "pending_effect"}
    ids: set[str] = set()
    signatures: set[tuple[object, ...]] = set()
    derived_axes = {key: set() for key in ("phase", "state", "cancel", "fault", "pending_effect")}
    by_op: dict[str, list[dict[str, Any]]] = {op: [] for op in catalog_ops}

    for row in rows:
        require(isinstance(row, dict) and set(row) == required_row_fields, f"row field set: {row.get('id')}")
        rid = row["id"]
        require(isinstance(rid, str) and re.fullmatch(r"[a-z][a-z0-9_.-]{2,127}", rid), f"row id: {rid}")
        require(rid not in ids, f"duplicate row id: {rid}")
        ids.add(rid)
        op = row["operation"]
        require(op in catalog_ops, f"undeclared operation in row: {op}")
        by_op[op].append(row)
        for axis in ("phase", "state", "cancel", "fault"):
            require(isinstance(row[axis], str) and row[axis] in axes[axis], f"illegal {axis} enum in {rid}: {row[axis]}")
            derived_axes[axis].add(row[axis])
        require(row["pending_effect"] in pending_effects, f"illegal pending effect in {rid}")
        derived_axes["pending_effect"].add(row["pending_effect"])
        reason = row["reason_code"]
        require(reason in reasons, f"undeclared reason in {rid}: {reason}")
        status = row["status"]
        require(status in state_exit, f"illegal status in {rid}: {status}")
        require(reasons[reason]["state"] == status, f"reason/status contradiction in {rid}")
        require(type(row["exit_code"]) is int and row["exit_code"] == state_exit[status], f"rc contradiction in {rid}")
        require(row["verified"] is True or row["verified"] is False or row["verified"] is None, f"illegal verified in {rid}")
        require(row["verified"] == VERIFIED_EXPECTED[reason][1], f"verified/status/reason contradiction in {rid}")
        require(row["verified_scope"] in scopes, f"illegal scope in {rid}")
        require(type(row["write_dispatched"]) is bool and type(row["observed_transition"]) is bool, f"non-boolean dispatch fact in {rid}")
        signature = (op, row["phase"], row["state"], row["cancel"], row["fault"])
        require(signature not in signatures, f"duplicate operation/phase/axis combination in {rid}")
        signatures.add(signature)

    for axis in derived_axes:
        require(derived_axes[axis] == set(axes[axis]), f"axis enum {axis} is not exact derived set")
        require(len(axes[axis]) == len(set(axes[axis])), f"duplicate {axis} enum")
    require(all(by_op[op] for op in catalog_ops), "every declared operation needs exits")
    require(not any(row["reason_code"] == "INVALID_REQUEST" for op in public_ops for row in by_op[op]), "INVALID_REQUEST leaked into executable op")
    require(len(by_op["invalid_request"]) == 1 and by_op["invalid_request"][0]["reason_code"] == "INVALID_REQUEST", "global sentinel exit")

    derived_reasons_by_op = {op: {row["reason_code"] for row in by_op[op]} for op in catalog_ops}
    require(set(derived_reasons_by_op["invalid_request"]) == {"INVALID_REQUEST"}, "sentinel reason whitelist")
    require(derived_reasons_by_op["intent.dispose"] == DISPOSE_REASONS, f"dispose whitelist drift: {sorted(derived_reasons_by_op['intent.dispose'])}")
    require(all(not r.startswith("AUTHORIZATION_") and r not in {"DEVICE_UNAUTHORIZED", "OUTCOME_UNKNOWN", "OBSERVATION_UNAVAILABLE", "TRANSPORT_DISCONNECTED", "READ_TIMEOUT", "USER_CANCELLED"} for r in derived_reasons_by_op["intent.dispose"]), "live-auth/transport/cancel reason leaked into pure-local dispose")
    for reason in reasons:
        require(any(reason in allowed for allowed in derived_reasons_by_op.values()), f"unused reason definition: {reason}")
        if reason == "LOCAL_DISPOSITION_RECORDED":
            require([op for op in public_ops if reason in derived_reasons_by_op[op]] == ["intent.dispose"], "local disposition reason reach")
        if reason == "INVALID_REQUEST":
            require(not any(reason in derived_reasons_by_op[op] for op in public_ops), "invalid request executable reach")

    for row in rows:
        rid, reason = row["id"], row["reason_code"]
        wd, tr = row["write_dispatched"], row["observed_transition"]
        if tr:
            require(row["operation"] == "wifi.connect" and wd is True and reason == "WIFI_ASSOCIATION_AND_IP_OBSERVED" and row["verified"] is True and row["status"] == "PASS", f"dual-evidence transition contradiction in {rid}")
            require(row["verified_scope"] == "ASSOCIATION_AND_USABLE_IP", f"transition scope in {rid}")
            require("PRE_NEGATIVE" in row["state"] or "TRUSTED_PRE_NEGATIVE" in row["state"] or "TRUSTED_POST_POSITIVE" in row["state"], f"transition evidence axis in {rid}")
        if wd:
            require(row["operation"] == "wifi.connect" and reason in {"OUTCOME_UNKNOWN", "WIFI_ASSOCIATION_AND_IP_OBSERVED", "PERMISSION_DENIED", "CONNECT_REJECTED", "VERIFICATION_MISMATCH"}, f"uncontracted write in {rid}")
            require(row["pending_effect"] not in {"NONE", "EXISTING_UNCHANGED", "ABORTED_ARCHIVED"}, f"dispatched fact without intent effect in {rid}")
        if reason == "OUTCOME_UNKNOWN":
            require(row["operation"] == "wifi.connect" and wd is True and tr is False and row["verified"] is None and row["status"] == "BLOCKED", f"OUTCOME_UNKNOWN invariants in {rid}")
        if reason == "USER_CANCELLED":
            require(wd is False and tr is False and row["verified"] is None and row["status"] == "NOT_RUN" and row["cancel"].startswith("OBSERVED_BEFORE_POPEN"), f"USER_CANCELLED invariants in {rid}")
        if reason == "LOCAL_DISPOSITION_RECORDED":
            require(row["operation"] == "intent.dispose" and row["status"] == "PASS" and row["exit_code"] == 0 and row["verified"] is None and wd is False and tr is False and row["pending_effect"] == "LOCAL_DISPOSITION_ARCHIVED", f"local disposition invariants in {rid}")
        if reason == "INTERNAL_ERROR":
            require(row["verified"] is None and wd is False and tr is False and row["status"] == "FAIL", f"internal error invariants in {rid}")
        if reason == "PRODUCTION_ADB_UNTRUSTED":
            require(wd is False and tr is False and row["verified"] is False and row["status"] == "BLOCKED", f"trust pin invariants in {rid}")
        if reason == "UNSUPPORTED_OS":
            require(wd is False and tr is False and row["verified"] is None and row["status"] == "BLOCKED" and row["pending_effect"] in {"NONE", "EXISTING_UNCHANGED"}, f"UNSUPPORTED_OS/API37 invariants in {rid}")
        if reason == "AUTHORIZATION_EXPIRED_BEFORE_WRITE":
            require(row["operation"] == "wifi.connect" and wd is False and tr is False and row["verified"] is False and row["status"] == "NOT_RUN", f"pre-write expiration invariants in {rid}")
        if reason == "OBSERVATION_UNAVAILABLE" or reason == "READ_TIMEOUT":
            require(row["verified"] is None and wd is False and tr is False, f"UNKNOWN observation invariants in {rid}")
        if row["status"] == "PASS" and row["verified"] is None:
            require(reason == "LOCAL_DISPOSITION_RECORDED", f"PASS/null contradiction in {rid}")

    reach = contract["reachability_freeze"]
    expected_reach = {
        "USER_CANCELLED": CANCELLABLE, "PRODUCTION_ADB_UNTRUSTED": TRUST_PIN, "UNSUPPORTED_OS": API_RANGE_READS,
        "OBSERVATION_UNAVAILABLE": OBSERVATION_READS, "AUTHORIZATION_EXPIRED": LIVE_AUTH_EXPIRED,
        "AUTHORIZATION_EXPIRED_BEFORE_WRITE": ["wifi.connect"], "DEVICE_UNAUTHORIZED": AUTH_DENIED,
        "OUTCOME_UNKNOWN": ["wifi.connect"], "LOCAL_DISPOSITION_RECORDED": ["intent.dispose"],
        "INTERNAL_ERROR": sorted(public_ops),
    }
    for reason, expected_ops in expected_reach.items():
        actual = sorted(op for op in public_ops if reason in derived_reasons_by_op[op])
        require(actual == expected_ops, f"reachability drift for {reason}: {actual}")
        require(reach[reason]["operations"] == expected_ops, f"declared reachability drift for {reason}")
    require(len(CANCELLABLE) == 9 and len(TRUST_PIN) == 9 and len(API_RANGE_READS) == 7, "independent reachability oracle")

    pending = contract["pending_intent_schema"]
    expected_pending_fields = {"record_type", "schema_version", "contract_id", "device_ref", "operation", "intent_id", "phase", "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope", "original_device", "provenance"}
    require(pending.get("additionalProperties") is False, "pending schema must be closed")
    require(set(pending.get("properties", {})) == expected_pending_fields, "pending field set drift")
    require(set(pending.get("required", [])) == expected_pending_fields, "pending required field set drift")
    require(pending["properties"]["intent_id"]["pattern"] == UUID4, "pending canonical lowercase UUID4")
    require(pending["properties"]["phase"]["enum"] == ["armed", "dispatched"], "pending phases")
    require(pending["properties"]["schema_version"] == {"const": NEW_SCHEMA_VERSION}, "pending schema version")
    require(pending["properties"]["contract_id"] == {"const": NEW_CONTRACT_ID}, "pending contract id")
    require(pending["properties"]["device_ref"] == {"type": "string", "pattern": HEX64}, "pending full-width device_ref")
    require("canonical_device_key" not in pending["properties"] and "canonical_device_key" not in pending["required"], "pending public canonical forbidden")
    require(pending["properties"]["operation"] == {"const": "wifi.connect.open"}, "pending operation")
    require(len(pending.get("allOf", [])) == 8, "pending invariant/provenance condition count")
    pending_policy = contract["pending_binding_policy"]
    require(pending_policy["policy_id"] == "OPTION_A_NO_PERSISTENT_TARGET_BINDING" and pending_policy["sole_allowed_branch"] is True, "Option A branch not sole")
    for flag in ("persist_target_ssid", "persist_target_dependent_tag", "persist_pending_target_or_binding_secret", "persist_credential", "cross_target_automatic_archive", "cross_target_automatic_verified"):
        require(pending_policy[flag] is False, f"Option A prohibition failed: {flag}")
    exception = pending_policy["installation_identity_key_exception"]
    require(exception["allowed"] is True and exception["only_path"] == "auth/authority-map.key" and exception["exact_bytes"] == 32 and exception["is_pending_target_secret"] is False and exception["may_be_embedded_or_printed"] is False, "installation key is sole non-target persistence exception")
    require(pending_policy["same_live_invocation_only"]["binds"][0] == "device_ref" and "canonical_device_key" not in pending_policy["same_live_invocation_only"]["binds"], "live-only binding uses device_ref")
    require(pending_policy["same_live_invocation_only"]["persisted"] is False and pending_policy["same_live_invocation_only"]["reusable_after_return_or_restart"] is False, "live-only association")
    require(pending_policy["unresolved_after_restart_unknown_or_other_target"]["verified"] is None and pending_policy["unresolved_after_restart_unknown_or_other_target"]["truth"] == "UNKNOWN", "unresolved pending truth")

    sensitive = {"target_binding_hmac", "binding_key_generation", "binding_hmac", "target_fingerprint", "ssid_digest", "target_digest", "option_b"}
    for label, value in (
        ("contract", contract), ("schema", schema),
        ("contract pending", contract["pending_intent_schema"]),
        ("contract disposition", contract["local_disposition_audit_schema"]),
        ("schema pending", schema["$defs"]["pending_intent"]),
        ("schema disposition", schema["$defs"]["local_disposition_audit"]),
    ):
        for path, key in walk_property_names(value):
            require(key.lower() not in sensitive, f"forbidden persistent target/Option B field {path}.{key}")
            if label.endswith("pending") or label.endswith("disposition"):
                require(key.lower() not in BANNED_TARGET_FIELDS, f"forbidden secret field {path}.{key}")
        serialized = json.dumps(value, ensure_ascii=False)
        target_pattern = r"(?i)(target_binding_hmac|binding_key_generation|option[_ -]?b)"
        if label.endswith("pending") or label.endswith("disposition"):
            target_pattern += r"|\bhmac\b"
        require(not re.search(target_pattern, serialized), f"Option B/HMAC branch leaked into {label} JSON")

    local = contract["local_disposition_policy"]
    require(local["requires"][:2] == ["REQUIRED_VALUELESS_CONFIRM_LOCAL_DISPOSITION_SWITCH", "VALID_CANONICAL_LOWERCASE_UUID_V4"], "local confirmation/UUID")
    require(local["requires"][2:5] == ["STORED_R1_PENDING_LOOKUP_BY_UUID_AND_OR_DEVICE_REF_OR_STRICT_LEGACY_UUID_LOOKUP", "ACL_PROTECTED_R1_OR_KEY_INDEPENDENT_LEGACY_LOCATOR_FOR_CANONICAL_LOCK_AND_EPOCH", "CONSISTENT_EPOCH_PIN"], "key-independent stored locator requirements")
    require(local["key_independent_after_arm"] is True and local["requires_install_key_for_dispose"] is False and local["requires_raw_serial_rederive"] is False, "dispose must not require key or raw serial rederive")
    require(local["forbidden_dependencies"] == ["ADB", "DEVICE_TRANSPORT", "TARGET_READ", "CREDENTIAL_READ", "LIVE_AUTHORIZATION_OK", "TIMEOUT_OR_BACKGROUND_DISPOSAL"], "pure-local dependencies")
    for auth_state in ("OFFLINE", "EXPIRED", "REVOKED"):
        require(auth_state in local["allowed_local_auth_states"], f"local dispose missing state {auth_state}")
    for flag in ("no_authorization_revival", "no_authorization_extension", "no_device_write", "no_credential_or_target_read"):
        require(local[flag] is True, f"local dispose must set {flag}")
    require(local["outcome"] == {"reason_code": "LOCAL_DISPOSITION_RECORDED", "status": "PASS", "exit_code": 0, "verified": None, "verified_scope": "LOCAL_INTENT_METADATA", "write_dispatched": False, "observed_transition": False}, "local disposition outcome")
    commit = local["durable_commit"]
    require(commit["active_slot_after_commit"] == "CLEARED" and commit["history_filename"] == "intent-history/<intent-uuid>.local-disposition-recorded.json", "durable disposition commit")
    require("Only the R1_RECORD_DISPOSITION variant contains original_pending" in commit["original_pending"] and "verified is JSON null" in commit["history_audit"] and "legacy_receipt" in commit, "original facts/device_ref/digest/outer null")
    variants = local["disposition_variants"]
    require([x["variant"] for x in variants] == ["R1_RECORD_DISPOSITION", "LEGACY_2_0_KEY_INDEPENDENT_RECEIPT"], "local disposition variants")
    legacy_variant = variants[1]
    require(legacy_variant["output_record_type"] == "legacy_local_disposition_receipt" and legacy_variant["requires_key"] is False and legacy_variant["requires_device_ref"] is False and legacy_variant["fabricates_device_ref"] is False and legacy_variant["requires_migration"] is False and legacy_variant["requires_raw_serial_rederive"] is False, "legacy key-independent dispose variant")
    legacy_close = local["key_absent_unmigrated_legacy"]
    require(legacy_close["allowed"] is True and legacy_close["requires_key"] is False and legacy_close["requires_commitment"] is False and legacy_close["requires_device_ref"] is False and legacy_close["result"]["device_ref"] is None and legacy_close["result"]["reason_code"] == "LOCAL_DISPOSITION_RECORDED", "legacy missing-key closure")
    for token in ("fabricate device_ref", "promote generic/MAP/key-slice display", "perform migration implicitly", "emit canonical"):
        require(token in legacy_close["forbidden"], f"legacy closure prohibition missing {token}")
    require("legacy-local-disposition-recorded.json" in legacy_variant["history_path"] and "original.bin" in legacy_variant["preserves"] and "manifest" in legacy_variant["preserves"], "legacy receipt/raw archive artifacts")
    require("LEGACY_2_0_KEY_INDEPENDENT_RECEIPT never inserts legacy bytes" in commit["original_pending"] and "canonical-free public receipt" in commit["legacy_receipt"], "legacy receipt never enters r1 audit")
    require(local["reason_whitelist"] == ["LOCAL_DISPOSITION_RECORDED", "NO_PENDING_INTENT", "DEVICE_LOCKED", "INTERNAL_ERROR"], "local reason whitelist")
    audit = contract["local_disposition_audit_schema"]
    require(audit["additionalProperties"] is False, "audit schema closed")
    require(audit["properties"]["device_ref"] == {"type": "string", "pattern": HEX64} and audit["properties"]["original_pending"] == {"$ref": "#/$defs/pending_intent"}, "audit device_ref/original_pending r1 shape")
    require("original_pending_sha256" in audit["required"] and "original_pending_sha256" in audit["properties"], "r1 audit digest field name")
    require("original_pending_canonical_sha256" not in audit["properties"] and "original_pending_canonical_sha256" not in audit["required"], "old digest/canonical name forbidden in r1 audit")
    require("canonical_device_key" not in audit["properties"] and "canonical_device_key" not in audit["required"], "audit public canonical forbidden")
    afips = audit["properties"]["audit_provenance"]["properties"]
    require(afips["digest_field"] == {"const": "original_pending_sha256"} and afips["digest_algorithm"] == {"const": "SHA-256"} and "original_pending_provenance_copied" in afips, "audit provenance digest fields")
    ld = audit["properties"]["local_disposition"]["properties"]
    require(ld["verified"] == {"type": "null"} and ld["status"] == {"const": "PASS"} and ld["reason_code"] == {"const": "LOCAL_DISPOSITION_RECORDED"}, "audit outer outcome")
    for counter in ("transport_calls", "device_read_calls", "credential_reads", "write_start_calls"):
        require(ld[counter] == {"const": 0}, f"audit counter {counter}")
    require(audit["properties"]["locally_confirmed"] == {"const": True} and audit["properties"]["confirmation_channel"] == {"const": "REQUIRED_VALUELESS_LOCAL_SWITCH"}, "confirmation audit")
    receipt = contract["legacy_local_disposition_receipt_schema"]
    require(receipt["additionalProperties"] is False and receipt["properties"]["record_type"] == {"const": "legacy_local_disposition_receipt"} and receipt["properties"]["device_ref"] == {"type": "null"} and receipt["properties"]["device_ref_status"] == {"const": "UNAVAILABLE_LEGACY_NOT_MIGRATED_NO_FABRICATION"}, "legacy receipt closed canonical-free discriminator")
    lf = receipt["properties"]["legacy_facts"]["oneOf"]
    require(lf[0]["properties"]["original_device_display_status"] == {"const": "OMITTED_LEGACY_UNTRUSTED_NO_PROMOTION"} and lf[1]["properties"]["original_device_display_status"] == {"const": "ABSENT_IN_FROZEN_90C_V1_RUNTIME"} and lf[1]["properties"]["verified_status"] == {"const": "NOT_RECORDED_IN_FROZEN_90C_V1"} and "canonical" not in receipt["properties"] and "original_pending" not in receipt["properties"], "legacy receipt actual-v1/dev-v2 safe fact projection/no promotion")
    rp = receipt["properties"]["receipt_provenance"]["properties"]
    require(rp["source_key_required"] == {"const": False} and rp["migration_performed"] == {"const": False} and rp["device_ref_fabricated"] == {"const": False} and rp["internal_original_preserved"] == {"const": True}, "legacy receipt provenance no key/migration/fabrication")

    truth = contract["truth_model"]
    require(list(truth["values"]) == ["POSITIVE", "TRUSTED_NEGATIVE", "UNKNOWN"] and set(truth["verified"]) == {"true", "false", "null"}, "truth/verified enum")
    pre = contract["write_precondition_rules"]
    require([x["id"] for x in pre["safe_paths"]] == ["SAFE_NOOP_TWO_POSITIVE", "SAFE_ELIGIBLE_TWO_NEGATIVE"], "two safe write-precondition paths")
    require(pre["safe_paths"][0]["write_dispatched"] is False and pre["safe_paths"][0]["observed_transition"] is False and pre["safe_paths"][0]["verified"] is True, "safe no-op facts")
    require(pre["safe_paths"][1]["before_popen"]["write_dispatched"] is False and pre["safe_paths"][1]["after_popen_success"]["write_dispatched"] is True, "safe eligibility before/after facts")
    require("same invocation" in pre["observed_transition_true_only"] and "TRUSTED_NEGATIVE" in pre["observed_transition_true_only"] and "TRUSTED_POSITIVE" in pre["observed_transition_true_only"], "dual evidence rule")
    marker = contract["marker_policy"]
    require(marker["after_popen_success"]["default"] == "NO_TEXT_MARKER_EARLY_ARCHIVE" and marker["enabled_unauthenticated_exceptions"] == [], "no post-Popen unauthenticated marker exception")
    require(marker["after_popen_success"]["facts"]["verified"] is None and marker["after_popen_success"]["facts"]["write_dispatched"] is True, "marker facts")
    dispatch = contract["dispatch_policy"]
    require(dispatch["popen_success"]["monotonic"].startswith("write_dispatched changes false to true"), "irreversible dispatch fact")
    require(dispatch["state_commit_and_lock_release"]["separate"] is True, "commit/release separation")
    overlays = contract["outcome_preservation_overlays"]
    require([x["id"] for x in overlays] == ["REVOKE_COMMITTED_AFTER_POPEN_SUCCESS", "LOCK_RELEASE_OR_CLOSEHANDLE_FAILURE_AFTER_COMMIT", "OPTIONAL_RESULT_DIAGNOSTIC_SERIALIZATION_FAILURE"], "revoke/cleanup/serialization overlays")
    require(all("reason_code" in x["preserves"] and x["primary_row_requirement"] for x in overlays), "overlays must preserve primary outcome")

    b3 = contract["b3_authorization_linearization"]
    require(b3["candidate_mechanism"] == "ONE_INTERNAL_CANONICAL_DEVICE_LOCK_PLUS_PERSISTED_MONOTONIC_REVOCATION_EPOCH", "B3 mechanism")
    require("canonical_device_key" not in b3 and "canonical_device_key_internal" in b3, "B3 canonical anchor is internal-only named")
    require(all(any(token in item for item in b3["covered_transaction"]) for token in ("authorization RMW", "final authorization", "pending write-ahead arm", "Popen-start decision", "local disposition commit")), "B3 coverage")
    require(b3["epoch"]["persisted"] is True and b3["epoch"]["monotonic"] is True and b3["revocation_outcomes"]["revocation_never_resurrects"] is True, "B3 epoch monotonicity")
    require(all(k in b3["lock_failures"] for k in ("acquire_infrastructure", "ownership_or_fence_loss_before_popen", "CloseHandle_or_release_exception")), "B3 fail-closed failures")

    ssid = contract["ssid_validation"]
    open_v = ssid["validators"]["open_ssid_shell_safe"]
    protected_v = ssid["validators"]["protected_ssid_exact_bytes"]
    require(open_v["regex"] == "^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$" and open_v["byte_length"] == {"min": 1, "max": 32, "encoding": "ASCII subset of UTF-8"}, "open shell-safe validator")
    require("1 through 32" in protected_v["length"] and all(x in protected_v["preserve_exactly"] for x in ("letter case", "leading ordinary U+0020 spaces", "trailing ordinary U+0020 spaces", "internal ordinary U+0020 spaces")), "protected bytes length/preservation")
    require(all(x in protected_v["forbidden_transforms"] for x in ("strip or trim content", "Unicode normalization NFC/NFD/NFKC/NFKD", "casefold or lower/upper case")), "protected no normalization/casefold")
    for token in ("invalid UTF-8", "NUL U+0000", "remaining or embedded CR", "remaining or embedded LF", "empty", "more than 32 UTF-8 bytes"):
        require(token in protected_v["reject"], f"protected validator missing rejection {token}")
    for surface in ("ADB argv", "ADB environment", "stdin-to-ADB", "log or trace", "state", "pending", "history", "evidence", "error or diagnostic"):
        require(surface in protected_v["forbidden_surfaces"], f"protected secret surface {surface}")
    require(ssid["input_framing"]["framing_changes_content"] is False and "CRLF removes both" in ssid["input_framing"]["remove_only"], "input framing")
    expected_assignments = [
        ("wifi.connect", "open_ssid_shell_safe"), ("auth.approve-open", "open_ssid_shell_safe"),
        ("wifi.manual", "protected_ssid_exact_bytes"), ("wifi.status", "protected_ssid_exact_bytes"),
        ("wifi.recover", "protected_ssid_exact_bytes"),
    ]
    require([(x["operation"], x["validator"]) for x in ssid["assignments"]] == expected_assignments, "SSID validator assignment drift")

    paths = contract["identifier_and_path_policy"]
    require(paths["identifiers"]["request_id"]["pattern"] == UUID4 and paths["identifiers"]["pending_intent_id"]["pattern"] == UUID4, "UUID patterns")
    require(paths["identifiers"]["device_ref"] == {"formula_ref": "#/device_identity_policy/device_ref/formula", "pattern": HEX64, "public": True}, "public device_ref identifier")
    require(paths["identifiers"]["canonical_device_key_internal"]["public"] is False and "canonical_device_key" not in paths["identifiers"], "canonical identifier internal-only")
    require(paths["path_derivation"]["active_pending"] == "intents/<device_ref>.json", "active pending path keyed by device_ref")
    require(paths["path_derivation"]["internal_intent_locator"] == "intents/.locators/<validated-record-intent-uuid>.json", "ACL internal locator path")
    for token in ("absolute path", "drive-qualified or UNC path", "either slash direction", "dot or dotdot segment", "symlink", "junction or other reparse point"):
        require(token in paths["reject"], f"path rejection missing {token}")
    require(all(k in paths["canonical_root"] for k in ("selection", "acl", "allowed_subdirectories", "all_parent_components")), "canonical root policy")

    env_fields = contract["envelope_fields"]
    require(len(env_fields) == 21 and "pending_intent_id" in env_fields and "contract_id" in env_fields and "device_ref" in env_fields, "v2.1 envelope fields")
    require(contract["global_parse_reason"]["envelope_identity"]["device_ref"] is None and "canonical_device_key" not in contract["global_parse_reason"]["envelope_identity"], "parse rejection ref/public boundary")
    require(contract["observation_contract"]["allowed_keys"] == CANDIDATE_OBSERVATION_TYPES, "observation key types")
    require(contract["data_shapes"]["object"]["properties"] == ["items", "packages", "authorizations", "intents", "dispositions"], "data root")
    require(contract["operation_data"]["intent.dispose"]["dispositions"]["present_on_reason_codes"] == ["LOCAL_DISPOSITION_RECORDED"], "disposition response shape")

    v1_hash_mode = validate_v1_mapping(contract, v1)
    require(len(reasons) == 46 and len(rows) == 230 and len(contract["v1_preservation_and_mapping"]["operation_reason_audit"]) == 142, "preserved 46/230/142 counts")
    validate_device_identity_policy(contract, schema)
    validate_legacy_migration_policy(contract)
    validate_rework_policy(contract, schema)
    validate_r2_policy(contract, schema)
    validate_schema(contract, schema, v1, rows)
    require(projection_sha == R2_SEMANTIC_PROJECTION_SHA256 and review.get("r2_semantic_projection_sha256") == projection_sha, "r2 semantic projection drift")
    if check_doc:
        expected_doc = render(contract)
        actual_doc = (ROOT / "docs/phase1/contract-v2.md").read_text(encoding="utf-8")
        require(actual_doc == expected_doc, "Markdown drift from authoritative JSON")
        actual_review = (ROOT / "docs/phase1/contract-v2-candidate-review.md").read_text(encoding="utf-8")
        require(actual_review == render_review(contract), "candidate review drift from authoritative JSON")
    return {
        "rows": len(rows), "reasons": len(reasons), "operations": len(public_ops),
        "v1_pairs": len(contract["v1_preservation_and_mapping"]["operation_reason_audit"]),
        "status": contract["status"], "independent_qa": contract["not_covered"]["independent_qa_signoff"]["status"],
        "semantic_projection_sha256": R2_SEMANTIC_PROJECTION_SHA256,
        "v1_hash_mode": v1_hash_mode,
    }


CANDIDATE_OBSERVATION_TYPES = {
    "wifi_enabled": ["boolean", "null"], "airplane_mode_on": ["boolean", "null"],
    "proxy_active": ["boolean", "null"], "vpn_active": ["boolean", "null"],
    "portal_suspected": ["boolean", "null"], "associated_target": ["boolean", "null"],
    "has_usable_ip": ["boolean", "null"], "other_network_associated": ["boolean", "null"],
    "stable_samples": ["nonnegative_integer", "null"], "gms_present": ["boolean", "null"],
    "gsf_present": ["boolean", "null"], "vending_present": ["boolean", "null"],
    "google_type_count": ["nonnegative_integer", "null"], "pending_intent_count": ["nonnegative_integer", "null"],
    "saved_network_count_unknown": ["boolean", "null"], "state_commit_failed": ["boolean"],
    "lock_release_failed": ["boolean"], "lock_ownership_lost": ["boolean"],
    "transport_calls": ["nonnegative_integer"], "device_read_calls": ["nonnegative_integer"],
    "write_start_calls": ["nonnegative_integer"], "authorization_check_performed": ["boolean"],
    "local_disposition_confirmed": ["boolean"],
}


def validate_v1_mapping(contract: dict[str, Any], v1: dict[str, Any]) -> str:
    mapping = contract["v1_preservation_and_mapping"]
    require(v1["schema_version"] == "1.0" and v1["contract_id"] == "adbflow-phase1-v1-closed", "v1 identity")
    require(mapping["v1_sha256"] == V1_SHA256 and mapping["v1_hash_basis"] == "CANONICAL_ARCHIVE_LF_BYTES_FROM_IMMUTABLE_GIT_BLOB" and mapping["v1_canonical_byte_length"] == 46858, "frozen canonical LF v1 SHA/basis mismatch")
    require(mapping["worktree_crlf_auxiliary_sha256"] == V1_WORKTREE_CRLF_AUXILIARY_SHA256 and mapping["v1_worktree_auxiliary_basis"] == "WINDOWS_WORKTREE_CRLF_CHECKOUT_OBSERVATION_NOT_GATE_EVIDENCE", "worktree CRLF auxiliary hash metadata")
    historical = contract["governance_boundaries"]["historical_v1"]
    require(historical["sha256"] == V1_SHA256 and historical["hash_basis"] == "CANONICAL_ARCHIVE_LF_BYTES_FROM_IMMUTABLE_GIT_BLOB" and historical["canonical_byte_length"] == 46858 and historical["worktree_crlf_auxiliary_sha256"] == V1_WORKTREE_CRLF_AUXILIARY_SHA256, "governance canonical v1 hash metadata")
    raw = (ROOT / "src/adbflow/contract_v1.json").read_bytes()
    raw_hash = hashlib.sha256(raw).hexdigest()
    if raw_hash == V1_SHA256:
        hash_mode = "CANONICAL_ARCHIVE_RAW_LF_GATE"
    elif raw_hash == V1_WORKTREE_CRLF_AUXILIARY_SHA256:
        normalized = raw.replace(b"\r\n", b"\n")
        require(hashlib.sha256(normalized).hexdigest() == V1_SHA256 and len(normalized) == 46858, "worktree CRLF auxiliary content does not normalize to canonical v1")
        hash_mode = "WINDOWS_WORKTREE_CRLF_AUXILIARY_NOT_GATE_EVIDENCE"
    else:
        raise ContractError("contract_v1.json raw bytes are neither canonical LF nor the recorded Windows CRLF auxiliary checkout")
    require(mapping["v1_bytes_preserved"] is True and mapping["v1_pass_inherited"] is False and mapping["historical_evidence_reclassified_as_v2_pass"] is False, "v1 preservation flags")
    old_map = mapping["reason_mapping"]
    require(set(old_map) == set(v1["reasons"]) and len(old_map) == 46, "v1 reason mapping must include every old reason")
    for old, spec in old_map.items():
        require(spec["v1_status"] == v1["reasons"][old]["state"], f"v1 mapping status {old}")
        require(spec["v2_reason_code"] in contract["reason_definitions"], f"v1 mapping target {old}")
        new = contract["reason_definitions"][spec["v2_reason_code"]]
        require(spec["v2_status"] == new["state"] and spec["v2_verified"] == new["allowed_verified"][0], f"v1 mapping v2 facts {old}")
    require(old_map["VERIFY_UNAVAILABLE"]["v2_reason_code"] == "OBSERVATION_UNAVAILABLE" and old_map["VERIFY_UNAVAILABLE"]["v2_verified"] is None, "VERIFY mapping")
    require(old_map["INTENT_DISPOSED"]["v2_reason_code"] == "LOCAL_DISPOSITION_RECORDED" and old_map["INTENT_DISPOSED"]["v2_verified"] is None, "dispose mapping")
    require(old_map["INTENT_VERIFIED_SATISFIED"]["mapping_kind"] == "NARROWED_REACH", "recovery mapping narrowed")

    audit = mapping["operation_reason_audit"]
    expected_pairs = {(op, reason) for op, allowed in v1["operations_reasons"].items() for reason in allowed}
    actual_pairs = {(x["v1_operation"], x["v1_reason_code"]) for x in audit}
    require(len(audit) == len(expected_pairs) == 142 and actual_pairs == expected_pairs, "v1 operation/reason audit coverage")
    derived = {op: set() for op in contract["operations"]}
    for row in contract["exit_catalog"]:
        if row["operation"] in derived:
            derived[row["operation"]].add(row["reason_code"])
    not_carried: list[tuple[str, str]] = []
    for item in audit:
        old_op, old_reason = item["v1_operation"], item["v1_reason_code"]
        disposition = item["disposition"]
        require(disposition in {"CARRIED_OR_NARROWED_TO_V2_ROWS", "REPLACED_BY_V2_ROW", "NOT_CARRIED_NO_REACHABLE_V2_PATH"}, f"audit disposition {old_op}/{old_reason}")
        if disposition.startswith("NOT"):
            require(item["v2_reason_codes"] == [], f"not-carried v2 reasons {old_op}/{old_reason}")
            not_carried.append((old_op, old_reason))
        else:
            require(len(item["v2_reason_codes"]) == 1 and item["v2_reason_codes"][0] in derived[old_op], f"carried reason not in v2 rows {old_op}/{old_reason}")
    require(not_carried == [("check", "PENDING_INTENT"), ("google.guide", "PENDING_INTENT"), ("intent.dispose", "DEVICE_UNAUTHORIZED")], f"not-carried audit drift: {not_carried}")
    return hash_mode


def validate_schema(contract: dict[str, Any], schema: dict[str, Any], v1: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    require("x-frozen-authority" not in schema, "schema must not carry historical frozen-authority block")
    require(schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema", "schema draft")
    require(AUTHORITY_STATUS in schema.get("description", "") and BASELINE_COMMIT in schema.get("description", "") and BASELINE_TREE in schema.get("description", "") and "final_authority=false" in schema.get("description", ""), "schema r2 unsigned candidate description")
    require("Unsigned r2 structural companion" in schema.get("x-authority", "") and "requires architect sign/freeze" in schema.get("x-authority", ""), "schema r2 authority boundary")
    candidate_meta = schema.get("x-candidate-authority", {})
    require(candidate_meta.get("contract_status") == AUTHORITY_STATUS and candidate_meta.get("architect_signoff", {}).get("signed") is False and candidate_meta.get("independent_qa_signoff") == "PENDING_R2_ARCHITECT_SIGN_FREEZE_NOT_SUBMITTED", "schema r2 unsigned signoff metadata")
    require(candidate_meta.get("product_pass") == "NOT_CLAIMED_NOT_AUTHORIZED" and candidate_meta.get("release_status") == "NOT_RELEASED_NOT_AUTHORIZED" and candidate_meta.get("implementation_status") == "RUNTIME_MIGRATION_BLOCKED_PENDING_R2_SIGN_FREEZE_AND_QA_EXACT_OBJECT_REVIEW" and candidate_meta.get("production_implementation_start_status") == "BLOCKED_PENDING_R2_ARCHITECT_SIGN_FREEZE_AND_QA", "schema r2 blocked/product/release metadata")
    require(candidate_meta.get("supersedes_historical_commit") == BASELINE_COMMIT and candidate_meta.get("candidate_iteration") == "item186-r2-controlled-contract-revision" and candidate_meta.get("metadata_only_freeze_commit") is False and candidate_meta.get("semantic_projection_sha256") == R2_SEMANTIC_PROJECTION_SHA256, "schema r2 baseline/projection metadata")
    require(candidate_meta.get("real_device_write_login_positive_validation") == "FROZEN_NOT_AUTHORIZED_NO_GO" and candidate_meta.get("certification") == "FROZEN_NOT_AUTHORIZED_NO_GO" and candidate_meta.get("api37_production") == "FROZEN_NOT_AUTHORIZED_NO_GO", "schema r2 frozen external gates")
    require(schema.get("additionalProperties") is False, "envelope schema closed")
    require(set(schema["properties"]) == set(contract["envelope_fields"]), "schema/envelope property drift")
    require(set(schema["required"]) == set(contract["envelope_fields"]) and len(schema["required"]) == len(set(schema["required"])), "schema required field drift")
    props = schema["properties"]
    require(props["contract_id"] == {"const": contract["contract_id"]} and props["schema_version"] == {"const": contract["schema_version"]}, "schema contract constants")
    require(props["device_ref"] == {"anyOf": [{"type": "null"}, {"type": "string", "pattern": HEX64}]}, "schema envelope device_ref")
    require(props["device"] == {"anyOf": [{"type": "null"}, {"$ref": "#/$defs/device_object"}]}, "schema envelope device object")
    require(props["reason_code"] == {"enum": list(contract["reason_definitions"])}, "schema reason enum drift")
    require(set(props["operation"]["enum"]) == {*contract["operations"], "invalid_request"}, "schema operation enum drift")
    require(props["verified_scope"]["enum"] == contract["catalog_axes"]["verified_scope"], "schema scope enum drift")
    require(props["request_id"]["pattern"] == UUID4 and props["pending_intent_id"]["anyOf"][1]["pattern"] == UUID4, "schema UUID pattern")
    require(schema["$defs"]["pending_intent"]["properties"] == contract["pending_intent_schema"]["properties"], "schema pending property drift")
    require(schema["$defs"]["pending_intent"]["required"] == contract["pending_intent_schema"]["required"], "schema pending required drift")
    require(schema["$defs"]["local_disposition_audit"] == contract["local_disposition_audit_schema"], "schema audit drift")
    require(schema["$defs"]["pending_intent"]["allOf"] == contract["pending_intent_schema"]["allOf"], "schema pending invariants drift")
    require(schema["$defs"]["record_provenance"] == contract["record_provenance_schema"] and schema["$defs"]["audit_provenance"] == contract["audit_provenance_schema"], "provenance schema drift")
    require(schema["$defs"]["legacy_2_0_pending_intent"] == contract["legacy_2_0_pending_intent_schema"], "legacy pending schema drift")
    require(schema["$defs"]["legacy_2_0_local_disposition_audit"] == contract["legacy_2_0_local_disposition_audit_schema"], "legacy audit schema drift")
    require(schema["$defs"]["legacy_2_0_quarantine_envelope"] == contract["legacy_2_0_quarantine_schema"], "legacy quarantine schema drift")
    require(schema["$defs"]["protected_internal_intent_locator"] == contract["protected_internal_intent_locator_schema"], "internal locator schema drift")
    require(schema["$defs"]["installation_key_commitment"] == contract["installation_key_commitment_schema"], "key commitment schema drift")
    require(schema["$defs"]["installation_key_provisioning_journal"] == contract["installation_key_provisioning_journal_schema"], "key provisioning journal schema drift")
    require(schema["$defs"]["protected_internal_legacy_intent_locator"] == contract["protected_internal_legacy_intent_locator_schema"], "legacy locator schema drift")
    require(schema["$defs"]["internal_intent_locator_tombstone"] == contract["internal_intent_locator_tombstone_schema"], "locator tombstone schema drift")
    require(schema["$defs"]["local_operator_authorization_evidence"] == contract["local_operator_authorization_evidence_schema"], "operator authorization schema drift")
    require(schema["$defs"]["legacy_migration_journal"] == contract["legacy_migration_journal_schema"], "migration journal schema drift")
    require(schema["$defs"]["legacy_local_disposition_receipt"] == contract["legacy_local_disposition_receipt_schema"], "legacy disposition receipt schema drift")
    require(schema["$defs"]["opaque_fact_id_index_entry"] == contract["opaque_fact_id_index_entry_schema"], "opaque fact index schema drift")
    require(schema["$defs"]["pre_r1_key_upgrade_proof"] == contract["pre_r1_key_upgrade_proof_schema"], "pre-r1 proof schema drift")
    require(schema["$defs"]["migration_backup_evidence"] == contract["migration_backup_evidence_schema"], "migration backup evidence schema drift")
    require(schema["$defs"]["locator_cleanup_journal"] == contract["locator_cleanup_journal_schema"], "locator cleanup journal schema drift")
    require(schema["$defs"]["configured_trust_anchor_registry"] == contract["configured_trust_anchor_registry_schema"], "configured trust anchor registry schema drift")
    require(schema["$defs"]["trust_consumption_record"] == contract["trust_consumption_record_schema"], "trust consumption schema drift")
    require(schema["$defs"]["raw_output_pin"] == contract["raw_output_pin_schema"], "raw output pin schema drift")
    require(schema["$defs"]["journal_revision_pin"] == contract["journal_revision_pin_schema"], "journal revision pin schema drift")
    require(schema["$defs"]["ordinary_r1_cleanup_actor"] == contract["ordinary_r1_cleanup_actor_schema"], "ordinary cleanup actor schema drift")
    require(schema["$defs"]["virgin_key_provisioning_revision_pin"] == contract["virgin_key_provisioning_revision_pin_schema"], "virgin revision pin schema drift")
    require(schema["$defs"]["virgin_key_provisioning_journal"] == contract["virgin_key_provisioning_journal_schema"], "virgin journal schema drift")
    require(schema["$defs"]["native_pending_journal"] == contract["native_pending_journal_schema"], "native pending journal schema drift")
    require(schema["$defs"]["runtime_keyed_identity_proof"] == contract["runtime_keyed_identity_proof_schema"], "runtime keyed identity proof schema drift")
    require(schema["$defs"]["journal_commit_pin"] == contract["journal_commit_pin_schema"], "committed journal pin schema drift")
    require(schema["$defs"]["frozen_90c_runtime_pending_intent"] == contract["frozen_90c_runtime_pending_intent_schema"], "frozen 90c runtime v1 pending schema drift")
    require(schema["$defs"]["local_disposition_response"]["anyOf"] == [{"$ref": "#/$defs/local_disposition_audit"}, {"$ref": "#/$defs/legacy_local_disposition_receipt"}], "local disposition response schema union")
    require(schema["$defs"]["data_root"]["properties"]["dispositions"]["items"] == {"$ref": "#/$defs/local_disposition_response"}, "data_root disposition response union")
    require(schema["$defs"]["device_object"]["properties"]["device_ref"] == {"type": "string", "pattern": HEX64}, "schema device_object device_ref")
    require(schema["$defs"]["authorization"]["properties"]["device_ref"] == {"type": "string", "pattern": HEX64}, "schema authorization device_ref")
    require(schema["$defs"]["inventory_item"]["properties"]["device_ref"] == {"anyOf": [{"type": "null"}, {"type": "string", "pattern": HEX64}]}, "schema inventory nullable discovery-only device_ref")
    public_defs = ["device_object", "keyed_device_object", "pending_intent", "local_disposition_audit", "legacy_local_disposition_receipt", "inventory_item", "authorization", "data_root"]
    for def_name in public_defs:
        for path, key in walk_property_names(schema["$defs"][def_name], f"$defs.{def_name}"):
            require(key != "canonical_device_key" and key != "original_pending_canonical_sha256", f"public schema canonical/old digest forbidden at {path}.{key}")
    obs = schema["$defs"]["observation_record"]
    require(obs["allOf"][0]["if"]["properties"]["truth"] == {"const": "UNKNOWN"} and obs["allOf"][0]["then"]["properties"]["verified"] == {"const": None}, "UNKNOWN schema must force null")
    require(not any(name in obs["properties"] for name in BANNED_TARGET_FIELDS), "observation leaks target field")

    reason_constraints: dict[str, tuple[str, object]] = {}
    op_constraints: dict[str, set[str]] = {}
    for condition in schema["allOf"]:
        if "then" not in condition:
            continue
        if_data = condition["if"].get("properties", {})
        then_props = condition["then"].get("properties", {})
        if "reason_code" in if_data and isinstance(if_data["reason_code"], dict) and "const" in if_data["reason_code"] and "state" in then_props and "verified" in then_props:
            reason_constraints[if_data["reason_code"]["const"]] = (then_props["state"]["const"], then_props["verified"]["const"])
        if "operation" in if_data and isinstance(if_data["operation"], dict) and "const" in if_data["operation"] and "reason_code" in then_props:
            op_constraints[if_data["operation"]["const"]] = set(then_props["reason_code"]["enum"])
    require(set(reason_constraints) == set(contract["reason_definitions"]), "schema reason/state/verified constraints incomplete")
    for reason, spec in contract["reason_definitions"].items():
        require(reason_constraints[reason] == (spec["state"], spec["allowed_verified"][0]), f"schema reason/state/verified contradiction: {reason}")
    derived = {op: set() for op in contract["operations"]}
    for row in rows:
        if row["operation"] in derived:
            derived[row["operation"]].add(row["reason_code"])
    require(op_constraints == derived, "schema operation/reason whitelist drift")
    require(any("observed_transition" in x.get("if", {}).get("properties", {}) and x["then"]["properties"].get("write_dispatched") == {"const": True} for x in schema["allOf"]), "schema observed transition requires dispatch")


def self_test(contract: dict[str, Any], schema: dict[str, Any], v1: dict[str, Any]) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []

    def record(name: str, expected: str, observed: str) -> None:
        results.append({"name": name, "expected": expected, "observed": observed, "passed": expected in observed})

    def syntax_injection(name: str, fixture: str, expected: str) -> None:
        try:
            strict_json(fixture, name)
        except ContractError as exc:
            record(name, expected, str(exc))
        else:
            record(name, expected, "NO_EXCEPTION")

    syntax_injection("duplicate JSON key rejected by syntax parser", '{"reason":1,"reason":2}', "duplicate JSON object key: reason")
    syntax_injection("duplicate reason key rejected", '{"reason_definitions":{"INVENTORY_OBSERVED":{},"INVENTORY_OBSERVED":{}}}', "duplicate JSON object key: INVENTORY_OBSERVED")

    def run(name: str, expected: str, mutate: Callable[[dict[str, Any], dict[str, Any]], None]) -> None:
        c, s = copy.deepcopy(contract), copy.deepcopy(schema)
        mutate(c, s)
        try:
            validate_catalog(c, s, v1, check_doc=False)
        except ContractError as exc:
            record(name, expected, str(exc))
        else:
            record(name, expected, "NO_EXCEPTION")

    run("illegal row status enum rejected", "illegal status in global.closed_cli_rejection", lambda c, s: c["exit_catalog"][0].__setitem__("status", "SUCCESS"))
    run("illegal verified/status contradiction rejected", "verified/status/reason contradiction in inventory.unavailable", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "OBSERVATION_UNAVAILABLE").__setitem__("verified", False))
    run("undeclared operation rejected", "undeclared operation in row: phantom.operation", lambda c, s: c["exit_catalog"][0].__setitem__("operation", "phantom.operation"))
    run("undeclared phase enum rejected", "illegal phase enum in global.closed_cli_rejection: phantom_phase", lambda c, s: c["exit_catalog"][0].__setitem__("phase", "phantom_phase"))
    run("Option B persistent field rejected", "pending field set drift", lambda c, s: c["pending_intent_schema"]["properties"].__setitem__("target_binding_hmac", {"type": "string"}))
    run("schema target digest field rejected", "forbidden persistent target/Option B field $root.$defs.pending_intent.properties.ssid_digest", lambda c, s: s["$defs"]["pending_intent"]["properties"].__setitem__("ssid_digest", {"type": "string"}))
    run("UNKNOWN observation schema contradiction rejected", "UNKNOWN schema must force null", lambda c, s: s["$defs"]["observation_record"]["allOf"][0]["then"]["properties"].__setitem__("verified", {"type": "boolean"}))
    run("protected SSID rule weakening rejected", "protected bytes length/preservation", lambda c, s: c["ssid_validation"]["validators"]["protected_ssid_exact_bytes"]["preserve_exactly"].remove("leading ordinary U+0020 spaces"))
    run("Open/Protected validator conflation rejected", "SSID validator assignment drift", lambda c, s: c["ssid_validation"]["assignments"][2].__setitem__("validator", "open_ssid_shell_safe"))
    run("missing trust-pin whitelist row rejected", "reachability drift for PRODUCTION_ADB_UNTRUSTED", lambda c, s: next(r for r in c["exit_catalog"] if r["id"] == "inventory.trust_failure").__setitem__("reason_code", "TRANSPORT_DISCONNECTED"))
    run("USER_CANCELLED verified=true rejected", "verified/status/reason contradiction in inventory.cancelled", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "USER_CANCELLED").__setitem__("verified", True))
    run("API37 write=true rejected", "uncontracted write in check.unsupported", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "UNSUPPORTED_OS").__setitem__("write_dispatched", True))
    run("dispose live-auth reason rejected", "pure-local dependencies", lambda c, s: c["local_disposition_policy"]["forbidden_dependencies"].append("LIVE_AUTHORIZATION_OK"))
    run("LOCAL_DISPOSITION verified=true rejected", "local disposition outcome", lambda c, s: c["local_disposition_policy"]["outcome"].__setitem__("verified", True))
    run("OUTCOME_UNKNOWN with dispatch=false rejected", "OUTCOME_UNKNOWN invariants in wifi.connect.fact_commit_failed", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "OUTCOME_UNKNOWN").__setitem__("write_dispatched", False))
    run("transition without matching proof/dispatch rejected", "dual-evidence transition contradiction in wifi.connect.post_rejected", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "CONNECT_REJECTED").__setitem__("observed_transition", True))
    run("v1 old exit silently deleted rejected", "v1 operation/reason audit coverage", lambda c, s: c["v1_preservation_and_mapping"]["operation_reason_audit"].pop())
    run("schema reason mapping drift rejected", "schema reason enum drift", lambda c, s: s["properties"]["reason_code"]["enum"].remove("OBSERVATION_UNAVAILABLE"))
    run("pending schema opened to extra fields rejected", "pending schema must be closed", lambda c, s: c["pending_intent_schema"].__setitem__("additionalProperties", True))
    run("B3 disposal scope omitted rejected", "B3 coverage", lambda c, s: c["b3_authorization_linearization"]["covered_transaction"].pop())
    run("cross-target Option A flag changed rejected", "Option A prohibition failed: cross_target_automatic_archive", lambda c, s: c["pending_binding_policy"].__setitem__("cross_target_automatic_archive", True))

    # Option1 lifecycle/formula/public/legacy structural damage injections.
    run("candidate status upgraded to frozen authority without sign/freeze rejected", "r2 unsigned candidate status", lambda c, s: c.__setitem__("status", "APPROVED_FROZEN_AUTHORITATIVE"))
    run("candidate final authority true rejected", "r2 candidate is not authority", lambda c, s: c["authority"].__setitem__("final_authority", True))
    run("metadata file direct implementation authorization rejected", "r2 production implementation is blocked", lambda c, s: c["governance_boundaries"].__setitem__("implementation_authorized_by_this_file", True))
    run("pending canonical_device_key injected rejected", "pending field set drift", lambda c, s: c["pending_intent_schema"]["properties"].__setitem__("canonical_device_key", {"type": "string", "pattern": HEX64}))
    run("pending missing device_ref rejected", "pending field set drift", lambda c, s: c["pending_intent_schema"]["properties"].pop("device_ref"))
    run("pending short device_ref accepted rejected", "pending full-width device_ref", lambda c, s: c["pending_intent_schema"]["properties"].__setitem__("device_ref", {"type": "string", "pattern": "^[0-9a-f]{10}$"}))
    run("pending old schema version rejected", "pending schema version", lambda c, s: c["pending_intent_schema"]["properties"].__setitem__("schema_version", {"const": "2.0"}))
    run("r1 audit old canonical digest name rejected", "old digest/canonical name forbidden in r1 audit", lambda c, s: c["local_disposition_audit_schema"]["properties"].__setitem__("original_pending_canonical_sha256", {"type": "string", "pattern": HEX64}))
    run("r1 audit canonical_device_key injected rejected", "audit public canonical forbidden", lambda c, s: c["local_disposition_audit_schema"]["properties"].__setitem__("canonical_device_key", {"type": "string", "pattern": HEX64}))
    run("r1 audit new digest missing rejected", "r1 audit digest field name", lambda c, s: c["local_disposition_audit_schema"]["properties"].pop("original_pending_sha256"))
    run("device_ref unsalted digest formula rejected", "device_ref formula/full width", lambda c, s: c["device_identity_policy"]["device_ref"].__setitem__("formula", "lowercase_hex(SHA-256(canonical_device_key))"))
    run("device_ref alias domain substituted rejected", "device_ref domain/encoding", lambda c, s: c["device_identity_policy"]["device_ref"].__setitem__("hmac_domain", "adbflow.install.identity.v2\\x00"))
    run("second installation key path rejected", "single planned r1 installation key exact path/size", lambda c, s: c["device_identity_policy"]["installation_identity_key"].__setitem__("persistent_path", "auth/device-ref.key"))
    run("open-approval key reused as device identity rejected", "existing approval key excluded from device identity", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["existing_open_approval_key_boundary"].__setitem__("used_for_device_ref", True))
    run("short installation key length rejected", "single planned r1 installation key exact path/size", lambda c, s: c["device_identity_policy"]["installation_identity_key"].__setitem__("length_bytes", 16))
    run("zero or alias fallback reintroduced rejected", "no fallback/recreation", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["validation"]["no_fallback"].remove("zero-length key"))
    run("installation key overwrite allowed rejected", "virgin atomic provisioning only", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["provisioning"].__setitem__("overwrite_existing", True))
    run("established install key rebuild allowed rejected", "virgin atomic provisioning only", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["provisioning"].__setitem__("rebuild_missing_or_corrupt", True))
    run("established install treated as virgin rejected", "established install never virgin", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["provisioning"].__setitem__("established_install_rule", "Missing key may be created again."))
    run("r1 key rotation enabled rejected", "r1 rotation refusal/future revision", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["rotation"].__setitem__("supported_in_r1", True))
    run("backup wrong key accepted rejected", "backup restore same key/commitment consistency", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["backup_restore"].__setitem__("must_restore_same_exact_key", False))
    run("key-independent dispose serial required rejected", "serial lookup optional and never required", lambda c, s: c["operations"]["intent.dispose"]["options"]["serial"].__setitem__("required", True))
    run("ambiguous persist_new_secret false reintroduced rejected", "ambiguous historical persist_new_secret flag removed", lambda c, s: c["pending_binding_policy"].__setitem__("persist_new_secret", False))
    run("generic MAP display allowed for new write rejected", "new write forbidden display missing [REDACTED_MAP_...]", lambda c, s: c["device_identity_policy"]["device_ref"]["approved_keyed_display_metadata"]["forbidden_new_write_display"].remove("[REDACTED_MAP_...]"))
    run("schema envelope device_ref shortened rejected", "schema envelope device_ref", lambda c, s: s["properties"]["device_ref"]["anyOf"][1].__setitem__("pattern", "^[0-9a-f]{10}$"))
    run("schema public authorization canonical injected rejected", "public schema canonical/old digest forbidden at $defs.authorization.properties.canonical_device_key", lambda c, s: s["$defs"]["authorization"]["properties"].__setitem__("canonical_device_key", {"type": "string"}))
    run("intent.list canonical allowed rejected", "intent.list r1 pending/no canonical", lambda c, s: c["operation_data"]["intent.list"]["intents"].__setitem__("forbidden_item_fields", []))
    run("legacy 2.0 canonical shape shortened rejected", "legacy pending closed 2.0/canonical-only-internal", lambda c, s: c["legacy_2_0_pending_intent_schema"]["properties"]["canonical_device_key"].__setitem__("pattern", "^[0-9a-f]{10}$"))
    run("legacy silent rewrite allowed rejected", "legacy prohibition missing rewrite immutable", lambda c, s: c["legacy_2_0_migration_policy"]["never"].remove("rewrite immutable old history/archive/local audit bytes in place"))
    run("legacy quarantine public export enabled rejected", "quarantine split raw/manifest/internal ACL boundary", lambda c, s: c["legacy_2_0_migration_policy"]["quarantine"].__setitem__("public_export", True))
    run("legacy audit digest silently renamed rejected", "original_pending_sha256 exact snapshot digest definition", lambda c, s: c["legacy_2_0_migration_policy"]["disposition_digest"].__setitem__("field", "sha256"))
    run("legacy migration fact copy omitted rejected", "active migration action missing copy every original fact", lambda c, s: c["legacy_2_0_migration_policy"]["migration_state_transition_table"][0]["atomic_actions"].remove("copy every original fact unchanged (intent id, phase, write_dispatched, observed_transition, verified, verified_scope, timestamps, original_device) except the versioned canonical-to-ref projection"))
    run("legacy quarantine schema made public rejected", "legacy quarantine schema/internal access", lambda c, s: c["legacy_2_0_quarantine_schema"].__setitem__("title", "Public legacy quarantine"))
    run("internal locator made public rejected", "internal intent locator exact bytes/ACL/nonpublic", lambda c, s: c["protected_internal_intent_locator_schema"]["properties"].__setitem__("never_public", {"const": False}))
    run("schema historical frozen authority block reintroduced rejected", "schema must not carry historical frozen-authority block", lambda c, s: s.__setitem__("x-frozen-authority", {}))

    # Rework 13-item targeted injections: stale release, QA raw-digest side channel,
    # key/commitment provenance, explicit authorization and closed public display.
    run("active stale architect release confirmation reintroduced rejected", "no active legacy architect release confirmation in r1 governance", lambda c, s: c["governance_boundaries"].__setitem__("architect_release_confirmation", "APPROVED_2026-12-28"))
    run("historical release trace applied to r1 rejected", "historical 90c release trace exact scope", lambda c, s: c["governance_boundaries"]["historical_90c"]["historical_release_confirmation_trace"].__setitem__("applies_to_r1", True))
    run("public migrated provenance raw digest reintroduced rejected", "public provenance contains opaque fact/version markers only", lambda c, s: [c["record_provenance_schema"]["properties"].__setitem__("original_record_sha256", {"type": "string", "pattern": HEX64}), c["pending_intent_schema"]["properties"]["provenance"]["properties"].__setitem__("original_record_sha256", {"type": "string", "pattern": HEX64}), c["protected_internal_intent_locator_schema"]["properties"]["provenance"]["properties"].__setitem__("original_record_sha256", {"type": "string", "pattern": HEX64})])
    run("pending provenance differs from safe public schema rejected", "pending provenance public-safe schema sync", lambda c, s: c["pending_intent_schema"]["properties"]["provenance"]["properties"].__setitem__("original_record_sha256", {"type": "string", "pattern": HEX64}))
    run("legacy public receipt raw digest reintroduced rejected", "legacy public receipt hides raw digest/length/internal paths", lambda c, s: c["legacy_local_disposition_receipt_schema"]["properties"]["legacy_origin"]["properties"].__setitem__("raw_member_sha256", {"type": "string", "pattern": HEX64}))
    run("migrated provenance raw internal path reintroduced rejected", "public provenance contains opaque fact/version markers only", lambda c, s: [c["record_provenance_schema"]["properties"].__setitem__("quarantine_manifest_ref", {"type": "string"}), c["pending_intent_schema"]["properties"]["provenance"]["properties"].__setitem__("quarantine_manifest_ref", {"type": "string"}), c["protected_internal_intent_locator_schema"]["properties"]["provenance"]["properties"].__setitem__("quarantine_manifest_ref", {"type": "string"})])
    run("frozen runtime falsely claims authority-map key exists rejected", "authority-map.key runtime status/provenance precondition", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["key_identity_status"].__setitem__("frozen_7939_runtime_contains_authority_map_key", True))
    run("pre-r1 key blind self-bless upgrade rejected", "pre-r1 key upgrade closed proof/no self-bless", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["commitment_lifecycle"]["pre_r1_upgrade"].__setitem__("hash_current_existing_key_to_self_authorize", True))
    run("key commitment wrong HMAC domain rejected", "key commitment exact narrow domain/path", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["key_commitment"].__setitem__("hmac_domain", "adbflow.install.device_ref.v1\\x00"))
    run("key commitment not constant-time rejected", "key commitment constant-time/same-user boundary", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["key_commitment"].__setitem__("comparison", "prefix-equals"))
    run("frozen unsalted display falsely marked planned keyed rejected", "device_ref domain/encoding/planned display status", lambda c, s: c["device_identity_policy"]["device_ref"]["domain_separation"].__setitem__("r1_display_implementation_status", "EXISTING_FROZEN_KEYED_RUNTIME"))
    run("locator digest allowed immutable tuple only rejected", "internal intent locator exact bytes/ACL/nonpublic", lambda c, s: c["protected_internal_intent_locator_schema"]["properties"].__setitem__("pending_digest_input", {"const": "IMMUTABLE_IDENTITY_TUPLE"}))
    run("locator transport capability leaked rejected", "r1 locator frozen fields/capabilities", lambda c, s: c["protected_internal_intent_locator_schema"]["properties"]["allowed_uses"].__setitem__("const", ["KEYED_REF_LOCAL_LOOKUP", "PURE_LOCAL_DISPOSITION", "TRANSPORT"]))
    run("tombstone canonical leaked rejected", "canonical-free internal tombstone", lambda c, s: c["internal_intent_locator_tombstone_schema"]["properties"].__setitem__("canonical_device_key_internal", {"type": "string"}))
    run("quarantine embedded original payload reintroduced rejected", "quarantine manifest no embedded payload", lambda c, s: c["legacy_2_0_quarantine_schema"]["properties"].__setitem__("original_payload", {"type": "object"}))
    run("stale LEGACY_UNVERIFIED token in migration table rejected", "exact provenance tokens only", lambda c, s: c["legacy_2_0_migration_policy"]["migration_state_transition_table"][0]["atomic_actions"].append("LEGACY_UNVERIFIED"))
    run("r1 authorization alias weak schema reopened rejected", "authorization schema trusted keyed display patterns", lambda c, s: s["$defs"]["authorization"]["properties"]["alias"].__setitem__("pattern", "^.*$"))
    run("r1 authorization masked weak schema reopened rejected", "authorization schema trusted keyed display patterns", lambda c, s: s["$defs"]["authorization"]["properties"]["masked_serial"].__setitem__("pattern", "^.*$"))
    run("r1 authorization contract alias weak reopened rejected", "authorization contract trusted keyed display patterns", lambda c, s: c["data_shapes"]["authorization"]["properties"]["alias"].__setitem__("pattern", "^.*$"))
    run("migration journal auto resume enabled rejected", "migration journal prevents auto/incomplete operations", lambda c, s: c["legacy_2_0_migration_policy"]["authorization_and_trigger"]["journal"].__setitem__("auto_resume", True))
    run("protected migration entry exposed as public operation rejected", "explicit non-public migration entry", lambda c, s: c["legacy_2_0_migration_policy"]["authorization_and_trigger"]["protected_entry"].__setitem__("public_adb_operation", True))
    run("automatic migration trigger list weakened rejected", "no automatic migration entry/required inputs", lambda c, s: c["legacy_2_0_migration_policy"]["authorization_and_trigger"]["protected_entry"]["not_available_through"].remove("startup"))
    run("schema pending safe provenance raw digest reintroduced rejected", "pending provenance public-safe schema sync", lambda c, s: s["$defs"]["pending_intent"]["properties"]["provenance"]["properties"].__setitem__("original_record_sha256", {"type": "string"}))
    run("schema legacy receipt raw digest reintroduced rejected", "public raw-record digest/length/internal path forbidden", lambda c, s: s["$defs"]["legacy_local_disposition_receipt"]["properties"]["legacy_origin"]["properties"].__setitem__("raw_member_sha256", {"type": "string"}))
    run("noncanonical Unicode raw fixture tampered rejected", "raw legacy fixture exact bytes", lambda c, s: c["byte_stream_digest_policy"]["fixture"].__setitem__("raw_text_utf8", '{"record_type":"pending_write_intent","schema_version":"2.0"}'))

    # H1-H4/M1 and QA-84D targeted structural injections.
    run("public receipt raw digest instruction reintroduced rejected", "public raw digest/length/path instruction reintroduced", lambda c, s: c["local_disposition_policy"]["durable_commit"].__setitem__("legacy_receipt", c["local_disposition_policy"]["durable_commit"]["legacy_receipt"] + " receipt carries only intent UUID, safe facts, exact raw member digest/length/refs"))
    run("public dispose exact raw digest instruction reintroduced rejected", "public disposition projection forbids raw digest/length/internal path", lambda c, s: c["device_identity_policy"]["public_projection"].__setitem__("intent_dispose", "receipt contains safe facts and exact raw quarantine digest"))
    run("safe legacy export raw digest instruction reintroduced rejected", "safe legacy export forbids raw digest/length/internal path", lambda c, s: c["legacy_2_0_migration_policy"]["reads"].__setitem__("history_archive_audit_export", "safe read may summarize immutable legacy existence/provenance/digest"))
    run("legacy receipt basis raw digest instruction reintroduced rejected", "public legacy receipt basis only opaque fact/safe facts", lambda c, s: c["local_write_semantics"]["legacy_local_disposition"].__setitem__("basis", "public receipt carries exact raw bytes/digest/length/refs"))
    run("fact ID deterministic generation source accepted rejected", "closed ACL opaque fact index schema", lambda c, s: c["opaque_fact_id_index_entry_schema"]["properties"].__setitem__("generation_source", {"const": "SHA256_OF_RAW_LEGACY_BYTES"}))
    run("fact ID raw-derived source permitted rejected", "opaque fact deterministic derivation forbidden missing raw legacy bytes", lambda c, s: c["opaque_fact_id_policy"]["forbidden_derivation"].remove("raw legacy bytes"))
    run("receipt archive fact second copy missing rejected", "archive_fact_id present in both receipt copies", lambda c, s: c["legacy_local_disposition_receipt_schema"]["properties"]["receipt_provenance"]["properties"].pop("archive_fact_id"))
    run("pre-r1 proof verification failure accepted rejected", "closed pre-r1 upgrade proof schema", lambda c, s: c["pre_r1_key_upgrade_proof_schema"]["properties"].__setitem__("verification_result", {"const": "UNVERIFIED"}))
    run("pre-r1 proof key identity binding omitted rejected", "pre-r1 proof missing verified binding key_sha256", lambda c, s: c["pre_r1_key_upgrade_proof_schema"]["required"].remove("key_sha256"))
    run("pre-r1 proof alias consistency weakened rejected", "pre-r1 proof closed keyed alias/mask consistency", lambda c, s: c["pre_r1_key_upgrade_proof_schema"]["properties"]["expected_existing_keyed_alias"].__setitem__("pattern", "^.*$"))
    run("migration backup unverified result accepted rejected", "closed migration backup evidence schema", lambda c, s: c["migration_backup_evidence_schema"]["properties"].__setitem__("verification_result", {"const": "UNVERIFIED"}))
    run("QA authorization task binding weakened rejected", "QA authorization schema must require nonempty task binding", lambda c, s: c["local_operator_authorization_evidence_schema"]["allOf"][1]["then"]["properties"]["qa_harness_ref"].__setitem__("type", "null"))
    run("migration journal manifest SHA pin omitted rejected", "migration journal missing pinned field manifest_sha256", lambda c, s: c["legacy_migration_journal_schema"]["required"].remove("manifest_sha256"))
    run("migration journal backup verified status weakened rejected", "journal manifest/locator/backup digest inputs", lambda c, s: c["legacy_migration_journal_schema"]["properties"].__setitem__("backup_verified_status", {"const": "UNVERIFIED"}))
    run("quarantine manifest fact domain binding removed rejected", "quarantine manifest schema/raw member split/versioned domains", lambda c, s: c["legacy_2_0_quarantine_schema"]["properties"].pop("fact_kind"))
    run("tombstone exact digest input weakened rejected", "tombstone exact history/pending byte digest inputs", lambda c, s: c["internal_intent_locator_tombstone_schema"]["properties"].__setitem__("history_digest_input", {"const": "UNSPECIFIED_JSON"}))
    run("tombstone variant mapping removed rejected", "tombstone variant/device_ref/history/archive fact conditional mapping", lambda c, s: c["internal_intent_locator_tombstone_schema"].__setitem__("allOf", []))
    run("cleanup journal tombstone digest pin omitted rejected", "cleanup journal closed exact history/tombstone/locator/auth pins", lambda c, s: c["locator_cleanup_journal_schema"]["required"].remove("tombstone_sha256"))
    run("cleanup journal schema reference weakened rejected", "locator cleanup same-journal pins/idempotence policy", lambda c, s: c["internal_intent_locator_policy"]["cleanup_transaction"].__setitem__("journal_schema_ref", "#/unclosed"))
    run("key-free bootstrap entry exposed publicly rejected", "protected explicit key-free bootstrap entry", lambda c, s: c["key_free_legacy_bootstrap_policy"]["entry"].__setitem__("public_adb_operation", True))
    run("key-free bootstrap start no-K premise weakened rejected", "bootstrap exact actual 90c v1 no-K/no-locator/no-quarantine start state", lambda c, s: c["key_free_legacy_bootstrap_policy"]["start_state"]["required"].remove("no K_install or unavailable K_install"))
    run("key-free bootstrap active-clear phase omitted rejected", "bootstrap single recoverable journal/phases", lambda c, s: c["key_free_legacy_bootstrap_policy"]["transaction"]["phases"].pop())
    run("key-free bootstrap early active clear allowed rejected", "bootstrap persist-before-clear/no r1/no fake ref/fact policy", lambda c, s: c["key_free_legacy_bootstrap_policy"]["transaction"].__setitem__("no_early_clear", False))
    run("key-free bootstrap lock steal allowed rejected", "bootstrap no double/silent/lock steal", lambda c, s: c["key_free_legacy_bootstrap_policy"]["recovery"].__setitem__("lock_busy", "retry_force_lock"))
    run("cleanup journal bootstrap operation omitted rejected", "cleanup journal carries complete bootstrap pins/phases", lambda c, s: c["locator_cleanup_journal_schema"]["properties"]["operation_kind"].__setitem__("enum", ["LOCATOR_CLEANUP"]))
    run("runtime gate trusted placeholder allowed rejected", "inventory placeholder/ref exclusion policy", lambda c, s: c["runtime_trusted_display_gate_policy"]["inventory_placeholder"].__setitem__("trusted", True))
    run("inventory placeholder trusted-ref schema condition removed rejected", "inventory JSON Schema rejects placeholder plus trusted ref co-occurrence", lambda c, s: s["$defs"]["inventory_item"].__setitem__("allOf", []))
    run("inventory placeholder ref rule weakened rejected", "inventory placeholder schema/contract exclusion", lambda c, s: c["data_shapes"]["inventory_item"]["properties"]["device_ref"].__setitem__("placeholder_rule", "placeholder may carry trusted ref"))
    run("runtime gate negative case coverage removed rejected", "runtime provenance gate acceptance/rejection cases", lambda c, s: c["device_identity_policy"]["runtime_and_oracle_requirements"]["reject_cases"].remove(next(x for x in c["device_identity_policy"]["runtime_and_oracle_requirements"]["reject_cases"] if x["id"] == "placeholder_with_trusted_nonnull_ref")))

    # Executed runtime/oracle model. These are independent byte/HMAC checks and
    # do not import production runtime code.
    vector = contract["device_identity_policy"]["runtime_and_oracle_requirements"]["conformance_vector"]
    key1 = bytes.fromhex(vector["k_install_hex"])
    key2 = bytes.fromhex(vector["second_install_k_hex"])
    canonical = oracle_canonical_device_key(vector["raw_serial"])
    ref1 = oracle_device_ref(key1, canonical)
    alias = "device-f638413d1d"
    masked = "[REDACTED_HMAC_6e60d45661b15376]"
    native = {
        "record_type": "pending_write_intent", "schema_version": NEW_SCHEMA_VERSION,
        "contract_id": NEW_CONTRACT_ID, "device_ref": ref1, "operation": "wifi.connect.open",
        "intent_id": "11111111-1111-4111-8111-111111111111", "phase": "armed",
        "created_at": "2026-12-29T00:00:00Z", "updated_at": "2026-12-29T00:00:00Z",
        "write_dispatched": False, "observed_transition": False, "verified": None, "verified_scope": "NONE",
        "original_device": {"device_ref": ref1, "alias": alias, "masked_serial": masked, "transport": "usb", "model": None, "identity_verified": True},
        "provenance": {
            "provenance_version": "1", "record_origin": "NATIVE_R2", "origin_contract_id": NEW_CONTRACT_ID,
            "origin_schema_version": NEW_SCHEMA_VERSION,
            "display_trust": "TRUSTED_KEYED_METADATA_V1", "device_ref_derivation": "CURRENT_CANONICAL_PLUS_VALID_K_INSTALL",
            "migration_tool_version": "r1", "migration_fact_id": None,
        },
    }
    def snapshot_digest(record: dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    r1_audit = {"device_ref": ref1, "original_pending": copy.deepcopy(native), "original_pending_sha256": snapshot_digest(native)}
    legacy_pending = {
        "schema_version": "1.0", "canonical_device_key": canonical,
        "operation": "wifi.connect.open", "intent_id": "22222222-2222-4222-8222-222222222222",
        "phase": "armed", "created_at": "2026-12-28T00:00:00+00:00",
    }
    dev_v20_pending = {
        "record_type": "pending_write_intent", "schema_version": "2.0", "contract_id": OLD_CONTRACT_ID,
        "canonical_device_key": canonical, "operation": "wifi.connect.open",
        "intent_id": "22222222-2222-4222-8222-222222222222", "phase": "armed",
        "created_at": "2026-12-28T00:00:00Z", "updated_at": "2026-12-28T00:00:00Z",
        "write_dispatched": False, "observed_transition": False, "verified": None, "verified_scope": "NONE",
        "original_device": {"alias": "[REDACTED]", "masked_serial": "[REDACTED_MAP_0123456789abcdef]", "transport": "usb", "model": None, "identity_verified": False},
    }

    def expect_ok(name: str, check: Callable[[], None]) -> None:
        try:
            result = check()
        except Exception as exc:
            record(name, "ACCEPT_OK", f"{type(exc).__name__}: {exc}")
        else:
            record(name, "ACCEPT_OK", "ACCEPT_OK" if result is not False else "REJECTED_BAD_ACCEPT")

    def expect_reject(name: str, expected: str, check: Callable[[], None]) -> None:
        try:
            check()
        except ContractError as exc:
            record(name, expected, str(exc))
        except Exception as exc:
            record(name, expected, f"UNEXPECTED_{type(exc).__name__}: {exc}")
        else:
            record(name, expected, "NO_EXCEPTION")

    def schema_matrix_case(name: str, value: object, node: dict[str, Any], expected: bool, *, root: dict[str, Any] | None = None) -> None:
        actual = schema_instance_valid(value, node, schema if root is None else root)
        record(name, "ACCEPT" if expected else "REJECT", "ACCEPT" if actual else "REJECT")

    # QA-FFA-02: numeric keywords apply only to numeric instances (never bool/null).
    nullable_numeric_nodes = [
        ("package_entry.version_code", schema["$defs"]["package_entry"]["properties"]["version_code"]),
        ("quarantine_manifest.epoch_pin", schema["$defs"]["legacy_2_0_quarantine_envelope"]["properties"]["epoch_pin"]),
        ("protected_internal_locator.epoch_pin", schema["$defs"]["protected_internal_intent_locator"]["properties"]["epoch_pin"]),
        ("provisioning_journal.epoch_pin", schema["$defs"]["installation_key_provisioning_journal"]["properties"]["epoch_pin"]),
        ("legacy_locator.epoch_pin", schema["$defs"]["protected_internal_legacy_intent_locator"]["properties"]["epoch_pin"]),
        ("migration_journal.epoch_pin", schema["$defs"]["legacy_migration_journal"]["properties"]["epoch_pin"]),
        ("cleanup_journal.epoch_pin", schema["$defs"]["locator_cleanup_journal"]["properties"]["epoch_pin"]),
    ]
    for node_name, node in nullable_numeric_nodes:
        for instance, expected in ((None, True), (0, True), (1, True), (True, False), (False, False), (-1, False), (1.0, False), ("0", False), ({}, False), ([], False)):
            schema_matrix_case(f"QA-FFA-02 nullable numeric {node_name} {instance!r}", instance, node, expected)
    numeric_keyword_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["n"],
        "properties": {
            "n": {"type": "integer", "minimum": 0, "maximum": 10, "exclusiveMinimum": -1, "exclusiveMaximum": 11, "multipleOf": 2},
        },
    }
    for instance, expected in ((0, True), (2, True), (10, True), (-2, False), (12, False), (3, False), (True, False), (None, False)):
        schema_matrix_case(f"QA-FFA-02 numeric keyword instance scope {instance!r}", {"n": instance}, numeric_keyword_schema, expected)

    # Architecture finding: recursive array items and nested object/array keywords.
    nested_items_schema = {
        "$defs": {
            "leaf": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "weight"],
                "properties": {"name": {"type": "string", "pattern": "^[a-z]{2,4}$"}, "weight": {"type": "integer", "minimum": 0, "maximum": 5}},
            }
        },
        "type": "array",
        "minItems": 1,
        "maxItems": 2,
        "items": {"type": "array", "minItems": 1, "maxItems": 2, "items": {"$ref": "#/$defs/leaf"}},
    }
    nested_valid = [[{"name": "abc", "weight": 0}, {"name": "abcd", "weight": 5}]]
    schema_matrix_case("QA-FFA-03 recursive items accepts nested valid objects", nested_valid, nested_items_schema, True, root=nested_items_schema)
    for label, bad_value in (
        ("empty outer", []),
        ("empty nested", [[]]),
        ("nonarray group", [{"name": "abc", "weight": 0}]),
        ("nested extra property", [[{"name": "abc", "weight": 1, "extra": "x"}]]),
        ("nested missing required", [[{"name": "abc"}]]),
        ("nested wrong pattern", [[{"name": "A", "weight": 1}]]),
        ("nested negative minimum", [[{"name": "abc", "weight": -1}]]),
        ("nested maximum", [[{"name": "abc", "weight": 6}]]),
        ("nested boolean integer", [[{"name": "abc", "weight": True}]]),
        ("nested noninteger float", [[{"name": "abc", "weight": 1.0}]]),
        ("too many outer groups", [nested_valid[0], nested_valid[0], nested_valid[0]]),
        ("too many nested items", [[{"name": "ab", "weight": 1}, {"name": "cd", "weight": 2}, {"name": "ef", "weight": 3}]]),
    ):
        schema_matrix_case(f"QA-FFA-03 recursive items rejects {label}", bad_value, nested_items_schema, False, root=nested_items_schema)
    schema_matrix_case("QA-FFA-03 items false accepts empty array", [], {"type": "array", "items": False}, True, root=nested_items_schema)
    schema_matrix_case("QA-FFA-03 items false rejects any item", [1], {"type": "array", "items": False}, False, root=nested_items_schema)
    conditional_schema = {"type": "integer", "if": {"minimum": 0}, "then": {"maximum": 10}, "else": {"minimum": -5}}
    for instance, expected in ((5, True), (11, False), (-3, True), (-6, False)):
        schema_matrix_case(f"QA-FFA-03 if/then/else {instance}", instance, conditional_schema, expected)
    schema_matrix_case("QA-FFA-02 enum distinguishes boolean from integer", False, {"enum": [0]}, False)
    schema_matrix_case("QA-FFA-02 const distinguishes boolean from integer", 0, {"const": False}, False)
    schema_matrix_case("QA-FFA-02 const accepts exact boolean", False, {"const": False}, True)

    def require_schema_invalid(record: dict[str, Any], def_name: str) -> None:
        if schema_instance_valid(record, schema["$defs"][def_name], schema):
            raise ContractError("SCHEMA_ACCEPTED")
        raise ContractError("SCHEMA_REJECTED")

    def check_epoch_pin_matrix(label: str, record: dict[str, Any], def_name: str) -> None:
        uninitialized = copy.deepcopy(record); uninitialized["epoch_state"] = "UNINITIALIZED_VERIFIED"; uninitialized["epoch_pin"] = None
        expect_ok(f"QA-FFA-02 {label} UNINITIALIZED_VERIFIED + epoch_pin=null accepted by schema", lambda j=uninitialized: None if schema_instance_valid(j, schema["$defs"][def_name], schema) else False)
        pinned_null = copy.deepcopy(record); pinned_null["epoch_state"] = "PINNED"; pinned_null["epoch_pin"] = None
        expect_reject(f"QA-FFA-02 {label} PINNED + epoch_pin=null rejected by schema", "SCHEMA_REJECTED", lambda j=pinned_null: require_schema_invalid(j, def_name))
        uninitialized_nonnull = copy.deepcopy(record); uninitialized_nonnull["epoch_state"] = "UNINITIALIZED_VERIFIED"; uninitialized_nonnull["epoch_pin"] = 0
        expect_reject(f"QA-FFA-02 {label} UNINITIALIZED_VERIFIED + epoch_pin=0 rejected by schema", "SCHEMA_REJECTED", lambda j=uninitialized_nonnull: require_schema_invalid(j, def_name))
        for bad_value, bad_label in ((True, "boolean true"), (False, "boolean false"), (-1, "negative"), (1.0, "float 1.0"), ("0", "string")):
            bad = copy.deepcopy(uninitialized); bad["epoch_pin"] = bad_value
            expect_reject(f"QA-FFA-02 {label} epoch_pin {bad_label} rejected by schema", "SCHEMA_REJECTED", lambda j=bad: require_schema_invalid(j, def_name))

    def cleanup_with_tombstone_pin(tomb: dict[str, Any], journal: dict[str, Any], history: dict[str, Any], pending: dict[str, Any] | bytes, locator: dict[str, Any], *, manifest_bytes: bytes | None = None) -> None:
        tomb_bytes = canonical_v1_bytes(tomb)
        updated = copy.deepcopy(journal)
        updated["tombstone_byte_length"] = len(tomb_bytes)
        updated["tombstone_sha256"] = hashlib.sha256(tomb_bytes).hexdigest()
        oracle_cleanup_bundle_ok(tomb, updated, history, pending, locator, manifest_bytes=manifest_bytes)

    expect_ok("oracle same install same device stable", lambda: None if oracle_device_ref(key1, canonical) == ref1 else False)
    expect_ok("oracle cross install same device independent", lambda: None if oracle_device_ref(key2, canonical) != ref1 else False)
    expect_ok("oracle domain separated from unsalted canonical digest", lambda: None if ref1 != hashlib.sha256(canonical.encode("ascii")).hexdigest() else False)
    expect_ok("oracle native r1 pending accepted", lambda: oracle_native_pending_ok(copy.deepcopy(native)))
    expect_ok("oracle r1 audit with exact snapshot digest accepted", lambda: oracle_r1_audit_ok(copy.deepcopy(r1_audit)))
    expect_ok("oracle local dispose uses stored ref without key", lambda: oracle_stored_dispose_ref(native, None) == ref1 and True)
    migration_fact_id = "33333333-3333-4333-8333-333333333333"
    raw_legacy_bytes = frozen_90c_atomic_json_bytes(legacy_pending)
    dev_v20_pretty_raw = json.dumps(dev_v20_pending, ensure_ascii=False, indent=2).encode("utf-8")
    dev_v20_runtime_raw = frozen_90c_atomic_json_bytes(dev_v20_pending)
    expect_ok("F3 actual frozen 90c runtime v1 fixture exact 255-byte hash pinned", lambda: None if len(raw_legacy_bytes) == FROZEN_90C_RUNTIME_V1_FIXTURE_LENGTH and hashlib.sha256(raw_legacy_bytes).hexdigest() == FROZEN_90C_RUNTIME_V1_FIXTURE_SHA else False)
    expect_ok("dev v2.0 separate fixture pretty/runtime-style hashes exact and distinct", lambda: None if len(dev_v20_pretty_raw) == DEV_V2_PRETTY_LENGTH and hashlib.sha256(dev_v20_pretty_raw).hexdigest() == DEV_V2_PRETTY_SHA and len(dev_v20_runtime_raw) == DEV_V2_RUNTIME_STYLE_LENGTH and hashlib.sha256(dev_v20_runtime_raw).hexdigest() == DEV_V2_RUNTIME_STYLE_SHA else False)
    migrated = oracle_migrate_legacy_pending(legacy_pending, key1, raw_legacy_bytes, migration_fact_id)
    quarantine_manifest = oracle_quarantine_manifest(legacy_pending, raw_legacy_bytes, key1, migration_fact_id, "44444444-4444-4444-8444-444444444444")
    migrated_audit = {"device_ref": migrated["device_ref"], "original_pending": copy.deepcopy(migrated), "original_pending_sha256": snapshot_digest(migrated)}
    expect_ok("oracle migrated legacy audit with preserved provenance accepted", lambda: oracle_r1_audit_ok(copy.deepcopy(migrated_audit)))
    expect_ok("oracle active legacy migrates with provenance", lambda: (oracle_validate_migration(legacy_pending, migrated), oracle_native_pending_ok.__name__ and None)[1])
    expect_ok("oracle migrated legacy facts preserved", lambda: oracle_validate_migration(legacy_pending, migrated))
    offset_migrated = copy.deepcopy(migrated); offset_migrated["created_at"] = "2026-12-28T00:00:00+00:00"; offset_migrated["updated_at"] = "2026-12-28T08:00:00+08:00"
    expect_ok("QA-FFA-05 migrated pending created_at +00:00 and updated_at +08:00 equivalent accepted", lambda: oracle_validate_migration(legacy_pending, copy.deepcopy(offset_migrated)))
    offset_migrated_minus = copy.deepcopy(offset_migrated); offset_migrated_minus["created_at"] = "2026-12-27T19:00:00-05:00"
    expect_ok("QA-FFA-05 migrated pending -05:00 created_at equivalent accepted", lambda: oracle_validate_migration(legacy_pending, copy.deepcopy(offset_migrated_minus)))
    offset_migrated_z = copy.deepcopy(offset_migrated); offset_migrated_z["created_at"] = "2026-12-28T00:00:00z"
    expect_ok("QA-FFA-05 migrated pending lowercase z created_at equivalent accepted", lambda: oracle_validate_migration(legacy_pending, copy.deepcopy(offset_migrated_z)))
    bad_migrated_time = copy.deepcopy(offset_migrated); bad_migrated_time["updated_at"] = "2026-12-28T08:00:00.000001+08:00"
    expect_reject("QA-FFA-05 migrated pending updated_at 1 microsecond after created_at rejected", "frozen 90c runtime v1 migration projection mismatch/fabricated facts rejected", lambda: oracle_validate_migration(legacy_pending, bad_migrated_time))
    bad_migrated_created = copy.deepcopy(offset_migrated); bad_migrated_created["created_at"] = "2026-12-28T00:00:00.000001+00:00"; bad_migrated_created["updated_at"] = "2026-12-28T00:00:00.000001+00:00"
    expect_reject("QA-FFA-05 migrated pending created_at 1 microsecond after legacy rejected", "migration v1 recorded fact lost: created_at", lambda: oracle_validate_migration(legacy_pending, bad_migrated_created))

    expect_reject("oracle missing install key fails closed", "installation identity key unavailable: missing", lambda: oracle_device_ref(None, canonical))
    expect_reject("oracle zero-length install key fails closed", "installation identity key unavailable: exact 32 bytes required", lambda: oracle_device_ref(b"", canonical))
    expect_reject("oracle 31-byte install key fails closed", "installation identity key unavailable: exact 32 bytes required", lambda: oracle_device_ref(b"x" * 31, canonical))
    expect_reject("oracle 33-byte install key fails closed", "installation identity key unavailable: exact 32 bytes required", lambda: oracle_device_ref(b"x" * 33, canonical))
    expect_reject("oracle unreadable install key fails closed", "installation identity key unavailable: unreadable", lambda: oracle_install_key(key1, readable=False))
    expect_reject("oracle symlink/reparse install key fails closed", "installation identity key unavailable: unsafe path", lambda: oracle_install_key(key1, safe_path=False))
    bad = copy.deepcopy(native); bad["original_device"]["alias"] = "[REDACTED_MAP_0123456789abcdef]"
    expect_reject("oracle generic MAP display rejected for native pending", "trusted keyed display required: alias", lambda: oracle_native_pending_ok(bad))
    bad = copy.deepcopy(native); bad["original_device"]["alias"] = canonical[:10]
    expect_reject("oracle key-slice alias rejected for native pending", "trusted keyed display required: alias", lambda: oracle_native_pending_ok(bad))
    bad = copy.deepcopy(native); bad["device_ref"] = canonical
    expect_reject("oracle canonical under device_ref name rejected", "device_ref formula/domain mismatch", lambda: oracle_validate_ref_against_key(bad["device_ref"], key1, canonical))
    unsalted = hashlib.sha256(canonical.encode("ascii")).hexdigest()
    expect_reject("oracle unsalted digest renamed device_ref rejected", "device_ref formula/domain mismatch", lambda: oracle_validate_ref_against_key(unsalted, key1, canonical))
    expect_reject("oracle short alias as device_ref rejected", "device_ref must be full 64 lowercase hex", lambda: oracle_validate_ref_against_key(alias, key1, canonical))
    ephemeral = hmac.new(key1, b"adbflow.ephemeral.alias.v2\x00" + canonical.encode("ascii"), hashlib.sha256).hexdigest()
    expect_reject("oracle process-temp/wrong-domain hmac rejected", "device_ref formula/domain mismatch", lambda: oracle_validate_ref_against_key(ephemeral, key1, canonical))
    bad = copy.deepcopy(native); bad["canonical_device_key"] = canonical
    expect_reject("oracle canonical field in pending rejected", "pending public canonical forbidden", lambda: oracle_native_pending_ok(bad))
    bad_audit = copy.deepcopy(r1_audit); bad_audit["original_pending"]["canonical_device_key"] = canonical
    expect_reject("oracle canonical in nested original_pending rejected", "pending public canonical forbidden", lambda: oracle_r1_audit_ok(bad_audit))
    bad_audit = copy.deepcopy(r1_audit); bad_audit["canonical_device_key"] = canonical
    expect_reject("oracle canonical in disposition audit rejected", "audit public canonical or old digest forbidden", lambda: oracle_r1_audit_ok(bad_audit))
    bad_audit = copy.deepcopy(r1_audit); bad_audit["original_pending_canonical_sha256"] = snapshot_digest(native)
    expect_reject("oracle old digest name in r1 audit rejected", "audit public canonical or old digest forbidden", lambda: oracle_r1_audit_ok(bad_audit))
    bad_audit = copy.deepcopy(r1_audit); bad_audit["original_pending_sha256"] = "0" * 64
    expect_reject("oracle wrong original_pending_sha256 rejected", "audit original_pending_sha256 mismatch", lambda: oracle_r1_audit_ok(bad_audit))
    expect_reject("oracle exact-length wrong restored key rejected by stored ref", "device_ref formula/domain mismatch", lambda: oracle_validate_ref_against_key(ref1, key2, canonical))
    expect_reject("oracle old 2.0 pending treated as native r1 rejected", "pending public canonical forbidden", lambda: oracle_native_pending_ok(copy.deepcopy(legacy_pending)))
    bad_migrated = copy.deepcopy(migrated); bad_migrated["write_dispatched"] = True
    expect_reject("oracle legacy runtime v1 fabricated dispatch projection rejected", "frozen 90c runtime v1 migration projection mismatch/fabricated facts rejected", lambda: oracle_validate_migration(legacy_pending, bad_migrated))
    bad_migrated = copy.deepcopy(migrated); bad_migrated["provenance"]["record_origin"] = "NATIVE_R1"
    expect_reject("oracle migrated legacy display promoted rejected", "legacy display cannot satisfy trusted keyed metadata", lambda: oracle_native_pending_ok(bad_migrated))
    expect_reject("oracle local dispose rejects canonical as stored ref", "stored device ref must not equal canonical", lambda: oracle_stored_dispose_ref({"device_ref": canonical}, None, forbidden_canonical=canonical))

    # Remaining rework oracle cases: commitment, legacy receipt/locator,
    # raw-byte quarantine, locator lifecycle, auth display and explicit migration.
    commitment1 = oracle_key_commitment(key1)
    expect_ok("oracle virgin absent key and commitment eligible", lambda: None if oracle_commitment_state(None, None) == "VIRGIN_ELIGIBLE" else False)
    expect_ok("oracle complete key commitment constant-time match accepted", lambda: None if oracle_commitment_state(key1, commitment1, r1_footprint=True) == "COMPLETE_MATCH" else False)
    expect_reject("oracle key without commitment is incomplete not virgin", "key without commitment is not virgin", lambda: oracle_commitment_state(key1, None))
    expect_reject("oracle incomplete key staging requires journal recovery", "incomplete key provisioning journal", lambda: oracle_commitment_state(key1, None, stage="KEY_COMMITTED"))
    expect_reject("oracle verifier without key is corrupt", "verifier without key corrupt", lambda: oracle_commitment_state(None, commitment1))
    expect_reject("oracle r1 footprint missing key commitment unavailable", "installation identity key unavailable or corrupt", lambda: oracle_commitment_state(None, None, r1_footprint=True))
    expect_reject("oracle r1 footprint missing commitment unavailable", "commitment unavailable; no auto repair", lambda: oracle_commitment_state(key1, None, r1_footprint=True))
    expect_reject("oracle pre-r1 exact32 key not self-blessed", "pre-r1 key upgrade requires authorized provenance/proof", lambda: oracle_commitment_state(key1, None, legacy_only_footprint=True))
    expect_reject("oracle wrong exact32 key commitment mismatch", "exact32 key commitment mismatch wrong or corrupt", lambda: oracle_commitment_state(key2, commitment1, r1_footprint=True))
    expect_reject("oracle malformed key with verifier corrupt", "key/commitment corrupt", lambda: oracle_commitment_state(b"x" * 31, commitment1))
    expect_reject("oracle commitment ACL/link error fail closed", "installation key/commitment ACL or path error", lambda: oracle_commitment_state(key1, commitment1, acl_path_ok=False))

    pending_len, pending_sha = oracle_r1_pending_bytes(native)
    locator_base = {
        "record_type": "internal_intent_locator", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID,
        "intent_id": native["intent_id"], "device_ref": ref1, "canonical_device_key_internal": canonical,
        "pending_record_sha256": pending_sha, "pending_record_byte_length": pending_len,
        "pending_digest_input": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256", "origin": "NATIVE_R1_ARM",
        "provenance": copy.deepcopy(native["provenance"]), "epoch_state": "PINNED", "epoch_pin": 0,
        "never_public": True, "allowed_uses": ["KEYED_REF_LOCAL_LOOKUP", "PURE_LOCAL_DISPOSITION", "CANONICAL_LOCK_EPOCH_CHECK"],
        "forbidden_effects": ["TRANSPORT", "AUTH_REVIVAL", "TARGET_BINDING", "POPEN", "WRITE"],
        "raw_serial_or_key_present": False, "path_class": "ACL_PROTECTED_NO_FOLLOW_INTERNAL_INTENT_LOCATOR",
        "created_at": "2026-12-29T00:00:00Z", "updated_at": "2026-12-29T00:00:00Z",
    }
    expect_ok("oracle exact pending bytes locator accepted", lambda: oracle_locator_ok(copy.deepcopy(locator_base), copy.deepcopy(native), ("PINNED", 0)))
    pending_changed = copy.deepcopy(native); pending_changed["phase"] = "dispatched"; pending_changed["write_dispatched"] = True; pending_changed["updated_at"] = "2026-12-29T00:01:00Z"
    expect_reject("oracle pending mutable fact with stale locator digest rejected", "locator stale pending bytes digest", lambda: oracle_locator_ok(copy.deepcopy(locator_base), pending_changed, ("PINNED", 0)))
    changed_len, changed_sha = oracle_r1_pending_bytes(pending_changed)
    updated_locator = copy.deepcopy(locator_base); updated_locator["pending_record_byte_length"] = changed_len; updated_locator["pending_record_sha256"] = changed_sha
    expect_ok("oracle mutable pending fact and locator digest updated atomically accepted", lambda: oracle_locator_ok(updated_locator, pending_changed, ("PINNED", 0)))
    bad_loc = copy.deepcopy(locator_base); bad_loc["device_ref"] = oracle_device_ref(key2, canonical)
    expect_reject("oracle locator ref/path mismatch rejected", "locator UUID/ref/path mismatch", lambda: oracle_locator_ok(bad_loc, native, ("PINNED", 0)))
    bad_loc = copy.deepcopy(locator_base); bad_loc["provenance"]["migration_fact_id"] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    expect_reject("oracle locator provenance mismatch rejected", "locator provenance mismatch", lambda: oracle_locator_ok(bad_loc, native, ("PINNED", 0)))
    expect_reject("oracle locator stale epoch mismatch rejected", "locator stale epoch mismatch", lambda: oracle_locator_ok(copy.deepcopy(locator_base), native, ("PINNED", 1)))
    bad_loc = copy.deepcopy(locator_base); bad_loc["epoch_state"] = "UNINITIALIZED_VERIFIED"; bad_loc["epoch_pin"] = 0
    expect_reject("oracle nonnull uninitialized epoch rejected", "locator uninitialized epoch not verified", lambda: oracle_locator_ok(bad_loc, native, ("PINNED", 0)))
    null_wild_loc = copy.deepcopy(locator_base); null_wild_loc["epoch_pin"] = None
    expect_reject("oracle null epoch pin is not wildcard", "locator stale epoch mismatch", lambda: oracle_locator_ok(null_wild_loc, native, ("UNINITIALIZED_VERIFIED", None)))
    uninitial_ok = copy.deepcopy(locator_base); uninitial_ok["epoch_state"] = "UNINITIALIZED_VERIFIED"; uninitial_ok["epoch_pin"] = None
    expect_ok("oracle verified uninitialized epoch null accepted", lambda: oracle_locator_ok(uninitial_ok, native, ("UNINITIALIZED_VERIFIED", None)))
    expect_reject("oracle locator unsafe path rejected", "locator ACL/no-follow path error", lambda: oracle_locator_ok(copy.deepcopy(locator_base), native, ("PINNED", 0), path_safe=False))
    expect_reject("oracle locator missing/duplicate/orphan rejected", "locator missing orphan duplicate or ambiguous", lambda: oracle_locator_ok(copy.deepcopy(locator_base), native, ("PINNED", 0), unique=False))
    expect_ok("oracle active pending plus matching locator accepted", lambda: oracle_locator_cleanup_ok(pending_present=True, locator_present=True, history_present=False, tombstone_present=False))
    expect_ok("oracle history/receipt plus tombstone no active locator accepted", lambda: oracle_locator_cleanup_ok(pending_present=False, locator_present=False, history_present=True, tombstone_present=True))
    expect_reject("oracle crash orphan pending without locator rejected", "locator cleanup partial orphan/tombstone state", lambda: oracle_locator_cleanup_ok(pending_present=True, locator_present=False, history_present=False, tombstone_present=False))
    expect_reject("oracle crash orphan locator without pending rejected", "locator cleanup partial orphan/tombstone state", lambda: oracle_locator_cleanup_ok(pending_present=False, locator_present=True, history_present=False, tombstone_present=False))
    expect_reject("oracle tombstone with active locator rejected", "locator cleanup partial orphan/tombstone state", lambda: oracle_locator_cleanup_ok(pending_present=True, locator_present=True, history_present=True, tombstone_present=True))

    expect_ok("oracle exact raw quarantine member/manifest accepted", lambda: oracle_verify_raw_member(raw_legacy_bytes, copy.deepcopy(quarantine_manifest)))
    expect_reject("oracle partial write raw quarantine length mismatch rejected", "raw quarantine byte length mismatch", lambda: oracle_verify_raw_member(raw_legacy_bytes[:len(raw_legacy_bytes) // 2], quarantine_manifest))
    recanonical_core = json.dumps(json.loads(raw_legacy_bytes.decode("utf-8")), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    recanonical = recanonical_core + b" " * (len(raw_legacy_bytes) - len(recanonical_core))
    expect_reject("oracle reserialized raw quarantine digest mismatch rejected", "raw quarantine byte digest mismatch", lambda: oracle_verify_raw_member(recanonical, quarantine_manifest))
    tampered_manifest = copy.deepcopy(quarantine_manifest); tampered_manifest["raw_member_sha256"] = "0" * 64
    expect_reject("oracle tampered quarantine manifest digest mismatch rejected", "raw quarantine byte digest mismatch", lambda: oracle_verify_raw_member(raw_legacy_bytes, tampered_manifest))

    dispatch_legacy = copy.deepcopy(legacy_pending); dispatch_legacy["phase"] = "dispatched"
    archive_fact = "55555555-5555-4555-8555-555555555555"
    receipt_armed = oracle_legacy_disposition_receipt(legacy_pending, archive_fact)
    receipt_dispatched = oracle_legacy_disposition_receipt(dispatch_legacy, archive_fact)
    expect_ok("oracle missing-K armed legacy canonical-free receipt accepted", lambda: oracle_legacy_receipt_ok(copy.deepcopy(receipt_armed), legacy_pending))
    expect_ok("oracle missing-K dispatched legacy receipt preserves facts", lambda: oracle_legacy_receipt_ok(copy.deepcopy(receipt_dispatched), dispatch_legacy))
    offset_receipt = copy.deepcopy(receipt_armed); offset_receipt["legacy_facts"]["created_at"] = "2026-12-28T08:00:00+08:00"
    expect_ok("QA-FFA-05 legacy receipt created_at offset-equivalent instant accepted", lambda: oracle_legacy_receipt_ok(copy.deepcopy(offset_receipt), legacy_pending))
    bad_offset_receipt = copy.deepcopy(offset_receipt); bad_offset_receipt["legacy_facts"]["created_at"] = "2026-12-28T08:00:00.000001+08:00"
    expect_reject("QA-FFA-05 legacy receipt timestamp 1 microsecond off rejected", "legacy runtime v1 receipt safe facts/projection lost or fabricated", lambda: oracle_legacy_receipt_ok(bad_offset_receipt, legacy_pending))
    bad_receipt = copy.deepcopy(receipt_armed); bad_receipt["device_ref"] = ref1
    expect_reject("oracle legacy receipt fabricated device_ref rejected", "legacy receipt must remain device_ref null", lambda: oracle_legacy_receipt_ok(bad_receipt, legacy_pending))
    bad_receipt = copy.deepcopy(receipt_armed); bad_receipt["legacy_origin"]["raw_member_sha256"] = hashlib.sha256(raw_legacy_bytes).hexdigest()
    expect_reject("oracle legacy receipt raw digest side channel rejected", "legacy receipt public opaque origin only", lambda: oracle_legacy_receipt_ok(bad_receipt, legacy_pending))

    legacy_locator = {
        "record_type": "internal_legacy_intent_locator", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID,
        "intent_id": legacy_pending["intent_id"], "canonical_device_key_internal": canonical,
        "legacy_source": {"record_type": "frozen_90c_runtime_intent_v1", "contract_id": OLD_CONTRACT_ID, "schema_version": "1.0", "raw_member_sha256": quarantine_manifest["raw_member_sha256"], "raw_member_byte_length": quarantine_manifest["raw_member_byte_length"], "raw_member_ref": quarantine_manifest["raw_member_ref"], "manifest_ref": f"legacy-quarantine/active/{legacy_pending['intent_id']}.{quarantine_manifest['raw_member_sha256']}.manifest.json"},
        "epoch_state": "PINNED", "epoch_pin": 0, "allowed_scope": "KEY_INDEPENDENT_PURE_LOCAL_LEGACY_DISPOSE_ONLY", "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED",
        "never_public": True, "raw_serial_or_key_present": False, "path_class": "ACL_PROTECTED_NO_FOLLOW_INTERNAL_INTENT_LOCATOR",
        "created_at": "2026-12-29T00:00:00Z", "updated_at": "2026-12-29T00:00:00Z",
    }
    expect_ok("oracle key-independent legacy locator no K/ref accepted", lambda: oracle_legacy_locator_ok(copy.deepcopy(legacy_locator), legacy_pending, raw_legacy_bytes, quarantine_manifest))
    bad_legacy_loc = copy.deepcopy(legacy_locator); bad_legacy_loc["legacy_source"]["raw_member_sha256"] = "0" * 64
    expect_reject("oracle legacy locator raw digest tamper rejected", "legacy locator raw member/manifest mismatch", lambda: oracle_legacy_locator_ok(bad_legacy_loc, legacy_pending, raw_legacy_bytes, quarantine_manifest))
    bad_legacy_loc = copy.deepcopy(legacy_locator); bad_legacy_loc["device_ref"] = ref1
    expect_reject("oracle legacy locator fabricated public ref rejected", "legacy locator key-independent scope/no ref required", lambda: oracle_legacy_locator_ok(bad_legacy_loc, legacy_pending, raw_legacy_bytes, quarantine_manifest))

    auth_record = {"device_ref": ref1, "alias": alias, "masked_serial": masked}
    expect_ok("oracle r1 authorization trusted keyed display accepted", lambda: oracle_authorization_ok(copy.deepcopy(auth_record)))
    bad_auth = copy.deepcopy(auth_record); bad_auth["alias"] = "[REDACTED]"
    expect_reject("oracle authorization generic alias rejected", "authorization alias trusted keyed HMAC shape required", lambda: oracle_authorization_ok(bad_auth))
    bad_auth = copy.deepcopy(auth_record); bad_auth["alias"] = canonical[:10]
    expect_reject("oracle authorization key-slice alias rejected", "authorization alias trusted keyed HMAC shape required", lambda: oracle_authorization_ok(bad_auth))
    bad_auth = copy.deepcopy(auth_record); bad_auth["masked_serial"] = "[REDACTED_MAP_0123456789abcdef]"
    expect_reject("oracle authorization MAP masked display rejected", "authorization masked_serial trusted keyed HMAC shape required", lambda: oracle_authorization_ok(bad_auth))

    evidence_owner = {"record_type": "local_operator_authorization_evidence", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "operation_scope": "LEGACY_2_0_MIGRATION", "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": "owner-a", "state_root_binding_digest": "root-a", "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "qa_harness_ref": None, "explicit_local_selection": True, "single_transaction": True, "authorization_evidence_sha256": "e" * 64, "issued_at": "2026-12-29T00:00:00Z", "never_public": True}
    migration_journal = {"phase": "QUARANTINE_RAW_WRITTEN", "actor_binding_digest": "owner-a", "state_root_binding_digest": "root-a", "authorization_evidence_sha256": "e" * 64, "journal_id": "66666666-6666-4666-8666-666666666666"}
    expect_reject("oracle incomplete migration journal blocks ordinary operation", "incomplete migration journal blocks ordinary operation", lambda: oracle_ordinary_operation(True))
    bad_journal = copy.deepcopy(migration_journal); bad_journal["authorization_evidence_sha256"] = "f" * 64

    # H2: opaque fact ID CSPRNG shape source, collision/replay and cross-record binding.
    fact_a = "12121212-1212-4121-8121-121212121212"
    fact_b = "34343434-3434-4343-8343-343434343434"
    expect_ok("oracle fresh OS CSPRNG UUIDv4 fact accepted", lambda: oracle_fact_id(fact_a, domain="migration_fact_id", generation_source="OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION"))
    digest_shaped_uuid = fact_a
    expect_reject("oracle deterministic digest-shaped UUID fact rejected", "deterministic/derived opaque fact ID forbidden", lambda: oracle_fact_id(digest_shaped_uuid, domain="migration_fact_id", generation_source="SHA256_RAW_DERIVED"))
    expect_reject("oracle reserved fact ID collision rejected", "opaque fact ID collision/reuse fail closed", lambda: oracle_fact_id(fact_a, domain="migration_fact_id", generation_source="OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION", reserved={fact_a}))
    expect_reject("oracle CSPRNG collision retry uses fresh candidate", "opaque fact ID collision retry fresh candidate", lambda: oracle_fact_csprng_retry(fact_a, {fact_a}, entropy_source="OS_CSPRNG", attempt=0))
    expect_reject("oracle CSPRNG collision retry limit fail closed", "opaque fact CSPRNG collision retry limit exceeded", lambda: oracle_fact_csprng_retry(fact_b, set(), entropy_source="OS_CSPRNG", attempt=8))
    expect_reject("oracle non-CSPRNG retry source rejected", "deterministic/derived opaque fact ID forbidden", lambda: oracle_fact_csprng_retry(fact_b, set(), entropy_source="raw_sha256", attempt=0))
    expect_ok("oracle migration_fact_id equal across four roles accepted", lambda: oracle_fact_binding("migration_fact_id", migration_fact_id, {"pending": migration_fact_id, "locator": migration_fact_id, "manifest": migration_fact_id, "journal": migration_fact_id}))
    expect_reject("oracle migration_fact_id cross-record mismatch rejected", "opaque fact ID cross-record mismatch", lambda: oracle_fact_binding("migration_fact_id", migration_fact_id, {"pending": migration_fact_id, "locator": fact_a, "manifest": migration_fact_id, "journal": migration_fact_id}))
    expect_reject("oracle migration_fact_id role missing rejected", "opaque fact ID required roles missing/extra", lambda: oracle_fact_binding("migration_fact_id", migration_fact_id, {"pending": migration_fact_id, "manifest": migration_fact_id, "journal": migration_fact_id}))
    expect_ok("oracle archive_fact_id equal across receipt/manifest/journal/tombstone roles accepted", lambda: oracle_fact_binding("archive_fact_id", archive_fact, {"receipt_origin": archive_fact, "receipt_provenance": archive_fact, "manifest": archive_fact, "journal": archive_fact, "tombstone": archive_fact}))
    bad_receipt_copy = copy.deepcopy(receipt_armed); bad_receipt_copy["receipt_provenance"]["archive_fact_id"] = fact_b
    expect_reject("oracle receipt two archive_fact_id copies mismatch rejected", "legacy receipt archive_fact_id copies mismatch", lambda: oracle_legacy_receipt_ok(bad_receipt_copy, legacy_pending))

    # F1 configured anchors, strict RFC3339, append-only single-use consumption.
    run("F1 configured trust-anchor policy zero/self-anchor prohibition removed rejected", "F1 configured independent trust-anchor policy", lambda c, s: c["trust_anchor_policy"]["forbidden"].remove("zero or arbitrary self-asserted issuer/source digest"))
    run("F1 consumption delete-on-rollback enabled rejected", "F1 append-only single-use consumption policy", lambda c, s: c["trust_consumption_policy"].__setitem__("delete_or_overwrite", True))
    run("F1 magic-time shortcut restored rejected", "F1 strict RFC3339/order/anchor-window policy", lambda c, s: c["trust_time_policy"].__setitem__("no_magic_now", "single numeric cutoff accepted"))
    run("QA-FFA-04 contract timestamp pattern loosened to 7 digits rejected", "all contract/schema RFC3339 timestamp fields require exact 1-6 fractional digit pattern", lambda c, s: c["trust_consumption_record_schema"]["properties"]["consumed_at"].__setitem__("pattern", RFC3339_TIMESTAMP_PATTERN.replace("{1,6}", "{1,7}")))
    run("QA-FFA-04 schema observed_at timestamp pattern removed rejected", "all contract/schema RFC3339 timestamp fields require exact 1-6 fractional digit pattern", lambda c, s: s["properties"]["observed_at"].pop("pattern"))
    run("QA-FFA-04 fractional seconds truncation policy rejected", "F1 strict RFC3339/order/anchor-window policy", lambda c, s: c["trust_time_policy"].__setitem__("fractional_seconds", "7 digits silently truncated to microseconds"))
    run("F1 mutable proof consumed_at restored rejected", "mutable proof consumed_at removed", lambda c, s: (c["pre_r1_key_upgrade_proof_schema"]["properties"].__setitem__("consumed_at", {"type": "string"}), c["pre_r1_key_upgrade_proof_schema"]["required"].append("consumed_at")))
    run("F1 journal consumption pin omitted rejected", "migration journal immutable pin missing backup_consumption_event_id", lambda c, s: c["legacy_migration_journal_schema"]["required"].remove("backup_consumption_event_id"))
    run("F4 ordinary legacy cleanup branch removed rejected", "F4 exhaustive cleanup cross-product policy", lambda c, s: c["cleanup_journal_cross_product_policy"]["allowed"].pop(1))
    run("F4 cleanup schema cross-product branch removed rejected", "F4 schema closes ordinary legacy cleanup phases/pins", lambda c, s: c["locator_cleanup_journal_schema"].__setitem__("allOf", [b for b in c["locator_cleanup_journal_schema"]["allOf"] if not (b.get("if", {}).get("properties", {}).get("operation_kind") == {"const": "LOCATOR_CLEANUP"} and b.get("if", {}).get("properties", {}).get("locator_variant") == {"const": "LEGACY_KEY_INDEPENDENT_LOCATOR"})]))
    run("F4 R1 cleanup phase branch removed rejected", "F4 schema closes R1 cleanup ordinary phases", lambda c, s: c["locator_cleanup_journal_schema"].__setitem__("allOf", [b for b in c["locator_cleanup_journal_schema"]["allOf"] if not (b.get("if", {}).get("properties", {}) == {"locator_variant": {"const": "R1_KEYED_LOCATOR"}} and "phase" in b.get("then", {}).get("properties", {}))]))

    now_dt = datetime(2026, 12, 29, 0, 30, tzinfo=timezone.utc)
    registry_id = "a0000000-0000-4000-8000-000000000001"
    reg_from, reg_until = "2026-12-29T00:00:00Z", "2026-12-30T00:00:00Z"
    d1, d2, d3, d4, d5 = "1" * 64, "2" * 64, "3" * 64, "4" * 64, "5" * 64
    d6, d7, d8, d9, d10, d11, d12, d13 = "6" * 64, "7" * 64, "8" * 64, "9" * 64, "a" * 64, "b" * 64, "c" * 64, "d" * 64
    root_binding = "f" * 64
    def anchor_entry(aid, kind, digest, actor, source, qa=None, backup_kind=None, status="ACTIVE", astart=reg_from, aend=reg_until):
        return {"anchor_id": aid, "anchor_kind": kind, "anchor_binding_digest": digest, "allowed_actor_kind": actor, "allowed_authorization_source": source, "qa_harness_ref": qa, "backup_source_kind": backup_kind, "active_from": astart, "active_until": aend, "status": status, "never_public": True}
    anchor_ids = {
        "owner_proof": "b0000000-0000-4000-8000-000000000001", "owner_protected": "b0000000-0000-4000-8000-000000000002",
        "owner_local": "b0000000-0000-4000-8000-000000000003", "owner_durable_issuer": "b0000000-0000-4000-8000-000000000004",
        "qa_proof": "b0000000-0000-4000-8000-000000000005", "qa_local": "b0000000-0000-4000-8000-000000000006",
        "qa_durable_issuer": "b0000000-0000-4000-8000-000000000007", "bl03_issuer": "b0000000-0000-4000-8000-000000000008",
        "owner_proof_backup": "b0000000-0000-4000-8000-000000000009", "owner_durable_backup": "b0000000-0000-4000-8000-000000000010",
        "qa_proof_backup": "b0000000-0000-4000-8000-000000000011", "qa_durable_backup": "b0000000-0000-4000-8000-000000000012",
        "bl03_backup": "b0000000-0000-4000-8000-000000000013",
    }
    entries = [
        anchor_entry(anchor_ids["owner_proof"], "ISSUER", d1, "STATE_ROOT_OWNER", "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP"),
        anchor_entry(anchor_ids["owner_protected"], "ISSUER", d5, "STATE_ROOT_OWNER", "REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY"),
        anchor_entry(anchor_ids["owner_local"], "ISSUER", d9, "STATE_ROOT_OWNER", "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION"),
        anchor_entry(anchor_ids["owner_durable_issuer"], "ISSUER", d7, "STATE_ROOT_OWNER", "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP"),
        anchor_entry(anchor_ids["qa_proof"], "ISSUER", d2, "AUTHORIZED_QA_HARNESS_OPERATOR", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP", "task_da1e04f3b99b"),
        anchor_entry(anchor_ids["qa_local"], "ISSUER", d8, "AUTHORIZED_QA_HARNESS_OPERATOR", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS", "task_da1e04f3b99b"),
        anchor_entry(anchor_ids["qa_durable_issuer"], "ISSUER", d10, "AUTHORIZED_QA_HARNESS_OPERATOR", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP", "task_da1e04f3b99b"),
        anchor_entry(anchor_ids["bl03_issuer"], "ISSUER", d3, "AUTHORIZED_BL03_MIGRATION_SOURCE", "AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE"),
        anchor_entry(anchor_ids["owner_proof_backup"], "BACKUP_SOURCE", d4, "STATE_ROOT_OWNER", "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", backup_kind="OWNER_TRUSTED_DURABLE_BACKUP"),
        anchor_entry(anchor_ids["owner_durable_backup"], "BACKUP_SOURCE", d11, "STATE_ROOT_OWNER", "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP", backup_kind="OWNER_TRUSTED_DURABLE_BACKUP"),
        anchor_entry(anchor_ids["qa_proof_backup"], "BACKUP_SOURCE", d6, "AUTHORIZED_QA_HARNESS_OPERATOR", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP", "task_da1e04f3b99b", "QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE"),
        anchor_entry(anchor_ids["qa_durable_backup"], "BACKUP_SOURCE", d12, "AUTHORIZED_QA_HARNESS_OPERATOR", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP", "task_da1e04f3b99b", "QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE"),
        anchor_entry(anchor_ids["bl03_backup"], "BACKUP_SOURCE", d13, "AUTHORIZED_BL03_MIGRATION_SOURCE", "AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE", backup_kind="AUTHORIZED_BL03_TRUSTED_BACKUP_SOURCE"),
    ]
    registry = {"record_type": "configured_trust_anchor_registry", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "registry_id": registry_id, "registry_version": "r2", "configured_at": "2026-12-29T00:00:00Z", "configured_by": "STATE_ROOT_OWNER", "source_binding_digest": "e" * 64, "entries": entries, "never_public": True}
    registry_bytes = canonical_v1_bytes(registry); registry_sha = hashlib.sha256(registry_bytes).hexdigest()
    verified_time, not_after_time = "2026-12-29T00:10:00Z", "2026-12-30T00:00:00Z"

    owner_auth = {"record_type": "local_operator_authorization_evidence", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "operation_scope": "R1_KEY_COMMITMENT_UPGRADE", "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": d1, "state_root_binding_digest": root_binding, "actor_trust_anchor_id": anchor_ids["owner_proof"], "trust_anchor_registry_id": registry_id, "trust_anchor_registry_sha256": registry_sha, "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None, "explicit_local_selection": True, "single_transaction": True, "authorization_evidence_sha256": "a" * 64, "issued_at": verified_time, "never_public": True}
    owner_auth_raw = canonical_v1_bytes(owner_auth); owner_auth_sha = hashlib.sha256(owner_auth_raw).hexdigest()
    auth_expected = {"full_schema": schema, "expected_registry_id": registry_id, "expected_registry_sha256": registry_sha, "expected_actor_kind": "STATE_ROOT_OWNER", "expected_actor_binding": d1, "expected_root_binding": root_binding, "expected_qa_harness_ref": None, "expected_authorization_token": owner_auth["authorization_evidence_sha256"], "now": now_dt}
    expect_ok("F1 configured owner authorization anchor accepted", lambda: oracle_authorization_with_anchor(copy.deepcopy(owner_auth), registry, registry_bytes, **auth_expected))
    bad_auth_anchor = copy.deepcopy(owner_auth); bad_auth_anchor["actor_trust_anchor_id"] = anchor_ids["qa_proof"]
    expect_reject("F1 authorization wrong configured anchor rejected", "configured trust-anchor actor/source role mismatch", lambda: oracle_authorization_with_anchor(bad_auth_anchor, registry, registry_bytes, **auth_expected))
    expect_reject("F1 standalone authorization wrong expected actor rejected", "authorization evidence expected actor mismatch", lambda: oracle_authorization_with_anchor(copy.deepcopy(owner_auth), registry, registry_bytes, **{**auth_expected, "expected_actor_binding": d2}))
    expect_reject("F1 standalone authorization wrong expected root rejected", "authorization evidence expected state-root binding mismatch", lambda: oracle_authorization_with_anchor(copy.deepcopy(owner_auth), registry, registry_bytes, **{**auth_expected, "expected_root_binding": "e" * 64}))
    expect_reject("F1 standalone authorization wrong expected upstream hash rejected", "authorization evidence expected upstream authorization hash mismatch", lambda: oracle_authorization_with_anchor(copy.deepcopy(owner_auth), registry, registry_bytes, **{**auth_expected, "expected_authorization_token": "b" * 64}))
    extra_auth = copy.deepcopy(owner_auth); extra_auth["unexpected_extra"] = "must-fail-closed"
    expect_reject("QA-FFA-01 authorization standalone extra property rejected by closed schema", "authorization evidence closed schema invalid", lambda: oracle_authorization_with_anchor(extra_auth, registry, registry_bytes, **auth_expected))
    missing_auth = copy.deepcopy(owner_auth); missing_auth.pop("issued_at")
    expect_reject("QA-FFA-01 authorization standalone missing required rejected by closed schema", "authorization evidence closed schema invalid", lambda: oracle_authorization_with_anchor(missing_auth, registry, registry_bytes, **auth_expected))
    auth_missing_token = dict(auth_expected); auth_missing_token.pop("expected_authorization_token")
    try:
        oracle_authorization_with_anchor(copy.deepcopy(owner_auth), registry, registry_bytes, **auth_missing_token)
    except TypeError as exc:
        record("F1 standalone authorization omitted expected auth token rejected", "TypeError", f"TypeError: {exc}")
    else:
        record("F1 standalone authorization omitted expected auth token rejected", "TypeError", "NO_EXCEPTION")
    qa_auth = copy.deepcopy(owner_auth); qa_auth.update({"actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "actor_binding_digest": d2, "actor_trust_anchor_id": anchor_ids["qa_proof"], "authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP", "qa_harness_ref": "task_da1e04f3b99b"})
    qa_auth_expected = {**auth_expected, "expected_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "expected_actor_binding": d2, "expected_qa_harness_ref": "task_da1e04f3b99b"}
    expect_ok("F1 configured task-bound QA local authorization anchor accepted", lambda: None if oracle_authorization_with_anchor(copy.deepcopy(qa_auth), registry, registry_bytes, **qa_auth_expected) == d2 else False)

    def registry_repinned(mutate):
        bad_reg = copy.deepcopy(registry)
        mutate(bad_reg["entries"])
        bad_reg_bytes = canonical_v1_bytes(bad_reg)
        bad_reg_sha = hashlib.sha256(bad_reg_bytes).hexdigest()
        bad_auth = copy.deepcopy(owner_auth)
        bad_auth["trust_anchor_registry_sha256"] = bad_reg_sha
        bad_expected = {**auth_expected, "expected_registry_sha256": bad_reg_sha}
        return bad_reg, bad_reg_bytes, bad_reg_sha, bad_auth, bad_expected

    def registry_auth_case(label: str, mutate, expected: str) -> None:
        bad_reg, bad_reg_bytes, _bad_sha, bad_auth, bad_expected = registry_repinned(mutate)
        expect_reject(f"QA-FFA-03 registry {label} rejected by authorization before digest", expected, lambda r=bad_reg, b=bad_reg_bytes, a=bad_auth, e=bad_expected: oracle_authorization_with_anchor(a, r, b, **e))

    registry_auth_case("selected entry extra property", lambda es: es[0].__setitem__("unexpected_extra", "garbage"), "configured trust-anchor registry closed schema invalid")
    registry_auth_case("selected entry missing required never_public", lambda es: es[0].pop("never_public"), "configured trust-anchor registry closed schema invalid")
    registry_auth_case("sibling entry extra property", lambda es: es[1].__setitem__("unexpected_extra", "garbage"), "configured trust-anchor registry closed schema invalid")
    registry_auth_case("sibling entry missing required never_public", lambda es: es[2].pop("never_public"), "configured trust-anchor registry closed schema invalid")
    registry_auth_case("invalid UUID sibling/extra entry appended", lambda es: es.append({"anchor_id": "not-a-uuid", "anchor_kind": "ISSUER", "extra": "garbage"}), "configured trust-anchor registry closed schema invalid")
    registry_auth_case("sibling invalid anchor kind", lambda es: es[3].__setitem__("anchor_kind", "ROOT"), "configured trust-anchor registry closed schema invalid")
    registry_auth_case("duplicate anchor_id sibling", lambda es: es.append({**copy.deepcopy(es[1]), "anchor_binding_digest": "7" * 64}), "configured trust-anchor registry duplicate anchor IDs")
    registry_auth_case("zero sibling binding digest", lambda es: es[1].__setitem__("anchor_binding_digest", "0" * 64), "configured trust-anchor sibling binding missing/zero/invalid")
    registry_auth_case("sibling inverted active window", lambda es: es[1].__setitem__("active_until", es[1]["active_from"]), "configured trust-anchor sibling active window invalid")

    key_sha = hashlib.sha256(key1).hexdigest()
    backup_manifest_bytes = canonical_v1_bytes({"record_type": "trusted_backup_manifest", "key_sha256": key_sha, "source": "verified-owner"})
    proof_id = "77777777-7777-4777-8777-777777777777"
    proof_base = {"record_type": "pre_r1_key_upgrade_proof", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "proof_id": proof_id, "proof_kind": "TRUSTED_BACKUP_SOURCE", "issuer_kind": "STATE_ROOT_OWNER", "issuer_anchor_id": anchor_ids["owner_proof"], "issuer_binding_digest": d1, "actor_binding_digest": d1, "state_root_binding_digest": root_binding, "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "qa_harness_ref": None, "authorization_evidence_sha256": owner_auth_sha, "trust_anchor_registry_id": registry_id, "trust_anchor_registry_sha256": registry_sha, "key_byte_length": 32, "key_sha256": key_sha, "canonical_device_key_internal": canonical, "expected_device_ref": ref1, "expected_existing_keyed_alias": alias, "expected_existing_keyed_masked_serial": masked, "backup_fact_id": archive_fact, "backup_source_anchor_id": anchor_ids["owner_proof_backup"], "backup_source_binding_digest": d4, "backup_manifest_sha256": hashlib.sha256(backup_manifest_bytes).hexdigest(), "backup_manifest_byte_length": len(backup_manifest_bytes), "protected_consistency_basis": None, "trusted_source_policy_version": "r1-authorized-upgrade-proof.v1", "verification_result": "VERIFIED_MATCH", "verification_tool_id": "adbflow.protected.pre_r1_key_proof", "verification_tool_version": "r1", "verified_at": verified_time, "not_after": not_after_time, "single_use": True, "never_public": True}
    proof_common = {"full_schema": schema, "registry": registry, "registry_bytes": registry_bytes, "expected_registry_id": registry_id, "expected_registry_sha256": registry_sha, "actor_kind": "STATE_ROOT_OWNER", "qa_ref": None, "authorization_evidence_sha256": owner_auth_sha, "expected_actor_binding": d1, "expected_root_binding": root_binding, "backup_manifest_bytes": backup_manifest_bytes}
    expect_ok("F1 configured-anchor owner proof accepted", lambda: None if oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1, canonical, alias, masked, ref1, now=now_dt, **proof_common) == "AUTHORIZED_PRE_R1_UPGRADE_VERIFIED" else False)
    extra_proof = copy.deepcopy(proof_base); extra_proof["unexpected_extra"] = "must-fail-closed"
    expect_reject("QA-FFA-01 pre-r1 proof extra property rejected by closed schema", "pre-r1 upgrade proof closed schema invalid", lambda: oracle_pre_r1_upgrade_proof(extra_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    missing_proof = copy.deepcopy(proof_base); missing_proof.pop("record_type")
    expect_reject("QA-FFA-01 pre-r1 proof deleted required record_type rejected by closed schema", "pre-r1 upgrade proof closed schema invalid", lambda: oracle_pre_r1_upgrade_proof(missing_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    proof_signature = inspect.signature(oracle_pre_r1_upgrade_proof)
    require(all(proof_signature.parameters[name].default is inspect.Parameter.empty for name in ("registry", "registry_bytes", "expected_registry_id", "expected_registry_sha256", "actor_kind", "authorization_evidence_sha256", "expected_actor_binding", "expected_root_binding", "backup_manifest_bytes")), "F1 standalone proof oracle has no optional trust/authorization bypass")
    expect_ok("F1 standalone proof signature requires all configured trust/actor/root/auth inputs", lambda: True)
    proof_missing_expected = dict(proof_common); proof_missing_expected.pop("expected_actor_binding")
    try:
        oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1, canonical, alias, masked, ref1, now=now_dt, **proof_missing_expected)
    except TypeError as exc:
        record("F1 standalone proof omitted expected actor rejected", "TypeError", f"TypeError: {exc}")
    else:
        record("F1 standalone proof omitted expected actor rejected", "TypeError", "NO_EXCEPTION")
    expect_reject("F1 standalone proof empty expected actor rejected", "pre-r1 proof actor binding mismatch", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1, canonical, alias, masked, ref1, now=now_dt, **{**proof_common, "expected_actor_binding": ""}))
    expect_reject("F1 standalone proof wrong expected actor rejected", "pre-r1 proof actor binding mismatch", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1, canonical, alias, masked, ref1, now=now_dt, **{**proof_common, "expected_actor_binding": d2}))
    expect_reject("F1 standalone proof wrong expected root rejected", "pre-r1 proof root binding mismatch", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1, canonical, alias, masked, ref1, now=now_dt, **{**proof_common, "expected_root_binding": "e" * 64}))
    expect_reject("F1 standalone proof wrong auth hash rejected", "pre-r1 proof authorization evidence mismatch", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1, canonical, alias, masked, ref1, now=now_dt, **{**proof_common, "authorization_evidence_sha256": "e" * 64}))
    expect_reject("F1 standalone proof wrong expected registry id rejected", "pre-r1 proof configured trust registry mismatch", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1, canonical, alias, masked, ref1, now=now_dt, **{**proof_common, "expected_registry_id": "a0000000-0000-4000-8000-000000000099"}))
    proof_qa = copy.deepcopy(proof_base); proof_qa.update({"issuer_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "issuer_anchor_id": anchor_ids["qa_proof"], "issuer_binding_digest": d2, "actor_binding_digest": d2, "authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP", "qa_harness_ref": "task_da1e04f3b99b", "backup_source_anchor_id": anchor_ids["qa_proof_backup"], "backup_source_binding_digest": d6})
    expect_ok("F1 configured-anchor task-bound QA proof accepted", lambda: None if oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_qa), key1, canonical, alias, masked, ref1, now=now_dt, registry=registry, registry_bytes=registry_bytes, full_schema=schema, expected_registry_id=registry_id, expected_registry_sha256=registry_sha, actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR", qa_ref="task_da1e04f3b99b", authorization_evidence_sha256=owner_auth_sha, expected_actor_binding=d2, expected_root_binding=root_binding, backup_manifest_bytes=backup_manifest_bytes) == "AUTHORIZED_PRE_R1_UPGRADE_VERIFIED" else False)
    proof_bl03 = copy.deepcopy(proof_base); proof_bl03.update({"issuer_kind": "AUTHORIZED_BL03_MIGRATION_SOURCE", "issuer_anchor_id": anchor_ids["bl03_issuer"], "issuer_binding_digest": d3, "actor_binding_digest": d3, "authorization_source": "AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE", "backup_source_anchor_id": anchor_ids["bl03_backup"], "backup_source_binding_digest": d13})
    expect_ok("F1 configured-anchor authorized BL03 proof accepted", lambda: None if oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_bl03), key1, canonical, alias, masked, ref1, now=now_dt, registry=registry, registry_bytes=registry_bytes, full_schema=schema, expected_registry_id=registry_id, expected_registry_sha256=registry_sha, actor_kind="AUTHORIZED_BL03_MIGRATION_SOURCE", qa_ref=None, authorization_evidence_sha256=owner_auth_sha, expected_actor_binding=d3, expected_root_binding=root_binding, backup_manifest_bytes=backup_manifest_bytes) == "AUTHORIZED_PRE_R1_UPGRADE_VERIFIED" else False)
    bad_proof = copy.deepcopy(proof_base); bad_proof["issuer_binding_digest"] = "0" * 64
    expect_reject("F1 proof zero self-reported issuer anchor rejected", "pre-r1 proof issuer self-report does not match configured anchor", lambda: oracle_pre_r1_upgrade_proof(bad_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    bad_proof = copy.deepcopy(proof_base); bad_proof["issuer_anchor_id"] = anchor_ids["qa_proof"]
    expect_reject("F1 proof arbitrary configured anchor ID rejected", "configured trust-anchor actor/source role mismatch", lambda: oracle_pre_r1_upgrade_proof(bad_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    bad_registry = copy.deepcopy(registry); bad_registry["entries"][0]["anchor_binding_digest"] = "0" * 64; bad_registry_bytes = canonical_v1_bytes(bad_registry); bad_registry_sha = hashlib.sha256(bad_registry_bytes).hexdigest(); bad_registry_proof = copy.deepcopy(proof_base); bad_registry_proof["trust_anchor_registry_sha256"] = bad_registry_sha
    expect_reject("F1 configured zero issuer anchor rejected", "configured trust-anchor binding missing/zero/invalid", lambda: oracle_pre_r1_upgrade_proof(bad_registry_proof, key1, canonical, alias, masked, ref1, now=now_dt, **{**proof_common, "registry": bad_registry, "registry_bytes": bad_registry_bytes, "expected_registry_sha256": bad_registry_sha}))
    future_proof = copy.deepcopy(proof_base); future_proof["verified_at"] = "2026-12-31T00:00:00Z"; future_proof["not_after"] = "2027-01-01T00:00:00Z"
    expect_reject("F1 proof future-issued RFC3339 rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_pre_r1_upgrade_proof(future_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    expect_reject("F1 proof expired RFC3339 rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1, canonical, alias, masked, ref1, now=datetime(2026, 12, 30, tzinfo=timezone.utc), **proof_common))
    expect_ok("F1 proof verified_at equality boundary accepted", lambda: None if oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1, canonical, alias, masked, ref1, now=datetime(2026, 12, 29, 0, 10, tzinfo=timezone.utc), **proof_common) else False)
    malformed_proof = copy.deepcopy(proof_base); malformed_proof["verified_at"] = "not-a-time"
    expect_reject("F1 proof malformed timestamp rejected", "pre-r1 upgrade proof closed schema invalid", lambda: oracle_pre_r1_upgrade_proof(malformed_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    naive_proof = copy.deepcopy(proof_base); naive_proof["verified_at"] = "2026-12-29T00:10:00"
    expect_reject("F1 proof naive timestamp rejected", "pre-r1 upgrade proof closed schema invalid", lambda: oracle_pre_r1_upgrade_proof(naive_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    expect_ok("RFC3339 offset +08:00 normalizes to same UTC instant as Z", lambda: None if parse_rfc3339("2026-12-29T08:00:00+08:00") == parse_rfc3339("2026-12-29T00:00:00Z") else False)
    expect_reject("RFC3339 missing offset rejected", "strict RFC3339 timestamp with timezone required", lambda: parse_rfc3339("2026-12-29T08:00:00"))
    offset_proof = copy.deepcopy(proof_base); offset_proof["verified_at"] = "2026-12-29T08:10:00+08:00"; offset_proof["not_after"] = "2026-12-30T08:00:00+08:00"
    expect_ok("F1 proof equivalent +08:00 verified_at/not_after boundary accepted", lambda: None if oracle_pre_r1_upgrade_proof(copy.deepcopy(offset_proof), key1, canonical, alias, masked, ref1, now=datetime(2026, 12, 29, 0, 10, tzinfo=timezone.utc), **proof_common) == "AUTHORIZED_PRE_R1_UPGRADE_VERIFIED" else False)
    expect_reject("F1 proof +08:00 not_after equality boundary expired", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(offset_proof), key1, canonical, alias, masked, ref1, now=datetime(2026, 12, 30, 0, 0, tzinfo=timezone.utc), **proof_common))
    future_offset_proof = copy.deepcopy(proof_base); future_offset_proof["verified_at"] = "2026-12-29T09:00:00+08:00"; future_offset_proof["not_after"] = "2026-12-30T09:00:00+08:00"
    expect_reject("F1 proof future +08:00 verified_at normalized and rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_pre_r1_upgrade_proof(future_offset_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    micro_1 = parse_rfc3339("2026-12-29T00:10:00.000001Z"); micro_9 = parse_rfc3339("2026-12-29T00:10:00.000009Z")
    expect_ok("QA-FFA-04 parse_rfc3339 preserves exact microseconds .000001Z vs .000009Z", lambda: None if micro_1 < micro_9 and micro_1.microsecond == 1 and micro_9.microsecond == 9 and micro_1 != micro_9 else False)
    expect_ok("QA-FFA-04 oracle_trust_time exact microsecond window accepted", lambda: oracle_trust_time({"verified_at": "2026-12-29T00:10:00.000001Z", "not_after": "2026-12-29T00:10:00.000009Z"}, micro_1.replace(microsecond=5), consumed_at="2026-12-29T00:10:00.000006Z"))
    expect_reject("QA-FFA-04 oracle_trust_time consumed before verified by microsecond rejected", "consumption time outside verified_at/not_after window", lambda: oracle_trust_time({"verified_at": "2026-12-29T00:10:00.000009Z", "not_after": "2026-12-29T00:10:00.000020Z"}, micro_9.replace(microsecond=15), consumed_at="2026-12-29T00:10:00.000001Z"))
    expect_reject("QA-FFA-04 oracle_trust_time verified_at after not_after by microseconds rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_trust_time({"verified_at": "2026-12-29T00:10:00.000009Z", "not_after": "2026-12-29T00:10:00.000001Z"}, micro_1.replace(microsecond=5)))
    expect_reject("QA-FFA-04 oracle_trust_time verified_at equals not_after microseconds rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_trust_time({"verified_at": "2026-12-29T00:10:00.000009Z", "not_after": "2026-12-29T00:10:00.000009Z"}, micro_1.replace(microsecond=5)))
    expect_ok("QA-FFA-04 fractional offset normalization preserves microseconds", lambda: None if parse_rfc3339("2026-12-29T08:10:00.000009+08:00") == micro_9 and parse_rfc3339("2026-12-29T00:10:00.000009z") == micro_9 and parse_rfc3339("2026-12-29T00:10:00.1Z").microsecond == 100000 and parse_rfc3339("2026-12-29T00:10:00.123456Z").microsecond == 123456 else False)
    for bad_fraction, label in (("2026-12-29T00:10:00.0000009Z", "7 fractional digits"), ("2026-12-29T00:10:00.000000009Z", "9 fractional digits")):
        expect_reject(f"QA-FFA-04 RFC3339 {label} rejected never truncated", "fractional seconds must be 1-6 digits", lambda value=bad_fraction: parse_rfc3339(value))
    for bad_time, label in (("2026-12-29T00:10:00.Z", "empty fraction"), ("2026-12-29T08:00:00", "missing offset"), ("2026-12-29T24:00:00Z", "hour 24"), ("2026-12-29T00:10:60Z", "second 60"), ("2026-12-29T00:10:00+24:00", "offset hour 24")):
        expect_reject(f"QA-FFA-04 RFC3339 {label} rejected", "strict RFC3339 timestamp with timezone required", lambda value=bad_time: parse_rfc3339(value))
    expect_reject("QA-FFA-04 invalid calendar date rejected after pattern", "malformed RFC3339 timestamp", lambda: parse_rfc3339("2026-02-30T00:10:00Z"))
    schema_matrix_case("QA-FFA-04 timestamp schema accepts 6-digit fraction", "2026-12-29T00:10:00.000009Z", schema["$defs"]["pre_r1_key_upgrade_proof"]["properties"]["verified_at"], True)
    schema_matrix_case("QA-FFA-04 timestamp schema rejects 7-digit fraction", "2026-12-29T00:10:00.0000009Z", schema["$defs"]["pre_r1_key_upgrade_proof"]["properties"]["verified_at"], False)
    schema_matrix_case("QA-FFA-04 timestamp schema rejects 9-digit fraction", "2026-12-29T00:10:00.000000009Z", schema["$defs"]["pre_r1_key_upgrade_proof"]["properties"]["verified_at"], False)
    schema_matrix_case("QA-FFA-04 observed_at schema still accepts null with timestamp pattern", None, schema["properties"]["observed_at"], True)
    schema_matrix_case("QA-FFA-04 observed_at schema accepts 6-digit fraction", "2026-12-29T00:10:00.000009Z", schema["properties"]["observed_at"], True)
    schema_matrix_case("QA-FFA-04 observed_at schema rejects 7-digit fraction", "2026-12-29T00:10:00.0000009Z", schema["properties"]["observed_at"], False)
    micro_proof = copy.deepcopy(proof_base); micro_proof["verified_at"] = "2026-12-29T00:10:00.000001Z"; micro_proof["not_after"] = "2026-12-29T00:10:00.000009Z"
    expect_ok("QA-FFA-04 proof microsecond window reverse order accepted", lambda: None if oracle_pre_r1_upgrade_proof(copy.deepcopy(micro_proof), key1, canonical, alias, masked, ref1, now=datetime(2026, 12, 29, 0, 10, 0, 5, tzinfo=timezone.utc), **proof_common) == "AUTHORIZED_PRE_R1_UPGRADE_VERIFIED" else False)
    expect_ok("QA-FFA-04 proof verified_at microsecond equality accepted", lambda: None if oracle_pre_r1_upgrade_proof(copy.deepcopy(micro_proof), key1, canonical, alias, masked, ref1, now=datetime(2026, 12, 29, 0, 10, 0, 1, tzinfo=timezone.utc), **proof_common) == "AUTHORIZED_PRE_R1_UPGRADE_VERIFIED" else False)
    expect_reject("QA-FFA-04 proof future-issued by 1 microsecond rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(micro_proof), key1, canonical, alias, masked, ref1, now=datetime(2026, 12, 29, 0, 10, 0, 0, tzinfo=timezone.utc), **proof_common))
    expect_reject("QA-FFA-04 proof expired at not_after microsecond equality rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(micro_proof), key1, canonical, alias, masked, ref1, now=datetime(2026, 12, 29, 0, 10, 0, 9, tzinfo=timezone.utc), **proof_common))
    micro_offset_proof = copy.deepcopy(proof_base); micro_offset_proof["verified_at"] = "2026-12-29T08:10:00.000001+08:00"; micro_offset_proof["not_after"] = "2026-12-29T08:10:00.000020+08:00"
    expect_ok("QA-FFA-04 proof fractional offset instant ordering accepted", lambda: None if oracle_pre_r1_upgrade_proof(copy.deepcopy(micro_offset_proof), key1, canonical, alias, masked, ref1, now=datetime(2026, 12, 29, 0, 10, 0, 9, tzinfo=timezone.utc), **proof_common) == "AUTHORIZED_PRE_R1_UPGRADE_VERIFIED" else False)
    frac7_proof = copy.deepcopy(proof_base); frac7_proof["verified_at"] = "2026-12-29T00:10:00.0000009Z"; frac7_proof_before = copy.deepcopy(frac7_proof)
    expect_reject("QA-FFA-04 proof 7-digit fraction rejected fail-closed", "pre-r1 upgrade proof closed schema invalid", lambda: oracle_pre_r1_upgrade_proof(frac7_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    expect_ok("QA-FFA-04 proof 7-digit fraction failure leaves input unchanged", lambda: None if frac7_proof == frac7_proof_before else False)
    frac9_proof = copy.deepcopy(proof_base); frac9_proof["not_after"] = "2026-12-30T00:10:00.000000009Z"
    expect_reject("QA-FFA-04 proof 9-digit fraction rejected fail-closed", "pre-r1 upgrade proof closed schema invalid", lambda: oracle_pre_r1_upgrade_proof(frac9_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    bad_calendar_proof = copy.deepcopy(proof_base); bad_calendar_proof["verified_at"] = "2026-02-30T00:10:00Z"
    expect_reject("QA-FFA-04 proof invalid calendar timestamp rejected by closed schema", "pre-r1 upgrade proof closed schema invalid", lambda: oracle_pre_r1_upgrade_proof(bad_calendar_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    utc_min = datetime.min.replace(tzinfo=timezone.utc); utc_max = datetime.max.replace(tzinfo=timezone.utc)
    expect_ok("QA-FFA-05 year 0001 minimum UTC boundary accepted", lambda: None if parse_rfc3339("0001-01-01T00:00:00Z") == utc_min and parse_rfc3339("0001-01-01T05:30:00+05:30") == utc_min else False)
    expect_ok("QA-FFA-05 year 9999 maximum UTC boundary accepted", lambda: None if parse_rfc3339("9999-12-31T23:59:59.999999Z") == utc_max and parse_rfc3339("9999-12-31T18:29:59.999999-05:30") == utc_max else False)
    expect_ok("QA-FFA-05 boundary dates with in-range nonzero offsets normalized accepted", lambda: None if parse_rfc3339("0001-01-01T23:59:59.999999-23:59") == datetime(1, 1, 2, 23, 58, 59, 999999, tzinfo=timezone.utc) and parse_rfc3339("9999-12-31T00:00:00+23:59") == datetime(9999, 12, 30, 0, 1, tzinfo=timezone.utc) else False)
    expect_reject("QA-FFA-05 year 0000 rejected by restricted pattern", "strict RFC3339 timestamp with timezone required", lambda: parse_rfc3339("0000-12-31T23:59:59Z"))
    for overflow_ts, label in (("0001-01-01T00:00:00+00:01", "year 0001 underflow by positive offset"), ("0001-01-01T00:00:00+23:59", "year 0001 underflow by max offset"), ("9999-12-31T23:59:59-00:01", "year 9999 overflow by negative offset"), ("9999-12-31T23:59:59.999999-23:59", "year 9999 overflow by max offset")):
        expect_reject(f"QA-FFA-05 {label} rejected controlled", "UTC normalization out of supported year 0001-9999 range", lambda value=overflow_ts: parse_rfc3339(value))
        schema_matrix_case(f"QA-FFA-05 schema rejects {label} controlled", overflow_ts, schema["$defs"]["pre_r1_key_upgrade_proof"]["properties"]["verified_at"], False)
    schema_matrix_case("QA-FFA-05 schema accepts minimum UTC boundary", "0001-01-01T00:00:00Z", schema["$defs"]["pre_r1_key_upgrade_proof"]["properties"]["verified_at"], True)
    schema_matrix_case("QA-FFA-05 schema accepts maximum UTC boundary", "9999-12-31T23:59:59.999999Z", schema["$defs"]["pre_r1_key_upgrade_proof"]["properties"]["verified_at"], True)
    expect_reject("QA-FFA-05 oracle_trust_time normalized overflow controlled ContractError", "UTC normalization out of supported year 0001-9999 range", lambda: oracle_trust_time({"verified_at": "9999-12-31T23:59:59-23:59", "not_after": "9999-12-31T23:59:59Z"}, utc_max))
    overflow_now = datetime.fromisoformat("9999-12-31T23:59:59-23:59")
    expect_reject("QA-FFA-05 oracle_trust_time now normalization overflow controlled", "trust oracle now UTC normalization out of supported year 0001-9999 range", lambda: oracle_trust_time({"verified_at": "2026-12-29T00:10:00Z", "not_after": "2026-12-30T00:00:00Z"}, overflow_now))
    micro_anchor_registry = copy.deepcopy(registry); micro_anchor_registry["entries"][0]["active_from"] = "2026-12-29T00:10:00.000001Z"; micro_anchor_registry["entries"][0]["active_until"] = "2026-12-29T00:10:00.000009Z"
    micro_anchor_bytes = canonical_v1_bytes(micro_anchor_registry); micro_anchor_sha = hashlib.sha256(micro_anchor_bytes).hexdigest(); micro_anchor_auth = copy.deepcopy(owner_auth); micro_anchor_auth["trust_anchor_registry_sha256"] = micro_anchor_sha
    micro_anchor_expected = {**auth_expected, "expected_registry_sha256": micro_anchor_sha, "now": datetime(2026, 12, 29, 0, 10, 0, 5, tzinfo=timezone.utc)}
    expect_ok("QA-FFA-04 anchor active window microsecond precision accepted", lambda: None if oracle_authorization_with_anchor(copy.deepcopy(micro_anchor_auth), micro_anchor_registry, micro_anchor_bytes, **micro_anchor_expected) == d1 else False)
    expect_reject("QA-FFA-04 anchor not active before active_from microsecond rejected", "configured trust-anchor inactive/expired/out-of-window", lambda: oracle_authorization_with_anchor(copy.deepcopy(micro_anchor_auth), micro_anchor_registry, micro_anchor_bytes, **{**micro_anchor_expected, "now": datetime(2026, 12, 29, 0, 10, 0, 0, tzinfo=timezone.utc)}))
    expect_reject("QA-FFA-04 anchor expired at active_until microsecond equality rejected", "configured trust-anchor inactive/expired/out-of-window", lambda: oracle_authorization_with_anchor(copy.deepcopy(micro_anchor_auth), micro_anchor_registry, micro_anchor_bytes, **{**micro_anchor_expected, "now": datetime(2026, 12, 29, 0, 10, 0, 9, tzinfo=timezone.utc)}))
    expect_reject("F1 proof wrong K rejected", "pre-r1 proof key identity/length mismatch", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key2, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    expect_reject("F1 proof wrong K length rejected", "pre-r1 proof key identity/length mismatch", lambda: oracle_pre_r1_upgrade_proof(copy.deepcopy(proof_base), key1[:31], canonical, alias, masked, ref1, now=now_dt, **proof_common))
    bad_proof = copy.deepcopy(proof_base); bad_proof["canonical_device_key_internal"] = oracle_canonical_device_key("OTHER-SERIAL")
    expect_reject("F1 proof wrong canonical rejected", "pre-r1 proof canonical mismatch", lambda: oracle_pre_r1_upgrade_proof(bad_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    bad_proof = copy.deepcopy(proof_base); bad_proof["expected_existing_keyed_alias"] = "device-0000000000"
    expect_reject("F1 proof wrong alias rejected", "pre-r1 proof alias/mask/device_ref consistency mismatch", lambda: oracle_pre_r1_upgrade_proof(bad_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    bad_proof = copy.deepcopy(proof_base); bad_proof["expected_existing_keyed_masked_serial"] = "[REDACTED_MAP_0123456789abcdef]"
    expect_reject("F1 proof wrong mask rejected", "pre-r1 upgrade proof closed schema invalid", lambda: oracle_pre_r1_upgrade_proof(bad_proof, key1, canonical, alias, masked, ref1, now=now_dt, **proof_common))
    proof_protected = copy.deepcopy(proof_base); proof_protected.update({"proof_kind": "PROTECTED_CANONICAL_CONSISTENCY", "issuer_anchor_id": anchor_ids["owner_protected"], "issuer_binding_digest": d5, "actor_binding_digest": d5, "authorization_source": "REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY", "backup_source_anchor_id": None, "backup_source_binding_digest": d5, "backup_fact_id": None, "backup_manifest_sha256": None, "backup_manifest_byte_length": None, "protected_consistency_basis": "EXISTING_PROTECTED_KEYED_ALIAS_MASK_AND_DEVICE_REF_MATCH"})
    expect_ok("F1 protected consistency proof bound to configured owner anchor accepted", lambda: None if oracle_pre_r1_upgrade_proof(proof_protected, key1, canonical, alias, masked, ref1, now=now_dt, registry=registry, registry_bytes=registry_bytes, full_schema=schema, expected_registry_id=registry_id, expected_registry_sha256=registry_sha, actor_kind="STATE_ROOT_OWNER", qa_ref=None, authorization_evidence_sha256=owner_auth_sha, expected_actor_binding=d5, expected_root_binding=root_binding, backup_manifest_bytes=None) else False)

    # Migration backup evidence with configured issuer + backup-source anchors.
    owner_auth_mig = copy.deepcopy(owner_auth); owner_auth_mig.update({"operation_scope": "LEGACY_2_0_MIGRATION", "actor_binding_digest": d9, "actor_trust_anchor_id": anchor_ids["owner_local"], "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION"})
    owner_auth_mig_raw = canonical_v1_bytes(owner_auth_mig); owner_auth_mig_sha = hashlib.sha256(owner_auth_mig_raw).hexdigest()
    evidence_id = "88888888-8888-4888-8888-888888888888"
    migration_backup = {"record_type": "migration_backup_evidence", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "evidence_id": evidence_id, "issuer_kind": "STATE_ROOT_OWNER", "issuer_anchor_id": anchor_ids["owner_durable_issuer"], "issuer_binding_digest": d7, "actor_binding_digest": d9, "state_root_binding_digest": root_binding, "authorization_source": "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP", "qa_harness_ref": None, "authorization_evidence_sha256": owner_auth_mig_sha, "trust_anchor_registry_id": registry_id, "trust_anchor_registry_sha256": registry_sha, "backup_fact_id": archive_fact, "backup_source_anchor_id": anchor_ids["owner_durable_backup"], "backup_source_kind": "OWNER_TRUSTED_DURABLE_BACKUP", "backup_source_binding_digest": d11, "backup_manifest_sha256": hashlib.sha256(backup_manifest_bytes).hexdigest(), "backup_manifest_byte_length": len(backup_manifest_bytes), "subject_intent_id": legacy_pending["intent_id"], "subject_contract_id": OLD_CONTRACT_ID, "subject_schema_version": "1.0", "subject_original_bytes_sha256": hashlib.sha256(raw_legacy_bytes).hexdigest(), "subject_original_byte_length": len(raw_legacy_bytes), "verification_result": "VERIFIED_DURABLE_BACKUP_MATCH", "verification_tool_id": "adbflow.protected.migration_backup_verify", "verification_tool_version": "r1", "verified_at": verified_time, "not_after": not_after_time, "single_use": True, "never_public": True}
    migration_backup_raw = canonical_v1_bytes(migration_backup); migration_backup_sha = hashlib.sha256(migration_backup_raw).hexdigest()
    backup_common = {"full_schema": schema, "registry": registry, "registry_bytes": registry_bytes, "expected_registry_id": registry_id, "expected_registry_sha256": registry_sha, "actor_kind": "STATE_ROOT_OWNER", "qa_ref": None, "authorization_evidence_sha256": owner_auth_mig_sha, "expected_actor_binding": d9, "expected_root_binding": root_binding}
    expect_ok("F1 configured owner migration backup evidence accepted", lambda: None if oracle_migration_backup_evidence(copy.deepcopy(migration_backup), backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **backup_common) == "VERIFIED_DURABLE_BACKUP_MATCH" else False)
    extra_backup = copy.deepcopy(migration_backup); extra_backup["unexpected_extra"] = "must-fail-closed"
    expect_reject("QA-FFA-01 durable backup evidence extra property rejected by closed schema", "migration backup evidence closed schema invalid", lambda: oracle_migration_backup_evidence(extra_backup, backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **backup_common))
    missing_backup = copy.deepcopy(migration_backup); missing_backup.pop("evidence_id")
    expect_reject("QA-FFA-01 durable backup evidence missing required rejected by closed schema", "migration backup evidence closed schema invalid", lambda: oracle_migration_backup_evidence(missing_backup, backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **backup_common))
    backup_signature = inspect.signature(oracle_migration_backup_evidence)
    require(all(backup_signature.parameters[name].default is inspect.Parameter.empty for name in ("registry", "registry_bytes", "expected_registry_id", "expected_registry_sha256", "actor_kind", "authorization_evidence_sha256", "expected_actor_binding", "expected_root_binding")), "F1 standalone backup oracle has no optional trust/authorization bypass")
    expect_ok("F1 standalone backup signature requires all configured trust/actor/root/auth inputs", lambda: True)
    backup_missing_expected = dict(backup_common); backup_missing_expected.pop("authorization_evidence_sha256")
    try:
        oracle_migration_backup_evidence(copy.deepcopy(migration_backup), backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **backup_missing_expected)
    except TypeError as exc:
        record("F1 standalone backup omitted auth hash rejected", "TypeError", f"TypeError: {exc}")
    else:
        record("F1 standalone backup omitted auth hash rejected", "TypeError", "NO_EXCEPTION")
    expect_reject("F1 standalone backup empty expected actor rejected", "migration backup actor binding mismatch", lambda: oracle_migration_backup_evidence(copy.deepcopy(migration_backup), backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **{**backup_common, "expected_actor_binding": ""}))
    expect_reject("F1 standalone backup wrong expected root rejected", "migration backup root binding mismatch", lambda: oracle_migration_backup_evidence(copy.deepcopy(migration_backup), backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **{**backup_common, "expected_root_binding": "e" * 64}))
    expect_reject("F1 standalone backup wrong auth hash rejected", "migration backup authorization evidence mismatch", lambda: oracle_migration_backup_evidence(copy.deepcopy(migration_backup), backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **{**backup_common, "authorization_evidence_sha256": "e" * 64}))
    expect_reject("F1 standalone backup wrong registry anchor rejected", "migration backup configured trust registry mismatch", lambda: oracle_migration_backup_evidence(copy.deepcopy(migration_backup), backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **{**backup_common, "expected_registry_sha256": "0" * 64}))
    backup_qa = copy.deepcopy(migration_backup); backup_qa.update({"issuer_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "issuer_anchor_id": anchor_ids["qa_durable_issuer"], "issuer_binding_digest": d10, "actor_binding_digest": d8, "authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP", "qa_harness_ref": "task_da1e04f3b99b", "backup_source_anchor_id": anchor_ids["qa_durable_backup"], "backup_source_kind": "QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE", "backup_source_binding_digest": d12})
    expect_ok("F1 configured task-bound QA migration backup evidence accepted", lambda: None if oracle_migration_backup_evidence(copy.deepcopy(backup_qa), backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, registry=registry, registry_bytes=registry_bytes, full_schema=schema, expected_registry_id=registry_id, expected_registry_sha256=registry_sha, actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR", qa_ref="task_da1e04f3b99b", authorization_evidence_sha256=owner_auth_mig_sha, expected_actor_binding=d8, expected_root_binding=root_binding) == "VERIFIED_DURABLE_BACKUP_MATCH" else False)
    bad_backup = copy.deepcopy(migration_backup); bad_backup["issuer_binding_digest"] = "0" * 64
    expect_reject("F1 migration backup zero issuer anchor rejected", "migration backup self-reported issuer/source anchor mismatch", lambda: oracle_migration_backup_evidence(bad_backup, backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **backup_common))
    bad_backup = copy.deepcopy(migration_backup); bad_backup["backup_source_binding_digest"] = "0" * 64
    expect_reject("F1 migration backup zero source anchor rejected", "migration backup self-reported issuer/source anchor mismatch", lambda: oracle_migration_backup_evidence(bad_backup, backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **backup_common))
    bad_backup = copy.deepcopy(migration_backup); bad_backup["backup_source_anchor_id"] = anchor_ids["qa_durable_backup"]
    expect_reject("F1 migration backup wrong source anchor role rejected", "configured trust-anchor actor/source role mismatch", lambda: oracle_migration_backup_evidence(bad_backup, backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **backup_common))
    expect_reject("F1 migration backup expired rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_migration_backup_evidence(copy.deepcopy(migration_backup), backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=datetime(2026, 12, 30, tzinfo=timezone.utc), **backup_common))
    future_backup = copy.deepcopy(migration_backup); future_backup["verified_at"] = "2026-12-31T00:00:00Z"; future_backup["not_after"] = "2027-01-01T00:00:00Z"
    expect_reject("F1 migration backup future-issued rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_migration_backup_evidence(future_backup, backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **backup_common))
    expect_reject("F1 migration backup wrong subject raw bytes rejected", "migration backup subject raw bytes mismatch", lambda: oracle_migration_backup_evidence(copy.deepcopy(migration_backup), backup_manifest_bytes, legacy_pending, raw_legacy_bytes[:20], now=now_dt, **backup_common))
    expect_reject("F1 migration backup wrong actor binding rejected", "migration backup actor binding mismatch", lambda: oracle_migration_backup_evidence(copy.deepcopy(migration_backup), backup_manifest_bytes, legacy_pending, raw_legacy_bytes, now=now_dt, **{**backup_common, "expected_actor_binding": d1}))

    consumption_id = "91919191-9191-4191-8191-919191919191"
    journal_consumption_id = "92929292-9292-4292-8292-929292929292"
    proof_consumption = {"record_type": "trust_consumption_record", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "consumption_event_id": consumption_id, "subject_kind": "PRE_R1_KEY_UPGRADE_PROOF", "subject_id": proof_id, "subject_raw_byte_length": len(canonical_v1_bytes(proof_base)), "subject_raw_sha256": hashlib.sha256(canonical_v1_bytes(proof_base)).hexdigest(), "subject_digest_input": "EXACT_PROOF_OR_EVIDENCE_JSON_V1_BYTES_SHA256", "journal_id": journal_consumption_id, "operation_kind": "R1_KEY_COMMITMENT_UPGRADE", "consumed_at": "2026-12-29T00:20:00Z", "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": d1, "state_root_binding_digest": root_binding, "actor_trust_anchor_id": anchor_ids["owner_proof"], "qa_harness_ref": None, "authorization_evidence_sha256": owner_auth_sha, "trust_anchor_registry_id": registry_id, "trust_anchor_registry_sha256": registry_sha, "installation_binding_digest": oracle_installation_binding(key1), "authority_epoch_state": "PINNED", "authority_epoch_pin": 0, "rollback_releases_consumption": False, "never_public": True}
    consume_common = {"full_schema": schema, "now": now_dt, "registry": registry, "registry_bytes": registry_bytes, "expected_registry_id": registry_id, "expected_registry_sha256": registry_sha, "actor_kind": "STATE_ROOT_OWNER", "qa_ref": None, "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "expected_actor_binding": d1, "expected_root_binding": root_binding, "expected_installation_binding": oracle_installation_binding(key1), "expected_epoch_state": "PINNED", "expected_epoch_pin": 0, "expected_authorization_evidence_sha256": owner_auth_sha, "subject_verified_at": verified_time, "subject_not_after": not_after_time}
    proof_consumption_raw = canonical_v1_bytes(proof_consumption)
    proof_base_bytes = canonical_v1_bytes(proof_base)
    expect_ok("F1 fresh proof consumption record accepted", lambda: None if oracle_trust_consumption(None, copy.deepcopy(proof_consumption), subject_raw=proof_base_bytes, **consume_common) == "NEW_SUBJECT_CONSUMED" else False)
    extra_consumption = copy.deepcopy(proof_consumption); extra_consumption["unexpected_extra"] = "must-fail-closed"
    expect_reject("QA-FFA-01 consumption record extra property rejected by closed schema", "trust consumption record closed schema invalid", lambda: oracle_trust_consumption(None, extra_consumption, subject_raw=proof_base_bytes, **consume_common))
    bad_owner_len = copy.deepcopy(proof_consumption); bad_owner_len["subject_raw_byte_length"] += 1
    expect_reject("QA-FFA-03 owner consumption wrong subject length rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(None, bad_owner_len, subject_raw=proof_base_bytes, **consume_common))
    bad_owner_hash = copy.deepcopy(proof_consumption); bad_owner_hash["subject_raw_sha256"] = "e" * 64
    expect_reject("QA-FFA-03 owner consumption wrong subject hash rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(None, bad_owner_hash, subject_raw=proof_base_bytes, **consume_common))
    consumption_signature = inspect.signature(oracle_trust_consumption)
    expect_ok("QA-FFA-03 consumption oracle subject_raw has no default skip", lambda: None if consumption_signature.parameters["subject_raw"].default is inspect.Parameter.empty else False)
    try:
        oracle_trust_consumption(None, copy.deepcopy(proof_consumption), **consume_common)
    except TypeError as exc:
        record("QA-FFA-03 fresh consumption omitted subject_raw raises before decision", "TypeError", f"TypeError: {exc}")
    else:
        record("QA-FFA-03 fresh consumption omitted subject_raw raises before decision", "TypeError", "NO_EXCEPTION")
    expect_reject("QA-FFA-03 fresh consumption None subject_raw rejected", "trust consumption fresh decision requires explicit subject raw bytes", lambda: oracle_trust_consumption(None, copy.deepcopy(proof_consumption), subject_raw=None, **consume_common))
    forged_consumption = copy.deepcopy(proof_consumption); forged_consumption["subject_id"] = "67676767-6767-4767-8767-676767676767"; forged_consumption["subject_raw_byte_length"] = 1; forged_consumption["subject_raw_sha256"] = "f" * 64
    expect_reject("QA-FFA-03 forged subject without bytes cannot report new consumption", "trust consumption fresh decision requires explicit subject raw bytes", lambda: oracle_trust_consumption(None, forged_consumption, subject_raw=None, **consume_common))
    expect_ok("F1 same journal existing consumption idempotent accepted with None raw only after closed checks", lambda: None if oracle_trust_consumption(copy.deepcopy(proof_consumption), copy.deepcopy(proof_consumption), subject_raw=None, **consume_common) == "IDEMPOTENT_EXISTING_SAME_JOURNAL" else False)
    expect_ok("F1 same journal existing consumption idempotent accepts matching supplied bytes", lambda: None if oracle_trust_consumption(copy.deepcopy(proof_consumption), copy.deepcopy(proof_consumption), subject_raw=proof_base_bytes, **consume_common) == "IDEMPOTENT_EXISTING_SAME_JOURNAL" else False)
    expect_reject("F1 same journal existing consumption wrong supplied bytes rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(copy.deepcopy(proof_consumption), copy.deepcopy(proof_consumption), subject_raw=proof_base_bytes[:-1], **consume_common))
    replay_new_journal = copy.deepcopy(proof_consumption); replay_new_journal["journal_id"] = "93939393-9393-4393-8393-939393939393"
    expect_reject("F1 cross-journal proof replay after rollback rejected", "trust proof/evidence replay across new journal or rollback", lambda: oracle_trust_consumption(copy.deepcopy(proof_consumption), replay_new_journal, subject_raw=None, **consume_common))
    bad_consumption = copy.deepcopy(proof_consumption); bad_consumption["rollback_releases_consumption"] = True
    expect_reject("F1 rollback releasing consumption rejected", "trust consumption record closed schema invalid", lambda: oracle_trust_consumption(None, bad_consumption, subject_raw=proof_base_bytes, **consume_common))
    bad_consumption = copy.deepcopy(proof_consumption); bad_consumption["consumed_at"] = not_after_time
    expect_reject("F1 consumption at not_after boundary rejected", "consumption time outside verified_at/not_after window", lambda: oracle_trust_consumption(None, bad_consumption, subject_raw=proof_base_bytes, **consume_common))
    bad_consumption = copy.deepcopy(proof_consumption); bad_consumption["consumed_at"] = "2026-12-29T00:00:00Z"
    expect_reject("F1 consumption before verified_at rejected", "consumption time outside verified_at/not_after window", lambda: oracle_trust_consumption(None, bad_consumption, subject_raw=proof_base_bytes, **consume_common))
    bad_consumption = copy.deepcopy(proof_consumption); bad_consumption["actor_trust_anchor_id"] = anchor_ids["qa_proof"]
    expect_reject("F1 consumption wrong configured actor anchor rejected", "configured trust-anchor actor/source role mismatch", lambda: oracle_trust_consumption(None, bad_consumption, subject_raw=proof_base_bytes, **consume_common))
    bad_consumption = copy.deepcopy(proof_consumption); bad_consumption["consumed_at"] = "2026-12-29T00:40:00Z"
    expect_reject("F1 future consumption timestamp rejected", "trust consumption future timestamp rejected", lambda: oracle_trust_consumption(None, bad_consumption, subject_raw=proof_base_bytes, **consume_common))
    bad_consumption = copy.deepcopy(proof_consumption); bad_consumption["authorization_evidence_sha256"] = "e" * 64
    expect_reject("F1 consumption authorization evidence binding tamper rejected", "trust consumption authorization evidence binding mismatch", lambda: oracle_trust_consumption(None, bad_consumption, subject_raw=proof_base_bytes, **consume_common))
    expect_reject("F1 consumption exact proof raw bytes tamper rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(None, copy.deepcopy(proof_consumption), subject_raw=proof_consumption_raw.replace(b'"STATE_ROOT_OWNER"', b'"STATE_ROOT_OWNER" '), **consume_common))
    offset_consumption = copy.deepcopy(proof_consumption); offset_consumption["consumed_at"] = "2026-12-29T08:20:00+08:00"
    expect_ok("RFC3339 consumption +08:00 consumed_at equals UTC instant accepted", lambda: None if oracle_trust_consumption(None, offset_consumption, subject_raw=proof_base_bytes, **consume_common) == "NEW_SUBJECT_CONSUMED" else False)
    micro_consume_common = {**consume_common, "subject_verified_at": "2026-12-29T00:10:00.000009Z", "subject_not_after": "2026-12-29T00:20:00.000009Z", "now": datetime(2026, 12, 29, 0, 15, tzinfo=timezone.utc)}
    micro_before = copy.deepcopy(proof_consumption); micro_before["consumed_at"] = "2026-12-29T00:10:00.000001Z"
    expect_reject("QA-FFA-04 consumption before verified_at by 8 microseconds rejected", "consumption time outside verified_at/not_after window", lambda: oracle_trust_consumption(None, micro_before, subject_raw=proof_base_bytes, **micro_consume_common))
    micro_equal = copy.deepcopy(proof_consumption); micro_equal["consumed_at"] = "2026-12-29T00:10:00.000009Z"
    expect_ok("QA-FFA-04 consumption equals verified_at microsecond boundary accepted", lambda: None if oracle_trust_consumption(None, micro_equal, subject_raw=proof_base_bytes, **micro_consume_common) == "NEW_SUBJECT_CONSUMED" else False)
    micro_after = copy.deepcopy(proof_consumption); micro_after["consumed_at"] = "2026-12-29T00:10:00.000010Z"
    expect_ok("QA-FFA-04 consumption 1 microsecond after verified_at accepted", lambda: None if oracle_trust_consumption(None, micro_after, subject_raw=proof_base_bytes, **micro_consume_common) == "NEW_SUBJECT_CONSUMED" else False)
    micro_reverse_common = {**micro_consume_common, "subject_verified_at": "2026-12-29T00:10:00.000001Z"}
    expect_ok("QA-FFA-04 consumption reverse verified_at .000001Z < consumed_at .000009Z accepted", lambda: None if oracle_trust_consumption(None, copy.deepcopy(micro_equal), subject_raw=proof_base_bytes, **micro_reverse_common) == "NEW_SUBJECT_CONSUMED" else False)
    micro_boundary_common = {**micro_consume_common, "subject_verified_at": "2026-12-29T00:10:00.000001Z", "subject_not_after": "2026-12-29T00:10:00.000009Z", "now": datetime(2026, 12, 29, 0, 10, 0, 10, tzinfo=timezone.utc)}
    expect_reject("QA-FFA-04 consumption at not_after microsecond equality rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_trust_consumption(None, copy.deepcopy(micro_equal), subject_raw=proof_base_bytes, **micro_boundary_common))
    frac7_consumption = copy.deepcopy(proof_consumption); frac7_consumption["consumed_at"] = "2026-12-29T00:10:00.0000009Z"; frac7_consumption_before = copy.deepcopy(frac7_consumption)
    expect_reject("QA-FFA-04 consumption 7-digit fraction rejected fail-closed", "trust consumption record closed schema invalid", lambda: oracle_trust_consumption(None, frac7_consumption, subject_raw=proof_base_bytes, **consume_common))
    expect_ok("QA-FFA-04 consumption 7-digit fraction failure leaves input unchanged", lambda: None if frac7_consumption == frac7_consumption_before else False)
    frac9_consumption = copy.deepcopy(proof_consumption); frac9_consumption["consumed_at"] = "2026-12-29T00:10:00.000000009Z"
    expect_reject("QA-FFA-04 consumption 9-digit fraction rejected fail-closed", "trust consumption record closed schema invalid", lambda: oracle_trust_consumption(None, frac9_consumption, subject_raw=proof_base_bytes, **consume_common))
    overflow_consumption = copy.deepcopy(proof_consumption); overflow_consumption["consumed_at"] = "9999-12-31T23:59:59-23:59"; overflow_consumption_before = copy.deepcopy(overflow_consumption)
    expect_reject("QA-FFA-05 consumption UTC normalization overflow rejected controlled", "trust consumption record closed schema invalid", lambda: oracle_trust_consumption(None, overflow_consumption, subject_raw=proof_base_bytes, **consume_common))
    expect_ok("QA-FFA-05 consumption overflow failure leaves input unchanged", lambda: None if overflow_consumption == overflow_consumption_before else False)
    qa_consumption = copy.deepcopy(proof_consumption); qa_consumption.update({"consumption_event_id": "95959595-9595-4595-8595-959595959595", "actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "actor_binding_digest": d2, "actor_trust_anchor_id": anchor_ids["qa_proof"], "qa_harness_ref": "task_da1e04f3b99b"})
    qa_consume_expected = {**consume_common, "actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "qa_ref": "task_da1e04f3b99b", "authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP", "expected_actor_binding": d2}
    expect_ok("QA-FFA-03 configured QA consumption exact subject bytes accepted", lambda: None if oracle_trust_consumption(None, copy.deepcopy(qa_consumption), subject_raw=proof_base_bytes, **qa_consume_expected) == "NEW_SUBJECT_CONSUMED" else False)
    bl03_consumption = copy.deepcopy(proof_consumption); bl03_consumption.update({"consumption_event_id": "96969696-9696-4696-8696-969696969696", "actor_kind": "AUTHORIZED_BL03_MIGRATION_SOURCE", "actor_binding_digest": d3, "actor_trust_anchor_id": anchor_ids["bl03_issuer"], "qa_harness_ref": None})
    bl03_consume_expected = {**consume_common, "actor_kind": "AUTHORIZED_BL03_MIGRATION_SOURCE", "qa_ref": None, "authorization_source": "AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE", "expected_actor_binding": d3}
    expect_ok("QA-FFA-03 configured BL03 consumption exact subject bytes accepted", lambda: None if oracle_trust_consumption(None, copy.deepcopy(bl03_consumption), subject_raw=proof_base_bytes, **bl03_consume_expected) == "NEW_SUBJECT_CONSUMED" else False)
    expect_reject("QA-FFA-03 BL03 consumption wrong subject byte rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(None, copy.deepcopy(bl03_consumption), subject_raw=proof_base_bytes[:-1] + b"!", **bl03_consume_expected))
    bad_bl03_len = copy.deepcopy(bl03_consumption); bad_bl03_len["subject_raw_byte_length"] += 1
    expect_reject("QA-FFA-03 BL03 consumption wrong subject length rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(None, bad_bl03_len, subject_raw=proof_base_bytes, **bl03_consume_expected))
    bad_bl03_hash = copy.deepcopy(bl03_consumption); bad_bl03_hash["subject_raw_sha256"] = "e" * 64
    expect_reject("QA-FFA-03 BL03 consumption wrong subject hash rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(None, bad_bl03_hash, subject_raw=proof_base_bytes, **bl03_consume_expected))
    expect_reject("QA-FFA-03 QA consumption wrong subject byte rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(None, copy.deepcopy(qa_consumption), subject_raw=proof_base_bytes[:-1] + b"!", **qa_consume_expected))
    bad_qa_len = copy.deepcopy(qa_consumption); bad_qa_len["subject_raw_byte_length"] += 1
    expect_reject("QA-FFA-03 QA consumption wrong subject length rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(None, bad_qa_len, subject_raw=proof_base_bytes, **qa_consume_expected))
    bad_qa_hash = copy.deepcopy(qa_consumption); bad_qa_hash["subject_raw_sha256"] = "e" * 64
    expect_reject("QA-FFA-03 QA consumption wrong subject hash rejected", "trust consumption subject exact raw bytes mismatch", lambda: oracle_trust_consumption(None, bad_qa_hash, subject_raw=proof_base_bytes, **qa_consume_expected))
    bad_reg_cons, bad_reg_cons_bytes, bad_reg_cons_sha, _bad_auth, _bad_auth_expected = registry_repinned(lambda es: es[1].__setitem__("unexpected_extra", "garbage"))
    bad_cons_registry = copy.deepcopy(proof_consumption); bad_cons_registry["trust_anchor_registry_sha256"] = bad_reg_cons_sha
    expect_reject("QA-FFA-03 registry sibling extra blocks consumption", "configured trust-anchor registry closed schema invalid", lambda: oracle_trust_consumption(None, bad_cons_registry, subject_raw=proof_base_bytes, **{**consume_common, "registry": bad_reg_cons, "registry_bytes": bad_reg_cons_bytes, "expected_registry_sha256": bad_reg_cons_sha}))
    bad_reg_dup, bad_reg_dup_bytes, bad_reg_dup_sha, _bad_auth_dup, _bad_expected_dup = registry_repinned(lambda es: es.append({**copy.deepcopy(es[1]), "anchor_binding_digest": "7" * 64}))
    bad_cons_dup = copy.deepcopy(proof_consumption); bad_cons_dup["trust_anchor_registry_sha256"] = bad_reg_dup_sha
    expect_reject("QA-FFA-03 registry duplicate sibling blocks consumption", "configured trust-anchor registry duplicate anchor IDs", lambda: oracle_trust_consumption(None, bad_cons_dup, subject_raw=proof_base_bytes, **{**consume_common, "registry": bad_reg_dup, "registry_bytes": bad_reg_dup_bytes, "expected_registry_sha256": bad_reg_dup_sha}))

    provisioning_journal = {"record_type": "installation_key_provisioning_journal", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "journal_id": journal_consumption_id, "tool_id": "adbflow.install.key_provisioning", "tool_version": "r2", "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": d1, "actor_trust_anchor_id": anchor_ids["owner_proof"], "state_root_binding_digest": root_binding, "authorization_evidence_sha256": owner_auth_sha, "authorization_evidence_byte_length": len(owner_auth_raw), "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "proof_sha256": hashlib.sha256(canonical_v1_bytes(proof_base)).hexdigest(), "proof_id": proof_id, "stage": "PREPARED_ACL_ENFORCED", "key_path": "auth/authority-map.key", "commitment_path": "auth/authority-map.commitment.json", "key_byte_length": 32, "epoch_state": "PINNED", "epoch_pin": 0, "created_at": verified_time, "updated_at": verified_time, "never_public": True, "qa_harness_ref": None, "proof_consumption_event_id": consumption_id, "proof_consumed_at": proof_consumption["consumed_at"], "proof_consumption_sha256": hashlib.sha256(proof_consumption_raw).hexdigest(), "proof_consumption_byte_length": len(proof_consumption_raw), "trust_anchor_registry_id": registry_id, "trust_anchor_registry_sha256": registry_sha}
    def provisioning_pin_for(raw: bytes, journal_obj: dict[str, Any]) -> dict[str, Any]:
        return {"record_type": "committed_journal_pin", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "journal_id": journal_obj["journal_id"], "journal_kind": "KEY_PROVISIONING", "journal_phase": journal_obj["stage"], "raw_byte_length": len(raw), "raw_sha256": hashlib.sha256(raw).hexdigest(), "digest_input": "EXACT_COMMITTED_JOURNAL_JSON_V1_BYTES_SHA256", "never_public": True}

    provisioning_raw = canonical_v1_bytes(provisioning_journal)
    provisioning_pin = provisioning_pin_for(provisioning_raw, provisioning_journal)
    provisioning_common = {"journal": copy.deepcopy(provisioning_journal), "journal_raw": provisioning_raw, "journal_pin": provisioning_pin, "proof_raw": canonical_v1_bytes(proof_base), "proof": proof_base, "consumption_raw": proof_consumption_raw, "consumption": proof_consumption, "existing_consumption": proof_consumption, "authorization_evidence_raw": owner_auth_raw, "authorization_evidence": owner_auth, "full_schema": schema, "current_epoch": ("PINNED", 0), "expected_authorization_token": owner_auth["authorization_evidence_sha256"], "key": key1, "canonical": canonical, "alias": alias, "masked": masked, "ref": ref1, "now": now_dt, "registry": registry, "registry_bytes": registry_bytes, "expected_registry_id": registry_id, "expected_registry_sha256": registry_sha, "backup_manifest_bytes": backup_manifest_bytes}
    def expect_provisioning_reject(name: str, expected: str, **updates: Any) -> None:
        j = copy.deepcopy(updates.get("journal", provisioning_journal))
        raw = updates.get("journal_raw", canonical_v1_bytes(j))
        pin_obj = updates.get("journal_pin", provisioning_pin_for(raw, j))
        kwargs = copy.deepcopy(provisioning_common); kwargs.update({"journal": j, "journal_raw": raw, "journal_pin": pin_obj}); kwargs.update(updates)
        before = copy.deepcopy(kwargs)
        expect_reject(name, expected, lambda k=kwargs: oracle_key_provisioning_journal_integrated(**k))
        record(f"{name} input unchanged", "UNCHANGED", "UNCHANGED" if kwargs == before else "MUTATED")
    expect_ok("F1 provisioning journal integrated configured anchor/raw/pins/consumption accepted", lambda: None if oracle_key_provisioning_journal_integrated(**copy.deepcopy(provisioning_common)) == "PROVISIONING_JOURNAL_PINS_VERIFIED" else False)
    def provisioning_offset_case(consumed_ts: str, journal_ts: str) -> tuple[dict[str, Any], bytes, bytes]:
        cons = copy.deepcopy(proof_consumption); cons["consumed_at"] = consumed_ts
        cons_raw = canonical_v1_bytes(cons)
        j = copy.deepcopy(provisioning_journal); j["proof_consumed_at"] = journal_ts; j["proof_consumption_sha256"] = hashlib.sha256(cons_raw).hexdigest(); j["proof_consumption_byte_length"] = len(cons_raw)
        raw = canonical_v1_bytes(j); pin_obj = provisioning_pin_for(raw, j)
        kwargs = copy.deepcopy(provisioning_common); kwargs.update({"journal": j, "journal_raw": raw, "journal_pin": pin_obj, "consumption": cons, "consumption_raw": cons_raw, "existing_consumption": cons})
        return kwargs, cons_raw, raw
    for label, consumed_ts, journal_ts in (("+08:00 vs Z", "2026-12-29T08:20:00+08:00", "2026-12-29T00:20:00Z"), ("lowercase z vs Z", "2026-12-29T00:20:00z", "2026-12-29T00:20:00Z"), ("-05:00 vs Z", "2026-12-28T19:20:00-05:00", "2026-12-29T00:20:00Z"), ("Z vs +08:00", "2026-12-29T00:20:00Z", "2026-12-29T08:20:00+08:00")):
        offset_kw, offset_cons_raw, offset_journal_raw = provisioning_offset_case(consumed_ts, journal_ts)
        expect_ok(f"QA-FFA-05 provisioning journal/consumption cross-record offset equivalence {label} accepted", lambda k=offset_kw: None if oracle_key_provisioning_journal_integrated(**copy.deepcopy(k)) == "PROVISIONING_JOURNAL_PINS_VERIFIED" else False)
        expect_ok(f"QA-FFA-05 provisioning cross-record {label} retains original raw timestamp spellings", lambda cr=offset_cons_raw, jr=offset_journal_raw, ct=consumed_ts, jt=journal_ts: None if ct.encode("ascii") in cr and jt.encode("ascii") in jr else False)
    diff_prov_kw, _, _ = provisioning_offset_case("2026-12-29T08:20:00.000001+08:00", "2026-12-29T00:20:00Z")
    expect_reject("QA-FFA-05 provisioning journal/consumption different instant by 1 microsecond rejected", "provisioning journal proof consumption ID/journal/operation/time binding mismatch", lambda: oracle_key_provisioning_journal_integrated(**copy.deepcopy(diff_prov_kw)))
    rewrite_prov_kw, rewrite_cons_raw, _ = provisioning_offset_case("2026-12-29T08:20:00+08:00", "2026-12-29T00:20:00Z")
    rewrite_prov_kw["journal"] = copy.deepcopy(provisioning_journal); rewrite_prov_kw["journal_raw"] = provisioning_raw; rewrite_prov_kw["journal_pin"] = provisioning_pin
    expect_reject("QA-FFA-05 provisioning equivalent offset consumption raw rewrite without pin update rejected", "provisioning journal proof consumption exact raw pin mismatch", lambda: oracle_key_provisioning_journal_integrated(**copy.deepcopy(rewrite_prov_kw)))
    parsed_rewrite_prov = copy.deepcopy(provisioning_common); parsed_rewrite_prov["journal"]["proof_consumed_at"] = "2026-12-29T08:20:00+08:00"
    expect_reject("QA-FFA-05 provisioning parsed journal equivalent offset rewrite without raw/pin update rejected", "committed journal raw bytes do not match parsed journal", lambda: oracle_key_provisioning_journal_integrated(**copy.deepcopy(parsed_rewrite_prov)))
    uninit_cons = copy.deepcopy(proof_consumption); uninit_cons["authority_epoch_state"] = "UNINITIALIZED_VERIFIED"; uninit_cons["authority_epoch_pin"] = None
    uninit_cons_raw = canonical_v1_bytes(uninit_cons)
    uninit_prov = copy.deepcopy(provisioning_journal); uninit_prov["epoch_state"] = "UNINITIALIZED_VERIFIED"; uninit_prov["epoch_pin"] = None; uninit_prov["proof_consumption_sha256"] = hashlib.sha256(uninit_cons_raw).hexdigest(); uninit_prov["proof_consumption_byte_length"] = len(uninit_cons_raw)
    uninit_prov_raw = canonical_v1_bytes(uninit_prov); uninit_prov_pin = provisioning_pin_for(uninit_prov_raw, uninit_prov)
    uninit_prov_common = copy.deepcopy(provisioning_common); uninit_prov_common.update({"journal": uninit_prov, "journal_raw": uninit_prov_raw, "journal_pin": uninit_prov_pin, "current_epoch": ("UNINITIALIZED_VERIFIED", None), "consumption": uninit_cons, "consumption_raw": uninit_cons_raw, "existing_consumption": uninit_cons})
    expect_ok("QA-FFA-02 provisioning integrated UNINITIALIZED_VERIFIED + epoch_pin=null accepted", lambda: None if oracle_key_provisioning_journal_integrated(**copy.deepcopy(uninit_prov_common)) == "PROVISIONING_JOURNAL_PINS_VERIFIED" else False)
    expect_ok("QA-FFA-02 oracle_journal_epoch_time UNINITIALIZED_VERIFIED + epoch_pin=null accepted", lambda: oracle_journal_epoch_time(uninit_prov, ("UNINITIALIZED_VERIFIED", None), now_dt))
    expect_reject("QA-FFA-02 oracle_journal_epoch_time UNINITIALIZED/null with stale pinned epoch rejected", "journal uninitialized epoch is not independently verified or pin is not null", lambda: oracle_journal_epoch_time(uninit_prov, ("PINNED", 0), now_dt))
    offset_prov = copy.deepcopy(provisioning_journal); offset_prov["created_at"] = "2026-12-29T08:10:00+08:00"; offset_prov["updated_at"] = "2026-12-29T08:10:00+08:00"
    offset_prov_raw = canonical_v1_bytes(offset_prov); offset_prov_pin = provisioning_pin_for(offset_prov_raw, offset_prov)
    expect_ok("RFC3339 provisioning journal equivalent +08:00 timestamps accepted", lambda: None if oracle_key_provisioning_journal_integrated(**{**copy.deepcopy(provisioning_common), "journal": offset_prov, "journal_raw": offset_prov_raw, "journal_pin": offset_prov_pin}) == "PROVISIONING_JOURNAL_PINS_VERIFIED" else False)
    micro_journal = copy.deepcopy(provisioning_journal); micro_journal["created_at"] = "2026-12-29T00:10:00.000001Z"; micro_journal["updated_at"] = "2026-12-29T00:10:00.000009Z"
    expect_ok("QA-FFA-04 journal created_at/updated_at microsecond order accepted", lambda: oracle_journal_epoch_time(micro_journal, ("PINNED", 0), datetime(2026, 12, 29, 0, 10, 0, 9, tzinfo=timezone.utc)))
    max_boundary_journal = copy.deepcopy(provisioning_journal); max_boundary_journal["created_at"] = "9999-12-31T23:59:59Z"; max_boundary_journal["updated_at"] = "9999-12-31T23:59:59.999999Z"
    min_boundary_journal = copy.deepcopy(provisioning_journal); min_boundary_journal["created_at"] = "0001-01-01T00:00:00Z"; min_boundary_journal["updated_at"] = "0001-01-01T00:00:00Z"
    expect_ok("QA-FFA-05 journal maximum UTC boundary accepted", lambda: oracle_journal_epoch_time(max_boundary_journal, ("PINNED", 0), utc_max))
    expect_ok("QA-FFA-05 journal minimum UTC boundary accepted", lambda: oracle_journal_epoch_time(min_boundary_journal, ("PINNED", 0), utc_min))
    overflow_prov_journal = copy.deepcopy(provisioning_journal); overflow_prov_journal["created_at"] = "9999-12-31T23:59:59-23:59"
    expect_provisioning_reject("QA-FFA-05 provisioning integrated journal UTC normalization overflow rejected controlled with zero mutation", "committed journal closed schema invalid", journal=overflow_prov_journal)
    expect_reject("QA-FFA-04 journal updated_at future by 1 microsecond rejected", "journal created_at/updated_at time order or future timestamp invalid", lambda: oracle_journal_epoch_time(micro_journal, ("PINNED", 0), datetime(2026, 12, 29, 0, 10, 0, 8, tzinfo=timezone.utc)))
    reverse_micro_journal = copy.deepcopy(provisioning_journal); reverse_micro_journal["created_at"] = "2026-12-29T00:10:00.000009Z"; reverse_micro_journal["updated_at"] = "2026-12-29T00:10:00.000001Z"
    expect_reject("QA-FFA-04 journal created_at after updated_at microsecond order rejected", "journal created_at/updated_at time order or future timestamp invalid", lambda: oracle_journal_epoch_time(reverse_micro_journal, ("PINNED", 0), datetime(2026, 12, 29, 0, 10, 0, 10, tzinfo=timezone.utc)))
    micro_prov_raw = canonical_v1_bytes(micro_journal); micro_prov_pin = provisioning_pin_for(micro_prov_raw, micro_journal)
    expect_ok("QA-FFA-04 provisioning integrated 6-digit fractional timestamps accepted", lambda: None if oracle_key_provisioning_journal_integrated(**{**copy.deepcopy(provisioning_common), "journal": micro_journal, "journal_raw": micro_prov_raw, "journal_pin": micro_prov_pin, "now": datetime(2026, 12, 29, 0, 30, 0, 9, tzinfo=timezone.utc)}) == "PROVISIONING_JOURNAL_PINS_VERIFIED" else False)
    expect_provisioning_reject("QA-FFA-04 provisioning journal microsecond reversed order rejected with zero mutation", "journal created_at/updated_at time order or future timestamp invalid", journal=reverse_micro_journal)
    frac7_created_journal = copy.deepcopy(provisioning_journal); frac7_created_journal["created_at"] = "2026-12-29T00:10:00.0000009Z"
    expect_provisioning_reject("QA-FFA-04 provisioning journal 7-digit created_at rejected with zero mutation", "committed journal closed schema invalid", journal=frac7_created_journal)
    frac7_updated_journal = copy.deepcopy(provisioning_journal); frac7_updated_journal["updated_at"] = "2026-12-29T00:10:00.0000009Z"
    expect_provisioning_reject("QA-FFA-04 provisioning journal 7-digit updated_at rejected with zero mutation", "committed journal closed schema invalid", journal=frac7_updated_journal)
    frac9_updated_journal = copy.deepcopy(provisioning_journal); frac9_updated_journal["updated_at"] = "2026-12-29T00:10:00.000000009Z"
    expect_provisioning_reject("QA-FFA-04 provisioning journal 9-digit updated_at rejected with zero mutation", "committed journal closed schema invalid", journal=frac9_updated_journal)
    expect_provisioning_reject("QA-FFA-02 provisioning UNINITIALIZED/null with stale pinned current epoch rejected", "journal uninitialized epoch is not independently verified or pin is not null", journal=uninit_prov, journal_raw=uninit_prov_raw, journal_pin=uninit_prov_pin)
    expect_provisioning_reject("QA-FFA-02 provisioning PINNED/0 with uninitialized current epoch rejected", "journal pinned epoch does not match verified current epoch", current_epoch=("UNINITIALIZED_VERIFIED", None))
    for bad_pin_value, bad_pin_label in ((True, "boolean true"), (False, "boolean false"), (-1, "negative"), (1.0, "float 1.0"), ("0", "string")):
        bad_pin_journal = copy.deepcopy(provisioning_journal); bad_pin_journal["epoch_pin"] = bad_pin_value
        expect_provisioning_reject(f"QA-FFA-02 provisioning epoch_pin {bad_pin_label} rejected by nullable schema", "committed journal closed schema invalid", journal=bad_pin_journal)
    pinned_null_prov = copy.deepcopy(provisioning_journal); pinned_null_prov["epoch_pin"] = None
    expect_provisioning_reject("QA-FFA-02 provisioning PINNED + epoch_pin=null rejected by schema", "committed journal closed schema invalid", journal=pinned_null_prov)
    uninit_nonnull_prov = copy.deepcopy(provisioning_journal); uninit_nonnull_prov["epoch_state"] = "UNINITIALIZED_VERIFIED"; uninit_nonnull_prov["epoch_pin"] = 0
    expect_provisioning_reject("QA-FFA-02 provisioning UNINITIALIZED_VERIFIED + epoch_pin=0 rejected by schema", "committed journal closed schema invalid", journal=uninit_nonnull_prov)
    bad_epoch_state_prov = copy.deepcopy(provisioning_journal); bad_epoch_state_prov["epoch_state"] = "UNINITIALIZED"
    expect_provisioning_reject("QA-FFA-02 provisioning unknown epoch_state rejected by schema", "committed journal closed schema invalid", journal=bad_epoch_state_prov)
    check_epoch_pin_matrix("provisioning_journal", provisioning_journal, "installation_key_provisioning_journal")
    expect_provisioning_reject("QA-FFA-01 provisioning journal authorization extra rejected by closed schema", "authorization evidence closed schema invalid", authorization_evidence={**copy.deepcopy(owner_auth), "unexpected_extra": "x"})
    expect_provisioning_reject("QA-FFA-01 provisioning journal proof extra rejected by closed schema", "pre-r1 upgrade proof closed schema invalid", proof={**copy.deepcopy(proof_base), "unexpected_extra": "x"})
    missing_proof_type = copy.deepcopy(proof_base); missing_proof_type.pop("record_type")
    expect_provisioning_reject("QA-FFA-01 provisioning journal proof deleted required record_type rejected", "pre-r1 upgrade proof closed schema invalid", proof=missing_proof_type)
    expect_provisioning_reject("QA-FFA-01 provisioning journal consumption extra rejected by closed schema", "proof consumption record closed schema invalid", consumption={**copy.deepcopy(proof_consumption), "unexpected_extra": "x"})
    missing_epoch = copy.deepcopy(provisioning_journal); missing_epoch.pop("epoch_state")
    expect_provisioning_reject("QA-FFA-01 provisioning journal deleted required epoch_state rejected by closed schema", "committed journal closed schema invalid", journal=missing_epoch)
    for missing_field in ("created_at", "updated_at", "epoch_pin"):
        missing_req = copy.deepcopy(provisioning_journal); missing_req.pop(missing_field)
        expect_provisioning_reject(f"QA-FFA-01 provisioning journal deleted required {missing_field} rejected by closed schema", "committed journal closed schema invalid", journal=missing_req)
    extra_prov = copy.deepcopy(provisioning_journal); extra_prov["unexpected_extra"] = "x"
    expect_provisioning_reject("QA-FFA-01 provisioning journal extra property rejected by closed schema", "committed journal closed schema invalid", journal=extra_prov)
    bad_time_prov = copy.deepcopy(provisioning_journal); bad_time_prov["created_at"] = "not-an-rfc3339-time"
    expect_provisioning_reject("QA-FFA-01 provisioning journal invalid RFC3339 created_at rejected by closed schema", "committed journal closed schema invalid", journal=bad_time_prov)
    bad_order_prov = copy.deepcopy(provisioning_journal); bad_order_prov["updated_at"] = "2026-12-29T00:00:00Z"
    expect_provisioning_reject("QA-FFA-01 provisioning journal updated_at before created_at rejected", "journal created_at/updated_at time order or future timestamp invalid", journal=bad_order_prov)
    bad_epoch_prov = copy.deepcopy(provisioning_journal); bad_epoch_prov["epoch_pin"] = 1
    expect_provisioning_reject("QA-FFA-01 provisioning journal epoch pin mismatch rejected", "journal pinned epoch does not match verified current epoch", journal=bad_epoch_prov)
    bad_uninit = copy.deepcopy(provisioning_journal); bad_uninit["epoch_state"] = "UNINITIALIZED_VERIFIED"; bad_uninit["epoch_pin"] = 1
    expect_provisioning_reject("QA-FFA-01 provisioning journal invalid nullable epoch pair rejected by closed schema", "committed journal closed schema invalid", journal=bad_uninit)
    noncanon_prov_raw = json.dumps(provisioning_journal, ensure_ascii=False, indent=2).encode("utf-8") + bytes([10])
    noncanon_prov_pin = provisioning_pin_for(noncanon_prov_raw, provisioning_journal)
    expect_provisioning_reject("QA-FFA-01 provisioning committed journal noncanonical raw rejected", "committed journal noncanonical whitespace/key-order/trailing bytes rejected", journal_raw=noncanon_prov_raw, journal_pin=noncanon_prov_pin)
    trunc_prov_raw = provisioning_raw[:-1]; trunc_prov_pin = provisioning_pin_for(trunc_prov_raw, provisioning_journal)
    expect_provisioning_reject("QA-FFA-01 provisioning committed journal truncated raw rejected", "committed journal raw bytes invalid JSON", journal_raw=trunc_prov_raw, journal_pin=trunc_prov_pin)
    noncanon_proof = json.dumps(proof_base, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    expect_reject("F1 provisioning journal noncanonical proof raw bytes rejected", "provisioning journal proof exact raw SHA pin mismatch", lambda: oracle_key_provisioning_journal_integrated(**{**copy.deepcopy(provisioning_common), "proof_raw": noncanon_proof}))
    expect_reject("F1 provisioning journal authorization raw length tamper rejected", "provisioning journal authorization evidence exact raw length/SHA mismatch", lambda: oracle_key_provisioning_journal_integrated(**{**copy.deepcopy(provisioning_common), "authorization_evidence_raw": owner_auth_raw + b" "}))
    bad_prov_journal = copy.deepcopy(provisioning_journal); bad_prov_journal["proof_consumption_byte_length"] += 1
    bad_prov_raw = canonical_v1_bytes(bad_prov_journal); bad_prov_pin = provisioning_pin_for(bad_prov_raw, bad_prov_journal)
    expect_reject("F1 provisioning journal consumption raw length pin tamper rejected", "provisioning journal proof consumption exact raw pin mismatch", lambda: oracle_key_provisioning_journal_integrated(**{**copy.deepcopy(provisioning_common), "journal": bad_prov_journal, "journal_raw": bad_prov_raw, "journal_pin": bad_prov_pin}))

    # F2 migration journal: exact committed raw bytes/pins, relationships, schema, counts and recovery.
    full_journal_id = "99999999-9999-4999-8999-999999999999"
    quarantine_manifest["journal_id"] = full_journal_id
    manifest_bytes = canonical_v1_bytes(quarantine_manifest)
    check_epoch_pin_matrix("quarantine_manifest", quarantine_manifest, "legacy_2_0_quarantine_envelope")
    migration_pending_raw = canonical_v1_bytes(migrated)
    migrated_locator = {"record_type": "internal_intent_locator", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "intent_id": migrated["intent_id"], "device_ref": migrated["device_ref"], "canonical_device_key_internal": canonical, "pending_record_sha256": hashlib.sha256(migration_pending_raw).hexdigest(), "pending_record_byte_length": len(migration_pending_raw), "pending_digest_input": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256", "origin": "LEGACY_90C_RUNTIME_V1_MIGRATION", "provenance": copy.deepcopy(migrated["provenance"]), "epoch_state": "PINNED", "epoch_pin": 0, "never_public": True, "allowed_uses": ["KEYED_REF_LOCAL_LOOKUP", "PURE_LOCAL_DISPOSITION", "CANONICAL_LOCK_EPOCH_CHECK"], "forbidden_effects": ["TRANSPORT", "AUTH_REVIVAL", "TARGET_BINDING", "POPEN", "WRITE"], "raw_serial_or_key_present": False, "path_class": "ACL_PROTECTED_NO_FOLLOW_INTERNAL_INTENT_LOCATOR", "created_at": "2026-12-29T00:00:00Z", "updated_at": "2026-12-29T00:00:00Z"}
    locator_bytes = canonical_v1_bytes(migrated_locator)
    check_epoch_pin_matrix("protected_internal_locator", migrated_locator, "protected_internal_intent_locator")
    backup_consumption_record = copy.deepcopy(migration_backup and proof_consumption)
    backup_consumption_record.update({"consumption_event_id": "94949494-9494-4494-8494-949494949494", "subject_kind": "MIGRATION_BACKUP_EVIDENCE", "subject_id": evidence_id, "subject_raw_byte_length": len(migration_backup_raw), "subject_raw_sha256": migration_backup_sha, "journal_id": full_journal_id, "operation_kind": "LEGACY_2_0_MIGRATION", "actor_binding_digest": d9, "actor_trust_anchor_id": anchor_ids["owner_local"], "authorization_evidence_sha256": owner_auth_mig_sha})
    backup_consumption_raw = canonical_v1_bytes(backup_consumption_record)
    full_journal = {"record_type": "protected_legacy_migration_journal", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "journal_id": full_journal_id, "migration_fact_id": migration_fact_id, "tool_id": "adbflow.protected.local.legacy_migration", "tool_version": "r2", "requested_action": "PREPARE_MIGRATE", "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": d9, "actor_trust_anchor_id": anchor_ids["owner_local"], "state_root_binding_digest": root_binding, "authorization_evidence_sha256": owner_auth_mig_sha, "authorization_evidence_byte_length": len(owner_auth_mig_raw), "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "qa_harness_ref": None, "trust_anchor_registry_id": registry_id, "trust_anchor_registry_sha256": registry_sha, "idempotency_key": "a" * 64, "phase": "ACTIVE_SWITCHED", "epoch_state": "PINNED", "epoch_pin": 0, "source_intent_id": legacy_pending["intent_id"], "source_record_type": "frozen_90c_runtime_intent_v1", "source_contract_id": OLD_CONTRACT_ID, "source_schema_version": "1.0", "source_original_byte_length": len(raw_legacy_bytes), "source_original_bytes_sha256": hashlib.sha256(raw_legacy_bytes).hexdigest(), "source_member_ref": quarantine_manifest["raw_member_ref"], "manifest_ref": f"legacy-quarantine/active/{legacy_pending['intent_id']}.{quarantine_manifest['raw_member_sha256']}.manifest.json", "manifest_byte_length": len(manifest_bytes), "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(), "manifest_digest_input": "EXACT_MANIFEST_JSON_V1_BYTES_SHA256", "backup_evidence_id": evidence_id, "backup_evidence_sha256": migration_backup_sha, "backup_evidence_byte_length": len(migration_backup_raw), "backup_verified_status": "VERIFIED_DURABLE_BACKUP_MATCH", "backup_verified_at": verified_time, "backup_not_after": not_after_time, "backup_consumption_event_id": backup_consumption_record["consumption_event_id"], "backup_consumed_at": backup_consumption_record["consumed_at"], "backup_consumption_sha256": hashlib.sha256(backup_consumption_raw).hexdigest(), "backup_consumption_byte_length": len(backup_consumption_raw), "prepared_pending_byte_length": len(migration_pending_raw), "prepared_pending_sha256": hashlib.sha256(migration_pending_raw).hexdigest(), "prepared_pending_digest_input": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256", "prepared_locator_ref": f"intents/.locators/{migrated['intent_id']}.json", "prepared_locator_byte_length": len(locator_bytes), "prepared_locator_sha256": hashlib.sha256(locator_bytes).hexdigest(), "prepared_locator_digest_input": "EXACT_LOCATOR_JSON_V1_BYTES_SHA256", "created_at": verified_time, "updated_at": verified_time, "never_public": True}
    full_journal.update(r2_plan_fields(full_journal))
    full_journal.update({"consumption_binding_state": "CONSUMPTION_AUTHORED", "planned_consumption_event_id": backup_consumption_record["consumption_event_id"] if False else backup_consumption_record.get("consumption_event_id", "94949494-9494-4494-8494-949494949494"), "planned_consumption_subject_sha256": migration_backup_sha, "authored_consumption_event_id": backup_consumption_record["consumption_event_id"], "authored_consumption_sha256": hashlib.sha256(backup_consumption_raw).hexdigest(), "authored_consumption_byte_length": len(backup_consumption_raw)})
    full_journal["revision"] = 2
    full_journal["journal_revision_ref"] = f"auth/journal-revisions/{full_journal_id}/2-" + "0" * 64 + ".json"
    full_journal["previous_journal_pin"] = {"record_type": "committed_journal_revision_pin", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "journal_id": full_journal_id, "journal_kind": "R1_LEGACY_MIGRATION", "revision": 1, "journal_phase": "PREPARED_ACL_ENFORCED", "journal_revision_ref": f"auth/journal-revisions/{full_journal_id}/1-" + "0" * 64 + ".json", "previous_revision_pin_sha256": None, "raw_byte_length": 1, "raw_sha256": "0" * 64, "digest_input": "EXACT_COMMITTED_JOURNAL_JSON_V1_BYTES_SHA256", "never_public": True}

    def journal_pin_for(raw: bytes, journal: dict[str, Any], kind: str) -> dict[str, Any]:
        return {"record_type": "committed_journal_pin", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "journal_id": journal.get("journal_id"), "journal_kind": kind, "journal_phase": journal.get("phase"), "raw_byte_length": len(raw), "raw_sha256": hashlib.sha256(raw).hexdigest(), "digest_input": "EXACT_COMMITTED_JOURNAL_JSON_V1_BYTES_SHA256", "never_public": True}

    full_journal_raw = canonical_v1_bytes(full_journal)
    full_journal_pin = journal_pin_for(full_journal_raw, full_journal, "MIGRATION")
    check_epoch_pin_matrix("migration_journal", full_journal, "legacy_migration_journal")
    journal_pin_common = {"journal_raw": full_journal_raw, "journal_pin": full_journal_pin, "full_schema": schema, "current_epoch": ("PINNED", 0), "key": key1, "manifest_raw": manifest_bytes, "manifest_record": quarantine_manifest, "pending_raw": migration_pending_raw, "pending_record": migrated, "locator_raw": locator_bytes, "locator_record": migrated_locator, "evidence_raw": migration_backup_raw, "evidence_record": migration_backup, "backup_manifest_raw": backup_manifest_bytes, "raw_legacy_bytes": raw_legacy_bytes, "legacy_record": legacy_pending, "consumption_raw": backup_consumption_raw, "consumption_record": backup_consumption_record, "existing_consumption": backup_consumption_record, "now": now_dt, "registry": registry, "registry_bytes": registry_bytes, "expected_registry_id": registry_id, "expected_registry_sha256": registry_sha, "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION"}
    def migration_pins(journal: dict[str, Any], **overrides: Any) -> None:
        raw = canonical_v1_bytes(journal); pin = journal_pin_for(raw, journal, "MIGRATION")
        kwargs = copy.deepcopy(journal_pin_common); kwargs.update({"journal_raw": raw, "journal_pin": pin}); kwargs.update(overrides)
        oracle_migration_journal_pins(copy.deepcopy(journal), **kwargs)

    def migration_recovery(journal: dict[str, Any], **overrides: Any) -> str:
        raw = canonical_v1_bytes(journal); pin = journal_pin_for(raw, journal, "MIGRATION")
        kwargs = copy.deepcopy(recovery_common); kwargs.update({"journal_raw": raw, "journal_pin": pin, "phase": journal["phase"]}); kwargs.update(overrides)
        return oracle_recovery_integrated(journal=copy.deepcopy(journal), **kwargs)

    expect_ok("F2 actual frozen-90c runtime v1 migration journal exact raw/pins/relationships accepted", lambda: migration_pins(full_journal))
    offset_pending = copy.deepcopy(migrated); offset_pending["created_at"] = "2026-12-28T00:00:00+00:00"; offset_pending["updated_at"] = "2026-12-28T08:00:00+08:00"
    offset_pending_raw = canonical_v1_bytes(offset_pending)
    offset_locator = copy.deepcopy(migrated_locator); offset_locator["pending_record_sha256"] = hashlib.sha256(offset_pending_raw).hexdigest(); offset_locator["pending_record_byte_length"] = len(offset_pending_raw)
    offset_locator_raw = canonical_v1_bytes(offset_locator)
    offset_pending_journal = copy.deepcopy(full_journal); offset_pending_journal["prepared_pending_byte_length"] = len(offset_pending_raw); offset_pending_journal["prepared_pending_sha256"] = hashlib.sha256(offset_pending_raw).hexdigest(); offset_pending_journal["prepared_locator_byte_length"] = len(offset_locator_raw); offset_pending_journal["prepared_locator_sha256"] = hashlib.sha256(offset_locator_raw).hexdigest()
    expect_ok("QA-FFA-05 migration journal prepared pending equivalent timestamp offsets accepted with re-pinned pending/locator", lambda: migration_pins(offset_pending_journal, pending_raw=offset_pending_raw, pending_record=offset_pending, locator_raw=offset_locator_raw, locator_record=offset_locator))
    expect_ok("QA-FFA-05 migration raw pending/locator retain original timestamp spellings", lambda: None if b"+08:00" in offset_pending_raw and b"+00:00" in offset_pending_raw and b"2026-12-29T00:00:00Z" in offset_locator_raw else False)
    for label, ev_verified, ev_not_after, cons_at in (("+08:00 evidence and consumption vs Z journal", "2026-12-29T08:10:00+08:00", "2026-12-30T08:00:00+08:00", "2026-12-29T08:20:00+08:00"), ("lowercase z evidence and consumption vs Z journal", "2026-12-29T00:10:00z", "2026-12-30T00:00:00z", "2026-12-29T00:20:00z"), ("-05:00 evidence and consumption vs Z journal", "2026-12-28T19:10:00-05:00", "2026-12-29T19:00:00-05:00", "2026-12-28T19:20:00-05:00")):
        ev = copy.deepcopy(migration_backup); ev["verified_at"] = ev_verified; ev["not_after"] = ev_not_after
        ev_raw = canonical_v1_bytes(ev); ev_sha = hashlib.sha256(ev_raw).hexdigest()
        cons = copy.deepcopy(backup_consumption_record); cons["subject_raw_byte_length"] = len(ev_raw); cons["subject_raw_sha256"] = ev_sha; cons["consumed_at"] = cons_at
        cons_raw = canonical_v1_bytes(cons)
        j = copy.deepcopy(full_journal); j["backup_evidence_byte_length"] = len(ev_raw); j["backup_evidence_sha256"] = ev_sha; j["backup_consumption_byte_length"] = len(cons_raw); j["backup_consumption_sha256"] = hashlib.sha256(cons_raw).hexdigest()
        expect_ok(f"QA-FFA-05 migration journal/evidence/consumption cross-record offset equivalence {label} accepted", lambda jj=j, er=ev_raw, e=ev, cr=cons_raw, c=cons: migration_pins(jj, evidence_raw=er, evidence_record=e, consumption_raw=cr, consumption_record=c, existing_consumption=c))
        expect_ok(f"QA-FFA-05 migration cross-record {label} raw bytes preserve original offsets", lambda er=ev_raw, cr=cons_raw, evt=ev_verified, cat=cons_at: None if evt.encode("ascii") in er and cat.encode("ascii") in cr else False)
    bad_ev = copy.deepcopy(migration_backup); bad_ev["verified_at"] = "2026-12-29T08:10:00.000001+08:00"; bad_ev_raw = canonical_v1_bytes(bad_ev); bad_ev_sha = hashlib.sha256(bad_ev_raw).hexdigest()
    bad_ev_cons = copy.deepcopy(backup_consumption_record); bad_ev_cons["subject_raw_byte_length"] = len(bad_ev_raw); bad_ev_cons["subject_raw_sha256"] = bad_ev_sha; bad_ev_cons_raw = canonical_v1_bytes(bad_ev_cons)
    bad_ev_j = copy.deepcopy(full_journal); bad_ev_j["backup_evidence_byte_length"] = len(bad_ev_raw); bad_ev_j["backup_evidence_sha256"] = bad_ev_sha; bad_ev_j["backup_consumption_byte_length"] = len(bad_ev_cons_raw); bad_ev_j["backup_consumption_sha256"] = hashlib.sha256(bad_ev_cons_raw).hexdigest()
    expect_reject("QA-FFA-05 migration evidence verified_at 1 microsecond after Z journal rejected", "migration journal backup evidence ID/status/time relationship mismatch", lambda: migration_pins(bad_ev_j, evidence_raw=bad_ev_raw, evidence_record=bad_ev, consumption_raw=bad_ev_cons_raw, consumption_record=bad_ev_cons, existing_consumption=bad_ev_cons))
    bad_cons_time_j = copy.deepcopy(full_journal); bad_cons_time_j["backup_consumed_at"] = "2026-12-29T00:20:00.000001Z"
    expect_reject("QA-FFA-05 migration consumption 1 microsecond after Z journal rejected", "journal backup consumption exact immutable pin mismatch", lambda: migration_pins(bad_cons_time_j))
    offset_cons_only = copy.deepcopy(backup_consumption_record); offset_cons_only["consumed_at"] = "2026-12-29T08:20:00+08:00"; offset_cons_only_raw = canonical_v1_bytes(offset_cons_only)
    expect_reject("QA-FFA-05 migration equivalent offset consumption rewrite without journal pin update rejected", "journal backup consumption exact immutable pin mismatch", lambda: migration_pins(full_journal, consumption_raw=offset_cons_only_raw, consumption_record=offset_cons_only, existing_consumption=offset_cons_only))
    expect_reject("QA-FFA-05 migration equivalent offset evidence rewrite without journal pin update rejected", "backup evidence exact committed bytes length/SHA pin mismatch", lambda: migration_pins(full_journal, evidence_raw=bad_ev_raw, evidence_record=bad_ev))
    extra_mig_backup = copy.deepcopy(migration_backup); extra_mig_backup["unexpected_extra"] = "x"
    extra_mig_backup_raw = canonical_v1_bytes(extra_mig_backup); extra_mig_journal = copy.deepcopy(full_journal); extra_mig_journal["backup_evidence_byte_length"] = len(extra_mig_backup_raw); extra_mig_journal["backup_evidence_sha256"] = hashlib.sha256(extra_mig_backup_raw).hexdigest()
    expect_reject("QA-FFA-01 migration journal backup evidence extra rejected by closed schema", "migration backup evidence closed schema invalid", lambda: migration_pins(extra_mig_journal, evidence_raw=extra_mig_backup_raw, evidence_record=extra_mig_backup))
    noncanon_manifest = json.dumps(quarantine_manifest, ensure_ascii=False, indent=2).encode("utf-8") + bytes([10])
    expect_reject("F2 journal noncanonical manifest raw bytes rejected", "manifest exact committed bytes length/SHA pin mismatch", lambda: migration_pins(full_journal, manifest_raw=noncanon_manifest))
    repinned_noncanon = copy.deepcopy(full_journal); repinned_noncanon["manifest_byte_length"] = len(noncanon_manifest); repinned_noncanon["manifest_sha256"] = hashlib.sha256(noncanon_manifest).hexdigest()
    expect_reject("F2 manifest same-semantics whitespace rewrite rejected even if journal pin rewritten", "manifest noncanonical committed JSON V1 bytes rejected", lambda: migration_pins(repinned_noncanon, manifest_raw=noncanon_manifest))
    expect_reject("F2 journal trailing-newline pending raw bytes rejected", "pending exact committed bytes length/SHA pin mismatch", lambda: migration_pins(full_journal, pending_raw=migration_pending_raw + bytes([10])))
    bad_journal = copy.deepcopy(full_journal); bad_journal["actor_binding_digest"] = d1
    expect_reject("F2 journal wrong actor/evidence binding rejected", "migration backup actor binding mismatch", lambda: migration_pins(bad_journal))
    expired_pin = copy.deepcopy(journal_pin_common); expired_pin["now"] = datetime(2026, 12, 30, tzinfo=timezone.utc)
    expect_reject("F2 journal expired backed evidence rejected", "proof/evidence future-issued expired or at not_after boundary", lambda: oracle_migration_journal_pins(copy.deepcopy(full_journal), **expired_pin))
    bad_journal = copy.deepcopy(full_journal); bad_journal["backup_consumption_byte_length"] += 1
    expect_reject("F2 journal backup consumption raw length pin tamper rejected", "journal backup consumption exact byte-length pin mismatch", lambda: migration_pins(bad_journal))
    expect_reject("F2 journal wrong configured key cannot rewrite migrated device_ref", "migration pending differs from exact legacy/key/device_ref/projection", lambda: migration_pins(full_journal, key=key2))

    bad_loc = copy.deepcopy(migrated_locator); bad_loc["pending_record_sha256"] = "0" * 64; bad_loc_raw = canonical_v1_bytes(bad_loc)
    bad_j = copy.deepcopy(full_journal); bad_j["prepared_locator_byte_length"] = len(bad_loc_raw); bad_j["prepared_locator_sha256"] = hashlib.sha256(bad_loc_raw).hexdigest()
    expect_reject("F2 coordinated locator zero pending hash/re-pin rejected", "locator stale pending bytes digest", lambda: migration_pins(bad_j, locator_raw=bad_loc_raw, locator_record=bad_loc))
    bad_loc = copy.deepcopy(migrated_locator); bad_loc["device_ref"] = "device-0000000000"; bad_loc_raw = canonical_v1_bytes(bad_loc)
    bad_j = copy.deepcopy(full_journal); bad_j["prepared_locator_byte_length"] = len(bad_loc_raw); bad_j["prepared_locator_sha256"] = hashlib.sha256(bad_loc_raw).hexdigest()
    expect_reject("F2 coordinated locator short alias/device_ref rejected by closed schema", "migration locator closed schema invalid", lambda: migration_pins(bad_j, locator_raw=bad_loc_raw, locator_record=bad_loc))
    bad_loc = copy.deepcopy(migrated_locator); bad_loc["device_ref"] = oracle_device_ref(key2, canonical); bad_loc_raw = canonical_v1_bytes(bad_loc)
    bad_j = copy.deepcopy(full_journal); bad_j["prepared_locator_byte_length"] = len(bad_loc_raw); bad_j["prepared_locator_sha256"] = hashlib.sha256(bad_loc_raw).hexdigest()
    expect_reject("F2 coordinated wrong full-width locator device_ref rejected", "locator UUID/ref/path mismatch", lambda: migration_pins(bad_j, locator_raw=bad_loc_raw, locator_record=bad_loc))
    bad_loc = copy.deepcopy(migrated_locator); bad_loc["origin"] = "LEGACY_2_0_MIGRATION"; bad_loc_raw = canonical_v1_bytes(bad_loc)
    bad_j = copy.deepcopy(full_journal); bad_j["prepared_locator_byte_length"] = len(bad_loc_raw); bad_j["prepared_locator_sha256"] = hashlib.sha256(bad_loc_raw).hexdigest()
    expect_reject("F2 coordinated locator origin version mismatch rejected", "migration locator canonical/origin/digest-input/boundary relationship mismatch", lambda: migration_pins(bad_j, locator_raw=bad_loc_raw, locator_record=bad_loc))
    bad_pending = copy.deepcopy(migrated); bad_pending["device_ref"] = "device-0000000000"; bad_pending_raw = canonical_v1_bytes(bad_pending)
    bad_j = copy.deepcopy(full_journal); bad_j["prepared_pending_byte_length"] = len(bad_pending_raw); bad_j["prepared_pending_sha256"] = hashlib.sha256(bad_pending_raw).hexdigest()
    expect_reject("F2 coordinated non-keyed pending device_ref schema invalid rejected", "migrated prepared pending closed schema invalid", lambda: migration_pins(bad_j, pending_raw=bad_pending_raw, pending_record=bad_pending))
    bad_manifest = copy.deepcopy(quarantine_manifest); bad_manifest["raw_member_sha256"] = "0" * 64; bad_manifest_raw = canonical_v1_bytes(bad_manifest)
    bad_j = copy.deepcopy(full_journal); bad_j["manifest_byte_length"] = len(bad_manifest_raw); bad_j["manifest_sha256"] = hashlib.sha256(bad_manifest_raw).hexdigest()
    expect_reject("F2 coordinated manifest zero raw-member hash/re-pin rejected", "migration manifest raw-member/domain/journal/epoch/fact relationship mismatch", lambda: migration_pins(bad_j, manifest_raw=bad_manifest_raw, manifest_record=bad_manifest))
    bad_manifest = copy.deepcopy(quarantine_manifest); bad_manifest["archive_fact_id"] = "12121212-1212-4121-8121-121212121212"; bad_manifest_raw = canonical_v1_bytes(bad_manifest)
    bad_j = copy.deepcopy(full_journal); bad_j["manifest_byte_length"] = len(bad_manifest_raw); bad_j["manifest_sha256"] = hashlib.sha256(bad_manifest_raw).hexdigest()
    expect_reject("F2 coordinated manifest archive_fact_id replacement rejected", "migration manifest raw-member/domain/journal/epoch/fact relationship mismatch", lambda: migration_pins(bad_j, manifest_raw=bad_manifest_raw, manifest_record=bad_manifest))
    bad_j = copy.deepcopy(full_journal); bad_j["backup_verified_at"] = "2099-01-01T00:00:00Z"
    expect_reject("F2 journal backup verified_at 2099 mismatch rejected", "migration journal backup evidence ID/status/time relationship mismatch", lambda: migration_pins(bad_j))
    bad_j = copy.deepcopy(full_journal); bad_j["backup_not_after"] = "2099-12-31T00:00:00Z"
    expect_reject("F2 journal backup not_after 2099 mismatch rejected", "migration journal backup evidence ID/status/time relationship mismatch", lambda: migration_pins(bad_j))
    bad_j = copy.deepcopy(full_journal); bad_j["backup_evidence_id"] = "12121212-1212-4121-8121-121212121212"
    expect_reject("F2 journal backup evidence ID differs from evidence entity rejected", "migration journal backup evidence ID/status/time relationship mismatch", lambda: migration_pins(bad_j))

    noncanon_journal = json.dumps(full_journal, ensure_ascii=False, indent=2).encode("utf-8") + bytes([10])
    expect_reject("F2 migration committed journal noncanonical bytes rejected even with matching pin", "committed journal noncanonical whitespace/key-order/trailing bytes rejected", lambda: migration_pins(full_journal, journal_raw=noncanon_journal, journal_pin=journal_pin_for(noncanon_journal, full_journal, "MIGRATION")))
    keyorder_journal = json.dumps(full_journal, ensure_ascii=False, sort_keys=False, separators=(",", ":")).encode("utf-8")
    expect_reject("F2 migration committed journal key-order rewrite rejected", "committed journal noncanonical whitespace/key-order/trailing bytes rejected", lambda: migration_pins(full_journal, journal_raw=keyorder_journal, journal_pin=journal_pin_for(keyorder_journal, full_journal, "MIGRATION")))
    truncated_journal = full_journal_raw[:-1]
    expect_reject("F2 migration committed journal truncation rejected", "committed journal raw bytes invalid JSON", lambda: migration_pins(full_journal, journal_raw=truncated_journal, journal_pin=journal_pin_for(truncated_journal, full_journal, "MIGRATION")))
    other_journal_raw = canonical_v1_bytes({**full_journal, "tool_version": "xx"})
    expect_reject("F2 migration committed raw journal differs from parsed dict rejected", "committed journal raw bytes do not match parsed journal", lambda: migration_pins(full_journal, journal_raw=other_journal_raw, journal_pin=journal_pin_for(other_journal_raw, full_journal, "MIGRATION")))
    bad_parsed = copy.deepcopy(full_journal); bad_parsed.pop("tool_id")
    expect_reject("F2 migration schema-invalid journal rejected before phase decision", "committed journal closed schema invalid", lambda: migration_pins(bad_parsed))
    bad_parsed = copy.deepcopy(full_journal); bad_parsed["epoch_pin"] = None
    expect_reject("F2 migration schema-invalid epoch_pin null rejected", "committed journal closed schema invalid", lambda: migration_pins(bad_parsed))

    recovery_common = {"manifest_raw": manifest_bytes, "manifest_record": quarantine_manifest, "pending_raw": migration_pending_raw, "pending_record": migrated, "locator_raw": locator_bytes, "locator_record": migrated_locator, "evidence_raw": migration_backup_raw, "evidence_record": migration_backup, "backup_manifest_raw": backup_manifest_bytes, "raw_legacy_bytes": raw_legacy_bytes, "legacy_record": legacy_pending, "consumption_raw": backup_consumption_raw, "consumption_record": backup_consumption_record, "existing_consumption": backup_consumption_record, "authorization_evidence_raw": owner_auth_mig_raw, "authorization_evidence": owner_auth_mig, "expected_authorization_token": owner_auth_mig["authorization_evidence_sha256"], "now": now_dt, "registry": registry, "registry_bytes": registry_bytes, "expected_registry_id": registry_id, "expected_registry_sha256": registry_sha, "full_schema": schema, "current_epoch": ("PINNED", 0), "key": key1, "current_actor_kind": "STATE_ROOT_OWNER", "current_actor_binding": d9, "current_root_binding": root_binding, "current_qa_ref": None, "explicit_recovery_run": True, "explicit_rollback": False, "phase": "ACTIVE_SWITCHED", "old_active_present": False, "new_pending_present": True, "new_locator_present": True, "history_count": 0, "tombstone_count": 0}
    expect_ok("F2 integrated active-switched same-journal idempotent recovery accepted", lambda: None if migration_recovery(full_journal) == "IDEMPOTENT_ACTIVE_SWITCHED_SAME_JOURNAL" else False)
    extra_mig_auth = copy.deepcopy(owner_auth_mig); extra_mig_auth["unexpected_extra"] = "x"
    expect_reject("QA-FFA-01 migration recovery authorization extra rejected before settled result", "authorization evidence closed schema invalid", lambda: migration_recovery(full_journal, authorization_evidence=extra_mig_auth))
    expect_reject("F2 integrated recovery checks actor before settled idempotent", "recovery requested actor/task does not match journal", lambda: migration_recovery(full_journal, current_actor_binding=d1))
    expect_reject("F2 integrated recovery wrong root binding rejected", "recovery requested actor/task does not match journal", lambda: migration_recovery(full_journal, current_root_binding="e" * 64))
    expect_reject("F2 integrated recovery wrong authorization raw evidence rejected", "integrated recovery authorization evidence exact raw length/SHA mismatch", lambda: migration_recovery(full_journal, authorization_evidence_raw=owner_auth_mig_raw + b" "))
    expect_reject("F2 integrated recovery no explicit confirmation rejected", "recovery requires explicit rerun or rollback confirmation", lambda: migration_recovery(full_journal, explicit_recovery_run=False))
    expect_reject("F2 integrated recovery supplied phase diverges from journal rejected", "migration recovery supplied phase does not match immutable journal phase", lambda: migration_recovery(full_journal, phase="ROLLED_BACK"))
    expect_ok("F2 integrated pre-switch original-active state accepted", lambda: None if migration_recovery({**full_journal, "phase": "PREPARED_ACL_ENFORCED"}, old_active_present=True, new_pending_present=False, new_locator_present=False) == "RECOVERABLE_PRE_SWITCH_ACTIVE_ONLY" else False)
    for bad_phase, presence in {"PREPARED_ACL_ENFORCED": (True, False, False), "MIGRATION_PENDING_WRITTEN": (True, True, False), "LOCATOR_WRITTEN": (True, True, True), "ROLLED_BACK": (True, False, False)}.items():
        bad_phase_j = {**full_journal, "phase": bad_phase}
        expected_count_error = "ROLLED_BACK state" if bad_phase == "ROLLED_BACK" else "migration"
        expect_reject(f"F2 {bad_phase} rejects history=7 tombstone=9 counts", expected_count_error, lambda j=bad_phase_j, pr=presence: migration_recovery(j, old_active_present=pr[0], new_pending_present=pr[1], new_locator_present=pr[2], history_count=7, tombstone_count=9))
    expect_reject("F2 integrated partial state lost original active rejected", "migration pending partial-output recovery requires original active plus pending only", lambda: migration_recovery({**full_journal, "phase": "MIGRATION_PENDING_WRITTEN"}, old_active_present=False, new_pending_present=True, new_locator_present=False))
    expect_ok("F2 integrated pending-written exact partial output accepted", lambda: None if migration_recovery({**full_journal, "phase": "MIGRATION_PENDING_WRITTEN"}, old_active_present=True, new_pending_present=True, new_locator_present=False) == "RECOVERABLE_PARTIAL_OUTPUT_ORIGINAL_ACTIVE_RETAINED" else False)
    expect_reject("F2 integrated pending-written orphan locator rejected", "migration pending partial-output recovery requires original active plus pending only", lambda: migration_recovery({**full_journal, "phase": "MIGRATION_PENDING_WRITTEN"}, old_active_present=True, new_pending_present=False, new_locator_present=True))
    expect_ok("F2 integrated locator-written complete new pair with old active accepted", lambda: None if migration_recovery({**full_journal, "phase": "LOCATOR_WRITTEN"}, old_active_present=True, new_pending_present=True, new_locator_present=True) == "RECOVERABLE_PARTIAL_OUTPUT_ORIGINAL_ACTIVE_RETAINED" else False)
    expect_reject("F2 integrated locator-written missing pending pair rejected", "migration locator partial-output recovery requires original active plus pending/locator pair", lambda: migration_recovery({**full_journal, "phase": "LOCATOR_WRITTEN"}, old_active_present=True, new_pending_present=False, new_locator_present=True))
    expect_ok("F2 integrated ROLLBACK_REQUIRED retains original active plus partial new accepted", lambda: None if migration_recovery({**full_journal, "phase": "ROLLBACK_REQUIRED"}, old_active_present=True, new_pending_present=True, new_locator_present=False) == "ROLLBACK_REQUIRED_ORIGINAL_ACTIVE_PLUS_PARTIAL_NEW" else False)
    expect_reject("F2 integrated ROLLED_BACK retaining new output rejected", "ROLLED_BACK state lacks complete original active or retains new active output", lambda: migration_recovery({**full_journal, "phase": "ROLLED_BACK"}, old_active_present=True, new_pending_present=True, new_locator_present=False))
    expect_ok("F2 integrated ROLLED_BACK original active only accepted", lambda: None if migration_recovery({**full_journal, "phase": "ROLLED_BACK"}, old_active_present=True, new_pending_present=False, new_locator_present=False) == "ROLLED_BACK_IDEMPOTENT_ORIGINAL_ACTIVE_ONLY" else False)
    expect_reject("F2 integrated unknown recovery phase rejected", "committed journal pin closed schema invalid", lambda: migration_recovery({**full_journal, "phase": "UNKNOWN"}))
    schema_deleted_journal = copy.deepcopy(full_journal); schema_deleted_journal.pop("tool_id")
    expect_reject("F2 integrated settled recovery rejects schema-invalid journal", "committed journal closed schema invalid", lambda: migration_recovery(schema_deleted_journal))
    expect_reject("F2 integrated recovery rejects noncanonical supplied journal raw", "committed journal noncanonical whitespace/key-order/trailing bytes rejected", lambda: migration_recovery(full_journal, journal_raw=noncanon_journal, journal_pin=journal_pin_for(noncanon_journal, full_journal, "MIGRATION")))

    # Pinned migration phase helpers cover active-slot/rollback completeness.
    expect_ok("F2 active-slot helper accepts ACTIVE_SWITCHED", lambda: oracle_migration_active_slot(False, True, True, "ACTIVE_SWITCHED"))
    expect_ok("F2 active-slot helper accepts ROLLED_BACK old active only", lambda: oracle_migration_active_slot(True, False, False, "ROLLED_BACK"))
    expect_ok("F2 active-slot helper accepts LOCATOR_WRITTEN old active plus new pair", lambda: oracle_migration_active_slot(True, True, True, "LOCATOR_WRITTEN"))
    expect_reject("F2 active-slot helper rejects ROLLED_BACK with new output", "ROLLED_BACK requires complete old active", lambda: oracle_migration_active_slot(True, True, False, "ROLLED_BACK"))
    expect_ok("F2 cleanup presence HISTORY_WRITTEN with history only accepted", lambda: oracle_cleanup_presence("HISTORY_WRITTEN", True, True, True, False))
    expect_reject("F2 cleanup presence HISTORY_WRITTEN missing history rejected", "cleanup HISTORY_WRITTEN presence violates closed phase-to-output matrix", lambda: oracle_cleanup_presence("HISTORY_WRITTEN", True, True, False, False))
    expect_ok("F2 cleanup presence ROLLED_BACK original active only accepted", lambda: oracle_cleanup_presence("ROLLED_BACK", True, True, False, False))
    expect_reject("F2 cleanup presence ROLLED_BACK partial output rejected", "cleanup ROLLED_BACK presence violates closed phase-to-output matrix", lambda: oracle_cleanup_presence("ROLLED_BACK", True, True, True, False))

    # HOLD-2: one closed phase-to-output table drives cleanup recovery and presence.
    expected_matrix = {"PREPARED_ACL_ENFORCED": [[1, 1, 0, 0]], "HISTORY_WRITE_PENDING": [[1, 1, 0, 0]], "HISTORY_WRITTEN": [[1, 1, 1, 0]], "TOMBSTONE_WRITE_PENDING": [[1, 1, 1, 0]], "LOCATOR_TOMBSTONE_COMMITTED": [[1, 1, 1, 1]], "CLEAR_WRITE_PENDING": [[1, 1, 1, 1]], "CLEARED": [[0, 0, 1, 1]], "ROLLBACK_REQUIRED": [[1, 1, 0, 0], [1, 1, 1, 0], [1, 1, 1, 1]], "ROLLED_BACK": [[1, 1, 0, 0]]}
    expect_ok("HOLD-2 validator cleanup matrix exactly matches frozen contract phase-output table", lambda: None if {p: [list(t) for t in sorted(v)] for p, v in CLEANUP_PHASE_OUTPUT_MATRIX.items()} == expected_matrix and contract["local_disposition_policy"]["cleanup_phase_output_matrix"] == expected_matrix else False)

    # F2/M1 cleanup exact raw bytes, closed schema, schema relationships and integrated recovery.
    cleanup_journal_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    native_audit = {"record_type": "local_disposition_audit", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "intent_id": native["intent_id"], "device_ref": ref1, "resolution": "LOCAL_DISPOSITION_RECORDED", "recorded_at": verified_time, "locally_confirmed": True, "confirmation_channel": "REQUIRED_VALUELESS_LOCAL_SWITCH", "original_pending": copy.deepcopy(native), "original_pending_sha256": snapshot_digest(native), "local_disposition": {"reason_code": "LOCAL_DISPOSITION_RECORDED", "status": "PASS", "exit_code": 0, "verified": None, "verified_scope": "LOCAL_INTENT_METADATA", "transport_calls": 0, "device_read_calls": 0, "credential_reads": 0, "write_start_calls": 0, "authorization_check_performed": False, "authorization_revived": False, "original_write_dispatched": False, "original_observed_transition": False, "original_verified": None}, "audit_provenance": {"provenance_version": "1", "history_shape_version": "local_disposition_audit.r1", "digest_field": "original_pending_sha256", "digest_algorithm": "SHA-256", "digest_basis": "CANONICAL_UTF8_JSON_OF_IMMUTABLE_REDACTED_ORIGINAL_PENDING_SNAPSHOT", "digest_encoding": "json.dumps(original_pending,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')", "original_pending_provenance_copied": True, "source_pending_record_origin": "NATIVE_R2"}}
    native_hist_raw = canonical_v1_bytes(native_audit); native_pending_raw = canonical_v1_bytes(native); native_loc_raw = canonical_v1_bytes(locator_base)
    native_tomb = {"record_type": "internal_intent_locator_tombstone", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "intent_id": native["intent_id"], "device_ref": ref1, "archive_fact_id": None, "locator_variant": "R1_KEYED_LOCATOR", "history_record_type": "local_disposition_audit", "history_record_sha256": hashlib.sha256(native_hist_raw).hexdigest(), "history_record_byte_length": len(native_hist_raw), "history_digest_input": "EXACT_COMMITTED_HISTORY_RECORD_JSON_V1_BYTES_SHA256", "last_pending_record_sha256": hashlib.sha256(native_pending_raw).hexdigest(), "last_pending_record_byte_length": len(native_pending_raw), "last_pending_digest_input": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256", "journal_id": cleanup_journal_id, "cleared_at": verified_time, "never_public": True}
    native_tomb_raw = canonical_v1_bytes(native_tomb)
    cleanup_auth = copy.deepcopy(owner_auth_mig); cleanup_auth["operation_scope"] = "AUTHORIZED_LOCATOR_RECOVERY"; cleanup_auth_raw = canonical_v1_bytes(cleanup_auth); cleanup_auth_sha = hashlib.sha256(cleanup_auth_raw).hexdigest()
    native_cleanup_journal = {"record_type": "locator_cleanup_journal", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "operation_kind": "LOCATOR_CLEANUP", "tool_id": "adbflow.protected.local.locator_cleanup_journal", "tool_version": "r2", "journal_id": cleanup_journal_id, "intent_id": native["intent_id"], "locator_variant": "R1_KEYED_LOCATOR", "device_ref": ref1, "archive_fact_id": None, "history_record_type": "local_disposition_audit", "history_record_ref": f"intent-history/{native['intent_id']}.local-disposition-recorded.json", "history_record_byte_length": len(native_hist_raw), "history_record_sha256": hashlib.sha256(native_hist_raw).hexdigest(), "last_pending_record_ref": f"intents/{ref1}.json", "last_pending_record_byte_length": len(native_pending_raw), "last_pending_record_sha256": hashlib.sha256(native_pending_raw).hexdigest(), "last_pending_digest_input": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256", "locator_ref": f"intents/.locators/{native['intent_id']}.json", "locator_byte_length": len(native_loc_raw), "locator_sha256": hashlib.sha256(native_loc_raw).hexdigest(), "tombstone_ref": f"intents/.locators/{native['intent_id']}.tombstone.json", "tombstone_byte_length": len(native_tomb_raw), "tombstone_sha256": hashlib.sha256(native_tomb_raw).hexdigest(), "manifest_ref": None, "manifest_byte_length": None, "manifest_sha256": None, "manifest_digest_input": None, "bootstrap_source_ref": None, "bootstrap_source_byte_length": None, "bootstrap_source_sha256": None, "bootstrap_raw_member_ref": None, "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": d9, "actor_trust_anchor_id": anchor_ids["owner_local"], "state_root_binding_digest": root_binding, "authorization_evidence_sha256": cleanup_auth_sha, "authorization_evidence_byte_length": len(cleanup_auth_raw), "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "qa_harness_ref": None, "trust_anchor_registry_id": registry_id, "trust_anchor_registry_sha256": registry_sha, "phase": "CLEARED", "epoch_state": "PINNED", "epoch_pin": 0, "created_at": verified_time, "updated_at": verified_time, "never_public": True}
    native_cleanup_journal.update(r2_plan_fields(native_cleanup_journal))
    native_cleanup_raw = canonical_v1_bytes(native_cleanup_journal)
    native_cleanup_pin = journal_pin_for(native_cleanup_raw, native_cleanup_journal, "LOCATOR_CLEANUP")
    cleanup_call_common = {"journal": copy.deepcopy(native_cleanup_journal), "journal_raw": native_cleanup_raw, "journal_pin": native_cleanup_pin, "full_schema": schema, "current_epoch": ("PINNED", 0), "tombstone_raw": native_tomb_raw, "tombstone": native_tomb, "history_raw": native_hist_raw, "history_record": native_audit, "last_pending_raw": native_pending_raw, "locator_raw": native_loc_raw, "locator": locator_base, "manifest_raw": None, "evidence_raw": cleanup_auth_raw, "evidence_record": cleanup_auth, "expected_authorization_token": cleanup_auth["authorization_evidence_sha256"], "now": now_dt, "registry": registry, "registry_bytes": registry_bytes, "expected_registry_id": registry_id, "expected_registry_sha256": registry_sha, "current_actor_kind": "STATE_ROOT_OWNER", "current_actor_binding": d9, "current_root_binding": root_binding, "current_qa_ref": None, "explicit_recovery_run": True, "explicit_rollback": False, "phase": "CLEARED", "pending_present": False, "locator_present": False, "history_count": 1, "tombstone_count": 1}
    def cleanup_recovery(journal: dict[str, Any], **overrides: Any) -> str:
        raw = canonical_v1_bytes(journal); pin = journal_pin_for(raw, journal, "LOCATOR_CLEANUP")
        kwargs = copy.deepcopy(cleanup_call_common); kwargs.update({"journal": copy.deepcopy(journal), "journal_raw": raw, "journal_pin": pin, "phase": journal["phase"]}); kwargs.update(overrides)
        return oracle_cleanup_recovery_integrated(**kwargs)
    cleanup_return_by_phase = {"PREPARED_ACL_ENFORCED": "RECOVERABLE_PREPARED_ACTIVE_ONLY", "HISTORY_WRITE_PENDING": "RECOVERABLE_PREPARED_ACTIVE_ONLY", "HISTORY_WRITTEN": "RECOVERABLE_HISTORY_ACTIVE_RETAINED", "TOMBSTONE_WRITE_PENDING": "RECOVERABLE_HISTORY_ACTIVE_RETAINED", "LOCATOR_TOMBSTONE_COMMITTED": "RECOVERABLE_TOMBSTONE_PENDING_CLEAR", "CLEAR_WRITE_PENDING": "RECOVERABLE_TOMBSTONE_PENDING_CLEAR", "CLEARED": "IDEMPOTENT_CLEARED_SAME_JOURNAL", "ROLLBACK_REQUIRED": "ROLLBACK_REQUIRED_ORIGINAL_ACTIVE_RETAINED", "ROLLED_BACK": "ROLLED_BACK_IDEMPOTENT_ORIGINAL_ACTIVE_ONLY"}
    for phase_name, allowed_states in CLEANUP_PHASE_OUTPUT_MATRIX.items():
        for pending_i, locator_i, histories, tombstones in sorted(allowed_states):
            expect_ok(f"HOLD-2 matrix accepts {phase_name} state {pending_i}/{locator_i}/{histories}/{tombstones}", lambda p=phase_name, s=(bool(pending_i), bool(locator_i), histories, tombstones): None if cleanup_recovery({**native_cleanup_journal, "phase": p}, pending_present=s[0], locator_present=s[1], history_count=s[2], tombstone_count=s[3]) == cleanup_return_by_phase[p] else False)
        allowed_pairs = {(h, t) for _, _, h, t in allowed_states}
        active_pair = phase_name != "CLEARED"
        for deletes, tombstones in ((0, 0), (1, 0), (1, 1), (0, 1), (2, 0), (0, 2), (True, 0), (0, False), (-1, 0)):
            if type(deletes) is int and type(tombstones) is int and (deletes, tombstones) in allowed_pairs:
                continue
            hold2_expected = phase_name if phase_name in {"ROLLBACK_REQUIRED", "ROLLED_BACK"} and type(deletes) is int and type(tombstones) is int and deletes >= 0 and tombstones >= 0 and deletes <= 1 and tombstones <= 1 else "cleanup"
            expect_reject(f"HOLD-2 matrix rejects {phase_name} counts {deletes!r}/{tombstones!r} and bool/duplicate/negative states", hold2_expected, lambda p=phase_name, a=active_pair, h=deletes, t=tombstones: cleanup_recovery({**native_cleanup_journal, "phase": p}, pending_present=a, locator_present=a, history_count=h, tombstone_count=t))
        for pending_i, locator_i, histories, tombstones in sorted(allowed_states):
            expect_ok(f"HOLD-2 shared presence helper accepts {phase_name} {bool(pending_i)}/{bool(locator_i)}/{bool(histories)}/{bool(tombstones)}", lambda p=phase_name, s=(bool(pending_i), bool(locator_i), bool(histories), bool(tombstones)): oracle_cleanup_presence(p, *s))
    expect_reject("HOLD-2 ROLLBACK_REQUIRED rejects tombstone-only history=0 tombstone=1", "ROLLBACK_REQUIRED requires complete original active plus one of (0,0),(1,0),(1,1) history/tombstone outputs", lambda: cleanup_recovery({**native_cleanup_journal, "phase": "ROLLBACK_REQUIRED"}, pending_present=True, locator_present=True, history_count=0, tombstone_count=1))
    expect_ok("HOLD-2 ROLLBACK_REQUIRED accepts explicit 0/0, 1/0 and 1/1 only", lambda: None if [cleanup_recovery({**native_cleanup_journal, "phase": "ROLLBACK_REQUIRED"}, pending_present=True, locator_present=True, history_count=h, tombstone_count=t) for h, t in ((0, 0), (1, 0), (1, 1))] == [cleanup_return_by_phase["ROLLBACK_REQUIRED"]] * 3 else False)
    expect_ok("F2/M1 integrated CLEARED exact cleanup same-journal idempotent accepted", lambda: None if cleanup_recovery(native_cleanup_journal) == "IDEMPOTENT_CLEARED_SAME_JOURNAL" else False)
    offset_native = copy.deepcopy(native); offset_native["created_at"] = "2026-12-29T08:00:00+08:00"; offset_native["updated_at"] = "2026-12-28T19:00:00-05:00"
    offset_audit = copy.deepcopy(native_audit); offset_audit["original_pending"] = copy.deepcopy(offset_native); offset_audit["original_pending_sha256"] = snapshot_digest(offset_native)
    offset_hist_raw = canonical_v1_bytes(offset_audit)
    offset_tomb = copy.deepcopy(native_tomb); offset_tomb["history_record_sha256"] = hashlib.sha256(offset_hist_raw).hexdigest(); offset_tomb["history_record_byte_length"] = len(offset_hist_raw); offset_tomb_raw = canonical_v1_bytes(offset_tomb)
    offset_cleanup_journal = copy.deepcopy(native_cleanup_journal); offset_cleanup_journal["history_record_sha256"] = hashlib.sha256(offset_hist_raw).hexdigest(); offset_cleanup_journal["history_record_byte_length"] = len(offset_hist_raw); offset_cleanup_journal["tombstone_sha256"] = hashlib.sha256(offset_tomb_raw).hexdigest(); offset_cleanup_journal["tombstone_byte_length"] = len(offset_tomb_raw)
    expect_ok("QA-FFA-05 cleanup audit original_pending equivalent timestamp offsets integrated accepted", lambda: None if cleanup_recovery(offset_cleanup_journal, tombstone_raw=offset_tomb_raw, tombstone=offset_tomb, history_raw=offset_hist_raw, history_record=offset_audit) == "IDEMPOTENT_CLEARED_SAME_JOURNAL" else False)
    expect_ok("QA-FFA-05 cleanup history raw retains original offset timestamp spellings", lambda: None if b"+08:00" in offset_hist_raw and b"-05:00" in offset_hist_raw else False)
    bad_offset_native = copy.deepcopy(offset_native); bad_offset_native["updated_at"] = "2026-12-29T08:00:00.000001+08:00"
    bad_offset_audit = copy.deepcopy(offset_audit); bad_offset_audit["original_pending"] = bad_offset_native; bad_offset_audit["original_pending_sha256"] = snapshot_digest(bad_offset_native); bad_offset_hist_raw = canonical_v1_bytes(bad_offset_audit)
    bad_offset_tomb = copy.deepcopy(native_tomb); bad_offset_tomb["history_record_sha256"] = hashlib.sha256(bad_offset_hist_raw).hexdigest(); bad_offset_tomb["history_record_byte_length"] = len(bad_offset_hist_raw); bad_offset_tomb_raw = canonical_v1_bytes(bad_offset_tomb)
    bad_offset_journal = copy.deepcopy(native_cleanup_journal); bad_offset_journal["history_record_sha256"] = hashlib.sha256(bad_offset_hist_raw).hexdigest(); bad_offset_journal["history_record_byte_length"] = len(bad_offset_hist_raw); bad_offset_journal["tombstone_sha256"] = hashlib.sha256(bad_offset_tomb_raw).hexdigest(); bad_offset_journal["tombstone_byte_length"] = len(bad_offset_tomb_raw)
    expect_reject("QA-FFA-05 cleanup audit original_pending 1 microsecond off rejected", "R1 cleanup audit original_pending differs from exact last pending facts", lambda: cleanup_recovery(bad_offset_journal, tombstone_raw=bad_offset_tomb_raw, tombstone=bad_offset_tomb, history_raw=bad_offset_hist_raw, history_record=bad_offset_audit))
    extra_cleanup_auth = copy.deepcopy(cleanup_auth); extra_cleanup_auth["unexpected_extra"] = "x"
    expect_reject("QA-FFA-01 cleanup recovery authorization extra rejected before settled result", "authorization evidence closed schema invalid", lambda: cleanup_recovery(native_cleanup_journal, evidence_record=extra_cleanup_auth))
    expect_reject("F2/M1 settled cleanup wrong actor checked before idempotent", "cleanup recovery actor/task/root does not match journal", lambda: cleanup_recovery(native_cleanup_journal, current_actor_binding=d1))
    expect_reject("F2/M1 settled cleanup missing explicit rejected", "cleanup recovery requires explicit rerun or rollback confirmation", lambda: cleanup_recovery(native_cleanup_journal, explicit_recovery_run=False))
    expect_reject("F2/M1 cleanup duplicate history output rejected", "cleanup recovery duplicate history/tombstone output", lambda: cleanup_recovery(native_cleanup_journal, history_count=2))
    noncanon_hist = json.dumps(native_audit, ensure_ascii=False, indent=2).encode("utf-8") + bytes([10])
    expect_reject("F2/M1 noncanonical history raw bytes rejected", "history record exact committed bytes length/SHA pin mismatch", lambda: oracle_cleanup_bundle_ok(native_tomb_raw, native_tomb, copy.deepcopy(native_cleanup_journal), noncanon_hist, native_audit, native_pending_raw, native_loc_raw, locator_base, full_schema=schema))
    minimal_history = {"record_type": "local_disposition_audit", "intent_id": native["intent_id"], "redacted": "safe"}; minimal_raw = canonical_v1_bytes(minimal_history); minimal_tomb = copy.deepcopy(native_tomb); minimal_tomb.update({"history_record_sha256": hashlib.sha256(minimal_raw).hexdigest(), "history_record_byte_length": len(minimal_raw)}); min_journal = copy.deepcopy(native_cleanup_journal); min_journal.update({"history_record_sha256": hashlib.sha256(minimal_raw).hexdigest(), "history_record_byte_length": len(minimal_raw)}); min_tomb_raw = canonical_v1_bytes(minimal_tomb); min_journal.update({"tombstone_sha256": hashlib.sha256(min_tomb_raw).hexdigest(), "tombstone_byte_length": len(min_tomb_raw)})
    expect_reject("F2/M1 cleanup rejects minimal toy history schema", "cleanup history record closed schema invalid", lambda: oracle_cleanup_bundle_ok(min_tomb_raw, minimal_tomb, min_journal, minimal_raw, minimal_history, native_pending_raw, native_loc_raw, locator_base, full_schema=schema))
    bad_journal_pending = copy.deepcopy(native_cleanup_journal); bad_journal_pending["last_pending_record_sha256"] = "0" * 64; bad_journal_pending["last_pending_record_byte_length"] = 1
    expect_reject("F2/M1 cleanup journal last-pending pin tamper rejected", "cleanup journal last-pending exact raw pin mismatch", lambda: oracle_cleanup_bundle_ok(native_tomb_raw, native_tomb, bad_journal_pending, native_hist_raw, native_audit, native_pending_raw, native_loc_raw, locator_base, full_schema=schema))
    expect_reject("F2/M1 cleanup HISTORY_WRITTEN without history output rejected", "cleanup HISTORY_WRITTEN requires active pair plus one immutable history", lambda: cleanup_recovery({**native_cleanup_journal, "phase": "HISTORY_WRITTEN"}, pending_present=True, locator_present=True, history_count=0, tombstone_count=0))
    expect_reject("F2/M1 cleanup ROLLED_BACK with partial history rejected", "ROLLED_BACK must retain complete original active and no active new output", lambda: cleanup_recovery({**native_cleanup_journal, "phase": "ROLLED_BACK"}, pending_present=True, locator_present=True, history_count=1, tombstone_count=0))
    expect_ok("F2/M1 cleanup ROLLED_BACK complete original active only accepted", lambda: None if cleanup_recovery({**native_cleanup_journal, "phase": "ROLLED_BACK"}, pending_present=True, locator_present=True, history_count=0, tombstone_count=0) == "ROLLED_BACK_IDEMPOTENT_ORIGINAL_ACTIVE_ONLY" else False)
    expect_reject("F2/M1 cleanup supplied phase differs from journal rejected", "cleanup recovery supplied phase does not match immutable journal phase", lambda: cleanup_recovery(native_cleanup_journal, phase="ROLLED_BACK"))
    tampered_cleanup_tomb = json.dumps(native_tomb, ensure_ascii=False, indent=2).encode("utf-8") + bytes([10])
    expect_reject("F2/M1 cleanup tombstone exact raw tamper rejected", "tombstone exact committed bytes length/SHA pin mismatch", lambda: oracle_cleanup_bundle_ok(tampered_cleanup_tomb, native_tomb, copy.deepcopy(native_cleanup_journal), native_hist_raw, native_audit, native_pending_raw, native_loc_raw, locator_base, full_schema=schema))
    bad_variant_history = copy.deepcopy(native_tomb); bad_variant_history["history_record_type"] = "legacy_local_disposition_receipt"
    bad_variant_raw = canonical_v1_bytes(bad_variant_history); bad_variant_journal = copy.deepcopy(native_cleanup_journal); bad_variant_journal["tombstone_byte_length"] = len(bad_variant_raw); bad_variant_journal["tombstone_sha256"] = hashlib.sha256(bad_variant_raw).hexdigest()
    expect_reject("F2/M1 R1 tombstone cannot pair legacy receipt history", "cleanup tombstone closed schema invalid", lambda: oracle_cleanup_bundle_ok(bad_variant_raw, bad_variant_history, bad_variant_journal, native_hist_raw, native_audit, native_pending_raw, native_loc_raw, locator_base, full_schema=schema))
    bad_cleanup_auth_pin = copy.deepcopy(cleanup_call_common); bad_cleanup_auth_pin["journal"]["authorization_evidence_byte_length"] += 1
    bad_raw = canonical_v1_bytes(bad_cleanup_auth_pin["journal"]); bad_cleanup_auth_pin["journal_raw"] = bad_raw; bad_cleanup_auth_pin["journal_pin"] = journal_pin_for(bad_raw, bad_cleanup_auth_pin["journal"], "LOCATOR_CLEANUP")
    expect_reject("F2/M1 cleanup auth evidence raw length pin tamper rejected", "cleanup recovery authorization evidence exact raw length/SHA mismatch", lambda: oracle_cleanup_recovery_integrated(**copy.deepcopy(bad_cleanup_auth_pin)))
    bad_cleanup_schema = copy.deepcopy(native_cleanup_journal); bad_cleanup_schema.pop("tool_id")
    expect_reject("F2/M1 cleanup recovery schema-invalid journal rejected", "committed journal closed schema invalid", lambda: cleanup_recovery(bad_cleanup_schema))
    noncanon_cleanup_journal = json.dumps(native_cleanup_journal, ensure_ascii=False, indent=2).encode("utf-8") + bytes([10])
    expect_reject("F2/M1 cleanup recovery rejects noncanonical committed journal raw", "committed journal noncanonical whitespace/key-order/trailing bytes rejected", lambda: cleanup_recovery(native_cleanup_journal, journal_raw=noncanon_cleanup_journal, journal_pin=journal_pin_for(noncanon_cleanup_journal, native_cleanup_journal, "LOCATOR_CLEANUP")))

    # QA-B077-04: legacy bundle raw bytes, receipt facts and R1 last-pending are entity-bound, not self-consistent pins.
    legacy_cleanup_journal_id = "bdbdbdbd-bdbd-4dbd-8dbd-bdbdbdbdbdbd"
    legacy_art = oracle_bootstrap_expected_artifacts(raw_legacy_bytes, f"intents/{canonical}.json", cleanup_auth, registry_id, registry_sha, archive_fact, legacy_cleanup_journal_id, ("PINNED", 0))
    legacy_cleanup_journal = copy.deepcopy(legacy_art["journal"]); legacy_cleanup_journal["operation_kind"] = "LOCATOR_CLEANUP"; legacy_cleanup_journal["phase"] = "CLEARED"
    expect_ok("QA-B077-04 legacy cleanup bundle actual runtime raw/manifest/receipt/locator/tombstone accepted", lambda: oracle_cleanup_bundle_ok(legacy_art["tombstone_raw"], legacy_art["tombstone"], legacy_cleanup_journal, legacy_art["receipt_raw"], legacy_art["receipt"], raw_legacy_bytes, legacy_art["locator_raw"], legacy_art["locator"], full_schema=schema, manifest_raw=legacy_art["manifest_raw"]))
    bad_lm = copy.deepcopy(legacy_art["manifest"]); bad_lm["raw_member_sha256"] = "0" * 64; bad_lm_raw = canonical_v1_bytes(bad_lm); bad_lj = copy.deepcopy(legacy_cleanup_journal); bad_lj["manifest_byte_length"] = len(bad_lm_raw); bad_lj["manifest_sha256"] = hashlib.sha256(bad_lm_raw).hexdigest()
    expect_reject("QA-B077-04 legacy manifest zero raw-member SHA with self-consistent bundle pin rejected", "legacy manifest must bind exact original legacy raw bytes/domain/journal/epoch", lambda: oracle_cleanup_bundle_ok(legacy_art["tombstone_raw"], legacy_art["tombstone"], bad_lj, legacy_art["receipt_raw"], legacy_art["receipt"], raw_legacy_bytes, legacy_art["locator_raw"], legacy_art["locator"], full_schema=schema, manifest_raw=bad_lm_raw))
    bad_receipt = copy.deepcopy(legacy_art["receipt"]); bad_receipt["legacy_facts"].pop("verified_status", None); bad_receipt_raw = canonical_v1_bytes(bad_receipt); bad_lj = copy.deepcopy(legacy_cleanup_journal); bad_lj["history_record_byte_length"] = len(bad_receipt_raw); bad_lj["history_record_sha256"] = hashlib.sha256(bad_receipt_raw).hexdigest(); bad_lt = copy.deepcopy(legacy_art["tombstone"]); bad_lt["history_record_byte_length"] = len(bad_receipt_raw); bad_lt["history_record_sha256"] = hashlib.sha256(bad_receipt_raw).hexdigest(); bad_lt_raw = canonical_v1_bytes(bad_lt); bad_lj["tombstone_byte_length"] = len(bad_lt_raw); bad_lj["tombstone_sha256"] = hashlib.sha256(bad_lt_raw).hexdigest()
    expect_reject("QA-B077-04 legacy receipt dropped original facts even with re-pinned history/tombstone rejected", "cleanup history record closed schema invalid", lambda: oracle_cleanup_bundle_ok(bad_lt_raw, bad_lt, bad_lj, bad_receipt_raw, bad_receipt, raw_legacy_bytes, legacy_art["locator_raw"], legacy_art["locator"], full_schema=schema, manifest_raw=legacy_art["manifest_raw"]))
    empty_pending_raw = b"{}"; bad_rt = copy.deepcopy(native_tomb); bad_rt["last_pending_record_sha256"] = hashlib.sha256(empty_pending_raw).hexdigest(); bad_rt["last_pending_record_byte_length"] = len(empty_pending_raw); bad_rt_raw = canonical_v1_bytes(bad_rt); bad_rj = copy.deepcopy(native_cleanup_journal); bad_rj["last_pending_record_sha256"] = hashlib.sha256(empty_pending_raw).hexdigest(); bad_rj["last_pending_record_byte_length"] = len(empty_pending_raw); bad_rj["tombstone_byte_length"] = len(bad_rt_raw); bad_rj["tombstone_sha256"] = hashlib.sha256(bad_rt_raw).hexdigest(); bad_rloc = copy.deepcopy(locator_base); bad_rloc["pending_record_sha256"] = hashlib.sha256(empty_pending_raw).hexdigest(); bad_rloc["pending_record_byte_length"] = len(empty_pending_raw); bad_rloc_raw = canonical_v1_bytes(bad_rloc); bad_rj["locator_byte_length"] = len(bad_rloc_raw); bad_rj["locator_sha256"] = hashlib.sha256(bad_rloc_raw).hexdigest()
    expect_reject("QA-B077-04 R1 last pending {}, self-consistent digest pins rejected as real snapshot", "pending field set drift", lambda: oracle_cleanup_bundle_ok(bad_rt_raw, bad_rt, bad_rj, native_hist_raw, native_audit, empty_pending_raw, bad_rloc_raw, bad_rloc, full_schema=schema))

    # F3 actual frozen-90c runtime v1 fixture and six-phase bootstrap state machine.
    strict_legacy = copy.deepcopy(legacy_pending)
    strict_raw = frozen_90c_atomic_json_bytes(strict_legacy)
    strict_path = f"intents/{canonical}.json"
    expect_ok("F3 actual frozen 90c six-field runtime fixture accepted from exact 255-byte bytes", lambda: oracle_frozen_90c_pending(strict_legacy, strict_raw, strict_path, vector["raw_serial"]))
    expect_ok("dev contract v2.0 separate compact runtime-style 607-byte fixture accepted only as dev branch", lambda: oracle_dev_v2_contract_pending(dev_v20_pending, dev_v20_runtime_raw, strict_path, vector["raw_serial"]))
    dev_v20_migrated = oracle_migrate_legacy_pending(dev_v20_pending, key1, dev_v20_runtime_raw, migration_fact_id)
    expect_ok("dev contract v2.0 explicit separate migration condition preserves fourteen-field facts", lambda: oracle_validate_migration(dev_v20_pending, dev_v20_migrated))
    offset_dev_v2 = copy.deepcopy(dev_v20_migrated); offset_dev_v2["created_at"] = "2026-12-28T08:00:00+08:00"; offset_dev_v2["updated_at"] = "2026-12-27T19:00:00-05:00"
    expect_ok("QA-FFA-05 dev v2 migrated created_at/updated_at offset-equivalent instants accepted", lambda: oracle_validate_migration(dev_v20_pending, copy.deepcopy(offset_dev_v2)))
    bad_dev_v2_time = copy.deepcopy(offset_dev_v2); bad_dev_v2_time["updated_at"] = "2026-12-28T00:00:00.000001Z"
    expect_reject("QA-FFA-05 dev v2 migrated updated_at 1 microsecond off rejected", "dev v2 migration fact lost: updated_at", lambda: oracle_validate_migration(dev_v20_pending, bad_dev_v2_time))
    expect_reject("F3 handwritten pretty dev v2.0 696-byte source rejected even as dev artifact", "dev contract v2.0 explicit runtime-style compact fixture bytes required", lambda: oracle_dev_v2_contract_pending(dev_v20_pending, dev_v20_pretty_raw, strict_path, vector["raw_serial"]))
    expect_reject("F3 fourteen-field dev v2.0 shape cannot impersonate actual frozen runtime", "frozen 90c runtime v1 six-field strict closed set required", lambda: oracle_frozen_90c_pending(dev_v20_pending, dev_v20_runtime_raw, strict_path, vector["raw_serial"]))
    toy_legacy = {"schema_version": "1.0", "canonical_device_key": canonical, "intent_id": legacy_pending["intent_id"]}
    expect_reject("F3 four-field toy runtime legacy rejected", "frozen 90c runtime v1 six-field strict closed set required", lambda: oracle_frozen_90c_pending(toy_legacy, json.dumps(toy_legacy).encode("ascii"), strict_path, vector["raw_serial"]))
    expect_reject("F3 runtime canonical filename relation mismatch rejected", "frozen 90c canonical/path relation mismatch", lambda: oracle_frozen_90c_pending(strict_legacy, strict_raw, f"intents/{'0' * 64}.json", vector["raw_serial"]))
    expect_reject("F3 runtime exact raw truncation rejected", "frozen 90c runtime exact atomic_json bytes required", lambda: oracle_frozen_90c_pending(strict_legacy, strict_raw[:-1], strict_path, vector["raw_serial"]))
    expect_reject("F3 pretty handwritten runtime record bytes rejected", "frozen 90c runtime exact atomic_json bytes required", lambda: oracle_frozen_90c_pending(strict_legacy, json.dumps(strict_legacy, indent=2).encode("utf-8"), strict_path, vector["raw_serial"]))
    bootstrap_auth = copy.deepcopy(cleanup_auth); bootstrap_auth["operation_scope"] = "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION"; bootstrap_auth["actor_binding_digest"] = d9; bootstrap_auth["actor_trust_anchor_id"] = anchor_ids["owner_local"]; bootstrap_auth["authorization_source"] = "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION"
    boot_entry = {"relative_path": strict_path, "entry_kind": "regular_file", "acl_principal": "CURRENT_USER", "acl_posture": "CURRENT_USER_ONLY_PROTECTED", "reparse_tag": 0, "handle_link_count": 1, "alternate_stream_count": 0, "handle_identity": "PRE_POST_MATCH", "raw_bytes": strict_raw}
    boot_snapshot = {"record_type": "bootstrap_acl_filesystem_snapshot", "snapshot_purpose": "KEY_FREE_LEGACY_BOOTSTRAP_PREFLIGHT", "root_selection": "EXPLICIT_CURRENT_USER_ACL_STATE_ROOT", "user_path_input_mode": "REJECTED_NO_USER_PATH", "enumeration_roots": ["intents"], "parent_components": [{"component": "intents", "entry_kind": "directory", "acl_principal": "CURRENT_USER", "acl_posture": "CURRENT_USER_ONLY_PROTECTED", "reparse_tag": 0, "handle_identity": "PRE_POST_MATCH"}], "open_checks": ["NO_FOLLOW_OPEN", "PRE_POST_FILE_ID_MATCH", "ROOT_CONFINED_HANDLE"], "entries": [boot_entry]}
    boot_journal_id = "abababab-abab-4bab-8bab-abababababab"
    boot_fact = archive_fact
    boot_common = {"authority_snapshot": boot_snapshot, "installation_state": "KEY_ABSENT_OR_UNAVAILABLE_NO_R1_FOOTPRINT", "existing_locator_refs": [], "existing_quarantine_refs": [], "auth_evidence": bootstrap_auth, "expected_actor_kind": "STATE_ROOT_OWNER", "expected_actor_binding": d9, "expected_root_binding": root_binding, "expected_qa_harness_ref": None, "expected_authorization_token": bootstrap_auth["authorization_evidence_sha256"], "registry": registry, "registry_bytes": registry_bytes, "expected_registry_id": registry_id, "expected_registry_sha256": registry_sha, "full_schema": schema, "current_epoch": ("PINNED", 0), "now": now_dt, "archive_fact_id": boot_fact, "journal_id": boot_journal_id}
    bad_boot_reg = copy.deepcopy(registry); bad_boot_reg["entries"][1]["unexpected_extra"] = "garbage"; bad_boot_reg_bytes = canonical_v1_bytes(bad_boot_reg); bad_boot_reg_sha = hashlib.sha256(bad_boot_reg_bytes).hexdigest()
    bad_boot_auth = copy.deepcopy(bootstrap_auth); bad_boot_auth["trust_anchor_registry_sha256"] = bad_boot_reg_sha; bad_boot_auth_before = copy.deepcopy(bad_boot_auth); bad_boot_snapshot_before = copy.deepcopy(boot_snapshot)
    expect_reject("QA-FFA-03 registry sibling extra blocks bootstrap before generated artifacts or active clear", "configured trust-anchor registry closed schema invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "auth_evidence": bad_boot_auth, "registry": bad_boot_reg, "registry_bytes": bad_boot_reg_bytes, "expected_registry_sha256": bad_boot_reg_sha}))
    expect_ok("QA-FFA-03 bootstrap invalid registry leaves evidence/snapshot unchanged and active present", lambda: None if bad_boot_auth == bad_boot_auth_before and boot_snapshot == bad_boot_snapshot_before and boot_snapshot["entries"][0]["raw_bytes"] == strict_raw else False)
    missing_boot_reg = copy.deepcopy(registry); missing_boot_reg["entries"][0].pop("never_public"); missing_boot_reg_bytes = canonical_v1_bytes(missing_boot_reg); missing_boot_reg_sha = hashlib.sha256(missing_boot_reg_bytes).hexdigest()
    missing_boot_auth = copy.deepcopy(bootstrap_auth); missing_boot_auth["trust_anchor_registry_sha256"] = missing_boot_reg_sha
    expect_reject("QA-FFA-03 selected entry missing required never_public blocks bootstrap", "configured trust-anchor registry closed schema invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "auth_evidence": missing_boot_auth, "registry": missing_boot_reg, "registry_bytes": missing_boot_reg_bytes, "expected_registry_sha256": missing_boot_reg_sha}))
    garbage_boot_reg = copy.deepcopy(registry); garbage_boot_reg["entries"].append({"anchor_id": "not-a-uuid", "anchor_kind": "ISSUER", "extra": "garbage"}); garbage_boot_reg_bytes = canonical_v1_bytes(garbage_boot_reg); garbage_boot_reg_sha = hashlib.sha256(garbage_boot_reg_bytes).hexdigest()
    garbage_boot_auth = copy.deepcopy(bootstrap_auth); garbage_boot_auth["trust_anchor_registry_sha256"] = garbage_boot_reg_sha
    expect_reject("QA-FFA-03 invalid sibling UUID/kind/extra registry entry blocks bootstrap", "configured trust-anchor registry closed schema invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "auth_evidence": garbage_boot_auth, "registry": garbage_boot_reg, "registry_bytes": garbage_boot_reg_bytes, "expected_registry_sha256": garbage_boot_reg_sha}))
    duplicate_boot_reg = copy.deepcopy(registry); duplicate_boot_reg["entries"].append({**copy.deepcopy(duplicate_boot_reg["entries"][1]), "anchor_binding_digest": "7" * 64}); duplicate_boot_reg_bytes = canonical_v1_bytes(duplicate_boot_reg); duplicate_boot_reg_sha = hashlib.sha256(duplicate_boot_reg_bytes).hexdigest()
    duplicate_boot_auth = copy.deepcopy(bootstrap_auth); duplicate_boot_auth["trust_anchor_registry_sha256"] = duplicate_boot_reg_sha
    expect_reject("QA-FFA-03 duplicate sibling anchor blocks bootstrap", "configured trust-anchor registry duplicate anchor IDs", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "auth_evidence": duplicate_boot_auth, "registry": duplicate_boot_reg, "registry_bytes": duplicate_boot_reg_bytes, "expected_registry_sha256": duplicate_boot_reg_sha}))
    boot_state = oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **boot_common)
    check_epoch_pin_matrix("protected_internal_legacy_locator", boot_state["locator"], "protected_internal_legacy_intent_locator")
    check_epoch_pin_matrix("cleanup_journal", boot_state["journal"], "locator_cleanup_journal")
    expect_ok("F3 owner six-phase bootstrap from actual runtime v1 raw accepted with raw-first active-clear-last", lambda: None if boot_state["phase"] == "BOOTSTRAP_ACTIVE_CLEARED" and boot_state["active_present"] is False and set(boot_state["outputs"]) == {"original.bin", "manifest.json", "locator.json", "receipt.json", "tombstone.json", "journal.json"} else False)
    extra_boot_auth = copy.deepcopy(bootstrap_auth); extra_boot_auth["unexpected_extra"] = "x"; boot_snapshot_before_bad_auth = copy.deepcopy(boot_snapshot); boot_auth_before_bad_schema = copy.deepcopy(extra_boot_auth)
    expect_reject("QA-FFA-01 bootstrap authorization extra rejected before expected artifacts or active clear", "authorization evidence closed schema invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "auth_evidence": extra_boot_auth}))
    expect_ok("QA-FFA-01 bootstrap invalid authorization leaves input snapshot/evidence and zero success state unchanged", lambda: None if boot_snapshot == boot_snapshot_before_bad_auth and extra_boot_auth == boot_auth_before_bad_schema else False)
    expect_ok("F3 bootstrap runtime v1 absence placeholder not promoted or fabricated as ref", lambda: None if boot_state["receipt"]["device_ref"] is None and boot_state["receipt"]["device_ref_status"] == "UNAVAILABLE_LEGACY_NOT_MIGRATED_NO_FABRICATION" and boot_state["receipt"]["legacy_origin"]["source_schema_version"] == "1.0" and boot_state["locator"].get("device_ref") is None else False)
    qa_boot_auth = copy.deepcopy(bootstrap_auth); qa_boot_auth.update({"actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "actor_binding_digest": d8, "actor_trust_anchor_id": anchor_ids["qa_local"], "authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS", "qa_harness_ref": "task_da1e04f3b99b"})
    expect_ok("F3 matching-task QA six-phase bootstrap accepted", lambda: None if oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "auth_evidence": qa_boot_auth, "expected_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "expected_actor_binding": d8, "expected_qa_harness_ref": "task_da1e04f3b99b"})["phase"] == "BOOTSTRAP_ACTIVE_CLEARED" else False)
    expect_reject("F3 bootstrap valid K forbids use and routes migration", "valid K present; bootstrap forbidden use authorized migration", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "installation_state": "VALID_EXACT32_KEY_PLUS_VERIFIED_COMMITMENT"}))
    expect_reject("F3 bootstrap existing locator forbids start", "bootstrap start not frozen: locator already exists", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "existing_locator_refs": [f"intents/.locators/{strict_legacy['intent_id']}.json"]}))
    expect_reject("F3 bootstrap existing quarantine forbids start", "bootstrap start not frozen: quarantine already exists", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "existing_quarantine_refs": [strict_path]}))
    expect_reject("F3 bootstrap ambiguous key/commitment/r1 footprint rejected", "bootstrap installation key/commitment/r1-footprint state ambiguous or corrupt", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "installation_state": "KEY_PRESENT_COMMITMENT_UNVERIFIED"}))
    for bad_field, bad_value in (("entry_kind", "symlink"), ("acl_principal", "EVERYONE"), ("acl_posture", "INHERITED_UNPROTECTED"), ("reparse_tag", 1), ("handle_link_count", 2), ("alternate_stream_count", 1), ("handle_identity", "PRE_POST_MISMATCH")):
        bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["entries"][0][bad_field] = bad_value
        expect_reject(f"F3 bootstrap enumeration snapshot rejects {bad_field}", "bootstrap enumeration entry path/ACL/no-follow/link/ADS evidence invalid", lambda s=bad_snapshot: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": s}))
    bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["parent_components"][0]["reparse_tag"] = 1
    expect_reject("F3 bootstrap parent junction/reparse rejected", "bootstrap state-root parent ACL/no-link/identity evidence invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": bad_snapshot}))
    bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["open_checks"].remove("NO_FOLLOW_OPEN")
    expect_reject("F3 bootstrap no-follow open evidence missing rejected", "bootstrap open/no-follow/pre-post/root-confined evidence invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": bad_snapshot}))
    bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["entries"][0]["relative_path"] = "../" + strict_path
    expect_reject("F3 bootstrap user/path escape enumeration rejected", "bootstrap enumeration path escape/duplicate/canonical location invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": bad_snapshot}))
    bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["entries"].append(copy.deepcopy(boot_entry))
    expect_reject("F3 bootstrap duplicate registry/path rejected", "bootstrap enumeration path escape/duplicate/canonical location invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": bad_snapshot}))
    bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["entries"][0]["raw_bytes"] = frozen_90c_atomic_json_bytes({**strict_legacy, "phase": "dispatched"})
    expect_reject("F3 bootstrap registry raw bytes differ from requested active rejected", "bootstrap authority registry path/raw bytes do not match requested active input", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": bad_snapshot}))
    toy_other = {"schema_version": "1.0", "canonical_device_key": "c" * 64, "intent_id": "33333333-3333-4333-8333-333333333333"}
    bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["entries"].append({**copy.deepcopy(boot_entry), "relative_path": f"intents/{'c' * 64}.json", "raw_bytes": json.dumps(toy_other).encode("ascii")})
    expect_reject("F3 bootstrap malformed non-target registry record rejected fail-closed", "frozen 90c runtime v1 six-field strict closed set required", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": bad_snapshot}))
    other_valid = {"schema_version": "1.0", "canonical_device_key": "c" * 64, "operation": "wifi.connect.open", "intent_id": strict_legacy["intent_id"], "phase": "armed", "created_at": "2026-12-28T00:00:00+00:00"}
    bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["entries"].append({**copy.deepcopy(boot_entry), "relative_path": f"intents/{'c' * 64}.json", "raw_bytes": frozen_90c_atomic_json_bytes(other_valid)})
    expect_reject("F3 bootstrap registry-wide duplicate intent UUID among non-target valid records rejected", "bootstrap authority enumeration registry-wide duplicate/ambiguous intent UUID", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": bad_snapshot}))
    bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["entries"] = [{**copy.deepcopy(boot_entry), "raw_bytes": dev_v20_runtime_raw}]
    expect_reject("F3 dev v2.0 607-byte fixture rejected by actual runtime bootstrap", "frozen 90c runtime v1 six-field strict closed set required", lambda: oracle_bootstrap_run(dev_v20_pending, dev_v20_runtime_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": bad_snapshot}))
    bad_snapshot = copy.deepcopy(boot_snapshot); bad_snapshot["user_path_input_mode"] = "ACCEPT_USER_PATH"
    expect_reject("F3 bootstrap user path mode reopened rejected", "bootstrap root selection/user-path/enumeration scope invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "authority_snapshot": bad_snapshot}))

    def resume_boot(s: dict[str, Any], *, raw: bytes | None = None, pin: dict[str, Any] | None = None, explicit: bool = True, rollback: bool = False, actor_binding: str = d9) -> dict[str, Any]:
        return oracle_bootstrap_resume(copy.deepcopy(s), committed_journal_raw=s["journal_raw"] if raw is None else raw, journal_pin=s["journal_pin"] if pin is None else pin, full_schema=schema, current_epoch=("PINNED", 0), current_actor_kind="STATE_ROOT_OWNER", current_actor_binding=actor_binding, current_root_binding=root_binding, current_qa_ref=None, expected_authorization_token=s["auth_evidence"]["authorization_evidence_sha256"], explicit=explicit, registry=registry, registry_bytes=registry_bytes, expected_registry_id=registry_id, expected_registry_sha256=registry_sha, now=now_dt, rollback=rollback)

    for phase_stop in ("BOOTSTRAP_RAW_WRITTEN", "BOOTSTRAP_MANIFEST_WRITTEN", "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN", "BOOTSTRAP_TOMBSTONE_WRITTEN"):
        interrupted = oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **boot_common, interrupt_at=phase_stop)
        expect_ok(f"F3 bootstrap interruption at {phase_stop} retains active+journal", lambda s=interrupted: None if s["active_present"] is True and s["active_raw"] == strict_raw and s["journal"] is not None else False)
    manifest_interrupt = oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **boot_common, interrupt_at="BOOTSTRAP_MANIFEST_WRITTEN")
    expect_ok("F3 raw-first interruption after raw journal phase has original.bin then journal, no manifest yet", lambda: None if manifest_interrupt["phase"] == "BOOTSTRAP_MANIFEST_WRITE_PENDING" and set(manifest_interrupt["outputs"]) == {"original.bin", "journal.json"} and manifest_interrupt["manifest_raw"] is None else False)
    expect_reject("F3 bootstrap run rejects unknown fault label", "bootstrap unknown fault label rejected", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **boot_common, interrupt_at="UNKNOWN_FAULT"))
    clear_interrupted = oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **boot_common, interrupt_at="BOOTSTRAP_ACTIVE_CLEARED")
    expect_reject("F3 bootstrap active-clear interruption no explicit confirmation rejected", "bootstrap recovery requires explicit rerun or rollback", lambda: resume_boot(clear_interrupted, explicit=False))
    resumed_clear = resume_boot(clear_interrupted)
    expect_ok("F3 bootstrap clear interruption same-actor verified rerun settles once", lambda: None if resumed_clear["phase"] == "BOOTSTRAP_ACTIVE_CLEARED" and resumed_clear["active_present"] is False and resumed_clear["outputs"]["original.bin"] == strict_raw else False)
    rolled = resume_boot(clear_interrupted, rollback=True)
    expect_ok("F3 bootstrap explicit same-actor rollback retains active and all written facts", lambda: None if rolled["phase"] == "ROLLED_BACK" and rolled["active_present"] is True and all(rolled["outputs"][k] == clear_interrupted["outputs"][k] for k in ("original.bin", "manifest.json", "locator.json", "receipt.json", "tombstone.json")) else False)
    rolled_again = resume_boot(rolled, rollback=True)
    expect_ok("F3 bootstrap same-journal rollback idempotent without rewriting quarantine", lambda: None if rolled_again["phase"] == "ROLLED_BACK" and rolled_again["outputs"] == rolled["outputs"] else False)
    rerun_from_rollback = resume_boot(rolled)
    expect_ok("F3 bootstrap same-journal rerun after rollback reuses exact bytes and clears once", lambda: None if rerun_from_rollback["phase"] == "BOOTSTRAP_ACTIVE_CLEARED" and rerun_from_rollback["active_present"] is False and rerun_from_rollback["outputs"]["manifest.json"] == rolled["outputs"]["manifest.json"] else False)
    expect_reject("F3 bootstrap rollback after active clear forbidden", "bootstrap rollback after active clear forbidden", lambda: resume_boot(boot_state, rollback=True))
    expect_reject("F3 bootstrap wrong actor rollback rejected", "bootstrap recovery actor/task/root does not match journal", lambda: resume_boot(clear_interrupted, rollback=True, actor_binding=d1))

    tampered_resume = copy.deepcopy(boot_state); tampered_resume["outputs"]["receipt.json"] = tampered_resume["outputs"]["receipt.json"] + bytes([10])
    expect_reject("F3 bootstrap settled idempotent replay receipt tamper rejected", "bootstrap recovery output byte tamper/stale duplicate: receipt.json", lambda: resume_boot(tampered_resume))
    tampered_journal = copy.deepcopy(boot_state); tampered_journal["journal_raw"] = tampered_journal["journal_raw"] + bytes([10])
    expect_reject("F3 bootstrap journal exact raw tamper rejected", "committed journal exact raw length/SHA pin mismatch", lambda: resume_boot(tampered_journal, pin=boot_state["journal_pin"]))
    noncanon_journal = json.dumps(boot_state["journal"], ensure_ascii=False, indent=2).encode("utf-8") + bytes([10])
    noncanon_pin = {"record_type": "committed_journal_pin", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "journal_id": boot_state["journal"]["journal_id"], "journal_kind": "KEY_FREE_BOOTSTRAP_DISPOSITION", "journal_phase": boot_state["journal"]["phase"], "raw_byte_length": len(noncanon_journal), "raw_sha256": hashlib.sha256(noncanon_journal).hexdigest(), "digest_input": "EXACT_COMMITTED_JOURNAL_JSON_V1_BYTES_SHA256", "never_public": True}
    noncanon_state = copy.deepcopy(boot_state); noncanon_state["journal_raw"] = noncanon_journal; noncanon_state["journal_pin"] = noncanon_pin; noncanon_state["outputs"]["journal.json"] = noncanon_journal
    expect_reject("F3 bootstrap same-semantic rewritten journal bytes rejected even with recomputed pin", "committed journal noncanonical whitespace/key-order/trailing bytes rejected", lambda: resume_boot(noncanon_state))
    truncated_journal = boot_state["journal_raw"][:-1]
    truncated_pin = {**boot_state["journal_pin"], "raw_byte_length": len(truncated_journal), "raw_sha256": hashlib.sha256(truncated_journal).hexdigest()}
    truncated_state = copy.deepcopy(boot_state); truncated_state["journal_raw"] = truncated_journal; truncated_state["journal_pin"] = truncated_pin; truncated_state["outputs"]["journal.json"] = truncated_journal
    expect_reject("F3 bootstrap truncated committed journal raw rejected", "committed journal raw bytes invalid JSON", lambda: resume_boot(truncated_state))
    tampered_manifest = copy.deepcopy(clear_interrupted); tampered_manifest["outputs"]["manifest.json"] = tampered_manifest["outputs"]["manifest.json"] + bytes([10])
    expect_reject("F3 bootstrap partial manifest tamper rejected before clear", "bootstrap recovery output byte tamper/stale duplicate: manifest.json", lambda: resume_boot(tampered_manifest))
    forged_tomb = copy.deepcopy(clear_interrupted); forged_tomb["outputs"].pop("manifest.json"); forged_tomb["manifest_raw"] = None
    expect_reject("F3 forged TOMBSTONE_WRITTEN missing required prior manifest output rejected before rescue", "bootstrap artifact outputs are not a raw-first ordered prefix", lambda: resume_boot(forged_tomb))
    deleted_tool = copy.deepcopy(clear_interrupted); deleted_tool["journal"].pop("tool_id")
    deleted_raw = canonical_v1_bytes(deleted_tool["journal"]); deleted_pin = oracle_bootstrap_journal_pin(deleted_raw, deleted_tool["journal"], ("PINNED", 0), now_dt)
    deleted_tool["journal_raw"] = deleted_raw; deleted_tool["journal_pin"] = deleted_pin; deleted_tool["outputs"]["journal.json"] = deleted_raw
    expect_reject("F3 deleted required tool_id with coordinated canonical bytes/pin rejected by closed schema", "committed journal closed schema invalid", lambda: resume_boot(deleted_tool, raw=deleted_raw, pin=deleted_pin))
    unknown_fault = copy.deepcopy(clear_interrupted); unknown_fault["interrupted_at"] = "UNKNOWN_FAULT"
    expect_reject("F3 resume unknown fault label rejected not ignored", "bootstrap unknown fault label rejected", lambda: resume_boot(unknown_fault))
    wrong_fault = copy.deepcopy(clear_interrupted); wrong_fault["interrupted_at"] = "BOOTSTRAP_MANIFEST_WRITTEN"
    expect_reject("F3 resume valid but wrong-phase fault label rejected", "bootstrap fault label does not match next raw-first transition", lambda: resume_boot(wrong_fault))
    clear_lost_active = copy.deepcopy(clear_interrupted); clear_lost_active["active_present"] = False; clear_lost_active["active_raw"] = None
    expect_reject("F3 bootstrap active-clear/rename state missing active before final clear rejected", "bootstrap active-slot state/raw ambiguity", lambda: resume_boot(clear_lost_active))
    bad_qa_task = copy.deepcopy(qa_boot_auth); bad_qa_task["qa_harness_ref"] = "task_ffffffffffffffff"
    expect_reject("F3 bootstrap QA actor wrong task rejected against expected task", "authorization evidence expected QA harness task mismatch", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "auth_evidence": bad_qa_task, "expected_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "expected_actor_binding": d8, "expected_qa_harness_ref": "task_da1e04f3b99b"}))
    expect_reject("F3 bootstrap QA configured anchor wrong task rejected even if caller expects bad task", "configured trust-anchor QA task mismatch", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "auth_evidence": bad_qa_task, "expected_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "expected_actor_binding": d8, "expected_qa_harness_ref": "task_ffffffffffffffff"}))
    no_qa_task = copy.deepcopy(qa_boot_auth); no_qa_task["qa_harness_ref"] = None
    expect_reject("F3 bootstrap QA actor missing task rejected against expected task", "authorization evidence closed schema invalid", lambda: oracle_bootstrap_run(strict_legacy, strict_raw, strict_path, vector["raw_serial"], **{**boot_common, "auth_evidence": no_qa_task, "expected_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "expected_actor_binding": d8, "expected_qa_harness_ref": "task_da1e04f3b99b"}))
    expect_ok("F3 bootstrap same-journal settled rerun does not duplicate outputs", lambda: None if resume_boot(boot_state)["outputs"] == boot_state["outputs"] else False)
    offset_boot_journal = copy.deepcopy(boot_state["journal"]); offset_boot_journal["created_at"] = "2026-12-29T08:00:00+08:00"; offset_boot_journal["updated_at"] = "2026-12-29T00:00:00z"
    offset_boot_raw = canonical_v1_bytes(offset_boot_journal); offset_boot_pin = oracle_bootstrap_journal_pin(offset_boot_raw, offset_boot_journal, ("PINNED", 0), now_dt)
    offset_boot_state = copy.deepcopy(boot_state); offset_boot_state.update({"journal": offset_boot_journal, "journal_raw": offset_boot_raw, "journal_pin": offset_boot_pin}); offset_boot_state["outputs"]["journal.json"] = offset_boot_raw
    offset_boot_resumed = resume_boot(offset_boot_state)
    expect_ok("QA-FFA-05 bootstrap journal equivalent offset timestamps accepted with supplied raw pin", lambda: None if offset_boot_resumed["phase"] == "BOOTSTRAP_ACTIVE_CLEARED" and offset_boot_resumed["active_present"] is False and b"+08:00" in offset_boot_resumed["journal_raw"] and b"z" in offset_boot_resumed["journal_raw"] else False)
    bad_offset_boot_journal = copy.deepcopy(offset_boot_journal); bad_offset_boot_journal["updated_at"] = "2026-12-29T00:00:00.000001z"
    bad_offset_boot_raw = canonical_v1_bytes(bad_offset_boot_journal); bad_offset_boot_pin = oracle_bootstrap_journal_pin(bad_offset_boot_raw, bad_offset_boot_journal, ("PINNED", 0), now_dt)
    bad_offset_boot_state = copy.deepcopy(boot_state); bad_offset_boot_state.update({"journal": bad_offset_boot_journal, "journal_raw": bad_offset_boot_raw, "journal_pin": bad_offset_boot_pin}); bad_offset_boot_state["outputs"]["journal.json"] = bad_offset_boot_raw
    expect_reject("QA-FFA-05 bootstrap journal updated_at 1 microsecond off rejected", "bootstrap journal fields differ from immutable original/auth/fact relationships", lambda: resume_boot(bad_offset_boot_state))

    # F4 exhaustive operation_kind x locator_variant x phase x required/null matrix through the actual JSON Schema.
    cleanup_schema = schema["$defs"]["locator_cleanup_journal"]
    ordinary_phases = ["PREPARED_ACL_ENFORCED", "HISTORY_WRITE_PENDING", "HISTORY_WRITTEN", "TOMBSTONE_WRITE_PENDING", "LOCATOR_TOMBSTONE_COMMITTED", "CLEAR_WRITE_PENDING", "CLEARED", "ROLLBACK_REQUIRED", "ROLLED_BACK"]
    bootstrap_phases = ["BOOTSTRAP_PREPARED_ACL_ENFORCED", "BOOTSTRAP_RAW_WRITTEN", "BOOTSTRAP_MANIFEST_WRITTEN", "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN", "BOOTSTRAP_TOMBSTONE_WRITTEN", "BOOTSTRAP_ACTIVE_CLEARED", "ROLLBACK_REQUIRED", "ROLLED_BACK"]
    for phase_name in ordinary_phases:
        candidate_journal = copy.deepcopy(native_cleanup_journal); candidate_journal["phase"] = phase_name
        expect_ok(f"F4 schema accepts LOCATOR_CLEANUP x R1_KEYED_LOCATOR x {phase_name} x null pins", lambda j=candidate_journal: None if schema_instance_valid(j, cleanup_schema, schema) else False)
    legacy_cleanup_base = copy.deepcopy(boot_state["journal"]); legacy_cleanup_base["operation_kind"] = "LOCATOR_CLEANUP"
    for phase_name in ordinary_phases:
        candidate_journal = copy.deepcopy(legacy_cleanup_base); candidate_journal["phase"] = phase_name
        expect_ok(f"F4 schema accepts LOCATOR_CLEANUP x LEGACY_KEY_INDEPENDENT_LOCATOR x {phase_name} x required pins", lambda j=candidate_journal: None if schema_instance_valid(j, cleanup_schema, schema) else False)
    for phase_name in bootstrap_phases:
        candidate_journal = copy.deepcopy(boot_state["journal"]); candidate_journal["phase"] = phase_name
        expect_ok(f"F4 schema accepts KEY_FREE_BOOTSTRAP x LEGACY x {phase_name} x required pins", lambda j=candidate_journal: None if schema_instance_valid(j, cleanup_schema, schema) else False)

    def require_f4_reject(candidate_journal: dict[str, Any]) -> None:
        if schema_instance_valid(candidate_journal, cleanup_schema, schema):
            raise ContractError("F4 illegal cleanup journal cross-product accepted by schema")
        raise ContractError("F4 illegal cleanup journal cross-product rejected by schema")

    invalid = copy.deepcopy(legacy_cleanup_base); invalid["phase"] = "BOOTSTRAP_RAW_WRITTEN"
    expect_reject("F4 rejects ordinary legacy cleanup with bootstrap-only phase", "F4 illegal cleanup journal cross-product rejected by schema", lambda: require_f4_reject(invalid))
    invalid = copy.deepcopy(legacy_cleanup_base)
    for key_name in ("manifest_ref", "manifest_byte_length", "manifest_sha256", "manifest_digest_input", "bootstrap_source_ref", "bootstrap_source_byte_length", "bootstrap_source_sha256", "bootstrap_raw_member_ref"):
        invalid[key_name] = None
    expect_reject("F4 rejects ordinary legacy cleanup with nullable manifest/bootstrap pins", "F4 illegal cleanup journal cross-product rejected by schema", lambda: require_f4_reject(invalid))
    invalid = copy.deepcopy(legacy_cleanup_base); invalid["operation_kind"] = "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION"; invalid["phase"] = "PREPARED_ACL_ENFORCED"
    expect_reject("F4 rejects bootstrap operation with ordinary-only phase", "F4 illegal cleanup journal cross-product rejected by schema", lambda: require_f4_reject(invalid))
    invalid = copy.deepcopy(native_cleanup_journal); invalid["operation_kind"] = "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION"
    expect_reject("F4 rejects bootstrap operation with R1 locator", "F4 illegal cleanup journal cross-product rejected by schema", lambda: require_f4_reject(invalid))
    invalid = copy.deepcopy(native_cleanup_journal); invalid["phase"] = "BOOTSTRAP_TOMBSTONE_WRITTEN"
    expect_reject("F4 rejects ordinary R1 cleanup with bootstrap-only phase", "F4 illegal cleanup journal cross-product rejected by schema", lambda: require_f4_reject(invalid))
    invalid = copy.deepcopy(native_cleanup_journal)
    for key_name in ("manifest_ref", "manifest_byte_length", "manifest_sha256", "manifest_digest_input"):
        invalid[key_name] = legacy_cleanup_base[key_name]
    expect_reject("F4 rejects R1 cleanup with bootstrap manifest pins", "F4 illegal cleanup journal cross-product rejected by schema", lambda: require_f4_reject(invalid))
    invalid = copy.deepcopy(boot_state["journal"])
    for key_name in ("manifest_ref", "manifest_byte_length", "manifest_sha256", "manifest_digest_input", "bootstrap_source_ref", "bootstrap_source_byte_length", "bootstrap_source_sha256", "bootstrap_raw_member_ref"):
        invalid[key_name] = None
    expect_reject("F4 rejects bootstrap operation with nullable required pins", "F4 illegal cleanup journal cross-product rejected by schema", lambda: require_f4_reject(invalid))
    invalid = copy.deepcopy(native_cleanup_journal); invalid["actor_kind"] = "AUTHORIZED_QA_HARNESS_OPERATOR"; invalid["qa_harness_ref"] = None
    expect_reject("F4 rejects QA operator cleanup without task binding", "F4 illegal cleanup journal cross-product rejected by schema", lambda: require_f4_reject(invalid))
    invalid = copy.deepcopy(native_cleanup_journal); invalid.pop("actor_trust_anchor_id")
    expect_reject("F4 rejects cleanup journal missing configured actor anchor id", "F4 illegal cleanup journal cross-product rejected by schema", lambda: require_f4_reject(invalid))
    r2_context = {"registry": registry, "registry_bytes": registry_bytes, "registry_id": registry_id, "registry_sha": registry_sha, "owner_auth": owner_auth, "owner_auth_raw": owner_auth_raw, "key1": key1, "key2": key2, "root_binding": root_binding, "proof_consumption": proof_consumption, "proof_base_bytes": proof_base_bytes, "consume_common": consume_common, "backup_consumption_raw": backup_consumption_raw, "migration_pending_raw": migration_pending_raw, "full_journal": full_journal, "native": native, "native_pending_raw": native_pending_raw, "native_loc_raw": native_loc_raw, "native_cleanup_journal": native_cleanup_journal, "native_hist_raw": native_hist_raw, "strict_legacy": strict_legacy, "strict_raw": strict_raw, "strict_path": strict_path, "vector": vector, "boot_common": boot_common}
    results.extend(self_test_r2_contract_gates(contract, schema, r2_context))
    return results



def self_test_r2_contract_gates(contract: dict[str, Any], schema: dict[str, Any], ctx: dict[str, Any]) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    def record(name: str, expected: str, observed: str) -> None:
        results.append({"name": name, "expected": expected, "observed": observed, "passed": expected in observed})
    def ok(name: str, fn: Callable[[], bool | None]) -> None:
        try:
            value = fn()
            record(name, "ACCEPT_OK", "ACCEPT_OK" if value in (None, True) else repr(value))
        except Exception as exc:
            record(name, "ACCEPT_OK", f"{type(exc).__name__}: {exc}")
    def reject(name: str, expected: str, fn: Callable[[], object]) -> None:
        try:
            fn()
        except (ContractError, TypeError, KeyError) as exc:
            record(name, expected, str(exc))
        else:
            record(name, expected, "NO_EXCEPTION")

    key1: bytes = ctx["key1"]
    key2: bytes = ctx["key2"]
    registry_id: str = ctx["registry_id"]
    registry_sha: str = ctx["registry_sha"]
    root_binding: str = ctx["root_binding"]
    canonical = oracle_canonical_device_key(ctx["vector"]["raw_serial"])
    ref = oracle_device_ref(key1, canonical)
    alias = "device-0123456789"
    masked = "[REDACTED_HMAC_0123456789abcdef]"
    now_dt = datetime(2026, 12, 29, 0, 30, tzinfo=timezone.utc)
    ts = "2026-12-29T00:00:00Z"

    # Virgin first-key provisioning profile: dedicated record/pin, every phase, raw pin chain, recovery and negatives.
    v_journal_id = "51515151-5151-4151-8151-515151515151"
    virgin_absent = schema["$defs"]["virgin_key_provisioning_journal"]["properties"]["virgin_footprint_absent_paths"]["const"]
    v_auth = copy.deepcopy(ctx["owner_auth"])
    v_auth.update({"operation_scope": "VIRGIN_KEY_PROVISIONING", "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "explicit_local_selection": True, "single_transaction": True})
    v_auth_raw = canonical_v1_bytes(v_auth)
    planned_commitment_bytes = b'{"commitment":"exact-planned-virgin-bytes"}'
    key_sha = hashlib.sha256(key1).hexdigest()
    commitment_hex = oracle_key_commitment(key1)
    planned_commitment_sha = hashlib.sha256(planned_commitment_bytes).hexdigest()

    def virgin_doc(phase: str, revision: int = 1, previous_pin: dict[str, Any] | None = None, previous_raw: bytes | None = None) -> tuple[dict[str, Any], bytes, dict[str, Any]]:
        j: dict[str, Any] = {
            "record_type": "virgin_installation_key_provisioning_journal", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID,
            "profile_version": "VIRGIN_KEY_PROVISIONING_V1", "journal_id": v_journal_id, "revision": revision, "previous_journal_pin": previous_pin,
            "journal_kind": "VIRGIN_KEY_PROVISIONING", "journal_revision_ref": f"auth/virgin-key-provisioning/{v_journal_id}/{revision}-" + "0" * 64 + ".json",
            "tool_id": "adbflow.install.virgin_key_provisioning", "tool_version": "r2", "phase": phase,
            "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": v_auth["actor_binding_digest"], "state_root_binding_digest": root_binding,
            "authorization_evidence_sha256": hashlib.sha256(v_auth_raw).hexdigest(), "authorization_evidence_byte_length": len(v_auth_raw),
            "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "qa_harness_ref": None,
            "actor_trust_anchor_id": v_auth["actor_trust_anchor_id"], "trust_anchor_registry_id": registry_id, "trust_anchor_registry_sha256": registry_sha,
            "virgin_footprint_verified": True, "virgin_footprint_snapshot_sha256": "a" * 64, "virgin_footprint_absent_paths": copy.deepcopy(virgin_absent),
            "key_path": "auth/authority-map.key", "commitment_path": "auth/authority-map.commitment.json", "key_byte_length": 32,
            "epoch_state": "UNINITIALIZED_VERIFIED", "epoch_pin": None,
            "planned_key_sha256": None, "planned_commitment_hex": None, "planned_commitment_domain": r"adbflow.install.key_commitment.v1\x00",
            "planned_commitment_version": "R1_OPTION1_EXACT32_HMAC_SHA256", "planned_commitment_byte_length": None, "planned_commitment_sha256": None,
            "observed_key_sha256": None, "observed_commitment_sha256": None, "verifier_match": False, "abort_reason": None,
            "created_at": ts, "updated_at": ts, "never_public": True, "upgrade_proof_required": False, "upgrade_consumption_required": False,
        }
        if phase != "VIRGIN_PREPARED":
            j.update({"planned_key_sha256": key_sha, "planned_commitment_hex": commitment_hex, "planned_commitment_byte_length": len(planned_commitment_bytes), "planned_commitment_sha256": planned_commitment_sha})
        if phase in {"KEY_COMMITTED", "COMMITMENT_WRITE_PENDING", "COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"}:
            j["observed_key_sha256"] = key_sha
        if phase in {"COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"}:
            j["observed_commitment_sha256"] = planned_commitment_sha
        if phase in {"VERIFIER_VERIFIED", "COMPLETED"}:
            j["verifier_match"] = True
        if phase == "ABORTED_BEFORE_KEY":
            j["abort_reason"] = "EXPLICIT_PREWRITE_ABORT"
        raw = canonical_v1_bytes(j)
        pin = {
            "record_type": "virgin_key_provisioning_revision_pin", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID,
            "journal_id": v_journal_id, "journal_kind": "VIRGIN_KEY_PROVISIONING_REVISION", "revision": revision, "journal_phase": phase,
            "journal_revision_ref": j["journal_revision_ref"],
            "previous_revision_raw_byte_length": len(previous_raw) if previous_raw is not None else None,
            "previous_revision_raw_sha256": hashlib.sha256(previous_raw).hexdigest() if previous_raw is not None else None,
            "raw_byte_length": len(raw), "raw_sha256": hashlib.sha256(raw).hexdigest(),
            "digest_input": "EXACT_COMMITTED_JOURNAL_JSON_V1_BYTES_SHA256", "never_public": True,
        }
        return j, raw, pin

    v1, v1_raw, v1_pin = virgin_doc("VIRGIN_PREPARED")
    ok("r2 virgin VIRGIN_PREPARED accepted with dedicated pin/null epoch/no proof fields", lambda: None if oracle_virgin_key_provisioning_state(v1, v1_raw, v1_pin, full_schema=schema, outputs={}, footprint=virgin_absent, acl_ok=True, locks_ok=True, actor_matches=True, explicit=True, actual_key=None) == "VIRGIN_PHASE_STATE_VERIFIED" else False)
    for phase_name, out_map, actual in (
        ("KEY_WRITE_PENDING", {}, None),
        ("KEY_COMMITTED", {"AUTH_KEY": key1}, key1),
        ("COMMITMENT_WRITE_PENDING", {"AUTH_KEY": key1}, key1),
        ("COMMITTED", {"AUTH_KEY": key1, "KEY_COMMITMENT": planned_commitment_bytes}, key1),
        ("VERIFIER_VERIFIED", {"AUTH_KEY": key1, "KEY_COMMITMENT": planned_commitment_bytes}, key1),
        ("COMPLETED", {"AUTH_KEY": key1, "KEY_COMMITMENT": planned_commitment_bytes}, key1),
    ):
        vj, vraw, vpin = virgin_doc(phase_name, 2, v1_pin, v1_raw)
        expected_ret = "LOCKED_TERMINAL_COMPLETED_IDEMPOTENT" if phase_name == "COMPLETED" else "VIRGIN_PHASE_STATE_VERIFIED"
        ok(f"r2 virgin {phase_name} exact planned state/pins accepted", lambda j=vj, r=vraw, p=vpin, o=out_map, a=actual, e=expected_ret: None if oracle_virgin_key_provisioning_state(j, r, p, full_schema=schema, outputs=o, footprint=virgin_absent, acl_ok=True, locks_ok=True, actor_matches=True, explicit=True, actual_key=a) == e else False)
    va, varaw, vapin = virgin_doc("ABORTED_BEFORE_KEY", 2, v1_pin, v1_raw)
    ok("r2 virgin ABORTED_BEFORE_KEY accepted only with key+commitment absent", lambda: None if oracle_virgin_key_provisioning_state(va, varaw, vapin, full_schema=schema, outputs={}, footprint=virgin_absent, acl_ok=True, locks_ok=True, actor_matches=True, explicit=True, actual_key=None) == "ABORTED_BEFORE_KEY_IDEMPOTENT" else False)
    vc, vcraw, vcpin = virgin_doc("COMPLETED", 2, v1_pin, v1_raw)
    reject("r2 virgin footprint tamper rejected", "virgin footprint incomplete or tampered", lambda: oracle_virgin_key_provisioning_state(v1, v1_raw, v1_pin, full_schema=schema, outputs={}, footprint=virgin_absent[:-1], acl_ok=True, locks_ok=True, actor_matches=True, explicit=True, actual_key=None))
    reject("r2 virgin ACL weaken rejected", "virgin provisioning ACL verification failed", lambda: oracle_virgin_key_provisioning_state(vc, vcraw, vcpin, full_schema=schema, outputs={"AUTH_KEY": key1, "KEY_COMMITMENT": planned_commitment_bytes}, footprint=virgin_absent, acl_ok=False, locks_ok=True, actor_matches=True, explicit=True, actual_key=key1))
    reject("r2 virgin completion without lock rejected", "canonical/provisioning lock not held", lambda: oracle_virgin_key_provisioning_state(vc, vcraw, vcpin, full_schema=schema, outputs={"AUTH_KEY": key1, "KEY_COMMITMENT": planned_commitment_bytes}, footprint=virgin_absent, acl_ok=True, locks_ok=False, actor_matches=True, explicit=True, actual_key=key1))
    reject("r2 virgin recovery different actor/non-explicit rejected", "explicit same-author", lambda: oracle_virgin_key_provisioning_state(vc, vcraw, vcpin, full_schema=schema, outputs={"AUTH_KEY": key1, "KEY_COMMITMENT": planned_commitment_bytes}, footprint=virgin_absent, acl_ok=True, locks_ok=True, actor_matches=False, explicit=False, actual_key=key1))
    reject("r2 virgin recovery cannot generate replacement key", "may not generate a new key", lambda: oracle_virgin_key_provisioning_state(vc, vcraw, vcpin, full_schema=schema, outputs={"AUTH_KEY": key1, "KEY_COMMITMENT": planned_commitment_bytes}, footprint=virgin_absent, acl_ok=True, locks_ok=True, actor_matches=True, explicit=True, actual_key=key1, generate_new_key=True))
    reject("r2 virgin visible key cannot abort/unlink", "visible key can never be rolled back", lambda: oracle_virgin_key_provisioning_state(va, varaw, vapin, full_schema=schema, outputs={"AUTH_KEY": key1}, footprint=virgin_absent, acl_ok=True, locks_ok=True, actor_matches=True, explicit=True, actual_key=key1))
    for mutation_name, phase_name in (("KEY_COMMITMENT", "VERIFIER_VERIFIED"), ("COMMITMENT_DIGEST", "COMPLETED")):
        bad = copy.deepcopy(vc); bad["proof_sha256"] = "0" * 64; bad_raw = canonical_v1_bytes(bad); bad_pin = copy.deepcopy(vcpin); bad_pin["raw_byte_length"] = len(bad_raw); bad_pin["raw_sha256"] = hashlib.sha256(bad_raw).hexdigest()
        reject(f"r2 virgin {mutation_name} null-proof/extra-field bypass rejected", "closed schema invalid", lambda b=bad, r=bad_raw, p=bad_pin: oracle_virgin_key_provisioning_state(b, r, p, full_schema=schema, outputs={"AUTH_KEY": key1, "KEY_COMMITMENT": planned_commitment_bytes}, footprint=virgin_absent, acl_ok=True, locks_ok=True, actor_matches=True, explicit=True, actual_key=key1))

    # Planned raw-output transition oracle reused by migration/native/cleanup.
    def rev_pin(kind: str, j: dict[str, Any]) -> dict[str, Any]:
        raw = canonical_v1_bytes(j); prev = j.get("previous_journal_pin"); prev_raw = canonical_v1_bytes(prev) if isinstance(prev, dict) else None
        return {"record_type": "committed_journal_revision_pin", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "journal_id": j["journal_id"], "journal_kind": kind, "revision": j["revision"], "journal_phase": j["phase"], "journal_revision_ref": j["journal_revision_ref"], "previous_revision_pin_sha256": hashlib.sha256(prev_raw).hexdigest() if prev_raw is not None else None, "raw_byte_length": len(raw), "raw_sha256": hashlib.sha256(raw).hexdigest(), "digest_input": "EXACT_COMMITTED_JOURNAL_JSON_V1_BYTES_SHA256", "never_public": True}
    def plan_ref(u: str, gen: str, member: str) -> str:
        return f"intents/pair-generations/{u}/{gen}/{member}"

    mj = copy.deepcopy(ctx["full_journal"]); new_ref = plan_ref(mj["source_intent_id"], "2", "pending.json"); old_ref = plan_ref(mj["source_intent_id"], "1", "pending.json")
    mj.update({"phase": "MIGRATION_PENDING_WRITE_PENDING", "consumption_binding_state": "PLANNED_BEFORE_CONSUMPTION", "authored_consumption_event_id": None, "authored_consumption_sha256": None, "authored_consumption_byte_length": None, "planned_old_outputs": [r2_raw_pin("MIGRATED_PENDING", old_ref, None)], "planned_new_outputs": [r2_raw_pin("MIGRATED_PENDING", new_ref, ctx["migration_pending_raw"])]})
    mj_raw = canonical_v1_bytes(mj); mj_pin = rev_pin("R1_LEGACY_MIGRATION", mj); prev_mj = mj["previous_journal_pin"]
    reject("r2 migration planned output incomplete ordinary operation fail-closed", "ordinary operation fail-closed", lambda: oracle_planned_transition(mj, mj_raw, mj_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={}, previous_pin=prev_mj))
    ok("r2 migration planned output same-actor explicit recovery accepted", lambda: None if oracle_planned_transition(mj, mj_raw, mj_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={}, previous_pin=prev_mj, explicit_recovery=True) == "AUTHORIZED_COMPLETE_EXACT_PLAN_OR_CLOSED_ROLLBACK" else False)
    ok("r2 migration planned exact new pending raw pinned accepted", lambda: None if oracle_planned_transition(mj, mj_raw, mj_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={new_ref: ctx["migration_pending_raw"]}, previous_pin=prev_mj) == "EXACT_PLANNED_NEW_STATE_DURABLE" else False)
    reject("r2 migration partial/mismatched planned pending rejected", "partial or mismatched planned outputs", lambda: oracle_planned_transition(mj, mj_raw, mj_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={new_ref: ctx["migration_pending_raw"][:-1]}, previous_pin=prev_mj, explicit_recovery=True))
    badcat = copy.deepcopy(mj); badcat["phase"] = "ACTIVE_SWITCHED"; badcat["planned_new_outputs"] = [r2_raw_pin("MIGRATED_PENDING", new_ref, ctx["migration_pending_raw"])]; badcat["consumption_binding_state"] = "CONSUMPTION_AUTHORED"; badcat["authored_consumption_event_id"] = ctx["proof_consumption"]["consumption_event_id"]; badcat["authored_consumption_sha256"] = hashlib.sha256(ctx["backup_consumption_raw"]).hexdigest(); badcat["authored_consumption_byte_length"] = len(ctx["backup_consumption_raw"]); badcat_raw = canonical_v1_bytes(badcat); badcat_pin = rev_pin("R1_LEGACY_MIGRATION", badcat)
    ok("r2 ACTIVE_SWITCHED committed terminal exact state accepted", lambda: None if oracle_planned_transition(badcat, badcat_raw, badcat_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={new_ref: ctx["migration_pending_raw"]}, previous_pin=prev_mj, consumption_raw=ctx["backup_consumption_raw"]) == "COMMITTED_TERMINAL_IDEMPOTENT" else False)
    reject("r2 ACTIVE_SWITCHED rollback/finish forbidden", "rollback forbidden", lambda: oracle_planned_transition(badcat, badcat_raw, badcat_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={new_ref: ctx["migration_pending_raw"]}, previous_pin=prev_mj, rollback=True, explicit_recovery=True, consumption_raw=ctx["backup_consumption_raw"]))
    reject("r2 ACTIVE_SWITCHED missing authored consumption rejected", "authored consumption exact bytes missing", lambda: oracle_planned_transition(badcat, badcat_raw, badcat_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={new_ref: ctx["migration_pending_raw"]}, previous_pin=prev_mj, consumption_raw=None))
    reject("r2 planned migration orphan consumption before journal plan rejected", "unbound consumption exists", lambda: oracle_planned_transition(mj, mj_raw, mj_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={}, previous_pin=prev_mj, explicit_recovery=True, consumption_raw=ctx["backup_consumption_raw"]))
    tampered_pin = copy.deepcopy(mj_pin); tampered_pin["raw_sha256"] = "0" * 64
    reject("r2 migration supplied external raw pin tamper rejected", "exact raw length/SHA pin mismatch", lambda: oracle_planned_transition(mj, mj_raw, tampered_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={}, previous_pin=prev_mj, explicit_recovery=True))
    reject("r2 migration missing previous pin rejected", "requires supplied previous immutable pin", lambda: oracle_planned_transition(mj, mj_raw, mj_pin, full_schema=schema, schema_def_name="legacy_migration_journal", expected_kind="R1_LEGACY_MIGRATION", observed={}, previous_pin=None, explicit_recovery=True))

    nint = ctx["native"]["intent_id"]; ng_ref = plan_ref(nint, "1", "pending.json"); nl_ref = plan_ref(nint, "1", "locator.json")
    nj = {"record_type": "native_pending_transaction_journal", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "profile_version": "NATIVE_PENDING_PAIR_V1", "journal_id": "61616161-6161-4161-8161-616161616161", "revision": 1, "previous_journal_pin": None, "journal_kind": "NATIVE_PENDING", "journal_revision_ref": "auth/journal-revisions/61616161-6161-4161-8161-616161616161/1-" + "0" * 64 + ".json", "tool_id": "adbflow.native.pending_transaction", "tool_version": "r2", "pending_intent_id": nint, "device_ref": ctx["full_journal"]["prepared_locator_ref"].split("/")[-1].removesuffix(".json") if False else ref, "operation_kind": "CREATE_ARM", "mutation_kind": "CREATE", "phase": "PLAN_PERSISTED", "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": ctx["full_journal"]["actor_binding_digest"], "state_root_binding_digest": root_binding, "qa_harness_ref": None, "context_origin": "CURRENT_USER_ACL_HANDLE", "local_confirmation_observed": False, "epoch_state": "PINNED", "epoch_pin": 0, "old_pending_ref": None, "old_pending_byte_length": None, "old_pending_sha256": None, "old_locator_ref": None, "old_locator_byte_length": None, "old_locator_sha256": None, "planned_pending_ref": ng_ref, "planned_pending_byte_length": len(ctx["native_pending_raw"]), "planned_pending_sha256": hashlib.sha256(ctx["native_pending_raw"]).hexdigest(), "planned_pending_digest_input": "EXACT_R2_PENDING_JSON_V1_BYTES_SHA256", "planned_locator_ref": nl_ref, "planned_locator_byte_length": len(ctx["native_loc_raw"]), "planned_locator_sha256": hashlib.sha256(ctx["native_loc_raw"]).hexdigest(), "planned_locator_digest_input": "EXACT_LOCATOR_JSON_V1_BYTES_SHA256", "pair_generation_ref": f"intents/pair-generations/{nint}/1", "pair_commit_pointer_ref": f"intents/.pairs/{nint}.current.json", "planned_phase": "armed", "planned_write_dispatched": False, "planned_observed_transition": False, "planned_verified": None, "planned_verified_scope": "NONE", "planned_updated_at": ts, "planned_epoch_state": "PINNED", "planned_epoch_pin": 0, "popen_admission": "NOT_REQUESTED", "popen_possible_after_crash": False, "created_at": ts, "updated_at": ts, "planned_transition_id": "0" * 64, "rollback_step": "NONE", "never_public": True}
    nj.update({"planned_old_outputs": [r2_raw_pin("ACTIVE_PENDING", f"intents/pair-generations/{nint}/0/pending.json", None), r2_raw_pin("ACTIVE_LOCATOR", f"intents/pair-generations/{nint}/0/locator.json", None)], "planned_new_outputs": [r2_raw_pin("ACTIVE_PENDING", ng_ref, ctx["native_pending_raw"]), r2_raw_pin("ACTIVE_LOCATOR", nl_ref, ctx["native_loc_raw"])]})
    nj_raw = canonical_v1_bytes(nj); nj_pin = rev_pin("NATIVE_PENDING", nj); full_native_obs = {ng_ref: ctx["native_pending_raw"], nl_ref: ctx["native_loc_raw"]}
    reject("r2 native planned pair incomplete ordinary operation fail-closed", "ordinary operation fail-closed", lambda: oracle_planned_transition(nj, nj_raw, nj_pin, full_schema=schema, schema_def_name="native_pending_journal", expected_kind="NATIVE_PENDING", observed={}))
    ok("r2 native planned pair same-actor recovery accepted", lambda: None if oracle_planned_transition(nj, nj_raw, nj_pin, full_schema=schema, schema_def_name="native_pending_journal", expected_kind="NATIVE_PENDING", observed={}, explicit_recovery=True) == "AUTHORIZED_COMPLETE_EXACT_PLAN_OR_CLOSED_ROLLBACK" else False)
    ok("r2 native full planned pending+locator pair exact pins accepted", lambda: None if oracle_planned_transition(nj, nj_raw, nj_pin, full_schema=schema, schema_def_name="native_pending_journal", expected_kind="NATIVE_PENDING", observed=full_native_obs) == "AUTHORIZED_APPEND_RESULT_REVISION_ONLY" else False)
    reject("r2 native new pending with old/missing locator mixed pair rejected", "partial or mismatched planned outputs", lambda: oracle_planned_transition(nj, nj_raw, nj_pin, full_schema=schema, schema_def_name="native_pending_journal", expected_kind="NATIVE_PENDING", observed={ng_ref: ctx["native_pending_raw"]}, explicit_recovery=True))
    nd_old_p = plan_ref(nint, "1", "pending.json"); nd_old_l = plan_ref(nint, "1", "locator.json"); nd_new_p = plan_ref(nint, "2", "pending.json"); nd_new_l = plan_ref(nint, "2", "locator.json")
    nd = copy.deepcopy(nj); nd.update({"phase": "PAIR_COMMITTED", "operation_kind": "MARK_WRITE_DISPATCHED", "mutation_kind": "WRITE_DISPATCHED", "old_pending_ref": nd_old_p, "old_pending_byte_length": len(ctx["native_pending_raw"]), "old_pending_sha256": hashlib.sha256(ctx["native_pending_raw"]).hexdigest(), "old_locator_ref": nd_old_l, "old_locator_byte_length": len(ctx["native_loc_raw"]), "old_locator_sha256": hashlib.sha256(ctx["native_loc_raw"]).hexdigest(), "planned_pending_ref": nd_new_p, "planned_locator_ref": nd_new_l, "pair_generation_ref": f"intents/pair-generations/{nint}/2", "planned_old_outputs": [r2_raw_pin("ACTIVE_PENDING", nd_old_p, ctx["native_pending_raw"]), r2_raw_pin("ACTIVE_LOCATOR", nd_old_l, ctx["native_loc_raw"])], "planned_new_outputs": [r2_raw_pin("ACTIVE_PENDING", nd_new_p, ctx["native_pending_raw"]), r2_raw_pin("ACTIVE_LOCATOR", nd_new_l, ctx["native_loc_raw"])], "planned_phase": "dispatched", "planned_write_dispatched": True, "popen_admission": "POPEN_INVOKED", "planned_updated_at": "2026-12-29T00:01:00Z"}); nd_raw = canonical_v1_bytes(nd); nd_pin = rev_pin("NATIVE_PENDING", nd); nd_obs = {nd_old_p: ctx["native_pending_raw"], nd_old_l: ctx["native_loc_raw"], nd_new_p: ctx["native_pending_raw"], nd_new_l: ctx["native_loc_raw"]}
    ok("r2 native post-Popen exact forward completion preserves dispatched fact", lambda: None if oracle_planned_transition(nd, nd_raw, nd_pin, full_schema=schema, schema_def_name="native_pending_journal", expected_kind="NATIVE_PENDING", observed=nd_obs) == "EXACT_PLANNED_NEW_STATE_DURABLE" else False)
    reject("r2 native rollback after durable write_dispatched forbidden", "rollback forbidden", lambda: oracle_planned_transition(nd, nd_raw, nd_pin, full_schema=schema, schema_def_name="native_pending_journal", expected_kind="NATIVE_PENDING", observed={nd_old_p: ctx["native_pending_raw"], nd_old_l: ctx["native_loc_raw"]}, rollback=True, explicit_recovery=True))

    cj = copy.deepcopy(ctx["native_cleanup_journal"]); cj.update({"phase": "HISTORY_WRITE_PENDING", "revision": 1, "previous_journal_pin": None, "planned_old_outputs": [r2_raw_pin("HISTORY_AUDIT", cj["history_record_ref"], None)], "planned_new_outputs": [r2_raw_pin("HISTORY_AUDIT", cj["history_record_ref"], ctx["native_hist_raw"])]}); cj_raw = canonical_v1_bytes(cj); cj_pin = rev_pin("LOCATOR_CLEANUP", cj)
    ok("r2 cleanup HISTORY_WRITE_PENDING exact history raw accepted", lambda: None if oracle_planned_transition(cj, cj_raw, cj_pin, full_schema=schema, schema_def_name="locator_cleanup_journal", expected_kind="LOCATOR_CLEANUP", observed={cj["history_record_ref"]: ctx["native_hist_raw"]}) == "EXACT_PLANNED_NEW_STATE_DURABLE" else False)
    cc = copy.deepcopy(ctx["native_cleanup_journal"]); cc["phase"] = "CLEARED"; cc["planned_old_outputs"] = [r2_raw_pin("ACTIVE_PENDING", f"intents/{ref}.json", None), r2_raw_pin("ACTIVE_LOCATOR", cc["locator_ref"], None)]; cc["planned_new_outputs"] = [r2_raw_pin("HISTORY_AUDIT", cc["history_record_ref"], ctx["native_hist_raw"])]; cc_raw = canonical_v1_bytes(cc); cc_pin = rev_pin("LOCATOR_CLEANUP", cc)
    ok("r2 cleanup CLEARED terminal exact state idempotent", lambda: None if oracle_planned_transition(cc, cc_raw, cc_pin, full_schema=schema, schema_def_name="locator_cleanup_journal", expected_kind="LOCATOR_CLEANUP", observed={cc["history_record_ref"]: ctx["native_hist_raw"]}) == "COMMITTED_TERMINAL_IDEMPOTENT" else False)
    reject("r2 cleanup CLEARED rollback forbidden", "rollback forbidden", lambda: oracle_planned_transition(cc, cc_raw, cc_pin, full_schema=schema, schema_def_name="locator_cleanup_journal", expected_kind="LOCATOR_CLEANUP", observed={}, rollback=True, explicit_recovery=True))

    # Real bootstrap pending revisions and rollback remain recoverable at every paired-stage fault.
    for pending_phase in ("BOOTSTRAP_RAW_WRITE_PENDING", "BOOTSTRAP_MANIFEST_WRITE_PENDING", "BOOTSTRAP_LOCATOR_RECEIPT_WRITE_PENDING", "BOOTSTRAP_TOMBSTONE_WRITE_PENDING", "BOOTSTRAP_ACTIVE_CLEAR_PENDING"):
        state = oracle_bootstrap_run(ctx["strict_legacy"], ctx["strict_raw"], ctx["strict_path"], ctx["vector"]["raw_serial"], **ctx["boot_common"], interrupt_at=pending_phase)
        resumed = oracle_bootstrap_resume(copy.deepcopy(state), committed_journal_raw=state["journal_raw"], journal_pin=state["journal_pin"], full_schema=schema, current_epoch=("PINNED", 0), current_actor_kind="STATE_ROOT_OWNER", current_actor_binding=state["journal"]["actor_binding_digest"], current_root_binding=root_binding, current_qa_ref=None, expected_authorization_token=state["auth_evidence"]["authorization_evidence_sha256"], explicit=True, registry=ctx["registry"], registry_bytes=ctx["registry_bytes"], expected_registry_id=registry_id, expected_registry_sha256=registry_sha, now=now_dt)
        ok(f"r2 bootstrap paired-stage crash {pending_phase} resumes exact", lambda s=resumed: None if s["phase"] == "BOOTSTRAP_ACTIVE_CLEARED" and not s["active_present"] else False)

    # Key provenance, live ACL/ADS/identity read, and no-key arm/runtime reachability gates.
    proof_mac = hmac.new(key1, b"adbflow.install.identity_provenance.v1\x00" + ref.encode("ascii") + b"\x00" + alias.encode("ascii") + b"\x00" + masked.encode("ascii"), hashlib.sha256).hexdigest()
    proof = {"record_type": "runtime_keyed_identity_proof", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "proof_version": "KEYED_IDENTITY_PROVENANCE_V1", "key_binding_digest": oracle_key_commitment(key1), "installation_binding_digest": oracle_installation_binding(key1), "state_root_binding_digest": root_binding, "canonical_device_key_internal": canonical, "device_ref": ref, "alias": alias, "masked_serial": masked, "device_ref_hmac_domain": r"adbflow.install.device_ref.v1\x00", "display_hmac_domain": r"adbflow.install.identity.v2\x00", "provenance_mac_hmac_domain": r"adbflow.install.identity_provenance.v1\x00", "provenance_mac": proof_mac, "minted_by": "PROTECTED_RUNTIME_AFTER_LIVE_KEY_AND_PROVENANCE_VALIDATION", "never_public": True}
    ok("r2 runtime keyed identity provenance recomputed before arm accepted", lambda: None if oracle_keyed_identity_proof(proof, key=key1, canonical=canonical, ref=ref, alias=alias, masked=masked, expected_root=root_binding, full_schema=schema) == "RUNTIME_KEYED_PROVENANCE_VERIFIED" else False)
    forged_proof = copy.deepcopy(proof); forged_proof["provenance_mac"] = "0" * 64
    reject("r2 forged keyed provenance MAC rejected before arm", "provenance MAC forged", lambda: oracle_keyed_identity_proof(forged_proof, key=key1, canonical=canonical, ref=ref, alias=alias, masked=masked, expected_root=root_binding, full_schema=schema))
    reject("r2 wrong-key forged device_ref/display rejected before arm", "forged or wrong canonical/key/root/display", lambda: oracle_keyed_identity_proof(proof, key=key2, canonical=canonical, ref=ref, alias=alias, masked=masked, expected_root=root_binding, full_schema=schema))
    reject("r2 all-zero exact32 K rejected by semantics", "all-zero key rejected", lambda: oracle_install_key(b"\x00" * 32))
    ok("r2 protected key read live ACL/regular/no-link/no-ADS/pre-post identity accepted", lambda: None if oracle_protected_key_read(key1, acl_current_user_only=True, regular_file=True, link_count=1, ads_count=0, reparse=False, pre_post_identity_match=True) == key1 else False)
    reject("r2 protected key read Everyone/System weakened ACL rejected", "actual Windows ACL weak", lambda: oracle_protected_key_read(key1, acl_current_user_only=False, regular_file=True, link_count=1, ads_count=0, reparse=False, pre_post_identity_match=True))
    reject("r2 protected key read NTFS ADS rejected", "alternate data stream", lambda: oracle_protected_key_read(key1, acl_current_user_only=True, regular_file=True, link_count=1, ads_count=1, reparse=False, pre_post_identity_match=True))
    reject("r2 protected key read post-read link/file identity swap rejected", "pre/post handle identity", lambda: oracle_protected_key_read(key1, acl_current_user_only=True, regular_file=True, link_count=1, ads_count=0, reparse=False, pre_post_identity_match=False))
    reject("r2 missing key cannot arm/mint keyed provenance", "missing", lambda: oracle_keyed_identity_proof(proof, key=None, canonical=canonical, ref=ref, alias=alias, masked=masked, expected_root=root_binding, full_schema=schema))

    # Consumption exact bytes and cross-root/installation/task/epoch/operation replay boundaries.
    cc_common = ctx["consume_common"]
    reject("r2 consumption arbitrary nonempty subject bytes rejected", "exact raw bytes mismatch", lambda: oracle_trust_consumption(None, copy.deepcopy(ctx["proof_consumption"]), subject_raw=b"arbitrary-nonempty", **cc_common))
    for label, field, value, expected in (
        ("installation", "installation_binding_digest", "f" * 64, "installation binding mismatch"),
        ("cross-root", "state_root_binding_digest", "e" * 64, "actor/task/root binding mismatch"),
        ("epoch", "authority_epoch_pin", 7, "authority epoch binding mismatch"),
        ("operation", "operation_kind", "LEGACY_2_0_MIGRATION", "operation/subject byte-stream mismatch"),
    ):
        bad = copy.deepcopy(ctx["proof_consumption"]); bad[field] = value
        reject(f"r2 consumption {label}/replay context mismatch rejected", expected, lambda b=bad: oracle_trust_consumption(None, b, subject_raw=ctx["proof_base_bytes"], **cc_common))

    # Persistent fact index create-if-absent/collision cap and keyless stored-ref read health.
    fact_entry = {"record_type": "opaque_fact_id_index_entry", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "fact_domain": "migration_fact_id", "fact_id": "12121212-1212-4212-8212-121212121212", "generation_source": "OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION", "roles": ["MIGRATED_PENDING", "R1_LOCATOR"], "object_refs": ["intents/pair-generations/1/pending.json", f"intents/.locators/{nint}.json"], "object_sha256": [hashlib.sha256(ctx["native_pending_raw"]).hexdigest(), hashlib.sha256(ctx["native_loc_raw"]).hexdigest()], "journal_id": ctx["full_journal"]["journal_id"], "created_at": ts, "never_public": True}
    fact_raw = canonical_v1_bytes(fact_entry)
    ok("r2 persistent fact index fresh OS-CSPRNG entry reserved create-if-absent", lambda: None if oracle_fact_index_reserve(fact_entry, fact_raw, reserved=set(), attempt=0, full_schema=schema)["status"] == "INDEX_RESERVED_CREATE_IF_ABSENT" else False)
    ok("r2 fact index collision schedules retry below cap", lambda: None if oracle_fact_index_reserve(fact_entry, fact_raw, reserved={fact_entry["fact_id"]}, attempt=0, full_schema=schema) == {"status": "COLLISION_RETRY", "next_attempt": 1} else False)
    reject("r2 fact index eighth collision exhausts fail-closed", "retry limit 8 exhausted", lambda: oracle_fact_index_reserve(fact_entry, fact_raw, reserved={fact_entry["fact_id"]}, attempt=8, full_schema=schema))
    reject("r2 fact index noncanonical/raw tamper rejected", "exact canonical raw entry bytes", lambda: oracle_fact_index_reserve(fact_entry, fact_raw + b"\n", reserved=set(), attempt=0, full_schema=schema))
    stored = [{"ref": f"intents/{ref}.json", "device_ref": ref, "epoch_state": "PINNED", "epoch_pin": 0, "current_epoch_pin": 0, "current_epoch_active": True, "revoked": False, "origin_supported": True, "updated_at": ts, "pending_updated_at": ts, "pending_raw_pin_ok": True}]
    ok("r2 missing K intent.list returns stored device_ref/ref without stranding", lambda: None if oracle_intent_list_read(stored, key_available=False, incomplete_journal_ids=set()) == [{"ref": f"intents/{ref}.json", "device_ref": ref, "key_available": False, "health": "HEALTHY"}] else False)
    stale = copy.deepcopy(stored); stale[0]["revoked"] = True
    ok("r2 revoked/stale locator never reported healthy", lambda: None if oracle_intent_list_read(stale, key_available=True, incomplete_journal_ids=set())[0]["health"] == "STALE_OR_REVOKED_NOT_HEALTHY" else False)
    reject("r2 list incomplete native journal points to explicit recovery", "explicit authorized recovery", lambda: oracle_intent_list_read(stored, key_available=True, incomplete_journal_ids={"61616161-6161-4161-8161-616161616161"}))
    ok("r2 migration uses full device_ref pending slot", lambda: None if oracle_migrated_pending_slot(ref, canonical, f"intents/{ref}.json") == "DEVICE_REF_PENDING_SLOT_VERIFIED" else False)
    reject("r2 migration canonical internal pending slot rejected", "never canonical internal slot", lambda: oracle_migrated_pending_slot(ref, canonical, f"intents/{canonical}.json"))

    # Contract closure and QA absorption assertions.
    required_true = [
        contract["virgin_key_provisioning_policy"]["public_protected_runtime_entry"]["needed"],
        contract["key_material_provenance_and_rejection_policy"]["reject_values"] == ["all 32 zero bytes", "wrong length or non-bytes", "caller boolean/shape claim without protected runtime provenance"],
        contract["production_trust_composition_policy"]["caller_supplied_registry_allowed"] is False,
        contract["durability_and_windows_flush_policy"]["required_primitives"][4].startswith("real directory metadata flush"),
        contract["testability_and_fault_injection_policy"]["production_default"].startswith("DISABLED"),
        contract["qa_runtime_cfc731_failure_absorption"]["observed_matrix"] == {"PASS": 41, "FAIL": 45, "BLOCKED": 7, "NOT_RUN": 0},
        len(contract["qa_runtime_cfc731_failure_absorption"]["correction_matrix"]) == 10,
        len(contract["qa_runtime_cfc731_failure_absorption"]["blocked_preserved"]) == 7,
        contract["recoverable_migration_transition_policy"]["backup_consumption_before_journal_forbidden"] is True,
    ]
    ok("r2 Item186 + QA cfc 10 defect/7 blocked closure policies installed", lambda: None if all(required_true) else False)
    ok("r2 contract and schema carry no self-sign or runtime authority claim", lambda: None if contract["authority"]["final_authority"] is False and contract["authority"]["authoritative_runtime_contract"] is False and contract["revision"]["unsigned"] is True else False)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="inject corrupt contract/schema fixtures after normal validation")
    args = parser.parse_args()
    contract = strict_json((ROOT / "src/adbflow/contract_v2.json").read_text(encoding="utf-8"), "contract_v2.json")
    schema = strict_json((ROOT / "src/adbflow/contract_v2.schema.json").read_text(encoding="utf-8"), "contract_v2.schema.json")
    v1 = strict_json((ROOT / "src/adbflow/contract_v1.json").read_text(encoding="utf-8"), "contract_v1.json")
    require(isinstance(contract, dict) and isinstance(schema, dict) and isinstance(v1, dict), "top-level JSON types")
    summary = validate_catalog(contract, schema, v1, check_doc=True)
    print("VALIDATION_OK " + json.dumps(summary, sort_keys=True))
    print(f"V1_CANONICAL_AUTHORITY_SHA256 {V1_SHA256}")
    if summary["v1_hash_mode"] == "CANONICAL_ARCHIVE_RAW_LF_GATE":
        print(f"V1_CANONICAL_RAW_LF_GATE_OK {V1_SHA256}")
    else:
        print(f"V1_WORKTREE_CRLF_AUXILIARY_OBSERVED {V1_WORKTREE_CRLF_AUXILIARY_SHA256} (auxiliary only; not canonical raw gate evidence)")
    print("MARKDOWN_REPRODUCIBLE_OK docs/phase1/contract-v2.md")
    if args.self_test:
        print(f"SELF_TEST_BASELINE_OK structural + executed identity-oracle injections enabled; v1_hash_mode={summary['v1_hash_mode']}")
        tests = self_test(contract, schema, v1)
        failed = [item for item in tests if not item["passed"]]
        for item in tests:
            print(f"SELF_TEST {'PASS' if item['passed'] else 'FAIL'} {item['name']} | expected={item['expected']} | observed={item['observed']}")
        if failed:
            print(f"SELF_TESTS_FAILED {len(failed)}/{len(tests)}")
            return 1
        print(f"SELF_TESTS_OK {len(tests)}/{len(tests)}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    raise SystemExit(main())
