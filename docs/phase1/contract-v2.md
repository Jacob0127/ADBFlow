# AdbFlow v2.1 Option1 device_ref 权威冻结契约（生成式可读索引）

> 机器唯一权威：[contract_v2.json](../../src/adbflow/contract_v2.json)。结构性 companion：[contract_v2.schema.json](../../src/adbflow/contract_v2.schema.json)。本文由 `tools/render_contract_v2_doc.py` 从契约 JSON 生成；如有差异，以 JSON 为准。

契约标识：`adbflow-phase1-v2-hardened-r1`；schema：`2.1`；状态：`APPROVED_FROZEN_AUTHORITATIVE`。

权威修订：`adbflow-v2-m7-option1-device-ref-r1`；父权威提交：`90c5b5f0fec5406e94a8342a12598a680a63aec1`，仅作历史证据。架构 freeze 签核：`{"status":"APPROVED_FOR_FREEZE_SEMANTIC_SIGNOFF","decision":"APPROVED_FOR_FREEZE_AUTHORITATIVE_STATIC_BASELINE","reviewed_candidate_commit":"9ef7c29161770e0446014316e20e1fa33f91ae18","reviewed_candidate_tree":"5856dd2dd2def803ad330dc7e5447c4c53083512","semantic_projection_sha256":"b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4","approved_date":"2026-12-30","approved_counts":{"operations":14,"reasons":46,"rows":230,"v1_pairs":142},"scope":"v2.1 Option1 static contract, schema, generated docs, renderer and validator/oracle semantics"}`；独立 QA：`PENDING_NOT_SIGNED`；产品 PASS、发布、最终 G1/G2、认证与真机执行均未宣称或授权。
冻结迭代：`r1-authoritative-freeze-metadata-only`；被冻结的 reviewed unsigned 语义基线 `9ef7c29161770e0446014316e20e1fa33f91ae18` 仅作为历史 unsigned 对象，不单独构成最终权威；metadata-only freeze 不改变其语义投影。

冻结 v1 raw SHA-256（不可变 Git blob/LF archive 原始字节）：`3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e`；Windows CRLF 工作树的 `ee9db2a122c5c5c76c6af1c7345e987cc501d4887334525d5ab5160829612b38` 仅为辅助观察，不是权威或门禁。v1 与历史证据不继承 PASS。

## 权威冻结身份、Owner 决定与实现门

- 修订元数据：`{"revision_id":"adbflow-v2-m7-option1-device-ref-r1","candidate_status":"APPROVED_FROZEN_AUTHORITATIVE","parent_authority_commit":"90c5b5f0fec5406e94a8342a12598a680a63aec1","parent_contract_id":"adbflow-phase1-v2-hardened","parent_schema_version":"2.0","parent_role":"HISTORICAL_90C_EVIDENCE_ONLY_NOT_AUTHORITY_FOR_R1","delivery_scope":"Authoritative static v2.1 Option1 contract, schema, generated readable docs, renderer and validator/oracle freeze baseline; metadata-only freeze commit over reviewed unsigned candidate 9ef7c29161770e0446014316e20e1fa33f91ae18; no production runtime, official tests, README, certification, QA, v1, historical evidence or real-device change.","required_review_before_authority":["ARCHITECT_SEMANTIC_SIGNOFF","ARCHITECT_RELEASE_DECISION","INDEPENDENT_QA_VALIDATION"],"unsigned":false,"candidate_iteration":"r1-authoritative-freeze-metadata-only","supersedes_candidate_commit":"9ef7c29161770e0446014316e20e1fa33f91ae18","supersedes_candidate_role":"REVIEWED_UNSIGNED_SEMANTIC_BASELINE_FROZEN_BY_METADATA_ONLY_COMMIT","metadata_only_freeze_commit":true,"freeze_hash_scope_verification":"PENDING_ARCHITECT_CONFIRMATION_OF_THIS_FREEZE_COMMIT"}`。
- Owner 决定：`{"item":"Item132","decision":"APPROVED_OPTION1_PUBLIC_DEVICE_IDENTITY_GOVERNANCE_HARDENING","selected_option":"Option1","scope":"SEPARATE_INTERNAL_CANONICAL_ANCHOR_AND_PER_INSTALL_KEYED_PUBLIC_DEVICE_REF","recorded_date":"2026-12-29"}`。
- 历史架构师方向：`{"received_date":"2026-12-29","status":"FORMAL_DIRECTION_FOR_UNSIGNED_CANDIDATE_NOT_SIGNOFF","selected_contract_id":"adbflow-phase1-v2-hardened-r1","selected_schema_version":"2.1","selected_option":"Option1"}`。
- 后续实现门：`{"status":"CONDITIONALLY_AUTHORIZED_BY_OWNER_OPTION1_AND_ARCHITECT_SIGNOFF_PENDING_ARCHITECT_FREEZE_HASH_SCOPE_VERIFICATION","authorization_basis":["OWNER_ITEM132_OPTION1_APPROVAL_2026-12-29","ARCHITECT_APPROVED_FOR_FREEZE_REVIEWED_CANDIDATE_9EF7_2026-12-30"],"reviewed_candidate_commit":"9ef7c29161770e0446014316e20e1fa33f91ae18","semantic_projection_sha256":"b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4","blocked_until":"ARCHITECT_CONFIRMS_EXACT_FREEZE_COMMIT_HASH_AND_METADATA_ONLY_SCOPE","scope":"M7 runtime implementation and isolated integration only after architect freeze commit hash/scope verification; no runtime implementation is started by this metadata-only freeze commit","release_status":"NOT_RELEASED_NOT_AUTHORIZED","product_pass":"NOT_CLAIMED_NOT_AUTHORIZED","real_device_write_login_positive_validation":"FROZEN_NOT_AUTHORIZED_NO_GO","certification":"FROZEN_NOT_AUTHORIZED_NO_GO","api37_production":"FROZEN_NOT_AUTHORIZED_NO_GO","independent_qa_signoff":"PENDING_NOT_SIGNED","final_integrated_g1_g2":"NOT_CLAIMED_PENDING_ARCHITECT_FREEZE_HASH_SCOPE_VERIFICATION"}`。
- 从历史 90c 保留的语义：
  - POSITIVE/TRUSTED_NEGATIVE/UNKNOWN truth, verified true/false/null and the two safe pre-write paths with dual-evidence observed_transition
  - Option A with no persistent target binding or target-related pending secret
  - M2 pure-local disposition with outer PASS/0, verified=null and LOCAL_INTENT_METADATA while preserving original pending facts
  - irreversible Popen dispatch fact, zero post-Popen unauthenticated text-marker exceptions and commit/release separation
  - same canonical lock plus persistent monotonic revocation epoch for B3
  - open shell-safe and protected exact-byte SSID validators
  - 46 reasons, 230 exit rows, 142 v1 mappings and the existing API/empty-certification/real-device freezes
- 尚需架构师/QA 明确：`["Architect final hash/scope verification of this exact metadata-only freeze commit before M7 runtime implementation start.","Independent QA final signoff remains pending; its static technical review accepted the exact unsigned 9ef7c291 content and lifted the static HOLD only.","Concrete production operator/recovery command binding remains for authorized runtime implementation; this contract keeps the protected non-public entry outside the 14 ordinary ADB operations."]`。

## M7 Option1：内部 canonical 锚与每安装 keyed device_ref

- 策略：`M7_OPTION1_INSTALL_KEYED_DEVICE_REF_R1`。
- 内部 canonical（仅 ACL 内部）：`{"name":"canonical_device_key","formula":"lowercase_hex(SHA-256(ASCII(\"adbflow.lock.v1:usb:\") || raw_serial_UTF8_bytes))","pattern":"^[0-9a-f]{64}$","boundary":"ACL_PROTECTED_INTERNAL_ONLY","allowed_uses":["canonical device lock identity","persistent monotonic revocation epoch and auth anchor","internal auth path derivation","ACL-protected legacy quarantine and internal intent locator lookup"],"forbidden_surfaces":["CLI argv/stdout/stderr","envelopes","logs or trace","evidence","public operation_data","v2.1 pending payload","intent.list items","archive or history payload","intent.dispose dispositions","local disposition audit","original_pending nested snapshot","any public or historical projection"],"copy_boundary":"Copies of ACL-protected internal state may retain the canonical anchor; those copies are not claimed to be unenumerable from a low-entropy serial."}`。
- `K_install`：`auth/authority-map.key`，恰 32 CSPRNG bytes；r1 runtime 待实现/经授权集成，不能声称冻结 7939 已有该键；不创建第二把或替代审批键。
- 密钥身份/前置条件：`{"frozen_7939_runtime_contains_authority_map_key":false,"frozen_7939_runtime_id_key":"auth/open-approval.key","frozen_7939_runtime_id_key_scope":"EXISTING_OPEN_APPROVAL_DIGEST_ONLY","decision":"USE_SINGLE_INSTALLATION_IDENTITY_KEY_AT_auth/authority-map.key_WHEN_AUTHORITATIVE_M7_RUNTIME_IMPLEMENTS_OR_INTEGRATES_BL03","current_status":"AUTHORITATIVE_RUNTIME_M7_IMPLEMENTATION_PRECONDITION_NOT_YET_IMPLEMENTED_IN_FROZEN_RUNTIME","must_not_claim_existing_runtime_key_without_evidence":true,"cannot_substitute_open_approval_key":true,"no_second_installation_key":true}`。
- r1 runtime M7 前置：`["Provide an existing exact-32-byte authority-map.key only through an authorized BL-03 integration or trusted installation upgrade provenance; absence of evidence is not proof of existence.","Implement and verify current-user ACL regular no-link/no-reparse storage and key+commitment recovery only on authorized M7 runtime/fake-root QA.","Pre-r1 established install with approval footprint but no authority-map.key remains non-virgin and fails closed unless explicit authorized upgrade source/proof is provided.","Expose only public r1 keyed display generated with the planned versioned domain; do not relabel frozen unsalted legacy aliases as trusted."]`。
- 既有审批密钥边界：`{"path":"auth/open-approval.key","role":"EXISTING_BL03_OPEN_APPROVAL_DIGEST_KEY_ONLY","used_for_device_ref":false,"counts_as_second_or_redundant_device_identity_key":false,"may_replace_or_reseed_authority_map_key":false,"must_not_be_printed_or_embedded":true}`。
- ACL 内部 K commitment：`{"name":"K_install_commitment","purpose":"Detect a missing, corrupt, substituted exact-32-byte installation identity key even when only canonical-bearing legacy evidence exists.","formula":"lowercase_hex(HMAC-SHA-256(K_install, ASCII(\"adbflow.install.key_commitment.v1\") || 0x00))","output_bytes":32,"hmac_domain":"adbflow.install.key_commitment.v1\\x00","stored_path":"auth/authority-map.commitment.json","stored_representation":"full 64 lowercase hexadecimal characters in the closed ACL-protected auth sidecar","schema_ref":"#/installation_key_commitment_schema","domain_separated_from_device_ref":true,"used_to_derive_device_ref_or_alias":false,"must_not_enter":["CLI","envelopes","pending","history","audit","logs","evidence","operation_data"],"comparison":"constant-time comparison of the full 32-byte digest, equivalently compare_digest of two exact lowercase-64-hex strings","same_os_user_limit":"Replacing both K_install and the verifier consistently is an ACL-external same-user compromise and is not claimed to be detected."}`。
- commitment 状态机：`{"states":[{"id":"VIRGIN_ELIGIBLE","key":"absent","verifier":"absent","r1_or_keyed_footprint":false,"action":"AUTHORIZED_VIRGIN_PROVISIONING_ONLY"},{"id":"INCOMPLETE_KEY_ONLY","key":"exact32","verifier":"absent","r1_or_keyed_footprint":false,"action":"EXPLICIT_AUTHORIZED_SAME_JOURNAL_RECOVERY_ONLY_NOT_NEW_PROVISIONING"},{"id":"INCOMPLETE_VERIFIER_ONLY","key":"absent","verifier":"present","r1_or_keyed_footprint":false,"action":"EXPLICIT_AUTHORIZED_SAME_JOURNAL_RECOVERY_ONLY_NEVER_VIRGIN"},{"id":"COMPLETE_MATCH","key":"exact32","verifier":"match","r1_or_keyed_footprint":"any","action":"ALLOW_R1_DERIVATION_AND_OPERATION_UNDER_EXISTING_RULES"},{"id":"R1_FOOTPRINT_MISSING_KEY_OR_VERIFIER","key":"absent_or_invalid","verifier":"absent_or_invalid","r1_or_keyed_footprint":true,"action":"UNAVAILABLE_OR_CORRUPT_INTERNAL_ERROR_NO_REBUILD"},{"id":"PRE_R1_KEY_WITHOUT_VERIFIER","key":"exact32","verifier":"absent","r1_or_keyed_footprint":"legacy_only","action":"EXPLICIT_AUTHORIZED_UPGRADE_ONLY_WITH_TRUSTED_BACKUP_SOURCE_OR_PROTECTED_CANONICAL_PROOF"},{"id":"KEY_OR_VERIFIER_PATH_OR_ACL_ERROR","key":"any","verifier":"any","r1_or_keyed_footprint":"any","action":"ERROR_INTERNAL_ERROR_NO_REBUILD"},{"id":"EXACT32_KEY_VERIFIER_MISMATCH","key":"exact32","verifier":"mismatch","r1_or_keyed_footprint":"any","action":"WRONG_OR_CORRUPT_INTERNAL_ERROR_NO_REBUILD"}],"error_outcome":{"reason_code":"INTERNAL_ERROR","state":"FAIL","exit_code":30,"verified":null,"verified_scope":"NONE","write_dispatched":false,"observed_transition":false,"pending_effect":"EXISTING_UNCHANGED","zero_popen_zero_write":true},"provisioning_transaction":{"lock":"exclusive canonical device lock plus installation-wide provisioning lock","acl_metadata_first":"Before K_install or the verifier becomes usable, enforce root/auth current-user-only ACL, regular-file/no-link/no-reparse checks, create ACL-protected staging/journal metadata and fsync it.","journal_path":"auth/authority-map.commitment.journal.json","journal_schema_ref":"#/installation_key_provisioning_journal_schema","stages":["PREPARED_ACL_ENFORCED","KEY_COMMITTED","COMMITMENT_COMMITTED","VERIFIER_VERIFIED","CLEARED"],"virgin_only":true,"key_and_verifier_same_recoverable_transaction":true,"wrong_or_partial_stage":"Only the same authorized state-root owner/operator may explicitly rerun or roll back using the journal; ordinary startup, auth, derive, read, list, dispose or migration never auto-recovers or overwrites.","no_auto_repair":true,"journal_commit_pin_schema_ref":"#/journal_commit_pin_schema","raw_journal_pin_required":true,"raw_journal_pin_rule":"Provisioning recovery receives exact supplied committed journal bytes plus immutable committed_journal_pin, validates length/SHA/parsed equality/canonical V1 bytes/closed schema/epoch/time before accepting any proof, consumption, authorization or key commitment transition."},"pre_r1_upgrade":{"hash_current_existing_key_to_self_authorize":false,"required":["explicit authorized local operator selection","exclusive canonical device lock plus provisioning lock","closed VERIFIED_MATCH proof from trusted/owner or task-bound QA harness or authorized BL03 source","proof key_sha256 equals exact-32-byte candidate K","proof canonical/device_ref/alias/masked consistency matches protected existing records","evidence verified_at <= now < not_after and unconsumed","closed verifier written and journaled with proof id/digest"],"ordinary_auth_or_derive_may_upgrade":false,"proof_schema_ref":"#/pre_r1_key_upgrade_proof_schema","proof_verification_required":true,"trusted_source_policy_version":"r1-authorized-upgrade-proof.v1","replay_and_expiry":"Proof is single-use, consumed under the same provisioning lock/journal. Expired, future-dated beyond verification policy, replayed, consumed, mismatched actor/root/authorization/source or failed verification returns INTERNAL_ERROR before verifier output or K use.","mismatch_or_failure":{"reason_code":"INTERNAL_ERROR","state":"FAIL","exit_code":30,"verified":null,"write_dispatched":false,"observed_transition":false,"pending_effect":"EXISTING_UNCHANGED"},"configured_trust_anchor_policy_ref":"#/trust_anchor_policy","consumption_policy_ref":"#/trust_consumption_policy","consumption_required":true},"backup_restore":{"restore_key_and_verifier_as_pair":true,"verify_match_constant_time":true,"mismatch_or_missing_pair":"INTERNAL_ERROR fail-closed; never hash the restored key to bless it or rewrite pending/history/audit"}}`。
- 创建：`{"allowed_point":"approved authorization/registration installation provisioning point only; no read-only discovery, listing, check, dry-run, recovery read or local dispose may create it","lock":"exclusive canonical device lock held across the virgin check and create-if-absent commit","atomic_create_if_absent":true,"overwrite_existing":false,"rebuild_missing_or_corrupt":false,"virgin_definition":"No K_install file and no established footprint: no auth record, auth anchor, revocation epoch ledger, approval digest, native/migrated active pending, internal locator, intent history, archive or disposition audit.","established_install_rule":"Any keyed auth, approval, anchor, ledger, pending, locator, history, archive or audit footprint establishes the installation; missing, unreadable or malformed K_install is corruption or UNKNOWN and can never be treated as virgin.","reuse_rule":"Once provisioned, reuse the exact existing key for every device and every authorized registration on that installation."}`。
- 校验/fail-closed：`{"exact_length_only":true,"reject_missing":true,"reject_zero_length":true,"reject_wrong_length":true,"reject_unreadable":true,"reject_symlink_reparse_junction":true,"reject_ambiguous_or_nonregular":true,"reject_wrong_restored_key_by_existing_ref_consistency":true,"failure_reason_code":"INTERNAL_ERROR","failure_state":"FAIL","failure_exit_code":30,"failure_verified":null,"failure_verified_scope":"NONE","failure_write_dispatched":false,"failure_observed_transition":false,"failure_pending_effect":"EXISTING_UNCHANGED","must_fail_before":["device_ref derivation","new registration","pending arm","Popen","any target write"],"no_fallback":["canonical digest as device_ref","unsalted digest renamed device_ref","alias or masked slice","ephemeral process key","generic/null key","zero-length key","in-place key regeneration"],"local_dispose_exception":"Stored v2.1 pending/audit device_ref and ACL-protected internal locator are sufficient for explicit pure-local disposition by stored UUID+ref+confirmation; no new K_install, transport read or raw-serial derivation is required."}`。
- 备份/恢复：`{"must_restore_same_exact_key":true,"goal":"preserve device_ref continuity for the same installation and canonical device identity","backup_must_preserve":["raw 32-byte K_install","installation provenance and ACL boundary","protected internal canonical/reference consistency evidence needed to validate the restore"],"restore_validation":"After restore, rederive only under lock and compare with existing protected/internal and public device_ref facts; any mismatch, wrong length, missing key or incompatible backup fails closed and does not overwrite, erase, rewrite pending/history/audit or create a replacement key.","wrong_key_ambiguity":"Resolved for r1 authoritative runtime by the ACL-protected key commitment: exact-32 wrong key fails verifier match. Same-user replacement of both K and verifier remains outside ACL threat model.","failure_does_not_strand":["existing pending/history/audits remain byte-for-byte available internally","intent.list/auth.list return stored device_ref where present without rederiving","intent.dispose remains available by stored UUID and device_ref without transport or K_install"]}`。
- 轮换：`{"supported_in_r1":false,"automatic_rotation":false,"replacement_in_place":false,"silent_key_regeneration":false,"future_revision_requirement":"Any rotation or replacement requires a future signed contract/schema revision defining versioned key generations, dual-read/migration of device_ref, audit provenance, rollback and fail-closed partial-rotation behavior; r1 refuses rather than mutates."}`。
- 公开 `device_ref`：`lowercase_hex(HMAC-SHA-256(K_install, ASCII("adbflow.install.device_ref.v1") || 0x00 || canonical_device_key_ASCII_bytes))`；pattern `^[0-9a-f]{64}$`；完整 64 lowercase hex，不截短。
- 域分离：`{"planned_r1_display_domain":"adbflow.install.identity.v2\u0000 followed by raw serial UTF-8 bytes for the planned M7 versioned keyed alias/masked display","r1_display_implementation_status":"PLANNED_M7_VERSIONED_DISPLAY_NOT_ESTABLISHED_BY_FROZEN_7939_REDACTION_CODE","frozen_7939_legacy_display":"unsalted adbflow.serial.alias.v1/mask.v1 or process-temporary MAP output; always legacy/untrusted for r1 writes","device_ref_domain_distinct_from_display_domain":true,"cross_domain_substitution_forbidden":true}`。
- 计划中的 r1 keyed 显示：`{"alias":{"pattern":"^device-[0-9a-f]{10}$","meaning":"planned r1 keyed 10-hex display suffix from adbflow.install.identity.v2; never a device_ref substitute"},"masked_serial":{"pattern":"^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$","meaning":"planned r1 keyed 16-hex display slice from adbflow.install.identity.v2; never a device_ref substitute"},"new_write_acceptance":"A NATIVE_R1 arm/write must carry the top-level device_ref plus both approved keyed display fields generated from the current installation key and trusted current host/device metadata.","forbidden_new_write_display":["device is null","untrusted or generic device","[REDACTED]","[REDACTED_MAP_...]","[REDACTED_SHA256_...]","unsalted or key-slice alias","missing original_device"],"implementation_status":"PLANNED_R1_PUBLIC_DISPLAY_DOMAIN; frozen 7939 unsalted/MAP display is not trusted"}`；冻结 7939 的无盐/MAP 显示均为 legacy/untrusted。
- 公开投影：`{"closed_projection_schemas":true,"canonical_forbidden_in":["envelope.device","envelope.device_ref","envelope.data.intents","envelope.data.dispositions","envelope.data.authorizations","original_pending","archive","history","local disposition audit","CLI serialization","logs","evidence","operation_data"],"envelope":"Top-level device_ref is null when no trusted device identity is involved, otherwise the full r1 ref. A non-null device object requires the same device_ref and approved keyed alias/masked metadata. Pure-local dispose copies the stored ref and does not rederive it.","pending":"schema 2.1 pending stores device_ref and no canonical field; native r1 requires trusted keyed original_device, while migrated 2.0 keeps its original legacy display with explicit untrusted provenance.","authorization":"Public authorizations include device_ref with retained keyed alias/masked metadata; internal auth records may retain canonical under ACL.","intent_list":"INTENT_LISTED returns only closed r1 pending items with device_ref; canonical or legacy unversioned payloads cause INTERNAL_ERROR rather than being serialized.","intent_dispose":"LOCAL_DISPOSITION_RECORDED returns either the r1 audit with device_ref and canonical redacted snapshot digest, or the canonical-free legacy_local_disposition_receipt with device_ref=null, opaque archive_fact_id and safe legacy facts. Public projection never contains raw-record digest, raw byte length or internal raw/manifest refs; canonical and old digest names remain forbidden.","runtime_serialization":"Runtime validates the exact result before serialization and fails closed without redaction-by-omission or silently replacing a missing required field.","inventory":"Read-only discovery may show an untrusted placeholder/MAP display only with device_ref=null and no trusted original_device; a placeholder combined with a nonnull device_ref is forbidden and never admitted to arm/Popen/write/persistence. Only provenance-verified r1 keyed HMAC metadata may carry a nonnull device_ref.","null_device_ref_never_satisfies_new_write":true,"commitment":"The key commitment and its sidecar/journal are ACL internal only and never appear in CLI, envelopes, pending, history, audit, logs, evidence or public operation_data."}`。
- 测试向量：`{"test_only":true,"raw_serial":"ADBFLOW-VECTOR-01","k_install_hex":"000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f","canonical_device_key":"29642c54d6459dc63e0ecea11f6dc606efa05167b06f72eb54fd57cb95bdf3eb","device_ref":"593ad053ec3c382af5262de0d85121394f52002049ff73827a756f2bf47263af","second_install_k_hex":"ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff","second_device_ref":"6aa6746e4276707a503e83f67e6e6c6a7b7129d33cb810c94a8154138fa6a803","same_install_stability":"REF1 equals REF1 for the vector serial","cross_install_independence":"REF1 != REF2","key_commitment_hex":"50fb91a8129dd3179fe391356b8acba5bb69ae119b2a6f789acea14ae9d285f3","commitment_domain":"adbflow.install.key_commitment.v1\\x00"}`。
- 运行时/独立 oracle 接受负例：
  - ACCEPT `same_install_same_device_stable` → `ACCEPT_SAME_DEVICE_REF`
  - ACCEPT `different_install_keys_same_device_different_refs` → `ACCEPT_CROSS_INSTALL_INDEPENDENCE`
  - ACCEPT `native_pending_with_keyed_device_ref` → `ACCEPT_R1_PENDING`
  - ACCEPT `local_dispose_without_key_uses_stored_ref` → `ACCEPT_LOCAL_DISPOSITION`
  - ACCEPT `legacy_active_migrates_with_provenance` → `ACCEPT_VERSIONED_MIGRATION`
  - ACCEPT `legacy_history_remains_immutable_and_internal` → `ACCEPT_QUARANTINED_HISTORY`
  - ACCEPT `virgin_key_and_commitment_transaction` → `ACCEPT_VIRGIN_PROVISIONING`
  - ACCEPT `commitment_constant_time_match_allows_derive` → `ACCEPT_COMMITMENT_MATCH`
  - ACCEPT `legacy_key_independent_dispose_without_key_or_ref` → `ACCEPT_CANONICAL_FREE_LEGACY_RECEIPT`
  - ACCEPT `raw_quarantine_v1_bytes_preserved` → `ACCEPT_RAW_BYTE_FIDELITY`
  - ACCEPT `locator_bytes_digest_updated_atomically` → `ACCEPT_LOCATOR_ATOMIC_MUTATION`
  - ACCEPT `authorized_explicit_migration_and_recovery` → `ACCEPT_EXPLICIT_AUTHORIZED_JOURNAL`
  - ACCEPT `placeholder_discovery_only_null_ref` → `ACCEPT_UNTRUSTED_DISCOVERY_NO_STORAGE`
  - ACCEPT `runtime_verified_trusted_hmac_provenance` → `ACCEPT_ONLY_RUNTIME_VERIFIED_PROVENANCE`
  - REJECT `canonical_in_pending` → `REJECT_PUBLIC_CANONICAL`
  - REJECT `canonical_in_original_pending` → `REJECT_NESTED_PUBLIC_CANONICAL`
  - REJECT `canonical_in_disposition_audit` → `REJECT_AUDIT_CANONICAL`
  - REJECT `old_digest_name_in_r1_audit` → `REJECT_OLD_DIGEST_FIELD`
  - REJECT `unsalted_digest_renamed_device_ref` → `REJECT_WRONG_DOMAIN`
  - REJECT `short_alias_as_device_ref` → `REJECT_NONFULLWIDTH_REF`
  - REJECT `process_temp_hmac_as_device_ref` → `REJECT_EPHEMERAL_REF`
  - REJECT `generic_or_map_display_in_native_write` → `REJECT_LEGACY_DISPLAY_PRECONDITION`
  - REJECT `missing_install_key` → `FAIL_CLOSED_KEY_UNAVAILABLE`
  - REJECT `zero_or_wrong_length_key` → `FAIL_CLOSED_KEY_LENGTH`
  - REJECT `symlink_or_reparse_key` → `FAIL_CLOSED_KEY_PATH`
  - REJECT `legacy_record_treated_as_new_r1` → `REJECT_VERSION_CONFUSION`
  - REJECT `legacy_facts_rewritten_or_dropped` → `REJECT_MIGRATION_FACT_LOSS`
  - REJECT `migrated_legacy_display_promoted_to_trusted` → `REJECT_DISPLAY_PROMOTION`
  - REJECT `key_rotation_or_rebuild_in_r1` → `REJECT_R1_ROTATION`
  - REJECT `r1_footprint_missing_commitment` → `FAIL_CLOSED_COMMITMENT_UNAVAILABLE`
  - REJECT `incomplete_key_without_commitment_not_virgin` → `REQUIRE_AUTHORIZED_JOURNAL_RECOVERY`
  - REJECT `exact32_wrong_key_commitment_mismatch` → `FAIL_CLOSED_WRONG_OR_CORRUPT_KEY`
  - REJECT `hash_current_pre_r1_key_to_self_approve_upgrade` → `REJECT_UNAUTHORIZED_UPGRADE`
  - REJECT `commitment_in_public_projection` → `REJECT_PUBLIC_VERIFIER`
  - REJECT `locator_stale_digest_or_epoch_or_duplicate` → `REJECT_LOCATOR_INVARIANT`
  - REJECT `automatic_migration_or_recovery` → `REJECT_AUTO_TRIGGER`
  - REJECT `weak_authorization_display` → `REJECT_WEAK_AUTH_DISPLAY`
  - REJECT `quarantine_reserialized_instead_of_raw` → `REJECT_RAW_BYTE_FIDELITY`
  - REJECT `placeholder_with_trusted_nonnull_ref` → `REJECT_PLACEHOLDER_TRUSTED_COMBINATION`
  - REJECT `shape_only_alias_claimed_runtime_trusted` → `REJECT_SHAPE_ONLY_TRUST`

## Legacy 2.0 隔离、版本化迁移与 provenance

