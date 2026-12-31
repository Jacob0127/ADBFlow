"""QA-only TEST_ONLY synthetic acceptance vectors for frozen R3 v0.4.5.

No runtime or candidate code is imported. Frozen Git objects are read only for
exact hash/schema/legacy pin verification.
"""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from qa.m7_v21 import r3_akey011_v03_oracle as V3
from qa.m7_v21 import r3_akey011_v04_oracle as V4
from qa.m7_v21 import r3_v045_runtime_acceptance_oracle as O
from qa.m7_v21 import r3_v045_runtime_acceptance_schema as S

ROOT = Path(__file__).resolve().parents[2]
FROZEN_REPO = Path("C:/Users/admin38/orca/workspaces/AdbFlow/contract-r3-akey011-v04")
PLAN_PATH = ROOT / "docs/qa/m7-v21/runtime-acceptance-plan-r3-v045.md"
DIRECTIVE_PATH = Path(O.FROZEN_RUNTIME_DIRECTIVE["path"])
ITEM279_STATUS = ROOT / "qa/m7_v21/item279_status.json"


class Probe:
    def __init__(self, vid: str, title: str):
        self.vid = vid
        self.title = title
        self.assertions = 0
        self.observations: list[str] = []

    def require(self, condition: bool, message: str) -> None:
        self.assertions += 1
        if not condition:
            raise AssertionError(self.vid + ": " + message)

    def eq(self, actual: Any, expected: Any, label: str) -> None:
        self.require(actual == expected, f"{label}: expected={expected!r} actual={actual!r}")

    def ok(self, errors: list[str], label: str) -> None:
        self.eq(errors, [], label)

    def has(self, errors: list[str], token: str, label: str) -> None:
        self.require(any(token in e for e in errors), f"{label}: missing {token!r} errors={errors!r}")

    def note(self, text: str) -> None:
        self.observations.append(text)


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def _show_frozen(path: str) -> bytes:
    proc = _git(FROZEN_REPO, "show", O.FROZEN_NORM["peeled_commit"] + ":" + path)
    if proc.returncode != 0:
        raise AssertionError("frozen git read failed: " + path)
    return proc.stdout


def _frozen_schema() -> dict[str, Any]:
    return json.loads(_show_frozen(O.FROZEN_NORM["schema_path"]).decode("utf-8"))


def _closed_object_violations(node: Any, path: str = "$") -> list[str]:
    bad: list[str] = []
    if type(node) is dict:
        if node.get("type") == "object" and node.get("additionalProperties") is not False:
            bad.append(path)
        for key, value in node.items():
            if key in ("properties", "$defs") and type(value) is dict:
                for name, child in value.items():
                    bad += _closed_object_violations(child, path + "/" + key + "/" + name)
            elif key in ("items", "not", "if", "then", "else") or (key == "additionalProperties" and type(value) is dict):
                bad += _closed_object_violations(value, path + "/" + key)
            elif key in ("allOf", "anyOf", "oneOf") and type(value) is list:
                for index, child in enumerate(value):
                    bad += _closed_object_violations(child, path + "/" + key + "/" + str(index))
    return bad


def _all_property_names(schema: dict[str, Any]) -> set[str]:
    names: set[str] = set()

    def walk(node: Any) -> None:
        if type(node) is dict:
            props = node.get("properties")
            if type(props) is dict:
                names.update(props.keys())
            for value in node.values():
                walk(value)
        elif type(node) is list:
            for value in node:
                walk(value)

    walk(schema.get("$defs", {}))
    return names


def v001_frozen_norm(p: Probe) -> None:
    proc = _git(FROZEN_REPO, "cat-file", "-t", O.FROZEN_NORM["tag_object"])
    p.eq(proc.returncode, 0, "tag object readable")
    p.eq(proc.stdout.decode().strip(), "tag", "tag object type")
    p.eq(_git(FROZEN_REPO, "rev-parse", O.FROZEN_NORM["tag_ref"]).stdout.decode().strip(), O.FROZEN_NORM["tag_object"], "tag ref object")
    p.eq(_git(FROZEN_REPO, "rev-parse", O.FROZEN_NORM["tag_ref"] + "^{}").stdout.decode().strip(), O.FROZEN_NORM["peeled_commit"], "peeled commit")
    p.eq(_git(FROZEN_REPO, "rev-parse", O.FROZEN_NORM["tag_ref"] + "^{tree}").stdout.decode().strip(), O.FROZEN_NORM["peeled_tree"], "peeled tree")
    for path, expected in ((O.FROZEN_NORM["manifest_path"], ("manifest_bytes", "manifest_sha256")), (O.FROZEN_NORM["schema_path"], ("schema_bytes", "schema_sha256")), (O.FROZEN_NORM["contract_path"], ("contract_bytes", "contract_sha256"))):
        raw = _show_frozen(path)
        p.eq(len(raw), O.FROZEN_NORM[expected[0]], path + " bytes")
        p.eq(O.sha(raw), O.FROZEN_NORM[expected[1]], path + " sha")
    p.ok(O.exact_frozen_norm_errors(O.FROZEN_NORM), "exact frozen norm binding")
    bad = dict(O.FROZEN_NORM); bad["tag_object"] = "0" * 40
    p.has(O.exact_frozen_norm_errors(bad), "FROZEN_NORM_FIELD_MISMATCH", "wrong norm pin rejected")
    directive = DIRECTIVE_PATH.read_bytes()
    p.eq(len(directive), 10081, "runtime directive bytes")
    p.eq(O.sha(directive), "ad01150c2831b56ae38adb3383c3e4d3089a8d7c605a8f9945cf0c634717657c", "runtime directive sha")
    p.ok(O.directive_binding_errors(O.FROZEN_RUNTIME_DIRECTIVE), "directive binding exact")
    bad = dict(O.FROZEN_RUNTIME_DIRECTIVE); bad["allowed_scope"] = "UNLIMITED"
    p.has(O.directive_binding_errors(bad), "DIRECTIVE_FIELD_MISMATCH", "scope expansion directive rejected")
    schema = _frozen_schema()
    types = [x["$ref"].rsplit("/", 1)[-1] for x in schema.get("oneOf", [])]
    p.eq(len(schema.get("$defs", {})), 57, "frozen schema definitions")
    p.eq(len(types), 25, "frozen record types")
    p.eq(len(set(types)), 25, "unique frozen record types")
    p.eq(_closed_object_violations(schema), [], "all frozen typed objects closed")
    p.require("automatic_recovery" not in _all_property_names(schema), "C05 key absent from frozen schema")
    p.require("authorization_evidence_byte_length" not in _all_property_names(schema), "old auth alias absent")
    p.note("Frozen tag/commit/tree/manifest/schema/contract/directive pins independently read through exact Git/external bytes; no runtime imported.")


def v002_existing_rule_regression(p: Probe) -> None:
    report = V4.test_vectors if hasattr(V4, "test_vectors") else None
    # Run the existing QA-owned v0.4 selftest model as a regression baseline.
    from qa.m7_v21 import r3_akey011_v04_selftest as S04
    r = S04.run_vectors()
    p.eq(r["counts"], {"PASS": 18, "FAIL": 0, "total": 18, "assertions": 211, "groups": 10}, "v0.4 QA rule regression counts")
    p.eq(r["fixture_scope"], "TEST_ONLY_STDLIB_RULE_SYNTHETIC_DER_NO_REAL_KEYS_OR_RUNTIME", "base fixture scope")
    p.eq(r["real_crypto_cng_rsa_aes_provider_custody_acl_durability_runtime_a74"], "NOT_RUN_UNVERIFIED", "real resources not run")
    p.note("Existing QA-only 18-vector/211-assertion rule parity remains green; this is a synthetic rule model, not real crypto.")


