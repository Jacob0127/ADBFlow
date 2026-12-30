# AdbFlow R3 / A-KEY-011 Owner-only Trusted Backup 受控契约候选 v0.4.5

候选 ID：**ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5**
日期：2026-12-31（Asia/Shanghai）
状态：**DRAFT_FOR_QA_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**

## C/§1. 身份、输入与效力边界

本文件把 v0.4 corrected revision 2 技术文本转成机器可复核的受控候选。冻结基线是 commit
6dea75f225b86252130b02be914828727a85187a、tree 51632f327fa57d524b8c77ea8644e310954906c1、corrected tag
adbflow-v2.2-r2-authoritative-freeze-corrected，tag object 35c0b5b3387232746beeb76cb205cac3ca1d7cda。
候选由 Architecture HOLD 后的连续 v0.4.1/v0.4.2/v0.4.3/v0.4.4/v0.4.5 修复提交从该 base 的独立分支 contract/adbflow-r3-akey011-trusted-backup-v04 写出；不改冻结 schema/validator、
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
ECDSA/CNG/TPM/RSA/AES/ACL/durability/介质。v0.4.2 的 H-02/H-03 中间缺口由本版本的完整 synth corpus、
25 类 record matrix、独立 oracle branches、rule-call trace 和 mandatory families 取代；历史候选及 QA 输入不改。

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

Proof 是完整 closed protected issuer record，validator 的 validate_proof_v043 独立检查 pre-r1 purpose、时间窗、
auth evidence raw ref/len/SHA/token、issuer/actor/root、source/issuer/registry/admin/wrap anchors、backup/receipt/
payload pins、ceremony、journal、manifest raw 和合成源签名链。proof 本身无签名/self SHA；oracle 的
oracle_proof_v043 用独立分支重算相同绑定。有效 proof vector 使用完整 synthetic receipt、backup audit、manifest、
lineage、artifact pins 和 authorization chain，不用标签占位。

Trust consumption 的 validator 与 oracle 都先要求 subject raw 为 canonical V1，再按 subject_kind 选择完整分支：
PRE_R1_KEY_UPGRADE_PROOF/R1_KEY_COMMITMENT_UPGRADE/EXACT_PRE_R1_PROOF_JSON_V1_BYTES_SHA256，或
MIGRATION_BACKUP_EVIDENCE/LEGACY_2_0_MIGRATION/EXACT_BACKUP_EVIDENCE_JSON_V1_BYTES_SHA256。分支检查 subject 完整
schema 与语义、内部 proof_id/evidence_id 等于 subject_id、raw length/SHA、issuer/actor/root/installation、
qa_harness_ref=null、authorization raw/token、backup/artifact pins/lineage raw、journal identity、registry anchors
与 epoch；仅标签或错误 subject raw 在 validator 和 oracle 都拒绝。固定路径
auth/trust-consumption/<subject_id>.json 为 exclusive/append-only，rollback 不释放/删除；EXACT existing raw
幂等，其余冲突 CONSUMPTION_CONFLICT。

Pre-r1 journal 的 11 phase 为 PREPARED_ACL_ENFORCED、PROOF_WRITE_PENDING、PROOF_VERIFIED、
CONSUMPTION_WRITE_PENDING、CONSUMPTION_AUTHORED、COMMITMENT_WRITE_PENDING、COMMITMENT_COMMITTED、
VERIFIER_VERIFIED、COMPLETED、ROLLBACK_REQUIRED、ROLLED_BACK；四个 rollback step 为 NONE、
ROLLBACK_PLAN_PERSISTED、ROLLBACK_VERIFIER_ABSENT_VERIFIED、ROLLBACK_FACTS_VERIFIED。old/new outputs 固定
AUTH_KEY/AUTHORITY_VERIFIER/UPGRADE_PROOF/CONSUMPTION_LEDGER。validate_journal_v043 与 oracle_journal_v043
逐 revision 检查 previous raw/length/SHA/id、created/updated 时间、planned/authored consumption、observed
outputs、verifier 可见性及 rollback lock：只有 consumption 已 authored 且 verifier 尚未可见才可进入 rollback，
随后必须依序经过 plan、verifier-absent verification、facts-verified terminal；COMPLETED/ROLLED_BACK 不重开。
journal_revision_ref 的 current raw SHA 仍由外部 revision pin 核对，不把记录内引用当自证。

## C/§12. Migration evidence 与 legacy 6dea

migration_backup_evidence 保留 frozen 32 字段角色：三个身份常量更新为 r3；旧 authorization_evidence_sha256
拆为 auth raw sha256 与 authorization_evidence_record_byte_length，上游 decision token 独立。R3 required
backup format/purpose/source key、receipt/payload/storage/wrap pins、signature verified 结果、compiled/deployment
pins、cutoff/snapshot/ceremony、audit refs/pins、artifact_pins、recovery policy 和 lineage previous pins。
validate_migration_evidence_v043 / oracle_migration_v043 检查完整 schema、issuer/actor/root、auth raw、registry、
source/issuer/wrap/admin、receipt raw、artifact/audit pins、backup audit、lineage generation、journal binding
及 source_signature_verified=true；旧 auth alias 禁区不改，历史 6dea 记录字节不改。