- 策略：`VERSIONED_LEGACY_2_0_QUARANTINE_AND_ACTIVE_MIGRATION`；`never`=`["reset, delete or silently rewrite unresolved active 2.0 pending","rewrite immutable old history/archive/local audit bytes in place","drop intent UUID, dispatch, verification, scope, timestamps, target-free Option A facts or provenance","promote generic, [REDACTED], [REDACTED_MAP_...], [REDACTED_SHA256_...] or key-slice legacy display into trusted keyed metadata","recreate or rotate K_install because a legacy record exists","emit canonical into CLI, envelope, list, history, audit or export"]`。
- 读取边界：`{"exact_internal":"ACL-protected internal verification/quarantine may read the original 2.0 bytes and canonical anchor only within that protected boundary.","intent_list":"Only fully validated r1 pending records are public. If stored pending cannot be validated as native/migrated r1, INTENT_LISTED is not produced; fail closed as INTERNAL_ERROR without echoing canonical or raw legacy payload.","auth_list":"Returns only r1 authorization projections with device_ref; protected canonical remains internal.","history_archive_audit_export":"A versioned public-safe read may show only immutable legacy existence, version/trust markers, opaque archive_fact_id and safe dispatch/verification facts. It must never serialize canonical, raw legacy bytes, raw-record digest or byte length, internal raw/manifest paths or old weak identifiers; without valid K_install no device_ref is fabricated.","local_dispose":"An explicit pure-local disposition by stored intent UUID and optional stored device_ref plus confirmation uses the ACL-protected locator/legacy canonical anchor; it needs neither transport nor K_install and never rewrites old history in place."}`。
- quarantine 双工件：`{"schema_ref":"#/legacy_2_0_quarantine_schema","root":"legacy-quarantine","original_byte_artifact":"legacy-quarantine/<active|history|audit>/<validated-intent-uuid>.<lowercase-raw-sha256>.original.bin","metadata_manifest_artifact":"legacy-quarantine/<active|history|audit>/<validated-intent-uuid>.<lowercase-raw-sha256>.manifest.json","two_distinct_artifacts":true,"raw_member_never_reserialized":true,"manifest_fields":"member relative path, exact byte length/SHA-256, origin contract/version/record type, storage class, canonical internal anchor, capture tool/version, journal and epoch","acl":"current-user ACL-protected internal storage only","public_export":false,"internal_canonical_allowed":true,"write_rule":"Create raw member with O_EXCL temp/rename/fsync and hash/length from bytes actually written; only then write a separate manifest. Partial raw/write interruption is recoverable only by the explicit journaled operator, never normal operations."}`；raw `.original.bin` 与 `.manifest.json` 分离，原始字节不重序列化。
- 公共 provenance 边界：`{"type":"object","additionalProperties":false,"required":["provenance_version","record_origin","origin_contract_id","origin_schema_version","display_trust","device_ref_derivation","migration_tool_version","migration_fact_id"],"properties":{"provenance_version":{"const":"1"},"record_origin":{"enum":["NATIVE_R1","LEGACY_2_0_MIGRATED","LEGACY_90C_RUNTIME_V1_MIGRATED"]},"origin_contract_id":{"enum":["adbflow-phase1-v2-hardened-r1","adbflow-phase1-v2-hardened"]},"origin_schema_version":{"enum":["2.1","2.0","1.0"]},"display_trust":{"enum":["TRUSTED_KEYED_METADATA_V1","LEGACY_UNTRUSTED_DISPLAY_PRESERVED"]},"device_ref_derivation":{"enum":["CURRENT_CANONICAL_PLUS_VALID_K_INSTALL","STORED_CANONICAL_PLUS_VALID_K_INSTALL"]},"migration_tool_version":{"const":"r1"},"migration_fact_id":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"}]}},"x-public-boundary":"Public-safe provenance contains only non-secret version/origin/trust/derivation markers and an opaque random migration_fact_id. Raw record digest, length and internal quarantine paths are forbidden here and live only in ACL internal manifest/journal."}`；公开仅版本/trust/opaque `migration_fact_id`，raw SHA/长度/内部路径仅 ACL 内部。
- disposition digest：`{"field":"original_pending_sha256","algorithm":"SHA-256","preimage":"EXACT_CANONICAL_R1_AUDIT_SNAPSHOT_JSON_V1_BYTES","serialization":"json.dumps(original_pending, ensure_ascii=False, sort_keys=True, separators=(',', ':')) then UTF-8 encode; no trailing newline","legacy_receipt_digest":"public legacy receipt carries only opaque archive_fact_id and safe facts; exact raw .original.bin SHA-256/length/path remain ACL internal manifest only","old_field_treatment":"original_pending_canonical_sha256 exists only in immutable 2.0 audit schema/quarantine and is never accepted or renamed in r1 public dispositions."}`。
| legacy 状态 | 原子动作 | 输出/禁止 |
|---|---|---|
| `LEGACY_ACTIVE_2_0_VALID` | write exact original legacy bytes to ACL-protected legacy-quarantine/active/<intent_id>.<raw_sha256>.original.bin, fsync, then write separate .manifest.json with length/hash/source/tool/journal/epoch; never parse/reserialize for fidelity; derive device_ref from stored canonical and K_install with the r1 HMAC domain and verified matching commitment; construct r1 pending with schema_version 2.1, contract_id r1, device_ref and exact provenance tokens record_origin=LEGACY_2_0_MIGRATED and display_trust=LEGACY_UNTRUSTED_DISPLAY_PRESERVED; copy every original fact unchanged (intent id, phase, write_dispatched, observed_transition, verified, verified_scope, timestamps, original_device) except the versioned canonical-to-ref projection; commit raw member + manifest + r1 pending + exact-bytes ACL locator via explicit authorized recoverable migration journal; switch the old active slot only after durable confirmation and journal proof; never alter raw quarantine member/manifest bytes | r1 pending at intents/<device_ref>.json with provenance.record_origin=LEGACY_2_0_MIGRATED；forbidden=`["new pending arm overwriting it","new Popen","promotion of legacy display","silent trust upgrade"]` |
| `LEGACY_ACTIVE_2_0_DISPATCHED` | same explicit authorized raw/quarantine/commitment/journaled migration transaction; preserve phase dispatched and irreversible write_dispatched=true exactly | r1 pending with LEGACY_UNTRUSTED_DISPLAY_PRESERVED and unchanged dispatch fact；forbidden=`["rollback to armed","second dispatch","reconstruct verified without an existing durable fact"]` |
| `LEGACY_ACTIVE_2_0_KEY_UNAVAILABLE_OR_CORRUPT` | leave exact raw legacy facts/active slot in place; no derivation, key create, verifier self-bless, overwrite or implicit migration | existing legacy active record byte-unchanged internally; new derive/register/arm/write fail INTERNAL_ERROR before Popen with verified=null; key-independent local disposition may issue canonical-free receipt；forbidden=`[]` |
| `LEGACY_IMMUTABLE_HISTORY_OR_ARCHIVE` | do not rewrite, rename in place or drop facts; retain exact internal bytes in protected history/quarantine | internal legacy version remains 2.0; public versioned read may return safe summary without canonical/old weak identifiers；forbidden=`["public canonical export","in-place 2.1 relabel","discarding original provenance"]` |
| `LEGACY_LOCAL_DISPOSITION_AUDIT_2_0` | retain exact old audit bytes and old digest field inside protected evidence; do not rename old digest in place | migrated r1 pending disposition creates the r1 audit with original_pending_sha256; unmigrated legacy key-independent disposition creates the separate canonical-free legacy_local_disposition_receipt and preserves raw member plus old audit provenance; old audit remains historical；forbidden=`["silent relabel original_pending_canonical_sha256","drop old audit","emit canonical in r1 disposition data"]` |

- 旧 2.0 pending 封闭 schema：`["record_type","schema_version","contract_id","canonical_device_key","operation","intent_id","phase","created_at","updated_at","write_dispatched","observed_transition","verified","verified_scope","original_device"]`，仅用于 ACL 内部 quarantine/migration。
- 2.0 quarantine 为 ACL 内部 manifest schema ref `#/legacy_2_0_quarantine_schema`；r1/legacy locator、tombstone、commitment 与迁移 journal 均为 closed ACL 内部工件。

## 内部 locator、commitment 与显式迁移治理

