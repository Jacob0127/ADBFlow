# G2 reason 边界修复的 G1 实跑结果

执行日期：2026-12-28（Asia/Shanghai）。源修复基线为 `ee5e2ae` 加既有文档 `c48299c`；冻结契约、README、认证矩阵和公开测试 seam 不变。

| 命令 | rc | 最终结果 |
|---|---:|---|
| `py -3 -m unittest discover -s tests -p 'test_*.py' -q` | 0 | `Ran 85 tests in 13.485s`；`OK`；skip=0；含三个变异子进程 |
| `py -3 -m compileall -q src tests tools` | 0 | 通过 |
| `py -3 tools/mutation_checks.py` | 0 | `exit0_is_pass KILLED`、`missing_os_lock KILLED`、`sentinel_leak KILLED` |
| 定向 API37 回归 | 0 | `test_api37_out_of_range_identity_reason_is_operation_bounded` 通过，覆盖 check 与 2 个 QA 失败 operation 及 4 个同根因边界 |

本次只运行假件/临时夹具离线测试，没有目标 ADB、真实写入、服务重启、授权变更或 G2 真机复验。
