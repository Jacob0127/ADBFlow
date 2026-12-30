"""Independent QA-only TEST_ONLY vectors for the R3 Trusted Backup draft v0.2.

The vectors import only this QA rule oracle and Python's standard library.
They do not import, execute, or modify runtime/CNG/ACL/backup resources.
The architecture resolution matrix is read to verify its metadata and HOLD
condition; no Architecture, candidate, or old v0.1 evidence file is modified.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Callable

from qa.m7_v21 import r3_akey011_v02_oracle as O


RUNTIME_REPO = Path("C:/Users/admin38/orca/workspaces/AdbFlow/adbflow-v22-r2-runtime-6dea")
ITEM256_STATUS = Path("qa/m7_v21/item256_status.json")


class Probe:
    def __init__(self, vector_id: str, title: str) -> None:
        self.vector_id = vector_id
        self.title = title
        self.assertions = 0
        self.observations: list[str] = []

    def require(self, condition: object, message: str) -> None:
        self.assertions += 1
        if not condition:
            raise AssertionError(self.vector_id + ": " + message)

    def eq(self, actual: object, expected: object, message: str) -> None:
        self.require(actual == expected, message + " expected=" + repr(expected) + " actual=" + repr(actual))

    def ne(self, actual: object, unexpected: object, message: str) -> None:
        self.require(actual != unexpected, message + " unexpectedly=" + repr(unexpected))

    def error(self, errors: list[str], token: str) -> None:
        self.require(any(token in item for item in errors), "missing rule error " + token + "; got=" + repr(errors))

    def ok(self, errors: list[str], label: str) -> None:
        self.eq(errors, [], label)

    def note(self, text: str) -> None:
        self.observations.append(text)


def _resign_bundle(fx: dict[str, Any]) -> None:
    """Re-sign only synthetic fixture bytes after a deliberate invariant mutation."""
    receipt = fx["receipt"]
    core = {k: v for k, v in receipt.items() if k != "owner_source_signature_b64url"}
    receipt["owner_source_signature_b64url"] = O.test_sign(
        O.TEST_ONLY_SOURCE_KEY, "adbflow.owner_trusted_backup.receipt.v1", O.canonical_v1_bytes(core)
    )
    fx["receipt_raw"] = O.canonical_v1_bytes(receipt)
    audit = fx["audit_entry"]
    audit["receipt_byte_length"] = len(fx["receipt_raw"])
    audit["receipt_sha256"] = O.sha256_hex(fx["receipt_raw"])
    fx["audit_raw"] = O.canonical_v1_bytes(audit)
    manifest = fx["manifest"]
    manifest["creation_receipt_byte_length"] = len(fx["receipt_raw"])
    manifest["creation_receipt_sha256"] = O.sha256_hex(fx["receipt_raw"])
    manifest["audit_entry_byte_length"] = len(fx["audit_raw"])
    manifest["audit_entry_sha256"] = O.sha256_hex(fx["audit_raw"])
    core = {k: v for k, v in manifest.items() if k != "manifest_signature_b64url"}
    manifest["manifest_signature_b64url"] = O.test_sign(
        O.TEST_ONLY_SOURCE_KEY, "adbflow.owner_trusted_backup.manifest.v1", O.canonical_v1_bytes(core)
    )
    fx["manifest_raw"] = O.canonical_v1_bytes(manifest)


def _writer_request() -> dict[str, Any]:
    return {
        "schema_version": "owner_trusted_backup_writer_request.v1", "contract_id": O.R3_CONTRACT_ID,
        "request_id": "26200000-0000-4000-8000-000000000801",
        "action": "CREATE_OWNER_TRUSTED_BACKUP", "backup_purpose": O.SUBJECT_PRE_R1,
        "backup_fact_id": None, "confirmation": "CONFIRM_OWNER_TRUSTED_BACKUP_CREATE",
    }


def _upgrade_request() -> dict[str, Any]:
    return {
        "schema_version": "pre_r1_key_upgrade_request.v1", "contract_id": O.R3_CONTRACT_ID,
        "request_id": "26200000-0000-4000-8000-000000000802", "action": "PRE_R1_UPGRADE",
        "confirmation": "CONFIRM_PRE_R1_KEY_UPGRADE", "journal_id": None,
        "journal_revision_ref": None, "journal_pin_sha256": None,
    }


def _writer_result(reason: str = "OK") -> dict[str, Any]:
    row = {key: None for key in O.WRITER_RESULT_FIELDS}
    state, exit_code, verified = "COMPLETED", 0, True
    if reason != "OK":
        state, exit_code, verified = O.REASON_MAP[reason] if reason in O.REASON_MAP else ("FAIL", 30, None)
    row.update({
        "schema_version": "owner_trusted_backup_writer_result.v1", "contract_id": O.R3_CONTRACT_ID,
        "request_id": "26200000-0000-4000-8000-000000000801",
        "action": "CREATE_OWNER_TRUSTED_BACKUP", "result_state": state, "reason_code": reason,
        "exit_code": exit_code, "write_dispatched": reason == "OK", "observed_transition": reason == "OK",
        "durability_observation_verified": reason == "OK", "created_new": reason == "OK",
        "verified_existing": False, "never_public": True,
    })
    return row


def _upgrade_result(reason: str = "OK") -> dict[str, Any]:
    row = {key: None for key in O.UPGRADE_RESULT_FIELDS}
    state, exit_code = ("COMPLETED", 0) if reason == "OK" else (
        ("ROLLED_BACK", 0) if reason == "ROLLBACK_OK" else (O.REASON_MAP.get(reason, ("FAIL", 30, None))[0], O.REASON_MAP.get(reason, ("FAIL", 30, None))[1])
    )
    row.update({
        "schema_version": "pre_r1_key_upgrade_result.v1", "contract_id": O.R3_CONTRACT_ID,
        "request_id": "26200000-0000-4000-8000-000000000802", "action": "PRE_R1_UPGRADE",
        "result_state": state, "reason_code": reason, "exit_code": exit_code,
        "verified": True if reason == "OK" else (None if reason == "ROLLBACK_OK" else O.REASON_MAP.get(reason, (0, "", None))[2]),
        "verified_scope": "KEY_VERIFIER" if reason == "OK" else "NONE", "write_dispatched": reason == "OK",
        "observed_transition": reason == "OK", "key_material_changed": False,
        "verifier_published": reason == "OK", "recovery_required": reason == "RECOVERY_REQUIRED",
        "idempotent_replay": False, "never_public": True,
    })
    return row


def v01_pre_r1_p1_bundle(p: Probe) -> None:
    fx = O.make_v02_test_only_fixture(purpose=O.PURPOSE_PRE_R1_MANIFEST, profile=O.PROFILE_P1)
    p.ok(O.validate_test_only_marker(fx), "fixture is TEST_ONLY")
    p.ok(O.validate_registry_v02(fx), "registry")
    p.ok(O.validate_manifest_v02(fx), "manifest")
    p.ok(O.validate_payload_receipt_audit(fx), "payload/receipt/audit")
    p.ok(O.validate_pin_v02(fx), "pin")
    p.require("manifest_digest_input" not in fx["manifest"], "no self-hash field")
    p.ok(O.validate_pin_v02(fx), "external pin hash is not a pin field")
    core = {k: v for k, v in fx["manifest"].items() if k != "manifest_signature_b64url"}
    sig = fx["manifest"]["manifest_signature_b64url"]
    p.require(O.test_verify(O.TEST_ONLY_SOURCE_KEY, "adbflow.owner_trusted_backup.manifest.v1", O.canonical_v1_bytes(core), sig), "single signature core")
    p.require(sig in fx["manifest_raw"].decode("utf-8"), "stored raw includes signature")
    p.require(O.b64url_encode(fx["k_raw"]) not in fx["manifest_raw"].decode("utf-8"), "manifest does not disclose raw K")
    m = copy.deepcopy(fx["manifest"]); m["manifest_digest_input"] = "FORBIDDEN"
    p.error(O.validate_manifest_v02({**fx, "manifest": m}), "MANIFEST_SELF_HASH_FIELD_FORBIDDEN")
    m = copy.deepcopy(fx["manifest"]); m["manifest_signature_b64url"] = ""
    p.error(O.validate_manifest_v02({**fx, "manifest": m}), "MANIFEST_SIGNATURE_CORE_INVALID")
    payload = copy.deepcopy(fx["logical_payload"]); payload["legacy_raw_b64url"] = "YQ"
    p.error(O.validate_payload_receipt_audit({**fx, "logical_payload": payload}), "PAYLOAD_CLOSED_ONE_OF_INVALID")
    p.note("Synthetic HMAC signature parity is PASS; real CNG/ECDSA-P256 DER is NOT_RUN/UNVERIFIED.")


def v02_legacy_p0_bundle(p: Probe) -> None:
    fx = O.make_v02_test_only_fixture(purpose=O.PURPOSE_LEGACY, profile=O.PROFILE_P0)
    for validator in (O.validate_registry_v02, O.validate_manifest_v02, O.validate_payload_receipt_audit, O.validate_pin_v02):
        p.ok(validator(fx), validator.__name__)
    p.eq(fx["stored_raw"], fx["logical_raw"], "P0 stores logical raw without synthetic wrapped form")
    p.require("legacy_raw_b64url" in fx["logical_payload"], "legacy payload branch")
    p.require("key_material_b64url" not in fx["logical_payload"], "legacy raw is not PRE_R1 key payload")
    payload = copy.deepcopy(fx["logical_payload"]); payload["key_material_b64url"] = O.b64url_encode(fx["k_raw"])
    p.error(O.validate_payload_receipt_audit({**fx, "logical_payload": payload}), "PAYLOAD_CLOSED_ONE_OF_INVALID")
    manifest = copy.deepcopy(fx["manifest"]); manifest["backup_purpose"] = O.PURPOSE_PRE_R1_MANIFEST
    p.error(O.validate_manifest_v02({**fx, "manifest": manifest}), "MANIFEST_PURPOSE_SUBJECT_MAPPING_INVALID")
    p.note("P0 synthetic parity PASS; real Owner ACL/medium custody is NOT_RUN/UNVERIFIED.")


def v03_owner_registry_formulas(p: Probe) -> None:
    fx = O.make_v02_test_only_fixture()
    issuer, source = fx["registry"]["entries"]
    p.eq(fx["registry"]["source_binding_digest"], O.registry_source_binding_digest(fx["registry"]), "registry binding formula")
    p.eq(issuer["anchor_binding_digest"], O.issuer_anchor_binding_digest(issuer), "issuer anchor formula")
    p.eq(source["anchor_binding_digest"], O.backup_source_anchor_binding_digest(source), "source anchor formula")
    p.ne(issuer["anchor_id"], source["anchor_id"], "issuer/source anchors distinct")
    p.ne(fx["ids"]["owner_source_key_id"], O.test_key_id(O.TEST_ONLY_ADMIN_KEY), "source/admin keys distinct")
    bad = copy.deepcopy(fx); bad["registry"]["entries"][0]["owner_source_key_id"] = fx["ids"]["owner_source_key_id"]
    p.error(O.validate_registry_v02(bad), "V02_REGISTRY_ISSUER_HAS_BACKUP_SOURCE_FIELDS")
    dup = copy.deepcopy(fx); reg = dup["registry"]
    extra = copy.deepcopy(reg["entries"][1]); extra["anchor_id"] = "26200000-0000-4000-8000-000000000205"
    extra["anchor_binding_digest"] = O.backup_source_anchor_binding_digest(extra); reg["entries"].append(extra)
    reg["source_binding_digest"] = O.registry_source_binding_digest(reg); dup["registry_raw"] = O.canonical_v1_bytes(reg)
    p.error(O.validate_registry_v02(dup), "V02_REGISTRY_DUPLICATE_ACTIVE_ROLE_SOURCE_KIND")
    zero = copy.deepcopy(fx); reg = zero["registry"]; reg["entries"][1]["owner_source_key_id"] = "0" * 64
    reg["source_binding_digest"] = O.registry_source_binding_digest(reg); zero["registry_raw"] = O.canonical_v1_bytes(reg)
    p.error(O.validate_registry_v02(zero), "V02_REGISTRY_BACKUP_SOURCE_KEY_MEMBERSHIP_INVALID")
    out = copy.deepcopy(fx); out["registry"]["entries"][1]["active_until"] = "2026-12-29T00:00:00.000000Z"
    out["registry"]["source_binding_digest"] = O.registry_source_binding_digest(out["registry"])
    out["registry_raw"] = O.canonical_v1_bytes(out["registry"])
    p.error(O.validate_registry_v02(out), "V02_REGISTRY_ACTIVE_ENTRY_OUTSIDE_WINDOW")
    p.note("Registry/key-membership PASS is synthetic rule parity; actual dedicated Owner CNG key/ACL/custody is NOT_RUN.")


def v04_time_mode_and_writer(p: Probe) -> None:
    times = list(map(O.utc_micro, (O.T_SOURCE_SNAPSHOT, O.T_PAYLOAD_WRITE, O.T_RECEIPT, O.T_MANIFEST, O.T_PREPARED, O.T_NOW)))
    p.require(times[0] <= times[1] <= times[2] <= times[3] < times[4] <= times[5], "strict zero-skew cutoff order")
    for bad in ("2026-12-30T09:00:00Z", "2026-12-30T09:00:00.000000+00:00", "2026-12-30T09:00:00.00000Z"):
        try:
            O.utc_micro(bad); raise AssertionError("noncanonical time accepted")
        except ValueError:
            p.require(True, "noncanonical UTC rejected")
    fx = O.make_v02_test_only_fixture(); fx["journal_prepared_at"] = O.T_MANIFEST
    p.error(O.validate_payload_receipt_audit(fx), "V02_ZERO_SKEW_SOURCE_CUTOFF_ORDERING_VIOLATION")
    p.ok(O.validate_owner_mode(O.OWNER_TRUSTED_BACKUP_MODE), "Owner-only mode")
    for mode in sorted(O.FORBIDDEN_V02_MODES):
        p.error(O.validate_owner_mode(mode), "MODE_NOT_ALLOWED")
    p.ok(O.validate_writer_request_v02(_writer_request()), "writer request closed")
    p.ok(O.validate_upgrade_request_v02(_upgrade_request()), "upgrade request closed")
    bad = _writer_request(); bad.pop("confirmation")
    p.error(O.validate_writer_request_v02(bad), "EXACT_CONFIRMATION_REQUIRED")
    bad = _writer_request(); bad["raw_k"] = "caller-controlled"
    p.error(O.validate_writer_request_v02(bad), "CALLER_FORBIDDEN_FIELD:raw_k")
    bad = _upgrade_request(); bad["raw_k"] = "caller-controlled"
    p.error(O.validate_upgrade_request_v02(bad), "CALLER_FORBIDDEN_FIELD:raw_k")
    p.note("Independent Owner-source ceremony and upgrade zero-write are rule-model only; real writer/source cutoff NOT_RUN.")


def v05_durability_receipt_audit(p: Probe) -> None:
    fx = O.make_v02_test_only_fixture(); receipt = fx["receipt"]
    p.ok(O.validate_payload_receipt_audit(fx), "receipt/audit")
    core = {k: v for k, v in receipt.items() if k != "owner_source_signature_b64url"}
    p.require(O.test_verify(O.TEST_ONLY_SOURCE_KEY, "adbflow.owner_trusted_backup.receipt.v1", O.canonical_v1_bytes(core), receipt["owner_source_signature_b64url"]), "receipt signature core")
    p.eq(fx["manifest"]["creation_receipt_sha256"], O.sha256_hex(fx["receipt_raw"]), "manifest pins receipt raw")
    p.eq(fx["manifest"]["audit_entry_sha256"], O.sha256_hex(fx["audit_raw"]), "manifest pins audit raw")
    bad = copy.deepcopy(fx); bad["receipt"]["owner_source_signature_b64url"] = ""
    p.error(O.validate_payload_receipt_audit(bad), "RECEIPT_SIGNATURE_CORE_INVALID")
    bad = copy.deepcopy(fx); bad["audit_entry"]["extra"] = "x"
    p.error(O.validate_payload_receipt_audit(bad), "AUDIT_ENTRY_CLOSED_SCHEMA_INVALID")
    false_fsync = O.make_v02_test_only_fixture()
    false_fsync["receipt"]["durability_observation"]["payload_file_fsync_observed"] = False
    false_fsync["receipt"]["durability_observation"]["directory_metadata_flush_observed"] = False
    _resign_bundle(false_fsync)
    p.ok(O.validate_payload_receipt_audit(false_fsync), "synthetic resealed false fsync/flush booleans reveal unresolved acceptance semantics")
    malformed = "r3backup:26200000-0000-4000-8000-00000000000-:stored-payload"
    p.require(O.V02_ROLE_TOKEN_GRAMMAR.fullmatch(malformed) is not None, "v0.2 loose regex admits malformed UUID")
    p.require(O.STRICT_ROLE_TOKEN_GRAMMAR.fullmatch(malformed) is None, "strict UUIDv4 rejects malformed UUID")
    p.note("Static durability/reopen parity only; fsync=false acceptance is an exact draft gap. Real Windows ACL/custody/durable medium NOT_RUN.")


def v06_compiled_pin_identity(p: Probe) -> None:
    fx = O.make_v02_test_only_fixture(); p.ok(O.validate_pin_v02(fx), "compiled pin")
    p.ok(O.validate_pin_v02(O.make_v02_test_only_fixture(profile=O.PROFILE_P0)), "P0 conditional pin")
    p.require("pin_sha256" not in fx["pin_core"], "pin_sha256 is external")
    p.eq(fx["pin_sha256"], O.sha256_hex(O.canonical_v1_bytes(fx["pin_core"])), "external pin hash formula")
    full = [
        {"relative_path": "adbflow/__init__.py", "sha256": O.sha256_hex(b"TEST_ONLY_INIT")},
        {"relative_path": "adbflow/_owner_trusted_backup_pin_generated.py", "sha256": O.sha256_hex(b"PIN")},
        {"relative_path": "adbflow-2.3.dist-info/RECORD", "sha256": O.sha256_hex(b"RECORD")},
        {"relative_path": "adbflow/runtime_core.py", "sha256": O.sha256_hex(b"TEST_ONLY_RUNTIME_CORE")},
    ]
    filtered = [row for row in full if row["relative_path"] not in {"adbflow/_owner_trusted_backup_pin_generated.py", "adbflow-2.3.dist-info/RECORD"}]
    p.eq(fx["pin_core"]["build_code_identity"], O.build_code_identity(filtered), "pin pins filtered production inventory")
    changed_pin = copy.deepcopy(full); changed_pin[1]["sha256"] = O.sha256_hex(b"NEW_PIN")
    p.eq(O.build_code_identity([x for x in changed_pin if "generated" not in x["relative_path"] and not x["relative_path"].endswith("/RECORD")]), fx["pin_core"]["build_code_identity"], "generated pin excluded from code identity")
    p.ne(O.build_code_identity(filtered), O.build_code_identity(full), "unfiltered inventory would create dependency on generated pin/RECORD")
    bad = copy.deepcopy(fx); bad["pin_core"]["pin_sha256"] = bad["pin_sha256"]
    p.error(O.validate_pin_v02(bad), "V02_PIN_CORE_CLOSED_SCHEMA_INVALID")
    bad = copy.deepcopy(fx); bad["pin_core"]["allowed_purposes"] = [O.PURPOSE_LEGACY]
    p.error(O.validate_pin_v02(bad), "NOT_EXACT_ORDERED_FULL_SET")
    bad = copy.deepcopy(fx); bad["pin_core"]["config_root"] = "caller/path"
    p.error(O.validate_pin_v02(bad), "V02_PIN_CORE_CLOSED_SCHEMA_INVALID")
    bad = copy.deepcopy(fx); bad["pin_core"]["build_code_identity"] = "0" * 64
    p.error(O.validate_pin_v02(bad), "V02_PIN_BUILD_CODE_IDENTITY_FORMULA_MISMATCH")
    p.note("Exact generated-module path and build_input_manifest_sha256 schema/formula remain a v0.3 gap; loader real build/override NOT_RUN.")


def v07_auth_proof_consumption(p: Probe) -> None:
    fx = O.make_v02_test_only_fixture(); synth = O.make_synthetic_auth_and_proof(fx)
    p.ok(O.validate_authorization_v02(fx, synth["auth"]), "authorization")
    p.ok(O.validate_proof_v02(fx, synth), "proof")
    p.require(not (set(synth["proof"]) & O.PROOF_SIGNATURE_FORBIDDEN), "proof has no optional signature")
    p.ne(synth["proof"]["authorization_evidence_record_sha256"], synth["proof"]["authorization_decision_token_sha256"], "record SHA and decision token split")
    bad = copy.deepcopy(synth["auth"]); bad["authorization_evidence_sha256"] = "a" * 64
    p.error(O.validate_authorization_v02(fx, bad), "OLD_ALIAS_FORBIDDEN")
    bad = copy.deepcopy(synth); bad["proof"]["proof_signature"] = "forbidden"
    p.error(O.validate_proof_v02(fx, bad), "OPTIONAL_SIGNATURE_FIELD_INVALID")
    bad = copy.deepcopy(synth); bad["proof"]["authorization_decision_token_sha256"] = bad["proof"]["authorization_evidence_record_sha256"]
    p.error(O.validate_proof_v02(fx, bad), "MUST_SPLIT")
    bad = copy.deepcopy(synth); bad["proof"]["owner_source_binding_digest"] = "b" * 64
    p.error(O.validate_proof_v02(fx, bad), "V02_PROOF_PIN_MISMATCH:owner_source_binding_digest")
    record = O.make_consumption_v02(fx, synth["proof"], "26200000-0000-4000-8000-000000000901")
    p.ok(O.validate_consumption_v02(fx, record), "consumption")
    p.eq(O.TestOnlyConsumptionLedgerV02.path(record["subject_id"]), "auth/trust-consumption/" + record["subject_id"] + ".json", "fixed subject path")
    ledger = O.TestOnlyConsumptionLedgerV02(); p.eq(ledger.consume(record)["status"], "CREATED", "first consumption")
    p.eq(ledger.consume(record)["status"], "IDEMPOTENT_REPLAY", "same journal exact replay")
    other = copy.deepcopy(record); other["journal_id"] = "26200000-0000-4000-8000-000000000902"
    p.eq(ledger.consume(other)["reason"], "CROSS_JOURNAL_REPLAY_REJECTED", "cross-journal replay rejected")
    rollback = copy.deepcopy(record); rollback["rollback_releases_consumption"] = True
    p.error(O.validate_consumption_v02(fx, rollback), "NO_RELEASE_BOUNDARY_INVALID")
    p.note("Protected authorizations are rule-model parity; actual Owner issuer runtime and durable ledger write NOT_RUN.")


def v08_pre_r1_state_and_results(p: Probe) -> None:
    p.ok(O.validate_state_constants_v02(), "state constants")
    p.eq(len(O.PRE_R1_PHASES_11), 11, "11 pre-r1 phases")
    p.eq(len(O.PRE_R1_FORWARD_9), 9, "9 forward phases")
    p.eq(len(O.PRE_R1_ROLLBACK_STEPS_4), 4, "4 rollback steps")
    p.eq(len(O.RAW_OUTPUT_ROLES_4), 4, "4 raw output roles")
    for phase in O.PRE_R1_PHASES_11:
        p.require(O.pre_r1_present_roles(phase, "old") is not None and O.pre_r1_consumption_state(phase) is not None, "phase table covers " + phase)
    for phase in ("COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED", "ROLLED_BACK"):
        p.require(not O.pre_r1_rollback_allowed(phase, consumption_state="CONSUMPTION_AUTHORED", verifier_present=False, temp_present=False)["allowed"], "terminal/committed phase rollback rejected")
    for phase in ("PREPARED_ACL_ENFORCED", "PROOF_WRITE_PENDING", "PROOF_VERIFIED", "CONSUMPTION_WRITE_PENDING", "ROLLBACK_REQUIRED"):
        p.require(not O.pre_r1_rollback_allowed(phase, consumption_state="CONSUMPTION_AUTHORED", verifier_present=False, temp_present=False)["allowed"], "pre-authored phase rollback rejected")
    for phase in ("CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING"):
        allowed = O.pre_r1_rollback_allowed(phase, consumption_state="CONSUMPTION_AUTHORED", verifier_present=False, temp_present=False)
        p.require(allowed["allowed"] and allowed["consumption_released"] is False, "authored precommit rollback retains consumption")
        p.require(not O.pre_r1_rollback_allowed(phase, consumption_state="CONSUMPTION_AUTHORED", verifier_present=True, temp_present=False)["allowed"], "verifier prevents rollback")
        p.require(not O.pre_r1_rollback_allowed(phase, consumption_state="CONSUMPTION_AUTHORED", verifier_present=False, temp_present=True)["allowed"], "temp prevents rollback")
    p.ok(O.validate_result_v02(_writer_result(), "writer"), "writer result closed")
    p.ok(O.validate_result_v02(_upgrade_result(), "upgrade"), "upgrade result closed")
    p.ok(O.validate_result_v02(_upgrade_result("ROLLBACK_OK"), "upgrade"), "upgrade rollback result closed")
    bad = _writer_result(); bad["status"] = "PASS"
    p.error(O.validate_result_v02(bad, "writer"), "CLOSED_SCHEMA_INVALID")
    bad = _upgrade_result(); bad["key_material_changed"] = True
    p.error(O.validate_result_v02(bad, "upgrade"), "KEY_MATERIAL_MUTATION_INVALID")
    p.note("Closed state/result vectors PASS as rules; journaled protected upgrade is not executed.")


def _git_show(path: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(RUNTIME_REPO), "show", O.AUTHORITY_FREEZE["commit"] + ":" + path])


def v09_migration_crosswalk_and_state(p: Probe) -> None:
    raw = _git_show("src/adbflow/contract_v2.schema.json"); schema = json.loads(raw)
    defs = schema["$defs"]
    required = defs["migration_backup_evidence"]["required"]
    p.eq(len(required), 32, "6dea migration_backup_evidence has 32 required fields")
    p.eq(required[10], "authorization_evidence_sha256", "frozen 6dea historical alias")
    crosswalk = list(required); crosswalk[10] = "authorization_evidence_record_sha256"
    p.eq(O.MIGRATION_BACKUP_EVIDENCE_32, crosswalk, "v0.2 crosswalk preserves 31 fields and renames auth raw hash field")
    p.ok(O.validate_crosswalk_model_v02(), "r3 additions and no old alias in new record")
    p.require("authorization_evidence_sha256" not in O.R3_MIGRATION_ADDITIONS, "old alias not reused in r3 additions")
    p.eq(tuple(defs["legacy_migration_journal"]["properties"]["phase"]["enum"]), O.MIGRATION_PHASES_13, "13-phase 6dea baseline")
    p.eq(tuple(defs["legacy_migration_journal"]["properties"]["rollback_step"]["enum"]), O.MIGRATION_ROLLBACK_STEPS_11, "11 rollback steps 6dea baseline")
    p.eq(tuple(defs["raw_output_pin"]["properties"]["output_role"]["enum"]), O.FROZEN_6DEA_RAW_OUTPUT_ROLES_24, "24 raw-output roles 6dea baseline")
    p.eq(len(O.MIGRATION_FORWARD_11), 11, "11 forward migration phases")
    p.eq(len(O.MIGRATION_ROLLBACK_ROLES_6), 6, "6 rollback roles")
    p.eq(O.MIGRATION_ROLLBACK_STEPS_11[1:][-1], "ROLLBACK_FACTS_VERIFIED", "10 ordered steps end with facts verified")
    fx = O.make_v02_test_only_fixture(); synth = O.make_synthetic_auth_and_proof(fx)
    proof_consumption = O.make_consumption_v02(fx, synth["proof"], "26200000-0000-4000-8000-000000000901")
    bad = copy.deepcopy(proof_consumption); bad["subject_kind"] = "MIGRATION_BACKUP_EVIDENCE"
    p.error(O.validate_consumption_v02(fx, bad), "SUBJECT_DIGEST_OPERATION_COMBO_INVALID")
    draft = Path(O.DRAFT_V02_PATH).read_text(encoding="utf-8")
    for phrase in ("write_dispatched=false", "updated_at=源created_at", "dispatched不退回armed", "ACTIVE_SWITCHED terminal禁止rollback/reopen"):
        p.require(phrase in draft, "armed/dispatched/terminal text present: " + phrase)
    p.note("Frozen 6dea blob d6339e03... read-only comparison PASS; migration runtime/journal regression is NOT_RUN.")


def v10_abi_boundary_and_owner_policy(p: Probe) -> None:
    fx = O.make_v02_test_only_fixture()
    forbidden = ("raw_k", "backup_path", "callback", "env", "expected_digest", "proof_signature")
    for token in forbidden:
        req = _writer_request(); req[token] = "forbidden"
        p.error(O.validate_writer_request_v02(req), "CALLER_FORBIDDEN_FIELD")
    p.eq(fx["owner_policy"]["selection"], "OWNER_SELECTED_A_ITEM263_E2690", "Owner later A policy input recorded")
    p.require(fx["owner_policy"]["is_v02_normative"] is False and fx["owner_policy"]["v03_incorporation_required"] is True, "policy input is not v0.2 norm")
    for gap_field in ("independent_admin_key_id", "copy_count", "retention_until", "offline_recovery_approval_id"):
        p.require(gap_field not in O.MANIFEST_COMMON_FIELDS and gap_field not in O.PIN_CORE_FIELDS, "Owner selected A requires new v0.3 field: " + gap_field)
    p.note("ABI/leak and TEST_ONLY Owner policy vectors are not runtime/A74 PASS; real key/profile/resource remains NOT_RUN.")


def v11_governance_matrix_and_item256(p: Probe) -> None:
    matrix_raw = Path(O.RESOLUTION_PATH).read_bytes(); matrix = O.strict_json(matrix_raw)
    p.eq(len(matrix_raw), O.RESOLUTION_ACTUAL_BYTES, "actual resolution matrix bytes")
    p.eq(O.sha256_hex(matrix_raw), O.RESOLUTION_SHA256, "resolution matrix SHA matches publication hash")
    p.ne(len(matrix_raw), O.RESOLUTION_REQUESTED_BYTES, "matrix byte declaration mismatch triggers QA_HOLD")
    ids = [row["id"] for row in matrix["resolutions"]]
    p.eq(len(ids), 45, "45 ambiguity IDs")
    p.eq(len(set(ids)), 45, "ambiguity IDs unique")
    p.eq(sorted(ids), sorted({f"Q-R3-TB-{c:03d}-{i:02d}" for c, count in {1:2,2:2,3:4,4:3,5:3,6:3,7:3,8:3,9:3,10:3,11:3,12:3,13:4,14:3,15:2,16:1}.items() for i in range(1, count + 1)}), "complete ambiguity ID set")
    counts = {status: sum(row["status"] == status for row in matrix["resolutions"]) for status in sorted({row["status"] for row in matrix["resolutions"]})}
    p.eq(counts, {"OPEN_OWNER_DECISION": 5, "CONDITIONAL_SCHEMA_OWNER_CHOICE_OPEN": 2, "RESOLVED_IN_DRAFT_V0.2": 38}, "matrix claimed status counts")
    status = json.loads(ITEM256_STATUS.read_text(encoding="utf-8"))
    current = status["current_counts"]
    p.eq(current["A74"]["PASS"], 0, "A74 PASS zero")
    p.eq(current["A74"]["NOT_RUN"], 74, "A74 74 NOT_RUN")
    p.eq(current["A74"]["executed"], 0, "A74 executed zero")
    p.eq(current["B14"]["status"], "DEFERRED_BY_OWNER/NOT_RUN", "B14 deferred")
    p.eq(current["C5"]["status"], "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED", "C5 blocked/not run")
    p.eq(current["total"]["PASS"], 0, "total PASS zero")
    p.eq(current["total"]["NOT_RUN"], 88, "total NOT_RUN")
    p.eq(current["total"]["BLOCKED"], 5, "total BLOCKED")
    p.eq(O.AUTHORITY_FREEZE["commit"], "6dea75f225b86252130b02be914828727a85187a", "authoritative corrected commit unchanged")
    p.eq(O.AUTHORITY_FREEZE["tree"], "51632f327fa57d524b8c77ea8644e310954906c1", "corrected freeze tree unchanged")
    p.note("Item258/v0.2 oracle parity is not runtime/A74 PASS; Owner Item256 limitation and 6dea freeze unchanged; no real key/profile/resource used.")


VECTOR_SPECS: list[dict[str, Any]] = [
    {"id": "V02-QA-001", "group": 1, "clauses": ["R3-TB-003", "R3-TB-004", "R3-TB-005"], "title": "PRE_R1 P1 closed bundle and signature core", "fn": v01_pre_r1_p1_bundle, "scope": "SYNTHETIC_SCHEMA_SIGNATURE_PARITY"},
    {"id": "V02-QA-002", "group": 1, "clauses": ["R3-TB-003", "R3-TB-004", "R3-TB-011"], "title": "LEGACY P0 closed bundle and non-interchangeability", "fn": v02_legacy_p0_bundle, "scope": "SYNTHETIC_SCHEMA_PARITY"},
    {"id": "V02-QA-003", "group": 2, "clauses": ["R3-TB-001", "R3-TB-005", "R3-TB-010"], "title": "Owner identity/source/registry formulas, key membership and role separation", "fn": v03_owner_registry_formulas, "scope": "SYNTHETIC_RULE_PARITY_NO_REAL_KEYS"},
    {"id": "V02-QA-004", "group": 3, "clauses": ["R3-TB-001", "R3-TB-002", "R3-TB-007", "R3-TB-008"], "title": "Owner-only mode, canonical cutoff, independent writer and closed requests", "fn": v04_time_mode_and_writer, "scope": "RULE_PARITY_REAL_OS_NOT_RUN"},
    {"id": "V02-QA-005", "group": 4, "clauses": ["R3-TB-002", "R3-TB-004", "R3-TB-013"], "title": "Receipt/audit/durability observations, role grammar and custody gaps", "fn": v05_durability_receipt_audit, "scope": "RULE_PARITY_WITH_OPEN_DURABILITY_GAP"},
    {"id": "V02-QA-006", "group": 5, "clauses": ["R3-TB-006", "R3-TB-013"], "title": "External pin hash, exclude-self build identity, P0/P1 and override rejection", "fn": v06_compiled_pin_identity, "scope": "RULE_PARITY_WITH_BUILD_BOUNDARY_GAP"},
    {"id": "V02-QA-007", "group": 6, "clauses": ["R3-TB-005", "R3-TB-009", "R3-TB-010", "R3-TB-014"], "title": "No proof signature, auth hash split, protected proof pins and monotonic consumption", "fn": v07_auth_proof_consumption, "scope": "RULE_PARITY_REAL_ISSUER_NOT_RUN"},
    {"id": "V02-QA-008", "group": 7, "clauses": ["R3-TB-008", "R3-TB-009", "R3-TB-010", "R3-TB-012"], "title": "Pre-r1 11 phases, four output roles, rollback guards and closed results", "fn": v08_pre_r1_state_and_results, "scope": "RULE_PARITY_REAL_JOURNAL_NOT_RUN"},
    {"id": "V02-QA-009", "group": 8, "clauses": ["R3-TB-011", "R3-TB-014"], "title": "Frozen 6dea 32-field crosswalk, 13 phases, 11 rollback steps, six roles and armed/dispatched", "fn": v09_migration_crosswalk_and_state, "scope": "READONLY_6DEA_COMPARISON_AND_RULE_PARITY"},
    {"id": "V02-QA-010", "group": 9, "clauses": ["R3-TB-001", "R3-TB-003", "R3-TB-006", "R3-TB-008", "R3-TB-012", "R3-TB-013", "R3-TB-014"], "title": "ABI injection/leak boundary and Owner Item263 e2690 A policy-input scope", "fn": v10_abi_boundary_and_owner_policy, "scope": "BOUNDARY_POLICY_PARITY_NOT_RUNTIME_PASS"},
    {"id": "V02-QA-011", "group": 10, "clauses": ["R3-TB-015", "R3-TB-016"], "title": "45-ID metadata HOLD, Item256 counts, 6dea-unchanged regression boundary and coverage meta-check", "fn": v11_governance_matrix_and_item256, "scope": "GOVERNANCE_AND_COVERAGE_NOT_RUNTIME_PASS"},
]


def run_vectors() -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for spec in VECTOR_SPECS:
        probe = Probe(spec["id"], spec["title"])
        try:
            spec["fn"](probe)
        except Exception as exc:
            results.append({
                "vector_id": spec["id"], "group": spec["group"], "clauses": spec["clauses"],
                "title": spec["title"], "scope": spec["scope"], "status": "FAIL",
                "expected": "EXPECTED_QA_RULE_OUTCOME_OBSERVED", "actual": type(exc).__name__ + ":" + str(exc),
                "expected_rc": 0, "actual_rc": 1, "assertions": probe.assertions,
                "observations": probe.observations,
            })
        else:
            results.append({
                "vector_id": spec["id"], "group": spec["group"], "clauses": spec["clauses"],
                "title": spec["title"], "scope": spec["scope"], "status": "PASS",
                "expected": "EXPECTED_QA_RULE_OUTCOME_OBSERVED", "actual": "QA_RULE_PARITY_ONLY_NOT_RUNTIME_PASS",
                "expected_rc": 0, "actual_rc": 0, "assertions": probe.assertions,
                "observations": probe.observations,
            })
    passed = sum(row["status"] == "PASS" for row in results)
    matrix_raw = Path(O.RESOLUTION_PATH).read_bytes()
    return {
        "kind": "QA_M7_V21_ITEM262_R3_AKY011_V02_VECTORS",
        "schema_version": "1.0", "scope": "HARNESS_SELF_TEST",
        "recorded_date": "2026-12-30",
        "fixture_scope": "TEST_ONLY_STDLIB_SYNTHETIC_HMAC_PARITY_NO_REAL_KEYS_RESOURCES_RUNTIME",
        "draft": {
            "draft_id": O.DRAFT_V02_ID, "status": O.DRAFT_V02_STATUS,
            "path": O.DRAFT_V02_PATH, "bytes": O.DRAFT_V02_BYTES, "sha256": O.DRAFT_V02_SHA256,
            "is_normative": False, "frozen": False, "implemented": False,
        },
        "input_metadata": {
            "resolution_path": O.RESOLUTION_PATH, "resolution_actual_bytes": len(matrix_raw),
            "resolution_requested_bytes": O.RESOLUTION_REQUESTED_BYTES,
            "resolution_sha256": O.sha256_hex(matrix_raw), "requested_sha256_matches": O.sha256_hex(matrix_raw) == O.RESOLUTION_SHA256,
            "qa_input_status": "QA_HOLD_RESOLUTION_MATRIX_BYTE_MISMATCH",
            "owner_brief_path": O.OWNER_BRIEF_PATH, "owner_brief_bytes": O.OWNER_BRIEF_BYTES,
            "owner_brief_sha256": O.OWNER_BRIEF_SHA256,
        },
        "owner_policy_input": O.OWNER_POLICY,
        "authoritative_freeze": O.AUTHORITY_FREEZE,
        "frozen_6dea_schema_blob": "d6339e03b3790f1d02fcebb362e4fd15ec14244a",
        "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results), "assertions": sum(r["assertions"] for r in results), "groups": sum(any(row["group"] == group for row in results) for group in range(1, 11))},
        "groups": {str(group): sum(row["group"] == group for row in results) for group in range(1, 11)},
        "normative_boundary": {
            "draft_ratified": False, "revision_frozen": False, "runtime_implementation_authorized": False,
            "production_crypto_or_cng_verified": False, "production_acl_or_custody_verified": False,
            "production_durability_verified": False, "runtime_executed": False,
            "real_owner_key_used": False, "real_qa_sid_used": False, "production_enrolled": False,
            "a74": {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0, "executed": 0, "status": "NOT_RUN_UNVERIFIED"},
            "b14": {"status": "DEFERRED_BY_OWNER/NOT_RUN", "seams": False, "executed": 0},
            "c5": {"status": "BLOCKED_RESOURCE_UNAVAILABLE_NOT_RUN", "executed": 0},
            "total_93": {"PASS": 0, "NOT_RUN": 88, "BLOCKED": 5},
            "formal_independent_qa_signoff": "PENDING_NOT_SIGNED",
        },
        "real_resource_vectors": "NOT_RUN/UNVERIFIED",
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QA-only R3 Trusted Backup v0.2 vectors")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    report = run_vectors()
    rc = 0 if report["counts"]["FAIL"] == 0 else 1
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        target = Path(args.output); target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered, encoding="utf-8", newline="\n")
    print(json.dumps({"kind": report["kind"], "counts": report["counts"], "qa_input_status": report["input_metadata"]["qa_input_status"], "exit_code": rc}, ensure_ascii=False, sort_keys=True))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
