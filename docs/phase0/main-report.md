# AdbFlow 阶段 0：只读可行性、威胁模型与最小契约

- 版本：1.0（阶段 0 设计基线，待负责人决策后锁定）
- 日期：2026-12-26（Asia/Shanghai）
- 隔离基线：main ae1a4a30d1c886d9e677f539ace6fee41b174d05；分支 Xiaowei/adbflow-phase0
- 范围：只读盘点、公开官方资料核对、威胁建模、最小 CLI/JSON 契约、阶段 1 建议；没有生产代码、依赖安装、真实账号登录或目标机变更。
- 证据入口：[本机只读盘点](evidence/local-readonly-inventory.txt)、[adbtool 边界清点](evidence/adbtool-boundary-inventory.txt)、[官方资料核对](evidence/official-sources.md)。

## 1. 结论先行

1. **本机有 ADB，但本项目没有获准操作的目标机。** 2026-12-26 19:18:57 +08:00 的 adb devices -l 以退出码 0 返回一台 state=device 的设备，可见 product:CMF、model:comtek_premium、device:rk_pad_premium、transport_id:1092；serial 已掩码。任务、仓库和环境没有授权 serial，所以可见不等于授权，授权样机数为 0，**零目标机查询，所有依赖真机的能力均未实测**。adb devices -l 不给出 Android 版本或 OEM，不能从型号猜定。
2. **自动提交 WPA2/WPA3 口令目前没有通过安全门的方案。** 所查 AOSP 11、12、16 的 cmd wifi connect-network 把口令作为远端位置参数读取。主机隐藏 TTY 或管道可减少 Windows 子进程 argv 暴露，却不能消除远端 shell/cmd 进程参数，亦不能证明日志、崩溃或 OEM 回显干净。把“隐藏输入已安全”当成全链路结论不成立。阶段 1 推荐保留开放网络自动连接，以及 WPA2/WPA3 的口令由本人在手机系统界面输入、AdbFlow 只读验证；若坚持自动提交，必须先给出可验证的无秘密 argv 方案，或由负责人正式接受有明文记录的残余风险并修订 QA 红线。
3. **采用 QA 的五个产品状态作为唯一退出码族：PASS/0、MANUAL_REQUIRED/10、BLOCKED/20、FAIL/30、NOT_RUN/40。** 任务要求的 OUTCOME_UNKNOWN 保留为独立原因码，归 BLOCKED/20；它表示写操作可能已生效但无法判定，绝不归 PASS，也不能盲目重发。旧的 0/2/3/4/5/6/7 只作未冻结草案的兼容映射，不再双码输出。
4. **候选支持范围从 Android 11/API 30 起，不把 AOSP 入口等同已支持。** AOSP 的 Wi-Fi Shell 源码给出 API 30+ 的非特权入口线索，但 OEM、Mainline 模块、权限、状态字段和 WPA3 能力均待授权样机证实。首版基线是本地 USB ADB；无线 ADB、自动切换当前其他网络、开启 Wi-Fi/关闭飞行模式、忘记网络均不属首版自动行为。
5. **Google 只做人工引导和有限的只读注册确认。** 默认由工具给静态步骤、本人在手机操作、再运行只读检测；不接密码、OTP、通行密钥、恢复码、Cookie 或 token，不截图/录屏。候选 adb shell dumpsys account --checkin 从公开 AOSP 源码看只输出类型和数量，但仍须授权样机验证。账号存在只证明该账号类型已注册，不证明 Play、Chrome、同步或认证完全可用。风控信号由本人明确报告，工具不识别秘密页面内容。
6. **AdbFlow 是独立核心与唯一真相源。** adbtool 当前职责是 SSH/ADB 转发与服务运维。未来薄入口只应在用户明确选中设备后调用 AdbFlow 的公开 API/版本化 JSON；不读 AdbFlow 内部配置或数据库、不复制 Wi-Fi/Google 状态机、不成为首版依赖，也不扩为通用 RPA。
7. **阶段 1 基线估算为工程 4.5–5.5 人日 + 独立 QA 2.5–3.5 人日，共 7–9 人日。** 这是收窄后的“开放自动 + 受保护网络人工 + Google 人工引导/有限确认”基线，不含更大 OEM 矩阵、无线 ADB 或重新设计安全口令通道。真实样机、隔离 AP、专用测试账号和人工窗口仍未落实；没有这些资源不能签收支持能力。

## 2. 范围、方法与边界

实际本机命令限于主机发现与只读清单：Get-Command adb、adb version、adb devices -l。没有带 -s 或 ANDROID_SERIAL 的命令，没有 adb kill-server/start-server/connect、shell、root、input/keyevent、am start、settings、svc、pm grant/revoke、cmd wifi connect/toggle、截图或录屏。未运行任何解锁、唤醒、登录或输入账号动作。没有读取 accounts.db、auth token、Cookie、keystore、shared_prefs、浏览器数据或任何个人凭据。没有创建含秘密的临时文件。

源码/仓库读取限于 AdbFlow 初始 README/.gitignore、git 状态与分支、D:/ideaCode/adbtool 的 README 和边界必需的入口符号/行号，以及协调者指定的阶段 0 QA 方案。未访问 TimePrice 仓库或凭据；没有把旧项目或旧设备证据当本项目证据。未安装依赖、未构建 adbtool、未运行其测试，未修改生产代码。

在线研究只读公开官方 HTTPS 文档与 AOSP 标签源码，没有登录或提交表单。2026-12-26 访问的 ADB、Android Settings、AccountManager、Google Play services 与 AOSP 页面均记录在官方证据中。公开资料事实、工程推论和本机实测在矩阵中分栏。

证据最少化：serial 在写入前替换为 [REDACTED_SERIAL]；个人机器名不写入；未采集 SSID、BSSID、MAC、IP、账号名或任何 Wi-Fi/Google 秘密。全文所谓“已实测”若未明确标注授权真机证据，只指主机 ADB 版本/可见清单或公开资料核对，不能当设备能力实测。

## 3. 真机盘点与授权门

### 3.1 实际可见事实

| 项目 | 脱敏结果 | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| 主机 ADB | adb.exe，C:/Program Files/Adb/platform-tools/adb.exe；ADB 1.0.41 / 37.0.3-16887417；Windows 10.0.19045；退出码 0 | 主机有可用 ADB、版本明确 | 目标设备 Android/OEM 或权限 |
| 可见设备 | serial=[REDACTED_SERIAL]；state=device；product=CMF；model=comtek_premium；device=rk_pad_premium；transport_id=1092 | adb server 当时把该 transport 标为 device | 它是授权样机、Android/API、OEM、GMS、Wi-Fi 能力或非 TimePrice 归属 |
| 授权名单 | 任务、仓库、环境均未给出 | 没有可按授权继续的 serial | 不能推定在线、常用或像测试机的设备已获准 |
| 目标机探测 | 没有运行 | **零目标机查询** | 依赖真机的能力全部未实测/NOT_RUN |

transport_id 是本次 adb server 的瞬时编号，不用于持久身份或锁。可见 serial 也未在正文、证据或日志披露；若后续授权核对确需原始值，应只在负责人控制的本地授权记录中使用并在输出中脱敏。

### 3.2 解除授权阻塞所需的最少信息

负责人应提供一份可审计的最小授权记录，至少包含：

- 1–2 个 AdbFlow 专用个人可控测试设备的精确 serial；任务当前只允许这个数量范围。
- 每个 serial 的稳定本地别名、已知或由负责人提供型号/OEM/Android/API；也可授权阶段 1 对目标机只读采集这些字段，但当前阶段 0 不执行。
- 授权用途与允许动作：只读预检、开放网络连接、人工在环 Google 验证、受保护网络人工输入后的只读验证等，逐项写明；授权有效期/窗口、联系人与证据访问范围。
- 明确声明这些设备不涉及 TimePrice/暂停项目；归属不明者保持“归属未确认、未做目标查询”。
- 人工准备的隔离实验 AP：开放且无强制门户、独立 WPA2-Personal、独立 WPA3-SAE；批准频段、可控网关/探针和关联见证方式。真实一次性口令只由本人在安全输入/手机界面提供。
- 至少一台授权 GMS 样机、一个合规专用测试账号及本人操作窗口；若只测受限范围，不授权个人/生产账号。密码、OTP、恢复码、Cookie 不发给机器人或写入报告。
- 手机解锁、USB 调试授权、系统提示和 Google 验证由本人完成；测试后可保留/人工清理的约定。工具不自动解锁、root、清数据、移除账号或关闭安全功能。

授权记录不是密码库。它只保存授权元数据，并且位于当前用户 ACL 受限的本地状态目录；请求 serial 必须与未过期记录精确匹配。记录缺失、到期、未知或归属可疑时，在任何目标机命令前停止为 BLOCKED/20 DEVICE_UNAUTHORIZED 或 AUTHORIZATION_EXPIRED，不猜目标。

