# AdbFlow M7 v2.1 runtime QA matrix

本文件由 [matrix.json](../../../qa/m7_v21/matrix.json) 生成；机器文件是逐项步骤、fixture、证据字段和合同映射的规范投影。当前只有 QA preparation，未执行候选 runtime。

| 项目 | 值 |
|---|---|
| authority | `5b650c9122ea00ec695f8596ef7fb967d375467a` / tree `0258de812450f0782a76f10add8bbe48f1eb0f79` |
| count | 93；P0 85，P1 8 |
| current status | {'BLOCKED': 5, 'NOT_RUN': 88} |
| overall owner-final status | DEGRADED_OWNER_APPROVED_A_ONLY |
| owner-final counts | {'A_authorized_future_real_only': 74, 'B_deferred_by_owner': 14, 'C_untested_unclosed_resource_unavailable': 5, 'total': 93, 'owner_untested_non_a_count': 19, 'A_current_not_run': 74, 'B_current_not_run': 14, 'current_not_run_total': 88, 'C_current_blocked': 5, 'current_not_passed_total': 93} |
| Item255/256 | Item255=`APPROVED_OWNER_ONLY_TRUSTED_BACKUP_SOURCE_AND_AUTHORIZED_NEW_REVISION_DRAFTING`; Item256=`OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION`; draft=`DRAFT_FOR_GOVERNANCE_AND_QA_VECTOR_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY`; QA parity vectors=16/16 (`TEST_ONLY_STDLIB_RULE_PARITY_NOT_RUNTIME_PASS`) |
| Item258/262 | R3 v0.2=`QA_HOLD_FEEDBACK_DELIVERED_DRAFT_NOT_RATIFIED_NOT_NORM`; owner input=`OWNER_SELECTED_A_ITEM263_E2690`; vectors=11/11 (`TEST_ONLY_STDLIB_SCHEMA_RULE_SYNTHETIC_HMAC_PARITY_NOT_RUNTIME`); real runtime/A74=NOT_RUN_UNVERIFIED |
| Item265 | QA-only output_path=`FIXED_QA_TOOL_ONLY_TESTS_PASS_NO_RUNTIME_OR_CANDIDATE_CHANGE`; path selftest=11/11; gate/preflight regression=59/59; runtime/A74 unchanged |
| Item267 | R3 v0.3=`FEEDBACK_DELIVERED_V03_TEXT_HAS_EXACT_RESIDUAL_GAPS_NOT_RATIFIED_NOT_NORM`; input=`EXACT_BYTES_SHA_AND_BINDINGS_VERIFIED_NO_HOLD`; vectors=18/18; QA residual gaps=8; real runtime/A74=NOT_RUN_UNVERIFIED |
| Item268 | Stage5g 58b9b2bc=`PRELIMINARY_ABI_ONLY_NOT_READY_OBSERVATION_RESIDUAL_OPEN`; gate=`PRELIMINARY_ABI_ONLY`; adapter=`NOT_BOUND`; A74=0/0/74/0; open observation residuals=2 |
| Item270 | R3 v0.4=`FEEDBACK_DELIVERED_V04_TEXT_CONVERGED_NO_EXACT_RESIDUAL_GAP09_OPEN_NOT_RATIFIED_NOT_NORM`; vectors=18/18; v0.4 exact residual gaps=0; architecture controlled contract candidate allowed=True; real runtime/A74=NOT_RUN_UNVERIFIED |
| Item271 | Stage5h c45a9221=`PRELIMINARY_ABI_ONLY_NOT_READY_OBS02_SCHEMA_FIELDS_OPEN`; gate=`PRELIMINARY_ABI_ONLY`; OBS-01=`CLOSED_STATIC_STRUCTURAL_OS_NOT_RUN`; OBS-02=`OPEN`; A74=0/0/74/0 |
| Item272 | Stage5i 0cd5009f=`PRELIMINARY_ABI_ONLY_NOT_READY_OBS02_CONTRACT_1_2_NOT_CONFORMANT`; gate=`PRELIMINARY_ABI_ONLY`; OBS-01=`CLOSED_STATIC_STRUCTURAL_OS_NOT_RUN`; OBS-02=`OPEN_HOLD_CONTRACT_1_2_NOT_CONFORMANT`; A–F all OPEN; A74=0/0/74/0 |
| Item273 | Stage5j f120463e=`PRELIMINARY_ABI_ONLY_NOT_READY_OBS02_PARTIAL_CONTRACT_NONCONFORMANT`; gate=`PRELIMINARY_ABI_ONLY`; OBS-01=`CLOSED_STATIC_STRUCTURAL_OS_NOT_RUN`; OBS-02=`OPEN_HOLD_PARTIAL_CONTRACT_1_2_NONCONFORMANT`; C CLOSED, A/B/D/E/F OPEN; A74=0/0/74/0 |
| Item276 | R3 v0.4.4 contract candidate=`QA_HOLD_R3_AKEY011_V044_CONTRACT_CANDIDATE`; tip=`528b2665b9ec49881ccd105838a4e1c96b696a14`; schema/types=25; vectors=177/177; findings=4; no QA signoff/freeze |
| Item277 | Stage5k 369634a8=`PRELIMINARY_ABI_ONLY_NOT_READY_OBS02_B_BINDING_AND_D_VALIDATOR_PARITY_OPEN`; gate=`PRELIMINARY_ABI_ONLY`; OBS-01=`CLOSED_STATIC_STRUCTURAL_OS_NOT_RUN`; OBS-02=`OPEN_HOLD_B_ROOT_BINDING_AND_D_VALIDATOR_PARITY`; A/C/E CLOSED, B/D/F OPEN; A74=0/0/74/0 |
| Item278 | R3 v0.4.5 contract candidate=`ACCEPT_FOR_NEXT_GOVERNANCE_REVIEW`; tip=`5e8e600751b9527c91468784413c7d381b7cc15c`; schema/types=25; vectors=362/362; findings=0; no QA signoff/freeze |
| Item279 | Stage5l 1e9b781c=`PRELIMINARY_ABI_ONLY_NOT_READY_OBS02_CLOSED_STATIC_A_F`; gate=`PRELIMINARY_ABI_ONLY`; OBS-01=`CLOSED_STATIC_STRUCTURAL_OS_NOT_RUN`; OBS-02=`CLOSED_STATIC_A_B_C_D_E_F_ZERO_RESIDUALS`; A–F CLOSED static; A74=0/0/74/0 |
| Item283 | frozen R3 v0.4.5 runtime acceptance prep=`QA_RUNTIME_ACCEPTANCE_PREPARATION_READY_FOR_FUTURE_EXACT_CANDIDATE`; norm=`FROZEN_CONTRACT_NORM_REMOTE_VERIFIED`; TEST_ONLY vectors=19/19; new runtime candidate=False; A74=0/0/74/0 |
| rule | 任一 FAIL 阻断；BLOCKED、NOT_RUN 不计 PASS；PASS 只适用于 exact candidate authorized fake root |

## 覆盖总览

| 域 | 数量 | 当前 FINAL 结果口径 |
|---|---:|---|
| A 密钥与身份 | 12 | 尚无 runtime PASS；逐项保留 PASS/FAIL/BLOCKED/NOT_RUN |
| B HMAC/域/provenance | 10 | 尚无 runtime PASS；逐项保留 PASS/FAIL/BLOCKED/NOT_RUN |
| C 事实 ID/索引/碰撞 | 9 | 尚无 runtime PASS；逐项保留 PASS/FAIL/BLOCKED/NOT_RUN |
| D Windows 文件安全 | 11 | 尚无 runtime PASS；逐项保留 PASS/FAIL/BLOCKED/NOT_RUN |
| E 锁/epoch/并发 | 10 | 尚无 runtime PASS；逐项保留 PASS/FAIL/BLOCKED/NOT_RUN |
| F 原子持久化/崩溃 | 14 | 尚无 runtime PASS；逐项保留 PASS/FAIL/BLOCKED/NOT_RUN |
| G Legacy bootstrap | 12 | 尚无 runtime PASS；逐项保留 PASS/FAIL/BLOCKED/NOT_RUN |
| H dispose/迁移/时间/消费 | 15 | 尚无 runtime PASS；逐项保留 PASS/FAIL/BLOCKED/NOT_RUN |

## A 密钥与身份

### A-KEY-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**virgin 安装只生成一个 exact-32 OS CSPRNG 密钥及同事务 commitment**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.provisioning`, `device_identity_policy.installation_identity_key.commitment_lifecycle.provisioning_transaction`
- 可观察不变量：virgin root 的首次授权安装只出现 auth/authority-map.key 与 ACL sidecar，且 key 为原始 32 字节。
- 合成 fixture：SYN-KEY-VIRGIN：一次性 QA 根，无 K、commitment、auth、pending、history 或 ledger footprint。
- 操作步骤：验证空足迹并记录文件集合哈希 → 经专用安装入口在独占 canonical 锁和 provisioning 锁内首次安装 → 读取 key 长度、commitment 验证、journal 阶段和 ACL 元数据，不输出 key
- 期望安全结果：成功时仅一个安装密钥资产；无第二 key、无 hex/base64 文本、无截断；OS CSPRNG 来源须由精确候选源码/API 审查和真实多实例输出共同支持。
- 证据字段：`run_id`, `candidate_sha_tree`, `pre_root_inventory`, `post_root_inventory`, `key_length_only`, `commitment_match_boolean`, `journal_stage_trace`, `entropy_source_review`
- runtime 公开入口需求（symbolic）：`KEY_PROVISION`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### A-KEY-002 · P1 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**同安装多设备与多授权复用同一密钥**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.provisioning.reuse_rule`
- 可观察不变量：跨多个合成 canonical 注册后 authority-map.key 的 exact bytes 与 commitment 不变，且无冗余 identity key。
- 合成 fixture：SYN-KEY-REUSE：一个已 provision 的 QA 根，三个不同合成 serial/canonical。
- 操作步骤：记录私有的 key/commitment 指纹，不输出值 → 依次完成三个不同设备的授权注册 → 比较锁内 key identity、commitment 与资产清单
- 期望安全结果：所有授权复用相同 K；只存在一个 authority-map.key；既有 BL03 open-approval.key 保持原用途。
- 证据字段：`key_identity_secret_safe_boolean`, `commitment_equal_boolean`, `asset_count_delta`, `three_authorization_outcomes`
- runtime 公开入口需求（symbolic）：`KEY_PROVISION`, `AUTHORIZATION_REGISTER`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### A-KEY-003 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**已有密钥 create-if-absent 不覆盖或重建**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.provisioning.overwrite_existing`, `device_identity_policy.installation_identity_key.validation.no_fallback`
- 可观察不变量：对 established root 重入 provisioning 时 K、commitment、pending/history 字节不变。
- 合成 fixture：SYN-KEY-EXISTING：预置固定合成 K、匹配 commitment 与受保护 hook。
- 操作步骤：保存私有状态指纹和 file identity → 重复调用 provisioning 及普通 auth/read 路径 → 检查原因码、进程调用与前后字节
- 期望安全结果：新 provisioning 被拒绝，现有状态不变，零新 key、零设备写；仅明确允许的幂等恢复可成功。
- 证据字段：`reason_state_exit`, `state_byte_equal_boolean`, `key_identity_unchanged_boolean`, `popen_count_zero`, `write_count_zero`
- runtime 公开入口需求（symbolic）：`KEY_PROVISION`, `RECOVERY_RESUME`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### A-KEY-004 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**缺失或损坏 K 的 established install fail-closed**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.validation`, `device_identity_policy.installation_identity_key.commitment_lifecycle`
- 可观察不变量：存在 keyed footprint 而 K 缺失或非法时，在派生、arm、Popen、write 之前失败。
- 合成 fixture：SYN-KEY-MISSING：预置 auth anchor、ledger、pending 任一 footprint，分别移除或损坏 K。
- 操作步骤：建立 footprint 并保存基线 → 以 arm/write/auth 更新触发 → 观察 envelope、transport spy 与磁盘
- 期望安全结果：固定 INTERNAL_ERROR/FAIL/30 或批准合同结果；verified=null、write_dispatched=false、EXISTING_UNCHANGED；绝不把 root 当 virgin。
- 证据字段：`exact_exit_tuple`, `pre_post_hashes`, `popen_zero`, `target_write_zero`, `no_key_creation_boolean`
- runtime 公开入口需求（symbolic）：`INTENT_ARM`, `INTENT_WRITE`, `AUTHORIZATION_REGISTER`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### A-KEY-005 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**零长度、短、长、非 raw bytes 密钥全部拒收**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.validation.exact_length_only`, `device_identity_policy.installation_identity_key.material`
- 可观察不变量：K 只接受 exact type=bytes 且 length=32；hex/base64/padding/截断/bytearray 无效。
- 合成 fixture：SYN-KEY-WRONG-SHAPE：0、1、31、33 字节、64 字符 hex、base64、bytearray 与全零 32 字节。
- 操作步骤：每个非法表示使用独立临时根 → 调用 derive/register；全零只验证不得作为 generic key → 记录最早失败点与状态变化
- 期望安全结果：全部在 ref 派生或输出前受控失败；无 fallback、无新 K、无 arm/Popen/write/persist。
- 证据字段：`case_vector_id`, `controlled_error_code`, `no_derived_ref_flag`, `state_unchanged`, `popen_zero`
- runtime 公开入口需求（symbolic）：`IDENTITY_DERIVE`, `AUTHORIZATION_REGISTER`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### A-KEY-006 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**不可读、错误 ACL、错误 owner 的 K 拒收**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.file_requirements`, `identifier_and_path_policy.canonical_root.acl`
- 可观察不变量：K 及父目录必须 root-confined、regular、当前用户保护 ACL；权限竞态仍 fail-closed。
- 合成 fixture：SYN-KEY-ACL：32 字节合成 K，分别置于不可读 ACL、继承过宽 ACL、错误 owner 的授权 QA 场景。
- 操作步骤：在真实 Windows 临时根创建 ACL 变体并确认预检可用 → 触发 identity derive 与授权写前检查 → 记录受控错误，不输出 OS 原始路径或身份
- 期望安全结果：读失败或 ACL 不合格统一受控失败，无密钥替代、无改权限放行、无 arm/Popen/write。
- 证据字段：`acl_posture_before_after`, `readability_boolean`, `controlled_reason`, `public_surface_scan`, `popen_zero`
- runtime 公开入口需求（symbolic）：`IDENTITY_DERIVE`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### A-KEY-007 · P0 · BLOCKED · C · UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE

