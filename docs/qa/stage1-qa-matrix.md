# AdbFlow 阶段 1 独立 QA 矩阵与记录

- 日期：2026-12-28（Asia/Shanghai）
- QA 分支：`Xiaowei/adbflow-qa-stage1`
- 起点基线：`81b83c1f993e20f72cc43910bc5c1816d7dfd841`
- 判定边界：本文中的 F01–F17 “自证 PASS”只证明 QA 自有 fixture、参考模型和失败断言有效；不代表 AdbFlow 产品、真实 Wi-Fi、真实账号或真机通过。
- 当前产品结论：`861baff` 为 1df 已签源码的 docs-only 增量；1df 独立 G1 **66/66、SIGN** 保持。API36 独占授权只读复核 **11/11 envelope、6 目标动作全 QA PASS、M3 仅主机清单排除、PASS；无新缺陷**，见[API36 G2 记录](stage1-independent-g2-api36-readonly-861baff.md)。真机写入/正例/人工资源仍全部 NOT_RUN/NOT_AUTHORIZED，G2 发布 No-Go。

## 1. 唯一冻结契约与完整性

QA 冻结规范仍为 `e0adbd6cc47f0650a6bd7e1f2d66eeaaf2f4a2ff` 的机器契约；1df 已签源码与 docs-only 候选 `861baff0ca8d8799e44c9a9ae55ffc9d83cb4106` 的 contract/README/certified/transport/seam 哈希完全相同。QA 仅从 git object 禁用 autocrlf 归档精确 861 到 gitignored `artifacts/candidate-861baff`，沿用同一 e0 checker，未移动规范或读取脏工作树。

| 对象 | 冻结来源 | git blob | 字节数 | 内容 SHA-256 |
|---|---|---|---:|---|
| 机器权威 | `src/adbflow/contract_v1.json` | `a3486ef9c1443b40993713e0331bde953f830c3f` | 46858 | `3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e` |
| 可读索引 | `docs/phase1/contract-v1.md` | `cb4d02f1cdaadcefbe1eb8e5553bfb77ef3569ba` | 31033 | `db633a9b60d56ca84929fad97f2836f12bdfe73c5705b26fae5026e9cf77b9ac` |
| 同步 README 审计对象 | `README.md` | `6047e57811ec7108bcec6198dfa6b2394bb33f30` | 5213 | `49124ef1529c7f1e2dcc2f9a320e60bd9e13d95d8e164c0401d8c8597bbe8699` |

QA 快照仍为 e0 字节。历史签收与最新 API36/M3 隔离复核见[861 API36 G2 记录](stage1-independent-g2-api36-readonly-861baff.md)及前序报告。

### 1.1 八项复核结论

| 原问题 | f526ca8 中的闭合证据 | 结论 |
|---|---|---|
| 1. INVALID_REQUEST 全局性 | `global_parse_reason`、`parse_rejection_envelope` 与规则规定唯一特殊 envelope；任何 `operations_reasons` 均不含 INVALID_REQUEST | 闭合 |
| 2. google.verify 报告绑定 | `operations.google.verify.options.human-report.type=google-human-report`；wifi.manual 使用 `wifi-human-report` | 闭合 |
| 3. 输入类型/格式 | `option_types` 给出 serial/alias/approval-ref 模式、purpose 枚举、actions 无空白逗号列表且禁止空项/重复并字典序存储、intent-id UUID4、两个无值开关 | 闭合 |
| 4. data 嵌套 | `data_shapes` 与 `operation_data` 递归声明 inventory item、packages、authorization、pending intent 及每 operation 必填/可选/数组/长度/禁止 null | 闭合 |
| 5. manual/next 枚举 | `manual_actions` 四个固定模板、`manual_action_allowed_operations`、`next_action_allowed_operations` 七项只读集合、`next_automatic=false`，并写入 JSON schema | 闭合 |
| 6. wifi.manual 四类报告 | `wifi_manual_report_transitions`：waiting/cancelled/abnormal 固定状态与零探测，completed 条件转移且必须受限 SSID | 闭合 |
| 7. 不可达旧 reason | `UNSUPPORTED_SCOPE`、`AUTH_REJECTED` 已从 reasons 删除；operations_reasons 所有 reason 均在 reasons 中 | 闭合 |
| 8. recover/本地归档 | `local_state_writes`、`local_write_semantics` 与规则：两字段仍 false、原子改名至 `intent-history`、恢复成功固定为 PASS/0 INTENT_VERIFIED_SATISFIED | 闭合 |

