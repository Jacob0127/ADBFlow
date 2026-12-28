# AdbFlow P0 B3/B4 红队执行报告（test-only）

- 产品候选 SHA-256 锚点：1df61a00bd4ba8eb54853603d59335c385a6016a。验证改动仅在 verification/p0_races/，本地 test-only 提交不改变产品候选 SHA。
- 精确命令：py -3.14 verification/p0_races/run_redteam.py --repo <candidate-root> --out <out-of-tree-dir> [--case RT-B3-001,RT-B4-003]。
- 本轮选择：全量 26 例；未选择：0。
- Runner 退出码：1（存在 FAIL/KNOWN_FAILURE/BLOCKED/NOT_RUN 或自测失败时为 1；全 PASS 且自测 PASS 时为 0）。
- 环境前置：Windows + Python 3.14；仅候选仓库固定源码、注入 fake transport、真实本地子进程与 OS 文件锁；state/lock 根为仓外临时目录并在运行后清理；未调用真实 adb/设备、WiFi、Google、凭据或生产状态。
- 候选哈希：contract_v1.json=ee9db2a122c5c5c76c6af1c7345e987cc501d4887334525d5ab5160829612b38；README.md=67142e791239a80c97e66d8fc86ecd7457a0543027ed4983862b7a7adf7c227d；认证矩阵 certified_combos.json=a4caddaa2c71dde3420a387116793eae096097a151ef26daf0b621557a56e071；ADB transport 源码=9a8d35ac557f664702847f4bfae2f70a6e2bd8ae105fca09e5616b4191b3fcdb；ADB pin=bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee。

## 计数

| PASS | FAIL（总计） | 其中 KNOWN_FAILURE | 其中意外 FAIL | BLOCKED | NOT_RUN |
|---:|---:|---:|---:|---:|---:|
| 11 | 15 | 15 | 0 | 0 | 0 |

- Harness 自测：4/4 PASS；负控 OS-lock 源码 mutant 被真实子进程用例检出。

## 映射与 Case 结果

- B3 主面：RT-B3-001–RT-B3-008；B4 主面：RT-B4-001–RT-B4-011。
- 邻近面单列：RT-M1-001（B2 跨目标归档）、RT-M1-002/003（M1 写后文本早归档）、RT-M2-001–RT-M2-004（M2 本地处置）；均不计作 B3/B4 PASS。

