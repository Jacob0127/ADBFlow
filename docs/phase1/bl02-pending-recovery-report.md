# AdbFlow P0 BL-02（Item101）pending/recovery 实现报告

| 项 | 值 |
|---|---|
| 分支 | `fix/adbflow-bl02-pending-recovery`（仅本地提交） |
| 实现基线 | `90c5b5f0fec5406e94a8342a12598a680a63aec1` |
| 范围 | Item101 / BL-02：P0 pending、Option A 恢复、纯本地 dispose、UUID/路径、锁清理边界 |
| 权威输入 | 仓库内 `src/adbflow/contract_v2.json`，contract_id `adbflow-phase1-v2-hardened`，schema `2.0` |
| 当前产品边界 | 独立 QA `PENDING_NOT_SIGNED`；未执行真机、生产 ADB、网络、凭据、认证或 API37 生产路径；不宣称产品 PASS 或缺陷已由 QA 关闭 |

## 1. 只读契约与审阅结果

- 实现前只读加载权威 JSON、生成文档投影、候选审阅报告和 QA plan v1.1。QA plan v1.1 从 `Xiaowei/adbflow-qa-stage1` 的 `d16dc4883cbfbc5301a7d39cb76054329e4c8735` 只读取用，未复制或改写 QA 分支资产。
- `tools/validate_contract_v2.py --self-test` 得到 `SELF_TESTS_OK 23/23`：14 个 operation、46 个 reason、230 条出口行，22 项损坏注入均命中预期断言。
- `tools/render_contract_v2_doc.py --check` 确认 `docs/phase1/contract-v2.md` 与 `contract-v2-candidate-review.md` 均与权威 JSON 生成器一致。
- 未发现会要求停工的双重语义、状态/verified/退出码矛盾。权威 JSON、schema、v1 冻结文件、生成文档及校验/生成工具均未修改；`git diff --quiet -- ...` 返回 0。

## 2. 已落地行为

| 要求 | 实现位置 | 关键行为 |
|---|---|---|
| 运行时唯一权威 | `contracts.py`、`cli.py` | 运行时加载 `contract_v2.json`；严格输出契约规定的 20 个 envelope 字段（含 `contract_id`、`pending_intent_id`），原因、状态、退出码与 allowed verified 均从 v2 派生。 |
| write-ahead pending | `workflow.py`、`intents.py` | arm 在最终锁内授权复检后、Popen 之前同步原子落盘；记录为 schema 精确 14 字段、phase=armed、write=false、verified=null、scope=NONE，并保存脱敏 `original_device`。 |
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
| UUID/路径 | `cli.py`、`state.py`、`intents.py`、`locking.py` | request/pending/user intent-id 仅规范小写 UUIDv4；path 只由 64-hex canonical key、已验证 UUID 和封闭 token 派生。根、子目录、目标、临时文件做范围与 pre/post lstat/reparse 检查；锁路径在每次 OS lock open 前也做新鲜检查。错误只含固定模板。 |

说明：为保持授权边界，本分支没有把 BL-01 的完整三态观测、BL-03 的 auth epoch RMW、BL-04 的 protected-SSID raw-byte 边界或全 230 行运行时胜出判定一并宣称完成。上述实现只对 BL-02 路径给出对应的最小 v2 运行时投影。

## 3. 可复现断言与缺陷族映射

| 缺陷/审计 ID | 主要断言 |
|---|---|
| `CR-P0-01`、`B4-*`、`QA-P0-POSTDISPATCH-BOOKKEEPING-01` | `DispatchBoundaryTests`：写前 armed 可在 fake ADB handler 内读到；mark_dispatched 抛错与 rename 后抛错；verified fact commit 失败；archive rename 前/后失败；lock release 抛错；内部观测异常；CLI 可选字段序列化失败回落。断言 durable pending/history、write/device/verified 事实、调用次数和后续不重发。 |
| `B2`、`QA-ARCH-B2-CROSS-TARGET-01` | `OptionARecoveryTests` 与 `LiveIntentCapabilityTests`：持久 JSON 无 target/秘密；exact target 内存 capability；重启后另一目标稳定满足仍 PENDING/null；armed 未知且同目标新满足仍 PENDING；只有已持久 verified=true 可无设备调用 finalize；不同 canonical device 不互档。 |
| `M1`、`CR-M1-*`、`QA-P0-EARLY-REJECT-MARKER-01` | `DispatchBoundaryTests`：Popen 后 permission、Connection failed、SUCCESS、空、混合文本配不可信终态均 OUTCOME_UNKNOWN/write=true/pending/verified=null；文本不能覆盖可信 positive；混合 post 观测为 unknown；Popen 前认证 receipt 与通用文本归档 token 分流。 |
| `M2`、`QA-CONTRACT-M2-REASON-01` | `LocalDispositionTests`：offline、expired、revoked、active、unreachable 五态显式处置均 PASS/0/null；零 transport/verify 调用；auth 文件逐字节不变；嵌套 audit 保持原 write/device/verified；崩溃对账与 journal 失败分流。 |
| `QA-P0-PENDING-ID-PATH-01`、`B4-009/010` | `PendingSchemaAndLiveCapabilityTests`、`LocalDispositionTests`、`PathAndLockFailureTests`：非规范生成 UUID 不落路径；大写/括号/版本/变体/分隔符/点段/绝对/冒号/suffix/穿越均在 parse 阶段 INVALID_REQUEST 且零状态/ADB；history/pending/lock reparse 项和 os.replace 后换链均拒绝且根外零写入，错误不反射可控路径。 |

