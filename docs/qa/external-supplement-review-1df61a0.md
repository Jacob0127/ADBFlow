# AdbFlow 1df61a0 三组外部补充证据只读独立复核（QA 附录）

- 日期：2026-12-28（Asia/Shanghai）
- QA 分支：Xiaowei/adbflow-qa-stage1；编制前 HEAD：bf46d5abf9307a4a453c1af4a8409c425a04e4aa
- 固定产品候选：1df61a00bd4ba8eb54853603d59335c385a6016a
- 冻结契约：e0adbd6cc47f0650a6bd7e1f2d66eeaaf2f4a2ff 的 src/adbflow/contract_v1.json；1df 的 LF Git 对象 SHA-256 仍为 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e
- 边界：仅从 QA 仓库 Git 对象钉死外部提交，归档到 QA 自有且 gitignored 的 artifacts/review；未读取或修改他方移动工作区，未调用真实 ADB/设备/网络/凭据，未开放真机写入，未改生产、契约、README、认证矩阵或原 G1/G2 证据。

## 1. 结论

三组补充证据的对象、范围和离线边界均可核验，技术产物可作补充证据复现。它们不是正式 QA runner 的签收替代品；外部 PASS、控制 PASS、HARNESS PASS 和 SPEC_ONLY 均不并入我方正式 PASS。

独立采用状态：

| 外部来源 | 状态 | 可采用范围与必须修正处 |
|---|---|---|
| ota-cli-eng ea2e55f | 可独立采用为补充，部分语义须重映射 | 来源、安全、基线命令与 29 个 KNOWN_FAILURE 实跑可采；其 B2 仅是 verifier 自己的 unknown-observation 家族名，不得写成架构师 B2。M2 的成功处置期望只有白名单违约部分可直接归入冻结契约，过期/撤销仍须成功属待契约裁决。 |
| tp-android-eng 183781780 | 可独立采用为补充，限定为红回归证据 | 固定 runner、harness、3 个绿控制、21 个红线及 5 个 SPEC_ONLY 可复核；红线核心不变量可采，部分精确 reason 是合理修复建议而非唯一冻结结论；5 个 SPEC_ONLY 不计通过或失败。无独立 manifest，不能把环境性字节差异说成语义不一致。 |
| qa-eng a944cf2 | 可独立采用为补充，限定范围 | 来源、离线边界、4/4 自测、26 例计数、29 个脱敏产物及原哈希可复现；B4 持久化/锁释放与 pending schema/路径问题证据强。B3 并发串行化与 M1 原始文本标记信任属架构硬化/契约裁决范围，不能扩大成正式 G1 PASS。 |

综合判断：不是反证。三组均独立证实至少一组冻结 e0 契约或架构安全不变量未覆盖的 1df 缺陷；但均不推翻已执行的原 66 项 G1 结果，也不推翻真实只读 G2 的 9 个已执行 envelope。原 SIGN 只能保持历史窄义，必须追加 NOT_COVERED/未获覆盖与 NO-GO 限定；若治理口径把 G1 SIGN 理解为 1df 已全面符合契约或可进入发布/写入，则须暂停或撤回该广义解释，不能把外部 harness 写成正式 PASS。

## 2. Git 对象、精确快照与证据哈希

归档命令统一为 git -c core.autocrlf=false archive --format=tar <commit> -o <QA artifacts tar>，再解包到独立目录；对快照逐文件用 git hash-object --no-filters 对照提交树。解包后文件与 Git blob 字节一致，未从移动工作区取证。

| 来源 | 核验链与范围 | 归档文件数 / blob 不符 | tar SHA-256 |
|---|---|---:|---|
| ota | 1df61a0 -> 95e5b2a -> 6d0ce7f -> 993053e -> ea2e55f；1df..ea2 仅新增 verification/contract_envelope/ 的 README、verify.py 与 baseline 三文件；src/tests/pyproject 与 1df 相同 | 全树逐文件一致 / 0 | 44d93f32895ac7f0047d1a4eb038e20e32589061d599143a07a27f489917f337 |
| tp | 1df61a0 -> b8dd88c77519d376796ff92213f84110d1d78ace -> 183781780aaacb52b2c62e8239abca120317845c；相对 1df 仅 14 个 tests/ 文件；b8dd 是 harness/tests 提交，183 仅追加 3 个 tests/evidence 文件 | 79 文件 / 0 | a8583576dc19a4f126119ce7f896407f0838c77ab93890ecb0f39e47ac354bc7 |
| qa-eng | 1df61a0 直接父提交 a944cf2a546fd0f34d35a354d2c264fad2f84c94；38 个新增文件全在 verification/p0_races/，排除该目录的整树 diff 为 0 | 104 文件 / 0 | b1c23e0150fe5ac4be276e1bfe2c8d12f96da37a0c4bf97b359a59e83b577f28 |

关键原始证据文件 SHA-256：

