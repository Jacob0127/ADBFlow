# AdbFlow G2 重新开启窗口：真机只读报告

> 来源说明：本文产品表是 `ee5e2ae/c48299c` 冻结源码在真实窗口内的原始观测。独立 QA 随后指出其中的 `wifi.status`/`google.guide` 输出 `UNSUPPORTED_OS` 不在 e0 两 operation 的允许原因内（G2 只读 No-Go）；实际现场事实与原始证据保留，原因边界修复与离线复验见 [`g2-reason-scope-remediation.md`](g2-reason-scope-remediation.md)。本次修复没有再次执行真机命令，等待新 SHA 后 QA 在窗口内复验。

日期：2026-12-28（Asia/Shanghai）。冻结源候选为独立 QA 已签核的 `ee5e2ae1d0f594b8e2de267c02a95949b38f054f`；本轮只新增脱敏证据/报告，未修改生产源码、统一契约、认证矩阵或 G1 深审证据，未执行任何真机写入。

## 窗口与受限授权

- 17:00 +08:00 首轮外部窗口曾无可见设备，历史记录在 [`g2-readonly-report.md`](g2-readonly-report.md)。当时使用的旧设备身份已过期，本窗口没有使用旧标识。协调者于 17:52:47 +08:00 确认设备重新可见，随后本 worker 以 17:53:34 +08:00 的冻结生产 `inventory` 为选机依据。
- 本次生产 `inventory`：rc=0、`PASS/0 INVENTORY_OBSERVED`、`HOST_INVENTORY`、`write_dispatched=false`。唯一设备脱敏为 `alias=device-201847e99a`、`masked_serial=[REDACTED_SHA256_875932e52747]`、state=`device`、product=`CMF`、model=`comtek_premium`、device=`rk_pad_premium`、`usb_eligible=true`；17:57:44 +08:00 再次 inventory 仍为同一项该状态。
- 只有精确匹配该本次清单后才通过冻结产品 `auth register` 登记。产品输出 rc=0、`PASS/0 AUTHORIZATION_REGISTERED`、本地 `phase1-readonly`、alias=`cmf-g2`、同一掩码 serial、transport=`usb`、`not_timeprice=true`、`approved_open_refs=[]`。生效 `2026-12-28T09:53:51Z`，到期 `2026-12-28T11:53:51Z`（120 分钟）。允许动作仅 `check/google_guide/google_verify/wifi_protected_verify/wifi_recover/wifi_status`，没有 `wifi_open_apply`。
- `auth list` rc=0、`AUTHORIZATION_LISTED`，条目与登记一致；`intent list` rc=0、`INTENT_LISTED`、`intents=[]`。没有既有 pending intent 或锁冲突。原始 serial 只在命令参数与当前用户 ACL 受限授权记录中存在，所有产品 stdout、本次报告和证据仅有掩码/不透明 alias。

## 冻结产品只读 operation 实测

| 产品 operation / CLI | rc | state / reason_code | 实际字段与边界 |
|---|---:|---|---|
| `inventory` | 0 | PASS / `INVENTORY_OBSERVED` | 本次恰好看到一台 `state=device`、USB 候选；主机事实，不自动授权 |
| `auth register` | 0 | PASS / `AUTHORIZATION_REGISTERED` | 仅本地授权元数据写，不是设备能力 pass |
| `auth list` | 0 | PASS / `AUTHORIZATION_LISTED` | 掩码 metadata，本地读取 |
| `intent list` | 0 | PASS / `INTENT_LISTED` | `data.intents=[]` |
| `check --serial …` | 20 | BLOCKED / `UNSUPPORTED_OS` | 产品身份/API 预检读到范围外 API 后停止；`write_dispatched=false` |
| `wifi status … --ssid-stdin` | 20 | BLOCKED / `UNSUPPORTED_OS` | 输入仅为合成 placeholder，目标比较未进入 raw 输出；未宣称关联 |
| `google guide --serial …` | 20 | BLOCKED / `UNSUPPORTED_OS` | 在包/网络探针前被 API 范围阻断；`data={}` |
| `wifi manual --security wpa2 --human-report waiting` | 10 | MANUAL_REQUIRED / `WIFI_HUMAN_INPUT_REQUIRED` | 静态指引，零目标探测/零写 |
| `google verify --human-report waiting` | 10 | MANUAL_REQUIRED / `GOOGLE_HUMAN_REPORT_WAITING` | 仅报告仍等待，零目标探测/零写 |
| `wifi recover … --ssid-stdin` | 40 | NOT_RUN / `NO_PENDING_INTENT` | `pending_intent_count=0`，只读恢复无工作 |
| `wifi connect --security open`（默认 dry-run） | 40 | NOT_RUN / `PLAN_ONLY` | 零 ADB/锁/状态写，非真机连接尝试 |

