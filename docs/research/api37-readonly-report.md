# AdbFlow Android 17/API 37：独立脱敏只读诊断研究

## 结论与边界

2026-12-28 收到协调者显式 GO 后，我在独立分支 `research/api37-readonly` 对当时由本次 inventory 进程内发现的唯一授权 CMF 设备完成一个只读窗口。窗口 UTC `2026-12-28T10:36:22Z` 至 `10:36:29Z`，记录 25 次 ADB 调用：2 次 host `devices -l`、23 次固定设备命令，每条设备命令只执行一次。25 次均正常退出，无超时、无输出上限命中、无控制字符/异常编码/空字节标志，stderr 字节合计为 0。

本次观察确认设备自报 SDK 37、Release 17，普通 shell UID 2000、SELinux Enforcing；`cmd wifi status` 成功返回并显示 WiFi 已启用观察标记，三项定向包查询均观察到精确匹配的 `package:` 行。与此同时，`command -v wifi` 返回 rc 1 且无字节输出，`cmd wifi help` 返回 rc 255 但 stdout 有 11,621 字节且 stderr 为空；account checkin 输出未匹配固定计数格式。这些差异需要保留为解释边界，不能据此宣称 WiFi、GMS 或 account 整体可用或不可用。

本报告只描述独立诊断事实、合理推论和未证项，不宣称 Android 17/API 37 已获生产支持或认证，不修改阶段 1 认证矩阵。产品源码、契约、README、生产/QA 文档与已签证据均未改动，也未执行任何设备写入。

## 授权、固定输入与独占锁

- 固定 ADB 路径为 `C:/Program Files/Adb/platform-tools/adb.exe`，运行前核验文件大小 8,659,608 字节与 SHA-256 `bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee` 匹配固定 pin；证据记为 `host_pin.confirmed=true`。脚本没有 `--adb`、serial、状态目录或证据目录覆盖，也不从 PATH 选择程序。未调用 `adb version`，版本族来自固定文件 pin。
- 初始与末尾 host inventory 都只观察到一条 `state=device` 记录；末尾记录与本次进程内保留的初始身份及受授权描述符相同。raw serial 只留在进程内存，证据只含 opaque alias `device-201847e99a` 与 masked serial `[REDACTED_SHA256_875932e52747]`；后者与已签 `g2-reopen-auth-list.json` 的脱敏身份相同。
- 当前授权记录 schema/binding 有效，别名 `cmf-g2`，`purpose=phase1-readonly`，`not_timeprice=true`，未撤销且在窗口内未过期。可见 actions 为 `check`、`google_guide`、`google_verify`、`wifi_protected_verify`、`wifi_recover`、`wifi_status`；具备要求的只读 `check` 与 `wifi_status`，且没有 `wifi_open_apply`。记录创建/到期时间分别为 `09:53:51Z` / `11:53:51Z`。
- 取得锁前和持锁后 intent 目录均无条目，初始、持锁和后置 pending 均为 0。只读核验了既有状态根与 auth、locks、intents、intent-history 五目录的受保护 DACL；仅接受当前用户及与生产 ACL 同形的固定 OS 主体，没有调用生产初始化代码、改 ACL、登记/撤销授权或写语义状态。
- canonical key 与冻结公式一致，锁文件与生产路径同形。`CreateFileW` 独占句柄由本进程取得，未遇 busy，没有等待重试；异常/结束路径只关闭句柄，没有删除、老化或按 PID 处理锁。`lock.acquired=true`、`owned_by_this_process=true`、`released=true`。操作系统按生产锁语义打开/创建锁文件不属于语义状态写；没有清理或改写任何状态文件。

## 逐命令结果

所有设备命令都从新进程启动，精确带本次进程的 `-s`，stdin 为 `DEVNULL`，host 不经过 shell。每项超时上限 3 秒，stdout/stderr 各 64 KiB；下表字节数为观测计数，不保留原文。耗时只落下固定桶。