| 来源 | 相对路径 | SHA-256 |
|---|---|---|
| ota | verification/contract_envelope/verify.py | 4c9d563d9e00ac5c5600615b2fc88d1b1a68f57e8f592d8a43a0ee1df76aaf31 |
| ota | verification/contract_envelope/README.md | 560dbb07509b2742632772d834817f2992ebec5e78b5033aa666fbec83d3fa63 |
| ota | baseline/1df61a0/report.json | 5768c8c938b2520df77ef0d9c75df888f0b20bc40b5d48eaa7db1743f1bd71d8 |
| ota | baseline/1df61a0/manifest.json | 0dccbdd785b4b5d37635d7377f5c821752afcb003dc430adb1ff11c02eee3dec |
| ota | baseline/1df61a0/conclusion.txt | 3a6949f7c20df3e8bad3cb425a6d5a55133f825c73c7747b2bcef2017182041f |
| tp | tests/evidence/p0-regression-1df61a0.json | 6fc6ebf1cde55373dcf1d6642aa33f21568480e7c4a1abd3b45562ddc56ad43c |
| tp | tests/evidence/p0-regression-1df61a0.md | 8122f422aa2851aeb7ad48162c42138671f5e9b9872dcc6d7059f75d91ba65f4 |
| tp | tests/evidence/p0-baseline-1df61a0-report.md | 0ac5fcff42240d77d5ad9e1c0e4d6eca0e82d7610c8b54372ab14936aac60c6f |
| tp | tests/p0_regression_runner.py | 8b3cda6383270589109490c114461969dda1fc4a301d5648294d6527515f7737 |
| qa-eng | verification/p0_races/run_redteam.py | 59d7513d7d144042ad1eb3e71c7cf88bf170793c6e2094043b3a36cfe12d9a6a |
| qa-eng | results_1df/report.md | a6f8033896969d08dcb2e6c5b63bd5055f01db31af424ec100281dd2952630ed |
| qa-eng | results_1df/summary.json | 6dd08af9a01e6f07f99e3dc43947a47e2b709a3dff53206763cd2ab7d5cf0bf5 |
| qa-eng | results_1df/manifest.json | 3bc77dcf3b0d7f0d5f8ad67302a232f1ff91d2b4cd665b6cbc0b1f310224ac15 |
| qa-eng | results_1df/self_tests.json | ddacaead87ea938eafb88bddf55f1a937473b9f9d48faa1f1238c57d2a4ba71c |
| qa-eng | verification/p0_races/runbook.md | 55f784d9ea3ff30765f3a4af247368cd124271d3307be1d348c9e1306612a133 |

ota manifest 与 report、runner、contract、report、conclusion 的相互绑定全部相等；其 report 记录 runner SHA、契约对象 SHA、44/73、29 KNOWN_FAILURE、734/782、13/13 与原始文件事实一致。tp JSON 有 candidate、test_oracle、summary、cases、pending_specs，没有单独 manifest/hash 清单；其三份证据文件由本附录独立指纹，JSON 与 Markdown 的 8/8、3/3、21/21、0、5 和 32 个实跑 case 一致。qa-eng manifest 列 29 文件，逐项重算 29/29 相符；它有意不列 manifest 自身。

## 3. 离线安全审计与独立重跑

为避免依赖移动目录，verifier/runner 所需 Git 元数据来自 QA 自有 gitignored artifacts/review/rerun-clones 的 detached clone；所有命令设置 PYTHONDONTWRITEBYTECODE=1 且 py -3.14 -B 或 py -3 -B，输出均在 QA artifacts。克隆和所有原始快照均保持干净。

### 3.1 ota-cli-eng

静态审计：verify.py 仅导入 argparse/contextlib/copy/hashlib/io/json/os/re/pathlib/subprocess/tempfile 等；唯一 subprocess 调用是固定参数、shell=False 的只读 git rev-parse/diff/branch/status/show。CandidateRuntime 导入候选公开模块，但 AdbFlowService 由 SyntheticTransport、TestClock、CancelToken、CertifiedMatrix.for_tests 与临时 SecureStateRoot 显式构造，不调用 build_production_service、production_context、production_transport；--out 在候选 repo 内会被拒绝。无 socket/HTTP 模块或隐式真实 adb 路径。

独立 baseline：

    py -3.14 -B artifacts/review/rerun-clones/ota-ea2e55f-crlf/verification/contract_envelope/verify.py --repo artifacts/review/rerun-clones/ota-ea2e55f-crlf --out artifacts/review/reruns/ota-baseline-exact --candidate-sha 1df61a00bd4ba8eb54853603d59335c385a6016a

实际 rc=1，真实基线红而非工具崩溃；耗时 9883.896 ms；13/13 selftest、44/73 PASS、29 KNOWN_FAILURE、734/782 assertions、0 ERROR、B2 14/M2 2/M3 8/B4 5，与交付一致。输出 report=5768c8c938b2520df77ef0d9c75df888f0b20bc40b5d48eaa7db1743f1bd71d8、manifest=0dccbdd785b4b5d37635d7377f5c821752afcb003dc430adb1ff11c02eee3dec、conclusion=3a6949f7c20df3e8bad3cb425a6d5a55133f825c73c7747b2bcef2017182041f，三者与交付逐字节相同。使用核心 autocrlf=false LF 克隆时 report 哈希因 branch/行尾字段不同而变，但结论、case/assertion 计数与结论完全相同；采用与交付相同的 CRLF 源码、LF verifier 布局后达到逐字节重现。

独立 selftest：py -3.14 -B artifacts/review/tools/ota_selftest_driver.py --verifier ...verify.py --repo ... 对原始 run_verifier_self_tests 的 QA 驱动，rc=0、840.031 ms、13/13 PASS；证据 artifacts/review/reruns/ota-selftest.json SHA-256 47251b35bcfbe8c6e55c79c0b73a942d54d4340be06b3ee151e2c4772cc3512d。

动态边界复核：QA 自有 ota_audit_runner.py 仅安装 CPython audit hook，不改 verifier 字节或断言。另一次 rc=1、9701.245 ms，report/manifest 哈希仍与交付完全相同。审计日志记录 384 次 subprocess.Popen：icacls.exe 365、git 18、whoami.exe 1，ADB 0、Python 子进程 0；socket/os.system 事件 0；632 个写 open 事件全部位于系统临时 adbflow-contract-envelope-* 根或 QA 输出目录，越界 0。audit log SHA-256 e36bc7480e3732238c6adc4a13f4692231047e2dd92df76c66e0a35715e8ca25。结论：未触真实 ADB/网络，未向生产目录或他方目录写盘；只有临时 state/ACL 辅助与三个明示输出。

### 3.2 tp-android-eng

静态审计：p0_regression_runner.py 仅用 subprocess 启动 sys.executable 的隔离 unittest worker；每个 worker 的 TEMP/TMP/TMPDIR、结果、observation、pycache 位于一个 TemporaryDirectory；PYTHONPATH 指向只读 candidate/src 与本 test oracle。ProcessHarness 的文件型假 ADB 用 SubprocessAdbTransport(Path(sys.executable), leading_args=(tests/p0_fake_adb.py, fixture))，子进程读外部临时 fixture、写临时 marker/counter；它不解析 PATH 或真实 adb。无网络库、生产 transport、凭据或生产状态路径。显式 --json-out/--markdown-out 无默认且不位于 repo；本次写到 QA artifacts。candidate/ 与 oracle/ clone 运行后均干净。

