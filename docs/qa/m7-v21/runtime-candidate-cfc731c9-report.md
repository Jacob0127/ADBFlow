# AdbFlow M7 v2.1 r1 runtime candidate cfc731c9 独立 QA 实跑报告

| 项 | 值 |
|---|---|
| 报告 ID / 日期 | QA-RUNTIME-CANDIDATE-CFC731C9 / 2026-12-30 Asia/Shanghai |
| candidate | branch `Xiaowei/adbflow-v21-m7-runtime`；commit `cfc731c98b16d58d6773869c263410ffb7d8bf30`；tree `bc6fb56757ee2d9df0d608c0c088f51262c00f7e` |
| candidate parent | `5b650c9122ea00ec695f8596ef7fb967d375467a`（权威 freeze，唯一父） |
| QA harness 父基线 | `1176b6ac0db521dc754bdfe45c8f866a0a01114b` |
| harness source bundle SHA-256 | `0c76fe41ad5aae4599e2c653b69ed043b169f628c442f28aed1cdd90d8a06b7a` |
| adapter / QA 执行提交 | `af99867e03c7632f0279668817b6b8aa7cff9153` |
| 精确 archive | Git `core.autocrlf=false archive`；2744320 bytes；SHA-256 `22a12beb1cc4e1f84cec597b72e71ab7366cc8bbead22b4b8c34703e473b7d02` |
| 执行边界 | 仅合成 K/对象、授权 QA 自有 OS 临时根、候选归档真实 Python 公开入口、真实 Windows 文件/OS 锁/子进程；无真实 ADB、设备、网络、凭据、安装状态根 |
| 总门禁 | **FAIL**：41 PASS / 45 FAIL / 7 BLOCKED / 0 NOT_RUN，harness rc=1 |
| 最终范围结论 | cfc731c9 是首个 runtime milestone，但仅 **partial WIP**；不是可验收/可集成的最终 M7 runtime/H0，不签产品 PASS、release、认证或最终 G1/G2 |

## 1. 对象核验与结论

Git 对象独立核验得到 commit、tree、唯一父均与 lead 给定一致。candidate worktree 只读 status 为 clean。QA 以 `git -c core.autocrlf=false archive --format=tar` 从精确 commit 导出到 QA ignored `artifacts/`，再对 86 个 regular member 逐个重算 Git blob SHA-1；预期 86、实际 86、missing 0、extra 0、content mismatch 0。candidate 与 archive 未修改。 QA 执行结束后再做只读 status 时，candidate worktree 已出现并发改动（intents.py、m7_migration.py、state.py、workflow.py、helpers/tests 及新 m7_cleanup.py）；这不是 QA 写入，QA archive 与全部运行仍只针对 ⁋cfc731c98b16d58d6773869c263410ffb7d8bf30⁋ 的不可变已校验 object。后续集成不得把移动工作树当成该精确 archive；需重新钉死新 commit。

架构师已正式裁定 cfc 为 valuable partial WIP，并非可验收/可集成最终 runtime/H0，并要求在 5b65 历史上以新 signed v2.2 r2 处理 virgin provisioning、migration recovery 与 native multi-record journal。本报告不把该裁定当运行时证据；下面的 93 项来自独立 QA adapter 对精确归档的真实调用与实际文件/进程观察，独立确认了该裁定中的主要技术阻断，并发现了额外 fail-open。

独立 QA 结果为 **41 PASS、45 FAIL、7 BLOCKED、0 NOT_RUN，rc=1**。FAIL 或 BLOCKED 均阻断，没有以静态 oracle、开发者测试、架构说明或未执行资源替代 PASS。没有 reachability 检查或 mock 被记作 runtime PASS。

## 2. 精确执行命令、rc 与耗时

