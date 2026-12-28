# AdbFlow 阶段 1 实现与 G1 验收报告

访问/执行日期：2026-12-28（Asia/Shanghai，UTC+08:00）。本报告区分已执行主机事实、仅假件证明的 G1 行为，以及尚未授权/资源不足的 G2 真机矩阵。不得把后两者写成真实支持。

## 结论与冻结范围

- 独立 CLI、标准库运行时、封闭契约、授权元数据、canonical OS 锁、无秘密写意图、有界子进程、脱敏解析、Wi-Fi 状态机、人工报告与 Google 只读观测已实现。
- G1 纯假件/临时夹具及真实子进程假可执行夹具全量通过；三个故意缺陷变异体均被测试杀死。
- 生产工具在本机只执行了主机级 `adb version` / `adb devices -l` inventory：返回 `PASS/0 INVENTORY_OBSERVED`，但本次可见设备项为 0；未登记授权、未向任何设备发命令。
- G2 真机矩阵、真实开放 Wi-Fi apply、真实 WPA2/WPA3/Google 人工窗口均未执行。仓内冻结认证矩阵为空，真实 API/OEM 组合必须 `BLOCKED/20 UNVERIFIED_COMBO`。
- Android 11–16 / API 30–36 是候选池。只有 G2 单独批准、实际验证并把证据加入冻结矩阵的组合才可宣称有限支持；当前没有这样的真实组合。

## 唯一契约与纠偏记录

机器权威规范是 [`src/adbflow/contract_v1.json`](../../src/adbflow/contract_v1.json)，可读完整索引是 [`contract-v1.md`](contract-v1.md)。它列出 14 个 CLI 唯一写法到 14 个 JSON `operation`、每命令独立选项 schema、六种可执行 mode、46 个可达 reason（含唯一全局解析原因）、每命令状态白名单、完整 envelope/data/意图子 schema与确定转移。

- `ae8b95291df44c64c058352293e536d8ee36defd` 是首版文档 checkpoint；独立 QA 指出 8 类可判定性歧义后已由 `f526ca8b857b11502c996efeef20d95fd9ab65e5` 取代，不是候选冻结 SHA。
- 初始未提交实现草稿中的单一 `changed`、点号 CLI 双轨、跨文件/跨调用 `network_ref` 等旧方向在运行时代码提交前撤回。运行时提交 `b690de7f60107473ad65cf78658e6f7196ba5aaa` 的契约已把 `lock-wait-ms.forbidden_when` 统一为条件数组，并把上述封闭项和实现一并冻结。
- `changed` 永不输出，改为 `write_dispatched` 与 `observed_transition`。CLI 只接受空格分层子命令，JSON 只输出点号 `operation`，一条唯一映射；未知字段/模式/命令/别名一致拒绝。
- 全局解析失败不在任何 executable operation 原因白名单中，而使用完整、无歧义的 `operation=invalid_request, mode=invalid_request` envelope，零 ADB、零锁、零状态调用。
- 已删除故意不可达的 `UNSUPPORTED_SCOPE` 与 `AUTH_REJECTED`。受保护自动路径固定 `CREDENTIAL_CHANNEL_UNAVAILABLE` 并指向人工；人工观测不符固定 `VERIFICATION_MISMATCH`，不虚构口令归因。
- README 已删除旧 DPAPI 存密钥、自动 WPA2/WPA3 与自动打开 Google 入口方向；阶段 0 文档保持原样。

## 实际功能

### CLI 与结果事实

入口：`python -m adbflow`；[`pyproject.toml`](../../pyproject.toml) 声明标准库包、无 runtime dependencies 与可选 `adbflow` console script。未执行安装、未下载依赖或启动服务。

五状态与退出码唯一映射：`PASS/0`、`MANUAL_REQUIRED/10`、`BLOCKED/20`、`FAIL/30`、`NOT_RUN/40`。`ok` 仅 PASS 为真；`error.code == reason_code` 且正文是规范固定模板。`OUTCOME_UNKNOWN` 只可 BLOCKED，`verified=null`，`next.action=wifi.recover`、`automatic=false`。只读超时/不可观测为 BLOCKED，只有可信矛盾/明确拒绝为 FAIL。

