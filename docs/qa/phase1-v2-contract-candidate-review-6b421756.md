# AdbFlow v2 hardened 契约候选、c85afac HOLD 与 90c5b5f0 修正 freeze 独立 QA 复核

| 项 | 值 |
|---|---|
| 文档 ID | `QA-V2-CONTRACT-REVIEW-6B421756-C85AFAC-90C5B5F0` |
| 日期 / 时区 | 2026-12-28 / Asia/Shanghai |
| QA 分支 / 审阅起点 | `Xiaowei/adbflow-qa-stage1` / `d16dc4883cbfbc5301a7d39cb76054329e4c8735` |
| 语义候选 | `6b42175667af180b807325bc9966b387db714469`，tree `b504e050fe691d041e953b8d365a028f7ad93bb5` |
| 已替代 c85 freeze | `c85afacfb8b8212dfe7d3c0d99036328bb498862`，tree `64058234b548c07df628f5a315eab5bfff69401f`；当时独立结论 `HOLD`，证据保留 |
| 修正 freeze | `90c5b5f0fec5406e94a8342a12598a680a63aec1`，tree `159e8e9b2cc2d9dde29d966c20ca0106a79f43ad` |
| 当前结论 | **`SIGN_READY_FOR_P0_IMPLEMENTATION`：90c5b5f0 仅作为 QA 接受的权威契约审阅基准；不是产品/G1/G2 PASS或QA最终产品签核** |
| 产品结论 | 非产品 PASS、非新 SHA G1/G2、非真机/认证授权；发布 `NO-GO` 保持 |
| 执行边界 | 未触真机/ADB/网络/凭据；未改候选分支、生产源码、tests、v1 或历史证据 |
| 机器证据 | c85 HOLD：`docs/qa/evidence/phase1-v2-contract-review-6b421756-c85afac.json`；90修正：`docs/qa/evidence/phase1-v2-contract-review-90c5b5f0.json` |

QA 只使用从精确 Git commit 生成的 `git -c core.autocrlf=false archive` 快照。移动工作区仅用于核对当时 branch/HEAD/tree/parent/clean 与归档；内容与测试取自 QA 自有 `artifacts/` 快照。

## 1. Provenance、作用域与不可变快照

| 核验项 | 6b421756 语义候选 | c85afac freeze | 判定 |
|---|---|---|---|
| Commit/tree | HEAD、tree `b504e050…`、parent `1df61a00…` 与 Git 一致，归档时 porcelain 干净 | HEAD、tree `64058234…`、parent `6b421756…` 与 Git 一致，归档时 porcelain 干净 | 通过 |
| Archive | QA 自有 tar 1,085,440 bytes；SHA-256 `1004972cbbdddcc011a4904fddc7f7b50e282317b4c8ef2c5119be2c90857fe5` | QA 自有 tar 1,116,160 bytes；SHA-256 `2df8105faf9b28195a4feaa5fbba3dd5dbd39710622384b0259b387f31117ce0` | 可复现 |
| 解包逐 blob | 72/72 Git blob 相同 | 72/72 Git blob 相同 | 通过 |
| Diff 作用域 | 仅新增 6 个契约/schema/生成文档/工具文件；无生产模块、tests、v1、历史证据改动 | 仅 6 文件 `+405/-75`：两 JSON、两生成文档、renderer/validator；无生产模块、tests、v1、历史证据改动 | 通过 |
| 文件 SHA | JSON `dccd033d…d57faf25`、schema `bf05ff74…6093c6`、MD `e661bbee…e22` 与架构师复算一致 | JSON `4bfbac50…288c79`、schema `999addf0…d2685a`、MD `ac4726ed…4fa8bf`、签核报告 `6fc24272…0c117` 与任务声明/独立计算一致 | 通过 |

**不可变 v1 字节核验失败。** 归档中 `src/adbflow/contract_v1.json` 是 LF Git blob `a3486ef9c1443b40993713e0331bde953f830c3f`，不可变字节 SHA-256 为 `3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e`。契约及 `V1_SHA256` 写的是 `ee9db2a1…612b38`，那是 CRLF 检出工作树的 raw bytes，不是 archive 对象字节。

- 6b 的 renderer `--check` rc 0（220.1 ms），但 validator `--self-test` rc 1（334.2 ms），首错 `contract_v1.json bytes changed`；没有 `VALIDATION_OK` 或自测计数输出。
- 直接调用内部 `self_test()` 会返回 23/23（rc 0）；其中 21 个 mutation run 在注入前即因同一 v1 基线错误失败，属于空过，不能证明每个坏样本被各自规则捕获。只有两个重复 JSON 键语法检查独立成立。
- c85 同样失败：renderer rc 0（501.8 ms），validator rc 1（722.5 ms），仍停在 canonical LF v1 hash。因此正式命令上的 14/46/230/142 与 23/23 计数均未在 QA archive 上产出。


