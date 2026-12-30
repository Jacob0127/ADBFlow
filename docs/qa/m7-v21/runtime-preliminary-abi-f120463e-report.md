# Stage5j f120463e — 第六轮 QA 只读 preliminary ABI preflight

日期：2026-12-31。结论：**PRELIMINARY_ABI_ONLY / NOT_READY；adapter NOT_BOUND；actor NOT_ENROLLED_STAGE1_PRELIMINARY；A74 NOT_RUN/UNVERIFIED（0 执行/0 PASS/74 NOT_RUN/0 BLOCKED）。** Exact identity、manifest、三归档、wheel/import closure、修复版 gate 与 OBS-01 静态结构回归通过；**OBS-02 保持 OPEN/HOLD**：A、B、D、E、F 仍有精确残余，C 的 schema/static 生命周期已对齐。真实 OS/ACL/reparse/named ADS/default DATA/after-kill/wait-reap 与 runtime/A74 全部未运行。

## 1. 权威输入、exact identity、manifest、归档与 wheel

- Contract 1.2 ruling：8,104 bytes，SHA-256 3ceee037be91acc840559c85a44428b4c5fe0b2961990fc4dcebbe960d5be767。Exact clarification：7,500 bytes，SHA-256 dfa295f851cfb7664c7985772928d132437d91f23f907f4658cf5102dab172ec。两者均独立复算匹配；澄清不改 16 codes、10 stages、10-event READ、16-event after-kill 计数，并冻结 code→stage 映射与 A–F exact names。
- 审计对象：commit f120463eb955a410d807091b4ed12dbb16dff891；tree 8d86479e31952ccb97a8e345425e775fa421af05；sole parent 0cd5009fffc68a0d63b067bef2596536580f928b；branch Xiaowei/adbflow-v22-r2-runtime-6dea；isolated clone clean。Confirmed freeze 6dea 为祖先，0cd5009f 为直接父，旧 cfc 非祖先；对 6dea 与 0cd5009f 的 git diff --check 均 rc=0。Relative parent：11 files changed, 1872 insertions, 1388 deletions；relative freeze：48 files changed, 19802 insertions, 485 deletions；55/55 protected blobs/modes equal。
- 官方 manifest：119,163 bytes，SHA-256 25d01bf1af25d6dff2300d9bf5a4138cd9133353900d79cf94ef7f71557e6f4e；QA validate_manifest 0 errors；delivery_stage=STAGE1_TENTATIVE_EXACT_MANIFEST、delivery_status=DELIVERED_FOR_QA_PRELIMINARY_PREFLIGHT。Stage1 report 10,678 bytes / SHA 3c8dce02512470b9dc3940c167ff18199844aff01e3242d50bdea6403f7ec6db；handoff 4,423 bytes / SHA 60860eaaa68045b6ed2d4c20e4f8e268faabedd44a150123d10ab4a7b1f636e7。
- 独立以 core.autocrlf=false 重建完全匹配：raw TAR 4,403,200 / 60b3920c38039b23e0c3ac66883dcdead80216243ad9e772fb5b16f662c15a6f；prefixed TAR 4,403,200 / 873bf329260adeb51f22acc1126a8f33e0606221681962c5f123b419a472a0ad；Git ZIP 933,708 / a6e6dccc4032ad4b13e7f46be47b272e92e3f97e7a519fdfa7e8997fe51bb9fb。三归档各 111 regular files（raw 122 members、prefixed 123、ZIP 111）；无 link/unsafe/duplicate/encrypt，CRC testzip=null，PAX global/member headers 均正常解析；regular bytes 等于 exact Git blobs，无 CR/BOM 漂移。
- member-hashes TSV 31,428 bytes / SHA 63bee1b480f5ffcb7f107ef7df4ac2bfad56482ef3fb05492e8def47a903743b；111 unique rows，Git blob/mode/raw/prefixed/ZIP 列独立重算 0 bad，三归档 member sets 相等。
- wheel 352,958 bytes / SHA 6f71333aa8af296951b374c34549fb5d8b1b82af38e9285ed382176a629aa20c；40 members，manifest/CRC/encrypt/unsafe/test-helper/pycache 检查通过，production files 无缺失，含 adbflow/m7_observation.schema.json。import closure 32 modules 的 Git/wheel/manifest SHA 三方全等，helper 未进入 wheel/import closure。

## 2. 修复版 QA gate 独立输出

