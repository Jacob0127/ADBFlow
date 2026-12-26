# 阶段 0 官方公开资料核对记录

- 访问日期：2026-12-26（Asia/Shanghai，UTC+08:00），约 19:19–19:31。
- 方式：只访问公开官方 HTTPS 页面；未登录、未提交表单、未读取任何账号、Cookie、令牌或凭据；没有保存整页 HTML。
- 证据性质：下列是页面或 AOSP 源码的离线事实。它们不等于任何 AdbFlow 授权样机上的实测结果。目标机相关项仍为 NOT_RUN。
- 源码读取：Android Gitiles 官方 AOSP 标签页以 ?format=TEXT 公开读取后仅在内存解码，记录文件、标签、行号和事实摘要。没有复制完整源码进报告。

## 1. ADB 官方文档

- 标题：Android Debug Bridge (adb) | Android Studio | Android Developers
- URL：https://developer.android.com/tools/adb
- HTTP 状态：200。
- 章节/事实：
  - “Query devices”：adb devices -l 列出 Serial、State 和 Description；device 只表示已连到 adb server，不表示 Android 系统已完全启动。
  - 同章“Connect to a device over Wi-Fi”：提示 ADB 连接丢失时先确认主机与设备仍处在同一无线网络。由此推导“切换 Wi-Fi 可能改变或切断承载 ADB-over-Wi-Fi 的传输”是工程推论，不是页面逐字结论。
  - “Direct an adb command to a specific device”：用 -s serial_number 指定目标；文档另说可用 $ANDROID_SERIAL，且 -s 覆盖环境变量。AdbFlow 因确定性、审计与防暗覆盖而不采用该环境变量。
  - “Issue shell commands”：单条命令语法为 adb [-d|-e|-s serial_number] shell shell_command，也支持交互 shell；文档提醒 Platform Tools 23+ 的参数解释与 ssh 类似。文档没有把 shell 通道描述为对远端进程 argv 的秘密隔离。
  - “Call package manager (pm)”：pm list packages [options] filter 可查询已安装包，文档列有选项。此页没有把 cmd wifi 或 cmd account 定义成跨 OEM 稳定契约。

## 2. Wi-Fi Shell：AOSP 官方源码

### Android 10 / API 29

- 文件：frameworks/opt/net/wifi/service/java/com/android/server/wifi/WifiShellCommand.java
- 标签 URL：https://android.googlesource.com/platform/frameworks/opt/net/wifi/+/refs/tags/android-10.0.0_r1/service/java/com/android/server/wifi/WifiShellCommand.java
- 状态：200（标签源码存在）。
- 行号事实：L59–61 每个 wifi 命令先 checkRootPermission()；L217–223 非 UID 0 抛 SecurityException；L227–255 的 help 列表未见 connect-network / add-network。
- 推论：API 29 不应作为首版可用基线；即使个别 OEM/工程版本不同，也需独立授权样机证据，当前默认列 UNSUPPORTED_SCOPE。

### Android 11 / API 30

- 文件与 URL：https://android.googlesource.com/platform/frameworks/opt/net/wifi/+/refs/tags/android-11.0.0_r1/service/java/com/android/server/wifi/WifiShellCommand.java
- 状态：200。
- 行号事实：
  - L82–100 的 NON_PRIVILEGED_COMMANDS 包含 add-network、connect-network；L143–149 仅对不在该名单的命令执行 root UID 检查。
  - L418–439 的 connect-network 构造 WifiConfiguration、调用 WifiService.connect，并打印“Connection initiated”或“Connection failed”；wait 约 500 ms。
  - L966–976 帮助声明 connect-network <ssid> open|owe|wpa2|wpa3 [<passphrase>] 并加入已保存网络；open/owe 无口令，wpa2/wpa3 有口令。
  - L691–708 的 buildWifiConfiguration 对 wpa2/wpa3 调用 getNextArgRequired() 取得口令并放入配置。
- 权限相关源码：
  - 同标签 packages/Shell/AndroidManifest.xml，https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-11.0.0_r1/packages/Shell/AndroidManifest.xml ：L156 声明 android.permission.NETWORK_SETTINGS。
  - 同标签 WifiServiceImpl.java：L610–615 的 isPrivileged 包括 NETWORK_SETTINGS；L4114–4125 的 connect 在非 privileged 时拒绝。
- 解读：AOSP 设计意图是让 shell 身份的使用受服务权限约束；仍必须实测设备上的 shell UID、SELinux、权限与 OEM 是否保留该入口。不得执行 adb root 规避。

### Android 12、16 对照