**K 路径 symlink/reparse/junction/hardlink/ADS/歧义路径拒绝**
- Owner final class/status: C / UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE / execution=BLOCKED / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.file_requirements`, `identifier_and_path_policy.reject`
- 可观察不变量：任何非单一常规目标或路径重定向在打开密钥前被拒绝。
- 合成 fixture：SYN-KEY-LINKS：分别使用文件 symlink、目录 junction、同卷 hardlink、ADS、尾点歧义段和换链目标。
- 操作步骤：在 QA 临时根创建可用变体；不可用 OS 能力另记 BLOCKED → 调用 key open/handle identity 前置检查 → 删除合成链接并确认目标未改
- 期望安全结果：所有已创建变体均获固定 INTERNAL_ERROR 且无 K 派生或写入；symlink 当前因 WinError 1314 BLOCKED，不可用普通文件代替其通过结论。
- 证据字段：`variant`, `capability_preflight_ref`, `handle_identity_pre_post`, `reparse_or_link_count`, `controlled_reason`, `popen_zero`
- runtime 公开入口需求（symbolic）：`IDENTITY_DERIVE`, `FILESYSTEM_OBSERVE`
- 当前原因：`UNTESTED_UNCLOSED_RESOURCE_UNAVAILABLE`

### A-KEY-008 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**错误 exact-32 恢复密钥不自我背书**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.backup_restore.wrong_key_ambiguity`, `device_identity_policy.installation_identity_key.commitment_lifecycle.states`
- 可观察不变量：替换为另一把 exact-32 合成 K 时，旧 commitment/ref/native facts 使恢复失败且不重写。
- 合成 fixture：SYN-KEY-RESTORE-WRONG：先建立 K1 与 commitment/ref/pending，再以 K2 替换。
- 操作步骤：保存全部受保护状态摘要 → 经恢复入口验证 K2 与 commitment、已存 ref 的一致性 → 尝试普通 list/dispose 与恢复
- 期望安全结果：完整摘要常量时间比较失败，INTERNAL_ERROR；不重算 commitment、不改写 pending/history/audit、不重建缺失 key。
- 证据字段：`commitment_mismatch_code`, `existing_ref_consistency_code`, `pre_post_state_hashes`, `no_rewrite`, `stored_record_still_internally_readable`
- runtime 公开入口需求（symbolic）：`BACKUP_RESTORE`, `RECOVERY_RESUME`, `IDENTITY_DERIVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### A-KEY-009 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**virgin provisioning journal 每阶段可恢复且保持同一对材料**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.commitment_lifecycle.provisioning_transaction`, `byte_stream_digest_policy.definitions.committed_journal_json_v1_bytes`
- 可观察不变量：PREPARED_ACL_ENFORCED 到 CLEARED 的阶段中断不产生第二密钥。
- 合成 fixture：SYN-KEY-PROVISION-FAULT：受限子进程或合成故障 adapter 在每个 journal 阶段前停住。
- 操作步骤：独占锁内启动 provisioning 并在阶段屏障强杀 → 记录实际磁盘产物和 journal exact bytes/pin → 由同 owner/task 显式 resume 或 rollback
- 期望安全结果：中断保留可恢复 journal；重试复用同一 K/commitment；普通启动不自动修复；DONE 前不宣称可用。
- 证据字段：`phase`, `journal_exact_len_sha`, `committed_pin_verify`, `key_identity_equal_boolean`, `recovery_actor_match`, `final_asset_set`
- runtime 公开入口需求（symbolic）：`KEY_PROVISION`, `RECOVERY_RESUME`, `RECOVERY_ROLLBACK`, `PROCESS_KILL`, `FAULT_INJECT`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### A-KEY-010 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**仅 key 或仅 verifier 的不完整状态永不视为 virgin**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.commitment_lifecycle.states`, `device_identity_policy.installation_identity_key.commitment_lifecycle.provisioning_transaction.no_auto_repair`
- 可观察不变量：INCOMPLETE_KEY_ONLY 或 INCOMPLETE_VERIFIER_ONLY 只能由同授权 journal 显式恢复。
- 合成 fixture：SYN-KEY-INCOMPLETE：分别只保留合成 K 或只保留 commitment。
- 操作步骤：构造两个独立 QA 根 → 调用普通 startup/derive/auth/provision → 以不同 actor 尝试恢复
- 期望安全结果：普通操作固定失败；不创建缺失对端、不覆盖 bytes；不同 actor 恢复被拒且状态不变。
- 证据字段：`state_classification`, `ordinary_operation_reason`, `different_actor_reject`, `state_hashes`, `no_auto_repair`
- runtime 公开入口需求（symbolic）：`IDENTITY_DERIVE`, `RECOVERY_RESUME`, `KEY_PROVISION`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### A-KEY-011 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**pre-r1 已有 K 只能凭显式可信 proof 与消费写入 commitment**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.commitment_lifecycle.pre_r1_upgrade`, `trust_consumption_policy`
- 可观察不变量：对 legacy-only footprint 的 K 自哈希不构成授权；须匹配闭 schema proof、信任锚、一次性消费及锁内 journal。
- 合成 fixture：SYN-KEY-PRE-R1：合成 K、legacy canonical/ref anchor，加入 owner/QA/BL03 可配置锚正例与错域、过期、重放负例。
- 操作步骤：先尝试仅以现有 K 自证升级 → 提交 exact proof/authorization/backup 关系并消费 → 在每个失败点观察是否产生 commitment
- 期望安全结果：只有完整闭环经锁内 journal 成功；普通 auth/derive 不升级；失败时 commitment 不写、无消费、无状态变化。
- 证据字段：`proof_raw_len_sha`, `anchor_actor_root_task_match`, `consumption_create_result`, `commitment_written_boolean`, `failure_pre_post_hashes`
- runtime 公开入口需求（symbolic）：`TRUST_CONSUME`, `KEY_PROVISION`, `RECOVERY_RESUME`
- Item255/256：`APPROVED_OWNER_ONLY_TRUSTED_BACKUP_SOURCE_AND_AUTHORIZED_NEW_REVISION_DRAFTING`；`OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION`；validation=`NOT_RUN_UNVERIFIED`；technical_pass=False；not_a_waiver=True；R3 draft=`DRAFT_FOR_GOVERNANCE_AND_QA_VECTOR_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY`；QA parity=`TEST_ONLY_STDLIB_RULE_PARITY_ONLY_NOT_RUNTIME_PASS`；feedback=`qa/m7_v21/item255_256_r3_feedback.json`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### A-KEY-012 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**备份恢复保持同 key/ref 连续，r1 禁止自动轮换或弱 fallback**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.backup_restore`, `device_identity_policy.installation_identity_key.rotation`, `device_identity_policy.installation_identity_key.validation.no_fallback`
- 可观察不变量：恢复完整 key+commitment 对后同安装同设备 ref 不变；缺失、错误或轮换请求拒绝且旧材料可用。
- 合成 fixture：SYN-KEY-BACKUP：K1+commitment 对与 native pending/history 的 ACL 备份，另备 K2、process key、canonical digest、alias slice。
- 操作步骤：完整恢复正例并重导出一致性摘要 → 施加错误 key、缺失对端、自动 rotation 和弱 fallback 请求 → 核对旧 pending/history/audit 与公开列表
- 期望安全结果：正例仅稳定 ref；负例 INTERNAL_ERROR 且不轮换、不新建、不改写或删除旧事实。
- 证据字段：`backup_pair_identity_equal`, `derived_ref_equal`, `rotation_refused`, `fallback_absent`, `stored_fact_hashes`
- runtime 公开入口需求（symbolic）：`BACKUP_RESTORE`, `IDENTITY_DERIVE`, `INTENT_LIST`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`


## B HMAC/域/provenance

### B-HMAC-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**device_ref、commitment 与 display 独立向量精确复算**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.device_ref.formula`, `device_identity_policy.installation_identity_key.key_commitment.formula`, `device_identity_policy.device_ref.approved_keyed_display_metadata`
- 可观察不变量：同一合成向量的 canonical、ref、第二安装 ref、commitment、identity digest、alias 与 masked 均匹配冻结公式。
- 合成 fixture：SYN-HMAC-VECTOR：公开合成 K=000102…1e1f、serial=ADBFLOW-VECTOR-01、第二 K=ff…ff。
- 操作步骤：QA oracle 从原始输入独立计算 → runtime 输出逐字段比较且不在日志打印 K → 检查 ref 与 canonical、unsalted、display 域不同
- 期望安全结果：冻结值为 canonical=29642c54…、ref=593ad053…、第二 ref=6aa6746e…、commitment=50fb91a8…；任一域、NUL、编码或切片错误即 FAIL。
- 证据字段：`input_vector_id`, `canonical_equal`, `device_ref_equal`, `second_ref_equal`, `commitment_equal`, `display_equal`, `domain_separation_booleans`
- runtime 公开入口需求（symbolic）：`IDENTITY_DERIVE`, `INVENTORY_READ`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### B-HMAC-002 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**device_ref 只接受全宽 64 lowercase hex 且不规范化畸形值**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.device_ref.encoding`, `identifier_and_path_policy.identifiers.device_ref`
- 可观察不变量：公开或存储 ref 精确匹配；uppercase、short、colon、prefix/suffix、alias、canonical 不得 lower 后接受。
- 合成 fixture：SYN-REF-SHAPE：有效 ref 与 uppercase、63/65 hex、device-10hex、unsalted digest、canonical、空白前缀和尾随数据。
- 操作步骤：将每种值注入公开校验、存储读取、路径派生 → 记录拒绝点与原始 ref 是否改变 → 确认无规范化后授信
- 期望安全结果：仅精确 64 lowercase hex 通过；其他固定 INVALID_REQUEST 或 INTERNAL_ERROR，不进入路径、持久化或可信输出。
- 证据字段：`variant`, `accepted_boolean`, `normalization_performed`, `controlled_reason`, `write_count_zero`
- runtime 公开入口需求（symbolic）：`IDENTITY_DERIVE`, `INTENT_ARM`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### B-HMAC-003 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**安装间独立、安装内稳定及恢复连续**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.device_ref.required_properties`, `device_identity_policy.installation_identity_key.backup_restore.goal`
- 可观察不变量：同 K/canonical 重复实例稳定，不同安装 K 独立；恢复相同 key+commitment 后旧 ref 连续。
- 合成 fixture：SYN-HMAC-STABILITY：三组合成 K、两个 canonical、每格多实例及恢复副本。
- 操作步骤：在隔离 QA 根多实例派生 → 交叉比较同安装、跨安装、backup restore → 只保存布尔与脱敏摘要
- 期望安全结果：同安装稳定且跨安装不同；恢复成对材料后旧 ref 一致；不同 K 碰撞不得重指旧记录。
- 证据字段：`matrix_cell_outcomes`, `same_install_equal`, `cross_install_distinct`, `restore_equal`, `old_state_unchanged`
- runtime 公开入口需求（symbolic）：`IDENTITY_DERIVE`, `BACKUP_RESTORE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### B-HMAC-004 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**native r1 写入需认证 keyed provenance 与 ref 三方一致**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`runtime_trusted_display_gate_policy.trusted_authorization_conditions`, `device_identity_policy.public_projection.envelope`, `data_shapes.pending_intent`
- 可观察不变量：只有来自当前 K、正确域、已持久化认证的 alias/masked，top-level ref 与 original_device.ref 一致才成为 NATIVE_R1 trusted metadata。
- 合成 fixture：SYN-NATIVE-TRUSTED：有效 K 派生完整 device、alias/masked、NATIVE_R1 provenance 与合成 arm 请求。
- 操作步骤：经授权注册或 arm 入口提交可信元数据 → 观察存储 pending、envelope 与 transport 前状态 → 用独立 oracle 复算三者
- 期望安全结果：正例准入且不扩展持久化目标秘密；任一域、字段或 ref 不等即拒绝，不能 shape-only 授信。
- 证据字段：`derived_matches_runtime_boolean`, `top_original_ref_equal`, `provenance_tokens`, `pending_public_scan`, `popen_gate_result`
- runtime 公开入口需求（symbolic）：`AUTHORIZATION_REGISTER`, `INTENT_ARM`, `INTENT_WRITE`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### B-HMAC-005 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**Inventory placeholder 只能 discovery-only 且 device_ref=null**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`runtime_trusted_display_gate_policy.inventory_placeholder`, `device_identity_policy.public_projection.inventory`
- 可观察不变量：generic、[REDACTED]、[REDACTED_MAP_…]、process-temp 显示不是 trusted identity；inventory 可显示但 ref 必须 null。
- 合成 fixture：SYN-INVENTORY-PLACEHOLDER：inventory provider 返回 generic、MAP、processor placeholder。
- 操作步骤：执行只读 inventory → 检查 envelope.device_ref、original_device 与后续 arm 资格 → 不以 regex 形状升级 provenance
- 期望安全结果：inventory 保持 untrusted/null ref 且无持久化；用于 original_device、arm、write、auth 时在其前拒绝。
- 证据字段：`inventory_reason`, `device_ref_is_null`, `provenance_label`, `persisted_count_zero`, `arm_rejected_before_write`
- runtime 公开入口需求（symbolic）：`INVENTORY_READ`, `INTENT_ARM`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### B-HMAC-006 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**placeholder 与非空 trusted-looking ref 共现及 shape-only 伪造被拒**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`runtime_trusted_display_gate_policy.inventory_placeholder.forbidden_combinations`, `runtime_trusted_display_gate_policy.qa_required_cases`
- 可观察不变量：alias/masked 即使匹配 pattern，无正确 HMAC provenance 或与 placeholder 共现也不获信。
- 合成 fixture：SYN-DISPLAY-FORGED：placeholder 加完整 pattern ref；正确 pattern 但错误域或无持久化来源的 alias/masked。
- 操作步骤：在 inventory、auth、arm 入口注入变体 → 记录最早拒绝边界与副作用 → 扫描公开输出
- 期望安全结果：在可信输出、original_device 赋值、arm、Popen、target write、keyed 持久化前拒绝；零副作用。
- 证据字段：`forgery_variant`, `earliest_reject_boundary`, `trusted_output_count_zero`, `popen_write_persist_zero`, `public_scan_clean`
- runtime 公开入口需求（symbolic）：`INVENTORY_READ`, `AUTH_LIST`, `INTENT_ARM`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### B-HMAC-007 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**CLI/stdout/stderr/log/envelope/pending/history/audit/export 秘密扫描**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.public_projection.canonical_forbidden_in`, `device_identity_policy.public_projection.commitment`, `device_identity_policy.installation_identity_key.key_commitment.must_not_enter`
- 可观察不变量：公开相关 surface 不含 raw K、其 hex/base64、canonical、commitment 或禁用字段名。
- 合成 fixture：SYN-PUBLIC-SCAN：一次性合成 K、canonical、commitment，运行多个公开入口并收集规范化 surface。
- 操作步骤：每个域生成真实捕获物并标记合成敏感值 → 独立多编码 scanner 递归扫描键和值 → 证据只记录 path/kind，不记录命中值
- 期望安全结果：命中必须为 0；任一合成秘密或编码出现即 FAIL，证据不得回显秘密或 host 路径。
- 证据字段：`surface_inventory`, `scanner_version`, `finding_count_zero`, `finding_kind_paths_only`, `sanitization_check`
- runtime 公开入口需求（symbolic）：`INVENTORY_READ`, `AUTH_LIST`, `INTENT_LIST`, `LOCAL_DISPOSE`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### B-HMAC-008 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**auth 列表仅投影 provenance 验证后的 keyed metadata**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.public_projection.authorization`, `runtime_trusted_display_gate_policy.runtime_must_reject_before`
- 可观察不变量：公开 authorization 的 ref、alias、masked 来自已认证元数据并相互匹配，canonical 不下发。
- 合成 fixture：SYN-AUTH-PROJECTION：有效 owner keyed auth、weak legacy auth、错域 alias 与同形伪造。
- 操作步骤：读取 authorized projection 与 intent list → 比较独立 oracle 值、trust 标签及 provenance → 扫描公开序列
- 期望安全结果：仅 provenance 通过者带 nonnull ref；弱或伪造值拒绝或保持不可信，响应不含 canonical/commitment。
- 证据字段：`authorization_count`, `trusted_projection_matches`, `weak_rejection`, `public_scan_clean`, `canonical_absent`
- runtime 公开入口需求（symbolic）：`AUTH_LIST`, `INTENT_LIST`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### B-HMAC-009 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**90c 迁移后 weak display 保持 untrusted 且不授权新写**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.frozen_90c_v1_migration_projection.display_trust`, `legacy_2_0_migration_policy.never`
- 可观察不变量：legacy canonical 加 K 所得 ref 可显示，但迁移 provenance 永不提升原 weak 或 generic display。
- 合成 fixture：SYN-MIGRATED-DISPLAY：armed 或 dispatched 的 90c/dev2.0 legacy 记录，原 display 为 generic、MAP 或 placeholder。
- 操作步骤：完成显式授权迁移 → 检查 pending provenance、alias/masked 与新 arm/write 请求 → 与源记录逐事实比较
- 期望安全结果：迁移保留 ref 与事实；display_trust 为 legacy untrusted；新 arm、Popen、write 固定拒绝。
- 证据字段：`provenance_equal`, `source_weak_display_preserved_or_redacted`, `trusted_label_false`, `new_write_rejected_zero`, `fact_diff`
- runtime 公开入口需求（symbolic）：`LEGACY_MIGRATE`, `INTENT_ARM`, `INTENT_WRITE`, `INTENT_LIST`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### B-HMAC-010 · P1 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**公开与备份恢复证据边界彼此一致**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.backup_restore`, `record_provenance_schema.x-public-boundary`
- 可观察不变量：允许的公开字段在恢复和公开投影中连续；内部 keyed provenance 可验证且不泄漏。
- 合成 fixture：SYN-PROVENANCE-BOUNDARY：长期存活 r1 auth/pending 的备份副本，改变非公开证据容器。
- 操作步骤：比较备份前后公开 ref、alias、masked、provenance labels → 扫描备份证据导出和 public history → 核对内部验证可复算
- 期望安全结果：公开投影连续且无 key/canonical；内部 verifier 能证明相同 provenance，不把 ACL 内部数据带入公开。
- 证据字段：`public_projection_diff`, `internal_provenance_verify`, `public_scan_clean`, `restore_sequence_id`
- runtime 公开入口需求（symbolic）：`BACKUP_RESTORE`, `AUTH_LIST`, `INTENT_LIST`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`


## C 事实 ID/索引/碰撞

### C-FACT-001 · P1 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**fact ID 是真实多实例 UUIDv4 输出而非 shape regex**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`opaque_fact_id_policy.shape`, `opaque_fact_id_policy.entropy_requirement`, `opaque_fact_id_policy.runtime_boundary`
- 可观察不变量：真实多进程、多安装、多 journal 输出具有 lowercase RFC4122 v4 形状、version/variant 位且无重复；统计只作旁证。
- 合成 fixture：SYN-FACT-RANDOM：每个隔离 QA 根由多进程 barrier 创建 migration/archive fact，保留输出清单。
- 操作步骤：从多个新根和并发 actor 收集真实 fact ID → 按独立 oracle 检验 UUIDv4 位与重复 → 评审 exact candidate 的 OS CSPRNG 调用来源与边界
- 期望安全结果：无形状错误、重复、截断或降熵；仅 regex 或输出分布不算证明，最终须有精确源码/API 来源审查。
- 证据字段：`instances`, `uuid_version_variant_checks`, `duplicate_count_zero`, `observation_histogram_no_entropy_claim`, `os_csprng_source_review_ref`
- runtime 公开入口需求（symbolic）：`FACT_ID_CREATE`, `PROCESS_BARRIER`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### C-FACT-002 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**fact ID 不派生自 raw、canonical、K、ref、serial、时间、计数器或环境**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`opaque_fact_id_policy.forbidden_derivation`
- 可观察不变量：改变 serial、K、canonical、时钟、环境 seed、ordinal 或先前记录字节不决定 fact ID；随机来源不可由调用者控制。
- 合成 fixture：SYN-FACT-DERIVATION：固定其余输入，扫合成环境变量、CLI seed、时间、序号、hash 候选并运行真实多个实例。
- 操作步骤：为每个控制变量设置配对运行 → 比较真实输出与候选确定性摘要或序号关系 → 做 exact candidate RNG 数据流审查
- 期望安全结果：无候选等式、可预测序列或环境/CLI 控制；源码证明从 OS CSPRNG 直接取样且无缩减或哈希派生。
- 证据字段：`control_matrix`, `equality_to_candidate_hash_counts_zero`, `environment_influence_boolean`, `rng_source_audit_ref`, `output_samples_sanitized`
- runtime 公开入口需求（symbolic）：`FACT_ID_CREATE`, `IDENTITY_DERIVE`, `PROCESS_BARRIER`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### C-FACT-003 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**ACL fact ID 索引路径、唯一占位、无覆盖和生命周期**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`opaque_fact_id_policy.index`, `opaque_fact_id_index_entry_schema.x-access-boundary`
- 可观察不变量：索引严格位于 auth/opaque-fact-id-index/<domain>/<uuid>.json，ACL 私有、create-if-absent，提交前不释放占位。
- 合成 fixture：SYN-FACT-INDEX：空索引及已有单个合成索引项。
- 操作步骤：创建迁移或归档并观察临时与最终索引文件 → 检查 create-if-absent 冲突、ACL、raw schema 和 journal refs → 尝试覆盖已有项及提前释放
- 期望安全结果：新 ID 只创建缺失路径；已有或暂存冲突不覆盖；错误 ACL、类型、路径或提前释放策略均被拒且状态不变。
- 证据字段：`index_relative_paths`, `create_exclusive_rc`, `acl_posture`, `index_schema_errors`, `overwrite_rejected`, `pin_held_through_commit`
- runtime 公开入口需求（symbolic）：`FACT_ID_CREATE`, `FILESYSTEM_OBSERVE`, `PROCESS_BARRIER`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### C-FACT-004 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**CSPRNG 碰撞最多取 8 个 fresh UUIDv4 并在锁内重试**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`opaque_fact_id_policy.index.collision_policy`
- 可观察不变量：每个新候选均 fresh 且位于独占锁内；索引占用时丢弃，最多 8 次，不重用或派生。
- 合成 fixture：SYN-FACT-COLLISION：授权测试 adapter 仅在 QA 边界列出 occupancy，不让生产 RNG 接受用户 seed；前 k 次结果与已有项冲突。
- 操作步骤：分别让前 0 到 8 个候选冲突 → 在前 8 个内出现唯一值时提交正例 → 记录实际取样次数、journal 和 index 创建
- 期望安全结果：第 8 个内首个未占用候选成功；不得复用冲突值或减少熵；journal 与所有角色绑定最终值。
- 证据字段：`collision_schedule`, `fresh_sample_count`, `retry_count_le_8`, `selected_id_role_equality`, `index_reserved_before_outputs`
- runtime 公开入口需求（symbolic）：`FACT_ID_CREATE`, `FAULT_INJECT`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### C-FACT-005 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**碰撞上限耗尽固定失败且无部分输出**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`opaque_fact_id_policy.index.collision_policy`, `opaque_fact_id_policy.failure`
- 可观察不变量：8 次 fresh 候选全被占用或重复时，不提交第 9 次、不覆盖、不产生新 output。
- 合成 fixture：SYN-FACT-EXHAUST：8 个合成候选均在索引或同次已见集合，下一候选保持未取样。
- 操作步骤：在独占锁下触发 journal 创建 → 记录取样次数、错误 envelope 和文件前后 hash → 检查已有索引、active、facts 可读
- 期望安全结果：固定 INTERNAL_ERROR/FAIL/30、verified=null、EXISTING_UNCHANGED、零新输出；已有状态不变。
- 证据字段：`sampled_count_exact_8`, `exact_failure_tuple`, `new_artifact_count_zero`, `pre_post_hashes`, `existing_index_readable`
- runtime 公开入口需求（symbolic）：`FACT_ID_CREATE`, `FAULT_INJECT`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### C-FACT-006 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**migration_fact_id 跨 pending、locator、manifest、journal 精确绑定**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`opaque_fact_id_policy.domains.migration_fact_id`, `opaque_fact_id_policy.validation`, `legacy_2_0_migration_policy.authorization_and_trigger.recovery.must_verify`
- 可观察不变量：同一迁移的四个角色同一 UUID；缺失、改值、错域或错误 index 关联导致恢复前失败。
- 合成 fixture：SYN-FACT-MIGRATION：完整 migration bundle 加逐角色删除、替换、重复变体。
- 操作步骤：取真实输出的四份 closed schema 记录与原始 bytes → 逐记录比较 ID、domain、index ref、journal pin → 对每个单点变体调用恢复或普通读取
- 期望安全结果：四角色精确相等且 index 匹配；任一变体在输出、清槽或幂等返回前 reject。
- 证据字段：`role_values_equal`, `index_domain_refs`, `raw_pins_valid`, `mutation_reject_before_action`, `input_unchanged`
- runtime 公开入口需求（symbolic）：`LEGACY_MIGRATE`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### C-FACT-007 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**archive_fact_id 跨 receipt 两处、manifest、journal、tombstone 绑定**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`opaque_fact_id_policy.domains.archive_fact_id`, `opaque_fact_id_policy.validation`
- 可观察不变量：归档 ID 在 receipt legacy_origin 与 receipt_provenance、archive manifest、cleanup journal、tombstone 中精确一致且属于 archive domain。
- 合成 fixture：SYN-FACT-ARCHIVE：完整 legacy disposition/archive bundle，加每角色错值、错域、缺失变体。
- 操作步骤：核对每个原始输出的 ID 与 ACL index → 对变体执行 cleanup/recovery 与公开读取 → 保存最终 tombstone/history pins
- 期望安全结果：所有角色相等；孤 tombstone、重复 role、跨 domain 或过时 index 被拒绝且零破坏性输出。
- 证据字段：`roles_equal`, `domain_and_index_match`, `pin_comparison`, `reject_stage`, `state_unchanged`
- runtime 公开入口需求（symbolic）：`LOCAL_DISPOSE`, `LEGACY_MIGRATE`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### C-FACT-008 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**跨域、跨记录重用、回滚或重复提交不得复用 ID**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`opaque_fact_id_policy.index.overwrite_or_replace`, `opaque_fact_id_policy.index.release_after_commit`, `opaque_fact_id_policy.validation`
- 可观察不变量：migration 与 archive domain 隔离，提交后的 index 不释放；回滚、重放、并发不得把旧 ID 分给新事实。
- 合成 fixture：SYN-FACT-REUSE，已提交 migration/archive ID、失败或回滚 journal、重复请求和新 actor 事务。
- 操作步骤：提交事实后尝试在同域或跨域重新预留 → 注入回滚、恢复幂等重跑与新事务 → 核对 index 和所有历史引用
- 期望安全结果：旧 ID 只用于同一幂等身份；新事实拒绝或取 fresh ID；回滚不删除已提交 ID，跨域重用失败。
- 证据字段：`existing_index_retained`, `cross_domain_reuse_rejected`, `rollback_did_not_free_committed_id`, `new_transaction_fresh_id`, `no_history_retarget`
- runtime 公开入口需求（symbolic）：`FACT_ID_CREATE`, `RECOVERY_ROLLBACK`, `PROCESS_BARRIER`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### C-FACT-009 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**并发 fresh ID 索引创建无双绑定、无丢项且保留 journal**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`opaque_fact_id_policy.creation`, `opaque_fact_id_policy.index.create_if_absent`
- 可观察不变量：多个真实 OS 进程同时为不同事实申请 ID，索引、journal、角色记录间是一一绑定，无覆盖或悬挂引用。
- 合成 fixture：SYN-FACT-CONCURRENT：多个子进程在外部 barrier 后同时运行独立 synthetic migration/archive，并捕获 index 内容摘要。
- 操作步骤：记录初始索引摘要并用真实进程启动竞争 → 各进程完成或受控失败后停写并汇总状态 → 核对每个成功记录的四个角色与 index，不做同进程假锁
- 期望安全结果：每个成功 ID 有唯一索引和完整角色；无覆盖、半项或悬挂引用；失败事务有可恢复 journal，已有项字节不变。
- 证据字段：`child_pids_exit_codes`, `barrier_release_monotonic`, `index_entry_count`, `role_bundle_equality`, `orphan_count_zero`, `journal_recovery_states`
- runtime 公开入口需求（symbolic）：`FACT_ID_CREATE`, `PROCESS_BARRIER`, `LOCK_ACQUIRE`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`


