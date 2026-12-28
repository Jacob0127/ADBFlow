from __future__ import annotations

import re
from typing import Any

from adbflow.contracts import CONTRACT, V2_CONTRACT, reason_allowed, reason_message, reason_state


SCOPES = set(CONTRACT["json_schema"]["properties"]["verified_scope"]["enum"])


def validate_envelope(envelope: dict[str, Any]) -> None:
    assert set(envelope) == set(CONTRACT["envelope_fields"])
    assert "changed" not in envelope
    assert envelope["schema_version"] == "1.0"
    assert isinstance(envelope["request_id"], str) and envelope["request_id"]
    operation, mode = envelope["operation"], envelope["mode"]
    if operation == "invalid_request":
        assert mode == "invalid_request"
        assert envelope["reason_code"] == "INVALID_REQUEST"
        assert envelope["state"] == "NOT_RUN"
    else:
        assert operation in CONTRACT["operations"]
        assert mode in CONTRACT["operations"][operation]["modes"]
        assert reason_allowed(operation, envelope["reason_code"])
        assert reason_state(envelope["reason_code"]).value == envelope["state"]
    assert envelope["state"] in CONTRACT["state_exit"]
    assert envelope["ok"] is (envelope["state"] == "PASS")
    assert type(envelope["write_dispatched"]) is bool
    assert type(envelope["observed_transition"]) is bool
    assert envelope["verified"] is None or type(envelope["verified"]) is bool
    if envelope["verified"] is True:
        assert envelope["state"] == "PASS"
    assert envelope["verified_scope"] in SCOPES
    assert isinstance(envelope["observed_at"], str)
    device = envelope["device"]
    if device is not None:
        assert set(device) == {"alias", "masked_serial", "transport", "model", "identity_verified"}
        assert device["transport"] == "usb"
        assert isinstance(device["alias"], str) and isinstance(device["masked_serial"], str)
        assert device["model"] is None or isinstance(device["model"], str)
        assert type(device["identity_verified"]) is bool
    state = envelope["state"]
    error = envelope["error"]
    if state in ("BLOCKED", "FAIL"):
        assert set(error) == {"code", "sanitized_message"}
        assert error["code"] == envelope["reason_code"]
        assert error["sanitized_message"] == reason_message(error["code"])
    else:
        assert error is None
    manual = envelope["manual_action"]
    if manual is not None:
        assert operation in CONTRACT["manual_action_allowed_operations"]
        assert manual == CONTRACT["manual_actions"][operation]
    following = envelope["next"]
    if following is not None:
        assert set(following) == {"action", "reason_code", "automatic"}
        assert following["action"] in CONTRACT["next_action_allowed_operations"]
        assert isinstance(following["reason_code"], str)
        assert following["automatic"] is False
    observations = envelope["observations"]
    assert isinstance(observations, dict)
    allowed = set(CONTRACT["observation_contract"]["allowed_keys"])
    allowed.update(V2_CONTRACT["observation_contract"]["allowed_keys"])
    assert set(observations) <= allowed
    for key, value in observations.items():
        types = V2_CONTRACT["observation_contract"]["allowed_keys"].get(key, [])
        if value is None:
            assert "null" in types, (key, value, types)
        else:
            assert type(value) is bool or (type(value) is int and value >= 0), (key, value)
    data = envelope["data"]
    assert isinstance(data, dict)
    assert set(data) <= {"items", "packages", "authorizations", "intents"}
    if operation != "invalid_request":
        operation_data = CONTRACT["operation_data"][operation]
        assert set(data) <= set(operation_data), (operation, set(data), set(operation_data))
        for key, rule in operation_data.items():
            if rule.get("required") and envelope["state"] == "PASS":
                assert key in data, (operation, key, "required")
            if key in data and rule.get("array"):
                assert isinstance(data[key], list), (operation, key, "array")
                if not rule.get("empty_allowed", False):
                    assert data[key], (operation, key, "empty forbidden")
                if "length" in rule:
                    assert len(data[key]) == rule["length"], (operation, key, rule["length"])
    if "items" in data:
        for item in data["items"]:
            assert set(item) == {"alias", "masked_serial", "state", "model", "product", "device", "usb_eligible"}
            assert type(item["usb_eligible"]) is bool
    if "packages" in data:
        assert set(data["packages"]) <= {"gms", "gsf", "vending"}
        for item in data["packages"].values():
            assert set(item) == {"present", "version", "version_code"}
            assert type(item["present"]) is bool
            assert item["version"] is None or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,63}", item["version"])
            assert item["version_code"] is None or (type(item["version_code"]) is int and item["version_code"] >= 0)
    if "authorizations" in data:
        keys = set(CONTRACT["data_shapes"]["authorization"]["required"])
        for item in data["authorizations"]:
            assert set(item) == keys
            assert item["transport"] == "usb"
            assert item["not_timeprice"] is True
            assert item["actions"] == sorted(set(item["actions"]))
            assert item["approved_open_refs"] == sorted(set(item["approved_open_refs"]))
    if "intents" in data:
        for item in data["intents"]:
            assert set(item) == set(CONTRACT["data_shapes"]["pending_intent"]["required"])
            assert item["schema_version"] == "1.0" and item["operation"] == "wifi.connect.open"
            assert re.fullmatch(r"[0-9a-f]{64}", item["canonical_device_key"])
            assert re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", item["intent_id"])
