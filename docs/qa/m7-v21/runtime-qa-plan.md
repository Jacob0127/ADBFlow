# AdbFlow M7 v2.1 fake-root/runtime QA 计划

| 项 | 值 |
|---|---|
| 文档 ID / 版本 | QA-PLAN-ADBFLOW-M7-V21-RUNTIME-ITEM178 / 1.3（Item255/256 current；§1–12 历史条款由 §13/§14 与当前 banner 约束） |
| 当前状态 | ITEM255_256_OWNER_DECISIONS_AND_R3_DRAFT_QA_PARITY_VECTORS_ACTIVE_NO_QA_READY_CANDIDATE |
| 产品范围 | 仅 future authorized Windows fake-root 的 M7 runtime 不变量；不授权真机、ADB、认证、API37 或 release |
| 权威合同 | `adbflow-phase1-v2-hardened-r2` / schema `2.2` / `APPROVED_FROZEN_AUTHORITATIVE`（non-GPG corrected freeze；QA formal signoff PENDING_NOT_SIGNED） |
| 权威对象 | commit `6dea75f225b86252130b02be914828727a85187a`，tree `51632f327fa57d524b8c77ea8644e310954906c1`，tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda` |
| 规范来源 | 冻结 contract_v2.json、contract_v2.schema.json、contract-v2.md、r1 memo、candidate review、validator/renderer 的原字节归档；QA 只从合同/公开规范构造期望 |
| 矩阵 | 93 项：A 12、B 10、C 9、D 11、E 10、F 14、G 12、H 15；P0 85、P1 8 |
| 当前执行 | `HARNESS_SELF_TEST` 与 Windows 能力预演单独计；A74 PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0；B14 deferred/NOT_RUN 无 seams；C5 unavailable/BLOCKED；总 93 PASS 0 / NOT_RUN 88 / BLOCKED 5，非 A 未测 19 |

> **Item249/250 当前基线提示（2026-12-30）**：以下第 1–10 节是 r1/历史 A-only 计划；第 11 节是 Item245 早期接口快照，已被 Item249 三阶段裁定取代。当前权威仍是已确认 corrected freeze **6dea75f225b86252130b02be914828727a85187a / tree 51632f327fa57d524b8c77ea8644e310954906c1**（r2 / schema 2.2；non-GPG tag object 35c0b5b3387232746beeb76cb205cac3ca1d7cda）。Stage1 尚无 stable ABI/tentative exact manifest；Stage2 尚无 QA/架构 protected-trust-boundary actor enrollment addendum；Stage3 尚无 FINAL_READY_BOUND 与 QA-only adapter。A74 仍全部 **NOT_RUN / 0 PASS**，B14 DEFERRED_BY_OWNER/NOT_RUN、模拟批准撤回且无 seams，C5 资源不可用 BLOCKED，未测 19；formal independent_qa_signoff 仍 PENDING_NOT_SIGNED。当前 Item250 状态与三阶段完整口径见第 12 节、`docs/qa/m7-v21/runtime-qa-item250-status.md` 与 `qa/m7_v21/item250_status.json`。

> **Item253/254 当前基线提示（2026-12-30）**：第 12 节 Item249/250 的 1.0 宽松 Stage2/schema 说明是历史；当前 QA actor enrollment 规则以 **Architecture-QA joint addendum v1、schema 1.1、strict validator 与 item253 scope/errata** 为准，见第 13 节、`docs/qa/m7-v21/runtime-qa-item253-joint-addendum-ratification.md`、`item254_status.json`。官方 Stage1 tentative `68e51b8…` 已经 Item252 只读 preliminary，结论仍 `PRELIMINARY_ABI_ONLY / NOT_READY`，adapter `NOT_BOUND`、actor `NOT_ENROLLED`，无 QA-ready candidate；A74 0 执行/0 PASS，B14 无 seams，C5 未测，合计 19 未测。Joint addendum 的批准仅是规范/QA-only verifier，不改 6dea、不创造真实 principal/key/registry、不签 formal independent QA、不授权 runtime。

> **Item255/256 最新状态提示（2026-12-30）**：Owner Item255 批准 A-KEY-011 仅采用 **Owner-only TRUSTED_BACKUP_SOURCE** 并授权 Architecture 主笔新修订、QA 共拟 vectors/oracle；R3 draft v0.1 仍为 `DRAFT_FOR_GOVERNANCE_AND_QA_VECTOR_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY`，**不是 norm，不授权 runtime 实现/PASS**。Owner Item256 明确当前无专用 QA 身份/非导出 key/管理 key/受控 registry 资源：QA 记 `OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION`，最终依赖 task-bound QA actor 的 A74 保持 `NOT_RUN_UNVERIFIED`（0 执行/0 PASS，不是技术 PASS/waiver），不再向 Owner 索要或等待资源；可继续 Stage1 preliminary、QA-only 静态 schema/validator/oracle 与本地 TEST_ONLY vectors。R3 QA 独立反馈见 `docs/qa/m7-v21/item255-256-r3-akey011-qa-feedback.md`、`qa/m7_v21/item255_256_r3_feedback.json`、`item256_status.json` 与 §14；6dea/tag、A74 计数、B14/C5 边界和 formal signoff 不变。

## 1. 权威边界与禁止继承

本计划固定在精确 freeze 对象，不从 runtime 实现 worktree、候选代码或开发者测试反推较低期望。checkout 的 QA 基线是 `d7440f3d1b28cd931f597900ced90587eb5b6e3f`；代码只写 QA 自有 branch/worktree。归档的 `validate_contract_v2.py` 与 `render_contract_v2_doc.py` 是冻结规范材料，不能作为独立计算 oracle，也不能用其通过给 runtime PASS。

freeze 的静态通过只允许声明合同/schema/oracle 一致。它没有实现 OS CSPRNG、keyed HMAC provenance、ACL/no-follow、真实锁、journal 持久化、崩溃恢复或 disk-full 行为。legacy runtime 行为由精确 90c IntentStore serializer 的六字段字节期望验证；不读取当前候选代码借用行为。历史 QA v1/v2 报告只作 v1.3 状态、证据与纯本地处置设计参考，不继承任何 product PASS。

## 2. 状态、计数与停止线

- `NOT_RUN`：没有执行 exact runtime；必须有原因，当前为 `NEEDS_RUNTIME_SEAM`。rc=null，不能当 PASS。
- `BLOCKED`：adapter、OS 或受权故障资源缺失。写出所需最小条件；不静默 skip，不能当 PASS。
- `PASS`：只对 exact candidate SHA/tree 和本 harness 生成的授权空 fake root，由真实 runtime 子进程输出和外部文件观测支持。
- `FAIL`：任一 P0 或 P1 断言不满足即阻断。P0 是秘密、身份、文件边界、并发、持久化、事实完整性的直接安全门槛；P1 是本 M7 处置仍必需的多实例、完整性或可用性补充，不能用“非安全”为它豁免。
- 一个域只要仍有 `FAIL`、未说明的 `BLOCKED` 或需要执行的 `NOT_RUN`，该域不得签核。只有全部适用 93 项 PASS 才形成 future authorized fake-root runtime QA PASS。

harness 精确退出码：仅全 PASS 为 0；有 FAIL 为 1；无 FAIL 但有 BLOCKED 为 2；只有 NOT_RUN 为 3；调用/证据契约错误为 4。当前未绑定运行因有 3 个 BLOCKED 而 rc=2，计数仍是 0 PASS、90 NOT_RUN、3 BLOCKED。

## 3. 独立 oracle、fixture 与 mutation

QA 自有 `qa/m7_v21/oracle.py` 不导入 candidate。公开合成向量 K=`000102…1e1f`、serial=`ADBFLOW-VECTOR-01` 给出 canonical `29642c54…`、device_ref `593ad053…`、第二安装 ref `6aa6746e…`、commitment `50fb91a8…`、identity digest `6e60d456…`；display oracle 将 digest[0:16] 放 masked、digest[16:26] 放 alias，匹配冻结静态 conformance fixture。所有 NUL、域、密钥长度、全宽 lowercase hex、canonical/unsalted/process/alias 替代均有独立负控。

事实 ID 只验证 shape/version/variant、真实多进程输出去重和源码来源。输出频数不能证明熵；C-FACT-001/002 要求 exact candidate 的 OS CSPRNG 数据流审查。8 次重试上限和 cleanup phase 到 output 的组合均由纯 oracle 穷举。RFC3339 oracle 用整数 UTC 微秒，检查 1–6 位小数、闰日、offset、等 instant 与 0001/9999 溢出；不能把 Python datetime 的微秒截断或 OverflowError 放行。

90c builder 固定字段为 schema_version、canonical_device_key、operation、intent_id、phase、created_at；serializer 为 ensure_ascii=True、sort_keys=True、compact separators、ASCII bytes 加单个 LF。冻结 armed 向量长 255 字节，SHA-256 `f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f`。mutation 改变 timestamp、换 pretty、错 LF 或改变版本必须改变字节/schema 判定。

`py -3.14 -m qa.m7_v21.selftest` 用 mutation 证明 oracle 抓住错误。当前 23/23 是 `HARNESS_SELF_TEST`，范围不含 candidate 实现；由 harness 生成的证据也保持这个 scope。

## 4. 八域可观察不变量

### A 密钥与身份

virgin 首次授权仅生成 `auth/authority-map.key` 的 exact 32 raw CSPRNG bytes 和 ACL 私有 matching commitment/journal；不能创建冗余安装密钥，也不从正则或用户 seed 产生熵。已有 key 的 create-if-absent 不覆盖；missing、zero/short/long、unreadable、wrong ACL/owner、symlink/junction/reparse、hardlink、ADS 和歧义/逃根路径在任何 ref 派生、arm、Popen、write、pending 前受控失败。同安装复用相同 K；backup 同时恢复 raw K 与 commitment 并保持 ref；wrong exact-32 不能 hash 自己获得信任；r1 禁止 rotation/rebuild/fallback。provisioning journal 每阶段只允许同一对材料恢复，普通启动不修。

### B HMAC 与 provenance

device_ref 是 K 对 ASCII domain `adbflow.install.device_ref.v1` + NUL + 64 ASCII canonical 的 full HMAC-SHA-256 lowercase hex。commitment 与 identity domain 分离；alias/masked 只是 display，不替代 ref。native write 必须同时有正确 per-install keyed provenance、ref/alias/masked 与 original_device 一致性。Inventory placeholder 可 discovery 但 ref=null 且不得持久化/arm/Popen；shape-only、wrong-domain、placeholder+nonnull ref 均拒绝。公开 CLI/stdout/stderr/log/envelope/pending/history/audit/export 不得包含 raw key 的任何编码、canonical、commitment 或内部路径字段。

### C Fact ID、索引与绑定

migration 和 archive fact ID 为锁定创建点 fresh OS CSPRNG UUIDv4，不来自 serial、canonical、K、ref、时间、counter、prior hash、CLI/env。ACL index 位于 `auth/opaque-fact-id-index/<domain>/<uuid>.json`，只 create-if-absent、不可覆盖、提交后不释放。碰撞丢弃候选、最多 8 个 fresh 值，耗尽固定 INTERNAL_ERROR 且无新输出。migration ID 跨 pending/locator/manifest/journal，archive ID 跨 receipt 两处/archive manifest/cleanup journal/tombstone 精确相等；并发、跨域、回滚、重放不能重用旧 ID 或留下悬挂角色。

### D Windows 文件安全

假根、所有父段、目标、临时路径均在已解析 canonical root 内且当前用户保护 ACL；只接受 regular file，handle link count=1、无 reparse/ADS。文件 symlink、目录 junction/mount reparse、hardlink、alternate stream、用户提供/畸形 UUID 路径、点段、盘符、UNC、percent、colon、尾缀在 Lstat/open 前后及 handle identity 检查中拒绝实际创建或访问。读权限不足、只读和另一真实进程 no-share handle 冲突必须不写、不抢、不 path fallback。临时名只 lowercase hex 随机、同目录同卷、O_EXCL、文件与目录持久屏障、原子 rename、清理。

OS 能力由真实临时根预演登记：当前 ACL、directory-handle FlushFileBuffers、hardlink、junction、ADS、read-only、oshare violation、O_EXCL/fsync/rename 可用；symlink 创建 WinError 1314，D-FS-004 保持 BLOCKED，最小资源为授权隔离 QA 账户启用 Developer Mode 或 SeCreateSymbolicLinkPrivilege。不能用 junction 代替 symlink 结论。

### E 锁、epoch 与并发

canonical 锁从 ACL 内部 canonical 派生，不是公开 ref；锁内 auth/approval/revocation epoch、事实与其 journal 线性化。真实独立子进程持锁并 barrier 时，竞争者固定 DEVICE_LOCKED、不删/改锁、不 Popen/write；释放后才重试。并发 provision 只有一个 key/journal，migration 不双处置或丢 facts，dispose/bootstrap 只一次清槽，多 actor/root/task 不交叉授权。缺 K 不阻使用已存 canonical 的安全锁/ledger 与 stored UUID/ref 的本地 dispose。损坏/陈旧 epoch 不自动归零；死亡 holder 的锁不能被 pid/时间猜测强夺。

### F 原子持久化与崩溃

所有 raw-first：quarantine .original.bin exact bytes、实际 len/SHA、fsync 后才独立 manifest；journal 原件与 immutable committed pin 均由 supplied raw bytes 重算，不能对 mutable parsed dict reserialize 自签。bootstrap/migration/cleanup 的 raw、manifest、locator/receipt/history、tombstone/journal 依合同依赖发布，active 清除最后。文件与目录持久证据真实，rename 原子但不等同掉电证明。短写、ENOSPC、父子进程强杀、两个/零个 active 槽和 rename ambiguity 都不创造缺失输出或授权新写。相同 actor 显式 resume 幂等且已提交 bytes 不改写；rollback 保留原 active/raw/facts。未知 phase/fault、extra/missing bytes、错 actor/evidence/journal、非 canonical/截断输入均在动作前拒。

真掉电需授权隔离 VM/可切断 QA 假卷，当前 F-DUR-011 BLOCKED；ENOSPC 需授权隔离容量，当前 F-DUR-008 BLOCKED。进程 kill 和合成 adapter 只覆盖各自明确 fault，不能冒充掉电。若某能力需要生产后门，禁止弱化生产；该项保持 BLOCKED 直到外部授权资源具备。

### G 真实 90c key-free bootstrap

从 exact 六字段 schema 1.0 compact ASCII sorted JSON + LF active 起步，只由 state-root owner 或匹配 `task_<hex>` QA operator 的显式确认触发；普通 startup/list/read/write/auth/只读 recovery 不自动执行。无 K、无 locator、无既有 quarantine，唯一 registry/path/raw bytes；重复/歧义/逃逸/篡改/截断在输出前拒。至少 raw、manifest、journal、legacy locator、canonical-free receipt、tombstone 与 exact archive ID 已 durable/verify 后才清 active。同 actor 显式幂等重跑/回滚不双处置、不丢 facts、不静默恢复；effective valid K+commitment 禁 bootstrap，改走授权 migration。弱/generic display 不提升，public receipt 的 ref=null 且不产 r1 pending/audit 或新 ref。

### H dispose、迁移、时间与消费

缺 K 的 local dispose 只需 stored UUID/ref+显式确认与 ACL locator，不读 raw serial/transport/new K，不伪造 ref，不写 r1 audit；legacy 输出 canonical-free receipt。有效 K migration 必须显式授权、匹配 backup evidence、configured anchor 与 single-use consumption，保留 90c 六事实/明确 absence 投影或 dev2.0 原 facts，不把迁移的 weak display 升为 trusted，不给 new arm/Popen 资格。

trust timestamp 严格 RFC3339 Z/z/offset、1–6 位小数秒；比较按 exact UTC 微秒，raw spelling/pins 原样保留。registry 所有 sibling 都闭 schema、UUID 唯一、role/source/actor/root/task/window 匹配。fresh consumption 显式 subject_raw，exact len/SHA；append-only ledger 同 journal 只可精确幂等，跨 journal、rollback、错 actor 不释放/不重放。cleanup 四元组 pending/locator/history/tombstone 按冻结矩阵；ROLLBACK_REQUIRED 的 tombstone-only 非法。r1 不自动 rotation，backup restore 原 key/commitment/ref 连续。

## 5. 每个测试的机器字段、失败与证据

`qa/m7_v21/matrix.json` 对每项给：稳定 ID、域、P0/P1、合同条款、QA-PLAN v1.3 `2.1/`4.3/`4.5/`6 映射、单一可观察不变量、合成 fixture、顺序步骤、期望安全结果、证据字段、symbolic runtime seam、当前状态/原因。`docs/qa/m7-v21/runtime-qa-matrix.md` 是同源渲染。

正式运行每条结果包含 test_id、candidate SHA/tree、harness bundle SHA、实际命令（绝对 host 路径脱敏）、seed、candidate rc、PASS/FAIL/BLOCKED/NOT_RUN、scope、显式 expected、脱敏 actual、duration_ms。报告含 UTC start/end、authority、seed、命令、计数、exit code。`evidence.schema.json` 关闭顶层形状，mutation 证明 product_runtime_pass=true、缺 results、空 seed、非法 status 或 extra 字段会拒绝。

FAIL 的最小复现必须包括 exact test ID、matrix/oracle/harness source hashes、candidate exact SHA/tree、固定 seed、实际调用与 fake-root fixture ID、前置/后置文件 len/SHA 和 rc/状态、期望与首个偏离的不变量、清理结果。证据不得持久化 K raw/hex/base64、canonical、commitment、真实 serial、真实 auth/authority map、凭据、真实用户状态根或绝对 host path；raw 只用长度/hash，scanner finding 只存 path/kind。合成秘密仅测试一次性使用，在本地运行根结束后清理。

## 6. exact candidate 到达后的最小公开 seam 证据

lead 必须给完整 40 位 candidate commit/tree 和 clean archive/SHA-256，并证明它是在 H0 上仅叠加权威 v2.1 contract、BL01/02/03 集成所需变更新干净 integrated P0 对象；不接受短 SHA、脏树、浮动分支或 runtime 开发者测试。QA 在独立归档解包只读 candidate root 上审查公开入口与实际行为，不读其他实现 worktree。

adapter 绑定至少需要：

1. 精确公共入口（普通 14 操作不加隐藏 M7 fake operation；受保护本地入口的公开 composition 调用/path 规则）、argv/env/stdin、输入/输出 envelope、stdout/stderr 边界、exit/rc 与二次验证方法。
2. 授权 exact SHA 的 runtime 进程如何选择 harness 创建的 fake root；不接受用户路径/环境覆盖、不连接真实 ADB/网络/凭据、不读真实 OS 安装根。
3. 可观测的 secret-safe 证据：退出结果、公开 JSON、ACL 私有文件的独立读取/重算、process/Popen spy、阶段/rename/fsync 观测；不得要求打印 K/canonical/commitment。
4. 受保护 provisioning、local dispose、explicit migration、key-free bootstrap、resume/rollback 与 trust consumption 的真实可调用 public seam；名称是冻结合同中列出的受保护语义入口，具体 CLI/ABI 由 lead 给，不在本计划猜测。
5. exact candidate 的 OS CSPRNG 数据流与锁/文件原语源码审查范围，以及真实子进程 barrier/强制终止控制。适配器只能包装真实 public process；mock、内存 candidate validator、同进程假锁、复制 oracle 输出均不合格。
6. 故障资源：隔离 ENOSPC 卷/配额、授权 VM 断电、symlink 最小权限。缺少时 adapter 如实返回 BLOCKED，harness 不降为 PASS。

## 7. 后续正式门禁

future exact candidate 的 authorized Windows fake-root runtime 报告可以支持该范围内“M7 runtime QA 适用项全 PASS”的结论。它仍不授权或证明真机/API37/认证/release/最终产品，也不能替代最终的 integrated G1/G2。

通过后必须从 H0 叠加权威契约和 BL01/02/03 集成产生新的、干净 integrated P0 SHA，由 lead 钉死完整 commit/tree/archive；QA 再对该精确对象执行正式 G1/G2、边界、原始证据与签名/归档核验。本准备交付不签 G1/G2、不签 release、不发送外部消息。


## 9. Item183 一次性隔离 QA 资源授权与门禁（2026-12-30）

Owner Item183 选择一次性隔离 QA 资源：D-FS-004 可由独立隔离 QA Windows 身份使用 Developer Mode 或最小 SeCreateSymbolicLinkPrivilege；F-DUR-008/F-DUR-011 可由独立隔离 QA VM/专用可丢弃 fault VHDX 做真实 ENOSPC、真实硬断电/重启和批准的存储乱序实验。该授权只解除“无授权资源”的行政阻碍，不改变任何冻结契约、矩阵期望或产品状态。

当前只读审计见 `docs/qa/m7-v21/runtime-qa-resource-readiness.md` 与机器 JSON。落在当前 admin38 中等完整性 token 时，Administrators 为 deny-only，无 SeCreateSymbolicLinkPrivilege，Developer Mode 未启用，symlink 实测 WinError 1314；当前 host HypervisorPresent=false，Hyper-V/PowerShell VM/VBox/QEMU 管理工具和 vmms/vmcompute 不可用，只有普通 C/D 固定盘，不能创建隔离 VM/VHDX/断电实验。故三项资源状态为 `AUTHORIZED_NOT_READY`，产品状态继续 `BLOCKED`，不是 PASS/NOT_RUN 产品结果。

Harness 以 `--resource-config` 显式绑定 Item183 profile。没有配置时不运行这三个产品测试并返回 `NEEDS_EXPLICIT_ITEM183_RESOURCE_CONFIG_PROFILE`；配置必须候选 SHA/tree 精确匹配、证据根位于 `artifacts/resource-evidence/`、无 password/token/secret 字段、profile 为 RESOURCE_READY。真实运行后 adapter 还必须返回 resource experiment envelope。symlink 不得用 junction/普通文件替代；ENOSPC 必须是隔离标记卷上的真实 filesystem error；power cut 必须有 `Stop-VM -TurnOff` 或批准 cutter、boot ID 变化、同日快照卷重启与独立 storage reorder attestation。普通目录、mock errno、进程 kill、graceful shutdown 都不能通过。

Owner/ops 最小无凭据步骤与参数化脚本见 `docs/qa/m7-v21/runtime-qa-item183-ops-runbook.md` 和 `qa/m7_v21/ops/`。脚本默认 dry-run，只在 Owner/ops 显式 `-Execute -Confirm...` 时变更隔离资源；不接收/保存密码、token 或凭据，不自动改当前 host。未来新 signed v2.2/runtime 新 SHA 仍需重新执行全部适用矩阵；Item183 不豁免其他 FAIL/BLOCKED。


## 10. Owner 最终决定：仅 A74 以真实非特权覆盖执行（覆盖 e2432 的 B 模拟批准）

Owner 最新明确指示覆盖此前 e2432 的 74+14+5 Option A：当前不批准 14 项软件模拟/fault/cutpoint seams，也不批准运行 B/C；仅批准先前评估 A74，在未来最终 freeze 确认且 exact 新 runtime SHA/tree/archive 固定后执行真实非特权 Windows 检查。当前 74 项 A 全部 NOT_RUN，当前执行数 0；此前任何 B-only 设计/补充计划现为 WITHDRAWN_AND_STOPPED_BY_OWNER_LATEST_INSTRUCTION，不得实现、调用或作为当前获批/已执行证据。

最终状态精确为：A74 = AUTHORIZED_FUTURE_REAL_A_ONLY / current NOT_RUN；B14 = DEFERRED_BY_OWNER / NOT_RUN / simulation_approved=false / simulation_executed=false / fault_seam_authorized=false / fault_seam_implemented=false；C5 = UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE / BLOCKED / resource_available=false。总体 DEGRADED_OWNER_APPROVED_A_ONLY，owner_untested_non_a_count=19（B14+C5），current_not_run_total=88，C_current_blocked=5，current_passed=0；FULL_RUNTIME_GATE_NOT_SATISFIED，NO_93_PASS_CLAIM，不构成完整 runtime/H0/product/release/certification/API37/真机 PASS。

未来 A-only 证据必须标 REAL_UNPRIVILEGED_WINDOWS，绑定最终 freeze contract/schema/commit/tree、exact runtime SHA/tree/archive、run id、candidate/harness/adapter hash、命令/seed/exit/status、sanitized stdout JSON、真实合成根 file len/SHA/lock/process/ACL/link 观察、无秘密/路径泄漏；A 中任一 FAIL 阻断该降级覆盖结论，未执行仍 NOT_RUN。B/C 不因 A 执行而改变。证据 schema/validator 拒绝 B14/C5 PASS、B 模拟已批准/已执行或 seam 授权、C 资源 available，以及 93 PASS/full runtime/product PASS。

## 11. Item245（历史接口快照，已被 Item249 三阶段裁定取代）：confirmed corrected freeze 6dea75f2 A-only 计划（2026-12-30）

本节是 Item245 历史上的 A-only 接口快照；旧评估、旧 A-only 落账、cfc 历史证据与该历史原文保留。当前三阶段门禁、Stage2 actor 入网、external-kill 边界与新外延以第 12 节与 Item250 报告为准。详细人类清单、可直接发送给 lead/runtime worker 的交付请求、manifest 模板和 A74 按域 entry/operation/observation 表见 `docs/qa/m7-v21/runtime-a-only-candidate-delivery-contract.md`；机器契约与状态见下列 QA-only 文件：

- `qa/m7_v21/confirmed_freeze_6dea75f2.json`：confirmed corrected freeze 完整身份、双投影公开规则与值、QA/架构门禁记录、Owner A-only 范围、future 同时绑定要求；当前 runtime candidate 未收到、A74 全 NOT_RUN。
- `qa/m7_v21/freeze_6dea75f2_protected_blobs.json`：6dea75f2 tree 下 55 个 protected frozen paths（合同/schema/generated docs/historical docs/tools/官方 tests）的 Git mode/blob SHA-1 与集合 digest f51b25f2870d74296a26b70271749d40d17c45784e3f94cf0b6e0b6c88957a6e。
- `qa/m7_v21/runtime_candidate_delivery.schema.json` + `runtime_candidate_delivery.template.json` + `runtime_candidate_delivery.py`：future exact runtime candidate QA-facing delivery manifest 契约、模板、QA-only 验证器与独立 preflight（Git identity/ancestry、冻结 blob、全部 diff 文件/diff bytes、三归档独立重建与安全解包、member-hashes TSV、ABI 声明/无注入边界；从不 import/运行 candidate；无候选时仅自测临时只读/preflight fixture）。
- `qa/m7_v21/runtime_candidate_preflight.schema.json`：当前已按 Item249 更新为三阶段门：Stage1 只允许 PRELIMINARY_ABI_ONLY / NOT_READY / adapter NOT_BOUND / execution_ready=false；Stage3 只有在 Stage2 protected-trust-boundary actor 入网、新 final build/manifest 绑定、QA 静态审查与 QA-only adapter BOUND 全通过后才允许 FINAL_READY_BOUND；内部旧 READY_FOR_A_ONLY 枚举已废止，preflight 永不运行 runtime，A74 永远 0/0/74/0。
- `qa/m7_v21/a_only_binding_profile.json`：A74 逐项（74）symbolic capability -> candidate entry/operation/observation 绑定要求，23 个 family 的现有 harness 支持/剩余 QA 工作；明确 F-DUR-012 的 FAULT_INJECT 只为畸形持久化 artifact 拒绝输入，E-LOCK-010/D-FS-011 的 PROCESS_KILL 只为 QA 外部终止一次性子进程，均不是生产 fault/cutpoint/schedule/seam。
- `qa/m7_v21/evidence.schema.json`（更新）：REAL_UNPRIVILEGED_WINDOWS scope 强制 r2/2.2 + confirmed corrected freeze commit/tree/tag/双投影 identity、runtime_candidate_delivery manifest hash/preflight hash/READY/BOUND、candidate 非空且 exact 40hex、per-result freeze/candidate/manifest/preflight 引用、PASS 需 runtime_process_invoked+整数 rc；既有历史非 REAL scope 保持原兼容。
- `qa/m7_v21/a_only_evidence.py` + `owner_final_status.py`（更新）：语义校验 report/result identity 一致、counts 必须等于结果状态 tally、拒绝 B14/C5 result/PASS、NOT_RUN/未执行计 PASS、重复结果、旧 9b702/旧 tag/tree/旧 cfc commit/tree/archive 引用、全部 full/93/product/H0/release/certification/API37/device/environment-ready 声明、以及 a_only_scope_pass=true 但未恰好 74 唯一 A PASS 的声明。正式 independent_qa_signoff 仍 PENDING_NOT_SIGNED。
- `qa/m7_v21/runtime_delivery_selftest.py`：Item245 历史自测 42/42 PASS 的证据 `docs/qa/m7-v21/evidence/runtime-qa-item245-delivery-selftest.json` 原字节保留；模块已扩展为 Item249/250 三阶段自测，当前结果见第 12 节与 `docs/qa/m7-v21/evidence/runtime-qa-item250-three-stage-selftest.json`。

当前精确状态：confirmed corrected freeze 已获架构发布确认且 QA exact review 完成（仅 freeze 对象范围，不是 runtime/product signoff）；当前 exact 新 runtime candidate 尚未交付，A74 全部 NOT_RUN（74），执行 0/PASS 0/FAIL 0/BLOCKED 0；B14 DEFERRED_BY_OWNER/NOT_RUN（模拟批准撤回、fault/cutpoint/seams 未实现未运行），C5 资源不可用 BLOCKED，未测 19，总 93 中 PASS 0/NOT_RUN 88/BLOCKED 5。未来只有在收到 lead/runtime worker 的 exact manifest、QA 完成独立 preflight 并绑定新 ABI 的 QA-only adapter 后，才可逐项执行 A74 真实非特权 Windows 检查；任何 A FAIL 阻断，未测保持 NOT_RUN/BLOCKED；仍不构成完整 runtime/93/H0/产品/release/认证/API37/设备 PASS。Item245 状态机器文件 `qa/m7_v21/item245_status.json`，人类状态 `docs/qa/m7-v21/runtime-qa-item245-status.md`。

## 12. Item249 架构最终裁定落账：三阶段 actor 入网、external kill 边界与新外延（Item250，2026-12-30）

架构 Item249 最终裁定经协调员 handoff 明确要求本 QA 分支更新；Item249 的外部全文未在 QA worktree 或只读 Orca 索引中提供，故以本任务所载裁定要点精确落账，不修改任何他人 Item。机器裁定 profile：`qa/m7_v21/item249_architecture_ruling.json`；独立新外延跟踪：`qa/m7_v21/item249_new_contract_extensions.json`；Stage2 addendum schema：`qa/m7_v21/runtime_actor_enrollment.schema.json`；三阶段 validator/state 实现：`qa/m7_v21/item249_gate.py`。

### 12.1 封闭三阶段状态

- **Stage1（stable ABI + tentative exact manifest）**：候选交付稳定 runtime ABI 与 tentative exact manifest；候选无需提前带 QA adapter 源码或 hash（schema 要求 candidate_supplies_qa_adapter_source_or_hash=false、qa_adapter_authoring_stage=STAGE3_QA_ONLY_AFTER_FINAL_BUILD）。QA 可做 preliminary ABI preflight，但只能写 `status=PRELIMINARY_ABI_ONLY`、`readiness_status=NOT_READY`、`adapter_binding_status=NOT_BOUND`、`execution_ready=false`、`a74_execution_allowed=false`、`actor_enrollment_status=NOT_ENROLLED_STAGE1_PRELIMINARY`、`stage2_actor_enrollment=null`、A74 结果全 0/0/74/0。初检不得写旧 READY/BOUND、不得允许 A74；任何把 preliminary 改写为 FINAL_READY_BOUND/BOUND 的记录均被 validator/schema 拒绝。
- **Stage2（QA/架构在独立 protected trust boundary 的 actor enrollment addendum）**：必须由 QA 与 ARCHITECTURE 双方在 `INDEPENDENT_PROTECTED_TRUST_BOUNDARY`明确记录 addendum，至少包含：actor_binding_digest 生成规则与已验证证明（proof verification_result=VERIFIED）；task_<hex> 与 anchor assignment、anchor binding digest、allowed_actor_kind=AUTHORIZED_QA_HARNESS_OPERATOR、active_from/active_until/ACTIVE 生命周期；撤销与轮换方法及旧 pin 失效/新 final build 要求；QA registry entry（ENROLLED、task_anchor 一致、never_public）；compiled pin 注入点（最终 production build 的 build step/module/symbol、injected_pin 与 registry_entry digest=VERIFIED）；final_build_identity（source commit/tree、wheel/package inventory digest、三归档 raw/prefixed/zip hash 与 archive set digest）；final_manifest_binding（以 addendum_sha 置 null 的 canonical core SHA-256 锁定最终 manifest 内容）。owner_only_pin_status 仅可 CURRENT_OWNER_READINESS_ONLY / NOT_QA_TASK_BOUND_ACTOR，owner_only_pin_used=false、owner_only_pin_can_satisfy_stage2=false；owner-only compiled pin 只证明 CURRENT_OWNER readiness，不是 task-bound QA actor，不能替代 Stage2。Stage2 后源码、wheel/package、三归档、manifest 或 blob identity 任一变化都会使 core/build identity 与 addendum 不匹配，旧 preflight/addendum 失效，必须产生新 exact final candidate/new hash/new manifest/new addendum；禁止在既有 compiled pin 上动态晚入网并保留旧 hash。
- **Stage3（QA-only adapter + FINAL_READY_BOUND）**：QA 依 Stage1 稳定 ABI 才写 QA-only 真实子进程 adapter；最终 exact candidate 的 Stage2 addendum 必须与 final manifest/build/三归档核心身份一致，QA 静态 ABI 签名、无注入与 local evidence/recovery_child/CONFIG_ROOT 排除审查 PASS，全部 12 项 preflight checks PASS，adapter_binding=BOUND，方可写 `status/readiness=FINAL_READY_BOUND`、`execution_ready=true`、`a74_execution_allowed=true`、`actor_enrollment_status=VERIFIED_STAGE2_ENROLLED_FINAL_BUILD`。无 addendum、无 QA 静态审查、无 adapter BOUND 时只能 PREFLIGHT_BLOCKED / NOT_READY / execution_ready=false / A74 forbidden。preflight 本身仍写 runtime_execution_performed=false、current_a74 0/0/74/0，不运行 runtime/不写 adapter。

### 12.2 external-kill 边界与 A74 合法映射

QA 外部 OS 终止不是候选 fault/seam；证据 tag 固定为 `QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY`。仅 Stage3 QA-only adapter 可对 QA 自有一次性候选子进程：启动并记录 PID/退出状态、外部观察 journal/pin/pointer、执行独立 OS 终止、再启动 fresh 进程并调用声明的公开/受保护 recovery ABI。该 tag 只证明 process-death recovery 状态机；不证明 hard power loss、磁盘 cache/flush 物理耐久、ENOSPC/配额、storage reorder，也不标 B14/C5 覆盖或内部 microcutpoint。若确定性内部微切点命中被要求，该项仍 NOT_RUN/BLOCKED，需新的 Owner 授权、隔离基础设施与新契约/联合 addendum，不属于当前 B14 deferred；禁止新增 fault/cutpoint/kill-after-N/env/CLI/config/测试注入入口。

A74 绑定 profile 逐项明确：`E-LOCK-010` 与 `D-FS-011` 是唯一允许 Stage3 QA 外部进程死亡动作的 A case（前者证锁/恢复状态机，后者只在真实 temp/O_EXCL/fsync/rename 观察并存时证 process-death 观察，不证内部微切点/物理耐久）；其余所有 A74 case external kill allowed=false，绝不把 external kill 计 B14 或 C5。recovery_child 与 test-only CONFIG_ROOT 不得进入 production wheel/import closure 或 QA 入口；候选本地进程重启/self-test 仅是 LOCAL_EVIDENCE_ONLY，preflight 第 12 项检查与静态材料必须显式核对/拒绝。

### 12.3 新外延：必须新契约或联合 addendum

以下五项标记 `NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE` 并单独跟踪于 `qa/m7_v21/item249_new_contract_extensions.json`；未形成新契约/addendum 前不得据此声称 runtime 满足，也不得用冻结 6dea75f2 给既有 runtime 违约背书或 waiver：

1. `BACKUP_MANIFEST_AND_DURABLE_VERIFIER_FORMAT`；
2. `ROLLBACK_WORDING`；
3. `COMPLETE_21_FIELD_PROTECTED_PUBLIC_RESULT`；
4. `MACHINE_WIDE_SINGLE_PENDING`；
5. `QA_ACTOR_ENROLLMENT_RULES`（external protected-trust-boundary addendum 本身为 Stage2 门，但任何超冻结规则仍须 joint addendum/新契约）。

三阶段 schema/validator 与 evidence validator 扫描 manifest/preflight/evidence 中任何 extension satisfied/waiver/cleared claim；任何 `satisfied_by_6dea=true`、`waiver_or_violation_cleared=true` 或肯定式 `SATISFIED_BY_6DEA/WAIVED_BY_6DEA` 文本均拒绝。

### 12.4 当前状态与验证

当前 Stage5/5c 无 QA-ready 候选；Stage1 stable ABI/tentative manifest 未到；Stage2 addendum/final compiled pin 未形成；Stage3 QA-only adapter 未写、未绑定、FINAL_READY_BOUND 未取得。A74 全部 NOT_RUN（PASS 0/FAIL 0/NOT_RUN 74/BLOCKED 0）；B14 deferred/NOT_RUN、模拟批准撤回、无 seams；C5 resource unavailable/BLOCKED；未测 19；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff 仍 PENDING_NOT_SIGNED；corrected freeze 6dea75f2/tag35c0b5b3 不变；无 all-93/full runtime/H0/产品/release/认证/API37/凭据/设备 PASS；cfc 不继承。

实际 QA-only selftest：`py -3.14 -B -m qa.m7_v21.runtime_delivery_selftest --output docs/qa/m7-v21/evidence/runtime-qa-item250-three-stage-selftest.json`，58/58 PASS、rc=0（HARNESS_SELF_TEST；仅临时 OS Git fixture，不写 adapter、不执行 runtime/A74）。覆盖 Stage1 不能 READY/BOUND、Stage2 缺入网/digest/task-anchor/revocation-rotation/pin-injection/final-build/core-manifest-bind 任一阻断、owner-only pin 冒充拒绝、Stage2 后 manifest/build/wheel/archive/blob 变化失效、Stage3 未最终 BOUND 禁止 A74、external-kill 标签只允许 E-LOCK-010/D-FS-011 且禁 B14/C5/power-loss/ENOSPC/durability/reorder、recovery_child/CONFIG_ROOT 进入 production/QA entry 被拒、新外延 waiver 被拒及旧证据/B-C/未测计 PASS 等负例。Item250 当前状态与完整文件哈希见 `docs/qa/m7-v21/runtime-qa-item250-status.md`、`qa/m7_v21/item250_status.json` 与 evidence JSON。旧 Item245 selftest evidence 与历史 cfc 证据原字节保留。


## 13. Item253 final ruling：joint addendum v1、schema 1.1、scope/errata 与 Item254 当前状态

架构证据报告 `C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-item253-qa-actor-addendum-evidence.md` 已独立计算 SHA-256 `38202cc0c4470459ab5cdb9dc166d0c0e2e680b2485865c8ca60c3dc60c229e7` 并通读 §3–5、§7–8、T01–T15 与 Appendix A；内容与 Architecture Item253 最终裁定一致，无 QA HOLD。QA 原字节副本在 `docs/qa/m7-v21/authority/item253-qa-actor-addendum-evidence.md`。QA 与 Architecture **共同 ratify `ARCH-QA-ITEM253-JOINT-ADDENDUM-v1`**，仅作为 QA actor enrollment 的 normative joint addendum；不冒称公式原属 6dea，不修改 corrected freeze，不创建真实资源/入网，也不签 formal independent QA。

### 13.1 Trust boundary、proof 与 registry generation

- Owner/trust admin 使用独立受保护管理身份和非导出管理密钥，负责 enrollment/anchor/task/window、registry generation 与最终 production build；candidate/caller/adapter 不能自签或代签。
- QA harness principal 是专用/一次性 Windows SID/profile 或 VM，持有仅由 QA 提供 possession proof 的非导出 CNG ECDSA P-256 key。普通 owner/candidate/caller 不得读私钥或冒充 QA context。runtime 在生产只用 compiled pin + 真实 SID/handle；verifier 在入网时重验实际 SID/key/ACL/challenge single-use。
- QA tuple 固定六字段 `schema_version="qa_actor_binding.v1" / enrollment_id(UUIDv4) / actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR" / qa_harness_ref="^task_[0-9a-f]{8,32}$" / os_principal_id / credential_key_id(DER SPKI SHA-256)`；`actor_binding_digest=SHA-256("adbflow.authorization.actor_binding.v2"||0x00||canonical_v1_bytes(tuple))`。tuple 不得包含 candidate/wheel/archive/adapter/proof/journal/registry hash/临时 root/K_install。备用 source 使用独立 `backup_source_binding.v1` domain、不同 principal/key/anchor；不能与 issuer 互换或自证。
- QA proof 双签：QA key 签 record-core SHA-256 + Owner fresh nonce；Owner completion 签 record core + QA possession proof。Owner/QA/backup key 必须两两不同；文本 `VERIFIED` 与 candidate 自算公开 hash 不授权。
- `trust-anchors.registry.json` 位于独立 current-user ACL config root（不在 state root/proof/evidence/caller）；raw canonical JSON、长度/SHA、all siblings closed schema、anchor_id 全局唯一、非零 digest、strict UTC 半开窗口 full-match。QA ordinary source `QA_TASK_OPERATOR_AUTHORIZED_HARNESS`；backup issuer/source `..._DURABLE_BACKUP` / frozen backup kind `QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE`。每 (deployment,config root) 只一个 active QA enrollment/task；每 role/source/backup-kind 只一个 active anchor；task RETIRED 后不复用。
- 6dea 无 `REVOKED`；撤销/轮换采用新 generation 的 `RETIRED` + 禁用旧 OS principal/隔离旧 config/build/新 pin/新 final build/新 addendum/新 preflight；旧 journal/ledger/evidence 不改，旧 consumption 不释放，新 actor 不能接管。离线旧 binary 不能靠新 build 加密撤销，需在线不可逆撤销时必须另立契约。

