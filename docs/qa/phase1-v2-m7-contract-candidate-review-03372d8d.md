# AdbFlow v2.1 Option1 新 unsigned 候选 03372d8d 独立 QA 复核

## 1. 结论

**HOLD_REWORK_BEFORE_FREEZE / HOLD，新增 QA-FFA-02（fail-closed 正确性/冻结阻塞）。** 对精确对象 03372d8df34ef783e795bab090cd345a43a1e6df 的 Git 身份、七文件范围、双 tar、73 个 LF 成员、离线四入口、520/520 自测、68 键 projection 和真实 90c fixture 均已独立复算。HOLD-1/QA-FFA-01 的原 fail-open 已关闭：所有 standalone/integrated authorization、proof、backup evidence、consumption、provisioning、bootstrap 入口在任何成功摘要、expected artifact 或清 active 前强制 full closed schema，前轮 8 个失败探针全部安全拒绝。HOLD-2 已关闭：单一 6-phase matrix 同表驱动两个消费者，独立枚举 1,176 个 integrated 组合及 100 个 presence 组合全部一致。

**但发现一个合法输入被误拒的契约不一致。** provisioning journal 使用 UNINITIALIZED_VERIFIED、epoch_pin=null、current_epoch=(UNINITIALIZED_VERIFIED,None) 是标准 JSON Schema 2020-12 有效输入，contract epoch_rule 也明确允许；oracle_journal_epoch_time 自身接受它。然而候选 schema_instance_valid 把 minimum:0 错误应用于 null，导致返回 committed journal closed schema invalid，合法 provisioning 无法完成。这不是安全绕过/fail-open，而是 fail-closed 功能错误；仍不足建议最终权威 freeze。

本结论不是架构签发、QA 签认、产品 PASS、runtime/M7 最终集成、release、认证、真机/login/API37 授权。对象 status 仍 CANDIDATE_PENDING_ARCHITECT_SIGNOFF，final_authority=false，authoritative_runtime_contract=false，signoff 均 PENDING_NOT_SIGNED。所有 K/UUID/serial/state/journal/proof/anchor/时间均为 QA 合成输入；未读真实密钥、设备、外部状态，未跑 runtime、pytest、ADB、网络。QA 只新增本报告及同名 JSON；候选、生产代码、v1、90c、旧 ffa5/b077/42a/84d/7939 报告与证据未改，未 push。

## 2. 精确 Git 对象、范围与归档

- QA 起点：Xiaowei/adbflow-qa-stage1，HEAD f3ae8409bdf33303255d1acde0d4e711faaeb79e，tree d044559f8d1009dd8e298094bc1dcfc3b1a31ebd，初始 status --porcelain=v1 --untracked-files=all 为空。新提交完整 HEAD 由 worker 回执报告。
- 候选：contract/adbflow-v2-m7-device-ref，commit HEAD 03372d8df34ef783e795bab090cd345a43a1e6df，tree f21f850f6006f6630b286c41063b5fd6f9a7bd2d，唯一父 ffa5c7a9530b4437bac2445e4438acbae52b8061；ffa5 与 90c5b5f0fec5406e94a8342a12598a680a63aec1 均为祖先，merge-base(90c,HEAD)=90c，初始和最终候选 status 为空。
- 相对 ffa5 与 90c 均恰为七个允许文件：docs/phase1/contract-v2-candidate-review.md、docs/phase1/contract-v2-m7-device-ref-r1-memo.md、docs/phase1/contract-v2.md、src/adbflow/contract_v2.json、src/adbflow/contract_v2.schema.json、tools/render_contract_v2_doc.py、tools/validate_contract_v2.py。runtime/tests/README/认证/v1 零变化；v1 blob a3486ef9c1443b40993709e0331bde953f830c3f 与 90c 相同。

Git 2.51.2.windows.1 实跑 git -c core.autocrlf=false archive --format=tar 到 QA ignored artifacts：

