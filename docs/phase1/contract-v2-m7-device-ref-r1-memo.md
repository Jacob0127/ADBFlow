# AdbFlow v2.1 Option1 device_ref r1 审阅返工决定备忘（unsigned）

本文件是返工候选的审阅与决策备忘，不是架构师签发、独立 QA、发布、实现、认证、产品 PASS 或真机授权。合同身份仍为 adbflow-phase1-v2-hardened-r1 / schema 2.1；状态为 CANDIDATE_PENDING_ARCHITECT_SIGNOFF，final_authority=false，authoritative_runtime_contract=false，架构师与独立 QA 均 PENDING_NOT_SIGNED。

修订元数据：candidate_iteration=r1-review-rework-3，直接替代 unsigned/HOLD 的 42a9e436598d9e8dc298d5b32c5af1af86c1febc；42a9 与更早的 84d223fe、7939b3ea 均只是历史未签对象，不用于 runtime、最终 H0、产品签收或集成。父权威 90c5b5f0fec5406e94a8342a12598a680a63aec1 及 v1 仅作历史证据，未修改、未继承 PASS。

## 本轮 F1-F4 修正

F1 信任锚、时间和单次消费已从形状检查改为封闭治理。trust_anchor_policy 与 configured_trust_anchor_registry_schema 冻结独立配置的 issuer/backup-source registry；oracle 必须接收 expected registry ID、原始字节 SHA、角色、actor/source/QA task 和受信任时钟，并在解析对象前核对 registry 原始字节。全零、任意自报 digest、角色互换、retired、错的任务或过期 anchor 均拒绝。

所有 proof、backup 与 authorization oracle 都对照配置 anchor。时间只接受严格带时区 RFC3339，要求 verified_at < not_after、verified_at <= now < not_after；not_after 等号、未来签发、过期、畸形或 naive 时间拒绝，不使用单一数字时间捷径。append-only consumption 在 auth/trust-consumption 下 create-if-absent，绑定 subject ID、kind、operation、原始字节长度/SHA、authorization evidence SHA、journal ID、actor/root/anchor 与 consumed_at；consumed_at 还须不晚于锁定 now。回滚不释放消费。同 journal 仅承认完全相同的既有记录，新 journal、旧回滚或重放同一 proof/evidence 都拒绝。provisioning journal 与 migration journal 分别钉住 proof/消费或 backup/消费的原始字节长度、SHA256、事件 ID、时间及 authorization evidence 原始长度/SHA，并整合校验；这不把消费随机性或文件持久化声称为已由 runtime 证明。

F2 与 M1 的恢复改为 exact committed bytes。迁移、普通 cleanup 和 bootstrap oracle 均同时接收磁盘供给的原始 bytes 和 parsed closed record；长度与前缀不可变 journal 中的 SHA256 直接对 supplied bytes 计算，并在任何 phase 决策、回滚或 settled 返回之前完成。对 parsed dict 重序列化不能过 pin；即便重写 journal pin，同语义的非规范空白、键序、尾随换行仍被规范 JSON V1 字节检查拒绝。authorization evidence、registry、anchor、expiry、consumption、actor/task/root、输出字节、journal identity 和 active-slot 全部进入一个恢复入口。CLEARED/ACTIVE_SWITCHED 幂等返回之前先验 actor、显式确认、证据和全部 pins；错 phase 参数不能绕过 journal。迁移 pending-written 阶段只允许原 active 加新 pending，locator-written 阶段必须同时有 exact pinned pending/locator pair；缺 pending 的孤儿 locator、旧新 active 歧义、重复 history/tombstone 与事实丢失均 fail-closed。cleanup 还验证精确 tombstone、history 或 receipt、last pending、locator 与 manifest 字节和 variant 映射。

F3 bootstrap 正例从严格冻结 90c schema 2.0 结构输入开始，不再接受四字段玩具或裸 bool。authority_snapshot 枚举 intents 下 intents/<64hex>.json 权威位置，对每个枚举项校验旧 closed schema、UUID 唯一性、文件名与 canonical 关系、原始 bytes 与目标记录；snapshot 记录 root selection、current-user ACL posture、regular file、reparse tag 0、link count 1、ADS count 0、pre/post handle identity 和 no-follow open checks。安装 K/commitment/r1 footprint 使用封闭状态枚举而非 key_valid 布尔；locator 与 quarantine 使用现有路径集合，不使用 presence bool，也不接受用户路径。有效 K 加已验证 commitment 禁止 bootstrap，必须走授权 migration。oracle_bootstrap_run 执行六阶段 raw、manifest、locator+receipt、tombstone、active-clear-last；每阶段 journal 的精确原始字节与输出成对更新，清 active 前必须先验证全部输出和摘要。任一中途阶段均保留原 active 与完整 journal；同授权 actor 显式恢复可继续未完成阶段，不能在未验证时自动 settle，clear/rename 歧义或丢 active 失败。显式回滚不删除已写 quarantine/receipt/locator/tombstone 事实，幂等回滚不重写原字节，同 journal 显式重跑复用既有字节而不双重处置。generic、MAP 或 key-slice 旧显示只在 ACL 内部保存为 LEGACY_UNTRUSTED_DISPLAY_PRESERVED，不提升信任、不造 device_ref、不写 r1 audit。

