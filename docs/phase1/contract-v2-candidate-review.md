# AdbFlow v2.1 Option1 device_ref 候选审阅与架构师待签报告

候选：`adbflow-phase1-v2-hardened-r1`；schema：`2.1`；状态：`CANDIDATE_PENDING_ARCHITECT_SIGNOFF`。这是未签候选，不是当前权威、发布或实现授权。

父提交 `90c5b5f0fec5406e94a8342a12598a680a63aec1` 的 90c v2.0 仅作历史证据保留；Owner Item132 批准 Option1 公开/内部身份治理加严，架构师提供正式候选方向但尚未签发 r1。架构师与独立 QA 均为 `PENDING_NOT_SIGNED` / `PENDING_NOT_SIGNED`；未宣称产品 PASS、发布、实现启动或真机权限。

## M7 精确变更与 90c 不变语义

- **版本身份**：契约 ID 改为 `adbflow-phase1-v2-hardened-r1`，schema 改为 `2.1`，所有新持久记录用 contract ID r1 / schema 2.1；90c 未被改写，只作为历史父提交。
- **内部边界**：`canonical_device_key` 仍是 `SHA-256(ASCII("adbflow.lock.v1:usb:") || raw serial UTF-8)` 64 小写 hex，只进 ACL 保护内部锁、epoch/auth、locator 与 legacy quarantine；不进入 CLI、信封、日志、证据、pending、history、audit、original_pending 或 operation_data。
- **安装密钥**：复用既有 `auth/authority-map.key`，恰 32 CSPRNG bytes；仅在真正 virgin provisioning 的 canonical 锁内 create-if-absent；缺、错长、不可读、非 regular、symlink/junction/reparse、ambiguous 或已有 install 足迹时 fail-closed，绝不覆盖或回退。
- **公开 device_ref**：完整 64 小写 hex 的 `HMAC-SHA-256(K_install, ASCII("adbflow.install.device_ref.v1") || 0x00 || canonical_ascii)`；与 10-hex alias、16-hex mask、进程临时 key、无盐 digest 域分离，不可截短冒充。
- **记录投影**：pending、envelope、authorization、intent.list、intent.dispose audit、original_pending 与历史投影统一使用 device_ref；r1 audit digest 改名 `original_pending_sha256` 并固定 exact canonical UTF-8 JSON snapshot 定义。
- **保留 90c 语义**：POSITIVE/TRUSTED_NEGATIVE/UNKNOWN truth, verified true/false/null and the two safe pre-write paths with dual-evidence observed_transition；Option A with no persistent target binding or target-related pending secret；M2 pure-local disposition with outer PASS/0, verified=null and LOCAL_INTENT_METADATA while preserving original pending facts；irreversible Popen dispatch fact, zero post-Popen unauthenticated text-marker exceptions and commit/release separation；same canonical lock plus persistent monotonic revocation epoch for B3；open shell-safe and protected exact-byte SSID validators；46 reasons, 230 exit rows, 142 v1 mappings and the existing API/empty-certification/real-device freezes。
- **明确未做**：本提交只改契约/schema/生成文档/渲染与验证工具；生产 runtime、官方 tests、认证、QA、v1、历史证据、真机与其它分支未改。

## 密钥生命周期、备份恢复与 r1 轮换边界

| 阶段 | 规则 |
|---|---|
| provisioning | approved authorization/registration installation provisioning point only; no read-only discovery, listing, check, dry-run, recovery read or local dispose may create it；exclusive canonical device lock held across the virgin check and create-if-absent commit；atomic create-if-absent=true |
| reuse | Once provisioned, reuse the exact existing key for every device and every authorized registration on that installation. |
| existing approval key | {"path":"auth/open-approval.key","role":"EXISTING_BL03_OPEN_APPROVAL_DIGEST_KEY_ONLY","used_for_device_ref":false,"counts_as_second_or_redundant_device_identity_key":false,"may_replace_or_reseed_authority_map_key":false,"must_not_be_printed_or_embedded":true} |
| validate/fail-closed | 恰 32 bytes；缺/坏/错长/不可读/symlink/reparse fail before arm/Popen；INTERNAL_ERROR/FAIL/30、verified=null、write=false、pending unchanged |
| backup/restore | True：恢复同一 K 以保 device_ref 连续；不一致 fail-closed；With no canonical-bearing protected authority or locator evidence, an arbitrary exact-32-byte replacement cannot be distinguished from the original key; restore provenance is mandatory and this residual is listed for architect decision. |
| rotation | r1 不支持，自动/原地替换/静默重建均禁止；Any rotation or replacement requires a future signed contract/schema revision defining versioned key generations, dual-read/migration of device_ref, audit provenance, rollback and fail-closed partial-rotation behavior; r1 refuses rather than mutates. |
| pure-local dispose | Stored v2.1 pending/audit device_ref and ACL-protected internal locator are sufficient for explicit pure-local disposition by stored UUID+ref+confirmation; no new K_install, transport read or raw-serial derivation is required. |