- Locator 策略：`{"policy_id":"ACL_INTERNAL_LOCATOR_EXACT_BYTES_AND_KEY_INDEPENDENT_LEGACY_VARIANT","schemas":["#/protected_internal_intent_locator_schema","#/protected_internal_legacy_intent_locator_schema","#/internal_intent_locator_tombstone_schema"],"path":"intents/.locators/<validated-intent-uuid>.json or exact .tombstone.json sibling","path_rule":"Root-contained current-user ACL-protected internal regular file; no user path, symlink, junction/reparse, alias or ambiguous entry; no-follow open and pre/post link checks.","r1_locator_fields":"Only UUID, device_ref, internal canonical key, exact pending bytes digest/length, origin/provenance, epoch state/pin and closed non-public capability labels. No raw serial, K or target data.","legacy_locator_fields":"Only UUID, internal canonical from strict legacy record, raw quarantine member digest/length/refs, epoch state/pin, untrusted display provenance and pure-local-dispose scope. No device_ref, raw serial or K.","allowed_uses":["PURE_LOCAL_DISPOSITION","CANONICAL_LOCK_AND_CURRENT_EPOCH_CHECK","KEYED_REF_LOCAL_LOOKUP"],"forbidden_effects":["TRANSPORT","AUTH_REVIVAL","TARGET_READ_OR_BINDING","POPEN","WRITE","TRUSTING_LEGACY_DISPLAY"],"pending_digest_byte_stream":"SHA-256 over the exact committed r1 pending JSON V1 bytes: UTF-8 JSON, sort_keys=true, ensure_ascii=false, separators=(',', ':'), no trailing newline. Never reserialize another representation.","mutable_pending_rule":"Every pending fact mutation, including phase, write_dispatched, observed_transition, verified, verified_scope or updated_at, commits the new pending bytes and matching locator pending_record_sha256/byte_length/updated_at in one recoverable journal. A digest that matches only an immutable identity tuple is forbidden.","creation":"Arm or authorized migration creates pending + locator under the canonical lock/epoch journal; partial pending/locator is an incomplete journal and ordinary operations fail closed.","load_checks":["regular file with current-user ACL and no link/reparse","exactly one locator for intent UUID","file name UUID equals record UUID","device_ref/path/origin/provenance equals loaded pending where applicable","pending_record_byte_length and pending_record_sha256 exactly match pending bytes","epoch matches current verified epoch","no active legacy/r1 pending duplicate of same UUID"],"epoch_rule":"epoch_pin integer requires epoch_state=PINNED and equality to current verified epoch. Null is allowed only for epoch_state=UNINITIALIZED_VERIFIED with independently verified uninitialized current epoch; null is never a wildcard.","error_mapping":{"lock_busy":"DEVICE_LOCKED","missing_or_stale_or_orphan_or_duplicate_or_tampered_or_epoch_mismatch":"INTERNAL_ERROR/FAIL/30/verified=null","ordinary_reauto_repair":false,"behavior":"Pending, history, audit, locator and journal remain unchanged."},"cleanup_transaction":{"archive_or_dispose":"History/audit/receipt + locator tombstone and removal of active pending + active locator commit in one recoverable journal.","valid_recovered_states":["complete original pending plus exact matching active locator","complete immutable history/audit/receipt plus matching tombstone and no active pending/locator"],"invalid_states":"Pending without locator or locator without matching pending outside an authorized journal is INTERNAL_ERROR and is never repaired automatically.","tombstone":"Canonical-free, ACL-protected, closed, identifies locator variant, history record type/hash, last pending digest and journal UUID.","journal_schema_ref":"#/locator_cleanup_journal_schema","journal_pins":"Before cleanup, journal pins exact committed history/receipt bytes length/SHA256, exact last pending bytes length/SHA256 and named byte stream, locator bytes, tombstone output bytes, variant/device_ref/archive_fact_id/journal_id. Recovery recomputes and refuses missing/mismatch.","same_journal_idempotence":"Explicit rollback/rerun by same authorized actor verifies journal-pinned outputs and current phase; repeated cleanup is idempotent and never creates a second history/tombstone or overwrites committed bytes."},"authorized_recovery":"Only explicit same-owner task authorization may rebuild or clear an incomplete locator/journal state; no startup, list, read, stat, auth update, dispose-read, restore-read or ordinary write may auto-recover it.","same_user_boundary":"Same-user tampering is outside the ACL trust boundary and is not claimed to be prevented."}`。
- Tombstone/cleanup journal：`{"title":"ACL-protected canonical-free locator cleanup tombstone","type":"object","additionalProperties":false,"required":["record_type","schema_version","contract_id","intent_id","device_ref","archive_fact_id","locator_variant","history_record_type","history_record_sha256","history_record_byte_length","history_digest_input","last_pending_record_sha256","last_pending_record_byte_length","last_pending_digest_input","journal_id","cleared_at","never_public"],"properties":{"record_type":{"const":"internal_intent_locator_tombstone"},"schema_version":{"const":"2.1"},"contract_id":{"const":"adbflow-phase1-v2-hardened-r1"},"intent_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"device_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{64}$"}]},"archive_fact_id":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"}]},"locator_variant":{"enum":["R1_KEYED_LOCATOR","LEGACY_KEY_INDEPENDENT_LOCATOR"]},"history_record_type":{"enum":["local_disposition_audit","legacy_local_disposition_receipt","pending_write_intent"]},"history_record_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"history_record_byte_length":{"type":"integer","minimum":1},"history_digest_input":{"const":"EXACT_COMMITTED_HISTORY_RECORD_JSON_V1_BYTES_SHA256"},"last_pending_record_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"last_pending_record_byte_length":{"type":"integer","minimum":1},"last_pending_digest_input":{"enum":["EXACT_R1_PENDING_JSON_V1_BYTES_SHA256","EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256"]},"journal_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"cleared_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"never_public":{"const":true}},"allOf":[{"if":{"properties":{"locator_variant":{"const":"R1_KEYED_LOCATOR"}},"required":["locator_variant"]},"then":{"properties":{"device_ref":{"type":"string","pattern":"^[0-9a-f]{64}$"},"archive_fact_id":{"type":"null"},"history_record_type":{"enum":["local_disposition_audit","pending_write_intent"]},"last_pending_digest_input":{"const":"EXACT_R1_PENDING_JSON_V1_BYTES_SHA256"}},"required":["device_ref","archive_fact_id","history_record_type","last_pending_digest_input"]}},{"if":{"properties":{"locator_variant":{"const":"LEGACY_KEY_INDEPENDENT_LOCATOR"}},"required":["locator_variant"]},"then":{"properties":{"device_ref":{"type":"null"},"archive_fact_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"history_record_type":{"const":"legacy_local_disposition_receipt"},"last_pending_digest_input":{"const":"EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256"}},"required":["device_ref","archive_fact_id","history_record_type","last_pending_digest_input"]}}]}`；`{"title":"ACL-protected cleanup journal pinning immutable history/receipt and tombstone output bytes","type":"object","additionalProperties":false,"required":["record_type","schema_version","contract_id","journal_id","intent_id","locator_variant","device_ref","archive_fact_id","history_record_type","history_record_ref","history_record_byte_length","history_record_sha256","last_pending_record_ref","last_pending_record_byte_length","last_pending_record_sha256","last_pending_digest_input","locator_ref","locator_byte_length","locator_sha256","tombstone_ref","tombstone_byte_length","tombstone_sha256","actor_kind","actor_binding_digest","state_root_binding_digest","authorization_evidence_sha256","qa_harness_ref","phase","epoch_state","epoch_pin","created_at","updated_at","never_public","operation_kind","tool_id","tool_version","manifest_ref","manifest_byte_length","manifest_sha256","manifest_digest_input","bootstrap_source_ref","bootstrap_source_byte_length","bootstrap_source_sha256","bootstrap_raw_member_ref","trust_anchor_registry_id","trust_anchor_registry_sha256","authorization_source","actor_trust_anchor_id","authorization_evidence_byte_length"],"properties":{"record_type":{"const":"locator_cleanup_journal"},"schema_version":{"const":"2.1"},"contract_id":{"const":"adbflow-phase1-v2-hardened-r1"},"journal_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"intent_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"locator_variant":{"enum":["R1_KEYED_LOCATOR","LEGACY_KEY_INDEPENDENT_LOCATOR"]},"device_ref":{"type":["string","null"]},"archive_fact_id":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"}]},"history_record_type":{"enum":["local_disposition_audit","legacy_local_disposition_receipt","pending_write_intent"]},"history_record_ref":{"type":"string","pattern":"^intent-history/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.(?:aborted|rejected|mismatch|verified|local-disposition-recorded|legacy-local-disposition-recorded)\\.json$"},"history_record_byte_length":{"type":"integer","minimum":1},"history_record_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"last_pending_record_ref":{"type":"string","pattern":"^(?:intents/[0-9a-f]{64}\\.json|legacy-quarantine/(?:active|history|audit)/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.[0-9a-f]{64}\\.original\\.bin)$"},"last_pending_record_byte_length":{"type":"integer","minimum":1},"last_pending_record_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"last_pending_digest_input":{"enum":["EXACT_R1_PENDING_JSON_V1_BYTES_SHA256","EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256"]},"locator_ref":{"type":"string","pattern":"^intents/\\.locators/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.json$"},"locator_byte_length":{"type":"integer","minimum":1},"locator_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"tombstone_ref":{"type":"string","pattern":"^intents/\\.locators/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.tombstone\\.json$"},"tombstone_byte_length":{"type":"integer","minimum":1},"tombstone_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"actor_kind":{"enum":["STATE_ROOT_OWNER","AUTHORIZED_QA_HARNESS_OPERATOR"]},"actor_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"state_root_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"authorization_evidence_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"qa_harness_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"}]},"phase":{"enum":["PREPARED_ACL_ENFORCED","HISTORY_WRITTEN","LOCATOR_TOMBSTONE_COMMITTED","CLEARED","ROLLBACK_REQUIRED","ROLLED_BACK","BOOTSTRAP_PREPARED_ACL_ENFORCED","BOOTSTRAP_RAW_WRITTEN","BOOTSTRAP_MANIFEST_WRITTEN","BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN","BOOTSTRAP_TOMBSTONE_WRITTEN","BOOTSTRAP_ACTIVE_CLEARED"]},"epoch_state":{"enum":["PINNED","UNINITIALIZED_VERIFIED"]},"epoch_pin":{"type":["integer","null"],"minimum":0},"created_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"updated_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"never_public":{"const":true},"operation_kind":{"enum":["LOCATOR_CLEANUP","KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION"]},"tool_id":{"const":"adbflow.protected.local.locator_cleanup_journal"},"tool_version":{"const":"r1"},"manifest_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^legacy-quarantine/(?:active|history|audit)/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.[0-9a-f]{64}\\.manifest\\.json$"}]},"manifest_byte_length":{"anyOf":[{"type":"null"},{"type":"integer","minimum":1}]},"manifest_sha256":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{64}$"}]},"manifest_digest_input":{"anyOf":[{"type":"null"},{"const":"EXACT_MANIFEST_JSON_V1_BYTES_SHA256"}]},"bootstrap_source_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^intents/[0-9a-f]{64}\\.json$"}]},"bootstrap_source_byte_length":{"anyOf":[{"type":"null"},{"type":"integer","minimum":1}]},"bootstrap_source_sha256":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{64}$"}]},"bootstrap_raw_member_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^legacy-quarantine/(?:active|history|audit)/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.[0-9a-f]{64}\\.original\\.bin$"}]},"trust_anchor_registry_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"trust_anchor_registry_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"authorization_source":{"enum":["REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION","REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","REAL_STATE_ROOT_OWNER_DURABLE_BACKUP","QA_TASK_OPERATOR_AUTHORIZED_HARNESS","QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP","QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP","AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE"]},"actor_trust_anchor_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"authorization_evidence_byte_length":{"type":"integer","minimum":1,"description":"Exact committed authorization evidence JSON V1 byte length; cleanup/recovery compares raw bytes before any phase decision."}},"allOf":[{"if":{"properties":{"locator_variant":{"const":"R1_KEYED_LOCATOR"}},"required":["locator_variant"]},"then":{"properties":{"device_ref":{"type":"string","pattern":"^[0-9a-f]{64}$"},"archive_fact_id":{"type":"null"},"history_record_type":{"enum":["local_disposition_audit","pending_write_intent"]},"last_pending_digest_input":{"const":"EXACT_R1_PENDING_JSON_V1_BYTES_SHA256"}},"required":["device_ref","archive_fact_id","history_record_type","last_pending_digest_input"]}},{"if":{"properties":{"locator_variant":{"const":"LEGACY_KEY_INDEPENDENT_LOCATOR"}},"required":["locator_variant"]},"then":{"properties":{"device_ref":{"type":"null"},"archive_fact_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"history_record_type":{"const":"legacy_local_disposition_receipt"},"last_pending_digest_input":{"const":"EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256"}},"required":["device_ref","archive_fact_id","history_record_type","last_pending_digest_input"]}},{"if":{"properties":{"actor_kind":{"const":"AUTHORIZED_QA_HARNESS_OPERATOR"}},"required":["actor_kind"]},"then":{"properties":{"qa_harness_ref":{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"}},"required":["qa_harness_ref"]}},{"if":{"properties":{"epoch_state":{"const":"PINNED"}},"required":["epoch_state"]},"then":{"properties":{"epoch_pin":{"type":"integer","minimum":0}},"required":["epoch_pin"]}},{"if":{"properties":{"epoch_state":{"const":"UNINITIALIZED_VERIFIED"}},"required":["epoch_state"]},"then":{"properties":{"epoch_pin":{"type":"null"}},"required":["epoch_pin"]}},{"if":{"properties":{"operation_kind":{"const":"KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION"}},"required":["operation_kind"]},"then":{"properties":{"locator_variant":{"const":"LEGACY_KEY_INDEPENDENT_LOCATOR"},"history_record_type":{"const":"legacy_local_disposition_receipt"},"manifest_ref":{"type":"string","pattern":"^legacy-quarantine/(?:active|history|audit)/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.[0-9a-f]{64}\\.manifest\\.json$"},"manifest_byte_length":{"type":"integer","minimum":1},"manifest_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"manifest_digest_input":{"const":"EXACT_MANIFEST_JSON_V1_BYTES_SHA256"},"bootstrap_source_ref":{"type":"string","pattern":"^intents/[0-9a-f]{64}\\.json$"},"bootstrap_source_byte_length":{"type":"integer","minimum":1},"bootstrap_source_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"bootstrap_raw_member_ref":{"type":"string","pattern":"^legacy-quarantine/(?:active|history|audit)/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.[0-9a-f]{64}\\.original\\.bin$"},"phase":{"enum":["BOOTSTRAP_PREPARED_ACL_ENFORCED","BOOTSTRAP_RAW_WRITTEN","BOOTSTRAP_MANIFEST_WRITTEN","BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN","BOOTSTRAP_TOMBSTONE_WRITTEN","BOOTSTRAP_ACTIVE_CLEARED","ROLLBACK_REQUIRED","ROLLED_BACK"]}},"required":["locator_variant","history_record_type","manifest_ref","manifest_byte_length","manifest_sha256","manifest_digest_input","bootstrap_source_ref","bootstrap_source_byte_length","bootstrap_source_sha256","bootstrap_raw_member_ref","phase"]}},{"if":{"properties":{"locator_variant":{"const":"R1_KEYED_LOCATOR"}},"required":["locator_variant"]},"then":{"properties":{"operation_kind":{"const":"LOCATOR_CLEANUP"},"manifest_ref":{"type":"null"},"manifest_byte_length":{"type":"null"},"manifest_sha256":{"type":"null"},"manifest_digest_input":{"type":"null"},"bootstrap_source_ref":{"type":"null"},"bootstrap_source_byte_length":{"type":"null"},"bootstrap_source_sha256":{"type":"null"},"bootstrap_raw_member_ref":{"type":"null"}},"required":["operation_kind","manifest_ref","manifest_byte_length","manifest_sha256","manifest_digest_input","bootstrap_source_ref","bootstrap_source_byte_length","bootstrap_source_sha256","bootstrap_raw_member_ref"]}},{"if":{"properties":{"operation_kind":{"const":"LOCATOR_CLEANUP"},"locator_variant":{"const":"LEGACY_KEY_INDEPENDENT_LOCATOR"}},"required":["operation_kind","locator_variant"]},"then":{"properties":{"device_ref":{"type":"null"},"archive_fact_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"history_record_type":{"const":"legacy_local_disposition_receipt"},"last_pending_digest_input":{"const":"EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256"},"manifest_ref":{"type":"string","pattern":"^legacy-quarantine/(?:active|history|audit)/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.[0-9a-f]{64}\\.manifest\\.json$"},"manifest_byte_length":{"type":"integer","minimum":1},"manifest_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"manifest_digest_input":{"const":"EXACT_MANIFEST_JSON_V1_BYTES_SHA256"},"bootstrap_source_ref":{"type":"string","pattern":"^intents/[0-9a-f]{64}\\.json$"},"bootstrap_source_byte_length":{"type":"integer","minimum":1},"bootstrap_source_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"bootstrap_raw_member_ref":{"type":"string","pattern":"^legacy-quarantine/(?:active|history|audit)/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.[0-9a-f]{64}\\.original\\.bin$"},"phase":{"enum":["PREPARED_ACL_ENFORCED","HISTORY_WRITTEN","LOCATOR_TOMBSTONE_COMMITTED","CLEARED","ROLLBACK_REQUIRED","ROLLED_BACK"]}},"required":["device_ref","archive_fact_id","history_record_type","last_pending_digest_input","manifest_ref","manifest_byte_length","manifest_sha256","manifest_digest_input","bootstrap_source_ref","bootstrap_source_byte_length","bootstrap_source_sha256","bootstrap_raw_member_ref","phase"]}},{"if":{"properties":{"locator_variant":{"const":"R1_KEYED_LOCATOR"}},"required":["locator_variant"]},"then":{"properties":{"phase":{"enum":["PREPARED_ACL_ENFORCED","HISTORY_WRITTEN","LOCATOR_TOMBSTONE_COMMITTED","CLEARED","ROLLBACK_REQUIRED","ROLLED_BACK"]}},"required":["phase"]}}]}`。
- Opaque fact ID：`{"policy_id":"OS_CSPRNG_OPAQUE_FACT_ID_UNIQUENESS_AND_BINDING","shape":"fresh lowercase RFC4122 UUIDv4 generated from an OS CSPRNG; schema regex alone is insufficient","entropy_requirement":"Fresh full-width UUIDv4 randomness from the OS CSPRNG at the authorized locked journal creation point. No reduction, truncation or deterministic construction.","forbidden_derivation":["raw legacy bytes","raw/canonical digest","canonical_device_key","plaintext K_install","K commitment","device_ref","alias or masked_serial","serial","timestamp","counter or ordinal","hash of any prior fact/journal/manifest","RNG from environment/CLI/user-controlled input"],"domains":{"migration_fact_id":{"roles":["r1 pending provenance","r1 locator provenance","quarantine manifest","migration journal"],"must_all_equal":true},"archive_fact_id":{"roles":["legacy receipt legacy_origin","legacy receipt receipt_provenance","legacy archive manifest","locator cleanup journal","locator tombstone"],"must_all_equal":true}},"creation":"Generate a fresh ID, reserve create-if-absent uniqueness index entry, compare every bound record under the exclusive canonical device lock and one journal. Same ID reuse, duplicate role binding, changed value or cross-domain reuse fails closed.","index":{"schema_ref":"#/opaque_fact_id_index_entry_schema","root":"auth/opaque-fact-id-index","path":"auth/opaque-fact-id-index/<migration_fact_id|archive_fact_id>/<validated-fact-uuid>.json","acl":"current-user ACL-protected internal regular file only","create_if_absent":true,"collision_policy":"Reject deterministic/duplicate IDs. A CSPRNG collision discards the candidate, retries at most 8 fresh OS CSPRNG UUIDv4 values under the lock, then returns INTERNAL_ERROR with zero new output and unchanged existing state.","overwrite_or_replace":false,"release_after_commit":false},"validation":["UUIDv4 exact lowercase shape","source is freshly sampled OS CSPRNG at locked creation","not equal to any digest-derived test candidate","index absent before reserve","all role copies byte/value equal","archive_fact_id present in both receipt copies/manifest/journal/tombstone","migration_fact_id present in pending/locator/manifest/journal","journal and every referenced object retain same value on recovery"],"failure":{"reason_code":"INTERNAL_ERROR","state":"FAIL","exit_code":30,"verified":null,"write_dispatched":false,"observed_transition":false,"pending_effect":"EXISTING_UNCHANGED"},"runtime_boundary":"Randomness provenance and OS CSPRNG behavior require future authorized runtime/fake-root QA; this contract validator tests shape, binding, collision/replay rejection models and cannot prove entropy at runtime."}`；index=`{"title":"ACL-protected opaque fact ID uniqueness index entry","type":"object","additionalProperties":false,"required":["record_type","schema_version","contract_id","fact_domain","fact_id","generation_source","roles","object_refs","object_sha256","journal_id","created_at","never_public"],"properties":{"record_type":{"const":"opaque_fact_id_index_entry"},"schema_version":{"const":"2.1"},"contract_id":{"const":"adbflow-phase1-v2-hardened-r1"},"fact_domain":{"enum":["migration_fact_id","archive_fact_id"]},"fact_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"generation_source":{"const":"OS_CSPRNG_FRESH_UUIDV4_AT_LOCKED_CREATION"},"roles":{"type":"array","minItems":2,"uniqueItems":true,"items":{"type":"string","minLength":1,"pattern":"^[A-Z0-9_]{3,80}$"}},"object_refs":{"type":"array","minItems":2,"uniqueItems":true,"items":{"type":"string","minLength":1,"pattern":"^[A-Za-z0-9._/-]{3,240}$"}},"object_sha256":{"type":"array","minItems":2,"items":{"type":"string","pattern":"^[0-9a-f]{64}$"}},"journal_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"created_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"never_public":{"const":true}},"x-access-boundary":"Current-user ACL-protected internal index only; no CLI, envelope, log, evidence or public read."}`。
- 字节流 digest：`{"policy_id":"NAMED_EXACT_BYTE_STREAMS_NO_RESERIALIZATION_CONFUSION","definitions":{"raw_legacy_member_bytes":"Exact bytes stored in .original.bin, including original whitespace, key order, UTF-8 or escapes; never decoded/re-encoded for digest.","r1_pending_json_v1_bytes":"UTF-8 JSON from json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(',', ':')), no trailing newline; locator digest hashes exactly these committed bytes.","r1_audit_snapshot_json_v1_bytes":"Same canonical UTF-8 JSON rule applied to immutable redacted original_pending object for original_pending_sha256.","migration_journal_v1_bytes":"Same canonical UTF-8 JSON rule for journal exact payload fields, no reserialization of raw legacy member.","manifest_json_v1_bytes":"UTF-8 JSON from json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(',', ':')), no trailing newline; manifest_sha256 and byte_length hash exactly these committed bytes.","locator_json_v1_bytes":"Same canonical JSON rule for committed ACL locator bytes; prepared_locator_sha256 and byte_length use it.","history_record_json_v1_bytes":"Same canonical JSON rule for committed immutable history/audit/receipt bytes; tombstone/cleanup journal use it.","tombstone_json_v1_bytes":"Same canonical JSON rule for committed tombstone bytes; cleanup journal pins it.","proof_json_v1_bytes":"UTF-8 JSON from json.dumps(proof, ensure_ascii=False, sort_keys=True, separators=(',', ':')), no trailing newline; proof_raw_sha256 hashes these committed bytes.","backup_evidence_json_v1_bytes":"Same canonical JSON rule for committed ACL backup evidence bytes; backup_evidence_sha256/length and consumption subject hash use it.","committed_journal_json_v1_bytes":"UTF-8 JSON from json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(',',':')), no trailing newline. The exact committed journal revision bytes are hashed directly; recovery never reserializes a mutable dict to create or compare a journal pin."},"fixture":{"test_only":true,"raw_text_utf8":"{\n  \"record_type\": \"pending_write_intent\",\n  \"note\": \"café\",\n  \"schema_version\": \"2.0\"\n}","raw_byte_length":89,"raw_bytes_sha256":"466a7f68a45aedb020abc8777325b0f162ee559dcaf1cb65ddfcddccc7c44a27","canonical_reserialized_byte_length":76,"canonical_reserialized_sha256":"0932e985b5b1dd82ae48fc59339fa0432ddbeee1037518ead65886ac004357b9","raw_differs_from_canonical_reserialization":true,"partial_write_byte_length":44,"partial_write_sha256":"045e758ef60589488c552725b273d1150123517115745c43f4d8090fd4c92776","partial_write_must_not_match_manifest":true,"frozen_90c_runtime_v1_repro":{"test_only":true,"serializer":"90c state.py atomic_json: ensure_ascii=True, sort_keys=True, separators=(',',':'), ASCII bytes plus final LF","record_fields":["schema_version","canonical_device_key","operation","intent_id","phase","created_at"],"raw_byte_length":255,"raw_bytes_sha256":"f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f","not_pretty":true},"dev_v2_0_contract_fixture_separate":{"test_only":true,"classification":"DEV_CONTRACT_V2_0_SHAPE_NOT_ACTUAL_90C_RUNTIME_OUTPUT","pretty_source_length":696,"pretty_source_sha256":"75bdcad38ee05de24ab0a3f944a344bf05206e6a8995fbefd4584a11d7366fc8","runtime_style_serialized_length":607,"runtime_style_serialized_sha256":"60442633cf67655c157f9e6770e3e8bcdc98f74be3ef32540a354ddb1440bea3","pretty_not_accepted_as_frozen_runtime_artifact":true}},"negative_rules":["noncanonical whitespace and key order must change raw SHA versus canonical reserialization","Unicode text/escape representation is preserved as supplied raw bytes","partial/interrupted write cannot satisfy expected length/hash","digest mismatch is INTERNAL_ERROR before activation/ordinary migration"],"digest_inputs":{"original_record_sha256":"manifest.raw_member_sha256 = SHA-256(exact raw .original.bin member bytes)","original_record_byte_length":"manifest.raw_member_byte_length = exact byte length of .original.bin member","locator_pending_record_sha256":"SHA-256(exact committed r1 pending JSON V1 bytes, no newline)","original_pending_sha256":"SHA-256(canonical UTF-8 JSON V1 of immutable redacted original_pending snapshot, no newline)","manifest_sha256":"SHA-256(exact committed manifest JSON V1 bytes, no newline)","prepared_locator_sha256":"SHA-256(exact committed locator JSON V1 bytes, no newline)","history_record_sha256":"SHA-256(exact committed immutable receipt/audit/history JSON V1 bytes, no newline)","tombstone_sha256":"SHA-256(exact committed tombstone JSON V1 bytes, no newline)","bootstrap_source_sha256":"SHA-256(exact bytes of the original 90c active legacy pending member before copy/clear)","proof_or_evidence_raw_sha256":"SHA-256(exact committed proof/evidence JSON V1 bytes, no newline)","manifest_raw_sha256":"SHA-256(explicit raw manifest bytes supplied from disk, never dict reserialization","history_raw_sha256":"SHA-256(explicit raw history/audit/receipt bytes supplied from disk","tombstone_raw_sha256":"SHA-256(explicit raw tombstone bytes supplied from disk","locator_raw_sha256":"SHA-256(explicit raw locator bytes supplied from disk","backup_evidence_sha256":"SHA-256(exact committed backup evidence JSON V1 bytes, no newline)","journal_raw_sha256":"journal commit pin raw_sha256 = SHA-256(exact supplied committed journal JSON V1 bytes); raw_byte_length is exact supplied byte count"}}`。
- Pre-r1 upgrade proof：`{"title":"ACL-protected closed pre-r1 installation key upgrade proof","type":"object","additionalProperties":false,"required":["record_type","schema_version","contract_id","proof_id","proof_kind","issuer_kind","issuer_binding_digest","actor_binding_digest","state_root_binding_digest","authorization_source","qa_harness_ref","authorization_evidence_sha256","key_byte_length","key_sha256","canonical_device_key_internal","expected_device_ref","expected_existing_keyed_alias","expected_existing_keyed_masked_serial","backup_fact_id","backup_manifest_sha256","backup_manifest_byte_length","protected_consistency_basis","trusted_source_policy_version","verification_result","verification_tool_id","verification_tool_version","verified_at","not_after","single_use","never_public","issuer_anchor_id","backup_source_anchor_id","trust_anchor_registry_id","trust_anchor_registry_sha256","backup_source_binding_digest"],"properties":{"record_type":{"const":"pre_r1_key_upgrade_proof"},"schema_version":{"const":"2.1"},"contract_id":{"const":"adbflow-phase1-v2-hardened-r1"},"proof_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"proof_kind":{"enum":["TRUSTED_BACKUP_SOURCE","PROTECTED_CANONICAL_CONSISTENCY"]},"issuer_kind":{"enum":["STATE_ROOT_OWNER","AUTHORIZED_QA_HARNESS_OPERATOR","AUTHORIZED_BL03_MIGRATION_SOURCE"]},"issuer_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"actor_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"state_root_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"authorization_source":{"enum":["REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP","AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE","REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY"]},"qa_harness_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"}]},"authorization_evidence_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"key_byte_length":{"const":32},"key_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"canonical_device_key_internal":{"type":"string","pattern":"^[0-9a-f]{64}$"},"expected_device_ref":{"type":"string","pattern":"^[0-9a-f]{64}$"},"expected_existing_keyed_alias":{"type":"string","pattern":"^device-[0-9a-f]{10}$"},"expected_existing_keyed_masked_serial":{"type":"string","pattern":"^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$"},"backup_fact_id":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"}]},"backup_manifest_sha256":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{64}$"}]},"backup_manifest_byte_length":{"anyOf":[{"type":"null"},{"type":"integer","minimum":1}]},"protected_consistency_basis":{"anyOf":[{"type":"null"},{"const":"EXISTING_PROTECTED_KEYED_ALIAS_MASK_AND_DEVICE_REF_MATCH"}]},"trusted_source_policy_version":{"const":"r1-authorized-upgrade-proof.v1"},"verification_result":{"const":"VERIFIED_MATCH"},"verification_tool_id":{"const":"adbflow.protected.pre_r1_key_proof"},"verification_tool_version":{"const":"r1"},"verified_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"not_after":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"single_use":{"const":true},"never_public":{"const":true},"issuer_anchor_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"backup_source_anchor_id":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"}]},"trust_anchor_registry_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"trust_anchor_registry_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"backup_source_binding_digest":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^[0-9a-f]{64}$"}]}},"allOf":[{"if":{"properties":{"issuer_kind":{"const":"STATE_ROOT_OWNER"}},"required":["issuer_kind"]},"then":{"properties":{"authorization_source":{"enum":["REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY"]},"qa_harness_ref":{"type":"null"}},"required":["authorization_source","qa_harness_ref"]}},{"if":{"properties":{"issuer_kind":{"const":"AUTHORIZED_QA_HARNESS_OPERATOR"}},"required":["issuer_kind"]},"then":{"properties":{"authorization_source":{"const":"QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP"},"qa_harness_ref":{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"}},"required":["authorization_source","qa_harness_ref"]}},{"if":{"properties":{"issuer_kind":{"const":"AUTHORIZED_BL03_MIGRATION_SOURCE"}},"required":["issuer_kind"]},"then":{"properties":{"authorization_source":{"const":"AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE"},"qa_harness_ref":{"type":"null"}},"required":["authorization_source","qa_harness_ref"]}},{"if":{"properties":{"proof_kind":{"const":"TRUSTED_BACKUP_SOURCE"}},"required":["proof_kind"]},"then":{"properties":{"backup_fact_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"backup_manifest_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"backup_manifest_byte_length":{"type":"integer","minimum":1},"protected_consistency_basis":{"type":"null"},"backup_source_anchor_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"backup_source_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"}},"required":["backup_fact_id","backup_manifest_sha256","backup_manifest_byte_length","protected_consistency_basis","backup_source_anchor_id","backup_source_binding_digest"]}},{"if":{"properties":{"proof_kind":{"const":"PROTECTED_CANONICAL_CONSISTENCY"}},"required":["proof_kind"]},"then":{"properties":{"backup_fact_id":{"type":"null"},"backup_manifest_sha256":{"type":"null"},"backup_manifest_byte_length":{"type":"null"},"protected_consistency_basis":{"const":"EXISTING_PROTECTED_KEYED_ALIAS_MASK_AND_DEVICE_REF_MATCH"},"authorization_source":{"const":"REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY"},"issuer_kind":{"const":"STATE_ROOT_OWNER"},"backup_source_anchor_id":{"type":"null"},"backup_source_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"}},"required":["backup_fact_id","backup_manifest_sha256","backup_manifest_byte_length","protected_consistency_basis","authorization_source","issuer_kind","backup_source_anchor_id","backup_source_binding_digest"]}},{"if":{"properties":{"proof_kind":{"const":"TRUSTED_BACKUP_SOURCE"}},"required":["proof_kind"]},"then":{"properties":{"issuer_kind":{"enum":["STATE_ROOT_OWNER","AUTHORIZED_QA_HARNESS_OPERATOR","AUTHORIZED_BL03_MIGRATION_SOURCE"]},"backup_source_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"}},"required":["backup_source_binding_digest"]},"required":["issuer_kind"]}]}`。
- Migration backup evidence：`{"title":"ACL-protected closed verified durable backup evidence for explicit legacy migration","type":"object","additionalProperties":false,"required":["record_type","schema_version","contract_id","evidence_id","issuer_kind","issuer_binding_digest","actor_binding_digest","state_root_binding_digest","authorization_source","qa_harness_ref","authorization_evidence_sha256","backup_fact_id","backup_source_kind","backup_source_binding_digest","backup_manifest_sha256","backup_manifest_byte_length","subject_intent_id","subject_contract_id","subject_schema_version","subject_original_bytes_sha256","subject_original_byte_length","verification_result","verification_tool_id","verification_tool_version","verified_at","not_after","single_use","never_public","backup_source_anchor_id","trust_anchor_registry_id","trust_anchor_registry_sha256","issuer_anchor_id"],"properties":{"record_type":{"const":"migration_backup_evidence"},"schema_version":{"const":"2.1"},"contract_id":{"const":"adbflow-phase1-v2-hardened-r1"},"evidence_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"issuer_kind":{"enum":["STATE_ROOT_OWNER","AUTHORIZED_QA_HARNESS_OPERATOR"]},"issuer_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"actor_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"state_root_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"authorization_source":{"enum":["REAL_STATE_ROOT_OWNER_DURABLE_BACKUP","QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"]},"qa_harness_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"}]},"authorization_evidence_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"backup_fact_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"backup_source_kind":{"enum":["OWNER_TRUSTED_DURABLE_BACKUP","QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE"]},"backup_source_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"backup_manifest_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"backup_manifest_byte_length":{"type":"integer","minimum":1},"subject_intent_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"subject_contract_id":{"const":"adbflow-phase1-v2-hardened"},"subject_schema_version":{"enum":["2.0","1.0"]},"subject_original_bytes_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"subject_original_byte_length":{"type":"integer","minimum":1},"verification_result":{"const":"VERIFIED_DURABLE_BACKUP_MATCH"},"verification_tool_id":{"const":"adbflow.protected.migration_backup_verify"},"verification_tool_version":{"const":"r1"},"verified_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"not_after":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"single_use":{"const":true},"never_public":{"const":true},"backup_source_anchor_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"trust_anchor_registry_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"trust_anchor_registry_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"issuer_anchor_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"}},"allOf":[{"if":{"properties":{"issuer_kind":{"const":"STATE_ROOT_OWNER"}},"required":["issuer_kind"]},"then":{"properties":{"authorization_source":{"const":"REAL_STATE_ROOT_OWNER_DURABLE_BACKUP"},"qa_harness_ref":{"type":"null"},"backup_source_kind":{"const":"OWNER_TRUSTED_DURABLE_BACKUP"}},"required":["authorization_source","qa_harness_ref","backup_source_kind"]}},{"if":{"properties":{"issuer_kind":{"const":"AUTHORIZED_QA_HARNESS_OPERATOR"}},"required":["issuer_kind"]},"then":{"properties":{"authorization_source":{"const":"QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"},"qa_harness_ref":{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"},"backup_source_kind":{"const":"QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE"}},"required":["authorization_source","qa_harness_ref","backup_source_kind"]}}]}`。
- QA-84D-02 key-free bootstrap：`{"policy_id":"QA84D_02_EXPLICIT_KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION","entry":{"name":"ADBFLOW_PROTECTED_KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION_ENTRY","public_adb_operation":false,"in_14_operations_or_exit_catalog":false,"accepts_user_path":false,"explicit_local_selection":true,"confirmation_channel":"REQUIRED_VALUELESS_EXPLICIT_BOOTSTRAP_CONFIRMATION","allowed_actors":["STATE_ROOT_OWNER","AUTHORIZED_QA_HARNESS_OPERATOR with nonempty matching task_<hex> harness binding"],"not_available_through":["startup","ordinary intent.list/read/stat","auth update","ordinary write","ordinary read-only recovery check","automatic background task"],"inputs":["stored canonical lowercase player intent UUID","explicit protected bootstrap confirmation","authorization evidence"],"no_dependency_on":["raw serial","K_install","K commitment","device_ref","transport","network","Popen","target write"]},"start_state":{"required":["exact frozen 90c runtime IntentStore schema_version 1.0 six-field active pending in atomic_json compact ASCII sorted JSON plus LF bytes at authoritative intents/<64hex>.json","no K_install or unavailable K_install","no existing r1/legacy internal locator required for bootstrap","no bootstrap quarantine/manifest/receipt/tombstone yet","unique strict frozen-runtime legacy registry record for stored intent UUID"],"effective_valid_K_present":"Do not use bootstrap; require explicit authorized migration path instead.","lookup":"ACL root internal safe enumeration/index only from explicitly allowed 90c legacy active locations. No user path, serial lookup, K rederive or device_ref fabrication.","path_checks":["root-confined canonical state root","current-user ACL","regular file","no symlink/junction/reparse/hardlink/alternate stream","filename/path allowed by frozen 90c legacy location","pre/post link checks"],"strict_record_validation":"Closed 2.0 schema, canonical UUID match, intent unique; generic/MAP/key-slice original_device is preserved only internally as untrusted and never promoted or trusted.","failures":["authorization/actor/task mismatch","UUID absent or nonunique","duplicate registry/ambiguous active match","path escape/link/ACL failure","raw byte tamper","incomplete write","lock/epoch/auth inconsistency","K unexpectedly valid"],"failure_outcome":{"reason_code":"INTERNAL_ERROR","state":"FAIL","exit_code":30,"verified":null,"write_dispatched":false,"observed_transition":false,"pending_effect":"EXISTING_UNCHANGED"},"frozen_schema_ref":"#/frozen_90c_runtime_pending_intent_schema","authoritative_active_path":"intents/<canonical-device-key-internal>.json","separate_dev_v2_rule":"Fourteen-field schema 2.0 contract fixtures are a separate dev/contract shape used only by explicit versioned migration conditions; a pretty handwritten or runtime-style serialization of that shape is not an actual frozen 90c runtime artifact and cannot enter bootstrap."},"transaction":{"lock":"exclusive canonical device lock derived from stored internal canonical record plus consistent current epoch/auth where present","journal_schema_ref":"#/locator_cleanup_journal_schema","journal_operation_kind":"KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION","normal_preexisting_locator_rule":"Ordinary operations still refuse missing/uninitialized locator and never auto-bootstrap. Only this explicit authorized entry may create the initially missing ACL legacy locator variant, exact raw member/manifest/journal/receipt/tombstone in one recoverable transaction.","phases":["BOOTSTRAP_PREPARED_ACL_ENFORCED","BOOTSTRAP_RAW_WRITTEN","BOOTSTRAP_MANIFEST_WRITTEN","BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN","BOOTSTRAP_TOMBSTONE_WRITTEN","BOOTSTRAP_ACTIVE_CLEARED"],"order":["persist and fsync exact raw .original.bin and verify length/hash","persist and verify independent manifest and pin exact manifest bytes","persist ACL legacy locator and canonical-free receipt/journal pins","persist tombstone/journal closure pins","clear active 90c legacy pending slot only after every pinned output is durable and reverified"],"no_early_clear":true,"no_r1_output":["no r1 pending","no r1 audit","no fabricated device_ref","no trusted original_device","no Popen/write"],"interruption":"Any failure before active clear retains original active legacy facts and recoverable journal; partial raw/manifest/locator/receipt/tombstone is never treated as normal state.","fact_id":"archive_fact_id follows OS-CSPRNG UUIDv4 uniqueness/binding policy in receipt both copies, manifest, journal and tombstone.","journal_commit_pin_schema_ref":"#/journal_commit_pin_schema","raw_journal_pin_rule":"Every committed bootstrap journal phase carries exact journal bytes plus an immutable committed_journal_pin; resume/rollback receive supplied raw bytes and pin and validate before transition. Do not derive pinned journal bytes by reserializing a mutated dict."},"recovery":{"only_actor":"same authorized owner or task-bound QA operator that authored the journal","explicit_rerun_or_rollback":true,"idempotent":true,"must_verify":["journal id and all output byte pins","raw original length/hash/ref","manifest byte length/hash/ref","locator byte length/hash/ref","receipt byte length/hash/ref","tombstone byte length/hash/ref","archive_fact_id equality","actor/task/root/evidence","epoch","active slot and rename/disk ambiguity"],"forbid":["double disposition","overwrite raw/manifest/receipt/tombstone","fact loss","silent auto recovery","clearing active before output verification","new write/Popen"],"lock_busy":"DEVICE_LOCKED; never steal or overwrite"},"same_user_boundary":"Same-OS-user replacement of ACL state remains outside the ACL threat model; bootstrap does not claim protection from such compromise.","oracle_preflight_model":{"model_scope":"IN_MEMORY_CONTRACT_ORACLE_ONLY_NOT_RUNTIME_FILESYSTEM_PROOF","snapshot_record_type":"bootstrap_acl_filesystem_snapshot","snapshot_purpose":"KEY_FREE_LEGACY_BOOTSTRAP_PREFLIGHT","root_selection":"EXPLICIT_CURRENT_USER_ACL_STATE_ROOT","user_path_input_mode":"REJECTED_NO_USER_PATH","enumeration_roots":["intents"],"required_open_checks":["NO_FOLLOW_OPEN","PRE_POST_FILE_ID_MATCH","ROOT_CONFINED_HANDLE"],"required_entry_identity":{"entry_kind":"regular_file","acl_principal":"CURRENT_USER","acl_posture":"CURRENT_USER_ONLY_PROTECTED","reparse_tag":0,"handle_link_count":1,"alternate_stream_count":0,"handle_identity":"PRE_POST_MATCH"},"allowed_bootstrap_installation_states":["KEY_ABSENT_OR_UNAVAILABLE_NO_R1_FOOTPRINT"],"valid_key_forbidden_bootstrap_state":"VALID_EXACT32_KEY_PLUS_VERIFIED_COMMITMENT","ambiguous_state_failure":"bootstrap installation key/commitment/r1-footprint state ambiguous or corrupt","forbid_authorization_placeholder":["bare key_valid boolean","bare locator_present boolean","bare quarantine_present boolean","bare path/ACL/symlink/hardlink booleans","user-supplied path"],"runtime_schema_version":"1.0","runtime_field_set":["schema_version","canonical_device_key","operation","intent_id","phase","created_at"],"runtime_serializer":"json.dumps(ensure_ascii=True,sort_keys=True,separators=(',',':')) ASCII + LF"}}`。
- QA-84D-03 runtime provenance gate：`{"policy_id":"QA84D_03_RUNTIME_PROVENANCE_NOT_SCHEMA_SHAPE","status":"MANDATORY_FUTURE_AUTHORIZED_RUNTIME_AND_FAKE_ROOT_QA_GATE_NOT_CLAIMED_BY_THIS_CANDIDATE","rule":"A regex/shape match never proves trusted keyed identity. Runtime must verify provenance, correct per-install HMAC domain, original protected keyed metadata and matching device_ref before any trusted output, arm or write.","trusted_authorization_conditions":["persisted/authenticated r1 keyed metadata from correct auth/authority-map.key domain","device_ref recomputed and equal","alias and masked_serial derived from that metadata not merely matching shape","no process-temporary, unsalted, MAP or generic origin"],"inventory_placeholder":{"allowed":true,"trusted":false,"device_ref_must_be_null":true,"forbidden_combinations":["[REDACTED] or [REDACTED_MAP_...] or process-temporary alias/mask together with nonnull device_ref","placeholder + keyed-looking shape treated as trusted","placeholder admitted as original_device for arm/Popen/write/state/intent persistence"]},"forbidden_equivalence":"placeholder plus trusted-looking ref or alias is never evidence of trusted identity","runtime_must_reject_before":["trusted public auth output","original_device assignment","pending arm","Popen","target write","persistent keyed metadata"],"qa_required_cases":["inventory MAP/generic placeholder has device_ref=null and does not authorize arm/write","forged alias pattern with wrong HMAC domain rejected","trusted-looking shape without protected provenance rejected","valid owner keyed metadata positive control","placeholder and nonnull trusted ref co-occurrence rejected","public auth only shape regex cannot substitute runtime HMAC verification"]}`。
- F1 configured trust anchors：`{"policy_id":"F1_CONFIGURED_ANCHORS_NOT_SELF_REPORTED_DIGESTS","configured_registry_path":"auth/trust-anchors.registry.json","registry_schema_ref":"#/configured_trust_anchor_registry_schema","registry_integrity":"Registry ID, raw bytes length/SHA256 and role entries are loaded from independently configured ACL/internal composition state and pinned by journal/proof/evidence. It is never supplied by the proof itself or inferred from a self-reported digest.","anchor_requirements":["nonzero configured issuer/source binding digest","entry ACTIVE at verification/use timestamp","anchor_kind exact ISSUER or BACKUP_SOURCE","actor kind/authorization source/QA task exact match","backup source kind exact match","registry ID/raw digest equals pinned configured value"],"allowed_issuer_roles":{"PRE_R1_UPGRADE":["STATE_ROOT_OWNER trusted-backup or protected-canonical","AUTHORIZED_QA_HARNESS_OPERATOR task-bound backup","AUTHORIZED_BL03_MIGRATION_SOURCE authorized BL03 backup"],"MIGRATION_BACKUP":["STATE_ROOT_OWNER durable-backup","AUTHORIZED_QA_HARNESS_OPERATOR task-bound harness backup"]},"forbidden":["zero or arbitrary self-asserted issuer/source digest","anchor supplied only inside proof/evidence","anchor ID not found in configured registry","retired or outside active_from/active_until anchor","wrong actor/source/task for anchor role","source anchor reuse for issuer or vice versa"],"failure":{"reason_code":"INTERNAL_ERROR","state":"FAIL","exit_code":30,"verified":null,"write_dispatched":false,"observed_transition":false,"pending_effect":"EXISTING_UNCHANGED"},"runtime_boundary":"Registry configuration/OS ACL enforcement is future authorized runtime/QA evidence; this candidate closes schema and executable oracle comparison only.","oracle_api_contract":{"standalone_and_integrated_parameter_mode":"ALL_REQUIRED_NO_DEFAULTS_NO_WEAK_STANDALONE_MODE","required_trust_inputs":["registry","registry_bytes","expected_registry_id","expected_registry_sha256"],"required_actor_inputs":["expected_actor_kind","expected_actor_binding","expected_root_binding","expected_qa_harness_ref","expected_authorization_token"],"mutation_or_tamper_rule":"Changing a proof/evidence/authorization actor, root, upstream authorization hash, configured anchor or registry while retaining valid shapes must fail when compared with caller-supplied expected inputs; omitting any required expected input raises before acceptance.","closed_schema_gate":"Every standalone and integrated authorization, proof, backup, consumption and provisioning/bootstrap main entry validates the complete closed JSON Schema for every supplied record before returning a success summary or performing a semantic/state transition.","schema_failure_rule":"Additional property, missing required field, invalid type/pattern/enum/const/conditional, malformed RFC3339 timestamp, fractional seconds beyond 6 digits, out-of-range UTC normalization, invalid epoch pair or time order fails closed with zero transition/zero success summary.","schema_array_items_rule":"The shared closed-schema checker recursively validates every array item against its items schema, including nested arrays and objects, and enforces every supported type/required/additionalProperties/pattern/enum/const/numeric/conditional constraint on every item.","registry_sibling_validation":"oracle_anchor_lookup validates the complete configured registry closed schema and every sibling entry, not only the selected anchor. Any missing or extra field, invalid UUID/kind, zero binding digest, invalid active window or duplicate anchor_id blocks authorization, proof/evidence, consumption, provisioning, migration, cleanup and bootstrap before any transition.","schema_numeric_instance_scope":"Numeric keywords minimum/maximum/exclusiveMinimum/exclusiveMaximum/multipleOf apply only to numeric JSON instances and never to boolean or null. Null is governed by the field's nullable type and conditional schema: UNINITIALIZED_VERIFIED with epoch_pin=null is valid, while PINNED with null is rejected.","cross_record_timestamp_rule":"All timestamp identity/binding/order checks across journals, consumption records, backup evidence, migrated pending facts and cleanup history compare normalized UTC microsecond instants. Literal string inequality is never used for timestamp equality; raw pins still cover exact original bytes."}}`；registry=`{"title":"ACL/config-separated configured trust-anchor registry; not self-reported by proof","type":"object","additionalProperties":false,"required":["record_type","schema_version","contract_id","registry_id","registry_version","configured_at","configured_by","source_binding_digest","entries","never_public"],"properties":{"record_type":{"const":"configured_trust_anchor_registry"},"schema_version":{"const":"2.1"},"contract_id":{"const":"adbflow-phase1-v2-hardened-r1"},"registry_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"registry_version":{"const":"r1"},"configured_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"configured_by":{"enum":["STATE_ROOT_OWNER","AUTHORIZED_QA_HARNESS_OPERATOR"]},"source_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"entries":{"type":"array","minItems":1,"uniqueItems":true,"items":{"type":"object","additionalProperties":false,"required":["anchor_id","anchor_kind","anchor_binding_digest","allowed_actor_kind","allowed_authorization_source","qa_harness_ref","backup_source_kind","active_from","active_until","status","never_public"],"properties":{"anchor_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"anchor_kind":{"enum":["ISSUER","BACKUP_SOURCE"]},"anchor_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"allowed_actor_kind":{"enum":["STATE_ROOT_OWNER","AUTHORIZED_QA_HARNESS_OPERATOR","AUTHORIZED_BL03_MIGRATION_SOURCE"]},"allowed_authorization_source":{"enum":["REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION","REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY","REAL_STATE_ROOT_OWNER_DURABLE_BACKUP","QA_TASK_OPERATOR_AUTHORIZED_HARNESS","QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP","QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP","AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE"]},"qa_harness_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"}]},"backup_source_kind":{"anyOf":[{"type":"null"},{"enum":["OWNER_TRUSTED_DURABLE_BACKUP","QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE","AUTHORIZED_BL03_TRUSTED_BACKUP_SOURCE"]}]},"active_from":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"active_until":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"status":{"enum":["ACTIVE","RETIRED"]},"never_public":{"const":true}}}},"never_public":{"const":true}},"x-access-boundary":"Independently configured ACL/internal registry. Proofs and evidence may identify an anchor ID but never establish or replace the registry or its bindings.","x-entry-validation-rule":"Every entry, selected or sibling, must satisfy this closed item schema. anchor_id values must be registry-wide unique, anchor_binding_digest must be nonzero, and active_from must be strictly before active_until. The oracle validates all entries before returning any selected anchor digest."}`。
- F1 strict time：`{"policy_id":"F1_STRICT_RFC3339_AND_BOUNDARIES","format":"strict RFC3339 timestamp with date, T/t, seconds, optional fraction of 1-6 digits, and Z/z or explicit numeric timezone offset; offsets are parsed and normalized to the same UTC instant before all ordering and boundary comparisons; malformed, naive, over-precision (7+ fractional digits) or out-of-range timestamps rejected","validity":"verified_at <= now < not_after; not_after must be strictly after verified_at. Equality at verified_at is allowed; equality at not_after is expired; future verified_at and already expired are rejected.","anchor_window":"configured anchor active_from <= now < active_until and anchor status ACTIVE","consumed_at":"verified_at <= consumed_at < not_after and consumed_at is compared under the locked clock","no_magic_now":"No single numeric cutoff or nonempty-only timestamp check may substitute parsing and ordering.","failure":{"reason_code":"INTERNAL_ERROR","state":"FAIL","exit_code":30,"verified":null,"write_dispatched":false,"observed_transition":false,"pending_effect":"EXISTING_UNCHANGED"},"pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$","fractional_seconds":"Optional dot followed by exactly 1 to 6 ASCII digits; absent fraction means zero microseconds; 7 or more fractional digits are rejected and never truncated; all comparisons use the parsed microsecond-exact UTC instant.","instant_precision":"Microsecond-exact after parsing and UTC normalization; verified_at <= consumed_at, verified_at < not_after, now windows, anchor active_from/active_until and journal created_at/updated_at all compare normalized parsed instants.","utc_normalization_range":"Normalized UTC instant must remain within [0001-01-01T00:00:00Z, 9999-12-31T23:59:59.999999Z]; boundary offsets that would overflow year 0000 or 10000 are rejected as controlled failures, never leaking OverflowError.","cross_record_binding":"Timestamp identity, binding and ordering across records compare parsed UTC microsecond instants after raw bytes/SHA pins and closed schema pass; raw bytes retain original timestamp spellings and are never normalized or rewritten."}`；append-only consumption=`{"policy_id":"F1_APPEND_ONLY_SINGLE_USE_CONSUMPTION","ledger_path":"auth/trust-consumption/<validated-subject-uuid>.json","create_if_absent":true,"append_only":true,"delete_or_overwrite":false,"commit_point":"Consumption record is durably created/fsynced under the operation lock before K upgrade or migration active switch; same journal pins its event ID, exact raw bytes length/SHA and consumed_at.","replay":"Any later new journal with same proof/evidence subject fails closed even if prior journal rolled back, was removed or a new registry/anchor is configured. Rollback never releases consumption.","same_journal_retry":"Explicit idempotent rerun of the same journal and same subject accepts only the existing exact consumption record; it never creates a second event or rewrites consumed_at.","time":"consumed_at is strict RFC3339 with timezone and at most 6 fractional digits; compared at microsecond-exact precision under the locked UTC clock with verified_at<=consumed_at<not_after and configured anchor active window.","failure":{"reason_code":"INTERNAL_ERROR","state":"FAIL","exit_code":30,"verified":null,"write_dispatched":false,"observed_transition":false,"pending_effect":"EXISTING_UNCHANGED"},"journal_pins":["proof journal pins proof ID/exact bytes digest, proof consumption event ID/exact bytes length+SHA256/consumed_at","migration journal pins backup evidence ID/exact bytes length+SHA256, consumption event ID/exact bytes length+SHA256/consumed_at","both operation journals pin authorization evidence exact bytes length+SHA256 and configured trust-anchor registry ID/exact digest"],"fresh_decision_subject_raw":"A fresh consumption decision requires explicit exact subject_raw bytes and rejects omitted, None, wrong-length or wrong-digest bytes before returning NEW_SUBJECT_CONSUMED. An idempotent same-journal replay may pass subject_raw=None only after closed-schema, immutable pin and authorization checks confirm the candidate exactly equals the existing consumption record."}`，record=`{"title":"ACL append-only single-use proof/evidence consumption record","type":"object","additionalProperties":false,"required":["record_type","schema_version","contract_id","consumption_event_id","subject_kind","subject_id","subject_raw_byte_length","subject_raw_sha256","subject_digest_input","journal_id","operation_kind","consumed_at","actor_kind","actor_binding_digest","state_root_binding_digest","qa_harness_ref","authorization_evidence_sha256","trust_anchor_registry_id","trust_anchor_registry_sha256","rollback_releases_consumption","never_public","actor_trust_anchor_id"],"properties":{"record_type":{"const":"trust_consumption_record"},"schema_version":{"const":"2.1"},"contract_id":{"const":"adbflow-phase1-v2-hardened-r1"},"consumption_event_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"subject_kind":{"enum":["PRE_R1_KEY_UPGRADE_PROOF","MIGRATION_BACKUP_EVIDENCE"]},"subject_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"subject_raw_byte_length":{"type":"integer","minimum":1},"subject_raw_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"subject_digest_input":{"const":"EXACT_PROOF_OR_EVIDENCE_JSON_V1_BYTES_SHA256"},"journal_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"operation_kind":{"enum":["R1_KEY_COMMITMENT_UPGRADE","LEGACY_2_0_MIGRATION"]},"consumed_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"actor_kind":{"enum":["STATE_ROOT_OWNER","AUTHORIZED_QA_HARNESS_OPERATOR","AUTHORIZED_BL03_MIGRATION_SOURCE"]},"actor_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"state_root_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"qa_harness_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"}]},"authorization_evidence_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"trust_anchor_registry_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"trust_anchor_registry_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"rollback_releases_consumption":{"const":false},"never_public":{"const":true},"actor_trust_anchor_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"}},"x-access-boundary":"ACL internal only; create-if-absent path auth/trust-consumption/<subject_id>.json, immutable append-only, never deleted or overwritten by rollback."}`。
- F4 cleanup cross products：`{"policy_id":"F4_EXHAUSTIVE_CLEANUP_JOURNAL_CROSS_PRODUCT","allowed":[{"operation_kind":"LOCATOR_CLEANUP","locator_variant":"R1_KEYED_LOCATOR","phases":["PREPARED_ACL_ENFORCED","HISTORY_WRITTEN","LOCATOR_TOMBSTONE_COMMITTED","CLEARED","ROLLBACK_REQUIRED","ROLLED_BACK"],"manifest_and_bootstrap_pins":"NULL"},{"operation_kind":"LOCATOR_CLEANUP","locator_variant":"LEGACY_KEY_INDEPENDENT_LOCATOR","phases":["PREPARED_ACL_ENFORCED","HISTORY_WRITTEN","LOCATOR_TOMBSTONE_COMMITTED","CLEARED","ROLLBACK_REQUIRED","ROLLED_BACK"],"manifest_and_bootstrap_pins":"REQUIRED_NONNULL"},{"operation_kind":"KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION","locator_variant":"LEGACY_KEY_INDEPENDENT_LOCATOR","phases":["BOOTSTRAP_PREPARED_ACL_ENFORCED","BOOTSTRAP_RAW_WRITTEN","BOOTSTRAP_MANIFEST_WRITTEN","BOOTSTRAP_LOCATOR_RECEIPT_WRITTEN","BOOTSTRAP_TOMBSTONE_WRITTEN","BOOTSTRAP_ACTIVE_CLEARED","ROLLBACK_REQUIRED","ROLLED_BACK"],"manifest_and_bootstrap_pins":"REQUIRED_NONNULL"}],"forbidden_cross_products":["LOCATOR_CLEANUP + LEGACY + bootstrap-only phase","LOCATOR_CLEANUP + LEGACY + nullable manifest/source/raw pins","KEY_FREE_BOOTSTRAP + R1_KEYED_LOCATOR","LOCATOR_CLEANUP + R1 + any nonnull manifest/bootstrap pin","BOOTSTRAP + ordinary-only phase without bootstrap prefix except explicit rollback"],"history_variant_mapping":[{"locator_variant":"R1_KEYED_LOCATOR","history_record_type":["local_disposition_audit","pending_write_intent"],"history_record_sha256":"EXACT_COMMITTED_HISTORY_RECORD_JSON_V1_BYTES_SHA256","last_pending_digest_input":"EXACT_R1_PENDING_JSON_V1_BYTES_SHA256"},{"locator_variant":"LEGACY_KEY_INDEPENDENT_LOCATOR","history_record_type":["legacy_local_disposition_receipt"],"history_record_sha256":"EXACT_COMMITTED_HISTORY_RECORD_JSON_V1_BYTES_SHA256","last_pending_digest_input":"EXACT_RAW_LEGACY_MEMBER_BYTES_SHA256"}],"exact_byte_pin_rule":"Cleanup/recovery receives exact raw tombstone/history/last-pending/locator/manifest/auth-evidence bytes. It computes SHA256 and length over those bytes and compares immutable journal pins before any phase decision or idempotent return; parsed dict reserialization is never accepted as evidence.","journal_commit_pin_schema_ref":"#/journal_commit_pin_schema","raw_journal_pin_required":true,"raw_journal_pin_rule":"Every cleanup/bootstrap committed journal revision is supplied as exact raw bytes with its immutable committed_journal_pin; recovery validates raw length/SHA, parsed equality, canonical bytes, closed schema, epoch/time, relationships and phase before any transition or idempotent return."}`。
- Legacy 迁移/恢复授权与 journal：`{"default":"EXPLICIT_LOCAL_OPERATOR_SELECTION_ONLY_NEVER_AUTOMATIC","real_root_actor":"state-root OS owner or locally authorized state-root operator","qa_temp_root_actor":"authorized QA harness task operator on an explicitly task-bound fake/temporary root","protected_entry":{"name":"ADBFLOW_PROTECTED_LOCAL_LEGACY_RECOVERY_ENTRY","public_adb_operation":false,"in_14_operations_or_exit_catalog":false,"accepts_user_path":false,"path_rule":"Path arguments are global INVALID_REQUEST with zero state; only composition-selected canonical state root and fixed validated relative member names are used.","requires":["explicit local confirmation","closed local_operator_authorization_evidence with exact actor/source/task binding","exclusive canonical device lock","consistent auth/epoch","unique strict legacy record and unique locator","valid K_install plus approved matching commitment","closed migration_backup_evidence VERIFIED_DURABLE_BACKUP_MATCH, trusted source, unexpired single-use and bound subject raw bytes"],"not_available_through":["startup","ordinary intent.list/read/stat","auth update","dispose/restore read","ordinary write","ordinary recovery read"]},"journal":{"schema_ref":"#/legacy_migration_journal_schema","required_for_every_migration_or_recovery":true,"incomplete_journal_ordinary_operation_result":"INTERNAL_ERROR/FAIL/30/verified=null with existing state byte-unchanged","auto_resume":false,"auto_rollback":false,"journal_commit_pin_schema_ref":"#/journal_commit_pin_schema","raw_journal_pin_required":true,"no_reserialized_self_pin":"Recovery hashes supplied committed journal raw bytes and verifies exact pin plus closed schema before phase decisions; it never reserializes a mutated dict to self-certify."},"recovery":{"authorized_actor":"Only the same state-root owner/task authorization that authored the journal may explicitly rerun or roll back.","must_verify":["journal exact bytes and idempotency key","actor/kind/root/task/evidence bindings","source raw length/hash","manifest exact committed byte length/SHA256 pinned before commit","pending/locator exact JSON V1 byte length/SHA256","verified backup evidence ID/exact bytes/status/not_after","migration_fact_id equality across pending/locator/manifest/journal","epoch","current disk phase incl rename/active-slot ambiguity"],"idempotent":true,"forbid":["double migration","overwrite raw quarantine member/manifest","fact loss","fingerprint a new K","new Popen/write"],"phase_compare":"Recovery recomputes every pinned input/output/evidence byte digest and compares it with the immutable journal before any resume or rollback; a self-consistent rewritten artifact does not match the committed pin and fails closed."},"crash_phases":[{"phase":"PREPARED_ACL_ENFORCED","disk_possible":"ACL metadata/journal only","normal_operation":"FAIL_CLOSED","allowed":"same authorized explicit recovery/rollback"},{"phase":"QUARANTINE_RAW_WRITTEN","disk_possible":"raw member partial or complete; manifest not committed","normal_operation":"FAIL_CLOSED","allowed":"same authorized explicit verify length/hash then complete or rollback; no auto repair"},{"phase":"QUARANTINE_MANIFEST_WRITTEN","disk_possible":"raw member + manifest, no r1 output","normal_operation":"FAIL_CLOSED","allowed":"same authorized explicit resume or rollback"},{"phase":"MIGRATION_PENDING_WRITTEN","disk_possible":"r1 pending without locator","normal_operation":"FAIL_CLOSED_ORPHAN","allowed":"same authorized explicit idempotent locator commit or rollback"},{"phase":"LOCATOR_WRITTEN","disk_possible":"pending + locator, old active still present","normal_operation":"FAIL_CLOSED_DUPLICATE","allowed":"same authorized explicit switch/rollback; never double migrate"},{"phase":"ACTIVE_SWITCHED","disk_possible":"old/new active slot removal or rename ambiguity after disk-full or interrupted replace","normal_operation":"FAIL_CLOSED_UNTIL_JOURNAL_CHECK","allowed":"same authorized explicit inspect both paths against journal pins, require exactly one committed active representation, finish clear or rollback; no double migration"},{"phase":"ROLLBACK_REQUIRED","disk_possible":"complete original plus partial new artifacts","normal_operation":"FAIL_CLOSED","allowed":"same authorized rollback only, idempotent"}],"backup_evidence_schema_ref":"#/migration_backup_evidence_schema","configured_trust_anchor_policy_ref":"#/trust_anchor_policy","consumption_policy_ref":"#/trust_consumption_policy","backup_consumption_required":true,"record_version_dispatch":{"ACTUAL_FROZEN_90C_RUNTIME_V1":{"source_schema_version":"1.0","source_record_type":"frozen_90c_runtime_intent_v1","strict_fields":["schema_version","canonical_device_key","operation","intent_id","phase","created_at"],"raw_serializer":"compact ASCII sorted JSON + LF","projection_policy_ref":"#/frozen_90c_v1_migration_projection","must_not_require":"fourteen-field schema 2.0 fields"},"DEV_CONTRACT_V2_0":{"source_schema_version":"2.0","source_record_type":"pending_write_intent","classification":"DEV_CONTRACT_SHAPE_NOT_FROZEN_90C_RUNTIME_OUTPUT","explicit_fixture_required":true,"pretty_source_not_accepted":true}}}`；`{"title":"ACL-protected explicit legacy migration and crash-recovery journal","type":"object","additionalProperties":false,"required":["record_type","schema_version","contract_id","journal_id","migration_fact_id","tool_id","tool_version","requested_action","actor_kind","actor_binding_digest","state_root_binding_digest","authorization_evidence_sha256","idempotency_key","phase","epoch_state","epoch_pin","source_intent_id","source_record_type","source_contract_id","source_schema_version","source_original_byte_length","source_original_bytes_sha256","source_member_ref","manifest_ref","prepared_pending_byte_length","prepared_pending_sha256","prepared_locator_ref","prepared_locator_sha256","created_at","updated_at","never_public","manifest_byte_length","manifest_sha256","manifest_digest_input","backup_evidence_id","backup_evidence_sha256","backup_evidence_byte_length","backup_verified_status","backup_verified_at","backup_not_after","prepared_pending_digest_input","prepared_locator_byte_length","prepared_locator_digest_input","qa_harness_ref","backup_consumption_event_id","backup_consumed_at","backup_consumption_sha256","trust_anchor_registry_id","trust_anchor_registry_sha256","authorization_source","actor_trust_anchor_id","backup_consumption_byte_length","authorization_evidence_byte_length"],"properties":{"record_type":{"const":"protected_legacy_migration_journal"},"schema_version":{"const":"2.1"},"contract_id":{"const":"adbflow-phase1-v2-hardened-r1"},"journal_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"tool_id":{"const":"adbflow.protected.local.legacy_migration"},"tool_version":{"const":"r1"},"requested_action":{"enum":["PREPARE_MIGRATE","RECOVER_SAME_AUTHORED","ROLLBACK_SAME_AUTHORED"]},"actor_kind":{"enum":["STATE_ROOT_OWNER","AUTHORIZED_QA_HARNESS_OPERATOR"]},"actor_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"state_root_binding_digest":{"type":"string","pattern":"^[0-9a-f]{64}$"},"authorization_evidence_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"idempotency_key":{"type":"string","pattern":"^[0-9a-f]{64}$"},"phase":{"enum":["PREPARED_ACL_ENFORCED","QUARANTINE_RAW_WRITTEN","QUARANTINE_MANIFEST_WRITTEN","MIGRATION_PENDING_WRITTEN","LOCATOR_WRITTEN","ACTIVE_SWITCHED","ROLLBACK_REQUIRED","ROLLED_BACK"]},"epoch_state":{"enum":["PINNED","UNINITIALIZED_VERIFIED"]},"epoch_pin":{"type":["integer","null"],"minimum":0},"source_intent_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"source_record_type":{"enum":["pending_write_intent","frozen_90c_runtime_intent_v1"]},"source_contract_id":{"const":"adbflow-phase1-v2-hardened"},"source_schema_version":{"enum":["2.0","1.0"]},"source_original_byte_length":{"type":"integer","minimum":1},"source_original_bytes_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"source_member_ref":{"type":"string","pattern":"^legacy-quarantine/(?:active|history|audit)/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.[0-9a-f]{64}\\.original\\.bin$"},"manifest_ref":{"type":"string","pattern":"^legacy-quarantine/(?:active|history|audit)/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.[0-9a-f]{64}\\.manifest\\.json$"},"prepared_pending_byte_length":{"type":"integer","minimum":1},"prepared_pending_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"prepared_locator_ref":{"type":"string","pattern":"^intents/\\.locators/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\\.json$"},"prepared_locator_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"created_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"updated_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"never_public":{"const":true},"migration_fact_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"manifest_byte_length":{"type":"integer","minimum":1},"manifest_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"manifest_digest_input":{"const":"EXACT_MANIFEST_JSON_V1_BYTES_SHA256"},"backup_evidence_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"backup_evidence_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"backup_evidence_byte_length":{"type":"integer","minimum":1},"backup_verified_status":{"const":"VERIFIED_DURABLE_BACKUP_MATCH"},"backup_verified_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"backup_not_after":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"prepared_pending_digest_input":{"const":"EXACT_R1_PENDING_JSON_V1_BYTES_SHA256"},"prepared_locator_byte_length":{"type":"integer","minimum":1},"prepared_locator_digest_input":{"const":"EXACT_LOCATOR_JSON_V1_BYTES_SHA256"},"qa_harness_ref":{"anyOf":[{"type":"null"},{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"}]},"backup_consumption_event_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"backup_consumed_at":{"type":"string","format":"date-time","pattern":"^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"},"backup_consumption_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"trust_anchor_registry_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"trust_anchor_registry_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"authorization_source":{"enum":["REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION","REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP","REAL_STATE_ROOT_OWNER_DURABLE_BACKUP","QA_TASK_OPERATOR_AUTHORIZED_HARNESS","QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP","QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP","AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE"]},"actor_trust_anchor_id":{"type":"string","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},"backup_consumption_byte_length":{"type":"integer","minimum":1},"authorization_evidence_byte_length":{"type":"integer","minimum":1,"description":"Exact committed authorization evidence JSON V1 byte length; recovery compares raw bytes before any phase decision."}},"allOf":[{"if":{"properties":{"epoch_state":{"const":"PINNED"}},"required":["epoch_state"]},"then":{"properties":{"epoch_pin":{"type":"integer","minimum":0}},"required":["epoch_pin"]}},{"if":{"properties":{"epoch_state":{"const":"UNINITIALIZED_VERIFIED"}},"required":["epoch_state"]},"then":{"properties":{"epoch_pin":{"type":"null"}},"required":["epoch_pin"]}},{"if":{"properties":{"actor_kind":{"const":"AUTHORIZED_QA_HARNESS_OPERATOR"}},"required":["actor_kind"]},"then":{"properties":{"qa_harness_ref":{"type":"string","pattern":"^task_[0-9a-f]{8,32}$"}},"required":["qa_harness_ref"]}},{"if":{"properties":{"source_schema_version":{"const":"1.0"}},"required":["source_schema_version"]},"then":{"properties":{"source_record_type":{"const":"frozen_90c_runtime_intent_v1"}},"required":["source_record_type"]}},{"if":{"properties":{"source_schema_version":{"const":"2.0"}},"required":["source_schema_version"]},"then":{"properties":{"source_record_type":{"const":"pending_write_intent"}},"required":["source_record_type"]}}]}`。
- 本地 disposition variants：`[{"variant":"R1_RECORD_DISPOSITION","input":"closed r1 pending or migrated r1 pending","requires_device_ref":true,"requires_key":false,"output_record_type":"local_disposition_audit","history_path":"intent-history/<intent-uuid>.local-disposition-recorded.json","preserves":"closed r1 original_pending snapshot and original_pending_sha256"},{"variant":"LEGACY_2_0_KEY_INDEPENDENT_RECEIPT","input":"strict closed schema 2.0 active pending, including generic/[REDACTED]/[REDACTED_MAP_...]/key-slice display","requires_device_ref":false,"fabricates_device_ref":false,"requires_key":false,"requires_raw_serial_rederive":false,"requires_migration":false,"locator":"ACL internal_legacy_intent_locator using stored canonical and epoch only","output_record_type":"legacy_local_disposition_receipt","history_path":"intent-history/<intent-uuid>.legacy-local-disposition-recorded.json","preserves":"exact raw original bytes in legacy-quarantine audit .original.bin plus manifest, and safe legacy facts in canonical-free receipt"}]`。
- 缺 K legacy closure/receipt：`{"allowed":true,"requires_key":false,"requires_commitment":false,"requires_device_ref":false,"requires":["unique strict 90c legacy active pending by stored intent UUID","explicit protected bootstrap entry when no legacy locator exists; otherwise ACL legacy locator","canonical lock and verified current epoch where present","valueless explicit local confirmation","authorized owner or task-bound authorized QA harness operator"],"forbidden":["fabricate device_ref","write r1 pending/audit with null or guessed ref","promote generic/MAP/key-slice display","require raw serial input or K_install derivation","perform migration implicitly","emit canonical"],"result":{"record_type":"legacy_local_disposition_receipt","device_ref":null,"reason_code":"LOCAL_DISPOSITION_RECORDED","status":"PASS","exit_code":0,"verified":null},"archive_transaction":"Under the canonical lock, preserve exact raw original bytes internally in legacy-quarantine/audit .original.bin, write an independent ACL manifest with raw length/SHA/internal refs, write the public-safe receipt containing only opaque archive_fact_id and safe facts, then commit tombstone/clear active legacy locator and pending in one recoverable journal. Raw digest/length/internal refs never enter the receipt or any public projection.","bootstrap_policy_ref":"#/key_free_legacy_bootstrap_policy"}`。

