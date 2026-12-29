# AdbFlow v2.1 Option1 device_ref r1 审阅返工决定备忘（unsigned）

本文件是返工候选的审阅与决策备忘，不是架构师签发、独立 QA、发布、实现、认证、产品 PASS 或真机授权。合同身份仍为 adbflow-phase1-v2-hardened-r1 / schema 2.1；状态为 CANDIDATE_PENDING_ARCHITECT_SIGNOFF，final_authority=false，authoritative_runtime_contract=false，架构师与独立 QA 均 PENDING_NOT_SIGNED。

修订元数据：candidate_iteration=r1-review-rework-4，直接替代 unsigned/HOLD 的 b07732e3c30ea262311437a1abbeb326b422b5c2。b077、42a9、84d、7939 均只保留为历史未签 HOLD 对象，不能用于 runtime、最终 H0、产品签收或集成。父权威 90c5b5f0fec5406e94a8342a12598a680a63aec1 与 v1 只作历史证据，未修改、未继承 PASS。

## QA-B077-01..08 与架构 F2/F3 闭合

QA-B077-01 已移除 standalone 弱模式。proof、backup、authorization oracle 以及 provisioning/migration/cleanup/bootstrap 整合入口均要求显式提供配置 registry ID/原始字节 SHA、期望 actor kind/binding、root binding、QA harness 引用与上游 authorization token；没有默认跳过。省略任一必填参数在进入接受逻辑前失败，空值、错 actor/root/token/registry/anchor 均在 standalone 负例中拒绝。旧的弱 oracle_authorize_migration 已删除，避免绕过新契约。

QA-B077-02/07 已把迁移恢复改成对象关系与原始提交字节约束。每个 migration/cleanup/bootstrap journal 提交版另有 closed committed_journal_pin，存 journal kind、phase、exact raw byte length/SHA256 和 non-public 边界。恢复入口先对 supplied committed journal raw bytes 直接计算长度与 SHA256，再比较 immutable pin、strict parsed equality、canonical JSON V1 字节与完整 closed journal schema，之后才做 phase、回滚或 settled 判断。非规范空白、键序、尾随换行、截断、额外语义改写、parsed/raw 不一致、删字段及错 epoch 均拒绝；恢复不能把 mutated dict 重序列化成自证 journal。

迁移 pin 与恢复逐项校验：K_install 与 stored canonical 生成 expected device_ref；pending 的全部原事实/version/provenance/ref 与该确定性投影相等；locator 的 exact pending SHA/length、device_ref、origin、provenance、canonical、epoch 与 prepared pending 和原 legacy 字节一致；manifest 的 raw-member SHA/length/path、origin schema、archive/migration fact 域、canonical、journal ID 与 epoch 直接绑定原 legacy bytes；journal 的 source/member/manifest ref 与长度、backup evidence ID、exact bytes、verification status、verified_at、not_after、issuer/source anchors、consumption event/time 与真实 evidence 对象和配置 anchor 一致。单边重算并重 pin 任一伪值会因另一对象不一致而失败。

迁移恢复中 history_count 与 tombstone_count 对所有 phase 都封闭：ACTIVE_SWITCHED 仅允许 zero；每个 pre-switch、pending、locator、rollback-required 与 rolled-back 状态也拒绝注入的 7 history/9 tombstone 或重复输出。migration active-slot helper 已覆盖 ACTIVE_SWITCHED、pre-switch、pending、locator、ROLLBACK_REQUIRED 与 ROLLED_BACK；cleanup presence helper 已覆盖 PREPARED、HISTORY_WRITTEN、LOCATOR_TOMBSTONE_COMMITTED、CLEARED、ROLLBACK_REQUIRED 与 ROLLED_BACK，并按阶段要求完整旧 active 或唯一 history/tombstone 对。

QA-B077-03/04 的 M1/cleanup fail-open 已关闭。cleanup oracle 对提交历史/收据、tombstone、last pending、locator、manifest 与授权证据同时验证 raw pin 和实体内容。R1 last pending 必须可解析为真实 closed native/migrated pending，且 audit original_pending 或 pending history 与其逐项一致，不能以 b{} 加自洽摘要替代。legacy bundle 的 last pending 必须是实际 frozen-90c compact serializer 输出，manifest raw-member SHA/length/ref 必须直接等于该原字节，receipt 的 legacy facts 与 origin version 必须与同一原 legacy 对象一致。改 manifest SHA 为零、删 receipt facts、替换 last pending 再局部重 pin 均失败。

QA-B077-08 已修正真实冻结 90c runtime 输入。冻结 IntentStore.arm 只写六字段 schema_version=1.0：schema_version、canonical_device_key、operation、intent_id、phase、created_at；state.atomic_json 以 ensure_ascii=True、sort_keys=True、separators=(',',':') 的 ASCII bytes 加终止 LF 持久化。候选以该实际 serializer 可复现的 arm 样本为正例，固定 255 bytes、SHA256 f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f，并校验权威 intents/<64hex>.json、UUID/canonical/raw bytes 和 registry 全局唯一。bootstrap 不使用也不要求不存在的十四字段 2.0 runtime 输出。

