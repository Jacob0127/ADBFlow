from __future__ import annotations

import re
from typing import Any

from adbflow.contracts import CONTRACT, OPERATION_REASONS, allowed_verified, reason_state


SCOPES = set(CONTRACT["catalog_axes"]["verified_scope"])
UUID4 = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)


def _validate_pending(item: dict[str, Any]) -> None:
    required = set(CONTRACT["pending_intent_schema"]["required"])
    assert set(item) == required
    assert item["record_type"] == "pending_write_intent"
    assert item["schema_version"] == "2.0"
    assert item["contract_id"] == CONTRACT["contract_id"]
    assert re.fullmatch(r"[0-9a-f]{64}", item["canonical_device_key"])
    assert item["operation"] == "wifi.connect.open"
    assert UUID4.fullmatch(item["intent_id"]) is not None
    assert item["phase"] in ("armed", "dispatched")
    assert type(item["write_dispatched"]) is bool
    assert type(item["observed_transition"]) is bool
    assert item["verified"] is None or type(item["verified"]) is bool
    assert item["verified_scope"] in SCOPES
    if item["phase"] == "armed":
        assert item["write_dispatched"] is False
        assert item["observed_transition"] is False
        assert item["verified"] is None
        assert item["verified_scope"] == "NONE"
    else:
        assert item["write_dispatched"] is True
    if item["observed_transition"]:
        assert item["verified"] is True
        assert item["verified_scope"] == "ASSOCIATION_AND_USABLE_IP"
        assert item["write_dispatched"] is True
    if item["verified"] is True:
        assert item["verified_scope"] == "ASSOCIATION_AND_USABLE_IP"
    if item["verified"] is None:
        assert item["verified_scope"] == "NONE"
    device = item["original_device"]
    assert set(device) == {"alias", "masked_serial", "transport", "model", "identity_verified"}
    assert type(device["identity_verified"]) is bool and device["transport"] == "usb"


def _validate_disposition(item: dict[str, Any]) -> None:
    required = set(CONTRACT["local_disposition_audit_schema"]["required"])
    assert set(item) == required
    assert item["record_type"] == "local_disposition_audit"
    assert item["schema_version"] == "2.0"
    assert item["contract_id"] == CONTRACT["contract_id"]
    assert UUID4.fullmatch(item["intent_id"]) is not None
    assert item["resolution"] == "LOCAL_DISPOSITION_RECORDED"
    assert item["locally_confirmed"] is True
    assert item["confirmation_channel"] == "REQUIRED_VALUELESS_LOCAL_SWITCH"
    _validate_pending(item["original_pending"])
    assert UUID4.fullmatch(item["intent_id"]).group(0) == item["original_pending"]["intent_id"]
    assert re.fullmatch(r"[0-9a-f]{64}", item["original_pending_canonical_sha256"])
    local = item["local_disposition"]
    assert local["reason_code"] == "LOCAL_DISPOSITION_RECORDED"
    assert local["status"] == "PASS" and local["exit_code"] == 0
    assert local["verified"] is None
    assert local["verified_scope"] == "LOCAL_INTENT_METADATA"
    assert local["transport_calls"] == local["device_read_calls"] == 0
    assert local["credential_reads"] == local["write_start_calls"] == 0
    assert local["authorization_check_performed"] is False
    assert local["authorization_revived"] is False
    assert local["original_write_dispatched"] is item["original_pending"]["write_dispatched"]
    assert local["original_observed_transition"] is item["original_pending"]["observed_transition"]
    assert local["original_verified"] is item["original_pending"]["verified"]


