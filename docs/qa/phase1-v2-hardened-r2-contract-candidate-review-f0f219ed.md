# AdbFlow v2.2 r2 unsigned contract candidate f0f219ed 独立静态复核

## 1. 最终判定

**HOLD。f0f219edd90e998a9fd93573a1854e304a9a0c62 当前不应由架构签为 v2.2 权威冻结，也不应据此启动或迁移 runtime。** 该对象的 Git 来源、6 文件范围、双归档、v1 保持、93-key projection、生成文档、离线工具 rc 和 961/961 打印计数均通过独立复算；virgin 独立 profile、planned raw pin、immutable generation/pointer 等方向也确为增强。决定 HOLD 的不是交付封装，而是内容与可执行静态 oracle：12 个独立 mutation/正例探针中，10 个应拒绝的输入被接受，2 个合同/schema 已宣称授权的新 scope 被集成 oracle 拒绝。

本审阅只针对精确 f0f219ed。没有读取、修改或启动 runtime，没有查看新的 v2.2 返工候选，没有触碰真实密钥、ADB、网络、设备或认证；没有 push。961/961、85 等正项只是静态契约/工具事实，**不是 runtime 93 项、产品 PASS、release 或最终 integrated G1/G2**。

QA 分支起点 Xiaowei/adbflow-qa-stage1 的完整 HEAD 为 9f7c588976608287f34c5d70d1c341f9252eca4e，初始 clean。原 5b650c91 权威 freeze 复核报告及其 evidence 保持原字节。本提交只新增本文及同名 evidence JSON，最终 QA HEAD 在交付回报中给出。

## 2. Git、范围、归档与内容复算

候选 branch contract/adbflow-v2-m7-device-ref-r2；commit f0f219edd90e998a9fd93573a1854e304a9a0c62；tree b3e657ec396150e459fd6f390d284326e8fbc4d6；唯一父 5b650c9122ea00ec695f8596ef7fb967d375467a；git show %G? 为 N，交付 signed=false、runtime_authority=false。候选 branch worktree clean。相对唯一父恰为 6 个 M：contract_v2.json、contract_v2.schema.json、contract-v2.md、contract-v2-candidate-review.md、renderer、validator；无 runtime、官方 tests、README、认证、v1、90c、历史 QA/freeze 路径。

用记录在 evidence 的本机 Git 2.51.2.windows.1 / Python 3.14.0 / Windows 10 x64 重跑了两次 git -c core.autocrlf=false archive --prefix=adbflow-v2.2-r2-f0f219edd90e/ 精确 commit：

| 归档 | bytes | SHA-256 | 独立结论 |
|---|---:|---|---|
| tar | 2,549,760 | 0a10b40cc474b1d863a809bdfb70f741b9323d1767003754f6839116ca3fef7d | 与交付件逐字节相同 |
| zip | 534,749 | 5ac6bee2d130df3d77639e8344d573c102e34b38a02f27794114f0ed53d38cbc | 与交付件逐字节相同 |

Python 标准库与 Git blobs 逐成员独立比较：两归档各 73 个普通文件、10 个目录条目；missing/extra/mismatch 均 0，tar↔zip payload 0 差异；交付 member-hashes.tsv 73/73、delivery-report.members 73/73 与 Git 相符，report 声明字段与对象相符。唯一 unsafe/duplicate/link/device/绝对路径/../盘符/ADS 风险均为 0。tar 原始头为 1 个 g(global PAX comment=完整 commit)、73 个 type0、10 个 type5；ZIP CRC 全过，71 deflate、2 stored，无混对。

内容是 73 个 UTF-8 无 NUL 文件、总 2,486,347 bytes、CRLF 0、孤立 CR 0；唯一空文件 tests/__init__.py，其余 72 个非空文件均 LF 结尾。v1 raw 为 46,858 bytes、SHA-256 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e、CRLF 0，且与父 blob 完全相等。关键新文件 raw SHA-256：contract_v2.json 4f643222…2ef221/675,679 bytes；contract_v2.schema.json 2bc5c500…b1257/297,018 bytes；renderer 88e56ed1…e395c/33,772 bytes；validator f106235a…8563/605,310 bytes。

