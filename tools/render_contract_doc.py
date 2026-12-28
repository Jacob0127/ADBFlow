from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
c = json.loads((ROOT / "src/adbflow/contract_v1.json").read_text(encoding="utf-8"))
out: list[str] = []


def w(value: str = "") -> None:
    out.append(value)


w("# AdbFlow v1 唯一封闭契约（可读索引）")
w()
w("> 机器权威来源：[contract_v1.json](../../src/adbflow/contract_v1.json)。本文由该文件渲染，差异以 JSON 为准。")
w()
w(f"契约标识：`{c['contract_id']}`；schema：`{c['schema_version']}`。")
w()
w("## CLI 唯一写法与 JSON operation")
w()
w("| CLI | JSON operation | mode | 每命令独立 options |")
w("|---|---|---|---|")
for op, spec in c["operations"].items():
    opts = ", ".join(f"{name}{'*' if value['required'] else ''}:{value['type']}" for name, value in spec["options"].items()) or "—"
    w(f"| `{ ' '.join(spec['cli']) }` | `{op}` | {', '.join(spec['modes'])} | {opts} |")
w()
w("`*` 表示必填。命令、option、mode 和值只按本表与 `option_types` 解析；不存在点号 CLI、别名、`--option=value`、位置参数、重复或空值。唯一用户可选模式是 `wifi connect --mode dry_run|apply`，默认 dry_run。`invalid_request` 只作为全局解析拒绝 envelope 的哨兵，不是可执行命令或模式。")
w()
w("## 封闭选项类型")
w()
for name, spec in c["option_types"].items():
    w(f"- `{name}`：`{json.dumps(spec, ensure_ascii=False, separators=(',', ':'))}`")
w()
w("- `ssid-stdin`、`confirm-local-disposition` 是无值开关，只能出现选项名一次；跟一个值即 INVALID_REQUEST。")
w("- `human-report` 在每个 operation 下独立绑定：wifi.manual 缺省 waiting，只接受 waiting/completed/cancelled/abnormal；google.verify 必填且只接受 waiting/completed/cancelled/risk_control/wrong_account。")
w("- `actions` 是单个逗号分隔 token，禁止空白、空项和重复，至少一项；存储时按字典序排列。`purpose` 为封闭四值集合。")
w("- SSID 每次经无回显 stdin/TTY 输入内存：wifi status、开放 apply、manual completed、wifi recover 必须带开关；connect dry_run、受保护 connect apply、manual waiting/cancelled/abnormal 禁止带。")
w()
w("## SSID 零落盘边界与唯一底层例外")
w()
w("AdbFlow 自身的 CLI argv、环境、stdout/stderr、日志、JSON、状态、证据、临时文件和任何磁盘面均不得含原始 SSID。每次 invocation 至多从无回显 stdin/TTY 读取一次，只在该进程内存中用于当次比较或开放连接；不跨调用持久化、不成为 resume 输入。")
w()
w("唯一例外：无口令开放网络 `wifi.connect` + `apply` 的同次调用，只为底层结构化 ADB 子进程及远端 shell/cmd 的 `cmd wifi connect-network <ssid> open` 目标参数提供该 SSID。AdbFlow 不得复制到任何其他子进程 argv、环境、日志、结果、状态、临时文件、证据或后续调用。WPA2/WPA3 自动路径不向 adb 发送原始 SSID 或口令，仅在本人手机系统 UI 输入并明确报告后作只读关联/IP 验证。")
w()
w("机器规范：`" + json.dumps(c["ssid_handling"], ensure_ascii=False, separators=(",", ":")) + "`")
w()
w("## 五状态与退出码")
w()
w("| state | exit | ok | 语义 |")
w("|---|---:|---|---|")
meaning = {
    "PASS": "目标谓词已由可信只读观测满足；verified=true。",
    "MANUAL_REQUIRED": "仅到达安全人工检查点，不是成功或失败。",
    "BLOCKED": "外部/授权/能力阻止继续，或写入可能已派发而结果不明；OUTCOME_UNKNOWN 不重发。",
    "FAIL": "确定拒绝、失败或可信观测矛盾；不盲重试。",
    "NOT_RUN": "可证明本次未向目标派发写入，例如 PLAN_ONLY、写前取消或写前授权失效。",
}
for state, code in c["state_exit"].items():
    w(f"| `{state}` | {code} | {'true' if state == 'PASS' else 'false'} | {meaning[state]} |")
