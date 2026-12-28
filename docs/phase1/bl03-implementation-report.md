# BL-03（Item102）P0 保守实现报告

分支：fix/adbflow-bl03-auth-contract
基线：90c5b5f0fec5406e94a8342a12598a680a63aec1
权威：src/adbflow/contract_v2.json（APPROVED_FROZEN_AUTHORITATIVE）
最终提交 HEAD 见提交后的 worker_done --report-path。本分支未改 contract_v2.json、其 schema、生成文档、冻结 v1 或历史证据。

## 冻结契约先读结论

py tools\validate_contract_v2.py --self-test 返回 rc=0，耗时 2.596 秒。结果为 14 个 operation、46 个 reason、230 个完整出口行，语义投影 SHA-256 为 5c392c04e0cab969cce2e2b10ee26ad6b7cbb8d9a8d6ea725c95d462b9a33e22；23/23 注入损坏均被具体断言拒绝，生成 Markdown 无漂移。未发现需要停止实施的契约内部矛盾。

独立 QA 仍为 PENDING_NOT_SIGNED。本报告只记录离线实现和测试，不代表 QA 签核、产品签核、真机或 API37 生产/认证授权。

## 全局原子迁移

生产 contracts.py 只加载 contract_v2.json。Reason、退出码、状态、允许 reason、操作/模式和入口选择全部来自该 v2 文件，不再加载或合并 v1 façade。v1 旧名只出现在冻结 JSON 的审计映射中，不是运行时枚举。

runtime_contract.py 是统一出站校验器：

- 以 catalog_id 或 operation/reason/status/exit/verified/scope/write/transition/pending effect 精确匹配冻结行；按 schema 2.0 输出 contract_id=adbflow-phase1-v2-hardened、规范 UUIDv4 request_id、pending_intent_id、固定 cleanup/call diagnostics 和封闭 data/observations。
- 校验 operation、mode、reason、phase/catalog row、state/exit code、verified/scope、write/transition、error、manual/next、pending effect 和 schema。非法核心事实 fail-closed 为同操作 INTERNAL_ERROR（写事实已建立时保留为 OUTCOME_UNKNOWN），不会输出越界 reason 或旧消息。
- 可选 diagnostics/data 若不能安全序列化，只丢弃可选展示字段，保留已校验核心结果。Outcome.verified 默认值为 JSON null，不会默认成 false。
- 错误信封始终使用 reason_definitions[reason].message；manual/next 必须与 v2 模板完全一致。

旧到新映射保持显式：VERIFY_UNAVAILABLE 到 OBSERVATION_UNAVAILABLE（BLOCKED/20、verified=null），INTENT_DISPOSED 到 LOCAL_DISPOSITION_RECORDED（PASS/0、verified=null）。check 与 google.guide 不再发旧 PENDING_INTENT；intent.dispose 不再请求实时授权或发 DEVICE_UNAUTHORIZED。

## 行为落点

| 契约要求 | 实现 |
|---|---|
| 三值 verified | trusted POSITIVE 才 true；catalog 允许的可信 NEGATIVE/确定失败为 false；UNKNOWN、超时、不完整/混合观测、API37、取消、内部故障、未知写结果和纯本地处置为 null。_out 从匹配的 v2 行取值。 |
| Trust pin | 9 个需要 pin 的操作都可达 PRODUCTION_ADB_UNTRUSTED，verified=false、零设备写。protected wifi apply 与 dry-run 不调用 pin。 |
| OS 边界 | 7 个规定操作在身份预检前检查 SDK；API30–36 之外统一 UNSUPPORTED_OS、verified=null、稳定零写，不生成生产观测。wifi.recover 在未决 pending 时也做边界诊断并保留 pending。 |
| Popen 前取消 | 真实 CancelToken 接入 transport 启动前边界、读取重试间、观测样本间、pending arm 后和最终 Popen 判定。9 个允许操作返回 USER_CANCELLED、verified=null；transport 证明未 initiated 时归档 aborted。窗口外本地操作不扩张取消白名单。 |
| Popen 后取消 | initiated/Popen 成功事实不可逆；随后取消只走 OUTCOME_UNKNOWN、write_dispatched=true、verified=null，保留 pending；不会走 USER_CANCELLED。 |
| Popen 后文本 | permission、Connection failed、rc0、非零或空输出都不再提前归档。只有同次调用的新鲜完整终态证据可判正/负；未知或不完整保留 OUTCOME_UNKNOWN。没有启用未认证例外。 |
| 事实提交与清理 | dispatched/verified 事实先持久化再归档；提交或归档失败保留已建立响应事实和 pending。正常结果先固定，OS handle 释放失败只追加 lock_release_failed/lock_ownership_lost；同 manager 后续工作和仍存活的 OS handle fail-closed。 |

USB/transport 方面，usb_eligible 和 auth.register 现在要求主机 devices -l 中明确的本地 usb: transport 证据，并同时满足 state=device、规范 USB serial；不再从 serial 正则单独推断。emulator-*、mDNS、mDNS transport、无线 IP:port、缺少或冲突的 usb 描述均不合格。ADB inventory 始终保持脱敏。良性有界 stderr 不再自动变成 UNKNOWN；异常 stderr 失败关闭为 OBSERVATION_UNAVAILABLE。Windows 显式 DACL 已含当前用户 Full ACE 时只读检查并跳过重写。

## B3 授权线性化

授权记录加入持久 revocation_epoch（非负、单调）和 authority_generation。register、approve-open、revoke 都在同一 canonical device OS 文件锁内读取并替换，提交换代前重读 generation。register/approve 保留 epoch 且不可降低；一次已提交 revoke 在同锁内 epoch+1，persist 后重复 revoke 不再递增。损坏或未知 epoch 不回落为 0。

