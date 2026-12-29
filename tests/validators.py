"""Independent contract oracle from frozen JSON/schema, with exact raw type identity."""

from __future__ import annotations

import json
import hashlib
import re
from datetime import datetime
from pathlib import Path

from adbflow.contracts import Outcome as RawOutcome, Reason as RawReason


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "src/adbflow/contract_v2.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "src/adbflow/contract_v2.schema.json").read_text(encoding="utf-8"))
ROWS = CONTRACT["exit_catalog"]
UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
SAFE_MODEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._()+-]{0,63}$")
SAFE_VERSION = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")
AUTH_MODEL = re.compile(r"^m-[0-9a-f]{32}$")
OUTCOME_FIELDS = frozenset({
    "operation", "mode", "reason", "device_ref", "device", "write_dispatched",
    "observed_transition", "verified", "verified_scope", "manual_action",
    "next_step", "pending_intent_id", "observations", "data", "request_id",
    "observed_at", "pending_effect", "catalog_id",
})
_UNSAFE_CONTAINER = object()
_MAX_CONTAINER_DEPTH = 64
MANUAL_REASONS = {
    "WIFI_HUMAN_INPUT_REQUIRED", "GOOGLE_HUMAN_GUIDANCE_REQUIRED",
    "GOOGLE_HUMAN_REPORT_WAITING", "CREDENTIAL_CHANNEL_UNAVAILABLE",
}


def _exact_json_tree(value: object) -> bool:
    kind = type(value)
    if value is None or kind in (bool, int, str):
        return True
    if kind is list:
        return all(_exact_json_tree(item) for item in value)
    if kind is dict:
        return all(type(key) is str and _exact_json_tree(item) for key, item in value.items())
    return False


def _materialize_exact_dict(value: object) -> dict[str, object] | None:
    if type(value) is not dict:
        return None
    keys = list(dict.keys(value))
    if any(type(key) is not str for key in keys):
        return None
    materialized: dict[str, object] = {}
    for key, item in dict.items(value):
        dict.__setitem__(materialized, key, item)
    return materialized


def _materialize_safe_containers(
    value: object, *, _active: set[int] | None = None, _depth: int = 0,
) -> object:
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
            materialized: dict[str, object] = {}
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
            materialized_list: list[object] = []
            for item in value:  # type: ignore[union-attr]
                child = _materialize_safe_containers(
                    item, _active=active, _depth=_depth + 1,
                )
                if child is _UNSAFE_CONTAINER:
                    return _UNSAFE_CONTAINER
                materialized_list.append(child)
            return materialized_list
        finally:
            active.remove(identity)
    if value is None or kind in (RawReason, bool, int, str, float):
        return value
    if kind not in (dict, list):
        return _UNSAFE_CONTAINER


def _real_reason_enum(value: object) -> bool:
    # Runtime type identity is not metadata: a same-named Enum created by an
    # attacker can copy module/name/member spellings but not this class object.
    return type(value) is RawReason


def _time(value: object) -> bool:
    if type(value) is not str:
        return False
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
    except ValueError:
        return False


def _safe_model(value: object) -> bool:
    return (
        type(value) is str and SAFE_MODEL.fullmatch(value) is not None
        and not any(marker in value.lower() for marker in ("serial", "password", "passphrase", "token", "secret"))
    )


def _device(value: object) -> bool:
    if value is None:
        return True
    return (
        type(value) is dict and _exact_json_tree(value)
        and set(value) == {"device_ref", "alias", "masked_serial", "transport", "model", "identity_verified"}
        and type(value["device_ref"]) is str and re.fullmatch(r"[0-9a-f]{64}", value["device_ref"]) is not None
        and type(value["alias"]) is str and re.fullmatch(r"device-[0-9a-f]{10}", value["alias"]) is not None
        and type(value["masked_serial"]) is str and re.fullmatch(r"\[REDACTED_HMAC_[0-9a-f]{16}\]", value["masked_serial"]) is not None
        and value["transport"] == "usb"
        and (value["model"] is None or _safe_model(value["model"]) or (type(value["model"]) is str and AUTH_MODEL.fullmatch(value["model"]) is not None))
        and type(value["identity_verified"]) is bool
    )