| argv_id | rc | stdout/stderr 字节 | 耗时桶 | 脱敏观察 |
|---|---:|---:|---|---|
| HOST_DEVICES_INITIAL | 0 | 132 / 0 | 50-249ms | attached 1；唯 `device` 1；身份仅本进程内存 |
| GET_STATE | 0 | 8 / 0 | 50-249ms | `transport_state=device` |
| GETPROP_SDK | 0 | 4 / 0 | 250-999ms | SDK 37 |
| GETPROP_RELEASE | 0 | 4 / 0 | 250-999ms | Release 17 |
| ID_U | 0 | 6 / 0 | 250-999ms | UID 2000 |
| GETENFORCE | 0 | 11 / 0 | 250-999ms | SELinux Enforcing |
| COMMAND_V_CMD | 0 | 17 / 0 | 250-999ms | found；`SYSTEM_BIN` 归一化 |
| COMMAND_V_WIFI | 1 | 0 / 0 | 250-999ms | 非零 rc；因而不做 found/absence 解析 |
| COMMAND_V_PM | 0 | 16 / 0 | 250-999ms | found；`SYSTEM_BIN` 归一化 |
| COMMAND_V_SETTINGS | 0 | 22 / 0 | 250-999ms | found；`SYSTEM_BIN` 归一化 |
| COMMAND_V_DUMPSYS | 0 | 21 / 0 | 50-249ms | found；`SYSTEM_BIN` 归一化 |
| COMMAND_V_GETPROP | 0 | 21 / 0 | 50-249ms | found；`SYSTEM_BIN` 归一化 |
| COMMAND_V_ID | 0 | 16 / 0 | 50-249ms | found；`SYSTEM_BIN` 归一化 |
| COMMAND_V_GETENFORCE | 0 | 24 / 0 | 250-999ms | found；`SYSTEM_BIN` 归一化 |
| CMD_WIFI_HELP | 255 | 11621 / 0 | 250-999ms | 非零 rc，stdout 因策略不解析、未知内容丢弃 |
| CMD_WIFI_STATUS | 0 | 140 / 0 | 50-249ms | 可观察；WiFi enabled=true，disabled=false；完成/SSID/BSSID/IP 标签标记均未观察到 |
| SETTINGS_AIRPLANE | 0 | 3 / 0 | 250-999ms | `airplane_mode_on` 归一化为 `VALUE_0` |
| SETTINGS_HTTP_PROXY | 0 | 6 / 0 | 50-249ms | `NULL_SETTING`；未保留值 |
| SETTINGS_GLOBAL_HTTP_PROXY_HOST | 0 | 6 / 0 | 50-249ms | `NULL_SETTING`；未保留值 |
| PM_LIST_GMS | 0 | 219 / 0 | 250-999ms | 观察到精确 GMS 行；另有 4 行不符查询范围，只在内存计数并丢弃 |
| PM_LIST_GSF | 0 | 32 / 0 | 50-249ms | 观察到精确 GSF 行；查询范围一致 |
| PM_LIST_VENDING | 0 | 29 / 0 | 50-249ms | 观察到精确 Vending 行；查询范围一致 |
| DUMPSYS_CONNECTIVITY | 0 | 64349 / 0 | 250-999ms | 253 个非空行；Wifi 与 network 结构标记可见；输出仅保留形状级布尔/计数 |
| DUMPSYS_ACCOUNT_CHECKIN | 0 | 34 / 0 | 50-249ms | check-in 计数格式未识别；1 条非 Google 行计数后丢弃；无安全账号计数 |
| HOST_DEVICES_FINAL | 0 | 132 / 0 | 50-249ms | 唯 `device` 1；与初始 raw identity/授权描述符同形 |

耗时桶合计：12 条 `50-249ms`，13 条 `250-999ms`，没有 `<50ms` 或 `>=1000ms` 单命令记录。起止墙钟跨度 7 秒，整体证据桶为 `>=1000ms`。最大单条 stdout 计数是 connectivity 的 64,349 字节，低于 65,536 上限；所有调用 `output_limit_hit=false`、`initiated=true`、退出状态为 `exited`，没有 timeout、launch error、collector error 或自动重试。

`UNCLASSIFIED_DISCARD` 共出现 22 次，是通用诊断词扫描器的保守标签：未匹配固定 permission/service/SELinux/syntax/not-found 词族，未匹配的原始文本不落盘。它不是命令失败标志；逐命令允许列表解析成功时仍只输出上表的安全值。空输出且 rc 1 的 `COMMAND_V_WIFI` 没有触发该标签。全部证据没有控制字符、NUL、ANSI 或异常 UTF-8 丢弃标志。

## 可交叉确认的硬事实

