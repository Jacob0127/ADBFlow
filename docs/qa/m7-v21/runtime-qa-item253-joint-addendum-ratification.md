# QA ratification：Item253 Architecture-QA joint addendum v1

状态：**QA RATIFIED（规范联合批准）；不签 independent_qa、不执行 runtime/A74、不改冻结 6dea75f2。** 机器记录 `qa/m7_v21/item253_qa_ratification.json`；scope/errata `qa/m7_v21/item253_scope_errata.json`；当前状态 `qa/m7_v21/item254_status.json`。

## 1. 权威输入与独立核对

- Architecture 报告：`C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-item253-qa-actor-addendum-evidence.md`
- 实测 bytes：60,954；独立 SHA-256：`38202cc0c4470459ab5cdb9dc166d0c0e2e680b2485865c8ca60c3dc60c229e7`，与任务给定值一致。
- QA 原字节副本：`docs/qa/m7-v21/authority/item253-qa-actor-addendum-evidence.md`，同 hash。
- 已通读报告 §3–5、§7–8、T01–T15 与 Appendix A（A1–A10），并核对字段表、stage 时序、compiled pin、错误/资源边界。未发现 hash、内容或冻结合同边界矛盾，**无 QA HOLD**。
- QA 结论：**Architecture 与 QA 共同 ratify `ARCH-QA-ITEM253-JOINT-ADDENDUM-v1`**。该批准只发布 QA actor enrollment 的缺失规则与 QA-only verifier；不创建真实 principal/key/registry，不批准 runtime，不替代 future Stage2 exact addendum，也不构成 formal independent_qa_signoff。

冻结 6dea75f2 未改：commit `6dea75f225b86252130b02be914828727a85187a` / tree `51632f327fa57d524b8c77ea8644e310954906c1` / tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda`。joint addendum 不冒称这些算法原属 6dea。

## 2. Trust roles 与不可冒充边界

- Owner / trust admin 是独立受保护管理身份，持有非导出管理密钥；由受保护流程分配 enrollment/anchor/task/window、写 registry generation 并发布最终 build。它不能是 candidate、caller 或普通 QA adapter。
- QA harness principal 必须是为 task 建立的专用 Windows SID/profile（优先一次性 profile 或 VM），持有仅由 QA 提供 possession proof 的非导出 CNG ECDSA P-256 key。普通 owner/candidate/caller 不能读私钥、以该 token 调用或以文本 `VERIFIED` 冒充。生产 runtime 只比对最终 compiled pin、真实 SID/handle；不在每次动作里做在线 enrollment 签名验证。
- QA ordinary issuer/source 为 `QA_TASK_OPERATOR_AUTHORIZED_HARNESS`；QA backup issuer/source 为 `QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP` / `QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP`，backup kind 为 `QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE`。Issuer 与 backup source 必须是不同 anchor、key、principal，不得自证。
- 当前没有上述真实资源；本轮只发布 TEST_ONLY in-memory fixture/oracle，**没有生产入网、没有真实用户密钥**。

## 3. 规范化公式与 proof

QA actor tuple 是封闭六字段：`schema_version="qa_actor_binding.v1"`、`enrollment_id`（UUIDv4）、`actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR"`、`qa_harness_ref`（`^task_[0-9a-f]{8,32}$`）、`os_principal_id`、`credential_key_id`。

`credential_key_id` 是 QA 公钥 canonical DER SPKI 的 SHA-256。`actor_binding_digest = SHA-256(ASCII("adbflow.authorization.actor_binding.v2") || 0x00 || canonical_v1_json_bytes(tuple))`。tuple 不包含 candidate commit/tree、wheel/archive、adapter hash、proof/journal、registry hash、临时 state root 或 K_install；任一项变化不会改变 actor binding，但会要求新 exact build/addendum/preflight。

`backup_source_binding_digest` 使用独立 domain `adbflow.authorization.backup_source_binding.v1`，绑定 enrollment、actor digest、source principal、source key 与 frozen backup kind。QA ISSUER 的 `anchor_binding_digest` 等于 actor digest；BACKUP_SOURCE 使用独立 digest，绝不互换。`source_binding_digest` 与五字段 pin 中的 `deployment_binding_digest` 按报告 §3.2 的 domain-separated canonical 公式实现；未接受公式时不能宣称 pin 完整闭合，本轮已接受。

