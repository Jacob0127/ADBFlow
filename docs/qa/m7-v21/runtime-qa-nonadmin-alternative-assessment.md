# M7 runtime QA 非管理员/无 Hypervisor 安全替代方案评估

| 项 | 值 |
|---|---|
| 文档 ID | QA-ASSESS-M7-RUNTIME-NONADMIN-ALTERNATIVE |
| QA 基线 | branch `qa/adbflow-v21-m7-runtime-qa-178`，source HEAD `aabdfd3df1407c4088eb347da4c70b22a520246f` |
| 输入 | 现有 93 项 `qa/m7_v21/matrix.json`、QA plan、现有 harness/adapter；架构静态 PASS 8365602 与另一 actor 的 metadata-only freeze 只作背景，本评估不改也不签 |
| 范围 | 仅非管理员能力审计、合成目录无害探针、93 项互斥分级、test-only seam 可行性、Owner 决策；未运行正式 runtime/candidate、未改全局权限、未等待运维 |
| 结论 | 当前无管理员/无 Hypervisor 环境可提供 **74 项 A 类真实非特权执行**、**14 项 B 类需批准并实现 test-only 确定性故障 seams 的补充证据**、**5 项 C 类仍须真实特权/硬件**；A+B 不得包装成 93 PASS |
| 产品结论 | 本评估不产生任何 runtime/product/H0/release PASS；C 继续 BLOCKED，旧 cfc FAIL 与所有旧证据保持不动 |

机器矩阵：`docs/qa/m7-v21/evidence/runtime-qa-nonadmin-alternative-assessment.json`。每个 ID 含主分类、理由、缺失能力、命令模板、预期产物、标签和未闭合 claim；三类互斥且 74+14+5=93，无遗漏/重复。

## 1. 本轮实际能力（只读 + 自有合成根）

当前 token 重新只读确认：账户 admin38、Medium Mandatory Level、BUILTIN\Administrators 为 **deny-only**、无 SeCreateSymbolicLinkPrivilege；可用 privileges 仅 SeShutdown/SeChangeNotify/SeUndock/SeIncreaseWorkingSet/SeTimeZone，不能靠“在 Administrators 组”推定已提升。

在 QA 自有 ignored `artifacts/m7qa-nonadmin-capability-*` 一次性合成根实测：

| 能力 | 本轮真实结果 | 可用于 |
|---|---|---|
| 普通文件/目录创建、写读、删除 | 成功 | 所有 synthetic state-root 探针 |
| 硬链接 | 成功，samefile=true、nlink=2，别名已删 | 真实 hardlink alias 拒绝、lock/identity 探针 |
| junction | 成功，mklink rc=0、reparse tag=0xA0000003，junction 已移除 | 真实 reparse/junction 拒绝、TOCTOU 部分探针 |
| ADS | 成功创建/读回 synthetic stream，已删除 | 真实 ADS 拒绝/隐藏流边界 |
| 自有临时目录 ACL 更改 | icacls inheritance/grant rc=0、setowner rc=0，仅自有目录，根已删除 | current-user ACL、过宽/错误 ACL 的 A 类探针 |
| 只读属性 | 写被拒绝，随后恢复并清理 | 权限/只读 fail-closed |
| 真实 symlink | 创建失败：OSError WinError **1314**、errno=22；无链接残留 | 不能用于 symlink PASS；保持真实 symlink 未验 |
| 清理 | performed=true、succeeded=true、residual_count=0 | 无权限/链接残留 |

卷只读查询：QA worktree 位于 C；D 存在、NTFS/Fixed/Healthy、153.32GB、free 79.45GB；E/F/G/H 不存在。只在授权 QA worktree synthetic root 做过写探针，未向 D 根或任何授权根外写文件。

## 2. 互斥分类与 93 项计数

