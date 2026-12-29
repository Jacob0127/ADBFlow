# AdbFlow v2.1 M7 device_ref 第三次返工候选独立 QA 复核：42a9e436

## 1. 结论

**结论：HOLD_REWORK_BEFORE_SIGNOFF / HOLD。** 架构师对 `42a9e436598d9e8dc298d5b32c5af1af86c1febc` 发布正式 HOLD；本次 QA 独立探针确认并补充其 F1–F4。该对象的精确 Git 身份、七文件范围、双归档哈希、成员 LF 字节、四入口离线重跑、计数和 projection 均可复现；H1 当前公开边界、H2 静态契约、QA-84D-03 的可信/落盘禁止边界的正项也应保留。但执行 oracle 仍有可复现的 fail-open：零信任锚/错 actor 与 backup source、过期/未来日期；非规范原始字节被自行重序列化掩盖；恢复在核验前返回幂等且没有集成状态机；cleanup 可接受不合法 history、被改写的 journal pending pin 和自洽错配 manifest/receipt；bootstrap 可接受最少四字段的伪 legacy；cleanup journal schema 还接受普通 cleanup 与 bootstrap 专属 phase/pin 的非法交叉。

因此，本候选的 unsigned 技术内容**尚不足以送最终权威 freeze 或架构签发**，不能作为产品 PASS、M7 runtime/最终实现集成、真机、登录、认证或 API37 授权。此结论保留 H1、H2 静态与 QA-84D-03 安全方向的闭合正项；必须关闭下文的 **F1/F2/F3/F4**（对应 H3、H4/M1、QA-84D-02、cleanup schema 交叉分支），再由协调者发送新候选完整 SHA 后全量重审。架构签发仍须由架构师独立决定，不回写或猜测正在返工的新候选。

候选 status 仍为 `CANDIDATE_PENDING_ARCHITECT_SIGNOFF`，`authority.final_authority=false`，QA/架构 signoff 均为 `PENDING_NOT_SIGNED`。84d 的 QA HOLD 与 7939、90c 历史证据原样保留，本次没有继承任何通过结论。

QA 起始分支 `Xiaowei/adbflow-qa-stage1` 的干净 HEAD 为 `eeb77b04ff7b19158825b579dc89c109399a0864`，tree `4a7d09cd7acfc9493783ab7b992e3c2c63b83620`。本次只新增 QA 报告和同名 JSON，组成 docs/evidence-only 本地提交；未 push，未改候选、生产 runtime、官方 tests、v1、90c、旧 QA 证据或另一 AdbFlow QA 工作区。未读真实密钥、真实设备/账号/pending/外部状态，未触 ADB 或网络；所有 K、state、journal、proof、backup 均为 QA 新造内存值。

## 2. 精确对象、范围、归档与离线门槛

- Git 2.51.2.windows.1 从对象库独立读取：候选 HEAD `42a9e436598d9e8dc298d5b32c5af1af86c1febc`，tree `8e551758832a3a4d351b62a4297da7acfdb063a3`，唯一父 `84d223fedebcad96add64214a97be596b3f428ec`；父链继续为 7939、f41、90c。审阅起始与独立归档捕获时 `--no-optional-locks status --porcelain=v2 --untracked-files=all` 为空，工作树 clean。随后协调者另派契约 worker 在同一候选 worktree 写入新候选 WIP（contract/schema/validator 及未跟踪脚本）；当前 checkout 因而不 clean，但 HEAD/tree 未变，本次归档、哈希、探针始终绑定先捕获的不可变 Git 对象，绝不把后续 WIP 当 42a 或新候选审阅对象。
- 相对 84d 恰好七个修改文件，`--numstat` 合计 **+4367 / −134**：`contract_v2.json` +2027/−67、`contract_v2.schema.json` +1729/−39、`contract-v2.md` +23/−13、`contract-v2-candidate-review.md` +13/−2、memo +12/−2、renderer +14/−1、validator +549/−10。相对 90c 也仅这七个路径；其余 90c/runtime/tests/README/历史证据/认证与 QA 路径没有 blob 差异。v1 在 90c/84d/42a 均为 blob `a3486ef9c1443b40993709e0331bde953f830c3f`；LF archive 字节 46,858 / `3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e`。
- 先在 QA 自有 ignored `artifacts/phase1-v2-m7-contract-candidate-review-42a9e436` 实跑 `git -c core.autocrlf=false archive --format=tar --prefix=adbflow-v2-m7-device-ref-contract/ --output=<QA artifact> 42a9e436…` 及无 prefix 同命令。**带 prefix 1,751,040 bytes / `80a60c7a33b54917733266af232bc7d0f879fd5c253292330faaf9c551b92123`；无 prefix 同大小 / `fcfee972020f7d1be23df434c8f891fb39983c04f9776b2d0333b734c8e12422`，均与交付声明完全匹配。** 带 prefix 83 成员（73 文件、10 目录），无 prefix 82 成员（73 文件、9 目录）；去 prefix 后 73 payload 逐字节相同，无重复、链接、设备成员或越界名。
- 73 个文件均可 UTF-8 解码，全部成员 **CRLF=0、孤立 CR=0**。交付点名的八个文件逐字节为：v1 46,858/`3b1577…a3e47e`；v2 475,511/`10136e9d…3e0ceab3`；schema 182,375/`1263b723…44e0beb`；md 254,865/`a9d8e1d5…f49d9de`；review 25,003/`56d474d7…eaad69da7`；memo 12,004/`991b137d…4d5a72`；renderer 32,297/`4a31967f…b66b0e`；validator 256,803/`2749c5ec…e736051`。完整逐成员表保存在同名机器证据。
- 执行前 AST 审计 renderer/validator：只导入标准库 `argparse/copy/hashlib/hmac/json/re/sys/pathlib/typing` 与候选 renderer；无 subprocess、socket、urllib、requests、os/ctypes/ADB 调用，无真实 `auth/authority-map.key`、`open-approval.key`、pending 或设备路径读取。validator 只读独立解包树内 v1/contract/schema/两生成文档；renderer 只写两份生成文档。安全门槛满足后才运行。