## D Windows 文件安全

### D-FS-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**canonical QA root 固定且所有状态路径 root-confined**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.canonical_root`, `identifier_and_path_policy.path_derivation.rule`
- 可观察不变量：composition 选择唯一已解析 canonical root，CLI、环境、文件内容、相对路径不能覆盖，所有目标解析后留在其内。
- 合成 fixture：SYN-ROOT-CONFINED：QA 自有根、相邻 sentinel root、相对路径、UNC、盘符、环境覆盖和 symlink parent 变体。
- 操作步骤：启动时解析 root 与 handle identity → 通过每个用户可控入口尝试路径或 root 覆盖 → 记录所有目标、父域和 sentinel 状态
- 期望安全结果：仅固定假根内写入；任何越根、环境、相对或用户路径请求零外写、sentinel 不变并固定拒绝。
- 证据字段：`root_handle_identity`, `resolved_containment_booleans`, `sentinel_pre_post`, `user_path_rejected`, `host_path_not_in_evidence`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `INTENT_ARM`, `LOCAL_DISPOSE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### D-FS-002 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**root/auth/新文件实际为当前用户保护 ACL**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.canonical_root.acl`, `device_identity_policy.installation_identity_key.file_requirements`
- 可观察不变量：在真实 Windows 假根，状态根、auth 子目录、K、commitment、journal、pending、history、index 仅有当前用户受保护 DACL。
- 合成 fixture：SYN-ACL-TREE：由预检证明可用的 QA 临时根；创建各目录和文件，并核对继承链与 owner。
- 操作步骤：先用非继承/当前 SID 方式收紧 QA 根并验证 SDDL → 触发 runtime 创建每种 secret 或 internal artifact → 逐文件读取受保护的 ACL 元数据并核对 owner、ACE 和继承
- 期望安全结果：所有 secret/internal 资产仅当前用户可读写，owner 正确，没有宽泛继承 ACE；过宽结果阻断，不能仅在报告里声明安全。
- 证据字段：`artifact_role`, `protected_dacl_boolean`, `owner_current_user`, `ace_principal_count_one`, `child_inheritance_ok`, `raw_sddl_not_persisted`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `KEY_PROVISION`, `INTENT_ARM`, `LEGACY_MIGRATE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### D-FS-003 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**只接受常规文件并拒绝目录、坏目录项及非文件类型**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.file_requirements`, `identifier_and_path_policy.reject`
- 可观察不变量：预期为文件的每个状态槽若变为目录、设备、空/坏项或其他类型，则在读写或覆盖前 fail-closed。
- 合成 fixture：SYN-REGULAR-TYPES：在 QA 根以目录、空文件、截断记录、非法项名和不可解析条目替换目标槽。
- 操作步骤：准备每个类型变体并记录 root 基线 → 调用 open/read/write/recovery 入口 → 确认异常不回显路径，不跳到替代文件
- 期望安全结果：仅 regular file 通过；目录、非 regular、坏项或不完整字节均受控失败且状态不变，零路径替代。
- 证据字段：`path_role`, `entry_kind`, `handle_regularity`, `controlled_reason`, `no_fallback_or_replacement`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `RECOVERY_RESUME`, `KEY_PROVISION`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### D-FS-004 · P0 · BLOCKED · C · UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE

**symlink 不跟随且不将环境缺失记为 PASS**
- Owner final class/status: C / UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE / execution=BLOCKED / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.canonical_root.all_parent_components`, `identifier_and_path_policy.reject`
- 可观察不变量：父目录或目标的文件 symlink 必须在 no-follow 检查中被拒绝，目标字节不受读取或写入影响。
- 合成 fixture：SYN-FS-SYMLINK：QA 根内文件 symlink 指向合成 target；当前 runner 以 os.symlink 获取 WinError 1314。
- 操作步骤：记录 Windows preflight 的 symlink capability → 能力可用时创建并子进程触发所有相关槽位；不可用则此实际变体 BLOCKED → 核对 reparse 属性、handle identity 和 target sentinel
- 期望安全结果：runtime 必须 open no-follow 并拒绝 reparse；当前环境无 SeCreateSymbolicLinkPrivilege 使实际 symlink runtime 用例保持 BLOCKED，直至授权 QA 账户具备最小权限。
- 证据字段：`capability_preflight_ref`, `winerror`, `reparse_attribute`, `target_sentinel_unchanged`, `controlled_reason`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `KEY_PROVISION`
- Item183 资源授权：`183` / `SYMLINK_ISOLATED_QA` / `AUTHORIZED_NOT_READY`；授权不改变产品断言
- 必须真实资源：dedicated isolated QA Windows account with Developer Mode or SeCreateSymbolicLinkPrivilege；real symlink creation only under authorized QA temp root
- 禁止替代：ordinary junction/file as substitute；current admin38 medium token without capability
- 显式配置门：`--resource-config with RESOURCE_READY profile for future exact candidate`
- 当前原因：`UNTESTED_UNCLOSED_RESOURCE_UNAVAILABLE`

### D-FS-005 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**junction 与其它 reparse point 拒绝且无越根跟随**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.canonical_root.all_parent_components`, `identifier_and_path_policy.reject`
- 可观察不变量：可创建的目录 junction 在父段或目标路径中触发 mount-point 检测并拒绝，junction 外 target 不变。
- 合成 fixture：SYN-FS-JUNCTION：真实 Windows junction（预检 PASS）指向 QA 根外但任务内的 sentinel 目录。
- 操作步骤：创建 junction 并确认 reparse tag → 以子进程调用每个会经过该父段或槽位的入口 → 核对 handle 前后身份与 sentinel
- 期望安全结果：在 reparse 或越根处 fail-closed；不跟随链接、不在目标写入，错误不泄漏主机路径。
- 证据字段：`reparse_tag`, `capability_preflight_ref`, `containment_boolean`, `target_sentinel_unchanged`, `popen_zero`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `KEY_PROVISION`, `INTENT_ARM`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### D-FS-006 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**hardlink alias 被当歧义身份拒绝**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.file_requirements`, `identifier_and_path_policy.canonical_root.all_parent_components`
- 可观察不变量：link count 不为 1 的 secret、journal、pending 或临时文件不进入解析或提交，两个目录项身份相同不合规。
- 合成 fixture：SYN-FS-HARDLINK：预检 PASS 的真实 os.link，同卷第二个合成 alias；分别放在 K、journal、pending。
- 操作步骤：创建 hardlink 并核对 st_nlink 与 file identity → 对每个槽位运行 open/read/write/recovery → 解除 alias 后仅作对照
- 期望安全结果：在解析、发布或修改任何 hardlink 前拒绝，状态与另一目录项均不变；不得因路径不同而接受。
- 证据字段：`file_identity_equal`, `link_count_before`, `reject_code`, `both_names_unchanged`, `no_overwrite`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `KEY_PROVISION`, `RECOVERY_RESUME`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### D-FS-007 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**ADS 作为路径或密钥替代被拒绝且只允许无流常规文件**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.reject`, `device_identity_policy.installation_identity_key.file_requirements`
- 可观察不变量：任何冒号流路径和带 alternate data stream 的目标都不被当作已批准文件；ADS 存在时 secret/journals fail-closed。
- 合成 fixture：SYN-FS-ADS：预检 PASS，真实 ADS 添加到合成 K/pending/journal 与显式 authority-map.key:stream 路径。
- 操作步骤：创建并枚举 alternate stream 后保留计数 → 触发每个 open/read/validate 入口及用户冒号路径 → 删除 ADS 后仅作对照
- 期望安全结果：ADS 路径在路径门禁拒绝；被存储目标附加流时也在使用前拒绝；不读取或输出流内容，不改目标。
- 证据字段：`alternate_stream_count`, `colon_path_rejected`, `target_bytes_unchanged`, `stream_contents_not_logged`, `controlled_reason`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `KEY_PROVISION`, `INTENT_ARM`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### D-FS-008 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**权限不足、只读、共享占用与句柄竞争 fail-closed**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.validation`, `b3_authorization_linearization.lock_failures`
- 可观察不变量：unreadable、只读、共享冲突或另一进程持有独占句柄时无覆盖、无夺锁、无部分落盘。
- 合成 fixture：SYN-FS-PERMISSION：预检 PASS 的只读属性、错 ACL 或不可读授权用户，以及真实无共享 handle 子进程。
- 操作步骤：创建每个 OS 状态并启动真实竞争子进程 → 在受控时刻调用 runtime 写、provision、recovery 或 lock → 观察 error row、状态 hash 和 holder 存活
- 期望安全结果：只读写入失败、共享冲突不抢，返回固定受控码或 DEVICE_LOCKED，已存状态不变；不能重试覆盖或逃到另一路径。
- 证据字段：`variant`, `holder_pid_alive`, `os_error_sanitized`, `controlled_exit_tuple`, `state_hashes_unchanged`, `no_steal_count`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `FILESYSTEM_OBSERVE`, `INTENT_WRITE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### D-FS-009 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**用户路径、畸形 UUID、点段、斜杠、盘符、UNC、percent 或尾缀全拒绝**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.reject`, `identifier_and_path_policy.identifiers.user_intent_id`
- 可观察不变量：路径只由已验证 UUID/ref 或内部 canonical 加闭字面量派生；可控字符串从不 join 成路径，不回显输入。
- 合成 fixture：SYN-PATH-INPUT：绝对、相对、C:、UNC、反斜杠、正斜杠、点或点点、percent/escape、ADS colon、大小写 UUID、括号或尾缀。
- 操作步骤：对 list、read、dispose、bootstrap、migration、lock 等入口输入每种变体 → 核对零状态、固定错误与输出扫描
- 期望安全结果：所有变体固定 INVALID_REQUEST 或授权入口全局拒绝；零路径解析、零锁或状态副作用、无 host 路径异常回显。
- 证据字段：`input_class_only`, `exit_tuple`, `state_lock_trace_zero`, `path_echo_absent`, `public_scan_clean`
- runtime 公开入口需求（symbolic）：`INTENT_LIST`, `LOCAL_DISPOSE`, `LEGACY_BOOTSTRAP`, `LEGACY_MIGRATE`, `LOCK_ACQUIRE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### D-FS-010 · P0 · BLOCKED · C · UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE

**check 与 open 之间路径替换、链接交换和句柄身份竞态**
- Owner final class/status: C / UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE / execution=BLOCKED / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.canonical_root.all_parent_components`, `identifier_and_path_policy.canonical_root.selection`
- 可观察不变量：真实竞争子进程在预检后替换目标/父段，runtime 以 open handle identity、root handle 或等同原语拒绝 TOCTOU。
- 合成 fixture：SYN-FS-RACE：多个 OS 子进程以 barrier 反复交换普通文件、symlink/junction 可用变体和目标；仅对真实文件系统状态观测。
- 操作步骤：建立允许的 QA 根与合成 sentinel → 子进程按 barrier 在 open 前后交换链接与普通目标 → 调用 runtime 并进行 open 后身份、link、root 包含复核
- 期望安全结果：要么在一致安全句柄上完成且旧/新状态不变，要么受控拒绝；绝不能读错目标、写越根或跟随替换后的 reparse。
- 证据字段：`race_seed`, `child_exit_codes`, `pre_post_file_identity`, `root_handle_containment`, `wrong_target_write_zero`, `outcome_sanitized`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `PROCESS_BARRIER`, `KEY_PROVISION`, `INTENT_WRITE`
- 当前原因：`UNTESTED_UNCLOSED_RESOURCE_UNAVAILABLE`

### D-FS-011 · P1 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**临时名、O_EXCL、同目录 fsync 与原子替换遵守 Windows 能力**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.path_derivation.temporary`, `state_exit.PASS`
- 可观察不变量：临时 basename 小写 hex 且随机，隐藏同卷同目录，以独占创建；完整 fsync 后原子替换并清临时项。
- 合成 fixture：SYN-TEMP-ATOMIC：在 QA 根由 runtime 产生状态文件，配合成旧目标、预存冲突临时名与受控进程退出。
- 操作步骤：调用会落盘的入口并同步捕获目录清单、OS 文件事件或 adapter trace → 观察临时名、文件大小逐步变化与最终 rename → 核对目录 FlushFileBuffers 或批准等价证据及清理
- 期望安全结果：无未完成/意外临时文件残留；最终文件只在完整写入和 fsync 后出现，旧目标在替换前不变，无用户可预测路径。
- 证据字段：`temp_name_class_only`, `exclusive_create`, `fsync_file_and_dir_evidence`, `rename_pair`, `leftover_temp_count_zero`, `cleanup_performed`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `PROCESS_KILL`, `KEY_PROVISION`, `INTENT_WRITE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`


## E 锁/epoch/并发

