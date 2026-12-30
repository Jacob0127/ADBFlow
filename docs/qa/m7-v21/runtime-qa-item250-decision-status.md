# Item250：Item249 架构最终裁定落账与 A-only 三阶段门状态

> **历史/引用提示（Item254）**：本文件及 `item250_status.json` 是 Item249 的 1.0 宽松 Stage2 骨架快照，保留作为历史/引用；其中“Stage1 未收到”、旧 `VERIFIED` proof/1.0 字段等表述已被 Item252 官方 Stage1 preliminary 与 Item253 joint addendum v1/schema 1.1 更新。当前状态见 `runtime-qa-item254-status.md`、`item254_status.json`，actor 规则见 `runtime-qa-item253-joint-addendum-ratification.md` 与 `item253-scope-errata-and-extension-register.md`。任何旧 1.0 Stage2 文本不再作为当前可执行证明格式。

| 项 | 值 |
|---|---|
| 状态 | **A_ONLY_THREE_STAGE_GATE_IMPLEMENTED_WAITING_STAGE1_STABLE_ABI_TENTATIVE_MANIFEST** |
| 裁定来源 | 架构 Item249 最终裁定，经 QA task_e4cff70e28c2 / dispatch ctx_f1b37ac8b206 handoff（2026-12-30）；外部 Item249 全文未在 QA worktree/可读 Orca 索引提供，按 handoff 精确落账 |
| QA 分支 / 起点 clean HEAD | `qa/adbflow-v21-m7-runtime-qa-178` / `7804f33f14b93d61615968d0f54a20ef293295b2` |
| 权威 corrected freeze（未改） | `6dea75f225b86252130b02be914828727a85187a` / tree `51632f327fa57d524b8c77ea8644e310954906c1`；adbflow-phase1-v2-hardened-r2 / 2.2；tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda`；APPROVED_FROZEN_AUTHORITATIVE；non-GPG；independent QA signoff 仍 **PENDING_NOT_SIGNED** |
| 当前阶段 | STAGE0_NO_QA_READY_CANDIDATE；Stage1 stable ABI/tentative manifest 未收到；Stage2 addendum 未形成；Stage3 QA-only adapter 未写、未 bound、未 FINAL_READY_BOUND |
| Runtime 候选 | QA-ready=false；exact commit/tree=null；manifest/addendum/preflight SHA-256=null |
| A74 当前 | **PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0**；runtime/A74 tests executed=0 |
| B14 / C5 / 合计 | B14 DEFERRED_BY_OWNER/NOT_RUN（模拟批准撤回、无 seams）；C5 UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED；未测 19；总 93 PASS 0 / NOT_RUN 88 / BLOCKED 5 |
| 声明 | 无 all-93/full runtime/H0/产品/release/认证/API37/真机/设备 PASS；cfc 不继承；本轮未写/运行 adapter、runtime、B/C、fault/cutpoint/seams；未 push |
| QA-only selftest | `py -3.14 -B -m qa.m7_v21.runtime_delivery_selftest`：**58/58 PASS，rc=0**；scope HARNESS_SELF_TEST；仅临时 OS Git fixture，不运行 runtime；证据 `docs/qa/m7-v21/evidence/runtime-qa-item250-three-stage-selftest.json` |

机器状态：[`qa/m7_v21/item250_status.json`](../../../qa/m7_v21/item250_status.json)；三阶段裁定 profile：[`qa/m7_v21/item249_architecture_ruling.json`](../../../qa/m7_v21/item249_architecture_ruling.json)；新外延跟踪：[`qa/m7_v21/item249_new_contract_extensions.json`](../../../qa/m7_v21/item249_new_contract_extensions.json)；Stage2 addendum schema：[`runtime_actor_enrollment.schema.json`](../../../qa/m7_v21/runtime_actor_enrollment.schema.json)；人类交付/预检契约：[`runtime-a-only-candidate-delivery-contract.md`](runtime-a-only-candidate-delivery-contract.md)。

## 1. Item249 封闭三阶段状态（已精确落入 schema/validator/状态机）

| 阶段 | 允许输入/动作 | 机器结果（强制） |
|---|---|---|
| Stage1 stable ABI + tentative exact manifest | candidate 交稳定 ABI 与 tentative exact manifest；candidate 不需提供 QA adapter 源码/hash（schema 强制 candidate_supplies_qa_adapter_source_or_hash=false）；QA 可做 preliminary ABI preflight | 只可 `status/readiness=PRELIMINARY_ABI_ONLY / NOT_READY`、`adapter_binding_status=NOT_BOUND`、`execution_ready=false`、`a74_execution_allowed=false`、`actor_enrollment_status=NOT_ENROLLED_STAGE1_PRELIMINARY`、`stage2_actor_enrollment=null`、A74 0/0/74/0；不得变成 BOUND/READY/FINAL_READY_BOUND；旧 READY_FOR_A_ONLY 已废止 |
| Stage2 protected-trust-boundary actor enrollment addendum + final compiled pin build | 必须 QA+ARCHITECTURE 在 `INDEPENDENT_PROTECTED_TRUST_BOUNDARY`签 addendum，并把 QA registry entry、AUTHORIZED_QA_HARNESS_OPERATOR 与 compiled pin 编入最终 production build | 缺 addendum_id/digest 生成与 VERIFIED proof/task_<hex>+anchor/lifecycle/撤销轮换/QA registry entry/compiled pin 注入点/final_build_identity/final manifest core 任一即 reject；owner_only_pin_used=true、owner_only_pin_can_satisfy_stage2=true、qa_actor_kind=CURRENT_OWNER 或 owner-only pin 冒充 QA actor 一律拒绝。Owner-only pin 只证 CURRENT_OWNER readiness |
| Stage3 QA-only adapter + FINAL_READY_BOUND | 仅按 stable ABI 写 QA-only real-subprocess adapter；最终 exact candidate 必须与 Stage2 addendum/compiled pin/final build/manifest core/三归档精确一致；QA 静态 ABI/无注入/local evidence exclusion 审查 PASS，12 项 preflight checks PASS，adapter BOUND | 缺 addendum/QA 审查/adapter BOUND 仅 `PREFLIGHT_BLOCKED / NOT_READY / execution_ready=false / A74 forbidden`；全通过才 `FINAL_READY_BOUND / readiness_status=FINAL_READY_BOUND / execution_ready=true / a74_execution_allowed=true / actor_enrollment_status=VERIFIED_STAGE2_ENROLLED_FINAL_BUILD`；preflight 永不运行 runtime/A74 |

**Stage2 后变化失效：** manifest core SHA-256 绑定规则=“把 final manifest 的 stage2_actor_enrollment_ref.addendum_sha256 置 null 后 compact UTF-8 sorted JSON 的 SHA-256”；build_identity 绑定 candidate commit/tree、wheel/package inventory digest、三归档 raw/prefixed/zip SHA-256 与 archive set digest。源码、wheel/package、archive、manifest 或 blob identity 任一变化，旧 addendum/preflight 立即失效，须新 exact final candidate/new hash/new manifest/new addendum；禁止对既存 compiled pin 动态晚入网保留旧 hash。

## 2. External-kill 边界与 A74 合法映射

- candidate 禁止 fault/cutpoint/kill-after-N/env/CLI/config seam 或任何测试注入入口；candidate 本地真实子进程重启/self-test 仅且只能是 LOCAL_EVIDENCE_ONLY。
- recovery_child 与 test-only CONFIG_ROOT 不得进入 production wheel/import closure 或 QA entry；manifest `injection_boundary` 新增强制 false/true 声明、`local_evidence_only_paths` 与静态扫描；preflight 新增第 12 项 `LOCAL_EVIDENCE_AND_TEST_ONLY_IMPORT_EXCLUSION`，对 production import closure/wheel/QA entry/signature 中 recovery_child/config_root/kill_after/fault/cutpoint/seam/test hook 等显式拒绝。
- QA-only adapter 仅 Stage3 可对 QA 自有一次性候选进程执行独立 OS 进程死亡动作：启动并记录 PID/退出状态、外部观察 journal/pin/pointer、QA 独立终止、fresh 进程调用声明 public/protected recovery ABI；evidence tag 固定为 `QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY`。
- A74 合法映射仅两项：**E-LOCK-010**（process-death 锁/恢复状态机）与 **D-FS-011**（仅作为真实 temp/O_EXCL/fsync/rename 观察之外的 process-death 观察，不证内部微切点/物理耐久）。其余所有 A74 case external kill allowed=false；不得把 external kill 硬塞到其它 A 项。
- 该动作只证 process-death recovery 状态机；不标/不计 B14 simulation、B14 coverage、C5 coverage、REAL_POWER_LOSS、REAL_WINDOWS_ENOSPC/quota、硬盘 cache/flush 物理耐久、storage reorder 或内部 microcutpoint。若确定性内部微切点命中被要求，未命中保持 NOT_RUN/BLOCKED，并需新的 Owner 授权/隔离基础设施/新契约或联合 addendum；不属于当前 B14 deferred，禁止新增 kill-after-N/fault/cutpoint。
- evidence schema/validator：result `qa_os_action_tags` 仅允许 `QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY`，仅 E-LOCK-010/D-FS-011 可带；必须带 `qa_external_os_process_death_recovery` 结构（performed_by=QA_ONLY_ADAPTER_STAGE3、process started、PID/exit status、external OS termination、recovery ABI called、candidate hook/seam used=false、B14/C5 evidence=false、proves_only_process_death_recovery_state_machine=true、power-loss/ENOSPC/durability/reorder/internal microcutpoint claimed=false）；其它 A case、B/C 结果、没有 tag 却称 external termination、或出现禁止覆盖声明均拒绝。

## 3. 新外延：必须新契约或联合 addendum，不得用 6dea 背书

| Extension | 状态 | 6dea 是否足够 / 是否 waiver |
|---|---|---|
| BACKUP_MANIFEST_AND_DURABLE_VERIFIER_FORMAT | NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE | 否 / 否 |
| ROLLBACK_WORDING | NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE | 否 / 否 |
| COMPLETE_21_FIELD_PROTECTED_PUBLIC_RESULT | NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE | 否 / 否 |
| MACHINE_WIDE_SINGLE_PENDING | NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE | 否 / 否 |
| QA_ACTOR_ENROLLMENT_RULES | NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE | 否 / 否；Stage2 joint addendum/protected trust boundary 为门禁，任何超冻结规则须新契约/联合 addendum |

冻结 6dea75f2 不得被静默外推、不得为 runtime 违约背书；新外延未形成新契约/addendum 前不得据此声称 runtime 满足或 waiver 既有违约。manifest `unfrozen_extensions`、preflight `unfrozen_extensions`、evidence actual/evidence 中任何 satisfied_by_6dea=true、waiver/cleared=true 或肯定式 SATISFIED_BY_6DEA/WAIVED_BY_6DEA 声明均被 schema/validator 拒绝。

## 4. 已修改/新增文件与校验实现

- 新增：`item249_architecture_ruling.json`（三阶段状态、封闭转换、actor 入网字段、external-kill 边界、新外延）；`item249_new_contract_extensions.json`（五项独立跟踪）；`runtime_actor_enrollment.schema.json`（Stage2 protected-trust-boundary addendum）；`item249_gate.py`（manifest extension/test-only 扫描、addendum cross-field 验证、build identity/manifest core、Stage1/Stage3 closed preflight 语义）；`item250_status.json` / `runtime-qa-item250-decision-status.md` / `evidence/runtime-qa-item250-three-stage-selftest.json`。
- 更新：`runtime_candidate_delivery.schema.json`（delivery_stage、delivery_status 二分、abi_stability、stage2_actor_enrollment_ref、unfrozen_extensions、external kill/local evidence 声明）；`runtime_candidate_delivery.template.json`（三阶段模板与说明）；`runtime_candidate_preflight.schema.json`（PRELIMINARY_ABI_ONLY/NOT_READY/NOT_BOUND vs FINAL_READY_BOUND/BOUND；Stage2 summary、12 项 checks、local exclusion、unfrozen ext）；`runtime_candidate_delivery.py`（委托 item249_gate 三阶段 preflight、schema v2、test-only 拒绝）；`evidence.schema.json`（FINAL_READY_BOUND + actor addendum/pin binding、qa_os_action_tags、新 evidence 字段）；`a_only_evidence.py`（Stage2 binding、external kill tag/结构/禁止覆盖/新外延 waiver 语义）；`a_only_binding_profile.json`（三阶段/74 项 external kill 映射/E-LOCK-010 & D-FS-011 only）；`runtime_delivery_selftest.py`（58 项）；`owner_final_status_selftest.py`（新证据字段）；`README.md`、`runtime-qa-plan.md` 第 11 节历史标注 + 第 12 节、`runtime-a-only-candidate-delivery-contract.md`（三阶段当前口径）；Item245 状态文档/JSON 标为 commit 7804f33 的历史快照。
- 未改：corrected freeze 6dea75f2（commit/tree/tag/object/旧 tag）、生产 runtime/candidate、旧评估/旧 cfc 证据/旧 Item245 selftest evidence 原字节；未写 QA adapter，未运行 runtime/A74/B/C/fault/cutpoint/seams，未 push。

## 5. 实际 QA-only 自我验证（58/58 PASS，rc=0）

命令：`py -3.14 -B -m qa.m7_v21.runtime_delivery_selftest --output docs/qa/m7-v21/evidence/runtime-qa-item250-three-stage-selftest.json`。该 selftest 在 OS 临时目录构建一次性 Git fixture（Stage1 branch commit + final branch commit + 临时 addendum/归档），只验证 QA-only schema/validator/preflight 状态机；不写 adapter、不导入或启动候选、不运行 runtime/A74/B/C/fault/cutpoint/seam。

覆盖的显式负例：Stage1 不能 READY/BOUND（含旧 READY_FOR_A_ONLY 枚举拒）；Stage2 addendum 缺 ID/digest generation/proof/task-anchor/lifecycle/revocation-rotation/pin-injection/final-build/manifest core 任一即拒；owner-only pin 冒充 QA task-bound actor 拒；Stage2 后 manifest 内容变化、candidate tree/wheel inventory/三归档变化使旧 preflight 失效；Stage3 无 QA 静态审查/adapter BOUND 只能 PREFLIGHT_BLOCKED 且 execution_ready=false/A74 禁止；preliminary 证据不能过 REAL A schema/semantic；结果缺 actor addendum hash/pin hash/旧 cfc/旧 9b702/B14/C5 结果/计数膨胀/PASS 无进程/全 74 PASS 提前声明拒；external kill 仅在 E-LOCK-010/D-FS-011 合法，其它 A、B14/C5、REAL_POWER_LOSS/ENOSPC/物理耐久/reorder/B14 覆盖/无 tag 外部终止均拒；recovery_child/config_root/kill_after 进入 production import closure/wheel/QA entry/signature 或 local evidence path 重叠均拒；新外延 satisfied/waived by 6dea 在 manifest/preflight/evidence 均拒；旧冻结 blob 被改/delta 触碰 protected path/archive command 错/缺 virgin protected entry/候选自报 QA PASS/候选自提供 QA adapter 均拒；tampered raw archive 在 preflight 重建时拒。

既有 QA 回归（实际执行）：`owner_final_status_selftest` rc=0、`selftest` rc=0、`harness --mode selftest` rc=0、`resource_selftest` rc=0；旧 cfc evidence 用扩展 evidence schema/validator 复验 schema error=0、validator error=0。

## 6. 当前计数与待 Stage1 事项

- Stage1 待交付：stable ABI + tentative exact manifest（含 `delivery_stage=STAGE1_TENTATIVE_EXACT_MANIFEST`、`abi_stability`、完整 ancestry/delta/frozen blobs、三归档/member hashes、ABI/构造/调用顺序/import closure/wheel 清单、external/local evidence 边界、unfrozen_extensions 声明）。当前无此交付，故 Stage1 preliminary 未开始；A74 全部 NOT_RUN、0 PASS。
- Stage2 待形成：QA/ARCHITECTURE protected-trust-boundary actor enrollment addendum + final compiled pin production build + new final exact manifest；当前未形成，owner-only compiled pin 不能替代。Stage3 待形成：QA-only adapter 只能在 stable ABI 后写，FINAL_READY_BOUND 只能在最终 build/addendum/12 checks/static review/adapter BOUND 后取得；本轮均未做。
- 新外延五项须新契约/联合 addendum 单独跟踪，未形成前不得声称满足或 waiver。current counts：A74 0/0/74/0；B14 14 DEFERRED_BY_OWNER/NOT_RUN；C5 5 BLOCKED；未测 19；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED。

## 7. Item250 轮次文件哈希

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `qa/m7_v21/confirmed_freeze_6dea75f2.json` | 7329 | `93ef7b5a3be8e849a4ebd5fdde860324ec4e6ed8c4e5120fd2ac4f02ab355684` |
| `qa/m7_v21/freeze_6dea75f2_protected_blobs.json` | 10377 | `6731688f486c3a98ebb28fd4abff90146d4b1d6bd727b0c5131139b700654bbe` |
| `qa/m7_v21/item249_architecture_ruling.json` | 9468 | `e7746640ab2369af03284016f52810a9baca7b64737c3fbbf33b7320b6627a2a` |
| `qa/m7_v21/item249_new_contract_extensions.json` | 2986 | `0ffb8b54cff921ff0474dd20881ffd31c1615c48eb87ab420fff8ed553ef203d` |
| `qa/m7_v21/runtime_actor_enrollment.schema.json` | 9355 | `da6244d0de5244865d54fdcf537ce33d6a8e21f4029b3c5cc8f4398e08f8be3b` |
| `qa/m7_v21/runtime_candidate_delivery.schema.json` | 41279 | `a31526f89c96ebfc2599979af8dfd9b914f88303c05db9762481381e0b868e84` |
| `qa/m7_v21/runtime_candidate_delivery.template.json` | 18257 | `716bd11fad8dc97be0377cedf9b39f3fc3e29cc70000c9380136f68947ff8fcb` |
| `qa/m7_v21/runtime_candidate_preflight.schema.json` | 22412 | `b034f633f77b137b732aab586f0c40a93c736bf91d9473aafa7a7ecab3ddd98c` |
| `qa/m7_v21/runtime_candidate_delivery.py` | 48517 | `e46d25b4eae78e279d953fed444c55cf3a42f66563ed5ea1a8b12846bc43ccee` |
| `qa/m7_v21/item249_gate.py` | 40828 | `3b5704618734974b54e1f8f8658d06571f83f8571aadd3cc5ec8335ba76af2b5` |
| `qa/m7_v21/a_only_evidence.py` | 19979 | `64c2011c1a0967f962c423f82e02379e4d42d86525d774369307dfaebb730759` |
| `qa/m7_v21/a_only_binding_profile.json` | 135016 | `45eaff67001f995848a650ef2357a4f05988a01fc73655f7985089f1b88b8432` |
| `qa/m7_v21/evidence.schema.json` | 19782 | `b0aa8190baa07ff729286d610ee35bd67e0d6e72906069c55824190d0df3836e` |
| `qa/m7_v21/owner_final_status.py` | 10301 | `4f69d59b891805cde659323ecfcc0ac8562a119194dc54f34542c325dcbb4a72` |
| `qa/m7_v21/owner_final_status_selftest.py` | 12529 | `ff5ea663cd0387ef86e7ae98211f3b485d0a05dcd7062e972c12be55c6334777` |
| `qa/m7_v21/runtime_delivery_selftest.py` | 64651 | `18aa5ff56b0b0bca761400d0533e9be469b838d3a6f745362f9e2b11e9d69dfe` |
| `qa/m7_v21/README.md` | 13866 | `87c78db26c9e64e6861fb82bc662763a07241eb5a58154c7b0845596e55e8af2` |
| `qa/m7_v21/item245_status.json` | 10404 | `0d9eb600ae674e73df8f6e105271e55721b1ff0b4eb1d045c501fa4891d262e9` |
| `docs/qa/m7-v21/runtime-a-only-candidate-delivery-contract.md` | 39584 | `0d54b7a816475bd2bbaf26b4ab45aed84c465307474f5ddbcd8478a362f86e9b` |
| `docs/qa/m7-v21/runtime-qa-plan.md` | 32648 | `755a2dad4ef3f9601700f40ed9fbfbbe48ceb7cbdc23fe13f6a8e647cd9ce2ba` |
| `docs/qa/m7-v21/runtime-qa-item245-status.md` | 4196 | `0156f24129f2e89e23ee4a8a1ad269bd6677614a9690b0f38925154ed82fa27d` |
| `docs/qa/m7-v21/evidence/runtime-qa-item250-three-stage-selftest.json` | 9730 | `b54e8a87265358ba8f1b59209f5da44fc8caa44f187611209837ce294a7b6ac1` |
| `docs/qa/m7-v21/evidence/runtime-qa-item245-delivery-selftest.json` | 6719 | `2ae130bc6fbd364dc1aef279a9a0b5852178aa0a6ca1ffd58f0114211cfe58f1` |