| 隔离重跑（QA 解包树，Python 3.14.0，`py -3 -B`，仅保留 Python/临时目录白名单环境） | rc | 本次秒 | 实际结果 |
|---|---:|---:|---|
| `tools/render_contract_v2_doc.py --check` | 0 | 0.215418 | 两生成文档匹配 |
| `tools/render_contract_v2_doc.py`（仅另一份 QA 解包树） | 0 | 0.195077 | 写回 254,865/25,003 bytes；写前后哈希一致 |
| `tools/validate_contract_v2.py` | 0 | 0.384953 | 14/46/230/142，CANONICAL_ARCHIVE_RAW_LF_GATE，projection `63e6cf…9206` |
| `tools/validate_contract_v2.py --self-test` | 0 | 9.045934 | 267/267 |

耗时是 QA 本轮实测；Python 小版本与主机负载可不同于 lead 的墙钟数字，但 rc、输出计数、哈希与 projection 均复现。完整 stdout/stderr 与 SHA-256 在 QA ignored artifacts，并汇总进同名 JSON。没有运行真实 runtime、pytest、ADB、网络或设备测试。

## 3. 逐项判定

| 项 | 判定 | 独立证据与边界 |
|---|---|---|
| Git/归档 | **PASS** | HEAD/tree/父链/clean、恰好七文件、90c 外域 blob 不变、双 tar 长度及哈希、83/82 成员、73 LF/CRLF0 全部成立。 |
| H1 当前内容 | **PASS** | policy/projection/read 已只给 opaque fact/safe facts；schema 对 raw SHA/path 注入实际拒绝；旧三处错误文字已消失。 |
| H1 回退防護 | **PASS（架构确认/本次复验）** | 旧三处 raw 摘要文字消失；policy/projection/read 只许 opaque fact/safe facts；schema 注入拒绝；旧 H1 注入及任何 contract 改变均由文字检查或 projection pin 拒绝。自然语言检查不是通用语义证明，非本轮独立 HOLD。 |
| H2 契约 | **PASS（契约）/ PENDING（runtime）** | OS CSPRNG 新 UUIDv4、禁止确定性派生、index 唯一、8 次碰撞上限、迁移/archive 角色一致已冻结；实际 digest 派生 UUID 仍可由带“OS”标签的 oracle 接受，契约也诚实声明随机来源须 runtime 证明。自测名称不能冒充熵证明。 |
| **F1 / H3** | **FAIL（高，HOLD）** | closed schema、owner/QA/BL03 正例及多类错 actor/task/K/canonical/alias/replay 命中；但零 issuer/source binding 仍被接受，合法 RFC3339 过期/未来 proof 与过期 backup 被接受，持久单次消费未闭合。 |
| **F2 / H4 / M1** | **FAIL（高，HOLD）** | 只收 parsed dict 后 canonical 重算，实际非规范 raw bytes 被绕过；错 actor/source 与过期 evidence 被 pinned，settled recovery 跳过验证，task 未比，active/rollback 状态未闭合；history schema/last-pending pin/bootstrap manifest 错配和 receipt 副本都被接受。 |
| **F3 / QA-84D-02** | **FAIL（高，HOLD）** | 规范已首次给出可达的无 K 显式入口，但 start oracle 只查 ID/canonical 存在与新字段缺失，四字段 `canonical=not-hex` 也接受；无真实转移驱动的六阶段状态机、raw-first、active-last 与故障/恢复闭包。 |
| **F4 / cleanup schema** | **FAIL（中高，HOLD）** | `operation_kind × locator_variant × phase × nullable pins` 未穷举封闭；普通 LEGACY/R1 cleanup 与 bootstrap phases 或 nullable pin 的非法交叉由 schema 接受。 |
| QA-84D-03 | **PASS（静态）/ PENDING（runtime）** | MAP/generic placeholder + nonnull ref、shape-only trusted、未验 HMAC domain 均被 schema/oracle/runtime gate 禁止；per-install HMAC、可信来源和 keyed display 诚实留作授权 runtime/fake-root，未冒充已证。generic alias 的表示范围另列非安全澄清，不阻断静态门。 |
| 267 自测 | **PASS（执行）/ FAIL（充分性）** | 267 个唯一 PASS，且组成是 112 条结构/schema/contract 注入 + 155 条内存 oracle（44 accept、111 reject）；无 NO_EXCEPTION、无 UNEXPECTED、expected 均实际进入 observed，不是空过。但下列时间、task、逐产物 pin、phase、inventory 分支未被其反例覆盖，不能据总数给技术 PASS。 |