| 归档 | bytes | SHA-256 | 成员 |
|---|---:|---|---:|
| 无 prefix | 2,078,720 | 81c095d26b45eee8a0947051d0544467c726c326df9fb1f80ecc76e5d2237742 | 82（73 file、9 dir） |
| prefix=adbflow-v2-m7-device-ref-contract/ | 2,078,720 | f3d86f8e7d7dfcc0a23986f339864ac691d86578f7b754d6e3c017e023c3c670 | 83（73 file、10 dir） |

仅成员类型 0/5，无重复/链接/设备/越界名；带 prefix 仅多一个 prefix 根目录。73 payload 的 type/mode/mtime/uid/gid/uname/gname、长度、SHA 全等，mismatches=[]。安全解包后磁盘成员与 tar raw 零差异；73 文件全 UTF-8、LF、CR0、NUL0。

| 八文件 pin | bytes | SHA-256 |
|---|---:|---|
| src/adbflow/contract_v1.json | 46,858 | 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e |
| src/adbflow/contract_v2.json | 529,472 | ade2cb26d16cf36872458a20aca2fe2fddda3ca5ada5899f6d284fcb27ebf274 |
| src/adbflow/contract_v2.schema.json | 219,939 | c626b08e6c952186313e9c245bb73e000049b7903396bbaadd35fe1f4459dee6 |
| docs/phase1/contract-v2.md | 281,104 | 3b3d8779e819fd9ce9346b887255db319225b0b4badf64508caab93f1885e514 |
| docs/phase1/contract-v2-candidate-review.md | 28,776 | ea7a208a6d0da6a77cf2c3cbe5774595229414ec43e31ee1ebc58abf14ac6358 |
| docs/phase1/contract-v2-m7-device-ref-r1-memo.md | 6,937 | d16e95d34c161e0fd05ea129acc1d7821c09c76283dfa63ec703f757e4d46eca |
| tools/render_contract_v2_doc.py | 36,037 | 8da6aa30199573a63abb8785f2bc7d98d3cf329a56481adf28b6d30b9bf641dc |
| tools/validate_contract_v2.py | 463,948 | eb1333f00041055a5bdd6d708cd3db67c607f600638dc894d32c4e727fbed506 |

## 3. 离线安全、实际四入口、自测与 projection

AST/literal 审计仅针对 QA 解包树 renderer/validator。imports 仅允许标准库安全子集（argparse/copy/hashlib/hmac/inspect/json/re/sys/datetime/pathlib/typing）及候选 renderer；无 socket/urllib/requests/subprocess/os/ctypes/ADB，无 eval/exec/compile/open/动态 import；inspect 仅用于自测必需签名检查，https 是 schema identifier。validator 只读包内 contract/schema/v1/生成文档；renderer 只写 QA clone 两文档。安全后才用 py -3 -B 和白名单环境隔离重跑。

| 实际入口 | rc | 实测 ms | 实际结果 |
|---|---:|---:|---|
| render --check | 0 | 158.386 | 两生成文档匹配 |
| render 写 QA clone | 0 | 147.420 | 写 281,104 / 28,776 bytes；前后 SHA 与归档完全相同 |
| validate | 0 | 380.912 | VALIDATION_OK；CANONICAL_ARCHIVE_RAW_LF_GATE；14/46/230/142；projection 261c523a…a3d05f |
| validate --self-test | 0 | 10,561.986 | SELF_TESTS_OK 520/520 |

实际 ms 与交付摘录 448/180/444/10352 不同，属主机负载；rc、计数、hash、projection 全一致。独立直接计数 operations=14、reasons=46、exit rows=230、v1 reason mapping=46、v1 operation/reason pairs=142。独立 68 键 compact UTF-8 projection：**375,869 bytes / SHA-256 261c523a9d5fd4d19d3993aba7c4370aa136b2d15e8d61587f37c69e89a3d05f**，匹配新 pin；旧语义与部分治理面相对 90c/42a 保持，b3_authorization_linearization、identifier_and_path_policy、global_parse_reason 为已审定 r1 治理差异。

