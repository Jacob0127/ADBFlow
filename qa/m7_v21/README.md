# AdbFlow M7 v2.1 独立 runtime QA harness

本目录仅含 workflow-qa-eng 自有 oracle、矩阵、fixture builder、Windows 能力预演和未绑定 runtime adapter 的 harness。它不导入候选 runtime，也没有把任何静态期望或 oracle selftest 计作产品通过。

## 当前结论

- 权威对象：已确认 corrected freeze commit `6dea75f225b86252130b02be914828727a85187a`，tree `51632f327fa57d524b8c77ea8644e310954906c1`，tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda`，contract `adbflow-phase1-v2-hardened-r2` / schema `2.2`（non-GPG signed；QA formal signoff 仍 `PENDING_NOT_SIGNED`）。
- 官方 Stage1 tentative `68e51b8…` 的 Item252 只读 preliminary 结论仍为 `PRELIMINARY_ABI_ONLY / NOT_READY`；adapter `NOT_BOUND`、actor `NOT_ENROLLED`，当前无 QA-ready candidate。A74 仍 PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0；B14 deferred/NOT_RUN 无 seams，C5 unavailable，合计 19 未测；无 all-93/full runtime/H0/product/release/认证/API37/设备 PASS，不继承 cfc。
- Item253 Architecture-QA joint addendum v1 已由 QA 独立核对并共同 ratify：actor enrollment schema 1.1/validator/T01–T15 evidence 仅证明 QA-only 规范与负例，不触实现、不创建真实 principal/key/registry、不签 independent QA、不运行 runtime。
- Item255/256 Owner 决定已落账：Item255 批准 A-KEY-011 Owner-only TRUSTED_BACKUP_SOURCE 并授权新修订草案/QA vectors；Item256 明确暂无专用 QA 身份/非导出 key/管理 key/registry 资源，最终依赖 task-bound QA actor 的 A74 保持 NOT_RUN_UNVERIFIED（不技术 PASS、不 waiver、不再索要或等待）。R3 draft v0.1 仍为非冻结/非 norm 草案，QA 16/16 synthetic parity vectors + 反馈已交付；当前状态见 `item256_status.json`、`docs/qa/m7-v21/runtime-qa-item256-status.md`。
- `HARNESS_SELF_TEST` 证明独立 oracle 命中冻结向量并拒绝 mutation；它不触实现。
- `HARNESS_ENVIRONMENT_PREFLIGHT` 只在 QA 自有 Windows 临时根测试 OS 能力；symlink 因 WinError 1314 保持 `BLOCKED`。

## 命令

```powershell
py -3.14 -m qa.m7_v21.selftest
py -3.14 -m qa.m7_v21.harness --mode selftest --output docs/qa/m7-v21/evidence/harness-selftest.json
py -3.14 -m qa.m7_v21.harness --mode runtime --output docs/qa/m7-v21/evidence/runtime-preparation.json
py -3.14 -m qa.m7_v21.harness --mode preflight --temp-root qa/m7_v21/.runtime-tmp --output docs/qa/m7-v21/evidence/windows-preflight.json
py -3.14 -m qa.m7_v21.harness --mode runtime --test D-FS-004 --output qa/m7_v21/.runtime-tmp/single.json
```

`--mode runtime` 的退出码：0 仅当所有选中项为 runtime `PASS`；1 有 `FAIL`；2 有 `BLOCKED` 且无 `FAIL`；3 只有 `NOT_RUN`；4 是调用或证据契约错误。`BLOCKED` 与 `NOT_RUN` 永不计作通过。

## oracle 与自测

`oracle.py` 仅用 Python 3.14 标准库独立实现：

- SHA-256 canonical device key、HMAC-SHA-256 device_ref/key commitment/keyed identity domain。
- 合成 K 只来自公开测试向量、固定 QA 字节或 `secrets.token_bytes(32)` 的一次性测试用途。
- UUIDv4 形状/version/variant 检查、真实输出去重摘要与明确的“输出不证明熵”限制。
- 严格 RFC3339：Z/z、合法 offset、1–6 位小数秒、精确 UTC 微秒、0001/9999 边界受控拒绝。
- 关闭 schema 子集验证器：ref、类型、严格 bool/int、递归 items、required/additionalProperties、条件、组合与 date-time。
- 90c IntentStore 六字段 compact ASCII sorted JSON + LF builder；冻结向量为 255 字节，SHA-256 `f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f`。
- JSON V1 原始字节、fact ID 8 次碰撞上限模型、cleanup phase/output 矩阵、公开 surface 多编码秘密扫描器。
- Windows ACL、目录与文件 fsync、O_EXCL/rename、hardlink、junction、ADS、只读和真实跨进程 no-share handle 探针。

mutation selftest 只证明 QA oracle/harness 能识别对应错误，不证明 runtime 正确。冻结归档中的 validator/renderer 仅作规范来源保存，harness 不将其作为独立 oracle 运行。

## future adapter seam

未绑定默认实现是 `UnboundRuntimeAdapter`。它只返回 `NEEDS_RUNTIME_SEAM`，绝不构造 PASS。候选交付后，只在 QA 分支新增 `qa/m7_v21/adapters/<name>.py`，提供 factory 与：

```python
class Adapter:
    def describe(self): ...  # candidate_sha/tree、bound_public_entries、supported_seams
    def invoke(self, context): ...  # 调真实 candidate；返回 status、rc、actual、attestation
