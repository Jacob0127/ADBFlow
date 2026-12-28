# AdbFlow 独立 G2 API36 只读复核：861baff

## 1. 结论

- 候选 `861baff0ca8d8799e44c9a9ae55ffc9d83cb4106`，parent `1df61a00bd4ba8eb54853603d59335c385a6016a`，tree `462cf9d61f7ef629ed349077c486c0bfcc50c01c`。
- 真实只读 QA：**PASS；11/11 envelope 契约合法、6 个目标动作全部 QA PASS、0 failures；无新缺陷**。目标唯一匹配 `alldocube-g2` / masked `[REDACTED_SHA256_e2f8e1c0018c]`；M3 仅在主机 inventory 中出现为排除项，从未进入目标 argv/授权/锁/探针。
- 窗口开始 UTC `2026-12-28T14:09:50Z`、释放 UTC **`2026-12-28T14:09:59Z`**，均在 created `14:00:45.603663Z` 与 expires `16:00:45.603663Z` 之间。释放后未再运行任何 ADB/目标命令。
- 真实写入/连接/切换/登录/人工 completed、额外 raw getprop/dumpsys/wifi/account 探针均未运行；真实 G2 发布正例仍因资源与授权缺口 NOT_RUN/No-Go。

## 2. 不可变对象与排除边界

只从 git object 读取并以 `git -c core.autocrlf=false archive --format=tar 861baff0...` 解包至 gitignored `artifacts/candidate-861baff`；79 文件、461196 字节。1df→861 共 14 文件、69 insertions，全部为 docs/G2脱敏证据与链接；以下哈希与 G1 SIGN 1df 相同：

| 文件 | blob | SHA-256 |
|---|---|---|
| contract_v1.json | `a3486ef9c1443b40993713e0331bde953f830c3f` | `3b1577f5…e47e` |
| README.md | `6047e57811ec7108bcec6198dfa6b2394bb33f30` | `49124ef1…8699` |
| certified_combos.json | `fc0c305df3e15f762b61b444f0b0cd5ce38d650c` | `87b786ee…c1f4` |
| transport.py | `eee6422a255d1c8d0d51e58e6bfd1f0109934e32` | `043bb09a…9a44b` |
| workflow.py | `37ebd838e6dcb5e09a26ea44bed47c84bc643937` | `d1e0a500…50c2` |
| tests/helpers.py | `5bd9611c5aca8d5d1e7646600a3950ff8c15ffe3` | `4b2c8714…03a6` |

QA runner 只设 `PYTHONPATH=artifacts/candidate-861baff/src` 调 `python -m adbflow`，无 `--adb`，不依赖 PATH/cwd 选择假件。实现方报告只作背景；开发者证据中的 auth register/dry-run 未被 QA 模仿。

## 3. 固定生产 ADB、inventory 与 M3 排除

- 固定路径 `C:\\Program Files\\Adb\\platform-tools\\adb.exe`；文件大小与 SHA-256 pin `bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee` 匹配；`version` rc0，ADB 1.0.41 / 37.0.3-16887417。
- 当次固定 production transport `devices -l` 可见 2 台：目标 masked 唯一 1 台、M3 masked 唯一 1 台、未知 0 台。目标 state=device、usb_eligible=true、model=iPlay80Mini、product=iPlay80Mini、device=T817；alias metadata `alldocube-g2`、host 安全 alias `device-6fc2e0eb58`、masked `[REDACTED_SHA256_e2f8e1c0018c]` 全部匹配。
- M3 主机清单可见 state=device、masked `[REDACTED_SHA256_8f9fb3634588]`；其 raw serial 只用于本地屏蔽分类/扫描，**从未进入任何目标 CLI argv、授权匹配、canonical lock 或目标调用**。evidence 只记 mask，不写 M3 raw serial；未知设备 0。
- Manufacturer ALLDOCUBE 由移交 metadata 说明；QA 未运行 raw getprop，不把 manufacturer 当成额外独立实测字段。API36 同理：QA 不自行宣称 numeric API36/SDK36，只记录候选允许/拒绝的公开 envelope。

## 4. 授权前置

- started UTC `2026-12-28T14:09:50Z`，created `2026-12-28T14:00:45.603663+00:00`、expires `2026-12-28T16:00:45.603663+00:00`，started 处于有效窗口。
- 候选 auth.list 唯一匹配 alias=alldocube-g2 + target mask：purpose=phase1-readonly、actions 恰为 check/google_guide/google_verify/wifi_protected_verify/wifi_recover/wifi_status、无 wifi_open_apply、revoked=false、not_timeprice=true、approved_open_refs=[]；created/expiry 精确匹配 metadata。
- 历史 cmf-g2 记录未用于任何目标动作；未续期、未登记、未修改授权。候选 intent list 初始空，pending=0。

## 5. 实际动作、退出码与 QA 判定

所有测试请求仅绑定目标 raw serial（只在 runner 内存）；6 个目标 CLI binding checks 均 `target_serial_bound=true`、`m3_raw_not_in_target_argv=true`。每次产品 envelope 由 e0 checker 查严格单 JSON、exit state、operation/mode、reason 白名单、固定 error/manual、data/observations、两项事实字段。

