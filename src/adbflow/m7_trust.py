"""Configured trust-anchor authorization and append-only single-use consumption."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from .m7 import new_opaque_uuid4
from .runtime_schema import canonical_v1_bytes, definition_valid, parse_rfc3339, utc_now
from .state import SecureStateRoot, StateSecurityError


class TrustError(StateSecurityError):
    pass


_QA_TASK = re.compile(r"^task_[0-9a-f]{8,32}$")


@dataclass(frozen=True)
class TrustContext:
    registry: dict[str, Any]
    registry_bytes: bytes
    evidence: dict[str, Any]
    evidence_bytes: bytes
    expected_registry_id: str
    expected_registry_sha256: str
    expected_authorization_token: str
    expected_actor_kind: str
    expected_actor_binding: str
    expected_root_binding: str
    expected_qa_harness_ref: str | None
    expected_operation_scope: str


def _canonical_json_bytes(raw: bytes, label: str) -> dict[str, Any]:
    if type(raw) is not bytes or not raw:
        raise TrustError(label)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TrustError(label) from exc
    if type(parsed) is not dict or raw != canonical_v1_bytes(parsed):
        raise TrustError(label)
    return parsed


def validate_registry(registry: dict[str, Any], raw: bytes, *, expected_id: str, expected_sha: str) -> None:
    if (
        type(registry) is not dict
        or not definition_valid(registry, "configured_trust_anchor_registry")
        or _canonical_json_bytes(raw, "trust registry") != registry
        or registry.get("registry_id") != expected_id
        or hashlib.sha256(raw).hexdigest() != expected_sha
    ):
        raise TrustError("trust registry")
    seen: set[str] = set()
    for entry in registry["entries"]:
        if entry["anchor_id"] in seen:
            raise TrustError("duplicate trust anchor")
        seen.add(entry["anchor_id"])
        if entry["anchor_binding_digest"] == "0" * 64:
            raise TrustError("zero anchor binding")
        if parse_rfc3339(entry["active_from"]) >= parse_rfc3339(entry["active_until"]):
            raise TrustError("trust anchor window")


def validate_authorization(context: TrustContext, now: datetime) -> str:
    validate_registry(
        context.registry,
        context.registry_bytes,
        expected_id=context.expected_registry_id,
        expected_sha=context.expected_registry_sha256,
    )
    evidence = context.evidence
    if (
        type(evidence) is not dict
        or not definition_valid(evidence, "local_operator_authorization_evidence")
        or _canonical_json_bytes(context.evidence_bytes, "authorization evidence") != evidence
        or evidence["operation_scope"] != context.expected_operation_scope
        or evidence["actor_kind"] != context.expected_actor_kind
        or evidence["actor_binding_digest"] != context.expected_actor_binding
        or evidence["state_root_binding_digest"] != context.expected_root_binding
        or evidence["qa_harness_ref"] != context.expected_qa_harness_ref
        or evidence["authorization_evidence_sha256"] != context.expected_authorization_token
        or evidence["trust_anchor_registry_id"] != context.expected_registry_id
        or evidence["trust_anchor_registry_sha256"] != context.expected_registry_sha256
    ):
        raise TrustError("authorization evidence")
    issued = parse_rfc3339(evidence["issued_at"])
    current = utc_now(now)
    if issued > current:
        raise TrustError("future authorization")
    expected_sources = {
        "STATE_ROOT_OWNER": {
            "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION",
            "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP",
            "REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY",
        },
        "AUTHORIZED_QA_HARNESS_OPERATOR": {
            "QA_TASK_OPERATOR_AUTHORIZED_HARNESS",
            "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP",
        },
    }
    if evidence["authorization_source"] not in expected_sources.get(evidence["actor_kind"], set()):
        raise TrustError("authorization role")
    if evidence["actor_kind"] == "AUTHORIZED_QA_HARNESS_OPERATOR" and (
        type(evidence["qa_harness_ref"]) is not str
        or _QA_TASK.fullmatch(evidence["qa_harness_ref"]) is None
    ):
        raise TrustError("qa task binding")
    matches = [entry for entry in context.registry["entries"] if entry["anchor_id"] == evidence["actor_trust_anchor_id"]]
    if len(matches) != 1:
        raise TrustError("trust anchor")
    anchor = matches[0]
    start = parse_rfc3339(anchor["active_from"])
    end = parse_rfc3339(anchor["active_until"])
    if (
        anchor["status"] != "ACTIVE"
        or anchor["anchor_kind"] != "ISSUER"
        or anchor["allowed_actor_kind"] != evidence["actor_kind"]
        or anchor["allowed_authorization_source"] != evidence["authorization_source"]
        or anchor["qa_harness_ref"] != evidence["qa_harness_ref"]
        or anchor["anchor_binding_digest"] != evidence["actor_binding_digest"]
        or not (start <= current < end)
    ):
        raise TrustError("trust anchor role/window")
    return anchor["anchor_binding_digest"]


def _configured_anchor(
    registry: dict[str, Any],
    anchor_id: object,
    *,
    kind: str,
    actor_kind: str,
    source: str,
    qa_ref: str | None,
    backup_kind: str | None,
    now: datetime,
) -> str:
    matches = [entry for entry in registry["entries"] if entry["anchor_id"] == anchor_id]
    if len(matches) != 1:
        raise TrustError("configured anchor")
    anchor = matches[0]
    if (
        anchor["status"] != "ACTIVE"
        or anchor["anchor_kind"] != kind
        or anchor["allowed_actor_kind"] != actor_kind
        or anchor["allowed_authorization_source"] != source
        or anchor["qa_harness_ref"] != qa_ref
        or (kind == "BACKUP_SOURCE" and anchor["backup_source_kind"] != backup_kind)
        or not (parse_rfc3339(anchor["active_from"]) <= utc_now(now) < parse_rfc3339(anchor["active_until"]))
    ):
        raise TrustError("configured anchor role")
    return anchor["anchor_binding_digest"]


def validate_backup_evidence(
    context: TrustContext,
    *,
    backup_manifest_raw: bytes,
    legacy: dict[str, Any],
    legacy_raw: bytes,
    now: datetime,
    expected_authorization_evidence_sha256: str,
) -> str:
    """Validate durable-backup evidence against issuer and backup-source anchors."""
    validate_registry(
        context.registry, context.registry_bytes,
        expected_id=context.expected_registry_id, expected_sha=context.expected_registry_sha256,
    )
    evidence = context.evidence
    if (
        type(evidence) is not dict
        or not definition_valid(evidence, "migration_backup_evidence")
        or _canonical_json_bytes(context.evidence_bytes, "backup evidence") != evidence
    ):
        raise TrustError("backup evidence")
    current = utc_now(now)
    verified = parse_rfc3339(evidence["verified_at"])
    not_after = parse_rfc3339(evidence["not_after"])
    if not (verified < not_after and verified <= current < not_after):
        raise TrustError("backup evidence time")
    actor = evidence["issuer_kind"]
    if actor != context.expected_actor_kind or evidence["qa_harness_ref"] != context.expected_qa_harness_ref:
        raise TrustError("backup evidence actor")
    source = "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP" if actor == "STATE_ROOT_OWNER" else "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"
    backup_kind = "OWNER_TRUSTED_DURABLE_BACKUP" if actor == "STATE_ROOT_OWNER" else "QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE"
    if evidence["authorization_source"] != source or evidence["backup_source_kind"] != backup_kind:
        raise TrustError("backup evidence source")
    if (
        evidence["actor_binding_digest"] != context.expected_actor_binding
        or evidence["state_root_binding_digest"] != context.expected_root_binding
        or evidence["authorization_evidence_sha256"] != expected_authorization_evidence_sha256
        or evidence["trust_anchor_registry_id"] != context.expected_registry_id
        or evidence["trust_anchor_registry_sha256"] != context.expected_registry_sha256
    ):
        raise TrustError("backup evidence binding")
    issuer_digest = _configured_anchor(
        context.registry, evidence["issuer_anchor_id"], kind="ISSUER", actor_kind=actor,
        source=source, qa_ref=context.expected_qa_harness_ref, backup_kind=None, now=current,
    )
    backup_digest = _configured_anchor(
        context.registry, evidence["backup_source_anchor_id"], kind="BACKUP_SOURCE", actor_kind=actor,
        source=source, qa_ref=context.expected_qa_harness_ref, backup_kind=backup_kind, now=current,
    )
    if evidence["issuer_binding_digest"] != issuer_digest or evidence["backup_source_binding_digest"] != backup_digest:
        raise TrustError("backup anchor binding")
    if (
        type(backup_manifest_raw) is not bytes
        or evidence["backup_manifest_sha256"] != hashlib.sha256(backup_manifest_raw).hexdigest()
        or evidence["backup_manifest_byte_length"] != len(backup_manifest_raw)
    ):
        raise TrustError("backup manifest")
    if (
        evidence["subject_intent_id"] != legacy.get("intent_id")
        or evidence["subject_contract_id"] != "adbflow-phase1-v2-hardened"
        or evidence["subject_schema_version"] != legacy.get("schema_version")
        or evidence["subject_original_bytes_sha256"] != hashlib.sha256(legacy_raw).hexdigest()
        or evidence["subject_original_byte_length"] != len(legacy_raw)
    ):
        raise TrustError("backup subject")
    try:
        from uuid import RFC_4122, UUID
        fact = UUID(evidence["backup_fact_id"])
        if fact.version != 4 or fact.variant != RFC_4122:
            raise TrustError("backup fact id")
    except ValueError as exc:
        raise TrustError("backup fact id") from exc
    return str(evidence["backup_fact_id"])


def consume_subject(
    state: SecureStateRoot,
    context: TrustContext,
    *,
    subject_kind: str,
    subject_id: str,
    subject_raw: bytes,
    journal_id: str,
    operation_kind: str,
    now: datetime,
) -> tuple[dict[str, Any], bytes, bool]:
    """Durably consume a proof/evidence subject once; same-journal retries are idempotent."""
    validate_authorization(context, now)
    if subject_kind not in ("PRE_R1_KEY_UPGRADE_PROOF", "MIGRATION_BACKUP_EVIDENCE"):
        raise TrustError("subject kind")
    if type(subject_raw) is not bytes or not subject_raw:
        raise TrustError("subject raw")
    subject_sha = hashlib.sha256(subject_raw).hexdigest()
    existing_raw = state.read_bytes("auth/trust-consumption", f"{subject_id}.json", max_bytes=65536)
    if existing_raw is not None:
        try:
            existing = json.loads(existing_raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise TrustError("consumption ledger") from exc
        if (
            type(existing) is not dict
            or existing_raw != canonical_v1_bytes(existing)
            or not definition_valid(existing, "trust_consumption_record")
            or existing.get("subject_id") != subject_id
            or existing.get("subject_kind") != subject_kind
            or existing.get("subject_raw_sha256") != subject_sha
            or existing.get("subject_raw_byte_length") != len(subject_raw)
            or existing.get("journal_id") != journal_id
            or existing.get("operation_kind") != operation_kind
            or existing.get("actor_binding_digest") != context.expected_actor_binding
            or existing.get("state_root_binding_digest") != context.expected_root_binding
            or existing.get("authorization_evidence_sha256") != context.expected_authorization_token
        ):
            raise TrustError("subject already consumed or ledger mismatch")
        return existing, existing_raw, False
    timestamp = utc_now(now).isoformat(timespec="microseconds").replace("+00:00", "Z")
    consumption = {
        "record_type": "trust_consumption_record",
        "schema_version": "2.1",
        "contract_id": "adbflow-phase1-v2-hardened-r1",
        "consumption_event_id": new_opaque_uuid4(),
        "subject_kind": subject_kind,
        "subject_id": subject_id,
        "subject_raw_byte_length": len(subject_raw),
        "subject_raw_sha256": subject_sha,
        "subject_digest_input": "EXACT_PROOF_OR_EVIDENCE_JSON_V1_BYTES_SHA256",
        "journal_id": journal_id,
        "operation_kind": operation_kind,
        "consumed_at": timestamp,
        "actor_kind": context.expected_actor_kind,
        "actor_binding_digest": context.expected_actor_binding,
        "state_root_binding_digest": context.expected_root_binding,
        "qa_harness_ref": context.expected_qa_harness_ref,
        "authorization_evidence_sha256": context.expected_authorization_token,
        "trust_anchor_registry_id": context.expected_registry_id,
        "trust_anchor_registry_sha256": context.expected_registry_sha256,
        "rollback_releases_consumption": False,
        "never_public": True,
        "actor_trust_anchor_id": context.evidence["actor_trust_anchor_id"],
    }
    if not definition_valid(consumption, "trust_consumption_record"):
        raise TrustError("consumption construction")
    raw = canonical_v1_bytes(consumption)
    try:
        state.atomic_bytes_new("auth/trust-consumption", f"{subject_id}.json", raw)
    except StateSecurityError as exc:
        raise TrustError("consumption commit") from exc
    return consumption, raw, True


def trust_context_from_raw(
    *, registry_raw: bytes, evidence_raw: bytes, expected_authorization_token: str,
    expected_registry_id: str, expected_registry_sha256: str, expected_actor_kind: str,
    expected_actor_binding: str, expected_root_binding: str,
    expected_qa_harness_ref: str | None, expected_operation_scope: str,
) -> TrustContext:
    return TrustContext(
        registry=_canonical_json_bytes(registry_raw, "trust registry"),
        registry_bytes=registry_raw,
        evidence=_canonical_json_bytes(evidence_raw, "authorization evidence"),
        evidence_bytes=evidence_raw,
        expected_registry_id=expected_registry_id,
        expected_registry_sha256=expected_registry_sha256,
        expected_authorization_token=expected_authorization_token,
        expected_actor_kind=expected_actor_kind,
        expected_actor_binding=expected_actor_binding,
        expected_root_binding=expected_root_binding,
        expected_qa_harness_ref=expected_qa_harness_ref,
        expected_operation_scope=expected_operation_scope,
    )
