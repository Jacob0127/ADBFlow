# Item262 — R3 A-KEY-011 Trusted Backup 草案 v0.2 独立 QA 复核

日期：2026-12-30。结论：**QA_HOLD；反馈和 TEST_ONLY vectors 已交付；v0.2 未 ratify、未冻结、不是 norm、未实现，不授权 runtime。**

## 1. 输入身份与 HOLD

- 主草案 51,128 bytes，SHA-256 1d930adfa3fabc9508d0179075b5b82fc3b2e35b4468b655077925289606ee7d，bytes/SHA 匹配；状态为 DRAFT_FOR_GOVERNANCE_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY。
- 45-ID resolution matrix SHA-256 60d9e47b84bc234657251fee38c097ad606eb0a59c9b5f6353b4f7f8bfbd3b18 匹配，但实际 10,317 bytes，任务给定/发布值 10,315 bytes。任务要求 bytes/SHA/内容不符即 HOLD，故保持 QA HOLD；SHA 匹配不能覆盖 bytes 不符。
- Owner custody brief 3,763 bytes，SHA-256 2939e558087fe6df31c9ebd5956d3c92911ae3e591e1308543f92a4ed25f8a1c，匹配。
- Item263 e2690 的后续政策输入独立记录为 OWNER_SELECTED_A_ITEM263_E2690：C-01…C-05 全部选推荐 A。它不是 v0.2 已纳入条款；v0.2 §7 仍写 OPEN_OWNER_DECISION/推荐或替代。该选择只用于 v0.3 收敛与 TEST_ONLY synthetic policy assumptions，不启用真实 P1、CNG、Owner key、受保护目录、副本、销毁或恢复。
- 权威冻结仍为 commit 6dea75f225b86252130b02be914828727a85187a / tree 51632f327fa57d524b8c77ea8644e310954906c1 / tag object 35c0b5b3387232746beeb76cb205cac3ca1d7cda。只读 git show 看到 contract_v2.schema.json blob d6339e03b3790f1d02fcebb362e4fd15ec14244a；未改冻结对象、architecture 输入、runtime/candidate、v0.1 oracle/evidence 或旧报告。

## 2. 实际执行的检查

本轮只读取精确 Git 对象、外部 authority 输入和 QA 自有文件，并运行 QA-only stdlib oracle/vectors。未导入或运行 runtime，未写 adapter，未 production enroll，未创建/使用真实 Owner key、QA SID、备份目录或 registry，未执行 A74/B/C/seams。

实际命令：

    python -B -m py_compile qa/m7_v21/r3_akey011_v02_oracle.py qa/m7_v21/r3_akey011_v02_selftest.py qa/m7_v21/r3_akey011_v02_feedback.py
    python -B -m qa.m7_v21.r3_akey011_v02_selftest --output docs/qa/m7-v21/evidence/item262-r3-akey011-v02-vectors.json
    python -B -m qa.m7_v21.r3_akey011_v02_feedback

实测 selftest rc=0：11/11 vectors PASS，164 assertions，10/10 groups 有覆盖；evidence JSON SHA-256 d9bae4825d610441cf569bf463d486e9ad69112106e526adf52e9d92b4007bac（10,922 bytes）。这里的 PASS 仅是 TEST_ONLY schema/rule/synthetic-signature parity，不是 ECDSA/CNG/ACL/custody/durability/runtime/A74 PASS。

实际读取/解析范围：主草案逐字节哈希并审核 closed fields、公式、枚举、transition/crosswalk、签名域、cutoff、Owner C 表和状态；resolution matrix 核对 45 个唯一 ID 与 38/2/5 声称计数并逐条重判；Owner brief 核对 SHA/bytes 与 C-01…05 A/B 风险；frozen 6dea schema 用只读 git show 比较 migration_backup_evidence.required 32 字段、historical authorization_evidence_sha256 别名、13 migration phases、11 rollback steps、6 rollback roles 和 24 raw-output roles。独立期望表与冻结 Git 对象一致。

## 3. 10 组 vectors 与真实 rc