- Android 12 / API 31：https://android.googlesource.com/platform/packages/modules/Wifi/+/refs/tags/android-12.0.0_r1/service/java/com/android/server/wifi/WifiShellCommand.java （状态 200）。检查到 L117–118 add-network/connect-network 及相应帮助/实现。
- Android 16 / API 36：https://android.googlesource.com/platform/packages/modules/Wifi/+/refs/tags/android-16.0.0_r1/service/java/com/android/server/wifi/WifiShellCommand.java （状态 200）。L155–180 非特权名单变化；L1062–1080 connect；L2354–2424 构建配置。
- Android 16 事实：帮助 L2917–2929 仍写成 connect-network <ssid> open|owe|wpa2|wpa3|wep [<passphrase>]；L2361–2366 对 wpa3/wpa2 仍用 getNextArgRequired() 读取口令。对这三个版本的检查未见 System.in、BufferedReader 或 readLine 式口令读取路径。
- 版本差异：Android 16 帮助增加 wep、不同选项和额外状态/feature 命令。AdbFlow 不把 WEP、DPP、OWE、WPA3 transition 等因选项存在就自动纳入首版。
- 适用限制：只对照了公开 AOSP 10/11/12/16 的代表性标签，没有证明每个 API 小版本、Mainline Wi-Fi 更新或 OEM 行为相同。

## 3. Google / AccountManager 官方资料

### 添加入口与账号枚举

- Android Settings.ACTION_ADD_ACCOUNT API reference：https://developer.android.com/reference/android/provider/Settings#ACTION_ADD_ACCOUNT
  - 页面标题：Settings | API reference | Android Developers；状态 200。
  - 事实：常量用于显示添加账号页面；文档明确“在一些情况下可能不存在匹配 Activity”，并说明可选账号类型可能受 authorities 等限制。由此不能把某个 OEM 的 Google 添加 Activity、私有组件名或 UI 路径当契约。
- AccountManager API reference：https://developer.android.com/reference/android/accounts/AccountManager
  - 标题：AccountManager | API reference | Android Developers；状态 200。
  - 事实：应用可用 getAccountsByType(String) / getAccountsByTypeAndFeatures 列出某一 authenticator 类型的账号；账号类型与 feature 是 authenticator 特定字符串。返回的 Account 名称是可识别标识，不应输出。
  - 文档讨论 GET_ACCOUNTS、GET_ACCOUNTS_PRIVILEGED 与 API 26+ 可见性条件。普通 shell 不是调用该应用 API 的证明；不能据此直接承诺 adb shell 可安全枚举。AdbFlow 不请求签名级权限、不换包冒充调用方。

### Google Play services / Play Store

- “Set up Google Play services”：https://developers.google.com/android/guides/setup ，状态 200。
  - 页面要求用 isGooglePlayServicesAvailable() 判断设备是否装有 Google Play services；无 Play Store 的设备没有它；测试需兼容的 Android 7.0+ 且安装 Play Store 的设备/相应模拟器。
  - 页面说明 Android 7.0+ 上 GMS 通过 Play Store 自动更新。因此 GMS 缺失/不可更新是外部前置，不能安装、清数据或改包来“修复”。
- “Overview of Google Play services”：https://developers.google.com/android/guides/overview ，状态 200。
- 候选包标识（工程假设，待授权真机验证）：com.google.android.gms（GMS Core）、com.google.android.gsf（Google Services Framework）、com.android.vending（Play Store）。官方 Setup 页面约束的是 Google Play services/Play Store 的能力与来源，没有把这三个字符串及版本格式写成跨 OEM 的公开 CLI 契约。缺失、别名或版本不可见时返回 BLOCKED。

### 仅类型/数量的只读候选

- AOSP AccountManagerService.java（Android 16 标签）：https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-16.0.0_r1/services/core/java/com/android/server/accounts/AccountManagerService.java ，状态 200。
  - L5608–5617：dump 参数出现 --checkin 或 -c 时进入 checkin 分支。
  - L5623–5637：普通 dump 会输出 Accounts 数量及每个 account.toString()；不得调用或落盘这种普通输出。checkin 分支说明只导出账号类型与各类型数量。
- AOSP AccountsDb.java（同标签）：https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-16.0.0_r1/services/core/java/com/android/server/accounts/AccountsDb.java ，状态 200，L786–800：dumpDeAccountsTable 查询 type/count，只打印 type,count。
- Android 11 的 AccountManagerService.java 同标签路径也显示相同 checkin 分支与类型/数量 dump（L5211–5218、L5222–5225）。它是标准 ADB shell 可验证候选，仍需授权设备核对 dump 权限、用户范围、输出格式、Google authenticator 类型是否确为 com.google，以及 OEM 是否移除/改变 --checkin。当前未在目标机运行。

## 4. 事实与推论分界

- 事实：上文页面/源码的入口、行号与限制。
- 设计推论：Android 11 是 AOSP 技术候选下限；OEM/API 能否使用、权限和验证是否稳定必须靠后续真机证据。
- 安全推论：AOSP 当前使用位置参数读取口令，所以“宿主隐藏输入”不会自动变成远端无 argv 方案；远端 shell/子进程、回显、日志与崩溃的残余须端到端验证。
- 范围推论：没有授权名单、隔离 AP、专用测试账号与人工窗口时，不能签收任何支持组合或进行真实验收。