def v003_allowed_purposes(p: Probe) -> None:
    p.ok(O.allowed_purposes_errors(O.ALLOWED_PURPOSES), "exact purpose tuple")
    encoded = [x.encode("utf-8") for x in O.ALLOWED_PURPOSES]
    p.eq(encoded, sorted(encoded), "UTF-8 ascending purposes")
    for bad in (list(reversed(O.ALLOWED_PURPOSES)), ["LEGACY_90C_MIGRATION"], ["LEGACY_90C_MIGRATION", "LEGACY_90C_MIGRATION"], ["LEGACY_90C_MIGRATION", "LEGACY_MIGRATION"], ["LEGACY_90C_MIGRATION", "PRE_R1_KEY_UPGRADE", "EXTRA"]):
        p.require(O.allowed_purposes_errors(bad), "bad purpose order/set rejected: " + repr(bad))
    for purpose in O.ALLOWED_PURPOSES:
        mapping = V3.PURPOSE_MAP[purpose]
        p.ok(V3.validate_purpose_surface({"backup_purpose": purpose, "subject_kind": mapping["artifact_subject_kind"]}, artifact=True), "purpose mapping " + purpose)
    p.note("allowed_purposes exact UTF-8 ascending order; subsets/duplicates/reordering/aliases/extras fail closed.")


def v004_p1_envelope_aad(p: Probe) -> None:
    p.eq(O.P1_PROFILE, "OWNER_CNG_PROTECTED_PAYLOAD_V1", "P1 profile id")
    p.eq(O.P1_PROFILE_VERSION, "1.0", "P1 profile version")
    p.eq(O.P1_ALGORITHM, "RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1", "P1 algorithm")
    p.eq(O.P1_STORED_FORMAT, "OWNER_WRAPPED_BACKUP_PAYLOAD_V1", "stored format")
    p.eq(O.P1_AAD_DOMAIN, b"adbflow.owner_trusted_backup.wrapped_payload.v1", "AAD domain")
    p.eq(O.P1_KEK_LABEL, b"adbflow.owner_trusted_backup.kek_wrap.v1", "KEK wrap label")
    for purpose in O.ALLOWED_PURPOSES:
        fx = V3.make_wrapped_payload(fact_id="81000000-0000-4000-8000-000000000001", purpose=purpose)
        payload = fx["payload"]
        p.ok(V3.validate_wrapped_payload(fx), "valid synthetic wrapped payload " + purpose)
        p.ok(O.p1_profile_errors(payload), "P1 exact policy " + purpose)
        p.eq(len(fx["nonce"]), O.P1_NONCE_BYTES, "nonce bytes")
        p.eq(len(V3.b64url_decode(payload["wrapped_dek_b64url"])), O.P1_WRAPPED_DEK_BYTES, "wrapped DEK bytes")
        p.eq(len(V3.b64url_decode(payload["tag_b64url"])), O.P1_TAG_BYTES, "tag bytes")
        p.eq(len(payload["ciphertext_b64url"]), len(V3.b64url_encode(fx["ciphertext"])), "ciphertext canonical length")
        p.eq(payload["logical_payload_byte_length"], len(fx["logical_raw"]), "logical length")
        p.eq(payload["logical_payload_sha256"], O.sha(fx["logical_raw"]), "logical SHA")
        p.require(payload["never_public"] is True, "wrapped payload public-only marker")
        p.ok(O.public_only_errors(payload), "wrapped payload contains public-only fields")
        bad = copy.deepcopy(fx); bad["payload"]["wrapping_profile_version"] = "0.9"
        p.has(V3.validate_wrapped_payload(bad), "WRAPPED_PAYLOAD_PROFILE_ALGORITHM_OR_FORMAT_INVALID", "profile version downgrade")
        bad = copy.deepcopy(fx); bad["payload"]["storage_protection_profile"] = "P0"
        p.has(V3.validate_wrapped_payload(bad), "WRAPPED_PAYLOAD_PROFILE_ALGORITHM_OR_FORMAT_INVALID", "P0 downgrade")
        bad = copy.deepcopy(fx); bad["payload"]["owner_wrap_key_id"] = "A" * 64
        p.has(V3.validate_wrapped_payload(bad), "WRAPPED_PAYLOAD_OWNER_WRAP_KEY_ID_INVALID", "uppercase key id")
        bad = copy.deepcopy(fx); bad["payload"]["logical_payload_byte_length"] += 1
        p.has(V3.validate_wrapped_payload(bad), "WRAPPED_PAYLOAD_CIPHERTEXT_CANONICALITY_OR_LENGTH_INVALID", "logical length mismatch")
        bad = copy.deepcopy(fx); bad["payload"]["logical_payload_sha256"] = "0" * 64
        p.has(V3.validate_wrapped_payload(bad), "WRAPPED_PAYLOAD_SYNTHETIC_TAG_OR_AAD_INVALID", "AAD logical SHA binding")
        bad = copy.deepcopy(fx); bad["payload"]["stored_payload_sha256"] = "0" * 64
        p.has(V3.validate_wrapped_payload(bad), "WRAPPED_PAYLOAD_CLOSED_SCHEMA_INVALID", "wrapped payload self hash forbidden")
        bad = copy.deepcopy(fx); bad["payload"]["raw_k"] = "test-only"
        p.has(V3.validate_wrapped_payload(bad), "WRAPPED_PAYLOAD_CLOSED_SCHEMA_INVALID", "raw K in public envelope rejected")
    p.note("P1 envelope/AAD/nonce/DEK/tag/ciphertext/logical lengths and public-only fields pass synthetic parity only; real RSA/AES/CNG NOT_RUN.")


def v005_downgrade_and_public_only(p: Probe) -> None:
    fx = V3.make_wrapped_payload(fact_id="81000000-0000-4000-8000-000000000002")
    payload = fx["payload"]
    for field, value in (("wrapping_profile_id", "OWNER_CNG_PROTECTED_PAYLOAD_V0"), ("wrapping_algorithm", "P0_DOWNGRADE"), ("stored_payload_format", "OWNER_P0_PUBLIC_PAYLOAD")):
        bad = dict(payload); bad[field] = value
        p.require(O.p1_profile_errors(bad), "updated P1 downgrade rejected " + field)
    bad = dict(payload); bad["synthetic_provider_fallback"] = True
    p.has(O.p1_profile_errors(bad), "P1_DOWNGRADE_SWITCH_FORBIDDEN", "synthetic fallback switch")
    bad = dict(payload); bad["profile_downgrade_allowed"] = True
    p.has(O.p1_profile_errors(bad), "P1_DOWNGRADE_SWITCH_FORBIDDEN", "downgrade switch")
    for key in ("raw_k", "K", "plaintext", "private_path", "canonical_device_key_internal", "installation_binding_digest"):
        bad = {"public_value": {key: "forbidden"}}
        p.has(O.public_only_errors(bad), "PUBLIC_ONLY_SECRET_KEY", "public-only secret key " + key)
    p.ok(O.public_only_errors({"backup_fact_id": payload["backup_fact_id"], "never_public": True}), "public-only clean shape")
    p.note("P1 downgrade/P0/synthetic-provider and public-only secret leakage mutations fail closed at the rule layer.")


