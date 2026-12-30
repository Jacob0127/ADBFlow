"""QA-only stdlib rule oracle for Architecture R3 Trusted Backup draft v0.3.

The model is TEST_ONLY. It never imports or executes runtime, uses real
Windows/CNG/RSA/AES keys, creates an Owner resource, enrolls a QA actor, or
treats v0.3 draft text as a frozen/implemented norm. Synthetic signatures and
payload transforms are explicitly labelled parity helpers only.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import hmac
import json
import re
import unicodedata
from datetime import datetime, timezone
from typing import Any


DRAFT_V03_STATUS = "DRAFT_V0_3_FINAL_TECHNICAL_TEXT_FOR_QA_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY"
DRAFT_V03_PATH = "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.3.md"
DRAFT_V03_BYTES = 39921
DRAFT_V03_SHA256 = "1a6222354dcf499ac53e14d707afee16321687659e67f991759a0edb3548f88f"
MATRIX_V03_PATH = "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-ambiguity-resolution-v0.3.json"
MATRIX_V03_BYTES = 20837
MATRIX_V03_SHA256 = "d2ae605145baebc8af42f67832192b92e52a9d20fa1beb84938a9e0337e3bb5e"
MANIFEST_V03_PATH = "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.3-manifest.json"
MANIFEST_V03_BYTES = 4361
MANIFEST_V03_SHA256 = "a10c631dbf945b9e0394ad14fd70a0c096f2e4adf4236cf38519a582d6be9fd1"
COVER_V03_PATH = "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-v0.3-qa-review-cover.md"
COVER_V03_BYTES = 6047
COVER_V03_SHA256 = "b7f31370070310d77d53c70424f64a99f11ac0704f1c0f8b51643305058ba71e"
OWNER_263_PATH = "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-owner-decisions-item263.json"
OWNER_263_BYTES = 2059
OWNER_263_SHA256 = "9ecc38c721f4b971560e70a77170bd98f991a4b2b56ce1b8f7ac8570b813d6d9"

R3_CONTRACT_ID = "adbflow-phase1-v2-hardened-r3"
R3_SCHEMA_VERSION = "2.3"
R3_TOOL_VERSION = "r3"

PURPOSE_PRE_R1 = "PRE_R1_KEY_UPGRADE"
PURPOSE_LEGACY = "LEGACY_90C_MIGRATION"
PURPOSES_ORDERED_V03 = [PURPOSE_PRE_R1, PURPOSE_LEGACY]
SUBJECT_PRE_R1 = "PRE_R1_KEY_WITHOUT_VERIFIER"
SUBJECT_LEGACY = "LEGACY_90C_MIGRATION"
CONSUMPTION_PRE_R1 = "PRE_R1_KEY_UPGRADE_PROOF"
CONSUMPTION_MIGRATION = "MIGRATION_BACKUP_EVIDENCE"
OPERATION_PRE_R1 = "R1_KEY_COMMITMENT_UPGRADE"
OPERATION_MIGRATION = "LEGACY_2_0_MIGRATION"

PROFILE_P1 = "OWNER_APPROVED_WRAPPED_MEDIUM_V1"
PROFILE_P0_FORBIDDEN = "OWNER_ONLY_ACL_PROTECTED_MEDIUM_V1"
WRAP_PROFILE = "OWNER_CNG_PROTECTED_PAYLOAD_V1"
WRAP_PROFILE_VERSION = "1.0"
WRAP_ALGORITHM = "RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1"
WRAP_AAD_DOMAIN = b"adbflow.owner_trusted_backup.wrapped_payload.v1"
WRAP_LABEL = b"adbflow.owner_trusted_backup.kek_wrap.v1"
WRAP_STORED_FORMAT = "OWNER_WRAPPED_BACKUP_PAYLOAD_V1"

POLICY = {
    "backup_policy_id": "OWNER_TRUSTED_BACKUP_POLICY_V1",
    "backup_policy_version": "1.0",
    "source_cutoff_policy_version": "OWNER_TRUSTED_BACKUP_SOURCE_CUTOFF_V1",
    "trusted_source_policy_id": "OWNER_TRUSTED_BACKUP_PRE_R1_V1",
    "trusted_source_policy_version": "r3",
    "audit_ledger_role": "OWNER_BACKUP_SOURCE_CUSTODY_AUDIT_LEDGER",
    "retention_policy_id": "OWNER_OFFLINE_AUDITED_RETENTION_V1",
    "owner_recovery_policy": "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1",
}

UUID4_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
TIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$")
VOLUME_RE = re.compile(r"^r3vol:([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$")
FACT_ROLE_RE = re.compile(r"^r3backup:([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}):(manifest|creation-receipt|stored-payload|audit-entry)$")
COPY_ROLE_RE = re.compile(r"^r3backup-copy:([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}):([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}):(manifest|creation-receipt|stored-payload|audit-entry)$")
AUTH_RE = re.compile(r"^r3auth:([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$")
AUTH_EVIDENCE_RE = re.compile(r"^r3auth-evidence:([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$")
PROOF_REF_RE = re.compile(r"^r3proof:([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$")
CONSUMPTION_REF_RE = re.compile(r"^r3consumption:([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$")
AUDIT_REF_RE = re.compile(r"^r3audit:([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$")

GENERATED_PIN_MODULE = "adbflow/_compiled_owner_backup_pin.py"
SOURCE_PIN_MODULE = "src/adbflow/_compiled_owner_backup_pin.py"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_v1_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def strict_json(raw: bytes) -> Any:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                raise ValueError("DUPLICATE_JSON_KEY:" + key)
            result[key] = value
        return result

    def reject(token: str) -> Any:
        raise ValueError("NONFINITE_JSON:" + token)

    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=reject)


def utc_micro(value: object) -> int:
    if type(value) is not str or TIME_RE.fullmatch(value) is None:
        raise ValueError("CANONICAL_UTC_MICROSECOND_REQUIRED")
    dt = datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1_000_000)


def is_uuid4(value: object) -> bool:
    return type(value) is str and UUID4_RE.fullmatch(value) is not None and value != "00000000-0000-4000-8000-000000000000"


def is_hex64(value: object) -> bool:
    return type(value) is str and HEX64_RE.fullmatch(value) is not None


def is_sha1(value: object) -> bool:
    return type(value) is str and SHA1_RE.fullmatch(value) is not None


def b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def b64url_decode(value: object) -> bytes | None:
    if type(value) is not str or not value or "=" in value or re.fullmatch(r"[A-Za-z0-9_-]+", value) is None:
        return None
    try:
        raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except Exception:
        return None
    return raw if b64url_encode(raw) == value else None


def volume_token(uuid: str) -> str:
    if not is_uuid4(uuid):
        raise ValueError("VOLUME_UUID4_REQUIRED")
    return "r3vol:" + uuid


def fact_role(fact_id: str, role: str) -> str:
    if not is_uuid4(fact_id) or role not in {"manifest", "creation-receipt", "stored-payload", "audit-entry"}:
        raise ValueError("FACT_ROLE_INPUT_INVALID")
    return "r3backup:" + fact_id + ":" + role


def copy_role(fact_id: str, copy_id: str, role: str) -> str:
    token = "r3backup-copy:" + fact_id + ":" + copy_id + ":" + role
    if not is_uuid4(fact_id) or not is_uuid4(copy_id) or COPY_ROLE_RE.fullmatch(token) is None:
        raise ValueError("COPY_ROLE_INPUT_INVALID")
    return token


def validate_token(value: object, kind: str) -> bool:
    pattern = {
        "r3backup": FACT_ROLE_RE, "r3backup-copy": COPY_ROLE_RE, "r3auth": AUTH_RE,
        "r3auth-evidence": AUTH_EVIDENCE_RE, "r3proof": PROOF_REF_RE,
        "r3consumption": CONSUMPTION_REF_RE, "r3audit": AUDIT_REF_RE,
    }.get(kind)
    return pattern is not None and type(value) is str and pattern.fullmatch(value) is not None


def fixed_path(kind: str, object_id: str, role: str | None = None, copy_id: str | None = None) -> str:
    roles = {"manifest": "manifest.json", "creation-receipt": "creation-receipt.json", "stored-payload": "stored-payload.json", "audit-entry": "audit-entry.json"}
    if kind == "r3backup":
        if not is_uuid4(object_id) or role not in roles:
            raise ValueError("FACT_PATH_INPUT_INVALID")
        return (object_id + "/copies/" + copy_id + "/" + roles[role]) if is_uuid4(copy_id or "") else (object_id + "/" + roles[role])
    if kind == "r3auth-evidence" and is_uuid4(object_id):
        return "approvals/owner-pre-r1-authorization/" + object_id + ".json"
    if kind == "r3proof" and is_uuid4(object_id):
        return "approvals/pre-r1-key-upgrade/" + object_id + ".json"
    if kind == "r3consumption" and is_uuid4(object_id):
        return "auth/trust-consumption/" + object_id + ".json"
    if kind == "r3auth" and is_uuid4(object_id):
        return "owner-decisions/" + object_id + ".json"
    raise ValueError("FIXED_PATH_KIND_OR_ID_INVALID")


PURPOSE_MAP = {
    PURPOSE_PRE_R1: {
        "artifact_subject_kind": SUBJECT_PRE_R1, "consumption_subject_kind": CONSUMPTION_PRE_R1,
        "operation_kind": OPERATION_PRE_R1, "subject_digest_input": "EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256",
    },
    PURPOSE_LEGACY: {
        "artifact_subject_kind": SUBJECT_LEGACY, "consumption_subject_kind": CONSUMPTION_MIGRATION,
        "operation_kind": OPERATION_MIGRATION, "subject_digest_input": "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256",
    },
}


def validate_purpose_surface(record: dict[str, Any], *, artifact: bool = False) -> list[str]:
    purpose = record.get("backup_purpose")
    if purpose not in PURPOSE_MAP:
        return ["BACKUP_PURPOSE_NOT_CANONICAL_ENUM"]
    errors: list[str] = []
    if artifact and record.get("subject_kind") != PURPOSE_MAP[purpose]["artifact_subject_kind"]:
        errors.append("ARTIFACT_SUBJECT_KIND_MAPPING_MISMATCH")
    if not artifact and "subject_kind" in record:
        errors.append("NON_ARTIFACT_SUBJECT_KIND_TOKEN_FORBIDDEN")
    return errors


def purpose_order_analysis() -> dict[str, Any]:
    encoded = [item.encode("utf-8") for item in PURPOSES_ORDERED_V03]
    return {
        "draft_required_list": list(PURPOSES_ORDERED_V03),
        "utf8_ascending": [item.decode("utf-8") for item in sorted(encoded)],
        "draft_list_is_utf8_ascending": encoded == sorted(encoded),
    }


def normalize_dist_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


WHEEL_MEMBER_RE = re.compile(r"^adbflow-[^\s/]+-[^-/\s]+-[^-/\s]+-[^\s/]+\.whl$")


def validate_wheel_basename(basename: str) -> list[str]:
    if "/" in basename or "\\" in basename or not WHEEL_MEMBER_RE.fullmatch(basename):
        return ["WHEEL_BASENAME_GRAMMAR_INVALID_OR_UNFROZEN"]
    return []


def validate_wheel_members(members: dict[str, bytes]) -> dict[str, Any]:
    errors: list[str] = []
    normalized: dict[str, bytes] = {}
    dist_dirs: set[str] = set()
    metadata_name = None
    metadata_version = None
    for name, raw in members.items():
        if type(name) is not str or not name or name.startswith("/") or "\\" in name or unicodedata.normalize("NFC", name) != name:
            errors.append("WHEEL_MEMBER_PATH_NOT_CANONICAL_NFC_POSIX:" + str(name))
            continue
        parts = name.split("/")
        if any(part in {"", ".", ".."} for part in parts):
            errors.append("WHEEL_MEMBER_PATH_EMPTY_DOT_OR_TRAVERSAL:" + name)
            continue
        normalized[name] = raw
        if len(parts) >= 2 and parts[0].endswith(".dist-info"):
            dist_dirs.add(parts[0])
            if parts[-1] == "METADATA" and len(parts) == 2:
                for line in raw.decode("utf-8").splitlines():
                    if line.startswith("Name:"):
                        metadata_name = line.split(":", 1)[1].strip()
                    elif line.startswith("Version:"):
                        metadata_version = line.split(":", 1)[1].strip()
    if len(dist_dirs) != 1:
        errors.append("WHEEL_REQUIRES_EXACTLY_ONE_DIST_INFO")
    if metadata_name is None or normalize_dist_name(metadata_name) != "adbflow":
        errors.append("WHEEL_METADATA_NAME_NOT_NORMALIZED_ADBFLOW")
    if not metadata_version:
        errors.append("WHEEL_METADATA_VERSION_MISSING")
    if GENERATED_PIN_MODULE not in normalized:
        errors.append("GENERATED_PIN_MODULE_MISSING_FROM_WHEEL")
    rows = []
    for name, raw in normalized.items():
        if name.startswith("adbflow/") and name != GENERATED_PIN_MODULE:
            rows.append({"relative_path": name, "byte_length": len(raw), "sha256": sha256_hex(raw)})
    rows.sort(key=lambda row: row["relative_path"].encode("utf-8"))
    return {"errors": errors, "inventory": rows, "metadata_name": metadata_name, "metadata_version": metadata_version, "dist_info_dirs": sorted(dist_dirs)}


BUILD_CODE_DOMAIN = b"adbflow.owner_backup.build_code_identity.v1"


def build_code_identity(rows: list[dict[str, Any]]) -> str:
    ordered = sorted(rows, key=lambda row: str(row["relative_path"]).encode("utf-8"))
    return sha256_hex(BUILD_CODE_DOMAIN + b"\x00" + canonical_v1_bytes(ordered))


BUILD_INPUT_FIELDS = {
    "record_type", "schema_version", "contract_id", "source_commit", "source_tree", "source_tree_inventory",
    "build_recipe_id", "build_recipe_version", "generated_pin_module_path", "generated_pin_module_byte_length",
    "generated_pin_module_sha256", "pin_core_byte_length", "pin_core_sha256", "build_code_identity",
    "wheel_basename", "wheel_byte_length", "wheel_sha256",
}


def validate_build_input_manifest(record: dict[str, Any], wheel: dict[str, Any], pin_raw: bytes) -> list[str]:
    errors: list[str] = []
    if set(record) != BUILD_INPUT_FIELDS:
        errors.append("BUILD_INPUT_MANIFEST_CLOSED_SCHEMA_INVALID")
    if any("build_input_manifest_sha" in key for key in record):
        errors.append("BUILD_INPUT_MANIFEST_SELF_HASH_FIELD_FORBIDDEN")
    if record.get("record_type") != "owner_backup_build_input_manifest" or record.get("schema_version") != "owner_backup_build_input_manifest.v1" or record.get("contract_id") != R3_CONTRACT_ID:
        errors.append("BUILD_INPUT_MANIFEST_IDENTITY_VERSION_INVALID")
    if not is_sha1(record.get("source_commit")) or not is_sha1(record.get("source_tree")):
        errors.append("BUILD_INPUT_SOURCE_COMMIT_OR_TREE_SHA1_INVALID")
    rows = record.get("source_tree_inventory")
    if type(rows) is not list or not rows or any(type(row) is not dict or set(row) != {"relative_path", "byte_length", "sha256"} for row in rows):
        errors.append("BUILD_INPUT_SOURCE_TREE_INVENTORY_CLOSED_ROWS_INVALID")
    else:
        paths = [row["relative_path"] for row in rows]
        if paths != sorted(paths, key=lambda value: str(value).encode("utf-8")) or len(paths) != len(set(paths)):
            errors.append("BUILD_INPUT_SOURCE_TREE_INVENTORY_ORDER_OR_DUPLICATE_INVALID")
    if record.get("build_recipe_id") != "ADBFLOW_OWNER_BACKUP_BUILD_V1" or record.get("build_recipe_version") != "1.0" or record.get("generated_pin_module_path") != GENERATED_PIN_MODULE:
        errors.append("BUILD_INPUT_RECIPE_OR_GENERATED_PIN_PATH_INVALID")
    if record.get("generated_pin_module_byte_length") != wheel.get("generated_pin_byte_length") or record.get("generated_pin_module_sha256") != wheel.get("generated_pin_sha256"):
        errors.append("BUILD_INPUT_GENERATED_PIN_RAW_PIN_MISMATCH")
    if record.get("pin_core_byte_length") != len(pin_raw) or record.get("pin_core_sha256") != sha256_hex(pin_raw):
        errors.append("BUILD_INPUT_PIN_CORE_RAW_PIN_MISMATCH")
    if record.get("build_code_identity") != wheel.get("build_code_identity"):
        errors.append("BUILD_INPUT_BUILD_CODE_IDENTITY_MISMATCH")
    if record.get("wheel_basename") != wheel.get("wheel_basename") or record.get("wheel_byte_length") != len(wheel.get("wheel_bytes", b"")) or record.get("wheel_sha256") != sha256_hex(wheel.get("wheel_bytes", b"")):
        errors.append("BUILD_INPUT_WHEEL_RAW_PIN_MISMATCH")
    return sorted(set(errors))


def build_input_manifest_sha256(record: dict[str, Any]) -> str:
    if "build_input_manifest_sha256" in record:
        raise ValueError("SELF_HASH_FIELD_FORBIDDEN")
    return sha256_hex(canonical_v1_bytes(record))


def make_build_fixture() -> dict[str, Any]:
    runtime_a = b"# TEST_ONLY synthetic runtime closure file\n"
    runtime_b = b"# TEST_ONLY synthetic nested file\n"
    pin_source = b"# TEST_ONLY synthetic compiled pin data; not production\n"
    metadata = b"Metadata-Version: 2.3\nName: adbflow\nVersion: 2.3\n"
    wheel = {
        "adbflow/__init__.py": runtime_a,
        "adbflow/sub/runtime_core.py": runtime_b,
        GENERATED_PIN_MODULE: pin_source,
        "adbflow-2.3.dist-info/METADATA": metadata,
        "adbflow-2.3.dist-info/WHEEL": b"Wheel-Version: 1.0\n",
        "adbflow-2.3.dist-info/RECORD": b"adbflow/__init__.py,,\n",
    }
    checked = validate_wheel_members(wheel)
    inventory = checked["inventory"]
    identity = build_code_identity(inventory)
    wheel_bytes = b"TEST_ONLY_WHEEL_BYTES_" + canonical_v1_bytes({name: b64url_encode(raw) for name, raw in sorted(wheel.items())})
    wheel_model = {
        **checked, "build_code_identity": identity, "wheel_bytes": wheel_bytes,
        "wheel_basename": "adbflow-2.3-cp314-cp314-win_amd64.whl",
        "generated_pin_byte_length": len(pin_source), "generated_pin_sha256": sha256_hex(pin_source),
    }
    pin_raw = canonical_v1_bytes({"schema_version": "owner_trusted_backup_compiled_pin.v1", "contract_id": R3_CONTRACT_ID, "build_code_identity": identity})
    source_inventory = [
        {"relative_path": "src/adbflow/__init__.py", "byte_length": len(runtime_a), "sha256": sha256_hex(runtime_a)},
        {"relative_path": SOURCE_PIN_MODULE, "byte_length": len(pin_source), "sha256": sha256_hex(pin_source)},
        {"relative_path": "src/adbflow/sub/runtime_core.py", "byte_length": len(runtime_b), "sha256": sha256_hex(runtime_b)},
    ]
    source_inventory.sort(key=lambda row: row["relative_path"].encode("utf-8"))
    record = {
        "record_type": "owner_backup_build_input_manifest", "schema_version": "owner_backup_build_input_manifest.v1",
        "contract_id": R3_CONTRACT_ID, "source_commit": "1" * 40, "source_tree": "2" * 40,
        "source_tree_inventory": source_inventory, "build_recipe_id": "ADBFLOW_OWNER_BACKUP_BUILD_V1",
        "build_recipe_version": "1.0", "generated_pin_module_path": GENERATED_PIN_MODULE,
        "generated_pin_module_byte_length": len(pin_source), "generated_pin_module_sha256": sha256_hex(pin_source),
        "pin_core_byte_length": len(pin_raw), "pin_core_sha256": sha256_hex(pin_raw), "build_code_identity": identity,
        "wheel_basename": wheel_model["wheel_basename"], "wheel_byte_length": len(wheel_bytes), "wheel_sha256": sha256_hex(wheel_bytes),
    }
    return {"members": wheel, "wheel": wheel_model, "pin_raw": pin_raw, "build_input": record, "external_sha": build_input_manifest_sha256(record)}


WRAPPED_FIELDS = {
    "record_type", "schema_version", "contract_id", "backup_fact_id", "archive_fact_id", "backup_purpose",
    "storage_protection_profile", "wrapping_profile_id", "wrapping_profile_version", "wrapping_algorithm",
    "owner_wrap_key_id", "nonce_b64url", "wrapped_dek_b64url", "ciphertext_b64url", "tag_b64url",
    "logical_payload_byte_length", "logical_payload_sha256", "stored_payload_format", "never_public",
}


def synthetic_stream(label: bytes, length: int) -> bytes:
    output = bytearray()
    counter = 0
    while len(output) < length:
        output.extend(hashlib.sha256(b"ITEM267_TEST_ONLY_STREAM\x00" + label + counter.to_bytes(4, "big")).digest())
        counter += 1
    return bytes(output[:length])


def wrap_aad(payload: dict[str, Any]) -> bytes:
    fields = {
        "backup_fact_id": payload["backup_fact_id"], "backup_purpose": payload["backup_purpose"],
        "storage_protection_profile": payload["storage_protection_profile"],
        "wrapping_profile_id": payload["wrapping_profile_id"], "wrapping_profile_version": payload["wrapping_profile_version"],
        "wrapping_algorithm": payload["wrapping_algorithm"], "owner_wrap_key_id": payload["owner_wrap_key_id"],
        "logical_payload_byte_length": payload["logical_payload_byte_length"],
        "logical_payload_sha256": payload["logical_payload_sha256"],
    }
    return WRAP_AAD_DOMAIN + b"\x00" + canonical_v1_bytes(fields)


def make_wrapped_payload(*, fact_id: str, purpose: str = PURPOSE_PRE_R1, wrap_key_id: str = "3" * 64, secret: bytes = b"ITEM267_TEST_ONLY_RAW_K") -> dict[str, Any]:
    if "wrap_key_id" in secret.decode("ascii", errors="ignore"):
        raise ValueError("TEST_ONLY_INPUT_NOT_NEEDED")
    logical = canonical_v1_bytes({"schema_version": "TEST_ONLY_LOGICAL_PAYLOAD", "secret": b64url_encode(secret)})
    payload = {
        "record_type": "owner_trusted_backup_wrapped_payload", "schema_version": R3_SCHEMA_VERSION,
        "contract_id": R3_CONTRACT_ID, "backup_fact_id": fact_id, "archive_fact_id": fact_id,
        "backup_purpose": purpose, "storage_protection_profile": PROFILE_P1,
        "wrapping_profile_id": WRAP_PROFILE, "wrapping_profile_version": WRAP_PROFILE_VERSION,
        "wrapping_algorithm": WRAP_ALGORITHM, "owner_wrap_key_id": wrap_key_id,
        "nonce_b64url": "", "wrapped_dek_b64url": "", "ciphertext_b64url": "", "tag_b64url": "",
        "logical_payload_byte_length": len(logical), "logical_payload_sha256": sha256_hex(logical),
        "stored_payload_format": WRAP_STORED_FORMAT, "never_public": True,
    }
    dek = hashlib.sha256(b"ITEM267_TEST_ONLY_FRESH_DEK\x00" + fact_id.encode("ascii")).digest()
    nonce = synthetic_stream(b"nonce:" + fact_id.encode("ascii"), 12)
    keystream = synthetic_stream(b"aes-gcm-parity:" + nonce + dek, len(logical))
    ciphertext = bytes(left ^ right for left, right in zip(logical, keystream))
    aad = wrap_aad(payload)
    tag = hmac.new(dek + nonce, b"ITEM267_TEST_ONLY_GCM_TAG_PARITY\x00" + aad + ciphertext, hashlib.sha256).digest()[:16]
    wrapped_dek = synthetic_stream(b"rsa-oaep-parity:" + WRAP_LABEL + wrap_key_id.encode("ascii"), 384)
    payload.update({
        "nonce_b64url": b64url_encode(nonce), "wrapped_dek_b64url": b64url_encode(wrapped_dek),
        "ciphertext_b64url": b64url_encode(ciphertext), "tag_b64url": b64url_encode(tag),
    })
    return {"payload": payload, "logical_raw": logical, "stored_raw": canonical_v1_bytes(payload), "dek": dek, "nonce": nonce, "tag": tag, "ciphertext": ciphertext, "aad": aad}


def validate_wrapped_payload(model: dict[str, Any]) -> list[str]:
    payload = model.get("payload", {})
    errors: list[str] = []
    if type(payload) is not dict or set(payload) != WRAPPED_FIELDS:
        errors.append("WRAPPED_PAYLOAD_CLOSED_SCHEMA_INVALID")
    if payload.get("record_type") != "owner_trusted_backup_wrapped_payload" or payload.get("schema_version") != R3_SCHEMA_VERSION or payload.get("contract_id") != R3_CONTRACT_ID or payload.get("never_public") is not True:
        errors.append("WRAPPED_PAYLOAD_IDENTITY_OR_NEVER_PUBLIC_INVALID")
    if not is_uuid4(payload.get("backup_fact_id")) or payload.get("archive_fact_id") != payload.get("backup_fact_id") or payload.get("backup_purpose") not in PURPOSE_MAP:
        errors.append("WRAPPED_PAYLOAD_FACT_OR_PURPOSE_INVALID")
    if payload.get("storage_protection_profile") != PROFILE_P1 or payload.get("wrapping_profile_id") != WRAP_PROFILE or payload.get("wrapping_profile_version") != WRAP_PROFILE_VERSION or payload.get("wrapping_algorithm") != WRAP_ALGORITHM or payload.get("stored_payload_format") != WRAP_STORED_FORMAT:
        errors.append("WRAPPED_PAYLOAD_PROFILE_ALGORITHM_OR_FORMAT_INVALID")
    if not is_hex64(payload.get("owner_wrap_key_id")):
        errors.append("WRAPPED_PAYLOAD_OWNER_WRAP_KEY_ID_INVALID")
    nonce, dek_wrapped, cipher, tag = (b64url_decode(payload.get(k)) for k in ("nonce_b64url", "wrapped_dek_b64url", "ciphertext_b64url", "tag_b64url"))
    if nonce is None or len(nonce) != 12:
        errors.append("WRAPPED_PAYLOAD_NONCE_NOT_CANONICAL_12_BYTES")
    if dek_wrapped is None or len(dek_wrapped) != 384:
        errors.append("WRAPPED_PAYLOAD_WRAPPED_DEK_NOT_CANONICAL_384_BYTES")
    if tag is None or len(tag) != 16:
        errors.append("WRAPPED_PAYLOAD_TAG_NOT_CANONICAL_16_BYTES")
    if cipher is None or len(cipher) != payload.get("logical_payload_byte_length"):
        errors.append("WRAPPED_PAYLOAD_CIPHERTEXT_CANONICALITY_OR_LENGTH_INVALID")
    if "stored_payload_byte_length" in payload or "stored_payload_sha256" in payload:
        errors.append("WRAPPED_PAYLOAD_SELF_HASH_OR_EXTERNAL_STORED_PINS_FORBIDDEN")
    if canonical_v1_bytes(payload) != model.get("stored_raw"):
        errors.append("WRAPPED_PAYLOAD_RAW_NOT_CANONICAL_OR_MISMATCH")
    # Synthetic transform parity; never a claim about RSA-OAEP/AES-GCM production.
    keystream = synthetic_stream(b"aes-gcm-parity:" + (nonce or b"") + model.get("dek", b""), len(model.get("logical_raw", b"")))
    recovered = bytes(left ^ right for left, right in zip(cipher or b"", keystream))
    if recovered != model.get("logical_raw") or sha256_hex(recovered) != payload.get("logical_payload_sha256"):
        errors.append("WRAPPED_PAYLOAD_SYNTHETIC_ROUNDTRIP_OR_LOGICAL_PIN_INVALID")
    expected_tag = hmac.new(model.get("dek", b"") + (nonce or b""), b"ITEM267_TEST_ONLY_GCM_TAG_PARITY\x00" + wrap_aad(payload) + (cipher or b""), hashlib.sha256).digest()[:16]
    if tag is not None and not hmac.compare_digest(tag, expected_tag):
        errors.append("WRAPPED_PAYLOAD_SYNTHETIC_TAG_OR_AAD_INVALID")
    return sorted(set(errors))


def make_copies(fact_id: str, stored_raw: bytes, *, primary_first: bool = True) -> list[dict[str, Any]]:
    entries = []
    ids = ["10000000-0000-4000-8000-000000000101", "10000000-0000-4000-8000-000000000102"]
    volumes = ["20000000-0000-4000-8000-000000000201", "20000000-0000-4000-8000-000000000202"]
    for index, (copy_id, volume_id) in enumerate(zip(ids, volumes)):
        entries.append({
            "copy_id": copy_id, "copy_role": "PRIMARY" if index == 0 else "SECONDARY_REDUNDANT",
            "volume_or_medium_token": volume_token(volume_id),
            "manifest_ref_token": copy_role(fact_id, copy_id, "manifest"),
            "creation_receipt_ref_token": copy_role(fact_id, copy_id, "creation-receipt"),
            "stored_payload_ref_token": copy_role(fact_id, copy_id, "stored-payload"),
            "audit_entry_ref_token": copy_role(fact_id, copy_id, "audit-entry"),
            "stored_payload_byte_length": len(stored_raw), "stored_payload_sha256": sha256_hex(stored_raw),
        })
    entries.sort(key=lambda row: row["copy_id"].encode("utf-8"))
    if not primary_first:
        entries[0]["copy_role"], entries[1]["copy_role"] = "SECONDARY_REDUNDANT", "PRIMARY"
    return entries


def validate_durable_copies(copies: object, stored_raw: bytes, fact_id: str) -> list[str]:
    errors: list[str] = []
    required = {"copy_id", "copy_role", "volume_or_medium_token", "manifest_ref_token", "creation_receipt_ref_token", "stored_payload_ref_token", "audit_entry_ref_token", "stored_payload_byte_length", "stored_payload_sha256"}
    if type(copies) is not list or len(copies) < 2:
        return ["DURABLE_COPIES_REQUIRE_AT_LEAST_TWO"]
    ids = [row.get("copy_id") for row in copies if type(row) is dict]
    if ids != sorted(ids, key=lambda value: str(value).encode("utf-8")) or len(ids) != len(set(ids)):
        errors.append("DURABLE_COPIES_COPY_ID_SORT_OR_UNIQUENESS_INVALID")
    volumes = [row.get("volume_or_medium_token") for row in copies if type(row) is dict]
    if len(volumes) != len(set(volumes)) or any(not type(value) is str or VOLUME_RE.fullmatch(value) is None for value in volumes):
        errors.append("DURABLE_COPIES_VOLUME_TOKEN_UNIQUE_OR_GRAMMAR_INVALID")
    if sum(type(row) is dict and row.get("copy_role") == "PRIMARY" for row in copies) != 1 or any(type(row) is not dict or row.get("copy_role") not in {"PRIMARY", "SECONDARY_REDUNDANT"} for row in copies):
        errors.append("DURABLE_COPIES_REQUIRE_EXACTLY_ONE_PRIMARY_AND_CLOSED_ROLE")
    for row in copies:
        if type(row) is not dict or set(row) != required:
            errors.append("DURABLE_COPY_CLOSED_SCHEMA_INVALID")
            continue
        if not is_uuid4(row["copy_id"]):
            errors.append("DURABLE_COPY_ID_UUIDV4_INVALID")
        roles = (
            ("manifest_ref_token", "manifest"), ("creation_receipt_ref_token", "creation-receipt"),
            ("stored_payload_ref_token", "stored-payload"), ("audit_entry_ref_token", "audit-entry"),
        )
        if any(row.get(field) != copy_role(fact_id, str(row.get("copy_id")), role) for field, role in roles):
            errors.append("DURABLE_COPY_ROLE_TOKEN_FACT_OR_VALUE_MISMATCH")
        if row.get("stored_payload_byte_length") != len(stored_raw) or row.get("stored_payload_sha256") != sha256_hex(stored_raw):
            errors.append("DURABLE_COPY_STORED_RAW_PIN_MISMATCH")
    return sorted(set(errors))


COPY_SET_DOMAIN = b"adbflow.owner_backup.copy_set.v1"


def copy_set_digest(copies: list[dict[str, Any]]) -> str:
    ordered = sorted(copies, key=lambda row: row["copy_id"].encode("utf-8"))
    return sha256_hex(COPY_SET_DOMAIN + b"\x00" + canonical_v1_bytes(ordered))


def make_durability_observations(copies: list[dict[str, Any]], stored_raw: bytes) -> list[dict[str, Any]]:
    return [{
        "copy_id": row["copy_id"], "volume_or_medium_token": row["volume_or_medium_token"],
        "payload_write_completed": True, "payload_file_fsync_observed": True,
        "directory_metadata_flush_observed": True, "reopen_read_byte_length": len(stored_raw),
        "reopen_read_sha256": sha256_hex(stored_raw), "reopen_identity_match": True,
        "medium_profile": PROFILE_P1,
    } for row in sorted(copies, key=lambda item: item["copy_id"].encode("utf-8"))]


def validate_durability_observations(observations: object, copies: list[dict[str, Any]], stored_raw: bytes) -> list[str]:
    errors: list[str] = []
    fields = {"copy_id", "volume_or_medium_token", "payload_write_completed", "payload_file_fsync_observed", "directory_metadata_flush_observed", "reopen_read_byte_length", "reopen_read_sha256", "reopen_identity_match", "medium_profile"}
    if type(observations) is not list or len(observations) != len(copies) or len(observations) < 2:
        return ["DURABILITY_OBSERVATIONS_REQUIRE_ONE_ROW_PER_COPY"]
    obs_ids = [row.get("copy_id") for row in observations if type(row) is dict]
    expected_ids = [row["copy_id"] for row in copies]
    if obs_ids != sorted(obs_ids, key=lambda value: str(value).encode("utf-8")) or obs_ids != expected_ids:
        errors.append("DURABILITY_OBSERVATIONS_SORT_OR_COPY_SET_MISMATCH")
    copy_by_id = {row["copy_id"]: row for row in copies}
    for row in observations:
        if type(row) is not dict or set(row) != fields:
            errors.append("DURABILITY_OBSERVATION_CLOSED_SCHEMA_INVALID")
            continue
        copy_row = copy_by_id.get(row.get("copy_id"))
        if copy_row is None or row.get("volume_or_medium_token") != copy_row.get("volume_or_medium_token"):
            errors.append("DURABILITY_COPY_OR_VOLUME_MISMATCH")
        booleans = ("payload_write_completed", "payload_file_fsync_observed", "directory_metadata_flush_observed", "reopen_identity_match")
        if any(type(row.get(key)) is not bool for key in booleans):
            errors.append("DURABILITY_BOOLEAN_TYPE_INVALID")
        elif any(row.get(key) is not True for key in booleans):
            errors.append("DURABILITY_OBSERVATION_FALSE_OR_INCOMPLETE_BLOCKS_SUCCESS")
        if row.get("medium_profile") != PROFILE_P1 or row.get("reopen_read_byte_length") != len(stored_raw) or row.get("reopen_read_sha256") != sha256_hex(stored_raw):
            errors.append("DURABILITY_PROFILE_OR_REOPEN_PIN_MISMATCH")
    return sorted(set(errors))


def durability_failure_mapping(*, write_attempted: bool, detail: str) -> dict[str, Any]:
    if detail in {"FSYNC_FALSE", "DIRECTORY_FLUSH_FALSE", "REOPEN_MISMATCH", "OBSERVATION_MISSING"}:
        return {
            "result_state": "FAIL", "reason_code": "BACKUP_VERIFICATION_FAILED", "exit_code": 30,
            "durability_observation_verified": False, "write_dispatched": bool(write_attempted),
            "observed_transition": bool(write_attempted), "created_new": False,
        }
    return {
        "result_state": "FAIL", "reason_code": "INTERNAL_ERROR", "exit_code": 30,
        "durability_observation_verified": False, "write_dispatched": bool(write_attempted),
        "observed_transition": bool(write_attempted), "created_new": False,
    }


KEY_ROLES = ("OWNER_ADMIN", "BACKUP_SOURCE", "WRAP_KEY")
KEY_PROVIDERS = ("WINDOWS_CNG_NONEXPORTABLE", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE")
KEY_PROVIDER_PROFILES = (
    "WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1", "WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1",
    "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1",
)


def make_key_model(role: str, *, label: str, key_id_seed: bytes, protection: str = "WINDOWS_CNG_NONEXPORTABLE") -> dict[str, Any]:
    public = sha256_hex(b"ITEM267_TEST_ONLY_PUBLIC_SPKI\x00" + label.encode("ascii")) + b"TEST_ONLY_PUBLIC_DER".hex()
    key_id = sha256_hex(public.encode("ascii"))
    return {
        "key_role": role, "key_id": key_id, "public_key_der_spki_b64url": b64url_encode(public.encode("ascii")),
        "key_protection_profile": protection, "private_key_exportable": False, "private_key_readable_by_runtime": False,
        "algorithm": "RSA" if role == "WRAP_KEY" else "ECDSA_P256",
        "modulus_bits": 3072 if role == "WRAP_KEY" else None, "public_exponent": 65537 if role == "WRAP_KEY" else None,
        "test_only": True, "production_eligible": False,
    }


def validate_three_role_keys(keys: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    if len(keys) != 3 or {row.get("key_role") for row in keys} != set(KEY_ROLES):
        return ["THREE_DISTINCT_OWNER_KEY_ROLES_REQUIRED"]
    key_ids = [row.get("key_id") for row in keys]
    spkis = [row.get("public_key_der_spki_b64url") for row in keys]
    if len(set(key_ids)) != 3 or len(set(spkis)) != 3:
        errors.append("OWNER_ADMIN_SOURCE_WRAP_KEYS_MUST_BE_PAIRWISE_DISTINCT")
    for row in keys:
        role = row.get("key_role")
        if row.get("private_key_exportable") is not False or row.get("private_key_readable_by_runtime") is not False:
            errors.append("OWNER_KEY_EXPORT_OR_RUNTIME_READABILITY_FORBIDDEN:" + str(role))
        if row.get("key_protection_profile") not in KEY_PROVIDERS or row.get("key_protection_profile") is None:
            errors.append("KEY_PROTECTION_PROVIDER_INVALID:" + str(role))
        if role == "WRAP_KEY":
            if row.get("algorithm") != "RSA" or row.get("modulus_bits") != 3072 or row.get("public_exponent") != 65537 or row.get("key_protection_profile") not in {"WINDOWS_CNG_NONEXPORTABLE", "OWNER_APPROVED_EQUIVALENT_KEY_SERVICE"}:
                errors.append("WRAP_KEY_RSA3072_E65537_NONEXPORTABLE_INVALID")
        else:
            if row.get("algorithm") != "ECDSA_P256" or row.get("modulus_bits") is not None or row.get("public_exponent") is not None:
                errors.append("ADMIN_OR_SOURCE_KEY_ECDSA_P256_PROFILE_INVALID")
        if not is_hex64(row.get("key_id")) or b64url_decode(row.get("public_key_der_spki_b64url")) is None:
            errors.append("KEY_ID_OR_PUBLIC_SPKI_B64URL_INVALID")
    return sorted(set(errors))


CUSTODY_FIELDS = {
    "evidence_id", "record_type", "schema_version", "contract_id", "key_id", "key_role", "provider",
    "provider_profile", "public_key_der_spki_sha256", "private_key_exportable", "private_key_readable_by_runtime",
    "provider_attestation_type", "provider_attestation_byte_length", "provider_attestation_sha256",
    "issued_at", "valid_until", "never_public",
}


def make_custody_evidence(key: dict[str, Any], evidence_id: str) -> tuple[dict[str, Any], bytes]:
    spki = b64url_decode(key["public_key_der_spki_b64url"])
    attestation = b"ITEM267_TEST_ONLY_OPAQUE_PROVIDER_ATTESTATION\x00" + key["key_role"].encode("ascii")
    profile = "WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1" if key["key_role"] == "WRAP_KEY" else "WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1"
    record = {
        "evidence_id": evidence_id, "record_type": "owner_backup_key_custody_evidence",
        "schema_version": "owner_backup_key_custody_evidence.v1", "contract_id": R3_CONTRACT_ID,
        "key_id": key["key_id"], "key_role": key["key_role"], "provider": key["key_protection_profile"],
        "provider_profile": profile, "public_key_der_spki_sha256": sha256_hex(spki),
        "private_key_exportable": False, "private_key_readable_by_runtime": False,
        "provider_attestation_type": "WINDOWS_CNG_NONEXPORTABLE_POLICY",
        "provider_attestation_byte_length": len(attestation), "provider_attestation_sha256": sha256_hex(attestation),
        "issued_at": "2026-12-30T00:00:00.000000Z", "valid_until": "2027-12-30T00:00:00.000000Z", "never_public": True,
    }
    return record, attestation


def validate_custody_evidence(record: object, attestation: bytes, key: dict[str, Any]) -> list[str]:
    if type(record) is not dict or set(record) != CUSTODY_FIELDS:
        return ["KEY_CUSTODY_EVIDENCE_CLOSED_SCHEMA_INVALID"]
    errors: list[str] = []
    if record.get("record_type") != "owner_backup_key_custody_evidence" or record.get("schema_version") != "owner_backup_key_custody_evidence.v1" or record.get("contract_id") != R3_CONTRACT_ID or record.get("never_public") is not True:
        errors.append("KEY_CUSTODY_EVIDENCE_IDENTITY_VERSION_INVALID")
    if record.get("key_id") != key.get("key_id") or record.get("key_role") != key.get("key_role") or record.get("provider") not in KEY_PROVIDERS or record.get("provider_profile") not in KEY_PROVIDER_PROFILES:
        errors.append("KEY_CUSTODY_EVIDENCE_ROLE_PROVIDER_PROFILE_MISMATCH")
    if record.get("provider_attestation_byte_length") != len(attestation) or record.get("provider_attestation_sha256") != sha256_hex(attestation):
        errors.append("KEY_CUSTODY_EVIDENCE_OPAQUE_ATTESTATION_PIN_MISMATCH")
    if record.get("private_key_exportable") is not False or record.get("private_key_readable_by_runtime") is not False:
        errors.append("KEY_CUSTODY_EVIDENCE_NONEXPORTABLE_RUNTIME_FALSE_REQUIRED")
    try:
        if not utc_micro(record.get("issued_at")) < utc_micro(record.get("valid_until")):
            errors.append("KEY_CUSTODY_EVIDENCE_WINDOW_NOT_INCREASING")
    except Exception:
        errors.append("KEY_CUSTODY_EVIDENCE_TIME_INVALID")
    return sorted(set(errors))


DECISION_FIELDS = {
    "record_type", "schema_version", "contract_id", "authorization_decision_id", "decision_nonce",
    "actor_kind", "actor_binding_digest", "state_root_binding_digest", "installation_binding_digest",
    "authorization_source", "operation_scope", "qa_harness_ref", "single_transaction", "confirmation_text",
    "issued_at", "expires_at", "never_public", "owner_admin_key_id", "owner_admin_signature_b64url",
}
DECISION_SIGN_DOMAIN = b"adbflow.owner_backup.authorization_decision.v1"
DECISION_TOKEN_DOMAIN = b"adbflow.owner_backup.authorization_decision_token.v1"
NONCE_HASH_DOMAIN = b"adbflow.owner_backup.decision_nonce.v1"


def synth_sign(label: str, domain: bytes, raw: bytes) -> str:
    key = hashlib.sha256(b"ITEM267_TEST_ONLY_SYNTHETIC_KEY\x00" + label.encode("ascii")).digest()
    return b64url_encode(hmac.new(key, domain + b"\x00" + raw, hashlib.sha256).digest())


def synth_verify(label: str, domain: bytes, raw: bytes, signature: object) -> bool:
    return type(signature) is str and hmac.compare_digest(signature, synth_sign(label, domain, raw))


def make_owner_decision(*, decision_id: str, admin_key_id: str = "4" * 64, nonce_seed: bytes = b"ITEM267_TEST_ONLY_DECISION_NONCE") -> dict[str, Any]:
    nonce = hashlib.sha256(nonce_seed).digest()
    record = {
        "record_type": "owner_pre_r1_authorization_decision",
        "schema_version": "owner_pre_r1_authorization_decision.v1", "contract_id": R3_CONTRACT_ID,
        "authorization_decision_id": decision_id, "decision_nonce": b64url_encode(nonce),
        "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": "5" * 64,
        "state_root_binding_digest": "6" * 64, "installation_binding_digest": "7" * 64,
        "authorization_source": "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", "operation_scope": OPERATION_PRE_R1,
        "qa_harness_ref": None, "single_transaction": True,
        "confirmation_text": "CONFIRM_OWNER_PRE_R1_AUTHORIZATION_DECISION",
        "issued_at": "2026-12-30T08:30:00.000000Z", "expires_at": "2026-12-30T10:30:00.000000Z",
        "never_public": True, "owner_admin_key_id": admin_key_id, "owner_admin_signature_b64url": "",
    }
    core = {key: value for key, value in record.items() if key != "owner_admin_signature_b64url"}
    record["owner_admin_signature_b64url"] = synth_sign("OWNER_ADMIN", DECISION_SIGN_DOMAIN, canonical_v1_bytes(core))
    return record


def decision_token_sha256(record: dict[str, Any]) -> str:
    if set(record) != DECISION_FIELDS:
        raise ValueError("OWNER_DECISION_CLOSED_SCHEMA_INVALID")
    return sha256_hex(DECISION_TOKEN_DOMAIN + b"\x00" + canonical_v1_bytes(record))


def decision_nonce_sha256(record: dict[str, Any]) -> str:
    nonce = b64url_decode(record.get("decision_nonce"))
    if nonce is None or len(nonce) != 32:
        raise ValueError("DECISION_NONCE_NOT_CANONICAL_32_BYTES")
    return sha256_hex(NONCE_HASH_DOMAIN + b"\x00" + nonce)


def validate_owner_decision(record: object, *, now: str = "2026-12-30T09:00:00.000000Z", expected_admin_key_id: str = "4" * 64) -> list[str]:
    if type(record) is not dict or set(record) != DECISION_FIELDS:
        return ["OWNER_DECISION_CLOSED_SCHEMA_INVALID"]
    errors: list[str] = []
    if record.get("record_type") != "owner_pre_r1_authorization_decision" or record.get("schema_version") != "owner_pre_r1_authorization_decision.v1" or record.get("contract_id") != R3_CONTRACT_ID:
        errors.append("OWNER_DECISION_IDENTITY_VERSION_INVALID")
    if not is_uuid4(record.get("authorization_decision_id")):
        errors.append("OWNER_DECISION_ID_UUIDV4_INVALID")
    nonce = b64url_decode(record.get("decision_nonce"))
    if nonce is None or len(nonce) != 32:
        errors.append("OWNER_DECISION_NONCE_NOT_CANONICAL_32_BYTES")
    if record.get("actor_kind") != "STATE_ROOT_OWNER" or record.get("authorization_source") != "REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP" or record.get("operation_scope") != OPERATION_PRE_R1 or record.get("qa_harness_ref") is not None:
        errors.append("OWNER_DECISION_ACTOR_SOURCE_SCOPE_INVALID")
    if record.get("single_transaction") is not True or record.get("never_public") is not True or record.get("confirmation_text") != "CONFIRM_OWNER_PRE_R1_AUTHORIZATION_DECISION":
        errors.append("OWNER_DECISION_FLAG_OR_CONFIRMATION_INVALID")
    if record.get("owner_admin_key_id") != expected_admin_key_id or not is_hex64(record.get("owner_admin_key_id")):
        errors.append("OWNER_DECISION_ADMIN_KEY_ID_MISMATCH")
    core = {key: value for key, value in record.items() if key != "owner_admin_signature_b64url"}
    if not synth_verify("OWNER_ADMIN", DECISION_SIGN_DOMAIN, canonical_v1_bytes(core), record.get("owner_admin_signature_b64url")):
        errors.append("OWNER_DECISION_SYNTHETIC_SIGNATURE_INVALID")
    try:
        issued, expires, current = utc_micro(record.get("issued_at")), utc_micro(record.get("expires_at")), utc_micro(now)
        if not issued < expires or not issued <= current < expires:
            errors.append("OWNER_DECISION_OUTSIDE_HALF_OPEN_WINDOW")
    except Exception:
        errors.append("OWNER_DECISION_TIME_INVALID")
    return sorted(set(errors))


class TestOnlyNonceLedger:
    def __init__(self) -> None:
        self._entries: dict[str, dict[str, Any]] = {}

    def consume(self, record: dict[str, Any]) -> dict[str, Any]:
        token = decision_token_sha256(record)
        nonce_hash = decision_nonce_sha256(record)
        key = record["actor_binding_digest"] + "|" + record["authorization_source"] + "|" + record["operation_scope"] + "|" + nonce_hash
        if key in self._entries:
            return {"status": "REJECTED", "reason": "OWNER_NONCE_ALREADY_USED", "writes": 0}
        self._entries[key] = {"authorization_decision_id": record["authorization_decision_id"], "token": token}
        return {"status": "CREATED", "writes": 1}


class TestOnlyStateUseLedger:
    def __init__(self) -> None:
        self._entries: dict[str, dict[str, Any]] = {}

    def use(self, record: dict[str, Any], *, journal_id: str, authorization_record_id: str) -> dict[str, Any]:
        token = decision_token_sha256(record)
        entry = {
            "token_sha256": token, "authorization_decision_id": record["authorization_decision_id"],
            "authorization_record_id": authorization_record_id, "journal_id": journal_id,
            "used_at": "2026-12-30T09:00:00.000000Z", "never_public": True,
        }
        existing = self._entries.get(token)
        if existing is not None:
            return {"status": "REJECTED", "reason": "STATE_AUTHORIZATION_TOKEN_ALREADY_USED", "writes": 0, "existing": existing}
        self._entries[token] = entry
        return {"status": "CREATED", "writes": 1, "entry": entry}


def validate_authority_epoch(state: object, pin: object) -> list[str]:
    if state == "PINNED":
        return [] if type(pin) is int and pin >= 0 else ["AUTHORITY_EPOCH_PINNED_REQUIRES_NONNEGATIVE_INTEGER"]
    if state == "UNINITIALIZED_VERIFIED":
        return [] if pin is None else ["AUTHORITY_EPOCH_UNINITIALIZED_REQUIRES_NULL_PIN"]
    return ["AUTHORITY_EPOCH_STATE_NOT_CLOSED_ENUM"]


def journal_revision_ref(journal_id: str, revision: int, raw: bytes) -> str:
    if not is_uuid4(journal_id) or type(revision) is not int or revision < 1:
        raise ValueError("JOURNAL_REVISION_IDENTITY_INVALID")
    return "auth/journal-revisions/" + journal_id + "/" + str(revision) + "-" + sha256_hex(raw) + ".json"


def validate_previous_journal_pin(pin: object, *, journal_id: str, current_revision: int, previous_raw: bytes | None = None) -> list[str]:
    if current_revision == 1:
        return [] if pin is None else ["REVISION_1_PREVIOUS_JOURNAL_PIN_MUST_BE_NULL"]
    fields = {"journal_id", "revision", "journal_revision_ref", "raw_byte_length", "raw_sha256"}
    if type(pin) is not dict or set(pin) != fields:
        return ["PREVIOUS_JOURNAL_PIN_CLOSED_SCHEMA_INVALID"]
    errors: list[str] = []
    if pin.get("journal_id") != journal_id or pin.get("revision") != current_revision - 1:
        errors.append("PREVIOUS_JOURNAL_PIN_IDENTITY_OR_REVISION_MISMATCH")
    if previous_raw is not None:
        expected_ref = journal_revision_ref(journal_id, current_revision - 1, previous_raw)
        if pin.get("raw_byte_length") != len(previous_raw) or pin.get("raw_sha256") != sha256_hex(previous_raw) or pin.get("journal_revision_ref") != expected_ref:
            errors.append("PREVIOUS_JOURNAL_PIN_RAW_REF_MISMATCH")
    elif type(pin.get("journal_revision_ref")) is not str or not pin["journal_revision_ref"].startswith("auth/journal-revisions/" + journal_id + "/" + str(current_revision - 1) + "-"):
        errors.append("PREVIOUS_JOURNAL_PIN_REF_PATH_INVALID")
    return sorted(set(errors))


PLANNED_CONSUMPTION_DIGEST_INPUT = "EXACT_COMMITTED_CONSUMPTION_JSON_V1_BYTES_SHA256"


def make_consumption_state(*, event_id: str, consumption_raw: bytes, authored: bool) -> dict[str, Any]:
    consumption_sha = sha256_hex(consumption_raw)
    return {
        "consumption_binding_state": "CONSUMPTION_AUTHORED" if authored else "PLANNED_BEFORE_CONSUMPTION",
        "planned_consumption_event_id": event_id, "planned_consumption_ref": "r3consumption:" + event_id,
        "planned_consumption_byte_length": len(consumption_raw), "planned_consumption_sha256": consumption_sha,
        "planned_consumption_digest_input": PLANNED_CONSUMPTION_DIGEST_INPUT,
        "authored_consumption_event_id": event_id if authored else None,
        "authored_consumption_ref": ("r3consumption:" + event_id) if authored else None,
        "authored_consumption_byte_length": len(consumption_raw) if authored else None,
        "authored_consumption_sha256": consumption_sha if authored else None,
        "backup_consumed_at": "2026-12-30T08:50:00.000000Z" if authored else None,
    }


def validate_consumption_state(state: dict[str, Any], consumption_raw: bytes) -> list[str]:
    errors: list[str] = []
    binding = state.get("consumption_binding_state")
    if binding not in {"PLANNED_BEFORE_CONSUMPTION", "CONSUMPTION_WRITE_PENDING", "CONSUMPTION_AUTHORED"}:
        errors.append("CONSUMPTION_BINDING_STATE_INVALID")
    planned_id = state.get("planned_consumption_event_id")
    if not is_uuid4(planned_id) or state.get("planned_consumption_ref") != "r3consumption:" + str(planned_id):
        errors.append("PLANNED_CONSUMPTION_ID_OR_REF_INVALID")
    if state.get("planned_consumption_byte_length") != len(consumption_raw) or state.get("planned_consumption_sha256") != sha256_hex(consumption_raw):
        errors.append("PLANNED_CONSUMPTION_RAW_PIN_MISMATCH")
    if state.get("planned_consumption_digest_input") != PLANNED_CONSUMPTION_DIGEST_INPUT:
        errors.append("PLANNED_CONSUMPTION_DIGEST_INPUT_INVALID")
    authored_fields = ("authored_consumption_event_id", "authored_consumption_ref", "authored_consumption_byte_length", "authored_consumption_sha256", "backup_consumed_at")
    if binding == "CONSUMPTION_AUTHORED":
        if any(state.get(field) is None for field in authored_fields):
            errors.append("AUTHORED_CONSUMPTION_FIELDS_MUST_ALL_BE_NONNULL")
        planned = (planned_id, state.get("planned_consumption_ref"), state.get("planned_consumption_byte_length"), state.get("planned_consumption_sha256"))
        authored = tuple(state.get(field) for field in ("authored_consumption_event_id", "authored_consumption_ref", "authored_consumption_byte_length", "authored_consumption_sha256"))
        if authored != planned:
            errors.append("AUTHORED_CONSUMPTION_MUST_MATCH_PLANNED_ID_REF_BYTES_SHA")
    elif any(state.get(field) is not None for field in authored_fields):
        errors.append("UNAUTHORED_CONSUMPTION_FIELDS_MUST_BE_NULL")
    return sorted(set(errors))


CONSUMPTION_SUBJECT_DIGEST_INPUTS = {"PRE_R1_KEY_UPGRADE_PROOF": "EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256", "MIGRATION_BACKUP_EVIDENCE": "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256"}


def validate_consumption_subject_branch(record: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    subject_kind = record.get("subject_kind")
    if subject_kind not in CONSUMPTION_SUBJECT_DIGEST_INPUTS:
        errors.append("CONSUMPTION_SUBJECT_KIND_INVALID")
    elif record.get("subject_digest_input") != CONSUMPTION_SUBJECT_DIGEST_INPUTS[subject_kind]:
        errors.append("CONSUMPTION_SUBJECT_DIGEST_INPUT_BRANCH_MISMATCH")
    expected_op = OPERATION_PRE_R1 if subject_kind == CONSUMPTION_PRE_R1 else OPERATION_MIGRATION
    if record.get("operation_kind") != expected_op:
        errors.append("CONSUMPTION_OPERATION_KIND_MAPPING_MISMATCH")
    if record.get("rollback_releases_consumption") is not False or record.get("actor_kind") != "STATE_ROOT_OWNER" or record.get("qa_harness_ref") is not None:
        errors.append("CONSUMPTION_OWNER_ONLY_NO_RELEASE_BOUNDARY_INVALID")
    if not is_uuid4(record.get("subject_id")) or not is_uuid4(record.get("journal_id")) or not is_uuid4(record.get("consumption_event_id")):
        errors.append("CONSUMPTION_UUID4_IDENTITY_INVALID")
    return sorted(set(errors))


AUDIT_ENTRY_DRAFT_FIELDS = {
    "record_type", "schema_version", "contract_id", "source_anchor_id", "ceremony_id", "ceremony_nonce",
    "ceremony_sequence", "receipt_id", "receipt_byte_length", "receipt_sha256", "previous_audit_entry_sha256",
    "audit_sequence", "appended_at", "never_public", "copy_set_digest", "owner_admin_key_id",
    "owner_trust_registry_signature_sha256", "wrapped_payload_profile_id", "wrapped_payload_profile_version",
    "wrapped_payload_algorithm",
}


def audit_entry_gap_analysis() -> dict[str, Any]:
    defined = "audit_entry_id" in AUDIT_ENTRY_DRAFT_FIELDS
    return {"draft_required_fields": sorted(AUDIT_ENTRY_DRAFT_FIELDS), "defines_audit_entry_id": defined, "r3audit_token_requires_audit_entry_id": True, "defines_r3audit_fixed_path": False, "residual": None if defined else "V03-GAP-02"}


RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL", "CLOCK$"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}
RELROOT_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def validate_relative_root(value: object) -> list[str]:
    if type(value) is not str or not value or value.startswith("/") or value.endswith("/") or "\\" in value or ":" in value:
        return ["RELROOT_NOT_RELATIVE_POSIX"]
    parts = value.split("/")
    if not 1 <= len(parts) <= 8:
        return ["RELROOT_SEGMENT_COUNT_OUT_OF_RANGE"]
    errors: list[str] = []
    for part in parts:
        if RELROOT_SEGMENT_RE.fullmatch(part) is None or part in {".", ".."} or part.endswith((".", " ")):
            errors.append("RELROOT_SEGMENT_GRAMMAR_INVALID:" + part)
        if part.split(".", 1)[0].upper() in RESERVED_NAMES:
            errors.append("RELROOT_WINDOWS_RESERVED_NAME:" + part)
    return sorted(set(errors))


def make_root_descriptor(root_id: str, admin_key_id: str) -> dict[str, Any]:
    record = {
        "record_type": "owner_backup_source_root_descriptor",
        "schema_version": "OWNER_PROTECTED_FIXED_LOCAL_BACKUP_ROOT_V1.v1", "contract_id": R3_CONTRACT_ID,
        "owner_backup_source_root_id": root_id,
        "owner_backup_source_root_profile": "OWNER_PROTECTED_FIXED_LOCAL_BACKUP_ROOT_V1",
        "owner_backup_source_fixed_volume_token": volume_token("30000000-0000-4000-8000-000000000301"),
        "owner_backup_source_fixed_relative_root": "AdbFlow/TrustedBackup",
        "runtime_access": "READ_ONLY", "owner_acl_only": True, "independent_of_runtime_state_root": True,
        "minimum_independent_copies": 2, "retention_policy_id": POLICY["retention_policy_id"],
        "owner_recovery_policy": POLICY["owner_recovery_policy"], "never_public": True,
        "owner_admin_key_id": admin_key_id, "owner_admin_signature_b64url": "",
    }
    core = {key: value for key, value in record.items() if key != "owner_admin_signature_b64url"}
    record["owner_admin_signature_b64url"] = synth_sign("OWNER_ADMIN", b"adbflow.owner_backup.source_root_descriptor.v1", canonical_v1_bytes(core))
    return record


ROOT_DESCRIPTOR_FIELDS = {
    "record_type", "schema_version", "contract_id", "owner_backup_source_root_id",
    "owner_backup_source_root_profile", "owner_backup_source_fixed_volume_token",
    "owner_backup_source_fixed_relative_root", "runtime_access", "owner_acl_only",
    "independent_of_runtime_state_root", "minimum_independent_copies", "retention_policy_id",
    "owner_recovery_policy", "never_public", "owner_admin_key_id", "owner_admin_signature_b64url",
}


def validate_root_descriptor(record: object, *, admin_key_id: str) -> list[str]:
    if type(record) is not dict or set(record) != ROOT_DESCRIPTOR_FIELDS:
        return ["ROOT_DESCRIPTOR_CLOSED_SCHEMA_INVALID"]
    errors: list[str] = []
    if not is_uuid4(record.get("owner_backup_source_root_id")) or record.get("owner_backup_source_root_profile") != "OWNER_PROTECTED_FIXED_LOCAL_BACKUP_ROOT_V1" or VOLUME_RE.fullmatch(str(record.get("owner_backup_source_fixed_volume_token"))) is None:
        errors.append("ROOT_DESCRIPTOR_ID_PROFILE_OR_VOLUME_INVALID")
    errors.extend(validate_relative_root(record.get("owner_backup_source_fixed_relative_root")))
    if record.get("runtime_access") != "READ_ONLY" or record.get("owner_acl_only") is not True or record.get("independent_of_runtime_state_root") is not True or record.get("minimum_independent_copies") != 2 or record.get("retention_policy_id") != POLICY["retention_policy_id"] or record.get("owner_recovery_policy") != POLICY["owner_recovery_policy"] or record.get("never_public") is not True:
        errors.append("ROOT_DESCRIPTOR_OWNER_READONLY_COPY_RETENTION_FLAG_INVALID")
    if record.get("owner_admin_key_id") != admin_key_id:
        errors.append("ROOT_DESCRIPTOR_ADMIN_KEY_ID_MISMATCH")
    core = {key: value for key, value in record.items() if key != "owner_admin_signature_b64url"}
    if not synth_verify("OWNER_ADMIN", b"adbflow.owner_backup.source_root_descriptor.v1", canonical_v1_bytes(core), record.get("owner_admin_signature_b64url")):
        errors.append("ROOT_DESCRIPTOR_SYNTHETIC_SIGNATURE_INVALID")
    return sorted(set(errors))


ROOT_BINDING_DOMAIN = b"adbflow.owner_backup.source_root_binding.v1"


def root_binding_digest(descriptor: dict[str, Any], descriptor_raw: bytes) -> str:
    fields = {
        "schema_version": descriptor["schema_version"], "owner_backup_source_root_id": descriptor["owner_backup_source_root_id"],
        "owner_backup_source_root_profile": descriptor["owner_backup_source_root_profile"],
        "owner_backup_source_fixed_volume_token": descriptor["owner_backup_source_fixed_volume_token"],
        "owner_backup_source_fixed_relative_root": descriptor["owner_backup_source_fixed_relative_root"],
        "owner_backup_source_descriptor_byte_length": len(descriptor_raw),
        "owner_backup_source_descriptor_sha256": sha256_hex(descriptor_raw),
        "owner_admin_key_id": descriptor["owner_admin_key_id"], "retention_policy_id": descriptor["retention_policy_id"],
        "owner_recovery_policy": descriptor["owner_recovery_policy"],
    }
    return sha256_hex(ROOT_BINDING_DOMAIN + b"\x00" + canonical_v1_bytes(fields))


RECOVERY_FIELDS = {"recovery_id", "schema_version", "contract_id", "prior_backup_fact_id", "new_backup_fact_id", "reason", "recovery_authorization_nonce", "confirmation_text", "ceremony_id", "ceremony_nonce", "authorized_at", "owner_admin_key_id", "owner_admin_signature_b64url", "never_public"}
RECOVERY_DOMAIN = b"adbflow.owner_backup.recovery_record.v1"


def make_recovery_record(prior_fact: str, new_fact: str, admin_key_id: str) -> dict[str, Any]:
    record = {
        "recovery_id": "40000000-0000-4000-8000-000000000401", "schema_version": "owner_trusted_backup_recovery_record.v1",
        "contract_id": R3_CONTRACT_ID, "prior_backup_fact_id": prior_fact, "new_backup_fact_id": new_fact,
        "reason": "OWNER_KEY_LOST", "recovery_authorization_nonce": b64url_encode(hashlib.sha256(b"ITEM267_TEST_ONLY_RECOVERY_NONCE").digest()),
        "confirmation_text": "CONFIRM_OWNER_OFFLINE_BACKUP_RECOVERY_REAUTHORIZATION",
        "ceremony_id": "40000000-0000-4000-8000-000000000402",
        "ceremony_nonce": b64url_encode(hashlib.sha256(b"ITEM267_TEST_ONLY_RECOVERY_CEREMONY").digest()),
        "authorized_at": "2026-12-30T09:10:00.000000Z", "owner_admin_key_id": admin_key_id,
        "owner_admin_signature_b64url": "", "never_public": True,
    }
    core = {key: value for key, value in record.items() if key != "owner_admin_signature_b64url"}
    record["owner_admin_signature_b64url"] = synth_sign("OWNER_ADMIN", RECOVERY_DOMAIN, canonical_v1_bytes(core))
    return record


def validate_recovery_record(record: object, *, prior_nonces: set[str] | None = None) -> list[str]:
    if type(record) is not dict or set(record) != RECOVERY_FIELDS:
        return ["RECOVERY_RECORD_CLOSED_SCHEMA_INVALID"]
    errors: list[str] = []
    if not is_uuid4(record.get("recovery_id")) or not is_uuid4(record.get("prior_backup_fact_id")) or not is_uuid4(record.get("new_backup_fact_id")) or record.get("prior_backup_fact_id") == record.get("new_backup_fact_id"):
        errors.append("RECOVERY_UUID_OR_NEW_FACT_DISTINCTNESS_INVALID")
    if record.get("reason") not in {"OWNER_KEY_LOST", "OWNER_ACCOUNT_CHANGED", "COPY_CORRUPTED", "OWNER_DISASTER_RECOVERY"}:
        errors.append("RECOVERY_REASON_INVALID")
    if record.get("confirmation_text") != "CONFIRM_OWNER_OFFLINE_BACKUP_RECOVERY_REAUTHORIZATION":
        errors.append("RECOVERY_CONFIRMATION_INVALID")
    a, b = b64url_decode(record.get("recovery_authorization_nonce")), b64url_decode(record.get("ceremony_nonce"))
    if a is None or len(a) != 32 or b is None or len(b) != 32:
        errors.append("RECOVERY_NONCE_NOT_CANONICAL_32_BYTES")
    if prior_nonces and record.get("recovery_authorization_nonce") in prior_nonces:
        errors.append("RECOVERY_NONCE_REUSED_FROM_PRIOR_CEREMONY_OR_DECISION")
    core = {key: value for key, value in record.items() if key != "owner_admin_signature_b64url"}
    if not synth_verify("OWNER_ADMIN", RECOVERY_DOMAIN, canonical_v1_bytes(core), record.get("owner_admin_signature_b64url")):
        errors.append("RECOVERY_SYNTHETIC_SIGNATURE_INVALID")
    errors.append("RECOVERY_AUTHORIZATION_NONCE_HAS_NO_DEFINED_CREATE_IF_ABSENT_LEDGER")
    return sorted(set(errors))


RETIREMENT_FIELDS = {"retirement_id", "schema_version", "contract_id", "action", "backup_fact_id", "copy_id", "ceremony_id", "ceremony_nonce", "recorded_at", "retention_policy_id", "retention_not_before", "confirmation_text", "owner_admin_key_id", "owner_admin_signature_b64url", "audit_entry_ref_token", "never_public"}


def validate_retirement_record(record: object, *, now: str) -> list[str]:
    if type(record) is not dict or set(record) != RETIREMENT_FIELDS:
        return ["RETIREMENT_RECORD_CLOSED_SCHEMA_INVALID"]
    errors: list[str] = []
    action = record.get("action")
    if action not in {"RETIRE_FACT", "DESTROY_COPY"}:
        errors.append("RETIREMENT_ACTION_INVALID")
    if action == "DESTROY_COPY" and not is_uuid4(record.get("copy_id")):
        errors.append("DESTROY_COPY_REQUIRES_COPY_ID")
    if action == "RETIRE_FACT" and record.get("copy_id") is not None:
        errors.append("RETIRE_FACT_REQUIRES_NULL_COPY_ID")
    if record.get("confirmation_text") not in {"CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT", "CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION"}:
        errors.append("RETIREMENT_CONFIRMATION_TOKEN_INVALID")
    else:
        errors.append("RETIREMENT_ACTION_TO_CONFIRMATION_MAP_UNFROZEN")
    errors.append("RETIREMENT_OWNER_ADMIN_SIGNATURE_DOMAIN_UNFROZEN")
    errors.append("RETIREMENT_AUDIT_ENTRY_REF_HAS_NO_DEFINED_AUDIT_ENTRY_ID")
    try:
        if utc_micro(record.get("recorded_at")) < utc_micro(record.get("retention_not_before")) or utc_micro(now) < utc_micro(record.get("retention_not_before")):
            errors.append("RETIREMENT_BEFORE_RETENTION_NOT_BEFORE")
    except Exception:
        errors.append("RETIREMENT_TIME_INVALID")
    return sorted(set(errors))


def make_retirement_record(*, act: str, fact_id: str, copy_id: str | None) -> dict[str, Any]:
    return {
        "retirement_id": "50000000-0000-4000-8000-000000000501", "schema_version": "owner_trusted_backup_retirement_record.v1",
        "contract_id": R3_CONTRACT_ID, "action": act, "backup_fact_id": fact_id, "copy_id": copy_id,
        "ceremony_id": "50000000-0000-4000-8000-000000000502",
        "ceremony_nonce": b64url_encode(hashlib.sha256(b"ITEM267_TEST_ONLY_RETIREMENT_CEREMONY").digest()),
        "recorded_at": "2027-01-03T00:00:00.000000Z", "retention_policy_id": POLICY["retention_policy_id"],
        "retention_not_before": "2027-01-02T00:00:00.000000Z",
        "confirmation_text": "CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT" if act == "RETIRE_FACT" else "CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION",
        "owner_admin_key_id": "4" * 64, "owner_admin_signature_b64url": "TEST_ONLY_UNDEFINED_DOMAIN",
        "audit_entry_ref_token": "r3audit:60000000-0000-4000-8000-000000000601", "never_public": True,
    }


def policy_constants() -> dict[str, Any]:
    return {
        "owner_profile": "OWNER_PROTECTED_FIXED_LOCAL_BACKUP_ROOT_V1", "storage_profile": PROFILE_P1,
        "wrap_profile": WRAP_PROFILE, "wrap_profile_version": WRAP_PROFILE_VERSION,
        "wrap_algorithm": WRAP_ALGORITHM, "minimum_independent_copies": 2,
        "retention_policy_id": POLICY["retention_policy_id"], "owner_recovery_policy": POLICY["owner_recovery_policy"],
        "automatic_recovery": False, "old_proof_reconstruction": False, "consumption_release_on_recovery": False,
        "owner_selection": {"C-01": "A", "C-02": "A", "C-03": "A", "C-04": "A", "C-05": "A"},
        "v03_is_draft": True, "real_resources_or_runtime_verified": False,
    }


QA_RESIDUAL_GAPS = {
    "V03-GAP-01": {
        "title": "allowed_purposes order contradicts UTF-8 byte ordering", "severity": "HIGH",
        "clauses": ["R3-TB-006", "R3-TB-010"],
        "finding": "Draft section 2 requires exact [PRE_R1_KEY_UPGRADE, LEGACY_90C_MIGRATION] while calling it UTF-8 byte traversal order; UTF-8 puts LEGACY_90C_MIGRATION before PRE_R1_KEY_UPGRADE.",
        "action": "Choose one rule: listed semantic order [PRE_R1, LEGACY], or ascending UTF-8 [LEGACY, PRE_R1]; update pin schema/vectors consistently.",
    },
    "V03-GAP-02": {
        "title": "r3audit token has no defined audit_entry_id or path", "severity": "HIGH",
        "clauses": ["R3-TB-003", "R3-TB-004", "R3-TB-007", "R3-TB-009", "R3-TB-013"],
        "finding": "Section 3 requires r3audit:<audit_entry_id>, and retirement uses it, but v0.2 audit fields plus v0.3 additions never define audit_entry_id, and section 3 defines no r3audit fixed path/storage mapping.",
        "action": "Add audit_entry_id and an r3audit token-to-fixed-copy-path mapping; pin it in manifest/copy/proof/retirement.",
    },
    "V03-GAP-03": {
        "title": "wrapped ciphertext encoding and decoded length are not typed", "severity": "MEDIUM",
        "clauses": ["R3-TB-004", "R3-TB-005", "R3-TB-006"],
        "finding": "owner_trusted_backup_wrapped_payload gives wrapped_dek and tag exact types, but ciphertext_b64url has no T_B64URL/canonicality rule and no explicit decoded-length equality with logical_payload_byte_length.",
        "action": "Freeze unpadded canonical base64url and exact decoded ciphertext length = logical_payload_byte_length; add round-trip/tamper vectors.",
    },
    "V03-GAP-04": {
        "title": "registry role entry field matrix and custody evidence locator remain incomplete", "severity": "HIGH",
        "clauses": ["R3-TB-005", "R3-TB-006", "R3-TB-013"],
        "finding": "v0.3 adds OWNER_ADMIN and WRAP_KEY anchor kinds and requires key_usage/key_protection_profile, but does not enumerate key_usage values, exact public-key/key-id field names per new role, the key_protection_profile enum for entries/allowed_wrap_keys, or the storage/path/loader contract for custody evidence raw bytes.",
        "action": "Publish a closed per-role registry entry table, key_usage/key_protection_profile enums, ADMIN/WRAP public-key fields and custody-evidence locator/retrieval pins.",
    },
    "V03-GAP-05": {
        "title": "proof artifact_pins closed shape and authorization byte-length field name need an exact table", "severity": "HIGH",
        "clauses": ["R3-TB-006", "R3-TB-009", "R3-TB-010"],
        "finding": "Section 7 says artifact_pins is required and lists semantics while expressly deferring other exact definitions to the candidate; section 7.2 lists authorization_evidence_byte_length in T_LEN while section 7.3 uses authorization_evidence_record_byte_length, without declaring which replaces the other.",
        "action": "Define artifact_pins as a closed object or exact top-level fields, enumerate every child type/nullability, and publish the v0.2->v0.3 auth evidence length-field crosswalk.",
    },
    "V03-GAP-06": {
        "title": "Owner decision ledgers and signature encoding lack complete closed rows", "severity": "HIGH",
        "clauses": ["R3-TB-007", "R3-TB-010", "R3-TB-014"],
        "finding": "Owner nonce ledger gives a closed field list but no storage path/encoding/reopen contract; state use ledger is inline shorthand with inferred types and no record_type/schema_version/contract_id; owner_admin_signature_b64url lacks one explicit canonical unpadded base64url DER type shared across signed records.",
        "action": "Publish complete closed use/nonce ledger records and storage/custody rules; define one canonical signature encoding type and apply it to all Owner-admin signed records.",
    },
    "V03-GAP-07": {
        "title": "root reserved-name range is shorthand and recovery-policy flag placement uses or", "severity": "MEDIUM",
        "clauses": ["R3-TB-006", "R3-TB-009", "R3-TB-013"],
        "finding": "T_RELROOT says reserved names COM1…LPT9 with an ellipsis rather than an exact regex; section 9.4 says automatic_recovery/old_proof_reconstruction/consumption_release_on_recovery are fixed values in manifest/pin/journal or derived by policy, leaving exact field placement optional.",
        "action": "Freeze the exact Windows reserved-name regex and state exactly which closed records carry each C-05 flag or that they are not JSON fields and always derive from the single policy constant.",
    },
    "V03-GAP-08": {
        "title": "C-03 monotonic rotation and C-05 recovery nonce authority lack durable enforcement records", "severity": "HIGH",
        "clauses": ["R3-TB-007", "R3-TB-009", "R3-TB-013"],
        "finding": "backup_lineage_id + rotation_generation must be monotonic, but no previous-fact link/ledger or authoritative maximum check is defined; retirement lacks action->confirmation mapping and an admin signature domain; recovery requires a fresh recovery_authorization_nonce but defines no create-if-absent uniqueness ledger or replay guard.",
        "action": "Define protected lineage/rotation and recovered-nonce ledgers or previous-fact pins with monotonic verification, exact retirement action/confirmation mapping, and recovery/retirement signature domains and replay rejection.",
    },
}
