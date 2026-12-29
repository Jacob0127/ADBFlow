# AdbFlow Android 16/17 平台服务与只读探针判定力审查（第二轮）

日期：2026-12-28（Asia/Shanghai）。性质：独立只读审查；本文不是 API 37 支持声明、认证证据、修复授权或真机操作指令。

## 审查基线、材料与证据等级

- 工作区为 `adbflow-android-platform-review`，开始时分支 `review/adbflow-platform-c48299c`、工作树干净，HEAD 为 `c48299c58f474eff25f66b1bd66ec9d958b2f40b`。相对已签源码候选 `ee5e2ae1d0f594b8e2de267c02a95949b38f054f`，差异只涉及 15 个既有 G2 报告/证据文件。本文只新增此审查报告；未运行 adb、产品 CLI、raw probe、构建或测试，未连接或操作样机。
- G2 归档：[`g2-readonly-reopened-report.md`](g2-readonly-reopened-report.md) 及其 [`evidence/`](evidence/) 下的 `g2-raw-readonly-probe.json`、`g2-clue-probe.json`、`g2-product-*.json`。其中 `probe_state=PASS` 只表示采集完成；冻结产品 `check`、`wifi status`、`google guide` 的 `BLOCKED/20 UNSUPPORTED_OS` 只表示 API 37 在冻结范围外。
- 既有官方源码核对：[`../phase0/evidence/official-sources.md`](../phase0/evidence/official-sources.md)。其 2026-12-26 记录直接读取了官方 Gitiles 的 Android 16 `/packages/modules/Wifi`、`frameworks/base` 与 `system/sepolicy`。本轮重新查询了 `developer.android.com/about/versions/17`、`/behavior-changes-all` 与 API level 页，均为 HTTP 200、确认 Android 17/API 37；官方 Gitiles 源码端点在当前网络超时，Google Code Search 的源码 RPC 限流。
- 为核对行号与 16/17 差异，本轮在系统临时目录读取了第三方 GitHub 镜像：Android 16 `frameworks/base` 取 `aosp-mirror` 中标为该 tag 的解引用提交 `99b01a65cc4c104933788b3143285ab6bae65827`；缺少公开镜像的模块仓库取 LineageOS `lineage-23.0`/`lineage-24.0` 对应代源码，仅作行号与结构旁证。下列 Gitiles URL 是所述 AOSP tag 的规范来源位置。凡关键行号同时被既有官方 Gitiles 核对、裁决记录和本轮快照支持的，标为 **[A]**；仅有第三方快照行号支持的标为 **[M]**，不把它们冒充本轮对官方主站的直连结果或 OEM 行为的源码证明。
- **[G]** 为上述归档的已观察设备事实；**[R]** 为项目经理转交的架构师正式裁决及本任务裁决材料。R 中“下一批只读探针”是待评估方案，不是本 worker 已获执行授权。

## 结论

1. AOSP Android 16 r1 与 Android 17 r1 均保留 `WifiShellCommand` 的 `help`、`status`、`connect-network`，以及 Wi‑Fi、Connectivity、AccountManager、PackageManager 的 Binder/Shell 入口。Android 17 的 Wi‑Fi 非特权名单和帮助增大、源码行号后移，状态仍以 `Wifi is enabled|disabled`、`ClientModeManager` 与 `WifiInfo` 文本输出；未见这组入口被删除。Android 17 的 `dumpsys account --checkin` 仍只输出类型/数量路径，`pm list packages` 仍以 `package:` 为行前缀。AOSP 事实不能证明这台 OEM 样机保留了原行为。[A]/[M]/[R]
2. 归档现象是：`cmd wifi help/status`、三个 `settings get`、三条 `pm list packages` 为 rc=20、stdout 0 字节、stderr 29–35 字节；`dumpsys connectivity` 与 `dumpsys account --checkin` 为 rc=0、stdout 0 字节、stderr 29–34 字节；三个固定候选包的 `dumpsys package` 回退同为 rc=0、stdout 0、stderr 有值。归档只保留分类 `SERVICE_UNAVAILABLE_CLUE` 和 `UNOBSERVABLE_FORMAT`，没有原始 stderr。[G]
3. 源码说明这些退出码本身不具单因判定力。`cmd` 的 rc=20 至少可表示服务管理器不可用、没有目标参数、找不到指定 Binder 服务，或服务的异步 Shell 回调确实返回 20；找不到 Binder 一行返回 20。`dumpsys` 在找不到服务或 dump 超时后仍返回 0；权限拒绝也可能由被调 dump 方法写出后返回。故 rc=20/0 既不能单独证明“服务缺失”，也不能单独证明权限、SELinux 或格式变化。[A]/[M]
4. 最符合归档证据的工作假设是：当前启动/策略/OEM 环境使这些 Binder 服务族或其 Shell/dump 路径未按 stock AOSP 对外可用，且现象至少集中在 framework 的 `cmd`/`dumpsys` 路径；这不是已证结论。`get-state=device`、可读 `getprop`、uid 2000 与 `Enforcing` 只说明 ADB、基础属性和 shell 上下文存在，既不证明 framework 已完整就绪，也不证明进程域、权限授予或每项 SELinux allow 规则。没有任何证据足以把根因定为 SELinux、权限、某个服务崩溃、Android 17 删除接口或 OEM 主动禁用。[G]+[A/M]→待验证假设。
5. 架构师固定探针中，`get-state/sdk/release/id -u/getenforce`、固定 `command -v`、服务名白名单可见性，以及原有六类失败/空输出调用可以组成最小交叉证据；最有判别力的是“命令存在 × 服务名可见 × 固定调用输出 × 显式诊断”的组合。`cmd wifi connect-network` 即使被源码列为非特权且另有权限检查，也会修改已保存网络并触发连接，不是只读探针，必须从本轮诊断执行集排除。重复现有调用而不增加命令/服务可见性和授权诊断，判定力很低。[A]/[R]
6. 当前裁决仍然成立：API 37 不进入生产候选池或认证矩阵，不宣称支持或永久不兼容，不开放 Wi‑Fi、账号或其他真机写入。建议的交叉取证是供架构师/项目经理决定是否另行授权研究窗口的顺序，不是已执行行动；若不授权新窗口，现有证据应维持 `DEVICE_LOCAL_UNRESOLVED/不可可信观测`。[R]

