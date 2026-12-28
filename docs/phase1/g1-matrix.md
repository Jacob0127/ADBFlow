# 阶段 1 G1 假件测试矩阵

本矩阵只证明合成 FakeTransport、假 ADB 可执行夹具、假钟、注入取消与临时受限状态目录中的产品行为。除明确标注的主机 inventory 外，它不证明任何真实 Android/OEM/AP/Google 账号。

| 项 | 自动测试 | 产品结果/契约断言 |
|---|---|---|
| F01 开放 Wi-Fi 正例、WPA2/WPA3 安全拒绝、人工路径 | `test_workflow...test_f01_open_apply_closes_loop_with_verified_transition`; `...test_f01_wpa2_wpa3_auto_apply_never_accepts_secret_or_dispatches`; `test_state_machines.HumanAndGoogleTests.test_wifi_manual_report_matrix_and_zero_probe_reports`; `...test_wifi_manual_completed_pass_only_covers_target_association_and_ip` | 开放 apply 一次派发、最终稳定关联+IP → PASS/0；WPA2/WPA3 apply → BLOCKED/20 CREDENTIAL_CHANNEL_UNAVAILABLE 且零 ADB；人工报告固定为 waiting/cancelled/abnormal/completed |
| F02 exit 0/成功字不是成功 | `test_state_machines...test_f08_ansi_and_fake_success_tokens_still_require_state`; `test_workflow...test_f02_exit_zero_and_initiated_text_are_not_success_by_themselves` | 退出 0 或 `Connection initiated`/ANSI SUCCESS，最终不满足 → FAIL/30 VERIFICATION_MISMATCH，`write_dispatched=true`、`observed_transition=false` |
| F03 已满足幂等 NOOP | `test_workflow...test_f03_already_satisfied_is_idempotent_noop` | PASS/0 ALREADY_SATISFIED；无写、无意图、`write_dispatched=false`、`observed_transition=false` |
| F04 权限拒绝 | `test_workflow...test_f04_permission_denial_is_blocked_not_success` | BLOCKED/20 PERMISSION_DENIED，零写 |
| F05 unauthorized/offline | `test_workflow...test_f05_unauthorized_observer_has_zero_target_calls`; `...test_f05_offline_target_is_blocked_disconnected` | 未授权零 ADB → BLOCKED DEVICE_UNAUTHORIZED；offline → BLOCKED TRANSPORT_DISCONNECTED |
| F06 发出前后断连 | `test_state_machines...test_f06_write_timeout_is_outcome_unknown_and_pending_intent_blocks_rewrite`; `...test_f06_not_started_proves_no_dispatch_and_archives_aborted`; `...test_initiated_write_without_trusted_terminal_observation_is_outcome_unknown` | 已 initiated 且写后终态不可得 → BLOCKED OUTCOME_UNKNOWN、意图保留且阻塞重写；写后断连/超时/取消/输出上限同归此；transport 证明未启动 → NOT_RUN WRITE_NOT_DISPATCHED 并归档 aborted |
| F07 挂起、取消、写不明 | `test_state_machines...test_f07_read_timeout_retries_at_most_once_and_is_blocked_not_fail`; `...test_f16_cancel_before_dispatch_is_not_run_and_after_dispatch_is_blocked`; `test_subprocess_secret...test_real_pipeline_timeout_and_cancel_distinguish_initiated` | 只读超时最多重查一次 → BLOCKED READ_TIMEOUT；写前取消 NOT_RUN USER_CANCELLED；已派发取消/超时 → BLOCKED OUTCOME_UNKNOWN、不重发 |
| F08 非零、假成功字、截断、ANSI | `test_state_machines...test_f08_nonzero_is_determined_rejection_only_after_final_read`; `...test_f08_truncated_read_is_never_parsed_as_success`; `...test_explicit_connection_failed_is_fail_rejected_without_resend`; `...test_output_limit_after_write_may_pass_only_with_trusted_final_state`; `test_subprocess_secret...test_real_pipeline_output_limit_discards_truncated_text` | FAIL CONNECT_REJECTED/VERIFICATION_MISMATCH 仅结合可信终态；输出上限丢弃文本；只有终态可信满足才 PASS |
| F09 错口令不虚构归因 | `test_state_machines.HumanAndGoogleTests.test_f09_wrong_password_report_is_only_observed_mismatch_not_auth_attribution` | 人工 completed 后观测不满足仅 FAIL/30 VERIFICATION_MISMATCH；AUTH_REJECTED 已从 v1 删除 |
| F10 跨进程锁、强杀恢复、意图保留 | `test_locks.CanonicalLockTests.test_f10_same_process_mutex_second_manager_is_blocked`; `...test_f10_cross_process_contention_and_kill_release`; `...test_f10_strong_kill_preserves_pending_intent_and_allows_only_lock_reacquire`; `...test_f10_bounded_wait_succeeds_after_holder_releases` | 同/跨进程独占；子进程强杀后 OS 释放可重取；pending 意图保留；不按 PID/TTL/删文件恢复 |
| F11 不同设备并行 | `test_locks...test_f11_different_canonical_identities_run_concurrently` | 两个 canonical key 可同时持有 |
| F12 缺失/多个/空/非法 serial | `test_cli_parse...test_f12_serial_missing_multiple_empty_and_positional_are_identical_rejection`; `test_workflow...test_f05_unauthorized_observer_has_zero_target_calls` | 唯一拒绝 envelope：NOT_RUN/40 INVALID_REQUEST，零调用/零状态写；未登记旁观者零调用 |
| F13 未授权/无自动选机 | F05、F12；`test_intents_auth...test_authorization_register_refuses_offline_unauthorized_network_and_unknown` | 显式精确授权；未登记或不可连接/非 USB 不登记、不调用目标 |
| F14 stderr/异常/编码 sentinel 零泄漏 | `test_subprocess_secret.SecretSurfaceTests.test_f14_exception_text_never_leaks`; `...test_f14_producer_drops_encoded_sentinel_and_no_logs_retain_it`; `...test_f14_adapter_exception_during_write_is_unknown_and_preserves_intent_without_leak`; `test_subprocess_secret.RealSubprocessBoundaryTests.test_real_pipeline_check_has_structured_argv_bounded_stderr_and_zero_sentinel` | 固定错误模板、无异常正文；stdout/stderr/JSON/临时状态不出现合成 sentinel；真实子进程 stderr 被丢弃/仅分类 |
| F15 argv/env/证据/口令/无截图 | `test_cli_parse...test_f15_password_like_inputs_have_no_entrance_or_echo`; `test_subprocess_secret.SecretSurfaceTests.test_f15_password_flag_zero_calls_and_new_factual_fields`; `test_subprocess_secret...test_production_root_is_fixed_and_cannot_be_switched_by_environment_or_cwd`; `test_state_machines...test_f17_google_guide_is_static_manual_without_opening_or_credentials` | 口令类 flag 解析拒绝、不读 stdin；旧 changed 不存在；环境覆盖/目标 selector 不进入子进程；生产根固定 pin；无截图/输入/Activity |
| F16 dry-run、取消、锁等待 | `test_cli_parse...test_dry_run_valid_is_zero_calls_zero_state_and_no_stdin_read`; `test_workflow...test_f16_dry_run_is_zero_calls_zero_lock_zero_state`; `test_locks...test_f16_bounded_wait_timeout_is_device_locked`; F07 取消项 | PLAN_ONLY：零 ADB、零 stdin、零锁文件/状态写；取消按派发边界；等待超时 BLOCKED DEVICE_LOCKED |
| F17 Google guide/verify 全枚举、不可观测 | `test_state_machines.HumanAndGoogleTests.test_f17_google_guide_is_static_manual_without_opening_or_credentials`; `...test_f17_google_guide_unavailable_branches_have_empty_data`; `...test_f17_google_verify_reports_risk_cancel_wait_wrong_do_zero_probe`; `...test_f17_google_completed_is_fresh_presence_only_and_uses_only_checkin`; `...test_f17_google_verify_missing_package_and_no_account_type_are_blocked_or_fail`; `...test_f17_unavailable_account_dump_is_blocked_not_success` | 静态 guide 三个分支 data 恰为空、仅允许 observations 白名单；waiting/cancel/risk/wrong 零探测；completed 只用 `--checkin`、无 baseline/新增声明；缺包 GMS、不可观测 VERIFY、零账号 FAIL |

