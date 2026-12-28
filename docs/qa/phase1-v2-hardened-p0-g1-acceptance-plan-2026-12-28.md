# AdbFlow 阶段 1 v2 hardened 新 P0：G1 验证矩阵与验收口径计划

| 项 | 值 |
|---|---|
| 文档 ID | `QA-PLAN-ADBFLOW-V2-HARDENED-G1-2026-12-28` |
| 版本 / 状态 | `1.3` / **`QA_CONTRACT_BASELINE_ACCEPTED_PRODUCT_SIGNOFF_PENDING`** |
| 日期 / 时区 | 2026-12-28 / Asia/Shanghai |
| QA 分支 / 编制基线 | `Xiaowei/adbflow-qa-stage1` / `07826b5e73012359ee5005617a0035f879f45c23` |
| 产品结论 | **不是产品 PASS、G1 签收、G2 签收或认证结论；发布 NO-GO 保持** |
| 当前写入 / 认证授权 | 无；真机写入、认证试验及任何真实设备调用继续冻结 |
| 规范伴随文件 | `docs/qa/evidence/phase1-v2-hardened-acceptance-plan-2026-12-28.json`（机器可读计划投影，不是权威产品契约） |
| 本次修订依据 | 架构师 2026-12-28 对候选 `6b421756` 的语义签核、Owner Item105 Option A 决定及架构权威 Items100–105 映射；本次只同步 QA 计划与机器投影，不把 freeze 对象或产品通过写成已签 |

本文把架构师阶段 1 硬化裁决、Owner Item105 的 Option A 决定和架构权威映射落成 QA 可执行计划。它只规定如何检查、哪些证据足以支持结论以及何时停止；不实现修复、不修改契约或 H0。语义选择按架构签核同步；任何最终 freeze 对象仍须由 QA 对其精确 commit/archive 独立审阅，未获接受的对象不作为最终权威或产品 PASS。

## 1. 状态、权威来源与历史口径

### 1.1 权威次序与不可替代关系

1. **治理裁决源**：架构师 2026-12-28 的裁决经项目经理转达。批准及正式复验时，lead 还应记录裁决原件的不可变位置/哈希；转达文本解决范围，不代替 Owner 书面批准 Item105 或权威 v2 契约。
2. **历史事实源**：已提交的 `docs/qa/stage1-independent-g1-1df61a0.md`、真实只读 `docs/qa/stage1-independent-g2-readonly-1df61a0.md` 及对应 `docs/qa/evidence/*.json`。历史 1df v1 G1 **66/66** 与真实只读 G2 **9/9** 的已执行范围、计数和原始证据不变。
3. **缺陷与外部原始 case 源**：`docs/qa/external-supplement-review-1df61a0.md`、`docs/qa/evidence/external-supplement-review-1df61a0.json`。外部来源固定为 ota `ea2e55f647637536e9d142c2d44fe28c3d3d462b`、tp `183781780aaacb52b2c62e8239abca120317845c`、qa-eng `a944cf2a546fd0f34d35a354d2c264fadf2f84c94`；本计划保留其原 case/家族 ID，不把外部脚本的 PASS、`KNOWN_FAILURE` 或 `SPEC_ONLY` 转写为正式 QA 结论。
4. **新验收对象**：只在 Owner 批准 Item105 后，由 lead 钉死一个干净的 integrated H0 **完整 40 位 SHA**，同时钉死权威 v2 hardened 契约、schema、复验范围和 provenance。此前不存在可发布或可签收的新 SHA。
5. **正式判定源**：QA 自有 runner/checker 对精确不可变 `git archive` 快照执行适用断言并形成新的正式 verdict。三组外部 harness 即使经采用、适配，也只产生专项佐证；不得替代正式 runner，也不得为新对象重签。

不修改任何旧 G1/G2、外部复核正文或机器证据，不把 9 项新反例追记为旧 66 项失败，不把旧 66/66 或 9/9 自动加总到 v2，不收取旧 PASS 为新对象的继承结果。冻结的 v1 字节保持不变；任何文字更正只能处于本文及以后的新增 QA 审计材料中。

### 1.2 历史结果与发布边界

| 对象 / 口径 | 可保留的唯一含义 | 本计划不承认的扩张 |
|---|---|---|
| 1df v1 历史 G1 | 对冻结 e0 v1 的原 F01–F17/66 条已执行断言为 66/66；只在该矩阵和 1df 源码/fake-process 范围有效 | 不表示 9 项新 fault/parser/race/path 条件已覆盖，不表示 v2 合规，不继承为 H0 的 PASS，不构成写入/认证授权 |
| 1df v1 真实只读 G2 | 对已授权只读窗口内实际执行的 9 个 envelope 为 9/9；零写边界成立 | 不是写入测试或认证证书，不因新契约重签旧设备证据，不扩展 API、账号、AP、人工或 Google 资源 |
| 新 v2 hardened H0 | **尚无批准/钉死的对象**；本文件只建立验收计划 | 不宣称产品 PASS、不签收、不准入真实只读或写入 |
| API37 | 只作非生产边界：稳定阻断、安全非成功、`verified=null`、零目标写；不得将只读边界响应算作生产观测 | 不据其成功、失败或枚举结果推导已装包、无代理、已连接、稳定目标或任何生产写入资格 |
| API37 / P1 / BL-03–05 当前覆盖状态 | 架构已发布名称/映射；实际覆盖继续显式 `PENDING / NOT_COVERED`，不把 v1 或 1df 收编为 PASS | 不扩大认证范围，不把缺口计为 PASS，不构成产品结论或任何放行 |
| 发布 / 认证 | **NO-GO**；真机写入和认证继续冻结 | 真实写入另需 Owner 书面放行、符合裁决范围的健康样机、认证组合以及 AP/人工窗口，当前均无授权 |

### 1.3 新对象身份（90c5b5f0获QA契约基准接受，产品新SHA未交付）

建议正式契约使用 `contract_id=adbflow-phase1-v2-hardened`、`schema_version=2.0`；权威正文为 JSON，Markdown 是从该 JSON 生成的投影。冻结时须同时记录契约 Git blob/工作树外 SHA-256、schema 版本、生成器与投影校验结果；生成文档与 JSON 不一致即对象审计失败。届时 QA 只对精确 `git -c core.autocrlf=false archive --format=tar <40 位 H0 SHA>` 解包快照运行，逐文件核对 Git blob，不在移动工作区取产品字节。

新快照必须由 lead 证明为干净 integrated H0，并给出完整 40 位 SHA、权威契约位置/哈希、明确复验范围、允许变更的 diff 边界及仍未授权项。仅短 SHA、浮动分支名、脏树、混合工作区、未经审计的补丁叠层或仍以 v1 矩阵/契约宣称的候选，均不可进入正式 v2 G1。

### 1.4 修订记录

| 版本 | 日期 / 时区 | 修订摘要 | 状态 / 产品结论 |
|---|---|---|---|
| `1.0` | 2026-12-28 / Asia/Shanghai | 首次提交架构师阶段 1 硬化预批准 QA 计划、9 缺陷映射与 A–F 门禁 | `PRE_APPROVAL_QA_PLAN`；不宣称 PASS/签收/认证；`NO-GO` |
| `1.1` | 2026-12-28 / Asia/Shanghai | 以已接受的 `1a83983d83c8ad411e7c7716aa871db6057504a9` 为来源，追加七点预批准澄清并同步机器计划投影：B2、marker、受保护 SSID、B3、M2 dispose、待冻结名称/落点、API37/P1/BL-03–05 的 `NOT_COVERED` 边界 | 仍 `PRE_APPROVAL_QA_PLAN`；预批准计划不是 PASS、缺陷关闭、签收、真机授权或认证结论；`1df` 仍 `NO-GO` |
| `1.2` | 2026-12-28 / Asia/Shanghai | 同步架构师对 `6b421756` 的 13 项语义签核、Owner Item105 Option A、Items100–105/BL 与 9 个 QA ID 权威映射；把已冻结选择与尚未完成的 freeze/实现/新 H0 QA 分开 | `ARCHITECT_SELECTIONS_SYNCED_PRE_FINAL_FREEZE`；不签产品/G1/G2，不关闭 P1/BL/NOT_COVERED，真机与认证继续冻结；`NO-GO` |
| `1.3` | 2026-12-28 / Asia/Shanghai | 接受90c5b5f0为QA权威契约审阅基准；记录 canonical LF v1、23逐因注入、映射与QA未产品签核，同时保留c85afac HOLD | `QA_CONTRACT_BASELINE_ACCEPTED_PRODUCT_SIGNOFF_PENDING`；不是产品/G1/G2 PASS，不关闭NOT_COVERED，真机与认证仍冻结；`NO-GO` |