独立 harness：cwd 为 tp-oracle-1837817 clone，PYTHONPATH=candidate/src;oracle，命令 py -3 -B -m unittest tests.test_p0_harness -q；rc=0、wall 3072.647 ms、unittest 8 tests/2.630s、OK。

独立固定 runner：从 tp-oracle clone 执行 tests/p0_regression_runner.py --candidate-root <tp-candidate-1df61a0 clone> --mode all --include-pending --json-out <QA artifacts/review/reruns/tp-runner.json> --markdown-out <QA artifacts/review/reruns/tp-runner.md>；rc=0、38213.066 ms。candidate.commit/production_src_last_commit 均为 1df，source match=true、clean=true；oracle 为证据 HEAD 183（其测试代码与 b8dd 相同，183 仅加证据）。harness 8/8、controls 3/3、BASELINE_EXISTING RED 21/21、unexpected/collection errors 0、5 SPEC_ONLY；32 个实跑 case 的 outcome 和子 rc 与原 JSON 逐项相同，21 红项子 rc=1。新 JSON SHA-256 dcdd89b16361f387bf7ef9165a7c856f5f1a6b80fa06c06c3664f5d4752dee87，新 md 5743e29e49322de453c0392b708bc8762ad8697a122dc94c327a7116a464f14d；与交付字节不同来自新生成时间、每例耗时与 oracle 证据提交标识，不是结果冲突。

补充原套件回归：九个原测试模块显式运行 rc=0、12652.597 ms、85 tests/12.080s、OK。普通 discovery（同 env/cwd，py -3 -B -m unittest discover -s tests -p test_*.py -q）rc=1、24079.336 ms、116 tests/23.332s、FAILED (failures=21)、errors 0；这与报告 116/21/0/无 skip 一致，且 21 项正是 BASELINE_EXISTING 预期红，不是收集崩溃。

### 3.3 qa-eng

静态审计：run_redteam.py 只对候选做 git rev-parse/diff/status 前置，固定 BASELINE_SHA=1df，并拒绝 --out 位于 --repo 内；导入候选 transport 只为读取 pin 常量，不构造 production transport。fixtures.ScriptedTransport 仅将调用写入工作 temp journal；真实本地子进程只运行 worker.py 的 sys.executable，环境移除 PYTHONPATH，state/lock 用 TemporaryDirectory 外部根。selftests 的 OS-lock mutant 先 shutil.copytree 到临时根，仅改临时 locking.py，不改候选源码。无 socket/网络导入，无真实 adb 路径，输出只写指定 --out 与临时根。

独立 harness：qa_races_selftest_driver.py 在全新 temp 根调用原 predicate_selftests + os_lock_mutant_selftest，rc=0、1177.650 ms、4/4 PASS；JSON SHA-256 77ad2cef1cebc4953f2896e966392b0d634ce62cbe5dcadb78b98e13d513cc95。

独立全量：

    py -3.14 -B <qa-races clone>/verification/p0_races/run_redteam.py --repo <qa-races clone> --out <QA artifacts/review/reruns/qa-races-crlf>

实际 rc=1（真实基线红，不是工具崩溃），耗时 20653.310 ms；PASS 11、KNOWN_FAILURE 15、意外 FAIL 0、BLOCKED 0、NOT_RUN 0、SELFTESTS 4/4。LF detached clone 的 26 项结果也复现，但 raw baseline_hashes 不同；按交付 CRLF 源码环境复跑后 summary=6dd08af9a01e6f07f99e3dc43947a47e2b709a3dff53206763cd2ab7d5cf0bf5、manifest=3bc77dcf3b0d7f0d5f8ad67302a232f1ff91d2b4cd665b6cbc0b1f310224ac15、self_tests=ddacaead87ea938eafb88bddf55f1a937473b9f9d48faa1f1238c57d2a4ba71c、report=a6f8033896969d08dcb2e6c5b63bd5055f01db31af424ec100281dd2952630ed，29/29 manifest 文件逐项与交付相同，两个 manifest 字节也相同。候选 clone 运行后保持干净。

## 4. 契约、架构术语与权威映射原则

冻结 e0 的文本依据如下，均针对精确 1df Git 对象：

- verified 契约：src/adbflow/contract_v1.json:735 与 docs/phase1/contract-v1.md:81 明定 verified=null when observations are uncertain；true 只用于 PASS observation predicates。
- operation reason 闭锁：contract operations_reasons 是逐 operation 白名单；PRODUCTION_ADB_UNTRUSTED 只在 inventory（可读契约 docs/phase1/contract-v1.md:160），intent.dispose 列表见 contract_v1.json:718 起、docs:217。
- 写后事实：contract_v1.json:800/807/1064 与 docs:229/247/253 要求 initiated=true 后结果不明保留 pending、OUTCOME_UNKNOWN、不重发；write_dispatched 的机器定义是本次调用是否把写交给 ADB（contract_v1.json:733）；release_lock 不清 pending。
- pending schema：contract_v1.json:1409/1430 与 docs:109 明定 intent_id=uuid4_lowercase，intent.list 用同一 pending_intent shape（contract:1508、docs:123）；IntentStore._validate 却仅检查 str（intents.py:25-42），archive 直接把未校验的 intent_id 拼进目标名（intents.py:66-75、state.py:230-241）。
- 处置与标识：intent.dispose 的本地写是 archive_operator_disposed_when_matching_pending（contract:1583、docs:217/219），但 workflow.py:577-586 先调用 _auth 并要求 wifi_open_apply；_auth 把过期/撤销统一变 AUTHORIZATION_EXPIRED（workflow.py:122-128，auth.py:71），该 reason 不在 intent.dispose 白名单。

