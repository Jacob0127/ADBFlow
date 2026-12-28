# AdbFlow v2 hardened 契约/schema 候选审阅报告

候选标识：`adbflow-phase1-v2-hardened`；schema：`2.0`；状态：`PROPOSED_CANDIDATE_FOR_ARCHITECT_AND_QA_SIGNOFF`。

本候选落实 Item 105 已批准的保守 P0 方向。它仍是 worker 产出的可审阅候选：架构师与独立 QA 的最终签核尚未发生，因此不能把它称作已签发权威成品，也不能据此宣称产品 PASS 或授权真机写入。

## 候选已具体冻结的建议

- **观察与写前安全**：POSITIVE / TRUSTED_NEGATIVE / UNKNOWN 三态和 verified true/false/null 写成逐 reason 映射；两条写前安全路径分别是两次完整 POSITIVE 的 no-op，以及两次完整 TRUSTED_NEGATIVE 且相关目标与 route/VPN/proxy/portal 各自可信 CLEAR 的可派发资格。其它样本组合零写；`observed_transition=true` 仅由同次写前可信否定与写后可信肯定双证得出。
- **Popen 边界**：写前同步持久 pending armed；Popen 成功即产生不可逆 `write_dispatched=true`，即使 dispatched fact、verified fact、archive、结果序列化或锁清理提交失败也不回滚。Popen 后任意文本 marker 默认只保留 pending、`verified=null`，没有启用的未认证例外；可信终态后才可按认证判决落 rejected/mismatch/verified。
- **Option A**：唯一分支 `OPTION_A_NO_PERSISTENT_TARGET_BINDING`；pending 和新 history 审计没有目标绑定字段或新持久秘密。只有仍存活的同次 invocation 内存关联可确认；重启、未知、其它目标满足不会自动归档/verified，未决 A 保留 `PENDING_INTENT` 且 `verified=null`，只能显式本地处置。
- **B3**：同一 canonical device lock 加持久单调 revocation epoch 覆盖 register/approve/revoke RMW、最终授权/epoch 检查、pending arm、Popen-start decision 与本地 dispose commit。revoke 在 Popen 前阻断且零写；Popen 成功后保留写事实并阻断未来写；获锁、所有权/fence、CloseHandle/释放异常均 fail-closed。状态结果先提交，锁释放独立清理。
- **M2 intent.dispose**：纯本地；不连接 ADB/transport、不读设备/凭据、不要求实时授权。offline/expired/revoked 与其它本地授权状态都仅凭必填无值 `--confirm-local-disposition` 开关处置。候选 reason 是 `LOCAL_DISPOSITION_RECORDED`，状态 `PASS/0`、outer `verified=null`。原子归档后清 active slot，immutable history/audit 用封闭 wrapper 原样嵌套 original_pending（含原 write_dispatched/device/verified），不改历史、不复活授权、不写设备。
- **完整出口**：JSON `exit_catalog` 是唯一表，230 个组合按 14 个可执行 operation 和 `invalid_request` 哨兵逐行定义 phase、state、cancel、fault、reason、status/rc、verified/scope、write/transition 与 pending effect；Markdown 从同一 JSON 生成。`intent.dispose` 候选白名单恰为 `LOCAL_DISPOSITION_RECORDED`, `NO_PENDING_INTENT`, `DEVICE_LOCKED`, `INTERNAL_ERROR`。
- **UUID/路径**：请求、pending 与用户 intent-id 只接受规范小写 UUIDv4（固定 8-4-4-4-12 小写十六进制与版本/变体位）；根内所有路径由 opaque canonical key 或已验证记录 UUID 与固定 token 派生。拒绝绝对/分隔符/冒号/点段/后缀、symlink/junction/reparse、越根与 swap；错误不回显可控路径。
- **SSID**：open apply 继续用严格 ASCII shell-safe 校验；WPA2/WPA3 memory-only 校验以完整有效 UTF-8 内容字节 1–32 为界，仅剥至多一个终止输入行结束符，保留大小写、前后及内部普通空格，不 trim/归一化/casefold；拒绝空、超长、非法 UTF-8、NUL、剩余/嵌入 CR/LF。protected 字节绝不进入 ADB argv/env/stdin-to-ADB、日志、状态、pending/history、evidence 或 error；只有同次 open apply 的结构化 ADB/远端目标参数保留既有窄例外。

## 需要架构师/QA 明确签核的候选选择