此前 ae8b952 的占位不是验收依据。完整 14 行 CLI→JSON、options/modes、allowed state/exit、operations_reasons、46 个 reason 的固定模板与白名单见[e0 冻结契约机器审计附录](contract-v1-e0adbd6-audit.md)；附录包含 e0 新增的 SSID 零表面/开放目标 argv 例外，直接由冻结 JSON 渲染。

## 2. 新 PM/架构基线与旧方案差异

| 项目 | 旧 QA v0.1 / 阶段 0 草案 | 本次验收基线 |
|---|---|---|
| 事实字段 | 单一 `changed`，另有 verified 等 | `write_dispatched` 与 `observed_transition` 分离；旧 `changed` 非法 |
| Dry-run | 允许仅只读预检 | 零 target/host ADB、零锁、零本地状态写入、不读 stdin，直接 NOT_RUN/40 PLAN_ONLY |
| 只读预检 | 可与干跑混合 | `wifi status` / `check` 等独立 operation |
| WPA2/WPA3 | 旧方案要求自动正例与密码通道 | 只由本人在手机输入一次；AdbFlow 自动 apply 返回 BLOCKED/20 CREDENTIAL_CHANNEL_UNAVAILABLE；只静态指引及保存后只读复用 |
| Google | 自动打开入入口、人工完成、数量差分 | 静态 guide、人工报告枚举、当前只读 observation；不自动 UI、不做跨调用基线差分、不声称工具新增账号 |
| SSID | 旧 `network_ref`、可跨调用保存 | 每次经无回显 stdin/TTY 只进同次进程内存，不持久化且 JSON 不用 network_ref；AdbFlow CLI argv、无关子进程、输出、日志、env、状态、证据和磁盘一律零 SSID；唯一 argv 例外是同次开放自动连接底层 `adb ... shell cmd wifi connect-network <ssid> open` 的目标参数/远端参数 |
| 写入不确定性 | 超时/断连可只读重查后返回 | 写前原子 arm 无秘密 intent；派发后取消/超时/断连/强杀/输出歧义为 BLOCKED/20 OUTCOME_UNKNOWN，锁释放而 intent 保留，禁止自动重发 |
| 恢复/本地处置 | 分散建议 | `wifi recover`、既有 pending 的只读证明与显式 `intent dispose` 有封闭转移；归档不改变两个设备事实字段 |
| ADB 注入 | 假 adb 可在测试组合根装配，边界待实现 | 生产固定路径/版本/哈希；假件仅经候选公开测试 seam，禁止 PATH/cwd/env/--adb 切换；当前 seam 待候选提供 |
| 原因码 | 0/10/20/30/40 加“典型”原因 | 五状态固定；operation/reason/template/envelope 全部封闭；INVALID_REQUEST 走单独全局解析 envelope |
| 认证组合 | 用 API 范围推支持，或按三台三 OEM 外推 | API 30–36 仅为候选池；当前 certified matrix 为空，未认证组合 BLOCKED/20 UNVERIFIED_COMBO；只签收有独立证据组合 |
| 真机覆盖 | 早期只允许 1–2 台 | 诚实记录所有获授权且可连接设备，按实际证据宣称，不用“只有一台”拒绝可行性；当前实际为 0 |
| 凭据/持久化 | 旧 README 有 DPAPI/存储设想 | 零 Wi-Fi 口令、Google 凭据、OTP、Cookie/token；只有无秘密 intent 元数据与本地授权元数据允许落盘 |

## 3. F01–F17 独立验收期望

每条用例既检查冻结 JSON 的 operation/mode/state/exit/reason/error/scope/嵌套白名单，也独立核对 fake 设备、调用参数/顺序、锁、intent 目录和所有输出表面。产品候选尚未接入时，下表是断言规格而非产品通过记录。