Enrollment proof 必须双签：Owner 管理密钥签 `adbflow.trust.qa_enrollment.v1` 下的 record core + QA possession proof；QA key 签 `adbflow.trust.qa_enrollment_possession.v1` 下的 record-core SHA-256 + Owner fresh challenge nonce。受保护 verifier 重验签名、challenge 一次性、实际 SID/key/ACL 后才生成 registry。candidate/self-signed/fixture 不能生成正式 proof；公开 digest 不是 bearer secret。

## 4. Registry、窗口与生命周期

`trust-anchors.registry.json` 只可位于独立 current-user ACL config root，不可在 state root、proof、evidence 或 caller 中。完整 raw bytes 按 strict JSON/canonical compact UTF-8、长度与 SHA-256 校验；所有 sibling entry 均 closed schema、anchor_id 全局唯一、binding 非零、strict UTC microsecond 窗口。半开窗口为 `active_from <= now < active_until`，并覆盖 recorded/build/deploy/test 且不超过 task 租期。

每 `(deployment, config_root)` 同时只允许一个 active QA enrollment/task；同一 enrollment 的各 source sibling 必须共享 enrollment/SID/key/task/digest；每个 kind/actor/source/backup-kind 组合只允许一个 active anchor。task 只属于一个 enrollment，RETIRED 后不得复用；更换 SID/key/task/enrollment 都生成新 digest。

6dea registry 只有 `ACTIVE` / `RETIRED`，没有 `REVOKED`。撤销/轮换表达为**新 registry generation** 中的 `RETIRED`，并产生新 enrollment/key/anchor/task/window、新 registry_id/raw hash、新 compiled pin、新 final commit/tree/archives/wheel/manifest/addendum/preflight；旧 registry/addendum/pin/build 永久 audit-only。部署侧禁用旧 OS principal、隔离旧 config/build/credential、重做 preflight；旧 journal/ledger/evidence 原字节不改，旧 consumption 不释放，新 actor 不能接管旧 journal。旧 binary 在离线隔离副本中仍可能存在，若需要不可逆在线撤销必须另立契约。

## 5. 三阶段与 compiled pin 时点

1. **Stage1**：candidate 交稳定 ABI + tentative exact manifest（含 actor auth requirements/known limitations，不含 QA adapter source/hash）。QA preliminary 固定 `PRELIMINARY_ABI_ONLY / NOT_READY / adapter NOT_BOUND / actor NOT_ENROLLED_STAGE1_PRELIMINARY / execution_ready=false`，A74 永远禁止。初检即便没有错误也不能升格 READY/BOUND。
2. **Stage2a**：Owner/trust admin 完成 enrollment、双签/PoP、registry generation 与 immutable raw bytes；QA/Architecture 批准 exact enrollment rules。不是 candidate 自签。
3. **Stage2b**：可信 build 读取 exact registry，生成含五字段 compiled pin（registry_id、raw byte length/SHA、fixed config root、relative path、deployment_binding_digest）的最终 production source/wheel，再提交/打包三归档与 final manifest。不得在已编译/已 pin candidate 上动态晚入网并保留旧 hash。
4. **Stage2c**：Architecture+QA 对精确 registry/pin/final commit/tree/wheels/archives/manifest core 写 addendum；final manifest 的 `stage2_actor_enrollment_ref` 绑定 addendum raw SHA。
5. **Stage3**：QA 才可依稳定 ABI 写 QA-only 真实子进程 adapter；对最终 exact candidate/manifest 重算全部 12 项 checks、三归档/member、registry/pin、静态 ABI/no-injection/local evidence exclusion 和 addendum 后，全部 PASS 才 `FINAL_READY_BOUND`。缺任一 check、adapter NOT_BOUND 或 TEST_ONLY/owner-only pin 只能 PREFLIGHT_BLOCKED/NOT_READY。

Stage2 后任何 source blob、生成模块、wheel/package inventory、archive bytes/hash、manifest、registry raw、pin 或 addendum byte 改变，旧 preflight/adapter binding 自动失效，必须新 final build + 新 manifest/addendum/preflight。当前 preflight closed schema 没有 crypto signature 字段，因此签名保存在 companion enroll/addendum raw bytes 和 schema 外部 envelope；机器强制签名须正式修订预检 schema，本轮不擅自添加字段。

## 6. Schema 1.1、validator 与静态边界

