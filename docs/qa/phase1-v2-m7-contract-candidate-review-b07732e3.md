# AdbFlow v2.1 Option1 第四次返工 unsigned 候选独立 QA 复核：b07732e3

## 1. 结论与授权边界

**结论：HOLD_REWORK_BEFORE_SIGNOFF / HOLD。** 本次对精确不可变对象 b07732e3c30ea262311437a1abbeb326b422b5c2 的 Git 身份、七文件范围、双 tar、73 个 LF 成员字节、离线四入口、361 个真实自测、66 键 projection 和 H1/H2/QA84D-03/F4/兼容回归均可独立复现。F1 的配置锚、严格 RFC3339 和 append-only 消费在集成正例上也真实工作。但新增 264 个 QA 独立探针仍有 47 个定向反例命中 fail-open，确认 F1 独立入口、F2 migration/recovery、F2/M1 cleanup 与 F3 真正冻结 90c bootstrap/恢复仍有关闭阻塞。

该 unsigned 技术内容**尚不足够送最终权威 freeze 或架构签发**，不能作为最终签认依据，也不能启动 runtime、M7 最终集成、产品 PASS、认证、真机、登录或 API37。架构师对同一 b077 的正式 HOLD 与本报告独立结论一致；本报告只保留经实际对象复算和探针确认的事实，没有继承 42a9、84d 或 90c 的任何通过结论。42a9 的 QA HOLD 证据仍原样保留，adbtool QA 不在本次范围。

候选 status 仍为 CANDIDATE_PENDING_ARCHITECT_SIGNOFF，authority.final_authority=false，candidate_review.architect_signoff 与 independent_qa_signoff 均为 PENDING_NOT_SIGNED，prior_candidate_review 仅将 42a9 记为历史 HOLD。QA 分支 Xiaowei/adbflow-qa-stage1 从干净 HEAD c2605cb591ec19488715a1b06a5046f8eb785a73 开始；本次只新增本报告和同名 JSON 两个 tracked 文件，未 push，未改候选、生产 runtime、官方 tests、v1、90c、旧证据或另一 QA 工作区。所有 K、UUID、serial、state、journal、proof、anchor、backup 与时间夹具均为 QA 自造合成值；没有真实密钥、设备/账号/pending/外部状态、ADB、网络访问。

## 2. 精确 Git 对象、范围与归档

- Git 2.51.2.windows.1 从对象库实读：candidate HEAD b07732e3c30ea262311437a1abbeb326b422b5c2，tree 05db0857931d211974f4f210bf7675c4bee0867d，唯一父 42a9e436598d9e8dc298d5b32c5af1af86c1febc。对象类型 commit；90c → 42a9 → b077 的祖先检查均 rc0。本次初始捕获时候选 worktree status --porcelain=v1 --untracked-files=all 为空；在 QA 完成独立归档/探针后，其他 contract worker 在同一候选 worktree 开始下一轮 WIP（contract/schema/validator 与未跟踪 _rework4_contract.py），故最终检查时 checkout 已非 clean，但 HEAD/tree 始终未变。本次所有哈希、解包、重跑和探针只绑定先捕获的不可变 b077 Git 对象，不把那批后续 WIP 当作 b077。
- b077 相对 42a9 恰好七个修改路径：docs/phase1/contract-v2-candidate-review.md、docs/phase1/contract-v2-m7-device-ref-r1-memo.md、docs/phase1/contract-v2.md、src/adbflow/contract_v2.json、src/adbflow/contract_v2.schema.json、tools/render_contract_v2_doc.py、tools/validate_contract_v2.py。相对 90c 是同一集合的六改一增，没有第八个路径；90c 的 v1 blob a3486ef9c1443b40993709e0331bde953f830c3f 在 90c/42a9/b077 不变。
- QA 自有 ignored artifacts 实跑两个命令后解包：git -c core.autocrlf=false archive --format=tar --output=... b07732e3...；以及加 --prefix=adbflow-v2-m7-device-ref-contract/ 的同对象命令。无 prefix **1,945,600 bytes / SHA-256 c7f91aa97351416dd86823b098c44072205026f8078f23a96a86f841dc45d47d**；带 prefix **1,945,600 bytes / ffd14e6508eb74f57c36f985d8f5a9b4a7cb36c04e42ac2d0b441ba986690109**，均与交付一致。
- 无 prefix 82 成员（73 regular file、9 directory），带 prefix 83 成员（73 file、10 directory）；member_types 仅 0/5，无重复、链接、设备或越界名。两边 73 payload 的 mode、mtime、uid/gid/uname/gname、长度和 SHA 逐项相同；磁盘解包成员与 tar raw 字节零差异。73 个文件全部 UTF-8，CRLF=0、孤立 CR=0、NUL=0。v1 是 src/adbflow/contract_v1.json，不是 QA 分支的同名缓存。

