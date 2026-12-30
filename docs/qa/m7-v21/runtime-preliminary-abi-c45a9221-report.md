# Stage5h c45a9221 — 第四轮 QA 只读 preliminary ABI preflight

日期：2026-12-30。结论：**PRELIMINARY_ABI_ONLY / NOT_READY；adapter NOT_BOUND；actor NOT_ENROLLED_STAGE1_PRELIMINARY；A74 NOT_RUN/UNVERIFIED（0 执行/0 PASS/74 NOT_RUN/0 BLOCKED）。** Exact identity、manifest、归档、wheel/import closure、gate 与其余 blocker regression 通过；**ITEM268-OBS-01 从静态源码/AST 判为 CLOSED；ITEM268-OBS-02 仍 OPEN**，因 contract 1.1 缺若干任务要求的 exact machine fields。OS/no-byte-change 与 after-kill 真实观察全部 NOT_RUN/UNVERIFIED。

## 1. 身份、manifest、归档、wheel

- commit c45a92214bd7e6216edb8bda8e76ac4ea117a57b；tree 0a0e963f4ce70a7c5e18b71b50aa3ac969897fee；sole parent 58b9b2bc0d73a04f4c5aedae24003790894b2496；branch Xiaowei/adbflow-v22-r2-runtime-6dea；isolated clone clean。6dea 为祖先、58b9b2b 为直接父、旧 cfc 非祖先；对 6dea 与 58b9b2b 的 diff-check 均 rc=0；VS58b 为 11 files changed, 1971 insertions, 170 deletions；45 changed files vs freeze；55/55 protected blobs/modes equal。
- manifest 实际 117,361 bytes / SHA 0cf61f62c4cd439bbcf4746a8c74712c312cbe9600f6a0dfcce740425096daa5；QA validate_manifest 0 errors。Stage1 report 8,311 / a683df06182439c4db60b9dde9ab2e5a57fca6563562f4275724076dbb55c0d6；handoff 3,193 / b79146fb898127ed1e26a7a50d56bdf54b9735afd69d127ba1f0c87f5b6123bf。
- 独立 core.autocrlf=false 重建完全匹配：raw 4,300,800 / 6351435370798e8574317671e55823b8612b7e9998ba04bf7b9c64dfa0cb0b15（108 regular+11 dirs）；prefixed 4,300,800 / 8829b61dd125cc3b59da48939f7e0bd3169cbfb5d4169aad5518829c28a2cd77（108+12）；zip 911,016 / 35d7c6b5c05ae16ca846457705ff67ed13f0ce6ba18274c0a51ed99cf53d54af（108 regular；CRC null；无 encrypt/unsafe/link）。regular bytes 全等 Git blobs，无 CR，member sets 相同。member TSV 30,494 bytes / 1cd5b0bb0cead6c9b14718d9e99d506c377bdd2acf89874ed37fc7ed0bf78b71，108 unique rows，5 列 raw pin 全部重算一致，0 bad。
- wheel 344,899 / 47dd79ae9d04dc07278cd3671259bc510d7e3a145254eb41da95a9dfd7e85f50，40 members；CRC null、无 encrypt/unsafe/test-helper；production files 全在，含 m7_observation.schema.json 与 m7_readonly_observation/m7_migration_errors；import closure 每行 Git/wheel/manifest SHA 相等，无额外 .py。

## 2. 修复后的 QA gate

- QA HEAD 32af6d7422266d673b68633a7a06a095ccf2d8a4（含 Item265 561c8cab 路径修复）。在 isolated clone 调用 preflight_v2，output_root=docs/qa/m7-v21/evidence，target=item271-stage5h-c45a9221-preflight.json；8,227 bytes / SHA c0d32ee857b8912f82398ab26adf889c381675199bed11a5b40ea2a2f52c39bc，文件回读一致。
- contained=true；output root 与 repo/delivery disjoint；无 staging residue；旧 target.replace(temp_target) 路径不存在。status PRELIMINARY_ABI_ONLY；NOT_READY；execution_ready=false；a74_execution_allowed=false；adapter NOT_BOUND；actor NOT_ENROLLED_STAGE1_PRELIMINARY；A74 0/0/74/0；runtime_execution_performed=false。Gate ABI/注入/local-exclusion 为 NOT_RUN，不是 ABI PASS。

## 3. ITEM268-OBS-01 — CLOSED_STATIC_STRUCTURAL

