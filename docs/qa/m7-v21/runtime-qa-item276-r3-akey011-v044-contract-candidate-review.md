# Item276 — R3 A-KEY-011 Contract Candidate v0.4.4 独立 QA 复核

日期：2026-12-31。**独立 QA 结论：HOLD。** Candidate 为 ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.4，exact tip 528b2665b9ec49881ccd105838a4e1c96b696a14 / tree e3565be8764aad314ee6d6e8058e1e5d35e5af77，machine subject 40e42ab9be8900425e44ce0e76029fbfa8d4b496 / tree 501d6716889cdecefbe0588a79eca90d84e30199，branch contract/adbflow-r3-akey011-trusted-backup-v04。该意见仅用于 Architecture/治理判断是否需要返工；不是 QA signoff、freeze、norm 或 runtime 授权。

## 1. 权威输入、Exact Git 与范围

- Envelope 实测 18,950 bytes / SHA-256 8a7cb37d0433ae309151525702e080a473cfcc30f4f33ef88c52879a9587fc59，匹配。Architecture PASS_FOR_QA_REVIEW 报告实测 16,763 / b9be8ba118fa4876e0faaa7d59aad27dc4e1b45f38ed7839e4578fa434646d1c，匹配。Architecture 推荐仅在 QA 独立复核前成立，不能替代本报告。
- Exact isolated clone：HEAD/tip 528b2665、tree e3565be8、sole parent/machine subject 40e42ab9，worktree clean。6dea75f2/tree 51632f32 是 tip 祖先；tip parent 等于 machine subject；base..tip 共 11 commits。Protected corrected tag 仍指向 tag object 35c0b5b3… / commit 6dea75f2；tip 无 tag，post-base commits 无任何 tag。55/55 protected blobs/modes equal。
- Base..tip 为 90 个新增文件（+112,294/-0），全部位于 docs/phase1/r3-akey011、src/adbflow/r3_akey011、tests/r3_akey011、tools/r3_akey011；outside allowed scope=[]，冻结 6dea 合同/schema/validator/docs/runtime/tests/README/v1/历史均未改。
- **交付卫生问题 QA-V044-HOLD-03**：git diff --check 6dea..tip 返回 rc=2；共 5,693 行诊断、2,848 个 whitespace 行、15 个文件，其中包括当前 contract-candidate-v0.4.4.md 的 139 行。当前 contract 的 Git blob 为 20,540 bytes，含 139 个 CR 与 228 个 LF（CRLF）。四个候选子树 .gitattributes 使用 * -text，因此这可能是保留字节的结果，但它仍使要求的 diff-check 失败；治理若允许 CRLF 例外，建议在新 exact manifest/报告中明确，否则应规范化为 LF 并重新钉 hash。

## 2. Artifact/evidence accounting 与字节

- Manifest 实测 45,710 bytes / SHA-256 4b9b46ff9ff81e19a53adb4d00732e3121e629dcb4f907e3e9b79b15778b9c9b；状态 DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED；authority.frozen/normative/runtime_authorized 均 false，qa_signoff PENDING_NOT_SIGNED。Manifest 不含自身 SHA，self-pin 位于 external envelope.tracked_review_inputs.manifest。
- 20/20 subject_artifacts 在 machine subject 40e42ab9 的 Git blobs 逐一重算 bytes/SHA 匹配，路径唯一；2/2 evidence_files（build_evidence_enclosure_v044.py、candidate-review-report-v0.4.4.md）在 final tip 528b2665 匹配，路径唯一；subject 与 evidence 无重叠。Envelope tracked_review_inputs 的 8 项（builder/contract/crosswalk/manifest/report/schema/vector_results/vectors）在 final tip 全部匹配。
- 9/9 原 v0.4 输入副本在 final tip 的 Git blob 与 bytes/SHA 匹配（main-draft 34,612/67d3bc03…；matrix 19,684/21c36ec6…；cover 5,542/6a6fab3c…；correction 2,635/81f523d4…；manifest 5,866/29710ab8…；QA feedback 64,130/a9384bbe…；vectors 14,313/c7af1525…；oracle 50,215/9af0c6c5…；review 9,035/11bfcd2f…）。这不是 archive 包，交付是 Git tree；无 archive 重建项。
- 90/90 changed paths 的 final-tip Git blob 与 isolated clean worktree bytes 完全相等，UTF-8 有效、无 BOM。CRLF 不只出现在当前 contract，也出现在历史 inputs 与部分历史候选文件；它们受 -text 保护而保持原字节。Manifest/evidence 核心 bytes/SHA 无错配、无重复、无自我哈希循环。