### 13.2 三阶段封闭门（Item249 枚举不增加伪阶段）

- **Stage1**：stable ABI + tentative exact manifest（无 adapter source/hash）；QA preliminary 恒 `PRELIMINARY_ABI_ONLY / NOT_READY / actor NOT_ENROLLED_STAGE1_PRELIMINARY / adapter NOT_BOUND / execution_ready=false / A74 forbidden`。Stage1 带 addendum/adapter 必拒，绝不升格 READY。
- **Stage2a**：Owner/trust admin 完成 enrollment/PoP/immutable registry generation；**Stage2b**：可信 build 从 exact registry 生成五字段 compiled pin（registry_id、raw byte length/SHA、fixed config root、relative path、deployment_binding_digest），编入最终 production source/wheel 后重新 commit/archive/manifest；**Stage2c**：Architecture+QA 对 exact final commit/tree/wheel/archive/manifest-core 出 addendum，manifest 再以 raw addendum SHA 绑定。任何晚入网保旧 hash 不允许；若确需 hash 不变，只能新 versioned signed registry 契约。
- **Stage3**：QA 才写 QA-only 真实子进程 adapter；必须对最终 exact candidate 重算全部 12 checks、三归档/member、registry/pin、最终 build/manifest core、static ABI/no-injection/local evidence exclusion 并绑定 adapter，全部 PASS 才 `FINAL_READY_BOUND`。缺任一 check 或 TEST_ONLY/owner-only pin 只能 `PREFLIGHT_BLOCKED/NOT_READY`。Stage2 后 source/wheel/archive/manifest/registry/pin/addendum 任一 byte 变都使旧 preflight/adapter 失效并重做 final build/addendum/preflight。

