# AdbFlow R3 / A-KEY-011 Owner-only Trusted Backup 受控契约候选 v0.4.2

候选 ID：**ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.2**
日期：2026-12-31（Asia/Shanghai）
状态：**DRAFT_FOR_QA_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**

## C/§1. 身份、输入与效力边界

本文件把 v0.4 corrected revision 2 技术文本转成机器可复核的受控候选。冻结基线是 commit
6dea75f225b86252130b02be914828727a85187a、tree 51632f327fa57d524b8c77ea8644e310954906c1、corrected tag
adbflow-v2.2-r2-authoritative-freeze-corrected，tag object 35c0b5b3387232746beeb76cb205cac3ca1d7cda。
候选由 Architecture HOLD 后的 v0.4.2 修复提交从该 base 的独立分支 contract/adbflow-r3-akey011-trusted-backup-v04 写出；不改冻结 schema/validator、
旧 tag、旧 runtime/QA 分支或 v0.1…v0.4 原报告。

九份原字节副本位于 docs/phase1/r3-akey011/inputs/。exact input 为：main draft 34612B
67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5；matrix 19684B
21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17；cover 5542B
6a6fab3c09aa9fb8161223a7a8ef00d4dd66a5528b32e179b2d5d01f6e82dde0；correction 2635B
81f523d4f8b8554c318d37405e551981196ab8dac5a8c1384b7df81ff060f82d；manifest 5866B
29710ab8e27fcc86074c7dd9cebd0b992769338c29732ab3d3e1668316421418；QA report 9035B
11bfcd2f0d965fd3a2de0deb5175c30f666f1b7fbe19e799c1e05645183a4994；feedback 64130B
a9384bbe82566b3c719ac41737f3c79def69317d44fc1b559aa5522a142d29df；vectors 14313B
c7af1525596549ff2f3be05e202e1ce766dfa6be80c27c80bb0b7af619405508；oracle 50215B
9af0c6c520c166e577580d179f91fd2bf5a73ea15fb970de9ba1bf479594933e。

候选仅待 QA 与 Architecture 独立复核 exact commit/tree/artifacts，不是冻结规范，不授权 runtime、production
enroll、READY、A74、B/C、fault/seam、产品、release、H0、G1/G2、认证、API37 或 device PASS。QA 的 18/18、
211 assertions 是既有 TEST_ONLY parity；本候选结果也只证明 synthetic schema/DER/规则一致性，不证明真实
ECDSA/CNG/TPM/RSA/AES/ACL/durability/介质。

## C/§2. 公共编码与 fail-closed

canonical_v1_bytes 延续 6dea：UTF-8、key 排序、紧凑逗号/冒号、非 ASCII 不转义、拒绝重复 key/NaN/Infinity。
外部 len/SHA 针对完整 canonical raw，禁止自哈希字段。T_UUID 是 lowercase UUIDv4；T_HEX64 小写 64 hex；
T_SHA1 小写 40 hex；T_LEN 非负 integer；T_TIME 是有效 UTC 六位小数 YYYY-MM-DDTHH:MM:SS.ffffffZ；SID 是
canonical ASCII S-1-5-21-...。T_B64URL 各固定长度/字节类型无 padding，严格解码、拒绝非零 unused bits、
round-trip 逐字符相等并核对字节数。

T_SIG_DER_B64URL 是单个 canonical DER ECDSA-Sig-Value：两个 positive minimal INTEGER r,s 在 P-256 阶内，
无尾随。T_EC_P256_SPKI 是单 SPKI、id-ecPublicKey/secp256r1、65-byte uncompressed on-curve point；
T_RSA3072_SPKI 是 rsaEncryption+NULL、3072-bit modulus、65537。key id 为 DER SPKI lowercase SHA-256。
这些是结构验证，不是 possession/CNG/TPM/custody 证明。