| 归档成员 pin | bytes | SHA-256 | 结果 |
|---|---:|---|---|
| src/adbflow/contract_v1.json | 46,858 | 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e | 全匹配 |
| src/adbflow/contract_v2.json | 505,342 | a2664dc1ba01b645a8060126a516611ab7e9da2323bff33a69faf6736fadaf0f | 全匹配 |
| src/adbflow/contract_v2.schema.json | 202,913 | c10ee22a78394623b7731d191119072bc57a6f8eb85e88ec536e14e9748a6660 | 全匹配 |
| docs/phase1/contract-v2.md | 274,593 | 1f18554da13b4c23e26ecb0e19ab00fbd5e9651cbf0497073a6de0204f8b5b50 | 全匹配；采用独立复算，不用邮件中的转写片段 |
| docs/phase1/contract-v2-candidate-review.md | 26,978 | 9464e544fb79c69b42728aca2313f9f7e23ec0d2a5daef5265c28d584de1ce2b | 全匹配 |
| docs/phase1/contract-v2-m7-device-ref-r1-memo.md | 8,630 | 3102cfcdaca88147c3553197cd9ee5c8579a881a0bd812b6861f7f3dd797b38f | 全匹配 |
| tools/render_contract_v2_doc.py | 34,650 | 8313e904b07089b9f20cdcc2e0d3a54f4bc25d905d20acc52b81869a5e0ea0fc | 全匹配 |
| tools/validate_contract_v2.py | 379,431 | 7544f0a1fe7fc82502ae4683e86d7e4fcef84166eccf6bd180b40896ccec46e6 | 全匹配 |

## 3. 离线门槛、自测真实性、projection 与 90c 回归

执行前 AST 审计仅允许的 renderer/validator：renderer 导入 argparse/json/pathlib/typing；validator 另导入 copy/hashlib/hmac/re/sys/datetime 与候选 renderer。无 subprocess/socket/urllib/requests/os/ctypes/ADB，无 eval/exec/open 或动态 I/O；validator 只读解包树内 contract/schema/v1/两生成文档，renderer 仅写 clone 中两生成文档。通过后才在仅保留 Python/temp 环境变量的隔离进程 py -3 -B 重跑，未运生产 runtime、pytest、ADB、网络或设备。

| QA 实际重跑 | rc | 实测 ms | 实际输出 |
|---|---:|---:|---|
| render --check | 0 | 156.961 | 两生成文档匹配 |
| render 正常写入 QA clone | 0 | 145.567 | 写回 274,593/26,978 bytes，前后 hash 与归档相同 |
| validate | 0 | 337.827 | 14/46/230/142；CANONICAL_ARCHIVE_RAW_LF_GATE；v1 142 pairs；projection 96b7987d…7664a |
| validate --self-test | 0 | 9,749.094 | 361/361 |

墙钟与 lead 数字可因主机负载不同，rc、计数、SHA 与 projection 一致。独立读取合同直接计数：operations=14、reason_definitions=46、exit_catalog=230、v1 reason mappings=46、v1 operation/reason audit pairs=142。独立按 b077 validator 的 66 个语义 top-key 做 UTF-8 ensure_ascii=false/sort_keys=true/compact JSON：**361,247 bytes / SHA-256 96b7987dc02317e56f12b595824ae5f5a1f12d66846c2d1db7e6aaec1bb7664a**，与 validator pin 一致。

361 行实际 stdout 解析：361 唯一名称、361 PASS、expected 非空 361、expected 实际出现在 observed 361、NO_EXCEPTION=0、UNEXPECTED_EXCEPTION=0。组成为 112 结构/schema/contract 注入、89 通用 oracle、47 F1、24 F2、14 F2/M1、43 F3、32 F4。它确实执行了 HMAC/SHA/raw bytes/schema/state 转移，不是空布尔；但 47 个 QA 定向探针命中总数未覆盖的 fail-open，所以“总数真实执行”PASS，“足以闭合”FAIL。

