"""Auditable current-user authorization metadata and opaque open-network approvals."""

from __future__ import annotations

import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

from .contracts import CONTRACT
from .redaction import approval_digest, canonical_device_key, masked_serial, valid_action
from .state import SecureStateRoot, StateSecurityError


class AuthStatus(str, Enum):
    OK = "ok"
    MISSING = "missing"
    EXPIRED = "expired"
    ACTION_FORBIDDEN = "action_forbidden"
    INVALID = "invalid"


@dataclass(frozen=True)
class AuthDecision:
    status: AuthStatus
    record: dict[str, Any] | None = None


class AuthorizationStore:
    def __init__(self, state: SecureStateRoot) -> None:
        self._state = state

    @staticmethod
    def _filename(serial: str) -> str:
        return f"{canonical_device_key(serial)}.json"

    @staticmethod
    def _parse_time(value: object) -> datetime | None:
        if not isinstance(value, str):
            return None
        try:
            parsed = datetime.fromisoformat(value)
            return parsed if parsed.tzinfo is not None else None
        except ValueError:
            return None

    def raw_lookup(self, serial: str) -> dict[str, Any] | None:
        record = self._state.read_json("auth", self._filename(serial))
        if record is None:
            return None
        if (
            record.get("schema_version") != "1.0"
            or record.get("namespace") != "adbflow.phase1"
            or record.get("transport") != "usb"
            or record.get("serial") != serial
            or record.get("not_timeprice") is not True
        ):
            return None
        return record

    def decision(self, serial: str, action: str, now: datetime) -> AuthDecision:
        record = self.raw_lookup(serial)
        if record is None:
            return AuthDecision(AuthStatus.MISSING)
        expires = self._parse_time(record.get("expires_at"))
        created = self._parse_time(record.get("created_at"))
        if expires is None or created is None:
            return AuthDecision(AuthStatus.INVALID, record)
        if record.get("revoked_at") is not None or now >= expires or now < created - timedelta(seconds=5):
            return AuthDecision(AuthStatus.EXPIRED, record)
        actions = record.get("actions")
        if not isinstance(actions, list) or action not in actions:
            return AuthDecision(AuthStatus.ACTION_FORBIDDEN, record)
        return AuthDecision(AuthStatus.OK, record)

    def register(
        self,
        *,
        serial: str,
        alias: str,
        ttl_minutes: int,
        purpose: str,
        actions: list[str],
        observed_inventory: dict[str, str],
        now: datetime,
    ) -> dict[str, Any]:
        if not actions or any(not valid_action(action) for action in actions):
            raise StateSecurityError("actions")
        action_values = CONTRACT["data_shapes"]["authorization"]["properties"]["actions"]["items"]["enum"]
        if any(action not in action_values for action in actions):
            raise StateSecurityError("actions")
        purpose_values = CONTRACT["data_shapes"]["authorization"]["properties"]["purpose"]["enum"]
        if purpose not in purpose_values:
            raise StateSecurityError("purpose")
        record = {
            "schema_version": "1.0",
            "namespace": "adbflow.phase1",
            "transport": "usb",
            "serial": serial,
            "alias": alias,
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(minutes=ttl_minutes)).isoformat(),
            "purpose": purpose,
            "actions": sorted(set(actions)),
            "not_timeprice": True,
            "revoked_at": None,
            "observed": dict(observed_inventory),
            "approved_open": [],
        }
        self._state.atomic_json("auth", self._filename(serial), record)
        return self.sanitize(record)

    def revoke(self, serial: str, now: datetime) -> bool:
        record = self.raw_lookup(serial)
        if record is None:
            return False
        record["revoked_at"] = now.isoformat()
        self._state.atomic_json("auth", self._filename(serial), record)
        return True

    def list_safe(self) -> list[dict[str, Any]]:
        folder = self._state.directory("auth")
        result: list[dict[str, Any]] = []
        for path in sorted(folder.iterdir(), key=lambda item: item.name):
            if path.suffix != ".json" or path.name.startswith("."):
                continue
            record = self._state.read_json("auth", path.name)
            if record is not None and isinstance(record.get("serial"), str):
                result.append(self.sanitize(record))
        return result

    @staticmethod
    def sanitize(record: dict[str, Any]) -> dict[str, Any]:
        serial = record.get("serial")
        approvals = record.get("approved_open", [])
        refs = []
        if isinstance(approvals, list):
            for item in approvals:
                if isinstance(item, dict) and isinstance(item.get("ref"), str):
                    refs.append(item["ref"])
        refs = sorted(set(refs))
        return {
            "alias": record.get("alias") if isinstance(record.get("alias"), str) else "device",
            "masked_serial": masked_serial(serial) if isinstance(serial, str) else "[REDACTED]",
            "transport": "usb",
            "created_at": record.get("created_at"),
            "expires_at": record.get("expires_at"),
            "revoked": record.get("revoked_at") is not None,
            "purpose": record.get("purpose") if isinstance(record.get("purpose"), str) else "",
            "actions": record.get("actions") if isinstance(record.get("actions"), list) else [],
            "not_timeprice": True,
            "approved_open_refs": refs,
        }

    def _master_key(self, create: bool) -> bytes | None:
        data = self._state.read_bytes("auth", "open-approval.key", max_bytes=32)
        if data is not None:
            if len(data) != 32:
                raise StateSecurityError("approval key")
            return data
        if not create:
            return None
        new_key = secrets.token_bytes(32)
        try:
            self._state.atomic_bytes_new("auth", "open-approval.key", new_key)
            return new_key
        except StateSecurityError:
            data = self._state.read_bytes("auth", "open-approval.key", max_bytes=32)
            if data is None or len(data) != 32:
                raise
            return data

    def approve_open(self, serial: str, ssid: str, ref: str, now: datetime) -> dict[str, Any] | None:
        decision = self.decision(serial, "wifi_open_apply", now)
        if decision.status is not AuthStatus.OK or decision.record is None:
            return None
        record = decision.record
        key = self._master_key(create=True)
        assert key is not None
        digest = approval_digest(key, ssid)
        approvals = record.setdefault("approved_open", [])
        if not isinstance(approvals, list):
            raise StateSecurityError("approval metadata")
        approvals = [item for item in approvals if not (isinstance(item, dict) and item.get("digest") == digest)]
        approvals.append({"ref": ref, "digest": digest})
        record["approved_open"] = approvals
        self._state.atomic_json("auth", self._filename(serial), record)
        return self.sanitize(record)

    def allows_open(self, serial: str, ssid: str, now: datetime) -> tuple[AuthDecision, bool]:
        decision = self.decision(serial, "wifi_open_apply", now)
        if decision.status is not AuthStatus.OK or decision.record is None:
            return decision, False
        approvals = decision.record.get("approved_open")
        if not isinstance(approvals, list):
            return decision, False
        key = self._master_key(create=False)
        if key is None:
            return decision, False
        wanted = approval_digest(key, ssid)
        matched = False
        for item in approvals:
            if isinstance(item, dict) and isinstance(item.get("digest"), str):
                matched = matched or hmac.compare_digest(item["digest"], wanted)
        return decision, matched