Architecture A-02 fail-closed 约束：validator 从 SPKI DER 重算 registry 三 key id；所有时间字段含 valid_until/retention_not_before 解析真实日历；audit seq>1 必须给实际前项 raw 且 owner anchor/admin/lineage 一致；nonce seq>1 必须给实际连续 chain；artifact pins 的所有 copy custody audit token/raw 必须同一事实；logical payload purpose/oneOf 双向绑定且 K SHA 派生；protected result 的 reason/exit/state/verified/scope/dispatch/observed/terminal 规则执行。CLI record 模式强制 context-file；full-suite 执行 schema、unittest、可执行 vectors、crosswalk resolver 与 legacy regression。`n`nT_RELROOT 为 1–8 个单斜线连接 ASCII 段，每段匹配 ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$、不以点结尾、不得
case-insensitive 匹配 Windows CON/PRN/AUX/NUL/COM1..9/LPT1..9 加可选扩展名。空段、首尾斜线、反斜线、冒号、
空白、控制字符、通配符、非 ASCII 均拒绝。

automatic_recovery、old_proof_reconstruction、consumption_release_on_recovery 在所有 r3 record 中为禁键。
唯一序列化 policy 是 owner_recovery_policy=OWNER_OFFLINE_FAIL_CLOSED_RECOVERY_V1，在 compiled pin core、
manifest、receipt、proof、journal header、migration evidence 中 required const。失败不得产生成功对象，也不得
把已发生的物理变化谎报为零写。

## C/§3. Purpose、时间与 closed world

backup_purpose 只有 PRE_R1_KEY_UPGRADE|LEGACY_90C_MIGRATION。artifact subject_kind 映射为
PRE_R1_KEY_WITHOUT_VERIFIER|LEGACY_90C_MIGRATION；consumption 映射为 PRE_R1_KEY_UPGRADE_PROOF/
R1_KEY_COMMITMENT_UPGRADE 与 MIGRATION_BACKUP_EVIDENCE/LEGACY_2_0_MIGRATION。compiled pin allowed_purposes
恰为 UTF-8 升序 ["LEGACY_90C_MIGRATION","PRE_R1_KEY_UPGRADE"]；子集、重复、换序、额外项均返回
OWNER_TRUST_CONFIGURATION_INVALID/30。

顺序保持 source_snapshot_at <= payload_write_completed_at <= receipt.created_at <= manifest_generated_at <
PREPARED.created_at <= now，零 skew。authority_epoch 仅 PINNED（非负 pin）或 UNINITIALIZED_VERIFIED（null）。
所有对象 closed、additionalProperties=false；缺/多字段、错误 null、重复键、错 enum/分支均 fail closed。

## C/§5-6. Artifact、wrapping 与 strict base64url

Manifest、logical/wrapped payload、creation receipt 用 bundle 中完整字段集并吸收 v0.3 C-01…05。P0 与 fallback
废止：storage_protection_profile=OWNER_APPROVED_WRAPPED_MEDIUM_V1；wrapping profile 为
OWNER_CNG_PROTECTED_PAYLOAD_V1/1.0；algorithm 为 RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1。
wrapped 的 12-byte nonce、384-byte wrapped DEK、16-byte tag 与 ciphertext 均 strict base64url；ciphertext
解码长度恰等于 positive logical_payload_byte_length，tag 不计入密文。padding、空白、+/、错尾位、截断、
追加、双重编码、空值或长度差均拒绝，验证失败为 BACKUP_VERIFICATION_FAILED/30、零成功 proof。AAD 与 protected
unwrap/decrypt 边界沿用 v0.2/v0.3；测试不调用真实 AES/GCM。

Manifest/receipt/lineage 均含 backup_lineage_id、rotation generation、previous fact 与 previous manifest SHA；
generation=1 时两 previous 同 null，>1 时同 nonnull。Manifest/receipt 含 min two copies、artifact_copy_pins、
copy_set_digest、retention policy/not-before、retire/destruction authority、owner recovery policy。Manifest 与
receipt 签名域分别为 adbflow.owner_trusted_backup.manifest.v1 与 adbflow.owner_trusted_backup.receipt.v1，
ASCII domain || 0x00 || canonical(record 去 signature)，source ECDSA DER。Proof 无 signature 字段。

