# AdbFlow Android 兼容性聚焦补充审查（只读）

## 结论先行

1. **架构裁决保持不变：Android 17/API 37 不进入生产能力、认证矩阵或正式支持声明。** 本轮只做严格脱敏的离线审查；没有新增认证，没有把 Android 17 写成可用组合。
2. **高优先级：现有 v1 运行时与 v1 原因白名单不自洽。** G2 实测已经让 `wifi.status`、`google.guide` 输出了 v1 只允许 `check` 使用的 `UNSUPPORTED_OS`；静态调用路径还表明 `PRODUCTION_ADB_UNTRUSTED`、部分操作的 `USER_CANCELLED`，以及 `intent.dispose` 的 `AUTHORIZATION_EXPIRED`/`DEVICE_LOCKED` 也可达而未被授权。已签 v1 必须保持原样，修复应在独立 v2 契约与 v2 运行时中一次完成。
3. **高优先级：Wi-Fi 解析不是版本化、按设备组合绑定的语法解析。** 实际内存测试证明，当前 `SSID:` 正则会把同一行的 `BSSID:` 字段尾部当成第二个 SSID；扫描行中的目标 SSID 也能让当前实际为其他网络的文本得到 `associated_target=true`。这会污染 `other_network_associated`，并在先判 `stable_target` 的路径上形成错误 PASS。
4. **高优先级：未知网络风险不能折叠成“无 VPN/无门户”。** 内存测试中，任意非空但不符合当前关键词的连通性文本被解析为 `vpn_active=false, portal_suspected=false`。这会把未知格式误当成明确清白；自动写入和 Google 网络判定必须采用 `CLEAR/CONFLICT/UNOBSERVABLE` 三态并默认不可继续。
5. **中高优先级：OEM 凭据应改成版本化的独立 OEM 标记。** 推荐精确、冻结的 `(规则版本, sdk, brand_key, product_key)`，把经严格白名单后仍可见的 manufacturer 作为独立、可选的限定元数据；禁止放宽原值过滤，禁止从 brand 回填 manufacturer。brand/product 缺失、冲突、泛型或规则过期时必须保持不可认证。
6. **中优先级：编码丢弃边界已覆盖无效 UTF-8 与输出超限，但仍接受合法 UTF-8 编码的 U+FFFD。** 本轮实际验证：无效 UTF-8 被丢弃，U+FFFD 未被丢弃，管道超限后保留零字节。建议对替换字符、不允许的控制字符和含糊多行记录按失败关闭处理。
7. 仓内没有 Android 17 `WifiInfo`/`WifiInfo.toString()` 的官方源码快照，G2 真机也只得到 `cmd wifi status` 的 `rc=20`、零 stdout、服务不可用线索。本轮只读访问目标官方源码的网络连接失败，故 **Android 17 的精确字段名、顺序和地址表示仍是待独立源码/真机验证项**；本报告不把记忆中的 AOSP 格式写成既成事实。

## 核对基线、事实分类与边界

- **实际 HEAD：** `c48299c58f474eff25f66b1bd66ec9d958b2f40b`，分支 `review/adbflow-compat-c48299c`。工作树开始与完成前均为干净；最终唯一新增项是本报告。
- **与既有 G2 冻结源的关系：** `docs/phase1/g2-readonly-reopened-report.md:3` 记录冻结源候选为 `ee5e2ae1d0f594b8e2de267c02a95949b38f054f`。实际 HEAD 是它的后代（`git merge-base --is-ancestor` 成功）；两者之间修改了 15 个既有报告/证据文件，`src/`、`tests/`、`tools/`、冻结契约文档和 README 无差异。因此当前可执行源码、验证器、认证矩阵与 v1 契约可按该冻结源解释；新增部分属于 G2 只读证据/报告，不构成新认证。
- **架构师裁决事实：** 来自本轮任务输入。Android 17/API 37 只允许独立、严格脱敏的只读研究，不进入生产与认证。这是裁决事实，不是本轮新探针证据。
- **既有实跑事实：** 本轮只读取仓内 G2 脱敏证据和报告，没有重新操作设备。`g2-raw-readonly-probe.json:1`、`g2-readonly-reopened-report.md:34-54` 与三份产品 envelope 是这些事实的来源。
- **本轮实跑：** 只运行了带 `-B`/`PYTHONDONTWRITEBYTECODE=1` 的内存单元和解析断言；结果见末节。完整测试套件、变异测试、构建、安装、ADB/产品 CLI/raw 真机探针均未运行，原因是部分既有测试会创建临时状态、日志或夹具文件，不符合本轮“只写报告”的硬边界。
- **静态代码事实：** 下列逐项以 `文件:行号` 标注调用路径；它们不等同于本轮在真机跑出的 envelope。
- **待验证：** Android 17 AOSP `WifiInfo` 精确序列化、Android 17 Wi-Fi Mainline 版本差异、未来 OEM 组合、硬件不可仿冒性，以及没有真机/独立 QA 的 PASS 正例。

风险等级中，“高”表示可能导致错误 PASS、放过必须阻断的状态，或已经产生违反冻结契约的可见输出；“中”主要导致错误阻断、错误元数据或未来回归；“低”是边界加固。

---

## 1. OEM identity：`(sdk, brand, product)` 规则与可选 manufacturer 元数据

### 1.1 当前证据与可观测性

- **实跑/G2 产品路径：** API 37 在身份检查中先被 SDK 范围拦截，所以 `check`、`wifi.status`、`google.guide` 都是 `BLOCKED/20 UNSUPPORTED_OS`，不是 manufacturer 导致的 `VERIFY_UNAVAILABLE`。见 `docs/phase1/g2-readonly-reopened-report.md:20-22`、`g2-product-check.json:1`、`g2-product-wifi-status.json:1`、`g2-product-google-guide.json:1`。
- **实跑/G2 raw：** Android 17/API 37；`ro.product.brand=comtek`、`ro.product.name=CMF`、model/device 为安全值，而 `ro.product.manufacturer` 经严格脱敏后为 `null/unobservable`。见 `g2-raw-readonly-probe.json:1`、`g2-readonly-reopened-report.md:37-38`。
- **静态：** `_identity` 先读 SDK；不在 30–36 立即 `UNSUPPORTED_OS`，之后才分别读 release、manufacturer、brand、model、product、device，见 `src/adbflow/workflow.py:187-208`。因此对 API 30–36，只要 manufacturer 原值不能通过严格安全值白名单，`parse_safe_model` 就返回 `None`，`_parsed` 转成 `VERIFY_UNAVAILABLE`；见 `src/adbflow/parsers.py:119-124`、`:180-185`、`src/adbflow/redaction.py:62-67`。
- **静态：** 生产认证矩阵当前为空，且只按 `(sdk, 规范化 manufacturer)` 匹配，见 `src/adbflow/certified_combos.json:1-5`、`src/adbflow/certified.py:22-38`。brand/product 已读取，却不参与认证；manufacturer 不可见时整个组合不可判定。
- **架构裁决：** 当前不可观测不能被解释为可支持，也不能为 API 37 补入矩阵。

