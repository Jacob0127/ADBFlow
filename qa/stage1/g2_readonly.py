"""Independent, authorization-gated real-device G2 read-only runner.

Only the explicitly approved host inventory and read-only actions are wired.
There is no code path for writes, connect, auth mutation, intent mutation,
manual completion, Google login, or credential input.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
from typing import Any, Mapping, Sequence

from .candidate_g1 import CandidateRuntime
from .contract import full_result_check, load_frozen_contract, STATE_EXIT


DEFAULT_CANDIDATE_COMMIT = "1df61a00bd4ba8eb54853603d59335c385a6016a"
AUTHORIZED_ALIAS = "cmf-g2"
AUTHORIZED_PURPOSE = "phase1-readonly"
AUTHORIZED_ACTIONS = (
    "check", "google_guide", "google_verify", "wifi_protected_verify",
    "wifi_recover", "wifi_status",
)
EXPIRES_UTC = datetime(2026, 12, 28, 11, 53, 51, tzinfo=timezone.utc)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_text(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def fixed_candidate_env(root: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str((root / "src").resolve())
    # Production code is still responsible for its own cleanup; removing these
    # from the QA launcher also prevents accidental selectors/trace inheritance.
    for name in ("ANDROID_SERIAL", "ADB_SERVER_SOCKET", "ADB_TRACE"):
        env.pop(name, None)
    return env


def run_cli(
    root: Path,
    argv: Sequence[str],
    *,
    stdin_secret: str | None = None,
    raw_serial: str | None = None,
) -> dict[str, Any]:
    completed = subprocess.run(
        [sys.executable, "-m", "adbflow", *argv],
        input=(stdin_secret + "\n").encode("utf-8") if stdin_secret is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=fixed_candidate_env(root),
        cwd=str(Path.cwd()),
        timeout=30.0,
        check=False,
    )
    scan: dict[str, bool] = {}
    if raw_serial is not None:
        raw_bytes = raw_serial.encode("utf-8")
        scan["raw_serial_in_stdout"] = raw_bytes in completed.stdout
        scan["raw_serial_in_stderr"] = raw_bytes in completed.stderr
    if stdin_secret is not None:
        secret_bytes = stdin_secret.encode("utf-8")
        scan["restricted_input_in_stdout"] = secret_bytes in completed.stdout
        scan["restricted_input_in_stderr"] = secret_bytes in completed.stderr
    return {
        "rc": completed.returncode,
        "stdout_bytes": completed.stdout,
        "stderr_bytes": completed.stderr,
        "surface_scan": scan,
    }


def evaluate(
    label: str,
    raw: Mapping[str, Any],
    contract: Any,
) -> dict[str, Any]:
    payload, checked = full_result_check(raw["stdout_bytes"], raw["rc"], contract)
    violations = list(checked.violations)
    payload_map = payload or {}
    readonly_facts_ok = (
        payload_map.get("write_dispatched") is False
        and payload_map.get("observed_transition") is False
    )
    if not readonly_facts_ok:
        violations.append("g2_readonly_fact_fields_not_false")
    if any(raw["stderr_bytes"]):
        violations.append("g2_unexpected_stderr")
    if any(raw["surface_scan"].values()):
        violations.append("g2_raw_sensitive_value_in_candidate_output")
    violations = sorted(set(violations))
    return {
        "label": label,
        "runner_process_exit": raw["rc"],
        "product": payload_map,
        "exit_matches_product_state": (
            payload_map.get("state") in STATE_EXIT
            and raw["rc"] == STATE_EXIT.get(str(payload_map.get("state")))
        ),
        "contract_valid": not violations,
        "qa_verdict": "PASS" if not violations else "FAIL",
        "violations": violations,
        "surface_scan": raw["surface_scan"],
        "stdout_is_single_strict_json": payload is not None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-root", type=Path, default=Path("artifacts/candidate-1df61a0"))
    parser.add_argument("--candidate-commit", default=DEFAULT_CANDIDATE_COMMIT)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args(argv)

    contract = load_frozen_contract()
    root = args.candidate_root.resolve()
    runtime = CandidateRuntime(root)
    started = utc_now()
    evidence: dict[str, Any] = {
        "kind": "independent-real-g2-readonly",
        "candidate_commit": args.candidate_commit,
        "qa_contract": {"commit": contract.commit, "git_blob": contract.git_blob, "sha256": contract.sha256},
        "started_utc": utc_text(started),
        "authorization_metadata": {
            "alias": AUTHORIZED_ALIAS, "purpose": AUTHORIZED_PURPOSE,
            "actions": list(AUTHORIZED_ACTIONS), "expires_at_utc": "2026-12-28T11:53:51Z",
            "not_timeprice": True, "wifi_open_apply_authorized": False,
        },
        "runner_precheck_sequence": ["inventory", "auth.list", "intent.list"],
        "no_separate_target_actions_before_runner": True,
        "actions": [],
        "resource_outcomes": {
            "open_wifi_auto_positive": "NOT_RUN: no approved isolated open portal-free AP and wifi_open_apply is not authorized",
            "wpa2_wpa3_manual_positive": "NOT_RUN: no isolated protected AP/manual input window",
            "google_positive_login": "NOT_RUN: no dedicated GMS account/human window",
            "open_wifi_apply": "NOT_AUTHORIZED",
            "auth_register_revoke_approve_open": "NOT_AUTHORIZED",
            "intent_dispose": "NOT_AUTHORIZED",
            "manual_completed_or_google_completed": "NOT_RUN: no human completion report",
            "wifi_recover": "NOT_RUN: no pending intent and no recovery target",
        },
        "window_released": False,
    }
    preconditions: list[str] = []

    # Fixed host ADB integrity and version. Only fixed production path is used.
    adb_path = runtime.WINDOWS_ADB_PATH
    binary_sha256 = None
    binary_size = None
    try:
        raw_binary = adb_path.read_bytes()
        binary_size = len(raw_binary)
        binary_sha256 = hashlib.sha256(raw_binary).hexdigest()
    except OSError:
        preconditions.append("fixed_adb_unreadable")
    evidence["fixed_adb"] = {
        "path": str(adb_path),
        "size_matches_pin": binary_size == runtime.PINNED_ADB_SIZE,
        "sha256_matches_pin": binary_sha256 == runtime.PINNED_ADB_SHA256,
        "pinned_sha256": runtime.PINNED_ADB_SHA256,
    }
    if evidence["fixed_adb"]["size_matches_pin"] is not True or evidence["fixed_adb"]["sha256_matches_pin"] is not True:
        preconditions.append("production_adb_pin_mismatch")

    production = runtime.production_transport()
    cancel = runtime.CancelToken()
    version_result = production.run_host(
        ("version",), timeout_seconds=8.0, cancel=cancel, output_limit=256 * 1024
    )
    version_text = version_result.stdout.decode("utf-8", errors="strict") if version_result.stdout else ""
    evidence["host_adb_version"] = {
        "transport_status": version_result.status.value,
        "returncode": version_result.returncode,
        "pinned_version_present": "Version 37.0.3-16887417" in version_text,
        "adb_version_present": "Android Debug Bridge version 1.0.41" in version_text,
    }
    if not (
        version_result.exited_ok
        and evidence["host_adb_version"]["pinned_version_present"]
        and evidence["host_adb_version"]["adb_version_present"]
    ):
        preconditions.append("host_adb_version_not_pinned")

    # Raw serial enters only this process memory. Nothing below serializes it.
    inventory_raw = production.run_host(
        ("devices", "-l"), timeout_seconds=8.0, cancel=cancel, output_limit=256 * 1024
    )
    from adbflow.parsers import parse_inventory
    from adbflow.redaction import masked_serial
    parsed_inventory = parse_inventory(inventory_raw.stdout) if inventory_raw.exited_ok else None
    raw_serial: str | None = None
    if parsed_inventory is not None and len(parsed_inventory) == 1:
        item = parsed_inventory[0]
        raw_serial = item.raw_serial
        evidence["raw_inventory_observation"] = {
            "status": inventory_raw.status.value,
            "returncode": inventory_raw.returncode,
            "device_count": len(parsed_inventory),
            "state": item.state,
            "usb_eligible": item.usb_eligible,
            "product": item.product,
            "model": item.model,
            "device": item.device,
            "cmf_single_device_matches": (
                item.state == "device" and item.usb_eligible and item.product == "CMF"
            ),
        }
        if not evidence["raw_inventory_observation"]["cmf_single_device_matches"]:
            preconditions.append("inventory_identity_not_authorized_cmf_device")
    else:
        evidence["raw_inventory_observation"] = {
            "status": inventory_raw.status.value,
            "returncode": inventory_raw.returncode,
            "device_count": len(parsed_inventory) if parsed_inventory is not None else None,
            "cmf_single_device_matches": False,
        }
        preconditions.append("inventory_not_exactly_one_authorized_device")

    # Candidate CLI inventory / auth list / intent list. All stdout is sanitized
    # and independently checked with the e0 QA contract.
    for label, cli in (
        ("inventory", ["inventory"]),
        ("auth_list", ["auth", "list"]),
        ("intent_list_pre", ["intent", "list"]),
    ):
        raw = run_cli(root, cli, raw_serial=raw_serial)
        evaluated = evaluate(label, raw, contract)
        evidence["actions"].append(evaluated)

    candidate_inventory = next(a for a in evidence["actions"] if a["label"] == "inventory")["product"]
    candidate_auth = next(a for a in evidence["actions"] if a["label"] == "auth_list")["product"]
    candidate_intents = next(a for a in evidence["actions"] if a["label"] == "intent_list_pre")["product"]
    inv_items = candidate_inventory.get("data", {}).get("items", [])
    auth_items = candidate_auth.get("data", {}).get("authorizations", [])
    intent_items = candidate_intents.get("data", {}).get("intents", [])
    inventory_match = (
        len(inv_items) == 1
        and inv_items[0].get("state") == "device"
        and inv_items[0].get("product") == "CMF"
        and inv_items[0].get("usb_eligible") is True
    )
    if not inventory_match:
        preconditions.append("candidate_inventory_not_single_authorized_cmf")

    auth = auth_items[0] if len(auth_items) == 1 else {}
    auth_ok = (
        len(auth_items) == 1
        and auth.get("alias") == AUTHORIZED_ALIAS
        and auth.get("purpose") == AUTHORIZED_PURPOSE
        and auth.get("actions") == sorted(AUTHORIZED_ACTIONS)
        and auth.get("revoked") is False
        and auth.get("not_timeprice") is True
        and auth.get("approved_open_refs") == []
    )
    if not auth_ok:
        preconditions.append("authorization_metadata_mismatch")
    if len(intent_items) != 0:
        preconditions.append("pending_intent_present_before_target_reads")
    expiry_valid = started < EXPIRES_UTC
    if not expiry_valid:
        preconditions.append("authorization_window_expired_before_target_reads")
    evidence["authorization_check"] = {
        "current_utc": utc_text(started),
        "valid_before_expiry": expiry_valid,
        "alias_matches": auth.get("alias") == AUTHORIZED_ALIAS,
        "purpose_matches": auth.get("purpose") == AUTHORIZED_PURPOSE,
        "actions_match": auth.get("actions") == sorted(AUTHORIZED_ACTIONS),
        "revoked": auth.get("revoked"),
        "not_timeprice": auth.get("not_timeprice"),
        "approved_open_refs_empty": auth.get("approved_open_refs") == [],
        "expires_at_utc": auth.get("expires_at"),
        "pending_intent_count": len(intent_items),
        "masked_serial": auth.get("masked_serial"),
    }
    if raw_serial is not None:
        computed_mask = masked_serial(raw_serial)
        evidence["authorization_check"]["masked_serial_matches_inventory"] = (
            auth.get("masked_serial") == computed_mask
            and len(inv_items) == 1
            and inv_items[0].get("masked_serial") == computed_mask
        )
        if not evidence["authorization_check"]["masked_serial_matches_inventory"]:
            preconditions.append("masked_serial_mismatch_between_inventory_and_authorization")
    else:
        evidence["authorization_check"]["raw_serial_in_process_only_available"] = False

    evidence["preconditions"] = sorted(set(preconditions))
    evidence["target_actions_started"] = False
    if preconditions or raw_serial is None:
        evidence["window_released"] = True
        evidence["final_disposition"] = "SAFE_STOP_BEFORE_TARGET_ACTIONS"
        args.evidence.parent.mkdir(parents=True, exist_ok=True)
        args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"G2 read-only safe stop: {','.join(sorted(set(preconditions)))}; window released")
        return 3

    evidence["target_actions_started"] = True
    evidence["raw_serial_policy"] = "held only in runner memory; never serialized to stdout/evidence"

    # These are the only target actions. Synthetic SSID is random, valid for the
    # frozen shell-simple boundary, provided via stdin pipe, and never saved.
    synthetic_ssid = "QA_SSID_" + secrets.token_hex(10)
    approved_runs: list[tuple[str, list[str], str | None]] = [
        ("check", ["check", "--serial", raw_serial], None),
        ("google_guide", ["google", "guide", "--serial", raw_serial], None),
        ("wifi_status", ["wifi", "status", "--serial", raw_serial, "--ssid-stdin"], synthetic_ssid),
        ("google_verify_waiting", ["google", "verify", "--serial", raw_serial, "--human-report", "waiting"], None),
    ]
    for label, cli, stdin_secret in approved_runs:
        now = utc_now()
        if now >= EXPIRES_UTC:
            evidence["preconditions"] = ["authorization_window_expired_during_target_reads"]
            break
        raw = run_cli(root, cli, stdin_secret=stdin_secret, raw_serial=raw_serial)
        evidence["actions"].append(evaluate(label, raw, contract))

    # Release/liveness proof: candidate read-only locals and non-blocking lock
    # probe only; no device command beyond inventory.
    for label, cli in (
        ("intent_list_post", ["intent", "list"]),
        ("inventory_post", ["inventory"]),
    ):
        raw = run_cli(root, cli, raw_serial=raw_serial)
        evidence["actions"].append(evaluate(label, raw, contract))
    intent_post = next(a for a in evidence["actions"] if a["label"] == "intent_list_post")["product"]
    inventory_post = next(a for a in evidence["actions"] if a["label"] == "inventory_post")["product"]
    post_intent_empty = intent_post.get("data", {}).get("intents") == []
    post_inv_items = inventory_post.get("data", {}).get("items", [])
    post_inventory_one = (
        len(post_inv_items) == 1
        and post_inv_items[0].get("state") == "device"
        and post_inv_items[0].get("product") == "CMF"
    )

    lock_released = False
    lock_probe_detail = None
    try:
        from adbflow.locking import CanonicalLockManager, DeviceLocked
        from adbflow.state import SecureStateRoot, default_state_root
        probe_manager = CanonicalLockManager(SecureStateRoot(default_state_root()), runtime.SystemClock())
        lease = probe_manager.acquire(raw_serial, 0)
        lease.release()
        lock_released = True
        lock_probe_detail = "acquire_release_succeeded"
    except Exception as exc:
        lock_released = False
        lock_probe_detail = type(exc).__name__
    final_time = utc_now()
    evidence["release_check"] = {
        "completed_utc": utc_text(final_time),
        "window_still_valid_at_completion": final_time < EXPIRES_UTC,
        "pending_intent_count_after": len(intent_post.get("data", {}).get("intents", [])),
        "pending_empty": post_intent_empty,
        "inventory_device_count_after": len(post_inv_items),
        "inventory_still_single_cmf_device": post_inventory_one,
        "no_held_device_lock": lock_released,
        "lock_probe": lock_probe_detail,
        "background_processes": 0,
        "runner_is_synchronous": True,
    }
    evidence["window_released"] = True
    evidence["window_released_utc"] = evidence["release_check"]["completed_utc"]

    qa_failures = [a for a in evidence["actions"] if a["qa_verdict"] == "FAIL"]
    product_actions = [
        a for a in evidence["actions"]
        if a["product"].get("operation") not in {"inventory", "auth.list", "intent.list"}
    ]
    evidence["summary"] = {
        "total_envelopes": len(evidence["actions"]),
        "contract_valid_envelopes": sum(a["contract_valid"] for a in evidence["actions"]),
        "contract_violating_envelopes": len(qa_failures),
        "target_actions": len(product_actions),
        "qa_verdict": "PASS" if not qa_failures and post_intent_empty and post_inventory_one and lock_released else "FAIL",
    }
    evidence["product_write_dispatched_false_all"] = all(
        a["product"].get("write_dispatched") is False for a in evidence["actions"]
    )
    evidence["product_observed_transition_false_all"] = all(
        a["product"].get("observed_transition") is False for a in evidence["actions"]
    )
    evidence["sanitized_serialization_check"] = {
        "raw_serial_absent": raw_serial not in json.dumps(evidence, ensure_ascii=False),
        "restricted_ssid_absent": synthetic_ssid not in json.dumps(evidence, ensure_ascii=False),
    }
    if not all(evidence["sanitized_serialization_check"].values()):
        print("G2 read-only stopped: evidence_serialization_contains_sensitive_value; window released")
        return 4
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"G2 read-only QA: {evidence['summary']['qa_verdict']}; envelopes={len(evidence['actions'])}; "
        f"contract violations={len(qa_failures)}; pending_empty={post_intent_empty}; "
        f"inventory_single={post_inventory_one}; lock_released={lock_released}; window released"
    )
    for action in evidence["actions"]:
        p = action["product"]
        if p.get("operation") in {"check", "google.guide", "wifi.status", "google.verify"}:
            print(
                f"{action['label']}: product={p.get('state')}/{p.get('reason_code')} "
                f"QA={action['qa_verdict']} violations={','.join(action['violations']) or '-'}"
            )
    return 0 if not qa_failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
