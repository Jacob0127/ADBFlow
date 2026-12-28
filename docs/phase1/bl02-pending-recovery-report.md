# AdbFlow P0 BL-02（Item101）pending/recovery 实现报告

| 项 | 值 |
|---|---|
| 分支 | `fix/adbflow-bl02-pending-recovery`（仅本地提交） |
| 实现基线 | `90c5b5f0fec5406e94a8342a12598a680a63aec1` |
| 范围 | Item101 / BL-02：P0 pending、Option A 恢复、纯本地 dispose、UUID/路径、锁清理边界 |
| 权威输入 | 仓库内 `src/adbflow/contract_v2.json`，contract_id `adbflow-phase1-v2-hardened`，schema `2.0` |
| QA 契约基准 | `06cac8ad454021634fa3f6f2b854328540dbd572` 的 QA plan v1.3 接受 `90c5b5f0fec5406e94a8342a12598a680a63aec1` 为契约审阅基准；状态 `QA_CONTRACT_BASELINE_ACCEPTED_PRODUCT_SIGNOFF_PENDING` |
| 审阅整改 | 对应 tp-android-lead 对 `00287e58` 的两项 Must-fix 阻塞项；本报告随修复提交更新，不改变权威契约、QA 分支或发布门 |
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
| write-ahead pending / arm facts | `workflow.py`、`intents.py` | arm 在最终锁内授权复检后、Popen 之前同步原子落盘；记录为 schema 精确 14 字段、phase=armed、write=false、verified=null、scope=NONE，并保存脱敏 `original_device`。替换后确认失败由 `ArmCommitFailure` 保留本次生成 ID，不执行 Popen；已确认 armed 时在仍持有的锁内补偿归档到 aborted history，只有补偿成功才报 pending=0。补偿失败或无法确认时 fail-closed，返回真实 intent ID、pending=1/state_commit_failed=true；替换前失败才报无 durable pending。 |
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
| canonical root 身份 | `state.py`、`locking.py` | `SecureStateRoot` 构造时固定根本身及 `auth/locks/intents/intent-history` 四个目录的 OS 文件 ID，并持有 OS 句柄防止身份复用；每次操作前后重新验证完整祖先链、根路径未重定向、根与目标目录身份一致。POSIX 的文件打开、临时写、rename/replace、unlink/stat 使用固定根 fd 的相对 no-follow 操作；Windows 以 reparse-aware OS 句柄打开文件，根/子目录句柄固定身份。Windows 活动根句柄还阻止父目录或根节点被重命名替换；中间目录 junction/普通新目录替换分别命中 reparse/identity 拒绝。锁文件 open 前后同样校验固定 lock 目录。错误只含固定模板。 |
| UUID/路径 | `cli.py`、`state.py`、`intents.py`、`locking.py` | request/pending/user intent-id 仅规范小写 UUIDv4；path 只由 64-hex canonical key、已验证 UUID 和封闭 token 派生。拒绝链接、junction/reparse、根外路径与身份替换；错误不回显可控路径。 |

说明：为保持授权边界，本分支没有把 BL-01 的完整三态观测、BL-03 的 auth epoch RMW、BL-04 的 protected-SSID raw-byte 边界或全 230 行运行时胜出判定一并宣称完成。上述实现只对 BL-02 路径给出对应的最小 v2 运行时投影。

## 3. 可复现断言与缺陷族映射

