# AdbFlow 独立 G2 只读复核记录：c48299c

## 1. 结论

- 冻结对象：`c48299c58f474eff25f66b1bd66ec9d958b2f40b`，parent `ee5e2ae1d0f594b8e2de267c02a95949b38f054f`，tree `2854f4939e34e924900c757bc69f8e4d191ff2d0`。
- e0→ee5e 是已签 G1；ee5e→c482 只新增/更新 15 个 docs/G2 脱敏证据与链接（97 insertions），production/contract/README/certified/seam 哈希完全相同；以 c482 为只读执行快照。
- 真实 G2 只读结论：**窗口有效、单授权设备可见、无 pending、无写/连接/认证；但 QA 只读契约判定 FAIL**。`check` 的 UNSUPPORTED_OS 合法；`google.guide` 与 `wifi.status` 实际也返回 UNSUPPORTED_OS，而 e0 `operations_reasons` 不允许，构成 D-QA-G2-01。
- 只读窗口已完成并释放；没有执行 `wifi_open_apply`、auth/intent mutation、connect/toggle、manual completed、Google 正例、Google/OTP 登录或任何设备写入。

## 2. 不可变对象与执行边界

只从 git object 核验并以 `git -c core.autocrlf=false archive ee...c482` 解包至 gitignored `artifacts/candidate-c48299c`；64 文件、436128 字节。以下哈希与 e0/ee5e 相同：

| 文件 | blob | SHA-256 |
|---|---|---|
| contract_v1.json | `a3486ef9c1443b40993713e0331bde953f830c3f` | `3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e` |
| README.md | `6047e57811ec7108bcec6198dfa6b2394bb33f30` | `49124ef1529c7f1e2dcc2f9a320e60bd9e13d95d8e164c0401d8c8597bbe8699` |
| certified_combos.json | `fc0c305df3e15f762b61b444f0b0cd5ce38d650c` | `87b786eed7eb7d39f41473c638e816cb2630192b93bdbf158054a8b89c46c1f4` |
| transport.py | `eee6422a255d1c8d0d51e58e6bfd1f0109934e32` | `043bb09a6e5d9e8b97f3abbe88a6845bf474b308b6ddceb39cc5e31187c9a44b` |
| workflow.py | `78a9dc7635841611bef327327409bb055a141f5e` | `8a3b4319841657f9607c327f77a96125a940584b5d32189e9e640c60939e017b` |
| tests/helpers.py | `5bd9611c5aca8d5d1e7646600a3950ff8c15ffe3` | `4b2c8714683019440c7814ad74fded4a268abb5b659143b891353862c05103a6` |

运行只从该快照设 `PYTHONPATH=artifacts/candidate-c48299c/src` 调 `python -m adbflow`。未传 `--adb`，未以 PATH/cwd 替换；生产 transport 使用固定 `C:\Program Files\Adb\platform-tools\adb.exe` 与 hash pin。实现方报告仅作背景，未当成 QA 证据。

## 3. 授权、主机与 inventory

- 授权 metadata：alias=`cmf-g2`；purpose=`phase1-readonly`；actions 恰为 `check, google_guide, google_verify, wifi_protected_verify, wifi_recover, wifi_status`，无 `wifi_open_apply`；expires=`2026-12-28T11:53:51Z`；not_timeprice=true。
- runner 开始 UTC `2026-12-28T10:11:52Z`，完成 `10:11:57Z`，均早于到期。candidate auth expiry `2026-12-28T11:53:51.070462+00:00` 与 metadata 秒级一致；alias/purpose/actions/revoked/not_timeprice/无 open approval 全部一致。
- 固定 ADB `version`：退出 0，ADB 1.0.41、Version 37.0.3-16887417；文件大小与 pin 一致，SHA-256 `bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee` 与候选 pin 一致。
- 固定 ADB inventory 当前只看到 **1** 台：state=`device`、usb_eligible=true、product=`CMF`、model=`comtek_premium`、device=`rk_pad_premium`。原始 serial 仅在 runner 内用于显式传参；证据只记 masked `[REDACTED_SHA256_875932e52747]` 与授权别名。
- 初次只读预检由候选 CLI 运行 inventory/auth list/intent list，均 rc0：inventory PASS/0、auth.list PASS/0、intent.list PASS/0 且空。runner 随后重复同类只读以生成独立证据。
- 初始 pending=0；候选 auth list 唯一授权 alias cmf-g2，masked 与 inventory 同值。

## 4. 实际只读 actions 与契约判定

产品结果与 QA 判定分列；所有 envelope 均由 QA e0 checker 检查顶层/嵌套 schema、operation/mode/reason 白名单、固定 error、manual/observations/data、exit 与事实字段。

| action | 产品 state/exit/reason | QA 判定 | 观察 |
|---|---|---|---|
| inventory | PASS/0 INVENTORY_OBSERVED | PASS | 主机单 CMF device；仅主机 inventory PASS，不等于设备支持 PASS |
| auth.list | PASS/0 AUTHORIZATION_LISTED | PASS | 元数据一致、无 wifi_open_apply、未过期 |
| intent.list（前） | PASS/0 INTENT_LISTED | PASS | `data.intents=[]` |
| check | BLOCKED/20 UNSUPPORTED_OS | **PASS（安全拒绝符合契约）** | reason 属于 check operations_reasons；write/observed=false、verified=false、obs/data 空 |
| google.guide | BLOCKED/20 UNSUPPORTED_OS | **FAIL（契约违约）** | reason 不在 google.guide operations_reasons；write/observed=false、无 manual/凭据/UI/写 |
| wifi.status | BLOCKED/20 UNSUPPORTED_OS | **FAIL（契约违约）** | reason 不在 wifi.status operations_reasons；随机无秘密 SSID 只经 stdin pipe；write/observed=false、无输出/磁盘泄漏 |
| google.verify waiting（人工信号，非正例） | MANUAL_REQUIRED/10 GOOGLE_HUMAN_REPORT_WAITING | PASS | 无账号/OTP/登录/Google 正例；write/observed=false，manual 模板与 data/observations 契约通过 |
| intent.list（后） | PASS/0 INTENT_LISTED | PASS | `data.intents=[]`，无 pending |
| inventory（后） | PASS/0 INVENTORY_OBSERVED | PASS | 仍只看到同一授权 CMF state=device |