**归档口径结论：tar+zip 足以作为这个 contract-only 候选的内容交付证据，不需要为统一旧 QA 的“无 prefix tar”口径改对象或补打第三份。** commit/tree+Git blobs 才是权威，两个容器已从同一精确对象独立重打并逐字节命中。应补的是不可变交付记录中的 Git/Python/工具版本、命令和 tar.umask/平台元数据：worker report 当前没有这些版本字段，跨平台字节复现不能仅凭 archive 命令保证。元数据另须如实记录：tar 将全部普通文件记为 0664、uid/gid=0/root、mtime=1798571975、PAX comment=commit；ZIP 为 create_system=0(DOS)、Unix mode=0、日期 2026-12-30 03:19:34。它们是 Git 生成的**内容归档**，不能当 Unix 权限/ACL/可执行位证据；这不阻断 commit/tree 交付。

## 3. 身份、权威与 projection

contract_id=adbflow-phase1-v2-hardened-r2、schema_version=2.2、status=CANDIDATE_PENDING_ARCHITECT_SIGNOFF；authority.candidate_only=true、final_authority=false、authoritative_runtime_contract=false；revision.unsigned=true；schema x-candidate-authority 和 renderer/validator 同向。production_implementation_start 与 governance 均为 BLOCKED_PENDING_R2_ARCHITECT_SIGN_FREEZE_AND_QA；无 architect/QA 冒签，无 product/release/runtime PASS。父 5b65/tree/旧 9ef7/90c/cfc 历史身份未被重写。

独立按 UTF-8、sort_keys、minimal separators、ensure_ascii=false 重算：新 semantic projection 排除 10 个纯权威/历史/测试矩阵键后为 93 keys、475,321 bytes、SHA-256 3fb3d9b0b7506fd19980f8376cc7ac9d84aeea857131d2cc99f5385fe695548b。对 5b65 使用其明确 68-key 列表独立重算，388,118 bytes、b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4，旧 projection 未改。计数 14 operations / 46 reasons / 230 exit rows / 142 v1 pairs；state_exit、operations、reason_definitions、exit_catalog、v1_preservation_and_mapping 与父结构值相等，schema 旧 defs 无属性或 required 删除。身份与兼容性本身 PASS；projection 只说明该候选内部语义自洽，不能抵消下列语义矛盾。

## 4. 离线工具实跑与源安全

AST/字面量审计确认两个工具只导入 stdlib、renderer 和 typing 等安全模块；无 socket/http/urllib/subprocess/ctypes/winreg/ADB/真实 secret 调用，无 exec/eval/compile/__import__/input。随后只从通过归档校验后隔离提取的候选目录，经记录在 artifacts 的 Python audit-hook 包装器运行：hook 拒绝 socket/网络/子进程/启动进程等 audit event，环境只保留系统必需变量，禁用户 site/bytecode；不执行 runtime。

| 实跑 | rc | 实际耗时 ms | 结果 |
|---|---:|---:|---|
| renderer --check | 0 | 315.170 | 两生成文档均匹配 |
| validator | 0 | 784.469 | VALIDATION_OK；v1 raw LF gate 3b1577…；markdown reproducible |
| validator --self-test | 0 | 20,342.871 | 961 PASS / 0 FAIL；NO_EXCEPTION=0；UNEXPECTED=0 |
| renderer 写入 disposable 副本 | 0 | 258.468 | 重写 contract-v2.md 395,203 bytes c6e8d62b…07856；candidate-review.md 17,640 bytes 1e8962b5…026d1，均与归档逐字节相同 |
| 精确父 5b65 self-test | 0 | 13,225.748 | 860/860 PASS |
| QA mutation/正例探针 | 0 | 16,634.793 | 包装器正常结束；12 个 unexpected outcome，不能视候选 PASS |

## 5. 八项审查结论