- `qa/m7_v21/runtime_actor_enrollment.schema.json` 从宽松 1.0 骨架收紧为 **1.1**：严格 task regex、enums/consts、closed objects、真实 raw registry/pin/proof 结构、五字段 pin、final build identity、manifest core、TEST_ONLY 与 PRODUCTION_TRUST_BOUNDARY 显式区分；不接受 free-text `VERIFIED` 或旧 `actor_binding_digest_proof` 字段。
- `qa/m7_v21/item253_actor_addendum.py` 是 QA-only 独立 oracle：重算 canonical v2/backup/source/deployment digest、DER SPKI key id、QA/Owner ECDSA P-256 双签、challenge replay、整个 registry raw/all siblings/canonical/SHA/length/observations、compiled pin 反转注入点、final manifest core/identity、lifetime/role/consumption/entry-actor/boundary 模型。它不导入/runtime，不使用真实 CNG/ACL。
- `qa/m7_v21/item249_gate.py` 的 active `validate_actor_enrollment_addendum` 已委托 schema 1.1 verifier；默认 `allow_test_only=false` 且 production time 使用实际 UTC now。TEST_ONLY fixture 只能由 QA 自测显式 `allow_test_only=true` 检查，永不能通过 production Stage2/preflight；旧 runtime delivery/evidence 自测已迁移为 strict fixture + schema-only control record。
- Static boundary 拒绝 production entries/import closure/wheel 中的 fault/cutpoint/schedule/adapter/seam/test hook/`recovery_child`/test-only `CONFIG_ROOT`/`kill_after-N`；QA entry 也不得暴露 test hook/recovery_child/CONFIG_ROOT。candidate 本地真实子进程重启/self-test 只是 local evidence，不能替代 QA 外部 OS 动作。
- External kill 是 Stage3 QA-only adapter 的独立 OS 动作：仅 `E-LOCK-010`、`D-FS-011` 允许，tag `QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY`，只证 process-death recovery 状态机。不得计 B14/C5、REAL_POWER_LOSS、REAL_WINDOWS_ENOSPC、物理耐久、storage reorder 或内部微切点命中；若需要确定性内部命中，仍 NOT_RUN/BLOCKED，须新 Owner 授权/隔离基础设施/契约。

## 7. T01–T15 独立 QA-only 自测结果

实际命令：

```powershell
py -3.14 -B -m qa.m7_v21.item253_selftest --output docs/qa/m7-v21/evidence/runtime-actor-enrollment-addendum-v1-selftest.json
```

实际 rc=**0**，**15/15 PASS（HARNESS_SELF_TEST；所有向量为内存 TEST_ONLY fixture）**。逐项：

| Vector | 独立验证内容 | 结果 |
|---|---|---|
| T01 | Owner ISSUER、QA ordinary/backup ISSUER、QA BACKUP_SOURCE、RETIRED audit 多 sibling；role/source/task/window 正确 | PASS |
| T02 | 固定 tuple 独立重算 v2 digest；QA P-256 PoP + Owner completion 双签；tuple/core/signature byte 篡改与 nonce replay 拒绝 | PASS |
| T03 | closed business request；全部 override 字段拒绝；public digest 非 bearer；零 capability/state write | PASS |
| T04 | 默认 production gate 拒 TEST_ONLY/D2；不能标成 production；text VERIFIED、legacy proof、Owner 伪造 QA 签名、复用管理 key 均拒绝 | PASS |
| T05 | task 缺前缀/大写/7/33 hex/非 hex；Owner 带 task、QA null task、role task mismatch 拒绝 | PASS |
| T06 | 错 actor/source、role 互换、backup kind、重复 anchor、零 digest、逆向窗口、`now==active_until`、未来/过期/RETIRED/发明 REVOKED 拒绝 | PASS |
| T07 | raw registry 缺/多字段、NaN、重复 key、非 canonical、错 length/SHA/ID；弱 ACL/错 owner/ADS/hardlink/reparse/root escape/state-root/缺 observation 拒绝 | PASS |
| T08 | 同 QA SID/key/registry 对第二 root、installation、epoch、task、config generation 的 live-context mismatch 拒绝 | PASS |
| T09 | 旧 pin/新 registry、新 pin/旧 registry、动态加 entry 保留旧 hash、config root 交换、manifest/build/wheel/archive 改动全部拒绝并报 POST_STAGE2/ pin mismatch | PASS |
| T10 | 旋转变更 enrollment/key/task/anchor/registry/build；旧 context/addendum/pin 拒绝；新 actor 不能接管旧 journal；旧 consumption 未改；模型无 delete/release API | PASS |
| T11 | 首次 consumption create-if-absent；同 journal 幂等；换 journal/actor/task/root/epoch/source/raw 或回滚重放拒绝；ledger 不变 | PASS |
| T12 | 独立 backup issuer/source anchor/principal/key 正例；同 anchor/key/principal 自证拒绝；source raw/length/SHA/subject/window mismatch 拒绝 | PASS |
| T13 | provision/bootstrap/native cleanup/migration Owner/QA + 同 author recovery 正例；ordinary cleanup 错带 recovery、换 author/task、internal primitive/direct adapter、错 source 拒绝 | PASS |
| T14 | Stage1 带 addendum/adapter 仍不得 ready；Stage3 缺 check/review/adapter/NOT_RUN 或 TEST_ONLY 阻断；final 后 source/wheel/archive/manifest 改动失效；新外延不得由 6dea waiver | PASS |
| T15 | production seam/test hook/recovery_child/CONFIG_ROOT/kill_after-N 拒绝；local evidence 只能本地产物；external kill 仅两 A case 且不得计 B14/C5/power/ENOSPC/durability/reorder/microcutpoint | PASS |