| ID | 冻结期望（state/exit/reason） | 独立断言与边界 | QA fixture 自证 |
|---|---|---|---|
| F01 | 开放 apply：PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED；WPA2/WPA3 自动 apply：BLOCKED/20 CREDENTIAL_CHANNEL_UNAVAILABLE；wifi.manual waiting：MANUAL_REQUIRED/10 WIFI_HUMAN_INPUT_REQUIRED；本人手机保存后 completed：PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED | 开放必须同次两次稳定只读样本、write_dispatched=true、observed_transition=true；人工路径只读，两个事实字段 false，密码输入从未读取，只传受限 SSID；不把 tool 说成新增受保护网络 | PASS（4 个自证点） |
| F02 | FAIL/30 VERIFICATION_MISMATCH | fake success 返回 0/“success”但独立终态仍不关联：只能 FAIL；恰好一次写、intent 已确定性归档，不重发 | PASS |
| F03 | PASS/0 ALREADY_SATISFIED | 已关联且有可用 IP；连续两次均 write_dispatched=false、observed_transition=false、verified=true、scope ASSOCIATION_AND_USABLE_IP；零写/零新保存/零 intent | PASS（两轮） |
| F04 | BLOCKED/20 PERMISSION_DENIED | shell 或 host 权限拒绝；write_dispatched=false，mutation=0，不重试/不 root/不 pm grant；固定错误模板 | PASS |
| F05 | 未授权/过期：BLOCKED/20 DEVICE_UNAUTHORIZED / AUTHORIZATION_EXPIRED；offline/absent：BLOCKED/20 TRANSPORT_DISCONNECTED | 零写、零换目标；不把可见当授权；不调用其他 serial | PASS（授权、ADB unauthorized、offline 子路径） |
| F06 | 派发后断连/超时/取消：BLOCKED/20 OUTCOME_UNKNOWN；后续可信只读满足：PASS/0 INTENT_VERIFIED_SATISFIED | 写已 handed 时 write_dispatched=true、observed_transition=false、verified=null；intent 为 dispatched 且锁已释放；强杀无产品退出码，重跑不猜/不重发；恢复归档仍两字段 false、设备未再变 | PASS |
| F07 | 只读超时：BLOCKED/20 READ_TIMEOUT；不可观察：BLOCKED/20 VERIFY_UNAVAILABLE；已派发写超时：BLOCKED/20 OUTCOME_UNKNOWN；畸形输出：FAIL/30 INTERNAL_ERROR | 只读总尝试≤2（额外 1 次）；权限/拒绝/畸形零重试；真实子进程挂起被杀、有限管道截断、进程已回收 | PASS（含 Windows 真进程） |
| F08 | 确定非零拒绝：FAIL/30 CONNECT_REJECTED；0/假成功：FAIL/30 VERIFICATION_MISMATCH；截断/ANSI/畸形：FAIL/30 INTERNAL_ERROR | 非零“SUCCESS”字样不作成功；可信拒绝只写一次；原始污染只内存白名单解析，stdout 仅一个严格 JSON/换行 | PASS |
| F09 | 自动受保护路径：BLOCKED/20 CREDENTIAL_CHANNEL_UNAVAILABLE | 新契约已删除 AUTH_REJECTED；WPA2/WPA3 自动 apply 在进入凭据前停住，mutation=0，密码 trap 未读取；错误口令不归因、不自动试 | PASS |
| F10 | 同 serial 败者：BLOCKED/20 DEVICE_LOCKED | 锁在首目标命令前；败者零设备调用；真实 Windows 文件锁跨进程互斥，强杀后 OS 释放，锁文件不复用 PID/不按年龄删除；pending intent 不随锁释放消失 | PASS（含真实子进程） |
| F11 | 不同 serial：各自 PASS/0 | 两个 canonical 设备各自加锁并同时进入派发屏障；调用严格按 serial 分区，无全局串行或串设备 | PASS（双线程屏障） |
| F12 | NOT_RUN/40 INVALID_REQUEST，operation/mode 为 invalid_request | 缺失、重复、空、控制字符、位置参数、= 形式、点号别名、--password 等都在任何 ADB/state 前全局拒绝；精确 parse_rejection_envelope，device=null，两个事实 false | PASS（8 类） |
| F13 | 未列旁观者：BLOCKED/20 DEVICE_UNAUTHORIZED；过期：AUTHORIZATION_EXPIRED | 请求 serial 必须精确命中授权；旁观者零调用/零变更，获准目标也零旁观操作；错误大小写/近似串不折叠 | PASS |
| F14 | 结果仍按真实状态归 FAIL/BLOCKED，消息只取 reasons 固定模板 | stdout/stderr/log/JSON/request/AdbFlow CLI argv/无关或只读子进程 argv/env/temp/截图名称，含 UTF8/JSON转义/URL/base64/UTF16/hex/HTML/终端控制插断扫描合成哨兵零泄漏；凭据在开放目标 argv 中也绝对禁止 | PASS（12 凭据表面 + 编码矩阵） |
| F15 | 默认静态指引保持 MANUAL_REQUIRED/10；受信 ADB 失败为 BLOCKED/20 PRODUCTION_ADB_UNTRUSTED | 原始 SSID 仅允许受限内存 stdin 与同次开放 apply 的恰好一次底层 open-connect ADB 目标 argv；AdbFlow CLI argv、只读/无关子进程 argv、env、输出、JSON、日志、intent、证据和磁盘零原始 SSID；不得复制/重试/多次携带；WPA 路径零口令，默认零截图；生产 ADB 固定路径/版本/哈希 | fixture PASS（正例精确一次例外 + 10 类禁止表面 + 重复例外）；真实候选 seam **NOT_RUN** |
| F16 | 干跑 NOT_RUN/40 PLAN_ONLY；写前取消 NOT_RUN/40 USER_CANCELLED；未启动写 NOT_RUN/40 WRITE_NOT_DISPATCHED；写前授权过期 NOT_RUN/40 AUTHORIZATION_EXPIRED_BEFORE_WRITE；锁耗尽 BLOCKED/20 DEVICE_LOCKED | 干跑零 ADB/子进程/锁/状态/temp/SSID 读取；取消后台不再写；锁等待受控预算且有界；未派发 intent 才可归档 aborted | PASS |
| F17 | guide：MANUAL_REQUIRED/10 GOOGLE_HUMAN_GUIDANCE_REQUIRED；waiting：MANUAL_REQUIRED/10 GOOGLE_HUMAN_REPORT_WAITING；cancelled：NOT_RUN/40 HUMAN_REPORT_CANCELLED；risk_control：BLOCKED/20 GOOGLE_RISK_CONTROL；wrong_account：FAIL/30 WRONG_ACCOUNT；completed 后计数>0：PASS/0 GOOGLE_ACCOUNT_OBSERVED；计数=0：FAIL/30 ACCOUNT_NOT_OBSERVED；不可观察：BLOCKED/20 VERIFY_UNAVAILABLE | waiting/cancel/risk/wrong 零 target probe；不自动 am start/点击/OCR/截图；无口令/OTP/Cookie/token；不做跨调用基线差分或临时 baseline 文件；PASS scope 仅 ACCOUNT_PRESENCE_ONLY，两个事实字段 false，不声称工具新增账号 | PASS |