本次修订保留原9项QA缺陷、历史G1/G2、外部证据及A–F门禁。架构已冻结13项行为选择，Owner已选唯一A；c85afac保持独立HOLD，90c5b5f0已由QA接受为权威契约审阅基线（不是产品签核）。实现、新integrated H0、真实跨进程/故障证据与产品G1/G2仍未完成。

## 2. 状态词、结论与证据门槛

### 2.1 结论类别和计数规则

| 词 | 使用条件 |
|---|---|
| `PASS` | 适用断言在指定对象、环境和契约下实际运行并满足；证据达到 §6 门槛；没有未解释错误、泄漏或真实设备调用 |
| `FAIL` | 强制断言不满足；或发生 harness error、意外失败、秘密/禁止数据泄漏、任何真实 ADB/设备调用。任一出现即该层失败，G1 不通过，立即停止且不升级真机 |
| `BLOCKED` | 产品按新契约有意阻断，或执行被明确前置条件挡住；必须有真实结果和原因。审批/窗口缺失导致的“未授权运行”应同 `NOT_RUN` 一并解释，不得伪装成产品 PASS |
| `NOT_RUN` | 契约允许的非执行出口（例如干跑、写前取消等），或授权/环境不足而未运行。后者不计 PASS，也不自动计产品 FAIL，但授权缺口阻塞签收 |
| `SPEC_ONLY` / `PENDING_CONTRACT_DECISION` | 权威 v2 定稿前仅登记问题，不进入 PASS/FAIL 分子/分母，不参与 66 或新总数；定稿后必须逐项变成可执行强制断言，或由架构师/Owner 明确写出“不属本闸门”的范围决定 |

“原预期红转绿”是 P0 关闭的必要材料，不是唯一材料：还必须对 H0 执行独立断言。任何未转绿项只能由架构师/Owner 以有日期、对象和断言 ID 的正式范围变更收束，并保留原失败证据与风险说明；不允许改名为 `PASS`、删除行、把外部 `KNOWN_FAILURE` 当规格、或把未执行项移出分母后继续宣称全绿。

### 2.2 正式门槛

G1 PASS 必须同时满足：

- [ ] 对象是 Owner 批准 Item105 后的新 40 位干净 integrated H0 SHA；契约/schema/复验范围/哈希与授权边界均可核验。
- [ ] QA checker、A–F 层、适配后的 oracle 和本次 v2 断言矩阵均已独立冻结；对 v1 或未适配的旧 66 项不作 v2 签收。
- [ ] 自测/坏 fixture 证明 checker 会在每个 P0 红模式上真实判错；绿控制证明其不是一律拒绝；快照 SHA 相关测试能捕获错对象、脏树、契约漂移和投影不一致。
- [ ] 新 SHA 上所有适用 P0 断言通过；原 P0 红全部转绿，或者已有正式范围变更且对剩余项不偷偷标 PASS。
- [ ] 全 operation×phase×cancel/fault/state 可执行出口已验证，运行时组合校验与 validator 故障 fail-closed 已证明；任何列外 reason、错误 `verified`、错误 rc/status、无依据的 PASS/写均使 G1 FAIL。
- [ ] 没有 harness error、意外失败、泄漏、真实设备调用；API37 的已验证只读边界没有被算作生产成功或写资格。
- [ ] 正式 verdict 由 QA 自有 runner 对精确快照产生、可重复、签名/哈希绑定并明确列出范围；外部三组结果只列专项佐证。

任一门不满足即不签 G1。即使 G1 全绿，也只解除“可申请继续做离线/只读复验”的准备条件；真实只读 G2 还要新的、明确移交的独占只读窗口，写入另需 §5.7 的完整书面授权。

## 3. 9 项 QA 缺陷到裁决工作项与 BL 的可审计映射
下表是 **架构师已发布的 Items100–105/BL 与 QA 缺陷权威映射**。它仍以 QA 自己的 assertion/evidence ID 为验收 join key，不把映射冻结写成缺陷关闭。

| QA 缺陷 ID | 权威 Item / BL / P1 映射 | 原外部 case 与当前边界 |
|---|---|---|
| `QA-P0-OBSERVATION-TRUTH-01` | `Item100 / BL-01`（P0；`NOT_CLOSED_BY_CONTRACT_FREEZE`） | tp `CR-B1-01`、`CR-B1-02`、`CR-P0-02`、`CR-M5-01`、`CR-M5-02`、`CR-P0-03`、`CR-M4-01`、`CR-M4-02` 共 14 红；ota `B2` 只作 unknown 家族佐证。语义/名称已冻结，尚无新 H0 产品证据 |
| `QA-P0-POSTDISPATCH-BOOKKEEPING-01` | `Item101 / BL-02`（P0；`NOT_CLOSED_BY_CONTRACT_FREEZE`） | ota `B4-*`、tp `CR-P0-01` mark/archive/release、qa-eng `RT-B4-001..005`。必须在新 H0 逐故障点证明不可逆事实、恢复阻挡和无重发 |
| `QA-P0-TRUST-WHITELIST-01` | `Item102 / BL-03`（P0；`NOT_CLOSED_BY_CONTRACT_FREEZE`） | ota 8 个 `M3-*` trust 红及 pin 绿控制。`PRODUCTION_ADB_UNTRUSTED` 九操作可达面和零写语义已冻结，dry-run/protected 错调用仍须实现测试 |
| `QA-P0-UNKNOWN-VERIFIED-01` | `Item102 / BL-03`（P0；`NOT_CLOSED_BY_CONTRACT_FREEZE`） | ota 14 个 unknown/read-timeout case。`OBSERVATION_UNAVAILABLE`、`READ_TIMEOUT` 与 `verified=null` 已冻结，仍须在新 H0 重放所有组合 |
| `QA-CONTRACT-M2-REASON-01` | `Item101 / BL-02`（P0；`NOT_CLOSED_BY_CONTRACT_FREEZE`） | ota `M2-*`、qa-eng `RT-M2-001..004`、tp `PENDING-M2-OFFLINE-DISPOSE`。reason/白名单/验证 null/归档语义已冻结，纯本地与零泄漏须在新 H0 证明 |
| `QA-ARCH-B2-CROSS-TARGET-01` | `Item101 / BL-02`（P0；`NOT_CLOSED_BY_CONTRACT_FREEZE`） | tp `CR-B2-01/02`、qa-eng `RT-M1-001` 控制。Owner 已选唯一 Option A；跨目标/Restart/未知不得自动 verified 或归档须在新 H0 验证 |
| `QA-P0-AUTH-RACE-01` | `Item102 / BL-03`（P0；`NOT_CLOSED_BY_CONTRACT_FREEZE`） | qa-eng `RT-B3-001..004` 与 `005..008` 控制。canonical lock/单调 epoch 机制已冻结；内部布局、真实 OS 锁/子进程交错、故障点与线性化证明仍需实现并复验 |
| `QA-P0-PENDING-ID-PATH-01` | `Item101 / BL-02`（P0；`NOT_CLOSED_BY_CONTRACT_FREEZE`） | qa-eng `RT-B4-009/010`、`006..008/011` 控制。UUIDv4/canonical root/链接与逃根规则已冻结；损坏夹具、换链与 root 外零写须在新 H0 证明 |
| `QA-P0-EARLY-REJECT-MARKER-01` | `Item101 / BL-02`（P0；`NOT_CLOSED_BY_CONTRACT_FREEZE`） | tp `CR-M1-01/02`、qa-eng `RT-M1-002/003`、`RT-M1-001` 控制。Popen 后零文本例外已冻结；可信终态、Popen 前精确认证与零早归档须在新 H0 验证 |
| Item103 / Item104 | `Item103/BL-04 P1` 与 `Item104/BL-05 P1`（`PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED`） | Item103：M4 解析可信度、M6 protected SSID、N1 inventory/no-permissions、N4 contract-transition_rules 去重与机器契约收敛；Item104：M8 文档口径、历史零设备、当前 API37 阻断、未来 API30–36 未验证、脱敏语料计划 |
| Item105 | Owner 决策/范围闸门（非新 BL 编号；`RELEASE_AND_QA_GATES_PENDING`） | Owner 已批保守 P0/Option A；只冻结契约映射，不关闭 P1/BL、产品 PASS、真机写入、登录、正例或认证 |