1. 固定 pin、身份和传输状态相互吻合：host inventory 前后均唯一 `state=device`；同一进程内身份与授权绑定匹配；设备 `get-state` 返回 `device`，普通 shell UID 为 2000。
2. OS 版本自报为 SDK 37 / Release 17，SELinux 为 Enforcing；这些值来自各独立进程的最小安全解析，而不是从版本名或生产认证矩阵推断。
3. 七个固定 basename `cmd`、`pm`、`settings`、`dumpsys`、`getprop`、`id`、`getenforce` 都以 rc 0 在 `/system/bin` 归一化被发现。`wifi` 的发现命令是 rc 1、空 stdout/stderr；按本 profile 的非零 rc 策略不能把它写成已解析的 NOT_FOUND。
4. `cmd wifi status` 是 rc 0、140 字节的安全可观察输出，并且 WiFi enabled 标记为真。它与 `command -v wifi` rc 1 可以同时成立：`cmd` 已存在，`cmd wifi status` 经 `cmd` 分派；不能仅由 `wifi` basename 查询失败推断 WiFi 服务不存在。
5. `cmd wifi help` 并非“空输出或未启动”：已启动、正常退出、耗时在 250-999ms 桶、stdout 11,621 字节、stderr 0。只是 rc 255 触发非零 rc 丢弃，因此无法把任何帮助文本中的命令/能力保存为证据。
6. 设置接口返回 `airplane_mode_on=0`；两个代理全局设置均呈 `null` 枚举。这里没有保存代理主机、地址或其他原始值。
7. GMS、GSF、Vending 各至少观察到一条精确匹配 `package:` 行。这支持“定向查询返回了目标包行”，不等价于包可运行、签名有效、Google 登录可用或账号存在。GMS 定向查询另返回 4 条范围外行；该事实只保留计数，不能据此恢复全量包名。
8. connectivity 返回 rc 0 且有 253 个非空行及 Wifi/network 结构标记；account checkin 返回 rc 0 有 34 字节，但未匹配允许的 Google 计数格式。成功退出只证明相应 `dumpsys` 调用正常结束，不等于 provider 功能完整或账号缺失。

## 未解释但可交叉确认的窗口间观测漂移

早先冻结产品 G2 证据 `docs/phase1/evidence/g2-raw-readonly-probe.json`（`2026-12-28T09:55:57Z`）与 `g2-clue-probe.json`（`2026-12-28T09:57:21Z`）记录了同一 masked identity `[REDACTED_SHA256_875932e52747]`；本独立 research 窗口在 `10:36:22Z–10:36:29Z` 也记录了该 identity，授权别名同为 `cmf-g2`，两边均取得 canonical 锁、只做只读操作、零写且 pending 为 0。两边还可对到 `get-state=device`、SDK 37、Release 17、UID 2000、SELinux Enforcing；research 证据另外确认锁已释放。相同脱敏身份、基础 OS 字段和锁结果支持将它们作为同一目标类的跨窗口对照，**不支持**据此断言设备服务已被早先窗口“热启动”、发生过重启或环境切换。

| 同类固定观察 | 早先冻结产品 G2 证据 | 独立 research 窗口 |
|---|---|---|
| `cmd wifi help` | candidate 为 rc 20、`stderr_present=true`、不可观察；`g2-clue-probe` 记录 stdout 0 / stderr 31 字节，分类 `SERVICE_UNAVAILABLE_CLUE` | rc 255、stdout 11,621 / stderr 0；非零 rc 触发原文丢弃，不能恢复 help 能力 |
| `cmd wifi status` | rc 20、`stderr_present=true`、不可观察；clue 记录 stdout 0 / stderr 31 字节及 `SERVICE_UNAVAILABLE_CLUE` | rc 0、stdout 140 / stderr 0；安全解析为可观察且 `wifi_enabled=true`，未见 completed/网络标签命中 |
| 三项 `settings get global` | airplane、http proxy、global host 均为 rc 20、`stderr_present=true`；clue 各为 stdout 0 / stderr 35 字节及 `SERVICE_UNAVAILABLE_CLUE` | 三项均 rc 0、stderr 0、stdout 分别 3 / 6 / 6 字节；安全归一化为 `airplane_mode_on=0` 与两个 `NULL_SETTING` |
| 三项定向 `pm list packages` | `g2-raw` 中 GMS、GSF、Vending candidate 均 rc 20 且 `stderr_present=true`；clue 直接记录 `pm_gms` 为 rc 20、stdout 0 / stderr 34 字节及 `SERVICE_UNAVAILABLE_CLUE` | 三项均 rc 0、stderr 0，stdout 为 GMS 219 / GSF 32 / Vending 29 字节；均观察到精确目标 `package:` 行。GMS 的 4 条范围外行只计数丢弃 |
| `dumpsys connectivity` | rc 0、`stderr_present=true`、不可观察；clue 记录 stdout 0 / stderr 34 字节及 `SERVICE_UNAVAILABLE_CLUE` | rc 0、stdout 64,349 / stderr 0；253 个非空行，只保留 Wifi/network 等形状级布尔和计数 |
| `dumpsys account --checkin` | rc 0、`stderr_present=true`、不可观察；clue 记录 stdout 0 / stderr 29 字节及 `SERVICE_UNAVAILABLE_CLUE`，Google 类型计数不可得 | rc 0、stdout 34 / stderr 0；34 字节未匹配固定 check-in 计数格式，仍不推断账号存在或缺失 |

该对照保持证据各自的原貌和适用范围：`g2-clue-probe` 的 `fallback_packages` 是另行记录的候选回退观察，不把它混同为上述三项目标 `pm list packages` candidate。早先冻结产品证据记录的是其产品采集 harness 在自身窗口看到的 rc、stderr/字节形状和固定分类；它不能因本次 research 返回更多 stdout 就被“追认”为采集错误。反过来，research 的固定白名单、解析器与 rc/字节策略得到的是另一个授权时刻的独立观察，也不能覆盖、替换或追认已签 G2 证据。两套证据分别保留。