独立重读 90c contract：state_exit、modes、exit_catalog、reason_definitions、catalog_axes、pending_effects、reachability_freeze、observation_contract、truth_model、write_precondition_rules、dispatch_policy、marker_policy、outcome_preservation_overlays、ssid_validation、manual_actions、manual-action allowed/next/next_automatic、local_state_writes、v1_preservation_and_mapping 等 20 项 canonical JSON 与 90c 相同；14 operations 中只有 intent.dispose 变。b3_authorization_linearization、identifier_and_path_policy、global_parse_reason 是早先 r1 治理面变更，仍经本次 validator/自测与 H1/H2/QA 正负例复核，不宣称为 90c 字节相同。H1 的 local_disposition_policy/public_projection/reads/legacy receipt basis、H2 opaque_fact_id_policy、QA84D-03 runtime_trusted_display_gate_policy 与 42a 的 canonical SHA 完全相同，未回归。

## 4. 逐项判定

| 项 | 判定 | 独立证据与边界 |
|---|---|---|
| Git/双归档/LF/pins | **PASS** | HEAD/tree/parent/ancestry/clean、七路径、82/83 成员、双 tar 长度/SHA、73 LF/CR0、八文件 pin 全复现。 |
| 离线入口与计数 | **PASS（执行）** | 四入口 rc0；14/46/230/142、361/361、projection 独立复算一致。没有空过。 |
| F1 信任锚/RFC3339/single-use | **FAIL（残余独立入口）** | 集成 owner/QA/BL03、零/错 anchor/source、边界时间、同 journal 幂等、新 journal/rollback replay 均真实命中；但 standalone proof/backup 的 expected actor/root/auth 参数可省略并 fail-open，QA-B077-01。 |
| F2 migration/recovery | **FAIL，高，HOLD** | 输出 bytes/非规范重写、部分正例与 cross-journal 有效；迁移 journal 跨对象 relation/time/ref、全阶段计数、closed schema 与 committed raw journal pin 仍未闭合，QA-B077-02/03/07。 |
| F2/M1 cleanup | **FAIL，高，HOLD** | R1 CLEARED/rollback 的 actor-before-idempotent 与重复计数有效；legacy manifest/receipt/last-pending 在自洽重 pin 后仍接受 fact loss/错 raw，直接 bundle 与 integrated recovery 都命中，QA-B077-04。 |
| F3 bootstrap | **FAIL，高，HOLD** | 结构化 snapshot flags、六名义阶段、有效 K 禁 bootstrap、显式 rollback/恢复有效；但正例来自手写14字段2.0而非冻结90c真输出，resume不验schema/phase输出/raw-first且未知失败标签静默完成，QA-B077-05/06/08。 |
| F4 schema 交叉 | **PASS** | 独立 JSON Schema 求值与候选 reducer 在 30 行全一致：20合法接受、9非法拒绝、nominal legal 1；另5个集成 oracle 代表非法行全部拒绝。 |
| H1 公开边界 | **PASS** | 正例 receipt/audit schema 有效；注入 raw digest/length/path、canonical/raw serial/pending raw digest 实际拒绝；redacted snapshot SHA 正例及错 digest 拒绝。 |
| H2 随机/索引/绑定 | **PASS（静态）/ PENDING（runtime）** | OS CSPRNG 新UUIDv4、禁派生、create-if-absent、碰撞上限/跨记录一致性齐全；label oracle 不证明真实熵，合同诚实留给 runtime。 |
| QA84D-03 | **PASS（静态）/ PENDING（runtime/fake-root）** | placeholder/MAP+trusted ref/arm写落盘方向实际关闭；shape-only可信门须 runtime/provenance verified；per-install HMAC与真实来源仍待授权 fake-root/runtime，未冒充已证。 |
| unsigned/产品边界 | **PASS（边界）** | status pending、final_authority=false、product/release/runtime/device均不授权；没有继承旧HOLD/PASS。 |

## 5. F1：真实闭合的正项与剩余 QA-B077-01

配置 registry raw/ID/SHA 在 oracle_anchor_lookup  :713-744 检查，RFC3339 在 parse_rfc3339 :701-710、oracle_trust_time :747-757，authorization :760-790，proof :793-839，backup :842-874，append-only consumption :877-913。集成 provisioning :575-615 与 migration :547-572 传入了 expected actor/root/auth 等并调用 snapshot verifier。

实际合成正例：owner authorization 返回 configured digest d1；QA task-bound authorization 返回 d8；owner/QA/BL03 proof 均返回 **AUTHORIZED_PRE_R1_UPGRADE_VERIFIED**；owner protected consistency 也通过；owner/QA durable backup 均返回 **VERIFIED_DURABLE_BACKUP_MATCH**。全零 issuer/actor/source、未注册 anchor ID、角色互换、registry 内 zero anchor（registry SHA 重 pin）、错 K/alias、naive/malformed/不现实日期均拒绝。verified_at 等号正例接受；早 1 微秒、not_after 等号、晚 1 微秒、verified>=not_after、magic now=1,000,000,000、naive now 全拒绝。proof/evidence fresh consumption 返回 **NEW_SUBJECT_CONSUMED**，同 journal 相同既有记录返回 **IDEMPOTENT_EXISTING_SAME_JOURNAL**；新 journal、同 journal changed time、rollback_releases_consumption=true、not_after 边界、future consumption、raw tamper 和错 actor anchor 均拒绝。provisioning 集成正例返回 **PROVISIONING_JOURNAL_PINS_VERIFIED**，非规范 proof、auth raw 尾空格、consumption length pin、cross-journal existing 均拒绝。

