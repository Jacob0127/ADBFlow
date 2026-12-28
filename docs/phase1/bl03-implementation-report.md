# BL-03（Item102）M1–M8 复核修正报告

分支：fix/adbflow-bl03-auth-contract
基线：90c5b5f0fec5406e94a8342a12598a680a63aec1
上一候选：207c7c99d970644c74a2a201c5c9d5a31d462832（tp-android-lead 提前复审确认 M3 仍有 NtResume 前置 BaseException 与 POSIX 零字节失败旁路、M8 oracle 仍有伪造 enum/value 类型旁路；207c7c99 不再作为最终共享核心或顺序集成证据）
最终 HEAD：见提交后的 worker_done --report-path

状态：已按 207c7c99 提前复审返工 M3/M8 并补入仓负控，不声称审阅通过或可合并；Item102 恢复 Inprogress，待 tp-android-lead 复审。独立 QA 仍为 PENDING_NOT_SIGNED；未获真机、真实 ADB、网络、凭据、认证或 API37 生产放行。权威 contract_v2.json、schema、生成文档、冻结 v1、QA 与其它分支均未修改。

逐项 closure：M1、M5 已关闭并保留；M2 已补 power/state 全互斥原始证据与写前/写后反例，待复审；M3 已把 admission 与 committed dispatch 分离，Windows NtResume 前置所有 Exception/BaseException 与 POSIX 零字节写失败均保持未执行 armed，部分字节写保持保守歧义，完整写/真实 resume 成功后才提交并保留主写/恢复/sidecar/强杀正反控，待复审；M4 已将高水位锚复制到独立 locks 单调根并补 authority+anchor 整组旧字节回滚反例，待复审；M6 的 BL03 DACL/owner 层完成，根 identity、junction 与 NTDLL 句柄相对窗口仍待最终整合 BL-02；M7 两道安装密钥生命周期代码保持关闭，既有 authority/anchor/ledger 足迹均禁止重建，但公开 canonical_device_key/device_ref 治理仍按 Owner Item132 保持 OPEN，不宣称 M7 最终 closed/可签收；M8 生产与独立 oracle 已按完整 Outcome 17 字段集合和精确内建/Enum 类型身份封闭校验，入仓全字段单删、nullable 显式 None、组合删、额外字段与 SimpleNamespace/伪 value/子类/类型混用旁路负例，真实 CloseHandle 正向保留，anchor rename 仍是受控 os.replace 故障注入。

上一报告的实测数字及关于真实取消、USB、DACL、epoch 根证据的表述由本报告和本次提交取代。旧 88325be2 与 73453386 只保留作发现问题及中间修正的历史候选；新的通过数字见本报告末尾。

## M1：失败信封与 pending 身份

- workflow 的出站构造器在产生派发 Outcome 前强制检查规范 UUIDv4；write_dispatched=true 行缺有效 intent id 时直接 StateSecurityError。派发尝试前保存真实内存 armed ID、原设备与 attempt 事实，外层故障仍可携带完整核心事实。
- runtime_contract 的失败模板仅在存在有效原 pending id 时选择 write=true 的 OUTCOME_UNKNOWN；无 pid 或坏 pid 的非法 write=true 输入只输出 INTERNAL_ERROR、write=false、verified=null、pending=null。模板返回前再次执行生产校验。
- CLI 最终字节先经生产校验和序列化；lookup、validator 或 serializer 故障依次降级为已验证 INTERNAL_ERROR，最后使用不调用可替换序列化器的封闭 ASCII JSON 模板。有效 dispatched 事实不会被伪造 UUID、回滚成 PASS 或输出非法二次错误。
- BL-02 补偿接口：合法补偿性 INTERNAL_ERROR 若已成功归档 aborted intent，可在 wifi.connect/INTERNAL_ERROR 下保留规范 archived ID 和 pending_count=0。失败模板不再剥掉合法 history ID；非法 write=true 缺 pid 仍不能借该规则输出。
- 证据：tests/test_failure_envelope.py 覆盖缺/坏 pid、坏 mode/reason/device/data、lookup/serialize/json 故障最终字节与补偿 archived ID；补偿 fixture 携带合法 keyed device 并逐字段核对；生产 validator 与独立 oracle 均重新校验。