## 4. ADB / adbtool 边界

### 4.1 清点结论

adbtool 在 main e589513e66958a6a396cb7ceebe7f93f113f8016 上是干净的 ADB Team 转发工具：Windows 客户端经 SSH 把服务器端 ADB 访问引到本机设备，Linux 服务分配端口。README 把它分为成员客户端、管理员端、转发服务、后台脚本、ADB 命令助手、配置和更新器。它不是 AdbFlow 所需的设备准备工作流 API。

| adbtool 位置 | 边界事实 | AdbFlow 处置 |
|---|---|---|
| team_client.py:MainWindow（L564） | 普通成员客户端界面；L2184–2209 查本机设备摘要，L2270–2346 显示端口租约并发起转发操作 | 未来用户明确选中一个 serial 后的可选 UI 调用点；不能把现有租约表自动当授权或目标 |
| team_link.py:devices（L654–678） | 直接连 127.0.0.1:5037；必要时 L665 运行 adb start-server | 不复用；AdbFlow 不借内部私有实现，不隐式启动/重启 adb server |
| ai_adb.py:main（L300–366） | 透传 adb 参数到 ssh 隧道端口，L364 调 subprocess.call | 不是稳定库接口；AdbFlow 不包装它、不执行任意透传命令 |
| README L136–153 的配置/日志/凭据 | adbtool 自有客户端数据与 DPAPI/哈希边界 | AdbFlow 完全不读；手工共享非法/秘密没有任何接口 |
| 管理员、服务器与更新器 | 运维职责 | 不纳入薄入口或 AdbFlow 核心 |

adbtool 当前显示的是经 SSH 转发的租约设备；AdbFlow 首版基线是主机本地 USB ADB。未来若希望“把 adbtool 选中设备交给 AdbFlow”，必须先发布一个独立、明确、经授权的 transport descriptor/端点契约，并验证它不会触碰未授权设备。不能用端口号、Worker.serial 逗号拼接文本或内部 lease 对象直接代替精确 serial。

### 4.2 后续薄入口的可执行原则

- AdbFlow 独立发行并按需启动；首版、阶段 1 和核心测试都不依赖 adbtool。
- 未来入口位于 adbtool 客户端用户显式动作处，作为默认关闭的 opt-in。它由用户选择一个精确 serial，再调用 AdbFlow 的公开入口/版本化 JSON；如果本地 USB 传输不可用，明确提示不支持，不偷偷创建隧道或切换 transport。
- AdbFlow 拥有状态机、验证、错误码、锁、脱敏和账号/网络真相；adbtool 只把状态映射成提示/导航，不再判断“已连/已登录”。不得从 adbtool 配置/数据库读取或回填 AdbFlow 状态。
- 接口必须带 schema_version，并有兼容测试；adbtool 只消费发布版本，不解析日志或 UI 文本。
- 不吸收 adbtool 的 SSH、转发运维或通用命令执行面，不扩成通用 RPA；Google 输入/2FA/风控仍由人工。

## 5. 支持与限制矩阵

### 5.1 Wi-Fi：四类证据分栏

下表“官方离线事实”来自 AOSP 页面/源码，不是 AdbFlow 实测；AOSP 的入口存在与 Shell 所需权限设计仅说明技术上可能。只有后续授权样机 × 冻结候选的真实证据才能把某个组合标为已支持。

| 能力/分支 | 已实测证据（AdbFlow 授权样机） | 官方资料离线事实 | 待授权样机验证 | 首版结论/人工边界 |
|---|---|---|---|---|
| 主机 ADB 发现/版本 | 本机 ADB 37.0.3；adb devices -l 返回一台 device | ADB 文档定义 devices -l 的 Serial/State/Description | 目标机 transport 与授权状态 | 主机能力可用；不授权目标 |
| Android 10/API 29 cmd wifi | 无；零目标查询 | AOSP 10 L59–61 要求 root，help 未见 connect-network | 即便有 OEM 差异也须专项 | 默认 BLOCKED/UNSUPPORTED_SCOPE，不作为基线 |
| Android 11/API 30 cmd wifi connect-network | 无；零目标查询 | AOSP 11 L82–100 列非特权命令；Shell manifest L156 声明 NETWORK_SETTINGS；WifiService L610–615 检查 privileged | shell UID/SELinux、help、权限、输出、OEM 保留 | 技术候选下限；仅授权实测 PASS 后才宣称支持 |
| Android 12/API 31、16/API 36 对照 | 无；零目标查询 | 两个公开标签都有 connect-network；A16 选项/类型扩展 | 每个实际宣称 API/OEM 单独核对 | 不按版本号自动外推；不支持选项不得静默降级 |
| 开放网络（无门户） | 无 | AOSP 11/12/16 源码有 open 参数，开放分支不需要口令 | 一次成功实证、幂等、重复保存计数、权限/脱敏 | 安全基线可自动；默认 dry-run，显式 apply 才变更 |
| WPA2-Personal | 无 | AOSP 11/12/16 有 wpa2 分支；buildWifiConfiguration 用 getNextArgRequired() 取口令 | 真实关联/错口令/重复保存；安全传递链 | 技术入口存在；自动口令提交被凭据门禁阻塞，默认人工输入后只读验证 |
| WPA3-Personal（SAE） | 无 | AOSP 11/12/16 有 wpa3 分支，同样读位置参数口令 | 硬件/驱动/AP/权限与 WPA2 分开验证 | 同上；WPA2 PASS 不推出 WPA3，SAE 口令长度/格式由真实预检给出 |
| 已连目标且路径可用 | 无 | AOSP 帮助称 connect 会加入保存网络；不是幂等保证 | 二次调用零写、无新保存/关联事件 | AdbFlow 自己强制先只读判定；目标满足时 PASS/0 ALREADY_SATISFIED、changed=false |
| WPA2/WPA3 过渡、企业 EAP、隐藏、门户等 | 无 | AOSP 部分版本有扩展选项，但不保证 STA/连接入口与 OEM 语义 | 仅专项获批后 | 首版 BLOCKED/UNSUPPORTED_SCOPE；门户/条款/支付只能人工；隐藏 SSID/企业不由工具猜 |
| 连接后验证/互联分层 | 无 | AOSP connect 只表示 initiated，且 500 ms 等待；帮助不是状态保证 | 关联字段、IP、探针、脱敏、状态稳定性 | 命令退出 0 或“Connection initiated”不是成功；独立只读确认目标关联、IP、可选实验网探针 |

### 5.2 只读探针候选与最小字段规则

以下只是阶段 1 在授权和每设备锁之后可考虑的探针，当前均未对目标执行。每个探针有单次与总超时、输出上限；解析器白名单只读取必要字段，其他字节不写日志、证据或临时文件。

| 目的 | 候选 | 读/写性与最小化规则 |
|---|---|---|
| 主机枚举 | adb devices -l（主机级，不加 -s） | 只读；输出仅保留 state、经掩码 serial/alias、product/model/device、瞬时 transport_id；不把可见当授权 |
| 身份/OS/OEM/API | 精确 serial 下的只读 id -u、getprop ro.build.version.sdk/release、ro.product.manufacturer/brand/model/device 等 | 只读；在锁和授权记录之后；只取白名单字段，与授权记录核对；不读 serial 以外隐私属性或整份持久属性 |
| Wi-Fi Shell 入口/权限线索 | cmd wifi help；版本支持时只读 feature/status；过滤后的 shell 包/feature 查询 | help/feature 只读；status 可能含 SSID/BSSID/MAC/IP，只在内存逐行取当前开关、当前 SSID 指纹、必要 IP 存在性，BSSID/MAC/其他网络立即丢弃且不落盘 |
| Shell 权限 | shell 的 UID/SELinux 与包权限静态线索，或正式支持命令的实际只读返回 | 不调用 adb root、不 pm grant、不换包；权限不足是 BLOCKED/PERMISSION_DENIED，不改策略 |
| 已保存网络是否重复 | 候选只在设备端匹配目标网络并返回匹配计数/不透明 network ref | 不调用原样 dumpsys wifi、scan results 或全量 list-networks 落盘；SSID 不进入报告/证据；若无法在不泄露其他网络上可靠计数则 VERIFY_UNAVAILABLE，不猜 |
| GMS 包/版本 | pm list packages 精确匹配候选 ID；dumpsys package 仅取指定包的 versionName/versionCode | 只读；不全量 dumpsys；包不在返回对应 BLOCKED；只表示安装，不表示可用/已登录 |
| Google 账号注册 | 候选 dumpsys account --checkin，见 5.3 | 只取目标用户、候选 Google 类型的计数；普通 dumpsys account 含账号名，禁止 |

