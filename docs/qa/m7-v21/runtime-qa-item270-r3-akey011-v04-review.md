# Item270 — R3 A-KEY-011 Trusted Backup 草案 v0.4 独立 QA 复审

日期：2026-12-30。结论：**v0.4 corrected tuple 的 exact bytes/SHA 与 revision-2 manifest 绑定一致，无输入 HOLD；V03-GAP-01…08 及 v0.3 的 14 个 QA 残余 IDs 已在 v0.4 文本中闭合，独立 TEST_ONLY rule/synthetic vectors 18/18 PASS、211 assertions、rc=0，未发现新的 v0.4 文本/schema 残余。Architecture 可以据此进入受控 contract 候选起草；v0.4 本身仍是 DRAFT、未冻结、非 norm、未实现、未授权 runtime/A74/READY/产品 PASS。**

## 1. Exact 输入、元数据更正与 manifest 绑定

QA 直接重算实际文件，不采信邮件或矩阵自述：

| 当前有效输入 | Bytes | SHA-256 |
|---|---:|---|
| v0.4 主草案 | 34,612 | 67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5 |
| 最终 45-ID matrix | 19,684 | 21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17 |
| 更正后 QA cover | 5,542 | 6a6fab3c09aa9fb8161223a7a8ef00d4dd66a5528b32e179b2d5d01f6e82dde0 |
| 元数据更正说明 | 2,635 | 81f523d4f8b8554c318d37405e551981196ab8dac5a8c1384b7df81ff060f82d |
| revision-2 manifest | 5,866 | 29710ab8e27fcc86074c7dd9cebd0b992769338c29732ab3d3e1668316421418 |

- Manifest revision=2 的 artifacts 四行逐项等于实际 path/bytes/SHA；authority_inputs 的 v0.3 draft、QA v0.3 report/feedback/vectors/oracle、Owner Item263 也全部重算一致。
- 历史元数据差异已闭合：架构首封曾写矩阵摘要 37b1f8e8…，这是旧构建封皮 stale inline SHA；作废封皮原样保留 4,910 bytes / SHA-256 302fe0aadde49f9ab2cdcfa5f5b62b14c8c81be7c5687b064550efc9763e44e9；初始 manifest 4,562 / 80204a63c65b5e6752a2682d625843fc2ae25797ce9d6ae3c80f617378ac4e6e 仅审计。当前 matrix 实际为 19,684 / 21c36ec6…da17，当前 manifest 只有效绑定 corrected cover + correction note + 最终矩阵，旧封皮/旧 manifest 组合不是 QA 输入，因此无当前元数据 HOLD。
- 主草案状态：DRAFT_V0_4_FINAL_TECHNICAL_TEXT_FOR_QA_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY；manifest 非 norm、不授权 runtime。

## 2. 独立 TEST_ONLY oracle/vectors

新增 qa/m7_v21/r3_akey011_v04_oracle.py、r3_akey011_v04_selftest.py、r3_akey011_v04_feedback.py。纯 stdlib；仅规则/结构 DER/base64url/闭集与合成签名 parity，不导入 runtime，不用真实 CNG/TPM/RSA/AES/ECDSA 私钥、Owner/QA SID，不 production enroll，不运行 A74/B14/C5。

实际命令：

    python -B -m py_compile qa/m7_v21/r3_akey011_v04_oracle.py qa/m7_v21/r3_akey011_v04_selftest.py qa/m7_v21/r3_akey011_v04_feedback.py
    python -B -m qa.m7_v21.r3_akey011_v04_selftest --output docs/qa/m7-v21/evidence/item270-r3-akey011-v04-vectors.json
    python -B -m qa.m7_v21.r3_akey011_v04_feedback

实测 **18/18 PASS、211 assertions、10/10 groups、rc=0**。Evidence：docs/qa/m7-v21/evidence/item270-r3-akey011-v04-vectors.json，14,313 bytes，SHA-256 c7af1525596549ff2f3be05e202e1ce766dfa6be80c27c80bb0b7af619405508。这里的 PASS 只证明 QA 规则模型与草案文本/合成 fixtures 一致。

## 3. V03-GAP-01…08 逐项处置