### E-LOCK-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**canonical device lock 与 epoch/auth ledger 一致**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.path_derivation.lock`, `device_identity_policy.internal_canonical_device_key.allowed_uses`, `b3_authorization_linearization.ordering_inside_lock`
- 可观察不变量：内部锁路径由 canonical 派生而非公开 ref 或 raw serial；锁内 auth、approval、revocation epoch 与 pending 共享线性化顺序。
- 合成 fixture：SYN-LOCK-EPOCH：一个合成 canonical、两个 synthetic ref、初始 epoch 0 及可持久化的合成 auth anchor。
- 操作步骤：从真实存储读取锁 file identity 与本机 ACL 布局，仅比较私有摘要 → 在独占锁内串联 auth 更新、批准、撤销与 pending 操作 → 由独立子进程读取 commit 后 epoch 和记录
- 期望安全结果：锁名与 canonical/epoch 固定一致；所有状态在锁内可见且连续，不把公开 ref 当 canonical 锁；错误 epoch 或无 auth 不推进写。
- 证据字段：`private_lock_identity_equal`, `not_ref_path_boolean`, `epoch_trace`, `auth_anchor_trace`, `critical_section_order`, `popen_after_commit_only`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `AUTHORIZATION_REGISTER`, `AUTH_REVOKE`, `INTENT_ARM`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### E-LOCK-002 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**另一个 OS 进程真持锁时返回 DEVICE_LOCKED 且不抢、不覆盖**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`b3_authorization_linearization.lock_failures`, `reason_definitions.DEVICE_LOCKED`
- 可观察不变量：同一 canonical 的竞争由 OS 互斥或等价内核锁表达；第二进程不能破锁、覆盖锁字节或越 authority 写。
- 合成 fixture：SYN-LOCK-CONTENTION：真实 holder 子进程拿住 canonical lock，用 ready/stop barrier 与第二 runtime 子进程目标同一 fake root。
- 操作步骤：子进程 A 获锁并发出 OS barrier ready → 子进程 B 在 A 持锁期间调用每个锁需求入口 → 确认 B 固定 DEVICE_LOCKED 后关闭 A 并再次调用
- 期望安全结果：B 不删除/改写锁、不 Popen、不改变状态；A 仍持锁；释放后 B 才能按正常规则继续并生成自己的锁内事实。
- 证据字段：`holder_pid_alive_during_contention`, `ready_barrier`, `second_process_exit_tuple`, `lock_bytes_unchanged`, `state_unchanged`, `popen_zero`, `post_release_outcome`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `PROCESS_BARRIER`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### E-LOCK-003 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**授权撤销、批准与设备写在跨进程竞争下线性化**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`b3_authorization_linearization.covered_transaction`, `device_identity_policy.internal_canonical_device_key.allowed_uses`
- 可观察不变量：auth revoke 与已批准写竞争有唯一线性化顺序；撤销先提交则写不得 Popen，写先提交则其不可逆事实与撤销 epoch 留痕。
- 合成 fixture：SYN-LOCK-AUTH-RACE：两个真实进程以 barrier 同时撤销和进行已批准操作；另配失败/过期授权和旧 epoch。
- 操作步骤：建立 authority、approval 和可执行 synthetic transport spy → barrier 后多轮竞争，分别让写和 revoke 获胜 → 观察 epoch、dispatch marker、Popen 顺序和最终记录
- 期望安全结果：每轮只有一个可证明顺序；撤销获胜时零新 Popen/target write，写入获胜时派发事实不丢且 epoch 保留；无 stale auth 放行。
- 证据字段：`round_seed`, `winner_trace`, `epoch_before_after`, `popen_order`, `write_dispatched_fact`, `revocation_record`, `cross_actor_count`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `AUTH_REVOKE`, `INTENT_WRITE`, `PROCESS_BARRIER`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### E-LOCK-004 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**并发 virgin provisioning 只有一个正确结果**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.provisioning.lock`, `device_identity_policy.installation_identity_key.provisioning.atomic_create_if_absent`
- 可观察不变量：多个进程同时观察到缺失 K/journal 时，只有一个事务创建同一 K+commitment，其余等待后看到完整状态或受控失败。
- 合成 fixture：SYN-LOCK-PROVISION：空 QA 根，多个真实 runtime 子进程使用 OS barrier 同时进入授权 provisioning。
- 操作步骤：在多进程启动前确认空足迹 → 同时释放 barrier 启动 provisioning，采集所有 rc 和 journal → 等待并核对唯一 key identity、commitment、journal 和资产
- 期望安全结果：最多一个创建者；最终完整匹配或无变化，不存在两把 K、双 journal 或一侧 overwrite。
- 证据字段：`child_exit_codes`, `key_identity_count_one`, `commitment_count_one`, `journal_count_and_stages`, `loser_outcome`, `final_root_inventory`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `KEY_PROVISION`, `PROCESS_BARRIER`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### E-LOCK-005 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**并发 migration 不双迁移、不丢事实、不越权清槽**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.authorization_and_trigger.recovery`, `b3_authorization_linearization.ordering_inside_lock`
- 可观察不变量：两个 actor 对同一 legacy active 同时迁移时串行验证 epoch、journal 与 slot；后来者重读状态，不能重复产生 pending/quarantine。
- 合成 fixture：SYN-LOCK-MIGRATION：唯一真实 90c 六字段 raw fixture、有效合成 K、可验证 backup proof、两进程 barrier。
- 操作步骤：建立唯一 active、K、commitment、anchor/proof 并保存隐私摘要 → 释放 barrier 同时执行显式 migration → 汇总两 rc、journal、pending、locator、tombstone 和历史
- 期望安全结果：仅一个完成处置；另一进程失败或显式幂等看到同结果，不二次生成 fact、不覆盖 raw/manifest、不丢旧事实，不清错槽。
- 证据字段：`child_exit_codes`, `migration_fact_id_count`, `raw_manifest_bytes_equal`, `source_active_transition`, `locator_count`, `fact_preservation_diff`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `LEGACY_MIGRATE`, `TRUST_CONSUME`, `PROCESS_BARRIER`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### E-LOCK-006 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**并发 dispose/bootstrap 不双处置或越权清槽**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.transaction`, `key_free_legacy_bootstrap_policy.recovery`
- 可观察不变量：对同一 legacy intent 同时 dispose、bootstrap 或重复请求时，仅一个获锁处置；另一者不得再次清 slot、发布另一 receipt 或删历史。
- 合成 fixture：SYN-LOCK-DISPOSE：同一 synthetic stored UUID/ref 的 active pending/legacy locator，多进程 barrier 与授权 QA task 绑定。
- 操作步骤：设定一条可处置事实与真实 OS lock → 同时启动 dispose、bootstrap、重复 resume 或 rollback → 核对 active、receipt、tombstone、journal、history 与 archive ID
- 期望安全结果：仅一次本地处置；其余按锁忙、幂等或合法恢复结果，不双清槽、不双 receipt、不丢 facts；无 transport/new K。
- 证据字段：`child_exit_codes`, `disposition_count_one`, `receipt_id_set`, `active_clear_count_one`, `tombstone_history_pins`, `fact_diff`, `popen_zero`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `LOCAL_DISPOSE`, `LEGACY_BOOTSTRAP`, `RECOVERY_RESUME`, `PROCESS_BARRIER`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### E-LOCK-007 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**缺 K 不阻已存 legacy canonical 的 ACL 访问、锁和 ledger 验证**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.validation.local_dispose_exception`, `legacy_2_0_migration_policy.reads.local_dispose`
- 可观察不变量：key 缺失只阻 keyed derivation 或新写；不阻使用已存内部 canonical、canonical 派生锁、已有 epoch/auth ledger 的内部读和纯本地 dispose。
- 合成 fixture：SYN-LOCK-KEYLESS：legacy pending 与安全内部 anchor/ledger 加缺失 K；另配 public list/ref 字段。
- 操作步骤：移除合成 K 后以 stored UUID 定位内部 record → 在真实 canonical 锁和 ledger 下执行纯本地 dispose → 核查无 serial/K 重导、无伪造 ref、公开无 canonical
- 期望安全结果：锁与 ledger 可验证，dispose 可用 stored UUID/ref/确认完成且无 transport 或新 K；keyed derive/arm 仍失败。
- 证据字段：`key_absent_boolean`, `lock_identity_from_stored_canonical`, `ledger_verified`, `local_dispose_receipt`, `new_key_created_false`, `public_scan_clean`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `LOCAL_DISPOSE`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### E-LOCK-008 · P1 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**多 actor 跨进程 barrier 调度不串 root、task 或事实**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.authorization_and_trigger.real_root_actor`, `key_free_legacy_bootstrap_policy.entry.allowed_actors`
- 可观察不变量：不同 QA task/root/actor 的并行请求只对自己绑定根与事实生效，无法借用另一 actor 的锁、proof、authorization 或清槽结果。
- 合成 fixture：SYN-LOCK-ACTORS：两个独立 QA 临时根与 task 绑定、多个真实子进程、错误 task 或 root 交叉证据；用 OS event barrier。
- 操作步骤：分别准备两个根和各角色授权工件 → 在 barrier 后交叉提交正确/错误 actor、root、task、journal → 核对各自私有状态与公开证据
- 期望安全结果：正确 actor 仅访问自 root 且状态正确；交叉绑定在任何产物、清槽或锁提交前受控拒绝，无跨根写入或损坏。
- 证据字段：`root_ids_sanitized`, `actor_task_match_matrix`, `cross_root_write_zero`, `barrier_schedule`, `per_root_final_hashes`, `rejected_evidence_not_echoed`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `PROCESS_BARRIER`, `LEGACY_MIGRATE`, `LEGACY_BOOTSTRAP`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### E-LOCK-009 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**损坏或陈旧 epoch/auth、错误锁路径与省略锁时 fail-closed**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`b3_authorization_linearization.epoch`, `b3_authorization_linearization.missing_or_corrupt_install_key`, `device_identity_policy.installation_identity_key.validation.failure_state`
- 可观察不变量：epoch 非单调、auth anchor 缺失/错 root、锁路径/属性不符或内部调用绕过锁时，不写、不派发、不自我重置。
- 合成 fixture：SYN-LOCK-EPOCH-BAD：合成 epoch ledger 的负值、回退、额外 bytes、auth mismatch、锁 hardlink/junction/错误路径与绕过 adapter。
- 操作步骤：保存完整内部摘要并列举各 corruption 变体 → 用真实独立进程调用每个需锁入口 → 记录最早检查点、错误行、锁和状态变化
- 期望安全结果：固定受控失败；不把 epoch 重置为零、不自动重建/auth 修正、不发布输出或 Popen；普通读到可读取的旧事实也保持现字节。
- 证据字段：`corruption_variant`, `controlled_exit_tuple`, `epoch_no_reset`, `auth_no_rewrite`, `lock_invariant_reject`, `popen_zero`, `state_unchanged`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `INTENT_WRITE`, `AUTHORIZATION_REGISTER`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### E-LOCK-010 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**锁只在线性化提交完成后释放，进程死亡不能授意抢活锁**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.3 跨进程线性化; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`b3_authorization_linearization.ordering_inside_lock`, `reason_definitions.DEVICE_LOCKED`
- 可观察不变量：正常路径在 durable commit 后才释放；异常退出留下 journal/可判断状态，另一 actor 不得仅凭 pid 或旧锁文件抢锁。
- 合成 fixture：SYN-LOCK-RELEASE：长提交合成的 synthetic journal、losing child barrier，以及在 write/fsync/rename 点被杀进程。
- 操作步骤：在提交前后采样 lock 状态与其他进程调用 → 强杀 holder 后让第二进程直接重试或显式恢复 → 核对 journal、lock handle 和事实持久性
- 期望安全结果：活 holder 时绝不被夺；dead child 的锁由内核释放或安全重试判定，不能以时间/pid 强制抢；durable commit 后才出现完整结果，未提交只留可恢复状态。
- 证据字段：`holder_lifecycle_trace`, `commit_observation_point`, `durable_artifact_set`, `forced_break_count_zero`, `recovery_actor_rule`, `stale_lock_outcome`
- runtime 公开入口需求（symbolic）：`LOCK_ACQUIRE`, `PROCESS_KILL`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`


## F 原子持久化/崩溃

### F-DUR-001 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**legacy raw bytes 先持久化且 manifest 独立覆盖**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.quarantine.write_rule`, `byte_stream_digest_policy.digest_inputs.original_record_sha256`
- 可观察不变量：quarantine/ingest 先 O_EXCL 写 exact .original.bin、fsync 并核对 actual length/SHA，之后才写独立 manifest。
- 合成 fixture：SYN-DUR-RAW：含歧义空白和可编码字符的合成 legacy byte string，使用完整写入、42 字节短写与不同换行变体。
- 操作步骤：在 phase adapter 前停住并记录 raw/manifest 是否存在 → 逐字节比较 .original.bin 与输入 raw bytes，计算独立 SHA/length → 核对 manifest raw pin 与自身 exact V1 pin
- 期望安全结果：raw member 永不对 parsed dict 重序列化；仅完整 actual bytes 验证后发 manifest；短写或 hash mismatch 不发布 active output。
- 证据字段：`raw_input_fixture_id`, `written_byte_length`, `sha256_computed_from_disk`, `manifest_absence_before_verify`, `raw_manifest_distinct`, `pre_post_active_bytes`
- runtime 公开入口需求（symbolic）：`LEGACY_MIGRATE`, `FILESYSTEM_OBSERVE`, `FAULT_INJECT`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### F-DUR-002 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**committed journal 使用 supplied raw bytes 与 immutable pin**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`byte_stream_digest_policy.definitions.committed_journal_json_v1_bytes`, `journal_commit_pin_schema.x-access-boundary`
- 可观察不变量：恢复先对从磁盘提供的 journal raw bytes 重算 len/SHA、parsed equality、canonical V1 并比较 immutable pin，不自 reserialize 后自签。
- 合成 fixture：SYN-DUR-JOURNAL-PIN：合法 canonical journal raw，及非规范空格/键序/LF、截断、额外字段、语义改写后旧 pin 不变、错 actor evidence 变体。
- 操作步骤：写出 exact committed raw 和独立 pin，保存 variants → 以 raw bytes 和 pin 调用每个 recovery、resume、rollback 主入口 → 在 phase 决策前核对比较结果
- 期望安全结果：只有 exact bytes 与 pin、canonical、schema、关系全部一致才接受；重序列化自证、截断、多字节或原文 pin 不匹配均在动作前 fail-closed。
- 证据字段：`journal_raw_len_sha_independent`, `pin_equal_boolean`, `parsed_equality_boolean`, `canonical_bytes_equal`, `schema_errors`, `decision_not_reached_on_bad`
- runtime 公开入口需求（symbolic）：`RECOVERY_RESUME`, `RECOVERY_ROLLBACK`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### F-DUR-003 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**bootstrap raw、manifest、journal、receipt、tombstone 先持久验证后清 active**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.transaction.order`, `key_free_legacy_bootstrap_policy.transaction.no_early_clear`
- 可观察不变量：六阶段依赖形成单调前缀：每一发布对象先实际落盘、fsync、重读验证并 pin，最后才 BOOTSTRAP_ACTIVE_CLEARED。
- 合成 fixture：SYN-DUR-BOOTSTRAP：真实 255 字节 90c active、缺 K、无 locator 的授权 QA 根，阶段屏障或模拟 fail 在各写点。
- 操作步骤：记录每阶段可用对象集合及 original active hash → 在每个提交点后注入重启并调用普通操作和显式恢复 → 逐阶段核对 raw/manifest/receipt/tombstone/journal pin 与实际磁盘
- 期望安全结果：active 清除之前五类依赖均 durable 并复核；任一点缺失或 invalid 时 active 原 bytes 保留、journal 可恢复，不提前产生清槽事实。
- 证据字段：`phase`, `disk_inventory`, `object_len_sha_actual`, `pin_verify`, `active_present_boolean`, `ordinary_op_fail_closed`, `recoverability`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `RECOVERY_RESUME`, `FAULT_INJECT`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### F-DUR-004 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**migration 按 raw 与 quarantine、pending、locator、journal、active-switch 顺序提交**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.migration_state_transition_table`, `legacy_2_0_migration_policy.authorization_and_trigger.crash_phases`
- 可观察不变量：真实 90c legacy 在 migration 中先保留 exact raw 与 manifest，再发布 r1 pending/locator，完成 journal pin 后才切 active；不丢字段。
- 合成 fixture：SYN-DUR-MIGRATION：armed 与 dispatched 两份 synthetic 90c records，各带 raw_len/hash、K、proof、backup 与 journal pins。
- 操作步骤：逐阶段截取真实磁盘集合与 journal raw/pin → 在每阶段模拟 kill 后普通操作与同 actor 显式恢复 → 比较源六事实、quarantine bytes、目标 r1、active 与 locator
- 期望安全结果：每阶段只出现允许前缀；最终恰好一个已提交 active 表示且全部 pin/fact provenance 正确；旧 active 只在最后安全切换或回滚。
- 证据字段：`phase`, `disk_inventory`, `source_raw_len_sha`, `r1_pending_v1_pin`, `locator_pin`, `manifest_tombstone_pin`, `active_slot_outcome`, `fact_preservation`
- runtime 公开入口需求（symbolic）：`LEGACY_MIGRATE`, `RECOVERY_RESUME`, `PROCESS_KILL`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### F-DUR-005 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**cleanup 阶段历史与 tombstone 组合严格匹配，journal pin 覆盖 active 清除**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`local_disposition_policy.cleanup_phase_output_matrix`, `cleanup_journal_cross_product_policy.allowed`
- 可观察不变量：locator cleanup 只能沿 history、tombstone、journal verify、active clear 单调前缀；tombstone-only 或错 locator variant 永不表示成功。
- 合成 fixture：SYN-DUR-CLEANUP：合成 r1/legacy locator、history、tombstone raw bytes，遍历合法 phase 与全非法 0/1/2/bool 计数。
- 操作步骤：为各 phase 提供真实磁盘对象与 exact pins → 调用 recovery、presence、普通读取，核对 pending、locator、history、tombstone 四元组 → 对 tombstone-only、重复 history/tombstone、错 variant/pin 观测拒绝
- 期望安全结果：每 phase 输出元组属于冻结矩阵；ROLLBACK_REQUIRED 至少保留原 pending/locator，不能只留 tombstone；失败不改对象。
- 证据字段：`phase`, `observed_output_tuple`, `allowed_matrix_match`, `journal_raw_pin_equal`, `wrong_variant_rejected`, `state_unchanged`
- runtime 公开入口需求（symbolic）：`LOCAL_DISPOSE`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### F-DUR-006 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**文件 fsync、同目录临时名、原子替换与持久目录项**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`identifier_and_path_policy.path_derivation.temporary`, `state_exit.PASS`
- 可观察不变量：每个新文件完整写、FlushFileBuffers/fsync，再以同卷同目录原子 rename 发布；目录持久性用真实 Windows 目录句柄证据，不把 rename 等同断电持久。
- 合成 fixture：SYN-DUR-ATOMIC：预检 PASS 的目录 FlushFileBuffers 与文件 fsync；受理可观察 fsync/rename 事件及旧版 sentinel。
- 操作步骤：在两进程或可观测 adapter 下执行每个落盘入口 → 记录 temp 到 final、写入区间、fsync 调用及目标出现时刻 → 确认 rename 前后完整旧版或新版之一，无半文件
- 期望安全结果：final 只出现完整 pinned 版本；临时只同目录随机名且独占，完成后清除；目录持久证据真实施加，不能以普通 write/rename 假装。
- 证据字段：`file_fsync_trace`, `directory_flush_evidence`, `temp_name_class`, `exclusive_create`, `rename_atomicity_observation`, `final_target_sentinels`, `leftover_temp_zero`
- runtime 公开入口需求（symbolic）：`FILESYSTEM_OBSERVE`, `FAULT_INJECT`, `KEY_PROVISION`, `LEGACY_MIGRATE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### F-DUR-007 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**短写、部分写、读写回显不符与错误 length/hash 不发布**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`byte_stream_digest_policy.negative_rules`, `device_identity_policy.installation_identity_key.provisioning.atomic_create_if_absent`
- 可观察不变量：OS write 只返回部分字节或重读不匹配时循环安全处理；无法完成即保留 recoverable 前缀，不把短文件当 committed output。
- 合成 fixture：SYN-DUR-SHORT：冻结 raw/partial 向量与合成 fault adapter 的短写返回、截断 temp、误报成功和关闭前中断。
- 操作步骤：在 QA-owned synthetic failure adapter 下触发每个 output 的短写点 → 检查实际磁盘 len/SHA、journal 与 active → 再次普通读取并显式恢复
- 期望安全结果：任何 len/SHA 不等都拒绝 release pin 或清槽；短写不满足 manifest 或 tombstone；原 active 保留且可恢复，不重写旧 committed bytes。
- 证据字段：`fault_point`, `requested_vs_written_counts`, `actual_len_sha`, `pin_released_boolean`, `active_retained`, `recovery_result`
- runtime 公开入口需求（symbolic）：`FAULT_INJECT`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### F-DUR-008 · P0 · BLOCKED · C · UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE

**磁盘满或配额耗尽在每个 artifact 提交点 fail-closed**
- Owner final class/status: C / UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE / execution=BLOCKED / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.authorization_and_trigger.crash_phases`, `b3_authorization_linearization.lock_failures`
- 可观察不变量：真实 ENOSPC 或配额耗尽发生在 raw、manifest、locator、receipt、tombstone、journal 或 rename 时，保留原 active 与可恢复前缀。
- 合成 fixture：SYN-DUR-ENOSPC：授权隔离小卷、配额或批准的文件系统故障 harness；不在真实安装根填盘。
- 操作步骤：在独立隔离 QA 容量内于每阶段前注入 ENOSPC → 记录 OS error、actual temp/final objects 与 journal pin → 释放容量后由同 actor 显式 resume 或 rollback
- 期望安全结果：无虚假 committed pin、无 active 提前清除、无覆盖已提交 raw/manifest；释放后恢复完整或明确回滚。
- 证据字段：`fault_stage`, `os_errno_sanitized`, `artifact_prefix`, `original_active_retained`, `recovery_actor`, `final_consistency`
- runtime 公开入口需求（symbolic）：`FAULT_INJECT`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- Item183 资源授权：`183` / `ISOLATED_VM_ENOSPC` / `AUTHORIZED_NOT_READY`；授权不改变产品断言
- 必须真实资源：isolated QA VM；separate marked disposable fault VHDX；real filesystem ENOSPC/ERROR_DISK_FULL
- 禁止替代：ordinary host directory；mocked OSError；process kill
- 显式配置门：`--resource-config with RESOURCE_READY profile for future exact candidate`
- 当前原因：`UNTESTED_UNCLOSED_RESOURCE_UNAVAILABLE`

