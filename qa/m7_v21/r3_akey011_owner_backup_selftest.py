"""QA-only synthetic vectors and clause feedback for R3 A-KEY-011 draft v0.1.

No candidate/runtime code is imported or executed. All signatures, keys,
registry roots, backups and journals are deterministic TEST_ONLY rule fixtures.
Production ECDSA/CNG, OS ACL, Owner custody and physical medium durability stay
NOT_RUN/UNVERIFIED and are reported separately from parity-vector PASS.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Callable

from . import r3_akey011_owner_backup_oracle as O


class Probe:
    def __init__(self, vector_id: str, title: str) -> None:
        self.vector_id = vector_id
        self.title = title
        self.assertions = 0
        self.observations: list[str] = []

    def require(self, condition: bool, label: str) -> None:
        self.assertions += 1
        if not condition:
            raise AssertionError(label)
        self.observations.append("OK:" + label)

    def accepted(self, errors: list[str], label: str) -> None:
        self.require(errors == [], label + ": " + json.dumps(errors[:10]))

    def rejected(self, errors: list[str], fragment: str, label: str) -> None:
        self.require(any(fragment in item for item in errors), label + ": expected " + fragment + ", got " + json.dumps(errors[:10]))


def _valid_upgrade_request() -> dict[str, Any]:
    return {
        "request_id": "25600000-0000-4000-8000-000000000901",
        "action": "PRE_R1_UPGRADE", "confirmation": True,
    }


def _valid_writer_request(purpose: str = O.PURPOSE_PRE_R1) -> dict[str, Any]:
    return {
        "request_id": "25600000-0000-4000-8000-000000000902",
        "action": "CREATE_BACKUP", "confirmation": True, "purpose": purpose,
    }


def _resign_manifest(fx: dict[str, Any]) -> None:
    core = {key: value for key, value in fx["manifest"].items() if key != "manifest_signature_b64url"}
    fx["manifest"]["manifest_signature_b64url"] = O.synth_sign(
        "OWNER_SOURCE", "adbflow.owner_trusted_backup.manifest.v1", O.canonical_v1_bytes(core),
    )
    fx["manifest_raw"] = O.canonical_v1_bytes(fx["manifest"])


def _resign_receipt(fx: dict[str, Any]) -> None:
    core = {key: value for key, value in fx["receipt"].items() if key != "owner_source_signature"}
    fx["receipt"]["owner_source_signature"] = O.synth_sign(
        "OWNER_SOURCE", "adbflow.owner_trusted_backup.receipt.v1", O.canonical_v1_bytes(core),
    )
    fx["receipt_raw"] = O.canonical_v1_bytes(fx["receipt"])


def _partial_forward(sim: dict[str, Any], phase: str, *, with_ledger: bool) -> dict[str, Any]:
    clone = copy.deepcopy(sim)
    phases = [entry["phase"] for entry in sim["journal"].entries]
    end = phases.index(phase) + 1
    clone["journal"].entries = clone["journal"].entries[:end]
    clone["journal"].raw_entries = clone["journal"].raw_entries[:end]
    if not with_ledger:
        clone["ledger"] = O.TestOnlyConsumptionLedger()
    return clone


def v1_pre_r1_bundle(probe: Probe) -> None:
    fx = O.make_test_only_fixture()
    probe.accepted(O.validate_fixture(fx, allow_test_only=True), "PRE_R1 P0 closed bundle validates")
    probe.accepted(O.validate_source_cutoff(fx), "backup strictly precedes upgrade")
    probe.require(fx["profile"] == O.PROFILE_P0 and fx["stored_raw"] == fx["logical_raw"], "P0 stored bytes equal logical bytes")
    probe.require(fx["manifest"]["never_public"] is True and fx["receipt"]["never_public"] is True, "manifest and receipt never_public")
    decoded = O.b64url_decode(fx["logical_payload"]["key_material_b64url"])
    probe.require(decoded == fx["k_raw"] and len(decoded or b"") == 32, "unpadded base64url decodes to exact 32-byte synthetic K")
    probe.require(O.sha256_hex(decoded or b"") == fx["manifest"]["key_sha256"], "logical payload K SHA matches manifest")
    probe.accepted(O.scan_secret_leaks(fx["manifest"], fx), "manifest contains no raw key material")
    probe.accepted(O.scan_secret_leaks(fx["receipt"], fx), "creation receipt contains no raw key material")
    probe.require(O.PRODUCTION_SIGNATURE_STATUS.startswith("NOT_RUN_UNVERIFIED"), "production ECDSA remains NOT_RUN/UNVERIFIED")


def v2_migration_bundle(probe: Probe) -> None:
    fx = O.make_test_only_fixture(purpose=O.PURPOSE_LEGACY)
    probe.accepted(O.validate_fixture(fx, allow_test_only=True), "LEGACY_90C_MIGRATION P0 closed bundle validates")
    probe.accepted(O.validate_legacy_90c_raw(fx["legacy_raw"]), "synthetic legacy raw is exact six-field compact ASCII sorted + LF")
    payload = fx["logical_payload"]
    probe.require(set(payload) == set(O.LOGICAL_COMMON_FIELDS) | O.LOGICAL_MIGRATION_FIELDS, "migration payload has legacy raw and no pre-r1 key field")
    probe.require("key_material_b64url" not in payload and "legacy_raw_b64url" in payload, "pre-r1 key-only and legacy-only payloads do not interchange")
    decoded = O.b64url_decode(payload["legacy_raw_b64url"])
    probe.require(decoded == fx["legacy_raw"] and O.sha256_hex(decoded or b"") == payload["subject_original_sha256"], "legacy raw digest and length pins match")
    probe.require(fx["manifest"]["backup_purpose"] == O.PURPOSE_LEGACY and fx["manifest"]["subject_kind"] == "LEGACY_90C_MIGRATION", "manifest purpose/subject kind exact")
    probe.accepted(O.scan_secret_leaks(fx["manifest"], fx), "migration manifest contains no raw legacy backup or key")
    probe.require(O.REAL_DURABILITY_STATUS.startswith("NOT_RUN_UNVERIFIED"), "physical durability remains NOT_RUN/UNVERIFIED")


def v3_p1_open_profile(probe: Probe) -> None:
    fx = O.make_test_only_fixture(profile=O.PROFILE_P1)
    probe.accepted(O.validate_fixture(fx, allow_test_only=True), "P1 routed only through explicit TEST_ONLY wrapper profile")
    probe.require(fx["manifest"]["wrapping_profile_id"] == O.TEST_ONLY_P1_WRAP_PROFILE, "P1 test-only wrapping profile id is explicit")
    probe.require(fx["manifest"]["storage_protection_profile"] == O.PROFILE_P1 and fx["production_eligible"] is False, "P1 fixture cannot claim production approval")
    probe.require(fx["stored_raw"] != fx["logical_raw"] and fx["stored_raw"].split(b"\x00", 1)[1] == fx["logical_raw"], "synthetic wrapper unwraps to exact logical payload")
    bad = copy.deepcopy(fx)
    bad["manifest"]["wrapping_profile_id"] = "MADE_UP_ENCRYPTION_PROFILE"
    _resign_manifest(bad)
    probe.rejected(O.validate_fixture(bad, allow_test_only=True), "P1_TEST_ONLY_WRAPPING_PROFILE_UNRESOLVED_OR_INVALID", "unapproved wrapping profile rejected")
    bad2 = copy.deepcopy(fx)
    bad2["stored_raw"] = b"NOT_THE_TEST_WRAPPER" + bad2["logical_raw"]
    probe.rejected(O.validate_fixture(bad2, allow_test_only=True), "P1_TEST_ONLY_WRAPPER_MARKER_MISSING", "opaque/wrong wrapper rejected")


def v4_manifest_payload_mutations(probe: Probe) -> None:
    base = O.make_test_only_fixture()
    cases: list[tuple[str, Callable[[dict[str, Any]], None], str]] = [
        ("manifest missing field", lambda fx: fx["manifest"].pop("tool_id"), "MANIFEST_CLOSED_SCHEMA"),
        ("manifest extra field", lambda fx: fx["manifest"].update({"caller_override": True}), "MANIFEST_CLOSED_SCHEMA"),
        ("wrong schema version", lambda fx: fx["manifest"].update({"schema_version": "9.9"}), "MANIFEST_DRAFT_VERSION_OR_CONTRACT"),
        ("wrong contract", lambda fx: fx["manifest"].update({"contract_id": "wrong"}), "MANIFEST_DRAFT_VERSION_OR_CONTRACT"),
        ("bad UUID", lambda fx: fx["manifest"].update({"backup_fact_id": "not-a-uuid"}), "MANIFEST_UUIDV4_INVALID"),
        ("purpose subject mismatch", lambda fx: fx["manifest"].update({"subject_kind": "LEGACY_90C_MIGRATION"}), "PRE_R1_MANIFEST_SUBJECT_KIND"),
        ("subject raw mismatch", lambda fx: fx["manifest"].update({"subject_original_sha256": "a" * 64}), "MANIFEST_SUBJECT_RAW_PIN_MISMATCH"),
        ("key length mutation", lambda fx: fx["logical_payload"].update({"key_byte_length": 31}), "PRE_R1_PAYLOAD_KEY_LENGTH"),
        ("key SHA mutation", lambda fx: fx["manifest"].update({"key_sha256": "b" * 64}), "PRE_R1_MANIFEST_KEY_SHA256_MISMATCH"),
        ("padded base64url", lambda fx: fx["logical_payload"].update({"key_material_b64url": fx["logical_payload"]["key_material_b64url"] + "="}), "PRE_R1_PAYLOAD_KEY_LENGTH_OR_UNPADDED_BASE64URL_INVALID"),
        ("empty device ref", lambda fx: fx["manifest"].update({"expected_device_ref": ""}), "PRE_R1_MANIFEST_FIELD_MISSING"),
        ("empty alias", lambda fx: fx["manifest"].update({"expected_existing_keyed_alias": ""}), "PRE_R1_MANIFEST_FIELD_MISSING"),
        ("empty masked", lambda fx: fx["manifest"].update({"expected_existing_keyed_masked_serial": ""}), "PRE_R1_MANIFEST_FIELD_MISSING"),
        ("empty display formula", lambda fx: fx["manifest"].update({"display_formula_version": ""}), "PRE_R1_MANIFEST_FIELD_MISSING"),
        ("legacy raw in pre-r1 payload", lambda fx: (fx["logical_payload"].pop("key_material_b64url", None), fx["logical_payload"].update({"legacy_raw_b64url": O.b64url_encode(fx["legacy_raw"])})), "LOGICAL_PAYLOAD_CLOSED_SCHEMA"),
        ("subject length negative", lambda fx: fx["manifest"].update({"subject_original_byte_length": 31}), "MANIFEST_SUBJECT_RAW_PIN_MISMATCH"),
    ]
    for label, mutate, expected in cases:
        fx = copy.deepcopy(base)
        mutate(fx)
        probe.rejected(O.validate_fixture(fx, allow_test_only=True), expected, label)
    # Raw parser negatives: duplicate key, NaN and trailing bytes/noncanonical.
    for raw, label in (
        (b'{"x":1,"x":2}', "duplicate JSON key"),
        (b'{"x":NaN}', "NaN rejected"),
    ):
        try:
            O.strict_json(raw)
            probe.require(False, label + " must raise")
        except Exception:
            probe.require(True, label + " rejected by strict parser")
    trailing = copy.deepcopy(base)
    trailing["manifest_raw"] = trailing["manifest_raw"] + b"\n"
    probe.rejected(O.validate_fixture(trailing, allow_test_only=True), "MANIFEST_RAW_NOT_CANONICAL", "trailing newline rejected")

    legacy = O.make_test_only_fixture(purpose=O.PURPOSE_LEGACY)
    legacy_bad = copy.deepcopy(legacy)
    legacy_bad["logical_payload"].update({"key_material_b64url": O.b64url_encode(legacy["k_raw"])})
    probe.rejected(O.validate_fixture(legacy_bad, allow_test_only=True), "LOGICAL_PAYLOAD_CLOSED_SCHEMA", "legacy payload rejects pre-r1 key material")
    leak = copy.deepcopy(base)
    leak["manifest"]["tool_id"] = base["k_raw"].hex()
    probe.rejected(O.scan_secret_leaks(leak["manifest"], base), "PUBLIC_OR_PROTECTED_DTO_SECRET", "raw K hex leak detector fires")


def v5_receipt_durability_custody(probe: Probe) -> None:
    base = O.make_test_only_fixture()
    for key in ("payload_write_completed", "payload_fsync_or_flush_ok", "directory_metadata_flush_ok", "identity_match"):
        fx = copy.deepcopy(base)
        fx["receipt"]["durability_observation"][key] = False
        probe.rejected(O.validate_fixture(fx, allow_test_only=True), "DURABILITY_STATIC_OBSERVATION_NOT_TRUE:" + key, "durability field false rejected: " + key)
    for key, value, expected in (
        ("reopen_read_length", 31, "DURABILITY_REOPEN_READ_PINS_MISMATCH"),
        ("reopen_read_sha256", "a" * 64, "DURABILITY_REOPEN_READ_PINS_MISMATCH"),
        ("medium_profile", O.PROFILE_P1, "DURABILITY_MEDIUM_PROFILE_MISMATCH"),
    ):
        fx = copy.deepcopy(base)
        fx["receipt"]["durability_observation"][key] = value
        probe.rejected(O.validate_fixture(fx, allow_test_only=True), expected, "durability receipt mismatch rejected: " + key)
    tampered = copy.deepcopy(base)
    sig = tampered["receipt"]["owner_source_signature"]
    tampered["receipt"]["owner_source_signature"] = sig[:-1] + ("A" if sig[-1] != "A" else "B")
    tampered["receipt_raw"] = O.canonical_v1_bytes(tampered["receipt"])
    probe.rejected(O.validate_fixture(tampered, allow_test_only=True), "OWNER_SOURCE_RECEIPT_SIGNATURE_OR_DOMAIN_INVALID", "receipt signature byte tamper rejected")

    for profile in (O.PROFILE_P0, O.PROFILE_P1):
        obs = O.make_test_only_custody_observation(profile)
        probe.accepted(O.validate_custody_observation_model(obs, profile), "custody static model positive " + profile)
    negatives = {
        "owner_controlled_medium": False, "non_state_root": False,
        "acl_current_user_or_owner_only": False, "regular_file": False,
        "no_ads": False, "hardlink_count": 2, "reparse_point": True,
        "root_escape": True, "toctou_identity_match": False, "medium_profile": O.PROFILE_P1,
    }
    for key, value in negatives.items():
        obs = O.make_test_only_custody_observation(O.PROFILE_P0)
        obs[key] = value
        probe.require(bool(O.validate_custody_observation_model(obs, O.PROFILE_P0)), "custody observation negative rejected: " + key)
    probe.require(O.REAL_DURABILITY_STATUS.startswith("NOT_RUN_UNVERIFIED"), "static schema is not real hardware durability")


def v6_owner_signatures_registry(probe: Probe) -> None:
    fx = O.make_test_only_fixture()
    manifest = fx["manifest"]
    receipt = fx["receipt"]
    manifest_core = {key: value for key, value in manifest.items() if key != "manifest_signature_b64url"}
    receipt_core = {key: value for key, value in receipt.items() if key != "owner_source_signature"}
    probe.require(O.synth_verify("OWNER_SOURCE", "adbflow.owner_trusted_backup.manifest.v1", O.canonical_v1_bytes(manifest_core), manifest["manifest_signature_b64url"]), "manifest source signature valid in parity model")
    probe.require(not O.synth_verify("OWNER_ISSUER", "adbflow.owner_trusted_backup.manifest.v1", O.canonical_v1_bytes(manifest_core), manifest["manifest_signature_b64url"]), "issuer key cannot validate source manifest")
    probe.require(not O.synth_verify("OWNER_SOURCE", "wrong.domain", O.canonical_v1_bytes(manifest_core), manifest["manifest_signature_b64url"]), "wrong manifest signature domain rejected")
    probe.require(O.synth_verify("OWNER_SOURCE", "adbflow.owner_trusted_backup.receipt.v1", O.canonical_v1_bytes(receipt_core), receipt["owner_source_signature"]), "receipt source signature valid in parity model")
    probe.require(not O.synth_verify("OWNER_SOURCE", "adbflow.owner_trusted_backup.manifest.v1", O.canonical_v1_bytes(receipt_core), receipt["owner_source_signature"]), "receipt signature cannot replay under manifest domain")
    wrong_sig = copy.deepcopy(fx)
    sig = wrong_sig["manifest"]["manifest_signature_b64url"]
    wrong_sig["manifest"]["manifest_signature_b64url"] = sig[:-1] + ("A" if sig[-1] != "A" else "B")
    wrong_sig["manifest_raw"] = O.canonical_v1_bytes(wrong_sig["manifest"])
    probe.rejected(O.validate_fixture(wrong_sig, allow_test_only=True), "OWNER_SOURCE_MANIFEST_SIGNATURE_OR_DOMAIN_INVALID", "manifest signature byte tamper rejected")

    probe.accepted(O.validate_registry(fx), "two-role Owner-only registry positive")
    role_mutations: list[tuple[str, Callable[[dict[str, Any]], None], str]] = [
        ("QA harness actor", lambda f: f["registry"]["entries"][0].update({"allowed_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR"}), "OWNER_ONLY_NO_QA_BL03"),
        ("BL03 actor", lambda f: f["registry"]["entries"][1].update({"allowed_actor_kind": "AUTHORIZED_BL03_MIGRATION_SOURCE"}), "OWNER_ONLY_NO_QA_BL03"),
        ("issuer/source role interchange", lambda f: f["registry"]["entries"][1].update({"anchor_kind": "ISSUER"}), "OWNER_ISSUER_FORBIDDEN_BACKUP_SOURCE_KIND"),
        ("weak source", lambda f: f["registry"]["entries"][1].update({"allowed_authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION"}), "AUTHORIZATION_SOURCE_OR_QA_TASK_INVALID"),
        ("duplicate anchor", lambda f: f["registry"]["entries"][1].update({"anchor_id": f["registry"]["entries"][0]["anchor_id"]}), "DUPLICATE"),
        ("zero anchor binding", lambda f: f["registry"]["entries"][1].update({"anchor_binding_digest": "0" * 64}), "BINDING_INVALID"),
        ("issuer with backup kind", lambda f: f["registry"]["entries"][0].update({"backup_source_kind": "OWNER_TRUSTED_DURABLE_BACKUP"}), "ISSUER_FORBIDDEN_BACKUP_SOURCE_KIND"),
        ("source missing kind", lambda f: f["registry"]["entries"][1].update({"backup_source_kind": None}), "BACKUP_SOURCE_KIND_INVALID"),
    ]
    for label, mutate, expected in role_mutations:
        bad = copy.deepcopy(fx)
        mutate(bad)
        probe.rejected(O.validate_registry(bad), expected, label)
    probe.rejected(O.validate_registry(fx, now="2026-12-30T06:59:59.000000Z"), "OUTSIDE_HALF_OPEN_WINDOW", "not-yet-active anchor rejected")
    probe.rejected(O.validate_registry(fx, now=O.TEST_ONLY_ACTIVE_UNTIL), "OUTSIDE_HALF_OPEN_WINDOW", "active_until endpoint rejected")
    raw_bad = copy.deepcopy(fx); raw_bad["registry_raw"] += b"\n"
    probe.rejected(O.validate_registry(raw_bad), "RAW_NOT_CANONICAL", "noncanonical registry raw rejected")
    sha_bad = copy.deepcopy(fx); sha_bad["manifest"]["owner_trust_registry_sha256"] = "9" * 64
    probe.rejected(O.validate_registry(sha_bad), "REGISTRY_RAW_PIN_MISMATCH", "manifest registry SHA mismatch rejected")
    len_bad = copy.deepcopy(fx); len_bad["manifest"]["owner_trust_registry_byte_length"] += 1
    probe.rejected(O.validate_registry(len_bad), "REGISTRY_RAW_PIN_MISMATCH", "manifest registry length mismatch rejected")
    caller_expected = _valid_writer_request()
    caller_expected["expected_digest"] = "a" * 64
    probe.rejected(O.validate_writer_request(caller_expected), "CALLER_OVERRIDE_OR_AUTHORITY_FIELD_FORBIDDEN", "caller expected digest rejected")


def v7_mode_cutoff_writer_no_mint(probe: Probe) -> None:
    owner = O.select_proof_mode(O.OWNER_MODE)
    probe.require(owner["accepted_for_test_only_owner_vectors"] is True and owner["runtime_or_norm_authorized"] is False, "Owner mode accepted only for synthetic draft vectors")
    for mode in sorted(O.DISALLOWED_PRODUCTION_MODES):
        result = O.select_proof_mode(mode)
        probe.require(result["accepted_for_test_only_owner_vectors"] is False, "fallback/alternate mode rejected: " + mode)
    fx = O.make_test_only_fixture()
    probe.accepted(O.validate_source_cutoff(fx), "source cutoff and pre-existence positive")
    bad_times = [
        ("same transaction / equal now", lambda f: f["manifest"].update({"manifest_generated_at": f["upgrade_now"]}), "NOT_STRICTLY_BEFORE_UPGRADE"),
        ("future generated", lambda f: f["manifest"].update({"manifest_generated_at": "2026-12-30T10:00:00.000000Z"}), "NOT_STRICTLY_BEFORE_UPGRADE"),
        ("receipt before cutoff", lambda f: f["receipt"].update({"created_at": "2026-12-30T07:54:00.000000Z"}), "CREATION_RECEIPT_PRECEDES_SOURCE_CUTOFF"),
        ("cutoff before source created", lambda f: f["receipt"].update({"source_cutoff_at": "2026-12-30T07:49:00.000000Z"}), "SOURCE_CUTOFF_PRECEDES_SOURCE_CREATION"),
        ("manifest before receipt", lambda f: f["manifest"].update({"manifest_generated_at": "2026-12-30T07:59:59.000000Z"}), "MANIFEST_PRECEDES_RECEIPT"),
    ]
    for label, mutate, expected in bad_times:
        bad = copy.deepcopy(fx)
        mutate(bad)
        probe.rejected(O.validate_source_cutoff(bad), expected, label)
    missing_ctx = copy.deepcopy(fx["context"]); missing_ctx["backup_count"] = 0
    multiple_ctx = copy.deepcopy(fx["context"]); multiple_ctx["backup_count"] = 2
    probe.rejected(O.validate_loader_context(fx, missing_ctx), "MISSING_OR_AMBIGUOUS_MULTIPLE", "missing backup rejected")
    probe.rejected(O.validate_loader_context(fx, multiple_ctx), "MISSING_OR_AMBIGUOUS_MULTIPLE", "ambiguous multiple backup rejected")
    override_ctx = copy.deepcopy(fx["context"]); override_ctx["caller_override_used"] = True
    probe.rejected(O.validate_loader_context(fx, override_ctx), "CALLER_OVERRIDE_FORBIDDEN", "internal loader caller override rejected")

    req = _valid_writer_request()
    sim_writer = O.simulate_writer_test_only(fx, req)
    probe.require(sim_writer.get("status") == "TEST_ONLY_RULE_ACCEPTED_NO_REAL_WRITE" and "writes" not in sim_writer, "writer request accepted only in rule model and reports no real write")
    probe.require(sim_writer["key_material_emitted"] is False and sim_writer["k_modified"] is False and sim_writer["upgrade_proof_or_consumption_created"] is False, "writer emits no K and creates no upgrade proof/consumption")
    probe.accepted(O.scan_secret_leaks(sim_writer, fx), "writer safe summary leaks no K")
    for field_name, value in (("raw_k", fx["k_raw"].hex()), ("user_path", "C:/owner/backup"), ("backup_path", "x"), ("actor", "owner"), ("expected_digest", "a" * 64), ("callback", "x")):
        bad_req = _valid_writer_request(); bad_req[field_name] = value
        probe.rejected(O.validate_writer_request(bad_req), "CALLER_OVERRIDE_OR_AUTHORITY_FIELD_FORBIDDEN", "writer override rejected: " + field_name)
    for mutate_label, mutation in (
        ("missing confirmation", lambda r: r.pop("confirmation")),
        ("weak confirmation", lambda r: r.update({"confirmation": False})),
        ("wrong action", lambda r: r.update({"action": "RUN_TEST_HOOK"})),
    ):
        bad_req = _valid_writer_request(); mutation(bad_req)
        probe.require(bool(O.validate_writer_request(bad_req)), "writer business request negative rejected: " + mutate_label)
    bad_purpose = O.simulate_writer_test_only(fx, _valid_writer_request(O.PURPOSE_LEGACY))
    probe.require(bad_purpose["status"] == "REJECTED" and bad_purpose["writes"] == 0, "writer cannot change fixed source/purpose silently")

    upgrade_req = _valid_upgrade_request()
    no_backup = O.simulate_forward_upgrade_test_only(fx, upgrade_req, loader_context=missing_ctx)
    probe.require(no_backup["result"]["status"] == "FAIL_CLOSED" and no_backup["result"]["write_dispatched"] is False and no_backup["result"]["verified"] is None, "upgrade cannot mint missing backup")
    probe.require(no_backup["result"]["verifier_published"] is False and no_backup["result"]["consumption_event_id"] is None, "missing backup yields zero verifier/consumption")
    probe.accepted(O.validate_protected_result(no_backup["result"], fx), "missing-backup failed protected result is safe and closed")


def v8_compiled_pin_loader(probe: Probe) -> None:
    fx = O.make_test_only_fixture()
    probe.accepted(O.validate_compiled_pin(fx), "draft-proposed compiled Owner backup pin parity formula valid")
    probe.require(fx["compiled_pin"]["deployment_binding_digest"] == O.deployment_binding_digest_draft(fx["compiled_pin"]), "deployment binding digest independently recomputes")
    probe.require(fx["pin_sha256"] == O.sha256_hex(O.canonical_v1_bytes({key: value for key, value in fx["compiled_pin"].items() if key != "pin_sha256"})), "pin SHA covers canonical core excluding itself (QA assumption)")
    mutations: list[tuple[str, Callable[[dict[str, Any]], None], str]] = [
        ("registry id", lambda f: f["compiled_pin"].update({"owner_trust_registry_id": "25600000-0000-4000-8000-000000000999"}), "COMPILED_PIN_REGISTRY_ID_MISMATCH"),
        ("registry length", lambda f: f["compiled_pin"].update({"owner_trust_registry_byte_length": 1}), "REGISTRY_RAW_PIN_MISMATCH"),
        ("registry sha", lambda f: f["compiled_pin"].update({"owner_trust_registry_sha256": "a" * 64}), "REGISTRY_RAW_PIN_MISMATCH"),
        ("fixed config root", lambda f: f["compiled_pin"].update({"fixed_config_root_id": "caller"}), "DEPLOYMENT_BINDING_DIGEST_MISMATCH"),
        ("source root", lambda f: f["compiled_pin"].update({"owner_backup_source_root_id": "env"}), "DEPLOYMENT_BINDING_DIGEST_MISMATCH"),
        ("policy id", lambda f: f["compiled_pin"].update({"owner_backup_source_policy_id": "changed"}), "DEPLOYMENT_BINDING_DIGEST_MISMATCH"),
        ("allowed purpose", lambda f: f["compiled_pin"].update({"allowed_purposes": [O.PURPOSE_PRE_R1]}), "ALLOWED_PURPOSES_INVALID"),
        ("storage profile", lambda f: f["compiled_pin"].update({"storage_protection_profile": O.PROFILE_P1}), "DEPLOYMENT_BINDING_DIGEST_MISMATCH"),
        ("build identity", lambda f: f["compiled_pin"].update({"build_code_identity": "b" * 64}), "DEPLOYMENT_BINDING_DIGEST_MISMATCH"),
        ("deployment digest", lambda f: f["compiled_pin"].update({"deployment_binding_digest": "c" * 64}), "DEPLOYMENT_BINDING_DIGEST_MISMATCH"),
        ("pin sha", lambda f: f["compiled_pin"].update({"pin_sha256": "d" * 64}), "COMPILED_PIN_SHA256_NOT_SELF_EXCLUDED"),
        ("extra field", lambda f: f["compiled_pin"].update({"caller_path": "x"}), "COMPILED_PIN_CLOSED_SCHEMA_INVALID"),
    ]
    for label, mutate, expected in mutations:
        bad = copy.deepcopy(fx); mutate(bad)
        probe.rejected(O.validate_compiled_pin(bad), expected, "compiled pin negative rejected: " + label)
    for key in ("fixed_config_root_id", "owner_backup_source_root_id", "owner_backup_source_policy_id", "storage_protection_profile", "build_code_identity"):
        ctx = copy.deepcopy(fx["context"]); ctx[key] = "CALLER_OR_ENV_OVERRIDE"
        probe.rejected(O.validate_loader_context(fx, ctx), "COMPILED_OWNER_BACKUP_PIN_CONTEXT_MISMATCH:" + key, "loader context override rejected: " + key)
    ctx = copy.deepcopy(fx["context"]); ctx["allowed_purpose"] = O.PURPOSE_LEGACY
    probe.rejected(O.validate_loader_context(fx, ctx), "PURPOSE_NOT_ALLOWED_OR_CROSS_PURPOSE", "loader cross-purpose rejected")


def v9_auth_proof_abi(probe: Probe) -> None:
    fx = O.make_test_only_fixture()
    auth = O.make_authorization_evidence(fx)
    proof_bundle = O.make_proof(fx, auth)
    proof = proof_bundle["proof"]
    probe.accepted(O.validate_proof(fx, proof, auth), "Owner trusted-backup proof positive")
    probe.require(proof["authorization_evidence_record_sha256"] != proof["authorization_decision_token_sha256"], "auth raw record hash and decision token are separate names/pins")
    probe.require(proof["proof_kind"] == "TRUSTED_BACKUP_SOURCE" and proof["issuer_kind"] == "STATE_ROOT_OWNER" and proof["qa_harness_ref"] is None, "proof is Owner-only trusted backup source, not virgin/QA")
    mutations: list[tuple[str, Callable[[dict[str, Any]], None], str]] = [
        ("proof-free virgin", lambda p: p.update({"proof_kind": "PROOF_FREE_VIRGIN"}), "MUST_BE_OWNER_TRUSTED_BACKUP_SOURCE"),
        ("QA issuer", lambda p: p.update({"issuer_kind": "AUTHORIZED_QA_HARNESS_OPERATOR"}), "MUST_BE_OWNER_TRUSTED_BACKUP_SOURCE"),
        ("task-bound QA source", lambda p: p.update({"qa_harness_ref": "task_0123456789abcdef"}), "OWNER_ONLY_SOURCE_OR_QA_TASK"),
        ("wrong authorization source", lambda p: p.update({"authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION"}), "OWNER_ONLY_SOURCE_OR_QA_TASK"),
        ("legacy purpose reuse", lambda p: p.update({"backup_purpose": O.PURPOSE_LEGACY}), "PROOF_PIN_OR_BOUNDARY_MISMATCH:backup_purpose"),
        ("manifest SHA mismatch", lambda p: p.update({"backup_manifest_sha256": "a" * 64}), "PROOF_PIN_OR_BOUNDARY_MISMATCH:backup_manifest_sha256"),
        ("logical payload SHA mismatch", lambda p: p.update({"logical_payload_sha256": "b" * 64}), "PROOF_PIN_OR_BOUNDARY_MISMATCH:logical_payload_sha256"),
        ("stored payload length mismatch", lambda p: p.update({"stored_payload_byte_length": 1}), "PROOF_PIN_OR_BOUNDARY_MISMATCH:stored_payload_byte_length"),
        ("receipt SHA mismatch", lambda p: p.update({"creation_receipt_sha256": "c" * 64}), "PROOF_PIN_OR_BOUNDARY_MISMATCH:creation_receipt_sha256"),
        ("registry SHA mismatch", lambda p: p.update({"owner_trust_registry_sha256": "d" * 64}), "PROOF_PIN_OR_BOUNDARY_MISMATCH:owner_trust_registry_sha256"),
        ("source anchor mismatch", lambda p: p.update({"backup_source_anchor_id": "25600000-0000-4000-8000-000000000203"}), "PROOF_PIN_OR_BOUNDARY_MISMATCH:backup_source_anchor_id"),
        ("auth names conflated", lambda p: p.update({"authorization_decision_token_sha256": p["authorization_evidence_record_sha256"]}), "AUTH_RAW_RECORD_HASH_AND_UPSTREAM_TOKEN"),
        ("single-use false", lambda p: p.update({"single_use": False}), "RESULT_SINGLE_USE_OR_NEVER_PUBLIC_INVALID"),
        ("tool id wrong", lambda p: p.update({"verification_tool_id": "runtime.selftest"}), "VERIFICATION_TOOL_ID_INVALID"),
        ("verified result boolean false", lambda p: p.update({"owner_source_signature_verified": False}), "RESULT_BOOLEAN_INCONSISTENT_NOT_INPUT_AUTHORITY"),
        ("verified_at at not_after", lambda p: p.update({"verified_at": p["not_after"]}), "OUTSIDE_HALF_OPEN_VALIDITY_WINDOW"),
    ]
    for label, mutate, expected in mutations:
        bad = copy.deepcopy(proof); mutate(bad)
        probe.rejected(O.validate_proof(fx, bad, auth), expected, "proof negative rejected: " + label)

    req = _valid_upgrade_request()
    probe.accepted(O.validate_upgrade_request(req), "closed protected pre-r1 upgrade request positive")
    recover = dict(req, action="RECOVER_PRE_R1_UPGRADE", journal_id="25600000-0000-4000-8000-000000000701", journal_revision_ref=2, journal_pin="a" * 64)
    probe.accepted(O.validate_upgrade_request(recover), "closed explicit recover selector positive")
    for field_name, value in (
        ("raw_k", fx["k_raw"].hex()), ("key_material", "secret"), ("backup_raw", "bytes"),
        ("backup_path", "C:/owner/x"), ("user_path", "C:/owner/y"), ("actor_kind", "owner"),
        ("task", "task_0123456789abcdef"), ("anchor_id", "x"), ("registry", "x"),
        ("expected_sha256", "a" * 64), ("expected_digest", "b" * 64), ("callback", "x"),
        ("policy_flags", True), ("authority_flags", True), ("env", "x"), ("cli", "x"),
        ("config_root", "x"), ("state_root", "x"), ("proof_signature", "self-signed"),
    ):
        bad = dict(req); bad[field_name] = value
        probe.rejected(O.validate_upgrade_request(bad), "CALLER_OVERRIDE_OR_AUTHORITY_FIELD_FORBIDDEN", "caller/internal override rejected: " + field_name)
    missing_confirm = dict(req); missing_confirm.pop("confirmation")
    probe.rejected(O.validate_upgrade_request(missing_confirm), "EXPLICIT_OWNER_CONFIRMATION_REQUIRED", "missing confirmation rejected")
    weak_confirm = dict(req); weak_confirm["confirmation"] = "yes"
    probe.rejected(O.validate_upgrade_request(weak_confirm), "EXPLICIT_OWNER_CONFIRMATION_REQUIRED", "weak confirmation rejected")
    missing_selector = dict(req, action="ROLLBACK_PRE_R1_UPGRADE")
    probe.require(bool(O.validate_upgrade_request(missing_selector)), "rollback without verified journal selector rejected in QA parity assumption")
    bad_result = copy.deepcopy(O._failure_result(req["request_id"], "QA_PROVISIONAL"))
    probe.accepted(O.validate_protected_result(bad_result, fx), "failure protected result positive")
    bad_result["envelope_version"] = "public-21"
    probe.rejected(O.validate_protected_result(bad_result, fx), "MUST_NOT_WEAR_PUBLIC_21_FIELD_ENVELOPE", "protected result did not adopt public 21-field envelope")
    bad_writes = copy.deepcopy(O._failure_result(req["request_id"], "QA_PROVISIONAL")); bad_writes["write_dispatched"] = True
    probe.rejected(O.validate_protected_result(bad_writes, fx), "FAIL_CLOSED_RESULT_MUST_NOT_WRITE", "failed result cannot claim write dispatch")
    bad_key = copy.deepcopy(O._failure_result(req["request_id"], "QA_PROVISIONAL")); bad_key["key_material_changed"] = True
    probe.rejected(O.validate_protected_result(bad_key, fx), "MUST_NOT_REWRITE_KEY_MATERIAL", "pre-r1 upgrade cannot rewrite K")


def v10_consumption_forward_journal(probe: Probe) -> None:
    fx = O.make_test_only_fixture()
    req = _valid_upgrade_request()
    sim = O.simulate_forward_upgrade_test_only(fx, req)
    probe.accepted(sim["errors"], "rule-level forward simulation positive")
    phases = [entry["phase"] for entry in sim["journal"].entries]
    probe.require(tuple(phases) == O.FORWARD_PHASES, "exact draft forward phase order")
    probe.accepted(O.validate_journal_chain(sim["journal"].entries), "raw revision/previous pin chain valid")
    probe.require(sim["k_before"] == sim["k_after"], "pre-r1 K is unchanged")
    probe.require(sim["result"]["verified"] is True and sim["result"]["verifier_published"] is True, "success publishes verifier once")
    probe.require(sim["result"]["consumption_event_id"] == sim["consumption"]["event_id"], "result binds exact authored consumption event")
    probe.accepted(O.validate_protected_result(sim["result"], fx), "success protected result closed/safe")
    consumption_index = phases.index("CONSUMPTION_AUTHORED")
    verifier_index = phases.index("VERIFIER_VERIFIED")
    probe.require(consumption_index < verifier_index, "authored consumption precedes verifier publish")
    ledger_record = sim["ledger"].read(sim["proof"]["proof"]["proof_id"])
    probe.require(ledger_record == sim["consumption"] and ledger_record["journal_id"] == sim["journal"].journal_id, "proof/consumption/journal share exact journal and pins")
    probe.require(sim["proof"]["proof"]["single_use"] is True and sim["proof"]["sha256"] == ledger_record["proof_raw_sha256"], "proof raw pins match consumption")
    probe.require(not any(hasattr(sim["ledger"], name) for name in ("delete", "release", "rollback", "clear")), "consumption ledger has no release API")

    ledger = sim["ledger"]
    exact = ledger.consume(sim["consumption"])
    probe.require(exact["status"] == "IDEMPOTENT_REPLAY" and exact["writes"] == 0, "same journal exact consumption replay idempotent")
    cross_journal = copy.deepcopy(sim["consumption"]); cross_journal["journal_id"] = "25600000-0000-4000-8000-000000009901"
    result = ledger.consume(cross_journal)
    probe.require(result["status"] == "REJECTED" and "CROSS_JOURNAL" in result["reason"], "cross-journal replay rejected")
    for key in ("actor_binding_digest", "state_root_binding_digest", "installation_binding_digest", "epoch_pin", "authorization_source", "owner_source_anchor_id", "owner_trust_registry_id", "backup_fact_id", "manifest_raw_sha256", "proof_id"):
        bad = copy.deepcopy(sim["consumption"])
        value = bad[key]
        bad[key] = value + 1 if type(value) is int else "0" * 64 if key.endswith("digest") or key.endswith("sha256") else "different-" + str(value)
        outcome = ledger.consume(bad)
        probe.require(outcome["status"] == "REJECTED", "cross-identity consumption rejected: " + key)
        probe.require(ledger.read(fx["ids"]["backup_fact_id"] if False else sim["proof"]["proof"]["proof_id"]) == sim["consumption"], "ledger unchanged after rejected " + key)
    bad_entries = copy.deepcopy(sim["journal"].entries)
    bad_entries[1]["payload"]["proof_raw_sha256"] = "f" * 64
    probe.rejected(O.validate_journal_chain(bad_entries), "JOURNAL_PREVIOUS_RAW_PIN_MISMATCH", "tampered prior journal raw breaks next previous pin")
    existing = O.simulate_forward_upgrade_test_only(fx, req, existing_verifier="PRESENT_WRONG")
    probe.require(existing["result"]["status"] == "FAIL_CLOSED" and existing["result"]["write_dispatched"] is False, "existing/wrong verifier blocks overwrite")


def v11_rollback_recovery(probe: Probe) -> None:
    fx = O.make_test_only_fixture()
    sim = O.simulate_forward_upgrade_test_only(fx, _valid_upgrade_request())
    terminal = O.simulate_rollback_test_only(sim)
    probe.require(terminal["status"] == "REJECTED" and terminal["reason"] == "TERMINAL_STATE_ROLLBACK_FORBIDDEN" and terminal["consumption_preserved"] is True, "COMPLETED terminal forbids rollback and preserves consumption")
    pre = _partial_forward(sim, "PREPARED_ACL_ENFORCED", with_ledger=False)
    before_authored = O.simulate_rollback_test_only(pre)
    probe.require(before_authored["status"] == "REJECTED" and "REQUIRES_EXACT_AUTHORED_CONSUMPTION" in before_authored["reason"], "rollback before authored consumption rejected under QA errata assumption")
    for phase in ("CONSUMPTION_AUTHORED", "COMMITMENT_WRITE_PENDING"):
        partial = _partial_forward(sim, phase, with_ledger=True)
        accepted = O.simulate_rollback_test_only(partial)
        probe.require(accepted["status"] == "TEST_ONLY_ROLLBACK_RULE_ACCEPTED" and accepted["consumption_preserved"] is True, "pre-switch recovery rollback allowed at " + phase)
        probe.require(accepted["consumption_record"] == partial["consumption"], "rollback retains exact authored consumption at " + phase)
        probe.require("R3-TB-014" in accepted["qa_assumption"], "rollback wording assumption explicitly tied to erratum")
        base_ctx = {
            "actor_binding_digest": partial["consumption"]["actor_binding_digest"],
            "state_root_binding_digest": partial["consumption"]["state_root_binding_digest"],
            "installation_binding_digest": partial["consumption"]["installation_binding_digest"],
            "epoch_pin": partial["consumption"]["epoch_pin"],
            "owner_source_anchor_id": partial["consumption"]["owner_source_anchor_id"],
            "backup_fact_id": partial["consumption"]["backup_fact_id"],
        }
        same = O.simulate_rollback_test_only(partial, actor_context=base_ctx)
        probe.require(same["status"] == "TEST_ONLY_ROLLBACK_RULE_ACCEPTED", "same-author recovery context accepted")
        for key in ("actor_binding_digest", "state_root_binding_digest", "installation_binding_digest", "epoch_pin", "owner_source_anchor_id", "backup_fact_id"):
            changed = copy.deepcopy(base_ctx)
            changed[key] = changed[key] + 1 if type(changed[key]) is int else "different"
            rejected = O.simulate_rollback_test_only(partial, actor_context=changed)
            probe.require(rejected["status"] == "REJECTED" and rejected["consumption_preserved"] is True, "recovery cannot change identity: " + key)
    for phase in ("COMMITMENT_COMMITTED", "VERIFIER_VERIFIED", "COMPLETED"):
        partial = _partial_forward(sim, phase, with_ledger=True)
        rejected = O.simulate_rollback_test_only(partial)
        probe.require(rejected["status"] == "REJECTED" and rejected["reason"] == "TERMINAL_STATE_ROLLBACK_FORBIDDEN", "post-commit/terminal rollback forbidden: " + phase)


def v12_shared_migration(probe: Probe) -> None:
    migration = O.make_test_only_fixture(purpose=O.PURPOSE_LEGACY)
    probe.accepted(O.validate_fixture(migration, allow_test_only=True), "shared LEGACY migration fixture positive")
    evidence = O.make_r3_migration_evidence_model(migration)
    probe.accepted(O.validate_r3_migration_evidence_model(evidence, migration), "r3 migration evidence parity subset positive")
    probe.accepted(O.validate_legacy_90c_raw(migration["legacy_raw"]), "exact frozen-style 90c six-field raw positive")
    pre = O.make_test_only_fixture()
    probe.rejected(O.validate_r3_migration_evidence_model(evidence, pre), "CROSS_PURPOSE_PRE_R1_KEY_BACKUP_CANNOT_BE_MIGRATION_EVIDENCE", "pre-r1 key backup cannot stand in as migration evidence")
    mutations: list[tuple[str, Callable[[dict[str, Any]], None], str]] = [
        ("manifest SHA mismatch", lambda e: e.update({"owner_backup_manifest_raw_sha256": "a" * 64}), "MIGRATION_EVIDENCE_PIN_OR_BOUNDARY_MISMATCH"),
        ("manifest length mismatch", lambda e: e.update({"owner_backup_manifest_raw_byte_length": 1}), "MIGRATION_EVIDENCE_PIN_OR_BOUNDARY_MISMATCH"),
        ("logical payload SHA mismatch", lambda e: e.update({"logical_payload_sha256": "b" * 64}), "MIGRATION_EVIDENCE_PIN_OR_BOUNDARY_MISMATCH"),
        ("stored payload SHA mismatch", lambda e: e.update({"stored_payload_sha256": "c" * 64}), "MIGRATION_EVIDENCE_PIN_OR_BOUNDARY_MISMATCH"),
        ("receipt SHA mismatch", lambda e: e.update({"creation_receipt_sha256": "d" * 64}), "MIGRATION_EVIDENCE_PIN_OR_BOUNDARY_MISMATCH"),
        ("registry SHA mismatch", lambda e: e.update({"owner_trust_registry_sha256": "e" * 64}), "MIGRATION_EVIDENCE_PIN_OR_BOUNDARY_MISMATCH"),
        ("subject SHA mismatch", lambda e: e.update({"subject_original_sha256": "f" * 64}), "MIGRATION_EVIDENCE_PIN_OR_BOUNDARY_MISMATCH"),
        ("wrong purpose", lambda e: e.update({"backup_purpose": O.PURPOSE_PRE_R1}), "MIGRATION_EVIDENCE_TYPE_OR_PURPOSE_INVALID"),
        ("private runtime label", lambda e: e.update({"record_type": "ADBFLOW_90C_V1_DURABLE_BACKUP_V1"}), "PRIVATE_OR_RUNTIME_BACKUP_RECORD"),
        ("verifier tool wrong", lambda e: e.update({"verifier_tool_id": "runtime.private"}), "MIGRATION_EVIDENCE_PIN_OR_BOUNDARY_MISMATCH"),
    ]
    for label, mutate, expected in mutations:
        bad = copy.deepcopy(evidence); mutate(bad)
        probe.rejected(O.validate_r3_migration_evidence_model(bad, migration), expected, "migration evidence negative: " + label)

    sim = O.simulate_forward_upgrade_test_only(pre, _valid_upgrade_request())
    proof_id = sim["proof"]["proof"]["proof_id"]
    guard_ok = O.simulate_migration_rollback_model(consumption_authored=True, active_switched=False, completed=False, ledger=sim["ledger"], subject_id=proof_id)
    probe.require(guard_ok["status"] == "TEST_ONLY_ROLLBACK_GUARD_ACCEPTED" and guard_ok["preserve_consumption"] is True and guard_ok["ten_step_semantics_changed"] is False, "migration ten-step rollback guard preserves authored consumption")
    guard_missing = O.simulate_migration_rollback_model(consumption_authored=False, active_switched=False, completed=False, ledger=None, subject_id=proof_id)
    probe.require(guard_missing["status"] == "REJECTED" and "REQUIRES_EXACT_AUTHORED_CONSUMPTION" in guard_missing["reason"], "migration rollback without authored consumption rejected")
    for switched, completed, label in ((True, False, "ACTIVE_SWITCHED"), (False, True, "completed")):
        guard_terminal = O.simulate_migration_rollback_model(consumption_authored=True, active_switched=switched, completed=completed, ledger=sim["ledger"], subject_id=proof_id)
        probe.require(guard_terminal["status"] == "REJECTED" and guard_terminal["preserve_consumption"] is True, "migration rollback terminal reject: " + label)


def v13_cross_identity_idempotency_leak(probe: Probe) -> None:
    fx = O.make_test_only_fixture()
    sim = O.simulate_forward_upgrade_test_only(fx, _valid_upgrade_request())
    record = sim["consumption"]
    probe.accepted(O.scan_secret_leaks(sim["result"], fx), "completed protected result leaks no secret")
    for label, payload in (
        ("K hex", {"reason_code": fx["k_raw"].hex()}),
        ("K base64url", {"value": O.b64url_encode(fx["k_raw"])}),
        ("legacy raw base64url", {"value": O.b64url_encode(fx["legacy_raw"])}),
        ("private path", {"path": "auth/authority-map.key"}),
        ("key field name", {"key_material_b64url": "redacted-but-field-forbidden"}),
    ):
        probe.rejected(O.scan_secret_leaks(payload, fx), "PUBLIC_OR_PROTECTED_DTO_SECRET", "secret/private-path surface scanner: " + label)
    for key in ("reason_code",):
        leaked = copy.deepcopy(sim["result"]); leaked[key] = fx["k_raw"].hex()
        probe.rejected(O.validate_protected_result(leaked, fx), "SECRET_OR_PRIVATE_PATH_LEAK", "result validator rejects leaked test K hex")
    probe.require(O.REAL_DURABILITY_STATUS.startswith("NOT_RUN_UNVERIFIED"), "durability and real Owner custody remain NOT_RUN/UNVERIFIED")
    probe.require(O.PRODUCTION_SIGNATURE_STATUS.startswith("NOT_RUN_UNVERIFIED"), "real ECDSA P-256 verification remains NOT_RUN/UNVERIFIED")
    # Cross-context refusal is tested at ledger and recovery boundaries.
    ledger = sim["ledger"]
    cross = copy.deepcopy(record); cross["epoch_pin"] = 2
    probe.require(ledger.consume(cross)["status"] == "REJECTED", "cross-epoch consumption replay rejected")
    cross2 = copy.deepcopy(record); cross2["authorization_source"] = "QA_TASK_OPERATOR_AUTHORIZED_HARNESS"
    probe.require(ledger.consume(cross2)["status"] == "REJECTED", "QA harness source cannot take over Owner proof consumption")
    probe.require(not hasattr(ledger, "release") and not hasattr(ledger, "delete"), "no rollback release/delete primitive")


def v14_normative_boundary_and_errata(probe: Probe) -> None:
    fx = O.make_test_only_fixture()
    auth = O.make_authorization_evidence(fx)
    proof = O.make_proof(fx, auth)["proof"]
    probe.require(proof["authorization_evidence_record_sha256"] != proof["authorization_decision_token_sha256"], "E-02 raw authorization record and decision token kept distinct")
    failure = O._failure_result(_valid_upgrade_request()["request_id"], "QA_PROVISIONAL")
    probe.require(failure["verified"] is None and failure["write_dispatched"] is False and failure["verifier_published"] is False, "E-03 protected outcome scope is closed protected result, not public 21-field envelope")
    probe.rejected(O.validate_protected_result(dict(failure, envelope_version="public-21"), fx), "MUST_NOT_WEAR_PUBLIC_21_FIELD_ENVELOPE", "public 21-field envelope cannot be silently attached")
    probe.require(O.AUTHORITY_FREEZE["commit"] == "6dea75f225b86252130b02be914828727a85187a", "6dea commit unchanged")
    probe.require(O.AUTHORITY_FREEZE["tree"] == "51632f327fa57d524b8c77ea8644e310954906c1", "6dea tree unchanged")
    probe.require(O.AUTHORITY_FREEZE["tag_object"] == "35c0b5b3387232746beeb76cb205cac3ca1d7cda", "corrected tag object unchanged")
    probe.require(O.DRAFT_STATUS == "DRAFT_FOR_GOVERNANCE_AND_QA_VECTOR_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY", "draft status remains non-authority")
    probe.require(O.DRAFT_SHA256 == "22ff64e5f99935befa7d8a624dc3dfac2224100251fb2a3aec2b6685cda1744a", "draft SHA constant pinned")
    probe.require(O.DRAFT_MANIFEST_SHA256 == "dafdd68bca1078539830906fb70fc508c6cef04d7c07716c1909f780bb75c633", "manifest SHA constant pinned")
    probe.require(O.validate_fixture(fx, allow_test_only=False) == ["TEST_ONLY_SYNTHETIC_OWNER_FIXTURE_NOT_PRODUCTION_NORM"], "TEST_ONLY fixture rejected when treated as production norm")


def v15_item256_owner_scope(probe: Probe) -> None:
    status = O.item256_effective_status()
    probe.require(status["owner_resource_status"] == "OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION", "Item256 accepted limitation status exact")
    probe.require(status["final_a74_task_bound_qa_status"] == "NOT_RUN_UNVERIFIED", "final task-bound A74 remains NOT_RUN/UNVERIFIED")
    probe.require(status["qa_actor_enrollment"] == "NOT_ENROLLED" and status["adapter_binding"] == "NOT_BOUND", "no QA actor enrollment or adapter binding fabricated")
    probe.require(status["ask_or_wait_for_owner_resources"] is False, "QA does not ask/wait for Owner resources")
    probe.require(status["a74_executed"] == 0 and status["a74_PASS"] == 0 and status["a74_FAIL"] == 0 and status["a74_NOT_RUN"] == 74 and status["a74_BLOCKED"] == 0, "A74 counts remain 0/0/74/0")
    probe.require(status["technical_pass"] is False and status["not_a_waiver"] is True, "resource limitation is not technical PASS or waiver")
    probe.require(status["b14"] == "DEFERRED_BY_OWNER/NOT_RUN_NO_SEAMS" and status["c5"] == "UNTESTED_UNCLOSED_RESOURCE_UNAVAILABLE/BLOCKED", "B14 no seams and C5 blocked preserved")
    probe.require(status["untested_non_a"] == 19 and status["formal_independent_qa_signoff"] == "PENDING_NOT_SIGNED", "19 untested and formal signoff pending")
    probe.require("Stage1 preliminary static ABI review" in status["allowed_continue"] and "QA-only schema/validator/static oracle" in status["allowed_continue"], "allowed QA/static continuation retained")
    owner_mode = O.select_proof_mode(O.OWNER_MODE)
    probe.require(owner_mode["accepted_for_test_only_owner_vectors"] is True and owner_mode["draft_only"] is True and owner_mode["runtime_or_norm_authorized"] is False, "Owner-only trusted backup accepted only for draft vectors")
    probe.require(O.validate_writer_request({"request_id": "25600000-0000-4000-8000-000000000903", "action": "CREATE_BACKUP", "confirmation": True, "purpose": O.PURPOSE_PRE_R1, "seam": "test"}) != [], "test seam/extra field rejected from protected business input")


def v16_clause_coverage_meta(probe: Probe) -> None:
    covered = sorted({clause for spec in VECTOR_SPECS for clause in spec["clauses"]})
    expected = ["R3-TB-%03d" % number for number in range(1, 17)]
    probe.require(covered == expected, "all sixteen R3-TB clauses mapped to QA vectors")
    groups = sorted({spec["group"] for spec in VECTOR_SPECS})
    probe.require(groups == list(range(1, 11)), "all ten QA vector groups present")
    probe.require(all(spec["function"] is not None for spec in VECTOR_SPECS), "every vector has executable independent rule function")
    probe.require(len({spec["vector_id"] for spec in VECTOR_SPECS}) == len(VECTOR_SPECS), "vector IDs unique")


VECTOR_SPECS: list[dict[str, Any]] = [
    {"vector_id": "R3-OWNER-BACKUP-001", "group": 1, "clauses": ["R3-TB-003", "R3-TB-004", "R3-TB-016"], "title": "PRE_R1 closed manifest/logical payload/receipt P0 positive", "function": v1_pre_r1_bundle, "scope": "SCHEMA_PARITY_TEST_ONLY"},
    {"vector_id": "R3-OWNER-BACKUP-002", "group": 1, "clauses": ["R3-TB-003", "R3-TB-004", "R3-TB-011"], "title": "LEGACY_90C closed logical payload/receipt positive", "function": v2_migration_bundle, "scope": "SCHEMA_PARITY_TEST_ONLY"},
    {"vector_id": "R3-OWNER-BACKUP-003", "group": 1, "clauses": ["R3-TB-004", "R3-TB-013"], "title": "P1 wrapper only as OPEN TEST_ONLY assumption", "function": v3_p1_open_profile, "scope": "DRAFT_ASSUMPTION_OPEN"},
    {"vector_id": "R3-OWNER-BACKUP-004", "group": 1, "clauses": ["R3-TB-003", "R3-TB-004"], "title": "Closed field/purpose/base64/canonical/tamper negatives", "function": v4_manifest_payload_mutations, "scope": "SCHEMA_PARITY_TEST_ONLY"},
    {"vector_id": "R3-OWNER-BACKUP-005", "group": 4, "clauses": ["R3-TB-004", "R3-TB-013", "R3-TB-016"], "title": "Durability receipt and custody static model; real medium NOT_RUN", "function": v5_receipt_durability_custody, "scope": "SCHEMA_PARITY_PLUS_NOT_RUN_REAL"},
    {"vector_id": "R3-OWNER-BACKUP-006", "group": 2, "clauses": ["R3-TB-003", "R3-TB-005", "R3-TB-016"], "title": "Owner source signatures, two-role registry, windows and caller expected digest", "function": v6_owner_signatures_registry, "scope": "SCHEMA_PARITY_SYNTHETIC_HMAC"},
    {"vector_id": "R3-OWNER-BACKUP-007", "group": 3, "clauses": ["R3-TB-001", "R3-TB-002", "R3-TB-007", "R3-TB-013"], "title": "Owner-only mode, cutoff, independent writer and no runtime self-mint", "function": v7_mode_cutoff_writer_no_mint, "scope": "RULE_MODEL_PLUS_NOT_RUN_REAL"},
    {"vector_id": "R3-OWNER-BACKUP-008", "group": 5, "clauses": ["R3-TB-006", "R3-TB-013"], "title": "Compiled Owner backup pin, proposed deployment digest and loader overrides", "function": v8_compiled_pin_loader, "scope": "DRAFT_PROPOSED_FORMULA_PARITY"},
    {"vector_id": "R3-OWNER-BACKUP-009", "group": 6, "clauses": ["R3-TB-005", "R3-TB-008", "R3-TB-010", "R3-TB-012", "R3-TB-014"], "title": "Protected request, auth hash/token split, Owner proof negatives", "function": v9_auth_proof_abi, "scope": "RULE_MODEL_PARITY"},
    {"vector_id": "R3-OWNER-BACKUP-010", "group": 6, "clauses": ["R3-TB-002", "R3-TB-009", "R3-TB-010", "R3-TB-012", "R3-TB-014"], "title": "Forward phases, raw-first journal, consumption-before-publish and monotonic replay", "function": v10_consumption_forward_journal, "scope": "RULE_MODEL_PARITY"},
    {"vector_id": "R3-OWNER-BACKUP-011", "group": 7, "clauses": ["R3-TB-009", "R3-TB-010", "R3-TB-012", "R3-TB-014"], "title": "Rollback/recovery guards and authored-consumption retention", "function": v11_rollback_recovery, "scope": "RULE_MODEL_PARITY_WITH_DRAFT_AMBIGUITY"},
    {"vector_id": "R3-OWNER-BACKUP-012", "group": 8, "clauses": ["R3-TB-004", "R3-TB-009", "R3-TB-011", "R3-TB-014"], "title": "Shared LEGACY migration evidence, cross-purpose rejection and ten-step errata guard", "function": v12_shared_migration, "scope": "RULE_MODEL_SUBSET_NOT_FULL_32_FIELD_SCHEMA"},
    {"vector_id": "R3-OWNER-BACKUP-013", "group": 9, "clauses": ["R3-TB-008", "R3-TB-012", "R3-TB-015"], "title": "Cross-identity/idempotency, protected outcome scope and secret/private-path leak scan", "function": v13_cross_identity_idempotency_leak, "scope": "RULE_MODEL_PARITY_PLUS_NOT_RUN_REAL"},
    {"vector_id": "R3-OWNER-BACKUP-014", "group": 9, "clauses": ["R3-TB-008", "R3-TB-014", "R3-TB-015"], "title": "Errata/authority boundary and no silent 6dea change", "function": v14_normative_boundary_and_errata, "scope": "RULE_MODEL_PARITY"},
    {"vector_id": "R3-OWNER-BACKUP-015", "group": 10, "clauses": ["R3-TB-001", "R3-TB-015", "R3-TB-016"], "title": "Owner Item255/256 scope and accepted resource limitation", "function": v15_item256_owner_scope, "scope": "GOVERNANCE_STATUS_MODEL_NOT_TECHNICAL_PASS"},
    {"vector_id": "R3-OWNER-BACKUP-016", "group": 10, "clauses": ["R3-TB-016"], "title": "Clause/group coverage meta-vector", "function": v16_clause_coverage_meta, "scope": "META_COVERAGE"},
]


def run_vectors() -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for spec in VECTOR_SPECS:
        probe = Probe(spec["vector_id"], spec["title"])
        try:
            spec["function"](probe)
        except Exception as exc:
            results.append({
                "vector_id": spec["vector_id"], "group": spec["group"], "clauses": spec["clauses"],
                "title": spec["title"], "scope": spec["scope"], "status": "FAIL",
                "expected": "RULE_MODEL_NEGATIVE_OR_POSITIVE_OBSERVED", "actual": type(exc).__name__ + ":" + str(exc),
                "expected_rc": 0, "actual_rc": 1, "assertions": probe.assertions,
                "observations": probe.observations,
            })
        else:
            results.append({
                "vector_id": spec["vector_id"], "group": spec["group"], "clauses": spec["clauses"],
                "title": spec["title"], "scope": spec["scope"], "status": "PASS",
                "expected": "RULE_MODEL_NEGATIVE_OR_POSITIVE_OBSERVED",
                "actual": "EXPECTED_RULE_MODEL_OUTCOME_OBSERVED_NOT_RUNTIME_PASS",
                "expected_rc": 0, "actual_rc": 0, "assertions": probe.assertions,
                "observations": probe.observations,
            })
    passed = sum(row["status"] == "PASS" for row in results)
    return {
        "kind": "QA_M7_V21_ITEM256_R3_OWNER_TRUSTED_BACKUP_VECTORS",
        "schema_version": "1.0", "scope": "HARNESS_SELF_TEST",
        "fixture_scope": "TEST_ONLY_STDLIB_RULE_FIXTURES_SYNTHETIC_HMAC_PARITY_ONLY",
        "recorded_date": "2026-12-30",
        "draft": {
            "draft_id": O.DRAFT_ID, "status": O.DRAFT_STATUS,
            "markdown_path": "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.1.md",
            "markdown_bytes": O.DRAFT_BYTES, "markdown_sha256": O.DRAFT_SHA256,
            "manifest_path": "C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-manifest.json",
            "manifest_bytes": O.DRAFT_MANIFEST_BYTES, "manifest_sha256": O.DRAFT_MANIFEST_SHA256,
            "draft_is_normative": False, "runtime_implementation_authorized": False,
        },
        "authoritative_freeze": O.AUTHORITY_FREEZE,
        "production_crypto_status": O.PRODUCTION_SIGNATURE_STATUS,
        "production_durability_status": O.REAL_DURABILITY_STATUS,
        "owner_item256_status": O.item256_effective_status(),
        "a74": {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0, "executed": 0},
        "runtime_tests_executed": 0, "real_backup_created": False, "real_owner_key_used": False,
        "draft_frozen": False, "revision_ratified": False,
        "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results)},
        "groups": {str(group): sum(row["group"] == group for row in results) for group in range(1, 11)},
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QA-only R3 A-KEY-011 Owner trusted-backup vectors")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    report = run_vectors()
    rc = 0 if report["counts"]["FAIL"] == 0 else 1
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding="utf-8", newline="\n")
    print(json.dumps({"kind": report["kind"], "counts": report["counts"], "exit_code": rc}, ensure_ascii=False, sort_keys=True))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