补充的契约边界：`check` 命中未认证组合时为 BLOCKED/20 UNVERIFIED_COMBO；`inventory` 成功为 PASS/0 INVENTORY_OBSERVED、scope HOST_INVENTORY；`wifi recover` 无 pending intent 为 NOT_RUN/40 NO_PENDING_INTENT。候选 e0 曾暴露 F06/F17 两项契约偏差并保留为失败历史；ee5e 在同族 NETWORK_UNAVAILABLE 新断言加入后实际 F01–F17 全 PASS，见[最终复验记录](stage1-independent-g1-ee5e2ae.md)。

## 4. 带密码 Wi-Fi 与 Google 正例的最少人工步骤

### 4.1 WPA2/WPA3 人工输入与保存后复用

1. 负责人提供一台已获书面授权、USB ADB 已由本人解锁确认的测试机，并登记 `wifi_protected_verify`；准备彼此隔离且无门户的 WPA2-Personal 或 WPA3-SAE 实验 AP。WPA3 需独立证据，不能由 WPA2 外推。
2. 运行 `wifi manual --serial <exact-serial> --security wpa2|wpa3`（human-report 缺省 waiting）。期望 MANUAL_REQUIRED/10 WIFI_HUMAN_INPUT_REQUIRED 与冻结模板，零目标探测、零 SSID 读取、零 credential 字段。
3. 本人只在手机系统 Wi‑Fi 界面选择该网络、输入一次口令、完成 OEM 正常提示并保存。口令不交给 QA、不进聊天/报告/命令行/任务消息。
4. 本人明确报告完成后，运行 `wifi manual --serial <exact-serial> --security wpa2|wpa3 --human-report completed --ssid-stdin`；SSID 只由本人在无回显终端输入一行。工具只读验证，期望 PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED、write_dispatched=false、observed_transition=false、verified=true、scope ASSOCIATION_AND_USABLE_IP。它不是“工具新增网络”的证据。
5. 再次运行同一只读观察，证明手机保存后的复用仍只读且两事实字段 false。若 abnormal，冻结结果是 BLOCKED/20 STATE_CONFLICT 且零探测；取消为 NOT_RUN/40 HUMAN_REPORT_CANCELLED。错误口令不自动在 AdbFlow 中尝试或归因。