## 2. c85afac freeze 状态、授权与 DRI 映射

**诚实且应保留的部分**：`status=APPROVED_FROZEN_AUTHORITATIVE`、`contract_id=adbflow-phase1-v2-hardened`、`schema_version=2.0`；记录架构师 2026-12-28 对候选 `6b421756` 的签核、Owner 已批 Item105 保守 P0/Option A；开发基线 `1df61a00` 明示仅为开发基线、不继承 PASS、不代表发布；`independent_qa_signoff.signed=false/PENDING`，没有伪造 QA 已签；API37 生产/认证、真机写入/登录/正例/认证/认证矩阵均仍冻结；P1/BL/未覆盖面仍 `NOT_COVERED`。

**FAIL：冻结映射与治理状态不实。** `contract_v2.json` 的 `item_mappings` 同时把 P0 与 P1 都列为 `[100,101,102,103,104,105]`；并把 `Item103` 写成 `cross-process lock/epoch enforcement and fault closure`，把 `Item104` 写成 `catalog/envelope/schema validation and documentation closure`。这与架构权威映射不符：B3/auth 是 `Item102/BL-03`；P0 只跟踪 `[100,101,102]`，P1 跟踪 `[103,104]`；Item105 是 Owner 决策/发布闸门而非新 BL。该错位会把 DRI、缺陷关闭和 QA gate 对错人。

九个 QA 缺陷 ID 在 c85 `item_mappings` 中出现次数为 **0**。虽然 `architect_signoff.approved_counts` 列了 46/230/142，却没有冻结到 Items/BL 的 9 项 QA join key 与 closure。`release_gates` 又把 `this_freeze_commit_release_confirmation`、`production_implementation_start` 写成 pending，未反映架构师已经给出“只有元数据修正且语义投影不变即发布确认”的条件裁决。因此 c85 的 `final_authority=true/authoritative_runtime_contract=true` 不能单独支撑最终签收或生产开闸。

所需修正只涉及元数据、生成文档与校验：按第 5 节重写 P0/P1/Item103/104/105 与九个 `qa_defect_id` 映射；将 release confirmation 表述为架构师已批准/待精确修正提交核验，independent QA 仍 `PENDING_NOT_SIGNED`；把生产启动从“待架构确认”改为“可在经接受的修正 freeze 后启动隔离修复”，但明确冻结对象不是产品 PASS。不得触碰 reason/exit/verified/OptionA/M2/B3/SSID 行为语义，不得提升 `NOT_COVERED`。

## 3. 语义与契约内容复核

下表针对精确 c85 archive。`PASS` 只表示规范/枚举/字段在所审范围满足，不表示生产实现或产品 PASS。

