# AdbFlow P0 BL-02（Item101）pending/recovery 实现报告

| 项 | 值 |
|---|---|
| 分支 | `fix/adbflow-bl02-pending-recovery`（仅本地提交） |
| 实现基线 | `90c5b5f0fec5406e94a8342a12598a680a63aec1` |
| 范围 | Item101 / BL-02：P0 pending、Option A 恢复、纯本地 dispose、UUID/路径、锁清理边界 |
| 权威输入 | 仓库内 `src/adbflow/contract_v2.json`，contract_id `adbflow-phase1-v2-hardened`，schema `2.0` |
| QA 契约基准 | `06cac8ad454021634fa3f6f2b854328540dbd572` 的 QA plan v1.3 接受 `90c5b5f0fec5406e94a8342a12598a680a63aec1` 为契约审阅基准；状态 `QA_CONTRACT_BASELINE_ACCEPTED_PRODUCT_SIGNOFF_PENDING` |
| 审阅整改 | 对应 tp-android-lead 对 `00287e58`/`8cb13cb6`/`5a5cbd9f`/`0739dcaf` 的完整增量复审及最终告警：补齐固定句柄相对目录枚举、list_safe TOCTOU、嵌套回滚失败与 active/history 回读不确定时的 durable facts 对账；本报告随修复提交更新，不改变权威契约、QA 分支或发布门 |
| 当前产品边界 | QA 契约基准已接受，产品 G1/G2 与新 integrated H0 仍未签；未执行真机、生产 ADB、网络、凭据、认证或 API37 生产路径；不宣称产品 PASS、QA 签收或真机放行 |

## 1. 只读契约与审阅结果

- 本轮整改只读核对 QA plan v1.3（`Xiaowei/adbflow-qa-stage1` HEAD `06cac8ad454021634fa3f6f2b854328540dbd572`）以及其接受的 `90c5b5f0` 冻结契约基准；未复制、改写或重签 QA 分支资产。
- `tools/validate_contract_v2.py --self-test` 得到 `SELF_TESTS_OK 23/23`：14 个 operation、46 个 reason、230 条出口行，23 项损坏注入均命中预期断言。
- `tools/render_contract_v2_doc.py --check` 确认 `docs/phase1/contract-v2.md` 与 `contract-v2-candidate-review.md` 均与权威 JSON 生成器一致。
- 未发现会要求停工的双重语义、状态/verified/退出码矛盾。权威 JSON、schema、v1 冻结文件、生成文档及校验/生成工具均未修改；`git diff --quiet -- ...` 返回 0。

## 2. 已落地行为

