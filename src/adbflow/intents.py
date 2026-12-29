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
from .m7 import InstallationIdentity, new_opaque_uuid4
from .runtime_contract import _pending
from .runtime_schema import canonical_v1_bytes, definition_valid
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
    def _intent_filename(intent_id: str) -> str:
        if type(intent_id) is not str or _UUID4.fullmatch(intent_id) is None:
            raise StateSecurityError("intent id")
        return f"{intent_id}.json"

    def _read_v1(self, directory: str, name: str, max_bytes: int = 131072) -> dict[str, Any] | None:
        raw = self._state.read_bytes(directory, name, max_bytes=max_bytes)
        if raw is None:
            return None
        try:
            record = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise StateSecurityError("json v1") from exc
        if type(record) is not dict or raw != canonical_v1_bytes(record):
            raise StateSecurityError("json v1 canonical")
        return record

    def _read_locator(self, intent_id: str) -> dict[str, Any] | None:
        locator = self._read_v1("intents/.locators", self._intent_filename(intent_id))
        if locator is None:
            return None
        if (
            locator.get("intent_id") != intent_id
            or not definition_valid(locator, "protected_internal_intent_locator")
            or locator.get("contract_id") != CONTRACT["contract_id"]
        ):
            raise StateSecurityError("locator schema")
        return locator

    def _key_for_intent(self, intent_id: str) -> str:
        locator = self._read_locator(intent_id)
        if locator is None:
            raise StateSecurityError("locator missing")
        return locator["canonical_device_key_internal"]

    def _key_for_record(
        self, record: dict[str, Any], lock: ExclusiveDeviceLock | None = None
    ) -> str:
        intent_id = record.get("intent_id")
        if type(intent_id) is not str or _UUID4.fullmatch(intent_id) is None:
            raise StateSecurityError("intent id")
        locator = self._read_locator(intent_id)
        if locator is None:
            if lock is not None:
                lock.assert_owned()
                return lock.device_key
            raise StateSecurityError("locator missing")
        key = locator["canonical_device_key_internal"]
        if lock is not None:
            lock.assert_owned(key)
        return key

    @staticmethod
    def _locator_origin(record: dict[str, Any]) -> str:
        origin = record.get("provenance", {}).get("record_origin")
        if origin == "NATIVE_R1":
            return "NATIVE_R1_ARM"
        if origin == "LEGACY_2_0_MIGRATED":
            return "LEGACY_2_0_MIGRATION"
        if origin == "LEGACY_90C_RUNTIME_V1_MIGRATED":
            return "LEGACY_90C_RUNTIME_V1_MIGRATION"
        raise StateSecurityError("pending origin")

    def _make_locator(
        self,
        record: dict[str, Any],
        canonical: str,
        *,
        created_at: str,
        epoch_state: str,
        epoch_pin: int | None,
    ) -> dict[str, Any]:
        raw = canonical_v1_bytes(record)
        locator = {
            "record_type": "internal_intent_locator",
            "schema_version": "2.1",
            "contract_id": CONTRACT["contract_id"],
            "intent_id": record["intent_id"],
            "device_ref": record["device_ref"],
            "canonical_device_key_internal": canonical,
            "pending_record_sha256": hashlib.sha256(raw).hexdigest(),
            "pending_record_byte_length": len(raw),
            "pending_digest_input": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256",
            "origin": self._locator_origin(record),
            "provenance": dict(record["provenance"]),
            "epoch_state": epoch_state,
            "epoch_pin": epoch_pin,
            "never_public": True,
            "allowed_uses": ["KEYED_REF_LOCAL_LOOKUP", "PURE_LOCAL_DISPOSITION", "CANONICAL_LOCK_EPOCH_CHECK"],
            "forbidden_effects": ["TRANSPORT", "AUTH_REVIVAL", "TARGET_BINDING", "POPEN", "WRITE"],
            "raw_serial_or_key_present": False,
            "path_class": "ACL_PROTECTED_NO_FOLLOW_INTERNAL_INTENT_LOCATOR",
            "created_at": created_at,
            "updated_at": record["updated_at"],
        }
        if not definition_valid(locator, "protected_internal_intent_locator"):
            raise StateSecurityError("locator construction")
        return locator

    def _commit_pending(
        self,
        device_key: str,
        record: dict[str, Any],
        *,
        epoch_state: str | None = None,
        epoch_pin: int | None = None,
    ) -> None:
        if not self._validate(record) or _KEY.fullmatch(device_key) is None:
            raise StateSecurityError("pending construction")
        existing = self._read_locator(record["intent_id"])
        if existing is None:
            if epoch_state not in ("PINNED", "UNINITIALIZED_VERIFIED"):
                raise StateSecurityError("locator epoch")
            created_at = record["created_at"]
            state = epoch_state
            pin = epoch_pin
        else:
            if existing["canonical_device_key_internal"] != device_key or existing["device_ref"] != record["device_ref"]:
                raise StateSecurityError("locator binding")
            created_at = existing["created_at"]
            state = existing["epoch_state"] if epoch_state is None else epoch_state
            pin = existing["epoch_pin"] if epoch_state is None else epoch_pin
        locator = self._make_locator(
            record, device_key, created_at=created_at, epoch_state=state, epoch_pin=pin
        )
        self._state.atomic_bytes("intents", self._filename(device_key), canonical_v1_bytes(record))
        self._state.atomic_json_v1("intents/.locators", self._intent_filename(record["intent_id"]), locator)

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
        return definition_valid(device, "keyed_device_object") and (
            device.get("model") is None
            or (isinstance(device.get("model"), str) and _AUTH_MODEL.fullmatch(device["model"]) is not None)
        )

    @classmethod
    def _validate(cls, record: dict[str, Any]) -> bool:
        return type(record) is dict and _pending(record)

    @classmethod
    def _validate_admission(cls, record: object, key: str) -> dict[str, Any]:
        if not isinstance(record, dict) or set(record) != _ADMISSION_FIELDS:
            raise StateSecurityError("admission schema")
        if (
            record.get("record_type") != "popen_admission"
            or record.get("schema_version") != "2.1"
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
        record = self._read_v1("intents", self._filename(key))
        if record is None:
            return None
        if not self._validate(record):
            raise StateSecurityError("intent schema")
        locator = self._read_locator(record["intent_id"])
        if locator is None:
            raise StateSecurityError("intent locator missing")
        raw = canonical_v1_bytes(record)
        if (
            locator["canonical_device_key_internal"] != key
            or locator["device_ref"] != record["device_ref"]
            or locator["pending_record_sha256"] != hashlib.sha256(raw).hexdigest()
            or locator["pending_record_byte_length"] != len(raw)
            or locator["provenance"] != record["provenance"]
        ):
            raise StateSecurityError("intent locator binding")
        return record

    def _read_dispatch_sidecar(self, key: str) -> dict[str, Any] | None:
        record = self._read_v1("intents", self._dispatch_name(key))
        if record is None:
            return None
        if not self._validate(record) or record["phase"] != "dispatched" or self._key_for_intent(record["intent_id"]) != key:
            raise StateSecurityError("dispatch sidecar schema")
        return record

    def _read_admission(self, key: str) -> dict[str, Any] | None:
        record = self._state.read_json("intents", self._admission_name(key))
        if record is None:
            return None
        return self._validate_admission(record, key)

    def public_dispatched_confirmed(self, record: dict[str, Any]) -> bool:
        """Report only the pending/sidecar write result, excluding resume journal projection."""
        try:
            key = self._key_for_record(record)
        except StateSecurityError:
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
        try:
            key = self._key_for_record(record)
        except StateSecurityError:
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
        if not self._validate(current):
            raise StateSecurityError("resumed dispatch schema")
        key = self._key_for_record(current, lock)
        self._assert_lock(lock, key)
        main = self._read_main(key)
        sidecar = self._read_dispatch_sidecar(key)
        if current["phase"] != "dispatched" or main is None or main["phase"] != "armed" or sidecar is not None:
            return current
        self._assert_lock(lock, key)
        self._state.atomic_json_v1("intents", self._dispatch_name(key), current)
        try:
            self._assert_lock(lock, key)
            self._commit_pending(key, current)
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
        epoch_state: str = "PINNED",
        epoch_pin: int | None = 0,
    ) -> dict[str, Any]:
        self._assert_lock(lock, device_key)
        if self.pending(device_key) is not None:
            raise PendingIntentPresent()
        self._clear_admission(device_key)
        timestamp = now.isoformat()
        original = self._device(original_device)
        if not definition_valid(original, "keyed_device_object"):
            raise StateSecurityError("original device evidence")
        if original["model"] is not None:
            if trusted_model_origin:
                original["model"] = self._authenticated_model(device_key, original["model"])
            elif _AUTH_MODEL.fullmatch(original["model"]) is None:
                raise StateSecurityError("original model provenance missing")
        record = {
            "record_type": "pending_write_intent",
            "schema_version": "2.1",
            "contract_id": CONTRACT["contract_id"],
            "device_ref": original["device_ref"],
            "operation": "wifi.connect.open",
            "intent_id": new_opaque_uuid4(),
            "phase": "armed",
            "created_at": timestamp,
            "updated_at": timestamp,
            "write_dispatched": False,
            "observed_transition": False,
            "verified": None,
            "verified_scope": "NONE",
            "original_device": original,
            "provenance": {
                "provenance_version": "1",
                "record_origin": "NATIVE_R1",
                "origin_contract_id": CONTRACT["contract_id"],
                "origin_schema_version": "2.1",
                "display_trust": "TRUSTED_KEYED_METADATA_V1",
                "device_ref_derivation": "CURRENT_CANONICAL_PLUS_VALID_K_INSTALL",
                "migration_tool_version": "r1",
                "migration_fact_id": None,
            },
        }
        if not self._validate(record):
            raise StateSecurityError("intent construction")
        self._assert_lock(lock, device_key)
        if epoch_state == "PINNED":
            if epoch_pin == 0:
                anchor = self._state.read_json("auth", f"{device_key}.anchor.json")
                ledger = self._state.read_json("locks", f"{device_key}.authority.json")
                if isinstance(anchor, dict) and anchor == ledger and type(anchor.get("revocation_high_water")) is int:
                    epoch_pin = anchor["revocation_high_water"]
            if type(epoch_pin) is not int or epoch_pin < 0:
                raise StateSecurityError("pending epoch")
        elif epoch_state == "UNINITIALIZED_VERIFIED":
            if epoch_pin is not None:
                raise StateSecurityError("pending epoch")
        else:
            raise StateSecurityError("pending epoch")
        self._commit_pending(device_key, record, epoch_state=epoch_state, epoch_pin=epoch_pin)
        return record

    def sync_locator_epoch(self, device_key: str, epoch_pin: int, *, lock: ExclusiveDeviceLock) -> None:
        lock.assert_owned(device_key)
        current = self._read_main(device_key)
        if current is None:
            return
        self._commit_pending(device_key, current, epoch_state="PINNED", epoch_pin=epoch_pin)

    def _authenticated_model(self, device_key: str, model: str) -> str:
        key = InstallationIdentity(self._state).require_verified_key()
        digest = hmac.new(
            key,
            b"adbflow.pending.model.v1\0" + device_key.encode("ascii") + b"\0" + model.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()[:32]
        return f"m-{digest}"

    def device_matches_authority(self, record: dict[str, Any], authority: dict[str, Any] | None) -> bool:
        device = record.get("original_device")
        if not isinstance(device, dict):
            return False
        try:
            key = self._key_for_record(record)
        except StateSecurityError:
            key = None
        if authority is None:
            # Archived public records are canonical-free. Locate the internal
            # authority by its keyed ref rather than requiring a canonical field.
            for path in self._state.directory("auth").iterdir():
                if _KEY.fullmatch(path.stem) is None or not path.name.endswith(".json"):
                    continue
                candidate = self._state.read_json("auth", path.name)
                if isinstance(candidate, dict) and candidate.get("device_ref") == record.get("device_ref"):
                    authority = candidate
                    key = path.stem
                    break
        if not isinstance(key, str):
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
            device.get("device_ref") == authority.get("device_ref")
            and device.get("alias") == authority.get("alias")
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
            try:
                key = self._key_for_record(pending)
            except StateSecurityError:
                key = None
            authority = authority_lookup(key) if isinstance(key, str) else None
            if not self.device_matches_authority(pending, authority):
                raise StateSecurityError("history model provenance")

    def admit_popen(
        self,
        record: dict[str, Any],
        now: datetime,
        *,
        lock: ExclusiveDeviceLock,
    ) -> dict[str, Any]:
        key = self._key_for_record(record, lock)
        self._assert_lock(lock, key)
        current = self.pending(key)
        if (
            current is None or current["intent_id"] != record.get("intent_id")
            or current["phase"] != "armed"
        ):
            raise StateSecurityError("admission intent changed")
        admission = {
            "record_type": "popen_admission",
            "schema_version": "2.1",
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
        key = self._key_for_record(record, lock)
        self._assert_lock(lock, key)
        self._clear_admission(key, record.get("intent_id"))

    def resume_admission_confirmed(self, record: dict[str, Any]) -> bool:
        """Check the pre-resume admission record without promoting it to dispatch."""
        try:
            key = self._key_for_record(record)
        except StateSecurityError:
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
        key = self._key_for_record(record, lock)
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
        key = self._key_for_record(record, lock)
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
        self._commit_pending(key, current)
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
        key = self._key_for_record(record, lock)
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
        self._state.atomic_json_v1("intents", self._dispatch_name(key), dispatched)
        # Prefer a consistent primary once possible, but retain the sidecar if
        # the primary filesystem operation is still faulted.
        try:
            self._assert_lock(lock, key)
            self._commit_pending(key, dispatched)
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
        key = self._key_for_record(record, lock)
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
        if sidecar_exists:
            self._state.atomic_json_v1("intents", self._dispatch_name(key), current)
        else:
            self._commit_pending(key, current)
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
        key = self._key_for_record(record, lock)
        self._assert_lock(lock, key)
        current = self.pending(key)
        if current is None:
            return
        if current["intent_id"] != record.get("intent_id"):
            raise StateSecurityError("intent changed")
        target = f"{current['intent_id']}.{resolution}.json"
        sidecar = self._read_dispatch_sidecar(key)
        if current["phase"] == "dispatched" and sidecar is None:
            # A resume journal is execution evidence. Materialize it before an
            # archive so history cannot accidentally retain the armed primary.
            current = self._persist_resumed_dispatch(current, lock=lock)
            sidecar = self._read_dispatch_sidecar(key)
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
        self._retire_locator(current, target, "pending_write_intent", current["updated_at"], lock=lock)
        try:
            self._clear_admission(key, current["intent_id"])
        except StateSecurityError:
            pass

    def _retire_locator(
        self,
        current: dict[str, Any],
        history_target: str,
        history_record_type: str,
        cleared_at: str,
        *,
        lock: ExclusiveDeviceLock,
    ) -> None:
        key = self._key_for_intent(current["intent_id"])
        lock.assert_owned(key)
        history_raw = self._state.read_bytes("intent-history", history_target, max_bytes=131072)
        pending_raw = canonical_v1_bytes(current)
        if history_raw is None or not history_raw:
            raise StateSecurityError("history missing")
        tombstone = {
            "record_type": "internal_intent_locator_tombstone",
            "schema_version": "2.1",
            "contract_id": CONTRACT["contract_id"],
            "intent_id": current["intent_id"],
            "device_ref": current["device_ref"],
            "archive_fact_id": None,
            "locator_variant": "R1_KEYED_LOCATOR",
            "history_record_type": history_record_type,
            "history_record_sha256": hashlib.sha256(history_raw).hexdigest(),
            "history_record_byte_length": len(history_raw),
            "history_digest_input": "EXACT_COMMITTED_HISTORY_RECORD_JSON_V1_BYTES_SHA256",
            "last_pending_record_sha256": hashlib.sha256(pending_raw).hexdigest(),
            "last_pending_record_byte_length": len(pending_raw),
            "last_pending_digest_input": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256",
            "journal_id": new_opaque_uuid4(),
            "cleared_at": cleared_at,
            "never_public": True,
        }
        if not definition_valid(tombstone, "internal_intent_locator_tombstone"):
            raise StateSecurityError("tombstone construction")
        tombstone_name = f"{current['intent_id']}.tombstone.json"
        self._state.atomic_json_v1("intents/.locators", tombstone_name, tombstone)
        active_name = self._intent_filename(current["intent_id"])
        if self._state.read_bytes("intents/.locators", active_name) is not None:
            lock.assert_owned(key)
            self._state.remove_file("intents/.locators", active_name)

    def dispose(
        self,
        record: dict[str, Any],
        now: datetime,
        *,
        lock: ExclusiveDeviceLock,
    ) -> dict[str, Any]:
        key = self._key_for_record(record, lock)
        self._assert_lock(lock, key)
        current = self.pending(key)
        if current is None or current["intent_id"] != record.get("intent_id") or not self._validate(current):
            raise StateSecurityError("pending changed")
        canonical = canonical_v1_bytes(current)
        source_origin = "NATIVE_R1" if current["provenance"]["record_origin"] == "NATIVE_R1" else "LEGACY_2_0_MIGRATED"
        audit = {
            "record_type": "local_disposition_audit",
            "schema_version": "2.1",
            "contract_id": CONTRACT["contract_id"],
            "intent_id": current["intent_id"],
            "device_ref": current["device_ref"],
            "resolution": "LOCAL_DISPOSITION_RECORDED",
            "recorded_at": now.isoformat(),
            "locally_confirmed": True,
            "confirmation_channel": "REQUIRED_VALUELESS_LOCAL_SWITCH",
            "original_pending": current,
            "original_pending_sha256": hashlib.sha256(canonical).hexdigest(),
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
            "audit_provenance": {
                "provenance_version": "1",
                "history_shape_version": "local_disposition_audit.r1",
                "digest_field": "original_pending_sha256",
                "digest_algorithm": "SHA-256",
                "digest_basis": "CANONICAL_UTF8_JSON_OF_IMMUTABLE_REDACTED_ORIGINAL_PENDING_SNAPSHOT",
                "digest_encoding": "json.dumps(original_pending,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')",
                "original_pending_provenance_copied": True,
                "source_pending_record_origin": source_origin,
            },
        }
        if not definition_valid(audit, "local_disposition_audit"):
            raise StateSecurityError("audit construction")
        target = f"{current['intent_id']}.local-disposition-recorded.json"
        self._assert_lock(lock, key)
        self._state.atomic_json_v1("intent-history", target, audit)
        self._retire_locator(current, target, "local_disposition_audit", now.isoformat(), lock=lock)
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