测试向量：`{"test_only":true,"raw_serial":"ADBFLOW-VECTOR-01","k_install_hex":"000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f","canonical_device_key":"29642c54d6459dc63e0ecea11f6dc606efa05167b06f72eb54fd57cb95bdf3eb","device_ref":"593ad053ec3c382af5262de0d85121394f52002049ff73827a756f2bf47263af","second_install_k_hex":"ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff","second_device_ref":"6aa6746e4276707a503e83f67e6e6c6a7b7129d33cb810c94a8154138fa6a803","same_install_stability":"REF1 equals REF1 for the vector serial","cross_install_independence":"REF1 != REF2"}`。验证工具重算 canonical、HMAC 域、完整长度、同安装稳定与跨安装独立。

## Legacy 2.0 版本化处理

旧 90c/6835 `schema_version=2.0` 记录只按封闭旧 schema 在 ACL 内部 quarantine/migration 中识别。未决 active 只有在 canonical 锁、epoch/auth 完整、K 有效且可唯一定位时才能原子迁移；原字节/摘要留在 `legacy-quarantine`，新记录保留 intent UUID、phase、write_dispatched、observed_transition、verified、scope、时间戳、original_device 等全部事实，并加入 `LEGACY_2_0_MIGRATED` provenance。generic/MAP/无盐显示绝不提升为 trusted keyed metadata，也绝不满足新 Popen/write precondition。

不可变旧 history/audit 不原地重写，不从新 CLI/envelope 输出 canonical；旧 `original_pending_canonical_sha256` 仅留在旧版本内部证据，r1 disposition 新建带 `original_pending_sha256` 的独立审计。

| 状态 | 迁移/处理 | 输出与禁止 |
|---|---|---|
| `LEGACY_ACTIVE_2_0_VALID` | write exact original legacy record to ACL-protected legacy-quarantine/active/<intent_id>.<original_sha256>.original.json; derive device_ref from stored canonical and K_install with the r1 HMAC domain; construct r1 pending with schema_version 2.1, contract_id r1, device_ref and LEGACY_UNVERIFIED provenance; copy every original fact unchanged (intent id, phase, write_dispatched, observed_transition, verified, verified_scope, timestamps, original_device) except the versioned canonical-to-ref projection; commit quarantine + r1 pending + ACL-protected internal locator via recoverable atomic journal; remove or switch the old active slot only after durable confirmation; never alter the quarantined bytes | r1 pending at intents/<device_ref>.json with provenance.record_origin=LEGACY_2_0_MIGRATED；forbidden=`["new pending arm overwriting it","new Popen","promotion of legacy display","silent trust upgrade"]` |
| `LEGACY_ACTIVE_2_0_DISPATCHED` | same quarantine/derive/locator commit; preserve phase dispatched and irreversible write_dispatched=true exactly | r1 pending with LEGACY_UNTRUSTED_DISPLAY_PRESERVED and unchanged dispatch fact；forbidden=`["rollback to armed","second dispatch","reconstruct verified without an existing durable fact"]` |
| `LEGACY_ACTIVE_2_0_KEY_UNAVAILABLE_OR_CORRUPT` | leave exact legacy facts in place; no derivation, no key create, no overwrite | existing legacy active record unchanged internally; new derive/register/arm/write fail INTERNAL_ERROR before Popen with verified=null；forbidden=`[]` |
| `LEGACY_IMMUTABLE_HISTORY_OR_ARCHIVE` | do not rewrite, rename in place or drop facts; retain exact internal bytes in protected history/quarantine | internal legacy version remains 2.0; public versioned read may return safe summary without canonical/old weak identifiers；forbidden=`["public canonical export","in-place 2.1 relabel","discarding original provenance"]` |
| `LEGACY_LOCAL_DISPOSITION_AUDIT_2_0` | retain exact old audit bytes and old digest field inside protected evidence; do not rename old digest in place | new r1 disposition of an active legacy/migrated pending creates a separate new r1 audit with original_pending_sha256 over the immutable r1 snapshot; old audit remains historical；forbidden=`["silent relabel original_pending_canonical_sha256","drop old audit","emit canonical in r1 disposition data"]` |

