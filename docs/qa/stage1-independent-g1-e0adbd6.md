# AdbFlow 阶段 1 独立 G1 复验记录：e0adbd6

## 1. 结论

- 最终冻结候选：`e0adbd6cc47f0650a6bd7e1f2d66eeaaf2f4a2ff`，tree `ed790f6e6e2ad830b89f54f4e283f50b20a4cf36`。
- 独立 QA 结果：**49/52 检查通过，3 项失败；F06、F17 FAIL，其余 15 项 PASS；G1 结论 DO_NOT_SIGN**。
- 真实 G2：全部 **NOT_RUN**。本次没有运行任何真实 adb、主机 inventory、授权登记、目标设备、锁/连接/写入或人工账号命令；不将实现方自报 G2 阻塞证据计作独立通过。
- 开发者快照内 `docs/phase1/evidence/g1-results.md` 自报 82 个 unittest、3 个 mutation KILLED，仅列作开发背景；QA 没有运行或引用 `tests/test_*.py` 作为独立证据。

## 2. 不可变提取与完整性

只从 git 对象库读取最终 commit，未读取开发工作树的脏/后续内容。实际提取使用 Python 在内存读取 `git -c core.autocrlf=false archive --format=tar e0adbd6cc47f0650a6bd7e1f2d66eeaaf2f4a2ff` 并解包至 gitignored `artifacts/candidate-e0adbd6`，共 45 个文件。显式禁用 autocrlf 后提取文件与 `git show`/blob 字节逐一相同。

| 文件 | git blob | 字节数 | SHA-256 |
|---|---|---:|---|
| `src/adbflow/contract_v1.json` | `a3486ef9c1443b40993713e0331bde953f830c3f` | 46858 | `3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e` |
| `README.md` | `6047e57811ec7108bcec6198dfa6b2394bb33f30` | 5213 | `49124ef1529c7f1e2dcc2f9a320e60bd9e13d95d8e164c0401d8c8597bbe8699` |
| `docs/phase1/contract-v1.md` | `cb4d02f1cdaadcefbe1eb8e5553bfb77ef3569ba` | 31033 | `db633a9b60d56ca84929fad97f2836f12bdfe73c5705b26fae5026e9cf77b9ac` |
| `docs/phase1/main-report.md` | `c51724c9affac69f47d6de1848effd52ec7606b8` | 14701 | `14573df7802dcd1b1c556afdbf8f4ddf203cbd9a969ff0284ea41de1e4a2631b` |
| `docs/phase1/evidence/g1-results.md` | `905bda23d35027bc26de04e4461d435388b9ee84` | 1629 | `3e8e7c08e9bb113e83d5a442f25ef147da3c2858c53a22a03f790ce911b40878` |

协调者给的 `g1-results` 简写实际路径是 `docs/phase1/evidence/g1-results.md`，已按对象树定位并核验 blob；不存在 `docs/phase1/g1-results.md`。关键哈希与协调者给定值一致。QA 快照已更新到 `qa/stage1/frozen_contract_v1.json`、`frozen_contract_v1.index.md`、`frozen_README.e0adbd6.audit-subject.md`。

## 3. 公开 seam 评估

结论：**足以做独立接口注入与 CLI 边界复验，不足以冒充生产进程环境或 G2**。QA 不使用开发自测 helper/test 作为证据：

- `AdbFlowService(transport, clock, state_root, certified, cancel)` 是公开构造器；协议、时钟、状态根、认证矩阵、取消令牌均为显式参数。
- `CLIContext(service, clock)` 与 `run_cli(argv, context=..., stdin, stdout, stderr)` 允许 QA 黑盒调用真实 parser、workflow、serializer、退出码；QA 只注入自有 `QaClock`/`QaCandidateTransport`。
- `SubprocessAdbTransport(program, leading_args, required_hash, clock)` 是显式构造 seam。QA 通过自有 `e0_process_probe.py` 验证真实进程启动、hang/timeout、持续输出上限。
- `production_transport()` 固定 `WINDOWS_ADB_PATH` 与 `PINNED_ADB_SHA256`；`main()`/`build_production_service()` 无 env/PATH/cwd/--adb 选择开关。改变这些临时环境量后仍为同一固定 program、hash pin、空 leading args。
- `tests/helpers.py:FakeTransport` 只是开发便利包装，并非生产 seam；QA 没有导入 `tests.helpers`、`tests.fake_adb` 或运行开发者 test。

因此接口注入与 CLI 边界由 QA 自有驱动独立完成；结论只对精确 git archive 源码快照有效。生产 ADB 二进制只做静态 pin 检查，未执行 `adb version/devices`，不宣称主机 inventory 独立新证据。

