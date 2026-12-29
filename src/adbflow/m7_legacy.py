"""Protected key-free legacy bootstrap disposition with an exact raw-first journal."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from .locking import CanonicalLockManager, ExclusiveDeviceLock
from .m7 import new_opaque_uuid4
from .m7_trust import TrustContext, TrustError, validate_authorization
from .runtime_schema import (
    canonical_v1_bytes,
    definition_valid,
    parse_rfc3339,
    utc_now,
)
from .state import SecureStateRoot, StateSecurityError, _is_linklike


OLD_CONTRACT_ID = "adbflow-phase1-v2-hardened"
CONTRACT_ID = "adbflow-phase1-v2-hardened-r1"
PHASES = (
    "BOOTSTRAP_PREPARED_ACL_ENFORCED",
    "BOOTSTRAP_RAW_WRITTEN",
    "BOOTSTRAP_MANIFEST_WRITTEN",
    "BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN",
    "BOOTSTRAP_TOMBSTONE_WRITTEN",
    "BOOTSTRAP_ACTIVE_CLEARED",
)
UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
KEY64 = re.compile(r"^[0-9a-f]{64}$")


class LegacyDispositionError(StateSecurityError):
    pass


def _timestamp(now: datetime) -> str:
    return utc_now(now).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _old_bytes(record: dict[str, Any]) -> bytes:
    return json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"


def _read_canonical_v1(state: SecureStateRoot, directory: str, name: str) -> bytes:
    raw = state.read_bytes(directory, name, max_bytes=262144)
    if raw is None:
        raise LegacyDispositionError("artifact missing")
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LegacyDispositionError("artifact json") from exc
    if type(parsed) is not dict or raw != canonical_v1_bytes(parsed):
        raise LegacyDispositionError("artifact canonical")
    return raw


class LegacyBootstrapDisposition:
    """Separate protected entry; ordinary CLI/catalog operations never call this."""

    def __init__(self, state: SecureStateRoot) -> None:
        self._state = state
        self._locks = CanonicalLockManager(state)

    def _authorize(self, context: TrustContext, now: datetime) -> None:
        if context.expected_operation_scope != "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION":
            raise LegacyDispositionError("authorization scope")
        validate_authorization(context, now)
        if context.expected_actor_kind == "AUTHORIZED_QA_HARNESS_OPERATOR":
            try:
                root = self._state.root.resolve(strict=True)
                temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
                root.relative_to(temp_root)
            except (OSError, ValueError) as exc:
                raise LegacyDispositionError("QA bootstrap requires task-bound temporary root") from exc

    def _key_absent(self) -> None:
        if self._state.read_bytes("auth", "authority-map.key", max_bytes=32) is not None:
            raise LegacyDispositionError("valid or partial installation key present")
        if self._state.read_bytes("auth", "authority-map.commitment.json", max_bytes=16384) is not None:
            raise LegacyDispositionError("installation commitment present")

    def _scan_active(self, requested_id: str) -> tuple[str, dict[str, Any], bytes, str]:
        folder = self._state.directory("intents")
        matches: list[tuple[str, dict[str, Any], bytes]] = []
        for entry in os.scandir(folder):
            path = Path(entry.path)
            if entry.name.startswith("."):
                continue
            if not entry.name.endswith(".json") or _is_linklike(path) or not path.is_file():
                raise LegacyDispositionError("ambiguous legacy registry entry")
            stem = entry.name[:-5]
            if KEY64.fullmatch(stem) is None:
                raise LegacyDispositionError("noncanonical legacy path")
            raw = self._state.read_bytes("intents", entry.name, max_bytes=262144)
            if raw is None:
                raise LegacyDispositionError("legacy read race")
            try:
                record = json.loads(raw.decode("ascii"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise LegacyDispositionError("invalid legacy active record") from exc
            if type(record) is not dict or record.get("canonical_device_key") != stem:
                raise LegacyDispositionError("legacy filename/canonical mismatch")
            if set(record) == {"schema_version", "canonical_device_key", "operation", "intent_id", "phase", "created_at"}:
                if (
                    record.get("schema_version") != "1.0"
                    or record.get("operation") != "wifi.connect.open"
                    or not isinstance(record.get("intent_id"), str)
                    or UUID4.fullmatch(record["intent_id"]) is None
                    or record.get("phase") not in ("armed", "dispatched")
                    or raw != _old_bytes(record)
                ):
                    raise LegacyDispositionError("frozen 90c legacy schema")
                try:
                    parse_rfc3339(record["created_at"])
                except Exception as exc:
                    raise LegacyDispositionError("legacy timestamp") from exc
            elif not definition_valid(record, "legacy_2_0_pending_intent") or raw != _old_bytes(record):
                raise LegacyDispositionError("legacy v2 schema")
            if record["intent_id"] == requested_id:
                matches.append((stem, record, raw))
        if len(matches) != 1:
            raise LegacyDispositionError("legacy intent absent or nonunique")
        canonical, record, raw = matches[0]
        return canonical, record, raw, f"intents/{canonical}.json"

    def _epoch(self, canonical: str) -> tuple[str, int | None]:
        record_raw = self._state.read_bytes("auth", f"{canonical}.json", max_bytes=262144)
        anchor_raw = self._state.read_bytes("auth", f"{canonical}.anchor.json", max_bytes=131072)
        ledger_raw = self._state.read_bytes("locks", f"{canonical}.authority.json", max_bytes=131072)
        if record_raw is None and anchor_raw is None and ledger_raw is None:
            return "UNINITIALIZED_VERIFIED", None
        if record_raw is None or anchor_raw is None or ledger_raw is None:
            raise LegacyDispositionError("epoch incomplete")
        try:
            record = json.loads(record_raw.decode("utf-8"))
            anchor = json.loads(anchor_raw.decode("utf-8"))
            ledger = json.loads(ledger_raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LegacyDispositionError("epoch json") from exc
        epoch = record.get("revocation_epoch") if isinstance(record, dict) else None
        if (
            type(epoch) is not int or epoch < 0 or not isinstance(anchor, dict) or not isinstance(ledger, dict)
            or anchor.get("revocation_high_water") != epoch
            or ledger.get("revocation_high_water") != epoch
            or anchor.get("canonical_device_key") != canonical
            or ledger.get("canonical_device_key") != canonical
        ):
            raise LegacyDispositionError("epoch mismatch")
        return "PINNED", epoch

    def _artifacts(
        self,
        *,
        legacy: dict[str, Any],
        raw: bytes,
        canonical: str,
        canonical_path: str,
        context: TrustContext,
        timestamp: str,
        archive_fact_id: str,
        journal_id: str,
        epoch_state: str,
        epoch_pin: int | None,
    ) -> dict[str, Any]:
        raw_sha = hashlib.sha256(raw).hexdigest()
        version = legacy["schema_version"]
        origin_type = "frozen_90c_runtime_intent_v1" if version == "1.0" else "pending_write_intent"
        raw_ref = f"legacy-quarantine/audit/{legacy['intent_id']}.{raw_sha}.original.bin"
        manifest_ref = f"legacy-quarantine/audit/{legacy['intent_id']}.{raw_sha}.manifest.json"
        manifest = {
            "record_type": "legacy_2_0_quarantine_manifest", "schema_version": "2.1", "contract_id": CONTRACT_ID,
            "intent_id": legacy["intent_id"], "origin_record_type": origin_type,
            "origin_contract_id": OLD_CONTRACT_ID, "origin_schema_version": version,
            "storage_class": "audit", "raw_member_ref": raw_ref, "raw_member_byte_length": len(raw),
            "raw_member_sha256": raw_sha, "raw_member_media_type": "application/octet-stream",
            "canonical_device_key_internal": canonical, "capture_tool_id": "adbflow.protected.local.legacy_quarantine",
            "capture_tool_version": "r1", "journal_id": journal_id, "migration_fact_id": None,
            "fact_kind": "LEGACY_KEY_INDEPENDENT_DISPOSITION", "archive_fact_id": archive_fact_id,
            "epoch_state": epoch_state, "epoch_pin": epoch_pin, "quarantined_at": timestamp, "never_public": True,
        }
        manifest_raw = canonical_v1_bytes(manifest)
        locator = {
            "record_type": "internal_legacy_intent_locator", "schema_version": "2.1", "contract_id": CONTRACT_ID,
            "intent_id": legacy["intent_id"], "canonical_device_key_internal": canonical,
            "legacy_source": {
                "record_type": origin_type, "contract_id": OLD_CONTRACT_ID, "schema_version": version,
                "raw_member_sha256": raw_sha, "raw_member_byte_length": len(raw),
                "raw_member_ref": raw_ref, "manifest_ref": manifest_ref,
            },
            "epoch_state": epoch_state, "epoch_pin": epoch_pin,
            "allowed_scope": "KEY_INDEPENDENT_PURE_LOCAL_LEGACY_DISPOSE_ONLY",
            "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED", "never_public": True,
            "raw_serial_or_key_present": False, "path_class": "ACL_PROTECTED_NO_FOLLOW_INTERNAL_INTENT_LOCATOR",
            "created_at": timestamp, "updated_at": timestamp,
        }
        locator_raw = canonical_v1_bytes(locator)
        if version == "1.0":
            legacy_facts = {
                "phase": legacy["phase"], "created_at": legacy["created_at"],
                "dispatch_phase_observation": "PHASE_DISPATCHED_BY_FROZEN_90C_V1_STATE" if legacy["phase"] == "dispatched" else "PHASE_ARMED_NOT_DISPATCHED",
                "verified_status": "NOT_RECORDED_IN_FROZEN_90C_V1",
                "original_device_display_status": "ABSENT_IN_FROZEN_90C_V1_RUNTIME",
            }
            dispatched, transitioned, verified = legacy["phase"] == "dispatched", False, None
        else:
            legacy_facts = {
                "phase": legacy["phase"], "created_at": legacy["created_at"], "updated_at": legacy["updated_at"],
                "write_dispatched": legacy["write_dispatched"], "observed_transition": legacy["observed_transition"],
                "verified": legacy["verified"], "verified_scope": legacy["verified_scope"],
                "original_device_display_status": "OMITTED_LEGACY_UNTRUSTED_NO_PROMOTION",
            }
            dispatched, transitioned, verified = legacy["write_dispatched"], legacy["observed_transition"], legacy["verified"]
        receipt = {
            "record_type": "legacy_local_disposition_receipt", "schema_version": "2.1", "contract_id": CONTRACT_ID,
            "receipt_version": "legacy-disposition.r1", "intent_id": legacy["intent_id"],
            "device_ref": None, "device_ref_status": "UNAVAILABLE_LEGACY_NOT_MIGRATED_NO_FABRICATION",
            "resolution": "LOCAL_DISPOSITION_RECORDED", "recorded_at": timestamp, "locally_confirmed": True,
            "confirmation_channel": "REQUIRED_VALUELESS_LOCAL_SWITCH",
            "legacy_origin": {"record_type": origin_type, "source_contract_id": OLD_CONTRACT_ID, "source_schema_version": version, "archive_fact_id": archive_fact_id, "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED"},
            "legacy_facts": legacy_facts,
            "local_disposition": {"reason_code": "LOCAL_DISPOSITION_RECORDED", "status": "PASS", "exit_code": 0, "verified": None, "verified_scope": "LOCAL_INTENT_METADATA", "transport_calls": 0, "device_read_calls": 0, "credential_reads": 0, "write_start_calls": 0, "authorization_check_performed": False, "authorization_revived": False, "original_write_dispatched": dispatched, "original_observed_transition": transitioned, "original_verified": verified},
            "receipt_provenance": {"provenance_version": "1", "history_shape_version": "legacy_local_disposition_receipt.r1", "digest_basis": "EXACT_RAW_BYTES_INTERNAL_MANIFEST_ONLY_NO_PUBLIC_RAW_DIGEST", "source_key_required": False, "migration_performed": False, "device_ref_fabricated": False, "internal_original_preserved": True, "archive_fact_id": archive_fact_id},
        }
        receipt_raw = canonical_v1_bytes(receipt)
        tombstone = {
            "record_type": "internal_intent_locator_tombstone", "schema_version": "2.1", "contract_id": CONTRACT_ID,
            "intent_id": legacy["intent_id"], "device_ref": None, "archive_fact_id": archive_fact_id,
            "locator_variant": "LEGACY_KEY_INDEPENDENT_LOCATOR", "history_record_type": "legacy_local_disposition_receipt",
            "history_record_sha256": hashlib.sha256(receipt_raw).hexdigest(), "history_record_byte_length": len(receipt_raw),
            "history_digest_input": "EXACT_COMMITTED_HISTORY_RECORD_JSON_V1_BYTES_SHA256",
            "last_pending_record_sha256": raw_sha, "last_pending_record_byte_length": len(raw),
            "last_pending_digest_input": "EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256", "journal_id": journal_id,
            "cleared_at": timestamp, "never_public": True,
        }
        tombstone_raw = canonical_v1_bytes(tombstone)
        auth_raw = context.evidence_bytes
        locator_ref = f"intents/.locators/{legacy['intent_id']}.json"
        journal = {
            "record_type": "locator_cleanup_journal", "schema_version": "2.1", "contract_id": CONTRACT_ID,
            "operation_kind": "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION", "tool_id": "adbflow.protected.local.locator_cleanup_journal", "tool_version": "r1",
            "journal_id": journal_id, "intent_id": legacy["intent_id"], "locator_variant": "LEGACY_KEY_INDEPENDENT_LOCATOR",
            "device_ref": None, "archive_fact_id": archive_fact_id, "history_record_type": "legacy_local_disposition_receipt",
            "history_record_ref": f"intent-history/{legacy['intent_id']}.legacy-local-disposition-recorded.json",
            "history_record_byte_length": len(receipt_raw), "history_record_sha256": hashlib.sha256(receipt_raw).hexdigest(),
            "last_pending_record_ref": raw_ref, "last_pending_record_byte_length": len(raw), "last_pending_record_sha256": raw_sha,
            "last_pending_digest_input": "EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256", "locator_ref": locator_ref,
            "locator_byte_length": len(locator_raw), "locator_sha256": hashlib.sha256(locator_raw).hexdigest(),
            "tombstone_ref": f"intents/.locators/{legacy['intent_id']}.tombstone.json", "tombstone_byte_length": len(tombstone_raw), "tombstone_sha256": hashlib.sha256(tombstone_raw).hexdigest(),
            "manifest_ref": manifest_ref, "manifest_byte_length": len(manifest_raw), "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
            "manifest_digest_input": "EXACT_MANIFEST_JSON_V1_BYTES_SHA256", "bootstrap_source_ref": canonical_path,
            "bootstrap_source_byte_length": len(raw), "bootstrap_source_sha256": raw_sha, "bootstrap_raw_member_ref": raw_ref,
            "actor_kind": context.evidence["actor_kind"], "actor_binding_digest": context.evidence["actor_binding_digest"],
            "actor_trust_anchor_id": context.evidence["actor_trust_anchor_id"], "state_root_binding_digest": context.evidence["state_root_binding_digest"],
            "authorization_evidence_sha256": hashlib.sha256(auth_raw).hexdigest(), "authorization_evidence_byte_length": len(auth_raw),
            "authorization_source": context.evidence["authorization_source"], "qa_harness_ref": context.evidence["qa_harness_ref"],
            "trust_anchor_registry_id": context.expected_registry_id, "trust_anchor_registry_sha256": context.expected_registry_sha256,
            "phase": PHASES[0], "epoch_state": epoch_state, "epoch_pin": epoch_pin,
            "created_at": timestamp, "updated_at": timestamp, "never_public": True,
        }
        artifacts = {
            "manifest": manifest, "manifest_raw": manifest_raw, "locator": locator, "locator_raw": locator_raw,
            "receipt": receipt, "receipt_raw": receipt_raw, "tombstone": tombstone, "tombstone_raw": tombstone_raw,
            "journal": journal, "raw": raw, "raw_ref": raw_ref, "manifest_ref": manifest_ref,
            "locator_ref": locator_ref, "tombstone_ref": f"intents/.locators/{legacy['intent_id']}.tombstone.json",
            "receipt_ref": f"intent-history/{legacy['intent_id']}.legacy-local-disposition-recorded.json",
            "raw_name": f"{legacy['intent_id']}.{raw_sha}.original.bin", "manifest_name": f"{legacy['intent_id']}.{raw_sha}.manifest.json",
            "locator_name": f"{legacy['intent_id']}.json", "tombstone_name": f"{legacy['intent_id']}.tombstone.json",
            "receipt_name": f"{legacy['intent_id']}.legacy-local-disposition-recorded.json",
        }
        return artifacts

    def _create_or_match(self, directory: str, name: str, raw: bytes) -> None:
        existing = self._state.read_bytes(directory, name, max_bytes=max(262144, len(raw) + 1))
        if existing is not None:
            if existing != raw:
                raise LegacyDispositionError("duplicate artifact mismatch")
            return
        self._state.atomic_bytes_new(directory, name, raw)

    def _write_phase(self, journal: dict[str, Any], phase: str, now: datetime) -> dict[str, Any]:
        current = dict(journal)
        current["phase"] = phase
        current["updated_at"] = _timestamp(now)
        if not definition_valid(current, "locator_cleanup_journal"):
            raise LegacyDispositionError("cleanup journal schema")
        self._state.atomic_json_v1("intents/.journals", f"{current['intent_id']}.json", current)
        return current

    def _run_stages(self, artifacts: dict[str, Any], journal: dict[str, Any], *, canonical_path: str, now: datetime, lock: ExclusiveDeviceLock, canonical: str) -> dict[str, Any]:
        for item, names in (
            (artifacts["manifest"], ("legacy_2_0_quarantine_envelope",)),
            (artifacts["locator"], ("protected_internal_legacy_intent_locator",)),
            (artifacts["receipt"], ("legacy_local_disposition_receipt",)),
            (artifacts["tombstone"], ("internal_intent_locator_tombstone",)),
        ):
            if not any(definition_valid(item, name) for name in names):
                raise LegacyDispositionError("legacy artifact schema")
        phase = journal.get("phase")
        if phase not in PHASES or not definition_valid(journal, "locator_cleanup_journal"):
            raise LegacyDispositionError("cleanup journal schema")
        index = PHASES.index(phase)
        if index == 0:
            self._state.atomic_json_v1("intents/.journals", f"{journal['intent_id']}.json", journal)
        lock.assert_owned(canonical)
        if index < 1:
            self._create_or_match("legacy-quarantine/audit", artifacts["raw_name"], artifacts["raw"])
            journal = self._write_phase(journal, PHASES[1], now)
            index = 1
        if index < 2:
            self._create_or_match("legacy-quarantine/audit", artifacts["manifest_name"], artifacts["manifest_raw"])
            journal = self._write_phase(journal, PHASES[2], now)
            index = 2
        if index < 3:
            self._create_or_match("intents/.locators", artifacts["locator_name"], artifacts["locator_raw"])
            self._create_or_match("intent-history", artifacts["receipt_name"], artifacts["receipt_raw"])
            journal = self._write_phase(journal, PHASES[3], now)
            index = 3
        if index < 4:
            self._create_or_match("intents/.locators", artifacts["tombstone_name"], artifacts["tombstone_raw"])
            journal = self._write_phase(journal, PHASES[4], now)
            index = 4
        if index < 5:
            source_dir, source_name = canonical_path.split("/", 1)
            active = self._state.read_bytes(source_dir, source_name, max_bytes=262144)
            if active is not None and active != artifacts["raw"]:
                raise LegacyDispositionError("active source changed")
            if active is not None:
                self._state.remove_file(source_dir, source_name)
            if self._state.read_bytes("intents/.locators", artifacts["locator_name"], max_bytes=262144) is not None:
                self._state.remove_file("intents/.locators", artifacts["locator_name"])
            journal = self._write_phase(journal, PHASES[5], now)
        return journal

    def dispose(self, *, intent_id: str, confirm: bool, context: TrustContext, now: datetime) -> dict[str, Any]:
        if confirm is not True or UUID4.fullmatch(intent_id) is None:
            raise LegacyDispositionError("explicit local confirmation")
        self._authorize(context, now)
        self._key_absent()
        canonical, legacy, raw, canonical_path = self._scan_active(intent_id)
        with self._locks.acquire_key(canonical, 0) as lock:
            canonical2, legacy2, raw2, path2 = self._scan_active(intent_id)
            if (canonical2, raw2, path2) != (canonical, raw, canonical_path):
                raise LegacyDispositionError("legacy source race")
            if self._state.read_bytes("intents/.journals", f"{intent_id}.json") is not None:
                raise LegacyDispositionError("explicit journal recovery required")
            if self._state.read_bytes("intents/.locators", f"{intent_id}.json") is not None:
                raise LegacyDispositionError("legacy locator requires ordinary locator disposition")
            if self._state.read_bytes("intents/.locators", f"{intent_id}.tombstone.json") is not None:
                raise LegacyDispositionError("existing tombstone")
            epoch_state, epoch_pin = self._epoch(canonical)
            archive_fact_id = new_opaque_uuid4()
            journal_id = new_opaque_uuid4()
            timestamp = _timestamp(now)
            artifacts = self._artifacts(
                legacy=legacy2, raw=raw2, canonical=canonical, canonical_path=canonical_path,
                context=context, timestamp=timestamp, archive_fact_id=archive_fact_id,
                journal_id=journal_id, epoch_state=epoch_state, epoch_pin=epoch_pin,
            )
            self._run_stages(artifacts, artifacts["journal"], canonical_path=canonical_path, now=now, lock=lock, canonical=canonical)
            return artifacts["receipt"]

    def resume(self, *, intent_id: str, confirm: bool, context: TrustContext, now: datetime) -> dict[str, Any]:
        """Explicit same-actor resume of the immutable raw-first bootstrap journal."""
        if confirm is not True or UUID4.fullmatch(intent_id) is None:
            raise LegacyDispositionError("explicit local confirmation")
        self._authorize(context, now)
        self._key_absent()
        try:
            journal_raw = _read_canonical_v1(self._state, "intents/.journals", f"{intent_id}.json")
            journal = json.loads(journal_raw.decode("utf-8"))
        except LegacyDispositionError:
            raise
        if type(journal) is not dict or not definition_valid(journal, "locator_cleanup_journal"):
            raise LegacyDispositionError("journal schema")
        if (
            journal["operation_kind"] != "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION"
            or journal["intent_id"] != intent_id
            or journal["actor_kind"] != context.expected_actor_kind
            or journal["actor_binding_digest"] != context.expected_actor_binding
            or journal["state_root_binding_digest"] != context.expected_root_binding
            or journal["qa_harness_ref"] != context.expected_qa_harness_ref
            or journal["actor_trust_anchor_id"] != context.evidence["actor_trust_anchor_id"]
            or journal["authorization_source"] != context.evidence["authorization_source"]
            or journal["trust_anchor_registry_id"] != context.expected_registry_id
            or journal["trust_anchor_registry_sha256"] != context.expected_registry_sha256
            or journal["authorization_evidence_sha256"] != hashlib.sha256(context.evidence_bytes).hexdigest()
            or journal["authorization_evidence_byte_length"] != len(context.evidence_bytes)
            or journal["phase"] not in PHASES
        ):
            raise LegacyDispositionError("journal actor/evidence binding")
        canonical = journal["bootstrap_source_ref"].split("/", 1)[1][:-5]
        expected_epoch = self._epoch(canonical)
        if (journal["epoch_state"], journal["epoch_pin"]) != expected_epoch:
            raise LegacyDispositionError("journal epoch")
        with self._locks.acquire_key(canonical, 0) as lock:
            original_quarantine = _safe_state_bytes(self._state, journal["locator_variant"], journal)
            raw = original_quarantine
            try:
                legacy = json.loads(raw.decode("ascii"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                legacy = json.loads(raw.decode("utf-8"))
            if hashlib.sha256(raw).hexdigest() != journal["bootstrap_source_sha256"] or len(raw) != journal["bootstrap_source_byte_length"]:
                raise LegacyDispositionError("journal source pin")
            artifacts = self._artifacts(
                legacy=legacy, raw=raw, canonical=canonical, canonical_path=journal["bootstrap_source_ref"],
                context=context, timestamp=journal["created_at"], archive_fact_id=journal["archive_fact_id"],
                journal_id=journal["journal_id"], epoch_state=journal["epoch_state"], epoch_pin=journal["epoch_pin"],
            )
            base = dict(artifacts["journal"])
            lhs = {key: value for key, value in journal.items() if key not in {"phase", "updated_at"}}
            rhs = {key: value for key, value in base.items() if key not in {"phase", "updated_at"}}
            if lhs != rhs:
                raise LegacyDispositionError("journal immutable fields changed")
            if not (parse_rfc3339(journal["created_at"]) <= parse_rfc3339(journal["updated_at"]) <= utc_now(now)):
                raise LegacyDispositionError("journal time")
            phase_index = PHASES.index(journal["phase"])
            outputs = (
                ("legacy-quarantine/audit", artifacts["raw_name"], artifacts["raw"], 1),
                ("legacy-quarantine/audit", artifacts["manifest_name"], artifacts["manifest_raw"], 2),
                ("intents/.locators", artifacts["locator_name"], artifacts["locator_raw"], 3),
                ("intent-history", artifacts["receipt_name"], artifacts["receipt_raw"], 3),
                ("intents/.locators", artifacts["tombstone_name"], artifacts["tombstone_raw"], 4),
            )
            present_by_phase: dict[int, list[bool]] = {}
            for directory, name, expected, required_phase in outputs:
                existing = self._state.read_bytes(directory, name, max_bytes=262144)
                if existing is not None and existing != expected:
                    raise LegacyDispositionError("artifact byte pin mismatch")
                if phase_index == 5 and name == artifacts["locator_name"]:
                    continue
                present_by_phase.setdefault(required_phase, []).append(existing is not None)
            effective_index = phase_index
            for required_phase, present in present_by_phase.items():
                if required_phase <= phase_index:
                    if not all(present):
                        raise LegacyDispositionError("committed artifact missing")
                elif required_phase == phase_index + 1 and any(present):
                    if not all(present):
                        raise LegacyDispositionError("partial next-stage output")
                    effective_index = required_phase
                elif any(present):
                    raise LegacyDispositionError("uncommitted future artifact")
            active = self._state.read_bytes("intents", journal["bootstrap_source_ref"].split("/", 1)[1], max_bytes=262144)
            locator_active = self._state.read_bytes("intents/.locators", artifacts["locator_name"], max_bytes=262144)
            if effective_index < 5:
                if active != artifacts["raw"] or (effective_index >= 3) != (locator_active is not None):
                    raise LegacyDispositionError("active/locator phase ambiguity")
            elif active is not None or locator_active is not None:
                raise LegacyDispositionError("cleared active/locator ambiguity")
            self._run_stages(artifacts, journal, canonical_path=journal["bootstrap_source_ref"], now=now, lock=lock, canonical=canonical)
            return artifacts["receipt"]


def _safe_state_bytes(state: SecureStateRoot, variant: str, journal: dict[str, Any]) -> bytes:
    # At PREPARED the active source is authoritative; after RAW_WRITTEN the
    # quarantine member is authoritative. Both pins are identical.
    if variant != "LEGACY_KEY_INDEPENDENT_LOCATOR":
        raise LegacyDispositionError("journal variant")
    active = state.read_bytes("intents", journal["bootstrap_source_ref"].split("/", 1)[1], max_bytes=262144)
    if active is not None:
        return active
    member = state.read_bytes("legacy-quarantine/audit", f"{journal['intent_id']}.{journal['bootstrap_source_sha256']}.original.bin", max_bytes=262144)
    if member is None:
        raise LegacyDispositionError("original source missing")
    return member
