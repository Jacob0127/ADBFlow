"""Locked, generation-fenced authorization metadata and OPAQUE open approvals."""

from __future__ import annotations

import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

from .contracts import CONTRACT, INPUT_OPTION_TYPES
from .locking import CanonicalLockManager, ExclusiveDeviceLock, LockInfrastructureError
from .redaction import approval_digest, canonical_device_key, masked_serial, valid_action, valid_alias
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


@dataclass(frozen=True)
class AuthoritySnapshot:
    decision: AuthDecision
    revocation_epoch: int | None
    authority_generation: int | None
    canonical_device_key: str


class AuthorizationStore:
    """Every mutation and production authority decision runs under one OS lock.

    Public helpers acquire that lock themselves. Workflow transactions use the
    *_locked forms while already holding the same ExclusiveDeviceLock.
    """

    def __init__(self, state: SecureStateRoot) -> None:
        self._state = state
        self._locks = CanonicalLockManager(state)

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

    @staticmethod
    def _valid_epoch(value: object) -> bool:
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0

    @classmethod
    def _validate(cls, record: object, serial: str) -> dict[str, Any]:
        required = {
            "schema_version", "contract_id", "namespace", "transport", "serial",
            "alias", "created_at", "expires_at", "purpose", "actions",
            "not_timeprice", "revoked_at", "observed", "approved_open",
            "revocation_epoch", "authority_generation",
        }
        if not isinstance(record, dict) or set(record) != required:
            raise StateSecurityError("authority schema")
        if (
            record.get("schema_version") != "2.0"
            or record.get("contract_id") != CONTRACT["contract_id"]
            or record.get("namespace") != "adbflow.phase1"
            or record.get("transport") != "usb"
            or record.get("serial") != serial
            or not isinstance(record.get("alias"), str)
            or not valid_alias(record.get("alias"))
            or record.get("not_timeprice") is not True
            or not cls._valid_epoch(record.get("revocation_epoch"))
            or not cls._valid_epoch(record.get("authority_generation"))
        ):
            raise StateSecurityError("authority schema")
        created = cls._parse_time(record.get("created_at"))
        expires = cls._parse_time(record.get("expires_at"))
        if created is None or expires is None or expires <= created:
            raise StateSecurityError("authority time")
        revoked = record.get("revoked_at")
        if revoked is not None and cls._parse_time(revoked) is None:
            raise StateSecurityError("authority revoked time")
        if record.get("purpose") not in INPUT_OPTION_TYPES["purpose"]["values"]:
            raise StateSecurityError("authority purpose")
        actions = record.get("actions")
        if (
            not isinstance(actions, list)
            or any(not isinstance(action, str) or not valid_action(action) for action in actions)
            or any(action not in INPUT_OPTION_TYPES["actions"]["values"] for action in actions)
            or actions != sorted(set(actions))
        ):
            raise StateSecurityError("authority actions")
        observed = record.get("observed")
        if not isinstance(observed, dict) or set(observed) != {"model", "product", "device"}:
            raise StateSecurityError("authority observation")
        if any(not isinstance(observed.get(key), str) or not observed[key] for key in observed):
            raise StateSecurityError("authority observation")
        approvals = record.get("approved_open")
        if not isinstance(approvals, list):
            raise StateSecurityError("approval metadata")
        for item in approvals:
            if (
                not isinstance(item, dict)
                or set(item) != {"ref", "digest"}
                or not isinstance(item.get("ref"), str)
                or not valid_alias(item.get("ref"))
                or not isinstance(item.get("digest"), str)
                or len(item["digest"]) != 64
                or any(ch not in "0123456789abcdef" for ch in item["digest"])
            ):
                raise StateSecurityError("approval metadata")
        return record

    @staticmethod
    def _lock_key(lock: ExclusiveDeviceLock, serial: str) -> str:
        key = canonical_device_key(serial)
        lock.assert_owned(key)
        return key

    def _read(self, serial: str) -> dict[str, Any] | None:
        record = self._state.read_json("auth", self._filename(serial))
        if record is None:
            return None
        return self._validate(record, serial)

    @staticmethod
    def _decision_from(record: dict[str, Any] | None, action: str, now: datetime) -> AuthDecision:
        if record is None:
            return AuthDecision(AuthStatus.MISSING)
        expires = AuthorizationStore._parse_time(record.get("expires_at"))
        created = AuthorizationStore._parse_time(record.get("created_at"))
        if expires is None or created is None:
            return AuthDecision(AuthStatus.INVALID, record)
        if record.get("revoked_at") is not None or now >= expires or now < created - timedelta(seconds=5):
            return AuthDecision(AuthStatus.EXPIRED, record)
        actions = record.get("actions")
        if not isinstance(actions, list) or action not in actions:
            return AuthDecision(AuthStatus.ACTION_FORBIDDEN, record)
        return AuthDecision(AuthStatus.OK, record)

    def raw_lookup(self, serial: str) -> dict[str, Any] | None:
        """Read and strictly validate; malformed state is never treated as absent."""
        return self._read(serial)

    def snapshot_locked(
        self, lock: ExclusiveDeviceLock, serial: str, action: str, now: datetime
    ) -> AuthoritySnapshot:
        key = self._lock_key(lock, serial)
        record = self._read(serial)
        decision = self._decision_from(record, action, now)
        return AuthoritySnapshot(
            decision=decision,
            revocation_epoch=None if record is None else record["revocation_epoch"],
            authority_generation=None if record is None else record["authority_generation"],
            canonical_device_key=key,
        )

    def decision(self, serial: str, action: str, now: datetime) -> AuthDecision:
        with self._locks.acquire(serial) as lock:
            return self.snapshot_locked(lock, serial, action, now).decision

    def _commit(
        self,
        lock: ExclusiveDeviceLock,
        serial: str,
        expected_generation: int | None,
        record: dict[str, Any],
    ) -> None:
        self._lock_key(lock, serial)
        current = self._read(serial)
        actual = None if current is None else current.get("authority_generation")
        if actual != expected_generation:
            raise LockInfrastructureError("stale authority generation")
        lock.assert_owned(canonical_device_key(serial))
        validated = self._validate(record, serial)
        self._state.atomic_json("auth", self._filename(serial), validated)
        lock.assert_owned(canonical_device_key(serial))
        committed = self._read(serial)
        if committed is None or committed.get("authority_generation") != record["authority_generation"]:
            raise LockInfrastructureError("authority confirmation")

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
        with self._locks.acquire(serial) as lock:
            return self.register_locked(
                lock, serial=serial, alias=alias, ttl_minutes=ttl_minutes,
                purpose=purpose, actions=actions, observed_inventory=observed_inventory,
                now=now,
            )

    def register_locked(
        self,
        lock: ExclusiveDeviceLock,
        *,
        serial: str,
        alias: str,
        ttl_minutes: int,
        purpose: str,
        actions: list[str],
        observed_inventory: dict[str, str],
        now: datetime,
    ) -> dict[str, Any]:
        self._lock_key(lock, serial)
        if not actions or any(not valid_action(action) for action in actions):
            raise StateSecurityError("actions")
        if any(action not in INPUT_OPTION_TYPES["actions"]["values"] for action in actions):
            raise StateSecurityError("actions")
        if purpose not in INPUT_OPTION_TYPES["purpose"]["values"]:
            raise StateSecurityError("purpose")
        if not valid_alias(alias) or not isinstance(ttl_minutes, int) or not 1 <= ttl_minutes <= 480:
            raise StateSecurityError("registration")
        if set(observed_inventory) != {"model", "product", "device"} or any(not isinstance(value, str) or not value for value in observed_inventory.values()):
            raise StateSecurityError("registration observation")
        existing = self._read(serial)
        expected = None if existing is None else existing["authority_generation"]
        epoch = 0 if existing is None else existing["revocation_epoch"]
        generation = 0 if existing is None else expected + 1
        record = {
            "schema_version": "2.0",
            "contract_id": CONTRACT["contract_id"],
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
            "revocation_epoch": epoch,
            "authority_generation": generation,
        }
        self._commit(lock, serial, expected, record)
        return self.sanitize(record)

    def revoke(self, serial: str, now: datetime) -> bool:
        with self._locks.acquire(serial) as lock:
            return self.revoke_locked(lock, serial, now) is not None

    def revoke_locked(self, lock: ExclusiveDeviceLock, serial: str, now: datetime) -> dict[str, Any] | None:
        self._lock_key(lock, serial)
        record = self._read(serial)
        if record is None or record.get("revoked_at") is not None:
            return None
        expected = record["authority_generation"]
        updated = dict(record)
        updated["revoked_at"] = now.isoformat()
        updated["revocation_epoch"] = record["revocation_epoch"] + 1
        updated["authority_generation"] = expected + 1
        self._commit(lock, serial, expected, updated)
        return updated

    def list_safe(self) -> list[dict[str, Any]]:
        folder = self._state.directory("auth")
        result: list[dict[str, Any]] = []
        for path in sorted(folder.iterdir(), key=lambda item: item.name):
            if path.suffix != ".json" or path.name.startswith("."):
                continue
            record = self._state.read_json("auth", path.name)
            if record is None:
                continue
            serial = record.get("serial")
            if not isinstance(serial, str) or path.name != self._filename(serial):
                raise StateSecurityError("authority path")
            self._validate(record, serial)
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
        with self._locks.acquire(serial) as lock:
            return self.approve_open_locked(lock, serial, ssid, ref, now)

    def approve_open_locked(
        self, lock: ExclusiveDeviceLock, serial: str, ssid: str, ref: str, now: datetime
    ) -> dict[str, Any] | None:
        snapshot = self.snapshot_locked(lock, serial, "wifi_open_apply", now)
        if snapshot.decision.status is not AuthStatus.OK or snapshot.decision.record is None:
            return None
        if not valid_alias(ref):
            raise StateSecurityError("approval ref")
        expected = snapshot.authority_generation
        assert expected is not None
        record = dict(snapshot.decision.record)
        key = self._master_key(create=True)
        assert key is not None
        digest = approval_digest(key, ssid)
        approvals = list(record.get("approved_open", []))
        approvals = [item for item in approvals if not (isinstance(item, dict) and item.get("digest") == digest)]
        approvals.append({"ref": ref, "digest": digest})
        record["approved_open"] = approvals
        record["authority_generation"] = expected + 1
        self._commit(lock, serial, expected, record)
        return self.sanitize(record)

    def allows_open(self, serial: str, ssid: str, now: datetime) -> tuple[AuthDecision, bool]:
        with self._locks.acquire(serial) as lock:
            decision, allowed, _, _ = self.allows_open_locked(lock, serial, ssid, now)
            return decision, allowed

    def allows_open_locked(
        self,
        lock: ExclusiveDeviceLock,
        serial: str,
        ssid: str,
        now: datetime,
        *,
        expected_revocation_epoch: int | None = None,
        expected_generation: int | None = None,
    ) -> tuple[AuthDecision, bool, int | None, int | None]:
        snapshot = self.snapshot_locked(lock, serial, "wifi_open_apply", now)
        decision = snapshot.decision
        if snapshot.revocation_epoch is None:
            return decision, False, None, None
        if expected_revocation_epoch is not None and snapshot.revocation_epoch != expected_revocation_epoch:
            return AuthDecision(AuthStatus.EXPIRED, decision.record), False, snapshot.revocation_epoch, snapshot.authority_generation
        if expected_generation is not None and snapshot.authority_generation != expected_generation:
            raise LockInfrastructureError("authority snapshot changed")
        if decision.status is not AuthStatus.OK or decision.record is None:
            return decision, False, snapshot.revocation_epoch, snapshot.authority_generation
        approvals = decision.record.get("approved_open")
        if not isinstance(approvals, list):
            return decision, False, snapshot.revocation_epoch, snapshot.authority_generation
        key = self._master_key(create=False)
        if key is None:
            return decision, False, snapshot.revocation_epoch, snapshot.authority_generation
        wanted = approval_digest(key, ssid)
        matched = any(
            isinstance(item, dict)
            and isinstance(item.get("digest"), str)
            and hmac.compare_digest(item["digest"], wanted)
            for item in approvals
        )
        return decision, matched, snapshot.revocation_epoch, snapshot.authority_generation