| action | 产品 state/exit/reason | QA 判定 | 观察 |
|---|---|---|---|
| inventory | PASS/0 INVENTORY_OBSERVED | PASS | 主机 target+M3 安全脱敏清单；非设备支持 PASS |
| auth.list | PASS/0 AUTHORIZATION_LISTED | PASS | 目标 metadata 一致、无 open apply |
| intent.list 前 | PASS/0 INTENT_LISTED | PASS | intents=[] |
| check | BLOCKED/20 UNVERIFIED_COMBO | PASS | 白名单允许；data/observations 空；write/observed=false |
| google.guide | BLOCKED/20 UNVERIFIED_COMBO | PASS | 未认证组合安全阻塞；data/obs 空、无 manual/UI/凭据 |
| wifi.status | BLOCKED/20 UNVERIFIED_COMBO | PASS | 随机无秘密 SSID 仅经 stdin pipe；data/obs 空、零泄漏/零写 |
| google.verify waiting | MANUAL_REQUIRED/10 GOOGLE_HUMAN_REPORT_WAITING | PASS | 非正例、零探测；合同 manual 模板精确 |
| wifi.manual waiting | MANUAL_REQUIRED/10 WIFI_HUMAN_INPUT_REQUIRED | PASS | 仅静态保护路径检查点，零密码/零探测；合同模板精确 |
| wifi.recover（无 pending） | NOT_RUN/40 NO_PENDING_INTENT | PASS | 新随机 SSID 仅 stdin；observations.pending_intent_count=0；无写 |
| intent.list 后 | PASS/0 INTENT_LISTED | PASS | intents=[]、pending=0 |
| inventory 后 | PASS/0 INVENTORY_OBSERVED | PASS | 目标仍唯一 state=device；M3 仅清单如仍可见 |

所有 11 envelope 的 `write_dispatched=false`、`observed_transition=false`；PASS/BLOCKED/MANUAL/NOT_RUN 与 process exit 完全一致。API36 在候选版本范围内但生产认证矩阵空，check/guide/status 的真实合法结论均为 BLOCKED/20 UNVERIFIED_COMBO，不是 PASS；无假成功、原因越界、秘密或新缺陷。

## 6. 资源与 NOT_RUN/NOT_AUTHORIZED

| 场景 | 判定 |
|---|---|
| 开放无门户自动正例 | NOT_RUN / NOT_AUTHORIZED：无批准隔离 AP、无 wifi_open_apply 授权；未运行 connect apply/dry-run |
| WPA2/WPA3 人工输入/保存复用正例 | NOT_RUN：仅 waiting 静态检查点；无 AP/口令/人工完成窗口 |
| Google 登录/注册正例 | NOT_RUN：仅 waiting 枚举；无专用账号/OTP/登录窗口，零探测 |
| 真实 wifi recover 成功路径 | NOT_RUN：无 pending，只得到 NO_PENDING_INTENT |
| auth register/revoke/approve-open、intent dispose | NOT_AUTHORIZED，未执行 |
| raw getprop/dumpsys/wifi/account 额外探针 | NOT_RUN，不扩大权限 |
| API/OEM 支持宣称 | NOT_RUN/不宣称；矩阵空且 check/guide/status 安全 BLOCKED |

## 7. 结束释放与证据

- 完成 UTC **2026-12-28T14:09:59Z** 仍在有效期内。
- pending=0、intent list 空；目标 post-inventory 仍唯一 state=device；M3 至多仅主机清单列出且仍 mask。
- 目标 canonical lock 非阻塞 acquire/release 成功；无遗留持锁、background=0、所有 CLI 子进程同步结束；M3 从未锁过。
- 证据序列化扫描：raw target serial absent=true、raw M3 serial absent=true、status/recover 随机 SSID absent=true；完整 stdout/stderr 扫描同样无 raw/SSID/哨兵。evidence 只含 alias/mask/布尔/哈希/固定枚举。
- **只读窗口释放 UTC：2026-12-28T14:09:59Z。** 此后只进行本地 qa/docs 编辑/哈希检查/提交，未再运行 ADB/目标命令。

```powershell
py -3.14 -m compileall -q qa        # rc0
py -3.14 -m qa.stage1.g2_api36_readonly --candidate-root artifacts/candidate-861baff --candidate-commit 861baff0ca8d8799e44c9a9ae55ffc9d83cb4106 --evidence docs/qa/evidence/stage1-independent-g2-api36-readonly-861baff.json
# rc0；QA PASS；envelopes=11；failures=0；target_actions=6；pending_empty=true；target_single=true；m3_excluded=true；lock_released=true；window released 2026-12-28T14:09:59Z
```

证据：[stage1-independent-g2-api36-readonly-861baff.json](evidence/stage1-independent-g2-api36-readonly-861baff.json)。

**意见：API36 授权只读复核 PASS、无新增缺陷；G1 SIGN（1df 源码同 861）保持；真实 G2 发布仍 No-Go，因正例 AP/GMS/人工资源与授权缺口全部 NOT_RUN/NOT_AUTHORIZED。**
