# AdbFlow v2.2 r3 / A-KEY-011 Owner-only Trusted Backup 受控新修订草案 v0.4

草案 ID：ADBFLOW-V22-R3-AKEY011-OWNER-TRUSTED-BACKUP-DRAFT-0.4  
日期：2026-12-30（Asia/Shanghai）  
状态：**DRAFT_V0_4_FINAL_TECHNICAL_TEXT_FOR_QA_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY**

本稿只关闭 QA 对 v0.3 提出的 V03-GAP-01…08 文本残余，正式基线仍是 v0.2/v0.3 的 Owner-only Trusted Backup 草案；它不冻结契约、不授权 runtime 实现、不是 norm，也不构成 QA、runtime、A74、产品、release、H0、G1/G2、认证、API37 或真机 PASS。冻结 6dea75f225b86252130b02be914828727a85187a、旧 tag、历史 runtime/QA 分支不改。

## 0. 基线、QA 输入与覆盖规则

- v0.3 主草案是 v0.4 的直接基线：39,921 bytes，SHA-256 1a6222354dcf499ac53e14d707afee16321687659e67f991759a0edb3548f88f。v0.3 规则继续并入本稿，只有本稿显式覆盖的字段、枚举、数组顺序、路径、记录和公式失效；冲突处一律以 v0.4 为准。
- QA v0.3 独立复审报告为 11,999 bytes，SHA-256 ee91f0766f6ac0773362cd716697a4740a47e91bf8ff1cb39545493e0c14e49d；机器反馈为 75,893 bytes，SHA-256 7ed41cb5bdb91497867e790b9585155287a8be1fd8dc61cac67f005f00d92ce3；TEST_ONLY vectors 为 22,259 bytes，SHA-256 2b7c9d27b80f95528555aac184ecf9ff0e66526802f9c2c59b72dbfb88266e23；oracle SHA-256 eca6972a2f1eb56bc40846904a528272d0287c17c9d9f227379b5e7b1e9b6fc5。QA 结论是输入 bytes/SHA/manifest/cover/Owner decisions 绑定通过，但 v0.3 仍有 V03-GAP-01…08，不能冻结或视为 45/45 已获 QA 确认。
- QA 将 45 IDs 分为 26 个已在 v0.3 规则文本确认、14 个残余 ID、5 个机器交付义务 ID。v0.4 逐项处理 8 组残余所覆盖的 14 个 ID，但不替 QA 宣告文本已确认；5 个机器交付义务（GAP-09）仍属于后续受控候选。QA-only 18/18、284 assertions 只是规则 parity，不证明真实 ECDSA/CNG/RSA/AES/provider custody/ACL/durability/介质/runtime/A74。
- Owner Item263 C-01…C-05 全 A 已在 v0.3 纳入，v0.4 继续沿用；新增规则仍只是待 QA 复核的草案，不宣称真实密钥、副本、介质或资源存在。
- Item256 限制不变：OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION；最终 task-bound actor 的 A74 为 0 执行、0 PASS、74 NOT_RUN、UNVERIFIED；B14 deferred 无 seams、C5 未测共 19 未测；总 93 项 PASS 0、NOT_RUN 88、BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED。synthetic/local parity 不得改写这些状态。
- v0.3 的 T_UUID、T_HEX64、T_SHA1、T_LEN、T_TIME、canonical_v1_bytes、additionalProperties=false、无自哈希和 fail-closed 规则继续有效。本稿新增或重定义的类型直接引用下列章节，不再用省略号或“由 candidate 另行决定”作为 closed schema 的替代。

## 1. V04-GAP-01：allowed_purposes 的唯一顺序

compiled pin_core 的 allowed_purposes 是完备且不可换序的 canonical array，按 UTF-8 字节序升序，精确为：

**["LEGACY_90C_MIGRATION", "PRE_R1_KEY_UPGRADE"]**

v0.3 中写出的反向数组和“按 UTF-8 升序”的矛盾由本节废止。backup_purpose 的 enum 集合仍是 LEGACY_90C_MIGRATION 与 PRE_R1_KEY_UPGRADE；只有 compiled pin 的数组顺序受影响。任何子集、重复、换序、额外值、缺少任一项都返回 OWNER_TRUST_CONFIGURATION_INVALID/30，不能生成成功 proof。manifest、receipt、payload、proof、journal、evidence 的单值 backup_purpose 与 v0.3 映射不变；机器 schema、canonical pin bytes、vectors 必须使用本节的升序数组。

## 2. V04-GAP-02：r3audit、audit_entry_id 与固定审计存储

### 2.1 token 与固定路径

