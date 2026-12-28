# AdbFlow 独立 G2 只读复核：1df61a0（D-QA-G2-01 闭合）

## 1. 结论

- 严格先完成 A：`1df61a00bd4ba8eb54853603d59335c385a6016a` 独立离线 G1 **66/66、rc0、fail0、F01–F17 全 PASS、API29 3/3、API37 9/9、G1 SIGN**。只有该门禁全绿后才启动 B。
- B 真实 G2 只读：**QA PASS；9/9 envelope 通过 e0 checker，D-QA-G2-01 CLOSED**。`check` 仍合法 BLOCKED/20 UNSUPPORTED_OS；`google guide` 与 `wifi status` 现为允许的 BLOCKED/20 UNVERIFIED_COMBO、data/observations 空、零写。
- 真实写入/连接/认证/人工正例及 AP/GMS 账号资源均未运行；G2 发布正例门槛仍 NOT_RUN/No-Go。只读窗口已于 UTC **2026-12-28T10:28:37Z** 完成并释放，之后未再运行 ADB/设备命令。

## 2. Gate、提取与授权

- A 证据：[candidate-1df61a0-independent-g1.json](evidence/candidate-1df61a0-independent-g1.json)、G1 报告 [stage1-independent-g1-1df61a0.md](stage1-independent-g1-1df61a0.md)。
- 仅从 git object 以 `git -c core.autocrlf=false archive --format=tar 1df61a00...` 提取到 gitignored `artifacts/candidate-1df61a0`；66 文件。contract/README/certified/transport/helpers/fake_adb 与 ee5/e0 同 blob，runtime 只修改 reason scope。
- G2 runner 开始 UTC `2026-12-28T10:28:31Z`，完成 `10:28:37Z`，均早于 expiry `2026-12-28T11:53:51Z`。
- 授权 alias `cmf-g2`、purpose `phase1-readonly`、actions 仅 `check, google_guide, google_verify, wifi_protected_verify, wifi_recover, wifi_status`，无 `wifi_open_apply`，not_timeprice=true，revoked=false，approved_open_refs=[]。
- 固定生产 ADB：`C:\Program Files\Adb\platform-tools\adb.exe`，size/pin SHA-256 `bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee` 匹配，version rc0、ADB 1.0.41 / 37.0.3-16887417。
- 当次固定 production transport `devices -l` 只看到 1 台：state=device、usb_eligible=true、product=CMF、model=comtek_premium、device=rk_pad_premium。raw serial 只在 QA runner 进程内存用于显式传参；证据只写 alias `cmf-g2` 与 masked `[REDACTED_SHA256_875932e52747]`，inventory/auth masked 相同。

## 3. 实际只读结果

没有 runner 之外的独立预检或目标动作；runner 依次执行 9 个同名 CLI action。所有实际产品 `write_dispatched=false`、`observed_transition=false`。

| action | 产品结果 | QA 判定 | 数据/观察 |
|---|---|---|---|
| inventory | PASS/0 INVENTORY_OBSERVED | PASS | 单 CMF device、masked/alias 脱敏 |
| auth.list | PASS/0 AUTHORIZATION_LISTED | PASS | alias/purpose/actions/expiry/masked 一致 |
| intent.list 前 | PASS/0 INTENT_LISTED | PASS | intents=[] |
| check | BLOCKED/20 UNSUPPORTED_OS | PASS | reason 在 check 白名单；data/obs 空 |
| google.guide | BLOCKED/20 UNVERIFIED_COMBO | PASS | 新映射在白名单；data/obs 空、无 manual/UI/凭据 |
| wifi.status | BLOCKED/20 UNVERIFIED_COMBO | PASS | 随机无秘密 SSID 只经 stdin pipe；data/obs 空、无泄漏 |
| google.verify waiting | MANUAL_REQUIRED/10 GOOGLE_HUMAN_REPORT_WAITING | PASS | 非正例、无 completed/login/OTP，合同 manual 模板合法 |
| intent.list 后 | PASS/0 INTENT_LISTED | PASS | intents=[]、pending 0 |
| inventory 后 | PASS/0 INVENTORY_OBSERVED | PASS | 仍单 CMF state=device |