| 要求 | 实现位置 | 关键行为 |
|---|---|---|
| 运行时唯一权威 | `contracts.py`、`cli.py` | 运行时加载 `contract_v2.json`；严格输出契约规定的 20 个 envelope 字段（含 `contract_id`、`pending_intent_id`），原因、状态、退出码与 allowed verified 均从 v2 派生。 |
| write-ahead pending / arm facts | `workflow.py`、`intents.py`、`state.py` | arm 在最终锁内授权复检后、Popen 之前同步原子落盘；记录为 schema 精确 14 字段、phase=armed、write=false、verified=null、scope=NONE，并保存脱敏 `original_device`。替换后确认失败由 `ArmCommitFailure` 保留本次生成 ID，不执行 Popen；已确认 armed 时在锁内补偿 aborted history。归档 rename 后的 post-assert/fsync/rollback 异常先尝试相对 rename-back；嵌套失败或 active/history 回读抛错时，不得把“读不到”当作不存在。锁内经 durable readback：(a) active 可读，`ARMED_RETAINED`/pending=1；(b) 两类回读均成功且仅 aborted history 可读，`NONE`/archived=true/pending=0；(c) 任一确认回读不确定，利用已确认 history 或 intended 记录重建可恢复 active 并再读，成功读回才报 `ARMED_RETAINED`/pending=1；再次读失败仍保守报告 retained/UUID/device/commit_uncertain，解除故障后 lookup 返回同一 active。若 history 已存在且仅 active 回读失败，恢复后 active+history 可同时存在但不会虚构 archived-only。`IntentStore.archive` 不吞异常，所有路径零 Popen。 |
| Popen 后不可逆事实 | `workflow.py`、`transport.py` | `initiated=true` 返回即固定本次 write=true；随后 mark_dispatched 只做持久化。mark、事实提交、归档、重命名、顺序化、取消、超时和内部异常均不能回滚事实。 |
| Popen 后 marker 零例外 | `workflow.py` | stdout/stderr 的 permission、Connection failed、SUCCESS、空输出或混合文本不参与判决。只有同次两个完整可信 post 观测可给终态；原始文本未绑定时不会成为认证 permission/rejection receipt。 |
| Popen 前拒绝证据 | `workflow.py`、`intents.py` | 只有 transport 明确给出命令/对象绑定的 `authenticated_receipt=command_bound_rejection` 且 initiated=false 才以 rejected 归档；通用文本或 rc0 只走 aborted。 |
| Option A | `intents.py`、`workflow.py` | 持久 pending 无 SSID、目标 digest/tag、新秘密或 target binding 字段。`LiveIntentCapability` 只在当前存活 invocation 内存中绑定设备 key、intent UUID、operation、target bytes 和 ephemeral nonce，离开调用不可复用。 |
| 跨目标/重启/未知 | `workflow.py` | `wifi.connect` 见未决 pending 时不读新 target、不派发、返回 PENDING_INTENT/null；`wifi.recover` 可做诊断性只读采样，但另一目标或同目标新满足都不能确认旧 pending；恢复臂或已派发未知均保持 pending。 |
| 唯一只读 finalizer | `workflow.py`、`intents.py` | 只有 pending 已持久 `verified=true` 时，`wifi.connect` 或 `wifi.recover` 才在锁内归档为 `INTENT_VERIFIED_SATISFIED`，不发起新目标观测或写。 |
| 可信终态事实提交 | `workflow.py`、`intents.py` | 正向先持久 verified=true + observed_transition=true，再归档 verified；可信负向先持久 verified=false 与 scope，再归档 rejected/mismatch。提交失败仍返回已建立的三值事实，并保留 pending；归档前失败不抹除事实。 |
| 纯本地 intent.dispose | `intents.py`、`workflow.py` | 不读 auth、不调用 trust/ADB/transport/设备/凭据。先以 O_EXCL 临时文件 fsync 后 rename 形成完整不可变 local-disposition audit，再按精确原字节清 active slot；崩溃留下 active+完整审计时，`pending`/列表幂等对账。 |
| dispose 结果与审计 | `intents.py` | 顶层 PASS/0、verified=null、scope=LOCAL_INTENT_METADATA、write/transition=false；audit 嵌套原样 original_pending 与 canonical UTF-8 SHA-256，记录零 transport/device/credential/write/auth-check 计数。 |
| 锁/状态提交分离 | `workflow.py`、`locking.py` | `_run_locked` 在 body 固定 outcome 后才尝试释放。释放/CloseHandle 异常只追加 `lock_release_failed`、`lock_ownership_lost`，不换原因、不改 verified/write/device/pending；OS 清理不确定时保留进程 mutex 并拒绝二次盲释放。 |
| canonical root 身份 / handle-relative OS primitives | `state.py`、`auth.py`、`intents.py`、`locking.py` | `SecureStateRoot` 固定根与四个状态目录的 OS 文件 ID/句柄并前后复核。POSIX 的文件打开、锁创建、临时写、rename/replace、unlink/stat 与枚举全部使用固定根/子目录 fd（枚举用新 `O_DIRECTORY|O_NOFOLLOW` fd 的 `listdir(fd)`）。Windows 的锁打开、文件创建/读取、rename/replace、unlink 与枚举全部使用持有目录句柄的 `NtCreateFile`/`NtSetInformationFile`/`NtQueryDirectoryFile` 相对 reparse-aware 原语；`AuthorizationStore.list_safe` 与 `IntentStore.list_safe` 不再对绝对 Path 调 `iterdir`，生产代码盘点后无其它状态目录枚举点。枚举前有确定性 hook、枚举后再复核身份；换链明确抛安全错误而不是返回空列表。竞态后的新建 lock/temp/替换/删除按同一固定句柄清理或恢复原字节；错误只含固定模板。 |
| UUID/路径 | `cli.py`、`state.py`、`intents.py`、`locking.py` | request/pending/user intent-id 仅规范小写 UUIDv4；path 只由 64-hex canonical key、已验证 UUID 和封闭 token 派生。拒绝链接、junction/reparse、根外路径与身份替换；错误不回显可控路径。 |

说明：为保持授权边界，本分支没有把 BL-01 的完整三态观测、BL-03 的 auth epoch RMW、BL-04 的 protected-SSID raw-byte 边界或全 230 行运行时胜出判定一并宣称完成。上述实现只对 BL-02 路径给出对应的最小 v2 运行时投影。