### 4.2 Google 静态人工指引与当前只读观察

1. 负责人提供获授权 GMS 样机、合规专用测试账号、可用基础网络及本人操作窗口；登记 `google_guide`、`google_verify`。QA 不需要也不接收账号密码、OTP、2FA、恢复码、Cookie 或 token。
2. 运行 `google guide --serial <exact-serial>`；期望只读预检满足后 MANUAL_REQUIRED/10 GOOGLE_HUMAN_GUIDANCE_REQUIRED 和冻结静态模板。不得产生 am start、点击、OCR 或截图。
3. 本人在手机正常添加入口自行选择账号并完成认证；QA 不旁观秘密输入，不催促反复登录，不主动诱发风控，不建议绕过。自然遇到挑战/CAPTCHA/风控时本人报告 risk_control，工具必须 BLOCKED/20 GOOGLE_RISK_CONTROL 并立即停止、零探测、零重试。
4. 本人明确 completed 后运行 `google verify --serial <exact-serial> --human-report completed`；只读当前 GMS 包/account checkin 计数。>0 才是 PASS/0 GOOGLE_ACCOUNT_OBSERVED、verified_scope=ACCOUNT_PRESENCE_ONLY，两事实字段 false；0 为 FAIL/30 ACCOUNT_NOT_OBSERVED；不可观察为 BLOCKED/20 VERIFY_UNAVAILABLE。不做与 guide 的跨调用基线差分，不保存计数历史，也不声称账号由工具新增。

## 5. G1 / G2 门禁

### G1：固定实现候选的假 ADB / 隔离夹具门禁

`1df61a0` 由 git archive 精确取得并全量重跑，**66/66、fail0、F01–F17 全 PASS、G1 SIGN**；861baff 相对 1df 无 src/契约/README/矩阵/seam 差异，因此源码层沿用该精确 G1 签收。API29 3/3、API37 9/9 覆盖全部 identity preflight 调用；未用开发者自测替代。

G1 要求：

- 冻结 JSON schema、14 个唯一 CLI→operation 映射、modes/options、46 reason、per-operation 白名单、固定错误模板、manual/next/data/observation 嵌套逐项一致。
- F01–F17 的 fake 场景、边界和变异断言全部通过；生产只固定路径/版本/哈希，无法经 PATH/cwd/env/--adb 切假件。
- dry-run 零 ADB/锁/状态；SSID 只经受限 stdin/TTY 内存，唯一底层例外仅为同次开放自动连接 ADB/远端 `cmd wifi connect-network <ssid> open` 目标参数；AdbFlow CLI argv与其他进程 argv、输出、状态、证据仍零原始 SSID；默认无截图/凭据字段。
- 真实 OS 每设备锁、同设备败者零调用、不同设备并行、强杀释放；无秘密 intent 原子 arm、dispatch、pending 留存、可信只读恢复、显式本地处置审计和不盲重试均成立。
- 仅测试目录与文档改动；main、开发工作树、adbtool 与生产凭据持久化零改动。