F4 cleanup journal 的 operation_kind、locator_variant、phase 和必填/null pins 已在 schema 中穷举。合法组合只有三组：LOCATOR_CLEANUP + R1_KEYED_LOCATOR + 普通六阶段 + manifest/bootstrap pins 为 null；LOCATOR_CLEANUP + LEGACY_KEY_INDEPENDENT_LOCATOR + 普通六阶段 + manifest/bootstrap/raw/source pins 非 null；KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION + LEGACY + bootstrap 六阶段或显式 rollback 阶段 + 非 null pins。普通 R1 也冻结为普通阶段，不能再取 BOOTSTRAP_*。普通 legacy 不得使用 bootstrap-only phase 或 nullable manifest/source pins；bootstrap 不得使用 R1 locator、普通独占阶段或 nullable pins。validator 内置无依赖 JSON Schema 子集检查，实际遍历 20 个合法组合并定向拒绝 9 个非法交叉组合、缺 actor anchor、QA 缺 task 和错引脚；oracle 与 schema 同步检查 variant/history/locator 映射。

## 保留与范围

此前闭合项继续保留：stale release 已移除，历史批准只限 90c；auth alias/masked 公开 schema 只允许经验证 keyed HMAC 形状，冻结无盐/MAP 显示不满足；K 唯一路径 auth/authority-map.key 与 commitment 的窄域、ACL、恒定时间校验、错误恢复与轮换边界；公开/历史只含全宽 keyed device_ref；migration/locator/audit 不泄漏 canonical；public provenance 与 legacy receipt 不携带旧 raw-record 摘要、长度、路径；opaque fact ID 使用锁内 OS CSPRNG 且全角色等值；安装密钥在冻结 7939 runtime 尚未实现，不假称已存在；诊断/真机/API37/认证保持冻结。

90c 已批准语义保持：POSITIVE、TRUSTED_NEGATIVE、UNKNOWN 与 verified true/false/null；Option A 不持久 target binding 或 pending target secret；M2 纯本地处置 outer PASS/0、verified=null、LOCAL_INTENT_METADATA 并保留原事实；Popen 不可逆及 post-Popen marker 零例外；commit/release 分离；B3 canonical lock 与持久单调 epoch；open/protected SSID 原规则；14 操作、46 reason、230 exit rows、142 v1 mappings 与 v1 字节不变。新 semantic projection 由新契约重算并 pin 为 96b7987dc02317e56f12b595824ae5f5a1f12d66846c2d1db7e6aaec1bb7664a；此前未签 projection 只作历史，不是权威。

仅变更 src/adbflow/contract_v2.json、contract_v2.schema.json、生成 docs/phase1/contract-v2.md、生成候选 review、本 memo、renderer 与 validator。未改生产 runtime、官方 tests、README、v1、认证、QA、历史报告、真机、其它分支，也未 push/merge/rebase/reset/amend。

## 仍需架构与 runtime/QA 决定或执行

架构师须复核并决定是否签认新 unsigned 候选字节；独立 QA 须对精确新对象复核。生产 operator/recovery 的具体命令名与绑接可在签发时确定；候选只冻结受保护的非公开入口，且不混入 14 普通 ADB 操作。

后续授权 M7 runtime 与独立 fake-root QA 必须实测安装 key 与 commitment 的 ACL/no-link/原子创建恢复、可信键来源、OS CSPRNG fact ID 与索引并发、per-install HMAC 域来源、inventory placeholder 不获 trusted ref、磁盘满及崩溃恢复。当前契约 oracle 是内存模型和静态字节/状态检查，不能替代文件系统、并发、随机性或真机证据。r1 不支持轮换，未来轮换或多代 device_ref 必须另签版本化修订。

归档构建观测将使用完整 40 位 commit，明确 Git 版本、TAR 格式、prefix 与完整命令；tar 容器哈希只作观测，内容锚定采用 commit/tree 与 Git 原始 LF 成员字节的 SHA256/长度。最终 commit、tree、成员哈希、render/validate/self-test 的实际 rc、计数与耗时只在交付回报记录，不在本备忘预填 PASS。