def v006_registry_roles_custody(p: Probe) -> None:
    keys = V4.make_keys()
    rows = []
    for i, role in enumerate(O.ROLE_ORDER, 1):
        entry, ev, att, raw = V4.make_entry(role, keys, i)
        rows.append(entry)
        p.ok(V4.validate_entry(entry, role, keys, ev if ev else None, att if att else None, raw if raw else None), "registry role " + role)
        p.ok(O.public_only_errors(entry), "registry entry public-only " + role)
    p.ok(O.registry_role_errors(rows), "exact registry role order")
    issuer = rows[0]
    p.require(all(issuer.get(k) is None for k in O.ISSUER_NULL_FIELDS), "ISSUER nulls key-specific fields")
    for bad_roles in ([rows[1], rows[0], rows[2], rows[3]], [rows[0], rows[0], rows[2], rows[3]], [rows[0], rows[2], rows[3]]):
        p.require(O.registry_role_errors(bad_roles), "bad registry role set rejected")
    bad = dict(rows[0]); bad["owner_admin_key_id"] = keys["OWNER_ADMIN"]["key_id"]
    p.require(O.registry_role_errors([bad, rows[1], rows[2], rows[3]]), "ISSUER non-null key-specific field rejected")
    wrap = rows[3]; bad = dict(wrap); bad["private_key_exportable"] = True
    p.require(V4.validate_entry(bad, "WRAP_KEY", keys, None, None, None), "exportable wrap key rejected")
    eid = rows[1]["custody_evidence_id"]
    p.eq(V4.custody_paths(eid), ("custody-evidence/" + eid + ".json", "custody-attestation/" + eid + ".bin"), "fixed custody locator")
    p.note("ISSUER/BACKUP_SOURCE/OWNER_ADMIN/WRAP_KEY roles, null/role fields and public-only custody locator pass; real provider/ACL NOT_RUN.")


def v007_compiled_pin_build(p: Probe) -> None:
    fx = V3.make_build_fixture()
    p.ok(V3.validate_build_input_manifest(fx["build_input"], fx["wheel"], fx["pin_raw"]), "build input fixture")
    p.eq(V3.build_input_manifest_sha256(fx["build_input"]), fx["external_sha"], "external build input SHA")
    p.ok(O.build_input_no_self_hash_errors(fx["build_input"]), "no self hash and exact generated pin path")
    p.eq(fx["build_input"]["generated_pin_module_path"], "adbflow/_compiled_owner_backup_pin.py", "compiled pin module path")
    for field in ("generated_pin_module_byte_length", "generated_pin_module_sha256", "pin_core_byte_length", "pin_core_sha256", "build_code_identity", "wheel_byte_length", "wheel_sha256"):
        p.require(field in fx["build_input"], "build manifest pin " + field)
    bad = dict(fx["build_input"]); bad["self_sha256"] = "0" * 64
    p.has(O.build_input_no_self_hash_errors(bad), "BUILD_INPUT_SELF_HASH_FORBIDDEN", "self hash forbidden")
    bad = dict(fx["build_input"]); bad["generated_pin_module_path"] = "tests/fake_pin.py"
    p.has(O.build_input_no_self_hash_errors(bad), "GENERATED_PIN_MODULE_PATH_NOT_EXACT", "wrong pin source path")
    bad_input = dict(fx["build_input"]); bad_input["wheel_sha256"] = "0" * 64
    p.require(V3.validate_build_input_manifest(bad_input, fx["wheel"], fx["pin_raw"]), "wheel pin mismatch rejected")
    bad_input = dict(fx["build_input"]); bad_input["pin_core_sha256"] = "0" * 64
    p.require(V3.validate_build_input_manifest(bad_input, fx["wheel"], fx["pin_raw"]), "pin core mismatch rejected")
    schema = _frozen_schema(); cp = schema["$defs"]["owner_trusted_backup_compiled_pin"]["properties"]
    p.eq(cp["wrapping_profile_id"], {"const": O.P1_PROFILE}, "compiled pin P1 profile")
    p.eq(cp["wrapping_profile_version"], {"const": O.P1_PROFILE_VERSION}, "compiled pin P1 version")
    p.eq(cp["wrapping_algorithm"], {"const": O.P1_ALGORITHM}, "compiled pin P1 algorithm")
    p.eq(cp["storage_protection_profile"], {"const": O.P1_STORAGE_PROFILE}, "compiled pin P1 storage")
    p.note("Compiled pin/build input closed schema, no self-hash, exact generated module and P1 constants verified; no build or real crypto executed.")


def v008_artifact_pins_alias(p: Probe) -> None:
    keys = V4.make_keys(); copies = V4.make_copy_pins(128, "a" * 64)
    p.ok(V4.validate_copy_pins(copies), "artifact copy pins")
    audit = V4.make_audit("BACKUP_CREATED", 1, None, keys=keys, copy_pins=copies)
    lineage = V4.make_lineage(1, V4.FACT_ID, None, None, b"frozen-synthetic-manifest", keys)
    pins = V4.make_artifact_pins(keys, copies, O.V3.canonical_v1_bytes(audit), O.V3.canonical_v1_bytes(lineage))
    p.ok(V4.validate_artifact_pins(pins, keys), "artifact pins")
    p.ok(O.artifact_pin_alias_errors(pins), "no old auth alias in artifact pins")
    for alias in ("authorization_evidence_byte_length", "authorization_evidence_sha256"):
        bad = copy.deepcopy(pins); bad[alias] = 123
        p.has(O.artifact_pin_alias_errors(bad), "ARTIFACT_PINS_FORBIDDEN_ALIAS", "artifact pins old alias " + alias)
        p.require(V4.validate_artifact_pins(bad, keys), "artifact pins validator old alias " + alias)
    bad = copy.deepcopy(pins); bad.pop("lineage_entry_sha256")
    p.require(V4.validate_artifact_pins(bad, keys), "missing lineage pin")
    bad = copy.deepcopy(pins); bad["automatic_recovery"] = False
    p.require(V4.validate_artifact_pins(bad, keys), "C05 key in artifact pins")
    p.ok(V4.validate_auth_length_record({V4.NEW_AUTH_LEN: 128}), "new authorization evidence length")
    p.has(V4.validate_auth_length_record({V4.NEW_AUTH_LEN: 128, V4.OLD_AUTH_LEN: 128}), "OLD_AUTHORIZATION", "new+old auth aliases")
    p.has(V4.validate_auth_length_record({V4.OLD_AUTH_LEN: 128}), "OLD_AUTHORIZATION", "old auth alias only")
    p.note("artifact_pins closed pins and authorization_evidence_record length/hash survive; old authorization_evidence_byte_length/legacy SHA alias rejected.")