```

调用：

```powershell
py -3.14 -m qa.m7_v21.harness --mode runtime --candidate-root <exact-archive-root> --candidate-sha <full40> --candidate-tree <full40> --temp-root <authorized-QA-temp-parent> --adapter qa.m7_v21.adapters.<name>:create --test A-KEY-001 --output <report.json>
```

adapter 必须把真实 runtime 进程运行在 harness 新建的 `m7qa-runtime-…` 空根，并声明全部所需 symbolic seams。任何 `PASS` 还必须带回 candidate_invoked、executed_candidate_sha/tree 与 candidate_rc attestation；harness 不自行把 adapter 返回的期望值当证据。禁止用 mock、同进程假锁、候选内 validator 或复制输出代替真实 runtime/filestate。

公开入口绑定最小证据见 `../../docs/qa/m7-v21/runtime-qa-plan.md`：精确 candidate commit/tree/archive hash、实际公共入口与调用参数、返回/envelope 和 exit 语义、授权 fake-root 选择、secret-safe 观测、允许的子进程生命期/信号控制、OS fault 或 crash 控制能力。symbolic seam 只是 adapter 槽位，不是推测的 CLI 命令名。

## 证据

`evidence.schema.json` 约束每份报告的 authority、harness SHA、candidate SHA/tree、命令、seed、rc、状态、期望、脱敏 actual、耗时与计数。runtime 报告始终写 `product_runtime_pass=false`，因为 fake-root runtime QA 不等于 release/product/certification 结论。字节证据只存长度与 SHA；禁用字段和 Windows 绝对路径会被脱敏。


## Item183 授权资源与显式门禁

Item183 已授权三类一次性隔离 QA 资源，但授权不是 runtime PASS。当前机器审计与剩余 Owner/ops 条件见 `../../docs/qa/m7-v21/runtime-qa-resource-readiness.md`、`../../docs/qa/m7-v21/runtime-qa-item183-ops-runbook.md` 和 `resource_profiles.json`。

- D-FS-004 → `SYMLINK_ISOLATED_QA`：独立 QA 身份的 Developer Mode 或最小 SeCreateSymbolicLinkPrivilege；只允许 QA 自有临时根。
- F-DUR-008 → `ISOLATED_VM_ENOSPC`：隔离 VM + 独立可丢弃 fault VHDX 上的真实 ENOSPC。
- F-DUR-011 → `ISOLATED_VM_POWER_CUT_REORDER`：隔离 VM/卷、真实硬断电与同日快照卷重启，以及 Owner 批准的存储延迟/乱序控制器证据。

默认不带 `--resource-config` 时，绑定 adapter 会对这三项直接返回 `BLOCKED / NEEDS_EXPLICIT_ITEM183_RESOURCE_CONFIG_PROFILE`，不创建 runtime root、不调用产品进程。只有 Operator/QA 提供完整、无凭据、候选 SHA/tree 匹配、证据根存在且各 profile 为 `RESOURCE_READY` 的配置时才把 profile 传给未来 adapter。当前 cfc adapter 明确拒绝对旧 cfc 追加 Item183 profile，防止改写历史 cfc FAIL。

未来 exact runtime 运行命令只在原有 `--candidate-root --candidate-sha --candidate-tree --temp-root --adapter` 参数上增加 `--resource-config artifacts/resource-evidence/<run>/resource-config.json`。资源实验必须另交 `m7_v21_resource_experiment_envelope`，其 schema 与负控在 `resource_envelope.schema.json` / `resource_selftest.py`；普通目录 ENOSPC、mock errno、junction 替代 symlink、进程 kill 替代断电均被拒绝。


## Owner 最终决定：仅 A74 降级真实覆盖（2026-12-30）

Owner 最新指示覆盖此前 e2432 的 74+14+5 Option A：此前 B14 软件模拟补充批准已撤回并停止。当前唯一获批范围是 A74 在未来**最终 freeze 获确认且 exact 新 runtime SHA/tree/archive 被钉死**后执行真实非特权 Windows 检查；当前没有运行任何 A 项，全部继续 NOT_RUN/待 exact runtime。不得设计、实现或运行 fault/cutpoint/OS port/test-only seams；旧评估中的 SIMULATED_FAULT_INJECTION / PROCESS_KILL_RECOVERY 仅为未授权历史计划说明。

B14 状态 DEFERRED_BY_OWNER / NOT_RUN，模拟批准 WITHDRAWN、simulation_approved=false、simulation_executed=false；C5 状态 UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE / BLOCKED，resource_available=false。当前总体状态 DEGRADED_OWNER_APPROVED_A_ONLY，owner_untested_non_a_count=19（B14+C5），full_runtime_gate_satisfied=false，no_93_pass_claim=true。机器状态见 ../../docs/qa/m7-v21/evidence/runtime-qa-owner-final-status.json；计划与可粘贴同步句见 ../../docs/qa/m7-v21/runtime-qa-owner-final-a-only-decision.md。


## Item245（历史接口快照；当前三阶段门见 Item249/250 节）：confirmed corrected freeze 6dea75f2 A-only 候选交付/preflight 门（2026-12-30）

当前 A-only 基线是已确认的 corrected freeze `6dea75f225b86252130b02be914828727a85187a / tree 51632f327fa57d524b8c77ea8644e310954906c1`（r2 / schema 2.2；non-GPG corrected tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda`；formal independent_qa_signoff 仍 PENDING_NOT_SIGNED）。当前没有 exact 新 runtime candidate，A74 全部 NOT_RUN，B14 deferred/NOT_RUN、C5 blocked，未测 19，仍无 all-93/full runtime/产品 PASS。

- `confirmed_freeze_6dea75f2.json`：confirmed freeze 身份、双投影公开规则、QA/架构门禁、Owner scope、future 同时绑定要求。
- `runtime_candidate_delivery.schema.json` / `runtime_candidate_delivery.template.json` / `runtime_candidate_delivery.py` / `freeze_6dea75f2_protected_blobs.json`：给新 runtime worker/lead 的交付 manifest 契约、模板、QA-only 形态/语义校验+独立 preflight（Git identity/ancestry、55 frozen blobs、diff、三归档重建/安全解包、member TSV、ABI 声明/无注入边界；不 import/运行 candidate）。
- `runtime_candidate_preflight.schema.json`：当前已按 Item249 更新为三阶段：Stage1 只允许 PRELIMINARY_ABI_ONLY / NOT_READY / adapter NOT_BOUND / execution_ready=false；Stage3 只有 Stage2 actor enrollment addendum + final build/manifest 绑定 + QA 静态审查 + adapter BOUND 全通过才 FINAL_READY_BOUND；旧 READY_FOR_A_ONLY 不再合法，preflight 永远不运行 A74，A74 0/0/74/0。
- `a_only_binding_profile.json`：74 个 A case 的 entry/operation/observation 绑定 profile；仅 F-DUR-012 的 symbolic FAULT_INJECT（畸形持久化 artifact 拒绝，不是 fault seam）与 E-LOCK-010/D-FS-011 的 QA 外部 PROCESS_KILL 例外说明。
- `a_only_evidence.py` + `owner_final_status.py` + `evidence.schema.json`：future REAL_UNPRIVILEGED_WINDOWS 证据必须引用 confirmed freeze + delivery manifest hash + QA preflight hash；拒绝旧 9b702/旧 cfc、B/C PASS、未测计 PASS、full/93/product 声明；旧非 REAL 历史 scope 兼容保留。
- `runtime_delivery_selftest.py`：Item245 历史 42/42 自测证据 `docs/qa/m7-v21/evidence/runtime-qa-item245-delivery-selftest.json` 原字节保留；模块已扩展为 Item249/250 三阶段自测，当前 58/58 PASS 证据 `docs/qa/m7-v21/evidence/runtime-qa-item250-three-stage-selftest.json`。
- 人类可发送交付请求/manifest checklist：`docs/qa/m7-v21/runtime-a-only-candidate-delivery-contract.md`；Item245 状态为历史快照，当前状态见 Item250：`docs/qa/m7-v21/runtime-qa-item250-status.md`、`item250_status.json`。

QA-only 自测命令：

```powershell
py -3.14 -B -m qa.m7_v21.runtime_delivery_selftest --output docs/qa/m7-v21/evidence/runtime-qa-item250-three-stage-selftest.json
```

当前本轮未实现/运行任何 runtime/fault/cutpoint/seam 或 A74 测试，未修改冻结对象/生产 candidate/旧报告，未 push。


## Item249/250：三阶段 actor 入网、external kill 与新外延（2026-12-30）

> 历史提示：本节是 Item249/250 的 1.0 骨架记录，已由下节 Item253/254 strict schema 1.1 补充；其中旧 addendum 字段说明不得再作为当前证明格式。Item252 已对官方 Stage1 作只读 preliminary，结论仍 PRELIMINARY_ABI_ONLY / NOT_READY，无 QA-ready candidate。

架构 Item249 最终裁定已落 QA-only 计划/schema/validator/selftest；旧 Item245 证据保留。机器裁定 `item249_architecture_ruling.json`；新外延 `item249_new_contract_extensions.json`；Stage2 addendum schema `runtime_actor_enrollment.schema.json`；三阶段 validator/preflight `item249_gate.py`；当前状态 `item250_status.json` 与 `docs/qa/m7-v21/runtime-qa-item250-status.md`。

- **Stage1**：候选交 stable ABI + tentative exact manifest（不需 QA adapter 源码/hash）；QA preliminary 只能 `PRELIMINARY_ABI_ONLY / NOT_READY / adapter NOT_BOUND / execution_ready=false`，A74 禁止。
- **Stage2**：必须 QA+ARCHITECTURE 在 `INDEPENDENT_PROTECTED_TRUST_BOUNDARY`签 actor enrollment addendum：actor_binding_digest 生成/证明、task_<hex>/anchor/lifecycle、撤销/轮换、QA registry entry `AUTHORIZED_QA_HARNESS_OPERATOR`、compiled pin 注入最终 production build、final_build_identity 与 final_manifest_binding core SHA-256。owner-only pin 只证 CURRENT_OWNER readiness，不能替代 Stage2；Stage2 后 source/wheel/archive/manifest/blob 任一变化必须新 exact final candidate/hash/manifest/addendum。
- **Stage3**：QA 才写 QA-only real-subprocess adapter；最终 exact candidate 的 addendum/build/manifest/三归档绑定、QA 静态 ABI/no-injection/local-evidence exclusion 审查、12 项 checks 与 adapter BOUND 全通过才 `FINAL_READY_BOUND`；否则 PREFLIGHT_BLOCKED/execution_ready=false/A74 forbidden。preflight 永不执行 runtime，A74 始终 0/0/74/0。
- **External kill**：证据 tag `QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY`，仅 Stage3 QA-only adapter 对 QA 自有一次性进程执行；只证 process-death recovery 状态机。A74 仅 E-LOCK-010 与 D-FS-011 允许该 QA 外部动作（D-FS-011 不据此证内部微切点/耐久），其余 A case 不允许；不得计 B14/C5、REAL_POWER_LOSS、REAL_WINDOWS_ENOSPC、物理耐久或 storage reorder。candidate 不得含 fault/cutpoint/kill-after-N/env/CLI/config seam；recovery_child/test-only CONFIG_ROOT 不得进 production wheel/import closure 或 QA entry，candidate 本地重启/self-test 只算 local evidence。
- **新外延**：backup manifest/durable verifier format、rollback wording、complete 21-field protected public result、machine-wide single pending、QA actor enrollment rules 均 `NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE`；未新契约/addendum 前不得声称 runtime 满足或 waiver 既有违约，validator 拒绝任何 satisfied/waived by 6dea 声明。