legacy-6dea-diff.json 与只读 regression 仍从 frozen git object 计算 32 evidence fields、13 phases、11 rollback
steps、6 roles、24 raw roles。Migration 正常 11 forward phases，加 ROLLBACK_REQUIRED/ROLLED_BACK；rollback 必须
exactly authored consumption、永不释放、ACTIVE_SWITCHED terminal 不重开。armed/dispatched 约束与 6/24 role 集
不改。MIGRATION family 另以完整 synthetic receipt/manifest/audit/artifact pins/migration evidence 验证正反分支。

## C/§13. Lineage、retirement、offline recovery

Lineage closed signed entry pin manifest/receipt/copy_set/admin。validate_lineage_entry_v043 与
oracle_lineage_v043 检查 synthetic owner-admin domain、admin context、time、manifest raw/SHA、previous generation
与 fact/manifest link，并要求 prior_lineage_entries 为同 lineage 的 canonical、连续、签名有效的 1..max 权威前缀；
gen=1 要求空前缀/空 previous，后续 generation=max+1 且不得重用 fact/manifest。旧 fact/entry/copy 不原地改删。

Retirement 的 validator/oracle 检查 signed owner-admin domain、RETIRE_FACT/DESTROY_COPY confirmation/action、
retention 与 now、retirement_id、owner admin、fact copy membership、prior retire flag，并由 context raw_by_ref
核 exact retirement raw，由 audit_raw_by_ref 核 RETIREMENT_RECORDED audit 的 ref/byte_length/SHA/id；无自哈希。
真实 retention/删除仍 NOT_RUN。

Recovery 的 claim 与 recovery record 成对验证 claim/record signature domains、recovery_id、prior/new fact、
new lineage/generation、nonce SHA/fingerprint、admin、时间顺序与 cross-ledger fingerprint。prior_lineage_entries
必须为同 new lineage 的 authoritative 1..max：已有 lineage 时 generation=max+1 且 prior fact=tail fact；新
lineage 时 generation=1。RECOVERY_RECORDED audit raw 必须由 r3recovery:<id> 精确 pin recovery record
byte_length/SHA，且 audit 签名/previous 衔接有效；existing claim 仅 exact raw 幂等，其余
CONSUMPTION_CONFLICT。新 lineage/旧 lineage 的合法完整 synthetic pairs 均有 ACCEPT 和 SPECIFIC REJECT vectors。

## C/§14-16. Protected results、机器交付与 review enclosure

Protected result 不套 public envelope；closed reason/exit：OK→0/COMPLETED、ROLLBACK_OK→0/ROLLED_BACK、
IDEMPOTENT_OK→0/IDEMPOTENT_TERMINAL；INVALID_REQUEST→40/NOT_RUN；MODE_NOT_ALLOWED、BACKUP_SOURCE_NOT_FOUND、
BACKUP_SOURCE_AMBIGUOUS、BACKUP_VERIFICATION_FAILED、OWNER_TRUST_CONFIGURATION_INVALID、
STATE_INTEGRITY_FAILURE、CONSUMPTION_CONFLICT、ROLLBACK_NOT_ALLOWED、RECOVERY_REQUIRED、INTERNAL_ERROR 均→
30/FAIL。schema 逐 reason 绑定 exit/state；validator/oracle 检查 verified/scope/write_dispatched/
observed_transition/recovery/idempotence tuple。实际 failure injection/OS 行为 NOT_RUN。

Schema bundle r3-akey011-v0.4.5.schema.json 为 JSON Schema 2020-12，保持 57 definitions、25 个 CLI supported
record types 和 closed objects。SUPPORTED_RECORD_TYPES 与 bundle oneOf 必须精确相等；每个 type 均有 validator
branch、独立 oracle branch、CLI full-suite record invocation、至少一条 ACCEPT 和至少一条 REJECT。当前
vectors-v0.4.5.json 为 362 条可执行 vectors（50 ACCEPT / 312 REJECT，1373 条 declared assertions）；record
matrix 为 25/25。Mandatory family 计数（ACCEPT/REJECT）为 LINEAGE 2/5、JOURNAL 12/11、RETIREMENT 2/6、
RECOVERY 4/14、DECISION 1/3、PROOF 1/7、MANIFEST 1/6、RECEIPT 1/7、MIGRATION 1/6、
TRUST_CONSUMPTION 2/13、STATE_USE 2/6。每条 vector 保存 named deterministic fixture、exact ordered mutation、
expected outcome/reason 与 assertions；runner 实际记录被调用 rule symbols，primitive 只计一次。self-test 分别
篡改 input/mutation、expected 和 assertion，三者必须使执行失败。

