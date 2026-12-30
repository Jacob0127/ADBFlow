"""Negative guards and envelope selftests for Item183 resource preparation."""

from __future__ import annotations

import copy
import json
import secrets
import shutil
from pathlib import Path
from typing import Callable

from . import resource_config as R

REPO = Path(__file__).resolve().parents[2]
CANDIDATE = "a" * 40
TREE = "b" * 40
HARNESS = "c" * 64


def _n(prefix: str) -> str:
    return prefix + secrets.token_hex(8)


def _config(rel: str) -> dict:
    power_env = _n("vmqa-")
    return {
        "schema_version": "1.0",
        "authorization": {"item": 183, "owner_selection": "ONE_TIME_ISOLATED_QA_RESOURCES", "one_time": True, "scope": "SYNTHETIC_QA_ONLY_NO_REAL_DEVICE_STATE_CREDENTIALS_OR_INTERNET"},
        "candidate": {"sha": CANDIDATE, "tree": TREE},
        "evidence_root": rel,
        "profiles": {
            "SYMLINK_ISOLATED_QA": {
                "status": "RESOURCE_READY", "environment_id": _n("symqa-"), "account_isolation": "DEDICATED_ISOLATED_QA_WINDOWS_ACCOUNT",
                "controller": "SECREATESYMBOLICLINKPRIVILEGE_ISOLATED_QA_IDENTITY", "root_scope": "QA_AUTHORIZED_OS_TEMP_ONLY",
                "symlink_probe": {"created": True, "is_symlink": True, "reparse_observed": True, "winerror": None, "probe_cleaned": True},
                "one_time": True, "cleanup_required": True,
            },
            "ISOLATED_VM_ENOSPC": {
                "status": "RESOURCE_READY", "environment_id": _n("vmqa-"), "vm_id": _n("m7qa-vm-"), "snapshot_id": _n("snapqa-"),
                "volume_role": "SEPARATE_DISPOSABLE_MARKED_FAULT_VHDX_ONLY", "volume_nonce": _n("volqa-"),
                "fault_controller": "REAL_FILL_MARKED_DISPOSABLE_VHDX", "isolation": "NO_REAL_DEVICE_NO_REAL_STATE_NO_INTERNET_NO_CREDENTIALS",
                "one_time": True, "cleanup_required": True,
            },
            "ISOLATED_VM_POWER_CUT_REORDER": {
                "status": "RESOURCE_READY", "environment_id": power_env, "vm_id": _n("m7qa-vm-"), "snapshot_id": _n("snapqa-"),
                "volume_role": "SEPARATE_DISPOSABLE_MARKED_FAULT_VHDX_ONLY", "volume_nonce": _n("volqa-"),
                "power_controller": "HYPERV_STOP_VM_TURN_OFF",
                "hard_power_attestation": {"attestation_id": _n("attqa-"), "method": "HYPERV_STOP_VM_TURN_OFF", "one_time": True},
                "reorder_controller": "OWNER_APPROVED_STORAGE_DELAY_REORDER_CONTROLLER",
                "reorder_controller_attestation": {"attestation_id": _n("attqa-"), "controller_version": "qa-storage-fault-1.0", "active": True, "one_time": True},
                "boot_before": "bootqa-10000000", "isolation": "NO_REAL_DEVICE_NO_REAL_STATE_NO_INTERNET_NO_CREDENTIALS", "one_time": True, "cleanup_required": True,
            },
        },
    }