分类规则：以该 ID 的**正式原断言**为主。A=当前非特权账号能真实运行，不需要管理员/Hypervisor/模拟存储故障；B=原断言的关键失败/崩溃保证必须靠 Owner 批准的 test-only 确定性故障或 cutpoint 注入（可配合真实强杀子进程）；C=原断言的关键部分必须由当前不可得的真实 symlink、真实 ENOSPC/配额或真实硬断电/乱序/物理持久性证明。若 ID 有可跑的 A 子探针但仍有 C claim，主类取 C 或 B 并在机器矩阵列出子探针/剩余风险，绝不据子探针给整 ID PASS。

| 域 | A | B | C | 合计 |
|---|---:|---:|---:|---:|
| A 密钥/身份 | 10 | 1 | 1 | 12 |
| B HMAC/provenance | 10 | 0 | 0 | 10 |
| C fact ID/索引 | 7 | 2 | 0 | 9 |
| D Windows FS | 9 | 0 | 2 | 11 |
| E lock/epoch/并发 | 10 | 0 | 0 | 10 |
| F 持久化/崩溃 | 4 | 8 | 2 | 14 |
| G bootstrap | 9 | 3 | 0 | 12 |
| H dispose/迁移/时间/消费 | 15 | 0 | 0 | 15 |
| **合计** | **74** | **14** | **5** | **93** |

### 2.1 A 类 ID（74）

这些 ID 的原断言可由当前非特权账号在真实合成根上执行（仍待未来 exact candidate/public entry；本轮 NOT_RUN）。

- A：A-KEY-001, A-KEY-002, A-KEY-003, A-KEY-004, A-KEY-005, A-KEY-006, A-KEY-008, A-KEY-010, A-KEY-011, A-KEY-012
- B：B-HMAC-001, B-HMAC-002, B-HMAC-003, B-HMAC-004, B-HMAC-005, B-HMAC-006, B-HMAC-007, B-HMAC-008, B-HMAC-009, B-HMAC-010
- C：C-FACT-001, C-FACT-002, C-FACT-003, C-FACT-006, C-FACT-007, C-FACT-008, C-FACT-009
- D：D-FS-001, D-FS-002, D-FS-003, D-FS-005, D-FS-006, D-FS-007, D-FS-008, D-FS-009, D-FS-011
- E：E-LOCK-001, E-LOCK-002, E-LOCK-003, E-LOCK-004, E-LOCK-005, E-LOCK-006, E-LOCK-007, E-LOCK-008, E-LOCK-009, E-LOCK-010
- F：F-DUR-002, F-DUR-005, F-DUR-012, F-DUR-013
- G：G-BOOT-001, G-BOOT-002, G-BOOT-003, G-BOOT-004, G-BOOT-005, G-BOOT-006, G-BOOT-010, G-BOOT-011, G-BOOT-012
- H：H-MIG-001, H-MIG-002, H-MIG-003, H-MIG-004, H-MIG-005, H-MIG-006, H-TIME-001, H-TIME-002, H-TIME-003, H-CONS-001, H-CONS-002, H-PUB-001, H-CLEAN-001, H-CLEAN-002, H-KEY-001

### 2.2 B/C 类 ID

- B（14）：A-KEY-009, C-FACT-004, C-FACT-005, F-DUR-001, F-DUR-003, F-DUR-004, F-DUR-006, F-DUR-007, F-DUR-009, F-DUR-010, F-DUR-014, G-BOOT-007, G-BOOT-008, G-BOOT-009
- C（5）：A-KEY-007, D-FS-004, D-FS-010, F-DUR-008, F-DUR-011

## 3. B 类：test-only 确定性故障与恢复证据

B 类当前均 **NOT_RUN / NEEDS_OWNER_APPROVAL_AND_TEST_ONLY_SEAM**。它不是修改生产路径的 monkeypatch，也不是把模拟叫真实门禁；建议由独立 future runtime 包提供非公共 OS/storage port 与受保护 test composition factory，QA 独立 fault adapter 只在测试包装中构造。真实强制终止的子进程使用 OS TerminateProcess/等价；存储故障序列仍打 `SIMULATED_FAULT_INJECTION` 或 `PROCESS_KILL_RECOVERY` 标签。