| 缺陷/审计 ID | 主要断言 |
|---|---|
| `CR-P0-01`、`B4-*`、`QA-P0-POSTDISPATCH-BOOKKEEPING-01` | `DispatchBoundaryTests`：写前 armed 可在 fake ADB handler 内读到；arm 在 os.replace 后、`_assert_file` 后、目录 fsync 后逐点单次抛错时均零 Popen，并验证 aborted history 补偿后的 ID/device/pending=0；补偿不可确认时保留真实 active ID/pending=1；替换前失败才报 pending=0/ID=null。还覆盖 mark_dispatched 抛错与 rename 后抛错、verified fact commit 失败、archive rename 前/后失败、lock release 抛错、内部观测异常、CLI 可选字段序列化失败回落。 |
| `B2`、`QA-ARCH-B2-CROSS-TARGET-01` | `OptionARecoveryTests` 与 `LiveIntentCapabilityTests`：持久 JSON 无 target/秘密；exact target 内存 capability；重启后另一目标稳定满足仍 PENDING/null；armed 未知且同目标新满足仍 PENDING；只有已持久 verified=true 可无设备调用 finalize；不同 canonical device 不互档。 |
| `M1`、`CR-M1-*`、`QA-P0-EARLY-REJECT-MARKER-01` | `DispatchBoundaryTests`：Popen 后 permission、Connection failed、SUCCESS、空、混合文本配不可信终态均 OUTCOME_UNKNOWN/write=true/pending/verified=null；文本不能覆盖可信 positive；混合 post 观测为 unknown；Popen 前认证 receipt 与通用文本归档 token 分流。 |
| `M2`、`QA-CONTRACT-M2-REASON-01` | `LocalDispositionTests`：offline、expired、revoked、active、unreachable 五态显式处置均 PASS/0/null；零 transport/verify 调用；auth 文件逐字节不变；嵌套 audit 保持原 write/device/verified；崩溃对账与 journal 失败分流。 |
| `QA-P0-PENDING-ID-PATH-01`、`B4-009/010` | `PendingSchemaAndLiveCapabilityTests`、`LocalDispositionTests`、`PathAndLockFailureTests`、`CanonicalRootIdentityTests`：非规范生成 UUID 不落路径；坏 UUID/路径形状在 parse 阶段 INVALID_REQUEST 且零状态/ADB；history/pending/lock reparse 项和替换竞态拒绝且根外零写入；构造后替换根父目录/根自身/四个中间目录时，原树与重定向树快照均零变化，POSIX/可替换平台验证 identity 变化拒绝，Windows 活动根句柄直接阻止根/父目录替换。 |

测试文件为 `tests/test_bl02_pending_recovery.py`（33 项）与 `tests/test_bl02_root_identity.py`（4 项）。旧测试仅更新了 v2 已改变的名称或期望：`VERIFY_UNAVAILABLE → OBSERVATION_UNAVAILABLE`、截断 post receipt 保持 unknown、Popen 后文本不再早归档、无同次能力时旧 pending 不自动 verified、dispose 使用 `LOCAL_DISPOSITION_RECORDED`。mutation 工具的 anchor 随 Popen 新分支更新，仍杀死 exit0-as-PASS、缺失 OS lock、sentinel 泄漏三个 mutant。

## 4. 离线证据

执行环境为 Windows 当前工作树、Python 3.14.0、临时 state root、fake transport / fake ADB；无真机、网络、凭据或生产状态访问。Windows 上相邻目录的 Rename 即使目标句柄允许共享删除也会被活动根/目录句柄阻止；因此父目录与根替换测试同时断言 OS 拒绝与两树快照不变，中间目录替换则实际完成替换后由 identity/reparse 检查拒绝。POSIX 的固定根 fd/dir-fd 路径按源码分支执行，但本机没有 POSIX 执行证据。

| 命令（均设置 `PYTHONPATH=src`） | rc | 结果 | 耗时 |
|---|---:|---|---:|
| `tools/validate_contract_v2.py --self-test` 与 `tools/render_contract_v2_doc.py --check` | 0 / 0 | 23/23 注入被拒；两份 Markdown 一致 | 1.696 s |
| `-m unittest tests.test_bl02_pending_recovery -q` | 0 | 33 tests，OK | 18.406 s（含启动 18.836 s） |
| `-m unittest tests.test_bl02_root_identity -q` | 0 | 4 tests，OK | 1.137 s（含启动 1.481 s） |
| `-m unittest discover -s tests -p 'test_*.py' -q` | 0 | 122 tests，OK | 41.874 s（含启动 42.327 s） |
| `tools/mutation_checks.py` | 0 | 3/3 mutants KILLED | 3.626 s |
| `git diff --check` 与权威文件 `git diff --quiet` | 0 / 0 | 无空白错误；权威契约/schema/生成文档/校验器零 diff | — |

## 5. 与 BL-03 的最小耦合和合并注意