## 源码事实

### 1. `WifiShellCommand`、服务注册、权限与输出

| 项目 | Android 16 r1（API 36） | Android 17 r1（API 37） | 判定 |
|---|---|---|---|
| 类与 handler | `packages/modules/Wifi/service/java/com/android/server/wifi/WifiShellCommand.java`，类 L149、`NON_PRIVILEGED_COMMANDS` L155–193，包含 `connect-network/help/-h/status`；`WifiServiceImpl.handleShellCommand` L5954–5964 创建并执行此 handler | 同路径，类 L188、名单 L196–237；`WifiServiceImpl.handleShellCommand` L6263–6273。名单新增 `get-carrier-network-offload/list-interface-names/get-power-stats` 等条目 | 三入口仍存在；不是 API 37 新增或删除这三项。[A/M] |
| 分发/根检查 | `onCommand` L502–514：省略命令按 `help`；不在名单才是 root-only，shell uid 2000 遇到未知/非名单命令会抛含“or such command doesn't exist”的 `SecurityException` | `onCommand` L605–618 同逻辑 | “未知命令”和“非 root 命令”共用异常文案，stderr 不可作为稳定因果契约。[A/M] |
| `help` | `onHelp` L3433–3443 先写 `Wi-Fi (wifi) commands:` 与 `help/-h`，再写非特权帮助；uid≠0 不加 root 帮助 | `onHelp` L4804–4815 同结构 | stock shell 的 help 不需 root；成功时应有非空 stdout。[A/M] |
| `status` | case L1133–1135 调 `printStatus` 后返回 0；L2879–2907 即使 Wi‑Fi disabled 也至少写 enabled/disabled 与 scanning 两行，启用后写 Primary ClientModeManager；非 root 只取 primary 的公共 `ConnectionInfo` | case L1294–1296；`printStatus`/`printWifiInfo` L4098–4144 同分支；root 才枚举全部 managers/capabilities | stock 成功状态非空且 rc=0；无“未连接所以完全无输出”的 AOSP 分支。[A/M] |
| `connect-network` | case L1062–1080：解析配置，调 `mWifiService.connect(...)` 并返回 0；帮助 L2917–2929 仍接收可选 passphrase | case L1223–1242，帮助 L4154–4169；`connect` 调用同一 shell 包名 | 命令存在不等于只读；它保存/更新配置并发起连接，不能作为本研究探针。[A/M] |
| 服务权限 | `WifiServiceImpl.connect` L7216–7223 先要求 `isPrivileged` 或 NFC；`isPrivileged` L1336–1342 接受 `NETWORK_SETTINGS`、`NETWORK_SETUP_WIZARD`、`NETWORK_STACK`、`NETWORK_MANAGED_PROVISIONING` 或平台签名 | L7579–7586；`isPrivileged` L1438–1443 同集合，失败为 `SecurityException(... Permission denied)` | 授权 buffer 与 connect 的权限边界不能由 `connect-network` 出现在非特权名单推导为“任意 shell 可写”。[A/M] |
| Shell app 声明 | `packages/Shell/AndroidManifest.xml` L23 `sharedUserId="android.uid.shell"`；L126–127 网络/Wi‑Fi 读状态；L164 `DUMP`；L290 `NETWORK_SETTINGS`；L291 `CHANGE_WIFI_STATE`；L640 `QUERY_ALL_PACKAGES` | L23、L133–134、L172 `DUMP`、L308–309、L678 同项；功能代码有所扩充 | AOSP 设计中 shell 具备这些声明，但目标机实际包、授权/OEM 替换仍须证据。[A/M] |
| Binder 发布与真正启动 | `WifiService.java` L41–52 构造 service、`onStart` 发布 `Context.WIFI_SERVICE`（`wifi`）；L55–60 在 `PHASE_SYSTEM_SERVICES_READY` 才 `checkAndStartWifi()` | 同文件 L29–60，结构相同 | 名称可见只证明 Binder 已发布，不能证明 Wi‑Fi stack 已完成启动。[M] |

Android 16 的官方核对与既有记录相符：`official-sources.md` §2 直接记录 Android 16 名单 L155–180、connect L1062–1080、帮助 L2917–2929。Android 17 的模块文件行号与转交裁决中的 AOSP 16/17 对照相交。快照还显示：`WifiInfo.toString()` 在 16 L1550–1562、17 L1622–1635 均拼出 `SSID/BSSID/MAC/IP/Security type/Supplicant state/...`，其中 `IP` 直接追加 `InetAddress mIpAddress`（16 L270/L1557，17 L280/L1629），不是产品自己的 JSON/schema。因此“状态应有文本”可作静态事实；任何具体 OEM 字段、IP 表达和 parser 可接受性仍须真机正例，不能由标签外推。[A/M]

### 2. Connectivity：注册、dump 与退出语义

- `packages/modules/Connectivity/service-t/src/com/android/server/ConnectivityServiceInitializer.java` 是 `SystemService`（Android 16 L41，Android 17 L40）。构造器在 L61/L62（17）创建 `ConnectivityService`；`onStart` L72–82（17 L73–82）调用 `publishBinderService(Context.CONNECTIVITY_SERVICE, mConnectivity, false)`。`onBootPhase` 再转发给同组服务。16 的对应行为见同路径 L41–85 附近。[M]
- `packages/modules/Connectivity/service/src/com/android/server/ConnectivityService.java`：dump 重载进入 `dump(fd, writer,args)`，先 `hasDumpPermission`；拒绝时向传入的 writer 写 `Permission Denial: can't dump ... DUMP` 并返回。Android 16 L4702–4719，Android 17 L5254–5271。正常路径经 `LocalPriorityDump`，组内默认 timeout 常量 10,000 ms；超时分支打印 `dumpNormal timeout`，外层 dump 服务路径还有 `*** SERVICE ... DUMP TIMEOUT ... EXPIRED ***`。16 的对应常量与分支在 L1735 以后、L4702 以后；17 在 L1865 以后、L5254 以后。[M]
- `frameworks/native/cmds/dumpsys/dumpsys.cpp`：默认 `timeoutArgMs=10000`（16 L137、17 L139）；逐服务找不到时向 `std::cerr` 写 `Can't find service: <name>` 并返回内部 `NAME_NOT_FOUND`（16 L420、17 L433–435），但主循环最终仍 `return 0`（16 L304、17 L313）。dump 超时也会在 stdout 写 `DUMP TIMEOUT ... EXPIRED` 后返回 0（16 L286–304、17 L294–313）。[M]