| 审阅域 | 判定 / 严重度 | 实际核验与边界 |
|---|---|---|
| 1 身份、唯一源、生成、v1 | **FAIL（冻结治理）/ BLOCKER** | `contract_id/schema_version`、JSON 唯一源、renderer rc 0、生成哈希稳定通过；映射与不可变 v1 校验失败见 §1–2。 |
| 2 Option A 唯一 | **PASS** | `sole_allowed_branch=true`；跨目标 auto archive/verified、持久 target SSID/tag/secret 均 false；pending 14 字段无 SSID/token/password/HMAC。仅同次存活 invocation 一次性内存能力确认；重启/未知/他目标满足不归档；仅 explicit local disposition 或已持久 verified=true finalizer，finalizer 不读目标。 |
| 3 reason / 出口表 | **静态 PASS；运行时 BLOCKER** | 46 reason、230 行、230 唯一 id/签名、14 操作+invalid_request、142 v1 组合；v1 映射 46/142 保留；严格 JSON 拒重复键。静态计数/枚举正确，但见 §4 的返回前校验与 Popen ambiguous-launch 缺口。 |
| 4 verified / 三态 / 安全路径 | **规范 PASS；schema FAIL** | `OBSERVATION_UNAVAILABLE` 与 `READ_TIMEOUT` 均 verified=null；true/false/null 封闭；只有双新鲜完整 POSITIVE no-op 或双新鲜 TRUSTED_NEGATIVE+CLEAR route/VPN/proxy/portal 可写；其余零写。`observed_transition=true` 仅同次 pre-negative/post-positive 双证；无 rc0/空/文本 PASS 规则。schema 反例见 §4。 |
| 5 Popen / marker / 故障 | **默认规则 PASS；Major coverage 歧义** | armed write-ahead、Popen 成功 write=true、持久失败保留 armed/unknown 并禁重放；超时/取消/内部异常/锁清理/序列化不抹写/设备/pending。Popen 后 marker `enabled_exceptions=[]`，未知文本只留 pending/null；Popen 前仅整条精确认证 grammar+命令/对象绑定。缺口：启动调用抛错但无法证明未 invocation 的 exit/state 未明定。 |
| 6 B3 | **规范 PASS；G1 BLOCKED / Major** | canonical usb raw-serial sha256 key；同设备一份 canonical lock + 持久非负单调 revocation_epoch；覆盖 auth RMW/final check/arm/Popen/dispose；revoke +1/旧代次拒/不复活，Popen 前零写，Popen 后留写；获锁/所有权/CloseHandle fail-closed。authorization schema 无 epoch，pending 无 generation/fence/lock token；真实 OS 锁/子进程未实现未跑，白盒 B3 断言先 BLOCKED。 |
| 7 M2 dispose | **核心 PASS；Minor AMBIGUOUS** | 四 reason 白名单；LOCAL_DISPOSITION_RECORDED PASS/0/null/LOCAL_INTENT_METADATA；本地无值确认、纯本地、无后台、原子归档清 slot、audit 嵌套原 pending 全事实、不改历史、不复活授权/零当前写。minor：allowed_local_auth_states 含 LOCAL_AUTH_RECORD_ABSENT，exit 表无同名 state 行，需明确归 offline 行或删该项。 |
| 8 pending ID / path | **PASS** | canonical lowercase UUIDv4 完整锚定 pattern；拒 uppercase/brace/版本变异/额外段/空白/非字符串。canonical fixed root、当前用户 ACL、四个子目录；basename 由 key/UUID+封闭 literal 派生；拒 absolute/盘符/UNC/斜杠/冒号/ADS/dotdot/percent/escape/suffix/symlink/junction/reparse/TOCTOU swap；错误不回显可控路径，根外写零。全局 INVALID_REQUEST 哨兵处理语法坏输入。 |
| 9 protected SSID / open | **PASS** | protected 完整有效 UTF-8 content bytes 1–32；仅去至多一个终止行结束符（末尾 CRLF 去两字节，否则 LF/CR 去一字节；无终止符仍候选）；保留原编码/大小写/U+0020 前导尾随内部/标点/Unicode；禁 trim/NFC/NFD/NFKC/NFKD/casefold/lower/upper/escape/reencode；拒 empty/33+/invalid UTF-8/NUL/剩余嵌入 CR/LF/surrogate；只内存原始字节精确比较，protected 禁入 ADB argv/env/stdin、日志、state/pending/history、evidence/error/plan/临时文件。open `^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$` 独立，仅同次 open apply 恰好一次 argv/远端目标窄例外。 |
| 10 schema / 文档自洽 | **FAIL / BLOCKER** | 顶层/记录封闭、基本 enum 和源生成存在；但无明确运行时按权威行校验/validator 失败闭合规范，schema 单独放行 9 个权威期望拒绝实例，见 §4。 |

架构 13 项中，身份/freeze 元数据另有 FAIL，M2/B2/Popen/Rule tables/SSID/UUID/path 核心内容与架构签核一致；其中 `INTENT_VERIFIED_SATISFIED` 仅收尾已持久 verified=true fact，不接新调用/新目标观测验证。

### 13 项架构选择逐项结论

| 架构项 | 结论（仅契约审阅） | 限定 |
|---|---|---|
| A01 身份/JSON唯一源/生成/v1 | **FAIL（c85治理）/语义内容PASS** | id/version/renderer通过；映射与canonical v1执行失败 |
| A02 46 reason全冻结与旧映射 | **PASS** | 46新名、旧两改映射、142审计均在；执行受B02影响 |
| A03 verified/两安全写前路径/transition | **PASS规范；schema缺口** | 无裸bool/默认false/rc0 PASS；schema需运行时行guard |
| A04 cooperative cancel九面 | **PASS** | 仅Popen前、null；post-Popen明确OUTCOME_UNKNOWN；实现重验 |
| A05 trust-pin九面/API37七面 | **PASS** | API37生产仍禁/NOT_COVERED；实现调用计数重验 |
| A06 M2纯本地dispose | **PASS核心；Minor歧义** | local-auth-absent无明确行名需消除 |
| A07 Option A唯一 | **PASS** | 零持久目标秘密、同次内存only、finalizer不新验证 |
| A08 Popen不可逆/marker零例外 | **PASS默认；Major歧义** | ambiguous launch未定；实现故障注入未跑 |
| A09 B3 canonical lock/epoch | **PASS语义；G1 BLOCKED** | 实现必须固定epoch/fence/事件并做真实跨进程复验 |
| A10 protected SSID/open分离 | **PASS** | 原始UTF-8字节/单终止符规则可判定；实现重验 |
| A11 UUID/root/path | **PASS** | lowercase UUIDv4/无跟随换链/零根外写待新H0 |
| A12 schema2.0/历史出口 | **FAIL** | 缺运行时返回前校验/失败出口，schema接受9个反例 |
| A13 verified=true finalizer | **PASS** | 只收尾持久verified=true fact，不产生新验证 |