## QA 接受/拒绝矩阵

| 类别 | case | 期望 |
|---|---|---|
| ACCEPT | `same_install_same_device_stable` | `ACCEPT_SAME_DEVICE_REF` |
| ACCEPT | `different_install_keys_same_device_different_refs` | `ACCEPT_CROSS_INSTALL_INDEPENDENCE` |
| ACCEPT | `native_pending_with_keyed_device_ref` | `ACCEPT_R1_PENDING` |
| ACCEPT | `local_dispose_without_key_uses_stored_ref` | `ACCEPT_LOCAL_DISPOSITION` |
| ACCEPT | `legacy_active_migrates_with_provenance` | `ACCEPT_VERSIONED_MIGRATION` |
| ACCEPT | `legacy_history_remains_immutable_and_internal` | `ACCEPT_QUARANTINED_HISTORY` |
| REJECT | `canonical_in_pending` | `REJECT_PUBLIC_CANONICAL` |
| REJECT | `canonical_in_original_pending` | `REJECT_NESTED_PUBLIC_CANONICAL` |
| REJECT | `canonical_in_disposition_audit` | `REJECT_AUDIT_CANONICAL` |
| REJECT | `old_digest_name_in_r1_audit` | `REJECT_OLD_DIGEST_FIELD` |
| REJECT | `unsalted_digest_renamed_device_ref` | `REJECT_WRONG_DOMAIN` |
| REJECT | `short_alias_as_device_ref` | `REJECT_NONFULLWIDTH_REF` |
| REJECT | `process_temp_hmac_as_device_ref` | `REJECT_EPHEMERAL_REF` |
| REJECT | `generic_or_map_display_in_native_write` | `REJECT_LEGACY_DISPLAY_PRECONDITION` |
| REJECT | `missing_install_key` | `FAIL_CLOSED_KEY_UNAVAILABLE` |
| REJECT | `zero_or_wrong_length_key` | `FAIL_CLOSED_KEY_LENGTH` |
| REJECT | `symlink_or_reparse_key` | `FAIL_CLOSED_KEY_PATH` |
| REJECT | `legacy_record_treated_as_new_r1` | `REJECT_VERSION_CONFUSION` |
| REJECT | `legacy_facts_rewritten_or_dropped` | `REJECT_MIGRATION_FACT_LOSS` |
| REJECT | `migrated_legacy_display_promoted_to_trusted` | `REJECT_DISPLAY_PROMOTION` |
| REJECT | `key_rotation_or_rebuild_in_r1` | `REJECT_R1_ROTATION` |

## 架构师待签与未决点

- Whether the ACL-protected internal intent locator is the approved mechanism for key-independent local disposition after the installation key is unavailable.
- Whether a future signed revision or a stronger protected key-commitment record is required for wrong-but-exact-length key restore detection when no canonical-bearing authority record remains.
- Which protected migration command or recovery trigger is authorized to perform explicit active 2.0-to-2.1 commits; r1 fixes the transaction and provenance, not a public operation name.
- r1 候选未签；任何签发必须明确合约字节、语义投影、修订元数据与剩余规则的裁决，并保留独立 QA 与所有真机/认证冻结。

## 可复现生成、校验与损坏注入

```powershell
py tools\render_contract_v2_doc.py
py tools\render_contract_v2_doc.py --check
py tools\validate_contract_v2.py
py tools\validate_contract_v2.py --self-test
```

验证器严格 JSON 解析并拒绝重复键，重算 HMAC/canonical 测试向量，检查候选身份、schema/contract 一致性、230 出口/46 reason/142 v1 映射、device_ref 公式/域/长度、公开字段禁 canonical、密钥生命周期、legacy 版本隔离/迁移事实保留/audit digest、Option A、M2/B3/SSID 与生成文档漂移。`--self-test` 先验证未损坏 canonical LF baseline，再保留原 23 类注入并增加 Option1/legacy/runtime-oracle 负例；每项必须命中具体目标断言。实际命令、rc、计数、耗时与最终提交由交付回报记录，不在候选文件内预填测试通过。