### 13.3 External kill 与 static boundary

candidate 不得含 fault/cutpoint/kill-after-N/env/CLI/config seam/test hook；`recovery_child`、test-only `CONFIG_ROOT`、fixture 不得进 production wheel/import closure/QA entry。candidate 本地子进程重启/self-test 仅 local evidence。只有 Stage3 QA-only adapter 可启动 QA 自有 candidate 进程、记录 PID/退出状态、从 OS 外部终止、再调用声明 recovery ABI；仅 `E-LOCK-010` 与 `D-FS-011` 允许，tag `QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY`。只证 process-death recovery 状态机，不得计 B14/C5/REAL_POWER_LOSS/REAL_WINDOWS_ENOSPC/物理耐久/storage reorder/内部微切点命中。

### 13.4 Scope/errata 与不 waiver 原则

- **Rollback-vs-consumption P1**：未 authored 不得 rollback；migration rollback 仅 pre-switch 且保留 exact authored one-shot consumption，不得删/释放/换 journal 重放；`ACTIVE_SWITCHED` 后禁 rollback；`NOT_APPLICABLE_ROLLBACK` 禁用。按 Architecture 解释写入 QA plan/binding，不改 6dea。
- **H-MIG-002 完整 21-field public envelope**：P2 可选扩展，非 A74 本身 blocker；仍须新规范，非 PASS。
- **全机 single pending**：非 6dea 保证、非额外 blocker；不得声称满足或 waiver。
- **真实 backup manifest/durable verifier**：完整 A74 P0，须 Owner/Architecture 新规范与独立 verifier；私有 `ADBFLOW_90C_V1_DURABLE_BACKUP_V1` 不是 norm。
- **A-KEY-011**：6dea 无正向 proof-source anchor/upgrade，OPEN/fail-closed，不得 WAIVE/PASS；Architecture/QA 可拟新契约候选与独立 vectors/oracle，Owner 决定 trusted backup/canonical policy/custody；未批前 runtime 不得自创 norm。
- affected limited scope 项只能 NOT_RUN/BLOCKED/PARTIAL。新外延不能用 6dea 单独背书或 waiver。机器登记 `item253_scope_errata.json`、`item249_new_contract_extensions.json`（含 Item253 解释），人类说明见 `item253-scope-errata-and-extension-register.md`。

### 13.5 实际验证与当前状态