当前 Stage5/5c 无 QA-ready 候选：Stage1 stable ABI/tentative manifest 未到，Stage2 addendum 未形成，Stage3 adapter 未写；A74 全部 NOT_RUN（0 PASS/0 FAIL/74 NOT_RUN/0 BLOCKED），B14 deferred/NOT_RUN（模拟批准撤回、无 seams），C5 BLOCKED，未测 19；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED；无 all-93/full runtime/H0/产品/release/认证/API37/设备 PASS。本轮未写 adapter、未执行 runtime/A74/B/C/fault/cutpoint/seam、未改冻结对象、未 push。


## Item253/254：task-bound QA actor joint addendum v1 ratification、schema 1.1、scope/errata（2026-12-30）

Architecture 报告 SHA-256 `38202cc0c4470459ab5cdb9dc166d0c0e2e680b2485865c8ca60c3dc60c229e7` 已独立核对；QA 共同 ratify `ARCH-QA-ITEM253-JOINT-ADDENDUM-v1`（仅规范，不改 6dea）。`item250_status.json` 保留为历史/引用，当前状态见 `item254_status.json` 与 `docs/qa/m7-v21/runtime-qa-item254-status.md`。

- `runtime_actor_enrollment.schema.json`：严格 1.1（task `^task_[0-9a-f]{8,32}$`、v2 actor/backup/source/deployment digest、Owner completion + QA possession ECDSA P-256 双签、canonical registry raw/all siblings、五字段 compiled pin、final build/manifest core、显式 TEST_ONLY vs PRODUCTION_TRUST_BOUNDARY）。
- `item253_actor_addendum.py`：QA-only 独立 oracle/TEST_ONLY memory fixtures（不落盘私钥，不触真实 Windows principal/CNG/ACL）；`item249_gate.py` 默认 `allow_test_only=false`，TEST_ONLY 永不进入 production Stage2/final preflight。
- `item253_selftest.py` + `docs/qa/m7-v21/evidence/runtime-actor-enrollment-addendum-v1-selftest.json`：T01–T15 独立正负 vectors，实测 15/15 PASS、rc=0（HARNESS_SELF_TEST，不是 runtime/A74 PASS）。`runtime_delivery_selftest.py` 已迁移 strict fixture；新证据 `evidence/runtime-qa-item253-legacy-58-selftest.json` 实测 58/58 PASS、rc=0，旧 Item250 evidence 原字节保留。
- `item253_qa_ratification.json` / `docs/qa/m7-v21/runtime-qa-item253-joint-addendum-ratification.md`：QA ratify 记录、公式、三阶段、外部进程死亡边界、资源未闭合项。
- `item253_scope_errata.json` / `docs/qa/m7-v21/item253-scope-errata-and-extension-register.md`：rollback-vs-consumption P1 勘误、H-MIG-002 P2 扩展、全机 single pending、durable backup P0、A-KEY-011 OPEN/fail-closed、private durable label 非 norm、external-kill 仅 QA 动作；任何项均不得当 runtime waiver。
- 当前无 QA-ready candidate（Stage1 官方 tentative 已经 Item252 preliminary 为 PRELIMINARY_ABI_ONLY/NOT_READY）；Stage2 真实 enrollment/compiled pin/final build 与 Stage3 adapter 均未开始。A74 0 执行/0 PASS，B14 无 seams/C5 未测共 19 未测；未实现 adapter、未运行 runtime、未 push。


## Item255/256：Owner 决定与 R3 A-KEY-011 Owner-only Trusted Backup 草案 v0.1 独立 QA 反馈（2026-12-30）

Item255 批准 A-KEY-011 采用 **Owner-only TRUSTED_BACKUP_SOURCE** 并授权 Architecture 主笔新修订、QA 共拟 independent vectors/oracle；**v0.1 仍是非冻结、未实现、非 authority 的草案**。Architecture 主草案 41,607 bytes SHA-256 `22ff64e5f99935befa7d8a624dc3dfac2224100251fb2a3aec2b6685cda1744a`，清单 3,460 bytes SHA-256 `dafdd68bca1078539830906fb70fc508c6cef04d7c07716c1909f780bb75c633`；6dea 未改，草案不能由 runtime 自创为 norm。

- **Item256**：当前无专用 QA Windows 身份、非导出 CNG key、管理 key/受控 registry 资源。标记 `OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION`；最终 task-bound QA actor A74 为 `NOT_RUN_UNVERIFIED`（0 执行/0 PASS），不是技术 PASS/waiver；不再向 Owner 索要或等待。允许继续 Stage1 preliminary、QA-only schema/validator/oracle 与本地 TEST_ONLY vectors。B14 DEFERRED/NOT_RUN 无 seams、C5 未测/BLOCKED、合计 19 未测；formal independent QA 仍 PENDING_NOT_SIGNED。
- `r3_akey011_owner_backup_oracle.py` + `r3_akey011_owner_backup_selftest.py`：纯 stdlib、QA-only 规则级独立 oracle/16 vectors/10 groups/300 assertions，逐条映射 R3-TB-001…016；实际 **16/16 PASS、rc=0**，证据 `docs/qa/m7-v21/evidence/item256-r3-akey011-trusted-backup-vectors.json`。Synthetic Owner signature 显式 HMAC parity，不是 ECDSA/CNG 实现；真实 crypto/ACL/custody/durability/runtime/A74 均 NOT_RUN/UNVERIFIED。
- `item255_256_r3_feedback.json` + `docs/qa/m7-v21/item255-256-r3-akey011-qa-feedback.md`：逐 clause expected/parity actual/NOT_RUN/45 个 ambiguity IDs/建议；C-01…C-05 Owner 问题全部标 OPEN（medium/root/access、P0/P1 encryption/custody、copies/retention/rotation/destruction、Owner admin/source credential custody/isolation、lost/corrupt/account-change recovery），QA 不替 Owner 决定。
- 关键高风险反馈：manifest/pin self-hash/签名省略规则未封闭；Owner registry source key membership/binding 与 build_code_identity 公式未冻结；TB-007/008/010/012 protected request/result/proof/journal/consumption 的 closed fields/枚举/可选签名留白；**TB-009 rollback 入口与 TB-014 E-01 authored-consumption 文字及 pre-r1 适用范围需统一**；shared migration 32-field/crosswalk/既有十步构成仅 parity subset，完整回归 NOT_RUN；C-01…05 不得默示决定。
- 当前 matrix/profile/plan/status 已记 Item255/256 决定与 R3 parity scope；架构应按 clause 汇总修订 v0.2、Owner 决定 C-01…05，contract worker 再在独立新分支/commit 产 full candidate/diff/crosswalk，QA 于 exact candidate 复跑后才能谈新 authority。R3 反馈不改草案/runtime/冻结对象；未 production enroll/使用真实 key/QA SID，未执行 runtime/A74/B/C/seams，未 push。

