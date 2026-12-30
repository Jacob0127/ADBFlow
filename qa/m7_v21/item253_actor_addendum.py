"""QA-only Item253 joint addendum v1 oracle and TEST_ONLY actor-enrollment fixtures.

No real/production principal, CNG key, registry root, or actor enrollment is created
or used here. ECDSA P-256 keys are deterministic TEST_ONLY fixture keys in memory;
no private key is written to evidence or production/runtime artifacts.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from . import oracle

PACKAGE_ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = PACKAGE_ROOT / "runtime_actor_enrollment.schema.json"
REPORT_SHA256 = "38202cc0c4470459ab5cdb9dc166d0c0e2e680b2485865c8ca60c3dc60c229e7"
JOINT_ADDENDUM_ID = "ARCH-QA-ITEM253-JOINT-ADDENDUM-v1"
TASK_RE = re.compile(r"^task_[0-9a-f]{8,32}$")
SID_RE = re.compile(r"^S-1-[0-9]{1,12}(?:-[0-9]{1,12}){1,14}$")
UUID4_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
DOMAIN_ACTOR_V2 = b"adbflow.authorization.actor_binding.v2"
DOMAIN_BACKUP_SOURCE = b"adbflow.authorization.backup_source_binding.v1"
DOMAIN_REGISTRY_SOURCE = b"adbflow.trust.registry_source_binding.v1"
DOMAIN_DEPLOYMENT = b"adbflow.trust.deployment_binding.v1"
DOMAIN_QA_ENROLLMENT = b"adbflow.trust.qa_enrollment.v1"
DOMAIN_QA_POSSESSION = b"adbflow.trust.qa_enrollment_possession.v1"
QA_ROLES = ["QA_ORDINARY_ISSUER", "QA_BACKUP_ISSUER", "QA_BACKUP_SOURCE"]
QA_SOURCES = [
    "QA_TASK_OPERATOR_AUTHORIZED_HARNESS",
    "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP",
    "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP",
]
ALLOWED_SOURCES = [
    "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION",
    "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP",
    "REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY",
    "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP",
    "QA_TASK_OPERATOR_AUTHORIZED_HARNESS",
    "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP",
    "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP",
    "AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE",
]
ALLOWED_BACKUP_KINDS = [
    "OWNER_TRUSTED_DURABLE_BACKUP",
    "QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE",
    "AUTHORIZED_BL03_TRUSTED_BACKUP_SOURCE",
]
QA_BACKUP_KIND = "QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE"
TEST_ONLY_DOMAIN_SEPARATION = {
    "note": "TEST_ONLY fixture uses production-v2 formula only for independent QA oracle vectors; it is marked TEST_ONLY_FIXTURE and must never be accepted by production gate/default validator.",
    "production_eligible": False,
}
TEST_ONLY_FIXED_NOW = "2026-12-30T11:30:00.000000Z"
TEST_ONLY_ACTIVE_FROM = "2026-12-30T10:00:00.000000Z"
TEST_ONLY_ACTIVE_UNTIL = "2026-12-31T10:00:00.000000Z"
TEST_ONLY_TASK_LEASE_UNTIL = "2027-01-01T00:00:00.000000Z"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_v1_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _strict_json(raw: bytes) -> Any:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, value in items:
            if key in obj:
                raise ValueError("DUPLICATE_JSON_KEY")
            obj[key] = value
        return obj
    def bad_constant(value: str) -> Any:
        raise ValueError("NONFINITE_JSON_CONSTANT:" + value)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=bad_constant)


def _micros(text: object) -> int:
    return oracle.utc_microseconds(text)


def _derive_test_key(scalar: int) -> ec.EllipticCurvePrivateKey:
    return ec.derive_private_key(scalar, ec.SECP256R1())


def _spki_der(public_key: ec.EllipticCurvePublicKey) -> bytes:
    return public_key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)


def _key_id(public_key: ec.EllipticCurvePublicKey) -> str:
    return _sha256(_spki_der(public_key))


def _spki_b64(public_key: ec.EllipticCurvePublicKey) -> str:
    return base64.b64encode(_spki_der(public_key)).decode("ascii")


def _parse_public_key_b64(text: object) -> ec.EllipticCurvePublicKey | None:
    if type(text) is not str or not text:
        return None
    try:
        raw = base64.b64decode(text, validate=True)
        key = serialization.load_der_public_key(raw)
    except Exception:
        return None
    if not isinstance(key, ec.EllipticCurvePublicKey) or not isinstance(key.curve, ec.SECP256R1):
        return None
    if _sha256(raw) != _key_id(key):
        return None
    return key


def _sign(private_key: ec.EllipticCurvePrivateKey, payload: bytes) -> str:
    return private_key.sign(payload, ec.ECDSA(hashes.SHA256())).hex()


def _verify(public_key: ec.EllipticCurvePublicKey, payload: bytes, signature_hex: object) -> bool:
    if type(signature_hex) is not str or not re.fullmatch(r"[0-9a-f]{130,170}", signature_hex):
        return False
    try:
        public_key.verify(bytes.fromhex(signature_hex), payload, ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, ValueError):
        return False


def actor_binding_tuple(*, enrollment_id: str, qa_harness_ref: str, os_principal_id: str, credential_key_id: str) -> dict[str, str]:
    return {
        "schema_version": "qa_actor_binding.v1",
        "enrollment_id": enrollment_id,
        "actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR",
        "qa_harness_ref": qa_harness_ref,
        "os_principal_id": os_principal_id,
        "credential_key_id": credential_key_id,
    }


def tuple_shape_valid(tuple_obj: object) -> bool:
    if type(tuple_obj) is not dict:
        return False
    if set(tuple_obj) != {"schema_version", "enrollment_id", "actor_kind", "qa_harness_ref", "os_principal_id", "credential_key_id"}:
        return False
    return (
        tuple_obj.get("schema_version") == "qa_actor_binding.v1"
        and type(tuple_obj.get("enrollment_id")) is str and UUID4_RE.fullmatch(tuple_obj["enrollment_id"]) is not None
        and tuple_obj.get("actor_kind") == "AUTHORIZED_QA_HARNESS_OPERATOR"
        and type(tuple_obj.get("qa_harness_ref")) is str and TASK_RE.fullmatch(tuple_obj["qa_harness_ref"]) is not None
        and type(tuple_obj.get("os_principal_id")) is str and SID_RE.fullmatch(tuple_obj["os_principal_id"]) is not None
        and type(tuple_obj.get("credential_key_id")) is str and HEX64_RE.fullmatch(tuple_obj["credential_key_id"]) is not None
    )


def compute_actor_binding_digest(tuple_obj: dict[str, Any]) -> tuple[str, str]:
    if not tuple_shape_valid(tuple_obj):
        raise ValueError("ACTOR_BINDING_TUPLE_INVALID")
    raw = canonical_v1_bytes(tuple_obj)
    return _sha256(raw), _sha256(DOMAIN_ACTOR_V2 + b"\x00" + raw)


def compute_backup_source_binding_digest(*, enrollment_id: str, actor_binding_digest: str, source_principal_id: str, source_key_id: str, backup_source_kind: str) -> str:
    payload = {
        "enrollment_id": enrollment_id,
        "actor_binding_digest": actor_binding_digest,
        "source_principal_id": source_principal_id,
        "source_key_id": source_key_id,
        "backup_source_kind": backup_source_kind,
    }
    return _sha256(DOMAIN_BACKUP_SOURCE + b"\x00" + canonical_v1_bytes(payload))


def compute_source_binding_digest(*, registry_id: str, trust_admin_key_id: str, signed_provisioning_record_sha256: str) -> str:
    payload = {"registry_id": registry_id, "trust_admin_key_id": trust_admin_key_id, "signed_provisioning_record_sha256": signed_provisioning_record_sha256}
    return _sha256(DOMAIN_REGISTRY_SOURCE + b"\x00" + canonical_v1_bytes(payload))


def compute_deployment_binding_digest(*, config_root: str, relative_path: str, registry_id: str, registry_sha256: str) -> str:
    payload = {"config_root": config_root, "relative_path": relative_path, "registry_id": registry_id, "registry_sha256": registry_sha256}
    return _sha256(DOMAIN_DEPLOYMENT + b"\x00" + canonical_v1_bytes(payload))


def qa_possession_payload(record_core_sha256: str, challenge_nonce: str) -> bytes:
    return DOMAIN_QA_POSSESSION + b"\x00" + canonical_v1_bytes({"record_core_sha256": record_core_sha256, "challenge_nonce": challenge_nonce})


def owner_completion_payload(record_core: dict[str, Any], record_core_sha256: str, qa_possession: dict[str, Any]) -> bytes:
    return DOMAIN_QA_ENROLLMENT + b"\x00" + canonical_v1_bytes({"record_core": record_core, "record_core_sha256": record_core_sha256, "qa_possession": qa_possession})


REGISTRY_TOP_KEYS = {"record_type", "schema_version", "contract_id", "registry_id", "registry_version", "configured_at", "configured_by", "source_binding_digest", "entries", "never_public"}
REGISTRY_ENTRY_KEYS = {"anchor_id", "anchor_kind", "anchor_binding_digest", "allowed_actor_kind", "allowed_authorization_source", "qa_harness_ref", "backup_source_kind", "active_from", "active_until", "status", "never_public"}
ACTOR_SOURCES = {
    "STATE_ROOT_OWNER": {"REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY", "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP"},
    "AUTHORIZED_QA_HARNESS_OPERATOR": set(QA_SOURCES),
    "AUTHORIZED_BL03_MIGRATION_SOURCE": {"AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE"},
}
BACKUP_SOURCE_SOURCES = {
    "STATE_ROOT_OWNER": {"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP"},
    "AUTHORIZED_QA_HARNESS_OPERATOR": {"QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"},
    "AUTHORIZED_BL03_MIGRATION_SOURCE": {"AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE"},
}
BACKUP_SOURCE_KINDS_BY_ACTOR_SOURCE = {
    ("STATE_ROOT_OWNER", "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP"): {"OWNER_TRUSTED_DURABLE_BACKUP"},
    ("STATE_ROOT_OWNER", "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP"): {"OWNER_TRUSTED_DURABLE_BACKUP"},
    ("AUTHORIZED_QA_HARNESS_OPERATOR", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP"): {QA_BACKUP_KIND},
    ("AUTHORIZED_QA_HARNESS_OPERATOR", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"): {QA_BACKUP_KIND},
    ("AUTHORIZED_BL03_MIGRATION_SOURCE", "AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE"): {"AUTHORIZED_BL03_TRUSTED_BACKUP_SOURCE"},
}


def registry_observation_errors(observation: object, expected_class: str | None) -> list[str]:
    errors: list[str] = []
    if type(observation) is not dict:
        return ["REGISTRY_OBSERVATION_MISSING"]
    expected_role = "TEST_ONLY_FIXTURE_CONFIG_ROOT" if expected_class == "TEST_ONLY_FIXTURE" else "INDEPENDENT_CURRENT_USER_ACL_CONFIG_ROOT"
    if expected_class in {"TEST_ONLY_FIXTURE", "PRODUCTION_TRUST_BOUNDARY"} and observation.get("config_root_role") != expected_role:
        errors.append("REGISTRY_NOT_AT_INDEPENDENT_CONFIG_ROOT_OR_WRONG_CLASS")
    if observation.get("config_root_role") in {"STATE_ROOT", "UNKNOWN"}:
        errors.append("REGISTRY_IN_STATE_ROOT_OR_UNKNOWN_ROOT_FORBIDDEN")
    if observation.get("acl_current_user_only") is not True:
        errors.append("REGISTRY_WEAK_ACL")
    if observation.get("owner_is_current_principal") is not True:
        errors.append("REGISTRY_WRONG_OWNER")
    if observation.get("ads_count") != 0:
        errors.append("REGISTRY_ADS_FORBIDDEN")
    if observation.get("hardlink_count") != 1:
        errors.append("REGISTRY_HARDLINK_OR_LINK_COUNT_INVALID")
    if observation.get("reparse") is not False:
        errors.append("REGISTRY_REPARSE_FORBIDDEN")
    if observation.get("root_escape") is not False:
        errors.append("REGISTRY_ROOT_ESCAPE_FORBIDDEN")
    if observation.get("regular_file") is not True:
        errors.append("REGISTRY_NOT_REGULAR_FILE")
    if observation.get("pre_post_identity_match") is not True:
        errors.append("REGISTRY_PRE_POST_IDENTITY_MISMATCH")
    return sorted(set(errors))


def validate_registry_entry_struct(entry: object) -> list[str]:
    errors: list[str] = []
    if type(entry) is not dict or set(entry) != REGISTRY_ENTRY_KEYS:
        return ["REGISTRY_ENTRY_CLOSED_SCHEMA"]
    anchor_id = entry.get("anchor_id")
    if type(anchor_id) is not str or UUID4_RE.fullmatch(anchor_id) is None:
        errors.append("REGISTRY_ENTRY_ANCHOR_ID_INVALID")
    kind = entry.get("anchor_kind")
    if kind not in {"ISSUER", "BACKUP_SOURCE"}:
        errors.append("REGISTRY_ENTRY_ANCHOR_KIND_INVALID")
    digest = entry.get("anchor_binding_digest")
    if type(digest) is not str or HEX64_RE.fullmatch(digest) is None or digest == "0" * 64:
        errors.append("REGISTRY_ENTRY_BINDING_DIGEST_INVALID")
    actor = entry.get("allowed_actor_kind")
    if actor not in ACTOR_SOURCES:
        errors.append("REGISTRY_ENTRY_ACTOR_KIND_INVALID")
    source = entry.get("allowed_authorization_source")
    if source not in ALLOWED_SOURCES:
        errors.append("REGISTRY_ENTRY_AUTHORIZATION_SOURCE_INVALID")
    elif actor in ACTOR_SOURCES and source not in ACTOR_SOURCES[actor]:
        errors.append("REGISTRY_ENTRY_SOURCE_ACTOR_MISMATCH")
    qa_ref = entry.get("qa_harness_ref")
    if actor == "AUTHORIZED_QA_HARNESS_OPERATOR":
        if type(qa_ref) is not str or TASK_RE.fullmatch(qa_ref) is None:
            errors.append("REGISTRY_ENTRY_QA_TASK_REQUIRED_STRICT_TASK_HEX_8_32")
    elif qa_ref is not None:
        errors.append("REGISTRY_ENTRY_OWNER_OR_BL03_TASK_MUST_BE_NULL")
    backup_kind = entry.get("backup_source_kind")
    if backup_kind is not None and backup_kind not in ALLOWED_BACKUP_KINDS:
        errors.append("REGISTRY_ENTRY_BACKUP_SOURCE_KIND_INVALID")
    if kind == "ISSUER":
        if backup_kind is not None:
            errors.append("REGISTRY_ISSUER_MUST_NOT_HAVE_BACKUP_SOURCE_KIND")
    elif kind == "BACKUP_SOURCE":
        if backup_kind is None:
            errors.append("REGISTRY_BACKUP_SOURCE_REQUIRES_BACKUP_SOURCE_KIND")
        elif actor in ACTOR_SOURCES and source in BACKUP_SOURCE_SOURCES.get(actor, set()):
            if backup_kind not in BACKUP_SOURCE_KINDS_BY_ACTOR_SOURCE.get((actor, source), set()):
                errors.append("REGISTRY_BACKUP_SOURCE_KIND_SOURCE_MISMATCH")
        if actor in ACTOR_SOURCES and source not in BACKUP_SOURCE_SOURCES.get(actor, set()):
            errors.append("REGISTRY_BACKUP_SOURCE_AUTHORIZATION_SOURCE_INVALID")
    times_ok = True
    try:
        start = _micros(entry.get("active_from"))
        end = _micros(entry.get("active_until"))
        if not start < end:
            errors.append("REGISTRY_ENTRY_ACTIVE_WINDOW_NOT_INCREASING")
            times_ok = False
    except Exception:
        errors.append("REGISTRY_ENTRY_ACTIVE_WINDOW_TIME_INVALID")
        times_ok = False
    status = entry.get("status")
    if status not in {"ACTIVE", "RETIRED"}:
        errors.append("REGISTRY_ENTRY_STATUS_INVALID_NO_REVOKED_ENUM")
    if entry.get("never_public") is not True:
        errors.append("REGISTRY_ENTRY_NEVER_PUBLIC_REQUIRED")
    return sorted(set(errors))


def parse_and_validate_registry_raw(raw: bytes) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    if type(raw) is not bytes or len(raw) == 0 or len(raw) > 262144:
        return None, ["REGISTRY_RAW_BYTES_INVALID_LENGTH"]
    try:
        obj = _strict_json(raw)
    except Exception as exc:
        return None, ["REGISTRY_RAW_JSON_INVALID:" + type(exc).__name__]
    if type(obj) is not dict or set(obj) != REGISTRY_TOP_KEYS:
        return None, ["REGISTRY_TOP_LEVEL_CLOSED_SCHEMA"]
    try:
        if canonical_v1_bytes(obj) != raw:
            errors.append("REGISTRY_RAW_NOT_CANONICAL_V1_BYTES")
    except Exception:
        errors.append("REGISTRY_RAW_NOT_CANONICALIZABLE")
    if obj.get("record_type") != "configured_trust_anchor_registry":
        errors.append("REGISTRY_RECORD_TYPE_INVALID")
    if obj.get("schema_version") != "2.2" or obj.get("contract_id") != "adbflow-phase1-v2-hardened-r2":
        errors.append("REGISTRY_SCHEMA_OR_CONTRACT_ID_INVALID")
    if type(obj.get("registry_id")) is not str or UUID4_RE.fullmatch(obj["registry_id"]) is None:
        errors.append("REGISTRY_ID_INVALID")
    if obj.get("registry_version") != "r2":
        errors.append("REGISTRY_VERSION_INVALID")
    try:
        _micros(obj.get("configured_at"))
    except Exception:
        errors.append("REGISTRY_CONFIGURED_AT_INVALID_RFC3339")
    if obj.get("configured_by") not in {"STATE_ROOT_OWNER", "AUTHORIZED_QA_HARNESS_OPERATOR"}:
        errors.append("REGISTRY_CONFIGURED_BY_INVALID")
    src = obj.get("source_binding_digest")
    if type(src) is not str or HEX64_RE.fullmatch(src) is None or src == "0" * 64:
        errors.append("REGISTRY_SOURCE_BINDING_DIGEST_INVALID")
    if obj.get("never_public") is not True:
        errors.append("REGISTRY_NEVER_PUBLIC_REQUIRED")
    entries = obj.get("entries")
    if type(entries) is not list or len(entries) < 1 or len(entries) > 128:
        errors.append("REGISTRY_ENTRIES_LIST_INVALID")
        return obj, sorted(set(errors))
    ids: set[str] = set()
    active_shapes: set[tuple[Any, ...]] = set()
    for entry in entries:
        errors.extend(validate_registry_entry_struct(entry))
        if type(entry) is not dict:
            continue
        aid = entry.get("anchor_id")
        if aid in ids:
            errors.append("REGISTRY_DUPLICATE_ANCHOR_ID")
        if type(aid) is str:
            ids.add(aid)
        if entry.get("status") == "ACTIVE":
            shape = (entry.get("anchor_kind"), entry.get("allowed_actor_kind"), entry.get("allowed_authorization_source"), entry.get("backup_source_kind"))
            if shape in active_shapes:
                errors.append("REGISTRY_MULTIPLE_ACTIVE_ANCHORS_SAME_ROLE_SOURCE_KIND")
            active_shapes.add(shape)
    return obj, sorted(set(errors))


def validate_registry_generation(addendum: dict[str, Any], *, now: str | None = None) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    gen = addendum.get("registry_generation") if type(addendum.get("registry_generation")) is dict else {}
    cls = addendum.get("enrollment_class")
    try:
        raw = base64.b64decode(str(gen.get("registry_raw_base64", "")), validate=True)
    except Exception:
        return None, ["REGISTRY_RAW_BASE64_INVALID"]
    registry, raw_errors = parse_and_validate_registry_raw(raw)
    errors.extend(raw_errors)
    if registry is None:
        return None, sorted(set(errors))
    if gen.get("registry_class") != cls:
        errors.append("REGISTRY_GENERATION_CLASS_MISMATCH")
    expected_root_mode = "TEST_ONLY_FIXTURE_CONFIG_ROOT" if cls == "TEST_ONLY_FIXTURE" else "INDEPENDENT_ACL_PROTECTED_CONFIG_ROOT"
    if gen.get("root_mode") != expected_root_mode:
        errors.append("REGISTRY_ROOT_MODE_MISMATCH_ENROLLMENT_CLASS")
    cfg = gen.get("config_root")
    if type(cfg) is not str or not cfg:
        errors.append("REGISTRY_CONFIG_ROOT_MISSING")
    if cls == "TEST_ONLY_FIXTURE" and (type(cfg) is not str or "TEST_ONLY" not in cfg):
        errors.append("TEST_ONLY_CONFIG_ROOT_MARKER_REQUIRED")
    if cls == "PRODUCTION_TRUST_BOUNDARY" and type(cfg) is str and "TEST_ONLY" in cfg:
        errors.append("TEST_ONLY_CONFIG_ROOT_FORBIDDEN_IN_PRODUCTION")
    if gen.get("relative_path") != "trust-anchors.registry.json":
        errors.append("REGISTRY_RELATIVE_PATH_INVALID")
    if gen.get("registry_id") != registry.get("registry_id"):
        errors.append("REGISTRY_ID_DISAGREES_WITH_RAW_REGISTRY")
    if gen.get("registry_byte_length") != len(raw):
        errors.append("REGISTRY_RAW_LENGTH_MISMATCH")
    if gen.get("registry_sha256") != _sha256(raw):
        errors.append("REGISTRY_RAW_SHA256_MISMATCH")
    if registry.get("configured_by") != "STATE_ROOT_OWNER":
        errors.append("REGISTRY_MUST_BE_CONFIGURED_BY_OWNER_TRUST_ADMIN_STATE_ROOT_OWNER")
    # source binding formula
    ta_key = addendum.get("trust_admin_key_id")
    signed_prov = gen.get("signed_provisioning_record_sha256")
    if type(ta_key) is str and type(registry.get("registry_id")) is str and type(signed_prov) is str and HEX64_RE.fullmatch(signed_prov):
        expected_src = compute_source_binding_digest(registry_id=registry["registry_id"], trust_admin_key_id=ta_key, signed_provisioning_record_sha256=signed_prov)
        if registry.get("source_binding_digest") != expected_src or gen.get("source_binding_digest") != expected_src:
            errors.append("REGISTRY_SOURCE_BINDING_DIGEST_MISMATCH")
    else:
        errors.append("REGISTRY_SOURCE_BINDING_INPUTS_INVALID")
    errors.extend(registry_observation_errors(gen.get("registry_observation"), cls if cls in {"TEST_ONLY_FIXTURE", "PRODUCTION_TRUST_BOUNDARY"} else None))
    # pinned anchor roles and windows
    pinned = gen.get("pinned_anchor_ids") if type(gen.get("pinned_anchor_ids")) is dict else {}
    entries_by_id = {e.get("anchor_id"): e for e in registry.get("entries", []) if type(e) is dict}
    actor_digest = addendum.get("actor_binding_digest")
    backup_digest = (addendum.get("backup_source_binding") or {}).get("backup_source_binding_digest") if type(addendum.get("backup_source_binding")) is dict else None
    task = addendum.get("task_anchor")
    af = addendum.get("active_from"); au = addendum.get("active_until")
    try:
        af_us, au_us = _micros(af), _micros(au)
        now_us = _micros(now if now is not None else addendum.get("recorded_at"))
    except Exception:
        af_us = au_us = now_us = None
        errors.append("ADDENDUM_WINDOW_TIME_INVALID")

    def check_pinned(key: str, *, kind: str, actor: str, source: str, qa_ref: str | None, backup_kind: str | None, digest: str | None, status: str = "ACTIVE") -> None:
        aid = pinned.get(key)
        entry = entries_by_id.get(aid)
        if type(aid) is not str or UUID4_RE.fullmatch(aid) is None or entry is None:
            errors.append("PINNED_ANCHOR_MISSING:" + key)
            return
        if entry.get("anchor_kind") != kind or entry.get("allowed_actor_kind") != actor or entry.get("allowed_authorization_source") != source or entry.get("qa_harness_ref") != qa_ref or entry.get("backup_source_kind") != backup_kind or entry.get("status") != status:
            errors.append("PINNED_ANCHOR_ROLE_SOURCE_TASK_STATUS_MISMATCH:" + key)
        if digest is not None and entry.get("anchor_binding_digest") != digest:
            errors.append("PINNED_ANCHOR_BINDING_DIGEST_MISMATCH:" + key)
        if status == "ACTIVE":
            try:
                eaf, eau = _micros(entry.get("active_from")), _micros(entry.get("active_until"))
                if af_us is not None and au_us is not None:
                    if eaf > af_us or eau < au_us:
                        errors.append("PINNED_ANCHOR_WINDOW_DOES_NOT_COVER_ENROLLMENT_WINDOW:" + key)
                    if now_us is not None and not (eaf <= now_us < eau):
                        errors.append("PINNED_ANCHOR_NOT_ACTIVE_AT_NOW:" + key)
            except Exception:
                errors.append("PINNED_ANCHOR_WINDOW_INVALID:" + key)

    check_pinned("owner_issuer_anchor_id", kind="ISSUER", actor="STATE_ROOT_OWNER", source="REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", qa_ref=None, backup_kind=None, digest=None)
    check_pinned("qa_ordinary_issuer_anchor_id", kind="ISSUER", actor="AUTHORIZED_QA_HARNESS_OPERATOR", source="QA_TASK_OPERATOR_AUTHORIZED_HARNESS", qa_ref=task, backup_kind=None, digest=actor_digest)
    # accept backup issuer as either BACKUP or DURABLE_BACKUP source; fixture uses DURABLE_BACKUP
    b_aid = pinned.get("qa_backup_issuer_anchor_id"); b_entry = entries_by_id.get(b_aid) if type(b_aid) is str else None
    if b_entry is None:
        errors.append("PINNED_ANCHOR_MISSING:qa_backup_issuer_anchor_id")
    elif b_entry.get("anchor_kind") != "ISSUER" or b_entry.get("allowed_actor_kind") != "AUTHORIZED_QA_HARNESS_OPERATOR" or b_entry.get("allowed_authorization_source") not in {"QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"} or b_entry.get("qa_harness_ref") != task or b_entry.get("backup_source_kind") is not None or b_entry.get("status") != "ACTIVE" or b_entry.get("anchor_binding_digest") != actor_digest:
        errors.append("PINNED_ANCHOR_ROLE_SOURCE_TASK_STATUS_MISMATCH:qa_backup_issuer_anchor_id")
    else:
        try:
            eaf, eau = _micros(b_entry.get("active_from")), _micros(b_entry.get("active_until"))
            if af_us is not None and au_us is not None and (eaf > af_us or eau < au_us):
                errors.append("PINNED_ANCHOR_WINDOW_DOES_NOT_COVER_ENROLLMENT_WINDOW:qa_backup_issuer_anchor_id")
        except Exception:
            errors.append("PINNED_ANCHOR_WINDOW_INVALID:qa_backup_issuer_anchor_id")
    bs_aid = pinned.get("qa_backup_source_anchor_id"); bs_entry = entries_by_id.get(bs_aid) if type(bs_aid) is str else None
    if bs_entry is None:
        errors.append("PINNED_ANCHOR_MISSING:qa_backup_source_anchor_id")
    elif bs_entry.get("anchor_kind") != "BACKUP_SOURCE" or bs_entry.get("allowed_actor_kind") != "AUTHORIZED_QA_HARNESS_OPERATOR" or bs_entry.get("allowed_authorization_source") not in {"QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"} or bs_entry.get("qa_harness_ref") != task or bs_entry.get("backup_source_kind") != QA_BACKUP_KIND or bs_entry.get("status") != "ACTIVE" or bs_entry.get("anchor_binding_digest") != backup_digest:
        errors.append("PINNED_ANCHOR_ROLE_SOURCE_TASK_STATUS_MISMATCH:qa_backup_source_anchor_id")
    else:
        try:
            eaf, eau = _micros(bs_entry.get("active_from")), _micros(bs_entry.get("active_until"))
            if af_us is not None and au_us is not None and (eaf > af_us or eau < au_us):
                errors.append("PINNED_ANCHOR_WINDOW_DOES_NOT_COVER_ENROLLMENT_WINDOW:qa_backup_source_anchor_id")
        except Exception:
            errors.append("PINNED_ANCHOR_WINDOW_INVALID:qa_backup_source_anchor_id")
    retired_ids = pinned.get("retired_audit_anchor_ids") if type(pinned.get("retired_audit_anchor_ids")) is list else []
    for aid in retired_ids:
        ent = entries_by_id.get(aid)
        if ent is None or ent.get("status") != "RETIRED":
            errors.append("RETIRED_AUDIT_ANCHOR_INVALID:" + str(aid))
    # issuer/source and principal/key separation
    backup = addendum.get("backup_source_binding") if type(addendum.get("backup_source_binding")) is dict else {}
    ids = [pinned.get(k) for k in ("owner_issuer_anchor_id", "qa_ordinary_issuer_anchor_id", "qa_backup_issuer_anchor_id", "qa_backup_source_anchor_id")]
    if len([x for x in ids if type(x) is str]) != 4 or len(set(ids)) != 4:
        errors.append("PINNED_ANCHOR_IDS_NOT_DISTINCT")
    if backup_digest == actor_digest:
        errors.append("ISSUER_AND_BACKUP_SOURCE_SELF_PROOF_DIGEST_EQUAL")
    if backup.get("source_principal_id") == addendum.get("actor_binding_tuple", {}).get("os_principal_id"):
        errors.append("BACKUP_SOURCE_PRINCIPAL_MUST_DIFFER_FROM_QA_PRINCIPAL")
    if backup.get("source_key_id") == addendum.get("credential_key_id"):
        errors.append("BACKUP_SOURCE_KEY_MUST_DIFFER_FROM_QA_KEY")
    if backup.get("backup_source_kind") != QA_BACKUP_KIND:
        errors.append("BACKUP_SOURCE_KIND_INVALID")
    return registry, sorted(set(errors))


def build_identity_from_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    candidate = manifest.get("candidate") if type(manifest.get("candidate")) is dict else {}
    archives = manifest.get("archives") if type(manifest.get("archives")) is dict else {}
    abi = manifest.get("runtime_abi") if type(manifest.get("runtime_abi")) is dict else {}
    archive_set = {}
    for key in ("raw_tar", "prefixed_tar", "git_zip"):
        item = archives.get(key) if type(archives.get(key)) is dict else {}
        archive_set[key] = {"format": item.get("format"), "bytes": item.get("bytes"), "sha256": item.get("sha256"), "prefix": item.get("prefix"), "git_archive_commit": item.get("git_archive_commit")}
    wheel = abi.get("wheel_or_package_inventory") if type(abi.get("wheel_or_package_inventory")) is list else []
    return {
        "candidate_commit": candidate.get("commit"), "candidate_tree": candidate.get("tree"),
        "wheel_or_package_inventory_sha256": _sha256(canonical_v1_bytes(wheel)),
        "archive_set_digest": _sha256(canonical_v1_bytes(archive_set)),
        "raw_tar_sha256": (archives.get("raw_tar") or {}).get("sha256") if type(archives.get("raw_tar")) is dict else None,
        "prefixed_tar_sha256": (archives.get("prefixed_tar") or {}).get("sha256") if type(archives.get("prefixed_tar")) is dict else None,
        "git_zip_sha256": (archives.get("git_zip") or {}).get("sha256") if type(archives.get("git_zip")) is dict else None,
    }


def compute_final_manifest_core_sha256(manifest: dict[str, Any]) -> str:
    clone = json.loads(json.dumps(manifest))
    ref = clone.get("stage2_actor_enrollment_ref")
    if type(ref) is dict:
        ref["addendum_sha256"] = None
    return _sha256(canonical_v1_bytes(clone))


def validate_compiled_pin(addendum: dict[str, Any], registry_raw: bytes, registry: dict[str, Any] | None, manifest: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    gen = addendum.get("registry_generation") if type(addendum.get("registry_generation")) is dict else {}
    pin = addendum.get("compiled_pin") if type(addendum.get("compiled_pin")) is dict else {}
    fields = pin.get("pin_fields") if type(pin.get("pin_fields")) is dict else {}
    fbi = addendum.get("final_build_identity") if type(addendum.get("final_build_identity")) is dict else {}
    raw_sha = _sha256(registry_raw)
    if fields.get("registry_id") != gen.get("registry_id") or fields.get("registry_id") != (registry or {}).get("registry_id"):
        errors.append("COMPILED_PIN_REGISTRY_ID_MISMATCH")
    if fields.get("registry_sha256") != raw_sha or gen.get("registry_sha256") != raw_sha:
        errors.append("COMPILED_PIN_REGISTRY_RAW_SHA256_MISMATCH")
    if fields.get("config_root") != gen.get("config_root"):
        errors.append("COMPILED_PIN_CONFIG_ROOT_MISMATCH")
    if fields.get("relative_path") != "trust-anchors.registry.json":
        errors.append("COMPILED_PIN_RELATIVE_PATH_INVALID")
    expected_dep = compute_deployment_binding_digest(config_root=str(fields.get("config_root", "")), relative_path=str(fields.get("relative_path", "")), registry_id=str(fields.get("registry_id", "")), registry_sha256=str(fields.get("registry_sha256", "")))
    if fields.get("deployment_binding_digest") != expected_dep:
        errors.append("COMPILED_PIN_DEPLOYMENT_BINDING_DIGEST_MISMATCH")
    if pin.get("registry_byte_length") != len(registry_raw):
        errors.append("COMPILED_PIN_REGISTRY_BYTE_LENGTH_MISMATCH")
    try:
        pin_raw = base64.b64decode(str(pin.get("pin_raw_base64", "")), validate=True)
    except Exception:
        errors.append("COMPILED_PIN_RAW_BASE64_INVALID"); pin_raw = b""
    if pin_raw and pin_raw != canonical_v1_bytes(fields):
        errors.append("COMPILED_PIN_RAW_NOT_CANONICAL_FIVE_FIELDS")
    pin_sha = _sha256(pin_raw) if pin_raw else ""
    if pin.get("pin_sha256") != pin_sha or addendum.get("compiled_pin_sha256") != pin_sha:
        errors.append("COMPILED_PIN_SHA256_MISMATCH")
    if type(fields.get("deployment_binding_digest")) is str and fields.get("deployment_binding_digest") == "0" * 64:
        errors.append("COMPILED_PIN_ZERO_DIGEST")
    inj = pin.get("pin_injection") if type(pin.get("pin_injection")) is dict else {}
    if inj.get("final_commit") != fbi.get("candidate_commit") or inj.get("final_tree") != fbi.get("candidate_tree"):
        errors.append("COMPILED_PIN_FINAL_COMMIT_TREE_MISMATCH")
    for key in ("wheel_or_package_inventory_sha256", "archive_set_digest", "raw_tar_sha256", "prefixed_tar_sha256", "git_zip_sha256"):
        if inj.get(key) != fbi.get(key):
            errors.append("COMPILED_PIN_FINAL_BUILD_IDENTITY_MISMATCH:" + key)
    for key in ("source_member_sha256", "wheel_member_sha256", "raw_tar_member_sha256", "prefixed_tar_member_sha256", "zip_member_sha256"):
        if inj.get(key) != pin_sha:
            errors.append("COMPILED_PIN_MEMBER_HASH_MUST_EQUAL_CANONICAL_PIN_SHA256:" + key)
    binding = addendum.get("final_manifest_binding") if type(addendum.get("final_manifest_binding")) is dict else {}
    if inj.get("manifest_core_sha256") != binding.get("manifest_core_sha256"):
        errors.append("COMPILED_PIN_MANIFEST_CORE_MISMATCH")
    if manifest is not None:
        if build_identity_from_manifest(manifest) != fbi:
            errors.append("POST_STAGE2_IDENTITY_CHANGED_REQUIRES_NEW_FINAL_BUILD_AND_ADDENDUM")
        if compute_final_manifest_core_sha256(manifest) != binding.get("manifest_core_sha256"):
            errors.append("POST_STAGE2_MANIFEST_CHANGED_REQUIRES_NEW_FINAL_BUILD_AND_ADDENDUM")
    return sorted(set(errors))


def validate_actor_enrollment_addendum(
    addendum: object,
    addendum_sha256: str | None = None,
    *,
    now: str | None = None,
    used_challenges: set[str] | frozenset[str] = frozenset(),
    allow_test_only: bool = False,
    manifest: dict[str, Any] | None = None,
) -> list[str]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = [f"SCHEMA:{code}" for code, _ in oracle.schema_errors(addendum, schema, schema)]
    if type(addendum) is not dict:
        return sorted(set(errors))
    if addendum_sha256 is not None and (type(addendum_sha256) is not str or HEX64_RE.fullmatch(addendum_sha256) is None):
        errors.append("ADDENDUM_SHA256_ARGUMENT_INVALID")
    joint = addendum.get("joint_addendum") if type(addendum.get("joint_addendum")) is dict else {}
    if joint.get("addendum_id") != JOINT_ADDENDUM_ID or joint.get("source_report_sha256") != REPORT_SHA256 or joint.get("ratified") is not True:
        errors.append("JOINT_ADDENDUM_V1_RATIFICATION_BINDING_INVALID")
    cls = addendum.get("enrollment_class")
    test_only = addendum.get("test_only")
    prod_eligible = addendum.get("production_eligible")
    fixture = addendum.get("fixture_id")
    proof = addendum.get("enrollment_proof") if type(addendum.get("enrollment_proof")) is dict else {}
    gen = addendum.get("registry_generation") if type(addendum.get("registry_generation")) is dict else {}
    if cls == "TEST_ONLY_FIXTURE":
        if not allow_test_only:
            errors.append("TEST_ONLY_FIXTURE_NOT_PRODUCTION_ELIGIBLE")
        if addendum.get("status") != "TEST_ONLY_FIXTURE" or test_only is not True or prod_eligible is not False:
            errors.append("TEST_ONLY_FIXTURE_FLAGS_OR_STATUS_INVALID")
        if type(fixture) is not str or not fixture.startswith("TEST_ONLY_"):
            errors.append("TEST_ONLY_FIXTURE_ID_REQUIRED")
        if proof.get("verifier_scope") != "QA_ORACLE_TEST_ONLY" or gen.get("registry_class") != "TEST_ONLY_FIXTURE":
            errors.append("TEST_ONLY_VERIFIER_OR_REGISTRY_CLASS_INVALID")
        if addendum.get("production_attestation") is not None:
            errors.append("TEST_ONLY_FIXTURE_MUST_NOT_CARRY_PRODUCTION_ATTESTATION")
    elif cls == "PRODUCTION_TRUST_BOUNDARY":
        if addendum.get("status") != "RATIFIED_AT_PROTECTED_TRUST_BOUNDARY" or test_only is not False or prod_eligible is not True or fixture is not None:
            errors.append("PRODUCTION_ENROLLMENT_FLAGS_OR_STATUS_INVALID")
        if proof.get("verifier_scope") != "PRODUCTION_PROTECTED_TRUST_ADMIN" or gen.get("registry_class") != "PRODUCTION_TRUST_BOUNDARY":
            errors.append("PRODUCTION_VERIFIER_OR_REGISTRY_CLASS_INVALID")
        att = addendum.get("production_attestation")
        if type(att) is not dict or att.get("attestation_kind") != "EXTERNAL_PROTECTED_TRUST_ADMIN_VERIFIER" or any(att.get(k) is not True for k in ("real_os_principal_verified", "dedicated_principal_sid_verified", "non_exportable_key_verified", "config_root_acl_verified", "challenge_single_use_verified", "trust_admin_identity_distinct_from_qa_verified", "trust_admin_key_is_independent_nonexportable_protected_service", "registry_all_siblings_closed_schema_verified")) or type(att.get("attestation_raw_sha256")) is not str or HEX64_RE.fullmatch(att["attestation_raw_sha256"]) is None:
            errors.append("PRODUCTION_EXTERNAL_PROTECTED_VERIFIER_ATTESTATION_REQUIRED")
        if isinstance(gen.get("config_root"), str) and "TEST_ONLY" in gen["config_root"]:
            errors.append("TEST_ONLY_MARKER_IN_PRODUCTION_ENROLLMENT")
    else:
        errors.append("ENROLLMENT_CLASS_INVALID")
    # keys
    admin_key = _parse_public_key_b64(addendum.get("trust_admin_public_key_spki_base64"))
    qa_key = _parse_public_key_b64(addendum.get("credential_public_key_spki_base64"))
    if admin_key is None or _key_id(admin_key) != addendum.get("trust_admin_key_id"):
        errors.append("TRUST_ADMIN_SPKI_KEY_ID_INVALID")
    if qa_key is None or _key_id(qa_key) != addendum.get("credential_key_id"):
        errors.append("QA_CREDENTIAL_SPKI_KEY_ID_INVALID")
    backup = addendum.get("backup_source_binding") if type(addendum.get("backup_source_binding")) is dict else {}
    backup_key = _parse_public_key_b64(backup.get("source_public_key_spki_base64"))
    if backup_key is None or _key_id(backup_key) != backup.get("source_key_id"):
        errors.append("BACKUP_SOURCE_SPKI_KEY_ID_INVALID")
    key_ids = [addendum.get("trust_admin_key_id"), addendum.get("credential_key_id"), backup.get("source_key_id")]
    if len({key for key in key_ids if type(key) is str}) < 3:
        errors.append("TRUST_ADMIN_QA_AND_BACKUP_KEYS_MUST_BE_DISTINCT")
    if admin_key is not None and qa_key is not None and _spki_der(admin_key) == _spki_der(qa_key):
        errors.append("TRUST_ADMIN_AND_QA_CREDENTIAL_KEY_MUST_DIFFER")
    if admin_key is not None and backup_key is not None and _spki_der(admin_key) == _spki_der(backup_key):
        errors.append("TRUST_ADMIN_AND_BACKUP_SOURCE_KEY_MUST_DIFFER")
    # tuple v2
    tup = addendum.get("actor_binding_tuple") if type(addendum.get("actor_binding_tuple")) is dict else {}
    if not tuple_shape_valid(tup):
        errors.append("ACTOR_BINDING_V2_TUPLE_INVALID")
    else:
        try:
            csha, adig = compute_actor_binding_digest(tup)
            if addendum.get("actor_binding_tuple_canonical_sha256") != csha:
                errors.append("ACTOR_BINDING_V2_CANONICAL_SHA256_MISMATCH")
            if addendum.get("actor_binding_digest") != adig:
                errors.append("ACTOR_BINDING_V2_DIGEST_MISMATCH")
        except Exception:
            errors.append("ACTOR_BINDING_V2_COMPUTE_FAILED")
    if addendum.get("task_anchor") != tup.get("qa_harness_ref") or addendum.get("credential_key_id") != tup.get("credential_key_id"):
        errors.append("TASK_OR_CREDENTIAL_KEY_DISAGREES_WITH_V2_TUPLE")
    # backup source binding
    if type(backup.get("source_principal_id")) is not str or SID_RE.fullmatch(backup["source_principal_id"]) is None:
        errors.append("BACKUP_SOURCE_PRINCIPAL_INVALID")
    if not HEX64_RE.fullmatch(str(backup.get("source_key_id", ""))):
        errors.append("BACKUP_SOURCE_KEY_ID_INVALID")
    try:
        bdig = compute_backup_source_binding_digest(enrollment_id=str(tup.get("enrollment_id", "")), actor_binding_digest=str(addendum.get("actor_binding_digest", "")), source_principal_id=str(backup.get("source_principal_id", "")), source_key_id=str(backup.get("source_key_id", "")), backup_source_kind=str(backup.get("backup_source_kind", "")))
        if backup.get("backup_source_binding_digest") != bdig:
            errors.append("BACKUP_SOURCE_BINDING_DIGEST_MISMATCH")
    except Exception:
        errors.append("BACKUP_SOURCE_BINDING_DIGEST_COMPUTE_FAILED")
    if backup.get("source_principal_id") == tup.get("os_principal_id"):
        errors.append("BACKUP_SOURCE_PRINCIPAL_MUST_DIFFER_FROM_QA_PRINCIPAL")
    if backup.get("source_key_id") == tup.get("credential_key_id"):
        errors.append("BACKUP_SOURCE_KEY_MUST_DIFFER_FROM_QA_KEY")
    # record core and signatures
    core = proof.get("record_core") if type(proof.get("record_core")) is dict else {}
    if type(core) is not dict or not core:
        errors.append("ENROLLMENT_PROOF_RECORD_CORE_MISSING")
    else:
        try:
            core_sha = _sha256(canonical_v1_bytes(core))
            if proof.get("record_core_sha256") != core_sha:
                errors.append("ENROLLMENT_RECORD_CORE_SHA256_MISMATCH")
        except Exception:
            errors.append("ENROLLMENT_RECORD_CORE_CANONICALIZATION_FAILED"); core_sha = ""
        expected_core = {
            "kind": "qa_actor_enrollment", "schema_version": "1.1",
            "enrollment_id": tup.get("enrollment_id"), "qa_harness_ref": tup.get("qa_harness_ref"),
            "os_principal_id": tup.get("os_principal_id"), "credential_key_id": addendum.get("credential_key_id"),
            "actor_binding_digest": addendum.get("actor_binding_digest"), "registry_id": gen.get("registry_id"),
            "registry_generation": gen.get("registry_generation"), "active_from": addendum.get("active_from"),
            "active_until": addendum.get("active_until"), "task_lease_active_until": addendum.get("task_lease_active_until"),
            "qa_roles": addendum.get("qa_roles"), "allowed_sources": addendum.get("allowed_sources"),
            "trust_admin_key_id": addendum.get("trust_admin_key_id"), "created_at": addendum.get("recorded_at"),
            "registry_raw_sha256": gen.get("registry_sha256"), "signed_provisioning_record_sha256": gen.get("signed_provisioning_record_sha256"),
            "source_binding_digest": gen.get("source_binding_digest"),
        }
        if core != expected_core:
            errors.append("ENROLLMENT_RECORD_CORE_DISAGREES_WITH_ADDENDUM_TUPLE")
        qp = proof.get("qa_possession") if type(proof.get("qa_possession")) is dict else {}
        if qp.get("record_core_sha256") != core_sha or qp.get("credential_key_id") != addendum.get("credential_key_id") or qp.get("domain") != "adbflow.trust.qa_enrollment_possession.v1" or qp.get("signature_algorithm") != "ECDSA_P256_SHA256_DER":
            errors.append("QA_POSSESSION_METADATA_MISMATCH")
        else:
            nonce = qp.get("challenge_nonce")
            if type(nonce) is not str or HEX64_RE.fullmatch(nonce) is None:
                errors.append("QA_CHALLENGE_NONCE_INVALID")
            if nonce in used_challenges:
                errors.append("QA_CHALLENGE_NONCE_REPLAYED")
            if qa_key is None or not _verify(qa_key, qa_possession_payload(core_sha, str(nonce)), qp.get("signature_hex")):
                errors.append("QA_POSSESSION_SIGNATURE_INVALID")
        osig = proof.get("owner_completion_signature") if type(proof.get("owner_completion_signature")) is dict else {}
        if osig.get("domain") != "adbflow.trust.qa_enrollment.v1" or osig.get("signature_algorithm") != "ECDSA_P256_SHA256_DER" or osig.get("trust_admin_key_id") != addendum.get("trust_admin_key_id"):
            errors.append("OWNER_COMPLETION_SIGNATURE_METADATA_MISMATCH")
        else:
            try:
                owner_payload = owner_completion_payload(core, core_sha, qp)
                if osig.get("owner_signed_payload_sha256") != _sha256(owner_payload):
                    errors.append("OWNER_COMPLETION_PAYLOAD_SHA256_MISMATCH")
                if admin_key is None or not _verify(admin_key, owner_payload, osig.get("signature_hex")):
                    errors.append("OWNER_COMPLETION_SIGNATURE_INVALID")
            except Exception:
                errors.append("OWNER_COMPLETION_SIGNATURE_COMPUTE_FAILED")
    # times
    now_text = now
    if now_text is None:
        if addendum.get("enrollment_class") == "TEST_ONLY_FIXTURE" and allow_test_only:
            now_text = addendum.get("recorded_at")
        else:
            now_text = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    try:
        af, au, lease = _micros(addendum.get("active_from")), _micros(addendum.get("active_until")), _micros(addendum.get("task_lease_active_until"))
        rec = _micros(addendum.get("recorded_at"))
        now_us = _micros(now_text)
        if not af < au:
            errors.append("ACTIVE_WINDOW_NOT_INCREASING")
        if au > lease:
            errors.append("ACTIVE_WINDOW_EXCEEDS_TASK_LEASE")
        if not (af <= rec < au):
            errors.append("RECORDED_AT_OUTSIDE_ACTIVE_WINDOW")
        if now_us == au or now_us < af or now_us >= au:
            errors.append("NOW_OUTSIDE_HALF_OPEN_ACTIVE_WINDOW")
    except Exception:
        errors.append("ADDENDUM_WINDOW_TIME_INVALID")
    # registry + pin
    registry, reg_errors = validate_registry_generation(addendum, now=now_text)
    errors.extend(reg_errors)
    registry_raw = b""
    try:
        registry_raw = base64.b64decode(str(gen.get("registry_raw_base64", "")), validate=True)
    except Exception:
        pass
    if registry_raw:
        errors.extend(validate_compiled_pin(addendum, registry_raw, registry, manifest=manifest))
    # revocation policy hash
    policy = addendum.get("revocation_rotation_policy") if type(addendum.get("revocation_rotation_policy")) is dict else {}
    if policy:
        claimed = policy.get("policy_sha256")
        body = {k: v for k, v in policy.items() if k != "policy_sha256"}
        if claimed != _sha256(canonical_v1_bytes(body)):
            errors.append("REVOCATION_ROTATION_POLICY_SHA256_MISMATCH")
    # role/source exact lists
    if addendum.get("qa_roles") != QA_ROLES or addendum.get("allowed_sources") != QA_SOURCES:
        errors.append("QA_ROLES_OR_ALLOWED_SOURCES_NOT_EXACT")
    return sorted(set(errors))


def _test_only_policy_hash(policy: dict[str, Any]) -> str:
    body = {k: v for k, v in policy.items() if k != "policy_sha256"}
    return _sha256(canonical_v1_bytes(body))


def make_test_only_fixture(
    *,
    fixture_id: str = "TEST_ONLY_QA_ITEM253_V1",
    registry_generation: int = 1,
    enrollment_id: str = "25300000-0000-4000-8000-000000000001",
    registry_id: str = "25300000-0000-4000-8000-000000000101",
    qa_harness_ref: str = "task_253a0f1e2d3c4b5a",
    owner_scalar: int = 0x253001,
    qa_scalar: int = 0x253002,
    backup_scalar: int = 0x253003,
    task_lease_active_until: str = TEST_ONLY_TASK_LEASE_UNTIL,
    active_from: str = TEST_ONLY_ACTIVE_FROM,
    active_until: str = TEST_ONLY_ACTIVE_UNTIL,
    retired_anchor_id: str | None = "25300000-0000-4000-8000-000000000205",
    generation_prefix: int = 1,
) -> dict[str, Any]:
    owner_priv = _derive_test_key(owner_scalar); qa_priv = _derive_test_key(qa_scalar); backup_priv = _derive_test_key(backup_scalar)
    owner_pub, qa_pub, backup_pub = owner_priv.public_key(), qa_priv.public_key(), backup_priv.public_key()
    trust_admin_key_id, credential_key_id, source_key_id = _key_id(owner_pub), _key_id(qa_pub), _key_id(backup_pub)
    qa_sid = f"S-1-5-21-2530000000-2530000001-2530000002-{2530001 + generation_prefix}"
    backup_sid = f"S-1-5-21-2530000000-2530000001-2530000002-{2530201 + generation_prefix}"
    config_root = f"TEST_ONLY_CONFIG_ROOT/{fixture_id}"
    recorded_at = "2026-12-30T10:30:00.000000Z"
    tuple_obj = actor_binding_tuple(enrollment_id=enrollment_id, qa_harness_ref=qa_harness_ref, os_principal_id=qa_sid, credential_key_id=credential_key_id)
    tuple_sha, actor_digest = compute_actor_binding_digest(tuple_obj)
    backup_digest = compute_backup_source_binding_digest(enrollment_id=enrollment_id, actor_binding_digest=actor_digest, source_principal_id=backup_sid, source_key_id=source_key_id, backup_source_kind=QA_BACKUP_KIND)
    anchor_ids = {
        "owner_issuer_anchor_id": f"25300000-0000-4000-8000-{generation_prefix:012d}" if False else ("25300000-0000-4000-8000-000000000201" if generation_prefix == 1 else f"25300000-0000-4000-8000-{generation_prefix:03d}000000201"),
        "qa_ordinary_issuer_anchor_id": "25300000-0000-4000-8000-000000000202" if generation_prefix == 1 else f"25300000-0000-4000-8000-{generation_prefix:03d}000000202",
        "qa_backup_issuer_anchor_id": "25300000-0000-4000-8000-000000000203" if generation_prefix == 1 else f"25300000-0000-4000-8000-{generation_prefix:03d}000000203",
        "qa_backup_source_anchor_id": "25300000-0000-4000-8000-000000000204" if generation_prefix == 1 else f"25300000-0000-4000-8000-{generation_prefix:03d}000000204",
    }
    if generation_prefix == 1:
        anchor_ids = {
            "owner_issuer_anchor_id": "25300000-0000-4000-8000-000000000201",
            "qa_ordinary_issuer_anchor_id": "25300000-0000-4000-8000-000000000202",
            "qa_backup_issuer_anchor_id": "25300000-0000-4000-8000-000000000203",
            "qa_backup_source_anchor_id": "25300000-0000-4000-8000-000000000204",
        }
    owner_anchor_digest = _sha256(b"TEST_ONLY_OWNER_ISSUER_ANCHOR\x00" + trust_admin_key_id.encode() + b"\x00" + enrollment_id.encode())
    retired_digest = _sha256(b"TEST_ONLY_RETIRED_AUDIT_ANCHOR\x00" + str(retired_anchor_id).encode())
    entries: list[dict[str, Any]] = [
        {"anchor_id": anchor_ids["owner_issuer_anchor_id"], "anchor_kind": "ISSUER", "anchor_binding_digest": owner_anchor_digest, "allowed_actor_kind": "STATE_ROOT_OWNER", "allowed_authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "qa_harness_ref": None, "backup_source_kind": None, "active_from": active_from, "active_until": active_until, "status": "ACTIVE", "never_public": True},
        {"anchor_id": anchor_ids["qa_ordinary_issuer_anchor_id"], "anchor_kind": "ISSUER", "anchor_binding_digest": actor_digest, "allowed_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "allowed_authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS", "qa_harness_ref": qa_harness_ref, "backup_source_kind": None, "active_from": active_from, "active_until": active_until, "status": "ACTIVE", "never_public": True},
        {"anchor_id": anchor_ids["qa_backup_issuer_anchor_id"], "anchor_kind": "ISSUER", "anchor_binding_digest": actor_digest, "allowed_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "allowed_authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP", "qa_harness_ref": qa_harness_ref, "backup_source_kind": None, "active_from": active_from, "active_until": active_until, "status": "ACTIVE", "never_public": True},
        {"anchor_id": anchor_ids["qa_backup_source_anchor_id"], "anchor_kind": "BACKUP_SOURCE", "anchor_binding_digest": backup_digest, "allowed_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "allowed_authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP", "qa_harness_ref": qa_harness_ref, "backup_source_kind": QA_BACKUP_KIND, "active_from": active_from, "active_until": active_until, "status": "ACTIVE", "never_public": True},
    ]
    retired_ids: list[str] = []
    if retired_anchor_id is not None:
        entries.append({"anchor_id": retired_anchor_id, "anchor_kind": "ISSUER", "anchor_binding_digest": retired_digest, "allowed_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "allowed_authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS", "qa_harness_ref": qa_harness_ref, "backup_source_kind": None, "active_from": active_from, "active_until": active_until, "status": "RETIRED", "never_public": True})
        retired_ids.append(retired_anchor_id)
    signed_prov_record = {
        "kind": "qa_registry_provisioning_record.v1", "registry_id": registry_id, "registry_generation": registry_generation,
        "enrollment_id": enrollment_id, "trust_admin_key_id": trust_admin_key_id, "qa_harness_ref": qa_harness_ref,
        "qa_roles": list(QA_ROLES), "allowed_sources": list(QA_SOURCES), "fixture_id": fixture_id,
    }
    signed_prov_sha = _sha256(canonical_v1_bytes(signed_prov_record))
    source_binding_digest = compute_source_binding_digest(registry_id=registry_id, trust_admin_key_id=trust_admin_key_id, signed_provisioning_record_sha256=signed_prov_sha)
    registry = {
        "record_type": "configured_trust_anchor_registry", "schema_version": "2.2", "contract_id": "adbflow-phase1-v2-hardened-r2",
        "registry_id": registry_id, "registry_version": "r2", "configured_at": recorded_at, "configured_by": "STATE_ROOT_OWNER",
        "source_binding_digest": source_binding_digest, "entries": entries, "never_public": True,
    }
    registry_raw = canonical_v1_bytes(registry)
    registry_sha = _sha256(registry_raw)
    # model final build / pin coordinates (TEST_ONLY; not a real candidate/build)
    final_commit = _sha256((f"TEST_ONLY_FINAL_COMMIT:{fixture_id}:{generation_prefix}").encode())[:40]
    final_tree = _sha256((f"TEST_ONLY_FINAL_TREE:{fixture_id}:{generation_prefix}").encode())[:40]
    wheel_item = {"path": f"artifacts/{fixture_id}/wheel.whl", "bytes": 253000 + generation_prefix, "sha256": _sha256((f"TEST_ONLY_WHEEL:{fixture_id}:{generation_prefix}").encode()), "packages": ["adbflow"]}
    archives = {
        "raw_tar": {"format": "tar", "bytes": 253010 + generation_prefix, "sha256": _sha256((f"TEST_ONLY_RAW_TAR:{fixture_id}:{generation_prefix}").encode()), "prefix": None, "git_archive_commit": final_commit},
        "prefixed_tar": {"format": "tar", "bytes": 253020 + generation_prefix, "sha256": _sha256((f"TEST_ONLY_PREF_TAR:{fixture_id}:{generation_prefix}").encode()), "prefix": "TEST_ONLY_prefix/", "git_archive_commit": final_commit},
        "git_zip": {"format": "zip", "bytes": 253030 + generation_prefix, "sha256": _sha256((f"TEST_ONLY_GIT_ZIP:{fixture_id}:{generation_prefix}").encode()), "prefix": "TEST_ONLY_prefix/", "git_archive_commit": final_commit},
    }
    model_manifest = {
        "candidate": {"commit": final_commit, "tree": final_tree},
        "archives": archives,
        "runtime_abi": {"wheel_or_package_inventory": [wheel_item]},
        "stage2_actor_enrollment_ref": {"addendum_sha256": None},
    }
    final_build_identity = build_identity_from_manifest(model_manifest)
    manifest_core_sha = compute_final_manifest_core_sha256(model_manifest)
    pin_fields = {
        "registry_id": registry_id, "registry_sha256": registry_sha, "config_root": config_root,
        "relative_path": "trust-anchors.registry.json", "deployment_binding_digest": compute_deployment_binding_digest(config_root=config_root, relative_path="trust-anchors.registry.json", registry_id=registry_id, registry_sha256=registry_sha),
    }
    pin_raw = canonical_v1_bytes(pin_fields); pin_sha = _sha256(pin_raw)
    pin_injection = {
        "source_path": "src/adbflow/_compiled_trust_pin_TEST_ONLY.json", "source_member_sha256": pin_sha,
        "symbol_or_constant": "TEST_ONLY_COMPILED_TRUST_PIN_V1", "final_commit": final_commit, "final_tree": final_tree,
        "wheel_or_package_inventory_sha256": final_build_identity["wheel_or_package_inventory_sha256"],
        "wheel_member_path": "adbflow/_compiled_trust_pin_TEST_ONLY.json", "wheel_member_sha256": pin_sha,
        "raw_tar_member_path": "src/adbflow/_compiled_trust_pin_TEST_ONLY.json", "raw_tar_member_sha256": pin_sha,
        "prefixed_tar_member_path": "src/adbflow/_compiled_trust_pin_TEST_ONLY.json", "prefixed_tar_member_sha256": pin_sha,
        "zip_member_path": "src/adbflow/_compiled_trust_pin_TEST_ONLY.json", "zip_member_sha256": pin_sha,
        "archive_set_digest": final_build_identity["archive_set_digest"], "raw_tar_sha256": final_build_identity["raw_tar_sha256"],
        "prefixed_tar_sha256": final_build_identity["prefixed_tar_sha256"], "git_zip_sha256": final_build_identity["git_zip_sha256"],
        "manifest_core_sha256": manifest_core_sha,
    }
    policy = {
        "policy_version": "QA_ACTOR_LIFECYCLE_V1", "old_retirement_representation": "NEW_GENERATION_RETIRED_ENTRY_NO_REVOKED_ENUM",
        "requires_new_enrollment_id": True, "requires_new_credential_key_id": True, "requires_new_anchor_ids": True,
        "requires_new_registry_generation": True, "requires_new_compiled_pin": True, "requires_new_final_build": True,
        "old_principal_must_be_disabled": True, "old_config_and_build_quarantined": True,
        "old_journal_ledger_evidence_preserved": True, "new_actor_cannot_take_over_old_journal": True,
        "offline_old_copy_requires_os_revocation": True,
    }
    policy["policy_sha256"] = _test_only_policy_hash(policy)
    record_core = {
        "kind": "qa_actor_enrollment", "schema_version": "1.1", "enrollment_id": enrollment_id,
        "qa_harness_ref": qa_harness_ref, "os_principal_id": qa_sid, "credential_key_id": credential_key_id,
        "actor_binding_digest": actor_digest, "registry_id": registry_id, "registry_generation": registry_generation,
        "active_from": active_from, "active_until": active_until, "task_lease_active_until": task_lease_active_until,
        "qa_roles": list(QA_ROLES), "allowed_sources": list(QA_SOURCES), "trust_admin_key_id": trust_admin_key_id,
        "created_at": recorded_at, "registry_raw_sha256": registry_sha, "signed_provisioning_record_sha256": signed_prov_sha,
        "source_binding_digest": source_binding_digest,
    }
    core_sha = _sha256(canonical_v1_bytes(record_core))
    nonce = _sha256((f"TEST_ONLY_OWNER_CHALLENGE_NONCE:{fixture_id}:{generation_prefix}").encode())
    qa_sig = _sign(qa_priv, qa_possession_payload(core_sha, nonce))
    qa_possession = {"domain": "adbflow.trust.qa_enrollment_possession.v1", "challenge_nonce": nonce, "record_core_sha256": core_sha, "signature_algorithm": "ECDSA_P256_SHA256_DER", "credential_key_id": credential_key_id, "signature_hex": qa_sig}
    owner_payload = owner_completion_payload(record_core, core_sha, qa_possession)
    owner_sig = _sign(owner_priv, owner_payload)
    enrollment_proof = {
        "record_core": record_core, "record_core_sha256": core_sha, "qa_possession": qa_possession,
        "owner_completion_signature": {"domain": "adbflow.trust.qa_enrollment.v1", "signature_algorithm": "ECDSA_P256_SHA256_DER", "trust_admin_key_id": trust_admin_key_id, "owner_signed_payload_sha256": _sha256(owner_payload), "signature_hex": owner_sig},
        "verifier_scope": "QA_ORACLE_TEST_ONLY",
    }
    addendum = {
        "kind": "QA_M7_V21_ACTOR_ENROLLMENT_ADDENDUM", "schema_version": "1.1", "addendum_id": f"enroll-{fixture_id.lower().replace('_','-')}-v1",
        "recorded_at": recorded_at, "status": "TEST_ONLY_FIXTURE", "ratifying_parties": ["QA", "ARCHITECTURE"], "trust_boundary": "INDEPENDENT_PROTECTED_TRUST_BOUNDARY",
        "qa_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "joint_addendum": {"addendum_id": JOINT_ADDENDUM_ID, "source_report_sha256": REPORT_SHA256, "ratified": True},
        "enrollment_class": "TEST_ONLY_FIXTURE", "test_only": True, "production_eligible": False, "fixture_id": fixture_id,
        "trust_admin_key_id": trust_admin_key_id, "trust_admin_public_key_spki_base64": _spki_b64(owner_pub), "trust_admin_key_algorithm": "ECDSA_P256_SHA256_DER_SPKI",
        "credential_key_id": credential_key_id, "credential_public_key_spki_base64": _spki_b64(qa_pub), "credential_key_algorithm": "ECDSA_P256_SHA256_DER_SPKI",
        "actor_binding_tuple": tuple_obj, "actor_binding_tuple_canonical_sha256": tuple_sha, "actor_binding_digest": actor_digest,
        "task_anchor": qa_harness_ref, "active_from": active_from, "active_until": active_until, "task_lease_active_until": task_lease_active_until,
        "qa_roles": list(QA_ROLES), "allowed_sources": list(QA_SOURCES),
        "backup_source_binding": {"source_principal_id": backup_sid, "source_key_id": source_key_id, "source_key_algorithm": "ECDSA_P256_SHA256_DER_SPKI", "source_public_key_spki_base64": _spki_b64(backup_pub), "backup_source_kind": QA_BACKUP_KIND, "backup_source_binding_digest": backup_digest},
        "enrollment_proof": enrollment_proof, "production_attestation": None,
        "registry_generation": {"registry_class": "TEST_ONLY_FIXTURE", "config_root": config_root, "root_mode": "TEST_ONLY_FIXTURE_CONFIG_ROOT", "relative_path": "trust-anchors.registry.json", "registry_generation": registry_generation, "registry_id": registry_id, "registry_raw_base64": base64.b64encode(registry_raw).decode("ascii"), "registry_byte_length": len(registry_raw), "registry_sha256": registry_sha, "source_binding_digest": source_binding_digest, "signed_provisioning_record_sha256": signed_prov_sha, "pinned_anchor_ids": dict(anchor_ids, retired_audit_anchor_ids=retired_ids), "registry_observation": {"config_root_role": "TEST_ONLY_FIXTURE_CONFIG_ROOT", "acl_current_user_only": True, "owner_is_current_principal": True, "ads_count": 0, "hardlink_count": 1, "reparse": False, "root_escape": False, "regular_file": True, "pre_post_identity_match": True}},
        "compiled_pin_sha256": pin_sha,
        "compiled_pin": {"pin_fields": pin_fields, "registry_byte_length": len(registry_raw), "pin_raw_base64": base64.b64encode(pin_raw).decode("ascii"), "pin_sha256": pin_sha, "pin_injection": pin_injection},
        "final_build_identity": final_build_identity,
        "final_manifest_binding": {"binding_rule": "SHA-256 of canonical compact UTF-8 JSON of final manifest with stage2_actor_enrollment_ref.addendum_sha256 replaced by null, sort_keys=true, ensure_ascii=false, separators=(comma,colon)", "manifest_core_sha256": manifest_core_sha},
        "revocation_rotation_policy": policy,
        "owner_only_pin_status": "NOT_QA_TASK_BOUND_ACTOR", "owner_only_pin_used": False, "owner_only_pin_can_satisfy_stage2": False,
        "late_enrollment_on_existing_compiled_pin_allowed": False, "compiled_pin_must_be_part_of_final_build_before_archive": True,
        "identity_change_requires_new_addendum_and_final_build": True,
    }
    expected_context = {
        "actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "actor_binding_digest": actor_digest, "qa_harness_ref": qa_harness_ref,
        "os_principal_id": qa_sid, "state_root_binding_digest": _sha256((f"TEST_ONLY_STATE_ROOT:{fixture_id}:{generation_prefix}").encode()),
        "installation_binding_digest": _sha256((f"TEST_ONLY_INSTALLATION:{enrollment_id}:{generation_prefix}").encode()),
        "epoch_state": "PINNED", "epoch_pin": 1, "config_root": config_root, "registry_id": registry_id,
        "registry_sha256": registry_sha, "registry_generation": registry_generation,
    }
    return {"addendum": addendum, "model_manifest": model_manifest, "registry_raw": registry_raw, "registry": registry, "registry_sha256": registry_sha, "pin_sha256": pin_sha, "actor_binding_digest": actor_digest, "backup_source_binding_digest": backup_digest, "qa_possession_nonce": nonce, "keys": {"owner": owner_priv, "qa": qa_priv, "backup": backup_priv}, "record_core": record_core, "expected_live_context": expected_context}


def bind_test_only_addendum_to_manifest(
    addendum: dict[str, Any],
    manifest: dict[str, Any],
    *,
    addendum_id: str | None = None,
) -> dict[str, Any]:
    """Bind a TEST_ONLY fixture addendum to a synthetic final manifest.

    This helper exists only for QA Item253/T14 regression vectors. It never
    changes the signed enrollment record core and never relaxes production
    validation: the result remains TEST_ONLY_FIXTURE and is rejected by the
    default production gate.
    """
    if addendum.get("enrollment_class") != "TEST_ONLY_FIXTURE":
        raise ValueError("ONLY_TEST_ONLY_FIXTURE_CAN_BE_REBOUND")
    clone = json.loads(json.dumps(addendum))
    if addendum_id is not None:
        clone["addendum_id"] = addendum_id
    final_identity = build_identity_from_manifest(manifest)
    manifest_core = compute_final_manifest_core_sha256(manifest)
    clone["final_build_identity"] = final_identity
    clone["final_manifest_binding"]["manifest_core_sha256"] = manifest_core
    injection = clone["compiled_pin"]["pin_injection"]
    for key in (
        "wheel_or_package_inventory_sha256", "archive_set_digest", "raw_tar_sha256",
        "prefixed_tar_sha256", "git_zip_sha256",
    ):
        injection[key] = final_identity[key]
    injection["final_commit"] = final_identity["candidate_commit"]
    injection["final_tree"] = final_identity["candidate_tree"]
    injection["manifest_core_sha256"] = manifest_core
    return clone


# ---- QA-only independent rule models for T03/T08/T10/T11/T13/T15 ----
BUSINESS_REQUEST_REQUIRED = {"record_type", "schema_version", "contract_id", "entry_api", "request_id", "action", "confirmation", "journal_id", "supplied_pin_ref", "never_public"}
BUSINESS_REQUEST_ALLOWED = BUSINESS_REQUEST_REQUIRED
OVERRIDE_KEYS = {"actor_kind", "qa_harness_ref", "task", "task_anchor", "anchor_id", "anchor_binding_digest", "actor_binding_digest", "registry", "registry_id", "registry_raw", "registry_sha256", "compiled_pin", "pin", "expected_hash", "expected_digest", "policy", "policy_authority", "callback", "state_root", "state_root_path", "user_path", "raw_key", "k_install", "config_root", "adapter", "actor_context"}


def validate_business_only_request(request: object) -> list[str]:
    if type(request) is not dict:
        return ["REQUEST_NOT_CLOSED_OBJECT"]
    errors: list[str] = []
    keys = set(request)
    for key in sorted(keys & OVERRIDE_KEYS):
        errors.append("CALLER_OVERRIDE_FIELD_FORBIDDEN:" + key)
    for key in sorted(keys - BUSINESS_REQUEST_ALLOWED):
        errors.append("REQUEST_FIELD_NOT_BUSINESS_INPUT:" + key)
    for key in sorted(BUSINESS_REQUEST_REQUIRED - keys):
        errors.append("BUSINESS_REQUEST_REQUIRED_FIELD_MISSING:" + key)
    if request.get("record_type") != "protected_key_provisioning_request":
        errors.append("REQUEST_RECORD_TYPE_INVALID")
    if request.get("schema_version") != "2.2" or request.get("contract_id") != "adbflow-phase1-v2-hardened-r2":
        errors.append("REQUEST_SCHEMA_OR_CONTRACT_ID_INVALID")
    if request.get("entry_api") != "adbflow.protected.virgin_key_provisioning.v1":
        errors.append("REQUEST_ENTRY_API_INVALID")
    if request.get("never_public") is not True:
        errors.append("REQUEST_NEVER_PUBLIC_REQUIRED")
    return sorted(set(errors))


def request_authorization_effect(request: object, computed_public_digest: str | None = None) -> dict[str, Any]:
    """TEST_ONLY model: a caller-computed public digest never grants authority."""
    errors = validate_business_only_request(request)
    return {"accepted": not errors, "errors": errors, "authorization_granted": False, "capability_returned": None, "state_writes": 0, "public_digest_is_not_a_bearer_secret": True, "computed_digest_input_still_not_authority": type(computed_public_digest) is str}


def validate_live_context(expected: dict[str, Any], live: object) -> list[str]:
    if type(live) is not dict:
        return ["LIVE_CONTEXT_NOT_MODEL_OBJECT"]
    mapping = {
        "actor_kind": "LIVE_ACTOR_KIND_MISMATCH", "actor_binding_digest": "LIVE_ACTOR_BINDING_MISMATCH",
        "qa_harness_ref": "CROSS_TASK_OR_ACTOR_MISMATCH", "os_principal_id": "CROSS_PRINCIPAL_MISMATCH",
        "state_root_binding_digest": "CROSS_ROOT_MISMATCH", "installation_binding_digest": "CROSS_INSTALLATION_OR_KEY_MISMATCH",
        "epoch_state": "CROSS_EPOCH_MISMATCH", "epoch_pin": "CROSS_EPOCH_MISMATCH",
        "config_root": "CROSS_CONFIG_ROOT_MISMATCH", "registry_id": "CROSS_REGISTRY_MISMATCH",
        "registry_sha256": "CROSS_REGISTRY_MISMATCH", "registry_generation": "STALE_REGISTRY_GENERATION_MISMATCH",
    }
    errors: list[str] = []
    for key, code in mapping.items():
        if live.get(key) != expected.get(key):
            errors.append(code + ":" + key)
    return sorted(set(errors))


BACKUP_EVIDENCE_MODEL_FIELDS = {
    "source_anchor_id", "source_anchor_binding_digest", "backup_source_kind",
    "source_principal_id", "source_key_id", "source_byte_length",
    "source_raw_sha256", "subject_id", "active_from", "active_until",
}


def validate_backup_evidence_binding_model(
    evidence: object,
    expected: dict[str, Any],
    *,
    now: str,
) -> list[str]:
    """QA-only T12 model: independent backup-source evidence, not a new norm.

    The real migration backup-evidence schema still requires Owner and
    Architecture specification. This closed model only exercises the
    issuer/source separation and raw/subject/window binding negatives.
    """
    if type(evidence) is not dict or set(evidence) != BACKUP_EVIDENCE_MODEL_FIELDS:
        return ["BACKUP_EVIDENCE_MODEL_CLOSED_SCHEMA_INVALID"]
    errors: list[str] = []
    for key in (
        "source_anchor_id", "source_anchor_binding_digest", "backup_source_kind",
        "source_principal_id", "source_key_id", "source_byte_length", "subject_id",
    ):
        if evidence.get(key) != expected.get(key):
            errors.append("BACKUP_EVIDENCE_SOURCE_BINDING_MISMATCH:" + key)
    if type(evidence.get("source_byte_length")) is not int or evidence.get("source_byte_length", 0) <= 0:
        errors.append("BACKUP_EVIDENCE_SOURCE_LENGTH_INVALID")
    raw_sha = evidence.get("source_raw_sha256")
    if type(raw_sha) is not str or HEX64_RE.fullmatch(raw_sha) is None or raw_sha != expected.get("source_raw_sha256"):
        errors.append("BACKUP_EVIDENCE_SOURCE_RAW_SHA256_MISMATCH")
    if evidence.get("source_anchor_id") == expected.get("issuer_anchor_id"):
        errors.append("BACKUP_EVIDENCE_ISSUER_AND_SOURCE_ANCHOR_MUST_DIFFER")
    try:
        start = _micros(evidence.get("active_from"))
        end = _micros(evidence.get("active_until"))
        current = _micros(now)
        if not start < end:
            errors.append("BACKUP_EVIDENCE_WINDOW_NOT_INCREASING")
        if not (start <= current < end):
            errors.append("BACKUP_EVIDENCE_OUTSIDE_HALF_OPEN_WINDOW")
    except Exception:
        errors.append("BACKUP_EVIDENCE_TIME_INVALID")
    return sorted(set(errors))


class TestOnlyConsumptionLedger:
    """QA-only model of create-if-absent append-only trust consumption; no delete/release method."""
    def __init__(self) -> None:
        self._records: dict[str, dict[str, Any]] = {}

    def read(self, subject_id: str) -> dict[str, Any] | None:
        return None if subject_id not in self._records else json.loads(json.dumps(self._records[subject_id]))

    def consume(self, record: object) -> dict[str, Any]:
        if type(record) is not dict:
            return {"status": "REJECTED", "reason": "RECORD_NOT_OBJECT", "writes": 0}
        required = {"subject_id", "journal_id", "actor_binding_digest", "qa_harness_ref", "state_root_binding_digest", "installation_binding_digest", "epoch_pin", "source", "actor_kind", "subject_raw_sha256"}
        if set(record) != required:
            return {"status": "REJECTED", "reason": "RECORD_CLOSED_SCHEMA", "writes": 0}
        subject = str(record["subject_id"])
        existing = self._records.get(subject)
        if existing is None:
            self._records[subject] = json.loads(json.dumps(record))
            return {"status": "CREATED", "reason": "FIRST_CONSUMPTION", "writes": 1}
        if existing.get("journal_id") != record["journal_id"]:
            return {"status": "REJECTED", "reason": "CROSS_JOURNAL_REPLAY_REJECTED", "writes": 0}
        for key in ("actor_binding_digest", "qa_harness_ref", "state_root_binding_digest", "installation_binding_digest", "epoch_pin", "source", "actor_kind", "subject_raw_sha256"):
            if existing.get(key) != record[key]:
                return {"status": "REJECTED", "reason": "CONSUMPTION_BINDING_MISMATCH:" + key, "writes": 0}
        return {"status": "IDEMPOTENT_REPLAY", "reason": "SAME_JOURNAL_EXACT_REPLAY", "writes": 0}


ENTRY_POLICY = {
    "PROVISION": {"actors": {"STATE_ROOT_OWNER", "AUTHORIZED_QA_HARNESS_OPERATOR"}, "qa_sources": {"QA_TASK_OPERATOR_AUTHORIZED_HARNESS"}},
    "BOOTSTRAP": {"actors": {"STATE_ROOT_OWNER", "AUTHORIZED_QA_HARNESS_OPERATOR"}, "qa_sources": {"QA_TASK_OPERATOR_AUTHORIZED_HARNESS"}},
    "NATIVE_CLEANUP": {"actors": {"STATE_ROOT_OWNER", "AUTHORIZED_QA_HARNESS_OPERATOR"}, "qa_sources": {"QA_TASK_OPERATOR_AUTHORIZED_HARNESS"}},
    "MIGRATION": {"actors": {"STATE_ROOT_OWNER", "AUTHORIZED_QA_HARNESS_OPERATOR"}, "qa_sources": {"QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP", "QA_TASK_OPERATOR_AUTHORIZED_HARNESS"}},
}
INTERNAL_ONLY_ENTRIES = {"TRUST_CONSUMPTION_R2", "NATIVE_PAIR_STORE", "REVISION_STORE", "FACT_INDEX"}


def validate_entry_actor_context(entry: str, context: object) -> list[str]:
    if entry in INTERNAL_ONLY_ENTRIES:
        return ["INTERNAL_IMPLEMENTATION_PRIMITIVE_NOT_SAFE_QA_PROTECTED_ENTRY"]
    if entry not in ENTRY_POLICY or type(context) is not dict:
        return ["ENTRY_OR_CONTEXT_INVALID"]
    errors: list[str] = []
    policy = ENTRY_POLICY[entry]
    actor = context.get("actor_kind")
    qa_ref = context.get("qa_harness_ref")
    source = context.get("authorization_source")
    if actor not in policy["actors"]:
        errors.append("ACTOR_NOT_ALLOWED_FOR_ENTRY")
    if actor == "STATE_ROOT_OWNER":
        if qa_ref is not None:
            errors.append("OWNER_TASK_MUST_BE_NULL")
        if type(source) is not str or not source.startswith("REAL_STATE_ROOT_OWNER_"):
            errors.append("OWNER_SOURCE_INVALID")
    elif actor == "AUTHORIZED_QA_HARNESS_OPERATOR":
        if type(qa_ref) is not str or TASK_RE.fullmatch(qa_ref) is None:
            errors.append("QA_TASK_REQUIRED_STRICT")
        if source not in policy["qa_sources"]:
            errors.append("QA_SOURCE_NOT_ALLOWED_FOR_ENTRY")
    recovery = context.get("recovery") is True
    if recovery:
        if context.get("original_actor_binding") != context.get("actor_binding_digest") or context.get("original_qtask") != qa_ref or context.get("original_actor_kind") != actor:
            errors.append("RECOVERY_MUST_BE_SAME_AUTHORING_ACTOR_TASK_ROLE")
    if entry == "NATIVE_CLEANUP" and not recovery and context.get("evidence_kind") == "RECOVERY_EVIDENCE":
        errors.append("ORDINARY_CLEANUP_MUST_NOT_CARRY_OR_UPGRADE_RECOVERY_EVIDENCE")
    if recovery and context.get("evidence_kind") not in {"RECOVERY_EVIDENCE", "EXPLICIT_RECOVERY"}:
        errors.append("RECOVERY_ENTRY_REQUIRES_RECOVERY_EVIDENCE")
    if context.get("invocation_surface") == "QA_ADAPTER_DIRECT_INTERNAL_PRIMITIVE":
        errors.append("QA_ADAPTER_MUST_NOT_CALL_INTERNAL_PRIMITIVE")
    return sorted(set(errors))


_BOUNDARY_TOKEN_RE = re.compile(r"(?i)(?:^|[_.:/-])(?:fault(?:ed|_inject)?|cutpoint|schedule(?:_inject)?|seam|test_hook|test_seam|adapter|recovery_child|test_only_config(?:_root)?|config_root|kill_after(?:_n)?|kill-after(?:_n)?|kill_at|kill_delay)(?:$|[_.:/-])")
_QA_ENTRY_FORBIDDEN_TOKEN_RE = re.compile(r"(?i)(?:^|[_.:/-])(?:fault(?:ed|_inject)?|cutpoint|schedule(?:_inject)?|seam|test_hook|test_seam|recovery_child|test_only_config(?:_root)?|config_root|kill_after(?:_n)?|kill-after(?:_n)?|kill_at|kill_delay)(?:$|[_.:/-])")
EXTERNAL_KILL_ALLOWED = {"E-LOCK-010", "D-FS-011"}
EXTERNAL_KILL_TAG = "QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY"


def validate_static_boundary_model(model: object) -> list[str]:
    if type(model) is not dict:
        return ["BOUNDARY_MODEL_NOT_OBJECT"]
    errors: list[str] = []
    for key in ("production_entries", "production_import_closure", "wheel_members", "qa_entries"):
        rows = model.get(key)
        if type(rows) is not list:
            errors.append("BOUNDARY_LIST_MISSING:" + key); continue
        token_re = _QA_ENTRY_FORBIDDEN_TOKEN_RE if key == "qa_entries" else _BOUNDARY_TOKEN_RE
        override_names = tuple(name for name in OVERRIDE_KEYS if not (key == "qa_entries" and name == "adapter"))
        for row in rows:
            text = json.dumps(row, ensure_ascii=False) if not isinstance(row, str) else row
            if token_re.search(text) or re.search(r"(?i)" + "|".join(sorted(map(re.escape, override_names))), text):
                errors.append("PRODUCTION_OR_QA_ENTRY_CONTAINS_FORBIDDEN_INJECTION_TEST_HOOK_OR_CONFIG_ROOT:" + key)
    flags = model.get("injection_flags") if type(model.get("injection_flags")) is dict else {}
    for key in ("production_fault_adapter_cutpoint_schedule_caller_entry", "production_env_cli_config_injection", "production_test_hook_or_seam", "b_group_runtime_entry_exposed", "c_group_runtime_entry_exposed"):
        if flags.get(key) is not False:
            errors.append("INJECTION_BOUNDARY_FLAG_MUST_BE_FALSE:" + key)
    if flags.get("b_c_runtime_entry") != "NONE":
        errors.append("B_C_RUNTIME_ENTRY_MUST_BE_NONE")
    if flags.get("candidate_local_selftest_or_restart_is_local_evidence_only") is not True:
        errors.append("CANDIDATE_LOCAL_EVIDENCE_MUST_BE_LOCAL_ONLY")
    tags = model.get("external_kill_evidence_tags") if type(model.get("external_kill_evidence_tags")) is list else []
    for tag in tags:
        if type(tag) is not dict:
            errors.append("EXTERNAL_KILL_TAG_NOT_OBJECT"); continue
        tid = tag.get("test_id")
        if tid not in EXTERNAL_KILL_ALLOWED:
            errors.append("EXTERNAL_KILL_TAG_FORBIDDEN_FOR_CASE:" + str(tid))
        if tag.get("tag") != EXTERNAL_KILL_TAG:
            errors.append("EXTERNAL_KILL_TAG_VALUE_INVALID")
        if tag.get("scope") != "REAL_UNPRIVILEGED_WINDOWS" or tag.get("performed_by") != "QA_ONLY_ADAPTER_STAGE3":
            errors.append("EXTERNAL_KILL_MUST_BE_QA_ONLY_STAGE3_OS_ACTION")
        if tag.get("candidate_hook_used") is not False:
            errors.append("CANDIDATE_KILL_HOOK_OR_SEAM_FORBIDDEN")
        if tag.get("b14_or_c5_claimed") is not False:
            errors.append("EXTERNAL_KILL_MUST_NOT_COUNT_AS_B14_C5")
        for k in ("real_power_loss_claimed", "real_windows_enospc_claimed", "physical_durability_claimed", "storage_reorder_claimed", "internal_microcutpoint_hit_claimed"):
            if tag.get(k) is not False:
                errors.append("EXTERNAL_KILL_OVERCLAIM_FORBIDDEN:" + k)
        if tag.get("stage") != "STAGE3":
            errors.append("EXTERNAL_KILL_ONLY_ALLOWED_STAGE3")
    return sorted(set(errors))