这些 PASS 是 **QA 独立 oracle/负例通过**，不是 runtime/A74 通过，不采信 candidate selftest，也不说明任何 production actor 已入网。

## 8. Scope / errata 与仍未闭合项

`qa/m7_v21/item253_scope_errata.json` 与 `docs/qa/m7-v21/item253-scope-errata-and-extension-register.md` 已登记：rollback-vs-consumption P1 文字缺陷（未 authored 禁 rollback；迁移 rollback 仅 pre-switch；保留 exact authored one-shot consumption；不得删除/释放/换 journal 重放；`ACTIVE_SWITCHED` 禁 rollback；`NOT_APPLICABLE_ROLLBACK` 禁用）；H-MIG-002 完整 21-field envelope 为 P2 可选扩展非 A74 blocker；全机 single pending 非 6dea 保证；真实 backup manifest/durable verifier 是完整 A74 P0，须新规范；A-KEY-011 在 6dea 无正向 proof-source，OPEN/fail-closed，不得 WAIVE/PASS；私有 `ADBFLOW_90C_V1_DURABLE_BACKUP_V1` 不是 norm。任何 limited-scope 未形成契约的 affected 项只能 NOT_RUN/BLOCKED/PARTIAL。

**未闭合/需真实资源**：专用 QA Windows SID/profile 或一次性 VM；非导出 CNG P-256 key；Owner 独立受保护管理身份/key；独立 current-user ACL config root 与真实 ACL/ADS/reparse/hardlink 负例；可信 build 注入五字段 pin 的 final exact candidate；Architecture+QA exact Stage2 addendum；Stage3 QA adapter 与真实 OS 进程观测；A-KEY-011 proof-source/upgrade；durable backup manifest/verifier。当前仍无 QA-ready candidate。

官方 Stage1 已有 Item252 只读 preliminary 结论：tentative `68e51b8817cb30355e3166e0328e3d08db0d6559` 仍 `PRELIMINARY_ABI_ONLY / NOT_READY`，adapter `NOT_BOUND`、actor `NOT_ENROLLED`；其中 production CONFIG_ROOT/SubprocessAdbTransport seam/internal primitive observability/A-KEY-011 等 blockers 未因本次 ratify 消除。本轮不修改 Item252 报告或候选/manifest。

## 9. 当前计数与声明边界

- A74：PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0；本轮执行 runtime 测试 0。
- B14：DEFERRED_BY_OWNER/NOT_RUN；模拟批准撤回、simulation_executed=false、无 fault/cutpoint/seam。
- C5：资源不可用、未测/未闭合/BLOCKED。
- 总计 93：PASS 0、NOT_RUN 88、BLOCKED 5；非 A 未测 19。
- `formal independent_qa_signoff=PENDING_NOT_SIGNED`；无 all-93/full runtime/H0/product/release/certification/API37/真实设备 PASS；不继承 cfc。

本轮未写/实现 QA adapter，未运行 runtime/A74/B/C/fault/cutpoint/seam，未使用真实/生产用户密钥或实际 enroll production actor，未改冻结 6dea/candidate/旧证据，未 push。