def _observations(value: object) -> None:
    assert type(value) is dict and _exact_json_tree(value)
    allowed = CONTRACT["observation_contract"]["allowed_keys"]
    assert set(value).issubset(allowed)
    for key, item in value.items():
        kinds = allowed[key]
        if item is None:
            assert "null" in kinds, key
        elif type(item) is bool:
            assert "boolean" in kinds and "integer" not in kinds, key
        elif type(item) is int:
            assert "nonnegative_integer" in kinds and item >= 0, key
        else:
            raise AssertionError(key)


def _pending_record(item: object) -> None:
    required = set(CONTRACT["pending_intent_schema"]["required"])
    assert isinstance(item, dict) and set(item) == required
    assert item["record_type"] == "pending_write_intent"
    assert item["schema_version"] == "2.1" and item["contract_id"] == CONTRACT["contract_id"]
    assert "canonical_device_key" not in item
    assert isinstance(item["device_ref"], str) and re.fullmatch(r"[0-9a-f]{64}", item["device_ref"])
    assert item["operation"] == "wifi.connect.open" and UUID4.fullmatch(item["intent_id"])
    assert _time(item["created_at"]) and _time(item["updated_at"])
    assert isinstance(item["write_dispatched"], bool) and isinstance(item["observed_transition"], bool)
    assert item["verified"] is True or item["verified"] is False or item["verified"] is None
    assert item["verified_scope"] in CONTRACT["catalog_axes"]["verified_scope"]
    prov = item["provenance"]
    assert isinstance(prov, dict) and prov["provenance_version"] == "1"
    if prov["record_origin"] == "NATIVE_R1":
        assert _device(item["original_device"]) and item["original_device"]["device_ref"] == item["device_ref"]
        assert item["original_device"]["model"] is None or (
            isinstance(item["original_device"]["model"], str)
            and AUTH_MODEL.fullmatch(item["original_device"]["model"]) is not None
        )
    else:
        display = item["original_device"]
        assert isinstance(display, dict) and set(display) == {"alias", "masked_serial", "transport", "model", "identity_verified"}
        assert display["transport"] == "usb" and type(display["identity_verified"]) is bool
    if item["phase"] == "armed":
        assert item["write_dispatched"] is False and item["observed_transition"] is False
        assert item["verified"] is None and item["verified_scope"] == "NONE"
    else:
        assert item["phase"] == "dispatched" and item["write_dispatched"] is True
    if item["observed_transition"]:
        assert item["verified"] is True and item["verified_scope"] == "ASSOCIATION_AND_USABLE_IP"
    if item["verified"] is True:
        assert item["verified_scope"] == "ASSOCIATION_AND_USABLE_IP"
    if item["verified"] is None:
        assert item["verified_scope"] == "NONE"