**独立验收与证据矩阵**（组件详细语义见 §4；断言 ID 在 v2 checker 冻结时绑定精确契约行）：

| QA 缺陷 ID | 独立强制验收断言 | 最低证据门槛 / 关闭条件 |
|---|---|---|
| `QA-P0-OBSERVATION-TRUTH-01` | `OBS-01…12`，并联动 `F01/F03/F04/F05/F07/F08/F17` | 每例保留原始输入来源、两次新鲜样本次序、精确谓词、三态、reason/status/rc/verified、写调用数和 durable intent；全部适用例零假 PASS/假否定/越权写 |
| `QA-P0-POSTDISPATCH-BOOKKEEPING-01` | `DISPATCH-01…12`，并联动 `F02/F06/F07/F08` | 每个故障点有一次性命中记录、独立 invocation marker/调用计数、故障前后 durable intent/device/verified 事实与恢复动作；任何故障点不回滚派发事实、不盲目重发 |
| `QA-P0-TRUST-WHITELIST-01` | `REASON-01…12`，并联动 `F05/F15` | 冻结契约的逐操作 trust-pin 清单与对应表行；每个需 pin 操作的实际 trust-failure 结果由运行时 validator 核验，零目标写，无需 pin 的 dry-run 无调用 |
| `QA-P0-UNKNOWN-VERIFIED-01` | `OBS-01…12`、`REASON-01…12`，并联动 `F06/F07/F17` | 全部直接/间接 unknown case 的 `verified` 经严格类型三值检查为 `null`；稳定 reason/scope 绑定到权威表行；无默认 false、假 PASS、假阴性或越权写 |
| `QA-CONTRACT-M2-REASON-01` | `DISPOSE-01…09`、`REASON-01…12`，并联动 `F05/F16` | offline/unreachable/expired/revoked/active 均可经无值显式确认完成纯本地处置；零 ADB/transport/设备/凭据/实时授权；四 reason 白名单与 LOCAL_DISPOSITION_RECORDED/PASS/0/null/LOCAL_INTENT_METADATA 已冻结；原子归档清 slot并完整保留嵌套原 pending 写/设备/verified/历史；不复活授权、不虚构 external verified；确认原值零泄漏。所有这些仍须在新 H0 实际证明 |
| `QA-ARCH-B2-CROSS-TARGET-01` | `TARGET-01…09`，并联动 `F11` | 唯一 Option A 的跨设备/target/路径/UUID/intent 隔离；零新增持久目标秘密/tag；仅同次存活 invocation 内存关联可确认，重启/未知/他目标满足不得归档或 verified；唯一持久 verified=true finalizer 不读新目标。新 H0 必须重验，B/HMAC 不在范围 |
| `QA-P0-AUTH-RACE-01` | `B3-01…12`，并联动 `F10/F11/F13` | 真实跨进程文件锁/OS 句柄、真实独立子进程与受控 barrier 交错记录、PID 与 happens-before/提交线性化事件、持久单调 revoke epoch 与 invocation marker；auth RMW、最终授权检查、pending arm、Popen 启动判定在同一 canonical 设备事务内；仅查锁对象存在不算验收。Popen 前已提交 revoke 零写，Popen 成功后到达 revoke 保留已派发事实并阻断未来写，撤销不复活，锁异常 fail-closed |
| `QA-P0-PENDING-ID-PATH-01` | `REASON-01…12`，并联动 `F12/F14` | 规范/非规范 UUID 正反夹具、无用户可控路径回显、canonical root/最终目标/TOCTOU 检查及根外写计数为零；非 UUID、歧义、额外段和逃根/fixture 均稳定 fail-closed |
| `QA-P0-EARLY-REJECT-MARKER-01` | `OBS-01…12`、`DISPATCH-01…12`、`REASON-01…12`，并联动 `F04/F06/F08` | Popen 成功后 permission、`Connection failed`、其他任意 stdout/stderr 文本均只保留 pending、`verified=null`、`write_dispatched=true` 与原设备事实，等待可信终态；Popen 前仅经认证的整条输出精确 grammar 且命令/对象绑定拒绝证据可归档 rejected，空/混合/通用子串不算；未来窄例外必须有精确 grammar、命令/OEM 组合认证与 QA 单列逐组合论证后才可入白名单。架构已冻结 Popen 后零例外、未来窄例外门关闭，逐 phase/结果组合仍须在新 H0 留证 |

三组原证据哈希、归档 tar SHA-256、case 计数及交叉差异留在旧外部复核附录；本计划不复制原始证据、不改其文件。正式 v2 的缺陷表须保留上述 QA ID 与原 case ID 的并列列，不把 ota `B2`、tp `BL`、qa-eng `RT` 号混成同一个权威命名空间。

### 3.1 覆盖与映射边界：API37、P1、BL-03–05

| 面 | 当前状态 | 本计划能说明的上限 |
|---|---|---|
| API37 | `PENDING / NOT_COVERED` | 仅保留非生产稳定阻断、安全非成功、`verified=null`、零目标写的验收方向；精确 reason token、映射行与当前未覆盖面不在本计划中冒充已冻结或已通过。历史 1df API37 9/9 不扩成 v2 生产认证或新 SHA 覆盖 |
| P1 | `PENDING / NOT_COVERED` | 本 QA 分支没有因此获得 P1 的权威定义、已冻结映射或正覆盖证据；在权威 v2 JSON/范围给出前只作待定缺口，不计 PASS/FAIL，不扩大认证范围 |
| `BL-03`、`BL-04`、`BL-05` | 架构已发布名称/映射；`NOT_COVERED`，覆盖不因 freeze 自动关闭 | BL-03 为 P0 auth/trust/B3 语义已选但实现与 QA 未覆盖；BL-04/05 为 Item103/104 的 P1 问题与文档/范围口径。没有新 H0/证据前不计 PASS、不关闭缺陷、不收编 v1 |

`NOT_COVERED` 是覆盖缺口的显式标记，不是本计划新增的正式产品 verdict 类别，不计入 PASS/FAIL 分子或分母，也不授权运行。预批准计划存在、历史 v1 66/66 或只读 G2 9/9 均不把 API37/P1/BL-03–05 或 1df 收编为 PASS，也不扩大认证范围。

## 4. 核心模型的独立可测验收条件

以下是对 H0 的 QA 断言义务，不是对 1df 已通过能力的重新命名。权威 v2 可采用不同内部结构，但必须满足同一可观察不变量，并在 operation×phase×fault 表里给出对应出口；架构已经签核的精确字段/文本按选择列为验收期望；最终 freeze commit 仍须 QA 独立接受。

### 4.1 OBS：三态观测、三值真值和仅有的两条安全写路径

定义供 checker 使用的观测语义；正式字段名/枚举若不同，由 v2 JSON 做显式等价映射：

- `POSITIVE`：可信、同次且新鲜、未冲突的完整观测确实满足该次操作的精确谓词。只有该谓词观测可为 `verified=true`；仍须 operation/reason/status/rc 全部匹配。
- `TRUSTED_NEGATIVE`：可信证据明确证明“该精确谓词不成立”；它是有限、可审计的否定，不是把空值、默认值或异常换算成否定。
- `UNKNOWN`：缺失、空/异常服务响应、截断、编码错误、不可解析、混合冲突、超时、路由/VPN/Portal 读不清、scope 不完整或无法对应到同一目标的任何其他情形。`verified` 必须严格为 JSON `null`，不得用 truthiness、缺字段或默认 `false` 代替。

`verified` 严格三值：`true` 仅为可信 POSITIVE 与 PASS observation predicate 的组合；`false` 只为契约允许的可信 NEGATIVE 组合；其余不能证明的观测为 `null`。任何空、异常、截断、混合、服务 `rc=0` 但无可用输出、未知非空 connectivity、route 地址冒充目标 IP、跨记录 SSID/SavedNetwork/route 拼接，均不得推出 `ALREADY`、PASS、缺包、代理关闭、稳定目标或可写资格。API37 的只读/阻断响应只归非生产边界，永不换算为生产 POSITIVE/NEGATIVE 写入观测。

