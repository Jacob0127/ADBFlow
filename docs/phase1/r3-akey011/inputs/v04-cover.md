# A-KEY-011 Trusted Backup 草案 v0.4：V03-GAP-01…08 收敛与 QA 复审请求

日期：2026-12-30。状态：**DRAFT_V0_4_FINAL_TECHNICAL_TEXT_FOR_QA_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY**。v0.3 与旧草案、冻结 6dea/tag、runtime 候选、QA 分支不改；不授权 norm、实现、production enroll、READY 或任何 A74/产品/release/H0/G1/G2/认证/API37/真机 PASS。

**2026-12-30 元数据更正（优先于首封）：** 初始封皮（4,910 bytes，SHA-256 302fe0aadde49f9ab2cdcfa5f5b62b14c8c81be7c5687b064550efc9763e44e9，已保存为 reports/adbflow-v22-r3-v0.4-qa-review-cover.superseded-302fe0.md）在正文误写了矩阵旧摘要 37b1f8e8…。该封皮作为历史输入保留，但其中矩阵摘要不再有效；实际矩阵始终是 19,684 bytes、SHA-256 21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17。主草案 34,612 bytes、SHA-256 67d3bc03…ab2d5 未变。本更正封皮及更正后的 manifest 取代初始封皮/初始 manifest 作为后续 QA 输入。

## 发布对象

- v0.4 主草案：C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.4.md，34,612 bytes，SHA-256 67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5。
- v0.4 45-ID 矩阵：C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-ambiguity-resolution-v0.4.json，19,684 bytes，SHA-256 21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17。
- 本封皮：C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-v0.4-qa-review-cover.md；实际 bytes/SHA 与绑定见 v0.4 manifest。

## QA v0.3 输入

- 报告 runtime-qa-item267-r3-akey011-v03-review.md：11,999 bytes，SHA-256 ee91f0766f6ac0773362cd716697a4740a47e91bf8ff1cb39545493e0c14e49d。
- 机器反馈 item267_v03_feedback.json：75,893 bytes，SHA-256 7ed41cb5bdb91497867e790b9585155287a8be1fd8dc61cac67f005f00d92ce3。
- TEST_ONLY vectors：22,259 bytes，SHA-256 2b7c9d27b80f95528555aac184ecf9ff0e66526802f9c2c59b72dbfb88266e23；oracle SHA-256 eca6972a2f1eb56bc40846904a528272d0287c17c9d9f227379b5e7b1e9b6fc5。
- QA 对 v0.3 的分类为 26 个规则文本确认、14 个残余 ID、5 个机器交付义务 ID；v0.4 矩阵保留该分类，不把自述当作 QA 已确认。18/18、284 assertions 仅是规则 parity，真实 CNG/RSA/AES/provider custody/ACL/durability/介质/runtime/A74 仍 NOT_RUN/UNVERIFIED。

## V03-GAP-01…08 在 v0.4 的关闭方式

1. **GAP-01**：allowed_purposes 已选真正 UTF-8 升序 [LEGACY_90C_MIGRATION, PRE_R1_KEY_UPGRADE]；pin schema/vectors 必须按此顺序。
2. **GAP-02**：新增 audit_entry_id、audit_action 三分支、连续链与管理员签名域；r3audit 固定解析到 Owner 根 audit-ledger/<id>.json，BACKUP_CREATED 副本路径、manifest/copy/proof/retirement/recovery pins 均已冻结。
3. **GAP-03**：新增 T_B64URL_BYTES canonical round-trip 规则；ciphertext_b64url 解码长度必须等于 logical_payload_byte_length，tag 单独 16 bytes。
4. **GAP-04**：发布 ISSUER/BACKUP_SOURCE/OWNER_ADMIN/WRAP_KEY 逐角色 closed 表、精确 key_id/SPKI/key_usage/key_protection_profile 值及 null 规则；custody evidence 固定存于 trust config 根的 custody-evidence/<id>.json 与 custody-attestation/<id>.bin，并给 loader 读取/pin/角色核对合同。
5. **GAP-05**：冻结 artifact_copy_pin 与 artifact_pins closed shape，明确审计副本/canonical ledger 两个 ref、lineage pins、wrap profile/key、owner admin/registry signature；统一唯一 auth 长度字段 authorization_evidence_record_byte_length，旧 authorization_evidence_byte_length 只作历史 crosswalk。
6. **GAP-06**：Owner nonce ledger 改为完整 closed record、固定目录/文件名、连续 sequence/prev、exclusive create/fsync/reopen/签名；state use ledger 改为完整 authorization_decision_use_record；新增统一 T_SIG_DER_B64URL 并应用到所有 ECDSA 签名字段。
7. **GAP-07**：T_RELROOT 给出精确段 regex、尾点禁止和 Windows 保留名大小写不敏感 regex；C-05 三 boolean 禁止作为 JSON 键，唯一序列化字段 owner_recovery_policy 的出现位置逐记录冻结且恒派生 false。
8. **GAP-08**：lineage entry 以 manifest-free 的签名链/连续 generation/previous-fact + manifest pin 确定权威最大值，proof/journal 再 pin lineage entry；retirement 给 action→confirmation 一一映射与签名域；recovery 增加 nonce fingerprint、固定 claim ledger、exclusive create/reopen/replay guard 以及 recovery record 签名域/审计 pin。

## 请 QA 独立复审

请核对 exact v0.4 bytes/SHA，逐项验证 8 组闭环及 14 个残余 ID，重点用 TEST_ONLY synthetic fixtures 测：UTF-8 purpose 顺序；audit_entry_id/固定路径/链与 pin；ciphertext padding/round-trip/长度；逐角色 registry key/custody locator；artifact_pins/旧 auth 字段禁用；nonce/use ledger 重放与统一 DER 编码；reserved-name regex；lineage max/rotation/retirement/recovery 非重放和签名域。不要改变真实资源、runtime/A74 或冻结对象。

GAP-09 的 5 个机器交付义务仍 OPEN，包括完整 machine schemas、validator/oracle、32-field/13-phase/11-step/6-role/24-raw-role crosswalk 与 frozen 6dea legacy regression；必须由 contract worker 在新的受控分支/commit 交付并由 QA/Architecture 另审，之后另行 freeze 才可 runtime 实现。当前 v0.4 仍是 DRAFT/PENDING_QA_REVIEW，不是 norm、未实现；Item256 限制及 A74 NOT_RUN/UNVERIFIED 不变。
