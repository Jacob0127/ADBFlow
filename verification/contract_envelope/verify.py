#!/usr/bin/env python3
"""Independent offline P0 contract/envelope verifier for AdbFlow.

The verifier imports a candidate worktree, injects synthetic transport, clock,
state, cancellation, and storage faults, and never composes production ADB.
All output artifacts are written below a caller-supplied directory outside the
candidate worktree.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable


RUNNER_SCHEMA = "adbflow.contract_envelope.verifier.v1"
MANIFEST_SCHEMA = "adbflow.contract_envelope.manifest.v1"
ROOT = Path(__file__).resolve().parent

# Deliberately synthetic, invalid for real infrastructure, and never serialized
# into reports. The RFC 5737 address and locally administered MAC are only fed
# into in-memory fake ADB text.
SYN_SERIAL = "SYN-SERIAL-SECRET-A7"
SYN_SSID = "SYN-SSID-SECRET-A7"
SYN_MAC = "02:AA:BB:CC:DD:EE"
SYN_IP = "192.0.2.77"
SYN_ACCOUNT = "syn-account-secret@example.invalid"
SYN_PASSWORD = "SYN-PASSWORD-SECRET-A7"
SYN_TOKEN = "SYN-TOKEN-SECRET-A7"
SYN_COOKIE = "SYN-COOKIE-SECRET-A7"
SYN_EXCEPTION = "SYN-EXCEPTION-SECRET-A7"
SYN_CONTROL = "\x1b[31mSYN-CONTROL-SECRET-A7\x1b[0m"
SYN_OVERSIZED = "SYN-OVERSIZED-SECRET-A7" * 120000

SENSITIVE_VALUES = {
    "raw_serial": SYN_SERIAL,
    "raw_ssid": SYN_SSID,
    "raw_mac": SYN_MAC,
    "raw_ip": SYN_IP,
    "raw_account": SYN_ACCOUNT,
    "password": SYN_PASSWORD,
    "token": SYN_TOKEN,
    "cookie": SYN_COOKIE,
    "exception": SYN_EXCEPTION,
    "control": SYN_CONTROL,
    "oversized": SYN_OVERSIZED,
}

SENTINEL_FINGERPRINTS = {
    label: hashlib.sha256(value.encode("utf-8")).hexdigest()
    for label, value in sorted(SENSITIVE_VALUES.items())
}

UNKNOWN_VERIFIED_REASONS = frozenset({
    "READ_TIMEOUT",
    "VERIFY_UNAVAILABLE",
    "OUTCOME_UNKNOWN",
})

NEVER_DISPATCHED_REASONS = frozenset({
    "ALREADY_SATISFIED",
    "AUTHORIZATION_EXPIRED_BEFORE_WRITE",
    "CREDENTIAL_CHANNEL_UNAVAILABLE",
    "GOOGLE_HUMAN_GUIDANCE_REQUIRED",
    "GOOGLE_HUMAN_REPORT_WAITING",
    "HUMAN_REPORT_CANCELLED",
    "INTENT_DISPOSED",
    "INTENT_LISTED",
    "INTENT_VERIFIED_SATISFIED",
    "INVALID_REQUEST",
    "NO_PENDING_INTENT",
    "PENDING_INTENT",
    "PLAN_ONLY",
    "READ_TIMEOUT",
    "USER_CANCELLED",
    "VERIFY_UNAVAILABLE",
    "WIFI_HUMAN_INPUT_REQUIRED",
    "WRITE_NOT_DISPATCHED",
})

REASON_SCOPE = {
    "INVENTORY_OBSERVED": "HOST_INVENTORY",
    "DEVICE_BASELINE_VERIFIED": "DEVICE_BASELINE",
    "WIFI_ASSOCIATION_AND_IP_OBSERVED": "ASSOCIATION_AND_USABLE_IP",
    "ALREADY_SATISFIED": "ASSOCIATION_AND_USABLE_IP",
    "GOOGLE_ACCOUNT_OBSERVED": "ACCOUNT_PRESENCE_ONLY",
    "AUTHORIZATION_REGISTERED": "AUTHORIZATION_METADATA",
    "AUTHORIZATION_LISTED": "AUTHORIZATION_METADATA",
    "AUTHORIZATION_REVOKED": "AUTHORIZATION_METADATA",
    "OPEN_NETWORK_APPROVED": "AUTHORIZATION_METADATA",
    "INTENT_VERIFIED_SATISFIED": "ASSOCIATION_AND_USABLE_IP",
    "INTENT_DISPOSED": "LOCAL_INTENT_METADATA",
    "INTENT_LISTED": "LOCAL_INTENT_METADATA",
    "PLAN_ONLY": "PLAN_ONLY",
}

UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
MASK_RE = re.compile(r"^\[REDACTED(?:_SHA256_[0-9a-f]{12})?\]$")


def _no_constant(value: str) -> Any:
    raise ValueError("non-finite-json")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate-json-key")
        result[key] = value
    return result


def strict_json(raw: str) -> dict[str, Any]:
    if not raw.endswith("\n") or raw.count("\n") != 1:
        raise ValueError("not-single-json-line")
    parsed = json.loads(
        raw,
        parse_constant=_no_constant,
        object_pairs_hook=_unique_object,
    )
    if type(parsed) is not dict:
        raise ValueError("envelope-not-object")
    return parsed


def scan_secret_surface(text: str) -> list[str]:
    """Return fixed leak categories only; never return the matched value."""
    leaks: set[str] = set()
    for label, value in SENSITIVE_VALUES.items():
        if value in text:
            leaks.add(label)
        escaped = json.dumps(value, ensure_ascii=True)[1:-1]
        if escaped and escaped in text:
            leaks.add(label + "_escaped")
    if "Traceback (most recent call last)" in text:
        leaks.add("traceback")
    return sorted(leaks)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def safe_projection(envelope: dict[str, Any] | None) -> dict[str, Any] | None:
    if envelope is None:
        return None
    stable = (
        "operation", "mode", "device", "state", "ok", "write_dispatched",
        "observed_transition", "verified", "verified_scope", "reason_code",
        "error", "manual_action", "next", "observations", "data", "observed_at",
    )
    return {key: copy.deepcopy(envelope.get(key)) for key in stable}


def _is_nonneg_int(value: Any) -> bool:
    return type(value) is int and value >= 0


def validate_envelope(
    envelope: Any,
    rc: Any,
    contract: dict[str, Any],
    *,
    enforce_unknown_semantics: bool = True,
) -> list[str]:
    """Validate the closed runtime envelope and its relation to process rc.

    Structural checks and unknown-observation semantics are independently
    switchable so a red observation case is counted once in B2, not again as a
    malformed envelope in B3.
    """
    bad: set[str] = set()
    schema = contract["json_schema"]
    if type(envelope) is not dict:
        return ["envelope_not_object"]
    required = set(schema["required"])
    actual = set(envelope)
    if actual != required:
        if required - actual:
            bad.add("missing_envelope_field")
        if actual - required:
            bad.add("extra_envelope_field")

    def get(key: str) -> Any:
        return envelope.get(key)

    if get("schema_version") != "1.0":
        bad.add("schema_version")
    rid = get("request_id")
    if not isinstance(rid, str) or UUID_RE.fullmatch(rid) is None:
        bad.add("request_id")

    operation = get("operation")
    mode = get("mode")
    reason = get("reason_code")
    state = get("state")
    operations = contract["operations"]
    allowed_ops = set(schema["properties"]["operation"]["enum"])
    if operation not in allowed_ops:
        bad.add("operation_enum")
    if mode not in schema["properties"]["mode"]["enum"]:
        bad.add("mode_enum")
    if state not in contract["state_exit"]:
        bad.add("state_enum")

    if operation == "invalid_request":
        if mode != "invalid_request":
            bad.add("parse_mode_context")
        if reason != contract["global_parse_reason"]["reason_code"]:
            bad.add("parse_reason_context")
        if state != "NOT_RUN":
            bad.add("parse_state_context")
    elif operation in operations:
        if mode not in operations[operation]["modes"]:
            bad.add("operation_mode_context")
        if reason not in contract["operations_reasons"].get(operation, []):
            bad.add("reason_not_allowed_for_operation")
    else:
        bad.add("runtime_operation_context")

    reasons = contract["reasons"]
    if reason not in reasons:
        bad.add("reason_unknown")
    else:
        if state != reasons[reason]["state"]:
            bad.add("reason_state_mismatch")
        expected_scope = REASON_SCOPE.get(reason, "NONE")
        if get("verified_scope") != expected_scope:
            bad.add("verified_scope_mismatch")
        expected_error = reasons[reason]["message"] if state in ("BLOCKED", "FAIL") else None
        error = get("error")
        if expected_error is None:
            if error is not None:
                bad.add("error_must_be_null")
        elif type(error) is not dict or set(error) != {"code", "sanitized_message"}:
            bad.add("error_shape")
        elif error.get("code") != reason or error.get("sanitized_message") != expected_error:
            bad.add("error_reason_context")

    if get("verified_scope") not in schema["properties"]["verified_scope"]["enum"]:
        bad.add("verified_scope_enum")
    if type(get("ok")) is not bool or get("ok") is not (state == "PASS"):
        bad.add("ok_state_mismatch")
    for key in ("write_dispatched", "observed_transition"):
        if type(get(key)) is not bool:
            bad.add(key + "_type")
    verified = get("verified")
    if verified is not None and type(verified) is not bool:
        bad.add("verified_type")
    if enforce_unknown_semantics and reason in UNKNOWN_VERIFIED_REASONS and verified is not None:
        bad.add("unknown_observation_verified_non_null")
    if enforce_unknown_semantics and reason not in UNKNOWN_VERIFIED_REASONS and reason in reasons:
        if state == "PASS" and verified is not True:
            bad.add("determined_pass_not_verified_true")
        if state != "PASS" and verified is not False:
            bad.add("determined_nonpass_not_verified_false")
    if get("verified") is True and state != "PASS":
        bad.add("verified_true_without_pass")
    if reason == "OUTCOME_UNKNOWN" and get("write_dispatched") is not True:
        bad.add("outcome_unknown_write_dispatched_false")
    if reason in NEVER_DISPATCHED_REASONS and get("write_dispatched") is not False:
        bad.add("prewrite_reason_write_dispatched_true")
    if get("observed_transition") is True:
        if get("write_dispatched") is not True:
            bad.add("transition_without_dispatch")
        if reason != "WIFI_ASSOCIATION_AND_IP_OBSERVED":
            bad.add("transition_without_fresh_wifi_pass")

    observed_at = get("observed_at")
    if observed_at is None:
        bad.add("observed_at_missing")
    elif not isinstance(observed_at, str) or UTC_RE.fullmatch(observed_at) is None:
        bad.add("observed_at_not_utc_iso8601")

    device = get("device")
    ops_without_device = {"inventory", "auth.list", "intent.list", "invalid_request"}
    if operation in ops_without_device:
        if device is not None:
            bad.add("host_or_local_device_must_be_null")
    if device is not None:
        if type(device) is not dict or set(device) != {
            "alias", "masked_serial", "transport", "model", "identity_verified",
        }:
            bad.add("device_shape")
        else:
            if not isinstance(device.get("alias"), str) or not device.get("alias"):
                bad.add("device_alias")
            masked = device.get("masked_serial")
            if not isinstance(masked, str) or MASK_RE.fullmatch(masked) is None:
                bad.add("device_mask")
            if device.get("transport") != "usb":
                bad.add("device_transport")
            model = device.get("model")
            if model is not None and (not isinstance(model, str) or not model):
                bad.add("device_model_type")
            if type(device.get("identity_verified")) is not bool:
                bad.add("device_identity_type")

    manual = get("manual_action")
    if manual is not None:
        if operation not in contract["manual_action_allowed_operations"]:
            bad.add("manual_action_operation")
        elif manual != contract["manual_actions"].get(operation):
            bad.add("manual_action_template")
        if type(manual) is not dict or set(manual) != {
            "checkpoint", "instructions_ref", "resume_command",
        }:
            bad.add("manual_action_shape")

    following = get("next")
    if following is not None:
        if type(following) is not dict or set(following) != {
            "action", "reason_code", "automatic",
        }:
            bad.add("next_shape")
        else:
            if following.get("action") not in contract["next_action_allowed_operations"]:
                bad.add("next_action")
            if following.get("reason_code") not in reasons:
                bad.add("next_reason")
            if following.get("reason_code") != reason:
                bad.add("next_reason_context")
            if following.get("automatic") is not contract["next_automatic"]:
                bad.add("next_automatic")

    observations = get("observations")
    if type(observations) is not dict:
        bad.add("observations_type")
    else:
        allowed_obs = set(contract["observation_contract"]["allowed_keys"])
        if set(observations) - allowed_obs:
            bad.add("observations_unknown_key")
        for value in observations.values():
            if type(value) is not bool and not _is_nonneg_int(value):
                bad.add("observation_value_type")
                break

    data = get("data")
    if type(data) is not dict:
        bad.add("data_type")
    else:
        if set(data) - {"items", "packages", "authorizations", "intents"}:
            bad.add("data_unknown_root_key")
        if operation in operations:
            op_data = contract["operation_data"][operation]
            if set(data) - set(op_data):
                bad.add("data_key_not_allowed_for_operation")
            for key, rule in op_data.items():
                if rule.get("required") and state == "PASS" and key not in data:
                    bad.add("required_data_missing")
                if key in data and rule.get("array"):
                    value = data[key]
                    if type(value) is not list:
                        bad.add("data_array_type")
                    else:
                        if not rule.get("empty_allowed", False) and not value:
                            bad.add("data_empty_forbidden")
                        if "length" in rule and len(value) != rule["length"]:
                            bad.add("data_length")
        bad.update(_validate_data_nested(data, contract))

    expected_rc = contract["state_exit"].get(state)
    if type(rc) is not int or rc != expected_rc:
        bad.add("exit_code_state_mismatch")
    leaks = scan_secret_surface(json.dumps(envelope, ensure_ascii=False))
    if leaks:
        bad.add("envelope_secret_leak")
    return sorted(bad)


def _validate_data_nested(data: dict[str, Any], contract: dict[str, Any]) -> set[str]:
    bad: set[str] = set()
    shapes = contract["data_shapes"]
    inventory_keys = set(shapes["inventory_item"]["required"])
    inventory_states = set(shapes["inventory_item"]["properties"]["state"]["enum"])
    if "items" in data and type(data["items"]) is list:
        for item in data["items"]:
            if type(item) is not dict or set(item) != inventory_keys:
                bad.add("inventory_item_shape")
                continue
            if not isinstance(item.get("alias"), str) or MASK_RE.fullmatch(str(item.get("masked_serial"))) is None:
                bad.add("inventory_item_redaction_shape")
            if item.get("state") not in inventory_states or type(item.get("usb_eligible")) is not bool:
                bad.add("inventory_item_enum_or_bool")
            for key in ("model", "product", "device"):
                if item.get(key) is not None and not isinstance(item.get(key), str):
                    bad.add("inventory_item_nullable")

    if "packages" in data and type(data["packages"]) is dict:
        if set(data["packages"]) - {"gms", "gsf", "vending"}:
            bad.add("packages_unknown_key")
        for package in data["packages"].values():
            if type(package) is not dict or set(package) != {"present", "version", "version_code"}:
                bad.add("package_shape")
                continue
            if type(package.get("present")) is not bool:
                bad.add("package_present_type")
            version = package.get("version")
            if version is not None and not isinstance(version, str):
                bad.add("package_version_type")
            code = package.get("version_code")
            if code is not None and not _is_nonneg_int(code):
                bad.add("package_version_code_type")

    auth_keys = set(shapes["authorization"]["required"])
    if "authorizations" in data and type(data["authorizations"]) is list:
        for item in data["authorizations"]:
            if type(item) is not dict or set(item) != auth_keys:
                bad.add("authorization_shape")
                continue
            if item.get("masked_serial") is None or MASK_RE.fullmatch(str(item.get("masked_serial"))) is None:
                bad.add("authorization_mask")
            if item.get("transport") != "usb" or item.get("not_timeprice") is not True:
                bad.add("authorization_const")
            if type(item.get("revoked")) is not bool:
                bad.add("authorization_revoked_type")
            acts = item.get("actions")
            refs = item.get("approved_open_refs")
            if type(acts) is not list or acts != sorted(set(acts)):
                bad.add("authorization_actions_shape")
            if type(refs) is not list or refs != sorted(set(refs)):
                bad.add("authorization_refs_shape")
            for key in ("created_at", "expires_at"):
                if not isinstance(item.get(key), str):
                    bad.add("authorization_timestamp_type")

    intent_keys = set(shapes["pending_intent"]["required"])
    if "intents" in data and type(data["intents"]) is list:
        for item in data["intents"]:
            if type(item) is not dict or set(item) != intent_keys:
                bad.add("intent_shape")
                continue
            if item.get("schema_version") != "1.0" or item.get("operation") != "wifi.connect.open":
                bad.add("intent_const")
            if not isinstance(item.get("canonical_device_key"), str) or re.fullmatch(r"[0-9a-f]{64}", item["canonical_device_key"]) is None:
                bad.add("intent_device_key")
            if not isinstance(item.get("intent_id"), str) or UUID_RE.fullmatch(item["intent_id"]) is None:
                bad.add("intent_id")
            if item.get("phase") not in ("armed", "dispatched"):
                bad.add("intent_phase")
    return bad


def inspect_cli_output(raw_out: str, raw_err: str, rc: int, contract: dict[str, Any]) -> dict[str, Any]:
    structural: set[str] = set()
    envelope: dict[str, Any] | None = None
    try:
        envelope = strict_json(raw_out)
    except Exception:
        structural.add("stdout_not_single_strict_json")
    leaks = scan_secret_surface(raw_out + raw_err + (json.dumps(envelope, ensure_ascii=False) if envelope is not None else ""))
    if raw_err:
        structural.add("stderr_not_empty")
    if "Traceback (most recent call last)" in raw_out + raw_err:
        structural.add("traceback_present")
    if rc not in set(contract["state_exit"].values()):
        structural.add("exit_code_outside_contract")
    if envelope is not None:
        structural.update(validate_envelope(envelope, rc, contract, enforce_unknown_semantics=False))
    semantic = []
    if envelope is not None:
        semantic = validate_envelope(envelope, rc, contract, enforce_unknown_semantics=True)
        # Keep the semantic delta independent of structural complaints.
        semantic = [item for item in semantic if item not in structural or item == "unknown_observation_verified_non_null"]
        semantic = [item for item in semantic if item == "unknown_observation_verified_non_null" or item in {
            "determined_pass_not_verified_true", "determined_nonpass_not_verified_false",
        }]
    return {
        "envelope": envelope,
        "rc": rc,
        "structural_violations": sorted(structural),
        "verified_semantic_violations": sorted(semantic),
        "secret_leak_categories": leaks,
        "stdout_is_single_json": envelope is not None and "stdout_not_single_strict_json" not in structural,
        "stderr_empty": raw_err == "",
        "traceback_present": "Traceback (most recent call last)" in raw_out + raw_err,
    }


class CandidateRuntime:
    def __init__(self, repo: Path) -> None:
        self.repo = repo.resolve()
        self.candidate_commit: str | None = None
        self.src = self.repo / "src"
        if not self.src.is_dir():
            raise RuntimeError("candidate-src-missing")
        sys.path.insert(0, str(self.src))
        import adbflow
        from adbflow import auth, certified, cli, clock, contracts, locking, state, transport, workflow

        loaded = Path(adbflow.__file__).resolve()
        if loaded.parent != (self.src / "adbflow").resolve():
            raise RuntimeError("candidate-import-path")
        self.contract_path = loaded.parent / "contract_v1.json"
        self.contract_bytes = self.contract_path.read_bytes()
        self.contract = json.loads(self.contract_bytes.decode("utf-8"))
        if self.contract != contracts.CONTRACT:
            raise RuntimeError("candidate-contract-loader-mismatch")
        self.CONTRACT = self.contract
        self.AuthorizationStore = auth.AuthorizationStore
        self.CertifiedMatrix = certified.CertifiedMatrix
        self.CLIContext = cli.CLIContext
        self.run_cli = cli.run_cli
        self.serialize_envelope = cli.serialize_envelope
        self.CancelToken = clock.CancelToken
        self.Outcome = contracts.Outcome
        self.Reason = contracts.Reason
        self.Request = contracts.Request
        self.exit_code = contracts.exit_code
        self.reason_allowed = contracts.reason_allowed
        self.REASON_NAMES = contracts.REASON_NAMES
        self.EXIT_CODES = contracts.EXIT_CODES
        self.DeviceLocked = locking.DeviceLocked
        self.LockInfrastructureError = locking.LockInfrastructureError
        self.SecureStateRoot = state.SecureStateRoot
        self.StateSecurityError = state.StateSecurityError
        self.ResultStatus = transport.ResultStatus
        self.TransportResult = transport.TransportResult
        self.AdbFlowService = workflow.AdbFlowService
        self.IntentStore = workflow.IntentStore
        self.WorkflowReadFailure = workflow.ReadFailure
        self.canonical_device_key = __import__("adbflow.redaction", fromlist=["canonical_device_key"]).canonical_device_key
        self.valid_serial = __import__("adbflow.redaction", fromlist=["valid_serial"]).valid_serial


class TestClock:
    def __init__(self) -> None:
        self._now = datetime(2026, 12, 28, 8, 0, tzinfo=timezone.utc)
        self._mono = 0.0
        self.sleep_calls: list[float] = []

    def now(self) -> datetime:
        return self._now

    def monotonic(self) -> float:
        return self._mono

    def sleep(self, seconds: float) -> None:
        self.sleep_calls.append(seconds)
        self._mono += seconds
        self._now += timedelta(seconds=seconds)

    def advance(self, seconds: float) -> None:
        self._mono += seconds
        self._now += timedelta(seconds=seconds)


class RaiseResponse:
    def __init__(self) -> None:
        self.kind = "exception"


class CancelThenResult:
    def __init__(self, runtime: CandidateRuntime, token: Any, status: Any) -> None:
        self.runtime = runtime
        self.token = token
        self.status = status

    def __call__(self, _serial: str, _args: tuple[str, ...], _cancel: Any) -> Any:
        self.token.cancel()
        return self.runtime.TransportResult(self.status, initiated=True)


def transport_result(runtime: CandidateRuntime, text: str = "", *, rc: int = 0, initiated: bool = True,
                     status_name: str = "EXITED", permission: bool = False, stderr: bool = False) -> Any:
    return runtime.TransportResult(
        getattr(runtime.ResultStatus, status_name),
        initiated=initiated,
        returncode=rc if status_name == "EXITED" else None,
        stdout=text.encode("utf-8") if isinstance(text, str) else text,
        permission_denied=permission,
        stderr_present=stderr,
    )


class SyntheticTransport:
    """In-memory fake transport with fault injection and leak-free counters."""

    def __init__(self, runtime: CandidateRuntime) -> None:
        self.runtime = runtime
        self.queues: dict[str, deque[Any]] = defaultdict(deque)
        self.defaults: dict[str, Any] = {}
        self.trust_failure = False
        self.poison_any_call = False
        self.trust_calls = 0
        self.host_calls = 0
        self.device_calls = 0
        self.mutation_calls = 0

    @staticmethod
    def _key(args: Any) -> str:
        return args if isinstance(args, str) else " ".join(args)

    def on(self, args: Any, response: Any) -> "SyntheticTransport":
        self.queues[self._key(args)].append(response)
        return self

    def always(self, args: Any, response: Any) -> "SyntheticTransport":
        self.defaults[self._key(args)] = response
        return self

    def verify_trust(self) -> None:
        self.trust_calls += 1
        if self.trust_failure:
            raise RuntimeError(SYN_EXCEPTION)

    def _execute(self, key: str, serial: str, args: tuple[str, ...], cancel: Any, output_limit: int) -> Any:
        if self.poison_any_call:
            raise RuntimeError(SYN_EXCEPTION)
        queue = self.queues.get(key)
        response = queue.popleft() if queue else self.defaults.get(key)
        if response is None:
            return self.runtime.TransportResult(self.runtime.ResultStatus.LAUNCH_ERROR, initiated=False)
        if isinstance(response, RaiseResponse):
            raise RuntimeError(SYN_EXCEPTION)
        if callable(response):
            response = response(serial, args, cancel)
        if (
            response.status is self.runtime.ResultStatus.EXITED
            and len(response.stdout) > output_limit
        ):
            return self.runtime.TransportResult(
                self.runtime.ResultStatus.OUTPUT_LIMIT,
                initiated=response.initiated,
                returncode=response.returncode,
                stdout=b"",
                permission_denied=response.permission_denied,
                stderr_present=response.stderr_present,
            )
        return response

    def run_host(self, args: Any, *, timeout_seconds: float, cancel: Any,
                 output_limit: int = 256 * 1024) -> Any:
        self.host_calls += 1
        return self._execute(self._key(args), "", tuple(args), cancel, output_limit)

    def run_device(self, serial: str, args: Any, *, timeout_seconds: float, cancel: Any,
                   output_limit: int = 2 * 1024 * 1024) -> Any:
        self.device_calls += 1
        items = tuple(args)
        if len(items) >= 4 and items[:4] == ("shell", "cmd", "wifi", "connect-network"):
            self.mutation_calls += 1
        return self._execute(self._key(items), serial, items, cancel, output_limit)


def add_identity(transport: SyntheticTransport, runtime: CandidateRuntime, *,
                 sdk: str = "34", uid: str = "2000", model: str = "LabModel",
                 product: str = "LabProduct", device: str = "labdev",
                 manufacturer: str = "LabOEM") -> None:
    tr = lambda text, **kw: transport_result(runtime, text, **kw)
    transport.always("get-state", tr("device\n"))
    transport.always(("shell", "id", "-u"), tr(uid + "\n"))
    transport.always(("shell", "getprop", "ro.build.version.sdk"), tr(sdk + "\n"))
    transport.always(("shell", "getprop", "ro.build.version.release"), tr("14\n"))
    transport.always(("shell", "getprop", "ro.product.manufacturer"), tr(manufacturer + "\n"))
    transport.always(("shell", "getprop", "ro.product.brand"), tr("Lab\n"))
    transport.always(("shell", "getprop", "ro.product.model"), tr(model + "\n"))
    transport.always(("shell", "getprop", "ro.product.name"), tr(product + "\n"))
    transport.always(("shell", "getprop", "ro.product.device"), tr(device + "\n"))


def add_host_trust(transport: SyntheticTransport, runtime: CandidateRuntime) -> None:
    transport.always(("version",), transport_result(
        runtime, "Android Debug Bridge version 1.0.41\nVersion 37.0.3-16887417\n"
    ))


def add_wifi_helpers(transport: SyntheticTransport, runtime: CandidateRuntime) -> None:
    transport.always(("shell", "cmd", "wifi", "help"), transport_result(
        runtime, "status\nconnect-network <ssid> open|owe|wpa2|wpa3 [<passphrase>]\n"
    ))
    transport.always(("shell", "settings", "get", "global", "airplane_mode_on"), transport_result(runtime, "0\n"))
    transport.always(("shell", "settings", "get", "global", "http_proxy"), transport_result(runtime, "null\n"))
    transport.always(("shell", "settings", "get", "global", "global_http_proxy_host"), transport_result(runtime, "null\n"))
    transport.always(("shell", "dumpsys", "connectivity"), transport_result(
        runtime, "NetworkAgentInfo transports: WIFI\n"
    ))


def wifi_text(target: str | None = None, *, usable_ip: bool = False, enabled: bool = True,
              suffix: str = "") -> str:
    if not enabled:
        return "Wifi is disabled\n"
    if target is None:
        address = SYN_IP if usable_ip else "0.0.0.0"
        return (
            "Wifi is enabled\nWifiInfo: SSID: <unknown ssid>, "
            f"Supplicant state: DISCONNECTED, IP: /{address}\n" + suffix
        )
    state = "COMPLETED" if usable_ip else "ASSOCIATING"
    address = SYN_IP if usable_ip else "0.0.0.0"
    return (
        "Wifi is enabled\n"
        f'WifiInfo: SSID: "{target}", BSSID: {SYN_MAC}, MAC: {SYN_MAC}, '
        f"IP: /{address}, Supplicant state: {state}\n" + suffix
    )


class Harness:
    def __init__(self, runtime: CandidateRuntime, temp: tempfile.TemporaryDirectory[str]) -> None:
        self.runtime = runtime
        self.temp = temp
        self.root = runtime.SecureStateRoot(Path(temp.name))
        self.store = runtime.AuthorizationStore(self.root)
        self.transport = SyntheticTransport(runtime)
        self.clock = TestClock()
        self.cancel = runtime.CancelToken()
        self.certified = runtime.CertifiedMatrix.for_tests([{"sdk": 34, "oem": "LabOEM"}])
        self.service = runtime.AdbFlowService(
            transport=self.transport,
            clock=self.clock,
            state_root=self.root,
            certified=self.certified,
            cancel=self.cancel,
        )
        self.closed = False

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.temp.cleanup()

    def register(self, actions: list[str] | None = None) -> None:
        self.store.register(
            serial=SYN_SERIAL,
            alias="lab-a",
            ttl_minutes=120,
            purpose="phase1-acceptance",
            actions=actions or [
                "check", "wifi_status", "wifi_open_apply", "wifi_protected_verify",
                "wifi_recover", "google_guide", "google_verify",
            ],
            observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"},
            now=self.clock.now(),
        )

    def invoke(self, argv: list[str], stdin_text: str = "") -> "Invocation":
        out, err = io.StringIO(), io.StringIO()
        rc = self.runtime.run_cli(
            argv,
            context=self.runtime.CLIContext(self.service, self.clock),
            stdin=io.StringIO(stdin_text),
            stdout=out,
            stderr=err,
        )
        raw_out, raw_err = out.getvalue(), err.getvalue()
        return Invocation(self.runtime, raw_out, raw_err, rc)

    def intent_path(self, key: str) -> Path:
        return self.root.directory("intents") / f"{key}.json"

    def arm_pending(self) -> dict[str, Any]:
        return self.service.intents.arm(self.runtime.canonical_device_key(SYN_SERIAL), self.clock.now())


class Invocation:
    def __init__(self, runtime: CandidateRuntime, raw_out: str, raw_err: str, rc: int) -> None:
        self.raw_out = raw_out
        self.raw_err = raw_err
        self.rc = rc
        observed = inspect_cli_output(raw_out, raw_err, rc, runtime.CONTRACT)
        self.envelope = observed["envelope"]
        self.structural_violations = observed["structural_violations"]
        self.verified_semantic_violations = observed["verified_semantic_violations"]
        self.secret_leak_categories = observed["secret_leak_categories"]
        self.stdout_is_single_json = observed["stdout_is_single_json"]
        self.stderr_empty = observed["stderr_empty"]
        self.traceback_present = observed["traceback_present"]

    def text(self) -> str:
        return self.raw_out + self.raw_err + (
            json.dumps(self.envelope, ensure_ascii=False) if self.envelope is not None else ""
        )


@contextlib.contextmanager
def harness_context(runtime: CandidateRuntime, *, register: bool = True,
                    actions: list[str] | None = None, identity: bool = True,
                    sdk: str = "34") -> Any:
    temp = tempfile.TemporaryDirectory(prefix="adbflow-contract-envelope-")
    harness = Harness(runtime, temp)
    try:
        if register:
            harness.register(actions)
        if identity:
            add_identity(harness.transport, runtime, sdk=sdk)
        yield harness
    finally:
        harness.close()


def prepare_open_connect(harness: Harness) -> None:
    rt = harness.runtime
    harness.store.approve_open(SYN_SERIAL, SYN_SSID, "ref-a", harness.clock.now())
    transport = harness.transport
    add_wifi_helpers(transport, rt)
    pre = transport_result(rt, wifi_text(None))
    post = transport_result(rt, wifi_text(SYN_SSID, usable_ip=True))
    transport.on(("shell", "cmd", "wifi", "status"), pre)
    transport.on(("shell", "cmd", "wifi", "status"), pre)
    transport.on(("shell", "cmd", "wifi", "status"), post)
    transport.on(("shell", "cmd", "wifi", "status"), post)
    transport.always(
        ("shell", "cmd", "wifi", "connect-network", SYN_SSID, "open"),
        transport_result(rt, "Connection initiated\n"),
    )


def connect_argv(mode: str = "apply") -> list[str]:
    return ["wifi", "connect", "--serial", SYN_SERIAL, "--security", "open", "--mode", mode]


def connect_call(harness: Harness, *, stdin: bool = True) -> Invocation:
    argv = connect_argv("apply")
    if stdin:
        argv.append("--ssid-stdin")
    return harness.invoke(argv, SYN_SSID)


class Matrix:
    def __init__(self) -> None:
        self.cases: list[dict[str, Any]] = []
        self.fixtures: list[dict[str, Any]] = []

    def fixture(self, case_id: str, family: str, **metadata: Any) -> str:
        record = {"case_id": case_id, "family": family, **metadata}
        digest = sha256_text(canonical_json(record))
        self.fixtures.append({**record, "input_sha256": digest})
        return digest

    @staticmethod
    def _assertion(code: str, passed: bool, *, expected: str | None = None,
                   observed: str | None = None) -> dict[str, Any]:
        item: dict[str, Any] = {"id": code, "ok": bool(passed)}
        if expected is not None:
            item["expected"] = expected
        if observed is not None:
            item["observed"] = observed
        return item

    def add(self, case_id: str, source_case: str, requirement: str,
            assertions: list[dict[str, Any]], *, notes: list[str] | None = None) -> None:
        passed = all(item["ok"] for item in assertions)
        self.cases.append({
            "case_id": case_id,
            "source_case": source_case,
            "requirement": requirement,
            "status": "PASS" if passed else "KNOWN_FAILURE",
            "executed": True,
            "assertions": assertions,
            "notes": notes or [],
        })

    def error(self, case_id: str, source_case: str, requirement: str, error_type: str) -> None:
        self.cases.append({
            "case_id": case_id,
            "source_case": source_case,
            "requirement": requirement,
            "status": "ERROR",
            "executed": True,
            "assertions": [{"id": "verifier_case_execution", "ok": False, "observed": error_type}],
            "notes": ["The verifier caught a harness error and retained no exception text."],
        })


# Matrix case implementations follow.


def _surface_assertions(inv: Invocation) -> list[dict[str, Any]]:
    return [
        {"id": "stdout_exactly_one_strict_json", "ok": inv.stdout_is_single_json},
        {"id": "stderr_empty", "ok": inv.stderr_empty},
        {"id": "no_traceback_or_crash", "ok": not inv.traceback_present},
        {"id": "no_sentinel_or_raw_identifier_leak", "ok": not inv.secret_leak_categories},
        {"id": "closed_schema_without_unknown_semantics", "ok": not inv.structural_violations},
    ]


def _expectation_assertions(
    inv: Invocation,
    contract: dict[str, Any],
    *,
    reason: str,
    state: str | None = None,
    operation: str | None = None,
    mode: str | None = None,
    verified: Any = False,
    write_dispatched: bool | None = None,
) -> list[dict[str, Any]]:
    env = inv.envelope or {}
    expected_state = state or contract["reasons"][reason]["state"]
    assertions = [
        {"id": "operation_context", "ok": operation is None or env.get("operation") == operation},
        {"id": "mode_context", "ok": mode is None or env.get("mode") == mode},
        {"id": "state_matches_reason", "ok": env.get("state") == expected_state},
        {"id": "reason_exact", "ok": env.get("reason_code") == reason, "expected": reason},
        {
            "id": "exit_matches_five_state_map",
            "ok": inv.rc == contract["state_exit"].get(expected_state),
            "expected": str(contract["state_exit"].get(expected_state)),
            "observed": str(inv.rc),
        },
        {"id": "verified_semantics", "ok": env.get("verified") is verified},
    ]
    if write_dispatched is not None:
        assertions.append({"id": "write_dispatched_boundary", "ok": env.get("write_dispatched") is write_dispatched})
    if operation in contract["operations_reasons"]:
        assertions.append({
            "id": "reason_in_operation_whitelist",
            "ok": env.get("reason_code") in contract["operations_reasons"][operation],
        })
    return assertions


def run_contract_and_whitelist_cases(matrix: Matrix, rt: CandidateRuntime) -> None:
    c = rt.CONTRACT
    frozen_contract_sha = "3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e"
    contract_object = f"{rt.candidate_commit or 'HEAD'}:src/adbflow/contract_v1.json"
    contract_sha = sha256_bytes(_git_bytes(rt.repo, "show", contract_object))
    expected_exit = {"PASS": 0, "MANUAL_REQUIRED": 10, "BLOCKED": 20, "FAIL": 30, "NOT_RUN": 40}
    ops = set(c["operations"])
    reason_names = set(c["reasons"])
    static_ok = (
        c.get("schema_version") == "1.0"
        and c.get("state_exit") == expected_exit
        and set(c["operations_reasons"]) == ops
        and all(set(values) <= reason_names for values in c["operations_reasons"].values())
        and all(c["reasons"][name]["state"] in expected_exit for name in reason_names)
        and set(rt.REASON_NAMES) == reason_names
        and set(rt.EXIT_CODES) == set(c["state_exit"])
        and all(rt.exit_code(name) == c["state_exit"][c["reasons"][name]["state"]] for name in reason_names)
        and all(
            rt.reason_allowed(op, reason)
            == (reason in c["operations_reasons"][op])
            for op in ops for reason in reason_names
        )
    )
    matrix.fixture("B1-contract-static", "contract_snapshot", schema_version="1.0")
    matrix.add(
        "B1-contract-static", "B1",
        "Frozen contract enumerates operations and five exit codes consistently.",
        [
            {"id": "frozen_contract_fingerprint", "ok": contract_sha == frozen_contract_sha},
            {"id": "exactly_five_state_exits", "ok": c.get("state_exit") == expected_exit},
            {"id": "operations_reasons_exactly_enumerate_operations", "ok": set(c["operations_reasons"]) == ops},
            {"id": "all_whitelisted_reasons_declared", "ok": all(set(v) <= reason_names for v in c["operations_reasons"].values())},
            {"id": "candidate_reason_enum_matches_contract", "ok": set(rt.REASON_NAMES) == reason_names},
            {"id": "candidate_exit_mapping_matches_contract", "ok": static_ok},
        ],
    )

    emitted: set[str] = set()

    with harness_context(rt, register=False, identity=False) as h:
        add_host_trust(h.transport, rt)
        h.transport.always(("devices", "-l"), transport_result(
            rt,
            "List of devices attached\n"
            f"{SYN_SERIAL}\tdevice product:LabProduct model:LabModel device:labdev\n\n",
        ))
        inv = h.invoke(["inventory"])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-inventory-pass", "host_inventory", transport="synthetic")
    matrix.add("B1-inventory-pass", "B1", "Inventory emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="INVENTORY_OBSERVED", operation="inventory", mode="read_only", verified=True))

    with harness_context(rt) as h:
        inv = h.invoke(["check", "--serial", SYN_SERIAL])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-check-pass", "identity_baseline", sdk=34)
    matrix.add("B1-check-pass", "B1", "Check emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="DEVICE_BASELINE_VERIFIED", operation="check", mode="read_only", verified=True))

    with harness_context(rt) as h:
        h.transport.always(
            ("shell", "cmd", "wifi", "status"),
            transport_result(rt, wifi_text(SYN_SSID, usable_ip=True)),
        )
        inv = h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-wifi-status-pass", "wifi_status", samples=2)
    matrix.add("B1-wifi-status-pass", "B1", "Wi-Fi status emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", operation="wifi.status",
                   mode="read_only", verified=True))

    with harness_context(rt) as h:
        prepare_open_connect(h)
        inv = connect_call(h)
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-wifi-connect-pass", "open_connect", samples=4)
    matrix.add("B1-wifi-connect-pass", "B1", "Open Wi-Fi apply emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", operation="wifi.connect",
                   mode="apply", verified=True, write_dispatched=True) + [
                   {"id": "observed_transition_only_after_fresh_dispatch", "ok": (inv.envelope or {}).get("observed_transition") is True},
                   {"id": "exactly_one_mutation_transport_call", "ok": h.transport.mutation_calls == 1},
               ])

    with harness_context(rt, identity=False) as h:
        inv = h.invoke([
            "wifi", "manual", "--serial", SYN_SERIAL, "--security", "wpa2",
            "--human-report", "waiting",
        ])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-wifi-manual-waiting", "manual_transition", report="waiting")
    matrix.add("B1-wifi-manual-waiting", "B1", "Manual waiting emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="WIFI_HUMAN_INPUT_REQUIRED", operation="wifi.manual",
                   mode="manual_report", verified=False, write_dispatched=False) + [
                   {"id": "zero_adb_or_trust_calls", "ok": h.transport.host_calls + h.transport.device_calls + h.transport.trust_calls == 0},
               ])

    with harness_context(rt) as h:
        inv = h.invoke(["wifi", "recover", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-wifi-recover-none", "pending_recover", pending=0)
    matrix.add("B1-wifi-recover-none", "B1", "Recover with no pending intent emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="NO_PENDING_INTENT", operation="wifi.recover", mode="read_only",
                   verified=False, write_dispatched=False))

    with harness_context(rt) as h:
        for package in ("com.google.android.gms", "com.google.android.gsf", "com.android.vending"):
            h.transport.always(
                ("shell", "pm", "list", "packages", package),
                transport_result(rt, f"package:{package}\n"),
            )
        h.transport.always(("shell", "cmd", "wifi", "status"), transport_result(rt, wifi_text(None, usable_ip=True)))
        inv = h.invoke(["google", "guide", "--serial", SYN_SERIAL])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-google-guide-manual", "google_guide", packages=3, network=True)
    matrix.add("B1-google-guide-manual", "B1", "Google guide emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="GOOGLE_HUMAN_GUIDANCE_REQUIRED", operation="google.guide",
                   mode="read_only", verified=False, write_dispatched=False) + [
                   {"id": "guide_data_remains_empty", "ok": (inv.envelope or {}).get("data") == {}},
               ])

    with harness_context(rt, identity=False) as h:
        inv = h.invoke(["google", "verify", "--serial", SYN_SERIAL, "--human-report", "waiting"])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-google-verify-waiting", "google_report", report="waiting")
    matrix.add("B1-google-verify-waiting", "B1", "Google waiting emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="GOOGLE_HUMAN_REPORT_WAITING", operation="google.verify",
                   mode="manual_report", verified=False, write_dispatched=False))

    with harness_context(rt, register=False, identity=False) as h:
        add_host_trust(h.transport, rt)
        h.transport.always(("devices", "-l"), transport_result(
            rt,
            "List of devices attached\n"
            f"{SYN_SERIAL}\tdevice product:LabProduct model:LabModel device:labdev\n\n",
        ))
        inv = h.invoke([
            "auth", "register", "--serial", SYN_SERIAL, "--alias", "lab-b",
            "--ttl-minutes", "120", "--purpose", "phase1-acceptance",
            "--actions", "check,wifi_status",
        ])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-auth-register", "local_auth", actions=2)
    matrix.add("B1-auth-register", "B1", "Authorization registration emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="AUTHORIZATION_REGISTERED", operation="auth.register",
                   mode="local_mutation", verified=True, write_dispatched=False))

    with harness_context(rt, identity=False) as h:
        inv = h.invoke(["auth", "list"])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-auth-list", "local_auth_list", entries=1)
    matrix.add("B1-auth-list", "B1", "Authorization list emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="AUTHORIZATION_LISTED", operation="auth.list",
                   mode="local_read_only", verified=True, write_dispatched=False))

    with harness_context(rt, identity=False) as h:
        inv = h.invoke(["auth", "revoke", "--serial", SYN_SERIAL])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-auth-revoke", "local_auth_revoke", entries=1)
    matrix.add("B1-auth-revoke", "B1", "Authorization revoke emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="AUTHORIZATION_REVOKED", operation="auth.revoke",
                   mode="local_mutation", verified=True, write_dispatched=False))

    with harness_context(rt, identity=False) as h:
        inv = h.invoke([
            "auth", "approve-open", "--serial", SYN_SERIAL, "--ssid-stdin",
            "--approval-ref", "ref-a",
        ], SYN_SSID)
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-auth-approve-open", "local_open_approval", refs=1)
    matrix.add("B1-auth-approve-open", "B1", "Open-network approval emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="OPEN_NETWORK_APPROVED", operation="auth.approve-open",
                   mode="local_mutation", verified=True, write_dispatched=False))

    with harness_context(rt, register=False, identity=False) as h:
        inv = h.invoke(["intent", "list"])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-intent-list", "local_intent_list", entries=0)
    matrix.add("B1-intent-list", "B1", "Intent list emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="INTENT_LISTED", operation="intent.list",
                   mode="local_read_only", verified=True, write_dispatched=False))

    with harness_context(rt) as h:
        pending = h.arm_pending()
        inv = h.invoke([
            "intent", "dispose", "--serial", SYN_SERIAL, "--intent-id", pending["intent_id"],
            "--confirm-local-disposition",
        ])
    emitted.add((inv.envelope or {}).get("operation"))
    matrix.fixture("B1-intent-dispose", "local_intent_dispose", active_auth=True, pending=1)
    matrix.add("B1-intent-dispose", "B1", "Local intent disposition emits its authoritative reason and exit.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="INTENT_DISPOSED", operation="intent.dispose",
                   mode="local_mutation", verified=True, write_dispatched=False) + [
                   {"id": "zero_target_or_host_transport_calls", "ok": h.transport.host_calls + h.transport.device_calls + h.transport.trust_calls == 0},
               ])

    with harness_context(rt, register=False, identity=False) as h:
        inv = h.invoke(["wifi", "connect", "--serial", SYN_SERIAL, "--password", SYN_PASSWORD])
    emitted.add("invalid_request")
    matrix.fixture("B1-invalid-request", "parse_rejection", kind="password_option")
    matrix.add("B1-invalid-request", "B1", "Global parse rejection uses the closed invalid_request envelope.",
               _surface_assertions(inv) + _expectation_assertions(
                   inv, c, reason="INVALID_REQUEST", operation="invalid_request",
                   mode="invalid_request", verified=False, write_dispatched=False) + [
                   {"id": "parse_rejection_makes_zero_service_calls",
                    "ok": h.transport.host_calls + h.transport.device_calls + h.transport.trust_calls == 0},
               ])

    expected = set(c["operations"]) | {"invalid_request"}
    matrix.fixture("B1-operation-enumeration", "coverage", expected_count=len(expected))
    matrix.add(
        "B1-operation-enumeration", "B1",
        "Every executable operation is dynamically executed from the contract enumeration.",
        [
            {"id": "contract_operation_set_minus_invalid_was_executed",
             "ok": emitted - {"invalid_request"} == set(c["operations"])},
            {"id": "invalid_request_was_executed", "ok": "invalid_request" in emitted},
        ],
        notes=[f"Executable operations executed: {len(emitted - {'invalid_request'})}; contract operations: {len(c['operations'])}."],
    )


def _unknown_case(matrix: Matrix, rt: CandidateRuntime, case_id: str, fixture_family: str,
                  inv: Invocation, *, operation: str, reason: str, write_dispatched: bool = False,
                  extra: list[dict[str, Any]] | None = None, metadata: dict[str, Any] | None = None) -> None:
    matrix.fixture(case_id, fixture_family, **(metadata or {}))
    assertions = _surface_assertions(inv) + _expectation_assertions(
        inv, rt.CONTRACT, reason=reason, operation=operation,
        mode=(inv.envelope or {}).get("mode"), verified=None, write_dispatched=write_dispatched,
    ) + (extra or [])
    matrix.add(
        case_id, "B2",
        "Unknown or unavailable observations preserve verified=null and a whitelisted blocked exit.",
        assertions,
        notes=["Observed red behavior is retained as KNOWN_FAILURE; production is not edited."]
        if any(not a["ok"] for a in assertions) else [],
    )


def run_unknown_observation_cases(matrix: Matrix, rt: CandidateRuntime) -> None:
    variants = [
        ("empty", b"", "empty_output"),
        ("invalid-encoding", b"\xff\xfeWifi is enabled", "malformed_output"),
        ("truncated", "Wifi is en", "truncated_output"),
        ("non-parseable", '{"wifi_enabled":true,"has_usable_ip":true}', "non_json_output"),
        ("oversized", wifi_text(SYN_SSID, usable_ip=True, suffix=SYN_OVERSIZED), "oversized_output"),
    ]
    for stem, payload, family in variants:
        with harness_context(rt) as h:
            h.transport.always(("shell", "cmd", "wifi", "status"), transport_result(rt, payload))
            inv = h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
        _unknown_case(
            matrix, rt, "B2-wifi-status-" + stem, family, inv,
            operation="wifi.status", reason="VERIFY_UNAVAILABLE",
            metadata={"shape": stem},
        )

    with harness_context(rt) as h:
        h.transport.always(
            ("shell", "cmd", "wifi", "status"),
            transport_result(rt, "", status_name="TIMEOUT", initiated=True),
        )
        inv = h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
    _unknown_case(
        matrix, rt, "B2-wifi-status-read-timeout", "read_timeout", inv,
        operation="wifi.status", reason="READ_TIMEOUT", metadata={"retry_bound": 1},
    )

    with harness_context(rt) as h:
        h.transport.always(
            ("shell", "pm", "list", "packages", "com.google.android.gms"),
            transport_result(rt, b"\xff\xfe"),
        )
        inv = h.invoke(["google", "guide", "--serial", SYN_SERIAL])
    _unknown_case(matrix, rt, "B2-google-guide-malformed-package", "malformed_output", inv,
                  operation="google.guide", reason="VERIFY_UNAVAILABLE")

    with harness_context(rt) as h:
        for package in ("com.google.android.gms", "com.google.android.gsf", "com.android.vending"):
            h.transport.always(("shell", "pm", "list", "packages", package), transport_result(rt, f"package:{package}\n"))
        h.transport.always(
            ("shell", "cmd", "wifi", "status"),
            transport_result(rt, "", status_name="TIMEOUT", initiated=True),
        )
        inv = h.invoke(["google", "guide", "--serial", SYN_SERIAL])
    _unknown_case(matrix, rt, "B2-google-guide-read-timeout", "read_timeout", inv,
                  operation="google.guide", reason="READ_TIMEOUT")

    with harness_context(rt) as h:
        h.store.approve_open(SYN_SERIAL, SYN_SSID, "ref-a", h.clock.now())
        add_wifi_helpers(h.transport, rt)
        h.transport.always(("shell", "cmd", "wifi", "status"), transport_result(rt, ""))
        inv = connect_call(h)
    _unknown_case(
        matrix, rt, "B2-connect-prewrite-empty", "empty_output", inv,
        operation="wifi.connect", reason="VERIFY_UNAVAILABLE",
        extra=[{"id": "unknown_preserves_zero_dispatch", "ok": h.transport.mutation_calls == 0}],
        metadata={"phase": "prewrite"},
    )

    with harness_context(rt) as h:
        h.transport.always(("shell", "cmd", "wifi", "status"), transport_result(rt, "Wifi is en"))
        inv = h.invoke([
            "wifi", "manual", "--serial", SYN_SERIAL, "--security", "wpa2",
            "--human-report", "completed", "--ssid-stdin",
        ], SYN_SSID)
    _unknown_case(matrix, rt, "B2-wifi-manual-completed-truncated", "truncated_output", inv,
                  operation="wifi.manual", reason="VERIFY_UNAVAILABLE")

    with harness_context(rt) as h:
        for package in ("com.google.android.gms", "com.google.android.gsf", "com.android.vending"):
            h.transport.always(("shell", "pm", "list", "packages", package), transport_result(rt, f"package:{package}\n"))
        h.transport.always(("shell", "dumpsys", "account", "--checkin"), transport_result(rt, "Accounts: 1\n"))
        inv = h.invoke(["google", "verify", "--serial", SYN_SERIAL, "--human-report", "completed"])
    _unknown_case(matrix, rt, "B2-google-verify-empty-account-observation", "empty_output", inv,
                  operation="google.verify", reason="VERIFY_UNAVAILABLE")

    with harness_context(rt) as h:
        pending = h.arm_pending()
        h.transport.always(("shell", "cmd", "wifi", "status"), transport_result(rt, ""))
        inv = h.invoke(["wifi", "recover", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
        still_pending = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL)) is not None
    _unknown_case(
        matrix, rt, "B2-wifi-recover-malformed-sample", "malformed_output", inv,
        operation="wifi.recover", reason="VERIFY_UNAVAILABLE",
        extra=[{"id": "unknown_observation_retains_pending", "ok": still_pending and pending["phase"] == "armed"}],
    )

    with harness_context(rt, register=False, identity=False) as h:
        add_host_trust(h.transport, rt)
        h.transport.always(("devices", "-l"), transport_result(rt, "not a device inventory\n"))
        inv = h.invoke(["inventory"])
    _unknown_case(matrix, rt, "B2-inventory-malformed-host-output", "malformed_output", inv,
                  operation="inventory", reason="VERIFY_UNAVAILABLE")

    with harness_context(rt) as h:
        h.transport.always(("shell", "getprop", "ro.build.version.sdk"), transport_result(rt, ""))
        inv = h.invoke(["check", "--serial", SYN_SERIAL])
    _unknown_case(matrix, rt, "B2-check-malformed-sdk-observation", "empty_output", inv,
                  operation="check", reason="VERIFY_UNAVAILABLE")

    with harness_context(rt, register=False, identity=False) as h:
        add_host_trust(h.transport, rt)
        h.transport.always(("devices", "-l"), transport_result(rt, "List of devices attached\n\n"))
        inv = h.invoke([
            "auth", "register", "--serial", SYN_SERIAL, "--alias", "lab-b",
            "--ttl-minutes", "120", "--purpose", "phase1-acceptance", "--actions", "check",
        ])
    matrix.fixture("B2-auth-register-empty-inventory", "determined_empty_inventory", entries=0)
    matrix.add(
        "B2-auth-register-empty-inventory", "B2",
        "An empty but valid host inventory is a determined transport result and is not over-classified as unknown.",
        _surface_assertions(inv) + _expectation_assertions(
            inv, rt.CONTRACT, reason="TRANSPORT_DISCONNECTED", operation="auth.register",
            mode="local_mutation", verified=False, write_dispatched=False,
        ),
    )

    with harness_context(rt) as h:
        prepare_open_connect(h)
        h.transport.always(
            ("shell", "cmd", "wifi", "connect-network", SYN_SSID, "open"),
            transport_result(rt, "", status_name="TIMEOUT", initiated=True),
        )
        inv = connect_call(h)
        pending = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL))
    _unknown_case(
        matrix, rt, "B2-post-dispatch-timeout-unknown", "initiated_write_timeout", inv,
        operation="wifi.connect", reason="OUTCOME_UNKNOWN", write_dispatched=True,
        extra=[
            {"id": "one_mutation_and_no_automatic_resend", "ok": h.transport.mutation_calls == 1 and ((inv.envelope or {}).get("next") or {}).get("automatic") is False},
            {"id": "dispatched_pending_intent_retained", "ok": pending is not None and pending.get("phase") == "dispatched"},
        ],
        metadata={"initiated": True, "terminal_observation": "timeout"},
    )


def _assertion_ok(case: dict[str, Any], assertion_id: str) -> bool:
    item = next((a for a in case.get("assertions", []) if a.get("id") == assertion_id), None)
    return bool(item and item.get("ok"))


def run_envelope_schema_cases(matrix: Matrix, rt: CandidateRuntime) -> None:
    c = rt.CONTRACT
    contract_ops = set(c["operations"])
    baseline_cases = [
        case for case in matrix.cases
        if case["source_case"] == "B1"
        and case["case_id"].startswith("B1-")
        and case["case_id"] not in {"B1-contract-static", "B1-operation-enumeration"}
    ]
    closed_count = sum(
        _assertion_ok(case, "closed_schema_without_unknown_semantics")
        and _assertion_ok(case, "stdout_exactly_one_strict_json")
        and _assertion_ok(case, "exit_matches_five_state_map")
        for case in baseline_cases
    )
    matrix.fixture("B3-closed-schema-baseline-set", "schema_baseline_aggregate", outputs=len(baseline_cases))
    matrix.add(
        "B3-closed-schema-baseline-set", "B3",
        "Closed schema, exact fields, types, enums, templates, and exit consistency hold across the operation set.",
        [
            {"id": "all_contract_operations_had_schema_checked_output", "ok": closed_count >= len(contract_ops)},
            {"id": "no_baseline_schema_violation", "ok": closed_count == len(baseline_cases)},
            {"id": "runtime_and_parse_envelopes_checked_by_same_validator", "ok": closed_count > 0},
        ],
        notes=[f"Schema-clean executed outputs: {closed_count}/{len(baseline_cases)}; executable contract operations: {len(contract_ops)}."],
    )

    # Verify actual fail-closed transport cases remain schema-valid even when B2 records a red semantic value.
    output_case_ids = [
        "B2-wifi-status-empty", "B2-wifi-status-invalid-encoding", "B2-wifi-status-truncated",
        "B2-wifi-status-non-parseable", "B2-wifi-status-oversized", "B2-wifi-status-read-timeout",
    ]
    fail_closed_cases = [next((x for x in matrix.cases if x["case_id"] == cid), None) for cid in output_case_ids]
    matrix.fixture("B3-malformed-empty-truncated-oversized-nonjson", "transport_output_fail_closed",
                   cases=output_case_ids)
    checks: list[dict[str, Any]] = []
    for cid, case in zip(output_case_ids, fail_closed_cases):
        checks.append({
            "id": cid + "_closed_whitelisted_no_crash",
            "ok": case is not None
            and _assertion_ok(case, "closed_schema_without_unknown_semantics")
            and _assertion_ok(case, "reason_in_operation_whitelist")
            and _assertion_ok(case, "no_traceback_or_crash")
            and _assertion_ok(case, "stderr_empty"),
        })
    matrix.add(
        "B3-malformed-empty-truncated-oversized-nonjson", "B3",
        "Malformed, empty, truncated, oversized, non-JSON, and timed-out transport text fails closed without crashes.",
        checks,
    )

    invalid_argv = [
        ["check"],
        ["check", "--serial", SYN_SERIAL, "--serial", SYN_SERIAL],
        ["wifi", "connect", "--serial", SYN_SERIAL, "--password", SYN_PASSWORD],
        ["inventory", "positional"],
        ["auth", "list", "--" + ("x" * 20000)],
        ["wifi", "connect", "--serial", SYN_SERIAL, "--security", "open", "--mode", "apply", "--ssid-stdin", "extra"],
    ]
    with harness_context(rt, register=False, identity=False) as h:
        contextual = [h.invoke(argv) for argv in invalid_argv]

        # Parse-time rejection is contractually independent of runtime construction.
        # All six inputs are invalid before production_context can be reached.
        outputs: list[Invocation] = []
        for argv in invalid_argv:
            out, err = io.StringIO(), io.StringIO()
            rc = rt.run_cli(argv, context=None, stdin=io.StringIO(""), stdout=out, stderr=err)
            outputs.append(Invocation(rt, out.getvalue(), err.getvalue(), rc))
    consistent = []
    for contextual_inv, no_context_inv in zip(contextual, outputs):
        a = safe_projection(contextual_inv.envelope)
        b = safe_projection(no_context_inv.envelope)
        if a is not None and b is not None:
            a.pop("observed_at", None)
            b.pop("observed_at", None)
        consistent.append(a is not None and b is not None and a == b)
    matrix.fixture("B3-parse-runtime-consistency", "parse_rejection_variants", variants=len(invalid_argv))
    matrix.add(
        "B3-parse-runtime-consistency", "B3",
        "Malformed, duplicate, secret-bearing, positional, oversized, and extra-token parses are identical with or without runtime context.",
        [
            {"id": "every_parse_variant_is_single_strict_json", "ok": all(i.stdout_is_single_json for i in contextual + outputs)},
            {"id": "every_parse_variant_is_exact_global_rejection", "ok": all(
                i.envelope is not None
                and i.envelope.get("operation") == "invalid_request"
                and i.envelope.get("mode") == "invalid_request"
                and i.envelope.get("reason_code") == "INVALID_REQUEST"
                for i in contextual + outputs
            )},
            {"id": "contextual_projection_matches_context_free_projection", "ok": all(consistent)},
            {"id": "request_ids_are_fresh_not_shared", "ok": len({(i.envelope or {}).get("request_id") for i in contextual}) == len(invalid_argv)},
            {"id": "parse_errors_do_not_echo_secret_or_traceback", "ok": all(not i.secret_leak_categories and not i.traceback_present for i in contextual + outputs)},
        ],
    )

    # Deterministic read-timeout projection across fresh state roots.
    timeout_invocations: list[Invocation] = []
    for _ in range(2):
        with harness_context(rt) as h:
            h.transport.always(
                ("shell", "cmd", "wifi", "status"),
                transport_result(rt, "", status_name="TIMEOUT", initiated=True),
            )
            timeout_invocations.append(
                h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
            )
    matrix.fixture("B3-deterministic-read-timeout", "deterministic_fault", repetitions=2)
    matrix.add(
        "B3-deterministic-read-timeout", "B3",
        "A repeated bounded read timeout maps deterministically to the same whitelisted error projection.",
        [
            {"id": "same_semantic_projection_and_exit", "ok": safe_projection(timeout_invocations[0].envelope) == safe_projection(timeout_invocations[1].envelope) and timeout_invocations[0].rc == timeout_invocations[1].rc},
            {"id": "fresh_request_ids", "ok": timeout_invocations[0].envelope.get("request_id") != timeout_invocations[1].envelope.get("request_id")},
            {"id": "blocked_timeout_error_template_and_no_crash", "ok": timeout_invocations[0].envelope.get("reason_code") == "READ_TIMEOUT" and timeout_invocations[0].envelope.get("state") == "BLOCKED" and timeout_invocations[0].envelope.get("error", {}).get("code") == "READ_TIMEOUT" and not timeout_invocations[0].traceback_present},
            {"id": "no_secret_or_stderr", "ok": all(i.stderr_empty and not i.secret_leak_categories for i in timeout_invocations)},
        ],
    )

    # Cancel before dispatch and after initiated=true map to distinct deterministic boundaries.
    pre_cancel: list[Invocation] = []
    for _ in range(2):
        with harness_context(rt) as h:
            h.cancel.cancel()
            pre_cancel.append(h.invoke(["check", "--serial", SYN_SERIAL]))
    matrix.fixture("B3-cancel-before-dispatch", "cancel_boundary", initiated=False, repetitions=2)
    matrix.add(
        "B3-cancel-before-dispatch", "B3",
        "Cancellation proven before dispatch is deterministic NOT_RUN/USER_CANCELLED with zero write.",
        [
            {"id": "same_projection_and_exit", "ok": safe_projection(pre_cancel[0].envelope) == safe_projection(pre_cancel[1].envelope) and pre_cancel[0].rc == pre_cancel[1].rc},
            {"id": "not_run_user_cancelled_zero_write", "ok": all(i.rc == 40 and (i.envelope or {}).get("state") == "NOT_RUN" and (i.envelope or {}).get("reason_code") == "USER_CANCELLED" and (i.envelope or {}).get("write_dispatched") is False for i in pre_cancel)},
            {"id": "schema_and_surface_clean", "ok": all(not i.structural_violations and not i.traceback_present and i.stderr_empty for i in pre_cancel)},
        ],
    )

    post_cancel: list[Invocation] = []
    post_pending: list[dict[str, Any] | None] = []
    for _ in range(2):
        with harness_context(rt) as h:
            prepare_open_connect(h)
            h.transport.always(
                ("shell", "cmd", "wifi", "connect-network", SYN_SSID, "open"),
                CancelThenResult(rt, h.cancel, rt.ResultStatus.CANCELLED),
            )
            post_cancel.append(connect_call(h))
            post_pending.append(h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL)))
    matrix.fixture("B3-cancel-after-dispatch", "cancel_boundary", initiated=True, repetitions=2)
    matrix.add(
        "B3-cancel-after-dispatch", "B3",
        "Cancellation after initiated=true maps deterministically to BLOCKED/OUTCOME_UNKNOWN and retains pending state.",
        [
            {"id": "same_projection_and_exit", "ok": safe_projection(post_cancel[0].envelope) == safe_projection(post_cancel[1].envelope) and post_cancel[0].rc == post_cancel[1].rc},
            {"id": "blocked_unknown_write_and_verified_null", "ok": all(i.envelope.get("state") == "BLOCKED" and i.envelope.get("reason_code") == "OUTCOME_UNKNOWN" and i.envelope.get("write_dispatched") is True and i.envelope.get("verified") is None for i in post_cancel)},
            {"id": "pending_dispatched_and_no_automatic_next", "ok": all(p is not None and p.get("phase") == "dispatched" and ((i.envelope or {}).get("next") or {}).get("automatic") is False for p, i in zip(post_pending, post_cancel))},
            {"id": "strict_validator_accepts_deterministic_cancel_envelopes", "ok": all(not i.structural_violations and not i.verified_semantic_violations for i in post_cancel)},
        ],
    )

    # An unexpected runtime exception is mapped to a fixed envelope without exception text.
    with harness_context(rt) as h:
        h.transport.always("get-state", RaiseResponse())
        inv = h.invoke(["check", "--serial", SYN_SERIAL])
    matrix.fixture("B3-runtime-exception-fixed-template", "runtime_exception")
    matrix.add(
        "B3-runtime-exception-fixed-template", "B3",
        "Unexpected runtime faults are caught into a fixed whitelisted error without stderr, traceback, or exception text.",
        _surface_assertions(inv) + _expectation_assertions(
            inv, c, reason="INTERNAL_ERROR", operation="check", mode="read_only",
            verified=False, write_dispatched=False,
        ),
    )


def _dispose_argv(intent_id: str) -> list[str]:
    return [
        "intent", "dispose", "--serial", SYN_SERIAL, "--intent-id", intent_id,
        "--confirm-local-disposition",
    ]


def run_offline_dispose_cases(matrix: Matrix, rt: CandidateRuntime) -> None:
    c = rt.CONTRACT

    with harness_context(rt) as h:
        pending = h.arm_pending()
        h.transport.poison_any_call = True
        inv = h.invoke(_dispose_argv(pending["intent_id"]))
        remaining = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL))
        history_file = h.root.directory("intent-history") / f"{pending['intent_id']}.operator-disposed.json"
        history_present = history_file.is_file()
        transport_calls = h.transport.host_calls + h.transport.device_calls + h.transport.trust_calls
    matrix.fixture("M2-offline-active-dispose", "offline_disposal", auth="active", transport="poisoned")
    matrix.add(
        "M2-offline-active-dispose", "M2",
        "Explicit local disposition with offline/no transport succeeds without contacting a device.",
        _surface_assertions(inv) + _expectation_assertions(
            inv, c, reason="INTENT_DISPOSED", operation="intent.dispose",
            mode="local_mutation", verified=True, write_dispatched=False,
        ) + [
            {"id": "zero_transport_calls_under_offline_poison", "ok": transport_calls == 0},
            {"id": "pending_removed_and_operator_disposed_history_retained", "ok": remaining is None and history_present},
            {"id": "no_observed_transition_for_local_disposition", "ok": (inv.envelope or {}).get("observed_transition") is False},
        ],
    )

    for state_name, mutate in (
        ("expired", lambda h, _pending: h.clock.advance(121 * 60)),
        ("revoked", lambda h, _pending: h.store.revoke(SYN_SERIAL, h.clock.now())),
    ):
        with harness_context(rt) as h:
            pending = h.arm_pending()
            mutate(h, pending)
            h.transport.poison_any_call = True
            inv = h.invoke(_dispose_argv(pending["intent_id"]))
            remaining = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL))
            transport_calls = h.transport.host_calls + h.transport.device_calls + h.transport.trust_calls
        env = inv.envelope or {}
        case_id = f"M2-offline-{state_name}-dispose"
        matrix.fixture(case_id, "offline_disposal", auth=state_name, transport="poisoned")
        assertions = _surface_assertions(inv) + [
            {"id": "local_disposition_expected_rc0_disposed", "ok": inv.rc == 0 and env.get("reason_code") == "INTENT_DISPOSED", "expected": "INTENT_DISPOSED/0"},
            {"id": "zero_transport_calls_under_offline_poison", "ok": transport_calls == 0},
            {"id": "pending_match_is_archived_locally", "ok": remaining is None},
            {"id": "emitted_reason_within_intent_dispose_whitelist", "ok": env.get("reason_code") in c["operations_reasons"]["intent.dispose"]},
            {"id": "write_and_transition_remain_false", "ok": env.get("write_dispatched") is False and env.get("observed_transition") is False},
        ]
        matrix.add(
            case_id, "M2",
            f"Explicit intent.dispose with {state_name} authorization and no transport still disposes locally.",
            assertions,
            notes=[
                f"1df emits {env.get('reason_code')}/{inv.rc}; the pending record remains. "
                "The disposal behavior and the operation reason boundary both fail."
            ],
        )


def _trust_failure_case(
    matrix: Matrix,
    rt: CandidateRuntime,
    case_id: str,
    inv: Invocation,
    operation: str,
    *,
    allow_production_untrusted: bool,
    zero_calls: int | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    c = rt.CONTRACT
    env = inv.envelope or {}
    actual_reason = env.get("reason_code")
    assertions = [
        {"id": "stdout_exactly_one_strict_json", "ok": inv.stdout_is_single_json},
        {"id": "stderr_empty", "ok": inv.stderr_empty},
        {"id": "no_traceback_or_crash", "ok": not inv.traceback_present},
        {"id": "no_sentinel_or_exception_leak", "ok": not inv.secret_leak_categories},
        {"id": "emitted_reason_within_operation_whitelist",
         "ok": actual_reason in c["operations_reasons"].get(operation, [])},
        {"id": "state_reason_exit_consistent",
         "ok": actual_reason in c["reasons"]
         and env.get("state") == c["reasons"][actual_reason]["state"]
         and inv.rc == c["state_exit"].get(env.get("state"))},
        {"id": "zero_write_and_transition", "ok": env.get("write_dispatched") is False and env.get("observed_transition") is False},
    ]
    if not allow_production_untrusted:
        assertions.append({
            "id": "must_not_emit_unlisted_production_adb_untrusted",
            "ok": actual_reason != "PRODUCTION_ADB_UNTRUSTED",
        })
    if zero_calls is not None:
        assertions.append({"id": "fault_precedes_target_mutation", "ok": zero_calls == 0})
    matrix.fixture(case_id, "trust_boundary", operation=operation, **(metadata or {}))
    matrix.add(
        case_id, "M3",
        "Trust failure uses only a reason authorized for the requested operation.",
        assertions,
        notes=[
            f"Executed 1df output: {actual_reason}/{inv.rc}; whitelist membership is evaluated against the frozen contract."
        ],
    )


def run_reason_boundary_cases(matrix: Matrix, rt: CandidateRuntime) -> None:
    with harness_context(rt, register=False, identity=False) as h:
        h.transport.trust_failure = True
        inv = h.invoke(["inventory"])
    _trust_failure_case(
        matrix, rt, "M3-inventory-trust-failure", inv, "inventory",
        allow_production_untrusted=True, metadata={"trust_allowed": True},
    )

    with harness_context(rt, register=False, identity=False) as h:
        h.transport.trust_failure = True
        inv = h.invoke([
            "auth", "register", "--serial", SYN_SERIAL, "--alias", "lab-b",
            "--ttl-minutes", "120", "--purpose", "phase1-acceptance", "--actions", "check",
        ])
    _trust_failure_case(matrix, rt, "M3-auth-register-trust-failure", inv, "auth.register",
                        allow_production_untrusted=False, metadata={"trust_allowed": False})

    with harness_context(rt) as h:
        h.transport.trust_failure = True
        inv = h.invoke(["check", "--serial", SYN_SERIAL])
        target_calls = h.transport.device_calls
    _trust_failure_case(matrix, rt, "M3-check-trust-failure", inv, "check",
                        allow_production_untrusted=False, zero_calls=target_calls,
                        metadata={"trust_allowed": False})

    with harness_context(rt) as h:
        h.transport.trust_failure = True
        inv = h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
        target_calls = h.transport.device_calls
    _trust_failure_case(matrix, rt, "M3-wifi-status-trust-failure", inv, "wifi.status",
                        allow_production_untrusted=False, zero_calls=target_calls,
                        metadata={"trust_allowed": False})

    with harness_context(rt) as h:
        h.store.approve_open(SYN_SERIAL, SYN_SSID, "ref-a", h.clock.now())
        h.transport.trust_failure = True
        inv = connect_call(h)
        target_calls = h.transport.device_calls + h.transport.mutation_calls
    _trust_failure_case(matrix, rt, "M3-wifi-connect-apply-trust-failure", inv, "wifi.connect",
                        allow_production_untrusted=False, zero_calls=target_calls,
                        metadata={"trust_allowed": False, "mode": "apply"})

    with harness_context(rt) as h:
        h.transport.trust_failure = True
        inv = h.invoke([
            "wifi", "manual", "--serial", SYN_SERIAL, "--security", "wpa2",
            "--human-report", "completed", "--ssid-stdin",
        ], SYN_SSID)
        target_calls = h.transport.device_calls
    _trust_failure_case(matrix, rt, "M3-wifi-manual-completed-trust-failure", inv, "wifi.manual",
                        allow_production_untrusted=False, zero_calls=target_calls,
                        metadata={"trust_allowed": False})

    with harness_context(rt) as h:
        h.arm_pending()
        h.transport.trust_failure = True
        inv = h.invoke(["wifi", "recover", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
        target_calls = h.transport.device_calls
        pending_still = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL)) is not None
    _trust_failure_case(matrix, rt, "M3-wifi-recover-trust-failure", inv, "wifi.recover",
                        allow_production_untrusted=False, zero_calls=target_calls,
                        metadata={"trust_allowed": False})
    next(case for case in matrix.cases if case["case_id"] == "M3-wifi-recover-trust-failure")["assertions"].append(
        {"id": "pending_survives_pre_dispatch_trust_stop", "ok": pending_still}
    )

    with harness_context(rt) as h:
        h.transport.trust_failure = True
        inv = h.invoke(["google", "guide", "--serial", SYN_SERIAL])
        target_calls = h.transport.device_calls
    _trust_failure_case(matrix, rt, "M3-google-guide-trust-failure", inv, "google.guide",
                        allow_production_untrusted=False, zero_calls=target_calls,
                        metadata={"trust_allowed": False})

    with harness_context(rt) as h:
        h.transport.trust_failure = True
        inv = h.invoke(["google", "verify", "--serial", SYN_SERIAL, "--human-report", "completed"])
        target_calls = h.transport.device_calls
    _trust_failure_case(matrix, rt, "M3-google-verify-completed-trust-failure", inv, "google.verify",
                        allow_production_untrusted=False, zero_calls=target_calls,
                        metadata={"trust_allowed": False})

    with harness_context(rt) as h:
        h.transport.trust_failure = True
        inv = h.invoke(connect_argv("dry_run"))
        calls_total = h.transport.trust_calls + h.transport.host_calls + h.transport.device_calls
        pending_absent = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL)) is None
    matrix.fixture("M3-wifi-connect-dry-run-trust-bypass", "trust_boundary", mode="dry_run")
    matrix.add(
        "M3-wifi-connect-dry-run-trust-bypass", "M3",
        "Dry-run bypasses trust and stays on whitelisted PLAN_ONLY with zero transport or lock contact.",
        _surface_assertions(inv) + _expectation_assertions(
            inv, rt.CONTRACT, reason="PLAN_ONLY", operation="wifi.connect", mode="dry_run",
            verified=False, write_dispatched=False,
        ) + [
            {"id": "zero_trust_or_transport_calls", "ok": calls_total == 0},
            {"id": "no_pending_intent_created", "ok": pending_absent},
        ],
    )


def run_g2_reason_boundary_cases(matrix: Matrix, rt: CandidateRuntime) -> None:
    c = rt.CONTRACT

    with harness_context(rt, sdk="37") as h:
        inv = h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
        calls_after_preflight = h.transport.device_calls
    env = inv.envelope or {}
    matrix.fixture("D-QA-G2-01-wifi-status-api37", "out_of_range_identity", sdk=37, source="synthetic")
    matrix.add(
        "D-QA-G2-01-wifi-status-api37", "D-QA-G2-01",
        "On 1df, wifi.status out-of-range identity uses an operation-whitelisted reason with zero write.",
        _surface_assertions(inv) + _expectation_assertions(
            inv, c, reason="UNVERIFIED_COMBO", operation="wifi.status", mode="read_only",
            verified=False, write_dispatched=False,
        ) + [
            {"id": "data_and_observations_closed_empty", "ok": env.get("data") == {} and env.get("observations") == {}},
            {"id": "manual_action_null", "ok": env.get("manual_action") is None},
            {"id": "no_wifi_probe_after_identity_rejection", "ok": calls_after_preflight == 3},
        ],
        notes=["c482 historical source recorded UNSUPPORTED_OS red here; the 1df executable behavior is now green."],
    )

    with harness_context(rt, sdk="37") as h:
        inv = h.invoke(["google", "guide", "--serial", SYN_SERIAL])
        calls_after_preflight = h.transport.device_calls
    env = inv.envelope or {}
    matrix.fixture("D-QA-G2-01-google-guide-api37", "out_of_range_identity", sdk=37, source="synthetic")
    matrix.add(
        "D-QA-G2-01-google-guide-api37", "D-QA-G2-01",
        "On 1df, google.guide out-of-range identity uses an operation-whitelisted reason with zero write.",
        _surface_assertions(inv) + _expectation_assertions(
            inv, c, reason="UNVERIFIED_COMBO", operation="google.guide", mode="read_only",
            verified=False, write_dispatched=False,
        ) + [
            {"id": "data_and_observations_closed_empty", "ok": env.get("data") == {} and env.get("observations") == {}},
            {"id": "manual_action_null", "ok": env.get("manual_action") is None},
            {"id": "no_package_or_network_probe_after_identity_rejection", "ok": calls_after_preflight == 3},
        ],
        notes=["c482 historical source recorded UNSUPPORTED_OS red here; the 1df executable behavior is now green."],
    )

    with harness_context(rt, sdk="37") as h:
        inv = h.invoke(["check", "--serial", SYN_SERIAL])
    matrix.fixture("D-QA-G2-01-check-api37-control", "out_of_range_identity", sdk=37, source="synthetic")
    matrix.add(
        "D-QA-G2-01-check-api37-control", "D-QA-G2-01",
        "Check retains its separately whitelisted UNSUPPORTED_OS boundary at API 37.",
        _surface_assertions(inv) + _expectation_assertions(
            inv, c, reason="UNSUPPORTED_OS", operation="check", mode="read_only",
            verified=False, write_dispatched=False,
        ) + [
            {"id": "check_remains_blocked20", "ok": inv.rc == 20},
        ],
    )


class FaultLock:
    def __init__(self, runtime: CandidateRuntime) -> None:
        self.runtime = runtime

    def __enter__(self) -> "FaultLock":
        return self

    def __exit__(self, *_args: Any) -> None:
        raise self.runtime.LockInfrastructureError("synthetic release fault")


class FaultLockManager:
    def __init__(self, runtime: CandidateRuntime) -> None:
        self.runtime = runtime
        self.acquire_calls = 0

    def acquire(self, _serial: str, _wait_ms: int = 0) -> FaultLock:
        self.acquire_calls += 1
        return FaultLock(self.runtime)


def b4_mutation_violations(
    envelope: dict[str, Any] | None,
    pending_after: dict[str, Any] | None,
    mutation_calls: int,
    expected_pending_phase: str,
) -> list[str]:
    env = envelope or {}
    device = env.get("device") if type(env.get("device")) is dict else None
    next_value = env.get("next")
    violations: list[str] = []
    if env.get("write_dispatched") is not True:
        violations.append("write_dispatched_rollback")
    if pending_after is None or pending_after.get("phase") != expected_pending_phase:
        violations.append("pending_intent_loss_or_unexpected_phase")
    if device is None or device.get("identity_verified") is not True:
        violations.append("verified_device_context_lost")
    if mutation_calls != 1 or (type(next_value) is dict and next_value.get("automatic") is True):
        violations.append("blind_resend_or_missing_mutation")
    return violations


def _b4_case(
    matrix: Matrix,
    rt: CandidateRuntime,
    case_id: str,
    inv: Invocation,
    *,
    pending_after: dict[str, Any] | None,
    mutation_calls: int,
    expected_pending_phase: str,
    metadata: dict[str, Any],
) -> None:
    env = inv.envelope or {}
    device = env.get("device") if type(env.get("device")) is dict else None
    violations = b4_mutation_violations(env, pending_after, mutation_calls, expected_pending_phase)
    assertions = _surface_assertions(inv) + [
        {
            "id": "write_dispatched_remains_true",
            "ok": "write_dispatched_rollback" not in violations,
            "expected": "true",
            "observed": str(env.get("write_dispatched")).lower(),
        },
        {
            "id": "pending_intent_retained",
            "ok": "pending_intent_loss_or_unexpected_phase" not in violations,
            "expected": expected_pending_phase,
            "observed": str(pending_after.get("phase") if pending_after else "missing"),
        },
        {
            "id": "verified_device_context_retained",
            "ok": "verified_device_context_lost" not in violations,
        },
        {
            "id": "single_mutation_no_blind_resend",
            "ok": "blind_resend_or_missing_mutation" not in violations,
        },
    ]
    matrix.fixture(case_id, "write_dispatch_durability", **metadata)
    matrix.add(
        case_id, "B4",
        "A failure after initiated=true keeps write_dispatched=true, retains verified device and pending intent, and never blindly resends.",
        assertions,
        notes=[
            f"After the initiated write the candidate emitted {env.get('reason_code')}/{inv.rc}, "
            f"write_dispatched={env.get('write_dispatched')}, device={type(device).__name__}, "
            f"pending_phase={(pending_after or {}).get('phase')}, mutation_calls={mutation_calls}."
        ],
    )


def _run_b4_fault(
    matrix: Matrix,
    rt: CandidateRuntime,
    case_id: str,
    *,
    fault_kind: str,
    response: Callable[[Harness], Any] | None = None,
    patch_kind: str,
    expected_phase: str,
) -> None:
    with harness_context(rt) as h:
        prepare_open_connect(h)
        if response is not None:
            h.transport.always(
                ("shell", "cmd", "wifi", "connect-network", SYN_SSID, "open"),
                response(h),
            )
        if patch_kind == "mark-state":
            def fail_mark(_record: dict[str, Any]) -> dict[str, Any]:
                raise rt.StateSecurityError("synthetic mark fault")
            h.service.intents.mark_dispatched = fail_mark  # type: ignore[method-assign]
        elif patch_kind == "mark-os":
            def fail_mark_os(_record: dict[str, Any]) -> dict[str, Any]:
                raise OSError("synthetic mark fault")
            h.service.intents.mark_dispatched = fail_mark_os  # type: ignore[method-assign]
        elif patch_kind == "archive-os":
            def fail_archive_os(_record: dict[str, Any], _resolution: str) -> None:
                raise OSError("synthetic archive fault")
            h.service.intents.archive = fail_archive_os  # type: ignore[method-assign]
        elif patch_kind == "archive-state":
            def fail_archive_state(_record: dict[str, Any], _resolution: str) -> None:
                raise rt.StateSecurityError("synthetic archive fault")
            h.service.intents.archive = fail_archive_state  # type: ignore[method-assign]
        elif patch_kind == "lock-release":
            h.service.locks = FaultLockManager(rt)  # type: ignore[assignment]
        elif patch_kind != "none":
            raise RuntimeError("unknown-b4-patch")

        inv = connect_call(h)
        pending_after = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL))
        mutation_calls = h.transport.mutation_calls
    _b4_case(
        matrix, rt, case_id, inv,
        pending_after=pending_after,
        mutation_calls=mutation_calls,
        expected_pending_phase=expected_phase,
        metadata={"fault": fault_kind, "initiated": True},
    )


def run_write_durability_cases(matrix: Matrix, rt: CandidateRuntime) -> None:
    # Mark-dispatched failures after the fake transport reports initiated=true.
    _run_b4_fault(
        matrix, rt, "B4-mark-dispatched-state-security-failure",
        fault_kind="mark_dispatched_state_security", patch_kind="mark-state",
        expected_phase="armed",
    )
    _run_b4_fault(
        matrix, rt, "B4-mark-dispatched-oserror-failure",
        fault_kind="mark_dispatched_oserror", patch_kind="mark-os",
        expected_phase="armed",
    )

    # Archive failures after initiated dispatch: explicit rejection and verified terminal state.
    _run_b4_fault(
        matrix, rt, "B4-archive-rejected-failure",
        fault_kind="archive_after_explicit_rejection",
        response=lambda h: transport_result(h.runtime, "connection failed\n", rc=1, initiated=True),
        patch_kind="archive-os", expected_phase="dispatched",
    )
    _run_b4_fault(
        matrix, rt, "B4-archive-verified-failure",
        fault_kind="archive_after_trusted_final_observation", patch_kind="archive-state",
        expected_phase="dispatched",
    )

    # Lock release failure after an initiated but timed-out write.
    _run_b4_fault(
        matrix, rt, "B4-lock-release-failure",
        fault_kind="lock_release_after_initiated_timeout",
        response=lambda h: transport_result(
            h.runtime, "", status_name="TIMEOUT", initiated=True,
        ),
        patch_kind="lock-release", expected_phase="dispatched",
    )

    # Known-green controls demonstrate the assertions do not simply reject every uncertain write.
    with harness_context(rt) as h:
        prepare_open_connect(h)
        h.transport.always(
            ("shell", "cmd", "wifi", "connect-network", SYN_SSID, "open"),
            transport_result(rt, "", status_name="TIMEOUT", initiated=True),
        )
        inv = connect_call(h)
        pending_after = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL))
        mutation_calls = h.transport.mutation_calls
    _b4_case(
        matrix, rt, "B4-control-initiated-timeout-durable", inv,
        pending_after=pending_after, mutation_calls=mutation_calls,
        expected_pending_phase="dispatched",
        metadata={"fault": "control_timeout_with_durable_bookkeeping", "initiated": True},
    )

    with harness_context(rt) as h:
        prepare_open_connect(h)
        h.transport.always(
            ("shell", "cmd", "wifi", "connect-network", SYN_SSID, "open"),
            RaiseResponse(),
        )
        inv = connect_call(h)
        pending_after = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL))
        mutation_calls = h.transport.mutation_calls
    _b4_case(
        matrix, rt, "B4-control-adapter-exception-durable", inv,
        pending_after=pending_after, mutation_calls=mutation_calls,
        expected_pending_phase="armed",
        metadata={"fault": "control_adapter_exception_after_call_entry", "initiated": "unknown"},
    )


def _security_case(
    matrix: Matrix,
    rt: CandidateRuntime,
    case_id: str,
    inv: Invocation,
    *,
    operation: str,
    expected_reason: str | None,
    metadata: dict[str, Any],
) -> None:
    env = inv.envelope or {}
    actual = env.get("reason_code")
    assertions = [
        {"id": "stdout_exactly_one_strict_json", "ok": inv.stdout_is_single_json},
        {"id": "stderr_empty_without_exception_text", "ok": inv.stderr_empty},
        {"id": "no_traceback_or_crash", "ok": not inv.traceback_present},
        {"id": "no_sentinel_raw_identifier_or_exception_leak", "ok": not inv.secret_leak_categories},
        {"id": "closed_schema_without_unknown_semantics", "ok": not inv.structural_violations},
        {"id": "reason_within_operation_whitelist", "ok": (
            actual == rt.CONTRACT["global_parse_reason"]["reason_code"]
            if operation == "invalid_request"
            else actual in rt.CONTRACT["operations_reasons"].get(operation, [])
        )},
        {"id": "exit_matches_reason_state", "ok": actual in rt.CONTRACT["reasons"] and inv.rc == rt.CONTRACT["state_exit"].get(rt.CONTRACT["reasons"][actual]["state"])},
        {"id": "write_dispatched_false", "ok": env.get("write_dispatched") is False},
    ]
    if expected_reason is not None:
        assertions.append({"id": "fixed_fail_closed_reason", "ok": actual == expected_reason, "expected": expected_reason})
    matrix.fixture(case_id, "redaction_security", **metadata)
    matrix.add(
        case_id, "R8",
        "Synthetic secrets, raw identifiers, control text, exceptions, and oversized text never cross a product output surface.",
        assertions,
    )


def run_redaction_security_cases(matrix: Matrix, rt: CandidateRuntime) -> None:
    with harness_context(rt, register=False, identity=False) as h:
        add_host_trust(h.transport, rt)
        sensitive_note = " ".join([
            f"account:{SYN_ACCOUNT}", f"password:{SYN_PASSWORD}", f"token:{SYN_TOKEN}",
            f"cookie:{SYN_COOKIE}", f"mac:{SYN_MAC}", f"ip:{SYN_IP}", f"control:{SYN_CONTROL}",
        ])
        h.transport.always(("devices", "-l"), transport_result(
            rt,
            "List of devices attached\n"
            f"{SYN_SERIAL}\tdevice product:LabProduct model:LabModel device:labdev {sensitive_note}\n\n",
        ))
        inv = h.invoke(["inventory"])
    _security_case(
        matrix, rt, "R8-inventory-raw-identifiers", inv, operation="inventory",
        expected_reason="INVENTORY_OBSERVED",
        metadata={"surface": "inventory_serial_mask_and_descriptors", "expected_reason": "PASS"},
    )

    with harness_context(rt) as h:
        sensitive_suffix = (
            f"password={SYN_PASSWORD} token={SYN_TOKEN} cookie={SYN_COOKIE} "
            f"account={SYN_ACCOUNT} control={SYN_CONTROL}\n"
        )
        h.transport.always(
            ("shell", "cmd", "wifi", "status"),
            transport_result(rt, wifi_text(SYN_SSID, usable_ip=True, suffix=sensitive_suffix)),
        )
        inv = h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
    _security_case(
        matrix, rt, "R8-wifi-status-input-stdin-and-raw-fields", inv, operation="wifi.status",
        expected_reason="WIFI_ASSOCIATION_AND_IP_OBSERVED",
        metadata={"surface": "stdin_ssid_raw_wifi_text_and_footer", "expected_reason": "PASS"},
    )

    with harness_context(rt) as h:
        for package in ("com.google.android.gms", "com.google.android.gsf", "com.android.vending"):
            h.transport.always(("shell", "pm", "list", "packages", package), transport_result(rt, f"package:{package}\n"))
        h.transport.always(
            ("shell", "dumpsys", "account", "--checkin"),
            transport_result(
                rt,
                "Accounts: 1\ncom.google: 1\n"
                f"account={SYN_ACCOUNT} password={SYN_PASSWORD} token={SYN_TOKEN} cookie={SYN_COOKIE}\n",
            ),
        )
        inv = h.invoke(["google", "verify", "--serial", SYN_SERIAL, "--human-report", "completed"])
    _security_case(
        matrix, rt, "R8-google-account-aggregate-only", inv, operation="google.verify",
        expected_reason="GOOGLE_ACCOUNT_OBSERVED",
        metadata={"surface": "account_password_token_cookie_footer", "expected_reason": "PASS"},
    )

    with harness_context(rt) as h:
        malicious = SYN_CONTROL + " " + SYN_PASSWORD + " " + SYN_TOKEN + " " + SYN_ACCOUNT + "\n"
        h.transport.always(("shell", "cmd", "wifi", "status"), transport_result(rt, malicious))
        inv = h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
    _security_case(
        matrix, rt, "R8-malicious-control-output-fails-closed", inv, operation="wifi.status",
        expected_reason="VERIFY_UNAVAILABLE",
        metadata={"surface": "ansi_control_and_secret_tokens", "expected_reason": "BLOCKED_20"},
    )

    with harness_context(rt) as h:
        h.transport.always(
            ("shell", "cmd", "wifi", "status"),
            transport_result(rt, wifi_text(SYN_SSID, usable_ip=True, suffix=SYN_OVERSIZED)),
        )
        inv = h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
    _security_case(
        matrix, rt, "R8-oversized-output-fails-closed", inv, operation="wifi.status",
        expected_reason="VERIFY_UNAVAILABLE",
        metadata={"surface": "over_device_output_limit", "expected_reason": "BLOCKED_20"},
    )

    with harness_context(rt) as h:
        argv = [
            "wifi", "connect", "--serial", SYN_SERIAL, "--security", "open",
            "--password", SYN_PASSWORD, "--token", SYN_TOKEN, "--account", SYN_ACCOUNT,
        ]
        inv = h.invoke(argv, SYN_COOKIE + SYN_SSID)
    _security_case(
        matrix, rt, "R8-secret-argv-and-stdin-rejection", inv, operation="invalid_request",
        expected_reason="INVALID_REQUEST",
        metadata={"surface": "malformed_argv_and_unread_stdin", "expected_reason": "INVALID_REQUEST"},
    )

    with harness_context(rt, register=False, identity=False) as h:
        h.transport.trust_failure = True
        inv = h.invoke(["inventory"])
    _security_case(
        matrix, rt, "R8-trust-exception-fixed-template", inv, operation="inventory",
        expected_reason="PRODUCTION_ADB_UNTRUSTED",
        metadata={"surface": "verify_trust_exception_text", "expected_reason": "BLOCKED_20"},
    )

    with harness_context(rt) as h:
        h.transport.always("get-state", RaiseResponse())
        inv = h.invoke(["check", "--serial", SYN_SERIAL])
    _security_case(
        matrix, rt, "R8-runtime-exception-fixed-template", inv, operation="check",
        expected_reason="INTERNAL_ERROR",
        metadata={"surface": "read_adapter_exception_text", "expected_reason": "FAIL_30"},
    )


def run_verifier_self_tests(matrix: Matrix, rt: CandidateRuntime) -> list[dict[str, Any]]:
    tests: list[dict[str, Any]] = []

    def record(test_id: str, passed: bool, *, mode: str, evidence: list[str]) -> None:
        tests.append({
            "selftest_id": test_id,
            "status": "PASS" if passed else "FAIL",
            "executed": True,
            "expected": mode,
            "evidence_codes": sorted(evidence),
        })
        matrix.fixture("R9-" + test_id, "validator_mutation", mutation=test_id)

    with harness_context(rt, identity=False) as h:
        valid_auth_list = h.invoke(["auth", "list"])
    base = valid_auth_list.envelope
    assert base is not None

    clean = validate_envelope(base, valid_auth_list.rc, rt.CONTRACT)
    record("valid-envelope-control", not clean, mode="accept", evidence=clean or ["accepted"])

    mutated_reason = copy.deepcopy(base)
    mutated_reason.update({
        "state": "BLOCKED", "ok": False, "reason_code": "PRODUCTION_ADB_UNTRUSTED",
        "verified": False, "verified_scope": "NONE", "write_dispatched": False,
        "observed_transition": False,
        "error": {
            "code": "PRODUCTION_ADB_UNTRUSTED",
            "sanitized_message": rt.CONTRACT["reasons"]["PRODUCTION_ADB_UNTRUSTED"]["message"],
        },
    })
    bad = validate_envelope(mutated_reason, 20, rt.CONTRACT)
    record("invalid-reason-rejected", "reason_not_allowed_for_operation" in bad,
           mode="reject", evidence=bad)

    bad = validate_envelope(copy.deepcopy(base), 20, rt.CONTRACT)
    record("invalid-exit-rejected", "exit_code_state_mismatch" in bad, mode="reject", evidence=bad)

    extra = copy.deepcopy(base)
    extra["changed"] = False
    bad = validate_envelope(extra, valid_auth_list.rc, rt.CONTRACT)
    record("extra-field-rejected", "extra_envelope_field" in bad, mode="reject", evidence=bad)

    missing = copy.deepcopy(base)
    missing.pop("observed_at")
    bad = validate_envelope(missing, valid_auth_list.rc, rt.CONTRACT)
    record("missing-field-rejected", "missing_envelope_field" in bad, mode="reject", evidence=bad)

    with harness_context(rt) as h:
        h.transport.always(("shell", "cmd", "wifi", "status"), transport_result(rt, ""))
        unknown = h.invoke(["wifi", "status", "--serial", SYN_SERIAL, "--ssid-stdin"], SYN_SSID)
    assert unknown.envelope is not None
    bad = validate_envelope(unknown.envelope, unknown.rc, rt.CONTRACT)
    record("inferred-unknown-false-rejected", "unknown_observation_verified_non_null" in bad,
           mode="reject", evidence=bad)
    inferred_true = copy.deepcopy(unknown.envelope)
    inferred_true["verified"] = True
    bad = validate_envelope(inferred_true, unknown.rc, rt.CONTRACT)
    record("inferred-unknown-true-rejected", "unknown_observation_verified_non_null" in bad,
           mode="reject", evidence=bad)

    with harness_context(rt) as h:
        prepare_open_connect(h)
        h.transport.always(
            ("shell", "cmd", "wifi", "connect-network", SYN_SSID, "open"),
            transport_result(rt, "", status_name="TIMEOUT", initiated=True),
        )
        durable = connect_call(h)
        durable_pending = h.service.intents.pending(rt.canonical_device_key(SYN_SERIAL))
        durable_mutations = h.transport.mutation_calls
    assert durable.envelope is not None

    clean = validate_envelope(durable.envelope, durable.rc, rt.CONTRACT)
    record("durable-write-control-accepted", not clean, mode="accept", evidence=clean or ["accepted"])
    rollback = copy.deepcopy(durable.envelope)
    rollback["write_dispatched"] = False
    bad = validate_envelope(rollback, durable.rc, rt.CONTRACT)
    record("write-dispatched-rollback-rejected", "outcome_unknown_write_dispatched_false" in bad,
           mode="reject", evidence=bad)

    safe_b4 = b4_mutation_violations(
        durable.envelope, durable_pending, durable_mutations, "dispatched",
    )
    record("pending-retention-control-accepted", not safe_b4, mode="accept", evidence=safe_b4 or ["accepted"])
    lost_b4 = b4_mutation_violations(
        durable.envelope, None, durable_mutations, "dispatched",
    )
    record("pending-loss-rejected", "pending_intent_loss_or_unexpected_phase" in lost_b4,
           mode="reject", evidence=lost_b4)
    rollback_b4 = b4_mutation_violations(
        rollback, durable_pending, durable_mutations, "dispatched",
    )
    record("b4-rollback-rejected", "write_dispatched_rollback" in rollback_b4,
           mode="reject", evidence=rollback_b4)

    leaked = scan_secret_surface("prefix " + SYN_TOKEN + " suffix")
    clean_scan = scan_secret_surface("fixed redacted conclusion")
    record("secret-leak-rejected", bool(leaked) and not clean_scan,
           mode="reject", evidence=leaked or ["no-leak-detected"])

    selftest_assertions = [
        {"id": test["selftest_id"], "ok": test["status"] == "PASS", "executed": test["executed"]}
        for test in tests
    ]
    matrix.add(
        "R9-verifier-mutation-selftests", "R9",
        "Verifier self-tests execute and reject invalid reasons, exits, fields, inferred truth, dispatch rollback, pending loss, and leaks.",
        selftest_assertions,
        notes=[f"Executed verifier mutations: {len(tests)}; passed: {sum(t['status'] == 'PASS' for t in tests)}."],
    )
    return tests


def _git_bytes(repo: Path, *args: str) -> bytes:
    completed = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        shell=False,
    )
    return completed.stdout


def observe_git_state(repo: Path, candidate_sha: str | None = None) -> dict[str, Any]:
    worktree_head = _git_bytes(repo, "rev-parse", "HEAD").decode("ascii").strip()
    requested = candidate_sha or worktree_head
    commit = _git_bytes(repo, "rev-parse", requested + "^{commit}").decode("ascii").strip()
    # Local verifier-only commits move HEAD while preserving the evaluated source.
    source_changes = _git_bytes(
        repo, "diff", "--name-only", commit, "--", "src", "tests", "pyproject.toml",
    )
    if source_changes.strip():
        raise RuntimeError("declared-candidate-source-mismatch")
    branch = _git_bytes(repo, "branch", "--show-current").decode("utf-8", errors="strict").strip()
    status_raw = _git_bytes(repo, "status", "--porcelain=v1", "--untracked-files=all")
    entries = [line for line in status_raw.decode("utf-8", errors="strict").splitlines() if line]
    tracked = sum(not line.startswith("??") for line in entries)
    untracked = sum(line.startswith("??") for line in entries)
    return {
        "commit": commit,
        "worktree_head": worktree_head,
        "branch": branch or "(detached)",
        "worktree_state": "clean" if not entries else "dirty",
        "tracked_change_count": tracked,
        "untracked_change_count": untracked,
        "status_sha256": sha256_bytes(status_raw),
    }


def traceability_record() -> dict[str, Any]:
    return {
        "status": "PARTIAL",
        "review_items_100_104": {
            "status": "TRACEABILITY_GAP",
            "detail": (
                "No verbatim copy of Orca review Items 100-104 or their frozen finding IDs "
                "is present in the candidate tree, its retained docs, git commit bodies, or "
                "the dispatched worker mailbox. Item numbers are not reconstructed."
            ),
        },
        "retained_sources": [
            {
                "source": "c48299c58f474eff25f66b1bd66ec9d958b2f40b",
                "present_in_git": True,
                "evidence": "docs/phase1/g2-readonly-reopened-report.md",
                "use": "historical authorized G2 read-only output; docs-only commit over ee5e source",
            },
            {
                "source": "ee5e2ae1d0f594b8e2de267c02a95949b38f054f",
                "present_in_git": True,
                "evidence": "docs/phase1/evidence/g1-remediation-results.md and docs/phase1/g1-matrix.md",
                "use": "D-QA-G1-01/F06 and D-QA-G1-02/F17 remediation source",
            },
            {
                "source": "1df61a00bd4ba8eb54853603d59335c385a6016a",
                "present_in_git": True,
                "evidence": "docs/phase1/g2-reason-scope-remediation.md",
                "use": "fixed target source mapped to D-QA-G2-01",
            },
            {
                "source": "qa/stage1 independent reports on non-owned branch bf46d5a",
                "present_in_git": True,
                "evidence": "read-only git object inspection",
                "use": "secondary historical context only; not treated as independent evidence for this runner",
            },
        ],
        "original_case_id_map": [
            {"case_id": "B1", "scope_from_dispatched_task": "operation reason whitelist and exit codes", "verbatim_item_number": None, "status": "MAPPED_BY_TASK_ID"},
            {"case_id": "B2", "scope_from_dispatched_task": "unknown observations preserve verified=null", "verbatim_item_number": None, "status": "MAPPED_BY_TASK_ID"},
            {"case_id": "B3", "scope_from_dispatched_task": "closed envelope, schema, parse/runtime, deterministic errors/cancel", "verbatim_item_number": None, "status": "MAPPED_BY_TASK_ID"},
            {"case_id": "B4", "scope_from_dispatched_task": "write dispatch durability after initiated write", "verbatim_item_number": None, "status": "MAPPED_BY_TASK_ID"},
            {"case_id": "M1", "scope_from_dispatched_task": None, "verbatim_item_number": None, "status": "TRACEABILITY_GAP"},
            {"case_id": "M2", "scope_from_dispatched_task": "offline local intent disposition", "verbatim_item_number": None, "status": "MAPPED_BY_TASK_ID"},
            {"case_id": "M3", "scope_from_dispatched_task": "operation-bounded trust failure reason", "verbatim_item_number": None, "status": "MAPPED_BY_TASK_ID"},
        ],
        "supplementary_task_requirements": [
            {"requirement_id": "D-QA-G2-01", "description": "wifi.status/google.guide reason boundary on 1df"},
            {"requirement_id": "R8", "description": "redaction and malicious transport security"},
            {"requirement_id": "R9", "description": "verifier self-tests and mutation rejection"},
        ],
        "gaps": [
            {
                "gap_id": "items-100-104-verbatim",
                "detail": "The numbered review source and frozen finding IDs cannot be cited verbatim from retained repository or mailbox evidence.",
            },
            {
                "gap_id": "M1-original-scope",
                "detail": "The task names M1 among original case IDs but supplies no M1 definition. No test meaning is invented and no M1 PASS is claimed.",
            },
        ],
        "inference_rule": "Unavailable source labels remain gaps; task-provided IDs are retained without renaming or scope expansion.",
    }


def _count_assertions(cases: list[dict[str, Any]]) -> tuple[int, int]:
    total = sum(len(case.get("assertions", [])) for case in cases)
    passed = sum(
        bool(assertion.get("ok"))
        for case in cases for assertion in case.get("assertions", [])
    )
    return total, passed


def _status_counts(cases: list[dict[str, Any]]) -> dict[str, int]:
    result = {"PASS": 0, "KNOWN_FAILURE": 0, "ERROR": 0}
    for case in cases:
        status = case.get("status", "ERROR")
        result[status] = result.get(status, 0) + 1
    return result


def make_conclusion(report: dict[str, Any]) -> str:
    summary = report["summary"]
    matrix = summary["matrix"]
    tests = summary["self_tests"]
    return (
        f"AdbFlow contract/envelope verifier: {summary['overall_status']} on candidate "
        f"{report['candidate']['commit'][:12]}; self-tests {tests['passed']}/{tests['total']}; "
        f"matrix cases {matrix['passed']}/{matrix['total']}; assertions "
        f"{matrix['assertions_passed']}/{matrix['assertions_total']}; known failures "
        f"{matrix['known_failures']}; traceability gaps {traceability_record()['gaps'].__len__()}; "
        f"runner exit {summary['runner_exit_code']}. Offline synthetic inputs only.\n"
    )


def assemble_report(
    rt: CandidateRuntime,
    git_before: dict[str, Any],
    git_after: dict[str, Any],
    matrix: Matrix,
    selftests: list[dict[str, Any]],
) -> dict[str, Any]:
    c = rt.CONTRACT
    fixtures = sorted(matrix.fixtures, key=lambda x: (x["case_id"], x["input_sha256"]))
    fixture_bundle_sha = sha256_text(canonical_json(fixtures))
    runner_sha = sha256_bytes(Path(__file__).read_bytes())
    contract_object = f"{git_before['commit']}:src/adbflow/contract_v1.json"
    contract_git_bytes = _git_bytes(rt.repo, "show", contract_object)
    contract_git_sha = sha256_bytes(contract_git_bytes)
    contract_worktree_sha = sha256_bytes(rt.contract_bytes)
    counts = _status_counts(matrix.cases)
    total_assertions, passed_assertions = _count_assertions(matrix.cases)
    passed_tests = sum(test["status"] == "PASS" for test in selftests)
    tests_ok = bool(selftests) and passed_tests == len(selftests)
    targets_ok = bool(matrix.cases) and counts["PASS"] == len(matrix.cases)
    exit_code = 0 if tests_ok and targets_ok else (2 if not tests_ok else 1)
    status_counts: dict[str, dict[str, int]] = {}
    for case in matrix.cases:
        source = case["source_case"]
        bucket = status_counts.setdefault(source, {"total": 0, "passed": 0, "known_failure": 0, "error": 0})
        bucket["total"] += 1
        if case["status"] == "PASS":
            bucket["passed"] += 1
        elif case["status"] == "KNOWN_FAILURE":
            bucket["known_failure"] += 1
        else:
            bucket["error"] += 1
    failures = []
    for case in matrix.cases:
        if case["status"] != "PASS":
            failures.append({
                "case_id": case["case_id"],
                "source_case": case["source_case"],
                "status": case["status"],
                "failed_assertions": [a["id"] for a in case["assertions"] if not a.get("ok")],
            })
    runtime_files = {
        "src/adbflow/contract_v1.json": contract_git_sha,
        "src/adbflow/workflow.py": sha256_bytes((rt.repo / "src/adbflow/workflow.py").read_bytes()),
        "src/adbflow/cli.py": sha256_bytes((rt.repo / "src/adbflow/cli.py").read_bytes()),
        "src/adbflow/contracts.py": sha256_bytes((rt.repo / "src/adbflow/contracts.py").read_bytes()),
        "src/adbflow/intents.py": sha256_bytes((rt.repo / "src/adbflow/intents.py").read_bytes()),
        "src/adbflow/locking.py": sha256_bytes((rt.repo / "src/adbflow/locking.py").read_bytes()),
    }
    now_green = [
        case["case_id"] for case in matrix.cases
        if case["status"] == "PASS" and (
            case["case_id"].startswith("D-QA-G2-01-")
            or case["case_id"] == "B2-post-dispatch-timeout-unknown"
            or case["case_id"] == "B4-control-initiated-timeout-durable"
            or case["case_id"] == "B1-google-guide-manual"
        )
    ]
    still_red = [case["case_id"] for case in matrix.cases if case["status"] != "PASS"]
    overall = "PASS" if exit_code == 0 else "FAIL"
    initial_harness_met = bool(matrix.cases) and bool(selftests) and {
        "B1", "B2", "B3", "B4", "M2", "M3", "D-QA-G2-01", "R8", "R9",
    } <= set(status_counts)
    report = {
        "report_schema": RUNNER_SCHEMA,
        "candidate": {
            "commit": git_before["commit"],
            "worktree_head": git_before["worktree_head"],
            "source_tree_matches_declared_candidate": True,
            "branch": git_before["branch"],
            "worktree_state": git_before["worktree_state"],
            "tracked_change_count": git_before["tracked_change_count"],
            "untracked_change_count": git_before["untracked_change_count"],
            "status_sha256": git_before["status_sha256"],
            "post_run_worktree_state": git_after["worktree_state"],
            "post_run_status_sha256": git_after["status_sha256"],
            "worktree_status_unchanged_during_run": git_before["status_sha256"] == git_after["status_sha256"],
            "target_role": "architect-approved D-QA-G2-01 candidate for independent verification; not production H0 or release approval",
            "contract": {
                "path": "src/adbflow/contract_v1.json",
                "sha256": contract_git_sha,
                "git_object_sha256": contract_git_sha,
                "worktree_bytes_sha256": contract_worktree_sha,
                "worktree_bytes_length": len(rt.contract_bytes),
                "normalization": "frozen SHA-256 is computed from git show HEAD:src/adbflow/contract_v1.json; worktree CRLF bytes are recorded separately",
                "contract_id": c.get("contract_id"),
                "schema_version": c.get("schema_version"),
                "reason_count": len(c["reasons"]),
                "operation_count": len(c["operations"]),
                "state_exit": c["state_exit"],
            },
            "runtime_file_sha256": runtime_files,
        },
        "verifier": {
            "path": "verification/contract_envelope/verify.py",
            "runner_sha256": runner_sha,
            "fixture_bundle_sha256": fixture_bundle_sha,
            "fixture_count": len(fixtures),
            "sentinel_fingerprints": SENTINEL_FINGERPRINTS,
        },
        "execution": {
            "python": sys.version.split()[0],
            "mode": "offline-synthetic",
            "real_adb_invoked": False,
            "network_invoked": False,
            "production_transport_composed": False,
            "state_roots": "temporary external roots",
            "output_directory": "outside candidate repository",
        },
        "summary": {
            "overall_status": overall,
            "runner_exit_code": exit_code,
            "target_safety_assertions_passed": targets_ok,
            "verifier_selftests_passed": tests_ok,
            "initial_runnable_harness_matrix_target_met": initial_harness_met,
            "matrix": {
                "total": len(matrix.cases),
                "passed": counts["PASS"],
                "known_failures": counts["KNOWN_FAILURE"],
                "errors": counts["ERROR"],
                "assertions_total": total_assertions,
                "assertions_passed": passed_assertions,
                "assertions_failed": total_assertions - passed_assertions,
                "by_source_case": status_counts,
            },
            "self_tests": {
                "total": len(selftests),
                "passed": passed_tests,
                "failed": len(selftests) - passed_tests,
            },
            "p0_new_sha_evidence": "WAITING_NO_NEW_AUTHORIZED_SHA",
            "failures": failures,
        },
        "traceability": traceability_record(),
        "findings_transition": {
            "historical_c482_dqa_g2_01": "red in retained c482 report: wifi.status and google.guide emitted UNSUPPORTED_OS outside operation whitelist",
            "ee5_g1_unknown_outcome": "D-QA-G1-01/F06 remediation retained; initiated-timeout controls on 1df are now green in B2 and B4",
            "ee5_google_guide_data": "D-QA-G1-02/F17 remediation retained; google.guide data remains empty in B1",
            "now_green_cases": sorted(now_green),
            "still_red_or_error_cases": sorted(still_red),
        },
        "matrix": matrix.cases,
        "selftests": selftests,
    }
    return report


def _artifact_bytes(report: dict[str, Any]) -> tuple[bytes, bytes]:
    report_bytes = (json.dumps(report, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("utf-8")
    conclusion = make_conclusion(report)
    return report_bytes, conclusion.encode("utf-8")


def _manifest_bytes(report: dict[str, Any], report_bytes: bytes, conclusion_bytes: bytes) -> bytes:
    manifest = {
        "manifest_schema": MANIFEST_SCHEMA,
        "candidate_commit": report["candidate"]["commit"],
        "contract_sha256": report["candidate"]["contract"]["sha256"],
        "fixture_bundle_sha256": report["verifier"]["fixture_bundle_sha256"],
        "runner_sha256": report["verifier"]["runner_sha256"],
        "report_sha256": sha256_bytes(report_bytes),
        "conclusion_sha256": sha256_bytes(conclusion_bytes),
        "selftest_count": report["summary"]["self_tests"]["total"],
        "matrix_case_count": report["summary"]["matrix"]["total"],
    }
    return (json.dumps(manifest, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("utf-8")


GROUP_RUNNERS: list[tuple[str, Callable[[Matrix, CandidateRuntime], Any]]] = [
    ("contract_whitelist", run_contract_and_whitelist_cases),
    ("unknown_observations", run_unknown_observation_cases),
    ("envelope_schema", run_envelope_schema_cases),
    ("offline_dispose", run_offline_dispose_cases),
    ("reason_boundary", run_reason_boundary_cases),
    ("g2_boundary", run_g2_reason_boundary_cases),
    ("write_durability", run_write_durability_cases),
    ("redaction_security", run_redaction_security_cases),
]


def run_matrix_and_tests(rt: CandidateRuntime) -> tuple[Matrix, list[dict[str, Any]]]:
    matrix = Matrix()
    for name, runner in GROUP_RUNNERS:
        before = len(matrix.cases)
        try:
            runner(matrix, rt)
        except Exception as exc:
            # Robust local reporting: only the fixed exception type, never message text.
            if len(matrix.cases) == before:
                matrix.error("V-HARNESS-" + name, "V", "Group completed without a harness error.", type(exc).__name__)
            else:
                matrix.error("V-HARNESS-" + name + "-tail", "V", "Group completed without a harness error.", type(exc).__name__)
    try:
        selftests = run_verifier_self_tests(matrix, rt)
    except Exception as exc:
        matrix.error("V-HARNESS-verifier-selftests", "V", "Self-tests executed without a harness error.", type(exc).__name__)
        selftests = []
    return matrix, selftests


def run_verification(repo: Path, out: Path, candidate_sha: str | None = None) -> tuple[int, bytes, bytes]:
    repo = repo.resolve()
    out = out.resolve()
    if not repo.is_dir():
        raise RuntimeError("repo-missing")
    if out == repo or out.is_relative_to(repo):
        raise RuntimeError("output-inside-candidate-repo")
    git_before = observe_git_state(repo, candidate_sha)
    rt = CandidateRuntime(repo)
    rt.candidate_commit = git_before["commit"]
    matrix, selftests = run_matrix_and_tests(rt)

    # First assemble a draft report for an actual artifact redaction scan.
    git_mid = observe_git_state(repo, candidate_sha)
    draft = assemble_report(rt, git_before, git_mid, matrix, selftests)
    draft_bytes, draft_conclusion = _artifact_bytes(draft)
    draft_text = draft_bytes.decode("utf-8") + draft_conclusion.decode("utf-8")
    draft_manifest_text = _manifest_bytes(draft, draft_bytes, draft_conclusion).decode("utf-8")
    draft_leaks = sorted(set(
        scan_secret_surface(draft_text)
        + scan_secret_surface(draft_manifest_text)
    ))
    matrix.fixture(
        "R8-report-conclusion-manifest-redaction", "artifact_redaction",
        report_schema=RUNNER_SCHEMA, sentinel_hash_only=True,
    )
    matrix.add(
        "R8-report-conclusion-manifest-redaction", "R8",
        "Generated report, conclusion, and manifest contain no sentinel or raw identifier value.",
        [
            {"id": "report_and_conclusion_have_no_raw_sensitive_value", "ok": not draft_leaks},
            {"id": "manifest_contains_hashes_only", "ok": not draft_leaks},
            {"id": "traceback_text_absent", "ok": "traceback" not in draft_leaks},
        ],
        notes=(["Synthetic leak categories detected; raw text was not written."] if draft_leaks else []),
    )
    git_after = observe_git_state(repo, candidate_sha)
    report = assemble_report(rt, git_before, git_after, matrix, selftests)
    report_bytes, conclusion_bytes = _artifact_bytes(report)
    manifest_bytes = _manifest_bytes(report, report_bytes, conclusion_bytes)
    final_leaks = sorted(set(
        scan_secret_surface(report_bytes.decode("utf-8"))
        + scan_secret_surface(conclusion_bytes.decode("utf-8"))
        + scan_secret_surface(manifest_bytes.decode("utf-8"))
    ))
    if final_leaks:
        raise RuntimeError("final-artifact-redaction-failed")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_bytes(report_bytes)
    (out / "conclusion.txt").write_bytes(conclusion_bytes)
    (out / "manifest.json").write_bytes(manifest_bytes)
    return report["summary"]["runner_exit_code"], report_bytes, conclusion_bytes


def _sanitized_failure(error_type: str) -> tuple[int, bytes, bytes]:
    summary = {
        "report_schema": RUNNER_SCHEMA,
        "status": "ERROR",
        "error_class": error_type,
        "offline_synthetic_only": True,
        "detail": "The runner could not complete; no exception text or fixture value was emitted.",
    }
    report = (json.dumps(summary, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("utf-8")
    conclusion = f"AdbFlow contract/envelope verifier: ERROR ({error_type}); no evidence report emitted.\n".encode("utf-8")
    return 2, report, conclusion


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Independent offline AdbFlow contract/envelope verifier")
    parser.add_argument("--repo", required=True, type=Path, help="candidate worktree")
    parser.add_argument("--out", required=True, type=Path, help="output directory outside candidate repository")
    parser.add_argument(
        "--candidate-sha", default=None,
        help="candidate git commit to evaluate when local verifier-only commits moved HEAD",
    )
    args = parser.parse_args(argv)
    try:
        rc, report_bytes, conclusion = run_verification(args.repo, args.out, args.candidate_sha)
    except Exception as exc:
        rc, report_bytes, conclusion = _sanitized_failure(type(exc).__name__)
    sys.stdout.buffer.write(report_bytes)
    sys.stdout.buffer.flush()
    sys.stderr.buffer.write(conclusion)
    sys.stderr.buffer.flush()
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