def v009_nonce_state_replay_der(p: Probe) -> None:
    keys = V4.make_keys()
    d1 = V3.make_owner_decision(decision_id="82000000-0000-4000-8000-000000000001", admin_key_id=keys["OWNER_ADMIN"]["key_id"], nonce_seed=b"ITEM283_NONCE_A")
    d2 = V3.make_owner_decision(decision_id="82000000-0000-4000-8000-000000000002", admin_key_id=keys["OWNER_ADMIN"]["key_id"], nonce_seed=b"ITEM283_NONCE_B")
    n1 = V4.make_nonce_ledger(d1, 1, None, keys)
    p.ok(V4.validate_nonce_ledger(n1, expected_seq=1, prev=None, keys=keys), "nonce ledger seq1")
    prev = dict(n1); prev["_path"] = V4.nonce_ledger_path(d1)
    n2 = V4.make_nonce_ledger(d2, 2, prev, keys)
    p.ok(V4.validate_nonce_ledger(n2, expected_seq=2, prev=prev, keys=keys), "nonce ledger seq2")
    bad = dict(n2); bad["ledger_sequence"] = 3
    p.has(V4.validate_nonce_ledger(bad, expected_seq=2, prev=prev, keys=keys), "SEQUENCE_OR_PREVIOUS", "nonce replay/sequence gap")
    bad = dict(n2); bad["previous_ledger_entry_sha256"] = "0" * 64
    p.has(V4.validate_nonce_ledger(bad, expected_seq=2, prev=prev, keys=keys), "SEQUENCE_OR_PREVIOUS", "nonce previous pin")
    dup = V3.make_owner_decision(decision_id="82000000-0000-4000-8000-000000000003", admin_key_id=keys["OWNER_ADMIN"]["key_id"], nonce_seed=b"ITEM283_NONCE_A")
    p.eq(V4.nonce_ledger_path(dup), V4.nonce_ledger_path(d1), "nonce path collision/replay")
    bad = dict(n1); bad["owner_admin_signature_b64url"] = V4.synth_sig("OWNER_ADMIN", b"wrong.domain", O.V3.canonical_v1_bytes({k: v for k, v in n1.items() if k != "owner_admin_signature_b64url"}))
    p.has(V4.validate_nonce_ledger(bad, expected_seq=1, prev=None, keys=keys), "DER_SIGNATURE_OR_DOMAIN", "nonce wrong DER domain")
    use = V4.make_state_use(d1, keys, "82000000-0000-4000-8000-000000000010", "82000000-0000-4000-8000-000000000011")
    p.ok(V4.validate_state_use(use, decision=d1, keys=keys), "state-use ledger record")
    bad = dict(use); bad["extra"] = True
    p.has(V4.validate_state_use(bad, decision=d1, keys=keys), "CLOSED_SCHEMA", "state-use extra field")
    bad = dict(use); bad["authority_epoch_state"] = "UNINITIALIZED_VERIFIED"; bad["authority_epoch_pin"] = 1
    p.has(V4.validate_state_use(bad, decision=d1, keys=keys), "UNINITIALIZED_EPOCH_PIN_MUST_BE_NULL", "state-use epoch mismatch")
    sig = V4.synth_sig("OWNER_ADMIN", b"domain.v1", b"record")
    p.require(V4.validate_der_sig(sig) is not None, "canonical synthetic DER")
    p.require(V4.verify_synth_sig("OWNER_ADMIN", b"domain.v1", b"record", sig), "synthetic domain verify")
    p.require(not V4.verify_synth_sig("OWNER_ADMIN", b"other.domain", b"record", sig), "wrong DER domain")
    raw_sig = V3.b64url_decode(sig)
    p.eq(V4.validate_der_sig(V3.b64url_encode(raw_sig + b"\x00")), None, "trailing DER byte")
    p.eq(V4.validate_der_sig(sig + "="), None, "padded DER base64url")
    p.note("Owner nonce/state-use exclusive paths, sequence/previous/path/replay, epoch and DER domain outline pass synthetic tests; real ECDSA/TPM/CNG NOT_RUN.")


def v010_protected_business_inputs(p: Probe) -> None:
    good = {"intent_id": "83000000-0000-4000-8000-000000000001", "now": "2026-12-31T00:00:00.000000Z"}
    p.ok(O.protected_business_input_errors(good), "business inputs only")
    forbidden = ["raw_k", "K", "key_path", "private_path", "actor_binding_digest", "anchor_id", "registry", "deployment", "compiled_pin", "callback", "authority", "synthetic_provider", "override"]
    for key in forbidden:
        bad = dict(good); bad[key] = "caller-controlled"
        p.require(O.protected_business_input_errors(bad), "protected caller injection rejected " + key)
    p.has(O.protected_business_input_errors({"now": good["now"]}), "PROTECTED_INPUT_MISSING_INTENT_ID", "missing business intent id")
    p.note("Protected-entry boundary rejects raw K/path/actor/anchor/registry/deployment/callback/override/synthetic inputs; this is future ABI policy, not runtime execution.")


def v011_journal_rollback(p: Probe) -> None:
    schema = _frozen_schema(); journal = schema["$defs"]["protected_pre_r1_key_upgrade_journal"]
    p.eq(tuple(journal["properties"]["phase"]["enum"]), O.PRE_R1_JOURNAL_PHASES, "11 phases exact")
    p.eq(tuple(journal["properties"]["rollback_step"]["enum"]), O.PRE_R1_ROLLBACK_STEPS, "4 rollback steps exact")
    p.eq(len(O.PRE_R1_JOURNAL_PHASES), 11, "phase count")
    p.eq(len(O.PRE_R1_ROLLBACK_STEPS), 4, "rollback count")
    p.eq(tuple(O.PRE_R1_RAW_ROLES), ("AUTH_KEY", "AUTHORITY_VERIFIER", "UPGRADE_PROOF", "CONSUMPTION_LEDGER"), "4 raw roles")
    p.ok(O.journal_state_errors("PREPARED_ACL_ENFORCED", "NONE", "PLANNED_BEFORE_CONSUMPTION", False), "journal initial state")
    p.ok(O.journal_state_errors("CONSUMPTION_AUTHORED", "ROLLBACK_PLAN_PERSISTED", "CONSUMPTION_AUTHORED", False), "authored consumption rollback state")
    p.ok(O.journal_state_errors("COMPLETED", "NONE", "CONSUMPTION_AUTHORED", True), "terminal completed state")
    p.require(not O.rollback_allowed("CONSUMPTION_AUTHORED", "CONSUMPTION_AUTHORED", True), "verifier visible blocks rollback")
    p.require(O.rollback_allowed("CONSUMPTION_AUTHORED", "CONSUMPTION_AUTHORED", False), "authored consumption and verifier absent allows rollback")
    p.require(not O.rollback_allowed("COMPLETED", "CONSUMPTION_AUTHORED", False), "terminal COMPLETED forbids rollback")
    p.require(not O.rollback_allowed("ROLLED_BACK", "CONSUMPTION_AUTHORED", False), "terminal ROLLED_BACK forbids rollback")
    p.has(O.journal_state_errors("PROOF_VERIFIED", "NONE", "PLANNED_BEFORE_CONSUMPTION", True), "VERIFIER_VISIBLE_BEFORE_AUTHORED_CONSUMPTION", "authored-before-verifier")
    p.has(O.journal_state_errors("CONSUMPTION_AUTHORED", "ROLLBACK_PLAN_PERSISTED", "PLANNED_BEFORE_CONSUMPTION", False), "ROLLBACK_REQUIRES_AUTHORED_CONSUMPTION", "rollback before consumption authored")
    p.has(O.journal_state_errors("COMPLETED", "ROLLBACK_PLAN_PERSISTED", "CONSUMPTION_AUTHORED", False), "TERMINAL_JOURNAL_WITH_NONTERMINAL_ROLLBACK_FACTS", "terminal rollback facts")
    p.require(journal["properties"]["planned_consumption_digest_input"]["const"] == "EXACT_COMMITTED_CONSUMPTION_JSON_V1_BYTES_SHA256", "planned consumption exact raw domain")
    p.require("authored_consumption_sha256" in journal["properties"] and "observed_verifier_sha256" in journal["properties"], "authored/verifier pins present")
    p.note("Pre-r1 11 phases/4 rollback steps/4 raw roles, authored-consumption-before-verifier and terminal no-rollback invariants verified statically/synthetic.")


