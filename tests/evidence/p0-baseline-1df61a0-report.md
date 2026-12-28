# AdbFlow 第二交付首轮：1df61a0 P0 离线回归证据

日期：2026-12-28（Asia/Shanghai）。本证据只证明合成离线夹具上的可执行规格与基线行为，不证明真机兼容、认证或开放写入资格。

## 结论

- 固定生产源基线是 `1df61a00bd4ba8eb54853603d59335c385a6016a`（D-QA-G2-01 后续候选，不是已批准 H0），分支 `test/adbflow-p0-regression`。开始只读核实时工作树干净，之后未改生产源。
- test-only harness/tests 提交为 `b8dd88c77519d376796ff92213f84110d1d78ace`。专用 runner 把 candidate `src/` 作为只读基线，把本 test checkout 的 `tests/` 和 harness 作为测试契约；其 JSON 记录 `production_src_last_commit=1df61a0…`，且 `production_src_matches_checkout_head=true`。
- 最终实跑：Harness `8/8 PASS`，绿控制 `3/3 PASS`，`BASELINE_EXISTING` 红项 `21/21 RED`，非预期/收集错误 `0`，`PENDING_CONTRACT_DECISION` 清单 `5 SPEC_ONLY`，runner exit `0`、耗时约 `41.4s`。每个红项都是真实 unittest 断言失败（用例子进程 exit `1`），没有被 skip，也没有使其它用例漏收。
- 1df 已恢复绿的是 D-QA-G2-01 的离线原因边界回归：`check` 保留 `UNSUPPORTED_OS`，`wifi.status`/`google.guide` 等身份预检出口使用各自契约允许的 `UNVERIFIED_COMBO`，零写、data/observations 为空。B1/B2/B4、CR-P0-01/02/03、M1/M4/M5 等首轮 P0 目标仍红，不假设 1df 清除了这些缺陷。

## 文件与边界核验

第一提交相对 1df 只改以下测试文件：

- `tests/p0_fake_adb.py`、`tests/fixtures/p0_pipe_holder.py`：合成进程夹具与持管孙进程。
- `tests/p0_harness.py`、`tests/p0_manifest.py`、`tests/p0_pending_specs.py`、`tests/p0_regression_runner.py`：外部临时根、故障/闸门/标记、分档清单、隔离 runner。
- `tests/test_p0_harness.py`、`tests/test_p0_b1_b2.py`、`tests/test_p0_b4.py`、`tests/test_p0_observation.py`：harness 自测、基线红测和绿控制。
- `tests/helpers.py`：仅给 `identity_responses` 增加可选 `brand` 参数以支持 CR-* 合成身份；默认值不变，旧测试不受影响。

`git diff --name-only 1df61a0..b8dd88c -- src docs README.md pyproject.toml tools` 为空；未改生产逻辑、`contract_v1.json`、可读契约、README、认证矩阵、冻结 c482/ee5、QA/main 或其它队友目录。没有真实 ADB、设备、网络、登录、账号、凭据、raw probe、安装、构建、`compileall`、push 或 merge。所有运行启用 `PYTHONDONTWRITEBYTECODE=1` 和 `-B`；状态根、锁、临时日志、fixture、marker、runner 子结果和 pycache prefix 均在仓库外系统临时目录。证据只含合成 CR-* 测试和脱敏布尔/状态/reason 摘要；不保存原始 serial、SSID、BSSID/MAC、地址、账号或原始子进程日志。

## 1df 已恢复绿与现有绿控制

| 项目 | 证据 | 实跑结果 |
|---|---|---|
| D-QA-G2-01 离线原因边界 | 既有 `OutOfRangeIdentityScopeTests.test_api37_out_of_range_identity_reason_is_operation_bounded` | PASS；API37 `check` 为 `UNSUPPORTED_OS`，`wifi.status`/`google.guide` 为契约允许的 `UNVERIFIED_COMBO`，零写且 data/observations 封闭 |
| CR-P0-03 已识别 VPN 负例 | `test_cr_p0_03_recognized_vpn_is_existing_state_conflict_control` | PASS；`BLOCKED/20 STATE_CONFLICT`、`vpn_active=true`、零 mutation/pending |
| M4 真缺包负例 | `test_cr_m4_negative_control_rc0_empty_stdout_and_empty_stderr_means_missing` | PASS；guide/verify 在 rc0 且 stdout/stderr 均为空时得到既有 `GMS_UNAVAILABLE`，零写/pending |