## 3. Machine schemas 与规则引擎

- Schema 158,213 bytes / SHA-256 c5210f8ff6ccafdc3c23b0bdf13951d8ee2d185183f425049de376f3aa0789c3；JSON Schema dialect 为 2020-12，57 个 $defs，top oneOf 25 个唯一 record types。37 个 typed object nodes 全部 additionalProperties=false；required 均落在 properties；521 个 local $ref 均可解析；无未知/未实现 schema keyword，无无约束 string property。SchemaChecker 与 candidate --schema-check 均 PASS（errors []）。
- Schema oneOf、validator.SUPPORTED_RECORD_TYPES、oracle._ORACLE_DISPATCH 三方均为同一 25 types。Validator/oracle/canonical/schema 只用标准库和本地 canonical/synthetic/schema 模块；oracle 不 import validator 或 schema，validator 不 import oracle。合成签名是确定性 TEST_ONLY HMAC→ DER 形状，不是实际 ECDSA/CNG。实现无 TODO/FIXME/placeholder/candidate decides 或 real crypto/provider import。
- **独立 oracle 的高危 fail-open（QA-V044-HOLD-01）**：我以 45 个 ACCEPT record vectors 的合法记录为基线（45/45 validator 与 oracle 均先确认为 True），逐条追加合同禁止的顶层字段后直接调用两个引擎：
  - 追加未知 unexpected_extra_field：validator 45/45 拒绝（SCHEMA_INVALID），但独立 oracle 对 27/45 返回 True，涉及 14/25 类型（artifact_copy_pin、artifact_pins、authorization_decision_use_record、durability_observation、local_operator_authorization_evidence、owner_backup_build_input_manifest、owner_backup_key_custody_evidence、owner_trusted_backup_compiled_pin、owner_trusted_backup_logical_payload、owner_trusted_backup_wrapped_payload、pre_r1_key_upgrade_proof、protected_pre_r1_key_upgrade_journal、protected_result、trust_consumption_record）。
  - 追加合同禁止旧 alias authorization_evidence_byte_length：oracle 同样接受 27/45（14 类型），validator 45/45 拒绝。
  - 追加 C-05 明确禁止键 automatic_recovery：oracle 接受 26/45（13 类型），validator 45/45 拒绝。
  - 原因：oracle_record_ok_v043 只分派语义 branch，没有独立的 additionalProperties/禁键 gate；它的归约函数在 Proof/Journal 等类型上忽略额外键。177 个 shipped vectors 没有覆盖这些 generic closed-schema 负例，所以 167/167 agreement 断言仍能假绿。该问题不影响 validator/CLI（validator 先拦截 SCHEMA_INVALID），但直接否定“独立 oracle 与 closed schema 等价”及“schema/oracle negatives 已覆盖额外字段/旧 alias/C-05”的交付声明；独立 oracle 必须补闭集/禁键 gate 和负例后重跑。

## 4. 177 vectors / 633 assertions / commands

实际在 exact isolated clone 上运行（PYTHONDONTWRITEBYTECODE=1，TEST_ONLY synthetic）：

| 检查 | 实际结果 |
|---|---|
| validate_candidate.py --schema-check | rc=0；PASS，errors=[] |
| validate_candidate.py --matrix-check | rc=0；25/25 CLI record类型 PASS |
| vector_runner_v044.py --report QA-temp | rc=0；177/177 PASS，50 ACCEPT / 127 REJECT，633 assertions；QA rerun report 534,136 / c1792b86…44ef，与 committed vector-run-results-v0.4.4.json 字节完全一致 |
| unittest discover -s tests -p test_*.py -q | rc=0；Ran 119 tests，OK |
| check_coverage_v044.py | rc=0；matrix 25/25，9/9 audit consumers，direct audit_raw parse bypass=0，mandatory families 全含 ACCEPT/REJECT，128 rule symbols，633 assertions |
| resolve_crosswalk_v044.py | rc=0；45 resolutions / 8 gaps，1,749 refs，2,900 calls，dangling=0 |
| test_legacy_6dea.py | rc=0；32/13/11/6/24 |
| check_manifest_accounting_v044.py | rc=0；20 subject + 2 evidence，errors=[]，envelope self-pin match |
| check_noncanonical_audit_cli_v044.py | rc=0；9/9 paths，每项 rc=30，FAIL，exact code AUDIT_RAW_NOT_CANONICAL_V1 |
| check_clean_checkout_v044.py --commit 40e42ab9 | rc=0；core.autocrlf=true，87 subject paths + 9 original inputs，mismatches=0 |
| QA-owned regressions | qa.m7_v21.selftest rc=0，23/23；qa.m7_v21.r3_akey011_v04_selftest rc=0，18/18、211 assertions、10 groups |