架构师术语不得由外部报告自行占位。协调者已澄清：架构师 B2 指 pending 原目标 SSID / 跨目标自动归档；ota 的 B2 是 verifier 自命名 unknown/empty/bad/truncated/timeout verified 语义家族。正式附录保留 ota 原 case_id/家族名，但只把它映射为 QA-OBS-UNKNOWN，可能的架构族为 BL-01（未知观测），由架构师逐项定族；绝不写成架构师 B2 违约。tp 的 manifest 明确给 Item100 BL-01（观测真值/未知）、Item101 BL-02（派发与 pending 真值/生命周期）；qa-eng 的 RT-B4 与 RT-B2 重叠可按实际不变量映射。当前可核验对象中缺少 BL-03～BL-05 的逐字权威定义，因此本附录对 B3/M1/M2、schema/path 等只保留原 case/CR 和可验证不变量，不猜测填入 BL-03～BL-05；由架构师签发权威映射后再入正式缺陷表。

## 5. ota 29 项逐类核对

| 保留的原家族 / case_id | 1df 实际与断言 | 冻结/源码证据 | 独立判定 |
|---|---|---|---|
| B2 unknown 家族 14：B2-wifi-status-empty, invalid-encoding, truncated, non-parseable, oversized, read-timeout；B2-google-guide-malformed-package, read-timeout；B2-connect-prewrite-empty；B2-wifi-manual-completed-truncated；B2-google-verify-empty-account-observation；B2-wifi-recover-malformed-sample；B2-inventory-malformed-host-output；B2-check-malformed-sdk-observation | Surface/exit/whitelist 等其余断言通过；唯一失败 verified_semantics。1df 在未知读数/超时输出 verified=false 而非 null；写前与 pending 保留等控制成立 | contract:735、docs:81；Outcome.verified 默认 False，workflow._out 不按原因显式置 null | 直接冻结契约缺陷 QA-P0-UNKNOWN-VERIFIED-01，中高；fail-closed 大多零写，但不确定性与确定否定混淆。B2 为原 verifier 家族名，权威映射为 OTA-OBS-UNKNOWN / 可能 BL-01，绝非架构师 B2。 |
| B2-auth-register-empty-inventory | 空但格式确定的设备表 -> TRANSPORT_DISCONNECTED/20、verified=false；PASS | auth.register 白名单与确定性空集合 | 绿色对照，不是缺陷；证明断言非一律拒绝。 |
| B2-post-dispatch-timeout-unknown | 超时 initiated=true -> OUTCOME_UNKNOWN/20、write=true、verified=null、原 dispatched pending、仅一次写 | contract:807/1064；workflow.py:417-419 | 已有一个核心路径正确，与 14 项 red 区分。 |
| M2-offline-expired-dispose / M2-offline-revoked-dispose | 两项均 rc20 AUTHORIZATION_EXPIRED、pending 原样保留；失败含 disposal rc0、pending archive、reason whitelist、closed schema | contract:718 起/docs:217；workflow.py:577-586；auth.py:71 | 白名单违约 QA-CONTRACT-M2-REASON-01 已证实，中；过期/撤销仍必须成功是 TP 标记待 Item105/契约裁决的强化期望，当前机器契约没有逐字保证，只作修复提案，不能整项当成已冻结成功义务。 |
| M2-offline-active-dispose | 活跃本地授权+离线 poison 仍 PASS/INTENT_DISPOSED、零 transport 调用、归档 operator-disposed、write/transition=false | local_state_writes、local_write_semantics；workflow dispose | PASS 控制支持“该方法本身不触 transport”，不扩大为过期/撤销政策。 |
| M3 8 红：auth.register, check, wifi.status, wifi.connect apply, wifi.manual completed, wifi.recover, google.guide, google.verify completed 的 trust-failure | verify_trust 注入异常后均 PRODUCTION_ADB_UNTRUSTED/20；格式/零写/状态一致等通过，失败是 emitted_reason_within_operation_whitelist 与 must_not_emit_unlisted... | workflow.py:174-178 的 _trust 被各路径调用；contract 仅 inventory 允许该 reason（docs:160） | 直接冻结 operation whitelist 缺陷 QA-P0-TRUST-WHITELIST-01，中；预先 BLOCKED、零目标写/零秘密泄漏，不能吹成写入安全破坏，也不能因 KNOWN_FAILURE 标签忽略契约错。修复需契约 owner 选择扩展白名单或映射现有允许 reason，我方不改白名单。 |
| M3-inventory-trust-failure、M3-wifi-connect-dry-run-trust-bypass | inventory 正确 PRODUCTION_ADB_UNTRUSTED；dry-run PLAN_ONLY 且零 trust/transport/pending | inventory 唯一允许；dispatch dry_run 零调用 | PASS 控制证明 M3 注入有效、dry-run 未误触 trust。 |
| B4-mark-dispatched-state-security-failure / -oserror-failure | 已有一次 initiated mutation；mark_dispatched 抛 StateSecurityError/OSError 后 candidate 输出 INTERNAL_ERROR/30、write=false、device identity_verified=false、pending 仍 armed | workflow.py:407-419 未在 mark 周围保住已返回 dispatch 事实；execute:288-289 通用兜底；contract write 定义/807/1064 | 直接冻结写后真值缺陷 QA-P0-POSTDISPATCH-BOOKKEEPING-01，高；pending 未自动重发是保留优点，但实际 handed 写被写成未写，且 reason/state 错误。 |
| B4-archive-rejected-failure / B4-archive-verified-failure | 已有一次 initiated mutation；archive 抛 OSError/StateSecurityError 后 INTERNAL_ERROR/30、write=false、device identity false；pending 分别仍 dispatched | 同上；workflow.py:421-454 的 archive 不在无损边界内 | 同一缺陷 QA-P0-POSTDISPATCH-BOOKKEEPING-01。OTA 断言只检查 write/pending/device/no-resend，未强制唯一 reason，因此比精确要求 OUTCOME_UNKNOWN 更有节制；核心事实违约已证实。 |
| B4-lock-release-failure | 超时 initiated mutation 后主体本已得到 OUTCOME_UNKNOWN/write=true/dispatched pending，但 with 退出时 FaultLock.release 抛 StateSecurityError，替换为 INTERNAL_ERROR/write=false/device=null；mutation=1、pending dispatched | workflow.py:357-358 with 包住 _dispatch_open；execute:288-289；release_lock 不清 pending | 同一 QA-P0-POSTDISPATCH-BOOKKEEPING-01，高；异常释放改写了已完成的不确定结果与设备上下文。 |
| B4 两绿控制：control-initiated-timeout-durable、control-adapter-exception-durable | 正常记录时保留 write、pending、device，不重发 | workflow 正常路径 | 控制 PASS，支持问题在本地 bookkeeping 异常边界而非断言普遍拒绝。 |