该 D-QA 证据是离线回归和既有测试复跑，不是新真机 G2，也不表示 `wifi.connect` 真机正例已获批准。

## BASELINE_EXISTING：1df 上仍红的 21 个实跑失败

完整测试 ID、Item、逐用例耗时和结构化 actual 见同目录 `p0-regression-1df61a0.md` / `.json`。下表为逐 RED 的实际与期望；所有行均为真实断言失败，子进程 exit `1`。

| 测试方法（模块见上列 evidence 表） | CR / Item | 1df 实际 | 期望与失败原因 |
|---|---|---|---|
| `test_cr_b1_01_unknown_only_status_blocks_open_apply_before_write` | CR-B1-01 / Item100 BL-01 | `PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED`，write=true，一次 mutation，verified 历史 | 仅 enabled 的未知状态不得进入写；应 `BLOCKED/20 VERIFY_UNAVAILABLE`、零写/零 pending |
| `test_cr_b1_01_unknown_only_status_is_not_status_pass` | CR-B1-01 / Item100 BL-01 | `FAIL/30 VERIFICATION_MISMATCH` | 应 `BLOCKED/20 VERIFY_UNAVAILABLE`，不把不可观测当终态不匹配 |
| `test_cr_b1_02_unknown_to_target_ip_drift_blocks_open_apply` | CR-B1-02 / Item100 BL-01 | `PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED`，write=true，一次 mutation，verified 历史 | 两样本 unknown→target+IP 漂移不得写；应 `BLOCKED/20 STATE_CONFLICT`、零写 |
| `test_cr_b1_02_unknown_to_target_ip_drift_is_not_status_pass` | CR-B1-02 / Item100 BL-01 | `FAIL/30 VERIFICATION_MISMATCH` | 应 `BLOCKED/20 STATE_CONFLICT`、不 PASS |
| `test_cr_b2_01_recover_with_different_satisfied_target_keeps_original_intent` | CR-B2-01 / Item101 BL-02 | `PASS/0 INTENT_VERIFIED_SATISFIED`，原 pending 被归档 verified | 不同调用目标 B 不得自动满足/清掉原 A pending；应保留原 UUID/phase/字节，`BLOCKED/20 PENDING_INTENT`、无 verified history |
| `test_cr_b2_02_apply_with_different_satisfied_target_keeps_original_intent` | CR-B2-02 / Item101 BL-02 | `PASS/0 INTENT_VERIFIED_SATISFIED`，pending 被清、verified 历史 | 不得自动归档原 A pending；应 `PENDING_INTENT`、零新 mutation、原 pending 不变 |
| `test_cr_p0_01_mark_dispatched_exception_after_initiated_is_outcome_unknown` | CR-P0-01/CR-B4-01 / Item101 BL-02 | `FAIL/30 INTERNAL_ERROR`，write=false，一次真实合成 mutation 已发生，pending 仍为 armed | initiated 后本地 `mark_dispatched` 异常应 `BLOCKED/20 OUTCOME_UNKNOWN`、write=true、verified=null、next=`wifi.recover`、原 UUID pending |
| `test_cr_p0_01_archive_exception_after_initiated_is_outcome_unknown` | CR-P0-01/CR-B4-01 / Item101 BL-02 | `FAIL/30 INTERNAL_ERROR`，write=false，一次 mutation，pending 仍为 dispatched | initiated 后 `archive` 异常不得降级；应 `OUTCOME_UNKNOWN`、write=true、原 pending/UUID 保留、next recover |
| `test_cr_p0_01_release_exception_does_not_erase_unknown_dispatch_evidence` | CR-P0-01/CR-B4-01 / Item101 BL-02 | `FAIL/30 INTERNAL_ERROR`，write=false，一次 mutation，最终观测不可得，pending 仍为 dispatched | 锁释放本地异常不得抹掉未知派发事实；应 `OUTCOME_UNKNOWN`、write=true、原 pending 保留、next recover |
| `test_cr_p0_02_route_address_is_not_a_usable_status_ip` | CR-P0-02 / Item100 BL-01 | `PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED`，verified=true | 非专用 IP 字段的 Route 地址不得满足谓词；status 应 `BLOCKED/20 VERIFY_UNAVAILABLE`、零写 |
| `test_cr_p0_02_route_address_never_produces_already_satisfied` | CR-P0-02 / Item100 BL-01 | `PASS/0 ALREADY_SATISFIED`，verified=true | apply 预检不得假 ALREADY/PASS；应 `BLOCKED/20 VERIFY_UNAVAILABLE`、零 mutation/pending |
| `test_cr_p0_02_route_after_initiated_leaves_intent_unknown` | CR-P0-02 / Item100 BL-01 | `PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED`，write=true，verified 历史，pending 被清 | initiated 后最终样本仍为 Route 假 IP；应 `OUTCOME_UNKNOWN`、write=true、pending 原 UUID、next recover |
| `test_cr_m5_01_unknown_current_with_saved_target_and_route_is_not_status_pass` | CR-M5-01 / Item100 BL-01 | `PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED`，verified=true | SavedNetwork 目标与当前 unknown SSID 跨记录拼接并采信 Route；应 `BLOCKED/20 VERIFY_UNAVAILABLE` |
| `test_cr_m5_01_unknown_current_with_saved_target_and_route_blocks_apply` | CR-M5-01 / Item100 BL-01 | `PASS/0 ALREADY_SATISFIED` | 跨记录拼接不得触发 apply 幂等假成功；应 `BLOCKED/20 VERIFY_UNAVAILABLE`、零写 |
| `test_cr_m5_02_unknown_current_after_initiated_is_not_verified_pass` | CR-M5-02 / Item100 BL-01 | `PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED`，write=true，observed=true，verified 历史 | initiated 后两类混合样本不得假 PASS/归档；应 `OUTCOME_UNKNOWN`、write=true、pending 原 UUID、一次 mutation |
| `test_cr_p0_03_unknown_nonempty_connectivity_blocks_before_write` | CR-P0-03 / Item100 BL-01 | `PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED`，write=true，一次 mutation，verified 历史 | 非空未知 connectivity 被当 `vpn/portal=false` 后 arm/dispatch；应 `BLOCKED/20 VERIFY_UNAVAILABLE`、零写/零 pending |
| `test_cr_m1_01_mixed_mutation_receipt_with_trusted_satisfaction_is_pass` | CR-M1-01 / Item101 BL-02 | `FAIL/30 CONNECT_REJECTED`，write=true，立即归档 rejected，未读最终稳定满足 | 混合 `Connection failed`/`Connection initiated` 不得先归档；最终两样本可信满足应 `PASS/0`、observed=true、verified 历史、一次 mutation |
| `test_cr_m1_02_mixed_mutation_receipt_without_final_observation_is_unknown` | CR-M1-02 / Item101 BL-02 | `FAIL/30 CONNECT_REJECTED`，write=true，主动归档 rejected | 最终终态不可观测时应 `BLOCKED/20 OUTCOME_UNKNOWN`、write=true、pending 原 UUID、next recover，不得无法观测即 rejected |
| `test_cr_m4_01_proxy_service_stderr_with_rc0_empty_stdout_is_not_false` | CR-M4-01 / Item100 BL-01 | `PASS/0`，write=true，一次 mutation，verified 历史 | rc0 空 stdout 且 stderr 服务异常线索被当无代理；应 `BLOCKED/20 VERIFY_UNAVAILABLE`、零写/零 pending |
| `test_cr_m4_02_google_guide_stderr_ambiguity_is_not_missing_packages` | CR-M4-02 / Item100 BL-01 | `BLOCKED/20 GMS_UNAVAILABLE`，并输出包存在性 false observations | 三候选 pm 均 rc0 空 stdout+stderr 线索时应 `VERIFY_UNAVAILABLE`，不得伪造包存在性否定或继续探测 |
| `test_cr_m4_02_google_verify_stderr_ambiguity_is_not_missing_packages` | CR-M4-02 / Item100 BL-01 | `BLOCKED/20 GMS_UNAVAILABLE`，data 内写 packages | 应 `VERIFY_UNAVAILABLE`，无伪造 packages、无后续 status/account、零写/pending |

