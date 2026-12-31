"""Render the human-readable matrix from matrix.json without changing semantics."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MATRIX = ROOT / "qa/m7_v21/matrix.json"
OUTPUT = ROOT / "docs/qa/m7-v21/runtime-qa-matrix.md"
BT = chr(96)


def code(value: object) -> str:
    return BT + str(value).replace(BT, "") + BT


def main() -> int:
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
    cases = matrix["cases"]
    priority = Counter(case["priority"] for case in cases)
    status = Counter(case["current_status"] for case in cases)
    lines = [
        "# AdbFlow M7 v2.1 runtime QA matrix",
        "",
        "本文件由 [matrix.json](../../../qa/m7_v21/matrix.json) 生成；机器文件是逐项步骤、fixture、证据字段和合同映射的规范投影。当前只有 QA preparation，未执行候选 runtime。",
        "",
        "| 项目 | 值 |",
        "|---|---|",
        f"| authority | {code(matrix['authority']['commit'])} / tree {code(matrix['authority']['tree'])} |",
        f"| count | {matrix['test_count']}；P0 {priority['P0']}，P1 {priority['P1']} |",
        f"| current status | {dict(sorted(status.items()))} |",
        f"| overall owner-final status | {matrix.get('overall_status', matrix['status'])} |",
        f"| owner-final counts | {matrix.get('final_owner_counts', {})} |",
        *(
            [
                f"| Item255/256 | Item255={code(matrix['item255_256_owner_decisions']['item255']['decision'])}; Item256={code(matrix['item255_256_owner_decisions']['item256']['decision'])}; draft={code(matrix['item255_256_owner_decisions']['draft_v0_1']['status'])}; QA parity vectors={matrix['item255_256_owner_decisions']['qa_independent_feedback']['parity_vectors_PASS']}/{matrix['item255_256_owner_decisions']['qa_independent_feedback']['parity_vectors_total']} ({code(matrix['item255_256_owner_decisions']['qa_independent_feedback']['scope'])}) |",
            ]
            if isinstance(matrix.get("item255_256_owner_decisions"), dict)
            else []
        ),
        *(
            [
                f"| Item258/262 | R3 v0.2={code(matrix['item258_262_r3_v02_review']['status'])}; owner input={code(matrix['item258_262_r3_v02_review']['owner_selection'])}; vectors={matrix['item258_262_r3_v02_review']['vectors']['PASS']}/{matrix['item258_262_r3_v02_review']['vectors']['total']} ({code(matrix['item258_262_r3_v02_review']['vectors']['scope'])}); real runtime/A74=NOT_RUN_UNVERIFIED |",
            ]
            if isinstance(matrix.get("item258_262_r3_v02_review"), dict)
            else []
        ),
        *(
            [
                f"| Item265 | QA-only output_path={code(matrix['item265_qa_output_path_fix']['status'])}; path selftest={matrix['item265_qa_output_path_fix']['path_selftest']['PASS']}/{matrix['item265_qa_output_path_fix']['path_selftest']['PASS'] + matrix['item265_qa_output_path_fix']['path_selftest']['FAIL']}; gate/preflight regression={matrix['item265_qa_output_path_fix']['gate_preflight_regression']['PASS']}/{matrix['item265_qa_output_path_fix']['gate_preflight_regression']['PASS'] + matrix['item265_qa_output_path_fix']['gate_preflight_regression']['FAIL']}; runtime/A74 unchanged |",
            ]
            if isinstance(matrix.get("item265_qa_output_path_fix"), dict)
            else []
        ),
        *(
            [
                f"| Item267 | R3 v0.3={code(matrix['item267_r3_akey011_v03_review']['status'])}; input={code(matrix['item267_r3_akey011_v03_review']['input_status'])}; vectors={matrix['item267_r3_akey011_v03_review']['vectors']['PASS']}/{matrix['item267_r3_akey011_v03_review']['vectors']['total']}; QA residual gaps={matrix['item267_r3_akey011_v03_review']['qa_residual_gap_count']}; real runtime/A74=NOT_RUN_UNVERIFIED |",
            ]
            if isinstance(matrix.get("item267_r3_akey011_v03_review"), dict)
            else []
        ),
        *(
            [
                f"| Item268 | Stage5g 58b9b2bc={code(matrix['item268_stage5g_58b9b2bc_preliminary']['status'])}; gate={code(matrix['item268_stage5g_58b9b2bc_preliminary']['gate_status'])}; adapter={code(matrix['item268_stage5g_58b9b2bc_preliminary']['adapter'])}; A74=0/0/74/0; open observation residuals={len(matrix['item268_stage5g_58b9b2bc_preliminary']['residual_ids'])} |",
            ]
            if isinstance(matrix.get("item268_stage5g_58b9b2bc_preliminary"), dict)
            else []
        ),
        *(
            [
                f"| Item270 | R3 v0.4={code(matrix['item270_r3_akey011_v04_review']['status'])}; vectors={matrix['item270_r3_akey011_v04_review']['vectors']['PASS']}/{matrix['item270_r3_akey011_v04_review']['vectors']['total']}; v0.4 exact residual gaps={matrix['item270_r3_akey011_v04_review']['qa_disposition_counts']['remaining_exact_gap_ids']}; architecture controlled contract candidate allowed={matrix['item270_r3_akey011_v04_review']['architecture_may_enter_controlled_contract_candidate']}; real runtime/A74=NOT_RUN_UNVERIFIED |",
            ]
            if isinstance(matrix.get("item270_r3_akey011_v04_review"), dict)
            else []
        ),
        *(
            [
                f"| Item271 | Stage5h c45a9221={code(matrix['item271_stage5h_c45a9221_preliminary']['status'])}; gate={code(matrix['item271_stage5h_c45a9221_preliminary']['gate_status'])}; OBS-01={code(matrix['item271_stage5h_c45a9221_preliminary']['OBS-01'])}; OBS-02={code(matrix['item271_stage5h_c45a9221_preliminary']['OBS-02'])}; A74=0/0/74/0 |",
            ]
            if isinstance(matrix.get("item271_stage5h_c45a9221_preliminary"), dict)
            else []
        ),
        *(
            [
                f"| Item272 | Stage5i 0cd5009f={code(matrix['item272_stage5i_0cd5009f_preliminary']['status'])}; gate={code(matrix['item272_stage5i_0cd5009f_preliminary']['gate_status'])}; OBS-01={code(matrix['item272_stage5i_0cd5009f_preliminary']['OBS-01'])}; OBS-02={code(matrix['item272_stage5i_0cd5009f_preliminary']['OBS-02'])}; A–F all OPEN; A74=0/0/74/0 |",
            ]
            if isinstance(matrix.get("item272_stage5i_0cd5009f_preliminary"), dict)
            else []
        ),
        *(
            [
                f"| Item273 | Stage5j f120463e={code(matrix['item273_stage5j_f120463e_preliminary']['status'])}; gate={code(matrix['item273_stage5j_f120463e_preliminary']['gate_status'])}; OBS-01={code(matrix['item273_stage5j_f120463e_preliminary']['OBS-01'])}; OBS-02={code(matrix['item273_stage5j_f120463e_preliminary']['OBS-02'])}; C CLOSED, A/B/D/E/F OPEN; A74=0/0/74/0 |",
            ]
            if isinstance(matrix.get("item273_stage5j_f120463e_preliminary"), dict)
            else []
        ),
        *(
            [
                f"| Item276 | R3 v0.4.4 contract candidate={code(matrix['item276_r3_akey011_v044_candidate_review']['status'])}; tip={code(matrix['item276_r3_akey011_v044_candidate_review']['exact_tip'])}; schema/types={matrix['item276_r3_akey011_v044_candidate_review']['schema']['record_types']}; vectors={matrix['item276_r3_akey011_v044_candidate_review']['vectors']['PASS']}/{matrix['item276_r3_akey011_v044_candidate_review']['vectors']['total']}; findings={len(matrix['item276_r3_akey011_v044_candidate_review']['findings'])}; no QA signoff/freeze |",
            ]
            if isinstance(matrix.get("item276_r3_akey011_v044_candidate_review"), dict)
            else []
        ),
        *(
            [
                f"| Item277 | Stage5k 369634a8={code(matrix['item277_stage5k_369634a8_preliminary']['status'])}; gate={code(matrix['item277_stage5k_369634a8_preliminary']['gate_status'])}; OBS-01={code(matrix['item277_stage5k_369634a8_preliminary']['OBS-01'])}; OBS-02={code(matrix['item277_stage5k_369634a8_preliminary']['OBS-02'])}; A/C/E CLOSED, B/D/F OPEN; A74=0/0/74/0 |",
            ]
            if isinstance(matrix.get("item277_stage5k_369634a8_preliminary"), dict)
            else []
        ),
        *(
            [
                f"| Item278 | R3 v0.4.5 contract candidate={code(matrix['item278_r3_akey011_v045_candidate_review']['verdict'])}; tip={code(matrix['item278_r3_akey011_v045_candidate_review']['exact_tip'])}; schema/types={matrix['item278_r3_akey011_v045_candidate_review']['schema']['record_types']}; vectors={matrix['item278_r3_akey011_v045_candidate_review']['vectors']['PASS']}/{matrix['item278_r3_akey011_v045_candidate_review']['vectors']['total']}; findings={len(matrix['item278_r3_akey011_v045_candidate_review']['findings'])}; no QA signoff/freeze |",
            ]
            if isinstance(matrix.get("item278_r3_akey011_v045_candidate_review"), dict)
            else []
        ),
        *(
            [
                f"| Item279 | Stage5l 1e9b781c={code(matrix['item279_stage5l_1e9b781c_preliminary']['status'])}; gate={code(matrix['item279_stage5l_1e9b781c_preliminary']['gate_status'])}; OBS-01={code(matrix['item279_stage5l_1e9b781c_preliminary']['OBS-01'])}; OBS-02={code(matrix['item279_stage5l_1e9b781c_preliminary']['OBS-02'])}; A–F CLOSED static; A74=0/0/74/0 |",
            ]
            if isinstance(matrix.get("item279_stage5l_1e9b781c_preliminary"), dict)
            else []
        ),
        *(
            [
                f"| Item283 | frozen R3 v0.4.5 runtime acceptance prep={code(matrix['item283_r3_v045_runtime_acceptance_preparation']['status'])}; norm={code(matrix['item283_r3_v045_runtime_acceptance_preparation']['authority_status'])}; TEST_ONLY vectors={matrix['item283_r3_v045_runtime_acceptance_preparation']['test_only_vectors']['PASS']}/{matrix['item283_r3_v045_runtime_acceptance_preparation']['test_only_vectors']['total']}; new runtime candidate={matrix['item283_r3_v045_runtime_acceptance_preparation']['new_runtime_candidate_present']}; A74=0/0/74/0 |",
            ]
            if isinstance(matrix.get("item283_r3_v045_runtime_acceptance_preparation"), dict)
            else []
        ),
        "| rule | 任一 FAIL 阻断；BLOCKED、NOT_RUN 不计 PASS；PASS 只适用于 exact candidate authorized fake root |",
        "",
        "## 覆盖总览",
        "",
        "| 域 | 数量 | 当前 FINAL 结果口径 |",
        "|---|---:|---|",
    ]
    names = {
        "A": "密钥与身份",
        "B": "HMAC/域/provenance",
        "C": "事实 ID/索引/碰撞",
        "D": "Windows 文件安全",
        "E": "锁/epoch/并发",
        "F": "原子持久化/崩溃",
        "G": "Legacy bootstrap",
        "H": "dispose/迁移/时间/消费",
    }
    for domain in "ABCDEFGH":
        subset = [case for case in cases if case["domain"] == domain]
        lines.append(f"| {domain} {names[domain]} | {len(subset)} | 尚无 runtime PASS；逐项保留 PASS/FAIL/BLOCKED/NOT_RUN |")
    for domain in "ABCDEFGH":
        lines.extend(["", f"## {domain} {names[domain]}", ""])
        for case in (item for item in cases if item["domain"] == domain):
            lines.extend(
                [
                    f"### {case['id']} · {case['priority']} · {case['current_status']} · {case.get('owner_final_class', 'A')} · {case.get('owner_final_status', 'HISTORICAL')}",
                    "",
                    f"**{case['title']}**",
                    f"- Owner final class/status: {case.get('owner_final_class')} / {case.get('owner_final_status')} / execution={case.get('execution_status')} / current_pass={case.get('current_pass')}",
                    "",
                    f"- QA-PLAN v1.3 映射：{'; '.join(case['qa_plan_v1_3_refs'])}",
                    f"- 合同条款：{', '.join(code(item) for item in case['contract_clauses'])}",
                    f"- 可观察不变量：{case['observable_invariant']}",
                    f"- 合成 fixture：{case['synthetic_fixture']}",
                    "- 操作步骤：" + " → ".join(case["operation_steps"]),
                    f"- 期望安全结果：{case['expected_safe_result']}",
                    f"- 证据字段：{', '.join(code(item) for item in case['evidence_fields'])}",
                    f"- runtime 公开入口需求（symbolic）：{', '.join(code(item) for item in case['required_runtime_seams'])}",
                    *(([f"- Item183 资源授权：{code(case['resource_authorization']['item'])} / {code(case['resource_authorization']['profile'])} / {code(case['resource_authorization']['resource_status'])}；授权不改变产品断言"] + [f"- 必须真实资源：{'；'.join(case['resource_authorization']['required_real_resources'])}", f"- 禁止替代：{'；'.join(case['resource_authorization']['forbidden_substitutes'])}", f"- 显式配置门：{code(case['resource_authorization']['explicit_harness_config_required'])}"]) if case.get('resource_authorization') else []),
                    *([f"- Item255/256：{code(case['item255_owner_decision'])}；{code(case['item256_owner_resource_status'])}；validation={code(case['item256_validation_status'])}；technical_pass={case.get('item256_is_technical_pass')}；not_a_waiver={case.get('item256_not_a_waiver')}；R3 draft={code(case['r3_draft_v0_1_status'])}；QA parity={code(case['r3_parity_scope'])}；feedback={code(case['r3_qa_feedback'])}"] if case.get("item255_owner_decision") else []),
                    f"- 当前原因：{code(case['current_reason'])}",
                    "",
                ]
            )
    OUTPUT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"output": str(OUTPUT.relative_to(ROOT)), "cases": len(cases)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
