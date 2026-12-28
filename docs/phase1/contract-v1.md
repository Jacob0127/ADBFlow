# AdbFlow v1 唯一封闭契约（可读索引）

> 机器权威来源：[contract_v1.json](../../src/adbflow/contract_v1.json)。本文由该文件渲染，差异以 JSON 为准。

契约标识：`adbflow-phase1-v1-closed`；schema：`1.0`。

## CLI 唯一写法与 JSON operation

| CLI | JSON operation | mode | 每命令独立 options |
|---|---|---|---|
| `inventory` | `inventory` | read_only | — |
| `check` | `check` | read_only | serial*:serial, lock-wait-ms:lock-wait-ms |
| `wifi status` | `wifi.status` | read_only | serial*:serial, ssid-stdin*:ssid-stdin, lock-wait-ms:lock-wait-ms |
| `wifi connect` | `wifi.connect` | dry_run, apply | serial*:serial, security*:security, mode:mode, ssid-stdin:ssid-stdin, lock-wait-ms:lock-wait-ms |
| `wifi manual` | `wifi.manual` | manual_report | serial*:serial, security*:security, human-report:wifi-human-report, ssid-stdin:ssid-stdin, lock-wait-ms:lock-wait-ms |
| `wifi recover` | `wifi.recover` | read_only | serial*:serial, ssid-stdin*:ssid-stdin, lock-wait-ms:lock-wait-ms |
| `google guide` | `google.guide` | read_only | serial*:serial, lock-wait-ms:lock-wait-ms |
| `google verify` | `google.verify` | manual_report | serial*:serial, human-report*:google-human-report, lock-wait-ms:lock-wait-ms |
| `auth register` | `auth.register` | local_mutation | serial*:serial, alias*:alias, ttl-minutes*:ttl-minutes, purpose*:purpose, actions*:actions |
| `auth list` | `auth.list` | local_read_only | — |
| `auth revoke` | `auth.revoke` | local_mutation | serial*:serial |
| `auth approve-open` | `auth.approve-open` | local_mutation | serial*:serial, ssid-stdin*:ssid-stdin, approval-ref*:approval-ref |
| `intent list` | `intent.list` | local_read_only | — |
| `intent dispose` | `intent.dispose` | local_mutation | serial*:serial, intent-id*:intent-id, confirm-local-disposition*:confirm-local-disposition |

`*` 表示必填。命令、option、mode 和值只按本表与 `option_types` 解析；不存在点号 CLI、别名、`--option=value`、位置参数、重复或空值。唯一用户可选模式是 `wifi connect --mode dry_run|apply`，默认 dry_run。`invalid_request` 只作为全局解析拒绝 envelope 的哨兵，不是可执行命令或模式。

## 封闭选项类型

- `serial`：`{"kind":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$","canonical_usb":true}`
- `alias`：`{"kind":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$"}`
- `approval-ref`：`{"kind":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$"}`
- `purpose`：`{"kind":"enum","values":["phase1-readonly","phase1-open-wifi","phase1-google-readonly","phase1-acceptance"]}`
- `ttl-minutes`：`{"kind":"integer","minimum":1,"maximum":480}`
- `lock-wait-ms`：`{"kind":"integer","minimum":0,"maximum":5000}`
- `intent-id`：`{"kind":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"}`
- `security`：`{"kind":"enum","values":["open","wpa2","wpa3"]}`
- `mode`：`{"kind":"enum","values":["dry_run","apply"]}`
- `wifi-human-report`：`{"kind":"enum","values":["waiting","completed","cancelled","abnormal"],"default":"waiting"}`
- `google-human-report`：`{"kind":"enum","values":["waiting","completed","cancelled","risk_control","wrong_account"]}`
- `actions`：`{"kind":"comma-list","values":["check","wifi_status","wifi_open_apply","wifi_protected_verify","wifi_recover","google_guide","google_verify"],"separator":",","whitespace":"forbidden","empty_item":"reject","duplicate":"reject","minimum_items":1,"stored_order":"lexicographic_unique"}`
- `ssid-stdin`：`{"kind":"valueless-switch"}`
- `confirm-local-disposition`：`{"kind":"valueless-switch"}`

