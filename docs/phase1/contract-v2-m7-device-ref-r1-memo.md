# AdbFlow v2.1 Option1 device_ref r1 权威 freeze 决定备忘（metadata-only freeze）

本文件记录架构师在 reviewed unsigned candidate 上批准、并以 metadata-only commit 落地的 v2.1 Option1 静态契约 freeze。合同身份为 adbflow-phase1-v2-hardened-r1 / schema 2.1；状态为 APPROVED_FROZEN_AUTHORITATIVE，final_authority=true，authoritative_runtime_contract=true。独立 QA 最终签核仍为 PENDING_NOT_SIGNED；产品 PASS、发布、最终集成 G1/G2、认证、API37 生产与真机写入/登录/正例验证均未声明或授权。

修订元数据：candidate_iteration=r1-authoritative-freeze-metadata-only，直接位于冻结语义基线 9ef7c29161770e0446014316e20e1fa33f91ae18（tree 5856dd2dd2def803ad330dc7e5447c4c53083512，semantic projection b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4）之上的 metadata-only freeze commit。9ef7、b5b32c5b、3e51139f、03372、ffa5、b077、42a9、84d、7939 均仅保留为历史 reviewed/unsigned/HOLD 对象，不单独构成最终权威。父权威 90c5b5f0fec5406e94a8342a12598a680a63aec1 与 v1 只作历史证据，未修改、未继承 PASS。

## 架构条件授权、metadata-only freeze 与后续门禁

架构师审查精确 9ef7c29161770e0446014316e20e1fa33f91ae18 后于 2026-12-30 决定 APPROVED_FOR_FREEZE / 语义签发批准：v2.1 Option 1 合同、schema、生成文档、renderer、validator/oracle 静态语义无剩余阻塞，批准为权威 freeze 语义基线与后续 M7 runtime 实现合同；approved counts 为 14 operations / 46 reasons / 230 exit rows / 142 v1 mappings。QA 对同一完整 unsigned SHA 的静态合同/工具技术内容 HOLD 解除，QA branch HEAD 为 d7440f3d1b28cd931f597900ced90587eb5b6e3f；但正式 independent_qa_signoff 如实保持 PENDING_NOT_SIGNED，静态技术复核绝不写成产品 PASS、运行时 QA 签核、最终集成 G1/G2 或真机授权。

本次 freeze commit 仅修改 authority/status/signoff/release/实现门禁元数据、生成式状态文本与 validator 元数据断言，未修改任何语义 projection 键、schema 语义、reason/exit/v1 mapping、oracle 行为、测试向量或生产 runtime/官方 tests/README/认证/v1/历史/QA/main；semantic projection 精确保持 b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4，v1 canonical LF SHA-256 精确保持 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e。production_implementation_start 仅登记 Owner Item132 Option1 与 architect signoff 的条件授权，必须待架构对精确 freeze commit 的哈希/范围核验完成后才可启动 M7 runtime/隔离集成；当前未启动或修改 runtime。真实设备写入/登录/正例验证/认证/API37 生产仍为 FROZEN_NOT_AUTHORIZED / NO_GO，product PASS 与 QA 最终签核继续 pending。

以下历史返工章节保留为被冻结 9ef7 语义基线的来源与回归说明；其中的 unsigned 表述仅指当时候选，不改变本次 metadata-only freeze 的权威状态。

## 架构与 QA 对 b5b32c5b HOLD：QA-FFA-05 跨记录 instant 等价与 QA-FFA-06 边界归一化溢出

架构与独立 QA 复核确认 QA-FFA-04 的 14 类非法时间、1-6 位分数秒、精确微秒排序、7/9 位拒绝与 801 回归全部通过，但发现两项剩余缺陷：QA-FFA-05，provisioning journal↔proof consumption、migration journal↔backup evidence/consumption、迁移事实复制到 pending 的 created_at/updated_at 等跨记录检查仍按字面字符串比较，合法 Z/z/+08:00/-05:00 等价 instant 被误拒；QA-FFA-06，pattern 允许 year 0001–9999 与 ±23:59 offset，但极端合法字典边界归一化跨出 UTC year 0001/9999 时 astimezone 抛出未捕获 OverflowError。

