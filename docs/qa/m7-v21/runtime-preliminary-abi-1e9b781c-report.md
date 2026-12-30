# Item279 — Stage5l runtime 1e9b781c 第八轮只读 preliminary 报告

日期：2026-12-31。审计对象：exact Stage5l runtime commit 1e9b781c1c7546c81efa387856946a51054d7d3f / tree ffb312f17a2b1a5225e13a24f06fac10b60febc5，sole parent 369634a83081755de8dfb0dc54f77ce79495a587，branch Xiaowei/adbflow-v22-r2-runtime-6dea。固定阶段状态为 **PRELIMINARY_ABI_ONLY / NOT_READY**，adapter **NOT_BOUND**，actor **NOT_ENROLLED_STAGE1_PRELIMINARY**，A74 **NOT_RUN/UNVERIFIED（0 执行 / 0 PASS / 74 NOT_RUN / 0 BLOCKED）**。

**QA 静态结论：OBS-01 保持 CLOSED_STATIC_STRUCTURAL；OBS-02 A–F 全部 CLOSED（静态规则/ABI/gate）；residual IDs=[]。** 该结论不是 QA independent signoff、freeze、norm、READY_BOUND、runtime、A74、产品、release、认证、API37 或 device PASS。Stage1 gate 的 ABI signature、production injection/no B-C entry、local-evidence/test-only exclusion 三项仍为 NOT_RUN。

## 1. 权威规范、Exact Git 与范围

- 四份权威规范独立 bytes/SHA 全部匹配：ruling 8,104 / 3ceee037…e767；clarification1 7,500 / dfa295f8…72ec；clarification2 5,530 / f58115c4…5270；clarification3 3,546 / fe77bd2e936ffda21376aa75fdf76144cc1633261bd47becdc1291800cfe610c。
- 在 git clone --no-local --no-checkout 后 exact checkout 的 isolated clone 上，commit/tree/parent/branch/clean 全匹配。freeze 6dea75f225b86252130b02be914828727a85187a 是祖先，369634a8… 是直接父，旧 cfc cfc731c98b16d58d6773869c263410ffb7d8bf30 不是祖先。
- 相对 freeze：52 files changed / +24,666 / -485；相对 Stage5k parent：18 files / +698 / -90。两次 git diff --check 均 rc=0。55/55 frozen protected blobs/modes 相等；protected stable ABI 仅 3 项，internal-only IDs 不在公开 protected surface。

## 2. Manifest、三归档、member/wheel/import closure

- Stage1 manifest 实测 **122,080 bytes / SHA-256 d1f15f1ffcb6e200a9f659723ab0098c7d629c0739542c0e98bc6d5a44c3591e**，validate_manifest errors=[]。Stage1 report 11,779 / 19a76560…076c；handoff 5,646 / 63a03d69…99c3；B/D/F closure table 4,532 / d7df5c6a…1bb7f。
- 以 -c core.autocrlf=false git archive 独立重建三归档，均与交付/枚举 bytes/SHA 完全相同：raw 4,587,520 / 20ead3637be269c3f0c994b14ce2c71c720fe53f8909b425873776171ac28260；prefixed 4,587,520 / b7d183a88873cc6e3dc702878f2a24317e7a7bb106bca01e0747dff56b5d1120；Git ZIP 957,043 / ea7c867310d627813d33cf11a557d4f929d16607a6d5e93873b7ac832192e720。
- 三归档均为 **115 regular files**；安全路径/重复/特殊成员检查无 bad member；PAX headers 与重建字节一致，无 CR；ZIP CRC testzip=null、无加密。member-hashes.tsv 32,655 / 4c93d026c0e346e95339b843ca00fce99fa7dc51a7e9af937716ce1a54cb2781，115 行唯一、0 bad rows，三归档 member sets 相等，逐 member 对比 exact Git blobs 全匹配。
- Wheel 360,405 / cb1047ecc0109bd2430e9232c159d3b774b29d3484ae5985440b1ddea35a1566，40 members，CRC testzip=null、无加密、无 unsafe/helper/test/pycache member，生产文件无缺失/多余 Python；adbflow/m7_observation.schema.json 在 wheel 内。32-row import closure 的 Git/wheel/manifest 三方逐项相等，helper 不在 wheel/import closure。