## 契约分档与未激活提案

`BASELINE_EXISTING` 只断言现有契约与安全不变量可直接判定的行为：不得假 PASS/ALREADY、不得非预期写或清 pending、不得在已 initiated 时把 write 降为 false、不得把服务异常当可信否定。对 uncertain 枚举是否必须统一为 `verified=null` 等未决口径，基线安全断言只要求“不得为 true/不得 PASS”，没有假装 Item105 已批准。

`PENDING_CONTRACT_DECISION` 在独立 `tests/p0_pending_specs.py` 清单中，文件名不匹配 `test_*`，unittest discovery 不收集；runner 仅以 `SPEC_ONLY` 列出，既不计 PASS，也不是 skip：

| 提案 ID | 依赖 | 未选择/未实现的口径 |
|---|---|---|
| `PENDING-B2-OPTION-OPAQUE-BINDING` | Item101 BL-02、Item105 | 可选方案 A：批准有密钥的不透明目标绑定后，仅目标 A 的两样本满足可 verified 归档；不存 raw SSID |
| `PENDING-B2-OPTION-PROHIBIT-ARCHIVE` | Item101 BL-02、Item105 | 可选方案 B：同步契约禁止后续调用按当前目标自动归档，保留原 pending 待显式处置 |
| `PENDING-M2-OFFLINE-DISPOSE` | Item101、Item105 | 是否允许 exact-UUID 显式本地处置不依赖 live ADB 授权 |
| `PENDING-M3-UNCERTAIN-VERIFIED-NULL` | Item103、Item105 | 不确定出口的 `verified=null` 与 reason/scope 统一口径 |
| `PENDING-M6-PROTECTED-UTF8-SSID` | Item103、Item105 | protected manual 的受保护 UTF-8/空格 SSID 是否纳入；open apply 简单 ASCII 边界不随之放宽 |