这解释了为什么归档的 `dumpsys` rc=0 不是成功健康证明。若目标机按 stock native dumpsys 运行，服务缺失、服务内缺少/拒绝 dump 权限、超时都可由 rc=0 离开。归档 stdout=0 又使 stock 的“Permission Denial”、“dumpNormal timeout”或 native timeout 标记没有出现；它更像小 stderr 后早退，但缺少原文/时长桶，仍不能据 rc 定因。[G]+[M]。

### 3. AccountManagerService 的 `--checkin`

- `frameworks/base/services/core/java/com/android/server/accounts/AccountManagerService.java`：Android 16 `Lifecycle` L167–178 在 `onStart` 构造 service 并 `publishBinderService(Context.ACCOUNT_SERVICE,...)`；Android 17 L166–177 相同。`SystemServer.startOtherServices` 在创建 ContentService 前启动它（16 L1618–1624，17 L1654–1660）。Binder 名是 `account`。[A/M]
- Android 16 官方直接核对记录以及本轮官方 tag 快照：`dump` L5608–5621 先 `DumpUtils.checkDumpPermission`；`--checkin` 或 `-c` 才令 `isCheckinRequest=true`（L5608–5617）。checkin 分支 L5625–5630 仅调 `accountsDb.dumpDeAccountsTable`；普通分支 L5632–5654 会输出 `Accounts: <n>` 与 `account.toString()`，不能作为观察探针。[A]
- `AccountsDb.java`：16 L786–800 查询账户类型并聚合，逐行 `pw.println(type + "," + count)`；17 快照同路径 L806–820。16 的 `dump` 即使无账户也会先按用户写 `User <info>:`（L5613–5619），所以 stock 正常响应通常不是零字节；这只是 AOSP 对照，不是目标机保证。[A/M]
- Android 17 r1 保留相同的 `--checkin/-c` 判别和类型/数量调用，彼此行号约后移 114 行（17 L5722–5744）。官方裁决已独立确认 16→17 `AccountManagerService` 与 `AccountsDb` 仍保留该路径；本轮官方主站直连受限，因此 17 的精确行号等级为 [M]。`cmd account --checkin` 不是这条入口；`AccountManagerServiceShellCommand` 在 17 快照只识别 instant-service 相关两个子命令，归档调用的是 `dumpsys account --checkin`。[M]
- `core/java/com/android/internal/util/DumpUtils.java`：16/17 快照 L98–104 都要求 `android.permission.DUMP`，失败向 `PrintWriter` 写 `Permission Denial`。其 16/17 文本在此次可访问副本完全相同。[A/M]

所以只要 stock 服务可被找到、DUMP 被授予、无超时，“任何账号状态”都应有表结构或至少 User 头；空 stdout 不能证明无账号、无 Google 类型或服务永久删除。若服务没找到，native dumpsys 会写 stderr 而仍 rc=0，与本归档外形相容但不唯一。[G]+[A/M]。

### 4. PackageManagerShellCommand 与 `package` Binder

- `PackageManagerService.main` 在启动早期把 `IPackageManagerImpl` 注册为 Binder 名 `package`（Android 16 L1800–1804，Android 17 L1836–1840）；`SystemServer.startBootstrapServices` 在 Android 16 L1325–1330 / Android 17 L1375–1380 调它。`IPackageManagerImpl.onShellCommand` 创建 `PackageManagerShellCommand` 并 `exec`（16 L6679–6684，17 L7067–7073）。因此 `pm` 的实质命令入口是服务名 `package` 的 Shell 路径，不只是某个脚本文件。[A/M]
- `frameworks/base/services/core/java/com/android/server/pm/PackageManagerShellCommand.java`：Android 16 L161 类、L233 `list` 分派、L775–776 `packages`；Android 17 L164/L236/L790–791 结构相同。`runListPackages` 17 L974 固定普通前缀 `package:`，对 filter 用 `packageName.contains(filter)`（L1085–1090），写出结果后返回 0（L1168–1177）；16 的对应源码为 L958–1075、返回点在 L1162。`showSdks` 才改用 `sdk:`。帮助/负面参数可以是非零，但 stock `pm list packages <不存在过滤>` 是 rc=0、stdout 可空；本归档是 rc=20 且 stderr 非空，不能按“没找到包”解释。[A/M]
- Shell manifest 声明 `QUERY_ALL_PACKAGES`（16 L640、17 快照 L678）；普通调用还受调用 uid/用户/包可见性影响。`dumpsys package` 是另一路：其 dump 入口用 `DumpUtils.checkDumpAndUsageStatsPermission`（16 `PackageManagerService` L6689–6690，17 L7077–7078），需 DUMP 与 usage-stats 条件；拒绝或找不到服务不能从 rc=0/空 stdout 推出“包不存在/未安装”。[A/M]

归档三条 `pm list packages <candidate>` 的 rc=20、stdout=0 与 stock 正常成功或无匹配的 rc=0 形态不一致；三条 `dumpsys package` 回退的 rc=0、stdout=0则仍与找不到服务/权限/超时等歧义相容。两者组合指向 package Binder/cmd 路径没有按 stock 正常响应，但没有确定哪一个状态失败。[G]+[A/M]。

### 5. `settings` 的补充对照

