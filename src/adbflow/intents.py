"""Secret-free v2 write intents, immutable history, and pure-local disposition."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from .contracts import CONTRACT, UUID4_RE
from .state import SecureStateRoot, StateSecurityError


_KEY_RE = re.compile(r"^[0-9a-f]{64}$")
_PENDING_FIELDS = frozenset(CONTRACT["pending_intent_schema"]["required"])
_AUDIT_FIELDS = frozenset(CONTRACT["local_disposition_audit_schema"]["required"])
_LOCAL_FIELDS = frozenset(
    CONTRACT["local_disposition_audit_schema"]["properties"]["local_disposition"]["required"]
)
_DEVICE_FIELDS = frozenset(
    {"alias", "masked_serial", "transport", "model", "identity_verified"}
)
_SCOPES = frozenset(CONTRACT["catalog_axes"]["verified_scope"])
_RESOLUTIONS = frozenset(
    {"aborted", "rejected", "mismatch", "verified"}
)


class PendingIntentPresent(Exception):
    pass


class IntentIdError(StateSecurityError):
    """Fixed invalid canonical identifier signal with no controllable value."""


class ArmCommitFailure(StateSecurityError):
    """Fixed arm failure carrying only durably confirmed sanitized facts."""

    def __init__(
        self,
        record: dict[str, Any],
        *,
        pending_intent_id: str | None,
        pending_retained: bool,
        archived_aborted: bool,
        original_device: dict[str, Any],
        commit_uncertain: bool = True,
    ) -> None:
        super().__init__("pending arm commit")
        self.pending_intent_id = pending_intent_id
        self.pending_retained = pending_retained
        self.archived_aborted = archived_aborted
        self.original_device = copy.deepcopy(original_device)
        self.intended_intent_id = record["intent_id"]
        self.commit_uncertain = commit_uncertain

    @property
    def pending_effect(self) -> str:
        """Explicit effect token for integration with BL-03 runtime validation."""
        return "ARMED_RETAINED" if self.pending_retained else "NONE"


def valid_intent_uuid(value: object) -> bool:
    return isinstance(value, str) and UUID4_RE.fullmatch(value) is not None


def valid_device_key(value: object) -> bool:
    return isinstance(value, str) and _KEY_RE.fullmatch(value) is not None


def canonical_time(now: datetime) -> str:
    if now.tzinfo is None:
        raise StateSecurityError("timestamp timezone")
    return (
        now.astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def valid_timestamp(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None


def canonical_json_bytes(value: dict[str, Any]) -> bytes:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    except Exception as exc:
        raise StateSecurityError("canonical json") from exc


def canonical_digest(value: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


class IntentStore:
    def __init__(self, state: SecureStateRoot) -> None:
        self._state = state

    @staticmethod
    def _filename(device_key: str) -> str:
        if not valid_device_key(device_key):
            raise StateSecurityError("device key")
        return f"{device_key}.json"

    @staticmethod
    def _history_filename(intent_id: str, resolution: str) -> str:
        if not valid_intent_uuid(intent_id) or resolution not in _RESOLUTIONS:
            raise StateSecurityError("history identifier")
        return f"{intent_id}.{resolution}.json"

    @staticmethod
    def _disposition_filename(intent_id: str) -> str:
        if not valid_intent_uuid(intent_id):
            raise StateSecurityError("disposition identifier")
        return f"{intent_id}.local-disposition-recorded.json"

    @staticmethod
    def _validate_device(value: object) -> bool:
        if not isinstance(value, dict) or frozenset(value) != _DEVICE_FIELDS:
            return False
        alias, masked = value.get("alias"), value.get("masked_serial")
        model = value.get("model")
        return (
            isinstance(alias, str)
            and bool(alias)
            and isinstance(masked, str)
            and bool(masked)
            and value.get("transport") == "usb"
            and (model is None or isinstance(model, str))
            and type(value.get("identity_verified")) is bool
        )

    @classmethod
    def _validate(cls, record: object) -> bool:
        if not isinstance(record, dict) or frozenset(record) != _PENDING_FIELDS:
            return False
        phase = record.get("phase")
        write = record.get("write_dispatched")
        transition = record.get("observed_transition")
        verified = record.get("verified")
        scope = record.get("verified_scope")
        if (
            record.get("record_type") != "pending_write_intent"
            or record.get("schema_version") != CONTRACT["schema_version"]
            or record.get("contract_id") != CONTRACT["contract_id"]
            or not valid_device_key(record.get("canonical_device_key"))
            or record.get("operation") != "wifi.connect.open"
            or not valid_intent_uuid(record.get("intent_id"))
            or phase not in ("armed", "dispatched")
            or type(write) is not bool
            or type(transition) is not bool
            or not (verified is None or type(verified) is bool)
            or scope not in _SCOPES
            or not valid_timestamp(record.get("created_at"))
            or not valid_timestamp(record.get("updated_at"))
            or not cls._validate_device(record.get("original_device"))
        ):
            return False
        if phase == "armed" and not (
            write is False
            and transition is False
            and verified is None
            and scope == "NONE"
        ):
            return False
        if phase == "dispatched" and write is not True:
            return False
        if transition and not (
            write is True
            and verified is True
            and scope == "ASSOCIATION_AND_USABLE_IP"
        ):
            return False
        if verified is True and scope != "ASSOCIATION_AND_USABLE_IP":
            return False
        if verified is None and scope != "NONE":
            return False
        return True

    @classmethod
    def _validate_audit(cls, audit: object) -> bool:
        if not isinstance(audit, dict) or frozenset(audit) != _AUDIT_FIELDS:
            return False
        original = audit.get("original_pending")
        local = audit.get("local_disposition")
        if (
            audit.get("record_type") != "local_disposition_audit"
            or audit.get("schema_version") != CONTRACT["schema_version"]
            or audit.get("contract_id") != CONTRACT["contract_id"]
            or not valid_intent_uuid(audit.get("intent_id"))
            or audit.get("resolution") != "LOCAL_DISPOSITION_RECORDED"
            or not valid_timestamp(audit.get("recorded_at"))
            or audit.get("locally_confirmed") is not True
            or audit.get("confirmation_channel")
            != "REQUIRED_VALUELESS_LOCAL_SWITCH"
            or not cls._validate(original)
            or original.get("intent_id") != audit.get("intent_id")
            or audit.get("original_pending_canonical_sha256")
            != canonical_digest(original)
            or not isinstance(local, dict)
            or frozenset(local) != _LOCAL_FIELDS
        ):
            return False
        return (
            local.get("reason_code") == "LOCAL_DISPOSITION_RECORDED"
            and local.get("status") == "PASS"
            and type(local.get("exit_code")) is int
            and local.get("exit_code") == 0
            and local.get("verified") is None
            and local.get("verified_scope") == "LOCAL_INTENT_METADATA"
            and all(
                type(local.get(name)) is int and local.get(name) == 0
                for name in (
                    "transport_calls",
                    "device_read_calls",
                    "credential_reads",
                    "write_start_calls",
                )
            )
            and local.get("authorization_check_performed") is False
            and local.get("authorization_revived") is False
            and local.get("original_write_dispatched")
            is original.get("write_dispatched")
            and local.get("original_observed_transition")
            is original.get("observed_transition")
            and local.get("original_verified") is original.get("verified")
        )

    @staticmethod
    def _fallback_device(device_key: str) -> dict[str, Any]:
        return {
            "alias": f"device-{device_key[:10]}",
            "masked_serial": f"[REDACTED_KEY_{device_key[:12]}]",
            "transport": "usb",
            "model": None,
            "identity_verified": False,
        }

    def _raw_active(self, device_key: str) -> dict[str, Any] | None:
        record = self._state.read_json("intents", self._filename(device_key))
        if record is None:
            return None
        if not self._validate(record) or record.get("canonical_device_key") != device_key:
            raise StateSecurityError("intent schema")
        return record

    def _read_disposition(self, intent_id: str) -> dict[str, Any] | None:
        audit = self._state.read_json(
            "intent-history", self._disposition_filename(intent_id)
        )
        if audit is None:
            return None
        if not self._validate_audit(audit):
            raise StateSecurityError("disposition audit schema")
        return audit

    def _reconcile_completed_disposition(
        self, device_key: str, current: dict[str, Any]
    ) -> bool:
        audit = self._read_disposition(current["intent_id"])
        if audit is None:
            return False
        if audit["original_pending"] != current:
            raise StateSecurityError("disposition journal mismatch")
        expected = state_json_bytes(current)
        self._state.remove_file(
            "intents", self._filename(device_key), expected=expected
        )
        return True

    def pending(self, device_key: str) -> dict[str, Any] | None:
        current = self._raw_active(device_key)
        if current is None:
            return None
        if self._reconcile_completed_disposition(device_key, current):
            return None
        return copy.deepcopy(current)

    def arm(
        self,
        device_key: str,
        now: datetime,
        original_device: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self._filename(device_key)
        if self.pending(device_key) is not None:
            raise PendingIntentPresent()
        intent_id = str(uuid4())
        if not valid_intent_uuid(intent_id):
            raise StateSecurityError("generated intent id")
        device = (
            copy.deepcopy(original_device)
            if original_device is not None
            else self._fallback_device(device_key)
        )
        if not self._validate_device(device):
            raise StateSecurityError("original device schema")
        timestamp = canonical_time(now)
        record = {
            "record_type": "pending_write_intent",
            "schema_version": CONTRACT["schema_version"],
            "contract_id": CONTRACT["contract_id"],
            "canonical_device_key": device_key,
            "operation": "wifi.connect.open",
            "intent_id": intent_id,
            "phase": "armed",
            "created_at": timestamp,
            "updated_at": timestamp,
            "write_dispatched": False,
            "observed_transition": False,
            "verified": None,
            "verified_scope": "NONE",
            "original_device": device,
        }
        if not self._validate(record):
            raise StateSecurityError("pending schema")
        try:
            self._state.atomic_json(
                "intents", self._filename(device_key), copy.deepcopy(record)
            )
        except StateSecurityError as exc:
            raise self._arm_failure_after_commit_fault(record) from exc
        return record

    def _arm_failure_after_commit_fault(
        self, record: dict[str, Any]
    ) -> ArmCommitFailure:
        key = record["canonical_device_key"]
        intended = copy.deepcopy(record)
        try:
            current = self._raw_active(key)
        except Exception:
            return ArmCommitFailure(
                intended,
                pending_intent_id=intended["intent_id"],
                pending_retained=True,
                archived_aborted=False,
                original_device=intended["original_device"],
            )
        if current is None:
            try:
                historical = self._archived(
                    intended["intent_id"], "aborted", key
                )
            except Exception:
                historical = None
            if historical is not None:
                return ArmCommitFailure(
                    intended,
                    pending_intent_id=intended["intent_id"],
                    pending_retained=False,
                    archived_aborted=True,
                    original_device=intended["original_device"],
                )
            return ArmCommitFailure(
                intended,
                pending_intent_id=None,
                pending_retained=False,
                archived_aborted=False,
                original_device=intended["original_device"],
            )
        if current != intended:
            return ArmCommitFailure(
                intended,
                pending_intent_id=current["intent_id"],
                pending_retained=True,
                archived_aborted=False,
                original_device=current["original_device"],
            )
        try:
            self.archive(intended, "aborted")
        except Exception:
            return self._reconcile_arm_failure(key, intended)
        return ArmCommitFailure(
            intended,
            pending_intent_id=intended["intent_id"],
            pending_retained=False,
            archived_aborted=True,
            original_device=intended["original_device"],
        )

    def _read_arm_failure_state(
        self, key: str, intended: dict[str, Any]
    ) -> tuple[
        dict[str, Any] | None,
        dict[str, Any] | None,
        bool,
        bool,
    ]:
        active: dict[str, Any] | None = None
        historical: dict[str, Any] | None = None
        active_uncertain = False
        history_uncertain = False
        try:
            active = self._raw_active(key)
        except Exception:
            active_uncertain = True
        try:
            historical = self._archived(
                intended["intent_id"], "aborted", key
            )
        except Exception:
            history_uncertain = True
        return active, historical, active_uncertain, history_uncertain

    @staticmethod
    def _failure_from_readback(
        intended: dict[str, Any],
        active: dict[str, Any] | None,
        historical: dict[str, Any] | None,
        *,
        commit_uncertain: bool,
    ) -> ArmCommitFailure:
        if active is not None:
            return ArmCommitFailure(
                intended,
                pending_intent_id=active["intent_id"],
                pending_retained=True,
                archived_aborted=historical is not None,
                original_device=active["original_device"],
                commit_uncertain=commit_uncertain,
            )
        if historical is not None:
            return ArmCommitFailure(
                intended,
                pending_intent_id=intended["intent_id"],
                pending_retained=False,
                archived_aborted=True,
                original_device=historical["original_device"],
                commit_uncertain=commit_uncertain,
            )
        return ArmCommitFailure(
            intended,
            pending_intent_id=intended["intent_id"],
            pending_retained=False,
            archived_aborted=False,
            original_device=intended["original_device"],
            commit_uncertain=True,
        )

    def _reconcile_arm_failure(
        self, key: str, intended: dict[str, Any]
    ) -> ArmCommitFailure:
        active, historical, active_uncertain, history_uncertain = (
            self._read_arm_failure_state(key, intended)
        )
        if active is not None:
            return self._failure_from_readback(
                intended,
                active,
                historical,
                commit_uncertain=True,
            )
        if active_uncertain or history_uncertain:
            # A failed confirmation read never proves absence. Recreate the
            # recoverable active from confirmed history or intended facts,
            # then accept only a fresh durable active readback.
            recover = historical if historical is not None else intended
            try:
                self._state.atomic_json(
                    "intents", self._filename(key), copy.deepcopy(recover)
                )
            except Exception:
                pass
            active, historical, active_uncertain, history_uncertain = (
                self._read_arm_failure_state(key, intended)
            )
            if active is not None:
                return self._failure_from_readback(
                    intended,
                    active,
                    historical,
                    commit_uncertain=True,
                )
            return ArmCommitFailure(
                intended,
                pending_intent_id=intended["intent_id"],
                pending_retained=True,
                archived_aborted=historical is not None,
                original_device=recover["original_device"],
                commit_uncertain=True,
            )
        if historical is not None:
            return self._failure_from_readback(
                intended,
                None,
                historical,
                commit_uncertain=True,
            )
        try:
            self._state.atomic_json(
                "intents", self._filename(key), copy.deepcopy(intended)
            )
        except Exception:
            pass
        active, historical, active_uncertain, history_uncertain = (
            self._read_arm_failure_state(key, intended)
        )
        if active is not None:
            return self._failure_from_readback(
                intended,
                active,
                historical,
                commit_uncertain=True,
            )
        if active_uncertain or history_uncertain:
            return ArmCommitFailure(
                intended,
                pending_intent_id=intended["intent_id"],
                pending_retained=True,
                archived_aborted=False,
                original_device=intended["original_device"],
                commit_uncertain=True,
            )
        return self._failure_from_readback(
            intended,
            None,
            None,
            commit_uncertain=True,
        )

    def mark_dispatched(
        self, record: dict[str, Any], *, updated_at: datetime | None = None
    ) -> dict[str, Any]:
        if not self._validate(record):
            raise StateSecurityError("pending schema")
        key = record["canonical_device_key"]
        current = self._raw_active(key)
        if current is None or current["intent_id"] != record["intent_id"]:
            raise StateSecurityError("intent changed")
        if current["write_dispatched"]:
            record.clear()
            record.update(copy.deepcopy(current))
            return copy.deepcopy(current)
        if current["phase"] != "armed":
            raise StateSecurityError("intent phase")
        updated = copy.deepcopy(current)
        updated["phase"] = "dispatched"
        updated["write_dispatched"] = True
        if updated_at is not None:
            updated["updated_at"] = canonical_time(updated_at)
        if not self._validate(updated):
            raise StateSecurityError("pending schema")
        self._state.atomic_json(
            "intents", self._filename(key), copy.deepcopy(updated)
        )
        record.clear()
        record.update(copy.deepcopy(updated))
        return copy.deepcopy(updated)

    def record_verification(
        self,
        record: dict[str, Any],
        *,
        verified: bool,
        observed_transition: bool,
        verified_scope: str,
        updated_at: datetime | None = None,
    ) -> dict[str, Any]:
        if not self._validate(record):
            raise StateSecurityError("pending schema")
        key = record["canonical_device_key"]
        current = self._raw_active(key)
        if current is None or current["intent_id"] != record["intent_id"]:
            raise StateSecurityError("intent changed")
        if not current["write_dispatched"] or current["phase"] != "dispatched":
            raise StateSecurityError("dispatch fact missing")
        if current["verified"] is not None:
            if current["verified"] is not verified:
                raise StateSecurityError("verification changed")
            if current["observed_transition"] or not observed_transition:
                record.clear()
                record.update(copy.deepcopy(current))
                return copy.deepcopy(current)
        transition = bool(current["observed_transition"] or observed_transition)
        if verified and verified_scope != "ASSOCIATION_AND_USABLE_IP":
            raise StateSecurityError("verification scope")
        if verified is None:
            raise StateSecurityError("verification value")
        if transition and (not verified or verified_scope != "ASSOCIATION_AND_USABLE_IP"):
            raise StateSecurityError("transition invariant")
        if verified is False and verified_scope not in (
            "NONE",
            "ASSOCIATION_AND_USABLE_IP",
        ):
            raise StateSecurityError("verification scope")
        updated = copy.deepcopy(current)
        updated["verified"] = verified
        updated["observed_transition"] = transition
        updated["verified_scope"] = verified_scope
        if updated_at is not None:
            updated["updated_at"] = canonical_time(updated_at)
        if not self._validate(updated):
            raise StateSecurityError("pending schema")
        self._state.atomic_json(
            "intents", self._filename(key), copy.deepcopy(updated)
        )
        record.clear()
        record.update(copy.deepcopy(updated))
        return copy.deepcopy(updated)

    def _archived(
        self, intent_id: str, resolution: str, device_key: str
    ) -> dict[str, Any] | None:
        record = self._state.read_json(
            "intent-history", self._history_filename(intent_id, resolution)
        )
        if record is None:
            return None
        if (
            not self._validate(record)
            or record.get("intent_id") != intent_id
            or record.get("canonical_device_key") != device_key
        ):
            raise StateSecurityError("history schema")
        return record

    def archive(self, record: dict[str, Any], resolution: str) -> None:
        if not self._validate(record) or resolution not in _RESOLUTIONS:
            raise StateSecurityError("archive invariant")
        key = record["canonical_device_key"]
        current = self._raw_active(key)
        if current is None:
            if self._archived(record["intent_id"], resolution, key) is not None:
                return
            raise StateSecurityError("intent missing")
        if current["intent_id"] != record["intent_id"]:
            raise StateSecurityError("intent changed")
        write = current["write_dispatched"]
        verified = current["verified"]
        scope = current["verified_scope"]
        if resolution == "aborted" and write:
            raise StateSecurityError("aborted after dispatch")
        if resolution == "verified" and not (write and verified is True):
            raise StateSecurityError("verified fact missing")
        if resolution == "rejected" and not (
            (write and verified is False and scope == "NONE")
            or (
                current["phase"] == "armed"
                and write is False
                and verified is None
                and scope == "NONE"
            )
        ):
            raise StateSecurityError("rejected fact missing")
        if resolution == "mismatch" and not (
            write and verified is False and scope == "ASSOCIATION_AND_USABLE_IP"
        ):
            raise StateSecurityError("mismatch fact missing")
        target = self._history_filename(record["intent_id"], resolution)
        self._state.archive(
            "intents", self._filename(key), "intent-history", target
        )

    def dispose(self, record: dict[str, Any], now: datetime) -> dict[str, Any]:
        if not self._validate(record):
            raise StateSecurityError("pending schema")
        key = record["canonical_device_key"]
        current = self._raw_active(key)
        if current is None or current["intent_id"] != record["intent_id"]:
            raise StateSecurityError("intent changed")
        intent_id = current["intent_id"]
        original = copy.deepcopy(current)
        digest = canonical_digest(original)
        audit = {
            "record_type": "local_disposition_audit",
            "schema_version": CONTRACT["schema_version"],
            "contract_id": CONTRACT["contract_id"],
            "intent_id": intent_id,
            "resolution": "LOCAL_DISPOSITION_RECORDED",
            "recorded_at": canonical_time(now),
            "locally_confirmed": True,
            "confirmation_channel": "REQUIRED_VALUELESS_LOCAL_SWITCH",
            "original_pending": original,
            "original_pending_canonical_sha256": digest,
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
                "original_write_dispatched": original["write_dispatched"],
                "original_observed_transition": original["observed_transition"],
                "original_verified": original["verified"],
            },
        }
        if not self._validate_audit(audit):
            raise StateSecurityError("audit schema")
        existing = self._read_disposition(intent_id)
        if existing is None:
            payload = self._state._json_bytes(audit)
            self._state.atomic_bytes_new(
                "intent-history", self._disposition_filename(intent_id), payload
            )
        elif existing["original_pending"] != original:
            raise StateSecurityError("disposition journal mismatch")
        expected = state_json_bytes(original)
        self._state.remove_file(
            "intents", self._filename(key), expected=expected
        )
        return copy.deepcopy(existing if existing is not None else audit)

    def list_safe(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for name in self._state.list_directory("intents"):
            if name.startswith("."):
                continue
            self._state._validate_name("intents", name)
            key = name[:-5]
            record = self.pending(key)
            if record is not None:
                items.append(record)
        return items


def state_json_bytes(record: dict[str, Any]) -> bytes:
    """Canonical on-disk bytes used to ensure a disposition clears the exact source."""
    try:
        return (
            json.dumps(
                record, ensure_ascii=True, sort_keys=True, separators=(",", ":")
            ).encode("ascii")
            + b"\n"
        )
    except Exception as exc:
        raise StateSecurityError("canonical state bytes") from exc