**风险等级：高（认证边界与可见性耦合）。** 当前可观测性：manufacturer 只有“通过白名单的 ASCII 安全 token”或“不可观测”；brand/product 在安全白名单内可见，但仅凭一次设备证据不足以建立跨产品族认证。

### 1.2 方案裁定要点

建议把“OEM 可观测性”和“设备组合可认证性”分开，而不是把 brand 改名为 manufacturer。

1. **规则键**使用精确、冻结的 `(identity_rule_version, sdk, brand_key, product_key)`。每条认证记录声明规范化算法版本、规则生效/失效状态、独立 G2 证据标识，以及可选的 `manufacturer_qualifier`。`manufacturer_qualifier` 只能来自独立的 manufacturer 观察，标明 `REQUIRED` 或省略；它不得由 brand/product 派生。
2. **不放宽原值过滤。** manufacturer、brand、product 先经各自原安全值白名单；不合格原值只可输出固定分类 `REDACTED_UNOBSERVABLE`，不得输出原串。可以继续对合格值做版本化大小写/ASCII 规范化，但算法或分隔符处理变化必须升 `identity_rule_version`。
3. **认证键求值顺序**保持：先判 SDK 支持范围；再要求 brand_key、product_key 两个键字段都可信可见；两者任一缺失、矛盾或含替换字符时不求键值；精确键不存在、过期或规则版本未知时不认证。manufacturer 仅在安全可见且规则显式要求时参与限定。
4. **不提供通配、前缀、子串、同义词回退或 `manufacturer ?? brand`。** 同一键有互相冲突的可选 manufacturer 规则、重复规则或不同规范化版本时，配置加载失败并保持不可认证，不能“取第一条”。
5. **不把弱证据升级为身份结论。** `verified_scope=DEVICE_BASELINE` 的可认证输入应限定为版本化 OEM 标记与现有授权观察（model/product/device）一致；若规则只凭两个泛化构建属性仍无法区分硬件平台，则该条不得认证，或需独立 G2 增加新的必需限定证据。manufacturer 不可见时绝不能宣称“manufacturer verified”。

#### 匹配质量分析

| 类别 | 典型情形 | 后果与控制 |
|---|---|---|
| 假阳性 | 同 brand/product 被多个 ODM、白牌或共享 GSI/通用 AOSP 构建复用；SDK 相同但 Wi‑Fi Mainline/后端不同 | 只按独立 G2 证明的精确设备族逐条认证；泛型/共享键标记歧义并不认证，不能从一条设备外推到整个品牌 |
| 假阳性 | 当前 `oem_key` 删除所有非字母数字并小写，`Foo-OEM`、`foo oem` 等可撞键（`src/adbflow/certified.py:14-15`） | v2 优先使用带分隔符的可逆规范形式或明确版本化别名表；仅接受清单中逐条有证据的别名，冲突别名拒绝 |
| 假阳性 | 把 brand 当 manufacturer，或 manufacturer 不可见但填成 brand | 独立字段/独立状态；不可观测绝不是“等于 brand” |
| 假阴性 | OEM 合法名称含 `&`、逗号、版权符、非 ASCII，或 brand/product 用不同地区写法 | 严格过滤保持原样；仅将 manufacturer 设为可选，不因它丢失而把正确的 brand/product 键误判为 manufacturer 缺失。brand/product 本身不合格时仍不可认证 |
| 假阴性 | OTA 升 SDK、换 product 代号、Mainline 升级或 OEM 拆分 manufacturer/brand | 不跨 SDK/版本继承认证；要求新证据或显式新规则，宁可阻断 |
| 可观测性风险 | manufacturer 的可见性取决于字符集，原值被丢后无法区分“空值、权限异常、含禁用字符” | 最小分类可区分 `EMPTY`、`SAFE_TOKEN`、`REDACTED_UNOBSERVABLE`，但不保留可逆片段；分类不能证明 OEM 不匹配 |

#### 版本演进与失效

- 认证表与运行时都携带 `identity_rule_version`；旧版本记录只由同版本运行时解释。规范化变化、可选 manufacturer 策略变化、SDK 影响面变化都建立新版本，不原地重写旧键。
- 每条规则有 `effective`/`expires`、撤销状态和独立证据引用；过期或撤销后回落 `UNVERIFIED_COMBO`，不因“上一个版本曾认证”自动续期。SDK 升级也不自动平移。
- unknown policy version、策略加载不一致或规则冲突只能阻断。建议 v2 明确区分为“键不完整 → `VERIFY_UNAVAILABLE`”“完整键未命中/已失效 → `UNVERIFIED_COMBO`”；这些原因是否列入各 operation 必须由 v2 白名单统一声明，而非测试时补洞。

### 1.3 必须保持 unavailable 的情形

- SDK 不在该策略明确范围：保持 `UNSUPPORTED_OS`（当前 API 37 已如此），不试探性解析或降为普通组合不匹配。
- brand 或 product 为空、不安全、不可解码、含替换字符，或同次输出给出矛盾值：保持 `VERIFY_UNAVAILABLE`；不能拿 model、manufacturer 或旧缓存补键。
- 精确三元组无有效版本化证据、规则过期/撤销、策略版本未知，或共享泛型属性存在歧义：保持不认证；不得输出能力 PASS。
- 规则要求 manufacturer 限定而它不可观测：保持不可认证；若 manufacturer 安全可见但与必需限定冲突：保持不认证。只有另一条明确、无歧义且不要求 manufacturer 的有效规则命中时才可评估认证。
- 现有授权记录中的 model/product/device 不一致仍先返回 `IDENTITY_MISMATCH`（`src/adbflow/workflow.py:203-205`）；不能用 OEM 键绕过该检查。

### 1.4 夹具输入、预期与安全不变量（拟议 v2；标识均为合成）