- r3audit:<audit_entry_id> 中的 audit_entry_id 是 T_UUID，并在每条 owner_trusted_backup_custody_audit_entry 中作为 required 字段出现。
- r3audit:<audit_entry_id> 只解析为 Owner 固定保护备份根本地路径 audit-ledger/<audit_entry_id>.json；不解析到 state root、caller 路径或某个副本。该文件是审计事实的 canonical immutable record，必须位于 owner backup source root descriptor 固定的卷/相对根内，经 Owner-only ACL、read-only loader、no-follow/no-reparse/no-ADS/root-confinement 校验。
- BACKUP_CREATED 审计条目的同一份 canonical raw 还复制到每个 durable copy 的 <backup_fact_id>/<copy_id>/audit-entry.json；副本角色 token 仍为 r3backup-copy:<backup_fact_id>:<copy_id>:audit-entry。RETIREMENT_RECORDED 与 RECOVERY_RECORDED 只要求 canonical audit-ledger 文件，不要求伪造 backup copy。
- manifest、durable copy pin、proof 的 artifact_pins、retirement record 与 recovery record 必须 pin audit_entry_ref_token、audit_entry_byte_length:T_LEN 和 audit_entry_sha256:T_HEX64；长度/SHA 对完整 canonical audit raw 外部计算，审计记录自身不含自己的 SHA。

### 2.2 closed owner_trusted_backup_custody_audit_entry

所有审计条目共用 required 字段，additionalProperties=false：record_type=owner_trusted_backup_custody_audit_entry；schema_version=R3_SCHEMA_VERSION；contract_id=R3_CONTRACT_ID；audit_entry_id:T_UUID；audit_action enum BACKUP_CREATED|RETIREMENT_RECORDED|RECOVERY_RECORDED；owner_source_anchor_id:T_UUID；owner_admin_key_id:T_HEX64；ceremony_id:T_UUID；ceremony_nonce:T_B64URL32；ceremony_sequence:integer>=1；audit_sequence:integer>=1；previous_audit_entry_ref_token:r3audit:<T_UUID> 或 null；previous_audit_entry_sha256:T_HEX64 或 null；appended_at:T_TIME；owner_admin_signature_b64url:T_SIG_DER_B64URL；never_public=true。

- audit_sequence=1 时 previous_audit_entry_ref_token 与 previous_audit_entry_sha256 必须同时为 null；audit_sequence>1 时必须同时非 null，ref 指向已有 canonical 审计记录，raw SHA、sequence-1 和上一记录 ref 的所有权链必须重开匹配。只允许连续 +1，禁止 gap、分叉、重复 sequence、循环或跨 lineage/root 拼接。
- audit_action=BACKUP_CREATED 分支恰有：backup_fact_id:T_UUID；archive_fact_id=backup_fact_id；backup_lineage_id:T_UUID；backup_rotation_generation:integer>=1；creation_receipt_id:T_UUID；creation_receipt_byte_length:T_LEN；creation_receipt_sha256:T_HEX64；copy_set_digest:T_HEX64；artifact_copy_pins 数组（第 5 节闭集，minItems=2）。该分支不得出现 retirement/recovery 字段。
- audit_action=RETIREMENT_RECORDED 分支恰有：retirement_id:T_UUID；retirement_record_ref_token:r3retire:<retirement_id>；retirement_record_byte_length:T_LEN；retirement_record_sha256:T_HEX64。该分支不得出现 backup-created 或 recovery 字段。
- audit_action=RECOVERY_RECORDED 分支恰有：recovery_id:T_UUID；recovery_record_ref_token:r3recovery:<recovery_id>；recovery_record_byte_length:T_LEN；recovery_record_sha256:T_HEX64。该分支不得出现 backup-created 或 retirement 字段。
- owner_admin_signature_b64url 的签名域为 ASCII("adbflow.owner_trusted_backup.custody_audit_entry.v1") || 0x00 || canonical_v1_bytes(record 去掉 owner_admin_signature_b64url)，使用 Owner admin 的 ECDSA-P256-SHA256 DER，签名编码统一遵循第 6 节 T_SIG_DER_B64URL。实际写入由 Owner 保护边界在独占锁内完成：读取并验证最大连续审计链、分配 max+1、create-if-absent 写文件、file fsync、目录 flush、关闭重开并核对精确 bytes/SHA/signature；任何失败不产生成功审计或后续 receipt/proof。runtime verifier 只读，不能改链、删除或补写。

## 3. V04-GAP-03：ciphertext 的 canonical base64url 与长度

新增 T_B64URL_BYTES：字符串必须匹配 ^[A-Za-z0-9_-]+$，不得含 =、空白、+、/ 或 padding；严格 base64url 解码时 rejected non-zero unused bits，解码得到至少 1 byte，并将解码 bytes 按无 padding canonical base64url 重新编码，结果必须与输入原串逐字符相同。任何 padding、非规范尾位、长度模 4 为 1、截断、追加字符或双重编码都拒绝。

