# AdbFlow 阶段 1 最终独立 G1 复验：ee5e2ae

## 1. 签收结论

- 最终不可变候选：`ee5e2ae1d0f594b8e2de267c02a95949b38f054f`；tree `cb806ab58da9cabd266f8596cd0342d65fc09c5e`；父 `c4fc60b90ebec15e3946f09b89080e1cfd45e81b`。
- 独立 QA：**54/54 通过，F01–F17 全部 PASS，G1 签收 SIGN**。签收范围仅冻结 git archive 源码、显式接口注入与 QA CLI 黑盒/fake-process 层。
- G2：全部 **NOT_RUN**。本次没有运行任何真实 adb、主机 inventory、授权登记、目标设备、锁/连接/写入、AP 或账号命令；真实窗口/人工未移交，不采纳实现方/协调者 G2 证据为 QA PASS。
- 开发者自报 84 项 unittest 仅作背景，QA 未运行/引用 developer tests/helpers 作为独立证据。

## 2. 不可变提取、哈希与差异审计

只从 git object 读取最终 commit：

1. `git cat-file -t ee5e...` = commit；`git show --no-patch` 确认 parent/tree。
2. 用 `git -c core.autocrlf=false archive --format=tar ee5e2ae1d0f594b8e2de267c02a95949b38f054f` 在内存取对象并严格解包到 gitignored `artifacts/candidate-ee5e2ae`；51 文件、409599 字节。
3. 对比 e0->ee5e：11 个文件、160 insertions / 10 deletions；production 只改 `src/adbflow/workflow.py`（8+/7-），另有 tests 与 docs/G2 自报证据；smoke 未触碰开发工作树。

| 冻结文件 | git blob | 字节 | SHA-256 |
|---|---|---:|---|
| contract_v1.json | `a3486ef9c1443b40993713e0331bde953f830c3f` | 46858 | `3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e` |
| README.md | `6047e57811ec7108bcec6198dfa6b2394bb33f30` | 5213 | `49124ef1529c7f1e2dcc2f9a320e60bd9e13d95d8e164c0401d8c8597bbe8699` |
| contract-v1.md | `cb4d02f1cdaadcefbe1eb8e5553bfb77ef3569ba` | 31033 | `db633a9b60d56ca84929fad97f2836f12bdfe73c5705b26fae5026e9cf77b9ac` |
| certified_combos.json | `fc0c305df3e15f762b61b444f0b0cd5ce38d650c` | 136 | `87b786eed7eb7d39f41473c638e816cb2630192b93bdbf158054a8b89c46c1f4` |
| tests/helpers.py | `5bd9611c5aca8d5d1e7646600a3950ff8c15ffe3` | 8476 | `4b2c8714683019440c7814ad74fded4a268abb5b659143b891353862c05103a6` |
| workflow.py | `78a9dc7635841611bef327327409bb055a141f5e` | 33581 | `8a3b4319841657f9607c327f77a96125a940584b5d32189e9e640c60939e017b` |

QA 分支继续使用 e0 冻结规范快照（机器契约、索引、README 与上表字节相同），未移动契约目标或放宽 checker。`certified_combos.json` 仍为生产空认证矩阵，seam 文件 `tests/helpers.py` blob 未变；公开 `AdbFlowService/CLIContext/run_cli/SubprocessAdbTransport` 构造仍可被 QA 自有 Clock/Transport/process probe 独立使用。

### 修复 diff review

- `_dispatch_open`：initiated 后同次可信终态观测出现的任何 `ReadFailure` 统一收窄为 BLOCKED/20 OUTCOME_UNKNOWN，保留 pending、单次写、next 只读 wifi.recover；不再降级 VERIFY_UNAVAILABLE，不新增重试/写入口。
- `_op_google_guide`：成功、GMS_UNAVAILABLE、NETWORK_UNAVAILABLE 均去掉未声明的 data.packages，仍只保留人工模板/只读 observations，无新增 UI/凭据面。
- developer tests 仅增加断言（state machines +52、validators +12），没有看到删减/弱化既有断言；结论仍以 QA runner 为准。

## 3. 缺陷闭合与全量结果

### D-QA-G1-01 闭合

QA 在 ee5 上实际确认 initiated=true 后：

- 断连/同次只读不可观察：BLOCKED/20 OUTCOME_UNKNOWN、write_dispatched=true、observed_transition=false、verified=null、pending phase=dispatched、mutation=1、锁释放、next=`{action:wifi.recover, reason_code:OUTCOME_UNKNOWN, automatic:false}`，无重发。
- 超时、派发后取消、OUTPUT_LIMIT 后不可获得可信终态：同一 OUTCOME_UNKNOWN 精确关系；恢复只在可信只读满足后 PASS INTENT_VERIFIED_SATISFIED 且两事实字段仍 false。
- 真实子进程在底层 ADB dispatch 边界强杀：runner 中断无产品退出码、armed intent 保留；下一次写 BLOCKED PENDING_INTENT 零 mutation；可信只读 recovery 归档。