- Gate 运行于 clean QA HEAD d54a8ec9807d674238e39061adceca58947a16c0（含 Item265 561c8cab 及其后的 containment/atomic publication 修复），对 exact isolated clone 调用 preflight_v2，output_root 为 QA evidence root。
- 输出 docs/qa/m7-v21/evidence/item273-stage5j-f120463e-preflight.json：8,288 bytes / SHA dfc8ecf2709d079f73dc69e84d99f67dec39addf6f8aa1b578977d9d4ff8e0d1。contained=true，与 clone/delivery/evidence parent disjoint，无 staging residue，无旧 target.replace(temp_target) 逆向路径，发布调用为 QOP.atomic_write_json，preflight schema errors=0。
- 状态固定：PRELIMINARY_ABI_ONLY；NOT_READY；execution_ready=false；a74_execution_allowed=false；adapter NOT_BOUND；actor NOT_ENROLLED_STAGE1_PRELIMINARY；A74 0/0/74/0；runtime_execution_performed=false。Gate checks 中 identity/freeze/ancestry/protected/delta/archive/member/A74-not-run 为 PASS；ABI_SIGNATURE_AND_ENTRY_SURFACE、PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY、LOCAL_EVIDENCE_AND_TEST_ONLY_IMPORT_EXCLUSION 为 NOT_RUN；QA_ADAPTER_BINDING 为 BLOCKED。以上 PASS 不是 ABI/runtime PASS。

## 3. OBS-01 — 保持 CLOSED_STATIC_STRUCTURAL

- Exact commit 的 LegacyMigrationReadOnlyObserver.inspect_state（m7_observation.py:760）仍只委托 inspect_migration_read_only + validate_migration_observation；不暴露旧 write-capable migration/raw ABI，stable protected entries 仅三项。
- m7_readonly_observation.py AST imports 仅 stdlib、m7 纯规则、runtime_schema、state 只读 helper；mutating/authority call scan 为空。POSIX open 为 os.open(path, os.O_RDONLY | nofollow) 并 os.fdopen(..., "rb")：Windows 为 CreateFileW(GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT)。Bootstrap/兼容 inspect 无 forbidden write/recovery/lock calls。
- 新 _open_readonly_stream/_read_bytes 保持同一只读流直到 READ、AFTER_LSTAT、identity compare 之后才 close，并检查 stream.closed（m7_readonly_observation.py:309-324）。结构上无 _reconstruct、prepare_migration、write/lock、atomic_bytes_new、create/repair/mutation。真实 OS no-byte-change/ACL/reparse/ADS/after-kill/wait-reap 仍 NOT_RUN/UNVERIFIED。

## 4. OBS-02 — Contract 1.2 + clarification 对照（OPEN/HOLD）

候选 schema：src/adbflow/m7_observation.schema.json，63,743 bytes / SHA 23bc41d50a30b59347943da61df7bd864b3175d7c3ba84a0a4de94aa94802363。指针均相对该 schema。Contract 标 contract_version=1.2，29 个 $defs 中全部 object subschema additionalProperties=false，x-adbflow-observation-contract 与自身 schema 自洽；这不能替代逐字裁定。

### A. ADS — OPEN

- 已确认四个 policy 字段存在且值正确：follow_links=false、alternate_data_stream_policy=REJECT_ANY_ALTERNATE_DATA_STREAM、ads_check_required=true、ads_rejection_code=OBS_REJECT_ADS；两个 observation DTO 均 required alternate_stream_count 和 ads_check_status；state.py:137 仅排除 unnamed ::$DATA，不把它计为 named ADS；ads_observation_result（m7_readonly_observation.py:95-98）非 Windows 返回 (None, NOT_APPLICABLE)。
- 但 /x-adbflow-observation-contract/ads_rejection 仍多出并强制 "reject_code":"OBS_REJECT_ADS"（m7_observation.py:113-118；schema:138）。Clarification A 说 safety policy 仅四个 exact 字段，额外字段均不在 contract 1.2；/ $defs/read_only_ads_rejection_contract/required 也强制 reject_code，违反 additionalProperties=false 下的 exact closed contract。
- 两个成功 DTO 的 JSON Schema 仅把 ads_check_status 定为 CLEAR|DETECTED|NOT_APPLICABLE、count 定为 integer|null，没有机器约束 CLEAR=0、NOT_APPLICABLE=null 或 DETECTED 不得进入成功 DTO；手写 _validate_ads_result（m7_observation.py:501）虽拒绝 DETECTED/CLEAR 非零/NOT_APPLICABLE 非空，但 schema 与 validator 不一致，不能算 exact closed machine schema。
- 实际保护查询路径在 _assert_file 发现 named ADS 时于 m7_readonly_observation.py:138 抛 ReadOnlyObservationError("observation file alternate stream")，LegacyMigrationReadOnlyObserver.inspect_state 在 m7_observation.py:767 统一转换为 generic MigrationError("migration read-only observation failed")；没有 DETECTED 结果，也没有 OBS_REJECT_ADS 的 rejection_code/rejection_stage/rejection_detail 结果。A 保持 OPEN。

### B. Root confinement — OPEN