**边界提醒**：Item254 及之前状态仅保留为历史/引用；当前 Owner resource 状态以下列 Item256 machine status 为准。任何 r3 草案字段都不得在正式新修订获批前被 runtime 实现或声称符合；Item256 后 QA 仅继续静态/preliminary/TEST_ONLY vectors。


## Item258/262：R3 Trusted Backup 草案 v0.2 独立复核与 QA_HOLD（2026-12-30）

v0.2 主草案 51,128 bytes / SHA-256 1d930adfa3fabc9508d0179075b5b82fc3b2e35b4468b655077925289606ee7d、Owner brief 3,763 bytes / SHA-256 2939e558087fe6df31c9ebd5956d3c92911ae3e591e1308543f92a4ed25f8a1c 均匹配；45-ID resolution matrix 的 SHA-256 60d9e47b84bc234657251fee38c097ad606eb0a59c9b5f6353b4f7f8bfbd3b18 匹配，但实际 10,317 bytes 而非任务给定 10,315 bytes，因此保持 **QA_HOLD，不 ratify/approve/freeze v0.2**。状态仍 DRAFT_FOR_GOVERNANCE_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY。

- Owner Item263 e2690 后续政策输入记为 OWNER_SELECTED_A_ITEM263_E2690：C-01…C-05 全选 A。v0.2 §7 仍写 OPEN_OWNER_DECISION，本选择只供 v0.3 与 TEST_ONLY synthetic policy assumptions，未正式纳入、未启用真实 P1/CNG/key/目录/副本/销毁/恢复。
- 新 stdlib oracle/selftest：qa/m7_v21/r3_akey011_v02_oracle.py、r3_akey011_v02_selftest.py；实际 11/11 vectors PASS、rc=0、164 assertions、10/10 groups，evidence docs/qa/m7-v21/evidence/item262-r3-akey011-v02-vectors.json（SHA-256 d9bae4825d610441cf569bf463d486e9ad69112106e526adf52e9d92b4007bac）。只证 schema/rule/合成 HMAC parity；真实 ECDSA/CNG/ACL/custody/durability/runtime/A74 全部 NOT_RUN/UNVERIFIED。
- 独立 45-ID 反馈：qa/m7_v21/item262_v02_feedback.json 与 docs/qa/m7-v21/runtime-qa-item262-r3-akey011-v02-review.md；28 条规则正文确认、11 条 residual gap、6 条 Owner A 未纳入 v0.2。精确缺口含 purpose enum、宽松 role regex、build exclusion/build_input_manifest schema、P1 CNG profile、durability false 语义、journal shorthand/audit role/epoch/decision token/medium token；冻结 6dea 的 32-field/13-phase/11-rollback-step/6-role/24-raw-role 对照实际一致，machine diff/regression 是后续候选义务。
- 当前状态见 qa/m7_v21/item262_status.json；旧 v0.1 oracle/feedback/evidence 与冻结对象不改。Item256 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION 不变；A74 PASS 0/FAIL 0/NOT_RUN 74/BLOCKED 0，B14 deferred/NOT_RUN 无 seams，C5 blocked，共 19 未测；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal signoff PENDING_NOT_SIGNED。不签 READY_BOUND/runtime/full/产品 PASS；未写 adapter、未运行 runtime/A74/B/C/seams、未 push。


## Item265：QA-only preflight output_path 修复（2026-12-30）

QA 自有缺陷位于 qa/m7_v21/item249_gate.py:471-477（旧提交 6c2a0f5）：preflight_v2 将新 record 写入 .target.tmp 后执行反向 target.replace(temp_target)。目标不存在会抛 FileNotFoundError；目标已存在会把旧目标搬到 .tmp、正式目标消失并丢失新 record。它不是 candidate 安全证明，旧 output_path 分支结果不采信；旧证据未重写。

- 新 qa/m7_v21/qa_output_paths.py：显式绝对 output_root + os.path.commonpath/组件相对检查、Windows normcase、拒 root/尾文件分隔符/../escape/different drive/UNC/device/NUL/ADS/symlink/junction/reparse、protected root overlap；map_temp_target_to_output_root 只做组件相对映射，不用 str.replace；mkstemp 同父目录 + flush/fsync + os.replace 原子发布。
- qa/m7_v21/item249_gate.py:preflight_v2 与 runtime_candidate_delivery.py:preflight_manifest 新增并透传 output_root。output_path 非空时缺 output_root 直接 PREFLIGHT_OUTPUT_PATH_REJECTED；output_root 与 repo/delivery/manifest 重叠拒绝；发布仍不运行 runtime，schema/record 语义未改。
- qa/m7_v21/qa_output_paths_selftest.py：11/11 PASS、49 个实际 condition checks（assertions）、rc=0；含旧反向 Path.replace/旧 str.replace 复现、relative/absolute/case/slash normalization、prefix sibling/../escape/UNC/drive/ADS/NUL、真实 NTFS junction 拒绝、symlink 创建 WinError 1314 如实 BLOCKED、temp-root 组件映射、atomic/protected sentinel。Evidence docs/qa/m7-v21/evidence/item265-output-path-selftest.json。
- runtime_delivery_selftest 扩展 QA-ITEM265-ST-059，用既有 QA-only synthetic Stage1 fixture 实际调用 output_path + output_root，PRELIMINARY/NOT_READY/NOT_BOUND 文件回读一致且无 staging 残留；59/59 PASS、rc=0，evidence docs/qa/m7-v21/evidence/item265-runtime-delivery-and-preflight-selftest.json。qa selftest 23/23、item253 15/15、owner 28/28、resource 21/21、harness 23/23 均 rc=0。
- 状态 qa/m7_v21/item265_status.json；报告 docs/qa/m7-v21/runtime-qa-item265-output-path-fix.md。已提交旧 evidence 均未使用旧 output_path 文件发布分支（adefb768 构建器明确无 output_path），无需重写历史。修复只触 QA 工具/tests/计划/状态；未改冻结 6dea/tag、candidate/runtime、官方交付或架构草案，未运行 runtime/A74/B/C/seams、未 push。


## Item267：R3 Trusted Backup 草案 v0.3 独立复审（2026-12-30）

v0.3 exact 输入 SHA/bytes 与 manifest 绑定全部匹配：主草案 39,921 / 1a622235…f88f；matrix 20,837 / d2ae6051…bb5e；manifest 4,361 / a10c631d…9fd1；cover 实际 6,047 / b7f31370…71e；Owner Item263 实际 2,059 / 9ecc38c7…6d9。v0.2 matrix 实际 10,317 的更正已核对，旧 V02-HOLD-01 关闭；无输入 HOLD，但 draft 仍非 norm/未冻结/未实现。

- 新 qa/m7_v21/r3_akey011_v03_oracle.py / r3_akey011_v03_selftest.py：18/18 vectors PASS、284 assertions、10/10 groups、rc=0；evidence docs/qa/m7-v21/evidence/item267-r3-akey011-v03-vectors.json（22,259 bytes / SHA 2b7c9d27…6e23）。覆盖 purpose/token/build/P1 synthetic/durability/decision replay/root/6dea regression；真实 CNG/RSA/AES/ACL/custody/durability/runtime/A74 全部 NOT_RUN。
- qa/m7_v21/item267_v03_feedback.json + docs/qa/m7-v21/runtime-qa-item267-r3-akey011-v03-review.md：45 行独立处置为 26 confirmed、14 residual rows、5 controlled machine obligation rows；matrix 自报 45 closed 未被直接采信。8 个残余 V03-GAP-01…08：purpose 排序矛盾；r3audit 无 audit_entry_id/path；ciphertext 编码/长度未 typed；registry 新角色/custody locator 未闭；artifact_pins/auth byte-length 名未闭；Owner decision/state ledger/签名编码未闭；T_RELROOT reserved-name ellipsis 与 policy flag 位置可选；C-03 lineage/C-05 retirement/recovery nonce authority 无 ledger/secondary link。
- Owner Item263 C-01…C-05 全 A 已正式写入 v0.3 草案规则，但精确残余仍待收敛，真实资源/实现不存在。GAP-09 继续是 controlled contract candidate 的 machine schema/validator/diff/6dea-regression obligation，不冒称已交付。
- 状态 qa/m7_v21/item267_status.json。Item262/v0.1/v0.2 证据原字节保留；冻结 6dea/tag、Architecture v0.3、runtime/candidate 未改；未运行 runtime/A74/B/C/seams、未 production enroll、未真实 key/QA SID、未 push。