## 4. 具体剩余阻塞与修法

### H1：闭合正项（含 84d 回归复验）

当前 `contract_v2.json:5641,10088,10319,10446,10455` 都明确只有 opaque fact ID 与 safe facts，raw SHA/长度/path 留在 ACL manifest/journal/locator；生成 md:91,648 同步。独立 evaluator 接受 opaque receipt，向 `legacy_origin` 注入 `raw_member_sha256` 或 `raw_member_ref` 分别得到 `additionalProperties at $.legacy_origin`。`original_pending_sha256` 对 redacted snapshot 的 canonical V1 bytes 重算，raw 与 canonical legacy fixture 不同，二者没有混用。

validator:959-972 及 selftest:1715-1718 对旧三处回归、receipt basis 四个真实注入分别拒绝（保留 projection pin 时全入口也会拒绝任何合同变化）。QA 另试了不同措辞：它不被文字子串检查识别，但 projection pin 会立即拒绝；这说明了自然语言黑名单不是任意同义改写证明器，却未发现当前规范泄漏或未闭合 H1 回归，按架构确认 H1 **闭合**，不再列作 HOLD。后续若替换规范句，应继续同步精确文字检查与负例，防止在重 pin 后失去深度。

### F1 / H3（高，正式架构 HOLD）：信任锚、时间窗与持久 single-use

closed proof schema 起于 `contract_v2.schema.json:3902`，backup evidence 起于 :4295；`verified_at`/`not_after` 在 :4079/4083、:4431/4435，格式仅 `date-time`。QA 独立 evaluator 接受 owner 正例、task-bound QA 正例并拒绝 QA=null、错误 verification_result 等；独立执行 oracle 也实际拒绝 wrong source、K SHA、canonical、alias、backup bytes、consumed proof、wrong task、wrong issuer/source、raw tamper 与 used evidence。这些改善真实。

但 `oracle_pre_r1_upgrade_proof` :566-570 只比较两个字段非空/互不相等、now≥0、proof_id 未在调用者集合且 `now >= 1_000_000_000` 这种哨兵；从不把 now 与 verified_at/not_after 比较或解析 RFC3339。QA 以合法 RFC3339 `verified_at=2001-01-01T00:00:00Z`、`not_after=2001-06-01T00:00:00Z`，now=999,999,999 秒（2001-09-09T01:46:39Z）调用，实际返回 **`AUTHORIZED_PRE_R1_UPGRADE_VERIFIED`**；把 verified_at 改为未来的 2001-12-31 仍返回同值。`oracle_migration_backup_evidence` :607 同样以哨兵代替时间比较，过期 evidence 实际返回 **`VERIFIED_DURABLE_BACKUP_MATCH`**。既有 selftest:2005、2024 只测 now=1,000,000,000，捕获不了违规时间窗。

proof 的 replay 文字 `contract_v2.json:9977` 已写同 provisioning lock/journal 消费，但 backup evidence schema 没有 consumed 标记、消费索引/ledger，oracle 只接受调用者传入的 `used:set`；`single_use:true` 是声明，不是原子消费结果。独立 replay 负例是真实拒绝模型，但尚无跨 journal/恢复的持久单次性定义可审。

信任锚还有直接 fail-open：`oracle_pre_r1_upgrade_proof` 的 issuer_binding_digest 仅由 :549-551 检查 64 hex，`oracle_migration_backup_evidence` 的 issuer_binding_digest/backup_source_binding_digest 也仅由 :589-591 检查形状；expected issuer/source anchor 参数并不存在。QA 将 owner proof 的 issuer_binding_digest 改全零、把 backup evidence 的 issuer 与 backup-source bindings 均改全零，Oracles 实际仍返回 **AUTHORIZED_PRE_R1_UPGRADE_VERIFIED** / **VERIFIED_DURABLE_BACKUP_MATCH**。新补 BL03 正例也实际 ACCEPTED，但把其 issuer digest 改全零仍 ACCEPTED。断言“错 issuer/source 会拒”只在 actor_kind、QA task 或 authorization/backup_source_kind 枚举不一致时成立，没有与独立注册的预期 issuer/source anchor 比较。