Wi-Fi 当前网络验证不依赖公共互联网。状态分三层：associated_target（确认已关联目标 SSID/网络身份）、has_usable_ip（有可用 IP/路由）、reachability（受控实验网探针/验证结果；公共互联网可达性另报且不可替代前两层）。PASS 的连接谓词至少要 associated_target 且 has_usable_ip，并在短稳定窗口保持；reachability 不被伪装成关联成功。独立 QA 正例还要取得实验网关/探针与 AP/现场见证，不能只信 AdbFlow 自报。

### 5.3 Google：官方入口、只读事实与人工接管

| 能力/问题 | 已实测证据 | 官方事实/候选 | 待授权验证 | 结论 |
|---|---|---|---|---|
| 人工添加账号官方入口 | 无真实账号操作 | Settings.ACTION_ADD_ACCOUNT 明确是系统添加入口，但匹配 Activity 与可选类型因环境而异 | 各宣称 OEM/API 是否存在且可到人工选择页 | 基线只给静态人工指引；不依赖私有 Activity/OCR/点击；可选公开入口稍后专项评审 |
| GMS/GSF/Play Store 包 | 无 | Google Setup 说明 GMS 来自带 Play Store 的设备并自动更新；候选包 ID 为工程约定 | 实际 ID、版本、enabled、GMS 可用性 | 包/version 只读候选；缺失 BLOCKED；不安装/清数据/假装 GMS 可用等于账号可用 |
| Google 账号存在检测 | 无 | AccountManager API 返回含名称的 Account，普通 shell 调用权限未证；AOSP checkin dump 只输出 type,count | dump 权限、多用户范围、OEM 兼容、Google 类型串 | 仅授权后验证 checkin 候选；失败则 VERIFY_UNAVAILABLE；绝不输出账号名/token |
| 已注册与可用性 | 无 | 类型/数量只能证明注册条目存在 | 专用账号人工完成、只读计数增量、独立人工确认 | PASS 只覆盖“专用账号已注册+本人确认完成”；不宣称 Play/Chrome/同步全部可用 |
| 2FA/短信/验证码/通行密钥/恢复 | 永远不由自动化处理 | 属认证/恢复流程 | 仅人工 | 本人自填；工具不接收/读取/截取，不存恢复材料 |
| CAPTCHA/设备确认/风控/条款 | 无自动信号；不截图/OCR | 页面内容和政策会变化，官方无稳定机器信号 | 只能本人报告异常及受控假夹具 | 本人报告风险 → BLOCKED/20 GOOGLE_RISK_CONTROL，零重试零绕过 |

人工接管点固定为：开始添加与选择 Google；输入测试账号标识/密码；短信、OTP、2FA、通行密钥、恢复；CAPTCHA、设备确认、异常活动/风控、条款与政策同意；OEM 的 Play Protect/同步提示；成功确认、错误账号、认证拒绝、取消、网络/GMS 失败。进入任何秘密/挑战界面后自动化只给静态指引并停住；只有本人明确报告完成后，AdbFlow 才运行只读确认。OEM 提示由本人按正常流程处理，工具不替其同意或绕过。

AOSP 普通 dumpsys account 的代码直接打印 account.toString()，因此不能用“事后正则删邮箱”来接受它。候选 --checkin 分支在产生端即只输出 type,count，是更符合最小采集的接口；仍不把第三方/其他账号类型列表落盘，只保留命中的目标类型计数并输出布尔/计数，不输出账号名称。

## 6. 独立 QA 方案逐项评审与落实

评审对象是协调者提供的 workflow-qa-eng 阶段 0 方案 v0.1（2026-12-26）。它是设计，不是验收通过报告。以下六项均有采纳或调整。

### 6.1 五状态、退出码、原因码与 JSON 一致性

**采纳** 0/10/20/30/40 五码与五状态一一对应，作为唯一 v1 退出码；机器 JSON 的 state 就是该工作流状态，ok 仅在 PASS 时为 true，reason_code 独立于数字退出码，二者不得矛盾。

**调整** 增加任务要求的 OUTCOME_UNKNOWN：它是 BLOCKED/20 下的原因码，不是第六个状态。写请求可能已发出但回执丢失/超时/断连后先停止；只有传输尚可用时才允许有界只读核对。仍无法判别就返回 BLOCKED/20、OK=false、changed=null、verified=null、reason_code=OUTCOME_UNKNOWN、next=read-only-check，不自动重放写请求。确定拒绝/未达到成功谓词才 FAIL；只读查询超时且没有写操作可确定未改变时可用 FAIL/OPERATION_TIMEOUT 或 BLOCKED/VERIFY_UNAVAILABLE，按原因码定义区分。

**兼容** 初始任务把 0/2/3/4/5/6/7 作为“如”的示例，并未形成已实现协议。v1 不双码输出；若早期原型有旧的 ok/phase 字段，适配层按 reason 归并：成功/NOOP→0，干跑/无效/取消→40，手工暂停→10，外部不可用/锁/未知/风控→20，确定拒绝/错/超时或内部错→30。未知不可硬塞成失败或成功。

退出映射、原因码表和 envelope 见 7、8 节；QA 的 PASS 产品与 QA 判定之分也保留：负例的安全拒绝可以是 QA PASS，但产品 state 仍是 FAIL 或 BLOCKED，不能把两者混写。

### 6.2 Wi-Fi 口令安全传递

**暂不采纳“仅凭隐藏 TTY/管道即可自动提交口令”**。候选评估如下：

| 候选 | 宿主 Windows argv/env | 远端 shell/cmd argv | 其他残余 | 评审处置 |
|---|---|---|---|---|
| adb -s S shell cmd wifi ... password | 口令直接进入 adb 子进程 argv | 口令进入远端 shell 命令及 cmd 参数 | 日志、崩溃、历史/OEM 回显 | 直接拒绝 |
| TTY 隐藏输入后在宿主内存拼命令给 adb | 可避免普通回显；若仍把口令作 shell 参数则不行 | 仍进入远端位置参数 | Python 字符串不可保证清零；崩溃/页转储 | 不作为安全方案；只可作普通 UX，被凭据门禁挡 |
| 把脚本经 stdin/管道送 adb shell 或 exec-in | 可不进 Windows adb argv，非交互需不分配会回显的终端 | shell 展开后仍以 argv 启动 cmd，口令仍见远端进程参数 | 管道缓冲、远端内存、错误输出/OEM 日志 | 局部降险，仍不通过“全链路无 argv”门禁，须授权真机证明并获风险决策 |
| Python 直连 ADB 协议代替 adb 子进程 | 可避开 Windows 子进程 argv | 不解 AOSP cmd wifi 的 getNextArgRequired()，远端仍在 | 自研协议/认证/版本风险 | 暂不采纳；不解决核心残余 |
| OEM 专有 stdin/helper/设备端守护 | 未知 | 若在设备进程内直接调用有权限 API，理论上可避 cmd argv | 安装/签名/权限/系统变更、管道/内存/日志仍需证；零售设备难获 NETWORK_SETTINGS | 暂不采纳为通用方案；仅可作为另行立项、授权专项 |
| 本人在手机系统界面输入，AdbFlow 不接收口令 | 无口令 | 无 AdbFlow 发出的口令 argv | Android/本人 UI 自身处理；工具只看非秘密状态 | **推荐首版安全基线** |

**落实** 阶段 1 的默认自动 apply 只为无口令开放网络。WPA2/WPA3 的 apply 若调用所查标准路径，要在读取口令前返回 BLOCKED/20 CREDENTIAL_CHANNEL_UNAVAILABLE，并给人工在系统设置输入的安全指引；人工完成后用只读命令验证。任何 --password、位置参数、环境变量、JSON/任务消息中的口令一律拒绝，且拒绝消息不重复输入。隐藏 TTY/safe stdin 虽用于一般秘密输入的接口边界，但不能被宣传为已经消除 ADB 远端 argv。若负责人坚持自动 WPA2/WPA3，必须在编码前给出新的可验证设计或正式记录接受残余风险并改 QA 门禁。

### 6.3 支持范围、无线 ADB 与人工边界

**采纳** “只对实际 PASS 的冻结组合宣称支持”、API/OEM 分层抽样、USB 为基线、过渡/隐藏/企业/门户/无线 ADB 默认范围外、人工处理 CAPTCHA/2FA/条款等。

**调整** QA 方案提出三台、至少三 OEM 家族作为发布最低抽样；本任务只允许负责人明确授权 1–2 台常用测试机，且当前实际为 0。阶段 0/1 先按至多两台授权样机验证真实性和门槛；对外只宣称这些被证实组合，单台不足以外推。若项目经理希望采用三台基线，须由负责人另行扩授权并更新任务边界，不能用在线设备补足数量，也不能把假 adb 当 OEM/API 真机覆盖。候选代码范围建议 Android 11–16，对实际可测的层保持 NOT_RUN/不宣称支持，不承诺覆盖所有层。

无线 ADB 若承载 WiFi 切换会在网络改变时丢失连接；官方 ADB 文档要求主机/设备在同一网络，这是风险依据。首版不把无线 ADB 纳入普通基线；若未来声明支持，必须先有传输恢复/不确定结果专项和授权测试，不自动 adb reconnect。