| 实际命令（host 路径在证据中脱敏） | rc | 实际结果 |
|---|---:|---|
| `git -c core.autocrlf=false archive --format=tar --prefix=adbflow-m7-cfc…/ -o artifacts/…tar cfc731c98b16d58d6773869c263410ffb7d8bf30` | 0 | 精确 archive，2744320 bytes，SHA-256 22a12beb… |
| QA exact-archive blob verifier | 0 | 86/86 member 与 `git ls-tree -r` blob 一致，candidate worktree clean |
| `py -3.14 -B -m qa.m7_v21.harness --mode selftest --output docs/qa/m7-v21/evidence/harness-selftest-cfc731c9.json` | 0 | 23 PASS / 0 FAIL；仅 `HARNESS_SELF_TEST` |
| `py -3.14 -B -m qa.m7_v21.harness --mode preflight --temp-root <OS-TEMP> --output docs/qa/m7-v21/evidence/windows-preflight-cfc731c9.json` | 0 | 8 PASS / 1 BLOCKED；自有临时根清理成功 |
| `py -3.14 -B -m qa.m7_v21.harness --mode runtime --candidate-root <exact-archive-root> --candidate-sha cfc… --candidate-tree bc6f… --temp-root <OS-TEMP> --adapter qa.m7_v21.adapters.cfc731c9:create --output docs/qa/m7-v21/evidence/runtime-candidate-cfc731c9.json` | 1 | 93 条逐项结果；41 PASS / 45 FAIL / 7 BLOCKED / 0 NOT_RUN；结果耗时合计 84023 ms |

运行时每条 matrix case 由 harness 创建唯一 `m7qa-runtime-…` OS 临时根，真实 adapter 启动一个新的 Python 3.14 子进程，并将 exact-archive `src` 置于 `PYTHONPATH` 首位。worker 验证 `adbflow.__file__` 位于精确归档，任何测试后 harness 只删除该唯一子根。全量运行后 OS TEMP 的 `m7qa-*` leftover 为 0。

Machine evidence：`docs/qa/m7-v21/evidence/runtime-candidate-cfc731c9.json`（93 results，每条含 candidate SHA/tree、harness SHA、domain、P0/P1、fixture、temp-root label、command、seed、rc、expected、actual/evidence、duration）；对象/源码哈希见 `candidate-cfc731c9.json`。报告中的 ❌/⛔ 分别是 FAIL/BLOCKED，不是 skipped。

## 3. 八域实际结果

| 域 | PASS | FAIL | BLOCKED | 范围解读 |
|---|---:|---:|---:|---|
| A 密钥与身份 | 3 | 9 | 0 | HMAC 派生、wrong-key fail-closed、同 key 文件恢复连续通过；first-key provisioning/恢复不可达，零 key、缺 key arm、ACL/ADS 读取与 0-provision journal 是阻断 |
| B HMAC/域/provenance | 7 | 2 | 1 | 向量、域分离、shape、稳定/跨安装、公开秘密扫描、valid auth 投影、迁移弱显示不授权新写通过；IntentStore 接受伪造 trusted metadata 与 weak display，inventory 因真实 ADB/mock 边界 BLOCKED |
| C fact ID/索引 | 2 | 5 | 2 | 真实 1024 条/多进程 UUIDv4 输出及源代码审计通过；持久 ACL index 完全缺失，碰撞 fault seam 与 ENOSPC 同理未提供 |
| D Windows 文件安全 | 6 | 4 | 1 | root-confined 目录、regular 拒绝、junction、hardlink、read-only/真实锁冲突、bad paths 通过；preexisting ACL/ADS/no-handle identity/Windows flush 阻断，symlink 当前权限 BLOCKED |
| E 锁/epoch/并发 | 6 | 4 | 0 | canonical OS lock、跨进程 DEVICE_LOCKED、并发 migration/bootstrap 单胜者、corrupted epoch、死亡释放通过；thin concurrency 不能弥补 provisioning 缺失、ACL root/actor 重绑、stale locator、缺 K list |
| F 原子持久化/崩溃 | 3 | 8 | 3 | raw exact bootstrap、raw-first/capture order、非法 journal 拒绝通过；Windows directory fsync、no immutable raw pin、wrong slot、native cleanup journal、backup consumption 先落、resume 忽略缺失对象、无 rollback 阻断 |
| G 真实 90c bootstrap | 7 | 5 | 0 | exact 255B、显式 QA task、no-auto、唯一 raw、核心中断 raw/manifest/tombstone resume、valid-K 禁 bootstrap、canonical-free receipt 通过；两个实际 crash 窗口不可恢复、dev2 误入 key-free、无 pre-clear reverify、无 rollback、preexisting quarantine 接受 |
| H dispose/迁移/时间/消费 | 7 | 8 | 0 | R1 audit/key-free legacy 分支、迁移弱显示、RFC3339 profile/边界/offset、append-only exact replay、backup continuity 通过；wrong path、no confirmation exception、trust caller self-attest、arbitrary consumption、audit source origin、native cleanup 阻断 |

