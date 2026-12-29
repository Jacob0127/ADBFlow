# AdbFlow v2.1 M7 device_ref r1 未签候选独立 QA 复核：7939b3ea

## 1. 结论与授权边界

**结论：HOLD（修正前不可接受为可签发候选或权威契约）。** 7939b3ea43f9d446935ff3df78d715f3871f4de9 的方向、HMAC 主体、版本隔离方向及工具自检成立，但存在严重安全语义缺口、无法闭环的迁移/处置路径、契约自相矛盾和公开摘要旁路。该对象仍是 CANDIDATE_PENDING_ARCHITECT_SIGNOFF，不是已签权威成品、不是 QA 签收、不是产品 PASS，也不授权 M7 runtime、integrated P0 G1/G2、真机、登录、写入、认证或 API37。

审阅开始时 QA 分支实际干净 HEAD 为 b4588198e8a62a5ded43ad710438cc1e037b405c，是在任务预置 06cac8ad454021634fa3f6f2b854328540dbd572 之后已有的 QA 只读 API36 证据提交；QA 未 reset 或覆盖。7939/候选/生产/旧证据未改，未读真实 auth/authority-map.key、serial、pending、账号或凭据，未调用 ADB、网络或启动 worker。

## 2. 不可变对象、归档、范围与实跑

- 最终 HEAD 7939b3ea43f9d446935ff3df78d715f3871f4de9，tree e304e16cdb25e1210c05b2bbd506af7380404e79，worktree porcelain 空。直接父 f41f4501f8b935488fbc6c86b865a42ee6a8bd41，f41 父 90c5b5f0fec5406e94a8342a12598a680a63aec1；90c..7939 仅 7 文件，无 runtime/tests/v1/README/认证/history/QA 修改。
- 候选字节哈希：contract_v2.json a7a82cd9ed338cd9e4d143802c1aab80b4c2d55ee9c8390ddd6c0e62944f4fee（352746）；schema 0aa8905ce38e4b61207fad3db4a807b83038b048bc99fbb325067cfd92abfaeb（97621）；contract-v2.md 29fd43737d53f8eaf61c83d8065db413dae0dc0302697d6f6a9be0ea73264a11（186563）；candidate-review 7ee7082356a7684d9f09339a54ed10d3945bca493c3b8ce0e07dfaa29a43913e（12051）；memo e9dba00df935d353f2e2a8b726df9f1eb8c04479159fc553adf815a19cec5528（6444）；renderer 118498cb12ed00237ddb0f5f8458958a725f1fe24ed2c1b41e633bea01a35a0f（25031）；validator e91d5b1f3b996f9b5a1da6262d5f3ff4bfc6da3a38795a3d51b167d4322ed7ae（107187）。
- QA 以 git -C <candidate> -c core.autocrlf=false archive --format=tar --prefix=adbflow-v2-m7-device-ref-contract/ -o <QA gitignored artifacts> 7939... 独立归档：72 普通成员均仅 LF、逐字节等于精确 commit blob。**独立 tar 1300480 bytes，SHA-256 f987a2d40d05f8ce438a5153bf5f9e73e40766679f691b4f8705f9427c24bb60。** 本机 Git 2.51.2.windows.1 同级命令对 f41 得 eea5d207... 而非 memo a90548be...；不能复现声称 tar 1a050104900c86631d21c71f6720feaa12fcbd4543421f109a85dbeb7b99e1e7。tar 字节受前缀/Git 版本影响，最终交付须固定命令并列新哈希；成员字节结论不受影响。v1 raw LF 46858 bytes 独立哈希 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e 与声称一致。

静态 AST：两工具只导入 argparse/copy/hashlib/hmac/json/re/pathlib/sys/typing 和 renderer，无 subprocess/socket/urllib/requests/ctypes/os.system/环境覆盖。renderer:9-12 固定归档 ROOT，454-456 仅写两份归档文档；validator:1096-1098 只读归档 JSON，797 只读 v1，761-764 只比对文档，921-929 自测只在内存 deepcopy。K 只在合成 vector/自测 fixture。QA 解包到 gitignored artifacts 后以 Python -B 重跑，并另以 audit hook 对四入口追踪：无进程、socket/HTTP/URL、真实 auth/pending/账号/安装路径事件；应用只读归档内 JSON/MD和 Python 标准库；validate/self-test 零写，render --check 零写，render 无 --check 只写两份归档文档且哈希不变。