- 独立解析 177 个 IDs 唯一，result IDs 与 vector IDs 集合完全一致；重建每个 row 的 pass 条件，结果与 runner 一致。Assertion 分布：primitive_check 10、validator_outcome 167、oracle_outcome 167、validator_oracle_agreement 167、validator_failure_code 122，共 633；所有 expected==actual 且 pass=true，声明数与实际数一致。Runner tamper self-test 3/3 检出输入/预期/断言篡改。
- 25/25 record types 均有至少一个通过 ACCEPT 和一个通过 REJECT，且 executed trace 含 validator/oracle 调用；128 个被调用 rule symbols 均可解析。这里的 agreement 仅覆盖 shipped corpus，不能覆盖第 3 节发现的外部 generic mutations。

## 5. 9 条 noncanonical audit raw negative

- 我独立从 vectors 的 context_exact_mutation 解码 9 段 raw；它们均为合法 UTF-8 JSON、结构对象可解析，但不是 canonical V1：raw 为 sorted/indent=2 的多行 JSON + LF，canonical 重编码不同。6 个 custody audit raw 为 3,317 bytes；retirement audit raw 1,139 bytes；recovery record/claim audit raw 1,133 bytes。
- 直连重建原 fixture 的 canonical control 均被 validator/oracle 接受；应用 exact mutation + 非 canonical raw 后，9/9 validator 明确返回 FAIL、code=AUDIT_RAW_NOT_CANONICAL_V1，oracle 9/9 返回 False；trace 均包含 validator.parse_canonical_audit_raw、oracle.parse_canonical_audit_raw、validator.previous_raw_canonical、oracle.previous_raw_canonical。CLI 9/9 均 rc=30、status=FAIL、相同精确 code，无 generic error 或后续成功动作。
- 结论：前轮 H-01 的九类 custody-audit raw noncanonical bypass 已被独立证实关闭；该项为 PASS。其向量为 V044-PINS-008、RECEIPT-008、MANIFEST-007、PROOF-008、JOURNAL-023、MIGRATION-007、RETIREMENT-008、RECOVERY-017、RECOVERY-018。

## 6. Crosswalk 与 legacy（QA-V044-HOLD-02 与其 NOTE）

- 45/45 resolution IDs 与 v0.4 matrix 的 45 个 IDs 完全一致、唯一；8/8 V03-GAP IDs 与 matrix gap_closures 一致；5/5 GAP-09 obligation IDs 与 matrix machine_delivery_obligation_ids 一致（Q-R3-TB-011-01/02/03、014-03、016-01）。53 行均含 ACCEPT 与 REJECT 引用；vector_families 与其引用 vectors 一致；1,749 个 refs 全部可解析且 pass，170 个唯一 vectors；109 个唯一 rule symbols 的 2,900 次 occurrence 全部出现在对应引用 vectors 的实际 rule_calls 中，无 dangling、无 invalid symbol、无重复/遗漏 ID。
- **但 53/53 行（45 resolution + 8 gap）的 schema path/JSON pointer 数量为 0**；每行只有 candidate_document_clauses、rule_symbols、vector_families、vector_refs、status，没有 schema $defs 路径或 property pointer。crosswalk.technical_input 仅绑定 v04-matrix.json（19,684/21c36ec6…），没有当前 schema 路径/hash。它满足 vector/rule trace，却不满足逐项映射到 schema path 的机器 crosswalk 要求；这是 MEDIUM HOLD。
- 另有 7 个 vectors 未被 crosswalk 引用：V044-BUILD-001…004 与 V044-DURABILITY-001…003；它们仍在 177/633 全套 suite 中有 ACCEPT/REJECT，本项作为覆盖说明记录。
- Legacy 6dea 独立重算：frozen contract_v2.json 862,490 / ae073fed16f7c9f7d1d259c452490113472317ada5fc5a72860aec2149b9b3bf；migration_backup_evidence 32 fields、legacy journal 13 phases、11 rollback steps、6 closed roles、24 raw roles 均等于 frozen Git blob。legacy-6dea-diff-v0.4.1.json 的 32 exact_fields（位置 1..32）、phases、rollback、roles、raw roles 与冻结对象逐项相等。
- 新 r3 migration_backup_evidence required=70：31 个与 frozen 同名保留（schema_version/contract_id 值更新，其余同角色），authorization_evidence_sha256 被 split 为 authorization_evidence_record_byte_length + authorization_evidence_record_sha256，旧名 authorization_evidence_sha256 与旧 alias authorization_evidence_byte_length 均不在新 schema；新增字段集合为 legacy 记录的 37 个新增 + 2 个 split 子字段，唯一定位。C-05 三个 boolean 键不在任何 schema object properties；owner_recovery_policy=OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1 在 7 个相关 closed record 中 required const。Authored consumption、rollback 不释放 consumption、armed write_dispatched=false、dispatched 保持 write_dispatched=true 且不动/不倒退等语义字符串与 frozen 规则一致，vectors 执行通过。
- NOTE：独立文件 legacy-6dea-diff-v0.4.1.json 仍标 candidate_id=ADBFLOW-…-v0.4.1，且不在 v0.4.4 manifest subject_artifacts/evidence_files 中；其中字段列表虽与当前 schema/6dea 独立核对一致，建议更新为 v0.4.4 名称并纳入新 envelope，或在当前机器 crosswalk 中直接承载其内容。