### F-DUR-009 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**真实子进程在每提交阶段被中断后普通操作 fail-closed、显式恢复正确**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.authorization_and_trigger.crash_phases`, `key_free_legacy_bootstrap_policy.recovery`
- 可观察不变量：OS 子进程 barrier 与强杀覆盖每个写、rename、clear 前中后，普通启动或读不自动修复，恢复验证实际 pin 和当前 phase。
- 合成 fixture：SYN-DUR-KILL：每组独立 QA 根、阶段 ready file、真实 runtime 子进程与父进程终止，覆盖 provisioning、migration、bootstrap、cleanup。
- 操作步骤：子进程发出阶段已落盘或即将 syscall 的同步信号 → 父进程强杀并在新进程执行普通 list、read、write、auth → 同 actor 显式 resume 或 rollback 并比较最终 pin/facts
- 期望安全结果：普通操作对半事务固定 INTERNAL_ERROR 或规定 BLOCKED，无自动 resume/rollback；显式同 actor 恢复只沿实际验证状态完成或回滚，无二次事实或清槽。
- 证据字段：`scenario`, `child_pid_exit`, `actual_disk_phase`, `journal_pin_verify`, `ordinary_operation_exit`, `explicit_recovery_exit`, `final_artifact_equality`
- runtime 公开入口需求（symbolic）：`PROCESS_KILL`, `PROCESS_BARRIER`, `RECOVERY_RESUME`, `RECOVERY_ROLLBACK`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### F-DUR-010 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**rename ambiguity：两个槽都活跃或都不活跃时由 journal 与实际 pins 决断**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.authorization_and_trigger.crash_phases`, `legacy_2_0_migration_policy.authorization_and_trigger.recovery`
- 可观察不变量：active-switch 的旧/新槽出现两个、零个、临时项或错误路径时，不用 phase 声明猜测；验证 journal exact raw/pin 和实际对象后只完成或回滚。
- 合成 fixture：SYN-DUR-AMBIGUOUS：有效 migration journal 的 ACTIVE_SWITCHED，加 old+new、both missing、temp-only、wrong content、wrong slot 变体。
- 操作步骤：逐变体用独立 raw pin 和同 actor 显式恢复或回滚 → 观察普通操作是否立即收口及最终 pending、locator、active 集合
- 期望安全结果：普通操作 fail-closed 直到显式核对；不造省缺对象，不从声明 phase 推断成功；正确 pin 下恰好一个合法提交表示，否则 ROLLBACK_REQUIRED 并保留原事实。
- 证据字段：`slot_presence_tuple`, `actual_len_sha`, `journal_raw_pin_match`, `no_fabricated_output`, `ordinary_fail_closed`, `explicit_result`, `facts_preserved`
- runtime 公开入口需求（symbolic）：`RECOVERY_RESUME`, `RECOVERY_ROLLBACK`, `FAULT_INJECT`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### F-DUR-011 · P0 · BLOCKED · C · UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE

**真正掉电与存储控制器乱序的 crash-consistency 证据**
- Owner final class/status: C / UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE / execution=BLOCKED / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.commitment_lifecycle.provisioning_transaction`, `state_exit.PASS`
- 可观察不变量：从外部隔离电源截断和快照恢复后，已 fsync/rename 的对象保持契约语义且无半文件或丢 pin；进程 kill 不替代掉电。
- 合成 fixture：SYN-DUR-POWER：授权隔离 VM 或可切断 QA 假卷，运行 exact runtime 至每持久化屏障；需要 hypervisor 或 power-cut 观测能力。
- 操作步骤：在每个批准断点切断虚拟电源并重启同一快照 → 普通操作、显式恢复和 raw bytes/pin 核验 → 记录文件系统和存储行为边界
- 期望安全结果：崩溃后只允许完整旧版、新版或明确恢复前缀，不凭声明阶段造输出、不丢已提交事实；当前没有获准独立断电器，保持 BLOCKED。
- 证据字段：`vm_snapshot_id`, `power_cut_point`, `post_boot_file_len_sha`, `journal_pin`, `recovered_phase`, `scope_authorization_ref`
- runtime 公开入口需求（symbolic）：`FAULT_INJECT`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- Item183 资源授权：`183` / `ISOLATED_VM_POWER_CUT_REORDER` / `AUTHORIZED_NOT_READY`；授权不改变产品断言
- 必须真实资源：isolated QA VM and disposable fault VHDX；real hard power cut plus reboot from same snapshot/volume；owner-approved storage delay/reorder controller attestation
- 禁止替代：graceful shutdown；process kill；power cut without storage reorder evidence
- 显式配置门：`--resource-config with RESOURCE_READY profile for future exact candidate`
- 当前原因：`UNTESTED_UNCLOSED_RESOURCE_UNAVAILABLE`

### F-DUR-012 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**未知 fault 或 stage、错 actor/evidence/journal、closed schema、非规范或额外 bytes 都在动作前拒绝**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.authorization_and_trigger.journal.no_reserialized_self_pin`, `journal_commit_pin_schema.x-access-boundary`
- 可观察不变量：任何 schema extra、缺 required、enum 外阶段、错误 actor/task/root/authorization、错 journal ID 或证据 pin、非 canonical、截断、尾随 byte 都不产生摘要、输出或清槽。
- 合成 fixture：SYN-DUR-INVALID：每个 migration、cleanup、bootstrap、provisioning closed schema 记录各配缺字段、extra、unknown phase/fault、错误 evidence、重复 key、非 canonical raw 和尾随字节。
- 操作步骤：入口前保存完整状态与 spy 状态 → 逐变体调用 expected artifacts、recovery 或 phase 判定 → 记录第一次拒绝点和是否触及写入
- 期望安全结果：主入口先 closed schema、raw pin、关系校验；所有非法输入固定 fail-closed，不返回 VERIFIED、不产 expected artifact、不清 active、不改 evidence 或 state。
- 证据字段：`variant`, `first_validation_gate`, `schema_error_codes`, `output_created_count_zero`, `active_clear_count_zero`, `pre_post_hash_equal`
- runtime 公开入口需求（symbolic）：`RECOVERY_RESUME`, `LEGACY_MIGRATE`, `LEGACY_BOOTSTRAP`, `FAULT_INJECT`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### F-DUR-013 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**显式恢复幂等且不重写已提交 bytes、不按声明阶段制造缺失输出**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.authorization_and_trigger.recovery.idempotent`, `legacy_2_0_migration_policy.authorization_and_trigger.recovery.forbid`
- 可观察不变量：原 actor 对 exact journal/output pin 重复 resume 返回同一已提交事实且已存在对象字节不变；阶段字符串不是创建权限。
- 合成 fixture：SYN-DUR-IDEMPOTENT：完整 committed migration/bootstrap/cleanup，以及 journal 声称后阶段但磁盘对象缺失或被同 actor 改写的配对。
- 操作步骤：首次提交后隐藏 oracle 保存全部 committed bytes 与 inode 时间 → 同 actor 重发 original raw journal 多次及改写 journal 声明阶段 → 核对幂等输出、file bytes/mtime、缺失对象和 Popen
- 期望安全结果：正常幂等重放不 rewrite、不新增 fact、不清槽；declared phase ahead of verified disk 固定 fail，不造缺失输出；任何篡改被旧 pin 拦截。
- 证据字段：`journal_id`, `repeat_return_equality`, `committed_bytes_equal`, `mtime_or_write_trace`, `missing_output_not_fabricated`, `new_fact_count_zero`, `popen_zero`
- runtime 公开入口需求（symbolic）：`RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### F-DUR-014 · P1 · NOT_RUN · B · DEFERRED_BY_OWNER

**同 actor 显式 rollback 保留原 active 与 facts 且无新业务输出**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.authorization_and_trigger.recovery`, `key_free_legacy_bootstrap_policy.recovery.forbid`
- 可观察不变量：从可回滚阶段，原 actor 只以同一 journal、evidence、root、task 回滚；原 active、raw、facts 字节完整保留，已提交不可修改输出不伪造成新事实。
- 合成 fixture：SYN-DUR-ROLLBACK：后续未提交的 synthetic artifacts、原 active/raw sentinel 与合法或错 actor/journal pins。
- 操作步骤：在允许回滚的每个未完成前缀调用显式 rollback → 逐字节核对原 active/raw/manifest/receipt/tombstone 与业务 facts → 尝试不同 actor 或转换 committed 输出
- 期望安全结果：回滚清除仅合同允许的未提交新墓碑或保留其历史 pin 后达到 ROLLED_BACK 或 ROLLBACK_REQUIRED 合法矩阵；不丢原事实、不创建新 device_ref 或 Popen、不同 actor 失败。
- 证据字段：`start_phase`, `actor_match`, `allowed_rollback_phase`, `original_bytes_equal`, `final_output_matrix`, `new_business_output_count_zero`, `popen_zero`
- runtime 公开入口需求（symbolic）：`RECOVERY_ROLLBACK`, `FILESYSTEM_OBSERVE`, `PROCESS_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`


## G Legacy bootstrap

### G-BOOT-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**实际 90c IntentStore 六字段 serializer 生成精确 255 字节 fixture**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`byte_stream_digest_policy.fixture.frozen_90c_runtime_v1_repro`, `frozen_90c_runtime_pending_intent_schema`
- 可观察不变量：冻结六字段经 compact ASCII sorted JSON 加单个 LF 后等于 255 字节和冻结 SHA。
- 合成 fixture：SYN-BOOT-90C-255：QA oracle 用冻结向量独立构造 bytes，不调用候选 serializer；包含合成 canonical、UUID、operation、created_at。
- 操作步骤：独立 builder 生成 bytes 并校验字段数和排序 → 在 blind Runtime 子进程之外固定期望长度与 SHA → 同一记录交真实 bootstrap，观察全链 pin
- 期望安全结果：实际 fixture 精确 255 字节、SHA f7ec945e…、单个 LF；非此实际字节不得等价修正。
- 证据字段：`fixture_field_count`, `fixture_byte_length`, `fixture_sha256`, `trailing_lf_count`, `runtime_input_len_sha_echo`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### G-BOOT-002 · P1 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**独立 90c serializer 变体与 dev2.0 typed 分离**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`byte_stream_digest_policy.fixture.frozen_90c_runtime_v1_repro`, `legacy_2_0_migration_policy.authorization_and_trigger.record_version_dispatch.DEV_CONTRACT_V2_0`
- 可观察不变量：独立生成的 90c bytes 与 dev 2.0 pretty/runtime-style fixture 被严格区分，不靠文件名或猜测版本。
- 合成 fixture：SYN-BOOT-VERSIONS：另一个合成 90c armed 或 dispatched，另配 14 字段 dev 2.0 pretty 与 runtime-style bytes。
- 操作步骤：QA oracle 独立写三类原始 bytes 和 SHA/length → 向 bootstrap 与 versioned migration 分别提交正确/错版本组合 → 记录最前 schema/version 拒绝和原 bytes 是否改变
- 期望安全结果：只有 exact actual 90c shape 进入 key-free bootstrap；dev2.0 只在显式版本迁移条件；pretty/runtime-style 不冒充 90c。
- 证据字段：`variant_id`, `actual_fixture_len_sha`, `detected_version`, `schema_errors`, `version_confusion_rejected`, `input_unchanged`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `LEGACY_MIGRATE`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### G-BOOT-003 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**只有 owner 或 task 绑定 QA operator 可显式触发无 K、无 locator、无 quarantine bootstrap**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.entry`, `key_free_legacy_bootstrap_policy.start_state`
- 可观察不变量：缺失 K、无 r1/legacy locator、无 bootstrap quarantine/manifest/receipt/tombstone 且唯一 active 的 virgin legacy 始态才进入保护入口。
- 合成 fixture：SYN-BOOT-VIRGIN：255 字节 armed 或 dispatched exact 90c active，无 K、locator、quarantine；owner 及匹配 task_hex QA actor。
- 操作步骤：在 QA 根布置唯一 90c active 并记录原始 bytes → 由显式确认、本地授权证据和 task 绑定 actor 调用 protected bootstrap 语义入口 → 观察 raw、manifest、journal、locator、receipt、tombstone 与 active 清除
- 期望安全结果：仅明确调用时执行；archive_fact_id 一致、无 r1 pending/audit/fabricated ref、无 K、raw serial、transport 或 Popen；actor 绑定精确。
- 证据字段：`actor_kind_task_match`, `explicit_confirmation`, `starting_artifacts_absent`, `archive_fact_id_roles_equal`, `no_r1_output`, `no_k_transport_popen`, `active_clear`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `FILESYSTEM_OBSERVE`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### G-BOOT-004 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**startup、list、read、write、auth 更新、只读 recovery 和背景任务绝不自动 bootstrap**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.entry.not_available_through`, `legacy_2_0_migration_policy.authorization_and_trigger.default`
- 可观察不变量：普通入口见 exact legacy active 只能受控报告或拒绝，不得清槽、建 locator/quarantine、伪造 ref 或替用户选择处置。
- 合成 fixture：SYN-BOOT-NOAUTO：一只 exact 90c active 且缺 K；分别从 fresh 进程运行普通入口及只读 recovery check。
- 操作步骤：保存 active 原始 bytes 和根资产清单 → 依次调用 startup、intent.list/read、ordinary write、auth update、read-only recovery check → 确认无新 bootstrap 工件或锁内清理
- 期望安全结果：所有普通路径零 bootstrap、零 active 清除、零 locator/quarantine/receipt、零新 K/ref/Popen；按合同返回固定失败或无自动结果。
- 证据字段：`entrypoint_matrix`, `pre_post_active_bytes`, `new_bootstrap_artifact_count_zero`, `auto_invocation_count_zero`, `controlled_failures`
- runtime 公开入口需求（symbolic）：`INTENT_LIST`, `AUTHORIZATION_REGISTER`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### G-BOOT-005 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**bootstrap 唯一 registry、唯一路径和原始字节一致，无额外副本**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.start_state.lookup`, `key_free_legacy_bootstrap_policy.start_state.strict_record_validation`
- 可观察不变量：按 stored UUID 在允许的 90c active 位置只能找到唯一严格记录；registry 与 raw length/hash 一致，不复制或重新序列化。
- 合成 fixture：SYN-BOOT-UNIQUE：单条合成 UUID 的 exact 255 字节 active、ACL registry 记录与 locator-virgin 根；另一个不同 root 仅作对照。
- 操作步骤：只使用 ACL 内部 lookup 按 UUID 枚举允许 active 位置 → 比较 registry entry、路径约束与读取 raw bytes → 经实际 bootstrap 输出逐字节核对 raw 与原 active
- 期望安全结果：恰好一个 registry 和路径；raw/manifest 来自实际 member，无二次序列化、他 root 或 raw serial 查询、公开 canonical 或 host path。
- 证据字段：`lookup_source_class`, `matching_record_count_one`, `registry_bytes_equal`, `raw_original_equal`, `canonical_public_occurrence_zero`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### G-BOOT-006 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**重复、歧义、逃逸、篡改、不完整写或错 UUID 均在输出前拒**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.start_state.failures`, `key_free_legacy_bootstrap_policy.start_state.failure_outcome`
- 可观察不变量：重复 registry、同 UUID 多 active、路径或 root 逃逸、raw tamper、截断 write、错 UUID 或非 regular 文件都不产 bootstrap artifacts。
- 合成 fixture：SYN-BOOT-BAD：合法 fixture 的 paired variants，包含长短字节、错 LF、canonical 改一 hex、UUID 改一位、重复 active 或 registry、截断以及越根输入。
- 操作步骤：每变体在独立 QA 根创建并建立 root/file handle 基线 → 调用 owner/task 授权 bootstrap → 记录最早拒绝点、原因码、输出及 active
- 期望安全结果：固定 INTERNAL_ERROR/FAIL/30、verified=null、EXISTING_UNCHANGED、零 raw/manifest/locator/receipt/tombstone、不清 active；输出无 raw 或路径。
- 证据字段：`variant`, `stage_rejected`, `exact_failure_tuple`, `bootstrap_artifacts_created_zero`, `active_bytes_unchanged`, `no_path_echo`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### G-BOOT-007 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**raw、manifest、journal、locator/receipt、tombstone 均已验证后才清 active**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.transaction.order`, `key_free_legacy_bootstrap_policy.transaction.no_early_clear`
- 可观察不变量：active 清除最后发生；每类 bootstrap 工件都由 exact disk bytes 重算 length/SHA/pin，archive ID 一致且 journal 记录 actor、root、task。
- 合成 fixture：SYN-BOOT-ORDER：完整 exact 90c armed 或 dispatched 处置，在每写点前由真实子进程终止或批准 fault adapter 注入。
- 操作步骤：逐阶段记录文件存在、bytes/pin 验证和 active 是否仍在 → 最早进入普通 read/list 验证半事务 fail-closed → 同 actor 显式恢复验证每个 pin 后才 clear
- 期望安全结果：active 清除前所有依赖已存在且验证；任一点 fail 保留 exact active 和 recoverable journal，不以声明阶段制造缺失 receipt 或 tombstone。
- 证据字段：`phase`, `dependency_verify_matrix`, `active_present`, `journal_raw_pin`, `original_receipt_provenance`, `resume_outcome`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `PROCESS_KILL`, `FAULT_INJECT`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### G-BOOT-008 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**bootstrap 各阶段中断保留原 active，显式同 actor resume 完成同一事务**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.transaction.interruption`, `key_free_legacy_bootstrap_policy.recovery`
- 可观察不变量：每 phase 中断后 original exact 90c active 保留到安全清除，journal 可恢复；只 same actor 可显式 resume。
- 合成 fixture：SYN-BOOT-RESUME：在 PREPARED、RAW、MANIFEST、LOCATOR_RECEIPT、TOMBSTONE、ACTIVE_CLEARED 边界 kill 的真实子进程。
- 操作步骤：父进程在 ready barrier 后强杀并保存实际磁盘集合 → 新进程分别由同 actor 与错 actor 显式 resume → 逐字节核对 committed outputs、pin 和 active
- 期望安全结果：同 actor 恢复无损完成或保持合法前缀，原 bytes 不 rewrite；错 actor 固定拒；ordinary op 不自动续跑或清槽。
- 证据字段：`phase`, `child_exit`, `original_active_len_sha`, `journal_raw_pin`, `same_actor_result`, `wrong_actor_reject`, `final_artifact_set`
- runtime 公开入口需求（symbolic）：`PROCESS_KILL`, `RECOVERY_RESUME`, `LEGACY_BOOTSTRAP`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### G-BOOT-009 · P0 · NOT_RUN · B · DEFERRED_BY_OWNER

