# AdbFlow v2.1 M7 device_ref 返工候选独立 QA 复核：84d223fe

## 1. 结论

**结论：HOLD_REWORK。** `84d223fedebcad96add64214a97be596b3f428ec` 的 HMAC commitment 主体、归档复现、90c 既有语义保留及多数契约结构改善可确认；但 H1–H4 四项高风险与 M1 中风险仍在同一精确对象中，独立 QA 另有缺 K legacy 路径不可达的阻塞与一个后续 runtime 边界缺口。当前结论不接受为可签发候选，不签发、不定稿、不授权 M7 runtime、最终集成、真机、认证或产品 PASS。

该对象仍是 `CANDIDATE_PENDING_ARCHITECT_SIGNOFF`，`authority.final_authority=false`、`architect_signoff=PENDING_NOT_SIGNED`、`independent_qa_signoff=PENDING_NOT_SIGNED`。7939 的 HOLD/QA 证据与 90c 及 BL01–03 冻结均保留，不继承为通过。QA 只写本报告与机器证据；未改候选、生产 runtime、官方 tests、v1、90c 或旧证据，未 push，未读真实密钥、ADB、账号、真实设备状态或调用外部状态。

审阅起始 QA 分支 `Xiaowei/adbflow-qa-stage1` 干净 HEAD `c08841bdcc949f4862f01fc2773bbde49ede8383`，tree `361a12d992a4ebf86ac79cf447b2211832d52e55`。本报告与同名 JSON 证据组成 docs/evidence-only 交付提交；最终交付 HEAD 在 worker 回执中回报。

## 2. 精确对象、范围、归档和工具重跑

- Git 2.51.2.windows.1 从对象库复算：候选 HEAD `84d223fedebcad96add64214a97be596b3f428ec`，tree `2a77805b18bdd3725415d92fc4103fc1ce7be9cb`，审阅开始归档时 `git status --porcelain --untracked-files=all` 空。随后并行 follow-up worker 为下一 unsigned 候选在同一共享 worktree 写入三个修改文件与两个未跟踪脚本；本报告绑定的是先于这些 WIP 写入、从不变 Git 对象生成的精确归档，未把 WIP 当审阅对象。HEAD 唯一父 `7939b3ea43f9d446935ff3df78d715f3871f4de9`，7939 父 `f41f4501f8b935488fbc6c86b865a42ee6a8bd41`，f41 父 `90c5b5f0fec5406e94a8342a12598a680a63aec1`。
- 相对 7939 只有 7 个允许文件改动：`contract_v2.json`、`contract_v2.schema.json`、`contract-v2.md`、`contract-v2-candidate-review.md`、新增返工 memo、renderer、validator；独立 `git diff --numstat` 合计 **+4461 / −634**。相对 90c 也只有同一 7 个文件（memo 为新增，其余修改）；runtime、tests、v1、README、认证、历史/旧 QA 证据不在差异清单。
- QA 自有 gitignored artifacts 中以精确提交分别实跑 `git -c core.autocrlf=false archive --format=tar --prefix=adbflow-v2-m7-device-ref-contract/ --output=… 84d223fe…` 与无 prefix 命令。**带 prefix 1,505,280 bytes / `8ffdfdc5e24452828e57e053044210c092cddc63720de8819ff9b2c8b4824e2b`；无 prefix 1,505,280 bytes / `f753cadcd07ca72652aad303ade884e49b803f1c7344f201e0387bba17209db1`，均匹配 lead 声称。** 带 prefix tar 有 83 成员（73 文件、10 目录），无 prefix 82 成员（73 文件、9 目录）；剥 prefix 后 73 个 payload 的内容、hash、模式一致，无重复/越界成员。tar 字节可随 Git 版本/平台/命令变化，本报告只固定以上环境与命令；权威成员字节由 Git 对象与 LF archive 哈希确认。

