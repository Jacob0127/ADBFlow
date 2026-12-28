"""Schema-v2 intents with recoverable Popen admissions and dispatch facts."""

from __future__ import annotations

import hashlib
import hmac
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
_AUTH_MODEL = re.compile(r"^m-[0-9a-f]{32}$")
_RESOLUTIONS = {"aborted", "rejected", "mismatch", "verified"}
_ADMISSION_FIELDS = {
    "record_type", "schema_version", "contract_id", "canonical_device_key",
    "operation", "intent_id", "admitted_at", "original_device", "resume_state",
    "resumed_at",
}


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
    def _dispatch_name(device_key: str) -> str:
        if _KEY.fullmatch(device_key) is None:
            raise StateSecurityError("device key")
        return f"{device_key}.dispatch"

    @staticmethod
    def _admission_name(device_key: str) -> str:
        if _KEY.fullmatch(device_key) is None:
            raise StateSecurityError("device key")
        return f"{device_key}.admission"

    @staticmethod
    def _device(device: dict[str, Any] | None) -> dict[str, Any]:
        if device is None:
            raise StateSecurityError("original device evidence")
        return dict(device)

    @staticmethod
    def _validate_device(device: object) -> bool:
        # Pending and admission records never carry a raw model string. The
        # only admitted value is an installation-keyed opaque provenance token,
        # checked against the authority observation before projection.
        return (
            isinstance(device, dict)
            and set(device) == {"alias", "masked_serial", "transport", "model", "identity_verified"}
            and isinstance(device.get("alias"), str) and _OPAQUE_ALIAS.fullmatch(device["alias"]) is not None
            and isinstance(device.get("masked_serial"), str) and _MASKED_SERIAL.fullmatch(device["masked_serial"]) is not None
            and device.get("transport") == "usb"
            and (
                device.get("model") is None
                or (isinstance(device.get("model"), str) and _AUTH_MODEL.fullmatch(device["model"]) is not None)
            )
            and (device.get("identity_verified") is True or device.get("identity_verified") is False)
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
            or not (record.get("verified") is True or record.get("verified") is False or record.get("verified") is None)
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

    @classmethod
    def _validate_admission(cls, record: object, key: str) -> dict[str, Any]:
        if not isinstance(record, dict) or set(record) != _ADMISSION_FIELDS:
            raise StateSecurityError("admission schema")
        if (
            record.get("record_type") != "popen_admission"
            or record.get("schema_version") != "2.0"
            or record.get("contract_id") != CONTRACT["contract_id"]
            or record.get("canonical_device_key") != key
            or record.get("operation") != "wifi.connect.open"
            or not isinstance(record.get("intent_id"), str)
            or _UUID4.fullmatch(record["intent_id"]) is None
            or not _valid_time(record.get("admitted_at"))
            or record.get("resume_state") not in ("admitted", "resumed")
            or (
                record.get("resume_state") == "admitted" and record.get("resumed_at") is not None
            )
            or (
                record.get("resume_state") == "resumed" and not _valid_time(record.get("resumed_at"))
            )
            or not cls._validate_device(record.get("original_device"))
        ):
            raise StateSecurityError("admission schema")
        return record

    def _read_main(self, key: str) -> dict[str, Any] | None:
        record = self._state.read_json("intents", self._filename(key))
        if record is None:
            return None
        if not self._validate(record) or record.get("canonical_device_key") != key:
            raise StateSecurityError("intent schema")
        return record

    def _read_dispatch_sidecar(self, key: str) -> dict[str, Any] | None:
        record = self._state.read_json("intents", self._dispatch_name(key))
        if record is None:
            return None
        if not self._validate(record) or record.get("canonical_device_key") != key or record["phase"] != "dispatched":
            raise StateSecurityError("dispatch sidecar schema")
        return record

    def _read_admission(self, key: str) -> dict[str, Any] | None:
        record = self._state.read_json("intents", self._admission_name(key))
        if record is None:
            return None
        return self._validate_admission(record, key)

    def public_dispatched_confirmed(self, record: dict[str, Any]) -> bool:
        """Report only the pending/sidecar write result, excluding resume journal projection."""
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            return False
        try:
            main = self._read_main(key)
            sidecar = self._read_dispatch_sidecar(key)
        except StateSecurityError:
            return False
        current = sidecar or main
        return (
            current is not None
            and current.get("intent_id") == record.get("intent_id")
            and current.get("phase") == "dispatched"
            and current.get("write_dispatched") is True
            and current.get("original_device") == record.get("original_device")
        )

    def public_dispatch_is_sidecar_only(self, record: dict[str, Any]) -> bool:
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            return False
        try:
            main = self._read_main(key)
            sidecar = self._read_dispatch_sidecar(key)
        except StateSecurityError:
            return False
        return (
            sidecar is not None
            and sidecar.get("intent_id") == record.get("intent_id")
            and sidecar.get("original_device") == record.get("original_device")
            and (main is None or main.get("phase") != "dispatched")
        )

    def pending(self, device_key: str) -> dict[str, Any] | None:
        main = self._read_main(device_key)
        sidecar = self._read_dispatch_sidecar(device_key)
        admission = self._read_admission(device_key)
        if sidecar is not None:
            if main is not None and main["intent_id"] != sidecar["intent_id"]:
                raise StateSecurityError("dispatch sidecar intent mismatch")
            if admission is not None and (
                admission["intent_id"] != sidecar["intent_id"]
                or admission["original_device"] != sidecar["original_device"]
            ):
                raise StateSecurityError("admission sidecar mismatch")
            return sidecar
        if admission is not None:
            if main is None:
                raise StateSecurityError("admission intent orphan")
            if admission["intent_id"] != main["intent_id"] or admission["original_device"] != main["original_device"]:
                raise StateSecurityError("admission intent mismatch")
        if main is not None and admission is not None and admission["resume_state"] == "resumed":
            if main["phase"] == "armed":
                projected = dict(main)
                projected["phase"] = "dispatched"
                projected["write_dispatched"] = True
                projected["updated_at"] = admission["resumed_at"]
                if not self._validate(projected):
                    raise StateSecurityError("resume dispatch projection")
                return projected
        return main

    def _persist_resumed_dispatch(
        self,
        current: dict[str, Any],
        *,
        lock: ExclusiveDeviceLock | None,
    ) -> dict[str, Any]:
        """Make a resumed admission projection durable in the pending/sidecar pair."""
        key = current.get("canonical_device_key")
        if not isinstance(key, str) or not self._validate(current):
            raise StateSecurityError("resumed dispatch schema")
        self._assert_lock(lock, key)
        main = self._read_main(key)
        sidecar = self._read_dispatch_sidecar(key)
        if current["phase"] != "dispatched" or main is None or main["phase"] != "armed" or sidecar is not None:
            return current
        self._assert_lock(lock, key)
        self._state.atomic_json("intents", self._dispatch_name(key), current)
        try:
            self._assert_lock(lock, key)
            self._state.atomic_json("intents", self._filename(key), current)
        except BaseException:
            # The sidecar is already a complete durable dispatched fact.
            return current
        try:
            self._state.remove_file("intents", self._dispatch_name(key))
        except BaseException:
            pass
        try:
            self._clear_admission(key, current["intent_id"])
        except BaseException:
            pass
        return current

    @staticmethod
    def _assert_lock(lock: ExclusiveDeviceLock | None, device_key: str) -> None:
        if lock is not None:
            lock.assert_owned(device_key)

    def _clear_admission(self, device_key: str, intent_id: str | None = None) -> None:
        admission = self._read_admission(device_key)
        if admission is None:
            return
        if intent_id is not None and admission["intent_id"] != intent_id:
            return
        self._state.remove_file("intents", self._admission_name(device_key))

    def arm(
        self,
        device_key: str,
        now: datetime,
        original_device: dict[str, Any] | None = None,
        *,
        lock: ExclusiveDeviceLock | None = None,
        trusted_model_origin: bool = False,
    ) -> dict[str, Any]:
        self._assert_lock(lock, device_key)
        if self.pending(device_key) is not None:
            raise PendingIntentPresent()
        self._clear_admission(device_key)
        timestamp = now.isoformat()
        original = self._device(original_device)
        if original["model"] is not None:
            if trusted_model_origin:
                original["model"] = self._authenticated_model(device_key, original["model"])
            elif _AUTH_MODEL.fullmatch(original["model"]) is None:
                raise StateSecurityError("original model provenance missing")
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
            "original_device": original,
        }
        if not self._validate(record):
            raise StateSecurityError("intent construction")
        self._assert_lock(lock, device_key)
        self._state.atomic_json("intents", self._filename(device_key), record)
        return record

    def _authenticated_model(self, device_key: str, model: str) -> str:
        key = self._state.read_bytes("auth", "authority-map.key", max_bytes=32)
        if key is None or len(key) != 32:
            raise StateSecurityError("installation identity key missing")
        digest = hmac.new(
            key,
            b"adbflow.pending.model.v1\0" + device_key.encode("ascii") + b"\0" + model.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()[:32]
        return f"m-{digest}"

    def device_matches_authority(self, record: dict[str, Any], authority: dict[str, Any] | None) -> bool:
        device = record.get("original_device")
        key = record.get("canonical_device_key")
        if not isinstance(device, dict) or not isinstance(key, str):
            return False
        model = device.get("model")
        if authority is None:
            return model is None
        observed = authority.get("observed")
        if not isinstance(observed, dict) or not isinstance(observed.get("model"), str):
            return False
        try:
            expected = self._authenticated_model(key, observed["model"])
        except StateSecurityError:
            return False
        return (
            device.get("alias") == authority.get("alias")
            and device.get("masked_serial") == authority.get("masked_serial")
            and isinstance(model, str)
            and hmac.compare_digest(model, expected)
        )

    def validate_stored_origins(self, authority_lookup: Any) -> None:
        folder = self._state.directory("intent-history")
        for path in folder.iterdir():
            if path.suffix != ".json" or path.name.startswith("."):
                continue
            stored = self._state.read_json("intent-history", path.name)
            if stored is None:
                raise StateSecurityError("history schema")
            pending = stored.get("original_pending") if stored.get("record_type") == "local_disposition_audit" else stored
            if not isinstance(pending, dict) or not self._validate(pending):
                raise StateSecurityError("history intent schema")
            authority = authority_lookup(pending["canonical_device_key"])
            if not self.device_matches_authority(pending, authority):
                raise StateSecurityError("history model provenance")

    def admit_popen(
        self,
        record: dict[str, Any],
        now: datetime,
        *,
        lock: ExclusiveDeviceLock,
    ) -> dict[str, Any]:
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            raise StateSecurityError("intent key")
        self._assert_lock(lock, key)
        current = self.pending(key)
        if (
            current is None or current["intent_id"] != record.get("intent_id")
            or current["phase"] != "armed"
        ):
            raise StateSecurityError("admission intent changed")
        admission = {
            "record_type": "popen_admission",
            "schema_version": "2.0",
            "contract_id": CONTRACT["contract_id"],
            "canonical_device_key": key,
            "operation": "wifi.connect.open",
            "intent_id": current["intent_id"],
            "admitted_at": now.isoformat(),
            "original_device": current["original_device"],
            "resume_state": "admitted",
            "resumed_at": None,
        }
        self._validate_admission(admission, key)
        self._assert_lock(lock, key)
        self._state.atomic_json("intents", self._admission_name(key), admission)
        return admission

    def clear_admission(
        self,
        record: dict[str, Any],
        *,
        lock: ExclusiveDeviceLock | None = None,
    ) -> None:
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            raise StateSecurityError("intent key")
        self._assert_lock(lock, key)
        self._clear_admission(key, record.get("intent_id"))

    def resume_admission_confirmed(self, record: dict[str, Any]) -> bool:
        """Check the pre-resume admission record without promoting it to dispatch."""
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            return False
        admission = self._state.read_json("intents", self._admission_name(key))
        if admission is None:
            return False
        try:
            checked = self._validate_admission(admission, key)
        except StateSecurityError:
            return False
        return (
            checked.get("intent_id") == record.get("intent_id")
            and checked.get("original_device") == record.get("original_device")
        )

    def record_resume_success(
        self,
        record: dict[str, Any],
        now: datetime,
        *,
        lock: ExclusiveDeviceLock,
    ) -> dict[str, Any]:
        """Journal actual OS resume separately from public committed dispatch."""
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            raise StateSecurityError("intent key")
        self._assert_lock(lock, key)
        admission = self._state.read_json("intents", self._admission_name(key))
        if admission is None:
            raise StateSecurityError("admission intent missing")
        checked = self._validate_admission(admission, key)
        if checked["intent_id"] != record.get("intent_id") or checked["original_device"] != record.get("original_device"):
            raise StateSecurityError("admission intent changed")
        if checked["resume_state"] == "resumed":
            return checked
        resumed = dict(checked)
        resumed["resume_state"] = "resumed"
        resumed["resumed_at"] = now.isoformat()
        self._validate_admission(resumed, key)
        self._assert_lock(lock, key)
        self._state.atomic_json("intents", self._admission_name(key), resumed)
        return resumed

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
        if current is None or current["intent_id"] != record.get("intent_id"):
            raise StateSecurityError("intent changed")
        if current["phase"] == "dispatched":
            return self._persist_resumed_dispatch(current, lock=lock)
        current["phase"] = "dispatched"
        current["write_dispatched"] = True
        current["updated_at"] = now.isoformat()
        if not self._validate(current):
            raise StateSecurityError("intent dispatch")
        self._assert_lock(lock, key)
        self._state.atomic_json("intents", self._filename(key), current)
        try:
            self._clear_admission(key, current["intent_id"])
        except StateSecurityError:
            # Main dispatch fact is already durable; a stale admission is
            # harmless and never overrides the dispatched main record.
            pass
        return current

    def recover_dispatched(
        self,
        record: dict[str, Any],
        now: datetime,
        *,
        lock: ExclusiveDeviceLock,
    ) -> dict[str, Any]:
        """Persist a fallback dispatched fact when the primary update failed."""
        key = record.get("canonical_device_key")
        if not isinstance(key, str):
            raise StateSecurityError("intent key")
        self._assert_lock(lock, key)
        current = self.pending(key)
        if current is None or current["intent_id"] != record.get("intent_id"):
            raise StateSecurityError("dispatch recovery intent changed")
        if current["phase"] == "dispatched":
            return self._persist_resumed_dispatch(current, lock=lock)
        dispatched = dict(current)
        dispatched["phase"] = "dispatched"
        dispatched["write_dispatched"] = True
        dispatched["updated_at"] = now.isoformat()
        if not self._validate(dispatched):
            raise StateSecurityError("dispatch recovery schema")
        self._assert_lock(lock, key)
        self._state.atomic_json("intents", self._dispatch_name(key), dispatched)
        # Prefer a consistent primary once possible, but retain the sidecar if
        # the primary filesystem operation is still faulted.
        try:
            self._assert_lock(lock, key)
            self._state.atomic_json("intents", self._filename(key), dispatched)
        except BaseException:
            # The sidecar write already completed, so this is a durable
            # dispatched fact even when the optional primary update fails.
            return dispatched
        try:
            self._state.remove_file("intents", self._dispatch_name(key))
        except BaseException:
            pass
        try:
            return self.pending(key) or dispatched
        except BaseException:
            return dispatched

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
        sidecar_exists = self._state.read_json("intents", self._dispatch_name(key)) is not None
        self._state.atomic_json(
            "intents", self._dispatch_name(key) if sidecar_exists else self._filename(key), current
        )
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
        sidecar = self._state.read_json("intents", self._dispatch_name(key))
        if current["phase"] == "dispatched" and sidecar is None:
            # A resume journal is execution evidence. Materialize it before an
            # archive so history cannot accidentally retain the armed primary.
            current = self._persist_resumed_dispatch(current, lock=lock)
            sidecar = self._state.read_json("intents", self._dispatch_name(key))
        if sidecar is not None:
            # Remove the stale primary first. A crash then leaves the complete
            # dispatched sidecar active, never only an armed false record.
            try:
                self._state.remove_file("intents", self._filename(key))
            except StateSecurityError:
                if self._read_main(key) is not None:
                    raise
            self._assert_lock(lock, key)
            self._state.archive("intents", self._dispatch_name(key), "intent-history", target)
        else:
            self._assert_lock(lock, key)
            self._state.archive("intents", self._filename(key), "intent-history", target)
        try:
            self._clear_admission(key, current["intent_id"])
        except StateSecurityError:
            pass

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
        for name in (self._filename(key), self._dispatch_name(key), self._admission_name(key)):
            if self._state.read_json("intents", name) is None:
                continue
            self._assert_lock(lock, key)
            self._state.remove_file("intents", name)
        return audit

    def list_safe(self) -> list[dict[str, Any]]:
        folder = self._state.directory("intents")
        keys: set[str] = set()
        for path in folder.iterdir():
            if path.name.startswith("."):
                continue
            if path.name.endswith(".json"):
                candidate = path.name[:-5]
            elif path.name.endswith(".dispatch"):
                candidate = path.name[:-9]
            else:
                continue
            if _KEY.fullmatch(candidate):
                keys.add(candidate)
            else:
                raise StateSecurityError("intent path")
        items: list[dict[str, Any]] = []
        for key in sorted(keys):
            current = self.pending(key)
            if current is not None:
                items.append(dict(current))
        return items
