"""Dedicated P0 runner manifest; pure data so it has no ADB or state side effects."""

from __future__ import annotations


TIER_BASELINE = "BASELINE_EXISTING"
TIER_PENDING = "PENDING_CONTRACT_DECISION"

HARNESS_CASES = [
    {"id": "tests.test_p0_harness.ProcessFixtureTests.test_raw_bytes_and_chunked_stdout_preserved", "kind": "harness_self_test", "tier": "HARNESS_SELF_TEST", "cr": "HARNESS", "items": [], "expected": "PASS"},
    {"id": "tests.test_p0_harness.ProcessFixtureTests.test_permission_marker_crosses_chunk_boundary", "kind": "harness_self_test", "tier": "HARNESS_SELF_TEST", "cr": "HARNESS", "items": [], "expected": "PASS"},
    {"id": "tests.test_p0_harness.ProcessFixtureTests.test_blocked_partial_response_times_out_without_partial_pass", "kind": "harness_self_test", "tier": "HARNESS_SELF_TEST", "cr": "HARNESS", "items": [], "expected": "PASS"},
    {"id": "tests.test_p0_harness.ProcessFixtureTests.test_cancel_during_blocked_process_is_initiated_cancel", "kind": "harness_self_test", "tier": "HARNESS_SELF_TEST", "cr": "HARNESS", "items": [], "expected": "PASS"},
    {"id": "tests.test_p0_harness.ProcessFixtureTests.test_grandchild_holds_pipe_until_exit_markers_then_releases", "kind": "harness_self_test", "tier": "HARNESS_SELF_TEST", "cr": "HARNESS", "items": [], "expected": "PASS"},
    {"id": "tests.test_p0_harness.BarrierAndFaultTests.test_cli_barrier_pauses_and_resumes_in_process_call", "kind": "harness_self_test", "tier": "HARNESS_SELF_TEST", "cr": "HARNESS", "items": [], "expected": "PASS"},
    {"id": "tests.test_p0_harness.BarrierAndFaultTests.test_intent_store_one_shot_faults_are_observable_and_temporary", "kind": "harness_self_test", "tier": "HARNESS_SELF_TEST", "cr": "HARNESS", "items": [], "expected": "PASS"},
    {"id": "tests.test_p0_harness.BarrierAndFaultTests.test_lock_release_fault_is_one_shot_and_recovers_handle", "kind": "harness_self_test", "tier": "HARNESS_SELF_TEST", "cr": "HARNESS", "items": [], "expected": "PASS"},
]


VERIFIED_1DF_CASES = [
    {
        "id": "tests.test_state_machines.OutOfRangeIdentityScopeTests.test_api37_out_of_range_identity_reason_is_operation_bounded",
        "kind": "verified_1df_control", "tier": TIER_BASELINE, "cr": "D-QA-G2-01",
        "items": ["Item94 follow-up", "Item112"], "expected": "PASS",
        "note": "Existing regression: API37 check uses UNSUPPORTED_OS while wifi.status/google.guide use contracted UNVERIFIED_COMBO with zero write.",
    },
]


BASELINE_CASES = [
    {"id": "tests.test_p0_b1_b2.B1ObservationTests.test_cr_b1_01_unknown_only_status_blocks_open_apply_before_write", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-B1-01", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_b1_b2.B1ObservationTests.test_cr_b1_01_unknown_only_status_is_not_status_pass", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-B1-01", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_b1_b2.B1ObservationTests.test_cr_b1_02_unknown_to_target_ip_drift_blocks_open_apply", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-B1-02", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_b1_b2.B1ObservationTests.test_cr_b1_02_unknown_to_target_ip_drift_is_not_status_pass", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-B1-02", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_b1_b2.B2CrossTargetArchiveTests.test_cr_b2_01_recover_with_different_satisfied_target_keeps_original_intent", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-B2-01", "items": ["Item101 BL-02"], "expected": "RED"},
    {"id": "tests.test_p0_b1_b2.B2CrossTargetArchiveTests.test_cr_b2_02_apply_with_different_satisfied_target_keeps_original_intent", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-B2-02", "items": ["Item101 BL-02"], "expected": "RED"},
    {"id": "tests.test_p0_b4.B4PostDispatchFaultTests.test_cr_p0_01_mark_dispatched_exception_after_initiated_is_outcome_unknown", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-P0-01/CR-B4-01", "items": ["Item101 BL-02"], "expected": "RED"},
    {"id": "tests.test_p0_b4.B4PostDispatchFaultTests.test_cr_p0_01_archive_exception_after_initiated_is_outcome_unknown", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-P0-01/CR-B4-01", "items": ["Item101 BL-02"], "expected": "RED"},
    {"id": "tests.test_p0_b4.B4PostDispatchFaultTests.test_cr_p0_01_release_exception_does_not_erase_unknown_dispatch_evidence", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-P0-01/CR-B4-01", "items": ["Item101 BL-02"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_p0_02_route_address_is_not_a_usable_status_ip", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-P0-02", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_p0_02_route_address_never_produces_already_satisfied", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-P0-02", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_p0_02_route_after_initiated_leaves_intent_unknown", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-P0-02", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_m5_01_unknown_current_with_saved_target_and_route_is_not_status_pass", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-M5-01", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_m5_01_unknown_current_with_saved_target_and_route_blocks_apply", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-M5-01", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_m5_02_unknown_current_after_initiated_is_not_verified_pass", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-M5-02", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_p0_03_unknown_nonempty_connectivity_blocks_before_write", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-P0-03", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_m1_01_mixed_mutation_receipt_with_trusted_satisfaction_is_pass", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-M1-01", "items": ["Item101 BL-02"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_m1_02_mixed_mutation_receipt_without_final_observation_is_unknown", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-M1-02", "items": ["Item101 BL-02"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_m4_01_proxy_service_stderr_with_rc0_empty_stdout_is_not_false", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-M4-01", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_m4_02_google_guide_stderr_ambiguity_is_not_missing_packages", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-M4-02", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_m4_02_google_verify_stderr_ambiguity_is_not_missing_packages", "kind": "baseline_red", "tier": TIER_BASELINE, "cr": "CR-M4-02", "items": ["Item100 BL-01"], "expected": "RED"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_p0_03_recognized_vpn_is_existing_state_conflict_control", "kind": "baseline_control", "tier": TIER_BASELINE, "cr": "CR-P0-03", "items": ["Item100 BL-01"], "expected": "PASS"},
    {"id": "tests.test_p0_observation.ObservationRegressionTests.test_cr_m4_negative_control_rc0_empty_stdout_and_empty_stderr_means_missing", "kind": "baseline_control", "tier": TIER_BASELINE, "cr": "CR-M4-NEG", "items": ["Item100 BL-01"], "expected": "PASS"},
]
