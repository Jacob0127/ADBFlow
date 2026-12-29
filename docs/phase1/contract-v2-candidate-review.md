# AdbFlow v2.1 Option1 device_ref 候选审阅与架构师待签报告

候选：`adbflow-phase1-v2-hardened-r1`；schema：`2.1`；状态：`CANDIDATE_PENDING_ARCHITECT_SIGNOFF`。这是未签候选，不是当前权威、发布或实现授权。

父提交 `90c5b5f0fec5406e94a8342a12598a680a63aec1` 的 90c v2.0 仅作历史证据保留；Owner Item132 批准 Option1 公开/内部身份治理加严，架构师提供正式候选方向但尚未签发 r1。架构师与独立 QA 均为 `PENDING_NOT_SIGNED` / `PENDING_NOT_SIGNED`；未宣称产品 PASS、发布、实现启动或真机权限。
本返工覆盖架构与独立 QA 对 `ffa5c7a9530b4437bac2445e4438acbae52b8061` 的 HOLD：在同一新 unsigned 候选闭合 QA-FFA-01/HOLD-1 的全主入口 closed JSON Schema 前置、provisioning committed raw journal pin/严格 epoch-time，及 HOLD-2 的 cleanup ROLLBACK_REQUIRED 单一 phase→output 表；同时完整保留 QA-B077-01 至 QA-B077-08、F1/F4、真实 90c fixture、H1/H2 与 QA-84D-03 回归。

## M7 精确变更与 90c 不变语义