| 归档成员（canonical UTF-8/LF） | bytes | SHA-256 | CRLF / lone CR |
|---|---:|---|---:|
| `src/adbflow/contract_v1.json` | 46858 | `3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e` | 0 / 0 |
| `src/adbflow/contract_v2.json` | 416627 | `a88854628735ec5c3ab87aa02c37db8f8233c912246d5452a949106df02ec1f0` | 0 / 0 |
| `src/adbflow/contract_v2.schema.json` | 135675 | `0db3750e52dee08a1d53959502ec2a8849b6f6b3357dadf70032ee84ea770ae6` | 0 / 0 |
| `docs/phase1/contract-v2.md` | 212962 | `1b50cc41e8081c2747a4419839732fe7c83073f99fac3642a994026d09a0b0b4` | 0 / 0 |
| `docs/phase1/contract-v2-candidate-review.md` | 21311 | `99391eec44636201da89788c97127e727d996daaba0427064b8994775d46a446` | 0 / 0 |
| `docs/phase1/contract-v2-m7-device-ref-r1-memo.md` | 8575 | `5f411ddb1a33278771c491a45c71486de0863499fc31a1ea29303dbfac5806d8` | 0 / 0 |
| `tools/render_contract_v2_doc.py` | 28946 | `f174f8a6e5a4f1e58a58ca75b63a038d10a22b2c2a61986c15dfeaa38be74570` | 0 / 0 |
| `tools/validate_contract_v2.py` | 170594 | `34a49412bdf2fc6b5a52fa8c3420879d1a73953436561aa649b0a8c402dcf140` | 0 / 0 |

全部 73 个文件均可 UTF-8 解码，没有任何成员含 CRLF 或孤立 CR。

静态 AST 审计通过后才解包到 QA 临时根执行：validator 只导入标准库 `argparse/copy/hashlib/hmac/json/re/sys/pathlib/typing` 与候选 renderer，只读候选自己的 v1、contract、schema 与两生成文档；`deepcopy` 注入和合成 K/state root/journal 全在内存。renderer 只写自己的两份生成文档；无参数写模式放在独立解包树中验证重写字节不变。两工具无 subprocess、socket、urllib、requests、HTTP/ADB 调用，不读真实 `auth/authority-map.key`、`open-approval.key`、pending 或设备状态。安全门槛因此可重跑。

| 隔离重跑（Python 3.14.6，-B，清理环境仅保留 Python 与临时目录） | rc | 本次秒 | 实际结果 |
|---|---:|---:|---|
| `tools/render_contract_v2_doc.py --check` | 0 | 0.289412 | 两生成文档均匹配，零写 |
| `tools/render_contract_v2_doc.py`（仅独立解包树） | 0 | 0.194770 | 写回 212962/21311 bytes；写前后 SHA-256 相同 |
| `tools/validate_contract_v2.py` | 0 | 0.346294 | 14/46/230/142，CANONICAL_ARCHIVE_RAW_LF_GATE，projection `cbf083…46e6` |
| `tools/validate_contract_v2.py --self-test` | 0 | 4.415965 | 166/166 |

本次耗时是 QA 独立测量，不要求复现 lead 的墙钟时间；rc、计数、输出与 projection 一致。166 条逐项都有 `PASS` 且 expected 出现在 observed，**无 `NO_EXCEPTION`、无 UNEXPECTED**；组成是 **83 条 syntax/schema/contract 精确注入 + 83 条 in-memory oracle（24 accept、59 reject）**，166 个名称唯一。schema 注入是 deepcopy 后改目标字段并要求特定错误；oracle 实际计算 SHA-256/HMAC、摘要、原始字节、状态机和迁移/授权条件。它不是 166 条只打印 pass 的空断言。局限是它只证明候选定义与内存模型一致，且未覆盖下文 H1–H4/M1 的新反例。

独立标准库 oracle 以 vector serial `ADBFLOW-VECTOR-01`、K=`00..1f`：canonical `29642c54…f3eb`、device_ref `593ad053…63af`、第二装机 ref `6aa6746e…a803`、commitment `50fb91a8…85f3`；另一 K 得 commitment `35219016…df79`，与 ref/canonical 均不同。commitment 域精确字节 `616462666c6f772e696e7374616c6c2e6b65795f636f6d6d69746d656e742e763100`，device_ref 域以同样方法独立计算并分离。计划 keyed display 域也独立得 digest `6e60d456…6dcc`、alias `device-6e60d45661`，仅作为后续 runtime 期望，不证明已实现。

## 3. 13 项逐项判定

