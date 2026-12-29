from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "src/adbflow/contract_v2.json"
DOC_PATH = ROOT / "docs/phase1/contract-v2.md"
REVIEW_PATH = ROOT / "docs/phase1/contract-v2-candidate-review.md"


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

    def w(line: str = "") -> None:
        out.append(line)

    w("# AdbFlow v2.1 Option1 device_ref 权威冻结契约（生成式可读索引）")
    w()
    w("> 机器唯一权威：[contract_v2.json](../../src/adbflow/contract_v2.json)。结构性 companion：[contract_v2.schema.json](../../src/adbflow/contract_v2.schema.json)。本文由 `tools/render_contract_v2_doc.py` 从契约 JSON 生成；如有差异，以 JSON 为准。")
    w()
    w(f"契约标识：`{contract['contract_id']}`；schema：`{contract['schema_version']}`；状态：`{contract['status']}`。")
    w()
    review = contract["candidate_review"]
    w(f"权威修订：`{contract['revision']['revision_id']}`；父权威提交：`{contract['revision']['parent_authority_commit']}`，仅作历史证据。架构 freeze 签核：`{compact(review['architect_signoff'])}`；独立 QA：`{review['independent_qa_signoff']}`；产品 PASS、发布、最终 G1/G2、认证与真机执行均未宣称或授权。")
    w(f"冻结迭代：`{contract['revision']['candidate_iteration']}`；被冻结的 reviewed unsigned 语义基线 `{contract['revision']['supersedes_candidate_commit']}` 仅作为历史 unsigned 对象，不单独构成最终权威；metadata-only freeze 不改变其语义投影。")
    w()
    w(f"冻结 v1 raw SHA-256（不可变 Git blob/LF archive 原始字节）：`{contract['v1_preservation_and_mapping']['v1_sha256']}`；Windows CRLF 工作树的 `{contract['v1_preservation_and_mapping']['worktree_crlf_auxiliary_sha256']}` 仅为辅助观察，不是权威或门禁。v1 与历史证据不继承 PASS。")
    w()

    w("## 权威冻结身份、Owner 决定与实现门")
    w()
    w(f"- 修订元数据：`{compact(contract['revision'])}`。")
    w(f"- Owner 决定：`{compact(review['owner_decision'])}`。")
    w(f"- 历史架构师方向：`{compact(review['architect_direction'])}`。")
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

    w("## 治理、QA 与执行冻结边界")
    w()
    for key, value in contract["governance_boundaries"].items():
        w(f"- `{key}`：{value if isinstance(value, str) else compact(value)}")
    w()

    return "\n".join(out).rstrip("\n") + "\n"


