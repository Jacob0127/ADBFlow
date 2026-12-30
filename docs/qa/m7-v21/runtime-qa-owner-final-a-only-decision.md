# Owner 最终决定：M7 runtime QA 仅批准 A74 真实非特权覆盖

| 项 | 值 |
|---|---|
| 决定 ID | OWNER-FINAL-A-ONLY-DEGRADED-2026-12-30 |
| 决定来源 | Owner 最新明确指示，经 PM/lead handoff 传达；覆盖此前 e2432 的 74+14+5 Option A |
| QA 基线 | 从 clean HEAD fe1c27af5db4452d5fa9fef7be89d5b95a96cb37 更新；当前只更新 QA 计划/矩阵/schema/文档/QA自测 |
| 总体状态 | **DEGRADED_OWNER_APPROVED_A_ONLY**；FULL_RUNTIME_GATE_NOT_SATISFIED；NO_93_PASS_CLAIM |
| 当前执行 | 本轮未启动 runtime，A74 当前全部 NOT_RUN；历史 cfc FAIL 保持、不继承、不豁免 |
| 冻结前提 | 当前 v2.2 freeze 9b702281/tag仍待架构最终确认与 QA 精确 freeze 复核；confirmed 前禁止 runtime 执行 |
| 产品结论 | 不是完整 runtime/H0/product/release/certification/API37/真机 PASS |

机器状态：`docs/qa/m7-v21/evidence/runtime-qa-owner-final-status.json`。活跃矩阵/计划已同步，旧 cfc FAIL、旧 93 历史正式断言及历史非管理员评估 JSON/报告原字节保留。

## 1. 最终计数与互斥状态

| 分类 | 数量 | 状态 | 当前可执行 | 说明 |
|---|---:|---|---|---|
| A | 74 | AUTHORIZED_FUTURE_REAL_A_ONLY / NOT_RUN | 否，待最终 freeze 确认 + exact 新 runtime SHA/tree/archive | 仅这些未来可做真实非特权 Windows 检查 |
| B | 14 | DEFERRED_BY_OWNER / NOT_RUN | 否 | e2432 的软件模拟批准已被 Owner 最新指示撤回并停止；无 seams |
| C | 5 | UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE / BLOCKED | 否 | 资源不可用，禁止 junction/hardlink/ADS/mock/进程 kill 替代 PASS |
| **合计** | **93** | **当前 PASS 0 / NOT_RUN 88 / BLOCKED 5** | 0 | owner_untested_non_a_count=**19**（B14 deferred + C5 unavailable） |

B14 每项强制 simulation_authorization=WITHDRAWN_AND_STOPPED_BY_OWNER_LATEST_INSTRUCTION、simulation_approved=false、simulation_executed=false、fault_seam_authorized=false、fault_seam_implemented=false、prior_e2432_simulation_approval=SUPERSEDED_WITHDRAWN_STOPPED。不得设计、实现、调用或运行 fault adapter、cutpoint controller、storage/runtime test port、seam factory；SIMULATED_FAULT_INJECTION 与 PROCESS_KILL_RECOVERY 仅为历史未授权计划术语，不是当前批准或已执行标签。

C5 每项 resource_available=false、forbidden_substitute_pass=true、unclosed=true；真实 symlink 仍 WinError 1314，真实 ENOSPC/硬断电/存储乱序资源不可用。Owner 接受的是降级覆盖，不是完整93或任何产品/H0/release signoff。

### 精确集合

