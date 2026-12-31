# Future Runtime QA Acceptance Plan — frozen R3 A-KEY-011 v0.4.5

日期：2026-12-31。状态：**QA ACCEPTANCE PREPARATION ONLY — NO NEW RUNTIME CANDIDATE REVIEWED, NO RUNTIME EXECUTED**。本计划用于未来新的 exact runtime candidate 到达后的独立 QA 审核，不实现 runtime、不提前假定任何 runtime ABI、不授权 READY/A74/B/C/product/release。

## 1. 权威冻结输入与授权边界

- 唯一合同规范 authority 是 remote-verified annotated non-GPG tag refs/tags/adbflow-r3-akey011-trusted-backup-v0.4.5-freeze，tag object 100b73967ab5a314470a9ce12e88aebf1429a7fc，peeled commit 5e8e600751b9527c91468784413c7d381b7cc15c / tree f2d38598fa860d696a292bd76b82c4904e08a24e；candidate ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5。
- Frozen norm evidence pins：manifest 98,347 / 61323d31c5079740309fe888c0fac1827a44f15628579140003e0c8db48a7f34；schema 158,213 / 4baec5fecb6e12c278d871ed7ba2e75aa5845216472ffa002b589f44de2c7ff0；contract 22,082 / dd7782452b615910ea986a1e1ae0a3d42531a0cbcdd2dce76a2d9f7edfedc31b；external envelope 44,889 / 349f959b6975e101b90e2a5caa0e29aa3d224887fb9be9936bbdc36b11438724；Architecture review 16,485 / d17a0451029be04c373b9ea69c5f521adef847b43774afb9f63a479ebd5b903d；governance decision 6,149 / f2fe4f298f226ff7ce54cce9bd47ab3de4db2a6df59c9a17ca1d377dc511dd4e；freeze certificate 5,496 / 3fdec65f8d5b020525c1916a81b70dfc28fb1e5b91cc742ad7821247638cae93；QA report 16,277 / e1fac839628689c9d24c9b7672f0815ec4e619c9f9f441cc9c0c03a1e6ec7dca；QA audit 188,919 / f901d3eed3ff1deb9b0cdeb25a79e3ef8bb138dca7b4c044971d7e9d5aec1be0。
- Owner Item282 e2943 授权由 Runtime Implementation Directive 记录。Directive 实际值 **10,081 bytes / SHA-256 ad01150c2831b56ae38adb3383c3e4d3089a8d7c605a8f9945cf0c634717657c**；允许范围仅为按冻结规范实现 production 代码与本地 synthetic tests，不允许真实 key/backup/Owner 资源、production enroll、READY、A74/B/C/seams、真实 OS/crypto/durability、产品或设备执行。
- **合同规范冻结不代表 runtime exact candidate 已存在或通过**。截至本计划发布，没有新的 exact runtime candidate commit/tree/wheel/archive/manifest 可供审核；QA exact review、Stage1 gate、Stage3、READY、A74、真实 CNG/TPM/RSA/AES/ACL/durability/物理卷、Owner 仪式、产品/发布/认证/API37/device 状态均保持 NOT_RUN/UNVERIFIED。

## 2. Future new-runtime candidate identity and artifact gate

新 candidate 到达后，QA 先以 exact Git object/隔离 clone 验证，不信任可变 worktree 或 worker 自报：

1. 独立计算 branch/tip/tree/parents、worktree clean、freeze v0.4.5 norm object unchanged、base 6dea 与旧 tags 未移动、candidate diff scope/ancestry；冻结 R3 tag/commit/tree/manifest/schema/contract bytes 不得变化。
2. 重算 new runtime exact candidate commit/tree；manifest bytes/SHA/schema validation；wheel bytes/SHA/member inventory；raw/prefixed tar/Git ZIP 以 core.autocrlf=false 重建并逐字节对账；member hashes/TSV、CRC/PAX/LF、Git blob、safe unpack、完整 import closure 与 package inventory。
3. 验证 production wheel/import closure 无 TEST_ONLY fake provider、synthetic signer、fixture pin、fixture_qa_material、runtime-tests/qa/helper child、recovery_child、lock_child、测试入口、环境/CLI/config/caller override 或 mutable root/global；测试替身只能在独立 test closure。
4. 审核 implementation conformance map：冻结 25 record types、rules、protected entries 与 production module/function/result/error、provider/OS boundary 和 test/vector IDs 双向可追溯；不能只交实现者自定义的新 schema。
5. 验证 zero-arg 编译部署入口：只能从 adbflow/_compiled_owner_backup_pin.py 与固定 compiled deployment/config root 读取；无 caller deployment/transport/root pin、无 monkeypatch/fallback-to-synthetic；资源/平台不支持时 fail closed。
6. 只在新 exact candidate 与所有 gate inputs 上运行修复版 QA preflight_v2（contained output path、atomic publish、无 staging residue）；Stage1 gate 的 ABI/injection/local-exclusion 必须由 QA 真正独立审核，不把 worker local evidence 或本 synthetic selftest 当作 PASS。

