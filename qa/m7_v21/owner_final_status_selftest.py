"""Mutation tests for the Owner final A-only decision and evidence guards."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Callable

from . import oracle
from . import owner_final_status as V

ROOT = Path(__file__).resolve().parents[2]
STATUS_PATH = ROOT / "docs/qa/m7-v21/evidence/runtime-qa-owner-final-status.json"
MATRIX_PATH = ROOT / "qa/m7_v21/matrix.json"


def _sample_report() -> dict:
    manifest_sha = "d" * 64
    preflight_sha = "e" * 64
    candidate_sha = "a" * 40
    candidate_tree = "b" * 40
    adapter_spec = "qa.m7_v21.adapters.a_only_selftest:create"
    item = {
        "test_id": "D-FS-001", "candidate_sha": candidate_sha, "candidate_tree": candidate_tree, "harness_sha": "c" * 64,
        "command": ["py", "-3.14", "-B", "-m", "qa.m7_v21.harness"], "seed": "fixed-selftest", "rc": 0, "status": "PASS",
        "scope": "REAL_UNPRIVILEGED_WINDOWS", "expected": "root-confined real Windows behavior", "actual": {"detail": "selftest", "runtime_process_invoked": True},
        "evidence": {"detail": "selftest", "runtime_process_invoked": True}, "duration_ms": 1, "domain": "D", "priority": "P0", "fixture_id": "QA-SELFTEST",
        "temp_root_label": "QA_OWNED_TEMP", "resource_profile": None, "evidence_label": "REAL_UNPRIVILEGED_WINDOWS", "owner_final_class": "A",
        "authoritative_freeze_commit": "6dea75f225b86252130b02be914828727a85187a",
        "authoritative_freeze_tree": "51632f327fa57d524b8c77ea8644e310954906c1",
        "runtime_candidate_commit": candidate_sha, "runtime_candidate_tree": candidate_tree,
        "delivery_manifest_sha256": manifest_sha, "preflight_record_sha256": preflight_sha,
        "actor_enrollment_addendum_sha256": "1" * 64, "compiled_pin_sha256": "5" * 64,
    }
    authority = {
        "contract_id": "adbflow-phase1-v2-hardened-r2", "schema_version": "2.2",
        "commit": "6dea75f225b86252130b02be914828727a85187a", "tree": "51632f327fa57d524b8c77ea8644e310954906c1",
        "status": "APPROVED_FROZEN_AUTHORITATIVE", "final_authority": True, "authoritative_runtime_contract": True,
        "annotated_tag_ref": "refs/tags/adbflow-v2.2-r2-authoritative-freeze-corrected",
        "annotated_tag_object": "35c0b5b3387232746beeb76cb205cac3ca1d7cda",
        "annotated_tag_kind": "ANNOTATED_NON_GPG_TAG", "cryptographic_signature": False,
        "sole_parent": "9b702281064bf4747878869853aba69d3152eb53",
        "sole_parent_disposition": "REJECTED_FREEZE_CONFIRMATION_RETAINED_AS_AUDIT_ONLY",
        "raw_live_projection_sha256": "76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d",
        "reviewed_normalized_projection_sha256": "d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f",
        "nonstatus_semantic_payload_sha256": "39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0",
        "independent_qa_signoff": "PENDING_NOT_SIGNED",
    }
    delivery = {
        "manifest_path": "artifacts/runtime-candidate-selftest/delivery-manifest.json", "manifest_bytes": 100, "manifest_sha256": manifest_sha,
        "preflight_record_path": "docs/qa/m7-v21/evidence/preflight-selftest.json", "preflight_record_sha256": preflight_sha,
        "preflight_id": "preflight-selftest-candidate", "preflight_status": "FINAL_READY_BOUND",
        "readiness_status": "FINAL_READY_BOUND", "execution_ready": True,
        "adapter_binding_status": "BOUND", "adapter_spec": adapter_spec, "candidate_branch": "runtime/adbflow-v2-m7-selftest",
        "candidate_commit": candidate_sha, "candidate_tree": candidate_tree, "archive_sha256": "f" * 64, "archive_bytes": 1,
        "actor_enrollment_addendum_sha256": "1" * 64, "actor_binding_digest": "3" * 64,
        "task_anchor": "task_0123456789abcdef", "compiled_pin_sha256": "5" * 64,
        "actor_enrollment_status": "VERIFIED_STAGE2_ENROLLED_FINAL_BUILD",
        "actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR", "owner_only_pin_used": False,
    }
    return {
        "schema_version": "1.0", "kind": "m7_v21_harness_report", "scope": "REAL_UNPRIVILEGED_WINDOWS",
        "started_at": "2026-12-30T00:00:00Z", "finished_at": "2026-12-30T00:00:01Z", "harness_sha": "c" * 64,
        "harness_baseline_commit": "1" * 40, "command": ["py"], "seed": "fixed-selftest",
        "authority": authority, "runtime_candidate_delivery": delivery,
        "candidate": {"sha": candidate_sha, "tree": candidate_tree, "parent_commit": "6dea75f225b86252130b02be914828727a85187a", "archive_sha256": "f" * 64, "archive_bytes": 1, "adapter": {"adapter": adapter_spec, "candidate_sha": candidate_sha, "candidate_tree": candidate_tree, "bound_public_entries": ["selftest"], "supported_seams": ["FILESYSTEM_OBSERVE"]}},
        "scope_boundary": "REAL_UNPRIVILEGED_WINDOWS A-only selftest",
        "product_runtime_pass": False, "full_runtime_gate_satisfied": False, "no_93_pass_claim": True,
        "counts": {"PASS": 1, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0}, "exit_code": 0, "results": [item],
    }


def run_selftest() -> dict:
    status = json.loads(STATUS_PATH.read_text(encoding="utf-8"))
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    evidence_schema = V._schema(V.EVIDENCE_SCHEMA_PATH)
    results: list[dict[str, object]] = []

    def check(test_id: str, fn: Callable[[], None]) -> None:
        try: fn()
        except Exception as exc: results.append({"test_id": test_id, "status": "FAIL", "detail": type(exc).__name__})
        else: results.append({"test_id": test_id, "status": "PASS", "detail": "EXPECTED_GUARD_OBSERVED"})

    def actual_status() -> None:
        errors = V.validate_owner_status(status, matrix=matrix); assert errors == [], errors[:5]

    def exact_sets_counts() -> None:
        assert len(status["sets"]["A"]) == 74 and len(status["sets"]["B"]) == 14 and len(status["sets"]["C"]) == 5
        assert len(set(status["sets"]["A"]) | set(status["sets"]["B"]) | set(status["sets"]["C"])) == 93
        assert status["counts"]["owner_untested_non_a_count"] == 19
        assert all(item["current_pass"] is False for item in status["items"])
        assert matrix["overall_status"] == "DEGRADED_OWNER_APPROVED_A_ONLY"
        assert sum(case["current_status"] == "NOT_RUN" for case in matrix["cases"]) == 88
        assert sum(case["current_status"] == "BLOCKED" for case in matrix["cases"]) == 5

    def report_pass() -> None:
        errors = V.validate_evidence_report(_sample_report()); assert errors == [], errors

    def status_mutation(name: str, mutate: Callable[[dict], None], expected: str) -> None:
        def inner() -> None:
            candidate = copy.deepcopy(status); mutate(candidate); errors = V.validate_owner_status(candidate, matrix=matrix)
            assert any(expected in item for item in errors), errors[:8]
        check("QA-OWNER-FINAL-ST-" + name, inner)

    def report_mutation(name: str, mutate: Callable[[dict], None], expected: str) -> None:
        def inner() -> None:
            report = copy.deepcopy(_sample_report()); mutate(report)
            schema_errors = oracle.schema_errors(report, evidence_schema, evidence_schema); validator_errors = V.validate_evidence_report(report)
            assert schema_errors or any(expected in item for item in validator_errors), (schema_errors[:4], validator_errors[:4])
        check("QA-OWNER-FINAL-ST-" + name, inner)

    check("QA-OWNER-FINAL-ST-001-ACTUAL-STATUS-AND-MATRIX", actual_status)
    check("QA-OWNER-FINAL-ST-002-EXACT-SETS-COUNTS-CURRENT-STATUS", exact_sets_counts)
    check("QA-OWNER-FINAL-ST-003-REAL-A-EVIDENCE-SCHEMA-POSITIVE", report_pass)
    status_mutation("004-B-SIM-APPROVED-TRUE", lambda x: next(i for i in x["items"] if i["id"] == "A-KEY-009").update({"simulation_approved": True}), "B_FORBIDDEN_FLAG")
    status_mutation("005-B-SIM-EXECUTED-TRUE", lambda x: next(i for i in x["items"] if i["id"] == "C-FACT-004").update({"simulation_executed": True}), "B_FORBIDDEN_FLAG")
    status_mutation("006-B-SIM-AUTH-NOT-WITHDRAWN", lambda x: next(i for i in x["items"] if i["id"] == "F-DUR-006").update({"simulation_authorization": "APPROVED"}), "B_SIMULATION_AUTHORIZATION_NOT_WITHDRAWN")
    status_mutation("007-B-SEAM-AUTHORIZED", lambda x: next(i for i in x["items"] if i["id"] == "F-DUR-009").update({"fault_seam_authorized": True}), "B_FORBIDDEN_FLAG")
    status_mutation("008-B-PASS", lambda x: next(i for i in x["items"] if i["id"] == "G-BOOT-008").update({"current_pass": True}), "ITEM_CANNOT_PASS_NOW")
    status_mutation("009-C-RESOURCE-AVAILABLE", lambda x: next(i for i in x["items"] if i["id"] == "D-FS-004").update({"resource_available": True}), "C_RESOURCE_OR_SUBSTITUTE_CLAIM_INVALID")
    status_mutation("010-C-PASS", lambda x: next(i for i in x["items"] if i["id"] == "F-DUR-011").update({"current_pass": True}), "ITEM_CANNOT_PASS_NOW")
    status_mutation("011-UNTESTED-COUNT-18", lambda x: x["counts"].update({"owner_untested_non_a_count": 18}), "COUNT_MISMATCH:owner_untested_non_a_count")
    status_mutation("012-OVERALL-FULL-PASS", lambda x: x.update({"overall_status": "FULL_RUNTIME_PASS"}), "OVERALL_STATUS_MUST_BE_DEGRADED_OWNER_APPROVED_A_ONLY")
    status_mutation("013-FULL-GATE-TRUE", lambda x: x.update({"full_runtime_gate_satisfied": True}), "FORBIDDEN_TRUE_FLAG:full_runtime_gate_satisfied")
    status_mutation("014-NO93-CLAIM-FALSE", lambda x: x.update({"no_93_pass_claim": False}), "NO_93_PASS_CLAIM_MUST_BE_TRUE")
    status_mutation("015-MISSING-ID", lambda x: x["items"].pop(), "ITEM_SET_MUST_BE_EXACT_93_UNIQUE")
    status_mutation("016-DUPLICATE-ID", lambda x: x["items"].__setitem__(1, copy.deepcopy(x["items"][0])), "ITEM_SET_MUST_BE_EXACT_93_UNIQUE")
    status_mutation("017-A-CURRENT-PASS", lambda x: next(i for i in x["items"] if i["id"] == "B-HMAC-001").update({"execution_status": "PASS"}), "SCHEMA:")
    status_mutation("018-A-NOT-AUTHORIZED", lambda x: next(i for i in x["items"] if i["id"] == "H-TIME-001").update({"authorized_future_real_execution": False}), "A_FINAL_STATE_INVALID")
    status_mutation("019-A-SIM-EXECUTED", lambda x: next(i for i in x["items"] if i["id"] == "D-FS-001").update({"simulation_executed": True}), "A_CANNOT_HAVE_SIMULATION_EXECUTION")
    status_mutation("020-PRODUCT-PASS-TRUE", lambda x: x.update({"product_runtime_pass": True}), "FORBIDDEN_TRUE_FLAG:product_runtime_pass")
    report_mutation("021-EVIDENCE-B14-PASS", lambda r: r["results"][0].update({"test_id": "A-KEY-009", "owner_final_class": "B"}), "B14_PASS_FORBIDDEN")
    report_mutation("022-EVIDENCE-C5-PASS", lambda r: r["results"][0].update({"test_id": "D-FS-004", "owner_final_class": "C"}), "C5_PASS_FORBIDDEN")
    report_mutation("023-EVIDENCE-PRODUCT-PASS", lambda r: r.update({"product_runtime_pass": True}), "PRODUCT_RUNTIME_PASS_FORBIDDEN")
    report_mutation("024-REAL-A-LABEL-MISSING", lambda r: (r["results"][0].pop("evidence_label"), r["results"][0].update({"test_id": "B-HMAC-001"})), "SCHEMA:")
    report_mutation("025-SIM-LABEL-REJECTED", lambda r: r["results"][0].update({"evidence_label": "SIMULATED_FAULT_INJECTION"}), "SCHEMA:")
    report_mutation("026-FULL-GATE-TRUE", lambda r: r.update({"full_runtime_gate_satisfied": True}), "SCHEMA:")
    report_mutation("027-NO93-CLAIM-MISSING", lambda r: r.pop("no_93_pass_claim"), "SCHEMA:")
    def historical_b_subprobe() -> None:
        report = _sample_report(); report["scope"] = "RUNTIME_FAKE_ROOT_CANDIDATE"; report["results"][0].update({"scope": "RUNTIME_FAKE_ROOT_CANDIDATE", "test_id": "F-DUR-001", "status": "PASS"}); report["results"][0].pop("owner_final_class"); report["results"][0].pop("evidence_label"); report.pop("full_runtime_gate_satisfied"); report.pop("no_93_pass_claim")
        schema_errors = oracle.schema_errors(report, evidence_schema, evidence_schema); validator_errors = V.validate_evidence_report(report); assert schema_errors == [] and validator_errors == [], (schema_errors[:4], validator_errors[:4])
    check("QA-OWNER-FINAL-ST-028-HISTORICAL-B-SUBPROBE-COMPAT", historical_b_subprobe)
    passed = sum(x["status"] == "PASS" for x in results)
    return {"schema_version": "1.0", "scope": "HARNESS_OWNER_FINAL_STATUS_SELFTEST", "product_runtime_pass": False, "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results)}, "results": results}


def main() -> int:
    report = run_selftest(); print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)); return 0 if report["counts"]["FAIL"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
