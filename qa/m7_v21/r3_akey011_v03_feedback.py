"""Generate Item267 machine feedback for R3 Trusted Backup draft v0.3."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from qa.m7_v21 import r3_akey011_v03_oracle as O


ROOT = Path(__file__).resolve().parents[2]
OLD_FEEDBACK = ROOT / "qa/m7_v21/item262_v02_feedback.json"
EVIDENCE = ROOT / "docs/qa/m7-v21/evidence/item267-r3-akey011-v03-vectors.json"
ITEM256 = ROOT / "qa/m7_v21/item256_status.json"


CLAUSE_EVIDENCE = {
    "R3-TB-001": "v0.2 owner-only actor/mode rules are incorporated by v0.3 section 0; no delegated QA actor or fallback production mode is introduced.",
    "R3-TB-002": "v0.2 canonical UTC microsecond and zero-skew cutoff rules remain incorporated; new synthetic timestamps and decisions use the same closed T_TIME.",
    "R3-TB-003": "v0.3 fixes strict UUIDv4 fact/copy/role tokens, fixes stored-payload.json and adds no-self-hash rules. Residual: r3audit has no defined audit_entry_id/path (V03-GAP-02).",
    "R3-TB-004": "v0.3 fixes wrapped receipt/durability and role paths; ciphertext_b64url still lacks its exact canonical type/length rule (V03-GAP-03), and r3audit path is incomplete (V03-GAP-02).",
    "R3-TB-005": "v0.3 fixes P1/RSA-3072/custody envelope and role separation. New ADMIN/WRAP registry entry field names, key_usage/protection enums and custody locator are still not closed (V03-GAP-04).",
    "R3-TB-006": "v0.3 fixes generated pin path, wheel inventory exclusion, build_code_identity and build-input raw pins/self-hash. Residuals remain purpose order (V03-GAP-01), proof artifact pins (V03-GAP-05), decision/use ledger fields (V03-GAP-06), reserved-root regex (V03-GAP-07).",
    "R3-TB-007": "v0.3 fixes multi-copy writer/durability failure semantics and signed Owner decision. Residuals: audit id/path (V03-GAP-02), decision ledgers/encoding (V03-GAP-06), retirement/recovery authority (V03-GAP-08).",
    "R3-TB-008": "v0.2 protected upgrade request/result selector/confirmation rules are incorporated; v0.3 adds exact P1/durability failure mapping.",
    "R3-TB-009": "v0.3 expands policy constants, epoch and previous_journal_pin and separates consumption digest inputs. Residual exact proof/journal tables remain V03-GAP-02/05/06/07/08.",
    "R3-TB-010": "v0.3 separates authorization evidence/decision token formulas and adds signed Owner decision/ledger rules. Residual exact table/ledger gaps are V03-GAP-01/05/06.",
    "R3-TB-011": "Frozen 6dea 32 fields/13 phases/11 rollback steps/6 roles/24 raw roles were read-only rechecked. Machine diff/crosswalk/legacy regression remain GAP-09 controlled-candidate obligations.",
    "R3-TB-012": "Protected state/reason/exit/redaction mapping is preserved; v0.3 closes false/missing durability to FAIL/BACKUP_VERIFICATION_FAILED/30 without false zero-write claims.",
    "R3-TB-013": "Owner Item263 C-01..C-05 all-A is formally incorporated as draft policy. Exact registry/root/lineage/retirement/recovery schema gaps remain V03-GAP-04/06/07/08; real resources are NOT_RUN.",
    "R3-TB-014": "E-01/02/03/04 text baselines remain; v0.3 exact schema work still needs the controlled candidate and crosses residual tables V03-GAP-05/06.",
    "R3-TB-015": "Item256 limitation and A74 0/74 NOT_RUN counts are preserved; synthetic tests do not become runtime A74 PASS.",
    "R3-TB-016": "QA independently verified inputs and vectors and returns precise residuals; this is review feedback, not freeze, authority or implementation approval.",
}


RESIDUAL_BY_ID: dict[str, list[str]] = {
    "Q-R3-TB-003-03": ["V03-GAP-01"],
    "Q-R3-TB-006-03": ["V03-GAP-01"],
    "Q-R3-TB-003-04": ["V03-GAP-02"],
    "Q-R3-TB-004-02": ["V03-GAP-02"],
    "Q-R3-TB-007-03": ["V03-GAP-02"],
    "Q-R3-TB-004-01": ["V03-GAP-03"],
    "Q-R3-TB-005-01": ["V03-GAP-04"],
    "Q-R3-TB-005-02": ["V03-GAP-04"],
    "Q-R3-TB-013-04": ["V03-GAP-04", "V03-GAP-06", "V03-GAP-08"],
    "Q-R3-TB-009-02": ["V03-GAP-05"],
    "Q-R3-TB-009-03": ["V03-GAP-05"],
    "Q-R3-TB-010-02": ["V03-GAP-06"],
    "Q-R3-TB-013-01": ["V03-GAP-07"],
    "Q-R3-TB-013-03": ["V03-GAP-08"],
}
CANDIDATE_OBLIGATION_IDS = {
    "Q-R3-TB-011-01", "Q-R3-TB-011-02", "Q-R3-TB-011-03", "Q-R3-TB-014-03", "Q-R3-TB-016-01",
}


GAP_DISPOSITION = [
    {"gap": "V02-HOLD-01", "qa_status": "CLOSED_BY_VERIFIED_METADATA_ERRATUM", "residual_ids": []},
    {"gap": "V02-GAP-01", "qa_status": "PARTIAL_V0_3_PURPOSE_MAPPING_CLOSED_ORDER_CONTRADICTION", "residual_ids": ["V03-GAP-01"]},
    {"gap": "V02-GAP-02", "qa_status": "PARTIAL_STRICT_TOKENS_CLOSED_AUDIT_ID_PATH_MISSING", "residual_ids": ["V03-GAP-02"]},
    {"gap": "V02-GAP-03", "qa_status": "RULE_TEXT_CLOSED_SYNTHETIC_FORMULAS_VERIFIED_MACHINE_CANDIDATE_OPEN", "residual_ids": []},
    {"gap": "V02-GAP-04", "qa_status": "PARTIAL_P1_CORE_CLOSED_CIPHERTEXT_AND_ROLE_REGISTRY_EXACTNESS_OPEN", "residual_ids": ["V03-GAP-03", "V03-GAP-04"]},
    {"gap": "V02-GAP-05", "qa_status": "RULE_TEXT_CLOSED_SYNTHETIC_NEGATIVES_PASS_REAL_DURABILITY_NOT_RUN", "residual_ids": []},
    {"gap": "V02-GAP-06", "qa_status": "PARTIAL_TABLES_EXPANDED_EXACT_ARTIFACT_LEDGER_GAPS_OPEN", "residual_ids": ["V03-GAP-05", "V03-GAP-06"]},
    {"gap": "V02-GAP-07", "qa_status": "PARTIAL_DECISION_TOKEN_CLOSED_LEDGER_AND_RECOVERY_NONCE_AUTHORITY_OPEN", "residual_ids": ["V03-GAP-06", "V03-GAP-08"]},
    {"gap": "V02-GAP-08", "qa_status": "PARTIAL_ROOT_GRAMMAR_CLOSED_RESERVED_NAMES_AND_LINEAGE_AUTHORITY_OPEN", "residual_ids": ["V03-GAP-07", "V03-GAP-08"]},
    {"gap": "V02-GAP-09", "qa_status": "OPEN_CONTROLLED_CANDIDATE_MACHINE_OBLIGATION_NOT_DELIVERED", "residual_ids": []},
    {"gap": "V02-GAP-10", "qa_status": "OWNER_ALL_A_POLICY_INCORPORATED_EXACT_RULE_GAPS_REMAIN", "residual_ids": ["V03-GAP-03", "V03-GAP-04", "V03-GAP-06", "V03-GAP-07", "V03-GAP-08"]},
]


def build_feedback() -> dict[str, Any]:
    matrix_raw = Path(O.MATRIX_V03_PATH).read_bytes()
    matrix = O.strict_json(matrix_raw)
    manifest = O.strict_json(Path(O.MANIFEST_V03_PATH).read_bytes())
    old_rows = {row["ambiguity_id"]: row for row in json.loads(OLD_FEEDBACK.read_text(encoding="utf-8"))["resolution_feedback_45"]}
    rows: list[dict[str, Any]] = []
    for source in matrix["resolutions"]:
        ambiguity_id = source["id"]
        parts = ambiguity_id.split("-")
        clause = parts[1] + "-" + parts[2] + "-" + parts[3]
        residual_ids = RESIDUAL_BY_ID.get(ambiguity_id, [])
        if residual_ids:
            disposition = "RESIDUAL_EXACT_TEXT_OR_SCHEMA_GAP"
        elif ambiguity_id in CANDIDATE_OBLIGATION_IDS:
            disposition = "RULE_TEXT_CONFIRMED_MACHINE_DELIVERY_REMAINS_OPEN"
        else:
            disposition = "CONFIRMED_IN_V0_3_RULE_TEXT"
        rows.append({
            "ambiguity_id": ambiguity_id, "r3_tb_clause": clause,
            "original_v02_issue": old_rows[ambiguity_id]["original_issue"],
            "original_v02_recommendation": old_rows[ambiguity_id]["original_recommendation"],
            "v03_matrix_status": source["v03_status"], "v03_matrix_basis": source["v03_basis"],
            "candidate_machine_artifact_required_by_matrix": source.get("candidate_machine_artifact_required"),
            "qa_disposition": disposition, "residual_gap_ids": residual_ids,
            "qa_text_evidence": CLAUSE_EVIDENCE[clause],
            "schema_rule_feedback": "QA_TEST_ONLY_PARITY_COMPLETED" if not residual_ids else "PARITY_COMPLETED_WITH_V03_RESIDUAL",
            "real_runtime_crypto_acl_custody_durability_status": "NOT_RUN_UNVERIFIED",
        })
    assert len(rows) == 45 and len({r["ambiguity_id"] for r in rows}) == 45
    evidence_raw = EVIDENCE.read_bytes(); evidence = json.loads(evidence_raw)
    status = json.loads(ITEM256.read_text(encoding="utf-8"))
    clause_feedback = []
    for clause in sorted(CLAUSE_EVIDENCE):
        associated = [r for r in rows if r["r3_tb_clause"] == clause]
        clause_feedback.append({
            "clause_id": clause, "qa_evidence": CLAUSE_EVIDENCE[clause],
            "ambiguity_ids": [r["ambiguity_id"] for r in associated],
            "confirmed_ids": [r["ambiguity_id"] for r in associated if r["qa_disposition"] == "CONFIRMED_IN_V0_3_RULE_TEXT"],
            "candidate_obligation_ids": [r["ambiguity_id"] for r in associated if r["qa_disposition"] == "RULE_TEXT_CONFIRMED_MACHINE_DELIVERY_REMAINS_OPEN"],
            "residual_ids": [r["ambiguity_id"] for r in associated if r["qa_disposition"] == "RESIDUAL_EXACT_TEXT_OR_SCHEMA_GAP"],
            "qa_v03_status": "CONFIRMED_TEXT_WITH_RECORDED_RESIDUALS" if any(r["qa_disposition"].startswith("RESIDUAL") for r in associated) else "CONFIRMED_OR_OBLIGATION_ONLY",
            "real_runtime_status": "NOT_RUN_UNVERIFIED",
        })
    disposition_counts = {key: sum(r["qa_disposition"] == key for r in rows) for key in sorted({r["qa_disposition"] for r in rows})}
    return {
        "kind": "QA_M7_V21_ITEM267_R3_AKY011_V03_FEEDBACK", "schema_version": "1.0", "recorded_date": "2026-12-30",
        "qa_item": 267, "references": {"design_item": 258, "historical_v02_item": 262, "owner_item": 263, "resource_item": 256},
        "status": "FEEDBACK_DELIVERED_V03_TEXT_HAS_EXACT_RESIDUAL_GAPS_NOT_RATIFIED_NOT_NORM",
        "authority": {
            "draft_id": "ADBFLOW-V22-R3-AKEY011-OWNER-TRUSTED-BACKUP-DRAFT-0.3",
            "draft_status": O.DRAFT_V03_STATUS, "draft_path": O.DRAFT_V03_PATH,
            "draft_bytes": len(Path(O.DRAFT_V03_PATH).read_bytes()), "draft_sha256": O.sha256_hex(Path(O.DRAFT_V03_PATH).read_bytes()),
            "matrix_path": O.MATRIX_V03_PATH, "matrix_bytes": len(matrix_raw), "matrix_sha256": O.sha256_hex(matrix_raw),
            "manifest_path": O.MANIFEST_V03_PATH, "manifest_bytes": len(Path(O.MANIFEST_V03_PATH).read_bytes()), "manifest_sha256": O.sha256_hex(Path(O.MANIFEST_V03_PATH).read_bytes()),
            "owner_item263_bytes": O.OWNER_263_BYTES, "owner_item263_sha256": O.OWNER_263_SHA256,
            "input_status": "EXACT_BYTES_SHA_AND_BINDINGS_VERIFIED_NO_HOLD",
            "v02_metadata_erratum": {"actual_bytes": 10317, "prior_incorrect_claim": 10315, "sha256": "60d9e47b84bc234657251fee38c097ad606eb0a59c9b5f6353b4f7f8bfbd3b18", "v03_carries_correct_value": True},
            "draft_ratified": False, "revision_frozen": False, "norm_or_implementation_authorized": False,
            "manifest_status": manifest["status"], "manifest_declares_45_text_closed": manifest["closure_summary"]["closed_in_v03_text"],
        },
        "matrix_claim": {"ambiguities_total": 45, "closed_in_v03_text": 45, "qa_disposition_counts": disposition_counts, "qa_independent_text_gap_count": len(O.QA_RESIDUAL_GAPS), "matrix_45_closed_is_not_QA_ratification": True},
        "gap_disposition": GAP_DISPOSITION,
        "qa_residual_gaps": O.QA_RESIDUAL_GAPS,
        "owner_selection_incorporated_as_draft_rules": {
            "selection": "OWNER_SELECTED_A_ITEM263_E2690", "C-01": "A", "C-02": "A", "C-03": "A", "C-04": "A", "C-05": "A",
            "v03_is_draft": True, "real_resources_available_or_testable": False, "not_norm_or_implementation_authority": True,
        },
        "clause_feedback": clause_feedback,
        "resolution_feedback_45": rows,
        "vectors": {
            "evidence_path": "docs/qa/m7-v21/evidence/item267-r3-akey011-v03-vectors.json",
            "evidence_bytes": len(evidence_raw), "evidence_sha256": O.sha256_hex(evidence_raw),
            "scope": evidence["fixture_scope"], "counts": evidence["counts"],
            "what_passed": "TEST_ONLY schema/formula/token/build/P1 envelope-synthetic/durability/decision/replay/root/crosswalk parity plus explicit gap detection",
            "what_is_not_run": "real Windows CNG/RSA-3072/AES-GCM/TPM provider custody, Owner ACL/volumes/copies/destruction/recovery, physical durability/power loss, runtime schemas/validator/implementation, adapter/A74/B14/C5",
        },
        "item256_unchanged": {
            "label": "OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION", "counts": status["current_counts"],
            "formal_independent_qa_signoff": "PENDING_NOT_SIGNED", "no_readiness_or_product_pass": True,
        },
        "v04_or_contract_convergence": [
            "Resolve V03-GAP-01 purpose ordering contradiction and V03-GAP-02 audit_entry_id/path.",
            "Close V03-GAP-03/04 P1 ciphertext and per-role registry/key/custody-locator schemas.",
            "Close V03-GAP-05/06 proof artifact_pins/auth field crosswalk and Owner ledger/signature encoding.",
            "Close V03-GAP-07/08 reserved-root grammar and durable rotation/retirement/recovery authority.",
            "Then contract worker publishes controlled machine schemas/crosswalks/validator/vectors/legacy regression; QA reviews exact candidate before any freeze/implementation.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate QA Item267 v0.3 feedback JSON")
    parser.add_argument("--output", default="qa/m7_v21/item267_v03_feedback.json")
    args = parser.parse_args()
    report = build_feedback()
    target = ROOT / args.output
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"rows": len(report["resolution_feedback_45"]), "gaps": len(report["qa_residual_gaps"]), "counts": report["matrix_claim"]["qa_disposition_counts"], "status": report["status"], "output": str(target)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