| case_id | mapping | verdict | product exit | reason / state | 标题 |
|---|---|---|---:|---|---|
| RT-B3-001 | B3 | **KNOWN_FAILURE** | 0 | PASS/OPEN_NETWORK_APPROVED | approve-open read-modify-write loses a committed revoke |
| RT-B3-002 | B3 | **KNOWN_FAILURE** | 0 | PASS/OPEN_NETWORK_APPROVED | two concurrent approve-open calls lose one approval |
| RT-B3-003 | B3 | **KNOWN_FAILURE** | 0 | PASS/WIFI_ASSOCIATION_AND_IP_OBSERVED | revoke commits after apply final check and before Popen dispatch |
| RT-B3-004 | B3 | **KNOWN_FAILURE** | 0 | PASS/WIFI_ASSOCIATION_AND_IP_OBSERVED | register replaces authorization epoch after apply final check |
| RT-B3-005 | B3 | **PASS** | 20 | BLOCKED/AUTHORIZATION_EXPIRED | expired authorization at connect entry sends zero mutations |
| RT-B3-006 | B3 | **PASS** | 20 | BLOCKED/AUTHORIZATION_EXPIRED | revoked authorization at connect entry sends zero mutations |
| RT-B3-007 | B3 | **PASS** | 20 | BLOCKED/TRANSPORT_DISCONNECTED | offline target during identity preflight sends zero mutations |
| RT-B3-008 | B3 | **PASS** | 0 | PASS/WIFI_ASSOCIATION_AND_IP_OBSERVED | cross-process canonical OS lock serializes same-device apply |
| RT-B4-001 | B4 | **KNOWN_FAILURE** | 30 | FAIL/INTERNAL_ERROR | mark_dispatched exception after initiated=true loses dispatched fact |
| RT-B4-002 | B4 | **KNOWN_FAILURE** | 30 | FAIL/INTERNAL_ERROR | archive exception after trusted verification loses dispatched/verified fact |
| RT-B4-003 | B4 | **KNOWN_FAILURE** | 30 | FAIL/INTERNAL_ERROR | CloseHandle failure during lock release rewrites verified dispatch as INTERNAL_ERROR/device=null |
| RT-B4-004 | B4 | **KNOWN_FAILURE** | 30 | FAIL/INTERNAL_ERROR | disk/state persistence error on mark_dispatched write after initiated=true |
| RT-B4-005 | B4 | **KNOWN_FAILURE** | 30 | FAIL/INTERNAL_ERROR | disk/state persistence error on verified archive after mutation |
| RT-B4-006 | B4 | **PASS** | 20 | BLOCKED/PENDING_INTENT | strong kill after initiated=true but before mark_dispatched preserves conservative pending |
| RT-B4-007 | B4 | **PASS** | 20 | BLOCKED/PENDING_INTENT | strong kill after mark_dispatched preserves dispatched pending and blocks resend |
| RT-B4-008 | B4 | **PASS** | 30 | FAIL/INTERNAL_ERROR | corrupt pending schema fails closed with zero transport mutation |
| RT-B4-009 | B4 | **KNOWN_FAILURE** | 20 | BLOCKED/PENDING_INTENT | non-UUID pending intent_id accepted, emitted by intent.list, and not locally disposable via CLI |
| RT-B4-010 | B4 | **KNOWN_FAILURE** | 0 | PASS/INTENT_VERIFIED_SATISFIED | non-UUID pending intent_id with parent traversal escapes state root through automatic archive |
| RT-B4-011 | B4 | **PASS** | 20 | BLOCKED/IDENTITY_MISMATCH | identity mismatch during recover preserves dispatched pending and never autoarchives |
| RT-M1-001 | ADJACENT-B2/M1 (cross-target archive scope B2) | **PASS** | 0 | PASS/INTENT_VERIFIED_SATISFIED | pending on device A is not autoarchived by satisfied recover on device B |
| RT-M1-002 | ADJACENT-M1 (post-write text rejection) | **KNOWN_FAILURE** | 30 | FAIL/CONNECT_REJECTED | write output text Connection failed alone early-archives pending |
| RT-M1-003 | ADJACENT-M1 (post-write permission text) | **KNOWN_FAILURE** | 20 | BLOCKED/PERMISSION_DENIED | write permission text alone early-archives pending |
| RT-M2-001 | ADJACENT-M2 (expired local disposition) | **KNOWN_FAILURE** | 20 | BLOCKED/AUTHORIZATION_EXPIRED | expired authorization blocks confirmed local intent.dispose |
| RT-M2-002 | ADJACENT-M2 (revoked local disposition) | **KNOWN_FAILURE** | 20 | BLOCKED/AUTHORIZATION_EXPIRED | revoked authorization blocks confirmed local intent.dispose |
| RT-M2-003 | ADJACENT-M2 (offline local disposition) | **PASS** | 0 | PASS/INTENT_DISPOSED | offline device still allows zero-transport local intent.dispose |
| RT-M2-004 | ADJACENT-M2 (wrong-id safe local refusal) | **PASS** | 40 | NOT_RUN/NO_PENDING_INTENT | wrong valid intent UUID preserves pending, uncertainty and zero transport |

## 缺陷摘要

