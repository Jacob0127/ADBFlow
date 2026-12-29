"""Mutating self-tests for the QA-owned M7 oracles.

PASS here means the QA oracle rejects a deliberately wrong expectation. It is
reported with scope HARNESS_SELF_TEST and never counts as candidate runtime PASS.
"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Callable

from . import oracle as O

ARCHIVE = Path(__file__).resolve().parents[2] / "docs/qa/m7-v21/authority/freeze-5b650c9122ea00ec695f8596ef7fb967d375467a"


class Rejected(Exception):
    pass


def expect_reject(code: str, function: Callable[[], object]) -> None:
    try:
        function()
    except O.OracleReject as exc:
        if exc.code != code:
            raise AssertionError(f"WRONG_REJECT_CODE:{exc.code}") from exc
    else:
        raise AssertionError("BAD_VALUE_WAS_ACCEPTED")


def rejected(function: Callable[[], object]) -> None:
    try:
        function()
    except O.OracleReject:
        return
    raise AssertionError("BAD_VALUE_WAS_ACCEPTED")


def run_selftest() -> dict[str, object]:
    results: list[dict[str, object]] = []

    def case(test_id: str, function: Callable[[], None]) -> None:
        try:
            function()
        except Exception as exc:
            results.append({"test_id": test_id, "status": "FAIL", "detail": type(exc).__name__})
        else:
            results.append({"test_id": test_id, "status": "PASS", "detail": "EXPECTED_SAFE_RESULT_OBSERVED"})

    def vectors() -> None:
        canonical = O.canonical_device_key(O.VECTOR_RAW_SERIAL)
        assert canonical == O.VECTOR_CANONICAL
        assert O.device_ref(O.VECTOR_KEY, canonical) == O.VECTOR_DEVICE_REF
        assert O.device_ref(O.VECTOR_SECOND_KEY, canonical) == O.VECTOR_SECOND_DEVICE_REF
        assert O.VECTOR_DEVICE_REF != O.VECTOR_SECOND_DEVICE_REF
        assert O.key_commitment(O.VECTOR_KEY) == O.VECTOR_COMMITMENT
        assert O.keyed_identity_digest(O.VECTOR_KEY, O.VECTOR_RAW_SERIAL) == O.VECTOR_DISPLAY_DIGEST
        assert O.keyed_display(O.VECTOR_KEY, O.VECTOR_RAW_SERIAL) == {
            "alias": O.VECTOR_ALIAS,
            "masked_serial": O.VECTOR_MASKED,
        }

    def domain_mutations() -> None:
        canonical = O.VECTOR_CANONICAL
        # Missing/replaced separator, renamed unsalted digest, and wrong key must all differ.
        import hashlib
        import hmac
        wrong_domain = hmac.new(O.VECTOR_KEY, b"adbflow.install.device_ref.v1:" + canonical.encode("ascii"), hashlib.sha256).hexdigest()
        unsalted = hashlib.sha256(canonical.encode("ascii")).hexdigest()
        assert O.VECTOR_DEVICE_REF not in {wrong_domain, unsalted, O.VECTOR_DISPLAY_DIGEST, O.VECTOR_ALIAS, O.VECTOR_CANONICAL}
        assert O.device_ref(O.VECTOR_SECOND_KEY, canonical) != O.VECTOR_DEVICE_REF
        assert O.device_ref(O.synthetic_key_from_byte(0x5A), canonical) != O.VECTOR_DEVICE_REF

    def key_inputs() -> None:
        for bad in (b"", b"x" * 31, b"x" * 33, "00" * 32, bytearray(32), None):
            rejected(lambda bad=bad: O.validate_install_key(bad))
        expect_reject("CANONICAL_SHAPE_REJECTED", lambda: O.device_ref(O.VECTOR_KEY, O.VECTOR_CANONICAL.upper()))
        expect_reject("RAW_SERIAL_TYPE_REJECTED", lambda: O.canonical_device_key(b"not-text"))

    def legacy_exact() -> None:
        raw = O.frozen_90c_vector_bytes()
        assert len(raw) == 255
        assert O.sha256_hex(raw) == O.FROZEN_90C_FIXTURE_SHA256
        assert raw.endswith(b"\n") and not raw.endswith(b"\n\n")
        parsed = json.loads(raw)
        assert list(parsed) == sorted(O.FROZEN_90C_VECTOR)
        assert len(parsed) == 6

    def legacy_mutations() -> None:
        raw = O.frozen_90c_vector_bytes()
        mutated_record = dict(O.FROZEN_90C_VECTOR)
        mutated_record["created_at"] = "2026-12-28T00:00:00Z"
        assert O.frozen_90c_atomic_json_bytes(mutated_record) != raw
        assert "2026-12-28T00:00:00Z" in O.frozen_90c_atomic_json_bytes(mutated_record).decode("ascii")
        pretty = json.dumps(O.FROZEN_90C_VECTOR, ensure_ascii=True, sort_keys=True, indent=2).encode("ascii")
        assert pretty != raw and O.sha256_hex(pretty) != O.FROZEN_90C_FIXTURE_SHA256
        rebuilt = O.build_frozen_90c_pending(
            O.VECTOR_CANONICAL,
            operation="wifi.connect.open",
            intent_id="22222222-2222-4222-8222-222222222222",
            phase="armed",
            created_at="2026-12-28T00:00:00+00:00",
        )
        assert O.frozen_90c_atomic_json_bytes(rebuilt) == raw

    def raw_digest_fixture() -> None:
        raw = ('{\n  "record_type": "pending_write_intent",\n  "note": "caf\u00e9",\n  "schema_version": "2.0"\n}').encode("utf-8")
        assert len(raw) == 89
        assert O.sha256_hex(raw) == "466a7f68a45aedb020abc8777325b0f162ee559dcaf1cb65ddfcddccc7c44a27"
        canonical = O.json_v1_bytes({"record_type": "pending_write_intent", "note": "caf\u00e9", "schema_version": "2.0"})
        assert len(canonical) == 76
        assert O.sha256_hex(canonical) == "0932e985b5b1dd82ae48fc59339fa0432ddbeee1037518ead65886ac004357b9"
        assert raw != canonical

    def time_profile() -> None:
        a = O.utc_microseconds("2026-12-30T08:00:00.000001+08:00")
        b = O.utc_microseconds("2026-12-30t00:00:00.000001z")
        c = O.utc_microseconds("2026-12-30T00:00:00.000009Z")
        assert a == b and a < c and c - a == 8
        assert O.utc_microseconds("2024-02-29T00:00:00Z") > 0
        assert O.utc_microseconds_to_rfc3339(a) == "2026-12-30T00:00:00.000001Z"

    def time_rejections() -> None:
        invalid = (
            "2026-12-30T00:00:00.0000001Z",
            "2026-12-30T00:00:00.Z",
            "2026-12-30T00:00:00",
            "2026-12-30T24:00:00Z",
            "2026-12-30T00:00:60Z",
            "2026-02-30T00:00:00Z",
            "2026-12-30T00:00:00+24:00",
            "0001-01-01T00:00:00+01:00",
            "9999-12-31T23:59:59.999999-01:00",
            "0000-01-01T00:00:00Z",
        )
        for value in invalid:
            rejected(lambda value=value: O.utc_microseconds(value))

    def time_equivalence() -> None:
        left = O.utc_microseconds("2026-12-30T08:00:00.123456+08:00")
        right = O.utc_microseconds("2026-12-30T00:00:00.123456Z")
        assert left == right
        near = O.utc_microseconds("2026-12-30T00:00:00.123457Z")
        assert near - left == 1
        assert O.utc_microseconds_to_rfc3339(left) == "2026-12-30T00:00:00.123456Z"

    def time_boundaries() -> None:
        zero = O.utc_microseconds("0001-01-01T00:00:00Z")
        high = O.utc_microseconds("9999-12-31T23:59:59.999999Z")
        assert zero == 0 and high > zero
        assert O.utc_microseconds_to_rfc3339(zero) == "0001-01-01T00:00:00Z"
        assert O.utc_microseconds_to_rfc3339(high) == "9999-12-31T23:59:59.999999Z"
        assert O.utc_microseconds("0001-01-01T08:00:00+08:00") == zero
        assert O.utc_microseconds("9999-12-31T15:59:59.999999-08:00") == high

    def uuid_observations() -> None:
        samples = [
            "00000000-0000-4000-8000-000000000000",
            "00000000-0000-4000-9000-000000000001",
            "00000000-0000-4000-a000-000000000002",
        ]
        summary = O.uuid4_source_observations(samples)
        assert summary["shape_and_version_ok"] is True and summary["distinct"] == 3
        assert summary["entropy_proven_by_output"] is False and summary["requires_source_audit"] is True
        for bad in (
            "00000000-0000-3000-8000-000000000000",
            "00000000-0000-4000-7000-000000000000",
            "00000000-0000-4000-8000-00000000000A",
            "{00000000-0000-4000-8000-000000000000}",
        ):
            assert O.is_uuid4_shape(bad) is False
        duplicate = O.uuid4_source_observations(samples + samples[:1])
        assert duplicate["duplicate_count"] == 1

    schema = json.loads((ARCHIVE / "contract_v2.schema.json").read_text(encoding="utf-8"))

    def schema_legacy_positive() -> None:
        assert O.schema_valid(O.FROZEN_90C_VECTOR, schema["$defs"]["frozen_90c_runtime_pending_intent"], schema)

    def schema_legacy_mutations() -> None:
        node = schema["$defs"]["frozen_90c_runtime_pending_intent"]
        for name, mutate in (
            ("missing", lambda x: x.pop("phase")),
            ("extra", lambda x: x.__setitem__("extra", "x")),
            ("bad_uuid", lambda x: x.__setitem__("intent_id", "not-a-uuid")),
            ("bad_version", lambda x: x.__setitem__("schema_version", "2.1")),
            ("bad_time", lambda x: x.__setitem__("created_at", "2026-12-28T00:00:00.0000001Z")),
        ):
            candidate = copy.deepcopy(O.FROZEN_90C_VECTOR)
            mutate(candidate)
            assert not O.schema_valid(candidate, node, schema), name

    def schema_recursive() -> None:
        node = {
            "$defs": {"leaf": {"type": "object", "additionalProperties": False, "required": ["n"], "properties": {"n": {"type": "integer", "minimum": 0}}}},
            "type": "array",
            "items": {"type": "array", "items": {"$ref": "#/$defs/leaf"}},
        }
        assert O.schema_valid([[{"n": 0}], [{"n": 2}]], node)
        assert not O.schema_valid([[{"n": 0, "extra": 1}]], node)
        assert not O.schema_valid([[{"n": True}]], node)
        assert not O.schema_valid([[{"n": -1}]], node)

    def schema_conditionals() -> None:
        node = {
            "type": "object",
            "additionalProperties": False,
            "required": ["kind", "n"],
            "properties": {"kind": {"enum": ["a", "b"]}, "n": {"type": ["integer", "null"], "minimum": 0}},
            "if": {"properties": {"kind": {"const": "a"}}, "required": ["kind"]},
            "then": {"properties": {"n": {"type": "integer"}}, "required": ["n"]},
            "else": {"properties": {"n": {"const": None}}, "required": ["n"]},
        }
        assert O.schema_valid({"kind": "a", "n": 0}, node)
        assert O.schema_valid({"kind": "b", "n": None}, node)
        assert not O.schema_valid({"kind": "a", "n": None}, node)
        assert not O.schema_valid({"kind": "b", "n": 0}, node)
        assert not O.schema_valid({"kind": "a", "n": True}, node)
        assert not O.schema_valid({"kind": "b", "n": False}, node)

    def schema_combinators() -> None:
        one = {"oneOf": [{"type": "integer", "minimum": 0}, {"type": "integer", "maximum": 10}]}
        assert O.schema_valid(5, one) is False  # both branches match: oneOf rejects
        assert O.schema_valid(11, one) is True
        assert O.schema_valid(-1, one) is True
        unique = {"type": "array", "uniqueItems": True, "items": {"enum": [False, 0, 1, True]}}
        assert O.schema_valid([False, 0, True, 1], unique) is True
        assert not O.schema_valid([False, False], unique)

    def scanner_clean_and_leaks() -> None:
        key = O.synthetic_key_from_byte(0xA5)
        canonical = O.VECTOR_CANONICAL
        commitment = O.key_commitment(key)
        clean = {"device_ref": O.VECTOR_DEVICE_REF, "nested": [{"alias": O.VECTOR_ALIAS}]}
        assert O.scan_public_surface(clean, forbidden_values=(key, canonical, commitment)) == []
        for field, value in (
            ("key", {"nested": {"note": key.hex()}}),
            ("canonical", {"nested": [canonical]}),
            ("commitment", {"nested": {"value": commitment}}),
        ):
            findings = O.scan_public_surface(value, forbidden_values=(key, canonical, commitment))
            assert findings and all("nested" in x["path"] for x in findings), field
            serialized = json.dumps(findings)
            assert key.hex() not in serialized and canonical not in serialized and commitment not in serialized
        assert O.scan_public_surface({"canonical_device_key": "x"}, forbidden_values=(key,))

    def relative_paths() -> None:
        assert O.is_safe_relative_record_path("auth/authority-map.key")
        for bad in ("C:/x", "/x", "a/../b", "a\\b", "a:b", "auth/./x", "", None):
            assert O.is_safe_relative_record_path(bad) is False

    def archive_integrity() -> None:
        source = json.loads((ARCHIVE / "SOURCE.json").read_text(encoding="utf-8"))
        assert source["authority_commit"] == O.AUTHORITY_COMMIT
        assert source["authority_tree"] == O.AUTHORITY_TREE
        for entry in source["files"]:
            data = (ARCHIVE.parent.parent.parent.parent / entry["archive_path"]).read_bytes() if False else None
            path = Path(__file__).resolve().parents[2] / entry["archive_path"]
            data = path.read_bytes()
            assert len(data) == entry["size"]
            assert hashlib.sha256(data).hexdigest() == entry["sha256"]

    def fact_id_retry_bound() -> None:
        values = [f"00000000-0000-4000-8000-{i:012x}" for i in range(1, 10)]
        assert O.select_fresh_fact_id(values[:8], values[:7]) == values[7]
        assert O.select_fresh_fact_id(values, values[:8]) is None
        assert O.select_fresh_fact_id([values[0], values[0]], [values[0]]) is None
        rejected(lambda: O.select_fresh_fact_id(["not-a-fact-id"], []))

    def cleanup_output_matrix() -> None:
        for phase, allowed in O.CLEANUP_PHASE_OUTPUT_MATRIX.items():
            for bits in range(16):
                counts = tuple((bits >> shift) & 1 for shift in range(4))
                assert O.cleanup_output_pair_allowed(phase, counts) == (counts in allowed)
            assert not O.cleanup_output_pair_allowed(phase, (True, 1, 0, 0))
            assert not O.cleanup_output_pair_allowed(phase, (-1, 1, 0, 0))
            assert not O.cleanup_output_pair_allowed(phase, (2, 1, 0, 0))
        assert not O.cleanup_output_pair_allowed("ROLLBACK_REQUIRED", (1, 1, 0, 1))
        assert O.cleanup_output_pair_allowed("ROLLBACK_REQUIRED", (1, 1, 1, 0))

    def matrix_integrity() -> None:
        matrix = json.loads((Path(__file__).resolve().parent / "matrix.json").read_text(encoding="utf-8"))
        cases = matrix["cases"]
        assert matrix["test_count"] == 93 == len(cases)
        assert len({case["id"] for case in cases}) == len(cases)
        assert set(matrix["counts_by_domain"]) == set("ABCDEFGH")
        required = ("id", "domain", "priority", "title", "contract_clauses", "qa_plan_v1_3_refs", "observable_invariant", "synthetic_fixture", "operation_steps", "expected_safe_result", "evidence_fields", "required_runtime_seams", "current_status", "current_reason")
        for case in cases:
            assert case["id"].startswith(case["domain"] + "-")
            assert all(case[name] for name in required)
            assert case["priority"] in {"P0", "P1"}
            assert case["current_status"] in {"NOT_RUN", "BLOCKED"}
            assert case["current_status"] != "PASS"
        for domain in "ABCDEFGH":
            assert {case["priority"] for case in cases if case["domain"] == domain} == {"P0", "P1"}

    def evidence_schema_mutations() -> None:
        node = json.loads(Path(__file__).with_name("evidence.schema.json").read_text(encoding="utf-8"))
        item = {"test_id": "QA-ST-001-HMAC-AND-DISPLAY-VECTORS", "candidate_sha": None, "candidate_tree": None, "harness_sha": "0" * 64, "command": ["py"], "seed": "fixed-test-seed", "rc": 0, "status": "PASS", "scope": "HARNESS_SELF_TEST", "expected": "oracle vector", "actual": {"detail": "fixed"}, "evidence": {"detail": "fixed"}, "duration_ms": 0, "domain": "SELF", "priority": "P0", "fixture_id": "QA_SELFTEST_SCHEMA", "temp_root_label": "NOT_CREATED_SELFTEST"}
        report = {"schema_version": "1.0", "kind": "m7_v21_harness_report", "scope": "HARNESS_SELF_TEST", "started_at": "2026-12-30T00:00:00Z", "finished_at": "2026-12-30T00:00:01Z", "harness_sha": "0" * 64, "harness_baseline_commit": "1" * 40, "command": ["py"], "seed": "fixed-test-seed", "authority": {"contract_id": O.CONTRACT_ID, "schema_version": "2.1", "commit": O.AUTHORITY_COMMIT, "tree": O.AUTHORITY_TREE}, "candidate": {"sha": None, "tree": None, "adapter": None}, "scope_boundary": "selftest only", "product_runtime_pass": False, "counts": {"PASS": 1, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0}, "exit_code": 0, "results": [item]}
        assert O.schema_valid(report, node, node)
        for name, mutate in (("pass", lambda x: x.__setitem__("product_runtime_pass", True)), ("missing", lambda x: x.pop("results")), ("seed", lambda x: x.__setitem__("seed", "")), ("status", lambda x: x["results"][0].__setitem__("status", "MAYBE")), ("extra", lambda x: x.__setitem__("raw_serial", "do-not-store"))):
            candidate = copy.deepcopy(report)
            mutate(candidate)
            assert not O.schema_valid(candidate, node, node), name

    controls = [
        ("QA-ST-001-HMAC-AND-DISPLAY-VECTORS", vectors),
        ("QA-ST-002-DOMAIN-SEPARATION-MUTATIONS", domain_mutations),
        ("QA-ST-003-KEY-AND-CANONICAL-REJECTIONS", key_inputs),
        ("QA-ST-004-FROZEN-90C-EXACT-255-BYTES", legacy_exact),
        ("QA-ST-005-FROZEN-90C-RAW-MUTATIONS", legacy_mutations),
        ("QA-ST-006-RAW-VS-CANONICAL-DIGEST", raw_digest_fixture),
        ("QA-ST-007-RFC3339-PROFILE-POSITIVE", time_profile),
        ("QA-ST-008-RFC3339-AND-UTC-OVERFLOW-REJECTIONS", time_rejections),
        ("QA-ST-009-TIME-EQUIVALENCE-ONE-MICROSECOND", time_equivalence),
        ("QA-ST-010-UTC-YEAR-BOUNDARIES", time_boundaries),
        ("QA-ST-011-UUID-SHAPE-WITHOUT-ENTROPY-CLAIM", uuid_observations),
        ("QA-ST-012-JSON-SCHEMA-FROZEN-LEGACY-POSITIVE", schema_legacy_positive),
        ("QA-ST-013-JSON-SCHEMA-LEGACY-MUTATIONS", schema_legacy_mutations),
        ("QA-ST-014-JSON-SCHEMA-RECURSIVE-ITEMS", schema_recursive),
        ("QA-ST-015-JSON-SCHEMA-NULLABLE-CONDITIONALS", schema_conditionals),
        ("QA-ST-016-JSON-SCHEMA-ONEOF-UNIQUE-BOOL-INT", schema_combinators),
        ("QA-ST-017-PUBLIC-SURFACE-SCANNER-MUTATIONS", scanner_clean_and_leaks),
        ("QA-ST-018-CONTRACT-RELATIVE-PATHS", relative_paths),
        ("QA-ST-019-AUTHORITY-ARCHIVE-BYTE-INTEGRITY", archive_integrity),
        ("QA-ST-020-FACT-ID-BOUNDED-COLLISION-MODEL", fact_id_retry_bound),
        ("QA-ST-021-CLEANUP-PHASE-OUTPUT-MATRIX", cleanup_output_matrix),
        ("QA-ST-022-MATRIX-INTEGRITY-AND-NO-PASS", matrix_integrity),
        ("QA-ST-023-EVIDENCE-SCHEMA-MUTATIONS", evidence_schema_mutations),
    ]
    for test_id, function in controls:
        case(test_id, function)
    passed = sum(x["status"] == "PASS" for x in results)
    return {
        "schema_version": "1.0",
        "scope": "HARNESS_SELF_TEST",
        "implementation_touched": False,
        "product_runtime_pass": False,
        "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results)},
        "results": results,
    }


def main() -> int:
    report = run_selftest()
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["counts"]["FAIL"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