## M2：UNKNOWN、完整性与写后终态

- WifiSnapshot 区分 observable、intermediate 与完整终态。ASSOCIATING、scanning/authenticating、COMPLETED 但无可用地址或地址字段缺失均为 UNKNOWN，不再落为 mismatch/verified=false。只有明确 DISCONNECTED、其他完整终态可形成可信否定；写后捕获 OBSERVATION_UNAVAILABLE 时返回 OUTCOME_UNKNOWN/null、write=true、pending dispatched 保留，不归档。
- 同一文本出现 DISCONNECTED 与 ASSOCIATING 等互斥状态时标记 contradictory/intermediate，parse 与写后入口双重拒绝；两写后样本一为 DISCONNECTED、一为 ASSOCIATING 的结果为 UNKNOWN/null，不归档。
- WifiSnapshot 保留 enabled、disabled、connected、disconnected、associating、scanning 原始证据位。enabled+disabled、disabled+connected/completed、disabled+associating 等组合均 intermediate=true/observable=false；wifi.status 与 wifi.connect 写前给 OBSERVATION_UNAVAILABLE/null/零写，写后给 OUTCOME_UNKNOWN/null/write=true/dispatched pending。单独 disabled、enabled+完整 DISCONNECTED 与 enabled+target+可用 IP 正控保持可信终态/正证。
- proxy 仅在显式 null、:0 或 0 时为 CLEAR；空串和异常文本为 UNKNOWN。connectivity 必须同时给出 network transport、VPN CLEAR/ACTIVE 与 portal CLEAR/SUSPECTED 完整字段；旧单行最小响应、部分或含糊文本不再作为 CLEAR。
- pm presence 不再把空列表或噪声当作 GMS 缺失；只有有效非空 package listing 且目标包不在其中才是可信否定。空 pm、空 proxy、不完整 connectivity 端到端均返回 OBSERVATION_UNAVAILABLE/null、零写。
- 证据：tests/test_bl03_v2.py 覆盖写后 ASSOCIATING/no-IP 两变体与空/不完整辅助证据端到端测试；既有一致、异常、截断测试继续经独立 v2 oracle。BL-01 完整 parser 最终整合后仍须满足同一三态规则。
- connectivity 改逐行完整匹配：重复 VPN CLEAR/ACTIVE、portal 冲突、缺失字段或未知行均 UNKNOWN；完整 CLEAR/ACTIVE/SUSPECTED 正负控继续阻塞冲突或安全进入 precheck。

## M3：真实入口取消