成功谓词：inventory 实际枚举；check 仅授权身份一致且命中认证矩阵；Wi-Fi 需目标 SSID 关联与可用 IP 在同次或状态调用内稳定；Google PASS 仅当前目标 Google 类型计数为正且 scope 为 `ACCOUNT_PRESENCE_ONLY`。exit 0、initiated 字样、普通 Activity、包存在或一次设置页打开都不构成其他谓词。

### 传输、授权、状态目录与锁

- 生产只使用固定 `C:\Program Files\Adb\platform-tools\adb.exe`，本机 pin 为 ADB 1.0.41 / 37.0.3-16887417、8,659,608 bytes、SHA-256 `bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee`；每次调用边界验 hash，不需要也不允许 `--adb`、PATH/cwd/env 切换。
- 子进程用结构化 argv、无 shell、固定 timeout、取消轮询、stdout 上限与排空 stderr。stderr 原始内容不进入返回值，仅有 presence/固定权限分类。`ANDROID_SERIAL`、`ADB_SERVER_SOCKET`、`ADB_TRACE` 不进子进程；保留文档化 USB key 的 `ADB_VENDOR_KEYS` 与 OS 必备最小环境。标准 adb 自动拉起/复用本地 server 可接受；产品无 start/kill/restart/reconnect server 调用。
- 授权记录位于当前用户 known LocalAppData 下的 `AdbFlow/phase1`，用固定 `C:\Windows\System32` whoami/icacls 将目录 ACL 保护为当前用户，读/写原子文件并拒绝 junction/reparse/symlink。生产无状态目录覆盖参数或环境变量。真实 register 需 exact serial 在 host inventory 中 `state=device` 且为保守 USB serial；但本阶段没有登记真实设备。
- 锁名是域分隔 SHA-256(namespace + `usb` + raw serial bytes)，不取 model/product/transport_id。应用进程 mutex + Windows `CreateFileW` share mode 0 / POSIX flock 独占句柄；无 TTL/PID 抢锁/删除；句柄关闭或进程死亡由 OS 释放。
- 写前原子意图只含 schema、canonical key、operation、UUID、phase、UTC 时间；不含 SSID/口令/输出/账号。锁释放与归档不混淆；recover 与已有 pending 的 connect 只在可信只读满足时归档为本地历史，`write_dispatched/observed_transition` 均保持 false。显式 local disposition 持锁归档。

### Wi-Fi 与 Google

`wifi status`、开放 apply、protected manual completed、recover 的目标 SSID 每次经受限无回显 stdin/TTY 进入同进程内存，至多一次且不跨调用保存。AdbFlow 自身的 CLI argv、环境、stdout/stderr、日志、JSON、状态、证据、临时文件和磁盘中原始 SSID 均为零值。唯一例外是同次无口令开放 apply 为底层结构化 ADB 子进程及远端 `cmd wifi connect-network <ssid> open` 目标参数提供 SSID；工具不得复制到其他子进程 argv、环境、日志、结果或落盘面。WPA2/WPA3 不向 ADB 发送原始 SSID 或口令。开放路径仅支持可直接结构化传递的短安全字符集；不适用的名称安全拒绝。每次 apply 在锁内做身份/权限/help、稳定安全基线、VPN/代理/portal/其他网络/关闭/飞行模式冲突、开放 network 本地 HMAC 批准绑定；全部通过后即时再次检查授权，arm 意图，只派发一次并作同次两次只读终态验证。无公共互联网可达性冒充。

`wifi connect --security wpa2|wpa3 --mode apply` 在读取任何秘密和 ADB 前为 `BLOCKED/20 CREDENTIAL_CHANNEL_UNAVAILABLE`。`wifi manual` 只送静态指引或处理固定人工枚举；只有 completed 运行新的目标只读观测。PASS 不宣称保存/自动复用。

Google guide 只读候选 GMS/GSF/Vending 包与当前可用 Wi-Fi，不打开界面。verify 的 waiting/cancelled/risk_control/wrong_account 零目标探测；completed 只走固定候选包与 `dumpsys account --checkin`，普通 `dumpsys account` 永不调用。解析只累计白名单 Google 类型，抛弃所有其他类型/名称；无前后 baseline、delta 或工具新增账号结论，无 OTP/token/截图/OCR/点击入口。

## G1 验证结果