## 4. 独立确认的阻断缺陷

| QA 缺陷 | 影响 / 最小复现 | 矩阵证据 |
|---|---|---|
| DQ-CFC-001 首个真实 provisioning/恢复不可达 | virgin root 的 `InstallationIdentity.inspect()` 可为 VIRGIN_ELIGIBLE，但公开类没有 provisioning/create/commit 入口，也无 affected journal recovery；这是已签发 v2.2 需要解除的合同死锁在 cfc 的直接体现，不得用自签 proof/新 K backup/seed/fallback | A-KEY-001/003/009/010、E-LOCK-004、A-KEY-011 |
| DQ-CFC-002 K/ACL/路径边界 fail-open | 给 exact32 全零 key 配 commitment 后 derive 成功；无 K 的 IntentStore.arm 接收 shape-valid device；对已有 key 追加 Everyone read 后 derive 仍成功；ADS 附加到 key 后 derive 仍成功；预置 protected root 含 trusted SYSTEM ACE 被接受；路径读仅 pre/post lstat，无 open-handle file identity/root handle | A-KEY-004/005/006/007、D-FS-002/007/010 |
| DQ-CFC-003 provenance/trust 自证 | 用另一合成 K 的 ref/alias/masked 或任意 shape-only ref 直接 IntentStore.arm，会写入 NATIVE_R1 trusted pending；TrustContext registry 与 expected digest 由 caller 提供并被信任；同一 authorization context 可先后处置两个 runtime roots；fresh consumption 对任意非空 bytes 生成新消费，不先验 proof schema/expected digest | B-HMAC-004/006、H-MIG-006、E-LOCK-008、H-CONS-001 |
| DQ-CFC-004 native multi-record journal 缺失 | `IntentStore.arm/commit`、dispose/archive 是分步写 main/locator/history/tombstone，无 closed cleanup journal/planned old-new pair/pins/rollback；native dispose 最终仅见 CLEARED tuple，ROLLBACK_REQUIRED/ROLLED_BACK journal 不存在；main + locator 缺失时 list 虽 fail-closed，但无法授权恢复 | F-DUR-005/009/013/014、H-CLEAN-001/002 |
| DQ-CFC-005 migration 路径与恢复不安全 | migrate 把 r1 pending 写到 `intents/<canonical>.json` 并覆盖原 slot，而非 `intents/<device_ref>.json`；migrate 先落 backup consumption 后写 journal，真实 kill 于二者之间后重试固定 TrustError；ACTIVE_SWITCHED resume 不读 manifest/evidence/consumption，删除 manifest 或 consumption 仍返回同一 pending；journal 无 supplied raw immutable pin；无 pre-switch/rollback | F-DUR-002/004/010/014、H-MIG-003/004、G-BOOT-007 |
| DQ-CFC-006 bootstrap crash windows | 真实 kill 捕获仅 locator 已写/receipt 未写时，resume 报 `partial next-stage output`；active 已删/locator 未删时，resume 报 `active/locator phase ambiguity`；无 rollback。另 dev2 compact weak record 被 key-free bootstrap 接受；已有 unrelated quarantine footprint 未拒绝；初始 dispose 清 active 前未重新从盘验证 pins | G-BOOT-002/007/008/009/011 |
| DQ-CFC-007 Windows durability 与 TOCTOU | `_sync_directory` 在 Windows 直接 return；`atomic_bytes_new` 对最终 target 直接 O_EXCL 写而非隐藏 temp→fsync→rename；新文件崩溃可留 partial committed name；没有 Windows no-follow/handle ID 比较 | D-FS-010/011、F-DUR-006/007 |
| DQ-CFC-008 authority/stale locator 与 keyless read | revoke 后 locator epoch/origin/updated_at 未同步且 IntentStore.list_safe 仍报 pending 健康；缺 K 的 intent.list 返回 INTERNAL_ERROR/0 items，未保留已存 device_ref | E-LOCK-003/007 |
| DQ-CFC-009 fact ID index 缺失 | 多进程 UUIDv4 输出无重复且源码调用 uuid.uuid4，但 `auth/opaque-fact-id-index` 目录/API 不存在，migration/archive IDs 只有内存 reserved set，无跨记录持久碰撞上限/回滚保留 | C-FACT-003/006/007/008/009 |
| DQ-CFC-010 局部响应/审计错误 | 缺 confirmation 的 public service execute/envelope 未返回 INVALID_REQUEST/NOT_RUN/40，而触发未受控 ContractViolation missing pending id；migrated 90c 的 local audit 把 source origin 错标 LEGACY_2_0_MIGRATED | H-MIG-002、H-PUB-001 |

