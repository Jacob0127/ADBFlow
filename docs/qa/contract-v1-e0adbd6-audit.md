# AdbFlow 阶段 1 冻结契约机器审计附录

- 唯一机器来源：`src/adbflow/contract_v1.json`@`e0adbd6cc47f0650a6bd7e1f2d66eeaaf2f4a2ff`
- git blob：`a3486ef9c1443b40993713e0331bde953f830c3f`；SHA-256：`3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e`
- contract_id：`adbflow-phase1-v1-closed`；schema：`1.0`
- 本附录由 QA 脚本直接渲染冻结 JSON；不是产品验收结果。

## 14 个 CLI→JSON operation 唯一映射

| CLI（唯一拼写） | JSON operation | mode | required options | optional options | 允许 state/exit | operations_reasons |
|---|---|---|---|---|---|---|
| `inventory` | `inventory` | `read_only` | — | — | `BLOCKED/20`, `FAIL/30`, `PASS/0` | `INVENTORY_OBSERVED`, `TRANSPORT_DISCONNECTED`, `PERMISSION_DENIED`, `PRODUCTION_ADB_UNTRUSTED`, `READ_TIMEOUT`, `VERIFY_UNAVAILABLE`, `INTERNAL_ERROR` |
| `check` | `check` | `read_only` | `serial` | `lock-wait-ms` | `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`, `PASS/0` | `DEVICE_BASELINE_VERIFIED`, `DEVICE_UNAUTHORIZED`, `AUTHORIZATION_EXPIRED`, `PERMISSION_DENIED`, `DEVICE_LOCKED`, `TRANSPORT_DISCONNECTED`, `READ_TIMEOUT`, `VERIFY_UNAVAILABLE`, `UNSUPPORTED_OS`, `UNVERIFIED_COMBO`, `IDENTITY_MISMATCH`, `PENDING_INTENT`, `USER_CANCELLED`, `INTERNAL_ERROR` |
| `wifi status` | `wifi.status` | `read_only` | `serial`, `ssid-stdin` | `lock-wait-ms` | `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`, `PASS/0` | `WIFI_ASSOCIATION_AND_IP_OBSERVED`, `DEVICE_UNAUTHORIZED`, `AUTHORIZATION_EXPIRED`, `PERMISSION_DENIED`, `DEVICE_LOCKED`, `TRANSPORT_DISCONNECTED`, `READ_TIMEOUT`, `VERIFY_UNAVAILABLE`, `WIFI_DISABLED`, `STATE_CONFLICT`, `UNVERIFIED_COMBO`, `IDENTITY_MISMATCH`, `VERIFICATION_MISMATCH`, `USER_CANCELLED`, `INTERNAL_ERROR` |
| `wifi connect` | `wifi.connect` | `dry_run`, `apply` | `serial`, `security` | `mode`, `ssid-stdin`, `lock-wait-ms` | `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`, `PASS/0` | `PLAN_ONLY`, `CREDENTIAL_CHANNEL_UNAVAILABLE`, `ALREADY_SATISFIED`, `WIFI_ASSOCIATION_AND_IP_OBSERVED`, `DEVICE_UNAUTHORIZED`, `AUTHORIZATION_EXPIRED`, `AUTHORIZATION_EXPIRED_BEFORE_WRITE`, `PERMISSION_DENIED`, `DEVICE_LOCKED`, `TRANSPORT_DISCONNECTED`, `READ_TIMEOUT`, `VERIFY_UNAVAILABLE`, `WIFI_DISABLED`, `STATE_CONFLICT`, `UNVERIFIED_COMBO`, `IDENTITY_MISMATCH`, `PENDING_INTENT`, `INTENT_VERIFIED_SATISFIED`, `OUTCOME_UNKNOWN`, `CONNECT_REJECTED`, `VERIFICATION_MISMATCH`, `USER_CANCELLED`, `WRITE_NOT_DISPATCHED`, `INTERNAL_ERROR` |
| `wifi manual` | `wifi.manual` | `manual_report` | `serial`, `security` | `human-report`, `ssid-stdin`, `lock-wait-ms` | `BLOCKED/20`, `FAIL/30`, `MANUAL_REQUIRED/10`, `NOT_RUN/40`, `PASS/0` | `WIFI_HUMAN_INPUT_REQUIRED`, `WIFI_ASSOCIATION_AND_IP_OBSERVED`, `HUMAN_REPORT_CANCELLED`, `DEVICE_UNAUTHORIZED`, `AUTHORIZATION_EXPIRED`, `PERMISSION_DENIED`, `DEVICE_LOCKED`, `TRANSPORT_DISCONNECTED`, `READ_TIMEOUT`, `VERIFY_UNAVAILABLE`, `WIFI_DISABLED`, `STATE_CONFLICT`, `UNVERIFIED_COMBO`, `IDENTITY_MISMATCH`, `VERIFICATION_MISMATCH`, `INTERNAL_ERROR` |
| `wifi recover` | `wifi.recover` | `read_only` | `serial`, `ssid-stdin` | `lock-wait-ms` | `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`, `PASS/0` | `INTENT_VERIFIED_SATISFIED`, `NO_PENDING_INTENT`, `PENDING_INTENT`, `DEVICE_UNAUTHORIZED`, `AUTHORIZATION_EXPIRED`, `PERMISSION_DENIED`, `DEVICE_LOCKED`, `TRANSPORT_DISCONNECTED`, `READ_TIMEOUT`, `VERIFY_UNAVAILABLE`, `UNVERIFIED_COMBO`, `IDENTITY_MISMATCH`, `USER_CANCELLED`, `INTERNAL_ERROR` |
| `google guide` | `google.guide` | `read_only` | `serial` | `lock-wait-ms` | `BLOCKED/20`, `FAIL/30`, `MANUAL_REQUIRED/10`, `NOT_RUN/40` | `GOOGLE_HUMAN_GUIDANCE_REQUIRED`, `DEVICE_UNAUTHORIZED`, `AUTHORIZATION_EXPIRED`, `PERMISSION_DENIED`, `DEVICE_LOCKED`, `TRANSPORT_DISCONNECTED`, `READ_TIMEOUT`, `VERIFY_UNAVAILABLE`, `GMS_UNAVAILABLE`, `NETWORK_UNAVAILABLE`, `UNVERIFIED_COMBO`, `IDENTITY_MISMATCH`, `PENDING_INTENT`, `USER_CANCELLED`, `INTERNAL_ERROR` |
| `google verify` | `google.verify` | `manual_report` | `serial`, `human-report` | `lock-wait-ms` | `BLOCKED/20`, `FAIL/30`, `MANUAL_REQUIRED/10`, `NOT_RUN/40`, `PASS/0` | `GOOGLE_ACCOUNT_OBSERVED`, `GOOGLE_HUMAN_REPORT_WAITING`, `HUMAN_REPORT_CANCELLED`, `GOOGLE_RISK_CONTROL`, `WRONG_ACCOUNT`, `ACCOUNT_NOT_OBSERVED`, `DEVICE_UNAUTHORIZED`, `AUTHORIZATION_EXPIRED`, `PERMISSION_DENIED`, `DEVICE_LOCKED`, `TRANSPORT_DISCONNECTED`, `READ_TIMEOUT`, `VERIFY_UNAVAILABLE`, `GMS_UNAVAILABLE`, `UNVERIFIED_COMBO`, `IDENTITY_MISMATCH`, `INTERNAL_ERROR` |
| `auth register` | `auth.register` | `local_mutation` | `serial`, `alias`, `ttl-minutes`, `purpose`, `actions` | — | `BLOCKED/20`, `FAIL/30`, `PASS/0` | `AUTHORIZATION_REGISTERED`, `TRANSPORT_DISCONNECTED`, `READ_TIMEOUT`, `VERIFY_UNAVAILABLE`, `INTERNAL_ERROR` |
| `auth list` | `auth.list` | `local_read_only` | — | — | `FAIL/30`, `PASS/0` | `AUTHORIZATION_LISTED`, `INTERNAL_ERROR` |
| `auth revoke` | `auth.revoke` | `local_mutation` | `serial` | — | `BLOCKED/20`, `FAIL/30`, `PASS/0` | `AUTHORIZATION_REVOKED`, `DEVICE_UNAUTHORIZED`, `INTERNAL_ERROR` |
| `auth approve-open` | `auth.approve-open` | `local_mutation` | `serial`, `ssid-stdin`, `approval-ref` | — | `BLOCKED/20`, `FAIL/30`, `PASS/0` | `OPEN_NETWORK_APPROVED`, `DEVICE_UNAUTHORIZED`, `AUTHORIZATION_EXPIRED`, `INTERNAL_ERROR` |
| `intent list` | `intent.list` | `local_read_only` | — | — | `FAIL/30`, `PASS/0` | `INTENT_LISTED`, `INTERNAL_ERROR` |
| `intent dispose` | `intent.dispose` | `local_mutation` | `serial`, `intent-id`, `confirm-local-disposition` | — | `BLOCKED/20`, `FAIL/30`, `NOT_RUN/40`, `PASS/0` | `INTENT_DISPOSED`, `DEVICE_UNAUTHORIZED`, `NO_PENDING_INTENT`, `INTERNAL_ERROR` |