B2 的基线红测只要求当前跨目标自动归档这一安全危害不发生，并采用现状已允许的保守 `PENDING_INTENT`；它没有自行选择 HMAC 或禁归档 owner 方案。任何 pending 方案只有在 Item105 批准、机器/可读契约同步并由 owner 选定后，才能另加 opt-in 断言并计入实现。

## Harness 能力与自测

| 能力 | 实现/自测 |
|---|---|
| 原始 bytes、chunk/delay | JSON 中 base64/hex 任意字节，分块 stdout/stderr 与间隔；`test_raw_bytes_and_chunked_stdout_preserved`、`test_permission_marker_crosses_chunk_boundary` PASS |
| 阻塞/半响应/取消 | 先 flush 前缀再阻塞，超时回 TIMEOUT 且丢弃部分 stdout；运行中取消回 initiated CANCELLED；两项自测 PASS |
| 孙进程持管/退出 marker | 父进程退出但合成孙进程继续持 stdout/stderr，外部 marker 在父/孙退出分别出现，1.75s 后释放；自测 PASS |
| in-process/CLI barrier | `Gate` 阻塞/释放 handler，线程中的 CLI check 在 barrier 后正常闭环；自测 PASS |
| 临时故障注入 | 一次性 `FaultIntentStore.mark_dispatched/archive` 与真实 OS acquire/release 后报告的 release 异常；故障耗尽可恢复；两项自测 PASS，B4 同时经真实合成子进程 marker 验证 |
| 独立 candidate root | runner 子进程把 `candidate/src` 置首位、test checkout root 次位；对仅含 `src/adbflow` 的外部 `UNVERSIONED_COPY` 临时副本实跑 harness `8/8 PASS` |

这些能力不修改生产构造器，不增加 `--adb`、state-dir 或 fake 开关。`SubprocessAdbTransport` 只通过既有测试构造 seam 执行 `tests/p0_fake_adb.py` 合成脚本，未执行真实 ADB 客户端。

## 实跑命令、退出码与耗时

所有 Python 命令均设置 `$env:PYTHONDONTWRITEBYTECODE='1'` 并使用 `py -3 -B`；单元测试另设 `$env:PYTHONPATH='src'`。

| 检查 | 命令摘要 | 实际结果 |
|---|---|---|
| 开始基线 | `git rev-parse HEAD` / `branch --show-current` / `status --short --branch` | HEAD=`1df61a0…`，分支正确，初始干净 |
| 改动前旧套件 | `py -3 -B -m unittest discover -s tests -p 'test_*.py' -v` | exit 0，85 tests，0 skip；16.366s |
| Harness 自测 | `py -3 -B -m unittest tests.test_p0_harness -q` | exit 0，8/8 PASS；2.625s（约 3.6s wall 含启动） |
| 最终专用 runner | `tests/p0_regression_runner.py --mode all --include-pending --candidate-root <本 checkout> --json-out tests/evidence/p0-regression-1df61a0.json --markdown-out tests/evidence/p0-regression-1df61a0.md` | exit 0，41.422s；harness 8/8、控制 3/3、红 21/21、错误 0、PENDING 5 SPEC_ONLY |
| 修复后期望校验（负向验证） | 同一 runner 加 `--expect-baseline-green` 对 1df | exit 1，baseline green 0/21、unexpected 21，证明该模式不会把 1df 的已红行为误报为修复绿 |
| 改动后旧 85 项 | 显式运行九个原测试模块 | exit 0，85 tests，0 skip；unittest 13.155s / wall 13.899s |
| 普通 discovery 红可见性 | `py -3 -B -m unittest discover -s tests -p 'test_*.py' -q` | exit 1，116 tests，21 failures，0 errors，无 skip；25.852s。21 个失败正是预期基线红项，其余 95 项通过 |
| 独立 candidate 副本 | runner `--mode harness --candidate-root <外部临时 src-only 副本>` | exit 0，harness 8/8，candidate commit=`UNVERSIONED_COPY`，证明 tests 来自本 checkout、生产 import 来自 candidate |