owner_trusted_backup_wrapped_payload 的 ciphertext_b64url 类型改为 T_B64URL_BYTES，且解码后的 ciphertext byte length 必须严格等于 logical_payload_byte_length；logical_payload_byte_length 是 positive T_LEN。AES-256-GCM 的密文长度等于明文长度，16-byte authentication tag 单独存于 tag_b64url:T_B64URL16，不计入 ciphertext 长度。nonce_b64url:T_B64URL12、wrapped_dek_b64url（解码恰 384 bytes）与 AAD/算法/profile 规则不变。任何 padding/长度不符/尾位不规范/密文或 tag/pins 不符均返回 BACKUP_VERIFICATION_FAILED/30，零成功 proof；provider unwrap/decrypt 仍只能在 Owner 保护边界执行。机器 vectors 必须加入 padding、长度差一、截断、非法字符、非规范编码和篡改 tag 的负例。

## 4. V04-GAP-04：registry per-role 闭表与 custody evidence

### 4.1 精确公钥与 encoding 类型

- T_EC_P256_SPKI_B64URL：无 padding canonical base64url，严格解码并 round-trip；DER 恰是一个 SubjectPublicKeyInfo，AlgorithmIdentifier 为 id-ecPublicKey/secp256r1，BIT STRING 是 65 bytes 未压缩点 0x04||X||Y 且在 P-256 曲线上，无尾随字节。owner_source_key_id 与 owner_admin_key_id 各自等于对应 DER SPKI bytes 的 lowercase hex SHA-256。
- T_RSA3072_SPKI_B64URL：同一严格 base64url/DER 规则；AlgorithmIdentifier 为 rsaEncryption 且参数 canonical NULL，RSAPublicKey modulus 恰 3072 bit、exponent 恰 65537，无尾随字节。owner_wrap_key_id 等于该 DER SPKI bytes 的 lowercase hex SHA-256。

### 4.2 所有 entry 的公共 closed 字段

每个 owner_trusted_backup_registry entry 都 required 且 additionalProperties=false：anchor_id:T_UUID；anchor_kind enum ISSUER|BACKUP_SOURCE|WRAP_KEY|OWNER_ADMIN；owner_actor_binding_digest:T_HEX64；owner_principal_id:canonical Windows SID string；allowed_actor_kind=STATE_ROOT_OWNER；allowed_authorization_source=REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP；qa_harness_ref=null；active_from:T_TIME；active_until:T_TIME 且 active_from<active_until；status enum ACTIVE|RETIRED；anchor_binding_digest:T_HEX64；never_public=true。

下面的 role 专属表同时定义精确字段名、值或 null 规则；未列于该 role 的 key 字段不得加入。所有非 ISSUER role 都 required：owner_source_key_id 或 owner_admin_key_id 或 owner_wrap_key_id 三者按角色选一；对应 DER SPKI 字段按角色选一；key_protection_profile；key_usage；private_key_exportable=false；private_key_readable_by_runtime=false；custody_evidence_id:T_UUID；custody_evidence_byte_length:T_LEN；custody_evidence_sha256:T_HEX64。ISSUER 没有非对称 key，不能伪造 custody evidence，其 key 专属字段全部为 null，private_key_exportable 与 private_key_readable_by_runtime 也 null。

| role + anchor_kind | 专属非null字段与固定值 | 该角色必须为 null/不存在的字段 |
|---|---|---|
| ISSUER | issuer_role=PRE_R1_KEY_UPGRADE_ISSUER | owner_source_key_id、owner_source_key_der_spki_b64url、owner_admin_key_id、owner_admin_key_der_spki_b64url、owner_wrap_key_id、owner_wrap_public_key_der_spki_b64url、signature_algorithm、wrapping_algorithm、key_usage、key_protection_profile、private_key_exportable、private_key_readable_by_runtime、custody_evidence_id、custody_evidence_byte_length、custody_evidence_sha256 |
| BACKUP_SOURCE | owner_source_key_id:T_HEX64；owner_source_key_der_spki_b64url:T_EC_P256_SPKI_B64URL；signature_algorithm=ECDSA_P256_SHA256_DER；key_usage=BACKUP_SOURCE_MANIFEST_RECEIPT_SIGNING_ONLY；key_protection_profile ∈ WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1 或 OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1 | owner_admin_key_id、owner_admin_key_der_spki_b64url、owner_wrap_key_id、owner_wrap_public_key_der_spki_b64url、wrapping_algorithm、issuer_role |
| OWNER_ADMIN | owner_admin_key_id:T_HEX64；owner_admin_key_der_spki_b64url:T_EC_P256_SPKI_B64URL；signature_algorithm=ECDSA_P256_SHA256_DER；key_usage=OWNER_ADMIN_REGISTRY_AND_CEREMONY_SIGNING_ONLY；key_protection_profile ∈ WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1 或 OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1 | owner_source_key_id、owner_source_key_der_spki_b64url、owner_wrap_key_id、owner_wrap_public_key_der_spki_b64url、wrapping_algorithm、issuer_role |
| WRAP_KEY | owner_wrap_key_id:T_HEX64；owner_wrap_public_key_der_spki_b64url:T_RSA3072_SPKI_B64URL；wrapping_algorithm=RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1；signature_algorithm=null；key_usage=WRAP_KEY_DEK_UNWRAP_ONLY；key_protection_profile ∈ WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1 或 OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1 | owner_source_key_id、owner_source_key_der_spki_b64url、owner_admin_key_id、owner_admin_key_der_spki_b64url、issuer_role |