def render_review(contract: dict[str, Any]) -> str:
    out: list[str] = []

    def w(line: str = "") -> None:
        out.append(line)

    w("# AdbFlow v2.1 Option1 device_ref 权威冻结与架构师签发报告")
    w()
    w(f"权威契约：`{contract['contract_id']}`；schema：`{contract['schema_version']}`；状态：`{contract['status']}`。架构师已批准 metadata-only freeze；独立 QA 最终签核仍待定，产品 PASS、发布、最终 G1/G2、认证与真机权限均未声明。")
    w()
    review = contract["candidate_review"]
    w(f"父提交 `{contract['revision']['parent_authority_commit']}` 的 90c v2.0 仅作历史证据保留；Owner Item132 批准 Option1 公开/内部身份治理加严。架构师于 2026-12-30 对 reviewed unsigned candidate `{review['architect_signoff']['reviewed_candidate_commit']}` 给出 APPROVED_FOR_FREEZE / 语义签发批准（projection `{review['architect_signoff']['semantic_projection_sha256']}`，counts 14/46/230/142）；独立 QA 对同一 unsigned 静态内容接受并解除静态 HOLD（QA HEAD `{review['independent_qa_static_review']['qa_branch_head']}`），但正式 independent_qa_signoff 仍为 PENDING_NOT_SIGNED。合同技术复核不等同产品、运行时或真机签核。")
    w("被冻结的 9ef7 语义基线已保留 QA-FFA-04 全部 1-6 位分数秒拒绝、精确微秒排序、QA-FFA-05 跨记录 instant 等价与 QA-FFA-06 边界溢出受控拒绝，以及 QA-FFA-01/02/03、HOLD-1/HOLD-2、QA-B077-01 至 QA-B077-08、F1/F4、真实 90c fixture、H1/H2 与 QA-84D-03 静态边界；本次 commit 仅追加 freeze 元数据与生成状态文本，不修改任何语义、schema 语义或测试向量。")
    w()
    w("## M7 精确变更与 90c 不变语义")
    w()
    w("- **版本身份**：契约 ID 改为 `adbflow-phase1-v2-hardened-r1`，schema 改为 `2.1`，所有新持久记录用 contract ID r1 / schema 2.1；90c 未被改写，只作为历史父提交。")
    w("- **内部边界**：`canonical_device_key` 仍是 `SHA-256(ASCII(\"adbflow.lock.v1:usb:\") || raw serial UTF-8)` 64 小写 hex，只进 ACL 保护内部锁、epoch/auth、locator 与 legacy quarantine；不进入 CLI、信封、日志、证据、pending、history、audit、original_pending 或 operation_data。")
    w("- **安装密钥**：r1 规定唯一 `auth/authority-map.key`，恰 32 CSPRNG bytes；冻结 7939 runtime 尚无该键，须由授权 M7 实现/整合或可信安装升级 provenance 提供；不得以审批键替代或把现存任意 K 盲 hash 追认。仅在真正 virgin 的 canonical/provisioning 锁内 ACL-first 恢复事务创建 K+commitment；任何缺/坏/错长/链接/错误或不完整状态 fail-closed，绝不覆盖或回退。")
    w("- **commitment**：ACL 内部 sidecar `auth/authority-map.commitment.json` 保存全宽 `HMAC-SHA-256(K_install, ASCII(\"adbflow.install.key_commitment.v1\") || 0x00)` 64 lowercase hex，恒定时间验证；不用于 derivation，不进入任何公开面；错误 exact32 K、错 pair、错误恢复与 pre-r1 无来源升级拒绝。")
    w("- **公开 device_ref**：完整 64 小写 hex 的 `HMAC-SHA-256(K_install, ASCII(\"adbflow.install.device_ref.v1\") || 0x00 || canonical_ascii)`；与 10-hex alias、16-hex mask、进程临时 key、无盐 digest 域分离，不可截短冒充。")
    w("- **记录投影**：pending、envelope、authorization、intent.list、intent.dispose audit、original_pending 与历史投影统一使用 device_ref；r1 audit digest 改名 `original_pending_sha256` 并固定 exact canonical UTF-8 JSON snapshot 定义。")
    w("- **凭据旁路关闭**：公开 migrated provenance 仅含版本/trust/derivation/opaque `migration_fact_id`，不含 raw-record SHA/长度/内部路径；legacy 公共 receipt 仅含 opaque `archive_fact_id` 与安全事实；raw digest 只在 ACL manifest/journal/locator，不形成离线 oracle。")
    w("- **公开 auth display**：auth.register/list/revoke/approve-open 的 alias 仅 `device-[0-9a-f]{10}`、masked 仅 `[REDACTED_HMAC_<16hex>]`；这是待改 runtime 要求，冻结无盐/MAP 显示不满足，inventory discovery 另界。")
    w("- **locator/迁移**：r1 与 key-independent legacy locator、tombstone、exact pending byte digest、原子 pending+locator 更新/清理、epoch/null 封闭规则、错误即 INTERNAL 且不自动修；legacy active 迁移仅显式 state-root owner/授权 QA harness 操作者经 ACL journal/备份验证执行，不混入 14 普通操作，任何读/list/startup/write 不触发。")
    w("- **H1 公开摘要旁路彻底关闭**：policy/projection/read 文案也明确公开 receipt/export 只含 opaque fact ID 与 safe facts；raw-record SHA/长度/raw/manifest 路径仅 ACL manifest/journal/locator，公开文档与 schema 均不携带。")
    w("- **H2 opaque fact ID**：migration_fact_id 与 archive_fact_id 必须由 OS CSPRNG 在锁内新采样 UUIDv4，禁止从 raw/canonical/K/device_ref/时间/计数派生；ACL fact index create-if-absent，碰撞最多8次后 fail-closed；migration ID 在 pending/locator/manifest/journal 全等，archive ID 在 receipt 两副本/manifest/journal/tombstone 全等。")
    w("- **H3 升级/备份 proof**：closed pre_r1 upgrade proof 绑定 K SHA、canonical/ref、现有 keyed alias/mask、issuer/actor/root/authorization、source 信任策略、verified_at/not_after/single-use；migration backup evidence 绑定可信 backup source、subject raw bytes、QA task、验证工具/结果/时效与 single-use，并进入 authorization/journal。")
    w("- **H4 journal pin**：migration journal 提交前钉住 manifest 精确字节 length/SHA、pending/locator V1 bytes、verified backup evidence ID/bytes/status/not_after；recovery 全部重算，不能接受重写后自洽的 manifest，明确 disk-full/rename/active slot 歧义与不双重迁移。")
    w("- **M1 tombstone 精确语义**：R1 tombstone 必须非null device_ref、archive_fact_id=null；legacy tombstone 必须 device_ref=null、archive_fact_id非null且 history 只 legacy receipt；history/last pending 固定命名 V1 字节流与 length/SHA，same-journal cleanup 钉住 locator/tombstone/history 并幂等恢复。")
    w("- **QA-84D-02 key-free bootstrap**：受保护显式入口仅由 state-root owner/任务绑定 QA operator 从真实无 K、无 locator、无 quarantine 的 90c active pending 按 stored UUID+确认启动；ACL 内部安全唯一枚举/路径检查后，持久 raw/manifest/locator/receipt/tombstone/journal 并验证字节 pin 才清 active；普通入口发现缺 locator 不自动修，K 有效时禁 bootstrap 只走授权迁移，同 actor 显式幂等恢复/回滚。")
    w("- **QA-84D-03 runtime 强制门**：schema/正则只约束形状，不能证明 trusted keyed HMAC 来源；下一授权 runtime 与 fake-root QA 必须验正确 per-install HMAC 域和受保护 provenance，MAP/generic placeholder 只能 device_ref=null 的 untrusted inventory discovery，placeholder+非null ref 或 keyed-looking shape 不得获 trust、进 arm/Popen/write 或持久化。")
    w("- **F1 信任锚/时间/消费与 closed-schema 前置**：每个 standalone 与 integrated authorization、proof、backup evidence、consumption 和 provisioning/bootstrap 主入口在任何成功摘要/授权转移/expected artifact/清 active 前，必须强制完整 closed JSON Schema（required、additionalProperties=false、type/pattern/enum/const/条件）；额外字段、缺字段、malformed RFC3339、错 epoch pair 或时间顺序直接 fail-closed。配置 registry 独立于对象自报 digest；oracle 按 expected registry+role+actor/source/QA task 比全部 anchor，且严格校验 expected actor/root/auth token。consume-once record 绑定 exact raw hash/journal/operation/consumed_at，回滚不释放。")
    w("- **F2 exact raw/relationships/recovery**：每个 migration/cleanup/bootstrap/provisioning 提交版 journal 另带 closed immutable committed_journal_pin，pin 完整 64hex 原始 SHA256、原始长度、journal ID/kind/phase；provisioning key recovery 以及 migration/cleanup/bootstrap recovery 都接受 supplied committed raw bytes，直接验长度/SHA、解析相等、canonical V1 字节与 closed schema，不能由 mutated dict 重序列化或协调 re-pin 自证。迁移恢复逐项绑定 locator→pending、manifest→原 legacy、journal→evidence ID/status/verified_at/not_after/anchors/consumption、K→device_ref 及所有输出；错误/缺失/stale pin、重复或事实丢失在成功摘要与 settled 返回前 fail-closed。")
    w("- **F3 真实 90c runtime v1 状态机**：正例从冻结 90c IntentStore.arm + state.atomic_json 可复现的六字段 schema 1.0 compact ASCII sorted JSON+LF 255-byte fixture（SHA256 f7ec945e…6aed4f）开始，逐项校验权威 intents/<64hex>.json、全局 UUID 唯一性、文件名/canonical/raw bytes；十四字段 schema 2.0 仅作为独立标注的 dev contract fixture（pretty 696/75bdcad3… 不是 runtime artifact，compact 607/60442633…仅走 dev migration），绝不冒充实际 90c 输出。run/resume 六阶段保持 raw-first：原 raw 与 journal raw/pin 先于 manifest/locator/receipt/tombstone，active-clear 最后；resume 先验 supplied committed raw/pin、closed schema、已知且匹配的 fault 标签、完整前期输出与 actor/evidence，再允许转移，禁止先伪造阶段后补输出、未知 fault 静默忽略或自证 canonical 重写。")
    w("- **F4 cleanup schema 穷举**：LOCATOR_CLEANUP/R1、LOCATOR_CLEANUP/LEGACY、KEY_FREE_BOOTSTRAP/LEGACY 三分支分别关闭 phase enum 与 manifest/bootstrap required-null 组合；普通 legacy cleanup 不得使用 bootstrap-only phase 或 nullable manifest/raw pins。")
    w("- **HOLD-2 cleanup rollback 输出矩阵**：integrated oracle 与 presence helper 共用同一 phase→output 表；ROLLBACK_REQUIRED 仅接受 history/tombstone=(0,0)、(1,0)、(1,1)，明确拒绝 tombstone-only (0,1)、负值、bool、>1 与重复输出；HISTORY_WRITTEN=(1,0)、LOCATOR_TOMBSTONE_COMMITTED=(1,1)、CLEARED=(1,1) 且 no active、ROLLED_BACK=(0,0) 且完整旧 active。")
    w("- **QA-FFA-02 nullable numeric 语义**：共享 schema checker 的 minimum/maximum/exclusiveMinimum/exclusiveMaximum/multipleOf 仅应用于数值 JSON instance（排除 bool/null）；null 只受 nullable type 与条件分支约束，因此 UNINITIALIZED_VERIFIED + epoch_pin=null 通过 schema、epoch/time oracle 与 integrated provisioning，PINNED + null、负数、bool、非整数 1.0、字符串及 epoch/phase 错配全部 fail-closed 且零状态变化。")
    w("- **递归数组 items 与全 registry 锚校验**：schema checker 递归校验所有 array items（含嵌套数组/对象及全部适用关键词）；oracle_anchor_lookup 在返回所选 digest 前验证 registry 完整 closed schema 与每个 sibling 条目，任何 extra/缺 required、非法 UUID/kind、零 binding digest、非法 active window 或重复 anchor_id 都在 authorization、consumption、proof/evidence、provisioning、migration、cleanup 与 bootstrap 之前拒绝，active 与可恢复状态不变。")
    w("- **fresh consumption subject_raw 必填**：oracle_trust_consumption 移除 subject_raw 默认跳过；新消费必须先提供 exact bytes 并核对 length/SHA 后返回 NEW_SUBJECT_CONSUMED，省略/None/错字节均拒。仅同 journal 既有 closed consumption 的精确幂等重放可在 schema、immutable pins 与授权关系全部通过后安全传 None，跨 journal/回滚重放仍拒。")
    w("- **RFC3339 1-6 位分数秒精确时间口径**：接受 Z/z 或合法显式数字 offset；小数秒仅允许 1-6 位，无小数秒表示零微秒，7 位及以上直接拒绝且绝不截断。parser、trust_time_policy.pattern、contract/schema 全部 date-time 字段 pattern、生成文档、renderer、validator 与测试统一；所有 verified_at/consumed_at/not_after/now/anchor window/journal created_at/updated_at 比较都使用解析后的精确微秒 UTC instant。测试覆盖 .000001Z < .000009Z 实际排序、consumed-before-verified 拒绝、合法 reverse/order 接受、verified_at/not_after 等号边界、offset 等价归一、7/9 位小数秒拒绝、非法日期/时间/时区拒绝及失败零状态变化。")
    w("- **QA-FFA-05 跨记录 instant 等价与 QA-FFA-06 边界溢出**：provisioning journal↔proof consumption、migration journal↔backup evidence/consumption、迁移事实复制到 pending 的 created_at/updated_at、legacy receipt facts、R1 cleanup audit original_pending 与 bootstrap journal 恢复，均在 raw bytes/SHA 与 closed schema 先验后解析为 UTC 微秒 instant 比较；Z/z/+08:00/-05:00 等价正例接受，1 微秒差拒绝，offset 改写但 pin 不变拒绝，raw 保留原始 timestamp 字节不归一化存储。UTC 归一化范围冻结为 [0001-01-01T00:00:00Z, 9999-12-31T23:59:59.999999Z]，pattern 限制年份 0001-9999，边界正例接受，跨年溢出在 parser/schema/trust-time/provisioning integrated 中受控拒绝且输入零变化。")
    w("- **保留 90c 语义**：" + "；".join(review["preserved_90c_semantics"]) + "。")
    w("- **明确未做**：本提交只改契约/schema/生成文档/渲染与验证工具；生产 runtime、官方 tests、认证、QA、v1、历史证据、真机与其它分支未改。")
    w()
    identity = contract["device_identity_policy"]
    key = identity["installation_identity_key"]
    w("## 密钥生命周期、备份恢复与 r1 轮换边界")
    w()
    w("| 阶段 | 规则 |")
    w("|---|---|")
    w(f"| provisioning | {key['provisioning']['allowed_point']}；{key['provisioning']['lock']}；atomic create-if-absent={str(key['provisioning']['atomic_create_if_absent']).lower()} |")
    w(f"| runtime key provenance | {compact(key['key_identity_status'])}；{compact(key['authoritative_runtime_m7_preconditions'])} |")
    w(f"| commitment sidecar | {compact(key['key_commitment'])} |")
    w(f"| commitment states/journal | {compact(key['commitment_lifecycle'])} |")
    w(f"| reuse | {key['provisioning']['reuse_rule']} |")
    w(f"| existing approval key | {compact(key['existing_open_approval_key_boundary'])} |")
    w(f"| validate/fail-closed | 恰 32 bytes；缺/坏/错长/不可读/symlink/reparse fail before arm/Popen；{key['validation']['failure_reason_code']}/{key['validation']['failure_state']}/{key['validation']['failure_exit_code']}、verified=null、write=false、pending unchanged |")
    w(f"| backup/restore | {key['backup_restore']['must_restore_same_exact_key']}：恢复同一 K 以保 device_ref 连续；不一致 fail-closed；{key['backup_restore']['wrong_key_ambiguity']} |")
    w(f"| rotation | r1 不支持，自动/原地替换/静默重建均禁止；{key['rotation']['future_revision_requirement']} |")
    w(f"| pure-local dispose | {key['validation']['local_dispose_exception']} |")
    w()
    w(f"测试向量：`{compact(identity['runtime_and_oracle_requirements']['conformance_vector'])}`。验证工具重算 canonical、HMAC 域、完整长度、同安装稳定与跨安装独立。")
    w()
    w("## Legacy 2.0 版本化处理")
    w()
    legacy = contract["legacy_2_0_migration_policy"]
    w("实际冻结 90c runtime 只写六字段 `schema_version=1.0`（schema_version/canonical_device_key/operation/intent_id/phase/created_at）并通过 compact ASCII sorted JSON+LF 持久化；该版本进入真实 bootstrap 与显式授权 migration。迁移保留六字段事实，缺失字段只按冻结策略以 NULL/NONE/显式 absence sentinel 表示且标为 untrusted，不伪造 original_device、verified 或 transition。十四字段 `schema_version=2.0` 是独立 dev contract fixture，仅按显式 versioned migration 条件处理，其 pretty bytes 或 compact 重编码均不冒充实际 90c runtime 输出。")
    w()
    w("不可变旧 history/audit 不原地重写，不从新 CLI/envelope 输出 canonical；旧 `original_pending_canonical_sha256` 仅留在旧版本内部证据，r1 disposition 新建带 `original_pending_sha256` 的独立审计。")
    w("缺 K 的未迁移 2.0 pending 可用 key-independent 内部 legacy locator 按已存 UUID+确认纯本地处置：不造 device_ref、不写 r1 audit、不提升显示，产出 canonical-free `legacy_local_disposition_receipt`，并在 ACL 内部保存原字节/manifest 与安全事实。")
    w()
    w("| 状态 | 迁移/处理 | 输出与禁止 |")
    w("|---|---|---|")
    for row in legacy["migration_state_transition_table"]:
        w(f"| `{row['state']}` | {'; '.join(row['atomic_actions'])} | {row['output']}；forbidden=`{compact(row.get('forbidden_next', []))}` |")
    w()
    w("## QA 接受/拒绝矩阵")
    w()
    oracle = identity["runtime_and_oracle_requirements"]
    w("| 类别 | case | 期望 |")
    w("|---|---|---|")
    for case in oracle["acceptance_cases"]:
        w(f"| ACCEPT | `{case['id']}` | `{case['expected']}` |")
    for case in oracle["reject_cases"]:
        w(f"| REJECT | `{case['id']}` | `{case['expected']}` |")
    w()
    w("## 权威 freeze 记录、独立 QA 待签与未来门禁")
    w()
    for item in review["remaining_signoff_questions"]:
        w(f"- {item}")
    w("- 本 metadata-only freeze commit 已提交；仍待架构对精确 freeze commit 做哈希/范围核验，之后才可启动 M7 runtime/隔离集成。独立 QA 最终签核、产品 PASS、最终 G1/G2、认证、API37 与真机执行保持 pending/frozen。")
    w()
    w("## 可复现生成、校验与损坏注入")
    w()
    w("```powershell")
    w("py tools\\render_contract_v2_doc.py")
    w("py tools\\render_contract_v2_doc.py --check")
    w("py tools\\validate_contract_v2.py")
    w("py tools\\validate_contract_v2.py --self-test")
    w("```")
    w()
    w("验证器严格 JSON 解析并拒绝重复键，重算 HMAC/canonical 测试向量，检查候选身份、schema/contract 一致性、230 出口/46 reason/142 v1 映射、device_ref 公式/域/长度、公开字段禁 canonical、密钥生命周期、legacy 版本隔离/迁移事实保留/audit digest、Option A、M2/B3/SSID 与生成文档漂移。`--self-test` 先验证未损坏 canonical LF baseline，再保留原 23 类注入并增加 Option1/legacy/runtime-oracle 负例；每项必须命中具体目标断言。实际命令、rc、计数、耗时与最终提交由交付回报记录，不在候选文件内预填测试通过。")
    w()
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