### D-QA-G1-02 闭合

`google.guide` 三条分支均由 QA 封闭 checker 验证：

| 分支 | state/exit/reason | data |
|---|---|---|
| 正常静态指引 | MANUAL_REQUIRED/10 GOOGLE_HUMAN_GUIDANCE_REQUIRED | `{}` |
| GMS 缺失 | BLOCKED/20 GMS_UNAVAILABLE | `{}` |
| 网络不可用 | BLOCKED/20 NETWORK_UNAVAILABLE | `{}` |

三条均 write_dispatched=false、observed_transition=false、零 UI/写/凭据，manual 模板与 observation 白名单保持。NETWORK_UNAVAILABLE 是本次新增的独立 runner 断言，同时加入 QA fixture selftest 自证。

### F01–F17

| F | 结果 | QA 检查 | 复验要点 |
|---|---|---:|---|
| F01 | PASS | 5/5 | 开放同次稳定验证；WPA2/WPA3 auto 零 ADB；manual waiting 10；手机保存复用只读，两事实 false |
| F02 | PASS | 1/1 | exit0/initiated 但终态不满足 → FAIL VERIFICATION_MISMATCH，单写不重试 |
| F03 | PASS | 2/2 | 两轮 ALREADY_SATISFIED，write/observed false，零 mutation |
| F04 | PASS | 2/2 | shell/host PERMISSION_DENIED，零重试/写 |
| F05 | PASS | 3/3 | offline/unauthorized/UNVERIFIED_COMBO 安全阻塞 |
| F06 | PASS | 8/8 | 断连、超时、取消、OUTPUT_LIMIT 未明均 OUTCOME_UNKNOWN；恢复、真实强杀/重入阻断、单写/next只读/锁释放均通过 |
| F07 | PASS | 4/4 | 只读超时恰两尝试；写超时 OUTCOME_UNKNOWN；真实 hang/持续输出进程有界终止 |
| F08 | PASS | 2/2 | 非零确定拒绝 CONNECT_REJECTED；畸形/ANSI安全阻塞不假 PASS |
| F09 | PASS | 2/2 | 自动受保护路径零 ADB；password-like flag 全局 INVALID_REQUEST |
| F10 | PASS | 3/3 | 同进程/真实跨进程锁败者零 ADB；有界等待；强杀 OS 释放 |
| F11 | PASS | 1/1 | 双 serial 并发 barrier、调用分区 |
| F12 | PASS | 1/1 | 8 类解析拒绝，global invalid envelope，零 ADB/锁 |
| F13 | PASS | 1/1 | bystander 未授权零调用/零变更 |
| F14 | PASS | 1/1 | 全随机凭据哨兵原始污染不外泄；唯一开放目标 argv 也无凭据 |
| F15 | PASS | 4/4 | exact 单次开放目标 argv；CLI/其他进程零 SSID；env 过滤；生产 pin 固定；QA process seam 实际启动 |
| F16 | PASS | 4/4 | dry-run 零 ADB/锁/状态/stdin；写前取消/未启动/写前授权过期 |
| F17 | PASS | 10/10 | static guide/waiting/cancel/risk/wrong/completed 0 或 >0/不可观察/GMS 缺失/NETWORK 不可用；guide 三支 data={}；无跨调用基线/UI/凭据 |

## 4. 命令、退出码与证据

在 QA 分支根目录实际执行：

```powershell
py -3.14 -m compileall -q qa
# rc=0
py -3.14 -m qa.stage1.selftest --evidence docs/qa/evidence/stage1-selftest-2026-12-28.json
# rc=0；fixture 70/70；坏 mock 38/38；总 108/108；冻结规范=e0
py -3.14 -m qa.stage1.candidate_g1 --candidate-root artifacts/candidate-ee5e2ae --candidate-commit ee5e2ae1d0f594b8e2de267c02a95949b38f054f --evidence docs/qa/evidence/candidate-ee5e2ae-independent-g1.json
# rc=0；独立候选 54/54；失败0；F01-F17 PASS；G1 SIGN
```

- [ee5 候选 G1 证据](evidence/candidate-ee5e2ae-independent-g1.json)
- [QA fixture 自证证据](evidence/stage1-selftest-2026-12-28.json)
- [冻结契约审计](contract-v1-e0adbd6-audit.md)

证据为 sanitized JSON，仅保留固定枚举、计数、哈希、布尔与诊断码；已扫描无运行时随机 `QA_*` 哨兵、合成 SSID/口令原值、账号/token/Cookie/真实 serial。仓库中旧 `candidate-e0adbd6-independent-g1.json` 保留为失败历史证据，不覆盖。

## 5. 最终意见

**独立签收 G1（仅假件/接口/CLI 层）：PASS，54/54。** e0 两项缺陷均已闭合，无新缺陷；SSID 边界与 README 一致，生产 pin/空认证矩阵未变，无新秘密面或入口。真实 G2 仍全部 NOT_RUN；后续任何真实设备/AP/Google 窗口均需独立授权与人工步骤，不能由本次 G1 推得。