## 4. Schema、返回前校验与测试反例

contract JSON 是语义权威，schema 诚实注明只是 structural companion。问题不是未把全部 prose 塞进 JSON Schema，而是没有另一项规范性运行时行校验/fail-closed 规则补足它，且 validator 只审静态 catalog，不审输出 envelope。若运行时不用权威表作返回前 guard，schema 放行的坏结果就能进入接口。

用正式 PowerShell `Test-Json`（Draft 2020）及 QA 自写离线子集 evaluator 复测 c85 schema。15 fixture 中 6 个符合权威期望；下列 **9 个应拒绝但 schema 接受**：

1. `VERIFICATION_MISMATCH` 的 `error.code=INVENTORY_OBSERVED`；schema 行约 187–189 只要求 code 是 string，未约束 code==reason_code。
2. FAIL reason 配另一 reason 的 fixed message；schema 行 190–216 只枚举全体消息，不绑定 reason。
3. mismatch 行 `verified_scope=NONE`；schema 未绑定该行的 `ASSOCIATION_AND_USABLE_IP`。
4. write_dispatched=true 但 `write_start_calls=0`；schema 只检非负整数。
5. wifi.connect dry_run 声称 `PRODUCTION_ADB_UNTRUSTED`；operation-level whitelist 不区分放行分支，schema 放行受保护/dry-run pin 误调用结果。
6. `invalid_request` 配 executable mode `apply`；schema 无 sentinel mode 绑定。
7. pending dispatched/write=true/verified=true/observed_transition=false；contract 写后 POSITIVE 要双证置 transition=true，但 pending schema 只做 transition=>verified/write 单向约束。
8. pending verified=false 配 scope PLAN_ONLY；truth 禁止非 catalogue trusted-negative false/错误 scope，schema false 分支无 scope 限制。
9. pending created_at/updated_at 为非法日期文本；2020 `format` 默认 annotation，当前 validator 无 assertion。

合法 inventory positive、post-dispatch mismatch、invalid_request control、合法 pending 被接受；pending extra raw secret、armed+dispatched、write=false+transition=true 等被拒。字段封闭并完备不等于 row/fact 交叉约束完整。

Popen 异常覆盖需补清：c85 `dispatch_policy.popen_success` 约 5029 行只定义成功返回；表约 1755 行只有 `POPEN_LAUNCH_FAILED_OR_NOT_STARTED` / `POPEN_NOT_STARTED`。若启动调用抛错但子进程可能已部分/已启动，不能用该 false 行；现有 OUTCOME_UNKNOWN 行均绑定已知 Popen 成功。应明确 ambiguous-launch 保守规则/行：潜在派发 unresolved、pending retained、verified=null、不自动重发，false 只用于证明未 invocation。

B3 字段审计：c85 schema `authorization` 约 1013–1090 行无 epoch/generation/fence；pending 14 字段无 generation/fence/lock token；contract `ordering_inside_lock` 为五步 prose，无跨进程事件/持久代次 machine schema。架构允许内部布局由实现固定，因此可进入实现阶段，但独立 G1 的 B3 断言在可观测布局、真实 OS handles/barriers 和失败注入之前保持 BLOCKED。

## 5. 阻塞与修正清单