## 46 个 reason_code：状态、固定模板、允许 operation

| reason_code | state/exit | operation 白名单 | 固定 sanitized_message |
|---|---|---|---|
| `INVENTORY_OBSERVED` | `PASS/0` | `inventory` | The host inventory was observed through the pinned ADB client. |
| `DEVICE_BASELINE_VERIFIED` | `PASS/0` | `check` | The explicitly requested device matched its authorization and a certified release combination. |
| `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS/0` | `wifi.status`, `wifi.connect`, `wifi.manual` | The target SSID association and a usable IP remained stable in trusted read-only observations. |
| `ALREADY_SATISFIED` | `PASS/0` | `wifi.connect` | The target was already associated with a usable IP before any write dispatch. |
| `GOOGLE_ACCOUNT_OBSERVED` | `PASS/0` | `google.verify` | A current Google account type count was observed after the human confirmation; no account was added by this tool. |
| `AUTHORIZATION_REGISTERED` | `PASS/0` | `auth.register` | Local authorization metadata was registered for an exact currently connected USB device. |
| `AUTHORIZATION_LISTED` | `PASS/0` | `auth.list` | Sanitized local authorization metadata was listed. |
| `AUTHORIZATION_REVOKED` | `PASS/0` | `auth.revoke` | Local authorization was revoked for the exact device. |
| `OPEN_NETWORK_APPROVED` | `PASS/0` | `auth.approve-open` | An opaque local open-network approval was bound to the supplied target without storing its SSID. |
| `INTENT_VERIFIED_SATISFIED` | `PASS/0` | `wifi.connect`, `wifi.recover` | Trusted read-only state satisfied the pending write intent; the intent may be archived. |
| `INTENT_DISPOSED` | `PASS/0` | `intent.dispose` | A pending intent was archived by an explicit local operator disposition without sending a write. |
| `INTENT_LISTED` | `PASS/0` | `intent.list` | Pending intent metadata without secrets was listed. |
| `WIFI_HUMAN_INPUT_REQUIRED` | `MANUAL_REQUIRED/10` | `wifi.manual` | Protected Wi-Fi remains a human phone-settings checkpoint; AdbFlow accepts no credential. |
| `GOOGLE_HUMAN_GUIDANCE_REQUIRED` | `MANUAL_REQUIRED/10` | `google.guide` | The Google account step is a static human checkpoint; AdbFlow opened no screen and handled no credential. |
| `GOOGLE_HUMAN_REPORT_WAITING` | `MANUAL_REQUIRED/10` | `google.verify` | The human reported the Google step is still in progress; no target probe followed. |
| `UNVERIFIED_COMBO` | `BLOCKED/20` | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify` | This API and OEM combination is not in the frozen certified release matrix. |
| `UNSUPPORTED_OS` | `BLOCKED/20` | `check` | The observed API level is outside the candidate range API 30 through 36. |
| `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.revoke`, `auth.approve-open`, `intent.dispose` | No current local authorization matches the exact device serial and requested action. |
| `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.approve-open` | The local authorization for the exact device is expired or revoked. |
| `PERMISSION_DENIED` | `BLOCKED/20` | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify` | The device shell identity or command interface lacks a required permission. |
| `DEVICE_LOCKED` | `BLOCKED/20` | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify` | Another AdbFlow process or operation owns the canonical device lock. |
| `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.register` | The explicit ADB target transport is absent, offline, or disconnected. |
| `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `inventory` | The fixed production ADB path, file hash, or supported version did not match the frozen pin. |
| `READ_TIMEOUT` | `BLOCKED/20` | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.register` | A bounded read-only ADB observation timed out; no write was dispatched by this operation. |
| `VERIFY_UNAVAILABLE` | `BLOCKED/20` | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.register` | Trusted read-only state could not be obtained from the bounded output. |
| `STATE_CONFLICT` | `BLOCKED/20` | `wifi.status`, `wifi.connect`, `wifi.manual` | Current Wi-Fi, VPN, proxy, portal, or human-reported state conflicts with automatic continuation. |
| `WIFI_DISABLED` | `BLOCKED/20` | `wifi.status`, `wifi.connect`, `wifi.manual` | Wi-Fi is disabled; AdbFlow does not toggle it. |
| `GMS_UNAVAILABLE` | `BLOCKED/20` | `google.guide`, `google.verify` | A required Google package was not observed. |
| `NETWORK_UNAVAILABLE` | `BLOCKED/20` | `google.guide` | A usable current network connection was not observed. |
| `GOOGLE_RISK_CONTROL` | `BLOCKED/20` | `google.verify` | The human reported a challenge or risk-control condition; no probe, retry, or bypass follows. |
| `CREDENTIAL_CHANNEL_UNAVAILABLE` | `BLOCKED/20` | `wifi.connect` | Protected Wi-Fi credentials are accepted only in the phone system UI; use wifi manual. |
| `OUTCOME_UNKNOWN` | `BLOCKED/20` | `wifi.connect` | A state-change request may have reached ADB, but no trusted final state proved its outcome; automatic resend is forbidden. |
| `IDENTITY_MISMATCH` | `BLOCKED/20` | `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify` | Observed API, manufacturer, model, or product identity conflicts with the authorized exact device. |
| `PENDING_INTENT` | `BLOCKED/20` | `check`, `wifi.connect`, `wifi.recover`, `google.guide` | An unresolved local write intent blocks new writes for this canonical device until read-only proof or explicit local disposition. |
| `CONNECT_REJECTED` | `FAIL/30` | `wifi.connect` | The dispatched association request was explicitly rejected or a confirmed receipt did not achieve it. |
| `VERIFICATION_MISMATCH` | `FAIL/30` | `wifi.status`, `wifi.connect`, `wifi.manual` | Trusted final read-only observations conflict with the required state predicate. |
| `WRONG_ACCOUNT` | `FAIL/30` | `google.verify` | The human explicitly reported that the selected account was wrong; no probe followed. |
| `ACCOUNT_NOT_OBSERVED` | `FAIL/30` | `google.verify` | Trusted account observation after the human completion report showed no target Google account type. |
| `INTERNAL_ERROR` | `FAIL/30` | `inventory`, `check`, `wifi.status`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `google.guide`, `google.verify`, `auth.register`, `auth.list`, `auth.revoke`, `auth.approve-open`, `intent.list`, `intent.dispose` | AdbFlow stopped on an internal invariant or unrecoverable implementation error. |
| `PLAN_ONLY` | `NOT_RUN/40` | `wifi.connect` | A dry-run plan was produced with zero ADB calls, zero locks, and zero state writes. |
| `INVALID_REQUEST` | `NOT_RUN/40` | — | The request did not match the closed command, option, type, multiplicity, or value contract. |
| `USER_CANCELLED` | `NOT_RUN/40` | `check`, `wifi.status`, `wifi.connect`, `wifi.recover`, `google.guide` | Cancellation was observed before a state-change request was handed to ADB. |
| `WRITE_NOT_DISPATCHED` | `NOT_RUN/40` | `wifi.connect` | Transport evidence proves the state-change request was never handed to ADB. |
| `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | `NOT_RUN/40` | `wifi.connect` | Authorization expired after read-only prechecks and before write dispatch; nothing was dispatched. |
| `NO_PENDING_INTENT` | `NOT_RUN/40` | `wifi.recover`, `intent.dispose` | No pending write intent exists for the canonical device. |
| `HUMAN_REPORT_CANCELLED` | `NOT_RUN/40` | `wifi.manual`, `google.verify` | The human reported cancellation; no target probe or state change followed. |

## 全局解析拒绝

- `INVALID_REQUEST`；scope：all operations and unknown commands；`never_reaches_operation_dispatch=true`。
- 精确 envelope 是 `parse_rejection_envelope`：`operation=invalid_request`, `mode=invalid_request`, `device=null`, `NOT_RUN/40`，两个事实字段均为 false，且不进入任何 operation 的 `operations_reasons`。

## 封闭 envelope 与嵌套形状

- 顶层必需字段：`schema_version`、`request_id`、`operation`、`mode`、`device`、`state`、`ok`、`write_dispatched`、`observed_transition`、`verified`、`verified_scope`、`reason_code`、`error`、`manual_action`、`next`、`observations`、`data`、`observed_at`；`additionalProperties=false`。
- observations 封闭键：`wifi_enabled`、`airplane_mode_on`、`proxy_active`、`vpn_active`、`portal_suspected`、`associated_target`、`has_usable_ip`、`other_network_associated`、`stable_samples`、`gms_present`、`gsf_present`、`vending_present`、`google_type_count`、`pending_intent_count`、`saved_network_count_unknown`；值仅 boolean、非负 integer 或工具不透明 alias。
- data 根键：`items`、`packages`、`authorizations`、`intents`；缺省字段 omitted，禁止 null。
- nested shapes：`object`、`inventory_item`、`packages`、`authorization`、`pending_intent`；各 operation 的 data 键与嵌套要求完整固化在冻结 JSON 的 `operation_data/data_shapes`。
- manual_action 允许 operation：`wifi.connect`、`wifi.manual`、`google.guide`、`google.verify`；每个非空值必须逐字等于 `manual_actions[operation]`。
- next.action 只读集合：`inventory`、`check`、`wifi.status`、`wifi.recover`、`google.guide`、`auth.list`、`intent.list`；`automatic=false`。

## 确定转移与事实字段

- `write_dispatched` 表示本次调用是否把状态变更请求交给 ADB；`observed_transition` 只表示同一调用内可信前后只读观测证明设备状态变化；旧的 `changed` 已删除。
- Dry-run：本地校验后直接 `NOT_RUN/40 PLAN_ONLY`；零 ADB、零锁、零本地状态写入、不读 stdin。
- 只读授权在锁前校验；锁在首个目标命令前取得；锁忙 `BLOCKED/20 DEVICE_LOCKED`。
- 写前重验授权；过期且未派发为 `NOT_RUN/40 AUTHORIZATION_EXPIRED_BEFORE_WRITE`。
- 原子落盘无秘密 `armed` 意图后，恰好一次写 transport；`initiated=true` 后将意图变为 `dispatched`。
- 派发后取消、超时、断连、输出上限、输出歧义、进程死亡：`BLOCKED/20 OUTCOME_UNKNOWN`；锁释放但意图保留，禁止自动重发。只允许同次可信终态证明或后续只读证明后归档。
- exit 0 或 initiated 后可信终态不满足：`FAIL/30 VERIFICATION_MISMATCH`；确定拒绝 `FAIL/30 CONNECT_REJECTED`。
- 只读瞬时失败最多额外 1 次；权限、拒绝、歧义、已派发写失败不自动重试。
- `wifi.recover` 与发现既有 pending 的 `wifi.connect` 可原子归档到 `intent-history`；二者 `write_dispatched=false`, `observed_transition=false`，恢复成功为 `PASS/0 INTENT_VERIFIED_SATISFIED`, scope=`ASSOCIATION_AND_USABLE_IP`。
- Pending intent JSON 字段：`schema_version`、`canonical_device_key`、`operation`、`intent_id`、`phase`、`created_at`；phase 仅 `armed|dispatched`。

## 选项类型与报告枚举

```json
{
  "serial": {
    "kind": "string",
    "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$",
    "canonical_usb": true
  },
  "alias": {
    "kind": "string",
    "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$"
  },
  "approval-ref": {
    "kind": "string",
    "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$"
  },
  "purpose": {
    "kind": "enum",
    "values": [
      "phase1-readonly",
      "phase1-open-wifi",
      "phase1-google-readonly",
      "phase1-acceptance"
    ]
  },
  "ttl-minutes": {
    "kind": "integer",
    "minimum": 1,
    "maximum": 480
  },
  "lock-wait-ms": {
    "kind": "integer",
    "minimum": 0,
    "maximum": 5000
  },
  "intent-id": {
    "kind": "string",
    "pattern": "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
  },
  "security": {
    "kind": "enum",
    "values": [
      "open",
      "wpa2",
      "wpa3"
    ]
  },
  "mode": {
    "kind": "enum",
    "values": [
      "dry_run",
      "apply"
    ]
  },
  "wifi-human-report": {
    "kind": "enum",
    "values": [
      "waiting",
      "completed",
      "cancelled",
      "abnormal"
    ],
    "default": "waiting"
  },
  "google-human-report": {
    "kind": "enum",
    "values": [
      "waiting",
      "completed",
      "cancelled",
      "risk_control",
      "wrong_account"
    ]
  },
  "actions": {
    "kind": "comma-list",
    "values": [
      "check",
      "wifi_status",
      "wifi_open_apply",
      "wifi_protected_verify",
      "wifi_recover",
      "google_guide",
      "google_verify"
    ],
    "separator": ",",
    "whitespace": "forbidden",
    "empty_item": "reject",
    "duplicate": "reject",
    "minimum_items": 1,
    "stored_order": "lexicographic_unique"
  },
  "ssid-stdin": {
    "kind": "valueless-switch"
  },
  "confirm-local-disposition": {
    "kind": "valueless-switch"
  }
}
```

wifi.manual 报告转移：

```json
{
  "waiting": {
    "state": "MANUAL_REQUIRED",
    "reason_code": "WIFI_HUMAN_INPUT_REQUIRED",
    "target_probe": false,
    "ssid_stdin": "forbidden"
  },
  "cancelled": {
    "state": "NOT_RUN",
    "reason_code": "HUMAN_REPORT_CANCELLED",
    "target_probe": false,
    "ssid_stdin": "forbidden"
  },
  "abnormal": {
    "state": "BLOCKED",
    "reason_code": "STATE_CONFLICT",
    "target_probe": false,
    "ssid_stdin": "forbidden"
  },
  "completed": {
    "state": "conditional",
    "reason_code": "WIFI_ASSOCIATION_AND_IP_OBSERVED|VERIFICATION_MISMATCH|VERIFY_UNAVAILABLE|blocked_transport_or_permission",
    "target_probe": true,
    "ssid_stdin": "required"
  }
}
```

google.verify 报告转移：

```json
{
  "waiting": {
    "state": "MANUAL_REQUIRED",
    "reason_code": "GOOGLE_HUMAN_REPORT_WAITING",
    "target_probe": false
  },
  "cancelled": {
    "state": "NOT_RUN",
    "reason_code": "HUMAN_REPORT_CANCELLED",
    "target_probe": false
  },
  "risk_control": {
    "state": "BLOCKED",
    "reason_code": "GOOGLE_RISK_CONTROL",
    "target_probe": false
  },
  "wrong_account": {
    "state": "FAIL",
    "reason_code": "WRONG_ACCOUNT",
    "target_probe": false
  },
  "completed": {
    "state": "conditional",
    "reason_code": "GOOGLE_ACCOUNT_OBSERVED|ACCOUNT_NOT_OBSERVED|VERIFY_UNAVAILABLE|blocked_transport_or_permission",
    "target_probe": true
  }
}
```

## SSID 零表面与唯一 ADB 目标 argv 例外

- AdbFlow 自身零原始 SSID 表面：cli_argv、environment、stdout、stderr、logs、json、state、evidence、temporary_files、disk。
- 输入：At most once per invocation from echo-free stdin or TTY; retained only in process memory for that invocation; never persisted or reused across calls.
- 唯一例外：{"operations": ["wifi.connect"], "modes": ["apply"], "security": ["open"], "consumer": "Only the structured ADB subprocess argv and the remote shell/cmd target argument for cmd wifi connect-network <ssid> open may contain the raw SSID in that same invocation.", "forbidden_copy": "AdbFlow must not copy that value into any other subprocess argv, environment, log, result, state, temporary file, evidence, or later invocation."}
- WPA2：No raw SSID or credential is sent to adb by AdbFlow; the operator uses phone system UI and only readonly verification is performed after an explicit report.
- WPA3：Same as wpa2.