# AdbFlow P0 B3/B4 红队 Runbook（test-only）

本目录只包含验证代码与脱敏结果，不改产品源码、官方测试、契约、认证矩阵或冻结候选。产品候选 SHA 固定为 `1df61a00bd4ba8eb54853603d59335c385a6016a`；本分支后续仅允许 test-only 本地提交，不改变产品候选。

## 精确命令

在候选仓库根目录执行单条非交互命令：

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:RT_OUT = Join-Path $env:TEMP 'adbflow-p0-redteam-out'
py -3.14 verification/p0_races/run_redteam.py --repo . --out $env:RT_OUT
```

`--out` 必须位于候选仓库之外；runner 会拒绝仓内输出目录。全量默认选择 26 个稳定 case。按 case_id 选择支持重复参数或逗号分隔：

```powershell
py -3.14 verification/p0_races/run_redteam.py --repo . --out $env:RT_OUT --case RT-B4-003
py -3.14 verification/p0_races/run_redteam.py --repo . --out $env:RT_OUT --case RT-B3-001,RT-B3-003 --case RT-B3-008
```

未选择的 case 在 `summary.json` 中记为 NOT_RUN，不会写成 PASS。

## 退出码与判定

- `0`：所选 case 全部 PASS，且 harness 自测全部 PASS。
- `1`：任一所选 case 为 FAIL、KNOWN_FAILURE、BLOCKED 或 NOT_RUN，或任一 harness 自测失败。1df 基线存在真实安全违规，因此全量红队命令预期退出 1。
- `2`：参数错误、候选产品树与固定 1df 不一致、基线提交缺失或输出目录在仓内等前置错误。
- `PASS`：不变量成立（或控制项成立）。
- `KNOWN_FAILURE`：基线预期会违反的稳定红项，断言确实失败且已复现。
- `FAIL`：基线预期 PASS 但实际违反的意外失败。
- `BLOCKED`：harness 自身前置/子进程协议失败，不能作为产品结论。

## 环境前置

- Windows + Python 3.14（使用 Windows 真实 OS 文件锁与 ACL 状态根）。
- 候选仓库可访问 git 对象 `1df61a00bd4ba8eb54853603d59335c385a6016a`，且 `src/`、`docs/`、`README.md`、`pyproject.toml` 与该基线一致。
- `--out` 与系统临时 state/lock 根均在候选仓库外；运行结束清理临时根，只保留脱敏产物。
- 全程仅使用注入的 `ScriptedTransport`、真实本地 Python 子进程、真实 OS 文件锁和合成 fixture；不调用真实 adb、设备、WiFi、Google、账号、凭据或生产状态。唯一 mutation 动词是 fake transport 上的 `shell cmd wifi connect-network`。

## Case 映射

| 面 | case_id | 基线预期 | 覆盖点 |
|---|---|---|---|
| B3 | RT-B3-001 | KNOWN_FAILURE | approve 读改写覆盖已提交 revoke（撤销复活） |
| B3 | RT-B3-002 | KNOWN_FAILURE | 两个并发 approve-open 丢失一个批准 |
| B3 | RT-B3-003 | KNOWN_FAILURE | revoke 在 apply 最终检查后、派发前提交仍 mutation |
| B3 | RT-B3-004 | KNOWN_FAILURE | register 替换授权 epoch 后旧 apply 仍 mutation |
| B3 | RT-B3-005 | PASS | 过期授权 connect 零 mutation/零 transport |
| B3 | RT-B3-006 | PASS | 已撤销授权 connect 零 mutation/零 transport |
| B3 | RT-B3-007 | PASS | offline/断连在身份预检零 mutation、无 pending |
| B3 | RT-B3-008 | PASS | 跨进程 canonical OS 锁：竞争者 DEVICE_LOCKED、仅一次 mutation |
| B4 | RT-B4-001 | KNOWN_FAILURE | initiated=true 后 mark_dispatched 抛 StateSecurityError 丢派发事实 |
| B4 | RT-B4-002 | KNOWN_FAILURE | 可信 verified 观察后 archive 抛异常丢派发/验证事实 |
| B4 | RT-B4-003 | KNOWN_FAILURE | 已验证归档后 CloseHandle 释放失败改写为 INTERNAL_ERROR/device=null |
| B4 | RT-B4-004 | KNOWN_FAILURE | mark_dispatched 的原子替换/持久化失败丢派发事实 |
| B4 | RT-B4-005 | KNOWN_FAILURE | verified archive 的原子替换/ACL 持久化失败丢派发事实 |
| B4 | RT-B4-006 | PASS | initiated 后、mark 前强杀：armed pending/UUID 保留并阻断重发 |
| B4 | RT-B4-007 | PASS | mark 后强杀：dispatched pending/UUID 保留、锁释放、阻断重发 |
| B4 | RT-B4-008 | PASS | 坏 pending schema（额外字段）fail-closed、零 transport、字节不变 |
| B4 | RT-B4-009 | KNOWN_FAILURE | 非 UUID intent_id 被校验接受、被 intent.list 输出且 CLI 无法本地处置 |
| B4 | RT-B4-010 | KNOWN_FAILURE | 非 UUID 含父目录穿越，自动 verified archive 逃逸 state root |
| B4 | RT-B4-011 | PASS | recover 身份不匹配阻断、不自动归档、保留 dispatched UUID |
| 邻近 B2/M1 | RT-M1-001 | PASS | 设备 A 的 pending 不被设备 B 的 satisfied recover 自动归档（B2 跨目标） |
| 邻近 M1 | RT-M1-002 | KNOWN_FAILURE | 写后仅 Connection failed 文本即早归档 rejected |
| 邻近 M1 | RT-M1-003 | KNOWN_FAILURE | 写后仅 permission 文本即早归档 rejected |
| 邻近 M2 | RT-M2-001 | KNOWN_FAILURE | 过期授权阻断本地 intent.dispose，且 reason 不在白名单 |
| 邻近 M2 | RT-M2-002 | KNOWN_FAILURE | 撤销授权阻断本地 intent.dispose，且 reason 不在白名单 |
| 邻近 M2 | RT-M2-003 | PASS | offline 下本地 dispose 成功、零 transport、仅 LOCAL_INTENT_METADATA verified |
| 邻近 M2 | RT-M2-004 | PASS | 错误但合法 UUID 拒绝处置、pending 字节不变、零 transport |

邻近 B2/M1/M2 结果在 `mapping` 中保持 `primary=null` 与 `adjacent` 列表，不混写为 B3/B4 PASS。

## 1df 基线结果

全量 1df 结果（产品候选 `1df61a0`）：

- PASS 11；FAIL 总计 15（其中 KNOWN_FAILURE 15、意外 FAIL 0）；BLOCKED 0；NOT_RUN 0。
- Harness 自测 4/4 PASS。
- Runner 退出码 1（存在真实基线安全违规）。
- 复跑确定性：两次全量运行的 `manifest.json` 所列 29 个脱敏文件 SHA-256 全部一致；case JSON 的 canonical `evidence_sha256` 可重算。

主要缺陷分组：

1. B3 auth 线性化：approve/revoke 为无 canonical device 锁的 read-modify-write，撤销可被旧 approve 写回；两个 approve 可互相覆盖；revoke 不参与 apply 的设备锁/epoch，提交后 apply 仍派发；register 可替换 epoch 而旧 apply 仍派发（RT-B3-001..004）。
2. B4/CR-P0-01：connect-network initiated=true 后，mark/archive 方法异常、原子替换持久化异常以及 CloseHandle 释放异常都会经 execute/run_cli 降级为 FAIL/INTERNAL_ERROR、write_dispatched=false；锁释放异常还产生 device=null，已验证归档也被抹成未写（RT-B4-001..005）。
3. B4 坏 UUID/恢复边界：IntentStore 只校验 intent_id 为字符串，非 UUID 被接受并输出；CLI parser 又无法寻址该值导致不可本地处置；含父目录穿越的值在自动 archive 时可逃逸 intent-history/state root（RT-B4-009..010）。
4. 邻近 M1：写后仅文本结果即归档 rejected，pending 被提前移除，后续可盲重发（RT-M1-002..003）。
5. 邻近 M2：intent.dispose 先做 wifi_open_apply 授权，过期/撤销时返回 AUTHORIZATION_EXPIRED（该原因不在 intent.dispose 冻结白名单）并留下 pending（RT-M2-001..002）；offline 且授权有效时本地处置正常（RT-M2-003 PASS）。

## Harness 自测与负控

- ST-P0-001：B3 approve/revoke 谓词接受线性化撤销终态，并拒绝撤销复活。
- ST-P0-002：B4 post-Popen 谓词接受真实 BLOCKED/OUTCOME_UNKNOWN+write=true，并拒绝 INTERNAL_ERROR+write=false/device=null。
- ST-P0-003：M2 谓词接受安全本地处置 PASS，并拒绝被授权阻断的 pending。
- ST-P0-004：复制候选源码到仓外临时 mutant 树，仅将 locking.py 的 OS 锁获取替换为 `_OsHandle(None)`，运行真实子进程 RT-B3-008 调度；谓词检出竞争者未被 DEVICE_LOCKED 且产生 2 次 mutation，证明负控能抓住缺失 OS 锁。

## 产物与证据字段

每次运行在 `--out` 下生成：`report.md`、`summary.json`、`self_tests.json`、`manifest.json`、`cases/<case_id>.json`。`manifest.json` 记录除自身外所有产物路径与落盘 SHA-256。

每个 case JSON 至少包含：`case_id`、`mapping`、`broken_invariant`、`candidate_sha`、`baseline_hashes`（contract/README/认证矩阵/ADB pin）、`participants`、`barrier`、`seed`、`schedule`、`loop_count`、`injection_point`、`expected`、`actual`（逐断言 expected/actual/ok）、`verdict`/`status`、`exit_code` 与各操作 `exit_codes`、`process_exit_codes`、`transport`（调用总数/顺序、mutation 数/顺序、脱敏签名）、`state_facts`、`lock_facts`、`envelope_facts`、`timeline`、`evidence_sha256`。

已提交的 1df 脱敏结果位于 `verification/p0_races/results_1df/`；完整报告见 `results_1df/report.md`，产物哈希清单见 `results_1df/manifest.json`。产物仅含合成 fixture 占位符、掩码 serial、canonical key 与脱敏事实；不含真实 serial/SSID/凭据/账号/OTP/token/Cookie 或运行时私有绝对路径。