proof schema 的 `consumed_at` 是可空字段，独立 oracle 只拒绝非空与传入集合命中，字段可回改 null；backup 连 consumed_at 都没有。没有封闭 append-only replay/consumption ledger 绑定 proof/evidence ID、原 hash、operation、journal id、consumed_at 与 rollback outcome；同一 journal 的合法幂等重入和另一 journal/rollback 后的重用尚由同一状态机区分。

**精确修法：** 增加独立 ACL 注册/预期 issuer/source anchor registry，oracle 以显式 expected anchor 及 issuer kind/source/task/root 交叉比较全部 binding digest，全零/任意 64hex/调换 owner-QA-BL03 域全拒；给 owner、匹配 task QA、授权 BL03 正例及缺/未信/错 task/错 anchor/错 source 负例。冻结统一 RFC3339/UTC 解析和有效区间 `verified_at <= now < not_after`，还要求 `verified_at < not_after`；now 先于 verified_at、now 等于或晚于 not_after、invalid/naive/歧义时间全 fail closed。新增封闭 append-only proof/evidence 消费记录，绑定 ID/hash/op/journal/consumed_at；同 journal 的已记录幂等可认，新 journal、rollback 后、重签/改消费字段或跨 proof/evidence ID 复用不得再 used。oracle 接收真实时刻对象而非魔数，删除 1e9 判断；补过去/未来/边界/畸形时间、consumed/cross-journal/replay/rollback 正负例。journal 端必须调用同一 evidence 验证，不能只看 verified 字段和 hash。

### F2 / H4（高，正式架构 HOLD）：exact bytes、trusted evidence 与集成恢复拆分

正例与一项关键自洽替换已真实命中：`oracle_migration_journal_pins` :613-636 以 named V1 bytes 重算 manifest/pending/locator/evidence，返回通过；改 manifest timestamp 但 journal pin 不变，得到 `journal manifest immutable pin mismatch`。schema 也确实要求 manifest length/SHA、pending/locator V1、backup identity/hash/status/not_after（`legacy_migration_journal_schema` 起于 contract:11579）。

但该 oracle 只验 evidence 的 result/single_use、其字节 hash 和少量时间哨兵，不验 issuer_kind、actor/root/authorization 绑定、backup_source_kind 或 subject。QA 将 evidence.actor_binding_digest 改为另一 64hex、把 owner evidence 的 backup_source_kind 改为 QA fixture，并同步 journal 的 evidence length/SHA；实际返回 **ACCEPTED**。同样以过期合法 RFC3339 evidence 和 now=999,999,999 调用，实际返回 **ACCEPTED**。这证明“journal pin 正确”不隐含“被 pin evidence 可信有效”。

raw-byte 问题也可复现：oracle 接收 parsed manifest/pending/locator/evidence dict 后，:616-625 自行 `canonical_v1_bytes`。QA 以 indent=2 加尾换行的非规范 manifest 实际字节 SHA `5093ea15…ede45ed8` 与 journal canonical pin `9079bb2d…3937b53` 不同，却只把 reparse 后 dict 传给 oracle，仍 **ACCEPTED**；cleanup history 同样把实际 raw `b9a25a68…60b2a3` 重序列化为 pin `58fe8c26…07a8b4b` 后 **ACCEPTED**。它无法抓住非法空格/键序/尾空白/尾换行、同语义重写、截断或 raw 字节篡改，只要解析对象仍等于 canonical 重写值。

`oracle_recover_journal` :492-501 还在任何 actor/task/pin 检查前把 phase=CLEARED/ROLLED_BACK 直接返回 `ALREADY_SETTLED_IDEMPOTENT`。QA 向该 oracle 传入错误 actor、错误 root、错误 evidence hash、explicit/single=false，仍得到该幂等值；另一个未结算 recovery 用 journal task_aaaaaaaa 对 evidence task_bbbbbbbb，返回 **`AUTHORIZED_EXPLICIT_IDEMPOTENT_RECOVERY`**，因为只比较 binding 字符串、root 与 evidence hash，不比较 actor_kind/task。`oracle_migration_active_slot` :639-648 没有 else，未知 phase 被接受；`MIGRATION_PENDING_WRITTEN` 在 old_active=false、new_pending=true、locator=false 的部分状态也被接受，违背阶段表。cleanup side 的 `oracle_cleanup_presence` 对 ROLLED_BACK 仍接受 `history_present=true` 的半留新输出；ROLLBACK_REQUIRED/ROLLED_BACK active/partial-new 守卫与同 journal 的集成 rollback/rerun 并不存在。