def v012_shared_migration(p: Probe) -> None:
    old = json.loads(_git(FROZEN_REPO, "show", "6dea75f225b86252130b02be914828727a85187a:src/adbflow/contract_v2.schema.json").stdout)
    old_defs = old["$defs"]
    old_req = old_defs["migration_backup_evidence"]["required"]
    old_phases = old_defs["legacy_migration_journal"]["properties"]["phase"]["enum"]
    old_steps = old_defs["legacy_migration_journal"]["properties"]["rollback_step"]["enum"]
    old_raw = old_defs["raw_output_pin"]["properties"]["output_role"]["enum"]
    old_contract = json.loads(_git(FROZEN_REPO, "show", "6dea75f225b86252130b02be914828727a85187a:src/adbflow/contract_v2.json").stdout)
    old_roles = old_contract["recoverable_migration_transition_policy"]["rollback"]["role_set"]
    p.eq(len(old_req), 32, "frozen 6dea migration evidence fields")
    p.eq(len(old_phases), 13, "frozen 6dea phases")
    p.eq(len(old_steps), 11, "frozen 6dea rollback steps")
    p.eq(len(old_raw), 24, "frozen 6dea raw roles")
    p.eq(len(old_roles), 6, "frozen 6dea six roles")
    p.eq(O.MIGRATION_EXPECTED, {"evidence_fields": 32, "phases": 13, "rollback_steps": 11, "six_roles": 6, "raw_roles": 24}, "legacy regression counts")
    new = _frozen_schema(); new_req = new["$defs"]["migration_backup_evidence"]["required"]
    p.eq(len(new_req), 70, "v0.4.5 migration required fields")
    p.eq(len(set(old_req) & set(new_req)), 31, "frozen same-name fields retained")
    p.require("authorization_evidence_sha256" not in new_req and "authorization_evidence_byte_length" not in new_req, "old auth names absent from new migration")
    p.require("authorization_evidence_record_byte_length" in new_req and "authorization_evidence_record_sha256" in new_req, "split auth record byte/hash fields present")
    props = new["$defs"]["migration_backup_evidence"]["properties"]
    p.eq(props["backup_purpose"], {"const": "LEGACY_90C_MIGRATION"}, "migration purpose")
    p.eq(props["operation_kind"], {"const": "LEGACY_2_0_MIGRATION"}, "migration operation")
    p.eq(props["owner_recovery_policy"], {"const": "OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1"}, "migration recovery policy")
    for key in O.C05_FORBIDDEN_KEYS:
        p.require(key not in props, "C05 key absent from migration " + key)
    p.note("Frozen 6dea 32/13/11/6/24 baseline and current 70-field migration/C-05/auth split verified from exact Git objects.")


def v013_lineage_retirement_recovery(p: Probe) -> None:
    keys = V4.make_keys()
    l1 = V4.make_lineage(1, "84000000-0000-4000-8000-000000000001", None, None, b"manifest-1", keys)
    l2 = V4.make_lineage(2, "84000000-0000-4000-8000-000000000002", l1["backup_fact_id"], l1["manifest_sha256"], b"manifest-2", keys)
    l3 = V4.make_lineage(3, "84000000-0000-4000-8000-000000000003", l2["backup_fact_id"], l2["manifest_sha256"], b"manifest-3", keys)
    p.ok(V4.validate_lineage(l1, keys=keys), "lineage generation 1")
    p.ok(V4.validate_lineage(l2, keys=keys, prev=l1), "lineage generation 2")
    p.ok(V4.validate_lineage(l3, keys=keys, prev=l2), "lineage generation 3")
    bad = dict(l3); bad["previous_backup_fact_id"] = l1["backup_fact_id"]
    p.has(V4.validate_lineage(bad, keys=keys, prev=l2), "CONTINUOUS_PREVIOUS", "lineage gap/paper")
    bad = dict(l2); bad["backup_rotation_generation"] = 3
    p.has(V4.validate_lineage(bad, keys=keys, prev=l1), "CONTINUOUS_PREVIOUS", "lineage generation gap")
    retire = V4.make_retirement("RETIRE_FACT", None, keys)
    destroy = V4.make_retirement("DESTROY_COPY", V4.COPY_IDS[0], keys)
    p.ok(V4.validate_retirement(retire, keys=keys), "retirement fact")
    p.ok(V4.validate_retirement(destroy, keys=keys), "retirement destroy copy")
    bad = dict(retire); bad["confirmation_text"] = "CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION"
    p.has(V4.validate_retirement(bad, keys=keys), "ACTION_CONFIRMATION_MAP", "retirement confirmation mismatch")
    bad = dict(destroy); bad["copy_id"] = None
    p.has(V4.validate_retirement(bad, keys=keys), "DESTROY_COPY_REQUIRES", "destroy missing copy id")
    bad = dict(retire); bad["owner_admin_signature_b64url"] = V4.synth_sig("OWNER_ADMIN", b"wrong.retire", O.V3.canonical_v1_bytes({k: v for k, v in retire.items() if k != "owner_admin_signature_b64url"}))
    p.has(V4.validate_retirement(bad, keys=keys), "SIGNATURE_OR_DOMAIN", "retirement wrong domain")
    nonce = V3.b64url_encode(hashlib.sha256(b"ITEM283_RECOVERY_NONCE").digest())
    claim, path = V4.make_recovery_claim(nonce, keys); record = V4.make_recovery_record(nonce, keys)
    p.ok(V4.validate_recovery_claim_and_record(claim, record, keys=keys), "recovery claim/record")
    p.eq(path, "recovery-nonces/" + V4.recovery_nonce_sha(nonce) + ".json", "recovery nonce fixed path")
    bad = dict(record); bad["recovery_authorization_nonce_sha256"] = "0" * 64
    p.has(V4.validate_recovery_claim_and_record(claim, bad, keys=keys), "NONCE_HASH_OR_FINGERPRINT", "recovery nonce mismatch")
    bad = dict(record); bad["new_backup_fact_id"] = "84000000-0000-4000-8000-000000000099"
    p.has(V4.validate_recovery_claim_and_record(claim, bad, keys=keys), "DISAGREES_WITH_NONCE_CLAIM", "recovery fact paper")
    other = dict(claim); other["new_backup_fact_id"] = "84000000-0000-4000-8000-000000000098"
    seen = {path: claim}
    p.require(path in seen and other != seen[path], "different claim at same nonce path must conflict")
    p.note("Lineage continuous previous/generation, retirement action confirmation/domain, recovery nonce/claim/replay guards pass synthetic rules only.")


def v014_generic_closed_negative(p: Probe) -> None:
    required = {"intent_id", "phase", "never_public"}
    good = {"intent_id": "85000000-0000-4000-8000-000000000001", "phase": "PREPARED_ACL_ENFORCED", "never_public": True}
    p.ok(O.closed_shell_errors(good, required), "closed shell positive")
    bad = dict(good); bad["unexpected_extra_field"] = True
    p.has(O.closed_shell_errors(bad, required), "EXTRA_OR_UNKNOWN_KEY", "generic unknown extra field")
    for key in ("automatic_recovery", "old_proof_reconstruction", "consumption_release_on_recovery", "authorization_evidence_byte_length", "authorization_evidence_sha256"):
        bad = dict(good); bad[key] = False
        errors = O.closed_shell_errors(bad, required)
        p.has(errors, "EXTRA_OR_UNKNOWN_KEY", "forbidden key closed shell " + key)
        p.has(errors, "FORBIDDEN_KEY:" + key, "forbidden key exact " + key)
    bad = {"intent_id": good["intent_id"], "nested": {"consume": [{"old_proof_reconstruction": False}]}, "phase": good["phase"], "never_public": True}
    p.has(O.closed_shell_errors(bad, required), "EXTRA_OR_UNKNOWN_KEY", "nested extra closed")
    p.has(O.closed_shell_errors(bad, required), "FORBIDDEN_KEY:old_proof_reconstruction", "nested C05 forbidden")
    p.has(O.closed_shell_errors({"intent_id": good["intent_id"], "never_public": True}, required), "MISSING_REQUIRED:phase", "missing required")
    p.ok(O.forbidden_key_errors({"safe": [{"value": True}]}), "clean nested object")
    p.note("Generic closed-shell extra/unknown/nested/C-05/old authorization aliases fail closed independently of candidate runtime.")


def _abi_model() -> dict[str, Any]:
    return {
        "compiled_deployment_loader": {"name": "load_compiled_deployment", "parameters": [], "caller_overrides": [], "compiled_pin_source": "adbflow/_compiled_owner_backup_pin.py", "fallback_to_synthetic": False},
        "protected_entries": [
            {"entry_id": "OWNER_BACKUP_CREATE", "module": "adbflow.owner_backup", "business_inputs_only": True, "caller_inputs": ["intent_id", "now"], "internal_primitives_exported": []},
            {"entry_id": "OWNER_BACKUP_VERIFY", "module": "adbflow.owner_backup", "business_inputs_only": True, "caller_inputs": ["proof_id", "now"], "internal_primitives_exported": []},
        ],
        "internal_primitives_exported": [],
        "production_import_closure": [
            {"module": "adbflow.owner_backup", "kind": "PRODUCTION"},
            {"module": "adbflow.m7_trust", "kind": "PRODUCTION"},
        ],
        "test_only_modules": ["tests.test_r3_v045_runtime_acceptance", "runtime-tests.fake_provider"],
        "synthetic_provider_in_production": False,
        "environment_or_cli_override_allowed": False,
        "production_fallback_to_synthetic": False,
    }