## 3. Frozen behavior surface and independent synthetic verification

QA-owned oracle/vectors 不 import runtime/candidate：qa/m7_v21/r3_v045_runtime_acceptance_oracle.py 与 r3_v045_runtime_acceptance_selftest.py。Frozen schema/legacy 资料仅以只读 exact Git bytes/hash 校验，不调用 candidate oracle 自证。未来 runtime 必须由 frozen validator/oracle 与 QA independent oracle 同时验证，至少覆盖：

- **Purposes/P1**：allowed_purposes 仅 LEGACY_90C_MIGRATION、PRE_R1_KEY_UPGRADE 的 exact UTF-8 升序，子集/重复/换序/旧 alias 拒绝；OWNER_APPROVED_WRAPPED_MEDIUM_V1、OWNER_CNG_PROTECTED_PAYLOAD_V1 v1.0、RSA_OAEP_SHA256_WRAP_32BYTE_DEK_THEN_AES_256_GCM_PAYLOAD_V1、OWNER_WRAPPED_BACKUP_PAYLOAD_V1、AAD/nonce/wrapped-DEK/ciphertext/tag/logical byte/hash shape 精确，P0/降级/synthetic provider fallback 拒绝。这里只做 synthetic shape parity，不实现真实 RSA/AES/CNG。
- **Registry/custody**：ISSUER/BACKUP_SOURCE/OWNER_ADMIN/WRAP_KEY 角色/字段/存储 locator 精确；ISSUER key-specific null；custody evidence/attestation 只 public-only fields；private key export/readable 拒绝；真实 provider/custody 资源 NOT_RUN。
- **Compiled pin/build**：build_code_identity、generated pin 路径、pin_core/wheel/source tree pins、external build input hash、no self-hash；生成模块只能 adbflow/_compiled_owner_backup_pin.py，build manifest/wheel/RECORD 排除规则按合同固定。
- **Pins/aliases/C-05**：artifact_copy_pin/artifact_pins 闭集；旧 authorization_evidence_byte_length 与遗留 authorization_evidence_sha256 不得回到新记录；C-05 automatic_recovery、old_proof_reconstruction、consumption_release_on_recovery 永不作为 JSON 控制键；generic extra/unknown/nested alias 全部 fail closed。
- **Owner authorization/DER**：Owner decision schema/签名域/token/nonce/state-use ledger；exclusive path、sequence/previous raw/SHA/path、跨 journal replay、epoch branch 与 DER canonical/domain negative；synthetic HMAC-to-DER shape 只验证规则，不证明 ECDSA/CNG/TPM。
- **Protected business boundary**：protected request/result ABI 只接收合同业务输入；caller raw K、路径、actor/anchor、registry/deployment/compiled pin、callback、override、synthetic provider 输入必须拒绝；internal primitives 不出口；public/log/result 不泄漏 raw K/path/canonical commitment/installation binding。
- **Pre-r1 journal/consumption**：11 phases、4 rollback steps、4 raw roles（AUTH_KEY/AUTHORITY_VERIFIER/UPGRADE_PROOF/CONSUMPTION_LEDGER）；consumption authored 必须发生在 verifier 可见前；authored consumption exclusive/append-only，rollback 不释放/删除；只有 consumption authored 且 verifier 尚未可见才允许 rollback；COMPLETED/ROLLED_BACK terminal 禁 rollback，failure closed without repair。
- **Shared migration**：LEGACY_90C_MIGRATION 的 P1 wrapped payload/registry/pin/root/policy/consent/evidence/consumption 校验；current migration_backup_evidence 70 required 中 frozen 32-field 角色保留 31 同名、旧 authorization_evidence_sha256 拆为 record byte length/hash；13 phases、11 rollback steps、6 roles、24 raw roles 与 frozen 6dea 的机器 diff/crosswalk 不改变；historical records 不重写。
- **Lineage/retirement/recovery**：lineage rotation generation/previous fact/manifest 连续且 authoritative max；retirement action→confirmation/signature domain/retention；recovery nonce fingerprint/claim ledger/replay 与 audit pins；runtime 不自动 recovery/retire/destroy/release consumption。
- **Protected observation/result**：若暴露 observation，必须保持 frozen reason/exit/result_state/verified/scope/dispatch/observed/recovery/idempotent/tuple allowlist；不得借此新增写路径/未冻结 seam。

## 4. Future evidence schema and labels