全量命令（`PYTHONPATH` 指向仓库 `src`）：

```powershell
py -3 -m unittest discover -s tests -p 'test_*.py' -q
py -3 -m compileall -q src tests tools
py -3 tools/mutation_checks.py
```

不可变 e0adbd6 基线实跑 rc=0、共 **82 tests**、skip=0，原始结果保留于 [`evidence/g1-results.md`](evidence/g1-results.md)。独立 QA 对 e0adbd6 给出 DO_NOT_SIGN 并指出 D-QA-G1-01/02 两项 Major 后，ee5e2ae 修复复跑为 **84 tests**，结果保留于 [`evidence/g1-remediation-results.md`](evidence/g1-remediation-results.md)。随后真实 G2 只读 QA 指出 `wifi.status`/`google.guide` 的原因边界不符合 e0 operation 白名单，新候选最窄修复后最终复跑 rc=0、共 **85 tests**、skip=0；`compileall` rc=0；三个变异体全部 `KILLED`。当前结果见 [`evidence/g1-reason-scope-results.md`](evidence/g1-reason-scope-results.md)，F01–F17 映射见 [`g1-matrix.md`](g1-matrix.md)。

G1 覆盖包括：唯一契约与嵌套 schema、所有非法/多项/空/位置/凭据输入零调用、五码与原因、dry-run 零 ADB/锁/状态/ stdin、授权与写前失效、离线/未授权/旁观者、吊销、开放状态机全部主路径与冲突、exit0 不跳过验证、写前/写后取消/超时/断连、最多一次只读重查、权限/异常/截断/ANSI、人工四报告、Google 五报告与不可观测、pending 形成的跨调用阻断与本地归档、真实子进程的参数/管道/超时/输出上限/环境、跨进程锁/并发/强杀、当前用户 ACL/防 junction、合成 sentinel 在 argv/环境/stdout/stderr/JSON/临时状态零明文。

### e0 后独立 QA Major 修复与复验

- **D-QA-G1-01（F06）**：`initiated=true` 且已持久化 dispatched intent 后，同次只读终态观测无论因断连、超时、取消、输出上限或不可解析而失败，不再降级为 `VERIFY_UNAVAILABLE`；统一返回 `BLOCKED/20 OUTCOME_UNKNOWN`、`write_dispatched=true`、`observed_transition=false`、`verified=null`、单一 pending intent 和只读 `wifi.recover` next，不重发。写前取消（transport 明确 `initiated=false`）仍为 `NOT_RUN/40 USER_CANCELLED` 并归档 aborted。
- **D-QA-G1-02（F17）**：`google.guide` 的 `GMS_UNAVAILABLE`、`NETWORK_UNAVAILABLE`、`GOOGLE_HUMAN_GUIDANCE_REQUIRED` 三个分支均删除 `data.packages`，统一 `data={}`；仅在 e0 已允许的 `observations` 白名单保留最小包存在性/网络布尔。测试验证器现在按 `operation_data` 强制每命令 `data` 键集合，防止其他未允许位置回流。
- 修复只改运行时两个状态机出口及测试/验证器，并追加本复验文档；`contract_v1.json`、README、`certified_combos.json` 与 e0 G1 原始结果不变。G2 真机仍暂停，原阻塞窗口证据保留，不因本次 G1 代码修复而放宽。

### 真实 G2 QA No-Go 后原因边界复验

- 真实 `wifi.status` 与 `google.guide` 的身份预检 API37 越界原先由同一 `UNSUPPORTED_OS` 异常直接输出，但这两个 operation 的 e0 原因白名单不含它。新 `_preflight_identity` 仅让 `check` 继续 `UNSUPPORTED_OS`，其余进入身份预检的 operation 映射其已允许的 `UNVERIFIED_COMBO`，并由 `reason_allowed` 守卫；没有全局改写。
- 离线 API37 回归审计 `wifi.status`、`google.guide` 以及同根因的 connect apply、manual completed、recover pending、google verify completed；均 BLOCKED/20、零写入/零转移、data 封闭为空，pending 保持不变。详见 [`g2-reason-scope-remediation.md`](g2-reason-scope-remediation.md)。
- 这轮没有重新执行真实 G2 命令；`c48299c` 窗口观测保留为旧候选历史，等待新干净 SHA 后由 QA 独立复验。契约、README、认证矩阵和 seam 未改变。