| ID / 严重度 | 文件/行（c85 archive） | 期望 | 实际 | QA 测试影响 / 修正 |
|---|---|---|---|---|
| **B01 / BLOCKER** 冻结 P0/P1、Item103/104、QA join key 与 release gate | `contract_v2.json:8074–8168,8262`；`docs/phase1/contract-v2.md:1192–1211` | P0 `[100,101,102]`，P1 `[103,104]`；Item102/BL-03=P0 M3/M7/N2/N3 auth/trust/B3；Item103/BL-04 P1=M4解析可信度、M6 protected SSID、N1 inventory/no-permissions、N4 contract-transition_rules去重/机器契约收敛；Item104/BL-05 P1=M8文档/支持口径、历史0设备、当前API37阻塞、未来API30–36未验证、脱敏语料/NOT_COVERED；Item105=Owner批准/架构映射冻结/剩余NOT_COVERED/发布闸门（非新BL）；九个 QA ID→Item/BL/closure 与 QA plan 一致；架构 release confirmation 已批准，independent QA 仍 `PENDING_NOT_SIGNED` | status/mapping_status 自称 `APPROVED_FROZEN_TRACKING_MAPPING`，但 P0/P1都列100–105；Item103写成 B3 lock/epoch，Item104写成 schema/doc closure；QA ID在映射中出现0次；release gate写此 commit待 architect confirmation；生成的MD重复错误 | DRI/关闭/复验 join key对错对象；c85不得签最终权威或开生产。按架构权威映射只修元数据/生成/校验；新增P0/P1/103/104/105与9 ID精确测试；QA signoff仍false，不能提升NOT_COVERED |
| **B02 / BLOCKER** canonical v1 provenance与自测空过 | `contract_v2.json:6200`及治理历史；`tools/validate_contract_v2.py:61,451–452,531–604`；`docs/phase1/contract-v2.md:9,1211` | 以 `core.autocrlf=false archive` LF Git对象为唯一字节，SHA-256 `3b1577…3e47e`；render/validate/self-test基线绿，每项坏注入由自身规则拒绝 | 实际 archive LF hash `3b1577…3e47e`，契约/V1_SHA/docs用CRLF worktree `ee9db2…612b38`。正式 validator rc1，14/46/230/142与23/23均未产出；直接内部 self_test 23/23为同一基线错导致的空过 | canonical H0/契约叠加会在A层provenance失败；不能信移动工作区绿。统一canonical LF hash，同步mapping/governance/docs/projection oracle；不能只为保5c把真hash换回CRLF。给self_test增加基线必须绿和失败原因归属断言 |
| **B03 / BLOCKER** 返回前组合校验与validator fail-closed未成为规范 | `contract_v2.json` envelope/`exit_catalog`区；`contract_v2.schema.json`顶层allOf/`$defs.pending_intent`；`tools/validate_contract_v2.py:113–451,592–612` | 任何结构化结果返回前按operation/phase/facts/reason/status/rc/verified/scope/write/pending/overlay匹配唯一权威行；validator自身parse/lookup/serialize失败走契约固定安全出口（写前INTERNAL、写后OUTCOME_UNKNOWN，不能默认false/PASS/v1），并有坏注入 | 静态validator仅审contract/schema/MD；schema是structural companion且放行9个坏结果；无明确runtime-return validation/validator failure规范字段或出口；候选报告把静态检查写成验证器通过 | 不能在schema/validator做好之前冻结H0运行时oracle。增加规范性`runtime_result_validation`（返回前、row lookup、facts/overlay、失败出口、错误诊断）并用实际envelope注入；schema可保留结构层，不应单独当行校验器 |
| **M01 / MAJOR** Popen启动结果不明缺出口 | `contract_v2.json:5027–5032`；`:1755–1777`,`:4541` | 只有证明未启动才`write_dispatched=false/WRITE_NOT_DISPATCHED`；抛错但可能已派发须保守unresolved/潜在派发、pending retained、null、禁重放 | `POPEN_LAUNCH_FAILED_OR_NOT_STARTED`把failed/未启动混在一起；无单独ambiguous launch state，OUTCOME_UNKNOWN现有行均要求Popen success present | simulated partial-start/raise无证明行，可能误zero-write。补清状态/行或规范映射；坏注入验证部分子进程存在不能走false |
| **M02 / MAJOR** B3内部epoch/fence/event不能形成白盒断言 | `contract_v2.json:5580–5605`；`contract_v2.schema.json:1013–1090`；pending 14字段 | 持久单调epoch、CAS generation/fence、所有权/CloseHandle、事件序号/PID/锁token在实现说明中有可观察落点，真实跨进程交错可判 | 只有机制/五步顺序prose；auth schema无epoch，pending无generation/fence；未实现未跑 | B3-01…12真实OS lock测试BLOCKED；不属于语义选择变化，但实现交付必须固定观测契约，不能只查锁文件存在 |
| **M03 / MAJOR** c85新坏fixture缺失 | `tools/validate_contract_v2.py:531–604` | 除旧语义23项，负测覆盖伪final_authority/伪QA signoff/错误或缺失Item映射/9 ID漏映射/release gate假报/语义投影篡改/Markdown漂移，并有绿正控 | 当前仍为原23项，未覆盖多数freeze authority/mapping篡改，又因B02空过 | 即使修好B02后23/23绿，也不能证明冻结治理负测有捕获力；增加fixture并报告新分母，不得只靠存在性断言/自生成自校验 |
| **m01 / MINOR** dispose allowed state与exit state未闭环 | `contract_v2.json:5404–5411`；intent.dispose成功行 | 每个允许本地授权状态映射明确成功/拒绝行 | `LOCAL_AUTH_RECORD_ABSENT`在allowed states中但exit state无明文映射；offline/unreachable/expired/revoked/active覆盖 | 本地无auth record可能无唯一可匹配行；明确归offline或移除，不应影响四核心状态证据 |

