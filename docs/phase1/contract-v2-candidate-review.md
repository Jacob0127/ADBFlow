# AdbFlow v2 hardened 契约/schema 架构师签核与冻结报告

冻结标识：`adbflow-phase1-v2-hardened`；schema：`2.0`；状态：`APPROVED_FROZEN_AUTHORITATIVE`。

架构师于 `2026-12-28` 签核候选 `6b42175667af180b807325bc9966b387db714469` 的语义，并对本修正 freeze commit 作出 release confirmation：`ARCHITECT_SEMANTIC_AND_RELEASE_CONFIRMATION_APPROVED`。生产实现可在 Owner 与架构师确认下启动，但独立 QA 仍为 `PENDING_NOT_SIGNED`，不据此宣称 QA 已签、产品 PASS 或任何真机/认证执行授权。

- 前冻结 `c85afacfb8b8212dfe7d3c0d99036328bb498862`：`HOLD_SUPERSEDED_BY_CORRECTIVE_FREEZE`；不得作为最终权威或生产启动依据。
- 正式 v1 raw LF SHA-256：`3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e`；Windows CRLF 工作树辅助观察 `ee9db2a122c5c5c76c6af1c7345e987cc501d4887334525d5ab5160829612b38` 不是门禁。

## 架构师已签核并冻结的语义

- **观察与写前安全**：POSITIVE / TRUSTED_NEGATIVE / UNKNOWN 三态和 verified true/false/null 写成逐 reason 映射；两条写前安全路径分别是两次完整 POSITIVE 的 no-op，以及两次完整 TRUSTED_NEGATIVE 且相关目标与 route/VPN/proxy/portal 各自可信 CLEAR 的可派发资格。其它样本组合零写；`observed_transition=true` 仅由同次写前可信否定与写后可信肯定双证得出。
- **Popen 边界**：写前同步持久 pending armed；Popen 成功即产生不可逆 `write_dispatched=true`，即使 dispatched fact、verified fact、archive、结果序列化或锁清理提交失败也不回滚。Popen 后任意文本 marker 默认只保留 pending、`verified=null`，没有启用的未认证例外；可信终态后才可按认证判决落 rejected/mismatch/verified。
- **Option A**：唯一分支 `OPTION_A_NO_PERSISTENT_TARGET_BINDING`；pending 和新 history 审计没有目标绑定字段或新持久秘密。只有仍存活的同次 invocation 内存关联可确认；重启、未知、其它目标满足不会自动归档/verified，未决 A 保留 `PENDING_INTENT` 且 `verified=null`，只能显式本地处置。
- **B3**：同一 canonical device lock 加持久单调 revocation epoch 覆盖 register/approve/revoke RMW、最终授权/epoch 检查、pending arm、Popen-start decision 与本地 dispose commit。revoke 在 Popen 前阻断且零写；Popen 成功后保留写事实并阻断未来写；获锁、所有权/fence、CloseHandle/释放异常均 fail-closed。状态结果先提交，锁释放独立清理。
- **M2 intent.dispose**：纯本地；不连接 ADB/transport、不读设备/凭据、不要求实时授权。offline/expired/revoked 与其它本地授权状态都仅凭必填无值 `--confirm-local-disposition` 开关处置。冻结 reason 是 `LOCAL_DISPOSITION_RECORDED`，`verified_scope=LOCAL_INTENT_METADATA`，状态 `PASS/0`、outer `verified=null`。原子归档后清 active slot，immutable history/audit 用封闭 wrapper 原样嵌套 original_pending（含原 write_dispatched/device/verified），不改历史、不复活授权、不写设备。
- **完整出口**：JSON `exit_catalog` 是唯一表，230 个组合按 14 个可执行 operation 和 `invalid_request` 哨兵逐行定义 phase、state、cancel、fault、reason、status/rc、verified/scope、write/transition 与 pending effect；Markdown 从同一 JSON 生成。`intent.dispose` 冻结白名单恰为 `LOCAL_DISPOSITION_RECORDED`, `NO_PENDING_INTENT`, `DEVICE_LOCKED`, `INTERNAL_ERROR`。
- **UUID/路径**：请求、pending 与用户 intent-id 只接受规范小写 UUIDv4（固定 8-4-4-4-12 小写十六进制与版本/变体位）；根内所有路径由 opaque canonical key 或已验证记录 UUID 与固定 token 派生。拒绝绝对/分隔符/冒号/点段/后缀、symlink/junction/reparse、越根与 swap；错误不回显可控路径。
- **SSID**：open apply 继续用严格 ASCII shell-safe 校验；WPA2/WPA3 memory-only 校验以完整有效 UTF-8 内容字节 1–32 为界，仅剥至多一个终止输入行结束符，保留大小写、前后及内部普通空格，不 trim/归一化/casefold；拒绝空、超长、非法 UTF-8、NUL、剩余/嵌入 CR/LF。protected 字节绝不进入 ADB argv/env/stdin-to-ADB、日志、状态、pending/history、evidence 或 error；只有同次 open apply 的结构化 ADB/远端目标参数保留既有窄例外。

