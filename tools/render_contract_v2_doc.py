from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "src/adbflow/contract_v2.json"
DOC_PATH = ROOT / "docs/phase1/contract-v2.md"
REVIEW_PATH = ROOT / "docs/phase1/contract-v2-candidate-review.md"
FROZEN_STATUS = "APPROVED_FROZEN_AUTHORITATIVE"
CANDIDATE_STATUS = "CANDIDATE_PENDING_ARCHITECT_SIGNOFF"


def governance_mode(contract: dict[str, Any]) -> str:
    authority = contract.get("authority", {})
    status = contract.get("status")
    if (
        status == FROZEN_STATUS
        and authority.get("final_authority") is True
        and authority.get("authoritative_runtime_contract") is True
    ):
        return "frozen_authority"
    if (
        status == CANDIDATE_STATUS
        and authority.get("final_authority") is False
        and authority.get("authoritative_runtime_contract") is False
    ):
        return "unsigned_candidate"
    raise ValueError("contract status/authority is neither frozen authority nor unsigned candidate")


def compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def table(headers: list[str], table_rows: Iterable[Iterable[Any]]) -> list[str]:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in table_rows:
        cells = [str(cell).replace("|", "\\|").replace("\n", " ") for cell in row]
        out.append("| " + " | ".join(cells) + " |")
    return out