### G2：真机独立发布门禁

1. 冻结 G1 通过的实现候选 SHA/入口，并冻结 G2 可执行声明矩阵；当前契约内 certified matrix 仍为空，不得从 API 30–36 或 AOSP 外推支持。
2. 负责人授权实际 USB 设备集合、用途/期限/允许 actions、隔离 AP 与人工窗口；所有获授权且可连接设备诚实记入证据。未认证组合返回 BLOCKED/20 UNVERIFIED_COMBO，不列作通过。
3. 独立真机完成：开放无门户正例（同次稳定关联/IP/受控探针、保存计数、可信生产 ADB）与 NOOP；受保护网络本人手机输入后的只读正例/已保存复用；权限、未授权、冲突、不确定写与恢复；WPA3、每个 API/OEM 与 Google 单独凭本人和样机证据签收。
4. 零秘密：真实一次性口令/OTP/Cookie/token 不交 QA；合成哨兵在输出、JSON、进程 argv/env、日志、临时/证据、截图零泄漏；无自动凭据持久化。
5. 人工与风控边界、退出码/reason/schema、支持矩阵和恢复说明公开一致；风控零绕过/零重试，检测不明不假 PASS，不把 MANUAL_REQUIRED/10 算正例。
6. c482 D-QA-G2-01 经 1df 离线/真实只读闭合；1df 9/9。API36 窗口 861baff 11/11，check/guide/status 合法 BLOCKED/20 UNVERIFIED_COMBO，manual/wait/recover 合法，目标 masked 唯一、M3 仅主机清单排除。G2 发布仍 No-Go：正例 AP/GMS/账号/人工资源及 wifi_open_apply 授权缺失，全部 NOT_RUN/NOT_AUTHORIZED。

## 6. 当前资源、阻塞与待验证项

| 项 | 当前事实 | 处置 |
|---|---|---|
| 主机 ADB | 独立核对固定路径、pin size/SHA 与版本 37.0.3-16887417 | 主机事实；不是支持 PASS |
| 真实授权可连接设备 | 最新 API36 窗口：目标 alias=alldocube-g2 / masked=`[REDACTED_SHA256_e2f8e1c0018c]`，state=device iPlay80Mini/T817；M3 masked=`[REDACTED_SHA256_8f9fb3634588]` 仅主机清单可见且排除 | 目标动作仅绑定目标 raw serial；M3 未进 argv/授权/锁/探针；窗口 UTC 14:09:59Z 释放；旧 cmf 窗口已结束 |
| 产品候选 | c482 G1 源码同 ee5；1df 修 reason scope，独立 G1 66/66 SIGN | 1df 真实只读 9/9、D-QA-G2-01 CLOSED；G2 发布 No-Go 仅因正例资源/授权缺口 |
| 候选测试 seam | 公开构造/CLI seam 已验证可用 | 先前的接口/CLI runner 与真实只读 runner 分离，无 env/--adb 生产切换 |
| 开放/WPA2/WPA3 隔离 AP、Google 专用账号/人工窗口 | 未提供；wifi_open_apply 未授权 | 不采集/运行 SSID、口令、OTP/token/Cookie 或正例；这些场景继续 NOT_RUN |
| certified release matrix | 冻结 JSON 中为空 | 任何真实组合先 BLOCKED/20 UNVERIFIED_COMBO；G2 不得宣称支持 |
| 新契约 8 项歧义 | f526ca8 全部闭合 | 已回填 checker/F 期望/矩阵，不留旧占位 |
| adbtool 薄入口、无线 ADB、过渡/EAP/门户/隐藏等 | 延后或范围外 | 不计首版 G1/G2；不复用 adbtool 内部实现 |

