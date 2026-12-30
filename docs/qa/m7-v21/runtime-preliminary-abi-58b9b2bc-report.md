# Stage5g 58b9b2bc — 第三轮 QA 只读 preliminary ABI preflight

日期：2026-12-30。结论：**PRELIMINARY_ABI_ONLY / NOT_READY；adapter NOT_BOUND；actor NOT_ENROLLED_STAGE1_PRELIMINARY；A74 NOT_RUN/UNVERIFIED（0 执行/0 PASS/74 NOT_RUN/0 BLOCKED）。** Exact identity、manifest、三归档、wheel/import closure 与多数 Stage5g blocker 修复通过独立 QA 核对；但 Observation blocker 仍有 Open residual，不能视作其已 CLOSED，也不能把 candidate 63 个 local tests/gate dry-run 当作 QA runtime 或产品 PASS。

## 1. Exact identity、manifest 与 QA gate

- Candidate：commit 58b9b2bc0d73a04f4c5aedae24003790894b2496；tree cb31d391a67dee4a8c2d3fc32626496281b65708；sole parent adefb768af030fe419af85f9df587c78cdd3b5c7；branch Xiaowei/adbflow-v22-r2-runtime-6dea；worktree clean。
- Confirmed corrected freeze 6dea75f225b86252130b02be914828727a85187a / tree 51632f327fa57d524b8c77ea8644e310954906c1 是祖先；adefb768 是祖先且为直接父；旧 cfc731c9 非祖先；旧冻结确认父 9b702281 只是 6dea 历史中的 audit-only 祖先，未作为授权身份。
- git diff --check 对 6dea..58b9b2b 和 adefb768..58b9b2b 均 rc=0。相对 freeze 为 41 files changed, 15,248 insertions, 485 deletions；相对 adef 为 23 files changed, 2,031 insertions, 621 deletions。55/55 protected path 的 Git blob 与 mode 均与 QA protected profile 相等。
- 官方 manifest：114,087 bytes，SHA-256 3ef249536d7939d8391143b48d19d7f514433dfea97a657092bbbee9df371b1d。用 QA HEAD d39931f（包含 Item265 修复提交 561c8cab 及后继）的 runtime_candidate_delivery.validate_manifest 独立验证：**0 errors**。
- 独立读取的 exact handoff 实际 2,425 bytes，SHA-256 0c73a88eb460a9dfd94d3773d09111199f3a011c31ae39b19621d518adf2034b。
- QA gate：在 QA .runtime-tmp 中以 git clone --shared --no-checkout 创建隔离 clone，检出 exact commit 与同名本地 branch，未以可变候选 worktree 结果作证；调用当前 QA HEAD 的 item249_gate.preflight_v2，output_root=QA docs/qa/m7-v21/evidence，output_path=item268-stage5g-58b9b2b-preflight.json。
- Gate output 实际 path：C:/Users/admin38/orca/workspaces/AdbFlow/adbflow-v21-runtime-qa-178/docs/qa/m7-v21/evidence/item268-stage5g-58b9b2b-preflight.json；8,167 bytes；SHA-256 dceaf37337ac2225e99fac352bc81404569b710a8267013c08c48ef5b25281ff；回读 record 与返回值完全一致；target contained=true；output root 与 isolated repo/official delivery disjoint；无 staging residue；旧反向 target.replace(temp_target) 不在当前 gate。
- Gate record：status PRELIMINARY_ABI_ONLY；readiness NOT_READY；execution_ready=false；a74_execution_allowed=false；adapter NOT_BOUND；actor NOT_ENROLLED_STAGE1_PRELIMINARY；current_a74 PASS 0/FAIL 0/NOT_RUN 74/BLOCKED 0；runtime_execution_performed=false。Gate 的 ABI_SIGNATURE_AND_ENTRY_SURFACE、PRODUCTION_INJECTION_BOUNDARY、LOCAL_EVIDENCE_EXCLUSION 为 NOT_RUN（Stage1 preflight 不签 ABI/READY）；本报告由独立静态复核补充发现，不把 gate 的 identity/archive PASS 当 ABI PASS。

## 2. 三归档、成员与 wheel/import closure

从 isolated exact commit 以唯一等价 git -c core.autocrlf=false archive 命令独立重建，结果与官方 worker 产物逐字节一致：