520 行 stdout：唯一名称 520、PASS 520、expected 非空 520、expected 出现于 observed 520、NO_EXCEPTION=0、UNEXPECTED_EXCEPTION=0。组成：119 结构/schema/contract、85 oracle、64 F1、54 F2、16 F2/M1、58 F3、32 F4、**27 QA-FFA-01、65 HOLD-2**。新增 27 确实命中 standalone auth/proof/backup/consumption、provisioning coordinated raw/pin/closed schema/RFC3339/epoch、migration/cleanup/bootstrap integrated；新增 65 确实检查 matrix 常量、各 phase allowed/disallowed counts、bool/negative/duplicate、ROLLBACK_REQUIRED 的三组允许值及 tombstone-only 拒绝，不是空过。其缺口是 provisioning nullable 只测非法 UNINITIALIZED+pin=1，而未测合法的 UNINITIALIZED+pin=null（validator 3240–3241）；独立探针补上后命中 QA-FFA-02。

## 4. 独立探针与上轮完整回归

共 **1,975 个唯一探针：1,973 PASS、2 FAIL；2 个失败是同一 QA-FFA-02 根因的不同断言**，均为合法输入误拒，没有新的 fail-open。fixtures 重建为新 full_schema、KEY_PROVISIONING raw/pin 契约；负例目标关系均协调 raw/pin 后攻击，不以缺参 TypeError 冒充业务拒绝。

- 上轮 ffa5 的完整 337 id 全部存在并重放：**337/337 PASS；上轮 8 个失败全部安全拒绝**。extra auth => authorization evidence closed schema invalid；extra proof/backup/consumption => 对应 record closed schema invalid；coordinated provisioning 缺 required/extra/坏时间 => committed journal closed schema invalid；extra auth evidence 进 bootstrap => authorization evidence closed schema invalid 且 INPUT_UNCHANGED=True，不再清 active。
- 上一代 b077 的 264 id 仍全部在其中：**264/264 PASS，原 47 个失败场景 47/47 安全**；未继承旧报告通过，而是对 03372 新对象逐项重跑。
- 337 中的 F1 expected/trust anchor/RFC3339/消费、F2 raw pin/closed schema/跨对象关系/phase 计数/helper、F2-M1 raw/last pending、F3 真实 90c 六字段/raw-first/rollback/fault/registry-wide UUID、F4 30+5、H1 10、H2 12、QA84D-03 11 均继续通过。
- 原 90c blob state.py cd8a787…、intents.py 741e9ed…、redaction.py 59a649b… 在本候选相同；独立生成 armed 六字段 1.0 compact ASCII sorted JSON+LF **255 bytes / f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f / LF1 / CR0**；armed/dispatched 正例、state machine、dev2.0 607/696 仅 dev 的边界全部保持。

## 5. HOLD-1/QA-FFA-01：closed schema 与 provisioning raw/pin/epoch

**原 fail-open：CLOSED。** ten个关键入口的 full_schema 参数经 inspect 均无默认（ALL_REQUIRED）。独立 schema-cross 共 163 条有效/无效断言通过；HOLD-1-schema 142 条直接 schema-invalid + standalone oracle 拒绝均通过且输入不变。覆盖：