| 夹具 | 合成输入 | 预期输出/状态 | 安全不变量 |
|---|---|---|---|
| OEM-01 | rule v2.1, SDK 36, brand `SynthBrand`, product `SynthProduct`, manufacturer 含未允许字符的 sentinel | 若独立证据规则仅按精确 brand/product 命中：`PASS/DEVICE_BASELINE_VERIFIED`，另报 manufacturer 分类 `REDACTED_UNOBSERVABLE`，不声称 manufacturer 已验证 | stdout/stderr/state/data 不含 manufacturer sentinel；认证只引用精确合成规则 |
| OEM-02 | 同一 SDK/brand/product；manufacturer 安全 token `SynthOemA`，规则要求 `SynthOemA` | 命中；metadata 显示独立 safe token | brand 永不被填入 manufacturer 字段 |
| OEM-03 | 同上，manufacturer 为 `SynthOemB`，规则要求 `SynthOemA` | 不认证；不输出设备 baseline PASS | 不自动选择另一 manufacturer 别名 |
| OEM-04 | brand 含密码式 sentinel 或非法 UTF-8 | `BLOCKED/VERIFY_UNAVAILABLE`；仅固定分类 | 原始 brand、异常字节不进入 envelope/日志/异常文本 |
| OEM-05 | `Synth-Brand` 与 `synth brand` 同时被规范化成同键但无显式 v2 别名证据 | 规则加载/匹配拒绝歧义 | 不靠宽松去标点碰键 |
| OEM-06 | SDK 34 已认证，SDK 35 未认证但 brand/product 相同 | SDK 35 `UNVERIFIED_COMBO` | 不跨 API 继承 |
| OEM-07 | 旧 rule v1 已过期，v2 规范化算法改变 | 旧条目失效，未知版本不可解释 | 不原地改变旧键含义 |
| OEM-08 | brand `generic`、product `aosp_generic`，没有任何精确证据；model 看似某品牌 | `UNVERIFIED_COMBO`，不得从 model/manufacturer 猜 brand/product | 无通配/子串规则 |
| OEM-09 | 完整 CLI 对 SDK 37 输入上述身份 | `BLOCKED/20 UNSUPPORTED_OS`；无认证矩阵写入、无写入派发 | 同时检查 v2 Outcome、CLI stdout/退出码，不能只测 validator |

---

## 2. WifiInfo 解析：数值字段、IP 证据与设备组合版本化

### 2.1 实际可观测性

- **既有实跑：** G2 的 `cmd wifi help` 与 `cmd wifi status` 均为 `rc=20`、stdout 0 bytes、stderr 含服务不可用线索；没有拿到 `WifiInfo` 文本。见 `docs/phase1/g2-readonly-reopened-report.md:45-47`、`docs/phase1/evidence/g2-clue-probe.json:1`、`g2-raw-readonly-probe.json:1`。
- **仓库源码核对限制：** 仓内没有 AOSP `WifiInfo.java` 或 Android 17 `WifiShellCommand.status` 输出实现。既有官方资料只核对了 Wi‑Fi shell 的命令入口和帮助，并未包含 `WifiInfo.toString()` 的字段/顺序，见 `docs/phase0/evidence/official-sources.md:20-50`。本轮只读访问 Android Gitiles 与 GitHub AOSP 镜像均连接失败，故不能在这里声称已核对 Android 17 的具体 `networkId`/地址序列化。
- **因此待验证：** Android 17 确切字段名、network ID 等数值字段是否与地址同行、地址是点分 IPv4、裸 IPv6、`LinkAddresses` 还是其他表示，均需独立官方源码快照与授权研究机输出确认。

### 2.2 当前解析器的实跑风险

当前所有已认证组合都共用 `parse_wifi_status`，输入固定来自 `("shell","cmd","wifi","status")`，见 `src/adbflow/workflow.py:211-218`；解析只返回布尔快照，不把 SSID、BSSID、MAC、IP 原文带出，见 `src/adbflow/parsers.py:128-133`。脱敏目标本身正确，问题是判定语义。

本轮合成内存输入的实际结果：

| 合成输入特征 | 实际解析结果 | 判定 |
|---|---|---|
| 单行目标 SSID、BSSID、MAC、Network ID、RSSI、速率和 `IP: /192.0.2.10` | `associated_target=true, has_usable_ip=true, other_network_associated=true` | **高：** `SSID:` 第二正则从 `BSSID: 02:...` 尾部匹配出伪 SSID |
| 同样的数值字段但 `IP: /0.0.0.0` | `associated_target=true, has_usable_ip=false` | 普通十进制 Network ID/RSSI/速率没有单独变成可用 IP；但不能据此替代真实 AOSP 格式核对 |
| 当前目标为 `SYN-OTHER-NET`，另有扫描/可用网络行包含目标 `SYN-LAB-OPEN` | `associated_target=true, has_usable_ip=true, other_network_associated=true` | **高：** 全文搜索把非当前记录中的 SSID 当成当前关联，且当前流程先判 stable PASS |
| `IP: /0.0.0.0`，另行 `IP metadata code: 2001:db8::99` | `has_usable_ip=true` | **高：** 只要该行含 `ip` 且出现长得像 IPv6 的 token，即会当成地址，不要求它来自 IP 地址字段 |
| `IP: /0.0.0.0`，另行 `LinkAddresses: [2001:db8::10]` | `has_usable_ip=false` | 中：若新版本的地址只出现在未含字面 `ip` 的地址结构中会假阴性；这是格式依赖风险，实际 Android 17 待核对 |

代码原因：

- `_extract_ssids` 在全文上运行；第二个表达式 `SSID:\s*([^,\n]+)` 没有左边界，能命中 `BSSID:` 的尾部，且 `\s*` 可跨行，见 `src/adbflow/parsers.py:136-147`。
- `target_match` 只是“任一提取值等于目标”；`associated` 不要求该 SSID 属于当前 `WifiInfo` 记录，见 `src/adbflow/parsers.py:191-197`。
- `_usable_ip` 先按行筛选是否出现字面 `ip`，再在整行扫描点分十进制或冒号十六进制 token，随后用 `ipaddress` 排除 unspecified/loopback/link-local/multicast，见 `src/adbflow/parsers.py:150-170`。它没有区分地址字段、其他接口地址、元数据或 IPv4-mapped/bracketed IPv6。
- `stable_target` 只要求 enabled、目标匹配、有 IP；没有要求 `other_network_associated=false`，见 `src/adbflow/workflow.py:222-228`。`wifi.status` 先返回稳定 PASS，再才考虑 disabled/other，见 `src/adbflow/workflow.py:319-325`；`wifi.connect` 的 `ALREADY_SATISFIED` 也在 conflict 检查之前，见 `src/adbflow/workflow.py:373-383`。