## 3. 可复现断言与缺陷族映射

| 缺陷/审计 ID | 主要断言 |
|---|---|
| `CR-P0-01`、`B4-*`、`QA-P0-POSTDISPATCH-BOOKKEEPING-01` | `DispatchBoundaryTests`：写前 armed 可在 fake ADB handler 内读到；arm 单点 rename 后/post-assert/fsync 后异常均零 Popen，完整补偿确认时 aborted ID/device/pending=0；补偿自身单点异常回滚成功时 active pending=1。嵌套注入覆盖 rename 后 + 回滚 replace 前失败、回滚 post-confirm 失败、回滚 fsync 失败，以及 post-assert/fsync 后 + 回滚 replace 失败。回滚已落 active 后分别注入 `_raw_active`、`_archived` 与成功正控；history-only 后分别注入 active/history/双回读失败与成功正控。每例断言 `ArmCommitFailure.pending_effect/archived_aborted/pending_retained/commit_uncertain`、envelope ID/count/state_commit_failed、解除注入后的下一次 lookup、durable active/history/device/verified 一致且 zero Popen；**readback 不确定从不输出 pending_effect=NONE/count0**。 |
| `B2`、`QA-ARCH-B2-CROSS-TARGET-01` | `OptionARecoveryTests` 与 `LiveIntentCapabilityTests`：持久 JSON 无 target/秘密；exact target 内存 capability；重启后另一目标稳定满足仍 PENDING/null；armed 未知且同目标新满足仍 PENDING；只有已持久 verified=true 可无设备调用 finalize；不同 canonical device 不互档。 |
| `M1`、`CR-M1-*`、`QA-P0-EARLY-REJECT-MARKER-01` | `DispatchBoundaryTests`：Popen 后 permission、Connection failed、SUCCESS、空、混合文本配不可信终态均 OUTCOME_UNKNOWN/write=true/pending/verified=null；文本不能覆盖可信 positive；混合 post 观测为 unknown；Popen 前认证 receipt 与通用文本归档 token 分流。 |
| `M2`、`QA-CONTRACT-M2-REASON-01` | `LocalDispositionTests`：offline、expired、revoked、active、unreachable 五态显式处置均 PASS/0/null；零 transport/verify 调用；auth 文件逐字节不变；嵌套 audit 保持原 write/device/verified；崩溃对账与 journal 失败分流。 |
| `QA-P0-PENDING-ID-PATH-01`、`B4-009/010` | `PendingSchemaAndLiveCapabilityTests`、`LocalDispositionTests`、`PathAndLockFailureTests`、`CanonicalRootIdentityTests`：非规范生成 UUID/坏路径拒绝；确定性 OS-syscall-window 探针覆盖锁打开、删除、临时创建、已有目标替换、archive rename 及 auth/intents 目录枚举。`list_safe` 正常正控返回原记录；最后 precheck 后切换 junction 明确抛 `StateSecurityError("link or reparse")` 且不返回空列表，错误不泄露路径/serial，原树与 foreign snapshot 不变且无锁/temp 残留。 |

测试文件为 `tests/test_bl02_pending_recovery.py`（37 项）与 `tests/test_bl02_root_identity.py`（10 项）。旧测试仅更新了 v2 已改变的名称或期望。mutation 工具的 anchor 随新的 handle-relative lock 与 Popen 分支更新，仍杀死 exit0-as-PASS、缺失 OS lock、sentinel 泄漏三个 mutant。

## 4. 离线证据

执行环境为 Windows 当前工作树、Python 3.14.0、临时 state root、fake transport / fake ADB；无真机、网络、凭据或生产状态访问。平台证据边界如下：

- Windows 的实际锁打开、文件创建/读取、rename/replace、unlink 已使用持有目录句柄上的 NTDLL 相对原语；竞态探针不靠 sleep，在最后 precheck 后的明确 hook 中完成目录 rename+junction，并核对原身份树与 foreign 树的完整文件/字节快照。
- Windows 上父目录或根自身的 rename 会被活动根句柄直接阻止，因此相关测试在 OS 拒绝后断言两树快照不变并提前返回，未在该平台实际完成父/根替换；中间目录替换以及 precheck→syscall 窗口均在 Windows 实际完成。
- 本分支的 `_fsync_directory` 在 Windows 仍是无内核落盘调用的兼容实现；Windows 的 fsync/补偿点测试是在该入口前或真实方法返回后注入固定异常，验证回滚、pending 与出站事实，不构成 Windows 目录持久化 flush 的内核证据。
- POSIX 固定 fd/dir-fd、相对锁打开和恢复/撤销分支已实现，但本机未执行 POSIX runner，需独立 POSIX/QA 复验。