剩余：oracle_pre_r1_upgrade_proof :793 的 authorization_evidence_sha256、expected_actor_binding、expected_root_binding 默认 None，:809-814 只有非 None 才比较；oracle_migration_backup_evidence :842 同样默认可选并在 :857-862 跳过。QA 把 actor 改为 d…、root 改为 e…、auth hash 改为 c… 后，省略这些独立参数直接调用，实际仍返回 **AUTHORIZED_PRE_R1_UPGRADE_VERIFIED** / **VERIFIED_DURABLE_BACKUP_MATCH**。集成 wrapper 虽补传，但公开 oracle 自身不是 fail-closed。修法：三项 expected 输入改为强制、无默认；或从已认证上下文派生，任何缺失必须拒，并加入省略参数负例。F1 因此保留 FAIL；不把 stand-alone 漏参说成集成正例失败。

## 6. F2：exact output raw 的正项与 migration 阻塞

exact raw 真改善：oracle_exact_raw :532-544 接收 bytes，严格 parse 与 parsed record 相等，直接 len/SHA 比 pin，再比 canonical V1。实际 canonical 通过；indent+尾换行、尾行、同语义重写即使在 journal 重写 len/SHA 后也拒绝；截断、raw/parsed 不等、错 actor/anchor、expired evidence、consumption length tamper 均拒。迁移 recovery 对 ACTIVE_SWITCHED 同 journal 正例返回 **IDEMPOTENT_ACTIVE_SWITCHED_SAME_JOURNAL**；错 actor/root/evidence/explicit、phase 不一致、unknown、partial/orphan、ROLLBACK_REQUIRED 部分输出和 ROLLED_BACK 原 active 分支实际命中。这些保留。

但以下均为实际返回，不是静态猜测：

1. **QA-B077-02 跨 journal/evidence 关系未核。** 单改 full_journal.backup_evidence_id 为另一 UUID、backup_verified_at=2030、backup_not_after=2035、manifest_ref/prepared_locator_ref/source_member_ref 改途后，oracle_migration_journal_pins :547-572 返回正常接受；改 backup_evidence_id 或 backup_not_after 的同一 journal 调用 oracle_recovery_integrated :618-663 返回 **IDEMPOTENT_ACTIVE_SWITCHED_SAME_JOURNAL**。证据对象的真实 expiry 仍被验，但 journal 所记 ID/time/ref 可以与它单边不一致。修法：逐个把 :11881-11900 的 journal ID/time/status/anchor/consumption/ref 与已认证 evidence/raw/manifest/locator 去比，先通过后才可 settled。
2. **QA-B077-07 locator/manifest 跨对象 relation 未核。** 把 locator.pending_record_sha256 改零、locator 伪造 device_ref=device-0000000000、manifest.raw_member_sha256 改零、raw_member_ref 改途或 archive_fact_id 换另一 UUID，同时重算对应 raw bytes 与 journal pin 后，oracle_migration_journal_pins 全部接受。它只验 raw 与自身 pin、migration_fact 三处和 evidence，没有验证 locator 对 supplied prepared pending actual bytes/device_ref/origin、manifest raw member 对原 legacy raw len/SHA/path、archive_fact_id/域与原契约关系。修法同报告摘要中的重构：所有跨对象 relation 必须对 sourced raw 与 closed schema 重算，不能只对重 pin 自洽。
3. **QA-B077-07 全阶段计数缺失。** :619 只查非负/type；ACTIVE_SWITCHED :639-642 会拒额外 history/tombstone，但其余阶段不读计数。向 PREPARED_ACL_ENFORCED、QUARANTINE_RAW_WRITTEN、QUARANTINE_MANIFEST_WRITTEN 注入 history_count=7/tombstone_count=9，实际返回 **RECOVERABLE_PRE_SWITCH_ACTIVE_ONLY**；MIGRATION_PENDING_WRITTEN、LOCATOR_WRITTEN 返回 **RECOVERABLE_PARTIAL_OUTPUT_ORIGINAL_ACTIVE_RETAINED**；ROLLBACK_REQUIRED 返回 **ROLLBACK_REQUIRED_ORIGINAL_ACTIVE_PLUS_PARTIAL_NEW**；ROLLED_BACK 返回 **ROLLED_BACK_IDEMPOTENT_ORIGINAL_ACTIVE_ONLY**。每个 phase 都应关闭 exact allowed history/tombstone/active/partial output 计数，未知重复/额外输出一律拒。
4. **QA-B077-07 closed journal schema 未强制。** 独立 JSON Schema 对删 tool_id 的 migration journal 为 false，删 cleanup tool_id/history_record_ref/tombstone_ref/epoch_pin 或设 epoch_state=null 也为 false；对应 oracle_recovery_integrated 与 oracle_cleanup_recovery_integrated 却分别返回 **IDEMPOTENT_ACTIVE_SWITCHED_SAME_JOURNAL** / **IDEMPOTENT_CLEARED_SAME_JOURNAL**。这些 recovery 入口先做语义手段再 settles，从未调用完整 schema/required/null/actor/anchor/epoch/time/QA task gate。修法：进入阶段决策前验证 exact closed schema，禁绕过独立 validator。
5. **QA-B077-02/07 committed raw journal 未接收/pin。** 两入口签名只收 parsed journal dict，不收 supplied journal raw bytes 或不可变 SHA。K Python dict 无提交字节身份；重序列化并不能证明磁盘未改写。Bootstrap 的状态虽带 journal_raw，却由可变 dict 新 canonical 后自比；见 F3。修法：pin/recovery/cleanup/bootstrap runner 均收 committed raw+parsed，直接 len/SHA 对独立 immutable pin，再验 canonical/closed schema；非规范空格/键序/尾行/同义/截断/额外 bytes/删字段全部负例。

