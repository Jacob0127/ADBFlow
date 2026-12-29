from __future__ import annotations

import argparse
import copy
import hashlib
import hmac
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render_contract_v2_doc import render, render_review  # noqa: E402


class ContractError(ValueError):
    pass


def require(condition: object, message: str) -> None:
    if not condition:
        raise ContractError(message)


def no_duplicate_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def strict_json(text: str, label: str) -> Any:
    try:
        return json.loads(text, object_pairs_hook=no_duplicate_object)
    except ContractError as exc:
        raise ContractError(f"{label}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ContractError(f"{label}: invalid JSON: {exc}") from exc


def json_type(value: object) -> str:
    if value is None:
        return "null"
    if type(value) is bool:
        return "boolean"
    if type(value) is int:
        return "integer"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


V1_SHA256 = "3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e"
V1_WORKTREE_CRLF_AUXILIARY_SHA256 = "ee9db2a122c5c5c76c6af1c7345e987cc501d4887334525d5ab5160829612b38"
SEMANTIC_PROJECTION_SHA256 = "cbf083955c7a2ce31a52232952d06b0e8235acf93cecabf6c3f9c10fd39846e6"
REWORKED_CANDIDATE_COMMIT = "7939b3ea43f9d446935ff3df78d715f3871f4de9"
OLD_COMMIT = "90c5b5f0fec5406e94a8342a12598a680a63aec1"
OLD_CONTRACT_ID = "adbflow-phase1-v2-hardened"
NEW_CONTRACT_ID = "adbflow-phase1-v2-hardened-r1"
NEW_SCHEMA_VERSION = "2.1"
CANDIDATE_STATUS = "CANDIDATE_PENDING_ARCHITECT_SIGNOFF"
HEX64 = "^[0-9a-f]{64}$"
KEY_COMMITMENT_VECTOR = "50fb91a8129dd3179fe391356b8acba5bb69ae119b2a6f789acea14ae9d285f3"
RAW_FIXTURE_SHA = "466a7f68a45aedb020abc8777325b0f162ee559dcaf1cb65ddfcddccc7c44a27"
CANON_FIXTURE_SHA = "0932e985b5b1dd82ae48fc59339fa0432ddbeee1037518ead65886ac004357b9"
PARTIAL_FIXTURE_SHA = "045e758ef60589488c552725b273d1150123517115745c43f4d8090fd4c92776"
UUID4 = "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"

VERIFIED_EXPECTED: dict[str, tuple[str, object]] = {
    "INVENTORY_OBSERVED": ("PASS", True), "DEVICE_BASELINE_VERIFIED": ("PASS", True),
    "WIFI_ASSOCIATION_AND_IP_OBSERVED": ("PASS", True), "ALREADY_SATISFIED": ("PASS", True),
    "GOOGLE_ACCOUNT_OBSERVED": ("PASS", True), "AUTHORIZATION_REGISTERED": ("PASS", True),
    "AUTHORIZATION_LISTED": ("PASS", True), "AUTHORIZATION_REVOKED": ("PASS", True),
    "OPEN_NETWORK_APPROVED": ("PASS", True), "INTENT_VERIFIED_SATISFIED": ("PASS", True),
    "INTENT_LISTED": ("PASS", True), "LOCAL_DISPOSITION_RECORDED": ("PASS", None),
    "WIFI_HUMAN_INPUT_REQUIRED": ("MANUAL_REQUIRED", None), "GOOGLE_HUMAN_GUIDANCE_REQUIRED": ("MANUAL_REQUIRED", None),
    "GOOGLE_HUMAN_REPORT_WAITING": ("MANUAL_REQUIRED", None), "UNVERIFIED_COMBO": ("BLOCKED", False),
    "UNSUPPORTED_OS": ("BLOCKED", None), "DEVICE_UNAUTHORIZED": ("BLOCKED", False),
    "AUTHORIZATION_EXPIRED": ("BLOCKED", False), "PERMISSION_DENIED": ("BLOCKED", False),
    "DEVICE_LOCKED": ("BLOCKED", None), "TRANSPORT_DISCONNECTED": ("BLOCKED", False),
    "PRODUCTION_ADB_UNTRUSTED": ("BLOCKED", False), "READ_TIMEOUT": ("BLOCKED", None),
    "OBSERVATION_UNAVAILABLE": ("BLOCKED", None), "STATE_CONFLICT": ("BLOCKED", False),
    "WIFI_DISABLED": ("BLOCKED", False), "GMS_UNAVAILABLE": ("BLOCKED", False),
    "NETWORK_UNAVAILABLE": ("BLOCKED", False), "GOOGLE_RISK_CONTROL": ("BLOCKED", False),
    "CREDENTIAL_CHANNEL_UNAVAILABLE": ("BLOCKED", None), "OUTCOME_UNKNOWN": ("BLOCKED", None),
    "IDENTITY_MISMATCH": ("BLOCKED", False), "PENDING_INTENT": ("BLOCKED", None),
    "CONNECT_REJECTED": ("FAIL", False), "VERIFICATION_MISMATCH": ("FAIL", False),
    "WRONG_ACCOUNT": ("FAIL", False), "ACCOUNT_NOT_OBSERVED": ("FAIL", False),
    "INTERNAL_ERROR": ("FAIL", None), "PLAN_ONLY": ("NOT_RUN", None),
    "INVALID_REQUEST": ("NOT_RUN", None), "USER_CANCELLED": ("NOT_RUN", None),
    "WRITE_NOT_DISPATCHED": ("NOT_RUN", None), "AUTHORIZATION_EXPIRED_BEFORE_WRITE": ("NOT_RUN", False),
    "NO_PENDING_INTENT": ("NOT_RUN", False), "HUMAN_REPORT_CANCELLED": ("NOT_RUN", None),
}

CANCELLABLE = ["auth.register", "check", "google.guide", "google.verify", "inventory", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
TRUST_PIN = ["auth.register", "check", "google.guide", "google.verify", "inventory", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
API_RANGE_READS = ["check", "google.guide", "google.verify", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
OBSERVATION_READS = ["auth.register", "check", "google.guide", "google.verify", "inventory", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
LIVE_AUTH_EXPIRED = ["auth.approve-open", "check", "google.guide", "google.verify", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
AUTH_DENIED = ["auth.approve-open", "auth.revoke", "check", "google.guide", "google.verify", "wifi.connect", "wifi.manual", "wifi.recover", "wifi.status"]
DISPOSE_REASONS = {"DEVICE_LOCKED", "INTERNAL_ERROR", "LOCAL_DISPOSITION_RECORDED", "NO_PENDING_INTENT"}
BANNED_TARGET_FIELDS = {"target_binding_hmac", "binding_key_generation", "binding_hmac", "target_fingerprint", "ssid_digest", "target_digest", "ssid", "raw_ssid", "password", "credential", "raw_serial", "serial"}


def walk_property_names(value: object, path: str = "$root") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            found.append((path, key))
            found.extend(walk_property_names(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(walk_property_names(child, f"{path}[{index}]"))
    return found


def oracle_canonical_device_key(serial: str) -> str:
    return hashlib.sha256(b"adbflow.lock.v1:usb:" + serial.encode("utf-8")).hexdigest()


def oracle_install_key(key: object, *, readable: bool = True, safe_path: bool = True, established: bool = False) -> bytes:
    if key is None:
        raise ContractError("installation identity key unavailable: missing")
    if not safe_path:
        raise ContractError("installation identity key unavailable: unsafe path")
    if not readable:
        raise ContractError("installation identity key unavailable: unreadable")
    if type(key) is not bytes or len(key) != 32:
        raise ContractError("installation identity key unavailable: exact 32 bytes required")
    if established and not key:
        raise ContractError("installation identity key unavailable: established install")
    return key


def oracle_device_ref(key: object, canonical: object) -> str:
    key_bytes = oracle_install_key(key)
    if type(canonical) is not str or re.fullmatch(HEX64, canonical) is None:
        raise ContractError("device_ref requires canonical 64 lowercase hex")
    return hmac.new(
        key_bytes,
        b"adbflow.install.device_ref.v1\x00" + canonical.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()


def valid_device_ref(value: object) -> bool:
    return type(value) is str and re.fullmatch(HEX64, value) is not None


def oracle_key_commitment(key: object) -> str:
    key_bytes = oracle_install_key(key)
    return hmac.new(key_bytes, b"adbflow.install.key_commitment.v1\x00", hashlib.sha256).hexdigest()


def oracle_validate_ref_against_key(value: object, key: object, canonical: object) -> None:
    if not valid_device_ref(value):
        raise ContractError("device_ref must be full 64 lowercase hex")
    if value != oracle_device_ref(key, canonical):
        raise ContractError("device_ref formula/domain mismatch")


def oracle_stored_dispose_ref(record: dict[str, Any], key: object = None, *, forbidden_canonical: str | None = None) -> str:
    # Local disposition deliberately does not consult K_install or transport.
    if not valid_device_ref(record.get("device_ref")):
        raise ContractError("stored device_ref must be full 64 lowercase hex")
    if forbidden_canonical is not None and record.get("device_ref") == forbidden_canonical:
        raise ContractError("stored device ref must not equal canonical")
    if key is not None:
        raise ContractError("local disposition unexpectedly required an installation key")
    return record["device_ref"]


def oracle_native_pending_ok(record: dict[str, Any]) -> None:
    expected = {
        "record_type", "schema_version", "contract_id", "device_ref", "operation", "intent_id", "phase",
        "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope",
        "original_device", "provenance",
    }
    if "canonical_device_key" in record:
        raise ContractError("pending public canonical forbidden")
    if set(record) != expected:
        raise ContractError("pending field set drift")
    if not valid_device_ref(record["device_ref"]):
        raise ContractError("device_ref must be full 64 lowercase hex")
    if record["schema_version"] != NEW_SCHEMA_VERSION or record["contract_id"] != NEW_CONTRACT_ID:
        raise ContractError("native pending version confusion")
    prov = record["provenance"]
    display = record["original_device"]
    if prov["record_origin"] != "NATIVE_R1":
        raise ContractError("legacy provenance cannot satisfy native pending")
    if prov["display_trust"] != "TRUSTED_KEYED_METADATA_V1" or prov["device_ref_derivation"] != "CURRENT_CANONICAL_PLUS_VALID_K_INSTALL":
        raise ContractError("legacy display cannot satisfy trusted keyed metadata")
    if type(display) is not dict or set(display) != {"device_ref", "alias", "masked_serial", "transport", "model", "identity_verified"}:
        raise ContractError("trusted keyed display required")
    if display["device_ref"] != record["device_ref"]:
        raise ContractError("device_ref equality mismatch")
    if type(display["alias"]) is not str or re.fullmatch(r"device-[0-9a-f]{10}", display["alias"]) is None:
        raise ContractError("trusted keyed display required: alias")
    if type(display["masked_serial"]) is not str or re.fullmatch(r"\[REDACTED_HMAC_[0-9a-f]{16}\]", display["masked_serial"]) is None:
        raise ContractError("trusted keyed display required: masked_serial")


def oracle_r1_audit_ok(record: dict[str, Any]) -> None:
    if "canonical_device_key" in record or "original_pending_canonical_sha256" in record:
        raise ContractError("audit public canonical or old digest forbidden")
    if not valid_device_ref(record.get("device_ref")):
        raise ContractError("audit device_ref must be full 64 lowercase hex")
    pending = record.get("original_pending")
    if type(pending) is not dict:
        raise ContractError("audit original_pending r1 shape required")
    if pending.get("provenance", {}).get("record_origin") == "LEGACY_2_0_MIGRATED":
        oracle_migrated_pending_ok(pending)
    else:
        oracle_native_pending_ok(pending)
    if record["device_ref"] != pending["device_ref"]:
        raise ContractError("audit/original_pending device_ref equality mismatch")
    if record.get("original_pending_sha256") != hashlib.sha256(json.dumps(pending, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest():
        raise ContractError("audit original_pending_sha256 mismatch")


def oracle_migrate_legacy_pending(legacy: dict[str, Any], key: object, raw_bytes: bytes, migration_fact_id: str) -> dict[str, Any]:
    required = {
        "record_type", "schema_version", "contract_id", "canonical_device_key", "operation", "intent_id", "phase",
        "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope", "original_device",
    }
    if set(legacy) != required or legacy["schema_version"] != "2.0" or legacy["contract_id"] != OLD_CONTRACT_ID:
        raise ContractError("legacy 2.0 strict classification required")
    canonical = legacy["canonical_device_key"]
    ref = oracle_device_ref(key, canonical)
    if type(raw_bytes) is not bytes or len(raw_bytes) == 0:
        raise ContractError("exact raw legacy bytes required")
    if re.fullmatch(UUID4, migration_fact_id) is None:
        raise ContractError("opaque migration_fact_id required")
    migrated = {
        "record_type": legacy["record_type"],
        "schema_version": NEW_SCHEMA_VERSION,
        "contract_id": NEW_CONTRACT_ID,
        "device_ref": ref,
        "operation": legacy["operation"],
        "intent_id": legacy["intent_id"],
        "phase": legacy["phase"],
        "created_at": legacy["created_at"],
        "updated_at": legacy["updated_at"],
        "write_dispatched": legacy["write_dispatched"],
        "observed_transition": legacy["observed_transition"],
        "verified": legacy["verified"],
        "verified_scope": legacy["verified_scope"],
        "original_device": copy.deepcopy(legacy["original_device"]),
        "provenance": {
            "provenance_version": "1",
            "record_origin": "LEGACY_2_0_MIGRATED",
            "origin_contract_id": OLD_CONTRACT_ID,
            "origin_schema_version": "2.0",
            "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED",
            "device_ref_derivation": "STORED_CANONICAL_PLUS_VALID_K_INSTALL",
            "migration_tool_version": "r1",
            "migration_fact_id": migration_fact_id,
        },
    }
    return migrated


def oracle_quarantine_manifest(legacy: dict[str, Any], raw_bytes: bytes, key: object, migration_fact_id: str, journal_id: str) -> dict[str, Any]:
    digest = hashlib.sha256(raw_bytes).hexdigest()
    return {
        "record_type": "legacy_2_0_quarantine_manifest",
        "schema_version": NEW_SCHEMA_VERSION,
        "contract_id": NEW_CONTRACT_ID,
        "intent_id": legacy["intent_id"],
        "origin_record_type": legacy["record_type"],
        "origin_contract_id": legacy["contract_id"],
        "origin_schema_version": legacy["schema_version"],
        "storage_class": "active",
        "raw_member_ref": f"legacy-quarantine/active/{legacy['intent_id']}.{digest}.original.bin",
        "raw_member_byte_length": len(raw_bytes),
        "raw_member_sha256": digest,
        "raw_member_media_type": "application/octet-stream",
        "canonical_device_key_internal": legacy["canonical_device_key"],
        "capture_tool_id": "adbflow.protected.local.legacy_quarantine",
        "capture_tool_version": "r1",
        "journal_id": journal_id,
        "migration_fact_id": migration_fact_id,
        "epoch_state": "PINNED",
        "epoch_pin": 0,
        "quarantined_at": "2026-12-29T00:00:00Z",
        "never_public": True,
    }


def oracle_migrated_pending_ok(record: dict[str, Any]) -> None:
    expected = {
        "record_type", "schema_version", "contract_id", "device_ref", "operation", "intent_id", "phase",
        "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope",
        "original_device", "provenance",
    }
    if "canonical_device_key" in record:
        raise ContractError("pending public canonical forbidden")
    if set(record) != expected or not valid_device_ref(record["device_ref"]):
        raise ContractError("migrated r1 pending shape/device_ref required")
    if record["schema_version"] != NEW_SCHEMA_VERSION or record["contract_id"] != NEW_CONTRACT_ID:
        raise ContractError("migrated pending version confusion")
    prov = record["provenance"]
    if prov.get("record_origin") != "LEGACY_2_0_MIGRATED" or prov.get("display_trust") != "LEGACY_UNTRUSTED_DISPLAY_PRESERVED" or prov.get("device_ref_derivation") != "STORED_CANONICAL_PLUS_VALID_K_INSTALL":
        raise ContractError("migrated provenance/untrusted display required")
    public_prov_keys = {"provenance_version", "record_origin", "origin_contract_id", "origin_schema_version", "display_trust", "device_ref_derivation", "migration_tool_version", "migration_fact_id"}
    if set(prov) != public_prov_keys or re.fullmatch(UUID4, str(prov.get("migration_fact_id", ""))) is None:
        raise ContractError("public migrated provenance safe opaque fact only")
    if any(k in prov for k in ("original_record_sha256", "original_record_byte_length", "quarantine_ref", "quarantine_original_ref", "quarantine_manifest_ref")):
        raise ContractError("public migrated provenance raw digest/path forbidden")
    display = record["original_device"]
    if type(display) is not dict or set(display) != {"alias", "masked_serial", "transport", "model", "identity_verified"}:
        raise ContractError("migrated legacy display original shape required")


def oracle_validate_migration(legacy: dict[str, Any], migrated: dict[str, Any]) -> None:
    if "canonical_device_key" in migrated:
        raise ContractError("migrated public canonical forbidden")
    for field in ("record_type", "operation", "intent_id", "phase", "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope", "original_device"):
        if migrated.get(field) != legacy.get(field):
            raise ContractError(f"migration fact lost: {field}")
    prov = migrated.get("provenance", {})
    if prov.get("record_origin") != "LEGACY_2_0_MIGRATED" or prov.get("display_trust") != "LEGACY_UNTRUSTED_DISPLAY_PRESERVED":
        raise ContractError("migration provenance/untrusted display required")
    if any(k in prov for k in ("original_record_sha256", "original_record_byte_length", "quarantine_ref")) or re.fullmatch(UUID4, str(prov.get("migration_fact_id", ""))) is None:
        raise ContractError("public migration provenance only opaque fact/versions required")
    if migrated["original_device"].get("alias") == "[REDACTED]" and prov.get("display_trust") != "LEGACY_UNTRUSTED_DISPLAY_PRESERVED":
        raise ContractError("legacy display promotion forbidden")


def oracle_commitment_state(key_bytes: object, verifier_hex: object, *, r1_footprint: bool = False, legacy_only_footprint: bool = False, acl_path_ok: bool = True, stage: str | None = None) -> str:
    if not acl_path_ok:
        raise ContractError("installation key/commitment ACL or path error")
    if verifier_hex is not None and not valid_device_ref(verifier_hex):
        raise ContractError("key commitment corrupt full 32-byte hex required")
    if key_bytes is None:
        if verifier_hex is None and not r1_footprint and not legacy_only_footprint:
            return "VIRGIN_ELIGIBLE"
        if verifier_hex is not None:
            raise ContractError("verifier without key corrupt; authorized journal recovery only")
        raise ContractError("installation identity key unavailable or corrupt; no rebuild")
    try:
        oracle_install_key(key_bytes)
    except ContractError as exc:
        raise ContractError(f"key/commitment corrupt: {exc}") from exc
    if verifier_hex is None:
        if r1_footprint:
            raise ContractError("commitment unavailable; no auto repair")
        if legacy_only_footprint:
            raise ContractError("pre-r1 key upgrade requires authorized provenance/proof")
        if stage in {"KEY_COMMITTED", "PREPARED_ACL_ENFORCED"}:
            raise ContractError("incomplete key provisioning journal; authorized recovery only")
        raise ContractError("key without commitment is not virgin; authorized recovery only")
    expected = oracle_key_commitment(key_bytes)
    if not hmac.compare_digest(expected, verifier_hex):
        raise ContractError("exact32 key commitment mismatch wrong or corrupt")
    return "COMPLETE_MATCH"


def oracle_r1_pending_bytes(record: dict[str, Any]) -> tuple[int, str]:
    raw = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return len(raw), hashlib.sha256(raw).hexdigest()


def oracle_locator_ok(locator: dict[str, Any], pending: dict[str, Any], current_epoch: tuple[str, int | None], *, path_safe: bool = True, unique: bool = True) -> None:
    if not path_safe:
        raise ContractError("locator ACL/no-follow path error")
    if not unique:
        raise ContractError("locator missing orphan duplicate or ambiguous")
    if locator.get("intent_id") != pending.get("intent_id") or locator.get("device_ref") != pending.get("device_ref"):
        raise ContractError("locator UUID/ref/path mismatch")
    length, digest = oracle_r1_pending_bytes(pending)
    if locator.get("pending_record_byte_length") != length or locator.get("pending_record_sha256") != digest:
        raise ContractError("locator stale pending bytes digest")
    if locator.get("provenance") != pending.get("provenance"):
        raise ContractError("locator provenance mismatch")
    state, pin = current_epoch
    if locator.get("epoch_state") == "PINNED":
        if state != "PINNED" or locator.get("epoch_pin") != pin:
            raise ContractError("locator stale epoch mismatch")
    elif locator.get("epoch_state") == "UNINITIALIZED_VERIFIED":
        if state != "UNINITIALIZED_VERIFIED" or pin is not None or locator.get("epoch_pin") is not None:
            raise ContractError("locator uninitialized epoch not verified")
    else:
        raise ContractError("locator epoch state invalid")


def oracle_locator_cleanup_ok(*, pending_present: bool, locator_present: bool, history_present: bool, tombstone_present: bool) -> None:
    active_pair = pending_present and locator_present and not history_present and not tombstone_present
    closed_pair = not pending_present and not locator_present and history_present and tombstone_present
    if not (active_pair or closed_pair):
        raise ContractError("locator cleanup partial orphan/tombstone state")


def oracle_verify_raw_member(raw_bytes: bytes, manifest: dict[str, Any]) -> None:
    if type(raw_bytes) is not bytes or len(raw_bytes) != manifest.get("raw_member_byte_length"):
        raise ContractError("raw quarantine byte length mismatch")
    if hashlib.sha256(raw_bytes).hexdigest() != manifest.get("raw_member_sha256"):
        raise ContractError("raw quarantine byte digest mismatch")


def oracle_legacy_disposition_receipt(legacy: dict[str, Any], archive_fact_id: str) -> dict[str, Any]:
    if re.fullmatch(UUID4, archive_fact_id) is None:
        raise ContractError("opaque archive_fact_id required")
    return {
        "record_type": "legacy_local_disposition_receipt",
        "schema_version": NEW_SCHEMA_VERSION,
        "contract_id": NEW_CONTRACT_ID,
        "receipt_version": "legacy-disposition.r1",
        "intent_id": legacy["intent_id"],
        "device_ref": None,
        "device_ref_status": "UNAVAILABLE_LEGACY_NOT_MIGRATED_NO_FABRICATION",
        "resolution": "LOCAL_DISPOSITION_RECORDED",
        "recorded_at": "2026-12-29T00:00:00Z",
        "locally_confirmed": True,
        "confirmation_channel": "REQUIRED_VALUELESS_LOCAL_SWITCH",
        "legacy_origin": {
            "record_type": "pending_write_intent", "source_contract_id": OLD_CONTRACT_ID,
            "source_schema_version": "2.0", "archive_fact_id": archive_fact_id,
            "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED",
        },
        "legacy_facts": {
            "phase": legacy["phase"], "created_at": legacy["created_at"], "updated_at": legacy["updated_at"],
            "write_dispatched": legacy["write_dispatched"], "observed_transition": legacy["observed_transition"],
            "verified": legacy["verified"], "verified_scope": legacy["verified_scope"],
            "original_device_display_status": "OMITTED_LEGACY_UNTRUSTED_NO_PROMOTION",
        },
        "local_disposition": {
            "reason_code": "LOCAL_DISPOSITION_RECORDED", "status": "PASS", "exit_code": 0,
            "verified": None, "verified_scope": "LOCAL_INTENT_METADATA", "transport_calls": 0,
            "device_read_calls": 0, "credential_reads": 0, "write_start_calls": 0,
            "authorization_check_performed": False, "authorization_revived": False,
            "original_write_dispatched": legacy["write_dispatched"],
            "original_observed_transition": legacy["observed_transition"], "original_verified": legacy["verified"],
        },
        "receipt_provenance": {
            "provenance_version": "1", "history_shape_version": "legacy_local_disposition_receipt.r1",
            "digest_basis": "EXACT_RAW_BYTES_INTERNAL_MANIFEST_ONLY_NO_PUBLIC_RAW_DIGEST",
            "source_key_required": False, "migration_performed": False,
            "device_ref_fabricated": False, "internal_original_preserved": True,
            "archive_fact_id": archive_fact_id,
        },
    }


def oracle_legacy_receipt_ok(receipt: dict[str, Any], legacy: dict[str, Any]) -> None:
    if receipt.get("device_ref") is not None or receipt.get("record_type") != "legacy_local_disposition_receipt":
        raise ContractError("legacy receipt must remain device_ref null and canonical-free")
    for field in ("write_dispatched", "observed_transition", "verified", "verified_scope", "phase"):
        if receipt.get("legacy_facts", {}).get(field) != legacy.get(field):
            raise ContractError(f"legacy receipt safe fact lost: {field}")
    origin = receipt.get("legacy_origin", {})
    if set(origin) != {"record_type", "source_contract_id", "source_schema_version", "archive_fact_id", "display_trust"} or re.fullmatch(UUID4, str(origin.get("archive_fact_id", ""))) is None:
        raise ContractError("legacy receipt public opaque origin only")


def oracle_unique_legacy_lookup(records: list[dict[str, Any]], intent_id: str) -> dict[str, Any]:
    matches = [x for x in records if x.get("intent_id") == intent_id and x.get("schema_version") == "2.0" and x.get("contract_id") == OLD_CONTRACT_ID]
    if len(matches) != 1:
        raise ContractError("key-independent legacy UUID lookup not unique")
    return matches[0]


def oracle_legacy_locator_ok(locator: dict[str, Any], legacy: dict[str, Any], raw_bytes: bytes, manifest: dict[str, Any]) -> None:
    if "device_ref" in locator or locator.get("allowed_scope") != "KEY_INDEPENDENT_PURE_LOCAL_LEGACY_DISPOSE_ONLY" or locator.get("display_trust") != "LEGACY_UNTRUSTED_DISPLAY_PRESERVED":
        raise ContractError("legacy locator key-independent scope/no ref required")
    if locator.get("canonical_device_key_internal") != legacy.get("canonical_device_key") or locator.get("intent_id") != legacy.get("intent_id"):
        raise ContractError("legacy locator internal lookup mismatch")
    src = locator.get("legacy_source", {})
    digest = hashlib.sha256(raw_bytes).hexdigest()
    if src.get("raw_member_byte_length") != len(raw_bytes) or src.get("raw_member_sha256") != digest or src.get("raw_member_sha256") != manifest.get("raw_member_sha256") or src.get("raw_member_ref") != manifest.get("raw_member_ref") or src.get("manifest_ref") != f"legacy-quarantine/active/{legacy['intent_id']}.{digest}.manifest.json":
        raise ContractError("legacy locator raw member/manifest mismatch")


def oracle_ordinary_operation(active_migration_journal: bool) -> None:
    if active_migration_journal:
        raise ContractError("incomplete migration journal blocks ordinary operation")


def oracle_recover_journal(journal: dict[str, Any], evidence: dict[str, Any], current_actor_binding: str) -> str:
    if journal.get("phase") in {"CLEARED", "ROLLED_BACK"}:
        return "ALREADY_SETTLED_IDEMPOTENT"
    if journal.get("actor_binding_digest") != current_actor_binding or evidence.get("actor_binding_digest") != current_actor_binding:
        raise ContractError("unauthorized migration recovery actor")
    if journal.get("authorization_evidence_sha256") != evidence.get("authorization_evidence_sha256") or journal.get("state_root_binding_digest") != evidence.get("state_root_binding_digest"):
        raise ContractError("migration recovery journal/evidence mismatch")
    if evidence.get("explicit_local_selection") is not True or evidence.get("single_transaction") is not True:
        raise ContractError("explicit same-journal recovery confirmation required")
    return "AUTHORIZED_EXPLICIT_IDEMPOTENT_RECOVERY"


def oracle_authorization_ok(record: dict[str, Any]) -> None:
    if not valid_device_ref(record.get("device_ref")):
        raise ContractError("authorization device_ref full width required")
    if type(record.get("alias")) is not str or re.fullmatch(r"device-[0-9a-f]{10}", record["alias"]) is None:
        raise ContractError("authorization alias trusted keyed HMAC shape required")
    if type(record.get("masked_serial")) is not str or re.fullmatch(r"\[REDACTED_HMAC_[0-9a-f]{16}\]", record["masked_serial"]) is None:
        raise ContractError("authorization masked_serial trusted keyed HMAC shape required")


def oracle_authorize_migration(evidence: dict[str, Any], *, current_actor_binding: str = "owner-a", requested_actor_binding: str = "owner-a", scope: str = "LEGACY_2_0_MIGRATION") -> None:
    if evidence.get("explicit_local_selection") is not True or evidence.get("single_transaction") is not True:
        raise ContractError("explicit single local migration authorization required")
    if evidence.get("operation_scope") != scope:
        raise ContractError("migration authorization scope mismatch")
    if evidence.get("actor_binding_digest") != requested_actor_binding or current_actor_binding != requested_actor_binding:
        raise ContractError("unauthorized migration actor")


def validate_device_identity_policy(contract: dict[str, Any], schema: dict[str, Any]) -> None:
    identity = contract["device_identity_policy"]
    require(identity["policy_id"] == "M7_OPTION1_INSTALL_KEYED_DEVICE_REF_R1", "M7 Option1 policy id")
    canonical = identity["internal_canonical_device_key"]
    require(canonical["formula"] == "lowercase_hex(SHA-256(ASCII(\"adbflow.lock.v1:usb:\") || raw_serial_UTF8_bytes))" and canonical["pattern"] == HEX64, "internal canonical formula")
    require(canonical["boundary"] == "ACL_PROTECTED_INTERNAL_ONLY" and "canonical device lock identity" in canonical["allowed_uses"], "canonical internal boundary")
    for surface in ("envelopes", "logs or trace", "evidence", "public operation_data", "v2.1 pending payload", "intent.list items", "archive or history payload", "intent.dispose dispositions", "local disposition audit", "original_pending nested snapshot"):
        require(surface in canonical["forbidden_surfaces"], f"canonical forbidden surface missing {surface}")
    key = identity["installation_identity_key"]
    require(key["persistent_path"] == "auth/authority-map.key" and key["create_second_or_redundant_key"] is False and key["length_bytes"] == 32 and "reuse_existing_bl03_key" not in key, "single planned r1 installation key exact path/size")
    key_status = key["key_identity_status"]
    require(key_status["frozen_7939_runtime_contains_authority_map_key"] is False and key_status["current_status"] == "AUTHORITATIVE_RUNTIME_M7_IMPLEMENTATION_PRECONDITION_NOT_YET_IMPLEMENTED_IN_FROZEN_RUNTIME" and key_status["must_not_claim_existing_runtime_key_without_evidence"] is True and key_status["cannot_substitute_open_approval_key"] is True and key_status["no_second_installation_key"] is True, "authority-map.key runtime status/provenance precondition")
    require(len(key["authoritative_runtime_m7_preconditions"]) == 4 and any("trusted installation upgrade provenance" in x for x in key["authoritative_runtime_m7_preconditions"]), "M7 runtime key provenance preconditions")
    open_key = key["existing_open_approval_key_boundary"]
    require(open_key == {"path": "auth/open-approval.key", "role": "EXISTING_BL03_OPEN_APPROVAL_DIGEST_KEY_ONLY", "used_for_device_ref": False, "counts_as_second_or_redundant_device_identity_key": False, "may_replace_or_reseed_authority_map_key": False, "must_not_be_printed_or_embedded": True}, "existing approval key excluded from device identity")
    require("raw bytes only" in key["material"] and key["persist_target_ssid"] is False and key["persist_target_dependent_tag_or_secret"] is False and key["persist_credential"] is False and key["print_log_envelope_evidence_embed_in_pending_history"] is False, "installation key narrow persistence")
    require("only this 256-bit installation identity key" in key["permitted_persistence"] and "no-new-secret" in key["permitted_persistence"], "installation key exception wording")
    prov = key["provisioning"]
    require(prov["atomic_create_if_absent"] is True and prov["overwrite_existing"] is False and prov["rebuild_missing_or_corrupt"] is False and "exclusive canonical device lock" in prov["lock"], "virgin atomic provisioning only")
    require("no auth record" in prov["virgin_definition"] and "missing, unreadable or malformed" in prov["established_install_rule"], "established install never virgin")
    validation = key["validation"]
    for flag in ("exact_length_only", "reject_missing", "reject_zero_length", "reject_wrong_length", "reject_unreadable", "reject_symlink_reparse_junction", "reject_ambiguous_or_nonregular", "reject_wrong_restored_key_by_existing_ref_consistency"):
        require(validation[flag] is True, f"installation key fail-closed flag {flag}")
    require(validation["failure_reason_code"] == "INTERNAL_ERROR" and validation["failure_state"] == "FAIL" and validation["failure_exit_code"] == 30 and validation["failure_verified"] is None and validation["failure_write_dispatched"] is False and validation["failure_observed_transition"] is False and validation["failure_pending_effect"] == "EXISTING_UNCHANGED", "installation key fail-closed public outcome")
    require("Popen" in validation["must_fail_before"] and all(x in validation["no_fallback"] for x in ("canonical digest as device_ref", "unsalted digest renamed device_ref", "alias or masked slice", "ephemeral process key", "zero-length key", "in-place key regeneration")), "no fallback/recreation")
    restore = key["backup_restore"]
    require(restore["must_restore_same_exact_key"] is True and "raw 32-byte K_install" in restore["backup_must_preserve"] and "mismatch" in restore["restore_validation"] and "key commitment" in restore["wrong_key_ambiguity"], "backup restore same key/commitment consistency")
    rotation = key["rotation"]
    require(rotation["supported_in_r1"] is False and rotation["automatic_rotation"] is False and rotation["replacement_in_place"] is False and rotation["silent_key_regeneration"] is False and "future signed contract" in rotation["future_revision_requirement"], "r1 rotation refusal/future revision")
    ref = identity["device_ref"]
    require(ref["pattern"] == HEX64 and ref["formula"] == "lowercase_hex(HMAC-SHA-256(K_install, ASCII(\"adbflow.install.device_ref.v1\") || 0x00 || canonical_device_key_ASCII_bytes))", "device_ref formula/full width")
    require("complete 64 lowercase hexadecimal" in ref["encoding"] and ref["hmac_domain"] == "adbflow.install.device_ref.v1\\x00" and ref["domain_separation"]["device_ref_domain_distinct_from_display_domain"] is True and ref["domain_separation"]["r1_display_implementation_status"] == "PLANNED_M7_VERSIONED_DISPLAY_NOT_ESTABLISHED_BY_FROZEN_7939_REDACTION_CODE", "device_ref domain/encoding/planned display status")
    require("canonical_device_key" in ref["forbidden_substitutes"] and "unsalted SHA-256 under a renamed field" in ref["forbidden_substitutes"] and "40-bit truncated alias" in ref["forbidden_substitutes"] and "process-temporary HMAC" in ref["forbidden_substitutes"], "device_ref forbidden substitutes")
    display = ref["approved_keyed_display_metadata"]
    require(display["alias"]["pattern"] == "^device-[0-9a-f]{10}$" and display["masked_serial"]["pattern"] == "^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$" and "never a device_ref substitute" in display["alias"]["meaning"], "approved keyed display retained as display only")
    for bad in ("device is null", "untrusted or generic device", "[REDACTED]", "[REDACTED_MAP_...]", "[REDACTED_SHA256_...]", "key-slice alias", "missing original_device"):
        require(any(bad in item for item in display["forbidden_new_write_display"]), f"new write forbidden display missing {bad}")
    oracle = identity["runtime_and_oracle_requirements"]
    vector = oracle["conformance_vector"]
    key1 = bytes.fromhex(vector["k_install_hex"])
    key2 = bytes.fromhex(vector["second_install_k_hex"])
    canonical_value = oracle_canonical_device_key(vector["raw_serial"])
    require(len(key1) == len(key2) == 32 and canonical_value == vector["canonical_device_key"], "independent canonical oracle/vector")
    require(oracle_device_ref(key1, canonical_value) == vector["device_ref"] and oracle_device_ref(key2, canonical_value) == vector["second_device_ref"], "independent HMAC oracle/vector")
    require(vector["device_ref"] != vector["second_device_ref"] and oracle_device_ref(key1, canonical_value) == vector["device_ref"], "same-install stability/cross-install independence")
    unsalted = hashlib.sha256(canonical_value.encode("ascii")).hexdigest()
    display_digest = hmac.new(key1, b"adbflow.install.identity.v2\x00" + vector["raw_serial"].encode("utf-8"), hashlib.sha256).hexdigest()
    require(vector["device_ref"] not in (canonical_value, unsalted, display_digest, display_digest[:16]), "device_ref domain separation from canonical/digest/display")
    accept_ids = {x["id"] for x in oracle["acceptance_cases"]}
    reject_ids = {x["id"] for x in oracle["reject_cases"]}
    require({"same_install_same_device_stable", "different_install_keys_same_device_different_refs", "native_pending_with_keyed_device_ref", "local_dispose_without_key_uses_stored_ref", "legacy_active_migrates_with_provenance", "legacy_history_remains_immutable_and_internal", "virgin_key_and_commitment_transaction", "commitment_constant_time_match_allows_derive", "legacy_key_independent_dispose_without_key_or_ref", "raw_quarantine_v1_bytes_preserved", "locator_bytes_digest_updated_atomically", "authorized_explicit_migration_and_recovery"} <= accept_ids, "runtime/oracle accept-case coverage")
    require({"canonical_in_pending", "canonical_in_original_pending", "canonical_in_disposition_audit", "old_digest_name_in_r1_audit", "unsalted_digest_renamed_device_ref", "short_alias_as_device_ref", "process_temp_hmac_as_device_ref", "generic_or_map_display_in_native_write", "missing_install_key", "zero_or_wrong_length_key", "symlink_or_reparse_key", "legacy_record_treated_as_new_r1", "legacy_facts_rewritten_or_dropped", "migrated_legacy_display_promoted_to_trusted", "key_rotation_or_rebuild_in_r1", "r1_footprint_missing_commitment", "incomplete_key_without_commitment_not_virgin", "exact32_wrong_key_commitment_mismatch", "hash_current_pre_r1_key_to_self_approve_upgrade", "commitment_in_public_projection", "locator_stale_digest_or_epoch_or_duplicate", "automatic_migration_or_recovery", "weak_authorization_display", "quarantine_reserialized_instead_of_raw"} <= reject_ids, "runtime/oracle reject-case coverage")
    require(identity["public_projection"]["closed_projection_schemas"] is True and identity["public_projection"]["null_device_ref_never_satisfies_new_write"] is True and identity["public_projection"]["runtime_serialization"].startswith("Runtime validates"), "public closed projection/serialization")
    require(contract["pending_binding_policy"].get("persist_new_secret", "REMOVED") == "REMOVED", "ambiguous historical persist_new_secret flag removed")
    for field in ("device_ref",):
        require(field in contract["envelope_fields"] and "canonical_device_key" not in contract["envelope_fields"], "public envelope ref/no canonical")
    shapes = contract["data_shapes"]
    require(shapes["authorization"]["required"][0] == "device_ref" and shapes["authorization"]["properties"]["device_ref"]["pattern"] == HEX64, "authorization public device_ref")
    require(shapes["inventory_item"]["required"][0] == "device_ref" and shapes["object"]["properties"] == ["items", "packages", "authorizations", "intents", "dispositions"], "data root/inventory ref")
    list_data = contract["operation_data"]["intent.list"]["intents"]
    require(list_data["shape"] == "pending_intent" and list_data["schema_version"] == NEW_SCHEMA_VERSION and list_data["required_item_field"] == "device_ref" and list_data["forbidden_item_fields"] == ["canonical_device_key"] and list_data["legacy_2_0_present"] == "FAIL_CLOSED_INTERNAL_ERROR_NEVER_SERIALIZE", "intent.list r1 pending/no canonical")
    dispose_data = contract["operation_data"]["intent.dispose"]["dispositions"]
    require(dispose_data["shape"] == "local_disposition_response" and dispose_data["schema_version"] == NEW_SCHEMA_VERSION and dispose_data["stored_ref_without_key"] is True, "intent.dispose r1 stored ref")
    require(dispose_data["allowed_shapes"] == [{"record_type": "local_disposition_audit", "schema_ref": "#/local_disposition_audit_schema"}, {"record_type": "legacy_local_disposition_receipt", "schema_ref": "#/legacy_local_disposition_receipt_schema"}] and dispose_data["discriminator"] == "record_type" and dispose_data["legacy_receipt_device_ref"] is None, "intent.dispose closed discriminator union")
    require(set(dispose_data["required_item_fields"]) == {"record_type", "intent_id", "resolution", "locally_confirmed", "confirmation_channel"} and "original_pending_canonical_sha256" in dispose_data["forbidden_item_fields"] and "canonical_device_key" in dispose_data["forbidden_item_fields"] and "raw_serial" in dispose_data["forbidden_item_fields"] and "K_install" in dispose_data["forbidden_item_fields"], "intent.dispose ref/digest/no canonical")
    require("canonical_device_key" not in contract["local_disposition_policy"].get("outcome", {}) and "canonical_device_key" not in contract["local_write_semantics"], "local disposition policy canonical-free")


def validate_legacy_migration_policy(contract: dict[str, Any]) -> None:
    legacy = contract["legacy_2_0_migration_policy"]
    require(legacy["policy_id"] == "VERSIONED_LEGACY_2_0_QUARANTINE_AND_ACTIVE_MIGRATION", "legacy migration policy id")
    require(len(legacy["source_versions"]) == 2 and legacy["source_versions"][0]["commit"] == OLD_COMMIT, "legacy 90c/6835 source versions")
    closed = " ".join(legacy["closed_symbols"])
    for token in ("schema_version 2.0 is never accepted", "contract_id r1 requires schema_version 2.1", "historical pending schema", "original_pending_canonical_sha256 is accepted only"):
        require(token in closed, f"legacy closed symbol missing {token}")
    never = " ".join(legacy["never"])
    for token in ("reset, delete or silently rewrite", "rewrite immutable old history/archive/local audit bytes in place", "drop intent UUID, dispatch, verification, scope, timestamps", "promote generic", "recreate or rotate K_install", "emit canonical"):
        require(token in never, f"legacy prohibition missing {token}")
    rows = legacy["migration_state_transition_table"]
    require([x["state"] for x in rows] == ["LEGACY_ACTIVE_2_0_VALID", "LEGACY_ACTIVE_2_0_DISPATCHED", "LEGACY_ACTIVE_2_0_KEY_UNAVAILABLE_OR_CORRUPT", "LEGACY_IMMUTABLE_HISTORY_OR_ARCHIVE", "LEGACY_LOCAL_DISPOSITION_AUDIT_2_0"], "legacy transition state table")
    active_actions = " ".join(rows[0]["atomic_actions"])
    for token in ("exact original legacy bytes", "original.bin", ".manifest.json", "verified matching commitment", "explicit authorized recoverable migration journal", "copy every original fact unchanged", "never alter raw quarantine member/manifest bytes"):
        require(token in active_actions, f"active migration action missing {token}")
    require(rows[0]["output"] == "r1 pending at intents/<device_ref>.json with provenance.record_origin=LEGACY_2_0_MIGRATED" and rows[0]["no_new_write"].startswith("A migrated legacy record never satisfies"), "legacy active output/no new write")
    require(rows[1]["atomic_actions"][0].startswith("same explicit") and "irreversible write_dispatched=true" in " ".join(rows[1]["atomic_actions"]), "legacy dispatched fact preservation")
    require("leave exact raw legacy facts/active slot in place" in " ".join(rows[2]["atomic_actions"]) and any("explicit pure-local disposition by stored intent UUID plus confirmation" in x for x in rows[2]["allowed_next"]), "legacy missing key no rewrite/dispose")
    require("do not rewrite" in " ".join(rows[3]["atomic_actions"]) and "public canonical export" in rows[3]["forbidden_next"], "legacy immutable history")
    require("old original_pending_sha256 field" in " ".join(rows[4]["preconditions"] + rows[4]["atomic_actions"]) and "legacy_local_disposition_receipt" in rows[4]["output"] and any("silent relabel" in item for item in rows[4]["forbidden_next"]), "legacy audit old digest/digest rename/receipt")
    provenance = legacy["provenance"]
    require(provenance["schema_ref"] == "#/record_provenance_schema" and "record_origin=LEGACY_2_0_MIGRATED" in provenance["migrated_record_fields"] and "display_trust=LEGACY_UNTRUSTED_DISPLAY_PRESERVED" in provenance["migrated_record_fields"] and "migration_fact_id=opaque random UUID" in provenance["migrated_record_fields"] and not any("sha256" in x.lower() or "quarantine_original" in x for x in provenance["migrated_record_fields"]), "migration public provenance structure")
    require("internal_only_fields" in provenance and "never in public" in provenance["internal_only_fields"] and "Exact raw bytes and their digest/length are preserved only in ACL-protected" in provenance["original_preservation"], "migration raw preservation internal-only")
    require(legacy["allowed_provenance_tokens"] == {"record_origin": ["NATIVE_R1", "LEGACY_2_0_MIGRATED"], "display_trust": ["TRUSTED_KEYED_METADATA_V1", "LEGACY_UNTRUSTED_DISPLAY_PRESERVED"]}, "exact provenance token set")
    digest = legacy["disposition_digest"]
    require(digest["field"] == "original_pending_sha256" and digest["algorithm"] == "SHA-256" and digest["preimage"] == "EXACT_CANONICAL_R1_AUDIT_SNAPSHOT_JSON_V1_BYTES" and "ensure_ascii=False, sort_keys=True, separators=(',', ':')) then UTF-8 encode" in digest["serialization"] and "no trailing newline" in digest["serialization"] and "exact raw .original.bin SHA-256/length/path remain ACL internal manifest only" in digest["legacy_receipt_digest"], "original_pending_sha256 exact snapshot digest definition")
    quarantine = legacy["quarantine"]
    require(quarantine["schema_ref"] == "#/legacy_2_0_quarantine_schema" and quarantine["root"] == "legacy-quarantine" and quarantine["two_distinct_artifacts"] is True and quarantine["raw_member_never_reserialized"] is True and quarantine["original_byte_artifact"].endswith(".original.bin") and quarantine["metadata_manifest_artifact"].endswith(".manifest.json") and quarantine["public_export"] is False and quarantine["acl"] == "current-user ACL-protected internal storage only" and quarantine["internal_canonical_allowed"] is True, "quarantine split raw/manifest/internal ACL boundary")
    old_pending = contract["legacy_2_0_pending_intent_schema"]
    old_audit = contract["legacy_2_0_local_disposition_audit_schema"]
    require(old_pending["properties"]["schema_version"] == {"const": "2.0"} and old_pending["properties"]["contract_id"] == {"const": OLD_CONTRACT_ID} and old_pending["properties"]["canonical_device_key"]["pattern"] == HEX64 and "device_ref" not in old_pending["properties"], "legacy pending closed 2.0/canonical-only-internal")
    require("original_pending_canonical_sha256" in old_audit["required"] and "original_pending_sha256" not in old_audit["properties"], "legacy audit exact old digest")
    quarantine_schema = contract["legacy_2_0_quarantine_schema"]
    require(quarantine_schema["properties"]["record_type"] == {"const": "legacy_2_0_quarantine_manifest"} and quarantine_schema["properties"]["origin_schema_version"] == {"const": "2.0"} and "original_payload" not in quarantine_schema["required"] and "raw_member_ref" in quarantine_schema["required"] and "raw_member_byte_length" in quarantine_schema["required"] and "raw_member_sha256" in quarantine_schema["required"] and "journal_id" in quarantine_schema["required"], "legacy quarantine manifest schema/raw member split")
    require("raw member is a separate exact byte artifact" in quarantine_schema["title"] and "may enter CLI" in quarantine_schema["x-access-boundary"], "legacy quarantine schema/internal access")
    locator = contract["protected_internal_intent_locator_schema"]
    require(locator["properties"]["never_public"] == {"const": True} and "canonical_device_key_internal" in locator["required"] and "pending_record_byte_length" in locator["required"] and locator["properties"]["pending_digest_input"] == {"const": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256"} and "intents/.locators" in contract["identifier_and_path_policy"]["path_derivation"]["internal_intent_locator"], "internal intent locator exact bytes/ACL/nonpublic")


def validate_rework_policy(contract: dict[str, Any], schema: dict[str, Any]) -> None:
    identity = contract["device_identity_policy"]
    key = identity["installation_identity_key"]
    commitment = key["key_commitment"]
    require(commitment["formula"] == "lowercase_hex(HMAC-SHA-256(K_install, ASCII(\"adbflow.install.key_commitment.v1\") || 0x00))" and commitment["hmac_domain"] == "adbflow.install.key_commitment.v1\\x00" and commitment["output_bytes"] == 32 and commitment["stored_path"] == "auth/authority-map.commitment.json" and commitment["domain_separated_from_device_ref"] is True and commitment["used_to_derive_device_ref_or_alias"] is False, "key commitment exact narrow domain/path")
    require("constant-time comparison of the full 32-byte digest" in commitment["comparison"] and "same-user" in commitment["same_os_user_limit"], "key commitment constant-time/same-user boundary")
    vector = identity["runtime_and_oracle_requirements"]["conformance_vector"]
    key1 = bytes.fromhex(vector["k_install_hex"])
    require(oracle_key_commitment(key1) == KEY_COMMITMENT_VECTOR == vector["key_commitment_hex"] and vector["key_commitment_hex"] not in (vector["device_ref"], vector["canonical_device_key"]), "independent key commitment vector/domain separation")
    states = {x["id"]: x for x in key["commitment_lifecycle"]["states"]}
    require(set(states) == {"VIRGIN_ELIGIBLE", "INCOMPLETE_KEY_ONLY", "INCOMPLETE_VERIFIER_ONLY", "COMPLETE_MATCH", "R1_FOOTPRINT_MISSING_KEY_OR_VERIFIER", "PRE_R1_KEY_WITHOUT_VERIFIER", "KEY_OR_VERIFIER_PATH_OR_ACL_ERROR", "EXACT32_KEY_VERIFIER_MISMATCH"}, "key commitment state set")
    require(states["VIRGIN_ELIGIBLE"]["action"] == "AUTHORIZED_VIRGIN_PROVISIONING_ONLY" and states["INCOMPLETE_KEY_ONLY"]["action"].startswith("EXPLICIT_AUTHORIZED_SAME_JOURNAL_RECOVERY_ONLY") and states["INCOMPLETE_VERIFIER_ONLY"]["action"].startswith("EXPLICIT_AUTHORIZED_SAME_JOURNAL_RECOVERY_ONLY") and states["R1_FOOTPRINT_MISSING_KEY_OR_VERIFIER"]["action"].startswith("UNAVAILABLE_OR_CORRUPT") and states["EXACT32_KEY_VERIFIER_MISMATCH"]["action"].startswith("WRONG_OR_CORRUPT"), "key commitment lifecycle closed actions")
    outcome = key["commitment_lifecycle"]["error_outcome"]
    require(outcome == {"reason_code": "INTERNAL_ERROR", "state": "FAIL", "exit_code": 30, "verified": None, "verified_scope": "NONE", "write_dispatched": False, "observed_transition": False, "pending_effect": "EXISTING_UNCHANGED", "zero_popen_zero_write": True}, "key commitment fail-closed outcome")
    tx = key["commitment_lifecycle"]["provisioning_transaction"]
    require(tx["virgin_only"] is True and tx["key_and_verifier_same_recoverable_transaction"] is True and tx["no_auto_repair"] is True and tx["acl_metadata_first"].startswith("Before K_install") and tx["journal_path"] == "auth/authority-map.commitment.journal.json" and tx["stages"] == ["PREPARED_ACL_ENFORCED", "KEY_COMMITTED", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "CLEARED"], "key commitment contention/recoverable/ACL-first transaction")
    up = key["commitment_lifecycle"]["pre_r1_upgrade"]
    require(up["hash_current_existing_key_to_self_authorize"] is False and up["ordinary_auth_or_derive_may_upgrade"] is False and any("trusted backup/source" in x for x in up["required"]), "pre-r1 key upgrade never self-blesses")
    restore = key["commitment_lifecycle"]["backup_restore"]
    require(restore["restore_key_and_verifier_as_pair"] is True and restore["verify_match_constant_time"] is True and restore["mismatch_or_missing_pair"].startswith("INTERNAL_ERROR fail-closed"), "backup validates key+commitment pair")

    cs = contract["installation_key_commitment_schema"]
    js = contract["installation_key_provisioning_journal_schema"]
    require(cs["additionalProperties"] is False and cs["properties"]["commitment_hex"] == {"type": "string", "pattern": HEX64} and cs["properties"]["comparison"] == {"const": "CONSTANT_TIME_FULL_32_BYTES"} and cs["properties"]["never_public"] == {"const": True} and "K_install" not in cs["required"] and "raw_serial" not in cs["properties"], "closed internal commitment sidecar no key/serial")
    require(js["additionalProperties"] is False and js["properties"]["authorization_evidence_sha256"]["pattern"] == HEX64 and js["properties"]["stage"]["enum"] == ["PREPARED_ACL_ENFORCED", "KEY_COMMITTED", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED"] and js["properties"]["never_public"] == {"const": True} and "key_bytes" not in js["properties"], "closed internal key journal/stages")

    locator = contract["protected_internal_intent_locator_schema"]
    require(locator["properties"]["pending_digest_input"] == {"const": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256"} and "pending_record_byte_length" in locator["required"] and locator["properties"]["allowed_uses"] == {"const": ["KEYED_REF_LOCAL_LOOKUP", "PURE_LOCAL_DISPOSITION", "CANONICAL_LOCK_EPOCH_CHECK"]} and locator["properties"]["forbidden_effects"] == {"const": ["TRANSPORT", "AUTH_REVIVAL", "TARGET_BINDING", "POPEN", "WRITE"]} and locator["properties"]["raw_serial_or_key_present"] == {"const": False} and locator["properties"]["never_public"] == {"const": True}, "r1 locator frozen fields/capabilities")
    require(locator["properties"]["provenance"] == contract["record_provenance_schema"], "r1 locator exact provenance schema")
    legacy_l = contract["protected_internal_legacy_intent_locator_schema"]
    require(legacy_l["properties"]["allowed_scope"] == {"const": "KEY_INDEPENDENT_PURE_LOCAL_LEGACY_DISPOSE_ONLY"} and legacy_l["properties"]["display_trust"] == {"const": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED"} and "device_ref" not in legacy_l["properties"] and legacy_l["properties"]["raw_serial_or_key_present"] == {"const": False} and legacy_l["properties"]["never_public"] == {"const": True}, "key-independent legacy locator no ref/raw serial/key")
    tomb = contract["internal_intent_locator_tombstone_schema"]
    require(tomb["properties"]["never_public"] == {"const": True} and "canonical_device_key_internal" not in tomb["properties"] and "canonical_device_key" not in tomb["properties"] and "raw_serial" not in tomb["properties"], "canonical-free internal tombstone")
    ilp = contract["internal_intent_locator_policy"]
    require(ilp["policy_id"] == "ACL_INTERNAL_LOCATOR_EXACT_BYTES_AND_KEY_INDEPENDENT_LEGACY_VARIANT" and ilp["schemas"] == ["#/protected_internal_intent_locator_schema", "#/protected_internal_legacy_intent_locator_schema", "#/internal_intent_locator_tombstone_schema"], "locator policy schema refs")
    require("exact committed r1 pending JSON V1 bytes" in ilp["pending_digest_byte_stream"] and "Never reserialize another representation" in ilp["pending_digest_byte_stream"] and "Every pending fact mutation" in ilp["mutable_pending_rule"] and "one recoverable journal" in ilp["mutable_pending_rule"], "locator exact-byte atomic mutation rule")
    require("epoch_pin integer requires epoch_state=PINNED" in ilp["epoch_rule"] and "never a wildcard" in ilp["epoch_rule"] and ilp["error_mapping"]["lock_busy"] == "DEVICE_LOCKED" and ilp["error_mapping"]["ordinary_reauto_repair"] is False, "locator epoch/error mapping")
    require(ilp["cleanup_transaction"]["valid_recovered_states"] == ["complete original pending plus exact matching active locator", "complete immutable history/audit/receipt plus matching tombstone and no active pending/locator"] and "never repaired automatically" in ilp["cleanup_transaction"]["invalid_states"], "locator cleanup/journal recovered states")
    require(ilp["authorized_recovery"].startswith("Only explicit same-owner") and "same-user" in ilp["same_user_boundary"].lower(), "locator explicit recovery/ACL boundary")

    byte_policy = contract["byte_stream_digest_policy"]
    fixture = byte_policy["fixture"]
    raw = fixture["raw_text_utf8"].encode("utf-8")
    canonical = json.dumps(json.loads(fixture["raw_text_utf8"]), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    partial = raw[:len(raw) // 2]
    require(len(raw) == fixture["raw_byte_length"] == 89 and hashlib.sha256(raw).hexdigest() == fixture["raw_bytes_sha256"] == RAW_FIXTURE_SHA, "raw legacy fixture exact bytes")
    require(len(canonical) == fixture["canonical_reserialized_byte_length"] == 76 and hashlib.sha256(canonical).hexdigest() == fixture["canonical_reserialized_sha256"] == CANON_FIXTURE_SHA and fixture["raw_differs_from_canonical_reserialization"] is True, "raw fixture differs from canonical reserialization")
    require(len(partial) == fixture["partial_write_byte_length"] == 44 and hashlib.sha256(partial).hexdigest() == fixture["partial_write_sha256"] == PARTIAL_FIXTURE_SHA and fixture["partial_write_must_not_match_manifest"] is True, "partial write fixture length/hash mismatch")
    require(byte_policy["definitions"]["raw_legacy_member_bytes"].startswith("Exact bytes stored in .original.bin") and "never decoded/re-encoded" in byte_policy["definitions"]["raw_legacy_member_bytes"] and byte_policy["definitions"]["r1_pending_json_v1_bytes"].endswith("no trailing newline; locator digest hashes exactly these committed bytes."), "named byte stream digest inputs")
    digest_inputs = byte_policy["digest_inputs"]
    require(digest_inputs["original_record_sha256"].startswith("manifest.raw_member_sha256 = SHA-256(exact raw .original.bin member bytes") and digest_inputs["original_record_byte_length"].startswith("manifest.raw_member_byte_length = exact byte length") and digest_inputs["locator_pending_record_sha256"].startswith("SHA-256(exact committed r1 pending JSON V1 bytes") and digest_inputs["original_pending_sha256"].startswith("SHA-256(canonical UTF-8 JSON V1 of immutable redacted original_pending snapshot"), "named original_record/locator/audit digest inputs")

    authorization = contract["legacy_2_0_migration_policy"]["authorization_and_trigger"]
    entry = authorization["protected_entry"]
    require(authorization["default"] == "EXPLICIT_LOCAL_OPERATOR_SELECTION_ONLY_NEVER_AUTOMATIC" and entry["public_adb_operation"] is False and entry["in_14_operations_or_exit_catalog"] is False and entry["accepts_user_path"] is False, "explicit non-public migration entry")
    require(set(entry["not_available_through"]) >= {"startup", "ordinary intent.list/read/stat", "auth update", "dispose/restore read", "ordinary write", "ordinary recovery read"} and "explicit local confirmation" in entry["requires"] and "valid K_install plus approved matching commitment" in entry["requires"], "no automatic migration entry/required inputs")
    journal = authorization["journal"]
    require(journal["auto_resume"] is False and journal["auto_rollback"] is False and journal["required_for_every_migration_or_recovery"] is True and journal["incomplete_journal_ordinary_operation_result"].startswith("INTERNAL_ERROR/FAIL/30/verified=null"), "migration journal prevents auto/incomplete operations")
    require([x["phase"] for x in authorization["crash_phases"]] == ["PREPARED_ACL_ENFORCED", "QUARANTINE_RAW_WRITTEN", "QUARANTINE_MANIFEST_WRITTEN", "MIGRATION_PENDING_WRITTEN", "LOCATOR_WRITTEN", "ACTIVE_SWITCHED", "ROLLBACK_REQUIRED"] and all(x["allowed"].startswith("same authorized") for x in authorization["crash_phases"]), "migration crash/recovery phase table")
    require("double migration" in authorization["recovery"]["forbid"] and "new Popen/write" in authorization["recovery"]["forbid"] and authorization["recovery"]["idempotent"] is True, "migration recovery no double/new write")
    consent = contract["local_operator_authorization_evidence_schema"]
    mj = contract["legacy_migration_journal_schema"]
    require(consent["properties"]["explicit_local_selection"] == {"const": True} and consent["properties"]["single_transaction"] == {"const": True} and consent["properties"]["never_public"] == {"const": True} and set(consent["properties"]["operation_scope"]["enum"]) == {"LEGACY_2_0_MIGRATION", "R1_KEY_COMMITMENT_UPGRADE", "AUTHORIZED_LOCATOR_RECOVERY", "AUTHORIZED_KEY_PROVISIONING_RECOVERY"}, "operator consent closed scopes")
    require(mj["properties"]["tool_id"] == {"const": "adbflow.protected.local.legacy_migration"} and mj["properties"]["tool_version"] == {"const": "r1"} and mj["properties"]["never_public"] == {"const": True} and "authorization_evidence_sha256" in mj["required"] and "source_original_bytes_sha256" in mj["required"] and "prepared_pending_sha256" in mj["required"] and "epoch_state" in mj["required"], "migration journal input/output/authorization hashes")

    q = contract["legacy_2_0_quarantine_schema"]
    require(q["additionalProperties"] is False and q["properties"]["record_type"] == {"const": "legacy_2_0_quarantine_manifest"} and "original_payload" not in q["properties"] and q["properties"]["never_public"] == {"const": True}, "quarantine manifest no embedded payload")
    public_prov = contract["record_provenance_schema"]
    public_prov_keys = {"provenance_version", "record_origin", "origin_contract_id", "origin_schema_version", "display_trust", "device_ref_derivation", "migration_tool_version", "migration_fact_id"}
    require(set(public_prov["properties"]) == public_prov_keys and set(public_prov["required"]) == public_prov_keys and not ({"original_record_sha256", "original_record_byte_length", "quarantine_ref", "quarantine_original_ref", "quarantine_manifest_ref"} & set(public_prov["properties"])), "public provenance contains opaque fact/version markers only")
    require(contract["pending_intent_schema"]["properties"]["provenance"] == public_prov and schema["$defs"]["pending_intent"]["properties"]["provenance"] == public_prov, "pending provenance public-safe schema sync")
    receipt = contract["legacy_local_disposition_receipt_schema"]["properties"]
    require(set(receipt["legacy_origin"]["properties"]) == {"record_type", "source_contract_id", "source_schema_version", "archive_fact_id", "display_trust"} and not ({"raw_member_ref", "raw_member_sha256", "raw_member_byte_length", "manifest_ref"} & set(receipt["legacy_origin"]["properties"])) and "archive_fact_id" in receipt["receipt_provenance"]["required"] and "journal_id" not in receipt["receipt_provenance"]["properties"], "legacy public receipt hides raw digest/length/internal paths")
    public_objects = [contract["pending_intent_schema"], contract["local_disposition_audit_schema"], contract["legacy_local_disposition_receipt_schema"], contract["operation_data"]["intent.list"], contract["operation_data"]["intent.dispose"], schema["$defs"]["pending_intent"], schema["$defs"]["legacy_local_disposition_receipt"]]
    forbidden_public_raw_keys = {"original_record_sha256", "original_record_byte_length", "quarantine_ref", "quarantine_original_ref", "quarantine_manifest_ref", "raw_member_sha256", "raw_member_byte_length", "raw_member_ref", "manifest_ref"}
    for obj in public_objects:
        for path, key in walk_property_names(obj, "public"):
            require(key not in forbidden_public_raw_keys, f"public raw-record digest/length/internal path forbidden at {path}.{key}")
    auth_shape = contract["data_shapes"]["authorization"]["properties"]
    require(auth_shape["alias"]["pattern"] == "^device-[0-9a-f]{10}$" and auth_shape["masked_serial"]["pattern"] == "^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$", "authorization contract trusted keyed display patterns")
    require(schema["$defs"]["authorization"]["properties"]["alias"]["pattern"] == "^device-[0-9a-f]{10}$" and schema["$defs"]["authorization"]["properties"]["masked_serial"]["pattern"] == "^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$", "authorization schema trusted keyed display patterns")
    public_json = json.dumps([contract["pending_intent_schema"],contract["local_disposition_audit_schema"],contract["legacy_local_disposition_receipt_schema"],schema["$defs"]["pending_intent"],schema["$defs"]["authorization"]], ensure_ascii=False)
    require("LEGACY_UNVERIFIED" not in public_json and "LEGACY_UNVERIFIED" not in json.dumps(contract["legacy_2_0_migration_policy"], ensure_ascii=False), "exact provenance tokens only; stale LEGACY_UNVERIFIED removed")


def validate_catalog(contract: dict[str, Any], schema: dict[str, Any], v1: dict[str, Any], *, check_doc: bool = True) -> dict[str, object]:
    require(contract.get("contract_id") == NEW_CONTRACT_ID, "r1 contract_id")
    require(contract.get("schema_version") == NEW_SCHEMA_VERSION, "r1 schema_version")
    require(contract.get("status") == CANDIDATE_STATUS, "unsigned candidate status")
    authority = contract.get("authority", {})
    require(authority.get("candidate_only") is True and authority.get("normative_for_current_candidate_review") is True, "candidate authority scope")
    require(authority.get("normative_for_frozen_v2_contract") is False, "r1 not normative for frozen v2")
    require(authority.get("final_authority") is False and authority.get("authoritative_runtime_contract") is False, "r1 final/runtime authority must be false")
    require("architect_signoff" not in contract, "historical approval block must not be carried as r1 signoff")
    revision = contract["revision"]
    require(revision == {
        "revision_id": "adbflow-v2-m7-option1-device-ref-r1",
        "candidate_status": CANDIDATE_STATUS,
        "parent_authority_commit": OLD_COMMIT,
        "parent_contract_id": OLD_CONTRACT_ID,
        "parent_schema_version": "2.0",
        "parent_role": "HISTORICAL_90C_EVIDENCE_ONLY_NOT_AUTHORITY_FOR_R1",
        "delivery_scope": "Contract JSON, structural schema, generated readable contract/review, renderer and validator candidate only; no production runtime, official tests, certification, QA or real-device change.",
        "required_review_before_authority": ["ARCHITECT_SEMANTIC_SIGNOFF", "ARCHITECT_RELEASE_DECISION", "INDEPENDENT_QA_VALIDATION"],
        "unsigned": True,
        "candidate_iteration": "r1-review-rework-1",
        "supersedes_candidate_commit": REWORKED_CANDIDATE_COMMIT,
        "supersedes_candidate_role": "PRIOR_UNSIGNED_CANDIDATE_SUPERSEDED_FOR_ARCHITECT_REVIEW_NOT_AUTHORITY",
    }, "revision metadata")
    require(OLD_COMMIT in contract.get("supersedes", "") and "historical evidence only" in contract.get("supersedes", ""), "90c supersession/historical role")

    review = contract["candidate_review"]
    require(review["candidate_status"] == CANDIDATE_STATUS, "candidate review status")
    require(review["architect_signoff"] == "PENDING_NOT_SIGNED" and review["independent_qa_signoff"] == "PENDING_NOT_SIGNED", "architect and QA pending")
    require(review["product_pass"] == "NOT_CLAIMED_NOT_AUTHORIZED" and review["release_status"] == "NOT_RELEASED_NOT_AUTHORIZED", "no product/release claim")
    require(review["implementation_status"] == "NOT_AUTHORIZED_BY_THIS_CANDIDATE", "no implementation authorization claim")
    require(review["prior_candidate_review"]["commit"] == REWORKED_CANDIDATE_COMMIT and review["prior_candidate_review"]["used_for_runtime_or_product_signoff"] is False, "prior 7939 candidate remains unsigned/non-runtime")
    owner = review["owner_decision"]
    require(owner["item"] == "Item132" and owner["decision"] == "APPROVED_OPTION1_PUBLIC_DEVICE_IDENTITY_GOVERNANCE_HARDENING" and owner["selected_option"] == "Option1", "Owner Item132 Option1 decision")
    require(review["architect_direction"] == {
        "received_date": "2026-12-29",
        "status": "FORMAL_DIRECTION_FOR_UNSIGNED_CANDIDATE_NOT_SIGNOFF",
        "selected_contract_id": NEW_CONTRACT_ID,
        "selected_schema_version": NEW_SCHEMA_VERSION,
        "selected_option": "Option1",
    }, "formal architect direction metadata")
    require(len(review["preserved_90c_semantics"]) == 7, "preserved 90c semantic checklist")
    preserved = " ".join(review["preserved_90c_semantics"])
    for token in ("POSITIVE/TRUSTED_NEGATIVE/UNKNOWN", "Option A", "M2", "Popen", "B3", "SSID", "46 reasons", "230 exit rows"):
        require(token in preserved, f"preserved 90c semantics missing {token}")
    require(len(review["remaining_signoff_questions"]) == 3 and any("signoff" in x.lower() for x in review["remaining_signoff_questions"]), "architect/QA signoff questions pending")

    semantic_keys = [
        "contract_id", "schema_version", "supersedes", "state_exit", "modes", "operations", "exit_catalog",
        "reason_definitions", "catalog_axes", "pending_effects", "reachability_freeze", "envelope_fields",
        "envelope_json_schema_file", "observation_contract", "truth_model", "write_precondition_rules", "dispatch_policy",
        "marker_policy", "outcome_preservation_overlays", "pending_binding_policy", "pending_intent_schema",
        "local_disposition_policy", "local_disposition_audit_schema", "b3_authorization_linearization",
        "identifier_and_path_policy", "ssid_validation", "data_shapes", "operation_data", "manual_actions",
        "manual_action_allowed_operations", "next_action_allowed_operations", "next_automatic", "local_state_writes",
        "local_write_semantics", "global_parse_reason", "v1_preservation_and_mapping", "record_provenance_schema",
        "audit_provenance_schema", "legacy_2_0_pending_intent_schema", "legacy_2_0_local_disposition_audit_schema",
        "legacy_2_0_quarantine_schema", "protected_internal_intent_locator_schema", "device_identity_policy",
        "legacy_2_0_migration_policy", "installation_key_commitment_schema",
        "installation_key_provisioning_journal_schema", "local_operator_authorization_evidence_schema",
        "legacy_migration_journal_schema", "legacy_local_disposition_receipt_schema",
        "protected_internal_legacy_intent_locator_schema", "internal_intent_locator_tombstone_schema",
        "internal_intent_locator_policy", "byte_stream_digest_policy",
    ]
    projection = {key: contract[key] for key in semantic_keys}
    projection_sha = hashlib.sha256(json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    mappings = contract["item_mappings"]
    require(mappings["mapping_status"] == "HISTORICAL_90C_TRACKING_MAPPING_PRESERVED_NOT_AUTHORITY_FOR_R1" and mappings["tracking_items"] == [100, 101, 102, 103, 104, 105], "historical Items100-105 tracking range")
    require(mappings["priorities"]["P0"]["tracking_items"] == [100, 101, 102] and mappings["priorities"]["P0"]["contract_mapping"] == "HISTORICAL_90C_MAPPING_PRESERVED" and mappings["priorities"]["P0"]["implementation_and_qa_closure"] == "NOT_CLOSED_BY_CONTRACT_FREEZE", "P0 tracking/closure")
    require(mappings["priorities"]["P1"]["tracking_items"] == [103, 104] and mappings["priorities"]["P1"]["contract_mapping"] == "HISTORICAL_90C_MAPPING_PRESERVED" and mappings["priorities"]["P1"]["implementation_and_qa_closure"] == "PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED", "P1 tracking/closure")
    gate_group = mappings["owner_decision_and_release_gate"]
    require(gate_group["tracking_items"] == [105] and gate_group["bl_id"] is None and gate_group["closure"] == "R1_ARCHITECT_SIGNOFF_AND_QA_GATES_PENDING", "historical Item105 decision/release gate")
    require(len(mappings["items"]) == 6 and len(mappings["qa_defect_mappings"]) == 9, "historical tracking/QA mapping counts")
    require(mappings["priorities"]["P0"]["tracking_items"] + mappings["priorities"]["P1"]["tracking_items"] + gate_group["tracking_items"] == [100, 101, 102, 103, 104, 105], "tracking partition exact")
    require("does not claim independent QA signoff" in mappings["policy"] and "Contract mapping freeze never changes" in mappings["closure_rule"], "item mapping non-closure policy")

    not_covered = contract["not_covered"]
    require(not_covered["status"] == "PENDING_ARCHITECT_SIGNOFF_QA_AND_NOT_COVERED_DOES_NOT_CLOSE_BY_CANDIDATE", "not-covered status")
    require(not_covered["freeze_does_not_close_not_covered_or_pending"] is True, "not-covered candidate boundary")
    require(not_covered["independent_qa_signoff"] == {"status": "PENDING_NOT_SIGNED", "independent_qa_required": True, "signed": False, "claimed_product_pass": False}, "independent QA must remain pending/unsigned")
    surface_ids = {x["id"] for x in not_covered["surfaces"]}
    require({"INDEPENDENT_QA_SIGNOFF", "P1", "BL-03", "BL-04", "BL-05", "API37_PRODUCTION_AND_CERTIFICATION", "REAL_DEVICE_WRITE_LOGIN_POSITIVE_VALIDATION", "V2_PRODUCT_AND_CERTIFICATION_ACCEPTANCE"} == surface_ids, "not-covered surfaces")
    require(all("PENDING" in x["status"] or "NOT_COVERED" in x["status"] for x in not_covered["surfaces"]), "not-covered surface falsely closed")
    require(not_covered["pending_cases_remain_pending"] is True and not_covered["release_no_go_until_required_gates"] is True, "pending/NO-GO boundaries")

    governance = contract["governance_boundaries"]
    require(governance["implementation_authorized_by_this_file"] is False and governance["implementation_start_authority"] == "NONE_PENDING_ARCHITECT_SIGNOFF_AND_FUTURE_RELEASE_DECISION" and governance["formal_decision_required_from"] == ["architect", "independent QA"], "no r1 production implementation start authority")
    frozen = governance["frozen"]
    for flag in ("real_device_write_authorized", "real_device_login_authorized", "positive_validation_authorized", "certification_authorized", "api37_production_or_certification_authorized", "product_pass_claimed", "v1_or_historical_evidence_changed", "production_code_or_official_tests_changed_by_this_candidate", "candidate_authorizes_implementation", "candidate_authorizes_release", "candidate_claims_qa_signoff"):
        require(frozen[flag] is False, f"r1 freeze/non-authorization flag {flag}")
    require(governance["document_status"] == CANDIDATE_STATUS, "governance document status")
    require("candidate_ready_for_review" not in governance, "stale candidate readiness field")
    require(governance["architect_semantic_review_complete"] is False and governance["architect_signoff_status"] == "PENDING_NOT_SIGNED", "r1 architect signoff pending")
    require(governance["release_confirmation_status"] == "NOT_REQUESTED_NOT_SIGNED_NOT_AUTHORIZED", "r1 release not requested")
    require("architect_release_confirmation" not in governance, "no active legacy architect release confirmation in r1 governance")
    historical_trace = governance["historical_90c"]["historical_release_confirmation_trace"]
    require(historical_trace == {"historical_value": "APPROVED_2026-12-28", "scope": "HISTORICAL_90C_ONLY_NOT_AUTHORITY_FOR_R1", "applies_to_r1": False, "source_commit": OLD_COMMIT}, "historical 90c release trace exact scope")
    require(governance["authoritative_runtime_replacement"] is False, "no runtime replacement claimed")
    require(governance["historical_90c"]["role"] == "HISTORICAL_EVIDENCE_ONLY_NOT_AUTHORITY_FOR_R1", "historical 90c governance role")
    hold = contract["prior_freeze_hold"]
    require(hold["commit"] == "c85afacfb8b8212dfe7d3c0d99036328bb498862" and hold["not_valid_as_final_authority_or_production_start"] is True and hold["role"] == "HISTORICAL_90C_ONLY_NOT_AUTHORITY_FOR_R1", "c85 historical hold record")
    require(hold["canonical_v1_sha256"] == V1_SHA256 and hold["old_worktree_crlf_auxiliary_sha256"] == V1_WORKTREE_CRLF_AUXILIARY_SHA256, "c85 canonical/auxiliary hash record")

    state_exit = contract["state_exit"]
    require(state_exit == {"PASS": 0, "MANUAL_REQUIRED": 10, "BLOCKED": 20, "FAIL": 30, "NOT_RUN": 40}, "state exit codes")
    ops = contract["operations"]
    require(list(ops) == list(v1["operations"]), "r1 operation order/set must preserve v1 operations")
    for op in ops:
        if op != "intent.dispose":
            require(ops[op] == v1["operations"][op], f"unchanged operation CLI/options drift: {op}")
    dispose = ops["intent.dispose"]
    old_dispose = v1["operations"]["intent.dispose"]
    require(dispose["cli"] == old_dispose["cli"] and dispose["modes"] == old_dispose["modes"], "intent.dispose CLI/mode identity")
    require(list(dispose["options"]) == ["intent-id", "serial", "device-ref", "confirm-local-disposition"], "intent.dispose M7 locator options")
    require(dispose["options"]["intent-id"] == old_dispose["options"]["intent-id"] and dispose["options"]["confirm-local-disposition"] == old_dispose["options"]["confirm-local-disposition"], "intent.dispose required UUID/confirmation unchanged")
    require(dispose["options"]["serial"]["type"] == old_dispose["options"]["serial"]["type"] and dispose["options"]["serial"]["required"] is False, "serial lookup optional and never required for missing-key dispose")
    require(dispose["options"]["device-ref"] == {"type": "device-ref", "required": False, "required_scope": "OPTIONAL_STORED_REF_LOOKUP"}, "stored device-ref optional locator")
    require(contract["modes"] == v1["modes"], "closed modes")
    public_ops = list(contract["operations"])
    catalog_ops = [*public_ops, "invalid_request"]

    reasons = contract["reason_definitions"]
    require(len(reasons) == 46, f"expected 46 v2 reasons, got {len(reasons)}")
    require(set(reasons) == set(VERIFIED_EXPECTED), "reason set mismatch")
    require("VERIFY_UNAVAILABLE" not in reasons and "INTENT_DISPOSED" not in reasons, "legacy-only reasons must not be emitted")
    require("OBSERVATION_UNAVAILABLE" in reasons and "LOCAL_DISPOSITION_RECORDED" in reasons, "new stable reasons missing")
    for name, spec in reasons.items():
        require(re.fullmatch(r"[A-Z][A-Z0-9_]{1,79}", name), f"invalid reason enum token {name}")
        expected_status, expected_verified = VERIFIED_EXPECTED[name]
        require(spec.get("state") == expected_status, f"reason status mismatch: {name}")
        require(spec.get("exit_code") == state_exit[expected_status], f"reason rc mismatch: {name}")
        require(spec.get("allowed_verified") == [expected_verified], f"reason verified mismatch: {name}")
        require(isinstance(spec.get("message"), str) and spec["message"], f"fixed message missing: {name}")

    axes = contract["catalog_axes"]
    rows = contract["exit_catalog"]
    require(isinstance(rows, list) and len(rows) == 230, f"expected 230 explicit exits, got {len(rows) if isinstance(rows, list) else 'not-list'}")
    require(set(axes) == {"phase", "state", "cancel", "fault", "status", "verified_scope", "pending_effect"}, "axis definitions")
    require(set(axes["status"]) == set(state_exit), "status enum")
    require(len(axes["status"]) == len(set(axes["status"])), "duplicate status enum")
    scopes = set(axes["verified_scope"])
    require(scopes == {"NONE", "HOST_INVENTORY", "DEVICE_BASELINE", "ASSOCIATION_AND_USABLE_IP", "ACCOUNT_PRESENCE_ONLY", "AUTHORIZATION_METADATA", "LOCAL_INTENT_METADATA", "PLAN_ONLY"}, "scope enum")
    pending_effects = set(contract["pending_effects"])
    require(pending_effects == set(axes["pending_effect"]), "pending effect enum mismatch")
    required_row_fields = {"id", "operation", "phase", "state", "cancel", "fault", "reason_code", "status", "exit_code", "verified", "verified_scope", "write_dispatched", "observed_transition", "pending_effect"}
    ids: set[str] = set()
    signatures: set[tuple[object, ...]] = set()
    derived_axes = {key: set() for key in ("phase", "state", "cancel", "fault", "pending_effect")}
    by_op: dict[str, list[dict[str, Any]]] = {op: [] for op in catalog_ops}

    for row in rows:
        require(isinstance(row, dict) and set(row) == required_row_fields, f"row field set: {row.get('id')}")
        rid = row["id"]
        require(isinstance(rid, str) and re.fullmatch(r"[a-z][a-z0-9_.-]{2,127}", rid), f"row id: {rid}")
        require(rid not in ids, f"duplicate row id: {rid}")
        ids.add(rid)
        op = row["operation"]
        require(op in catalog_ops, f"undeclared operation in row: {op}")
        by_op[op].append(row)
        for axis in ("phase", "state", "cancel", "fault"):
            require(isinstance(row[axis], str) and row[axis] in axes[axis], f"illegal {axis} enum in {rid}: {row[axis]}")
            derived_axes[axis].add(row[axis])
        require(row["pending_effect"] in pending_effects, f"illegal pending effect in {rid}")
        derived_axes["pending_effect"].add(row["pending_effect"])
        reason = row["reason_code"]
        require(reason in reasons, f"undeclared reason in {rid}: {reason}")
        status = row["status"]
        require(status in state_exit, f"illegal status in {rid}: {status}")
        require(reasons[reason]["state"] == status, f"reason/status contradiction in {rid}")
        require(type(row["exit_code"]) is int and row["exit_code"] == state_exit[status], f"rc contradiction in {rid}")
        require(row["verified"] is True or row["verified"] is False or row["verified"] is None, f"illegal verified in {rid}")
        require(row["verified"] == VERIFIED_EXPECTED[reason][1], f"verified/status/reason contradiction in {rid}")
        require(row["verified_scope"] in scopes, f"illegal scope in {rid}")
        require(type(row["write_dispatched"]) is bool and type(row["observed_transition"]) is bool, f"non-boolean dispatch fact in {rid}")
        signature = (op, row["phase"], row["state"], row["cancel"], row["fault"])
        require(signature not in signatures, f"duplicate operation/phase/axis combination in {rid}")
        signatures.add(signature)

    for axis in derived_axes:
        require(derived_axes[axis] == set(axes[axis]), f"axis enum {axis} is not exact derived set")
        require(len(axes[axis]) == len(set(axes[axis])), f"duplicate {axis} enum")
    require(all(by_op[op] for op in catalog_ops), "every declared operation needs exits")
    require(not any(row["reason_code"] == "INVALID_REQUEST" for op in public_ops for row in by_op[op]), "INVALID_REQUEST leaked into executable op")
    require(len(by_op["invalid_request"]) == 1 and by_op["invalid_request"][0]["reason_code"] == "INVALID_REQUEST", "global sentinel exit")

    derived_reasons_by_op = {op: {row["reason_code"] for row in by_op[op]} for op in catalog_ops}
    require(set(derived_reasons_by_op["invalid_request"]) == {"INVALID_REQUEST"}, "sentinel reason whitelist")
    require(derived_reasons_by_op["intent.dispose"] == DISPOSE_REASONS, f"dispose whitelist drift: {sorted(derived_reasons_by_op['intent.dispose'])}")
    require(all(not r.startswith("AUTHORIZATION_") and r not in {"DEVICE_UNAUTHORIZED", "OUTCOME_UNKNOWN", "OBSERVATION_UNAVAILABLE", "TRANSPORT_DISCONNECTED", "READ_TIMEOUT", "USER_CANCELLED"} for r in derived_reasons_by_op["intent.dispose"]), "live-auth/transport/cancel reason leaked into pure-local dispose")
    for reason in reasons:
        require(any(reason in allowed for allowed in derived_reasons_by_op.values()), f"unused reason definition: {reason}")
        if reason == "LOCAL_DISPOSITION_RECORDED":
            require([op for op in public_ops if reason in derived_reasons_by_op[op]] == ["intent.dispose"], "local disposition reason reach")
        if reason == "INVALID_REQUEST":
            require(not any(reason in derived_reasons_by_op[op] for op in public_ops), "invalid request executable reach")

    for row in rows:
        rid, reason = row["id"], row["reason_code"]
        wd, tr = row["write_dispatched"], row["observed_transition"]
        if tr:
            require(row["operation"] == "wifi.connect" and wd is True and reason == "WIFI_ASSOCIATION_AND_IP_OBSERVED" and row["verified"] is True and row["status"] == "PASS", f"dual-evidence transition contradiction in {rid}")
            require(row["verified_scope"] == "ASSOCIATION_AND_USABLE_IP", f"transition scope in {rid}")
            require("PRE_NEGATIVE" in row["state"] or "TRUSTED_PRE_NEGATIVE" in row["state"] or "TRUSTED_POST_POSITIVE" in row["state"], f"transition evidence axis in {rid}")
        if wd:
            require(row["operation"] == "wifi.connect" and reason in {"OUTCOME_UNKNOWN", "WIFI_ASSOCIATION_AND_IP_OBSERVED", "PERMISSION_DENIED", "CONNECT_REJECTED", "VERIFICATION_MISMATCH"}, f"uncontracted write in {rid}")
            require(row["pending_effect"] not in {"NONE", "EXISTING_UNCHANGED", "ABORTED_ARCHIVED"}, f"dispatched fact without intent effect in {rid}")
        if reason == "OUTCOME_UNKNOWN":
            require(row["operation"] == "wifi.connect" and wd is True and tr is False and row["verified"] is None and row["status"] == "BLOCKED", f"OUTCOME_UNKNOWN invariants in {rid}")
        if reason == "USER_CANCELLED":
            require(wd is False and tr is False and row["verified"] is None and row["status"] == "NOT_RUN" and row["cancel"].startswith("OBSERVED_BEFORE_POPEN"), f"USER_CANCELLED invariants in {rid}")
        if reason == "LOCAL_DISPOSITION_RECORDED":
            require(row["operation"] == "intent.dispose" and row["status"] == "PASS" and row["exit_code"] == 0 and row["verified"] is None and wd is False and tr is False and row["pending_effect"] == "LOCAL_DISPOSITION_ARCHIVED", f"local disposition invariants in {rid}")
        if reason == "INTERNAL_ERROR":
            require(row["verified"] is None and wd is False and tr is False and row["status"] == "FAIL", f"internal error invariants in {rid}")
        if reason == "PRODUCTION_ADB_UNTRUSTED":
            require(wd is False and tr is False and row["verified"] is False and row["status"] == "BLOCKED", f"trust pin invariants in {rid}")
        if reason == "UNSUPPORTED_OS":
            require(wd is False and tr is False and row["verified"] is None and row["status"] == "BLOCKED" and row["pending_effect"] in {"NONE", "EXISTING_UNCHANGED"}, f"UNSUPPORTED_OS/API37 invariants in {rid}")
        if reason == "AUTHORIZATION_EXPIRED_BEFORE_WRITE":
            require(row["operation"] == "wifi.connect" and wd is False and tr is False and row["verified"] is False and row["status"] == "NOT_RUN", f"pre-write expiration invariants in {rid}")
        if reason == "OBSERVATION_UNAVAILABLE" or reason == "READ_TIMEOUT":
            require(row["verified"] is None and wd is False and tr is False, f"UNKNOWN observation invariants in {rid}")
        if row["status"] == "PASS" and row["verified"] is None:
            require(reason == "LOCAL_DISPOSITION_RECORDED", f"PASS/null contradiction in {rid}")

    reach = contract["reachability_freeze"]
    expected_reach = {
        "USER_CANCELLED": CANCELLABLE, "PRODUCTION_ADB_UNTRUSTED": TRUST_PIN, "UNSUPPORTED_OS": API_RANGE_READS,
        "OBSERVATION_UNAVAILABLE": OBSERVATION_READS, "AUTHORIZATION_EXPIRED": LIVE_AUTH_EXPIRED,
        "AUTHORIZATION_EXPIRED_BEFORE_WRITE": ["wifi.connect"], "DEVICE_UNAUTHORIZED": AUTH_DENIED,
        "OUTCOME_UNKNOWN": ["wifi.connect"], "LOCAL_DISPOSITION_RECORDED": ["intent.dispose"],
        "INTERNAL_ERROR": sorted(public_ops),
    }
    for reason, expected_ops in expected_reach.items():
        actual = sorted(op for op in public_ops if reason in derived_reasons_by_op[op])
        require(actual == expected_ops, f"reachability drift for {reason}: {actual}")
        require(reach[reason]["operations"] == expected_ops, f"declared reachability drift for {reason}")
    require(len(CANCELLABLE) == 9 and len(TRUST_PIN) == 9 and len(API_RANGE_READS) == 7, "independent reachability oracle")

    pending = contract["pending_intent_schema"]
    expected_pending_fields = {"record_type", "schema_version", "contract_id", "device_ref", "operation", "intent_id", "phase", "created_at", "updated_at", "write_dispatched", "observed_transition", "verified", "verified_scope", "original_device", "provenance"}
    require(pending.get("additionalProperties") is False, "pending schema must be closed")
    require(set(pending.get("properties", {})) == expected_pending_fields, "pending field set drift")
    require(set(pending.get("required", [])) == expected_pending_fields, "pending required field set drift")
    require(pending["properties"]["intent_id"]["pattern"] == UUID4, "pending canonical lowercase UUID4")
    require(pending["properties"]["phase"]["enum"] == ["armed", "dispatched"], "pending phases")
    require(pending["properties"]["schema_version"] == {"const": NEW_SCHEMA_VERSION}, "pending schema version")
    require(pending["properties"]["contract_id"] == {"const": NEW_CONTRACT_ID}, "pending contract id")
    require(pending["properties"]["device_ref"] == {"type": "string", "pattern": HEX64}, "pending full-width device_ref")
    require("canonical_device_key" not in pending["properties"] and "canonical_device_key" not in pending["required"], "pending public canonical forbidden")
    require(pending["properties"]["operation"] == {"const": "wifi.connect.open"}, "pending operation")
    require(len(pending.get("allOf", [])) == 7, "pending invariant/provenance condition count")
    pending_policy = contract["pending_binding_policy"]
    require(pending_policy["policy_id"] == "OPTION_A_NO_PERSISTENT_TARGET_BINDING" and pending_policy["sole_allowed_branch"] is True, "Option A branch not sole")
    for flag in ("persist_target_ssid", "persist_target_dependent_tag", "persist_pending_target_or_binding_secret", "persist_credential", "cross_target_automatic_archive", "cross_target_automatic_verified"):
        require(pending_policy[flag] is False, f"Option A prohibition failed: {flag}")
    exception = pending_policy["installation_identity_key_exception"]
    require(exception["allowed"] is True and exception["only_path"] == "auth/authority-map.key" and exception["exact_bytes"] == 32 and exception["is_pending_target_secret"] is False and exception["may_be_embedded_or_printed"] is False, "installation key is sole non-target persistence exception")
    require(pending_policy["same_live_invocation_only"]["binds"][0] == "device_ref" and "canonical_device_key" not in pending_policy["same_live_invocation_only"]["binds"], "live-only binding uses device_ref")
    require(pending_policy["same_live_invocation_only"]["persisted"] is False and pending_policy["same_live_invocation_only"]["reusable_after_return_or_restart"] is False, "live-only association")
    require(pending_policy["unresolved_after_restart_unknown_or_other_target"]["verified"] is None and pending_policy["unresolved_after_restart_unknown_or_other_target"]["truth"] == "UNKNOWN", "unresolved pending truth")

    sensitive = {"target_binding_hmac", "binding_key_generation", "binding_hmac", "target_fingerprint", "ssid_digest", "target_digest", "option_b"}
    for label, value in (
        ("contract", contract), ("schema", schema),
        ("contract pending", contract["pending_intent_schema"]),
        ("contract disposition", contract["local_disposition_audit_schema"]),
        ("schema pending", schema["$defs"]["pending_intent"]),
        ("schema disposition", schema["$defs"]["local_disposition_audit"]),
    ):
        for path, key in walk_property_names(value):
            require(key.lower() not in sensitive, f"forbidden persistent target/Option B field {path}.{key}")
            if label.endswith("pending") or label.endswith("disposition"):
                require(key.lower() not in BANNED_TARGET_FIELDS, f"forbidden secret field {path}.{key}")
        serialized = json.dumps(value, ensure_ascii=False)
        target_pattern = r"(?i)(target_binding_hmac|binding_key_generation|option[_ -]?b)"
        if label.endswith("pending") or label.endswith("disposition"):
            target_pattern += r"|\bhmac\b"
        require(not re.search(target_pattern, serialized), f"Option B/HMAC branch leaked into {label} JSON")

    local = contract["local_disposition_policy"]
    require(local["requires"][:2] == ["REQUIRED_VALUELESS_CONFIRM_LOCAL_DISPOSITION_SWITCH", "VALID_CANONICAL_LOWERCASE_UUID_V4"], "local confirmation/UUID")
    require(local["requires"][2:5] == ["STORED_R1_PENDING_LOOKUP_BY_UUID_AND_OR_DEVICE_REF_OR_STRICT_LEGACY_UUID_LOOKUP", "ACL_PROTECTED_R1_OR_KEY_INDEPENDENT_LEGACY_LOCATOR_FOR_CANONICAL_LOCK_AND_EPOCH", "CONSISTENT_EPOCH_PIN"], "key-independent stored locator requirements")
    require(local["key_independent_after_arm"] is True and local["requires_install_key_for_dispose"] is False and local["requires_raw_serial_rederive"] is False, "dispose must not require key or raw serial rederive")
    require(local["forbidden_dependencies"] == ["ADB", "DEVICE_TRANSPORT", "TARGET_READ", "CREDENTIAL_READ", "LIVE_AUTHORIZATION_OK", "TIMEOUT_OR_BACKGROUND_DISPOSAL"], "pure-local dependencies")
    for auth_state in ("OFFLINE", "EXPIRED", "REVOKED"):
        require(auth_state in local["allowed_local_auth_states"], f"local dispose missing state {auth_state}")
    for flag in ("no_authorization_revival", "no_authorization_extension", "no_device_write", "no_credential_or_target_read"):
        require(local[flag] is True, f"local dispose must set {flag}")
    require(local["outcome"] == {"reason_code": "LOCAL_DISPOSITION_RECORDED", "status": "PASS", "exit_code": 0, "verified": None, "verified_scope": "LOCAL_INTENT_METADATA", "write_dispatched": False, "observed_transition": False}, "local disposition outcome")
    commit = local["durable_commit"]
    require(commit["active_slot_after_commit"] == "CLEARED" and commit["history_filename"] == "intent-history/<intent-uuid>.local-disposition-recorded.json", "durable disposition commit")
    require("Only the R1_RECORD_DISPOSITION variant contains original_pending" in commit["original_pending"] and "verified is JSON null" in commit["history_audit"] and "legacy_receipt" in commit, "original facts/device_ref/digest/outer null")
    variants = local["disposition_variants"]
    require([x["variant"] for x in variants] == ["R1_RECORD_DISPOSITION", "LEGACY_2_0_KEY_INDEPENDENT_RECEIPT"], "local disposition variants")
    legacy_variant = variants[1]
    require(legacy_variant["output_record_type"] == "legacy_local_disposition_receipt" and legacy_variant["requires_key"] is False and legacy_variant["requires_device_ref"] is False and legacy_variant["fabricates_device_ref"] is False and legacy_variant["requires_migration"] is False and legacy_variant["requires_raw_serial_rederive"] is False, "legacy key-independent dispose variant")
    legacy_close = local["key_absent_unmigrated_legacy"]
    require(legacy_close["allowed"] is True and legacy_close["requires_key"] is False and legacy_close["requires_commitment"] is False and legacy_close["requires_device_ref"] is False and legacy_close["result"]["device_ref"] is None and legacy_close["result"]["reason_code"] == "LOCAL_DISPOSITION_RECORDED", "legacy missing-key closure")
    for token in ("fabricate device_ref", "promote generic/MAP/key-slice display", "perform migration implicitly", "emit canonical"):
        require(token in legacy_close["forbidden"], f"legacy closure prohibition missing {token}")
    require("legacy-local-disposition-recorded.json" in legacy_variant["history_path"] and "original.bin" in legacy_variant["preserves"] and "manifest" in legacy_variant["preserves"], "legacy receipt/raw archive artifacts")
    require("LEGACY_2_0_KEY_INDEPENDENT_RECEIPT never inserts legacy bytes" in commit["original_pending"] and "canonical-free receipt" in commit["legacy_receipt"], "legacy receipt never enters r1 audit")
    require(local["reason_whitelist"] == ["LOCAL_DISPOSITION_RECORDED", "NO_PENDING_INTENT", "DEVICE_LOCKED", "INTERNAL_ERROR"], "local reason whitelist")
    audit = contract["local_disposition_audit_schema"]
    require(audit["additionalProperties"] is False, "audit schema closed")
    require(audit["properties"]["device_ref"] == {"type": "string", "pattern": HEX64} and audit["properties"]["original_pending"] == {"$ref": "#/$defs/pending_intent"}, "audit device_ref/original_pending r1 shape")
    require("original_pending_sha256" in audit["required"] and "original_pending_sha256" in audit["properties"], "r1 audit digest field name")
    require("original_pending_canonical_sha256" not in audit["properties"] and "original_pending_canonical_sha256" not in audit["required"], "old digest/canonical name forbidden in r1 audit")
    require("canonical_device_key" not in audit["properties"] and "canonical_device_key" not in audit["required"], "audit public canonical forbidden")
    afips = audit["properties"]["audit_provenance"]["properties"]
    require(afips["digest_field"] == {"const": "original_pending_sha256"} and afips["digest_algorithm"] == {"const": "SHA-256"} and "original_pending_provenance_copied" in afips, "audit provenance digest fields")
    ld = audit["properties"]["local_disposition"]["properties"]
    require(ld["verified"] == {"type": "null"} and ld["status"] == {"const": "PASS"} and ld["reason_code"] == {"const": "LOCAL_DISPOSITION_RECORDED"}, "audit outer outcome")
    for counter in ("transport_calls", "device_read_calls", "credential_reads", "write_start_calls"):
        require(ld[counter] == {"const": 0}, f"audit counter {counter}")
    require(audit["properties"]["locally_confirmed"] == {"const": True} and audit["properties"]["confirmation_channel"] == {"const": "REQUIRED_VALUELESS_LOCAL_SWITCH"}, "confirmation audit")
    receipt = contract["legacy_local_disposition_receipt_schema"]
    require(receipt["additionalProperties"] is False and receipt["properties"]["record_type"] == {"const": "legacy_local_disposition_receipt"} and receipt["properties"]["device_ref"] == {"type": "null"} and receipt["properties"]["device_ref_status"] == {"const": "UNAVAILABLE_LEGACY_NOT_MIGRATED_NO_FABRICATION"}, "legacy receipt closed canonical-free discriminator")
    require(receipt["properties"]["legacy_facts"]["properties"]["original_device_display_status"] == {"const": "OMITTED_LEGACY_UNTRUSTED_NO_PROMOTION"} and "canonical" not in receipt["properties"] and "original_pending" not in receipt["properties"], "legacy receipt safe fact projection/no promotion")
    rp = receipt["properties"]["receipt_provenance"]["properties"]
    require(rp["source_key_required"] == {"const": False} and rp["migration_performed"] == {"const": False} and rp["device_ref_fabricated"] == {"const": False} and rp["internal_original_preserved"] == {"const": True}, "legacy receipt provenance no key/migration/fabrication")

    truth = contract["truth_model"]
    require(list(truth["values"]) == ["POSITIVE", "TRUSTED_NEGATIVE", "UNKNOWN"] and set(truth["verified"]) == {"true", "false", "null"}, "truth/verified enum")
    pre = contract["write_precondition_rules"]
    require([x["id"] for x in pre["safe_paths"]] == ["SAFE_NOOP_TWO_POSITIVE", "SAFE_ELIGIBLE_TWO_NEGATIVE"], "two safe write-precondition paths")
    require(pre["safe_paths"][0]["write_dispatched"] is False and pre["safe_paths"][0]["observed_transition"] is False and pre["safe_paths"][0]["verified"] is True, "safe no-op facts")
    require(pre["safe_paths"][1]["before_popen"]["write_dispatched"] is False and pre["safe_paths"][1]["after_popen_success"]["write_dispatched"] is True, "safe eligibility before/after facts")
    require("same invocation" in pre["observed_transition_true_only"] and "TRUSTED_NEGATIVE" in pre["observed_transition_true_only"] and "TRUSTED_POSITIVE" in pre["observed_transition_true_only"], "dual evidence rule")
    marker = contract["marker_policy"]
    require(marker["after_popen_success"]["default"] == "NO_TEXT_MARKER_EARLY_ARCHIVE" and marker["enabled_unauthenticated_exceptions"] == [], "no post-Popen unauthenticated marker exception")
    require(marker["after_popen_success"]["facts"]["verified"] is None and marker["after_popen_success"]["facts"]["write_dispatched"] is True, "marker facts")
    dispatch = contract["dispatch_policy"]
    require(dispatch["popen_success"]["monotonic"].startswith("write_dispatched changes false to true"), "irreversible dispatch fact")
    require(dispatch["state_commit_and_lock_release"]["separate"] is True, "commit/release separation")
    overlays = contract["outcome_preservation_overlays"]
    require([x["id"] for x in overlays] == ["REVOKE_COMMITTED_AFTER_POPEN_SUCCESS", "LOCK_RELEASE_OR_CLOSEHANDLE_FAILURE_AFTER_COMMIT", "OPTIONAL_RESULT_DIAGNOSTIC_SERIALIZATION_FAILURE"], "revoke/cleanup/serialization overlays")
    require(all("reason_code" in x["preserves"] and x["primary_row_requirement"] for x in overlays), "overlays must preserve primary outcome")

    b3 = contract["b3_authorization_linearization"]
    require(b3["candidate_mechanism"] == "ONE_INTERNAL_CANONICAL_DEVICE_LOCK_PLUS_PERSISTED_MONOTONIC_REVOCATION_EPOCH", "B3 mechanism")
    require("canonical_device_key" not in b3 and "canonical_device_key_internal" in b3, "B3 canonical anchor is internal-only named")
    require(all(any(token in item for item in b3["covered_transaction"]) for token in ("authorization RMW", "final authorization", "pending write-ahead arm", "Popen-start decision", "local disposition commit")), "B3 coverage")
    require(b3["epoch"]["persisted"] is True and b3["epoch"]["monotonic"] is True and b3["revocation_outcomes"]["revocation_never_resurrects"] is True, "B3 epoch monotonicity")
    require(all(k in b3["lock_failures"] for k in ("acquire_infrastructure", "ownership_or_fence_loss_before_popen", "CloseHandle_or_release_exception")), "B3 fail-closed failures")

    ssid = contract["ssid_validation"]
    open_v = ssid["validators"]["open_ssid_shell_safe"]
    protected_v = ssid["validators"]["protected_ssid_exact_bytes"]
    require(open_v["regex"] == "^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$" and open_v["byte_length"] == {"min": 1, "max": 32, "encoding": "ASCII subset of UTF-8"}, "open shell-safe validator")
    require("1 through 32" in protected_v["length"] and all(x in protected_v["preserve_exactly"] for x in ("letter case", "leading ordinary U+0020 spaces", "trailing ordinary U+0020 spaces", "internal ordinary U+0020 spaces")), "protected bytes length/preservation")
    require(all(x in protected_v["forbidden_transforms"] for x in ("strip or trim content", "Unicode normalization NFC/NFD/NFKC/NFKD", "casefold or lower/upper case")), "protected no normalization/casefold")
    for token in ("invalid UTF-8", "NUL U+0000", "remaining or embedded CR", "remaining or embedded LF", "empty", "more than 32 UTF-8 bytes"):
        require(token in protected_v["reject"], f"protected validator missing rejection {token}")
    for surface in ("ADB argv", "ADB environment", "stdin-to-ADB", "log or trace", "state", "pending", "history", "evidence", "error or diagnostic"):
        require(surface in protected_v["forbidden_surfaces"], f"protected secret surface {surface}")
    require(ssid["input_framing"]["framing_changes_content"] is False and "CRLF removes both" in ssid["input_framing"]["remove_only"], "input framing")
    expected_assignments = [
        ("wifi.connect", "open_ssid_shell_safe"), ("auth.approve-open", "open_ssid_shell_safe"),
        ("wifi.manual", "protected_ssid_exact_bytes"), ("wifi.status", "protected_ssid_exact_bytes"),
        ("wifi.recover", "protected_ssid_exact_bytes"),
    ]
    require([(x["operation"], x["validator"]) for x in ssid["assignments"]] == expected_assignments, "SSID validator assignment drift")

    paths = contract["identifier_and_path_policy"]
    require(paths["identifiers"]["request_id"]["pattern"] == UUID4 and paths["identifiers"]["pending_intent_id"]["pattern"] == UUID4, "UUID patterns")
    require(paths["identifiers"]["device_ref"] == {"formula_ref": "#/device_identity_policy/device_ref/formula", "pattern": HEX64, "public": True}, "public device_ref identifier")
    require(paths["identifiers"]["canonical_device_key_internal"]["public"] is False and "canonical_device_key" not in paths["identifiers"], "canonical identifier internal-only")
    require(paths["path_derivation"]["active_pending"] == "intents/<device_ref>.json", "active pending path keyed by device_ref")
    require(paths["path_derivation"]["internal_intent_locator"] == "intents/.locators/<validated-record-intent-uuid>.json", "ACL internal locator path")
    for token in ("absolute path", "drive-qualified or UNC path", "either slash direction", "dot or dotdot segment", "symlink", "junction or other reparse point"):
        require(token in paths["reject"], f"path rejection missing {token}")
    require(all(k in paths["canonical_root"] for k in ("selection", "acl", "allowed_subdirectories", "all_parent_components")), "canonical root policy")

    env_fields = contract["envelope_fields"]
    require(len(env_fields) == 21 and "pending_intent_id" in env_fields and "contract_id" in env_fields and "device_ref" in env_fields, "v2.1 envelope fields")
    require(contract["global_parse_reason"]["envelope_identity"]["device_ref"] is None and "canonical_device_key" not in contract["global_parse_reason"]["envelope_identity"], "parse rejection ref/public boundary")
    require(contract["observation_contract"]["allowed_keys"] == CANDIDATE_OBSERVATION_TYPES, "observation key types")
    require(contract["data_shapes"]["object"]["properties"] == ["items", "packages", "authorizations", "intents", "dispositions"], "data root")
    require(contract["operation_data"]["intent.dispose"]["dispositions"]["present_on_reason_codes"] == ["LOCAL_DISPOSITION_RECORDED"], "disposition response shape")

    v1_hash_mode = validate_v1_mapping(contract, v1)
    require(len(reasons) == 46 and len(rows) == 230 and len(contract["v1_preservation_and_mapping"]["operation_reason_audit"]) == 142, "preserved 46/230/142 counts")
    validate_device_identity_policy(contract, schema)
    validate_legacy_migration_policy(contract)
    validate_rework_policy(contract, schema)
    validate_schema(contract, schema, v1, rows)
    require(projection_sha == SEMANTIC_PROJECTION_SHA256, "r1 semantic projection drift")
    if check_doc:
        expected_doc = render(contract)
        actual_doc = (ROOT / "docs/phase1/contract-v2.md").read_text(encoding="utf-8")
        require(actual_doc == expected_doc, "Markdown drift from authoritative JSON")
        actual_review = (ROOT / "docs/phase1/contract-v2-candidate-review.md").read_text(encoding="utf-8")
        require(actual_review == render_review(contract), "candidate review drift from authoritative JSON")
    return {
        "rows": len(rows), "reasons": len(reasons), "operations": len(public_ops),
        "v1_pairs": len(contract["v1_preservation_and_mapping"]["operation_reason_audit"]),
        "status": contract["status"], "independent_qa": contract["not_covered"]["independent_qa_signoff"]["status"],
        "semantic_projection_sha256": SEMANTIC_PROJECTION_SHA256,
        "v1_hash_mode": v1_hash_mode,
    }


CANDIDATE_OBSERVATION_TYPES = {
    "wifi_enabled": ["boolean", "null"], "airplane_mode_on": ["boolean", "null"],
    "proxy_active": ["boolean", "null"], "vpn_active": ["boolean", "null"],
    "portal_suspected": ["boolean", "null"], "associated_target": ["boolean", "null"],
    "has_usable_ip": ["boolean", "null"], "other_network_associated": ["boolean", "null"],
    "stable_samples": ["nonnegative_integer", "null"], "gms_present": ["boolean", "null"],
    "gsf_present": ["boolean", "null"], "vending_present": ["boolean", "null"],
    "google_type_count": ["nonnegative_integer", "null"], "pending_intent_count": ["nonnegative_integer", "null"],
    "saved_network_count_unknown": ["boolean", "null"], "state_commit_failed": ["boolean"],
    "lock_release_failed": ["boolean"], "lock_ownership_lost": ["boolean"],
    "transport_calls": ["nonnegative_integer"], "device_read_calls": ["nonnegative_integer"],
    "write_start_calls": ["nonnegative_integer"], "authorization_check_performed": ["boolean"],
    "local_disposition_confirmed": ["boolean"],
}


def validate_v1_mapping(contract: dict[str, Any], v1: dict[str, Any]) -> str:
    mapping = contract["v1_preservation_and_mapping"]
    require(v1["schema_version"] == "1.0" and v1["contract_id"] == "adbflow-phase1-v1-closed", "v1 identity")
    require(mapping["v1_sha256"] == V1_SHA256 and mapping["v1_hash_basis"] == "CANONICAL_ARCHIVE_LF_BYTES_FROM_IMMUTABLE_GIT_BLOB" and mapping["v1_canonical_byte_length"] == 46858, "frozen canonical LF v1 SHA/basis mismatch")
    require(mapping["worktree_crlf_auxiliary_sha256"] == V1_WORKTREE_CRLF_AUXILIARY_SHA256 and mapping["v1_worktree_auxiliary_basis"] == "WINDOWS_WORKTREE_CRLF_CHECKOUT_OBSERVATION_NOT_GATE_EVIDENCE", "worktree CRLF auxiliary hash metadata")
    historical = contract["governance_boundaries"]["historical_v1"]
    require(historical["sha256"] == V1_SHA256 and historical["hash_basis"] == "CANONICAL_ARCHIVE_LF_BYTES_FROM_IMMUTABLE_GIT_BLOB" and historical["canonical_byte_length"] == 46858 and historical["worktree_crlf_auxiliary_sha256"] == V1_WORKTREE_CRLF_AUXILIARY_SHA256, "governance canonical v1 hash metadata")
    raw = (ROOT / "src/adbflow/contract_v1.json").read_bytes()
    raw_hash = hashlib.sha256(raw).hexdigest()
    if raw_hash == V1_SHA256:
        hash_mode = "CANONICAL_ARCHIVE_RAW_LF_GATE"
    elif raw_hash == V1_WORKTREE_CRLF_AUXILIARY_SHA256:
        normalized = raw.replace(b"\r\n", b"\n")
        require(hashlib.sha256(normalized).hexdigest() == V1_SHA256 and len(normalized) == 46858, "worktree CRLF auxiliary content does not normalize to canonical v1")
        hash_mode = "WINDOWS_WORKTREE_CRLF_AUXILIARY_NOT_GATE_EVIDENCE"
    else:
        raise ContractError("contract_v1.json raw bytes are neither canonical LF nor the recorded Windows CRLF auxiliary checkout")
    require(mapping["v1_bytes_preserved"] is True and mapping["v1_pass_inherited"] is False and mapping["historical_evidence_reclassified_as_v2_pass"] is False, "v1 preservation flags")
    old_map = mapping["reason_mapping"]
    require(set(old_map) == set(v1["reasons"]) and len(old_map) == 46, "v1 reason mapping must include every old reason")
    for old, spec in old_map.items():
        require(spec["v1_status"] == v1["reasons"][old]["state"], f"v1 mapping status {old}")
        require(spec["v2_reason_code"] in contract["reason_definitions"], f"v1 mapping target {old}")
        new = contract["reason_definitions"][spec["v2_reason_code"]]
        require(spec["v2_status"] == new["state"] and spec["v2_verified"] == new["allowed_verified"][0], f"v1 mapping v2 facts {old}")
    require(old_map["VERIFY_UNAVAILABLE"]["v2_reason_code"] == "OBSERVATION_UNAVAILABLE" and old_map["VERIFY_UNAVAILABLE"]["v2_verified"] is None, "VERIFY mapping")
    require(old_map["INTENT_DISPOSED"]["v2_reason_code"] == "LOCAL_DISPOSITION_RECORDED" and old_map["INTENT_DISPOSED"]["v2_verified"] is None, "dispose mapping")
    require(old_map["INTENT_VERIFIED_SATISFIED"]["mapping_kind"] == "NARROWED_REACH", "recovery mapping narrowed")

    audit = mapping["operation_reason_audit"]
    expected_pairs = {(op, reason) for op, allowed in v1["operations_reasons"].items() for reason in allowed}
    actual_pairs = {(x["v1_operation"], x["v1_reason_code"]) for x in audit}
    require(len(audit) == len(expected_pairs) == 142 and actual_pairs == expected_pairs, "v1 operation/reason audit coverage")
    derived = {op: set() for op in contract["operations"]}
    for row in contract["exit_catalog"]:
        if row["operation"] in derived:
            derived[row["operation"]].add(row["reason_code"])
    not_carried: list[tuple[str, str]] = []
    for item in audit:
        old_op, old_reason = item["v1_operation"], item["v1_reason_code"]
        disposition = item["disposition"]
        require(disposition in {"CARRIED_OR_NARROWED_TO_V2_ROWS", "REPLACED_BY_V2_ROW", "NOT_CARRIED_NO_REACHABLE_V2_PATH"}, f"audit disposition {old_op}/{old_reason}")
        if disposition.startswith("NOT"):
            require(item["v2_reason_codes"] == [], f"not-carried v2 reasons {old_op}/{old_reason}")
            not_carried.append((old_op, old_reason))
        else:
            require(len(item["v2_reason_codes"]) == 1 and item["v2_reason_codes"][0] in derived[old_op], f"carried reason not in v2 rows {old_op}/{old_reason}")
    require(not_carried == [("check", "PENDING_INTENT"), ("google.guide", "PENDING_INTENT"), ("intent.dispose", "DEVICE_UNAUTHORIZED")], f"not-carried audit drift: {not_carried}")
    return hash_mode


def validate_schema(contract: dict[str, Any], schema: dict[str, Any], v1: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    require(schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema", "schema draft")
    require(CANDIDATE_STATUS in schema.get("description", "") and "unsigned" in schema.get("description", "").lower() and "Architect signoff, independent QA" in schema.get("description", ""), "schema unsigned candidate/QA description")
    require("Unsigned candidate structural companion" in schema.get("x-authority", "") and "does not authorize implementation" in schema.get("x-authority", ""), "schema candidate authority metadata")
    require("x-frozen-authority" not in schema, "schema must not carry historical frozen-authority block")
    candidate_meta = schema.get("x-candidate-authority", {})
    require(candidate_meta.get("contract_status") == CANDIDATE_STATUS and candidate_meta.get("architect_signoff") == "PENDING_NOT_SIGNED" and candidate_meta.get("independent_qa_signoff") == "PENDING_NOT_SIGNED", "schema signoff metadata")
    require(candidate_meta.get("product_pass") == "NOT_CLAIMED_NOT_AUTHORIZED" and candidate_meta.get("release_status") == "NOT_RELEASED_NOT_AUTHORIZED" and candidate_meta.get("implementation_status") == "NOT_AUTHORIZED_BY_THIS_CANDIDATE", "schema no release/implementation claim")
    require(candidate_meta.get("supersedes_historical_commit") == OLD_COMMIT and candidate_meta.get("canonical_v1_lf_sha256") == V1_SHA256, "schema historical commit/v1 hash")
    require(candidate_meta.get("public_schema_forbidden_canonical_device_key") is True and candidate_meta.get("public_device_ref_full_width_keyed_hmac_sha256") is True and candidate_meta.get("legacy_2_0_records_are_versioned_and_never_silently_rewritten") is True, "schema Option1 metadata")
    require(candidate_meta.get("candidate_iteration") == "r1-review-rework-1" and candidate_meta.get("supersedes_candidate_commit") == REWORKED_CANDIDATE_COMMIT and candidate_meta.get("no_active_release_confirmation") is True and candidate_meta.get("acl_internal_key_commitment_required") is True and candidate_meta.get("legacy_key_independent_disposition_receipt") is True and candidate_meta.get("raw_quarantine_member_separate_from_manifest") is True and candidate_meta.get("explicit_authorized_migration_only") is True and candidate_meta.get("locator_exact_bytes_digest_required") is True and candidate_meta.get("authorization_trusted_display_closed") is True, "schema rework metadata")
    require(schema.get("additionalProperties") is False, "envelope schema closed")
    require(set(schema["properties"]) == set(contract["envelope_fields"]), "schema/envelope property drift")
    require(set(schema["required"]) == set(contract["envelope_fields"]) and len(schema["required"]) == len(set(schema["required"])), "schema required field drift")
    props = schema["properties"]
    require(props["contract_id"] == {"const": contract["contract_id"]} and props["schema_version"] == {"const": contract["schema_version"]}, "schema contract constants")
    require(props["device_ref"] == {"anyOf": [{"type": "null"}, {"type": "string", "pattern": HEX64}]}, "schema envelope device_ref")
    require(props["device"] == {"anyOf": [{"type": "null"}, {"$ref": "#/$defs/device_object"}]}, "schema envelope device object")
    require(props["reason_code"] == {"enum": list(contract["reason_definitions"])}, "schema reason enum drift")
    require(set(props["operation"]["enum"]) == {*contract["operations"], "invalid_request"}, "schema operation enum drift")
    require(props["verified_scope"]["enum"] == contract["catalog_axes"]["verified_scope"], "schema scope enum drift")
    require(props["request_id"]["pattern"] == UUID4 and props["pending_intent_id"]["anyOf"][1]["pattern"] == UUID4, "schema UUID pattern")
    require(schema["$defs"]["pending_intent"]["properties"] == contract["pending_intent_schema"]["properties"], "schema pending property drift")
    require(schema["$defs"]["pending_intent"]["required"] == contract["pending_intent_schema"]["required"], "schema pending required drift")
    require(schema["$defs"]["local_disposition_audit"] == contract["local_disposition_audit_schema"], "schema audit drift")
    require(schema["$defs"]["pending_intent"]["allOf"] == contract["pending_intent_schema"]["allOf"], "schema pending invariants drift")
    require(schema["$defs"]["record_provenance"] == contract["record_provenance_schema"] and schema["$defs"]["audit_provenance"] == contract["audit_provenance_schema"], "provenance schema drift")
    require(schema["$defs"]["legacy_2_0_pending_intent"] == contract["legacy_2_0_pending_intent_schema"], "legacy pending schema drift")
    require(schema["$defs"]["legacy_2_0_local_disposition_audit"] == contract["legacy_2_0_local_disposition_audit_schema"], "legacy audit schema drift")
    require(schema["$defs"]["legacy_2_0_quarantine_envelope"] == contract["legacy_2_0_quarantine_schema"], "legacy quarantine schema drift")
    require(schema["$defs"]["protected_internal_intent_locator"] == contract["protected_internal_intent_locator_schema"], "internal locator schema drift")
    require(schema["$defs"]["installation_key_commitment"] == contract["installation_key_commitment_schema"], "key commitment schema drift")
    require(schema["$defs"]["installation_key_provisioning_journal"] == contract["installation_key_provisioning_journal_schema"], "key provisioning journal schema drift")
    require(schema["$defs"]["protected_internal_legacy_intent_locator"] == contract["protected_internal_legacy_intent_locator_schema"], "legacy locator schema drift")
    require(schema["$defs"]["internal_intent_locator_tombstone"] == contract["internal_intent_locator_tombstone_schema"], "locator tombstone schema drift")
    require(schema["$defs"]["local_operator_authorization_evidence"] == contract["local_operator_authorization_evidence_schema"], "operator authorization schema drift")
    require(schema["$defs"]["legacy_migration_journal"] == contract["legacy_migration_journal_schema"], "migration journal schema drift")
    require(schema["$defs"]["legacy_local_disposition_receipt"] == contract["legacy_local_disposition_receipt_schema"], "legacy disposition receipt schema drift")
    require(schema["$defs"]["local_disposition_response"]["anyOf"] == [{"$ref": "#/$defs/local_disposition_audit"}, {"$ref": "#/$defs/legacy_local_disposition_receipt"}], "local disposition response schema union")
    require(schema["$defs"]["data_root"]["properties"]["dispositions"]["items"] == {"$ref": "#/$defs/local_disposition_response"}, "data_root disposition response union")
    require(schema["$defs"]["device_object"]["properties"]["device_ref"] == {"type": "string", "pattern": HEX64}, "schema device_object device_ref")
    require(schema["$defs"]["authorization"]["properties"]["device_ref"] == {"type": "string", "pattern": HEX64}, "schema authorization device_ref")
    require(schema["$defs"]["inventory_item"]["properties"]["device_ref"] == {"anyOf": [{"type": "null"}, {"type": "string", "pattern": HEX64}]}, "schema inventory nullable discovery-only device_ref")
    public_defs = ["device_object", "keyed_device_object", "pending_intent", "local_disposition_audit", "legacy_local_disposition_receipt", "inventory_item", "authorization", "data_root"]
    for def_name in public_defs:
        for path, key in walk_property_names(schema["$defs"][def_name], f"$defs.{def_name}"):
            require(key != "canonical_device_key" and key != "original_pending_canonical_sha256", f"public schema canonical/old digest forbidden at {path}.{key}")
    obs = schema["$defs"]["observation_record"]
    require(obs["allOf"][0]["if"]["properties"]["truth"] == {"const": "UNKNOWN"} and obs["allOf"][0]["then"]["properties"]["verified"] == {"const": None}, "UNKNOWN schema must force null")
    require(not any(name in obs["properties"] for name in BANNED_TARGET_FIELDS), "observation leaks target field")

    reason_constraints: dict[str, tuple[str, object]] = {}
    op_constraints: dict[str, set[str]] = {}
    for condition in schema["allOf"]:
        if "then" not in condition:
            continue
        if_data = condition["if"].get("properties", {})
        then_props = condition["then"].get("properties", {})
        if "reason_code" in if_data and isinstance(if_data["reason_code"], dict) and "const" in if_data["reason_code"] and "state" in then_props and "verified" in then_props:
            reason_constraints[if_data["reason_code"]["const"]] = (then_props["state"]["const"], then_props["verified"]["const"])
        if "operation" in if_data and isinstance(if_data["operation"], dict) and "const" in if_data["operation"] and "reason_code" in then_props:
            op_constraints[if_data["operation"]["const"]] = set(then_props["reason_code"]["enum"])
    require(set(reason_constraints) == set(contract["reason_definitions"]), "schema reason/state/verified constraints incomplete")
    for reason, spec in contract["reason_definitions"].items():
        require(reason_constraints[reason] == (spec["state"], spec["allowed_verified"][0]), f"schema reason/state/verified contradiction: {reason}")
    derived = {op: set() for op in contract["operations"]}
    for row in rows:
        if row["operation"] in derived:
            derived[row["operation"]].add(row["reason_code"])
    require(op_constraints == derived, "schema operation/reason whitelist drift")
    require(any("observed_transition" in x.get("if", {}).get("properties", {}) and x["then"]["properties"].get("write_dispatched") == {"const": True} for x in schema["allOf"]), "schema observed transition requires dispatch")


def self_test(contract: dict[str, Any], schema: dict[str, Any], v1: dict[str, Any]) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []

    def record(name: str, expected: str, observed: str) -> None:
        results.append({"name": name, "expected": expected, "observed": observed, "passed": expected in observed})

    def syntax_injection(name: str, fixture: str, expected: str) -> None:
        try:
            strict_json(fixture, name)
        except ContractError as exc:
            record(name, expected, str(exc))
        else:
            record(name, expected, "NO_EXCEPTION")

    syntax_injection("duplicate JSON key rejected by syntax parser", '{"reason":1,"reason":2}', "duplicate JSON object key: reason")
    syntax_injection("duplicate reason key rejected", '{"reason_definitions":{"INVENTORY_OBSERVED":{},"INVENTORY_OBSERVED":{}}}', "duplicate JSON object key: INVENTORY_OBSERVED")

    def run(name: str, expected: str, mutate: Callable[[dict[str, Any], dict[str, Any]], None]) -> None:
        c, s = copy.deepcopy(contract), copy.deepcopy(schema)
        mutate(c, s)
        try:
            validate_catalog(c, s, v1, check_doc=False)
        except ContractError as exc:
            record(name, expected, str(exc))
        else:
            record(name, expected, "NO_EXCEPTION")

    run("illegal row status enum rejected", "illegal status in global.closed_cli_rejection", lambda c, s: c["exit_catalog"][0].__setitem__("status", "SUCCESS"))
    run("illegal verified/status contradiction rejected", "verified/status/reason contradiction in inventory.unavailable", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "OBSERVATION_UNAVAILABLE").__setitem__("verified", False))
    run("undeclared operation rejected", "undeclared operation in row: phantom.operation", lambda c, s: c["exit_catalog"][0].__setitem__("operation", "phantom.operation"))
    run("undeclared phase enum rejected", "illegal phase enum in global.closed_cli_rejection: phantom_phase", lambda c, s: c["exit_catalog"][0].__setitem__("phase", "phantom_phase"))
    run("Option B persistent field rejected", "pending field set drift", lambda c, s: c["pending_intent_schema"]["properties"].__setitem__("target_binding_hmac", {"type": "string"}))
    run("schema target digest field rejected", "forbidden persistent target/Option B field $root.$defs.pending_intent.properties.ssid_digest", lambda c, s: s["$defs"]["pending_intent"]["properties"].__setitem__("ssid_digest", {"type": "string"}))
    run("UNKNOWN observation schema contradiction rejected", "UNKNOWN schema must force null", lambda c, s: s["$defs"]["observation_record"]["allOf"][0]["then"]["properties"].__setitem__("verified", {"type": "boolean"}))
    run("protected SSID rule weakening rejected", "protected bytes length/preservation", lambda c, s: c["ssid_validation"]["validators"]["protected_ssid_exact_bytes"]["preserve_exactly"].remove("leading ordinary U+0020 spaces"))
    run("Open/Protected validator conflation rejected", "SSID validator assignment drift", lambda c, s: c["ssid_validation"]["assignments"][2].__setitem__("validator", "open_ssid_shell_safe"))
    run("missing trust-pin whitelist row rejected", "reachability drift for PRODUCTION_ADB_UNTRUSTED", lambda c, s: next(r for r in c["exit_catalog"] if r["id"] == "inventory.trust_failure").__setitem__("reason_code", "TRANSPORT_DISCONNECTED"))
    run("USER_CANCELLED verified=true rejected", "verified/status/reason contradiction in inventory.cancelled", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "USER_CANCELLED").__setitem__("verified", True))
    run("API37 write=true rejected", "uncontracted write in check.unsupported", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "UNSUPPORTED_OS").__setitem__("write_dispatched", True))
    run("dispose live-auth reason rejected", "pure-local dependencies", lambda c, s: c["local_disposition_policy"]["forbidden_dependencies"].append("LIVE_AUTHORIZATION_OK"))
    run("LOCAL_DISPOSITION verified=true rejected", "local disposition outcome", lambda c, s: c["local_disposition_policy"]["outcome"].__setitem__("verified", True))
    run("OUTCOME_UNKNOWN with dispatch=false rejected", "OUTCOME_UNKNOWN invariants in wifi.connect.fact_commit_failed", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "OUTCOME_UNKNOWN").__setitem__("write_dispatched", False))
    run("transition without matching proof/dispatch rejected", "dual-evidence transition contradiction in wifi.connect.post_rejected", lambda c, s: next(r for r in c["exit_catalog"] if r["reason_code"] == "CONNECT_REJECTED").__setitem__("observed_transition", True))
    run("v1 old exit silently deleted rejected", "v1 operation/reason audit coverage", lambda c, s: c["v1_preservation_and_mapping"]["operation_reason_audit"].pop())
    run("schema reason mapping drift rejected", "schema reason enum drift", lambda c, s: s["properties"]["reason_code"]["enum"].remove("OBSERVATION_UNAVAILABLE"))
    run("pending schema opened to extra fields rejected", "pending schema must be closed", lambda c, s: c["pending_intent_schema"].__setitem__("additionalProperties", True))
    run("B3 disposal scope omitted rejected", "B3 coverage", lambda c, s: c["b3_authorization_linearization"]["covered_transaction"].pop())
    run("cross-target Option A flag changed rejected", "Option A prohibition failed: cross_target_automatic_archive", lambda c, s: c["pending_binding_policy"].__setitem__("cross_target_automatic_archive", True))

    # Option1 lifecycle/formula/public/legacy structural damage injections.
    run("candidate self-sign status rejected", "unsigned candidate status", lambda c, s: c.__setitem__("status", "APPROVED_FROZEN_AUTHORITATIVE"))
    run("candidate final authority true rejected", "r1 final/runtime authority must be false", lambda c, s: c["authority"].__setitem__("final_authority", True))
    run("candidate implementation authorization rejected", "no r1 production implementation start authority", lambda c, s: c["governance_boundaries"].__setitem__("implementation_authorized_by_this_file", True))
    run("pending canonical_device_key injected rejected", "pending field set drift", lambda c, s: c["pending_intent_schema"]["properties"].__setitem__("canonical_device_key", {"type": "string", "pattern": HEX64}))
    run("pending missing device_ref rejected", "pending field set drift", lambda c, s: c["pending_intent_schema"]["properties"].pop("device_ref"))
    run("pending short device_ref accepted rejected", "pending full-width device_ref", lambda c, s: c["pending_intent_schema"]["properties"].__setitem__("device_ref", {"type": "string", "pattern": "^[0-9a-f]{10}$"}))
    run("pending old schema version rejected", "pending schema version", lambda c, s: c["pending_intent_schema"]["properties"].__setitem__("schema_version", {"const": "2.0"}))
    run("r1 audit old canonical digest name rejected", "old digest/canonical name forbidden in r1 audit", lambda c, s: c["local_disposition_audit_schema"]["properties"].__setitem__("original_pending_canonical_sha256", {"type": "string", "pattern": HEX64}))
    run("r1 audit canonical_device_key injected rejected", "audit public canonical forbidden", lambda c, s: c["local_disposition_audit_schema"]["properties"].__setitem__("canonical_device_key", {"type": "string", "pattern": HEX64}))
    run("r1 audit new digest missing rejected", "r1 audit digest field name", lambda c, s: c["local_disposition_audit_schema"]["properties"].pop("original_pending_sha256"))
    run("device_ref unsalted digest formula rejected", "device_ref formula/full width", lambda c, s: c["device_identity_policy"]["device_ref"].__setitem__("formula", "lowercase_hex(SHA-256(canonical_device_key))"))
    run("device_ref alias domain substituted rejected", "device_ref domain/encoding", lambda c, s: c["device_identity_policy"]["device_ref"].__setitem__("hmac_domain", "adbflow.install.identity.v2\\x00"))
    run("second installation key path rejected", "single planned r1 installation key exact path/size", lambda c, s: c["device_identity_policy"]["installation_identity_key"].__setitem__("persistent_path", "auth/device-ref.key"))
    run("open-approval key reused as device identity rejected", "existing approval key excluded from device identity", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["existing_open_approval_key_boundary"].__setitem__("used_for_device_ref", True))
    run("short installation key length rejected", "single planned r1 installation key exact path/size", lambda c, s: c["device_identity_policy"]["installation_identity_key"].__setitem__("length_bytes", 16))
    run("zero or alias fallback reintroduced rejected", "no fallback/recreation", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["validation"]["no_fallback"].remove("zero-length key"))
    run("installation key overwrite allowed rejected", "virgin atomic provisioning only", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["provisioning"].__setitem__("overwrite_existing", True))
    run("established install key rebuild allowed rejected", "virgin atomic provisioning only", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["provisioning"].__setitem__("rebuild_missing_or_corrupt", True))
    run("established install treated as virgin rejected", "established install never virgin", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["provisioning"].__setitem__("established_install_rule", "Missing key may be created again."))
    run("r1 key rotation enabled rejected", "r1 rotation refusal/future revision", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["rotation"].__setitem__("supported_in_r1", True))
    run("backup wrong key accepted rejected", "backup restore same key/commitment consistency", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["backup_restore"].__setitem__("must_restore_same_exact_key", False))
    run("key-independent dispose serial required rejected", "serial lookup optional and never required", lambda c, s: c["operations"]["intent.dispose"]["options"]["serial"].__setitem__("required", True))
    run("ambiguous persist_new_secret false reintroduced rejected", "ambiguous historical persist_new_secret flag removed", lambda c, s: c["pending_binding_policy"].__setitem__("persist_new_secret", False))
    run("generic MAP display allowed for new write rejected", "new write forbidden display missing [REDACTED_MAP_...]", lambda c, s: c["device_identity_policy"]["device_ref"]["approved_keyed_display_metadata"]["forbidden_new_write_display"].remove("[REDACTED_MAP_...]"))
    run("schema envelope device_ref shortened rejected", "schema envelope device_ref", lambda c, s: s["properties"]["device_ref"]["anyOf"][1].__setitem__("pattern", "^[0-9a-f]{10}$"))
    run("schema public authorization canonical injected rejected", "public schema canonical/old digest forbidden at $defs.authorization.properties.canonical_device_key", lambda c, s: s["$defs"]["authorization"]["properties"].__setitem__("canonical_device_key", {"type": "string"}))
    run("intent.list canonical allowed rejected", "intent.list r1 pending/no canonical", lambda c, s: c["operation_data"]["intent.list"]["intents"].__setitem__("forbidden_item_fields", []))
    run("legacy 2.0 canonical shape shortened rejected", "legacy pending closed 2.0/canonical-only-internal", lambda c, s: c["legacy_2_0_pending_intent_schema"]["properties"]["canonical_device_key"].__setitem__("pattern", "^[0-9a-f]{10}$"))
    run("legacy silent rewrite allowed rejected", "legacy prohibition missing rewrite immutable", lambda c, s: c["legacy_2_0_migration_policy"]["never"].remove("rewrite immutable old history/archive/local audit bytes in place"))
    run("legacy quarantine public export enabled rejected", "quarantine split raw/manifest/internal ACL boundary", lambda c, s: c["legacy_2_0_migration_policy"]["quarantine"].__setitem__("public_export", True))
    run("legacy audit digest silently renamed rejected", "original_pending_sha256 exact snapshot digest definition", lambda c, s: c["legacy_2_0_migration_policy"]["disposition_digest"].__setitem__("field", "sha256"))
    run("legacy migration fact copy omitted rejected", "active migration action missing copy every original fact", lambda c, s: c["legacy_2_0_migration_policy"]["migration_state_transition_table"][0]["atomic_actions"].remove("copy every original fact unchanged (intent id, phase, write_dispatched, observed_transition, verified, verified_scope, timestamps, original_device) except the versioned canonical-to-ref projection"))
    run("legacy quarantine schema made public rejected", "legacy quarantine schema/internal access", lambda c, s: c["legacy_2_0_quarantine_schema"].__setitem__("title", "Public legacy quarantine"))
    run("internal locator made public rejected", "internal intent locator exact bytes/ACL/nonpublic", lambda c, s: c["protected_internal_intent_locator_schema"]["properties"].__setitem__("never_public", {"const": False}))
    run("schema historical frozen authority block reintroduced rejected", "schema must not carry historical frozen-authority block", lambda c, s: s.__setitem__("x-frozen-authority", {}))

    # Rework 13-item targeted injections: stale release, QA raw-digest side channel,
    # key/commitment provenance, explicit authorization and closed public display.
    run("active stale architect release confirmation reintroduced rejected", "no active legacy architect release confirmation in r1 governance", lambda c, s: c["governance_boundaries"].__setitem__("architect_release_confirmation", "APPROVED_2026-12-28"))
    run("historical release trace applied to r1 rejected", "historical 90c release trace exact scope", lambda c, s: c["governance_boundaries"]["historical_90c"]["historical_release_confirmation_trace"].__setitem__("applies_to_r1", True))
    run("public migrated provenance raw digest reintroduced rejected", "public provenance contains opaque fact/version markers only", lambda c, s: [c["record_provenance_schema"]["properties"].__setitem__("original_record_sha256", {"type": "string", "pattern": HEX64}), c["pending_intent_schema"]["properties"]["provenance"]["properties"].__setitem__("original_record_sha256", {"type": "string", "pattern": HEX64}), c["protected_internal_intent_locator_schema"]["properties"]["provenance"]["properties"].__setitem__("original_record_sha256", {"type": "string", "pattern": HEX64})])
    run("pending provenance differs from safe public schema rejected", "pending provenance public-safe schema sync", lambda c, s: c["pending_intent_schema"]["properties"]["provenance"]["properties"].__setitem__("original_record_sha256", {"type": "string", "pattern": HEX64}))
    run("legacy public receipt raw digest reintroduced rejected", "legacy public receipt hides raw digest/length/internal paths", lambda c, s: c["legacy_local_disposition_receipt_schema"]["properties"]["legacy_origin"]["properties"].__setitem__("raw_member_sha256", {"type": "string", "pattern": HEX64}))
    run("migrated provenance raw internal path reintroduced rejected", "public provenance contains opaque fact/version markers only", lambda c, s: [c["record_provenance_schema"]["properties"].__setitem__("quarantine_manifest_ref", {"type": "string"}), c["pending_intent_schema"]["properties"]["provenance"]["properties"].__setitem__("quarantine_manifest_ref", {"type": "string"}), c["protected_internal_intent_locator_schema"]["properties"]["provenance"]["properties"].__setitem__("quarantine_manifest_ref", {"type": "string"})])
    run("frozen runtime falsely claims authority-map key exists rejected", "authority-map.key runtime status/provenance precondition", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["key_identity_status"].__setitem__("frozen_7939_runtime_contains_authority_map_key", True))
    run("pre-r1 key blind self-bless upgrade rejected", "pre-r1 key upgrade never self-blesses", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["commitment_lifecycle"]["pre_r1_upgrade"].__setitem__("hash_current_existing_key_to_self_authorize", True))
    run("key commitment wrong HMAC domain rejected", "key commitment exact narrow domain/path", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["key_commitment"].__setitem__("hmac_domain", "adbflow.install.device_ref.v1\\x00"))
    run("key commitment not constant-time rejected", "key commitment constant-time/same-user boundary", lambda c, s: c["device_identity_policy"]["installation_identity_key"]["key_commitment"].__setitem__("comparison", "prefix-equals"))
    run("frozen unsalted display falsely marked planned keyed rejected", "device_ref domain/encoding/planned display status", lambda c, s: c["device_identity_policy"]["device_ref"]["domain_separation"].__setitem__("r1_display_implementation_status", "EXISTING_FROZEN_KEYED_RUNTIME"))
    run("locator digest allowed immutable tuple only rejected", "internal intent locator exact bytes/ACL/nonpublic", lambda c, s: c["protected_internal_intent_locator_schema"]["properties"].__setitem__("pending_digest_input", {"const": "IMMUTABLE_IDENTITY_TUPLE"}))
    run("locator transport capability leaked rejected", "r1 locator frozen fields/capabilities", lambda c, s: c["protected_internal_intent_locator_schema"]["properties"]["allowed_uses"].__setitem__("const", ["KEYED_REF_LOCAL_LOOKUP", "PURE_LOCAL_DISPOSITION", "TRANSPORT"]))
    run("tombstone canonical leaked rejected", "canonical-free internal tombstone", lambda c, s: c["internal_intent_locator_tombstone_schema"]["properties"].__setitem__("canonical_device_key_internal", {"type": "string"}))
    run("quarantine embedded original payload reintroduced rejected", "quarantine manifest no embedded payload", lambda c, s: c["legacy_2_0_quarantine_schema"]["properties"].__setitem__("original_payload", {"type": "object"}))
    run("stale LEGACY_UNVERIFIED token in migration table rejected", "exact provenance tokens only", lambda c, s: c["legacy_2_0_migration_policy"]["migration_state_transition_table"][0]["atomic_actions"].append("LEGACY_UNVERIFIED"))
    run("r1 authorization alias weak schema reopened rejected", "authorization schema trusted keyed display patterns", lambda c, s: s["$defs"]["authorization"]["properties"]["alias"].__setitem__("pattern", "^.*$"))
    run("r1 authorization masked weak schema reopened rejected", "authorization schema trusted keyed display patterns", lambda c, s: s["$defs"]["authorization"]["properties"]["masked_serial"].__setitem__("pattern", "^.*$"))
    run("r1 authorization contract alias weak reopened rejected", "authorization contract trusted keyed display patterns", lambda c, s: c["data_shapes"]["authorization"]["properties"]["alias"].__setitem__("pattern", "^.*$"))
    run("migration journal auto resume enabled rejected", "migration journal prevents auto/incomplete operations", lambda c, s: c["legacy_2_0_migration_policy"]["authorization_and_trigger"]["journal"].__setitem__("auto_resume", True))
    run("protected migration entry exposed as public operation rejected", "explicit non-public migration entry", lambda c, s: c["legacy_2_0_migration_policy"]["authorization_and_trigger"]["protected_entry"].__setitem__("public_adb_operation", True))
    run("automatic migration trigger list weakened rejected", "no automatic migration entry/required inputs", lambda c, s: c["legacy_2_0_migration_policy"]["authorization_and_trigger"]["protected_entry"]["not_available_through"].remove("startup"))
    run("schema pending safe provenance raw digest reintroduced rejected", "pending provenance public-safe schema sync", lambda c, s: s["$defs"]["pending_intent"]["properties"]["provenance"]["properties"].__setitem__("original_record_sha256", {"type": "string"}))
    run("schema legacy receipt raw digest reintroduced rejected", "public raw-record digest/length/internal path forbidden", lambda c, s: s["$defs"]["legacy_local_disposition_receipt"]["properties"]["legacy_origin"]["properties"].__setitem__("raw_member_sha256", {"type": "string"}))
    run("noncanonical Unicode raw fixture tampered rejected", "raw legacy fixture exact bytes", lambda c, s: c["byte_stream_digest_policy"]["fixture"].__setitem__("raw_text_utf8", '{"record_type":"pending_write_intent","schema_version":"2.0"}'))

    # Executed runtime/oracle model. These are independent byte/HMAC checks and
    # do not import production runtime code.
    vector = contract["device_identity_policy"]["runtime_and_oracle_requirements"]["conformance_vector"]
    key1 = bytes.fromhex(vector["k_install_hex"])
    key2 = bytes.fromhex(vector["second_install_k_hex"])
    canonical = oracle_canonical_device_key(vector["raw_serial"])
    ref1 = oracle_device_ref(key1, canonical)
    alias = "device-f638413d1d"
    masked = "[REDACTED_HMAC_6e60d45661b15376]"
    native = {
        "record_type": "pending_write_intent", "schema_version": NEW_SCHEMA_VERSION,
        "contract_id": NEW_CONTRACT_ID, "device_ref": ref1, "operation": "wifi.connect.open",
        "intent_id": "11111111-1111-4111-8111-111111111111", "phase": "armed",
        "created_at": "2026-12-29T00:00:00Z", "updated_at": "2026-12-29T00:00:00Z",
        "write_dispatched": False, "observed_transition": False, "verified": None, "verified_scope": "NONE",
        "original_device": {"device_ref": ref1, "alias": alias, "masked_serial": masked, "transport": "usb", "model": None, "identity_verified": True},
        "provenance": {
            "provenance_version": "1", "record_origin": "NATIVE_R1", "origin_contract_id": NEW_CONTRACT_ID,
            "origin_schema_version": NEW_SCHEMA_VERSION,
            "display_trust": "TRUSTED_KEYED_METADATA_V1", "device_ref_derivation": "CURRENT_CANONICAL_PLUS_VALID_K_INSTALL",
            "migration_tool_version": "r1", "migration_fact_id": None,
        },
    }
    def snapshot_digest(record: dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    r1_audit = {"device_ref": ref1, "original_pending": copy.deepcopy(native), "original_pending_sha256": snapshot_digest(native)}
    legacy_pending = {
        "record_type": "pending_write_intent", "schema_version": "2.0", "contract_id": OLD_CONTRACT_ID,
        "canonical_device_key": canonical, "operation": "wifi.connect.open",
        "intent_id": "22222222-2222-4222-8222-222222222222", "phase": "armed",
        "created_at": "2026-12-28T00:00:00Z", "updated_at": "2026-12-28T00:00:00Z",
        "write_dispatched": False, "observed_transition": False, "verified": None, "verified_scope": "NONE",
        "original_device": {"alias": "[REDACTED]", "masked_serial": "[REDACTED_MAP_0123456789abcdef]", "transport": "usb", "model": None, "identity_verified": False},
    }

    def expect_ok(name: str, check: Callable[[], None]) -> None:
        try:
            result = check()
        except Exception as exc:
            record(name, "ACCEPT_OK", f"{type(exc).__name__}: {exc}")
        else:
            record(name, "ACCEPT_OK", "ACCEPT_OK" if result is not False else "REJECTED_BAD_ACCEPT")

    def expect_reject(name: str, expected: str, check: Callable[[], None]) -> None:
        try:
            check()
        except ContractError as exc:
            record(name, expected, str(exc))
        except Exception as exc:
            record(name, expected, f"UNEXPECTED_{type(exc).__name__}: {exc}")
        else:
            record(name, expected, "NO_EXCEPTION")

    expect_ok("oracle same install same device stable", lambda: None if oracle_device_ref(key1, canonical) == ref1 else False)
    expect_ok("oracle cross install same device independent", lambda: None if oracle_device_ref(key2, canonical) != ref1 else False)
    expect_ok("oracle domain separated from unsalted canonical digest", lambda: None if ref1 != hashlib.sha256(canonical.encode("ascii")).hexdigest() else False)
    expect_ok("oracle native r1 pending accepted", lambda: oracle_native_pending_ok(copy.deepcopy(native)))
    expect_ok("oracle r1 audit with exact snapshot digest accepted", lambda: oracle_r1_audit_ok(copy.deepcopy(r1_audit)))
    expect_ok("oracle local dispose uses stored ref without key", lambda: oracle_stored_dispose_ref(native, None) == ref1 and True)
    migration_fact_id = "33333333-3333-4333-8333-333333333333"
    raw_legacy_bytes = json.dumps(legacy_pending, ensure_ascii=False, indent=2).encode("utf-8")
    migrated = oracle_migrate_legacy_pending(legacy_pending, key1, raw_legacy_bytes, migration_fact_id)
    quarantine_manifest = oracle_quarantine_manifest(legacy_pending, raw_legacy_bytes, key1, migration_fact_id, "44444444-4444-4444-8444-444444444444")
    migrated_audit = {"device_ref": migrated["device_ref"], "original_pending": copy.deepcopy(migrated), "original_pending_sha256": snapshot_digest(migrated)}
    expect_ok("oracle migrated legacy audit with preserved provenance accepted", lambda: oracle_r1_audit_ok(copy.deepcopy(migrated_audit)))
    expect_ok("oracle active legacy migrates with provenance", lambda: (oracle_validate_migration(legacy_pending, migrated), oracle_native_pending_ok.__name__ and None)[1])
    expect_ok("oracle migrated legacy facts preserved", lambda: oracle_validate_migration(legacy_pending, migrated))

    expect_reject("oracle missing install key fails closed", "installation identity key unavailable: missing", lambda: oracle_device_ref(None, canonical))
    expect_reject("oracle zero-length install key fails closed", "installation identity key unavailable: exact 32 bytes required", lambda: oracle_device_ref(b"", canonical))
    expect_reject("oracle 31-byte install key fails closed", "installation identity key unavailable: exact 32 bytes required", lambda: oracle_device_ref(b"x" * 31, canonical))
    expect_reject("oracle 33-byte install key fails closed", "installation identity key unavailable: exact 32 bytes required", lambda: oracle_device_ref(b"x" * 33, canonical))
    expect_reject("oracle unreadable install key fails closed", "installation identity key unavailable: unreadable", lambda: oracle_install_key(key1, readable=False))
    expect_reject("oracle symlink/reparse install key fails closed", "installation identity key unavailable: unsafe path", lambda: oracle_install_key(key1, safe_path=False))
    bad = copy.deepcopy(native); bad["original_device"]["alias"] = "[REDACTED_MAP_0123456789abcdef]"
    expect_reject("oracle generic MAP display rejected for native pending", "trusted keyed display required: alias", lambda: oracle_native_pending_ok(bad))
    bad = copy.deepcopy(native); bad["original_device"]["alias"] = canonical[:10]
    expect_reject("oracle key-slice alias rejected for native pending", "trusted keyed display required: alias", lambda: oracle_native_pending_ok(bad))
    bad = copy.deepcopy(native); bad["device_ref"] = canonical
    expect_reject("oracle canonical under device_ref name rejected", "device_ref formula/domain mismatch", lambda: oracle_validate_ref_against_key(bad["device_ref"], key1, canonical))
    unsalted = hashlib.sha256(canonical.encode("ascii")).hexdigest()
    expect_reject("oracle unsalted digest renamed device_ref rejected", "device_ref formula/domain mismatch", lambda: oracle_validate_ref_against_key(unsalted, key1, canonical))
    expect_reject("oracle short alias as device_ref rejected", "device_ref must be full 64 lowercase hex", lambda: oracle_validate_ref_against_key(alias, key1, canonical))
    ephemeral = hmac.new(key1, b"adbflow.ephemeral.alias.v2\x00" + canonical.encode("ascii"), hashlib.sha256).hexdigest()
    expect_reject("oracle process-temp/wrong-domain hmac rejected", "device_ref formula/domain mismatch", lambda: oracle_validate_ref_against_key(ephemeral, key1, canonical))
    bad = copy.deepcopy(native); bad["canonical_device_key"] = canonical
    expect_reject("oracle canonical field in pending rejected", "pending public canonical forbidden", lambda: oracle_native_pending_ok(bad))
    bad_audit = copy.deepcopy(r1_audit); bad_audit["original_pending"]["canonical_device_key"] = canonical
    expect_reject("oracle canonical in nested original_pending rejected", "pending public canonical forbidden", lambda: oracle_r1_audit_ok(bad_audit))
    bad_audit = copy.deepcopy(r1_audit); bad_audit["canonical_device_key"] = canonical
    expect_reject("oracle canonical in disposition audit rejected", "audit public canonical or old digest forbidden", lambda: oracle_r1_audit_ok(bad_audit))
    bad_audit = copy.deepcopy(r1_audit); bad_audit["original_pending_canonical_sha256"] = snapshot_digest(native)
    expect_reject("oracle old digest name in r1 audit rejected", "audit public canonical or old digest forbidden", lambda: oracle_r1_audit_ok(bad_audit))
    bad_audit = copy.deepcopy(r1_audit); bad_audit["original_pending_sha256"] = "0" * 64
    expect_reject("oracle wrong original_pending_sha256 rejected", "audit original_pending_sha256 mismatch", lambda: oracle_r1_audit_ok(bad_audit))
    expect_reject("oracle exact-length wrong restored key rejected by stored ref", "device_ref formula/domain mismatch", lambda: oracle_validate_ref_against_key(ref1, key2, canonical))
    expect_reject("oracle old 2.0 pending treated as native r1 rejected", "pending public canonical forbidden", lambda: oracle_native_pending_ok(copy.deepcopy(legacy_pending)))
    bad_migrated = copy.deepcopy(migrated); bad_migrated["write_dispatched"] = True
    expect_reject("oracle legacy migration dispatch fact loss rejected", "migration fact lost: write_dispatched", lambda: oracle_validate_migration(legacy_pending, bad_migrated))
    bad_migrated = copy.deepcopy(migrated); bad_migrated["provenance"]["record_origin"] = "NATIVE_R1"
    expect_reject("oracle migrated legacy display promoted rejected", "legacy display cannot satisfy trusted keyed metadata", lambda: oracle_native_pending_ok(bad_migrated))
    expect_reject("oracle local dispose rejects canonical as stored ref", "stored device ref must not equal canonical", lambda: oracle_stored_dispose_ref({"device_ref": canonical}, None, forbidden_canonical=canonical))

    # Remaining rework oracle cases: commitment, legacy receipt/locator,
    # raw-byte quarantine, locator lifecycle, auth display and explicit migration.
    commitment1 = oracle_key_commitment(key1)
    expect_ok("oracle virgin absent key and commitment eligible", lambda: None if oracle_commitment_state(None, None) == "VIRGIN_ELIGIBLE" else False)
    expect_ok("oracle complete key commitment constant-time match accepted", lambda: None if oracle_commitment_state(key1, commitment1, r1_footprint=True) == "COMPLETE_MATCH" else False)
    expect_reject("oracle key without commitment is incomplete not virgin", "key without commitment is not virgin", lambda: oracle_commitment_state(key1, None))
    expect_reject("oracle incomplete key staging requires journal recovery", "incomplete key provisioning journal", lambda: oracle_commitment_state(key1, None, stage="KEY_COMMITTED"))
    expect_reject("oracle verifier without key is corrupt", "verifier without key corrupt", lambda: oracle_commitment_state(None, commitment1))
    expect_reject("oracle r1 footprint missing key commitment unavailable", "installation identity key unavailable or corrupt", lambda: oracle_commitment_state(None, None, r1_footprint=True))
    expect_reject("oracle r1 footprint missing commitment unavailable", "commitment unavailable; no auto repair", lambda: oracle_commitment_state(key1, None, r1_footprint=True))
    expect_reject("oracle pre-r1 exact32 key not self-blessed", "pre-r1 key upgrade requires authorized provenance/proof", lambda: oracle_commitment_state(key1, None, legacy_only_footprint=True))
    expect_reject("oracle wrong exact32 key commitment mismatch", "exact32 key commitment mismatch wrong or corrupt", lambda: oracle_commitment_state(key2, commitment1, r1_footprint=True))
    expect_reject("oracle malformed key with verifier corrupt", "key/commitment corrupt", lambda: oracle_commitment_state(b"x" * 31, commitment1))
    expect_reject("oracle commitment ACL/link error fail closed", "installation key/commitment ACL or path error", lambda: oracle_commitment_state(key1, commitment1, acl_path_ok=False))

    pending_len, pending_sha = oracle_r1_pending_bytes(native)
    locator_base = {
        "record_type": "internal_intent_locator", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID,
        "intent_id": native["intent_id"], "device_ref": ref1, "canonical_device_key_internal": canonical,
        "pending_record_sha256": pending_sha, "pending_record_byte_length": pending_len,
        "pending_digest_input": "EXACT_R1_PENDING_JSON_V1_BYTES_SHA256", "origin": "NATIVE_R1_ARM",
        "provenance": copy.deepcopy(native["provenance"]), "epoch_state": "PINNED", "epoch_pin": 0,
        "never_public": True, "allowed_uses": ["KEYED_REF_LOCAL_LOOKUP", "PURE_LOCAL_DISPOSITION", "CANONICAL_LOCK_EPOCH_CHECK"],
        "forbidden_effects": ["TRANSPORT", "AUTH_REVIVAL", "TARGET_BINDING", "POPEN", "WRITE"],
        "raw_serial_or_key_present": False, "path_class": "ACL_PROTECTED_NO_FOLLOW_INTERNAL_INTENT_LOCATOR",
        "created_at": "2026-12-29T00:00:00Z", "updated_at": "2026-12-29T00:00:00Z",
    }
    expect_ok("oracle exact pending bytes locator accepted", lambda: oracle_locator_ok(copy.deepcopy(locator_base), copy.deepcopy(native), ("PINNED", 0)))
    pending_changed = copy.deepcopy(native); pending_changed["phase"] = "dispatched"; pending_changed["write_dispatched"] = True; pending_changed["updated_at"] = "2026-12-29T00:01:00Z"
    expect_reject("oracle pending mutable fact with stale locator digest rejected", "locator stale pending bytes digest", lambda: oracle_locator_ok(copy.deepcopy(locator_base), pending_changed, ("PINNED", 0)))
    changed_len, changed_sha = oracle_r1_pending_bytes(pending_changed)
    updated_locator = copy.deepcopy(locator_base); updated_locator["pending_record_byte_length"] = changed_len; updated_locator["pending_record_sha256"] = changed_sha
    expect_ok("oracle mutable pending fact and locator digest updated atomically accepted", lambda: oracle_locator_ok(updated_locator, pending_changed, ("PINNED", 0)))
    bad_loc = copy.deepcopy(locator_base); bad_loc["device_ref"] = oracle_device_ref(key2, canonical)
    expect_reject("oracle locator ref/path mismatch rejected", "locator UUID/ref/path mismatch", lambda: oracle_locator_ok(bad_loc, native, ("PINNED", 0)))
    bad_loc = copy.deepcopy(locator_base); bad_loc["provenance"]["migration_fact_id"] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    expect_reject("oracle locator provenance mismatch rejected", "locator provenance mismatch", lambda: oracle_locator_ok(bad_loc, native, ("PINNED", 0)))
    expect_reject("oracle locator stale epoch mismatch rejected", "locator stale epoch mismatch", lambda: oracle_locator_ok(copy.deepcopy(locator_base), native, ("PINNED", 1)))
    bad_loc = copy.deepcopy(locator_base); bad_loc["epoch_state"] = "UNINITIALIZED_VERIFIED"; bad_loc["epoch_pin"] = 0
    expect_reject("oracle nonnull uninitialized epoch rejected", "locator uninitialized epoch not verified", lambda: oracle_locator_ok(bad_loc, native, ("PINNED", 0)))
    null_wild_loc = copy.deepcopy(locator_base); null_wild_loc["epoch_pin"] = None
    expect_reject("oracle null epoch pin is not wildcard", "locator stale epoch mismatch", lambda: oracle_locator_ok(null_wild_loc, native, ("UNINITIALIZED_VERIFIED", None)))
    uninitial_ok = copy.deepcopy(locator_base); uninitial_ok["epoch_state"] = "UNINITIALIZED_VERIFIED"; uninitial_ok["epoch_pin"] = None
    expect_ok("oracle verified uninitialized epoch null accepted", lambda: oracle_locator_ok(uninitial_ok, native, ("UNINITIALIZED_VERIFIED", None)))
    expect_reject("oracle locator unsafe path rejected", "locator ACL/no-follow path error", lambda: oracle_locator_ok(copy.deepcopy(locator_base), native, ("PINNED", 0), path_safe=False))
    expect_reject("oracle locator missing/duplicate/orphan rejected", "locator missing orphan duplicate or ambiguous", lambda: oracle_locator_ok(copy.deepcopy(locator_base), native, ("PINNED", 0), unique=False))
    expect_ok("oracle active pending plus matching locator accepted", lambda: oracle_locator_cleanup_ok(pending_present=True, locator_present=True, history_present=False, tombstone_present=False))
    expect_ok("oracle history/receipt plus tombstone no active locator accepted", lambda: oracle_locator_cleanup_ok(pending_present=False, locator_present=False, history_present=True, tombstone_present=True))
    expect_reject("oracle crash orphan pending without locator rejected", "locator cleanup partial orphan/tombstone state", lambda: oracle_locator_cleanup_ok(pending_present=True, locator_present=False, history_present=False, tombstone_present=False))
    expect_reject("oracle crash orphan locator without pending rejected", "locator cleanup partial orphan/tombstone state", lambda: oracle_locator_cleanup_ok(pending_present=False, locator_present=True, history_present=False, tombstone_present=False))
    expect_reject("oracle tombstone with active locator rejected", "locator cleanup partial orphan/tombstone state", lambda: oracle_locator_cleanup_ok(pending_present=True, locator_present=True, history_present=True, tombstone_present=True))

    expect_ok("oracle exact raw quarantine member/manifest accepted", lambda: oracle_verify_raw_member(raw_legacy_bytes, copy.deepcopy(quarantine_manifest)))
    expect_reject("oracle partial write raw quarantine length mismatch rejected", "raw quarantine byte length mismatch", lambda: oracle_verify_raw_member(raw_legacy_bytes[:len(raw_legacy_bytes) // 2], quarantine_manifest))
    recanonical_core = json.dumps(json.loads(raw_legacy_bytes.decode("utf-8")), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    recanonical = recanonical_core + b" " * (len(raw_legacy_bytes) - len(recanonical_core))
    expect_reject("oracle reserialized raw quarantine digest mismatch rejected", "raw quarantine byte digest mismatch", lambda: oracle_verify_raw_member(recanonical, quarantine_manifest))
    tampered_manifest = copy.deepcopy(quarantine_manifest); tampered_manifest["raw_member_sha256"] = "0" * 64
    expect_reject("oracle tampered quarantine manifest digest mismatch rejected", "raw quarantine byte digest mismatch", lambda: oracle_verify_raw_member(raw_legacy_bytes, tampered_manifest))

    dispatch_legacy = copy.deepcopy(legacy_pending); dispatch_legacy["phase"] = "dispatched"; dispatch_legacy["write_dispatched"] = True
    archive_fact = "55555555-5555-4555-8555-555555555555"
    receipt_armed = oracle_legacy_disposition_receipt(legacy_pending, archive_fact)
    receipt_dispatched = oracle_legacy_disposition_receipt(dispatch_legacy, archive_fact)
    expect_ok("oracle missing-K armed legacy canonical-free receipt accepted", lambda: oracle_legacy_receipt_ok(copy.deepcopy(receipt_armed), legacy_pending))
    expect_ok("oracle missing-K dispatched legacy receipt preserves facts", lambda: oracle_legacy_receipt_ok(copy.deepcopy(receipt_dispatched), dispatch_legacy))
    bad_receipt = copy.deepcopy(receipt_armed); bad_receipt["device_ref"] = ref1
    expect_reject("oracle legacy receipt fabricated device_ref rejected", "legacy receipt must remain device_ref null", lambda: oracle_legacy_receipt_ok(bad_receipt, legacy_pending))
    bad_receipt = copy.deepcopy(receipt_armed); bad_receipt["legacy_origin"]["raw_member_sha256"] = hashlib.sha256(raw_legacy_bytes).hexdigest()
    expect_reject("oracle legacy receipt raw digest side channel rejected", "legacy receipt public opaque origin only", lambda: oracle_legacy_receipt_ok(bad_receipt, legacy_pending))
    expect_ok("oracle key-independent legacy UUID unique lookup accepted", lambda: oracle_unique_legacy_lookup([legacy_pending], legacy_pending["intent_id"]))
    expect_reject("oracle duplicate legacy UUID lookup rejected", "key-independent legacy UUID lookup not unique", lambda: oracle_unique_legacy_lookup([legacy_pending, copy.deepcopy(legacy_pending)], legacy_pending["intent_id"]))

    legacy_locator = {
        "record_type": "internal_legacy_intent_locator", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID,
        "intent_id": legacy_pending["intent_id"], "canonical_device_key_internal": canonical,
        "legacy_source": {"record_type": "pending_write_intent", "contract_id": OLD_CONTRACT_ID, "schema_version": "2.0", "raw_member_sha256": quarantine_manifest["raw_member_sha256"], "raw_member_byte_length": quarantine_manifest["raw_member_byte_length"], "raw_member_ref": quarantine_manifest["raw_member_ref"], "manifest_ref": f"legacy-quarantine/active/{legacy_pending['intent_id']}.{quarantine_manifest['raw_member_sha256']}.manifest.json"},
        "epoch_state": "PINNED", "epoch_pin": 0, "allowed_scope": "KEY_INDEPENDENT_PURE_LOCAL_LEGACY_DISPOSE_ONLY", "display_trust": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED",
        "never_public": True, "raw_serial_or_key_present": False, "path_class": "ACL_PROTECTED_NO_FOLLOW_INTERNAL_INTENT_LOCATOR",
        "created_at": "2026-12-29T00:00:00Z", "updated_at": "2026-12-29T00:00:00Z",
    }
    expect_ok("oracle key-independent legacy locator no K/ref accepted", lambda: oracle_legacy_locator_ok(copy.deepcopy(legacy_locator), legacy_pending, raw_legacy_bytes, quarantine_manifest))
    bad_legacy_loc = copy.deepcopy(legacy_locator); bad_legacy_loc["legacy_source"]["raw_member_sha256"] = "0" * 64
    expect_reject("oracle legacy locator raw digest tamper rejected", "legacy locator raw member/manifest mismatch", lambda: oracle_legacy_locator_ok(bad_legacy_loc, legacy_pending, raw_legacy_bytes, quarantine_manifest))
    bad_legacy_loc = copy.deepcopy(legacy_locator); bad_legacy_loc["device_ref"] = ref1
    expect_reject("oracle legacy locator fabricated public ref rejected", "legacy locator key-independent scope/no ref required", lambda: oracle_legacy_locator_ok(bad_legacy_loc, legacy_pending, raw_legacy_bytes, quarantine_manifest))

    auth_record = {"device_ref": ref1, "alias": alias, "masked_serial": masked}
    expect_ok("oracle r1 authorization trusted keyed display accepted", lambda: oracle_authorization_ok(copy.deepcopy(auth_record)))
    bad_auth = copy.deepcopy(auth_record); bad_auth["alias"] = "[REDACTED]"
    expect_reject("oracle authorization generic alias rejected", "authorization alias trusted keyed HMAC shape required", lambda: oracle_authorization_ok(bad_auth))
    bad_auth = copy.deepcopy(auth_record); bad_auth["alias"] = canonical[:10]
    expect_reject("oracle authorization key-slice alias rejected", "authorization alias trusted keyed HMAC shape required", lambda: oracle_authorization_ok(bad_auth))
    bad_auth = copy.deepcopy(auth_record); bad_auth["masked_serial"] = "[REDACTED_MAP_0123456789abcdef]"
    expect_reject("oracle authorization MAP masked display rejected", "authorization masked_serial trusted keyed HMAC shape required", lambda: oracle_authorization_ok(bad_auth))

    evidence_owner = {"record_type": "local_operator_authorization_evidence", "schema_version": NEW_SCHEMA_VERSION, "contract_id": NEW_CONTRACT_ID, "operation_scope": "LEGACY_2_0_MIGRATION", "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": "owner-a", "state_root_binding_digest": "root-a", "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "qa_harness_ref": None, "explicit_local_selection": True, "single_transaction": True, "authorization_evidence_sha256": "e" * 64, "issued_at": "2026-12-29T00:00:00Z", "never_public": True}
    migration_journal = {"phase": "QUARANTINE_RAW_WRITTEN", "actor_binding_digest": "owner-a", "state_root_binding_digest": "root-a", "authorization_evidence_sha256": "e" * 64, "journal_id": "66666666-6666-4666-8666-666666666666"}
    expect_ok("oracle explicit authorized owner migration accepted", lambda: oracle_authorize_migration(copy.deepcopy(evidence_owner)))
    bad_evidence = copy.deepcopy(evidence_owner); bad_evidence["actor_binding_digest"] = "owner-b"
    expect_reject("oracle unauthorized migration actor rejected", "unauthorized migration actor", lambda: oracle_authorize_migration(bad_evidence))
    bad_evidence = copy.deepcopy(evidence_owner); bad_evidence["explicit_local_selection"] = False
    expect_reject("oracle migration without explicit confirmation rejected", "explicit single local migration authorization required", lambda: oracle_authorize_migration(bad_evidence))
    bad_evidence = copy.deepcopy(evidence_owner); bad_evidence["operation_scope"] = "ORDINARY_WRITE"
    expect_reject("oracle migration authorization scope mismatch rejected", "migration authorization scope mismatch", lambda: oracle_authorize_migration(bad_evidence))
    expect_reject("oracle incomplete migration journal blocks ordinary operation", "incomplete migration journal blocks ordinary operation", lambda: oracle_ordinary_operation(True))
    expect_ok("oracle same authorized owner explicit journal recovery accepted", lambda: None if oracle_recover_journal(migration_journal, evidence_owner, "owner-a") == "AUTHORIZED_EXPLICIT_IDEMPOTENT_RECOVERY" else False)
    expect_reject("oracle different actor migration recovery rejected", "unauthorized migration recovery actor", lambda: oracle_recover_journal(migration_journal, evidence_owner, "owner-b"))
    bad_journal = copy.deepcopy(migration_journal); bad_journal["authorization_evidence_sha256"] = "f" * 64
    expect_reject("oracle journal/evidence recovery mismatch rejected", "migration recovery journal/evidence mismatch", lambda: oracle_recover_journal(bad_journal, evidence_owner, "owner-a"))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="inject corrupt contract/schema fixtures after normal validation")
    args = parser.parse_args()
    contract = strict_json((ROOT / "src/adbflow/contract_v2.json").read_text(encoding="utf-8"), "contract_v2.json")
    schema = strict_json((ROOT / "src/adbflow/contract_v2.schema.json").read_text(encoding="utf-8"), "contract_v2.schema.json")
    v1 = strict_json((ROOT / "src/adbflow/contract_v1.json").read_text(encoding="utf-8"), "contract_v1.json")
    require(isinstance(contract, dict) and isinstance(schema, dict) and isinstance(v1, dict), "top-level JSON types")
    summary = validate_catalog(contract, schema, v1, check_doc=True)
    print("VALIDATION_OK " + json.dumps(summary, sort_keys=True))
    print(f"V1_CANONICAL_AUTHORITY_SHA256 {V1_SHA256}")
    if summary["v1_hash_mode"] == "CANONICAL_ARCHIVE_RAW_LF_GATE":
        print(f"V1_CANONICAL_RAW_LF_GATE_OK {V1_SHA256}")
    else:
        print(f"V1_WORKTREE_CRLF_AUXILIARY_OBSERVED {V1_WORKTREE_CRLF_AUXILIARY_SHA256} (auxiliary only; not canonical raw gate evidence)")
    print("MARKDOWN_REPRODUCIBLE_OK docs/phase1/contract-v2.md")
    if args.self_test:
        print(f"SELF_TEST_BASELINE_OK structural + executed identity-oracle injections enabled; v1_hash_mode={summary['v1_hash_mode']}")
        tests = self_test(contract, schema, v1)
        failed = [item for item in tests if not item["passed"]]
        for item in tests:
            print(f"SELF_TEST {'PASS' if item['passed'] else 'FAIL'} {item['name']} | expected={item['expected']} | observed={item['observed']}")
        if failed:
            print(f"SELF_TESTS_FAILED {len(failed)}/{len(tests)}")
            return 1
        print(f"SELF_TESTS_OK {len(tests)}/{len(tests)}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    raise SystemExit(main())