def render(contract: dict[str, Any]) -> str:
    out: list[str] = []
    frozen = governance_mode(contract) == "frozen_authority"

    def w(line: str = "") -> None:
        out.append(line)

    title = (
        "# AdbFlow v2.2 r2 Option1 device_ref 权威冻结契约（FROZEN AUTHORITATIVE / 生成式可读索引）"
        if frozen
        else "# AdbFlow v2.2 r2 Option1 device_ref 受控修订候选契约（UNSIGNED CANDIDATE / 生成式可读索引）"
    )
    w(title)
    w()
    w("> 机器唯一权威：[contract_v2.json](../../src/adbflow/contract_v2.json)。结构性 companion：[contract_v2.schema.json](../../src/adbflow/contract_v2.schema.json)。本文由 `tools/render_contract_v2_doc.py` 从契约 JSON 生成；如有差异，以 JSON 为准。")
    w()
    w(f"契约标识：`{contract['contract_id']}`；schema：`{contract['schema_version']}`；状态：`{contract['status']}`。")
    w()
    review = contract["candidate_review"]
    if frozen:
        w(f"冻结修订：`{contract['revision']['revision_id']}`；精确父冻结基线：`{contract['revision']['parent_authority_commit']}` / tree `{contract['revision']['parent_authority_tree']}`。状态 `{contract['status']}`，`final_authority=true` 且 `authoritative_runtime_contract=true`；Git 对象真实无 OpenPGP 签名：`unsigned=true`、`cryptographically_signed=false`；架构治理批准 `architect_governance_signoff=true`（治理签核不是密码学签名）。架构治理签核记录：`{compact(review['architect_signoff'])}`，独立 QA：`{review['independent_qa_signoff']}`。本对象是取代被拒 `9b702281064bf4747878869853aba69d3152eb53` 的 metadata-only 治理更正冻结对象；旧 commit 与旧 tag 保留为审计记录。剩余门是架构对精确 corrected commit/tree 的确认及 QA exact-freeze review 与 runtime obligations；此前不迁移或启动 runtime。产品 PASS、发布、最终 G1/G2、认证、API37 与真机执行均未宣称或授权。")
    else:
        w(f"候选修订：`{contract['revision']['revision_id']}`；精确父冻结基线：`{contract['revision']['parent_authority_commit']}` / tree `{contract['revision']['parent_authority_tree']}`。状态 `{contract['status']}`，`final_authority=false` 且 `authoritative_runtime_contract=false`；结构签核：`{compact(review['architect_signoff'])}`，独立 QA：`{review['independent_qa_signoff']}`。本候选不得自签、冻结为权威或迁移 runtime；必须经架构对精确 r2 commit/tree 重新 sign/freeze 与 QA 独立复核。产品 PASS、发布、最终 G1/G2、认证、API37 与真机执行均未宣称或授权。")
    w(f"修订迭代：`{contract['revision']['candidate_iteration']}`；父 v2.1 5b650 只作历史基线与回归输入。`cfc731` 仅是局部 WIP，不是验收或集成基线。")
    w()
    w(f"冻结 v1 raw SHA-256（不可变 Git blob/LF archive 原始字节）：`{contract['v1_preservation_and_mapping']['v1_sha256']}`；Windows CRLF 工作树的 `{contract['v1_preservation_and_mapping']['worktree_crlf_auxiliary_sha256']}` 仅为辅助观察，不是权威或门禁。v1 与历史证据不继承 PASS。")
    w()

    w("## r2 权威冻结身份、Owner Option1 与阻塞门" if frozen else "## r2 候选身份、Owner Option1 与阻塞门")
    w()
    w(f"- 修订元数据：`{compact(contract['revision'])}`。")
    w(f"- Owner 决定：`{compact(review['owner_decision'])}`。")
    w(f"- r2 修订方向：`{compact(review['architect_direction'])}`。")
    w(f"- 后续实现门：`{compact(contract['production_implementation_start'])}`。")
    w("- 从历史 90c 保留的语义：")
    for item in review["preserved_90c_semantics"]:
        w(f"  - {item}")
    w(f"- 尚需架构师/QA 明确：`{compact(review['remaining_signoff_questions'])}`。")
    w()

    identity = contract["device_identity_policy"]
    w("## M7 Option1：内部 canonical 锚与每安装 keyed device_ref")
    w()
    w(f"- 策略：`{identity['policy_id']}`。")
    w(f"- 内部 canonical（仅 ACL 内部）：`{compact(identity['internal_canonical_device_key'])}`。")
    key = identity["installation_identity_key"]
    w(f"- `K_install`：`{key['persistent_path']}`，恰 32 CSPRNG bytes；r1 runtime 待实现/经授权集成，不能声称冻结 7939 已有该键；不创建第二把或替代审批键。")
    w(f"- 密钥身份/前置条件：`{compact(key['key_identity_status'])}`。")
    w(f"- r1 runtime M7 前置：`{compact(key['authoritative_runtime_m7_preconditions'])}`。")
    w(f"- 既有审批密钥边界：`{compact(key['existing_open_approval_key_boundary'])}`。")
    w(f"- ACL 内部 K commitment：`{compact(key['key_commitment'])}`。")
    w(f"- commitment 状态机：`{compact(key['commitment_lifecycle'])}`。")
    w(f"- 创建：`{compact(key['provisioning'])}`。")
    w(f"- 校验/fail-closed：`{compact(key['validation'])}`。")
    w(f"- 备份/恢复：`{compact(key['backup_restore'])}`。")
    w(f"- 轮换：`{compact(key['rotation'])}`。")
    ref = identity["device_ref"]
    w(f"- 公开 `device_ref`：`{ref['formula']}`；pattern `{ref['pattern']}`；完整 64 lowercase hex，不截短。")
    w(f"- 域分离：`{compact(ref['domain_separation'])}`。")
    w(f"- 计划中的 r1 keyed 显示：`{compact(ref['approved_keyed_display_metadata'])}`；冻结 7939 的无盐/MAP 显示均为 legacy/untrusted。")
    w(f"- 公开投影：`{compact(identity['public_projection'])}`。")
    oracle = identity["runtime_and_oracle_requirements"]
    w(f"- 测试向量：`{compact(oracle['conformance_vector'])}`。")
    w("- 运行时/独立 oracle 接受负例：")
    for case in oracle["acceptance_cases"]:
        w(f"  - ACCEPT `{case['id']}` → `{case['expected']}`")
    for case in oracle["reject_cases"]:
        w(f"  - REJECT `{case['id']}` → `{case['expected']}`")
    w()

    legacy = contract["legacy_2_0_migration_policy"]
    w("## Legacy 2.0 隔离、版本化迁移与 provenance")
    w()
    w(f"- 策略：`{legacy['policy_id']}`；`never`=`{compact(legacy['never'])}`。")
    w(f"- 读取边界：`{compact(legacy['reads'])}`。")
    w(f"- quarantine 双工件：`{compact(legacy['quarantine'])}`；raw `.original.bin` 与 `.manifest.json` 分离，原始字节不重序列化。")
    w(f"- 公共 provenance 边界：`{compact(contract['record_provenance_schema'])}`；公开仅版本/trust/opaque `migration_fact_id`，raw SHA/长度/内部路径仅 ACL 内部。")
    w(f"- disposition digest：`{compact(legacy['disposition_digest'])}`。")
    w("| legacy 状态 | 原子动作 | 输出/禁止 |")
    w("|---|---|---|")
    for row in legacy["migration_state_transition_table"]:
        w(f"| `{row['state']}` | {'; '.join(row['atomic_actions'])} | {row['output']}；forbidden=`{compact(row.get('forbidden_next', []))}` |")
    w()
    w(f"- 旧 2.0 pending 封闭 schema：`{compact(contract['legacy_2_0_pending_intent_schema']['required'])}`，仅用于 ACL 内部 quarantine/migration。")
    w("- 2.0 quarantine 为 ACL 内部 manifest schema ref `#/legacy_2_0_quarantine_schema`；r1/legacy locator、tombstone、commitment 与迁移 journal 均为 closed ACL 内部工件。")
    w()

    w("## 内部 locator、commitment 与显式迁移治理")
    w()
    w(f"- Locator 策略：`{compact(contract['internal_intent_locator_policy'])}`。")
    w(f"- Tombstone/cleanup journal：`{compact(contract['internal_intent_locator_tombstone_schema'])}`；`{compact(contract['locator_cleanup_journal_schema'])}`。")
    w(f"- Opaque fact ID：`{compact(contract['opaque_fact_id_policy'])}`；index=`{compact(contract['opaque_fact_id_index_entry_schema'])}`。")
    w(f"- 字节流 digest：`{compact(contract['byte_stream_digest_policy'])}`。")
    w(f"- Pre-r1 upgrade proof：`{compact(contract['pre_r1_key_upgrade_proof_schema'])}`。")
    w(f"- Migration backup evidence：`{compact(contract['migration_backup_evidence_schema'])}`。")
    w(f"- QA-84D-02 key-free bootstrap：`{compact(contract['key_free_legacy_bootstrap_policy'])}`。")
    w(f"- QA-84D-03 runtime provenance gate：`{compact(contract['runtime_trusted_display_gate_policy'])}`。")
    w(f"- F1 configured trust anchors：`{compact(contract['trust_anchor_policy'])}`；registry=`{compact(contract['configured_trust_anchor_registry_schema'])}`。")
    w(f"- F1 strict time：`{compact(contract['trust_time_policy'])}`；append-only consumption=`{compact(contract['trust_consumption_policy'])}`，record=`{compact(contract['trust_consumption_record_schema'])}`。")
    w(f"- F4 cleanup cross products：`{compact(contract['cleanup_journal_cross_product_policy'])}`。")
    w(f"- Legacy 迁移/恢复授权与 journal：`{compact(legacy['authorization_and_trigger'])}`；`{compact(contract['legacy_migration_journal_schema'])}`。")
    w(f"- 本地 disposition variants：`{compact(contract['local_disposition_policy']['disposition_variants'])}`。")
    w(f"- 缺 K legacy closure/receipt：`{compact(contract['local_disposition_policy']['key_absent_unmigrated_legacy'])}`。")
    w()

    w("## 状态、verified 与 truth")
    w()
    w("| state | exit | ok | 语义 |")
    w("|---|---:|---|---|")
    meanings = {
        "PASS": "契约定义的完成；目标观测 PASS 通常 verified=true，唯一本地处置 PASS 例外为 verified=null。",
        "MANUAL_REQUIRED": "到达安全人工检查点，非成功或失败；verified=null。",
        "BLOCKED": "外部、授权、能力、未知或未决事实阻止继续；按行给出 verified。",
        "FAIL": "可信否定、确定失败或内部故障；内部故障不捏造设备否定。",
        "NOT_RUN": "证明本次未派发目标写；verified 仍按行，取消与未派发为 null。",
    }
    for state, rc in contract["state_exit"].items():
        w(f"| `{state}` | {rc} | {'true' if state == 'PASS' else 'false'} | {meanings[state]} |")
    w()
    w("### Truth 三态")
    w()
    for truth, meaning in contract["truth_model"]["values"].items():
        w(f"- `{truth}`：{meaning}")
    w()
    w("### verified 三值")
    w()
    for value in (True, False, None):
        label = {True: "true", False: "false", None: "null"}[value]
        w(f"- `{label}`：{contract['truth_model']['verified'][label]}")
    w()
    w(f"API37：{contract['truth_model']['api37_rule']}")
    w(f"Parser：{contract['truth_model']['parser_rule']}")
    w()

    w("## 写前安全路径与 observed_transition")
    w()
    w(contract["write_precondition_rules"]["scope"])
    w()
    for path in contract["write_precondition_rules"]["safe_paths"]:
        w(f"- `{path['id']}`：{path['condition']}；结果 `{path['result']}`。")
    w(f"- 其它路径：{compact(contract['write_precondition_rules']['all_other_paths'])}")
    w(f"- `observed_transition=true` 唯一条件：{contract['write_precondition_rules']['observed_transition_true_only']}")
    w(f"- 否则：{contract['write_precondition_rules']['observed_transition_false_rules']}")
    w()

    w("## Dispatch 不可逆事实、marker 与 cleanup")
    w()
    for section in ("write_ahead", "popen_success", "terminal_observation", "state_commit_and_lock_release"):
        w(f"### {section}")
        w()
        for key, value in contract["dispatch_policy"][section].items():
            w(f"- `{key}`：{value}")
        w()
    w("### Marker 边界")
    w()
    for key, value in contract["marker_policy"].items():
        w(f"- `{key}`：{value if isinstance(value, str) else compact(value)}")
    w()
    w("### 结果提交后的正交故障 overlay")
    w()
    for overlay in contract["outcome_preservation_overlays"]:
        w(f"- `{overlay['id']}`：{compact(overlay)}")
    w()

    w("## B3 授权线性化与撤销 epoch")
    w()
    for key, value in contract["b3_authorization_linearization"].items():
        w(f"- `{key}`：{value if isinstance(value, str) else compact(value)}")
        if isinstance(value, list):
            for item in value:
                w(f"  - {item}")
    w()

    w("## Option A pending 绑定与 v2 记录")
    w()
    for key, value in contract["pending_binding_policy"].items():
        w(f"- `{key}`：{value if isinstance(value, str) else compact(value)}")
    w()
    w("活动 pending 记录是封闭对象，`additionalProperties=false`：")
    w()
    w("```json")
    w(json.dumps(contract["pending_intent_schema"], ensure_ascii=False, indent=2))
    w("```")
    w()
    w("该 schema 不含目标绑定字段或任何目标相关持久秘密；仅 `auth/authority-map.key` 的安装身份密钥在记录外获准持久化。`armed` 只表示写前记录；`dispatched` 只表示 Popen 成功事实已持久；未知观测保持 `verified=null`，不是 `verified=false`。")
    w()

    w("## M2 纯本地 disposition")
    w()
    for key, value in contract["local_disposition_policy"].items():
        w(f"- `{key}`：{value if isinstance(value, str) else compact(value)}")
    w()
    w("封闭审计/history 对象：")
    w()
    w("```json")
    w(json.dumps(contract["local_disposition_audit_schema"], ensure_ascii=False, indent=2))
    w("```")
    w()
    w(f"本地语义：{compact(contract['local_write_semantics'])}")
    w()

    w("## UUID、根与路径约束")
    w()
    for key, value in contract["identifier_and_path_policy"].items():
        w(f"- `{key}`：{value if isinstance(value, str) else compact(value)}")
    w()

    w("## SSID 校验器与零泄漏面")
    w()
    ssid = contract["ssid_validation"]
    w(f"- 单次读取：{ssid['single_read_limit']}")
    w(f"- framing：{compact(ssid['input_framing'])}")
    for name, spec in ssid["validators"].items():
        w(f"- `{name}`：{compact(spec)}")
    w()
    w("分支绑定：")
    w()
    for item in ssid["assignments"]:
        w(f"- `{item['operation']}` / {item['branch']} / `{item['input']}` → `{item['validator']}`")
    w()
    w(f"禁止分支：{compact(ssid['forbidden_branches'])}")
    w()

    w("## CLI operation 与封闭选项")
    w()
    w("| CLI | JSON operation | modes | options |")
    w("|---|---|---|---|")
    for op, spec in contract["operations"].items():
        opts = ", ".join(f"`{name}`" for name in spec["options"]) or "—"
        w(f"| `{' '.join(spec['cli'])}` | `{op}` | {', '.join(f'`{x}`' for x in spec['modes'])} | {opts} |")
    w()
    w(f"全局解析哨兵：{compact(contract['global_parse_reason'])}")
    w()

    w("## Envelope 封闭字段")
    w()
    for field, description in contract["envelope_fields"].items():
        w(f"- `{field}`：{description}")
    w()
    w(f"Observations：{compact(contract['observation_contract'])}")
    w()

    w("## 数据 shape 与 operation data")
    w()
    for name, shape in contract["data_shapes"].items():
        w(f"- `{name}`：{compact(shape)}")
    w()
    for op, fields in contract["operation_data"].items():
        w(f"- `{op}`：{compact(fields)}")
    w()
    w(f"Local state writes：{compact(contract['local_state_writes'])}")
    w()

    w("## 完整 reason 定义")
    w()
    w("| reason_code | status/rc | allowed verified | 固定 message |")
    w("|---|---:|---|---|")
    for reason, spec in contract["reason_definitions"].items():
        verified = ["true" if x is True else "false" if x is False else "null" for x in spec["allowed_verified"]]
        w(f"| `{reason}` | `{spec['state']}/{spec['exit_code']}` | `{','.join(verified)}` | {spec['message']} |")
    w()

    w("## 冻结的可达面")
    w()
    w("| reason | operations（由出口表推导） | 约束 |")
    w("|---|---|---|")
    for reason, spec in contract["reachability_freeze"].items():
        ops = ", ".join(f"`{op}`" for op in spec["operations"])
        constraints = {k: v for k, v in spec.items() if k != "operations"}
        w(f"| `{reason}` | {ops} | {compact(constraints)} |")
    w()

    w("## operation × phase × state/cancel/fault 出口表")
    w()
    w("下表每一行都定义一个可返回组合。`state` 是条件/证据状态轴，`status/rc` 是结果；未知一律 `verified=null`。`W/T` 分别是 `write_dispatched`/`observed_transition`。")
    w()
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in contract["exit_catalog"]:
        grouped.setdefault(row["operation"], []).append(row)
    for op in [*contract["operations"], "invalid_request"]:
        w(f"### `{op}`")
        w()
        op_rows = grouped[op]
        out.extend(table(
            ["phase", "state（条件轴）", "cancel", "fault", "reason_code", "status/rc", "verified", "scope", "W/T", "pending effect"],
            (
                [
                    f"`{x['phase']}`", f"`{x['state']}`", f"`{x['cancel']}`", f"`{x['fault']}`",
                    f"`{x['reason_code']}`", f"`{x['status']}/{x['exit_code']}`",
                    "`true`" if x["verified"] is True else "`false`" if x["verified"] is False else "`null`",
                    f"`{x['verified_scope']}`", f"`{'T' if x['write_dispatched'] else 'F'}/{'T' if x['observed_transition'] else 'F'}`",
                    f"`{x['pending_effect']}`",
                ]
                for x in op_rows
            ),
        ))
        w()

    w("## Pending effect 术语")
    w()
    for name, description in contract["pending_effects"].items():
        w(f"- `{name}`：{description}")
    w()

    mapping = contract["v1_preservation_and_mapping"]
    w("## v1 → v2 reason/status/verified 映射")
    w()
    w("| v1 reason | v1 status | v1 实际 verified 默认 | v2 reason | v2 status | v2 verified | 类型/说明 |")
    w("|---|---|---|---|---|---|---|")
    for old, spec in mapping["reason_mapping"].items():
        old_v = "true" if spec["v1_observed_verified"] else "false"
        new_v = "true" if spec["v2_verified"] is True else "false" if spec["v2_verified"] is False else "null"
        w(f"| `{old}` | `{spec['v1_status']}` | `{old_v}` | `{spec['v2_reason_code']}` | `{spec['v2_status']}` | `{new_v}` | {spec['mapping_kind']}；{spec['note']} |")
    w()

    w("## v1 operation/reason 白名单逐项审计")
    w()
    w(f"共 {len(mapping['operation_reason_audit'])} 个旧组合；下列记录每个旧白名单项被 v2 行收窄/保留、显式替换，或因不可达而不携带的原因。")
    w()
    out.extend(table(
        ["v1 operation", "v1 reason", "disposition", "v2 reason", "说明"],
        (
            [
                f"`{x['v1_operation']}`", f"`{x['v1_reason_code']}`", f"`{x['disposition']}`",
                ", ".join(f"`{y}`" for y in x["v2_reason_codes"]) or "—", x["note"],
            ]
            for x in mapping["operation_reason_audit"]
        ),
    ))
    w()

    w("## 人工报告转移")
    w()
    w("wifi.manual waiting → `MANUAL_REQUIRED/WIFI_HUMAN_INPUT_REQUIRED`；cancelled → `NOT_RUN/HUMAN_REPORT_CANCELLED`；abnormal → `BLOCKED/STATE_CONFLICT`；completed 才做精确字节的只读关联/IP 验证，任何未知为 `verified=null`。")
    w()
    w("google.verify waiting → `MANUAL_REQUIRED/GOOGLE_HUMAN_REPORT_WAITING`；cancelled → `NOT_RUN/HUMAN_REPORT_CANCELLED`；risk_control → `BLOCKED/GOOGLE_RISK_CONTROL`；wrong_account → `FAIL/WRONG_ACCOUNT`，全部零探测；completed 才做当前账号类型计数观测。")
    w()

    w("## Item 映射与未覆盖面")
    w()
    mappings = contract["item_mappings"]
    w(f"- 映射状态：`{mappings['mapping_status']}`；总览：`{mappings['tracking_items']}`（仅总览，下方给出权威分组）。")
    w(f"- 分组：`{compact(mappings['priorities'])}`；`{compact(mappings['owner_decision_and_release_gate'])}`。")
    w(f"- 策略：{mappings['policy']}")
    for item in mappings["items"]:
        w(f"- `{item['item']}` / `{item['priority']}` / BL=`{item['bl_id']}`：{', '.join(item['contract_areas'])}；QA=`{', '.join(item['qa_defect_ids']) or '无'}`；closure=`{item['closure']}`。")
    w(f"- QA defect join keys：`{compact(mappings['qa_defect_mappings'])}`。")
    w(f"- 关闭规则：{mappings['closure_rule']}")
    w()
    w(f"NOT_COVERED/PENDING：{compact(contract['not_covered'])}")
    w()

    w("## Item186 r2：virgin first-key provisioning 独立 profile")
    w()
    vp = contract["virgin_key_provisioning_policy"]
    w(f"- 策略：`{compact(vp['policy_id'])}`；独立 journal=`{vp['journal_schema_ref']}`；独立 pin=`{vp['revision_pin_schema_ref']}`（kind `{vp['pin_kind']}`），与 proof-bound upgrade journal 完全分离。")
    w(f"- 阶段顺序：`{' → '.join(vp['phase_order'])}`；终态只允许 `COMPLETED` 或严格 pre-key 的 `ABORTED_BEFORE_KEY`。")
    for row in vp["phase_contract"]:
        w(f"- `{row['phase']}`：`{compact(row)}`。")
    w(f"- 完整 footprint：`{compact(vp['footprint'])}`。")
    w(f"- 恢复：`{compact(vp['recovery'])}`。")
    w(f"- 禁止列表：`{compact(vp['forbidden'])}`。")
    w(f"- virgin oracle：`{compact(vp['oracle_cases'])}`。")
    w(f"- 完整封闭 schema：`{compact(contract['virgin_key_provisioning_journal_schema'])}`；pin schema：`{compact(contract['virgin_key_provisioning_revision_pin_schema'])}`。")
    w()
    w("## Item186 r2：不可变 planned journal revision 与完整迁移/rollback")
    w()
    w(f"- 公共规则：`{compact(contract['planned_journal_revision_policy'])}`。")
    w(f"- planned output pin：`{compact(contract['raw_output_pin_schema'])}`；revision pin：`{compact(contract['journal_revision_pin_schema'])}`。")
    w(f"- Migration 八相/planned/terminal/recovery：`{compact(contract['recoverable_migration_transition_policy'])}`。")
    w(f"- Bootstrap planned revisions/paired stages：`{compact(contract['key_free_legacy_bootstrap_policy']['transaction'])}`；rollback=`{contract['key_free_legacy_bootstrap_policy']['recovery']['rollback_rule']}`。")
    w(f"- Cleanup phase matrix：`{compact(contract['local_disposition_policy']['cleanup_phase_output_matrix'])}`。")
    w(f"- Migration journal closed schema：`{compact(contract['legacy_migration_journal_schema'])}`。")
    w()
    w("## Item186 r2：native pending create/mutate/cleanup 与 key-independent read")
    w()
    np = contract["native_pending_transaction_policy"]
    w(f"- 策略：`{compact(np['policy_id'])}`；journal=`{np['journal_schema_ref']}`；pin=`{np['revision_pin_schema_ref']}`。")
    w(f"- Pair visibility：`{compact(np['pair_publication'])}`。")
    w(f"- Popen 单调性：`{compact(np['popen_monotonicity'])}`。")
    w(f"- Cleanup：`{compact(np['cleanup'])}`。")
    w(f"- ordinary cleanup actor：`{compact(np['ordinary_cleanup_actor'])}`；schema=`{compact(contract['ordinary_r1_cleanup_actor_schema'])}`。")
    w(f"- 角色分界：`{compact(contract['authorization_role_separation_policy'])}`。")
    w(f"- 只读 list 与 locator health：`{compact(contract['read_key_independence_and_health_policy'])}`。")
    w(f"- Native journal schema：`{compact(contract['native_pending_journal_schema'])}`。")
    w()
    w("## Item186 r2：信任组合、ACL/key read 与成功前置闭合")
    w()
    w(f"- Production trust composition：`{compact(contract['production_trust_composition_policy'])}`。")
    w(f"- Protected read revalidation：`{compact(contract['protected_file_read_policy'])}`。")
    w(f"- Runtime success closure：`{compact(contract['runtime_success_precondition_closure_policy'])}`。")
    w(f"- r2 oracle case matrix：`{compact(contract['r2_oracle_case_matrix'])}`。")
    w(f"- 受保护 virgin 公开入口：`{compact(vp['public_protected_runtime_entry'])}`。")
    w(f"- K 材质/全零拒绝：`{compact(contract['key_material_provenance_and_rejection_policy'])}`。")
    w(f"- Keyed arm provenance 门：`{compact(contract['keyed_identity_arm_gate_policy'])}`；proof schema=`{compact(contract['runtime_keyed_identity_proof_schema'])}`。")
    w(f"- Context/consumption 绑定：`{compact(contract['authorization_context_and_consumption_binding_policy'])}`；record=`{compact(contract['trust_consumption_record_schema'])}`。")
    w(f"- Durable fact index：`{compact(contract['fact_id_index_persistence_policy'])}`。")
    w(f"- Windows durability：`{compact(contract['durability_and_windows_flush_policy'])}`。")
    w(f"- 授权 fake-root/fault seam：`{compact(contract['testability_and_fault_injection_policy'])}`。")
    w(f"- cfc731 QA 41/45/7/0 失败面吸收矩阵：`{compact(contract['qa_runtime_cfc731_failure_absorption'])}`。")
    w(f"- f0f HOLD 证据与三项模型裁定：`{compact(contract['candidate_review']['architect_hold_evidence'])}`。")
    w(f"- 唯一物理 pair 模型：`{compact(contract['identifier_and_path_policy']['path_derivation'])}`。")
    w(f"- Migration phase_table / terminal role matrix：`{compact(contract['recoverable_migration_transition_policy']['phase_table'])}`；`{compact(contract['recoverable_migration_transition_policy']['terminal_role_matrix'])}`。")
    w(f"- Native role matrix：`{compact(contract['native_pending_transaction_policy']['native_output_role_matrix'])}`。")
    w(f"- Cleanup authorization discriminator：`{compact(contract['cleanup_journal_cross_product_policy']['authorization_variant_rule'])}`。")
    w(f"- Fact-index reservation journal：`{compact(contract['fact_index_reservation_journal_schema'])}`；crash/recovery=`{compact(contract['fact_id_index_persistence_policy'])}`。")
    w(f"- 90c audit provenance token：`{compact(contract['audit_provenance_schema'])}`。")
    w("- 上述 oracle 与 self-test 只证明静态合同/内存模型；不证明 runtime 文件系统、Windows ACL/no-follow、随机源、锁/fync、真机、认证、API37 或产品 PASS。")
    w()
    w("## 治理、QA 与执行冻结边界")
    w()
    for key, value in contract["governance_boundaries"].items():
        w(f"- `{key}`：{value if isinstance(value, str) else compact(value)}")
    if "runtime_qa_scope" in contract["production_implementation_start"]:
        w(f"- Owner 最新 runtime QA 范围：`{compact(contract['production_implementation_start']['runtime_qa_scope'])}`。")
    w()

    return "\n".join(out).rstrip("\n") + "\n"