- `frameworks/base/packages/SettingsProvider/src/com/android/providers/settings/SettingsProvider.java` 在 `onCreate` 调 `ServiceManager.addService("settings", new SettingsService(this))`（官方 Android 16 L410–438，关键 L435；17 快照 L457）。`SettingsService` 的 `onShellCommand` 执行 `MyShellCommand`（16 L41–53；17 快照 L49–60，后者含 OEM 补丁行，故只作行位参考）。这是 content-provider 进程/应用初始化时发布的 Binder，不等同于 `system_server` `onStart` 发布，启动时序本身就是一个可检验变量。[A/M]
- Android 16 `SettingsService.java`：`get` 分支把读取值 `pout.println(...)` 后返回 0（L129–275 中 GET L151–152、输出 L251–252、返回 L275）；无同名值仍可打印 `null`。`help` 走默认帮助（L130–131），未知/参数错误向 stderr 写并返回 -1（如 L162–171、195–196）。Android 17 可见快照保留该分派；体积差异包含下游 OEM 扩展，未把其行号声称为官方直连结果。[A/M]
- 因而合法 `settings get global <固定键>` 在 stock service 可调用时不应以 rc=20、零 stdout 结束；`cmd` 自身找不到 settings Binder 才是直接由源码支持的 rc=20 路径之一。权限/域/启动时序仍可影响“可调用”。[A/M]+[G]

### 6. Shell UID、SELinux 域与 `cmd` 退出码

- `frameworks/base/core/java/android/os/Process.java`：Android 16 `ROOT_UID=0` L74、`SYSTEM_UID=1000` L79、`SHELL_UID=2000` L89；Android 17 快照为 L77/L82/L92。`id -u=2000` 与 Android shell UID 常量相符，但不证明 system_server/各 service 存活。[A/M]
- `system/sepolicy/public/shell.te` L1–3 声明 `type shell, domain, mlstrustedsubject` 与 `shell_exec`；`private/adbd.te` L9 `domain_auto_trans(adbd, shell_exec, shell)`，16/17 快照相同。`id`/`getenforce` 不是域查询；归档没有保存 `getcon` 或 `selinux_check_access` 结果，不能从 uid=2000 独立证明实际域就是 `shell`，更不能证明 OEM policy 仍含 AOSP allow。[A/M]
- `private/shell.te`：17 L26 `app_domain(shell)`；L377–404 允许 shell 列服务并对大多数 `service_manager_type` 执行 find，明确排除若干安全/系统服务，随后对 dumpstate binder call；L537–547 neverallow 另排安全 HAL。Android 16 对应 L26、L357–381、L508–515。该一般宽度说明不能把某个服务“必然被 AOSP shell SELinux 全局禁止”当预设，但每服务 binder call、OEM 增删与当前 Android 17 policy 仍决定实际结果。[M]
- `frameworks/native/cmds/cmd/cmd.cpp`：Android 16/17 快照同一主逻辑。服务管理器为空 L174–182 返回 20；无参数 L186–189 返回 20；`checkService(<service>)` 为空 L214–227 向 `errorLog` 写 `cmd: Can't find service: ...` 并返回 20；存在时 `IBinder::shellCommand` 的负传输错误直接返回（L238–254），否则返回服务 `ResultReceiver.send` 的 `res`（L257–262）。所以 rc=20 也可能是服务处理器自己选的 20，而非找不到服务。[M]
- Android 17 新增 Binder/Shell 的命令具体实现并未被本审查证明和 16 完全相同；版本差异由具体文件行位、名单增加、功能代码扩展构成，不存在由 API 数字推导的统一退出码契约。[M]/[R]

### 7. framework 服务生命周期与 16/17 差异汇总

- `SystemServer` 的启动顺序是 `startBootstrapServices → startCoreServices → startOtherServices`（Android 16 L986–988，17 L1050–1052）。PackageManagerService 在 bootstrap 注册（16 L1325–1330，17 L1375–1380）；AccountManager 在 other 早期注册（16 L1618–1620，17 L1654–1656）；Wi‑Fi 仅在设备声明 `FEATURE_WIFI` 时于 other 启动（16 L2175–2180，17 L2256–2261）；Connectivity 初始化器在其之后启动（16 L2236–2241，17 L2317–2322）。`settings` 又由 SettingsProvider 创建时发布。可知并不存在“ADB 可见即所有命令服务必定就绪”的 AOSP 不变量。[A/M]
- `SystemServiceManager.startService` 反射构造并调用服务 `onStart`（16/17 L228–280附近），`startBootPhase` 再广播 `onBootPhase`（16 L303–332；17 L305–369，新增并行 phase 调度但语义仍是逐 phase 回调）。WifiService 的“先 publish、后 phase 启动栈”是该生命周期的具体例子。`get-state=device` 只证明 ADB transport，不足以替代同一时刻目标机的 boot/service 状态证据。[A/M]
- 版本差异归纳：三处已问 Wi‑Fi 子命令和主要分发/权限结构在 16/17 都存在；17 源码增长，非特权名单增加三项、帮助项目增加，类/方法行号后移；AccountManager 的 `--checkin` 保护与输出路径、`AccountsDb` 的 `type,count`、PM `package:` 列表输出与 service 注册路径保持；shell 数值 UID 常量保持；SELinux shell 定义为 adbd 自动转移到 shell，17 policy 的允许/排除列表有所增改，不能假定具体 AVC 结果相同。[A/M]

## 现象解释矩阵

“支持”只表示与本归档外形相容，“反对”表示 stock AOSP 下不太直接或缺少必要证据；“能区分”列是需要的外部交叉证据，不是已获授权去收集。总体结论只能是 **不可可信观测，原因未定**。