29 项不是 29 种独立根因：14 项确证 null 语义/观测契约；8 项同一 trust whitelist；5 项同一写后 bookkeeping；M2 两项各确证一个未白名单 reason，同时含一个未定稿处置期望。无一项应盲信成“仅是已知失败故合规”。

## 6. tp 21 红项、控制与 5 个 SPEC_ONLY

| 分档与保留 CR/case | 实际与核心不变量 | 独立判定 / 契约性质 |
|---|---|---|
| BL-01 观测真值（Item100）14 红：CR-B1-01 unknown-only status 两例；CR-B1-02 unknown->target+IP drift 两例；CR-P0-02 route 假 IP 三例；CR-M5-01 mixed unknown current+saved target+route 两例；CR-M5-02 写后 mixed unknown 一例；CR-P0-03 unknown nonempty connectivity 一例；CR-M4-01 proxy service stderr 一例；CR-M4-02 guide/verify stderr 两例 | unknown-only 可假 PASS/write 或误 FAIL；unknown 到 target+IP 漂移可 PASS/写；任何带 ip 行中的 Route 地址被 _usable_ip 接受（parsers.py:_usable_ip 约140-168、parse_wifi_status:173起）；跨记录 SSID/SavedNetwork/route 被拼接采信；未知非空 connectivity 被解析为 vpn/portal=false（parsers.py:236-248）并 arm/dispatch；rc0 空 stdout+stderr 服务异常被当无代理/包不存在 | 核心 QA-P0-OBSERVATION-TRUTH-01 高/P0：多例已把不确定/不属谓词的观测写成 verified=true/PASS/ALREADY，甚至真实写；直接违背 verified true 仅限 PASS observation predicate 与安全 fail-closed。精确回退 reason 中，VERIFY_UNAVAILABLE 直接有契约语义；个别 STATE_CONFLICT 是合理解释而非唯一措辞，建议由架构师定标准映射，不因 wording 否定假 PASS/写事实。 |
| BL-02 架构师 B2 跨目标 2 红：CR-B2-01 recover 使用不同但满足的 target B；CR-B2-02 apply 使用不同但满足的 target B | 原 pending 是为 target A；新调用传 B，代码只用 B 的当前 satisfaction 就把 A 的原 UUID pending archived verified、PASS/INTENT_VERIFIED_SATISFIED | QA-ARCH-B2-CROSS-TARGET-01 高，直接命中协调者澄清的架构师 B2。现有机器契约的 INTENT_VERIFIED_SATISFIED 文案自然指原 intent satisfied，但“后续调用目标是否绑定到原目标”及 HMAC 不透明绑定/禁止自动归档两方案仍在 Item105；属已证实的安全缺陷+待契约定稿的补救范围，不擅选 A/B。 |
| BL-02 写后持久化 3 红：CR-P0-01 mark_dispatched / archive / release exception after initiated | real Python subprocess 的 fake ADB marker 证明 mutation-started；候选均 INTERNAL_ERROR/30、write=false、device=null/base、pending 分别 armed 或 dispatched；archive case 最终两样本 incomplete(no IP)，故未获可信满足 | 核心事实违约与 ota 同一 QA-P0-POSTDISPATCH-BOOKKEEPING-01。TP 的 OUTCOME_UNKNOWN/next wifi.recover 期望与 contract:807/1064 的 initiated 后不确定结果相符；mark 异常本身阻塞同次终态观察，不能把无异常写成功当默认真值。 |
| BL-02 M1 mixed receipt 2 红：CR-M1-01 mixed Connection failed/Connection initiated + 可信最终满足；CR-M1-02 mixed receipt + 无终态观察 | 1df 仅见 Connection failed 文本即早判 CONNECT_REJECTED、归档 rejected；M1-01 不再做最终两样本可信满足；M1-02 也不保留 pending/OUTCOME_UNKNOWN | QA-P0-EARLY-REJECT-MARKER-01 高（M1-01/M1-02）；冲突文本不构成 contract 所称 explicit trustworthy rejection marker，且 confirmed 写后必须由可信终态决定，混合 receipt 下早归档违背 contract:807/1064 与“known rejection only after trustworthy marker”。 |
| BASELINE_EXISTING 控制 3/3 | OutOfRangeIdentityScope 既有 1df API37 control；recognized VPN -> STATE_CONFLICT、zero mutation/pending；rc0 且 stdout/stderr 都空 -> GMS_UNAVAILABLE | 控制可采为补充，证明 harness 不普遍判红，也不证明原矩阵外产品通过。 |
| HARNESS_SELF_TEST 8/8 | 原始字节/chunk、permission 边界、阻塞超时、initiated cancel、grandchild pipe/marker、in-process barrier、intent one-shot fault、OS release held-handle fault | 仅证明外部夹具/断言能力，不并入产品 PASS。 |

5 个 PENDING_CONTRACT_DECISION 全部仅 SPEC_ONLY，worker_status=not_run、exit_code=null、outcome=SPEC_ONLY，不计通过或失败：

1. PENDING-B2-OPTION-OPAQUE-BINDING：带密钥不透明目标绑定方案未选。
2. PENDING-B2-OPTION-PROHIBIT-ARCHIVE：禁止后调用自动归档方案未选。
3. PENDING-M2-OFFLINE-DISPOSE：是否让 exact-UUID 本地处置不依赖 live ADB auth，未选；因此 ota/qa-eng 的强制成功期望不能冒充已冻结语义。
4. PENDING-M3-UNCERTAIN-VERIFIED-NULL：统一不确定 reason/scope 口径未选；注意 verified=null 本身在现行契约文字已明定，ota 的 false 违约可独立裁决，但更广的 reason/scope 设计仍不应替 Item105 选择。
5. PENDING-M6-PROTECTED-UTF8-SSID：保护型人工 UTF-8/空格 SSID 未选。