## 状态、verified 与 truth

| state | exit | ok | 语义 |
|---|---:|---|---|
| `PASS` | 0 | true | 契约定义的完成；目标观测 PASS 通常 verified=true，唯一本地处置 PASS 例外为 verified=null。 |
| `MANUAL_REQUIRED` | 10 | false | 到达安全人工检查点，非成功或失败；verified=null。 |
| `BLOCKED` | 20 | false | 外部、授权、能力、未知或未决事实阻止继续；按行给出 verified。 |
| `FAIL` | 30 | false | 可信否定、确定失败或内部故障；内部故障不捏造设备否定。 |
| `NOT_RUN` | 40 | false | 证明本次未派发目标写；verified 仍按行，取消与未派发为 null。 |

### Truth 三态

- `POSITIVE`：Complete, trusted, fresh, current-command and current-object-bound evidence confirms the operation's exact observed predicate.
- `TRUSTED_NEGATIVE`：Evidence of equal quality explicitly proves that exact observed predicate absent or false.
- `UNKNOWN`：Missing, empty, stderr-only, anomalous-stderr, truncated, oversized, invalid-encoding, unrecognized, contradictory, mixed, timed-out, service-ambiguous, or scope-incomplete evidence; never negative.

### verified 三值

- `true`：Only a trusted POSITIVE observation satisfying the exact operation predicate, or an explicitly catalogued trusted local metadata fact, may set verified=true.
- `false`：Only a catalogued trusted NEGATIVE or definite failure observation may set verified=false.
- `null`：UNKNOWN, unavailable, plan, cancellation before dispatch, manual non-verdict, operational non-observation block, internal fault, or pure-local disposition; JSON null is mandatory.

API37：API37 is outside API30-36 production candidate range. It produces only stable zero-write UNSUPPORTED_OS rows with verified=null and cannot be used as a production POSITIVE or TRUSTED_NEGATIVE observation.
Parser：Parsers expose truth and a stable parser_id/reason; no boolean adapter may collapse UNKNOWN into false, an absent package, disabled proxy, stable target, trusted negative, or write eligibility.

## 写前安全路径与 observed_transition

Target-changing operation wifi.connect apply security=open only; zero ADB writes for every other path.

- `SAFE_NOOP_TWO_POSITIVE`：Two fresh consistent complete POSITIVEs prove target association and a usable current-interface IP.；结果 `ALREADY_SATISFIED`。
- `SAFE_ELIGIBLE_TWO_NEGATIVE`：Two fresh consistent complete TRUSTED_NEGATIVEs prove neither the target nor any ruled other target is satisfied, all ruled dependencies are trustworthy, and route/VPN/proxy/portal are individually trusted CLEAR; all B3 and policy gates must also pass.；结果 `MAY_ARM_PENDING_THEN_DECIDE_POPEN_START`。
- 其它路径：{"dispatch_eligibility":false,"device_write_calls":0,"pending_creation":false,"existing_pending":"UNCHANGED","verified":"row-exact; UNKNOWN is always null","reason":"ONLY_A_MATCHING_EXIT_CATALOG_ROW"}
- `observed_transition=true` 唯一条件：Trusted pre-write TRUSTED_NEGATIVE baseline plus trusted post-Popen TRUSTED_POSITIVE proof, for the same invocation, operation, canonical device, exact target, and complete association-plus-usable-IP predicate.
- 否则：Always false when no dual proof; never inferred from Popen, write_dispatched, return code zero, one weak text marker, later invocation, other target, API37, or a historical pending record.

## Dispatch 不可逆事实、marker 与 cleanup

### write_ahead

- `before_popen_start`：Synchronously persist a schema-valid pending with phase=armed, write_dispatched=false, verified=null, verified_scope=NONE, and sanitized original_device before the Popen start decision.
- `durable_record_survives_lock_release`：True
- `atomic_commit`：fsync payload and replacement before a Popen-start decision may use it; partial/temporary state is never a committed pending.

### popen_success

- `fact`：A successful Popen call commits write_dispatched=true as an irreversible invocation fact; phase becomes dispatched only when that fact is durably persisted.
- `monotonic`：write_dispatched changes false to true at most once and never moves back on timeout, cancellation, disconnect, error, state-write failure, archive, serialization, lock-release failure, or crash recovery.
- `commit_failure`：If persisting dispatched loses or cannot confirm the write, the response still keeps write_dispatched=true and OUTCOME_UNKNOWN. The durable armed or dispatched record is retained and recovery blocks replay rather than trusting phase=armed as no-write proof.
- `recovery_rule`：Any active pending recovered without its same-live invocation capability is unresolved possible-dispatch. Never replay, never erase, never assume verified=false or no-write; explicit local disposition is available, and only an already durable verified=true fact may be finalized without fresh target inference.

### terminal_observation

- `positive`：Only dual evidence may PASS and set observed_transition=true; persist verified=true, observed_transition=true, and the scope before archive. If fact persistence fails, the response retains already-established verified=true; if archive fails after durable fact commit, pending retains that fact.
- `negative`：Only trusted terminal negative evidence may FAIL CONNECT_REJECTED or VERIFICATION_MISMATCH (or the exact authenticated permission reason). Persist the negative fact before archive; a persistence/archive failure cannot rewrite it as verified=null or erase dispatch.
- `unknown`：Any absence of trusted terminal evidence returns BLOCKED OUTCOME_UNKNOWN with write_dispatched=true, observed_transition=false, verified=null, and pending retained.

### state_commit_and_lock_release

- `separate`：True
- `rule`：The outcome commits before lock release is attempted. Release failure, CloseHandle failure, or lost ownership appends only fixed cleanup diagnostics; it cannot roll back or overwrite the committed reason, status, verified, observed_transition, device, pending id, or write fact.
- `locked_future_safety`：A release failure that leaves ownership uncertain fails closed and may block future work, but it never turns an already completed outcome into success/failure of another kind.
- `serialization`：Optional diagnostics/data serialization failure drops only optional presentation fields. Core reason/status/verified/write/transition/device/pending facts come from a fixed validated template and are never reconstructed using stale v1 defaults; if no safe core envelope can be emitted, no fake PASS is emitted and durable pending survives.

### Marker 边界

- `pre_popen_rejection`：{"allowed_only_for":"An archive-as-aborted/rejected decision before Popen success when the whole candidate output is exactly matched by a certified rejection grammar and explicitly bound to the issued command and target/object.","insufficient":["empty output","stderr-only text","generic substring","mixed/conflicting output","rc0 without grammar","unauthenticated service text"],"result":"No Popen success fact exists; WRITE_NOT_DISPATCHED or USER_CANCELLED has verified=null and pending is archived aborted only by a successful durable commit."}
- `after_popen_success`：{"default":"NO_TEXT_MARKER_EARLY_ARCHIVE","examples_with_no_exception":["permission","Permission denied","Connection failed","SecurityException","any other stdout/stderr text"],"result":"RETAIN_PENDING_DISPATCHED_OR_UNKNOWN_FACT","facts":{"write_dispatched":true,"observed_transition":false,"verified":null,"original_device_preserved":true},"next":"WAIT_FOR_TRUSTED_SAME_INVOCATION_TERMINAL_OBSERVATION; never infer rejection, success, or no-dispatch from text."}
- `certified_post_popen_terminal_negative`：Text may contribute only alongside a separate exact command/object-bound authenticated receipt and a trusted terminal negative observation; it cannot archive early while either piece is absent or contradictory.
- `enabled_unauthenticated_exceptions`：[]
- `future_exception_gate`：["exact whole-output grammar","certified command plus OEM combination","independent QA per-combination argument that partial effects cannot be hidden"]
- `future_exception_status`：DISABLED_NOT_INCLUDED_IN_THIS_CANDIDATE

### 结果提交后的正交故障 overlay

- `REVOKE_COMMITTED_AFTER_POPEN_SUCCESS`：{"id":"REVOKE_COMMITTED_AFTER_POPEN_SUCCESS","applies_to":"Any open-apply invocation after its Popen success fact is committed, whether its primary result is known or still OUTCOME_UNKNOWN.","primary_row_requirement":"Keep the primary row and irreversible write_dispatched=true fact; apply the committed new revocation epoch to every later authorization/write decision.","preserves":["reason_code","status","exit_code","verified","verified_scope","write_dispatched","observed_transition","device","pending_intent_id","pending_effect"],"adds_observations":{},"future_work":"BLOCK_FUTURE_WRITES_AND_NEVER_RESURRECT_REVOKED_AUTHORIZATION","forbidden":"No false write_dispatched rollback and no stale authorization or pending cleanup that erases the established dispatch fact."}
- `LOCK_RELEASE_OR_CLOSEHANDLE_FAILURE_AFTER_COMMIT`：{"id":"LOCK_RELEASE_OR_CLOSEHANDLE_FAILURE_AFTER_COMMIT","applies_to":"Every committed exit whose operation held the canonical device lock when the result was committed.","primary_row_requirement":"Select and validate the normal primary row before attempting cleanup.","preserves":["reason_code","status","exit_code","verified","verified_scope","write_dispatched","observed_transition","device","pending_intent_id","pending_effect"],"adds_observations":{"lock_release_failed":true,"lock_ownership_lost":true},"future_work":"FAIL_CLOSED_UNTIL_OWNERSHIP_AND_LOCK_CLEANUP_STATE_IS_KNOWN","forbidden":"No INTERNAL_ERROR/PASS/FAIL/OUTCOME_UNKNOWN substitution and no undocumented unlocked retry because cleanup failed."}
- `OPTIONAL_RESULT_DIAGNOSTIC_SERIALIZATION_FAILURE`：{"id":"OPTIONAL_RESULT_DIAGNOSTIC_SERIALIZATION_FAILURE","applies_to":"Every exit after core reason/status/verified/write/transition/device/pending result facts are fixed and validated.","primary_row_requirement":"Retain the validated primary row; omit optional data/observations that cannot be serialized safely.","preserves":["reason_code","status","exit_code","verified","verified_scope","write_dispatched","observed_transition","device","pending_intent_id","pending_effect"],"adds_observations":{},"forbidden":"No stale v1 verified=false default, raw exception/path text, fake PASS, or rollback of durable pending facts."}

## B3 授权线性化与撤销 epoch

- `rule_id`：B3
- `candidate_mechanism`：ONE_INTERNAL_CANONICAL_DEVICE_LOCK_PLUS_PERSISTED_MONOTONIC_REVOCATION_EPOCH
- `covered_transaction`：["authorization RMW: register, approve-open, revoke","final authorization and epoch check","pending write-ahead arm and reservation","Popen-start decision","local disposition commit"]
  - authorization RMW: register, approve-open, revoke
  - final authorization and epoch check
  - pending write-ahead arm and reservation
  - Popen-start decision
  - local disposition commit
- `epoch`：{"persisted":true,"kind":"nonnegative integer generation stored with the canonical device authority record","monotonic":true,"increase":"A committed revoke increments the epoch exactly once under the same lock. Expiry is evaluated from the committed authorization time under the same lock.","write_rules":"Register/approve/open metadata RMW preserves the observed epoch and cannot reset or lower it; stale writers compare the commit generation before replacement.","unknown_or_corrupt":"Fail closed to INTERNAL_ERROR or OUTCOME_UNKNOWN according to whether Popen success is already known; never fall back to unlocked execution or epoch zero."}
- `ordering_inside_lock`：["Acquire the one canonical device lock and verify ownership/fence before reading or replacing authority, pending, or disposition state.","Read authorization, expiry, action, target approval as applicable, and persisted revocation epoch from one locked snapshot.","For open apply, persist pending armed, then re-read epoch, authorization expiry/revocation, target approval, and ownership immediately before deciding Popen start.","Only the still-owned transaction may issue a Popen start decision; a committed revoke epoch or expired/revoked authorization prevents it.","Commit state outcome first, then release the OS lock/handle in a separate cleanup phase. Release failure cannot alter committed facts."]
  - Acquire the one canonical device lock and verify ownership/fence before reading or replacing authority, pending, or disposition state.
  - Read authorization, expiry, action, target approval as applicable, and persisted revocation epoch from one locked snapshot.
  - For open apply, persist pending armed, then re-read epoch, authorization expiry/revocation, target approval, and ownership immediately before deciding Popen start.
  - Only the still-owned transaction may issue a Popen start decision; a committed revoke epoch or expired/revoked authorization prevents it.
  - Commit state outcome first, then release the OS lock/handle in a separate cleanup phase. Release failure cannot alter committed facts.
- `revocation_outcomes`：{"committed_before_popen":"Zero Popen/write calls. If no pending was armed, use the row-exact live-auth block; if the defensive final check occurs after arm, archive aborted when commit succeeds (or retain armed on commit failure) and use AUTHORIZATION_EXPIRED_BEFORE_WRITE with write_dispatched=false.","arrives_after_popen_success":"Never erase write_dispatched=true or original pending/device facts. The write outcome remains governed by trusted terminal evidence; the committed revoke blocks future writes and cannot be resurrected by a stale approval.","revocation_never_resurrects":true}
- `lock_failures`：{"busy_or_wait_exhausted":"DEVICE_LOCKED, verified=null, zero write; wait is bounded by lock-wait-ms.","acquire_infrastructure":"INTERNAL_ERROR, verified=null, fail closed with zero write.","ownership_or_fence_loss_before_popen":"Do not issue Popen; INTERNAL_ERROR with zero write and conservatively retained pending if armed.","ownership_or_fence_loss_after_popen":"OUTCOME_UNKNOWN unless an already established terminal fact exists; retain irreversible dispatch fact and block future writes.","CloseHandle_or_release_exception":"Mark cleanup as failed/ownership unknown, do not retry unlocked work, and preserve the already committed result or unknown write fact."}
- `linearization_proof_required`：Independent QA must show with real cross-process OS locks/handles and controlled interleavings that every observable approve/register/revoke/final-check/arm/Popen-start/dispose/cleanup interleaving has one valid serialization.
- `canonical_device_key_internal`：{"formula":"lowercase_hex(SHA-256(ASCII(\"adbflow.lock.v1:usb:\") || raw_serial_UTF8_bytes))","pattern":"^[0-9a-f]{64}$","boundary":"ACL_INTERNAL_ONLY_LOCK_EPOCH_AUTH_AND_PROTECTED_LOCATOR"}
- `public_projection`：All public/history/audit identities use device_ref from device_identity_policy; the canonical lock key is never serialized to those surfaces.
- `missing_or_corrupt_install_key`：Any new derive/registration/arm/Popen owner fails INTERNAL_ERROR with verified=null after zero write. Pure-local disposition uses stored ref and ACL-protected locator without rederiving from K_install.

## Option A pending 绑定与 v2 记录