registry 的 top-level owner_admin_key_id 与 owner_admin_public_key_der_spki_b64url 必须逐字节等于唯一 ACTIVE OWNER_ADMIN entry 的 owner_admin_key_id 与 owner_admin_key_der_spki_b64url；allowed_source_anchors 与 allowed_wrap_keys 必须与该 registry 同 role 的 ACTIVE entry 精确一致，并 pin 对应 public key id/SPKI。spec 中 owner_admin_public_key_der_spki_b64url 是 pin/top-level registry 的保留字段名，entry 内 canonical 名称是 owner_admin_key_der_spki_b64url；两者值必须相同。OWNER_ADMIN、BACKUP_SOURCE 与 WRAP_KEY 的 key_id、SPKI、key handle 必须 pairwise distinct。

anchor_binding_digest 的精确输入：ISSUER 与 BACKUP_SOURCE 沿用 v0.2 公式；OWNER_ADMIN 使用 SHA-256(ASCII("adbflow.trust.owner_admin_anchor.v1") || 0x00 || canonical_v1_bytes({schema_version:"owner_admin_anchor.v1", anchor_id, owner_actor_binding_digest, owner_principal_id, allowed_actor_kind:"STATE_ROOT_OWNER", allowed_authorization_source:"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", qa_harness_ref:null, owner_admin_key_id, owner_admin_key_der_spki_b64url, signature_algorithm:"ECDSA_P256_SHA256_DER"}))；WRAP_KEY 使用 SHA-256(ASCII("adbflow.trust.owner_wrap_key.v1") || 0x00 || canonical_v1_bytes({schema_version:"owner_wrap_key.v1", anchor_id, owner_actor_binding_digest, owner_principal_id, allowed_actor_kind:"STATE_ROOT_OWNER", allowed_authorization_source:"REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP", qa_harness_ref:null, owner_wrap_key_id, owner_wrap_public_key_der_spki_b64url, wrapping_algorithm:"RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1", key_usage:"WRAP_KEY_DEK_UNWRAP_ONLY"})。key_protection_profile 与 custody evidence pins 由完整 signed registry raw 及 compiled pin 单独绑定，不得改写或省略该签名覆盖。

### 4.3 custody evidence 的固定 locator 与 loader

- 原始 owner_backup_key_custody_evidence 文件只存于 fixed_config_root 内的 custody-evidence/<custody_evidence_id>.json；provider opaque attestation 原始 bytes 只存于同根 custody-attestation/<custody_evidence_id>.bin。两者都由 T_UUID id 唯一映射，不使用 caller 路径、环境变量、状态根或网络位置。
- registry entry 的 custody_evidence_id、custody_evidence_byte_length 与 custody_evidence_sha256 pin 的是 canonical evidence JSON raw；evidence record 内的 provider_attestation_byte_length/sha256 pin 的是对应 .bin raw。loader 必须只读、no-follow/no-reparse/no-ADS/root-confined 打开这两个固定文件，核对 exact length/SHA，解析 additionalProperties=false 的 owner_backup_key_custody_evidence，并逐项核对 evidence_id、key_id、key_role、provider、provider_profile、public_key_der_spki_sha256、private_key_exportable=false、private_key_readable_by_runtime=false、issued_at/valid_until 与当前 registry entry/window。
- provider_profile 必须匹配角色：OWNER_ADMIN/BACKUP_SOURCE 使用 WINDOWS_CNG_ECDSA_P256_NONEXPORTABLE_V1 或 OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1；WRAP_KEY 使用 WINDOWS_CNG_RSA3072_NONEXPORTABLE_V1 或 OWNER_APPROVED_EQUIVALENT_KEY_SERVICE_V1。provider_attestation 是 opaque bytes；loader 仅做 locator/pins/closed-envelope 检查并把 bytes 交受保护 provider verifier，后者必须核验真实 OS/CNG/TPM/key-service 属性，不能把 JSON 自述当证明。
- registry entry/pin/evidence 任一 locator 不存在、长度/SHA/role/key 不符、窗口失效、重复 active role、跨角色复用 key 或 reparse 逃逸 -> OWNER_TRUST_CONFIGURATION_INVALID/30 FAIL，零成功 proof。真实 provider custody 验证当前 NOT_RUN。

## 5. V04-GAP-05：artifact_pins closed shape 与 auth 长度字段 crosswalk

### 5.1 artifact_copy_pin 与 artifact_pins

artifact_copy_pin 是 closed object，所有字段 required 且无 null：copy_id:T_UUID；copy_role enum PRIMARY|SECONDARY_REDUNDANT；volume_or_medium_token:T_VOLUME；manifest_ref_token=r3backup-copy:<backup_fact_id>:<copy_id>:manifest；creation_receipt_ref_token=r3backup-copy:<backup_fact_id>:<copy_id>:creation-receipt；stored_payload_ref_token=r3backup-copy:<backup_fact_id>:<copy_id>:stored-payload；copy_audit_entry_ref_token=r3backup-copy:<backup_fact_id>:<copy_id>:audit-entry；custody_audit_entry_ref_token=r3audit:<audit_entry_id>；stored_payload_byte_length:T_LEN；stored_payload_sha256:T_HEX64。数组按 copy_id 的 UTF-8 升序、copy_id 唯一、minItems=2，恰一个 PRIMARY。

v0.3 的 durable_copies 字段在 v0.4 统一改名为 artifact_copy_pins 并以上表为准；v0.3 durable_copies 里含糊的 audit_entry_ref_token 被 copy_audit_entry_ref_token 与 custody_audit_entry_ref_token 两个明确字段替代。manifest、receipt、audit entry、artifact_pins 使用同一 exact 对象；旧 audit_entry_ref_token 别名在 r3 新 schema 禁止。copy_set_digest 仍为 SHA-256(ASCII("adbflow.owner_backup.copy_set.v1")||0x00||canonical_v1_bytes(排序后的 artifact_copy_pins))。

proof 与 pre-r1 journal header 的 required artifact_pins 是 closed object，additionalProperties=false，所有字段 non-null：wrapped_payload_profile_id=OWNER_CNG_PROTECTED_PAYLOAD_V1；wrapped_payload_profile_version="1.0"；wrapped_payload_algorithm=RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1；owner_wrap_key_id:T_HEX64；owner_wrap_public_key_der_spki_b64url:T_RSA3072_SPKI_B64URL；artifact_copy_pins（上表，minItems=2）；copy_set_digest:T_HEX64；custody_audit_entry_ref_token:r3audit:<T_UUID>；audit_entry_byte_length:T_LEN；audit_entry_sha256:T_HEX64；lineage_entry_ref_token:r3lineage:<backup_lineage_id>:<backup_fact_id>；lineage_entry_byte_length:T_LEN；lineage_entry_sha256:T_HEX64；owner_admin_key_id:T_HEX64；owner_trust_registry_signature_sha256:T_HEX64。r3 migration_backup_evidence 复用同一个 artifact_pins 对象；不接受字段子集、额外字段、空数组或 null。

### 5.2 authorization evidence 长度字段唯一名称

r3 新 schema 的 proof、pre-r1 journal、trust consumption 与 migration_backup_evidence 统一使用唯一字段 **authorization_evidence_record_byte_length:T_LEN**，表示完整 canonical local_operator_authorization_evidence raw 的字节长度；authorization_evidence_record_sha256 保持原义。v0.2/v0.3 中的 authorization_evidence_byte_length 是历史简写，在 r3 v0.4 新记录中禁止出现；受控机器 crosswalk 必须把旧名映射到 authorization_evidence_record_byte_length，同时保持冻结 6dea 历史记录不改。任何人不得同时输出两名字段，也不得把授权记录长度误当作 decision record raw 长度。

## 6. V04-GAP-06：Owner decision 账本、state use record 与统一签名编码

### 6.1 T_SIG_DER_B64URL

T_SIG_DER_B64URL 是无 padding canonical base64url（严格解码且重新编码与原串逐字符相同），解码 bytes 必须是单个、完整、无尾随数据的 ASN.1 DER ECDSA-Sig-Value，含 r、s 两个 positive INTEGER 且符合所选 P-256 key 的签名长度。空串、padding、原始 IEEE P1363 r||s、非 canonical DER INTEGER、截断或尾随 bytes 都拒绝。所有 r3 ECDSA-P256-SHA256 签名字段统一使用此类型，包括 manifest_signature_b64url、owner_source_signature_b64url、owner_admin_signature_b64url、registry_signature_b64url 以及 v0.4 新签名字段；签名算法/域仍按各记录固定定义。

### 6.2 Owner authorization nonce ledger

Owner 保护边界的固定 trust config root 内使用确定性路径 **owner-authorization/nonces/<decision_nonce_sha256>.json**；decision_nonce_sha256 由 v0.3 的 adbflow.owner_backup.decision_nonce.v1 域公式计算。每个条目是 closed owner_authorization_nonce_ledger_entry，additionalProperties=false，required：record_type=owner_authorization_nonce_ledger_entry；schema_version=owner_authorization_nonce_ledger_entry.v1；contract_id=R3_CONTRACT_ID；ledger_sequence:integer>=1；authorization_decision_id:T_UUID；decision_nonce_sha256:T_HEX64；nonce_fingerprint:T_HEX64；authorization_decision_token_sha256:T_HEX64；owner_actor_binding_digest:T_HEX64；authorization_source=REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP；operation_scope=R1_KEY_COMMITMENT_UPGRADE；owner_admin_key_id:T_HEX64；recorded_at:T_TIME；previous_ledger_entry_path:string|null；previous_ledger_entry_sha256:T_HEX64|null；owner_admin_signature_b64url:T_SIG_DER_B64URL；never_public=true。

nonce_fingerprint = lowercase_hex(SHA-256(ASCII("adbflow.owner_backup.authorization_nonce_fingerprint.v1") || 0x00 || 解码后的 32 raw nonce bytes))，在同一名录中唯一，并同时用于 v0.4 recovery nonce ledger 的跨账本查重；任何账本已有相同 fingerprint 都拒绝新用途。

- ledger_sequence=1 时两个 previous 字段必须为 null；ledger_sequence>1 时两者均 nonnull，previous_ledger_entry_path 必须匹配 ^owner-authorization/nonces/[0-9a-f]{64}\.json$、指向存在的前一条、sequence=当前-1 且 raw SHA-256 等于 previous_ledger_entry_sha256。Owner 写者在独占锁内枚举该目录内全部 canonical 文件，核对连续 1..max、无重复 sequence、无断链/分叉，下一 sequence=max+1。不得 caller 指定 previous、max、path 或 sequence。
- 签名域为 ASCII("adbflow.owner_backup.authorization_nonce_ledger_entry.v1") || 0x00 || canonical_v1_bytes(record 去掉 owner_admin_signature_b64url)，由 active Owner admin key 签 ECDSA-P256-SHA256 DER。路径文件名由 nonce hash 决定，因此同一 nonce 不可能写第二条；任何已存在文件必须重开、验证 exact raw/signature 与当前 decision 的所有字段一致，才可返回同 exact 记录的幂等结果；不同 decision ID/token/sequence/raw 再使用该 nonce 返回 NONCE_REPLAY，不生成第二个文件。escalation 只允许 fail closed，不删除/覆盖/回收旧 nonce。
- 存储和 durability 合同：Owner-only ACL、canonical V1 UTF-8、固定 root/no-reparse/no-ADS；write 使用 exclusive create（若存在即失败）、file flush/fsync、目录 metadata flush、关闭后 reopen 逐字节比较并重算 SHA/signature；任一步失败不留可被当作成功的条目或 proof。该账本是 Owner ceremony 持久状态，不在 runtime state root，runtime 只能经受保护边界查询其存在性，不能自行写、删、改。

### 6.3 state-root authorization decision use record

唯一路径为 state root 内 **auth/authorization-decision-use/<authorization_decision_token_sha256>.json**。closed authorization_decision_use_record，additionalProperties=false，required：record_type=authorization_decision_use_record；schema_version=R3_SCHEMA_VERSION；contract_id=R3_CONTRACT_ID；authorization_decision_token_sha256:T_HEX64；authorization_decision_id:T_UUID；authorization_record_id:T_UUID；journal_id:T_UUID；actor_binding_digest:T_HEX64；state_root_binding_digest:T_HEX64；installation_binding_digest:T_HEX64；authority_epoch_state enum PINNED|UNINITIALIZED_VERIFIED；authority_epoch_pin:integer>=0 或 null（PINNED nonnull，UNINITIALIZED_VERIFIED null）；owner_admin_key_id:T_HEX64；owner_trust_registry_id:T_UUID；owner_trust_registry_sha256:T_HEX64；used_at:T_TIME；never_public=true。

该文件由受保护 issuer 在独占锁下 exclusive create、file flush/fsync、目录 flush、关闭再重开并重算 exact bytes/SHA，之后才可继续生成 local authorization evidence/proof。文件已存在时只有当前 journal、decision token/ID、authorization_record_id、actor/root/installation、epoch_state/pin、admin key、registry id/SHA 和完整 canonical raw 全部相同才可幂等返回；任何字段不同或跨 journal/root/installation/epoch 重放 -> CONSUMPTION_CONFLICT/30，不生成新 proof/token 使用。该 use record 永不删除、释放或改写，也不因 rollback/recovery/registry rotation 被回收。

## 7. V04-GAP-07：T_RELROOT 精确规则与 C-05 flags 的唯一位置

### 7.1 精确 T_RELROOT

T_RELROOT 必须是 1–8 个 ASCII 段以单个 / 连接；每段必须同时满足：

1. 段 grammar regex：^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$；
2. 段不得以 . 结尾；
3. 段不得以 ASCII case-insensitive 标志匹配 Windows 保留名 regex：^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.[A-Za-z0-9._-]*)?$（等价于 IGNORECASE，不依赖正则引擎的 inline flag 位置）。