- `ssid-stdin`、`confirm-local-disposition` 是无值开关，只能出现选项名一次；跟一个值即 INVALID_REQUEST。
- `human-report` 在每个 operation 下独立绑定：wifi.manual 缺省 waiting，只接受 waiting/completed/cancelled/abnormal；google.verify 必填且只接受 waiting/completed/cancelled/risk_control/wrong_account。
- `actions` 是单个逗号分隔 token，禁止空白、空项和重复，至少一项；存储时按字典序排列。`purpose` 为封闭四值集合。
- SSID 每次经无回显 stdin/TTY 输入内存：wifi status、开放 apply、manual completed、wifi recover 必须带开关；connect dry_run、受保护 connect apply、manual waiting/cancelled/abnormal 禁止带。

## SSID 零落盘边界与唯一底层例外

AdbFlow 自身的 CLI argv、环境、stdout/stderr、日志、JSON、状态、证据、临时文件和任何磁盘面均不得含原始 SSID。每次 invocation 至多从无回显 stdin/TTY 读取一次，只在该进程内存中用于当次比较或开放连接；不跨调用持久化、不成为 resume 输入。

唯一例外：无口令开放网络 `wifi.connect` + `apply` 的同次调用，只为底层结构化 ADB 子进程及远端 shell/cmd 的 `cmd wifi connect-network <ssid> open` 目标参数提供该 SSID。AdbFlow 不得复制到任何其他子进程 argv、环境、日志、结果、状态、临时文件、证据或后续调用。WPA2/WPA3 自动路径不向 adb 发送原始 SSID 或口令，仅在本人手机系统 UI 输入并明确报告后作只读关联/IP 验证。

机器规范：`{"own_surfaces_zero_raw_ssid":["cli_argv","environment","stdout","stderr","logs","json","state","evidence","temporary_files","disk"],"input_channel":"At most once per invocation from echo-free stdin or TTY; retained only in process memory for that invocation; never persisted or reused across calls.","unique_exception":{"operations":["wifi.connect"],"modes":["apply"],"security":["open"],"consumer":"Only the structured ADB subprocess argv and the remote shell/cmd target argument for cmd wifi connect-network <ssid> open may contain the raw SSID in that same invocation.","forbidden_copy":"AdbFlow must not copy that value into any other subprocess argv, environment, log, result, state, temporary file, evidence, or later invocation."},"protected_security":{"wpa2":"No raw SSID or credential is sent to adb by AdbFlow; the operator uses phone system UI and only readonly verification is performed after an explicit report.","wpa3":"Same as wpa2."}}`

## 五状态与退出码

| state | exit | ok | 语义 |
|---|---:|---|---|
| `PASS` | 0 | true | 目标谓词已由可信只读观测满足；verified=true。 |
| `MANUAL_REQUIRED` | 10 | false | 仅到达安全人工检查点，不是成功或失败。 |
| `BLOCKED` | 20 | false | 外部/授权/能力阻止继续，或写入可能已派发而结果不明；OUTCOME_UNKNOWN 不重发。 |
| `FAIL` | 30 | false | 确定拒绝、失败或可信观测矛盾；不盲重试。 |
| `NOT_RUN` | 40 | false | 可证明本次未向目标派发写入，例如 PLAN_ONLY、写前取消或写前授权失效。 |

## Envelope 字段与嵌套类型

顶层为封闭对象，恰有以下必需字段：