- **A74**：A-KEY-001, A-KEY-002, A-KEY-003, A-KEY-004, A-KEY-005, A-KEY-006, A-KEY-008, A-KEY-010, A-KEY-011, A-KEY-012, B-HMAC-001, B-HMAC-002, B-HMAC-003, B-HMAC-004, B-HMAC-005, B-HMAC-006, B-HMAC-007, B-HMAC-008, B-HMAC-009, B-HMAC-010, C-FACT-001, C-FACT-002, C-FACT-003, C-FACT-006, C-FACT-007, C-FACT-008, C-FACT-009, D-FS-001, D-FS-002, D-FS-003, D-FS-005, D-FS-006, D-FS-007, D-FS-008, D-FS-009, D-FS-011, E-LOCK-001, E-LOCK-002, E-LOCK-003, E-LOCK-004, E-LOCK-005, E-LOCK-006, E-LOCK-007, E-LOCK-008, E-LOCK-009, E-LOCK-010, F-DUR-002, F-DUR-005, F-DUR-012, F-DUR-013, G-BOOT-001, G-BOOT-002, G-BOOT-003, G-BOOT-004, G-BOOT-005, G-BOOT-006, G-BOOT-010, G-BOOT-011, G-BOOT-012, H-MIG-001, H-MIG-002, H-MIG-003, H-MIG-004, H-MIG-005, H-MIG-006, H-TIME-001, H-TIME-002, H-TIME-003, H-CONS-001, H-CONS-002, H-PUB-001, H-CLEAN-001, H-CLEAN-002, H-KEY-001
- **B14**：A-KEY-009, C-FACT-004, C-FACT-005, F-DUR-001, F-DUR-003, F-DUR-004, F-DUR-006, F-DUR-007, F-DUR-009, F-DUR-010, F-DUR-014, G-BOOT-007, G-BOOT-008, G-BOOT-009
- **C5**：A-KEY-007, D-FS-004, D-FS-010, F-DUR-008, F-DUR-011

## 2. A74 未来执行前置条件与验收口径

只有下列全部满足才允许运行 A74：

1. v2.2 freeze 9b702281/tag 的精确 commit/tree/archives 已获架构最终确认，并由 QA 对 exact freeze 完成 contract/schema/meta/semantic projection/工具独立复核；当前未 confirmed，因此仍不执行。
2. lead 钉死新的 exact runtime candidate commit/tree/clean archive SHA-256 和可调用 public adapter/seam；不能使用 cfc731c9 旧 archive 或旧失败/历史 PASS 继承。
3. 只绑定 A74 白名单；B/C 不在批次中，不提供 simulation/fault/cutpoint/hardware 资源参数，也不创建任何新 seam。
4. 每个 case 使用 harness 创建的 QA 自有隐藏/ignored 或 OS 临时合成根，current-user medium token，无管理员/Hypervisor/真实设备/网络/凭据/真实状态根。根在结束后删除并验证 residual=0。

未来命令模板（当前不执行）：

```powershell
py -3.14 -B -m qa.m7_v21.harness --mode runtime --candidate-root <exact-future-archive-root> --candidate-sha <future40> --candidate-tree <future40> --temp-root <authorized-QA-temp-parent> --adapter qa.m7_v21.adapters.<exact-bound>:create --test <A-ID> --output <QA-evidence>/<run-id>/<A-ID>.json
```

可以对 A74 逐 ID 调用，或只有在 wrapper 强制 A_WHITELIST、可证明没有 B/C 时批量；任何未知 ID/B/C 请求必须以配置错误退出而非跳过为 PASS。Harness reference：`qa/m7_v21/matrix.json`、`qa/m7_v21/harness.py`、`qa/m7_v21/candidate_worker.py`、`qa/m7_v21/evidence.schema.json`、`qa/m7_v21/owner_final_status.py`。

每条 A 真实证据必须包含：

- scope=REAL_UNPRIVILEGED_WINDOWS，evidence_label=REAL_UNPRIVILEGED_WINDOWS，owner_final_class=A；
- exact runtime candidate SHA/tree/archive SHA、最终 freeze contract_id/schema/commit/tree、harness/adapter SHA、run_id；
- test_id、命令/参数（host路径脱敏）、seed、candidate rc、耗时、exit/status/reason 摘要（stdout JSON 与 sanitized result）；
- 真实合成根约束与清理结果；file inventory、原/后长度/SHA pin、journal/history/pending 状态；真实 OS 锁/PID/fence/竞争或强杀观察（该 A ID 适用时）、ACL/SDDL布尔/owner、junction/hardlink/ADS 的真实句柄/重解析观察；
- expected vs actual、任何偏差阻断；无 raw key/canonical/真实serial/host绝对路径/凭据；
- product_runtime_pass=false、full_runtime_gate_satisfied=false、no_93_pass_claim=true。

