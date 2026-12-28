# AdbFlow v1 唯一封闭契约（可读索引）

> 机器权威来源：[contract_v1.json](../../src/adbflow/contract_v1.json)。本文由该文件渲染，任何差异以 JSON 为准；阶段 1 实现不得增加别名命令、模式、原因码或 envelope 字段。

契约标识：`adbflow-phase1-v1-closed`；schema：`1.0`。

## CLI 子命令与 JSON operation（一对一）

| CLI 唯一写法 | JSON `operation` | 允许 mode | 必填选项 | 可选选项 |
|---|---|---|---|---|
| `inventory` | `inventory` | read_only | — | — |
| `check` | `check` | read_only | serial | lock-wait-ms |
| `wifi status` | `wifi.status` | read_only | serial, ssid-stdin | lock-wait-ms |
| `wifi connect` | `wifi.connect` | dry_run, apply | serial, security | mode, ssid-stdin, lock-wait-ms |
| `wifi manual` | `wifi.manual` | manual_report | serial, security | human-report, ssid-stdin, lock-wait-ms |
| `wifi recover` | `wifi.recover` | read_only | serial, ssid-stdin | lock-wait-ms |
| `google guide` | `google.guide` | read_only | serial | lock-wait-ms |
| `google verify` | `google.verify` | manual_report | serial, human-report | lock-wait-ms |
| `auth register` | `auth.register` | local_mutation | serial, alias, ttl-minutes, purpose, actions | — |
| `auth list` | `auth.list` | local_read_only | — | — |
| `auth revoke` | `auth.revoke` | local_mutation | serial | — |
| `auth approve-open` | `auth.approve-open` | local_mutation | serial, ssid-stdin, approval-ref | — |
| `intent list` | `intent.list` | local_read_only | — | — |
| `intent dispose` | `intent.dispose` | local_mutation | serial, intent-id, confirm-local-disposition | — |

不提供点号命令、空格/下划线别名或旧 `command` 字段。`--option=value`、位置参数、重复选项、空值和未知字段均拒绝。唯一显式模式选择器是 `wifi connect --mode dry_run|apply`，缺省为 `dry_run`。

## 模式与选项值

- mode 封闭集合：`read_only`、`dry_run`、`apply`、`manual_report`、`local_read_only`、`local_mutation`。
- `serial`：精确、区分大小写的本地 USB canonical serial，ASCII `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`；禁止空、多值、控制字符与网络 serial 形态。原始值只在运行参数和受限授权/锁映射内存中使用。
- `security`：`open`、`wpa2`、`wpa3`。
- `mode`：`dry_run`、`apply`。
- `human-report`：`waiting`、`completed`、`cancelled`、`abnormal`。
- `google-human-report`：`waiting`、`completed`、`cancelled`、`risk_control`、`wrong_account`。
- `actions`：`check`、`wifi_status`、`wifi_open_apply`、`wifi_protected_verify`、`wifi_recover`、`google_guide`、`google_verify`。
- `ttl-minutes`：整数 1–480；`lock-wait-ms`：整数 0–5000；`intent-id`：小写 UUID。
- `ssid-stdin`：无值开关。每次 invocation 至多从无回显 stdin/TTY 读取一行作为内存 SSID；不写入 argv、日志、文件、JSON 或证据。dry-run 不读 stdin。`wifi status`、开放 apply、人工 completed 与 `wifi recover` 必须提供；取消/异常报告、WPA2/WPA3 apply 拒绝与 Google 命令禁止附带。
- 不存在 `--password`、`--passphrase`、`--otp`、`--token`、`--cookie`、账号或任意凭据入口；出现即 `NOT_RUN/40 INVALID_REQUEST`。

## 五状态与退出码

| state | exit | ok | 语义 |
|---|---:|---|---|
| `PASS` | 0 | true | 本次谓词由可信只读事实证明；`verified=true`。 |
| `MANUAL_REQUIRED` | 10 | false | 到达安全人工检查点；不是成功或失败。 |
| `BLOCKED` | 20 | false | 外部/授权/能力禁止继续，或写已可能派发而结果不明；`OUTCOME_UNKNOWN` 禁止重发。 |
| `FAIL` | 30 | false | 确定拒绝、确定未满足或可信观测矛盾；不盲重试。 |
| `NOT_RUN` | 40 | false | 能证明本次没有向目标派发状态变更，如 PLAN_ONLY、写前取消或写前授权失效。 |