| # | 项目 | 结论 | 核心理由 |
|---:|---|---|---|
| 1 | provenance/范围/归档 | **PASS** | 对象、唯一父、6 文件范围、双归档/SHA/73 members/prefix/路径/LF/v1/member manifest 全过；归档是内容载体，版本记录需补强 |
| 2 | identity/revision/authority | **PASS** | r2 2.2 unsigned candidate-only 诚实；新旧 projection、14/46/230/142 和 v1 兼容复算通过 |
| 3 | virgin first-key | **FAIL** | 001–003 接受跳 phase、终态回退、伪造 previous raw hash；010/011 拒绝新授权 scope；staging/lost-K abort/旧 proof schema 仍矛盾 |
| 4 | migration 八相/planned/rollback | **FAIL** | 005/006 接受缺完整 pin 的 ACTIVE_SWITCHED 和错 authored record identity；正例无完整 rollback walk；r1/2.1/direct、terminal rollback旧表、dummy revision pin 未消除 |
| 5 | native pending/cleanup | **FAIL** | 004/007/008 接受 armed 假 dispatched、无 tombstone CLEARED、无 manifest/pointer CREATE；模型 A 同时保留 direct 与 generation/pointer |
| 6 | bootstrap/trust/ACL/read/provenance | **FAIL** | 012 bootstrap 重写同 revision；fact index 无 reservation journal且接受未绑定 refs/hash；ordinary cleanup discriminator、actual90c audit token、registry scope、nullable proof 未闭合；Windows 实机义务仍 PENDING |
| 7 | cfc 45 FAIL 映射 | **FAIL** | 93 行和 45/45 映射完整、7 BLOCKED 保留；但 DQ-001/004/005/009 的 executable closure 被直接探针否定，其余多为新 runtime 待证，不能称已修 |
| 8 | 自测/负例充分性 | **FAIL** | 打印计数真实且无空过；但 r2_oracle_case_matrix 的宣称大于真实拒绝面，12 个 direct probe 直接给出反例 |

## 6. QA 独立直接探针（均对精确提取 validator）

| Probe | 输入/目标 | 实际 oracle 结果 | 应为 |
|---|---|---|---|
| 001 | rev1 VIRGIN_PREPARED 直接到 rev2 COMPLETED | LOCKED_TERMINAL_COMPLETED_IDEMPOTENT | 拒绝跳 phase |
| 002 | COMPLETED rev2 后以 rev3 KEY_WRITE_PENDING 重开 | VIRGIN_PHASE_STATE_VERIFIED | 拒绝破终态/倒退 |
| 003 | 同时篡改 embedded previous 与 external previous raw SHA 为 f…，不提供真实上一 raw | LOCKED_TERMINAL_COMPLETED_IDEMPOTENT | 拒绝不匹配 immutable raw |
| 004 | journal planned write_dispatched=true/phase=dispatched/新 updated_at，但 observed pending raw 是 write_dispatched=false/phase=armed/旧 time | EXACT_PLANNED_NEW_STATE_DURABLE | 拒绝 armed 假 dispatched |
| 005 | ACTIVE_SWITCHED planned new 只有 MIGRATED_PENDING，无 locator/manifest/quarantine | COMMITTED_TERMINAL_IDEMPOTENT | 拒绝缺完整终态 pin |
| 006 | authored_consumption_event_id=aaaa…，实际已消费 raw record event_id=9494…且 SHA 指向后者 | COMMITTED_TERMINAL_IDEMPOTENT | 拒绝错 record binding |
| 007 | CLEARED planned new 只有 HISTORY_AUDIT，无 audit/history/tombstone 完整集合 | COMMITTED_TERMINAL_IDEMPOTENT | 拒绝缺 tombstone/audit |
| 008 | native CREATE planned new 仅 ACTIVE_PENDING+ACTIVE_LOCATOR，无 manifest/current pointer | AUTHORIZED_APPEND_RESULT_REVISION_ONLY | 拒绝非完整 pair publication |
| 009 | schema-valid fact index，refs=fake/one,two，object_sha256=00…/ff…，与真实对象无关 | INDEX_RESERVED_CREATE_IF_ABSENT | 拒绝未绑定 hash/ref |
| 010 | schema 允许的 owner evidence scope=VIRGIN_KEY_PROVISIONING | operation scope invalid | 集成授权应接受并核对 anchor/time |
| 011 | schema 允许的 scope=AUTHORIZED_VIRGIN_KEY_PROVISIONING_RECOVERY | operation scope invalid | 集成授权/恢复应接受 |
| 012 | bootstrap positive resume 捕获成功 | 同一 journal_revision_ref 下 raw 被重新序列化且 pin 被替换，最终 BOOTSTRAP_ACTIVE_CLEARED | 只能追加新 immutable revision/外部 pin |

001–009、012 是“非法却接受”，010/011 是“已声明正例却拒绝”。证据 JSON 保存输入、oracle 函数/行、返回值和触发条件；例如 004 的 journal planned SHA 与旧 armed raw SHA 完全相同，006 的 raw consumption SHA 与 journal 所写 ID 属不同记录，012 的 before/after raw SHA 不同而同 ref。

## 7. 架构 HOLD 主张的独立确认/修正