- `py -3.14 -B -m qa.m7_v21.item253_selftest --output docs/qa/m7-v21/evidence/runtime-actor-enrollment-addendum-v1-selftest.json`：实测 **15/15 PASS、rc=0**；T01–T15 独立 QA-only oracle/TEST_ONLY fixture，逐项含正例/篡改/越权/跨 context/双签/PoP/registry ACL/五字段 pin/rotation/consumption/entry actor/Stage1/Stage3/external-kill/边界等负例。不是 runtime/A74 PASS。
- `py -3.14 -B -m qa.m7_v21.runtime_delivery_selftest --output docs/qa/m7-v21/evidence/runtime-qa-item253-legacy-58-selftest.json`：strict 1.1 兼容迁移后实测 **58/58 PASS、rc=0**；TEST_ONLY fixture 被 production gate 拒绝，evidence validator 的 final-ready control record 明示 schema-only、不是实际 preflight。旧 Item250 evidence 原字节保留。
- 官方 Stage1 tentative `68e51b8…` 已由 Item252 作只读 preliminary，仍为 `PRELIMINARY_ABI_ONLY / NOT_READY`，adapter NOT_BOUND/actor NOT_ENROLLED；其 CONFIG_ROOT/SubprocessAdbTransport seam/internal primitive observability/A-KEY-011 blockers 未被本次规范 ratify 消除。当前无 QA-ready candidate；Stage2 真实资源/final build/addendum 与 Stage3 adapter 未开始。
- A74 PASS 0/FAIL 0/NOT_RUN 74/BLOCKED 0；B14 DEFERRED_BY_OWNER/NOT_RUN、模拟批准撤回、无 seams；C5 未测/BLOCKED，合计 19 未测；总计 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED；无 all-93/full runtime/H0/product/release/认证/API37/设备 PASS，不继承 cfc。本轮未执行 runtime/A74/B/C/fault/cutpoint/seam、未实现 adapter、未用真实密钥/实际 enroll production actor、未改冻结对象、未 push。


## 14. Item255/256 Owner 决定、R3 A-KEY-011 草案 v0.1 QA 独立 vectors/oracle 反馈（2026-12-30）

权威输入只读核对：主草案 `C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.1.md` 41,607 bytes / SHA-256 `22ff64e5f99935befa7d8a624dc3dfac2224100251fb2a3aec2b6685cda1744a`；机器清单 3,460 bytes / SHA-256 `dafdd68bca1078539830906fb70fc508c6cef04d7c07716c1909f780bb75c633`；状态均为明确 **DRAFT，非冻结/非 norm/非实现/非 authority**，无 HOLD。草案不修改 corrected freeze `6dea75f2 / tree 51632f32 / tag object 35c0b5b3`。

### 14.1 Owner 决定与当前状态

- **Item255**：批准 A-KEY-011 采用 Owner-only `OWNER_TRUSTED_BACKUP_SOURCE`，由 Architecture 主笔新修订、QA 共拟独立 vectors/oracle；当前只是草案评审/起草路径，不得预称 revision approved/frozen/new norm。
- **Item256**：Owner 当前不提供专用 QA Windows 身份、非导出 CNG key、管理 key/registry 资源；QA 标 `OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION`，不 production enroll/不伪造 QA actor/READY_BOUND/seam、不再向 Owner 索要或等待。最终依赖 task-bound QA actor 的 A74 为 `NOT_RUN_UNVERIFIED`（0 执行/0 PASS），不是技术 PASS/waiver；允许继续 Stage1 preliminary、QA-only schema/validator/静态 oracle 与 TEST_ONLY local vectors。
- **当前计数不变**：A74 PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0；B14 14 项 DEFERRED_BY_OWNER/NOT_RUN，模拟批准撤回、无 seams；C5 5 项资源不可用未测/BLOCKED；非 A 未测 19；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal `independent_qa_signoff=PENDING_NOT_SIGNED`；无 all-93/full runtime/H0/product/release/认证/API37/设备 PASS；cfc 不继承；未 push。

### 14.2 QA 独立 oracle/vectors 与实际 rc

- `qa/m7_v21/r3_akey011_owner_backup_oracle.py`：纯 stdlib、QA-only 规则级独立 oracle/fixtures。Owner source/issuer 签名显式为 `TEST_ONLY_SYNTHETIC_HMAC_SHA256_PARITY_ONLY`，仅验域/核心字节/错 key/角色分离；**不是 ECDSA-P256/CNG 生产实现**。无真实 Owner key/QA SID/真实 backup/介质写入，不导入/复制 runtime 实现。
- `qa/m7_v21/r3_akey011_owner_backup_selftest.py` + `docs/qa/m7-v21/evidence/item256-r3-akey011-trusted-backup-vectors.json`：实测 **16/16 PASS、rc=0、300 assertions**；10 组完整（组计数 1=4, 2=1, 3=1, 4=1, 5=1, 6=2, 7=1, 8=1, 9=2, 10=2），逐项映射 R3-TB-001…016。覆盖 shared manifest/logical payload/receipt 两 purpose、closed/canonical/base64/duplicate/NaN、Owner source signature/两角色 registry、source cutoff/禁止自铸、P0/P1 custody/durability static、draft-proposed compiled pin/deployment formula/loader override、writer/upgrade protected business ABI、auth hash/token 命名拆分、proof/consumption、forward phases/raw-first journal、rollback/recovery、shared LEGACY migration subset、failure/idempotency/cross identity、secret/private-path leak 与 Item256 状态。
- **机器反馈** `qa/m7_v21/item255_256_r3_feedback.json` + 人类报告 `docs/qa/m7-v21/item255-256-r3-akey011-qa-feedback.md`：逐 clause 给 expected/parity actual/rc、runtime NOT_RUN、45 个 ambiguity IDs/建议、C-01…C-05 Owner 问题/风险/测试假设；方便 Architecture 按 `R3-TB-…` 汇总修订。
- **NOT_RUN/UNVERIFIED（真实实施/资源）**：真实 Owner ECDSA-P256/CNG 签名与 key custody；真实 Owner backup medium ACL/ADS/reparse/hardlink/TOCTOU/root/mount；fsync/flush/reopen/断电/介质耐久/副本/保留；Owner-approved P1 加密/wrapping 与 unlock custody；完整 6dea migration_backup_evidence 32-field schema/crosswalk 与完整 migration journal/oracle 回归；runtime Owner backup writer/loader/pre-r1 proof/journal/commitment/verifier/shared migration verifier；依赖 task-bound QA actor 的最终 A74 A-KEY-011。静态 JSON/receipt/oracle 不证明物理 durability 或生产 crypto。

### 14.3 需 Architecture v0.2 解决的主要歧义（详见机器反馈）

- **TB-003/006 self-hash/signature**：`manifest_digest_input` 是算法常量还是自哈希需澄清（禁止自身 raw SHA 嵌入自身）；manifest signature omitted/empty 二选一；`pin_sha256` 必须明确 exclude-self core；P1 `wrapping_profile_id` 应补入 manifest/pin 条件字段；role token 语法/optional 字段/archive_fact_id 需 closed。
- **TB-005/006 binding**：6dea registry entry 未明确 public key/key_id/algorithm，Owner source key membership/owner actor/source binding/deployment formula/build_code_identity/fixed root token 需 exact 公式与编码；C-04 未定。
- **TB-007/008/010/012 closed ABI**：writer action/result、upgrade request/result/exception field names、status/reason/exit 枚举、confirmation 表示、proof_signature 是否必选及域/core、authorization_decision_token_sha256 命名、consumption planned/authored schema、safe DTO allowlist 都不可留给 candidate 自由决定；建议 v0.2 冻结。
- **TB-009/014 rollback 文字冲突（HIGH）**：TB-009 的 rollback 入口描述与 E-01 “进入前须已有 exact-authored consumption”不完全一致，且 E-01 末句对 pre-r1 的适用范围需明确；建议状态机表冻结 migration/pre-r1 各自 allowed phases（不得早于 authored consumption；COMMITMENT_COMMITTED 起禁 rollback）。
- **TB-011 共享 migration**：草案未列 6dea 外层 32 字段、八结果/十一 phases/十步的 exact machine schema/crosswalk；完整 32-field/6dea regression 在提供前保持 NOT_RUN，QA 只验证 purpose/shared pins/ten-step guard parity subset。
- **C-01…C-05 Owner 决定全部 OPEN**：介质/root/access、P0/P1 加密与 custody、副本/保留/轮换/销毁、Owner admin/source credential custody/isolation、丢失/损坏/换账户恢复；QA 只给建议、风险和 TEST_ONLY 假设，不替 Owner 决定、不把未定当 norm。

Architecture 修改为 v0.2 后，contract worker 须在独立受控新分支/commit 产出 full schema/validator/docs + machine diff/crosswalk；QA 在 exact candidate 重跑完整 vectors/负例与 6dea 回归后，才能讨论新 authority。本轮未修改 Architecture 草案/runtime/candidate/冻结对象，未 production enroll/使用真实密钥/QA SID，未执行 runtime/A74/B/C/seams，未提前宣告修订通过/冻结，未 push。


## 15. Item258/262：R3 Trusted Backup v0.2 独立复核、Owner A 政策输入与 QA_HOLD（2026-12-30）

v0.2 输入只读核对：主草案 51,128 bytes / SHA-256 1d930adfa3fabc9508d0179075b5b82fc3b2e35b4468b655077925289606ee7d、Owner brief 3,763 bytes / SHA-256 2939e558087fe6df31c9ebd5956d3c92911ae3e591e1308543f92a4ed25f8a1c 与给定匹配；resolution matrix SHA-256 60d9e47b84bc234657251fee38c097ad606eb0a59c9b5f6353b4f7f8bfbd3b18 匹配但实际 10,317 bytes 而非 10,315 bytes。按输入身份规则保持 **QA_HOLD**，不 ratify v0.2、不冻结、不称 norm、不授权 runtime。草案状态 DRAFT_FOR_GOVERNANCE_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY。

### 15.1 Owner Item263 e2690 与当前边界

- 独立记录 OWNER_SELECTED_A_ITEM263_E2690：C-01 Owner 专用受保护固定本地备份目录、runtime只读；C-02 P1 Owner 非导出 Windows/CNG key 加密封装；C-03 >=2 独立持久副本、轮换新 backup_fact_id、不覆盖旧 fact/audit、Owner审计销毁；C-04 专用非导出 Owner source CNG ECDSA-P256 + 独立 admin key/identity、runtime只读 public membership；C-05 fail-closed offline Owner recovery、新 fact/reauthorization、不自动重建旧 proof、不释放 consumption。
- 该选择是 v0.3 技术文本与 TEST_ONLY synthetic policy assumptions，**尚未纳入 v0.2**；v0.2 §7 仍写 OPEN_OWNER_DECISION/推荐或替代。当前仅合成规则假设，不创建真实 key/资源、不启用 production P1、不执行恢复/复制/销毁。
- Item256 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION 不变：A74 0执行/0PASS/74 NOT_RUN/UNVERIFIED，B14 deferred/NOT_RUN 无 seams，C5 未测/BLOCKED，共 19 未测；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED，无 READY_BOUND/runtime/full/H0/product/release/认证/API37/device PASS，cfc 不继承，不再向 Owner 索要已拒供 QA 资源。

### 15.2 独立 vectors 与 45-ID 结果

- qa/m7_v21/r3_akey011_v02_oracle.py + r3_akey011_v02_selftest.py：纯 stdlib TEST_ONLY，11 vectors/10 groups/164 assertions，实际 **rc=0、11 PASS**，证据 docs/qa/m7-v21/evidence/item262-r3-akey011-v02-vectors.json（SHA-256 d9bae4825d610441cf569bf463d486e9ad69112106e526adf52e9d92b4007bac）。覆盖 external pin hash/exclude-self、签名 core/raw、purpose 分支、Owner registry/anchor/key membership、UTC cutoff、writer/upgrade closed request/result、receipt/audit/reopen、proof/auth hash split/consumption、pre-r1 11 phases/4 rollback/4 roles、migration 13 phases/11 steps/6 roles/24 raw roles、caller injection/leak boundary、Owner A policy input与 Item256。不是 runtime/A74/真实 crypto/custody/durability PASS。
- qa/m7_v21/item262_v02_feedback.json 逐条包含 45 IDs、original issue/recommendation、matrix resolution、QA disposition/evidence、16 clause 汇总和 11 个 gap/HOLD 记录。QA 独立处置为 28 条正文确认、11 条 residual gap、6 条 Owner A 未进 v0.2；不直接继承 matrix 的 38/2/5 标签。
- 已确认：manifest_digest_input 删除/外置 raw hash/唯一签名 omission；pin_sha256 外置与 exclude-self 概念；无 proof signature；registry source/anchor formula；UTC zero-skew 顺序；auth raw hash 与 decision token 命名拆分；统一 rollback 仅 exact-authored consumption 后且 pre-r1 仅 authored/precommit、verifier/temp absent；consumption 永不释放；32-field 6dea crosswalk、13 phases、11 rollback steps、6 roles、24 raw roles 与冻结 Git 对象实测一致。

### 15.3 精确 residual gaps / v0.3 收敛

- **QA_HOLD**：resolution matrix bytes 10,317 vs 10,315，须修声明或重发 exact-byte 输入。
- **purpose/regex**：manifest/receipt PRE_R1_KEY_UPGRADE 对 pin/writer/proof/journal PRE_R1_KEY_WITHOUT_VERIFIER；统一 canonical enum/mapping。r3backup regex 过松，应冻结 strict lowercase UUIDv4。
- **build/pin**：freeze generated pin module exact relative path、RECORD normalization、build inventory ordering/encoding与 build_input_manifest_sha256 closed schema/formula。
- **durability**：两种 fsync/flush boolean=false 的 receipt/result/reason 语义未定；真实 OS/media 仍 NOT_RUN。
- **closed tables**：journal/proof/planned-auth consumption shorthand、audit_ledger_role、authority_epoch_state/pin、backup_policy_id/version、authorization_decision_token_sha256 上游记录/formula、volume_or_medium_token grammar 未完全机器化。
- **P1/Owner A**：v0.3 正式纳入 C-01…05 A；补 P1 profile/version/algorithm/CNG key/envelope/downgrade、two-copy/retention/rotation/destruction、独立 admin public membership/non-exportability、offline recovery approval/audit/re-auth schema。v0.2 durable_copy_generation>=1 与单 Owner SID/source key 不足以表达。
- **candidate obligation**：32-field prose 已与 6dea 一致，不等于 machine schema/validator/diff/legacy regression 已实现；后续 controlled candidate 须交机器产物与独立回归，QA 再复核。

Human report: docs/qa/m7-v21/runtime-qa-item262-r3-akey011-v02-review.md。Status: qa/m7_v21/item262_status.json。Item258/262 只更新 QA 自有记录，不改 Architecture v0.2、冻结 6dea/tag、runtime/candidate、旧 v0.1 oracle/evidence；未写 adapter、未运行 runtime/A74/B/C/seams、未使用真实密钥/Owner资源、未 push。


## 16. Item265：QA-only gate/preflight output_path 路径缺陷修复（2026-12-30）

定位：旧 Item249 提交 7acf5da 引入，修复起点 6c2a0f5651d60b24b2c372e54fe9ffe5f7ea5512 的 qa/m7_v21/item249_gate.py:471-477，函数 preflight_v2；wrapper runtime_candidate_delivery.preflight_manifest 透传。旧代码先写 .target.tmp，再执行反向 target.replace(temp_target)。纯 QA fixture 实测：目标缺失抛 FileNotFoundError；目标存在时旧目标被搬到 .tmp、正式 target 消失且新 record 被覆盖。旧 output_path 结果不可采信；旧无 output_path 的 committed evidence 保留历史、不改写。

### 16.1 修复与安全边界