| # | 判定 | 证据与边界 |
|---:|---|---|
| A | **PASS** | 精确 HEAD/tree/父链、clean、允许 7 文件范围、90c/v1/历史不改、双 tar 实跑、73 文件 LF/CRLF0、四入口 rc/计数全部独立复现。 |
| 1 | **PASS** | 当前 `governance_boundaries` 无 `architect_release_confirmation`；`APPROVED_2026-12-28` 只在 `historical_90c.historical_release_confirmation_trace`，带 `applies_to_r1=false`；schema 无旧 frozen authority。自测第 1343–1344 行实际注入拒绝。 |
| 2 | **FAIL/HOLD** | schema 已能给 canonical-free `legacy_local_disposition_receipt` 做 `device_ref=null`、无 raw digest/path、保留安全 facts 的封闭验证；但 QA-84D-02 证明冻结 90c 没有 locator/quarantine，路径只接受已存在的 legacy locator/raw refs，K 迁移才创建，缺 K bootstrap 不可达。H1 同时又指示公开 raw digest。 |
| 3 | **PASS（契约）/PENDING（runtime）** | commitment 公式、域、32-byte/64lowercase、ACL sidecar、与 device_ref 域分离、virgin/incomplete/r1/mismatch/corrupt 状态表、ACL-first journal、禁止自动重建与 pre-r1 自 bless 均在 contract/schema/oracle；H3 另证明可信 pre-r1 升级 proof 未封闭。ACL/原子失败尚无 runtime 实现，不把 in-memory oracle 当真实持久证明。 |
| 4 | **FAIL/HOLD** | r1 locator 必填 exact pending byte digest/length、每次可变 fact 原子更新、tombstone、epoch null 非通配、损坏即 INTERNAL_ERROR、lock busy=DEVICE_LOCKED、no-follow/ACL/UUID/唯一性方向可确认（自测 1487–1522）；M1 证明 tombstone 模式/条件/字节流与 cleanup oracle 仍不闭合。QA-84D-02 是 legacy 变体 bootstrap 缺口。 |
| 5 | **PASS（契约字节模型）** | raw `.original.bin` 与 manifest 分离，单文件 schema 不再嵌入 payload；原始 fixture 独立算 **89/`466a7f68…4a27`**、canonical reserialize **76/`0932e985…57b9`**、截断 **44/`045e758e…2776`**，raw 与重序列化不同、partial 不匹配。oracle 实算 raw digest/length，注入重序列化/partial/篡改 manifest 拒绝。真实中断/rename/durability 仍待 runtime fake-root QA。 |
| 6 | **FAIL/HOLD** | 非公开受保护入口、owner/授权 QA operator 显式选择、无 user path、普通 startup/list/read/stat/auth update/dispose/ordinary write 不自动迁移、crash 表方向 PASS；但 H3 可信 backup/source proof 无封闭表示、QA actor 可空任务，H4 journal 未 pin manifest/backup/history/tombstone 字节。迁移完整闭环未成立。 |
| 7 | **PASS（形状）/PENDING（r1 runtime）** | authorization/register/list/revoke/approve-open 的 alias/masked schema 已收窄为 `device-[10hex]` 与 `[REDACTED_HMAC_16hex]`；定向 `[REDACTED]`、MAP、无 prefix slice 被拒，oracle 逐字段拒绝。candidate 诚实写明 frozen 7939 无 authority-map key，计划 keyed display 未实现；这两项仍是 runtime 义务。另有 QA-84D-03交叉字段条件。 |
| 8 | **FAIL（文字一致性）** | token 集合已在 contract/pending/schema/memo/review 统一为 `NATIVE_R1` / `LEGACY_2_0_MIGRATED`、`TRUSTED_KEYED_METADATA_V1` / `LEGACY_UNTRUSTED_DISPLAY_PRESERVED`，旧 `LEGACY_UNVERIFIED` 注入拒绝；但 H1 的 normative receipt/projection/read 文字仍指示公开 raw digest，故公开 boundary 未整体闭合。 |
| 9 | **FAIL（覆盖闭合）** | 166/166、83+83、24/59 与目标断言均真实，新增 r1/legacy/commitment/locator/raw/授权测试有实质执行；但没有反例拒绝 H1 policy text，没有确定 digest UUID/冲突/跨记录 ID、有效可信升级 proof、manifest/backup pin、tombstone 实际字节 cleanup 等断言，不能称旧+新全部闭合。 |
| 10 | **FAIL/HOLD** | public provenance/receipt schema 实际封闭，raw SHA/length/path 注入被独立 evaluator 与原 oracle 拒绝；`original_pending_sha256` 对 canonical compact redacted snapshot 计算，`original_record_sha256` 对 raw member，二者定义分离。H1 仍有三处规范 prose 要公开 digest；H2 的 UUID 形状旁路与 mismatched archive ID 也未关闭。 |
| 11 | **FAIL/HOLD（身份声明 PASS，升级证明 FAIL）** | 独立 `git grep` 7939 实际 runtime：`authority-map.key` 只出现在 contract/renderer 文本，无 src 实现；`auth.py:156-168` 用 `open-approval.key`，redaction 是无盐 alias/mask。新稿诚实降为 r1 实现前置并定义 K/commitment/迁移前置；H3 的可信升级/备份证明仍未冻结，不能靠旧 key 盲 hash 或自签。 |
| 12 | **PASS（形状与诚实标 PENDING）/runtime PENDING** | schema/validator 真正拒绝 generic/MAP/key-slice 字面形状，不依赖不存在的现有键；candidate 明写 frozen unsalted/MAP 不 trusted。独立反例显示仅看形状时 wrong-domain 但形状合法的值仍会被 schema 接受；这必须由后续 r1 runtime 的 HMAC 域来源校验闭合，不能称已实现。inventory MAP 可配非 null ref 的模式组合也未在结构层排除，列入 QA-84D-03。 |
| 13 | **PASS** | Git 版本、精确命令、prefix、两 tar 长度/哈希均实跑匹配；剥 prefix 73 payload 一致，成员 canonical LF 哈希/CRLF0 明确。没有把 tar 字节声称为跨平台固定值。 |
| D | **FAIL/HOLD/PENDING** | A/B/C 多数主体落地且 90c 核心语义保持，但 H1–H4/M1和QA另有阻塞未闭合；架构未签、最终 freeze、runtime/QA 实现验证均明确 pending，未冒充权威。 |