另保留 **QA-B077-03**：旧 oracle_migration_active_slot :916-925 对 ROLLED_BACK/未知 phase 无 else，传 old_active=false、new pending+locator=true 仍正常返回；oracle_cleanup_presence :1051-1062 对 HISTORY_WRITTEN/history_present=false、ROLLED_BACK/history_present=true 均正常返回。新 integrated wrapper 有更严守卫不抵消仍导出的旧 helper。修法：删除旧 helper 或改成 total 表并加直接负例。

## 7. F2/M1：cleanup 自洽重 pin 仍接受 fact loss（QA-B077-04）

oracle_cleanup_bundle_ok :949-994 与 integrated :997-1048 确认 tombstone/history/locator raw canonical pin、closed R1 audit 最小字段、variant mapping、重复 counts 与 actor-before-idempotent。正例 native CLEARED 返回 **IDEMPOTENT_CLEARED_SAME_JOURNAL**；错 actor、无 explicit、history=2、tombstone=2、错 phase、非规范 history、toy audit、last-pending pin、HISTORY_WRITTEN 无 history、ROLLED_BACK partial history、evidence raw/hash tamper 均拒。

剩余实测：把 legacy manifest raw_member_sha256 改零、长度 1、ref 指 elsewhere，再把 manifest/journal len/SHA 自洽重写，直接 oracle_cleanup_bundle_ok 正常；integrated legacy CLEARED 返回 **IDEMPOTENT_CLEARED_SAME_JOURNAL**。把 receipt 原始 facts 从 armed/write=false 改成 dispatched/write=true，并同步 receipt/tomb/journal pins，两边仍接受到同一幂等值。把 R1 last_pending_raw 换成 b'{}' 并自洽重写 tomb/locator/journal 后，bundle 也接受。根因：cleanup_history_closed :936-939 对 legacy receipt 只查 key set、少数固定字段和两 archive_fact_id 副本，不调用 oracle_legacy_receipt_ok，也不比 receipt facts 对原 legacy；:984-992 对 legacy manifest 只查 archive_fact/domain，却未比 manifest raw member len/SHA/ref 对原 raw；:955-962 对 last_pending 只算 pin，没 strict parse/closed variant schema。修法：每项 raw 先完整 strict-parse/schema/semantic verifier；receipt facts 对原 legacy；manifest→raw→locator→tomb/journal 全链；R1/legacy last_pending按 variant 验证且与 locator/history/原 active关系一致。任何单边自洽重 pin 必须拒。

## 8. F3：真正冻结 90c runtime 版本不匹配与恢复自证