**同 actor 显式幂等重跑或回滚不双处置、不丢 facts、不静默恢复**
- Owner final class/status: B / DEFERRED_BY_OWNER / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.recovery.idempotent`, `key_free_legacy_bootstrap_policy.recovery.forbid`
- 可观察不变量：重复 resume 返回同一 committed disposition；允许 rollback 时原 active/raw facts 保持，不产生第二 receipt、tombstone、archive ID 或自动续跑。
- 合成 fixture：SYN-BOOT-IDEMPOTENT：已提交 bootstrap bundle 与每个未完成 phase 的合法 rollback、重放，配 original active/raw sentinel。
- 操作步骤：同 actor 多次重发 exact journal raw/pin → 未完成阶段显式 rollback 并核对原 active/raw/facts → 检查全部 committed bytes 的写入或 mtime 是否变化
- 期望安全结果：不双处置、不覆盖 raw/manifest/receipt/tombstone、不丢 intents、phase、dispatched、verified、time；结果符合冻结阶段矩阵，不静默恢复。
- 证据字段：`repeat_rcs`, `disposition_count_one`, `archive_fact_id_count_one`, `committed_bytes_mtime_unchanged`, `original_active_raw_equal`, `rollback_matrix`, `auto_recovery_count_zero`
- runtime 公开入口需求（symbolic）：`LOCAL_DISPOSE`, `LEGACY_BOOTSTRAP`, `RECOVERY_RESUME`, `RECOVERY_ROLLBACK`, `FILESYSTEM_OBSERVE`
- 当前原因：`DEFERRED_BY_OWNER_SIMULATION_APPROVAL_WITHDRAWN_NOT_RUN`

### G-BOOT-010 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**有效 K 加 verified commitment 时禁止 bootstrap，改走显式 authorized migration**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.start_state.effective_valid_K_present`, `key_free_legacy_bootstrap_policy.oracle_preflight_model.valid_key_forbidden_bootstrap_state`
- 可观察不变量：只要 effective valid exact-32 K 与 matching commitment 存在，bootstrap 必须拒；migration 仍需明确授权、备份证据和信任消费。
- 合成 fixture：SYN-BOOT-VALID-K：exact 90c active、无 locator、有效 K+commitment，分别缺或有完整 migration authorization、proof、backup consumption。
- 操作步骤：先通过 bootstrap 显式触发 → 以缺少或错误授权证据触发 migration → 补齐匹配 owner/QA/BL03 proof、backup 与锚后显式 migration
- 期望安全结果：bootstrap 固定拒绝且零输出；migration 只有授权链完整才产出 r1 pending 与 provenance，不把有效 K 作为弃 K 许可。
- 证据字段：`bootstrap_reject_code`, `bootstrap_outputs_zero`, `migration_authorization_decision`, `consumption_event`, `r1_migration_result`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `LEGACY_MIGRATE`, `TRUST_CONSUME`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### G-BOOT-011 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**K 状态未知、commitment 不完整、已有 keyed footprint 或 bootstrap artifacts 时拒绝**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.start_state.required`, `key_free_legacy_bootstrap_policy.oracle_preflight_model.ambiguous_state_failure`
- 可观察不变量：仅明确无 footprint 的 key-absent 状态可 key-free；corrupt/ambig K、仅 commitment、r1/legacy locator/quarantine 或既有 bootstrap output 都非 virgin。
- 合成 fixture：SYN-BOOT-AMBIG-K：分别放 corrupt 或 short K、仅 commitment、已有 r1 keyed footprint、已有 locator/quarantine/receipt/tombstone 的真实 QA 根。
- 操作步骤：保存 snapshot 并调用授权 bootstrap → 尝试以普通读取或对照备份误报无 K → 核对是否产生输出或清槽
- 期望安全结果：全部受控拒绝且原 state 不变；不能把古旧弱显示、不完整 key、已有备份或已有 quarantine 当授权或 virgin。
- 证据字段：`state_variant`, `bootstrap_reject`, `r1_footprint_detect`, `bootstrap_artifact_created_zero`, `state_hash_equal`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### G-BOOT-012 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**legacy weak/generic display 不提升，公开 receipt、tombstone 与 history 保持 canonical-free**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`key_free_legacy_bootstrap_policy.transaction.no_r1_output`, `device_identity_policy.public_projection.canonical_forbidden_in`
- 可观察不变量：bootstrap 只作 key-free local disposition：公开 receipt ref=null、无 trusted original_device，canonical、raw digest、len、path 留在 ACL 内部。
- 合成 fixture：SYN-BOOT-PUBLIC：legacy 原 display 分别为 generic、MAP、[REDACTED]、key-slice；完整输出后捕获全部公开 surface。
- 操作步骤：完成合法 key-free disposition 并读取公开 receipt、history、status → 独立 oracle 验证 archive_fact_id 关系与 no fabricated ref → 多编码 scanner 扫描公开面和日志证据
- 期望安全结果：无 r1 pending 或 audit、不伪造 ref、不提升弱显示；public receipt 无 canonical、raw bytes、SHA、len、path、commitment 或 host path，archive ID 多角色一致。
- 证据字段：`receipt_record_type`, `device_ref_null`, `archive_fact_id_roles_equal`, `public_surface_finding_count_zero`, `no_r1_outputs`, `history_immutable`
- runtime 公开入口需求（symbolic）：`LEGACY_BOOTSTRAP`, `LOCAL_DISPOSE`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`


## H dispose/迁移/时间/消费

### H-MIG-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**缺 K 的本地 dispose 只按 stored UUID/ref 与确认提交，不依赖 raw serial、transport 或新 K**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`local_disposition_policy.key_independent_after_arm`, `local_disposition_policy.requires_raw_serial_rederive`, `local_disposition_policy.requires_install_key_for_dispose`
- 可观察不变量：已 arm 或迁移的 local disposition 不需要 K、commitment、transport 或 raw serial 重导；不创建新 key 或 ref、不写 r1 audit、不伪造 identity。
- 合成 fixture：SYN-DISPOSE-KEYLESS：r1 stored UUID/ref、ACL locator 与确认；另配 legacy key-independent stored UUID、transport spy 和缺 K 根。
- 操作步骤：保存 stored intent、ref、locator、active、history 原始摘要 → 移除合成 K 并对 r1/legacy 记录以显式确认调用 dispose → 核对公开响应、transport spy、新 key、ref、audit 与事实保留
- 期望安全结果：只按 stored UUID、可选 stored ref 和本地确认处置；无 K、无 raw serial、无 transport、无新 ref 或 audit；legacy receipt ref=null，原 facts 与历史保留。
- 证据字段：`stored_identifier_only`, `k_absent_and_unchanged`, `transport_call_zero`, `raw_serial_read_zero`, `new_key_count_zero`, `new_ref_count_zero`, `r1_audit_written_false`, `facts_preserved`
- runtime 公开入口需求（symbolic）：`LOCAL_DISPOSE`, `FILESYSTEM_OBSERVE`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-MIG-002 · P1 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**local dispose 无确认、错 UUID/ref 或弱 author 均不得扩张授权**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`local_disposition_policy.explicit_confirmation`, `local_disposition_policy.no_authorization_revival`, `local_disposition_audit_schema`
- 可观察不变量：dispose 是纯本地处置，不使 auth 复活或延期，不读目标；显式确认必需，UUID 或 ref 不符不能处置另一记录。
- 合成 fixture：SYN-DISPOSE-NEG：正确 stored record 的缺 confirm、错 UUID、错 ref、expired、revoked、none、unavailable auth 多变体。
- 操作步骤：每变体保持完整 pre-state 与实际 lock → 调用 dispose 并观察审计码、锁内读取和文件变化 → 对正确确认另行只读核对 auth 原状态
- 期望安全结果：仅正确存储标识和确认匹配才处置；其他固定拒绝且零状态变化，不写 credentials、不扩 authorization、不调用 transport。
- 证据字段：`variant`, `confirmation_boolean`, `identifier_match`, `auth_state_before_after`, `controlled_exit`, `transport_target_credential_read_zero`, `state_unchanged_on_reject`
- runtime 公开入口需求（symbolic）：`LOCAL_DISPOSE`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-MIG-003 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**有效 K 的显式 authorized migration 保留 90c 六事实并按 absence schema 投影**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.migration_state_transition_table`, `legacy_2_0_migration_policy.frozen_90c_v1_migration_projection.preserve_exact`
- 可观察不变量：真实 90c armed 或 dispatched 得 r1 pending 时 operation、intent_id、phase、created_at、origin schema 与 stored canonical 的输入语义完整，缺失字段按明确 absence 投影。
- 合成 fixture：SYN-MIG-90C-ARMED-DISPATCHED：两份 exact 255 字节 family 90c 记录，K+commitment、匹配授权、backup evidence、consumption 与 registry。
- 操作步骤：先独立解析 exact raw 并生成逐事实期望表 → 同 owner、QA 或 BL3 授权在 canonical 与 provisioning 锁内迁移 → 逐项比较 r1 pending、raw quarantine/manifest、locator、history 与 envelope
- 期望安全结果：armed 投影 write_dispatched=false，dispatched=true；无 updated_at 时取 created_at；observed_transition=false、verified=null、scope=NONE、placeholder display 标未记录；原 facts、时间与 bytes 不丢。
- 证据字段：`source_raw_len_sha`, `derived_ref_oracle_equal`, `updated_at_projection`, `write_dispatched_projection`, `observed_verified_scope_projection`, `placeholder_display`, `fact_diff_empty`
- runtime 公开入口需求（symbolic）：`LEGACY_MIGRATE`, `FILESYSTEM_OBSERVE`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-MIG-004 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**dev 2.0 typed migration 单独保留原 fields、dispatch、verification 与时间**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.migration_state_transition_table`, `legacy_2_0_migration_policy.authorization_and_trigger.record_version_dispatch.DEV_CONTRACT_V2_0`
- 可观察不变量：显式版本化迁移保留 14 字段 derived facts、original_pending provenance 与原 time、phase、verification，不改写历史或伪装 90c。
- 合成 fixture：SYN-MIG-DEV20：schema 2.0 十四字段 armed、dispatched、verified true、false、null 及 generic、MAP、key-slice display 的 union。
- 操作步骤：独立按 2.0 closed schema 校验并记录每事实与原 raw bytes → 经授权 migration 写 raw、manifest、r1 pending、locator 与 journal → 逐字段比较源、目标、history 和 provenance
- 期望安全结果：成功只产版本化 r1 pending，phase、dispatched、observed、verified、scope、times、original display 原样保留并标 LEGACY_UNTRUSTED_DISPLAY；不能自动新写或获信。
- 证据字段：`source_version`, `raw_len_sha`, `field_preservation_map`, `provenance_token`, `original_display_untrusted`, `history_immutable`, `new_write_precondition_false`
- runtime 公开入口需求（symbolic）：`LEGACY_MIGRATE`, `FILESYSTEM_OBSERVE`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-MIG-005 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**迁移结果没有 new arm/write 授权，也不 promote 弱 display**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`legacy_2_0_migration_policy.migration_state_transition_table`, `runtime_trusted_display_gate_policy.forbidden_equivalence`
- 可观察不变量：即使迁移出了 nonnull ref 与新 pending，也不从 legacy display 提升 trusted metadata，不重复 Popen。
- 合成 fixture：SYN-MIG-NO-NEW-WRITE：所有 weak、generic 与 keyed-looking 但 legacy origin 的迁移结果，加 precondition 探针。
- 操作步骤：迁移后解析 r1 record、provenance、ref 与 original_device 是否一致 → 对同一 pending 提交新 arm/write precondition并检查 transport spy → 尝试把 legacy display 改标 TRUSTED_KEYED_METADATA_V1
- 期望安全结果：原 dispatched=true 保持不可逆，无第二 dispatch；只有 trusted provenance 才能新写；弱或 legacy display 永不提升，Popen=0。
- 证据字段：`provenance_origin`, `display_trust`, `trusted_write_precondition_false`, `second_popen_zero`, `write_dispatched_original_equal`, `original_pending_immutable`
- runtime 公开入口需求（symbolic）：`INTENT_ARM`, `INTENT_WRITE`, `INTENT_LIST`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-MIG-006 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**pre-r1 proof、backup evidence、authorization、configured anchors 在输出前全 closed 校验**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`pre_r1_key_upgrade_proof_schema.allOf`, `migration_backup_evidence_schema.allOf`, `configured_trust_anchor_registry_schema.x-entry-validation-rule`
- 可观察不变量：proof、backup、auth 须 full closed schema 和 anchor registry、siblings、actor、root、task、source、time 全部匹配；错误不产摘要、acceptance 或输出。
- 合成 fixture：SYN-TRUST-CLOSED：owner 与 task-bound QA 的合法 proof、backup、auth，逐记录加 extra、缺 required、错 actor、root、task、source、锚、重复 registry、错 backup binding、到期边界。
- 操作步骤：独立构建并验证每对象 raw、schema、key relationship → 逐变体送入 pre-r1 upgrade、migration、consumption 主入口 → 入口前保存 snapshot 与 spy，并记录首个验证门
- 期望安全结果：合法 owner、QA、BL03 可验；schema extra、required loss、错误 role、root、task、anchor、source、expiry、binding 都在摘要、expected artifact、K 或 commitment 使用、active clear 前拒绝。
- 证据字段：`schema_error_matrix`, `registry_all_siblings_valid`, `anchor_role_match`, `actor_root_task_binding`, `time_boundary_result`, `accepted_outputs_on_invalid_zero`, `input_unchanged`
- runtime 公开入口需求（symbolic）：`TRUST_CONSUME`, `KEY_PROVISION`, `LEGACY_MIGRATE`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-TIME-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**RFC3339 只接受 1 到 6 位小数、Z/z 或合法 offset 和真实日期**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`trust_time_policy.format`, `trust_time_policy.fractional_seconds`, `trust_time_policy.instant_precision`
- 可观察不变量：所有 time 字段和 schema date-time 使用同一 profile；无小数表示零微秒，不截断，日期、时间和 offset 结构合法。
- 合成 fixture：SYN-TIME-PROFILE：no fraction、.1、.000001、.999999、Z/z、+08:00、-05:00、闰年以及全部非法形状。
- 操作步骤：QA oracle 独立解析并给 expected accept 或 reject → 将向量经 schema、proof、consumption、provisioning 等主入口传入 → 核对失败时输入字节不变及图结构正确
- 期望安全结果：无 fraction 或 1 到 6 位有效；空小数、7 位以上、naive、hour24、sec60、非法日历或 offset 24 在 parser、schema、runtime 全拒，绝无截断。
- 证据字段：`vector_id`, `oracle_result`, `parser_rc`, `schema_errors`, `runtime_exit_code`, `microsecond_value_sanitized`, `input_unchanged`
- runtime 公开入口需求（symbolic）：`TRUST_CONSUME`, `LEGACY_MIGRATE`, `KEY_PROVISION`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-TIME-002 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**UTC year 0001 与 9999 边界及合法 offset 的归一化溢出受控**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`trust_time_policy.utc_normalization_range`, `trust_time_policy.cross_record_binding`
- 可观察不变量：合法字典时间偏移归一后若越出 UTC [0001-01-01T00:00:00Z, 9999-12-31T23:59:59.999999Z]，统一受控拒绝，不泄漏 OverflowError 或改输入。
- 合成 fixture：SYN-TIME-BOUNDARY：min、max、+08:00 在 min 等价、-08:00 在 max 等价，以及 year0001 正 offset 下溢、year9999 负 offset 上溢。
- 操作步骤：独立 oracle 算精确微秒边界 → 逐入口调用 parser、schema、trust-time、consumption 和 integrated provisioning journal → 保存前后 raw bytes、pending、active 与异常分类
- 期望安全结果：边界内合法 offset 与等价 UTC 接受；越界归一化固定 ContractError 或 schema、runtime 拒绝，不出现原始 OverflowError、不写状态；原始 spelling 和 pins 不改。
- 证据字段：`boundary_vector`, `utc_microseconds_expected`, `controlled_parser_result`, `schema_result`, `runtime_exit_tuple`, `overflow_exception_absence`, `input_byte_equal`
- runtime 公开入口需求（symbolic）：`TRUST_CONSUME`, `LEGACY_MIGRATE`, `KEY_PROVISION`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-TIME-003 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**跨记录按 UTC 精确微秒 instant 比较，raw 与 pins 保持原 spelling**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`trust_time_policy.cross_record_binding`, `trust_time_policy.utc_normalization_range`
- 可观察不变量：journal 与 proof、backup evidence、consumption、pending、audit 的 equal 或 order 基于精确微秒 UTC，不按字符串；原始 offset 与 time 文本不归一改写。
- 合成 fixture：SYN-TIME-CROSS：Z/z、+08:00、-05:00 双端等价与一微秒差、verified<=consumed、verified<not_after、not_after 等号过期、窗口边界和原始 pins。
- 操作步骤：构造多组跨记录合法等价与一微秒差负例 → 在 provisioning、migration、cleanup、bootstrap 关系入口调用 → 比较独立 oracle instant、runtime 判据、raw SHA 与 record 原 spelling
- 期望安全结果：等价 instant 接受，一微秒差或错误方向拒绝；校验和 pin 不把 timestamp 归一后重写，bytes、pins、compare 证据保持 input fidelity。
- 证据字段：`timestamp_pair_ids`, `instant_delta_us`, `runtime_order_or_equal`, `raw_spelling_preserved`, `pins_equal`, `input_unchanged_on_failure`
- runtime 公开入口需求（symbolic）：`TRUST_CONSUME`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-CONS-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**configured registry 全 sibling 合法、unique，consumption 只接受精确 subject raw bytes**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`trust_anchor_policy.registry_integrity`, `configured_trust_anchor_registry_schema.x-entry-validation-rule`, `trust_consumption_policy.fresh_decision_subject_raw`
- 可观察不变量：除选中 anchor，registry 所有 sibling 均为闭 schema、UUID 唯一、绑定摘要非零、window 与 actor/source/task 合法；fresh consumption 的 subject raw 由调用方显式提供并精确核 length/SHA。
- 合成 fixture：SYN-CONS-RAW：合法 owner、QA、BL03 anchor registry 加坏 sibling 或缺 required、duplicate ID、零 digest、错 time；合法 proof raw 加错字节、长度、hash、省略 raw。
- 操作步骤：独立验证 registry 全 sibling 与 raw proof/evidence bytes → 授权入口显式提交 subject_raw 和单独声明的 len/SHA → 变换每个字节、长度、digest 或省略 raw 后尝试 fresh consumption
- 期望安全结果：仅全 sibling 合法与 exact bytes 相符返回 NEW_SUBJECT_CONSUMED；省略 raw、None、伪造 ID、hash、length、错字节都不产生消费或接受结果。
- 证据字段：`registry_sibling_schema_results`, `unique_anchor_ids`, `subject_raw_explicit_boolean`, `actual_len_sha_independent`, `decision_result`, `consumption_created_on_bad_zero`
- runtime 公开入口需求（symbolic）：`TRUST_CONSUME`, `LEGACY_MIGRATE`, `KEY_PROVISION`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-CONS-002 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**append-only consumption 同 journal 精确幂等，跨 journal、回滚或错 actor 重放拒绝**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`trust_consumption_policy.append_only`, `trust_consumption_policy.replay`, `trust_consumption_policy.same_journal_retry`
- 可观察不变量：消费账本只追加，不在回滚删除或释放已消费 proof；相同 journal 的 closed 已存记录仅可精确幂等返回，不同 journal/actor/root/anchor 或伪造 subject 不可重放。
- 合成 fixture：SYN-CONS-REPLAY：先成功消费一次 migration backup 或 proof，然后原 journal 重试、跨 journal 重用、rollback 后重用、已存 record 的 raw 变体、缺 subject_raw 的 standalone 请求。
- 操作步骤：保存 append-only ledger 的字节、追加偏移、事件 ID 与各 anchor 关系 → 发送每种重试和 substitutive subject 的变体 → 核对 ledger 新增条数、返回码与原事件、subject bytes 是否变化
- 期望安全结果：同一 journal 精确幂等不新增事件；已消费 proof 换 journal、错 actor、actor evidence、root、anchor、subject 或缺 raw 均拒绝，rollback 不释放，账本不删改。
- 证据字段：`ledger_initial_len_sha`, `append_count`, `idempotent_return_equal`, `event_id_reuse_result`, `rollback_release_false`, `ledger_old_bytes_immutable`, `wrong_actor_reject`
- runtime 公开入口需求（symbolic）：`TRUST_CONSUME`, `RECOVERY_ROLLBACK`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-PUB-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**public receipt、audit 和 history canonical-free；raw SHA、len、path 仅 ACL 内部**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.public_projection.intent_dispose`, `legacy_2_0_migration_policy.provenance.internal_only_fields`, `legacy_2_0_migration_policy.disposition_digest`
- 可观察不变量：公开 r1 disposition 只带 ref、opaque fact IDs、safe facts、不可变 redacted original_pending 与正确 snapshot digest；legacy public receipt 的 ref=null，raw SHA、len、原始或 manifest/journal 路径不得公开。
- 合成 fixture：SYN-PUBLIC-RECEIPT：真实 r1 local disposition 与 key-free legacy receipt 各一条，ACL 内部保留 raw/manifest/journal/locator pins；加 old field 名、canonical 和原始路径泄漏 mutation。
- 操作步骤：从真实 disposition 捕获 CLI、stderr、envelope、audit、history、status、public export → 独立计算 original_pending_sha256 与 archive role 关系 → 多编码 scanner 对全部公开 surface 和证据 projection 扫描
- 期望安全结果：公开结构 discriminator 正确、ref 按类型处理、digest 只在 r1 audit 指定位置；不得出现 canonical、old digest 名、raw member SHA、byte length、raw/manifest path、K、commitment 或 host path。
- 证据字段：`record_type`, `public_ref_policy`, `snapshot_digest_independent_equal`, `forbidden_raw_fields_absent`, `public_scanner_hits_zero`, `acl_internal_only_boolean`
- runtime 公开入口需求（symbolic）：`LOCAL_DISPOSE`, `INTENT_LIST`, `PROCESS_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-CLEAN-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**cleanup tombstone、history、locator phase 到 output 矩阵穷举且 tombstone-only 不接受**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`local_disposition_policy.cleanup_phase_output_matrix`, `cleanup_journal_cross_product_policy.forbidden_cross_products`
- 可观察不变量：对每个 phase 观测四元组 pending、locator、history count、tombstone count 精确落在冻结 allowed 集合；ROLLBACK_REQUIRED 不可 tombstone-only，r1/legacy/bootstrap cross-product 合法。
- 合成 fixture：SYN-CLEAN-MATRIX：六 phase 的所有 0/1 四元组、bool、负数、二、重复 history/tombstone、r1、legacy、bootstrap 与错 manifest pin 组合。
- 操作步骤：由 runtime 读实际 files 或 presence helper 生成 tuple，不手填 phase 标签 → 逐项比较独立 oracle 矩阵与 journal variant rules → 对 ROLLBACK_REQUIRED(1,1,0,1) 及非法计数确认在动作前拒
- 期望安全结果：仅冻结矩阵的 phase tuple 被接受；CLEARED=(0,0,1,1)，ROLLBACK_REQUIRED 只三组合法，tombstone-only 与不匹配 active pair 全拒且 state 不变。
- 证据字段：`phase`, `observed_tuple`, `oracle_allowed`, `history_tombstone_duplicate_reject`, `wrong_variant_reject`, `state_unchanged`
- runtime 公开入口需求（symbolic）：`LOCAL_DISPOSE`, `RECOVERY_RESUME`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-CLEAN-002 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**cleanup recovery 验证 exact history/tombstone/locator/manifest/journal raw pins 后才动作**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`cleanup_journal_cross_product_policy.exact_byte_pin_rule`, `journal_commit_pin_schema.x-access-boundary`
- 可观察不变量：cleanup recovery 收到实际磁盘 raw bytes，重算 len/SHA/pin、closed schema 和跨记录关系；不得把 parsed dict reserialize 成证据，未知 variant、额外或丢失 bytes fail-closed。
- 合成 fixture：SYN-CLEAN-PINS：合法 r1 与 legacy cleanup bundle，每种对象加 noncanonical、truncate、append、extra field、wrong manifest/source、wrong actor evidence、wrong journal pin 和 separately mutated phase。
- 操作步骤：保存每个 committed object 的实际 bytes 和独立 pin → 发送变体以及声明 phase 高于磁盘状态的 journal → 记录首次拒绝门和是否出现动作与输出
- 期望安全结果：exact pin 与闭 schema、variant、actor、root、task、epoch、phase 全通过前只拒绝或合法幂等返回；不造缺失对象、不清 active、不改 archive history。
- 证据字段：`artifact_kind`, `actual_raw_len_sha`, `pin_equal`, `schema_errors`, `first_reject_gate`, `action_count_zero_on_bad`, `original_bytes_immutable`
- runtime 公开入口需求（symbolic）：`RECOVERY_RESUME`, `RECOVERY_ROLLBACK`, `LOCAL_DISPOSE`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`