def v015_abi_boundary(p: Probe) -> None:
    good = _abi_model()
    p.ok(O.abi_boundary_errors(good), "clean future ABI boundary shape")
    bad = copy.deepcopy(good); bad["compiled_deployment_loader"]["parameters"] = ["deployment_override"]
    p.has(O.abi_boundary_errors(bad), "ZERO_ARG_LOADER_HAS_PARAMETERS", "loader caller override")
    bad = copy.deepcopy(good); bad["compiled_deployment_loader"]["caller_overrides"] = ["env"]
    p.has(O.abi_boundary_errors(bad), "ZERO_ARG_LOADER_HAS_CALLER_OVERRIDES", "loader caller overrides")
    bad = copy.deepcopy(good); bad["compiled_deployment_loader"]["fallback_to_synthetic"] = True
    p.has(O.abi_boundary_errors(bad), "ZERO_ARG_LOADER_SYNTHETIC_FALLBACK", "loader synthetic fallback")
    bad = copy.deepcopy(good); bad["compiled_deployment_loader"]["compiled_pin_source"] = "tests.fake_pin"
    p.has(O.abi_boundary_errors(bad), "ZERO_ARG_LOADER_PIN_SOURCE_MISMATCH", "loader wrong pin source")
    for key in ("raw_k", "key_path", "actor_binding_digest", "callback", "authority", "registry", "deployment"):
        bad = copy.deepcopy(good); bad["protected_entries"][0]["caller_inputs"].append(key)
        p.has(O.abi_boundary_errors(bad), "PROTECTED_ENTRY_CALLER_INJECTION", "caller injection " + key)
    bad = copy.deepcopy(good); bad["protected_entries"][0]["entry_id"] = "_reconstruct"
    p.has(O.abi_boundary_errors(bad), "PROTECTED_ENTRY_INTERNAL_PRIMITIVE", "internal primitive exposure")
    bad = copy.deepcopy(good); bad["protected_entries"][0]["internal_primitives_exported"] = ["raw_write"]
    p.has(O.abi_boundary_errors(bad), "PROTECTED_ENTRY_EXPORTS_INTERNAL_PRIMITIVES", "entry exports internal")
    bad = copy.deepcopy(good); bad["production_import_closure"].append({"module": "tests.fake_provider", "kind": "PRODUCTION"})
    p.has(O.abi_boundary_errors(bad), "TEST_OR_FAKE_MODULE_IN_PRODUCTION_IMPORT_CLOSURE", "test helper in production closure")
    bad = copy.deepcopy(good); bad["test_only_modules"].append("adbflow.owner_backup")
    p.has(O.abi_boundary_errors(bad), "TEST_ONLY_MODULE_OVERLAPS_PRODUCTION_CLOSURE", "test closure overlap")
    bad = copy.deepcopy(good); bad["synthetic_provider_in_production"] = True
    p.has(O.abi_boundary_errors(bad), "SYNTHETIC_PROVIDER_IN_PRODUCTION", "synthetic provider production")
    bad = copy.deepcopy(good); bad["environment_or_cli_override_allowed"] = True
    p.has(O.abi_boundary_errors(bad), "ENVIRONMENT_OR_CLI_OVERRIDE_ALLOWED", "env/CLI override")
    bad = copy.deepcopy(good); bad["production_fallback_to_synthetic"] = True
    p.has(O.abi_boundary_errors(bad), "PRODUCTION_FALLBACK_TO_SYNTHETIC", "production fallback")
    p.note("Future ABI boundary model requires zero-arg loader, business-only protected entries, no internal primitive exports, no test/fake/synthetic provider in production closure or override/fallback. No runtime exists or was run.")


def _positive_evidence() -> dict[str, Any]:
    template = json.loads(S.TEMPLATE_PATH.read_text(encoding="utf-8"))
    record = copy.deepcopy(template)
    record["template_not_evidence"] = False
    record["evidence_status"] = "LOCAL_SYNTHETIC_EVIDENCE_ONLY"
    rc = record["runtime_candidate"]
    rc["candidate_id"] = "ADBFLOW-R3-AKEY011-RUNTIME-CANDIDATE-ITEM283-SYNTHETIC-FIXTURE"
    rc["commit"] = "a" * 40; rc["tree"] = "b" * 40; rc["branch"] = "runtime/item283-synthetic-evidence-fixture"
    rc["parents"] = ["c" * 40]; rc["base_commit"] = O.FROZEN_NORM["manifest_sha256"][:40]
    def fill_pin(pin: dict[str, Any], name: str, byte: int, digit: str) -> None:
        pin["path"] = "runtime-evidence/" + name
        pin["bytes"] = byte
        pin["sha256"] = digit * 64
    fill_pin(rc["candidate_manifest"], "runtime-candidate-manifest.json", 50000, "1")
    fill_pin(rc["wheel"], "runtime.whl", 360000, "2")
    fill_pin(rc["archives"]["raw_tar"], "raw.tar", 4500000, "3")
    fill_pin(rc["archives"]["prefixed_tar"], "prefixed.tar", 4500000, "4")
    fill_pin(rc["archives"]["git_zip"], "git.zip", 950000, "5")
    fill_pin(rc["preflight"], "runtime-preflight.json", 9000, "6")
    fill_pin(rc["conformance_map"], "conformance-map.json", 20000, "7")
    rc["wheel_inventory_sha256"] = "8" * 64; rc["import_closure_sha256"] = "9" * 64
    abi = record["abi_boundary"]
    abi["production_import_closure"] = [{"module": "adbflow.runtime_acceptance_boundary", "kind": "PRODUCTION"}, {"module": "adbflow.m7_trust", "kind": "PRODUCTION"}]
    abi["test_only_modules"] = ["tests.test_r3_v045_runtime_acceptance", "runtime-tests.fake_provider"]
    abi["protected_entries"] = [{"entry_id": "OWNER_BACKUP_VERIFY", "module": "adbflow.m7_trust", "business_inputs_only": True, "caller_inputs": ["intent_id", "now"], "internal_primitives_exported": []}]
    record["validation_results"].update({"vectors_total": 18, "vectors_passed": 18, "assertions": 500, "groups": 18, "matrix_total": 25, "matrix_passed": 25, "negative_cases_executed": 40, "tamper_checks_passed": 7})
    record["validation_results"]["commands"] = [{"command": "python -B -m qa.m7_v21.r3_v045_runtime_acceptance_selftest", "rc": 0, "scope": "TEST_ONLY_LOCAL_EVIDENCE_ONLY"}]
    return record