def render_review(contract: dict[str, Any]) -> str:
    out: list[str] = []
    def w(line: str = "") -> None:
        out.append(line)
    review = contract["candidate_review"]
    frozen = governance_mode(contract) == "frozen_authority"
    title = (
        "# AdbFlow v2.2 r2 权威冻结治理复核报告（FROZEN AUTHORITATIVE）"
        if frozen
        else "# AdbFlow v2.2 r2 受控修订候选复核报告（UNSIGNED）"
    )
    w(title)
    w()
    if frozen:
        w(f"冻结契约：`{contract['contract_id']}`；schema：`{contract['schema_version']}`；状态：`{contract['status']}`。`final_authority=true`、`authoritative_runtime_contract=true`；`unsigned=true`、`cryptographically_signed=false` 表示真实 Git commit/tag 无 OpenPGP 签名；`architect_governance_signoff=true` 表示独立的架构治理批准，二者不得混义。")
        w(f"权威历史冻结基线：`{contract['revision']['parent_authority_commit']}`（tree `{contract['revision']['parent_authority_tree']}`，v2.1 r1，已签候选 `{contract['revision']['parent_signed_candidate_commit']}`）。本次 corrected metadata-only freeze 取代被拒 `9b702281064bf4747878869853aba69d3152eb53`；旧 commit 与旧 tag 保留作审计，不是本权威对象。`cfc731` 只是局部 WIP，不是验收或集成基线。")
        projection = review["r2_projection_policy"]
        w(f"语义投影双值：raw live=`{projection['live_raw_projection_sha256']}`（{projection['live_raw_projection_key_count']} keys / {projection['live_raw_projection_utf8_bytes']} bytes，顶层 status=`{projection['live_raw_projection_status']}`）；reviewed normalized=`{projection['reviewed_normalized_projection_sha256']}`（{projection['reviewed_normalized_projection_key_count']} keys / {projection['reviewed_normalized_projection_utf8_bytes']} bytes，仅将 status 归一化回 reviewed unsigned baseline，不是 freeze raw live）。其余 {projection['reviewed_non_status_semantic_key_count']} 个 reviewed semantic keys 不变，payload=`{projection['reviewed_non_status_semantic_payload_sha256']}`。")
        w(f"架构治理签核记录：`{compact(review['architect_signoff'])}`；独立 QA：`{review['independent_qa_signoff']}`。架构治理批准不等同于 OpenPGP 签名，也不能代替独立 QA。剩余门是 QA 对精确 corrected commit/tree 的 exact-freeze review、架构最终 hash/scope confirmation 及 runtime obligations；此前不得启动或更新 runtime。")
    else:
        w(f"候选契约：`{contract['contract_id']}`；schema：`{contract['schema_version']}`；状态：`{contract['status']}`。`final_authority=false`、`authoritative_runtime_contract=false`；本对象自签/自冻结/确立 runtime authority 均被禁止。")
        w(f"权威历史冻结基线：`{contract['revision']['parent_authority_commit']}`（tree `{contract['revision']['parent_authority_tree']}`，v2.1 r1，已签候选 `{contract['revision']['parent_signed_candidate_commit']}`）。上一 unsigned HOLD 候选 `{contract['revision']['supersedes_candidate_commit']}` 仅作返工对照；`cfc731` 只是局部 WIP，不是验收或集成基线。")
        w(f"候选语义投影：`{review['r2_semantic_projection_sha256']}`；架构状态：`{compact(review['architect_signoff'])}`；独立 QA：`{review['independent_qa_signoff']}`。必须架构对精确 r2 commit/tree 重新 sign/freeze，并由 QA 独立复核同一精确对象后才可迁移 runtime。")
    if "runtime_qa_scope" in contract["production_implementation_start"]:
        w(f"Owner 最新 runtime QA 范围：`{compact(contract['production_implementation_start']['runtime_qa_scope'])}`。")
    w("产品 PASS、发布、最终集成 G1/G2、认证、API37 生产与真机写入/登录/正例验证保持未宣称、未授权或冻结。")
    w()
    w("## 受控修订范围")
    w()
    for item in review["r2_change_summary"]:
        w(f"- `{item}`")
    w("- 保留 Owner Option1：同一 32-byte `K_install`（复用 BL03 `auth/authority-map.key`）、同一 commitment/device_ref HMAC 域与全宽 64hex、ACL/no-follow、无弱 fallback；pre-r1 upgrade proof/consumption 规则不变。")
    w("- 已吸收独立 QA 对 cfc731c9 精确归档的 41 PASS / 45 FAIL / 7 BLOCKED / 0 NOT_RUN 结果：全部非 PASS 面分别映射到身份/密钥/ACL/ADS、runtime provenance、独立 trust、cross-root consumption、durable fact index、真实 Windows directory flush、planned native/migration/bootstrap/rollback、stale locator/keyless list 与 public outcome；7 项资源受限保持 BLOCKED，契约定义仅授权 fake-root/fault seam，不计 PASS。")
    w("- cfc QA 结果只绑定其精确归档，不继承到 r2 runtime，也不授权新的全 93 项执行。Owner 最新范围仅允许 future corrected freeze confirmed 且 exact runtime SHA 钉定后的 74 项 A 真实检查；14 项 B 为 DEFERRED_BY_OWNER/NOT_RUN（撤回模拟批准，不授权/实现 fault/cutpoint seams）；5 项 C 为未测/资源不可用，共 19 项未测；不宣称 93 项全 PASS。")
    w("- 保留 H1/H2/F1-F4/QA84D 静态语义与 v1 字节映射回归；旧 schema/profile 仅作历史兼容，不能作为 r2 virgin null-proof 旁路。")
    w("- 架构师对 f0f 的 HOLD 已进入本轮：模型 A 统一 immutable generation+manifest+current pointer；模型 B 固定 ACTIVE_SWITCHED 不可回滚终态；模型 C 固定真实 90c 六字段 v1 输入与普通 cleanup/protected recovery 分型。")
    w("- B1-B6 与 HOLD-1/3/4/规范勘误全部进入 schema/policy/validator：virgin scope/staging/phase edge、native 全角色 pin、bootstrap immutable revision、migration 完整 planned/terminal/rollback 链、cleanup discriminator、fact-index reservation journal、90c audit token 与独立 trust config root。")
    w("- 本轮新增的布尔 ACL/link/ADS/epoch/list/fsync 测试均为 in-memory contract oracle/model 用例；真实 Windows DACL、ADS、reparse/hardlink、handle identity、FlushFileBuffers/MoveFileExW、强杀、掉电与存储乱序仍留授权 runtime/fake-root QA。")
    w()
    w("## 1. Virgin first-key provisioning")
    w()
    vp = contract["virgin_key_provisioning_policy"]
    w(f"独立 record type `{vp['record_type']}` 与独立 pin kind `{vp['pin_kind']}`，不复用 proof-bound upgrade journal。阶段为 `{' → '.join(vp['phase_order'])}`；`COMPLETED`/严格 pre-key `ABORTED_BEFORE_KEY` 是封闭终态，不再使用 `CLEARED` 表示 provisioning。")
    w(f"`VIRGIN_PREPARED` 必须在双锁和 ACL-first journal 下证明空 footprint、actor/root/authorization/anchor/registry 与 `UNINITIALIZED_VERIFIED, epoch_pin=null`；`KEY_WRITE_PENDING` 先钉 previous pin、planned key SHA 与 commitment exact bytes/domain/version。K 一旦可见禁止 rollback/unlink/overwrite/regenerate；只有从未可见才可显式 `ABORTED_BEFORE_KEY`。")
    w(f"恢复只允许同一 actor 显式执行：先验 supplied raw bytes/pin/closed schema/ACL/locks/footprint 与输出 exact pins，再完成原 plan 或幂等终态；普通 read/startup 不修复。用例：`{compact(vp['oracle_cases'])}`。")
    w()
    w("## 2. Migration/bootstrap planned revisions 与 rollback")
    w()
    mp = contract["recoverable_migration_transition_policy"]
    w(f"保留冻结八相 `{' → '.join(mp['frozen_logical_eight_phases'])}`；每个跨文件转移先 append/fsync 不可变 `*_WRITE_PENDING` revision，钉 previous journal pin 与 exact old/new output raw length/SHA，再写输出并追加 result revision。崩溃只接受完整旧态或完整 exact planned 新态；普通操作 fail-closed，只有同授权恢复可完成 exact plan 或按封闭表 rollback。")
    w(f"Consumption：`{compact(contract['planned_journal_revision_policy']['consumption_binding'])}`。Journal 成功必须有 authored consumption；rollback 永不释放 single-use 消费。")
    w(f"`ACTIVE_SWITCHED`：`{compact(mp['terminal_rules']['ACTIVE_SWITCHED'])}`。旧/新并存只属 switch pending/ROLLBACK_REQUIRED，矩阵=`{compact(mp['active_switch_matrix'])}`。")
    w(f"恢复校验顺序：`{compact(mp['recovery_validation_order'])}`。任何阶段（包括 ACTIVE_SWITCHED）都不自证成功。Rollback=`{compact(mp['rollback'])}`。")
    w("Bootstrap 采用同一 immutable revision/paired-stage planned 模型：raw→manifest→locator+receipt→tombstone→active-clear-last；覆盖 locator/receipt 已写、tombstone 未写及 active clear 中间态。恢复校验 raw/pin/schema/auth/evidence/anchor/time/consumption/所有输出/full footprint/epoch/锁/active state，不自动、不伪造 r1、不写 r1 audit。")
    w()
    w("## 3. Native pending create/mutate/cleanup")
    w()
    np = contract["native_pending_transaction_policy"]
    w(f"每项 CREATE/ARM 与每次 mutable update 使用独立封闭 `{np['journal_schema_ref']}` 和 revision pin。计划先写，钉完整 old pair 与 exact planned new pending+locator raw length/SHA；提交只可见完整旧 pair 或完整新 pair。")
    w(f"`write_dispatched=true`/设备/verified 事实一旦 durable，Popen 后任何恢复只能 forward 完成 exact new state 并保留不可逆事实；不 rollback 到 false/丢 pending。Popen 前有证明的 managed failure 可按表 rollback，无法确认即 `OUTCOME_UNKNOWN`。")
    w(f"Cleanup 使用 `HISTORY_WRITE_PENDING→HISTORY_WRITTEN→TOMBSTONE_WRITE_PENDING→LOCATOR_TOMBSTONE_COMMITTED→CLEAR_WRITE_PENDING→CLEARED`，每步 planned/raw-first；terminal CLEARED 幂等，不重复 history/tombstone、不缺 audit、无 active locator 残留。")
    w(f"`intent.list` 按 stored ref 只读，K 缺失不 stranded；不完整 journal/orphan fail-closed 指向显式授权恢复。Locator health 必须验当前 authority epoch/origin/updated_at；revoked/old epoch 永不健康。")
    w(f"普通 r1 cleanup actor schema=`{np['ordinary_cleanup_actor']['schema_ref']}`，从当前 OS ACL handle + confirmation 内部组合，不要求 recovery evidence；operator recovery 才使用 `local_operator_authorization_evidence`。用例=`{compact(np['oracle_cases'])}`。")
    w()
    w("## 4. Trust、ACL 与 runtime 前置闭合")
    w()
    w(f"Production composition=`{compact(contract['production_trust_composition_policy'])}`。Configured anchors 来自独立 ACL registry root 与独立 compiled expected ID/digest，caller/自报 registry/digest 不得自证。")
    w(f"每次受保护 K/状态读取重验实际 Windows ACL、regular/no-link/no-reparse，并在读后重验文件身份/link 与 exact bytes：`{compact(contract['protected_file_read_policy'])}`。")
    w(f"成功前置闭合：`{compact(contract['runtime_success_precondition_closure_policy'])}`。静态 oracle/self-test 不等于 runtime、Windows ACL、真机、认证或产品证明。")
    w()
    w("## 5. 生成、验证与门禁")
    w()
    w("- 生成来源：`tools/render_contract_v2_doc.py`；结构验证：`tools/validate_contract_v2.py`；`--self-test` 除既有回归外执行 virgin、planned migration/bootstrap、native pending/cleanup、trust/read 定向正负注入。")
    w("- 允许 delta 仅契约/schema/生成文档/renderer/validator 治理元数据；不得修改 5b650、90c、旧被拒 9b702281/tag 6152d6ee、runtime、官方 tests、README、认证、v1、QA/main。")
    if frozen:
        w("- 当前提交 corrected metadata-only 治理更正冻结对象供 QA 对 exact corrected freeze review 与架构最终 freeze confirmation；两门完成前不启动、更新或集成 runtime。实际 render/check/validate/self-test、commit/tree、三归档与成员 hash 由交付证据记录，不在生成文档内自证通过。")
    else:
        w("- 当前仅提交 unsigned 候选供架构复核；架构 sign/freeze 与 QA 精确对象复核前不得迁移 runtime。实际 render/check/validate/self-test、commit/tree、双归档与成员 hash 记录于交付回报，不在候选内预填通过。")
    return "\n".join(out).rstrip("\n") + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare generated text without writing")
    args = parser.parse_args()
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    generated = render(contract)
    review = render_review(contract)
    if args.check:
        existing = DOC_PATH.read_text(encoding="utf-8")
        if existing != generated:
            print("contract-v2.md is stale; regenerate with tools/render_contract_v2_doc.py")
            return 1
        existing_review = REVIEW_PATH.read_text(encoding="utf-8")
        if existing_review != review:
            print("contract-v2-candidate-review.md is stale; regenerate with tools/render_contract_v2_doc.py")
            return 1
        print("contract-v2.md matches generated output")
        print("contract-v2-candidate-review.md matches generated output")
        return 0
    DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOC_PATH.write_text(generated, encoding="utf-8", newline="\n")
    REVIEW_PATH.write_text(review, encoding="utf-8", newline="\n")
    print(f"wrote {DOC_PATH} ({len(generated.encode('utf-8'))} bytes)")
    print(f"wrote {REVIEW_PATH} ({len(review.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