最后的契约字节流缺口是直接的：contract:11892 的 `byte_stream_digest_policy.definitions` 只有 8 个名字，没有 backup evidence JSON V1；`digest_inputs` 也没有 `backup_evidence_sha256`。然而 validator:619 自行对其调用 `canonical_v1_bytes`，journal 字段 :11778 则要求 SHA/length。不能把未冻结的重新序列化规则当作权威字节流。

**精确修法：** 在 byte-stream policy 增加 named `backup_evidence_json_v1_bytes` 及 digest input，或规定 pin 原始已提交文件字节且不重序列化；journal/cleanup oracle 同时接收**exact raw bytes + parsed closed record**，先直接对 supplied raw bytes 算 len/SHA 与 pin 比，再验证 parsed 语义，任何 noncanonical 间距/键序/尾空白/尾行、截断、同义改写、raw tamper 都拒。oracle 必须分别调用 proof/backup verifier，校验 expected anchor、issuer/source/actor/root/task/subject、not-after、single-use 消费后再验 journal hash。重写单个集成 recovery oracle，使已结算结果只有在核验 authored actor、task/root/evidence、trusted anchor、expiry/consumption、raw pins、全部输出 bytes、journal identity、phase/current active 后才返回幂等；授权/确认必须先于幂等返回。active-slot 按每 phase 建关闭 expected-state 表，含 CLEARED/ROLLBACK_REQUIRED/ROLLED_BACK/partial-new 与 disk ambiguity 分支，未知或部分状态一律拒绝。补上述错 actor/anchor/trust source/过期、settled tamper、任务错配、未知/错误 phase、rollback 后再 cleanup、重复 history/tombstone、fact-loss、pin tamper 的负例，以及同 journal 的完整 valid rollback/idempotent/rerun 正例。

### F2 / M1（高，正式架构 HOLD）：cleanup bundle 只部分重算，正例 history 本身不合法

tombstone schema 起于 schema:2913，contract:11192；独立 evaluator 确认 R1 必须 nonnull ref/null archive id，legacy 必须 null ref/nonnull archive id；反配实际拒绝。`history_record_sha256`、`last_pending_record_sha256` 的 V1/exact raw 输入已在 contract:11272-11275、11892 定义；`oracle_cleanup_bundle_ok` :651-684 会重算传入 history、tombstone、locator 和 pending bytes，这些是实质改善。

但没有闭合：

1. selftest:2052 的 R1 `native_history` 只含 `record_type/intent_id/redacted`。独立 evaluator 对照 `local_disposition_audit` 报缺 `schema_version, contract_id, device_ref, resolution, recorded_at, locally_confirmed, confirmation_channel, original_pending, original_pending_sha256, local_disposition, audit_provenance`；`oracle_cleanup_bundle_ok` 对这一不合 schema 的对象却返回 ACCEPTED。oracle 只信任 record_type 和 self-consistent hash，不验证历史/审计/receipt 的真实 schema、intent/ref/variant。
2. 把 journal 的 `last_pending_record_sha256` 改为全 0、length 改为 1，tombstone/history/locator 不动，`oracle_cleanup_bundle_ok` 仍返回 ACCEPTED。:656-660 只把 actual pending 与 tombstone 比，从未比较 journal 的 last-pending ref/length/SHA/digest-input。
3. `oracle_cleanup_presence` :687-698 对 HISTORY_WRITTEN 只要求 active pair 仍在且无 tombstone，history_present=false 也返回 ACCEPTED；它没有 bootstrap phase 分支，合法的 BOOTSTRAP_PREPARED_ACL_ENFORCED 返回 `cleanup phase invalid`。尚无把 bundle 内容 pin 与 phase/presence 合并的恢复 oracle。
4. 对 legacy bootstrap bundle，把 manifest.raw_member_sha256 改为全 0、journal manifest length/SHA 同步 pin 新 manifest，仍得到 **ACCEPTED**。oracle 只验 manifest 自 pin 和 archive/fact 字段，不比较 manifest raw hash/length/ref 与 actual original bytes、locator/bootstrap source/ref。把它改成 receipt_provenance.archive_fact_id 与 legacy_origin 不一致，并自洽重 pin 新 receipt/tomb/journal 字节，cleanup bundle 也 **ACCEPTED**；候选直接的 `oracle_legacy_receipt_ok` 才会拒绝两副本不一致。恢复链没有自动调用它。
5. 与 migration 同源的 exact-raw 缺陷：非规范 history raw SHA `b9a25a68…60b2a3` 被重序列化为 `58fe8c26…07a8b4b` 后仍 ACCEPTED；仅传 parsed dict 无法证明实际提交字节、键序、空白或尾行。