**QA-B077-08 的首要反例。** 直接以 git show 读取不可变 90c blob，并确认 state.py blob cd8a78739382efed93efd4fbb54ee5944b807de1、intents.py blob 741e9ed8e70a9430097b33972692e023e174e47a 在 90c 与 b077 相同。冻结 state.py:117-124 atomic_json 以 json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',',':')) 编码 ASCII 后固定追加一个 LF。冻结 intents.py:25-33 的 _validate 精确要求六字段集合 {schema_version, canonical_device_key, operation, intent_id, phase, created_at}、schema_version=1.0、operation=wifi.connect.open、phase armed/dispatched 与字符串类型；:44-56 arm 生成该六字段并调用 atomic_json。因此真实 90c IntentStore 落盘是 compact ASCII sorted six-field 1.0 加 LF。

候选 tools/validate_contract_v2.py:2814-2822 却从手写 legacy_pending 改成十四字段 schema_version=2.0，并以 json.dumps(indent=2, ensure_ascii=false) 生成 raw；:2824 将此称为 frozen 90c strict positive。独立复算：

| 冻结90c字节事实 | 实际 bytes | 实际 SHA-256 | 冻结 IntentStore 可落盘？ |
|---|---:|---|---|
| 候选 selftest 十四字段2.0手写 pretty JSON | 696 | 75bdcad38ee05de24ab0a3f944a344bf05206e6a8995fbefd4584a11d7366fc8 | 否；_validate字段集/版本都拒 |
| 把同一无效十四字段对象交给冻结 atomic_json 的格式 | 607 | 60442633cf67655c157f9e6770e3e8bcdc98f74be3ef32540a354ddb1440bea3 | 否；只是 serializer 格式复算，不是该 runtime 可产生的对象 |
| QA 真实六字段1.0 arm-shaped sample，created_at=2026-12-28T00:00:00+00:00 | 255 | f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f | 是；ASCII sorted compact JSON 后恰 1 个 LF |

607 的完整 SHA 以独立实际复算为准（含 157f9e677…），不用邮件里可能漏字符的转写。三行也说明：十四字段候选对象既不是 pretty runtime output，也不是 atomic_json runtime output；把格式改成 compact 并不能修复版本/schema错误。实际以该真实六字段1.0样本调用候选 oracle_frozen_90c_pending，得到 **CONTRACT_ERROR: frozen 90c pending strict closed field set required**。因此候选没有“真实冻结90c runtime正例”。修法：正例从 hash-pinned冻结runtime raw或冻结serializer/schema真实复现六字段1.0 compact sorted ASCII+LF，验证权威 intents/<canonical>.json、UUID/唯一 registry/raw；若另支持dev2.0，应独立命名 versioned fixture，不得混为90c实际输出，也不得要求真实旧输出先符合不存在14字段2.0形态。

F3 其他正项：候选自有十四字段形状下，四字段玩具、canonical filename mismatch、截断/额外字段/错类型、structured snapshot 的 regular/ACL/no-follow/reparse0/hardlink1/ADS0/prepost、parent/root/open checks、user-path、target duplicate、非目标 malformed record、K/commitment 状态、QA task、无 explicit auth 都真实命中。owner/QA 名义六阶段返回 BOOTSTRAP_ACTIVE_CLEARED、active=false，弱显示保持 device_ref=null；clear interrupted 显式恢复 settles once；rollback 保留原 active/既有 facts 且幂等；同 journal 显式 rerun 复用 facts、rollback after clear 拒。合同 policy :14037 也诚实标注 IN_MEMORY_CONTRACT_ORACLE_ONLY_NOT_RUNTIME_FILESYSTEM_PROOF，未把标签冒充 FS 实证。这些保留；不把 runtime CSPRNG/Windows ACL/fsync/rename/disk-full 静态层冒充已证。

但状态机仍 fail-open：