候选新增统一 UTC microsecond instant helper：所有跨字段 timestamp 身份、绑定与排序关系在 raw bytes/SHA pins 与 closed schema 先验后解析为 UTC 微秒 instant 比较，绝不直接对原始字符串使用 ==；raw bytes 保留原始 timestamp spellings，不归一化存储或重写。覆盖 provisioning journal proof_consumed_at↔consumption consumed_at、migration journal backup_verified_at/not_after/backup_consumed_at↔backup evidence/consumption、migrated pending created_at/updated_at 与 legacy facts、legacy receipt facts、R1 cleanup audit original_pending↔last pending，以及 bootstrap journal 期望关系。测试覆盖 Z/z/+08:00/-05:00 双端等价正例、不同 instant 的 1 微秒差拒绝、offset 改写但 pin 不变拒绝与 raw 原始偏移保留断言。

UTC 归一化 profile 现明确限定在 [0001-01-01T00:00:00Z, 9999-12-31T23:59:59.999999Z]；timestamp pattern 年份收窄为 0001–9999。parse_rfc3339、oracle_utc_now 与 schema format 校验统一捕获 OverflowError 并转为受控 ContractError/schema 拒绝；min/max UTC 边界与合法边界 offset 正例通过，year 0001 正向 offset 下溢与 year 9999 负向 offset 上溢在 parser、schema、trust-time、consumption 与 integrated provisioning journal 路径均受控拒绝且输入零变化，绝不泄漏原始 OverflowError。

## 架构 3e51139f HOLD：RFC3339 分数秒限制 1-6 位与精确微秒时间顺序

架构独立复核确认上一候选的 QA-FFA-02、递归数组 items、完整 registry/sibling、fresh consumption bytes、HOLD-1/HOLD-2、真实 90c fixture、tar 长度差异与旧回归均通过，但发现 parse_rfc3339 虽接受任意长度小数秒，datetime.fromisoformat 只保留 6 位微秒，导致 .0000009Z 与 .0000001Z 被截断成相同时刻。候选按架构裁定采用明确受限 profile：RFC3339 trust timestamp 允许 Z/z 或合法显式数字 offset，小数秒仅允许 1-6 位；无小数秒表示零微秒，7 位及以上直接拒绝且绝不截断。

parse_rfc3339、trust_time_policy.pattern、contract 与 schema 中全部 79 个 date-time 字段 pattern、生成文档、renderer、validator 与 self-tests 已统一。pattern 同时约束日期/时间/秒/offset 结构，parser 仍用严格 calendar/offset 解析后归一同一 UTC instant；所有 verified_at <= consumed_at、verified_at < not_after、now 窗口、anchor active_from/active_until、journal created_at/updated_at 及 proof/consumption/provisioning 组合入口都在解析后的精确微秒 instant 上比较。

新增测试覆盖 .000001Z < .000009Z 的实际排序、.000001Z/.000009Z/.000010Z 微秒窗口、consumed-before-verified 拒绝、verified_at 等号接受、not_after 等号过期、verified_at >= not_after 拒绝、合法 reverse/order 接受、+08:00 与 Z 等价归一、7/9 位小数秒在 parser/schema/proof/consumption/provisioning 中拒绝、空小数秒/缺 offset/小时 24/秒 60/offset 24/非法日历日期拒绝，以及失败时输入零变化。原 746 项回归全部保留并扩展。

## QA-FFA-02 与架构补充：nullable numeric、递归 items、全 registry 与 subject_raw

QA 对 03372d8d 的复核确认 HOLD-1/QA-FFA-01 与 HOLD-2 已闭合，但指出共享 schema checker 把 minimum 等数值关键字误用于 null，导致合法的 UNINITIALIZED_VERIFIED + epoch_pin=null provisioning journal 被 integrated provisioning 拒绝。架构追加指出数组 items 未递归验证、registry 仅信任选中 anchor 而未独立校验 siblings，以及 standalone consumption 在缺少 subject_raw 时仍可报告新消费成功。三项均在同一新 unsigned 候选修复：

