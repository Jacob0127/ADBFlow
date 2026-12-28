"""Frozen pending-intent fixture: secret-free atomic arm/archive semantics."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
from typing import Any, Mapping
import uuid

from .contract import OUTCOME_UNKNOWN_REASON, safe_token
from .fixtures import EventJournal, VirtualClock
from .locks import canonical_device_key


class UnresolvedWriteIntent(Exception):
    """An unresolved intent exists for this canonical device."""


class AuditInputRejected(Exception):
    """Local disposition metadata is not a short safe audit token."""


@dataclass(frozen=True)
class PendingIntent:
    schema_version: str
    canonical_device_key: str
    operation: str
    intent_id: str
    phase: str
    created_at: str


class IntentStore:
    """Exact six-field pending JSON plus atomic archive into intent-history."""

    def __init__(
        self,
        intent_dir: Path,
        audit_dir: Path,
        namespace: str = "",
        *,
        journal: EventJournal | None = None,
        clock: VirtualClock | None = None,
        intent_history_dir: Path | None = None,
    ) -> None:
        self.intent_dir = Path(intent_dir)
        self.history_dir = Path(intent_history_dir) if intent_history_dir else self.intent_dir.parent / "intent-history"
        self.audit_dir = Path(audit_dir)
        for directory in (self.intent_dir, self.history_dir, self.audit_dir):
            directory.mkdir(parents=True, exist_ok=True)
        self.journal = journal
        self.clock = clock or VirtualClock()
        self.audit_log = self.audit_dir / "intent-audit.jsonl"

    def _timestamp(self) -> str:
        return datetime.fromtimestamp(self.clock.now(), tz=timezone.utc).isoformat().replace("+00:00", "Z")

    def _key(self, exact_serial: str) -> str:
        return canonical_device_key(exact_serial)

    def path_for(self, exact_serial: str) -> Path:
        return self.intent_dir / (self._key(exact_serial) + ".intent.json")

    def _uuid4(self) -> str:
        value = uuid.UUID(int=secrets.randbits(128), version=4)
        return str(value)

    def _atomic_write(self, path: Path, record: PendingIntent) -> None:
        payload = json.dumps(asdict(record), ensure_ascii=True, sort_keys=True, allow_nan=False)
        temporary = path.with_name(path.name + "." + secrets.token_hex(4) + ".tmp")
        with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)

    def _read(self, path: Path) -> PendingIntent:
        raw = json.loads(path.read_text(encoding="utf-8"))
        expected = {
            "schema_version", "canonical_device_key", "operation",
            "intent_id", "phase", "created_at",
        }
        if set(raw) != expected:
            raise ValueError("pending intent fields are not exact")
        if raw["phase"] not in {"armed", "dispatched"}:
            raise ValueError("pending intent phase invalid")
        return PendingIntent(**raw)

    def unresolved(self, exact_serial: str) -> PendingIntent | None:
        path = self.path_for(exact_serial)
        return self._read(path) if path.exists() else None

    def prepare(self, exact_serial: str, operation: str = "wifi.connect.open") -> PendingIntent:
        if operation != "wifi.connect.open":
            raise AuditInputRejected("pending intent operation is frozen")
        if self.unresolved(exact_serial) is not None:
            raise UnresolvedWriteIntent("device has a pending intent")
        record = PendingIntent(
            schema_version="1.0",
            canonical_device_key=self._key(exact_serial),
            operation=operation,
            intent_id=self._uuid4(),
            phase="armed",
            created_at=self._timestamp(),
        )
        self._atomic_write(self.path_for(exact_serial), record)
        if self.journal:
            self.journal.append("intent_persist_atomic", exact_serial)
        return record

    def mark_dispatched(self, exact_serial: str) -> PendingIntent:
        path = self.path_for(exact_serial)
        record = self._read(path)
        if record.phase == "armed":
            record = PendingIntent(**{**asdict(record), "phase": "dispatched"})
            self._atomic_write(path, record)
            if self.journal:
                self.journal.append("intent_marked_dispatched", exact_serial)
        return record

    def _archive(self, exact_serial: str, resolution: str) -> Path:
        if not safe_token(resolution):
            raise AuditInputRejected("invalid resolution token")
        path = self.path_for(exact_serial)
        record = self._read(path)
        destination = self.history_dir / f"{record.intent_id}.{resolution}.json"
        os.replace(path, destination)
        if self.journal:
            self.journal.append("intent_archived_atomic_rename", exact_serial)
        return destination

    def record_determined(
        self,
        exact_serial: str,
        *,
        dispatched: bool,
        observed_transition: bool | None,
        resolution_kind: str,
    ) -> Path:
        destination = self._archive(exact_serial, resolution_kind)
        self._audit({
            "event": "intent_archived_determinate",
            "resolution": resolution_kind,
            "write_dispatched_fact": bool(dispatched),
            "observed_transition_fact": observed_transition,
            "time": self._timestamp(),
        })
        return destination

    def record_uncertain(self, exact_serial: str, *, dispatched: bool) -> PendingIntent:
        if dispatched:
            record = self.mark_dispatched(exact_serial)
        else:
            record = self._read(self.path_for(exact_serial))
        if self.journal:
            self.journal.append("intent_uncertain_retained", exact_serial)
        return record

    def resolve_by_verified_read_only(
        self, exact_serial: str, evidence: Mapping[str, bool]
    ) -> Path:
        allowed = {
            "trusted_read_only", "target_state_determined", "associated_target",
            "has_usable_ip", "probe_reachable",
        }
        if set(evidence) != allowed or any(not isinstance(v, bool) for v in evidence.values()):
            raise AuditInputRejected("invalid read-only proof shape")
        if not evidence["trusted_read_only"] or not evidence["target_state_determined"]:
            raise AuditInputRejected("read-only proof is not trusted")
        destination = self._archive(exact_serial, "verified-satisfied")
        transition = bool(evidence["associated_target"] and evidence["has_usable_ip"] and evidence["probe_reachable"])
        self._audit({
            "event": "intent_resolved_verified_read_only",
            "observed_transition_fact": transition,
            "time": self._timestamp(),
        })
        return destination

    def resolve_by_explicit_local_disposition(
        self, exact_serial: str, actor: str, reason_code: str
    ) -> Path:
        if not safe_token(actor) or not safe_token(reason_code):
            raise AuditInputRejected("invalid local disposition token")
        destination = self._archive(exact_serial, "operator-disposed")
        self._audit({
            "event": "intent_resolved_explicit_local_disposition",
            "actor": actor,
            "reason_code": reason_code,
            "time": self._timestamp(),
        })
        return destination

    def _audit(self, event: Mapping[str, Any]) -> None:
        line = json.dumps(event, ensure_ascii=True, sort_keys=True, allow_nan=False)
        with open(self.audit_log, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
            handle.flush()
            os.fsync(handle.fileno())

    def pending_records(self) -> list[PendingIntent]:
        return [self._read(path) for path in sorted(self.intent_dir.glob("*.intent.json"))]

    def history_records(self) -> list[tuple[Path, PendingIntent]]:
        return [(path, self._read(path)) for path in sorted(self.history_dir.glob("*.json"))]
