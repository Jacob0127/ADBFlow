"""Explicit Item183 resource-profile loader and negative guards.

No profile is inferred from a normal host directory. A future exact candidate
run must present a complete non-secret configuration and an existing QA-owned
evidence root for each resource experiment it intends to execute.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import oracle

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parents[1]
CONFIG_SCHEMA_PATH = PACKAGE_ROOT / "resource_config.schema.json"
ENVELOPE_SCHEMA_PATH = PACKAGE_ROOT / "resource_envelope.schema.json"
PROFILE_TEST_MAP = {
    "D-FS-004": "SYMLINK_ISOLATED_QA",
    "F-DUR-008": "ISOLATED_VM_ENOSPC",
    "F-DUR-011": "ISOLATED_VM_POWER_CUT_REORDER",
}
SECRET_KEY_FRAGMENTS = ("password", "passwd", "token", "secret", "credential", "private_key", "api_key")


class ResourceConfigError(ValueError):
    def __init__(self, codes: list[str]):
        self.codes = codes
        super().__init__(",".join(codes))


def _schema(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _secret_keys(value: object, *, path: str = "$") -> list[str]:
    findings: list[str] = []
    if type(value) is dict:
        for key, child in value.items():
            lowered = str(key).lower()
            if any(fragment in lowered for fragment in SECRET_KEY_FRAGMENTS):
                findings.append(f"SECRET_LIKE_KEY:{path}")
            else:
                findings.extend(_secret_keys(child, path=path + "." + str(key)))
    elif type(value) is list:
        for child in value:
            findings.extend(_secret_keys(child, path=path + "[]"))
    return findings


def _evidence_root_ok(value: str, repo_root: Path, *, require_exists: bool = True) -> bool:
    if "\\" in value or ":" in value:
        return False
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return False
    base = (repo_root / "artifacts" / "resource-evidence").resolve()
    target = (repo_root / value).resolve()
    if not target.is_relative_to(base) or target == base:
        return False
    if target.is_symlink() or (hasattr(target, "is_junction") and target.is_junction()):
        return False
    return target.is_dir() if require_exists else True


def validate_resource_config_object(
    config: object,
    *,
    expected_candidate_sha: str,
    expected_candidate_tree: str,
    repo_root: Path = REPO_ROOT,
    evidence_root_must_exist: bool = True,
) -> list[str]:
    schema = _schema(CONFIG_SCHEMA_PATH)
    errors = [f"SCHEMA:{code}" for code, _path in oracle.schema_errors(config, schema, schema)]
    errors.extend(_secret_keys(config))
    if type(config) is not dict:
        return sorted(set(errors))
    candidate = config.get("candidate") if type(config.get("candidate")) is dict else {}
    if candidate.get("sha") != expected_candidate_sha or candidate.get("tree") != expected_candidate_tree:
        errors.append("CANDIDATE_IDENTITY_MISMATCH")
    evidence_root = config.get("evidence_root")
    if type(evidence_root) is str and not _evidence_root_ok(evidence_root, repo_root, require_exists=evidence_root_must_exist):
        errors.append("EVIDENCE_ROOT_NOT_PREPARED_QA_OWNED_ROOT")
    profiles = config.get("profiles") if type(config.get("profiles")) is dict else {}
    environment_ids = []
    for name, profile in profiles.items():
        if type(profile) is not dict:
            continue
        environment_ids.append(profile.get("environment_id"))
        if name == "SYMLINK_ISOLATED_QA":
            probe = profile.get("symlink_probe") if type(profile.get("symlink_probe")) is dict else {}
            if not (probe.get("created") is True and probe.get("is_symlink") is True and probe.get("reparse_observed") is True and probe.get("winerror") is None and probe.get("probe_cleaned") is True):
                errors.append("SYMLINK_PROBE_NOT_POSITIVE_AND_CLEANED")
        if name == "ISOLATED_VM_ENOSPC":
            if profile.get("volume_nonce") == profile.get("vm_id"):
                errors.append("VM_AND_VOLUME_NONCES_MUST_BE_DISTINCT")
        if name == "ISOLATED_VM_POWER_CUT_REORDER":
            hard = profile.get("hard_power_attestation") if type(profile.get("hard_power_attestation")) is dict else {}
            reorder = profile.get("reorder_controller_attestation") if type(profile.get("reorder_controller_attestation")) is dict else {}
            if hard.get("method") != profile.get("power_controller"):
                errors.append("HARD_POWER_ATTESTATION_CONTROLLER_MISMATCH")
            if not (reorder.get("active") is True and reorder.get("one_time") is True):
                errors.append("REORDER_CONTROLLER_NOT_ACTIVE_ONE_TIME")
            if hard.get("attestation_id") == reorder.get("attestation_id"):
                errors.append("POWER_AND_REORDER_ATTESTATIONS_MUST_BE_DISTINCT")
    if len(environment_ids) != len(set(environment_ids)):
        errors.append("DUPLICATE_ENVIRONMENT_ID")
    return sorted(set(errors))


def sanitize_resource_config(config: dict[str, Any]) -> dict[str, Any]:
    profiles = {}
    for name, profile in config.get("profiles", {}).items():
        profiles[name] = {
            "status": profile.get("status"),
            "environment_id": profile.get("environment_id"),
            "controller": profile.get("controller") or profile.get("fault_controller") or profile.get("power_controller"),
            "one_time": profile.get("one_time"),
            "cleanup_required": profile.get("cleanup_required"),
        }
    return {
        "schema_version": config.get("schema_version"),
        "authorization": config.get("authorization"),
        "candidate": config.get("candidate"),
        "evidence_root_label": "QA_OWNED_RESOURCE_EVIDENCE_ROOT",
        "profiles": profiles,
    }


def load_resource_config(
    path: str | Path,
    *,
    expected_candidate_sha: str,
    expected_candidate_tree: str,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    target = Path(path).resolve()
    try:
        config = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ResourceConfigError(["RESOURCE_CONFIG_UNREADABLE_OR_INVALID_JSON"]) from exc
    errors = validate_resource_config_object(config, expected_candidate_sha=expected_candidate_sha, expected_candidate_tree=expected_candidate_tree, repo_root=repo_root)
    if errors:
        raise ResourceConfigError(errors)
    return config


def profile_for_test(test_id: str, config: dict[str, Any]) -> dict[str, Any] | None:
    name = PROFILE_TEST_MAP.get(test_id)
    if name is None:
        return None
    profile = config.get("profiles", {}).get(name)
    if type(profile) is not dict:
        return None
    return {
        "name": name,
        "test_id": test_id,
        "status": profile.get("status"),
        "environment_id": profile.get("environment_id"),
        "evidence_root": config.get("evidence_root"),
        "one_time": True,
        "cleanup_required": True,
    }


def _valid_envelope_common(envelope: object, schema: dict[str, Any]) -> list[str]:
    return [f"SCHEMA:{code}" for code, _path in oracle.schema_errors(envelope, schema, schema)] + _secret_keys(envelope)


def validate_resource_envelope(
    envelope: object,
    *,
    config: dict[str, Any],
    candidate_sha: str,
    candidate_tree: str,
    harness_sha: str,
    test_id: str,
) -> list[str]:
    schema = _schema(ENVELOPE_SCHEMA_PATH)
    errors = _valid_envelope_common(envelope, schema)
    if type(envelope) is not dict:
        return sorted(set(errors))
    profile_name = PROFILE_TEST_MAP.get(test_id)
    profile = config.get("profiles", {}).get(profile_name) if profile_name else None
    environment = envelope.get("environment") if type(envelope.get("environment")) is dict else {}
    execution = envelope.get("execution") if type(envelope.get("execution")) is dict else {}
    observations = envelope.get("observations") if type(envelope.get("observations")) is dict else {}
    cleanup = envelope.get("cleanup") if type(envelope.get("cleanup")) is dict else {}
    if envelope.get("profile") != profile_name or envelope.get("test_id") != test_id:
        errors.append("TEST_OR_PROFILE_MISMATCH")
    if envelope.get("candidate_sha") != candidate_sha or envelope.get("candidate_tree") != candidate_tree or envelope.get("harness_sha") != harness_sha:
        errors.append("EXACT_CANDIDATE_OR_HARNESS_MISMATCH")
    if type(profile) is not dict:
        errors.append("PROFILE_NOT_READY_IN_CONFIG")
        return sorted(set(errors))
    if environment.get("environment_id") != profile.get("environment_id"):
        errors.append("ENVIRONMENT_ID_MISMATCH")
    if profile_name == "SYMLINK_ISOLATED_QA":
        obs = observations.get("symlink") if type(observations.get("symlink")) is dict else {}
        if not (obs.get("created") is True and obs.get("is_symlink") is True and obs.get("reparse_observed") is True and obs.get("path_inside_authorized_root") is True and obs.get("ordinary_junction_substitute") is False and cleanup.get("performed") is True and cleanup.get("succeeded") is True and cleanup.get("remaining_artifacts_count") == 0):
            errors.append("SYMLINK_RESOURCE_OBSERVATION_INCOMPLETE")
    elif profile_name == "ISOLATED_VM_ENOSPC":
        obs = observations.get("enospc") if type(observations.get("enospc")) is dict else {}
        if environment.get("vm_id") != profile.get("vm_id") or environment.get("snapshot_id") != profile.get("snapshot_id") or environment.get("volume_nonce") != profile.get("volume_nonce"):
            errors.append("VM_SNAPSHOT_VOLUME_IDENTITY_MISMATCH")
        if not (obs.get("real_fs_error") in {"ENOSPC", "ERROR_DISK_FULL"} and obs.get("write_failed") is True and obs.get("volume_nonce_match") is True and obs.get("marked_disposable_volume_only") is True and obs.get("ordinary_directory_mock_used") is False and obs.get("process_kill_substitute_used") is False and type(obs.get("filler_bytes_written")) is int and obs["filler_bytes_written"] > 0 and obs.get("controller") == profile.get("fault_controller")):
            errors.append("REAL_ENOSPC_OBSERVATION_INCOMPLETE")
        if not (cleanup.get("volume_detached") is True and cleanup.get("volume_removed_or_quarantined") is True and cleanup.get("snapshot_discarded") is True):
            errors.append("DISPOSABLE_VOLUME_CLEANUP_INCOMPLETE")
    elif profile_name == "ISOLATED_VM_POWER_CUT_REORDER":
        obs = observations.get("power_cut_reorder") if type(observations.get("power_cut_reorder")) is dict else {}
        hard = profile.get("hard_power_attestation", {})
        reorder = profile.get("reorder_controller_attestation", {})
        if environment.get("vm_id") != profile.get("vm_id") or environment.get("snapshot_id") != profile.get("snapshot_id") or environment.get("volume_nonce") != profile.get("volume_nonce"):
            errors.append("VM_SNAPSHOT_VOLUME_IDENTITY_MISMATCH")
        if not (obs.get("power_controller") == profile.get("power_controller") and obs.get("hard_power_attestation_id") == hard.get("attestation_id") and obs.get("forced_power_off_observed") is True and obs.get("ordinary_process_kill_used") is False and obs.get("boot_before") == profile.get("boot_before") and isinstance(obs.get("boot_after"), str) and obs.get("boot_after") not in {"", profile.get("boot_before")} and obs.get("rebooted_from_same_snapshot_and_volume") is True and obs.get("filesystem_recovery_or_dirty_state_observed") is True):
            errors.append("REAL_POWER_CUT_RESTART_OBSERVATION_INCOMPLETE")
        if not (obs.get("reorder_controller") == profile.get("reorder_controller") and obs.get("reorder_controller_attestation_id") == reorder.get("attestation_id") and obs.get("reorder_injection_executed") is True and isinstance(obs.get("reorder_evidence_ref"), str) and obs.get("storage_state_observations_recorded") is True):
            errors.append("STORAGE_REORDER_OBSERVATION_INCOMPLETE")
        if not (cleanup.get("volume_detached") is True and cleanup.get("volume_removed_or_quarantined") is True and cleanup.get("snapshot_discarded") is True):
            errors.append("DISPOSABLE_VOLUME_CLEANUP_INCOMPLETE")
    if envelope.get("product_runtime_pass") is not False:
        errors.append("RESOURCE_ENVELOPE_CANNOT_CLAIM_PRODUCT_PASS")
    return sorted(set(errors))