任一 A 项 FAIL 阻断 A-only 降级覆盖结论；P0/P1 均须通过。未执行或被环境阻断保持 NOT_RUN/BLOCKED，不计 PASS。A-only 通过最多写“74项A真实非特权范围通过，B14 deferred、C5 unavailable，完整runtime gate未满足”，不能写 M7 runtime/93项/产品/H0/release PASS。旧 cfc FAIL 原样保留，不因 Owner 降级批准而豁免。

## 3. 最终证据 schema/validator 与负例

- `qa/m7_v21/evidence.schema.json`：scope 新增 REAL_UNPRIVILEGED_WINDOWS；REAL 报告必须带 evidence_label=REAL_UNPRIVILEGED_WINDOWS、full_runtime_gate_satisfied=false、no_93_pass_claim=true；全局条件拒绝 B14/C5 test_id 为 PASS，拒绝 SIMULATED_FAULT_INJECTION 标签；product_runtime_pass 仍只能 false。
- `qa/m7_v21/owner_final_status.schema.json` + `owner_final_status.py`：强制 A74/B14/C5 精确集合、total93、untested19、current_notrun88、blocked5、current_pass0；强制 overall=DEGRADED_OWNER_APPROVED_A_ONLY、all full/product flags=false、no_93_pass_claim=true；逐项强制 A future/NOT_RUN、B deferred/NOT_RUN/模拟撤回/seams false、C unavailable/BLOCKED/resource=false。
- `owner_final_status_selftest.py` 实际 28/28 PASS：覆盖 B sim approved/executed/seam authorized true、B PASS、C resource available/PASS、untested18、overall full pass、full gate true、no93 false、缺/重复 ID、A current PASS/not authorized/sim executed、product pass、证据 B14/C5 PASS、SIM label、REAL label missing、full gate/no93 claims 等负例。

### 3.1 实际 QA-only 自测

- py -3.14 -B -m qa.m7_v21.owner_final_status_selftest：rc=0，28/28 PASS；证据 docs/qa/m7-v21/evidence/runtime-qa-owner-final-status-selftest.json。
- py -3.14 -B -m qa.m7_v21.selftest：rc=0，23/23 PASS。
- py -3.14 -B -m qa.m7_v21.harness --mode selftest：rc=0，23/23 PASS。
- 旧 cfc 历史报告用扩展后 evidence schema 复验：schema error=0，保持历史兼容；旧报告文件未改。

## 4. B/C 不再批准的操作边界

- B14 的历史命令模板、fault primitive、simulation labels 只保留在旧的 fe1c27a 评估证据中作为历史计划；当前状态文件把它们全部覆盖为 WITHDRAWN/DEFERRED/not authorized。本轮没有新增/修改 fault adapter、cutpoint、runtime/storage port 或 seam 接口。
- C5 真实资源仍不可用；任何 junction/hardlink/ADS/mock errno/进程 kill/普通目录都不能替代真实 symlink、真实 ENOSPC、真实硬断电/存储乱序/物理持久性。C 继续 BLOCKED。

## 5. 旧正式断言与历史证据保留

活跃矩阵只追加 owner_final_* 与历史状态/原因的保存字段及必要 current_status 同步；原93正式断言、observable_invariant、fixture、expected_safe_result、contract clauses 不改。历史 cfc FAIL 报告/93 evidence、旧 readiness、fe1c27a 非管理员评估 JSON/报告均保留原始字节。旧 FAIL/BLOCKED 不被删除、改 PASS 或豁免。

## 6. 给 lead 的简短同步句

“Owner 最新决定已落 QA：仅 A74 可在最终 freeze/精确新 runtime SHA 确认后执行真实非特权 Windows 检查；B14 软件模拟批准撤回并 DEFERRED_BY_OWNER/NOT_RUN，C5 仍 BLOCKED/资源不可用，合计 74+14+5=93、19 项未测（B+C），当前 0 执行/0 PASS，总体 DEGRADED_OWNER_APPROVED_A_ONLY，不构成 93、完整 runtime、H0、产品、release 或认证 PASS。”
