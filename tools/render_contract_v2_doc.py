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

    w("# AdbFlow v2 hardened 权威冻结契约（生成式可读索引）")
    w()
    w("> 机器唯一权威：[contract_v2.json](../../src/adbflow/contract_v2.json)。结构性 companion：[contract_v2.schema.json](../../src/adbflow/contract_v2.schema.json)。本文由 `tools/render_contract_v2_doc.py` 从契约 JSON 生成；如有差异，以 JSON 为准。")
    w()
    w(f"契约标识：`{contract['contract_id']}`；schema：`{contract['schema_version']}`；状态：`{contract['status']}`。")
    w()
    w(f"架构师已于 2026-12-28 签核候选 `6b42175667af180b807325bc9966b387db714469` 的 v2 语义，并对修正 freeze commit 作出 `{contract['architect_signoff']['release_confirmation']['status']}`；Owner Item105 与该项 architect release confirmation 共同允许启动生产实现。独立 QA 仍为 `{contract['not_covered']['independent_qa_signoff']['status']}`，本文件不冒充 QA 已签或产品 PASS，也不授权真机写入、真机登录、正例验证、认证、API37 生产或认证矩阵扩展。")
    w()
    w(f"冻结 v1 权威 raw SHA-256（不可变 Git blob/LF archive 原始字节）：`{contract['v1_preservation_and_mapping']['v1_sha256']}`；Windows CRLF 工作树的 `{contract['v1_preservation_and_mapping']['worktree_crlf_auxiliary_sha256']}` 仅为辅助观察，不是权威或门禁。开发基线 H0=`{contract['architect_signoff']['development_baseline']['h0']}` 仅为开发基线，不是发布批准；v1 与历史 1df/证据不继承 PASS。")
    w()

    w("## 架构师签核、Owner 决定与发布门")
    w()
    signoff = contract["architect_signoff"]
    w(f"- 签核角色/日期：`{signoff['signing_authority']}` / `{signoff['signoff_date']}`；来源候选：`{signoff['reviewed_candidate_commit']}`。")
    w(f"- Owner 决定：`{compact(signoff['owner_decision'])}`。")
    w(f"- 签核计数：`{compact(signoff['approved_counts'])}`。")
    w("- 已签核语义：")
    for item in signoff["approved_semantics"]:
        w(f"  - {item}")
    w(f"- 开发基线：`{compact(signoff['development_baseline'])}`。")
    w(f"- 架构师发布确认：`{compact(signoff['release_confirmation'])}`。")
    w(f"- 发布门：`{compact(signoff['release_gates'])}`。")
    w(f"- 被替代的 HOLD 冻结：`{compact(contract['prior_freeze_hold'])}`。")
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
    w("该 schema 不含目标绑定字段或任何新持久秘密。`armed` 只表示写前记录；`dispatched` 只表示 Popen 成功事实已持久；未知观测保持 `verified=null`，不是 `verified=false`。")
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

    w("# AdbFlow v2 hardened 契约/schema 架构师签核与冻结报告")
    w()
    w(f"冻结标识：`{contract['contract_id']}`；schema：`{contract['schema_version']}`；状态：`{contract['status']}`。")
    w()
    w(f"架构师于 `{contract['architect_signoff']['signoff_date']}` 签核候选 `{contract['architect_signoff']['reviewed_candidate_commit']}` 的语义，并对本修正 freeze commit 作出 release confirmation：`{contract['architect_signoff']['release_confirmation']['status']}`。生产实现可在 Owner 与架构师确认下启动，但独立 QA 仍为 `{contract['not_covered']['independent_qa_signoff']['status']}`，不据此宣称 QA 已签、产品 PASS 或任何真机/认证执行授权。")
    w()
    w(f"- 前冻结 `{contract['prior_freeze_hold']['commit']}`：`{contract['prior_freeze_hold']['status']}`；不得作为最终权威或生产启动依据。")
    w(f"- 正式 v1 raw LF SHA-256：`{contract['v1_preservation_and_mapping']['v1_sha256']}`；Windows CRLF 工作树辅助观察 `{contract['v1_preservation_and_mapping']['worktree_crlf_auxiliary_sha256']}` 不是门禁。")
    w()
    w("## 架构师已签核并冻结的语义")
    w()
    w("- **观察与写前安全**：POSITIVE / TRUSTED_NEGATIVE / UNKNOWN 三态和 verified true/false/null 写成逐 reason 映射；两条写前安全路径分别是两次完整 POSITIVE 的 no-op，以及两次完整 TRUSTED_NEGATIVE 且相关目标与 route/VPN/proxy/portal 各自可信 CLEAR 的可派发资格。其它样本组合零写；`observed_transition=true` 仅由同次写前可信否定与写后可信肯定双证得出。")
    w("- **Popen 边界**：写前同步持久 pending armed；Popen 成功即产生不可逆 `write_dispatched=true`，即使 dispatched fact、verified fact、archive、结果序列化或锁清理提交失败也不回滚。Popen 后任意文本 marker 默认只保留 pending、`verified=null`，没有启用的未认证例外；可信终态后才可按认证判决落 rejected/mismatch/verified。")
    w("- **Option A**：唯一分支 `OPTION_A_NO_PERSISTENT_TARGET_BINDING`；pending 和新 history 审计没有目标绑定字段或新持久秘密。只有仍存活的同次 invocation 内存关联可确认；重启、未知、其它目标满足不会自动归档/verified，未决 A 保留 `PENDING_INTENT` 且 `verified=null`，只能显式本地处置。")
    w("- **B3**：同一 canonical device lock 加持久单调 revocation epoch 覆盖 register/approve/revoke RMW、最终授权/epoch 检查、pending arm、Popen-start decision 与本地 dispose commit。revoke 在 Popen 前阻断且零写；Popen 成功后保留写事实并阻断未来写；获锁、所有权/fence、CloseHandle/释放异常均 fail-closed。状态结果先提交，锁释放独立清理。")
    w("- **M2 intent.dispose**：纯本地；不连接 ADB/transport、不读设备/凭据、不要求实时授权。offline/expired/revoked 与其它本地授权状态都仅凭必填无值 `--confirm-local-disposition` 开关处置。冻结 reason 是 `LOCAL_DISPOSITION_RECORDED`，`verified_scope=LOCAL_INTENT_METADATA`，状态 `PASS/0`、outer `verified=null`。原子归档后清 active slot，immutable history/audit 用封闭 wrapper 原样嵌套 original_pending（含原 write_dispatched/device/verified），不改历史、不复活授权、不写设备。")
    w(f"- **完整出口**：JSON `exit_catalog` 是唯一表，{len(contract['exit_catalog'])} 个组合按 14 个可执行 operation 和 `invalid_request` 哨兵逐行定义 phase、state、cancel、fault、reason、status/rc、verified/scope、write/transition 与 pending effect；Markdown 从同一 JSON 生成。`intent.dispose` 冻结白名单恰为 " + ", ".join(f"`{x}`" for x in contract['local_disposition_policy']['reason_whitelist']) + "。")
    w("- **UUID/路径**：请求、pending 与用户 intent-id 只接受规范小写 UUIDv4（固定 8-4-4-4-12 小写十六进制与版本/变体位）；根内所有路径由 opaque canonical key 或已验证记录 UUID 与固定 token 派生。拒绝绝对/分隔符/冒号/点段/后缀、symlink/junction/reparse、越根与 swap；错误不回显可控路径。")
    w("- **SSID**：open apply 继续用严格 ASCII shell-safe 校验；WPA2/WPA3 memory-only 校验以完整有效 UTF-8 内容字节 1–32 为界，仅剥至多一个终止输入行结束符，保留大小写、前后及内部普通空格，不 trim/归一化/casefold；拒绝空、超长、非法 UTF-8、NUL、剩余/嵌入 CR/LF。protected 字节绝不进入 ADB argv/env/stdin-to-ADB、日志、状态、pending/history、evidence 或 error；只有同次 open apply 的结构化 ADB/远端目标参数保留既有窄例外。")
    w()
    w("## 架构师冻结的取值与独立 QA 仍需验证的边界")
    w()
    w("| 选择 | 架构师签核值 | 独立 QA/实现后续 |")
    w("|---|---|---|")
    w("| UNKNOWN 稳定名 | `OBSERVATION_UNAVAILABLE`（替换旧 `VERIFY_UNAVAILABLE`）；timeout 保留 `READ_TIMEOUT` | 名称已冻结；实现与独立 QA 必须证明两者为 null 且不默认 false |")
    w("| 本地处置 | `LOCAL_DISPOSITION_RECORDED` / `PASS` / rc 0 / verified=null / `LOCAL_INTENT_METADATA`；归档清 active slot | 语义已冻结；QA gate 未关闭，需验证纯本地、审计完整与零泄漏 |")
    w("| 取消可达面 | " + ", ".join(f"`{x}`" for x in contract['reachability_freeze']['USER_CANCELLED']['operations']) + "，仅 Popen 前 | 九操作面已冻结；Popen 后取消必须走 OUTCOME_UNKNOWN |")
    w("| Trust-pin 可达面 | " + ", ".join(f"`{x}`" for x in contract['reachability_freeze']['PRODUCTION_ADB_UNTRUSTED']['operations']) + " | 可达面已冻结；protected apply/dry-run 不调用 ADB pin |")
    w("| API37/越界 OS | " + ", ".join(f"`{x}`" for x in contract['reachability_freeze']['UNSUPPORTED_OS']['operations']) + " | 零写、verified=null 边界已冻结；API37 生产/certification 仍禁止且未覆盖 |")
    w("| 已持久 verified 的恢复 | 旧 `INTENT_VERIFIED_SATISFIED` 仅收尾已持久 verified=true fact | 已冻结；不接受新调用/跨目标/新 target observation 的自动 verified |")
    w("| 信封扩展 | 顶层加入 `contract_id`、`pending_intent_id`；observations 加入固定 cleanup/call diagnostics | schema 2.0 扩展已冻结；实现/消费者兼容仍需独立 QA |")
    w("| v1 旧出口不携带 | " + ", ".join(f"`{x['v1_operation']}/{x['v1_reason_code']}`" for x in contract['v1_preservation_and_mapping']['operation_reason_audit'] if x['disposition'].startswith('NOT_CARRIED')) + " | 审计说明其原因；旧 reason 全局映射保留，未静默删除 |")
    w("| B3 落地证明 | 同一 OS canonical lock + persisted epoch 规则已冻结，但尚未实现/跑真实跨进程 QA | 必须在后续实现阶段用真实 OS handle 与受控交错证明线性化；QA gate 未关闭 |")
    w()
    w("## 未决、风险与明确未做")
    w()
    w("- 本次 freeze commit 只追加权威元数据、结构 schema/生成文档/验证工具更新；`src/adbflow` 生产代码、官方 `tests`、冻结 `contract_v1.json` 与历史证据未改。")
    w("- v1 的 46 个 reason 全部列入旧→新 reason/status/verified 表；v1 的 142 个 operation/reason 白名单组合全部列入逐项审计。`INTENT_DISPOSED` 显式改为 `LOCAL_DISPOSITION_RECORDED`，`VERIFY_UNAVAILABLE` 显式改为 `OBSERVATION_UNAVAILABLE`，二者均不静默删名。")
    w("- 当前认证矩阵为空，`DEVICE_BASELINE_VERIFIED` 只是未来配置可达目录行；本冻结契约不制造任何新的产品 PASS 或 API30–36 认证资格，API37 仍严格禁止生产/认证。")
    w("- Post-Popen 文本 marker 零例外已由架构师冻结；表只允许可信终态否定与独立 authenticated command-bound receipt 同时成立时归档，未来窄例外门仍关闭。")
    w("- M2 的 recoverable atomic journal/root-safe primitive、B3 stale-generation/fence、epoch 持久布局、storage ACL/fsync/CloseHandle 适配、SSID raw-byte 输入与 parser 三态改造均需批准后在新实现分支完成，并由独立 QA 用真实进程/故障注入重验。")
    w("- 组合表表达的是已签核待实现的行为契约，不是任何现有 H0 已通过；历史 v1 G1/G2 与 1df 不晋升为 v2 证据。")
    w("- 架构师已签核语义并对修正 freeze commit 作出 release confirmation；Owner 与架构师确认允许启动生产实现。独立 QA 仍为 PENDING_NOT_SIGNED，P1/BL03-05/NOT_COVERED、真机写/登录/正例与认证门均未关闭。")
    w()
    w("## 可复现生成与离线校验")
    w()
    w("```powershell")
    w("py tools\\render_contract_v2_doc.py")
    w("py tools\\render_contract_v2_doc.py --check")
    w("py tools\\validate_contract_v2.py --self-test")
    w("```")
    w()
    w("验证器严格重载 JSON 并拒绝重复对象键；逐行检查 operation/phase/axis/reason/status/rc/scope/verified/write/transition/pending 唯一性、枚举与矛盾，交叉核对 canonical LF archive 的 v1 raw SHA-256、142 个旧组合、生成 Markdown 漂移、结构 schema 与契约枚举、SSID/B3/M2 门禁；`--self-test` 先让未损坏 canonical LF baseline 通过，再逐个注入 23 种损坏并核对各自目标断言的具体失败消息；Windows CRLF 工作树只记为辅助观察。")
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