整串不得有前导/尾随 /、空段、双 /、反斜杠、盘符、UNC、空格、控制字符、通配符或 Unicode 等价拼写；正则按 ASCII 原串做，不做宽容 trim。此规则替代 v0.3 的 COM1…LPT9 省略写法。

### 7.2 C-05 flags 不得作为 JSON 键

automatic_recovery、old_proof_reconstruction、consumption_release_on_recovery 这三个名字在 r3 v0.4 的所有 closed schema 中都不是 JSON 字段；validator 必须拒绝把它们作为键或额外属性输入。三者是从唯一 policy 常量派生且恒为 false 的语义断言，不存在“manifest/pin/journal 或由 policy 推导”的可选位置。

唯一需要序列化的 policy 字段是 **owner_recovery_policy=OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1**，且它在以下记录中均为 required const：compiled pin_core、manifest、creation receipt、proof、pre-r1 journal header、r3 migration_backup_evidence。缺字段、错误值、重复键或在其他记录加入上述三个 boolean 均 fail closed；任何日志/result 可派生报告这些值为 false，但不得回写或当作可覆盖字段。

## 8. V04-GAP-08：lineage 轮换、retirement 与 recovery 的持久权威

### 8.1 backup lineage 与 rotation generation

manifest、creation receipt 与 lineage entry 的 required 字段增加 previous_backup_fact_id:T_UUID|null 和 previous_backup_manifest_sha256:T_HEX64|null。backup_rotation_generation=1 时两者必须同时 null；generation>1 时两者必须同时 nonnull，并指向同 backup_lineage_id 的上一条 fact 与其完整 canonical manifest raw 的 SHA-256。任何半 null、跨 lineage、错 fact、错 manifest hash 均拒绝。