| 命令（均设置 `PYTHONPATH=src`） | rc | 结果 | 耗时 |
|---|---:|---|---:|
| `tools/validate_contract_v2.py --self-test` 与 `tools/render_contract_v2_doc.py --check` | 0 / 0 | 23/23 注入被拒；两份 Markdown 一致 | 1.126 s |
| `-m unittest tests.test_bl02_pending_recovery -q` | 0 | 37 tests，OK | 20.623 s（含启动 21.041 s） |
| `-m unittest tests.test_bl02_root_identity -q` | 0 | 10 tests，OK | 2.638 s（含启动 3.040 s） |
| `-m unittest discover -s tests -p 'test_*.py' -q` | 0 | 132 tests，OK | 45.007 s（含启动 45.453 s） |
| `tools/mutation_checks.py` | 0 | 3/3 mutants KILLED | 3.199 s |
| `git diff --check` 与权威文件 `git diff --quiet` | 0 / 0 | 无空白错误；权威契约/schema/生成文档/校验器零 diff | — |

## 5. 与 BL-03 的最小耦合和合并注意

- BL-02 没有新建锁文件或替代锁；arm、active pending reservation、已持久 verified 的 finalizer、dispose 审计/清 slot 都在现有 `CanonicalLockManager.acquire(serial, wait_ms)` 返回的同一个 `ExclusiveDeviceLock` 内提交。
- BL-03 当前共享 refs/审查树为 `fix/adbflow-bl03-auth-contract` HEAD `734533868cccf44d5e7f188255e9487d3bc455a1`（父提交 `6835b6e7`；独立复审仍需修代码 Must-fix，待修后复审，尚不能作为最终集成完成基线）；本分支没有移动它、没有合入其代码，也没有改写 auth epoch 规则。其 `runtime_contract.py`、`AuthorizationStore.*_locked`/持久 epoch/CAS、`LockOwnershipLost`、`LockReleaseError`、`ExclusiveDeviceLock.fence/assert_owned(expected_key)`、`CanonicalLockManager.pop_cleanup_faults` 与 quarantine 应在集成分支保留；quarantine 也必须走固定句柄相对原语。
- BL-02 应保留的接口是：`SecureStateRoot` 的根/子目录 OS anchor、`lock_path(device_key)`、`open_lock_handle(device_key)`、`remove_created_lock_file(device_key)`、`remove_file(..., expected=...)`、`list_directory(directory)` 及固定根/目录句柄相对原语；`IntentStore.arm` 的 `ArmCommitFailure`（含 `pending_effect`、`pending_retained`、`archived_aborted`、`commit_uncertain` 及 durable readback 对账）、v2 pending/audit、Option A capability/journal；`workflow._run_locked` 的“先固定 outcome、后释放、清理只加诊断”。最终集成应把当前 `lock` 传给 BL-03 要求的 pending/terminal/archive/dispose 锁断言，并把最终 `allows_open_locked`/epoch 复检放在已有锁事务中；不能用新目标观测自动 verified。
- 接口冲突一：BL-03 的 `mark_dispatched(record, now, *, lock=...)`、`record_terminal(..., now=..., lock=...)`、`archive(..., lock=...)`、`dispose(..., lock=...)` 与本分支当前的 `mark_dispatched(record, updated_at=...)`、`record_verification(...)` 及无 lock 参数的内部调用不同。集成时需以 BL-03 的锁参数/signature 为准做单一适配层，同时保留本分支 arm 故障补偿、可信终端的先持久后归档和 journal 对账，不能整文件覆盖 `intents.py`。
- 接口冲突二：BL-03 的 `ExclusiveDeviceLock.release` 在尝试前设 `_released=True`，并在 `finally` 释放进程 mutex，同时把 OS release 失败记入 manager cleanup fault；本分支则要求 OS/CloseHandle 清理不确定时不释放进程 mutex、第二次清理也失败关闭。集成需采用更保守的 BL-03 fence/is_valid 与 BL-02 不确定时 fail-closed 的组合语义，并验证 `_run_locked`/manager cleanup fault 不重复或漏报诊断；不能只取任一实现的释放函数而丢失另一方保证。
- 接口冲突三：BL-03 的 `snapshot_locked/allows_open_locked`/epoch/CAS 必须继续使用同一已有 canonical 锁；`state.py` 应落在 BL-02 的根/子目录 OS identity anchor、POSIX dir-fd、Windows NTDLL handle-relative 打开/替换/删除/枚举与固定句柄 list_safe 之上，再保留 BL-03 严格 DACL/owner 检查与 ACL 优化，避免回退到绝对 Path 或只按字符串 containment。
- 接口对账四：BL-03 当前 `73453386`（基于 `6835b6e7`，仍需修正后复审）的 runtime contract 当前允许 `wifi.connect INTERNAL_ERROR + 合法 archived UUID + pending_effect=NONE + pending_count=0` 的完整补偿对账；其 validator 允许合法 archived compensation 但不亲自核 aborted history。最终集成必须由 BL-02 durable readback 先确认 history 确为 aborted 且 active 不存在，才输出 archived=ID/pending=0；对未确认/active retained 情形显式传 `pending_effect=ARMED_RETAINED` 并核对 active=1 与下一次 lookup，不能依赖宽泛 archived_compensation 条件或报 pending_count=0。两者均不可确认则保持 `commit_uncertain=true`，不得虚构 active/history/PASS。
- 其他热点：`contracts.py/runtime_contract.py`（BL-03 统一 v2 出站校验）、`transport.py`（保留 BL-02 的 `authenticated_receipt` 仅由适配器声明，绝不由文本推断）、`workflow.py`（BL-01 三态与 BL-03 epoch/CAS 交错）、`cli.py`（BL-04 protected-SSID）。BL-02 最终输入 `79e34c9f` 未改 `redaction.py`，其仍是 `REDACTED_SHA256_12`/fallback `REDACTED_KEY`，集成必须合入 BL-03 的严格 `REDACTED_MAP_16`，不能把旧格式作为独立保留口径。`parsers.py` 的手工集成须合并 BL-03 intermediate truth 与 BL-01 `93bc920e8d4ab6687794eeec49b03c6ec505fc1d` tokenizer，不能整文件覆盖任一方。
- 推荐顺序是：先取 BL-03 当前 `73453386`（仍需修正后复审）的共享 runtime validator/auth epoch/fence 核心并保留其对合法 archived compensation 的 row，再合入 BL-01 `93bc920` parser，最后由 BL-02 最终输入 `79e34c9f`（当前 HEAD）的 anchor/NT 相对枚举/嵌套 readback/journal/one-shot 接管 arm、pending、恢复与处置；每一阶段显式传 `pending_effect=ARMED_RETAINED` 或核验 archived history，禁止整文件自动覆盖或宽泛 guessed archived。
- M7 的每安装密钥/HTTP/凭据治理归 BL-03 与 Owner Item132，不在 BL-02 实现或声明；M6 的根身份最终叠加、全部状态入口与 HANDLE/dir-fd/ACL/fence 组合仍须在最终整合对象上由独立 QA 复验，本分支的成功补偿与 readback 单测不等于最终集成签收。