| 实际命令（cwd=QA 解包根） | rc | 秒 | 结果 |
|---|---:|---:|---|
| py -3 -B tools/render_contract_v2_doc.py | 0 | 0.216 | 186563/12051 bytes，重写后哈希不变 |
| py -3 -B tools/render_contract_v2_doc.py --check | 0 | 0.188 | 两文档匹配 |
| py -3 -B tools/validate_contract_v2.py | 0 | 0.544 | 14/46/230/142；CANONICAL_ARCHIVE_RAW_LF_GATE |
| py -3 -B tools/validate_contract_v2.py --self-test | 0 | 3.188 | baseline 先过；89/89 |

89 条逐项为 2 syntax + 21 旧结构注入 + 35 r1 结构注入 + 9 oracle accept + 22 oracle reject；每项 expected 都出现在 observed，无 NO_EXCEPTION/FAIL。新增 66 不是空过：结构负例 deepcopy 后精确改目标字段并要求特定 ContractError；oracle 实算 SHA-256/HMAC、迁移及 pending/audit 检查。自测只证明候选定义和内存 oracle 一致，不证明 runtime ACL、原子 journal、真实磁盘字节或集成。独立合成串 QA-SYNTHETIC-SERIAL-0001/K=00..1f 得 canonical 2af89586...c00d、ref 7fbb82b1...304b，另一 32-byte K 得 b29d92e7...8e0f；标准库 Python HMAC、candidate oracle 和注册 vector 一致，域字节 hex 616462666c6f772e696e7374616c6c2e6465766963655f7265662e763100，完整 64 lowercase hex，不等于 canonical/无盐摘要/alias/display HMAC。

## 3. 十项逐项判定及证据