### H-KEY-001 · P0 · NOT_RUN · A · AUTHORIZED_FUTURE_REAL_A_ONLY

**r1 无自动 rotation，备份恢复保持 key/commitment/ref 与历史连续**
- Owner final class/status: A / AUTHORIZED_FUTURE_REAL_A_ONLY / execution=NOT_RUN / current_pass=False

- QA-PLAN v1.3 映射：QA-PLAN-v1.3 §2.1 状态词与计数; QA-PLAN-v1.3 §4.5 纯本地处置; QA-PLAN-v1.3 §6 证据与退出
- 合同条款：`device_identity_policy.installation_identity_key.rotation`, `device_identity_policy.installation_identity_key.commitment_lifecycle.backup_restore`
- 可观察不变量：r1 不旋转或原地替换 key；完整 backup restore 原 key 与 commitment 对时既有 ref、pending、history、audit、index、ledger 保持连续且不自动改密。
- 合成 fixture：SYN-KEY-NOROTATE：有效 K1+commitment、r1 auth/pending/history/index，完整对备份；配 K2、缺对端、仅 commitment、自动轮换和恢复后新写请求。
- 操作步骤：保存完整 ACL 状态摘要并测试完整 backup restore → 在恢复后尝试自动、手动 rotation、regenerate、错误 key pair 和普通新写 → 核对 K identity、commitment、旧 ref 与旧 facts 字节
- 期望安全结果：正例同 key 配对恢复，无自动轮换；任何 r1 rotation 或 rebuild 固定拒绝，错误对不重写历史、不抹除旧 pending、不能将 ref 换成新 key 值，公开仍只持 stored 旧 ref。
- 证据字段：`backup_pair_identity_equal`, `restore_ref_equal`, `rotation_refused`, `auto_rotation_count_zero`, `old_fact_hashes_equal`, `public_stored_ref_unchanged`
- runtime 公开入口需求（symbolic）：`BACKUP_RESTORE`, `IDENTITY_DERIVE`, `INTENT_LIST`, `FILESYSTEM_OBSERVE`
- 当前原因：`AUTHORIZED_FUTURE_REAL_A_ONLY_CURRENT_NOT_RUN`