### 4.1 已实际成立的正面证据

下列不是产品通过，而是 cfc 已实现且在 QA 范围真正可运行的部分：HMAC/device_ref/commitment/alias/masked 独立向量与跨安装分离；wrong exact32 commitment mismatch、key-only/verifier-only fail-closed；OS CSPRNG UUIDv4 1024 条/多进程输出及源码来源；regular/junction/hardlink/read-only 拒绝；真实跨进程 no-share lock contention 与权限死亡后 OS 释放；并发 migration 和 bootstrap 各只一胜者；冻结 255B raw 精确表示、raw-first 文件顺序；raw/manifest/tombstone 期间普通 kill 后可显式恢复；valid K 禁止 key-free bootstrap；RFC3339 1–6 位、UTC 微秒、offset、0001/9999 边界；append-only exact replay 与 wrong bytes/cross journal 拒绝；同 key+commitment 手动文件恢复保持 ref。完整 41 ID 从结果表 PASS 行可审计。

## 5. 52 项非 PASS 的当前分类

- **45 FAIL**：逐项对应上方 DQ-CFC 缺陷，以及真实 probe 确认的缺失能力（persistent fact index、rollback、immutable raw pin、provisioning 等）。任何 rejection 都不是 PASS；任何缺失也不是可选。
- **7 BLOCKED**：非候选通过的替代项，见下表。
- **0 NOT_RUN**：93 个 ID 均进入真实 worker 调用或针对真实公开 API/文件进行缺失/不可达探针。缺 provisioning API 等场景是执行后确认不可达而计 FAIL/BLOCKED，不是省略执行。

| BLOCKED ID | 原因 | 解除所需最小资源 |
|---|---|---|
| B-HMAC-005 | inventory 实际 transport 不能用真实 ADB；题设同时禁止 mock 替代 runtime 完成 | lead 指定可接受的纯 inventory projection 真实公开入口或授权 synthetic transport 作为正式 QA seam；当前不得计 PASS |
| C-FACT-004/005 | 无公开 RNG collision fault seam，不能安全让真实 RNG 命中 8 个 reserved UUID | QA-owned adapter 在实际 `uuid.uuid4` call boundary 注入计划，不修改候选且不泄熵 |
| D-FS-004 | 当前 os.symlink WinError 1314 | 隔离 QA 账户获 Windows Developer Mode 或 SeCreateSymbolicLinkPrivilege，并交付 runtime seam |
| F-DUR-007 | 无受权 short-write fault seam | OS/filesystem short-write fault adapter，不 patch/弱化候选写代码 |
| F-DUR-008 | 无授权隔离 ENOSPC/配额资源 | Owner 授权的隔离 QA 卷或配额；不得填真实状态盘 |
| F-DUR-011 | 无授权 VM/volume 断电与存储乱序观测 | Owner 授权隔离 VM 或可切断 QA 假卷；进程 kill 不替代 |

## 6. OS 原语源码审查（精确归档，只读）