w()
w("## Envelope 字段与嵌套类型")
w()
w("顶层为封闭对象，恰有以下必需字段：")
w()
for field, desc in c["envelope_fields"].items():
    w(f"- `{field}`：{desc}")
w()
w("`device` 只能是 null 或恰为 `{alias:string, masked_serial:string, transport:'usb', model:string|null, identity_verified:boolean}`。`error` 仅在 BLOCKED/FAIL 非 null，恰为 `{code,sanitized_message}`，code 等于 reason_code，message 等于下表固定模板；其余状态为 null。")
w()
w("`write_dispatched` 只在本次把状态变更请求交给 ADB 时为 true；`observed_transition` 只在同次调用可信前后只读观测证明状态变化时为 true。旧的 `changed` 已删除。`wifi.recover` 或已有 pending 的 connect 只归档本地 intent 时二者均保持 false。")
w()
w("`manual_action` 为 null 或逐字等于 `manual_actions[operation]`。Wi-Fi checkpoint=`PHONE_WIFI_SETTINGS`，ref=`docs/phase1/human-in-loop.md#wifi-protected`；Google checkpoint=`GOOGLE_ADD_ACCOUNT`，ref=`docs/phase1/human-in-loop.md#google`；resume 为表中的固定模板。")
w()
w("`next.action` 只能属于只读 operation 集合：" + "、".join(f"`{a}`" for a in c["next_action_allowed_operations"]) + "；`automatic` 恒为 false。")
w()
w("`observations` 仅允许本工具声明的布尔、非负整数或不透明 alias：" + "、".join(f"`{k}`" for k in c["observation_contract"]["allowed_keys"]) + "；禁止：" + "、".join(c["observation_contract"]["forbidden"]) + "。")
w()
w("### 封闭 data 子 schema")
w()
w("`data` 根对象的键只能来自 `items/packages/authorizations/intents`；缺席键省略，禁止 null；每命令允许字段见 `operation_data`，只有标记 `empty_allowed=true` 的数组才可为空。")
w()
for name, shape in c["data_shapes"].items():
    w(f"- `{name}`：`{json.dumps(shape, ensure_ascii=False, separators=(',', ':'))}`")
w()
for op, fields in c["operation_data"].items():
    w(f"- `{op}`：`{json.dumps(fields, ensure_ascii=False, separators=(',', ':'))}`")
w()
w("## 全局解析拒绝")
w()
w(f"全局解析原因：`{json.dumps(c['global_parse_reason'], ensure_ascii=False, separators=(',', ':'))}`。未知/别名命令、未知字段、错类型、错绑定 human-report、缺必填、重复/空值、位置值和凭据入口均在任何 ADB、锁或状态调用前返回以下唯一模板：")
w()
w("`" + json.dumps(c["parse_rejection_envelope"], ensure_ascii=False, separators=(",", ":")) + "`")
w()
w("其中 request_id 每次新 UUID，observed_at 来自注入 Clock。`INVALID_REQUEST` 不作为任何 executable operation 白名单原因。")
w()
w("## 完整 reason_code 表")
w()
w("| reason_code | state/exit | 固定模板 | 仅允许于 operations |")
w("|---|---|---|---|")
for reason, spec in c["reasons"].items():
    allowed = [op for op in c["operations"] if reason in c["operations_reasons"][op]]
    w(f"| `{reason}` | {spec['state']}/{c['state_exit'][spec['state']]} | {spec['message']} | {', '.join(f'`{x}`' for x in allowed) or '—（仅在全局解析拒绝）'} |")