自动行为收窄：已经连着其他网络、Wi-Fi 关闭、飞行模式、VPN/代理/私有 DNS 冲突时不自动切网、开关 Wi-Fi、禁代理、删其他网络或 forget。返回 BLOCKED 的 STATE_CONFLICT/WIFI_DISABLED 等，提示人工处理。门户/条款/支付只能人工；开放网络无门户才是自动正例。

### 6.4 serial、canonical 锁、崩溃恢复、幂等与切换副作用

**采纳并细化**：请求必须带一个显式精确 serial；缺失、重复/多值、空串、非法控制字符是 NOT_RUN/40 INVALID_REQUEST，零目标调用；语法有效但不在未过期授权记录、归属不明/TimePrice 排除或 ADB unauthorized 是 BLOCKED/20 DEVICE_UNAUTHORIZED，零目标变更。绝不使用 -d/-e/-a、自动选唯一设备、从 ANDROID_SERIAL 暗覆盖或扫描局域网猜设备。

锁身份取授权记录中的规范设备身份：命名空间 + transport_kind（首版本地 USB）+ exact serial 的 UTF-8 字节表示，经域分隔 SHA-256 映射为文件名；不取 model/product/transport_id，不 trim/大小写折叠/Unicode 归一化 serial。应用层互斥保护同进程线程，OS 持有 ACL 受限本地状态目录中的独占文件锁保护跨进程；进程崩溃由内核自动释放，锁文件本身可保留，内容/旧 PID 从不决定所有权，也不盲删“陈旧 PID”。同设备争用默认 BLOCKED/20 DEVICE_LOCKED，可选有界等待；不同 canonical 身份可并行。锁在首个目标 serial 操作/预检前取得，授权记录本地核验与参数校验可在锁前。另一工具绕过 AdbFlow 直接操作 ADB 的风险不在锁保证内，须在界面说明受控设备上不要并发外部调试。

预检在锁内核对精确 serial、ADB state、显式 transport、预期 model/product/制造商/API；身份不符 BLOCKED，不能换设备。锁定与核验不把瞬时 transport_id 作为稳定身份。切换副作用按 6.3 默认不自动处理；用户取消不后台继续。幂等和崩溃/断电夹具是合并硬门槛，不能以“删除旧锁文件”通过。

### 6.5 Google 只读检测、暂停、风控、无凭据字段与无截图

**采纳** 不自动输入/读取认证秘密、不存 token/Cookie/恢复码、2FA/风控不绕过、人工等待不计操作超时、默认零截图/录屏。**调整** “自动打开添加入口”不是当前可承诺基线：没有授权样机证据，且官方 ACTION_ADD_ACCOUNT 明示匹配 Activity 可能不存在；首版 guide 是静态人工引导，不运行 am start/UI 点击。以后若把公开系统入口作为可选 opt-in，需按 OEM/API 专项验证，仍只到人工选择页，不碰秘密界面。

风控/CAPTCHA/设备确认只能靠本人明确报告，工具不截图、OCR、读窗口标题或凭据。收到 risk_report → BLOCKED/20 GOOGLE_RISK_CONTROL，零自动重试。只读候选是 --checkin 类型/数量；普通 dumpsys 账号名输出禁止。F17 用受控“本人报告”信号测试风险分支。

PASS 的 Google 谓词收窄为“本人确认完成 + 只读证明候选 Google 账号类型计数出现预期增量/存在”，输出 verified_scope=ACCOUNT_REGISTERED_ONLY。无法识别到底是哪一个账号时不做错误账号自动推断；本人报告 wrong_account 才记 WRONG_ACCOUNT，计数不明/无法观测为 VERIFY_UNAVAILABLE。存在不等于 Play/Chrome/认证/同步可用。

### 6.6 双层注入点与 F01–F17 适配

**采纳** 两层：核心依赖注入 AdbTransport/Clock/Cancellation 等接口，测试组合根装 FakeAdbTransport；黑盒测试只经受信任的测试组合根装配一个位于测试临时目录的假 adb，实际经过参数构造、管道、超时、退出、解析、脱敏与 JSON。生产组合根从受信固定位置发现真实 ADB，清掉 ANDROID_SERIAL/ADB_SERVER_SOCKET/ADB_TRACE 等可暗覆盖/泄漏环境，不接受普通环境变量、当前目录同名文件或隐藏调试开关切换假件。假件记录目标 serial/参数/时序但证据不存明文哨兵；每次用新状态目录/锁命名空间。

F01–F17 逐项适配（产品结果，不是 QA 判定）：

| 夹具 | 采纳/调整 | 主要断言 |
|---|---|---|
| F01 开放/WPA2/WPA3 正例 | 采纳假状态机；WPA2/WPA3 自动路径受口令门禁，假件可另测将来批准通道 | serial/锁/ID/最终关联+IP+探针分层；人工受保护路径另受控测试 |
| F02 退出 0/ success 但未达状态 | 采纳 | 必须 FAIL/VERIFICATION_MISMATCH，不重发 |
| F03 已连目标 NOOP | 采纳 | PASS/0 changed=false verified=true；不读口令、不写、不重关联/加保存配置 |
| F04 Shell/主机权限拒绝 | 采纳 | BLOCKED/PERMISSION_DENIED；零重试、零提权 |
| F05 unauthorized/offline/不存在 | 采纳 | DEVICE_UNAUTHORIZED/TRANSPORT_DISCONNECTED；不换目标 |
| F06 发出前/后断连 | 采纳并区分 | 发出前已知无变更可 BLOCKED；发出后回包丢失=BLOCKED/OUTCOME_UNKNOWN，只可有界只读复核，不重发 |
| F07 挂起/持续输出 | 采纳并区分 | 有界杀死/取消；只读未写可 FAIL/OPERATION_TIMEOUT；写已发不明为 OUTCOME_UNKNOWN，fallback 规则一致 |
| F08 非零、成功字样但失败、截断/ANSI | 采纳 | 认结果码与独立状态；输出有界、规范化、无哨兵，不崩溃 |
| F09 错口令合成拒绝 | 自动通道采纳一次；人工收窄路径调整 | 自动通道一次 FAIL/AUTH_REJECTED 不重试；人工路径只保证不假 PASS，状态计数不足时不得虚构 AUTH_REJECTED 归因 |
| F10 同设备并发/强杀恢复 | 采纳 | 真实 Windows 文件锁，败者零设备调用；死后重跑成功，不靠 PID |
| F11 不同设备并行 | 采纳 | 两锁互斥域独立，不串 serial |
| F12 缺/多 serial | 采纳 | NOT_RUN/40 INVALID_REQUEST，零设备调用；绝无唯一设备默认 |
| F13 旁观者/未授权 serial | 采纳并固定码 | 旁观者零连接/变更；未授权明确 BLOCKED/DEVICE_UNAUTHORIZED，缺/多值仍 40；测试比较旁观者与允许目标计数 |
| F14 stderr/异常回显哨兵 | 采纳 | 写 stdout/stderr/日志/JSON 前白名单；编码/转义/终端控制变体扫描零明文 |
| F15 宿主/远端 argv、env、截图/证据 | 采纳；厂商 cmd 远端 argv 为红线 | 首版正常路径不存在口令；假自动候选若把合成哨兵放远端 argv 必须被安全门拒绝/测试失败；默认零截图 |
| F16 dry-run/取消/锁等待耗尽 | 采纳；锁定策略固定 | dry-run 零目标调用、零密码读取/锁写入/状态；取消不后台；锁忙 BLOCKED/DEVICE_LOCKED |
| F17 Google 状态 | 采纳并调整入口/风控信号 | guide 进入 MANUAL_REQUIRED/10；本人 completed→只读类型/数量；risk_report→BLOCKED 风控；取消→40；计数不明→VERIFY_UNAVAILABLE；入口自动打开只留可选假件，不是基线 |

F01–F17 是假状态机可离线验证的产品行为，不代表真实 Android/OEM/Wi-Fi/Google 已通过。测试需变异自检：人为改成“命令 0 即 PASS”、漏写锁或写哨兵时对应断言必须失败，防空转全绿。

## 7. 凭据与威胁模型

### 7.1 资产—边界—威胁—影响—控制—验证状态