- authorization：额外字段、17 个 required 逐一删除、explicit bool/type、issued_at wrong type、uppercase pattern、actor/scope/source enum、qa_harness_ref wrong nullable type、owner 带 QA task 与 QA 缺 task 的条件互斥。实际统一在语义摘要前拒绝 authorization evidence closed schema invalid。
- pre-r1 proof：额外字段、35 个 required 逐一删除（含新增 backup_source_binding_digest）、key length/type/const/verified_at/pattern/proof_kind/issuer/source/alias 与 nullable backup binding；返回 pre-r1 upgrade proof closed schema invalid，不返回 PRE_R1_VERIFIED。新 backup_source_binding_digest 是 required 且角色/schema 对应正确。
- migration backup evidence：额外字段、32 个 required 逐一删除、manifest length/single_use/verification result/enum/pattern/owner-QA conditional；返回 migration backup evidence closed schema invalid，不返回 DURABLE_BACKUP_MATCH。
- trust consumption：额外字段、22 个 required 逐一删除、length bool、rollback_releases_consumption true、digest input、pattern/enums；返回 trust consumption record closed schema invalid，不返回 NEW_SUBJECT_CONSUMED。
- integrated：6 条 authorization extra 经 migration recovery、cleanup recovery、bootstrap extra/missing/wrong-type/QA-missing-task 均在不修改输入、不生成 success、不清 active 下拒绝；bootstrap 即使 early semantic guard 先拒也维持 INPUT_UNCHANGED=True。候选已从最终 observed 改为 closed schema invalid。
- local authorization schema/oracle 角色对齐：owner 与 QA valid roles 通过；owner/QA 交叉 source、QA missing task、owner with task、unknown enum/pattern 均在 full closed schema 拒；没有以弱默认绕过。

**Provisioning raw/pin/epoch 的新契约已真实生效。** 接受 supplied exact journal_raw + KEY_PROVISIONING committed_journal_pin，并在 proof/consumption/auth 结果前依次校验 pin raw length/SHA、parsed equality、canonical V1、closed journal schema、RFC3339/时间顺序及 pinned/current epoch。独立实际结果：

- 原六类失败：删除 created_at/updated_at/epoch_state/epoch_pin、proof 删除 record_type、journal extra、created_at=not-an-rfc3339-time，全部协调 canonical raw+pin 后仍拒；前五及 extra/bad time 报 committed/pre-r1 closed schema invalid，proof record_type 报 pre-r1 upgrade proof closed schema invalid。另测删除 actor_trust_anchor_id/authorization_source/record_type、extra、wrong types、negative/bool/nullable 条件、enum/pattern，全部拒。
- raw 攻击：pretty、trailing LF、截断、尾随 bytes、parsed/raw mismatch、空 raw、raw length/SHA pin 不符，均拒；pretty/trailing 协调重 pin 后仍报 noncanonical；不能 dict→canonical→自证。pin missing/extra/wrong kind/phase/id/digest、never_public=false 均拒。协调重 pin 后改 actor_trust_anchor_id 到错配置或改 authorization_source，都与认证 evidence 关系不符而拒。
- 有效期/单次边界：owner PINNED 正例、UNINITIALIZED epoch_time helper 正例、now=proof consumed_at 正例继续通过；now=not_after、未来/naive/impossible/逆序时间、malformed proof/consumption timestamp 均拒；旧 QA task/BL03 proof 与 QA backup 正例、wrong expected token/actor/root 负例仍通过。

**新阻塞 QA-FFA-02。** 合法状态 epoch_state=UNINITIALIZED_VERIFIED、epoch_pin=null 的 provisioning journal：

| 独立断言 | 实际输出 |
|---|---|
| Draft 2020-12 schema 语义 | STANDARD_SCHEMA_VALID；schema epoch_pin 是 [integer,null] 且 allOf 对 UNINITIALIZED 条件要求 null；minimum 只约束数值实例 |
| candidate oracle_journal_epoch_time(record, (UNINITIALIZED_VERIFIED,None), now) | 接受 |
| candidate schema_instance_valid(record, installation_key_provisioning_journal, full_schema) | false / CANDIDATE_SCHEMA_REJECTS |
| candidate oracle_key_provisioning_journal_integrated（协调 canonical raw+pin/current_epoch） | CONTRACT_ERROR: committed journal closed schema invalid，未返回 PROVISIONING_JOURNAL_PINS_VERIFIED |