## C/§7-8. Registry、custody、source root、compiled pin

Registry role 为 ISSUER|BACKUP_SOURCE|OWNER_ADMIN|WRAP_KEY，各有 closed schema。非 ISSUER 的 exact key id/SPKI/
algorithm/usage/profile/flags/custody pins 按 v0.4 §4.2 enum；ISSUER 无 key/custody 值。每 role 恰一 ACTIVE、
active_from<active_until；top-level admin id/SPKI 等于唯一 ACTIVE admin；ADMIN/SOURCE/WRAP 的 id 与 SPKI
pairwise distinct。anchor binding 域为 adbflow.trust.owner_pre_r1_issuer_anchor.v1、
owner_backup_source_anchor.v1、owner_admin_anchor.v1、owner_wrap_key.v1；registry source binding 与 admin
signature 域为 adbflow.trust.owner_backup_registry_source_binding.v1 与 owner_backup_registry.admin.v1。

Custody evidence 只映射 custody-evidence/<evidence_id>.json 与 custody-attestation/<evidence_id>.bin；
loader 核 exact len/SHA、closed envelope、role/profile/key/window，attestation 仅 opaque bytes 交真实 provider
verifier。Owner source root descriptor 是 closed signed record：read-only runtime、Owner ACL-only、independent
state root、min two copies；真实 ACL、reparse/ADS/root confinement 与 volume identity 仍 NOT_RUN。

Compiled pin core 含 registry pins、fixed config root/components、source root descriptor pins/token/relative
root、sorted allowed purposes、P1 wrapping、admin pins、sorted allowed source/wrap anchors、wrap SPKI、two+ sorted
allowed volume tokens、build_code_identity、deployment_binding_digest 与 recovery policy。pin_sha256 仅外部计算，
不写回 core；deployment digest 无自引用。Build input manifest 固定 generated pin module、完整 source inventory、
wheel basename/len/SHA、build identity/pin pins。

## C/§9-10. Copy pins、audit、authorization ledger

artifact_copy_pin 是 v0.4 closed shape：copy id/role/volume、copy 级四 role tokens、custody_audit_entry_ref_token、
payload len/SHA；数组按 copy_id UTF-8 升序、唯一、min two、恰一 PRIMARY、volume token 唯一。artifact_pins 是完整
闭对象：wrap profile/algorithm、wrap id/SPKI、copy pins/digest、custody audit token/pins、lineage token/pins、
admin id、registry signature DER SHA；禁止子集/null/durable_copies/裸 audit_entry_ref_token。Copy digest 域
adbflow.owner_backup.copy_set.v1。R3 新记录只用 authorization_evidence_record_byte_length，禁旧
authorization_evidence_byte_length；6dea 历史不改，machine diff 明确 rename/split。

Audit 固定 canonical ledger audit-ledger/<audit_entry_id>.json 与 copy 目录 audit-entry.json；三分支
BACKUP_CREATED/RETIREMENT_RECORDED/RECOVERY_RECORDED 互斥且各含仅其 fields/pins。previous ref/SHA 同 null 或
非null，sequence 连续+1，禁止 gap/分叉/循环/跨 root。签名域
adbflow.owner_trusted_backup.custody_audit_entry.v1。实际 append/fsync/dir flush/reopen 不执行。

Owner decision issued_at<expires_at，now 严格窗口。nonce SHA、fingerprint、decision token 用各自固定域；fingerprint
在两账本共用查重。Owner nonce ledger 路径 owner-authorization/nonces/<decision_nonce_sha256>.json，closed seq/
decision/token/actor/source/scope/admin/previous/signature；seq=1 previous 同 null，>1 连续且 raw SHA 匹配；域
adbflow.owner_backup.authorization_nonce_ledger_entry.v1。State use 路径
auth/authorization-decision-use/<token_sha256>.json，closed decision/record/journal/actor/root/installation/epoch/
admin/registry/used_at；仅 exact raw 幂等，其余 CONSUMPTION_CONFLICT/30；rollback/recovery 不释放。所有 r3
ECDSA signature 统一 T_SIG_DER_B64URL。