- QA-only schema qa/m7_v21/r3_v045_runtime_acceptance.schema.json；template qa/m7_v21/r3_v045_runtime_acceptance.template.json；validator qa/m7_v21/r3_v045_runtime_acceptance_schema.py。Schema 为 2020-12、闭集对象，要求 exact frozen norm/directive pins、new runtime commit/tree/manifest/wheel/archives/preflight/conformance-map pins、TEST_ONLY scope/label、vector/matrix/oracle counts、ABI/no-injection/no-test-helper checks、real-resource NOT_RUN checks、pending signoff 与 false product/runtime/A74 claims。
- 任何 evidence 必须标 LOCAL_EVIDENCE_ONLY / TEST_ONLY_SYNTHETIC_LOCAL_ONLY，并明确 oracle_independent_of_runtime=true、candidate_oracle_not_only_self_proof=true；schema/validator 拒绝 template 冒充 evidence、遗漏 norm/runtime identity、缺失 scope、真实 CNG/RSA/AES/ACL/durability/Owner ceremony/runtime/A74 PASS、未测计 PASS、全 93 或产品 PASS、signoff/freeze authority 扩展。
- 真实 ECDSA/CNG/TPM/provider custody、RSA-OAEP/AES-GCM、Windows ACL/reparse/ADS、durability/fsync/物理卷、Owner 离线仪式、production enroll、runtime/A74/B/C/seams 永远不能在 synthetic evidence 中标 PASS，只能 NOT_RUN_UNVERIFIED 或未来另行授权后的独立真实资源证据处理。

## 5. Future commands template（当前不针对不存在的 runtime 执行）

1. 冻结规范/对象只读复核：git cat-file -t 100b73967ab5a314470a9ce12e88aebf1429a7fc；git rev-parse refs/tags/adbflow-r3-akey011-trusted-backup-v0.4.5-freeze^{}；git show 5e8e6007:docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json 后核 bytes/SHA 158,213 / 4baec5fe…c7ff0。
2. 新 runtime exact candidate：在 clean isolated clone 执行 git status --porcelain、git rev-parse HEAD/HEAD^{tree}、git diff --check、wheel/archive/core.autocrlf=false rebuild、member TSV/import-closure；任何固定 norm/frozen candidate 路径变化直接 HOLD。
3. QA manifest/gate：python -B -m qa.m7_v21.runtime_candidate_delivery 的 validate_manifest 与 item249_gate.preflight_v2；output_path/output_root 必须位于 QA evidence 且 contained/disjoint/atomic，无 staging residue；Stage1 不可替 ABI/injection/local-exclusion 自动 PASS。
4. QA-only oracle selftest：python -B -m qa.m7_v21.r3_v045_runtime_acceptance_selftest --output docs/qa/m7-v21/evidence/item283-r3-v045-runtime-acceptance-selftest.json。未来 exact runtime 到达后复用同一 oracle 对 synthetic record/ABI evidence 做独立 QA 侧验证，同时运行 frozen validator/oracle 25-type/362+ corpus。
5. Future evidence validation：python -B -c 通过 qa.m7_v21.r3_v045_runtime_acceptance_schema.validate_acceptance_evidence(record, require_submission=True) 审核；模板须 template_not_evidence=true，不能作为证据提交。
6. Runtime worker 自报 focused/local tests 仅 CANDIDATE_LOCAL_EVIDENCE_ONLY；QA 不采信其计数/结论为 QA PASS，需独立看 exact commands/rc/counts、源码/可执行证据、negative/failure-closed paths。

## 6. New runtime worker deliverables and hooks

- 独立分支/worktree 的 new exact commit/tree + clean checkout；artifacts/manifest/wheel/three archives/member hashes/import closure；pinned frozen norm evidence；精确 diff 与 legacy 6dea/old candidate 边界。
- Frozen 25 record conformance map 到 production modules/functions/exits/errors/result tuples；protected entries 与 public surface；zero-arg compiled deployment/pin/loader；provider/OS adapter/fail-closed 说明。
- 本地 TEST_ONLY synthetic evidence：frozen validator/oracle/vectors + runtime focused writer/verifier/proof/journal/consumption/recovery/migration/loader tests + tamper/negatives，逐条 command/rc/counts/scope，明确 LOCAL_EVIDENCE_ONLY；任何 real-resource 测试单列 NOT_RUN。
- 未来 gate hooks：exact manifest validator -> Stage1 QA static ABI/injection/local-exclusion review -> Architecture/QA exact review ->（若后获授权）Stage3 real-resource 验证/actor enrollment；synthetic green 绝不升级 READY/A74/product。

## 7. Current counts and non-claims

Owner Item256 仍不提供 QA actor/key/registry 资源；A74 NOT_RUN/UNVERIFIED（0 executed / 0 PASS / 74 NOT_RUN / 0 BLOCKED），B14 deferred/NOT_RUN 无 seams，C5 未测/BLOCKED，共19未测；总93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED。R3 v0.4.5 norm 已冻结，仅授权 production implementation + local synthetic tests；runtime/READY/A74/B/C/真实 OS/crypto/custody/durability/物理卷/Owner 仪式/产品/release/认证/API37/device 均未授权或未验证。本轮不运行 runtime/A74、不修改 candidate/旧 QA evidence/certificate/report、不创建 tag/freeze、不 push。
