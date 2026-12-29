"""Explicit authorized legacy-to-r1 migration with raw quarantine and journal pins."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from .intents import IntentStore
from .locking import CanonicalLockManager, ExclusiveDeviceLock
from .m7 import InstallationIdentity, device_ref_for_key, new_opaque_uuid4
from .m7_legacy import LegacyBootstrapDisposition, LegacyDispositionError
from .m7_trust import TrustContext, consume_subject, validate_authorization, validate_backup_evidence
from .runtime_schema import canonical_v1_bytes, definition_valid, parse_rfc3339, utc_now
from .state import SecureStateRoot, StateSecurityError


OLD_CONTRACT_ID = "adbflow-phase1-v2-hardened"
CONTRACT_ID = "adbflow-phase1-v2-hardened-r1"
PHASES = (
    "PREPARED_ACL_ENFORCED", "QUARANTINE_RAW_WRITTEN", "QUARANTINE_MANIFEST_WRITTEN",
    "MIGRATION_PENDING_WRITTEN", "LOCATOR_WRITTEN", "ACTIVE_SWITCHED",
    "ROLLBACK_REQUIRED", "ROLLED_BACK",
)


class MigrationError(StateSecurityError):
    pass


def _timestamp(now: datetime) -> str:
    return utc_now(now).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _migrated_pending(legacy: dict[str, Any], key: bytes, canonical: str, migration_fact_id: str) -> dict[str, Any]:
    version = legacy["schema_version"]
    if version == "1.0":
        origin, updated_at = "LEGACY_90C_RUNTIME_V1_MIGRATED", legacy["created_at"]
        dispatched, transitioned, verified, scope = legacy["phase"] == "dispatched", False, None, "NONE"
        sentinel = "[NOT_RECORDED_IN_FROZEN_90C_V1]"
        display = {"alias": sentinel, "masked_serial": sentinel, "transport": "usb", "model": None, "identity_verified": False}
    elif version == "2.0":
        origin, updated_at = "LEGACY_2_0_MIGRATED", legacy["updated_at"]
        dispatched, transitioned, verified, scope = legacy["write_dispatched"], legacy["observed_transition"], legacy["verified"], legacy["verified_scope"]
        display = dict(legacy["original_device"])
    else:
        raise MigrationError("legacy version")
    pending = {
        "record_type": "pending_write_intent", "schema_version": "2.1", "contract_id": CONTRACT_ID,
        "device_ref": device_ref_for_key(key, canonical), "operation": "wifi.connect.open",
        "intent_id": legacy["intent_id"], "phase": legacy["phase"], "created_at": legacy["created_at"],
        "updated_at": updated_at, "write_dispatched": dispatched, "observed_transition": transitioned,
        "verified": verified, "verified_scope": scope, "original_device": display,
        "provenance": {
            "provenance_version": "1", "record_origin": origin, "origin_contract_id": OLD_CONTRACT_ID,
            "origin_schema_version": version, "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED",
            "device_ref_derivation": "STORED_CANONICAL_PLUS_VALID_K_INSTALL",
            "migration_tool_version": "r1", "migration_fact_id": migration_fact_id,
        },
    }
    if not definition_valid(pending, "pending_intent"):
        raise MigrationError("migrated pending schema")
    return pending


class LegacyAuthorizedMigration:
    def __init__(self, state: SecureStateRoot) -> None:
        self._state = state
        self._locks = CanonicalLockManager(state)
        self._legacy = LegacyBootstrapDisposition(state)
        self._intents = IntentStore(state)

    def _key(self) -> bytes:
        try:
            return InstallationIdentity(self._state).require_verified_key()
        except StateSecurityError as exc:
            raise MigrationError("installation key unavailable") from exc

    def _artifacts(self, *, legacy: dict[str, Any], raw: bytes, canonical: str, key: bytes,
                   context: TrustContext, backup_context: TrustContext, backup_manifest_raw: bytes,
                   consumption: dict[str, Any], consumption_raw: bytes, migration_fact_id: str,
                   journal_id: str, epoch_state: str, epoch_pin: int | None, timestamp: str) -> dict[str, Any]:
        version = legacy["schema_version"]
        raw_sha = hashlib.sha256(raw).hexdigest()
        pending = _migrated_pending(legacy, key, canonical, migration_fact_id)
        pending_raw = canonical_v1_bytes(pending)
        locator = self._intents._make_locator(
            pending, canonical, created_at=timestamp, epoch_state=epoch_state, epoch_pin=epoch_pin
        )
        locator_raw = canonical_v1_bytes(locator)
        origin_type = "frozen_90c_runtime_intent_v1" if version == "1.0" else "pending_write_intent"
        fact_kind = "MIGRATION_90C_RUNTIME_V1_TO_R1" if version == "1.0" else "MIGRATION_2_0_TO_R1"
        raw_ref = f"legacy-quarantine/active/{legacy['intent_id']}.{raw_sha}.original.bin"
        manifest_ref = f"legacy-quarantine/active/{legacy['intent_id']}.{raw_sha}.manifest.json"
        manifest = {
            "record_type": "legacy_2_0_quarantine_manifest", "schema_version": "2.1", "contract_id": CONTRACT_ID,
            "intent_id": legacy["intent_id"], "origin_record_type": origin_type, "origin_contract_id": OLD_CONTRACT_ID,
            "origin_schema_version": version, "storage_class": "active", "raw_member_ref": raw_ref,
            "raw_member_byte_length": len(raw), "raw_member_sha256": raw_sha, "raw_member_media_type": "application/octet-stream",
            "canonical_device_key_internal": canonical, "capture_tool_id": "adbflow.protected.local.legacy_quarantine",
            "capture_tool_version": "r1", "journal_id": journal_id, "migration_fact_id": migration_fact_id,
            "fact_kind": fact_kind, "archive_fact_id": None, "epoch_state": epoch_state, "epoch_pin": epoch_pin,
            "quarantined_at": timestamp, "never_public": True,
        }
        manifest_raw = canonical_v1_bytes(manifest)
        evidence, auth_raw = backup_context.evidence, context.evidence_bytes
        journal = {
            "record_type": "protected_legacy_migration_journal", "schema_version": "2.1", "contract_id": CONTRACT_ID,
            "journal_id": journal_id, "migration_fact_id": migration_fact_id, "tool_id": "adbflow.protected.local.legacy_migration",
            "tool_version": "r1", "requested_action": "PREPARE_MIGRATE", "actor_kind": context.evidence["actor_kind"],
            "actor_binding_digest": context.evidence["actor_binding_digest"], "state_root_binding_digest": context.evidence["state_root_binding_digest"],
            "authorization_evidence_sha256": hashlib.sha256(auth_raw).hexdigest(), "authorization_evidence_byte_length": len(auth_raw),
            "authorization_source": context.evidence["authorization_source"], "qa_harness_ref": context.evidence["qa_harness_ref"],
            "trust_anchor_registry_id": context.expected_registry_id, "trust_anchor_registry_sha256": context.expected_registry_sha256,
            "actor_trust_anchor_id": context.evidence["actor_trust_anchor_id"],
            "idempotency_key": hashlib.sha256(b"adbflow.legacy_migration.v1\x00" + canonical.encode("ascii") + b"\x00" + legacy["intent_id"].encode("ascii")).hexdigest(),
            "phase": "PREPARED_ACL_ENFORCED", "epoch_state": epoch_state, "epoch_pin": epoch_pin,
            "source_intent_id": legacy["intent_id"], "source_record_type": origin_type, "source_contract_id": OLD_CONTRACT_ID,
            "source_schema_version": version, "source_original_byte_length": len(raw), "source_original_bytes_sha256": raw_sha,
            "source_member_ref": raw_ref, "manifest_ref": manifest_ref, "manifest_byte_length": len(manifest_raw), "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
            "manifest_digest_input": "EXACT_MANIFEST_JSON_V1_BYTES_SHA256", "prepared_pending_byte_length": len(pending_raw),
            "prepared_pending_sha256": hashlib.sha256(pending_raw).hexdigest(), "prepared_pending_digest_input": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256",
            "prepared_locator_ref": f"intents/.locators/{legacy['intent_id']}.json", "prepared_locator_byte_length": len(locator_raw),
            "prepared_locator_sha256": hashlib.sha256(locator_raw).hexdigest(), "prepared_locator_digest_input": "EXACT_LOCATOR_JSON_V1_BYTES_SHA256",
            "created_at": timestamp, "updated_at": timestamp, "never_public": True,
            "backup_evidence_id": evidence["evidence_id"], "backup_evidence_sha256": hashlib.sha256(backup_context.evidence_bytes).hexdigest(),
            "backup_evidence_byte_length": len(backup_context.evidence_bytes), "backup_verified_status": evidence["verification_result"],
            "backup_verified_at": evidence["verified_at"], "backup_not_after": evidence["not_after"],
            "backup_consumption_event_id": consumption["consumption_event_id"], "backup_consumed_at": consumption["consumed_at"],
            "backup_consumption_sha256": hashlib.sha256(consumption_raw).hexdigest(), "backup_consumption_byte_length": len(consumption_raw),
        }
        for record, schema_name in ((manifest, "legacy_2_0_quarantine_envelope"), (pending, "pending_intent"), (locator, "protected_internal_intent_locator"), (journal, "legacy_migration_journal")):
            if not definition_valid(record, schema_name):
                raise MigrationError("migration artifact schema")
        return {
            "pending": pending, "pending_raw": pending_raw, "locator": locator, "locator_raw": locator_raw,
            "manifest": manifest, "manifest_raw": manifest_raw, "journal": journal, "raw": raw,
            "raw_name": f"{legacy['intent_id']}.{raw_sha}.original.bin", "manifest_name": f"{legacy['intent_id']}.{raw_sha}.manifest.json",
            "locator_name": f"{legacy['intent_id']}.json", "backup_manifest_raw": backup_manifest_raw,
        }

    def _create_or_match(self, directory: str, name: str, raw: bytes) -> None:
        existing = self._state.read_bytes(directory, name, max_bytes=max(262144, len(raw) + 1))
        if existing is not None:
            if existing != raw:
                raise MigrationError("duplicate artifact mismatch")
            return
        self._state.atomic_bytes_new(directory, name, raw)

    def _phase(self, journal: dict[str, Any], phase: str, now: datetime) -> dict[str, Any]:
        updated = dict(journal); updated["phase"] = phase; updated["updated_at"] = _timestamp(now)
        if not definition_valid(updated, "legacy_migration_journal"):
            raise MigrationError("migration journal schema")
        self._state.atomic_json_v1("intents/.journals", f"{updated['source_intent_id']}.json", updated)
        return updated

    def _execute(self, artifacts: dict[str, Any], journal: dict[str, Any], *, canonical: str, now: datetime, lock: ExclusiveDeviceLock) -> dict[str, Any]:
        phase = journal["phase"]; index = PHASES.index(phase) if phase in PHASES else -1
        if index < 0 or not definition_valid(journal, "legacy_migration_journal"):
            raise MigrationError("migration journal")
        if index == 0:
            self._state.atomic_json_v1("intents/.journals", f"{journal['source_intent_id']}.json", journal)
        lock.assert_owned(canonical)
        if index < 1:
            self._create_or_match("legacy-quarantine/active", artifacts["raw_name"], artifacts["raw"])
            journal = self._phase(journal, PHASES[1], now); index = 1
        if index < 2:
            self._create_or_match("legacy-quarantine/active", artifacts["manifest_name"], artifacts["manifest_raw"])
            journal = self._phase(journal, PHASES[2], now); index = 2
        if index < 3:
            lock.assert_owned(canonical)
            self._state.atomic_bytes("intents", f"{canonical}.json", artifacts["pending_raw"])
            journal = self._phase(journal, PHASES[3], now); index = 3
        if index < 4:
            self._create_or_match("intents/.locators", artifacts["locator_name"], artifacts["locator_raw"])
            journal = self._phase(journal, PHASES[4], now); index = 4
        if index < 5:
            journal = self._phase(journal, PHASES[5], now)
        return journal

    def migrate(self, *, intent_id: str, confirm: bool, context: TrustContext, backup_context: TrustContext, backup_manifest_raw: bytes, now: datetime) -> dict[str, Any]:
        if confirm is not True or context.expected_operation_scope != "LEGACY_2_0_MIGRATION":
            raise MigrationError("explicit migration authorization")
        validate_authorization(context, now)
        key = self._key()
        try:
            canonical, legacy, raw, canonical_path = self._legacy._scan_active(intent_id)
        except LegacyDispositionError as exc:
            raise MigrationError("legacy source or existing migration journal") from exc
        with self._locks.acquire_key(canonical, 0) as lock:
            if self._state.read_bytes("intents/.journals", f"{intent_id}.json") is not None:
                raise MigrationError("explicit journal recovery required")
            canonical2, legacy2, raw2, path2 = self._legacy._scan_active(intent_id)
            if (canonical2, raw2, path2) != (canonical, raw, canonical_path):
                raise MigrationError("legacy source race")
            epoch_state, epoch_pin = self._legacy._epoch(canonical)
            journal_id = new_opaque_uuid4(); migration_fact_id = new_opaque_uuid4({journal_id})
            auth_raw = context.evidence_bytes
            validate_backup_evidence(backup_context, backup_manifest_raw=backup_manifest_raw, legacy=legacy2, legacy_raw=raw2, now=now, expected_authorization_evidence_sha256=hashlib.sha256(auth_raw).hexdigest())
            consumption, consumption_raw, _fresh = consume_subject(self._state, context, subject_kind="MIGRATION_BACKUP_EVIDENCE", subject_id=backup_context.evidence["evidence_id"], subject_raw=backup_context.evidence_bytes, journal_id=journal_id, operation_kind="LEGACY_2_0_MIGRATION", now=now)
            artifacts = self._artifacts(legacy=legacy2, raw=raw2, canonical=canonical, key=key, context=context, backup_context=backup_context, backup_manifest_raw=backup_manifest_raw, consumption=consumption, consumption_raw=consumption_raw, migration_fact_id=migration_fact_id, journal_id=journal_id, epoch_state=epoch_state, epoch_pin=epoch_pin, timestamp=_timestamp(now))
            self._execute(artifacts, artifacts["journal"], canonical=canonical, now=now, lock=lock)
            return artifacts["pending"]

    def resume(self, *, intent_id: str, confirm: bool, context: TrustContext, now: datetime) -> dict[str, Any]:
        if confirm is not True:
            raise MigrationError("explicit confirmation")
        validate_authorization(context, now)
        raw = self._state.read_bytes("intents/.journals", f"{intent_id}.json", max_bytes=262144)
        if raw is None:
            raise MigrationError("journal missing")
        try:
            journal = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise MigrationError("journal json") from exc
        if type(journal) is not dict or raw != canonical_v1_bytes(journal) or not definition_valid(journal, "legacy_migration_journal"):
            raise MigrationError("journal schema")
        if (journal["source_intent_id"] != intent_id or journal["actor_kind"] != context.expected_actor_kind or journal["actor_binding_digest"] != context.expected_actor_binding or journal["state_root_binding_digest"] != context.expected_root_binding or journal["qa_harness_ref"] != context.expected_qa_harness_ref or journal["authorization_evidence_sha256"] != hashlib.sha256(context.evidence_bytes).hexdigest() or journal["authorization_evidence_byte_length"] != len(context.evidence_bytes)):
            raise MigrationError("journal actor binding")
        if journal["phase"] == "ACTIVE_SWITCHED":
            raw_name = journal["source_member_ref"].split("/")[-1]
            original_raw = self._state.read_bytes("legacy-quarantine/active", raw_name, max_bytes=262144)
            if original_raw is None or hashlib.sha256(original_raw).hexdigest() != journal["source_original_bytes_sha256"]:
                raise MigrationError("quarantine pin")
            legacy = json.loads(original_raw.decode("ascii")); canonical = legacy["canonical_device_key"]
            pending_raw = self._state.read_bytes("intents", f"{canonical}.json", max_bytes=262144)
            locator_raw = self._state.read_bytes("intents/.locators", f"{intent_id}.json", max_bytes=262144)
            if pending_raw is None or locator_raw is None or hashlib.sha256(pending_raw).hexdigest() != journal["prepared_pending_sha256"] or hashlib.sha256(locator_raw).hexdigest() != journal["prepared_locator_sha256"]:
                raise MigrationError("active switch pins")
            return json.loads(pending_raw.decode("utf-8"))
        raise MigrationError("explicit recovery requires pinned evidence and pre-switch inputs")
