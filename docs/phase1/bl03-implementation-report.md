# BL-03（Item102）M1–M8 复核修正报告

分支：fix/adbflow-bl03-auth-contract
基线：90c5b5f0fec5406e94a8342a12598a680a63aec1
上一候选：88325be26e4ac4e883e87a5e714b269e96f116ed（按独立审阅意见修正，不再作为可合并证据）
最终 HEAD：见提交后的 worker_done --report-path

状态：已修正并提交独立重审，不声称审阅通过或可合并。独立 QA 仍为 PENDING_NOT_SIGNED；未获真机、真实 ADB、网络、凭据、认证或 API37 生产放行。权威 contract_v2.json、schema、生成文档、冻结 v1、QA 与其它分支均未修改。

上一报告的实测数字及关于真实取消、USB、DACL、epoch 根证据的表述由本报告和本次提交取代。旧 88325be2 只保留作发现问题的历史候选。

## M1：失败信封与 pending 身份

- workflow 的出站构造器在产生派发 Outcome 前强制检查规范 UUIDv4；write_dispatched=true 行缺有效 intent id 时直接 StateSecurityError。派发尝试前保存真实内存 armed ID、原设备与 attempt 事实，外层故障仍可携带完整核心事实。
- runtime_contract 的失败模板仅在存在有效原 pending id 时选择 write=true 的 OUTCOME_UNKNOWN；无 pid 或坏 pid 的非法 write=true 输入只输出 INTERNAL_ERROR、write=false、verified=null、pending=null。模板返回前再次执行生产校验。
- CLI 最终字节先经生产校验和序列化；lookup、validator 或 serializer 故障依次降级为已验证 INTERNAL_ERROR，最后使用不调用可替换序列化器的封闭 ASCII JSON 模板。有效 dispatched 事实不会被伪造 UUID、回滚成 PASS 或输出非法二次错误。
- BL-02 补偿接口：合法补偿性 INTERNAL_ERROR 若已成功归档 aborted intent，可在 wifi.connect/INTERNAL_ERROR 下保留规范 archived ID 和 pending_count=0。失败模板不再剥掉合法 history ID；非法 write=true 缺 pid 仍不能借该规则输出。
- 证据：tests/test_failure_envelope.py 覆盖缺/坏 pid、坏 mode/reason/device/data、lookup/serialize/json 故障最终字节与补偿 archived ID；生产 validator 与独立 oracle 均重新校验。

## M2：UNKNOWN、完整性与写后终态

- WifiSnapshot 区分 observable、intermediate 与完整终态。ASSOCIATING、scanning/authenticating、COMPLETED 但无可用地址或地址字段缺失均为 UNKNOWN，不再落为 mismatch/verified=false。只有明确 DISCONNECTED、其他完整终态可形成可信否定；写后捕获 OBSERVATION_UNAVAILABLE 时返回 OUTCOME_UNKNOWN/null、write=true、pending dispatched 保留，不归档。
- proxy 仅在显式 null、:0 或 0 时为 CLEAR；空串和异常文本为 UNKNOWN。connectivity 必须同时给出 network transport、VPN CLEAR/ACTIVE 与 portal CLEAR/SUSPECTED 完整字段；旧单行最小响应、部分或含糊文本不再作为 CLEAR。
- pm presence 不再把空列表或噪声当作 GMS 缺失；只有有效非空 package listing 且目标包不在其中才是可信否定。空 pm、空 proxy、不完整 connectivity 端到端均返回 OBSERVATION_UNAVAILABLE/null、零写。
- 证据：tests/test_bl03_v2.py 覆盖写后 ASSOCIATING/no-IP 两变体与空/不完整辅助证据端到端测试；既有一致、异常、截断测试继续经独立 v2 oracle。BL-01 完整 parser 最终整合后仍须满足同一三态规则。

## M3：真实入口取消