1. **Git/范围/权威状态：FAIL/HOLD（Git、范围、未签元数据与工具主体 PASS）。** contract:8673-8677 同时写 architect_semantic_review_complete=false、release_confirmation_status=NOT_REQUESTED...，却保留 architect_release_confirmation=APPROVED_2026-12-28，并生成到 contract-v2.md:1539；这不是明确 historical-90c-only 字段。89 自测不覆盖 stale release。须移除当前批准字段/限定历史 scope，重生成、重 pin、加负例。
2. **Owner Option1/K_install/公式：FAIL/BLOCKED（公式主体 PASS）。** contract:9325-9420 对 raw exact32 CSPRNG、raw bytes only、current-user ACL、regular/no reparse/ADS、virgin create-if-absent、no fallback 方向正确；独立 oracle PASS。专用合成缺/空/31/33 bytes、不可读、reparse 均拒绝且错误发生在 derive/register/arm/Popen 前，INTERNAL_ERROR/FAIL/30/null/零写/EXISTING_UNCHANGED。**但冻结 auth.py:155-171 只实现 open-approval.key，精确 7939 src/tests/tools 无 authority-map.key 实现或既有键证据；reuse_existing_bl03_key 不能由该对象证实。** 若它是新键须如实定义，且已有 approval footprint 的安装非 virgin、无新键时 fail closed 会卡住旧安装；须架构确认原键权威实现或新键升级路径。旧 redaction.py:10,16-18 是 ASCII serial 1..128 正则，53-55 是无 normalization 的锁域+UTF-8 公式，与候选内部公式一致；最终稿应明写 regex。旧显示代码 43-50 用无盐 serial.mask/alias 域，并非所谓 existing adbflow.install.identity.v2 keyed HMAC，最终稿不能当作既有实现。
3. **公开零 canonical：FAIL/HOLD（closed/ref 约束主体 PASS）。** 独立 schema evaluator 确认 envelope/pending/audit/auth/data_root closed；canonical 注入及缺失/大写/短 ref 拒绝，native pending/audit 无 canonical。**但 migrated pending 是 intent.list 公开 shape，schema:652-724,922-953 与 contract:5292-5348 允许公开 provenance.original_record_sha256（含 canonical/弱旧显示原字节的 SHA-256）和含该 digest 的 quarantine_ref。** 猜低熵 serial 后可重建规范旧记录并比对该摘要，形成离线 oracle，是零 canonical 旁路；必须把 raw-byte digest/quarantine path 留 ACL 内部，公开至多不透明不可枚举 receipt。另 schema:1322-1326 对 authorization.alias/masked_serial 只限任意 string；独立 fixture [REDACTED] 和 [REDACTED_MAP_0123456789abcdef] 被接受。公开错误/列表/锁内部 canonical 的 ACL 方向正确，但这两处需修。
4. **密钥缺/坏/生命周期：FAIL/BLOCKED。** 对已有 r1/受保护 canonical-bearing 证据可检错 K；但当只剩无 canonical pending/history/audit，任意 exact32 错 K 与正确 K 不能区分（contract:9397-9398、9843 自认）。独立计算正确/错 K 得两个合法 64hex ref；无 K commitment 字段。错 K 可生成新 ref、漏旧 active pending 路径并重复派发。须按裁决 B 增加受 ACL 保护的派生验证 commitment、完整状态机/journal/配对恢复，并保留所有错误零 Popen/写。runtime ACL/崩溃/atomicity 尚未实现，只能 future 假根验证。
5. **Legacy 2.0 隔离迁移：FAIL/HOLD（版本隔离/事实保留方向 PASS）。** legacy schema:8832-8914 只许内部并保留 canonical；generic/MAP/REDACTED 明示 untrusted，不满足新写，history/audit 不静默改写，方向正确。**(a)** contract:9660 要 exact original legacy bytes 写到 .original.json，9784 却将该文件 schema 指向 metadata wrapper:1919（不同 record_type、wrapper 必需字段、closed），同一成员不可能双满足。oracle:229-251 对 dict 重序列化算 original_bytes；QA 非规范空格/键顺序 fixture 的 raw SHA 221e6694...d812，oracle/public provenance 得 998066a5...31cb；必须分离 raw member 与 ACL manifest，固定每个 digest 的字节流并测中断。**(b)** schema display_trust enum:710-714 只有 TRUSTED_KEYED_METADATA_V1/LEGACY_UNTRUSTED_DISPLAY_PRESERVED；contract:9662 与 md:72 写不存在的 LEGACY_UNVERIFIED；9743 将旧字段写成 old original_pending_sha256，而实际为 original_pending_canonical_sha256（9046,9079）。**(c)** 缺 K legacy 处置矛盾见 8；**(d)** 无授权迁移入口/commitment/locator 状态机见 10。
6. **original_pending_sha256：FAIL/HOLD（红快照定义 PASS）。** audit schema:1021-1027 的 original_pending ref r1 pending，1121-1125 固定 json.dumps(...ensure_ascii=False,sort_keys=True,separators=(',',':')) UTF-8、no trailing newline 的 SHA-256；native fixture 无 canonical，独立 digest 匹配。audit 还保留完整公开快照，digest 非恢复秘密唯一副本，不能从 HMAC ref 直接推出 serial。FAIL 是 migrated 快照含上述公开 raw-byte digest/path；raw legacy 缺 K 又无合法 r1 ref/audit。迁移人工触发与 manifest 未钉死，原子性尚未 runtime 证明。
7. **r1 禁轮换/仅 virgin/备份恢复：FAIL/BLOCKED。** contract:9405-9410 禁 automatic/in-place/silent rotation，9344-9352 只 virgin create-if-absent、established 永不再建，无 env/CLI override，方向 PASS。authority-map.key 既有身份未证实；pre-r1 有 K/approval footprint 的升级未定义；错 exact32 K 缺 commitment 严重。备份须同 K+来源/受保护一致性证据；复制 K 到另一安装且同 serial 仍得同 ref，是 per-install HMAC 能力边界，最终稿须说明不是抗克隆证明并处理复制风险。
8. **dispose：FAIL/HOLD（native/migrated 已有 stored ref 方向 PASS）。** contract:5623-5680 禁 ADB/transport/target/credential/live-auth，允许 OFFLINE/EXPIRED/REVOKED/ACTIVE/UNREACHABLE/absent，outer PASS/0 verified=null/LOCAL_INTENT_METADATA、write/observed=false，保留原 facts/device_ref/provenance/digest，reason whitelist；oracle stored-ref no-key PASS。**严格 legacy pending 只有 canonical、绝无 device_ref；缺有效 K 又禁 migration，而 locator:9228-9287 必需 device_ref，r1 audit:1021 ref 拒绝旧 legacy。** 独立 evaluator/oracle 证实缺 K migration 失败，但 migration:9715 却声称 stored UUID/ref 可 dispose。当前无 canonical-free legacy receipt 或不复用 r1 audit 的 discriminator。裁决 A 未签且 locator 规则不足，直接影响安全语义与可测性，是签收 blocker；不得伪造 ref、MAP 或把 legacy 字典涨级 r1 PASS。
9. **reason/envelope 与 90c 兼容：PASS（范围保真；仍受缺陷阻塞）。** 独立 archive 90c 对读：14 op 名/顺序不变，除 dispose 外 operations 每值等于旧；state_exit/modes/reason_definitions/exit_catalog/catalog_axes/pending_effects/reachability_freeze/observation_contract/truth_model/write_precondition_rules/dispatch_policy/marker_policy/overlays/SSID/v1 mapping 逐对象相等。reasons SHA 399b429e...c1d2、exit 956d4299...99d4、v1 mapping bcba5f60...3a12 old/new 相同；v1 blob 未改、142 audit 保留，NOT_CARRIED 仍只三个旧组合。仅 dispose 加可选 device-ref、serial 变 optional；其余变更集中 memo 所列投影对象和 governance metadata。新 r1 projection 独立重算 2a93fd3be8a5970d0e1121bd90b1c84d6743920c14de0a9d869e9be9cc761da5。schema 2.1 root/required/id/allOf/defs 随契约变，旧 x-frozen-authority 删、x-candidate-authority 加，closed ref 验证通过。无 extra reason/exit 漂移；weak display/stale release/migration 矛盾仍 blocker。
10. **三问与权威条件：FAIL/PENDING。** contract:9841-9844/memo 三问为 A internal locator 是否批准缺 K dispose、B 是否需更强受保护 K commitment、C 哪个受保护 migration/recovery trigger 有权执行 active 2.0→2.1。A 影响 schema/ACL/journal/epoch/dispose/receipt；B 影响错 K 重建与重复派发/备份；C 影响未授权迁移与运营入口。均非纯文案，须架构裁决并签发，修正后新 unsigned commit 重 pin，架构重签及最终 freeze，QA 再对精确新对象复核。当前 7939 不进入 M7 实现/最终 H0/BL-03集成/真机/认证/产品 PASS。