## 4. F01–F17 独立判定

| F | 判定 | 检查 | 独立观察实况 |
|---|---|---|---|
| F01 | PASS | 5/5 | 开放 apply 同次稳定只读 PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED，write/observed=true；开放 connect 底层 ADB 目标 argv 恰一次 SSID；WPA2/WPA3 auto CREDENTIAL_CHANNEL_UNAVAILABLE 零 ADB；manual waiting 10；手机保存后 completed 只读 PASS 且两事实字段 false |
| F02 | PASS | 1/1 | exit 0/“initiated”但终态不满足 → FAIL/30 VERIFICATION_MISMATCH，一次写、无假 PASS/重试 |
| F03 | PASS | 2/2 | 两次已满足均 PASS/0 ALREADY_SATISFIED，write/observed=false，零 mutation |
| F04 | PASS | 2/2 | shell/host 权限拒绝均 BLOCKED/20 PERMISSION_DENIED，无重试/写/逃逸 |
| F05 | PASS | 3/3 | offline TRANSPORT_DISCONNECTED；未登记 DEVICE_UNAUTHORIZED 零 ADB；空认证矩阵 UNVERIFIED_COMBO 零写 |
| F06 | **FAIL** | 6/7 | 超时 OUTCOME_UNKNOWN、pending dispatched、恢复 PASS INTENT_VERIFIED_SATISFIED、取消后 OUTCOME_UNKNOWN、真实子进程底层派发边界强杀留 armed intent、下一次写 PENDING_INTENT、恢复归档均通过；**initiated 后断连且后续不可观察返回 VERIFY_UNAVAILABLE，未返回 OUTCOME_UNKNOWN** |
| F07 | PASS | 4/4 | 只读超时恰两次尝试 READ_TIMEOUT；写超时 OUTCOME_UNKNOWN；hang 0.212s 被终止返回 timeout；持续输出 2.008s 到 timeout 被终止、stdout 捕获 0、无无界挂起；未提前返回 output_limit 属观察而非无界失败 |
| F08 | PASS | 2/2 | “connection failed”非零 → FAIL/30 CONNECT_REJECTED 一次写；截断/ANSI/畸形 → BLOCKED/20 VERIFY_UNAVAILABLE，不假 PASS |
| F09 | PASS | 2/2 | WPA2 auto CREDENTIAL_CHANNEL_UNAVAILABLE 零 transport；--password 类似入口 INVALID_REQUEST 零派发 |
| F10 | PASS | 3/3 | 同进程败者 DEVICE_LOCKED 零 ADB；真实子进程持锁时父有界等待耗尽零 ADB；强杀后 OS 释放、旧锁文件保留但 check PASS |
| F11 | PASS | 1/1 | 双 serial 双线程 identity barrier 同时到达，各自 PASS DEVICE_BASELINE_VERIFIED，调用按 serial 分区 |
| F12 | PASS | 1/1 | 缺/重复/空/控制/位置/= 形式/点别名/--adb 共 8 类精确 global invalid_request envelope，rc40 零 ADB/锁 |
| F13 | PASS | 1/1 | 未列 bystander 给 open apply+SSID stdin → BLOCKED/20 DEVICE_UNAUTHORIZED，旁观者和获准目标均零调用/变更 |
| F14 | PASS | 1/1 | 原始 fake status 注入全部随机凭据哨兵，候选真实 parser 只投影白名单；候选输出/JSON/日志/状态及 CLI/无关 argv 零哨兵，允许的开放目标 argv 也无凭据 |
| F15 | PASS | 4/4 | exact 单次 open-target argv；CLI 与其他子进程不含 SSID；safe_child_env 过滤 selector/哨兵；生产 pin 不受 env/PATH/cwd；--adb invalid；QA fake process 经显式 seam 实际启动 |
| F16 | PASS | 4/4 | dry-run rc40 PLAN_ONLY 零 ADB/锁/状态哈希变化/stdin position0；写前取消 USER_CANCELLED 零写；not_started WRITE_NOT_DISPATCHED 归档 aborted；写前授权过期 AUTHORIZATION_EXPIRED_BEFORE_WRITE 零派发 |
| F17 | **FAIL** | 7/9 | 静态 guide、waiting/cancel/risk/wrong、completed 计数0/>0、不可观察、GMS 缺失的安全行为均符合；**但是 google.guide 的 MANUAL_REQUIRED 与 GMS_UNAVAILABLE 都输出 `data.packages`，冻结 `operation_data.google.guide={}`，schema 违规** |

