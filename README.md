# AdbFlow

AdbFlow 是独立、按需启动的 Android 设备准备工作流 CLI。首版只接受显式 USB serial，不常驻后台，不与 adbtool 的内部实现、配置或数据库耦合；阶段 1 不改 adbtool。

## 当前阶段与安全基线

阶段 1 的唯一封闭契约已冻结，G1 纯假件/临时夹具门禁已通过；G2 真机矩阵尚未获另行授权和执行。Android 11–16 / API 30–36 只是候选池；仓内获认证组合表为空，任何真实 API/OEM 组合在 G2 完成并把证据加入冻结矩阵前都返回 `BLOCKED/20 UNVERIFIED_COMBO`，不宣称支持。

- Wi-Fi 自动写入只适用于本人事先批准的隔离、无门户开放 AP。口令网络（WPA2/WPA3）只由本人在手机系统 Wi‑Fi 界面输入一次；AdbFlow 不接收、保存或传递任何口令，只负责静态指引和明确人工报告后的只读验证。
- Google 只给静态人工步骤和独立的只读账号存在性观察。它不自动打开 Activity、不点击、不 OCR、不截图，也不接收账号、密码、OTP、2FA、恢复码、Cookie 或 token；不声称某账号是工具新增的。
- 工具保留五状态退出码 `PASS/0`、`MANUAL_REQUIRED/10`、`BLOCKED/20`、`FAIL/30`、`NOT_RUN/40`。JSON 的 `operation` 是唯一机器命令名；CLI 子命令只有规范中的一种写法。
- `write_dispatched` 表示本次调用是否把写请求交给 ADB；`observed_transition` 只表示同次调用中可信的前后只读观测证明设备状态变化。二者替代旧的单一 `changed` 字段。
- 写前同步落盘无秘密意图；已派发但结果不明时返回 `BLOCKED/20 OUTCOME_UNKNOWN`，不自动重发，锁释放也不清除意图。只有可信只读证明或显式本地处置能解除。
- 默认干跑零 ADB 调用、零锁、零状态写入；只读预检由独立的 `wifi status` 等命令完成。
- 生产只信任固定路径、版本与 SHA-256 固定的本机 ADB；不信任 PATH、cwd、环境变量或任意 `--adb`。标准 ADB 客户端在本地 server 不存在时可自行拉起或复用，AdbFlow 不显式 kill/restart server。
- 所有原始 subprocess 文本只在内存白名单解析。输出、证据和错误模板不包含原始 serial、SSID、BSSID、MAC、IP、账号、口令、OTP 或 token。

## 唯一权威契约

运行时的唯一机器规范是 [contract_v1.json](src/adbflow/contract_v1.json)，可读索引是 [contract-v1.md](docs/phase1/contract-v1.md)。实现必须从该 JSON 读取状态、退出码、原因与操作表；不得新增别名入口、模式、原因或输出字段。

CLI 唯一映射：

| CLI | JSON operation | 模式 |
|---|---|---|
| `inventory` | `inventory` | `read_only` |
| `check --serial …` | `check` | `read_only` |
| `wifi status --serial … --ssid-stdin` | `wifi.status` | `read_only` |
| `wifi connect --serial … --security … [--mode dry_run\|apply]` | `wifi.connect` | `dry_run` / `apply` |
| `wifi manual --serial … --security wpa2\|wpa3` | `wifi.manual` | `manual_report` |
| `wifi recover --serial … --ssid-stdin` | `wifi.recover` | `read_only` |
| `google guide --serial …` | `google.guide` | `read_only` |
| `google verify --serial … --human-report …` | `google.verify` | `manual_report` |
| `auth register …` | `auth.register` | `local_mutation` |
| `auth list` | `auth.list` | `local_read_only` |
| `auth revoke --serial …` | `auth.revoke` | `local_mutation` |
| `auth approve-open --serial … --ssid-stdin --approval-ref …` | `auth.approve-open` | `local_mutation` |
| `intent list` | `intent.list` | `local_read_only` |
| `intent dispose --serial … --intent-id … --confirm-local-disposition` | `intent.dispose` | `local_mutation` |

未知命令、字段、模式、缺省/重复/空选项、位置参数以及任何 password/passphrase/OTP/token 入口均在任何 ADB 或状态调用前机器一致地返回 `NOT_RUN/40 INVALID_REQUEST`。原始 SSID 在 AdbFlow 自身的 CLI argv、环境、stdout/stderr、日志、JSON、状态、证据、临时文件和磁盘中均为零值；每次调用至多从无回显 stdin/TTY 读入一次，只在当次进程内存中比较或使用，不跨调用保存。唯一例外是同次无口令开放网络 apply 为底层结构化 ADB 子进程与远端 `cmd wifi connect-network <ssid> open` 目标参数提供的 SSID；工具不得把它复制到其他 argv、环境、日志或落盘面。WPA2/WPA3 自动路径不向 ADB 传递原始 SSID 或任何口令。

## 运行

源码入口不需要第三方运行时依赖：

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -m adbflow inventory
```

可选本地构建后的控制台入口为 `adbflow`。阶段交付未下载工具或新增运行时依赖。G1 复验使用标准库 `unittest`，命令为 `py -3 -m unittest discover -s tests -p 'test_*.py' -q`（先设置 `PYTHONPATH=src`）。完整矩阵、真机证据和人工边界见 [`docs/phase1/main-report.md`](docs/phase1/main-report.md) 与 [`docs/phase1/human-in-loop.md`](docs/phase1/human-in-loop.md)。

阶段 0 文档保留在 `docs/phase0/`；阶段 1 的凭据、人工在环和入口边界以架构裁决及本仓冻结契约为准。
