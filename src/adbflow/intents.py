"""Durable secret-free write intents that survive process death and lock release."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from .state import SecureStateRoot, StateSecurityError


class PendingIntentPresent(Exception):
    pass


class IntentStore:
    def __init__(self, state: SecureStateRoot) -> None:
        self._state = state

    @staticmethod
    def _filename(device_key: str) -> str:
        return f"{device_key}.json"

    @staticmethod
    def _validate(record: dict[str, Any]) -> bool:
        return (
            set(record) == {"schema_version", "canonical_device_key", "operation", "intent_id", "phase", "created_at"}
            and record.get("schema_version") == "1.0"
            and record.get("operation") == "wifi.connect.open"
            and isinstance(record.get("canonical_device_key"), str)
            and isinstance(record.get("intent_id"), str)
            and record.get("phase") in ("armed", "dispatched")
            and isinstance(record.get("created_at"), str)
        )

    def pending(self, device_key: str) -> dict[str, Any] | None:
        record = self._state.read_json("intents", self._filename(device_key))
        if record is None:
            return None
        if not self._validate(record) or record.get("canonical_device_key") != device_key:
            raise StateSecurityError("intent schema")
        return record

    def arm(self, device_key: str, now: datetime) -> dict[str, Any]:
        if self.pending(device_key) is not None:
            raise PendingIntentPresent()
        record = {
            "schema_version": "1.0",
            "canonical_device_key": device_key,
            "operation": "wifi.connect.open",
            "intent_id": str(uuid4()),
            "phase": "armed",
            "created_at": now.isoformat(),
        }
        self._state.atomic_json("intents", self._filename(device_key), record)
        return record

    def mark_dispatched(self, record: dict[str, Any]) -> dict[str, Any]:
        current = self.pending(record["canonical_device_key"])
        if current is None or current["intent_id"] != record["intent_id"]:
            raise StateSecurityError("intent changed")
        current["phase"] = "dispatched"
        self._state.atomic_json("intents", self._filename(record["canonical_device_key"]), current)
        return current

    def archive(self, record: dict[str, Any], resolution: str) -> None:
        if resolution not in ("aborted", "verified", "rejected", "mismatch", "operator-disposed"):
            raise StateSecurityError("resolution")
        current = self.pending(record["canonical_device_key"])
        if current is None:
            return
        if current["intent_id"] != record["intent_id"]:
            raise StateSecurityError("intent changed")
        target = f"{record['intent_id']}.{resolution}.json"
        self._state.archive("intents", self._filename(record["canonical_device_key"]), "intent-history", target)

    def list_safe(self) -> list[dict[str, Any]]:
        folder = self._state.directory("intents")
        items: list[dict[str, Any]] = []
        for path in sorted(folder.iterdir(), key=lambda item: item.name):
            if path.suffix != ".json" or path.name.startswith("."):
                continue
            record = self._state.read_json("intents", path.name)
            if record is not None and self._validate(record):
                items.append(dict(record))
        return items