w()
w("没有故意不可达的保留原因；旧 `UNSUPPORTED_SCOPE` 与 `AUTH_REJECTED` 已从 v1 删除，避免把未知口令归因或泛化范围拒绝伪装成实际结果。")
w()
w("## 人工报告的确定转移")
w()
w("| wifi.manual human-report | state/reason | target probe | ssid-stdin |")
w("|---|---|---|---|")
for report, spec in c["wifi_manual_report_transitions"].items():
    w(f"| `{report}` | `{spec['state']}/{spec['reason_code']}` | {spec['target_probe']} | {spec['ssid_stdin']} |")
w()
w("completed 仅允许可信只读证实关联+IP；read-only timeout/不可观测/权限/传输/身份/授权/组合阻止仍按固定 BLOCKED 原因；可信观测不满足为 FAIL VERIFICATION_MISMATCH。waiting/cancelled/abnormal 零目标探测。")
w()
w("Google：waiting → `MANUAL_REQUIRED/GOOGLE_HUMAN_REPORT_WAITING`；cancelled → `NOT_RUN/HUMAN_REPORT_CANCELLED`；risk_control → `BLOCKED/GOOGLE_RISK_CONTROL`；wrong_account → `FAIL/WRONG_ACCOUNT`，全部零探测。completed 只做新的账号类型计数观测，不使用跨调用基线，不报告工具新增账号。")
w()
w("## 无秘密待恢复意图与本地状态写")
w()
w("Pending intent 字段恰为：" + "、".join(f"`{k}`" for k in c["data_shapes"]["pending_intent"]["required"]) + "；schema 见 `data_shapes.pending_intent`，禁止字段：" + "、".join(c["pending_intent_schema"]["forbidden_fields"]) + "。")
w()
for op, writes in c["local_state_writes"].items():
    value = json.dumps(writes, ensure_ascii=False, separators=(",", ":"))
    w(f"- `{op}`：`{value}`")
w()
w("取锁时 OS 创建并持有 lock 文件，不计作语义状态写。`wifi.recover` 是只读目标操作，但可信证明 pending 已满足时可在本地原子归档到 `intent-history/<intent-id>.verified.json`；返回 PASS `INTENT_VERIFIED_SATISFIED`，verified=true，write_dispatched=false，observed_transition=false。`wifi.connect apply` 发现既有 pending 时不再 arm/派发；可信满足则同样自动归档并返回该 PASS，否则返回 BLOCKED PENDING_INTENT（不可观测则 VERIFY_UNAVAILABLE）并原样保留。`intent.dispose` 持锁后归档 operator-disposed，不发目标写。")
w()
w("## 确定转移")
w()
for rule in c["transition_rules"]:
    w(f"- {rule}")
w()
for key, value in c["dispatch_rules"].items():
    w(f"- `{key}`：{value}")
w()
w("取消穷举：写前取消 → `NOT_RUN/40 USER_CANCELLED` 且归档 aborted intent；transport 明确未启动 → `NOT_RUN/40 WRITE_NOT_DISPATCHED`；一旦 initiated=true 后取消、强杀、超时、断连、输出上限或歧义 → 保留 pending intent 并 `BLOCKED/20 OUTCOME_UNKNOWN`，只有同次可信终态已满足才可 PASS。客户端被杀无产品退出码。")
w()
w("`inventory` 成功观察为 PASS INVENTORY_OBSERVED。`check` 只有在授权身份一致且 API/OEM 命中冻结认证矩阵时才可 PASS DEVICE_BASELINE_VERIFIED；本发布认证矩阵为空，真实组合必须 BLOCKED UNVERIFIED_COMBO。")

(ROOT / "docs/phase1/contract-v1.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