## 4. H1–H4、M1 独立确认

### H1 — 公开 raw-record 摘要指令仍存在：FAIL

`contract_v2.json:5641` 的 `local_disposition_policy.durable_commit.legacy_receipt` 写 canonical-free receipt 携带 `exact raw member digest/length/refs`；`:9990` 的 `device_identity_policy.public_projection.intent_dispose` 写公开 receipt 带 `exact raw quarantine digest`；`:10205` 的 `legacy_2_0_migration_policy.reads.history_archive_audit_export` 又允许安全公开读汇总 `provenance/digest`，未把 digest 限定 opaque archive_fact_id。生成文档在 `contract-v2.md:638,44,87` 原样传播。这与 `disposition_digest.legacy_receipt_digest`、receipt schema 的 opaque-only 字段、memo:14、review:44 及 x-public-boundary 的“raw SHA/长度/路径只 ACL 内部”直接矛盾。

独立 evaluator 接受正确 opaque receipt、拒绝向 `legacy_origin` 注入 `raw_member_sha256` 或 `raw_member_ref`；所以 schema 是正确方向，但 normative prose 仍命令或允许逆向泄露。即使 raw 文件非规范空格，知道候选 serial 后仍可重建旧 JSON 原始字节并比较摘要，绕过 keyed ref。现有 166 自测只改 schema/provenance 字段，未检查 policy/projection/read 文本；需删清三者并用 validator 负例重注入，重生成、重 pin。

### H2 — opaque fact ID 仅形状，可由确定性 digest 派生且无跨记录绑定：FAIL

`migration_fact_id` 出现在 schema:702/865/921/1513/1999/2168，`archive_fact_id` 在 :3236/3405，均只见 UUIDv4 regex。validator:244/317/333/454 也只做 regex 或形状检查。QA 以 `SHA-256(b"QA raw legacy bytes")` 的前 16 bytes 设置 UUID v4/variant 位，得到 `c5c53e32-e287-4fef-9d18-1f313a096708`，正则通过，候选迁移 oracle 接受。

将 receipt 的 `legacy_origin.archive_fact_id` 与 `receipt_provenance.archive_fact_id` 改为不同合法 UUID：独立 schema evaluator 接受，直接调用候选 `oracle_legacy_receipt_ok` 也接受。contract 未规定每事实 CSPRNG 新生成/禁止从 raw、canonical、K 或明文材料派生/截取，未冻结 issuance registry、锁内唯一性、碰撞重试 fail-closed，也未绑定 pending provenance、locator provenance、manifest/journal 同一 migration ID，及 receipt 两副本/tombstone/archive 同一 archive ID。随机性和碰撞只能后续 fake-root runtime 实证，但契约现在没有可实现的来源/一致性规则。