crosswalk-v0.4.5.json 给出 45 IDs、8 v0.3 gaps、5 GAP-09 obligations；每条 mapping 只引用对应 family 的真实
vector IDs，rule_symbols 必须是该批 vectors 的 actual call trace 中出现的 validator/oracle symbol。resolver 对
dangling、wrong-family、未实际调用 symbol、非 passing vector 或缺少 ACCEPT/REJECT fail closed。coverage gate
另检查 25-type matrix、mandatory families、assertions、family counts 与 rule-symbol index；缺失即 full-suite
非零。架构/QA 独立 review 仍 pending，本候选不自我签收。

v0.4.5 修复 QA-V044-HOLD-01/02/03。所有消费 custody-audit raw 的 validator/oracle 路径先调用
parse_canonical_audit_raw：artifact_pins、creation receipt、manifest、proof、journal、migration、retirement、
recovery record、recovery claim 共 9 个 record types。该 helper 核对 raw 解析对象和 exact canonical V1
re-encode equality（同时保留 length/SHA、签名、chain、owner、copy/manifest 不变量），直接 parse_json(audit_raw)
旁路计数必须为 0。新增 9 条缩进非 canonical audit raw REJECT vectors，实际调用 validator/oracle helper；
coverage gate 输出消费矩阵和 vector IDs，漏一项即 full-suite 失败。Manifest accounting 另区分 machine-subject
blob pins 与 evidence-phase final-tip blob pins；报告/manifest/builder 不作为 subject artifact 冒充，最终 manifest
自身 pin 只存外部 envelope。

QA-V044-HOLD-01 的独立 oracle gate 为 oracle_closed_gate_v045：它在每个语义 branch 前用
oracle_closed_v045.py 的静态 closed shape 与独立 evaluator 递归核对 required/additionalProperties=false，
并递归拒绝 authorization_evidence_byte_length、authorization_evidence_sha256、durable_copies 与三个 C-05
禁键。对全部 25 record types 各做 7 种顶层非法键，再加 10 个 nested-object probes，共 185 条 REJECT
vectors；validator 均 SCHEMA_INVALID、oracle 均 False，且 trace 实际包含 gate symbol。45 条合法 object
ACCEPT controls 继续通过同一 gate；其余五条 ACCEPT 是 canonical primitive checks。

QA-V044-HOLD-02 的 crosswalk-v0.4.5.json 含 45 resolutions、8 gaps、5 obligations；53/53 行均有当前
v0.4.5 schema 的 exact schema_paths/schema_pointers（208 个 pointer occurrence，全部解析到相关定义），并
绑定 schema bytes/SHA、v0.4 matrix、Owner manifest input 和 legacy-6dea-diff-v0.4.5.json。全部 362 条
vectors 均被 clause/gap refs 或明确 supplemental family 分类，silent unreferenced=0。Legacy artifact 重算
frozen 32/13/11/6/24 并同时进入 manifest 与 envelope pins。

QA-V044-HOLD-03 对全部 v0.4.5 authored/modified candidate files 强制 UTF-8 LF、无行尾空白；根目录
.gitattributes 仅对九个不可改原 inputs 和十二个 superseded audit blob 声明 exact whitespace governance
exceptions，这些文件相对 v0.4.4 不变且 SHA-256 原 pin 不变。git diff --check 6dea..tip rc=0，
git diff --check v0.4.4..tip rc=0；默认 core.autocrlf=true clean detached checkout 对全部 candidate paths
和九输入重算 0 mismatch。

Tests/validator/oracle/corpus 全 stdlib，仅使用 synthetic UUID/SID/hash/DER/HMAC-generated DER。它们只证明
schema/结构/规则 parity，真实 ECDSA/CNG/TPM/RSA-OAEP/AES-GCM/SPKI possession/ACL/fsync/reparse/ADS/volume/
provider custody/recovery/durability/runtime/A74 全部 NOT_RUN。v0.4.5 四个目录保留 .gitattributes -text；clean
detached checkout 强制 core.autocrlf=true 后，逐 blob 重算九份 v0.4 原输入和该 commit 全部 tracked candidate
artifacts，必须 byte-for-byte equal、mismatch=0、status clean。历史 A-01 LF 副本和 v0.4.1/v0.4.2 报告不改。

candidate-manifest-v0.4.5.json 记录 base、subject commit/tree、artifact path/bytes/SHA、命令/exact rc/counts、
not-run、crosswalk 与 authority=false。Git commit 不能包含自身 SHA；subject commit 包含实现和候选文件，
evidence commit 只登记 subject/evidence/report/manifest，最终 exact tip/tree 与 manifest bytes/SHA 写入仓库外
review envelope，供 coordinator/Architecture/QA 从 clean checkout 重算。最终工作树必须 clean；不创建 tag，不声明
freeze/norm/READY，不运行 runtime/A74；若独立复核拒绝，则追加新候选 commit，不改 6dea 或历史证据。