| Vector | Group | R3-TB clauses | 实际检查 | 结果 |
|---|---:|---|---|---|
| V02-QA-001 | 1 | 003/004/005 | PRE_R1 P1 manifest/payload/receipt/audit/pin；raw 含唯一 signature、签名 core 不含 signature；无 manifest_digest_input；raw K 不进 manifest；self-hash/空签/payload 交叉分支拒 | PASS |
| V02-QA-002 | 1 | 003/004/011 | LEGACY P0 bundle；stored=logical；PRE_R1 key payload 与 LEGACY raw payload 互斥；cross-purpose 拒 | PASS |
| V02-QA-003 | 2 | 001/005/010 | Owner actor/anchor/source/registry binding 公式；P-256 公钥 membership 形状；role swap、重复 active source、零 key、窗口外拒；proof 无签名 | PASS |
| V02-QA-004 | 3 | 001/002/007/008 | Owner-only mode；非 canonical UTC/zero-skew 拒；writer/upgrade closed request、确认串缺失、caller raw_k/路径/预期 digest 字段拒 | PASS |
| V02-QA-005 | 4 | 002/004/013 | receipt/audit raw pins、签名核心；reopen/durability schema；证明 false fsync/flush 仍能被 rule model 闭合的语义缺口；loose role regex 可收 malformed UUID | PASS |
| V02-QA-006 | 5 | 006/013 | 外置 pin_sha256；P0/P1 条件字段；build identity 排除 generated pin/RECORD；pin core 额外 caller/self-hash/purpose subset/build identity 错配拒 | PASS |
| V02-QA-007 | 6 | 005/009/010/014 | auth raw SHA 与 decision token 拆分；proof 禁 optional signature；full proof/raw pins；consumption path/create/exact replay/cross-journal 拒/rollback release 拒 | PASS |
| V02-QA-008 | 7 | 008/009/010/012 | pre-r1 11 phases/4 rollback steps/4 roles；仅 authored 后且 verifier/temp absent 可 rollback；committed/terminal 与 pre-authored 拒；closed protected results、K 不改 | PASS |
| V02-QA-009 | 8 | 011/014 | 只读 6dea schema 对照 32 字段/13 phases/11 rollback steps/6 roles/24 raw roles；E-02 alias 拆分；cross-purpose consumption 拒；armed/dispatched/terminal 文字核对 | PASS |
| V02-QA-010 | 9 | 001/003/006/008/012/013/014 | caller injection/leak boundary；Owner Item263 e2690 A policy input；non-norm/no runtime boundary | PASS |
| V02-QA-011 | 10 | 015/016 | 45-ID metadata/HOLD；Item256 19 未测与总 93 计数；6dea commit/tree unchanged回归边界；coverage meta-check | PASS |

真实 ECDSA-P256 DER/CNG possession、Windows ACL/ADS/junction/hardlink/TOCTOU、Owner backup source/custody、>=2 副本、offline destruction/recovery、fsync/directory flush/断电/ENOSPC/storage reorder、runtime loader/writer/proof/journal/ledger、A74/A-KEY-011：**NOT_RUN/UNVERIFIED**。TEST_ONLY Owner signature 是显式 HMAC parity，仅验证域与 core 拼接，不冒充生产 P-256 实现。

## 4. 45 个 ambiguity ID 的独立处置

矩阵声称 38 RESOLVED_IN_DRAFT_V0.2 / 2 CONDITIONAL_SCHEMA_OWNER_CHOICE_OPEN / 5 OPEN_OWNER_DECISION。QA 不直接继承 resolved 标签：独立核对后为 **28 条规则正文已确认、11 条仍有精确 residual gap、6 条为 Owner 后续选 A 但 v0.2 未纳入**。逐条 original issue/recommendation、matrix resolution、QA evidence 和 gap 在 machine JSON resolution_feedback_45 中；下表给出完整 ID 映射。

| R3-TB clause | QA 已确认的 IDs | Residual gap IDs | Owner A post-draft / v0.2 未纳入 IDs |
|---|---|---|---|
| 001 | 001-01, 001-02 | — | — |
| 002 | 002-01, 002-02（真实独立源 execution NOT_RUN） | — | — |
| 003 | 003-01, 003-02 | 003-03 purpose 枚举，003-04 role regex | — |
| 004 | — | 004-02 role regex，004-03 durability false | 004-01 P1/C-02 |
| 005 | 005-01, 005-03 | — | 005-02 C-04 |
| 006 | 公式主体已写，但 boundary 未全闭 | 006-01 build exclusion/build-input schema，006-02 build/medium token，006-03 purpose/P1 | — |
| 007 | 007-02, 007-03 | 007-01 purpose 枚举 | — |
| 008 | 008-01, 008-02, 008-03 | — | — |
| 009 | 009-01, 009-03 | 009-02 journal closed field shorthand | — |
| 010 | 010-01 | 010-02 decision token/field table，010-03 planned/authored field shorthand | — |
| 011 | 011-01, 011-02, 011-03；冻结对象实测一致，machine candidate/diff 仍是后续 obligation | — | — |
| 012 | 012-01, 012-02, 012-03 | — | — |
| 013 | — | 013-01 另含固定 medium token 缺口 | 013-01…04 全部 Owner A 未纳入 |
| 014 | 014-01, 014-02；014-03 的 E-04 candidate obligation 已明确 | — | — |
| 015 | 015-01, 015-02 | — | — |
| 016 | 016-01 的 QA review request 已履行；没有形成 revision approval | — | — |