## 真机与资源事实

已执行且允许的主机级事实：

| 项目 | 脱敏实际结果 |
|---|---|
| 时间 | `2026-12-28T08:42:17Z`（本地 16:42:17 +08:00） |
| 固定 ADB | ADB 1.0.41 / 37.0.3-16887417；SHA-256 pin 验证一致 |
| 生产 inventory | `PASS/0 INVENTORY_OBSERVED`；`verified_scope=HOST_INVENTORY`；rc=0；`write_dispatched=false` |
| 当前可见设备 | `data.items=[]`（本次 0 台） |
| 目标命令 | 0；没有授权登记、没有精确 serial 目标调用 |
| 原始敏感值 | 证据只有工具已脱敏 stdout JSON；无原始 serial/SSID/BSSID/MAC/IP/账号/口令/OTP/token |

原始工具 envelope 保存在 [`evidence/production-inventory.json`](evidence/production-inventory.json)，主机版本/pin 摘要见 [`evidence/adb-host-readonly.md`](evidence/adb-host-readonly.md)。本次 0 台与此前阶段 0 的可见事实不冲突：设备连接状态可随时间变化，不能由历史在线推断本次授权。

后续 G2 首轮只读窗口（2026-12-28 17:00 +08:00）的冻结生产 inventory 再次得到空清单，固定受信主机复核也为 0 台；按门禁零授权登记、零目标调用、零写入，单独记录于 [`g2-readonly-report.md`](g2-readonly-report.md) 与 `evidence/g2-*.json`。该阻塞不改变上面 G1 已核实事实，也未修改冻结候选或认证矩阵。

设备在 17:53 +08:00 窗口重新可见后，已按新的本次 inventory 脱敏身份登记 `phase1-readonly` 授权并完成产品/原始只读探针：真实设备为 Android 17/API 37，产品三只读操作按冻结契约 BLOCKED `UNSUPPORTED_OS`；Wi‑Fi framework 与 GMS/checkin 服务不可观测。完整事实、矩阵与证据见 [`g2-readonly-reopened-report.md`](g2-readonly-reopened-report.md)。仍无真机写入、无认证矩阵修改；此前不同设备标识的窗口记录继续只作历史。

22:00 +08:00 新接入的范围内 API36 样机窗口只运行冻结产品只读入口，未获 raw 探针授权：`check`、`wifi status`、`google guide` 均为契约允许的 `BLOCKED/20 UNVERIFIED_COMBO`，人工 waiting 为检查点，intent 始终为空，未连接/登录/写入；主机清单中另一台 M3 仅解析排除。当前样机事实、产品 envelopes、资源缺口见 [`g2-api36-readonly-report.md`](g2-api36-readonly-report.md)。认证矩阵和已签 G1 源候选保持未改。

## 支持与 NOT_RUN 矩阵

| 范围 | G1 假件 | 真机结果 | 当前可宣称 |
|---|---|---|---|
| 固定主机 ADB 枚举 | 真实有界 subprocess + 假可执行夹具通过 | inventory PASS，本次 0 设备 | 仅该主机 pin/枚举行为 |
| Android/API/OEM 目标 baseline | 合成认证组合可 PASS | 未运行；冻结矩阵为空 | **NOT_RUN/UNVERIFIED_COMBO**，无真实组合 |
| 开放 Wi-Fi apply | 合成全闭环 PASS；冲突/未知/假成功全部负例 | 未运行；无可见设备、无经批准隔离无门户 AP、无 G2 授权 | **NOT_RUN**；不宣称支持 |
| WPA2/WPA3 自动 | apply 固定安全拒绝，零 ADB | 不适用；绝不自动输入口令 | 只宣称安全拒绝策略 |
| WPA2/WPA3 人工只读验证 | completed/其他枚举与错误口令负例通过 | 未运行；无设备/人工窗口/批准 AP | **NOT_RUN** |
| Google 静态 guide/verify | 五枚举、包缺失、checkin 不可观测/零账号通过 | 未运行；无专用 GMS 样机/测试账号/本人窗口 | **NOT_RUN**，无账号可用性宣称 |
| 保存后自动复用 | 明确不观察/不宣称 | 未运行 | **NOT_RUN** |