Owner 固定保护备份根内每条不可变 lineage entry 的路径为 **lineage/<backup_lineage_id>/<backup_rotation_generation>-<backup_fact_id>.json**。closed owner_backup_lineage_entry required：record_type=owner_backup_lineage_entry；schema_version=owner_backup_lineage_entry.v1；contract_id=R3_CONTRACT_ID；backup_lineage_id:T_UUID；backup_rotation_generation:integer>=1；backup_fact_id:T_UUID；previous_backup_fact_id:T_UUID|null；previous_backup_manifest_sha256:T_HEX64|null；manifest_byte_length:T_LEN；manifest_sha256:T_HEX64；creation_receipt_id:T_UUID；creation_receipt_byte_length:T_LEN；creation_receipt_sha256:T_HEX64；copy_set_digest:T_HEX64；owner_admin_key_id:T_HEX64；recorded_at:T_TIME；owner_admin_signature_b64url:T_SIG_DER_B64URL；never_public=true。

- lineage entry 只在该 fact 的 manifest、receipt 与各副本完成写入、reopen 和 pins 验证后创建；签名域 ASCII("adbflow.owner_backup.lineage_entry.v1") || 0x00 || canonical_v1_bytes(record 去掉 owner_admin_signature_b64url)，使用 active Owner admin key。entry 的 raw length/SHA 由 proof/journal 的 artifact_pins 外部 pin；为避免循环，manifest 不 pin lineage entry，lineage entry 可以 pin 已经存在的 manifest，后续 proof/journal 再同时 pin manifest 与 lineage entry。r3lineage:<backup_lineage_id>:<backup_fact_id> 只能解析到 lineage/<backup_lineage_id>/<backup_rotation_generation>-<backup_fact_id>.json，generation 必须来自已签 manifest/entry 的精确值。
- 权威最大 generation 只能由 Owner 保护 writer 在独占锁内枚举同一 lineage 目录、逐条重开验证签名与 manifest/receipt pins、确认 generation 连续 1..max、previous fact/hash 链逐代精确匹配、无重复/缺口/分叉/孤儿后得出。首次创建必须 generation=1 且 previous 两字段 null；后续必须 generation=max+1、previous_backup_fact_id 等于 max 条目的 fact、previous_backup_manifest_sha256 等于 max 条目 manifest_sha256。不得使用 caller 提供 max、pointer、list 或 sidecar 覆盖。
- 轮换/重备份必须新 backup_fact_id + max+1，旧 fact/旧 entry/旧副本不可原地改删；同一 entry 路径若已存在只有 exact raw 且同 fact/lineage/gen 才能幂等返回，不同 bytes 或复用 generation 必须 fail closed。proof/upgrade 只能选择该 lineage 当前连续最大且未 retired 的 fact 作为新授权来源；旧 fact 保留供审计，不自动删除，不接管已消费 proof。