- BL-02 没有新建锁文件或替代锁；arm、active pending reservation、已持久 verified 的 finalizer、dispose 审计/清 slot 都在现有 `CanonicalLockManager.acquire(serial, wait_ms)` 返回的同一个 `ExclusiveDeviceLock` 内提交。
- BL-03 已独立交付 `fix/adbflow-bl03-auth-contract` HEAD `88325be26e4ac4e883e87a5e714b269e96f116ed`；本分支没有移动它、没有把其代码合入，也没有改写 auth epoch 规则。其新增的 `runtime_contract.py`、`AuthorizationStore.*_locked`/持久 epoch、`LockOwnershipLost`、`LockReleaseError`、`ExclusiveDeviceLock.fence/assert_owned(expected_key)` 与 `CanonicalLockManager.pop_cleanup_faults` 应在集成分支保留。
- BL-02 应保留的接口是：`SecureStateRoot` 的根/子目录 OS anchor、`lock_path(device_key)`、`remove_file(..., expected=...)` 及固定根相对操作；`IntentStore.arm` 的 `ArmCommitFailure` 补偿语义、v2 pending/audit、Option A capability/journal；`workflow._run_locked` 的“先固定 outcome、后释放、清理只加诊断”。最终集成应把当前 `lock` 传给 BL-03 要求的 pending/terminal/archive/dispose 锁断言，并把最终 `allows_open_locked`/epoch 复检放在已有锁事务中；不能用新目标观测自动 verified。
- 接口冲突一：BL-03 的 `mark_dispatched(record, now, *, lock=...)`、`record_terminal(..., now=..., lock=...)`、`archive(..., lock=...)`、`dispose(..., lock=...)` 与本分支当前的 `mark_dispatched(record, updated_at=...)`、`record_verification(...)` 及无 lock 参数的内部调用不同。集成时需以 BL-03 的锁参数/signature 为准做单一适配层，同时保留本分支 arm 故障补偿、可信终端的先持久后归档和 journal 对账，不能整文件覆盖 `intents.py`。
- 接口冲突二：BL-03 的 `ExclusiveDeviceLock.release` 在尝试前设 `_released=True`，并在 `finally` 释放进程 mutex，同时把 OS release 失败记入 manager cleanup fault；本分支则要求 OS/CloseHandle 清理不确定时不释放进程 mutex、第二次清理也失败关闭。集成需采用更保守的 BL-03 fence/is_valid 与 BL-02 不确定时 fail-closed 的组合语义，并验证 `_run_locked`/manager cleanup fault 不重复或漏报诊断；不能只取任一实现的释放函数而丢失另一方保证。
- 接口冲突三：BL-03 对 `state.py` 增加了严格 DACL 读取优化/既有 `remove_file`，但其基线仍以可重定向 Path 为核心；集成必须保留 BL-02 的根/子目录 OS identity anchor 与 dir-fd/reparse 复核，再叠加 BL-03 的 ACL 优化，避免回退到只按 Path 字符串 containment。
- 其他热点：`contracts.py`（BL-03 `runtime_contract.py` 统一 v2 出站校验）、`transport.py/parsers.py`（BL-01/BL-03 观测分类，同时保留 BL-02 的 `authenticated_receipt` 声明仅来自适配器、绝不由文本子串推断）、`workflow.py`（BL-01 三态与 BL-03 epoch 交错）、`cli.py`（BL-04 protected-SSID）。建议以 BL-03 的 v2 runtime/auth epoch 为底座，叠加 BL-02 根固定、arm 补偿、Option A 与 journal，再逐接口适配并同时运行两分支测试。

## 6. 未决与发布边界

- QA plan v1.3 已接受 `90c5b5f0` 契约审阅基准，但产品签核仍为 `QA_CONTRACT_BASELINE_ACCEPTED_PRODUCT_SIGNOFF_PENDING`；本报告只提供离线实现与故障注入证据，不关闭 `NOT_COVERED`/P1/BL-03–05 的 QA 门，不宣称 QA 签收、产品 PASS 或真机放行。
- 真实 B3 跨进程 auth revoke/epoch 交错、真实 OS handle CloseHandle 故障内核行为、真实只读 G2、写入与认证仍需在集成 H0 与另行授权下验证。本分支的 CloseHandle 失败测试是受控 OS-lock 替身的确定性单测。
- 本机为 Windows：父目录/根 rename 被活动目录句柄本身阻止；中间目录替换和 junction 已在 Windows 实测。POSIX 的 fresh-fd identity 拒绝与 dir-fd 相对操作已实现但需在 POSIX runner/独立 QA 补实机 OS 证据。
- 本分支只允许本地提交；交付不 push、不 merge、不改 main、其它 worktree、冻结 v1 或权威契约。
