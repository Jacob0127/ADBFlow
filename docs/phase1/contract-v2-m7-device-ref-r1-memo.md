# AdbFlow v2.1 Option1 device_ref r1 审阅返工决定备忘（unsigned）

本文件是返工候选的审阅与决策备忘，不是架构师签发、独立 QA、发布、实现、认证、产品 PASS 或真机授权。合同身份仍为 adbflow-phase1-v2-hardened-r1 / schema 2.1；状态为 CANDIDATE_PENDING_ARCHITECT_SIGNOFF，final_authority=false，authoritative_runtime_contract=false，架构师与独立 QA 均 PENDING_NOT_SIGNED。

修订元数据：candidate_iteration=r1-review-rework-5，直接替代 unsigned/HOLD 的 ffa5c7a9530b4437bac2445e4438acbae52b8061。ffa5、b077、42a9、84d、7939 均仅保留为历史未签 HOLD 对象，不能用于 runtime、最终 H0、产品签收或集成。父权威 90c5b5f0fec5406e94a8342a12598a680a63aec1 与 v1 只作历史证据，未修改、未继承 PASS。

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

H1 public raw-record digest 封闭、H2 OS CSPRNG opaque fact ID/跨记录等值/索引、F4 cleanup journal 三族交叉矩阵、QA-84D-03 runtime trusted provenance 门禁、Option A、M2 纯本地 dispose、三态/verified、Popen 不可逆、marker 零例外、B3 canonical lock/epoch、SSID、14 操作、46 reason、230 exit rows、142 v1 mappings 与 v1 字节保持不变。新 semantic projection 由当前契约重算并 pin 为 261c523a9d5fd4d19d3993aba7c4370aa136b2d15e8d61587f37c69e89a3d05f。

仅变更 src/adbflow/contract_v2.json、contract_v2.schema.json、生成 docs/phase1/contract-v2.md、生成候选 review、本 memo、renderer 与 validator；未改生产 runtime、官方 tests、README、v1、认证、QA、历史报告、真机、main 或其它 worktree，也未 push/merge/rebase/reset/amend。

## 仍需架构、QA 与后续 runtime 门禁

架构师须复核并决定是否签认新 unsigned 候选字节；独立 QA 须对精确新对象复核。生产 operator/recovery 的具体命令绑接可在签发阶段确定；候选只冻结受保护的非公开入口，且不混入 14 普通 ADB 操作。

后续授权 M7 runtime 与 fake-root QA 仍须实证 CSPRNG fact/index、真实 keyed HMAC provenance/domain、Windows ACL/no-follow、锁内持久化、原子 journal、disk-full/rename ambiguity 与崩溃恢复。当前 closed-schema 与内存 oracle 不能替代 runtime 文件系统、并发、随机性、真实 key provenance 或真机证据。r1 不支持轮换，未来轮换或多代 device_ref 必须另签版本化修订。

归档使用完整 40 位 commit，并报告 Git 版本、TAR 格式、精确 prefix、tar 容器观测哈希；内容权威锚定 exact commit/tree 与 Git 原始 LF 成员原始字节 SHA256/长度。最终 commit、tree、成员哈希及 render/validate/self-test 实际 rc、计数和耗时只记录于交付回报，不在本备忘预填 PASS。
