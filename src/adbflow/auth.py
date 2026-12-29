"""Locked authority records with a monotonic epoch anchor and keyed identity."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

from .contracts import CONTRACT, INPUT_OPTION_TYPES
from .locking import CanonicalLockManager, ExclusiveDeviceLock, LockInfrastructureError
from .m7 import IdentityError, InstallationIdentity, device_ref_for_key, display_for_key, valid_device_ref
from .redaction import approval_digest, canonical_device_key, safe_model, valid_action, valid_alias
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
    anchor_generation: int | None = None


_AUTHORITY_FIELDS = {
    "schema_version", "contract_id", "namespace", "transport",
    "canonical_device_key", "device_ref", "alias", "masked_serial", "created_at", "expires_at",
    "purpose", "actions", "not_timeprice", "revoked_at", "observed",
    "approved_open", "revocation_epoch", "authority_generation",
}
_ANCHOR_FIELDS = {
    "schema_version", "contract_id", "namespace", "canonical_device_key",
    "revocation_high_water", "authority_generation", "authority_record_sha256",
}


class AuthorizationStore:
    """Every authority mutation and decision is serialized by one OS lock."""

    def __init__(self, state: SecureStateRoot) -> None:
        self._state = state
        self._locks = CanonicalLockManager(state)

    @staticmethod
    def _key(serial: str) -> str:
        return canonical_device_key(serial)

    @staticmethod
    def _filename(serial: str) -> str:
        return f"{canonical_device_key(serial)}.json"

    @staticmethod
    def _anchor_filename(serial: str) -> str:
        return f"{canonical_device_key(serial)}.anchor.json"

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

    @staticmethod
    def _digest(record: dict[str, Any]) -> str:
        encoded = json.dumps(
            record, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("ascii")
        return hashlib.sha256(encoded).hexdigest()

    @classmethod
    def _validate(cls, record: object, key: str) -> dict[str, Any]:
        if not isinstance(record, dict) or set(record) != _AUTHORITY_FIELDS:
            raise StateSecurityError("authority schema")
        if (
            record.get("schema_version") != "2.1"
            or record.get("contract_id") != CONTRACT["contract_id"]
            or record.get("namespace") != "adbflow.phase1"
            or record.get("transport") != "usb"
            or record.get("canonical_device_key") != key
            or not valid_device_ref(record.get("device_ref"))
            or not isinstance(record.get("alias"), str)
            or not isinstance(record.get("alias"), str)
            or len(record["alias"]) != 17 or not record["alias"].startswith("device-")
            or any(ch not in "0123456789abcdef" for ch in record["alias"][7:])
            or not isinstance(record.get("masked_serial"), str)
            or not record["masked_serial"].startswith("[REDACTED_HMAC_")
            or not record["masked_serial"].endswith("]")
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
        if any(not isinstance(observed.get(name), str) or not observed[name] for name in observed):
            raise StateSecurityError("authority observation")
        if any(safe_model(observed[name]) != observed[name] for name in observed):
            raise StateSecurityError("authority observation unsafe model")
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

    @classmethod
    def _validate_anchor(cls, anchor: object, key: str) -> dict[str, Any]:
        if not isinstance(anchor, dict) or set(anchor) != _ANCHOR_FIELDS:
            raise StateSecurityError("epoch anchor schema")
        if (
            anchor.get("schema_version") != "2.1"
            or anchor.get("contract_id") != CONTRACT["contract_id"]
            or anchor.get("namespace") != "adbflow.phase1"
            or anchor.get("canonical_device_key") != key
            or not cls._valid_epoch(anchor.get("revocation_high_water"))
            or not cls._valid_epoch(anchor.get("authority_generation"))
            or not isinstance(anchor.get("authority_record_sha256"), str)
            or len(anchor["authority_record_sha256"]) != 64
            or any(ch not in "0123456789abcdef" for ch in anchor["authority_record_sha256"])
        ):
            raise StateSecurityError("epoch anchor schema")
        return anchor

    def _load_key(
        self, key: str
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        record = self._state.read_json("auth", f"{key}.json")
        anchor = self._state.read_json("auth", f"{key}.anchor.json")
        ledger = self._state.read_json("locks", f"{key}.authority.json")
        if record is None:
            if anchor is not None or ledger is not None:
                raise StateSecurityError("epoch monotonic root orphan")
            return None, None
        validated = self._validate(record, key)
        if anchor is None or ledger is None:
            raise StateSecurityError("epoch monotonic root missing")
        checked_anchor = self._validate_anchor(anchor, key)
        checked_ledger = self._validate_anchor(ledger, key)
        if (
            validated["authority_generation"] != checked_anchor["authority_generation"]
            or validated["revocation_epoch"] != checked_anchor["revocation_high_water"]
            or self._digest(validated) != checked_anchor["authority_record_sha256"]
            or checked_ledger != checked_anchor
        ):
            raise StateSecurityError("epoch monotonic root mismatch")
        return validated, checked_anchor

    def _load(self, serial: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str]:
        key = self._key(serial)
        record, anchor = self._load_key(key)
        return record, anchor, key

    @staticmethod
    def _lock_key(lock: ExclusiveDeviceLock, serial: str) -> str:
        key = canonical_device_key(serial)
        lock.assert_owned(key)
        return key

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
        record, _anchor, _key = self._load(serial)
        return record

    def raw_lookup_key(self, key: str) -> dict[str, Any] | None:
        if len(key) != 64 or any(ch not in "0123456789abcdef" for ch in key):
            raise StateSecurityError("canonical key")
        record, _anchor = self._load_key(key)
        return record

    def verify_integrity_locked(self, lock: ExclusiveDeviceLock, serial: str) -> None:
        """Validate record/anchor consistency without requiring live authorization."""
        self._lock_key(lock, serial)
        record, anchor, _ = self._load(serial)
        if (record is None) != (anchor is None):
            raise StateSecurityError("authority anchor record mismatch")

    def snapshot_locked(
        self, lock: ExclusiveDeviceLock, serial: str, action: str, now: datetime
    ) -> AuthoritySnapshot:
        key = self._lock_key(lock, serial)
        record, anchor, _ = self._load(serial)
        if record is not None:
            try:
                installation_key = InstallationIdentity(self._state).require_verified_key()
            except (IdentityError, StateSecurityError) as exc:
                raise StateSecurityError("installation identity unavailable") from exc
            if not valid_device_ref(record.get("device_ref")) or not hmac.compare_digest(
                record["device_ref"], device_ref_for_key(installation_key, key)
            ):
                raise StateSecurityError("stored device_ref mismatch")
            alias, masked = display_for_key(installation_key, serial)
            if record.get("alias") != alias or record.get("masked_serial") != masked:
                raise StateSecurityError("stored keyed display mismatch")
        decision = self._decision_from(record, action, now)
        return AuthoritySnapshot(
            decision=decision,
            revocation_epoch=(
                record["revocation_epoch"] if record is not None
                else anchor["revocation_high_water"] if anchor is not None else None
            ),
            authority_generation=None if record is None else record["authority_generation"],
            canonical_device_key=key,
            anchor_generation=None if anchor is None else anchor["authority_generation"],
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
        key = self._lock_key(lock, serial)
        current, anchor, _ = self._load(serial)
        actual_generation = None if current is None else current["authority_generation"]
        if actual_generation != expected_generation:
            raise LockInfrastructureError("stale authority generation")
        new_generation = record["authority_generation"]
        if new_generation != (0 if actual_generation is None else actual_generation + 1):
            raise LockInfrastructureError("authority generation did not advance")
        expected_anchor_generation = None if new_generation == 0 else new_generation - 1
        actual_anchor_generation = None if anchor is None else anchor["authority_generation"]
        if actual_anchor_generation != expected_anchor_generation:
            raise LockInfrastructureError("epoch anchor generation changed")
        high_water = 0 if anchor is None else anchor["revocation_high_water"]
        if record["revocation_epoch"] < high_water:
            raise LockInfrastructureError("revocation epoch regressed")
        validated = self._validate(record, key)
        lock.assert_owned(key)
        self._state.atomic_json("auth", self._filename(serial), validated)
        lock.assert_owned(key)
        new_anchor = {
            "schema_version": "2.1",
            "contract_id": CONTRACT["contract_id"],
            "namespace": "adbflow.phase1",
            "canonical_device_key": key,
            "revocation_high_water": validated["revocation_epoch"],
            "authority_generation": validated["authority_generation"],
            "authority_record_sha256": self._digest(validated),
        }
        self._state.atomic_json("auth", self._anchor_filename(serial), new_anchor)
        lock.assert_owned(key)
        self._state.atomic_json("locks", f"{key}.authority.json", new_anchor)
        lock.assert_owned(key)
        committed, committed_anchor, _ = self._load(serial)
        if (
            committed is None
            or committed_anchor is None
            or committed["authority_generation"] != new_generation
            or committed_anchor["revocation_high_water"] < high_water
            or self._state.read_json("locks", f"{key}.authority.json") != new_anchor
        ):
            raise LockInfrastructureError("authority confirmation")

    def _mapping_key(self, create: bool) -> bytes | None:
        return InstallationIdentity(self._state).require_verified_key()

    def _installation_established(self) -> bool:
        """Return true for any durable authority footprint, not only a live record."""
        for path in self._state.directory("auth").iterdir():
            name = path.name
            if name.startswith(".") or name in (
                "authority-map.key", "authority-map.commitment.json", "open-approval.key"
            ):
                continue
            if name.endswith(".anchor.json"):
                candidate = name[:-len(".anchor.json")]
            elif name.endswith(".json"):
                candidate = name[:-5]
            else:
                continue
            if len(candidate) != 64 or any(ch not in "0123456789abcdef" for ch in candidate):
                raise StateSecurityError("authority path")
            return True
        for path in self._state.directory("locks").iterdir():
            name = path.name
            if name.startswith(".") or not name.endswith(".authority.json"):
                continue
            candidate = name[:-len(".authority.json")]
            if len(candidate) != 64 or any(ch not in "0123456789abcdef" for ch in candidate):
                raise StateSecurityError("authority ledger path")
            return True
        return False

    def _identity(self, serial: str, *, allow_create: bool) -> tuple[str, str]:
        return display_for_key(self._mapping_key(create=False), serial)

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
        key = self._lock_key(lock, serial)
        if not actions or any(not valid_action(action) for action in actions):
            raise StateSecurityError("actions")
        if any(action not in INPUT_OPTION_TYPES["actions"]["values"] for action in actions):
            raise StateSecurityError("actions")
        if purpose not in INPUT_OPTION_TYPES["purpose"]["values"]:
            raise StateSecurityError("purpose")
        if not valid_alias(alias) or type(ttl_minutes) is not int or not 1 <= ttl_minutes <= 480:
            raise StateSecurityError("registration")
        if set(observed_inventory) != {"model", "product", "device"} or any(
            not isinstance(value, str) or not value for value in observed_inventory.values()
        ):
            raise StateSecurityError("registration observation")
        existing, anchor, _ = self._load(serial)
        if existing is not None and existing.get("revoked_at") is not None:
            raise StateSecurityError("revoked authority cannot be reactivated")
        if anchor is not None and anchor["revocation_high_water"] > 0:
            raise StateSecurityError("revocation high-water prevents reactivation")
        expected = None if existing is None else existing["authority_generation"]
        high_water = 0 if anchor is None else anchor["revocation_high_water"]
        generation = 0 if existing is None and anchor is None else (
            (anchor["authority_generation"] if existing is None else existing["authority_generation"]) + 1
        )
        # M7 r1 uses the single verified installation key. Ordinary registration
        # never creates, repairs or rotates that key.
        installation_key = InstallationIdentity(self._state).require_verified_key()
        opaque_alias, masked = display_for_key(installation_key, serial)
        device_ref = device_ref_for_key(installation_key, key)
        approval_key = self._master_key(create=True)
        if approval_key is None:
            raise StateSecurityError("approval key missing for established installation")
        record = {
            "schema_version": "2.1",
            "contract_id": CONTRACT["contract_id"],
            "namespace": "adbflow.phase1",
            "transport": "usb",
            "canonical_device_key": key,
            "device_ref": device_ref,
            "alias": opaque_alias,
            "masked_serial": masked,
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(minutes=ttl_minutes)).isoformat(),
            "purpose": purpose,
            "actions": sorted(set(actions)),
            "not_timeprice": True,
            "revoked_at": None,
            "observed": dict(observed_inventory),
            "approved_open": [],
            "revocation_epoch": high_water,
            "authority_generation": generation,
        }
        self._commit(lock, serial, expected, record)
        return self.sanitize(record)

    def revoke(self, serial: str, now: datetime) -> bool:
        with self._locks.acquire(serial) as lock:
            return self.revoke_locked(lock, serial, now) is not None

    def revoke_locked(
        self, lock: ExclusiveDeviceLock, serial: str, now: datetime
    ) -> dict[str, Any] | None:
        self._lock_key(lock, serial)
        record, anchor, _ = self._load(serial)
        if record is None or record.get("revoked_at") is not None:
            return None
        expected = record["authority_generation"]
        high_water = anchor["revocation_high_water"]
        updated = dict(record)
        updated["revoked_at"] = now.isoformat()
        updated["revocation_epoch"] = max(record["revocation_epoch"], high_water) + 1
        updated["authority_generation"] = expected + 1
        self._commit(lock, serial, expected, updated)
        return updated

    def list_safe(self) -> list[dict[str, Any]]:
        folder = self._state.directory("auth")
        result: list[dict[str, Any]] = []
        for path in sorted(folder.iterdir(), key=lambda item: item.name):
            if (
                path.suffix != ".json"
                or path.name.startswith(".")
                or path.name.endswith(".anchor.json")
                or path.name in {
                    "authority-map.commitment.json",
                    "authority-map.commitment.journal.json",
                    "trust-anchors.registry.json",
                }
            ):
                continue
            key = path.name[:-5]
            if len(key) != 64 or any(ch not in "0123456789abcdef" for ch in key):
                raise StateSecurityError("authority path")
            record, _anchor = self._load_key(key)
            if record is not None:
                result.append(self.sanitize(record))
        return result

    @staticmethod
    def sanitize(record: dict[str, Any]) -> dict[str, Any]:
        approvals = record.get("approved_open", [])
        refs = sorted({
            item["ref"] for item in approvals
            if isinstance(item, dict) and isinstance(item.get("ref"), str)
        }) if isinstance(approvals, list) else []
        return {
            "device_ref": record.get("device_ref"),
            "alias": record.get("alias", "device"),
            "masked_serial": record.get("masked_serial", "[REDACTED]"),
            "transport": "usb",
            "created_at": record.get("created_at"),
            "expires_at": record.get("expires_at"),
            "revoked": record.get("revoked_at") is not None,
            "purpose": record.get("purpose", ""),
            "actions": record.get("actions", []),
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
        if self._installation_established():
            raise StateSecurityError("approval key missing for established installation")
        new_key = secrets.token_bytes(32)
        try:
            self._state.atomic_bytes_new("auth", "open-approval.key", new_key)
            return new_key
        except StateSecurityError:
            data = self._state.read_bytes("auth", "open-approval.key", max_bytes=32)
            if data is None or len(data) != 32:
                raise
            return data

    def approve_open(
        self, serial: str, ssid: str, ref: str, now: datetime
    ) -> dict[str, Any] | None:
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
        InstallationIdentity(self._state).require_verified_key()
        key = self._master_key(create=True)
        assert key is not None
        digest = approval_digest(key, ssid)
        approvals = list(record.get("approved_open", []))
        approvals = [
            item for item in approvals
            if not (isinstance(item, dict) and item.get("digest") == digest)
        ]
        approvals.append({"ref": ref, "digest": digest})
        record["approved_open"] = approvals
        record["authority_generation"] = expected + 1
        self._commit(lock, serial, expected, record)
        return self.sanitize(record)

    def allows_open(
        self, serial: str, ssid: str, now: datetime
    ) -> tuple[AuthDecision, bool]:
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
        epoch = snapshot.revocation_epoch
        generation = snapshot.authority_generation
        if expected_revocation_epoch is not None and epoch is not None and epoch < expected_revocation_epoch:
            raise LockInfrastructureError("revocation epoch regressed")
        if expected_revocation_epoch is not None and epoch is not None and epoch > expected_revocation_epoch:
            return AuthDecision(AuthStatus.EXPIRED, decision.record), False, epoch, generation
        if expected_generation is not None and generation != expected_generation:
            raise LockInfrastructureError("authority generation mismatch")
        if epoch is None:
            return decision, False, None, None
        if decision.status is not AuthStatus.OK or decision.record is None:
            return decision, False, epoch, generation
        approvals = decision.record.get("approved_open")
        if not isinstance(approvals, list):
            return decision, False, epoch, generation
        InstallationIdentity(self._state).require_verified_key()
        key = self._master_key(create=False)
        if key is None:
            raise StateSecurityError("approval key missing")
        wanted = approval_digest(key, ssid)
        matched = any(
            isinstance(item, dict)
            and isinstance(item.get("digest"), str)
            and hmac.compare_digest(item["digest"], wanted)
            for item in approvals
        )
        return decision, matched, epoch, generation