**风险等级：高。** 当前可观测性在 G2 API 37 上为无；离线可证明解析器自身会把伪 SSID、宽泛地址 token 纳入判定。G2 真实 `cmd wifi status` 不可用，所以这些是合成输入下的实际算法缺陷与静态调用后果，不是对当前 G2 设备的 PASS 结论。

### 2.3 PASS、VPN 与门户必须分层

- 现有 PASS 的语义仅是 `ASSOCIATION_AND_USABLE_IP`，不是“无 VPN”“无门户”“公共互联网可达”或“Google 可登录”。见 `docs/phase1/human-in-loop.md:21`、`src/adbflow/workflow.py:319-325`。报告与消费方必须保持这个限定。
- `parse_connectivity_conflicts` 对任何非空文本默认 `false/false`，只识别当前几个英文子串，见 `src/adbflow/parsers.py:236-243`。本轮合成未知格式实际返回 `false,false`。若格式变化，这会从“未知”变成“明确无冲突”。
- `_conflicts` 只有在 open apply 未提前满足且未因目标无 IP 返回后才执行；见 `src/adbflow/workflow.py:373-383`。因此“当前目标已关联且有 IP + VPN/门户活跃”时不会自动写，这是安全幂等返回，但不能把 `ALREADY_SATISFIED` 解释为经过风险清除；Google guide 只依赖开关和 IP，没有检查这些冲突，见 `src/adbflow/workflow.py:496-501`。
- 建议 v2 定义三态风险观察：`CLEAR` 必须来自该 parser 版本明确的完整结束标记；`CONFLICT` 命中受支持的活跃记录；其余为 `UNOBSERVABLE`。开放自动路径只有在身份、目标、可用 IP 和风险都为明确值时才继续；风险未知必须阻断。`wifi.status` 可以如实报告“Wi‑Fi 关联层 PASS”，同时独立给出风险三态，禁止由该 PASS 推出全局网络清白。Google guide 若不能明确排除 VPN/门户，应增加独立阻断或明确保持“仅人工指引、网络能力未认证”，不能把 Wi‑Fi IP 当互联网可用性。

### 2.4 按获认证设备组合绑定的 parser

1. 认证条目除 OEM 规则外，绑定不可变的 `parser_id`、`parser_revision` 和适用证据（SDK、brand/product、OEM、Wi‑Fi 栈版本或经最小白名单观测的能力签名）。PASS 必须同时命中身份规则、parser 绑定和证据版本。
2. **不按 SDK 全局路由。** Android 17 不做生产映射；即便未来认证某台 API 37 设备，也只启用为其独立验证的 parser。同 SDK 的其他 OEM/Mainline 更新仍不继承。策略没有匹配项时返回不可验证/不认证，不做格式嗅探式回退。
3. parser revision 只接受自己版本声明的完整语法；不能以旧 parser 的子串规则“尽量解析”。未知额外字段：若版本证据允许为可忽略的已知字段，可忽略；出现第二组冲突 SSID/状态/地址、截断记录或未知结构则整次不可观测。
4. parser 选择来自受信认证配置，不来自 CLI、环境变量、设备输出中的自报版本或用户选择；更换 parser 必须新版本条目与独立证据。
5. `wifi.status`、apply 前后验证、manual、recover、guide 必须从同一当前组合解析器族取结果。不能回退到旧 parser、通用 SDK parser或“只要找到一个 IP 就过”。

### 2.5 夹具扩展（全为合成文档地址/本地管理 MAC/合成 SSID）

| 夹具 | 输入要点 | 预期输出 | 安全/状态不变量 |
|---|---|---|---|
| WIFI-01 | 恰当记录：目标 `SYN-LAB-OPEN`、`02:00:00:00:00:01`、`Network ID: 7`、COMPLETED、`192.0.2.10/24` | 版本 parser：`associated_target=true, usable_ip=true, other=false` | 旧 parser 不得把 BSSID 当 SSID；输出无原值 |
| WIFI-02 | 数值字段完整，但地址为 unspecified/link-local/loopback/multicast | `usable_ip=false` | network ID、频率、RSSI、速率永不充当 IP |
| WIFI-03 | 当前为 `SYN-OTHER-NET`，只在可用/扫描区出现目标 | `associated_target=false`、其他网络/明确当前网络状态 | 全文任一行命中目标不得产生 PASS |
| WIFI-04 | 地址字段为空，其他字段是 `IP metadata: 2001:db8::99` | `usable_ip=false` | 只接受已声明地址字段；不扫描整行 hex token |
| WIFI-05 | 版本语法确认 `LinkAddresses`，地址 `2001:db8::10/64` | 对应版本 parser 判 usable；旧版本 `VERIFY_UNAVAILABLE` | 只由绑定 parser 接受，不全局按 SDK 嗅探 |
| WIFI-06 | IPv4-mapped、带方括号、带 scope zone IPv6 | 仅该版本明确支持的表示判 true；其余 false/unavailable | 不靠正则“看起来像 IP” |
| WIFI-07 | 同一记录同时 enabled/disabled、两个当前 SSID、两个冲突地址 | `VERIFY_UNAVAILABLE` | 不取首个/最后一个，不输出原文 |
| WIFI-08 | 目标关联+IP，且分别给 VPN/portal 的完整 CLEAR、ACTIVE、未知格式 | 关联层 PASS 保持只证明关联/IP；风险观察分别为 CLEAR/CONFLICT/UNOBSERVABLE | 自动写入仅在 CLEAR；未知不得变 CLEAR |
| WIFI-09 | GMS 包存在、Wi‑Fi 目标/IP 存在，但 portal ACTIVE 或风险 UNOBSERVABLE，走 guide | 不产生互联网/Google 可用 PASS；按 v2 固定阻断或明确非认证引导 | 不把 `NETWORK_UNAVAILABLE` 反向等价于网络可达 |
| WIFI-10 | 两次采样仅一次目标/IP，或中途 disabled/其他网络 | 稳定谓词 false，不 PASS | 约束稳定窗，不能拼接不同样本字段造 PASS |
| WIFI-11 | 旧/新 parser 合成输出交叉喂给错误 revision | 不匹配 revision 即 unavailable | parser_id/revision 必须来自认证条目 |

---

## 3. 逐 operation 原因白名单：v1 事实、v2 修复与迁移