## 架构师冻结的取值与独立 QA 仍需验证的边界

| 选择 | 架构师签核值 | 独立 QA/实现后续 |
|---|---|---|
| UNKNOWN 稳定名 | `OBSERVATION_UNAVAILABLE`（替换旧 `VERIFY_UNAVAILABLE`）；timeout 保留 `READ_TIMEOUT` | 名称已冻结；实现与独立 QA 必须证明两者为 null 且不默认 false |
| 本地处置 | `LOCAL_DISPOSITION_RECORDED` / `PASS` / rc 0 / verified=null / `LOCAL_INTENT_METADATA`；归档清 active slot | 语义已冻结；QA gate 未关闭，需验证纯本地、审计完整与零泄漏 |
| 取消可达面 | `auth.register`, `check`, `google.guide`, `google.verify`, `inventory`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status`，仅 Popen 前 | 九操作面已冻结；Popen 后取消必须走 OUTCOME_UNKNOWN |
| Trust-pin 可达面 | `auth.register`, `check`, `google.guide`, `google.verify`, `inventory`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | 可达面已冻结；protected apply/dry-run 不调用 ADB pin |
| API37/越界 OS | `check`, `google.guide`, `google.verify`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | 零写、verified=null 边界已冻结；API37 生产/certification 仍禁止且未覆盖 |
| 已持久 verified 的恢复 | 旧 `INTENT_VERIFIED_SATISFIED` 仅收尾已持久 verified=true fact | 已冻结；不接受新调用/跨目标/新 target observation 的自动 verified |
| 信封扩展 | 顶层加入 `contract_id`、`pending_intent_id`；observations 加入固定 cleanup/call diagnostics | schema 2.0 扩展已冻结；实现/消费者兼容仍需独立 QA |
| v1 旧出口不携带 | `check/PENDING_INTENT`, `google.guide/PENDING_INTENT`, `intent.dispose/DEVICE_UNAUTHORIZED` | 审计说明其原因；旧 reason 全局映射保留，未静默删除 |
| B3 落地证明 | 同一 OS canonical lock + persisted epoch 规则已冻结，但尚未实现/跑真实跨进程 QA | 必须在后续实现阶段用真实 OS handle 与受控交错证明线性化；QA gate 未关闭 |

## 未决、风险与明确未做

- 本次 freeze commit 只追加权威元数据、结构 schema/生成文档/验证工具更新；`src/adbflow` 生产代码、官方 `tests`、冻结 `contract_v1.json` 与历史证据未改。
- v1 的 46 个 reason 全部列入旧→新 reason/status/verified 表；v1 的 142 个 operation/reason 白名单组合全部列入逐项审计。`INTENT_DISPOSED` 显式改为 `LOCAL_DISPOSITION_RECORDED`，`VERIFY_UNAVAILABLE` 显式改为 `OBSERVATION_UNAVAILABLE`，二者均不静默删名。
- 当前认证矩阵为空，`DEVICE_BASELINE_VERIFIED` 只是未来配置可达目录行；本冻结契约不制造任何新的产品 PASS 或 API30–36 认证资格，API37 仍严格禁止生产/认证。
- Post-Popen 文本 marker 零例外已由架构师冻结；表只允许可信终态否定与独立 authenticated command-bound receipt 同时成立时归档，未来窄例外门仍关闭。
- M2 的 recoverable atomic journal/root-safe primitive、B3 stale-generation/fence、epoch 持久布局、storage ACL/fsync/CloseHandle 适配、SSID raw-byte 输入与 parser 三态改造均需批准后在新实现分支完成，并由独立 QA 用真实进程/故障注入重验。
- 组合表表达的是已签核待实现的行为契约，不是任何现有 H0 已通过；历史 v1 G1/G2 与 1df 不晋升为 v2 证据。
- 架构师已签核语义并对修正 freeze commit 作出 release confirmation；Owner 与架构师确认允许启动生产实现。独立 QA 仍为 PENDING_NOT_SIGNED，P1/BL03-05/NOT_COVERED、真机写/登录/正例与认证门均未关闭。

## 可复现生成与离线校验

```powershell
py tools\render_contract_v2_doc.py
py tools\render_contract_v2_doc.py --check
py tools\validate_contract_v2.py --self-test
```

验证器严格重载 JSON 并拒绝重复对象键；逐行检查 operation/phase/axis/reason/status/rc/scope/verified/write/transition/pending 唯一性、枚举与矛盾，交叉核对 canonical LF archive 的 v1 raw SHA-256、142 个旧组合、生成 Markdown 漂移、结构 schema 与契约枚举、SSID/B3/M2 门禁；`--self-test` 先让未损坏 canonical LF baseline 通过，再逐个注入 23 种损坏并核对各自目标断言的具体失败消息；Windows CRLF 工作树只记为辅助观察。