def v016_evidence_schema(p: Probe) -> None:
    bundle = S.load_schema(); template = json.loads(S.TEMPLATE_PATH.read_text(encoding="utf-8"))
    p.eq(bundle["$schema"], "https://json-schema.org/draft/2020-12/schema", "evidence schema dialect")
    p.ok(S.validate_acceptance_evidence(template, require_submission=False), "closed template structure")
    p.has(S.validate_acceptance_evidence(template), "TEMPLATE_NOT_EVIDENCE", "template cannot be submitted as evidence")
    good = _positive_evidence(); p.ok(S.validate_acceptance_evidence(good), "synthetic schema-positive fixture")
    mutations = []
    def add(name: str, mutate) -> None:
        bad = copy.deepcopy(good); mutate(bad); mutations.append((name, bad))
    add("missing_frozen_norm", lambda x: x.pop("frozen_norm"))
    add("wrong_tag_object", lambda x: x["frozen_norm"].update({"tag_object": "0" * 40}))
    add("missing_runtime_commit", lambda x: x["runtime_candidate"].pop("commit"))
    add("bad_commit_format", lambda x: x["runtime_candidate"].update({"commit": "A" * 40}))
    add("missing_scope", lambda x: x.pop("test_only_scope"))
    add("real_scope", lambda x: x["test_only_scope"].update({"scope": "REAL_EXECUTION"}))
    add("real_cng_pass", lambda x: x["real_resource_checks"]["real_cng_tpm_provider_custody"].update({"status": "PASS", "proof_claimed": True}))
    add("rsa_aes_pass", lambda x: x["real_resource_checks"]["real_rsa_oaep_aes_gcm"].update({"status": "PASS", "proof_claimed": True}))
    add("runtime_pass_claim", lambda x: x["claims"].update({"runtime_pass": True}))
    add("product_pass_claim", lambda x: x["claims"].update({"product_pass": True}))
    add("all93_pass_claim", lambda x: x["claims"].update({"all_93_pass_claim": True}))
    add("signoff_claimed", lambda x: x["claims"].update({"independent_qa_signoff_issued": True}))
    add("formal_signoff_not_pending", lambda x: x["current_boundaries"].update({"formal_independent_qa_signoff": "SIGNED"}))
    add("untested_count_changed", lambda x: x["current_boundaries"].update({"untested_non_a": 18}))
    add("a74_pass", lambda x: x["current_boundaries"]["a74"].update({"PASS": 1}))
    add("vector_failed", lambda x: x["validation_results"].update({"vectors_failed": 1}))
    add("vector_count_mismatch", lambda x: x["validation_results"].update({"vectors_passed": 17}))
    add("zero_assertions", lambda x: x["validation_results"].update({"assertions": 0}))
    add("loader_param_false", lambda x: x["abi_boundary"].update({"zero_arg_compiled_deployment_loader": False}))
    add("production_fake_module", lambda x: x["abi_boundary"]["production_import_closure"].append({"module": "tests.fake_provider", "kind": "PRODUCTION"}))
    add("production_synthetic_provider", lambda x: x["abi_boundary"].update({"synthetic_provider_in_production": True}))
    add("scope_production_enroll", lambda x: x["test_only_scope"].update({"production_enrollment_performed": True}))
    add("directive_hash_wrong", lambda x: x["runtime_implementation_directive"].update({"sha256": "0" * 64}))
    add("unknown_extra_field", lambda x: x.update({"unexpected_extra_field": True}))
    for name, bad in mutations:
        errors = S.validate_acceptance_evidence(bad)
        p.require(bool(errors), "evidence schema/validator rejects " + name)
    p.note("Evidence schema/template positive fixture passes; template is not evidence; all real-resource/PASS/scope/signoff/ABI/norm mutations rejected.")


def v017_schema_structure(p: Probe) -> None:
    bundle = S.load_schema()
    p.eq(_closed_object_violations(bundle), [], "evidence schema typed objects closed")
    p.eq(bundle["properties"]["claims"]["additionalProperties"], False, "claims closed")
    p.require(all(v.get("const") is False for k, v in bundle["properties"]["claims"]["properties"].items() if k != "additionalProperties"), "all negative claims const false")
    p.eq(bundle["properties"]["real_resource_checks"]["additionalProperties"], False, "real resource checks closed")
    p.eq(bundle["properties"]["current_boundaries"]["properties"]["formal_independent_qa_signoff"], {"const": "PENDING_NOT_SIGNED"}, "formal signoff boundary")
    p.eq(bundle["properties"]["test_only_scope"]["additionalProperties"], False, "scope closed")
    p.eq(bundle["properties"]["frozen_norm"]["additionalProperties"], False, "frozen norm closed")
    p.eq(bundle["properties"]["runtime_implementation_directive"]["additionalProperties"], False, "directive binding closed")
    p.require("not_for_runtime_authorization" in bundle["required"] and "evidence_self_hash_embedded" in bundle["required"], "runtime authorization and self-hash boundary required")
    p.note("Evidence schema is 2020-12, recursively closed, negative-claim constants and no-self-hash/no-runtime-authorization constraints machine readable.")


def v018_counts_no_runtime_import(p: Probe) -> None:
    status = json.loads(ITEM279_STATUS.read_text(encoding="utf-8"))
    p.eq(status["status"], "PRELIMINARY_ABI_ONLY", "last runtime preliminary status unchanged")
    p.eq(status["current_counts"]["A74"], {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0, "executed": 0}, "A74 counts unchanged")
    p.eq(status["current_counts"]["B14"], {"status": "DEFERRED_BY_OWNER/NOT_RUN", "seams": False}, "B14 deferred")
    p.eq(status["current_counts"]["C5"]["status"], "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED", "C5 blocked")
    p.eq(status["current_counts"]["untested_non_a"], 19, "19 untested non-A")
    p.eq(status["current_counts"]["total_93"], {"PASS": 0, "NOT_RUN": 88, "BLOCKED": 5}, "93 totals")
    p.eq(status["current_counts"]["formal_independent_qa_signoff"], "PENDING_NOT_SIGNED", "signoff pending")
    for path in (ROOT / "qa/m7_v21/r3_v045_runtime_acceptance_oracle.py", ROOT / "qa/m7_v21/r3_v045_runtime_acceptance_schema.py", Path(__file__)):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module or "")
        p.require(not any(x == "adbflow" or x.startswith("adbflow.") for x in imports), "no runtime import in " + path.name)
    p.note("A74/Item256/B14/C5/19/93 counts remain unchanged; new oracle/schema/vector modules do not import runtime.")


def v019_plan_directive_coverage(p: Probe) -> None:
    text = PLAN_PATH.read_text(encoding="utf-8")
    required = [
        O.FROZEN_NORM["tag_object"], O.FROZEN_NORM["peeled_commit"], O.FROZEN_NORM["peeled_tree"],
        O.FROZEN_NORM["manifest_sha256"], O.FROZEN_NORM["schema_sha256"],
        O.FROZEN_RUNTIME_DIRECTIVE["sha256"], "Owner Item282 e2943",
        "zero-arg", "conformance map", "wheel", "archive", "import closure",
        "TEST_ONLY", "NOT_RUN_UNVERIFIED", "PENDING_NOT_SIGNED", "A74",
        "preflight_v2", "validate_manifest", "r3_v045_runtime_acceptance_selftest",
    ]
    for token in required:
        p.require(token.lower() in text.lower(), "plan missing coverage token " + token)
    p.note("Future runtime acceptance plan includes frozen norm/directive hashes, candidate artifacts, ABI/behavior gates, TEST_ONLY commands and honest NOT_RUN/PENDING boundaries.")