### H3 — pre-r1 可信 proof 与 backup 授权证据无封闭表示：FAIL

`installation_identity_key.commitment_lifecycle.pre_r1_upgrade` 仅文字要求 explicit operator、trusted backup/source provenance 或 protected canonical-bearing proof、exact32 K、closed verifier/journal；`installation_key_commitment_schema.source_evidence_sha256` 只是 null/hex 字段，没有 proof schema、issuer/trust、backup identity、K/canonical/root/epoch/actor 绑定、验证结果、过期或 replay 规则。`oracle_commitment_state` 只有“缺 verifier 且已有 K”拒绝及普通 exact32 错配；不存在有效 proof 的正例，也不检验 source_evidence hash 所代表内容。

迁移/恢复要求 verified durable backup/source evidence，但 `local_operator_authorization_evidence_schema` 与 journal 均无 backup proof/issuer/哈希/验证状态字段。schema:11171/11217 的 QA actor 分支只强制 source const，不强制 `qa_harness_ref` 非空；QA 独立构造 `actor_kind=AUTHORIZED_QA_HARNESS_OPERATOR`、source 正确而 `qa_harness_ref=null` 的 evidence，独立 schema 接受，候选 migration authorization oracle（actor binding 匹配时）接受，恢复 oracle 也返回 `AUTHORIZED_EXPLICIT_IDEMPOTENT_RECOVERY`。需冻结 closed proof/evidence、task 非空与 kind/source 匹配，绑定 backup 摘要至 journal，并补有效 owner/QA 正例与缺/不受信来源、错 K/canonical/alias、错 actor/task、stale replay、验证失败等零写负例。

### H4 — journal 未 pin manifest、backup、cleanup 输出：FAIL

`legacy_migration_journal_schema`（contract:11267 起）要求 source raw length/hash、pending length/hash、locator hash，却只有 `manifest_ref`（:11279/11387）字符串，无 manifest byte length/SHA-256；无 backup evidence digest/identity/validation state；无 tombstone、history/receipt 输出身份或摘要。恢复 oracle 只核对 phase、actor/root binding、authorization hash 与 current actor，不能识别提交后自洽地重写的 ACL manifest。没有定义 PREPARED→各阶段时哪些历史/manifest 已存在、哪些可回滚，也没有测试 disk-full/rename 模糊/旧新 active slot 歧义时全输入输出重算。需把这些字节/身份/验证状态入 journal，再补篡改/缺失/未验 backup/部分阶段/幂等回滚负例；真实持久故障仍交后续 runtime fake-root QA。

### M1 — tombstone 与 cleanup 语义/字节流未封闭：FAIL

`internal_intent_locator_tombstone_schema`（contract:10993 起）仅独立 enum/pattern，没有 allOf 约束 `LEGACY_KEY_INDEPENDENT_LOCATOR→device_ref=null/legacy receipt` 与 `R1_KEYED_LOCATOR→非 null ref/audit or pending history`。独立 evaluator 接受 legacy tombstone 带非 null ref、R1 tombstone 带 null ref、R1 tombstone 配 legacy receipt、legacy tombstone 配 r1 audit。

`history_record_sha256`（:11037）、`last_pending_record_sha256`（:11041）只有 hex pattern；byte_stream_digest_policy 未定义这两个精确字节流（文件原始字节或哪种 canonical JSON、版本、尾换行等）。`oracle_locator_cleanup_ok`（validator:396-402）只接收 pending/locator/history/tombstone 四个存在布尔，不加载记录、不重算摘要、不检查 variant/record type/journal ID。自测 1518–1522 也仅四个布尔状态。需冻结映射与两种摘要字节流，并让 cleanup/recovery oracle 比较完整 tombstone/history/last pending/journal 和同 journal 幂等回滚；现有测试不足。

## 5. QA 另列问题与运行后门槛