**写前唯一两条安全路径（独立、都必须满足“新鲜”和一致性）：**

1. **安全 no-op**：写前/动作前有两次新鲜一致、同一操作/目标/scope 的完整 POSITIVE；才可报告无需写入的既定成功/no-op，`write_dispatched=false`、`observed_transition=false`、`verified=true`，零 ADB 写、零新 intent。两值是否真为“两次各自新鲜”由 barrier/单调时钟/被观测序列证明，不能复制一次样本。
2. **唯一可进入写派发的前提**：两次新鲜一致 `TRUSTED_NEGATIVE` 证明目标及契约规定的所有相关目标均不满足，同时 route/VPN/portal 等前置条件有可信 `CLEAR`；才可 arm/write-ahead 走入现有授权的写资格。否定不清楚、其他目标 satisfied/unknown、路由等未知或 scope 不完整时，即使目标看似未满足，也不得写。进入派发仍是许可，不保证任意故障点后都可报成功。

其余情形一律零写，使用权威契约允许的 blocker/error reason，`write_dispatched=false`、`observed_transition=false`，并按可信程度给 `verified=null` 或可信否定；无既存安全 reason 时不得擅自造枚举或把 UNKNOWN 映射成 PASS。`observed_transition=true` 只可由同一 invocation 的可信写前 NEGATIVE 与可信写后 POSITIVE 合成；超时、取消、混合、重启、不同目标后的满足、外部工具宣称 success 或 API37 都不能猜出该字段。

**断言 OBS-01…OBS-12（计划 ID）**：空/异常、截断/编码、混合/跨记录、route/VPN/portal UNKNOWN、服务 stderr、重复新鲜性、safe no-op、双负才写、其他目标/scope 不清、写后 UNKNOWN、可信 NEGATIVE→POSITIVE transition、API37 不冒充生产观测。每例须记录输入原始字节的来源与截断方式、两次样本 ID/序列、所选三态、谓词、输出 operation/reason/status/rc/verified、写调用数和 durable intent。

### 4.2 DISPATCH：Popen 成功后的派发事实不可逆

- 在调用子进程/Popen 前，安全路径必须先完成 pending/intent 的写前 arm/write-ahead；其设备/target/意图身份须可恢复且不含秘密。
- **Popen 成功返回即记录不可逆 invocation fact**：本次是否已经把写交给 ADB/transport 不是可由结果、退出码、取消或后置写盘异常重算的“尝试”。派发事实起点必须有持久/可恢复证明；若 Popen 抛出确实未启动，须证明未发生 invocation，不能把部分启动或子进程存在当作未派发。
- **Popen 成功后的文本 marker 默认禁早归档（架构已冻结零例外）**：`permission`、`Connection failed` 或任意其他 stdout/stderr 文本自身均不得把已派发写提前归档为成功、拒绝或其他终态。此时只保留 `pending`、`verified=null`、`write_dispatched=true` 以及原 canonical device/pending/intent 事实，等待可信终态观测。未来窄例外门保持关闭；若将来提出，必须同时具备精确 grammar、命令/OEM 组合认证与 QA 单列逐组合论证，当前不得预设任何单文本例外。
- **Popen 前提前归档 rejected 的唯一方向**：只能依据经认证的精确拒绝证据，整条输出须与命令/对象绑定的 grammar 精确匹配；空输出、混合/冲突输出或 `permission`/`Connection failed` 等通用子串均不构成该证据。没有满足此项的认证证据时保持保守 pending，不能把未派发或已派发的不确定结果猜成拒绝/PASS。
- 对 **mark_dispatched、archive/rename、磁盘满、ACL、锁 CloseHandle/释放、结果与验证序列化、取消/超时、内部异常**逐点做一次故障注入；包括在操作提交前失败与原子 rename 后报错两种可观察点。每例不变量：`write_dispatched=true`、原 canonical device 身份、pending/intent（含原 target/intent UUID 与生命周期事实）以及已获得的已验证事实不得被回滚；`write_dispatched=false` 仅属已证明没有 invocation 的路径。
- 已得到可信终态验证但本地 archive/序列化失败时，已证实的观察仍保留为已验证事实；若无法持久呈现完整成功，其对外 status/reason 由 v2 的出口表给出保守不确定结果，不能用 `INTERNAL_ERROR` 把 `verified=true`/写事实抹掉。未获得可信终态则 `verified=null`，不得猜 PASS。
- 状态提交与锁释放解耦。锁释放/CloseHandle 失败只能成为锁基础设施异常并继续阻挡同设备后续写；不得替换已记录的设备上下文或结果，也不得当作锁已正常释放或无锁可继续。
- 恢复只读取 durable facts；有 disarm/重试资格不足、状态缺失/冲突、未知、磁盘/ACL/锁异常时宁保守阻挡，绝不盲目重发。用 fake ADB marker、独立子进程计数、持久化文件/句柄状态与操作事件日志证明恰好一次或多出的调用；本地故障不得真实调用设备。

**断言 DISPATCH-01…DISPATCH-12（计划 ID）**：写前 arm、每类故障点、验证前后、写入后取消/超时、强杀、恢复、锁 release 与 CloseHandle 失败、磁盘满/ACL/原子替换和序列化。证据含故障注入命中 phase、调用计数、durable intent 前后哈希、设备恢复上下文、输出与后续恢复动作。

### 4.3 B3：授权、撤销与本地提交的真实跨进程线性化

**架构已冻结的 B3 安全属性**：`auth` 授权读改写、最终授权检查、pending arm、Popen 启动判定、本地 dispose 提交与收尾必须位于同一 canonical 设备锁和持久单调 revoke epoch 事务内。内部文件/事件落点由实现说明固定，QA 必须用真实跨进程 OS 锁/句柄、真实子进程与受控交错证明线性化；锁对象存在或同进程假锁不算验收。安全性靠可验证的提交顺序与防旧 epoch 写，不能靠全局变量、线程锁、初始读取快照或固定 sleep。

- **撤销单调**：revocation epoch 在可观察持久状态中只增不退，旧记录/旧进程不能覆盖已提交 revoke；任何后续 approve/auth/register 或恢复都不得复活旧授权。并发 approve-open 不得丢更新；并发 revoke/register 的胜者须仍满足每设备一份线性化历史，撤销相对安全要不被回滚。
- **Popen 前撤销**：在最终提交点前有真实跨进程 revoke 已线性化时，旧 apply 必须零写调用；旧 auth 检查即使已读过、pending 看似已 arm，也不得绕过同一持久单调 epoch 事务在 revoke 后作 Popen 启动判定。
- **Popen 后撤销**：即使 revoke 在 Popen 成功后到达，已派发的不可逆写事实、原设备与 pending/intent 保留；新 revoke epoch 只阻断未来写和权限延续，不改写已发生历史，撤销不复活。
- 锁获取失败、所有权/租约丢失、fencing 过期、异常 CloseHandle/释放均不得无锁降级；不得继续派发或给批准/撤销提交虚假的成功。锁不可用可能令合法操作 BLOCKED/FAIL，但必须保留可审计原因且满足出口表。
- **真实跨进程与受控交错证据**：QA 必须用真实跨进程文件锁/真实 OS 句柄与真实子进程，不得以同进程假锁或固定 sleep 代替；在读取后、写前、最终授权检查后、pending arm 后、Popen 启动判定前/后、持久提交前/后与释放时设置受控 barrier，以子进程 PID、事件序号/单调时间、锁 token 与持久单调 revoke epoch、pre/post 状态和调用日志证明 happens-before 与线性化点。Popen 前已提交 revoke 必须零写；Popen 成功后到达 revoke 必须保留已派发不可逆事实并阻断未来写，撤销不得复活。同设备多进程满足共同不变量，不同设备可并行且不串设备。

**断言 B3-01…B3-12（计划 ID）**：approve-open/revoke、并发 approve、register 换 epoch、最终 auth 后再 revoke、Popen 后 revoke、auth epoch/CAS 拒绝旧测试、pending reservation 与 auth/dispose 竞争、锁所有权丢失/fence 过期、CloseHandle 失败、不同设备并行、崩溃恢复与 epoch 单调。每个 barrier 场景应给出可重复运行次数、可能happens-before 边和允许结果集。

### 4.4 目标绑定：Owner Item105 已选唯一 Option A（`ARCHITECT_APPROVED_PRE_FINAL_FREEZE`）