## Item268：Stage5g exact 58b9b2bc 第三轮 preliminary（2026-12-30）

Exact commit/tree/parent/branch/clean 与隔离 clone 复核通过；6dea 祖先、adefb768 直接父、旧 cfc 非祖先；diff-check 两对比 rc=0，55/55 protected blobs/modes equal。官方 manifest 114,087 / SHA 3ef24953…1b1d 在 QA HEAD d39931f（含 Item265 561c8ca）上 validate_manifest 0 errors；三归档从 exact Git object 以 core.autocrlf=false 独立重建完全匹配 bytes/SHA，104 regular members、safe unpack/Git blob/member-hashes/CRC 一致；wheel 331,613 / SHA 6c4e6991…61af、38 members、30 import modules 与 Git/manifest/wheel 三方相等，无 test helper/unsafe/encrypted。

- 修复后的 preflight_v2 以 QA docs/evidence 为 output_root 原子发布 output record：8,167 bytes / SHA dceaf373…81ff，回读一致、contained=true、root disjoint、无旧逆向 replace。状态固定 PRELIMINARY_ABI_ONLY / NOT_READY / execution_ready=false / adapter NOT_BOUND / actor NOT_ENROLLED_STAGE1_PRELIMINARY / A74 0/0/74/0 / runtime_execution_performed=false。
- Blocker 独立结论：actor fixture/caller override CLOSED；deployment loader/CONFIG_ROOT/monkeypatch CLOSED；transport/service injection CLOSED；internal-only/protected surface CLOSED；helper/wheel/diff CLOSED；**Observation OPEN**。Observation schema 闭集与 roles/redaction 存在，但 protected LegacyMigrationReadOnlyObserver.inspect_state 最终直接调用禁止的 AuthorizedLegacyMigrationR2._reconstruct(read_only=True)，且 schema 缺 O_RDONLY/no-follow/after-kill ordering exact fields；当前只能 PARTIAL/OPEN，不能 CLOSED。
- 新 QA-only audit/evidence：qa/m7_v21/item268_stage5g_audit.py、docs/qa/m7-v21/evidence/item268-stage5g-independent-audit.json、docs/qa/m7-v21/evidence/item268-stage5g-58b9b2b-preflight.json；报告 docs/qa/m7-v21/runtime-preliminary-abi-58b9b2bc-report.md；状态 qa/m7_v21/item268_stage5g_status.json。candidate 63 local tests 仅 CANDIDATE_LOCAL_EVIDENCE_ONLY，QA 未运行 runtime。
- Item256/旧冻结/规范不变；A74 0/0/74/0，B14 deferred 无 seams，C5 blocked，共 19 未测；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal signoff PENDING_NOT_SIGNED；R3 v0.3 未冻结非 norm/A-KEY-011 OPEN；无 READY_BOUND/runtime/产品 PASS，cfc 不继承，未 push。


## Item270：R3 Trusted Backup v0.4 exact 复审（2026-12-30）

当前有效 tuple 全匹配：draft 34,612 / 67d3bc03…b2d5；final matrix 19,684 / 21c36ec6…da17；corrected cover 5,542 / 6a6fab3c…2dde0；correction note 2,635 / 81f523d4…0f82d；revision-2 manifest 5,866 / 29710ab8…21418。旧封皮 4,910 / 302fe0aa…44e9 与 initial manifest 4,562 / 80204a63…4e6e 仅历史审计；旧 37b1f8e8 矩阵摘要已由更正说明关闭，当前 manifest 不绑定作废 tuple，无 HOLD。

- 新 r3_akey011_v04_oracle.py / r3_akey011_v04_selftest.py / r3_akey011_v04_feedback.py；实际 18/18 PASS、211 assertions、10 groups、rc=0；evidence docs/qa/m7-v21/evidence/item270-r3-akey011-v04-vectors.json。TEST_ONLY 结构 DER/base64url/闭集/合成签名 parity；真实 CNG/RSA/AES/provider custody/ACL/durability/介质/runtime/A74 NOT_RUN。
- V03-GAP-01…08 与 v0.3 的 14 residual IDs 在 v0.4 文本及 QA oracle 中全部关闭：purpose UTF-8 顺序、audit id/path/chain/signature、T_B64URL_BYTES/cipher len、per-role registry+P256/RSA SPKI/custody fixed locator、artifact_pins/auth 唯一长度名、closed Owner nonce/state-use ledger+T_SIG_DER_B64URL、精确 T_RELROOT/C05 禁 JSON key、signed lineage max/retirement/recovery nonce authority。QA v0.4 remaining exact gaps=0；26 carried confirmed、14 closed residual、5 GAP-09 machine obligations。
- GAP-09 仍 OPEN：完整 machine schemas/validator/oracle/crosswalk、6dea 32/13/11/6/24 diff/legacy regression 未交付，须 contract worker 新受控 branch/commit，QA/Architecture 复核并另行 freeze 后才可 runtime 实现。Architecture 可进入 controlled contract candidate，但 v0.4 仍 DRAFT 非 norm/未冻结/未实现，不授权 runtime/A74/READY/产品 PASS。
- Owner C-01…C-05 A 已按规则纳入，真实资源全部未验；Item256/A74 0/0/74/0、B14 deferred 无 seams、C5 blocked/总19未测/总93 PASS0 NOT_RUN88 BLOCKED5、formal signoff PENDING_NOT_SIGNED 不变；未写 adapter/未运行 runtime/未 push。报告 docs/qa/m7-v21/runtime-qa-item270-r3-akey011-v04-review.md；状态 qa/m7_v21/item270_status.json。


## Item271：Stage5h c45a9221 fourth preliminary（2026-12-30）

Exact commit c45a92214bd7e6216edb8bda8e76ac4ea117a57b / tree 0a0e963f4ce70a7c5e18b71b50aa3ac969897fee / parent58b9b2bc0d73a04f4c5aedae24003790894b2496，isolated clone clean；6dea 祖先、58b9 直接父、cfc 非祖先；diff-check rc0，55/55 protected 等；manifest117,361/0cf61f62…a5，QA validate 0 errors；三归档/core archive 重建匹配 raw 4,300,800/63514353…0b15、prefixed 4,300,800/8829b61d…ed77、zip 911,016/35d7c6b5…d54af；108 members/TSV 30,494/1cd5b0bb…8b71；wheel344,899/47dd79ae…f50、40 members、无 helper/unsafe/encrypt，import closure 全等。

- 修复后的 QA gate（HEAD32af6d7，含 Item265 561c8ca）原子发布 item271-stage5h-c45a9221-preflight.json：8,227/c0d32ee8…9bc，contained/disjoint、no staging、file 回读一致；PRELIMINARY_ABI_ONLY/NOT_READY、adapter NOT_BOUND、actor NOT_ENROLLED_STAGE1_PRELIMINARY、A74 0/0/74/0、runtime_execution_performed=false。
- **ITEM268-OBS-01 CLOSED_STATIC_STRUCTURAL**：LegacyMigrationReadOnlyObserver.inspect_state 只调 inspect_migration_read_only/pure DTO；旧 migration class 方法已薄委托同一 helper，不暴露 stable protected；readonly module 不 import write state machines，OS flags O_RDONLY/O_NOFOLLOW 或 CreateFileW GENERIC_READ/OPEN_EXISTING/FILE_FLAG_OPEN_REPARSE_POINT、rb read，无 write/lock/create/repair calls；R2 OS no-byte-change 仍 NOT_RUN。
- **ITEM268-OBS-02 OPEN**：schema contract 1.1 已有 O_RDONLY、no-follow、roles/redaction/forbidden side effects、after-kill event ordering，但仍缺 exact ADS/alternate-stream rejection、root_confinement、path-escape rejection、open/read/close timing invariants、closed rejection codes、explicit wait/reap completion。源码额外检查不能代替 machine contract。唯一 residual ITEM268-OBS-02_REMAINS_OPEN。
- 其余 actor/deployment/transport/internal-only/helper-wheel-diff 均保持 CLOSED，无新 seam/weak ABI/fail-open/B/C entry。新 audit/evidence docs/qa/m7-v21/evidence/item271-stage5h-independent-audit.json（28,468/33664f5e…9377），脚本 qa/m7_v21/item271_stage5h_audit.py，报告 docs/qa/m7-v21/runtime-preliminary-abi-c45a9221-report.md，状态 qa/m7_v21/item271_stage5h_status.json。未运行 runtime/local 69 tests/A74/B/C/seams、未写 adapter、未用真实资源、未 push；Item256/计数不变。