## 7. qa-eng 15 KNOWN_FAILURE 与交叉覆盖

| case_id | 观察 / 不变量 | 独立判定 |
|---|---|---|
| RT-B3-001 approve-open stale overwrite loses committed revoke | 真实子进程 gate 在 approve 读后暂停，revoke 先提交，随后 approve 以旧记录 read-modify-write 覆盖 revoked_at；最终授权可被复活 | QA-P0-AUTH-RACE-01，高风险并发授权一致性；auth.py:173-187 未串行化读改写，revoke:113-118 可被覆盖。机器契约明确单次授权/锁与零写顺序，但未逐字规定 approve/revoke 的进程级线性化/epoch；属 P0 硬化/B3 裁决范围，不能当作原 G1 已测条款。 |
| RT-B3-002 two concurrent approve-open lose one approval | 两真实子进程都从同一 pre-state 读，后写覆盖前写，completed 两批准只留一 | 同一 QA-P0-AUTH-RACE-01；lost update 是实证，需锁/compare-and-swap/journal 等契约选型。 |
| RT-B3-003 revoke commits after final check before Popen dispatch | gate 在最终 _auth/arm 边界后让 revoke 提交，旧 apply 仍 dispatch + PASS | QA-P0-AUTH-RACE-01 的 TOCTOU/权限撤销不立即生效；当前 contract:1062 只要求 armed intent 前再次查授权，未承诺 epoch pin 或跨 Popen 原子排他，故为硬化/契约裁决，不能直接写成 reason 白名单违约。 |
| RT-B3-004 register replaces auth epoch after final check | 新 register 移除/换权后旧 apply 仍 dispatch + PASS | 同上 epoch 失效范围；真实高影响竞态，但修复契约未定稿。 |
| RT-B4-001 mark_dispatched exception after initiated | INTERNAL_ERROR/30、write=false，pending armed；真实本地子进程/fake transport | QA-P0-POSTDISPATCH-BOOKKEEPING-01；与 tp CR-P0-01 mark、ota 两 mark 项三点印证。 |
| RT-B4-002 archive exception after trusted verification | 终态可信满足并 tried archive，异常后仍 INTERNAL_ERROR/30、write=false，丢 verified 事实 | 同一缺陷；ota archive-verified 方法层异常交叉印证。精确修复 outcome 可讨论 OUTCOME_UNKNOWN 与保留已验证事实的差别，但不得回滚 dispatch/verified，故核心证成。 |
| RT-B4-003 CloseHandle failure during lock release rewrites verified dispatch | 真实 Windows OS lock 已 CloseHandle 后 wrapper 报 LockInfrastructureError；主体已验证 PASS/归档后，context exit 异常改写成 INTERNAL_ERROR/30、write=false、device=null | 同一缺陷；与 ota lock-release 不同故障时点相补：ota 是 initiated timeout，本轮是已 verified terminal 后 cleanup，仍不得抹事实。 |
| RT-B4-004 disk/state persistence error on mark_dispatched | os.replace PermissionError 仅命中 phase=dispatched；armed 写成功、mutation initiated 后回滚为 INTERNAL_ERROR/write=false | 同一缺陷；与 ota mark-state/oserror、tp mark exception 相互印证，本轮到真实 os.replace 层。 |
| RT-B4-005 disk/state persistence error on verified archive | armed+mark+mutation+trusted satisfaction 后 os.replace PermissionError on intent-history；仍 INTERNAL_ERROR/write=false | 同一缺陷；与 ota archive-verified、tp archive exception 相补到磁盘层。 |
| RT-B4-009 non-UUID pending accepted/emitted/not CLI-disposable | tampered pending_id=not-a-uuid；IntentStore 校验接受，intent.list 输出 invalid UUID，CLI dispose 正则拒绝，pending 留为不可处置 | QA-P0-PENDING-ID-PATH-01 高/中高，直接违反 contract pending_intent uuid4_lowercase 与 intent.list 同 shape（contract:1409/1430/1508、docs:109/123）；intents.py:25-42。需本地状态损坏前提，不能称正常生成 UUID 的路径普遍错误，但 fail-closed schema 未落实。 |
| RT-B4-010 non-UUID parent traversal escapes root through archive | intent_id=../../rt-escape-...，既有 pending+稳定 satisfaction 自动 verified archive，目标逃出 state root | 同一缺陷，路径穿越写入本地状态根外；intents.py:66-75、state.py:230-241 未把目标限制在 directory root。高安全/完整性；与 B4-009 同根不同后果。 |
| RT-M1-002 write output text Connection failed alone early archives | raw 单文本即 rejected archive、CONNECT_REJECTED/30，不保留 dispatched pending | QA-P0-EARLY-REJECT-MARKER-01 部分/待定稿：事实可采，但现行契约只写“trustworthy rejection marker”未定义可信语法/通道。tp mixed receipt 已直接证实冲突文本早归档错误；仅为 Connection failed 单文本是否足够可信，应架构师定标记规则。不是冻结白名单违约，属 BL-02/M1 硬化。 |
| RT-M1-003 write permission text alone early archives | raw Permission denied 文本即 archive rejected、BLOCKED/PERMISSION_DENIED | 同 M1-002，文本可信边界待定稿；不自动把单文本等于不可信，也不据外部自称 M1 并入原矩阵 PASS。 |
| RT-M2-001 expired local disposition / RT-M2-002 revoked local disposition | 两项 BLOCKED AUTHORIZATION_EXPIRED/20、pending 留、无 transport；违反 whitelist 与期望本地成功 | 确证 QA-CONTRACT-M2-REASON-01 的 reason 不在 intent.dispose 白名单（contract:718、workflow:577-586）；“仍必须 dispose 成功”与 tp PENDING-M2 冲突，待 Item105/契约，不擅定。 |

11 个 PASS 是补充控制，不是正式 QA：RT-B3-005..008（入口过期/撤销、offline、不同故障跨进程 canonical lock）；RT-B4-006/007（mark 前/后强杀保留 pending 并阻断重发）、008（坏 schema 额外字段 fail closed）、011（recover 身份不匹配保留）；RT-M1-001（不同 canonical device A/B 不互档）；RT-M2-003/004（offline active dispose、wrong valid UUID 拒绝）。它们限定了缺陷范围，有助防止把全部路径误报成红。