Product real exits：inventory/auth.list/intent.list 0；check/google.guide/wifi.status 20；google.verify waiting 10。QA 对 stdout 做严格单 JSON/字段/嵌套/reason/template/exit/事实检查：**9/9 合法，0 violations**。

候选 check 实际只报告固定 reason UNSUPPORTED_OS、observations={}；QA 不自行运行 raw getprop/dumpsys，也没有 numeric API/SDK 字段可作数值复核，因此本记录不宣称 numeric API37/SDK37，只确认候选合法报告 API 越界和随后 guide/status 的允许映射。

## 4. D-QA-G2-01 闭合证据

- c482 只读窗口：google.guide/wifi.status 都返回 UNSUPPORTED_OS，二者 operations_reasons 不允许，QA FAIL。
- 1df 离线 API37 回归：相同两个 operation 均返回 UNVERIFIED_COMBO，白名单校验通过、data/observations 空、零写；check 仍返回 UNSUPPORTED_OS 合法。
- 1df 真实只读：google.guide 与 wifi.status 实际 envelope 均 BLOCKED/20 UNVERIFIED_COMBO、write/observed=false、data/observations 空，无 manual/secret/raw output。
- 结论：**D-QA-G2-01 CLOSED**，离线与真实只读同向；历史 c482 失败证据保留为 [c482 G2 报告](stage1-independent-g2-readonly-c48299c.md)。

## 5. 资源与未运行项

| 场景 | 结果 | 原因 |
|---|---|---|
| 开放无门户自动正例 | NOT_RUN / NOT_AUTHORIZED | 无批准 AP，wifi_open_apply 未授权 |
| WPA2/WPA3 人工正例/保存复用 | NOT_RUN | 无隔离 protected AP、无本人输入窗口；未跑 completed/manual/连接 |
| Google 正例登录/注册 | NOT_RUN | 无专用 GMS 账号/本人窗口；仅 waiting 枚举，无账号/OTP/token/Cookie |
| wifi recover 真实目标 | NOT_RUN | pending 为空，未运行 recovery |
| 生产支持矩阵 | NOT_RUN / 空 | certified_combos 仍空，未认证组合不宣称支持 |

## 6. 释放与证据

- 结束 pending=0；inventory 仍恰一台 state=device CMF；候选 `CanonicalLockManager` canonical acquire/release probe 成功，无遗留持锁；所有 CLI 同步结束、background=0。
- 完成时间仍在授权有效期内；唯一释放时间 **2026-12-28T10:28:37Z**。
- raw serial 未进入 stdout/证据；随机 SSID 未进入 stdout/证据；未保存 SSID/账号/凭据/raw subprocess 输出。serialization check raw_serial_absent=true、restricted_ssid_absent=true。

```powershell
py -3.14 -m qa.stage1.g2_readonly --candidate-root artifacts/candidate-1df61a0 --candidate-commit 1df61a00bd4ba8eb54853603d59335c385a6016a --evidence docs/qa/evidence/stage1-independent-g2-readonly-1df61a0.json
# rc0；G2 read-only QA PASS；9 envelopes；0 violations；pending empty；inventory single；lock released；window released
```

证据：[stage1-independent-g2-readonly-1df61a0.json](evidence/stage1-independent-g2-readonly-1df61a0.json)，包含 A gate rc0/66、B 9/9、UTC 释放、资源 NOT_RUN 和安全扫描。

**签收意见：G1 SIGN；真实 G2 只读契约复核 PASS、D-QA-G2-01 CLOSED；真实 G2 发布仍 No-Go，因 AP/GMS/人工正例资源与授权缺口全部 NOT_RUN。**