## 6. 未决与发布边界

- QA plan v1.3 已接受 `90c5b5f0` 契约审阅基准，但产品签核仍为 `QA_CONTRACT_BASELINE_ACCEPTED_PRODUCT_SIGNOFF_PENDING`；本报告只提供离线实现与故障注入证据，不关闭 `NOT_COVERED`/P1/BL-03–05 的 QA 门，不宣称 QA 签收、产品 PASS 或真机放行。
- 真实 B3 跨进程 auth revoke/epoch 交错、真实 OS handle CloseHandle 故障内核行为、真实只读 G2、写入与认证仍需在集成 H0 与另行授权下验证。本分支的 CloseHandle 失败测试是受控 OS-lock 替身的确定性单测。
- 本机为 Windows：父目录/根 rename 被活动目录句柄本身阻止，相关测试在 OS 拒绝后提前返回；中间目录和最后 precheck 后的 syscall-window 替换已实测。Windows `_fsync_directory` 仍是兼容 stub，故障注入只证明回滚/事实，不证明内核 flush；POSIX 的 fresh-fd identity 拒绝、锁/写/删 dir-fd 原语已实现但需 POSIX runner 与独立 QA 补 OS 证据。
- 本分支只允许本地提交；交付不 push、不 merge、不改 main、其它 worktree、冻结 v1 或权威契约。