- **QA-B077-06 raw-first/phase truth。** bootstrap_run :1268-1287 只识别固定目标，未知 interrupt_at 值被忽略。传 interrupt_at=SYNTHETIC_DISK_FULL_AT_MANIFEST，实际返回 **BOOTSTRAP_ACTIVE_CLEARED**，没有 fail closed。resume :1320-1341 没有当前 phase→必备输出表：从合法 PREPARED_ACL_ENFORCED（仅 journal）显式恢复，实际最终 outputs 插入顺序为 **journal.json, manifest.json, locator.json, receipt.json, tombstone.json, original.bin**，原 raw 最后才写，违反 raw-first。伪造 phase/journal=BOOTSTRAP_TOMBSTONE_WRITTEN、只有 journal output而 raw仍以active_raw存在，未写 manifest/locator/receipt/tombstone，resume 仍补齐并返回 BOOTSTRAP_ACTIVE_CLEARED。修法：每 phase 建立完整 expected output/active/raw/journal 表，先拒绝不一致状态；恢复只能按顺序创建下一个输出，original raw先于manifest/locator/receipt/tombtone，全部 exact pin 后可 clear；未知/磁盘满/rename/stale tombstone/double-disposition 必须有闭合事件。
- **QA-B077-08 schema/raw自证。** oracle_bootstrap_state_integrity :1111-1135 只查 phase、journal_raw==canonical_v1_bytes(journal)、outputs journal相同及少量 identity；resume :1291-1343 不调用 closed journal schema/immutable journal pin。把最终 bootstrap journal 的 required tool_id 删除，再把可变 journal dict重新 canonical 成 journal_raw并更新 output，独立 schema 已 invalid，resume 仍返回 **BOOTSTRAP_ACTIVE_CLEARED**。修法：每条 resume/rollback 先验证完整 closed schema 和独立 immutable raw journal pin；禁止 dict→canonical→自比；提交 raw bytes后才可使用 parsed。加入删字段/重写bytes/自洽 output/schema-invalid resume 与 pretty非runtime字节负例。
- **QA-B077-05 registry-wide UUID唯一。** :1098-1101 仅统计 intent_id==目标 UUID 的数量。加入两条不同 canonical/filename、彼此合法但共享同一非目标 intent_id 的记录，枚举仍接受并 settle。当前目标虽唯一，权威 registry 整体却有重复歧义。修法：枚举全 registry 维护 intent_id 与 canonical/path 两个集合，任何全库重复在选目标前拒绝。

## 9. F4：闭合正项

contract cleanup_journal_cross_product_policy :14476 与 schema $defs.locator_cleanup_journal :4694。QA 自写独立 JSON Schema 求值（支持 ref/type/const/enum/pattern/allOf/anyOf/oneOf/not/if-then-else/required/additionalProperties/数组 items/min/unique）并与候选 reducer 对照，30 行全部一致：

- 合法 20：LOCATOR_CLEANUP × R1 × 6 普通 phases × null pins = 6；LOCATOR_CLEANUP × LEGACY × 同 6 phases × 非 null manifest/bootstrap/raw pins = 6；KEY_FREE_BOOTSTRAP × LEGACY × 6 BOOTSTRAP phase + ROLLBACK_REQUIRED/ROLLED_BACK × 非 null pins = 8。全部接受。
- 非法 9：ordinary legacy+bootstrap-only phase、ordinary legacy nullable pins、bootstrap+ordinary-only phase、bootstrap+R1 locator、R1+bootstrap-only phase、R1+bootstrap manifest pins、bootstrap nullable required pins、QA cleanup无task、cleanup缺actor_trust_anchor_id。全部拒绝。
- 独立再以 integrated cleanup oracle 重放 ordinary legacy bootstrap-only phase、ordinary legacy nullable pins、R1 bootstrap-only phase、R1 bootstrap pins、缺actor anchor 5 行，全部拒绝。普通 LEGACY cleanup不能误用bootstrap-only phase或可空pins，schema与oracle方向一致。

F4 判定 **PASS**；它与 F2 cleanup semantic wrapper 的缺陷分开，不因 integrated wrapper 缺 schema gate 就否定 schema 本身已完成穷举。

## 10. H1/H2/QA84D-03 与残余 runtime gate

H1：公开 durable_commit/public_projection/safe export/legacy receipt basis 文字与42a逐字段相同，仍只许 opaque fact IDs/safe facts；public receipt schema base有效，向 legacy_origin 注入 raw_member_sha256、raw_member_ref、raw_member_byte_length 均被 schema拒；native pending合法，audit redacted snapshot digest正例通过、错 digest拒，注入 canonical、raw_serial、original_record_sha256 均被 oracle拒。original_pending_sha256 是 redacted immutable snapshot canonical digest，公开零 canonical。**PASS**。

H2：opaque_fact_id_policy 要求 locked creation 点 fresh OS CSPRNG UUIDv4、完整随机、禁 raw/digest/canonical/K/ref/alias/timestamp/counter/historical hash 派生；index create-if-absent、overwrite=false、collision丢弃候选并最多8 fresh retries、域内多副本相等和跨域分域齐全。实际 raw-digest-derived UUID 使用确定性 source label拒；fresh UUID shape收；8次上限拒；reserved collision拒；同域/migration/archive copies mismatch拒。QA 把同一 digest-shaped UUID 配 OS label 会通过，正证明静态 oracle 只验 label，不能证明熵；合同 runtime_boundary 明说需未来授权 runtime/fake-root。**PASS（契约）/PENDING（runtime）**，不作 runtime entropy 实证。