- `schema_version`：constant string 1.0
- `request_id`：UUID string for this invocation
- `operation`：executable operation key, or literal invalid_request only for the global parse-rejection envelope
- `mode`：executable mode allowed for operation, or literal invalid_request only for the global parse-rejection envelope
- `device`：null for host/local operations or object {alias:string, masked_serial:string, transport:literal usb, model:string|null, identity_verified:boolean}
- `state`：one of PASS, MANUAL_REQUIRED, BLOCKED, FAIL, NOT_RUN
- `ok`：boolean, true iff state is PASS
- `write_dispatched`：boolean; true iff this invocation handed a state-changing request to ADB
- `observed_transition`：boolean; true only when trusted before/after observations in this same invocation prove a device-state transition
- `verified`：boolean|null; true only for PASS observation predicates; null when observations are uncertain
- `verified_scope`：closed string: NONE, HOST_INVENTORY, DEVICE_BASELINE, ASSOCIATION_AND_USABLE_IP, ACCOUNT_PRESENCE_ONLY, AUTHORIZATION_METADATA, LOCAL_INTENT_METADATA, PLAN_ONLY
- `reason_code`：one of reasons keys and allowed for operation/state
- `error`：null outside BLOCKED/FAIL; otherwise {code:same reason_code, sanitized_message:fixed message from reasons}
- `manual_action`：null unless operation is listed in manual_action_allowed_operations; non-null must exactly equal that operation's entry in manual_actions
- `next`：null or {action: operation in next_action_allowed_operations, reason_code:string, automatic:false}
- `observations`：object containing only declared boolean/integer/opaque-alias observation keys
- `data`：object constrained by data_shapes and operation_data; absent optional keys are omitted, never null; arrays may be empty only where empty_allowed=true
- `observed_at`：UTC ISO-8601 timestamp from injected clock

`device` 只能是 null 或恰为 `{alias:string, masked_serial:string, transport:'usb', model:string|null, identity_verified:boolean}`。`error` 仅在 BLOCKED/FAIL 非 null，恰为 `{code,sanitized_message}`，code 等于 reason_code，message 等于下表固定模板；其余状态为 null。

`write_dispatched` 只在本次把状态变更请求交给 ADB 时为 true；`observed_transition` 只在同次调用可信前后只读观测证明状态变化时为 true。旧的 `changed` 已删除。`wifi.recover` 或已有 pending 的 connect 只归档本地 intent 时二者均保持 false。

`manual_action` 为 null 或逐字等于 `manual_actions[operation]`。Wi-Fi checkpoint=`PHONE_WIFI_SETTINGS`，ref=`docs/phase1/human-in-loop.md#wifi-protected`；Google checkpoint=`GOOGLE_ADD_ACCOUNT`，ref=`docs/phase1/human-in-loop.md#google`；resume 为表中的固定模板。

`next.action` 只能属于只读 operation 集合：`inventory`、`check`、`wifi.status`、`wifi.recover`、`google.guide`、`auth.list`、`intent.list`；`automatic` 恒为 false。

`observations` 仅允许本工具声明的布尔、非负整数或不透明 alias：`wifi_enabled`、`airplane_mode_on`、`proxy_active`、`vpn_active`、`portal_suspected`、`associated_target`、`has_usable_ip`、`other_network_associated`、`stable_samples`、`gms_present`、`gsf_present`、`vending_present`、`google_type_count`、`pending_intent_count`、`saved_network_count_unknown`；禁止：raw serial、raw SSID、BSSID、MAC、IP address、account name、password、OTP、token、Cookie、raw subprocess output、raw exception text。

### 封闭 data 子 schema

`data` 根对象的键只能来自 `items/packages/authorizations/intents`；缺席键省略，禁止 null；每命令允许字段见 `operation_data`，只有标记 `empty_allowed=true` 的数组才可为空。