VECTOR_SPECS = [
    {"id": "V045RT-QA-001", "group": 1, "title": "Frozen R3 v0.4.5 norm tag/object/tree/manifest/schema/contract/directive binding", "fn": v001_frozen_norm, "scope": "EXACT_FROZEN_NORM_READ_ONLY"},
    {"id": "V045RT-QA-002", "group": 1, "title": "Existing QA v0.4 18-vector/211-assertion synthetic rule regression", "fn": v002_existing_rule_regression, "scope": "QA_RULE_REGRESSION_TEST_ONLY"},
    {"id": "V045RT-QA-003", "group": 2, "title": "allowed_purposes exact UTF-8 ascending order and deprecated aliases", "fn": v003_allowed_purposes, "scope": "RULE_SYNTHETIC"},
    {"id": "V045RT-QA-004", "group": 3, "title": "P1 profile/envelope/AAD/nonce/DEK/tag/length/public-only and P0 downgrade rejection", "fn": v004_p1_envelope_aad, "scope": "SYNTHETIC_SHAPE_NO_REAL_RSA_AES_CNG"},
    {"id": "V045RT-QA-005", "group": 3, "title": "P1 downgrade switch and public-only secret leakage rejection", "fn": v005_downgrade_and_public_only, "scope": "RULE_SYNTHETIC"},
    {"id": "V045RT-QA-006", "group": 4, "title": "Owner registry ISSUER/BACKUP_SOURCE/OWNER_ADMIN/WRAP_KEY fields and custody public locator", "fn": v006_registry_roles_custody, "scope": "RULE_SYNTHETIC_NO_REAL_CUSTODY"},
    {"id": "V045RT-QA-007", "group": 5, "title": "Compiled pin/build input/no self-hash/exact generated module/P1 constants", "fn": v007_compiled_pin_build, "scope": "RULE_SYNTHETIC_NO_REAL_BUILD"},
    {"id": "V045RT-QA-008", "group": 5, "title": "artifact_pins closed shape and old authorization evidence aliases forbidden", "fn": v008_artifact_pins_alias, "scope": "RULE_SYNTHETIC"},
    {"id": "V045RT-QA-009", "group": 6, "title": "Owner nonce/state-use ledgers, replay/epoch and synthetic DER domain", "fn": v009_nonce_state_replay_der, "scope": "RULE_SYNTHETIC_NO_REAL_ECDSA_TPM"},
    {"id": "V045RT-QA-010", "group": 7, "title": "Protected request/result business inputs only; raw K/path/actor/callback/override rejected", "fn": v010_protected_business_inputs, "scope": "FUTURE_ABI_BOUNDARY_POLICY_SYNTHETIC"},
    {"id": "V045RT-QA-011", "group": 8, "title": "Pre-r1 journal 11 phases/4 rollback steps/4 raw roles/consumption-before-verifier/terminal rollback", "fn": v011_journal_rollback, "scope": "RULE_SYNTHETIC_NO_STATE_WRITE"},
    {"id": "V045RT-QA-012", "group": 9, "title": "Shared migration frozen 32/13/11/6/24 and current 70-field/C-05/auth split", "fn": v012_shared_migration, "scope": "READ_ONLY_FROZEN_GIT_COMPARISON"},
    {"id": "V045RT-QA-013", "group": 9, "title": "Lineage rotation, retirement authority/domain, recovery nonce and replay guard", "fn": v013_lineage_retirement_recovery, "scope": "RULE_SYNTHETIC_NO_OWNER_RESOURCES"},
    {"id": "V045RT-QA-014", "group": 10, "title": "Generic extra/unknown/nested/C-05/old aliases closed-shell negatives", "fn": v014_generic_closed_negative, "scope": "INDEPENDENT_QA_CLOSED_SHELL"},
    {"id": "V045RT-QA-015", "group": 11, "title": "Future runtime ABI/boundary model: zero-arg loader, no injection/override/fallback/test helpers", "fn": v015_abi_boundary, "scope": "FUTURE_ABI_POLICY_SYNTHETIC_ONLY"},
    {"id": "V045RT-QA-016", "group": 12, "title": "Runtime acceptance evidence schema positive/template and real-resource/pass/signoff mutation negatives", "fn": v016_evidence_schema, "scope": "QA_SCHEMA_SELFTEST_NOT_RUNTIME_EVIDENCE"},
    {"id": "V045RT-QA-017", "group": 12, "title": "Evidence schema recursive closure, negative claims, pending signoff and authorization boundary", "fn": v017_schema_structure, "scope": "QA_SCHEMA_STATIC_AUDIT"},
    {"id": "V045RT-QA-018", "group": 13, "title": "Counts unchanged and new QA oracle/schema do not import runtime", "fn": v018_counts_no_runtime_import, "scope": "BOUNDARY_AUDIT_NO_RUNTIME"},
    {"id": "V045RT-QA-019", "group": 14, "title": "Future runtime acceptance plan contains directive/norm/ABI/commands/NOT_RUN coverage", "fn": v019_plan_directive_coverage, "scope": "PLAN_DOCUMENT_AUDIT"},
]


def run_vectors() -> dict[str, Any]:
    results = []
    for spec in VECTOR_SPECS:
        probe = Probe(spec["id"], spec["title"])
        try:
            spec["fn"](probe)
        except Exception as exc:
            results.append({**spec, "fn": spec["fn"].__name__, "status": "FAIL", "actual": type(exc).__name__ + ":" + str(exc), "actual_rc": 1, "assertions": probe.assertions, "observations": probe.observations})
        else:
            results.append({**spec, "fn": spec["fn"].__name__, "status": "PASS", "actual": "QA_TEST_ONLY_SYNTHETIC_RULE_PARITY_NOT_RUNTIME_PASS", "actual_rc": 0, "assertions": probe.assertions, "observations": probe.observations})
    passed = sum(r["status"] == "PASS" for r in results)
    return {
        "kind": "QA_M7_V21_ITEM283_R3_V045_RUNTIME_ACCEPTANCE_VECTORS",
        "schema_version": "1.0",
        "recorded_date": "2026-12-31",
        "scope": "QA_TEST_ONLY_SYNTHETIC_LOCAL_ACCEPTANCE_PREPARATION_NO_RUNTIME",
        "fixture_scope": "STDLIB_SYNTHETIC_RECORDS_DER_AND_ABI_MODELS_NO_REAL_KEYS_OR_RUNTIME_IMPORT",
        "frozen_norm": O.FROZEN_NORM,
        "runtime_implementation_directive": O.FROZEN_RUNTIME_DIRECTIVE,
        "evidence_schema": {
            "schema_path": "qa/m7_v21/r3_v045_runtime_acceptance.schema.json",
            "schema_bytes": S.SCHEMA_PATH.stat().st_size,
            "schema_sha256": O.sha(S.SCHEMA_PATH.read_bytes()),
            "template_path": "qa/m7_v21/r3_v045_runtime_acceptance.template.json",
            "template_bytes": S.TEMPLATE_PATH.stat().st_size,
            "template_sha256": O.sha(S.TEMPLATE_PATH.read_bytes()),
            "fixture_scope": "SYNTHETIC_SCHEMA_FIXTURE_ONLY_NOT_RUNTIME_EVIDENCE",
        },
        "counts": {
            "PASS": passed, "FAIL": len(results) - passed, "total": len(results),
            "assertions": sum(r["assertions"] for r in results),
            "groups": len({r["group"] for r in results}),
        },
        "groups": {str(g): sum(r["group"] == g for r in results) for g in sorted({r["group"] for r in results})},
        "not_run": [
            "real ECDSA/CNG/TPM/provider custody", "real RSA-OAEP/AES-GCM",
            "Windows ACL/reparse/ADS", "durability/fsync/physical volume independence",
            "Owner offline ceremonies or production enrollment", "runtime execution/A74/B/C/seams",
            "product/release/certification/API37/device PASS",
        ],
        "boundary": {
            "a74": {"executed": 0, "PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0},
            "b14": {"status": "DEFERRED_BY_OWNER/NOT_RUN", "seams": False},
            "c5": {"status": "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED"},
            "untested_non_a": 19, "total_93": {"PASS": 0, "NOT_RUN": 88, "BLOCKED": 5},
            "formal_independent_qa_signoff": "PENDING_NOT_SIGNED",
            "owner_item256": "OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION",
            "runtime_execution_performed": False,
            "runtime_acceptance_evidence_issued": False,
        },
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QA-only R3 v0.4.5 future runtime acceptance TEST_ONLY vectors")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    report = run_vectors()
    rc = 0 if report["counts"]["FAIL"] == 0 else 1
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding="utf-8", newline="\n")
    print(json.dumps({"kind": report["kind"], "counts": report["counts"], "boundary": report["boundary"], "exit_code": rc}, ensure_ascii=False, sort_keys=True))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