- CLI 在服务执行窗口安装并恢复实际 OS signal handlers：SIGINT、SIGTERM，以及 Windows SIGBREAK。handler 只设置服务原有 cooperative CancelToken；transport 在 Popen 前再次采样，运行中协作停止并区分 initiated。
- 真实子进程测试以 CREATE_NEW_PROCESS_GROUP 启动 CLI，向其发送 CTRL_BREAK_EVENT（POSIX 分支为独立 session 的 SIGINT），使用假 transport 的协作 poller。Popen 前取消为 USER_CANCELLED/NOT_RUN、verified=null、write=false、mutation=0；fake Popen 成功后取消为 OUTCOME_UNKNOWN/BLOCKED、verified=null、write=true、observed_transition=false，pending 为 dispatched 且 ID 一致。
- 真实 CLI 子进程另以 signal.raise_signal 在本进程触发 SIGINT、SIGTERM、SIGBREAK 三信号，每个信号分别覆盖 Popen 前与 fake Popen 后，结果与协作 token 一致且 cancel_count=1。Popen 最后采样至启动之间的窄窗口用 SubprocessAdbTransport 的 Popen admission barrier 故障测试：当 token 在最后采样之后、Popen 入口设置，返回 initiated=true/CANCELLED，按 post-cancel 保守映射 OUTCOME_UNKNOWN，不伪称 pre USER_CANCELLED。
- 生产 transport 采用两阶段 Popen 准入。workflow 在 Popen 前先持久 armed intent 与 `popen_admission`；`admission` 仅由 `resume_state=admitted` 证明“允许尝试打开 OS gate”，明确不等价 dispatched。Windows 以 CREATE_SUSPENDED 创建 child，POSIX 以继承 pipe gate 阻塞 exec；pre-resume 回调只回读确认同一 UUID/设备的持久 admission，缺失或损坏即在 resume 前终止 child。只有 NtResumeProcess 返回 0 或完整 POSIX gate write 成功后才执行 post-resume 回调。
- 01405e99/207c7c99 返工保留：post-resume 回调先把 admission 原子更新为 `resume_state=resumed` 并记录 `resumed_at`，随后才将 pending/sidecar 提交为 dispatched；`IntentStore.pending()` 仅在 `resumed` 日志存在时投影 dispatched，`admitted` 仍返回 armed，恢复可通过该日志物化 sidecar/primary。真实 NtResume 返回 0 的正控在调用瞬间观察磁盘仍为 armed/admitted，成功后 child connect mutation 恰为 1 且 history 才变为 dispatched；主写失败后恢复、主写/恢复/仅 sidecar 落盘后抛错、post-resume 提交故障均核对 envelope/disk/lookup、state_commit_failed 与单次 mutation。
- 207c7c99 提前复审返工：Windows `ctypes.WinDLL/argtypes/NtResumeProcess` 调用区的全部 `Exception` 与 `BaseException`（KeyboardInterrupt、SystemExit、GeneratorExit、通用 BaseException、RuntimeError、OSError、普通 Exception）任一在真实恢复前传播，都统一关闭/终止尚未执行的 suspended child 并返回 `NOT_STARTED/initiated=false/resume_failed=true`；不调用 post-resume 回调、不写 resumed journal、不调用 mark/recover、不归档。workflow 对传播出来的运行期异常只按已持久确认的 resumed/public dispatch 决定是否可报 OUTCOME_UNKNOWN；否则返回 WRITE_NOT_DISPATCHED、write=false、verified=null、state_commit_failed=true 并保留 armed。测试覆盖七类 write/resume 前置异常、transport 与 workflow 两层注入、磁盘/envelope/列表/查询一致、零 mutation、无 history 且下一次 apply 为 PENDING_INTENT 不重发。此前“connect_history=0却 dispatched/write=true”的错误绿与“任何抛错均不写”的宽泛表述均已撤回。
- POSIX gate 写边界：只有 `os.write(fd,b"1\n")` 完整返回 3 才视为 resume 成功并执行 post-resume commit；BrokenPipeError 等零字节失败或调用前 BaseException 归 `NOT_STARTED/initiated=false/resume_failed=true`，保持 armed/write=false 且零 mutation、不重发；返回 1/2 字节表示字节已进入 gate pipe、执行无法排除，保持 `LAUNCH_ERROR/initiated=true` 的保守歧义路径，由 workflow 提交 dispatched/OUTCOME_UNKNOWN，不能伪称 pre-dispatch。离线测试通过注入 POSIX gate 假件正反控 zero/partial/full 三路径，模拟 full 写入后的唯一外部 connect；这不是实际 POSIX 内核或真机执行证据。
- KeyboardInterrupt 也有结构化出口：九个允许操作给 USER_CANCELLED/null，其它操作给 INTERNAL_ERROR，均经 schema/行 oracle。只有 contract reachability 的九个操作进入 USER_CANCELLED。
- 证据：tests/test_cli_cancel.py；真实 Windows 信号两项及 Keyboard 测试连续五轮通过，单轮三项约 1.3–1.5 秒。协作 poller 的 20ms 采样避免 Windows 把 handler 延迟到长阻塞返回后执行的测试竞态。

## M4：单调 revocation epoch 根