### 3.1 已签 v1 不应修改

`src/adbflow/contract_v1.json:2-4` 声明 schema 1.0 与冻结 `contract_id`；`src/adbflow/contract_v1.json:553-724` 是唯一运行时白名单；`docs/phase1/contract-v1.md:134-185` 是其生成文档。`UNSUPPORTED_OS` 在 JSON 中只列入 `check`（`:563-578`，尤其 `:572`），文档也只有 `check`（`docs/phase1/contract-v1.md:154`）；`wifi.status`（JSON `:579-595`）和 `google.guide`（`:656-672`）均无此原因。签名/证据链要求 v1 原字节保持不变；修改白名单、回写 G2 envelope 或把真实原因改写成旧白名单内原因都会破坏审计语义。

### 3.2 实跑输出已经违反 v1 验证规则

- `docs/phase1/evidence/g2-product-wifi-status.json:1`：operation=`wifi.status`、reason=`UNSUPPORTED_OS`、state=BLOCKED。
- `docs/phase1/evidence/g2-product-google-guide.json:1`：operation=`google.guide`、reason=`UNSUPPORTED_OS`、state=BLOCKED。
- 同一冻结源的 `check` 输出该原因且白名单允许，见 `g2-product-check.json:1` 与 `contract_v1.json:572`。
- `tests/validators.py:23-26` 会拒绝前两个 envelope；但运行路径没有在发 CLI 前执行它。`run_cli` 只把 `Outcome.envelope()` 序列化，见 `src/adbflow/cli.py:259-262`。
- **本轮离线实跑：** 读取三份既有 evidence、直接对照 v1 表，结果为 `check=true`、`wifi.status=false`、`google.guide=false`。这是可重复的静态证据与表对照，没有重写或重放设备命令。

运行时根因明确：所有目标 operation 经 `_identity` 都可抛 `ReadFailure(UNSUPPORTED_OS)`（`src/adbflow/workflow.py:194-196`），`execute` 把同一原因包进当前请求 operation（`:270-275`），而不查 `reason_allowed`。`contracts.py:45-47` 仅提供查询函数，序列化 `Outcome` 也未强制检查白名单，见 `src/adbflow/contracts.py:86-114`。

### 3.3 比 G2 三例更广的静态可达缺口

下表的“可达”来自本轮静态调用图核对，未在真机或写盘 Harness 中逐一触发；每一项都有当前源码路径。

| 运行时可产生但 v1 不允许的原因 | 可达 operation | 证据路径 |
|---|---|---|
| `UNSUPPORTED_OS` | `wifi.status`、`wifi.connect`、`wifi.manual`(completed)、`wifi.recover`(存在 pending 后)、`google.guide`、`google.verify`(completed) | 各 handler 调用 `_identity`：`workflow.py:309`、`:352`/`:360`、`:462`、`:479`、`:492`、`:518`；抛因在 `:194-196`。v1 仅给 `check` |
| `PRODUCTION_ADB_UNTRUSTED` | `check`、全部 `wifi.*` 的读取路径、`google.guide`/`google.verify`(completed)、`auth.register` | `_trust` 在 `workflow.py:174-178`；调用于 `:293`、`:307`、`:347`、`:460`、`:473`、`:490`、`:516`；`auth.register` 经 `_host_inventory` `:531`/`:255-259`。v1 仅给 `inventory` |
| `USER_CANCELLED` | `inventory`、`auth.register`、`wifi.manual`(completed)、`google.verify`(completed) | `_run`/`_check_cancel` 在 `workflow.py:130-160`、`:213-221`；host 与 completed 分支均可达。v1 这四项未列 |
| `AUTHORIZATION_EXPIRED` | `intent.dispose` | `_auth` 在 `workflow.py:122-128`，dispose 在 `:571` 调用；v1 `:718-723` 未列 |
| `DEVICE_LOCKED` | `intent.dispose` | `workflow.py:573` 持锁；v1 `:718-723` 未列 |

`wifi.manual` 的 waiting/cancelled/abnormal 和 `google.verify` 的 waiting/cancelled/risk_control/wrong_account 在目标探测前返回；但同一 operation 的 completed 分支可进入设备探测，因此这些原因必须按 operation 整体考虑，不能只测纯静态分支。`wifi.recover` 无 pending 时先返回 `NO_PENDING_INTENT`，存在 pending 后才读取身份。

**风险等级：高。** 当前可观测性：三例已实跑可见，其余是可达静态事实；没有证据表明它们已经在外部设备上发生，但测试/客户端不能把 v1 validator 全通过当作当前运行时真值。

### 3.4 v2 新修订、运行时强化和迁移

1. **冻结 v1，另立 v2。** 新文件、新 `contract_id`、新 schema major（如 `2.0`），由同一机器表生成 v2 文档；v1 JSON、生成文档、既有 G2 envelope 与认证矩阵原样保留。v2 中逐 operation 增加上表实际可达原因，同时保留“INVALID_REQUEST 仅全局解析拒绝”。不要用一次“全 operation 允许所有 reason”替代逐项语义审计。
2. **运行时强化分两层。** v2 启动/构建期从同一机器源加载原因表与 operation 映射，任何表/代码引用漂移即失败；每次序列化前验证结果属于当前 schema，若不满足，v2 只能输出固定、已允许的 `INTERNAL_ERROR` 模板（不带原原因、原文、异常文本）。`contracts.py:45-47` 的查询应参与生成路径，而不是只存在供 validator 使用。
3. **CLI/Outcome 必须成为测试对象。** 现有 `test_closed_tables_are_consistent` 仅检查表内自洽（`tests/test_contract_cli.py:13-27`）；服务测试的 `assert_outcome` 只对自己挑选的 allowed fixture 断言成员关系（`tests/test_workflow.py:22-33`），所以真实路径漂移不被发现。v2 用例必须从 fake transport 经 `AdbFlowService.execute`、`run_cli` 真正输出，再解析 stdout、检查退出码、stderr、文件/锁/写入派发，最后才让 validator 校验 CLI 实际 envelope。不能直接手造一个合法字典冒充运行结果。
4. **修订与切换原子化。** v1 运行时不通过环境变量“升级”单条原因；v2 以独立发布标识启用，一次调用只输出一个 schema major。切换清单明确列出消费者支持版本、v1→v2 新增 reason 集合、状态/退出码映射未变、旧 v1 证据保留为历史且其在 v1 下不合规的事实不再被测试抹掉。回滚是切回旧的冻结运行时/契约，不是把 v2 envelope 标成 v1。
5. **架构裁决不变。** v2 白名单修正只让“为什么阻断”真实、可验证；不会使 API 37 获得 `PASS`。在独立 G2 资源到位前矩阵仍为空，API 37 仍由 v2 正确表达为 `UNSUPPORTED_OS`。