架构来件被当作待验证假设；未以其结论替代 QA oracle。独立检查记录在 evidence.architecture_review，11 组均确认存在，需精确修正两点表述：

- **模型 A 确认。** contract 6127/10596/18593 仍把 intents/&lt;device_ref&gt;.json 当物理活跃 pending，18604/18610 又定义 pair-generations+唯一 current.json；validator oracle_migrated_pending_slot 直接给 direct path 返回 VERIFIED。统一为 generation+manifest+atomic current pointer 在静态上更连贯；旧 direct-path cfc WIP 没有已验收 runtime 状态需要兼容。
- **模型 B 确认但位置须精确。** 18407 已说 finish/rollback 只能在 switch pending，18411–18414 也明确 ACTIVE_SWITCHED committed_terminal=true、finish/rollback=false；真正矛盾是**保留的 legacy crash 表 10847–10850**仍写 ACTIVE_SWITCHED 可 finish clear 或 rollback。应改该旧表，不应误读 18407 为允许终态 rollback。
- **模型 C 确认。** 15081 的 “Closed 2.0 schema” 与 key_free_legacy_bootstrap_policy 的 actual frozen90c six-field schema_version=1.0 冲突。当前精确对象的 961 log 已实跑并将 compact dev2 607-byte fixture 的 direct oracle_bootstrap_run 拒绝记为 PASS；所以“已有下层 helper 拒 dev2”不是缺证，但规范文字仍矛盾，未来 protected entry 的真实 Windows/归档入口仍须重验。
- **B1 确认。** 010/011 证明新 scope schema/oracle 脱节；f0 对 hidden key/commitment staging 名称、pin、发布/崩溃窗口没有可实施路径。KEY_WRITE_PENDING 后若进程死且 raw K 仅内存丢失，合同一边要求 exact forward、一边仅给极窄 ABORT，缺 lost-K-safe 的 abort-only 状态机。旧 proof journal schema 的 proof 字段 nullable，oracle 却要求 proof raw bytes；旧 provisioning_transaction.virgin_only=true 与新 proof-free virgin profile 冲突。
- **B2 确认。** 004/007/008 直接证明角色集合、decoded state 与 terminal 不闭合；或该版本写的 manifest/pointer 只是文字非 oracle 真检查。
- **B3 确认。** 012 证明 resume 重写同一 journal 并重算单 pin；validator 1839/1894 在内存改 journal[phase] 后 canonicalize。当前 revision2 positive full_journal 直接嵌 previous raw_byte_length=1、raw_sha256=64 个 0。bootstrap resume 对 locator 已写 receipt 未写的 count=3 只报错，无显式完成/移除 rollback 分支。
- **B4 确认。** 10591/10596 仍要求 r1/schema2.1/direct output；r2 journal 与 policy 又写 2.2/generation。005/006 和 dummy previous pin 证明 terminal/completeness/chain 未闭合，且 r2 captured planned positives 无一条正 ROLLBACK_REQUIRED/ROLLED_BACK。
- **B5 确认。** ordinary_r1_cleanup_actor_schema 的 recovery_authorization_evidence_required=false 是独立对象，但 locator_cleanup_journal_schema 没有 ordinary/recovery discriminator，仍无条件 required authorization_evidence_sha256、actor_trust_anchor_id、registry ID/SHA、authorization_source；generic oracle 又不验 ordinary actor，普通 dispose 无合法 journal 正例。
- **B6 确认并收窄。** 合同要求 append/fsync fact-index reservation journal，却没有相应 closed journal kind/schema/role。009 证明局部 index oracle 接受无绑定 arrays。Contract 19017 所谓单根 index 阻断跨 independent root 复用不可由本地文件证明；同根跨 domain/actor/task 可强制不可复用，跨根只能依赖 256-bit CSPRNG collision resistance 并明确范围。
- **HOLD-3 确认。** pending record_provenance enum 含 actual LEGACY_90C_RUNTIME_V1_MIGRATED，validator migration oracle 也为 schema1.0 发出该 token；但 audit_provenance 和 inline local_disposition_audit.audit_provenance 的 source_pending_record_origin 都只有 NATIVE_R1/LEGACY_2_0_MIGRATED/NATIVE_R2，复制原 provenance 时不可表示。
- **资源/枚举确认。** independent registry 位于独立 ACL config root，同时 virgin footprint 又把 auth/trust-anchors.registry.json 列 required absent；只有明确写成“state-root 无副本”才不矛盾。旧 virgin_only=true 必须历史化为 upgrade-only；nullable proof 与 oracle 对齐。对于 CLEARED/COMPLETED 全枚举，本审阅确认存在多套旧/新枚举并存，未把每个枚举名单独判为已证明 false accept。
- **证据边界确认。** protected_file_read/runtime_success/durability/testability policy 自己明示 boolean oracle 不是 Windows ACL/fsync 证明；QA 同意 961 仅 in-memory 静态契约。真实 DACL/ADS/reparse/hardlink/file-ID、FlushFileBuffers/MoveFileExW、强杀、掉电、乱序和授权故降注入仍待新 runtime SHA 的 fake-root QA；7 BLOCKED 保持，不转 PASS。