### 8.2 retirement record 的 action 与签名域

retirement 路径为 **<fixed_relative_root>/records/retirements/<retirement_id>.json**，引用 token 为 r3retire:<retirement_id>，解析只允许该固定映射。r3retire 与 r3recovery 都是 T_UUID 映射 token，禁止绝对路径/遍历/caller 文件名。

| action | 唯一允许的 confirmation_text | copy_id | 其它约束 |
|---|---|---|---|
| RETIRE_FACT | CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT | 必须 null | backup_fact_id 必须存在、达到 retention_not_before、Owner 明确确认；retire 后旧 fact 只 audit-only，不删除 journal/proof/consumption |
| DESTROY_COPY | CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION | 必须 T_UUID 且属于该 fact 的 artifact_copy_pins | recorded_at>=retention_not_before，必须已有可信 RETIRE_FACT 或同一 Owner ceremony 的不可变 retire 记录；仅破坏指定副本并追加审计，不释放任何消费 |

retirement record 的 owner_admin_signature_b64url 统一为 T_SIG_DER_B64URL，签名域为 ASCII("adbflow.owner_backup.retirement_record.v1") || 0x00 || canonical_v1_bytes(record 去掉 owner_admin_signature_b64url)，ECDSA-P256-SHA256 由 active Owner admin key 签名。audit_entry_ref_token 是预先分配的 r3audit:<audit_entry_id>；retirement raw 不包含自己的 SHA 或未来 audit raw SHA，随后 RETIREMENT_RECORDED audit entry 再外部 pin retirement raw 的 exact byte_length/sha256。文件 exclusive create、file fsync、目录 flush、reopen 校验 exact bytes/signature；已存在仅 exact raw 幂等，任何 action/confirmation/copy/time/token 不符拒绝，永不自动删除/释放。