- **nullable numeric instance scope**：minimum/maximum/exclusiveMinimum/exclusiveMaximum/multipleOf 仅作用于数值 JSON instance，且排除 bool；null 只受 nullable type、enum/const、anyOf 与条件分支约束。UNINITIALIZED_VERIFIED + epoch_pin=null 通过 provisioning journal schema、oracle_journal_epoch_time 与 integrated provisioning；PINNED + null、UNINITIALIZED_VERIFIED + 非null、未知 epoch_state、负数、bool、非整数 float、字符串以及 current epoch 与 journal 错配均 fail-closed 且输入零变化。测试覆盖 provisioning、migration、protected/legacy locator、quarantine manifest、cleanup journal 的全部 nullable 数值字段，以及 package_entry.version_code 的通用关键字矩阵。
- **递归数组 items 与全 registry sibling 校验**：schema_instance_valid 递归验证数组 items（含嵌套数组、嵌套对象、$ref、required/additionalProperties/type/pattern/enum/const/minimum/maximum/条件分支），并修正 bool/int 的 const/enum 等值比较。oracle_authorization_with_anchor、oracle_trust_consumption 与 oracle_bootstrap_run 之前的 oracle_anchor_lookup 先验完整 registry closed schema 与所有 sibling：选中或 sibling 的 extra/缺 required、非法 UUID/kind、零 binding digest、非法 active window、重复 anchor_id 均在返回 digest、生成 expected artifacts 或清 active 前拒绝并保持输入/active 不变；owner、QA 与 BL03 合法 anchor 正例回归保留。
- **fresh consumption 显式 subject_raw**：oracle_trust_consumption 移除 subject_raw 默认值，调用方必须显式传入。fresh decision 只接受精确 bytes 并直接核对 length/SHA256，省略会触发 TypeError，None、伪造 subject ID/hash/length、错字节、错长度、错 hash 均不能返回 NEW_SUBJECT_CONSUMED。仅同 journal 的既有 closed consumption 精确幂等重放可在 schema、immutable pins、actor/root/auth/anchor 关系全部通过后传 subject_raw=None；跨 journal/回滚重放仍拒绝。owner、QA 与 BL03 合法 consumption 正例及错字节/长度/hash 负例均已覆盖。
- **RFC3339 offset 口径统一**：接受 Z/z 或显式数字 offset，比较前严格解析并归一至同一 UTC instant；+08:00 与等价 Z 写法在 proof、consumption 与 provisioning journal 时间上均一致通过，not_after 等号边界拒绝，未来签发、过期、naive、缺 offset 与畸形时间继续拒绝。trust_time_policy、生成文档、oracle 与测试使用同一口径。

## QA-FFA-01 / HOLD-1：主入口 closed JSON Schema 前置

每个可调用的 authorization、pre-r1 proof、migration backup evidence、trust consumption、provisioning journal、migration/cleanup recovery 和 bootstrap run/resume 主入口，现在都要求显式 full schema 上下文，并在成功摘要、授权转移、expected artifact 构造、journal pin 接受、回滚或 active clear 之前执行统一 closed schema helper。helper 强制 object 类型、全部 required、additionalProperties=false、字段 type/pattern/enum/const、anyOf/oneOf/allOf 和条件分支；不提供默认跳过或 standalone 弱模式。

authorization evidence schema 同时修正为覆盖 oracle 实际支持的 owner local/trusted-backup/protected-consistency 与 QA harness/harness-backup source roles；每个具体角色仍由配置 trust-anchor registry 的 anchor_kind/actor_kind/source/QA task 精确匹配。pre-r1 proof schema 补齐已由 oracle 消费的 backup_source_binding_digest；provisioning journal schema 补齐并必填 actor_trust_anchor_id 与 authorization_source。这样不再出现“正例只靠手写关系绕过 schema”或“schema 与 oracle 角色不一致”。

新增定向负例覆盖 authorization/proof/backup/consumption 的 extra property、删除 required 字段；迁移/cleanup 整合 recovery 的 extra authorization；bootstrap extra authorization 在生成 expected artifacts 或清 active 之前失败且输入 snapshot/evidence 未变化。provisioning 另测 proof 删除 record_type、journal 额外字段、删除 created_at/updated_at/epoch_state/epoch_pin、created_at 非 RFC3339、updated_at 早于 created_at、nullable epoch 条件错误及 epoch pin 与当前 verified epoch 不匹配。任何此类失败都不返回授权摘要、AUTHORIZED_PRE_R1_UPGRADE_VERIFIED、VERIFIED_DURABLE_BACKUP_MATCH、NEW_SUBJECT_CONSUMED、PROVISIONING_JOURNAL_PINS_VERIFIED 或 BOOTSTRAP_ACTIVE_CLEARED。

## HOLD-1 provisioning committed raw journal pin