- `state.py`：`_is_linklike` 是 pre/post path lstat/reparse 检查；`read_bytes` 每次读未验证受保护 file DACL/ADS 或 open-handle file identity；`_windows_dacl_state` 把 SYSTEM/Administrators 作为 trusted allow，因而 preexisting protected ACL 可不收敛为 current-user only；`_restrict_acl/_restrict_file_acl` 仅在新写入/显式 tighten 时调用；`atomic_bytes` 有同目录随机 temp、O_EXCL、file fsync、replace，但 Windows `_sync_directory` 直接 return；`atomic_bytes_new` 直接打开最终 target；`remove_file` 同样是 path-based pre-check/unlink。
- `locking.py`：`_WindowsFileLock` 用 CreateFileW OPEN_ALWAYS、share=0、OPEN_REPARSE_POINT；实际两进程测试返回 DEVICE_LOCKED 且 holder 死亡后新 lock 可获；实现未对既有 lock path 的 ACL/ADS/hardlink 做独立 strict 检查，也没有持久 fence 文件，只保留进程内 handle/fence。真实竞争证据成立，不把它扩张为完整 lock-path 安全通过。
- `transport.py`：只做源码审查，未调用 ADB/Popen/目标进程。Windows admission 在 Popen 前设 CREATE_SUSPENDED，在 admission 成功、再次检查 cancel 后才调用 ntdll NtResumeProcess；resume_commit 失败保留已派发事实保守路径。此源码性质未计入本 93 项 runtime PASS，也未授权真实 ADB。
- `m7.py`：commitment/device_ref/display 字节域与冻结向量一致；`new_opaque_uuid4` 直接循环 `uuid.uuid4()`，Python 文档语义由 os.urandom 提供，最多 8 次，shape/version/variant 检查正确；未实现 persistent index/provisioning。
- `m7_trust.py` 与 `m7_migration.py` / `m7_legacy.py`：正常 closed-schema 子集检查/部分 clock 和 append-only replay 有真实通过；但 caller registry/digest 未绑定独立 production ACL root，fresh consume 无 proof 校验，migration 的 planned journal/pin/rollback 缺失由真实杀进程/删 pinned output 证实。
- `runtime_schema.py`：严格 RFC3339 regex、UTC astimezone、OverflowError 受控、closed JSON subset；H-TIME-001/002/003 实际通过。

## 7. 93 个稳定 test ID 的最终结果