## 6. 机器重跑、形成测试与计数

| 命令（QA archive） | 6b421756 | c85afac | 结果 |
|---|---|---|---|
| `py -B -S tools/render_contract_v2_doc.py --check` | rc 0 / 220.1 ms | rc 0 / 501.8 ms | 两生成物匹配 |
| `py -B -S tools/render_contract_v2_doc.py`（QA副本重生成） | rc 0 / 200.8 ms | rc 0 / 228.2 ms | 两文档前后SHA相同，未写其他位置 |
| `py -B -S tools/validate_contract_v2.py --self-test` | rc 1 / 334.2 ms | rc 1 / 722.5 ms | normal validation首错；0个正式结果行 |
| 内部直接`self_test()`（不改文件） | rc 0 / 882.9 ms / 23/23 | rc 0 / 1020.2 ms / 23/23 | 21个run是基线空过，不计有效23通过 |

独立只读QA probe：46 reasons、230 rows、230 unique ids/signatures、14 public ops、15 catalog含sentinel、142 v1 pairs、46 v1 mapping、pending14字段、schema20 top props/74 allOf/11 defs。c85映射中QA IDs=0。PowerShell native Test-Json与QA evaluator的15 fixture结果一致为6/15权威期望；证据JSON保存逐名结果。

语义投影独立复算：按c85 validator的语义键、`json.dumps(ensure_ascii=False,sort_keys=True,separators=(',',':'))` SHA-256，6b与c85都为`5c392c04e0cab969c2e2b10ee26ad6b7cbb8d9a8d6ea725c95d462b9a33e22`，键值逐项相等；schema去description/x-authority metadata后核心相等。这证明c85未暗改已批准行为；投影却把错误v1 SHA纳入，自身也不能证明新增映射/发布门正确。

## 7. QA 计划与机器映射同步

独立 QA 在分支 `Xiaowei/adbflow-qa-stage1` 本地提交 `ba90c08b7f01bb67af0fd56b79b243ec2be5ae37`（父为本轮起点 `d16dc488…`），只改：

- `docs/qa/phase1-v2-hardened-p0-g1-acceptance-plan-2026-12-28.md`：版本1.2；更新13项已签核选择；Option A唯一；P0/P1与9 QA ID权威映射；M2/marker/B3/SSID/UUID状态；去掉旧`PROPOSED`和可选B，保留最终freeze QA接受、实现、新H0、G1/G2、NOT_COVERED边界。
- `docs/qa/evidence/phase1-v2-hardened-acceptance-plan-2026-12-28.json`：机器schema/文档版本1.2，加入`qa_defect_mappings_v1_2`（9 QA ID+Item103/104/105）、`architect_selected_semantics_v1_2`（13项）、权威P0 `[100,101,102]` / P1 `[103,104]`、Item105 gate、QA未签与NOT_COVERED；15项结构断言全通过，JSON解析rc0，markdown与JSON均无`PROPOSED`，无A/B选择。

本报告和证据另作独立QA提交；没有修改候选分支、生产源码、tests、v1或旧证据，没有push/真机/ADB/网络/凭据。“目录/文件哈希”与机器证据中的实际全值绑定；报告若引用缩写，以证据JSON为精确值。

## 8. c85afac 阶段独立最终意见（保留）

**最终签核词：`HOLD`。** c85afac 的语义投影与6b一致，架构13项核心行为没有暗改；但 c85afac 当前不是可接受的最终权威发布对象，也不能据此启动生产修复或形成新 integrated P0 SHA。它不是产品PASS、新SHA G1/G2或真机授权；P1/BL-03–05、API37当前覆盖仍不自动关闭，QA签核仍`PENDING_NOT_SIGNED`。

解除HOLD需至少：

1. 在c85之上只做元数据/生成/校验修正：正确P0/P1/Item102–105与9 QA IDs映射、release confirmation与QA未签边界、NOT_COVERED不提升；行为语义投影逐项比对仍等于已批内容，生成器漂移通过。
2. 统一不可变canonical LF v1 provenance；在QA `git archive`快照上render/validate/self-test基线真实绿并报告计数，修复空过测试，新增freeze authority/伪QA/映射/投影/漂移坏fixture。若规范投影把provenance与行为混在同一SHA，应拆分或公开新的规范化说明，不能以牺牲archive真hash保旧常量。
3. 针对已批13项确认或修订仍阻塞规范的B03（返回前行校验及validator fail-closed）、M01（ambiguous Popen）；M02可在实现交付中固定epoch/fence/事件布局后再做G1，但在真实跨进程证据前B3不PASS。M2 minor映射应消除歧义。
4. QA对新修正commit从Git对象重新archive、核对tree/parent/diff/clean/哈希、重跑反例，给独立接受/拒绝意见。生产可从经QA接受的权威freeze叠加H0进入隔离修复；交付新干净integrated P0 SHA后，另对精确新SHA做G1/G2；真实只读/写入仍需各自窗口/书面授权，认证继续冻结。