- CLI 在服务执行窗口安装并恢复实际 OS signal handlers：SIGINT、SIGTERM，以及 Windows SIGBREAK。handler 只设置服务原有 cooperative CancelToken；transport 在 Popen 前再次采样，运行中协作停止并区分 initiated。
- 真实子进程测试以 CREATE_NEW_PROCESS_GROUP 启动 CLI，向其发送 CTRL_BREAK_EVENT（POSIX 分支为独立 session 的 SIGINT），使用假 transport 的协作 poller。Popen 前取消为 USER_CANCELLED/NOT_RUN、verified=null、write=false、mutation=0；fake Popen 成功后取消为 OUTCOME_UNKNOWN/BLOCKED、verified=null、write=true、observed_transition=false，pending 为 dispatched 且 ID 一致。
- KeyboardInterrupt 也有结构化出口：九个允许操作给 USER_CANCELLED/null，其它操作给 INTERNAL_ERROR，均经 schema/行 oracle。只有 contract reachability 的九个操作进入 USER_CANCELLED。
- 证据：tests/test_cli_cancel.py；真实 Windows 信号两项及 Keyboard 测试连续五轮通过，单轮三项约 1.3–1.5 秒。协作 poller 的 20ms 采样避免 Windows 把 handler 延迟到长阻塞返回后执行的测试竞态。

## M4：单调 revocation epoch 根

- 授权记录之外新增同 canonical key 的高水位锚 auth/<key>.anchor.json，只含 canonical key、revocation_high_water、authority_generation 和 canonical authority-record SHA-256，不含 raw serial。
- 同一 OS lock 下 RMW 比较记录 generation 与锚 generation；先原子提交 authority record，再提交 anchor，重读记录、锚和 digest 后才确认。新 generation 必须恰为 +1，新 epoch 不得低于锚；低值、缺锚、digest/纪元不一致、损坏或二次 rename 失败均 fail-closed。
- revoke 一次提交 max(record epoch, high-water)+1；重复 revoke 不再递增。旧合法 authority JSON 被恢复而 anchor 仍为高水位时，前检 INTERNAL；Popen 后恢复旧合法记录或损坏 epoch 为 UNKNOWN/null、dispatched pending，不归档。
- Popen 后 snapshot 与 expected epoch/generation 对账：相等正常；更高且 generation 同步前进的可信 revoke 只阻断未来写，保留既定写派发主结果；更低、同 epoch 漂移 generation、缺 authority 或无效 epoch 均 UNKNOWN，不归档。
- 证据：tests.test_bl03_v2 的真实子进程多 revoke 恰单增、register/revoke、approve/revoke、真实锁前检、Popen 后合法高 epoch、旧档 rollback、anchor os.replace 故障、ownership、真实 Windows CloseHandle 故障与清理隔离。

## M5：主机 USB 证据与 device

- 基础 device 构造器不再依据 serial 字面量构造 USB device；pin、auth、pre-cancel、CLI dry-run、error 路径无物理证据时 device=null。dry-run 只保留 PLAN_ONLY/null，不宣称 USB。
- 设备对象构造器只接受带安装密钥 mask/alias 与 transport=usb 的受信 authority metadata；生产 auth.register 只有在受信 host version/trust、devices -l 单一合法 usb:、state=device、canonical serial 且精确匹配后，才持久 host 证据并返回 USB device。
- 主机 inventory 继续拒绝 emulator、mDNS、IP:port、缺失/冲突 usb 与不可信字段；inventory envelope 使用进程内 ephemeral HMAC 映射，不写 read-only state。
- 证据：tests/test_bl03_v2 与 test_contract_cli 的正反 USB/device 测试；九 pin 失败均 device=null、零写；dry/protected 不误 pin。

## M6：Windows DACL、owner 与重开

- state ACL 读取通过 WinAPI 同时取得 owner 与 protected DACL，规范化 SID alias。strict 条件为 owner 等于当前用户、DACL 受保护、恰有当前用户 OI/CI Full，且全部 ACE 只含当前用户及受控 OS principals（SYSTEM、Administrators、Owner Rights）；额外 allow/deny SID 记录为不受控。
- 非 strict 时先 /setowner 当前 SID，再 /inheritance:r、对不受控 allow/deny 分别 /remove:g 或 /remove:d、当前用户 /grant:r 重建；完成后重读 owner/DACL 全量确认，失败即 StateSecurityError。已 strict 的 reopen 不调用改写工具。
- 证据：tests.test_bl03_v2 在真实 Windows 临时目录预置 S-1-1-0（Everyone）OI/CI Full，SecureStateRoot 后严格状态为真且 allow/deny 无 Everyone；禁止 subprocess 改写后 reopen 仍成功并保持 strict。
- 合并注记：根祖先 identity、junction/reparse、relative no-follow 与目录创建竞态由 BL-02 分支 8cb13cb6 的 SecureStateRoot 修复承接；本分支不复制第二套根身份实现。最终集成以 BL-02 根实现叠加本分支 DACL owner/ACE 强化，再重跑 Everyone、owner、重开与替换矩阵。

## M7：无 raw serial 的 auth 与安装密钥映射