## 3. B root binding / expected compiled pin

- 源码 _ROOT_BINDING_DOMAIN 精确为 adbflow.m7.observation.root_binding.v1；_ROOT_BINDING_FIELDS 顺序精确为 schema_version、compiled_fixed_root_id、deployment_binding_digest、state_root_binding_digest、root_open_mode、root_volume_or_device_id、root_file_id_or_inode、root_file_type、root_reparse_or_alias_state，恰为 flat 9 字段，domain 不进 JSON。
- QA 独立按 ASCII(domain)||0x00||canonical_v1_bytes(flat9) 重算 clarification2 合成基线，得到 **8b21e16291911f945c3132d3350cade3db513305fa6fe82b0692f579318454e5**。仅执行候选纯函数（不触碰 OS/state）也得到同一值。改变 compiled fixed root id、deployment digest、state digest、root volume id、root file id 分别产生不同 digest（9abdc2cb…、d4c1ed02…、8da906ab…、207b85ed…、88b7f5a3…）；REGULAR_FILE、REPARSE_POINT、额外字段、大写 hex、空 compiled id 全部被拒。
- Windows root handle 用 CreateFileW + FILE_FLAG_BACKUP_SEMANTICS|FILE_FLAG_OPEN_REPARSE_POINT 后取 handle information；POSIX 用 O_RDONLY|O_DIRECTORY|O_NOFOLLOW 后 fstat。root volume/file/type/reparse 四字段因此来自已打开 no-follow protected-root handle，非 caller 值或单独 lstat 猜测。
- CompiledDeployment 为 frozen dataclass，字段含 compiled_fixed_root_id、deployment_binding_digest、expected_root_binding_digest；loader 签名零参数。源码 pinned COMPILED_FIXED_ROOT_ID=adbflow.r2.compiled_fixed_root.owner_trust_config.v1、COMPILED_EXPECTED_ROOT_BINDING_DIGEST=07c07026b878e6795556d62d3e569b52ec259b7cb44f5f951214aacacb790456。_compiled_expected_root_binding_digest 从固定 protected root handle、compiled fixed-root id、deployment digest 与 state digest 按同一公式重算；_verified_compiled_root_binding_digest 用 hmac.compare_digest 与上述 compiled pin 比较，失配在 loader 返回前抛 DeploymentError。下划线前缀 ABI 材料与 Stage5L vector 文件均钉住字段/公式/pin；manifest review materials 的 bytes/SHA 全匹配。
- ReadOnlyStateFs.bind_root 从新打开的 root handle + compiled pin 重算，并 hmac.compare_digest(actual, expected_root_binding_digest)；root swap/identity/deployment/compiled mismatch 在读取前拒绝。verify_root_binding 再重算并同时比较初始 handle identity、state digest 与 expected pin；bootstrap 和 migration 两个成功返回前都调用 fs.verify_root_binding()。inspect_state(self, intent_id, *, now) 不接受 caller pin/digest/root/deployment；pin 由零参数 loader 在内部装入。旧 adbflow.observation.root_binding.v1 domain/nested 公式已消失。
- **真实 OS expected-pin 实算仍是 NOT_RUN/UNVERIFIED**：QA 没有对真实 protected root handle 执行 OS 读取来重算 07c07026…0456。B 的关闭仅覆盖 exact 公式/平坦字段/编译 pin 显式字段、来源、调用图、重算与常量比较的静态结构；Stage3 真实 root handle、ACL/reparse/root swap/pin 运行证明仍待执行。

## 4. D/F rejection schema 与手写 validator parity