def _common(profile: str, test_id: str, config: dict) -> dict:
    symlink = profile == "SYMLINK_ISOLATED_QA"
    return {
        "schema_version": "1.0", "kind": "m7_v21_resource_experiment_envelope", "scope": "RESOURCE_EXPERIMENT_NOT_PRODUCT_PASS",
        "profile": profile, "test_id": test_id, "candidate_sha": CANDIDATE, "candidate_tree": TREE, "harness_sha": HARNESS,
        "item183_authorization": {"item": 183, "parallel_or_separate_from_runtime_result": "SEPARATE_RESOURCE_ATTESTATION", "resource_authorization_not_product_pass": True},
        "environment": {"environment_id": config["profiles"][profile]["environment_id"], "kind": "DEDICATED_ISOLATED_QA_WINDOWS_ACCOUNT" if symlink else "ISOLATED_QA_VM", "isolated": True, "one_time": True, "cleanup_policy": "DELETE_QA_TEMP_ONLY" if symlink else "DISCARD_SNAPSHOT_DETACH_AND_REMOVE_DISPOSABLE_VOLUME", "evidence_root_label": "QA_OWNED_RESOURCE_EVIDENCE_ROOT"},
        "execution": {"command": ["py", "-3.14", "-B", "-m", "qa.m7_v21.candidate_worker", "--test", test_id], "seed": "selftest", "rc": 0, "duration_ms": 1, "started_at": "2026-12-30T00:00:00Z", "finished_at": "2026-12-30T00:00:01Z"},
        "observations": {},
        "cleanup": {"performed": True, "succeeded": True, "scope": "DELETE_QA_TEMP_ONLY" if symlink else "DISCARD_SNAPSHOT_DETACH_AND_REMOVE_DISPOSABLE_VOLUME", "remaining_artifacts_count": 0},
        "product_runtime_pass": False,
    }