| 假设 | 支持证据 | 反对/限制 | 可区分的外部交叉证据 |
|---|---|---|---|
| H1 可执行命令缺失或被 OEM 移走 | 多组 `cmd` 家族同失败；OEM build 标识不同 | rc=20 不是 POSIX 126/127；归档为 transport exited，`cmd` 一次 rc20 更像进到 `cmd` 后找不到服务；未运行 `command -v`。`dumpsys` 有独立 stderr 且 rc0 | 固定 `command -v cmd/dumpsys/pm/settings`、固定路径 lstat/执行类、同一访客 shell 下 `cmd -l` 的 rc；fixed tarball/build manifest 说明二进制是否打包 |
| H2 `wifi/settings/package` Binder 未注册、未就绪、崩溃或已移除 | `cmd` stock L221–226 直接给 rc20；dumpsys 找不到服务写小 stderr 且返回0；Wifi/Settings 均有晚于 ADB 的启动时序 | 只有分类与字节数，原 stderr 未保留；多个不相干服务同时缺失不如一个共同策略/系统状态更简约；`get-state` 不说明 framework | `cmd -l` 或 `service list` 只在内存筛五个固定名及一个已授权已知控制名；带稳定 boot 状态/时序的重复；必要时 OEM boot/system-server 崩溃日志或维护证据（均另授权） |
| H3 权限/授权被拒绝 | UID2000；Shell app 的权限可能被 OEM/版本修改；connect 确有 `isPrivileged`；dump 服务确有 DUMP 检查 | AOSP Shell manifest 已声明 DUMP/NETWORK_SETTINGS/QUERY_ALL_PACKAGES 等；归档 `permission_denied_marker=false`，无显式 Permission Denial；wifi help/status 与 settings get 不走 root-only；若 dump 缺 DUMP，stock 常把拒绝文本写向输出而非 stdout 字节0 | 保留固定权限/SELinux 诊断枚举、目标机只读 package/permission 状态或策略厂商证明；获授权的健康同 API/同 build 对照；不能放宽权限、切 root 或伪造调用包 |
| H4 SELinux Enforcing 下的服务发现/Binder 调用拒绝 | `getenforce=Enforcing`、shell UID 与 `shell` 域设计；OEM policy可增改；拒绝可使 `checkService` 返回空并表现 like rc20 | AOSP shell policy 通常允许列服务和多数 find（有排除）；没有 `getcon`、avc/EACCES 或审计证据；“Enforcing”本身不等于拒绝 | 获授权的本机最小审计证据（明确 `avc: denied`/EACCES 与 comm、scontext、tcontext、permission、uid），实际 shell 域的只读证据；厂商 policy/build 对照。不能关 SELinux、setenforce 0、root 或加载策略 |
| H5 OEM 改写 wrapper/handler/服务或静默隐藏 | brand/product/build id 指向非纯参考设备；三个 cmd 家族与三类 dump 的 stock 外形不一致；多服务一致失败可由 OEM boot/模块策略产生 | OEM 值本身不证明改动；命令帮助/API 存在也不证明 OEM 保留；无同 build 返回码对照、厂商源码或稳定复现 | OEM BSP/build manifest、对应模块版本与集成说明；同型号/同 build 健康对照；另一授权 OEM 或干净 API37 AOSP 对照同样只读分类；需稳定输出/时间证据，不能用单次 rc |
| H6 输出格式/parser/schema 变化 | Wi‑Fi 帮助/状态文本与 WifiInfo 字段多且版本会增项；归档严格白名单会丢未知结构；OEM 可改文案 | 归档在解析前记录 stdout=0/行数0，不只是 parser 拒绝；AOSP 16/17 asked terms仍可辨；格式变化无法解释 cmd rc20 本身 | 服务可调用时保留固定结构化摘要：稳定非空、无拒绝诊断、无超时/限流、重复一致，才标 FORMAT_DIFFERENCE；原输出仍在内存白名单/丢弃，不能为取证落盘 SSID/MAC/IP 或账号地址 |
| H7 超时、输出上限、管道/缓冲或宿主退出传播伪影 | Android 宿主、固定 ADB、shell wrapper、不同命令都可能转换状态；dump 内建 timeout | raw 记录是 `initiated=true/transport_status=exited` 且小 stderr，无 timeout/output-limit 证据；stdout=0 是采集字节数而非报告脱敏漏写；dumpsys stock 超时会写 stdout timeout 标记；rc20 对多项均有 | 每条记录单调时长桶、超时状态、output_limit/截断标志、退出来源（本地传输 vs 远端 cmd callback）、固定 ADB 版本；必要时同 argv 多次和健康控制。仅 `TIMED_OUT`/明确 timeout 字段才归 TIMEOUT |
| H8 正常负面/无数据（未关联、无匹配包、无账号） | `dumpsys` rc0 单独看似正常；无匹配包 stock 可空；Wi‑Fi 可 disabled | stock Wifi disabled 仍有两行 rc0；settings get 无键可打印 `null` rc0；account checkin 可只有 User 头；归档恰是 cmd rc20+stderr，三条 dump 也无正常结构。不能以“无网络/无账号”作统一解释 | 先分清 cmd rc20 与 dump rc0；健康服务正例/空数据对照、stock service 版本和 parser schema。正常空数据需要成功执行证据，不以空数组当负观测 |
| H9 Android 17 官方删除或保证不兼容这些接口 | 当前设备确为 release17/SDK37 | 16/17源码均有入口，状态/列表/checkin路径保持；OEM 现象不能外推到 AOSP；也无 API30–36 正例 | 健康 API37 AOSP/多 OEM 对照、模块版本与正式 API/兼容文档、修复环境后 G2。当前最多“此设备不可观测”，不能称 API37 已支持或已不支持 |

## 探针判定力

### 1. 架构师固定集合逐项评估