- **版本身份**：契约 ID 改为 `adbflow-phase1-v2-hardened-r1`，schema 改为 `2.1`，所有新持久记录用 contract ID r1 / schema 2.1；90c 未被改写，只作为历史父提交。
- **内部边界**：`canonical_device_key` 仍是 `SHA-256(ASCII("adbflow.lock.v1:usb:") || raw serial UTF-8)` 64 小写 hex，只进 ACL 保护内部锁、epoch/auth、locator 与 legacy quarantine；不进入 CLI、信封、日志、证据、pending、history、audit、original_pending 或 operation_data。
- **安装密钥**：r1 规定唯一 `auth/authority-map.key`，恰 32 CSPRNG bytes；冻结 7939 runtime 尚无该键，须由授权 M7 实现/整合或可信安装升级 provenance 提供；不得以审批键替代或把现存任意 K 盲 hash 追认。仅在真正 virgin 的 canonical/provisioning 锁内 ACL-first 恢复事务创建 K+commitment；任何缺/坏/错长/链接/错误或不完整状态 fail-closed，绝不覆盖或回退。
- **commitment**：ACL 内部 sidecar `auth/authority-map.commitment.json` 保存全宽 `HMAC-SHA-256(K_install, ASCII("adbflow.install.key_commitment.v1") || 0x00)` 64 lowercase hex，恒定时间验证；不用于 derivation，不进入任何公开面；错误 exact32 K、错 pair、错误恢复与 pre-r1 无来源升级拒绝。
- **公开 device_ref**：完整 64 小写 hex 的 `HMAC-SHA-256(K_install, ASCII("adbflow.install.device_ref.v1") || 0x00 || canonical_ascii)`；与 10-hex alias、16-hex mask、进程临时 key、无盐 digest 域分离，不可截短冒充。
- **记录投影**：pending、envelope、authorization、intent.list、intent.dispose audit、original_pending 与历史投影统一使用 device_ref；r1 audit digest 改名 `original_pending_sha256` 并固定 exact canonical UTF-8 JSON snapshot 定义。
- **凭据旁路关闭**：公开 migrated provenance 仅含版本/trust/derivation/opaque `migration_fact_id`，不含 raw-record SHA/长度/内部路径；legacy 公共 receipt 仅含 opaque `archive_fact_id` 与安全事实；raw digest 只在 ACL manifest/journal/locator，不形成离线 oracle。
- **公开 auth display**：auth.register/list/revoke/approve-open 的 alias 仅 `device-[0-9a-f]{10}`、masked 仅 `[REDACTED_HMAC_<16hex>]`；这是待改 runtime 要求，冻结无盐/MAP 显示不满足，inventory discovery 另界。
- **locator/迁移**：r1 与 key-independent legacy locator、tombstone、exact pending byte digest、原子 pending+locator 更新/清理、epoch/null 封闭规则、错误即 INTERNAL 且不自动修；legacy active 迁移仅显式 state-root owner/授权 QA harness 操作者经 ACL journal/备份验证执行，不混入 14 普通操作，任何读/list/startup/write 不触发。
- **H1 公开摘要旁路彻底关闭**：policy/projection/read 文案也明确公开 receipt/export 只含 opaque fact ID 与 safe facts；raw-record SHA/长度/raw/manifest 路径仅 ACL manifest/journal/locator，公开文档与 schema 均不携带。
- **H2 opaque fact ID**：migration_fact_id 与 archive_fact_id 必须由 OS CSPRNG 在锁内新采样 UUIDv4，禁止从 raw/canonical/K/device_ref/时间/计数派生；ACL fact index create-if-absent，碰撞最多8次后 fail-closed；migration ID 在 pending/locator/manifest/journal 全等，archive ID 在 receipt 两副本/manifest/journal/tombstone 全等。
- **H3 升级/备份 proof**：closed pre_r1 upgrade proof 绑定 K SHA、canonical/ref、现有 keyed alias/mask、issuer/actor/root/authorization、source 信任策略、verified_at/not_after/single-use；migration backup evidence 绑定可信 backup source、subject raw bytes、QA task、验证工具/结果/时效与 single-use，并进入 authorization/journal。
- **H4 journal pin**：migration journal 提交前钉住 manifest 精确字节 length/SHA、pending/locator V1 bytes、verified backup evidence ID/bytes/status/not_after；recovery 全部重算，不能接受重写后自洽的 manifest，明确 disk-full/rename/active slot 歧义与不双重迁移。
- **M1 tombstone 精确语义**：R1 tombstone 必须非null device_ref、archive_fact_id=null；legacy tombstone 必须 device_ref=null、archive_fact_id非null且 history 只 legacy receipt；history/last pending 固定命名 V1 字节流与 length/SHA，same-journal cleanup 钉住 locator/tombstone/history 并幂等恢复。
- **QA-84D-02 key-free bootstrap**：受保护显式入口仅由 state-root owner/任务绑定 QA operator 从真实无 K、无 locator、无 quarantine 的 90c active pending 按 stored UUID+确认启动；ACL 内部安全唯一枚举/路径检查后，持久 raw/manifest/locator/receipt/tombstone/journal 并验证字节 pin 才清 active；普通入口发现缺 locator 不自动修，K 有效时禁 bootstrap 只走授权迁移，同 actor 显式幂等恢复/回滚。
- **QA-84D-03 runtime 强制门**：schema/正则只约束形状，不能证明 trusted keyed HMAC 来源；下一授权 runtime 与 fake-root QA 必须验正确 per-install HMAC 域和受保护 provenance，MAP/generic placeholder 只能 device_ref=null 的 untrusted inventory discovery，placeholder+非null ref 或 keyed-looking shape 不得获 trust、进 arm/Popen/write 或持久化。
- **F1 信任锚/时间/消费与 closed-schema 前置**：每个 standalone 与 integrated authorization、proof、backup evidence、consumption 和 provisioning/bootstrap 主入口在任何成功摘要/授权转移/expected artifact/清 active 前，必须强制完整 closed JSON Schema（required、additionalProperties=false、type/pattern/enum/const/条件）；额外字段、缺字段、malformed RFC3339、错 epoch pair 或时间顺序直接 fail-closed。配置 registry 独立于对象自报 digest；oracle 按 expected registry+role+actor/source/QA task 比全部 anchor，且严格校验 expected actor/root/auth token。consume-once record 绑定 exact raw hash/journal/operation/consumed_at，回滚不释放。
- **F2 exact raw/relationships/recovery**：每个 migration/cleanup/bootstrap/provisioning 提交版 journal 另带 closed immutable committed_journal_pin，pin 完整 64hex 原始 SHA256、原始长度、journal ID/kind/phase；provisioning key recovery 以及 migration/cleanup/bootstrap recovery 都接受 supplied committed raw bytes，直接验长度/SHA、解析相等、canonical V1 字节与 closed schema，不能由 mutated dict 重序列化或协调 re-pin 自证。迁移恢复逐项绑定 locator→pending、manifest→原 legacy、journal→evidence ID/status/verified_at/not_after/anchors/consumption、K→device_ref 及所有输出；错误/缺失/stale pin、重复或事实丢失在成功摘要与 settled 返回前 fail-closed。
- **F3 真实 90c runtime v1 状态机**：正例从冻结 90c IntentStore.arm + state.atomic_json 可复现的六字段 schema 1.0 compact ASCII sorted JSON+LF 255-byte fixture（SHA256 f7ec945e…6aed4f）开始，逐项校验权威 intents/<64hex>.json、全局 UUID 唯一性、文件名/canonical/raw bytes；十四字段 schema 2.0 仅作为独立标注的 dev contract fixture（pretty 696/75bdcad3… 不是 runtime artifact，compact 607/60442633…仅走 dev migration），绝不冒充实际 90c 输出。run/resume 六阶段保持 raw-first：原 raw 与 journal raw/pin 先于 manifest/locator/receipt/tombstone，active-clear 最后；resume 先验 supplied committed raw/pin、closed schema、已知且匹配的 fault 标签、完整前期输出与 actor/evidence，再允许转移，禁止先伪造阶段后补输出、未知 fault 静默忽略或自证 canonical 重写。
- **F4 cleanup schema 穷举**：LOCATOR_CLEANUP/R1、LOCATOR_CLEANUP/LEGACY、KEY_FREE_BOOTSTRAP/LEGACY 三分支分别关闭 phase enum 与 manifest/bootstrap required-null 组合；普通 legacy cleanup 不得使用 bootstrap-only phase 或 nullable manifest/raw pins。
- **HOLD-2 cleanup rollback 输出矩阵**：integrated oracle 与 presence helper 共用同一 phase→output 表；ROLLBACK_REQUIRED 仅接受 history/tombstone=(0,0)、(1,0)、(1,1)，明确拒绝 tombstone-only (0,1)、负值、bool、>1 与重复输出；HISTORY_WRITTEN=(1,0)、LOCATOR_TOMBSTONE_COMMITTED=(1,1)、CLEARED=(1,1) 且 no active、ROLLED_BACK=(0,0) 且完整旧 active。
- **保留 90c 语义**：POSITIVE/TRUSTED_NEGATIVE/UNKNOWN truth, verified true/false/null and the two safe pre-write paths with dual-evidence observed_transition；Option A with no persistent target binding or target-related pending secret；M2 pure-local disposition with outer PASS/0, verified=null and LOCAL_INTENT_METADATA while preserving original pending facts；irreversible Popen dispatch fact, zero post-Popen unauthenticated text-marker exceptions and commit/release separation；same canonical lock plus persistent monotonic revocation epoch for B3；open shell-safe and protected exact-byte SSID validators；46 reasons, 230 exit rows, 142 v1 mappings and the existing API/empty-certification/real-device freezes。
- **明确未做**：本提交只改契约/schema/生成文档/渲染与验证工具；生产 runtime、官方 tests、认证、QA、v1、历史证据、真机与其它分支未改。