上表所有 ID 均由前缀 R3-TB 唯一化；machine JSON 的 45 行有完整 clause、original issue、matrix resolution、QA disposition/evidence/gap。QA disposition 明细统计：28 CONFIRMED_IN_V0_2_RULE_TEXT；11 条 residual gap 分布见下节；6 条 Owner A post-draft 为 004-01、005-02、013-01…04。

## 5. 精确剩余缺口

**V02-HOLD-01（QA_HOLD）**：resolution matrix 10,317 vs 10,315 bytes。修正声明或换 exact-byte 输入后才能讨论 ratify。

**V02-GAP-01（HIGH）— backup_purpose 跨 schema 不一致**。manifest/receipt 的 backup_purpose 用 PRE_R1_KEY_UPGRADE；pin allowed_purposes、writer、proof、journal 用 PRE_R1_KEY_WITHOUT_VERIFIER。v0.3 必须定一个 canonical purpose enum 并显式映射 subject_kind/operation；不能靠场景猜 token。

**V02-GAP-02（MEDIUM）— role regex 过宽**。strategy grammar r3backup:[0-9a-f-]{36}:role 可收 misplaced hyphen，与 lowercase UUIDv4 prose 冲突。应冻结前缀+严格 UUIDv4+role 四分支与 malformed-token negative。

**V02-GAP-03（HIGH）— build identity 边界与 build_input_manifest_sha256 未机器化**。未指定 generated pin module 的 exact package-relative path/name、dist-info/RECORD 的 dist 名称归一化、inventory 排序/路径编码和 build_input_manifest closed schema/公式。当前能证明 exclude-self 思路，不能独立复现最终 build。

**V02-GAP-04（HIGH）— P1/C-02 尚未正式纳入**。Owner 后在 e2690 选 A（P1 用 Owner 非导出 Windows/CNG key 加密封装），但 v0.2 仍 OPEN；缺唯一获批 profile/version/algorithm、CNG key attributes/non-exportability、authenticated envelope/wrapped bytes、profile 枚举与降级拒规则。当前 TEST_ONLY wrapper 绝不可叫 production P1。

**V02-GAP-05（MEDIUM）— durability false 语义未闭**。receipt 的 payload_file_fsync_observed/directory_metadata_flush_observed 是 boolean，没有定义 false 是否允许成功 receipt、哪些 profile 要求 true、何时返回 BACKUP_VERIFICATION_FAILED/INTERNAL_ERROR。规则模型可在重新签名合成 receipt 后接受 false；v0.3 必须冻结组合/结果映射，真实 flush/介质证据另测。

**V02-GAP-06（HIGH）— closed journal/proof 表仍有 slash shorthand 和未定 identifier**。如 owner_source_anchor_id/binding、registry id/byte_length/sha、planned/authored consumption 字段，以及 audit_ledger_role、authority_epoch_state/pin、backup_policy_id/version 的 enum/const/grammar。应发布 exact field/type/nullability/previous-pin 表。

**V02-GAP-07（HIGH）— authorization_decision_token 公式不完整**。称 Owner decision record/business nonce 的 SHA256，却未给上游 Owner decision record 的 schema、domain separation/canonical bytes/nonce 唯一性和 ref-token grammar。v0.3 应给一公式+跨文档唯一性/重放负例，永不接 caller authority。

**V02-GAP-08（MEDIUM）— volume_or_medium_token 与 C-01 A 映射未定**。token 仅称 stable/non-secret，缺 length/charset/encoding/profile 映射。v0.3 应结合 Owner 专用受保护固定本地目录、runtime只读冻结 token grammar；token 本身不证明 real ACL/reparse/handle。

**V02-GAP-09（CANDIDATE OBLIGATION，不是 prose 32-field mismatch）**。QA 已确认 v0.2 32-field crosswalk 与 6dea 一致：历史索引 11 的 authorization_evidence_sha256 改为 authorization_evidence_record_sha256，另 31 字段保留，r3 additions 无旧 alias；13 phases/11 rollback steps/6 roles/24 raw roles也匹配冻结 Git 对象。真正 machine schema/diff/validator/legacy regression 尚未产生，由后续 controlled contract candidate 交付并由 QA 重跑。

**V02-GAP-10（POLICY INPUT）— Owner A 五组参数未进 v0.2 schema**。C-01 的 read-only角色/fixed-root policy；C-03 >=2 independent copies、retention/rotation/new fact、offline audited destruction；C-04 独立 Owner admin key/identity 的 public membership 与 non-exportability/custody separation；C-05 offline recovery ceremony/approval/audit/new fact/reauthorization/no auto rebuild/no consumption release。v0.2 durable_copy_generation>=1 与单个 Owner SID/source key 不能表达这些选择。