外部 PASS 自身不加总：ota 44、tp 3 控制、qa-eng 11 均仅是各自脚本的局部断言成立或控制，不是独立 QA 正式 66 项扩展，也不消除已证实红。

## 8. 三组重叠、差异与冲突

| 不变量/故障点 | ota | tp | qa-eng | 综合 |
|---|---|---|---|---|
| unknown/不确定读数的真值 | 14 项 verified=false vs null；写前等安全控制保留 | B1/M4/M5 14 项，含假 PASS/ALREADY/写与 service stderr 误判 | 无直接重复 | 两层互补：ota 证字段/闭合契约，tp 证下游实际假肯定和写风险，均证实。 |
| pending 原目标绑定 | 无；其 B2 是命名空间异名 | CR-B2-01/02 同设备不同 target 可自动归档 verified | RT-M1-001 不同设备 A/B 不互档 PASS | tp 红与 qa-eng 绿不冲突，合起来说明现实现按 canonical device 隔离、却不绑定原目标，精确命中架构师 B2。 |
| initiated 后 mark/archive/锁释放 | 5 个方法层故障；含 rejected 与 verified archive、timeout lock release | 3 个真实子进程 marker 故障：mark/archive incomplete/release | RT-B4-001..005：方法异常再加深到 os.replace、CloseHandle | 强相互印证，ota 覆盖 archive rejected/verified 差异，tp 证真实 mutation-started，qa-eng 证磁盘/释放异常；同一根因族 QA-P0-POSTDISPATCH-BOOKKEEPING-01。 |
| 写后 raw 文本早归档 | archive 异常属本地故障，不是文本判定问题 | M1 混合 receipt：冲突文本+可信满足/无终态，直接早归档 | RT-M1-002/003 单文本 Connection failed/permission 即早归档 | tp 已证混合歧义违约；qa-eng 扩展观察单标记信任，是否单文本足够可信待契约；ota 不重叠此项。 |
| M2 本地 dispose | 活跃 PASS、过期/撤销 KF；断言成功+白名单 | 仅 SPEC_ONLY，不计通过/失败，明确 offline dispose 待 Item101/105 | M2-003 offline active PASS、wrong-id PASS；expired/revoked KF + 白名单 | 实跑结果相互印证；政策层面存在分类冲突：ota/qa-eng 把“仍应成功”写成红期望，tp 将其留待契约。正式附录只采 reason 白名单违约，不采未批准成功义务。 |
| 授权并发/撤销复活 | 无 | 无（其 M1 是写后 receipt，不是授权） | RT-B3-001..004 | 唯一来源；高影响但属 P0 并发硬化/契约选型，不当原 G1 已签条款。 |
| pending 字段/路径 | pending schema/退出控制正常，不测恶意 non-UUID | B4-008 坏额外字段 fail closed PASS；没测 nonUUID/traversal | B4-009/010 证 nonUUID 接收/输出/不可处置与穿越 | 与契约 pending_intent schema 明定冲突，外部专有新高严重度，不因危险输入由本地损坏引入而忽略。 |
| M3 trust reason / 未知 API | M3 8 红；G2 控制 pass | 无独立 contract-envelope matrix；D-QA-G2-01 只作绿控制 | 无 | ota 独立证实 operation reason whitelist 违约。与真实只读 G2 的 UNVERIFIED_COMBO/UNSUPPORTED_OS 路径不矛盾：G2 在正确 pin/trust 下走身份边界。 |

## 9. QA 缺陷登记与性质

下列 ID 是本 QA 附录新命名，避免把各外部团队的 B/M/CR/RT 编号混成同一体系；外部原 ID 均保留在前表。

| QA 缺陷 ID | 范围 / 严重度 | 性质 | 证据 |
|---|---|---|---|
| QA-P0-OBSERVATION-TRUTH-01 | 未知/route/混合/服务异常被当真；高到 P0 | 直接安全/契约观测谓词缺口，非断言过强 | tp 14 个 BL-01 红；contract:735、parsers.py:140起/173起/236起 |
| QA-P0-POSTDISPATCH-BOOKKEEPING-01 | initiated 后本地 mark/archive/release 异常回滚 write/device/verified；高 | 直接冻结写后事实违约 | ota 5、tp 3、qa-eng B4-001..005 |
| QA-P0-TRUST-WHITELIST-01 | 8 操作 trust 失败发未在该操作白名单的 reason；中 | 直接机器 operation whitelist 违约，fail-closed 优点保留 | ota M3 8；workflow.py:174-178、contract reasons |
| QA-P0-UNKNOWN-VERIFIED-01 | 未知读数 verified=false not null；中高 | 直接 machine/可读契约语义违约 | ota B2 14；contract:735/docs:81、Outcome 默认 False |
| QA-CONTRACT-M2-REASON-01 | expired/revoked dispose 发 AUTHORIZATION_EXPIRED 非白名单；中（若无法解除 pending，运维影响可升） | reason 白名单确定性违约；成功处置义务未定 | ota M2 两项、qa-eng RT-M2-001/002；tp PENDING-M2 |
| QA-ARCH-B2-CROSS-TARGET-01 | pending A 可被后续 target B 自动归档 verified；高 | 架构师 B2 已确认的安全缺陷；修复 A/B 仍待 Item105，现行机器契约绑定表述不足 | tp CR-B2-01/02；qa-eng RT-M1-001 为边界控制 |
| QA-P0-AUTH-RACE-01 | approve/revoke/register 竞态丢撤权/批准、撤销后旧 apply 仍写；高 | P0 并发硬化，契约未逐字冻结线性化/epoch，须架构裁决后修 | qa-eng RT-B3-001..004 |
| QA-P0-PENDING-ID-PATH-01 | 非 UUID pending 被输出且不可处置；父目录穿越 archive 逃根；高 | 直接 pending schema 违约 + 本地持久化完整性缺口；需本地损坏前提 | qa-eng RT-B4-009/010；contract:1409/1430、intents.py:25-75、state.py:230-241 |
| QA-P0-EARLY-REJECT-MARKER-01 | 混合写 receipt 即早归档；单文本标记边界未定 | 混合 receipt 直接写后规则违约；单文本何谓 trustworthy marker 属契约硬化 | tp CR-M1-01/02 已证；qa-eng RT-M1-002/003 部分/待定 |

