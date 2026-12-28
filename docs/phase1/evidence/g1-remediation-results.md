# e0 后 G1 Major 修复实跑结果

执行日期：2026-12-28（Asia/Shanghai）。冻结基线是 `e0adbd6cc47f0650a6bd7e1f2d66eeaaf2f4a2ff`；本次只修复独立 QA 的 D-QA-G1-01 F06 与 D-QA-G1-02 F17 两项 Major，不修改契约、README、认证矩阵或 G2 真机状态。

工作目录 `C:\Users\admin38\orca\workspaces\AdbFlow\adbflow-phase1`，PowerShell，`PYTHONPATH` 指向本仓 `src`，Python 3.14.0 Windows。

| 命令 | rc | 最终结果 |
|---|---:|---|
| `py -3 -m unittest discover -s tests -p 'test_*.py' -q` | 0 | `Ran 84 tests in 13.008s`；`OK`；skip=0；含 `test_mutations` 三个真实变异子进程 |
| `py -3 -m compileall -q src tests tools` | 0 | 通过 |
| `py -3 tools/mutation_checks.py` | 0 | `exit0_is_pass: KILLED rc=1`、`missing_os_lock: KILLED rc=1`、`sentinel_leak: KILLED rc=1` |

新增或加强的断言：

- `test_initiated_write_without_trusted_terminal_observation_is_outcome_unknown`：已发出且 `initiated=true` 的写，在写后只读断连、超时、取消、输出上限四种情形都为 BLOCKED/20 OUTCOME_UNKNOWN，保留 pending，`write_dispatched=true`、`observed_transition=false`、`verified=null`、仅一次 mutation、next 只读恢复。
- `test_f16_cancel_before_dispatch_is_not_run_and_after_dispatch_is_blocked`：显式补充 transport `initiated=false` 的写前取消为 NOT_RUN/40 USER_CANCELLED，不产生 dispatched 或 pending。
- `test_f17_google_guide_is_static_manual_without_opening_or_credentials` 与 `test_f17_google_guide_unavailable_branches_have_empty_data`：guide 成功、GMS 缺失、网络不可用三个分支均严格 `data={}`；`operation_data.google.guide` 为空。
- `tests.validators.validate_envelope`：对每个 executable operation 强制 `data` 键集合必须是该命令 `operation_data` 的子集，不再只检查通用四类 data 根键。

本次没有真实 ADB 目标命令、写入、服务重启、授权登记或 G2 结论变化。