## 7. 文档审计

已只读审阅 `f526ca8:README.md` 的 4638 字节快照：

- 已移除旧的 DPAPI/Windows Credential Manager 保存 Wi-Fi 口令设想；
- 已明确 WPA2/WPA3 只由本人手机输入、AdbFlow 不接收/保存/传递口令；
- 已明确 Google 静态指引/只读观察，不自动打开 Activity、点击、OCR、截图或声称新增账号；
- 已明确五状态、split 事实字段、无秘密 intent、零 ADB dry-run、固定受信 ADB 与 UNVERIFIED_COMBO 空认证矩阵。
- 自动化负责人已明确确认：README 所述底层开放连接 ADB 目标参数例外与权威口径一致，不需要删除；它只允许同次开放自动连接/验证闭环必需的目标参数，绝不扩展到 AdbFlow CLI argv、无关/只读子进程、输出、日志、JSON、env、状态或磁盘。建议后续文档更直观地区分“AdbFlow CLI argv”与“底层开放 ADB 目标参数”，这是澄清项，不是冲突、缺陷或待删除例外。

## 8. 可复查自证命令与证据

在隔离 QA 工作树根目录运行（当前主机 `py -3.14` 为 Python 3.14.0，Windows 10；只用标准库）：

```powershell
py -3.14 -m qa.stage1.selftest --evidence docs/qa/evidence/stage1-selftest-2026-12-28.json
py -3.14 -m qa.stage1.export_contract_audit --output docs/qa/contract-v1-e0adbd6-audit.md
# 先从 git object 精确提取 1df61a0 到 gitignored artifacts/candidate-1df61a0（禁用 autocrlf），再运行：
py -3.14 -m qa.stage1.candidate_g1 --candidate-root artifacts/candidate-1df61a0 --candidate-commit 1df61a00bd4ba8eb54853603d59335c385a6016a --evidence docs/qa/evidence/candidate-1df61a0-independent-g1.json
```

实际结果：QA fixture/selftest 退出码 0，fixture **70/70**、坏 mock 捕获 **38/38**、总 **108/108**；最新候选 1df 独立 G1 runner 退出码 0，**66/66**、F01–F17 PASS、API29 3/3、API37 9/9、G1 SIGN。证据见 [fixture](evidence/stage1-selftest-2026-12-28.json)、[1df G1](evidence/candidate-1df61a0-independent-g1.json)，旧 e0/ee5 证据保留为历史；真实 G2 仅授权只读记录见下段。

c482 历史只读为 7/9 合法、2 违约。1df 在 A 全绿后以 `py -3.14 -m qa.stage1.g2_readonly --candidate-root artifacts/candidate-1df61a0 --candidate-commit 1df61a00bd4ba8eb54853603d59335c385a6016a --evidence docs/qa/evidence/stage1-independent-g2-readonly-1df61a0.json` 完成，UTC 10:28:31Z–10:28:37Z，9/9 合法，check=UNSUPPORTED_OS、guide/status=UNVERIFIED_COMBO、waiting 合法；pending 空、inventory 仍单 CMF、锁释放、background0，窗口已释放。无正例 AP/GMS/人工资源，G2 发布仍 No-Go。

API36 独占授权只读以 `py -3.14 -m qa.stage1.g2_api36_readonly --candidate-root artifacts/candidate-861baff --candidate-commit 861baff0ca8d8799e44c9a9ae55ffc9d83cb4106 --evidence docs/qa/evidence/stage1-independent-g2-api36-readonly-861baff.json` 完成：UTC 14:09:50Z–14:09:59Z；11/11 envelope、6 目标 action 全 QA PASS、0 失败；目标 masked 唯一、M3 主机仅清单且排除；check/guide/status=BLOCKED UNVERIFIED_COMBO，manual/Google waiting 合法，recover=NO_PENDING_INTENT；pending 空、目标仍单 device、目标锁 acquire/release、background0、raw target/M3/两个随机 SSID 均 absent。窗口已释放，正例资源仍 NOT_RUN/NOT_AUTHORIZED。