- m7_observation.LegacyMigrationReadOnlyObserver.inspect_state 的 AST calls 只有 inspect_migration_read_only 与 validate_migration_observation（加 redacted error mapping）；不再调用 _reconstruct。稳定 protected entry 是该 observer。
- m7_migration_r2.AuthorizedLegacyMigrationR2.inspect_state 因内部兼容仍存在，但 exact 源码已委托同一 read-only helper；AST 无 _reconstruct、prepare_migration、atomic_bytes_new、CanonicalLockManager、write calls；该 internal class 不在 protected_entries。
- m7_readonly_observation.py imports 仅 stdlib、m7 纯规则、runtime_schema、state 的只读 OS helpers；不 import m7_migration*、m7_consumption_r2、m7_revisions、m7_native、locking。mutating/authority call scan 为空（排除 datetime ISO .replace 字符串操作）。
- POSIX open 精确 os.O_RDONLY | O_NOFOLLOW，descriptor 以 rb 读取；Windows 精确 CreateFileW(GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT)，核对 handle attributes/links/size 与 before/after lstat identity；ReadOnlyStateFs 仅 lstat/scandir/read，检查目录/文件 ACL、ADS、hardlink nlink=1、reparse、相对路径段。无 mkdir/create/rename/remove/write。
- callback _resolve_observation_contexts 是 observer 内部绑定而非 caller 参数，只让 ProtectedActorResolver 用 ReadOnlyActorState 读取现有 epoch/registry；read_json 是唯一 state 方法。Missing/partial/corrupt evidence 只抛固定 redaction 错误，不创建 approval、ledger、pointer，不修复。Bootstrap inspect_state AST 同样无 forbidden write/recovery/lock calls。
- 因此 OBS-01 的结构不可达写能力为 CLOSED；QA 未运行候选 local tests，真实 OS no-byte-change/ACL/reparse/ADS/after-kill 仍 NOT_RUN/UNVERIFIED。

## 4. ITEM268-OBS-02 — OPEN

Schema：src/adbflow/m7_observation.schema.json，wheel adbflow/m7_observation.schema.json；contract version=1.1，top-level keys closed。已存在：roles、allowed/forbidden inputs、forbidden side effects、missing/corrupt fail-closed、redaction、DTO versions/fields；Windows CreateFileW/GENERIC_READ/OPEN_EXISTING/FILE_FLAG_OPEN_REPARSE_POINT 与 POSIX O_RDONLY|O_NOFOLLOW、follow_links=false；after-kill ordered events（before kill < external kill < post-kill before query < inspect < after query < identity compare）、candidate_runs_kill=false、query_is_recovery=false、query_may_repair=false、identity fields/preserve。

仍缺 exact machine fields：

1. ADS/alternate-stream rejection（实现有 _windows_alternate_stream_count，contract 无字段/枚举）。
2. 显式 root_confinement 字段（allowed inputs 暗示，但 contract 未声明）。
3. path_escape/root_confinement rejection 字段或 closed reject 语义。
4. OPEN_READ_ONLY→READ→CLOSE 时点/顺序、before/after lstat、close/handle identity 等 explicit invariants（当前只有 after-kill query ordering）。
5. closed rejection codes/error enum（实现只有固定文本）。
6. explicit wait/reap completed event/boolean；当前只有 post-kill precondition observes terminated before query，未命名 wait/reap。

因此 ITEM268-OBS-02 保持 **OPEN**；源码检查不能替代 exact contract machine fields。建议 observation contract 1.2 加入上述 closed fields/enums/events，随后由 Stage3 QA 真实执行 Windows ACL/reparse/junction/hardlink/ADS/after-kill 观察。

## 5. Regression、证据、边界

- 其余均保持 CLOSED：actor fixture/caller override（ProtectedActorResolver(state) only、无 ActorMaterial）；deployment zero-arg fixed loader、无 mutable CONFIG_ROOT/validate helper/monkeypatch；AdbFlowService 只接 clock/state_root/certified/cancel 并内部 production_transport，SubprocessAdbTransport slots/immutable read-only pin properties；protected surface 无 DEPLOYMENT_LOADER/AUTHORIZED_LEGACY_MIGRATION/TRUST_CONSUMPTION_R2/NATIVE_PAIR_STORE/REVISION_STORE/FACT_INDEX；helpers 不入 wheel/import closure；diff-check rc0；无新 seam/weak ABI/BC 入口。唯一 residual：ITEM268-OBS-02_REMAINS_OPEN。
- Audit script qa/m7_v21/item271_stage5h_audit.py，21,383 bytes / SHA ceab6e89853e46d7984faa285126442ddbc71ddbcb5c2c34caab608aafe3de5，实际 rc=0；evidence docs/qa/m7-v21/evidence/item271-stage5h-independent-audit.json，28,468 / 33664f5ede75a3804811f4b711915851dd6b3867f957d8a8e4607b5bcc609377；gate record 上述。报告状态 qa/m7_v21/item271_stage5h_status.json。
- QA 未运行 runtime、未写 adapter、未运行 candidate 69 local tests、未 production enroll、未用真实 Owner/QA key/SID；worker 的 69 tests/validator/renderer/deployment/diff-check/static/wheel/gate dry-run 仅 CANDIDATE_LOCAL_EVIDENCE_ONLY；未执行 A74/B14/C5/seams。未改 candidate/runtime、6dea/tag、Architecture、官方交付、旧证据，未 push。
- Owner Item256 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION 不变；A74 0 executed/0 PASS/74 NOT_RUN/0 BLOCKED/UNVERIFIED；B14 deferred/NOT_RUN 无 seams；C5 blocked；19 未测；总93 PASS0/NOT_RUN88/BLOCKED5；formal signoff PENDING_NOT_SIGNED。R3 v0.4 已审文本收敛但未冻结非 norm，GAP09 machine candidate 未交付，A-KEY-011 OPEN；无 READY_BOUND/A74/runtime/H0/product/release/认证/API37/device PASS，cfc 不继承。