- Contract/schema code→stage 表独立对照 clarification1/3：exact 16 codes、10 stages；五项修正 PARTIAL/CORRUPT→READ、IDENTITY_MISMATCH→AFTER_LSTAT、BEFORE_AFTER_MISMATCH→IDENTITY_COMPARE、UNSUPPORTED_PLATFORM→PATH_VALIDATION 与其余 11 项全部一致。Schema read_only_rejection_record.oneOf 为 ADS closed branch + 15 个 closed non-ADS branches；outcome rejection 映射相同。旧 reject_code/reject_stage 别名不在 schema。
- QA 自建 **329-case** 纯 schema/validator 语料，并对每条同时比较 QA-owned JSON Schema evaluator、候选 schema_instance_valid、validate_observation_rejection_record 与 validate_observation_result：19 个合法、310 个非法，**0 mismatch、0 unexpected exception，四路全量一致**。
- 合法 19：16 个 code 各一条合法 base（含 ADS DETECTED/count=1），加 ADS count=1/2/17。所有 16 codes ×9 个错误 stage（144）均拒。
- 非 ADS **15 codes ×8 种 ADS-key 污染**共 120 例全部由 schema 与手写 validator 同时拒，包括 OBS_REJECT_CORRUPT+count=-1/CLEAR、count=1/DETECTED、count=0/CLEAR、只带 count、只带 status、null count、bool count。非 ADS 分支不再接受宽松 base|ADS union，ADS keys 不是“忽略额外键”，也不允许 null 冒充。
- ADS 专项：missing both/one 共 3 例拒；10 个错误 count/status（0、-1、true、null、字符串、CLEAR、NOT_APPLICABLE 等）全部拒；9 个错误 stage 全拒；5 个公共语义错误（side_effects、redaction、free-text detail、version、record_type）拒；16 个未知额外字段拒；旧 reject_code/reject_stage 两个别名拒；review vector CORRUPT+-1/CLEAR 拒。
- exact protected inspect_state 静态路径：ReadOnlyObservationError 通过 rejection_record() 返回 closed record，再经 validate_observation_rejection_record；deployment/schema/其它 exception 也只返回 closed OBS_REJECT_CORRUPT/READ record，不抛 generic MigrationError。bootstrap/migration compatibility query 使用同一 structured rejection 路径。

## 5. A/C/E 与 OBS-01 回归

- **A ADS 保持 CLOSED**：policy 仍精确四字段，无 reject_code 别名；success schema 仅 CLEAR(count=0) / NOT_APPLICABLE(count=null) closed oneOf，DETECTED 仅 ADS rejection branch；_windows_alternate_stream_count 仅允许 unnamed ::$DATA，named ADS 生成 OBS_REJECT_ADS/PATH_VALIDATION/OBS_DETAIL_NAMED_ADS_DETECTED 与 DETECTED/count；非 Windows success 为 null/NOT_APPLICABLE。
- **C READ 保持 CLOSED**：exact 10-event 顺序 OBS_QUERY_STARTED→…→OBS_QUERY_COMPLETED、READ_ONLY_NO_FOLLOW flags、identity 7 fields 无 mtime、stream 保持至 read/after-lstat/identity compare 后 close+closed verification，全部未回归。
- **E wait/reap 保持 CLOSED**：precondition_is_wait_reap_completed 与 QA_* 旧别名在 active contract/schema/source/current reports 中 0 occurrence；16-event after-kill 序、OBS_WAIT_REAP_COMPLETED、wait/reap values 保持精确。
- **OBS-01 保持 CLOSED_STATIC_STRUCTURAL**：LegacyMigrationReadOnlyObserver.inspect_state 与 bootstrap/migration inspect 路径只调用 _closed_rejection_record、inspect_*_read_only、compiled pin loader、closed validators；无 _reconstruct、prepare_migration、write/lock/atomic/create/repair authority call。readonly module 的 fdopen 为 rb，os.open 仅 O_RDONLY/no-follow。真实 OS no-byte-change/ACL/reparse/ADS/root handle/after-kill/wait-reap 全部 NOT_RUN/UNVERIFIED。