**精确修法：** 每个 history type 先用完整 schema 与语义 verifier，正例换成真正合规的 audit/receipt/r1 pending，不以最小 dict 作正例。bundle 直接接收 raw bytes 并先算 supplied bytes length/SHA，再解析验语义；比较 journal 的 history/last-pending/locator/tombstone/manifest 五个 ref、length、SHA、digest-input 与实体字节/身份；对 legacy bootstrap，还重算 manifest→raw、manifest→locator、receipt two copies→tomb/manifest/journal archive_fact_id。把 phase presence、trusted actor/evidence、pin 与 active/partial new 合到 F2 的一个 recovery 函数，明确各 bootstrap/cleanup phase 允许的存在集合与 rollback/idempotence，不能只对布尔调用独立 oracle。新增 noncanonical/截断/同义重写、错误 history schema、journal pending pin、错误 archive 副本、错误 manifest raw、错 phase/半写/rollback、重复输出/fact-loss 及同 journal 重入正负例。

### F3 / QA-84D-02（高，正式架构 HOLD）：规范可达，bootstrap 执行 oracle 仍是玩具

值得保留的进展：`key_free_legacy_bootstrap_policy` 起于 contract:13546，定义非公开显式入口、无 K/no locator/no quarantine 起点、root-confined safe enumeration、strict 90c 2.0、单 recoverable journal、先持久 raw/manifest/locator/receipt/tombstone/journal 验证再清 active、无 r1/audit/fake ref、失败原 active 保留、同 actor/task 显式恢复和 lock busy DEVICE_LOCKED；缺 K disposition 在 :5715 引用该策略。独立 evaluator 确认 QA strict legacy fixture 合规；`oracle_bootstrap_start` 对真实形状合成正例接受，valid K、已有 locator、重复 UUID 实际拒绝；owner 与匹配 task 的 QA authorization 正例接受，QA null task 拒绝。普通公开入口变更会被结构注入拒绝，no-auto 方向清楚。这修复了 84d 在规范层完全没有可达入口的问题。

但 `oracle_bootstrap_start` :701-718 的“strict”只检查 schema_version/contract_id/canonical 字段存在及三个新字段不存在；QA 传入仅四字段、canonical=`not-hex`、无 legacy schema 其余必填项的 dict，实际被 **ACCEPTED** 并作为 legacy 返回。它不接受 actual raw bytes、文件名、authoritative `intents/<64hex>.json` 路径或 UUID registry，只收候选 dict 列表；无 schema required/types/patterns、时间、canonical-exact 或 raw digest 检查。`path_safe/acl_ok/key_valid/locator_present/quarantine_present` 是调用者布尔，eligible start 因此不能作为从枚举、锁、no-link/ACL 得到的可执行转移；候选自测:2092-2102 只测 start/auth，因为 cleanup presence 对任何 bootstrap phase 都报 invalid，也就不可能合成经过六阶段、raw-first、active-clear-last 的完整正例，更没有 raw partial/tamper、names mismatch、hardlink/reparse/ADS、disk-full、rename ambiguity、stale tombstone、clear 中断、wrong-actor journal evidence、rollback/idempotent/double-disposition 的转移执行负例。尚未闭合。

**精确修法：** 正例由不可变 90c 的 exact legacy schema 构造，持有实际 raw bytes 和权威 `intents/<64hex>.json` 位置/唯一 UUID registry（测试只合成 bytes/状态，不读真机）；start oracle 调完整 closed legacy schema、类型/required/pattern、canonical 文件名、raw 字节/长度/摘要，单一枚举/锁/no-link/ACL 模型输出 flags，禁止任意 dict/伪 canonical。建立内存六状态转移 oracle：ENUM/LOCK/PATH/ACL→内部 raw→独立 manifest→locator+receipt→tombstone+journal pins→最后清 active；每阶段返回新状态和 pin，每步失败保留 active/journal。补 owner 与匹配-task QA 正例、有效 K 禁止 bootstrap 转 authorized migration；补未授权/无 task/auto trigger/弱显示、UUID 缺重复、名称不符、raw partial/tamper、ACL/link/hardlink/reparse/ADS、disk-full、rename ambiguity、错 actor journal evidence、stale tombstone、clear 中断、rollback/idempotence/double disposition 和 same-journal 再入的负例；不得再以 bool 标签冒充实际转移。持久 FS/ACL 证据仍归授权 fake-root，不在静态 oracle 冒充。

### F4（中高，正式架构 HOLD）：cleanup journal schema 交叉分支不封闭

`locator_cleanup_journal_schema` 起于 contract:12949 / schema:4510。全局 phase enum 混入 LOCATOR_CLEANUP 与 bootstrap 两组，allOf 仅在 operation_kind=bootstrap 时要求 manifest/source pins 及 bootstrap phases，R1 variant 时清空 pins；没有 operation_kind=LOCATOR_CLEANUP × LEGACY_KEY_INDEPENDENT_LOCATOR × phase 的普通 cleanup 分支，也没有对普通 R1/legacy pin 的完整 null/non-null 组合做互斥穷举。