架构来件的 24 静态覆盖 / 17 OS-runtime 待证 / 11 合同缺口是解释性汇总；QA 未把该数字照抄为独立 oracle。本 evidence 对 45 FAIL 逐 ID 给出自己的静态/待 runtime/阻断状态，且静态覆盖不折抵可执行 closure 探针失败。

## 8. QA cfc731c9：45 FAIL、7 BLOCKED 的逐域追踪

只读旧 QA report/evidence，不读 cfc runtime 实现：report 23,877 bytes、SHA-256 abf4f887…776c4；evidence 166,164 bytes、b901d79f…94030；kind=m7_v21_harness_report、product_runtime_pass=false、93 unique IDs、全部 candidate SHA/tree 为 cfc731c9/bc6fb567…f7e。独立复算 41 PASS/45 FAIL/7 BLOCKED/0 NOT_RUN。域统计：A 3/9/0；B 7/2/1；C 2/5/2；D 6/4/1；E 6/4/0；F 3/8/3；G 7/5/0；H 7/8/0（各为 PASS/FAIL/BLOCKED）。contract correction_matrix 10 行、50 次 ID 出现、48 unique：覆盖全部 45 FAIL，并额外提到 C-FACT-004/005、F-DUR-007 三个 BLOCKED；blocked_preserved 精确为原 7 项。

| DQ | 45 FAIL ID | 新增契约/schema/pin 与 oracle | 独立状态 |
|---|---|---|---|
| 001 | A-KEY-001/003/009/010/011，E-LOCK-004 | virgin policy/journal+revision pin、public protected entry；pre-r1 proof/consumption；oracle_virgin_key_provisioning_state/journal chain | **静态 FAIL**：001–003、010/011；pre-r1 runtime 仍待证 |
| 002 | A-KEY-004/005/006/007，D-FS-002/007/010 | key material/protected read/runtime precondition、runtime_keyed_identity_proof；oracle_install_key/protected_read/keyed proof | 静态 spec+oracle 有正负例；**新 runtime/Windows 待证** |
| 003 | B-HMAC-004/006，H-MIG-006，E-LOCK-008，H-CONS-001 | keyed arm gate、independent registry、cross-root/install/epoch/consumption binding、trust consumption schema | 静态 spec+oracle 有正负例；**独立 production registry/runtime 待证** |
| 004 | F-DUR-005/009/013/014，H-CLEAN-001/002 | native_pending/cleanup journal、raw/revision pin、ordinary actor；oracle_planned_transition + native/cleanup oracle | **静态 FAIL**：004/007/008、ordinary discriminator；runtime 待证 |
| 005 | F-DUR-002/004/010/014，H-MIG-003/004，G-BOOT-007 | eight phases+plan policy、migration/ consumption pin；planned/migration oracle | **静态 FAIL**：005/006、version/direct/terminal/dummy chain；runtime 待证 |
| 006 | G-BOOT-002/007/008/009/011 | key-free policy、frozen90c schema、bootstrap phases/recovery、cleanup journal | dev2 direct negative 已 PASS；B3 bootstrap immutable chain/count3 仍 **FAIL**，真实 Windows 待证 |
| 007 | D-FS-011、F-DUR-006（相关 F-DUR-007 为 BLOCKED） | protected read/durability/testability；no-op flush forbidden、授权 fault seam | **静态义务可表示，runtime/资源 BLOCKED 未关**；不是已修 |
| 008 | E-LOCK-003/007 | key-independent read/list、locator health/load checks；oracle_intent_list_read | 静态正负例在；**新 runtime 待证** |
| 009 | C-FACT-003/006/007/008/009（C-FACT-004/005 为 BLOCKED） | fact index persistence、opaque index schema；CSRNG/collision oracle | **静态 FAIL**：reservation journal 缺、009 接受无绑定；collision seams 仍 BLOCKED |
| 010 | H-MIG-002、H-PUB-001 | explicit confirmation、migration projection、record provenance/audit schema；old regression oracle | 部分静态；**actual90c audit token 仍不可表示，runtime 待证** |