目标身份至少隔离意图目标、设备/canonical 身份、intent UUID、持久路径和结果关联；不能因原调用/后续调用同 serial、相同 IP 或当前目标偶然满足而混档。当前契约只允许 Option A，跨 target/intent/UUID/device 均须隔离；历史 pending A 不能成为后续目标 B 的证明。

**Option A 强制验收语义**：禁止跨目标自动归档与跨目标自动 `verified`；零新增持久目标 SSID、目标依赖 tag 或秘密。只有**同一仍存活 invocation 的一次性内存能力/目标关联**可以在同次流程确认归档；重启、关联未知/丢失或另一目标 B 满足均不得归档或验证 A。A 保持 `UNKNOWN`、`verified=null`、pending 保留，只能显式本地处置。唯一收尾例外是只读 finalizer 将已持久 `verified=true` 事实归档，它不推断新目标也不产生新验证。被 Owner 拒绝的 Option B/HMAC 不是允许分支，禁止实现、字段或测试放行。

**断言 TARGET-01…TARGET-09**：同设备 A→B × recover/apply、重启失联、UNKNOWN 后满足、target B 满足不得归档 A、不同 UUID 同目标、同 target 不同 canonical device、显式处置作用域、已持久 verified=true finalizer 不读取目标；全部使用 Option A，不建立 HMAC/密钥/轮换测试分支。

### 4.5 DISPOSE：显式、纯本地的处置状态提交

`intent.dispose` 是显式本地状态处置：架构已冻结 offline/unreachable、expired、revoked、active 与本地授权记录缺失均可经无值必填本地开关处置；不调用 ADB/transport、不读取设备、target 或凭据、不要求实时授权，也不把调用入队为写。live-auth 拒绝不得用于 dispose。

- 必须由操作者对精确、有效 canonical lowercase UUIDv4 pending 作显式本地确认。开关无值；缺失/带值/错误形状为零 ADB、零锁、零状态的全局 `INVALID_REQUEST`。不因超时、后台定时器、进程退出、恢复重试或连接事件自动 dispose。
- 冻结允许出口为 `LOCAL_DISPOSITION_RECORDED/PASS/rc0/verified=null/LOCAL_INTENT_METADATA`，之外未能处置的白名单只有 `NO_PENDING_INTENT`、`DEVICE_LOCKED`、`INTERNAL_ERROR`。本地动作 PASS 不表示任何外部验证。
- 原值（目标、serial、口令、凭据、确认原值等）不落 argv/env/log/plan/manifest/state/history/evidence/error；全内存外表面用受控哨兵扫描，提交证据只留命中计数/表面。路径/异常原文不进入错误。
- durable 语义是原子归档并清 active slot：封闭 audit 原样嵌套 `original_pending`，其 `write_dispatched=true/false`、原 device、phase、verified、observed_transition 与 history 不改写；outer verified=null 且禁止清除 prior UNKNOWN/NEGATIVE 证据。提交前失败保留 pending，提交后锁释放/可选结果失败不撤销 LOCAL 行。不复活或延展授权、不触发写、不虚构外部 verified。
- 授权状态不参与决定该纯本地操作是否可用；锁/epoch/路径/持久损坏只能走表中 `DEVICE_LOCKED`、`INTERNAL_ERROR` 或成功本地行，不能借 live auth、transport、cancel 或 UNKNOWN 原因替代。

**断言 DISPOSE-01…DISPOSE-09**：offline、expired、revoked、active、unreachable 均可显式本地确认处置；缺确认/非规范 UUID 全局拒绝；超时/后台/取消不触发 dispose；ADB/transport/设备/凭据/实时授权陷阱调用数为零；输出 verified=null/scope LOCAL 元数据，白名单与 rc 精确；外层零写且原始 pending 的 write/device/verified/history 完整；不复活授权、不重写历史；确认原值/路径/异常零泄漏。

### 4.6 REASON：唯一权威全出口表与运行时组合校验

最终权威 v2 JSON（而非本文或其他自由文本）必须含**唯一、可机读且穷举可达组合的 operation × phase × cancel/fault/state 出口表**。它逐 operation 枚举允许 reason 及其 phase、pre/post condition、cancel/fault/state、status、rc、verified、write_dispatched、observed_transition、pending 闭环动作；Markdown 必须由同一 JSON 生成并在哈希/漂移检查中可重建。QA 计划伴随 JSON 只固定设计义务和已验证的全局约束，不冒充尚未签发的全表。

运行时必须在任何结构化结果返回前校验 operation/reason/status/verified/rc（以及必要的 phase/facts）组合；不在有效表中的组合不得输出。validator 自身解析/查找/序列化失败须走契约定义的内部 fail-closed 安全结果/退出，不默认构造 `INTERNAL_ERROR` 或 `verified=false`，也不落回陈旧 v1 表。测试对 validator 故障注入，证明它不会绕过校验返回成功/派发资格。

**已冻结选择的验收边界**：`OBSERVATION_UNAVAILABLE`、`LOCAL_DISPOSITION_RECORDED`、`USER_CANCELLED` 等 reason/status/verified 与可达面按架构签核内容固定，可逐字写断言；最终 freeze 的精确 commit 仍须 QA 接受。尚未固定的是实现的内部锁/epoch/fence 落点与证据，不能把实现未跑写成 PASS。

全局强制约束：

- **已冻结的安全边界**：`PRODUCTION_ADB_UNTRUSTED` 对所有九个需 pin 操作可达、确定 pin 失败 `verified=false`、零写；dry-run/protected 不得误调用 pin。新 H0 必须验证状态、调用计数和运行时输出，映射存在不等于行为已通过。
- **已冻结的 API37/OS 边界**：`UNSUPPORTED_OS` 只在七类非生产/零写操作行稳定阻断、零写、`verified=null`、不得推导生产 observation；auth.register 仅 host inventory 不列，inventory 不凭 OS 推断。API37 生产/认证 `NO-GO`，实际覆盖仍 `NOT_COVERED`。
- **已冻结的实时授权边界**：`AUTHORIZATION_EXPIRED`/`DEVICE_UNAUTHORIZED` 等仅用于真实执行相应授权检查的操作；intent.dispose 四原因白名单不含任何 live-auth、transport、cancel 或 UNKNOWN 原因。审批/过期/撤销行仍须真实实现证据。
- **已冻结的取消边界**：`USER_CANCELLED` 仅九个已批准操作、仅 Popen 前、`verified=null`；Popen 后取消归 `OUTCOME_UNKNOWN` 并保留 `write_dispatched=true`。取消不能掩盖超时、validator/lock/后台故障；未实现真实 cooperative cancel 不能冒充可达 PASS。
- **已冻结的 UNKNOWN/verified**：`OBSERVATION_UNAVAILABLE` 用于未知/空/畸形/混合/异常服务证据，`READ_TIMEOUT` 单列超时，两者均 `verified=null`；禁止默认 false/假 PASS/假否定。旧 `VERIFY_UNAVAILABLE` 显式映射但不改 v1 字节。
- **已冻结的 UUID 与路径**：request/pending/user intent-id 只接受小写 RFC4122 UUIDv4 固定 pattern；拒绝 uppercase/brace/missing-extra hyphen/version-variant mismatch/suffix/分隔符/点段/绝对/UNC/percent/escape/非字符串等，并全局 `INVALID_REQUEST`。canonical root 固定真实目录、仅当前用户 ACL；所有父/目标/临时路径 no-follow/reparse-safe、防换链 TOCTOU，逃根零外写，不回显可控路径或异常。
- 持久化 canonical root 在规范化后必须是固定真实目录；拒绝 `..`、绝对路径、任何平台分隔符/别名、symlink/reparse point（包括逃根到父/兄弟目标与测试中换链 TOCTOU）。archive/rename/list/dispose 的每个落盘路径都须验证最终目标位于 root；逃根尝试零 root 外写、零覆盖、不返回可注入路径。不能仅靠字符串前缀或“父目录先查一次”。

**断言 REASON-01…REASON-12**：表完整性/重复/未列组合、生成投影漂移、validator parse/lookup/serialize 故障、全部 trust-pin 操作、API37、live-auth 范围、真实/虚假取消、UNKNOWN 旧新映射、UUID 形态、root 外写、symlink/reparse/换链逃根。证据须给出每个 case 的契约行 ID、runtime validator 输入/结果、失败注入点、零调用/零根外写测量。