产品 `PASS` 只出现在主机/list/本地登记；没有产品 `PASS` 的设备能力结论。尤其 `check` 的 BLOCKED 是冻结范围外的真实 G2 发现，不能改写为支持，也不据此修改认证矩阵。

## 授权后原始只读探针（不冒充产品支持）

探针于 `2026-12-28T09:55:57Z` 运行，使用产品固定 pin ADB（SHA-256 `bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee`）、显式 `-s` 当前授权 serial、结构化 argv，并先取得相同 canonical OS 锁；`pending_intent_count=0`、`lock_acquired=true`。探针 harness 的 `probe_state=PASS` 只表示采集流程完成，不是产品支持 PASS。

| 现场白名单事实 | 观测值与证据边界 |
|---|---|
| get-state | `device`；transport exited rc=0 |
| Android 版本 / API | release=`17`，SDK=`37`，均 rc=0、无 stderr；超出冻结 API 30–36 |
| OEM/brand/model | brand=`comtek`；model=`comtek_premium`；`ro.product.name=CMF`；device=`rk_pad_premium`；`ro.product.manufacturer` 未通过安全值白名单，记 null/unobservable，不外推 |
| build 线索 | build id=`cp2a.260605.016`，incremental=`20261222`；fingerprint 只保存 SHA-256 `a866ec748814e9ca8919310ea9dd0fe57783979b1de360a0aed4471e29ae01cf`，原始值不落盘 |
| shell 身份/SELinux | `id -u=2000`；`getenforce=Enforcing`；未提权/未改策略 |
| host/USB 控制线索 | host inventory 为唯一 `state=device`、显式本地 USB 候选；`sys.usb.config=adb`、`persist.sys.usb.config=adb`、`sys.usb.state=null`。这些是候选/配置线索，不把 transport_id 当身份，也不宣称独立硬件总线取证 |

### Wi‑Fi 实测边界

- `cmd wifi help` 与 `cmd wifi status` 均由 shell 返回 rc=20、stdout=0 bytes、stderr 非空；只在内存按固定模板分类为 `SERVICE_UNAVAILABLE_CLUE`，不回显正文。`settings get` 的 airplane/proxy 三项同样 rc=20、stdout 空、同类线索。
- `dumpsys connectivity` rc=0 但 stdout=0 bytes，stderr 同属 `SERVICE_UNAVAILABLE_CLUE`，解析器不可观测；不运行 `dumpsys wifi`、scan results 或任何网络全量清单。
- 因此 Wi‑Fi enabled、当前是否关联、SSID 是否存在、可用 IP、airplane/VPN/proxy/portal、当前安全类型（open/WPA2/WPA3/WEP/OWE）均**不可观测**。`security_markers=[]` 只表示没有可接受的 status 输出，不表示开放网络。没有任何当前 SSID/BSSID/MAC/IP 被输出或写入。
- 无法证明当前处于批准的隔离开放网络，且当前 shell framework 服务不可用；即使未来服务恢复，没有 PM 明确批准的隔离无门户 AP 资源仍不进行 apply。

### GMS/GSF/Vending 与账号候选

- `pm list packages` 对 `com.google.android.gms` 的探针 rc=20、stdout 空、`SERVICE_UNAVAILABLE_CLUE`，存在性不可观测；GSF/Vending 的固定 raw 探针也处于同样结果。
- `dumpsys package` 仅对三个固定候选调用作回退：三项均 rc=0、stdout=0 bytes、stderr=`SERVICE_UNAVAILABLE_CLUE`，`presence_class=UNOBSERVABLE_FORMAT`、version observable=false；未输出包全表、路径或其他应用。不能据空 stdout 断言包缺失。
- 唯一账号探针为授权后的 `dumpsys account --checkin`：rc=0、stdout=0 bytes、stderr 同类线索，解析不可观测，`google_type_count=null`。没有运行普通 `dumpsys account`，没有读取/输出账号地址、token 或 OTP，也不推测账号属于谁/是否 Play/Chrome/同步可用。

## G2 实际矩阵与资源缺口