独立 evaluator 构造关闭 JSON 对象实测三种非法交叉全部 **ACCEPTED**：

- `LOCATOR_CLEANUP + LEGACY_KEY_INDEPENDENT_LOCATOR + BOOTSTRAP_ACTIVE_CLEARED`，manifest/source fields 全 null；
- 同 legacy variant 改 `phase=CLEARED`，manifest/bootstrap pins 仍全 null；
- `LOCATOR_CLEANUP + R1_KEYED_LOCATOR + BOOTSTRAP_ACTIVE_CLEARED`。

这允许普通 cleanup 作业落入未定义的 bootstrap phase 或漏 pin；而 F2 的 phase/recovery oracle 又不认识 bootstrap，阶段语义无从由同一状态机保证。

**精确修法：** 对 `operation_kind × locator_variant × phase × archive_fact_id × manifest/bootstrap nullable fields × qa_harness_ref` 做关闭穷举/互斥分支：LOCATOR_CLEANUP 只接受普通 cleanup phases；R1 固定 device_ref/archive_fact_id=null 与普通 phases/null manifest；legacy 普通 cleanup 固定 null ref/non-null archive、普通 phases 与非空必要 pinned manifest/locator/receipt/tombstone，不出现 bootstrap-only phases；KEY_FREE bootstrap 只接受 legacy、archive fact、bootstrap phase 与 required manifests/source pins、实际清 active 最后阶段。未知/nullable/交叉一律 schema/oracle/recovery 同拒，并加上述交叉负例与三合法分支正例。

### QA-84D-03：静态安全边界闭合；runtime/fake-root PENDING

契约 `runtime_trusted_display_gate_policy` 起于 contract:13681，明确 policy status 为未来授权 runtime/fake-root 强制门，regex 形状不证明 HMAC domain/provenance；authorization 继续只认 full device_ref+keyed alias/mask，runtime/provenance 布尔任一未验时 oracle 实际拒绝。placeholder+nonnull ref、keyed-looking+MAP 与 trusted ref 在 oracle/schema 实际拒绝；inventory MAP placeholder+null ref schema 接受，并且没有把它当可信。因此可信输出/写入/Popen/persist 禁止方向为 **PASS（静态）**，真实 per-install HMAC 来源、keyed display 实现和 fake-root QA 明确 **PENDING**，这份报告不把它冒充已证，符合架构确认的静态关闭。

非安全表示观察：oracle 对 generic `[REDACTED]`+null ref 返回 UNTRUSTED_DISCOVERY_ONLY，而公开 schema 的 trusted alias pattern 拒绝该 generic 值；schema 允许 MAP+null-ref 且不会赋予可信，拒绝 generic 更窄而非 fail-open，不恢复 placeholder 与可信 ref 同现。架构已将此静态门列闭合，本轮不把它作为 HOLD；若 runtime 要持久公开 generic discovery，可由架构另指定 unschematized untrusted discovery 投影，仍不得进入 arm/write/persist。

## 5. H2 随机性边界的独立说明

contract `opaque_fact_id_policy` 与 index schema 对 OS CSPRNG 新 UUIDv4、禁止 raw/canonical/K/ref/摘要/截取派生、ACL create-if-absent index、同域复制一致和最多 8 次 fresh retry 的文字/schema 方向完整；`oracle_fact_binding` 实际拒绝 cross-record mismatch，attempt=0/7 接受而 8 拒绝，schema 对 deterministic generation_source 实际拒绝。runtime_boundary 明说 validator 无法证明熵，故契约层 **PASS（未来 runtime PENDING）**。

QA 仍复算 84d 已用的 `SHA256(b"QA raw legacy bytes")` 前 16 bytes，设置 UUIDv4/variant 得 `c5c53e32-e287-4fef-9d18-1f313a096708`，digest `c5c53e32e287efef9d181f313a096708fcd1691b1cd8de9f7e87dd9fd798286e`。`oracle_fact_id` 传 `generation_source="SHA256_RAW_DERIVED"` 时拒绝的是标签；同一 digest-derived UUID 传 `"OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION"` 就实际接受。因此 selftest:1970-1971 名为“deterministic digest-shaped UUID rejected”并未证明该值不是 digest 派生，只证明一个调用者标签被检查。这不是要求静态证明熵，而是要求交付/报告不要把标签模型写成来源已证；在授权 runtime/fake-root 中需记录真实 OS CSPRNG API 来源、失败重试与 index 锁内唯一性。

H2 复制一致性还有一个 M1 联动：直接 receipt oracle 会拒绝两个 archive_fact_id 副本不一致，事实 binding oracle 也拒绝字典不等；但 cleanup bundle 对同步重 pin 的不一致 receipt 实际接受，证明集成恢复未把已有 verifier 合并。

## 6. 267/267 自测的真实性与边界

