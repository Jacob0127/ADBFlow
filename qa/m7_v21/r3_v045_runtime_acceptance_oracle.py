"""QA-only TEST_ONLY oracle for future runtime acceptance against frozen R3 v0.4.5.

This module never imports runtime or candidate implementation code.  It uses
only QA-owned rule oracles and exact frozen-norm hashes to evaluate synthetic
records, ABI manifest shapes, and failure-closed boundaries.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

from qa.m7_v21 import r3_akey011_v03_oracle as V3
from qa.m7_v21 import r3_akey011_v04_oracle as V4

KIND = "QA_M7_V21_R3_V045_RUNTIME_ACCEPTANCE_ORACLE"
SCOPE = "TEST_ONLY_SYNTHETIC_LOCAL_ONLY_NO_RUNTIME_IMPORT"
EVIDENCE_SCOPE = "TEST_ONLY_SYNTHETIC_LOCAL_EVIDENCE_ONLY"

FROZEN_NORM = {
    "authority_status": "FROZEN_CONTRACT_NORM_REMOTE_VERIFIED",
    "tag_ref": "refs/tags/adbflow-r3-akey011-trusted-backup-v0.4.5-freeze",
    "tag_object": "100b73967ab5a314470a9ce12e88aebf1429a7fc",
    "annotated_non_gpg": True,
    "peeled_commit": "5e8e600751b9527c91468784413c7d381b7cc15c",
    "peeled_tree": "f2d38598fa860d696a292bd76b82c4904e08a24e",
    "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5",
    "manifest_path": "docs/phase1/r3-akey011/candidate-manifest-v0.4.5.json",
    "manifest_bytes": 98347,
    "manifest_sha256": "61323d31c5079740309fe888c0fac1827a44f15628579140003e0c8db48a7f34",
    "schema_path": "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json",
    "schema_bytes": 158213,
    "schema_sha256": "4baec5fecb6e12c278d871ed7ba2e75aa5845216472ffa002b589f44de2c7ff0",
    "contract_path": "docs/phase1/r3-akey011/contract-candidate-v0.4.5.md",
    "contract_bytes": 22082,
    "contract_sha256": "dd7782452b615910ea986a1e1ae0a3d42531a0cbcdd2dce76a2d9f7edfedc31b",
    "remote_verification_state": "REMOTE_VERIFIED_BY_LEAD_PUSH_AND_LS_REMOTE",
    "local_verification_state": "FREEZE_OBJECT_VERIFIED_LOCAL",
    "norm_is_frozen_and_immutable": True,
}

FROZEN_RUNTIME_DIRECTIVE = {
    "directive_id": "R3-A-KEY-011-V0.4.5-RUNTIME-IMPLEMENTATION-DIRECTIVE",
    "path": "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-r3-akey011-v0.4.5-runtime-implementation-directive.md",
    "bytes": 10081,
    "sha256": "ad01150c2831b56ae38adb3383c3e4d3089a8d7c605a8f9945cf0c634717657c",
    "owner_authorization": "Owner Item282 e2943",
    "allowed_scope": "PRODUCTION_CODE_IMPLEMENTATION_AND_LOCAL_SYNTHETIC_TESTS_ONLY",
}

ALLOWED_PURPOSES = ("LEGACY_90C_MIGRATION", "PRE_R1_KEY_UPGRADE")
DEPRECATED_PURPOSE_ALIASES = (
    "LEGACY_MIGRATION", "MIGRATION", "PRE_R1_UPGRADE", "PRE_R1", "BACKUP_PURPOSE_UNKNOWN",
)
P1_PROFILE = "OWNER_CNG_PROTECTED_PAYLOAD_V1"
P1_PROFILE_VERSION = "1.0"
P1_ALGORITHM = V3.WRAP_ALGORITHM
P1_STORED_FORMAT = V3.WRAP_STORED_FORMAT
P1_STORAGE_PROFILE = V3.PROFILE_P1
P1_AAD_DOMAIN = V3.WRAP_AAD_DOMAIN
P1_KEK_LABEL = V3.WRAP_LABEL
P1_WRAPPED_DEK_BYTES = 384
P1_NONCE_BYTES = 12
P1_TAG_BYTES = 16
DEPRECATED_P1_DOWNGRADE_IDS = (
    "OWNER_CNG_PROTECTED_PAYLOAD_V0", "OWNER_P0_PUBLIC_PAYLOAD", "P1_DOWNGRADE_TO_SYNTHETIC",
)

ROLE_ORDER = ("ISSUER", "BACKUP_SOURCE", "OWNER_ADMIN", "WRAP_KEY")
ISSUER_NULL_FIELDS = set(getattr(V4, "ISSUER_NULL_FIELDS", set()))
PUBLIC_ONLY_FORBIDDEN_KEYS = {
    "raw_k", "K", "key_material", "plaintext", "private_path", "path_override",
    "canonical_commitment", "canonical_device_key_internal", "installation_binding_digest",
}
C05_FORBIDDEN_KEYS = {
    "automatic_recovery", "old_proof_reconstruction", "consumption_release_on_recovery",
}
OLD_ALIAS_KEYS = {
    "authorization_evidence_byte_length",
    "authorization_evidence_sha256",
    "reject_code",
    "reject_stage",
}
GENERIC_SECRET_KEYS = PUBLIC_ONLY_FORBIDDEN_KEYS | C05_FORBIDDEN_KEYS | OLD_ALIAS_KEYS

PRE_R1_JOURNAL_PHASES = (
    "PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED",
    "CONSUMPTION_WRITE_PENDING", "CONSUMPTION_AUTHORED",
    "COMMITMENT_WRITE_PENDING", "COMMITMENT_COMMITTED", "VERIFIER_VERIFIED",
    "COMPLETED", "ROLLBACK_REQUIRED", "ROLLED_BACK",
)
PRE_R1_ROLLBACK_STEPS = (
    "NONE", "ROLLBACK_PLAN_PERSISTED",
    "ROLLBACK_VERIFIER_ABSENT_VERIFIED", "ROLLBACK_FACTS_VERIFIED",
)
PRE_R1_RAW_ROLES = ("AUTH_KEY", "AUTHORITY_VERIFIER", "UPGRADE_PROOF", "CONSUMPTION_LEDGER")
PRE_R1_TERMINAL_PHASES = {"COMPLETED", "ROLLED_BACK"}

MIGRATION_EXPECTED = {
    "evidence_fields": 32,
    "phases": 13,
    "rollback_steps": 11,
    "six_roles": 6,
    "raw_roles": 24,
}

PROTECTED_CALLER_FORBIDDEN_KEYS = {
    "raw_k", "K", "key_material", "plaintext", "key_path", "private_path", "file_path",
    "state_root", "root_path", "actor_binding_digest", "anchor_id", "anchor_binding_digest",
    "registry", "registry_bytes", "registry_sha256", "deployment", "compiled_pin",
    "callback", "authority", "authorization_decision", "durable_copies", "fsync_hook",
    "clock_override", "crypto_provider", "transport", "synthetic_signer",
}
TEST_ONLY_IMPORT_MARKERS = (
    "test_only", "fake", "synthetic", "fixture", "monkeypatch", "recovery_child",
    "lock_child", "actor_fixture", "runtime-tests", "override",
)
INTERNAL_PRIMITIVE_EXPORTS = {
    "raw_write", "raw_read", "atomic_bytes_new", "prepare_migration", "_reconstruct",
    "canonical_v1_bytes", "sign_raw", "decrypt_raw", "load_compiled_deployment_override",
}
ZERO_ARG_LOADER_NAME = "load_compiled_deployment"
COMPILED_PIN_MODULE = "adbflow/_compiled_owner_backup_pin.py"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def exact_frozen_norm_errors(record: object) -> list[str]:
    if type(record) is not dict:
        return ["FROZEN_NORM_NOT_OBJECT"]
    errors = []
    if record != FROZEN_NORM:
        for key in sorted(set(FROZEN_NORM) | set(record)):
            if record.get(key) != FROZEN_NORM.get(key):
                errors.append("FROZEN_NORM_FIELD_MISMATCH:" + key)
    return errors


def directive_binding_errors(record: object) -> list[str]:
    if type(record) is not dict:
        return ["DIRECTIVE_BINDING_NOT_OBJECT"]
    errors = []
    if record != FROZEN_RUNTIME_DIRECTIVE:
        for key in sorted(set(FROZEN_RUNTIME_DIRECTIVE) | set(record)):
            if record.get(key) != FROZEN_RUNTIME_DIRECTIVE.get(key):
                errors.append("DIRECTIVE_FIELD_MISMATCH:" + key)
    return errors


def allowed_purposes_errors(value: object) -> list[str]:
    errors = []
    if type(value) not in (list, tuple):
        return ["ALLOWED_PURPOSES_NOT_ARRAY"]
    values = list(value)
    all_strings = all(type(x) is str for x in values)
    encoded = [x.encode("utf-8") for x in values if type(x) is str]
    if not all_strings:
        errors.append("ALLOWED_PURPOSES_NON_STRING")
    if values != list(ALLOWED_PURPOSES):
        errors.append("ALLOWED_PURPOSES_NOT_EXACT_ASCENDING_TUPLE")
    if len(values) != len(set(values)):
        errors.append("ALLOWED_PURPOSES_DUPLICATE")
    if encoded != sorted(encoded):
        errors.append("ALLOWED_PURPOSES_NOT_UTF8_ASCENDING")
    if any(x in DEPRECATED_PURPOSE_ALIASES for x in values):
        errors.append("ALLOWED_PURPOSES_DEPRECATED_ALIAS")
    return sorted(set(errors))


def p1_profile_errors(record: object) -> list[str]:
    if type(record) is not dict:
        return ["P1_PROFILE_NOT_OBJECT"]
    errors = []
    required = {
        "storage_protection_profile": P1_STORAGE_PROFILE,
        "wrapping_profile_id": P1_PROFILE,
        "wrapping_profile_version": P1_PROFILE_VERSION,
        "wrapping_algorithm": P1_ALGORITHM,
        "stored_payload_format": P1_STORED_FORMAT,
        "never_public": True,
    }
    for key, expected in required.items():
        if record.get(key) != expected:
            errors.append("P1_PROFILE_FIELD:" + key)
    for key, value in record.items():
        if type(value) is str and (value in DEPRECATED_P1_DOWNGRADE_IDS or "P0" in value or "SYNTHETIC" in value):
            errors.append("P1_DOWNGRADE_OR_SYNTHETIC_PROVIDER_FAIL_OPEN:" + key)
    if "profile_downgrade_allowed" in record or "synthetic_provider_fallback" in record:
        errors.append("P1_DOWNGRADE_SWITCH_FORBIDDEN")
    return sorted(set(errors))


def _walk_keys(value: Any):
    if type(value) is dict:
        for key, child in value.items():
            yield key
            yield from _walk_keys(child)
    elif type(value) is list:
        for child in value:
            yield from _walk_keys(child)


def forbidden_key_errors(value: object, *, include_secret_keys: bool = True) -> list[str]:
    banned = C05_FORBIDDEN_KEYS | OLD_ALIAS_KEYS | (PUBLIC_ONLY_FORBIDDEN_KEYS if include_secret_keys else set())
    return sorted({"FORBIDDEN_KEY:" + key for key in _walk_keys(value) if key in banned})


def public_only_errors(value: object) -> list[str]:
    found = sorted({"PUBLIC_ONLY_SECRET_KEY:" + key for key in _walk_keys(value) if key in PUBLIC_ONLY_FORBIDDEN_KEYS})
    return found


def closed_shell_errors(record: object, required: set[str], optional: set[str] | None = None) -> list[str]:
    if type(record) is not dict:
        return ["CLOSED_SHELL_NOT_OBJECT"]
    optional = optional or set()
    keys = set(record)
    errors = []
    if required - keys:
        errors += ["MISSING_REQUIRED:" + k for k in sorted(required - keys)]
    if keys - (required | optional):
        errors += ["EXTRA_OR_UNKNOWN_KEY:" + k for k in sorted(keys - (required | optional))]
    errors += forbidden_key_errors(record, include_secret_keys=False)
    return sorted(set(errors))


def registry_role_errors(rows: object) -> list[str]:
    if type(rows) not in (list, tuple):
        return ["REGISTRY_ROLES_NOT_ARRAY"]
    roles = [row.get("anchor_kind") for row in rows if type(row) is dict]
    errors = []
    if tuple(roles) != ROLE_ORDER:
        errors.append("REGISTRY_ROLES_NOT_EXACT_ISSUER_SOURCE_ADMIN_WRAP_ORDER")
    if len(roles) != len(set(roles)):
        errors.append("REGISTRY_ROLE_DUPLICATE")
    issuer = next((r for r in rows if type(r) is dict and r.get("anchor_kind") == "ISSUER"), None)
    if issuer is None:
        errors.append("ISSUER_ROLE_MISSING")
    elif ISSUER_NULL_FIELDS and any(issuer.get(k) is not None for k in ISSUER_NULL_FIELDS):
        errors.append("ISSUER_KEY_SPECIFIC_FIELDS_NOT_NULL")
    return sorted(set(errors))


def build_input_no_self_hash_errors(record: object) -> list[str]:
    if type(record) is not dict:
        return ["BUILD_INPUT_NOT_OBJECT"]
    errors = []
    if any(k in record for k in ("build_input_manifest_sha256", "self_sha256", "manifest_self_hash")):
        errors.append("BUILD_INPUT_SELF_HASH_FORBIDDEN")
    if record.get("generated_pin_module_path") != COMPILED_PIN_MODULE:
        errors.append("GENERATED_PIN_MODULE_PATH_NOT_EXACT")
    return errors


def artifact_pin_alias_errors(pins: object) -> list[str]:
    return sorted({"ARTIFACT_PINS_FORBIDDEN_ALIAS:" + k for k in _walk_keys(pins) if k in OLD_ALIAS_KEYS})


def protected_business_input_errors(value: object) -> list[str]:
    if type(value) is not dict:
        return ["PROTECTED_BUSINESS_INPUT_NOT_OBJECT"]
    errors = []
    for key in sorted(set(value) & PROTECTED_CALLER_FORBIDDEN_KEYS):
        errors.append("PROTECTED_INPUT_FORBIDDEN:" + key)
    for key in value:
        lower = str(key).lower()
        if any(token in lower for token in ("raw_key", "secret", "private_path", "callback", "override", "synthetic", "fixture")):
            errors.append("PROTECTED_INPUT_FORBIDDEN_PATTERN:" + str(key))
    if "intent_id" not in value:
        errors.append("PROTECTED_INPUT_MISSING_INTENT_ID")
    return sorted(set(errors))


def journal_state_errors(phase: object, rollback_step: object, consumption_state: object, verifier_visible: object) -> list[str]:
    errors = []
    if phase not in PRE_R1_JOURNAL_PHASES:
        errors.append("JOURNAL_PHASE_UNKNOWN")
    if rollback_step not in PRE_R1_ROLLBACK_STEPS:
        errors.append("JOURNAL_ROLLBACK_STEP_UNKNOWN")
    if consumption_state not in ("PLANNED_BEFORE_CONSUMPTION", "CONSUMPTION_WRITE_PENDING", "CONSUMPTION_AUTHORED"):
        errors.append("CONSUMPTION_STATE_UNKNOWN")
    if verifier_visible is True and consumption_state != "CONSUMPTION_AUTHORED":
        errors.append("VERIFIER_VISIBLE_BEFORE_AUTHORED_CONSUMPTION")
    if phase in PRE_R1_TERMINAL_PHASES and rollback_step not in ("NONE", "ROLLBACK_FACTS_VERIFIED"):
        errors.append("TERMINAL_JOURNAL_WITH_NONTERMINAL_ROLLBACK_FACTS")
    if rollback_step != "NONE" and (consumption_state != "CONSUMPTION_AUTHORED" or verifier_visible is True):
        errors.append("ROLLBACK_REQUIRES_AUTHORED_CONSUMPTION_AND_VERIFIER_ABSENT")
    return sorted(set(errors))


def rollback_allowed(phase: str, consumption_state: str, verifier_visible: bool) -> bool:
    return (
        phase in PRE_R1_JOURNAL_PHASES
        and phase not in PRE_R1_TERMINAL_PHASES
        and consumption_state == "CONSUMPTION_AUTHORED"
        and verifier_visible is False
    )


def abi_boundary_errors(model: object) -> list[str]:
    if type(model) is not dict:
        return ["ABI_BOUNDARY_NOT_OBJECT"]
    errors = []
    loader = model.get("compiled_deployment_loader")
    if type(loader) is not dict:
        errors.append("ZERO_ARG_LOADER_MISSING")
    else:
        if loader.get("name") != ZERO_ARG_LOADER_NAME:
            errors.append("ZERO_ARG_LOADER_NAME_MISMATCH")
        if loader.get("parameters") != []:
            errors.append("ZERO_ARG_LOADER_HAS_PARAMETERS")
        if loader.get("caller_overrides") != []:
            errors.append("ZERO_ARG_LOADER_HAS_CALLER_OVERRIDES")
        if loader.get("compiled_pin_source") != COMPILED_PIN_MODULE:
            errors.append("ZERO_ARG_LOADER_PIN_SOURCE_MISMATCH")
        if loader.get("fallback_to_synthetic") is not False:
            errors.append("ZERO_ARG_LOADER_SYNTHETIC_FALLBACK")
    entries = model.get("protected_entries")
    if type(entries) is not list or not entries:
        errors.append("PROTECTED_ENTRY_SURFACE_EMPTY_OR_INVALID")
    else:
        for index, entry in enumerate(entries):
            if type(entry) is not dict:
                errors.append("PROTECTED_ENTRY_NOT_OBJECT")
                continue
            eid = entry.get("entry_id")
            if type(eid) is not str or not eid or eid.startswith("_") or eid in INTERNAL_PRIMITIVE_EXPORTS:
                errors.append("PROTECTED_ENTRY_INTERNAL_PRIMITIVE:" + str(eid))
            if entry.get("business_inputs_only") is not True:
                errors.append("PROTECTED_ENTRY_NOT_BUSINESS_INPUTS_ONLY:" + str(eid))
            blocked = set(entry.get("caller_inputs", [])) & PROTECTED_CALLER_FORBIDDEN_KEYS
            if blocked:
                errors.append("PROTECTED_ENTRY_CALLER_INJECTION:" + str(eid) + ":" + ",".join(sorted(blocked)))
            if entry.get("internal_primitives_exported") not in ([], None):
                errors.append("PROTECTED_ENTRY_EXPORTS_INTERNAL_PRIMITIVES:" + str(eid))
    if model.get("internal_primitives_exported") not in ([], None):
        errors.append("INTERNAL_PRIMITIVES_EXPORTED")
    closure = model.get("production_import_closure")
    if type(closure) is not list or not closure:
        errors.append("PRODUCTION_IMPORT_CLOSURE_EMPTY_OR_INVALID")
    else:
        for module in closure:
            name = module.get("module", "") if type(module) is dict else str(module)
            lower = name.lower()
            if any(marker in lower for marker in TEST_ONLY_IMPORT_MARKERS):
                errors.append("TEST_OR_FAKE_MODULE_IN_PRODUCTION_IMPORT_CLOSURE:" + name)
            if type(module) is dict and module.get("kind") not in (None, "PRODUCTION"):
                errors.append("NON_PRODUCTION_MODULE_IN_IMPORT_CLOSURE:" + name)
    test_modules = set(model.get("test_only_modules", []))
    closure_names = {
        module.get("module") if type(module) is dict else module for module in (closure or [])
    }
    if test_modules & closure_names:
        errors.append("TEST_ONLY_MODULE_OVERLAPS_PRODUCTION_CLOSURE")
    if model.get("synthetic_provider_in_production") is not False:
        errors.append("SYNTHETIC_PROVIDER_IN_PRODUCTION")
    if model.get("environment_or_cli_override_allowed") is not False:
        errors.append("ENVIRONMENT_OR_CLI_OVERRIDE_ALLOWED")
    if model.get("production_fallback_to_synthetic") is not False:
        errors.append("PRODUCTION_FALLBACK_TO_SYNTHETIC")
    return sorted(set(errors))


def synthetic_safe_b64_errors(record: object) -> list[str]:
    if type(record) is not dict:
        return ["SYNTHETIC_RECORD_NOT_OBJECT"]
    errors = []
    for key, limit in (("nonce_b64url", 12), ("wrapped_dek_b64url", 384), ("tag_b64url", 16)):
        raw = V4.strict_b64url(record.get(key), min_bytes=1)
        if raw is None or len(raw) != limit:
            errors.append("SYNTHETIC_B64URL_SIZE_OR_CANONICAL:" + key)
    return sorted(set(errors))


def is_lower_hex(value: object, length: int) -> bool:
    return type(value) is str and re.fullmatch(r"^[0-9a-f]{%d}$" % length, value) is not None


__all__ = [name for name in globals() if not name.startswith("_")]