## JSON envelope：字段、类型与封闭嵌套

顶层 `additionalProperties=false`，必需字段恰为：

- `schema_version`：constant string 1.0。
- `request_id`：UUID string for this invocation。
- `operation`：one of operations keys。
- `mode`：one of modes and allowed for operation。
- `device`：null for host/local operations or object {alias:string, masked_serial:string, transport:literal usb, model:string|null, identity_verified:boolean}。
- `state`：one of PASS, MANUAL_REQUIRED, BLOCKED, FAIL, NOT_RUN。
- `ok`：boolean, true iff state is PASS。
- `write_dispatched`：boolean; true iff this invocation handed a state-changing request to ADB。
- `observed_transition`：boolean; true only when trusted before/after observations in this same invocation prove a device-state transition。
- `verified`：boolean|null; true only for PASS observation predicates; null when observations are uncertain。
- `verified_scope`：closed string: NONE, HOST_INVENTORY, DEVICE_BASELINE, ASSOCIATION_AND_USABLE_IP, ACCOUNT_PRESENCE_ONLY, AUTHORIZATION_METADATA, LOCAL_INTENT_METADATA, PLAN_ONLY。
- `reason_code`：one of reasons keys and allowed for operation/state。
- `error`：null outside BLOCKED/FAIL; otherwise {code:same reason_code, sanitized_message:fixed message from reasons}。
- `manual_action`：null or {checkpoint:string, instructions_ref:string, resume_command:string}。
- `next`：null or {action:read-only operation string, reason_code:string, automatic:literal false}。
- `observations`：object containing only declared boolean/integer/opaque-alias observation keys。
- `data`：object containing only the declared inventory, package, authorization, and intent shapes。
- `observed_at`：UTC ISO-8601 timestamp from injected clock。

`device` 为 null（主机/本地操作）或恰好 `{alias:string, masked_serial:string, transport:'usb', model:string|null, identity_verified:boolean}`。`error` 在 BLOCKED/FAIL 时恰为 `{code,sanitized_message}`，`code == reason_code`，message 只取下表固定模板；其余状态必须 null。`next.action` 只能指向只读操作，`automatic` 恒为 false。

`observations` 只允许布尔、非负整数或本工具不透明 alias；声明键为：`wifi_enabled`, `airplane_mode_on`, `proxy_active`, `vpn_active`, `portal_suspected`, `associated_target`, `has_usable_ip`, `other_network_associated`, `stable_samples`, `gms_present`, `gsf_present`, `vending_present`, `google_type_count`, `pending_intent_count`, `saved_network_count_unknown`。禁止项：raw serial, raw SSID, BSSID, MAC, IP address, account name, password, OTP, token, Cookie, raw subprocess output, raw exception text。

`data` 只允许已声明的 inventory 脱敏项、候选包存在性/安全版本、无原始 serial 的授权元数据、无秘密 intent 元数据。实现与测试都必须做顶层和嵌套白名单检查。

事实字段：`write_dispatched` 恒为 boolean，只在状态变更请求交给 ADB 时为 true；仅本地预检、计划、只读和取消前为 false。`observed_transition` 恒为 boolean，只有同一调用中可信前后只读观测证明设备状态变化时为 true；无前后基线、NOOP、未知或只读不允许为 true。旧的 `changed` 不属于 v1。

## 完整 reason_code 表