两窗口存在明确的时间差，且两份脱敏证据都没有保留可用于前后比较的 `transport_id`；相同 masked identity 与基础 OS 字段不证明中间没有 transport 重建、boot 状态变化或环境切换。执行 harness 也不同：早先产品探针含更多属性和不同回退采集路径、采用产品侧的观察/错误分类；research 使用固定 23 条命令、新进程、统一 3 秒/64 KiB 边界和更严格的非零 rc 丢弃/允许列表。上述差异究竟是设备 WiFi/package/account 服务处于不同就绪状态、transport/ADB server 会话不同、boot 或休眠状态变化，还是两次采集/分类 harness 对同一设备状态得到不同可观察表示，现有证据不能择一归因。不能无证断言是服务热启动、重启、环境切换或早先采集/分类失误。

归因需要架构审查在不回写、不泄露脱敏证据的前提下对照原始采集日志与操作时间线（包括窗口内设备 boot/uptime、ADB/transport 会话、命令起止与退出、stderr 采集和产品分类过程），并在显式授权的更多同形窗口中重复分层对照。当前任务不新增设备命令，也不把任何假设升级为事实。

## 未知、合理推论与未证项

- **WiFi 帮助与状态接口的差异未完全解释。** `cmd wifi help` 的 rc 255 可能是帮助路径的退出码约定，也可能是命令表面的兼容差异；因为原始 stdout 被丢弃，二者均未证。它相对早先 G2 的 rc 20/空 stdout/服务不可用线索的漂移，又受上述窗口时间、transport 与 harness 未知量影响。`cmd wifi status` rc 0 是本窗口可用的直接观察，但不能外推 connect/apply/scan 等接口；本任务从未调用这些接口。
- **WiFi 关联状态未知。** status 输出只见 enabled 标记，没有 completed-connection、SSID、BSSID 或 IP 标签的解析命中。没有命中不等于这些网络值不存在，也不等于一定未连接；可能是字段布局不同、状态未完成或内容没有匹配固定格式。没有保留任何网络标识。
- **GMS/GSF/Vending 的存在行已观察，运行可用性未证。** 尤其是 GMS 查询的 4 条额外行在内存计数后丢弃，不能识别额外包名或解释其与过滤语义的关系；也没有执行包详情、启动、登录或写操作。
- **账号存在性与 provider 可用性未知。** `--checkin` 输出未匹配安全计数格式，不能由 `google_type_count=null` 推断账号不存在，也不能由 rc 0 推断账号 provider 可用。普通 account dump 被禁止且未执行。
- **connectivity 深度语义未知。** 只保存了行数、Wifi/network 结构布尔与敏感字段标签是否命中；未保存链路、地址、代理/PAC、能力、错误原因等原文。其 64,349 字节接近但未达到 64 KiB 上限，本次没有截断；未来若输出稍增，当前窗口仍会记录上限命中并停止。
- **无诊断错误词族不等于无平台异常。** 安全可扫描字节没有出现固定 permission、service unavailable、SELinux访问拒绝或 syntax 线索；rc 1/255 的差异与 account 格式不识别仍需要后续证据解释，不能把它们按词法缺失归为已解释。

## 后续所需证据

- 若协调者另开授权窗口，可用同设备、同固定 ADB pin 与同白名单做 API 36 对基线，比较 `command -v wifi`、help rc/字节形状、status 结构、三个定向包查询和 account checkin 格式；这是差分证据，不能代替生产认证。
- 对 `cmd wifi help` 的非零 rc 路径，需要经单独评审的版本化安全解析器只提取固定能力布尔；仍不保存帮助原文，不自动重试本次窗口。
- 对 account checkin，需要从公开/合成 check-in 样本先证明计数 grammar，再在授权窗口仅输出固定类型计数；普通 account dump 保持禁止。
- 对 connectivity，若增加诊断粒度，需要先以合成夹具证明字段级允许列表与隐私边界；当前 64 KiB 上限已经足够接近，不宜靠放松上限扩大读取。

## 脱敏证据与交付

脱敏 JSON 为 `research/api37-readonly/evidence/api37-readonly-20261228T103622Z.json`。落盘前安全扫描未命中 raw serial、MAC/IP/email 或敏感字段赋值；完成后再对最终 JSON 扫描也为空。证据只含固定标签、时间、桶、字节计数、固定枚举、布尔量、最小安全值及上述身份/锁确认。该窗口没有检测到超时、截断、异常字节、stderr 输出或写入迹象，终端状态为 `COMPLETED_READ_ONLY_DIAGNOSTIC`。