## Item272：Stage5i 0cd5009f fifth preliminary 与 Observation Contract 1.2（2026-12-31）

Exact candidate 0cd5009fffc68a0d63b067bef2596536580f928b / tree ee4c2efe71d6fcc18d5754cc875bc5b69d03b25e / sole parent c45a92214bd7e6216edb8bda8e76ac4ea117a57b；isolated clone clean；freeze 6dea 祖先、旧 cfc 非祖先；diff-check 0，55/55 protected equal，delta 47 files vs freeze。Manifest 118,517 / 90c4171814d875e0a399bd32b6a3d1a76ed5f338ce252514e58701acb7b41e6f，validate 0 errors；三归档 110 regular 完全重建匹配（raw 4,382,720/f31816b8…aee8，prefixed 4,382,720/a021116e…d502，ZIP 928,354/918de8d4…7f53）；member TSV 31,111/ab065d80…462f；wheel 353,439/1bac5497…0c25，40 members，import closure 32 modules 全等。修复版 QA gate（HEAD 55281a1，含 561c8cab）输出 item272-stage5i-0cd5009f-preflight.json（8,288/cceaf528…d275），contained/disjoint/no-staging/atomic，PRELIMINARY_ABI_ONLY/NOT_READY/NOT_BOUND/NOT_ENROLLED_STAGE1_PRELIMINARY/A74 0/0/74/0。

- **OBS-01 保持 CLOSED_STATIC_STRUCTURAL**：inspect_state 只到 inspect_migration_read_only/pure validator；readonly AST 无 write/lock/recover/mutation；POSIX O_RDONLY|O_NOFOLLOW + rb，Windows GENERIC_READ/OPEN_EXISTING/FILE_FLAG_OPEN_REPARSE_POINT；真实 OS 仍 NOT_RUN/UNVERIFIED。
- **OBS-02 仍 OPEN/HOLD（A–F 六组全 OPEN）**：候选 schema 57,192/37e93205…49f1 标 1.2、对象全 closed 且自洽，但逐字不合约 Architecture Contract 1.2 ruling（8,104/3ceee037…e767）。A 缺 ADS exact policy/result fields并用 OBS_REJECT_ADS_PRESENT 别名；B 缺 root_confinement_required/mode/root_binding_digest/path_policy 并用 OBS_REJECT_PATH_ESCAPE；C 用 7-event 旧序（CLOSE 在 AFTER_LSTAT 前）与 HANDLE_IDENTITY_CHECK、READ_ONLY；D 实际 23 codes/12 stages，非裁定 16/10；E 用 QA_* 7-event 别名/QA_WAIT_REAP_COMPLETED，非 16-event OBS_*；F contract_version 缺、六组定义均替代命名。::$DATA 是 unnamed default DATA stream，不直接等于 named ADS；但 state.py 非 Windows 返回 0 而未用 NOT_APPLICABLE+null。
- Residual IDs ITEM272-OBS-02_REMAINS_OPEN 与 A_ADS/B_ROOT_CONFINEMENT/C_READ_LIFECYCLE/D_CLOSED_REJECTION/E_WAIT_REAP/F_WHOLE_SCHEMA；需 Runtime 逐字采用 ruling 的 exact fields/enums/order 并交新 exact candidate 再复核。audit qa/m7_v21/item272_stage5i_audit.py（43,697/186f9ea8…aad，rc0）；evidence docs/qa/m7-v21/evidence/item272-stage5i-independent-audit.json（99,245/dfb77ec1…3bfe）；报告 docs/qa/m7-v21/runtime-preliminary-abi-0cd5009f-report.md；状态 qa/m7_v21/item272_stage5i_status.json。其余 regression 全 CLOSED；未运行 runtime/candidate 74 local tests/A74/B/C/seams，未写 adapter/未用真实资源/未 push；Item256 与计数不变。


## Item273：Stage5j f120463e sixth preliminary 与 Contract 1.2+clarification（2026-12-31）

Exact candidate f120463eb955a410d807091b4ed12dbb16dff891 / tree 8d86479e31952ccb97a8e345425e775fa421af05 / sole parent 0cd5009fffc68a0d63b067bef2596536580f928b；isolated clone clean、6dea 祖先、旧 cfc 非祖先；diff-check 0、55/55 protected equal、vs freeze 48 files。Ruling 8,104/3ceee037…e767；clarification 7,500/dfa295f8…72ec；manifest 119,163/25d01bf1…6f4e，validate 0 errors。三归档独立重建 raw 4,403,200/60b3920c…5a6f、prefixed 4,403,200/873bf329…a0ad、ZIP 933,708/a6e6dccc…b9fb；111 regular、member TSV 31,428/63bee1b4…743b；wheel 352,958/6f71333a…a20c，40 members，32 import closure 全等。修复版 gate（HEAD d54a8ec9，含 561c8cab）输出 item273-stage5j-f120463e-preflight.json（8,288/dfc8ecf2…e0d1），contained/disjoint/no-staging，PRELIMINARY_ABI_ONLY/NOT_READY/NOT_BOUND/NOT_ENROLLED_STAGE1_PRELIMINARY/A74 0/0/74/0。

- **OBS-01 保持 CLOSED_STATIC_STRUCTURAL**；readonly 调用图无 write/lock/recover/mutation，POSIX O_RDONLY|O_NOFOLLOW+rb、Windows GENERIC_READ/OPEN_EXISTING/FILE_FLAG_OPEN_REPARSE_POINT；stream 保持打开经 read/after-lstat/identity compare 后 close+verified，真实 OS NOT_RUN。
- **OBS-02 仍 OPEN/HOLD，A/B/D/E/F OPEN；C CLOSED**：A 仍强制禁止的 reject_code，success JSON Schema 未机器约束 ADS status/count，命名 ADS 实际只抛 generic MigrationError；B 的 root_binding_digest 实现只哈希 root lstat dev:ino，未绑定 compiled/deployment；C 10-event/READ_ONLY_NO_FOLLOW/flags/identity 无 mtime/close-after-lstat 已对齐；D 的 16/10 enums 已对齐，但 PARTIAL/CORRUPT→READ、IDENTITY_MISMATCH→AFTER_LSTAT、BEFORE_AFTER_MISMATCH→IDENTITY_COMPARE、UNSUPPORTED_PLATFORM→PATH_VALIDATION 共 5 项映射错，validator 锁错表；E 16 OBS_* 与 wait 字段基本对齐，但 contract/schema/validator/report 仍强制禁止的 precondition_is_wait_reap_completed=false；F version/closed/oneOf 自身正确但整体因 A/B/D/E 不合规。
- Residual IDs ITEM273-OBS-02_REMAINS_OPEN 与 A_ADS/B_ROOT_CONFINEMENT/D_CLOSED_REJECTION/E_WAIT_REAP/F_WHOLE_SCHEMA。audit qa/m7_v21/item273_stage5j_audit.py（64,233/c95016c9…c75f，rc0）；evidence docs/qa/m7-v21/evidence/item273-stage5j-independent-audit.json（75,796/4a6c68ad…c7a8）；报告 docs/qa/m7-v21/runtime-preliminary-abi-f120463e-report.md；状态 qa/m7_v21/item273_stage5j_status.json。其余 regression 全 CLOSED；未运行 runtime/candidate 76 local tests/A74/B/C/seams，未写 adapter/未用真实资源/未 push；Item256 与计数不变。