## 密钥生命周期、备份恢复与 r1 轮换边界

| 阶段 | 规则 |
|---|---|
| provisioning | approved authorization/registration installation provisioning point only; no read-only discovery, listing, check, dry-run, recovery read or local dispose may create it；exclusive canonical device lock held across the virgin check and create-if-absent commit；atomic create-if-absent=true |
| runtime key provenance | {"frozen_7939_runtime_contains_authority_map_key":false,"frozen_7939_runtime_id_key":"auth/open-approval.key","frozen_7939_runtime_id_key_scope":"EXISTING_OPEN_APPROVAL_DIGEST_ONLY","decision":"USE_SINGLE_INSTALLATION_IDENTITY_KEY_AT_auth/authority-map.key_WHEN_AUTHORITATIVE_M7_RUNTIME_IMPLEMENTS_OR_INTEGRATES_BL03","current_status":"AUTHORITATIVE_RUNTIME_M7_IMPLEMENTATION_PRECONDITION_NOT_YET_IMPLEMENTED_IN_FROZEN_RUNTIME","must_not_claim_existing_runtime_key_without_evidence":true,"cannot_substitute_open_approval_key":true,"no_second_installation_key":true}；["Provide an existing exact-32-byte authority-map.key only through an authorized BL-03 integration or trusted installation upgrade provenance; absence of evidence is not proof of existence.","Implement and verify current-user ACL regular no-link/no-reparse storage and key+commitment recovery only on authorized M7 runtime/fake-root QA.","Pre-r1 established install with approval footprint but no authority-map.key remains non-virgin and fails closed unless explicit authorized upgrade source/proof is provided.","Expose only public r1 keyed display generated with the planned versioned domain; do not relabel frozen unsalted legacy aliases as trusted."] |
| commitment sidecar | {"name":"K_install_commitment","purpose":"Detect a missing, corrupt, substituted exact-32-byte installation identity key even when only canonical-bearing legacy evidence exists.","formula":"lowercase_hex(HMAC-SHA-256(K_install, ASCII(\"adbflow.install.key_commitment.v1\") || 0x00))","output_bytes":32,"hmac_domain":"adbflow.install.key_commitment.v1\\x00","stored_path":"auth/authority-map.commitment.json","stored_representation":"full 64 lowercase hexadecimal characters in the closed ACL-protected auth sidecar","schema_ref":"#/installation_key_commitment_schema","domain_separated_from_device_ref":true,"used_to_derive_device_ref_or_alias":false,"must_not_enter":["CLI","envelopes","pending","history","audit","logs","evidence","operation_data"],"comparison":"constant-time comparison of the full 32-byte digest, equivalently compare_digest of two exact lowercase-64-hex strings","same_os_user_limit":"Replacing both K_install and the verifier consistently is an ACL-external same-user compromise and is not claimed to be detected."} |
| commitment states/journal | {"states":[{"id":"VIRGIN_ELIGIBLE","key":"absent","verifier":"absent","r1_or_keyed_footprint":false,"action":"AUTHORIZED_VIRGIN_PROVISIONING_ONLY"},{"id":"INCOMPLETE_KEY_ONLY","key":"exact32","verifier":"absent","r1_or_keyed_footprint":false,"action":"EXPLICIT_AUTHORIZED_SAME_JOURNAL_RECOVERY_ONLY_NOT_NEW_PROVISIONING"},{"id":"INCOMPLETE_VERIFIER_ONLY","key":"absent","verifier":"present","r1_or_keyed_footprint":false,"action":"EXPLICIT_AUTHORIZED_SAME_JOURNAL_RECOVERY_ONLY_NEVER_VIRGIN"},{"id":"COMPLETE_MATCH","key":"exact32","verifier":"match","r1_or_keyed_footprint":"any","action":"ALLOW_R1_DERIVATION_AND_OPERATION_UNDER_EXISTING_RULES"},{"id":"R1_FOOTPRINT_MISSING_KEY_OR_VERIFIER","key":"absent_or_invalid","verifier":"absent_or_invalid","r1_or_keyed_footprint":true,"action":"UNAVAILABLE_OR_CORRUPT_INTERNAL_ERROR_NO_REBUILD"},{"id":"PRE_R1_KEY_WITHOUT_VERIFIER","key":"exact32","verifier":"absent","r1_or_keyed_footprint":"legacy_only","action":"EXPLICIT_AUTHORIZED_UPGRADE_ONLY_WITH_TRUSTED_BACKUP_SOURCE_OR_PROTECTED_CANONICAL_PROOF"},{"id":"KEY_OR_VERIFIER_PATH_OR_ACL_ERROR","key":"any","verifier":"any","r1_or_keyed_footprint":"any","action":"ERROR_INTERNAL_ERROR_NO_REBUILD"},{"id":"EXACT32_KEY_VERIFIER_MISMATCH","key":"exact32","verifier":"mismatch","r1_or_keyed_footprint":"any","action":"WRONG_OR_CORRUPT_INTERNAL_ERROR_NO_REBUILD"}],"error_outcome":{"reason_code":"INTERNAL_ERROR","state":"FAIL","exit_code":30,"verified":null,"verified_scope":"NONE","write_dispatched":false,"observed_transition":false,"pending_effect":"EXISTING_UNCHANGED","zero_popen_zero_write":true},"provisioning_transaction":{"lock":"exclusive canonical device lock plus installation-wide provisioning lock","acl_metadata_first":"Before K_install or the verifier becomes usable, enforce root/auth current-user-only ACL, regular-file/no-link/no-reparse checks, create ACL-protected staging/journal metadata and fsync it.","journal_path":"auth/authority-map.commitment.journal.json","journal_schema_ref":"#/installation_key_provisioning_journal_schema","stages":["PREPARED_ACL_ENFORCED","KEY_COMMITTED","COMMITMENT_COMMITTED","VERIFIER_VERIFIED","CLEARED"],"virgin_only":true,"key_and_verifier_same_recoverable_transaction":true,"wrong_or_partial_stage":"Only the same authorized state-root owner/operator may explicitly rerun or roll back using the journal; ordinary startup, auth, derive, read, list, dispose or migration never auto-recovers or overwrites.","no_auto_repair":true,"journal_commit_pin_schema_ref":"#/journal_commit_pin_schema","raw_journal_pin_required":true,"raw_journal_pin_rule":"Provisioning recovery receives exact supplied committed journal bytes plus immutable committed_journal_pin, validates length/SHA/parsed equality/canonical V1 bytes/closed schema/epoch/time before accepting any proof, consumption, authorization or key commitment transition."},"pre_r1_upgrade":{"hash_current_existing_key_to_self_authorize":false,"required":["explicit authorized local operator selection","exclusive canonical device lock plus provisioning lock","closed VERIFIED_MATCH proof from trusted/owner or task-bound QA harness or authorized BL03 source","proof key_sha256 equals exact-32-byte candidate K","proof canonical/device_ref/alias/masked consistency matches protected existing records","evidence verified_at <= now < not_after and unconsumed","closed verifier written and journaled with proof id/digest"],"ordinary_auth_or_derive_may_upgrade":false,"proof_schema_ref":"#/pre_r1_key_upgrade_proof_schema","proof_verification_required":true,"trusted_source_policy_version":"r1-authorized-upgrade-proof.v1","replay_and_expiry":"Proof is single-use, consumed under the same provisioning lock/journal. Expired, future-dated beyond verification policy, replayed, consumed, mismatched actor/root/authorization/source or failed verification returns INTERNAL_ERROR before verifier output or K use.","mismatch_or_failure":{"reason_code":"INTERNAL_ERROR","state":"FAIL","exit_code":30,"verified":null,"write_dispatched":false,"observed_transition":false,"pending_effect":"EXISTING_UNCHANGED"},"configured_trust_anchor_policy_ref":"#/trust_anchor_policy","consumption_policy_ref":"#/trust_consumption_policy","consumption_required":true},"backup_restore":{"restore_key_and_verifier_as_pair":true,"verify_match_constant_time":true,"mismatch_or_missing_pair":"INTERNAL_ERROR fail-closed; never hash the restored key to bless it or rewrite pending/history/audit"}} |
| reuse | Once provisioned, reuse the exact existing key for every device and every authorized registration on that installation. |
| existing approval key | {"path":"auth/open-approval.key","role":"EXISTING_BL03_OPEN_APPROVAL_DIGEST_KEY_ONLY","used_for_device_ref":false,"counts_as_second_or_redundant_device_identity_key":false,"may_replace_or_reseed_authority_map_key":false,"must_not_be_printed_or_embedded":true} |
| validate/fail-closed | 恰 32 bytes；缺/坏/错长/不可读/symlink/reparse fail before arm/Popen；INTERNAL_ERROR/FAIL/30、verified=null、write=false、pending unchanged |
| backup/restore | True：恢复同一 K 以保 device_ref 连续；不一致 fail-closed；Resolved for r1 authoritative runtime by the ACL-protected key commitment: exact-32 wrong key fails verifier match. Same-user replacement of both K and verifier remains outside ACL threat model. |
| rotation | r1 不支持，自动/原地替换/静默重建均禁止；Any rotation or replacement requires a future signed contract/schema revision defining versioned key generations, dual-read/migration of device_ref, audit provenance, rollback and fail-closed partial-rotation behavior; r1 refuses rather than mutates. |
| pure-local dispose | Stored v2.1 pending/audit device_ref and ACL-protected internal locator are sufficient for explicit pure-local disposition by stored UUID+ref+confirmation; no new K_install, transport read or raw-serial derivation is required. |

