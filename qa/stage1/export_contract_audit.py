"""Render a complete Markdown audit appendix from the pinned machine JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .contract import STATE_EXIT, expected_operation_rows, load_frozen_contract


def render(contract: Any) -> str:
    data = contract.data
    lines = [
        "# AdbFlow 阶段 1 冻结契约机器审计附录",
        "",
        f"- 唯一机器来源：`{contract.source_path}`@`{contract.commit}`",
        f"- git blob：`{contract.git_blob}`；SHA-256：`{contract.sha256}`",
        f"- contract_id：`{data['contract_id']}`；schema：`{data['schema_version']}`",
        "- 本附录由 QA 脚本直接渲染冻结 JSON；不是产品验收结果。",
        "",
        "## 14 个 CLI→JSON operation 唯一映射",
        "",
        "| CLI（唯一拼写） | JSON operation | mode | required options | optional options | 允许 state/exit | operations_reasons |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in expected_operation_rows(contract):
        options = contract.operations[row["operation"]]["options"]
        required = ", ".join(f"`{name}`" for name, rule in options.items() if rule.get("required")) or "—"
        optional = ", ".join(f"`{name}`" for name, rule in options.items() if not rule.get("required")) or "—"
        states = ", ".join(f"`{state}/{STATE_EXIT[state]}`" for state in row["allowed_states"])
        reasons = ", ".join(f"`{item}`" for item in row["reasons"])
        modes = ", ".join(f"`{item}`" for item in row["modes"])
        lines.append(f"| `{row['cli']}` | `{row['operation']}` | {modes} | {required} | {optional} | {states} | {reasons} |")
    lines.extend([
        "", "## 46 个 reason_code：状态、固定模板、允许 operation", "",
        "| reason_code | state/exit | operation 白名单 | 固定 sanitized_message |",
        "|---|---|---|---|",
    ])
    inverse: dict[str, list[str]] = {}
    for operation, reasons in contract.operations_reasons.items():
        for reason in reasons:
            inverse.setdefault(reason, []).append(operation)
    for reason, spec in contract.reasons.items():
        state = spec["state"]
        ops = ", ".join(f"`{item}`" for item in inverse.get(reason, ())) or "—"
        message = spec["message"].replace("|", "\\|")
        lines.append(f"| `{reason}` | `{state}/{STATE_EXIT[state]}` | {ops} | {message} |")
    lines.extend([
        "", "## 全局解析拒绝", "",
        f"- `{data['global_parse_reason']['reason_code']}`；scope：{data['global_parse_reason']['scope']}；`never_reaches_operation_dispatch={str(data['global_parse_reason']['never_reaches_operation_dispatch']).lower()}`。",
        "- 精确 envelope 是 `parse_rejection_envelope`：`operation=invalid_request`, `mode=invalid_request`, `device=null`, `NOT_RUN/40`，两个事实字段均为 false，且不进入任何 operation 的 `operations_reasons`。",
        "", "## 封闭 envelope 与嵌套形状", "",
        "- 顶层必需字段：" + "、".join(f"`{name}`" for name in data["json_schema"]["required"]) + "；`additionalProperties=false`。",
        "- observations 封闭键：" + "、".join(f"`{name}`" for name in data["observation_contract"]["allowed_keys"]) + "；值仅 boolean、非负 integer 或工具不透明 alias。",
        "- data 根键：" + "、".join(f"`{name}`" for name in data["data_shapes"]["object"]["properties"]) + "；缺省字段 omitted，禁止 null。",
        "- nested shapes：" + "、".join(f"`{name}`" for name in data["data_shapes"]) + "；各 operation 的 data 键与嵌套要求完整固化在冻结 JSON 的 `operation_data/data_shapes`。",
        "- manual_action 允许 operation：" + "、".join(f"`{name}`" for name in data["manual_action_allowed_operations"]) + "；每个非空值必须逐字等于 `manual_actions[operation]`。",
        "- next.action 只读集合：" + "、".join(f"`{name}`" for name in data["next_action_allowed_operations"]) + "；`automatic=false`。",
        "", "## 确定转移与事实字段", "",
        "- `write_dispatched` 表示本次调用是否把状态变更请求交给 ADB；`observed_transition` 只表示同一调用内可信前后只读观测证明设备状态变化；旧的 `changed` 已删除。",
        "- Dry-run：本地校验后直接 `NOT_RUN/40 PLAN_ONLY`；零 ADB、零锁、零本地状态写入、不读 stdin。",
        "- 只读授权在锁前校验；锁在首个目标命令前取得；锁忙 `BLOCKED/20 DEVICE_LOCKED`。",
        "- 写前重验授权；过期且未派发为 `NOT_RUN/40 AUTHORIZATION_EXPIRED_BEFORE_WRITE`。",
        "- 原子落盘无秘密 `armed` 意图后，恰好一次写 transport；`initiated=true` 后将意图变为 `dispatched`。",
        "- 派发后取消、超时、断连、输出上限、输出歧义、进程死亡：`BLOCKED/20 OUTCOME_UNKNOWN`；锁释放但意图保留，禁止自动重发。只允许同次可信终态证明或后续只读证明后归档。",
        "- exit 0 或 initiated 后可信终态不满足：`FAIL/30 VERIFICATION_MISMATCH`；确定拒绝 `FAIL/30 CONNECT_REJECTED`。",
        "- 只读瞬时失败最多额外 1 次；权限、拒绝、歧义、已派发写失败不自动重试。",
        "- `wifi.recover` 与发现既有 pending 的 `wifi.connect` 可原子归档到 `intent-history`；二者 `write_dispatched=false`, `observed_transition=false`，恢复成功为 `PASS/0 INTENT_VERIFIED_SATISFIED`, scope=`ASSOCIATION_AND_USABLE_IP`。",
        "- Pending intent JSON 字段：" + "、".join(f"`{name}`" for name in data["pending_intent_schema"] if name != "forbidden_fields") + "；phase 仅 `armed|dispatched`。",
        "", "## 选项类型与报告枚举", "", "```json",
        json.dumps(data["option_types"], ensure_ascii=False, indent=2),
        "```", "", "wifi.manual 报告转移：", "", "```json",
        json.dumps(data["wifi_manual_report_transitions"], ensure_ascii=False, indent=2),
        "```", "", "google.verify 报告转移：", "", "```json",
        json.dumps(data["google_verify_report_transitions"], ensure_ascii=False, indent=2),
        "```", "",
        "## SSID 零表面与唯一 ADB 目标 argv 例外", "",
        "- AdbFlow 自身零原始 SSID 表面：" + "、".join(data["ssid_handling"]["own_surfaces_zero_raw_ssid"]) + "。",
        "- 输入：" + data["ssid_handling"]["input_channel"],
        "- 唯一例外：" + json.dumps(data["ssid_handling"]["unique_exception"], ensure_ascii=False),
        "- WPA2：" + data["ssid_handling"]["protected_security"]["wpa2"],
        "- WPA3：" + data["ssid_handling"]["protected_security"]["wpa3"],
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    contract = load_frozen_contract()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(contract), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