测试文件为 `tests/test_bl02_pending_recovery.py`（30 项）。旧测试仅更新了 v2 已改变的名称或期望：`VERIFY_UNAVAILABLE → OBSERVATION_UNAVAILABLE`、截断 post receipt 保持 unknown、Popen 后文本不再早归档、无同次能力时旧 pending 不自动 verified、dispose 使用 `LOCAL_DISPOSITION_RECORDED`。mutation 工具的 anchor 随 Popen 新分支更新，仍杀死 exit0-as-PASS、缺失 OS lock、sentinel 泄漏三个 mutant。

## 4. 离线证据

执行环境为当前工作树、Python 3.14.0、临时 state root、fake transport / fake ADB；无真机、网络、凭据或生产状态访问。

| 命令（均设置 `PYTHONPATH=src`） | rc | 结果 | 耗时 |
|---|---:|---|---:|
| `tools/validate_contract_v2.py --self-test` 与 `tools/render_contract_v2_doc.py --check` | 0 / 0 | 23/23 注入被拒；两份 Markdown 一致 | 1.111 s |
| `-m unittest tests.test_bl02_pending_recovery -q` | 0 | 30 tests，OK | 8.703 s（含启动 9.122 s） |
| `-m unittest discover -s tests -p 'test_*.py' -q` | 0 | 115 tests，OK | 24.713 s（含启动 25.09 s） |
| `tools/mutation_checks.py` | 0 | 3/3 mutants KILLED | 3.108 s |
| `git diff --check` 与权威文件 `git diff --quiet` | 0 / 0 | 无空白错误；权威契约/schema/生成文档/校验器零 diff | — |

## 5. 与 BL-03 的最小耦合和合并注意

- BL-02 没有新建锁文件或替代锁；arm、active pending reservation、已持久 verified 的 finalizer、dispose 审计/清 slot 都在现有 `CanonicalLockManager.acquire(serial, wait_ms)` 返回的同一个 `ExclusiveDeviceLock` 内提交。
- 在共享 `locking.py` 中新增 `assert_owned()`，并收紧 `release()`：OS release/CloseHandle 失败时不释放进程 mutex，第二次清理尝试也失败关闭；异常类型仍为既有 `LockInfrastructureError`。BL-03 若扩展 ownership/fence、CloseHandle 注入或 epoch 布局，应保留 `acquire(serial, wait_ms) -> lock.device_key / assert_owned() / release()` 这个最小接口，由 `_run_locked` 继续把清理异常隔离为诊断。
- 本分支未改写 `auth.py` 的 register/approve/revoke 规则或 epoch 布局。合入 BL-03 时必须由同一 canonical lock 覆盖 auth RMW，并在本分支已位于锁内的最终 `allows_open`、arm 后复检与 Popen-start 判定周围加入持久单调 revocation epoch/ownership fence；`auth.revoke` 也不能绕过这把锁。否则这只是 BL-02 存储与锁清理修复，不能宣称 `QA-P0-AUTH-RACE-01` 或真实 B3 线性化已关闭。
- 合并热点：`contracts.py`（BL-01 也会扩展三态解释）、`workflow.py`（BL-01 观测与 BL-03 auth epoch 交错）、`state.py/locking.py`（BL-03 状态布局与 fence）、`cli.py`（BL-04 protected-SSID 输入）。不得用本分支或另一方整文件覆盖共享接口。

## 6. 未决与发布边界

- 独立 QA 尚未签核；本报告只提供离线实现与故障注入证据，不关闭 `NOT_COVERED`/P1/BL-03–05 的 QA 门。
- 真实 B3 跨进程 auth revoke/epoch 交错、真实 OS handle CloseHandle 故障内核行为、真实只读 G2、写入与认证仍需在集成 H0 与另行授权下验证。本分支的 CloseHandle 失败测试是受控 OS-lock 替身的确定性单测。
- 本分支只允许本地提交；交付不 push、不 merge、不改 main、其它 worktree、冻结 v1 或权威契约。
