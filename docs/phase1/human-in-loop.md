# AdbFlow 阶段 1 人工在环与本地处置

本文件是契约中 `manual_action.instructions_ref` 指向的固定静态说明。它不包含账号、网络标识、口令、验证码、恢复码、Cookie 或页面文本，也不要求把这些内容发到聊天或报告。AdbFlow 不接收、读取、保存或转交任何认证秘密，不截图、录屏、OCR 或操作无障碍/剪贴板。

原始 SSID 在 AdbFlow 自身的 CLI argv、环境、stdout/stderr、日志、JSON、状态、证据、临时文件和磁盘中均不得出现。每次调用至多从受限、无回显 stdin/TTY 读取一次并仅留在当次内存；不跨调用持久化。唯一例外是同次用户显式开放 apply 为底层结构化 ADB 子进程及远端 `cmd wifi connect-network <ssid> open` 目标参数提供 SSID；不得复制到其他子进程 argv、环境、日志或落盘面。WPA2/WPA3 路径不向 ADB 发送原始 SSID 或口令。

<a id="wifi-protected"></a>
## Wi-Fi protected（WPA2/WPA3）

自动 `wifi connect --security wpa2|wpa3 --mode apply` 在读取秘密和任何目标命令前返回 `BLOCKED/20 CREDENTIAL_CHANNEL_UNAVAILABLE`。软件不需要用户输入口令来得到这个结论。

需要本人操作且只使用手机系统 UI：

1. 确认手机已由本人解锁，USB 仍连接；本人按批准的网络用途选择手机系统 Wi-Fi 设置中的目标网络。目标 SSID 只在每次命令的无回显 stdin/TTY 中传给工具，作为内存比较值，不出现在 CLI argv。
2. 需要口令时，仅由本人在手机系统界面的口令框输入。不要向 AdbFlow、机器人、聊天、配置、环境变量、报告或任何文件提供口令。
3. 验证码、二次确认、证书、套餐、门户条款、异常或风险提示同样由本人决定；遇到异常停止并明确报告 `abnormal` 或 `cancelled`，不要反复试探口令。
4. 本人明确报告完成后运行 `adbflow wifi manual --serial <exact-serial> --security <wpa2|wpa3> --human-report completed --ssid-stdin`。工具只读目标的当前关联和可用 IP，短稳定窗满足才 `PASS/0 WIFI_ASSOCIATION_AND_IP_OBSERVED`，`verified_scope=ASSOCIATION_AND_USABLE_IP`。

报告枚举固定为：`waiting` → `MANUAL_REQUIRED/10 WIFI_HUMAN_INPUT_REQUIRED`；`cancelled` → `NOT_RUN/40 HUMAN_REPORT_CANCELLED`；`abnormal` → `BLOCKED/20 STATE_CONFLICT`。这三类没有目标探测。`completed` 必须带 `--ssid-stdin` 并作可信只读验证；明确未满足为 `FAIL/30 VERIFICATION_MISMATCH`，不把结果归因为“口令错误”。

一次验证 PASS 只证明该时刻的目标关联与可用 IP。它不证明 Android/OEM 保存了配置，也不证明以后会自动复用；只有独立见证实际系统行为并记录证据后才能作有限声明。阶段 1 未做该声明。

<a id="google"></a>
## Google（静态人工指引）

`google guide` 只读检查已授权设备、认证组合、候选 `com.google.android.gms` / `com.google.android.gsf` / `com.android.vending` 包存在性与可用当前网络，然后返回 `MANUAL_REQUIRED/10 GOOGLE_HUMAN_GUIDANCE_REQUIRED`。它不打开 Activity，不点击、不输入，也不提供跨调用的等待/恢复状态。

本人在手机系统界面操作：

1. 如果本人已有获准使用的专用测试账号/操作窗口，解锁手机并进入系统设置。通过系统“账户/添加账户”界面选择 Google，按系统提示完成本人登录。工具不提供或验证组件名、页面路径或账号标识。
2. 账号标识、口令、短信/OTP、2FA、通行密钥、恢复码、CAPTCHA、设备确认、条款和同步提示只由本人在手机正常界面处理。不要向 AdbFlow、聊天、报告、日志或证据发送这些内容，也不要使用个人/生产账号试风控。
3. 如果出现账号风控、异常活动、拒绝或本人无法继续，立即停止并报告 `risk_control`；工具返回 `BLOCKED/20 GOOGLE_RISK_CONTROL`，零探测、零绕过、零重试。若选错账号报告 `wrong_account`，返回 `FAIL/30 WRONG_ACCOUNT`，同样不需要账号文本。
4. 本人确认完成时报告 `completed`。`google verify ... --human-report completed` 重新作一次独立只读观测；阶段 1 没有跨调用 baseline、增量或“工具新增账号”声明。它最多运行固定候选 Google 类型的 `dumpsys account --checkin` 安全聚合，只保留类型计数，不运行普通 `dumpsys account`，不保留其他类型名或任何账号名。

`waiting` → `MANUAL_REQUIRED/10 GOOGLE_HUMAN_REPORT_WAITING`；`cancelled` → `NOT_RUN/40 HUMAN_REPORT_CANCELLED`；`risk_control` / `wrong_account` 如上。只有 `completed` 后新观测到目标 Google 类型计数为正才 `PASS/0 GOOGLE_ACCOUNT_OBSERVED`，`verified_scope=ACCOUNT_PRESENCE_ONLY`；可信能力不可用时为 `BLOCKED/20 VERIFY_UNAVAILABLE`，观测到零时为 `FAIL/30 ACCOUNT_NOT_OBSERVED`。账号条目存在不推出 Play/Chrome/同步或认证完全可用。

## 待恢复意图的本地处置

写入意图只含 schema、canonical device key、operation、UUID、phase 与 UTC 时间，不含 serial、SSID、口令、原始输出或账号。

- 先尝试 `adbflow wifi recover --serial <exact-serial> --ssid-stdin`。同一进程内从 stdin 读入目标 SSID 后，只锁内只读检查；稳定关联与 IP 满足时才把 pending 原子归档到 `intent-history/<intent-id>.verified.json`，返回 `PASS/0 INTENT_VERIFIED_SATISFIED`。`write_dispatched=false`、`observed_transition=false`，因为这是本地归档而非新目标写。
- 新 `wifi connect --mode apply` 发现既有 pending 时不再 arm 或派发；只读满足则同样归档并 PASS，未满足返回 `BLOCKED/20 PENDING_INTENT` 并保留，不可观测则保留并返回 `BLOCKED VERIFY_UNAVAILABLE`。
- 若本人已独立确认不靠该写入达成目标并接受处置责任，运行 `adbflow intent list` 找到不透明 UUID，再运行 `adbflow intent dispose --serial <exact-serial> --intent-id <uuid> --confirm-local-disposition`。这是显式本地处置，持 canonical lock 后原子归档为 `operator-disposed`，不向 ADB 写入。不要手工删文件、按 PID/TTL 解锁或直接清掉意图。

锁本身由 OS 句柄持有，进程死亡由内核释放，后续可重新取锁；旧 pending 意图仍保留并继续拦截新的目标写。
