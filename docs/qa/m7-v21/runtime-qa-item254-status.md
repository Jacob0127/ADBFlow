# Item254：Item253 joint addendum v1、QA actor schema 1.1 与当前门禁状态

| 项 | 值 |
|---|---|
| 状态 | **ITEM253_JOINT_ADDENDUM_V1_QA_RATIFIED_SCHEMA_1_1_ACTIVE_NO_QA_READY_CANDIDATE** |
| QA 分支 / 本轮起点 | `qa/adbflow-v21-m7-runtime-qa-178` / clean HEAD `0c9eae93940be43d09d25554b06c7be3f52bb7e5` |
| 权威输入 | Architecture 报告 `38202cc0c4470459ab5cdb9dc166d0c0e2e680b2485865c8ca60c3dc60c229e7`（60,954 bytes）；QA 原字节副本同 hash |
| QA 裁定 | **QA RATIFIED `ARCH-QA-ITEM253-JOINT-ADDENDUM-v1`**；无 QA HOLD；仅 normal rules/Qa-only verifier，不是 runtime/independent QA 签核 |
| 权威 corrected freeze（未改） | commit `6dea75f225b86252130b02be914828727a85187a` / tree `51632f327fa57d524b8c77ea8644e310954906c1` / tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda`；r2/schema 2.2；APPROVED_FROZEN_AUTHORITATIVE；non-GPG |
| Stage1 当前事实 | 官方 tentative `68e51b8817cb30355e3166e0328e3d08db0d6559` / tree `d5bae6cd4ae0c649ff2a2fe5e9d9c1e7232a92d4` 的 Item252 结论仍 `PRELIMINARY_ABI_ONLY / NOT_READY`；adapter `NOT_BOUND`、actor `NOT_ENROLLED`；不是 QA-ready candidate |
| Stage2 | 无真实/生产 QA principal/key/registry，无 exact protected enrollment addendum，无 final compiled-pin build；TEST_ONLY fixture 绝不作为 production enrollment |
| Stage3 | 未写 QA-only adapter、未绑定、未 `FINAL_READY_BOUND`；A74 禁止 |
| A74 当前 | **PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0**；执行 0 |
| B14 / C5 / 合计 | B14 14 项 `DEFERRED_BY_OWNER/NOT_RUN`（模拟批准撤回、无 fault/cutpoint/seam）；C5 5 项资源不可用未测；非 A 未测 19；总 93 PASS 0 / NOT_RUN 88 / BLOCKED 5 |
| 声明 | formal `independent_qa_signoff=PENDING_NOT_SIGNED`；无 all-93/full runtime/H0/product/release/certification/API37/真实设备 PASS；不继承 cfc；未 push |

## 1. 交付结果

- **Joint addendum v1 已由 QA 独立核对并共同 ratify**：报告 §3–5、§7–8、Appendix A/T01–T15 与字段表一致；规范补齐了原本 6dea 缺失的 QA actor 入网规则，未篡改 6dea 现有 enum/required/closed schema。当前没有真实资源，故 ratification 明确保留 actual enrollment/build/adapter 为未闭合。
- **schema 1.1**：`runtime_actor_enrollment.schema.json` 已替换宽松 1.0；严格 `^task_[0-9a-f]{8,32}$`、UUIDv4、DER SPKI key ID、封闭 cast、v2 actor/backup/source/deployment digest、QA possession + Owner completion、canonical registry raw/all siblings/observation、五字段 compiled pin、final build/manifest core、ACTIVE/RETIRED 窗口、owner-only 禁用、TEST_ONLY/PRODUCTION_TRUST_BOUNDARY 分离。production attestation 另须证明独立受保护 trust-admin identity/key、QA 非导出 key、全 sibling 验证。
- **active gate 收紧**：`item249_gate.py` 的 `validate_actor_enrollment_addendum` 委托 strict 1.1 verifier；默认 `allow_test_only=false`，production uses actual UTC now。TEST_ONLY、旧 1.0 free-text `VERIFIED`、owner-only/候选自签、registry raw/ACL/hash 错配、违反 any sibling/task/window、pin/build/manifest 改变均被拒绝。delivery/preflight/evidence schema 的任务正则已统一为 8–32 lowercase hex。
- **独立 QA oracle 与 T01–T15**：`item253_actor_addendum.py` 只含 QA-only 规则/内存 TEST_ONLY fixtures；`item253_selftest.py` 已覆盖 multi-entry、v2 digest/double signature/PoP、caller override、fixture D2/free-text VERIFIED、task shape、role/window/retired、raw registry & ACL/ADS/reparse/hardlink、cross-root/install/epoch/task、old/new pin/late enrollment、rotation replay、consumption monotonicity、issuer/source separation、protected entry/recovery same-author、Stage1/Stage3 transitions、production injection/test helpers 与 QA external-kill boundary。无真实/生产用户密钥，未实际 production enroll。
- **Scope/errata**：P1 rollback-vs-consumption 解释、H-MIG-002 21-field P2 扩展、全机 single pending、backup manifest/durable verifier P0、A-KEY-011 OPEN/fail-closed、私有 durable label 非 norm、QA external-kill 仅 Stage3 两 A case 的边界，均写入 `item253_scope_errata.json` 与专文；任何一项均不作 runtime waiver。
- **历史保留**：`item250_status.json` 与 `runtime-qa-item250-decision-status.md` 已标记历史/引用并指向 Item254；其原技术结论保留作快照，不再作为可执行 1.0 Stage2 证明。Item245/旧 cfc/旧 selftest evidence 原字节未改。

## 2. 实际执行的 QA-only 验证

| 命令（`py -3.14 -B`） | 实际结果 |
|---|---|
| `-m qa.m7_v21.item253_selftest --output docs/qa/m7-v21/evidence/runtime-actor-enrollment-addendum-v1-selftest.json` | **15/15 PASS、rc=0**；kind `QA_M7_V21_ITEM253_JOINT_ADDENDUM_V1_SELFTEST`；TEST_ONLY in-memory |
| `-m qa.m7_v21.runtime_delivery_selftest --output docs/qa/m7-v21/evidence/runtime-qa-item253-legacy-58-selftest.json` | **58/58 PASS、rc=0**；strict fixture 迁移，TEST_ONLY 被 production gate 拒绝，旧 Item250 文件未重写 |
| `-m py_compile qa/m7_v21/item253_actor_addendum.py qa/m7_v21/item253_selftest.py qa/m7_v21/item249_gate.py qa/m7_v21/runtime_delivery_selftest.py` | rc=0 |
| `-m qa.m7_v21.owner_final_status_selftest` | 28/28 PASS、rc=0 |
| `-m qa.m7_v21.resource_selftest` | 21/21 PASS、rc=0 |
| `-m qa.m7_v21.selftest` | 23/23 PASS、rc=0 |

T01–T15 逐项结果、formula 与 negative vectors 详见 `runtime-qa-item253-joint-addendum-ratification.md` §7；机器结果见 evidence JSON（`results` 15 条均 `status=PASS, actual_rc=0, expected_rc=0`）。这些 PASS 仅为 `HARNESS_SELF_TEST`，不证明 runtime、B14/C5、物理耐久或产品结论。

## 3. 关键文件路径、bytes 与 SHA-256

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `qa/m7_v21/runtime_actor_enrollment.schema.json` | 28,849 | `1a734bb5daba5bef9fea9106fc4aad18ad3abd4d37033c0509173b4c2fdcd290` |
| `qa/m7_v21/item253_actor_addendum.py` | 78,009 | `f9f946a17c270e54e26e6b93d59fdb24411d262cbae208746eb06edd7350787b` |
| `qa/m7_v21/item253_selftest.py` | 59,473 | `96dde24244c802f280b21e706925067ebeab779381cd84137a73c55293dd134a` |
| `qa/m7_v21/item249_gate.py` | 37,462 | `9dc27a3f179d184afd1733d183c32824f4e547842e6f6ea82588a0c583319434` |
| `qa/m7_v21/item253_qa_ratification.json` | 9,001 | `167462ad0812995baf94b6bdda2c0f05b6a786c97397837901e6d9c6270a5045` |
| `qa/m7_v21/item253_scope_errata.json` | 5,588 | `87b9acab5f23dbcb585a9876eb6860403303af7cbe620026c3448691f1360ed6` |
| `qa/m7_v21/item249_new_contract_extensions.json` | 4,308 | `3d44eb9696e7823ba242cdf443f2870a9e64c7782d9f734940cfd6d3f94f0698` |
| `qa/m7_v21/a_only_binding_profile.json` | 138,588 | `17cca11672a59ce031c71c6f8cde9e4daef6de5f155de05cf1ad915b1af0a2f9` |
| `qa/m7_v21/runtime_delivery_selftest.py` | 65,666 | `b808b06bca62dbace0f49938348192a7c632dd40d5f69d8e70678df7ea5bbeeb` |
| `docs/qa/m7-v21/evidence/runtime-actor-enrollment-addendum-v1-selftest.json` | 55,756 | `ff6a186a5cfcde40d31ec7059922c2f9092bd20bd1dd8e1dcf02f88ea3b90493` |
| `docs/qa/m7-v21/evidence/runtime-qa-item253-legacy-58-selftest.json` | 9,934 | `e67399380d4c4ad01d7d33910b3bef0e75bb1f388c7dbf9aa7639555b2fa256c` |
| `docs/qa/m7-v21/runtime-qa-item253-joint-addendum-ratification.md` | 15,392 | `ac5256b052b9b38502b8b52e073cad31ed5e831a5c4a4d8eb91aee4581bb889a` |
| `docs/qa/m7-v21/item253-scope-errata-and-extension-register.md` | 4,746 | `0036e18dc7b3bb33c8c52ac97b7a9c6c3fe603a913bdd4e666924454a80e5fca` |
| `docs/qa/m7-v21/authority/item253-qa-actor-addendum-evidence.md` | 60,954 | `38202cc0c4470459ab5cdb9dc166d0c0e2e680b2485865c8ca60c3dc60c229e7` |

同时更新：`qa/m7_v21/runtime_candidate_delivery.schema.json`（task regex 1.1 对齐）、`runtime_candidate_preflight.schema.json`、`evidence.schema.json`、`item249_architecture_ruling.json`（仅追加 Item253 引用，旧枚举保留）、`README.md`、`runtime-qa-plan.md`、`runtime-a-only-candidate-delivery-contract.md`、`item250_status.json` 与 `runtime-qa-item250-decision-status.md`（历史/引用标记）。当前状态机器文件为 `qa/m7_v21/item254_status.json`，本报告为 `docs/qa/m7-v21/runtime-qa-item254-status.md`。

## 4. 未闭合与待 Stage2 输入

1. **真实 QA principal/key/registry**：尚无专用/一次性 Windows SID/profile 或 VM、非导出 CNG ECDSA P-256 key、Owner/trust-admin 独立管理身份与非导出管理密钥、独立 current-user ACL config root/generation、真实 ACL/ADS/reparse/hardlink negatives、protected ceremony verifier。没有这些只能保持 TEST_ONLY；不能实际 production enroll。
2. **Stage2 exact enrollment/final build**：尚无真实 Stage2a enrollment、Stage2b 五字段 compiled pin 注入的新 final commit/tree/wheel/三归档/manifest、Stage2c Architecture+QA exact addendum。任何晚入网保留旧 hash 或 owner-only pin 仍被拒绝。
3. **Stage3 adapter/观察**：未写/未绑定 QA-only adapter；无真实 unprivileged Windows process/OS observation；无 Stage3 FINAL_READY_BOUND。Stage1 official tentative 仍在 Item252 报告中的 CONFIG_ROOT、SubprocessAdbTransport seam、internal primitive observability 等 blockers 下未 ready。
4. **新契约/资源**：真实 backup manifest/durable verifier（完整 A74 P0）、A-KEY-011 proof-source/upgrade（OPEN/fail-closed）、Owner trusted backup/canonical policy 与 custody；无新批准前不得自创 norm/waiver。H-MIG-002 完整 21-field 是 P2 可选扩展非本身阻断；全机 single pending 非 6dea 保证。
5. **External kill**：仅未来 Stage3 QA 外部 OS 动作；只证 process-death recovery，不计 B14/C5/断电/ENOSPC/物理耐久/reorder/内部微切点。当前未执行、无 fault/cutpoint/seam。

**当前固定结论**：Item253 的 QA-only 规范已共同 ratify、schema 1.1/validator/T01–T15 自测可重现；但无 QA-ready 候选、无 Stage2 生产入网、无 Stage3 adapter、无 A74 执行。A74 仍 PASS 0/FAIL 0/NOT_RUN 74/BLOCKED 0，B14 deferred/NOT_RUN 无 seams，C5 未测，合计 19 未测；formal independent_qa_signoff 仍 PENDING_NOT_SIGNED，无 all-93/full runtime/H0/product/release/认证/API37/真实设备 PASS，不继承 cfc。未 push。