| ID | 故障/注入原语 | 注入点 | 必须观察的恢复不变量 | 证据标签 |
|---|---|---|---|---|
| A-KEY-009 | test-only provisioning journal cutpoint adapter | crash before/after PREPARED, key create, commitment create, fsync, rename, clear | real forced child termination at deterministic cutpoints | `PROCESS_KILL_RECOVERY` |
| C-FACT-004 | deterministic test-only CSPRNG collision source | uuid.uuid4 call boundary in isolated test composition | scheduled first candidates collide at most eight; unique within eight commits | `SIMULATED_FAULT_INJECTION` |
| C-FACT-005 | deterministic test-only CSPRNG exhaustion source | uuid.uuid4 call boundary | eight occupied candidates then fixed collision failure, no ninth sample/output | `SIMULATED_FAULT_INJECTION` |
| F-DUR-001 | short/partial write adapter | raw original member write/flush before manifest | partial length/hash never releases manifest/active; real path failure leaves recoverable prefix | `SIMULATED_FAULT_INJECTION` |
| F-DUR-003 | bootstrap output fault/cutpoint adapter | raw, manifest, locator, receipt, tombstone, journal and clear boundaries | each legal prefix retains active + journal; no early clear/missing pin | `SIMULATED_FAULT_INJECTION` |
| F-DUR-004 | migration output fault/cutpoint adapter | quarantine raw/manifest, pending, locator, active switch boundaries | planned old/new pins; original active facts preserved until exact switch; recoverable prefix | `SIMULATED_FAULT_INJECTION` |
| F-DUR-006 | FSYNC_FAILURE/FLUSH_FAILURE adapter | file fsync, FlushFileBuffers, directory flush and rename boundaries | no successful rename/release after failed flush; old or complete new target only | `SIMULATED_FAULT_INJECTION` |
| F-DUR-007 | short-write/partial-write/readback-mismatch adapter | chunked stream write and readback points | loop to complete or controlled failure; no committed output on wrong len/hash | `SIMULATED_FAULT_INJECTION` |
| F-DUR-009 | deterministic crash-cutpoint + real child kill | before/after each raw/manifest/pending/locator/receipt/tombstone/journal/clear syscall | ordinary ops fail-closed; same-actor recovery completes/rollbacks from observed prefix only | `PROCESS_KILL_RECOVERY` |
| F-DUR-010 | rename ambiguity/move-result adapter on real temp FS | rename old/new slot before, during or after ambiguous outcome | journal exact pins decide only one committed slot or rollback; no fabricated output | `SIMULATED_FAULT_INJECTION` |
| F-DUR-014 | rollback cutpoint adapter + real child kill | allowed rollback phases after uncommitted next-stage outputs | same actor rollback only; original active/raw/facts preserved; final output matrix legal | `PROCESS_KILL_RECOVERY` |
| G-BOOT-007 | bootstrap write/flush fault adapter | each bootstrap output before durable pin and before active clear | all required persisted outputs verified before clear; active retained on any failure | `SIMULATED_FAULT_INJECTION` |
| G-BOOT-008 | six-stage cutpoint + real child kill | BOOTSTRAP_PREPARED/RAW/MANIFEST/LOCATOR_RECEIPT/TOMBSTONE/ACTIVE_CLEAR boundaries | same actor resumes exact journal; original active/raw facts retained; wrong actor rejected | `PROCESS_KILL_RECOVERY` |
| G-BOOT-009 | bootstrap cutpoint + explicit rerun/rollback driver | committed rerun and each rollback-allowed partial phase | one receipt/tombstone/archive ID; original active/facts on rollback; no auto resume | `PROCESS_KILL_RECOVERY` |