| ID | 资产与边界 | 具体威胁 | 影响 | 控制 | 验证状态 |
|---|---|---|---|---|---|
| T1 | Wi-Fi WPA2/WPA3 口令：用户输入 → AdbFlow 内存 → ADB → 远端 cmd wifi | 口令进入 Windows adb 子进程 argv、远端 shell/cmd argv、命令历史/OEM 回显、日志/崩溃转储/遥测/测试夹具 | 凭据暴露给同机进程、设备进程观察者、日志读取者；可能重放或关联网络 | 首版不让 AdbFlow 接收受保护网络口令，由本人手机 UI 输入；开放网络无口令；任何普通 flag/env/JSON/历史口令拒绝；若将来自动提交，先证明无 argv 全链路或正式接受残余 | 设计采纳；F14/F15 待实现；授权真机 NOT_RUN |
| T2 | 运行时内存/交换页/崩溃报告 | 即使隐藏 TTY，Python/子进程字符串不可靠清零，可能进入页转储、WER/崩溃内存或异常 repr | 宿主内存或崩溃证据残留秘密 | 不让工具接触受保护口令是首版主控；秘密对象最短寿命、禁止格式化/repr、不启用诊断抓取；不承诺清零 | 设计；无真机/真实秘密测试 |
| T3 | Google 密码、OTP、2FA/恢复码、通行密钥、Cookie、token、账号标识 | 工具接收/回显/保存、OCR/截图/无障碍/剪贴板、自动重试碰运气或绕过风控 | 账号接管、验证码重放、隐私泄漏、封禁与合规损害 | 零接触：本人手机输入；工具不定义这些字段；不打开秘密页采集；不保存/记录/截图；只读包与类型/数量；风控靠本人报告后停止、不重试/不改网络身份 | 设计；F17 待实现；真实账号操作 NOT_RUN |
| T4 | stdout/stderr、JSON、日志、终端回滚、崩溃报告、诊断/临时文件、CI | 原始子进程输出、异常字符串、argv 回显、编码/转义/控制字符变体把口令或标识带出；CI 日志上传 | 秘密或 SSID/账号/设备标识进入长期证据或公共 CI | stdout 单 JSON 白名单；reason_code/静态脱敏消息；stderr 默认不要原样输出；流式有界解析、其他字段即丢；无含秘密临时文件；默认无截图；CI 只用合成哨兵并检查全表面；SSID/账号/email 不输出，serial 掩码 | 设计；F14/F15/sentinel 扫描待实现；本阶段证据人工脱敏 |
| T5 | 每设备互斥锁、共享状态/ADB | 两进程/线程并发连接或引导；以 model/transport_id/别名分叉；崩溃后旧 PID 残留；盲删锁；不同设备被全局锁串行化 | 重复保存、串设备、永久死锁、竞态假结果 | canonical namespace+transport+exact serial 哈希；应用层锁+OS 独占文件锁；状态目录当前用户 ACL；锁在目标预检前；不同身份独立；内核死亡释放，不凭 PID/文件内容判活 | 设计；F10/F11 Windows 崩溃夹具待实现；真机并发 NOT_RUN |
| T6 | 目标选择/授权边界 | 自动选唯一设备、ANDROID_SERIAL 暗覆盖、-d/-e/-a、拼错 serial 指向旁观者、在线即推定授权、TimePrice 归属不明 | 改错个人/暂停项目设备，不可逆或越权 | 授权记录精确 serial/期限/用途/排除；缺失/重复→40；未授权→BLOCKED 零目标调用；每个目标命令精确 -s；清环境暗覆盖；锁内核对 serial/model/transport/API；serial 掩码 | 授权记录格式设计；F12/F13 待实现；当前实际授权 0、零目标查询 |
| T7 | 写操作结果与传输状态 | 命令退出 0 但失败/未连；断连/超时/回执丢失；重复调用；已连其他网络/关闭 Wi-Fi/门户/VPN；ADB-over-WiFi 切网断链 | 假成功、盲目重试双重提交、重复保存、失联、误改全局/其他网络 | 写前只读幂等检查；显式 apply；只读最终状态谓词；不确定→BLOCKED/OUTCOME_UNKNOWN，不重写；只读重查有界；默认不切换其他网络/不 toggle/不 reconnect/不 forget；首版 USB | 状态机设计；F01–F09/F16 待实现；所有真机路径 NOT_RUN |
| T8 | Android/OEM/权限/ADB 服务 | API 29 root-only、OEM 移除/改写 cmd wifi/status、Shell 权限差异、GMS/包名不同、ADB offline/重启/主机不可执行 | 误把技术入口当已支持；报错泄露或假成功；自行 root/改权限 | AOSP 事实只作候选；逐 API/OEM/传输能力探测；拒绝则 BLOCKED；不 root/不 pm grant/不安装/不清数据；精确错误码 | 官方源码已离线核对；目标机全部 NOT_RUN |
| T9 | ADB 可执行文件、环境、证据真实性 | PATH/当前目录恶意 adb、继承 ADB_SERVER_SOCKET/TRACE、假输出/旧证据、把工具日志当独立见证 | 路由到旁观设备、秘密被 trace、伪造成功证据 | 生产受信路径/版本；清敏感 ADB_* 环境；假 adb 只在测试组合根；证据来自本次请求的退出/状态/时间/版本，绑定 request_id；独立 AP/人工见证，不采旧项目证据 | 设计；生产定位/假件隔离测试待实现 |
| T10 | 范围、供应与隔离仓库 | 以通用 RPA/UI 自动化扩大范围、改 adbtool/生产、引入依赖/账号数据、残留错误支持声明 | 供应链与维护成本上升、不可控自动输入、越权 | 只改隔离 docs/evidence；不安装/构建/推生产；Google/受保护 Wi-Fi 人工；adbtool 只读边界；不接触 TimePrice/凭据；声明以真机 PASS 为限 | 本阶段已按边界执行；阶段 1 门禁待建 |

### 7.2 关键残余判断

“隐藏输入”只说明终端不回显或普通宿主 argv 可不含口令。它不保证 stdin 管道缓冲、远端 shell 展开、cmd wifi Java 进程的参数、OEM 日志、ADB 调试 trace、错误输出、崩溃转储、页面文件或 Python 字符串生命周期安全。首版推荐不让 AdbFlow 持有受保护网络口令，故这些自动通道残余不进入正常流程。开放网络没有口令，其 SSID 仍是潜在敏感标识：精确 SSID 可进入远端必要参数，但不得进入工具日志、JSON、报告、证据或临时文件，正文只用 network_ref/别名。

README 的初步架构提到未来由 Windows 凭据管理器/DPAPI 保管 Wi-Fi 密钥；本任务阶段 1 验收明确“不存密码/密钥”。本报告因此把首版凭据持久化列为未采纳：不写 DPAPI、Credential Manager、配置或数据库，不存 Google token/Cookie。DPAPI 仅可作为以后另行立项的静态保管候选，解密后的传递风险仍需解决。README 的旧意向须在获准进入实现时由负责人决定修订，阶段 0 不改它。

## 8. 最小 CLI、JSON、状态机与退出码

### 8.1 退出码与稳定原因码

数字退出码只表达五个状态；具体原因在 reason_code，二者独立但必须有固定映射：

| 退出码 | state | ok | 含义与典型 reason_code |
|---:|---|---|---|
| 0 | PASS | true | 事先定义的最终谓词已独立只读验证：CONNECTED_VERIFIED、ALREADY_SATISFIED、GOOGLE_ACCOUNT_REGISTERED；命令 0 不算 |
| 10 | MANUAL_REQUIRED | false | 合法到达人工检查点：GOOGLE_AWAITING_HUMAN、GOOGLE_WAIT_BUDGET_ELAPSED、WIFI_PROTECTED_AWAITING_HUMAN；等待不是成功 |
| 20 | BLOCKED | false | 外部条件不允许安全继续：UNSUPPORTED_SCOPE、UNSUPPORTED_OS、DEVICE_UNAUTHORIZED、AUTHORIZATION_EXPIRED、PERMISSION_DENIED、DEVICE_LOCKED、TRANSPORT_DISCONNECTED、VERIFY_UNAVAILABLE、STATE_CONFLICT、WIFI_DISABLED、GMS_UNAVAILABLE、NETWORK_UNAVAILABLE、GOOGLE_RISK_CONTROL、CREDENTIAL_CHANNEL_UNAVAILABLE、OUTCOME_UNKNOWN |
| 30 | FAIL | false | 应完成但确定失败或结果矛盾：OPERATION_TIMEOUT（确定未写/只读超时）、AUTH_REJECTED、CONNECT_REJECTED、VERIFICATION_MISMATCH、WRONG_ACCOUNT、ACCOUNT_NOT_OBSERVED、INTERNAL_ERROR |
| 40 | NOT_RUN | false | 未触碰目标变更：DRY_RUN、INVALID_REQUEST、USER_CANCELLED |

进程被外部强杀没有产品退出码，测试运行器记中断，不能推测为 PASS。负向夹具中产品 BLOCKED/FAIL 而 QA 判 PASS 是两层判定；产品 envelope 不改写。错误文本只能使用 reason_code 对应的固定脱敏模板，不插入任意原始异常。

### 8.2 JSON envelope

v1 每个命令向 stdout 写且只写一个 JSON 对象（一个换行），诊断不混入 stdout。基础字段固定：