最终证据 JSON 记录：mode=`red_collection`，generated_at=`2026-12-28T11:01:23Z`，candidate checkout/test oracle=`b8dd88c77519d376796ff92213f84110d1d78ace`，生产源最后提交=`1df61a00bd4ba8eb54853603d59335c385a6016a`，`production_src_worktree_clean=true`、`production_src_matches_checkout_head=true`。

## Runner 用法与新 H0 复跑计划

当前 1df 红收集：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
& py -3 -B tests/p0_regression_runner.py `
  --candidate-root C:/PATH/TO/CANDIDATE `
  --mode all --include-pending `
  --json-out C:/EXPLICIT/adbflow-results.json `
  --markdown-out C:/EXPLICIT/adbflow-results.md
```

新 P0/H0 修复后复跑时加 `--expect-baseline-green`；此模式下 21 个原红项必须真实 PASS，任一仍失败、意外通过/失败或收集错误均使 runner 非零退出：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
& py -3 -B tests/p0_regression_runner.py `
  --candidate-root C:/PATH/TO/READONLY_H0_CHECKOUT `
  --expect-baseline-green --include-pending `
  --json-out C:/EXPLICIT/h0-results.json `
  --markdown-out C:/EXPLICIT/h0-results.md
```

后续步骤：

1. 等 Item105 批准生产修复与契约决定后，由协调者钉死只读 H0 SHA/独立 candidate checkout；本分支不等待或猜测该 SHA。
2. 以 H0 checkout 为 `--candidate-root`，tests/harness 仍取本 test-only 分支；确认 JSON 的 production source commit 是 H0、真实 ADB/凭据/网络仍为零。
3. 先用 `--expect-baseline-green` 跑全 21 项，逐项以 actual/expected 和新证据签收；若仍红，保留失败原因，不改生产或放宽断言。
4. Item105 若批准某个 pending 方案，再新增已批准方案的 opt-in 测试并同步契约；未批准项继续保持 `PENDING_CONTRACT_DECISION/SPEC_ONLY`，不计通过。

## 未覆盖与后续范围

- B3 跨进程 approve/revoke 与复杂锁竞态不在本分支覆盖，归 `qa/adbflow-p0-races`；本分支只提供并在自测中使用 `Gate`/CLI barrier 与 OS 锁故障原语，不进入、不复制 `verification/p0_races`，不把 harness 自测冒充 B3 产品回归。
- 独立 contract-envelope 矩阵归 `verify/adbflow-contract-envelope`；本分支不进入或改写 `verification/contract_envelope`，只引用其后续证据接口。
- M2/M3/M6 仅在 pending 清单给提案映射；M7/M8、CR-P1-01..14、CR-P2-01/02 仅保留首交付 backlog。半响应/取消/持管、锁故障和缺包服务线索夹具已具备，但这不等于这些 P1/P2 产品语义已全部落成红回归。
- 仍未验证任何真实 API30–36/OEM tuple、真实 Wi-Fi framework/GMS/MMS 输出、人机 UI、真机写入/恢复、受保护网络或真实 Google 账号；本证据不扩大认证组合或支持声明。

## 最终本地状态

本报告与两份 runner 输出作为第二个聚焦本地提交加入 test-only 分支；不 push、不 merge。最终干净 HEAD 与提交清单由本 worker 的 `worker_done` 回报。证据生成时仓库无 `__pycache__`、`.pytest_cache`、`.pyc/.pyo` 或临时日志；最终提交前再次执行 `git diff --cached --check`、`git status --short --branch` 与相关路径 diff 核验。