Evidence 的 cfc_fail_id_map 对每个失败 ID 展开 defect、原 cfc reason、相关合同条款、schema/pin、oracle 函数、代表性正负例、静态结论和新 runtime obligation。没有任何一个 cfc runtime PASS 被继承，也没有把 45 FAIL 写成“已修”。

## 9. 961 的真实组成与文档一致性

本次 self-test 实际 961 行全 PASS，全部 961 个名称唯一且逐行 PASS；expected 非空 961、expected 是 observed 子串 961，NO_EXCEPTION=0、UNEXPECTED_EXCEPTION=0，空过/假 PASS 行 0。与精确父 5b65 的实跑 860 行比较：858 个同名测试继续 PASS；旧对象的 2 个 freeze 极性断言被候选极性断言替换（“frozen status rollback…”→“candidate status upgraded to frozen authority…”；“frozen final authority false rejected”→“candidate final authority true rejected”），这是正确的 unsigned 适配；共出现 103 个父中不存在的测试名，净增 103−2=101，故总数 961。r2 前缀名 65 个；其余新增含 HOLD-2 cleanup presence、F4 operation×variant×phase schema matrix 等，不能把“r2 前缀 65”误说成全部新增。

新 virgin 测试覆盖各 phase 的 exact planned output、footprint/ACL/lock/actor/visible-key/proof-extra 等，却把从 rev1 PREPARED 直跳 rev2 phase 当正例，因此正是 001–003 缺口。planned 测试有 incomplete/mismatch/pin/terminal negative，却用旧 armed raw 当 dispatched positive（004），缺 tombstone 的 CLEARED positive（007），无真正完整 rollback walk（captured success statuses 只有 append/complete-plan/new-state/terminal 四类）。fact index 只测 fresh/collision/raw tamper，未拒绝 009。bootstrap 5 个 pending crash 用例通过，但继续调用可变 dict 重序列化 oracle（012）。因此 961 数量与打印诚实性 PASS、负例充分性 FAIL。

renderer --check、validator 内建 doc check、validator 的生成文本复现及 disposable 重写均通过；validator 是 renderer/JSON 的消费者，不是独立语义 oracle。QA 的独立 projection、archive/AST/CFC/mutation 探针才是本次不盲信的补充。

## 10. 解除 HOLD 的最低重审门槛

1. 对 A/B/C 只保留一个规范模型：pending 物理活跃面统一 generation+manifest+current pointer；ACTIVE_SWITCHED 旧 crash 表删除 finish/rollback；六字段 frozen90c v1 exact serializer 与 dev2 明确分流。
2. 修复 001–012，并为每条加入可执行负例/正例；phase-edge、terminal monotonicity、独立 previous raw bytes、decoded planned state、完整 output role set、record identity、ordinary/recovery discriminator、fact reservation journal 均须由 oracle 真验，不能只加文字字段。
3. 清理版本/路径/枚举矛盾：r1/2.1/direct 历史文本与 r2/2.2/generation 输出统一；旧 proof journal 去 nullable 或明确 historic upgrade-only；actual90c audit token 贯通 pending→audit；trust registry 独立配置根和 virgin state-root“无副本”写清。
4. 用不可变 revision 实现/测试 bootstrap/migration/cleanup 全链，删除 dummy previous pin；增加 locator 已写 receipt 未写的显式完成/移除 rollback、全 *_WRITE_PENDING 与 ACTIVE_SWITCH_WRITE_PENDING、所有 rollback step、PREPARED+PLANNED_BEFORE_CONSUMPTION 先 journal 后 consume、same-journal resume/consumption 保留。
5. 任何修订都产生新的 unsigned commit；QA 对新精确对象重新做 provenance/projection/工具/961/直接 mutation 复核。只有 static closure 接受后，架构才决定签新 r2 freeze；QA 再复核新 signed/frozen 对象。之后授权的 new runtime SHA 必须真实 fake-root/Windows 重跑 93 IDs；7 BLOCKED 资源另行授权，不能以 static 961 或旧 cfc 41 PASS 替代。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-f0f219ed.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-f0f219ed.json)。