| 选择 | 候选值 | 签核关注 |
|---|---|---|
| UNKNOWN 稳定名 | `OBSERVATION_UNAVAILABLE`（替换旧 `VERIFY_UNAVAILABLE`）；timeout 保留 `READ_TIMEOUT` | 两者都是 null；确认是否统一成一个名或保留 timeout 原因 |
| 本地处置 | `LOCAL_DISPOSITION_RECORDED` / `PASS` / rc 0 / verified=null；归档清 active slot | QA 是否接受本地动作 PASS 但外部未验证 null，以及归档而非仅标 pending |
| 取消可达面 | `auth.register`, `check`, `google.guide`, `google.verify`, `inventory`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status`，仅 Popen 前 | 确认 producer 的真实 cooperative cancel 面；Popen 后取消统一为 OUTCOME_UNKNOWN |
| Trust-pin 可达面 | `auth.register`, `check`, `google.guide`, `google.verify`, `inventory`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | protected apply/dry-run 不调用 ADB pin；open apply 在 operation 级白名单内 |
| API37/越界 OS | `check`, `google.guide`, `google.verify`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | 全部零写、verified=null，不当生产 observation；auth.register 只读 host inventory 所以不列 |
| 已持久 verified 的恢复 | 旧 `INTENT_VERIFIED_SATISFIED` 仅收尾已持久 verified=true fact | 不再接受新调用/跨目标/新 target observation 的自动 verified；确认这种事实收尾边界 |
| 信封扩展 | 顶层加入 `contract_id`、`pending_intent_id`；observations 加入固定 cleanup/call diagnostics | 确认消费者兼容性与 schema 升版；diagnostics 不改变已提交结果 |
| v1 旧出口不携带 | `check/PENDING_INTENT`, `google.guide/PENDING_INTENT`, `intent.dispose/DEVICE_UNAUTHORIZED` | 审计说明其原因；旧 reason 全局映射保留，未静默删除 |
| B3 落地证明 | 指定同一 OS canonical lock + persisted epoch，但尚未实现/跑真实跨进程 QA | 必须在批准实现的新 H0 上用真实 OS handle 与受控交错证明线性化 |

## 未决、风险与明确未做

- 当前只提交契约、结构 schema、生成式文档、报表与离线验证工具；`src/adbflow` 生产代码、官方 `tests`、冻结 `contract_v1.json` 与历史证据未改。
- v1 的 46 个 reason 全部列入旧→新 reason/status/verified 表；v1 的 142 个 operation/reason 白名单组合全部列入逐项审计。`INTENT_DISPOSED` 显式改为 `LOCAL_DISPOSITION_RECORDED`，`VERIFY_UNAVAILABLE` 显式改为 `OBSERVATION_UNAVAILABLE`，二者均不静默删名。
- 当前认证矩阵为空，`DEVICE_BASELINE_VERIFIED` 只是未来配置可达目录行；本候选不制造任何新的产品 PASS 或 API30–36 认证资格，API37 仍严格禁止生产/认证。
- Post-Popen 后还没有候选启用的文本否定 grammar/OEM 例外；表只允许可信终态否定与独立 authenticated command-bound receipt 同时成立时归档，未来窄例外门仍关闭。
- M2 的 recoverable atomic journal/root-safe primitive、B3 stale-generation/fence、epoch 持久布局、storage ACL/fsync/CloseHandle 适配、SSID raw-byte 输入与 parser 三态改造均需批准后在新实现分支完成，并由独立 QA 用真实进程/故障注入重验。
- 组合表表达的是待实现的行为契约，不是任何现有 H0 已通过；历史 v1 G1/G2 与 1df 不晋升为 v2 证据。
- 候选选择以上全部需架构师/独立 QA 签核；最终签发可更名或调整语义，但必须显式重写映射并保留 v1 字节。

## 可复现生成与离线校验

```powershell
py tools\render_contract_v2_doc.py
py tools\render_contract_v2_doc.py --check
py tools\validate_contract_v2.py --self-test
```

验证器严格重载 JSON 并拒绝重复对象键；逐行检查 operation/phase/axis/reason/status/rc/scope/verified/write/transition/pending 唯一性、枚举与矛盾，交叉核对 v1 摘要、142 个旧组合、生成 Markdown 漂移、结构 schema 与契约枚举、Option A 字段禁令及 SSID/B3/M2 门禁；`--self-test` 注入 23 种损坏样本确认拒绝。