B3 并发、M1 单文本 marker、M2 成功处置、B2 不透明绑定、M3 统一 reason/scope、M6 UTF-8 SSID 均不得由本附录替 owner 选择规范。本附录只登记哪些行为已越过现行明定不变量、哪些是已复现但修复语义待定稿的硬化，不改白名单或生产。

## 10. 对已发正式 QA 结论与签收措辞的影响

历史事实保持：

- 原 G1 66/66、fail0、F01-F17、API29 3/3、API37 9/9 是正式 QA runner 对原 66 条断言的结果，真实、可审计，不因新反例变成假计数。这些新 fault/parser/race/path 条件未在原 66 条里执行，因此不是“已签的 66 条失败”。
- 真实只读 G2 9/9、D-QA-G2-01 CLOSED 只覆盖受授权且当时实际执行的 9 个 envelope（固定有效 pin、单 CMF、read-only，零写）。这些外部离线故障不改变那 9 个真实响应；不重开真机、不开放写、不扩展认证矩阵。原 G2 发布结论本就 No-Go，仍 No-Go。

但原 G1 SIGN 的已发布正文写的是“仅精确 1df 源码的公开接口/CLI/fake-process 层，66/66”，没有逐项 NOT_COVERED。新证据表明至少 verified=null 字段、trust reason whitelist、initiated 后 bookkeeping、pending schema/path 等是 1df 当前冻结 v1 的真实违约；若把 SIGN 概括成“1df 完全符合冻结契约/G1 全面通过/可进入修复后放行”，该概括已被证据反证，必须停止使用。正式更正以新增附录为准，不删除或重写旧 SIGN 证据。

建议并入 QA 签收页面的审计措辞：

> G1-1df ORIGINAL MATRIX: 66/66 PASS, fail 0 (historical, executed scope only). 外部三组独立补充证据已复核为技术可复现；同一 1df 另有已证实、原矩阵未执行的冻结 v1/架构不变量缺陷。G1 SIGN 仅保留原 66 项窄义；更广的“1df 契约完全合规/可放行”解释暂停，不得以本签收作为全面 G1 PASS 或写入前置门。
>
> NOT_COVERED / EXTERNAL RED: QA-P0-OBSERVATION-TRUTH-01, QA-P0-POSTDISPATCH-BOOKKEEPING-01, QA-P0-TRUST-WHITELIST-01, QA-P0-UNKNOWN-VERIFIED-01, QA-CONTRACT-M2-REASON-01, QA-ARCH-B2-CROSS-TARGET-01, QA-P0-AUTH-RACE-01, QA-P0-PENDING-ID-PATH-01, QA-P0-EARLY-REJECT-MARKER-01。其中冻结明文违约须由 lead/架构师/PM 分派 contract-owner 或 H0 修复后再由我方正式 QA 对新钉 SHA 复验；外部 harness PASS 不替代正式复验。
>
> G2-1df REAL READ-ONLY: 9/9 envelopes PASS 且 D-QA-G2-01 CLOSED 仅限已执行只读窗口。真机写入、连接正例、人工/Google/AP/GMS 资源仍 NOT_RUN；发布 NO-GO，认证矩阵不改，真机授权不扩大。

升级对象与摘要：

- workflow-automation-lead：协调三项 P0 修复排期，要求 owner 对 B3 并发、M1 marker、M2 disposal、B2 绑定/禁归档作明确契约选择，冻结新 H0 后交 QA 正式复验；不要把外部红并入原 66，不要把 SPEC_ONLY 计通过。
- 架构师：签发 OTA B2 家族到 BL-01～BL-05 的权威映射并补齐 BL-03～BL-05 可审计定义；裁决 B2 跨目标、M2 过期/撤销本地处置、B3 串行化/epoch、M1 trustworthy marker、M3 trust reason、nonUUID/path schema。优先确认已有明文违约的 UNKNOWN-NULL、TRUST-WHITELIST、POSTDISPATCH、PENDING-SCHEMA/PATH。
- PM：以已证实缺陷保持 1df 文字更正/发布 NO-GO；任何 write/certified release 仍需授权资源、新契约/H0 与我方独立正式 QA，不因三个外部 harness 的 PASS 或修复红灯清空而自动开放。

## 11. QA 本地证据路径

- 本附录：docs/qa/external-supplement-review-1df61a0.md
- 机器摘要：docs/qa/evidence/external-supplement-review-1df61a0.json
- ota 原始归档与解包：artifacts/review/contract-envelope-ea2e55f.tar、artifacts/review/contract-envelope-ea2e55f/
- tp 原始归档与解包：artifacts/review/p0-regression-1837817.tar、artifacts/review/p0-regression-1837817/
- qa-eng 原始归档与解包：artifacts/review/p0-races-a944cf2.tar、artifacts/review/p0-races-a944cf2/
- 隔离 clone：artifacts/review/rerun-clones/
- ota 重跑与审计：artifacts/review/reruns/ota-baseline-exact/、ota-baseline/、ota-selftest.json、ota-audit/、ota-audit-events.jsonl
- tp 重跑：artifacts/review/reruns/tp-harness.*、tp-runner.json/.md/.stdout.md/.stderr.txt、tp-discovery.*、tp-original85.*
- qa-eng 重跑：artifacts/review/reruns/qa-races-selftest.json、qa-races-full/、qa-races-crlf/、qa-races-crlf.stdout.txt/.stderr.txt
- QA 自用驱动脚本（仅 artifacts，未改外部提交）：artifacts/review/tools/

以上 artifacts 均在 .gitignore 的 artifacts/ 下，不提交进 QA Git 历史；监督文档仅新增于 docs/qa 及其 evidence，不修改原矩阵、原 G1/G2 记录或任何生产/契约文件。