- 授权记录之外新增同 canonical key 的高水位锚 auth/<key>.anchor.json，只含 canonical key、revocation_high_water、authority_generation 和 canonical authority-record SHA-256，不含 raw serial。
- 同一 OS lock 下 RMW 比较记录 generation 与锚 generation；先原子提交 authority record，再提交 anchor，重读记录、锚和 digest 后才确认。新 generation 必须恰为 +1，新 epoch 不得低于锚；低值、缺锚、digest/纪元不一致、损坏或二次 rename 失败均 fail-closed。
- revoke 一次提交 max(record epoch, high-water)+1；重复 revoke 不再递增。旧合法 authority JSON 被恢复而 anchor 仍为高水位时，前检 INTERNAL；Popen 后恢复旧合法记录或损坏 epoch 为 UNKNOWN/null、dispatched pending，不归档。
- Popen 后 snapshot 与 expected epoch/generation 对账：相等正常；更高且 generation 同步前进的可信 revoke 只阻断未来写，保留既定写派发主结果；更低、同 epoch 漂移 generation、缺 authority 或无效 epoch 均 UNKNOWN，不归档。
- 已撤销 authority 的 revoked_at 与 epoch 不被 register 重置或清除；90c 现有 auth.register 走 RMW 时拒绝 reactivation 并保持记录/anchor bytes 不变，后续 approve-open 也失败。新授权须待契约修订另设操作，本分支不扩展 operation。
- intent.dispose 在 canonical 锁内读取并验证完整 record/anchor 一致后才查 pending；允许 revoked、expired 或经核验确实无本地授权，不允许 anchor 损坏、缺档、digest 漂移或 record/anchor 不一致。真实子进程在持锁期间破坏/删除/改锚后，dispose 为 INTERNAL/null、pending/history 原样保留。
- 高水位同时写入独立 locks 目录的 canonical-key 单调根，并与 auth anchor、authority digest/generation/epoch 三者全量对账。即使 authority JSON 与 auth anchor 两份旧字节一起恢复，独立单调根仍保持 epoch=1，check/register/approve-open/apply 均 fail-closed 且不复活旧 approval；正常更高 epoch 与跨进程 revoke 正控继续通过。
- 证据：tests.test_bl03_v2 的真实子进程多 revoke 恰单增、register/revoke、approve/revoke、真实锁前检、Popen 后合法高 epoch、旧档 rollback、anchor os.replace 故障、ownership、真实 Windows CloseHandle 故障与清理隔离。

## M5：主机 USB 证据与 device

- 基础 device 构造器不再依据 serial 字面量构造 USB device；pin、auth、pre-cancel、CLI dry-run、error 路径无物理证据时 device=null。dry-run 只保留 PLAN_ONLY/null，不宣称 USB。
- 设备对象构造器只接受带安装密钥 mask/alias 与 transport=usb 的受信 authority metadata；生产 auth.register 只有在受信 host version/trust、devices -l 单一合法 usb:、state=device、canonical serial 且精确匹配后，才持久 host 证据并返回 USB device。
- 成功 auth.register 使用已持久 safe_record 的 alias、keyed masked_serial 与 transport 投射 envelope.device；测试逐字段核对，不再稳定输出 device=null。
- 主机 inventory 继续拒绝 emulator、mDNS、IP:port、缺失/冲突 usb 与不可信字段；inventory envelope 使用进程内 ephemeral HMAC 映射，不写 read-only state。
- 证据：tests/test_bl03_v2 与 test_contract_cli 的正反 USB/device 测试；九 pin 失败均 device=null、零写；dry/protected 不误 pin。

## M6：Windows DACL、owner 与重开

- state ACL 读取通过 WinAPI 同时取得 owner 与 protected DACL，规范化 SID alias。strict 条件为 owner 等于当前用户、DACL 受保护、恰有当前用户 OI/CI Full，且全部 ACE 只含当前用户及受控 OS principals（SYSTEM、Administrators、Owner Rights）；额外 allow/deny SID 记录为不受控。
- 非 strict 时先 /setowner 当前 SID，再 /inheritance:r、对不受控 allow/deny 分别 /remove:g 或 /remove:d、当前用户 /grant:r 重建；完成后重读 owner/DACL 全量确认，失败即 StateSecurityError。已 strict 的 reopen 不调用改写工具。
- 证据：tests.test_bl03_v2 在真实 Windows 临时目录预置 S-1-1-0（Everyone）OI/CI Full，SecureStateRoot 后严格状态为真且 allow/deny 无 Everyone；禁止 subprocess 改写后 reopen 仍成功并保持 strict。
- M6 当前只关闭 DACL/owner/ACE 重建与 reopen 部分。合并注记：根祖先 identity、junction/reparse、relative no-follow、NTDLL 句柄相对窗口与目录创建竞态由 BL-02 返工的 SecureStateRoot 修复承接；本分支不复制第二套根身份实现。最终集成以 BL-02 根实现叠加本分支 DACL owner/ACE 强化，再重跑 Everyone、owner、重开、替换与根竞态矩阵，之后才能宣称 M6 全闭。