## Item276：R3 A-KEY-011 v0.4.4 exact contract candidate 独立 QA 复核（2026-12-31）

Candidate ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.4：tip 528b2665b9ec49881ccd105838a4e1c96b696a14 / tree e3565be8764aad314ee6d6e8058e1e5d35e5af77，subject 40e42ab9… / tree 501d6716889cdecefbe0588a79eca90d84e30199，6dea base 祖先、55/55 protected equal；90 新文件全在授权子树，无冻结改动、无新 tag，tip/tree/branch clean。Envelope 18,950/8a7cb37d…c59 与 Architecture 16,763/b9be8ba1…d1c 匹配；manifest 45,710/4b9b46ff…9c9b，20 subject+2 evidence+8 envelope inputs+9 original inputs bytes/SHA 全等，90/90 blob=worktree UTF8 无 BOM。

- **QA verdict HOLD**：HOLD-01 HIGH oracle 对 27/45 ACCEPT records 加 unexpected extra field、旧 alias authorization_evidence_byte_length 仍接受，26/45 加禁键 automatic_recovery 仍接受；validator 全拒 SCHEMA_INVALID。Oracle 未独立强制 additionalProperties/C05，177 vectors 缺该类负例。HOLD-02 MEDIUM crosswalk 45/8/5 IDs 与 1749 refs/2900 calls 全解析，但 53/53 行无 schema path/pointer，technical_input 只有 v04 matrix；legacy diff 仍标 v0.4.1 且未入 v0.4.4 manifest。HOLD-03 MEDIUM git diff --check rc=2（2848 whitespace 行/15 文件，含当前 contract 139 行 CRLF）；.gitattributes -text 保留字节需治理明确或规范化重交。
- 正面：schema 2020-12 57 defs/25 types、37 typed objects closed、三引擎类型集相等；schema/matrix/177 vectors/633 assertions/119 unittests/coverage/45-8-5 resolver/manifest accounting/clean-checkout 全 rc0；9/9 noncanonical audit raw 独立解码证实 noncanonical，validator/oracle/CLI 均 exact AUDIT_RAW_NOT_CANONICAL_V1 rc30；legacy frozen 32/13/11/6/24 及字段/语义一致，new migration_backup_evidence 70 required 中 31 same +39 new（37 list+2 split），旧 auth alias 不在新 schema，C05 禁键不在 schema，owner_recovery_policy required const 于 7 records。
- QA-only audit qa/m7_v21/item276_r3_v044_candidate_audit.py（47,238/13200375…7097，rc0）；evidence docs/qa/m7-v21/evidence/item276-r3-akey011-v044-independent-audit.json（124,079/c737f374…0e0b2）；feedback qa/m7_v21/item276_r3_v044_feedback.json（32,991/d60c8b9c…7380，逐条 45/8/5）；报告 docs/qa/m7-v21/runtime-qa-item276-r3-akey011-v044-contract-candidate-review.md；状态 qa/m7_v21/item276_status.json。未改 candidate/freeze/tag/旧证据，未运行 runtime/A74/B/C/seams，未用真实资源/密钥，未 push；R3 v0.4 未冻结非 norm、A-KEY-011 OPEN、GAP09 未验收，计数不变。


## Item277：Stage5k 369634a8 seventh preliminary 与 Contract 1.2+clarification1/2（2026-12-31）

Exact candidate 369634a83081755de8dfb0dc54f77ce79495a587 / tree 2c77bd887935ff42e159eb3cfed3f2c8d878b25c / sole parent f120463eb955a410d807091b4ed12dbb16dff891；isolated clone clean、6dea 祖先、旧 cfc 非祖先；diff-check 0、55/55 protected equal、vs parent 16 files +5223/-967、vs freeze 50 files。Ruling 8,104/3ceee037…e767、clarification1 7,500/dfa295f8…72ec、clarification2 5,530/f58115c4…5270 匹配。Manifest 121,109/ea074f7a…6f4e，validate 0 errors；Stage1 report 12,856/4393a4be…a6，handoff 5,202/ce0e58d0…df64，closure table 5,588/76b3449b…992d；三归档 raw 4,556,800/259a3555…f97e、prefixed 4,556,800/bb01d4aa…7d4d、ZIP 948,498/6e722d15…ddec；113 regular、TSV 32,046/37e7d7c3…0c67；wheel 358,963/b1b03766…d6bd，40 members，32 import closure 全等。修复版 gate（HEAD 118447d0）输出 item277-stage5k-369634a8-preflight.json（8,349/89e1fe04…804），contained/disjoint/no staging，PRELIMINARY_ABI_ONLY/NOT_READY/NOT_BOUND/NOT_ENROLLED_STAGE1_PRELIMINARY/A74 0/0/74/0。

- **OBS-01 CLOSED_STATIC_STRUCTURAL**；A/C/E CLOSED；B/D/F OPEN，OBS-02 仍 HOLD。A 已精确去掉 reject_code、建立 CLEAR/0 与 NOT_APPLICABLE/null closed success branches、ADS DETECTED 拒绝分支和结构化实际 outcome；C 保持 exact 10 OBS order/flags/identity/close-after-lstat；E 已彻底移除 active precondition 字段，wait/reap values 与 16-event OBS order 合约。D code-stage map 与 schema/outcome 16 分支已修正，但手写 validate_observation_rejection_record 对非 ADS rejection 仍接受 ADS keys，与 JSON Schema 不一致。B 使用错误 domain（adbflow.observation…）、嵌套 JSON 字段，漏 compiled_fixed_root_id/state_root_binding_digest/root_open_mode/root_reparse_or_alias_state，且 CompiledDeployment 无 expected root binding 比对；独立 synthetic formula SHA 候选 afb99d69… vs required 8b21e162…。
- Residual IDs ITEM277-OBS-02_REMAINS_OPEN、B_ROOT_BINDING、D_REJECTION、F_WHOLE_SCHEMA。audit qa/m7_v21/item277_stage5k_audit.py（87,659/600d55c9…ae92，rc0）；evidence docs/qa/m7-v21/evidence/item277-stage5k-independent-audit.json（73,575/11e1a12a…b2b）；报告 docs/qa/m7-v21/runtime-preliminary-abi-369634a8-report.md；状态 qa/m7_v21/item277_stage5k_status.json。未改 candidate/freeze/tag/旧证据、未写 adapter、未运行 runtime/candidate 82 local tests/A74/B/C/seams、未用真实资源/密钥、未 push；Item256/计数不变。


## Item278：R3 A-KEY-011 v0.4.5 exact contract candidate 独立 QA 复审（2026-12-31）

Candidate ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5：tip 5e8e600751b9527c91468784413c7d381b7cc15c / tree f2d38598fa860d696a292bd76b82c4904e08a24e，subject e1a055fa859c2b456658286a87145ab3d8c33b9d / tree 2e358270403d14f91d7a9924d044df8246415b80；base 6dea 祖先、旧 v0.4.4 保留、55/55 protected equal、base..tip 117 new files、range 全授权、diff-check rc0；manifest 98,347/61323d31…b48a7f34、schema 158,213/4baec5fe…2c7ff0，29 subject+2 evidence+9 envelope inputs+9 original copies 全 bytes/SHA 相等，117/117 blob=worktree、UTF-8 无 BOM/NUL，32 authored LF/no trailing whitespace，21 pinned historical exceptions 未变。