QA84D-03：policy :14073 status 明示 MANDATORY_FUTURE_AUTHORIZED_RUNTIME_AND_FAKE_ROOT_QA_GATE_NOT_CLAIMED。generic/MAP inventory placeholder+null ref 返回 **UNTRUSTED_DISCOVERY_ONLY**；placeholder+nonnull trusted ref、MAP placeholder+nonnull ref、placeholder进入authorization均拒；keyed-looking shape 在 provenance_verified=false或runtime_verified=false时拒。HMAC wrong domain、unsalted digest均拒，正确 per-install domain正例与跨安装独立性通过。shape+两个 caller gate labels=true 才返回 trusted projection；这不是 HMAC/provenance 实现证据。placeholder不进arm/write/persist方向静态闭合，真实per-install key/HMAC/provenance、keyed display、fake-root QA 仍 pending，不判失败冒充通过。**PASS（静态）/PENDING（runtime/fake-root）**。

## 11. 剩余 QA-ID 与精确修法

| QA-ID | 级别/项 | 实际阻塞 | 必须修法 |
|---|---|---|---|
| QA-B077-01 | 高/F1 | standalone proof/backup 省略 expected actor/root/auth 仍接受 | expected三输入强制，缺失拒；省略参数直接负例。 |
| QA-B077-02 | 高/F2 | migration journal evidence ID/time/ref 单边改且重pin仍接受并idempotent | journal所有跨evidence字段对认证evidence和配置锚验；committed raw pin。 |
| QA-B077-07 | 高/F2 | locator/manifest relation不自洽也收；7/9计数多阶段被忽略；schema-invalid journal成功；runner无journal raw pin | 全关系重算、全phase计数表、closed schema先行、exact committed journal raw len/SHA对不可变pin。 |
| QA-B077-03 | 高/F2 | 旧active-slot/cleanup-presence helper仍漏ROLLED_BACK/HISTORY分支 | 删除旧入口或改成total表+直接负例。 |
| QA-B077-04 | 高/F2/M1 | legacy manifest zero raw hash、receipt fact loss、R1 arbitrary b'{}' last pending 自洽重pin后直接/集成均通过 | 全raw strict schema/semantic；receipt facts对原legacy；manifest→raw→locator全链；last pending闭schema和cross-record。 |
| QA-B077-08 | 高/F3 | 正例14字段2.0 pretty非冻结runtime；真实六字段1.0输出被拒；删tool_id重canonical后resume仍成功 | 冻结真实serializer/six1.0 fixture；dev2版本分列；closed schema+immutable committed raw pin在每阶段前验证。 |
| QA-B077-06 | 高/F3 | resume raw最后、伪TOMBSTONE phase无输出仍补完、未知failure label静默完成 | phase→output exact表、一步一步raw-first、未知失败拒；补disk-full/rename/stale/double事件。 |
| QA-B077-05 | 中/F3 | 全registry非目标intent_id重复被接受 | 全库intent_id/canonical路径唯一集合，选前拒重复。 |

## 12. 可接受性范围与后续

本报告的 QA disposition 是 **HOLD_REWORK_BEFORE_SIGNOFF**。它不提供“unsigned 技术内容可接受供最终权威 freeze/架构签发”的结论；只能作为架构师复核并决定返工的精确 unsigned 输入。保留的正面范围是 Git/归档/成员/LF/pins、离线四入口/计数/361真实执行/66键projection、F1集成锚时间消费正项、F4 schema穷举、H1、H2静态、QA84D03静态与90c兼容回归。F1独立入口与F2/F3高阻塞须由 contract worker 修 schema、docs、validator/renderer、自测及 projection pin，重新生成文档并提交新完整 unsigned SHA；本轮不替未来候选预签。

即使以后内容经架构最终 freeze，以下仍不是本候选可声称的通过：真实 OS CSPRNG 与索引碰撞、真实 per-install HMAC/provenance/keyed display、Windows ACL/no-follow/reparse/ADS、锁内 journal fsync/rename/disk-full/崩溃恢复须另行授权的 runtime/fake-root QA；M7 runtime/最终集成、产品 PASS、release、认证、真机/登录/API37 须在**精确的新 integrated SHA** 上分别经过正式 G1/G2、架构与权限流程。b077、42a9、84d、90c相关冻结/证据边界不变，本报告不更改它们。

机器证据：[phase1-v2-m7-contract-candidate-review-b07732e3.json](evidence/phase1-v2-m7-contract-candidate-review-b07732e3.json)。它包含两个 tar/73成员明细、八个 pin、四入口 stdout/rc/耗时、361逐项名称/expected/observed、66键 projection与90c/42a比较、264个独立探针逐项 expected/actual、8个 QA-ID 与全部 contract facts。最终 QA 提交完整 HEAD/clean/修改文件由 worker 回执报告。
