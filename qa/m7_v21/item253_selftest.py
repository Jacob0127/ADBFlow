"""QA-only independent T01-T15 vectors for Item253 joint addendum v1.

All keys, registry bytes, manifests and actor records in this module are
deterministic in-memory TEST_ONLY fixtures. No runtime candidate is imported or
executed, no real OS principal/key/ACL is created, and no production actor is
enrolled. PASS in this evidence means only that the QA oracle rejected or
accepted the expected synthetic vectors.
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Callable

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from . import item249_gate as G
from . import item253_actor_addendum as A


GOLDEN = {
    "actor_binding_tuple_canonical_sha256": "d4fc98c73c58b094d1bf5382fb344f076a63a52d7644c726ce65dcb07d37c621",
    "actor_binding_digest": "9e5f73ff1a86d9538820b94785e88ad3109819db0cbbfae5740ff868421cfa5d",
    "backup_source_binding_digest": "394b908bfbca9ef7a77734210cb9d0c164527b5144a3318ee60d1eeeaf0de8db",
    "registry_sha256": "d1745c5c81e34df8ffd5d79d3cc2351a886bdd3b3d8da4b8a725e4e0f3ddc06e",
    "compiled_pin_sha256": "d2853dbec7547a6d26c3d6d4bae220072813dee4917a33ec692edb8bb515d702",
    "qa_possession_nonce": "c866276593674ddadd114c5896711c9fab6fe929fae25b845269a31ccf9ef879",
    "record_core_sha256": "0f9208ff8a1394e88597a46a2b8a01d605dc31901b3a96d97d1d0c39937b85f0",
    "trust_admin_key_id": "9b69ef20c354d121637edce2e25e57540418b7a0fd7d34c0ae7d11ec75a1ca17",
    "credential_key_id": "3370cc403d0acd1d811c9fc2dffa316beb584212701074e56111513be2a57542",
    "backup_source_key_id": "9489f7683abacaf8cb1f16420a3bf1868ecf8565294d77b75d7a0e2bcde259ad",
}


class Probe:
    def __init__(self, test_id: str, title: str) -> None:
        self.test_id = test_id
        self.title = title
        self.assertions = 0
        self.observations: list[str] = []

    def require(self, condition: bool, label: str) -> None:
        self.assertions += 1
        if not condition:
            raise AssertionError(label)
        self.observations.append("OK:" + label)

    def accepted(self, errors: list[str], label: str) -> None:
        self.require(errors == [], label + ": " + json.dumps(errors[:8]))

    def rejected(self, errors: list[str], fragment: str, label: str) -> None:
        self.require(any(fragment in item for item in errors), label + ": expected " + fragment + ", got " + json.dumps(errors[:8]))


def _canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _with_registry(addendum: dict[str, Any], registry: dict[str, Any]) -> dict[str, Any]:
    clone = copy.deepcopy(addendum)
    raw = A.canonical_v1_bytes(registry)
    gen = clone["registry_generation"]
    gen["registry_raw_base64"] = base64.b64encode(raw).decode("ascii")
    gen["registry_byte_length"] = len(raw)
    gen["registry_sha256"] = _sha256(raw)
    return clone


def _consumption(fx: dict[str, Any]) -> dict[str, Any]:
    addendum = fx["addendum"]
    expected = fx["expected_live_context"]
    return {
        "subject_id": "item253-synthetic-subject-001",
        "journal_id": "item253-synthetic-journal-001",
        "actor_binding_digest": addendum["actor_binding_digest"],
        "qa_harness_ref": addendum["task_anchor"],
        "state_root_binding_digest": expected["state_root_binding_digest"],
        "installation_binding_digest": expected["installation_binding_digest"],
        "epoch_pin": expected["epoch_pin"],
        "source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS",
        "actor_kind": A.QA_ACTOR_KIND if hasattr(A, "QA_ACTOR_KIND") else "AUTHORIZED_QA_HARNESS_OPERATOR",
        "subject_raw_sha256": _sha256(b"ITEM253_SYNTHETIC_SUBJECT_RAW"),
    }


def t01(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    errors = A.validate_actor_enrollment_addendum(fx["addendum"], allow_test_only=True, now=A.TEST_ONLY_FIXED_NOW)
    probe.accepted(errors, "T01 multi-sibling TEST_ONLY addendum validates")
    registry = fx["registry"]
    entries = {entry["anchor_id"]: entry for entry in registry["entries"]}
    pinned = fx["addendum"]["registry_generation"]["pinned_anchor_ids"]
    probe.require(len(entries) == 5, "five sibling entries including RETIRED audit")
    probe.require(len({pinned[key] for key in ("owner_issuer_anchor_id", "qa_ordinary_issuer_anchor_id", "qa_backup_issuer_anchor_id", "qa_backup_source_anchor_id")}) == 4, "four active anchors have distinct IDs")
    probe.require(entries[pinned["owner_issuer_anchor_id"]]["allowed_actor_kind"] == "STATE_ROOT_OWNER", "owner ISSUER role retained")
    probe.require(entries[pinned["qa_ordinary_issuer_anchor_id"]]["allowed_authorization_source"] == "QA_TASK_OPERATOR_AUTHORIZED_HARNESS", "QA ordinary ISSUER source exact")
    probe.require(entries[pinned["qa_backup_issuer_anchor_id"]]["allowed_authorization_source"] == "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP", "QA backup ISSUER source exact")
    probe.require(entries[pinned["qa_backup_source_anchor_id"]]["anchor_kind"] == "BACKUP_SOURCE", "QA BACKUP_SOURCE role exact")
    probe.require(len(pinned["retired_audit_anchor_ids"]) == 1 and entries[pinned["retired_audit_anchor_ids"][0]]["status"] == "RETIRED", "RETIRED sibling remains audit-only")


def t02(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    addendum = fx["addendum"]
    tuple_obj = addendum["actor_binding_tuple"]
    tuple_raw = json.dumps(tuple_obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    tuple_sha = _sha256(tuple_raw)
    actor_digest = _sha256(b"adbflow.authorization.actor_binding.v2" + b"\x00" + tuple_raw)
    probe.require(tuple_sha == GOLDEN["actor_binding_tuple_canonical_sha256"], "independent fixed tuple SHA-256")
    probe.require(actor_digest == GOLDEN["actor_binding_digest"], "independent v2 domain-separated actor digest")
    probe.require(addendum["actor_binding_tuple_canonical_sha256"] == tuple_sha, "addendum tuple SHA agrees with independent recomputation")
    probe.require(addendum["actor_binding_digest"] == actor_digest, "addendum actor digest agrees with independent recomputation")
    probe.require(tuple_sha != actor_digest, "v2 domain separation changes the digest")
    probe.require(A.compute_actor_binding_digest(tuple_obj) == (tuple_sha, actor_digest), "QA compute function returns the same pair")

    proof = addendum["enrollment_proof"]
    qa_pub = serialization.load_der_public_key(base64.b64decode(addendum["credential_public_key_spki_base64"]))
    owner_pub = serialization.load_der_public_key(base64.b64decode(addendum["trust_admin_public_key_spki_base64"]))
    qp = proof["qa_possession"]
    qa_payload = b"adbflow.trust.qa_enrollment_possession.v1" + b"\x00" + _canonical({
        "record_core_sha256": proof["record_core_sha256"], "challenge_nonce": qp["challenge_nonce"],
    })
    qa_pub.verify(bytes.fromhex(qp["signature_hex"]), qa_payload, ec.ECDSA(hashes.SHA256()))
    probe.require(True, "independent QA P-256 signature verifies record hash plus nonce")
    owner_payload = b"adbflow.trust.qa_enrollment.v1" + b"\x00" + _canonical({
        "record_core": proof["record_core"], "record_core_sha256": proof["record_core_sha256"], "qa_possession": qp,
    })
    owner_pub.verify(bytes.fromhex(proof["owner_completion_signature"]["signature_hex"]), owner_payload, ec.ECDSA(hashes.SHA256()))
    probe.require(_sha256(owner_payload) == proof["owner_completion_signature"]["owner_signed_payload_sha256"], "Owner completion signature binds independent payload")

    bad_tuple = copy.deepcopy(addendum)
    bad_tuple["actor_binding_tuple"]["qa_harness_ref"] = "task_fedcba9876543210"
    probe.rejected(A.validate_actor_enrollment_addendum(bad_tuple, allow_test_only=True), "ACTOR_BINDING_V2_DIGEST_MISMATCH", "tuple field tamper rejected")
    bad_core = copy.deepcopy(addendum)
    bad_core["enrollment_proof"]["record_core"]["active_until"] = A.TEST_ONLY_ACTIVE_UNTIL
    bad_core["enrollment_proof"]["record_core"]["os_principal_id"] = "S-1-5-21-2530000000-2530000001-2530000002-9999999"
    probe.rejected(A.validate_actor_enrollment_addendum(bad_core, allow_test_only=True), "ENROLLMENT_RECORD_CORE_DISAGREES", "signed record-core tamper rejected")
    bad_qa_sig = copy.deepcopy(addendum)
    signature = bad_qa_sig["enrollment_proof"]["qa_possession"]["signature_hex"]
    bad_qa_sig["enrollment_proof"]["qa_possession"]["signature_hex"] = signature[:-1] + ("0" if signature[-1] != "0" else "1")
    probe.rejected(A.validate_actor_enrollment_addendum(bad_qa_sig, allow_test_only=True), "QA_POSSESSION_SIGNATURE_INVALID", "QA signature byte tamper rejected")
    bad_owner_sig = copy.deepcopy(addendum)
    signature2 = bad_owner_sig["enrollment_proof"]["owner_completion_signature"]["signature_hex"]
    bad_owner_sig["enrollment_proof"]["owner_completion_signature"]["signature_hex"] = signature2[:-1] + ("0" if signature2[-1] != "0" else "1")
    probe.rejected(A.validate_actor_enrollment_addendum(bad_owner_sig, allow_test_only=True), "OWNER_COMPLETION_SIGNATURE_INVALID", "Owner completion signature byte tamper rejected")
    replay = A.validate_actor_enrollment_addendum(addendum, allow_test_only=True, used_challenges={fx["qa_possession_nonce"]})
    probe.rejected(replay, "QA_CHALLENGE_NONCE_REPLAYED", "Owner fresh challenge cannot be reused")


def t03(probe: Probe) -> None:
    request = {
        "record_type": "protected_key_provisioning_request", "schema_version": "2.2",
        "contract_id": "adbflow-phase1-v2-hardened-r2", "entry_api": "adbflow.protected.virgin_key_provisioning.v1",
        "request_id": "item253-synthetic-request", "action": "INITIALIZE",
        "confirmation": "QA_FIXTURE_EXPLICIT_LOCAL_CONFIRMATION", "journal_id": "item253-synthetic-journal",
        "supplied_pin_ref": None, "never_public": True,
    }
    probe.accepted(A.validate_business_only_request(request), "closed business-only request validates")
    effect = A.request_authorization_effect(request, computed_public_digest=GOLDEN["actor_binding_digest"])
    probe.require(effect["accepted"] is True and effect["authorization_granted"] is False and effect["capability_returned"] is None and effect["state_writes"] == 0, "business request yields no caller capability or state write")
    probe.require(effect["public_digest_is_not_a_bearer_secret"] is True, "public digest is explicitly not a bearer credential")
    for key in sorted(A.OVERRIDE_KEYS):
        bad = copy.deepcopy(request)
        bad[key] = "caller-supplied"
        errors = A.validate_business_only_request(bad)
        probe.rejected(errors, "CALLER_OVERRIDE_FIELD_FORBIDDEN:" + key, "caller override rejected for " + key)
        bad_effect = A.request_authorization_effect(bad, computed_public_digest=GOLDEN["actor_binding_digest"])
        probe.require(bad_effect["accepted"] is False and bad_effect["authorization_granted"] is False and bad_effect["state_writes"] == 0, "zero authority for override " + key)


def t04(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    addendum = fx["addendum"]
    probe.rejected(A.validate_actor_enrollment_addendum(addendum), "TEST_ONLY_FIXTURE_NOT_PRODUCTION_ELIGIBLE", "default production gate rejects TEST_ONLY fixture")
    pseudo = copy.deepcopy(addendum)
    pseudo["enrollment_class"] = "PRODUCTION_TRUST_BOUNDARY"
    probe.rejected(A.validate_actor_enrollment_addendum(pseudo), "PRODUCTION_ENROLLMENT_FLAGS_OR_STATUS_INVALID", "fixture identity cannot be relabeled production")
    incomplete_attestation = {
        "attestation_kind": "EXTERNAL_PROTECTED_TRUST_ADMIN_VERIFIER", "real_os_principal_verified": True,
        "dedicated_principal_sid_verified": True, "non_exportable_key_verified": True,
        "config_root_acl_verified": True, "challenge_single_use_verified": True, "attestation_raw_sha256": "a" * 64,
    }
    pseudo["production_attestation"] = incomplete_attestation
    probe.rejected(A.validate_actor_enrollment_addendum(pseudo), "PRODUCTION_EXTERNAL_PROTECTED_VERIFIER_ATTESTATION_REQUIRED", "production attestation must separately prove trust-admin identity/key and all-sibling registry verification")
    d2 = copy.deepcopy(addendum)
    d2["fixture_id"] = "D2_TEST_FIXTURE"
    probe.rejected(A.validate_actor_enrollment_addendum(d2, allow_test_only=True), "SCHEMA:", "D2 fixture id lacks TEST_ONLY marker and is rejected")
    legacy = copy.deepcopy(addendum)
    legacy["actor_binding_digest_proof"] = {"verification_result": "VERIFIED"}
    probe.rejected(A.validate_actor_enrollment_addendum(legacy, allow_test_only=True), "SCHEMA:", "free-text VERIFIED legacy proof rejected")
    verified_text = copy.deepcopy(addendum)
    verified_text["enrollment_proof"]["qa_possession"]["verification_result"] = "VERIFIED"
    probe.rejected(A.validate_actor_enrollment_addendum(verified_text, allow_test_only=True), "SCHEMA:", "text VERIFIED field rejected by closed schema")
    forged = copy.deepcopy(addendum)
    qp = forged["enrollment_proof"]["qa_possession"]
    owner_signature = fx["keys"]["owner"].sign(
        A.qa_possession_payload(forged["enrollment_proof"]["record_core_sha256"], qp["challenge_nonce"]),
        ec.ECDSA(hashes.SHA256()),
    ).hex()
    qp["signature_hex"] = owner_signature
    probe.rejected(A.validate_actor_enrollment_addendum(forged, allow_test_only=True), "QA_POSSESSION_SIGNATURE_INVALID", "Owner cannot forge QA possession signature")
    same_key = copy.deepcopy(addendum)
    same_key["credential_key_id"] = same_key["trust_admin_key_id"]
    same_key["credential_public_key_spki_base64"] = same_key["trust_admin_public_key_spki_base64"]
    same_key["actor_binding_tuple"]["credential_key_id"] = same_key["trust_admin_key_id"]
    probe.rejected(A.validate_actor_enrollment_addendum(same_key, allow_test_only=True), "TRUST_ADMIN_AND_QA_CREDENTIAL_KEY_MUST_DIFFER", "management key cannot double as QA credential key")
    attested = copy.deepcopy(addendum)
    attested["production_attestation"] = {
        "attestation_kind": "EXTERNAL_PROTECTED_TRUST_ADMIN_VERIFIER", "real_os_principal_verified": True,
        "dedicated_principal_sid_verified": True, "non_exportable_key_verified": True,
        "config_root_acl_verified": True, "challenge_single_use_verified": True, "attestation_raw_sha256": "a" * 64,
    }
    probe.rejected(A.validate_actor_enrollment_addendum(attested, allow_test_only=True), "TEST_ONLY_FIXTURE_MUST_NOT_CARRY_PRODUCTION_ATTESTATION", "TEST_ONLY fixture cannot carry production attestation")


def t05(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    for bad_task in ("task_", "TASK_0123456789abcdef", "task_0123456", "task_" + "a" * 33, "task_0123456789abcdeg", "task_0123456789ABCDEF"):
        bad = copy.deepcopy(fx["addendum"])
        bad["task_anchor"] = bad_task
        bad["actor_binding_tuple"]["qa_harness_ref"] = bad_task
        probe.rejected(A.validate_actor_enrollment_addendum(bad, allow_test_only=True), "SCHEMA:", "strict task regex rejects " + bad_task)
    entries = fx["registry"]["entries"]
    owner_with_task = copy.deepcopy(entries[0])
    owner_with_task["qa_harness_ref"] = "task_0123456789abcdef"
    probe.rejected(A.validate_registry_entry_struct(owner_with_task), "REGISTRY_ENTRY_OWNER_OR_BL03_TASK_MUST_BE_NULL", "Owner entry must have task=null")
    qa_without_task = copy.deepcopy(entries[1])
    qa_without_task["qa_harness_ref"] = None
    probe.rejected(A.validate_registry_entry_struct(qa_without_task), "REGISTRY_ENTRY_QA_TASK_REQUIRED", "QA entry must carry strict task")
    registry = copy.deepcopy(fx["registry"])
    registry["entries"][3]["qa_harness_ref"] = "task_87654321"
    mismatched = _with_registry(fx["addendum"], registry)
    probe.rejected(A.validate_registry_generation(mismatched, now=A.TEST_ONLY_FIXED_NOW), "PINNED_ANCHOR_ROLE_SOURCE_TASK_STATUS_MISMATCH:qa_backup_source_anchor_id", "one sibling with different task blocks selection")


def t06(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    addendum = fx["addendum"]
    entries = fx["registry"]["entries"]
    wrong_actor = copy.deepcopy(entries[2])
    wrong_actor["allowed_actor_kind"] = "STATE_ROOT_OWNER"
    probe.rejected(A.validate_registry_entry_struct(wrong_actor), "REGISTRY_ENTRY_SOURCE_ACTOR_MISMATCH", "wrong actor/source pairing rejected")
    wrong_source = copy.deepcopy(entries[2])
    wrong_source["allowed_authorization_source"] = "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION"
    probe.rejected(A.validate_registry_entry_struct(wrong_source), "REGISTRY_ENTRY_SOURCE_ACTOR_MISMATCH", "QA actor cannot use Owner source")
    swapped_issuer = copy.deepcopy(entries[2])
    swapped_issuer["anchor_kind"] = "BACKUP_SOURCE"
    probe.rejected(A.validate_registry_entry_struct(swapped_issuer), "REGISTRY_BACKUP_SOURCE_REQUIRES_BACKUP_SOURCE_KIND", "ISSUER cannot silently become BACKUP_SOURCE")
    swapped_source = copy.deepcopy(entries[3])
    swapped_source["anchor_kind"] = "ISSUER"
    probe.rejected(A.validate_registry_entry_struct(swapped_source), "REGISTRY_ISSUER_MUST_NOT_HAVE_BACKUP_SOURCE_KIND", "BACKUP_SOURCE cannot silently become ISSUER")
    bad_kind = copy.deepcopy(entries[3])
    bad_kind["backup_source_kind"] = "OWNER_TRUSTED_DURABLE_BACKUP"
    probe.rejected(A.validate_registry_entry_struct(bad_kind), "REGISTRY_BACKUP_SOURCE_KIND_SOURCE_MISMATCH", "wrong backup kind rejected")
    duplicate = copy.deepcopy(fx["registry"])
    duplicate["entries"][1]["anchor_id"] = duplicate["entries"][0]["anchor_id"]
    _, dup_errors = A.parse_and_validate_registry_raw(A.canonical_v1_bytes(duplicate))
    probe.rejected(dup_errors, "REGISTRY_DUPLICATE_ANCHOR_ID", "duplicate anchor_id rejected")
    zero = copy.deepcopy(entries[1])
    zero["anchor_binding_digest"] = "0" * 64
    probe.rejected(A.validate_registry_entry_struct(zero), "REGISTRY_ENTRY_BINDING_DIGEST_INVALID", "all-zero binding rejected")
    reverse = copy.deepcopy(entries[1])
    reverse["active_until"] = reverse["active_from"]
    probe.rejected(A.validate_registry_entry_struct(reverse), "REGISTRY_ENTRY_ACTIVE_WINDOW_NOT_INCREASING", "reversed window rejected")
    revoked = copy.deepcopy(entries[1])
    revoked["status"] = "REVOKED"
    probe.rejected(A.validate_registry_entry_struct(revoked), "REGISTRY_ENTRY_STATUS_INVALID_NO_REVOKED_ENUM", "REVOKED enum is not invented in 6dea registry")
    probe.rejected(A.validate_actor_enrollment_addendum(addendum, allow_test_only=True, now=A.TEST_ONLY_ACTIVE_UNTIL), "NOW_OUTSIDE_HALF_OPEN_ACTIVE_WINDOW", "now == active_until is outside half-open window")
    probe.rejected(A.validate_actor_enrollment_addendum(addendum, allow_test_only=True, now="2026-12-30T09:59:59.000000Z"), "NOW_OUTSIDE_HALF_OPEN_ACTIVE_WINDOW", "future window is not active yet")
    probe.rejected(A.validate_actor_enrollment_addendum(addendum, allow_test_only=True, now="2026-12-31T10:00:01.000000Z"), "NOW_OUTSIDE_HALF_OPEN_ACTIVE_WINDOW", "expired enrollment rejected")
    registry = copy.deepcopy(fx["registry"])
    registry["entries"][1]["status"] = "RETIRED"
    probe.rejected(A.validate_registry_generation(_with_registry(addendum, registry), now=A.TEST_ONLY_FIXED_NOW), "PINNED_ANCHOR_ROLE_SOURCE_TASK_STATUS_MISMATCH:qa_ordinary_issuer_anchor_id", "retired pinned issuer rejected")


def t07(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    addendum = fx["addendum"]
    raw = fx["registry_raw"]
    registry = copy.deepcopy(fx["registry"])
    missing = copy.deepcopy(registry); missing.pop("never_public")
    _, err = A.parse_and_validate_registry_raw(A.canonical_v1_bytes(missing))
    probe.rejected(err, "REGISTRY_TOP_LEVEL_CLOSED_SCHEMA", "raw registry missing top field rejected")
    extra = copy.deepcopy(registry); extra["caller_override"] = True
    _, err = A.parse_and_validate_registry_raw(A.canonical_v1_bytes(extra))
    probe.rejected(err, "REGISTRY_TOP_LEVEL_CLOSED_SCHEMA", "raw registry extra field rejected")
    _, err = A.parse_and_validate_registry_raw(b'{"record_type":NaN}')
    probe.rejected(err, "REGISTRY_RAW_JSON_INVALID", "NaN registry rejected")
    duplicate_raw = b'{"record_type":"configured_trust_anchor_registry","record_type":"configured_trust_anchor_registry"}'
    _, err = A.parse_and_validate_registry_raw(duplicate_raw)
    probe.rejected(err, "REGISTRY_RAW_JSON_INVALID", "duplicate JSON key rejected")
    _, err = A.parse_and_validate_registry_raw(raw + b"\n")
    probe.rejected(err, "REGISTRY_RAW_NOT_CANONICAL_V1_BYTES", "non-canonical raw bytes rejected")
    length_bad = copy.deepcopy(addendum); length_bad["registry_generation"]["registry_byte_length"] += 1
    probe.rejected(A.validate_actor_enrollment_addendum(length_bad, allow_test_only=True), "REGISTRY_RAW_LENGTH_MISMATCH", "wrong raw length rejected")
    sha_bad = copy.deepcopy(addendum); sha_bad["registry_generation"]["registry_sha256"] = "a" * 64
    probe.rejected(A.validate_actor_enrollment_addendum(sha_bad, allow_test_only=True), "REGISTRY_RAW_SHA256_MISMATCH", "wrong raw SHA-256 rejected")
    id_bad = copy.deepcopy(addendum); id_bad["registry_generation"]["registry_id"] = "25300000-0000-4000-8000-000000000999"
    probe.rejected(A.validate_actor_enrollment_addendum(id_bad, allow_test_only=True), "REGISTRY_ID_DISAGREES_WITH_RAW_REGISTRY", "wrong registry ID rejected")
    obs_base = addendum["registry_generation"]["registry_observation"]
    mutations = {
        "acl_current_user_only": False, "owner_is_current_principal": False, "ads_count": 1,
        "hardlink_count": 2, "reparse": True, "root_escape": True, "regular_file": False,
        "pre_post_identity_match": False, "config_root_role": "STATE_ROOT",
    }
    for key, value in mutations.items():
        obs = copy.deepcopy(obs_base); obs[key] = value
        errors = A.registry_observation_errors(obs, "TEST_ONLY_FIXTURE")
        probe.require(bool(errors), "registry observation negative rejected for " + key)
    probe.rejected(A.registry_observation_errors(None, "TEST_ONLY_FIXTURE"), "REGISTRY_OBSERVATION_MISSING", "missing registry observation rejected")


def t08(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    expected = fx["expected_live_context"]
    probe.accepted(A.validate_live_context(expected, copy.deepcopy(expected)), "same protected live context accepted by QA model")
    wrong_values = [
        ("state_root_binding_digest", "f" * 64, "CROSS_ROOT_MISMATCH"),
        ("installation_binding_digest", "e" * 64, "CROSS_INSTALLATION_OR_KEY_MISMATCH"),
        ("epoch_state", "REVOKED", "CROSS_EPOCH_MISMATCH"),
        ("epoch_pin", 2, "CROSS_EPOCH_MISMATCH"),
        ("qa_harness_ref", "task_fedcba9876543210", "CROSS_TASK_OR_ACTOR_MISMATCH"),
        ("os_principal_id", "S-1-5-21-2530000000-2530000001-2530000002-9000001", "CROSS_PRINCIPAL_MISMATCH"),
        ("config_root", "TEST_ONLY_CONFIG_ROOT/OTHER", "CROSS_CONFIG_ROOT_MISMATCH"),
        ("registry_id", "25300000-0000-4000-8000-000000000998", "CROSS_REGISTRY_MISMATCH"),
        ("registry_sha256", "d" * 64, "CROSS_REGISTRY_MISMATCH"),
        ("registry_generation", 2, "STALE_REGISTRY_GENERATION_MISMATCH"),
        ("actor_binding_digest", "c" * 64, "LIVE_ACTOR_BINDING_MISMATCH"),
        ("actor_kind", "STATE_ROOT_OWNER", "LIVE_ACTOR_KIND_MISMATCH"),
    ]
    for key, value, code in wrong_values:
        live = copy.deepcopy(expected); live[key] = value
        probe.rejected(A.validate_live_context(expected, live), code, "cross-boundary context rejected for " + key)


def t09(probe: Probe) -> None:
    fx1 = A.make_test_only_fixture()
    fx2 = A.make_test_only_fixture(
        fixture_id="TEST_ONLY_QA_ITEM253_V2", registry_generation=2, generation_prefix=2,
        enrollment_id="25300000-0000-4000-8000-000000000002", registry_id="25300000-0000-4000-8000-000000000102",
        qa_harness_ref="task_253a0f1e2d3c4b5b", owner_scalar=0x253011, qa_scalar=0x253012, backup_scalar=0x253013,
        retired_anchor_id="25300000-0000-4000-8000-000000000995",
    )
    a1, a2 = fx1["addendum"], fx2["addendum"]
    m1, m2 = fx1["model_manifest"], fx2["model_manifest"]
    probe.accepted(A.validate_actor_enrollment_addendum(a1, allow_test_only=True, manifest=m1), "bound generation 1 fixture positive")
    probe.accepted(A.validate_actor_enrollment_addendum(a2, allow_test_only=True, manifest=m2), "bound generation 2 fixture positive")
    probe.require(bool(A.validate_compiled_pin(a1, fx2["registry_raw"], fx2["registry"], m2)), "old pin rejects new registry raw")
    probe.require(bool(A.validate_compiled_pin(a2, fx1["registry_raw"], fx1["registry"], m1)), "new pin rejects old registry raw")
    probe.rejected(A.validate_compiled_pin(a1, fx1["registry_raw"], fx1["registry"], m2), "POST_STAGE2_IDENTITY_CHANGED", "old pin cannot bind new build")
    registry = copy.deepcopy(fx1["registry"])
    registry["entries"].append({
        "anchor_id": "25300000-0000-4000-8000-000000000299", "anchor_kind": "ISSUER",
        "anchor_binding_digest": _sha256(b"ITEM253_LATE_ENTRY_AUDIT_ONLY"),
        "allowed_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR",
        "allowed_authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS",
        "qa_harness_ref": a1["task_anchor"], "backup_source_kind": None,
        "active_from": a1["active_from"], "active_until": a1["active_until"],
        "status": "RETIRED", "never_public": True,
    })
    new_raw = A.canonical_v1_bytes(registry)
    late_pin_errors = A.validate_compiled_pin(a1, new_raw, registry, m1)
    probe.rejected(late_pin_errors, "COMPILED_PIN_REGISTRY_RAW_SHA256_MISMATCH", "late registry entry invalidates old exact pin/hash")
    probe.rejected(late_pin_errors, "COMPILED_PIN_REGISTRY_BYTE_LENGTH_MISMATCH", "late registry edit changes raw length")
    root_bad = copy.deepcopy(a1)
    root_bad["registry_generation"]["config_root"] = "TEST_ONLY_CONFIG_ROOT/REPLACED"
    probe.rejected(A.validate_compiled_pin(root_bad, fx1["registry_raw"], fx1["registry"], m1), "COMPILED_PIN_CONFIG_ROOT_MISMATCH", "changing config root breaks compiled pin")
    changed_tree = copy.deepcopy(m1); changed_tree["candidate"]["tree"] = "f" * 40
    probe.rejected(A.validate_actor_enrollment_addendum(a1, allow_test_only=True, manifest=changed_tree), "POST_STAGE2_IDENTITY_CHANGED", "candidate tree change invalidates addendum")
    changed_wheel = copy.deepcopy(m1); changed_wheel["runtime_abi"]["wheel_or_package_inventory"][0]["sha256"] = "9" * 64
    probe.rejected(A.validate_actor_enrollment_addendum(a1, allow_test_only=True, manifest=changed_wheel), "POST_STAGE2_IDENTITY_CHANGED", "wheel inventory change invalidates addendum")
    changed_archive = copy.deepcopy(m1); changed_archive["archives"]["raw_tar"]["sha256"] = "9" * 64
    probe.rejected(A.validate_actor_enrollment_addendum(a1, allow_test_only=True, manifest=changed_archive), "POST_STAGE2_IDENTITY_CHANGED", "archive hash change invalidates addendum")
    changed_manifest = copy.deepcopy(m1); changed_manifest["runtime_abi"]["known_limitations"] = ["changed after Stage2"]
    probe.rejected(A.validate_actor_enrollment_addendum(a1, allow_test_only=True, manifest=changed_manifest), "POST_STAGE2_MANIFEST_CHANGED", "manifest core change invalidates addendum")
    rebound = A.bind_test_only_addendum_to_manifest(a1, m1)
    probe.accepted(A.validate_actor_enrollment_addendum(rebound, allow_test_only=True, manifest=m1), "TEST_ONLY helper rebinds the whole model manifest")


def t10(probe: Probe) -> None:
    fx1 = A.make_test_only_fixture()
    fx2 = A.make_test_only_fixture(
        fixture_id="TEST_ONLY_QA_ITEM253_ROTATED", registry_generation=2, generation_prefix=2,
        enrollment_id="25300000-0000-4000-8000-000000000002", registry_id="25300000-0000-4000-8000-000000000102",
        qa_harness_ref="task_253a0f1e2d3c4b5b", owner_scalar=0x253021, qa_scalar=0x253022, backup_scalar=0x253023,
        retired_anchor_id="25300000-0000-4000-8000-000000000995",
    )
    a1, a2 = fx1["addendum"], fx2["addendum"]
    probe.accepted(A.validate_actor_enrollment_addendum(a1, allow_test_only=True), "pre-rotation fixture positive")
    probe.accepted(A.validate_actor_enrollment_addendum(a2, allow_test_only=True), "new generation fixture positive")
    probe.require(a1["actor_binding_digest"] != a2["actor_binding_digest"], "rotation changes actor_binding_digest")
    probe.require(a1["credential_key_id"] != a2["credential_key_id"] and a1["trust_admin_key_id"] != a2["trust_admin_key_id"], "rotation changes QA and Owner fixture keys")
    probe.require(a1["task_anchor"] != a2["task_anchor"], "rotation allocates a new task")
    probe.require(a1["registry_generation"]["registry_id"] != a2["registry_generation"]["registry_id"], "rotation creates a new registry generation ID")
    probe.rejected(A.validate_live_context(fx2["expected_live_context"], fx1["expected_live_context"]), "CROSS_ROOT_MISMATCH", "new generation cannot accept old protected context")
    probe.rejected(A.validate_live_context(fx1["expected_live_context"], fx2["expected_live_context"]), "CROSS_ROOT_MISMATCH", "old generation cannot accept new actor")
    probe.rejected(A.validate_actor_enrollment_addendum(a1, allow_test_only=True, manifest=fx2["model_manifest"]), "POST_STAGE2_IDENTITY_CHANGED", "old addendum/preflight identity cannot bind new final build")
    probe.require(bool(A.validate_compiled_pin(a2, fx1["registry_raw"], fx1["registry"], fx2["model_manifest"])), "new pin rejects old registry")
    ledger = A.TestOnlyConsumptionLedger()
    record = _consumption(fx1)
    first = ledger.consume(record)
    snapshot = ledger.read(record["subject_id"])
    probe.require(first["status"] == "CREATED" and snapshot == record, "old journal consumption exists before rotation")
    takeover = copy.deepcopy(record)
    takeover["actor_binding_digest"] = a2["actor_binding_digest"]
    takeover_result = ledger.consume(takeover)
    probe.require(takeover_result["status"] == "REJECTED" and "actor_binding_digest" in takeover_result["reason"], "new actor cannot take over old journal")
    probe.require(ledger.read(record["subject_id"]) == snapshot, "rotation model preserves old consumption bytes")
    for forbidden in ("delete", "release", "rollback", "clear", "rotate"):
        probe.require(not hasattr(ledger, forbidden), "ledger exposes no " + forbidden + " state destruction")


def t11(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    ledger = A.TestOnlyConsumptionLedger()
    record = _consumption(fx)
    first = ledger.consume(record)
    probe.require(first == {"status": "CREATED", "reason": "FIRST_CONSUMPTION", "writes": 1}, "first consumption creates exactly one record")
    replay = ledger.consume(record)
    probe.require(replay == {"status": "IDEMPOTENT_REPLAY", "reason": "SAME_JOURNAL_EXACT_REPLAY", "writes": 0}, "same-journal exact retry is idempotent")
    snapshot = ledger.read(record["subject_id"])
    cross_journal = copy.deepcopy(record); cross_journal["journal_id"] = "item253-synthetic-journal-REPLAY"
    result = ledger.consume(cross_journal)
    probe.require(result["status"] == "REJECTED" and "CROSS_JOURNAL" in result["reason"], "different journal cannot replay subject")
    for key in ("actor_binding_digest", "qa_harness_ref", "state_root_binding_digest", "installation_binding_digest", "epoch_pin", "source", "actor_kind", "subject_raw_sha256"):
        changed = copy.deepcopy(record)
        value = changed[key]
        changed[key] = (value + "-other") if isinstance(value, str) else value + 1
        result = ledger.consume(changed)
        probe.require(result["status"] == "REJECTED" and key in result["reason"], "consumption binding change rejected: " + key)
        probe.require(ledger.read(record["subject_id"]) == snapshot, "ledger unchanged after rejected " + key)
    probe.require(not any(hasattr(ledger, name) for name in ("delete", "release", "clear", "rollback")), "append-only ledger has no delete/release API")


def t12(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    addendum = fx["addendum"]
    pinned = addendum["registry_generation"]["pinned_anchor_ids"]
    backup = addendum["backup_source_binding"]
    probe.require(pinned["qa_backup_issuer_anchor_id"] != pinned["qa_backup_source_anchor_id"], "migration issuer and source anchors differ")
    probe.require(backup["source_principal_id"] != addendum["actor_binding_tuple"]["os_principal_id"], "backup source principal differs from QA operator")
    probe.require(backup["source_key_id"] != addendum["credential_key_id"], "backup source key differs from QA issuer key")
    _, registry_errors = A.validate_registry_generation(addendum, now=A.TEST_ONLY_FIXED_NOW)
    probe.accepted(registry_errors, "role-separated migration registry positive")
    self_anchor = copy.deepcopy(addendum)
    self_anchor["registry_generation"]["pinned_anchor_ids"]["qa_backup_source_anchor_id"] = pinned["qa_backup_issuer_anchor_id"]
    probe.rejected(A.validate_registry_generation(self_anchor, now=A.TEST_ONLY_FIXED_NOW), "PINNED_ANCHOR_IDS_NOT_DISTINCT", "issuer anchor cannot self-prove as backup source")
    self_key = copy.deepcopy(addendum)
    self_key["backup_source_binding"]["source_principal_id"] = addendum["actor_binding_tuple"]["os_principal_id"]
    self_key["backup_source_binding"]["source_key_id"] = addendum["credential_key_id"]
    probe.rejected(A.validate_actor_enrollment_addendum(self_key, allow_test_only=True), "BACKUP_SOURCE_PRINCIPAL_MUST_DIFFER_FROM_QA_PRINCIPAL", "same principal/key cannot be backup source")
    source_raw = b"ITEM253_TEST_ONLY_DURABLE_BACKUP_SOURCE"
    expected = {
        "issuer_anchor_id": pinned["qa_backup_issuer_anchor_id"],
        "source_anchor_id": pinned["qa_backup_source_anchor_id"],
        "source_anchor_binding_digest": backup["backup_source_binding_digest"],
        "backup_source_kind": backup["backup_source_kind"],
        "source_principal_id": backup["source_principal_id"],
        "source_key_id": backup["source_key_id"],
        "source_byte_length": len(source_raw), "source_raw_sha256": _sha256(source_raw),
        "subject_id": "item253-migration-subject", "active_from": addendum["active_from"], "active_until": addendum["active_until"],
    }
    evidence = {
        "source_anchor_id": expected["source_anchor_id"],
        "source_anchor_binding_digest": expected["source_anchor_binding_digest"],
        "backup_source_kind": expected["backup_source_kind"],
        "source_principal_id": expected["source_principal_id"],
        "source_key_id": expected["source_key_id"],
        "source_byte_length": len(source_raw), "source_raw_sha256": _sha256(source_raw),
        "subject_id": expected["subject_id"], "active_from": expected["active_from"], "active_until": expected["active_until"],
    }
    probe.accepted(A.validate_backup_evidence_binding_model(evidence, expected, now=A.TEST_ONLY_FIXED_NOW), "independent backup evidence model positive")
    for key, value, fragment in (
        ("source_raw_sha256", "a" * 64, "SOURCE_RAW_SHA256_MISMATCH"),
        ("source_byte_length", len(source_raw) - 1, "SOURCE_BINDING_MISMATCH"),
        ("source_anchor_id", pinned["qa_backup_issuer_anchor_id"], "SOURCE_BINDING_MISMATCH"),
        ("source_anchor_binding_digest", "b" * 64, "SOURCE_BINDING_MISMATCH"),
        ("subject_id", "item253-other-subject", "SOURCE_BINDING_MISMATCH"),
        ("active_until", A.TEST_ONLY_ACTIVE_FROM, "WINDOW_NOT_INCREASING"),
    ):
        bad = copy.deepcopy(evidence); bad[key] = value
        probe.rejected(A.validate_backup_evidence_binding_model(bad, expected, now=A.TEST_ONLY_FIXED_NOW), fragment, "backup evidence source mismatch rejected: " + key)
    probe.rejected(A.validate_backup_evidence_binding_model(evidence, expected, now="2027-01-01T00:00:00.000000Z"), "OUTSIDE_HALF_OPEN_WINDOW", "expired backup evidence rejected")


def t13(probe: Probe) -> None:
    task = "task_0123456789abcdef"
    owner = {
        "actor_kind": "STATE_ROOT_OWNER", "qa_harness_ref": None,
        "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION",
        "actor_binding_digest": "1" * 64,
    }
    qa = {
        "actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "qa_harness_ref": task,
        "authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS",
        "actor_binding_digest": "2" * 64,
    }
    for entry in A.ENTRY_POLICY:
        probe.accepted(A.validate_entry_actor_context(entry, copy.deepcopy(owner)), "Owner protected entry positive: " + entry)
        probe.accepted(A.validate_entry_actor_context(entry, copy.deepcopy(qa)), "QA protected entry positive: " + entry)
        for base in (owner, qa):
            rec = copy.deepcopy(base)
            rec.update({
                "recovery": True, "evidence_kind": "RECOVERY_EVIDENCE",
                "original_actor_binding": base["actor_binding_digest"],
                "original_qtask": base["qa_harness_ref"], "original_actor_kind": base["actor_kind"],
            })
            probe.accepted(A.validate_entry_actor_context(entry, rec), "same-author recovery positive: " + entry + "/" + base["actor_kind"])
    for internal in sorted(A.INTERNAL_ONLY_ENTRIES):
        probe.rejected(A.validate_entry_actor_context(internal, copy.deepcopy(qa)), "INTERNAL_IMPLEMENTATION_PRIMITIVE_NOT_SAFE_QA_PROTECTED_ENTRY", "internal primitive is not QA protected entry: " + internal)
    ordinary_bad = copy.deepcopy(qa)
    ordinary_bad["evidence_kind"] = "RECOVERY_EVIDENCE"
    probe.rejected(A.validate_entry_actor_context("NATIVE_CLEANUP", ordinary_bad), "ORDINARY_CLEANUP_MUST_NOT_CARRY_OR_UPGRADE_RECOVERY_EVIDENCE", "ordinary cleanup cannot carry recovery evidence")
    wrong_author = copy.deepcopy(owner)
    wrong_author.update({
        "recovery": True, "evidence_kind": "RECOVERY_EVIDENCE", "original_actor_binding": "f" * 64,
        "original_qtask": None, "original_actor_kind": "STATE_ROOT_OWNER",
    })
    probe.rejected(A.validate_entry_actor_context("MIGRATION", wrong_author), "RECOVERY_MUST_BE_SAME_AUTHORING_ACTOR_TASK_ROLE", "recovery cannot change author binding")
    wrong_task = copy.deepcopy(qa)
    wrong_task.update({
        "recovery": True, "evidence_kind": "RECOVERY_EVIDENCE", "original_actor_binding": qa["actor_binding_digest"],
        "original_qtask": "task_fedcba9876543210", "original_actor_kind": qa["actor_kind"],
    })
    probe.rejected(A.validate_entry_actor_context("BOOTSTRAP", wrong_task), "RECOVERY_MUST_BE_SAME_AUTHORING_ACTOR_TASK_ROLE", "recovery cannot change task")
    owner_task = copy.deepcopy(owner); owner_task["qa_harness_ref"] = task
    probe.rejected(A.validate_entry_actor_context("PROVISION", owner_task), "OWNER_TASK_MUST_BE_NULL", "Owner protected context task must be null")
    qa_null = copy.deepcopy(qa); qa_null["qa_harness_ref"] = None
    probe.rejected(A.validate_entry_actor_context("PROVISION", qa_null), "QA_TASK_REQUIRED_STRICT", "QA protected context task required")
    durable_source = copy.deepcopy(qa)
    durable_source["authorization_source"] = "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"
    probe.rejected(A.validate_entry_actor_context("BOOTSTRAP", durable_source), "QA_SOURCE_NOT_ALLOWED_FOR_ENTRY", "durable backup source cannot impersonate ordinary local source")
    direct = copy.deepcopy(qa); direct["invocation_surface"] = "QA_ADAPTER_DIRECT_INTERNAL_PRIMITIVE"
    probe.rejected(A.validate_entry_actor_context("PROVISION", direct), "QA_ADAPTER_MUST_NOT_CALL_INTERNAL_PRIMITIVE", "QA adapter direct internal primitive rejected")


def _claims() -> dict[str, bool]:
    return {
        "all_93_pass_claimed": False, "full_runtime_gate_satisfied": False, "product_pass": False,
        "h0_pass": False, "release_pass": False, "certification_pass": False, "api37_pass": False,
        "independent_qa_signed": False,
    }


def _preflight_extensions() -> dict[str, Any]:
    return {
        "status": G.EXTENSION_REQUIRED_STATUS, "tracked_extension_ids": list(G.EXTENSION_IDS),
        "satisfied_by_6dea": False, "waiver_or_violation_cleared": False,
    }


def _stage1_manifest(fx: dict[str, Any]) -> dict[str, Any]:
    manifest = copy.deepcopy(fx["model_manifest"])
    manifest.update({
        "delivery_stage": G.STAGE1_MANIFEST, "delivery_status": G.STAGE1_STATUS,
        "stage2_actor_enrollment_ref": None,
        "abi_stability": {
            "stable_abi_for_qa_adapter_stage3": True,
            "candidate_supplies_qa_adapter_source_or_hash": False,
            "qa_adapter_authoring_stage": "STAGE3_QA_ONLY_AFTER_FINAL_BUILD",
            "breaking_abi_change_requires_new_stage1_manifest": True,
        },
        "unfrozen_extensions": {
            "status": G.EXTENSION_REQUIRED_STATUS, "tracked_extension_ids": list(G.EXTENSION_IDS),
            "satisfied_by_6dea": False, "extension_claim_under_6dea": False, "waiver_or_violation_cleared": False,
        },
        "injection_boundary": {
            "local_evidence_only_paths": [], "candidate_local_selftest_or_restart_is_local_evidence_only": True,
            "recovery_child_in_production_wheel_or_import_closure": False,
            "test_only_config_root_in_production_or_qa_entry": False,
            "qa_entry_exposes_recovery_child_or_test_only_config_root": False,
            "kill_after_n_or_test_injection_entry_exposed": False, "qa_owns_external_os_process_death_only": True,
            "external_kill_evidence_tag": G.EXTERNAL_KILL_TAG, "external_kill_counts_as_b14_or_c5": False,
            "external_kill_proves_only_process_death_recovery": True,
            "external_kill_does_not_prove_power_loss_enospc_physical_durability_or_reorder": True,
        },
    })
    manifest["runtime_abi"].setdefault("import_closure", [])
    manifest["runtime_abi"].setdefault("public_entries", [])
    manifest["runtime_abi"].setdefault("protected_entries", [])
    return manifest


def _preliminary_record() -> dict[str, Any]:
    return {
        "status": G.PRELIMINARY_STATUS, "preflight_phase": "STAGE1_PRELIMINARY_ABI_PREFLIGHT",
        "readiness_status": "NOT_READY", "execution_ready": False, "a74_execution_allowed": False,
        "actor_enrollment_status": "NOT_ENROLLED_STAGE1_PRELIMINARY", "stage2_actor_enrollment": None,
        "runtime_execution_performed": False,
        "current_a74": {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0},
        "claims": _claims(), "unfrozen_extensions": _preflight_extensions(),
        "qa_only_adapter_binding": {"status": "NOT_BOUND", "adapter_spec": None},
        "checks": [{"id": item, "status": "NOT_RUN", "detail": "STAGE1_PRELIMINARY"} for item in sorted(G.REQUIRED_PREFLIGHT_CHECKS_V2)],
    }


def _final_ready_record() -> dict[str, Any]:
    return {
        "status": G.FINAL_BOUND_STATUS, "preflight_phase": "STAGE3_FINAL_READY_BOUND_PREFLIGHT",
        "readiness_status": G.FINAL_BOUND_STATUS, "execution_ready": True, "a74_execution_allowed": True,
        "actor_enrollment_status": "VERIFIED_STAGE2_ENROLLED_FINAL_BUILD",
        "stage2_actor_enrollment": {
            "qa_actor_kind": G.QA_ACTOR_KIND, "owner_only_pin_used": False,
            "owner_only_pin_can_satisfy_stage2": False, "identity_matches_final_candidate": True,
            "final_manifest_core_sha256": "a" * 64,
        },
        "runtime_execution_performed": False,
        "current_a74": {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0},
        "claims": _claims(), "unfrozen_extensions": _preflight_extensions(),
        "qa_only_adapter_binding": {
            "status": "BOUND", "adapter_spec": "qa.m7_v21.adapters.item253_fixture:create",
        },
        "abi_review": {
            "status": "PASS", "production_import_closure_and_wheel_inventory_reviewed": True,
            "production_import_closure_excludes_recovery_child_and_test_only_config_root": True,
            "candidate_local_evidence_excluded_from_production_and_qa_entry": True,
        },
        "local_evidence_exclusion": {
            "scan_result": "PASS", "checked": True,
            "declared_paths_disjoint_from_production_and_qa_entry": True,
        },
        "checks": [{"id": item, "status": "PASS", "detail": "MODEL_ONLY"} for item in sorted(G.REQUIRED_PREFLIGHT_CHECKS_V2)],
    }


def t14(probe: Probe) -> None:
    fx = A.make_test_only_fixture()
    manifest = _stage1_manifest(fx)
    probe.accepted(G.validate_manifest_extensions(manifest), "Stage1 tentative manifest model positive")
    with_addendum = copy.deepcopy(manifest); with_addendum["stage2_actor_enrollment_ref"] = {"addendum_sha256": "a" * 64}
    probe.rejected(G.validate_manifest_extensions(with_addendum), "STAGE1_TENTATIVE_MANIFEST_CANNOT_CLAIM_STAGE2_ACTOR_ENROLLMENT", "Stage1 cannot claim Stage2 addendum")
    with_adapter = copy.deepcopy(manifest); with_adapter["abi_stability"]["candidate_supplies_qa_adapter_source_or_hash"] = True
    probe.rejected(G.validate_manifest_extensions(with_adapter), "STAGE1_STABLE_ABI_STABILITY_INVALID", "Stage1 manifest cannot supply QA adapter source/hash")
    waiver = copy.deepcopy(manifest); waiver["unfrozen_extensions"]["satisfied_by_6dea"] = True
    probe.rejected(G.validate_manifest_extensions(waiver), "UNFROZEN_EXTENSION_SATISFIED_OR_WAIVER_CLAIM_FORBIDDEN", "new extension cannot be waived by 6dea")

    prelim = _preliminary_record()
    probe.accepted(G.validate_preflight_semantics(prelim), "Stage1 preliminary NOT_READY/NOT_BOUND model positive")
    bad_prelim = copy.deepcopy(prelim)
    bad_prelim.update({"status": G.FINAL_BOUND_STATUS, "readiness_status": G.FINAL_BOUND_STATUS, "execution_ready": True, "a74_execution_allowed": True})
    probe.rejected(G.validate_preflight_semantics(bad_prelim), "FINAL_READY_BOUND_MUST_BE_STAGE3_PREFLIGHT", "Stage1 cannot become FINAL_READY_BOUND")
    bad_prelim_bound = copy.deepcopy(prelim)
    bad_prelim_bound["qa_only_adapter_binding"] = {"status": "BOUND", "adapter_spec": "qa.m7_v21.adapters.item253_fixture:create"}
    probe.rejected(G.validate_preflight_semantics(bad_prelim_bound), "PRELIMINARY_ADAPTER_BINDING_MUST_BE_NOT_BOUND", "Stage1 cannot be adapter BOUND")
    probe.rejected(G.validate_preflight_semantics(prelim, addendum=fx["addendum"]), "ADDENDUM_CANNOT_BE_ATTACHED_TO_PRELIMINARY_RECORD", "Stage1 cannot attach Stage2 addendum")

    ready = _final_ready_record()
    probe.accepted(G.validate_preflight_semantics(ready), "Stage3 complete model is a negative control for missing checks")
    missing = copy.deepcopy(ready); missing["checks"].pop()
    probe.rejected(G.validate_preflight_semantics(missing), "PREFLIGHT_CHECK_SET_NOT_EXACT_12", "Stage3 missing one check is not ready")
    interrupted = copy.deepcopy(ready); interrupted["checks"][0]["status"] = "NOT_RUN"
    probe.rejected(G.validate_preflight_semantics(interrupted), "FINAL_READY_BOUND_REQUIRES_ALL_12_CHECKS_PASS", "Stage3 NOT_RUN check blocks readiness")
    no_review = copy.deepcopy(ready); no_review["abi_review"]["production_import_closure_and_wheel_inventory_reviewed"] = False
    probe.rejected(G.validate_preflight_semantics(no_review), "FINAL_READY_BOUND_REQUIRES_STATIC_ABI", "Stage3 missing static ABI review blocks readiness")
    no_adapter = copy.deepcopy(ready); no_adapter["qa_only_adapter_binding"] = {"status": "NOT_BOUND", "adapter_spec": None}
    probe.rejected(G.validate_preflight_semantics(no_adapter), "FINAL_READY_BOUND_REQUIRES_QA_ONLY_ADAPTER_BOUND", "Stage3 missing adapter blocks readiness")
    test_only_gate = G.validate_preflight_semantics(ready, addendum=fx["addendum"])
    probe.rejected(test_only_gate, "TEST_ONLY_FIXTURE_NOT_PRODUCTION_ELIGIBLE", "TEST_ONLY fixture can never satisfy production Stage3")

    old_bound = A.bind_test_only_addendum_to_manifest(fx["addendum"], fx["model_manifest"])
    probe.accepted(A.validate_actor_enrollment_addendum(old_bound, allow_test_only=True, manifest=fx["model_manifest"]), "TEST_ONLY addendum initially binds exact model build")
    mutations = {
        "commit": lambda m: m["candidate"].update({"commit": "f" * 40}),
        "source_blob": lambda m: m["runtime_abi"].update({"source_blob_sha256": "e" * 64}),
        "wheel": lambda m: m["runtime_abi"]["wheel_or_package_inventory"][0].update({"bytes": 999}),
        "archive": lambda m: m["archives"]["git_zip"].update({"bytes": 999}),
        "manifest": lambda m: m["runtime_abi"].update({"known_limitations": ["post-Stage2 edit"]}),
    }
    for label, mutate in mutations.items():
        changed = copy.deepcopy(fx["model_manifest"]); mutate(changed)
        errors = A.validate_actor_enrollment_addendum(old_bound, allow_test_only=True, manifest=changed)
        probe.require(any("POST_STAGE2_" in item for item in errors), "post-Stage2 changed " + label + " invalidates old addendum/preflight")
    bound_ref = copy.deepcopy(fx["model_manifest"])
    bound_ref["stage2_actor_enrollment_ref"] = {
        "addendum_id": old_bound["addendum_id"], "addendum_sha256": "b" * 64,
        "actor_binding_digest": old_bound["actor_binding_digest"], "task_anchor": old_bound["task_anchor"],
        "qa_actor_kind": old_bound["qa_actor_kind"], "compiled_pin_sha256": old_bound["compiled_pin_sha256"],
        "owner_only_pin_used": False,
    }
    probe.rejected(G.validate_stage2_binding(bound_ref, old_bound, "b" * 64), "TEST_ONLY_FIXTURE_NOT_PRODUCTION_ELIGIBLE", "production Stage2 binding rejects test fixture")


def _boundary_model() -> dict[str, Any]:
    return {
        "production_entries": ["adbflow.protected.virgin_key_provisioning.v1", "adbflow.protected.key_free_bootstrap_disposition.v1"],
        "production_import_closure": ["adbflow", "adbflow.m7_bootstrap", "adbflow.m7_migration_r2"],
        "wheel_members": ["adbflow/__init__.py", "adbflow/m7_bootstrap.py"],
        "qa_entries": ["qa.m7_v21.adapters.item253_fixture:create"],
        "injection_flags": {
            "production_fault_adapter_cutpoint_schedule_caller_entry": False,
            "production_env_cli_config_injection": False, "production_test_hook_or_seam": False,
            "b_group_runtime_entry_exposed": False, "c_group_runtime_entry_exposed": False,
            "b_c_runtime_entry": "NONE", "candidate_local_selftest_or_restart_is_local_evidence_only": True,
        },
        "external_kill_evidence_tags": [
            {
                "test_id": case, "tag": A.EXTERNAL_KILL_TAG, "scope": "REAL_UNPRIVILEGED_WINDOWS",
                "performed_by": "QA_ONLY_ADAPTER_STAGE3", "candidate_hook_used": False,
                "b14_or_c5_claimed": False, "real_power_loss_claimed": False,
                "real_windows_enospc_claimed": False, "physical_durability_claimed": False,
                "storage_reorder_claimed": False, "internal_microcutpoint_hit_claimed": False, "stage": "STAGE3",
            }
            for case in ("E-LOCK-010", "D-FS-011")
        ],
    }


def t15(probe: Probe) -> None:
    model = _boundary_model()
    probe.accepted(A.validate_static_boundary_model(model), "clean static boundary and external-kill model positive")
    for key in ("production_entries", "production_import_closure", "wheel_members"):
        for token in ("adbflow.fault_inject", "adbflow.cutpoint", "adbflow.kill_after_n", "adbflow.recovery_child", "adbflow.test_only_config_root", "adbflow.adapters.test", "adbflow.schedule_inject"):
            bad = copy.deepcopy(model); bad[key].append(token)
            probe.require(bool(A.validate_static_boundary_model(bad)), "production injection/test helper rejected: " + key + "/" + token)
    bad_qa = copy.deepcopy(model); bad_qa["qa_entries"].append("qa.m7_v21.recovery_child:create")
    probe.require(bool(A.validate_static_boundary_model(bad_qa)), "QA entry exposing recovery_child rejected")
    for flag in ("production_fault_adapter_cutpoint_schedule_caller_entry", "production_env_cli_config_injection", "production_test_hook_or_seam", "b_group_runtime_entry_exposed", "c_group_runtime_entry_exposed"):
        bad = copy.deepcopy(model); bad["injection_flags"][flag] = True
        probe.require(bool(A.validate_static_boundary_model(bad)), "injection/B/C boundary flag true rejected: " + flag)
    bad_group = copy.deepcopy(model); bad_group["injection_flags"]["b_c_runtime_entry"] = "B"
    probe.require(bool(A.validate_static_boundary_model(bad_group)), "B runtime entry rejected")
    local = copy.deepcopy(model); local["injection_flags"]["candidate_local_selftest_or_restart_is_local_evidence_only"] = False
    probe.require(bool(A.validate_static_boundary_model(local)), "candidate local restart/self-test must remain local evidence only")
    for field, value in (
        ("test_id", "D-FS-004"), ("test_id", "A-KEY-009"), ("b14_or_c5_claimed", True),
        ("candidate_hook_used", True), ("real_power_loss_claimed", True),
        ("real_windows_enospc_claimed", True), ("physical_durability_claimed", True),
        ("storage_reorder_claimed", True), ("internal_microcutpoint_hit_claimed", True), ("stage", "STAGE1"),
    ):
        bad = copy.deepcopy(model); bad["external_kill_evidence_tags"][0][field] = value
        probe.require(bool(A.validate_static_boundary_model(bad)), "external kill misuse rejected: " + field + "=" + str(value))

    manifest = copy.deepcopy(fx_for_boundary_manifest())
    probe.accepted(G.validate_test_only_impurity(manifest), "manifest static impurity scan positive")
    rec = copy.deepcopy(manifest)
    rec["runtime_abi"]["import_closure"].append({"module": "adbflow.recovery_child", "source_path": "src/adbflow/recovery_child.py", "role": "INTERNAL_RUNTIME"})
    probe.rejected(G.validate_test_only_impurity(rec), "PRODUCTION_IMPORT_CLOSURE_CONTAINS_RECOVERY_CHILD", "recovery_child rejected from production import closure")
    wheel = copy.deepcopy(manifest)
    wheel["runtime_abi"]["wheel_or_package_inventory"] = [{"path": "dist/adbflow_recovery_child_test.whl", "packages": ["recovery_child"]}]
    probe.rejected(G.validate_test_only_impurity(wheel), "PRODUCTION_WHEEL_OR_PACKAGE_INVENTORY", "recovery_child rejected from production wheel inventory")
    qa_entry = copy.deepcopy(manifest)
    qa_entry["runtime_abi"]["public_entries"].append({"entry_id": "RECOVERY_CHILD_QA_ENTRY", "entry_api": "adbflow.public.recovery_child.v1", "symbol_or_command": "recovery_child", "signature": "recovery_child(config_root: str)"})
    probe.rejected(G.validate_test_only_impurity(qa_entry), "QA_ENTRY_EXPOSES_RECOVERY_CHILD", "recovery_child/test CONFIG_ROOT rejected from QA entry")
    overlap = copy.deepcopy(manifest)
    overlap["runtime_abi"]["import_closure"].append({"module": "adbflow", "source_path": "src/adbflow/__init__.py"})
    overlap["injection_boundary"]["local_evidence_only_paths"] = ["src/adbflow/__init__.py"]
    probe.rejected(G.validate_test_only_impurity(overlap), "LOCAL_EVIDENCE_ONLY_PATH_OVERLAPS_PRODUCTION", "local evidence path overlapping production rejected")


def fx_for_boundary_manifest() -> dict[str, Any]:
    fx = A.make_test_only_fixture()
    manifest = copy.deepcopy(fx["model_manifest"])
    manifest["runtime_abi"].update({
        "import_closure": [{"module": "adbflow", "source_path": "src/adbflow/__init__.py", "role": "PRODUCT_RUNTIME"}],
        "public_entries": [], "protected_entries": [],
    })
    manifest["injection_boundary"] = copy.deepcopy(_stage1_manifest(fx)["injection_boundary"])
    return manifest


CASES: list[tuple[str, str, Callable[[Probe], None]]] = [
    ("T01", "multi-entry registry, role selection, RETIRED audit", t01),
    ("T02", "v2 digest, dual signatures and nonce replay", t02),
    ("T03", "caller override and non-bearer public digest", t03),
    ("T04", "TEST_ONLY/D2/VERIFIED/owner-forgery/use-of-management-key negatives", t04),
    ("T05", "strict task shape and sibling task agreement", t05),
    ("T06", "role/source/kind/window/retired negatives", t06),
    ("T07", "raw registry parsing, pin coordinates and OS observation negatives", t07),
    ("T08", "cross-root/installation/epoch/task/live-context negatives", t08),
    ("T09", "old/new pin mismatch, late entry and post-Stage2 invalidation", t09),
    ("T10", "rotation, old actor replay and audit retention model", t10),
    ("T11", "append-only monotonic consumption model", t11),
    ("T12", "issuer/source separation and backup evidence binding negatives", t12),
    ("T13", "protected entry actors and same-author recovery boundaries", t13),
    ("T14", "Stage1/Stage3 closed transitions and post-Stage2 invalidation", t14),
    ("T15", "production seam/test-helper exclusion and QA external-kill boundary", t15),
]


def run_selftest() -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for test_id, title, fn in CASES:
        probe = Probe(test_id, title)
        try:
            fn(probe)
        except Exception as exc:
            results.append({
                "test_id": test_id, "title": title, "status": "FAIL", "expected_rc": 0,
                "actual_rc": 1, "assertions": probe.assertions,
                "observations": probe.observations,
                "detail": (type(exc).__name__ + ":" + str(exc))[:500],
            })
        else:
            results.append({
                "test_id": test_id, "title": title, "status": "PASS", "expected_rc": 0,
                "actual_rc": 0, "assertions": probe.assertions,
                "observations": probe.observations, "detail": "EXPECTED_QA_NEGATIVE_OR_POSITIVE_OBSERVED",
            })
    passed = sum(row["status"] == "PASS" for row in results)
    return {
        "kind": "QA_M7_V21_ITEM253_JOINT_ADDENDUM_V1_SELFTEST",
        "schema_version": "1.0", "scope": "HARNESS_SELF_TEST",
        "fixture_scope": "TEST_ONLY_IN_MEMORY_FIXTURE_ONLY",
        "recorded_date": "2026-12-30",
        "authority_report_sha256": A.REPORT_SHA256,
        "joint_addendum_id": A.JOINT_ADDENDUM_ID,
        "runtime_tests_executed": 0, "adapter_written": False, "real_enrollment_performed": False,
        "product_runtime_pass": False, "all_93_pass_claimed": False, "full_runtime_gate_satisfied": False,
        "a74": {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0},
        "b14": {"status": "DEFERRED_BY_OWNER/NOT_RUN", "simulation_executed": False, "fault_cutpoint_seam": False},
        "c5": {"status": "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED", "resource_available": False},
        "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results)},
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QA-only Item253 joint addendum T01-T15 oracle selftest")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    report = run_selftest()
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