| 字段 | 类型/约束 |
|---|---|
| schema_version | 字符串，如 "1.0"；不兼容变更升主版本 |
| request_id | 本次调用新 UUID/随机 ID；不从秘密/账号派生，不能替代幂等状态检查 |
| command | 稳定命令名，如 inventory/check/wifi.status/wifi.connect/wifi.manual/google.guide/google.verify |
| mode | dry_run/read_only/apply/manual_report 等只读白名单 |
| device | 单目标时为 alias、掩码 serial、transport、model 等最少字段；inventory 为 null 并在 data.items 给 sanitized 清单 |
| state | 五状态之一，和进程退出码严格一致 |
| ok | 仅 state=PASS 为 true |
| changed | true/false/null；NOOP/未运行为 false，未知为 null；不把尝试写当已变更 |
| verified | true/false/null；true 仅成功谓词被只读验证；false 已确定未满足/未运行；null 不确定或无观测 |
| verified_scope | 如 ASSOCIATION_AND_USABLE_IP、ACCOUNT_REGISTERED_ONLY；防止过度宣称 |
| reason_code | 上表稳定字符串，每个结果必有；未知原因不得自造 |
| error | null，或 {code, sanitized_message}；BLOCKED/FAIL 时 code 必须等于 reason_code，文本固定模板 |
| manual_action | null，或安全静态 {checkpoint, instructions_ref, resume_command}；无账号/OTP/密码字段、无真实页面文本 |
| next | null，或 {action, reason, idempotent}；OUTCOME_UNKNOWN 只允许 read-only-check，不指向 write retry |
| observations | 最少分层只读布尔/计数/别名，如 associated_target、has_usable_ip、probe_reachable、gms_package_present、google_type_count_delta；无 SSID/BSSID/IP/MAC/邮箱/账号/token |

单个 JSON 不含 NaN、注释或多对象/log 前后缀；未知字段忽略，必需字段缺失/类型不符为协议错误。stderr 默认不输出原始子进程 stderr；需要诊断时只写固定脱敏诊断码。终端回滚因此只有相同安全内容。成功与失败都不能打印“正在使用 password=…”。

示例（开放网络干跑，network_ref 是用户自选别名；真实 SSID 不在此输出）：

    {
      "schema_version": "1.0",
      "request_id": "c1f0a20e-3a8e-4d05-9b75-1ea286d5a217",
      "command": "wifi.connect",
      "mode": "dry_run",
      "device": {"alias":"lab-a","serial":"[REDACTED_SERIAL]","transport":"usb","identity_verified":false},
      "state": "NOT_RUN", "ok": false, "changed": false, "verified": false,
      "verified_scope": "PLAN_ONLY", "reason_code": "DRY_RUN",
      "error": null,
      "manual_action": null,
      "next": {"action":"wifi.connect","reason":"explicit_apply_required","idempotent":true},
      "observations": {"network_ref":"lab-open","security":"open","plan":["verify_exact_serial_and_authorization","read_current_wifi_state","if_already_associated_and_has_ip_return_noop","otherwise_request_explicit_apply"]}
    }

### 8.3 命令面与输入边界

| 命令 | 模式/变更性 | 输入与行为 | 结果 |
|---|---|---|---|
| inventory | 主机只读 | 不加 -s；adb devices -l 主机清单，只输出脱敏/别名信息；不能标记授权 | 成功清单 envelope，不授予任何操作权 |
| check --serial S | 目标只读 | 请求校验/授权后设备锁内查 state、serial、model/product/OEM/API、UID/权限/候选能力；不 toggle/connect/install | 能力报告；不支持/权限/未授权是 BLOCKED，不报 PASS 支持包 |
| wifi status --serial S --network-ref REF | 目标只读 | 锁内最小字段确认当前开关/目标关联/IP/可选实验探针；只读，无密码 | PASS 可表示当前目标可用；否则安全 FAIL/BLOCKED/VERIFY |
| wifi connect --serial S --security open／wpa2／wpa3 | 默认 dry_run；显式 apply 才变更；也支持等价 --mode apply | 目标 SSID 由 TTY 提示或受限 stdin 的非秘密目标描述提供；输出只用 network_ref。dry-run 不读密码、不连、不 toggle、不写锁/状态。开放的 apply 再预检/幂等并提交；wpa2/wpa3 自动 apply 在口令输入前按安全决策返回 BLOCKED CREDENTIAL_CHANNEL_UNAVAILABLE 或进入显式人工命令 | NOT_RUN/ PASS/ MANUAL_REQUIRED/ BLOCKED/ FAIL；没有普通 --password 或位置口令 flag |
| wifi manual --serial S --security wpa2／wpa3 | 人工辅助流程，工具不接收口令 | 预检后给静态指引：本人在手机系统界面选择网络、输入口令、完成任何 OEM 提示；本人报告 completed 后只读验证；risk/cancel 等明确停止 | MANUAL_REQUIRED/10 → PASS/FAIL/BLOCKED/NOT_RUN；不走 cmd wifi argv |
| google guide --serial S | 只读预检 + 静态人工指引 | 需要 GMS/基础网络/能力时先只读核对；不自动打开入口/点击，不询问凭据 | 预检不满足 BLOCKED；满足则 MANUAL_REQUIRED/10，给添加账号的静态步骤和安全边界 |
| google verify --serial S --human-report completed／cancelled／risk_control／wrong_account | 只读确认；human-report 是枚举信号不是秘密 | cancelled→NOT_RUN；risk→BLOCKED 风控不探测；wrong_account→FAIL；completed→只读包/候选类型数量并在可用时给注册确认 | PASS 仅 GOOGLE_ACCOUNT_REGISTERED/verified_scope 注册；观测不了为 BLOCKED/VERIFY_UNAVAILABLE |

serial 是显式命令参数所必需，但 JSON、日志和证据掩码。SSID 不作为明示 secret flag 传播；可由 TTY/受限 stdin 提供目标元数据。secret（Wi-Fi 口令若将来另有批准设计，或任何 Google 认证材料）永不进入普通 CLI flag、位置参数、环境变量、任务消息、持久 JSON、请求文件或命令历史；Google 材料首版根本不接受。TTY 隐藏输入/受限 stdin 未来只解决输入通道，不能自动证明子进程 argv 安全，必须在编码前重新过 T5/T1。当前首版对受保护网络根本不把口令送入工具，因此不提供诱人的 --password 入口。

不存在 --debug-raw、--show-password、--unsafe-print-command 等逃生口。生产也不接受环境变量把 adb 换成假件或把授权状态重定向到非受信目录；测试注入由组合根在代码构造时完成。

### 8.4 dry-run、幂等、验证、重试

- **dry-run**：先做请求/授权校验；允许只读预检，但不申请每设备锁、不写运行状态/日志文件、不读密码、不 connect/toggle/am start/安装/清理；若串行竞态使计划过期，apply 会重新预检。输出动作、所需显式 opt-in 与验证谓词，state=NOT_RUN/reason=DRY_RUN。
- **已有目标**：apply 前只读检查。若目标已关联且 has_usable_ip 在稳定窗保持，返回 PASS/0 ALREADY_SATISFIED、changed=false、verified=true；不重连、不 save/add、不读口令、不 toggle。重复调用每次都先走此路径，因此正常 NOOP 不制造新保存配置或关联事件。无法可信观察当前目标时 VERIFY_UNAVAILABLE，不按未知就写。
- **重复保存**：真实开放正例前后只看目标匹配计数/不透明 ref，首次可从 0→1，后续必须不增加；命令完成后再读，不能只信 cmd wifi 帮助“add to saved networks”。若 OEM 无最小计数手段，能力验证不宣称该项已证。
- **写后验证**：提交回执只决定是否继续观察。目标 SSID 关联、IP/路由、可选实验网探针分别记录；短稳定窗避免刚 initiated 就报成功。互联网公共可达性不替代关联/IP，也不作为开放无门户的单独 PASS 替代。写后只读失败/矛盾按 VERIFICATION_MISMATCH、VERIFY_UNAVAILABLE 或 OUTCOME_UNKNOWN 处理，不假成功。
- **重试预算**：只读瞬时失败最多额外 1 次（同一只读操作总计 2 次）。写操作超时/断连/结果不明后不自动重试；仅传输可用时做有界只读确认，所有字段以最终状态为准。确定 AUTH_REJECTED/CONNECT_REJECTED、权限拒绝、不支持、锁忙、风控、取消均零重试。只有以后架构明确批准写操作的幂等重试，且只读证据先证明第一次未生效时才可考虑一次，首版不启用。
- **错口令/锁定副作用**：自动受保护路径不在首版启用；若将来经安全批准，每个测试口令只提交一次，失败不循环、不切换网络或安全类型、不删除其他配置。出现“暂时停用/多次失败/安全提示”等可能来自错口令限流或 OEM 锁定的信号时，停止并交人工处理；不能继续试探或承诺错误口令只造成普通 FAIL。人工路径同样不重试，无法只读归因时只报告未关联/未验证，不虚构 AUTH_REJECTED。
- **人工等待**：不占操作超时预算；非交互立即在 checkpoint 返 MANUAL_REQUIRED/10。交互等待可有配置上限，到期仍 MANUAL_REQUIRED/10 GOOGLE_WAIT_BUDGET_ELAPSED，不改 FAIL/PASS。本人取消为 NOT_RUN/40。