### 3.5 假件边界用例（经 CLI/Outcome，断言合成 sentinel 零泄漏）

| 夹具 | fake transport/初始状态 | 期望完整 CLI 结果 | 额外不变量 |
|---|---|---|---|
| REASON-01 | SDK 37、UID 2000、认证矩阵按策略为空；对 `wifi.status`/`google.guide` 等已授权请求 | v2：exit 20，stdout 单行 BLOCKED `UNSUPPORTED_OS`，`write_dispatched=false` | 不把原因伪装成 `UNVERIFIED_COMBO`；无 mutation，无原始 getprop |
| REASON-02 | `verify_trust` 注入固定合成失败，触发 `check`/`wifi.status`/`google.guide`/`auth.register` | exit 20，BLOCKED `PRODUCTION_ADB_UNTRUSTED` | 无目标业务调用、无 mutation；异常文本 sentinel 不进 stdout/stderr |
| REASON-03 | 取消令牌在对应设备/host 命令前已取消；`inventory`、`auth.register`、manual completed、Google verify completed | exit 40，NOT_RUN `USER_CANCELLED` | 无 mutation、无成功观察；取消文本不回显 |
| REASON-04 | intent 存在、授权已过期，运行 `intent.dispose` | exit 20，BLOCKED `AUTHORIZATION_EXPIRED` | 原 pending 保持、无归档、无锁/目标写 |
| REASON-05 | 同一 intent/有效授权，OS 锁被另一持有者占用，运行 `intent.dispose` | exit 20，BLOCKED `DEVICE_LOCKED` | pending 字节不变，没有旧 intent 被处置 |
| REASON-06 | 随机注入非预期异常至 CLI 边界 | exit 30，FAIL `INTERNAL_ERROR`，固定模板 | 无异常、argv、环境、秘密；只能由 v2 自身安全模板发出 |
| REASON-07 | 未知字段/位置参数/密码样式字段 | exit 40，全局 `INVALID_REQUEST` | 零 ADB/锁/state 写；仍不在任何 executable operation 白名单 |

---

## 4. 固定只读探针、编码与脱敏边界

### 4.1 固定探针与最小读取面

| 用途 | 当前固定命令 | 代码/证据 | 最小化评价 |
|---|---|---|---|
| 主机 inventory | `version`、`devices -l` | `workflow.py:255-264`；`transport.py:159-164` 主机参数白名单 | 固定且主机级；不自动授权 |
| 身份 | `get-state`、`shell id -u`、六个指定 getprop/SDK | `workflow.py:187-205` | 不跑全量 `getprop`；只读固定属性 |
| Wi‑Fi | `cmd wifi help/status`、3 个固定 settings、`dumpsys connectivity` | `workflow.py:211-242` | 不跑 scan results/全量 Wi‑Fi dump；原始输出仅在内存解析为布尔 |
| 包 | 仅 `pm list packages` 加三个精确候选之一 | `workflow.py:244-253`、`parsers.py:19`、`:263-276` | 不跑无 filter 的全量包清单；parser 只保留三个精确名，其他名字丢弃 |
| 账号完成验证 | 仅 `dumpsys account --checkin` | `workflow.py:523`、`parsers.py:296-330` | 不调用普通 `dumpsys account`；parser 只返回 Google 类型计数，其他类型名/计数被丢弃 |

既有 G2 raw 证据只含固定命令、布尔/计数/安全分类与字节数，见 `docs/phase1/g2-readonly-reopened-report.md:52-54`、`:76-80`。G2 的 `dumpsys package` 回退也只针对三个候选，不输出全表；它不是当前 workflow 的常规路径。

**需要保留的限定：**

- `pm list packages <filter>` 仍可能把匹配该 filter 的其他包名送进进程管道；当前 parser 立即丢弃非三候选名。内存中的原始 `TransportResult.stdout` 不是“从未接收”，而是“不返回、不落盘、不记录”。
- `dumpsys account --checkin` 是跨所有 authenticator 的类型/数量 dump，不是只查询 Google 的 API；它不读取普通 dump 的账号名称，但原始管道仍可能含其他类型名，只能保留在受控内存并由白名单 parser 丢弃。G2 实际无 stdout，见 `g2-readonly-reopened-report.md:54`。
- `dumpsys connectivity` 原始输出可能包含网络细节；当前不输出、不保存，只保留冲突布尔。降低未来误读的关键是版本化语法与三态，而不是把原始 dump 写入证据。
- `SubprocessAdbTransport._validate_device_args` 只拒绝选择器，并未按命令白名单限制任意 shell 字符串，见 `src/adbflow/transport.py:150-157`。当前“固定探针”由 workflow 调用点保证，而不是 transport 强制保证；建议 v2 用不透明 probe enum/固定 argv，并在 transport 或 probe gateway 复核 allowlist，防止其他调用者复用 transport 扩面。

**风险等级：中（纵深防御增强项）。** 当前生产路径已经是固定命令；主要风险是原始管道内存/未来调用面扩大与格式误读，而不是当前输出把账号或全量包表回显。

### 4.2 编码、丢弃与多行边界实跑结果