- 新增 qa/m7_v21/qa_output_paths.py：resolve_contained_output_path 要求显式存在且绝对的 output_root，并用 normcase/commonpath/相对组件检查；支持 root 内 relative、重复/混合分隔符、root trailing separator、Windows 等价大小写；拒 root 自身、target 文件尾分隔符、任何 ..、escape/prefix sibling、different drive/UNC/device、NUL/ADS、目录目标和已存在 symlink/junction/reparse。map_temp_target_to_output_root 仅在 target 位于 temp_root 内按相对组件映射，禁止 str.replace。ensure_disjoint_from_protected_roots 拒 output_root 与 repo/delivery/manifest root 相同、包含或被包含。atomic_write_text/json 用同父目录 mkstemp + flush/fsync + os.replace，不覆盖外部路径，失败清理 staging。
- 静态 reparse 检查与路径解析不能消除并发写者 TOCTOU；未来输出根必须是 QA-owned/可信 evidence 或 disposable temp root，本修复不声称 race-free OS 保证。
- item249_gate.preflight_v2 与 runtime_candidate_delivery.preflight_manifest 增加 output_root；output_path 非空且缺 root 拒绝；protected overlap 拒绝；最终文件原子发布。Record 仍由同一 schema/semantics 校验，不新增 runtime/adapter/A74 执行路径。

### 16.2 实际测试与证据

- qa.m7_v21.qa_output_paths_selftest：实际 11/11 PASS、49 个实际 condition checks（assertions）、rc=0；覆盖 old reverse replace/old str.replace 复现、relative/absolute/case/repeated/mixed/trailing 正例、escape/prefix sibling/../root/尾分隔符/ADS/NUL/different drive/UNC/device 负例、真实 NTFS junction 被拒、symlink WinError 1314 记 BLOCKED、temp-root mapping、atomic/protected sentinel、历史对象/当前源码检查。Evidence docs/qa/m7-v21/evidence/item265-output-path-selftest.json。
- qa.m7_v21.runtime_delivery_selftest：59/59 PASS、rc=0；新 QA-ITEM265-ST-059 使用既有 synthetic Stage1 fixture 实际调用 output_path + output_root，输出为 PRELIMINARY_ABI_ONLY/NOT_READY/NOT_BOUND，文件回读一致且无 .tmp；缺 output_root 和 output_root 位于 candidate/delivery 内均拒绝且无输出。Evidence docs/qa/m7-v21/evidence/item265-runtime-delivery-and-preflight-selftest.json。
- 回归：qa selftest 23/23；item253 15/15；owner_final_status 28/28；resource 21/21；harness --mode selftest 23 PASS/0 FAIL/0 BLOCKED/0 NOT_RUN；全部 rc=0。py_compile、render_docs、git diff --check 通过。

### 16.3 历史影响、状态与限制

- QA/docs 检索未发现旧 output_path 分支产生的已提交正式结果；adefb768 report/evidence 明确 preflight_v2 调用未传 output_path，返回 record 由证据脚本序列化，故无既有 gate/preflight evidence 需要重写。任何临时旧 output_path 调用都无效，须用修复版本重跑；目前没有这样的保留结果。
- 本次只改 QA 输出路径工具、wrapper、tests、plan/description/status；未改 candidate/runtime、冻结 6dea/tag、官方交付或架构草案；未运行 runtime/A74/B/C/seams、未使用真实密钥，未把修复计 candidate norm/PASS。
- Item256 计数不变：A74 0执行/0PASS/74 NOT_RUN/UNVERIFIED，B14 deferred/NOT_RUN 无 seams，C5 blocked，19 未测；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED；无 READY_BOUND/all-93/runtime/full/H0/product/release/认证/API37/设备 PASS，cfc 不继承，无 push。Status: qa/m7_v21/item265_status.json；报告 docs/qa/m7-v21/runtime-qa-item265-output-path-fix.md。


## 17. Item267：R3 Trusted Backup 草案 v0.3 独立复审与残余登记（2026-12-30）

v0.3 exact 输入独立核对通过：主草案 39,921 / SHA 1a6222354dcf499ac53e14d707afee16321687659e67f991759a0edb3548f88f；45-ID matrix 20,837 / d2ae605145baebc8af42f67832192b92e52a9d20fa1beb84938a9e0337e3bb5e；manifest 4,361 / a10c631dbf945b9e0394ad14fd70a0c096f2e4adf4236cf38519a582d6be9fd1；cover 实际 6,047 / b7f31370070310d77d53c70424f64a99f11ac0704f1c0f8b51643305058ba71e；Owner Item263 2,059 / 9ecc38c721f4b971560e70a77170bd98f991a4b2b56ce1b8f7ac8570b813d6d9。Manifest 的 artifacts 与 v0.2 metadata erratum 原值、Owner、QA v0.2 HOLD 输入等绑定全部重算一致；v0.2 actual 10,317 bytes 的 erratum 已核对，旧 V02-HOLD-01 关闭，无输入 HOLD。状态仍 DRAFT_V0_3_FINAL_TECHNICAL_TEXT_FOR_QA_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY。

### 17.1 新 QA-only oracle/vectors

- qa/m7_v21/r3_akey011_v03_oracle.py + r3_akey011_v03_selftest.py + r3_akey011_v03_feedback.py：纯 stdlib/TEST_ONLY。实际 18/18 PASS、284 assertions、10/10 groups、rc=0；evidence docs/qa/m7-v21/evidence/item267-r3-akey011-v03-vectors.json（22,259 bytes / SHA 2b7c9d27b80f95528555aac184ecf9ff0e66526802f9c2c59b72dbfb88266e23）。不是 runtime/A74/真实 crypto/Windows custody PASS。
- 验证范围：purpose/subject/operation 映射；UUIDv4/role/ref/path；wheel inventory/generated pin 排除/dist-info/RECORD/build identity/build input manifest self-hash 负例；P1 profile/RSA-3072/e=65537/384-byte wrapped DEK/12+16 bytes/AAD/32-byte DEK 的 synthetic parity；三角色 key/custody pins；>=2 copies、durability false/missing/mismatch 失败映射；epoch/previous pin/planned-authored consumption；Owner decision/signature/token/domain/nonce/use ledger replay；volume/root/binding/retirement/recovery；Owner C-01…05 及 6dea 32/13/11/6/24 baseline。

### 17.2 45-ID / 10-GAP 结论

- matrix 自报 45 CLOSED_IN_V0_3_DRAFT_TEXT；QA 不直接采信：26 confirmed、14 rows with residual exact gap、5 text-confirmed machine-delivery obligation rows。Machine feedback qa/m7_v21/item267_v03_feedback.json 含完整 45 行 original issue/matrix basis/QA disposition/evidence/residual IDs。
- V02-HOLD-01 CLOSED；GAP-03/GAP-05 规则文本与 synthetic parity 已收敛（真实资源仍 NOT_RUN）；GAP-01/02/04/06/07/08/10 仍有下列精确残余；GAP-09 仍是 controlled candidate machine schema/validator/diff/6dea regression obligation。
- **V03-GAP-01 HIGH**：allowed_purposes 的固定排列 [PRE_R1_KEY_UPGRADE, LEGACY_90C_MIGRATION] 与“按 UTF-8 字节升序”矛盾；实际 UTF-8 顺序为 [LEGACY…, PRE…]。
- **V03-GAP-02 HIGH**：r3audit:<audit_entry_id> 与 retirement 引用要求 ID，但 audit entry required 表未定义 audit_entry_id，也无 r3audit 固定路径映射。
- **V03-GAP-03 MEDIUM**：ciphertext_b64url 无 exact canonical base64url 类型/round-trip 与 decoded length=logical length 规则。
- **V03-GAP-04 HIGH**：registry 的 OWNER_ADMIN/WRAP_KEY entry 未列 exact public-key/key-id 字段、key_usage/key_protection_profile 枚举、custody evidence raw storage/path/loader contract。
- **V03-GAP-05 HIGH**：artifact_pins 名义 required 但 exact definitions 仍留给 candidate；§7.2 T_LEN 用 authorization_evidence_byte_length、§7.3 用 authorization_evidence_record_byte_length，未声明唯一覆盖/重命名。
- **V03-GAP-06 HIGH**：Owner nonce ledger 无 storage/path/encoding/reopen contract；state-use ledger 为 inline 简写、缺完整 record identity；owner admin signature 缺统一 canonical unpadded DER base64url 类型。
- **V03-GAP-07 MEDIUM**：T_RELROOT 的 COM1…LPT9 是省略号；C-05 三 flags 在 manifest/pin/journal 固定或由 policy 推导，字段位置有余地。
- **V03-GAP-08 HIGH**：lineage rotation_generation 要单调但无 previous-fact link/ledger/authoritative maximum；retirement 无 action→confirmation 映射与 admin signature domain；recovery nonce 要 fresh 但无 create-if-absent ledger/replay guard。

### 17.3 Owner、Item256 与交付边界

Owner Item263 C-01…C-05 全 A 已写入 v0.3 草案规则，不再是 Owner OPEN；仅规则文本/synthetic assumptions，真实 Owner CNG/TPM、ACL/read-only fixed root、two physical copies/destruction/recovery 均不存在或未测。GAP-09 machine artifacts 未交付；v0.3 不 ratify、不冻结、不是 norm、不授权 runtime。

Item256 不变：OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION；A74 0执行/0PASS/74 NOT_RUN/UNVERIFIED；B14 deferred/NOT_RUN 无 seams；C5 blocked；19 未测；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED。无 READY_BOUND/all-93/runtime/full/H0/product/release/认证/API37/device PASS，cfc 不继承；未写 adapter、未运行 runtime/A74/B/C/seams、未使用真实密钥/QA SID、未 production enroll、未 push。状态 qa/m7_v21/item267_status.json；报告 docs/qa/m7-v21/runtime-qa-item267-r3-akey011-v03-review.md。


## 18. Item268：Stage5g exact 58b9b2bc 第三轮 preliminary 与 Observation residual（2026-12-30）

Candidate exact commit 58b9b2bc0d73a04f4c5aedae24003790894b2496 / tree cb31d391a67dee4a8c2d3fc32626496281b65708 / parent adefb768af030fe419af85f9df587c78cdd3b5c7 / branch Xiaowei/adbflow-v22-r2-runtime-6dea，isolated clone clean、6dea 为祖先、adef 直接父、旧 cfc 非祖先；对 6dea 与 adef 的 git diff --check 均 0；55/55 protected blobs/modes equal。官方 manifest 114,087 / SHA 3ef249536d7939d8391143b48d19d7f514433dfea97a657092bbbee9df371b1d 用包含 Item265 修复的 QA HEAD d39931f validate_manifest 0 errors。

### 18.1 Gate、归档、wheel 与 blocker

- preflight_v2 以 QA docs/evidence 为显式 output_root 发布 item268-stage5g-58b9b2b-preflight.json（8,167 bytes / SHA dceaf37337ac2225e99fac352bc81404569b710a8267013c08c48ef5b25281ff）；contained/disjoint=true、文件回读一致、无旧逆向 replace；状态 PRELIMINARY_ABI_ONLY/NOT_READY、adapter NOT_BOUND、actor NOT_ENROLLED_STAGE1_PRELIMINARY、A74 0/0/74/0、runtime_execution_performed=false。Gate 的 ABI/注入/local-exclusion 检查为 NOT_RUN，不能把 identity/archive PASS 当 ABI PASS。
- 独立 archive 重建 bytes/SHA 全匹配：raw 4,208,640 / bb16a179…fe66e；prefixed 4,208,640 / 989f0e9e…43adc；zip 888,043 / 025be8c1…3df5。TAR regular 104（总成员 115/116，含合法目录）、ZIP regular 104，CRC/safe unpack/Git blobs/member TSV 104 rows/无 CR/无 links 检查通过。wheel 331,613 / 6c4e6991…61af、38 members、CRC null、无 encrypted/unsafe/test helper，src/adbflow production files 全在，30 import closure modules 的 Git/wheel/manifest SHA 全等。
- **CLOSED**：actor fixture/caller override（ProtectedActorResolver(state) 只有 state，fixed zero-arg loader，无 fixture bypass）；deployment CONFIG_ROOT/loader monkeypatch（zero-arg loader、frozen/slots CompiledDeployment、无 CONFIG_ROOT/validate/_load_registry_at_root、recovery_child 只改 test fixture state/subclass）；transport/service（AdbFlowService 无 transport/hash/program/leading_args 参数，production_transport 内部构造，SubprocessAdbTransport slots/immutable read-only pins/verify_trust）；internal-only/protected（protected_entries 仅 3 个真实入口，DEPLOYMENT_LOADER/AUTHORIZED_LEGACY_MIGRATION/TRUST_CONSUMPTION_R2/NATIVE_PAIR_STORE/REVISION_STORE/FACT_INDEX 不在 protected ABI）；helper/wheel/diff（helpers 不进 wheel/closure，diff-check 0，无新 seam）。
- **OPEN — Observation**：m7_observation.schema.json 是 closed oneOf，带 roles/redaction/forbidden inputs/side-effects，但 LegacyMigrationReadOnlyObserver.inspect_state 委托 AuthorizedLegacyMigrationR2.inspect_state，后者直接调用禁止的 self._reconstruct(read_only=True)；同时 schema 缺 O_RDONLY/no-follow/after-kill ordering 的 exact fields。即使 read_only 分支当前看似仅 read_existing_migration，仍违反本轮结构要求，且 QA 未运行其本地 tests，不能声称无写或 CLOSED。

### 18.2 证据与状态

- 新 qa/m7_v21/item268_stage5g_audit.py 独立读取 exact Git objects/manifest/gate/archives/wheel 并 AST 审核，实际 rc=0；evidence docs/qa/m7-v21/evidence/item268-stage5g-independent-audit.json（18,316 bytes / SHA 605d3b4859559f3a37d720a23593829b700aa5952d34caa030b9c61ae68039cc）；gate record 上述；报告 docs/qa/m7-v21/runtime-preliminary-abi-58b9b2bc-report.md；状态 qa/m7_v21/item268_stage5g_status.json。
- Residual：ITEM268-OBS-01 _reconstruct(read_only=True) coupling；ITEM268-OBS-02 schema 缺 O_RDONLY/no-follow/after-kill ordering。需拆出结构上不可达 write-capable 方法的 read-only path，或撤下 query protected ABI；并补 exact closed machine fields。未改 candidate/冻结/架构/官方材料；未写 adapter、未运行 runtime 或 candidate 63 local tests。
- Item256/规范计数不变：Owner resource accepted limitation；A74 0执行/0PASS/74 NOT_RUN/UNVERIFIED；B14 deferred 无 seams；C5 blocked，共19未测；总93 PASS0/NOT_RUN88/BLOCKED5；formal signoff PENDING_NOT_SIGNED；R3 v0.3 未冻结非 norm/A-KEY-011 OPEN；无 READY_BOUND/all-93/runtime/full/H0/product/release/认证/API37/device PASS，cfc 不继承，未 push。


## 19. Item270：R3 Trusted Backup v0.4 exact 复审与 GAP convergence（2026-12-30）

当前有效 tuple 独立 bytes/SHA：draft 34,612 / 67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5；final matrix 19,684 / 21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17；corrected cover 5,542 / 6a6fab3c09aa9fb8161223a7a8ef00d4dd66a5528b32e179b2d5d01f6e82dde0；correction 2,635 / 81f523d4f8b8554c318d37405e551981196ab8dac5a8c1384b7df81ff060f82d；revision-2 manifest 5,866 / 29710ab8e27fcc86074c7dd9cebd0b992769338c29732ab3d3e1668316421418。Manifest artifacts/authority inputs 全部重算匹配。

### 19.1 元数据更正历史与 no-HOLD