def _envelopes(config: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    e = _common("SYMLINK_ISOLATED_QA", "D-FS-004", config)
    e["observations"]["symlink"] = {"created": True, "is_symlink": True, "reparse_observed": True, "winerror": None, "path_inside_authorized_root": True, "ordinary_junction_substitute": False}
    out["SYMLINK_ISOLATED_QA"] = e
    e = _common("ISOLATED_VM_ENOSPC", "F-DUR-008", config); p = config["profiles"]["ISOLATED_VM_ENOSPC"]
    e["environment"].update({"vm_id": p["vm_id"], "snapshot_id": p["snapshot_id"], "volume_nonce": p["volume_nonce"], "guest_candidate_root": "EXACT_QA_ARCHIVE_EXTRACTION_ONLY"})
    e["observations"]["enospc"] = {"controller": p["fault_controller"], "real_fs_error": "ERROR_DISK_FULL", "os_error_number": 112, "write_failed": True, "volume_nonce_match": True, "marked_disposable_volume_only": True, "filler_bytes_written": 1048576, "ordinary_directory_mock_used": False, "process_kill_substitute_used": False}
    e["cleanup"].update({"volume_detached": True, "volume_removed_or_quarantined": True, "snapshot_discarded": True}); out["ISOLATED_VM_ENOSPC"] = e
    e = _common("ISOLATED_VM_POWER_CUT_REORDER", "F-DUR-011", config); p = config["profiles"]["ISOLATED_VM_POWER_CUT_REORDER"]
    e["environment"].update({"vm_id": p["vm_id"], "snapshot_id": p["snapshot_id"], "volume_nonce": p["volume_nonce"], "guest_candidate_root": "EXACT_QA_ARCHIVE_EXTRACTION_ONLY"})
    e["observations"]["power_cut_reorder"] = {"power_controller": p["power_controller"], "hard_power_attestation_id": p["hard_power_attestation"]["attestation_id"], "forced_power_off_observed": True, "ordinary_process_kill_used": False, "boot_before": p["boot_before"], "boot_after": "bootqa-20000000", "rebooted_from_same_snapshot_and_volume": True, "filesystem_recovery_or_dirty_state_observed": True, "reorder_controller": p["reorder_controller"], "reorder_controller_attestation_id": p["reorder_controller_attestation"]["attestation_id"], "reorder_injection_executed": True, "reorder_evidence_ref": "attqa-reorder-observation-0001", "storage_state_observations_recorded": True}
    e["cleanup"].update({"volume_detached": True, "volume_removed_or_quarantined": True, "snapshot_discarded": True}); out["ISOLATED_VM_POWER_CUT_REORDER"] = e
    return out


def run_selftest() -> dict:
    results: list[dict[str, object]] = []
    root = (REPO / "artifacts" / "resource-evidence" / ("m7qa-selftest-" + secrets.token_hex(8))).resolve()
    root.mkdir(parents=True, exist_ok=False)
    config = _config(root.relative_to(REPO).as_posix()); envelopes = _envelopes(config)
    ids = {"SYMLINK_ISOLATED_QA": "D-FS-004", "ISOLATED_VM_ENOSPC": "F-DUR-008", "ISOLATED_VM_POWER_CUT_REORDER": "F-DUR-011"}
    def check(name: str, fn: Callable[[], None]) -> None:
        try: fn()
        except Exception as exc: results.append({"test_id": "QA-RESOURCE-ST-" + name, "status": "FAIL", "detail": type(exc).__name__})
        else: results.append({"test_id": "QA-RESOURCE-ST-" + name, "status": "PASS", "detail": "EXPECTED_GUARD_OBSERVED"})
    def config_bad(name: str, mutate: Callable[[dict], None], fragment: str) -> None:
        def inner() -> None:
            c = copy.deepcopy(config); mutate(c); errors = R.validate_resource_config_object(c, expected_candidate_sha=CANDIDATE, expected_candidate_tree=TREE, repo_root=REPO); assert any(fragment in x for x in errors), errors
        check(name, inner)
    def envelope_bad(name: str, profile: str, mutate: Callable[[dict], None], fragment: str) -> None:
        def inner() -> None:
            e = copy.deepcopy(envelopes[profile]); mutate(e); errors = R.validate_resource_envelope(e, config=config, candidate_sha=CANDIDATE, candidate_tree=TREE, harness_sha=HARNESS, test_id=ids[profile]); assert any(fragment in x for x in errors), errors
        check(name, inner)
    check("001-VALID-READY-CONFIG", lambda: (_ for _ in ()).throw(AssertionError()) if R.validate_resource_config_object(config, expected_candidate_sha=CANDIDATE, expected_candidate_tree=TREE, repo_root=REPO) else None)
    check("002-DEFAULT-NO-PROFILE", lambda: None if R.profile_for_test("D-FS-004", {}) is None and R.profile_for_test("A-KEY-001", config) is None else (_ for _ in ()).throw(AssertionError()))
    config_bad("003-WRONG-CANDIDATE", lambda c: c["candidate"].update({"sha": "d" * 40}), "CANDIDATE_IDENTITY_MISMATCH")
    config_bad("004-EVIDENCE-TRAVERSAL", lambda c: c.update({"evidence_root": "artifacts/resource-evidence/../outside"}), "EVIDENCE_ROOT_NOT_PREPARED")
    config_bad("005-SECRET-KEY-FORBIDDEN", lambda c: c.update({"password": "selftest-only"}), "SECRET_LIKE_KEY")
    config_bad("006-NOT-READY-STATUS", lambda c: c["profiles"]["SYMLINK_ISOLATED_QA"].update({"status": "AUTHORIZED_NOT_READY"}), "SCHEMA:")
    config_bad("007-FAILED-SYMLINK-PROBE", lambda c: c["profiles"]["SYMLINK_ISOLATED_QA"]["symlink_probe"].update({"created": False, "winerror": 1314}), "SYMLINK_PROBE_NOT_POSITIVE")
    config_bad("008-ORDINARY-DIRECTORY-SUBSTITUTE", lambda c: c["profiles"]["ISOLATED_VM_ENOSPC"].update({"fault_controller": "ORDINARY_HOST_DIRECTORY"}), "SCHEMA:")
    config_bad("009-MISSING-REORDER-CONTROLLER", lambda c: c["profiles"]["ISOLATED_VM_POWER_CUT_REORDER"].pop("reorder_controller"), "SCHEMA:")
    config_bad("010-DUPLICATE-ENV-ID", lambda c: c["profiles"]["ISOLATED_VM_ENOSPC"].update({"environment_id": c["profiles"]["ISOLATED_VM_POWER_CUT_REORDER"]["environment_id"]}), "DUPLICATE_ENVIRONMENT_ID")
    config_bad("011-SAME-POWER-REORDER-ATTESTATION", lambda c: c["profiles"]["ISOLATED_VM_POWER_CUT_REORDER"]["reorder_controller_attestation"].update({"attestation_id": c["profiles"]["ISOLATED_VM_POWER_CUT_REORDER"]["hard_power_attestation"]["attestation_id"]}), "MUST_BE_DISTINCT")
    def valid_all() -> None:
        for profile, e in envelopes.items():
            errors = R.validate_resource_envelope(e, config=config, candidate_sha=CANDIDATE, candidate_tree=TREE, harness_sha=HARNESS, test_id=ids[profile]); assert errors == [], (profile, errors)
    check("012-VALID-THREE-ENVELOPES", valid_all)
    envelope_bad("013-PRODUCT-PASS-FORBIDDEN", "SYMLINK_ISOLATED_QA", lambda e: e.update({"product_runtime_pass": True}), "SCHEMA:")
    envelope_bad("014-SYMLINK-JUNCTION-SUBSTITUTE", "SYMLINK_ISOLATED_QA", lambda e: e["observations"]["symlink"].update({"ordinary_junction_substitute": True}), "SYMLINK_RESOURCE_OBSERVATION_INCOMPLETE")
    envelope_bad("015-ENOSPC-DIRECTORY-MOCK", "ISOLATED_VM_ENOSPC", lambda e: e["observations"]["enospc"].update({"ordinary_directory_mock_used": True}), "REAL_ENOSPC_OBSERVATION_INCOMPLETE")
    envelope_bad("016-ENOSPC-PROCESS-KILL", "ISOLATED_VM_ENOSPC", lambda e: e["observations"]["enospc"].update({"process_kill_substitute_used": True}), "REAL_ENOSPC_OBSERVATION_INCOMPLETE")
    envelope_bad("017-ENOSPC-MOCKED-ERROR", "ISOLATED_VM_ENOSPC", lambda e: e["observations"]["enospc"].update({"real_fs_error": "MOCKED_ENOSPC"}), "REAL_ENOSPC_OBSERVATION_INCOMPLETE")
    envelope_bad("018-POWER-PROCESS-KILL", "ISOLATED_VM_POWER_CUT_REORDER", lambda e: e["observations"]["power_cut_reorder"].update({"ordinary_process_kill_used": True}), "REAL_POWER_CUT_RESTART_OBSERVATION_INCOMPLETE")
    envelope_bad("019-POWER-BOOT-UNCHANGED", "ISOLATED_VM_POWER_CUT_REORDER", lambda e: e["observations"]["power_cut_reorder"].update({"boot_after": e["observations"]["power_cut_reorder"]["boot_before"]}), "REAL_POWER_CUT_RESTART_OBSERVATION_INCOMPLETE")
    envelope_bad("020-REORDER-NOT-EXECUTED", "ISOLATED_VM_POWER_CUT_REORDER", lambda e: e["observations"]["power_cut_reorder"].update({"reorder_injection_executed": False}), "STORAGE_REORDER_OBSERVATION_INCOMPLETE")
    envelope_bad("021-CLEANUP-INCOMPLETE", "ISOLATED_VM_POWER_CUT_REORDER", lambda e: e["cleanup"].update({"snapshot_discarded": False}), "DISPOSABLE_VOLUME_CLEANUP_INCOMPLETE")
    shutil.rmtree(root)
    passed = sum(x["status"] == "PASS" for x in results)
    return {"schema_version": "1.0", "scope": "HARNESS_RESOURCE_SELFTEST", "product_runtime_pass": False, "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results)}, "temp_cleanup": {"performed": True, "succeeded": not root.exists()}, "results": results}


def main() -> int:
    report = run_selftest(); print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)); return 0 if report["counts"]["FAIL"] == 0 and report["temp_cleanup"]["succeeded"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