## M7：安装密钥映射正向证据与待治理边界（保持未关闭）

- 已完成的实现：authority record 只存 canonical_device_key、keyed opaque alias/masked 与非身份元数据，不存 raw serial；register 用户 alias 只校验不落盘；持久 alias/masked 由每安装随机 authority-map.key HMAC 派生。inventory 非持久输出使用进程内随机 key；IntentStore 已移除用 canonical key 切片生成 alias/mask 的无密钥 fallback，调用方必须提供已持久 keyed original_device。
- 正向证据：tests.test_bl03_v2 两独立安装对同一 serial 得不同 mask/alias，auth/envelope/mail 与递归临时 state/history bytes 无 raw serial且不含旧公开 SHA prefix；test_intents_auth 证明缺 original_device 时 arm 拒绝。只要存在任一 authority 主记录、auth anchor 或独立 locks epoch ledger，缺坏 authority-map.key/open-approval.key 便拒绝 register、approve_open 与旧 digest 验证，不静默生成新 key、不覆盖原字节；只有三类持久 authority 足迹均不存在的真正 virgin 安装可创建并复用两把 key。
- 33e842cf 提前复审返工：只要安装中仍存在任一 authority 主记录、auth anchor 或独立 locks epoch ledger，或存在已注册 authority 的 approval digest，缺/短/超长 authority-map.key 或 open-approval.key 均在初始化、注册或新增批准前 fail-closed；旧 approval digest 的 allows_open 验证直接拒绝，不新建或覆盖任一 key，也不改写 alias/masked/原 approval/digest。只有主记录、anchor、ledger 均不存在的真正 virgin 安装可一次性创建两把 32-byte key，并跨 serial 次注册复用。test_bl03_v2 覆盖缺/短/长密钥下的同/不同 serial 注册、approve_open、旧 digest 拒绝、两份残余单调记录与 virgin 正向控制。
- 未关闭的治理冲突：tests.intent.list、pending 与 disposition audit 的冻结 90c schema/required/projection 明确要求并输出 canonical_device_key，canonical key 是冻结公式的 unsalted SHA-256，内部路径字段会随 intent.list/CLI data 出现在 envelope。因此低熵 serial 可对该公开字段字典反推；本分支不能同时保持 90c 字节合规又让该字段“只内部/抗穷举”。报告撤回旧“canonical key只内部”说法。
- 架构师已选择 Option1 治理加严：内部 canonical key 与公开/历史每安装密钥 opaque device_ref 分离，并修订 schema/catalog/oracle/audit；Owner Item132 仍待批准每安装持久密钥生命周期与公开 schema 修订。本分支未暗改 90c contract_v2/schema/QA；无密钥 fallback 已删除，此治理项不阻塞本地实现提交但阻塞 M7 closure/最终合并声明。

## M8：独立 oracle、真实结果轴与故障证据