## 最小人工窗口与资源请求

当前没有已登记设备，因此不启动人工步骤，也不在聊天/报告请求任何口令、OTP、恢复材料或账号地址。后续若要解除 NOT_RUN，由协调者先冻结 G1 候选 SHA 并另行确认 G2 授权/资源：

1. 一台当前 `state=device` 的授权本地 USB 样机及精确 serial；只在真实 inventory 可见后由操作者受限登记，证据只保留掩码。一次本人解锁与手机端 Android/许可确认窗口用于真实只读预检；注册不会把在线自动变成授权。
2. 一个明确批准为隔离测试、无强制门户的开放 AP 及现场归属/批准证据；由操作者本地 `auth approve-open` 将 SSID 只经 stdin 转为 HMAC 绑定，证据不存原始 SSID。不得扫描后自选公共开放热点，不为测试改主机热点/路由器。
3. WPA2/WPA3 人工路径需要独立的批准测试 AP、本人手机系统界面输入窗口与明确的 completed/cancelled/abnormal 报告。口令仅在手机 UI，工具从不接收。
4. Google completed 路径需要专用 GMS 样机、批准专用测试账号、本人在手机的登录/验证/风险处理窗口及独立保存行为见证。无风控试探、无个人/生产账号、无 OTP 传递。

## 已知限制与残余

- 所有 Wi-Fi/Google/API/OEM 解析与状态机只在假件和真实有界 subprocess 夹具上通过；没有 OEM/AOSP 真机观测，帮助文本、status、connect 参数、account checkin 与冲突字段的 OEM 变化须在 G2 逐组合冻结，不能由 API 数字外推。
- 冲突检测保守：连接状态/SSID 无法可信分派时宁可 VERIFY_UNAVAILABLE/STATE_CONFLICT；VPN/portal/代理线索只把最小布尔值带回，仍可能对 OEM 字段产生安全误拒，不会为通过而放宽自动写入。
- 当前开放 SSID 是可直接由结构化 ADB shell 参数传递的受限字符集；含 shell 特殊字符、空白或过长名称不会自动转义或静默降级。
- Google guide 只报告包存在性，版本字段在未观测时为 null；账号类型计数仅存在性，不推出 Play/Chrome/同步或认证完整性。
- 固定 ADB pin 是本机候选 SHA；ADB 自动更新后 hash 不匹配会 BLOCKED PRODUCTION_ADB_UNTRUSTED，重新冻结需审批。没有新增主机服务或第三方包。
- AdbFlow 锁只约束 AdbFlow；其他工具或人工直接 ADB 操作可绕过，真实窗口内须禁止并发外部调试。OS ACL/原子文件防链接逃逸在 G1 已测；G2 仍应保留原始 crash/sentinel 审核。
- 无真实 G2 证据，认证矩阵为空；任何真实设备上的目标命令当前都将保守 BLOCKED，而非伪 PASS。

## 提交与边界确认

- 分支：`work/adbflow-phase1`；基于阶段 0 HEAD `81b83c1f993e20f72cc43910bc5c1816d7dfd841`。
- 本地提交：`ae8b952`（初始文档，已取代）、`f526ca8`（QA 勘误规范）、`b690de7`（实现/G1/契约规范化）、`629fb56`（补封闭已派发后的验证取消为 OUTCOME_UNKNOWN，并排序本地批准 refs）；本报告与证据在后续文档提交后形成最终交付 HEAD，最终 SHA 由协调者回报记录，不在提交内容中自引用。
- `docs/phase0` 未修改，`git diff 81b83c1... -- docs/phase0` 为空；`main` 仍在 `ae1a4a30d1c886d9e677f539ace6fee41b174d05` 且干净，本工作未改 main、未 push。最终以只读 `rev-parse/status` 再次确认 adbtool HEAD=`e589513e66958a6a396cb7ceebe7f93f113f8016`、status 为空；本阶段无 adbtool 构建、测试、修改或调用。TimePrice 未访问/未运行，所有 purpose/批准登记均排除它。
- 本阶段没有真实授权元数据或 pending intent；主机 inventory 创建了默认空状态目录，无目标秘密或证据外原始输出。所有仓内证据是工具已脱敏 JSON/固定模板/合成 sentinel 测试声明。