测试向量：`{"test_only":true,"raw_serial":"ADBFLOW-VECTOR-01","k_install_hex":"000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f","canonical_device_key":"29642c54d6459dc63e0ecea11f6dc606efa05167b06f72eb54fd57cb95bdf3eb","device_ref":"593ad053ec3c382af5262de0d85121394f52002049ff73827a756f2bf47263af","second_install_k_hex":"ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff","second_device_ref":"6aa6746e4276707a503e83f67e6e6c6a7b7129d33cb810c94a8154138fa6a803","same_install_stability":"REF1 equals REF1 for the vector serial","cross_install_independence":"REF1 != REF2","key_commitment_hex":"50fb91a8129dd3179fe391356b8acba5bb69ae119b2a6f789acea14ae9d285f3","commitment_domain":"adbflow.install.key_commitment.v1\\x00"}`。验证工具重算 canonical、HMAC 域、完整长度、同安装稳定与跨安装独立。

## Legacy 2.0 版本化处理

实际冻结 90c runtime 只写六字段 `schema_version=1.0`（schema_version/canonical_device_key/operation/intent_id/phase/created_at）并通过 compact ASCII sorted JSON+LF 持久化；该版本进入真实 bootstrap 与显式授权 migration。迁移保留六字段事实，缺失字段只按冻结策略以 NULL/NONE/显式 absence sentinel 表示且标为 untrusted，不伪造 original_device、verified 或 transition。十四字段 `schema_version=2.0` 是独立 dev contract fixture，仅按显式 versioned migration 条件处理，其 pretty bytes 或 compact 重编码均不冒充实际 90c runtime 输出。

