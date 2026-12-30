# AdbFlow M7 v2.1 fake-root/runtime QA 计划

| 项 | 值 |
|---|---|
| 文档 ID / 版本 | QA-PLAN-ADBFLOW-M7-V21-RUNTIME-ITEM178 / 1.0 |
| 当前状态 | PREPARED_NOT_RUNTIME_EXECUTED |
| 产品范围 | 仅 future authorized Windows fake-root 的 M7 runtime 不变量；不授权真机、ADB、认证、API37 或 release |
| 权威合同 | `adbflow-phase1-v2-hardened-r1` / schema `2.1` / `APPROVED_FROZEN_AUTHORITATIVE` |
| 权威对象 | commit `5b650c9122ea00ec695f8596ef7fb967d375467a`，tree `0258de812450f0782a76f10add8bbe48f1eb0f79` |
| 规范来源 | 冻结 contract_v2.json、contract_v2.schema.json、contract-v2.md、r1 memo、candidate review、validator/renderer 的原字节归档；QA 只从合同/公开规范构造期望 |
| 矩阵 | 93 项：A 12、B 10、C 9、D 11、E 10、F 14、G 12、H 15；P0 85、P1 8 |
| 当前执行 | `HARNESS_SELF_TEST` 与 Windows 能力预演单独计；runtime 0 PASS、0 FAIL、90 NOT_RUN、3 BLOCKED |

> **Item245 当前基线提示（2026-12-30）**：以下第 1–10 节是 r1/历史 A-only 授权的原始计划记录，保留不改写其历史含义。当前 A-only 执行与证据基线已切换到已正式确认的 corrected freeze **6dea75f225b86252130b02be914828727a85187a / tree 51632f327fa57d524b8c77ea8644e310954906c1**（contract adbflow-phase1-v2-hardened-r2 / schema 2.2；corrected non-GPG tag object 35c0b5b3387232746beeb76cb205cac3ca1d7cda）；机器 profile 见 `qa/m7_v21/confirmed_freeze_6dea75f2.json`，当前 Item245 状态见第 11 节与 `qa/m7_v21/item245_status.json`。目前无 exact 新 runtime candidate：A74 仍全部 **NOT_RUN**（0 PASS/0 FAIL/0 BLOCKED），B14 DEFERRED/NOT_RUN、C5 BLOCKED、未测 19，总体仍 DEGRADED_OWNER_APPROVED_A_ONLY，无 full runtime/93/product/H0/release/认证/API37/设备 PASS，formal independent_qa_signoff 仍 PENDING_NOT_SIGNED。未来 A-only 证据必须同时绑定 confirmed freeze identity、exact runtime delivery manifest SHA-256 与 QA preflight record SHA-256，详见第 11 节。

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

## 11. Item245：confirmed corrected freeze 6dea75f2 A-only 执行计划与候选交付契约（2026-12-30）

本节是第 1–10 节之后最新的 A-only 计划更新；旧评估、旧 A-only 落账、cfc 历史证据与旧计划原文保留。详细人类清单、可直接发送给 lead/runtime worker 的交付请求、manifest 模板和 A74 按域 entry/operation/observation 表见 `docs/qa/m7-v21/runtime-a-only-candidate-delivery-contract.md`；机器契约与状态见下列 QA-only 文件：