- tests/validators.py 不导入生产 contracts/runtime/CLI，直接加载冻结 JSON 与 schema，校验实际字节字段、类型、常量、error/manual/next/observations/data/pending，并重算 operation、reason、state、exit、verified/scope/write/transition 行。
- 独立 validate_outcome 按冻结 contract 校验 raw Outcome 的完整实例字段集合并重算全部轴。`catalog_id`/`pending_effect` 显式 None 是合法可省略投影提示：前者按 operation/reason/axes 唯一匹配冻结行，后者不覆盖所选行的 pending_effect；非 None 时仍严格核对。随后深对账 mode、request_id UUID、device、observations、data、manual/next、observed_at、pending ID。data 独立检查 inventory/authorization/pending/disposition 字段类型、枚举、keyed alias/mask、排序唯一、阶段不变量与本地审计计数。
- 负例 tests.test_independent_oracle 将 raw device alias/mask、inventory item alias/mask、data state enum、request_id、observations key/type、observed_at 与 reason 伪造；并双向篡改 raw 与 envelope 的 armed+observed_transition=true、unsafe raw-serial model、offline+usb_eligible=true，独立 oracle 全部拒绝，生产对核心伪造均 fallback 为合法固定 INTERNAL_ERROR。临时 pending model 被改为 raw serial 时 intent.list 为 INTERNAL/null 且不回显 sentinel。
- WorkflowBase 对实际 service outcome 使用独立 validate_outcome。test_runtime_catalog 对 230 行逐行使用同一独立 oracle 往返。
- 01405e99 最终复审返工：pending 的 `verified`、`write_dispatched`、`observed_transition`、`identity_verified`，Outcome 的布尔事实轴，以及 envelope/catalog/data/observations/next 的布尔轴均按 JSON 布尔身份校验，`is True`/`is False`/`is None` 取代 Python 相等；整数 1/0、字符串 truthy 等一律拒绝。生产在 arm/write/terminal 持久化、主记录与 sidecar/admission 读取、list/projection、catalog 行选择与 envelope 构造前执行 `vars(outcome)` 的封闭字段集合校验：全部 17 个实例字段必须存在，额外未知字段拒绝，缺失 nullable 字段不能再回退到 dataclass 类默认 None。非法 pending 不进入 data，非法 Outcome 降级为合法 INTERNAL_ERROR/null/state_commit_failed=true；`_failure_envelope` 只从实例字典安全取字段。独立 `tests/validators.py` oracle 不导入生产 Outcome 定义，硬编码同一完整字段集合并从 `vars` 逐字段核验，显式 None 与缺失严格区分；raw+envelope 双改仍拒绝。tests/test_independent_oracle.py 覆盖 dispatched pending verified=1/0/"true"/missing、raw Outcome 的 1/0/字符串，以及 device/verified/manual_action/next_step/pending_intent_id/observed_at/pending_effect/catalog_id 每个 nullable 字段单删、组合删、额外未知字段、合法全错显式 None 正控；test_runtime_catalog 保留 230 行真实 true/false/null 轴往返。
- 207c7c99 提前复审返工：生产 `_outcome_types_valid` 强制 `type(reason) is Reason`、所有字符串/布尔轴 exact type、`_exact_json_tree` 拒绝嵌套 `str/int/dict/list` 子类及非精确 JSON 对象；非法 `reason` 包装对象整体降级为 INTERNAL_ERROR，非法内建子树不得经 JSON 规范化后投影。独立 oracle 不导入生产 `Reason`，通过 `EnumType`、真实类模块/名称、完整成员集合与 exact `str` value 校验真实 enum，拒绝 `SimpleNamespace(value=合法值)`、自定义 `value` 属性、伪 str/value 对象、外来 Enum、str+Enum 混用、把实际 Reason 塞入 str 轴、str/int/dict 子类及伪造字段。非法子类整数 diagnostics 只被拒绝并丢弃为空 observations，不投影原非法值。入仓 `test_outcome_instance_fields_are_closed_and_distinguish_missing_from_explicit_none` 现逐一删除全部 17 个实例字段、对合法 nullable 显式 None 做正控、对非 nullable 显式 None、组合缺失与额外未知字段做负例，每条均同时经生产 envelope 与独立 oracle；`test_runtime_catalog` 保留 230 行真实 true/false/null、model/bool/refs 往返。
- 230 行 oracle 是冻结目录完整性证据，不宣称 230 行全部已由真实设备或生产命令触达。真实 service/CLI 可触达负例另由 signals、fault injection、跨进程、持久文件事实及全量套件验证，报告明确区分两类证据。
- 真实故障矩阵包含 Windows 关闭实际 OS handle 后 ownership 丢失、真实 CloseHandle 失败触发隔离 handle 并同时阻断同/跨 manager、lock release 故障不改既定结果、dispatch/verified/archive 持久化故障保留事实。anchor rename 证据是测试对 os.replace 的目标匹配 I/O 故障注入，不是物理磁盘掉电或真实 OS rename 故障；报告不再将其称为真实 rename。

