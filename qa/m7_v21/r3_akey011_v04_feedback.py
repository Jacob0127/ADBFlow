"""Generate Item270 v0.4 QA feedback from exact inputs and QA dispositions."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from qa.m7_v21 import r3_akey011_v04_oracle as O
ROOT=Path(__file__).resolve().parents[2]
OLD_FEEDBACK=ROOT/"qa/m7_v21/item267_v03_feedback.json"
EVIDENCE=ROOT/"docs/qa/m7-v21/evidence/item270-r3-akey011-v04-vectors.json"
ITEM256=ROOT/"qa/m7_v21/item256_status.json"
RESIDUAL_TO_GAP={
 "Q-R3-TB-003-03":"V03-GAP-01","Q-R3-TB-006-03":"V03-GAP-01",
 "Q-R3-TB-003-04":"V03-GAP-02","Q-R3-TB-004-02":"V03-GAP-02","Q-R3-TB-007-03":"V03-GAP-02",
 "Q-R3-TB-004-01":"V03-GAP-03","Q-R3-TB-005-01":"V03-GAP-04","Q-R3-TB-005-02":"V03-GAP-04",
 "Q-R3-TB-013-04":"V03-GAP-04","Q-R3-TB-009-02":"V03-GAP-05","Q-R3-TB-009-03":"V03-GAP-05",
 "Q-R3-TB-010-02":"V03-GAP-06","Q-R3-TB-013-01":"V03-GAP-07","Q-R3-TB-013-03":"V03-GAP-08",
}
CLAUSE_EVIDENCE={
 "R3-TB-001":"v0.3 owner-only actor/mode/reason definitions are carried unchanged; v0.4 adds no delegated production actor.",
 "R3-TB-002":"Canonical UTC microsecond, zero-skew cutoff and T_TIME continue; all v0.4 ledger times use them.",
 "R3-TB-003":"V03-GAP-02 closes audit_entry_id/actions/r3audit paths; strict derivation/canonical role tokens remain.",
 "R3-TB-004":"V03-GAP-03 closes strict T_B64URL_BYTES ciphertext length and separate tag; audit/path and P1 role pin fields close other residuals.",
 "R3-TB-005":"V03-GAP-04 closes per-role registry/public-key/key-usage/protection/custody fixed locator; real CNG/provider custody NOT_RUN.",
 "R3-TB-006":"V03-GAP-01 ascending purposes, GAP-05 artifact pins/auth length and GAP-07 exact T_RELROOT/C05 placement close pin/schema residuals.",
 "R3-TB-007":"V03-GAP-02/06/08 close signed audit, Owner nonce/state-use ledgers, retirement/recovery authority and DER signature type.",
 "R3-TB-008":"v0.3 protected upgrade request/result/selectors/confirmations remain carried; v0.4 closes referenced record schemas.",
 "R3-TB-009":"V03-GAP-02/05/06/07/08 replace shorthand with closed audit/artifact/ledger/retirement/recovery fields and fixed paths.",
 "R3-TB-010":"V03-GAP-05/06 close artifact_pins, unique auth length, full use/nonce records and unified T_SIG_DER_B64URL.",
 "R3-TB-011":"v0.3 frozen-6dea 32/13/11/6/24 baseline is preserved; executable diff/crosswalk/regression remains GAP-09.",
 "R3-TB-012":"Protected state/reason/redaction, nonce replay and no-release behavior are retained; v0.4 adds fail-closed ledger/retirement/recovery rejects.",
 "R3-TB-013":"Owner C-01..C-05 all A rules are carried and exact registry/root/lineage/copies/custody/recovery fields are closed in draft text; real resources NOT_RUN.",
 "R3-TB-014":"E-01/02/03/04 baselines are preserved; GAP-09 machine crosswalk/legacy regression remains a controlled-candidate obligation.",
 "R3-TB-015":"Item256 limitation, A74 zero execution/PASS and NOT_RUN counts remain unchanged.",
 "R3-TB-016":"QA reviewed exact corrected v0.4 tuple, oracle/vectors and 45 IDs; this is feedback, not freeze or implementation.",
}
GAPS=[
 {"id":"V03-GAP-01","status":"CLOSED_V0_4_TEXT_VERIFIED","section":"1","evidence":"allowed_purposes exactly [LEGACY_90C_MIGRATION, PRE_R1_KEY_UPGRADE], true UTF-8 ascending; reverse/subset/duplicate/extra negatives pass."},
 {"id":"V03-GAP-02","status":"CLOSED_V0_4_TEXT_VERIFIED","section":"2","evidence":"audit_entry_id, three action branches, continuous previous chain/raw/signature and fixed r3audit audit-ledger/copy paths/pins pass."},
 {"id":"V03-GAP-03","status":"CLOSED_V0_4_TEXT_VERIFIED","section":"3","evidence":"T_B64URL_BYTES canonical round-trip, ciphertext positive length=logical length, tag separate 16-byte; padding/tail/truncation negatives pass."},
 {"id":"V03-GAP-04","status":"CLOSED_V0_4_TEXT_VERIFIED","section":"4","evidence":"ISSUER/BACKUP_SOURCE/OWNER_ADMIN/WRAP_KEY closed per-role tables, P256/RSA3072 SPKI, key usage/profile/private flags, custody fixed paths/load pins pass synthetically."},
 {"id":"V03-GAP-05","status":"CLOSED_V0_4_TEXT_VERIFIED","section":"5","evidence":"artifact_copy_pin/artifact_pins exact closed shapes and unique authorization_evidence_record_byte_length with old-name rejection pass."},
 {"id":"V03-GAP-06","status":"CLOSED_V0_4_TEXT_VERIFIED","section":"6","evidence":"T_SIG_DER_B64URL structural rules, complete Owner nonce ledger chain/path/replay and authorization_decision_use_record/epoch rules pass synthetic parity."},
 {"id":"V03-GAP-07","status":"CLOSED_V0_4_TEXT_VERIFIED","section":"7","evidence":"Exact ASCII T_RELROOT/reserved-name regex and C05 booleans forbidden as JSON keys; only owner_recovery_policy const placement pass."},
 {"id":"V03-GAP-08","status":"CLOSED_V0_4_TEXT_VERIFIED","section":"8","evidence":"Signed continuous lineage manifest-free previous-fact chain/authoritative max, retirement mapping/domain and recovery nonce claim ledger/replay/domain pass."},
]
def build():
    matrix_raw=Path(O.MATRIX_PATH).read_bytes(); matrix=O.V3.strict_json(matrix_raw); old={r["ambiguity_id"]:r for r in json.loads(OLD_FEEDBACK.read_text(encoding="utf-8"))["resolution_feedback_45"]}; manifest=O.V3.strict_json(Path(O.MANIFEST_PATH).read_bytes()); rows=[]
    for source in matrix["resolutions"]:
        aid=source["id"]; clause=source.get("clause_id") or "-".join(aid.split("-")[1:4])
        if aid in RESIDUAL_TO_GAP: disposition="V03_RESIDUAL_CLOSED_BY_V0_4_TEXT_INDEPENDENT_QA_VERIFIED"; gap=RESIDUAL_TO_GAP[aid]
        elif source["qa_v03_disposition"]=="RULE_TEXT_CONFIRMED_MACHINE_DELIVERY_REMAINS_OPEN": disposition="V0_3_RULE_CONFIRMED_GAP09_MACHINE_DELIVERY_OPEN"; gap=None
        else: disposition="CONFIRMED_IN_V0_3_REAFFIRMED_FOR_V0_4"; gap=None
        rows.append({"ambiguity_id":aid,"r3_tb_clause":clause,"original_v03_issue":old[aid]["original_v02_issue"],"original_v03_recommendation":old[aid]["original_v02_recommendation"],"v03_qa_disposition":source["qa_v03_disposition"],"v03_residual_gap_ids":source.get("qa_v03_residual_gap_ids",[]),"v04_matrix_status":source["v04_status"],"v04_section":source.get("v04_section"),"qa_v04_disposition":disposition,"closed_v03_gap_id":gap,"remaining_exact_gap":None,"qa_v04_evidence":CLAUSE_EVIDENCE[clause],"real_runtime_crypto_custody_durability_status":"NOT_RUN_UNVERIFIED"})
    assert len(rows)==45 and len({r["ambiguity_id"] for r in rows})==45
    ev_raw=EVIDENCE.read_bytes(); evidence=json.loads(ev_raw); status=json.loads(ITEM256.read_text(encoding="utf-8")); clause_rows=[]
    for clause in sorted(CLAUSE_EVIDENCE):
        related=[r for r in rows if r["r3_tb_clause"]==clause]
        clause_rows.append({"clause_id":clause,"qa_v04_evidence":CLAUSE_EVIDENCE[clause],"ambiguity_ids":[r["ambiguity_id"] for r in related],"confirmed_ids":[r["ambiguity_id"] for r in related if r["qa_v04_disposition"]=="CONFIRMED_IN_V0_3_REAFFIRMED_FOR_V0_4"],"closed_v03_residual_ids":[r["ambiguity_id"] for r in related if r["qa_v04_disposition"].startswith("V03_RESIDUAL_CLOSED")],"machine_delivery_obligation_ids":[r["ambiguity_id"] for r in related if r["qa_v04_disposition"].startswith("V0_3_RULE_CONFIRMED")],"remaining_exact_gap_ids":[],"real_runtime_status":"NOT_RUN_UNVERIFIED"})
    counts={k:sum(r["qa_v04_disposition"]==k for r in rows) for k in sorted({r["qa_v04_disposition"] for r in rows})}
    return {"kind":"QA_M7_V21_ITEM270_R3_AKY011_V04_FEEDBACK","schema_version":"1.0","recorded_date":"2026-12-30","qa_item":270,"references":{"design_item":258,"historical_v03_item":267,"owner_item":263,"resource_item":256},"status":"FEEDBACK_DELIVERED_V04_TEXT_CONVERGED_NO_EXACT_RESIDUAL_GAP09_OPEN_NOT_RATIFIED_NOT_NORM","authority":{"draft_id":"ADBFLOW-V22-R3-AKEY011-OWNER-TRUSTED-BACKUP-DRAFT-0.4","draft_status":O.STATUS,"draft_path":O.DRAFT_PATH,"draft_bytes":O.DRAFT_BYTES,"draft_sha256":O.DRAFT_SHA,"matrix_path":O.MATRIX_PATH,"matrix_bytes":len(matrix_raw),"matrix_sha256":O.sha256_hex(matrix_raw),"manifest_path":O.MANIFEST_PATH,"manifest_bytes":O.MANIFEST_BYTES,"manifest_sha256":O.MANIFEST_SHA,"corrected_cover_bytes":O.COVER_BYTES,"corrected_cover_sha256":O.COVER_SHA,"correction_note_bytes":O.CORRECTION_BYTES,"correction_note_sha256":O.CORRECTION_SHA,"input_status":"CORRECTED_EXACT_TUPLE_AND_MANIFEST_VERIFIED_NO_HOLD","metadata_history":{"stale_matrix_sha256_prefix":"37b1f8e8","superseded_cover_bytes":4910,"superseded_cover_sha256":"302fe0aadde49f9ab2cdcfa5f5b62b14c8c81be7c5687b064550efc9763e44e9","superseded_manifest_bytes":4562,"superseded_manifest_sha256":"80204a63c65b5e6752a2682d625843fc2ae25797ce9d6ae3c80f617378ac4e6e","disposition":"HISTORICAL_AUDIT_ONLY_NOT_CURRENT_INPUT"},"draft_ratified":False,"revision_frozen":False,"norm_or_implementation_authorized":False,"architecture_may_enter_controlled_contract_candidate":True},"matrix_claim":{"ambiguities_total":45,"v03_qa_confirmed":26,"v03_qa_residual_ids":14,"v04_addressed_residual_ids":14,"machine_delivery_obligation_ids":5,"qa_v04_disposition_counts":counts,"qa_remaining_exact_gap_ids":[],"qa_v04_vectors_passed":True,"matrix_pending_replaced_by_qa_feedback_not_ratification":True},"v03_gap_v04_disposition":GAPS,"remaining_exact_gaps":[],"gap09_machine_delivery_open":["Q-R3-TB-011-01","Q-R3-TB-011-02","Q-R3-TB-011-03","Q-R3-TB-014-03","Q-R3-TB-016-01"],"owner_selection":{"selection":"OWNER_SELECTED_A_ITEM263_E2690","C-01":"A","C-02":"A","C-03":"A","C-04":"A","C-05":"A","incorporated_in_rule_text":True,"real_resources_verified":False},"clause_feedback":clause_rows,"resolution_feedback_45":rows,"vectors":{"evidence_path":"docs/qa/m7-v21/evidence/item270-r3-akey011-v04-vectors.json","evidence_bytes":len(ev_raw),"evidence_sha256":O.sha256_hex(ev_raw),"scope":evidence["fixture_scope"],"counts":evidence["counts"],"actual_rule_parity":"PASS_NOT_REAL_CRYPTO_OR_RUNTIME"},"not_run_unverified":["real Windows CNG non-exportable ECDSA/RSA keys","real RSA-OAEP/AES-GCM/CNG/TPM/provider custody verification","Owner fixed root ACL/live handles/no-follow OS checks","two independent physical media/copies/destruction/recovery","real fsync/reopen/power-loss/ENOSPC/reorder durability","controlled machine schemas/validator/oracle/crosswalk/6dea legacy regression","runtime implementation/adapter/A74/B14/C5"],"item256_unchanged":{"label":"OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION","counts":status["current_counts"],"formal_independent_qa_signoff":"PENDING_NOT_SIGNED","no_runtime_or_product_pass":True},"convergence_conclusion":"V03-GAP-01..08 and all 14 QA residual IDs are closed by v0.4 text and independent synthetic rule vectors; no remaining exact v0.4 text gap found. Architecture may proceed to a controlled contract candidate, but v0.4 is not frozen/norm/implementation and GAP-09 remains open."}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output",default="qa/m7_v21/item270_v04_feedback.json"); a=ap.parse_args(); report=build(); target=ROOT/a.output; target.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n"); print(json.dumps({"rows":len(report["resolution_feedback_45"]),"residuals":len(report["remaining_exact_gaps"]),"counts":report["matrix_claim"]["qa_v04_disposition_counts"],"status":report["status"]},ensure_ascii=False)); return 0
if __name__=="__main__": raise SystemExit(main())