## C/§11. Proof、consumption 与 pre-r1 journal

Proof 是完整 closed protected issuer record：backup_purpose=PRE_R1_KEY_UPGRADE，含 auth evidence refs/decision
token、key/display pins、backup/receipt/payload pins、source/issuer/registry/pin/deployment pins、ceremony/cutoff/
window、artifact_pins、recovery policy；无 proof_signature/self SHA。Authorization evidence、proof、journal、
consumption 一律用新 auth length 名。

Trust consumption 的两 subject/operation/digest 分支一一对应；含 subject raw len/SHA、journal、actor/root/
installation、auth evidence/token、registry/anchors、epoch 与 rollback_releases_consumption=false。固定路径
auth/trust-consumption/<subject_id>.json，exclusive/append-only；rollback 不释放/删除。

Pre-r1 journal 11 phase：PREPARED_ACL_ENFORCED、PROOF_WRITE_PENDING、PROOF_VERIFIED、
CONSUMPTION_WRITE_PENDING、CONSUMPTION_AUTHORED、COMMITMENT_WRITE_PENDING、COMMITMENT_COMMITTED、
VERIFIER_VERIFIED、COMPLETED、ROLLBACK_REQUIRED、ROLLED_BACK；四 step：NONE、ROLLBACK_PLAN_PERSISTED、
ROLLBACK_VERIFIER_ABSENT_VERIFIED、ROLLBACK_FACTS_VERIFIED。old/new outputs 固定 AUTH_KEY、
AUTHORITY_VERIFIER、UPGRADE_PROOF、CONSUMPTION_LEDGER。planned/authored consumption、revision-1 null、后续
revision+1/previous pins、terminal 不重开、早于 authored consumption 不得 rollback 均由 schema/validator/oracle
检查。journal_revision_ref 的 current raw SHA 只由外部 revision pin 核对，不把记录内引用当自证。

## C/§12. Migration evidence 与 legacy 6dea

migration_backup_evidence 保留 frozen 32 字段角色：三个身份常量更新为 r3；旧 authorization_evidence_sha256
拆为 auth raw sha256 与 authorization_evidence_record_byte_length，上游 decision token 独立；其余同名同角色。
R3 另 required backup format/purpose/source key、receipt/payload/storage/wrap pins、signature verified 结果、
compiled/deployment pins、cutoff/snapshot/ceremony、audit refs/pins、artifact_pins、recovery policy、lineage
previous pins。R3 禁旧 auth alias，旧记录字节不改。

legacy-6dea-diff.json 从 frozen git object 重算：32 evidence fields、13 phases、11 rollback steps、6 roles、24 raw
roles。Migration 正常 11 forward phases，加 ROLLBACK_REQUIRED/ROLLED_BACK；rollback 必须 exactly authored
consumption、永不释放、ACTIVE_SWITCHED terminal 不重开；armed write_dispatched=false；dispatched 保留 true/
updated_at=source created_at/observed_transition=false/verified=null/scope NONE 且不回 armed。6 roles 与 24 raw
roles 原样冻结，不合并/改名。

## C/§13. Lineage、retirement、offline recovery

Lineage 路径 lineage/<lineage_id>/<generation>-<fact_id>.json，closed signed entry pin manifest/receipt/copy_set/
admin。Writer 独占枚举同 lineage 并逐条验 pins，权威 max 连续 1..max，previous fact/manifest 无缺口；next=max+1，
首次 gen=1/null。旧 fact/entry/copy 不原地改删；proof 仅用最大未 retired fact，不接管旧 proof/consumption。