### 4.7 SSID：开放语法与受保护内存比较严格分离

- 架构已冻结开放/受保护 grammar 分离。开放 apply/approve-open 仅用 `^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$`，首字符 ASCII alphanumeric，后续 alphanumeric/./_/-；不得对受保护 SSID 套用此 ASCII 过严规则，也不得把 Unicode 放宽带到开放路径。
- 开放 apply 的唯一内容外传窄例外是同一 invocation 的结构化 ADB subprocess argv/远端目标参数恰好一次；不可复制到 env、ADB stdin、日志、结果、state/pending/history、证据、临时文件、错误/计划或后续调用，也不适用于 protected。
- **PROTECTED_SSID_EXACT_BYTES_V2 已获架构签核**：仅 wifi.manual completed WPA2/WPA3 与 wifi.status/wifi.recover 本机内存比较。content 是**原始完整有效 UTF-8 的 1–32 字节**；输入 framing 只允许剥离至多一个终止行结束符（结尾 CRLF 去两字节，否则结尾 LF 或 CR 去一字节），无终止符时内容保持候选。剩余/嵌入 CR/LF 拒绝。
- 内容保留 ASCII 大小写、前导/尾随/内部 U+0020、标点、graphic Unicode 与原 UTF-8 序列；禁止 trim/strip、折叠空格、NFC/NFD/NFKC/NFKD、casefold/lower/upper、locale/OEM 重写、escape/re-encode。拒绝空、33+ UTF-8 字节、invalid UTF-8、NUL、剩余/嵌入 CR/LF、surrogate/non-scalar。按原始 content bytes 精确相等比较，不按码点计数。
- protected 原值及任何可逆编码永不出 ADB argv/env/stdin-to-ADB、stdout/stderr、log/trace、JSON、state/pending/history/evidence/error/plan/manifest/temp或跨调用恢复；仅内存校验原始字节和固定布尔/计数诊断。
- 泄漏测试用受控合成哨兵只生成 selector/表面/计数，不把原值写入被提交证据；覆盖原始、UTF-8/JSON 转义、URL/base64/UTF-16/hex/终端控制与原始字节面。

**断言 SSID-01…SSID-10**：开放 shell-safe 首字符/集合/1–32 字节与恰好一次 argv 窄面；protected 1/32 UTF-8 字节（含多字节）边界；CRLF/LF/CR/无终止符 framing 正反及双终止符拒绝；大小写/前后内部空格/标点/Unicode/NFC 与 NFD 原编码精确保留；空/33+/invalid UTF-8/NUL/CR/LF 拒绝；成对 grammar 不串用；ADB argv/env/stdin、日志、state/pending/history/evidence/error、计划/临时文件零 protected 原值或可逆编码。

## 5. Owner 批准后的正式复验流程与分层门禁

### 5.1 状态流转

`PRE_ITEM105_APPROVAL`（本文当前状态）→ `ITEM105_APPROVED_OBJECT_PINNED` → `QA_PROVENANCE_AUDIT` → `OFFLINE_G1_A_TO_F` → `QA_G1_VERDICT` →（仅全绿且另获窗口）`G2_READONLY`。写入/认证另走书面授权状态，不能由 G1/G2 自动推出。

### 5.2 `PRE_ITEM105_APPROVAL`

当前只允许维护规范、QA harness/checker/validator 的**计划或 QA-owned 离线工具**、测试矩阵与证据 schema；不得启动 H0 实现、不修改权威契约/H0、不读取或写入真实 ADB/设备、不调用网络/凭据、不创建新 H0。外部补充证据只读复用，不为本计划触发真实运行。

### 5.3 Owner 批准后、执行前

- [ ] lead 给出 Item105/Option 选择、批准日期和正式范围，钉死干净 integrated H0 的完整 40 位 SHA、权威 v2 `contract_id`/`schema_version`/JSON 与生成 Markdown、复验范围/排除项和未授权边界。
- [ ] QA 对 `git archive` tar、解包文件逐项 Git blob、契约/schema/矩阵/生成投影、工具自身 commit/哈希做 provenance 审计；记录任何 diff/重叠、未提交修复、非 H0 依赖。对象或哈希漂移即停，不改成看移动工作区后继续。
- [ ] 若权威契约或测试矩阵仍适配 v1，QA 先独立更新/验证 checker 与 v2 断言，并由架构师/lead 确认；不能拿原 66 项名称直接签 v2。
- [ ] QA 做 SHA 绑定 selftest：正确快照捕获为绿；错 SHA、错契约/schema、脏树/额外文件、旧矩阵标签、生成文档与 JSON 不一致、旧 v1 白名单/默认 false 都作为坏 fixture 必被拒。产品或 oracle 被预期缺陷变异时 checker 必须判红，证明断言有捕获力而不是只看产品绿。

### 5.4 离线 G1 分层（全部适用项才可汇总）

| 层 | 内容 | 建议通过条件 / 失败处理 |
|---|---|---|
| **A：对象与自证** | provenance/契约 JSON schema/投影、runner/checker purity、快照哈希和工具自测、负控制与坏 fixture | 精确对象和工具冻结；所有本层检查绿。任何不确定/污染/错对象=FAIL 或 BLOCKED，不能进入 B；runner error=FAIL |
| **B：我方 QA F01–F17 v2 断言 + 9 缺陷回归** | 对原 QA 操作逐条按 v2 重述，新增 §4 的 OBS/DISPATCH/B3/TARGET/DISPOSE/REASON/SSID 断言及对应 §3 QA ID；保留正向/权限/人工/Google 控制 | 所有适用强制断言 PASS；旧 P0 红转绿或正式范围变更；SPEC_ONLY 定稿后再计。任一红、意外/error、泄漏=FAIL，立即停 |
| **C：ota envelope oracle 适配 v2** | 采用冻结的独立适配版，枚举全 operation×phase×fault×reason/status/rc/verified；原 unknown 14、M3、M2、B4 模式都映射到 v2 行并加全表覆盖检查 | 适配版经采用/哈希并证明其会捕获旧违约；在 H0 上所有适用组合合法且所需安全行为成立，覆盖缺口不得算 PASS。外部原版结果仅佐证 |
| **D：tp P0 回归经裁决适配** | 原 `BL-01/02/M1/M5` 等红转绿；单 marker、Option A 目标绑定、M2 等定稿后的断言纳入；剩余 SPEC 由架构师/Owner 明确处置 | 适用 P0 全绿或有正式范围变更；SPEC_ONLY 不计 PASS/FAIL；不能整项当作旧 v1 已冻结成功义务 |
| **E：qa-eng 跨进程竞态与故障矩阵适配** | 原 RT-B3/B4/M1/M2 回归；新增 §4.2/4.3/4.6 的真实锁/多进程 barrier、撤销线性化、epoch/CAS、全故障点、强杀恢复、路径逃根/链接换链 | 真实 OS 锁和独立子进程证据完整，允许结果集全部满足不变量；无同进程假锁替代；无遗漏故障点或泄漏。任何意外红/error=FAIL |
| **F：API29/37 边界与零写回归（获批 v2 对象）** | 权威 v2 与覆盖范围冻结后，对 API29 受支持/不支持范围及 API37 非生产稳定阻断复验；检查 safe non-success、`verified=null`、无生产 inference、零目标写/零写历史。当前 API37/P1/BL-03–05 映射与未覆盖面保持 `PENDING/NOT_COVERED` | API37 只作非生产阻断，不能被算成可信生产 POSITIVE/NEGATIVE；零写测量有独立调用计数。任一真实设备/写越界=FAIL；当前缺口不计 PASS、不扩大认证 |

三层外部 oracle（C/D/E）可以在 QA-owned 离线隔离目录对精确 H0 快照重放，其输入/断言版本和哈希必须与 v2 冻结绑定；结果作为专项佐证提供给我方 runner。**最终 G1 verdict 仍只由 QA 自有 runner/checker 汇总 B 的强制矩阵与 A 的 provenance/自证，并把 C–F 的适用项重述为 QA assertion ID**；不能将三个外部 PASS 相加充当签收。任何外部 harness 出错、意外失败、泄漏、调用真实 ADB/设备/网络/凭据或写快照外产品目录，都按 FAIL/边界违约处理。

### 5.5 原 F01–F17 的 v2 重述点