所有 9 个 runner envelope 的 `write_dispatched=false`、`observed_transition=false`；7 个契约通过、2 个违约。候选 real output 只提供 `UNSUPPORTED_OS` 固定原因，`observations={}`，**未输出 numeric API/SDK**。QA 没有运行 raw getprop/dumpsys 扩大权限，因此不自行宣称/复核 numeric API37；可独立确认的是候选 check 对外报告的允许 BLOCKED reason 为 UNSUPPORTED_OS。该主机 inventory 与服务不可观测原因不构成支持声明。

## 5. 缺陷 D-QA-G2-01

- 位置：候选 `src/adbflow/workflow.py`，`_identity` 对 API 越界抛 `ReadFailure(UNSUPPORTED_OS)`；外层 `_op_google_guide`、`_op_wifi_status` 直接将其经 `execute` 转为该 operation 的 Outcome，没有映射到各 operation 允许的安全阻塞 reason。
- QA 证据：e0 冻结 `operations_reasons.check` 含 UNSUPPORTED_OS，因此 check QA PASS；`operations_reasons["google.guide"]` 与 `operations_reasons["wifi.status"]` 不含 UNSUPPORTED_OS，QA checker 两条均报 `reason_not_allowed_for_operation`。
- 影响：产品仍以 BLOCKED/20 安全停止、无写入/无泄漏/无假 PASS，但机器消费者会收到不在封闭白名单的原因，违反唯一契约。不得因“BLOCKED看起来安全”放过；需实现方用允许 reason（例如各 operation 白名单内原因）或权威契约修复，QA 不代修、不移动规范。
- 这是真实只读输入暴露的 G2 契约缺陷，不回写 G1 SIGN；G1 的 fake/interface 结论仍有效。

## 6. 资源缺口与 NOT_RUN

| 场景 | 判定 | 原因 |
|---|---|---|
| 开放无门户自动正例 | NOT_RUN / action NOT_AUTHORIZED | 无批准隔离开放 AP；授权无 wifi_open_apply |
| WPA2/WPA3 人工输入与保存复用 | NOT_RUN | 无批准受保护 AP、无人工输入窗口；未运行 manual completed/密码/连接 |
| Google 登录/注册正例 | NOT_RUN | 无专用 GMS 账号/人工窗口；未运行 completed/verify 正例、无 OTP/token/Cookie |
| wifi recover | NOT_RUN | pending 为空，无可恢复目标 |
| API/OEM 支持宣称 | NOT_RUN / 不支持声明 | 生产认证矩阵空；真实设备只读显示 OS 检查先停，未做能力正例 |
| G2 发布整体 | NOT_RUN + 当前只读缺陷 | 只读窗口资源不足且 D-QA-G2-01 待修；不能签发布 |

## 7. 结束释放检查

- 完成 UTC `2026-12-28T10:11:57Z` 仍在授权有效期内。
- `intent list` 后为空，pending count=0；inventory 后仍恰一台 state=device CMF。
- QA runner 用候选 `CanonicalLockManager` 对 canonical device 非阻塞 acquire/release 成功，表明无遗留持锁；所有 CLI 子进程同步结束，background=0。
- sanitized serialization check：raw serial absent=true；随机受限 SSID absent=true。证据不含 raw serial、SSID、raw subprocess stdout/stderr、账号/凭据。
- **只读窗口已释放**；之后未再运行目标或 host ADB 命令。

## 8. 命令与证据

```powershell
# 先核 UTC 10:03:54Z < expiry；c482 object 核验并禁用 autocrlf 精确 archive 到 artifacts/candidate-c48299c
$env:PYTHONPATH = (Resolve-Path -LiteralPath artifacts/candidate-c48299c/src).Path
py -3.14 -m adbflow inventory            # rc 0，PASS/0，脱敏单设备
py -3.14 -m adbflow auth list            # rc 0，PASS/0，授权 metadata
py -3.14 -m adbflow intent list          # rc 0，PASS/0，pending 空
py -3.14 -m compileall -q qa             # rc 0
py -3.14 -m qa.stage1.g2_readonly --candidate-root artifacts/candidate-c48299c --evidence docs/qa/evidence/stage1-independent-g2-readonly-c48299c.json
# QA runner 完成只读与释放检查；exec 观测退出码 1；evidence summary FAIL，9 envelope、7 合法、2 违约
```

QA runner 首次启动在读取固定 ADB binary pin 属性时因 QA 适配器未暴露 `PINNED_ADB_SIZE` 返回失败；该次在 host/target ADB 命令前停止，属于 QA 工具问题，修正 QA 分支后重跑。上述最终证据只取修正后完成的一轮；产品缺陷不是该 QA 工具失败。

- [G2 只读 sanitized evidence](evidence/stage1-independent-g2-readonly-c48299c.json)
- 产品各动作真实进程退出：inventory/auth.list/intent.list 0；check/google.guide/wifi.status BLOCKED/20；google.verify waiting MANUAL_REQUIRED/10。
- Evidence summary：total envelopes 9、contract valid 7、violating 2、target read-only actions 4、window_released=true、QA verdict FAIL。真实输出逐字节扫描 raw serial/随机 SSID 均 absent。
