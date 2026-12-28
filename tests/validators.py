"""Independent test oracle built directly from the frozen v2 JSON/schema."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "src/adbflow/contract_v2.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "src/adbflow/contract_v2.schema.json").read_text(encoding="utf-8"))
ROWS = CONTRACT["exit_catalog"]
UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
MANUAL_REASONS = {
    "WIFI_HUMAN_INPUT_REQUIRED", "GOOGLE_HUMAN_GUIDANCE_REQUIRED",
    "GOOGLE_HUMAN_REPORT_WAITING", "CREDENTIAL_CHANNEL_UNAVAILABLE",
}


def _time(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
    except ValueError:
        return False


def _device(value: object) -> bool:
    if value is None:
        return True
    return (
        isinstance(value, dict)
        and set(value) == {"alias", "masked_serial", "transport", "model", "identity_verified"}
        and isinstance(value["alias"], str) and re.fullmatch(r"device-[0-9a-f]{10}", value["alias"]) is not None
        and isinstance(value["masked_serial"], str) and re.fullmatch(r"\[REDACTED_(?:HMAC|MAP)_[0-9a-f]{16}\]", value["masked_serial"]) is not None
        and value["transport"] == "usb"
        and (value["model"] is None or isinstance(value["model"], str))
        and isinstance(value["identity_verified"], bool)
    )


def _observations(value: object) -> None:
    assert isinstance(value, dict)
    allowed = CONTRACT["observation_contract"]["allowed_keys"]
    assert set(value).issubset(allowed)
    for key, item in value.items():
        kinds = allowed[key]
        if item is None:
            assert "null" in kinds, key
        elif isinstance(item, bool):
            assert "boolean" in kinds and "integer" not in kinds, key
        elif isinstance(item, int):
            assert "nonnegative_integer" in kinds and item >= 0, key
        else:
            raise AssertionError(key)


def _data(operation: str, reason: str, value: object) -> None:
    assert isinstance(value, dict)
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
                assert item["usb_eligible"] in (True, False)
        elif name == "packages":
            assert isinstance(entries, dict) and set(entries).issubset({"gms", "gsf", "vending"})
            for entry in entries.values():
                assert isinstance(entry, dict) and set(entry) == {"present", "version", "version_code"}
        elif name == "authorizations":
            assert isinstance(entries, list)
            required = set(CONTRACT["data_shapes"]["authorization"]["required"])
            for item in entries:
                assert isinstance(item, dict) and set(item) == required
                assert item["purpose"] in ("phase1-readonly", "phase1-open-wifi", "phase1-google-readonly", "phase1-acceptance")
        elif name == "intents":
            assert isinstance(entries, list)
            required = set(CONTRACT["pending_intent_schema"]["required"])
            for item in entries:
                assert isinstance(item, dict) and set(item) == required
                assert item["schema_version"] == "2.0"
        elif name == "dispositions":
            assert isinstance(entries, list)
            required = set(CONTRACT["local_disposition_audit_schema"]["required"])
            for item in entries:
                assert isinstance(item, dict) and set(item) == required
                assert item["schema_version"] == "2.0"
                assert item["resolution"] == "LOCAL_DISPOSITION_RECORDED"
                assert item["local_disposition"]["verified"] is None


def validate_envelope(envelope: dict[str, object]) -> None:
    # Use the independently frozen structural schema's exact key set/constants.
    assert isinstance(envelope, dict)
    assert set(envelope) == set(SCHEMA["required"])
    assert envelope["schema_version"] == SCHEMA["properties"]["schema_version"]["const"] == "2.0"
    assert envelope["contract_id"] == SCHEMA["properties"]["contract_id"]["const"] == CONTRACT["contract_id"]
    assert isinstance(envelope["request_id"], str) and UUID4.fullmatch(envelope["request_id"])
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
    assert _device(envelope["device"])
    assert isinstance(envelope["write_dispatched"], bool)
    assert isinstance(envelope["observed_transition"], bool)
    assert envelope["verified"] in (True, False, None)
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
    catalog_id = getattr(outcome, "catalog_id", None)
    row = next((item for item in ROWS if item["id"] == catalog_id), None)
    assert row is not None, ("missing raw catalog id", catalog_id)
    assert getattr(outcome, "pending_effect", None) == row["pending_effect"]
    assert getattr(outcome, "operation", None) == row["operation"]
    assert getattr(outcome, "reason").value == row["reason_code"]
    assert envelope["state"] == row["status"]
    assert envelope["error"] is None if row["status"] not in ("BLOCKED", "FAIL") else envelope["error"]["code"] == row["reason_code"]
    assert getattr(outcome, "verified", None) is row["verified"]
    assert getattr(outcome, "verified_scope", None) == row["verified_scope"]
    assert getattr(outcome, "write_dispatched", None) is row["write_dispatched"]
    assert getattr(outcome, "observed_transition", None) is row["observed_transition"]
    assert envelope["pending_intent_id"] == getattr(outcome, "pending_intent_id", None)