## 6. C-01…C-05：v0.2、Owner 后续选择与风险

| Choice | v0.2 状态 | Owner Item263 e2690 政策输入 A | v0.3 必须冻结/QA 建议 |
|---|---|---|---|
| C-01 | OPEN，§7 A/B 推荐 | Owner 专用受保护固定本地备份目录，runtime只读 | exact protected root/token/read-only role；拒 caller/env/path/junction/link/ADS/weak ACL；真实 Windows 资源 NOT_RUN |
| C-02 | OPEN/CONDITIONAL；仅 TEST_ONLY wrapper | Owner 非导出 Windows/CNG key 加密封装备份 payload | 唯一 P1 profile/version/algorithm、CNG key backing/attributes、authenticated wrapped envelope；禁 P1→P0 静默降级；真实 CNG NOT_RUN |
| C-03 | OPEN；schema 仅 generation>=1 | >=2 独立持久副本；轮换生成新 backup_fact_id；不覆盖旧 fact/audit；Owner审计销毁 | closed copy count/roles/independence、retention/retire/rotation、offline destruction audit；单副本不得伪装达标 |
| C-04 | OPEN | 专用非导出 Owner source CNG ECDSA-P256 + 独立 admin key/identity；runtime 只持 public membership | 两角色/keys/identities public membership、custody/non-exportability attests、分离负例；不能同 SID/key 自证 |
| C-05 | OPEN；仅默认 no auto rebuild/no release | fail-closed offline Owner recovery；新 fact 重新授权；不自动重建旧 proof；不释放 consumption | 冻结 recovery ceremony/approver/audit/re-auth schema；拒旧 journal 接管、source 热替换、proof 复制、consumption 释放 |

建议 Architecture v0.3 先关闭 HOLD 与 V02-GAP-01…08，再把 Item263 e2690 全部 A 正式纳入 v0.3 policy text/schema。QA 可扩展 TEST_ONLY vectors为这些 policy fixtures，但真实 Owner 资源、CNG/ACL/custody/复制/销毁/恢复仍只能 NOT_RUN/UNVERIFIED，不能变成实现或产品 PASS。

## 7. Item256 边界与当前计数

Owner Item256 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION 不变：无专用 QA Windows SID、非导出 CNG key、管理 key 或受控 registry 资源；QA 不再向 Owner 索要或等待，不 production enroll、不伪造 actor/READY_BOUND/seams。

- A74：PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0，executed=0，validation=NOT_RUN_UNVERIFIED；依赖 task-bound QA actor 的最终 A74 全部未测试。
- B14：DEFERRED_BY_OWNER/NOT_RUN，模拟批准撤回、无 seams、executed=0。
- C5：5 项 UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED；非 A 未测合计 19。
- 总计 93：PASS 0 / FAIL 0 / NOT_RUN 88 / BLOCKED 5；formal independent_qa_signoff=PENDING_NOT_SIGNED。
- 无 READY_BOUND/A74/runtime/full/93/H0/product/release/认证/API37/device PASS；不继承 cfc；本轮 synthetic/local parity 未改变以上计数。

## 8. 交付物

- QA 规则 oracle：qa/m7_v21/r3_akey011_v02_oracle.py（99,290 bytes，SHA-256 da3dec190d7033bbd9f1e76233006eaee97679e82e5351283299d835c458124a）。
- Selftest：qa/m7_v21/r3_akey011_v02_selftest.py（34,856 bytes，SHA-256 50de24eeb67b345ef77d87d3263ada1884066f07726f3a7cef320a9684fadce0）；实际 rc=0，11/11 PASS，164 assertions。
- Evidence：docs/qa/m7-v21/evidence/item262-r3-akey011-v02-vectors.json（10,922 bytes，SHA-256 d9bae4825d610441cf569bf463d486e9ad69112106e526adf52e9d92b4007bac）。
- Machine feedback：qa/m7_v21/item262_v02_feedback.json（154,044 bytes，SHA-256 51f20803f51566c9870a80d03c81d49011e91777895422aee58856ad6e9d9dd7）；含 45 行逐 ID 反馈、16 clauses、11 个 gap/HOLD 记录和 C-01…05 建议。
- 状态：qa/m7_v21/item262_status.json；计划/矩阵/README/Item258 引用同步登记。旧 v0.1 oracle/feedback/evidence 原字节保留。

最终收敛顺序：修正输入 bytes metadata → Architecture v0.3 关闭精确 gaps 并正式纳入 Owner A → contract worker 在独立受控分支出 machine schema/diff/validator/regression → QA 独立复跑 → 治理冻结后才授权 runtime 实现。当前任何 v0.2/v0.3 字段都不能由 runtime 自创、实现或声张 PASS。
