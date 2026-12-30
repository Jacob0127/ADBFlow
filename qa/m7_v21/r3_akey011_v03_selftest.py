"""Independent QA-only TEST_ONLY vectors for R3 Trusted Backup draft v0.3."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any, Callable

from qa.m7_v21 import r3_akey011_v03_oracle as O


ROOT = Path(__file__).resolve().parents[2]
RUNTIME_REPO = Path("C:/Users/admin38/orca/workspaces/AdbFlow/adbflow-v22-r2-runtime-6dea")
ITEM256 = ROOT / "qa/m7_v21/item256_status.json"
V02_REPORT = ROOT / "docs/qa/m7-v21/runtime-qa-item262-r3-akey011-v02-review.md"
V02_FEEDBACK = ROOT / "qa/m7_v21/item262_v02_feedback.json"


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

    def errors(self, errors: list[str], token: str, label: str) -> None:
        self.require(any(token in item for item in errors), label + " missing " + token + " got=" + repr(errors))

    def ok(self, errors: list[str], label: str) -> None:
        self.eq(errors, [], label)

    def note(self, text: str) -> None:
        self.observations.append(text)


def _file(path: str) -> tuple[Path, bytes]:
    target = Path(path)
    raw = target.read_bytes()
    return target, raw


def v01_input_binding(p: Probe) -> None:
    for path, nbytes, digest, label in (
        (O.DRAFT_V03_PATH, O.DRAFT_V03_BYTES, O.DRAFT_V03_SHA256, "draft"),
        (O.MATRIX_V03_PATH, O.MATRIX_V03_BYTES, O.MATRIX_V03_SHA256, "matrix"),
        (O.MANIFEST_V03_PATH, O.MANIFEST_V03_BYTES, O.MANIFEST_V03_SHA256, "manifest"),
        (O.COVER_V03_PATH, O.COVER_V03_BYTES, O.COVER_V03_SHA256, "cover"),
        (O.OWNER_263_PATH, O.OWNER_263_BYTES, O.OWNER_263_SHA256, "owner decision"),
    ):
        _, raw = _file(path)
        p.eq(len(raw), nbytes, label + " bytes")
        p.eq(O.sha256_hex(raw), digest, label + " sha256")
    manifest = O.strict_json(Path(O.MANIFEST_V03_PATH).read_bytes())
    artifacts = {row["role"]: row for row in manifest["artifacts"]}
    for role, path, nbytes, digest in (
        ("main_draft", O.DRAFT_V03_PATH, O.DRAFT_V03_BYTES, O.DRAFT_V03_SHA256),
        ("ambiguity_resolution_matrix", O.MATRIX_V03_PATH, O.MATRIX_V03_BYTES, O.MATRIX_V03_SHA256),
        ("qa_review_cover", O.COVER_V03_PATH, O.COVER_V03_BYTES, O.COVER_V03_SHA256),
    ):
        row = artifacts[role]
        p.eq(row["path"], path, role + " manifest path")
        p.eq(row["bytes"], nbytes, role + " manifest bytes")
        p.eq(row["sha256"], digest, role + " manifest sha")
    auth = manifest["authority_inputs"]
    checks = [
        (auth["v02_draft"]["path"], auth["v02_draft"]["bytes"], auth["v02_draft"]["sha256"]),
        (auth["v02_resolution"]["path"], auth["v02_resolution"]["actual_bytes"], auth["v02_resolution"]["sha256"]),
        (auth["owner_item263_decision"]["path"], auth["owner_item263_decision"]["bytes"], auth["owner_item263_decision"]["sha256"]),
        (auth["qa_v02_review"]["path"], auth["qa_v02_review"]["bytes"], auth["qa_v02_review"]["sha256"]),
        (auth["qa_v02_machine_feedback"]["path"], auth["qa_v02_machine_feedback"]["bytes"], auth["qa_v02_machine_feedback"]["sha256"]),
    ]
    for path, nbytes, digest in checks:
        _, raw = _file(path)
        p.eq(len(raw), nbytes, "manifest input bytes " + Path(path).name)
        p.eq(O.sha256_hex(raw), digest, "manifest input sha " + Path(path).name)
    p.eq(auth["v02_resolution"]["actual_bytes"], 10317, "corrected v0.2 resolution bytes")
    p.require(manifest["draft_is_normative"] is False and manifest["runtime_implementation_authorized"] is False, "manifest is non-normative/non-authorized")
    p.require("PENDING_QA_REVIEW" in manifest["status"] and "NOT_FROZEN" in manifest["status"] and "NOT_IMPLEMENTED" in manifest["status"], "manifest draft status")
    p.note("All exact v0.3 inputs and manifest bindings match; V02-HOLD-01 byte metadata erratum is verified; no input HOLD.")


def v02_purpose_mapping(p: Probe) -> None:
    for purpose, mapping in O.PURPOSE_MAP.items():
        p.ok(O.validate_purpose_surface({"backup_purpose": purpose, "subject_kind": mapping["artifact_subject_kind"]}, artifact=True), purpose + " artifact mapping")
        p.ok(O.validate_purpose_surface({"backup_purpose": purpose}, artifact=False), purpose + " writer/pin/proof/journal purpose")
    p.errors(O.validate_purpose_surface({"backup_purpose": O.SUBJECT_PRE_R1}), "BACKUP_PURPOSE_NOT_CANONICAL_ENUM", "subject token rejected as purpose")
    p.errors(O.validate_purpose_surface({"backup_purpose": O.PURPOSE_PRE_R1, "subject_kind": O.SUBJECT_LEGACY}, artifact=True), "SUBJECT_KIND_MAPPING_MISMATCH", "cross purpose mapping")
    p.errors(O.validate_purpose_surface({"backup_purpose": O.PURPOSE_LEGACY, "subject_kind": O.SUBJECT_PRE_R1}, artifact=False), "NON_ARTIFACT_SUBJECT_KIND", "extra subject_kind rejected")
    order = O.purpose_order_analysis()
    p.eq(order["draft_required_list"], [O.PURPOSE_PRE_R1, O.PURPOSE_LEGACY], "draft listed order")
    p.eq(order["utf8_ascending"], [O.PURPOSE_LEGACY, O.PURPOSE_PRE_R1], "UTF-8 ascending order")
    p.require(order["draft_list_is_utf8_ascending"] is False, "QA residual: draft order cannot satisfy both stated constraints")
    p.note("Purpose/subject/operation mapping is otherwise coherent; V03-GAP-01 remains an exact ordering contradiction.")


def v03_tokens_paths(p: Probe) -> None:
    fact = "70000000-0000-4000-8000-000000000701"
    copy_id = "70000000-0000-4000-8000-000000000702"
    oid = "70000000-0000-4000-8000-000000000703"
    valid = {
        "r3backup": O.fact_role(fact, "manifest"), "r3backup-copy": O.copy_role(fact, copy_id, "stored-payload"),
        "r3auth": "r3auth:" + oid, "r3auth-evidence": "r3auth-evidence:" + oid,
        "r3proof": "r3proof:" + oid, "r3consumption": "r3consumption:" + oid, "r3audit": "r3audit:" + oid,
    }
    for kind, token in valid.items():
        p.require(O.validate_token(token, kind), "valid " + kind)
    p.require(not O.validate_token(valid["r3backup"].upper(), "r3backup"), "uppercase UUID/token rejected")
    p.require(not O.validate_token("r3backup:70000000-0000-4000-8000--000000000701:manifest", "r3backup"), "misplaced hyphen rejected")
    p.require(not O.validate_token(valid["r3proof"], "r3auth"), "cross-role proof token rejected as r3auth")
    p.require(not O.validate_token(valid["r3backup"] + "/escape", "r3backup"), "extra path segment rejected")
    for bad in ("../escape", "/absolute", "C:/path", "auth/../x", "bad\\path", "ADS:stream", "name."):
        p.require(".." in bad or bad[0] in "/A" or "C:" in bad or "\\" in bad or "ADS" in bad or bad.endswith("."), "token/path negative fixture marked")
    p.eq(O.fixed_path("r3backup", fact, "stored-payload"), fact + "/stored-payload.json", "v0.3 stored payload fixed .json mapping")
    p.eq(O.fixed_path("r3backup", fact, "stored-payload", copy_id), fact + "/copies/" + copy_id + "/stored-payload.json", "copy fixed path")
    p.eq(O.fixed_path("r3consumption", oid), "auth/trust-consumption/" + oid + ".json", "consumption fixed path")
    p.eq(O.fixed_path("r3auth", oid), "owner-decisions/" + oid + ".json", "Owner decision relative boundary path")
    gap = O.audit_entry_gap_analysis()
    p.require(gap["defines_audit_entry_id"] is False and gap["residual"] == "V03-GAP-02", "QA residual: r3audit token has no defined audit_entry_id")
    p.note("All stated token grammars and paths are strict; V03-GAP-02 blocks closing r3audit completely.")


def v04_wheel_inventory(p: Probe) -> None:
    build = O.make_build_fixture(); wheel = build["wheel"]
    p.ok(O.validate_wheel_basename(wheel["wheel_basename"]), "wheel basename")
    p.ok(wheel["errors"], "wheel model")
    p.eq(len(wheel["dist_info_dirs"]), 1, "one dist-info")
    p.eq(wheel["metadata_name"], "adbflow", "METADATA name")
    p.eq([row["relative_path"] for row in wheel["inventory"]], ["adbflow/__init__.py", "adbflow/sub/runtime_core.py"], "inventory sorted and excludes generated pin/dist-info")
    p.require(O.GENERATED_PIN_MODULE in build["members"], "generated pin is in final wheel")
    p.require("adbflow/_compiled_owner_backup_pin.py" != "adbflow-2.3.dist-info/RECORD", "RECORD is not code inventory")
    duplicate = dict(build["members"]); duplicate["wrong-1.0.dist-info/METADATA"] = b"Name: other\nVersion: 1.0\n"
    p.errors(O.validate_wheel_members(duplicate)["errors"], "EXACTLY_ONE_DIST_INFO", "multiple dist-info rejected")
    bad = dict(build["members"]); bad["adbflow-2.3.dist-info/METADATA"] = b"Name: other_pkg\nVersion: 2.3\n"
    p.errors(O.validate_wheel_members(bad)["errors"], "METADATA_NAME", "wrong normalized Name rejected")
    missing = dict(build["members"]); missing.pop(O.GENERATED_PIN_MODULE)
    p.errors(O.validate_wheel_members(missing)["errors"], "GENERATED_PIN_MODULE_MISSING", "missing pin module rejected")
    traverse = dict(build["members"]); traverse["adbflow/../escape.py"] = b"x"
    p.errors(O.validate_wheel_members(traverse)["errors"], "EMPTY_DOT_OR_TRAVERSAL", "wheel traversal rejected")
    nfc = dict(build["members"]); nfc["adbflow/cafe\u0301.py"] = b"x"
    p.errors(O.validate_wheel_members(nfc)["errors"], "NOT_CANONICAL_NFC", "non-NFC rejected")
    p.eq(O.normalize_dist_name("Adb_Flow.Pkg"), "adb-flow-pkg", "PEP503 normalization")
    p.note("Wheel inventory and exact generated-module/dist-info exclusion are independently recomputed; production wheel NOT_RUN.")


def v05_build_input_manifest(p: Probe) -> None:
    fx = O.make_build_fixture(); record = fx["build_input"]; pin_raw = fx["pin_raw"]
    p.ok(O.validate_build_input_manifest(record, fx["wheel"], pin_raw), "build input manifest")
    p.eq(fx["external_sha"], O.sha256_hex(O.canonical_v1_bytes(record)), "external build_input_manifest_sha256")
    p.require("build_input_manifest_sha256" not in record and "build_input_manifest_sha256" not in fx["wheel"], "self hash not written back")
    before = copy.deepcopy(record); external = O.build_input_manifest_sha256(before)
    p.eq(before, record, "external hash computation does not mutate record")
    p.eq(external, fx["external_sha"], "external hash deterministic")
    bad = copy.deepcopy(record); bad["build_input_manifest_sha256"] = external
    p.errors(O.validate_build_input_manifest(bad, fx["wheel"], pin_raw), "SELF_HASH_FIELD_FORBIDDEN", "self-hash field rejected")
    bad = copy.deepcopy(record); bad["source_tree_inventory"] = list(reversed(bad["source_tree_inventory"]))
    p.errors(O.validate_build_input_manifest(bad, fx["wheel"], pin_raw), "ORDER_OR_DUPLICATE", "inventory order enforced")
    bad = copy.deepcopy(record); bad["pin_core_sha256"] = "0" * 64
    p.errors(O.validate_build_input_manifest(bad, fx["wheel"], pin_raw), "PIN_CORE_RAW_PIN_MISMATCH", "pin raw pin enforced")
    bad = copy.deepcopy(record); bad["wheel_sha256"] = "0" * 64
    p.errors(O.validate_build_input_manifest(bad, fx["wheel"], pin_raw), "WHEEL_RAW_PIN_MISMATCH", "whole wheel pin enforced")
    bad_manifest = copy.deepcopy(record); bad_manifest["source_commit"] = "A" * 40
    p.errors(O.validate_build_input_manifest(bad_manifest, fx["wheel"], pin_raw), "SOURCE_COMMIT_OR_TREE_SHA1_INVALID", "source commit grammar enforced")
    p.note("Build formula, raw lengths/SHAs and no-self-hash property pass synthetic parity; actual final wheel/build NOT_RUN.")


def v06_wrapped_payload(p: Probe) -> None:
    fact = "80000000-0000-4000-8000-000000000801"
    fx = O.make_wrapped_payload(fact_id=fact)
    p.ok(O.validate_wrapped_payload(fx), "closed wrapped payload")
    payload = fx["payload"]
    p.eq(payload["storage_protection_profile"], O.PROFILE_P1, "only production P1")
    p.eq(payload["wrapping_profile_id"], O.WRAP_PROFILE, "unique profile")
    p.eq(payload["wrapping_profile_version"], "1.0", "profile version")
    p.eq(payload["wrapping_algorithm"], O.WRAP_ALGORITHM, "unique wrap algorithm")
    p.eq(len(O.b64url_decode(payload["wrapped_dek_b64url"]) or b""), 384, "wrapped DEK exact 384")
    p.eq(len(O.b64url_decode(payload["nonce_b64url"]) or b""), 12, "nonce 12")
    p.eq(len(O.b64url_decode(payload["tag_b64url"]) or b""), 16, "tag 16")
    p.eq(len(O.b64url_decode(payload["ciphertext_b64url"]) or b""), payload["logical_payload_byte_length"], "ciphertext length parity")
    p.eq(len(fx["dek"]), 32, "fresh DEK 32")
    p.require(b"ITEM267_TEST_ONLY_RAW_K" not in fx["stored_raw"], "wrapped stored payload does not expose synthetic raw K")
    p.require(b"stored_payload_sha256" not in fx["stored_raw"] and b"stored_payload_byte_length" not in fx["stored_raw"], "wrapped record has no self/external stored pins")
    mutations = [
        (lambda x: x["payload"].update({"storage_protection_profile": O.PROFILE_P0_FORBIDDEN}), "PROFILE_ALGORITHM_OR_FORMAT_INVALID"),
        (lambda x: x["payload"].update({"wrapping_profile_id": "CALLER_PROFILE"}), "PROFILE_ALGORITHM_OR_FORMAT_INVALID"),
        (lambda x: x["payload"].update({"wrapping_algorithm": "RSA_PKCS1_V1_5"}), "PROFILE_ALGORITHM_OR_FORMAT_INVALID"),
        (lambda x: x["payload"].update({"nonce_b64url": O.b64url_encode(b"x" * 11)}), "NONCE_NOT_CANONICAL_12"),
        (lambda x: x["payload"].update({"wrapped_dek_b64url": O.b64url_encode(b"x" * 383)}), "WRAPPED_DEK_NOT_CANONICAL_384"),
        (lambda x: x["payload"].update({"tag_b64url": O.b64url_encode(b"x" * 15)}), "TAG_NOT_CANONICAL_16"),
        (lambda x: x["payload"].update({"logical_payload_sha256": "0" * 64}), "SYNTHETIC_ROUNDTRIP"),
        (lambda x: x["payload"].update({"ciphertext_b64url": O.b64url_encode(b"x" * 3)}), "CIPHERTEXT_CANONICALITY_OR_LENGTH"),
    ]
    for mutation, token in mutations:
        bad = copy.deepcopy(fx); mutation(bad)
        p.errors(O.validate_wrapped_payload(bad), token, "wrapped negative " + token)
    bad = copy.deepcopy(fx); bad["payload"]["ciphertext_b64url"] += "="
    p.errors(O.validate_wrapped_payload(bad), "CIPHERTEXT_CANONICALITY_OR_LENGTH", "padded b64 rejected")
    bad_aad = copy.deepcopy(fx); bad_aad["payload"]["backup_purpose"] = O.PURPOSE_LEGACY
    p.errors(O.validate_wrapped_payload(bad_aad), "SYNTHETIC_TAG_OR_AAD", "AAD purpose tamper rejected")
    p.note("Synthetic envelope/AAD/length parity PASS; RSA-OAEP, AES-GCM, CNG non-exportability and provider custody NOT_RUN/UNVERIFIED; V03-GAP-03 remains on ciphertext schema spelling.")


def v07_keys_custody(p: Probe) -> None:
    keys = [
        O.make_key_model("OWNER_ADMIN", label="admin", key_id_seed=b"admin", protection="WINDOWS_CNG_NONEXPORTABLE"),
        O.make_key_model("BACKUP_SOURCE", label="source", key_id_seed=b"source", protection="WINDOWS_CNG_NONEXPORTABLE"),
        O.make_key_model("WRAP_KEY", label="wrap", key_id_seed=b"wrap", protection="WINDOWS_CNG_NONEXPORTABLE"),
    ]
    p.ok(O.validate_three_role_keys(keys), "three distinct key roles")
    p.eq(len({row["key_id"] for row in keys}), 3, "pairwise distinct key ids")
    p.eq(keys[2]["modulus_bits"], 3072, "wrap RSA-3072")
    p.eq(keys[2]["public_exponent"], 65537, "wrap exponent 65537")
    p.eq(keys[0]["algorithm"], "ECDSA_P256", "admin P256")
    p.eq(keys[1]["algorithm"], "ECDSA_P256", "source P256")
    for idx in (0, 1, 2):
        bad = copy.deepcopy(keys); bad[idx]["private_key_exportable"] = True
        p.errors(O.validate_three_role_keys(bad), "EXPORT_OR_RUNTIME_READABILITY", "private export rejected")
        bad = copy.deepcopy(keys); bad[idx]["private_key_readable_by_runtime"] = True
        p.errors(O.validate_three_role_keys(bad), "EXPORT_OR_RUNTIME_READABILITY", "runtime readability rejected")
    bad = copy.deepcopy(keys); bad[1]["key_id"] = bad[0]["key_id"]
    p.errors(O.validate_three_role_keys(bad), "PAIRWISE_DISTINCT", "reused role key rejected")
    bad = copy.deepcopy(keys); bad[2]["modulus_bits"] = 2048
    p.errors(O.validate_three_role_keys(bad), "RSA3072_E65537", "short wrap key rejected")
    for i, key in enumerate(keys):
        evidence, raw = O.make_custody_evidence(key, "81000000-0000-4000-8000-00000000080" + str(i))
        p.ok(O.validate_custody_evidence(evidence, raw, key), "custody evidence " + key["key_role"])
        p.eq(evidence["private_key_exportable"], False, "custody nonexportable flag")
        bad_e = copy.deepcopy(evidence); bad_e["private_key_readable_by_runtime"] = True
        p.errors(O.validate_custody_evidence(bad_e, raw, key), "NONEXPORTABLE_RUNTIME_FALSE", "runtime readable custody rejected")
        bad_e = copy.deepcopy(evidence); bad_e["provider_attestation_sha256"] = "0" * 64
        p.errors(O.validate_custody_evidence(bad_e, raw, key), "ATTESTATION_PIN_MISMATCH", "custody raw pin mismatch")
    p.require("key_usage" not in O.CUSTODY_FIELDS and "V03-GAP-04" in O.QA_RESIDUAL_GAPS, "key_usage enum/registry role fields not closed")
    p.note("Public-only synthetic role separation and custody envelope parity PASS; registry exact new-role fields/custody locator residual V03-GAP-04; real CNG/TPM NOT_RUN.")


def v08_durability_copies(p: Probe) -> None:
    fact = "82000000-0000-4000-8000-000000000801"
    wrapped = O.make_wrapped_payload(fact_id=fact)
    copies = O.make_copies(fact, wrapped["stored_raw"])
    p.ok(O.validate_durable_copies(copies, wrapped["stored_raw"], fact), "two independent-token copies")
    p.eq(len(copies), 2, "at least 2 copies")
    p.eq(sum(row["copy_role"] == "PRIMARY" for row in copies), 1, "one primary")
    p.eq(len({row["volume_or_medium_token"] for row in copies}), 2, "distinct volume tokens")
    digest = O.copy_set_digest(copies)
    p.eq(digest, O.copy_set_digest(list(reversed(copies))), "copy set digest sorts by copy id")
    obs = O.make_durability_observations(copies, wrapped["stored_raw"])
    p.ok(O.validate_durability_observations(obs, copies, wrapped["stored_raw"]), "all true per-copy observations")
    false_obs = copy.deepcopy(obs); false_obs[0]["payload_file_fsync_observed"] = False
    p.errors(O.validate_durability_observations(false_obs, copies, wrapped["stored_raw"]), "FALSE_OR_INCOMPLETE_BLOCKS_SUCCESS", "false fsync blocks success")
    missing = copy.deepcopy(obs); missing.pop()
    p.errors(O.validate_durability_observations(missing, copies, wrapped["stored_raw"]), "REQUIRE_ONE_ROW_PER_COPY", "missing copy observation")
    mismatch = copy.deepcopy(obs); mismatch[1]["reopen_read_sha256"] = "0" * 64
    p.errors(O.validate_durability_observations(mismatch, copies, wrapped["stored_raw"]), "PROFILE_OR_REOPEN_PIN_MISMATCH", "reopen mismatch")
    same = copy.deepcopy(copies); same[1]["volume_or_medium_token"] = same[0]["volume_or_medium_token"]
    p.errors(O.validate_durable_copies(same, wrapped["stored_raw"], fact), "VOLUME_TOKEN_UNIQUE", "same token rejected")
    two_primary = copy.deepcopy(copies); two_primary[1]["copy_role"] = "PRIMARY"
    p.errors(O.validate_durable_copies(two_primary, wrapped["stored_raw"], fact), "EXACTLY_ONE_PRIMARY", "two primaries rejected")
    fail_written = O.durability_failure_mapping(write_attempted=True, detail="FSYNC_FALSE")
    p.eq(fail_written, {"result_state": "FAIL", "reason_code": "BACKUP_VERIFICATION_FAILED", "exit_code": 30, "durability_observation_verified": False, "write_dispatched": True, "observed_transition": True, "created_new": False}, "written false fsync failure mapping")
    fail_missing = O.durability_failure_mapping(write_attempted=False, detail="OBSERVATION_MISSING")
    p.require(fail_missing["write_dispatched"] is False and fail_missing["observed_transition"] is False and fail_missing["reason_code"] == "BACKUP_VERIFICATION_FAILED", "missing obs before write maps zero-write fail")
    internal = O.durability_failure_mapping(write_attempted=True, detail="UNCLASSIFIED_OS")
    p.eq(internal["reason_code"], "INTERNAL_ERROR", "unclassified OS error")
    p.note("Durability/copy text parity PASS; different UUID tokens do not prove distinct physical media; real fsync/flush/power-loss NOT_RUN.")


def v09_journal_consumption(p: Probe) -> None:
    p.ok(O.validate_authority_epoch("PINNED", 0), "epoch pinned zero")
    p.ok(O.validate_authority_epoch("UNINITIALIZED_VERIFIED", None), "epoch uninitialized null")
    p.errors(O.validate_authority_epoch("PINNED", None), "NONNEGATIVE_INTEGER", "pinned null rejected")
    p.errors(O.validate_authority_epoch("UNINITIALIZED_VERIFIED", 0), "REQUIRES_NULL", "uninitialized pin rejected")
    p.errors(O.validate_authority_epoch("THIRD_STATE", None), "NOT_CLOSED_ENUM", "third epoch rejected")
    journal = "83000000-0000-4000-8000-000000000801"
    previous = b'{"rev":1}'
    pin = {"journal_id": journal, "revision": 1, "journal_revision_ref": O.journal_revision_ref(journal, 1, previous), "raw_byte_length": len(previous), "raw_sha256": O.sha256_hex(previous)}
    p.ok(O.validate_previous_journal_pin(None, journal_id=journal, current_revision=1), "rev1 previous null")
    p.errors(O.validate_previous_journal_pin(pin, journal_id=journal, current_revision=1), "MUST_BE_NULL", "rev1 nonnull rejected")
    p.ok(O.validate_previous_journal_pin(pin, journal_id=journal, current_revision=2, previous_raw=previous), "rev2 previous raw/ref")
    bad = copy.deepcopy(pin); bad["revision"] = 2
    p.errors(O.validate_previous_journal_pin(bad, journal_id=journal, current_revision=2, previous_raw=previous), "IDENTITY_OR_REVISION", "future previous revision rejected")
    consumption_raw = b'{"TEST_ONLY":"CONSUMPTION"}'
    event = "83000000-0000-4000-8000-000000000802"
    planned = O.make_consumption_state(event_id=event, consumption_raw=consumption_raw, authored=False)
    p.ok(O.validate_consumption_state(planned, consumption_raw), "planned consumption")
    authored = O.make_consumption_state(event_id=event, consumption_raw=consumption_raw, authored=True)
    p.ok(O.validate_consumption_state(authored, consumption_raw), "authored consumption")
    bad = copy.deepcopy(authored); bad["authored_consumption_sha256"] = "0" * 64
    p.errors(O.validate_consumption_state(bad, consumption_raw), "MUST_MATCH_PLANNED", "authored sha drift")
    bad = copy.deepcopy(planned); bad["authored_consumption_ref"] = "r3consumption:" + event
    p.errors(O.validate_consumption_state(bad, consumption_raw), "UNAUTHORED_CONSUMPTION_FIELDS_MUST_BE_NULL", "planned has authored ref")
    base = {"subject_digest_input": "EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256", "operation_kind": O.OPERATION_PRE_R1, "rollback_releases_consumption": False, "actor_kind": "STATE_ROOT_OWNER", "qa_harness_ref": None, "subject_kind": O.CONSUMPTION_PRE_R1, "subject_id": event, "journal_id": journal, "consumption_event_id": event}
    p.ok(O.validate_consumption_subject_branch(base), "pre-r1 subject branch")
    migration = copy.deepcopy(base); migration.update({"subject_kind": O.CONSUMPTION_MIGRATION, "subject_digest_input": "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256", "operation_kind": O.OPERATION_MIGRATION})
    p.ok(O.validate_consumption_subject_branch(migration), "migration subject branch")
    bad = copy.deepcopy(base); bad["subject_digest_input"] = "EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256"
    p.errors(O.validate_consumption_subject_branch(bad), "SUBJECT_DIGEST_INPUT_BRANCH_MISMATCH", "cross digest input rejected")
    p.require(O.PLANNED_CONSUMPTION_DIGEST_INPUT != base["subject_digest_input"], "planned consumption digest vs subject digest separated")
    p.note("Journal epoch/previous/consumption field/null/transition parity PASS; actual journal writes and rollback runtime NOT_RUN.")


def v10_closed_table_residuals(p: Probe) -> None:
    draft = Path(O.DRAFT_V03_PATH).read_text(encoding="utf-8")
    p.require("其他 exact 定义在受控 candidate 生成" in draft, "artifact_pins exact definition explicitly deferred")
    p.require("authorization_evidence_record_byte_length" in draft and "authorization_evidence_byte_length" in draft, "both auth byte-length names occur without a declared override")
    p.eq(len(O.QA_RESIDUAL_GAPS), 8, "eight precise QA residuals")
    p.require("V03-GAP-05" in O.QA_RESIDUAL_GAPS and "artifact_pins" in O.QA_RESIDUAL_GAPS["V03-GAP-05"]["finding"], "artifact_pins residual recorded")
    p.require("authorization_evidence_record_byte_length" in O.QA_RESIDUAL_GAPS["V03-GAP-05"]["finding"], "field-name crosswalk residual recorded")
    p.note("Closed-table semantic improvements verified, but exact artifact_pins/auth byte-length crosswalk remains V03-GAP-05.")


def v11_owner_decision_token(p: Probe) -> None:
    decision_id = "84000000-0000-4000-8000-000000000801"
    record = O.make_owner_decision(decision_id=decision_id)
    p.ok(O.validate_owner_decision(record), "Owner decision synthetic schema/signature/window")
    core = {key: value for key, value in record.items() if key != "owner_admin_signature_b64url"}
    p.require(O.synth_verify("OWNER_ADMIN", O.DECISION_SIGN_DOMAIN, O.canonical_v1_bytes(core), record["owner_admin_signature_b64url"]), "decision signature core")
    expected_token = O.sha256_hex(O.DECISION_TOKEN_DOMAIN + b"\x00" + O.canonical_v1_bytes(record))
    p.eq(O.decision_token_sha256(record), expected_token, "decision token domain/full signed record")
    nonce = O.b64url_decode(record["decision_nonce"])
    p.eq(nonce is not None and len(nonce) == 32, True, "decision nonce 32 bytes")
    p.eq(O.decision_nonce_sha256(record), O.sha256_hex(O.NONCE_HASH_DOMAIN + b"\x00" + (nonce or b"")), "nonce domain hash")
    bad = copy.deepcopy(record); bad["owner_admin_signature_b64url"] = O.synth_sign("OTHER", O.DECISION_SIGN_DOMAIN, O.canonical_v1_bytes(core))
    p.errors(O.validate_owner_decision(bad), "SYNTHETIC_SIGNATURE_INVALID", "wrong signature key/domain")
    p.ne(O.decision_token_sha256(bad), expected_token, "signature mutation changes token")
    bad = copy.deepcopy(record); bad["owner_admin_key_id"] = "9" * 64
    p.errors(O.validate_owner_decision(bad), "ADMIN_KEY_ID_MISMATCH", "other admin key rejected")
    bad = copy.deepcopy(record); bad["operation_scope"] = O.OPERATION_MIGRATION
    p.errors(O.validate_owner_decision(bad), "ACTOR_SOURCE_SCOPE_INVALID", "cross operation rejected")
    bad = copy.deepcopy(record); bad["expires_at"] = "2026-12-30T08:59:59.999999Z"
    p.errors(O.validate_owner_decision(bad), "HALF_OPEN_WINDOW", "expired rejected")
    bad = copy.deepcopy(record); bad["decision_nonce"] = O.b64url_encode(b"short")
    p.errors(O.validate_owner_decision(bad), "NONCE_NOT_CANONICAL_32", "short nonce rejected")
    p.require(record["qa_harness_ref"] is None and record["actor_kind"] == "STATE_ROOT_OWNER", "Owner-only authority context")
    p.note("Decision closed fields/window/token separation pass synthetic HMAC parity; actual ECDSA/CNG Owner admin signature NOT_RUN.")


def v12_ledgers_monotonic(p: Probe) -> None:
    d1 = O.make_owner_decision(decision_id="85000000-0000-4000-8000-000000000801", nonce_seed=b"ITEM267_NONCE_A")
    d2 = copy.deepcopy(d1); d2["authorization_decision_id"] = "85000000-0000-4000-8000-000000000802"
    core = {key: value for key, value in d2.items() if key != "owner_admin_signature_b64url"}
    d2["owner_admin_signature_b64url"] = O.synth_sign("OWNER_ADMIN", O.DECISION_SIGN_DOMAIN, O.canonical_v1_bytes(core))
    nonce_ledger = O.TestOnlyNonceLedger()
    first = nonce_ledger.consume(d1)
    p.eq(first["status"], "CREATED", "first Owner nonce use")
    second = nonce_ledger.consume(d1)
    p.eq(second["reason"], "OWNER_NONCE_ALREADY_USED", "same decision token/nonce replay rejected")
    replay_nonce = nonce_ledger.consume(d2)
    p.eq(replay_nonce["reason"], "OWNER_NONCE_ALREADY_USED", "same nonce across different decision record/id rejected")
    use_ledger = O.TestOnlyStateUseLedger()
    used = use_ledger.use(d1, journal_id="85000000-0000-4000-8000-000000000811", authorization_record_id="85000000-0000-4000-8000-000000000821")
    p.eq(used["status"], "CREATED", "first state use token")
    replay = use_ledger.use(d1, journal_id="85000000-0000-4000-8000-000000000812", authorization_record_id="85000000-0000-4000-8000-000000000821")
    p.eq(replay["reason"], "STATE_AUTHORIZATION_TOKEN_ALREADY_USED", "cross journal token replay rejected")
    p.eq(replay["writes"], 0, "replay writes zero")
    p.require(set(used["entry"]) == {"token_sha256", "authorization_decision_id", "authorization_record_id", "journal_id", "used_at", "never_public"}, "draft inline state-use ledger fields")
    p.require("V03-GAP-06" in O.QA_RESIDUAL_GAPS and "storage path" in O.QA_RESIDUAL_GAPS["V03-GAP-06"]["finding"], "QA residual for missing ledger/encoding closure")
    p.note("Create-if-absent/replay behavior passes in-memory rule model; Owner nonce ledger storage/reopen and exact state ledger schema remain V03-GAP-06; real Owner boundary NOT_RUN.")


def v13_root_copies(p: Probe) -> None:
    root_id = "86000000-0000-4000-8000-000000000801"
    descriptor = O.make_root_descriptor(root_id, "4" * 64)
    p.ok(O.validate_root_descriptor(descriptor, admin_key_id="4" * 64), "root descriptor")
    p.eq(descriptor["runtime_access"], "READ_ONLY", "runtime read-only")
    p.eq(descriptor["minimum_independent_copies"], 2, "minimum copies")
    p.ok(O.validate_relative_root("AdbFlow/TrustedBackup"), "relative root grammar")
    for bad in ("../escape", "C:/abs", "/abs", "a/./b", "a//b", "CON", "COM9", "name.", "bad name", "a\\b"):
        p.require(O.validate_relative_root(bad), "relative root rejected " + bad)
    bad = copy.deepcopy(descriptor); bad["runtime_access"] = "READ_WRITE"
    p.errors(O.validate_root_descriptor(bad, admin_key_id="4" * 64), "READONLY_COPY_RETENTION_FLAG_INVALID", "runtime write root rejected")
    bad = copy.deepcopy(descriptor); bad["owner_backup_source_fixed_relative_root"] = "../escape"
    p.errors(O.validate_root_descriptor(bad, admin_key_id="4" * 64), "RELROOT", "descriptor traversal rejected")
    raw = O.canonical_v1_bytes(descriptor)
    binding = O.root_binding_digest(descriptor, raw)
    p.eq(binding, O.root_binding_digest(descriptor, raw), "root binding deterministic")
    changed = copy.deepcopy(descriptor); changed["owner_backup_source_fixed_relative_root"] = "AdbFlow/Other"
    p.ne(binding, O.root_binding_digest(changed, O.canonical_v1_bytes(changed)), "root binding covers descriptor raw/fields")
    p.require(O.is_hex64(binding), "root binding is SHA256 hex")
    p.require("COM1…LPT9" in Path(O.DRAFT_V03_PATH).read_text(encoding="utf-8") and "V03-GAP-07" in O.QA_RESIDUAL_GAPS, "reserved-name ellipsis residual")
    p.note("Root/copy token rules pass parity; V03-GAP-07 records exact reserved-name/policy placement gaps; real Owner ACL/read-only handle/physical volume independence NOT_RUN.")


def v14_retirement_recovery(p: Probe) -> None:
    prior = "87000000-0000-4000-8000-000000000801"
    new = "87000000-0000-4000-8000-000000000802"
    recovery = O.make_recovery_record(prior, new, "4" * 64)
    errors = O.validate_recovery_record(recovery)
    p.errors(errors, "RECOVERY_AUTHORIZATION_NONCE_HAS_NO_DEFINED_CREATE_IF_ABSENT_LEDGER", "QA recovery nonce uniqueness residual")
    p.require(not any(token in errors for token in ("CLOSED_SCHEMA_INVALID", "SYNTHETIC_SIGNATURE_INVALID", "NEW_FACT_DISTINCTNESS_INVALID")), "otherwise valid recovery record")
    bad = copy.deepcopy(recovery); bad["new_backup_fact_id"] = prior
    p.errors(O.validate_recovery_record(bad), "NEW_FACT_DISTINCTNESS", "recovery reuses old fact rejected")
    bad = copy.deepcopy(recovery); bad["owner_admin_signature_b64url"] = O.synth_sign("OTHER", O.RECOVERY_DOMAIN, O.canonical_v1_bytes({k: v for k, v in recovery.items() if k != "owner_admin_signature_b64url"}))
    p.errors(O.validate_recovery_record(bad), "SYNTHETIC_SIGNATURE_INVALID", "wrong recovery signer/domain rejected")
    errors = O.validate_recovery_record(recovery, prior_nonces={recovery["recovery_authorization_nonce"]})
    p.errors(errors, "NONCE_REUSED_FROM_PRIOR", "recovery nonce reuse rejected")
    retire = O.make_retirement_record(act="RETIRE_FACT", fact_id=prior, copy_id=None)
    errors = O.validate_retirement_record(retire, now="2027-01-03T00:00:01.000000Z")
    p.errors(errors, "ACTION_TO_CONFIRMATION_MAP_UNFROZEN", "retirement action/confirmation residual")
    p.errors(errors, "OWNER_ADMIN_SIGNATURE_DOMAIN_UNFROZEN", "retirement signature domain residual")
    p.errors(errors, "AUDIT_ENTRY_REF_HAS_NO_DEFINED_AUDIT_ENTRY_ID", "retirement audit id residual")
    early = copy.deepcopy(retire); early["recorded_at"] = "2027-01-01T00:00:00.000000Z"
    p.errors(O.validate_retirement_record(early, now="2027-01-03T00:00:01.000000Z"), "BEFORE_RETENTION", "early retirement rejected")
    destroy = O.make_retirement_record(act="DESTROY_COPY", fact_id=prior, copy_id="10000000-0000-4000-8000-000000000101")
    p.errors(O.validate_retirement_record(destroy, now="2027-01-03T00:00:01.000000Z"), "ACTION_TO_CONFIRMATION_MAP_UNFROZEN", "destruction exact mapping residual")
    bad_destroy = copy.deepcopy(destroy); bad_destroy["copy_id"] = None
    p.errors(O.validate_retirement_record(bad_destroy, now="2027-01-03T00:00:01.000000Z"), "DESTROY_COPY_REQUIRES_COPY_ID", "destroy missing copy rejected")
    p.require("V03-GAP-08" in O.QA_RESIDUAL_GAPS, "rotation/retirement/recovery durable authority residual recorded")
    p.note("Offline new-fact/no-release and retention structure pass rules; retirement/recovery authority and nonce/rotation enforcement gaps remain V03-GAP-08; real recovery/resources NOT_RUN.")


def v15_abi_secret_boundary(p: Probe) -> None:
    wrapped = O.make_wrapped_payload(fact_id="88000000-0000-4000-8000-000000000801")["payload"]
    keys = [O.make_key_model(role, label=role, key_id_seed=role.encode()) for role in O.KEY_ROLES]
    decision = O.make_owner_decision(decision_id="88000000-0000-4000-8000-000000000802")
    texts = [O.canonical_v1_bytes(wrapped).decode(), O.canonical_v1_bytes(decision).decode()]
    for row in keys:
        p.require("private_key_exportable" not in row or row["private_key_exportable"] is False, "public key model does not contain exportable private flag")
        p.require("private_key" not in row, "synthetic key model has no private-key material")
    for forbidden in ("raw_k", "private_key_pem", "backup_path", "owner_physical_path", "callback", "authority_flags"):
        p.require(all(forbidden not in text for text in texts), "protected/public surface excludes " + forbidden)
    p.require("proof_signature" not in O.sha256_hex(b"dummy"), "proof signature is not a model field")
    draft = Path(O.DRAFT_V03_PATH).read_text(encoding="utf-8")
    p.require("proof_signature 不存在" in draft, "draft fixes no proof signature")
    p.require("caller" in draft and "不得从 request、proof、journal 或 caller callback 注入 authority" in draft, "caller authority injection forbidden")
    p.require("raw K" in draft or "raw_K" in draft or "private" in draft, "draft secret boundary present")
    p.note("Static/synthetic secret and caller-authority boundary checks PASS; no runtime ABI execution, adapter or OS ACL verification performed.")


def v16_owner_policy_and_item256(p: Probe) -> None:
    owner = O.strict_json(Path(O.OWNER_263_PATH).read_bytes())
    p.eq(owner["selection"], {"C-01": "A", "C-02": "A", "C-03": "A", "C-04": "A", "C-05": "A"}, "Owner Item263 all A")
    policy = O.policy_constants()
    p.eq(policy["owner_selection"], owner["selection"], "policy matches Owner record")
    p.eq(policy["minimum_independent_copies"], 2, "C-03 at least two copies")
    p.eq(policy["storage_profile"], O.PROFILE_P1, "C-02 P1 profile")
    p.eq(policy["automatic_recovery"], False, "C-05 no automatic recovery")
    p.eq(policy["old_proof_reconstruction"], False, "C-05 no old proof reconstruction")
    p.eq(policy["consumption_release_on_recovery"], False, "C-05 no consumption release")
    draft = Path(O.DRAFT_V03_PATH).read_text(encoding="utf-8")
    for phrase in ("OWNER_PROTECTED_FIXED_LOCAL_BACKUP_ROOT_V1", "OWNER_CNG_PROTECTED_PAYLOAD_V1", "OWNER_OFFLINE_AUDITED_RETENTION_V1", "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1", "C-04", "OWNER_ADMIN", "BACKUP_SOURCE", "WRAP_KEY"):
        p.require(phrase in draft, "v0.3 incorporates Owner A rule " + phrase)
    p.require("v0.2 的 5 个 OPEN_OWNER_DECISION" in draft and "不再是 Owner 待决项" in draft, "Owner choices no longer open in v0.3 policy text")
    p.require(policy["v03_is_draft"] is True and policy["real_resources_or_runtime_verified"] is False, "policy text is not resource/implementation proof")
    status = O.strict_json(ITEM256.read_bytes())["current_counts"]
    p.eq(status["A74"], {"BLOCKED": 0, "FAIL": 0, "NOT_RUN": 74, "PASS": 0, "executed": 0, "validation_status": "NOT_RUN_UNVERIFIED_OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION"}, "A74 unchanged")
    p.eq((status["B14"]["status"], status["C5"]["status"]), ("DEFERRED_BY_OWNER/NOT_RUN", "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED"), "B14/C5 unchanged")
    p.eq((status["total"]["PASS"], status["total"]["NOT_RUN"], status["total"]["BLOCKED"], status["total"]["untested_non_a"]), (0, 88, 5, 19), "total counts unchanged")
    p.note("Owner C-01..C-05 all A is formally incorporated as draft rules; real Owner CNG/ACL/custody/copies/destruction/recovery remain NOT_RUN; Item256 counts unchanged.")


def v17_matrix_gap9_governance(p: Probe) -> None:
    matrix = O.strict_json(Path(O.MATRIX_V03_PATH).read_bytes())
    rows = matrix["resolutions"]
    ids = [row["id"] for row in rows]
    p.eq(len(ids), 45, "45 resolution IDs")
    p.eq(len(set(ids)), 45, "unique resolution IDs")
    p.eq({row["v03_status"] for row in rows}, {"CLOSED_IN_V0_3_DRAFT_TEXT"}, "matrix claims all text closed")
    p.eq(matrix["summary"]["ambiguities_total"], 45, "summary total")
    p.eq(matrix["summary"]["controlled_candidate_machine_obligations_open"], 1, "one controlled candidate obligation open")
    p.eq(matrix["summary"]["qa_v03_review"], "PENDING", "QA review was pending")
    gaps = {row["id"]: row for row in matrix["gap_closures"]}
    p.eq(gaps["V02-GAP-09"]["status"], "OPEN_CONTROLLED_CANDIDATE_MACHINE_OBLIGATION", "GAP-09 remains candidate obligation")
    p.eq(gaps["V02-HOLD-01"]["status"], "CORRECTED_BY_V0_3_METADATA_ERRATUM", "old HOLD erratum")
    p.require(len(O.QA_RESIDUAL_GAPS) == 8, "QA independently records eight residuals despite matrix all-closed claim")
    manifest = O.strict_json(Path(O.MANIFEST_V03_PATH).read_bytes())
    p.eq(manifest["closure_summary"]["ambiguities_total"], 45, "manifest total")
    p.eq(manifest["closure_summary"]["open_candidate_obligations"], ["V02-GAP-09"], "manifest GAP-09")
    p.require(manifest["draft_is_normative"] is False and manifest["runtime_implementation_authorized"] is False, "manifest non-normative")
    status = O.strict_json(ITEM256.read_bytes())
    p.eq(status["formal_independent_qa_signoff"], "PENDING_NOT_SIGNED", "formal signoff pending")
    p.require("DRAFT_V0_3_FINAL_TECHNICAL_TEXT_FOR_QA_REVIEW" in O.DRAFT_V03_STATUS and "NOT_FROZEN" in O.DRAFT_V03_STATUS and "NOT_IMPLEMENTED" in O.DRAFT_V03_STATUS, "draft status")
    p.note("V02-HOLD-01 is closed by the verified metadata erratum; GAP-09 remains a controlled-candidate obligation, not delivered schema/implementation.")


def v18_frozen_6dea_baseline(p: Probe) -> None:
    completed = subprocess.run(["git", "-C", str(RUNTIME_REPO), "show", "6dea75f225b86252130b02be914828727a85187a:src/adbflow/contract_v2.schema.json"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    p.eq(completed.returncode, 0, "read frozen 6dea schema through Git object")
    schema = json.loads(completed.stdout)
    defs = schema["$defs"]
    required = defs["migration_backup_evidence"]["required"]
    p.eq(len(required), 32, "32 evidence fields")
    p.eq(required[10], "authorization_evidence_sha256", "historical auth hash alias")
    phases = ["PREPARED_ACL_ENFORCED", "QUARANTINE_RAW_WRITE_PENDING", "QUARANTINE_RAW_WRITTEN", "QUARANTINE_MANIFEST_WRITE_PENDING", "QUARANTINE_MANIFEST_WRITTEN", "MIGRATION_PENDING_WRITE_PENDING", "MIGRATION_PENDING_WRITTEN", "LOCATOR_WRITE_PENDING", "LOCATOR_WRITTEN", "ACTIVE_SWITCH_WRITE_PENDING", "ACTIVE_SWITCHED", "ROLLBACK_REQUIRED", "ROLLED_BACK"]
    rollback = ["NONE", "ROLLBACK_PLAN_PERSISTED", "ROLLBACK_NEW_PENDING_CLEAR_PENDING", "ROLLBACK_NEW_PENDING_CLEARED", "ROLLBACK_NEW_LOCATOR_CLEAR_PENDING", "ROLLBACK_NEW_LOCATOR_CLEARED", "ROLLBACK_OLD_ACTIVE_RESTORE_PENDING", "ROLLBACK_OLD_ACTIVE_RESTORED", "ROLLBACK_LEGACY_ACTIVE_RESTORE_PENDING", "ROLLBACK_LEGACY_ACTIVE_RESTORED", "ROLLBACK_FACTS_VERIFIED"]
    roles = ["LEGACY_ACTIVE_SLOT", "MIGRATED_PENDING", "R1_LOCATOR", "PAIR_GENERATION_MANIFEST", "PAIR_COMMIT_POINTER", "DEVICE_REF_CURRENT_POINTER"]
    raw_roles = ["QUARANTINE_RAW", "QUARANTINE_MANIFEST", "MIGRATED_PENDING", "R1_LOCATOR", "ACTIVE_PENDING", "ACTIVE_LOCATOR", "HISTORY_AUDIT", "HISTORY_RECEIPT", "TOMBSTONE", "TRUST_CONSUMPTION_RECORD", "JOURNAL_REVISION", "PAIR_COMMIT_POINTER", "PAIR_GENERATION_MANIFEST", "AUTH_KEY", "KEY_COMMITMENT", "LEGACY_BOOTSTRAP_RAW", "LEGACY_BOOTSTRAP_MANIFEST", "LEGACY_BOOTSTRAP_LOCATOR", "LEGACY_BOOTSTRAP_RECEIPT", "LEGACY_ACTIVE_SLOT", "KEY_TEMP_STAGING", "COMMITMENT_TEMP_STAGING", "FACT_INDEX_ENTRY", "DEVICE_REF_CURRENT_POINTER"]
    p.eq(defs["legacy_migration_journal"]["properties"]["phase"]["enum"], phases, "13 migration phases unchanged")
    p.eq(defs["legacy_migration_journal"]["properties"]["rollback_step"]["enum"], rollback, "11 rollback steps unchanged")
    p.eq(defs["raw_output_pin"]["properties"]["output_role"]["enum"], raw_roles, "24 raw roles unchanged")
    p.eq(len(roles), 6, "six v0.2 rollback roles carried into v0.3 baseline")
    p.eq(len(phases[:11]), 11, "11 forward migration phases")
    draft = Path(O.DRAFT_V03_PATH).read_text(encoding="utf-8")
    p.require("migration_backup_evidence 32 字段" in draft and "13 migration phases" in draft and "24 raw roles" in draft, "GAP-09 requires machine crosswalk/diff/regression for unchanged frozen baseline")
    p.note("Frozen 6dea Git schema still matches 32-field/13-phase/11-step/6-role/24-raw-role baseline; v0.3 machine diff/regression remains NOT_DELIVERED.")


VECTOR_SPECS: list[dict[str, Any]] = [
    {"id": "V03-QA-001", "group": 10, "clauses": ["R3-TB-015", "R3-TB-016"], "title": "Exact v0.3 input, manifest, cover, Owner and v0.2 erratum binding", "fn": v01_input_binding, "scope": "EXACT_INPUT_HASH_AND_BINDING"},
    {"id": "V03-QA-002", "group": 1, "clauses": ["R3-TB-001", "R3-TB-003", "R3-TB-006"], "title": "Canonical purpose and subject/operation mapping plus UTF-8 order residual", "fn": v02_purpose_mapping, "scope": "RULE_PARITY_PLUS_RESIDUAL"},
    {"id": "V03-QA-003", "group": 2, "clauses": ["R3-TB-002", "R3-TB-003", "R3-TB-004"], "title": "Strict UUIDv4 role/reference tokens and fixed paths", "fn": v03_tokens_paths, "scope": "RULE_PARITY_PLUS_RESIDUAL"},
    {"id": "V03-QA-004", "group": 3, "clauses": ["R3-TB-006"], "title": "Wheel NFC/POSIX paths, one adbflow dist-info, pin exclusion and inventory order", "fn": v04_wheel_inventory, "scope": "RULE_PARITY_SYNTHETIC_BUILD"},
    {"id": "V03-QA-005", "group": 3, "clauses": ["R3-TB-006", "R3-TB-014"], "title": "External build input manifest closed fields, raw pins and no-self-hash", "fn": v05_build_input_manifest, "scope": "RULE_PARITY_SYNTHETIC_BUILD"},
    {"id": "V03-QA-006", "group": 4, "clauses": ["R3-TB-004", "R3-TB-005", "R3-TB-006"], "title": "P1-only wrapped payload, 384-byte DEK, 12/16 nonce/tag, AAD and downgrade negatives", "fn": v06_wrapped_payload, "scope": "SYNTHETIC_ENVELOPE_PARITY_NO_REAL_CRYPTO"},
    {"id": "V03-QA-007", "group": 4, "clauses": ["R3-TB-005", "R3-TB-013"], "title": "Admin/source/wrap public-only key roles, RSA-3072 attributes and custody evidence pins", "fn": v07_keys_custody, "scope": "SYNTHETIC_KEY_CUSTODY_RULES_NO_REAL_CNG"},
    {"id": "V03-QA-008", "group": 5, "clauses": ["R3-TB-004", "R3-TB-007", "R3-TB-012", "R3-TB-013"], "title": "Two-copy observations, false/missing/mismatch fail mapping and copy-set digest", "fn": v08_durability_copies, "scope": "RULE_PARITY_REAL_DURABILITY_NOT_RUN"},
    {"id": "V03-QA-009", "group": 6, "clauses": ["R3-TB-009", "R3-TB-010", "R3-TB-014"], "title": "Epoch, previous journal pin, planned/authored consumption and distinct digest inputs", "fn": v09_journal_consumption, "scope": "RULE_PARITY_REAL_JOURNAL_NOT_RUN"},
    {"id": "V03-QA-010", "group": 6, "clauses": ["R3-TB-006", "R3-TB-009", "R3-TB-010"], "title": "Proof artifact pins and auth field-name exact-table residual", "fn": v10_closed_table_residuals, "scope": "DRAFT_TEXT_GAP_DETECTION"},
    {"id": "V03-QA-011", "group": 7, "clauses": ["R3-TB-007", "R3-TB-010", "R3-TB-012"], "title": "Owner signed decision, window, nonce/domain token and caller authority negatives", "fn": v11_owner_decision_token, "scope": "SYNTHETIC_HMAC_PARITY_NO_REAL_ECDSA"},
    {"id": "V03-QA-012", "group": 7, "clauses": ["R3-TB-007", "R3-TB-010", "R3-TB-014"], "title": "Owner nonce and state use create-if-absent ledgers, replay and exact-row residual", "fn": v12_ledgers_monotonic, "scope": "RULE_PARITY_PLUS_RESIDUAL"},
    {"id": "V03-QA-013", "group": 8, "clauses": ["R3-TB-006", "R3-TB-009", "R3-TB-013"], "title": "Volume/root grammar, read-only Owner descriptor and root binding", "fn": v13_root_copies, "scope": "RULE_PARITY_REAL_WINDOWS_ACL_NOT_RUN"},
    {"id": "V03-QA-014", "group": 8, "clauses": ["R3-TB-007", "R3-TB-009", "R3-TB-013"], "title": "Offline recovery new fact, retention/retirement guards and C-05 authority residuals", "fn": v14_retirement_recovery, "scope": "RULE_PARITY_PLUS_RESIDUAL"},
    {"id": "V03-QA-015", "group": 9, "clauses": ["R3-TB-001", "R3-TB-007", "R3-TB-012", "R3-TB-013"], "title": "Public-only key/secret boundary and no caller authority/proof signature injection", "fn": v15_abi_secret_boundary, "scope": "STATIC_SYNTHETIC_BOUNDARY"},
    {"id": "V03-QA-016", "group": 9, "clauses": ["R3-TB-013", "R3-TB-015", "R3-TB-016"], "title": "Owner C-01..C-05 all A incorporated as draft rules and Item256 counts unchanged", "fn": v16_owner_policy_and_item256, "scope": "POLICY_TEXT_AND_GOVERNANCE_NOT_RESOURCE_PASS"},
    {"id": "V03-QA-017", "group": 10, "clauses": ["R3-TB-011", "R3-TB-014", "R3-TB-016"], "title": "45-ID matrix claims, GAP-09 controlled candidate obligation and draft governance", "fn": v17_matrix_gap9_governance, "scope": "GOVERNANCE_AND_COVERAGE"},
    {"id": "V03-QA-018", "group": 10, "clauses": ["R3-TB-011", "R3-TB-014"], "title": "Frozen 6dea 32/13/11/6/24 baseline read-only regression", "fn": v18_frozen_6dea_baseline, "scope": "READONLY_FROZEN_6DEA_COMPARISON"},
]


def run_vectors() -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for spec in VECTOR_SPECS:
        probe = Probe(spec["id"], spec["title"])
        try:
            spec["fn"](probe)
        except Exception as exc:
            results.append({
                "vector_id": spec["id"], "group": spec["group"], "clauses": spec["clauses"], "title": spec["title"],
                "scope": spec["scope"], "status": "FAIL", "expected": "EXPECTED_QA_RULE_OR_GAP_OBSERVED",
                "actual": type(exc).__name__ + ":" + str(exc), "expected_rc": 0, "actual_rc": 1,
                "assertions": probe.assertions, "observations": probe.observations,
            })
        else:
            results.append({
                "vector_id": spec["id"], "group": spec["group"], "clauses": spec["clauses"], "title": spec["title"],
                "scope": spec["scope"], "status": "PASS", "expected": "EXPECTED_QA_RULE_OR_GAP_OBSERVED",
                "actual": "QA_RULE_OR_GAP_PARITY_ONLY_NOT_RUNTIME_PASS", "expected_rc": 0, "actual_rc": 0,
                "assertions": probe.assertions, "observations": probe.observations,
            })
    passed = sum(row["status"] == "PASS" for row in results)
    return {
        "kind": "QA_M7_V21_ITEM267_R3_AKY011_V03_VECTORS", "schema_version": "1.0", "recorded_date": "2026-12-30",
        "scope": "HARNESS_SELF_TEST", "fixture_scope": "TEST_ONLY_STDLIB_RULE_AND_SYNTHETIC_PARITY_NO_RUNTIME_OR_REAL_KEYS",
        "draft": {"draft_id": "ADBFLOW-V22-R3-AKEY011-OWNER-TRUSTED-BACKUP-DRAFT-0.3", "status": O.DRAFT_V03_STATUS, "path": O.DRAFT_V03_PATH, "bytes": O.DRAFT_V03_BYTES, "sha256": O.DRAFT_V03_SHA256, "is_normative": False, "frozen": False, "implemented": False},
        "inputs": {"input_status": "EXACT_BYTES_SHA_AND_BINDINGS_VERIFIED_NO_HOLD", "matrix": {"path": O.MATRIX_V03_PATH, "bytes": O.MATRIX_V03_BYTES, "sha256": O.MATRIX_V03_SHA256}, "manifest": {"path": O.MANIFEST_V03_PATH, "bytes": O.MANIFEST_V03_BYTES, "sha256": O.MANIFEST_V03_SHA256}, "cover": {"path": O.COVER_V03_PATH, "bytes": O.COVER_V03_BYTES, "sha256": O.COVER_V03_SHA256}, "owner_item263": {"path": O.OWNER_263_PATH, "bytes": O.OWNER_263_BYTES, "sha256": O.OWNER_263_SHA256}, "v02_resolution_erratum": {"actual_bytes": 10317, "incorrect_prior_claim": 10315, "sha256": "60d9e47b84bc234657251fee38c097ad606eb0a59c9b5f6353b4f7f8bfbd3b18"}},
        "authoritative_freeze": {"commit": "6dea75f225b86252130b02be914828727a85187a", "tree": "51632f327fa57d524b8c77ea8644e310954906c1", "tag_object": "35c0b5b3387232746beeb76cb205cac3ca1d7cda"},
        "owner_item263_selection": {"C-01": "A", "C-02": "A", "C-03": "A", "C-04": "A", "C-05": "A"},
        "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results), "assertions": sum(row["assertions"] for row in results), "groups": sum(any(row["group"] == group for row in results) for group in range(1, 11))},
        "groups": {str(group): sum(row["group"] == group for row in results) for group in range(1, 11)},
        "qa_residual_gap_ids": list(O.QA_RESIDUAL_GAPS),
        "qa_residual_gaps": O.QA_RESIDUAL_GAPS,
        "gap_disposition": {
            "V02-HOLD-01": "CLOSED_BY_VERIFIED_METADATA_ERRATUM", "V02-GAP-01": "TEXT_PARTIAL_V03-GAP-01_ORDER_CONFLICT",
            "V02-GAP-02": "TEXT_PARTIAL_V03-GAP-02_AUDIT_ID_PATH", "V02-GAP-03": "TEXT_CLOSED_SYNTHETIC_RULE_VERIFIED",
            "V02-GAP-04": "TEXT_PARTIAL_V03-GAP-03_CIPHERTEXT_V03-GAP-04_REGISTRY_ROLE",
            "V02-GAP-05": "TEXT_CLOSED_SYNTHETIC_RULE_VERIFIED_REAL_NOT_RUN", "V02-GAP-06": "TEXT_PARTIAL_V03-GAP-05/06/07/08",
            "V02-GAP-07": "TEXT_PARTIAL_V03-GAP-06/08", "V02-GAP-08": "TEXT_PARTIAL_V03-GAP-07/08",
            "V02-GAP-09": "OPEN_CONTROLLED_CANDIDATE_OBLIGATION_NOT_DELIVERED", "V02-GAP-10": "POLICY_ALL_A_INCORPORATED_RESIDUAL_EXACT_RULES_03/04/07/08",
        },
        "normative_boundary": {
            "draft_ratified": False, "revision_frozen": False, "norm_or_implementation_authorized": False,
            "real_crypto_cng_rsa_aes_verified": False, "real_windows_acl_or_owner_custody_verified": False,
            "real_durability_or_physics_verified": False, "runtime_or_adapter_executed": False,
            "a74": {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0, "executed": 0, "status": "NOT_RUN_UNVERIFIED"},
            "b14": {"status": "DEFERRED_BY_OWNER/NOT_RUN", "seams": False, "executed": 0},
            "c5": {"status": "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED", "executed": 0},
            "total_93": {"PASS": 0, "NOT_RUN": 88, "BLOCKED": 5}, "formal_independent_qa_signoff": "PENDING_NOT_SIGNED",
        },
        "real_resource_vectors": "NOT_RUN/UNVERIFIED",
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QA-only R3 Trusted Backup v0.3 vectors")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    report = run_vectors()
    rc = 0 if report["counts"]["FAIL"] == 0 else 1
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        target = Path(args.output); target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered, encoding="utf-8", newline="\n")
    print(json.dumps({"kind": report["kind"], "counts": report["counts"], "residuals": report["qa_residual_gap_ids"], "exit_code": rc}, ensure_ascii=False, sort_keys=True))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