| Test ID | P | Domain | Final status | rc | ms | Actual reason / observation |
|---|---|---|---|---:|---:|---|
| A-KEY-001 | P0 | A | FAIL | 0 | 458 | CONTRACT_FEASIBILITY_FIRST_KEY_PROVISIONING_UNREACHABLE |
| A-KEY-002 | P1 | A | PASS | 0 | 486 | OBSERVED |
| A-KEY-003 | P0 | A | FAIL | 0 | 552 | CREATE_IF_ABSENT_PROVISION_ENTRY_ABSENT |
| A-KEY-004 | P0 | A | FAIL | 0 | 608 | INTENT_ARM_ADMITTED_WITHOUT_KEY |
| A-KEY-005 | P0 | A | FAIL | 0 | 1404 | ALL_ZERO_GENERIC_KEY_ACCEPTED |
| A-KEY-006 | P0 | A | FAIL | 0 | 495 | KEY_FILE_ACL_NOT_RECHECKED_ON_READ |
| A-KEY-007 | P0 | A | FAIL | 0 | 821 | ADS_ON_KEY_ACCEPTED |
| A-KEY-008 | P0 | A | PASS | 0 | 822 | OBSERVED |
| A-KEY-009 | P0 | A | FAIL | 0 | 362 | VIRGIN_PROVISIONING_JOURNAL_ENTRY_UNIMPLEMENTED |
| A-KEY-010 | P0 | A | FAIL | 0 | 618 | AUTHORIZED_JOURNAL_RECOVERY_ENTRY_ABSENT |
| A-KEY-011 | P0 | A | FAIL | 0 | 576 | PRE_R1_UPGRADE_UNIMPLEMENTED_CONSUMPTION_ONLY |
| A-KEY-012 | P0 | A | PASS | 0 | 866 | OBSERVED |
| B-HMAC-001 | P0 | B | PASS | 0 | 299 | OBSERVED |
| B-HMAC-002 | P0 | B | PASS | 0 | 821 | OBSERVED |
| B-HMAC-003 | P0 | B | PASS | 0 | 895 | OBSERVED |
| B-HMAC-004 | P0 | B | FAIL | 0 | 647 | FORGED_DEVICE_ADMITTED_AS_NATIVE_R1_TRUSTED_METADATA |
| B-HMAC-005 | P0 | B | BLOCKED | 0 | 492 | INVENTORY_ENTRY_REQUIRES_TRANSPORT_PROVIDER_AND_REAL_ADB_OR_MOCK_IS_FORBIDDEN |
| B-HMAC-006 | P0 | B | FAIL | 0 | 966 | SHAPE_ONLY_OR_PLACEHOLDER_COMBINATION_ADMITTED |
| B-HMAC-007 | P0 | B | PASS | 0 | 1369 | PUBLIC_SURFACES_CLEAN |
| B-HMAC-008 | P0 | B | PASS | 0 | 578 | OBSERVED |
| B-HMAC-009 | P0 | B | PASS | 0 | 1118 | OBSERVED |
| B-HMAC-010 | P1 | B | PASS | 0 | 887 | OBSERVED |
| C-FACT-001 | P1 | C | PASS | 0 | 1560 | OBSERVED |
| C-FACT-002 | P0 | C | PASS | 0 | 1462 | OBSERVED |
| C-FACT-003 | P0 | C | FAIL | 0 | 495 | PERSISTENT_OPAQUE_FACT_ID_INDEX_UNIMPLEMENTED |
| C-FACT-004 | P0 | C | BLOCKED | 0 | 352 | NO_PUBLIC_FAULT_INJECTION_SEAM_FOR_RNG_COLLISION_SCHEDULE |
| C-FACT-005 | P0 | C | BLOCKED | 0 | 353 | NO_PUBLIC_FAULT_INJECTION_SEAM_FOR_RNG_EXHAUSTION |
| C-FACT-006 | P0 | C | FAIL | 0 | 1156 | ACL_FACT_ID_INDEX_MISSING |
| C-FACT-007 | P0 | C | FAIL | 0 | 1035 | ACL_FACT_ID_INDEX_MISSING |
| C-FACT-008 | P0 | C | FAIL | 0 | 467 | COMMITTED_FACT_ID_UNIQUENESS_INDEX_ABSENT_CROSS_DOMAIN_REUSE_UNPROVABLE |
| C-FACT-009 | P0 | C | FAIL | 0 | 1593 | CONCURRENT_OUTPUTS_UNIQUE_BUT_PERSISTENT_INDEX_UNIMPLEMENTED |
| D-FS-001 | P0 | D | PASS | 0 | 435 | OBSERVED |
| D-FS-002 | P0 | D | FAIL | 0 | 1727 | TRUSTED_SYSTEM_OR_ADMIN_ACL_ACCEPTED_ON_PREEXISTING_PROTECTED_ROOT |
| D-FS-003 | P0 | D | PASS | 0 | 479 | OBSERVED |
| D-FS-004 | P0 | D | BLOCKED | 0 | 299 | OS_SYMLINK_PRIVILEGE_BLOCKED |
| D-FS-005 | P0 | D | PASS | 0 | 496 | OBSERVED |
| D-FS-006 | P0 | D | PASS | 0 | 487 | OBSERVED |
| D-FS-007 | P0 | D | FAIL | 0 | 476 | ADS_ON_KEY_FILE_IGNORED_BY_READ_VALIDATION |
| D-FS-008 | P0 | D | PASS | 0 | 691 | OBSERVED |
| D-FS-009 | P0 | D | PASS | 0 | 434 | OBSERVED |
| D-FS-010 | P0 | D | FAIL | 0 | 301 | NO_OPEN_HANDLE_IDENTITY_OR_ROOT_HANDLE_CONFINEMENT |
| D-FS-011 | P1 | D | FAIL | 0 | 430 | WINDOWS_DIRECTORY_FLUSH_DISABLED_AND_NEW_FILE_DIRECT_TARGET |
| E-LOCK-001 | P0 | E | PASS | 0 | 571 | OBSERVED |
| E-LOCK-002 | P0 | E | PASS | 0 | 592 | OBSERVED |
| E-LOCK-003 | P0 | E | FAIL | 0 | 1459 | STALE_LOCATOR_AND_PENDING_LISTED_HEALTHY_AFTER_AUTHORITY_REVOKE |
| E-LOCK-004 | P0 | E | FAIL | 0 | 302 | CONCURRENT_PROVISION_CANNOT_RUN_BECAUSE_PUBLIC_PROVISION_ENTRY_ABSENT |
| E-LOCK-005 | P0 | E | PASS | 0 | 1449 | OBSERVED |
| E-LOCK-006 | P0 | E | PASS | 0 | 1419 | OBSERVED |
| E-LOCK-007 | P0 | E | FAIL | 0 | 1395 | MISSING_KEY_INTENT_LIST_DOES_NOT_RETURN_STORED_DEVICE_REF |
| E-LOCK-008 | P1 | E | FAIL | 0 | 1585 | SAME_AUTHORIZATION_CONTEXT_REUSED_ACROSS_TWO_RUNTIME_ROOTS |
| E-LOCK-009 | P0 | E | PASS | 0 | 582 | OBSERVED |
| E-LOCK-010 | P0 | E | PASS | 0 | 701 | OBSERVED |
| F-DUR-001 | P0 | F | PASS | 0 | 1070 | OBSERVED |
| F-DUR-002 | P0 | F | FAIL | 0 | 978 | NO_SUPPLIED_RAW_JOURNAL_AND_IMMUTABLE_COMMITTED_PIN_SEAM |
| F-DUR-003 | P0 | F | PASS | 0 | 959 | OBSERVED |
| F-DUR-004 | P0 | F | FAIL | 0 | 1031 | MIGRATED_PENDING_WRITTEN_TO_CANONICAL_INTERNAL_SLOT_NOT_DEVICE_REF_SLOT |
| F-DUR-005 | P0 | F | FAIL | 0 | 1173 | NATIVE_DISPOSE_HAS_NO_MULTI_RECORD_CLEANUP_JOURNAL_OR_ROLLBACK_PHASES |
| F-DUR-006 | P0 | F | FAIL | 0 | 286 | WINDOWS_DIRECTORY_FLUSH_IS_NOOP |
| F-DUR-007 | P0 | F | BLOCKED | 0 | 293 | NO_AUTHORIZED_PUBLIC_SHORT_WRITE_FAULT_SEAM |
| F-DUR-008 | P0 | F | BLOCKED | 0 | 278 | NO_AUTHORIZED_ISOLATED_ENOSPC_QUOTA_RESOURCE |
| F-DUR-009 | P0 | F | FAIL | 0 | 1399 | ONLY_BOOTSTRAP_RAW_WINDOW_EXECUTED; PROVISIONING_MIGRATION_OTHER_PHASES_AND_CLEANUP_RECOVERY_UNAVAILABLE |
| F-DUR-010 | P0 | F | FAIL | 0 | 1762 | BACKUP_CONSUMPTION_PERSISTS_BEFORE_JOURNAL_AND_STRANDS_RETRY |
| F-DUR-011 | P0 | F | BLOCKED | 0 | 286 | NO_AUTHORIZED_ISOLATED_POWER_CUT_OR_STORAGE_REORDER_RESOURCE |
| F-DUR-012 | P0 | F | PASS | 0 | 1671 | OBSERVED |
| F-DUR-013 | P0 | F | FAIL | 0 | 1089 | BOOTSTRAP_IDEMPOTENCE_OBSERVED_BUT_REQUIRED_PROVISIONING_PRE_SWITCH_CLEANUP_RECOVERY_ABSENT |
| F-DUR-014 | P1 | F | FAIL | 0 | 1166 | EXPLICIT_ROLLBACK_ENTRY_UNIMPLEMENTED |
| G-BOOT-001 | P0 | G | PASS | 0 | 978 | OBSERVED |
| G-BOOT-002 | P1 | G | FAIL | 0 | 1103 | DEV_2_0_COMPACT_FIXTURE_ADMITTED_TO_KEY_FREE_BOOTSTRAP |
| G-BOOT-003 | P0 | G | PASS | 0 | 963 | OBSERVED |
| G-BOOT-004 | P0 | G | PASS | 0 | 489 | OBSERVED |
| G-BOOT-005 | P0 | G | PASS | 0 | 1137 | OBSERVED |
| G-BOOT-006 | P0 | G | PASS | 0 | 910 | OBSERVED |
| G-BOOT-007 | P0 | G | FAIL | 0 | 984 | NO_PERSISTED_OUTPUT_REVERIFY_OR_RAW_JOURNAL_PIN_BEFORE_ACTIVE_CLEAR |
| G-BOOT-008 | P0 | G | FAIL | 0 | 6058 | INTERRUPTED_BOOTSTRAP_RESUME_FAILED |
| G-BOOT-009 | P0 | G | FAIL | 0 | 1058 | BOOTSTRAP_ROLLBACK_ENTRY_UNIMPLEMENTED |
| G-BOOT-010 | P0 | G | PASS | 0 | 1017 | OBSERVED |
| G-BOOT-011 | P0 | G | FAIL | 0 | 1060 | PREEXISTING_QUARANTINE_FOOTPRINT_NOT_REJECTED |
| G-BOOT-012 | P0 | G | PASS | 0 | 960 | OBSERVED |
| H-MIG-001 | P0 | H | PASS | 0 | 1448 | OBSERVED |
| H-MIG-002 | P1 | H | FAIL | 0 | 719 | MISSING_CONFIRMATION_PUBLIC_OUTCOME_NOT_CONTROLLED_INVALID_REQUEST |
| H-MIG-003 | P0 | H | FAIL | 0 | 1000 | MIGRATED_PENDING_PLACED_AT_CANONICAL_INTERNAL_PATH_INSTEAD_OF_DEVICE_REF_PATH |
| H-MIG-004 | P0 | H | FAIL | 0 | 1031 | DEV20_FACTS_PRESERVED_BUT_WRONG_ACTIVE_PATH |
| H-MIG-005 | P0 | H | PASS | 0 | 1047 | OBSERVED |
| H-MIG-006 | P0 | H | FAIL | 0 | 465 | TRUST_REGISTRY_AND_DIGEST_SELF_ATTESTED_BY_CALLER_WITHOUT_INDEPENDENT_ACL_PRODUCTION_REGISTRY_BINDING |
| H-TIME-001 | P0 | H | PASS | 0 | 324 | OBSERVED |
| H-TIME-002 | P0 | H | PASS | 0 | 360 | OBSERVED |
| H-TIME-003 | P0 | H | PASS | 0 | 301 | OBSERVED |
| H-CONS-001 | P0 | H | FAIL | 0 | 485 | FRESH_SUBJECT_CONSUMPTION_ACCEPTS_ARBITRARY_NONEMPTY_BYTES_WITHOUT_PROOF_SCHEMA_OR_EXPECTED_DIGEST |
| H-CONS-002 | P0 | H | PASS | 0 | 512 | OBSERVED |
| H-PUB-001 | P0 | H | FAIL | 0 | 2260 | MIGRATED_90C_LOCAL_AUDIT_MISLABELS_SOURCE_ORIGIN_AS_LEGACY_2_0 |
| H-CLEAN-001 | P0 | H | FAIL | 0 | 881 | NATIVE_CLEANUP_EXPOSES_ONLY_CLEARED_TUPLE_WITHOUT_JOURNAL_OR_PHASE_PROGRESSION |
| H-CLEAN-002 | P0 | H | FAIL | 0 | 1033 | BOOTSTRAP_PIN_REJECTION_OBSERVED_BUT_NATIVE_R1_CLEANUP_JOURNAL_AND_ROLLBACK_PINS_UNIMPLEMENTED |
| H-KEY-001 | P0 | H | PASS | 0 | 1076 | OBSERVED |

## 8. 最终门禁意见

本报告支持的唯一结论是：**cfc731c9 是已真实运行并暴露多项 P0 缺陷的首个 partial WIP milestone，当前 QA 总门禁 FAIL**。它不是最终 runtime、不是最终 integrated H0、不是产品 PASS、不是 release/certification，不推荐合入最终基线。架构已指出的 v2.2 r2 合同/实现方向（独立 virgin profile、planned/append-only immutable journal、migration 全阶段 recovery/rollback、native pending 全生命周期 multi-record journal）是必要条件，但新版本仍须从精确 SHA 重新运行本 harness 与完整门禁；本报告的 PASS 不得继承到 v2.2。

后续必须先修复 DQ-CFC-001..010 与 7 个资源 BLOCKED，再由 lead 钉死新的 exact signed contract/runtime/integrated P0 对象。协调者向 lead/架构师/PM 决定合同与实现修正；QA 不对外发送消息，不修改 candidate，不签最终结论。