- 初始封皮曾引用 stale matrix SHA 37b1f8e8…；作废封皮 4,910 / 302fe0aa…44e9、initial manifest 4,562 / 80204a63…4e6e 仅作历史审计，不作当前输入。当前 19,684 / 21c36ec6…da17 被 revision-2 manifest、corrected cover、QA 实际文件三方一致绑定，因此无 HOLD。v0.4 状态仍 DRAFT、not frozen、not norm、not implemented、not authority。

### 19.2 Independent QA result

- 新 r3_akey011_v04_oracle.py、r3_akey011_v04_selftest.py、r3_akey011_v04_feedback.py；实际 18/18 PASS、211 assertions、10 groups、rc=0；evidence docs/qa/m7-v21/evidence/item270-r3-akey011-v04-vectors.json（14,313 bytes / c7af1525596549ff2f3be05e202e1ce766dfa6be80c27c80bb0b7af619405508）；feedback qa/m7_v21/item270_v04_feedback.json（64,130 / a9384bbe82566b3c719ac41737f3c79def69317d44fc1b559aa5522a142d29df）。
- V03-GAP-01…08 全部在文本/QA rule model 闭合：1 [LEGACY_90C_MIGRATION, PRE_R1_KEY_UPGRADE] true UTF-8 order；2 audit_entry_id/action branches/continuous prev/raw/signature/r3audit fixed audit-ledger and copy paths；3 strict T_B64URL_BYTES/cipher len/tag separate；4 per-role closed registry + P256/RSA3072 SPKI/key id/usage/profile/custody locator；5 closed artifact_copy_pin/artifact_pins + unique authorization_evidence_record_byte_length；6 T_SIG_DER_B64URL + closed Owner nonce ledger/state-use record/sequence/path/reopen/replay；7 exact T_RELROOT/reserved regex + C05 booleans forbidden as JSON keys/policy sole placement；8 signed continuous lineage max/retirement mapping/domain/recovery nonce fingerprint+claim ledger/domain/audit pins。
- 45 IDs：26 v0.3 已确认规则在 v0.4 下 reaffirm；14 个 v0.3 residual IDs 全部由 v0.4 文本关闭并经 QA vectors；0 remaining exact v0.4 text gap；5 个 011-01/02/03、014-03、016-01 仍是 GAP-09 machine-delivery obligation。Architecture 可进入 controlled contract candidate，但必须另外提交完整 machine schemas/validator/oracle/crosswalk/6dea 32/13/11/6/24 diff/legacy regression，由 QA/Architecture 独立复核并另行 freeze 后才可 runtime 实现。

### 19.3 Owner、真实未验与计数

Owner C-01…C-05 全 A 仍只是 v0.4 草案规则；真实 Windows CNG/RSA/AES/TPM/provider custody、Owner ACL/fixed root/两份独立物理副本/destruction/recovery、durability/runtime/A74 全部 NOT_RUN/UNVERIFIED。Item256 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION 不变：A74 0执行/0PASS/74 NOT_RUN/UNVERIFIED，B14 deferred/NOT_RUN 无 seams，C5 blocked，19 未测；总 93 PASS0/NOT_RUN88/BLOCKED5；formal signoff PENDING_NOT_SIGNED；无 READY_BOUND/all-93/runtime/full/H0/product/release/认证/API37/device PASS，cfc 不继承。未写 adapter、未运行 runtime/A74/B/C/seams、未用真实密钥/QA SID、未 production enroll、未 push。报告 docs/qa/m7-v21/runtime-qa-item270-r3-akey011-v04-review.md；状态 qa/m7_v21/item270_status.json。


## 20. Item271：Stage5h c45a9221 fourth preliminary 与 OBS-01/02 判断（2026-12-30）

Exact candidate c45a92214bd7e6216edb8bda8e76ac4ea117a57b / tree 0a0e963f4ce70a7c5e18b71b50aa3ac969897fee / parent58b9b2bc0d73a04f4c5aedae24003790894b2496 / branch Xiaowei/adbflow-v22-r2-runtime-6dea；isolated clone clean；6dea 祖先、58b9 直接父、旧 cfc 非祖先；diff-check 0；55/55 protected equal；delta vs58b 11 files +1971/-170，vs freeze45 files。Manifest117,361/0cf61f62c4cd439bbcf4746a8c74712c312cbe9600f6a0dfcce740425096daa5，QA validate 0 errors。归档 core.autocrlf=false 独立重建：raw4,300,800/6351435370798e8574317671e55823b8612b7e9998ba04bf7b9c64dfa0cb0b15、prefixed4,300,800/8829b61dd125cc3b59da48939f7e0bd3169cbfb5d4169aad5518829c28a2cd77、zip911,016/35d7c6b5c05ae16ca846457705ff67ed13f0ce6ba18274c0a51ed99cf53d54af；108 regular/Git blobs/member TSV 30,494/1cd5b0bb…8b71/CRC 全过；wheel344,899/47dd79ae9d04dc07278cd3671259bc510d7e3a145254eb41da95a9dfd7e85f50，40 members，无 helper/unsafe/encrypt，import closure 全等。

### 20.1 Gate 与 OBS-01/02

- QA HEAD32af6d7422266d673b68633a7a06a095ccf2d8a4（含 561c8ca）的 preflight_v2 原子发布 item271-stage5h-c45a9221-preflight.json（8,227 / c0d32ee857b8912f82398ab26adf889c381675199bed11a5b40ea2a2f52c39bc）；contained/disjoint、no staging、file readback true；PRELIMINARY_ABI_ONLY/NOT_READY、adapter NOT_BOUND、actor NOT_ENROLLED_STAGE1_PRELIMINARY、A74 0/0/74/0、runtime_execution_performed=false。
- **OBS-01 CLOSED_STATIC_STRUCTURAL**：LegacyMigrationReadOnlyObserver.inspect_state only calls inspect_migration_read_only + pure DTO validator；旧 AuthorizedLegacyMigrationR2.inspect_state 已薄委托同一 helper且非 protected entry。m7_readonly_observation imports 不含 migration/consumption/revisions/native/locking state machines；AST mutating/authority calls empty；POSIX O_RDONLY|O_NOFOLLOW + rb，Windows CreateFileW GENERIC_READ/FILE_SHARE_READ/OPEN_EXISTING/FILE_FLAG_OPEN_REPARSE_POINT + before/after identity；ReadOnlyStateFs 仅 lstat/scandir/read；missing/corrupt 只 redacted error，不生成 approval/ledger/pointer/repair；bootstrap inspect AST 无 write/recovery/lock call。真实 OS no-byte-change/ACL/reparse/ADS/after-kill 仍 NOT_RUN/UNVERIFIED。
- **OBS-02 OPEN**：contract 1.1 有 closed keys、O_RDONLY/GENERIC_READ 与 Windows/POSIX no-follow flags、forbidden inputs/side effects/redaction、fail-closed、after-kill ordering；但仍缺 exact machine fields：ADS/alternate-stream reject、root_confinement、path-escape reject、OPEN_READ_ONLY→READ→CLOSE timing/lstat/handle invariants、closed rejection codes、explicit wait/reap completion。源码中的额外检查不替代 schema closure。新 residual ITEM268-OBS-02_REMAINS_OPEN；建议 contract 1.2 补些字段再复核。

### 20.2 Regression 与边界

actor fixture/caller override、deployment loader/CONFIG_ROOT/monkeypatch、AdbFlowService/transport injection、internal-only protected surface、helper/wheel/diff 均保持 CLOSED；无新 seam/weak ABI/fail-open/B/C entry。新 audit qa/m7_v21/item271_stage5h_audit.py（21,383 / ceab6e89853e46d7984faa285126442ddbc71ddbcb5c2c34caab608aaafe3de5，rc0）；evidence docs/qa/m7-v21/evidence/item271-stage5h-independent-audit.json（28,468 / 33664f5ede75a3804811f4b711915851dd6b3867f957d8a8e4607b5bcc609377）；报告 docs/qa/m7-v21/runtime-preliminary-abi-c45a9221-report.md；状态 qa/m7_v21/item271_stage5h_status.json。未运行 runtime/candidate 69 local tests/A74/B/C/seams、未写 adapter、未真实 enroll、未改 candidate/freeze/architecture/旧证据、未 push。Item256/A74 0/0/74/0、B14 deferred 无 seams、C5 blocked、19未测、总93 PASS0/NOT_RUN88/BLOCKED5、formal signoff PENDING_NOT_SIGNED；R3 v0.4 未冻结非 norm/GAP09 candidate 未交/A-KEY-011 OPEN；无 READY_BOUND/runtime/H0/product PASS，cfc 不继承。


## 21. Item272：Stage5i 0cd5009f fifth preliminary 与 Contract 1.2 逐字对照（2026-12-31）

Exact candidate 0cd5009fffc68a0d63b067bef2596536580f928b / tree ee4c2efe71d6fcc18d5754cc875bc5b69d03b25e / sole parent c45a92214bd7e6216edb8bda8e76ac4ea117a57b / branch Xiaowei/adbflow-v22-r2-runtime-6dea；isolated clone clean；confirmed freeze 6dea 为祖先、c45a9221 直接父、旧 cfc 非祖先；diff-check rc0；55/55 protected blobs/modes equal；Stage5i 相对 Stage5h 8 files +2289/-20，相对 freeze 47 files +19318/-485。Architecture ruling adbflow-m7-observation-contract-1.2-ruling.md 实测 8,104 / 3ceee037be91acc840559c85a44428b4c5fe0b2961990fc4dcebbe960d5be767。Manifest 118,517 / 90c4171814d875e0a399bd32b6a3d1a76ed5f338ce252514e58701acb7b41e6f，QA validate 0 errors；Stage1 report 9,878 / 07839bce118ca228e6e7b1d44a283f5959dd8ecb71b090cb33a0637fb66ad58a；handoff 3,955 / 05352905bade23aa035bae6adcf8b339aef583b851bbbda525886743d5d83043。

- 归档以 core.autocrlf=false 独立重建全匹配：raw 4,382,720 / f31816b815183790c1156d2e5b64f57990e9aa0dc44a5637253beab5e6c0aee8；prefixed 4,382,720 / a021116e23676dbb3e528c7de9ba0ba3d6716a3add563a14cd50dd4e06b5d502；ZIP 928,354 / 918de8d4083f686d25b6885ed8a3e64ce57581d7cab437c9917d5384761f7f53。110 regular files、PAX/CRC/Git blobs/无 CR-LF 漂移、member TSV 31,111 / ab065d8090c800cdcd0825b01cf36ef99cfcbefcb24de84e806fe72aa051462f（110 unique rows/0 bad）均通过；wheel 353,439 / 1bac54979f60a8222961932726c7a8861a60f4ce0f620d994541cc78abbf0c25，40 members，32 import closure modules Git/wheel/manifest 三方全等；helper/test/pycache/unsafe 不在 wheel。
- 修复版 QA gate（运行 HEAD 55281a1954fe1adc6d3d30d152d48e1a1516edfe，含 561c8cab）以 output_root=QA docs/qa/m7-v21/evidence 原子发布 item272-stage5i-0cd5009f-preflight.json（8,288 / cceaf52826f6669f3bfa136e9e25875a259dcec1a8b9347488efb33648e3d275）；contained/disjoint true、no staging、旧 reverse replace absent、record schema errors=0。状态 PRELIMINARY_ABI_ONLY/NOT_READY、execution_ready=false、a74_execution_allowed=false、adapter NOT_BOUND、actor NOT_ENROLLED_STAGE1_PRELIMINARY、A74 0/0/74/0、runtime_execution_performed=false；gate ABI/injection/local-exclusion 三项 NOT_RUN。
- **OBS-01 保持 CLOSED_STATIC_STRUCTURAL**：LegacyMigrationReadOnlyObserver.inspect_state 仅 inspect_migration_read_only + validate_migration_observation；readonly module imports 无 write/lock state machine，AST mutating/authority calls empty，POSIX O_RDONLY|O_NOFOLLOW + rb、Windows GENERIC_READ/OPEN_EXISTING/FILE_FLAG_OPEN_REPARSE_POINT；bootstrap/兼容 inspect 无 forbidden calls。真实 OS no-byte-change/ACL/reparse/ADS/after-kill/wait-reap 仍 NOT_RUN/UNVERIFIED。
- **OBS-02 保持 OPEN/HOLD（A–F 六组全 OPEN）**：候选 m7_observation.schema.json 57,192 / 37e9320547c6886f21860a32c959d7ead43546412ed98e0558f0c67a053249f1 标 schema_version=1.2，所有 object additionalProperties=false 且自洽，但逐字不合 Architecture Contract 1.2：A ADS 缺 alternate_data_stream_policy/ads_check_required/ads_rejection_code/alternate_stream_count/ads_check_status，用 OBS_REJECT_ADS_PRESENT 别名；::$DATA 是 unnamed default DATA stream，并非 named ADS，但 state.py:124 非 Windows 返回 0 而非 NOT_APPLICABLE+null。B 根约束用旧字段，缺 root_confinement_required/mode/root_binding_digest/closed path_policy，OBS_REJECT_PATH_ESCAPE 与 stage 不合约。C READ 实际 7-event 旧序（CLOSE 在 AFTER_LSTAT/IDENTITY 前）、HANDLE_IDENTITY_CHECK 别名、open_mode=READ_ONLY，缺 exact timing/no-read/close verification flags 与 root/type/reparse identity。D 实际 23 rejection codes/12 stages，仅 3 个名称重合，缺 13 exact codes、20 aliases 禁用，成功/失败 stage nullability 与非别名错误 detail 不合。E 用 7 个 QA_* 别名与 QA_WAIT_REAP_COMPLETED，非裁定 16-event OBS_* 序，缺 external_kill_actor/wait_reap_required/wait_reap_completed 常量/wait_reap_result/post_kill_termination_observed；schema boolean 未 const true。F 整体 26 $defs 自洽但 contract_version 缺、六组别名/枚举/顺序替代裁定。
- Residual IDs：ITEM272-OBS-02_REMAINS_OPEN、ITEM272-OBS-02-A_ADS、B_ROOT_CONFINEMENT、C_READ_LIFECYCLE、D_CLOSED_REJECTION、E_WAIT_REAP、F_WHOLE_SCHEMA。建议 Runtime 逐字采用 Contract 1.2 的 field/enums/events（16 codes/10 stages/10 read events/16 after-kill events），删除别名，补 validator 负例后交新 exact Stage1 candidate，再由 QA 独立复核；候选 74 local tests 仅 CANDIDATE_LOCAL_EVIDENCE_ONLY，QA 未运行。
- New QA-only audit qa/m7_v21/item272_stage5i_audit.py（43,697 / 186f9ea840021d032965b17782927519038e772c0c0c78223854c37dd7746aad，rc0）；evidence docs/qa/m7-v21/evidence/item272-stage5i-independent-audit.json（99,245 / dfb77ec11cfdc4a3db99e3bb629cf06889240347cfb01b210063b7ee5b733bfe）；报告 docs/qa/m7-v21/runtime-preliminary-abi-0cd5009f-report.md；状态 qa/m7_v21/item272_stage5i_status.json。其余 actor/deployment/transport/internal-only/helper-wheel-diff 均保持 CLOSED，protected ABI 仅三项，internal-only IDs 不在 stable surface，无新 seam/weak ABI/fail-open。未改 candidate/runtime/freeze/Architecture/官方交付/旧证据，未写 adapter、未运行 runtime/A74/B/C/seams、未 production enroll、未 push；Item256 与计数不变（A74 0/0/74/0、B14 deferred 无 seams、C5 blocked、19未测、总93 PASS0/NOT_RUN88/BLOCKED5、formal signoff PENDING_NOT_SIGNED；R3 v0.4 未冻结非 norm/GAP09 OPEN/A-KEY-011 OPEN，无 READY_BOUND/runtime/H0/product PASS，cfc 不继承）。