- `policy_id`：OPTION_A_NO_PERSISTENT_TARGET_BINDING
- `sole_allowed_branch`：true
- `persist_target_ssid`：false
- `persist_target_dependent_tag`：false
- `persist_pending_target_or_binding_secret`：false
- `persist_credential`：false
- `installation_identity_key_exception`：{"allowed":true,"only_path":"auth/authority-map.key","exact_bytes":32,"scope":"INSTALLATION_WIDE_DEVICE_REF_ONLY","is_pending_target_secret":false,"may_be_embedded_or_printed":false}
- `cross_target_automatic_archive`：false
- `cross_target_automatic_verified`：false
- `later_target_satisfaction_cannot_confirm_earlier_intent`：true
- `same_live_invocation_only`：{"association_holder":"ONE_SHOT_PROCESS_MEMORY_CAPABILITY","persisted":false,"reusable_after_return_or_restart":false,"binds":["device_ref","intent_id","operation","target_bytes","invocation_nonce"],"confirmation_basis":"The exact target association exists only in the still-live invocation that armed the intent; trusted same-invocation pre/post evidence may archive that exact intent.","association_must_match_existing_r1_device_ref":true}
- `unresolved_after_restart_unknown_or_other_target`：{"truth":"UNKNOWN","verified":null,"pending":"RETAINED","usual_reason_code":"PENDING_INTENT","resolution":"EXPLICIT_LOCAL_DISPOSITION_ONLY","never_search_other_pending_targets":true}
- `durable_preverified_exception`：If verified=true was already durably recorded before a crash or archive fault, a later read-only finalizer may move that fact to verified history without consulting a target; this finalizes an existing fact and creates no new verification.
- `pending_schema_ref`：#/pending_intent_schema

活动 pending 记录是封闭对象，`additionalProperties=false`：

```json
{
  "title": "AdbFlow v2.1 secret-free active pending write intent with per-install keyed device_ref",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "record_type",
    "schema_version",
    "contract_id",
    "device_ref",
    "operation",
    "intent_id",
    "phase",
    "created_at",
    "updated_at",
    "write_dispatched",
    "observed_transition",
    "verified",
    "verified_scope",
    "original_device",
    "provenance"
  ],
  "properties": {
    "record_type": {
      "const": "pending_write_intent"
    },
    "schema_version": {
      "const": "2.1"
    },
    "contract_id": {
      "const": "adbflow-phase1-v2-hardened-r1"
    },
    "device_ref": {
      "type": "string",
      "pattern": "^[0-9a-f]{64}$"
    },
    "operation": {
      "const": "wifi.connect.open"
    },
    "intent_id": {
      "type": "string",
      "pattern": "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
    },
    "phase": {
      "enum": [
        "armed",
        "dispatched"
      ]
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "pattern": "^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"
    },
    "updated_at": {
      "type": "string",
      "format": "date-time",
      "pattern": "^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"
    },
    "write_dispatched": {
      "type": "boolean"
    },
    "observed_transition": {
      "type": "boolean"
    },
    "verified": {
      "type": [
        "boolean",
        "null"
      ]
    },
    "verified_scope": {
      "enum": [
        "NONE",
        "HOST_INVENTORY",
        "DEVICE_BASELINE",
        "ASSOCIATION_AND_USABLE_IP",
        "ACCOUNT_PRESENCE_ONLY",
        "AUTHORIZATION_METADATA",
        "LOCAL_INTENT_METADATA",
        "PLAN_ONLY"
      ]
    },
    "original_device": {
      "anyOf": [
        {
          "$ref": "#/$defs/keyed_device_object"
        },
        {
          "$ref": "#/$defs/legacy_device_object"
        }
      ]
    },
    "provenance": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "provenance_version",
        "record_origin",
        "origin_contract_id",
        "origin_schema_version",
        "display_trust",
        "device_ref_derivation",
        "migration_tool_version",
        "migration_fact_id"
      ],
      "properties": {
        "provenance_version": {
          "const": "1"
        },
        "record_origin": {
          "enum": [
            "NATIVE_R1",
            "LEGACY_2_0_MIGRATED",
            "LEGACY_90C_RUNTIME_V1_MIGRATED"
          ]
        },
        "origin_contract_id": {
          "enum": [
            "adbflow-phase1-v2-hardened-r1",
            "adbflow-phase1-v2-hardened"
          ]
        },
        "origin_schema_version": {
          "enum": [
            "2.1",
            "2.0",
            "1.0"
          ]
        },
        "display_trust": {
          "enum": [
            "TRUSTED_KEYED_METADATA_V1",
            "LEGACY_UNTRUSTED_DISPLAY_PRESERVED"
          ]
        },
        "device_ref_derivation": {
          "enum": [
            "CURRENT_CANONICAL_PLUS_VALID_K_INSTALL",
            "STORED_CANONICAL_PLUS_VALID_K_INSTALL"
          ]
        },
        "migration_tool_version": {
          "const": "r1"
        },
        "migration_fact_id": {
          "anyOf": [
            {
              "type": "null"
            },
            {
              "type": "string",
              "pattern": "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
            }
          ]
        }
      },
      "x-public-boundary": "Public-safe provenance contains only non-secret version/origin/trust/derivation markers and an opaque random migration_fact_id. Raw record digest, length and internal quarantine paths are forbidden here and live only in ACL internal manifest/journal."
    }
  },
  "allOf": [
    {
      "if": {
        "properties": {
          "phase": {
            "const": "armed"
          }
        },
        "required": [
          "phase"
        ]
      },
      "then": {
        "properties": {
          "write_dispatched": {
            "const": false
          },
          "observed_transition": {
            "const": false
          },
          "verified": {
            "type": "null"
          },
          "verified_scope": {
            "const": "NONE"
          }
        }
      }
    },
    {
      "if": {
        "properties": {
          "phase": {
            "const": "dispatched"
          }
        },
        "required": [
          "phase"
        ]
      },
      "then": {
        "properties": {
          "write_dispatched": {
            "const": true
          }
        }
      }
    },
    {
      "if": {
        "properties": {
          "observed_transition": {
            "const": true
          }
        },
        "required": [
          "observed_transition"
        ]
      },
      "then": {
        "properties": {
          "verified": {
            "const": true
          },
          "verified_scope": {
            "const": "ASSOCIATION_AND_USABLE_IP"
          },
          "write_dispatched": {
            "const": true
          }
        }
      }
    },
    {
      "if": {
        "properties": {
          "verified": {
            "const": true
          }
        },
        "required": [
          "verified"
        ]
      },
      "then": {
        "properties": {
          "verified_scope": {
            "const": "ASSOCIATION_AND_USABLE_IP"
          }
        }
      }
    },
    {
      "if": {
        "properties": {
          "verified": {
            "type": "null"
          }
        },
        "required": [
          "verified"
        ]
      },
      "then": {
        "properties": {
          "verified_scope": {
            "const": "NONE"
          }
        }
      }
    },
    {
      "if": {
        "properties": {
          "provenance": {
            "properties": {
              "record_origin": {
                "const": "NATIVE_R1"
              }
            },
            "required": [
              "record_origin"
            ]
          }
        },
        "required": [
          "provenance"
        ]
      },
      "then": {
        "properties": {
          "original_device": {
            "$ref": "#/$defs/keyed_device_object"
          },
          "provenance": {
            "properties": {
              "origin_contract_id": {
                "const": "adbflow-phase1-v2-hardened-r1"
              },
              "origin_schema_version": {
                "const": "2.1"
              },
              "display_trust": {
                "const": "TRUSTED_KEYED_METADATA_V1"
              },
              "device_ref_derivation": {
                "const": "CURRENT_CANONICAL_PLUS_VALID_K_INSTALL"
              },
              "migration_fact_id": {
                "type": "null"
              }
            },
            "required": [
              "origin_contract_id",
              "origin_schema_version",
              "display_trust",
              "device_ref_derivation",
              "migration_fact_id"
            ]
          }
        },
        "required": [
          "original_device",
          "provenance"
        ]
      }
    },
    {
      "if": {
        "properties": {
          "provenance": {
            "properties": {
              "record_origin": {
                "const": "LEGACY_2_0_MIGRATED"
              }
            },
            "required": [
              "record_origin"
            ]
          }
        },
        "required": [
          "provenance"
        ]
      },
      "then": {
        "properties": {
          "original_device": {
            "$ref": "#/$defs/legacy_device_object"
          },
          "provenance": {
            "properties": {
              "origin_contract_id": {
                "const": "adbflow-phase1-v2-hardened"
              },
              "origin_schema_version": {
                "const": "2.0"
              },
              "display_trust": {
                "const": "LEGACY_UNTRUSTED_DISPLAY_PRESERVED"
              },
              "device_ref_derivation": {
                "const": "STORED_CANONICAL_PLUS_VALID_K_INSTALL"
              },
              "migration_fact_id": {
                "type": "string",
                "pattern": "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
              }
            },
            "required": [
              "origin_contract_id",
              "origin_schema_version",
              "display_trust",
              "device_ref_derivation",
              "migration_fact_id"
            ]
          }
        },
        "required": [
          "original_device",
          "provenance"
        ]
      }
    }
  ],
  "x-runtime-invariants": [
    "write_dispatched changes only false to true after Popen success and never back.",
    "verified=true and observed_transition=true record an already established same-invocation fact; persistence failure cannot erase the in-memory response fact.",
    "No SSID, credential, raw serial, target-dependent binding value or target-related persistent secret is a field or nested value; only auth/authority-map.key may retain the installation identity key outside this record.",
    "A durable armed record recovered without its live invocation capability is unresolved possible-dispatch, never proof of no write.",
    "schema 2.1 requires a full 64-lowercase-hex device_ref derived with the r1 installation domain; canonical_device_key is rejected by additionalProperties=false and by every public projection validator.",
    "A NATIVE_R1 record requires trusted keyed alias/masked metadata whose device_ref matches the top-level device_ref; a LEGACY_2_0_MIGRATED record preserves untrusted legacy display and never satisfies a new Popen/write precondition."
  ]
}
```

该 schema 不含目标绑定字段或任何目标相关持久秘密；仅 `auth/authority-map.key` 的安装身份密钥在记录外获准持久化。`armed` 只表示写前记录；`dispatched` 只表示 Popen 成功事实已持久；未知观测保持 `verified=null`，不是 `verified=false`。

## M2 纯本地 disposition

- `operation`：intent.dispose
- `semantics`：M2_PURE_LOCAL_EXPLICIT_DISPOSITION
- `requires`：["REQUIRED_VALUELESS_CONFIRM_LOCAL_DISPOSITION_SWITCH","VALID_CANONICAL_LOWERCASE_UUID_V4","STORED_R1_PENDING_LOOKUP_BY_UUID_AND_OR_DEVICE_REF_OR_STRICT_LEGACY_UUID_LOOKUP","ACL_PROTECTED_R1_OR_KEY_INDEPENDENT_LEGACY_LOCATOR_FOR_CANONICAL_LOCK_AND_EPOCH","CONSISTENT_EPOCH_PIN","MATCHING_ACTIVE_PENDING"]
- `explicit_confirmation`：Presence of the required valueless switch is the complete confirmation signal; a following value is invalid, no original input is read or retained for this switch, and absence is global INVALID_REQUEST.
- `forbidden_dependencies`：["ADB","DEVICE_TRANSPORT","TARGET_READ","CREDENTIAL_READ","LIVE_AUTHORIZATION_OK","TIMEOUT_OR_BACKGROUND_DISPOSAL"]
- `allowed_local_auth_states`：["OFFLINE","EXPIRED","REVOKED","ACTIVE","UNREACHABLE","LOCAL_AUTH_RECORD_ABSENT"]
- `no_authorization_revival`：true
- `no_authorization_extension`：true
- `no_device_write`：true
- `no_credential_or_target_read`：true
- `outcome`：{"reason_code":"LOCAL_DISPOSITION_RECORDED","status":"PASS","exit_code":0,"verified":null,"verified_scope":"LOCAL_INTENT_METADATA","write_dispatched":false,"observed_transition":false}
- `durable_commit`：{"model":"ONE_RECOVERABLE_ATOMIC_LOCAL_TRANSITION_FROM_ACTIVE_PENDING_TO_IMMUTABLE_HISTORY_AUDIT","active_slot_after_commit":"CLEARED","history_filename":"intent-history/<intent-uuid>.local-disposition-recorded.json","original_pending":"Only the R1_RECORD_DISPOSITION variant contains original_pending; the LEGACY_2_0_KEY_INDEPENDENT_RECEIPT never inserts legacy bytes into r1 audit and never fabricates device_ref.","history_audit":"The outer local_disposition audit is the immutable redacted history record. Its verified is JSON null and records zero transport/device/credential/write calls and no authorization revival.","atomicity":"A durable intent-disposition journal or equivalent recoverable single commit must ensure that recovery observes either the original active pending record or the complete history audit, never silent loss. Temporary names are generated below the canonical root, fsynced, and recovered idempotently before the active slot is cleared.","failure":"Before commit, any fault leaves the original active pending facts intact and returns INTERNAL_ERROR with verified=null and zero current-invocation write. After commit, lock-release or optional-result failures cannot change the committed LOCAL_DISPOSITION_RECORDED outcome.","audit_redaction":"Only fixed confirmation metadata, device_ref, approved keyed display metadata when trustworthy, original pending facts/provenance, timestamps and zero-effect counters are retained; canonical_device_key, raw serial, target string, credential, key bytes, raw output and exception text are forbidden.","legacy_receipt":"The canonical-free public receipt carries only intent UUID, opaque OS-CSPRNG archive_fact_id, version/trust markers, safe legacy dispatch/verification/timestamp facts and zero-effect counters. Raw member SHA-256, byte length and internal refs are ACL manifest/journal/locator only and are forbidden in receipts, public reads and exports."}
- `reason_whitelist`：["LOCAL_DISPOSITION_RECORDED","NO_PENDING_INTENT","DEVICE_LOCKED","INTERNAL_ERROR"]
- `forbidden_reason_prefixes_or_tokens`：["AUTHORIZATION_EXPIRED","AUTHORIZATION_EXPIRED_BEFORE_WRITE","DEVICE_UNAUTHORIZED","USER_CANCELLED","OUTCOME_UNKNOWN","OBSERVATION_UNAVAILABLE","TRANSPORT_DISCONNECTED","READ_TIMEOUT"]
- `key_independent_after_arm`：true
- `requires_install_key_for_dispose`：false
- `requires_raw_serial_rederive`：false
- `disposition_variants`：[{"variant":"R1_RECORD_DISPOSITION","input":"closed r1 pending or migrated r1 pending","requires_device_ref":true,"requires_key":false,"output_record_type":"local_disposition_audit","history_path":"intent-history/<intent-uuid>.local-disposition-recorded.json","preserves":"closed r1 original_pending snapshot and original_pending_sha256"},{"variant":"LEGACY_2_0_KEY_INDEPENDENT_RECEIPT","input":"strict closed schema 2.0 active pending, including generic/[REDACTED]/[REDACTED_MAP_...]/key-slice display","requires_device_ref":false,"fabricates_device_ref":false,"requires_key":false,"requires_raw_serial_rederive":false,"requires_migration":false,"locator":"ACL internal_legacy_intent_locator using stored canonical and epoch only","output_record_type":"legacy_local_disposition_receipt","history_path":"intent-history/<intent-uuid>.legacy-local-disposition-recorded.json","preserves":"exact raw original bytes in legacy-quarantine audit .original.bin plus manifest, and safe legacy facts in canonical-free receipt"}]
- `key_absent_unmigrated_legacy`：{"allowed":true,"requires_key":false,"requires_commitment":false,"requires_device_ref":false,"requires":["unique strict 90c legacy active pending by stored intent UUID","explicit protected bootstrap entry when no legacy locator exists; otherwise ACL legacy locator","canonical lock and verified current epoch where present","valueless explicit local confirmation","authorized owner or task-bound authorized QA harness operator"],"forbidden":["fabricate device_ref","write r1 pending/audit with null or guessed ref","promote generic/MAP/key-slice display","require raw serial input or K_install derivation","perform migration implicitly","emit canonical"],"result":{"record_type":"legacy_local_disposition_receipt","device_ref":null,"reason_code":"LOCAL_DISPOSITION_RECORDED","status":"PASS","exit_code":0,"verified":null},"archive_transaction":"Under the canonical lock, preserve exact raw original bytes internally in legacy-quarantine/audit .original.bin, write an independent ACL manifest with raw length/SHA/internal refs, write the public-safe receipt containing only opaque archive_fact_id and safe facts, then commit tombstone/clear active legacy locator and pending in one recoverable journal. Raw digest/length/internal refs never enter the receipt or any public projection.","bootstrap_policy_ref":"#/key_free_legacy_bootstrap_policy"}
- `cleanup_phase_output_matrix`：{"PREPARED_ACL_ENFORCED":[[1,1,0,0]],"HISTORY_WRITTEN":[[1,1,1,0]],"LOCATOR_TOMBSTONE_COMMITTED":[[1,1,1,1]],"CLEARED":[[0,0,1,1]],"ROLLBACK_REQUIRED":[[1,1,0,0],[1,1,1,0],[1,1,1,1]],"ROLLED_BACK":[[1,1,0,0]]}

封闭审计/history 对象：

```json
{
  "title": "AdbFlow v2.1 immutable redacted local-disposition history and audit record with device_ref",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "record_type",
    "schema_version",
    "contract_id",
    "intent_id",
    "device_ref",
    "resolution",
    "recorded_at",
    "locally_confirmed",
    "confirmation_channel",
    "original_pending",
    "original_pending_sha256",
    "local_disposition",
    "audit_provenance"
  ],
  "properties": {
    "record_type": {
      "const": "local_disposition_audit"
    },
    "schema_version": {
      "const": "2.1"
    },
    "contract_id": {
      "const": "adbflow-phase1-v2-hardened-r1"
    },
    "intent_id": {
      "type": "string",
      "pattern": "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
    },
    "device_ref": {
      "type": "string",
      "pattern": "^[0-9a-f]{64}$"
    },
    "resolution": {
      "const": "LOCAL_DISPOSITION_RECORDED"
    },
    "recorded_at": {
      "type": "string",
      "format": "date-time",
      "pattern": "^(?:000[1-9]|00[1-9][0-9]|0[1-9][0-9]{2}|[1-9][0-9]{3})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])[Tt](?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\\.[0-9]{1,6})?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"
    },
    "locally_confirmed": {
      "const": true
    },
    "confirmation_channel": {
      "const": "REQUIRED_VALUELESS_LOCAL_SWITCH"
    },
    "original_pending": {
      "$ref": "#/$defs/pending_intent"
    },
    "original_pending_sha256": {
      "type": "string",
      "pattern": "^[0-9a-f]{64}$"
    },
    "local_disposition": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "reason_code",
        "status",
        "exit_code",
        "verified",
        "verified_scope",
        "transport_calls",
        "device_read_calls",
        "credential_reads",
        "write_start_calls",
        "authorization_check_performed",
        "authorization_revived",
        "original_write_dispatched",
        "original_observed_transition",
        "original_verified"
      ],
      "properties": {
        "reason_code": {
          "const": "LOCAL_DISPOSITION_RECORDED"
        },
        "status": {
          "const": "PASS"
        },
        "exit_code": {
          "const": 0
        },
        "verified": {
          "type": "null"
        },
        "verified_scope": {
          "const": "LOCAL_INTENT_METADATA"
        },
        "transport_calls": {
          "const": 0
        },
        "device_read_calls": {
          "const": 0
        },
        "credential_reads": {
          "const": 0
        },
        "write_start_calls": {
          "const": 0
        },
        "authorization_check_performed": {
          "const": false
        },
        "authorization_revived": {
          "const": false
        },
        "original_write_dispatched": {
          "type": "boolean"
        },
        "original_observed_transition": {
          "type": "boolean"
        },
        "original_verified": {
          "type": [
            "boolean",
            "null"
          ]
        }
      }
    },
    "audit_provenance": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "provenance_version",
        "history_shape_version",
        "digest_field",
        "digest_algorithm",
        "digest_basis",
        "digest_encoding",
        "original_pending_provenance_copied",
        "source_pending_record_origin"
      ],
      "properties": {
        "provenance_version": {
          "const": "1"
        },
        "history_shape_version": {
          "const": "local_disposition_audit.r1"
        },
        "digest_field": {
          "const": "original_pending_sha256"
        },
        "digest_algorithm": {
          "const": "SHA-256"
        },
        "digest_basis": {
          "const": "CANONICAL_UTF8_JSON_OF_IMMUTABLE_REDACTED_ORIGINAL_PENDING_SNAPSHOT"
        },
        "digest_encoding": {
          "const": "json.dumps(original_pending,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')"
        },
        "original_pending_provenance_copied": {
          "const": true
        },
        "source_pending_record_origin": {
          "enum": [
            "NATIVE_R1",
            "LEGACY_2_0_MIGRATED"
          ]
        }
      }
    }
  }
}
```

本地语义：{"current_invocation_target_fact":"write_dispatched describes only whether this invocation's Popen open-apply call succeeded. A durable pending's original write_dispatched is preserved as a nested audit fact and is never copied into the current disposal invocation's top-level write_dispatched.","observed_transition":"Only a same-invocation trusted pre-negative/post-positive open-apply pair sets true. Local archive, finalized prior verified facts, dispose, and read-only recover never set true.","history":"Atomic move into intent-history under generated validated names; archived bytes/facts remain immutable and are not new target writes. Redacted audit is the history record for local disposition.","finalized_prior_verified_fact":{"state":"PASS","reason_code":"INTENT_VERIFIED_SATISFIED","verified":true,"verified_scope":"ASSOCIATION_AND_USABLE_IP","write_dispatched":false,"observed_transition":false,"basis":"Pending already durably recorded verified=true from the earlier same-live invocation; this invocation confirms no new target association."},"local_disposition":{"state":"PASS","reason_code":"LOCAL_DISPOSITION_RECORDED","verified":null,"verified_scope":"LOCAL_INTENT_METADATA","write_dispatched":false,"observed_transition":false,"basis":"Explicitly confirmed local history/audit commit only; outer verified is null, device_ref is copied from the stored pending and must match original_pending.device_ref, original_pending.verified remains unchanged, and no K_install/transport access is needed."},"legacy_local_disposition":{"state":"PASS","reason_code":"LOCAL_DISPOSITION_RECORDED","verified":null,"verified_scope":"LOCAL_INTENT_METADATA","write_dispatched":false,"observed_transition":false,"basis":"Explicit pure-local disposition of an unmigrated 2.0 record without K_install. The r1 receipt is canonical-free, device_ref=null and carries only opaque archive_fact_id plus safe facts; no migration or new device verification. Exact raw bytes/digest/length/refs remain ACL-internal."}}

## UUID、根与路径约束

- `identifiers`：{"request_id":{"format":"canonical lowercase RFC 4122 UUID version 4 with lowercase hex and hyphens","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$","generated":true},"pending_intent_id":{"format":"canonical lowercase RFC 4122 UUID version 4 with lowercase hex and hyphens","pattern":"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$","generated":true},"user_intent_id":"Parsed only by the same complete anchor pattern as intent-id. Uppercase, braces, missing/extra hyphens, version/variant mismatch, trailing data, percent/escape text, a dot or path suffix, slash, backslash, colon, or non-string is global INVALID_REQUEST; it is never normalized.","device_ref":{"formula_ref":"#/device_identity_policy/device_ref/formula","pattern":"^[0-9a-f]{64}$","public":true},"canonical_device_key_internal":{"formula_ref":"#/device_identity_policy/internal_canonical_device_key/formula","pattern":"^[0-9a-f]{64}$","public":false,"boundary":"ACL_PROTECTED_INTERNAL_ONLY"}}
- `canonical_root`：{"selection":"The production composition selects one current-user OS known state root and exposes no CLI, environment, file-content, symlink, or relative-path override.","acl":"Root and subdirectories are restricted to the current OS user before use.","allowed_subdirectories":["auth","locks","intents","intent-history","legacy-quarantine"],"all_parent_components":"Every selected root, intermediate directory, target, and temporary path must resolve beneath the already-resolved canonical root and be checked with an OS no-follow/reparse-safe primitive on open where supported; pre/post lstat-style symlink and reparse checks cover stale-entry and replacement races. Any escape, swap, link, junction, mount/reparse redirection, or non-directory is rejected closed."}
- `path_derivation`：{"authority":"auth/<canonical-device-key-internal>.json","lock":"locks/<canonical-device-key-internal>.lock","active_pending":"intents/<device_ref>.json","history":"intent-history/<validated-record-intent-uuid>.<closed-resolution-token>.json","local_disposition":"intent-history/<validated-record-intent-uuid>.local-disposition-recorded.json","closed_resolution_tokens":["aborted","rejected","mismatch","verified","local-disposition-recorded"],"rule":"Public active/history paths use only validated device_ref or intent UUID plus closed literals. ACL-protected internal auth/lock/locator/quarantine paths may use canonical_device_key_internal. No user-controlled or raw-serial path segment is joined, and canonical is never printed or serialized publicly.","temporary":"Random lowercase-hex-only hidden temporary basename in the same allowed directory and volume as the final path; O_EXCL/no-follow semantics, fsync, atomic replacement/rename, and link/reparse recheck before and after replacement.","internal_intent_locator":"intents/.locators/<validated-record-intent-uuid>.json","legacy_active_quarantine":"legacy-quarantine/active/<validated-intent-uuid>.<lowercase-original-sha256>.original.bin","legacy_history_quarantine":"legacy-quarantine/history/<validated-intent-uuid>.<lowercase-original-sha256>.original.bin","legacy_audit_quarantine":"legacy-quarantine/audit/<validated-intent-uuid>.<lowercase-original-sha256>.original.bin","legacy_local_disposition":"intent-history/<validated-intent-uuid>.legacy-local-disposition-recorded.json","locator":"intents/.locators/<validated-intent-uuid>.json","locator_tombstone":"intents/.locators/<validated-intent-uuid>.tombstone.json","quarantine_manifest":"legacy-quarantine/<active|history|audit>/<validated-intent-uuid>.<lowercase-original-sha256>.manifest.json"}
- `reject`：["absolute path","drive-qualified or UNC path","either slash direction","colon or alternate stream","dot or dotdot segment","percent/escape decoding","trailing suffix","uppercase/brace/malformed UUID","symlink","junction or other reparse point","path resolving outside canonical root","path-to-path race or swap","short or malformed device_ref used as a path segment"]
- `errors`：Return fixed INTERNAL_ERROR/INVALID_REQUEST rows only; never echo the controllable identifier/path, resolved path, OS exception, or raw value.

## SSID 校验器与零泄漏面

- 单次读取：Each invocation reads at most one target input through echo-free TTY or controlled stdin; it is discarded after the in-memory comparison or approved open apply ends.
- framing：{"remove_only":"At most one terminating input line ending: CRLF removes both bytes; otherwise LF or CR removes one byte.","no_terminating_line_ending":"The bytes are still candidate content and are accepted only if the selected validator passes.","reject_remaining":"Any remaining or embedded CR or LF is rejected without echo.","framing_changes_content":false}
- `open_ssid_shell_safe`：{"id":"OPEN_SSID_SHELL_SAFE_V2","applies_to":"Open-network apply input only, plus open-target approval input that must later authorize exactly the same open apply bytes.","regex":"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$","byte_length":{"min":1,"max":32,"encoding":"ASCII subset of UTF-8"},"first_character":"ASCII alphanumeric","remaining_characters":"ASCII alphanumeric, dot, underscore, hyphen","spaces_unicode_quotes_metacharacters":"Rejected; this validator never relaxes for software AP names.","consumer_exception":{"operation":"wifi.connect","mode":"apply","security":"open","allowed_copies":["structured ADB subprocess argv for the one open-network apply call","remote shell/cmd target argument for that same call"],"same_invocation_only":true,"forbidden_copies":["other subprocess argv","environment","stdin-to-ADB","logs","stdout/stderr","JSON result","state","pending","history","evidence","temporary/debug files","error/diagnostic/plan text","later invocation"]}}
- `protected_ssid_exact_bytes`：{"id":"PROTECTED_SSID_EXACT_BYTES_V2","applies_to":"wifi.manual human-report=completed with security wpa2 or wpa3; wifi.status and wifi.recover use the same memory-only bytes grammar because they compare a user-supplied current target without passing it to ADB.","length":"Complete valid UTF-8 byte length 1 through 32 inclusive; measured on content bytes after only line-ending framing removal.","preserve_exactly":["letter case","leading ordinary U+0020 spaces","trailing ordinary U+0020 spaces","internal ordinary U+0020 spaces","punctuation","graphic Unicode","original UTF-8 encoding sequence (no normalization)"],"forbidden_transforms":["strip or trim content","collapse spaces","Unicode normalization NFC/NFD/NFKC/NFKD","casefold or lower/upper case","locale or OEM rewriting","escape/unescape","re-encode after normalization"],"reject":["empty","more than 32 UTF-8 bytes","invalid UTF-8","NUL U+0000","remaining or embedded CR","remaining or embedded LF","surrogate/non-scalar input"],"comparison":"Decode only to validate the complete byte sequence, then compare the original network association bytes with the original input content bytes for exact equality in process memory. No parser-side trim/casefold/SSID rewrite may be used.","forbidden_surfaces":["ADB argv","ADB environment","stdin-to-ADB","log or trace","stdout/stderr","JSON result","state","pending","history","evidence","error or diagnostic","plan or manifest","temporary file","cross-invocation resume"],"emitted":"Only fixed booleans or counts such as exact comparison succeeded and number of fresh samples; never the target bytes or a reversible encoding."}

分支绑定：

- `wifi.connect` / mode=apply,security=open / `ssid-stdin` → `open_ssid_shell_safe`
- `auth.approve-open` / live open-apply authorization / `ssid-stdin` → `open_ssid_shell_safe`
- `wifi.manual` / human-report=completed,security=wpa2|wpa3 / `ssid-stdin` → `protected_ssid_exact_bytes`
- `wifi.status` / memory-only current-association comparison / `ssid-stdin` → `protected_ssid_exact_bytes`
- `wifi.recover` / memory-only diagnostic comparison without target-based pending verification / `ssid-stdin` → `protected_ssid_exact_bytes`

禁止分支：["wifi.connect dry_run ssid-stdin","wifi.connect apply wpa2 or wpa3 ssid-stdin","wifi.manual waiting/cancelled/abnormal ssid-stdin"]

## CLI operation 与封闭选项

| CLI | JSON operation | modes | options |
|---|---|---|---|
| `inventory` | `inventory` | `read_only` | — |
| `check` | `check` | `read_only` | `serial`, `lock-wait-ms` |
| `wifi status` | `wifi.status` | `read_only` | `serial`, `ssid-stdin`, `lock-wait-ms` |
| `wifi connect` | `wifi.connect` | `dry_run`, `apply` | `serial`, `security`, `mode`, `ssid-stdin`, `lock-wait-ms` |
| `wifi manual` | `wifi.manual` | `manual_report` | `serial`, `security`, `human-report`, `ssid-stdin`, `lock-wait-ms` |
| `wifi recover` | `wifi.recover` | `read_only` | `serial`, `ssid-stdin`, `lock-wait-ms` |
| `google guide` | `google.guide` | `read_only` | `serial`, `lock-wait-ms` |
| `google verify` | `google.verify` | `manual_report` | `serial`, `human-report`, `lock-wait-ms` |
| `auth register` | `auth.register` | `local_mutation` | `serial`, `alias`, `ttl-minutes`, `purpose`, `actions` |
| `auth list` | `auth.list` | `local_read_only` | — |
| `auth revoke` | `auth.revoke` | `local_mutation` | `serial` |
| `auth approve-open` | `auth.approve-open` | `local_mutation` | `serial`, `ssid-stdin`, `approval-ref` |
| `intent list` | `intent.list` | `local_read_only` | — |
| `intent dispose` | `intent.dispose` | `local_mutation` | `intent-id`, `serial`, `device-ref`, `confirm-local-disposition` |