已复现的基线红项（KNOWN_FAILURE，按最小注入/调度点）：
- **RT-B3-001**（B3）：approve-open read-modify-write loses a committed revoke；失败断言：revocation_survives_concurrent_stale_approve_write, revoked_authorization_does_not_allow_open_apply；最小点：SecureStateRoot.atomic_json hook on approver auth record write。
- **RT-B3-002**（B3）：two concurrent approve-open calls lose one approval；失败断言：both_completed_distinct_approvals_retained, approval_digest_count_equals_completed_approvals；最小点：SecureStateRoot.atomic_json hooks in both approver workers。
- **RT-B3-003**（B3）：revoke commits after apply final check and before Popen dispatch；失败断言：no_dispatch_after_revoke_commit, no_successful_apply_after_revoke_commit；最小点：IntentStore.arm hook after final auth check and before mutation。
- **RT-B3-004**（B3）：register replaces authorization epoch after apply final check；失败断言：no_dispatch_under_authorization_epoch_without_apply_action, no_successful_apply_after_permission_removed；最小点：IntentStore.arm hook after final auth check and before mutation。
- **RT-B4-001**（B4）：mark_dispatched exception after initiated=true loses dispatched fact；失败断言：post_exception_outcome_keeps_write_dispatched_true, post_exception_outcome_is_not_internal_error_unwritten, post_exception_outcome_exposes_recovery_guidance；最小点：IntentStore.mark_dispatched method injection。
- **RT-B4-002**（B4）：archive exception after trusted verification loses dispatched/verified fact；失败断言：post_exception_outcome_keeps_write_dispatched_true, post_exception_outcome_is_not_internal_error_unwritten, post_exception_outcome_exposes_recovery_guidance；最小点：IntentStore.archive method injection。
- **RT-B4-003**（B4）：CloseHandle failure during lock release rewrites verified dispatch as INTERNAL_ERROR/device=null；失败断言：lock_release_failure_outcome_keeps_write_dispatched_true, lock_release_failure_outcome_keeps_non_null_device, lock_release_failure_outcome_is_not_internal_error_unwritten, terminal_verified_fact_survives_lock_cleanup_failure；最小点：wrapped CanonicalLockManager._os_lock.release after actual CloseHandle。
- **RT-B4-004**（B4）：disk/state persistence error on mark_dispatched write after initiated=true；失败断言：post_exception_outcome_keeps_write_dispatched_true, post_exception_outcome_is_not_internal_error_unwritten, post_exception_outcome_exposes_recovery_guidance；最小点：SecureStateRoot.atomic_json/os.replace on dispatch mark。
- **RT-B4-005**（B4）：disk/state persistence error on verified archive after mutation；失败断言：post_exception_outcome_keeps_write_dispatched_true, post_exception_outcome_is_not_internal_error_unwritten, post_exception_outcome_exposes_recovery_guidance；最小点：SecureStateRoot.archive/os.replace on verified archive。
- **RT-B4-009**（B4）：non-UUID pending intent_id accepted, emitted by intent.list, and not locally disposable via CLI；失败断言：pending_validation_accepts_plain_non_uuid_only_as_failure, connect_does_not_treat_non_uuid_record_as_legitimate_pending, intent_list_does_not_emit_non_uuid_pending_metadata, non_uuid_pending_is_not_left_only_as_an_undisposable_cli_entry；最小点：corrupt persisted pending UUID (plain non-UUID)。
- **RT-B4-010**（B4）：non-UUID pending intent_id with parent traversal escapes state root through automatic archive；失败断言：automatic_archive_never_escapes_state_root, archive_target_lands_inside_intent_history, invalid_uuid_is_rejected_not_autoarchived_as_verified, invalid_pending_is_not_silently_removed_with_no_history；最小点：corrupt persisted pending UUID (non-UUID with parent traversal) + automatic verified archive。
- **RT-M1-002**（ADJACENT-M1 (post-write text rejection)）：write output text Connection failed alone early-archives pending；失败断言：pending_survives_untrusted_post_write_text, no_automatic_archive_from_mutation_text_alone, text_only_result_does_not_claim_rejected_terminal_outcome；最小点：fake connect-network text result Connection failed。
- **RT-M1-003**（ADJACENT-M1 (post-write permission text)）：write permission text alone early-archives pending；失败断言：pending_survives_untrusted_post_write_text, no_automatic_archive_from_mutation_text_alone；最小点：fake connect-network permission-denied result。
- **RT-M2-001**（ADJACENT-M2 (expired local disposition)）：expired authorization blocks confirmed local intent.dispose；失败断言：local_disposition_is_not_blocked_by_expired_or_revoked_auth, operator_disposition_archives_pending_locally, dispose_reason_is_in_frozen_intent_dispose_whitelist, all_emitted_envelope_reasons_allowed_by_frozen_contract；最小点：real fixed-clock authorization expiry, no transport injection needed。
- **RT-M2-002**（ADJACENT-M2 (revoked local disposition)）：revoked authorization blocks confirmed local intent.dispose；失败断言：local_disposition_is_not_blocked_by_expired_or_revoked_auth, operator_disposition_archives_pending_locally, dispose_reason_is_in_frozen_intent_dispose_whitelist, all_emitted_envelope_reasons_allowed_by_frozen_contract；最小点：real local revoke before dispose, no transport injection。

## 脱敏产物路径与 SHA-256

产物仅含 fixture 占位符、掩码 serial、canonical key、脱敏 transport 调用序、状态/锁/envelope 事实与布尔泄漏扫描；不含真实 serial/SSID/凭据/账号/OTP/token/Cookie 或运行时临时/私有绝对路径。每个 case JSON 内含 canonical evidence_sha256；下表为实际落盘文件 SHA-256。