| 能力 | 实际结论 | 原因/后续资源 |
|---|---|---|
| 固定生产 ADB inventory/当前 USB 候选 | **PASS（主机/身份事实）** | 冻结 pin、唯一可见设备、state=device、掩码稳定 |
| 产品授权登记 | **PASS（仅本地元数据）** | exact current inventory 后登记、120 分钟、仅只读动作；不是设备能力 PASS |
| Android 11–16/API30–36 认证组合 | **BLOCKED / UNSUPPORTED_OS** | 当前 Android17/API37 在候选范围外，冻结矩阵为空；未新增认证 |
| 产品 check / Wi-Fi status / Google guide | **BLOCKED / UNSUPPORTED_OS** | 真实产品实测，rc=20 |
| Wi-Fi help/status/权限/安全类型 | **BLOCKED / VERIFY_UNAVAILABLE（raw）** | framework service unavailable clue；rc=20/空 stdout，安全类型与开放状态未知 |
| GMS/GSF/Vending 与版本 | **BLOCKED / VERIFY_UNAVAILABLE（raw）** | pm rc=20；固定候选 dumpsys 无 stdout，不能判存在/缺失/版本 |
| account checkin 类型计数 | **BLOCKED / VERIFY_UNAVAILABLE（raw）** | 授权后 --checkin 无 stdout/service unavailable clue |
| WPA2/WPA3 人工路径 | **MANUAL_REQUIRED / NOT_RUN 正例** | waiting 静态检查点完成；无批准隔离 AP、无本人输入窗口 |
| Google 登录/注册正例 | **NOT_RUN / 资源缺口** | 无专用 GMS 测试样机/账号/本人窗口，服务也不可观测 |
| 开放 Wi‑Fi apply | **NOT_RUN / BLOCKED 资源缺口** | API 超范围、无批准隔离开放 AP、授权不含 wifi_open_apply、无 G2 写入确认 |
| 任何真机写入/连接切换/登录 | **NOT_RUN** | 本轮只读；`write_dispatched=false`，无 pending intent/无 approved open network |

后续如要开展真机正例：需要 API 30–36 的授权样机、明确的独立开放无门户测试 AP（可控/隔离/有恢复安排）、WPA2/WPA3 各自隔离 AP 与人工窗口、专用 GMS 样机/账号窗口，并由协调者安排认证矩阵/独立 QA G2 与写入批准。当前 API37 不得被静默加入候选或宣称支持。

最少人工窗口提示（仅资源到位且另行通知后适用）：WPA2/WPA3 情形请本人解锁手机并保持 USB，在手机系统 Wi‑Fi 设置选择指定隔离测试网络并亲自输入一次，遇验证按正常流程处理，最后只报告 completed、cancelled 或异常枚举；Google 情形请在手机系统添加账号入口由本人使用专用测试账号完成登录与本人验证/风控处理，最后只报告 completed、cancelled、risk_control 或 wrong_account。任何口令、OTP、恢复码、账号地址或页面文本都不发送给机器人、聊天、报告或文件；当前均未执行。

## 脱敏证据索引

- 当前 inventory/授权/pending：[`g2-reopen-inventory.json`](evidence/g2-reopen-inventory.json)、[`g2-reopen-auth-list.json`](evidence/g2-reopen-auth-list.json)、[`g2-reopen-intent-list.json`](evidence/g2-reopen-intent-list.json)。
- 产品只读 envelopes：[`g2-product-check.json`](evidence/g2-product-check.json)、[`g2-product-wifi-status.json`](evidence/g2-product-wifi-status.json)、[`g2-product-google-guide.json`](evidence/g2-product-google-guide.json)、[`g2-product-wifi-manual.json`](evidence/g2-product-wifi-manual.json)、[`g2-product-google-verify.json`](evidence/g2-product-google-verify.json)、[`g2-product-recover.json`](evidence/g2-product-recover.json)、[`g2-product-dryrun.json`](evidence/g2-product-dryrun.json)。
- 原始白名单/错误固定分类：[`g2-raw-readonly-probe.json`](evidence/g2-raw-readonly-probe.json)、[`g2-clue-probe.json`](evidence/g2-clue-probe.json)。它们只含固定字段、布尔、安全版本值、字节数和分类，不含原始 stdout/stderr、SSID/BSSID/MAC/IP、账号地址或 token。
- 本地授权记录保持受限 ACL；证据/报告/提交不含原始 serial。先前 `g2-readonly-report.md` 与 `g2-*.json` 保留为历史阻塞证据，不覆盖。