| 情形 | 本轮内存实跑/静态事实 | 风险与建议 |
|---|---|---|
| 非 UTF-8/解码失败 | `clean_text` 使用 `decode("utf-8", errors="strict")`，异常返回 `None`（`parsers.py:23-30`）；合成非法字节实际被丢弃 | 已安全失败关闭；保持 |
| 合法 UTF-8 编码的 U+FFFD | 实际 `clean_text` 返回含替换字符的 8 字符文本，未丢弃 | **中：** U+FFFD 不能区分真实字符与上游替换损坏；v2 文本入口应拒绝 U+FFFD/非字符，不能让某 parser 忽略后继续成功 |
| ANSI/换行 | 先去 ANSI CSI，再把 CRLF/CR 归一成 LF（`parsers.py:14`、`:30`） | 格式化符可容忍；ANSI 不能被当作 PASS 依据，伪 `SUCCESS` 仍需状态证据（既有 `test_state_machines.py:130-135` 静态覆盖） |
| 多行/含糊记录 | 多行被保留；SSID 扫描不限定当前记录，第二正则无左边界且 `\s*` 可跨行 | **高：** 仅允许版本声明的记录结构；拒绝多个冲突当前值/不确定字段归属 |
| 输出上限/截断 | `_drain` 一旦总量超限标记 overflow，之后不保留任何 stdout 字节（`transport.py:267-296`）；本轮以 5000 字节/128 上限实际得到 `overflow=true, retained=0` | 已安全丢弃；workflow 把普通读取转 `VERIFY_UNAVAILABLE`（`:162-171`），写后证明不足转 `OUTCOME_UNKNOWN`/仅以同次可信终态 PASS（`:423-444`） |
| stderr | 只保留 `present`/权限标记，不保存正文（`transport.py:222-224`、`:248-264`、`:268-296`） | 原始错误不回显；权限标记扫描跨块保留边缘以覆盖分块 |
| 原始值泄漏 | `WifiSnapshot`/`AccountObservation` 等只含布尔/计数；`__repr__` 不持原文；设备只返回 alias/masked_serial/safe model；错误固定模板（`parsers.py:38-56`、`:127-133`、`:290-330`、`contracts.py:86-114`） | 现有十项纯测试实际通过；仍需全 CLI 假件证明所有新增 metadata 同样零回显 |
| 异常文本 | transport 创建异常丢弃原文（`transport.py:213-215`）；workflow `ReadFailure` 仅固定原因（`workflow.py:33-38`）；`run_cli` 非预期异常换固定 `INTERNAL_ERROR`（`cli.py:244-257`） | 设计正确；增加异常 sentinel 经真实 CLI 的用例 |
| raw serial / SSID / IP / MAC / account | v1 明确禁止出现在 observations/data，见 `contract_v1.json:751-780`；SSID 仅 echo-free stdin 内存比较，唯一开放 apply 底层 argv 例外见 `docs/phase1/contract-v1.md:50-56`、`cli.py:61-78`、`workflow.py:395-416` | 设计边界明确；用合成 sentinel 验证，不能以真实标识做“防泄漏”测试 |
| 单调 SHA 掩码 | `masked_serial` 是固定域 SHA-256 截断，`opaque_alias` 同法（`redaction.py:43-50`） | 不是 raw serial，但稳定可关联；报告/证据仍需最小化、授权 ACL 与保留期限，别称匿名化 |

### 4.3 账户与包的格式误读风险

- **账号 parser 过宽：** 任意一行 `字母数字标识:数字` 就能置 `generic_valid=true`，不要求 `Accounts:`/结束标记或被认可的 checkin 头，见 `src/adbflow/parsers.py:302-330`。普通 dump 的合成样例实际返回 `None`，已有正向边界；但 OEM 的错误/诊断行只要形如 `code:0` 和 `rc=0`，理论上会被当成可观测且 Google 计数为零，产生 `ACCOUNT_NOT_OBSERVED`。建议按已认证账号 dump 版本要求完整 checkin grammar/结束标记；歧义即 `VERIFY_UNAVAILABLE`。
- **包 parser 的“空集合”语义：** `pm list packages` parser 把空 stdout 当“存在性已知且三候选未出现”，见 `src/adbflow/parsers.py:263-276`。缺包时这是正确结果；若 OEM 以 `rc=0`、空 stdout、非空 stderr 返回“服务不可用”，transport 只记 `stderr_present`、workflow 仍接受 rc0，可能误报 `GMS_UNAVAILABLE` 而不是不可观测。建议版本化包 probe 要求受支持成功形状，或把非空 stderr 与无法确认的 `rc=0` 空输出分开；不能靠 stderr 原文分类。
- 这两项都不会把账号原值/包全表带出；风险是**可用性被误判成确定的零/缺失**。等级中。

### 4.4 不读秘密的离线验证方式与夹具

1. **纯 parser 层：** 直接传内存 bytes，只打印布尔、计数、长度/固定分类；不在测试名、断言消息、日志或报告中打印 raw fixture。用 `SYN-LAB-OPEN`、`192.0.2.10`/`2001:db8::10`、`02:00:...:01`、`SYN-PASSWORD-DO-NOT-ECHO` 等合成值占满 SSID/BSSID/MAC/IP/账号位置，断言 `json.dumps`、`repr`、stdout、stderr 不含 sentinel。
2. **固定命令面：** fake transport 记录 argv，断言只出现允许的固定命令；任何无 filter 的 `pm list packages`、无 `--checkin` 的 `dumpsys account`、全量 getprop/dumpsys wifi/scan 都令夹具失败。对包 fixture 混入合成非候选名，验证 parser 丢弃；对账号 fixture 只给类型/计数或普通 dump 的合成名称，验证仅计数或不可观测。
3. **真实管道但没有真 ADB：** 在独立离线测试进程里用合成 fake executable 向 stdout/stderr 注入非法 UTF-8、U+FFFD、ANSI、多行、超限、超时、分块权限标记与异常 sentinel；断言 pipe 限长、丢弃和输出零泄漏。本轮因该既有测试会写 fixture/log/临时状态，没有运行；见 `tests/test_subprocess_secret.py:29-83`、`:119-174` 作为未来扩展位置。
4. **全栈但无落盘秘密：** v2 测试应经 CLI+Outcome+fake transport，在测试专用临时沙箱只写合成状态并立即清理；用目录遍历断言无 sentinel。当前硬边界下不执行这一层。
5. 通信/调试日志关闭，不启用 ADB trace；不得把原 stdout/stderr 写入失败快照。若测试框架默认显示 raw diff，应先转换为允许的布尔摘要再断言。

建议新增夹具：

| 夹具 | 合成输入/动作 | 预期 | 安全不变量 |
|---|---|---|---|
| ENC-01 | 非法 UTF-8、孤立代理、合法 U+FFFD、NUL/非允许控制字符 | v2 parser 全部 `VERIFY_UNAVAILABLE`，无替换后成功 | 输出仅固定分类，不回显字节 |
| ENC-02 | 5000 字节输出、128 字节限长；含目标/密码 sentinel | `OUTPUT_LIMIT`、retained stdout 0、无 PASS；写后只能同次可信终态定论 | 临时日志也不含 sentinel |
| ENC-03 | 只含普通账号名称 dump 与形似 `code:0` 的非 checkin 输出 | 前者/v2 非完整格式均 unavailable，不误判零账号 | account 名永不进 stdout/repr |
| ENC-04 | 三固定包 filter，混入 `syn.unrelated.candidate`；另测 rc0 空 stdout+stderr | 只得到三候选存在性；不确定空响应不是缺包 | argv 永不省略 package filter |
| ENC-05 | 权限标记跨 4096 分块边界；stderr 装满 sentinel | `PERMISSION_DENIED`；raw stderr 0 回显 | 只有布尔标记/固定原因 |
| ENC-06 | raw serial、SSID、IP、MAC、账号、口令/token 均用不同 sentinel | 所有允许输出面零 sentinel | 测试报告也不记录 raw fixture |
| ENC-07 | 无 filter 包枚举、普通账号 dump、任意额外 shell 探针请求到 probe gateway | 在发出前拒绝 | v2 probe enum/allowlist；不依赖调用者自觉 |