- `object`：`{"type":"object","additionalProperties":false,"properties":["items","packages","authorizations","intents"],"absent_field":"omit","null_fields":"forbidden"}`
- `inventory_item`：`{"additionalProperties":false,"required":["alias","masked_serial","state","model","product","device","usb_eligible"],"properties":{"alias":{"type":"opaque_serial_alias"},"masked_serial":{"type":"masked_serial"},"state":{"enum":["device","offline","unauthorized","no permissions","authorizing","recovery","sideload","bootloader","host","unknown"]},"model":{"type":"safe_model|null","null_when":"descriptor absent or rejected by whitelist"},"product":{"type":"safe_model|null"},"device":{"type":"safe_model|null"},"usb_eligible":{"type":"boolean","true_rule":"state=device and serial matches canonical USB pattern"}}}`
- `packages`：`{"additionalProperties":false,"optional_keys":["gms","gsf","vending"],"each":{"additionalProperties":false,"required":["present","version","version_code"],"properties":{"present":{"type":"boolean"},"version":{"type":"safe_version|null","null_when":"not observed or untrusted whitelist"},"version_code":{"type":"nonnegative_integer|null","null_when":"not observed"}}}}`
- `authorization`：`{"additionalProperties":false,"required":["alias","masked_serial","transport","created_at","expires_at","revoked","purpose","actions","not_timeprice","approved_open_refs"],"properties":{"alias":{"type":"alias"},"masked_serial":{"type":"masked_serial"},"transport":{"const":"usb"},"created_at":{"type":"utc_iso8601"},"expires_at":{"type":"utc_iso8601"},"revoked":{"type":"boolean"},"purpose":{"enum":["phase1-readonly","phase1-open-wifi","phase1-google-readonly","phase1-acceptance"]},"actions":{"type":"array","uniqueItems":true,"order":"lexicographic","items":{"enum":["check","wifi_status","wifi_open_apply","wifi_protected_verify","wifi_recover","google_guide","google_verify"]}},"not_timeprice":{"const":true},"approved_open_refs":{"type":"array","uniqueItems":true,"order":"lexicographic","items":{"type":"approval-ref"}}}}`
- `pending_intent`：`{"additionalProperties":false,"required":["schema_version","canonical_device_key","operation","intent_id","phase","created_at"],"properties":{"schema_version":{"const":"1.0"},"canonical_device_key":{"type":"lowercase_sha256_hex"},"operation":{"const":"wifi.connect.open"},"intent_id":{"type":"uuid4_lowercase"},"phase":{"enum":["armed","dispatched"]},"created_at":{"type":"utc_iso8601"}}}`

- `inventory`：`{"items":{"required":true,"array":true,"shape":"inventory_item","empty_allowed":true}}`
- `check`：`{"packages":{"required":false,"array":false,"shape":"packages"}}`
- `wifi.status`：`{}`
- `wifi.connect`：`{}`
- `wifi.manual`：`{}`
- `wifi.recover`：`{}`
- `google.guide`：`{}`
- `google.verify`：`{"packages":{"required":false,"array":false,"shape":"packages"}}`
- `auth.register`：`{"authorizations":{"required":true,"array":true,"shape":"authorization","length":1}}`
- `auth.list`：`{"authorizations":{"required":true,"array":true,"shape":"authorization","empty_allowed":true}}`
- `auth.revoke`：`{"authorizations":{"required":true,"array":true,"shape":"authorization","length":1}}`
- `auth.approve-open`：`{"authorizations":{"required":true,"array":true,"shape":"authorization","length":1}}`
- `intent.list`：`{"intents":{"required":true,"array":true,"shape":"pending_intent","empty_allowed":true}}`
- `intent.dispose`：`{}`

## 全局解析拒绝

全局解析原因：`{"reason_code":"INVALID_REQUEST","scope":"all operations and unknown commands","never_reaches_operation_dispatch":true}`。未知/别名命令、未知字段、错类型、错绑定 human-report、缺必填、重复/空值、位置值和凭据入口均在任何 ADB、锁或状态调用前返回以下唯一模板：

`{"schema_version":"1.0","request_id":"fresh UUID4 per invocation","operation":"invalid_request","mode":"invalid_request","device":null,"state":"NOT_RUN","ok":false,"write_dispatched":false,"observed_transition":false,"verified":false,"verified_scope":"NONE","reason_code":"INVALID_REQUEST","error":null,"manual_action":null,"next":null,"observations":{},"data":{},"observed_at":"UTC ISO-8601 timestamp from injected clock"}`

其中 request_id 每次新 UUID，observed_at 来自注入 Clock。`INVALID_REQUEST` 不作为任何 executable operation 白名单原因。

## 完整 reason_code 表