| 固定探针 | 能证明 | 不能证明 | 保留与风险 |
|---|---|---|---|
| 同 pin ADB、当前授权 serial、canonical 锁；`get-state` | 传输存在、目标仍是当前授权设备、采集互斥条件满足 | transport 可见性不证明 boot complete、system_server、Wi‑Fi/账号服务或 OEM 语义 | 保留为每次采样前置；异常即停，不自动重授权、不换 serial/设备、不并发 QA |
| `getprop ro.build.version.sdk/release` | 本次目标版本/API 上下文，检验窗口内漂移 | 不证明 37 支持、厂商分支、模块版本或任何服务健康 | 保留；只落安全版本值；版本变化使旧窗口证据分段 |
| `id -u`、`getenforce` | 当前命令上下文 UID 与全局 Enforcing/Permissive | `id -u=2000`不能单独证明 SELinux 域为 shell；Enforcing 不证明某次拒绝发生或无其他 allow | 保留为控制，不自称完整域/权限证据；`getcon`/AVC 不在已授权 fixed set，须另批 |
| 固定 `command -v` 查 `cmd/dumpsys/pm/settings` | 命令名在受控 shell PATH 是否可解析；rc/存在布尔可区分“名字找不到”与“进到服务分发却失败” | builtin/普通 file 可解析不等于 DAC/SELinux 允许执行；也不能证明 `wifi` 子命令、`package`/`settings` Binder 或内部 handler 存在、可用 | 保留；只传固定字面量并记录布尔/rc，禁止拼接用户输入、alias/环境覆盖与任意执行。与 `cmd -l/service list`混用才能分层 |
| `cmd -l` 或 `service list`，仅内存筛 `wifi/connectivity/account/package/settings` 固定名 | 若调用本身成功且目标在列，证明 ServiceManager 当时有可枚举的 Binder 名；不在列是“不可见/未注册”的线索 | 不证明 handler 子命令、健康、权限、dump 格式；listing 自身可能因 SELinux/服务管理器失败；Wi‑Fi `onStart` 后仍待 phase，Settings 可延迟出现；OEM 可只注册空/改写服务 | 保留但不要落全清单。建议架构批准一个固定、非敏感控制服务名以区分全局列表失败与目标特定缺席；这是对 fixed set 的澄清，不是本 worker 已运行 |
| `cmd wifi help` | 服务可调用时检验稳定帮助/命令分发，不触发配置/网络写；stock AOSP shell 应非空 rc0，且无需 root | 不能证明 Wi‑Fi enabled、开/关联、安全类型、IP或可用网络；支撑输出不能外推到 connect/profile | 必须保留为“handler 活性”探针；任何内容不用于认证；未知格式只留分类 |
| `cmd wifi status` | 诊断 Wi‑Fi service 状态读链并提供 enabled/primary/security 线索；stock disabled 也至少两行，成功连接有可辨文本 | 不证明网络是批准的隔离开放 AP、互联网/无门户、WPS/管理员限制或 Google 服务；`security_markers=[]` 不代表 open | 保留为服务可观测性探针；解析白名单/计数/布尔，不保存 SSID/BSSID/MAC/IP 和原文本，不据此谓词执行写入 |
| `settings get global airplane_mode_on/http_proxy/global_http_proxy_host` | 三个固定、低复杂度标量读取；stock get 成功 rc0、值为 `null` 也非空；支持判断 SettingsService/get 权限/格式 | 不证明全局设置服务健康于所有 namespace，不证明网络连通、无代理/无门户；值本身可能敏感 | 保留最小三键，不回显真实值；若结果为未知不把它等同“功能缺失” |
| `pm list packages <gms/gsf/vending>` 三条固定 | 包服务可调用时分别观察候选包是否存在；stock 成功匹配写 `package:`，无匹配是 rc0 空stdout | 空匹配不等于“服务缺失”；rc20 不等于候选包版本；存在/版本均不可由严格 parser 失败推断；不能读取全包表/路径 | 保留三条固定候选，只内存匹配精确包名并输出存在布尔/版本白名单；禁止包全表、installer/path、应用清单等隐私扩张 |
| `dumpsys connectivity` | 服务/dump 可调用且输出足够时，可提取指定 VPN/portal 冲突线索；stock permission/schema 检查可形成非空拒绝/超时标记 | rc0 本身无证明力；空 stdout/异常 stderr不能判 Wi‑Fi/VPN/portal状态；全量 dump敏感 | 保留受控单服务 dump，只留指定布尔/解析版本；不运行 `dumpsys wifi`、网络全量清单、scan results或任意其它 service |
| 仅 `dumpsys account --checkin` | 若 service/dump 正常，则 stock 只进入账户类型/数量聚合，可判断固定 Google authenticator 类型是否出现及计数；rc0空输出只证明未获得可信观察 | 不能证明登录有效、账号归属、同步/Play可用或普通账号详情；权限/服务/格式仍歧义 | 必须保留 `--checkin` 约束；禁止普通 `dumpsys account`、地址/token/OTP和原始输出落盘；固定类型计数为唯一结果 |

固定集合中的 `cmd wifi connect-network`只出现在要核对的源码入口，不属于只读执行集：`open` 也会保存网络并发起连接；WPA 类型还可能带口令。不得用 `help/status` 失败来“试一试 connect-network”，也不得以 rc=20 无事发生为由重试。任何 `apply`、连接切换、账号登录、root、SELinux/策略修改均在边界外。[A]/[R]

### 2. 结果组合能区分到哪里

