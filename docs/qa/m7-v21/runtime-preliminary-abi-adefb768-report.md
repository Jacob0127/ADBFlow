# Stage5f tentative runtime adefb768：第二轮只读 preliminary 静态 ABI preflight

| 项 | 值 |
|---|---|
| 审计对象 | commit `adefb768af030fe419af85f9df587c78cdd3b5c7` / tree `59f32556608bbd17006a04885c7ae246d4ae160f` / parent `68e51b8817cb30355e3166e0328e3d08db0d6559` / branch `Xiaowei/adbflow-v22-r2-runtime-6dea` |
| 官方交付 | `C:/Users/admin38/.orca/bots/workflow-automation-lead/reports/item177-runtime-6dea-stage1-adefb768-abi-evidence`；manifest `stage1-tentative-manifest.json` 115,135 bytes，SHA-256 `5f11bf019fd229a17986824ebbca1cb5b832c89bd2848e8e31527c96c5ab9945` |
| 固定结论 | **PRELIMINARY_ABI_ONLY / NOT_READY**；adapter **NOT_BOUND**；actor **NOT_ENROLLED_STAGE1_PRELIMINARY**；execution_ready=false；a74_execution_allowed=false；不是 FINAL_READY_BOUND |
| 当前 A74 / Owner Item256 | **NOT_RUN/UNVERIFIED（0 执行 / 0 PASS / 0 FAIL / NOT_RUN 74 / BLOCKED 0）**；Owner 已接受当前无专用 QA SID/非导出 CNG key/管理 key/registry 资源；不 production enroll、不伪造 actor/READY_BOUND/seam、不再向 Owner 索要或等待 |
| 规范边界 | corrected freeze `6dea75f225b86252130b02be914828727a85187a / 51632f327fa57d524b8c77ea8644e310954906c1 / tag object 35c0b5b3387232746beeb76cb205cac3ca1d7cda` 未改；A-KEY-011 OPEN；R3 draft v0.1 仍 DRAFT/非冻结/非 norm；B14 DEFERRED/NOT_RUN 无 seams、C5 未测/BLOCKED、非 A 未测 19；formal independent_qa_signoff PENDING_NOT_SIGNED |
| 本轮边界 | 仅读取 exact Git 对象/隔离 clone/官方交付与 QA 自有工具；未导入/执行候选 runtime，未写 adapter，未运行 A74/B/C/fault/cutpoint/schedule/seam，未改候选/冻结/官方交付/旧报告，未 push |
| 声明 | 无 READY_BOUND、runtime、A74、all-93、full runtime、H0、product、release、认证、API37、真实设备 PASS；不继承 cfc；candidate local tests/worker logs 不是 QA 证据 |

机器证据：[runtime-preliminary-abi-adefb768.json](evidence/runtime-preliminary-abi-adefb768.json)。

## 1. 输入与独立核对

- 官方 Stage1 report `STAGE1_PRELIMINARY_ABI_REPORT.md`：10,373 bytes，SHA-256 `449d25f0f215ff0e7a58ac56e4936308749c7859b31f5c5045cd31a18fcc783e`；只作为待审候选交付，不替代 QA 独立计算/审查。
- manifest bytes/SHA 独立重算与给定完全一致：115,135 bytes，`5f11bf019fd229a17986824ebbca1cb5b832c89bd2848e8e31527c96c5ab9945`。
- QA 当前分支起点 clean HEAD `50765b46ad443dcf1723c9398fcd94085619123d`。审计在临时隔离 clone 中 checkout exact commit/verified tree/clean，所有源码/AST/wheel/Git 结论来自该 exact 对象；没有使用可变的 runtime worktree 文件作为证据。
- Candidate worktree 与 isolated clone 均 clean；branch 与给定一致。

## 2. Exact Git 身份、祖先、diff 与冻结保护