| reason_code | state/exit | 固定模板 | 仅允许于 operations |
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
| `INTERNAL_ERROR` | FAIL/30 | AdbFlow stopped on an internal invariant or unrecoverable implementation error. | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.register`, `auth.list`, `auth.revoke`, `auth.approve-open`, `intent.list`, `intent.dispose` |
| `PLAN_ONLY` | NOT_RUN/40 | A dry-run plan was produced with zero ADB calls, zero locks, and zero state writes. | `wifi.connect` |
| `INVALID_REQUEST` | NOT_RUN/40 | The request did not match the closed command, option, type, multiplicity, or value contract. | —（仅在全局解析拒绝） |
| `USER_CANCELLED` | NOT_RUN/40 | Cancellation was observed before a state-change request was handed to ADB. | `check`, `wifi.status`, `wifi.connect`, `wifi.recover`, `google.guide` |
| `WRITE_NOT_DISPATCHED` | NOT_RUN/40 | Transport evidence proves the state-change request was never handed to ADB. | `wifi.connect` |
| `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | NOT_RUN/40 | Authorization expired after read-only prechecks and before write dispatch; nothing was dispatched. | `wifi.connect` |
| `NO_PENDING_INTENT` | NOT_RUN/40 | No pending write intent exists for the canonical device. | `wifi.recover`, `intent.dispose` |
| `HUMAN_REPORT_CANCELLED` | NOT_RUN/40 | The human reported cancellation; no target probe or state change followed. | `wifi.manual`, `google.verify` |

没有故意不可达的保留原因；旧 `UNSUPPORTED_SCOPE` 与 `AUTH_REJECTED` 已从 v1 删除，避免把未知口令归因或泛化范围拒绝伪装成实际结果。

## 人工报告的确定转移

| wifi.manual human-report | state/reason | target probe | ssid-stdin |
|---|---|---|---|
| `waiting` | `MANUAL_REQUIRED/WIFI_HUMAN_INPUT_REQUIRED` | False | forbidden |
| `cancelled` | `NOT_RUN/HUMAN_REPORT_CANCELLED` | False | forbidden |
| `abnormal` | `BLOCKED/STATE_CONFLICT` | False | forbidden |
| `completed` | `conditional/WIFI_ASSOCIATION_AND_IP_OBSERVED|VERIFICATION_MISMATCH|VERIFY_UNAVAILABLE|blocked_transport_or_permission` | True | required |

completed 仅允许可信只读证实关联+IP；read-only timeout/不可观测/权限/传输/身份/授权/组合阻止仍按固定 BLOCKED 原因；可信观测不满足为 FAIL VERIFICATION_MISMATCH。waiting/cancelled/abnormal 零目标探测。

Google：waiting → `MANUAL_REQUIRED/GOOGLE_HUMAN_REPORT_WAITING`；cancelled → `NOT_RUN/HUMAN_REPORT_CANCELLED`；risk_control → `BLOCKED/GOOGLE_RISK_CONTROL`；wrong_account → `FAIL/WRONG_ACCOUNT`，全部零探测。completed 只做新的账号类型计数观测，不使用跨调用基线，不报告工具新增账号。

## 无秘密待恢复意图与本地状态写

Pending intent 字段恰为：`schema_version`、`canonical_device_key`、`operation`、`intent_id`、`phase`、`created_at`；schema 见 `data_shapes.pending_intent`，禁止字段：serial、SSID、password、raw output、account、cookies、tokens。

- `inventory`：`[]`
- `check`：`[]`
- `wifi.status`：`[]`
- `google.guide`：`[]`
- `google.verify`：`[]`
- `wifi.manual`：`[]`
- `wifi.connect`：`{"dry_run":[],"apply":["arm_intent","mark_intent_dispatched_when_initiated","archive_aborted_when_not_started","archive_verified_or_resolved_on_trusted_observation","archive_verified_when_existing_pending_proven_satisfied"]}`
- `wifi.recover`：`["archive_verified_when_pending_proven_satisfied"]`
- `auth.register`：`["write_authorization"]`
- `auth.revoke`：`["write_authorization"]`
- `auth.approve-open`：`["write_authorization_and_local_approval_key"]`
- `auth.list`：`[]`
- `intent.list`：`[]`
- `intent.dispose`：`["archive_operator_disposed_when_matching_pending"]`