根因是 tools/validate_contract_v2.py:96–99：minimum/exclusiveMinimum 条件为 type(value) not in {int,float} or value < minimum，因此 null 被错误拒绝。schema.json:2661–2672、2821–2841 合法；contract_v2.json:11746 明确 null only for UNINITIALIZED_VERIFIED with independently verified uninitialized current epoch；oracle_journal_epoch_time:944–962 也支持。修法：minimum/exclusiveMinimum（以及同类 numeric keyword）只在 json_type(value) ∈ {integer,number} 时应用，或把 nullable integer 写成 anyOf [null, {integer,minimum}]；加入合法 UNINITIALIZED/null 正例与 bool/负数/字符串/pinned-null 负例，重 pin/selftest/projection 并出新完整 unsigned SHA。今轮不能替未来 SHA 预签。

## 6. HOLD-2：单一 CLEANUP_PHASE_OUTPUT_MATRIX

**CLOSED。** 候选常量在 tools/validate_contract_v2.py:191–198，cleanup_phase_output_allowed 在 201–204，integrated recovery 在 1355 调它，presence helper 在 1378 调同一 helper；不是两套手写分支。独立期望表：

- PREPARED_ACL_ENFORCED：仅 (pending,locator,history,tombstone)=(1,1,0,0)。
- HISTORY_WRITTEN：仅 (1,1,1,0)；CLEARED：仅 (0,0,1,1)；ROLLED_BACK：仅 (1,1,0,0)。
- LOCATOR_TOMBSTONE_COMMITTED：仅 (1,1,1,1)。
- ROLLBACK_REQUIRED：仅 (1,1,0,0)、(1,1,1,0)、(1,1,1,1)；tombstone-only (1,1,0,1) 拒。

独立枚举 6 phases × 2 pending × 2 locator × 7 history [-2,-1,0,1,2,True,False] × 7 tombstone，共 **1,176 integrated 组合全部 PASS**，允许组合返回各自固定 RECOVERABLE/IDEMPOTENT 值，其余负值/bool/>1/重复/错 phase 全部拒绝。另枚举 6×2^4 共 96 个 presence 组合 + 4 个 non-bool 参数，**100/100 PASS**。ROLLBACK_REQUIRED 0/0、1/0、1/1 正例与 0/1 负例直接命中，matrix 常量逐项 exact。selftest 的 65 HOLD-2 与新矩阵一致，但独立证据不以其替代。

## 7. 回归边界、最终意见与后续门

F4 30 行 schema 交叉 + 5 integrated、H1 10 条 public raw 边界、H2 12 条静态 CSPRNG/禁派生/索引、QA84D-03 11 条静态 placeholder/trusted-ref/HMAC domain 均继续 PASS。H1 公开零 raw digest/length/path、H2 禁确定派生、QA84D-03 placeholder 禁进 trusted authorization 的方向无回归。真实 CSPRNG 熵/碰撞、per-install HMAC 来源、Windows ACL/no-follow/reparse/ADS、锁内 fsync/rename/disk-full/崩溃恢复仍需后续授权 runtime/fake-root QA；这里的 oracle 是内存合同，不证明真实 OS/filesystem。

最终精确意见：**HOLD；03372d8d 的 unsigned 技术内容已关闭上轮 fail-open 和矩阵缺陷，可以为架构复核与修法提供精确输入，但尚不足建议最终权威 freeze，剩余阻塞 QA-FFA-02。** 修复这一 fail-closed 契约不一致并由 contract worker 提交新的完整 unsigned SHA 后，应重放本轮 1,975 探针和 520 自测；架构最终权威 freeze 后，仍不是权威/PASS/runtime/最终集成/真机/认证/API37，后续授权 fake-root 与**精确新 integrated SHA** 的正式 G1/G2 仍待。本报告不对外发送消息、不写候选、不替架构签发。

机器证据：[phase1-v2-m7-contract-candidate-review-03372d8d.json](evidence/phase1-v2-m7-contract-candidate-review-03372d8d.json)。含双 tar/73 成员明细、八 pin、实际 stdout/rc/耗时、520 自测逐项、68 键 projection、1,975 探针、旧 ffa337/8 与 b077264/47 映射、HOLD-2 全枚举、90c OID/255-byte fixture、QA-FFA-02 的字段/行/复现/修法。