- HEAD/tree/parent：commit `adefb768af030fe419af85f9df587c78cdd3b5c7`、tree `59f32556608bbd17006a04885c7ae246d4ae160f`、sole parent `68e51b8817cb30355e3166e0328e3d08db0d6559`。
- 完整历史从 root 共 52 commits；从 corrected freeze 到 candidate 为 11 commits（含 freeze），sole-parent 链与 official manifest `ancestry.commits` 的顺序/commit/parent 逐节点一致；freeze 是 ancestor，旧 cfc `cfc731c98b16d58d6773869c263410ffb7d8bf30` 非 ancestor。
- 旧 `9b702281064bf4747878869853aba69d3152eb53` 仅作为 corrected freeze 的唯一父出现在结构历史；不是 runtime 基线/候选身份/被确认对象，不继承其 tree；旧 cfc 未吸收。
- corrected tag ref 解析到 tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda` → commit `6dea75f2…` → tree `51632f…`；未移动/改写。
- 55/55 protected frozen paths 在 candidate exact tree 的 Git blob SHA-1 与 mode 全部等于 QA profile；mismatch=0、集合不变。
- 相对 freeze：36 changed paths（与 manifest `delta_from_freeze.changed_files` 一致），diff bytes=843,355、SHA-256 `54543e8286f0afc00c32d1b7801c4fe146df6e9b16a60edcab2d783acbd14179`；无 protected path/QA ownership path 变更。
- 相对 68e：19 changed paths（新增 Stage5f actor report、actor_fixture/test_actor_enrollment、m7_actor；修改 bootstrap/consumption/deployment/migration/native/provision/revisions/transport 等；workflow.py 未修改）；diff 范围与源码审查只读核对。
- `git diff --check 68e..adefb` rc=0、空输出；`git diff --check freeze..adefb` rc=0、空输出；68e 报告指出的两个尾部空行已清理。

## 3. 三归档独立重建、成员与 wheel/import closure

使用 exact commit `adefb768…` 在隔离 clone 中以 `git -c core.autocrlf=false archive` 独立重建 raw/prefixed TAR 与 Git ZIP，未采信 worker 重建日志：

| 归档 | bytes | SHA-256 | 独立重建/交付/清单一致 | 成员 |
|---|---:|---|---|---|
| raw.tar | 4,136,960 | `f57dfadd8ffb6b473b8862939f72ec4f3244dc12b4cff99cd8f1a5129ab9eee7` | true | 99 regular files + 11 directories |
| prefixed.tar | 4,136,960 | `d1cff037a0775c7b52d6583c7f92789b4c7d2635bed8e0c11cd8539e1c5ceab8` | true | 99 regular files + 11 directories；prefix `adbflow-r2-runtime-adefb768af030fe419af85f9df587c78cdd3b5c7/` |
| git.zip | 870,546 | `d50794046671c0fd44a1546386375b4eda4203ff08e9b728e3649db7be83e78b` | true | 99 regular files + 12 directory entries |

- 99 个 regular member 在 raw TAR、prefixed TAR、Git ZIP 解包 bytes 与 `git cat-file blob` 逐件相等：mismatch_raw_pref=0、mismatch_raw_zip=0、mismatch_git_blobs=0。
- 安全解包：实际落盘在 QA 临时隔离目录，99 个 regular files、symlinks=0；无绝对路径、`..`、反斜杠、非法/特殊成员（非 regular/dir）、重复 member、加密 ZIP、坏 CRC；TAR 无 symlink/hardlink/设备/FIFO。全部 110 个 TAR member 的 PAX 仅含 `comment=adefb768…` Git commit 头，无 path/link override 或未知 key。
- `member-hashes.tsv` 27,870 bytes / SHA-256 `37e0f6fe0c85755d92720a8862849f380b2459b154c08fe361cb80e239a8af70`；99 数据行，path/bytes/Git blob SHA-1/mode/三归档 SHA-256 逐行核对 mismatch=0。
- 文本/换行核对：99 个文件均可严格 UTF-8 解码；含 CR=0、含 NUL=0；98 个非空文本以单个 LF 结尾，唯一无 LF 文件为 0-byte `tests/__init__.py`（空文件，不是缺尾换行）；无 CRLF/CR0 污染。
- 官方交付 `delivery_files` 中 raw/prefixed/zip/member TSV/ABI docs/import inventory 6 项 bytes/SHA 均与交付文件实测一致；manifest 引用的 ABI/object inventories 文件存在且 hash 匹配。
- Wheel `adbflow-1.0.0-py3-none-any.whl`：327,758 bytes，SHA-256 `afa0d105208dc7de5b72acf603dda397b9a0b8127b9b6d76eaaaeed89c1b38ef`；36 members、36 RECORD rows、RECORD hash/长度 mismatch=0。33 个 `adbflow/` payload（29 Python + 4 JSON）全部与 exact Git blob 相等；3 个 dist-info metadata/RECORD/WHEEL。
- import closure 29 modules：13 `PRODUCTION_PUBLIC`、5 `PRODUCTION_PROTECTED`、11 `INTERNAL_RUNTIME`；29/29 source SHA-256 与 exact Git blob 相等。Wheel/import closure/24 个 declared entries 不含 `runtime-tests`、`recovery_child`、`lock_child`、`test_r2_runtime`、`actor_fixture`、`test_actor_enrollment`、test-only CONFIG_ROOT 或 B/C 运行入口。
- 关键模块角色/哈希（来自 exact import closure）：`m7_actor` INTERNAL_RUNTIME `be388977…`；`m7_deployment` PRODUCTION_PROTECTED `1397d63c…`；`transport` PRODUCTION_PUBLIC `af58d55c…`；`workflow` PRODUCTION_PUBLIC `00f6a268…`；`locking` INTERNAL_RUNTIME `7004ed77…`；`m7_provision`/`m7_bootstrap`/`m7_migration_r2` 为 PRODUCTION_PROTECTED。

## 4. QA 独立 validate_manifest 与 preflight dry-run

实际执行（QA-only，不写 adapter、不运行 runtime）：

- `runtime_candidate_delivery.validate_manifest(official manifest)`：**0 errors**。manifest bytes 115,135、SHA 与官方声明一致；`delivery_stage=STAGE1_TENTATIVE_EXACT_MANIFEST`、`delivery_status=DELIVERED_FOR_QA_PRELIMINARY_PREFLIGHT`、`stage2_actor_enrollment_ref=null`；candidate_self_report 的 qa_pass/environment_ready/actor_enrollment/independent_qa/all_93_or_full_runtime/self_claims 全 false；`abi_stability` 明确 Stage1 stable ABI、候选不交 QA adapter、breaking ABI change 需新 Stage1 manifest；unfrozen_extensions 五项保持 NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE 且所有 waiver/claim=false。**结构 0 error 不等于 ABI/边界/执行 PASS。**
- `item249_gate.preflight_v2(official manifest, isolated exact clone, delivery_root=official delivery dir, no reviewer/adapter_spec/output_path)`真实结果：
  - status `PRELIMINARY_ABI_ONLY`；readiness `NOT_READY`；execution_ready=false；a74_execution_allowed=false；
  - phase `STAGE1_PRELIMINARY_ABI_PREFLIGHT`；actor_enrollment_status `NOT_ENROLLED_STAGE1_PRELIMINARY`；stage2_actor_enrollment=null；
  - adapter `NOT_BOUND`，adapter_spec=null；result_scope `PREFLIGHT_ONLY_NO_RUNTIME_TESTS_NO_A74_RESULTS`；runtime_execution_performed=false；
  - current_a74 `{PASS:0,FAIL:0,NOT_RUN:74,BLOCKED:0}`；
  - checks：FREEZE/CANDIDATE/ANCESTRY/FROZEN_BLOB/DELTA/ARCHIVE/MEMBER_SAFE_UNPACK/A74_NOT_RUN 为 PASS；ABI 静态、production injection、local evidence 因 dry-run 不提供 reviewer 保持 NOT_RUN；QA_ADAPTER_BINDING=BLOCKED/NOT_BOUND。
- 说明：QA dry-run 不把人工 static 结论伪装成 PASS；本报告另行逐项给手工静态 findings，且因为发现 residual blockers，整体仍 NOT_READY。
- **QA 自有工具 bug（不是 candidate defect）**：`qa/m7_v21/item249_gate.py:471-477` 写 output_path 时使用反向 `target.replace(temp_target)`，独立源码核对确认；本轮调用不带 output_path，返回 record 由 QA 证据脚本处理；未改任何既有 QA 工具或已提交报告。

## 5. 68e blocker 复核（独立源码/AST/wheel 证据，不以 worker 报告代替）

| 68e blocker / 检查 | QA 状态 | 独立发现与证据 | 残余 |
|---|---|---|---|
| **STAGE1-BLOCKER-01** Owner-only QA actor/Stage2 | **PARTIAL** | `m7_actor.py` 已实现 v2 domain `adbflow.authorization.actor_binding.v2\x00`、strict task regex、backup/source/deployment domains、multi-entry registry/all siblings/unique active role/task/actor 检查，m7 测试覆盖 TEST_ONLY QA roles；manifest 诚实保持 actor NOT_ENROLLED、Stage2 null。 | 生产 compiled pin 仍为单一 `STATE_ROOT_OWNER` ISSUER/current-SID（owner registry 独立计算 836 bytes SHA `f9bd9024…`，1 entry）；`ProtectedActorResolver` QA 分支只在 `fixture_only=True` + `fixture_qa_material` 时启用，非 fixture 生产路径回落 Owner binding。没有生产 QA SID/CNG/trust-admin/registry 或 production QA material 路径；Item256 已接受此限制，A-KEY-011 仍 OPEN。 |
| **STAGE1-BLOCKER-02** mutable CONFIG_ROOT/测试 root override | **PARTIAL** | 29 production modules 的 AST/大小写敏感源码扫描无 `CONFIG_ROOT`；`compiled_config_root()` 无参数重算 fixed known-folder root，`load_compiled_deployment()` 无参数，registry read 保留 root-confined/no-follow/ACL/regular/hardlink 检查。 | **新引入的 fixture bypass**：`m7_deployment.py` 新增 `fixture_only/fixture_qa_material` 并在 `validate_compiled_deployment` 绕过 compiled registry 常量（约 55-95 行），且该代码在 production import closure/wheel；`m7_actor.ProtectedActorResolver(..., config_root=None)` 接受 override（379-389 行）。`runtime-tests/recovery_child.py:16` 仍赋值 `m7_deployment.load_compiled_deployment = lambda …`，`test_r2_runtime.py:199-204` 仍 `mock.patch` 该 production global。helper 文件不在 wheel 并不能消除 production 内的 fixture 分支/可 patch 面。 |
| **STAGE1-BLOCKER-03** SubprocessAdbTransport/AdbFlowService injection | **PARTIAL** | 68e 的 `SubprocessAdbTransport(program, leading_args, required_hash=None)` 已改为 `__init__(self, *, clock=None)`；实例固定 `WINDOWS_ADB_PATH`、`PINNED_ADB_SHA256`、empty leading args；`verify_trust` 去掉 `required_hash is None` bypass，`run_host/run_device -> _run` 每次 Popen 前验证固定 path 与 binary SHA；`production_transport()` 零参数构造；wheel/import closure 无 fake executable helper。 | **PUBLIC_ADBFLOW_SERVICE 仍公开接受 `transport: AdbTransport`**（`workflow.py:86-108`，manifest public entry）；`runtime-tests/test_r2_runtime.py:1358-1361` 仍向 `AdbFlowService` 注入 fake transport。生产 CLI `build_production_service()`虽用固定 `production_transport()`，但 caller injection surface 未移除。`_program/_leading_args/_required_hash` 仍为可变实例属性，`set_popen_admission/set_popen_resume_commit` 仍是公开 setter；`_leading_args` 未在 `verify_trust`核对。 |
| **STAGE1-BLOCKER-04** internal-only primitives/protected ABI | **PARTIAL** | `TRUST_CONSUMPTION_R2`、`NATIVE_PAIR_STORE`、`REVISION_STORE`、`FACT_INDEX` 均不在 public/protected entries，import closure 标 `INTERNAL_RUNTIME`（11 internal modules）；protected 方法参数主要为 intent_id/request/confirm/now/action/backup_manifest_raw，无 raw K/raw ledger/authority flags/callback；raw_k/key_material 参数扫描 0 命中。 | `DEPLOYMENT_LOADER` 仍在 `protected_entries`（entry_api `adbflow.protected.deployment.v1`），模块 `m7_deployment`仍标 `PRODUCTION_PROTECTED`；其签名含 `validate_compiled_deployment(deployment: CompiledDeployment)`，fixture-only 调用者可构造替代 deployment。`AUTHORIZED_LEGACY_MIGRATION` 仍接收 `backup_manifest_raw: bytes`（不是 raw K，但为 R3 前 provisional 输入）。`pop_cleanup_faults/_cleanup_faults/_record_release_failure` 仍在 internal `locking.py`/`workflow.py:510`，只记录真实 lock-release failure、无 injection setter，且不在 protected entries；名称仍易误读为 fault seam，建议更名。 |
| **STAGE1-BLOCKER-05** bootstrap/migration observation closed redacted DTO | **PARTIAL** | 已新增并声明 `KeyFreeBootstrapDisposition.inspect_state` 与 `AuthorizedLegacyMigrationR2.inspect_state`，分别在 manifest protected_entries/ABI docs 中出现；返回固定 literal keys（phase/revision/previous pin/planned-result pins/artifact presence+len+SHA/terminal/consumption 等），不含 raw K/output_ref/device_ref/private paths。AST 静态核对 inspect_state 本身不调用 CanonicalLockManager.acquire/acquire_key；bootstrap inspect_state 的递归 class-method call graph 无 mutation API。 | 未在 `contract_v2.schema.json` 或 ABI schema 文件中发现 `KEY_FREE_BOOTSTRAP_DISPOSITION_OBSERVATION`/`PROTECTED_LEGACY_MIGRATION_OBSERVATION` 的正式 machine schema（只在源码 literal 和 local test 出现）；manifest `CLOSED_SCHEMA_REF`只是文字。未按架构处置提供 QA-owned disposable root 的 external declared paths/roles/readonly/no-follow/no-write/no-repair/redaction 机器映射，而是新增 protected query API。更关键：migration `inspect_state -> _reconstruct -> m7_consumption_r2.prepare_migration`，后者在 approval evidence 缺失时调用 `atomic_bytes_new`（143-176 行）；inspect_state 的 prefetch 不是无锁原子保证，因此“no-write/no-repair”在竞争条件下不是静态保证。Stage3 observation 仍 NOT_RUN/UNVERIFIED。 |
| **STAGE1-BLOCKER-06** normative extensions / Owner trusted backup | **OPEN** | manifest 诚实保持 owner-only pin、A-KEY-011 OPEN、durable backup/migration verifier OPEN、完整 21-field protected public result/machine-wide single pending 未声称；unfrozen_extensions 五项 false/no waiver。 | Owner Item255 R3 draft v0.1 仍 DRAFT/非冻结/非 norm；QA 16/16 parity vectors/45 ambiguity feedback 不改 norm/runtime。Item256 接受无真实 QA 资源；最终 task-bound A74 NOT_RUN/UNVERIFIED、0 执行/0 PASS、不是技术 PASS/waiver；不得由 6dea 或草案背书。 |
| **STAGE1-BLOCKER-07** trailing whitespace/diff-check | **CLOSED** | 相对 68e 与 freeze 的 `git diff --check` 均 rc=0、空输出；两个 doc 的尾部空行修复已被独立 diff 确认。 | 无；但该 whitespace 修复不消除上述 ABI/boundary 残余。 |
| **HELPER_FILES / WHEEL / IMPORT CLOSURE EXCLUSION** | **CLOSED（仅文件排除）** | wheel 36 members、import closure 29 modules 无 `runtime-tests/recovery_child/lock_child/test_r2_runtime/actor_fixture/test_actor_enrollment`；manifest local_evidence_only_paths 与 production closure 分离；wheel payload 与 exact Git blobs 一致。 | helper 文件排除成功，但 production `m7_deployment/m7_actor` 中仍有 fixture-only bypass 代码，且 helpers 仍 monkeypatch production loader（见 blocker-02）。 |
| **TEST-ONLY BYPASS REMOVAL** | **OPEN/PARTIAL** | 没有 mutable `CONFIG_ROOT` global；无 helper 文件进 wheel。 | `fixture_only/fixture_qa_material` production branch、`ProtectedActorResolver(config_root=)` override、`AdbFlowService(transport=)` injection 与 production loader monkeypatchability 仍在；不符合“无测试 seam 进 production wheel/QA 入口”的最终目标。 |

## 6. Static boundary、测试 helper 与新增 regression 细节

- production 29 modules/whole wheel 中，大小写敏感 `CONFIG_ROOT` global=0；fault_inject/cutpoint/kill_after/schedule_inject/test_hook/test_seam/M7QA token=0；recovery_child/lock_child/test_r2_runtime import token=0；`raw_k/key_material/raw_key`参数 token=0；`required_hash=None`=0。`os.environ` 唯一命中 `transport.py:89` 的 `safe_child_env` 白名单（仅枚举固定 OS 变量；无 executable/path/digest/fault selector）。这是正向证据。
- 但静态扫描同时发现 `m7_deployment.py`20+ 处 `fixture_only/fixture_qa_material` 相关命中、`m7_actor.py` 多处 `fixture_only` 分支，均在 exact Git blobs 与 wheel payload；因此 manifest `injection_boundary.production_test_hook_or_seam=false` 的 blanket claim 不能独立确认。
- `m7_deployment.py`：`CONFIG_ROOT` global 删除，`compiled_config_root()`/`load_compiled_deployment()`零参数、fixed root；但 `CompiledDeployment`新增 fixture fields，`validate_compiled_deployment`有 fixture pin bypass；`_load_registry_at_root(root)`仍是可控 path helper（虽注释 internal），test helper 修改/替换 loader 后用它。
- `m7_actor.py`: 内部 resolver multi-entry/schema parity 真实存在，但 `ProtectedActorResolver.resolve` 生产非 fixture 分支只选择 Owner，QA material 依赖 fixture_only; `ProtectedActorResolver(config_root=)` override 是额外 production seam。
- `SubprocessAdbTransport` 固定 program/hash 与每次 `verify_trust` 是实质修复；但 `AdbFlowService(transport=)` 公共构造仍允许 fake transport，且 `workflow.py` 未出现在 68e→adefb 19-file diff，说明注入面未改。
- `pop_cleanup_faults`、`_cleanup_faults`、`_record_release_failure` 均只在 internal `locking.py`/`workflow.py`的释放失败观测中使用；没有用于注入的 setter/controller 命中也未列入 protected_entries。它们不应被误报为 fault seam，但名称“faults”建议改为 release-failure observations 并保持 internal。
- 候选人本地测试/worker logs（含 60 tests OK/compile/contract-validator）虽然官方报告提供，本轮 QA 不执行也不计为 PASS；仅本地证据，不能替代独立 QA/真实 OS 资源测试。未发现新的 cfc 吸收、B/C runtime entry、冻结保护文件修改或 contract protected path 修改。

## 7. ABI/known limitations 审核

- manifest 结构 schema 校验 0 errors；20 public entries 与 4 protected entries 均含完整 ABI review 字段；24/24 declared module/symbol/class/method 在 exact source AST 中存在（AST parse 29 modules 成功；只做静态解析）。
- 公开入口仍为 15 CLI + 5 PUBLIC_PYTHON composition；protected 4 entries 如上。`PUBLIC_ADBFLOW_SERVICE`公开 transport 参数、`DEPLOYMENT_LOADER` protected 暴露 `validate_compiled_deployment` 是 ABI/边界残余。
- ABI 声明的调用顺序、异常/退出码、actor/范围与 limitations 诚实标注 Owner-only/Stage2 unavailable/A-KEY-011/backup migration extension；但 known_limitations 没有披露 `m7_deployment.fixture_only` production branch、`ProtectedActorResolver(config_root=)` override、`AdbFlowService(transport=)` injection、`DEPLOYMENT_LOADER` abnormal exposure 或 observation DTO schema 缺口。这些应在下一次 Stage1 修订中明确。
- Owner Item256 限制成立：无专用 QA SID/profile、非导出 CNG ECDSA P-256 key、Owner trust-admin key/controlled registry，不得 production enroll/伪造 actor/READY_BOUND；task-bound QA actor 相关最终 A74 保持 NOT_RUN/UNVERIFIED。Owner Item255 R3 draft v0.1 只是草案/非 norm；A-KEY-011 仍 OPEN，不得以草案/6dea/候选 local test 宣称通过或 waiver。
- 建议收敛（只反馈，本轮不改 candidate）：①移除 production m7_deployment 的 fixture_only/fixture_qa_material 分支与暴露的 validate_compiled_deployment caller deployment，只保留 fixed zero-arg loader；②把 test fixture loader/patch helper 移出 production import closure/wheel，或采用 QA-only external wrapper；③从 public AdbFlowService 移除 transport 参数，保留 CLI fixed production_transport，另设确实不发布的 QA 组合层；④发布 observation DTO machine schemas 与 external read-only path/role/no-write/no-repair rules，并显式 create=False 防护；⑤保持 Item256/A-KEY-011/R3 规则边界。修改任一项都会改变 commit/tree/wheel/archive/manifest，必须产生新 Stage1 exact candidate/review。

## 8. Current counts / NOT_RUN / 未验证

- A74：**PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0**；依赖 task-bound QA actor 的最终 A74 = **NOT_RUN/UNVERIFIED**（Owner Item256 接受无资源，0 执行 0 PASS，不是技术 PASS/waiver）。
- B14：DEFERRED_BY_OWNER/NOT_RUN；模拟批准撤回；无 fault/cutpoint/seam；C5：资源不可用/未测/BLOCKED；非 A 未测 19；总 93 PASS 0/NOT_RUN 88/BLOCKED 5。
- formal `independent_qa_signoff=PENDING_NOT_SIGNED`；无 READY_BOUND/A74/runtime/H0/product/release/认证/API37/真实设备 PASS；不继承 cfc；corrected freeze 6dea/tree/tag 未改。
- NOT_RUN/NOT_VERIFIED：候选 runtime 导入/执行、A74/B/C、QA adapter、真实 Windows ACL/ADS/reparse/junction/hardlink/TOCTOU/OS kill、真实介质/flush/断电/ENOSPC/storage reorder/C5、真实 QA principal/CNG/trust-admin/registry、A-KEY-011 proof-source upgrade、R3 trusted backup/durable verifier/32-field migration crosswalk、任何 final READY_BOUND。候选 worker 本地测试日志未被 QA 执行或采信为 QA PASS。

**固定结论**：本轮只读 preliminary 静态 ABI preflight 已完成 exact identity/ancestor/diff/55 protected blob/三归档/member hash/wheel/import closure/struct manifest/preflight dry-run 验证，三归档与结构值一致，但**不能把 68e blockers 宣布全部 CLOSED**：五个主要 blocker 仍 PARTIAL，A-KEY-011/新契约 OPEN，helper 文件虽从 wheel/import closure 排除但 fixture-only production bypass、AdbFlowService transport caller injection、DEPLOYMENT_LOADER 仍 protected、observation schema/no-write保证与 monkeypatch 面仍存在。候选保持 **PRELIMINARY_ABI_ONLY / NOT_READY**，adapter **NOT_BOUND**，actor **NOT_ENROLLED**，A74 **NOT_RUN/UNVERIFIED**；本报告/证据不是 READY_BOUND 或 runtime PASS，未执行候选/未写 adapter/未 push。