**c85阶段不是`SIGN_READY_FOR_P0_IMPLEMENTATION`；当时独立结论是`HOLD`。**
## 9. 90c5b5f0 修正 freeze 独立复核与最终结论

### 9.1 来源、作用域与 canonical 文件哈希

90c5b5f0 的 HEAD/tree/parent、归档时 clean 与 Git 对象一致：tree `159e8e9b2cc2d9dde29d966c20ca0106a79f43ad`，parent `c85afacfb8b8212dfe7d3c0d99036328bb498862`。QA 新 archive 为 1,136,640 bytes，SHA-256 `d919fb7c528ad762c41ef4529355f08eb740992959930162033ce27fca4432b6`；72/72 Git blob 匹配。相对 c85 仅6个契约/schema/文档/工具路径修改，`+372/-145`；没有生产模块、官方tests、v1或历史证据改动。

| 文件 | canonical archive 实际 SHA-256 | 独立判定 |
|---|---|---|
| `src/adbflow/contract_v2.json` | `b4588396c122254b4b31b641ed60c7acc5dc2bc21709284c9ddeaec9d513a5ff` | 不匹配转述 `257552e225be7ca1fbc83e70ccdfdd70cc611ce124f85c2ca2b6dcdc15079070`；转述值实测是候选 CRLF worktree JSON hash |
| `src/adbflow/contract_v2.schema.json` | `932d84e62f1a0316fb42d4b5b05a937d9117baf6e9c219e18ba9e874e93e3fa3` | 与转述一致 |
| `docs/phase1/contract-v2.md` | `4f383ebd710f8dcd523ee25c9dc1d446dcd2bf288a0382c2c382a71aba7dcd70` | 与转述一致 |
| `docs/phase1/contract-v2-candidate-review.md` | `d8056872ae4215c0e0ab61afef2cf2b6a72a72d49ba12b89395a3ef973826380` | 与转述一致 |

90 自身报告没有写错误的 JSON 转述值，因此不需因该 handoff 数字新 commit；但 QA/下游 provenance 与 release 回执只能使用 canonical `b4588396c122254b4b31b641ed60c7acc5dc2bc21709284c9ddeaec9d513a5ff`，不可传播 CRLF worktree `257552e225be7ca1fbc83e70ccdfdd70cc611ce124f85c2ca2b6dcdc15079070`。这是 Major 口径更正，不是拒绝90内容的理由。机器证据保存完整精确值。 另只读对照架构师最终机器报告 `C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-90c-release-verification.json`（非QA证据）：tree/tar/v1/JSON/schema/generated/review canonical值与QA独立archive、字节计数全部相同；该报告明确把 257552…列为 checkout_bytes 辅助值，不是canonical。

### 9.2 canonical v1、实际重跑与逐项失败归属

90 archive 的 `contract_v1.json` 实测 46858 bytes、CR=0、LF=1645、SHA-256 `3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e`。契约 mapping/governance、schema authority、renderer文档和 validator gate 均改为 canonical LF；`ee9db2a122c5c5c76c6af1c7345e987cc501d4887334525d5ab5160829612b38` 仅保留在明确标记的 Windows CRLF auxiliary 元数据，不是 gate。

| 实际命令（90 QA archive） | rc / 实测耗时 | 结果 |
|---|---|---|
| `py -B -S tools/render_contract_v2_doc.py --check` | 0 / 358.4371 ms | 两生成物匹配 |
| `py -B -S tools/validate_contract_v2.py --self-test` | 0 / 1728.843 ms | 14 operations、46 reasons、230 rows、142 v1 pairs；canonical raw LF mode；baseline OK；23/23 |
| 保存输出复核 | 0 / 1685.4292 ms | 23 条 PASS、0 FAIL，最终23/23与canonical baseline标志各1 |
| `py -B -S tools/render_contract_v2_doc.py`（QA副本重生成） | 0 / 845.07 ms | 两文档前后hash仍 `4f383ebd710f8dcd523ee25c9dc1d446dcd2bf288a0382c2c382a71aba7dcd70` / `d8056872ae4215c0e0ab61afef2cf2b6a72a72d49ba12b89395a3ef973826380` |

