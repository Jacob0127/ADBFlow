# AdbFlow G2 范围内 API36 样机只读报告

日期：2026-12-28（Asia/Shanghai）。冻结源候选仍为 `1df61a00bd4ba8eb54853603d59335c385a6016a`；本窗口只新增脱敏报告/JSON 证据，未修改 `src`、契约、README、认证矩阵、G1/QA 或历史 G2 证据，未 push。

## 选机、排除与授权

- 固定生产 `inventory` 于 `2026-12-28T14:00:32Z`（22:00:32 +08:00）返回 rc=0、`PASS/0 INVENTORY_OBSERVED`。范围内目标是 `alias=device-6fc2e0eb58`、`masked_serial=[REDACTED_SHA256_e2f8e1c0018c]`、`state=device`、product/model=`iPlay80Mini`、device=`T817`、`usb_eligible=true`；产品 `auth register` 精确匹配成功也确认了选机。
- 同次主机清单不可避免还列出一台 `model/device=M3` 的设备，只解析并排除。没有为它登记、产生 alias/actions、发 `-s`、发目标命令或 raw 探针，也没有替代选机；证据只保留工具的脱敏 alias/掩码。
- 目标经冻结产品 `auth register` 登记：rc=0、`PASS/0 AUTHORIZATION_REGISTERED`、alias=`alldocube-g2`、同一掩码、transport=`usb`、purpose=`phase1-readonly`、TTL=120 分钟、`not_timeprice=true`、`approved_open_refs=[]`。创建 `2026-12-28T14:00:45.603663Z`，到期 `2026-12-28T16:00:45.603663Z`。
- 动作仅为 `check/google_guide/google_verify/wifi_protected_verify/wifi_recover/wifi_status`，没有 `wifi_open_apply`。原始 serial 只在当前用户 ACL 受限授权元数据及 CLI 参数中存在，报告、证据、产品 stdout 只见掩码/alias。
- `auth list` rc=0、`AUTHORIZATION_LISTED`：有当前目标及已过期的历史 CMF 元数据，后者本窗口未作目标；不含 M3。前后 `intent list` 均 rc=0、`INTENT_LISTED`、`intents=[]`。

## 身份与产品只读结果

项目经理/协调者提供的身份事实为 Android 16 / SDK 36、manufacturer=`ALLDOCUBE`；inventory 确认 product/model=`iPlay80Mini`、device=`T817`。本窗口没有 raw getprop 授权，产品失败 envelope 不重复打印 OEM/API 值；`check` 到达 `UNVERIFIED_COMBO` 而非 `UNSUPPORTED_OS`/`IDENTITY_MISMATCH`，表明身份预检接受了范围内 OS 与登记 identity，随后命中空认证矩阵。

| 产品操作 / 参数 | rc | state / reason | data / observations | 边界 |
|---|---:|---|---|---|
| `inventory` | 0 | PASS / `INVENTORY_OBSERVED` | 主机脱敏清单 | 主机事实，不自动授权 |
| `auth register` | 0 | PASS / `AUTHORIZATION_REGISTERED` | 本地授权 metadata | 非设备能力 PASS |
| `auth list` | 0 | PASS / `AUTHORIZATION_LISTED` | 当前和历史 metadata | 本地只读 |
| `intent list` 前/后 | 0 | PASS / `INTENT_LISTED` | `intents=[]` | 无 pending |
| `check` | 20 | BLOCKED / `UNVERIFIED_COMBO` | `data={}`, `observations={}` | 身份通过后命中空矩阵，非支持 PASS |
| `wifi status`（合成 stdin 目标） | 20 | BLOCKED / `UNVERIFIED_COMBO` | `data={}`, `observations={}` | 在 Wi‑Fi 查询前终止，无真实 SSID 输出 |
| `google guide` | 20 | BLOCKED / `UNVERIFIED_COMBO` | `data={}`, `observations={}` | 在包/网络探针前终止 |
| `google verify --human-report waiting` | 10 | MANUAL_REQUIRED / `GOOGLE_HUMAN_REPORT_WAITING` | `data={}`, `observations={}` | 仅等待信号，零探测/登录 |
| `wifi manual --security wpa2 --human-report waiting` | 10 | MANUAL_REQUIRED / `WIFI_HUMAN_INPUT_REQUIRED` | `data={}`, `observations={}` | 仅静态指引，零 Wi‑Fi 查询/写入/口令 |
| `wifi recover` | 40 | NOT_RUN / `NO_PENDING_INTENT` | observations pending=0 | 无恢复工作 |
| `wifi connect` 默认 dry-run | 40 | NOT_RUN / `PLAN_ONLY` | `data={}`, `observations={}` | 零 ADB/锁/状态写 |