| 观察组合（均为另行授权时的判读规则） | 最多可支持 | 不能跳到 |
|---|---|---|
| `command -v` 指示关键二进制不存在/不可执行，`cmd -l` 也因命令层失败 | 命令打包/PATH/执行层问题；首先修环境/查 OEM build | 不能据此评 Binder 服务缺失，更不能称 API37 不支持 |
| 二进制存在，`cmd -l`/`service list` 调用成功；五服务名或其控制名可见；同一固定 help/status/get/list/dump 重现 stock 非空稳定成功 | 这些路径在该设备/时刻已可调用；此前可能是启动时序/瞬时状态；可为 parser/G2 适配提供新证据 | 一次正例仍不认证 API37，也不证明写入/安全类型/账号登录；必须新契约、独立 QA 与认证窗口 |
| 二进制存在且列表成功；目标服务名可见；无参数错误却 rc20/空 stdout，dump 仍空 rc0；无显式 Permission/AVC/timeout | 服务名曾发布但 handler/子命令/dump 路径被改写、拒绝或当前策略/Binder调用不可用；归 `DEVICE_LOCAL_UNRESOLVED` | 不可在“权限 vs SELinux vs OEM”中任选单因，也不可从帮助失败推 connect 权限 |
| 二进制/列表失败但一个独立控制服务/另一固定无敏感命令可成功 | 缩小到 cmd/dumpsys 包装或特定服务可见性，而非整个 ADB/framework；仍需显式诊断分权限、策略、OEM | 控制成功不能证明故障服务健康；若控制也失败则仍是 common-path/启动层歧义 |
| 列表明确无目标名，但其它已知控制可见；同一窗口重复、版本/时间稳定 | 目标 Binder 当时未注册/未开始/被隐藏的较强线索 | 没有本机 policy/audit 和厂商证据时仍不能排除 SELinux 隐藏或 OEM 故意不发布；需服务初始化日志/坏 build 证据才能定因 |
| 出现固定 `Permission Denial`/SecurityException 标记；或固定 AVC/EACCES 与 uid/Enforcing/scontext关联 | 指向权限/DAC 或 SELinux 的相应路径；保留原类别与计数，不保存敏感原串 | 单个权限拒绝不证明其它服务同因；connect 的授权拒绝也不能外推 help/status；不能自动提权修复 |
| 服务已执行且稳定非空，无拒绝/SELinux/timeout，重复输出同一结构，仅严格 parser 拒绝 | 格式/schema/版本文本变化，或 OEM 文本适配需求 | 不能用宽泛正则/空数组放行；仍须真机正例、版本化 parser 与脱敏证明 |
| `transport_status=timeout/read_timeout`、超过固定时限或 output-limit/截断标志单独出现且重复 | 至少该 argv 存在时延/响应/输出边界问题；与启动未完成或 OEM 服务阻塞等合并解释 | 不能由 `transport_status=exited` 事后猜超时；一次慢不证明服务缺失/SELinux |
| 全部结果仍未知，或证据窗口过期/不稳定/无法关联策略 | 保持不可观测和未认证，不做支持/不兼容结论 | 不能把 `probe_state=PASS`、rc0、空 stdout、空数组或工程善意当功能结论 |

## 缺口与假设

### 1. 尚缺的外部证据

1. **本轮官方主站直连的限制**：官方 Gitiles 返回连接超时，Google Code Search RPC 返回 429；AOSP 17 的可访问快照行号需在可直连官方 tag 的环境中复核。它不改变 G2 观察或证据等级，但在正式引用“Android17 r1 精确行号”时应把 [M] 升级为 [A]。本轮未用其他 AOSP 版本或 Android 17 行为说明替代 17 tag。
2. **目标机命令/服务冷热状态**：缺 `command -v`、服务管理器列表的成功/失败、目标名是否可见、稳定 boot 阶段与重复时序。`get-state=device` 和基本 getprop 不足以补齐。
3. **原诊断与退出来源**：归档故意丢弃 raw stderr，只保存字节数与固定类；缺明确的 not found/Permission Denial/SecurityException/avc/EACCES/timeout/output-limit 证据。不能为补证而把秘密/全量输出写入归档。
4. **实际权限与域**：缺目标 shell 进程实际域/策略变体、Shell app/PackageManager 授权/OEM 模块版本及 AVC 审计；UID2000/Enforcing 不是这些证据的替代品。
5. **OEM/对照样机**：缺 `comtek/cmf` 对应 BSP/build manifest、是否拆改 Wi‑Fi/Account/Package/Settings 模块、同 build 或健康 API37 对照，以及可授权的 Android16/17 正例。当前只有一台 API37 工程样机的脱敏观察，不能证明或否证 Android17。
6. **产品适配前提**：即使服务恢复，仍需独立定 OEM 身份键、版本化 parser、逐 operation 原因/退出白名单、认证矩阵与独立 QA；现有 API30–36 认证矩阵为空，API37 写入及真实账号/Wi‑Fi 正例资源也不在现有证据内。[R]

### 2. 明确假设表

| ID | 显式假设 | 当前状态/若证伪的影响 |
|---|---|---|
| A1 | G2 的 transport exited/rc/stdout/stderr bytes/固定类忠实来自冻结 pin ADB 和已授权目标 | [G] 已有归档；不因本审查重跑而升级为独立设备复测 |
| A2 | G2 中 raw stdout/stderr 不落盘是所有结果解释的共同边界；报告中分类不能还原原文 | [G] 成立；任何更强原因判断都缺原文/外部证据 |
| A3 | AOSP tag 表示标准代码路径，不代表目标 OEM 包、服务、policy、分区或运行时行为 | [A/M]/[R]；忽略它会造成假支持/假不兼容 |
| A4 | `get-state=device`、基本 getprop 与 `id/getenforce` 成功不蕴含 boot complete、framework binder 齐备、实际域、permission granted 或 dump 可用 | [A/M]+[G]；目标机稳定性/生命周期仍需单独验证 |
| A5 | stock `cmd`/`dumpsys` 的 rc 语义可以上表形式并存；OEM wrapper 可以改变，未逐 build 验证前稳定 rc 契约是假设 | [M]/[R]；出现 OEM 证据时必须按 build 重定契约，不能套 stock rc |
| A6 | 外部工具/镜像网络限制是本次取证限制；外部临时源码只在临时目录用于行号对照，未改工作区源码 | 本报告实际过程；不将镜像副本当作官方直连结果，已单列 [M] |
| A7 | 不连接样机也可完成裁决：现存 G2 足以阻断可信观测/认证，但不足以定根因或评 API37 兼容性 | [G]/[R]；本结论不依赖任何新的真机假设 |
| A8 | 固定探针的补充设计只能在明确新授权、独立 research profile/证据路径、单操作者/锁、隐私过滤下运行 | [R]/建议；本审查未创建或执行任何 probe 配置、设备命令、证据采集或写入 |

## 最小建议

### 1. 当前即可做出的决策