provisioning recovery 必须额外接收 supplied committed journal raw bytes 与 immutable committed_journal_pin；journal kind 扩展为 KEY_PROVISIONING，pin 绑定 journal ID、provisioning stage、exact byte length/SHA256 与 non-public 边界。入口先对 raw bytes 直接计算长度/SHA256，比较 pin、strict parsed equality、canonical JSON V1 bytes 与 full closed provisioning schema，再严格检查 RFC3339 时间顺序、PINNED/UNINITIALIZED_VERIFIED epoch pair 与 current verified epoch。非规范空格/键序/LF、截断、额外字段、required 删除、非法时间、错 pinned epoch、future timestamp 等均 fail-closed；不得对 mutated parsed dict 重序列化或协调重新 hash 后自证。

## HOLD-2：cleanup ROLLBACK_REQUIRED 不允许 tombstone-only

cleanup recovery 与 presence helper 现由单一 CLEANUP_PHASE_OUTPUT_MATRIX 驱动，并与契约中的 cleanup_phase_output_matrix 同步：PREPARED_ACL_ENFORCED=(1,1,0,0)；HISTORY_WRITTEN=(1,1,1,0)；LOCATOR_TOMBSTONE_COMMITTED=(1,1,1,1)；CLEARED=(0,0,1,1)；ROLLBACK_REQUIRED 只接受 (1,1,0,0)、(1,1,1,0)、(1,1,1,1)；ROLLED_BACK=(1,1,0,0)。元组顺序为 pending、locator、history count、tombstone count。

因此 ROLLBACK_REQUIRED 的 history=0/tombstone=1 被明确拒绝；负值、bool、非整数、>1、重复 history/tombstone 或不匹配 active pair 同样拒绝。定向 self-tests 遍历每个 phase 的合法矩阵状态、全部非法计数组合、tombstone-only probe 以及 presence helper 同一 matrix 的接受/拒绝结果，证明 integrated oracle 与 presence helper 不再分歧。

## 保留的前版闭合与 90c 语义

QA-B077-01..08 全部保留：standalone/integrated expected trust/actor/root/auth token 无默认必填；迁移跨对象关系与全 phase count/schema/raw pin；active-slot 与 cleanup-presence 分支；legacy raw/manifest/receipt 与 R1 真 pending 绑定；registry 全局 UUID 唯一；bootstrap raw-first resume/fault/output guards；实际冻结 90c 六字段 schema 1.0 compact ASCII sorted JSON+LF 255-byte fixture（SHA256 f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f）与独立 dev2.0 fixture。

H1 public raw-record digest 封闭、H2 OS CSPRNG opaque fact ID/跨记录等值/索引、F4 cleanup journal 三族交叉矩阵、QA-84D-03 runtime trusted provenance 门禁、Option A、M2 纯本地 dispose、三态/verified、Popen 不可逆、marker 零例外、B3 canonical lock/epoch、SSID、14 操作、46 reason、230 exit rows、142 v1 mappings 与 v1 字节保持不变。新 semantic projection 由当前契约重算并 pin 为 b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4。

仅变更 src/adbflow/contract_v2.json、contract_v2.schema.json、生成 docs/phase1/contract-v2.md、生成候选 review、本 memo、renderer 与 validator；未改生产 runtime、官方 tests、README、v1、认证、QA、历史报告、真机、main 或其它 worktree，也未 push/merge/rebase/reset/amend。

## 仍需架构、QA 与后续 runtime 门禁

架构师须复核并决定是否签认新 unsigned 候选字节；独立 QA 须对精确新对象复核。生产 operator/recovery 的具体命令绑接可在签发阶段确定；候选只冻结受保护的非公开入口，且不混入 14 普通 ADB 操作。

后续授权 M7 runtime 与 fake-root QA 仍须实证 CSPRNG fact/index、真实 keyed HMAC provenance/domain、Windows ACL/no-follow、锁内持久化、原子 journal、disk-full/rename ambiguity 与崩溃恢复。当前 closed-schema 与内存 oracle 不能替代 runtime 文件系统、并发、随机性、真实 key provenance、Windows ACL/no-follow、锁内持久化或真机证据。r1 不支持轮换，未来轮换或多代 device_ref 必须另签版本化修订。

归档使用完整 40 位 commit，并报告 Git 版本、TAR 格式、精确 prefix、tar 容器观测哈希；内容权威锚定 exact commit/tree 与 Git 原始 LF 成员原始字节 SHA256/长度。最终 commit、tree、成员哈希及 render/validate/self-test 实际 rc、计数和耗时只记录于交付回报，不在本备忘预填 PASS。