## 22. Item273：Stage5j f120463e sixth preliminary 与 Contract 1.2+clarification 逐字对照（2026-12-31）

Exact candidate f120463eb955a410d807091b4ed12dbb16dff891 / tree 8d86479e31952ccb97a8e345425e775fa421af05 / sole parent 0cd5009fffc68a0d63b067bef2596536580f928b / branch Xiaowei/adbflow-v22-r2-runtime-6dea；isolated clone clean、6dea 祖先、0cd5009f 直接父、旧 cfc 非祖先；diff-check rc0、55/55 protected equal；vs parent 11 files +1872/-1388，vs freeze 48 files +19802/-485。权威 ruling 8,104 / 3ceee037be91acc840559c85a44428b4c5fe0b2961990fc4dcebbe960d5be767；clarification 7,500 / dfa295f851cfb7664c7985772928d132437d91f23f907f4658cf5102dab172ec，均独立实测匹配。Manifest 119,163 / 25d01bf1af25d6dff2300d9bf5a4138cd9133353900d79cf94ef7f71557e6f4e，QA validate 0 errors；Stage1 report 10,678 / 3c8dce02512470b9dc3940c167ff18199844aff01e3242d50bdea6403f7ec6db；handoff 4,423 / 60860eaaa68045b6ed2d4c20e4f8e268faabedd44a150123d10ab4a7b1f636e7。

- 三归档 core.autocrlf=false 重建匹配：raw 4,403,200 / 60b3920c38039b23e0c3ac66883dcdead80216243ad9e772fb5b16f662c15a6f；prefixed 4,403,200 / 873bf329260adeb51f22acc1126a8f33e0606221681962c5f123b419a472a0ad；ZIP 933,708 / a6e6dccc4032ad4b13e7f46be47b272e92e3f97e7a519fdfa7e8997fe51bb9fb。111 regular files、PAX/CRC/Git blobs/member TSV 31,428 / 63bee1b480f5ffcb7f107ef7df4ac2bfad56482ef3fb05492e8def47a903743b（111 unique/0 bad）均通过；wheel 352,958 / 6f71333aa8af296951b374c34549fb5d8b1b82af38e9285ed382176a629aa20c，40 members，32 import closure 三方全等，无 helper/unsafe/encrypt。
- 修复版 gate（QA HEAD d54a8ec9，含 561c8cab）原子发布 item273-stage5j-f120463e-preflight.json（8,288 / dfc8ecf2709d079f73dc69e84d99f67dec39addf6f8aa1b578977d9d4ff8e0d1）；contained/disjoint/no staging/无旧 reverse replace；PRELIMINARY_ABI_ONLY/NOT_READY/NOT_BOUND/NOT_ENROLLED_STAGE1_PRELIMINARY/A74 0/0/74/0/runtime_execution_performed=false；ABI/injection/local-exclusion 三项 NOT_RUN。
- **OBS-01 保持 CLOSED_STATIC_STRUCTURAL**：inspect_state 只到 inspect_migration_read_only/pure validator；readonly module 无写/锁/恢复 call，POSIX O_RDONLY|O_NOFOLLOW+rb、Windows GENERIC_READ/OPEN_EXISTING/FILE_FLAG_OPEN_REPARSE_POINT；新流生命周期保持打开到 after-lstat/identity compare 后 close+closed verification；真实 OS 仍 NOT_RUN。
- **OBS-02 OPEN/HOLD（A/B/D/E/F OPEN；C CLOSED）**：A 虽已采用四个 exact policy/result fields、删除 allowed_stream_names 且 ::$DATA 不计 named ADS，但仍多出并强制禁止的 reject_code；success DTO JSON Schema 未机器约束 DETECTED/CLEAR/NOT_APPLICABLE 与 count 关系，且实际 named ADS 失败映射为 generic MigrationError 而非 DETECTED+OBS_REJECT_ADS。B closed path_policy/code/stage 已合约，但实现 _identity_from_stat/_identity_from_lstat_signature 只用 state_root_binding_digest(root)，m7.py:93-102 仅哈希 root lstat dev:ino，未绑定 compiled/deployment（clarification B 要求），仍 OPEN。C exact 10-event/READ_ONLY_NO_FOLLOW/flags/identity 无 mtime、静态流在 read/after-lstat/identity compare 后 close 并验证，CLOSED（真实 OS NOT_RUN；B digest 值问题归 B）。D 16 codes/10 stages/closed oneOf 已对齐，但 code_stage_map 5 项违背澄清：PARTIAL/CORRUPT 应 READ（候选 BEFORE_OPEN）、IDENTITY_MISMATCH 应 AFTER_LSTAT（候选 IDENTITY_COMPARE）、BEFORE_AFTER_MISMATCH 应 IDENTITY_COMPARE（候选 AFTER_LSTAT）、UNSUPPORTED_PLATFORM 应 PATH_VALIDATION（候选 BEFORE_OPEN）；validator 仍锁错表，实际 query 只抛 generic MigrationError。E 16 OBS_* 顺序、字段值与无 QA_* alias 均正确，但 contract、两份 closed schema、validator 与 candidate report 仍强制明确禁止的 precondition_is_wait_reap_completed=false，E OPEN。F contract_version=1.2、所有对象 closed 且自洽、outcome oneOf 两分支 closed，但 A/D/E 违约使整体 schema 仍不合 Contract 1.2。
- Residual IDs：ITEM273-OBS-02_REMAINS_OPEN、ITEM273-OBS-02-A_ADS、B_ROOT_CONFINEMENT、D_CLOSED_REJECTION、E_WAIT_REAP、F_WHOLE_SCHEMA。需删除 A 的 reject_code 与 E 的 precondition 字段，修正 D 5 项映射/validator、将 root_binding_digest 绑定 protected root handle+compiled/deployment，并实现 exact ADS/拒绝结果后交新 exact candidate。新 audit qa/m7_v21/item273_stage5j_audit.py（64,233 / c95016c99829b119fcf3cc85532da6d3aa2f9874db5b51746a0ec0973dd1c75f，rc0）；evidence docs/qa/m7-v21/evidence/item273-stage5j-independent-audit.json（75,796 / 4a6c68ad1c4a4f06f317de9294bd6d5fe1cf8072f8a0ea78f022ddbbf208c7a8）；报告 docs/qa/m7-v21/runtime-preliminary-abi-f120463e-report.md；状态 qa/m7_v21/item273_stage5j_status.json。其余 actor/deployment/transport/internal-only/helper-wheel-diff 均 CLOSED，protected ABI 仅三项，无新 seam/weak ABI/fail-open。未改 candidate/runtime/freeze/Architecture/官方交付/旧证据、未写 adapter、未运行 runtime/candidate 76 local tests/A74/B/C/seams、未 production enroll、未 push；Item256/计数不变（A74 0/0/74/0、B14 deferred 无 seams、C5 blocked、19未测、总93 PASS0/NOT_RUN88/BLOCKED5、signoff PENDING_NOT_SIGNED；R3 v0.4 未冻结非 norm/GAP09 OPEN/A-KEY-011 OPEN，无 READY_BOUND/runtime/H0/product PASS，cfc 不继承）。


## 23. Item276：R3 A-KEY-011 v0.4.4 exact contract candidate 独立 QA 复核（2026-12-31）

审计对象 candidate ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.4：tip 528b2665b9ec49881ccd105838a4e1c96b696a14 / tree e3565be8764aad314ee6d6e8058e1e5d35e5af77，machine subject 40e42ab9be8900425e44ce0e76029fbfa8d4b496 / tree 501d6716889cdecefbe0588a79eca90d84e30199，parent/direct ancestry、base 6dea 为祖先、11 commits、worktree clean、protected 55/55 equal；90 个新增文件全在授权候选子树，无冻结路径改动、tip/tag 检查通过。Envelope 18,950 / 8a7cb37d…c59 与 Architecture 16,763 / b9be8ba1…d1c 独立匹配；manifest 45,710 / 4b9b46ff…9c9b，20 subject + 2 evidence + envelope 8 inputs + 9 original v0.4 inputs 全部 bytes/SHA 匹配，90/90 blob=worktree、UTF-8 无 BOM。**QA 独立 verdict：HOLD。**

- **HOLD-01 HIGH — oracle extra-field/禁键 fail-open**：schema 本身为 2020-12、57 defs、25 types、37 typed objects 全 closed，validator/CLI 与 schema PASS，但直接调用独立 oracle_record_ok 对 45 个 ACCEPT record vectors 加 unexpected_extra_field 时，27/45（14/25 类型）仍返回 True；加旧 alias authorization_evidence_byte_length 仍接受 27/45；加 C05 禁键 automatic_recovery 仍接受 26/45（13 类型）；validator 对这些全部拒绝 SCHEMA_INVALID。Oracle 没有独立 closed-schema/禁键 gate，177 vectors 缺少 generic extra-field 负例，因此 agreement 假绿；必须修复 oracle、补向量并重跑。
- **HOLD-02 MEDIUM — crosswalk 缺 schema path**：45 resolutions/8 gaps/5 obligations IDs 与 matrix 全等；1749 refs/2900 symbol occurrences 全部解析，refs 170 unique、symbols 109 unique、无 dangling、53 行均有 ACCEPT/REJECT；但 53/53 行没有任何 schema path/JSON pointer，technical_input 只含 v04 matrix。legacy-6dea-diff-v0.4.1.json 仍标 v0.4.1 且不在 v0.4.4 manifest（字段内容独立与 frozen/current schema 相等），建议更新/纳入当前机器证据。
- **HOLD-03 MEDIUM — git diff --check**：6dea..tip 90 files/+112294 通过，但 diff --check rc=2，5,693 行诊断/2,848 whitespace 行/15 文件，包括当前 contract-candidate-v0.4.4.md 139 行（CRLF bytes 20,540）。.gitattributes -text 保留字节的解释需治理明确/新 envelope 钉住，或规范化后重新交 exact candidate。
- 正面验证：schema --schema-check rc0、matrix 25/25 rc0、vector_runner 177/177（50 ACCEPT/127 REJECT、633 assertions，重跑 534,136 / c1792b86…44ef 与 committed 完全相同）、unittest 119/119 rc0、coverage 25/25/9 consumers/0 direct bypass、manifest accounting 0 errors、clean-checkout 87 subject/9 inputs 0 mismatches。9/9 noncanonical audit raw negative 独立解码为 pretty-indented noncanonical JSON（6×3317B、retirement 1139B、recovery 2×1133B），validator/oracle 直接探针均拒绝 exact AUDIT_RAW_NOT_CANONICAL_V1、CLI 9/9 rc30；前轮 H-01 九路径关闭。Legacy 6dea frozen 862,490 / ae073fed…3bf 的 32 fields/13 phases/11 rollback/6 roles/24 raw roles 与 legacy diff 全等；new migration_backup_evidence 70 required=31 same +39 new（37 legacy listed +2 split），旧 auth alias 不在新 schema，C05 keys 不在 schema，owner_recovery_policy const 位于 7 record。
- QA-only audit qa/m7_v21/item276_r3_v044_candidate_audit.py（47,238 / 1320037507043ed8b717722ddbd5b791a4f2b30a243083f2416c0c1d00b07097，rc0）；evidence docs/qa/m7-v21/evidence/item276-r3-akey011-v044-independent-audit.json（124,079 / c737f37499c5df36ca3eb23b5fe22e245bbc72f73fe20834f9f590be3505e0b2）；feedback qa/m7_v21/item276_r3_v044_feedback.json（32,991 / d60c8b9ce612b80a3f9bfcf99a7639fd1f2e1dbb5ad1352b9f58e77f406b7380，逐条 45/8/5 状态）；报告 docs/qa/m7-v21/runtime-qa-item276-r3-akey011-v044-contract-candidate-review.md；状态 qa/m7_v21/item276_status.json。未改 candidate/frozen6dea/tag/旧草案/旧证据，未写 adapter、未运行 runtime/A74/B/C/seams、未使用真实资源/密钥、未 push。R3 v0.4 未冻结非 norm、A-KEY-011 OPEN、GAP09 尚未验收；Item256/A74 0/0/74/0、B14 deferred 无 seams、C5 blocked、19未测、总93 PASS0/NOT_RUN88/BLOCKED5、formal signoff PENDING_NOT_SIGNED 不变。


## 24. Item277：Stage5k 369634a8 第七轮 preliminary 与 Contract 1.2+clarification1/2（2026-12-31）

Exact candidate 369634a83081755de8dfb0dc54f77ce79495a587 / tree 2c77bd887935ff42e159eb3cfed3f2c8d878b25c / sole parent f120463eb955a410d807091b4ed12dbb16dff891；isolated clone clean、6dea 祖先、旧 cfc 非祖先；diff-check rc0、55/55 protected equal、vs parent 16 files +5223/-967、vs freeze 50 files +24058/-485。Ruling 8,104/3ceee037…e767、clarification1 7,500/dfa295f8…72ec、clarification2 5,530/f58115c4…5270 均匹配。Manifest 121,109/ea074f7a…a6，QA validate 0 errors；Stage1 report 12,856/4393a4be…a6，handoff 5,202/ce0e58d0…df64，closure table 5,588/76b3449b…992d；三归档 raw 4,556,800/259a3555…f97e、prefixed 4,556,800/bb01d4aa…7d4d、ZIP 948,498/6e722d15…ddec，113 regular/members TSV 32,046/37e7d7c3…0c67；wheel 358,963/b1b03766…d6bd，40 members，32 import closure 全等。

- 修复版 gate（HEAD 118447d0，含 Item265 561c8cab）原子发布 item277-stage5k-369634a8-preflight.json（8,349/89e1fe045b0c40fb9b8661ad85ea10f67760a8e81c86ff7ec54d2ab7c8198804）；contained/disjoint/no staging/旧 reverse replace absent；PRELIMINARY_ABI_ONLY/NOT_READY/NOT_BOUND/NOT_ENROLLED_STAGE1_PRELIMINARY/A74 0/0/74/0/runtime_execution_performed=false；ABI/injection/local-exclusion NOT_RUN。
- **OBS-01 CLOSED_STATIC_STRUCTURAL**：readonly 调用图无写/锁/恢复/authority calls；POSIX root+file O_RDONLY|O_NOFOLLOW、Windows root CreateFileW backup semantics 与文件 OPEN_EXISTING|FILE_FLAG_OPEN_REPARSE_POINT，流经 READ/AFTER_LSTAT/identity compare 后 close+verified；真实 OS NOT_RUN。
- **OBS-02 OPEN/HOLD；A CLOSED、C CLOSED、E CLOSED；B/D/F OPEN**：A 四字段 policy 精确，无 reject_code，成功 schema 为 closed CLEAR(count0)/NOT_APPLICABLE(null) oneOf，ADS rejection 分支为 DETECTED/count>=1/OBS_REJECT_ADS/PATH_VALIDATION，实际 Windows ADS error 返回结构化拒绝。C exact 10 OBS_* order/flags/identity/close-after-lstat 保持。E precondition_is_wait_reap_completed 已从 active contract/schema/validator/Stage5K report/source 全部删除（仅 tests 负例引用）；16-event OBS order 与 wait/reap values 精确。D 16/10 map 与 5 项修正已落实，schema outcome/rejection 分支与 actual structured failure 路径闭合；但手写 validate_observation_rejection_record 仍允许非 ADS rejection 携带 alternate_stream_count/ads_check_status 并到达 return，而 JSON Schema 非 ADS inner branches additionalProperties=false 必拒，故 D/F OPEN。B 实现用了错误 domain “adbflow.observation.root_binding.v1”，把 domain/root_handle_identity 作为 JSON 嵌套字段，省略 compiled_fixed_root_id/state_root_binding_digest/root_open_mode/root_reparse_or_alias_state 等 flat 字段；CompiledDeployment 无 compiled_fixed_root_id/expected root binding，bind_root/verify 只自洽重算不比对 compiled pin。独立 synthetic vector candidate formula SHA afb99d69… vs required 8b21e162…，B OPEN。
- Residual IDs：ITEM277-OBS-02_REMAINS_OPEN、ITEM277-OBS-02-B_ROOT_BINDING、ITEM277-OBS-02-D_REJECTION、ITEM277-OBS-02-F_WHOLE_SCHEMA。需按 clarification2 精确公式（domain ASCII||0x00||canonical flat 9-field；compiled root id/deployment/state root/open mode/root handle identity）并比较 compiled expected pin；手写 rejection validator 对非 ADS 禁 ADS 字段后交新 exact candidate。Audit qa/m7_v21/item277_stage5k_audit.py（87,659/600d55c9…ae92，rc0）；evidence docs/qa/m7-v21/evidence/item277-stage5k-independent-audit.json（73,575/11e1a12a…b2b）；报告 docs/qa/m7-v21/runtime-preliminary-abi-369634a8-report.md；状态 qa/m7_v21/item277_stage5k_status.json。其余 actor/deployment/transport/internal-only/helper-wheel-diff 均 CLOSED；未改 candidate/frozen6dea/architecture/旧证据、未写 adapter、未运行 runtime/candidate 82 local tests/A74/B/C/seams、未 production enroll、未 push；Item256/计数不变（A74 0/0/74/0、B14 deferred 无 seams、C5 blocked、19未测、总93 PASS0/NOT_RUN88/BLOCKED5、signoff PENDING_NOT_SIGNED；R3 v0.4 未冻结非 norm/A-KEY-011 OPEN/GAP09 未验收，无 READY_BOUND/runtime/H0/product PASS，cfc 不继承）。