不可变旧 history/audit 不原地重写，不从新 CLI/envelope 输出 canonical；旧 `original_pending_canonical_sha256` 仅留在旧版本内部证据，r1 disposition 新建带 `original_pending_sha256` 的独立审计。
缺 K 的未迁移 2.0 pending 可用 key-independent 内部 legacy locator 按已存 UUID+确认纯本地处置：不造 device_ref、不写 r1 audit、不提升显示，产出 canonical-free `legacy_local_disposition_receipt`，并在 ACL 内部保存原字节/manifest 与安全事实。

| 状态 | 迁移/处理 | 输出与禁止 |
|---|---|---|
| `LEGACY_ACTIVE_2_0_VALID` | write exact original legacy bytes to ACL-protected legacy-quarantine/active/<intent_id>.<raw_sha256>.original.bin, fsync, then write separate .manifest.json with length/hash/source/tool/journal/epoch; never parse/reserialize for fidelity; derive device_ref from stored canonical and K_install with the r1 HMAC domain and verified matching commitment; construct r1 pending with schema_version 2.1, contract_id r1, device_ref and exact provenance tokens record_origin=LEGACY_2_0_MIGRATED and display_trust=LEGACY_UNTRUSTED_DISPLAY_PRESERVED; copy every original fact unchanged (intent id, phase, write_dispatched, observed_transition, verified, verified_scope, timestamps, original_device) except the versioned canonical-to-ref projection; commit raw member + manifest + r1 pending + exact-bytes ACL locator via explicit authorized recoverable migration journal; switch the old active slot only after durable confirmation and journal proof; never alter raw quarantine member/manifest bytes | r1 pending at intents/<device_ref>.json with provenance.record_origin=LEGACY_2_0_MIGRATED；forbidden=`["new pending arm overwriting it","new Popen","promotion of legacy display","silent trust upgrade"]` |
| `LEGACY_ACTIVE_2_0_DISPATCHED` | same explicit authorized raw/quarantine/commitment/journaled migration transaction; preserve phase dispatched and irreversible write_dispatched=true exactly | r1 pending with LEGACY_UNTRUSTED_DISPLAY_PRESERVED and unchanged dispatch fact；forbidden=`["rollback to armed","second dispatch","reconstruct verified without an existing durable fact"]` |
| `LEGACY_ACTIVE_2_0_KEY_UNAVAILABLE_OR_CORRUPT` | leave exact raw legacy facts/active slot in place; no derivation, key create, verifier self-bless, overwrite or implicit migration | existing legacy active record byte-unchanged internally; new derive/register/arm/write fail INTERNAL_ERROR before Popen with verified=null; key-independent local disposition may issue canonical-free receipt；forbidden=`[]` |
| `LEGACY_IMMUTABLE_HISTORY_OR_ARCHIVE` | do not rewrite, rename in place or drop facts; retain exact internal bytes in protected history/quarantine | internal legacy version remains 2.0; public versioned read may return safe summary without canonical/old weak identifiers；forbidden=`["public canonical export","in-place 2.1 relabel","discarding original provenance"]` |
| `LEGACY_LOCAL_DISPOSITION_AUDIT_2_0` | retain exact old audit bytes and old digest field inside protected evidence; do not rename old digest in place | migrated r1 pending disposition creates the r1 audit with original_pending_sha256; unmigrated legacy key-independent disposition creates the separate canonical-free legacy_local_disposition_receipt and preserves raw member plus old audit provenance; old audit remains historical；forbidden=`["silent relabel original_pending_canonical_sha256","drop old audit","emit canonical in r1 disposition data"]` |