全部产品 envelope 的 `write_dispatched=false`、`observed_transition=false`。`check/wifi status/google guide` 的 `UNVERIFIED_COMBO` 均在各自 e0 operation 白名单内，exit=20，认证矩阵保持为空，无支持 PASS 宣称。

## G2 矩阵与资源缺口

| 能力 | 实际结果 | 原因/后续 |
|---|---|---|
| API36 样机 inventory/身份 | PASS（主机事实） | state=device，精确目标，USB 候选 |
| 受限授权 | PASS（本地 metadata） | exact match，TTL120，无写入动作 |
| API36×OEM 认证组合 | BLOCKED / UNVERIFIED_COMBO | 冻结矩阵为空；未修改/宣称 |
| 产品 check / wifi status / google guide | BLOCKED / UNVERIFIED_COMBO | 三只读均 rc=20、零写 |
| Wi‑Fi 当前状态/关联/安全类型/portal | NOT_RUN（本窗口无 raw 授权） | 产品在空矩阵终止；不推断开放/已批准隔离 |
| GMS/GSF/Vending/版本 | NOT_RUN（无 raw 授权） | guide 未到包探测；不把未知当存在/缺失 |
| account --checkin 数量 | NOT_RUN（无 raw 授权） | 不推测任何账号 |
| WPA2/WPA3/Google 正例 | MANUAL_REQUIRED 检查点，NOT_RUN 正例 | 无隔离 AP、专用账号/本人在场窗口 |
| 开放 Wi‑Fi/所有真机写入 | NOT_RUN | 授权无 wifi_open_apply、矩阵空、无批准隔离 AP、无写入确认 |

目标只读产品调用由进程内 canonical OS 锁保护，进程退出后由 OS 释放；未出现 `DEVICE_LOCKED`，未手工删锁。前后 pending 均空，无写意图。M3 从未进入授权或目标参数；只出现在不可避免的主机 inventory 脱敏事实中。

本窗口严格未运行 raw getprop、raw Wi‑Fi、raw account/checkin、dumpsys/scan/包全表，也未连接、切换、toggle、登录、输入账号/OTP、截图或创建热点。仍需协调者安排认证矩阵证据/独立 QA G2；真实写入还需明确批准的隔离无门户 AP、WPA2/WPA3 隔离 AP 与人工窗口、专用 GMS 样机/测试账号及新的写入批准。

最少人工窗口提示（仅后续另行通知时）：请本人解锁并保持 USB，WPA2/WPA3 在手机系统 Wi‑Fi 设置选择指定隔离网络并亲自输入一次；Google 在系统添加账号入口用专用测试账号完成本人登录/验证/风控；最后只报告规定的 completed/cancelled/risk_control/wrong_account 等枚举，不向机器人/聊天/报告发送口令、OTP、恢复码或账号地址。本窗口未执行。

## 证据

`g2-api36-inventory.json`、`g2-api36-auth-register.json`、`g2-api36-auth-list.json`、`g2-api36-intent-list.json`、`g2-api36-intent-list-after.json`、`g2-api36-product-check.json`、`g2-api36-product-wifi-status.json`、`g2-api36-product-google-guide.json`、`g2-api36-product-google-verify.json`、`g2-api36-product-wifi-manual.json`、`g2-api36-product-recover.json`、`g2-api36-product-dryrun.json` 均位于 [`evidence/`](evidence/)。全部是冻结产品脱敏 envelope，无原始 serial、真实 SSID/BSSID/MAC/IP、账号地址、口令、OTP/token/Cookie 或 raw stdout/stderr。历史 API37/CMF 报告证据保留原样。