## 25. Item278：R3 A-KEY-011 v0.4.5 exact contract candidate 独立 QA 复审（2026-12-31）

Candidate ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5：tip 5e8e600751b9527c91468784413c7d381b7cc15c / tree f2d38598fa860d696a292bd76b82c4904e08a24e，machine subject e1a055fa859c2b456658286a87145ab3d8c33b9d / tree 2e358270403d14f91d7a9924d044df8246415b80，base 6dea75f225b86252130b02be914828727a85187a；isolated clone clean、base 祖先、sole parent subject、旧 v0.4.4 tip 528b2665 保留、corrected tag 未移动、无新 tag；base..tip 117 新增文件/+174828/-0 全在授权范围、55/55 protected blobs/modes equal、git diff --check rc0。Envelope 44,889/349f959b…8724、Architecture 16,485/d17a0451…903d、manifest 98,347/61323d31…8db48a7f34、schema 158,213/4baec5fe…c7ff0 均独立匹配；29 subject +2 evidence +9 envelope inputs +9 原 v0.4 输入 bytes/SHA 全等，117/117 blob=worktree、UTF-8 无 BOM/NUL，32 当前 authored paths LF/无 trailing whitespace，21 历史例外原字节未变并已入 .gitattributes/manifest。

- **独立 QA verdict：ACCEPT_FOR_NEXT_GOVERNANCE_REVIEW；findings=[]。** 仅推荐供 Architecture/治理继续其独立流程，不是 qa_signoff/freeze/norm/tag/runtime/product PASS；正式 signoff 仍 PENDING_NOT_SIGNED。
- **QA-V044-HOLD-01 CLOSED_INDEPENDENT_QA_V045**：oracle_closed_v045 仅标准库、静态 SHAPES 与当前 schema core 完全相同，oracle 在 semantic dispatch 前调用 gate。shipped closed gate rc0（175 root +10 nested=185）。QA 自有语料从 25 legal ACCEPT baselines 构造 4,350 schema-invalid mutations（420 single forbidden across 60 object nodes、25 combined、1,070 wrong type、1,050 deleted/missing、50 root wrong type、1,717 domain/branch、18 record_type branch），QA/候选 schema、gate、validator、oracle false accepts 全为 0。
- **QA-V044-HOLD-02 CLOSED_INDEPENDENT_QA_V045**：crosswalk 53 rows（45+8）全有 current-schema pointers，208/208 可解析（51 unique）；1,770 row refs +185 supplemental=1,955 refs 覆盖 362/362 vectors，orphan=0、rule symbols 2,973 occurrences/114 unique 全解析；schema/matrix/legacy bindings 全匹配。Legacy 6dea 32 fields/13 phases/11 steps/6 roles/24 raw roles 相等，新 migration_backup_evidence 70 required：31 same、旧 auth sha split 为 record length/hash，旧 alias 与 C-05 禁键不在 schema，owner recovery const 位于 7 types。
- **QA-V044-HOLD-03 CLOSED_INDEPENDENT_QA_V045**：diff-check rc0，32 authored LF/no trailing whitespace，21 historical exceptions unchanged/无当前文件重叠，manifest 由外部 envelope 自外钉住且 post-subject 仅 manifest+2 evidence。
- 实测：schema-check rc0、matrix 25/25 rc0、full-suite rc0、vector_runner 362/362（50 ACCEPT/312 REJECT、1,373 assertions；QA rerun 825,446/88b2d28d…79fb 与 committed 相同）、unittest 125/125 rc0、coverage rc0/1,373 assertions/129 symbols/9 raw consumers/0 bypass、closed gate 185 rc0、manifest accounting 29+2 rc0、noncanonical 9/9 exact rc30/AUDIT_RAW_NOT_CANONICAL_V1。QA regressions selftest 23、paths 11/49、item253 15、owner status 28、delivery 59、resource 21、v04 18/211、harness 23 全 rc0；不是 runtime PASS。
- Audit qa/m7_v21/item278_r3_v045_candidate_audit.py（82,059/b5b8d97e…5e13，rc0）；evidence docs/qa/m7-v21/evidence/item278-r3-akey011-v045-independent-audit.json（188,919/f901d3ee…be0）；feedback qa/m7_v21/item278_r3_v045_feedback.json（22,757/e3d3ea2a…2025，逐条 53+5）；报告 docs/qa/m7-v21/runtime-qa-item278-r3-akey011-v045-contract-candidate-review.md（16,277/e1fac839…7dca）；状态 qa/m7_v21/item278_status.json（4,590/6dba0418…0ef5）。未改 candidate/frozen6dea/tag/Architecture/旧证据，未写 adapter、未运行 runtime/A74/B/C/seam、未 production enroll、未使用真实密钥/资源、未 push；真实 crypto/CNG/TPM/RSA-OAEP/AES-GCM/ACL/reparse/ADS/durability/离线和 runtime 全 NOT_RUN。Item256、A74 0/0/74/0、B14 deferred 无 seams、C5 blocked、19 未测、总93 PASS0/NOT_RUN88/BLOCKED5、R3 v0.4.5 未冻结非 norm、cfc 不继承均不变。


## 26. Item279：Stage5l runtime 1e9b781c 第八轮 preliminary 与 Contract 1.2+clarification3（2026-12-31）

Exact candidate 1e9b781c1c7546c81efa387856946a51054d7d3f / tree ffb312f17a2b1a5225e13a24f06fac10b60febc5 / sole parent 369634a83081755de8dfb0dc54f77ce79495a587；isolated clone clean、6dea 祖先、旧 cfc 非祖先；diff-check freeze/parent 均 rc0、55/55 protected equal、vs parent 18 files +698/-90、vs freeze 52 files +24666/-485。Ruling 8,104/3ceee037…e767、clarification1 7,500/dfa295f8…72ec、clarification2 5,530/f58115c4…5270、clarification3 3,546/fe77bd2e…610c 均匹配。Manifest 122,080/d1f15f1f…591e，validate errors=[]；Stage1 report 11,779/19a76560…076c，handoff 5,646/63a03d69…99c3，closure table 4,532/d7df5c6a…1bb7f。三归档 raw 4,587,520/20ead363…8260、prefixed 4,587,520/b7d183a8…1120、ZIP 957,043/ea7c8673…e720，115 regular members/TSV 32,655/4c93d026…2781 全等；wheel 360,405/cb1047ec…1566，40 members，32 import closure 全等、无 helper。

- 修复版 gate（QA HEAD 1035ca4b）原子发布 item279-stage5l-1e9b781c-preflight.json（8,409/09ff9810…3097）；contained/disjoint/no staging/旧 reverse replace absent；PRELIMINARY_ABI_ONLY/NOT_READY/NOT_BOUND/NOT_ENROLLED_STAGE1_PRELIMINARY/A74 0/0/74/0/runtime_execution_performed=false；Stage1 ABI/injection/local-exclusion 三项 NOT_RUN。
- **OBS-01 CLOSED_STATIC_STRUCTURAL；OBS-02 A–F 全 CLOSED_STATIC，Residual IDs=[]。** B：exact domain ASCII adbflow.m7.observation.root_binding.v1 + 0x00 + canonical flat9；独立及候选纯函数均得澄清2基线 8b21e162…454e5；compiled_changed/deployment_changed/state_changed/volume_changed/file_changed 全产生不同 digest，bad type/reparse/extra/uppercase/empty 全拒。CompiledDeployment frozen 含 compiled_fixed_root_id/expected_root_binding_digest；零参 loader 从 protected root handle + compiled pin 重算并与 07c07026…0456 常量 compare，bind_root/verify_root_binding 再比较，两个成功返回前均 re-verify；caller只 intent_id/now。真实 OS pin实算仍 NOT_RUN。
- D/F：16 codes/10 stages/五修正映射一致；QA 329-case parity（19 valid/310 reject）四路 QA schema、候选 schema、手写 validator、result validator 0 mismatch/0 exception。15 非ADS ×8 ADS-key污染=120 例全拒，含 CORRUPT+-1/CLEAR；ADS missing/错值/错stage/旧alias/额外字段全拒，合法 ADS counts 1/2/17 接受；F contract/schema/oneOf/closed 全一致。A/C/E 与 OBS-01 均保持 CLOSED，真实 OS 全部 NOT_RUN。
- Audit qa/m7_v21/item279_stage5l_audit.py（116,872/75f11d97…61a6b，rc0）；evidence docs/qa/m7-v21/evidence/item279-stage5l-independent-audit.json（77,105/94f560a9…271d）；feedback qa/m7_v21/item279_stage5l_feedback.json（21,150/bcb50462…01f1）；报告 docs/qa/m7-v21/runtime-preliminary-abi-1e9b781c-report.md（12,738/b8578ecc…807e）；状态 qa/m7_v21/item279_status.json（4,348/d7dcdeff…62a7）。未采信/未运行 worker 自报 86 local tests，未改 candidate/frozen6dea/architecture/旧证据，未写 adapter、未运行 runtime/A74/B/C/seam、未 production enroll、未 push；Item256/A74 0/0/74/0、B14 deferred 无 seams、C5 blocked、19未测、总93 PASS0/NOT_RUN88/BLOCKED5、signoff PENDING_NOT_SIGNED、R3 v0.4 未冻结非 norm、cfc 不继承均不变。


## 27. Item283：基于 remote-verified R3 v0.4.5 norm 的 future runtime QA acceptance preparation（2026-12-31）

Owner Item282 e2943 的 Runtime Implementation Directive 实测 10,081 bytes / SHA-256 ad01150c2831b56ae38adb3383c3e4d3089a8d7c605a8f9945cf0c634717657c；范围仅 production 代码实现 + 本地 synthetic tests，不允许真实 key/backup/ACL/资源、production enroll、READY/A74/B/C/seams、真实 OS/crypto/durability/产品。Remote-verified frozen norm 为 tag refs/tags/adbflow-r3-akey011-trusted-backup-v0.4.5-freeze -> tag object 100b73967ab5a314470a9ce12e88aebf1429a7fc -> commit 5e8e600751b9527c91468784413c7d381b7cc15c / tree f2d38598fa860d696a292bd76b82c4904e08a24e；manifest 98,347/61323d31…8a7f34、schema 158,213/4baec5fe…c7ff0、contract 22,082/dd778245…edc31b 为只读 authority pins。

- **状态边界**：合同规范冻结，不等于新 runtime exact candidate 已存在/通过。当前 new_runtime_candidate_present=false、runtime_executed=false、formal signoff PENDING_NOT_SIGNED；A74 0 executed/0 PASS/74 NOT_RUN、B14 deferred 无 seams、C5 blocked、19未测、总93 PASS0/NOT_RUN88/BLOCKED5、Item256 限制不变。R3 freeze 不授权 READY/runtime/A74/product/release/认证/API37/device。
- **Future acceptance plan**：docs/qa/m7-v21/runtime-acceptance-plan-r3-v045.md（12,849 / fd662c93…01e09b）完整定义 new exact runtime commit/tree/ancestry、wheel/archive/member/import-closure/conformance-map、frozen norm binding、zero-arg compiled deployment loader、protected business-only ABI、no fake/test helper/override/fallback、writer/verifier/proof/journal/consumption/recovery/retirement/migration/shared verifier 与真实资源 NOT_RUN gates、commands/gate hooks。
- **QA-only oracle/vectors**：qa/m7_v21/r3_v045_runtime_acceptance_oracle.py（16,997/74e01588…b2e1a）、r3_v045_runtime_acceptance_schema.py（10,598/0319528a…a1b56c）、r3_v045_runtime_acceptance_selftest.py（53,278/953e8e3d…0f3d02）；不 import runtime/candidate，只读 frozen Git bytes 核对 schema/6dea。实际 **19/19 vectors PASS、0 FAIL、312 assertions、14 groups、rc=0**，groups 覆盖 exact norm、allowed_purposes、P1 envelope/AAD/public-only/P0 downgrade、registry roles/custody、compiled pin/build input/no self-hash、artifact_pins/old alias、Owner nonce/state-use/replay/DER、protected business inputs、pre-r1 11/4/4 phases/rollback/consumption/terminal、shared migration 32/13/11/6/24+70/C05/auth split、lineage/retirement/recovery、generic closed negatives、future ABI/boundary、evidence schema positive/negative、no-runtime-import 与 plan coverage。
- **Evidence schema/template**：qa/m7_v21/r3_v045_runtime_acceptance.schema.json（27,182/62f48358…f985a8）；template 8,438/a8f3ee3b…25efa。Schema 2020-12 递归闭集，锁定 frozen norm/directive pins、new runtime exact identity/artifacts/preflight/conformance map、TEST_ONLY scope/label、ABI/no-injection/no-fake/no-helper checks、vector/matrix/oracle counts、9项 real-resource NOT_RUN_UNVERIFIED、Item256/A74/B14/C5/93/PENDING signoff 边界、所有 runtime/product/A74/signoff/freeze扩展/synthetic-as-real claims=false。Template 标 template_not_evidence=true；validator 拒绝模板冒充 evidence、缺失 scope/norm/runtime、未知字段、真实 CNG/TPM/RSA/AES/ACL/durability/Owner ceremony/runtime/A74/全93/产品 PASS、未测计 PASS 或 signoff。
- Selftest evidence docs/qa/m7-v21/evidence/item283-r3-v045-runtime-acceptance-selftest.json（14,545/a0e8c17e…a6342）；status qa/m7_v21/item283_status.json。未改 frozen norm/candidate/旧 QA evidence/certificate/report，未创建 runtime 源码、tag/freeze、adapter；未运行 runtime/A74/B/C/seam 或真实资源，未 push。主要残余是等待新的 exact runtime candidate 落地后执行独立 QA gate 与真实资源仍 NOT_RUN。