## QA 接受/拒绝矩阵

| 类别 | case | 期望 |
|---|---|---|
| ACCEPT | `same_install_same_device_stable` | `ACCEPT_SAME_DEVICE_REF` |
| ACCEPT | `different_install_keys_same_device_different_refs` | `ACCEPT_CROSS_INSTALL_INDEPENDENCE` |
| ACCEPT | `native_pending_with_keyed_device_ref` | `ACCEPT_R1_PENDING` |
| ACCEPT | `local_dispose_without_key_uses_stored_ref` | `ACCEPT_LOCAL_DISPOSITION` |
| ACCEPT | `legacy_active_migrates_with_provenance` | `ACCEPT_VERSIONED_MIGRATION` |
| ACCEPT | `legacy_history_remains_immutable_and_internal` | `ACCEPT_QUARANTINED_HISTORY` |
| ACCEPT | `virgin_key_and_commitment_transaction` | `ACCEPT_VIRGIN_PROVISIONING` |
| ACCEPT | `commitment_constant_time_match_allows_derive` | `ACCEPT_COMMITMENT_MATCH` |
| ACCEPT | `legacy_key_independent_dispose_without_key_or_ref` | `ACCEPT_CANONICAL_FREE_LEGACY_RECEIPT` |
| ACCEPT | `raw_quarantine_v1_bytes_preserved` | `ACCEPT_RAW_BYTE_FIDELITY` |
| ACCEPT | `locator_bytes_digest_updated_atomically` | `ACCEPT_LOCATOR_ATOMIC_MUTATION` |
| ACCEPT | `authorized_explicit_migration_and_recovery` | `ACCEPT_EXPLICIT_AUTHORIZED_JOURNAL` |
| ACCEPT | `placeholder_discovery_only_null_ref` | `ACCEPT_UNTRUSTED_DISCOVERY_NO_STORAGE` |
| ACCEPT | `runtime_verified_trusted_hmac_provenance` | `ACCEPT_ONLY_RUNTIME_VERIFIED_PROVENANCE` |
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
| REJECT | `r1_footprint_missing_commitment` | `FAIL_CLOSED_COMMITMENT_UNAVAILABLE` |
| REJECT | `incomplete_key_without_commitment_not_virgin` | `REQUIRE_AUTHORIZED_JOURNAL_RECOVERY` |
| REJECT | `exact32_wrong_key_commitment_mismatch` | `FAIL_CLOSED_WRONG_OR_CORRUPT_KEY` |
| REJECT | `hash_current_pre_r1_key_to_self_approve_upgrade` | `REJECT_UNAUTHORIZED_UPGRADE` |
| REJECT | `commitment_in_public_projection` | `REJECT_PUBLIC_VERIFIER` |
| REJECT | `locator_stale_digest_or_epoch_or_duplicate` | `REJECT_LOCATOR_INVARIANT` |
| REJECT | `automatic_migration_or_recovery` | `REJECT_AUTO_TRIGGER` |
| REJECT | `weak_authorization_display` | `REJECT_WEAK_AUTH_DISPLAY` |
| REJECT | `quarantine_reserialized_instead_of_raw` | `REJECT_RAW_BYTE_FIDELITY` |
| REJECT | `placeholder_with_trusted_nonnull_ref` | `REJECT_PLACEHOLDER_TRUSTED_COMBINATION` |
| REJECT | `shape_only_alias_claimed_runtime_trusted` | `REJECT_SHAPE_ONLY_TRUST` |

