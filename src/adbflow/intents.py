"""Schema-v2 secret-free write intents and local history records."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from typing import Any
from uuid import uuid4

from .contracts import CONTRACT
from .locking import ExclusiveDeviceLock
from .state import SecureStateRoot, StateSecurityError


class PendingIntentPresent(Exception):
    pass


_UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
_KEY = re.compile(r"^[0-9a-f]{64}$")
_OPAQUE_ALIAS = re.compile(r"^device-[0-9a-f]{10}$")
_MASKED_SERIAL = re.compile(r"^\[REDACTED_(?:HMAC|MAP)_[0-9a-f]{16}\]$")
_RESOLUTIONS = {"aborted", "rejected", "mismatch", "verified"}


def _valid_time(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.tzinfo is not None


class IntentStore:
    def __init__(self, state: SecureStateRoot) -> None:
        self._state = state

    @staticmethod
    def _filename(device_key: str) -> str:
        if _KEY.fullmatch(device_key) is None:
            raise StateSecurityError("device key")
        return f"{device_key}.json"

    @staticmethod
    def _device(device: dict[str, Any] | None, device_key: str) -> dict[str, Any]:
        if device is None:
            return {
                "alias": f"device-{device_key[:10]}",
                "masked_serial": f"[REDACTED_MAP_{device_key[10:26]}]",
                "transport": "usb", "model": None, "identity_verified": False,
            }
        return dict(device)

    @staticmethod
    def _validate_device(device: object) -> bool:
        return (
            isinstance(device, dict)
            and set(device) == {"alias", "masked_serial", "transport", "model", "identity_verified"}
            and isinstance(device.get("alias"), str) and _OPAQUE_ALIAS.fullmatch(device["alias"]) is not None
            and isinstance(device.get("masked_serial"), str) and _MASKED_SERIAL.fullmatch(device["masked_serial"]) is not None
            and device.get("transport") == "usb"
            and (device.get("model") is None or isinstance(device.get("model"), str))
            and isinstance(device.get("identity_verified"), bool)
        )

    @classmethod
    def _validate(cls, record: dict[str, Any]) -> bool:
        required = set(CONTRACT["pending_intent_schema"]["required"])
        if not isinstance(record, dict) or set(record) != required:
            return False
        if (
            record.get("record_type") != "pending_write_intent"
            or record.get("schema_version") != "2.0"
            or record.get("contract_id") != CONTRACT["contract_id"]
            or not isinstance(record.get("canonical_device_key"), str)
            or _KEY.fullmatch(record["canonical_device_key"]) is None
            or record.get("operation") != "wifi.connect.open"
            or not isinstance(record.get("intent_id"), str)
            or _UUID4.fullmatch(record["intent_id"]) is None
            or record.get("phase") not in ("armed", "dispatched")
            or not _valid_time(record.get("created_at"))
            or not _valid_time(record.get("updated_at"))
            or not isinstance(record.get("write_dispatched"), bool)
            or not isinstance(record.get("observed_transition"), bool)
            or record.get("verified") not in (True, False, None)
            or record.get("verified_scope") not in CONTRACT["catalog_axes"]["verified_scope"]
            or not cls._validate_device(record.get("original_device"))
        ):
            return False
        if record["phase"] == "armed":
            return (
                record["write_dispatched"] is False
                and record["observed_transition"] is False
                and record["verified"] is None
                and record["verified_scope"] == "NONE"
            )
        if record["write_dispatched"] is not True:
            return False
        if record["observed_transition"] and (
            record["verified"] is not True
            or record["verified_scope"] != "ASSOCIATION_AND_USABLE_IP"
        ):
            return False
        if record["verified"] is True and record["verified_scope"] != "ASSOCIATION_AND_USABLE_IP":
            return False
        if record["verified"] is None and record["verified_scope"] != "NONE":
            return False
        return True

    def pending(self, device_key: str) -> dict[str, Any] | None:
        record = self._state.read_json("intents", self._filename(device_key))
        if record is None:
            return None
        if not self._validate(record) or record.get("canonical_device_key") != device_key:
            raise StateSecurityError("intent schema")
        return record

    @staticmethod
    def _assert_lock(lock: ExclusiveDeviceLock | None, device_key: str) -> None:
        if lock is not None:
            lock.assert_owned(device_key)

    def arm(
        self,
        device_key: str,
        now: datetime,
        original_device: dict[str, Any] | None = None,
        *,
        lock: ExclusiveDeviceLock | None = None,
    ) -> dict[str, Any]:
        self._assert_lock(lock, device_key)
        if self.pending(device_key) is not None:
            raise PendingIntentPresent()
        timestamp = now.isoformat()
        record = {
            "record_type": "pending_write_intent",
            "schema_version": "2.0",
            "contract_id": CONTRACT["contract_id"],
            "canonical_device_key": device_key,
            "operation": "wifi.connect.open",
            "intent_id": str(uuid4()),
            "phase": "armed",
            "created_at": timestamp,
            "updated_at": timestamp,
            "write_dispatched": False,
            "observed_transition": False,
            "verified": None,
            "verified_scope": "NONE",
            "original_device": self._device(original_device, device_key),
        }
        if not self._validate(record):
            raise StateSecurityError("intent construction")
        self._assert_lock(lock, device_key)
        self._state.atomic_json("intents", self._filename(device_key), record)
        return record

    def mark_dispatched(
        self,
        record: dict[str, Any],
        now: datetime,
        *,
        lock: ExclusiveDeviceLock | None = None,
    ) -> dict[str, Any]:
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            raise StateSecurityError("intent key")
        self._assert_lock(lock, key)
        current = self.pending(key)
        if current is None or current["intent_id"] != record.get("intent_id") or current["phase"] != "armed":
            raise StateSecurityError("intent changed")
        current["phase"] = "dispatched"
        current["write_dispatched"] = True
        current["updated_at"] = now.isoformat()
        if not self._validate(current):
            raise StateSecurityError("intent dispatch")
        self._assert_lock(lock, key)
        self._state.atomic_json("intents", self._filename(key), current)
        return current

    def record_terminal(
        self,
        record: dict[str, Any],
        *,
        verified: bool,
        verified_scope: str,
        observed_transition: bool,
        now: datetime,
        lock: ExclusiveDeviceLock | None = None,
    ) -> dict[str, Any]:
        if not isinstance(verified, bool):
            raise StateSecurityError("terminal verification")
        key = record["canonical_device_key"]
        self._assert_lock(lock, key)
        current = self.pending(key)
        if current is None or current["intent_id"] != record["intent_id"] or current["phase"] != "dispatched":
            raise StateSecurityError("intent changed")
        if verified and not observed_transition:
            raise StateSecurityError("verified basis")
        current["verified"] = verified
        current["verified_scope"] = verified_scope
        current["observed_transition"] = observed_transition
        current["updated_at"] = now.isoformat()
        if not self._validate(current):
            raise StateSecurityError("terminal facts")
        self._assert_lock(lock, key)
        self._state.atomic_json("intents", self._filename(key), current)
        return current

    def archive(
        self,
        record: dict[str, Any],
        resolution: str,
        *,
        lock: ExclusiveDeviceLock | None = None,
    ) -> None:
        if resolution not in _RESOLUTIONS:
            raise StateSecurityError("resolution")
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            raise StateSecurityError("intent key")
        self._assert_lock(lock, key)
        current = self.pending(key)
        if current is None:
            return
        if current["intent_id"] != record.get("intent_id"):
            raise StateSecurityError("intent changed")
        target = f"{current['intent_id']}.{resolution}.json"
        self._assert_lock(lock, key)
        self._state.archive("intents", self._filename(key), "intent-history", target)

    def dispose(
        self,
        record: dict[str, Any],
        now: datetime,
        *,
        lock: ExclusiveDeviceLock,
    ) -> dict[str, Any]:
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            raise StateSecurityError("device key")
        self._assert_lock(lock, key)
        current = self.pending(key)
        if current is None or current["intent_id"] != record.get("intent_id") or not self._validate(current):
            raise StateSecurityError("pending changed")
        canonical = json.dumps(current, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        audit = {
            "record_type": "local_disposition_audit",
            "schema_version": "2.0",
            "contract_id": CONTRACT["contract_id"],
            "intent_id": current["intent_id"],
            "resolution": "LOCAL_DISPOSITION_RECORDED",
            "recorded_at": now.isoformat(),
            "locally_confirmed": True,
            "confirmation_channel": "REQUIRED_VALUELESS_LOCAL_SWITCH",
            "original_pending": current,
            "original_pending_canonical_sha256": hashlib.sha256(canonical).hexdigest(),
            "local_disposition": {
                "reason_code": "LOCAL_DISPOSITION_RECORDED",
                "status": "PASS",
                "exit_code": 0,
                "verified": None,
                "verified_scope": "LOCAL_INTENT_METADATA",
                "transport_calls": 0,
                "device_read_calls": 0,
                "credential_reads": 0,
                "write_start_calls": 0,
                "authorization_check_performed": False,
                "authorization_revived": False,
                "original_write_dispatched": current["write_dispatched"],
                "original_observed_transition": current["observed_transition"],
                "original_verified": current["verified"],
            },
        }
        target = f"{current['intent_id']}.local-disposition-recorded.json"
        self._assert_lock(lock, key)
        self._state.atomic_json("intent-history", target, audit)
        self._assert_lock(lock, key)
        self._state.remove_file("intents", self._filename(key))
        return audit

    def list_safe(self) -> list[dict[str, Any]]:
        folder = self._state.directory("intents")
        items: list[dict[str, Any]] = []
        for path in sorted(folder.iterdir(), key=lambda item: item.name):
            if path.suffix != ".json" or path.name.startswith("."):
                continue
            record = self._state.read_json("intents", path.name)
            if record is None or not self._validate(record):
                raise StateSecurityError("intent schema")
            items.append(dict(record))
        return items
