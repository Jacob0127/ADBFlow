"""Generate the Item262 machine feedback from QA-owned audited dispositions.

This generator reads the read-only Architecture inputs and the QA vector
evidence. It never imports runtime or changes an input/evidence artifact.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from qa.m7_v21 import r3_akey011_v02_oracle as O


ROOT = Path(__file__).resolve().parents[2]
OLD_FEEDBACK = ROOT / "qa/m7_v21/item255_256_r3_feedback.json"
EVIDENCE = ROOT / "docs/qa/m7-v21/evidence/item262-r3-akey011-v02-vectors.json"
ITEM256 = ROOT / "qa/m7_v21/item256_status.json"


CLAUSE_EVIDENCE = {
    "R3-TB-001": "v0.2 §1.1 fixes STATE_ROOT_OWNER/owner SID binding; §1.3 closes modes/reason/exit/state and zero-write failures. Owner A policy remains deployment policy input, not a new actor enum.",
    "R3-TB-002": "v0.2 §1.2 fixes strict UTC microseconds, zero skew, ordering, source-signed receipt/ceremony and append-only audit pins. Independent source existence/OS/media remains NOT_RUN.",
    "R3-TB-003": "v0.2 §2.2 fixes manifest closed fields, removes manifest_digest_input, defines one signature-core omission, strict stored signature and external raw digest. Purpose enum and role-regex defects remain below.",
    "R3-TB-004": "v0.2 §2.3 fixes payload/receipt/audit closed schemas, signature cores and P0/P1 branches. Exact bundle names are fixed, but regex and durability-false semantics remain below.",
    "R3-TB-005": "v0.2 §2.1 fixes owner actor/anchor/source/registry formulas and P-256 DER SPKI key membership; proof has no signature field. Actual dedicated Owner CNG/custody and selected-C-04 schema remain NOT_RUN/not incorporated.",
    "R3-TB-006": "v0.2 §3 fixes external pin_sha256, pin fields, purpose ordering, source-root/deployment formulas and no caller override. Exact generated-module exclusion and build_input_manifest_sha256 schema are residual gaps.",
    "R3-TB-007": "v0.2 §4.1 fixes writer request/result/actions/confirmations and idempotent read-only verify. The writer purpose token disagrees with manifest backup_purpose and is retained below.",
    "R3-TB-008": "v0.2 §4.2 fixes upgrade request/result closed fields, selectors, confirmations and protected outcome mapping; missing confirmation is INVALID_REQUEST/40/NOT_RUN.",
    "R3-TB-009": "v0.2 §5.4 fixes unified authored-consumption rollback rule; only CONSUMPTION_AUTHORED or COMMITMENT_WRITE_PENDING with verifier/temp absent may roll back. Machine field shorthand remains below.",
    "R3-TB-010": "v0.2 §5.1-5.3 removes proof signatures, splits authorization record SHA from decision-token SHA, fixes proof pins and consumption path/idempotency. Owner-decision token bytes/formula and some field shorthand remain below.",
    "R3-TB-011": "v0.2 §6 preserves the 6dea 32-field, 13-phase, 11 rollback-step, six-role and armed/dispatched baseline. QA's read-only 6dea schema comparison passed; executable candidate diff/regression remains a later obligation.",
    "R3-TB-012": "v0.2 §1.3/§4/§5 closes protected state/reason/exit/verified_scope/result allowlists, exact replay/conflict/no-repair and redaction rules.",
    "R3-TB-013": "v0.2 §7 exposes C-01..05 choices; Owner later selected all A as v0.3 policy input. v0.2 itself still says OPEN_OWNER_DECISION and lacks exact P1/profile, copy/retention/rotation/destruction, admin-key and recovery schemas.",
    "R3-TB-014": "v0.2 §6.3 records E-01 unified rollback, E-02 auth hash rename, E-03 protected results outside public envelope, E-04 no semantic change to 6dea; machine diff/regression remains a controlled candidate obligation.",
    "R3-TB-015": "v0.2 §8 and this QA report preserve Owner Item256 accepted limitation, synthetic-only scope, zero A74/runtime PASS and NOT_RUN/BLOCKED gates.",
    "R3-TB-016": "v0.2 §8 requests QA review of exact v0.2 formulas. QA independently reran ten vectors/162 assertions, verified input hashes and retained precise gaps/HOLD; this is feedback, not revision approval.",
}


OVERRIDES: dict[str, tuple[str, str]] = {
    "Q-R3-TB-003-03": ("RESIDUAL_GAP_CROSS_SCHEMA_PURPOSE_ENUM", "V02-GAP-01"),
    "Q-R3-TB-003-04": ("RESIDUAL_GAP_ROLE_REGEX", "V02-GAP-02"),
    "Q-R3-TB-004-01": ("OWNER_A_SELECTED_POST_DRAFT_NOT_INCORPORATED", "V02-GAP-04"),
    "Q-R3-TB-004-02": ("RESIDUAL_GAP_ROLE_REGEX", "V02-GAP-02"),
    "Q-R3-TB-004-03": ("RESIDUAL_GAP_DURABILITY_FALSE_SEMANTICS", "V02-GAP-05"),
    "Q-R3-TB-005-02": ("OWNER_A_SELECTED_POST_DRAFT_NOT_INCORPORATED", "V02-GAP-10"),
    "Q-R3-TB-006-01": ("RESIDUAL_GAP_BUILD_IDENTITY_BOUNDARY", "V02-GAP-03"),
    "Q-R3-TB-006-02": ("RESIDUAL_GAP_BUILD_IDENTITY_AND_MEDIUM_TOKEN", "V02-GAP-03"),
    "Q-R3-TB-006-03": ("RESIDUAL_GAP_PURPOSE_ENUM_AND_P1_POLICY", "V02-GAP-01"),
    "Q-R3-TB-007-01": ("RESIDUAL_GAP_CROSS_SCHEMA_PURPOSE_ENUM", "V02-GAP-01"),
    "Q-R3-TB-009-02": ("RESIDUAL_GAP_CLOSED_FIELD_TABLE_SHORTHAND", "V02-GAP-06"),
    "Q-R3-TB-010-02": ("RESIDUAL_GAP_DECISION_TOKEN_AND_FIELD_TABLE", "V02-GAP-07"),
    "Q-R3-TB-010-03": ("RESIDUAL_GAP_CLOSED_FIELD_TABLE_SHORTHAND", "V02-GAP-06"),
    "Q-R3-TB-013-01": ("OWNER_A_SELECTED_POST_DRAFT_NOT_INCORPORATED", "V02-GAP-10"),
    "Q-R3-TB-013-02": ("OWNER_A_SELECTED_POST_DRAFT_NOT_INCORPORATED", "V02-GAP-04"),
    "Q-R3-TB-013-03": ("OWNER_A_SELECTED_POST_DRAFT_NOT_INCORPORATED", "V02-GAP-10"),
    "Q-R3-TB-013-04": ("OWNER_A_SELECTED_POST_DRAFT_NOT_INCORPORATED", "V02-GAP-10"),
}


REMAINING_GAPS = [
    {
        "id": "V02-HOLD-01", "severity": "QA_HOLD", "clauses": ["GOVERNANCE/INPUT"],
        "finding": "The main draft (51,128 bytes) and Owner brief (3,763 bytes) match SHA/bytes. The resolution matrix SHA matches, but it is 10,317 bytes rather than the requested/published 10,315 bytes.",
        "v03_action": "Architecture/PM corrects the byte declaration or publishes a new exact-byte input; QA does not ratify/approve/freeze v0.2 while this HOLD remains.",
    },
    {
        "id": "V02-GAP-01", "severity": "HIGH", "clauses": ["R3-TB-003", "R3-TB-006", "R3-TB-007", "R3-TB-010"],
        "finding": "manifest/receipt backup_purpose uses PRE_R1_KEY_UPGRADE while pin allowed_purposes, writer request, proof and journal use PRE_R1_KEY_WITHOUT_VERIFIER. All are named purpose-like tokens but no single canonical enum plus mapping is specified.",
        "v03_action": "Define one canonical backup-purpose enum and an explicit, closed mapping to subject_kind/operation tokens across every schema and vector.",
    },
    {
        "id": "V02-GAP-02", "severity": "MEDIUM", "clauses": ["R3-TB-003", "R3-TB-004", "R3-TB-007"],
        "finding": "r3backup:[0-9a-f-]{36}:role admits misplaced hyphens and is weaker than the prose requirement for lowercase UUIDv4.",
        "v03_action": "Freeze the strict lowercase UUIDv4 role-token pattern; reject any token accepted only by the loose character class.",
    },
    {
        "id": "V02-GAP-03", "severity": "HIGH", "clauses": ["R3-TB-006"],
        "finding": "generated pin module exclusion names no exact package-relative path/name, RECORD exclusion does not define distribution-name normalization, and build_input_manifest_sha256 has no closed schema, ordering, path-normalization or formula.",
        "v03_action": "Publish a machine build-inventory schema and exact excluded paths; lock ordering/encoding/hash and generated build-input manifest so final build parity is deterministic.",
    },
    {
        "id": "V02-GAP-04", "severity": "HIGH", "clauses": ["R3-TB-004", "R3-TB-006", "R3-TB-013"],
        "finding": "v0.2 still calls C-02 OPEN_OWNER_DECISION. Owner Item263 e2690 later selected C-02 A (Owner non-exportable Windows/CNG P1 wrapping), but v0.3 has not yet frozen the approved CNG wrapping profile/version/algorithm, authenticated envelope format, key attributes/non-exportability evidence or profile enum. TEST_ONLY wrapping is parity only.",
        "v03_action": "Formally incorporate Item263 e2690 C-02 A, close the P1 enum/profile/custody fields and publish synthetic plus future real-owner-resource vectors; do not enable P1 production or claim PASS from TEST_ONLY.",
    },
    {
        "id": "V02-GAP-05", "severity": "MEDIUM", "clauses": ["R3-TB-004", "R3-TB-007"],
        "finding": "creation receipt durability_observation types payload_file_fsync_observed and directory_metadata_flush_observed as boolean, but does not define whether false is valid for a successful receipt or which result/reason follows. The rule model can reseal and accept false while still satisfying the written type.",
        "v03_action": "Define accepted P0/P1 durability observation semantics and result/reason mapping for each false/true combination; keep physical flush/power-loss evidence outside the JSON schema claim.",
    },
    {
        "id": "V02-GAP-06", "severity": "HIGH", "clauses": ["R3-TB-005", "R3-TB-009", "R3-TB-010"],
        "finding": "Several purported closed tables use slash shorthand instead of exact field/type tables: owner_source_anchor_id/binding, owner_trust_registry_id/byte_length/sha, planned/authored consumption fields and proof/journal headers. audit_ledger_role, authority_epoch_state/pin and backup_policy_id/version also lack an explicit enum/const or canonical identifier grammar.",
        "v03_action": "Replace shorthand with machine field tables and closed enums/patterns for each type, including nullable/presence conditions and previous-revision pin shape.",
    },
    {
        "id": "V02-GAP-07", "severity": "HIGH", "clauses": ["R3-TB-004", "R3-TB-010", "R3-TB-014"],
        "finding": "authorization_decision_token_sha256 is described as the SHA-256 of an Owner decision record/business nonce, but the decision-record schema, domain separation/canonicalization, uniqueness source and exact formula are not frozen. authorization_evidence_ref_token also has no closed pattern.",
        "v03_action": "Define the upstream Owner local decision record/schema and exact token formula/domain/nonce rules; add cross-document uniqueness and replay negatives without accepting caller-supplied authority.",
    },
    {
        "id": "V02-GAP-08", "severity": "MEDIUM", "clauses": ["R3-TB-006", "R3-TB-013"],
        "finding": "volume_or_medium_token is an unspecified secret-free stable token in source-root binding, with no encoding, length, allowed characters or profile mapping. v0.2 does not freeze how C-01 A's fixed local protected root maps to this token.",
        "v03_action": "Formally incorporate Owner C-01 A and freeze the token grammar for the dedicated protected local root; keep real OS handle/ACL/reparse evidence as a future runtime requirement.",
    },
    {
        "id": "V02-GAP-09", "severity": "CANDIDATE_OBLIGATION", "clauses": ["R3-TB-011", "R3-TB-014", "R3-TB-016"],
        "finding": "QA independently confirmed the v0.2 prose against frozen 6dea: 32 evidence fields with only the stated auth hash rename, 13 phases, 11 rollback steps, six rollback roles and 24 raw roles match the Git object. The executable R3 schema, machine diff/crosswalk, legacy regression and validator do not yet exist and v0.2 names them a later candidate obligation.",
        "v03_action": "After governance freeze, contract worker publishes a new controlled machine schema/diff/validator/regression; QA will rerun it independently. This obligation is not a v0.2 prose mismatch.",
    },
    {
        "id": "V02-GAP-10", "severity": "POLICY_INPUT", "clauses": ["R3-TB-005", "R3-TB-013"],
        "finding": "Owner Item263 e2690 selected all A as v0.3 policy input, but none is normative in v0.2. Missing v0.3 schemas: C-01 read-only role/fixed root policy binding; C-03 >=2 independent durable copies, retention/rotation/new fact and offline audited destruction; C-04 independent Owner admin key/identity public membership and non-exportability/custody separation; C-05 offline recovery ceremony/approval/audit creating a new fact and reauthorization, never auto-rebuild or release consumption.",
        "v03_action": "Architecture formally incorporates all five Owner A choices in v0.3 text/enums/schemas. QA supplies TEST_ONLY policy fixtures now; real Owner keys, protected directory, copies, destruction and recovery stay NOT_RUN until real resources and implementation exist.",
    },
]


POLICY_FEEDBACK = {
    "selection_tag": O.OWNER_POLICY_SELECTION,
    "scope": "Owner policy input for Architecture v0.3 and QA TEST_ONLY vector assumptions; not incorporated in v0.2, not frozen, not runtime authorization.",
    "v02_wording_retained": "v0.2 §7 still labels C-01..C-05 OPEN_OWNER_DECISION and labels A/B as recommendations/alternatives.",
    "choices": [
        {
            "id": "C-01", "owner_selected": "A", "synthetic_assumption": O.OWNER_POLICY["C-01"],
            "v03_delta": "Fixed protected local Owner backup root, runtime read-only role, exact medium token/root-policy enums, immutability/copy semantics, junction/link/ADS/handle negatives and future real Windows ACL evidence.",
            "risk": "Treating a stable token as proof of ACL or using any caller-selected directory would collapse the trust boundary.",
        },
        {
            "id": "C-02", "owner_selected": "A", "synthetic_assumption": O.OWNER_POLICY["C-02"],
            "v03_delta": "Unique approved P1 profile/version/algorithm, Owner non-exportable CNG key type/backing/certificate/non-exportability attributes, authenticated wrapped-envelope format and negative tamper/profile downgrade vectors.",
            "risk": "An OPEN profile or generic wrapper label could drift between builds or silently downgrade C-02 to ACL-only P0.",
        },
        {
            "id": "C-03", "owner_selected": "A", "synthetic_assumption": O.OWNER_POLICY["C-03"],
            "v03_delta": "Closed copy count/copy-role/independence, retention and retirement, rotation creating a new backup_fact_id, no overwrite, owner-only audited offline destruction records and proof-of-copy status.",
            "risk": "durable_copy_generation>=1 alone cannot prove at least two independent durable copies or prevent destructive rotation.",
        },
        {
            "id": "C-04", "owner_selected": "A", "synthetic_assumption": O.OWNER_POLICY["C-04"],
            "v03_delta": "Dedicated non-exportable Owner backup-source CNG ECDSA P-256 key plus an independent admin key/identity, public registry membership schema for both, custody/non-exportability attestation and separation negatives; runtime holds public material only.",
            "risk": "The single owner SID/source key structure in v0.2 cannot encode or test the selected independent admin identity; same-key or same-principal self-proof remains indistinguishable.",
        },
        {
            "id": "C-05", "owner_selected": "A", "synthetic_assumption": O.OWNER_POLICY["C-05"],
            "v03_delta": "Offline fail-closed Owner recovery ceremony with approval roles/audit, a new backup_fact_id and explicit reauthorization; deny automatic old-proof reconstruction, old source takeover and consumption release.",
            "risk": "Without closed recovery records, implementations could improvise online re-signing or source rotation that resumes an old consumed/partial journal.",
        },
    ],
}


def _flatten_old_feedback(old: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for clause in old["clause_feedback"]:
        for row in clause["ambiguities"]:
            result[row["ambiguity_id"]] = {
                "clause_id": clause["clause_id"], "issue": row["issue"], "recommendation": row["recommendation"],
                "severity": row["severity"],
            }
    return result


def build_feedback() -> dict[str, Any]:
    matrix_raw = Path(O.RESOLUTION_PATH).read_bytes()
    matrix = json.loads(matrix_raw)
    old = _flatten_old_feedback(json.loads(OLD_FEEDBACK.read_text(encoding="utf-8")))
    rows: list[dict[str, Any]] = []
    for source in matrix["resolutions"]:
        ambiguity_id = source["id"]
        parts = ambiguity_id.split("-")
        clause_id = parts[1] + "-" + parts[2] + "-" + parts[3]
        old_row = old[ambiguity_id]
        gap_id: str | None = None
        if ambiguity_id in OVERRIDES:
            disposition, gap_id = OVERRIDES[ambiguity_id]
            remaining = next(row["finding"] for row in REMAINING_GAPS if row["id"] == gap_id)
        else:
            disposition = "CONFIRMED_IN_V0_2_RULE_TEXT"
            remaining = None
        if "real" in CLAUSE_EVIDENCE[clause_id].lower() and disposition == "CONFIRMED_IN_V0_2_RULE_TEXT":
            disposition = "CONFIRMED_IN_V0_2_RULE_TEXT_REAL_EXECUTION_NOT_RUN"
        rows.append({
            "ambiguity_id": ambiguity_id, "clause_id": clause_id,
            "r3_tb_clauses": [clause_id] if clause_id.startswith("R3-") else clause_id,
            "original_issue": old_row["issue"], "original_recommendation": old_row["recommendation"],
            "original_severity": old_row["severity"],
            "v02_matrix_status": source["status"], "v02_matrix_resolution": source["resolution"],
            "qa_disposition": disposition,
            "qa_evidence": CLAUSE_EVIDENCE[clause_id],
            "residual_gap_id": gap_id, "remaining_gap": remaining,
            "schema_rule_feedback": "QA_TEST_ONLY_PARITY_COMPLETED" if gap_id is None else "QA_TEST_ONLY_PARITY_COMPLETED_WITH_RECORDED_GAP",
            "real_runtime_custody_durability_status": "NOT_RUN_UNVERIFIED",
        })
    assert len(rows) == 45 and len({r["ambiguity_id"] for r in rows}) == 45
    assert set(old) == {r["ambiguity_id"] for r in rows}
    claimed = {key: sum(r["v02_matrix_status"] == key for r in rows) for key in sorted({r["v02_matrix_status"] for r in rows})}
    evidence_raw = EVIDENCE.read_bytes(); evidence = json.loads(evidence_raw)
    status = json.loads(ITEM256.read_text(encoding="utf-8"))
    clause_feedback = []
    for clause in sorted(CLAUSE_EVIDENCE):
        associated = [r for r in rows if r["clause_id"] == clause]
        clause_feedback.append({
            "clause_id": clause, "title_clause_status": "DRAFT_V0_2_NOT_FROZEN_NOT_NORM",
            "qa_evidence": CLAUSE_EVIDENCE[clause], "ambiguity_ids": [r["ambiguity_id"] for r in associated],
            "remaining_gap_ids": sorted({r["residual_gap_id"] for r in associated if r["residual_gap_id"]}),
            "schema_rule_parity": "PASS_FOR_QA_TEST_ONLY_VECTORS_NOT_RUNTIME",
            "real_runtime_status": "NOT_RUN_UNVERIFIED",
            "resolution_rows": associated,
        })
    return {
        "kind": "QA_M7_V21_ITEM262_R3_AKY011_V02_FEEDBACK",
        "schema_version": "1.0", "recorded_date": "2026-12-30",
        "qa_item": 262, "references": {"design_item": 258, "ratified_actor_addendum_item": 253, "resource_limitation_item": 256, "v01_feedback_item": 255},
        "status": "QA_HOLD_FEEDBACK_DELIVERED_DRAFT_NOT_RATIFIED_NOT_NORM",
        "authority": {
            "draft_id": O.DRAFT_V02_ID, "draft_status": O.DRAFT_V02_STATUS,
            "draft_path": O.DRAFT_V02_PATH, "draft_bytes": Path(O.DRAFT_V02_PATH).stat().st_size, "draft_sha256": O.sha256_hex(Path(O.DRAFT_V02_PATH).read_bytes()),
            "draft_frozen": False, "draft_is_normative": False, "runtime_implementation_authorized": False,
            "resolution_path": O.RESOLUTION_PATH, "resolution_actual_bytes": len(matrix_raw),
            "resolution_requested_bytes": O.RESOLUTION_REQUESTED_BYTES, "resolution_sha256": O.sha256_hex(matrix_raw),
            "resolution_metadata_hold": len(matrix_raw) != O.RESOLUTION_REQUESTED_BYTES,
            "owner_brief_path": O.OWNER_BRIEF_PATH, "owner_brief_bytes": Path(O.OWNER_BRIEF_PATH).stat().st_size,
            "owner_brief_sha256": O.sha256_hex(Path(O.OWNER_BRIEF_PATH).read_bytes()),
            "item263_e2690_policy_input": O.OWNER_POLICY,
            "resolution_ratification": "NOT_RATIFIED_QA_HOLD_DUE_BYTE_MISMATCH_AND_OPEN_GAPS",
        },
        "authoritative_freeze": O.AUTHORITY_FREEZE,
        "matrix_claimed_counts": claimed,
        "qa_disposition_counts": {key: sum(row["qa_disposition"] == key for row in rows) for key in sorted({row["qa_disposition"] for row in rows})},
        "remaining_gap_ids": [row["id"] for row in REMAINING_GAPS],
        "remaining_gaps": REMAINING_GAPS,
        "owner_custody_C01_C05": POLICY_FEEDBACK,
        "clause_feedback": clause_feedback,
        "resolution_feedback_45": rows,
        "vectors": {
            "evidence_path": "docs/qa/m7-v21/evidence/item262-r3-akey011-v02-vectors.json",
            "evidence_bytes": len(evidence_raw), "evidence_sha256": O.sha256_hex(evidence_raw),
            "scope": evidence["fixture_scope"], "counts": evidence["counts"],
            "what_passed": "TEST_ONLY stdlib rules, closed-field/regex/digest/signature-core/state-transition/crosswalk parity",
            "what_is_not_run": "real Windows ACL/CNG/P-256, Owner keys/backup source/copy/durability/custody/destruction/recovery, runtime contract, adapter, A74, B14/seams, C5 and 6dea runtime regression",
        },
        "item256_status_unchanged": {
            "label": "OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION",
            "counts": status["current_counts"], "formal_independent_qa_signoff": "PENDING_NOT_SIGNED",
            "no_a74_runtime_product_release_h0_api37_device_pass": True,
            "no_cfc_inheritance": True, "owner_request_or_wait_repeated": False,
        },
        "v03_architecture_convergence_order": [
            "Resolve input metadata QA_HOLD and state exact release hash/bytes.",
            "Unify purpose enum; tighten UUID role regex; publish exact closed field/type tables and decision-token formula.",
            "Close P1 CNG profile, build inventory/exclusion/build_input_manifest formula, durability boolean semantics and medium token grammar.",
            "Formally incorporate Owner Item263 e2690 C-01..C-05 A selections without treating TEST_ONLY policy as implemented/norm.",
            "Publish new controlled v0.3/candidate machine schemas/diff/validator/vectors; QA rereviews and governance freezes before runtime implementation.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate QA Item262 v0.2 feedback JSON")
    parser.add_argument("--output", default="qa/m7_v21/item262_v02_feedback.json")
    args = parser.parse_args()
    report = build_feedback()
    target = ROOT / args.output
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"rows": len(report["resolution_feedback_45"]), "gaps": len(report["remaining_gaps"]), "status": report["status"], "output": str(target)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