## 架构勘误新增的 G1 断言

| 项 | 自动测试 |
|---|---|
| 唯一封闭契约、全局解析哨兵、每命令选项绑定、data/manual/next 子 schema、不可达原因已删除 | `test_contract_cli.ContractTests` 六项；`test_cli_parse` 十项；`tests.validators.validate_envelope` |
| SSID 自身面零原始值；仅开放 apply 的底层 connect-network argv 例外 | `test_contract_cli.ContractTests.test_raw_ssid_has_zero_own_surfaces_and_one_lower_adb_exception`; `test_workflow...test_f01_open_apply_closes_loop_with_verified_transition`; `test_subprocess_secret...test_real_pipeline_check_has_structured_argv_bounded_stderr_and_zero_sentinel` |
| 写前授权失效、初始过期、撤销 | `test_workflow...test_authorization_expiry_after_precheck_is_not_run_before_dispatch`; `test_intents_auth...test_initial_authorization_expiry_blocks_before_target_and_revoke_takes_effect` |
| 写前安全冲突 | `test_workflow...test_disabled_airplane_other_vpn_proxy_portal_are_blocked_without_write` |
| API 越界原因按 operation 封闭（真实 G2 QA No-Go） | `test_state_machines.OutOfRangeIdentityScopeTests.test_api37_out_of_range_identity_reason_is_operation_bounded` |
| pending 无秘密 schema、recover/已有 pending 自动归档 | `test_intents_auth.IntentTests` 九项 |
| ACL 当前用户、防 junction/reparse、固定状态根 | `test_state_security.StateRootSecurityTests` 四项 |
| 真实有界子进程/hash pin/环境清除 | `test_subprocess_secret.RealSubprocessBoundaryTests` 四项；`SecretSurfaceTests` 四项 |
| 变异：exit0 即 PASS、漏 OS 锁、泄 sentinel | `test_mutations...test_exit_zero_missing_lock_and_sentinel_mutants_are_killed`；三个 KILLED |

实际全量命令与结果见 `docs/phase1/evidence/g1-results.md`。任何真实设备测试不在本矩阵内。