每项计划证据至少包含：candidate/harness/test-adapter hashes、TEST_ONLY build manifest、命令/seed/rc、有序 fault/cutpoint 序列、注入的原生等价错误/返回（如 WinError 112/errno 28 仅 simulated）、真实子进程 PID/终止信号/退出码（适用时）、pre/post file len/SHA/pins、journal/log、恢复后状态和 no-fabrication 检查。F-DUR-006 的正常 file fsync/Windows FlushFileBuffers/rename 成功面可在 A 下真实跑；失败分支归 B。F-DUR-001/3/4/6/7/9/10/14、G-BOOT-7/8/9 的普通正向子探针可先跑 A，但主类仍 B，因为完整原断言含失败/崩溃保证。

## 4. C 类：仍须真实特权/硬件，禁止等价替代

C 类当前 **BLOCKED**，不能由模拟改成 PASS。

| ID | 缺失真实能力 | 可跑但不足的 A 子探针 | 禁止等价声明 |
|---|---|---|---|
| A-KEY-007 | real symlink/reparse no-follow variant; current WinError 1314 | junction, hardlink, ADS and ambiguous path probes are runnable A subprobes; they cannot prove symlink rejection | junction or hardlink as symlink equivalent; simulated reparse flag |
| D-FS-004 | real file symlink creation/no-follow semantics; current WinError 1314 | all original symlink variants remain unverified; ordinary junction/hardlink cannot pass | ordinary junction/hardlink as symlink; simulated symlink boolean |
| D-FS-010 | real symlink exchange TOCTOU and OS no-follow handle guarantee | regular/junction/hardlink swaps are runnable A subprobes; cannot prove symlink race | junction-only race claimed as full symlink TOCTOU |
| F-DUR-008 | real isolated filesystem ENOSPC/quota | synthetic ENOSPC may be SIMULATED_FAULT_INJECTION state-machine evidence only and never REAL_WINDOWS_ENOSPC | mock OSError, tiny ordinary directory, short write or process kill as real disk full |
| F-DUR-011 | real hard power cut, cache/volume loss/reorder and physical persistence | synthetic flush/rename/cutpoints + process kill only validate protocol state machine, never REAL_POWER_LOSS/physical durability | graceful shutdown, process kill, normal process crash or mocked power flag |

D-FS-004 本轮仍 WinError 1314；junction、hardlink、ADS、ACL 探针都不等于真实 symlink。F-DUR-008 的 WinError 112/ENOSPC 注入只证明错误处理/状态机，不能证明真实 NTFS 分配、配额、缓存或 OS 失败语义。F-DUR-011 的进程 kill/cutpoint 只证明恢复协议，不能证明硬断电、磁盘缓存丢失、控制器乱序、物理持久性或断电后文件系统恢复。A-KEY-007/D-FS-010 的 junction/hardlink/ADS 真跑子探针可提供部分风险信息，但原 ID 的真实 symlink 分支未闭合，所以主类为 C。

## 5. Test-only seams 可行性与隔离设计

当前 cfc/QA harness 的公开类直接调用内部 os.open/os.fsync/os.replace、锁/transport/clock 等，公开 API 没有 storage/runtime adapter 参数；QA adapter 只能通过真实公开入口调用。开发者测试式 monkeypatch 私有方法不适合作为可审查的确定性门禁，也无法证明生产路径不含注入。故“现在已有可直接使用的 B seam”结论是 **否**；需要独立 runtime 候选做受保护设计变更，且不能以 env/CLI/config/caller 替换生产 adapter。

建议的最小设计：

1. 在独立 runtime 包内定义**非公共** OS/storage port，生产 composition 硬连 native Windows adapter；生产 CLI/API/配置不出现 fault、schedule、adapter、cutpoint 参数，也不读相关环境变量。端口方法覆盖 open/exclusive create、write/write-all、file fsync/FlushFileBuffers、directory flush、rename/replace、unlink/remove、readback、lock acquire/release、clock/terminate barrier。
2. 独立 QA test-only package（例如不进入发行 wheel 的 `adbflow_qa_faults`）实现 deterministic adapter：按一次性 schedule 返回 partial write、WinError 112/errno ENOSPC、flush error、pre/post-rename ambiguity；cutpoint controller 用 ready/barrier 让父进程真实强杀子进程。生产 native adapter 不引用该包。
3. 受保护 composition factory 只在 test-only package/测试安装中把 fault adapter 注入内部 runtime graph；公开构造函数与受保护真实入口只接收合同参数，不接受 caller 提供的 adapter。生产 import closure、wheel/file manifest、函数签名和 env/CLI/config 负例需静态与运行检查：生产包不得 import QA/test 包，设置 `ADBFLOW_FAULT_*` 等环境变量无效，外部 caller 传 fault 参数被 schema/API 拒绝。
4. 架构/Owner 需批准：内部 port 抽取是否改变受保护 runtime 对象/入口；test-only package 的 distribution/签名/安装边界；cutpoint 清单与可注入原生错误；证据标签和“B 永不替代 C”的规则。若独立候选不提供此受保护 port/factory，则 B 无法可信执行，必须保持 NOT_RUN/BLOCKED。