- **QA verdict ACCEPT_FOR_NEXT_GOVERNANCE_REVIEW；findings=[]**：HOLD-01/02/03 全部在 exact v0.4.5 独立关闭。独立 oracle closed gate 不 import validator/schema，静态 SHAPES=schema core，semantic dispatch 前调用；shipped 185 cases +QA 自有 4,350 schema-invalid mutations，QA schema/candidate schema/gate/validator/oracle false accepts=0。
- Crosswalk 53/53 rows、208/208 pointers 可解析，45/8/5 IDs 唯一完整；1,770+185 refs 覆盖 362/362 vectors，2,973/114 rule symbols 全解析，无 orphan；legacy 32/13/11/6/24 与 split/防别名/C05 语义全 CLOSED。schema-check/matrix 25、362/362 vectors（50/312，1,373 assertions）、125/125 unittest、closed gate 185、noncanonical 9/9 exact rc30 全 rc0。
- Audit qa/m7_v21/item278_r3_v045_candidate_audit.py（82,059/b5b8d97e…5e13）；evidence docs/qa/m7-v21/evidence/item278-r3-akey011-v045-independent-audit.json（188,919/f901d3ee…be0）；feedback qa/m7_v21/item278_r3_v045_feedback.json（22,757/e3d3ea2a…2025）；报告 docs/qa/m7-v21/runtime-qa-item278-r3-akey011-v045-contract-candidate-review.md（16,277/e1fac839…7dca）；状态 qa/m7_v21/item278_status.json（4,590/6dba0418…0ef5）。不签 signoff/freeze/tag/runtime；未写 adapter、未运行 runtime/A74/B/C/seam、未用真实资源、未 push；A74 0/0/74/0、B14 deferred 无 seams、C5 blocked、19未测/总93 PASS0/NOT_RUN88/BLOCKED5、Item256、formal signoff PENDING_NOT_SIGNED 与 R3 v0.4.5 非冻结非 norm 不变。


## Item279：Stage5l runtime 1e9b781c 第八轮 preliminary 与 Contract 1.2+clarification3（2026-12-31）

Exact candidate 1e9b781c1c7546c81efa387856946a51054d7d3f / tree ffb312f17a2b1a5225e13a24f06fac10b60febc5 / sole parent 369634a8；isolated clone clean、6dea 祖先、cfc 非祖先、diff-check 0、55/55 protected equal、vs freeze 52 files、vs parent 18 files。四权威文件 bytes/SHA 全匹配；manifest 122,080/d1f15f1f…591e validate 0 errors；Stage1 report 11,779/19a76560…076c、handoff 5,646/63a03d69…99c3、closure table 4,532/d7df5c6a…1bb7f；三归档 raw 4,587,520/20ead363…8260、prefixed 4,587,520/b7d183a8…1120、ZIP 957,043/ea7c8673…e720，115 members/TSV 32,655/4c93d026…2781 全等；wheel 360,405/cb1047ec…1566，40 members，32 import closure 全等、无 helper。

- **PRELIMINARY_ABI_ONLY / NOT_READY / adapter NOT_BOUND / actor NOT_ENROLLED_STAGE1_PRELIMINARY / A74 0/0/74/0。OBS-01 CLOSED_STATIC_STRUCTURAL；OBS-02 A–F 全 CLOSED_STATIC；residual IDs=[]。**
- B：exact domain/NUL/canonical flat9，独立与纯函数均得 8b21e162…454e5；变更任一 compiled/deployment/state/root identity 产生不同 digest，非法来源/字段/格式全拒；CompiledDeployment frozen 含 fields，loader 从 live handle+compiled pin 重算并以 hmac compare 常量 07c07026…0456，bind/verify 在 read 前与 return 前比较；实际 OS pin 实算仍 NOT_RUN。
- D/F：16 codes/10 stages/五修正一致；QA 329-case（19 valid/310 reject）四路 schema/validator/result 0 mismatch；15 非ADS ×8 ADS-key污染共120 全拒（含 CORRUPT+-1/CLEAR）；ADS 缺字段/错值/错stage/旧alias/extra 全拒，合法 ADS count 1/2/17 接受。A/C/E/OBS-01 均保持 CLOSED。
- 修复版 gate HEAD 1035ca4b 输出 item279-stage5l-1e9b781c-preflight.json（8,409/09ff9810…3097），contained/disjoint/no staging/atomic，Stage1 ABI/injection/local-exclusion 三项 NOT_RUN。Audit qa/m7_v21/item279_stage5l_audit.py（116,872/75f11d97…61a6b）；evidence docs/qa/m7-v21/evidence/item279-stage5l-independent-audit.json（77,105/94f560a9…271d）；feedback qa/m7_v21/item279_stage5l_feedback.json（21,150/bcb50462…01f1）；报告 docs/qa/m7-v21/runtime-preliminary-abi-1e9b781c-report.md（12,738/b8578ecc…807e）；状态 qa/m7_v21/item279_status.json。未改 candidate/freeze/architecture/旧证据，未写 adapter、未运行 runtime/A74/B/C/seam、未用真实资源、未 push；真实 OS/crypto/ACL/reparse/ADS/durability/离线全部 NOT_RUN，Item256/计数/signoff/R3 未冻结非 norm 不变。


## Item283：frozen R3 v0.4.5 future runtime QA acceptance preparation（2026-12-31）

Remote-verified frozen norm tag adbflow-r3-akey011-trusted-backup-v0.4.5-freeze → tag100b7396… → tip5e8e6007/treef2d38598；Owner Item282 e2943 的 implementation directive 10,081/ad01150c…7657c 仅授权 production code + local synthetic tests。状态为 **QA ACCEPTANCE PREPARATION ONLY**：new runtime candidate 尚未到达、runtime 未运行，formal signoff PENDING_NOT_SIGNED，A74 0/0/74/0、B14 deferred、C5 blocked、19未测、总93 PASS0/NOT_RUN88/BLOCKED5。

- 新计划 docs/qa/m7-v21/runtime-acceptance-plan-r3-v045.md（12,849/fd662c93…09b）定义 future exact candidate identity/ancestry、wheel/archive/import closure/conformance map/frozen pin、zero-arg compiled loader/no caller override/test helper、protected business-only ABI、writer/verifier/proof/journal/consumption/recovery/retirement/migration/shared verifier、failure-closed gates、commands/hooks 与真实资源 NOT_RUN。
- QA-only oracle qa/m7_v21/r3_v045_runtime_acceptance_oracle.py（16,997/74e01588…b2e1a）；schema validator qa/m7_v21/r3_v045_runtime_acceptance_schema.py（10,598/0319528a…a1b56c）；vectors qa/m7_v21/r3_v045_runtime_acceptance_selftest.py（53,278/953e8e3d…0f3d02）。实际 **19/19 PASS、312 assertions、14 groups、rc=0**，覆盖 purposes/P1/AAD/public-only/P0 downgrade、registry/custody、compiled pin/no self-hash、pins/old auth alias/C05、nonce/state-use/replay/DER domain、protected business inputs、pre-r1 journal 11/4/4/consumption/terminal、migration 32/13/11/6/24+C05、lineage/retirement/recovery、closed negatives、ABI/boundary 与 schema/validator self-tests；不 import runtime/candidate。
- Evidence schema qa/m7_v21/r3_v045_runtime_acceptance.schema.json（27,182/62f48358…f985a8）与 template（8,438/a8f3ee3b…25efa）：闭集、2020-12、要求 frozen norm/directive/new runtime artifact/conformance pins、TEST_ONLY scope、independent oracle/no self-proof、9项 real-resource NOT_RUN、pending signoff 与所有 runtime/A74/product/全93/signoff扩展 claims false；validator 拒绝模板冒充 evidence、缺失身份/scope/norm、未知字段及 synthetic masquerade PASS。
- Selftest evidence docs/qa/m7-v21/evidence/item283-r3-v045-runtime-acceptance-selftest.json（14,545/a0e8c17e…a6342）；status qa/m7_v21/item283_status.json。未实现/运行 runtime/A74、未调用真实密钥/OS/crypto、未改 frozen norm/旧证据、未 tag/freeze/push；残余为等待新 exact runtime candidate 后实际 QA gate 与所有真实资源 NOT_RUN。