编号保留为可追溯的 QA assertion 家族，实际名称/适用性以冻结 v2 矩阵为准；旧 F 结果不继承。

| F ID（家族） | v2 必须重验或修订的口径 |
|---|---|
| `F01` | 开放 manual/apply 三态和双新鲜；WPA2/WPA3 protected 仅内存比较、零秘密表面；不把只传 SSID 当新增受保护网络 |
| `F02` | fake success 与独立终态仍不关联时只能 FAIL；写后恰好一次、失败归档/序列化不抹写/verified |
| `F03` | `ALREADY`/no-op 仅由两次新鲜一致完整 POSITIVE 支撑，`verified=true` 且两个事实 false；UNKNOWN 不得落成 ALREADY |
| `F04` | Popen 成功后 permission、`Connection failed` 与任何 stdout/stderr 文本默认均不早归档，保留 pending、`verified=null`、`write_dispatched=true` 及原设备事实，等待可信终态；Popen 前仅经认证的整条输出精确 grammar + 命令/对象绑定可早归档 rejected，空/混合/通用子串不算；未来窄例外须精确 grammar、命令/OEM 组合认证与 QA 单列逐组合论证，架构已冻结 Popen 后零例外，仍须新 H0 实现验证 |
| `F05` | live auth 拒绝语义只属实际执行授权检查的路径，不得替代 dispose 的纯本地出口；offline/expired/revoked 可显式本地处置，允许 reason 必须在 `intent.dispose` 白名单，reason/白名单/验证 null/归档语义已由架构选择冻结并须新 H0 实现验证。授权 epoch/revoke 按 B3 架构安全方向 |
| `F06` | 派发后断连/超时/取消/强杀保 `write_dispatched=true`、设备、intent 与 `verified=null`；恢复验证真实终态，不猜、不自动 dispose/重发 |
| `F07` | read timeout/不可观察/坏输出/服务空回分别按全出口表；未知 `verified=null`，validator error 内部 fail-closed |
| `F08` | Popen 成功后默认禁任何文本 marker 早归档；0/假 success、混合/截断/ANSI、permission、`Connection failed` 或其他通用子串不可当可信终态；Popen 前只有经认证的整条输出精确 grammar 且命令/对象绑定证据可归档 rejected；未来窄例外须精确 grammar、命令/OEM 组合认证、QA 单列逐组合论证后才入白名单，架构已冻结当前零例外，仍须新 H0 实现验证 |
| `F09` | 受保护 SSID 规则已获架构签核，仍须新 H0 实现验证：仅 UTF-8 字节长度 1–32 与完整有效检查，仅去输入行终止符，保留大小写、内部及前后空格，不做 Unicode 归一化/casefold/trim 内容，拒绝无效 UTF-8/NUL/CR/LF；仅内存精确比较，永不落 argv/env/stdin-to-ADB/log/state/pending/evidence/error；开放 apply 的严格 shell-safe 字符集/长度/首字符独立 |
| `F10` | 同 canonical device 锁/持久单调 revoke epoch 事务覆盖 auth RMW、最终授权检查、pending arm、Popen 启动判定；真实跨进程文件锁、真实子进程与受控交错证明线性化，仅查锁对象存在不算验收；Popen 前已提交 revoke 零写，Popen 成功后到达 revoke 保留已派发事实并阻断未来写，撤销不复活、异常不降级；机制已冻结；内部 epoch/fence/事件落点由实现固定并须跨进程验证 |
| `F11` | 不同 canonical device 不全局串行；同设备不同 target 不得互档成功，按唯一 Option A 与 pending 身份验证 |
| `F12` | 请求解析仍全局拒绝非法 operation/mode，不触 ADB/state；ID 仅规范 UUID，错误不回显路径，root 防逃逸 |
| `F13` | 授权精确匹配目标，旁观者零调用；revocation epoch 单调，Popen 前撤销零写、后撤销留历史并阻未来写；无旧读覆盖 |
| `F14` | 扩展哨兵/编码表面：protected SSID、口令/OTP/token、dispose 原值不得落 argv/env/log/state/pending/证据/error/plan/manifest；提交证据只留命中选择器 |
| `F15` | trusted ADB pin 的 reason 在全部需 pin 操作可达且零写；若保留开放 SSID 的有限 argv 例外，须权威写清 grammar/次数/内存边界，不外溢 |
| `F16` | 干跑/写前取消/未派发/过期/锁耗尽逐权威表；取消不得掩盖超时、validator/lock/后台故障或猜 PASS，未决则 `verified=null`；`USER_CANCELLED` 实际可达的 operation/phase/出口面及精确 reason/status/rc 架构已冻结精确范围，仍须新 H0 实现与证据验证；超时/后台不自动 dispose 或重试 |
| `F17` | guide/wait/cancel/risk/wrong-account/completed 的 UNKNOWN 一律安全保守；PASS 仅可信完整账户观测 scope；不自动点击/OCR/截图、不读取额外凭据或跨调用基线 |

### 5.6 新 SHA 的 G1 汇总与停止线

汇总记录必须按新 v2 assertion ID 列出总计、PASS、FAIL、BLOCKED、NOT_RUN、SPEC_ONLY/PENDING（另列不计分母）；旧 66 与旧 G2 9 仅在 provenance/历史引用出现，不参与新总数。所有适用强制 P0 断言必须 PASS；任何 FAIL、harness error、意外失败、泄漏或真实设备调用均使 G1 FAIL，立即停止，不进入真机只读或写入。授权不足导致的 NOT_RUN、未解决的 PENDING 和未覆盖的必需路径均阻止签收，即使不是产品红。

### 5.7 G2 只读与真实写入/认证

G1 所有适用项全绿后，也只有在新明确移交给 QA 的**独占只读窗口**、固定设备/API/账号/资源和允许 envelope 清楚时，才可做新 G2 只读；仍不改旧 G2 9/9，不把新窗口结果回填旧报告。只读窗口不得夹带写、连接正式配置、AP/人工录入、账号登录或凭据读取。

真实写入/认证还需 Owner 书面放行、契约许可的 API30–36 健康样机、明确认证组合、AP 与人工/Google 等资源窗口，以及对应操作/失败恢复/处置授权。当前均无，发布 NO-GO 与认证冻结保持。

## 6. 证据格式、审计与退出条件

证据由 QA-owned runner 产生并置于未提交的隔离/归档目录，Git 仅提交计划与本摘要。每个正式 run 至少有：

1. **run manifest**：run ID、状态、时区/时间、H0 完整 SHA、`git archive` 命令及 tar SHA-256、解包文件数与逐 blob 比较结果、契约 JSON/生成投影/schema/矩阵/checker/适配 oracle 的 commit/blob/SHA-256、工具/OS/Python/锁机制版本、授权边界、真实设备/网络/凭据断言为禁用。
2. **case JSONL**：稳定 QA assertion ID、外部原 case ID（如有）、Item/BL/allowed contract row ID（定稿后）、operation/phase、cancel/fault/state、前置样本、注入点/barrier、期望与实测三元组、`PASS/FAIL/BLOCKED/NOT_RUN`、transport/ADB 调用计数、真实设备调用计数、root 外写计数、durable state 前后哈希、证据引用。SPEC/PENDING 要显式带状态，不能伪装 `PASS`。
3. **原始与脱敏证据**：命令、stdout/stderr/退出码/超时/进程树、故障注入命中报告、文件/锁/ACL/rename/CloseHandle 状态。正式摘要只保存脱敏后的审计所需字节与哈希；含秘密的原始捕获不得提交到 Git、持久证据或长期日志，泄漏测试用哨兵命中表面/计数而非原值。
4. **selftest/provenance 报告**：红 fixture 被捕获、绿控制通过、SHA/drift 负测试、validator 故障注入、oracle 对原 1df 预期的红/绿差别；source/runner/oracle 不混签。
5. **最终 verdict**：QA 按新对象/范围重签的摘要 JSON 与人类可读报告，绑定上述 manifest/证据哈希和全部计数；无继承旧签名。verdict 只有所有强制适用项证据达门槛后才能为 PASS，否则列 FAIL 或未完成原因。

**退出条件**：对象/哈希/授权任一不符、checker 未自证、出现红/error/意外/泄漏/真实设备调用、必需断言未运行或 SPEC/PENDING 未收束时，立即退出复验，保留阴性/阻断证据，不修改产品/契约、不升级 G2。只有 A–F 适用项完整绿且正式 verdict 可由 QA 重签时，才退出离线 G1；是否准予新只读/写入另按 §5.7，绝不自动升级。