## 4. 架构 9 项清单独立确认

| # | 独立判定 | 字段/行/测试证据 |
|---:|---|---|
| 1 stale release | 确认严重 | contract:8675、md:1539、8673-8677/9812-9817 矛盾；validator 无负例 |
| 2 缺 K legacy dispose | 确认严重 | schema:8832-8914 无 ref；locator:9232-9242；audit:1021；contract:9715；独立 oracle/schema 反例 |
| 3 K commitment（B） | 确认严重 | contract:9398/9843 自认；正确/错 K 均得合法 ref；无 commitment；具体域/存储由架构签 |
| 4 locator（A） | 确认高 | schema:1995-2043/contract:9228-9287 缺 pending digest 字节定义、可变事实更新/identity tuple、tombstone/清理、orphan/stale/重复恢复、epoch_pin=null 条件、授权 recovery |
| 5 raw/manifest | 确认高 | raw legacy 与 wrapper record_type/required/closed 不可同文件；独立 raw SHA != oracle 998066...；自测只 dict |
| 6 migration governance（C） | 确认高 pending | contract:9844 明言无公开 op；未定义受保护 operator/确认/auth/备份/actor/journal/幂等/崩溃 |
| 7 auth weak display | 确认高 | schema:1322-1326 任意 string；独立弱 fixture 被接受；无逐字段负例 |
| 8 provenance token | 确认中 | LEGACY_UNVERIFIED 不在 enum；9743 错旧 digest 名；需统一重生成负例 |
| 9 新 QA 门槛 | 确认未满足 | 89 无非规范 raw、commitment 全状态、legacy receipt、locator 生命周期、weak auth、迁移授权/崩溃、真实 ACL/journal；JSON Schema 不能证明跨字段 digest/OS 原子性 |

**QA 另列遗漏：** migrated public provenance raw-byte digest/quarantine path 旁路；authority-map.key 既有身份与冻结实现不符及 pre-r1 approval footprint 升级；所谓 existing keyed display 与旧无盐显示实现不符；声称 tar 哈希不可复现，最终须固定命令重算。

## 5. 修正与后续精确条件

1. 保留 7939 为返工件，在新 unsigned 提交修完上述事项；架构明确 A/B/C，尤其 B 的验证 commitment 域/ACL/状态机并非 QA 自定。不得弱化 r1、伪造 ref/receipt、提升 generic/MAP。
2. 契约/schema/memo/review/generated docs/validator 口径一致并重 pin projection；新增逐目标负例，分离 raw bytes 与 manifest；重生成后 pin 新完整 SHA/tree/tar/members/scripts。
3. 架构重审签发并落权威 freeze 后，QA 再对不可变新对象复算；future runtime 只在授权后以假临时根独立证明 ACL、no-follow、atomic/journal/中断/备份恢复/零秘密诊断。随后才可讨论受控 M7 实现/最终集成；产品签核、真机/认证/API37 继续 pending/冻结。