| Artifact | Bytes | 独立重建 SHA-256 | 成员核对 |
|---|---:|---|---|
| raw.tar | 4,208,640 | bb16a1798acb4488806b72cd82f44308d6ac1119a72d96c148e3d712220fe66e | 104 regular + 11 dirs = 115；无 link/special/unsafe/duplicate；全部 regular bytes 等于 exact Git blob；无 CR |
| prefixed.tar | 4,208,640 | 989f0e9ef17c32b2233ceccb2400e7afccf8d93ddc30ea18dbe5a2d6a0e43adc | exact prefix；104 regular + 12 dirs = 116；相同内容；无 link/special/unsafe/duplicate；无 CR |
| git.zip | 888,043 | 025be8c1043e49b6356f3c0987298c8725fa76763ce06924cb513bf4e31b3df5 | 104 regular；CRC testzip=null；无 encrypt/special/unsafe；全部 bytes 等于 Git blob/无 CR |

member-hashes.tsv 实际 29,315 bytes / SHA-256 878d865d02f20657b32f11612b4898854256199cb4010136f67fd6a41469b75a；104 rows unique，逐行 path/bytes/git_blob_sha1/mode/raw-tar/prefixed-tar/zip SHA 与 QA 独立重算一致，0 bad rows。三类归档 regular member set 相同。

wheel 实际 331,613 bytes / SHA-256 6c4e69914aae61a21e0c38a0a861bf45acf1be6a960d27a8f81e4cbe95d061af，38 members；CRC testzip=null、无 encrypted/unsafe member、无 runtime-tests/recovery_child/lock_child/actor_fixture/test/build helper；全部 src/adbflow production files 都在 wheel，含 m7_observation.schema.json；没有额外 production 外 .py。Manifest import_closure 30 rows 的 source Git SHA、wheel member SHA 与 manifest SHA 三者全部相等；m7_actor/m7_deployment/m7_migration_r2/m7_native/m7_trust 等标记 INTERNAL_RUNTIME，不应被当作 stable protected ABI。

## 3. 逐项复核 adefb768 / Stage5g blockers

| Blocker | QA 状态 | 独立源码/AST/静态证据 |
|---|---|---|
| Actor fixture bypass / caller config_root or deployment override | **CLOSED** | ProtectedActorResolver.__init__(self, state: SecureStateRoot) only；_registry_view 仅调用 zero-arg load_compiled_deployment；m7_actor 无 fixture_only/fixture_qa_material/ActorMaterial bypass；QA multi-role helper 仅 internal pure validator，fixture resolver/subclass 在 runtime-tests/test_composition，production resolver 无 caller deployment/root/material 参数。 |
| m7_deployment / CONFIG_ROOT / monkeypatch | **CLOSED** | load_compiled_deployment() 零参数；CompiledDeployment dataclass(frozen=True, slots=True)；固定 compiled ID/SHA/836-byte pin、canonical schema/只读 OS handle/ACL/root checks；无 mutable CONFIG_ROOT、validate_compiled_deployment、_load_registry_at_root；m7_deployment import role INTERNAL_RUNTIME。runtime-tests/recovery_child 的 set_active_deployment 只改 runtime-tests/test_composition 的 fixture 状态并调用 subclass，不改 production module/global。 |
| transport / AdbFlowService injection | **CLOSED** | AdbFlowService.__init__(clock,state_root,certified,cancel)，不能传 transport/program/hash/leading_args；init 内部调用 production_transport()。SubprocessAdbTransport __slots__ 仅 __clock，__setattr__ 抛 immutable；_program/_leading_args/_required_hash 均为无 setter property，分别固定 Windows ADB path/空 tuple/PINNED_ADB_SHA256；无 mutate pin fields assignment；verify_trust 再核固定 path/args/size/SHA；production production_transport 无 fake。 |
| Internal-only / protected surface | **CLOSED** | Manifest protected_entries 仅 VIRGIN_KEY_PROVISIONING_V1、KEY_FREE_LEGACY_BOOTSTRAP、LEGACY_MIGRATION_READ_ONLY_OBSERVATION。DEPLOYMENT_LOADER、AUTHORIZED_LEGACY_MIGRATION、TRUST_CONSUMPTION_R2、NATIVE_PAIR_STORE、REVISION_STORE、FACT_INDEX 不在 protected_entries/runtime ABI 可调用面；import closure 将 m7_deployment/m7_native/m7_migration_r2/m7_consumption_r2/m7_revisions/m7_fact_index/m7_actor/m7_trust 标 INTERNAL_RUNTIME。AuthorizedLegacyMigrationR2 的 provisional backup raw API 不在 stable protected ABI。 |
| Observation DTO / read-only / no lock-write-repair | **OPEN** | 有 closed oneOf JSON Schema、roles/redaction/forbidden side effects、bootstrap/migration DTO、no-write/no-repair contract；但 static AST 显示 protected LegacyMigrationReadOnlyObserver.inspect_state 委托 AuthorizedLegacyMigrationR2.inspect_state，而后者直接调用禁止的 self._reconstruct(read_only=True)。该分支当前看似走 read_existing_migration，但查询仍依赖 write-capable 重建方法，违反本轮明确“不得调用 _reconstruct”的要求。Schema 文本也没有本轮要求的显式 O_RDONLY、no-follow open-flags 与 after-kill ordering 字段。QA 未运行其本地 tests；无 runtime/OS 证据可证明 no-byte-change，不能标 CLOSED。 |
| helper/wheel/diff/regression | **CLOSED（不含 observation 遗留）** | runtime-tests/helpers 均不在 wheel/import closure；diff-check rc0；manifest 与归档一致；无新增 production fault/cutpoint/schedule/kill-after-N/env/config seam；没有 B/C 运行入口。Observation 遗留单列 OPEN，不并入本项假绿。 |