十四字段 dev contract fixture 被明确分为独立版本：手写 pretty 696 bytes/75bdcad38ee05de24ab0a3f944a344bf05206e6a8995fbefd4584a11d7366fc8 不冒充实际 90c 产物；同对象 runtime-style compact ASCII sorted JSON+LF 607 bytes/60442633cf67655c157f9e6770e3e8bcdc98f74be3ef32540a354ddb1440bea3 只走显式 dev v2.0 migration 条件。实际 runtime v1 migration 保留六项事实，缺失字段用 NULL/NONE/absence sentinel 失败关闭投影，provenance 标为 LEGACY_90C_RUNTIME_V1_MIGRATED + LEGACY_UNTRUSTED_DISPLAY_PRESERVED；不伪造 original_device、verified 或 transition。

QA-B077-05 registry 枚举现在在全部记录完成 strict actual-v1 schema 校验后维护全局 intent_id 集合；任何 target 或 non-target 重复/歧义都在选择前失败，同时保留 canonical filename/path/raw relation、root/ACL/no-follow/link/ADS 结构、K/locator/quarantine 枚举而非裸 bool。

QA-B077-06 raw-first 恢复顺序已修正。初始 committed journal raw/pin 在任何产物之前存在；每阶段先持久写并验证对应原始产物，再提交该阶段的 canonical journal raw 与 pin，顺序严格为 original raw、manifest、locator+receipt、tombstone、active-clear-last、最终 journal。resume/rollback 先对 supplied committed raw/pin 验 closed schema、actor/evidence、已知且与下一阶段匹配的 fault 标签、当前阶段必须存在的全部先前输出及逐字节摘要；伪造 TOMBSTONE_WRITTEN 但缺 manifest/locator/receipt 不会补造输出或清 active。未知 fault、错阶段 fault、缺必需 tool_id 后重算 canonical 自证、非规范/截断 journal 或输出篡改全部 fail-closed，原 active 与可恢复事实保留。显式回滚保留已写事实，幂等回滚不改字节；同 journal 重跑只推进经校验的 raw-first 前缀，不双重处置。

## 保留与前版回归

F1 的配置信任锚、严格 RFC3339 窗口、append-only proof/evidence 消费继续保留，并加固为所有 standalone 与 integrated API 必填期望输入。F4 的三族 cleanup journal operation_kind × locator_variant × phase × required/null 交叉矩阵与 20 合法/非法组合回归继续保留。H1 公开 raw-record 摘要封闭、H2 OS CSPRNG opaque fact ID/跨记录等值与索引、QA-84D-03 runtime trusted provenance 门禁、Option A、M2 纯本地 dispose、三态/verified、Popen 不可逆、marker 零例外、B3 canonical lock/epoch、SSID、14 操作、46 reason、230 exit rows、142 v1 mappings 与 v1 字节均不变。

新 semantic projection 由当前契约重算并 pin 为 44bd4ea218dd6e061c3830be7b338bcb50faac7cd8c7ddc3970bab9177db0946；此前未签 projection 只作历史，不是权威。

仅变更 src/adbflow/contract_v2.json、contract_v2.schema.json、生成 docs/phase1/contract-v2.md、生成候选 review、本 memo、renderer 与 validator。未改生产 runtime、官方 tests、README、v1、认证、QA、历史报告、真机、main 或其它 worktree，也未 push/merge/rebase/reset/amend。

## 仍需架构、QA 与后续 runtime 门禁

架构师须复核并决定是否签认新 unsigned 候选字节；独立 QA 须对精确新对象复核。生产 operator/recovery 的具体命令绑接可在签发阶段确定；候选只冻结受保护的非公开入口，且不混入 14 普通 ADB 操作。

后续授权 M7 runtime 与 fake-root QA 必须实测安装 key/commitment ACL/no-link/原子创建恢复、可信键来源、OS CSPRNG fact ID 与索引并发、per-install HMAC 域来源、inventory placeholder 不获 trusted ref、磁盘满、rename ambiguity 与崩溃恢复。当前契约 oracle 是静态与内存模型，不能替代文件系统、并发、随机性、真实 key provenance 或真机证据。r1 不支持轮换，未来轮换或多代 device_ref 必须另签版本化修订。

归档构建观测使用完整 40 位 commit，并明确 Git 版本、TAR 格式、prefix 与完整命令；tar 容器哈希只作观测，内容锚定使用 commit/tree 与 Git 原始 LF 成员字节 SHA256/长度。最终 commit、tree、成员哈希及 render/validate/self-test 的实际 rc、计数与耗时只记录在交付回报，不在本备忘预填 PASS。