### 8.5 状态机与合法转移

所有写操作只有显式 apply 后可进入 MUTATION。合法转移如下：

| 当前阶段 | 合法转移与结果 |
|---|---|
| VALIDATE（本地） | 缺/多/非法 serial → NOT_RUN/40 INVALID_REQUEST；未授权/过期/排除 → BLOCKED/20；显式只读或 dry-run 经安全校验后进入 DRY_RUN/READ_PREFLIGHT；不写锁/状态 |
| DRY_RUN | 只读预检成功 → NOT_RUN/40 DRY_RUN/PLAN_ONLY；目标/能力不符 → 对应 BLOCKED/FAIL；永不进入 MUTATION，不读 secret |
| ACQUIRE/PREFLIGHT（apply/read-only） | 锁忙 → BLOCKED/20 DEVICE_LOCKED；身份不符/未授权/断连/权限/不支持 → 对应 BLOCKED；只读失败 → 对应 FAIL/BLOCKED；不换 serial、不提权 |
| PRECHECK | 目标已满足 → PASS/0 ALREADY_SATISFIED（终态）；当前其他网络/关闭 Wi-Fi/冲突 → BLOCKED/STATE_CONFLICT 等（终态人工处理）；受保护自动通道不可用 → BLOCKED/CREDENTIAL_CHANNEL_UNAVAILABLE（终态或 next=wifi.manual）；可执行且显式 apply → MUTATION；无显式 apply 不会到达此转移 |
| MUTATION | 明确拒绝/非零且确定未成功 → FAIL/30（终态，不重试）；确认未发出/传输即断 → BLOCKED/20 DEVICE_UNAUTHORIZED/TRANSPORT_DISCONNECTED；已发出但回执丢失/超时/断连 → UNCERTAIN，禁止重发 |
| UNCERTAIN | 传输可用 → 有界 VERIFY_READ_ONLY；能证明已满足 → PASS/0 changed=true；仍不明 → BLOCKED/20 OUTCOME_UNKNOWN，changed=null/verified=null，next 只读；传输不可用直接 OUTCOME_UNKNOWN/TRANSPORT_DISCONNECTED |
| VERIFY_READ_ONLY | 目标关联+IP 稳定 → PASS/0 changed=true；明确不满足/错 → FAIL/30 VERIFICATION_MISMATCH 等；观察不可用 → BLOCKED/20 VERIFY_UNAVAILABLE 或 OUTCOME_UNKNOWN（依写入是否确定）；终态 |
| PASS/FAIL/BLOCKED/NOT_RUN | 调用结束并释放锁；没有后台自动继续写。新一轮必须重新 VALIDATE/PRECHECK，已满足由 NOOP 返回 |

Google 的合法链独立于 Wi-Fi 写操作：VALIDATE/授权/锁/只读预检 → 不满足则 BLOCKED；满足 → google.guide 的 MANUAL_REQUIRED/10（GOOGLE_AWAITING_HUMAN）。本人枚举报告：completed → READ_ONLY_VERIFY；risk_control → BLOCKED/20 GOOGLE_RISK_CONTROL 并终止；cancelled → NOT_RUN/40 USER_CANCELLED；wrong_account → FAIL/30 WRONG_ACCOUNT（无需再暴露账号）；仍等待到预算 → 保持 MANUAL_REQUIRED/10。completed 的只读验证：包/账号类型计数与人工确认同时满足 → PASS/0 GOOGLE_ACCOUNT_REGISTERED；未出现且仍可人工完成 → 可保持 MANUAL_REQUIRED/10；无法观测 → BLOCKED/VERIFY_UNAVAILABLE；明显不一致 → FAIL。打开过提示/设置页从不构成成功证据。

### 8.6 退出码兼容与错误独立性

reason_code 与退出码是两个轴：DEVICE_LOCKED 和 GOOGLE_RISK_CONTROL 同属 20，但程序与 QA 不看数字猜原因；AUTH_REJECTED 和 VERIFICATION_MISMATCH 同属 30，也按字符串分支。未来增加原因码不改变状态族退出码，删除/重命名需 schema 版本策略。

旧草案的小整数只做迁移说明，不是 v1 合法输出：旧成功/NOOP 0 → PASS/0；旧手工暂停 4 → MANUAL_REQUIRED/10；旧阻塞/权限/锁/未知 3/6 → BLOCKED/20；旧确定失败/超时/内部错 5 → FAIL/30；旧无效/干跑/取消 2/7 → NOT_RUN/40（按原因码细分）。若早期原型对 2/3 等有不同含义，先列 reason 再映射，不按数字硬猜。

## 9. 阶段 1 清单、验收、人日与资源门禁

### 9.1 模块与顺序

| 顺序 | 模块 | 可先用 fake adb 离线完成 | 须授权真机/外部资源 |
|---:|---|---|---|
| 1 | 契约/信封/状态与退出码/安全固定文案 | 全部 JSON schema、状态转移、错误映射、NOOP/UNKNOWN/人工检查点、变异输入 | 无；负责人先锁定范围 |
| 2 | 传输抽象、受信 ADB 定位、参数/环境、显式 serial、授权记录、canonical 锁 | CliAdbTransport 与 FakeAdbTransport/假 adb 同接口；Windows 锁/强杀/并发/超时/未知 | 真实 ADB/transport、model/API、不同进程锁与外部并发提示须真机/主机验收 |
| 3 | 只读解析与脱敏/有界输出/网络/设备状态观察 | 截断、Unicode/ANSI、哨兵回显、字段白名单、SSID/IP 不落盘 | 授权机确认 status/feature/权限、字段格式、WPA3/硬件/只读账户 checkin |
| 4 | 开放 Wi-Fi 自动 apply、幂等、验证、分层探针 | F01–F09/F16 假状态机、不盲重试、无重复保存计数、探针失败不假 PASS | 授权开放 AP 正倒例、已连接 NOOP、保存计数、权限/OEM、实验网见证 |
| 5 | 受保护网络人工辅助路径 | 静态指引/人工枚举/只读状态/不虚构 AUTH_REJECTED 归类 | 本人 UI 输入、人工窗口、隔离 WPA2/WPA3 AP；不向 bot 交真实口令 |
| 6 | Google 静态 manual guide、只读包/版本/注册确认 | F17、人工信号、零秘密字段、默认无截图、--checkin 解析/不明即停 | 授权 GMS 样机、专用测试账号与本人登录/验证；风险自然出现时停止，不主动诱发 |
| 7 | 安全审计、发布文档/支持声明 | 全表面哨兵扫描、进程表/argv/env/log/temp/异常、变异自检；只看已通过组合文档 | 冻结候选真机独立 QA、AP/人工见证、隐私 witness、真实凭据不交给 QA 的扫描/见证方案 |

### 9.2 估算（非承诺）

| 角色/工作 | 基线人日 | 依赖与不确定性 |
|---|---:|---|
| 工程：契约/CLI/envelope/模块接线 | 0.5 | 状态/退出码/范围需先确认 |
| 工程：受信 transport、serial 授权、锁、崩溃/超时 | 1.0 | Windows ACL/文件锁、真实 ADB 路径/环境 |
| 工程：有界只读解析、状态层、即时脱敏 | 1.0 | OEM/status 格式未证，可能增适配 |
| 工程：开放 Wi-Fi + 幂等/验证 + 人工受保护流程 | 1.0 | 开放真机可测；人工 UI 差异增加解释成本 |
| 工程：Google manual guide、包/版本与 checkin 只读 | 0.75 | checkin/账号类型/OEM 权限未证 |
| 工程：失败路径、脱敏、夹具/文档硬化 | 1.25 | 安全扫描、异常/取消/测试隔离 |
| **工程小计** | **4.5–5.5** | 基线约 5.0；无安全口令自动通道；未含新通道设计 |
| QA：独立 F01–F17 黑盒/传输/变异/锁/幂等 | 1.5–2.0 | 需可运行候选；QA 不代替开发自测 |
| QA：隐私/argv/env/log/JSON/临时/异常哨兵与崩溃/并发审计 | 0.5–0.75 | 需要审计接口/进程观察；真实口令不交给 QA |
| QA：冻结候选上 1–2 授权样机×已声明组合真机矩阵/见证/回归 | 0.5–0.75 | 样机/AP/GMS/账号/人工窗口全到位；失败修复迭代另计 |
| **独立 QA 小计** | **2.5–3.5** | 只签收实际 PASS 组合；其余 NOT_RUN/不宣称 |
| **合计** | **7–9 人日** | 不含等待资源、重测、硬件/AP 采购、额外 OEM/API、自动受保护网络通道 |

