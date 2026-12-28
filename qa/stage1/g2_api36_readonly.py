"""Authorized API36-target G2 read-only runner with explicit M3 exclusion."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import secrets
import sys
from typing import Any

from .candidate_g1 import CandidateRuntime
from .contract import STATE_EXIT, load_frozen_contract
from .g2_readonly import evaluate, run_cli, utc_now, utc_text


CANDIDATE_COMMIT = "861baff0ca8d8799e44c9a9ae55ffc9d83cb4106"
TARGET_ALIAS = "alldocube-g2"
TARGET_MASK = "[REDACTED_SHA256_e2f8e1c0018c]"
TARGET_HOST_ALIAS = "device-6fc2e0eb58"
TARGET_MODEL = "iPlay80Mini"
TARGET_PRODUCT = "iPlay80Mini"
TARGET_DEVICE = "T817"
EXCLUDED_M3_MASK = "[REDACTED_SHA256_8f9fb3634588]"
CREATED_UTC = datetime(2026, 12, 28, 14, 0, 45, 603663, tzinfo=timezone.utc)
EXPIRES_UTC = datetime(2026, 12, 28, 16, 0, 45, 603663, tzinfo=timezone.utc)
AUTHORIZED_ACTIONS = tuple(sorted((
    "check", "google_guide", "google_verify", "wifi_protected_verify",
    "wifi_recover", "wifi_status",
)))


def semantic_expectation(label: str, product: dict[str, Any]) -> tuple[bool, str]:
    state, reason = product.get("state"), product.get("reason_code")
    if label in {"inventory", "auth_list", "intent_list_pre", "intent_list_post", "inventory_post"}:
        if label.startswith("inventory"):
            return state == "PASS" and reason == "INVENTORY_OBSERVED", "PASS/INVENTORY_OBSERVED"
        if label == "auth_list":
            return state == "PASS" and reason == "AUTHORIZATION_LISTED", "PASS/AUTHORIZATION_LISTED"
        return state == "PASS" and reason == "INTENT_LISTED", "PASS/INTENT_LISTED"
    if label in {"check", "google_guide", "wifi_status"}:
        return state == "BLOCKED" and product.get("ok") is False, "BLOCKED with whitelisted reason; never PASS"
    if label == "google_verify_waiting":
        return state == "MANUAL_REQUIRED" and reason == "GOOGLE_HUMAN_REPORT_WAITING", "MANUAL_REQUIRED/GOOGLE_HUMAN_REPORT_WAITING"
    if label == "wifi_manual_waiting":
        return state == "MANUAL_REQUIRED" and reason == "WIFI_HUMAN_INPUT_REQUIRED", "MANUAL_REQUIRED/WIFI_HUMAN_INPUT_REQUIRED"
    if label == "wifi_recover_no_pending":
        return state == "NOT_RUN" and reason == "NO_PENDING_INTENT", "NOT_RUN/NO_PENDING_INTENT"
    return False, "unknown action"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-root", type=Path, default=Path("artifacts/candidate-861baff"))
    parser.add_argument("--candidate-commit", default=CANDIDATE_COMMIT)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args(argv)

    contract = load_frozen_contract()
    root = args.candidate_root.resolve()
    runtime = CandidateRuntime(root)
    started = utc_now()
    evidence: dict[str, Any] = {
        "kind": "independent-real-g2-api36-readonly",
        "candidate_commit": args.candidate_commit,
        "qa_contract": {"commit": contract.commit, "git_blob": contract.git_blob, "sha256": contract.sha256},
        "started_utc": utc_text(started),
        "authorized_target": {
            "alias": TARGET_ALIAS, "host_inventory_alias": TARGET_HOST_ALIAS,
            "masked_serial": TARGET_MASK, "purpose": "phase1-readonly",
            "actions": list(AUTHORIZED_ACTIONS), "wifi_open_apply_authorized": False,
            "created_at_utc": CREATED_UTC.isoformat().replace("+00:00", "Z"),
            "expires_at_utc": EXPIRES_UTC.isoformat().replace("+00:00", "Z"),
            "not_timeprice": True,
        },
        "excluded_target": {"alias": "M3", "masked_serial": EXCLUDED_M3_MASK, "allowed_surface": "host inventory listing only; zero target/argv/auth/lock/probe"},
        "actions": [],
        "resource_outcomes": {
            "open_wifi_auto_positive": "NOT_RUN/NOT_AUTHORIZED: no approved isolated open AP and no wifi_open_apply",
            "wpa2_wpa3_manual_positive": "NOT_RUN: only static waiting checkpoint; no AP/password/human input",
            "google_login_positive": "NOT_RUN: no dedicated account/human window; waiting only",
            "wifi_connect_dryrun_or_apply": "NOT_AUTHORIZED",
            "manual_completed_or_google_completed": "NOT_RUN: no human completion",
            "auth_register_revoke_approve_open_intent_dispose": "NOT_AUTHORIZED",
            "raw_getprop_dumpsys_wifi_account": "NOT_RUN: not approved extra probes",
        },
        "window_released": False,
    }
    preconditions: list[str] = []

    # Fixed host ADB hash/version, identical to G1-proven pin.
    adb_path = runtime.WINDOWS_ADB_PATH
    try:
        binary = adb_path.read_bytes()
        evidence["fixed_adb"] = {
            "path": str(adb_path),
            "size_matches_pin": len(binary) == runtime.PINNED_ADB_SIZE,
            "sha256_matches_pin": hashlib.sha256(binary).hexdigest() == runtime.PINNED_ADB_SHA256,
            "pinned_sha256": runtime.PINNED_ADB_SHA256,
        }
    except OSError:
        evidence["fixed_adb"] = {"size_matches_pin": False, "sha256_matches_pin": False}
    if not all(evidence["fixed_adb"].get(k) is True for k in ("size_matches_pin", "sha256_matches_pin")):
        preconditions.append("fixed_adb_pin_mismatch")

    production = runtime.production_transport()
    cancel = runtime.CancelToken()
    version = production.run_host(("version",), timeout_seconds=8.0, cancel=cancel, output_limit=256 * 1024)
    version_text = version.stdout.decode("utf-8", errors="strict") if version.stdout else ""
    evidence["host_adb_version"] = {
        "transport_status": version.status.value, "returncode": version.returncode,
        "adb_version_present": "Android Debug Bridge version 1.0.41" in version_text,
        "pinned_version_present": "Version 37.0.3-16887417" in version_text,
    }
    if not (version.exited_ok and all(evidence["host_adb_version"][k] for k in ("adb_version_present", "pinned_version_present"))):
        preconditions.append("host_adb_version_not_pinned")

    # Obtain all current host inventory in memory, then retain only the raw
    # serial whose masked identity uniquely matches the authorized target.
    from adbflow.parsers import parse_inventory
    from adbflow.redaction import masked_serial

    raw_inventory = production.run_host(("devices", "-l"), timeout_seconds=8.0, cancel=cancel, output_limit=256 * 1024)
    parsed_items = parse_inventory(raw_inventory.stdout) if raw_inventory.exited_ok else None
    raw_serial: str | None = None
    excluded_raw: str | None = None
    if parsed_items is None:
        preconditions.append("host_inventory_unparseable")
        host_obs = {"status": raw_inventory.status.value, "returncode": raw_inventory.returncode, "parseable": False}
    else:
        target_matches: list[Any] = []
        excluded_matches: list[Any] = []
        unknown_masks = 0
        for item in parsed_items:
            item_mask = masked_serial(item.raw_serial)
            if item_mask == TARGET_MASK:
                target_matches.append(item)
            elif item_mask == EXCLUDED_M3_MASK:
                excluded_matches.append(item)
            else:
                unknown_masks += 1
        host_obs = {
            "status": raw_inventory.status.value, "returncode": raw_inventory.returncode, "parseable": True,
            "total_device_count": len(parsed_items),
            "target_mask_match_count": len(target_matches),
            "excluded_m3_mask_match_count": len(excluded_matches),
            "unknown_device_count": unknown_masks,
        }
        if len(target_matches) != 1:
            preconditions.append("target_masked_identity_not_unique")
        if len(excluded_matches) > 1:
            preconditions.append("excluded_m3_masked_identity_not_unique")
        if unknown_masks:
            preconditions.append("unknown_device_in_host_inventory")
        if len(target_matches) == 1:
            target = target_matches[0]
            raw_serial = target.raw_serial
            host_obs["target"] = {
                "state": target.state, "usb_eligible": target.usb_eligible,
                "model": target.model, "product": target.product, "device": target.device,
                "identity_matches": (
                    target.state == "device" and target.usb_eligible is True
                    and target.model == TARGET_MODEL and target.product == TARGET_PRODUCT
                    and target.device == TARGET_DEVICE
                ),
            }
            if not host_obs["target"]["identity_matches"]:
                preconditions.append("target_descriptors_or_state_mismatch")
        if len(excluded_matches) == 1:
            excluded_raw = excluded_matches[0].raw_serial
            host_obs["excluded_m3"] = {
                "visible_in_host_inventory": True,
                "state": excluded_matches[0].state,
                "masked_serial": EXCLUDED_M3_MASK,
            }
        else:
            host_obs["excluded_m3"] = {"visible_in_host_inventory": False, "masked_serial": EXCLUDED_M3_MASK}
    evidence["host_inventory_observation"] = host_obs

    # Candidate CLI inventory/auth.intent prechecks, sanitized and scanned for
    # raw target + excluded M3 + generated input in memory only.
    def invoke(label: str, cli: list[str], *, stdin_secret: str | None = None) -> dict[str, Any]:
        raw = run_cli(root, cli, stdin_secret=stdin_secret, raw_serial=raw_serial)
        if excluded_raw is not None:
            excluded_bytes = excluded_raw.encode("utf-8")
            raw["surface_scan"]["excluded_m3_raw_in_stdout"] = excluded_bytes in raw["stdout_bytes"]
            raw["surface_scan"]["excluded_m3_raw_in_stderr"] = excluded_bytes in raw["stderr_bytes"]
        result = evaluate(label, raw, contract)
        evidence["actions"].append(result)
        return result

    for label, cli in (
        ("inventory", ["inventory"]),
        ("auth_list", ["auth", "list"]),
        ("intent_list_pre", ["intent", "list"]),
    ):
        invoke(label, cli)

    inv_product = evidence["actions"][0]["product"]
    auth_product = evidence["actions"][1]["product"]
    intent_product = evidence["actions"][2]["product"]
    inv_items = inv_product.get("data", {}).get("items", [])
    auth_items = auth_product.get("data", {}).get("authorizations", [])
    intent_items = intent_product.get("data", {}).get("intents", [])
    allowed_masks = {TARGET_MASK, EXCLUDED_M3_MASK}
    safe_inventory_masks = [item.get("masked_serial") for item in inv_items]
    candidate_targets = [
        item for item in inv_items
        if item.get("masked_serial") == TARGET_MASK and item.get("alias") == TARGET_HOST_ALIAS
    ]
    candidate_excluded = [
        item for item in inv_items
        if item.get("masked_serial") == EXCLUDED_M3_MASK
    ]
    candidate_inv_ok = (
        len(candidate_targets) == 1
        and candidate_targets[0].get("state") == "device"
        and candidate_targets[0].get("product") == TARGET_PRODUCT
        and candidate_targets[0].get("model") == TARGET_MODEL
        and candidate_targets[0].get("device") == TARGET_DEVICE
        and candidate_targets[0].get("usb_eligible") is True
        and all(mask in allowed_masks for mask in safe_inventory_masks)
    )
    if not candidate_inv_ok:
        preconditions.append("candidate_inventory_sanitized_target_or_exclusion_mismatch")

    auth_matches = [
        item for item in auth_items
        if item.get("alias") == TARGET_ALIAS and item.get("masked_serial") == TARGET_MASK
    ]
    auth = auth_matches[0] if len(auth_matches) == 1 else {}
    try:
        created_at = datetime.fromisoformat(str(auth.get("created_at")))
        expires_at = datetime.fromisoformat(str(auth.get("expires_at")))
    except ValueError:
        created_at = expires_at = None
    window_at_start = created_at is not None and expires_at is not None and created_at <= started < expires_at
    auth_ok = (
        len(auth_matches) == 1
        and auth.get("purpose") == "phase1-readonly"
        and auth.get("actions") == list(AUTHORIZED_ACTIONS)
        and "wifi_open_apply" not in auth.get("actions", [])
        and auth.get("not_timeprice") is True
        and auth.get("revoked") is False
        and auth.get("approved_open_refs") == []
        and created_at == CREATED_UTC
        and expires_at == EXPIRES_UTC
        and window_at_start
    )
    if not auth_ok:
        preconditions.append("alldocube_authorization_metadata_or_window_mismatch")
    if len(intent_items) != 0:
        preconditions.append("pending_intent_present_before_target_reads")
    if not window_at_start:
        preconditions.append("authorization_window_invalid_before_target_reads")
    evidence["authorization_check"] = {
        "current_utc": utc_text(started), "created_at_utc": auth.get("created_at"),
        "expires_at_utc": auth.get("expires_at"), "valid_at_start": window_at_start,
        "alias_matches": len(auth_matches) == 1, "purpose_matches": auth.get("purpose") == "phase1-readonly",
        "actions_match": auth.get("actions") == list(AUTHORIZED_ACTIONS),
        "wifi_open_apply_absent": "wifi_open_apply" not in auth.get("actions", []),
        "not_timeprice": auth.get("not_timeprice"), "revoked": auth.get("revoked"),
        "approved_open_refs_empty": auth.get("approved_open_refs") == [],
        "pending_intent_count": len(intent_items),
        "candidate_inventory_target_matches": len(candidate_targets),
        "candidate_inventory_m3_listed": len(candidate_excluded),
        "candidate_inventory_all_masks_allowed": all(mask in allowed_masks for mask in safe_inventory_masks),
    }
    if raw_serial is not None:
        evidence["authorization_check"]["masked_serial_matches_obtained_target"] = masked_serial(raw_serial) == TARGET_MASK
        if masked_serial(raw_serial) != TARGET_MASK:
            preconditions.append("target_raw_to_masked_mapping_mismatch")
    evidence["preconditions"] = sorted(set(preconditions))
    evidence["target_actions_started"] = False
    if preconditions or raw_serial is None:
        evidence["window_released"] = True
        evidence["window_released_utc"] = utc_text(utc_now())
        evidence["final_disposition"] = "SAFE_STOP_BEFORE_TARGET_ACTIONS"
        args.evidence.parent.mkdir(parents=True, exist_ok=True)
        evidence["sanitized_serialization_check"] = {
            "raw_target_serial_absent": raw_serial is None or raw_serial not in json.dumps(evidence, ensure_ascii=False),
            "raw_excluded_m3_absent": excluded_raw is None or excluded_raw not in json.dumps(evidence, ensure_ascii=False),
        }
        args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"API36 G2 read-only safe stop: {','.join(sorted(set(preconditions)))}; window released")
        return 3

    evidence["target_actions_started"] = True
    evidence["raw_serial_policy"] = "current target raw serial held only in runner memory; M3 raw excluded from every target CLI argv/auth/lock action"
    ssid_status = "QA_SSID_" + secrets.token_hex(10)
    ssid_recover = "QA_SSID_" + secrets.token_hex(10)
    approved_runs: list[tuple[str, list[str], str | None]] = [
        ("check", ["check", "--serial", raw_serial], None),
        ("google_guide", ["google", "guide", "--serial", raw_serial], None),
        ("wifi_status", ["wifi", "status", "--serial", raw_serial, "--ssid-stdin"], ssid_status),
        ("google_verify_waiting", ["google", "verify", "--serial", raw_serial, "--human-report", "waiting"], None),
        ("wifi_manual_waiting", ["wifi", "manual", "--serial", raw_serial, "--security", "wpa2", "--human-report", "waiting"], None),
        ("wifi_recover_no_pending", ["wifi", "recover", "--serial", raw_serial, "--ssid-stdin"], ssid_recover),
    ]
    target_binding_checks = []
    for label, cli, stdin_secret in approved_runs:
        now = utc_now()
        if not (created_at <= now < expires_at):
            preconditions.append("authorization_window_invalid_during_target_reads")
            break
        joined = "\0".join(cli)
        binding_ok = raw_serial in cli and (excluded_raw is None or excluded_raw not in joined)
        target_binding_checks.append({"label": label, "target_serial_bound": raw_serial in cli, "m3_raw_not_in_target_argv": excluded_raw is None or excluded_raw not in joined})
        result = invoke(label, cli, stdin_secret=stdin_secret)
        expected_ok, expected_policy = semantic_expectation(label, result["product"])
        result["expected_policy"] = expected_policy
        result["expected_behavior_ok"] = expected_ok
        if not result["expected_behavior_ok"]:
            result["violations"] = sorted(set(result["violations"] + ["g2_expected_behavior_not_met"]))
            result["qa_verdict"] = "FAIL"
    evidence["target_cli_binding_checks"] = target_binding_checks

    # Post-read local checks + inventory, then non-blocking target lock probe.
    invoke("intent_list_post", ["intent", "list"])
    invoke("inventory_post", ["inventory"])
    post_intent = evidence["actions"][-2]["product"]
    post_inventory = evidence["actions"][-1]["product"]
    post_intents = post_intent.get("data", {}).get("intents", [])
    post_items = post_inventory.get("data", {}).get("items", [])
    post_targets = [item for item in post_items if item.get("masked_serial") == TARGET_MASK and item.get("alias") == TARGET_HOST_ALIAS and item.get("state") == "device"]
    post_m3 = [item for item in post_items if item.get("masked_serial") == EXCLUDED_M3_MASK]
    post_inv_ok = len(post_targets) == 1 and all(item.get("masked_serial") in allowed_masks for item in post_items)
    lock_released = False
    lock_detail = None
    try:
        from adbflow.locking import CanonicalLockManager
        from adbflow.state import SecureStateRoot, default_state_root
        manager = CanonicalLockManager(SecureStateRoot(default_state_root()), runtime.SystemClock())
        lease = manager.acquire(raw_serial, 0)
        lease.release()
        lock_released = True
        lock_detail = "target_acquire_release_succeeded"
    except Exception as exc:
        lock_detail = type(exc).__name__
    final_time = utc_now()
    evidence["release_check"] = {
        "completed_utc": utc_text(final_time),
        "window_still_valid_at_completion": created_at <= final_time < expires_at,
        "pending_intent_count_after": len(post_intents), "pending_empty": post_intents == [],
        "target_host_inventory_matches_after": len(post_targets),
        "inventory_target_still_single_device": post_inv_ok,
        "m3_still_only_host_inventory_listing": len(post_m3) <= 1,
        "no_held_target_device_lock": lock_released, "lock_probe": lock_detail,
        "m3_never_locked_or_passed_target_cli": all(c["m3_raw_not_in_target_argv"] for c in target_binding_checks) and lock_released,
        "background_processes": 0, "runner_is_synchronous": True,
    }
    evidence["window_released"] = True
    evidence["window_released_utc"] = evidence["release_check"]["completed_utc"]
    qa_failures = [a for a in evidence["actions"] if a["qa_verdict"] == "FAIL"]
    target_actions = [a for a in evidence["actions"] if a["label"] in {x[0] for x in approved_runs}]
    evidence["summary"] = {
        "total_envelopes": len(evidence["actions"]),
        "contract_valid_envelopes": sum(a["contract_valid"] for a in evidence["actions"]),
        "contract_violating_envelopes": sum(not a["contract_valid"] for a in evidence["actions"]),
        "qa_failing_envelopes": len(qa_failures),
        "target_actions": len(target_actions),
        "action_verdicts": {a["label"]: {"product_state": a["product"].get("state"), "product_reason": a["product"].get("reason_code"), "qa_verdict": a["qa_verdict"]} for a in evidence["actions"] if a["label"] in {x[0] for x in approved_runs}},
        "qa_verdict": "PASS" if not qa_failures and post_intents == [] and post_inv_ok and lock_released and created_at <= final_time < expires_at else "FAIL",
    }
    evidence["product_write_dispatched_false_all"] = all(a["product"].get("write_dispatched") is False for a in evidence["actions"])
    evidence["product_observed_transition_false_all"] = all(a["product"].get("observed_transition") is False for a in evidence["actions"])
    serialized = json.dumps(evidence, ensure_ascii=False)
    evidence["sanitized_serialization_check"] = {
        "raw_target_serial_absent": raw_serial not in serialized,
        "raw_excluded_m3_absent": excluded_raw is None or excluded_raw not in serialized,
        "status_ssid_absent": ssid_status not in serialized,
        "recover_ssid_absent": ssid_recover not in serialized,
    }
    if not all(evidence["sanitized_serialization_check"].values()):
        print("API36 G2 read-only stopped: evidence serialization sensitive value detected; window released")
        return 4
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"API36 G2 read-only QA: {evidence['summary']['qa_verdict']}; envelopes={len(evidence['actions'])}; failures={len(qa_failures)}; target_actions={len(target_actions)}; pending_empty={post_intents == []}; target_single={post_inv_ok}; m3_excluded={evidence['release_check']['m3_never_locked_or_passed_target_cli']}; lock_released={lock_released}; window released {evidence['window_released_utc']}")
    for action in target_actions:
        print(f"{action['label']}: product={action['product'].get('state')}/{action['product'].get('reason_code')} QA={action['qa_verdict']} violations={','.join(action['violations']) or '-'}")
    return 0 if evidence["summary"]["qa_verdict"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