- Contract root 已使用 exact keys root_confinement_required=true、root_confinement_mode=STRICT_FIXED_ROOT_NO_ESCAPE、path_policy 的全部字段（path_kind=RELATIVE_CANONICAL、segment_separator=POSIX_SLASH_ONLY、所有 allow_* false、max_segments=8、normalize_before_check=true）、rejection_code=OBS_REJECT_ROOT_CONFINEMENT_PATH_ESCAPE、rejection_stage=PATH_VALIDATION；旧 root_source/allowed_path_form/forbidden_*/traversal_normalization_allowed 不再存在。Identity property root_binding_digest 为 $ref #/$defs/hex64。
- 但实际实现未按 clarification B 从 protected root handle 与 compiled/deployment 绑定重算：_identity_from_stat（m7_readonly_observation.py:195-206）和 _identity_from_lstat_signature（:208-219）都只调用 state_root_binding_digest(root)（:197、:210）；m7.py:93-102 的该函数仅对 lstat(root) 的 st_dev:st_ino 做 SHA-256，无 compiled/deployment binding，也不是从已校验的 root handle 得出。策略文字宣称重算含 compiled/deployment，但实际公式未实现，B 保持 OPEN。

### C. READ lifecycle — CLOSED（schema/static；真实 OS NOT_RUN）

- read_lifecycle 与 /$defs/read_only_file_lifecycle_trace 均为 exact 10 events：OBS_QUERY_STARTED → OBS_BEFORE_LSTAT → OBS_OPEN_READ_ONLY → OBS_HANDLE_IDENTITY_VERIFIED → OBS_READ → OBS_AFTER_LSTAT → OBS_IDENTITY_COMPARED → OBS_CLOSE_HANDLE → OBS_CLOSE_VERIFIED → OBS_QUERY_COMPLETED；open_mode=READ_ONLY_NO_FOLLOW；四个 required flag、五个 timing/no-read flag、三个 identity/close flag 全 true；identity fields 恰为 root_binding_digest/volume_or_device_id/file_id_or_inode/file_type/size_bytes/link_count/reparse_or_alias_state，无 mtime。
- 静态实现 _read_bytes（m7_readonly_observation.py:309-324）先校验 handle identity，再 read，再 after lstat，比较 identity，之后 close 并检查 stream.closed；无 close 后读取。C 的 schema/static order 合约。Identity 中 root_binding_digest 的值公式缺陷已在 B 记录；真实 OS before/after lstat、handle/close identity 仍 NOT_RUN/UNVERIFIED。

### D. Closed rejection codes/stages — OPEN

- 16 个 rejection_code 与 10 个 rejection_stage enum 已与澄清一致；read_only_observation_outcome_contract 是 closed oneOf result/rejected，成功 code/stage/detail 均 null，失败字段用 rejection_code/rejection_stage/rejection_detail，read_only_rejection_detail 为 redacted OBS_DETAIL_* 或 64-hex。旧 reject_stage 与旧 23/12 枚举已移除。
- 但 freeze 的 code→stage 映射有 5 项错误，contract 与 schema closed_read_only_rejection_code_enum.code_stage_map 同时锁错：OBS_REJECT_PARTIAL 与 OBS_REJECT_CORRUPT 候选 BEFORE_OPEN、应为 READ；OBS_REJECT_IDENTITY_MISMATCH 候选 IDENTITY_COMPARE、应为 AFTER_LSTAT；OBS_REJECT_BEFORE_AFTER_MISMATCH 候选 AFTER_LSTAT、应为 IDENTITY_COMPARE；OBS_REJECT_UNSUPPORTED_PLATFORM 候选 BEFORE_OPEN、应为 PATH_VALIDATION。对应 m7_observation.py:197-213。
- _validate_rejection_fields（m7_observation.py:376-387）按该错误 _REJECTION_STAGE_BY_CODE 校验，因而会拒绝澄清正确的 PARTIAL/READ 等组合、接受错误组合；规则 oracle 与 schema 一起锁错。实际 inspect_state 的失败路径仍只抛 generic MigrationError（m7_observation.py:766-769），未产出闭 rejection_code/rejection_stage/rejection_detail 结果。D 保持 OPEN。

### E. Wait/reap 与 after-kill order — OPEN

- after_kill_ordering 的 exact required 值已对齐：external_kill_actor=INDEPENDENT_QA_OS_PROCESS、candidate_runs_kill=false、wait_reap_required=true、wait_reap_completed=true、wait_reap_result 只允许 REAPED_TERMINATED|REAPED_ALREADY_TERMINATED、post_kill_termination_observed=true、wait_reap_event=OBS_WAIT_REAP_COMPLETED；16-event OBS_* 顺序与 clarify 完全一致，已无 QA_* 七别名；qa_external_kill_observation_contract 的 wait_reap_completed 为 const true。
- 但 contract、read_only_after_kill_ordering_contract.required、qa_external_kill_observation_contract.required、validate_after_kill_ordering（m7_observation.py:324-343）、validate_after_kill_observation（:469-498）与 candidate report 仍强制明确禁止的 precondition_is_wait_reap_completed=false。/x-adbflow-observation-contract/after_kill_ordering、schema:243/1129/1202/1913/1946 和 candidate report D/E 行均带该字段。Clarification E 明确说它不是 contract 字段且必须拒绝，因此 E 保持 OPEN。