| v0.3 residual | v0.4 独立结果 | 实测证据/负例 |
|---|---|---|
| V03-GAP-01 allowed_purposes 顺序矛盾 | **CLOSED_IN_V0_4_TEXT** | 唯一 pin 顺序为 [LEGACY_90C_MIGRATION, PRE_R1_KEY_UPGRADE]，确为 UTF-8 升序；反序、重复、缺项、异 token 拒；purpose/subject/operation 映射保持。 |
| V03-GAP-02 audit_entry_id/r3audit path | **CLOSED_IN_V0_4_TEXT** | audit_entry_id、BACKUP_CREATED/RETIREMENT_RECORDED/RECOVERY_RECORDED 三分支、连续 previous ref/raw SHA/signature、固定 audit-ledger/<id>.json 及 backup copy path/pins 均明确；缺字段/断链/错域/跨分支负例通过。 |
| V03-GAP-03 ciphertext typed/length | **CLOSED_IN_V0_4_TEXT** | T_B64URL_BYTES 要求 ASCII base64url、无 padding、严格 round-trip 拒 non-zero tail bits；ciphertext decoded len=positive logical len；tag 独立 16B；padding/非法字符/截断/长度差一/尾位负例通过。 |
| V03-GAP-04 registry role/custody | **CLOSED_IN_V0_4_TEXT** | ISSUER/BACKUP_SOURCE/OWNER_ADMIN/WRAP_KEY 逐角色 closed field/null 规则；P-256/RSA3072 SPKI DER、key id=SHA256(SPKI)、key_usage/profile/private flags；custody-evidence/<id>.json 与 custody-attestation/<id>.bin 固定 locator/raw pins/loader contract。错角色、缺字段、pin/locator mismatch 拒；真实 CNG/custody NOT_RUN。 |
| V03-GAP-05 artifact_pins/auth name | **CLOSED_IN_V0_4_TEXT** | artifact_copy_pin/artifact_pins 为完整 closed objects；旧 audit_entry_ref_token 禁用，copy/custody audit refs 分离；唯一 authorization_evidence_record_byte_length，旧 authorization_evidence_byte_length 在新 r3 记录禁用；subset/extra/dual-name 负例拒。 |
| V03-GAP-06 ledgers/signature encoding | **CLOSED_IN_V0_4_TEXT** | T_SIG_DER_B64URL 规范 DER ECDSA-Sig-Value r/s、无 padding/尾随/P1363/非规范 INTEGER；Owner nonce ledger 完整记录/固定目录/sequence/prev/exclusive create/fsync/reopen/signature；state use 为完整 authorization_decision_use_record；replay/sequence 断/epoch 错/raw/signature 负例通过。 |
| V03-GAP-07 T_RELROOT/C05 flags | **CLOSED_IN_V0_4_TEXT** | T_RELROOT ASCII 分段 regex、尾点禁止、Windows 保留名 case-insensitive regex；三个 C-05 boolean 禁作 JSON keys；仅 owner_recovery_policy 在指定六类记录 required const；保留名/尾点/非 ASCII/boolean-key 负例拒。 |
| V03-GAP-08 lineage/retirement/recovery authority | **CLOSED_IN_V0_4_TEXT** | signed lineage entry 的 manifest-free previous-fact/manifest 链、连续 generation、authoritative max；proof/journal 外部 pin lineage；retirement action→confirmation、fixed path/token/DER domain；recovery nonce fingerprint/claim ledger/fixed path/exclusive replay/record domain/audit pins；fork/gap/old-fact paper/replay/wrong-domain 负例通过。 |

QA 独立判定：v0.3 的 26 个已确认 IDs 在 v0.4 覆盖规则下保持可确认；v0.4 处理了 14 个残余 IDs：Q-R3-TB-003-03、006-03、003-04、004-02、007-03、004-01、005-01、005-02、013-04、009-02、009-03、010-02、013-01、013-03；5 个 IDs 011-01、011-02、011-03、014-03、016-01 仍为 GAP-09 机器交付义务。v0.4 剩余 exact residual IDs：**0**。

## 4. GAP-09、Owner 与真实未验边界

- GAP-09 仍是 **OPEN_CONTROLLED_CANDIDATE_MACHINE_OBLIGATION**：v0.4 未交付完整 machine JSON Schema、validator、独立 oracle、45-ID/8-GAP crosswalk、frozen-6dea 32-field/13-phase/11-rollback-step/6-role/24-raw-role 机器 diff/回归；这些须由 contract worker 在新的受控 branch/commit 交付，再由 QA/Architecture 对 exact candidate 独立复核并另行 freeze 后才可授权 runtime 实现。
- Owner Item263 C-01…C-05 全 A 已作为 v0.4 草案规则纳入：固定只读根、唯一 P1 封装、>=2 独立持久副本/轮换新 fact/offline audit retention/destruction、admin/source/wrap 三角色独立非导出 key 与 public-only runtime、offline fail-closed new-fact recovery。它们仍只是规则；真实 Owner CNG/TPM/RSA/AES key、固定根 ACL、副本/介质、销毁与恢复资源不存在，全部 NOT_RUN/UNVERIFIED。
- Owner Item256 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION 不变：无专用 QA SID/非导出 CNG key/管理 key/registry 资源；不 production enroll，不伪造 actor/READY_BOUND；A74 0 executed / 0 PASS / 74 NOT_RUN / 0 BLOCKED / UNVERIFIED。
- B14 DEFERRED_BY_OWNER/NOT_RUN、模拟批准撤回、无 seams；C5 UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED；非 A 未测 19；总 93 PASS 0 / NOT_RUN 88 / BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED。
- 无 READY_BOUND/A74/runtime/full/H0/product/release/认证/API37/device PASS；cfc 不继承；冻结 6dea/tag、runtime/candidate、v0.2/v0.3 证据和 Architecture v0.4 文件未改；未写 adapter、未运行 runtime、未 push。

## 5. 交付物与收敛意见

- Oracle：qa/m7_v21/r3_akey011_v04_oracle.py，50,215 bytes，SHA-256 9af0c6c520c166e577580d179f91fd2bf5a73ea15fb970de9ba1bf479594933e。
- Vectors：qa/m7_v21/r3_akey011_v04_selftest.py，35,413 bytes，SHA-256 8cdb925d8b31bc43b0ce844f7328930871cd2a6f210de4ce591ce63c7c77971f；实际 18/18 PASS、211 assertions、rc=0。
- Evidence：docs/qa/m7-v21/evidence/item270-r3-akey011-v04-vectors.json，14,313 bytes，SHA-256 c7af1525596549ff2f3be05e202e1ce766dfa6be80c27c80bb0b7af619405508。
- Machine feedback：qa/m7_v21/item270_v04_feedback.json，64,130 bytes，SHA-256 a9384bbe82566b3c719ac41737f3c79def69317d44fc1b559aa5522a142d29df；逐 45 IDs、16 clauses、8 gaps、metadata history、Owner 与未验边界。
- 状态：qa/m7_v21/item270_status.json。QA 收敛意见：**可供 Architecture 进入受控 contract candidate 起草**，但 GAP-09 机器交付与 exact candidate 的 QA/Architecture 复核/freeze 仍必须完成；v0.4 文本复审不 ratify norm、不冻结、不授权实现/runtime。
