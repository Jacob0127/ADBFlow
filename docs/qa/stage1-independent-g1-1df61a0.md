# AdbFlow 阶段 1 独立 G1 复验：1df61a0

## 1. 结论

- 候选 `1df61a00bd4ba8eb54853603d59335c385a6016a`，parent `c48299c58f474eff25f66b1bd66ec9d958b2f40b`，tree `28f49db0696ee0eb2fe0d8387cf8970ea41de679`。
- 独立 QA：**66/66 通过、fail0，F01–F17 全 PASS；新增 API29 3/3、API37 9/9；G1 SIGN**。不继承 ee5 旧签收，本轮对精确 1df archive 全量重跑。
- 只有 A 阶段 G1 rc0/fail0 后才启动真实只读 G2；G2 记录另见[同名只读报告](stage1-independent-g2-readonly-1df61a0.md)。

## 2. 不可变对象与 runtime diff

只从 git object 用 `git -c core.autocrlf=false archive --format=tar 1df61a00...` 解包至 gitignored `artifacts/candidate-1df61a0`；66 文件、445602 字节。c482→1df 共 7 文件、119 insertions / 12 deletions；runtime 仅 `src/adbflow/workflow.py`，另有 test state machines 与 docs/G2 证据。

| 文件 | blob | SHA-256 | 与 ee5e/e0 |
|---|---|---|---|
| contract_v1.json | `a3486ef9c1443b40993713e0331bde953f830c3f` | `3b1577f5…e47e` | 相同 |
| README.md | `6047e57811ec7108bcec6198dfa6b2394bb33f30` | `49124ef1…8699` | 相同 |
| certified_combos.json | `fc0c305df3e15f762b61b444f0b0cd5ce38d650c` | `87b786ee…c1f4` | 相同 |
| transport.py | `eee6422a255d1c8d0d51e58e6bfd1f0109934e32` | `043bb09a…9a44b` | 相同 |
| tests/helpers.py | `5bd9611c5aca8d5d1e7646600a3950ff8c15ffe3` | `4b2c8714…03a6` | 相同 |
| tests/fake_adb.py | `aa80e93e562f26ee02988c30bca60ca2e9e7f10e` | `56a693a1…02c2` | 相同 |
| workflow.py | `37ebd838e6dcb5e09a26ea44bed47c84bc643937` | `d1e0a500…50c2` | 本轮修复 |

QA 规范仍固定为 e0 机器契约，未移动 checker。runtime diff 只将 `_identity` 的越界原因参数化，并新增 `_preflight_identity`：`check` 用 UNSUPPORTED_OS，其余调用点用 UNVERIFIED_COMBO 且先 `reason_allowed` 校验，避免再发出 operation 不白名单原因。未新增入口、写重试、秘密面或放宽断言。

## 3. identity preflight 全调用点审计

静态扫描新 workflow 只有 `_preflight_identity` 内部调用 `_identity`；外层调用共 8 处：`check`、`wifi.status`、`wifi.connect` 无 pending、`wifi.connect` 有 pending、`wifi.manual` completed、`wifi.recover` 有 pending、`google.guide`、`google.verify` completed。QA runner 对 8 条路径全覆盖；dry-run 另证不触身份预检。

| 回归 | 实际状态/原因 | QA |
|---|---|---|
| API29 / API37 check | BLOCKED/20 UNSUPPORTED_OS | PASS，保持允许 reason |
| API29 / API37 wifi.status | BLOCKED/20 UNVERIFIED_COMBO | PASS，data/obs 空、零写 |
| API29 / API37 google.guide | BLOCKED/20 UNVERIFIED_COMBO | PASS，data/obs 空、零写 |
| API37 dry-run | NOT_RUN/40 PLAN_ONLY | PASS，零 ADB、stdin 未读、不触身份 |
| API37 wifi.connect 无 pending | BLOCKED/20 UNVERIFIED_COMBO | PASS，零写、零 intent |
| API37 wifi.connect 有 pending | BLOCKED/20 UNVERIFIED_COMBO | PASS，原 pending id 保留、无新写 |
| API37 wifi.recover 有 pending | BLOCKED/20 UNVERIFIED_COMBO | PASS，原 pending 保留、零写 |
| API37 wifi.manual completed | BLOCKED/20 UNVERIFIED_COMBO | PASS，零写、data/obs 空 |
| API37 google.verify completed | BLOCKED/20 UNVERIFIED_COMBO | PASS，零写、data/obs 空 |

## 4. 全量与证据

```powershell
py -3.14 -m compileall -q qa                                      # rc0
py -3.14 -m qa.stage1.candidate_g1 --candidate-root artifacts/candidate-1df61a0 --candidate-commit 1df61a00bd4ba8eb54853603d59335c385a6016a --evidence docs/qa/evidence/candidate-1df61a0-independent-g1.json
# rc0；66/66；fail0；F01-F17 全 PASS；API29=3/3；API37=9/9；G1 SIGN
```

QA fixture 自证仍为 70/70、坏 mock 38/38；开发者新自测只作背景，未替代本 runner。证据 [candidate-1df61a0-independent-g1.json](evidence/candidate-1df61a0-independent-g1.json) 已扫描无随机哨兵/口令/账号/token/Cookie 原值。真实命令仅在 A 成功后由独立只读 runner 执行，详见 G2 报告。

## 5. 签收

**G1 SIGN（仅精确 1df 源码的公开接口/CLI/fake-process 层），66/66。** 真实 G2 写入、连接、人工正例、账号/AP 资源仍不属 G1；后续只读真实证据不改变该签收范围。
