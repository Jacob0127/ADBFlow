# Item278 — R3 A-KEY-011 Contract Candidate v0.4.5 独立 QA 复审

日期：2026-12-31。**独立 QA 意见：ACCEPT_FOR_NEXT_GOVERNANCE_REVIEW。** 该意见只供 Architecture/治理决定是否另行审查或 freeze；不是 QA signoff、freeze、norm、新 tag、runtime、production、device 或 release PASS。Candidate 为 ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5，exact tip `5e8e600751b9527c91468784413c7d381b7cc15c` / tree `f2d38598fa860d696a292bd76b82c4904e08a24e`，machine subject `e1a055fa859c2b456658286a87145ab3d8c33b9d` / tree `2e358270403d14f91d7a9924d044df8246415b80`，branch `contract/adbflow-r3-akey011-trusted-backup-v04`。

## 1. 权威输入与 exact Git

- Envelope 实测 44,889 bytes / SHA-256 `349f959b6975e101b90e2a5caa0e29aa3d224887fb9be9936bbdc36b11438724`；Architecture 报告实测 16,485 / `d17a0451029be04c373b9ea69c5f521adef847b43774afb9f63a479ebd5b903d`，均与任务输入一致。Architecture 的推荐只证明其独立复核意见，不替代本 QA 验证。
- 从 origin 重做的 isolated exact clone 中，HEAD/tip 与 tree 精确匹配，branch 准确、worktree clean；tip sole parent 为 machine subject `e1a055fa…`，subject parent 为 `0d10cd39…`，base `6dea75f2…` 是 tip 祖先。base..tip 共 14 commits；subject lineage 含 13 commits，随后只有声明过的 manifest 与两个 evidence 文件。
- 旧 v0.4.4 tip `528b2665…` 与 tree `e3565be8…` 保留且仍为 tip 祖先。corrected authoritative tag 仍为 tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda` / commit `6dea75f2…`；tip 无 tag，base 之后任何 commit 均无 tag，未创建 freeze/新权威 tag。
- base..tip 为 **117 个新增文件 / +174,828 / -0**，范围仅为根 `.gitattributes` 与授权的 `docs/phase1/r3-akey011`、`src/adbflow/r3_akey011`、`tests/r3_akey011`、`tools/r3_akey011`；outside-scope=[]。冻结 6dea 的 55/55 protected blobs 与 modes 逐项相等。`git diff --check 6dea..tip` 实测 **rc=0，0 diagnostics**。

## 2. Artifact、evidence accounting 与字节卫生

- Manifest 实测 **98,347 bytes / SHA-256 `61323d31c5079740309fe888c0fac1827a44f15628579140003e0c8db48a7f34`**；status 为 `DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED`。Manifest 与 execution envelope 的 authority 都声明 frozen=false、normative=false、runtime_authorized=false、new_tag_created=false；其字面 pending 状态分别为 `qa_signoff=PENDING_RE_REVIEW_AFTER_V045`、`architecture_review=PENDING_AFTER_QA_REWORK`。QA 自身结论仍是 `formal independent_qa_signoff=PENDING_NOT_SIGNED`。
- 29/29 subject artifacts 在 machine subject 的 Git blobs 中按 bytes/SHA 全匹配，路径唯一；2/2 evidence files 在 final tip 匹配，路径唯一；subject/evidence 无重叠。envelope 的 9/9 tracked review inputs（builder、contract、crosswalk、legacy_diff、manifest、report、schema、vector_results、vectors）在 final tip 全部匹配；9/9 旧 v0.4 输入副本仍与原 bytes/SHA 一致。
- subject 后变更精确为 `candidate-manifest-v0.4.5.json` 加两个声明过的 evidence 文件 `candidate-review-report-v0.4.5.md`、`build_evidence_enclosure_v045.py`；manifest 由外部 envelope 自外钉住、自身不含 hash，无 self-pin 循环，也无未申报 post-subject 变更。
- 117/117 changed paths 的 final-tip Git blob 与 isolated worktree bytes 完全相同，全部有效 UTF-8，无 BOM、无 NUL。旧 tip 到 final tip 的 32 个 v0.4.5-authored paths（29 subject + manifest + 2 evidence）均为 LF-only，CR=0 且 trailing whitespace=0。
- 根 `.gitattributes`（2,451 / `8fe2ae9f…`）显式列出 21 个历史字节保留例外；21 个 blob 全部与旧 v0.4.4 完全相同，且与 32 个当前 authored paths 无重叠。117 paths 中仅 9 个历史 blob 含 CR（旧 v0.4.2–v0.4.4 docs/manifests/legacy diff 与两个旧 vector-results；其余含 CR 的例外也已保留）；当前 contract/docs/md 无隐藏字节漂移。治理例外已被新 manifest 的 `.gitattributes` subject pin 覆盖，且没有削弱 `diff --check` 的真实 rc=0 结果。
- 交付形态是 Git tree，不是 archive；无需重建/解包的 candidate archive。关键交付实测：

| Path | Bytes | SHA-256 |
|---|---:|---|
| `docs/phase1/r3-akey011/candidate-manifest-v0.4.5.json` | 98,347 | `61323d31c5079740309fe888c0fac1827a44f15628579140003e0c8db48a7f34` |
| `docs/phase1/r3-akey011/candidate-review-report-v0.4.5.md` | 5,167 | `54d501df1388249e29cea28d12136f9b56a2bfa7f510155b46df3bba746dd0ef` |
| `docs/phase1/r3-akey011/contract-candidate-v0.4.5.md` | 22,082 | `dd7782452b615910ea986a1e1ae0a3d42531a0cbcdd2dce76a2d9f7edfedc31b` |
| `docs/phase1/r3-akey011/crosswalk-v0.4.5.json` | 220,576 | `f80b37fdc7cd96ebe8a4298b2d3b189c39692b216f72aa5383410d4e430906b4` |
| `docs/phase1/r3-akey011/legacy-6dea-diff-v0.4.5.json` | 12,466 | `e41d2be5940e834e28378cf523907cac9c6a33264d645f43efcb23085bfdd44a` |
| `docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json` | 158,213 | `4baec5fecb6e12c278d871ed7ba2e75aa5845216472ffa002b589f44de2c7ff0` |
| `src/adbflow/r3_akey011/oracle.py` | 101,734 | `9a939d9ae74e90c71ea61a0f20145a811ff1d73d6ffb39a0e94e6571b8711222` |
| `src/adbflow/r3_akey011/oracle_closed_v045.py` | 239,275 | `c6538d6ebb257e3c187d48d3e84913438fb43dca3943d1b1f2ef2dabd2cc04b9` |
| `src/adbflow/r3_akey011/validator.py` | 149,371 | `c3830652788b716f28895452943bed8ae4b8b3cadeb05b25e3f58b827a9ea157` |
| `tests/r3_akey011/vectors-v0.4.5.json` | 345,518 | `989564693f6c902b3d91d932b3ecb12061e937348ac1a0a60e54a5434dc90841` |
| `tests/r3_akey011/vector-run-results-v0.4.5.json` | 825,446 | `88b2d28dd45b64c4ed6e0dbe727b8a5f27120b7a0d6e64f143e97fba7d7f79fb` |
| `tools/r3_akey011/vector_runner_v045.py` | 19,754 | `947d04e7fafeb91b1ce5ff95ba07466311a5039157cbef84ee074a199b1c3b42` |
| `.gitattributes` | 2,451 | `8fe2ae9fb19b77511231a5f59490ebe08da3f4ca31232c6001efb59be34d62af` |

## 3. Schema 与独立引擎结构

- Schema 为 JSON Schema 2020-12，57 个 `$defs`，top-level oneOf 为 25 个唯一 record types；37 个 typed object nodes 全部 `additionalProperties=false`，所有 required 键都在 properties，521 个本地 `$ref` 全可解析，无未知 keyword，无无约束 string property。Schema top-oneOf、`validator.SUPPORTED_RECORD_TYPES`、`oracle._ORACLE_DISPATCH` 三集合相同；无 TODO/FIXME/placeholder/TBD/candidate decides，无源码动态 `eval`/`exec`，合同源码无 network/process/CNG/provider import。
- `oracle_closed_v045.py` AST import 仅为 `__future__`、`json`、`re`、`typing`，不 import validator/schema/oracle。它含静态 `SHAPES = {"$defs", "oneOf"}`，QA 深度比较证实与当前 schema core 完全相等；六项 forbidden key 集合精确为 `authorization_evidence_byte_length`、`authorization_evidence_sha256`、`durable_copies`、`automatic_recovery`、`old_proof_reconstruction`、`consumption_release_on_recovery`。
- `oracle_record_ok_v043` 在 semantic dispatch **之前**调用 `oracle_closed_gate_v045`；异常路径只返回 False，不 fail-open。validator 不 import oracle，oracle 不 import validator/schema；三者的独立性不是只靠函数名或文档。

## 4. QA-V044-HOLD-01 整改关闭

- **裁定：CLOSED_INDEPENDENT_QA_V045。** 候选 shipped `check_closed_gate_v045.py` 实际 rc=0：25 types × 7 forbidden/extra root mutations =175，加 10 个 nested probes，共 185；45/45 ACCEPT controls 的 oracle trace 均含 gate call，errors=[]。
- Architecture 的 175 root + 252 nested 是它自己的 ad hoc 探测；候选正式 matrix 与脚本实际是 175 root + 10 nested =185，不混写两个口径。QA 没有采信该自报数字，而是从每类型一条合法 ACCEPT record 自行构造递归变异，逐条先由 QA-owned JSON Schema 2020-12 evaluator 确认为 schema-invalid，再交叉比较 candidate SchemaChecker、closed gate、validator 和 oracle。
- QA 独立语料共 **4,350** 个 schema-invalid mutations：deep forbidden/unknown single 420（60 个实际对象节点 ×7；其中 25 roots、35 nested，覆盖全部 25 types），all-objects combined forbidden 25，deep wrong type 1,070，missing/deleted key 1,050，root wrong type 50，enum/pattern/const/nested-branch domain 1,717，record_type wrong branch 18。25/25 合法基线先由全部五个引擎接受。
- 结果：QA schema 与候选 schema 分歧、closed gate false accept、validator false accept、oracle false accept、候选 SchemaChecker false accept 均为 **0/4,350**；无未预期 validator/schema exception。独立 probe 同时证实旧 alias、C-05 禁键、未知额外字段及深层数组/对象注入全部 fail-closed。QA-V044-HOLD-01 原有 27/45 等 fail-open 已被结构性和对抗性测试关闭。

## 5. QA-V044-HOLD-02 整改关闭

- **裁定：CLOSED_INDEPENDENT_QA_V045。** Crosswalk 220,576 / `f80b37fd…`；独立解析 45 resolutions + 8 V03 gaps = **53/53 rows** 都有非空 schema_paths/schema_pointers，且每行两条列相容。共 **208 pointer occurrences / 51 unique pointers，208/208 可解析**，无死 pointer、无缺行；technical_input 绑定当前 v0.4 matrix，schema_binding 绑定当前 schema path/bytes/hash，legacy_diff_binding 绑定 v0.4.5 artifact，4/4 input_bindings 实测匹配。
- 45/8/5 ID sets 与矩阵唯一并相等：45 resolutions、8 V03-GAP groups、5 GAP-09 obligations。53 行每行都含 ACCEPT/REJECT 引用及实际 trace 中的 rule symbols；1,770 个 row vector refs 加 supplemental 185 refs =1,955 refs，映射到 **362/362 唯一 vectors**，orphan/silent unreferenced=0，missing=0，family mismatch=0。
- Supplemental family 精确为 1 个 `CLOSED_SCHEMA`、185 vectors；旧 V044-BUILD-001…004、DURABILITY-001…003 与全部新增 vectors 均被分类，无旧 v0.4.1/0.4.4 active binding。独立核对 rule symbols 共 2,973 occurrence /114 unique，全部可在对应 vector 实际 rule_calls 中解析；候选 resolver rc=0，208 pointers checked，errors=[]。
- Legacy 6dea 独立读取冻结 Git blob（862,490 / `ae073fed…`）：32 exact migration fields、13 phases、11 rollback steps、6 closed roles、24 raw roles 全匹配。新 migration_backup_evidence required=70：31 个同名保留，旧 `authorization_evidence_sha256` split 为 `authorization_evidence_record_byte_length` 与 `authorization_evidence_record_sha256`；旧名及旧 alias 均不在新 schema。37 个新增字段定位唯一，owner recovery const 位于 7 个 closed types，C-05 三键 absence=[]；authored-consumption、rollback-never-releases-consumption、armed/dispatched 语义与冻结 6dea 一致。

## 6. QA-V044-HOLD-03 整改关闭与真实命令

- **裁定：CLOSED_INDEPENDENT_QA_V045。** `git diff --check 6dea..tip` rc=0；`git diff --check` 从旧 v0.4.4 tip 到新 tip 也 rc=0。32 个新 authored paths 无 CR、无 trailing whitespace；21 个历史 whitespace exceptions 原字节不变且不覆盖任何新 authored path。候选 hygiene 脚本自报检查 31 paths（不含外部自钉 manifest）；QA 额外把 manifest 纳入，仍是 LF/no trailing whitespace，因此实际独立范围是 32/32。

实际在 exact clone 上执行（`PYTHONDONTWRITEBYTECODE=1`，只运行候选 TEST_ONLY / 标准库工具；未运行 candidate runtime）：

| Command | QA 实测 |
|---|---|
| `validate_candidate.py --schema-check` | rc=0；PASS，errors=[] |
| `validate_candidate.py --matrix-check` | rc=0；25/25 record types PASS |
| `validate_candidate.py --full-suite` | rc=0；57 defs /25 types，全部子检查 rc=0 |
| `vector_runner_v045.py --report QA-temp` | rc=0；362/362 PASS，50 ACCEPT /312 REJECT，1,373 assertions；QA rerun 825,446 / `88b2d28d…` 与 committed result 字节一致 |
| `python -B -m unittest discover -s tests -p test_*.py -q` | rc=0；Ran 125 tests，OK |
| `check_coverage_v045.py` | rc=0；matrix 25，129 invoked rule symbols，9 audit-raw consumers，direct raw parse bypass=0，errors=[] |
| `resolve_crosswalk_v045.py` | rc=0；208 pointers checked，errors=[] |
| `check_closed_gate_v045.py` | rc=0；185 matrix cases，45/45 accept controls gate-called，errors=[] |
| `test_legacy_6dea.py` | rc=0；32/13/11/6/24 |
| `check_manifest_accounting_v045.py` | rc=0；29 subject +2 evidence，9 tracked inputs 全匹配，errors=[] |
| `check_noncanonical_audit_cli_v045.py` | rc=0；9/9 exact rc30/FAIL/AUDIT_RAW_NOT_CANONICAL_V1 |
| `check_clean_checkout_v045.py --commit 5e8e6007` | rc=0；117 tracked paths +9 original inputs，mismatches=0 |
| `check_workspace_hygiene_v045.py` | rc=0；diff-check rc0，exceptions unchanged，errors=[] |

QA 自有回归也在同一工作树实际运行并全部 rc=0：`qa.m7_v21.selftest` 23/23；`qa_output_paths_selftest` 11/11、49 assertions；`item253_selftest` 15/15；`owner_final_status_selftest` 28/28；`runtime_delivery_selftest` 59/59；`resource_selftest` 21/21；`r3_akey011_v04_selftest` 18/18、211 assertions、10 groups；`harness --mode selftest` 23/23。以上均为 HARNESS/QA 自测，不是 runtime 或产品 PASS。

独立解析 362 vector IDs 全部唯一，result IDs 集合完全一致；assertions 分布为 primitive_check 10、validator_outcome 352、oracle_outcome 352、validator_oracle_agreement 352、validator_failure_code 307，共 1,373；声明/实际 distribution 相等，所有 expected==actual、pass=true，无空 PASS、无异常吞掉、无 rule_symbol error。25/25 types 均有通过 ACCEPT 与 REJECT 且实际 trace 含 validator/oracle。Runner tamper self-test 3/3 检出 input/expected/assertion 篡改。

9 条 noncanonical audit raw negative 由 QA 从 vectors 的 context mutation 独立解码：6 个 3,317-byte custody journal raw（`a6cb18f1…`）、1 个 1,139-byte retirement raw（`b30aa068…`）、2 个 1,133-byte recovery raw（`d71894d6…`）；均为可严格解析、非 canonical 的多行 JSON。9/9 validator/oracle 拒绝，CLI 9/9 精确 `rc=30`、status FAIL、code `AUDIT_RAW_NOT_CANONICAL_V1`，base canonical controls 被两种引擎接受，trace 均走 canonical audit parse helper，无 generic error 或后续动作。

## 7. 结论、残余与边界

三项 v0.4.4 QA HOLD 均被 exact v0.4.5 对象真实关闭。QA findings=[]，独立意见为 **ACCEPT_FOR_NEXT_GOVERNANCE_REVIEW**，供 Architecture/治理继续其流程；QA 不自签 independent_qa_signoff、不 freeze、不创建/移动 tag、不授权 runtime。

下列能力仍未执行或验证（NOT_RUN/UNVERIFIED）：真实 ECDSA/CNG/TPM/provider custody、真实 RSA-OAEP/AES-GCM、Windows ACL/reparse/ADS、durability/fsync 与物理卷独立性、Owner 离线仪式、production enroll/runtime、A74/B/C/fault/seam、device/product/release/H0/G1/G2/certification/API37。TEST_ONLY synthetic keys/HMAC shape 只证 schema/rule/parity，不证明真实密码学、OS 或生产资源。

Owner Item256 无 QA 专用身份/CNG key/admin key/registry 资源仍为 `OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION`；最终 task-bound actor A74 为 NOT_RUN/UNVERIFIED（0 执行/0 PASS/0 FAIL/74 NOT_RUN/0 BLOCKED），B14 deferred/NOT_RUN 且无 seams，C5 未测/BLOCKED，共 19 未测；总 93 维持 PASS 0 / NOT_RUN 88 / BLOCKED 5。formal independent QA signoff 仍 `PENDING_NOT_SIGNED`；无 READY_BOUND、A74/runtime/H0/product/release/certification/API37/device PASS；cfc 不继承。R3 v0.4.5 candidate 仍未冻结、非 norm、未授权 runtime，GAP-09 obligation 仍只是候选合同/测试证据，不是 runtime 或生产交付。

QA-only 交付物：

- `qa/m7_v21/item278_r3_v045_candidate_audit.py` — 82,059 bytes / SHA-256 `b5b8d97eba98bc17f3f851bede946382db7c251b21fe6498de1c7b40fee55e13`；独立审计脚本，实际 rc=0。
- `docs/qa/m7-v21/evidence/item278-r3-akey011-v045-independent-audit.json` — 188,919 / `f901d3eed3ff1deb9b0cdeb25a79e3ef8bb138dca7b4c044971d7e9d5aec1be0`。
- `qa/m7_v21/item278_r3_v045_feedback.json` — 22,757 / `e3d3ea2a9a6f360a1d3861a29545b4682867a42bbeb21f974561dfac8e2e2025`；逐条列 53 rows 与 5 obligations。
- `qa/m7_v21/item278_status.json` — 机器状态；无 candidate/frozen/architecture/old-evidence 修改，无 adapter，无 runtime/A74/B/C/seam，production enroll=false，push=false。