取锁时 OS 创建并持有 lock 文件，不计作语义状态写。`wifi.recover` 是只读目标操作，但可信证明 pending 已满足时可在本地原子归档到 `intent-history/<intent-id>.verified.json`；返回 PASS `INTENT_VERIFIED_SATISFIED`，verified=true，write_dispatched=false，observed_transition=false。`wifi.connect apply` 发现既有 pending 时不再 arm/派发；可信满足则同样自动归档并返回该 PASS，否则返回 BLOCKED PENDING_INTENT（不可观测则 VERIFY_UNAVAILABLE）并原样保留。`intent.dispose` 持锁后归档 operator-disposed，不发目标写。

## 确定转移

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
- Every parse-time rejection has the exact global envelope in parse_rejection_envelope; executable operations_reasons never list INVALID_REQUEST.
- wifi.manual report transitions are exact: waiting -> MANUAL_REQUIRED WIFI_HUMAN_INPUT_REQUIRED, cancelled -> NOT_RUN HUMAN_REPORT_CANCELLED, abnormal -> BLOCKED STATE_CONFLICT, all with zero target probe and no SSID. completed requires SSID stdin and performs trusted read-only verification.
- wifi.recover and wifi.connect may write the local state directory while write_dispatched=false: a proven-satisfied pending intent is atomically archived to intent-history; the historical intent does not make observed_transition true.
- A wifi.connect call that finds a pending intent performs no new arm or write: trusted satisfaction archives it and returns PASS INTENT_VERIFIED_SATISFIED; otherwise it returns BLOCKED PENDING_INTENT or VERIFY_UNAVAILABLE and preserves it.
- No global reason is intentionally unreachable: removed reasons are not emitted, including password-rejection attribution and generic unsupported-scope.
- Every parse-time rejection has the exact global envelope in parse_rejection_envelope; executable operations_reasons never list INVALID_REQUEST.
- wifi.manual report transitions are exact: waiting -> MANUAL_REQUIRED WIFI_HUMAN_INPUT_REQUIRED, cancelled -> NOT_RUN HUMAN_REPORT_CANCELLED, abnormal -> BLOCKED STATE_CONFLICT, all with zero target probe and no SSID. completed requires SSID stdin and performs trusted read-only verification.
- wifi.recover and wifi.connect may write the local state directory while write_dispatched=false: a proven-satisfied pending intent is atomically archived to intent-history; the historical intent does not make observed_transition true.
- A wifi.connect call that finds a pending intent performs no new arm or write: trusted satisfaction archives it and returns PASS INTENT_VERIFIED_SATISFIED; otherwise it returns BLOCKED PENDING_INTENT or VERIFY_UNAVAILABLE and preserves it.
- No global reason is intentionally unreachable: removed reasons are not emitted, including password-rejection attribution and generic unsupported-scope.

- `dry_run`：zero target or host ADB calls, zero locks, zero writes
- `intent`：persist atomic secret-free armed intent before ADB dispatch
- `not_started`：if transport proves ADB was never handed the write: archive aborted intent and return NOT_RUN
- `cancelled_after_dispatch`：leave pending intent, return BLOCKED OUTCOME_UNKNOWN and never resend
- `confirmed_exit_zero`：never success by itself; require same-invocation trusted final observation
- `read_only_recheck`：at most one extra read attempt for a transient read-only transport failure
- `release_lock`：lock release never clears a pending intent
- `legacy_changed`：removed; replaced by write_dispatched and observed_transition

取消穷举：写前取消 → `NOT_RUN/40 USER_CANCELLED` 且归档 aborted intent；transport 明确未启动 → `NOT_RUN/40 WRITE_NOT_DISPATCHED`；一旦 initiated=true 后取消、强杀、超时、断连、输出上限或歧义 → 保留 pending intent 并 `BLOCKED/20 OUTCOME_UNKNOWN`，只有同次可信终态已满足才可 PASS。客户端被杀无产品退出码。

`inventory` 成功观察为 PASS INVENTORY_OBSERVED。`check` 只有在授权身份一致且 API/OEM 命中冻结认证矩阵时才可 PASS DEVICE_BASELINE_VERIFIED；本发布认证矩阵为空，真实组合必须 BLOCKED UNVERIFIED_COMBO。