| reason_code | state/exit | 固定模板 | 允许的 operation |
|---|---|---|---|
| `INVENTORY_OBSERVED` | PASS/0 | The host inventory was observed through the pinned ADB client. | `inventory` |
| `DEVICE_BASELINE_VERIFIED` | PASS/0 | The explicitly requested device matched its authorization and a certified release combination. | `check` |
| `WIFI_ASSOCIATION_AND_IP_OBSERVED` | PASS/0 | The target SSID association and a usable IP remained stable in trusted read-only observations. | `wifi.status`, `wifi.connect`, `wifi.manual` |
| `ALREADY_SATISFIED` | PASS/0 | The target was already associated with a usable IP before any write dispatch. | `wifi.connect` |
| `GOOGLE_ACCOUNT_OBSERVED` | PASS/0 | A current Google account type count was observed after the human confirmation; no account was added by this tool. | `google.verify` |
| `AUTHORIZATION_REGISTERED` | PASS/0 | Local authorization metadata was registered for an exact currently connected USB device. | `auth.register` |
| `AUTHORIZATION_LISTED` | PASS/0 | Sanitized local authorization metadata was listed. | `auth.list` |
| `AUTHORIZATION_REVOKED` | PASS/0 | Local authorization was revoked for the exact device. | `auth.revoke` |
| `OPEN_NETWORK_APPROVED` | PASS/0 | An opaque local open-network approval was bound to the supplied target without storing its SSID. | `auth.approve-open` |
| `INTENT_VERIFIED_SATISFIED` | PASS/0 | Trusted read-only state satisfied the pending write intent; the intent may be archived. | `wifi.connect`, `wifi.recover` |
| `INTENT_DISPOSED` | PASS/0 | A pending intent was archived by an explicit local operator disposition without sending a write. | `intent.dispose` |
| `INTENT_LISTED` | PASS/0 | Pending intent metadata without secrets was listed. | `intent.list` |
| `WIFI_HUMAN_INPUT_REQUIRED` | MANUAL_REQUIRED/10 | Protected Wi-Fi remains a human phone-settings checkpoint; AdbFlow accepts no credential. | `wifi.manual` |
| `GOOGLE_HUMAN_GUIDANCE_REQUIRED` | MANUAL_REQUIRED/10 | The Google account step is a static human checkpoint; AdbFlow opened no screen and handled no credential. | `google.guide` |
| `GOOGLE_HUMAN_REPORT_WAITING` | MANUAL_REQUIRED/10 | The human reported the Google step is still in progress; no target probe followed. | `google.verify` |
| `UNVERIFIED_COMBO` | BLOCKED/20 | This API and OEM combination is not in the frozen certified release matrix. | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify` |
| `UNSUPPORTED_OS` | BLOCKED/20 | The observed API level is outside the candidate range API 30 through 36. | `check` |
| `UNSUPPORTED_SCOPE` | BLOCKED/20 | The requested capability is outside the frozen scope. | —（仅解析阶段全局拒绝） |
| `DEVICE_UNAUTHORIZED` | BLOCKED/20 | No current local authorization matches the exact device serial and requested action. | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.revoke`, `auth.approve-open`, `intent.dispose` |
| `AUTHORIZATION_EXPIRED` | BLOCKED/20 | The local authorization for the exact device is expired or revoked. | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.approve-open` |
| `PERMISSION_DENIED` | BLOCKED/20 | The device shell identity or command interface lacks a required permission. | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify` |
| `DEVICE_LOCKED` | BLOCKED/20 | Another AdbFlow process or operation owns the canonical device lock. | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify` |
| `TRANSPORT_DISCONNECTED` | BLOCKED/20 | The explicit ADB target transport is absent, offline, or disconnected. | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.register` |
| `PRODUCTION_ADB_UNTRUSTED` | BLOCKED/20 | The fixed production ADB path, file hash, or supported version did not match the frozen pin. | `inventory` |
| `READ_TIMEOUT` | BLOCKED/20 | A bounded read-only ADB observation timed out; no write was dispatched by this operation. | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.register` |
| `VERIFY_UNAVAILABLE` | BLOCKED/20 | Trusted read-only state could not be obtained from the bounded output. | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.register` |
| `STATE_CONFLICT` | BLOCKED/20 | Current Wi-Fi, VPN, proxy, portal, or human-reported state conflicts with automatic continuation. | `wifi.status`, `wifi.connect`, `wifi.manual` |
| `WIFI_DISABLED` | BLOCKED/20 | Wi-Fi is disabled; AdbFlow does not toggle it. | `wifi.status`, `wifi.connect`, `wifi.manual` |
| `GMS_UNAVAILABLE` | BLOCKED/20 | A required Google package was not observed. | `google.guide`, `google.verify` |
| `NETWORK_UNAVAILABLE` | BLOCKED/20 | A usable current network connection was not observed. | `google.guide` |
| `GOOGLE_RISK_CONTROL` | BLOCKED/20 | The human reported a challenge or risk-control condition; no probe, retry, or bypass follows. | `google.verify` |
| `CREDENTIAL_CHANNEL_UNAVAILABLE` | BLOCKED/20 | Protected Wi-Fi credentials are accepted only in the phone system UI; use wifi manual. | `wifi.connect` |
| `OUTCOME_UNKNOWN` | BLOCKED/20 | A state-change request may have reached ADB, but no trusted final state proved its outcome; automatic resend is forbidden. | `wifi.connect` |
| `IDENTITY_MISMATCH` | BLOCKED/20 | Observed API, manufacturer, model, or product identity conflicts with the authorized exact device. | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify` |
| `PENDING_INTENT` | BLOCKED/20 | An unresolved local write intent blocks new writes for this canonical device until read-only proof or explicit local disposition. | `check`, `wifi.connect`, `wifi.recover`, `google.guide` |
| `CONNECT_REJECTED` | FAIL/30 | The dispatched association request was explicitly rejected or a confirmed receipt did not achieve it. | `wifi.connect` |
| `VERIFICATION_MISMATCH` | FAIL/30 | Trusted final read-only observations conflict with the required state predicate. | `wifi.status`, `wifi.connect`, `wifi.manual` |
| `WRONG_ACCOUNT` | FAIL/30 | The human explicitly reported that the selected account was wrong; no probe followed. | `google.verify` |
| `ACCOUNT_NOT_OBSERVED` | FAIL/30 | Trusted account observation after the human completion report showed no target Google account type. | `google.verify` |
| `AUTH_REJECTED` | FAIL/30 | Authentication was explicitly and trustworthily rejected. | —（仅解析阶段全局拒绝） |
| `INTERNAL_ERROR` | FAIL/30 | AdbFlow stopped on an internal invariant or unrecoverable implementation error. | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.register`, `auth.list`, `auth.revoke`, `auth.approve-open`, `intent.list`, `intent.dispose` |
| `PLAN_ONLY` | NOT_RUN/40 | A dry-run plan was produced with zero ADB calls, zero locks, and zero state writes. | `wifi.connect` |
| `INVALID_REQUEST` | NOT_RUN/40 | The request did not match the closed command, option, type, multiplicity, or value contract. | `auth.register`, `auth.approve-open`, `intent.dispose` |
| `USER_CANCELLED` | NOT_RUN/40 | Cancellation was observed before a state-change request was handed to ADB. | `check`, `wifi.status`, `wifi.connect`, `wifi.recover`, `google.guide` |
| `WRITE_NOT_DISPATCHED` | NOT_RUN/40 | Transport evidence proves the state-change request was never handed to ADB. | `wifi.connect` |
| `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | NOT_RUN/40 | Authorization expired after read-only prechecks and before write dispatch; nothing was dispatched. | `wifi.connect` |
| `NO_PENDING_INTENT` | NOT_RUN/40 | No pending write intent exists for the canonical device. | `wifi.recover`, `intent.dispose` |
| `HUMAN_REPORT_CANCELLED` | NOT_RUN/40 | The human reported cancellation; no target probe or state change followed. | `wifi.manual`, `google.verify` |

`INVALID_REQUEST` 是所有命令解析失败时可出现的全局拒绝；合法 operation 的其余结果必须属于上表该 operation 的允许集合。状态和退出码只从 reason 的固定映射得出，二者不能独立改写。

## 待恢复意图文件（无秘密）

固定状态目录中的原子 JSON 恰含：`schema_version`、`canonical_device_key`、`operation`、`intent_id`、`phase`、`created_at`。`phase` 只允许 `armed`、`dispatched`。禁止存储：serial、SSID、password、raw output、account、cookies、tokens。

## 确定转移与派发边界

- Unknown commands, fields, modes, duplicate/empty options, positional tokens, and password-like options are rejected as NOT_RUN INVALID_REQUEST before any ADB or state call.
- Dry-run is local validation followed directly by NOT_RUN PLAN_ONLY; it never observes or locks a target.
- Read-only authorization is checked before lock. The canonical OS lock is acquired before the first target command.
- A pending intent is checked under lock before any new target write. Only trusted target satisfaction may archive it automatically; otherwise explicit local disposition is required.
- After prechecks and immediately before writing the armed intent, authorization is checked again. Expiry returns NOT_RUN AUTHORIZATION_EXPIRED_BEFORE_WRITE with zero dispatch.
- The armed intent is synchronously persisted, then exactly one mutation transport call may be made. The intent changes to dispatched once transport reports initiated=true.
- A cancelled or timed-out mutation with initiated=true, process death, or output ambiguity leaves the intent pending and returns BLOCKED OUTCOME_UNKNOWN (or PASS only if trusted final state proves satisfaction).
- A known rejection is FAIL only after trusted observation or an explicit trustworthy rejection marker. Exit zero alone is always FAIL VERIFICATION_MISMATCH when final state does not satisfy.
- Manual Wi-Fi and Google never accept credentials or page text. Human reports are enum signals; risk_control and wrong_account perform zero probes.
- Lock files are never aged out or deleted based on PID. OS handle closure releases ownership; intent files survive lock release.

派发规则：

- `dry_run`：zero target or host ADB calls, zero locks, zero writes
- `intent`：persist atomic secret-free armed intent before ADB dispatch
- `not_started`：if transport proves ADB was never handed the write: archive aborted intent and return NOT_RUN
- `cancelled_after_dispatch`：leave pending intent, return BLOCKED OUTCOME_UNKNOWN and never resend
- `confirmed_exit_zero`：never success by itself; require same-invocation trusted final observation
- `read_only_recheck`：at most one extra read attempt for a transient read-only transport failure
- `release_lock`：lock release never clears a pending intent
- `legacy_changed`：removed; replaced by write_dispatched and observed_transition

取消穷举：写前取消（ADB 从未收到写）→ `NOT_RUN/40 USER_CANCELLED`，`write_dispatched=false`，归档 aborted intent；transport 明确未启动 → `NOT_RUN/40 WRITE_NOT_DISPATCHED`；一旦 `initiated=true` 后取消、强杀、超时、断连、输出上限或结果歧义 → 保留 armed/dispatched intent 并 `BLOCKED/20 OUTCOME_UNKNOWN`，只有同次可信终态证明已满足才可 `PASS`；客户端被杀没有产品退出码，遗留意图阻止下次写入。

FAIL 只用于已确定的事实：权限/明确拒绝、exit 0 或 initiated 后可信最终观测仍不满足、错误账号或无目标账号类型。只读超时、无可信观测、传输未知、既有意图未解除均为 BLOCKED，不能猜成 FAIL。

## 每命令允许状态

- `inventory`：`PASS/0`, `BLOCKED/20`, `FAIL/30`。
- `check`：`PASS/0`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。
- `wifi.status`：`PASS/0`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。
- `wifi.connect`：`PASS/0`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。
- `wifi.manual`：`PASS/0`, `MANUAL_REQUIRED/10`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。
- `wifi.recover`：`PASS/0`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。
- `google.guide`：`MANUAL_REQUIRED/10`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。
- `google.verify`：`PASS/0`, `MANUAL_REQUIRED/10`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。
- `auth.register`：`PASS/0`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。
- `auth.list`：`PASS/0`, `FAIL/30`。
- `auth.revoke`：`PASS/0`, `BLOCKED/20`, `FAIL/30`。
- `auth.approve-open`：`PASS/0`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。
- `intent.list`：`PASS/0`, `FAIL/30`。
- `intent.dispose`：`PASS/0`, `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`。

`inventory` 观察成功是 `PASS/0 INVENTORY_OBSERVED`；`check` 只有在授权身份一致且 API/OEM 命中发布冻结认证矩阵时才可 `PASS/0 DEVICE_BASELINE_VERIFIED`。当前发布认证矩阵为空，未获 G2 认证的真实组合必须返回 `BLOCKED/20 UNVERIFIED_COMBO`。