def validate_envelope(envelope: dict[str, Any]) -> None:
    assert set(envelope) == set(CONTRACT["envelope_fields"])
    assert "changed" not in envelope
    assert envelope["schema_version"] == "2.0"
    assert envelope["contract_id"] == CONTRACT["contract_id"]
    request_id = envelope["request_id"]
    assert isinstance(request_id, str) and UUID4.fullmatch(request_id) is not None
    operation, mode = envelope["operation"], envelope["mode"]
    if operation == "invalid_request":
        assert mode == "invalid_request"
        assert envelope["reason_code"] == "INVALID_REQUEST"
    else:
        assert operation in CONTRACT["operations"]
        assert mode in CONTRACT["operations"][operation]["modes"]
        assert envelope["reason_code"] in OPERATION_REASONS[operation]
    code = envelope["reason_code"]
    assert reason_state(code).value == envelope["state"]
    assert envelope["state"] in CONTRACT["state_exit"]
    assert envelope["ok"] is (envelope["state"] == "PASS")
    assert type(envelope["write_dispatched"]) is bool
    assert type(envelope["observed_transition"]) is bool
    assert envelope["verified"] in allowed_verified(code)
    assert envelope["verified_scope"] in SCOPES
    if envelope["observed_transition"]:
        assert envelope["verified"] is True
        assert envelope["write_dispatched"] is True
        assert envelope["verified_scope"] == "ASSOCIATION_AND_USABLE_IP"
    pending_id = envelope["pending_intent_id"]
    assert pending_id is None or UUID4.fullmatch(pending_id) is not None
    assert isinstance(envelope["observed_at"], str)
    device = envelope["device"]
    if device is not None:
        assert set(device) == {"alias", "masked_serial", "transport", "model", "identity_verified"}
        assert device["transport"] == "usb"
        assert isinstance(device["alias"], str) and isinstance(device["masked_serial"], str)
        assert device["model"] is None or isinstance(device["model"], str)
        assert type(device["identity_verified"]) is bool
    error = envelope["error"]
    if envelope["state"] in ("BLOCKED", "FAIL"):
        assert set(error) == {"code", "sanitized_message"}
        assert error["code"] == code
        assert error["sanitized_message"] == CONTRACT["reason_definitions"][code]["message"]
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
    assert set(observations) <= allowed
    for value in observations.values():
        assert value is None or isinstance(value, bool) or (type(value) is int and value >= 0)
    data = envelope["data"]
    assert isinstance(data, dict)
    assert set(data) <= {"items", "packages", "authorizations", "intents", "dispositions"}
    if operation != "invalid_request":
        operation_data = CONTRACT["operation_data"][operation]
        assert set(data) <= set(operation_data), (operation, set(data), set(operation_data))
        for key, rule in operation_data.items():
            if rule.get("required") and envelope["state"] == "PASS":
                assert key in data, (operation, key, "required")
            if key in data and rule.get("array"):
                assert isinstance(data[key], list)
                if not rule.get("empty_allowed", False):
                    assert data[key]
                if "length" in rule:
                    assert len(data[key]) == rule["length"]
    if "items" in data:
        for item in data["items"]:
            assert set(item) == {"alias", "masked_serial", "state", "model", "product", "device", "usb_eligible"}
            assert type(item["usb_eligible"]) is bool
    if "packages" in data:
        assert set(data["packages"]) <= {"gms", "gsf", "vending"}
        for item in data["packages"].values():
            assert set(item) == {"present", "version", "version_code"}
            assert type(item["present"]) is bool
            assert item["version"] is None or re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9._+-]{0,63}", item["version"]
            )
            assert item["version_code"] is None or (
                type(item["version_code"]) is int and item["version_code"] >= 0
            )
    if "authorizations" in data:
        keys = set(CONTRACT["data_shapes"]["authorization"]["required"])
        for item in data["authorizations"]:
            assert set(item) == keys
            assert item["transport"] == "usb" and item["not_timeprice"] is True
            assert item["actions"] == sorted(set(item["actions"]))
            assert item["approved_open_refs"] == sorted(set(item["approved_open_refs"]))
    if "intents" in data:
        for item in data["intents"]:
            _validate_pending(item)
    if "dispositions" in data:
        for item in data["dispositions"]:
            _validate_disposition(item)