Observation 的精确新 residual：

- **ITEM268-OBS-01（P0 Stage1 ABI residual）**：src/adbflow/m7_migration_r2.py 的 AuthorizedLegacyMigrationR2.inspect_state 直接调用 self._reconstruct(read_only=True)。建议拆出结构上不可达 prepare/write/lock/atomic_bytes_new 的真正 read-only reconstruction，或暂时撤下该 protected query ABI，直到查询实现与被验证的只读路径完全分离。
- **ITEM268-OBS-02（P0 Stage1 ABI residual）**：src/adbflow/m7_observation.schema.json 的 x-adbflow-observation-contract 具备 read-only roles、forbidden inputs/side effects、missing-state fail-closed、redaction，但缺 O_RDONLY、no-follow handle/open flags 与 after-kill ordering 的 exact machine fields/semantics。建议将三者加入 closed contract/DTO 或单独 machine schema 并在 Stage3 QA-only rule vectors 中逐项核验。

这两项是 QA 静态发现的 Stage1 residual，不是 candidate runtime 违约的最终裁定、不是 QA 实际运行结果，也不改变 cfc/冻结基线。Stage1 原本就不允许 READY 或 A74；候选仍 NOT_READY。

## 4. 实际 QA-only 检查与边界

- 新 qa/m7_v21/item268_stage5g_audit.py：独立读取 isolated exact Git objects、manifest、gate record、三归档、wheel、member TSV，并用 AST 检查 production API/调用链；实际 rc=0。Evidence：docs/qa/m7-v21/evidence/item268-stage5g-independent-audit.json（18,316 bytes / SHA-256 605d3b4859559f3a37d720a23593829b700aa5952d34caa030b9c61ae68039cc）。
- Gate output：docs/qa/m7-v21/evidence/item268-stage5g-58b9b2b-preflight.json（8,167 bytes / SHA-256 dceaf37337ac2225e99fac352bc81404569b710a8267013c08c48ef5b25281ff）。
- QA 未运行 runtime、未写 adapter、未运行 candidate 63 local tests、未 production enroll、未用真实 Owner/QA key 或 SID；未执行 A74/B14/C5/seams。worker 的 63 local tests/validator/renderer/deployment/diff-check/static scan 只记为 CANDIDATE_LOCAL_EVIDENCE_ONLY，不作为 QA PASS。
- 未改 candidate/runtime、冻结 6dea/tag、架构草案或官方交付/旧报告；只新增 QA-only audit/evidence/status/report。

## 5. 当前规范与计数

Owner Item256 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION 不变：无专用 QA Windows 身份/非导出 CNG key/管理 key/受控 registry 资源；不 production enroll、不伪造 actor/READY_BOUND；最终依赖 task-bound QA actor 的 A74 为 NOT_RUN/UNVERIFIED（0 executed / 0 PASS / 74 NOT_RUN / 0 BLOCKED）。

B14 仍 DEFERRED_BY_OWNER/NOT_RUN、模拟批准撤回、无 seams；C5 UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED；非 A 未测合计 19；总 93 PASS 0 / NOT_RUN 88 / BLOCKED 5。R3 v0.3 仍按 Item267 为未冻结草案/非 norm，A-KEY-011 OPEN；formal independent_qa_signoff PENDING_NOT_SIGNED；无 READY_BOUND/all-93/runtime/full/H0/product/release/认证/API37/device PASS，cfc 不继承。

状态：qa/m7_v21/item268_stage5g_status.json。Gate QA HEAD：d39931f（包含 561c8ca output_path 修复）。本报告不是 runtime 测试或产品安全证明。