### 8.3 recovery nonce ledger 与 recovery record

v0.3 recovery record 增加 required 字段 new_backup_lineage_id:T_UUID、new_backup_rotation_generation:integer>=1、recovery_authorization_nonce_sha256:T_HEX64，并保留 recovery_authorization_nonce:T_B64URL32。recovery_authorization_nonce_sha256 = lowercase_hex(SHA-256(ASCII("adbflow.owner_backup.recovery_authorization_nonce.v1") || 0x00 || 解码后的 32 raw nonce bytes))；nonce_fingerprint 按第 6.2 节共同公式计算。新 fact 沿用旧 lineage 时必须 rotation_generation=权威 max+1 且 previous link 指向 prior；新 lineage 必须 generation=1 且 previous 字段 null。旧 fact、旧 proof、旧 consumption 不得被覆盖或释放。

Owner 固定保护备份根内 recovery nonce claim 的确定性路径为 **recovery-nonces/<recovery_authorization_nonce_sha256>.json**。closed owner_backup_recovery_nonce_ledger_entry required：record_type=owner_backup_recovery_nonce_ledger_entry；schema_version=owner_backup_recovery_nonce_ledger_entry.v1；contract_id=R3_CONTRACT_ID；recovery_id:T_UUID；recovery_authorization_nonce_sha256:T_HEX64；nonce_fingerprint:T_HEX64；prior_backup_fact_id:T_UUID；new_backup_fact_id:T_UUID 且不等 prior；new_backup_lineage_id:T_UUID；new_backup_rotation_generation:integer>=1；owner_admin_key_id:T_HEX64；recorded_at:T_TIME；owner_admin_signature_b64url:T_SIG_DER_B64URL；never_public=true。签名域为 ASCII("adbflow.owner_backup.recovery_nonce_ledger_entry.v1") || 0x00 || canonical_v1_bytes(record 去掉 owner_admin_signature_b64url)。

执行顺序与重放门禁：Owner ceremony 先验证 nonce 在不同账本中无相同 nonce_fingerprint，再在独占锁下 exclusive create claim、file flush/fsync、目录 flush、reopen 精确校验 signature/bytes；claim 成功后写入并签署 closed owner_trusted_backup_recovery_record，域为 v0.3 固定的 adbflow.owner_backup.recovery_record.v1，签名类型改为 T_SIG_DER_B64URL，并 pin 预先分配的 audit_entry_ref_token。同一 nonce 文件若已存在，只有 recovery_id、prior/new fact、lineage/generation、claim raw 全部完全相同才可继续/幂等返回同一 recovery record；不同记录、第二新 fact、跨 root/旧 fact 重放均返回 CONSUMPTION_CONFLICT/30。claim 与 record 永不删除、释放或改写。recovery record 固定在 <fixed_relative_root>/records/recoveries/<recovery_id>.json，token r3recovery:<recovery_id>；随后 RECOVERY_RECORDED 审计条目 pin recovery raw，新 fact 仍须通过完整 manifest/receipt/copy/lineage/durability 门禁。

## 9. 复审状态与后续治理

- v0.4 只关闭 V03-GAP-01…08 的文本/schema 规格：顺序、审计、密文类型、per-role key/custody、artifact_pins/auth 名称、ledger/签名编码、T_RELROOT/flags、lineage/retirement/recovery 权威。14 个残余 ID 的最终确认仍由 QA 独立复审决定；不得把本稿自述写成 QA 已确认或 45/45 已签核。
- GAP-09 五个机器交付义务仍 OPEN：contract worker 必须在新的受控分支/commit 交付完整 machine schemas、validator/oracle、45-ID 矩阵、6dea 32-field/13-phase/11-rollback-step/6-role/24-raw-role diff/crosswalk、正反 vectors、legacy regression 与 exact raw pins。QA/Architecture 对该 exact candidate 独立复核并另行 freeze 后，runtime 才可实现。
- 当前状态是 DRAFT、NOT_FROZEN、NOT_NORMATIVE、NOT_IMPLEMENTED、NOT_READY、NOT_RUN。冻结 6dea/tag、旧 v0.2/v0.3 文件、runtime 候选和 QA 分支均不改；A74 与 Item256 状态不变，无 READY_BOUND、A74/runtime/H0/product/release/认证/API37/device PASS。