## 7. QA verdict、阻断与边界

独立 QA 意见为 **HOLD**，阻断/需返工项：

1. **QA-V044-HOLD-01 HIGH — oracle closed-schema/禁键 fail-open**：27/45 accepted records 在任意额外字段和旧 authorization_evidence_byte_length alias 下被 oracle 接受，26/45 在 C-05 禁键 automatic_recovery 下被接受；validator 全拒。需在 oracle 独立实现闭集/C-05/旧 alias 拒绝，增加 generic extra-field/C-05/old-alias 正反 vectors 并重跑全部 suite、coverage、crosswalk。
2. **QA-V044-HOLD-02 MEDIUM — machine crosswalk 缺 schema path/pointer**：45/45 resolutions 与 8/8 gaps 均无 schema path，technical_input 只含 v0.4 matrix；需补当前 schema $defs/约束 JSON pointer 绑定及 schema hash，并明确/更新 v0.4.1-labeled legacy artifact。
3. **QA-V044-HOLD-03 MEDIUM — git diff --check rc=2**：当前 contract 等 15 个文件存在 trailing whitespace/CRLF，需明确治理接受的字节保留例外并钉入新 manifest，或规范化为 LF 后产生新 exact commit/tree/envelope。

以下项目独立通过：exact tip/tree/branch/base ancestry、无 post-subject 未申报变更、55 protected equal、20+2 artifact accounting、9 original input bytes、90/90 blob-worktree equal、无 BOM、2020-12 schema closed/57 defs/25 types、25/25 matrix、177/177 vectors/633 assertions、9/9 noncanonical raw exact rejects、119/119 unittests、45/8/5 ID and trace resolution、legacy 32/13/11/6/24 与 crosswalk 字段语义。它们不足以覆盖上述 HOLD。

真实资源边界不变：TEST_ONLY structural/synthetic 只证明规则/字节一致性；真实 ECDSA/CNG/TPM/provider custody、RSA-OAEP/AES-GCM、Windows ACL/reparse/ADS、durability/fsync/物理卷独立性、Owner 离线仪式、production enroll/runtime、A74/B/C/fault/seam、device/product/release/H0/G1/G2/certification/API37 全部 NOT_RUN/UNVERIFIED。R3 v0.4/候选仍未冻结、非 norm、未授权 runtime；无 new tag/freeze，formal qa signoff PENDING_NOT_SIGNED。Owner Item256 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION 不变；A74 0 executed/0 PASS/0 FAIL/74 NOT_RUN/0 BLOCKED，B14 deferred 无 seams，C5 blocked，共 19 未测；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；cfc 不继承。

QA-only 证据：

- qa/m7_v21/item276_r3_v044_candidate_audit.py — 47,238 bytes / SHA-256 1320037507043ed8b717722ddbd5b791a4f2b30a243083f2416c0c1d00b07097；实际执行 rc=0。
- docs/qa/m7-v21/evidence/item276-r3-akey011-v044-independent-audit.json — 124,079 bytes / SHA-256 c737f37499c5df36ca3eb23b5fe22e245bbc72f73fe20834f9f590be3505e0b2。
- qa/m7_v21/item276_r3_v044_feedback.json — 32,991 bytes / SHA-256 d60c8b9ce612b80a3f9bfcf99a7639fd1f2e1dbb5ad1352b9f58e77f406b7380；逐条列 45 resolutions/8 gaps/5 obligations 的 QA 状态，不覆盖 candidate 文件。
- 状态 qa/m7_v21/item276_status.json；未改 candidate/runtime/冻结6dea/tag/旧草案/旧证据；未写 adapter、未运行 runtime/A74/B/C/seams、未 production enroll、未使用真实密钥/资源、未 push。