Retirement 固定 records/retirements/<id>.json 与 r3retire。RETIRE_FACT 仅
CONFIRM_OWNER_OFFLINE_BACKUP_RETIREMENT、copy_id=null；DESTROY_COPY 仅
CONFIRM_OWNER_OFFLINE_BACKUP_DESTRUCTION、copy_id 属于 fact、已可信 retired 或同 ceremony retire 且过 retention。
签名域 adbflow.owner_backup.retirement_record.v1；record 外部 pins 由后续 audit 绑定，无自哈希。

Recovery 新增 new lineage/generation、nonce SHA；claim 路径 recovery-nonces/<recovery_nonce_sha>.json，closed
recovery/prior/new fact、lineage/generation、fingerprint/admin/signature，域
adbflow.owner_backup.recovery_nonce_ledger_entry.v1。先跨 ledger fingerprint 查重，再 exclusive claim+flush/
reopen，再签 recovery（域 adbflow.owner_backup.recovery_record.v1），再 RECOVERY_RECORDED audit。同 nonce 仅
exact record 幂等，其余 CONSUMPTION_CONFLICT/30。新 lineage gen=1/null；旧 lineage max+1/previous prior；旧
fact/proof/consumption 不覆盖不释放。

## C/§14-16. Protected results、机器交付与 review enclosure

Protected result 不套 public envelope；closed reason/exit：OK→0/COMPLETED、ROLLBACK_OK→0/ROLLED_BACK、
IDEMPOTENT_OK→0/IDEMPOTENT_TERMINAL；INVALID_REQUEST→40/NOT_RUN；MODE_NOT_ALLOWED、BACKUP_SOURCE_NOT_FOUND、
BACKUP_SOURCE_AMBIGUOUS、BACKUP_VERIFICATION_FAILED、OWNER_TRUST_CONFIGURATION_INVALID、
STATE_INTEGRITY_FAILURE、CONSUMPTION_CONFLICT、ROLLBACK_NOT_ALLOWED、RECOVERY_REQUIRED、INTERNAL_ERROR 均→
30/FAIL。verified 为 boolean|null；schema 逐 reason 绑定 exit/state，validator/oracle 检查 write_dispatched、
observed_transition、scope 与 terminal。实际 failure injection/OS 行为 NOT_RUN。

Schema bundle 为 JSON Schema 2020-12、57 definitions、所有 object closed。crosswalk.json 给出 45 IDs、8 gaps、
5 GAP-09 obligations 到 schema/rule/vector/clause。GAP-09 机器交付物已在本候选存在并待独立复核；不是 QA
签收/freeze。Tests/validator/oracle 全 stdlib，只使用 synthetic UUID/SID/hash/DER。Synthetic signature 由 HMAC
生成合法 DER，只验证 domain/encoding parity。真实 CNG/TPM/RSA-OAEP/AES-GCM/SPKI possession/ACL/fsync/reparse/
volume/provider custody/recovery/durability/runtime/A74 均 NOT_RUN。Key compromise/rotation/account change 仅走
新 registry generation/pin/build 与 Owner ceremony；旧 pin+新 registry 或新 pin+旧 registry 拒绝。

v0.4.2 exact bytes：四个新目录使用 .gitattributes -text；九份输入与全部候选文本的 Git blob/默认 autocrlf checkout bytes 必须等于 envelope pins，A-01 的 LF 转换副本只属于 superseded v0.4.0 历史。`n`nManifest 记录 base、machine-subject commit/tree、artifact path/bytes/SHA、命令/exact rc、not-run、crosswalk、
限制。Git commit 不能包含自身 SHA，故用可重算 enclosure：machine-subject commit 包含候选文件，随后
manifest/evidence commit 只登记 subject；最终 exact tip/tree 与 manifest bytes/SHA 写入仓库外 review envelope，
供 coordinator/QA 重算。最终工作树必须 clean；不创建权威 tag。若复核发现歧义，回新候选 commit，不改 6dea。