## 7. 当前冻结选择、QA 接受条件与未覆盖边界

| 事项 | v1.3 当前标记 | 所需证据/动作 |
|---|---|---|
| Owner Item105 与 Option A | `OWNER_SELECTED_OPTION_A / ARCHITECT_SIGNED` | 唯一 A；零新增持久目标秘密、禁跨目标自动 archive/verified，仅同次存活 invocation 内存关联；B/HMAC 不可实现。新 H0 仍须做 TARGET-01…09；契约冻结不关闭缺陷 |
| 架构 13 项语义选择、reason/status/verified 与权威映射 | `QA_ACCEPTED_CONTRACT_BASELINE / PRODUCT_SIGNOFF_PENDING` | QA已独立核对90c5b5f0 archive、语义投影、canonical LF v1、映射、render/validate/23逐因注入；c85维持HOLD。契约基准接受不等于产品签核 |
| 最终 authoritative freeze 对象 | `90c5b5f0 QA_ACCEPTED_CONTRACT_BASELINE / PRODUCT_SHA_PENDING` | c85维持HOLD并留档；90c5可作从H0生产修复/集成的契约基线。产品签核仍待精确新integrated SHA的G1/G2，不等于产品PASS |
| 新 integrated H0 完整 40 位 SHA | `PENDING_IMPLEMENTATION_AND_DELIVERY / NOT_PRODUCT_SIGNOFF` | 从经接受的90c5契约叠加H0实施，交付新干净integrated P0 SHA；另做独立G1/G2 |
| 46 reason、230 行、142 v1 组合与 v1 字节 | `QA_ACCEPTED_90_PROVENANCE / P1_AND_NEW_H0_PENDING` | 90 canonical archive render/validate/23逐因注入绿；canonical LF v1=3b1577…3e47e，CRLF仅辅助。实际archive JSON哈希=b4588396…a5ff，不采用转述CRLF257552…；非产品PASS |
| 运行时组合校验与 validator 内部 fail-closed | `MANDATORY_G1_IMPLEMENTATION_GATE` | QA 计划要求返回前按权威行校验并被坏注入抓红；静态validator通过不等于产品实现运行层通过。生产修复必须纳入，适用G1测试未绿前不得产品PASS |
| M2 local dispose | `QA_BASELINE_ACCEPTED / H0_IMPLEMENTATION_AND_EVIDENCE_PENDING` | `LOCAL_DISPOSITION_RECORDED/PASS/0/null/LOCAL_INTENT_METADATA`；四 reason 白名单；无值确认；原子归档嵌套原 pending 并清 slot；offline/unreachable/expired/revoked/active 均纯本地，无自动清理 |
| Popen 后 marker | `QA_BASELINE_ACCEPTED / H0_IMPLEMENTATION_AND_EVIDENCE_PENDING` | Popen 成功保 `write_dispatched=true`、pending、原设备、`verified=null`；permission/Connection failed/任意文本无例外，等同次可信终态。Popen 前仅整条精确 grammar+命令/对象绑定证据可提前 abort |
| B3 canonical lock/epoch | `QA_BASELINE_ACCEPTED / H0_LAYOUT_AND_CROSS_PROCESS_EVIDENCE_PENDING` | canonical sha256 usb key、同设备一份锁+持久非负单调 revoke epoch，覆盖 auth RMW/final check/pending arm/Popen decision/dispose/cleanup。实现须给出 epoch/fence/ownership/event 的可观测落点；真独立进程、OS handle/barriers/故障注入未跑前不 PASS |
| protected SSID 与 open grammar | `QA_BASELINE_ACCEPTED / H0_IMPLEMENTATION_AND_EVIDENCE_PENDING` | UTF-8 content bytes 1–32，仅去至多一个输入行终止符；保留大小写/前后内部空格/原编码；不 trim/归一化/casefold/escape；protected 只内存精确比较且永不外传；open ASCII shell-safe 独立 |
| API37、P1、BL-03–05 覆盖 | `NOT_COVERED / PENDING_IMPLEMENTATION_AND_QA` | 名称与映射已发布但覆盖未关闭。API37 只有非生产零写阻断边界；真实写入、登录、正例、认证、真机只读/写入仍需另批；历史 v1/G2 不继承 |
| 产品、G1/G2与发布 | `NO_GO / NO_PRODUCT_SIGNOFF` | 90c5已接受为契约基线，可按Owner/架构authority从H0进入隔离P0修复；交付新integrated SHA后再做独立G1/G2。契约基线不等于产品PASS、认证或真机授权 |

架构签核与90c5 QA契约基准接受不再列为待定；剩余PENDING仅表示实现、B3落点/证据、新H0 G1/G2或真实权限窗口。`NOT_COVERED`不计PASS，也不因契约接受自动关闭。

## 8. 当前计划可勾选清单

以下全为**后续授权后才可勾选的实际动作/证据**；现状无一项完成产品复验。

- [ ] Owner Item105 保守 P0/Option A 与架构映射已记录；仍须保存最终 freeze 接受记录及新 H0/G1/G2。
- [ ] lead 已钉死干净 integrated H0 完整 40 位 SHA、v2 JSON/schema/生成 MD、范围与哈希。
- [ ] QA provenance、SHA selftest、红/绿 fixture 与投影漂移检查已通过。
- [ ] §3 的 9 个 QA 缺陷逐项有新 SHA 强制断言结果、原外部 case 追溯及关闭/正式范围变更；无偷偷 PASS。
- [ ] OBS-01…12 三态、双新鲜、两条安全写路径、transition 与 API37 边界全部满足。
- [ ] DISPATCH-01…12 逐故障点保留写/设备/pending/已验证事实，锁释放解耦，恢复不重放。
- [ ] B3-01…12 已按冻结后的精确落点执行；真实跨进程文件锁/真实子进程/受控 barrier 证明 auth RMW、最终授权检查、pending arm、Popen 启动判定同一事务，持久单调 epoch、撤销不复活、Popen 前零写与 Popen 后阻未来写全部满足。
- [ ] Owner 已选唯一 Option A；TARGET-01…09 须在新 H0 证明零持久目标秘密与跨目标/Restart/未知 fail-closed。
- [ ] DISPOSE-01…09 offline/expired/revoked 均可显式本地确认，纯本地、零 ADB/transport/设备/凭据、不要求实时授权、允许 reason 在冻结白名单、不改已派发事实/历史、`verified=null`、不复活授权/不触发写、显式确认原值零泄漏全部满足。
- [ ] REASON-01…12 权威全表、运行时组合校验、validator fail-closed、UUID/root/逃根全部满足；精确 reason 名仅在权威 v2 JSON 冻结后作为逐字期望，`USER_CANCELLED` 可达面不提前写死。
- [ ] SSID-01…10 开放/受保护 grammar 分离；受保护规则冻结为仅 UTF-8 字节 1–32、仅去输入行终止符、保留大小写/内部及前后空格、不做 Unicode 归一化/casefold/trim 内容、拒绝无效 UTF-8/NUL/CR/LF 后，证明仅内存精确比较与零哨兵泄漏。
- [ ] F01–F17 已按 v2 重述并全部适用项在新对象执行，旧结果未继承。
- [ ] C/D/E 外部 oracle 已采用且哈希适配；只作专项佐证；QA 自有 runner 形成新正式 verdict。
- [ ] 无 harness error、意外失败、泄漏或真实设备调用；G1 若不满足已立即停线并记录原因。
- [ ] G1 全绿后另获明确独占只读窗口，才启动新 G2；当前不得勾选。
- [ ] 真实写入 Owner 书面放行、API30–36 健康样机、认证组合、AP/人工窗口全部另有书面授权；当前不得勾选。
- [ ] API37、P1、BL-03–05 的映射/覆盖缺口已有权威 v2 与新 H0 证据收束；在此之前始终显式 `PENDING/NOT_COVERED`，不得勾选为 PASS 或扩大认证范围。

---

本交付是 `PRE_APPROVAL_QA_PLAN`，不是产品结论。当前可以审计的是计划完整性、旧证据未被改写以及新验收边界；产品 PASS、缺陷关闭、新 SHA 签收、发布/认证放行均为未发生事项。