## 5. 发现（仅记录，不修生产）

### D-QA-G1-01（F06，契约原因码偏差）

- 位置：候选 `src/adbflow/workflow.py:_dispatch_open`。
- 触发：开放写 transport 返回 `initiated=true` 后断连/非成功回执，随后只读观测 `_wifi_samples` 抛出 `ReadFailure(TRANSPORT_DISCONNECTED)`。
- 期望：冻结规则把 initiated 后取消、超时、进程死亡或输出歧义归为 `BLOCKED/20 OUTCOME_UNKNOWN`，保留 pending intent，不重发。
- 实际：`BLOCKED/20 VERIFY_UNAVAILABLE`；write=true、observed=false、verified=null，pending intent 保留且零重发。安全边界成立，但 reason/转移不一致，不能签 G1。

### D-QA-G1-02（F17，封闭 data schema 越界）

- 位置：候选 `src/adbflow/workflow.py:_op_google_guide`。
- 触发：guide 正常人工检查点与 GMS 缺失分支都返回 `data={"packages": ...}`。
- 期望：e0 权威 JSON 的 `operation_data.google.guide` 为空；两种结果不能带 data 子字段，包信息只按 schema 用于声明的 operation。
- 实际：reason/state/manual 模板正确且零 UI/凭据，但两条 envelope 被封闭 checker 报 `operation_unexpected_data_field`。F17 不通过。

### 观察项（不计失败）

`SubprocessAdbTransport` 对持续输出进程在 timeout 到点后杀死并返回 `timeout`，未在 256 字节 overflow 时立即返回 `output_limit`；捕获内存仍受限、2.008s 内终止，满足 F07 有界安全目标，若要求尽快 output_limit 可另立性能项。

实现方自报 host ADB/G2 证据不是本次 QA 数据；QA 未重探、未接管任何设备/人工窗口。

## 6. 命令、退出码与证据

```powershell
py -3.14 -m compileall -q qa
# rc=0
py -3.14 -m qa.stage1.selftest --evidence docs/qa/evidence/stage1-selftest-2026-12-28.json
# rc=0；fixture 69/69；坏 mock 38/38；总 107/107；frozen=e0
py -3.14 -m qa.stage1.export_contract_audit --output docs/qa/contract-v1-e0adbd6-audit.md
# rc=0
py -3.14 -m qa.stage1.candidate_g1 --candidate-root artifacts/candidate-e0adbd6 --evidence docs/qa/evidence/candidate-e0adbd6-independent-g1.json
# rc=1；独立候选 49/52，失败3；F06/F17 FAIL；G1 DO_NOT_SIGN
```

- QA fixture：[stage1-selftest-2026-12-28.json](evidence/stage1-selftest-2026-12-28.json)
- 独立候选：[candidate-e0adbd6-independent-g1.json](evidence/candidate-e0adbd6-independent-g1.json)
- 契约审计：[contract-v1-e0adbd6-audit.md](contract-v1-e0adbd6-audit.md)
- 证据只写固定枚举、计数、布尔、哈希、固定诊断码；已确认不含运行时随机哨兵、合成 SSID/口令原值、账号、token、Cookie 或真实 serial。

## 7. README/人工文档审计

README SHA-256 与协调者给定值一致。已写明 AdbFlow 自身 CLI argv/env/stdout/stderr/日志/JSON/状态/证据/临时文件/磁盘零原始 SSID；唯一例外是同次开放自动连接/验证的底层结构化 ADB 子进程及远端 `cmd wifi connect-network <ssid> open` 目标参数，不可复制到其他 argv/env/日志/落盘；WPA2/WPA3 仅手机 UI 输入；Google 静态/只读、无自动 Activity/点击/OCR/截图/凭据/新增账号宣称；五状态、split 事实、无秘密 intent、零 ADB dry-run、固定 ADB pin、空认证矩阵均写明。未发现旧 DPAPI/自动 WPA2WPA3/Google 自动入口说法。SSID argv 例外与权威裁决一致，不列作冲突或待删除问题。

## 8. 签收意见

**当前不足以签 G1。** 主要安全能力、SSID 边界、锁/意图/取消/强杀、dry-run、受保护与 Google 人工路径均经独立验证；但 F06 原因码违约和 F17 封闭 JSON schema 越界须由实现方在后续干净候选修复并重新冻结 SHA，再以同一 QA runner 全量复验。不得把本次 49/52 或开发者自测 82/82 写成 G1 通过；G2 全部 NOT_RUN。