## 6. 逐项执行计划与当前状态

- **A（74）当前状态 NOT_RUN（方法可执行）**：本评估只做能力审计，未运行正式候选。未来 exact SHA 到达后，命令模板使用现有 harness：`py -3.14 -B -m qa.m7_v21.harness --mode runtime --candidate-root <archive> --candidate-sha <40hex> --candidate-tree <40hex> --temp-root <QA-temp> --adapter <bound-exact-adapter> --test <ID> --output <run>/<ID>.json`。逐项预期：exit/reason/status、stdout sanitized JSON、真实文件 len/SHA、进程/锁/ACL/link 观察、无秘密/路径泄漏。无配置/无新 runtime 时不执行、不继承 cfc PASS/FAIL。
- **B（14）当前状态 NOT_RUN**：Owner 先批准 test-only seams；独立候选实现并通过生产闭包审计后，执行带 `--scope SIMULATED_FAULT_INJECTION` 或 `--scope PROCESS_KILL_RECOVERY` 的独立 fault harness。证据必须含 fault schedule、子进程终止和恢复 pins/log；只作补充，不计 REAL_WINDOWS_ENOSPC/REAL_POWER_LOSS/真实耐久 PASS。
- **C（5）当前状态 BLOCKED**：真实 symlink 仍 WinError 1314；无隔离 VM/真实 ENOSPC/硬断电/reorder 资源。即使 Owner 选 A 降级方案，C 仍逐项 BLOCKED/未闭合，不能用于完整 runtime、H0、release 或产品 PASS。

## 7. 残余风险与 Owner 决策

A+B 能证明的范围：非特权真实 Windows 文件系统/锁/子进程/ACL/ADS/junction/hardlink 下的行为、协议状态机、错误映射、短写/重命名/flush 失败路径和强杀后恢复决策。不能证明：真实 NTFS 分配/配额/disk-full 行为、Win32 cache/FlushFileBuffers/目录 flush 物理落盘、物理掉电/存储控制器乱序、OS/reparse/symlink 内核语义、真实 symlink TOCTOU、真实故障注入之外的未建模路径。A 也不能消除旧 cfc 的 FAIL 或让未实现功能通过。

Owner 两个简单选项：

- **Option A：接受明确降级覆盖。** 允许先执行 74 项 A 真实非特权覆盖，再批准独立 runtime 候选实现 B-only test-only seams 作为 14 项补充证据；5 项 C 及所有原 FAIL/BLOCKED 仍未闭合，不得写完整 runtime/93 PASS、产品/H0/release PASS。Owner 必须书面接受残余风险，并修订对外结论口径。
- **Option B：保持完整门禁。** 继续等待可用的隔离 QA symlink 身份、隔离 VM/可丢弃 VHDX、真实 ENOSPC、硬断电与独立存储乱序资源；在此之前 C 及整体门禁继续 BLOCKED。

QA 建议仅在 Owner 明确接受“降级、非完整覆盖”时选 Option A，以 A 先推进真实非特权风险发现，以 B 补状态机证据；不建议为了进度把模拟或进程 kill 改名为真实门禁，也不建议在 Owner 决策前实现生产 seams。两项决策均由 Owner/架构师作，QA 不自行豁免。