def _data(operation: str, reason: str, value: object) -> None:
    assert type(value) is dict and _exact_json_tree(value)
    assert set(value).issubset(set(CONTRACT["data_shapes"]["object"]["properties"]))
    assert all(item is not None for item in value.values())
    for root, spec in CONTRACT["operation_data"].get(operation, {}).items():
        if spec.get("required") and reason in spec["present_on_reason_codes"]:
            assert root in value
            if spec.get("array"):
                assert isinstance(value[root], list)
                if "length" in spec:
                    assert len(value[root]) == spec["length"]
                if not spec.get("empty_allowed", True):
                    assert value[root]
    for name, entries in value.items():
        if name == "items":
            assert isinstance(entries, list)
            required = set(CONTRACT["data_shapes"]["inventory_item"]["required"])
            for item in entries:
                assert isinstance(item, dict) and set(item) == required
                assert (item["device_ref"] is None and re.fullmatch(r"device-[0-9a-f]{10}", item["alias"]) and re.fullmatch(r"\[REDACTED_(?:HMAC|MAP)_[0-9a-f]{12,16}\]", item["masked_serial"])) or _device({
                    "device_ref": item["device_ref"], "alias": item["alias"], "masked_serial": item["masked_serial"],
                    "transport": "usb", "model": item["model"], "identity_verified": False,
                })
                assert item["state"] in CONTRACT["data_shapes"]["inventory_item"]["properties"]["state"]["enum"]
                assert isinstance(item["usb_eligible"], bool)
                assert not (item["usb_eligible"] and item["state"] != "device")
                assert all(item[key] is None or _safe_model(item[key]) for key in ("model", "product", "device"))
        elif name == "packages":
            assert isinstance(entries, dict) and set(entries).issubset({"gms", "gsf", "vending"})
            for entry in entries.values():
                assert isinstance(entry, dict) and set(entry) == {"present", "version", "version_code"}
                assert isinstance(entry["present"], bool)
                assert entry["version"] is None or (isinstance(entry["version"], str) and SAFE_VERSION.fullmatch(entry["version"]) is not None)
                assert entry["version_code"] is None or (
                    isinstance(entry["version_code"], int) and not isinstance(entry["version_code"], bool)
                    and entry["version_code"] >= 0
                )
        elif name == "authorizations":
            assert isinstance(entries, list)
            required = set(CONTRACT["data_shapes"]["authorization"]["required"])
            for item in entries:
                assert isinstance(item, dict) and set(item) == required
                assert _device({
                    "device_ref": item["device_ref"], "alias": item["alias"], "masked_serial": item["masked_serial"],
                    "transport": item["transport"], "model": None, "identity_verified": False,
                })
                assert _time(item["created_at"]) and _time(item["expires_at"])
                assert isinstance(item["revoked"], bool)
                assert item["purpose"] in ("phase1-readonly", "phase1-open-wifi", "phase1-google-readonly", "phase1-acceptance")
                assert isinstance(item["actions"], list)
                assert all(
                    isinstance(action, str)
                    and action in CONTRACT["data_shapes"]["authorization"]["properties"]["actions"]["items"]["enum"]
                    for action in item["actions"]
                )
                assert item["actions"] == sorted(set(item["actions"]))
                assert item["not_timeprice"] is True
                refs = item["approved_open_refs"]
                assert isinstance(refs, list)
                assert all(isinstance(ref, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}", ref) is not None for ref in refs)
                assert refs == sorted(set(refs))
        elif name == "intents":
            assert isinstance(entries, list)
            required = set(CONTRACT["pending_intent_schema"]["required"])
            for item in entries:
                assert isinstance(item, dict) and set(item) == required
                _pending_record(item)
        elif name == "dispositions":
            assert isinstance(entries, list)
            required = set(CONTRACT["local_disposition_audit_schema"]["required"])
            for item in entries:
                assert isinstance(item, dict) and set(item) == required
                assert item["record_type"] == "local_disposition_audit" and item["schema_version"] == "2.1"
                assert item["contract_id"] == CONTRACT["contract_id"]
                assert UUID4.fullmatch(item["intent_id"]) and _time(item["recorded_at"])
                assert type(item["device_ref"]) is str and re.fullmatch(r"[0-9a-f]{64}", item["device_ref"])
                assert item["resolution"] == "LOCAL_DISPOSITION_RECORDED"
                assert item["locally_confirmed"] is True
                assert item["confirmation_channel"] == "REQUIRED_VALUELESS_LOCAL_SWITCH"
                _pending_record(item["original_pending"])
                assert isinstance(item["original_pending_sha256"], str)
                assert re.fullmatch(r"[0-9a-f]{64}", item["original_pending_sha256"])
                canonical = json.dumps(
                    item["original_pending"], ensure_ascii=False, sort_keys=True, separators=(",", ":")
                ).encode("utf-8")
                assert item["original_pending_sha256"] == hashlib.sha256(canonical).hexdigest()
                assert isinstance(item.get("audit_provenance"), dict)
                local = item["local_disposition"]
                assert isinstance(local, dict)
                assert set(local) == set(CONTRACT["local_disposition_audit_schema"]["properties"]["local_disposition"]["required"])
                assert local["reason_code"] == "LOCAL_DISPOSITION_RECORDED" and local["status"] == "PASS"
                assert type(local["exit_code"]) is int and local["exit_code"] == 0
                assert local["verified"] is None and local["verified_scope"] == "LOCAL_INTENT_METADATA"
                assert all(
                    type(local[key]) is int and local[key] == 0
                    for key in ("transport_calls", "device_read_calls", "credential_reads", "write_start_calls")
                )
                assert local["authorization_check_performed"] is False and local["authorization_revived"] is False
                assert (local["original_write_dispatched"] is True or local["original_write_dispatched"] is False)
                assert (local["original_observed_transition"] is True or local["original_observed_transition"] is False)
                assert (local["original_verified"] is True or local["original_verified"] is False or local["original_verified"] is None)
                assert local["original_write_dispatched"] is item["original_pending"]["write_dispatched"]
                assert local["original_observed_transition"] is item["original_pending"]["observed_transition"]
                assert local["original_verified"] is item["original_pending"]["verified"]


def validate_envelope(envelope: dict[str, object]) -> None:
    # Use the independently frozen structural schema's exact key set/constants.
    assert type(envelope) is dict and _exact_json_tree(envelope)
    assert set(envelope) == set(SCHEMA["required"])
    assert envelope["schema_version"] == SCHEMA["properties"]["schema_version"]["const"] == "2.1"
    assert envelope["contract_id"] == SCHEMA["properties"]["contract_id"]["const"] == CONTRACT["contract_id"]
    assert type(envelope["request_id"]) is str and UUID4.fullmatch(envelope["request_id"])
    operation, mode, state = envelope["operation"], envelope["mode"], envelope["state"]
    if operation == "invalid_request":
        assert mode == "invalid_request"
    else:
        assert operation in CONTRACT["operations"]
        assert mode in CONTRACT["operations"][operation]["modes"]
    reason = envelope["reason_code"]
    assert reason in CONTRACT["reason_definitions"]
    definition = CONTRACT["reason_definitions"][reason]
    assert state == definition["state"]
    assert CONTRACT["state_exit"][state] == definition["exit_code"]
    assert isinstance(envelope["ok"], bool) and envelope["ok"] is (state == "PASS")
    device_ref = envelope["device_ref"]
    assert device_ref is None or (type(device_ref) is str and re.fullmatch(r"[0-9a-f]{64}", device_ref))
    assert _device(envelope["device"])
    if envelope["device"] is not None:
        assert envelope["device"]["device_ref"] == device_ref
    assert isinstance(envelope["write_dispatched"], bool)
    assert isinstance(envelope["observed_transition"], bool)
    assert envelope["verified"] is True or envelope["verified"] is False or envelope["verified"] is None
    assert envelope["verified_scope"] in CONTRACT["catalog_axes"]["verified_scope"]
    if state in ("BLOCKED", "FAIL"):
        assert envelope["error"] == {"code": reason, "sanitized_message": definition["message"]}
    else:
        assert envelope["error"] is None
    manual = envelope["manual_action"]
    if reason in MANUAL_REASONS:
        assert manual == CONTRACT["manual_actions"][operation]
    else:
        assert manual is None
    next_step = envelope["next"]
    if next_step is not None:
        assert set(next_step) == {"action", "reason_code", "automatic"}
        assert next_step["action"] in CONTRACT["next_action_allowed_operations"]
        assert next_step["reason_code"] == reason
        assert next_step["automatic"] is False
    _observations(envelope["observations"])
    _data(operation, reason, envelope["data"])
    assert envelope["observed_at"] is None or _time(envelope["observed_at"])

    candidates = [
        row for row in ROWS if (
            row["operation"] == operation and row["reason_code"] == reason
            and row["status"] == state and row["exit_code"] == definition["exit_code"]
            and row["verified"] is envelope["verified"]
            and row["verified_scope"] == envelope["verified_scope"]
            and row["write_dispatched"] is envelope["write_dispatched"]
            and row["observed_transition"] is envelope["observed_transition"]
        )
    ]
    assert candidates, ("no exact v2 row", operation, reason, state, envelope["verified"])
    pending = envelope["pending_intent_id"]
    assert pending is None or isinstance(pending, str) and UUID4.fullmatch(pending)
    effects = {row["pending_effect"] for row in candidates}
    if effects == {"NONE"}:
        assert pending is None or (operation == "wifi.connect" and reason == "INTERNAL_ERROR")
    elif "NONE" not in effects:
        assert pending is not None


def validate_outcome(outcome: object, envelope: dict[str, object]) -> None:
    """Recompute the exact v2 axes from raw outcome catalog identity/effect."""
    validate_envelope(envelope)
    assert type(outcome) is RawOutcome
    try:
        state_fields = object.__getattribute__(outcome, "__dict__")
    except BaseException as exc:
        raise AssertionError("raw Outcome instance fields") from exc
    state_fields = _materialize_exact_dict(state_fields)
    assert state_fields is not None
    state_fields = _materialize_safe_containers(state_fields)
    assert state_fields is not _UNSAFE_CONTAINER and type(state_fields) is dict
    assert set(state_fields) == OUTCOME_FIELDS
    catalog_id = state_fields["catalog_id"]
    assert catalog_id is None or type(catalog_id) is str
    operation = state_fields["operation"]
    reason_obj = state_fields["reason"]
    mode = state_fields["mode"]
    pending_effect = state_fields["pending_effect"]
    assert type(operation) is str
    assert _real_reason_enum(reason_obj)
    assert type(mode) is str
    assert pending_effect is None or type(pending_effect) is str
    assert type(state_fields["verified_scope"]) is str
    assert type(state_fields["write_dispatched"]) is bool
    assert type(state_fields["observed_transition"]) is bool
    assert state_fields["verified"] is None or type(state_fields["verified"]) is bool
    assert state_fields["device"] is None or _device(state_fields["device"])
    assert (
        state_fields["manual_action"] is None
        or (type(state_fields["manual_action"]) is dict and _exact_json_tree(state_fields["manual_action"]))
    )
    assert (
        state_fields["next_step"] is None
        or (type(state_fields["next_step"]) is dict and _exact_json_tree(state_fields["next_step"]))
    )
    assert state_fields["pending_intent_id"] is None or type(state_fields["pending_intent_id"]) is str
    assert _exact_json_tree(state_fields["observations"])
    assert _exact_json_tree(state_fields["data"])
    assert type(state_fields["request_id"]) is str
    assert state_fields["observed_at"] is None or type(state_fields["observed_at"]) is str
    if catalog_id is not None:
        row = next((item for item in ROWS if item["id"] == catalog_id), None)
        assert row is not None, ("missing raw catalog id", catalog_id)
        candidates = [row]
    else:
        candidates = [
            row for row in ROWS
            if row["operation"] == operation and row["reason_code"] == reason_obj.value
            and row["status"] == envelope["state"]
            and row["verified"] is state_fields["verified"]
            and row["verified_scope"] == state_fields["verified_scope"]
            and row["write_dispatched"] is state_fields["write_dispatched"]
            and row["observed_transition"] is state_fields["observed_transition"]
            and (pending_effect is None or row["pending_effect"] == pending_effect)
        ]
        assert candidates, ("no exact raw Outcome catalog row", operation, reason_obj.value)
        if len(candidates) > 1:
            effects = {row["pending_effect"] for row in candidates}
            assert len(effects) == 1, ("ambiguous raw Outcome catalog row", operation, reason_obj.value)
    row = candidates[0]
    assert pending_effect is None or pending_effect == row["pending_effect"]
    assert operation == row["operation"] == envelope["operation"]
    assert reason_obj.value == row["reason_code"] == envelope["reason_code"]
    assert envelope["state"] == row["status"]
    assert envelope["error"] is None if row["status"] not in ("BLOCKED", "FAIL") else envelope["error"]["code"] == row["reason_code"]
    for axis in ("verified", "verified_scope", "write_dispatched", "observed_transition"):
        assert axis in state_fields, axis
    assert state_fields["verified"] is row["verified"]
    assert state_fields["verified_scope"] == row["verified_scope"]
    assert state_fields["write_dispatched"] is row["write_dispatched"]
    assert state_fields["observed_transition"] is row["observed_transition"]
    assert mode == envelope["mode"]
    request_id = state_fields["request_id"]
    assert isinstance(request_id, str) and UUID4.fullmatch(request_id)
    assert request_id == envelope["request_id"]
    assert _device(state_fields["device"])
    assert state_fields["device"] == envelope["device"]
    assert state_fields["manual_action"] == envelope["manual_action"]
    assert state_fields["next_step"] == envelope["next"]
    next_step = state_fields["next_step"]
    if next_step is not None:
        assert isinstance(next_step, dict)
        assert set(next_step) == {"action", "reason_code", "automatic"}
        assert isinstance(next_step["action"], str)
        assert isinstance(next_step["reason_code"], str)
        assert next_step["automatic"] is False
    manual_action = state_fields["manual_action"]
    if manual_action is not None:
        assert isinstance(manual_action, dict)
        assert all(isinstance(key, str) and isinstance(value, str) for key, value in manual_action.items())
    _observations(state_fields["observations"])
    assert state_fields["observations"] == envelope["observations"]
    _data(row["operation"], row["reason_code"], state_fields["data"])
    assert state_fields["data"] == envelope["data"]
    observed_at = state_fields["observed_at"]
    assert observed_at is None or _time(observed_at)
    assert observed_at == envelope["observed_at"]
    assert envelope["pending_intent_id"] == state_fields["pending_intent_id"]
    if row["pending_effect"] != "NONE":
        assert isinstance(state_fields["pending_intent_id"], str)
        assert envelope["pending_intent_id"] is not None