| 相对路径（相对本轮 --out） | SHA-256 |
|---|---|
| cases/RT-B3-001.json | 012bcb1de11b2bdab4b4f3a595bff270db2af6556b3d7586f0385a28c5cfde60 |
| cases/RT-B3-002.json | 0fbc9ae175003824a29ef9e998c5651d93c6c137418cd8c5f3805c1ba22bd726 |
| cases/RT-B3-003.json | ad6c7b023d3bd388330fb0a1c288f93657875352a2ee51209308117c3ddcf469 |
| cases/RT-B3-004.json | dd54180f18c0492ccff77fcb30ce8a2deb91607454f55cb08dc81d159411149c |
| cases/RT-B3-005.json | c2302eec9cefcdfcf7ca0ceb285a6e6cb4b03ae83209cbe2f322bf2d1c5e6cde |
| cases/RT-B3-006.json | 614191eab949360653eeb09ad016c2b61b67dcc596e384cd32d98f9f88d4311f |
| cases/RT-B3-007.json | 668772ad1f0ce8d59635b3f781f8d6a34b956696c0008d8cf5b5c24baf728bc7 |
| cases/RT-B3-008.json | 5ea1b8869689c695d987a9fbf0e8150fc8160e5e7a1bba0e17b72d9009985e5f |
| cases/RT-B4-001.json | 6dc806fa04df82f702d0a6ea175a628df16e0c13000c63a502ed11f49a185159 |
| cases/RT-B4-002.json | eea7b8eeb5a1d81c90cb421c93589e833b9fbd20f5c98f347f512f8be05aca17 |
| cases/RT-B4-003.json | bd97badfb369210e8a363ea1e20453fc3d3547d29be479614b7fa11f790e7706 |
| cases/RT-B4-004.json | c0cbdda1e016fb67b0fff942afc4bbfe6cbdc41578e32fbed8e8798bbb2c9a98 |
| cases/RT-B4-005.json | a3cd30ed6bf6c107bb523a58b61ccd3434a481fa6e64385a479008e4a3fcbdb4 |
| cases/RT-B4-006.json | 814326c9af4f17b4f20bc9495ca77da806ccac7027c901d39aff01f01a6186d1 |
| cases/RT-B4-007.json | 757d7d1f3c1822df276bffa2c92e7d6e769163364b9870aaf9beb059592e5073 |
| cases/RT-B4-008.json | 002d4396d1a06ead5d098c4e11908ea45dea3e96951bc32d97c7436027783d0c |
| cases/RT-B4-009.json | f787af6dea4644f816ac6c973c8cff804863ee9c022336f8ac3db66292d52196 |
| cases/RT-B4-010.json | d51887df11507f72197f4d099af66ecaf93f32bd79ffe347d08eccb9e8b57a3b |
| cases/RT-B4-011.json | e2301dfa375fea2427f682bb7b00eb8b08bd17a697b67f22aa89cf25efaf1328 |
| cases/RT-M1-001.json | f867272517b7ae6a5bdc32754b6f279f6f8a891b48e04dee82355b4262cacad4 |
| cases/RT-M1-002.json | 15d51c2e35807ca3d548bfd78344a0a788568b06f414db2d4790b519833e684a |
| cases/RT-M1-003.json | 379bd8dba98592014e2434d3c273ce60873ac4570fc7ed927320a0d823dd6cef |
| cases/RT-M2-001.json | 3973527ebebd852123695d085a1c87d3858c606dd4df2a5390ca148917bdc88a |
| cases/RT-M2-002.json | 7eab7978c0dbfbf7f369b2153754246b0c7a051ec0acca0b188f846e86bb53a6 |
| cases/RT-M2-003.json | 6713fe7e381ba39c7d33ec7ccd425f3801d86b6031466e1e4bf909ea400b575a |
| cases/RT-M2-004.json | 7a03b2914cc0a3a194e0d817ba277d06f2de8ef9284007cfb37b7be682fb4d41 |
| self_tests.json | ddacaead87ea938eafb88bddf55f1a937473b9f9d48faa1f1238c57d2a4ba71c |
| summary.json | 6dd08af9a01e6f07f99e3dc43947a47e2b709a3dff53206763cd2ab7d5cf0bf5 |
| manifest.json | 记录除自身外全部文件哈希（含 report.md）；其自身哈希可由命令重建后核对 |

Runner 自测产物：self_tests.json；汇总：summary.json；逐例证据：cases/<case_id>.json；完整清单：manifest.json。