## 6. QA gate 与回归边界

- 在 QA HEAD 1035ca4b07b8b14f52fccf6f42cdba7c7c69032c 上实际运行修复版 preflight_v2，证据 docs/qa/m7-v21/evidence/item279-stage5l-1e9b781c-preflight.json：**8,409 bytes / SHA-256 09ff98100c319ef6ec925211aac9903671518b292233a256f2ae78c9e6be3097**。output path resolved contained/disjoint，无 staging residue，旧 reverse target.replace(temp_target) 路径不存在，atomic publish 调用存在；schema errors=[]。
- Gate 结果严格为 **PRELIMINARY_ABI_ONLY / NOT_READY / execution_ready=false / A74 forbidden / QA_ADAPTER_BINDING=NOT_BOUND/BLOCKED / actor NOT_ENROLLED_STAGE1_PRELIMINARY / A74 0 PASS,0 FAIL,74 NOT_RUN,0 BLOCKED / runtime_execution_performed=false**。三项 Stage1 审核 ABI_SIGNATURE_AND_ENTRY_SURFACE、PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY、LOCAL_EVIDENCE_AND_TEST_ONLY_IMPORT_EXCLUSION 均为 **NOT_RUN**，不冒充 Stage3 PASS。
- Regression 静态证据保持 CLOSED：actor init 仅 (self,state)、无 ActorMaterial/fixture hook；deployment loader 零参数且无 mutable CONFIG_ROOT/monkeypatch；transport 构造/immutable setattr、service init 与 injection boundary 无弱化；protected surface 仅 3 entries 且 internal-only 不在公开 ABI；helper/test-only/child 不在 wheel/import closure。未运行 worker 自报 86 local tests，未写 adapter、未运行 candidate runtime/A74/B/C/seams、未 production enroll。

## 7. Residual IDs 与当前计数

**Residual IDs：[]。** OBS-02 A/B/C/D/E/F 全 CLOSED_STATIC；OBS-01 CLOSED_STATIC_STRUCTURAL；Stage1 运行/A74 仍未就绪。真实 OS no-byte-change、ACL、reparse/junction/hardlink、named ADS、default ::$DATA、root handle/expected pin 实算、after-kill/wait-reap、真实 ECDSA/CNG/TPM/provider custody、RSA-OAEP/AES-GCM、durability/fsync/物理卷、Owner 离线仪式、生产 enroll/runtime 全部 NOT_RUN/UNVERIFIED。

Owner Item256 无 QA 资源为接受限制；A74 NOT_RUN/UNVERIFIED（0 执行 / 0 PASS / 74 NOT_RUN / 0 BLOCKED）；B14 deferred/NOT_RUN 无 seams；C5 未测/BLOCKED；合计 19 未测；总 93 为 **PASS 0 / NOT_RUN 88 / BLOCKED 5**。formal independent QA signoff 仍 **PENDING_NOT_SIGNED**；无 READY_BOUND、A74/runtime/H0/product/release/认证/API37/device PASS；cfc 不继承。R3 v0.4/合同候选仍未冻结、非 norm、未授权 runtime；A-KEY-011/GAP09 不冒称已实现或验收。

QA-only artifacts：

- qa/m7_v21/item279_stage5l_audit.py — 116,872 bytes / SHA-256 75f11d97341258f0deff5fbcb084ec2e678cd005297df0a5f7c2eec88fa61a6b；实际 rc=0。
- docs/qa/m7-v21/evidence/item279-stage5l-independent-audit.json — 77,105 / 94f560a990db6a2fc817d900d8fddbe65c7026b694eab6748bf694138afe271d。
- qa/m7_v21/item279_stage5l_feedback.json — 21,150 / bcb50462949704482f3d150c022bbac1064c6697373f63fbe86e3094d2ba01f1。
- qa/m7_v21/item279_status.json — 自有机器状态；所有改动仅 QA runtime 分支，不 push。