ExclusiveDeviceLock 提供真实 OS handle 有效性检查、唯一 fence、持有断言和独立释放阶段。写路径在持有同一锁时完成授权/到期/目标和 approval 快照、持久 pending armed、再次检查 epoch/generation/ownership、Popen 启动判定、dispatched/verified 提交、归档、结果固定后再释放。取消、撤销或所有权丢失在 Popen 前阻断写并保守保留 armed pending；Popen 后故障保留 dispatched 事实并阻止新写。

交叉进程测试使用独立 Python 子进程、真实 Windows 文件锁和受控栅栏/暂停，不以同进程假锁或固定 sleep 代替锁证明。测试进程只在编排阶段等待事件；业务锁等待由 CanonicalLockManager(wait_ms) 完成。

## QA 缺陷与测试映射

- QA-P0-TRUST-WHITELIST-01：test_trust_pin_failure_is_reachable_for_all_nine_operations_without_write、test_protected_apply_and_dry_run_do_not_call_pin；独立行断言拒绝旧 reason/消息。
- QA-P0-UNKNOWN-VERIFIED-01：test_anomalous_stderr_is_unknown_and_never_dispatched、test_envelope_validator_fails_closed_and_preserves_fixed_diagnostics、test_runtime_catalog 的 null oracle；异常取消/截断/API37/内部故障输出均为 null；Popen 后文本测试要求保留 pending。
- QA-P0-AUTH-RACE-01：B3CrossProcessAndFaultTests 的并发 revoke 恰好提交一次、register/revoke、approve/revoke、revoke-before-Popen、revoke-after-Popen、最终 epoch 重检、Popen 后 epoch 损坏、提交/归档/所有权/释放故障注入。
- M3/M7/N2/N3 相关机器与运输面：Pin/OS/cancel 可达面、pending 状态保持、stderr 证据分类、USB 本地证据、显式 DACL、锁 ownership/fence/cleanup 和真实子进程交错。
- OTA envelope 29 红中属于本分支的项：schema 2.0/contract_id/request_id/pending_intent_id、固定 diagnostics、reason/rc/verified/scope/message、UNKNOWN null、OUTCOME_UNKNOWN 写事实、cleanup 不覆盖结果、可选序列化失败、旧 reason/出口不输出、data 封闭及 pending 保留。

测试侧 tests/validators.py 不导入生产 validator、contracts façade 或 CLI。它独立读取冻结的 v2 JSON 与 companion schema，检查实际信封字段、常量、类型、错误消息、manual/next、data oracle、pending id 规则，并重算每行 verified/scope/write/transition/effect。test_runtime_catalog.py 用该独立 oracle 逐行往返全部 230 行；WorkflowBase 也用它检验生产输出。生产 runtime_contract 另有 fail-closed 注入测试。

## 实测命令与结果

| 命令 | rc | 结果与耗时 |
|---|---:|---|
| $env:PYTHONPATH='src'; py -m unittest discover -s tests -q | 0 | Ran 107 tests in 23.247s；PowerShell stopwatch 总墙钟 24.129s。包含既有一致性/安全测试、独立 v2 oracle 与 mutation gate。 |
| $env:PYTHONPATH='src'; py -m unittest tests.test_bl03_v2 tests.test_runtime_catalog -q | 0 | Ran 22 tests in 7.334s；总墙钟 7.936s。含真实跨进程交错、fault injection 和 230 行 oracle 往返。 |
| py tools\validate_contract_v2.py --self-test | 0 | 14/46/230；23/23 自检损坏拒绝；2.596s。 |
| py tools\mutation_checks.py | 0 | exit0_is_pass、missing_os_lock、sentinel_leak 均 KILLED；3.369s。 |
| git diff --check | 0 | 无 whitespace/冲突标记错误。 |

测试只用临时 state/locks、假 ADB transport、注入 clock/cancel 和离线 fake subprocess fixture。没有调用真实 ADB、真机、网络、凭据或认证服务。

## 未决与整合接口

BL-01 合并时应保留 runtime_contract 的统一 v2 出站契约；parser 结果不得直接把 UNKNOWN 布尔折叠成 false。保留 WifiSnapshot.observable、ConflictObservation 的独立 airplane/proxy/VPN/portal 字段、_run 的 stderr 分类与 OBSERVATION_UNAVAILABLE 接入点。BL-01 的完整三态/IP 解析可替换这些局部实现，但需保留同一 reason/verified=null 出站语义。

BL-02 合并时应保留 IntentStore 的 v2 pending/audit 形状及带 lock 参数的 record_terminal、archive 与 dispose 语义；BL-02 的完整 Option A one-shot invocation capability、可恢复 disposition journal 和 live-association 诊断应接管此最小实现，不能重新用新目标观测自动 verified。wifi.connect 与 wifi.recover 当前只 finalize 已持久 verified=true 的 pending；未决或重启后的 pending 始终保留并返回 PENDING_INTENT，dispose 是唯一通用出口。

AuthorizationStore.snapshot_locked、allows_open_locked(expected_revocation_epoch, expected_generation)、注册/approval/revoke locked RMW、ExclusiveDeviceLock.assert_owned 与释放故障接口应作为 BL-01/BL-02 共用 B3 接口，不得另建第二把锁或本地 epoch。

本分支未实现已禁用的认证终态文本提前归档窄例外，也没有可用的独立 authenticated command-bound receipt provider；因此 Popen 后 permission/rejection 文本保持 UNKNOWN，拿到可信终态否定但没有认证拒绝凭据时使用 VERIFICATION_MISMATCH，不虚称认证拒绝可达。完整受保护 SSID 内存解析、BL-02 journal 和 live-association 恢复仍需在对应分支合并并由独立 QA 重验。