每个 `SELF_TEST PASS` 同时显示 expected 与 observed；只有 observed 含该注入 fixture 的目标规则/具体原因才记 PASS，例如 illegal status 命中非法枚举、trust-pin 命中非法 reachability、LOCAL verified 命中 local disposition outcome。目标失败不再来自共享基线v1异常。

### 9.3 语义保持、元数据与 validator 强度

独立语义比对：6b signed raw projection `5c392c04e0cab969cce2e2b10ee26ad6b7cbb8d9a8d6ea725c95d462b9a33e22`；90 raw semantic-key projection `b07a413c224e504f1a197f92f059ce8e384d99142e0cb0ee07fcf10b0be2f1d4`。二者唯一差异键为 `v1_preservation_and_mapping`，其中共同字段只改 `v1_sha256`（CRLF辅助→canonical LF），并新增 hash basis/byte length/auxiliary 元数据。仅撤销这四项明确 provenance 更正、其余键原样，hash精确回到 `5c392c04e0cab969cce2e2b10ee26ad6b7cbb8d9a8d6ea725c95d462b9a33e22`；schema去除 description/authority metadata后语义核心相等。因此未借修改投影算法掩盖行为变化，13项已批行为未动。

元数据独立断言 12 项全部通过：P0 `[100,101,102]`；P1 `[103,104]`；Item105为无BL的Owner/发布闸门；Item100/BL-01=truth/verified/两安全路径/UNKNOWN + QA `QA-P0-OBSERVATION-TRUTH-01` + `NOT_CLOSED_BY_CONTRACT_FREEZE`；Item101/BL-02=dispatch/OptionA/M2/UUID-path/marker + 五QA IDs +同closure；Item102/BL-03=trust/verified/B3/auth-transport +三QA IDs +同closure；Item103/BL-04 P1=M4/M6/N1/N4 machine contract convergence +`PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED`；Item104/BL-05 P1=M8文档口径/历史0设备/当前API37阻断/未来API30–36未验证/脱敏语料 +同closure；Item105=`RELEASE_AND_QA_GATES_PENDING`。九条扁平 QA join key 与各 item 内 IDs 双向一致。架构语义与 release confirmation已批，QA仍`PENDING_NOT_SIGNED`且`signed=false`，product pass未声称；设备写/登录/正例/认证仍冻结，API37 production NO-GO；Owner Option A、H0仅开发基线、NOT_COVERED不关闭均为真。

validator 正常路径已 exact-check P0/P1分区、每项 areas/ID/closure、9 join、伪QA签、release分区和冻结边界，并非只查存在性。23个旧损坏注入仍未新增 freeze authority/mapping/伪QA/文档篡改样例；这是**非阻塞测试缺口/建议**：另增 QA-owned metadata negative fixtures并保留绿正控。不能把该建议冒称候选已做。

### 9.4 最终签核意见与条件

- **c85afac 独立 HOLD 保留。** 其归档、canonical失败、元数据错位与 supersession 已留档，不改写成通过。
- **90c5b5f0 可接受为 QA 权威契约审阅基准，具备按 Owner/架构授权从 H0 启动生产实现、形成新 integrated P0 SHA 的契约条件。** 本报告结论：`SIGN_READY_FOR_P0_IMPLEMENTATION`（仅 contract baseline acceptance）。
- **不是产品 PASS、新SHA G1/G2、缺陷关闭、P1/BL/NOT_COVERED完成或真机/认证授权。** QA `independent_qa_signoff` 应继续`PENDING_NOT_SIGNED`；后续必须对生产交付后的精确干净新 SHA 从 Git archive 重跑 G1/G2，才能给产品范围结论。
- G1 强制实现条件：运行时返回前按权威行/facts/overlay验证，validator内部失败按写前/写后精确安全出口；Popen未知/部分启动须保守 unresolved/write-potential，不能误false；B3实现须固定可观测持久epoch/fence/owner/event并完成真实跨进程OS handles/barriers/故障注入；M2 local-auth-absent明确行映射消除歧义。它们不阻止 Owner/架构已授权开始实现，但适用G1未证明前不得签PASS。
- 权威JSON当前`independent_qa_signoff.signed=false`正确，不需为本次审阅改成true。QA在报告/证据记录contract baseline accepted；若治理要求机器可读，可另设`contract_baseline_review`，不得翻转产品签核或真机边界，也不由QA擅改候选。

**最终：c85afac=`HOLD`（保留）；90c5b5f0=`SIGN_READY_FOR_P0_IMPLEMENTATION`仅限已述契约基准范围；新集成SHA产品/G1/G2、真机写入/认证仍PENDING/NO-GO。**