全局解析哨兵：{"reason_code":"INVALID_REQUEST","scope":"all operations and unknown commands, including confirmation absence and every SSID/path/identifier validation failure","never_reaches_operation_dispatch":true,"zero_adb_zero_lock_zero_state":true,"envelope_identity":{"operation":"invalid_request","mode":"invalid_request","device_ref":null,"device":null,"write_dispatched":false,"observed_transition":false,"verified":null}}

## Envelope 封闭字段

- `schema_version`：constant string 2.1
- `contract_id`：constant string adbflow-phase1-v2-hardened-r1
- `request_id`：new canonical lowercase UUID version 4 for this invocation or parse-rejection envelope
- `operation`：one executable operation key, or literal invalid_request only for the global parse-rejection envelope
- `mode`：an executable mode allowed for its operation, or literal invalid_request only for that sentinel
- `device_ref`：null when no trusted device identity is involved, an established-install key/commitment failure prevents new derivation, or a canonical-free legacy disposition receipt is returned; otherwise the complete 64-lowercase-hex r1 per-install keyed device_ref. When device is non-null it must equal device.device_ref. Pure-local r1 dispose copies stored ref without K rederivation.
- `device`：null when no trusted current metadata is involved or only an untrusted migrated legacy display is being preserved; otherwise the approved keyed {device_ref, alias, masked_serial, transport:usb, model:string|null, identity_verified:boolean}. Generic/[REDACTED]/[REDACTED_MAP_...]/key-slice alias or discovery-only metadata is forbidden for a new arm/write.
- `state`：one of PASS, MANUAL_REQUIRED, BLOCKED, FAIL, NOT_RUN
- `ok`：boolean, true exactly when state is PASS; a local-disposition PASS does not imply device verification
- `write_dispatched`：monotonic boolean fact for this invocation; true exactly after its open-apply Popen call succeeded, including when pending/intent persistence or later cleanup failed; false for a pure-local dispose even when the original pending fact nested in its audit record was true
- `observed_transition`：boolean; true only for trusted pre-write negative plus trusted post-write positive dual evidence in this same open-apply invocation; false otherwise and never null
- `verified`：strict JSON tri-value true|false|null from the matched catalog row; UNKNOWN, cancellation, plan, internal faults, API37 and local disposition are null
- `verified_scope`：closed enum NONE, HOST_INVENTORY, DEVICE_BASELINE, ASSOCIATION_AND_USABLE_IP, ACCOUNT_PRESENCE_ONLY, AUTHORIZATION_METADATA, LOCAL_INTENT_METADATA, PLAN_ONLY matching the row
- `reason_code`：one key of reason_definitions used by exactly one or more exit_catalog rows; never a legacy-only v1 name
- `error`：null outside BLOCKED/FAIL; otherwise strict {code:same reason_code, sanitized_message:that reason's fixed message}; raw exception/output never appears
- `manual_action`：null unless the row is a contracted manual checkpoint; non-null exactly equals manual_actions[operation]
- `next`：null or {action:one next_action_allowed_operations, reason_code:string fixed by the producing row, automatic:false}
- `observations`：object containing only observation_contract allowed keys and types; unknown predicate keys are omitted or null and never defaulted false
- `pending_intent_id`：null when no pending intent is involved; otherwise that invocation's canonical lowercase UUID version 4, retained on active pending, archived history, local disposition, and post-Popen faults
- `data`：closed object whose roots are items, packages, authorizations, intents, dispositions; shapes and row-specific presence are in data_shapes and operation_data
- `observed_at`：UTC RFC3339/ISO-8601 timestamp from the injected clock, or null only where no trustworthy runtime observation timestamp can be constructed

Observations：{"allowed_keys":{"wifi_enabled":["boolean","null"],"airplane_mode_on":["boolean","null"],"proxy_active":["boolean","null"],"vpn_active":["boolean","null"],"portal_suspected":["boolean","null"],"associated_target":["boolean","null"],"has_usable_ip":["boolean","null"],"other_network_associated":["boolean","null"],"stable_samples":["nonnegative_integer","null"],"gms_present":["boolean","null"],"gsf_present":["boolean","null"],"vending_present":["boolean","null"],"google_type_count":["nonnegative_integer","null"],"pending_intent_count":["nonnegative_integer","null"],"saved_network_count_unknown":["boolean","null"],"state_commit_failed":["boolean"],"lock_release_failed":["boolean"],"lock_ownership_lost":["boolean"],"transport_calls":["nonnegative_integer"],"device_read_calls":["nonnegative_integer"],"write_start_calls":["nonnegative_integer"],"authorization_check_performed":["boolean"],"local_disposition_confirmed":["boolean"]},"unknown_rule":"An unknown predicate key is omitted or JSON null; it is never populated as false, zero, an empty stable sample, or a guessed association. Fixed cleanup/call counters are nonnegative integers.","forbidden":["raw serial","raw or encoded target SSID","BSSID","MAC","raw IP address","account name","password","OTP","token","Cookie","raw subprocess output","raw exception/path text","confirmation input value"],"cleanup_diagnostics":"state_commit_failed, lock_release_failed, and lock_ownership_lost are fixed non-secret diagnostics orthogonal to the committed outcome; they never rewrite reason/status/verified/write/transition/device/pending facts."}

## 数据 shape 与 operation data

- `object`：{"type":"object","additionalProperties":false,"properties":["items","packages","authorizations","intents","dispositions"],"absent_field":"omit","null_fields":"forbidden"}
- `inventory_item`：{"additionalProperties":false,"required":["device_ref","alias","masked_serial","state","model","product","device","usb_eligible"],"properties":{"device_ref":{"type":"device_ref|null","null_rule":"null only for explicit non-persistent discovery when no valid trusted installation identity is available; never a process-temp substitute","placeholder_rule":"MAP/generic/process-temporary placeholder must have device_ref=null; placeholder with nonnull trusted ref is forbidden and never satisfies trusted metadata or persistence"},"alias":{"type":"opaque_serial_alias"},"masked_serial":{"type":"masked_serial"},"state":{"enum":["device","offline","unauthorized","no permissions","authorizing","recovery","sideload","bootloader","host","unknown"]},"model":{"type":"safe_model|null","null_when":"descriptor absent or rejected by whitelist"},"product":{"type":"safe_model|null"},"device":{"type":"safe_model|null"},"usb_eligible":{"type":"boolean","true_rule":"state=device and serial matches canonical USB pattern"}}}
- `packages`：{"additionalProperties":false,"optional_keys":["gms","gsf","vending"],"each":{"additionalProperties":false,"required":["present","version","version_code"],"properties":{"present":{"type":"boolean"},"version":{"type":"safe_version|null","null_when":"not observed or untrusted whitelist"},"version_code":{"type":"nonnegative_integer|null","null_when":"not observed"}}}}
- `authorization`：{"additionalProperties":false,"required":["device_ref","alias","masked_serial","transport","created_at","expires_at","revoked","purpose","actions","not_timeprice","approved_open_refs"],"properties":{"device_ref":{"type":"device_ref","pattern":"^[0-9a-f]{64}$"},"alias":{"type":"keyed_opaque_alias","pattern":"^device-[0-9a-f]{10}$","forbids":["[REDACTED]","key-slice alias","process-temp fallback"]},"masked_serial":{"type":"keyed_masked_serial","pattern":"^\\[REDACTED_HMAC_[0-9a-f]{16}\\]$","forbids":["[REDACTED]","[REDACTED_MAP_...]","[REDACTED_SHA256_...]"]},"transport":{"const":"usb"},"created_at":{"type":"utc_iso8601"},"expires_at":{"type":"utc_iso8601"},"revoked":{"type":"boolean"},"purpose":{"enum":["phase1-readonly","phase1-open-wifi","phase1-google-readonly","phase1-acceptance"]},"actions":{"type":"array","uniqueItems":true,"order":"lexicographic","items":{"enum":["check","wifi_status","wifi_open_apply","wifi_protected_verify","wifi_recover","google_guide","google_verify"]}},"not_timeprice":{"const":true},"approved_open_refs":{"type":"array","uniqueItems":true,"order":"lexicographic","items":{"type":"approval-ref"}}}}
- `pending_intent`：{"schema_ref":"#/pending_intent_schema","runtime_validator":"Reject every missing/extra field and every phase/write/verified invariant violation before list or use."}
- `local_disposition_audit`：{"schema_ref":"#/local_disposition_audit_schema","immutable":true}
- `legacy_2_0_pending`：{"schema_ref":"#/legacy_2_0_pending_intent_schema","internal_quarantine_only":true,"forbidden_in_public_envelope":true}
- `legacy_2_0_local_disposition_audit`：{"schema_ref":"#/legacy_2_0_local_disposition_audit_schema","internal_quarantine_only":true,"forbidden_in_public_envelope":true}
- `legacy_2_0_quarantine_envelope`：{"schema_ref":"#/legacy_2_0_quarantine_schema","internal_quarantine_only":true,"forbidden_in_public_envelope":true}
- `protected_internal_intent_locator`：{"schema_ref":"#/protected_internal_intent_locator_schema","internal_only":true,"forbidden_in_public_envelope":true}
- `local_disposition_response`：{"anyOf":[{"record_type":"local_disposition_audit","schema_ref":"#/local_disposition_audit_schema"},{"record_type":"legacy_local_disposition_receipt","schema_ref":"#/legacy_local_disposition_receipt_schema"}],"discriminator":"record_type"}
- `legacy_local_disposition_receipt`：{"schema_ref":"#/legacy_local_disposition_receipt_schema","immutable":true,"device_ref":null}
- `legacy_2_0_quarantine_manifest`：{"schema_ref":"#/legacy_2_0_quarantine_schema","internal_quarantine_only":true,"raw_member_separate":true}
- `protected_internal_legacy_intent_locator`：{"schema_ref":"#/protected_internal_legacy_intent_locator_schema","internal_only":true}

- `inventory`：{"items":{"required":true,"array":true,"shape":"inventory_item","empty_allowed":true,"present_on_reason_codes":["INVENTORY_OBSERVED"]}}
- `check`：{"packages":{"required":false,"array":false,"shape":"packages","present_on_reason_codes":["DEVICE_BASELINE_VERIFIED"]}}
- `wifi.status`：{}
- `wifi.connect`：{}
- `wifi.manual`：{}
- `wifi.recover`：{}
- `google.guide`：{}
- `google.verify`：{"packages":{"required":false,"array":false,"shape":"packages","present_on_reason_codes":["GOOGLE_ACCOUNT_OBSERVED","ACCOUNT_NOT_OBSERVED","GMS_UNAVAILABLE"]}}
- `auth.register`：{"authorizations":{"required":true,"array":true,"shape":"authorization","length":1,"present_on_reason_codes":["AUTHORIZATION_REGISTERED"]}}
- `auth.list`：{"authorizations":{"required":true,"array":true,"shape":"authorization","empty_allowed":true,"present_on_reason_codes":["AUTHORIZATION_LISTED"]}}
- `auth.revoke`：{"authorizations":{"required":true,"array":true,"shape":"authorization","length":1,"present_on_reason_codes":["AUTHORIZATION_REVOKED"]}}
- `auth.approve-open`：{"authorizations":{"required":true,"array":true,"shape":"authorization","length":1,"present_on_reason_codes":["OPEN_NETWORK_APPROVED"]}}
- `intent.list`：{"intents":{"required":true,"array":true,"shape":"pending_intent","empty_allowed":true,"schema_version":"2.1","present_on_reason_codes":["INTENT_LISTED"],"required_item_field":"device_ref","forbidden_item_fields":["canonical_device_key"],"legacy_2_0_present":"FAIL_CLOSED_INTERNAL_ERROR_NEVER_SERIALIZE"}}
- `intent.dispose`：{"dispositions":{"required":true,"array":true,"shape":"local_disposition_response","length":1,"schema_version":"2.1","present_on_reason_codes":["LOCAL_DISPOSITION_RECORDED"],"required_item_fields":["record_type","intent_id","resolution","locally_confirmed","confirmation_channel"],"forbidden_item_fields":["canonical_device_key","original_pending_canonical_sha256","raw_serial","K_install"],"stored_ref_without_key":true,"allowed_shapes":[{"record_type":"local_disposition_audit","schema_ref":"#/local_disposition_audit_schema"},{"record_type":"legacy_local_disposition_receipt","schema_ref":"#/legacy_local_disposition_receipt_schema"}],"discriminator":"record_type","legacy_receipt_device_ref":null}}

Local state writes：{"inventory":[],"check":[],"wifi.status":[],"wifi.manual":[],"google.guide":[],"google.verify":[],"wifi.connect":{"dry_run":[],"apply":["arm_secret_free_pending_before_popen_start","persist_dispatched_fact_after_popen_success","persist_verified_true_or_false_fact_when_established","archive_aborted_when_popen_not_started","archive_rejected_or_mismatch_after_trusted_terminal_negative","archive_verified_same_invocation_positive_or_already_durable_verified_true"]},"wifi.recover":["finalize_only_an_already_durable_verified_true_fact_without_new_target_inference"],"auth.register":["locked_authorization_rmw_preserving_monotonic_epoch"],"auth.revoke":["locked_authorization_rmw_and_exactly_once_epoch_increment"],"auth.approve-open":["locked_authorization_and_approval_metadata_rmw_preserving_monotonic_epoch"],"auth.list":[],"intent.list":[],"intent.dispose":["locked_atomic_local_disposition_archive_and_redacted_audit"]}

## 完整 reason 定义

| reason_code | status/rc | allowed verified | 固定 message |
|---|---:|---|---|
| `INVENTORY_OBSERVED` | `PASS/0` | `true` | The host inventory was observed through the pinned ADB client. |
| `DEVICE_BASELINE_VERIFIED` | `PASS/0` | `true` | The explicitly requested device matched its authorization and a certified release combination. |
| `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS/0` | `true` | The target SSID association and a usable IP remained stable in trusted read-only observations. |
| `ALREADY_SATISFIED` | `PASS/0` | `true` | The target was already associated with a usable IP before any write dispatch. |
| `GOOGLE_ACCOUNT_OBSERVED` | `PASS/0` | `true` | A current Google account type count was observed after the human confirmation; no account was added by this tool. |
| `AUTHORIZATION_REGISTERED` | `PASS/0` | `true` | Local authorization metadata was registered for an exact currently connected USB device. |
| `AUTHORIZATION_LISTED` | `PASS/0` | `true` | Sanitized local authorization metadata was listed. |
| `AUTHORIZATION_REVOKED` | `PASS/0` | `true` | Local authorization was revoked for the exact device. |
| `OPEN_NETWORK_APPROVED` | `PASS/0` | `true` | An opaque local open-network approval was bound to the supplied target without storing its SSID. |
| `INTENT_VERIFIED_SATISFIED` | `PASS/0` | `true` | A trusted same-invocation verification fact was already durable with the pending intent and was finalized locally; no cross-target association, fresh target observation, or new write was used. |
| `INTENT_LISTED` | `PASS/0` | `true` | Pending intent metadata without secrets was listed. |
| `WIFI_HUMAN_INPUT_REQUIRED` | `MANUAL_REQUIRED/10` | `null` | Protected Wi-Fi remains a human phone-settings checkpoint; AdbFlow accepts no credential. |
| `GOOGLE_HUMAN_GUIDANCE_REQUIRED` | `MANUAL_REQUIRED/10` | `null` | The Google account step is a static human checkpoint; AdbFlow opened no screen and handled no credential. |
| `GOOGLE_HUMAN_REPORT_WAITING` | `MANUAL_REQUIRED/10` | `null` | The human reported the Google step is still in progress; no target probe followed. |
| `UNVERIFIED_COMBO` | `BLOCKED/20` | `false` | This API and OEM combination is not in the frozen certified release matrix. |
| `UNSUPPORTED_OS` | `BLOCKED/20` | `null` | The observed API level is outside the candidate range API 30 through 36; API 37 is a non-production, zero-write boundary. |
| `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | No current local authorization matches the exact device serial and requested action. |
| `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | The local authorization for the exact device is expired or revoked. |
| `PERMISSION_DENIED` | `BLOCKED/20` | `false` | The device shell identity or command interface lacks a required permission. |
| `DEVICE_LOCKED` | `BLOCKED/20` | `null` | Another AdbFlow process or operation owns the canonical device lock. |
| `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | The explicit ADB target transport is absent, offline, or disconnected. |
| `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | The fixed production ADB path, file hash, size, version pin, or client trust verification did not match the frozen pin. |
| `READ_TIMEOUT` | `BLOCKED/20` | `null` | A bounded read-only ADB observation timed out; no write was dispatched by this operation. |
| `STATE_CONFLICT` | `BLOCKED/20` | `false` | Current Wi-Fi, VPN, proxy, portal, or human-reported state conflicts with automatic continuation. |
| `WIFI_DISABLED` | `BLOCKED/20` | `false` | Wi-Fi is disabled; AdbFlow does not toggle it. |
| `GMS_UNAVAILABLE` | `BLOCKED/20` | `false` | A required Google package was not observed. |
| `NETWORK_UNAVAILABLE` | `BLOCKED/20` | `false` | A usable current network connection was not observed. |
| `GOOGLE_RISK_CONTROL` | `BLOCKED/20` | `false` | The human reported a challenge or risk-control condition; no probe, retry, or bypass follows. |
| `CREDENTIAL_CHANNEL_UNAVAILABLE` | `BLOCKED/20` | `null` | Protected Wi-Fi credentials are accepted only in the phone system UI; use wifi manual. |
| `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | Popen success established an irreversible write-dispatched fact, but no trusted same-invocation terminal observation proved the outcome; pending is retained and automatic resend is forbidden. |
| `IDENTITY_MISMATCH` | `BLOCKED/20` | `false` | Observed API, manufacturer, model, or product identity conflicts with the authorized exact device. |
| `PENDING_INTENT` | `BLOCKED/20` | `null` | An unresolved local write intent blocks new writes for this canonical device; restart, unknown association, or another target's state cannot auto-archive it, so only explicit local disposition can resolve it. |
| `CONNECT_REJECTED` | `FAIL/30` | `false` | The dispatched association request was explicitly rejected or a confirmed receipt did not achieve it. |
| `VERIFICATION_MISMATCH` | `FAIL/30` | `false` | Trusted final read-only observations conflict with the required state predicate. |
| `WRONG_ACCOUNT` | `FAIL/30` | `false` | The human explicitly reported that the selected account was wrong; no probe followed. |
| `ACCOUNT_NOT_OBSERVED` | `FAIL/30` | `false` | Trusted account observation after the human completion report showed no target Google account type. |
| `INTERNAL_ERROR` | `FAIL/30` | `null` | AdbFlow stopped on an internal invariant or local infrastructure fault without trustworthy target-state verification. |
| `PLAN_ONLY` | `NOT_RUN/40` | `null` | A dry-run plan was produced with zero ADB calls, zero locks, and zero state writes. |
| `INVALID_REQUEST` | `NOT_RUN/40` | `null` | The request did not match the closed command, option, type, multiplicity, or value contract. |
| `USER_CANCELLED` | `NOT_RUN/40` | `null` | Cancellation was observed before a Popen call succeeded; no state-changing request was dispatched by this invocation. |
| `WRITE_NOT_DISPATCHED` | `NOT_RUN/40` | `null` | Transport evidence proves the state-change request was never handed to ADB. |
| `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | `NOT_RUN/40` | `false` | Authorization expired or was revoked at the final pre-Popen epoch check; no state-changing request was dispatched. |
| `NO_PENDING_INTENT` | `NOT_RUN/40` | `false` | No pending write intent exists for the canonical device. |
| `HUMAN_REPORT_CANCELLED` | `NOT_RUN/40` | `null` | The human reported cancellation; no target probe or state change followed. |
| `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | Required observation was missing, ambiguous, malformed, contradictory, or otherwise insufficient; no target write occurred. |
| `LOCAL_DISPOSITION_RECORDED` | `PASS/0` | `null` | An explicit local disposition was durably recorded as redacted intent history; no device state was verified and no write was sent by this invocation. |

## 冻结的可达面

| reason | operations（由出口表推导） | 约束 |
|---|---|---|
| `USER_CANCELLED` | `auth.register`, `check`, `google.guide`, `google.verify`, `inventory`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | {"only_pre_popen":true,"verified":null} |
| `PRODUCTION_ADB_UNTRUSTED` | `auth.register`, `check`, `google.guide`, `google.verify`, `inventory`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | {"trust_pin_requiring_only":true,"zero_write_verified_note":"verified=false records definite pin failure; device write is zero"} |
| `UNSUPPORTED_OS` | `check`, `google.guide`, `google.verify`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | {"api37_and_other_out_of_range":true,"verified":null,"zero_write":true,"never_production_observation":true} |
| `OBSERVATION_UNAVAILABLE` | `auth.register`, `check`, `google.guide`, `google.verify`, `inventory`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | {"verified":null,"zero_write":true} |
| `AUTHORIZATION_EXPIRED` | `auth.approve-open`, `check`, `google.guide`, `google.verify`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | {"live_authorization_check_only":true,"verified":false} |
| `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | `wifi.connect` | {"live_authorization_check_only":true,"verified":false,"zero_write":true} |
| `DEVICE_UNAUTHORIZED` | `auth.approve-open`, `auth.revoke`, `check`, `google.guide`, `google.verify`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | {"includes_local_metadata_revoke_not_dispose":true,"verified":false} |
| `OUTCOME_UNKNOWN` | `wifi.connect` | {"only_after_irreversible_popen_success":true,"verified":null,"write_dispatched":true} |
| `LOCAL_DISPOSITION_RECORDED` | `intent.dispose` | {"verified":null,"zero_transport":true,"zero_device_write":true} |
| `INTERNAL_ERROR` | `auth.approve-open`, `auth.list`, `auth.register`, `auth.revoke`, `check`, `google.guide`, `google.verify`, `intent.dispose`, `intent.list`, `inventory`, `wifi.connect`, `wifi.manual`, `wifi.recover`, `wifi.status` | {"verified":null,"preserves_existing_pending_and_post_popen_facts":true} |

## operation × phase × state/cancel/fault 出口表

下表每一行都定义一个可返回组合。`state` 是条件/证据状态轴，`status/rc` 是结果；未知一律 `verified=null`。`W/T` 分别是 `write_dispatched`/`observed_transition`。

### `inventory`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `host_inventory_read` | `HOST_INVENTORY_OBSERVED` | `NOT_REQUESTED` | `NONE` | `INVENTORY_OBSERVED` | `PASS/0` | `true` | `HOST_INVENTORY` | `F/F` | `NONE` |
| `trust_check` | `PRODUCTION_CLIENT_PIN_MISMATCH` | `NOT_REQUESTED` | `PRODUCTION_ADB_PIN_OR_VERSION_FAILURE` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `host_inventory_read` | `AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `host_inventory_read` | `DEFINITE_TRANSPORT_ABSENCE` | `NOT_REQUESTED` | `LAUNCH_ERROR_OR_DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `host_inventory_read` | `READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `host_inventory_read` | `EMPTY_MALFORMED_OVERSIZE_OR_AMBIGUOUS_OUTPUT` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `host_call_boundary` | `CANCEL_OBSERVED_BEFORE_HOST_CALL` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `result_commit` | `LOCAL_OR_INVARIANT_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `check`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `authorization_precheck` | `AUTH_EXPIRED_OR_REVOKED` | `NOT_REQUESTED` | `NONE` | `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `AUTH_MISSING_OR_ACTION_FORBIDDEN` | `NOT_REQUESTED` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `trust_check` | `PRODUCTION_CLIENT_PIN_MISMATCH` | `NOT_REQUESTED` | `PRODUCTION_ADB_PIN_OR_VERSION_FAILURE` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `CANONICAL_LOCK_BUSY` | `NOT_REQUESTED` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `LOCK_ACQUIRE_OR_OWNERSHIP_FAULT` | `NOT_REQUESTED` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `DEFINITE_TRANSPORT_ABSENCE` | `NOT_REQUESTED` | `DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `IDENTITY_SAMPLE_UNKNOWN_OR_INCOMPLETE` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `CANCEL_OBSERVED_BEFORE_POPEN` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `SDK_OUTSIDE_30_THROUGH_36_OR_API37` | `NOT_REQUESTED` | `NONE` | `UNSUPPORTED_OS` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_COMBO_NOT_CERTIFIED` | `NOT_REQUESTED` | `NONE` | `UNVERIFIED_COMBO` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_IDENTITY_CONTRADICTS_AUTHORIZATION` | `NOT_REQUESTED` | `NONE` | `IDENTITY_MISMATCH` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `identity_read` | `CERTIFIED_AUTHORIZED_IDENTITY` | `NOT_REQUESTED` | `NONE` | `DEVICE_BASELINE_VERIFIED` | `PASS/0` | `true` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `result_commit` | `LOCAL_OR_INVARIANT_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `wifi.status`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `authorization_precheck` | `AUTH_EXPIRED_OR_REVOKED` | `NOT_REQUESTED` | `NONE` | `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `AUTH_MISSING_OR_ACTION_FORBIDDEN` | `NOT_REQUESTED` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `trust_check` | `PRODUCTION_CLIENT_PIN_MISMATCH` | `NOT_REQUESTED` | `PRODUCTION_ADB_PIN_OR_VERSION_FAILURE` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `CANONICAL_LOCK_BUSY` | `NOT_REQUESTED` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `LOCK_ACQUIRE_OR_OWNERSHIP_FAULT` | `NOT_REQUESTED` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `DEFINITE_TRANSPORT_ABSENCE` | `NOT_REQUESTED` | `DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `EMPTY_MALFORMED_MIXED_OR_AMBIGUOUS_SAMPLES` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `CANCEL_OBSERVED_BEFORE_POPEN` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `SDK_OUTSIDE_30_THROUGH_36_OR_API37` | `NOT_REQUESTED` | `NONE` | `UNSUPPORTED_OS` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_COMBO_NOT_CERTIFIED` | `NOT_REQUESTED` | `NONE` | `UNVERIFIED_COMBO` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_IDENTITY_CONTRADICTS_AUTHORIZATION` | `NOT_REQUESTED` | `NONE` | `IDENTITY_MISMATCH` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `target_observation` | `TWO_FRESH_CONSISTENT_COMPLETE_POSITIVES` | `NOT_REQUESTED` | `NONE` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `TWO_TRUSTED_DISABLED_SAMPLES` | `NOT_REQUESTED` | `NONE` | `WIFI_DISABLED` | `BLOCKED/20` | `false` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `TRUSTED_NEGATIVE_TARGET_WITH_OTHER_NETWORK` | `NOT_REQUESTED` | `NONE` | `STATE_CONFLICT` | `BLOCKED/20` | `false` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `TWO_TRUSTED_NEGATIVE_SAMPLES_TARGET_ABSENT_OR_NO_IP` | `NOT_REQUESTED` | `NONE` | `VERIFICATION_MISMATCH` | `FAIL/30` | `false` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `result_commit` | `LOCAL_OR_INVARIANT_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `wifi.connect`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `request_validation` | `VALID_DRY_RUN_PLAN` | `NOT_APPLICABLE` | `NONE` | `PLAN_ONLY` | `NOT_RUN/40` | `null` | `PLAN_ONLY` | `F/F` | `NONE` |
| `authorization_precheck` | `PROTECTED_BRANCH_AUTH_EXPIRED_OR_REVOKED` | `NOT_APPLICABLE` | `NONE` | `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `PROTECTED_BRANCH_AUTH_MISSING_OR_FORBIDDEN` | `NOT_APPLICABLE` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `protected_channel_gate` | `PROTECTED_CREDENTIAL_CHANNEL_ONLY` | `NOT_APPLICABLE` | `NONE` | `CREDENTIAL_CHANNEL_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `authorization_precheck` | `PROTECTED_BRANCH_LOCAL_OR_INVARIANT_FAULT` | `NOT_APPLICABLE` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `authorization_precheck` | `OPEN_BRANCH_AUTH_EXPIRED_OR_REVOKED` | `NOT_REQUESTED` | `NONE` | `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `OPEN_BRANCH_AUTH_MISSING_ACTION_FORBIDDEN_OR_APPROVAL_ABSENT` | `NOT_REQUESTED` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `OPEN_BRANCH_LOCAL_OR_INVARIANT_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `trust_check` | `PRODUCTION_CLIENT_PIN_MISMATCH` | `NOT_REQUESTED` | `PRODUCTION_ADB_PIN_OR_VERSION_FAILURE` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `CANONICAL_LOCK_BUSY` | `NOT_REQUESTED` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `LOCK_ACQUIRE_OWNERSHIP_OR_EPOCH_FAULT` | `NOT_REQUESTED` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `pending_lookup` | `EXISTING_PENDING_HAS_DURABLE_SAME_INVOCATION_VERIFIED_FACT` | `NOT_REQUESTED` | `NONE` | `INTENT_VERIFIED_SATISFIED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `VERIFIED_ARCHIVED` |
| `pending_lookup` | `RESTART_OR_NO_LIVE_ASSOCIATION_OR_OTHER_TARGET_CANNOT_VERIFY_A` | `NOT_REQUESTED` | `NONE` | `PENDING_INTENT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `pending_lookup` | `PENDING_RECORD_SCHEMA_OR_EPOCH_UNREADABLE` | `NOT_REQUESTED` | `STATE_READ_OR_VALIDATION_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `DEFINITE_TRANSPORT_ABSENCE` | `NOT_REQUESTED` | `DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `IDENTITY_SAMPLE_UNKNOWN_OR_INCOMPLETE` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `CANCEL_OBSERVED_BEFORE_ARM` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `SDK_OUTSIDE_30_THROUGH_36_OR_API37` | `NOT_REQUESTED` | `NONE` | `UNSUPPORTED_OS` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_COMBO_NOT_CERTIFIED` | `NOT_REQUESTED` | `NONE` | `UNVERIFIED_COMBO` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_IDENTITY_CONTRADICTS_AUTHORIZATION` | `NOT_REQUESTED` | `NONE` | `IDENTITY_MISMATCH` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `wifi_help_read` | `OPEN_CONNECT_CAPABILITY_NOT_TRUSTWORTHY_OR_ABSENT` | `NOT_REQUESTED` | `CAPABILITY_OUTPUT_UNINTERPRETABLE_OR_NEGATIVE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `TWO_FRESH_CONSISTENT_COMPLETE_POSITIVES` | `NOT_REQUESTED` | `NONE` | `ALREADY_SATISFIED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `TWO_TRUSTED_DISABLED_SAMPLES` | `NOT_REQUESTED` | `NONE` | `WIFI_DISABLED` | `BLOCKED/20` | `false` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `TRUSTED_NEGATIVE_TARGET_WITH_OTHER_NETWORK_OR_TARGET_WITHOUT_IP` | `NOT_REQUESTED` | `NONE` | `STATE_CONFLICT` | `BLOCKED/20` | `false` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `TWO_TRUSTED_NEGATIVE_SAMPLES_NOT_CLEAR_FOR_SAFE_PATH` | `NOT_REQUESTED` | `NONE` | `VERIFICATION_MISMATCH` | `FAIL/30` | `false` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `EMPTY_MALFORMED_OVERSIZE_MIXED_DRIFT_OR_UNKNOWN_SAMPLE` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `DEFINITE_TRANSPORT_ABSENCE` | `NOT_REQUESTED` | `DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `CANCEL_OBSERVED_BEFORE_ARM` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `conflict_observation` | `ANY_ROUTE_VPN_PROXY_OR_PORTAL_STATE_UNKNOWN` | `NOT_REQUESTED` | `CONFLICT_OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `conflict_observation` | `TRUSTED_VPN_PROXY_AIRPLANE_OR_PORTAL_CONFLICT_PRESENT` | `NOT_REQUESTED` | `CONFLICT_PRESENT` | `STATE_CONFLICT` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `final_authorization_check` | `EPOCH_OR_TTL_STATE_NOT_AUTHORIZED_BEFORE_ARM` | `NOT_REQUESTED` | `NONE` | `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | `NOT_RUN/40` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `final_authorization_check` | `APPROVAL_OR_ACTION_MISSING_FORBIDDEN_BEFORE_ARM` | `NOT_REQUESTED` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `final_authorization_check` | `LOCAL_EPOCH_OR_AUTH_RMW_FAULT_BEFORE_ARM` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `pending_arm` | `WRITE_AHEAD_PENDING_COMMIT_FAILED` | `NOT_REQUESTED` | `STATE_COMMIT_FAILED` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `popen_start_decision` | `REVOKE_EPOCH_COMMITTED_BEFORE_POPEN_START` | `NOT_REQUESTED` | `REVOKE_EPOCH_BEFORE_POPEN` | `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | `NOT_RUN/40` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `ABORTED_ARCHIVED` |
| `popen_start_decision` | `REVOKE_EPOCH_COMMITTED_AND_ABORT_ARCHIVE_FAILED` | `NOT_REQUESTED` | `REVOKE_EPOCH_BEFORE_POPEN_ABORT_COMMIT_FAILED` | `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | `NOT_RUN/40` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `ARMED_RETAINED` |
| `popen_start_decision` | `AUTHORIZATION_MISSING_AT_EPOCH_RECHECK` | `NOT_REQUESTED` | `AUTHORIZATION_LOST_AT_RECHECK` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `ABORTED_ARCHIVED` |
| `popen_start_decision` | `LOCK_OWNERSHIP_OR_FENCE_LOST_BEFORE_POPEN_START` | `NOT_REQUESTED` | `LOCK_OWNERSHIP_LOST_BEFORE_POPEN` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `ARMED_RETAINED` |
| `popen_start_decision` | `CANCEL_OBSERVED_AFTER_ARM_BEFORE_POPEN` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL_BEFORE_POPEN` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `ABORTED_ARCHIVED` |
| `popen_start_decision` | `CANCEL_OBSERVED_AND_ABORT_ARCHIVE_FAILED` | `OBSERVED_BEFORE_POPEN` | `ABORT_COMMIT_FAILED` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `ARMED_RETAINED` |
| `popen_invoke` | `POPEN_LAUNCH_FAILED_OR_NOT_STARTED` | `NOT_REQUESTED` | `POPEN_NOT_STARTED` | `WRITE_NOT_DISPATCHED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `ABORTED_ARCHIVED` |
| `popen_invoke` | `POPEN_NOT_STARTED_AND_ABORT_ARCHIVE_FAILED` | `NOT_REQUESTED` | `ABORT_COMMIT_FAILED_AFTER_POPEN_NOT_STARTED` | `WRITE_NOT_DISPATCHED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `ARMED_RETAINED` |
| `popen_invoke` | `CANCEL_RETURNED_WITH_TRANSPORT_PROVING_NOT_INITIATED` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL_AT_LAUNCH` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `ABORTED_ARCHIVED` |
| `popen_invoke` | `CANCEL_RETURNED_NOT_INITIATED_AND_ABORT_ARCHIVE_FAILED` | `OBSERVED_BEFORE_POPEN` | `ABORT_COMMIT_FAILED` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `ARMED_RETAINED` |
| `dispatch_fact_commit` | `POPEN_SUCCEEDED_AND_DISPATCH_FACT_COMMIT_FAILED` | `NOT_REQUESTED` | `DISPATCH_FACT_COMMIT_FAILED` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_OR_ARMED_UNKNOWN_RETAINED` |
| `dispatch_observation` | `POPEN_SUCCEEDED_CANCEL_AFTER_OPEN_SUCCESS` | `OBSERVED_AFTER_POPEN_SUCCESS` | `COOPERATIVE_CANCEL_AFTER_POPEN` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `dispatch_observation` | `POPEN_SUCCEEDED_TIMEOUT_OR_TRANSPORT_AMBIGUITY` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT_OR_AMBIGUITY_AFTER_POPEN` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `dispatch_observation` | `POPEN_SUCCEEDED_OUTPUT_LIMIT_OR_ESCALATION_FAILURE` | `NOT_REQUESTED` | `OUTPUT_LIMIT_OR_PROCESS_ESCALATION_FAILURE` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `dispatch_observation` | `POPEN_SUCCEEDED_PERMISSION_TEXT_ONLY` | `NOT_REQUESTED` | `UNAUTHENTICATED_PERMISSION_MARKER_ONLY` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `dispatch_observation` | `POPEN_SUCCEEDED_CONNECTION_FAILED_TEXT_ONLY` | `NOT_REQUESTED` | `UNAUTHENTICATED_CONNECTION_FAILED_MARKER_ONLY` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `dispatch_observation` | `POPEN_SUCCEEDED_EMPTY_STDERR_ONLY_OR_ANY_UNBOUND_TEXT_WITH_RC0_OR_NONZERO` | `NOT_REQUESTED` | `UNBOUND_RECEIPT_TEXT_ONLY` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `dispatch_observation` | `POPEN_SUCCEEDED_MIXED_CONTRADICTORY_OR_PARTIAL_RECEIPT` | `NOT_REQUESTED` | `MIXED_OR_CONTRADICTORY_RECEIPT` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `dispatch_observation` | `IRREVERSIBLE_POPEN_FACT_PRESENT_AND_INTERNAL_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT_AFTER_POPEN` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `post_write_observation` | `POST_WRITE_OBSERVATION_TIMED_OUT_OR_DISCONNECTED_OR_PERMISSION_AMBIGUOUS` | `NOT_REQUESTED` | `TERMINAL_OBSERVATION_UNKNOWN` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `post_write_observation` | `POST_WRITE_EMPTY_MALFORMED_OVERSIZE_MIXED_OR_UNKNOWN_SAMPLE` | `NOT_REQUESTED` | `TERMINAL_OBSERVATION_UNKNOWN` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `post_write_observation` | `TRUSTED_PRE_NEGATIVE_AND_TWO_FRESH_POST_POSITIVES` | `NOT_REQUESTED` | `NONE` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `T/T` | `VERIFIED_ARCHIVED` |
| `dispatch_fact_commit` | `TRUSTED_POST_POSITIVE_BUT_VERIFIED_FACT_COMMIT_FAILED` | `NOT_REQUESTED` | `VERIFIED_FACT_COMMIT_FAILED` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `T/T` | `DISPATCHED_UNKNOWN_RETAINED` |
| `archive_commit` | `TRUSTED_POST_POSITIVE_FACT_DURABLE_BUT_ARCHIVE_FAILED` | `NOT_REQUESTED` | `ARCHIVE_COMMIT_FAILED` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `T/T` | `DISPATCHED_VERIFIED_TRUE_RETAINED` |
| `result_commit` | `TRUSTED_POST_POSITIVE_ARCHIVED_BUT_LOCK_RELEASE_FAILED` | `NOT_REQUESTED` | `LOCK_RELEASE_FAILED` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `T/T` | `VERIFIED_ARCHIVED` |
| `result_commit` | `TRUSTED_POST_POSITIVE_BUT_OPTIONAL_DIAGNOSTICS_SERIALIZATION_FAILED` | `NOT_REQUESTED` | `OPTIONAL_SERIALIZATION_FAILED` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `T/T` | `VERIFIED_ARCHIVED` |
| `post_write_observation` | `TRUSTED_TERMINAL_NEGATIVE_WITH_EXACT_AUTHENTICATED_COMMAND_BOUND_PERMISSION_REFUSAL` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL_PLUS_TERMINAL_NEGATIVE` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `T/F` | `REJECTED_ARCHIVED` |
| `post_write_observation` | `TRUSTED_TERMINAL_NEGATIVE_WITH_EXACT_COMMAND_BOUND_REJECTION_OR_DEFINITE_NONZERO` | `NOT_REQUESTED` | `AUTHENTICATED_REJECTION_PLUS_TERMINAL_NEGATIVE` | `CONNECT_REJECTED` | `FAIL/30` | `false` | `NONE` | `T/F` | `REJECTED_ARCHIVED` |
| `post_write_observation` | `TRUSTED_TERMINAL_NEGATIVE_WITH_RC0_OR_UNBOUND_RECEIPT` | `NOT_REQUESTED` | `TRUSTED_NEGATIVE_MISMATCH` | `VERIFICATION_MISMATCH` | `FAIL/30` | `false` | `ASSOCIATION_AND_USABLE_IP` | `T/F` | `MISMATCH_ARCHIVED` |
| `dispatch_fact_commit` | `TRUSTED_TERMINAL_NEGATIVE_BUT_VERIFIED_FALSE_FACT_COMMIT_FAILED` | `NOT_REQUESTED` | `VERIFIED_FACT_COMMIT_FAILED` | `VERIFICATION_MISMATCH` | `FAIL/30` | `false` | `ASSOCIATION_AND_USABLE_IP` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `archive_commit` | `TRUSTED_NEGATIVE_FACT_DURABLE_BUT_ARCHIVE_FAILED` | `NOT_REQUESTED` | `ARCHIVE_COMMIT_FAILED` | `VERIFICATION_MISMATCH` | `FAIL/30` | `false` | `ASSOCIATION_AND_USABLE_IP` | `T/F` | `DISPATCHED_VERIFIED_FALSE_RETAINED` |
| `result_commit` | `IRREVERSIBLE_UNKNOWN_OUTCOME_AND_LOCK_RELEASE_FAILED` | `NOT_REQUESTED` | `LOCK_RELEASE_FAILED` | `OUTCOME_UNKNOWN` | `BLOCKED/20` | `null` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `dispatch_fact_commit` | `TRUSTED_TERMINAL_PERMISSION_NEGATIVE_BUT_VERIFIED_FALSE_FACT_COMMIT_FAILED` | `NOT_REQUESTED` | `VERIFIED_FACT_COMMIT_FAILED` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `archive_commit` | `TRUSTED_PERMISSION_NEGATIVE_FACT_DURABLE_BUT_ARCHIVE_FAILED` | `NOT_REQUESTED` | `ARCHIVE_COMMIT_FAILED` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `T/F` | `DISPATCHED_VERIFIED_FALSE_RETAINED` |
| `result_commit` | `TRUSTED_PERMISSION_REJECTION_ARCHIVED_BUT_LOCK_RELEASE_FAILED` | `NOT_REQUESTED` | `LOCK_RELEASE_FAILED` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `T/F` | `REJECTED_ARCHIVED` |
| `dispatch_fact_commit` | `TRUSTED_TERMINAL_REJECTION_BUT_VERIFIED_FALSE_FACT_COMMIT_FAILED` | `NOT_REQUESTED` | `VERIFIED_FACT_COMMIT_FAILED` | `CONNECT_REJECTED` | `FAIL/30` | `false` | `NONE` | `T/F` | `DISPATCHED_UNKNOWN_RETAINED` |
| `archive_commit` | `TRUSTED_REJECTION_FACT_DURABLE_BUT_ARCHIVE_FAILED` | `NOT_REQUESTED` | `ARCHIVE_COMMIT_FAILED` | `CONNECT_REJECTED` | `FAIL/30` | `false` | `NONE` | `T/F` | `DISPATCHED_VERIFIED_FALSE_RETAINED` |
| `result_commit` | `TRUSTED_REJECTION_ARCHIVED_BUT_LOCK_RELEASE_FAILED` | `NOT_REQUESTED` | `LOCK_RELEASE_FAILED` | `CONNECT_REJECTED` | `FAIL/30` | `false` | `NONE` | `T/F` | `REJECTED_ARCHIVED` |
| `result_commit` | `TRUSTED_MISMATCH_ARCHIVED_BUT_LOCK_RELEASE_FAILED` | `NOT_REQUESTED` | `LOCK_RELEASE_FAILED` | `VERIFICATION_MISMATCH` | `FAIL/30` | `false` | `ASSOCIATION_AND_USABLE_IP` | `T/F` | `MISMATCH_ARCHIVED` |

### `wifi.manual`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `authorization_precheck` | `AUTH_EXPIRED_OR_REVOKED` | `NOT_REQUESTED` | `NONE` | `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `AUTH_MISSING_OR_ACTION_FORBIDDEN` | `NOT_REQUESTED` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `report_transition` | `HUMAN_REPORT_WAITING` | `NOT_APPLICABLE` | `NONE` | `WIFI_HUMAN_INPUT_REQUIRED` | `MANUAL_REQUIRED/10` | `null` | `NONE` | `F/F` | `NONE` |
| `report_transition` | `HUMAN_REPORT_CANCELLED` | `HUMAN_REPORT` | `NONE` | `HUMAN_REPORT_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `report_transition` | `HUMAN_REPORT_ABNORMAL` | `NOT_APPLICABLE` | `NONE` | `STATE_CONFLICT` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `trust_check` | `PRODUCTION_CLIENT_PIN_MISMATCH` | `NOT_REQUESTED` | `PRODUCTION_ADB_PIN_OR_VERSION_FAILURE` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `CANONICAL_LOCK_BUSY` | `NOT_REQUESTED` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `LOCK_ACQUIRE_OR_OWNERSHIP_FAULT` | `NOT_REQUESTED` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `DEFINITE_TRANSPORT_ABSENCE` | `NOT_REQUESTED` | `DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `MEMORY_ONLY_SSID_OR_TWO_SAMPLES_UNKNOWN_OR_UNINTERPRETABLE` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `target_observation` | `CANCEL_OBSERVED_DURING_COMPLETED_READS` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `SDK_OUTSIDE_30_THROUGH_36_OR_API37` | `NOT_REQUESTED` | `NONE` | `UNSUPPORTED_OS` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_COMBO_NOT_CERTIFIED` | `NOT_REQUESTED` | `NONE` | `UNVERIFIED_COMBO` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_IDENTITY_CONTRADICTS_AUTHORIZATION` | `NOT_REQUESTED` | `NONE` | `IDENTITY_MISMATCH` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `target_observation` | `TWO_FRESH_CONSISTENT_COMPLETE_POSITIVES_EXACT_BYTES` | `NOT_REQUESTED` | `NONE` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `TWO_TRUSTED_DISABLED_SAMPLES` | `NOT_REQUESTED` | `NONE` | `WIFI_DISABLED` | `BLOCKED/20` | `false` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `TRUSTED_NEGATIVE_TARGET_WITH_OTHER_NETWORK` | `NOT_REQUESTED` | `NONE` | `STATE_CONFLICT` | `BLOCKED/20` | `false` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `target_observation` | `TWO_TRUSTED_NEGATIVE_SAMPLES_TARGET_ABSENT_OR_NO_IP` | `NOT_REQUESTED` | `NONE` | `VERIFICATION_MISMATCH` | `FAIL/30` | `false` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `NONE` |
| `result_commit` | `LOCAL_OR_INVARIANT_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `wifi.recover`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `authorization_precheck` | `AUTH_EXPIRED_OR_REVOKED` | `NOT_REQUESTED` | `NONE` | `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `AUTH_MISSING_OR_ACTION_FORBIDDEN` | `NOT_REQUESTED` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `trust_check` | `PRODUCTION_CLIENT_PIN_MISMATCH` | `NOT_REQUESTED` | `PRODUCTION_ADB_PIN_OR_VERSION_FAILURE` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `CANONICAL_LOCK_BUSY` | `NOT_REQUESTED` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `LOCK_ACQUIRE_OR_OWNERSHIP_FAULT` | `NOT_REQUESTED` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `pending_lookup` | `NO_ACTIVE_PENDING_FOR_CANONICAL_DEVICE` | `NOT_REQUESTED` | `NONE` | `NO_PENDING_INTENT` | `NOT_RUN/40` | `false` | `LOCAL_INTENT_METADATA` | `F/F` | `NONE` |
| `local_finalize` | `PENDING_ALREADY_HAS_DURABLE_SAME_INVOCATION_VERIFIED_TRUE` | `NOT_REQUESTED` | `NONE` | `INTENT_VERIFIED_SATISFIED` | `PASS/0` | `true` | `ASSOCIATION_AND_USABLE_IP` | `F/F` | `VERIFIED_ARCHIVED` |
| `pending_lookup` | `PENDING_UNRESOLVED_AFTER_RESTART_UNKNOWN_OR_OTHER_TARGET_SATISFIED` | `NOT_REQUESTED` | `NONE` | `PENDING_INTENT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `identity_read` | `PENDING_UNRESOLVED_AND_DIAGNOSTIC_TRANSPORT_ABSENT` | `NOT_REQUESTED` | `DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `identity_read` | `PENDING_UNRESOLVED_AND_AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `target_observation` | `PENDING_UNRESOLVED_AND_READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `target_observation` | `PENDING_UNRESOLVED_AND_DIAGNOSTIC_OBSERVATION_UNTRUSTWORTHY` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `target_observation` | `PENDING_UNRESOLVED_AND_CANCEL_OBSERVED` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `identity_read` | `PENDING_UNRESOLVED_AND_API_OUTSIDE_30_THROUGH_36_OR_API37` | `NOT_REQUESTED` | `NONE` | `UNSUPPORTED_OS` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `identity_read` | `PENDING_UNRESOLVED_AND_COMBO_NOT_CERTIFIED` | `NOT_REQUESTED` | `NONE` | `UNVERIFIED_COMBO` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `EXISTING_UNCHANGED` |
| `identity_read` | `PENDING_UNRESOLVED_AND_IDENTITY_CONTRADICTS_AUTHORIZATION` | `NOT_REQUESTED` | `NONE` | `IDENTITY_MISMATCH` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `EXISTING_UNCHANGED` |
| `result_commit` | `LOCAL_OR_INVARIANT_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `google.guide`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `authorization_precheck` | `AUTH_EXPIRED_OR_REVOKED` | `NOT_REQUESTED` | `NONE` | `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `AUTH_MISSING_OR_ACTION_FORBIDDEN` | `NOT_REQUESTED` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `trust_check` | `PRODUCTION_CLIENT_PIN_MISMATCH` | `NOT_REQUESTED` | `PRODUCTION_ADB_PIN_OR_VERSION_FAILURE` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `CANONICAL_LOCK_BUSY` | `NOT_REQUESTED` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `LOCK_ACQUIRE_OR_OWNERSHIP_FAULT` | `NOT_REQUESTED` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `DEFINITE_TRANSPORT_ABSENCE` | `NOT_REQUESTED` | `DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `package_read` | `READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `package_read` | `PACKAGE_OR_NETWORK_OBSERVATION_UNKNOWN_OR_MALFORMED` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `package_read` | `CANCEL_OBSERVED_BEFORE_POPEN` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `SDK_OUTSIDE_30_THROUGH_36_OR_API37` | `NOT_REQUESTED` | `NONE` | `UNSUPPORTED_OS` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_COMBO_NOT_CERTIFIED` | `NOT_REQUESTED` | `NONE` | `UNVERIFIED_COMBO` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_IDENTITY_CONTRADICTS_AUTHORIZATION` | `NOT_REQUESTED` | `NONE` | `IDENTITY_MISMATCH` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `package_read` | `TRUSTED_NEGATIVE_REQUIRED_PACKAGE_PRESENCE` | `NOT_REQUESTED` | `NONE` | `GMS_UNAVAILABLE` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `network_observation` | `TRUSTED_NEGATIVE_USABLE_NETWORK_OR_WIFI_OFF` | `NOT_REQUESTED` | `NONE` | `NETWORK_UNAVAILABLE` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `network_observation` | `REQUIRED_PACKAGES_AND_USABLE_NETWORK_PRESENT` | `NOT_REQUESTED` | `NONE` | `GOOGLE_HUMAN_GUIDANCE_REQUIRED` | `MANUAL_REQUIRED/10` | `null` | `NONE` | `F/F` | `NONE` |
| `result_commit` | `LOCAL_OR_INVARIANT_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `google.verify`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `authorization_precheck` | `AUTH_EXPIRED_OR_REVOKED` | `NOT_REQUESTED` | `NONE` | `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `AUTH_MISSING_OR_ACTION_FORBIDDEN` | `NOT_REQUESTED` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `report_transition` | `HUMAN_REPORT_WAITING` | `NOT_APPLICABLE` | `NONE` | `GOOGLE_HUMAN_REPORT_WAITING` | `MANUAL_REQUIRED/10` | `null` | `NONE` | `F/F` | `NONE` |
| `report_transition` | `HUMAN_REPORT_CANCELLED` | `HUMAN_REPORT` | `NONE` | `HUMAN_REPORT_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `report_transition` | `HUMAN_REPORT_RISK_CONTROL` | `NOT_APPLICABLE` | `NONE` | `GOOGLE_RISK_CONTROL` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `report_transition` | `HUMAN_REPORT_WRONG_ACCOUNT` | `NOT_APPLICABLE` | `NONE` | `WRONG_ACCOUNT` | `FAIL/30` | `false` | `NONE` | `F/F` | `NONE` |
| `trust_check` | `PRODUCTION_CLIENT_PIN_MISMATCH` | `NOT_REQUESTED` | `PRODUCTION_ADB_PIN_OR_VERSION_FAILURE` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `CANONICAL_LOCK_BUSY` | `NOT_REQUESTED` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `lock_acquire` | `LOCK_ACQUIRE_OR_OWNERSHIP_FAULT` | `NOT_REQUESTED` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `DEFINITE_TRANSPORT_ABSENCE` | `NOT_REQUESTED` | `DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `account_read` | `READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `account_read` | `PACKAGE_OR_ACCOUNT_OBSERVATION_UNKNOWN_OR_MALFORMED` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `account_read` | `CANCEL_OBSERVED_BEFORE_POPEN_DURING_COMPLETED_READS` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `SDK_OUTSIDE_30_THROUGH_36_OR_API37` | `NOT_REQUESTED` | `NONE` | `UNSUPPORTED_OS` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_COMBO_NOT_CERTIFIED` | `NOT_REQUESTED` | `NONE` | `UNVERIFIED_COMBO` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `identity_read` | `OBSERVED_IDENTITY_CONTRADICTS_AUTHORIZATION` | `NOT_REQUESTED` | `NONE` | `IDENTITY_MISMATCH` | `BLOCKED/20` | `false` | `DEVICE_BASELINE` | `F/F` | `NONE` |
| `package_read` | `TRUSTED_NEGATIVE_REQUIRED_PACKAGE_PRESENCE` | `NOT_REQUESTED` | `NONE` | `GMS_UNAVAILABLE` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `account_read` | `TRUSTED_CURRENT_GOOGLE_ACCOUNT_TYPE_COUNT_POSITIVE` | `NOT_REQUESTED` | `NONE` | `GOOGLE_ACCOUNT_OBSERVED` | `PASS/0` | `true` | `ACCOUNT_PRESENCE_ONLY` | `F/F` | `NONE` |
| `account_read` | `TRUSTED_CURRENT_GOOGLE_ACCOUNT_TYPE_COUNT_ZERO` | `NOT_REQUESTED` | `NONE` | `ACCOUNT_NOT_OBSERVED` | `FAIL/30` | `false` | `ACCOUNT_PRESENCE_ONLY` | `F/F` | `NONE` |
| `result_commit` | `LOCAL_OR_INVARIANT_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `auth.register`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `trust_check` | `PRODUCTION_CLIENT_PIN_MISMATCH` | `NOT_REQUESTED` | `PRODUCTION_ADB_PIN_OR_VERSION_FAILURE` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `host_inventory_read` | `DEFINITE_TRANSPORT_ABSENCE_OR_REQUESTED_DEVICE_NOT_USB_ELIGIBLE` | `NOT_REQUESTED` | `DEFINITE_DISCONNECT` | `TRANSPORT_DISCONNECTED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `host_inventory_read` | `AUTHENTICATED_PERMISSION_FAILURE` | `NOT_REQUESTED` | `AUTHENTICATED_PERMISSION_REFUSAL` | `PERMISSION_DENIED` | `BLOCKED/20` | `false` | `NONE` | `F/F` | `NONE` |
| `host_inventory_read` | `READ_DEADLINE_EXCEEDED` | `NOT_REQUESTED` | `TRANSPORT_TIMEOUT` | `READ_TIMEOUT` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `host_inventory_read` | `HOST_INVENTORY_OR_OBSERVED_IDENTITY_UNKNOWN_OR_INCOMPLETE` | `NOT_REQUESTED` | `OUTPUT_UNINTERPRETABLE` | `OBSERVATION_UNAVAILABLE` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `host_call_boundary` | `CANCEL_OBSERVED_BEFORE_HOST_CALL` | `OBSERVED_BEFORE_POPEN` | `COOPERATIVE_CANCEL` | `USER_CANCELLED` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |
| `authorization_rmw` | `CANONICAL_LOCK_BUSY_BEFORE_REGISTRATION_RMW` | `NOT_REQUESTED` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `authorization_rmw` | `LOCK_ACQUIRE_OWNERSHIP_EPOCH_OR_RMW_FAULT` | `NOT_REQUESTED` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `authorization_rmw` | `NEW_CURRENT_DEVICE_AUTHORIZATION_AND_EPOCH_PRESERVED` | `NOT_REQUESTED` | `NONE` | `AUTHORIZATION_REGISTERED` | `PASS/0` | `true` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `result_commit` | `LOCAL_OR_INVARIANT_FAULT` | `NOT_REQUESTED` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `auth.list`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `local_read` | `SAFE_AUTHORIZATION_METADATA_LISTED` | `NOT_APPLICABLE` | `NONE` | `AUTHORIZATION_LISTED` | `PASS/0` | `true` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `local_read` | `LOCAL_ROOT_RECORD_OR_INVARIANT_FAULT` | `NOT_APPLICABLE` | `STATE_READ_OR_VALIDATION_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `auth.revoke`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `lock_acquire` | `CANONICAL_LOCK_BUSY_BEFORE_REVOKE_RMW` | `NOT_APPLICABLE` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `authorization_rmw` | `NO_VALID_EXISTING_LOCAL_AUTHORIZATION_TO_REVOKE` | `NOT_APPLICABLE` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_rmw` | `LOCK_OWNERSHIP_EPOCH_OR_RMW_FAULT` | `NOT_APPLICABLE` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `authorization_rmw` | `REVOCATION_COMMITTED_AND_EPOCH_MONOTONICALLY_INCREASED` | `NOT_APPLICABLE` | `NONE` | `AUTHORIZATION_REVOKED` | `PASS/0` | `true` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `result_commit` | `LOCAL_OR_INVARIANT_FAULT` | `NOT_APPLICABLE` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `auth.approve-open`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `authorization_precheck` | `AUTH_EXPIRED_OR_REVOKED` | `NOT_APPLICABLE` | `NONE` | `AUTHORIZATION_EXPIRED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `authorization_precheck` | `AUTH_MISSING_ACTION_FORBIDDEN_OR_OPEN_ACTION_NOT_ALLOWED` | `NOT_APPLICABLE` | `NONE` | `DEVICE_UNAUTHORIZED` | `BLOCKED/20` | `false` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `lock_acquire` | `CANONICAL_LOCK_BUSY_BEFORE_APPROVAL_RMW` | `NOT_APPLICABLE` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `NONE` |
| `authorization_rmw` | `LOCK_OWNERSHIP_EPOCH_OR_APPROVAL_RMW_FAULT` | `NOT_APPLICABLE` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |
| `authorization_rmw` | `OPEN_TARGET_APPROVAL_METADATA_COMMITTED_EPOCH_PRESERVED` | `NOT_APPLICABLE` | `NONE` | `OPEN_NETWORK_APPROVED` | `PASS/0` | `true` | `AUTHORIZATION_METADATA` | `F/F` | `NONE` |
| `result_commit` | `LOCAL_SERIALIZATION_OR_INVARIANT_FAULT` | `NOT_APPLICABLE` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `intent.list`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `local_read` | `SAFE_ACTIVE_V2_INTENTS_LISTED` | `NOT_APPLICABLE` | `NONE` | `INTENT_LISTED` | `PASS/0` | `true` | `LOCAL_INTENT_METADATA` | `F/F` | `NONE` |
| `local_read` | `LOCAL_ROOT_RECORD_OR_INVARIANT_FAULT` | `NOT_APPLICABLE` | `STATE_READ_OR_VALIDATION_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `NONE` |

### `intent.dispose`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `local_disposition_commit` | `OFFLINE_OR_UNREACHABLE_DEVICE_AND_EXPLICIT_LOCAL_CONFIRMATION` | `NOT_APPLICABLE` | `NONE` | `LOCAL_DISPOSITION_RECORDED` | `PASS/0` | `null` | `LOCAL_INTENT_METADATA` | `F/F` | `LOCAL_DISPOSITION_ARCHIVED` |
| `local_disposition_commit` | `EXPIRED_LOCAL_AUTHORIZATION_AND_EXPLICIT_LOCAL_CONFIRMATION` | `NOT_APPLICABLE` | `NONE` | `LOCAL_DISPOSITION_RECORDED` | `PASS/0` | `null` | `LOCAL_INTENT_METADATA` | `F/F` | `LOCAL_DISPOSITION_ARCHIVED` |
| `local_disposition_commit` | `REVOKED_LOCAL_AUTHORIZATION_AND_EXPLICIT_LOCAL_CONFIRMATION` | `NOT_APPLICABLE` | `NONE` | `LOCAL_DISPOSITION_RECORDED` | `PASS/0` | `null` | `LOCAL_INTENT_METADATA` | `F/F` | `LOCAL_DISPOSITION_ARCHIVED` |
| `local_disposition_commit` | `ACTIVE_LOCAL_AUTHORIZATION_IS_NOT_REQUIRED_AND_EXPLICIT_CONFIRMATION_ACCEPTED` | `NOT_APPLICABLE` | `NONE` | `LOCAL_DISPOSITION_RECORDED` | `PASS/0` | `null` | `LOCAL_INTENT_METADATA` | `F/F` | `LOCAL_DISPOSITION_ARCHIVED` |
| `pending_lookup` | `NO_ACTIVE_PENDING_FOR_DEVICE_OR_UUID` | `NOT_APPLICABLE` | `NONE` | `NO_PENDING_INTENT` | `NOT_RUN/40` | `false` | `LOCAL_INTENT_METADATA` | `F/F` | `NONE` |
| `lock_acquire` | `CANONICAL_LOCK_BUSY` | `NOT_APPLICABLE` | `LOCK_BUSY` | `DEVICE_LOCKED` | `BLOCKED/20` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `lock_acquire` | `LOCK_OWNERSHIP_FENCE_OR_EPOCH_FAULT` | `NOT_APPLICABLE` | `LOCK_INFRASTRUCTURE_FAILURE` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `local_disposition_commit` | `ATOMIC_LOCAL_DISPOSITION_COMMIT_FAILED` | `NOT_APPLICABLE` | `STATE_COMMIT_FAILED` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `local_disposition_commit` | `LOCAL_SCHEMA_OR_INVARIANT_FAULT_BEFORE_COMMIT` | `NOT_APPLICABLE` | `INTERNAL_INVARIANT` | `INTERNAL_ERROR` | `FAIL/30` | `null` | `NONE` | `F/F` | `EXISTING_UNCHANGED` |
| `result_commit` | `LOCAL_DISPOSITION_COMMITTED_AND_LOCK_RELEASE_FAILED` | `NOT_APPLICABLE` | `LOCK_RELEASE_FAILED` | `LOCAL_DISPOSITION_RECORDED` | `PASS/0` | `null` | `LOCAL_INTENT_METADATA` | `F/F` | `LOCAL_DISPOSITION_ARCHIVED` |

### `invalid_request`

| phase | state（条件轴） | cancel | fault | reason_code | status/rc | verified | scope | W/T | pending effect |
|---|---|---|---|---|---|---|---|---|---|
| `parse_request` | `CLOSED_GRAMMAR_VIOLATION` | `NOT_APPLICABLE` | `CLI_PARSE_REJECTION` | `INVALID_REQUEST` | `NOT_RUN/40` | `null` | `NONE` | `F/F` | `NONE` |

## Pending effect 术语

- `NONE`：No active pending record is created, matched, changed, or archived by this exit.
- `EXISTING_UNCHANGED`：The existing active pending record and all of its facts remain unchanged.
- `ABORTED_ARCHIVED`：An armed record is atomically moved to immutable aborted history; Popen did not start.
- `ARMED_RETAINED`：An armed write-ahead record remains active after a pre-Popen block or failed abort commit; recovery treats it conservatively as unresolved possible-dispatch.
- `DISPATCHED_OR_ARMED_UNKNOWN_RETAINED`：Popen success is known in memory, but dispatch-fact persistence failed; whatever durable record exists is retained and recovery blocks replay.
- `DISPATCHED_UNKNOWN_RETAINED`：The dispatched record remains active with verified=null because no trusted terminal proof is durable.
- `DISPATCHED_VERIFIED_TRUE_RETAINED`：The dispatched record retains durable verified=true, observed_transition=true, and its established positive proof because archive commit failed.
- `DISPATCHED_VERIFIED_FALSE_RETAINED`：The dispatched record retains durable verified=false and its established trusted-negative proof because archive commit failed.
- `REJECTED_ARCHIVED`：A trusted terminal negative outcome with authenticated rejection evidence is atomically archived as rejected history after observing the terminal state.
- `MISMATCH_ARCHIVED`：A trusted terminal negative outcome is atomically archived as mismatch history.
- `VERIFIED_ARCHIVED`：A trusted same-invocation positive fact, or a previously durable verified=true fact, is atomically archived as verified history without a new target-based inference.
- `LOCAL_DISPOSITION_ARCHIVED`：The pending record is moved to immutable local-disposition history without rewriting its original facts or original verification value.

## v1 → v2 reason/status/verified 映射

| v1 reason | v1 status | v1 实际 verified 默认 | v2 reason | v2 status | v2 verified | 类型/说明 |
|---|---|---|---|---|---|---|
| `INVENTORY_OBSERVED` | `PASS` | `true` | `INVENTORY_OBSERVED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `DEVICE_BASELINE_VERIFIED` | `PASS` | `true` | `DEVICE_BASELINE_VERIFIED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS` | `true` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `ALREADY_SATISFIED` | `PASS` | `true` | `ALREADY_SATISFIED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `GOOGLE_ACCOUNT_OBSERVED` | `PASS` | `true` | `GOOGLE_ACCOUNT_OBSERVED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `AUTHORIZATION_REGISTERED` | `PASS` | `true` | `AUTHORIZATION_REGISTERED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `AUTHORIZATION_LISTED` | `PASS` | `true` | `AUTHORIZATION_LISTED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `AUTHORIZATION_REVOKED` | `PASS` | `true` | `AUTHORIZATION_REVOKED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `OPEN_NETWORK_APPROVED` | `PASS` | `true` | `OPEN_NETWORK_APPROVED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `INTENT_VERIFIED_SATISFIED` | `PASS` | `true` | `INTENT_VERIFIED_SATISFIED` | `PASS` | `true` | NARROWED_REACH；Token retained only to finalize a previously durable same-invocation verified=true fact. v1 fresh cross-invocation/cross-target automatic verification has no v2 row and maps to PENDING_INTENT when unresolved. |
| `INTENT_DISPOSED` | `PASS` | `true` | `LOCAL_DISPOSITION_RECORDED` | `PASS` | `null` | RENAMED_REPLACEMENT；Explicitly replaced by M2 LOCAL_DISPOSITION_RECORDED; PASS remains local success, verified changes true to null, and history/audit preserves original facts. |
| `INTENT_LISTED` | `PASS` | `true` | `INTENT_LISTED` | `PASS` | `true` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `WIFI_HUMAN_INPUT_REQUIRED` | `MANUAL_REQUIRED` | `false` | `WIFI_HUMAN_INPUT_REQUIRED` | `MANUAL_REQUIRED` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `GOOGLE_HUMAN_GUIDANCE_REQUIRED` | `MANUAL_REQUIRED` | `false` | `GOOGLE_HUMAN_GUIDANCE_REQUIRED` | `MANUAL_REQUIRED` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `GOOGLE_HUMAN_REPORT_WAITING` | `MANUAL_REQUIRED` | `false` | `GOOGLE_HUMAN_REPORT_WAITING` | `MANUAL_REQUIRED` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `UNVERIFIED_COMBO` | `BLOCKED` | `false` | `UNVERIFIED_COMBO` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `UNSUPPORTED_OS` | `BLOCKED` | `false` | `UNSUPPORTED_OS` | `BLOCKED` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `DEVICE_UNAUTHORIZED` | `BLOCKED` | `false` | `DEVICE_UNAUTHORIZED` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `AUTHORIZATION_EXPIRED` | `BLOCKED` | `false` | `AUTHORIZATION_EXPIRED` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `PERMISSION_DENIED` | `BLOCKED` | `false` | `PERMISSION_DENIED` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `DEVICE_LOCKED` | `BLOCKED` | `false` | `DEVICE_LOCKED` | `BLOCKED` | `null` | DIRECT_TOKEN；Semantics narrowed to row-exact exit_catalog contexts; non-observational or unknown outcomes use verified=null rather than v1's false default. |
| `TRANSPORT_DISCONNECTED` | `BLOCKED` | `false` | `TRANSPORT_DISCONNECTED` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED` | `false` | `PRODUCTION_ADB_UNTRUSTED` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `READ_TIMEOUT` | `BLOCKED` | `false` | `READ_TIMEOUT` | `BLOCKED` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `VERIFY_UNAVAILABLE` | `BLOCKED` | `false` | `OBSERVATION_UNAVAILABLE` | `BLOCKED` | `null` | RENAMED_REPLACEMENT；Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `STATE_CONFLICT` | `BLOCKED` | `false` | `STATE_CONFLICT` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `WIFI_DISABLED` | `BLOCKED` | `false` | `WIFI_DISABLED` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `GMS_UNAVAILABLE` | `BLOCKED` | `false` | `GMS_UNAVAILABLE` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `NETWORK_UNAVAILABLE` | `BLOCKED` | `false` | `NETWORK_UNAVAILABLE` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `GOOGLE_RISK_CONTROL` | `BLOCKED` | `false` | `GOOGLE_RISK_CONTROL` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `CREDENTIAL_CHANNEL_UNAVAILABLE` | `BLOCKED` | `false` | `CREDENTIAL_CHANNEL_UNAVAILABLE` | `BLOCKED` | `null` | DIRECT_TOKEN；Semantics narrowed to row-exact exit_catalog contexts; non-observational or unknown outcomes use verified=null rather than v1's false default. |
| `OUTCOME_UNKNOWN` | `BLOCKED` | `false` | `OUTCOME_UNKNOWN` | `BLOCKED` | `null` | DIRECT_TOKEN；Semantics narrowed to row-exact exit_catalog contexts; non-observational or unknown outcomes use verified=null rather than v1's false default. |
| `IDENTITY_MISMATCH` | `BLOCKED` | `false` | `IDENTITY_MISMATCH` | `BLOCKED` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `PENDING_INTENT` | `BLOCKED` | `false` | `PENDING_INTENT` | `BLOCKED` | `null` | DIRECT_TOKEN；Semantics narrowed to row-exact exit_catalog contexts; non-observational or unknown outcomes use verified=null rather than v1's false default. |
| `CONNECT_REJECTED` | `FAIL` | `false` | `CONNECT_REJECTED` | `FAIL` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `VERIFICATION_MISMATCH` | `FAIL` | `false` | `VERIFICATION_MISMATCH` | `FAIL` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `WRONG_ACCOUNT` | `FAIL` | `false` | `WRONG_ACCOUNT` | `FAIL` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `ACCOUNT_NOT_OBSERVED` | `FAIL` | `false` | `ACCOUNT_NOT_OBSERVED` | `FAIL` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `INTERNAL_ERROR` | `FAIL` | `false` | `INTERNAL_ERROR` | `FAIL` | `null` | DIRECT_TOKEN；Semantics narrowed to row-exact exit_catalog contexts; non-observational or unknown outcomes use verified=null rather than v1's false default. |
| `PLAN_ONLY` | `NOT_RUN` | `false` | `PLAN_ONLY` | `NOT_RUN` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `INVALID_REQUEST` | `NOT_RUN` | `false` | `INVALID_REQUEST` | `NOT_RUN` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `USER_CANCELLED` | `NOT_RUN` | `false` | `USER_CANCELLED` | `NOT_RUN` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `WRITE_NOT_DISPATCHED` | `NOT_RUN` | `false` | `WRITE_NOT_DISPATCHED` | `NOT_RUN` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | `NOT_RUN` | `false` | `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | `NOT_RUN` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `NO_PENDING_INTENT` | `NOT_RUN` | `false` | `NO_PENDING_INTENT` | `NOT_RUN` | `false` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |
| `HUMAN_REPORT_CANCELLED` | `NOT_RUN` | `false` | `HUMAN_REPORT_CANCELLED` | `NOT_RUN` | `null` | DIRECT_TOKEN；Same emission token; every v2 operation/phase/branch/fault combination is still checked against exit_catalog. |

## v1 operation/reason 白名单逐项审计

共 142 个旧组合；下列记录每个旧白名单项被 v2 行收窄/保留、显式替换，或因不可达而不携带的原因。

| v1 operation | v1 reason | disposition | v2 reason | 说明 |
|---|---|---|---|---|
| `inventory` | `INVENTORY_OBSERVED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INVENTORY_OBSERVED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `inventory` | `TRANSPORT_DISCONNECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `TRANSPORT_DISCONNECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `inventory` | `PERMISSION_DENIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PERMISSION_DENIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `inventory` | `PRODUCTION_ADB_UNTRUSTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PRODUCTION_ADB_UNTRUSTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `inventory` | `READ_TIMEOUT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `READ_TIMEOUT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `inventory` | `VERIFY_UNAVAILABLE` | `REPLACED_BY_V2_ROW` | `OBSERVATION_UNAVAILABLE` | Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `inventory` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `DEVICE_BASELINE_VERIFIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_BASELINE_VERIFIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `DEVICE_UNAUTHORIZED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_UNAUTHORIZED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `AUTHORIZATION_EXPIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_EXPIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `PERMISSION_DENIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PERMISSION_DENIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `DEVICE_LOCKED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_LOCKED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `TRANSPORT_DISCONNECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `TRANSPORT_DISCONNECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `READ_TIMEOUT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `READ_TIMEOUT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `VERIFY_UNAVAILABLE` | `REPLACED_BY_V2_ROW` | `OBSERVATION_UNAVAILABLE` | Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `check` | `UNSUPPORTED_OS` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `UNSUPPORTED_OS` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `UNVERIFIED_COMBO` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `UNVERIFIED_COMBO` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `IDENTITY_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `IDENTITY_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `PENDING_INTENT` | `NOT_CARRIED_NO_REACHABLE_V2_PATH` | — | The inspected v1 check producer did not emit this whitelist entry; read-only check reports pending count but still evaluates the baseline and does not become a new write blocker. |
| `check` | `USER_CANCELLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `USER_CANCELLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `check` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `DEVICE_UNAUTHORIZED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_UNAUTHORIZED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `AUTHORIZATION_EXPIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_EXPIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `PERMISSION_DENIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PERMISSION_DENIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `DEVICE_LOCKED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_LOCKED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `TRANSPORT_DISCONNECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `TRANSPORT_DISCONNECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `READ_TIMEOUT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `READ_TIMEOUT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `VERIFY_UNAVAILABLE` | `REPLACED_BY_V2_ROW` | `OBSERVATION_UNAVAILABLE` | Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `wifi.status` | `WIFI_DISABLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `WIFI_DISABLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `STATE_CONFLICT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `STATE_CONFLICT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `UNVERIFIED_COMBO` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `UNVERIFIED_COMBO` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `IDENTITY_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `IDENTITY_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `VERIFICATION_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `VERIFICATION_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `USER_CANCELLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `USER_CANCELLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.status` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `PLAN_ONLY` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PLAN_ONLY` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `CREDENTIAL_CHANNEL_UNAVAILABLE` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `CREDENTIAL_CHANNEL_UNAVAILABLE` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `ALREADY_SATISFIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `ALREADY_SATISFIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `DEVICE_UNAUTHORIZED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_UNAUTHORIZED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `AUTHORIZATION_EXPIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_EXPIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_EXPIRED_BEFORE_WRITE` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `PERMISSION_DENIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PERMISSION_DENIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `DEVICE_LOCKED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_LOCKED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `TRANSPORT_DISCONNECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `TRANSPORT_DISCONNECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `READ_TIMEOUT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `READ_TIMEOUT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `VERIFY_UNAVAILABLE` | `REPLACED_BY_V2_ROW` | `OBSERVATION_UNAVAILABLE` | Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `wifi.connect` | `WIFI_DISABLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `WIFI_DISABLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `STATE_CONFLICT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `STATE_CONFLICT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `UNVERIFIED_COMBO` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `UNVERIFIED_COMBO` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `IDENTITY_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `IDENTITY_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `PENDING_INTENT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PENDING_INTENT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `INTENT_VERIFIED_SATISFIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTENT_VERIFIED_SATISFIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `OUTCOME_UNKNOWN` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `OUTCOME_UNKNOWN` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `CONNECT_REJECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `CONNECT_REJECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `VERIFICATION_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `VERIFICATION_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `USER_CANCELLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `USER_CANCELLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `WRITE_NOT_DISPATCHED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `WRITE_NOT_DISPATCHED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.connect` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `WIFI_HUMAN_INPUT_REQUIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `WIFI_HUMAN_INPUT_REQUIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `WIFI_ASSOCIATION_AND_IP_OBSERVED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `HUMAN_REPORT_CANCELLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `HUMAN_REPORT_CANCELLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `DEVICE_UNAUTHORIZED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_UNAUTHORIZED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `AUTHORIZATION_EXPIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_EXPIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `PERMISSION_DENIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PERMISSION_DENIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `DEVICE_LOCKED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_LOCKED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `TRANSPORT_DISCONNECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `TRANSPORT_DISCONNECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `READ_TIMEOUT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `READ_TIMEOUT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `VERIFY_UNAVAILABLE` | `REPLACED_BY_V2_ROW` | `OBSERVATION_UNAVAILABLE` | Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `wifi.manual` | `WIFI_DISABLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `WIFI_DISABLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `STATE_CONFLICT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `STATE_CONFLICT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `UNVERIFIED_COMBO` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `UNVERIFIED_COMBO` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `IDENTITY_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `IDENTITY_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `VERIFICATION_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `VERIFICATION_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.manual` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `INTENT_VERIFIED_SATISFIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTENT_VERIFIED_SATISFIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `NO_PENDING_INTENT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `NO_PENDING_INTENT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `PENDING_INTENT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PENDING_INTENT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `DEVICE_UNAUTHORIZED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_UNAUTHORIZED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `AUTHORIZATION_EXPIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_EXPIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `PERMISSION_DENIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PERMISSION_DENIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `DEVICE_LOCKED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_LOCKED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `TRANSPORT_DISCONNECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `TRANSPORT_DISCONNECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `READ_TIMEOUT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `READ_TIMEOUT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `VERIFY_UNAVAILABLE` | `REPLACED_BY_V2_ROW` | `OBSERVATION_UNAVAILABLE` | Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `wifi.recover` | `UNVERIFIED_COMBO` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `UNVERIFIED_COMBO` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `IDENTITY_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `IDENTITY_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `USER_CANCELLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `USER_CANCELLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `wifi.recover` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `GOOGLE_HUMAN_GUIDANCE_REQUIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `GOOGLE_HUMAN_GUIDANCE_REQUIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `DEVICE_UNAUTHORIZED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_UNAUTHORIZED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `AUTHORIZATION_EXPIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_EXPIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `PERMISSION_DENIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PERMISSION_DENIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `DEVICE_LOCKED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_LOCKED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `TRANSPORT_DISCONNECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `TRANSPORT_DISCONNECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `READ_TIMEOUT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `READ_TIMEOUT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `VERIFY_UNAVAILABLE` | `REPLACED_BY_V2_ROW` | `OBSERVATION_UNAVAILABLE` | Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `google.guide` | `GMS_UNAVAILABLE` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `GMS_UNAVAILABLE` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `NETWORK_UNAVAILABLE` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `NETWORK_UNAVAILABLE` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `UNVERIFIED_COMBO` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `UNVERIFIED_COMBO` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `IDENTITY_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `IDENTITY_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `PENDING_INTENT` | `NOT_CARRIED_NO_REACHABLE_V2_PATH` | — | The inspected v1 guide producer does not query or block on pending; its read-only package/network prechecks retain their own row outcomes. |
| `google.guide` | `USER_CANCELLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `USER_CANCELLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.guide` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `GOOGLE_ACCOUNT_OBSERVED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `GOOGLE_ACCOUNT_OBSERVED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `GOOGLE_HUMAN_REPORT_WAITING` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `GOOGLE_HUMAN_REPORT_WAITING` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `HUMAN_REPORT_CANCELLED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `HUMAN_REPORT_CANCELLED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `GOOGLE_RISK_CONTROL` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `GOOGLE_RISK_CONTROL` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `WRONG_ACCOUNT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `WRONG_ACCOUNT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `ACCOUNT_NOT_OBSERVED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `ACCOUNT_NOT_OBSERVED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `DEVICE_UNAUTHORIZED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_UNAUTHORIZED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `AUTHORIZATION_EXPIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_EXPIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `PERMISSION_DENIED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `PERMISSION_DENIED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `DEVICE_LOCKED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_LOCKED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `TRANSPORT_DISCONNECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `TRANSPORT_DISCONNECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `READ_TIMEOUT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `READ_TIMEOUT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `VERIFY_UNAVAILABLE` | `REPLACED_BY_V2_ROW` | `OBSERVATION_UNAVAILABLE` | Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `google.verify` | `GMS_UNAVAILABLE` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `GMS_UNAVAILABLE` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `UNVERIFIED_COMBO` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `UNVERIFIED_COMBO` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `IDENTITY_MISMATCH` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `IDENTITY_MISMATCH` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `google.verify` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.register` | `AUTHORIZATION_REGISTERED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_REGISTERED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.register` | `TRANSPORT_DISCONNECTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `TRANSPORT_DISCONNECTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.register` | `READ_TIMEOUT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `READ_TIMEOUT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.register` | `VERIFY_UNAVAILABLE` | `REPLACED_BY_V2_ROW` | `OBSERVATION_UNAVAILABLE` | Explicitly replaced by the stable UNKNOWN observation reason; both v1 and v2 outcomes have verified=null (v1 production defaulted to false). |
| `auth.register` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.list` | `AUTHORIZATION_LISTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_LISTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.list` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.revoke` | `AUTHORIZATION_REVOKED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_REVOKED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.revoke` | `DEVICE_UNAUTHORIZED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_UNAUTHORIZED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.revoke` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.approve-open` | `OPEN_NETWORK_APPROVED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `OPEN_NETWORK_APPROVED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.approve-open` | `DEVICE_UNAUTHORIZED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `DEVICE_UNAUTHORIZED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.approve-open` | `AUTHORIZATION_EXPIRED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `AUTHORIZATION_EXPIRED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `auth.approve-open` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `intent.list` | `INTENT_LISTED` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTENT_LISTED` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `intent.list` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `intent.dispose` | `INTENT_DISPOSED` | `REPLACED_BY_V2_ROW` | `LOCAL_DISPOSITION_RECORDED` | Explicitly replaced by M2 LOCAL_DISPOSITION_RECORDED; PASS remains local success, verified changes true to null, and history/audit preserves original facts. |
| `intent.dispose` | `DEVICE_UNAUTHORIZED` | `NOT_CARRIED_NO_REACHABLE_V2_PATH` | — | The inspected producer/branch has no reachable v2 exit for this old whitelist pair; no silent deletion: this audit records the disposition and the global reason mapping remains explicit. |
| `intent.dispose` | `NO_PENDING_INTENT` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `NO_PENDING_INTENT` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |
| `intent.dispose` | `INTERNAL_ERROR` | `CARRIED_OR_NARROWED_TO_V2_ROWS` | `INTERNAL_ERROR` | Old operation/reason token remains in the v2 whitelist; phase, axis, verified and facts are narrowed by v2 exit_catalog rows. |

## 人工报告转移

wifi.manual waiting → `MANUAL_REQUIRED/WIFI_HUMAN_INPUT_REQUIRED`；cancelled → `NOT_RUN/HUMAN_REPORT_CANCELLED`；abnormal → `BLOCKED/STATE_CONFLICT`；completed 才做精确字节的只读关联/IP 验证，任何未知为 `verified=null`。

google.verify waiting → `MANUAL_REQUIRED/GOOGLE_HUMAN_REPORT_WAITING`；cancelled → `NOT_RUN/HUMAN_REPORT_CANCELLED`；risk_control → `BLOCKED/GOOGLE_RISK_CONTROL`；wrong_account → `FAIL/WRONG_ACCOUNT`，全部零探测；completed 才做当前账号类型计数观测。

## Item 映射与未覆盖面

- 映射状态：`HISTORICAL_90C_TRACKING_MAPPING_PRESERVED_NOT_AUTHORITY_FOR_R1`；总览：`[100, 101, 102, 103, 104, 105]`（仅总览，下方给出权威分组）。
- 分组：`{"P0":{"tracking_items":[100,101,102],"contract_mapping":"HISTORICAL_90C_MAPPING_PRESERVED","implementation_and_qa_closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"},"P1":{"tracking_items":[103,104],"contract_mapping":"HISTORICAL_90C_MAPPING_PRESERVED","implementation_and_qa_closure":"PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED"}}`；`{"tracking_items":[105],"bl_id":null,"role":"OWNER_DECISION_AND_RELEASE_GATE_NOT_AN_ADDITIONAL_BL_ITEM","closure":"R1_ARCHITECT_SIGNOFF_AND_QA_GATES_PENDING"}`。
- 策略：P0 tracking uses Items100-102; P1 tracking uses Items103-104; Item105 records the Owner decision and release gate without a BL number. This metadata does not claim independent QA signoff, product PASS or NOT_COVERED closure.
- `Item100` / `P0` / BL=`BL-01`：truth_model, verified semantics, two safe pre-write paths, UNKNOWN/OBSERVATION_UNAVAILABLE；QA=`QA-P0-OBSERVATION-TRUTH-01`；closure=`NOT_CLOSED_BY_CONTRACT_FREEZE`。
- `Item101` / `P0` / BL=`BL-02`：dispatch irreversibility, Option A pending, M2 local disposition, UUID/path, Popen marker boundary；QA=`QA-P0-POSTDISPATCH-BOOKKEEPING-01, QA-CONTRACT-M2-REASON-01, QA-ARCH-B2-CROSS-TARGET-01, QA-P0-PENDING-ID-PATH-01, QA-P0-EARLY-REJECT-MARKER-01`；closure=`NOT_CLOSED_BY_CONTRACT_FREEZE`。
- `Item102` / `P0` / BL=`BL-03`：trust-pin reason whitelist, verified tri-state, B3 authorization/revocation linearization, auth/transport/machine contract (M3/M7/N2/N3 primary ownership)；QA=`QA-P0-TRUST-WHITELIST-01, QA-P0-UNKNOWN-VERIFIED-01, QA-P0-AUTH-RACE-01`；closure=`NOT_CLOSED_BY_CONTRACT_FREEZE`。
- `Item103` / `P1` / BL=`BL-04`：parsing trustworthiness M4, protected SSID M6, inventory/no-permissions N1, contract/transition_rules deduplication N4, machine contract convergence；QA=`无`；closure=`PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED`。
- `Item104` / `P1` / BL=`BL-05`：README/primary report/support-matrix wording M8, historical 0 devices/current API37 blocking/future API30-36 unverified, redacted read-only corpus plan；QA=`无`；closure=`PENDING_IMPLEMENTATION_AND_QA_NOT_COVERED`。
- `Item105` / `OWNER_DECISION_AND_RELEASE_GATE` / BL=`None`：Owner decision approving the conservative P0 plan, architect frozen mapping, remaining NOT_COVERED and release gates；QA=`无`；closure=`RELEASE_AND_QA_GATES_PENDING`。
- QA defect join keys：`[{"qa_defect_id":"QA-P0-OBSERVATION-TRUTH-01","item":"Item100","bl_id":"BL-01","closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"},{"qa_defect_id":"QA-P0-POSTDISPATCH-BOOKKEEPING-01","item":"Item101","bl_id":"BL-02","closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"},{"qa_defect_id":"QA-CONTRACT-M2-REASON-01","item":"Item101","bl_id":"BL-02","closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"},{"qa_defect_id":"QA-ARCH-B2-CROSS-TARGET-01","item":"Item101","bl_id":"BL-02","closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"},{"qa_defect_id":"QA-P0-PENDING-ID-PATH-01","item":"Item101","bl_id":"BL-02","closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"},{"qa_defect_id":"QA-P0-EARLY-REJECT-MARKER-01","item":"Item101","bl_id":"BL-02","closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"},{"qa_defect_id":"QA-P0-TRUST-WHITELIST-01","item":"Item102","bl_id":"BL-03","closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"},{"qa_defect_id":"QA-P0-UNKNOWN-VERIFIED-01","item":"Item102","bl_id":"BL-03","closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"},{"qa_defect_id":"QA-P0-AUTH-RACE-01","item":"Item102","bl_id":"BL-03","closure":"NOT_CLOSED_BY_CONTRACT_FREEZE"}]`。
- 关闭规则：Contract mapping freeze never changes an Item tracking status to implemented, verified, signed off, product PASS or released.

NOT_COVERED/PENDING：{"status":"FROZEN_STATIC_CONTRACT_QA_AND_NOT_COVERED_SURFACES_REMAIN_PENDING","freeze_does_not_close_not_covered_or_pending":true,"independent_qa_signoff":{"status":"PENDING_NOT_SIGNED","independent_qa_required":true,"signed":false,"claimed_product_pass":false},"surfaces":[{"id":"INDEPENDENT_QA_SIGNOFF","status":"PENDING_NOT_SIGNED","meaning":"Architect freeze signoff is recorded on reviewed unsigned candidate 9ef7c291; independent QA final signoff remains pending and no product PASS, release, certification or real-device authority is claimed."},{"id":"P1","status":"PENDING_NOT_COVERED","meaning":"P1 mapping is preserved for Items100-105 tracking; no positive P1 coverage or closure is claimed."},{"id":"BL-03","status":"CONTRACT_SEMANTICS_FROZEN_QA_COVERAGE_PENDING_NOT_COVERED","meaning":"BL-03 semantics are preserved, but r1 M7 Option1 implementation and independent QA coverage remain open."},{"id":"BL-04","status":"PENDING_NOT_COVERED","meaning":"The contract freeze does not claim implementation or QA closure."},{"id":"BL-05","status":"PENDING_NOT_COVERED","meaning":"The contract freeze does not claim implementation or QA closure."},{"id":"API37_PRODUCTION_AND_CERTIFICATION","status":"NOT_COVERED_FROZEN_NOT_AUTHORIZED_NO_GO","meaning":"Only the previously evidenced zero-write UNSUPPORTED_OS boundary is preserved; API37 production/certification is not claimed or authorized."},{"id":"REAL_DEVICE_WRITE_LOGIN_POSITIVE_VALIDATION","status":"NOT_COVERED_FROZEN_NOT_AUTHORIZED_NO_GO","meaning":"No real-device write, login, positive validation or certification authority is granted."},{"id":"V2_PRODUCT_AND_CERTIFICATION_ACCEPTANCE","status":"PENDING_NOT_COVERED","meaning":"v1 history and the development H0 do not become v2 product PASS or certification acceptance."}],"pending_cases_remain_pending":true,"release_no_go_until_required_gates":true,"items":[]}

## 治理、QA 与执行冻结边界

- `document_status`：APPROVED_FROZEN_AUTHORITATIVE
- `authoritative_runtime_replacement`：false
- `implementation_authorized_by_this_file`：false
- `formal_decision_required_from`：["architect","independent QA"]
- `owner_policy_input`：Owner Item132 approved Option1 public/internal identity governance hardening. Architect approved metadata-only freeze of reviewed unsigned candidate 9ef7c291 on 2026-12-30. M7 runtime implementation may start only after architect verifies this exact freeze commit hash and metadata-only scope; independent QA final signoff, product PASS, release, final integrated G1/G2, certification, API37 production and real-device execution remain pending, frozen or not authorized.
- `historical_v1`：{"schema_version":"1.0","contract_id":"adbflow-phase1-v1-closed","sha256":"3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e","bytes_preserved":true,"inherited_pass":false,"hash_basis":"CANONICAL_ARCHIVE_LF_BYTES_FROM_IMMUTABLE_GIT_BLOB","canonical_byte_length":46858,"worktree_crlf_auxiliary_sha256":"ee9db2a122c5c5c76c6af1c7345e987cc501d4887334525d5ab5160829612b38"}
- `historical_candidates`：["1df61a00bd4ba8eb54853603d59335c385a6016a remains NO-GO at its own scope; no PASS is inherited.","Historical v1 G1 66/66 and read-only G2 9/9 retain only their original runner scope and counts; they do not become v2 coverage or sign-off."]
- `frozen`：{"real_device_write_authorized":false,"real_device_login_authorized":false,"positive_validation_authorized":false,"certification_authorized":false,"api37_production_or_certification_authorized":false,"product_pass_claimed":false,"v1_or_historical_evidence_changed":false,"production_code_or_official_tests_changed_by_this_candidate":false,"candidate_authorizes_implementation":false,"candidate_authorizes_release":false,"candidate_claims_qa_signoff":false}
- `current_certified_matrix`：{"combos":[],"note":"No r1 or v2 product PASS, final integrated G1/G2, certification or real-device coverage is claimed by this freeze."}
- `architect_semantic_review_complete`：true
- `release_confirmation_status`：NOT_REQUESTED_NOT_SIGNED_NOT_AUTHORIZED
- `implementation_start_authority`：OWNER_ITEM132_OPTION1_AND_ARCHITECT_SEMANTIC_FREEZE_APPROVAL_CONDITIONAL_ON_ARCHITECT_FREEZE_HASH_SCOPE_VERIFICATION
- `architect_signoff_status`：APPROVED_FOR_FREEZE_SEMANTIC_SIGNOFF
- `historical_90c`：{"commit":"90c5b5f0fec5406e94a8342a12598a680a63aec1","contract_id":"adbflow-phase1-v2-hardened","schema_version":"2.0","role":"HISTORICAL_EVIDENCE_ONLY_NOT_AUTHORITY_FOR_R1","historically_signed_semantics_are_inputs_not_r1_signoff":true,"historical_release_confirmation_trace":{"historical_value":"APPROVED_2026-12-28","scope":"HISTORICAL_90C_ONLY_NOT_AUTHORITY_FOR_R1","applies_to_r1":false,"source_commit":"90c5b5f0fec5406e94a8342a12598a680a63aec1"}}
- `architect_signoff_record`：{"status":"APPROVED_FOR_FREEZE_SEMANTIC_SIGNOFF","decision":"APPROVED_FOR_FREEZE_AUTHORITATIVE_STATIC_BASELINE","reviewed_candidate_commit":"9ef7c29161770e0446014316e20e1fa33f91ae18","reviewed_candidate_tree":"5856dd2dd2def803ad330dc7e5447c4c53083512","semantic_projection_sha256":"b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4","approved_date":"2026-12-30","approved_counts":{"operations":14,"reasons":46,"rows":230,"v1_pairs":142},"scope":"v2.1 Option1 static contract, schema, generated docs, renderer and validator/oracle semantics"}
- `production_implementation_start`：SEE_TOP_LEVEL_PRODUCTION_IMPLEMENTATION_START_CONDITIONAL_PENDING_FREEZE_HASH_SCOPE_VERIFICATION