### F. Whole schema — OPEN

- contract_version=1.2、所有对象 additionalProperties=false（closed-object violations=[]）、contract 与自身 schema 自洽、outcome oneOf 两分支均为 closed object；这些子项通过。
- 但 A 的额外 reject_code/ADS 失败映射、B 的 root digest 实际绑定缺失、D 的五项错映射与 E 的禁用 precondition 字段使 A–F 整体仍不符合 Contract 1.2 + clarification。标签 1.2、自洽 validator 和 candidate local tests 均不能替代 QA 独立判定；F 保持 OPEN，OBS-02 整体 HOLD。

## 5. Regression、实际测试与残余

- 其余 blocker 均保持 CLOSED：ProtectedActorResolver(state) 无 fixture/caller override；load_compiled_deployment zero-arg、无 mutable CONFIG_ROOT、CompiledDeployment frozen/slots；AdbFlowService 无 transport/program/hash/leading_args 注入，SubprocessAdbTransport slots/immutable pins；protected ABI 仅 VIRGIN_KEY_PROVISIONING_V1、KEY_FREE_LEGACY_BOOTSTRAP、LEGACY_MIGRATION_READ_ONLY_OBSERVATION，internal-only IDs 不在 stable surface；helper 不在 wheel/import closure，diff-check rc0。未发现新 seam、ABI 弱化或 fail-open。
- Residual IDs：ITEM273-OBS-02_REMAINS_OPEN、ITEM273-OBS-02-A_ADS、ITEM273-OBS-02-B_ROOT_CONFINEMENT、ITEM273-OBS-02-D_CLOSED_REJECTION、ITEM273-OBS-02-E_WAIT_REAP、ITEM273-OBS-02-F_WHOLE_SCHEMA。C 无 residual，但真实 OS 仍 NOT_RUN。建议删除 reject_code 与 precondition 字段，按澄清修正 5 项 code→stage map及 validator，root_binding_digest 绑定 protected root handle+compiled/deployment，并实现 exact ADS/DETECTED/rejection outcome 后交新 exact Stage1 candidate。
- QA-only audit qa/m7_v21/item273_stage5j_audit.py（64,233 bytes / SHA c95016c99829b119fcf3cc85532da6d3aa2f9874db5b51746a0ec0973dd1c75f）实际 rc=0（manifest errors=0、protected 55/55、import closure 32/32、OBS-02 A/B/D/E/F OPEN、C CLOSED）；evidence docs/qa/m7-v21/evidence/item273-stage5j-independent-audit.json（75,796 bytes / SHA 4a6c68ad1c4a4f06f317de9294bd6d5fe1cf8072f8a0ea78f022ddbbf208c7a8）。
- 实际 QA-only 回归（2026-12-31）：py_compile 与 render_docs（93 cases）rc=0；selftest 23/23 rc=0；qa_output_paths_selftest 11/11、49 assertions rc=0；item253_selftest 15/15 rc=0；owner_final_status_selftest 28/28 rc=0；runtime_delivery_selftest 59/59 rc=0；harness selftest 23 PASS/0 FAIL/0 NOT_RUN/0 BLOCKED rc=0；resource_selftest 21/21 rc=0；r3_akey011_v04_selftest 18/18、211 assertions、10 groups rc=0。候选 76 local tests 仅 CANDIDATE_LOCAL_EVIDENCE_ONLY，QA 未运行。
- 未改 candidate/runtime/冻结 6dea/Architecture 裁定/官方交付/旧证据；未写 adapter、未运行 runtime/A74/B/C/seams、未 production enroll、未使用真实密钥/QA SID、未 push。状态 qa/m7_v21/item273_stage5j_status.json。

## 6. Owner/规范边界与当前计数

Owner Item256 保持 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION，不索要也不等待 QA 身份/CNG/admin key/registry 资源。A74 NOT_RUN/UNVERIFIED：0 executed/0 PASS/0 FAIL/74 NOT_RUN/0 BLOCKED；B14 deferred/NOT_RUN 无 seams；C5 untested/blocked；共 19 未测；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED。R3 v0.4 仍未冻结、非 norm，GAP-09 machine obligations OPEN，A-KEY-011 OPEN；不授权实现。无 READY_BOUND/A74/runtime/H0/product/release/认证/API37/device PASS，cfc 不继承。
