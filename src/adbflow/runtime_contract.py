"""Runtime enforcement of the frozen v2 catalog and envelope."""

from __future__ import annotations

import json
import hashlib
import re
from dataclasses import fields as dataclass_fields
from datetime import datetime
from typing import Any
from uuid import uuid4

from .contracts import CONTRACT, Outcome, Reason, exit_code, reason_state


class ContractViolation(Exception):
    """Fixed internal signal; never serialized."""


CONTRACT_ID = CONTRACT["contract_id"]
SCHEMA_VERSION = CONTRACT["schema_version"]
ROWS = {row["id"]: row for row in CONTRACT["exit_catalog"]}
_OUTCOME_FIELDS = frozenset(field.name for field in dataclass_fields(Outcome))
_UNSAFE_CONTAINER = object()
_MAX_CONTAINER_DEPTH = 64
ROWS_BY_OPERATION_REASON: dict[tuple[str, str], list[dict[str, Any]]] = {}
for _row in CONTRACT["exit_catalog"]:
    ROWS_BY_OPERATION_REASON.setdefault(
        (_row["operation"], _row["reason_code"]), []
    ).append(_row)

_UUID4 = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
_OPAQUE_ALIAS = re.compile(r"^device-[0-9a-f]{10}$")
_MASKED_SERIAL = re.compile(r"^\[REDACTED_(?:HMAC|MAP)_[0-9a-f]{16}\]$")
_SAFE_MODEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._()+-]{0,63}$")
_SAFE_VERSION = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")
_APPROVAL_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
_AUTH_MODEL = re.compile(r"^m-[0-9a-f]{32}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_OBS_TYPES = CONTRACT["observation_contract"]["allowed_keys"]
_MANUAL_REASONS = {
    "WIFI_HUMAN_INPUT_REQUIRED",
    "GOOGLE_HUMAN_GUIDANCE_REQUIRED",
    "GOOGLE_HUMAN_REPORT_WAITING",
    "CREDENTIAL_CHANNEL_UNAVAILABLE",
}


def fixed_diagnostics(
    *,
    state_commit_failed: bool = False,
    lock_release_failed: bool = False,
    lock_ownership_lost: bool = False,
    transport_calls: int = 0,
    device_read_calls: int = 0,
    write_start_calls: int = 0,
    authorization_check_performed: bool = False,
    local_disposition_confirmed: bool = False,
) -> dict[str, Any]:
    return {
        "state_commit_failed": state_commit_failed,
        "lock_release_failed": lock_release_failed,
        "lock_ownership_lost": lock_ownership_lost,
        "transport_calls": transport_calls,
        "device_read_calls": device_read_calls,
        "write_start_calls": write_start_calls,
        "authorization_check_performed": authorization_check_performed,
        "local_disposition_confirmed": local_disposition_confirmed,
    }


def _json_copy(value: Any) -> Any:
    return json.loads(
        json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    )


def _outcome_fields(outcome: Outcome) -> dict[str, Any]:
    """Return the instance's closed field map, never dataclass class defaults."""
    if type(outcome) is not Outcome:
        raise ContractViolation("outcome type")
    try:
        state = object.__getattribute__(outcome, "__dict__")
    except BaseException as exc:
        raise ContractViolation("outcome fields") from exc
    materialized = _materialize_exact_dict(state)
    if materialized is None or set(materialized) != _OUTCOME_FIELDS:
        raise ContractViolation("outcome fields")
    safe = _materialize_safe_containers(materialized)
    if safe is _UNSAFE_CONTAINER or type(safe) is not dict:
        raise ContractViolation("outcome containers")
    return safe


def _materialize_exact_dict(value: Any) -> dict[str, Any] | None:
    """Copy only exact dict with exact str keys, without key comparison callbacks."""
    if type(value) is not dict:
        return None
    keys = list(dict.keys(value))
    if any(type(key) is not str for key in keys):
        return None
    materialized: dict[str, Any] = {}
    for key, item in dict.items(value):
        dict.__setitem__(materialized, key, item)
    return materialized


def _materialize_safe_containers(
    value: Any,
    *,
    _active: set[int] | None = None,
    _depth: int = 0,
) -> Any:
    """Bounded recursive copy of exact dict/list containers; never inspect unknown types."""
    kind = type(value)
    if kind is dict:
        if _depth >= _MAX_CONTAINER_DEPTH:
            return _UNSAFE_CONTAINER
        active = set() if _active is None else _active
        identity = id(value)
        if identity in active:
            return _UNSAFE_CONTAINER
        keys = list(dict.keys(value))
        if any(type(key) is not str for key in keys):
            return _UNSAFE_CONTAINER
        active.add(identity)
        try:
            materialized: dict[str, Any] = {}
            for key, item in dict.items(value):
                child = _materialize_safe_containers(
                    item, _active=active, _depth=_depth + 1,
                )
                if child is _UNSAFE_CONTAINER:
                    return _UNSAFE_CONTAINER
                dict.__setitem__(materialized, key, child)
            return materialized
        finally:
            active.remove(identity)
    if kind is list:
        if _depth >= _MAX_CONTAINER_DEPTH:
            return _UNSAFE_CONTAINER
        active = set() if _active is None else _active
        identity = id(value)
        if identity in active:
            return _UNSAFE_CONTAINER
        active.add(identity)
        try:
            materialized_list: list[Any] = []
            for item in value:
                child = _materialize_safe_containers(
                    item, _active=active, _depth=_depth + 1,
                )
                if child is _UNSAFE_CONTAINER:
                    return _UNSAFE_CONTAINER
                materialized_list.append(child)
            return materialized_list
        finally:
            active.remove(identity)
    if value is None or kind in (Reason, bool, int, str, float):
        return value
    if kind not in (dict, list):
        return _UNSAFE_CONTAINER


def _exact_json_tree(value: Any) -> bool:
    """Accept only exact JSON scalar/list/dict built-ins, never subclasses."""
    kind = type(value)
    if value is None or kind in (bool, int, str):
        return True
    if kind is list:
        return all(_exact_json_tree(item) for item in value)
    if kind is dict:
        return all(type(key) is str and _exact_json_tree(item) for key, item in value.items())
    return False


def _outcome_types_valid(state: dict[str, Any]) -> bool:
    return (
        type(state["operation"]) is str
        and type(state["mode"]) is str
        and type(state["reason"]) is Reason
        and (state["device"] is None or _exact_json_tree(state["device"]))
        and type(state["write_dispatched"]) is bool
        and type(state["observed_transition"]) is bool
        and (state["verified"] is None or type(state["verified"]) is bool)
        and type(state["verified_scope"]) is str
        and (state["manual_action"] is None or _exact_json_tree(state["manual_action"]))
        and (state["next_step"] is None or _exact_json_tree(state["next_step"]))
        and (state["pending_intent_id"] is None or type(state["pending_intent_id"]) is str)
        and type(state["observations"]) is dict
        and type(state["data"]) is dict
        and type(state["request_id"]) is str
        and (state["observed_at"] is None or type(state["observed_at"]) is str)
        and (state["pending_effect"] is None or type(state["pending_effect"]) is str)
        and (state["catalog_id"] is None or type(state["catalog_id"]) is str)
    )


def _valid_uuid(value: object) -> bool:
    return type(value) is str and _UUID4.fullmatch(value) is not None


def is_canonical_uuid4(value: object) -> bool:
    return _valid_uuid(value)


def _valid_time(value: object) -> bool:
    if type(value) is not str or not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None


def _valid_device(value: Any) -> bool:
    if value is None:
        return True
    safe = _materialize_safe_containers(value)
    if safe is _UNSAFE_CONTAINER or type(safe) is not dict:
        return False
    value = safe
    if set(value) != {
        "alias", "masked_serial", "transport", "model", "identity_verified"
    }:
        return False
    return (
        type(value["alias"]) is str and _OPAQUE_ALIAS.fullmatch(value["alias"]) is not None
        and type(value["masked_serial"]) is str and _MASKED_SERIAL.fullmatch(value["masked_serial"]) is not None
        and type(value["transport"]) is str and value["transport"] == "usb"
        and (value["model"] is None or _safe_model(value["model"]))
        and type(value["identity_verified"]) is bool
    )


def _safe_model(value: object) -> bool:
    return (
        type(value) is str and _SAFE_MODEL.fullmatch(value) is not None
        and not any(marker in value.lower() for marker in ("serial", "password", "passphrase", "token", "secret"))
    )


def _valid_observation_value(value: Any, types: list[str]) -> bool:
    if value is None:
        return "null" in types
    if type(value) is bool:
        return "boolean" in types and "integer" not in types
    if type(value) is int:
        return "nonnegative_integer" in types and value >= 0
    return False


def _valid_observations(value: Any) -> bool:
    if type(value) is not dict:
        return False
    for key, item in value.items():
        if type(key) is not str or key not in _OBS_TYPES or not _valid_observation_value(item, _OBS_TYPES[key]):
            return False
    return True


def _pending(record: dict[str, Any]) -> bool:
    required = set(CONTRACT["pending_intent_schema"]["required"])
    if set(record) != required or record.get("record_type") != "pending_write_intent":
        return False
    if record.get("schema_version") != "2.0" or record.get("contract_id") != CONTRACT_ID:
        return False
    if not isinstance(record.get("canonical_device_key"), str) or not _HEX64.fullmatch(record["canonical_device_key"]):
        return False
    if record.get("operation") != "wifi.connect.open" or not _valid_uuid(record.get("intent_id")):
        return False
    phase = record.get("phase")
    if phase not in ("armed", "dispatched"):
        return False
    if not _valid_time(record.get("created_at")) or not _valid_time(record.get("updated_at")):
        return False
    if not isinstance(record.get("write_dispatched"), bool) or not isinstance(record.get("observed_transition"), bool):
        return False
    verified = record.get("verified")
    scope = record.get("verified_scope")
    if scope not in CONTRACT["catalog_axes"]["verified_scope"]:
        return False
    if not _valid_device(record.get("original_device")) or record.get("original_device") is None:
        return False
    if record["original_device"]["model"] is not None and _AUTH_MODEL.fullmatch(record["original_device"]["model"]) is None:
        return False
    if phase == "armed" and (
        record["write_dispatched"] is not False
        or record["observed_transition"] is not False
        or verified is not None
        or scope != "NONE"
    ):
        return False
    if phase == "dispatched" and record["write_dispatched"] is not True:
        return False
    if record["observed_transition"] and (verified is not True or scope != "ASSOCIATION_AND_USABLE_IP"):
        return False
    if verified is True and scope != "ASSOCIATION_AND_USABLE_IP":
        return False
    if verified is None and scope != "NONE":
        return False
    return verified is True or verified is False or verified is None


def _local_audit(record: dict[str, Any]) -> bool:
    schema = CONTRACT["local_disposition_audit_schema"]
    if not isinstance(record, dict) or set(record) != set(schema["required"]):
        return False
    if (
        record.get("record_type") != "local_disposition_audit"
        or record.get("schema_version") != "2.0"
        or record.get("contract_id") != CONTRACT_ID
        or not _valid_uuid(record.get("intent_id"))
        or record.get("resolution") != "LOCAL_DISPOSITION_RECORDED"
        or not _valid_time(record.get("recorded_at"))
        or record.get("locally_confirmed") is not True
        or record.get("confirmation_channel") != "REQUIRED_VALUELESS_LOCAL_SWITCH"
        or not isinstance(record.get("original_pending_canonical_sha256"), str)
        or not _HEX64.fullmatch(record["original_pending_canonical_sha256"])
        or not isinstance(record.get("original_pending"), dict)
        or not _pending(record["original_pending"])
    ):
        return False
    local = record.get("local_disposition")
    required = set(schema["properties"]["local_disposition"]["required"])
    if not isinstance(local, dict) or set(local) != required:
        return False
    if not (
        local.get("reason_code") == "LOCAL_DISPOSITION_RECORDED"
        and local.get("status") == "PASS"
        and type(local.get("exit_code")) is int and local.get("exit_code") == 0
        and local.get("verified") is None
        and local.get("verified_scope") == "LOCAL_INTENT_METADATA"
        and type(local.get("transport_calls")) is int and local.get("transport_calls") == 0
        and type(local.get("device_read_calls")) is int and local.get("device_read_calls") == 0
        and type(local.get("credential_reads")) is int and local.get("credential_reads") == 0
        and type(local.get("write_start_calls")) is int and local.get("write_start_calls") == 0
        and local.get("authorization_check_performed") is False
        and local.get("authorization_revived") is False
        and (local.get("original_write_dispatched") is True or local.get("original_write_dispatched") is False)
        and (local.get("original_observed_transition") is True or local.get("original_observed_transition") is False)
        and (local.get("original_verified") is True or local.get("original_verified") is False or local.get("original_verified") is None)
        and local.get("original_write_dispatched") == record["original_pending"]["write_dispatched"]
        and local.get("original_observed_transition") == record["original_pending"]["observed_transition"]
        and local.get("original_verified") is record["original_pending"]["verified"]
    ):
        return False
    canonical = json.dumps(
        record["original_pending"], ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest() == record["original_pending_canonical_sha256"]


def _authorization(record: dict[str, Any]) -> bool:
    required = set(CONTRACT["data_shapes"]["authorization"]["required"])
    if not isinstance(record, dict) or set(record) != required:
        return False
    actions = record.get("actions")
    refs = record.get("approved_open_refs")
    return (
        isinstance(record.get("alias"), str) and _OPAQUE_ALIAS.fullmatch(record["alias"]) is not None
        and isinstance(record.get("masked_serial"), str) and _MASKED_SERIAL.fullmatch(record["masked_serial"]) is not None
        and record.get("transport") == "usb"
        and _valid_time(record.get("created_at"))
        and _valid_time(record.get("expires_at"))
        and isinstance(record.get("revoked"), bool)
        and record.get("purpose") in ("phase1-readonly", "phase1-open-wifi", "phase1-google-readonly", "phase1-acceptance")
        and isinstance(actions, list)
        and all(isinstance(action, str) and action in CONTRACT["data_shapes"]["authorization"]["properties"]["actions"]["items"]["enum"] for action in actions)
        and actions == sorted(actions)
        and actions == sorted(set(actions))
        and record.get("not_timeprice") is True
        and isinstance(refs, list)
        and all(isinstance(ref, str) and _APPROVAL_REF.fullmatch(ref) is not None for ref in refs)
        and refs == sorted(refs)
        and refs == sorted(set(refs))
    )


def _valid_data(operation: str, reason: str, value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    if not set(value).issubset({"items", "packages", "authorizations", "intents", "dispositions"}):
        return False
    if any(item is None for item in value.values()):
        return False
    for name, entries in value.items():
        if name == "items":
            if not isinstance(entries, list):
                return False
            for item in entries:
                if not isinstance(item, dict) or set(item) != {"alias", "masked_serial", "state", "model", "product", "device", "usb_eligible"}:
                    return False
                if item["state"] not in CONTRACT["data_shapes"]["inventory_item"]["properties"]["state"]["enum"]:
                    return False
                if not isinstance(item["usb_eligible"], bool):
                    return False
                if item["usb_eligible"] and item["state"] != "device":
                    return False
                if (
                    not isinstance(item["alias"], str) or _OPAQUE_ALIAS.fullmatch(item["alias"]) is None
                    or not isinstance(item["masked_serial"], str) or _MASKED_SERIAL.fullmatch(item["masked_serial"]) is None
                    or any(item[key] is not None and not _safe_model(item[key]) for key in ("model", "product", "device"))
                ):
                    return False
        elif name == "packages":
            if not isinstance(entries, dict) or not set(entries).issubset({"gms", "gsf", "vending"}):
                return False
            for entry in entries.values():
                if not isinstance(entry, dict) or set(entry) != {"present", "version", "version_code"}:
                    return False
                if not isinstance(entry["present"], bool) or not (entry["version"] is None or (isinstance(entry["version"], str) and _SAFE_VERSION.fullmatch(entry["version"]) is not None)):
                    return False
                if entry["version_code"] is not None and (isinstance(entry["version_code"], bool) or not isinstance(entry["version_code"], int) or entry["version_code"] < 0):
                    return False
        elif name == "authorizations":
            if not isinstance(entries, list) or any(not _authorization(item) for item in entries):
                return False
        elif name == "intents":
            if not isinstance(entries, list) or any(not isinstance(item, dict) or not _pending(item) for item in entries):
                return False
        elif name == "dispositions":
            if not isinstance(entries, list) or any(not _local_audit(item) for item in entries):
                return False
    for root, spec in CONTRACT["operation_data"].get(operation, {}).items():
        if spec.get("required") and reason in spec.get("present_on_reason_codes", []):
            if root not in value:
                return False
            entries = value[root]
            if spec.get("array"):
                if not isinstance(entries, list):
                    return False
                if "length" in spec and len(entries) != spec["length"]:
                    return False
                if not spec.get("empty_allowed", True) and not entries:
                    return False
    return True


def _row_matches(outcome: Outcome, row: dict[str, Any]) -> bool:
    state = _outcome_fields(outcome)
    if not _outcome_types_valid(state):
        return False
    reason = state["reason"].value
    if state["operation"] != row["operation"] or reason != row["reason_code"]:
        return False
    if reason_state(state["reason"]).value != row["status"]:
        return False
    if exit_code(state["reason"]) != row["exit_code"]:
        return False
    for key in ("verified", "verified_scope", "write_dispatched", "observed_transition"):
        actual = state[key]
        if key in ("verified", "write_dispatched", "observed_transition"):
            if actual is not row[key]:
                return False
        elif actual != row[key]:
            return False
    if state["pending_effect"] is not None and state["pending_effect"] != row["pending_effect"]:
        return False
    return True


def _select_row(outcome: Outcome) -> dict[str, Any]:
    state = _outcome_fields(outcome)
    if not _outcome_types_valid(state):
        raise ContractViolation("outcome field types")
    catalog_id = state["catalog_id"]
    operation = state["operation"]
    reason = state["reason"]
    if catalog_id is not None:
        row = ROWS.get(catalog_id)
        if row is None or not _row_matches(outcome, row):
            raise ContractViolation("catalog row")
        return row
    candidates = [row for row in ROWS_BY_OPERATION_REASON.get((operation, reason.value), []) if _row_matches(outcome, row)]
    if not candidates:
        raise ContractViolation("catalog match")
    if len(candidates) == 1:
        return candidates[0]
    # A public Outcome without a catalog id is valid only when every candidate
    # represents the same closed axes relevant to the envelope.
    axes = ("phase", "reason_code", "status", "verified", "verified_scope", "write_dispatched", "observed_transition", "pending_effect")
    signatures = {tuple(row[key] for key in axes) for row in candidates}
    if len(signatures) != 1:
        raise ContractViolation("ambiguous catalog row")
    return candidates[0]


def _manual_ok(operation: str, reason: str, manual: Any) -> bool:
    if manual is None:
        return reason not in _MANUAL_REASONS
    if reason not in _MANUAL_REASONS or not _exact_json_tree(manual) or type(manual) is not dict:
        return False
    return manual == CONTRACT["manual_actions"][operation]


def _next_ok(next_step: Any, reason: str) -> bool:
    if next_step is None:
        return True
    return (
        type(next_step) is dict
        and set(next_step) == {"action", "reason_code", "automatic"}
        and type(next_step.get("action")) is str
        and next_step.get("action") in CONTRACT["next_action_allowed_operations"]
        and type(next_step.get("reason_code")) is str and next_step.get("reason_code") == reason
        and type(next_step.get("automatic")) is bool and next_step.get("automatic") is False
    )


def _envelope(outcome: Outcome, row: dict[str, Any], *, observations: dict[str, Any], data: dict[str, Any], manual: Any, next_step: Any) -> dict[str, Any]:
    code = row["reason_code"]
    state = row["status"]
    error = None
    if state in ("BLOCKED", "FAIL"):
        error = {"code": code, "sanitized_message": CONTRACT["reason_definitions"][code]["message"]}
    return {
        "schema_version": SCHEMA_VERSION,
        "contract_id": CONTRACT_ID,
        "request_id": outcome.request_id if _valid_uuid(outcome.request_id) else str(uuid4()),
        "operation": outcome.operation,
        "mode": outcome.mode,
        "device": outcome.device,
        "state": state,
        "ok": state == "PASS",
        "write_dispatched": row["write_dispatched"],
        "observed_transition": row["observed_transition"],
        "verified": row["verified"],
        "verified_scope": row["verified_scope"],
        "reason_code": code,
        "error": error,
        "manual_action": manual,
        "next": next_step,
        "observations": observations,
        "pending_intent_id": outcome.pending_intent_id,
        "data": data,
        "observed_at": outcome.observed_at,
    }


def validate_envelope_dict(envelope: Any) -> None:
    """Validate a materialized envelope; raises ContractViolation on any mismatch."""
    if type(envelope) is not dict or not _exact_json_tree(envelope):
        raise ContractViolation("envelope type")
    required = set(CONTRACT["envelope_fields"])
    if set(envelope) != required:
        raise ContractViolation("envelope fields")
    if envelope.get("schema_version") != SCHEMA_VERSION or envelope.get("contract_id") != CONTRACT_ID:
        raise ContractViolation("envelope identity")
    if not _valid_uuid(envelope.get("request_id")):
        raise ContractViolation("request id")
    operation = envelope.get("operation")
    mode = envelope.get("mode")
    if operation == "invalid_request":
        if mode != "invalid_request":
            raise ContractViolation("mode")
    else:
        if operation not in CONTRACT["operations"]:
            raise ContractViolation("operation")
        if mode not in CONTRACT["operations"][operation]["modes"]:
            raise ContractViolation("mode")
    reason = envelope.get("reason_code")
    definition = CONTRACT["reason_definitions"].get(reason)
    if definition is None:
        raise ContractViolation("reason")
    if envelope.get("state") != definition.get("status", definition.get("state")) or envelope.get("ok") is not (envelope.get("state") == "PASS"):
        raise ContractViolation("state")
    state = envelope.get("state")
    if state in ("BLOCKED", "FAIL"):
        expected_error = {"code": reason, "sanitized_message": definition["message"]}
        if envelope.get("error") != expected_error:
            raise ContractViolation("error")
    elif envelope.get("error") is not None:
        raise ContractViolation("error")
    if not _valid_device(envelope.get("device")):
        raise ContractViolation("device")
    if not isinstance(envelope.get("write_dispatched"), bool) or not isinstance(envelope.get("observed_transition"), bool):
        raise ContractViolation("facts")
    if envelope.get("verified") is not True and envelope.get("verified") is not False and envelope.get("verified") is not None:
        raise ContractViolation("verified type")
    if envelope.get("verified_scope") not in CONTRACT["catalog_axes"]["verified_scope"]:
        raise ContractViolation("verified scope")
    if not _manual_ok(operation, reason, envelope.get("manual_action")):
        raise ContractViolation("manual action")
    if not _next_ok(envelope.get("next"), reason):
        raise ContractViolation("next action")
    if not _valid_observations(envelope.get("observations")):
        raise ContractViolation("observations")
    if not _valid_data(operation, reason, envelope.get("data")):
        raise ContractViolation("data")
    pending_id = envelope.get("pending_intent_id")
    if pending_id is not None and not _valid_uuid(pending_id):
        raise ContractViolation("pending id")
    observed_at = envelope.get("observed_at")
    if observed_at is not None and not _valid_time(observed_at):
        raise ContractViolation("observed_at")
    candidates = [row for row in ROWS_BY_OPERATION_REASON.get((operation, reason), []) if row["status"] == state]
    if not candidates:
        raise ContractViolation("catalog row")
    matched = [
        row for row in candidates
        if (
        all(
            row.get(key) is envelope.get(key)
            if key in ("verified", "write_dispatched", "observed_transition")
            else row.get(key) == envelope.get(key)
            for key in ("verified", "verified_scope", "write_dispatched", "observed_transition")
        )
        )
    ]
    if not matched:
        raise ContractViolation("catalog axes")
    effects = {row["pending_effect"] for row in matched}
    archived_compensation = (
        operation == "wifi.connect" and reason == "INTERNAL_ERROR"
        and pending_id is not None
    )
    if effects == {"NONE"} and pending_id is not None and not archived_compensation:
        raise ContractViolation("unexpected pending id")
    if "NONE" not in effects and pending_id is None:
        raise ContractViolation("missing pending id")


def _failure_envelope(outcome: Outcome, *, state_commit_failed: bool) -> dict[str, Any]:
    source: dict[str, Any] = {}
    if type(outcome) is Outcome:
        try:
            candidate = object.__getattribute__(outcome, "__dict__")
        except BaseException:
            candidate = None
        materialized = _materialize_exact_dict(candidate)
        if materialized is not None:
            safe = _materialize_safe_containers(materialized)
            if safe is not _UNSAFE_CONTAINER and type(safe) is dict:
                source = safe
    operation = dict.get(source, "operation")
    mode = dict.get(source, "mode")
    if (
        type(operation) is not str
        or type(mode) is not str
        or operation not in CONTRACT["operations"]
        or mode not in CONTRACT["operations"][operation]["modes"]
    ):
        row = ROWS["global.closed_cli_rejection"]
        operation, mode = "invalid_request", "invalid_request"
    elif (
        dict.get(source, "write_dispatched") is True
        and operation == "wifi.connect"
        and _valid_uuid(dict.get(source, "pending_intent_id"))
    ):
        row = ROWS["wifi.connect.post_unknown_lock_release_failed"]
    else:
        row = ROWS_BY_OPERATION_REASON.get((operation, "INTERNAL_ERROR"), [None])[0]
        if row is None:
            row = ROWS["global.closed_cli_rejection"]
            operation, mode = "invalid_request", "invalid_request"
    compensation_id = (
        operation == "wifi.connect" and row["reason_code"] == "INTERNAL_ERROR"
    )
    pending_id = (
        dict.get(source, "pending_intent_id")
        if (row["pending_effect"] != "NONE" or compensation_id)
        and _valid_uuid(dict.get(source, "pending_intent_id"))
        else None
    )
    manual = None
    next_step = None
    if row["reason_code"] == "OUTCOME_UNKNOWN":
        next_step = {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": False}
    safe = _envelope(
        Outcome(
            operation=operation,
            mode=mode,
            reason=Reason(row["reason_code"]),
            device=(dict.get(source, "device")
                    if _valid_device(dict.get(source, "device")) else None),
            request_id=dict.get(source, "request_id"),
            observed_at=(dict.get(source, "observed_at")
                         if dict.get(source, "observed_at") is None
                         or _valid_time(dict.get(source, "observed_at")) else None),
            pending_intent_id=pending_id,
        ),
        row,
        observations=fixed_diagnostics(state_commit_failed=state_commit_failed),
        data={},
        manual=manual,
        next_step=next_step,
    )
    validate_envelope_dict(safe)
    return safe


def validated_envelope(outcome: Outcome) -> dict[str, Any]:
    """Build a validated envelope. Invalid core facts are replaced fail-closed."""
    try:
        state = _outcome_fields(outcome)
        row = _select_row(outcome)
        operation = state["operation"]
        mode = state["mode"]
        reason = state["reason"]
        if not _valid_uuid(state["request_id"]):
            raise ContractViolation("request identity")
        observations: dict[str, Any] = {}
        data: dict[str, Any] = {}
        try:
            raw = state["observations"]
            if _exact_json_tree(raw) and _valid_observations(raw):
                copied = _json_copy(raw)
                observations = copied
        except (TypeError, ValueError, OverflowError):
            pass
        try:
            raw = state["data"]
            if _exact_json_tree(raw) and _valid_data(operation, row["reason_code"], raw):
                copied = _json_copy(raw)
                data = copied
        except (TypeError, ValueError, OverflowError):
            pass
        manual = state["manual_action"] if _manual_ok(operation, row["reason_code"], state["manual_action"]) else None
        next_step = state["next_step"] if _next_ok(state["next_step"], row["reason_code"]) else None
        observed_at = state["observed_at"] if state["observed_at"] is None or _valid_time(state["observed_at"]) else None
        pending_id = state["pending_intent_id"]
        if pending_id is not None and not _valid_uuid(pending_id):
            raise ContractViolation("pending id")
        if not _valid_device(state["device"]):
            raise ContractViolation("device")
        if state["pending_effect"] is not None and row["pending_effect"] != state["pending_effect"]:
            raise ContractViolation("pending effect")
        core = _envelope(
            Outcome(
                operation=operation,
                mode=mode,
                reason=reason,
                device=state["device"],
                request_id=state["request_id"],
                observed_at=observed_at,
                pending_intent_id=pending_id,
            ),
            row,
            observations=observations,
            data=data,
            manual=manual,
            next_step=next_step,
        )
        validate_envelope_dict(core)
        return core
    except Exception:
        return _failure_envelope(outcome, state_commit_failed=True)