- 维持正式裁决：冻结 v1 字节与已签范围不变；API37 只可诊断研究，继续不进入 production/certified 候选池，不改空认证矩阵，不写 Wi‑Fi/账号/设备。
- 对故障本身保留 **DEVICE_LOCAL_UNRESOLVED（服务/命令路径不可可信观测）**，把 `SERVICE_UNAVAILABLE_CLUE` 当线索名而非因果断言；禁止用 rc20 自动映射 `COMMAND_MISSING/SERVICE_MISSING/SELINUX_DENIED/PERMISSION_DENIED/TIMEOUT`，禁止用 rc0 空 dump 映射“包/账号/网络不存在”。
- 不把本文新增探针组合当作已授权执行清单。推荐顺序的作用是给 PM/架构师计算最小研究窗口、隐私/权限和停止条件；若没有新窗口，研究到此收口也不缺发布阻断依据。

### 2. 若项目经理/架构师另行批准最小交叉取证，建议顺序

1. **先决策与冻结**：指定唯一操作者、明确新 research profile/证据根（不得写已签 QA/实现文档树）、固定 pin ADB/当前授权 serial/120分钟等既有窗口规则、canonical 锁、唯一 `probe_state` 语义、有效时间与紧急停止条件。先确认是否已有安全健康 API37 对照；若没有，只做本机最小分层，不承诺能定到 OEM/权限/SELinux。
2. **采集前置控制**：仅按已批准 fixed argv 记录 get-state、sdk/release、id -u、getenforce；任一 transport/版本/稳定条件不符则停止，不重授权、不换机、不重试写。建立每条单调时间、超时、output-limit 和退出来源字段；不保存原始 stdout/stderr。
3. **命令层分层**：固定 `command -v cmd/dumpsys/pm/settings`，再跑固定 `cmd -l` 或 `service list`，仅在内存筛选服务名与经架构确认的一个非敏感控制名。先判命令能否启动、ServiceManager 是否可读，再谈具体服务；不落全服务表、不拼 shell 字符串、不调用其它命令。
4. **只重复固定只读目标**：在原六类调用只保留 `cmd wifi help/status`、三个 settings 键、三条固定 pm 候选、单 `dumpsys connectivity` 与唯一 `dumpsys account --checkin`。若前置层已经失败，仍然不要执行 `connect-network` 或任何写入；若服务恢复出现非空，立即按白名单分类/截断，不把正例升格为支持。
5. **只为明确缺口追加授权证据**：若组合仍停在 B/D/OEM 歧义，向架构/PM 申请最小权限/SELinux 诊断（固定 `Permission Denial` 类或经评审的 avc 审计、实际域/模块信息）及同 build/OEM 来源。诊断需单独做隐私与最小化评审；不得擅自使用 root、su、logcat 全量、账号/网络全量 dump、截图、关闭 SELinux、安装包或改权限。
6. **出口与停止**：显式命令缺失→记录 build/打包问题；显式权限/AVC→记录相应受限路径，转 OEM/策略修复设计；服务名稳定缺失→用仍获授权的健康 API37 对照/厂商初始化证据再定“未启动/被移除/被隐藏”；非空稳定格式→交独立 parser/契约/G1/G2 评审；只有超时标志→归超时/性能或阻塞，不归服务不存在；所有未定→终止研究并保持范围外。任一异常编码/NUL/ANSI/未知敏感值、窗口到期、状态漂移或采集超限即丢弃原内容只留计数并停。

### 3. 风险边界

- **数据面**：不读取 SSID stdin，不落 SSID/BSSID/MAC/IP、代理值、serial、账号名/地址、token/OTP、原始 stderr/stdout、截图、完整包表、普通 account dump、Wi‑Fi dump、scan results 或完整 `cmd -l`。`checkin` 也只允许内存类型/计数白名单，异常值丢弃。
- **控制面**：全流程只读；禁止 `cmd wifi connect-network`、apply、开关 Wi‑Fi、scan、连接切换、账号添加/登录/验证、root/提权、策略/permission/module/package 修改、重置、安装、构建、测试、产品 CLI 或 ADB server 重启。固定 pin/授权/canonical 锁和唯一操作者是跨项目设备安全边界，不由本报告放宽。
- **结论面**：rc、空输出、分类字符串、健康对照一次成功都不自动生成 PASS、支持组合或可写授权。任何未来适配仍须新契约/身份与 parser 规则、逐项 G2 与独立 QA；本文只给平台事实、原因歧义与判定力，不改冻结资产。

## 证据索引

- 工作区基线：`git status --porcelain` 开始为空；HEAD `c48299c58f474eff25f66b1bd66ec9d958b2f40b`；与 `ee5e2ae...` 的 diff 为上述 15 份 docs/evidence。
- 归档设备事实：`docs/phase1/g2-readonly-reopened-report.md` L3、L32、L45–54、L60–72；`docs/phase1/evidence/g2-raw-readonly-probe.json` 的 `device/probe_state/wifi/packages/account_checkin/shell_identity/selinux` 字段；`g2-clue-probe.json` 的 `stderr_classification/fallback_packages/parse_results`。
- 正式裁决与固定探针：[R] `正式裁决：AdbFlow 是否将 Android 17/API 37 纳入阶段1范围并适配` §I/§III/§IV/§VI；`架构裁决任务：AdbFlow Android16/17平台与服务可靠性隔离只读审查`。它们约束“API37 仅独立脱敏只读研究、固定探针需评估、不得凭 rc 定因”。
- 官方文档（本轮 HTTP 200）：<https://developer.android.com/about/versions/17>、<https://developer.android.com/about/versions/17/behavior-changes-all>、<https://developer.android.com/guide/topics/manifest/uses-sdk-element#ApiLevels>。
- 官方源码规范位置（tag 路径）：`https://android.googlesource.com/platform/<repo>/+/refs/tags/android-16.0.0_r1/<path>` 与 `.../android-17.0.0_r1/<path>`；关键 repo/path 已在源码事实各节列明。Android16 `frameworks/base` 的第三方可访问快照提交为 `99b01a65cc4c104933788b3143285ab6bae65827`；官方 AOSP17 主站及 Code Search raw RPC 本轮未成功读取，精确 17 行号使用 [M] 标记，未冒充官方直连。