- `qa/m7_v21/confirmed_freeze_6dea75f2.json`：confirmed corrected freeze 完整身份、双投影公开规则与值、QA/架构门禁记录、Owner A-only 范围、future 同时绑定要求；当前 runtime candidate 未收到、A74 全 NOT_RUN。
- `qa/m7_v21/freeze_6dea75f2_protected_blobs.json`：6dea75f2 tree 下 55 个 protected frozen paths（合同/schema/generated docs/historical docs/tools/官方 tests）的 Git mode/blob SHA-1 与集合 digest f51b25f2870d74296a26b70271749d40d17c45784e3f94cf0b6e0b6c88957a6e。
- `qa/m7_v21/runtime_candidate_delivery.schema.json` + `runtime_candidate_delivery.template.json` + `runtime_candidate_delivery.py`：future exact runtime candidate QA-facing delivery manifest 契约、模板、QA-only 验证器与独立 preflight（Git identity/ancestry、冻结 blob、全部 diff 文件/diff bytes、三归档独立重建与安全解包、member-hashes TSV、ABI 声明/无注入边界；从不 import/运行 candidate；无候选时仅自测临时只读/preflight fixture）。
- `qa/m7_v21/runtime_candidate_preflight.schema.json`：QA 独立 preflight 记录 schema（READY_FOR_A_ONLY 需 exact manifest hash、candidate commit/tree、ABI 静态审查 PASS 与 QA-only adapter binding BOUND；记录 runtime_execution_performed=false、A74 0/0/74/0）。
- `qa/m7_v21/a_only_binding_profile.json`：A74 逐项（74）symbolic capability -> candidate entry/operation/observation 绑定要求，23 个 family 的现有 harness 支持/剩余 QA 工作；明确 F-DUR-012 的 FAULT_INJECT 只为畸形持久化 artifact 拒绝输入，E-LOCK-010/D-FS-011 的 PROCESS_KILL 只为 QA 外部终止一次性子进程，均不是生产 fault/cutpoint/schedule/seam。
- `qa/m7_v21/evidence.schema.json`（更新）：REAL_UNPRIVILEGED_WINDOWS scope 强制 r2/2.2 + confirmed corrected freeze commit/tree/tag/双投影 identity、runtime_candidate_delivery manifest hash/preflight hash/READY/BOUND、candidate 非空且 exact 40hex、per-result freeze/candidate/manifest/preflight 引用、PASS 需 runtime_process_invoked+整数 rc；既有历史非 REAL scope 保持原兼容。
- `qa/m7_v21/a_only_evidence.py` + `owner_final_status.py`（更新）：语义校验 report/result identity 一致、counts 必须等于结果状态 tally、拒绝 B14/C5 result/PASS、NOT_RUN/未执行计 PASS、重复结果、旧 9b702/旧 tag/tree/旧 cfc commit/tree/archive 引用、全部 full/93/product/H0/release/certification/API37/device/environment-ready 声明、以及 a_only_scope_pass=true 但未恰好 74 唯一 A PASS 的声明。正式 independent_qa_signoff 仍 PENDING_NOT_SIGNED。
- `qa/m7_v21/runtime_delivery_selftest.py`：QA-only 自测（含临时 OS 临时目录合成 Git fixture；不运行候选 runtime），实际 42/42 PASS、rc=0；证据 `docs/qa/m7-v21/evidence/runtime-qa-item245-delivery-selftest.json`。

当前精确状态：confirmed corrected freeze 已获架构发布确认且 QA exact review 完成（仅 freeze 对象范围，不是 runtime/product signoff）；当前 exact 新 runtime candidate 尚未交付，A74 全部 NOT_RUN（74），执行 0/PASS 0/FAIL 0/BLOCKED 0；B14 DEFERRED_BY_OWNER/NOT_RUN（模拟批准撤回、fault/cutpoint/seams 未实现未运行），C5 资源不可用 BLOCKED，未测 19，总 93 中 PASS 0/NOT_RUN 88/BLOCKED 5。未来只有在收到 lead/runtime worker 的 exact manifest、QA 完成独立 preflight 并绑定新 ABI 的 QA-only adapter 后，才可逐项执行 A74 真实非特权 Windows 检查；任何 A FAIL 阻断，未测保持 NOT_RUN/BLOCKED；仍不构成完整 runtime/93/H0/产品/release/认证/API37/设备 PASS。Item245 状态机器文件 `qa/m7_v21/item245_status.json`，人类状态 `docs/qa/m7-v21/runtime-qa-item245-status.md`。