## 架构师待签与未决点

- Architect semantic and release signoff decision on this reworked unsigned candidate bytes.
- Independent QA validation of the closed state machines, crash recovery, raw-byte fidelity and public projections.
- Concrete production operator/recovery command binding may be named after signing; this candidate defines only the protected non-public entry contract and keeps it outside the 14 ordinary ADB operations.
- r1 候选未签；任何签发必须明确合约字节、语义投影、修订元数据与剩余规则的裁决，并保留独立 QA 与所有真机/认证冻结。

## 可复现生成、校验与损坏注入

```powershell
py tools\render_contract_v2_doc.py
py tools\render_contract_v2_doc.py --check
py tools\validate_contract_v2.py
py tools\validate_contract_v2.py --self-test
```

验证器严格 JSON 解析并拒绝重复键，重算 HMAC/canonical 测试向量，检查候选身份、schema/contract 一致性、230 出口/46 reason/142 v1 映射、device_ref 公式/域/长度、公开字段禁 canonical、密钥生命周期、legacy 版本隔离/迁移事实保留/audit digest、Option A、M2/B3/SSID 与生成文档漂移。`--self-test` 先验证未损坏 canonical LF baseline，再保留原 23 类注入并增加 Option1/legacy/runtime-oracle 负例；每项必须命中具体目标断言。实际命令、rc、计数、耗时与最终提交由交付回报记录，不在候选文件内预填测试通过。