## 实测命令与结果

| 命令 | rc | 结果与耗时 |
|---|---:|---|
| $env:PYTHONPATH='src'; & "$env:LOCALAPPDATA\Python\bin\python.exe" -m unittest discover -s tests | 0 | Ran 167 tests in 110.988s；stopwatch 111.451s。含真实 Popen 门闩/子进程故障、CLI 多信号、独立深 oracle、ACL/CloseHandle、独立 epoch 根和 mutation gate。 |
| $env:PYTHONPATH='src'; & "$env:LOCALAPPDATA\Python\bin\python.exe" -m unittest tests.test_popen_admission | 0 | Ran 17 tests in 53.340s；stopwatch 53.686s。覆盖七类 NtResume 前置 Exception/BaseException、workflow 传播防御、普通 Resume 失败、真实成功、POSIX zero/partial/full 注入与主写/恢复/sidecar 故障。 |
| $env:PYTHONPATH='src'; & "$env:LOCALAPPDATA\Python\bin\python.exe" -m unittest tests.test_independent_oracle tests.test_runtime_catalog tests.test_failure_envelope | 0 | Ran 17 tests in 5.857s；stopwatch 6.262s。覆盖真实 Enum/exact 类型、伪造 value/子类/混用、全部 17 字段单删与显式 None、组合/额外字段、严格 bool 与 230 行往返。 |
| $env:PYTHONPATH='src'; & "$env:LOCALAPPDATA\Python\bin\python.exe" -m unittest tests/test_bl03_v2.V2EnvelopeAndTrustTests 的 5 项密钥生命周期正反控 | 0 | Ran 5 tests in 3.779s；stopwatch 4.118s。覆盖同/异 serial、跨进程、缺短长键、旧 digest、孤立 anchor/ledger 与 virgin 双 key。 |
| $env:PYTHONPATH='src'; & "$env:LOCALAPPDATA\Python\bin\python.exe" tools\validate_contract_v2.py --self-test | 0 | 14 operations、46 reasons、230 rows；23/23 损坏注入拒绝；stopwatch 1.506s（与独立测试并行运行）。 |
| $env:PYTHONPATH='src'; & "$env:LOCALAPPDATA\Python\bin\python.exe" tools\mutation_checks.py | 0 | exit0_is_pass、missing_os_lock、sentinel_leak 均 KILLED；stopwatch 3.791s（与独立测试并行运行）。 |

定向回归范围为：Popen NtResume 前置异常与 POSIX gate 字节边界、零执行负控与恢复正控，Outcome 17 字段封闭/显式 None/真实 enum 精确类型，authority 缺坏密钥/旧 approval digest/孤立 anchor 或 ledger/virgin 正控。POSIX 与异常注入均为离线假件，不是实际内核/真机证据；未改变 M7 治理未决状态，也不将离线结果外推为最终签收。

测试全部离线，使用临时 state/locks、假 transport、受控 signal/fault 与 fake subprocess；没有真实 ADB、设备、网络、凭据或认证执行。

## 集成顺序与未决

1. 先合入本 BL-03 共享核心：v2 runtime、失败模板与 pending 对账、CLI cancel、auth anchor/keyed identity、DACL owner/ACE、transport/parser 安全边界。
2. 再由 BL-01 接管完整 parser，保留本分支三态、完整性、终态、空证据 UNKNOWN 与无副作用读取；逐项重跑 M2/M5。
3. 最后由 BL-02 journal/one-shot 进入同一 workflow，使用本分支 snapshot_locked、allows_open_locked、anchor RMW/ownership 接口与 archived-ID INTERNAL compensation；与 8cb13cb6 根 identity 修复叠加后重验 M4/M6/M8。
4. M7 的 canonical key 公开/历史治理须先取得架构师裁决；M6 根身份/NTDLL窗口与 M8 的受控 rename 注入和根竞态在最终 BL-02 根实现叠加后复验。未启用的 post-Popen authenticated command-bound receipt exception 仍关闭；完整 recovery capability/journal 属 BL-02。

独立 QA 仍 PENDING；本轮只请求复审新提交，不声称最终可合并。