### 4.5 无法在本轮验证的事项

- Android 17 上 `cmd wifi status` 的真实文本、numeric network ID 与 IP 字段布局；当前设备服务不可用，官方源码网络访问失败。
- OEM 在 Android 17 或未来认证组合上是否改变包/账号/连通性 dump、Mainline 更新后的 grammar、主用户/工作资料多用户差异。
- manufacturer/brand/product 是否可被伪造、认证键的硬件唯一性；最多是软件身份证据，不是硬件证明。
- 进程崩溃/核心转储或操作系统级内存取证中原始 SSID/账户是否可能残留；本轮代码只证明产品 stdout/stderr/持久状态/异常的边界。
- 任何真实正例、真实秘密防泄漏、实际开放网络/Google/Play 可用性；这些均需新授权资源、独立 QA 与人工窗口，不能靠本轮离线夹具替代。

---

## 给架构师、项目经理、workflow-automation-lead 的摘要与优先级

1. **P0｜架构师冻结裁决并明确 v2 路径：** 不改已签 v1，不认证 API 37；批准独立 v2 契约/runtime 迁移方案。v1 旧证据保留，但文档要显式承认 G2 两例在 v1 白名单下不合规。
2. **P0｜workflow-automation-lead 修运行时契约一致性：** v2 逐 operation 补上 `UNSUPPORTED_OS`、`PRODUCTION_ADB_UNTRUSTED`、可达的 `USER_CANCELLED`、`intent.dispose` 的过期/锁原因；用实际 CLI stdout/退出码作为验收，禁止只测手造 `Outcome`/validator。
3. **P0｜workflow-automation-lead 重做 Wi‑Fi 判定的输入范围：** 停止整段子串提取；把当前记录的 SSID/状态/IP 字段按 parser revision 精确解析，修复 `BSSID:` 伪 SSID与扫描行假关联；v2 必须让未知格式失败关闭。
4. **P0｜架构师 + workflow lead 冻结风险分层：** `ASSOCIATION_AND_USABLE_IP` 不推出无 VPN/无门户/可上网；connectivity 改三态，CLEAR 必须有完整受支持语法，unknown 不得用于自动继续或 Google 网络可用声明。
5. **P1｜架构师批准版本化 OEM 规则数据模型：** 精确 `(rule_version,sdk,brand_key,product_key)`，manufacturer 仅独立可选限定；不放宽白名单、不以 brand 代替，泛型/冲突/过期规则不认证。
6. **P1｜项目经理排独立 G2 研究资源：** 先取官方 Android 17 `WifiInfo`/shell 源码快照；若要任何真机结论，另排获准组合、隔离 AP、专用账号和独立 QA。项目经理应保留“未认证”发布口径，不把离线 parser PASS 写成产品支持。
7. **P1｜workflow-automation-lead 扩展按组合绑定的 parser registry：** 每个认证证据固定 parser id/revision；不按 SDK 全局猜，不做旧语法回退；新增复合、数值字段、IPv6、未知/冲突、portal/VPN 夹具及全栈零泄漏断言。
8. **P1｜workflow lead 加固文本与最小探针：** 丢弃 U+FFFD/非允许控制字符；收紧 account checkin/package 成功语法；把固定 probe 做成不可外扩的 enum/allowlist。继续禁全量包清单、普通账号 dump、scan results和秘密输入。

## 报告位置、基线、离线命令与边界回执

- **本报告绝对路径：** `C:\Users\admin38\orca\workspaces\AdbFlow\adbflow-android-compat-review\docs\reviews\adbflow-compat-followup-review-2026-12-28-c48299c.md`
- **核对过的 HEAD/分支：** `c48299c58f474eff25f66b1bd66ec9d958b2f40b` / `review/adbflow-compat-c48299c`；是 G2 冻结源码 `ee5e2ae1d0f594b8e2de267c02a95949b38f054f` 的后代，源/测试/工具/冻结契约相对该基线无 diff。
- **初始 git status：** `git status --porcelain=v1 -uall` 无输出（干净）。**最终：** 仅 `?? docs/reviews/adbflow-compat-followup-review-2026-12-28-c48299c.md`；`git diff` 为空，无既有文件改动。
- **本轮离线命令与实跑结果：**
  - `PYTHONDONTWRITEBYTECODE=1`、`PYTHONPATH=src` 下 `py -3 -B -m unittest tests.test_contract_cli.ContractTests tests.test_contract_cli.ParserTests -v`：Ran 10 tests，OK，exit 0；不创建状态、夹具或 `__pycache__`。
  - 纯内存读取三份 G2 envelope 对照 `CONTRACT["operations_reasons"]`：exit 0；`check=True`，`wifi.status=False`，`google.guide=False`。
  - 纯内存 `clean_text`/`_drain`/Wi‑Fi/连通性/账号/包 parser 断言：exit 0；非法 UTF-8 丢弃、U+FFFD 未丢弃、超限 retained=0；带 BSSID 的正常合成行 `other=true`；Network ID 等数值无点分 IP 时 `usable=false`；扫描行可致目标 `associated=true`；IP-like 元数据可致 `usable=true`；`LinkAddresses` 被旧 parser 忽略；未知 connectivity 返回 false/false；普通合成账号 dump 返回 None；非候选包被丢弃。
  - 只读公开源码访问尝试：`git ls-remote` Android Gitiles 连接失败；`curl` GitHub AOSP 镜像退出 35。无下载/落盘源码，相关格式结论保持“待验证”。
- **边界回执：** 未修改生产源码、`src/`、`tests/`、冻结契约、认证矩阵、独立 QA、实现文档、README 或任何既有 G2 证据；未 commit/push、未构建/安装、未执行 adb/产品 CLI/raw 真机探针、未操作设备或账号/Wi-Fi，未访问 TimePrice 或其他项目/工作树。唯一新增写入是本报告文件。