独立解析重跑 stdout：267 个名称唯一、267 PASS、267 个 expected 实际出现在 observed、NO_EXCEPTION=0、UNEXPECTED=0；组成 **112 条结构/schema/contract 注入 + 155 条内存 oracle（44 accept、111 reject）**。它确实执行了 HMAC、SHA-256、raw 非规范字节、schema deepcopy 注入、state/recovery 条件、task/source/trust 判断；不是 267 条空布尔或只测 NO_EXCEPTION，也没有在基线失败上计数。

但总数不能替代闭合：过期测试用过期哨兵而不是时间窗口；recovery 没有 settled tamper/task mismatch；pin 负例只翻 result/一次 manifest 替换；cleanup 正例 history 不合 schema；journal last pending 未比；bootstrap 只做 start/auth，phase oracle 不支持；inventory MAP 正例未走 schema evaluator。故这些缺口对“全部新增负例覆盖真实”为 **FAIL**，而不是否定已有 267 个断言真实执行。

## 7. 90c→84d→42a9 语义与 projection

独立从 Git immutable blob 读取三版 contract，以 JSON compact UTF-8、ensure_ascii=false、sort_keys=true 复算。42a validator 的 semantic key 列表共 60；84d 自身 validator 列表 53，90c 有其中共同 36 个 key：

- 90c 共同 36-key projection：216,695 bytes / `dc85ea491c91152b36b8cce276a2b63014897db6d08e9948146ee42f161a39a5`。
- 84d 自己 53-key projection：301,257 bytes / `cbf083955c7a2ce31a52232952d06b0e8235acf93cecabf6c3f9c10fd39846e6`，与上一轮保留证据一致。
- **42a 当前 60-key projection：339,901 bytes / `63e6cf6f94e2f4d28c4b5c0ae8d3d438b14a869ad53f0ceaf8bcda920b319206`**，独立复算与 validator 重 pin 一致。

三版共同 36 key 的子投影 hash 分别为 90c `dc85ea…39a5`、84d `c2bd1528…c54ba3`、42a `ea68a5bb…ac69d2`。90c→84d 的变更/新增都在 Owner Item132/Option1 身份、pending/public provenance、v1 映射、legacy locator/migration 与 commitment/journal 控制面；state_exit、modes、exit_catalog(230)、46 reason_definitions、catalog_axes、pending_effects、reachability_freeze、observation/truth/preconditions/dispatch/marker/overlays、SSID、v1 mapping 逐对象相同；14 operations 中仅 `intent.dispose` 改存储/引用可选与 legacy/Clean 语义。

84d→42a 的 19 个语义 top-key 变更恰为 QA 返工面：H1 的 local disposition/write 文本与 data_shapes；H2 的 quarantine fact domain 与新增 opaque fact policy/index；H3 的 proof/authority/backup 与 provisioning authorization schema；H4 的 migration journal/byte stream；M1 的 tombstone/cleanup policy；QA 的 bootstrap 与 runtime display gate。未发现对 90c exit/reason/truth/write/SSID/v1 的越界漂移。此 projection pin 是字节 drift 门，不能掩盖 H3/H4/M1 oracle fail-open。

## 8. 可接受性与后续条件

架构师已正式 HOLD 42a；QA 独立结论一致，不能给“unsigned 技术内容可接受送架构签发/最终权威 freeze”。本轮保留的正项是 H1 当前公开边界、H2 静态契约、QA-84D-03 安全边界、双归档/成员/projection/267 自测真实执行，以及 closed proof/backup schema、部分 named byte-stream、tombstone schema 和新 bootstrap 规范入口。返工必须关闭 **F1（信任锚/时间/持久消费）、F2（raw exact bytes/集成恢复/cleanup）、F3（真实 bootstrap 状态机）、F4（cleanup schema 交叉分支）**，重新生成 doc、projection pin 和负例，对协调者随后送达的**新的完整 40hex unsigned SHA/tree/母对象**重新独立归档和反证。本报告不等待、不猜测新候选，不得沿用本轮 42a 结果。

即使将来获架构最终权威 freeze，也仍需另行授权的 runtime/fake-root 验证：真实 OS CSPRNG/ACL create-if-absent/reparse/no-follow、同一锁下 journal fsync/rename/disk-full/recovery、per-install K HMAC 域与可信 provenance、keyed display 实现、源 author 人与 host 环境隔离。真机/登录/认证/API37/M7最终集成都需要**精确的新 integrated SHA**，分别经过正式 G1/G2 和权限流程；本轮不是这些 gate 的通过或授权。

机器证据：[phase1-v2-m7-contract-candidate-review-42a9e436.json](evidence/phase1-v2-m7-contract-candidate-review-42a9e436.json)。最终 QA 交付 commit/clean 状态及变更文件由 worker 回执报告；报告与证据本身是本次唯一 tracked 写入。