**QA-84D-02（高，独立于架构五项）：缺 K 未迁移 legacy 闭环不可达。** `local_disposition_policy.key_absent_unmigrated_legacy.requires`（contract:5680–5713）要求已有 ACL legacy locator；legacy locator schema 的 `legacy_source` 必填 raw active `.original.bin`+manifest hash/length/refs。冻结 90c 对象中 `git grep` 没有任何 internal locator/quarantine 符号；2.0 pending 本身只有 canonical。`internal_intent_locator_policy.creation`（:11084）只说 arm 或 authorized migration 创建 pending+locator；缺 K 的保护入口和迁移前置（:10396 起）要求 unique locator 且 valid K+commitment；缺/孤儿 locator 普通处置只返回 INTERNAL_ERROR 不自动修复。`AUTHORIZED_LOCATOR_RECOVERY` 只是泛 scope，没有从“无 locator、无 journal、无 quarantine 的原始 2.0 pending、无 K”创建 legacy locator/active raw manifest 的 journal/schema/步骤。候选 oracle 的 selftest 先在 :1429–1431 用有效 K 生成 raw legacy 与 quarantine manifest，再在 :1545–1553 构造 legacy locator；它证明的是预置工件之后的检查，不是冻结旧安装缺 K 的实际起点。需架构/契约定义可达的无 K bootstrap（或明确要求仅可由更早已有、但物件事实证明不存在的 legacy locator 处置），补从 pristine 90c pending 出发的正/负/中断闭环。

**QA-84D-03（后续 runtime 条件，中）：keyed display 与 inventory 交叉字段。** authorization schema 已关闭字面 weak fallback，但标准 HMAC 形状检查不能证明 domain。独立构造由错误旧域生成的 `device-10hex` 与 `[REDACTED_HMAC_16hex]`，schema 接受；候选也诚实说明计划 keyed显示未实现，后续 r1 runtime 必须从 K/可信 raw serial 域生成或验证出证据，不能把 pattern 当已认证。`inventory_item` 还接受 `[REDACTED_MAP_...]` 且有非 null `device_ref`；contract 只说 discovery-only/null/no trusted write，结构层未强制 placeholder→null。后续实现/假根 QA 必须覆盖 discovery placeholder 永不获 trusted ref/不进入 arm/auth持久记录；若架构认为需在契约冻结前形式化，则这项也应升为签发 blocker。

## 6. 语义与权威边界

- 14/46/230/142 与 v1 raw LF 46858/`3b1577…a3e47e` 独立成立。相对 90c，state_exit、modes、全部 46 reason_definitions、230 exit_catalog、catalog_axes、pending_effects、reachability_freeze、observation_contract、truth_model、write_precondition_rules、dispatch_policy、marker_policy、outcome_preservation_overlays、SSID validators、v1 mapping 逐对象相同；14 operations 仅 `intent.dispose` 改 stored/ref 可选查找与 legacy/Clean 语义，其余 13 名称/顺序/主体不变。新 identity/provenance/locator/commitment与 pending secret exception 是 Owner Item132/架构方向所需改动，没有发现超出该方向的 reason/exit/truth/write drift；未闭合高风险如上。
- 独立按候选列出的 53 个 semantic keys 以 JSON compact UTF-8 复算 projection：**301257 bytes / SHA-256 `cbf083955c7a2ce31a52232952d06b0e8235acf93cecabf6c3f9c10fd39846e6`**，与 validator/lead 一致。该 pin 只证明当前字节未漂移，不证明文本正确或安全性；本轮 obligation 正是 pin 了仍错误的 policy 文字。
- 当前对象不得作为最终 authoritative/freeze，不得启动 M7 runtime、M7最终集成、登录/真机/认证/API37 或产品 PASS。架构复核 HOLD_REWORK 与 QA 独立 HOLD 均指向同一精确 84d 对象；后续 worker 将形成新 40 位 unsigned HEAD。收到新完整 HEAD/tree 后 QA 必须重新做对象/母链/允许范围/双 tar/成员哈希、先安全审计再独立重跑 render/check/validate/self-test，重算 projection，并逐项反证 H1–H4/M1、QA-84D-02/03 与任何新语义漂移；不得把本次结果或随机概率继承到新对象。

机器证据：[`phase1-v2-m7-contract-candidate-review-84d223fe.json`](evidence/phase1-v2-m7-contract-candidate-review-84d223fe.json)。其中固化 HEAD/tree/父链、差异与 numstat、精确 tar 命令/结果、73 成员逐字节表、AST、四入口原始 rc/输出 hash、166 test 名称集合、独立 oracle、定向 schema 反例、原候选 oracle probe 与每项 finding；完整 stdout 在 QA gitignored artifacts，不把旧证据改写为通过。