若重新设计并经批准自动提交 WPA2/WPA3 口令，需至少额外 1.5–3+ 工程人日和新的 QA 安全/真机工作；在无可行无 argv 方案前不给其可发布估算。三台以上/三 OEM、无线 ADB、Google 入口 UI 适配、WPA3 过渡/企业等均为范围变更，不是用上述范围的风险遮盖能替代的。

### 9.3 阶段 0 实际资源与 QA 要求对照

| 资源/前置 | QA 设计最低要求 | 阶段 0 实际 | 负责人最少补充/处置 |
|---|---|---|---|
| 授权测试机 | 三台分层/尽量三 OEM作为发布抽样；或明确缩小宣称 | 任务只允许 1–2；实际授权 0；可见 1 台未授权 | 先给 1–2 精确 serial、型号/OEM/Android 或授权代查、用途/期限、非 TimePrice 声明；三台若保留须扩授权 |
| 隔离测试 AP | 开放无门户、WPA2、WPA3 分开，频段/可控探针/关联见证 | 未提供/未接触 | 人工准备至少所需类型；口令不发送给 bot，仅本人在安全通道/手机输入 |
| Google 专用账号与 GMS 样机 | 至少一台授权 GMS、一个专用测试账号、本人操作 | 未提供/零账号操作 | 负责人提供账号管理与人工窗口；不交密码/OTP/token，不主动诱发风控 |
| 人工解锁/ADB 授权/验证窗口 | 本人在场完成 | 未确认 | 约时段、联系人、允许变更/保留约定；不自动解锁/清除 |
| USB ↔ 无线 ADB | 基线 USB；无线仅声明后专项 | 仅见 state=device，不能知承载；不做切换 | 首版不宣无线；若纳入需额外运输/恢复专项资源 |
| 安全口令通道 | 编码前证明或收窄 | AOSP 位置参数线索表明未解决 | 决定人工安全基线或正式接受残余+新设计；不能假称隐藏输入足够 |
| 独立 QA 冻结候选 | schema/调用说明/假件/脱敏/证据入口 | 只有阶段0设计，无实现 | 阶段1进入后冻结 SHA/包/版本并给 QA；开发自测不替代 |

### 9.4 真机前/可否宣称与发布门禁

**G0 阶段 0 设计就绪（当前）**：五状态/原因码/envelope/锁/serial/人工边界/范围经协调者和负责人评审；口令通道决策有记录；Google 候选与限制明确；资源需求确认。当前实际资源为 0，所以只能交付设计与授权阻塞，不能进入真机签收。

**G1 实现合并（阶段 1 假夹具）**：F01–F17 采纳/调整后全部 P0 通过且有变异自检；JSON/退出码/原因码机器一致；只读预算和写不盲重试证明；每设备锁真实跨进程/强杀释放；零/多/未授权 serial 拒绝；公开哨兵在所有禁用表面零泄漏；默认无截图/账号字段；生产无法经环境/当前目录调用假 adb；adbtool/main 零改动；无生产凭据持久化/依赖暗装。

**G2 发布（授权真机独立验收）**：仅冻结候选、冻结声明范围。每个对外宣称组合实际完成开放自动正例 PASS/0（关联+可用 IP+受控探针/独立见证）、已连接 NOOP、重复保存不增、权限/不支持安全拒绝；若宣称 WPA2/WPA3 manual-assisted，必须本人输入后由工具只读验证且有隔离 AP/人工见证。若仍宣称自动 WPA2/WPA3，必须额外通过全链路无秘密 argv/日志/崩溃残余门禁，不能用人工正例替代。Google 若宣称，只验证到人工完成+只读注册确认，风控零绕过；无正例不发布/或明确首版仅 guide 不宣称账号验证。真实一次性口令/合成哨兵零泄漏；公开说明支持矩阵和 BLOCKED 边界；所有未测组合为 NOT_RUN，不宣传。

## 10. 风险与待负责人决策

### 10.1 主要风险

| 风险 | 说明与应对 |
|---|---|
| R1 口令残余暴露 | 最高优先级。标准 cmd wifi 的位置参数链路未被隐藏 TTY/管道消除；默认让本人手机输入，自动通道停在安全门。Python/OS 内存无法承诺清零 |
| R2 OEM/cmd wifi/Shell 差异 | AOSP 入口/权限不是 OEM 保证；API/Mainline 会变。逐声明范围实测，拒绝即 BLOCKED，不提权/改装 |
| R3 GMS/账号可用性 | 包存在、账号类型计数、实际认证/Play/Chrome/同步是不同谓词。首版不把存在说成完整可用，不修复 GMS/清数据 |
| R4 人工步骤不稳定 | UI/提示/风控/条款因地区/账号/设备变化；默认静态人工，异常停止；人工等待不计产品超时，风控不自动识别/绕过 |
| R5 单台代表性不足 | 实际授权上限 1–2 台，不能外推所有 Android/OEM/频段/WPA3。公开声明只限已实测组合；三台中高层次是 QA 建议但需扩授权 |
| R6 状态歧义/切换副作用 | SSID 脱敏、OEM status 格式、IP 延迟、门户、VPN/代理、已连其他/关闭 Wi-Fi、无线 ADB 断链。分层验证、未知不重试、默认不自动切/开关/改网络 |
| R7 锁/并发 | AdbFlow 文件锁只约束 AdbFlow，不约束 Android Studio/adbtool/人工直接 ADB；canonical/ACL/崩溃需实测，冲突码稳定 |
| R8 隐私与日志 | OEM/异常可能回显，临时/崩溃/CI 难覆盖。白名单产生端最小字段、无 raw stderr/temp/截图；合成哨兵和变异测试，不以事后删日志替代 |
| R9 资源/估算不确定 | 无真机/AP/GMS/账号证据，弱覆盖可能导致额外适配；7–9 人日是基线估算非承诺，重测/新范围另计 |
| R10 范围漂移 | 通用 RPA/私有 Activity/截图/无障碍看似更快却破坏人工/隐私边界；薄入口不得复制逻辑或偷扩为运维 |

### 10.2 待负责人/协调者作出的最小决策

1. **授权**：确认最多 1–2 个精确 serial，提供或授权代查型号/OEM/Android、用途/有效期/允许动作，并明确排除 TimePrice。未确认者保持零目标查询。
2. **受保护网络交付形态**：接受“WPA2/WPA3 本人在手机输入、AdbFlow 只读验证”的阶段 1 安全基线，或另行批准能证明全链路安全的新通道/正式接受有记录的残余风险；默认推荐前者。
3. **范围/样机**：批准 Android 11–16 为候选池、只对实际 PASS 的 1–2 台/API/OEM 宣称；若坚持 QA 三台/三 OEM，扩展授权和资源。无线 ADB、过渡模式、隐藏/企业/门户仍范围外。
4. **Google 基线**：批准静态人工 guide + 有限注册确认，不自动打开入口；若以后要公共 ACTION_ADD_ACCOUNT opt-in，另按 OEM/API 验证。确认 --checkin 只读候选与本人 risk_report 边界。
5. **凭据持久化**：批准首版不存 Wi-Fi 密钥/Google token/Cookie，修订 README 旧 DPAPI 意向另议；接受“不存在可存密钥”而非先做密库。
6. **薄入口**：确认 AdbFlow 独立发行和真相源；adbtool 集成延后且仅在明确 serial/受支持 transport/公共版本化 JSON 条件下启用，不在首版加依赖。
7. **契约冻结**：确认 0/10/20/30/40 为唯一 v1 退出码、OUTCOME_UNKNOWN 归 BLOCKED/20、JSON 字段与原因码在阶段 1 冻结；如需改名先改契约再实现。

## 11. 交付状态与自检

本报告与证据是阶段 0 文档，不是阶段 1 产品通过报告。未写生产实现、未安装依赖、未改 main、未 push。main 仍在 ae1a4a30d1c886d9e677f539ace6fee41b174d05；阶段 0 文档已在 Orca 隔离分支 Xiaowei/adbflow-phase0 本地提交，首个文档提交为 a02b645382f5a00a48e0ef5e56f90c26e3fe9568，其后只补充本交付状态说明；最终 HEAD 由协调者交付回报记录，避免在提交内容里自引用哈希造成循环。两次提交均未 push。adbtool 在检查前后 HEAD=e589513e66958a6a396cb7ceebe7f93f113f8016、main、干净，未构建/测试/修改。TimePrice 仓库、凭据与相关设备均未访问或查询。

证据、正文和脚本参数不含 Wi-Fi 密码、Google 密码、OTP、token、真实邮箱/账号或未掩码 serial；不含 SSID/BSSID/MAC/IP。报告中的示例请求 ID、lab-a、network_ref 均为合成标签。没有运行会改变主机 ADB 服务/设备、Wi-Fi、Google 状态或截图的命令。