- authority record 只存 canonical_device_key、受控 opaque alias、keyed masked serial 与非身份元数据，不再存 serial；anchor 也不含 raw serial。register 请求中的用户 alias 只做语法校验，不落盘；持久 alias/masked 由 auth/authority-map.key（每次安装随机 32 字节，current-user state ACL）HMAC 派生。
- 持久 env/device、auth 输出与 history 使用 keyed 值；inventory 等非持久输出用进程内随机 key HMAC，替代旧公开截断 SHA prefix。unsalted canonical key 仅按冻结公式用于内部路径和契约要求的 pending key，不用于公开 mask/alias 反推。
- 证据：tests.test_bl03_v2 两独立安装对同一 serial 得不同 mask/alias，auth/envelope 无 raw serial，mail 输出不含 SERIAL，不含旧公开 SHA 前缀；递归扫描临时 root 的 authority、anchor、key、pending、history 文件 bytes 无 raw serial。冻结 v2 的 device/authorization alias 与 masked 为字符串 schema，本实现以 opaque/keyed 格式满足，无需改契约。

## M8：独立 oracle、真实结果轴与故障证据

- tests/validators.py 不导入生产 contracts/runtime/CLI，直接加载冻结 JSON 与 schema，校验实际字节字段、类型、常量、error/manual/next/observations/data/pending，并重算 operation、reason、state、exit、verified/scope/write/transition 行。
- 独立 validate_outcome 额外读取生产 raw Outcome.catalog_id 与 pending_effect，按冻结 row ID 重算全部轴并核 pending ID；WorkflowBase 对实际 service outcome 使用它。test_runtime_catalog 对 230 行逐行使用同一独立 oracle 往返。
- 230 行 oracle 是冻结目录完整性证据，不宣称 230 行全部已由真实设备或生产命令触达。真实 service/CLI 可触达负例另由 signals、fault injection、跨进程、持久文件事实及全量套件验证，报告明确区分两类证据。
- 真实故障矩阵包含 Windows 关闭实际 OS handle 后 ownership 丢失、真实 CloseHandle 失败触发隔离 handle 并同时阻断同/跨 manager、anchor os.replace 失败后 UNKNOWN 与后续 fail-closed、lock release 故障不改既定结果、dispatch/verified/archive 持久化故障保留事实。

## 实测命令与结果

| 命令 | rc | 结果与耗时 |
|---|---:|---|
| $env:PYTHONPATH='src'; py -m unittest discover -s tests -q | 0 | Ran 122 tests in 35.169s；stopwatch 墙钟 35.814s。含真实 CLI 子进程信号、独立 oracle、ACL/CloseHandle、B3 故障矩阵和 mutation gate。 |
| $env:PYTHONPATH='src'; py -m unittest tests.test_failure_envelope tests.test_cli_cancel tests.test_runtime_catalog tests.test_bl03_v2 -q | 0 | Ran 37 tests in 14.998s；墙钟 15.686s。 |
| py tools\validate_contract_v2.py --self-test | 0 | 14 operations、46 reasons、230 rows；23/23 损坏注入拒绝；1.292s。 |
| py tools\mutation_checks.py | 0 | exit0_is_pass、missing_os_lock、sentinel_leak 均 KILLED；3.47s。 |

测试全部离线，使用临时 state/locks、假 transport、受控 signal/fault 与 fake subprocess；没有真实 ADB、设备、网络、凭据或认证执行。

## 集成顺序与未决

1. 先合入本 BL-03 共享核心：v2 runtime、失败模板与 pending 对账、CLI cancel、auth anchor/keyed identity、DACL owner/ACE、transport/parser 安全边界。
2. 再由 BL-01 接管完整 parser，保留本分支三态、完整性、终态、空证据 UNKNOWN 与无副作用读取；逐项重跑 M2/M5。
3. 最后由 BL-02 journal/one-shot 进入同一 workflow，使用本分支 snapshot_locked、allows_open_locked、anchor RMW/ownership 接口与 archived-ID INTERNAL compensation；与 8cb13cb6 根 identity 修复叠加后重验 M4/M6/M8。
4. 未启用的 post-Popen authenticated command-bound receipt exception 仍关闭；没有独立凭据时文本保持 UNKNOWN，可信终态否定无认证拒绝凭据时为 VERIFICATION_MISMATCH。完整 recovery capability/journal 属 BL-02。

独立 QA 仍 PENDING；本轮只请求复审新提交，不声称最终可合并。
