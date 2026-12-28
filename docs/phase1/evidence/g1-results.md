# 阶段 1 G1 实跑结果

执行时间：2026-12-28 16:45–16:53 +08:00。工作目录 `C:\Users\admin38\orca\workspaces\AdbFlow\adbflow-phase1`；shell PowerShell；`PYTHONPATH` 为本仓 `src`；Python 3.14.0 Windows。

| 命令 | rc | 结果 |
|---|---:|---|
| `py -3 -m compileall -q src tests tools` | 0 | 全部语法/字节码检查通过，无输出 |
| `py -3 -m unittest discover -s tests -p 'test_*.py' -q` | 0 | SSID 口径最终复跑 `Ran 82 tests in 12.360s`；`OK`；skip=0；含 `test_mutations` 内三个真实变异子进程 |
| `py -3 tools/mutation_checks.py` | 0 | `exit0_is_pass: KILLED rc=1`、`missing_os_lock: KILLED rc=1`、`sentinel_leak: KILLED rc=1` |
| `py -3 -m adbflow nonsense` | 40 | 严格单 JSON：`operation=invalid_request, mode=invalid_request, state=NOT_RUN, reason_code=INVALID_REQUEST`，零 ADB |
| `py -3 -m adbflow wifi connect --serial SYNTHETIC-EDGE-SERIAL --security open` | 40 | 严格单 JSON：`operation=wifi.connect, mode=dry_run, state=NOT_RUN, reason_code=PLAN_ONLY, write_dispatched=false, observed_transition=false`，无目标调用/状态写 |

测试输出未列示任何 skip；Windows junction、ACL、真实 pipe timeout/cancel 与子进程锁强杀测试全部实跑。三个变异体若“exit 0 即 PASS”、漏掉 OS 独占锁或输出环境 sentinel，分别使真实契约测试返回非零；因此门禁自检为 KILLED，而非存活。

入口 smoke 使用合成 `SYNTHETIC-EDGE-SERIAL`，stdout 仅含掩码不透明 alias；不是真机工程。本命令集没有真实目标 ADB、root、安装、授权变更、截图、录音或服务重启。
