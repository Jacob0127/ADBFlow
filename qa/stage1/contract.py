"""Closed-contract checker pinned to AdbFlow authority f526ca8b.

The snapshot next to this module is byte-for-byte the architecture JSON. This
checker imports no product code and treats every machine enum/shape as data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
import uuid


FROZEN_COMMIT = "e0adbd6cc47f0650a6bd7e1f2d66eeaaf2f4a2ff"
FROZEN_CONTRACT_PATH = "src/adbflow/contract_v1.json"
FROZEN_CONTRACT_GIT_BLOB = "a3486ef9c1443b40993713e0331bde953f830c3f"
FROZEN_CONTRACT_SHA256 = "3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e"
FROZEN_INDEX_GIT_BLOB = "cb4d02f1cdaadcefbe1eb8e5553bfb77ef3569ba"
FROZEN_INDEX_SHA256 = "db633a9b60d56ca84929fad97f2836f12bdfe73c5705b26fae5026e9cf77b9ac"
FROZEN_README_GIT_BLOB = "6047e57811ec7108bcec6198dfa6b2394bb33f30"
FROZEN_README_SHA256 = "49124ef1529c7f1e2dcc2f9a320e60bd9e13d95d8e164c0401d8c8597bbe8699"
SNAPSHOT_PATH = Path(__file__).with_name("frozen_contract_v1.json")

STATE_EXIT = {
    "PASS": 0, "MANUAL_REQUIRED": 10, "BLOCKED": 20, "FAIL": 30, "NOT_RUN": 40
}
OUTCOME_UNKNOWN_REASON = "OUTCOME_UNKNOWN"
UNVERIFIED_COMBO_REASON = "UNVERIFIED_COMBO"

SENSITIVE_FIELD_NAMES = frozenset({
    "password", "passphrase", "psk", "secret", "otp", "one_time_code",
    "verification_code", "recovery_code", "cookie", "cookies", "token",
    "access_token", "refresh_token", "oauth_token", "session_token",
    "credential", "credentials", "authorization", "ssid", "bssid", "mac",
    "email", "account_name",
})


@dataclass(frozen=True)
class ContractSnapshot:
    commit: str
    source_path: str
    git_blob: str
    sha256: str
    data: Mapping[str, Any]

    @property
    def operations(self) -> Mapping[str, Any]:
        return self.data["operations"]

    @property
    def reasons(self) -> Mapping[str, Any]:
        return self.data["reasons"]

    @property
    def operations_reasons(self) -> Mapping[str, tuple[str, ...]]:
        return {
            op: tuple(items) for op, items in self.data["operations_reasons"].items()
        }

    def allowed_states(self, operation: str) -> frozenset[str]:
        return frozenset(
            self.reasons[reason]["state"]
            for reason in self.operations_reasons.get(operation, ())
        )

def git_blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def load_frozen_contract(path: Path = SNAPSHOT_PATH) -> ContractSnapshot:
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    blob = git_blob_sha1(raw)
    if digest != FROZEN_CONTRACT_SHA256 or blob != FROZEN_CONTRACT_GIT_BLOB:
        raise ValueError("frozen contract snapshot hash mismatch")
    data = json.loads(raw)
    if (
        data.get("schema_version") != "1.0"
        or data.get("contract_id") != "adbflow-phase1-v1-closed"
        or len(data.get("operations", {})) != 14
        or len(data.get("reasons", {})) != 46
    ):
        raise ValueError("frozen contract identity/count mismatch")
    return ContractSnapshot(FROZEN_COMMIT, FROZEN_CONTRACT_PATH, blob, digest, data)


@dataclass(frozen=True)
class ContractCheck:
    violations: tuple[str, ...] = ()
    pending_authority: tuple[str, ...] = ()

    @property
    def accepted(self) -> bool:
        return not self.violations

    def all_messages(self) -> tuple[str, ...]:
        return self.violations + self.pending_authority


def _find_sensitive_keys(value: Any, path: str = "result") -> list[str]:
    found: list[str] = []
    if isinstance(value, Mapping):
        for key, child in value.items():
            child_path = f"{path}.{str(key)}"
            if str(key).casefold() in SENSITIVE_FIELD_NAMES:
                found.append(child_path)
            found.extend(_find_sensitive_keys(child, child_path))
    elif isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            found.extend(_find_sensitive_keys(child, f"{path}[{index}]"))
    return found


def parse_single_json_line(stdout: bytes) -> tuple[dict[str, Any] | None, list[str]]:
    try:
        text = stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None, ["stdout_not_strict_utf8"]
    if not text.endswith("\n") or text.count("\n") != 1:
        return None, ["stdout_not_exactly_one_json_line"]
    try:
        payload = json.loads(
            text[:-1],
            parse_constant=lambda value: (_ for _ in ()).throw(ValueError()),
        )
    except (ValueError, TypeError):
        return None, ["stdout_json_invalid"]
    if not isinstance(payload, dict):
        return None, ["stdout_json_not_object"]
    return payload, []


def _validate_schema(value: Any, schema: Mapping[str, Any], path: str) -> list[str]:
    problems: list[str] = []
    if "oneOf" in schema:
        matches = [_validate_schema(value, branch, path) for branch in schema["oneOf"]]
        if sum(not branch for branch in matches) != 1:
            problems.append(f"{path}:oneOf_not_exactly_one")
        return problems
    if "const" in schema and value != schema["const"]:
        problems.append(f"{path}:const_mismatch")
    if "enum" in schema and value not in schema["enum"]:
        problems.append(f"{path}:enum_mismatch")
    expected = schema.get("type")
    if expected is not None:
        names = expected if isinstance(expected, list) else [expected]
        ok = False
        for name in names:
            ok |= (
                (name == "null" and value is None)
                or (name == "object" and isinstance(value, dict))
                or (name == "array" and isinstance(value, list))
                or (name == "string" and isinstance(value, str))
                or (name == "boolean" and isinstance(value, bool))
                or (name == "integer" and isinstance(value, int) and not isinstance(value, bool))
            )
        if not ok:
            return problems + [f"{path}:type_mismatch"]
    if isinstance(value, dict):
        if set(schema.get("required", ())) - set(value):
            problems.append(f"{path}:required_missing")
        if schema.get("additionalProperties") is False:
            if set(value) - set(schema.get("properties", {})):
                problems.append(f"{path}:additional_property")
        for key, child in value.items():
            child_schema = schema.get("properties", {}).get(key)
            if child_schema is not None:
                problems.extend(_validate_schema(child, child_schema, f"{path}.{key}"))
    return problems


def _utc_iso(value: Any, *, allow_null: bool = True) -> bool:
    if value is None:
        return allow_null
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() == timezone.utc.utcoffset(parsed)


def _uuid4_lower(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = uuid.UUID(value)
    except ValueError:
        return False
    return parsed.version == 4 and value == str(parsed)


def _check_data(
    data: Any, operation: str | None, contract: ContractSnapshot, *, require_completeness: bool
) -> list[str]:
    problems: list[str] = []
    if not isinstance(data, dict):
        return ["data_not_object"]
    allowed_fields = set(contract.data["data_shapes"]["object"]["properties"])
    if set(data) - allowed_fields:
        problems.append("data_root_field_not_allowed")
    if any(value is None for value in data.values()):
        problems.append("data_null_field_forbidden")
    spec = contract.data["operation_data"].get(str(operation), {})
    required_fields = {name for name, rule in spec.items() if rule.get("required")}
    if require_completeness and required_fields - set(data):
        problems.append("operation_required_data_missing")
    if set(data) - set(spec):
        problems.append("operation_unexpected_data_field")

    def check_item(shape_name: str, item: Any, prefix: str) -> None:
        shape = contract.data["data_shapes"][shape_name]
        if not isinstance(item, dict):
            problems.append(f"{prefix}_not_object")
            return
        required = set(shape.get("required", ()))
        props = set(shape.get("properties", shape.get("optional_keys", ())))
        if required - set(item):
            problems.append(f"{prefix}_required_missing")
        if set(item) - props:
            problems.append(f"{prefix}_field_not_allowed")
        for key, value in item.items():
            rule = shape.get("properties", {}).get(key)
            if rule is None:
                continue
            expected = rule.get("type")
            if "enum" in rule and value not in rule["enum"]:
                problems.append(f"{prefix}_{key}_enum")
            if "const" in rule and value != rule["const"]:
                problems.append(f"{prefix}_{key}_const")
            if expected in {"boolean", "string"} and not isinstance(value, bool if expected == "boolean" else str):
                problems.append(f"{prefix}_{key}_type")
            if expected in {"safe_model|null", "safe_version|null"} and value is not None and not isinstance(value, str):
                problems.append(f"{prefix}_{key}_type")
            if expected == "nonnegative_integer|null" and value is not None and (
                not isinstance(value, int) or isinstance(value, bool) or value < 0
            ):
                problems.append(f"{prefix}_{key}_type")
            if expected in {"utc_iso8601", "masked_serial", "opaque_serial_alias", "alias", "approval-ref"} and not isinstance(value, str):
                problems.append(f"{prefix}_{key}_type")
            if expected == "lowercase_sha256_hex" and (
                not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value)
            ):
                problems.append(f"{prefix}_{key}_format")
            if expected == "uuid4_lowercase" and not _uuid4_lower(value):
                problems.append(f"{prefix}_{key}_format")

    for name, value in data.items():
        rule = spec.get(name)
        prefix = f"data.{name}"
        if rule is None:
            # Unexpected operation data is already recorded above; do not guess
            # a child shape for a field this operation does not declare.
            continue
        shape_name = rule["shape"]
        if rule.get("array"):
            if not isinstance(value, list):
                problems.append(f"{prefix}_not_array")
                continue
            if "length" in rule and len(value) != rule["length"]:
                problems.append(f"{prefix}_wrong_length")
            for index, item in enumerate(value):
                check_item(shape_name, item, f"{prefix}[{index}]")
        elif name == "packages":
            package_shape = contract.data["data_shapes"]["packages"]
            optional_keys = set(package_shape["optional_keys"])
            each = package_shape["each"]
            required_item = set(each["required"])
            allowed_item = set(each["properties"])
            if not isinstance(value, dict) or set(value) - optional_keys:
                problems.append("data.packages_shape")
                continue
            for index, (pkg_name, pkg) in enumerate(value.items()):
                prefix = f"data.packages.{pkg_name}"
                if not isinstance(pkg, dict):
                    problems.append(f"data.packages.{pkg_name}_fields")
                    continue
                if required_item - set(pkg) or set(pkg) - allowed_item:
                    problems.append(f"data.packages.{pkg_name}_fields")
                if not isinstance(pkg.get("present"), bool):
                    problems.append(f"{prefix}.present_type")
                version = pkg.get("version")
                if version is not None and not isinstance(version, str):
                    problems.append(f"{prefix}.version_type")
                code = pkg.get("version_code")
                if code is not None and (not isinstance(code, int) or isinstance(code, bool) or code < 0):
                    problems.append(f"{prefix}.version_code_type")
    return sorted(set(problems))


def _check_parse_rejection(
    payload: Mapping[str, Any], process_exit_code: int, contract: ContractSnapshot
) -> list[str]:
    problems: list[str] = []
    template = contract.data["parse_rejection_envelope"]
    if set(payload) != set(template):
        problems.append("parse_rejection_fields_not_exact")
    if process_exit_code != 40:
        problems.append("parse_rejection_exit_not_40")
    if not _uuid4_lower(payload.get("request_id")):
        problems.append("parse_rejection_request_id_not_uuid4")
    if not _utc_iso(payload.get("observed_at"), allow_null=False):
        problems.append("parse_rejection_observed_at_invalid")
    for key, expected in template.items():
        if key in {"request_id", "observed_at"}:
            continue
        if payload.get(key) != expected:
            problems.append(f"parse_rejection_{key}_mismatch")
    return problems


def validate_result(
    payload: Mapping[str, Any], process_exit_code: int, contract: ContractSnapshot
) -> ContractCheck:
    if payload.get("operation") == "invalid_request":
        return ContractCheck(tuple(sorted(set(_check_parse_rejection(
            payload, process_exit_code, contract
        )))))

    problems = _validate_schema(payload, contract.data["json_schema"], "result")
    problems.extend(f"sensitive_key:{path}" for path in _find_sensitive_keys(payload))
    operation, mode, state, reason = (
        payload.get("operation"), payload.get("mode"),
        payload.get("state"), payload.get("reason_code"),
    )
    operation_reasons = contract.operations_reasons.get(str(operation), ())
    if operation not in contract.operations:
        problems.append("operation_not_closed_enum")
    elif mode not in contract.operations[operation]["modes"]:
        problems.append("operation_mode_not_allowed")
    if state not in STATE_EXIT:
        problems.append("state_not_closed_enum")
    elif process_exit_code != STATE_EXIT[state]:
        problems.append("process_exit_state_mismatch")
    if reason not in contract.reasons:
        problems.append("reason_not_closed_enum")
    elif state in STATE_EXIT and contract.reasons[reason]["state"] != state:
        problems.append("reason_state_mismatch")
    if reason not in operation_reasons:
        problems.append("reason_not_allowed_for_operation")
    if payload.get("ok") != (state == "PASS"):
        problems.append("ok_not_pass_only")
    if not _uuid4_lower(payload.get("request_id")):
        problems.append("request_id_not_uuid4_lower")

    device = payload.get("device")
    host_or_local = {
        "inventory", "auth.register", "auth.list", "auth.revoke", "auth.approve-open",
        "intent.list", "intent.dispose",
    }
    if operation in host_or_local and device is not None:
        problems.append("host_or_local_device_not_null")
    if operation in contract.operations and operation not in host_or_local and device is None:
        problems.append("target_device_missing")

    dispatched, transition = payload.get("write_dispatched"), payload.get("observed_transition")
    if not isinstance(dispatched, bool) or not isinstance(transition, bool):
        problems.append("dispatch_or_transition_not_bool")
    if state in {"MANUAL_REQUIRED", "NOT_RUN"} and dispatched:
        problems.append("manual_or_not_run_dispatched")
    if payload.get("verified") is True and state != "PASS":
        problems.append("verified_true_not_pass")
    if state == "PASS" and payload.get("verified") is not True:
        problems.append("pass_without_verified_true")
    if reason == OUTCOME_UNKNOWN_REASON:
        if state != "BLOCKED" or dispatched is not True:
            problems.append("outcome_unknown_requires_blocked_and_dispatched")
        if transition is not False or payload.get("verified") is not None:
            problems.append("outcome_unknown_claimed_observation")
    if reason in {"PLAN_ONLY", "USER_CANCELLED", "WRITE_NOT_DISPATCHED",
                  "AUTHORIZATION_EXPIRED_BEFORE_WRITE", "CREDENTIAL_CHANNEL_UNAVAILABLE"} and dispatched:
        problems.append("zero_dispatch_reason_claims_dispatch")
    if reason in {"INTENT_VERIFIED_SATISFIED", "INTENT_DISPOSED", "INTENT_LISTED"} and (dispatched or transition):
        problems.append("local_intent_operation_claimed_device_change")
    if reason in {"ALREADY_SATISFIED", "GOOGLE_ACCOUNT_OBSERVED", "INVENTORY_OBSERVED",
                  "DEVICE_BASELINE_VERIFIED", "AUTHORIZATION_REGISTERED", "AUTHORIZATION_LISTED",
                  "AUTHORIZATION_REVOKED", "OPEN_NETWORK_APPROVED"} and dispatched:
        problems.append("read_only_or_local_reason_claimed_writer")
    if reason == "WIFI_ASSOCIATION_AND_IP_OBSERVED" and operation in {"wifi.status", "wifi.manual"} and (dispatched or transition):
        problems.append("read_only_wifi_reason_claimed_device_change")
    if reason == OUTCOME_UNKNOWN_REASON and payload.get("next") is not None:
        nxt = payload["next"]
        if nxt.get("action") not in contract.data["next_action_allowed_operations"]:
            problems.append("unknown_next_not_read_only_allowed")
        if nxt.get("automatic") is not False:
            problems.append("unknown_next_automatic")

    errors = payload.get("error")
    if state in {"BLOCKED", "FAIL"}:
        if not isinstance(errors, dict) or errors.get("code") != reason:
            problems.append("error_code_reason_mismatch")
        expected_message = contract.reasons.get(str(reason), {}).get("message")
        if not isinstance(errors, dict) or errors.get("sanitized_message") != expected_message:
            problems.append("error_message_not_authority_template")
    elif errors is not None:
        problems.append("non_blocked_fail_error_not_null")

    observations = payload.get("observations", {})
    if isinstance(observations, dict):
        allowed = set(contract.data["observation_contract"]["allowed_keys"])
        if set(observations) - allowed:
            problems.append("observation_key_not_declared")
        for key, value in observations.items():
            valid = (
                isinstance(value, bool)
                or (isinstance(value, int) and not isinstance(value, bool) and value >= 0)
                or isinstance(value, str)
            )
            if not valid:
                problems.append(f"observation_type:{key}")
    problems.extend(_check_data(
        payload.get("data"), operation, contract, require_completeness=(state == "PASS")
    ))

    manual = payload.get("manual_action")
    if manual is not None:
        if operation not in contract.data["manual_action_allowed_operations"]:
            problems.append("manual_action_not_allowed_for_operation")
        elif manual != contract.data["manual_actions"].get(str(operation)):
            problems.append("manual_action_not_exact_frozen_template")
    for reason_needing in ("WIFI_HUMAN_INPUT_REQUIRED", "GOOGLE_HUMAN_GUIDANCE_REQUIRED"):
        if reason == reason_needing and manual is None:
            problems.append("human_checkpoint_manual_action_null")

    scope = payload.get("verified_scope")
    scope_map = {
        "INVENTORY_OBSERVED": "HOST_INVENTORY",
        "DEVICE_BASELINE_VERIFIED": "DEVICE_BASELINE",
        "WIFI_ASSOCIATION_AND_IP_OBSERVED": "ASSOCIATION_AND_USABLE_IP",
        "ALREADY_SATISFIED": "ASSOCIATION_AND_USABLE_IP",
        "INTENT_VERIFIED_SATISFIED": "ASSOCIATION_AND_USABLE_IP",
        "GOOGLE_ACCOUNT_OBSERVED": "ACCOUNT_PRESENCE_ONLY",
        "AUTHORIZATION_REGISTERED": "AUTHORIZATION_METADATA",
        "AUTHORIZATION_LISTED": "AUTHORIZATION_METADATA",
        "AUTHORIZATION_REVOKED": "AUTHORIZATION_METADATA",
        "OPEN_NETWORK_APPROVED": "AUTHORIZATION_METADATA",
        "INTENT_DISPOSED": "LOCAL_INTENT_METADATA",
        "INTENT_LISTED": "LOCAL_INTENT_METADATA",
        "PLAN_ONLY": "PLAN_ONLY",
    }
    if reason in scope_map and scope != scope_map[reason]:
        problems.append("verified_scope_conflicts_reason")
    if state == "PASS" and scope == "NONE":
        problems.append("pass_scope_none")
    if not _utc_iso(payload.get("observed_at"), allow_null=False):
        problems.append("observed_at_not_utc_iso8601")
    return ContractCheck(tuple(sorted(set(problems))))


def full_result_check(
    stdout: bytes, process_exit_code: int, contract: ContractSnapshot
) -> tuple[dict[str, Any] | None, ContractCheck]:
    payload, parse_problems = parse_single_json_line(stdout)
    if payload is None:
        return None, ContractCheck(tuple(parse_problems))
    return payload, validate_result(payload, process_exit_code, contract)


@dataclass(frozen=True)
class CliCheck:
    operation: str | None
    mode: str | None
    options: Mapping[str, Any]
    rejection_reason: str | None

    @property
    def valid(self) -> bool:
        return self.rejection_reason is None

    @property
    def output_operation(self) -> str:
        return "invalid_request" if self.rejection_reason else str(self.operation)


def _parse_option(name: str, spec: Mapping[str, Any], raw: str, option_types: Mapping[str, Any]) -> tuple[Any, str | None]:
    type_name = spec["type"]
    rule = option_types[type_name]
    if "enum" in spec:
        return (raw, None) if raw in spec["enum"] else (None, "enum_violation")
    kind = rule["kind"]
    if kind == "valueless-switch":
        return True, None
    if kind == "string":
        if "enum" in rule and raw not in rule["values"]:
            return None, "enum_violation"
        pattern = rule.get("pattern")
        if pattern and not re.fullmatch(pattern, raw):
            return None, "pattern_violation"
        return raw, None
    if kind == "enum":
        return (raw, None) if raw in rule["values"] else (None, "enum_violation")
    if kind == "integer":
        try:
            value = int(raw)
        except ValueError:
            return None, "integer_invalid"
        if str(value) != raw and not (raw == "0" and value == 0):
            return None, "integer_canonical"
        if value < rule["minimum"] or value > rule["maximum"]:
            return None, "integer_range"
        return value, None
    if kind == "comma-list":
        if raw == "":
            return None, "empty_comma_list"
        items = raw.split(rule["separator"])
        if len(items) < rule["minimum_items"] or any(item == "" for item in items):
            return None, "comma_list_empty_item"
        if any(item.strip() != item for item in items) or any(ch.isspace() for item in items for ch in item):
            return None, "comma_list_whitespace"
        if len(set(items)) != len(items):
            return None, "comma_list_duplicate"
        if set(items) - set(rule["values"]):
            return None, "comma_list_enum"
        return tuple(sorted(items)), None
    return None, "option_kind_unsupported"


def _condition_matches(condition: Mapping[str, Sequence[str]], state: Mapping[str, Any]) -> bool:
    return all(
        (name in state and state[name] in values)
        for name, values in condition.items()
    )


def check_cli(argv: Sequence[str], contract: ContractSnapshot) -> CliCheck:
    tokens = list(argv)
    operation: str | None = None
    consumed = 0
    for candidate, spec in contract.operations.items():
        cli = tuple(spec["cli"])
        if tuple(tokens[: len(cli)]) == cli:
            operation, consumed = candidate, len(cli)
            break
    if operation is None:
        return CliCheck(None, None, {}, "unknown_or_alias_command")
    spec = contract.operations[operation]
    options_spec = spec["options"]
    supplied: dict[str, Any] = {}
    index = consumed
    while index < len(tokens):
        token = tokens[index]
        if not token.startswith("--") or token in {"--", "--="}:
            return CliCheck(operation, None, supplied, "positional_or_empty_option")
        name = token[2:]
        if "=" in name:
            return CliCheck(operation, None, supplied, "equals_form_forbidden")
        if name in supplied:
            return CliCheck(operation, None, supplied, "duplicate_option")
        if name not in options_spec:
            return CliCheck(operation, None, supplied, "unknown_or_forbidden_option")
        option_spec = options_spec[name]
        if contract.data["option_types"][option_spec["type"]]["kind"] == "valueless-switch":
            supplied[name] = True
            index += 1
            continue
        if index + 1 >= len(tokens) or tokens[index + 1].startswith("--"):
            return CliCheck(operation, None, supplied, "missing_option_value")
        raw = tokens[index + 1]
        if raw == "":
            return CliCheck(operation, None, supplied, "empty_option_value")
        value, rejection = _parse_option(
            name, option_spec, raw, contract.data["option_types"]
        )
        if rejection:
            return CliCheck(operation, None, supplied, rejection)
        supplied[name] = value
        index += 2

    state_values: dict[str, Any] = {}
    for name, option_spec in options_spec.items():
        if name in supplied:
            state_values[name] = supplied[name]
        elif "default" in option_spec:
            state_values[name] = option_spec["default"]
    for name, option_spec in options_spec.items():
        if option_spec.get("required") and name not in supplied:
            return CliCheck(operation, None, supplied, "required_option_missing")
        if name in supplied and option_spec.get("allowed_modes"):
            selected_mode = state_values.get("mode", spec["modes"][0])
            if selected_mode not in option_spec["allowed_modes"]:
                return CliCheck(operation, None, supplied, "option_mode_not_allowed")
        if name in supplied:
            for condition in option_spec.get("forbidden_when", ()):
                if _condition_matches(condition, state_values):
                    return CliCheck(operation, None, supplied, "option_forbidden_in_state")
        required_when = option_spec.get("required_when")
        if required_when and _condition_matches(required_when, state_values) and name not in supplied:
            forbidden_here = any(
                _condition_matches(condition, state_values)
                for condition in option_spec.get("forbidden_when", ())
            )
            if not forbidden_here:
                return CliCheck(operation, None, supplied, "conditionally_required_option_missing")

    if operation == "wifi.connect":
        mode = state_values.get("mode", "dry_run")
    elif operation in {"wifi.manual", "google.verify"}:
        mode = "manual_report"
    else:
        mode = spec["modes"][0]
    if mode not in spec["modes"]:
        return CliCheck(operation, None, supplied, "mode_not_allowed")
    return CliCheck(operation, mode, state_values, None)


def expected_operation_rows(contract: ContractSnapshot) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for operation, spec in contract.operations.items():
        reasons = contract.operations_reasons[operation]
        states = contract.allowed_states(operation)
        rows.append({
            "cli": " ".join(spec["cli"]),
            "operation": operation,
            "modes": list(spec["modes"]),
            "options": spec["options"],
            "reasons": list(reasons),
            "allowed_states": sorted(states),
            "allowed_exit_codes": sorted(STATE_EXIT[state] for state in states),
        })
    return rows


def safe_token(value: str) -> bool:
    return bool(re.fullmatch(r"^[A-Za-z0-9_.:-]{1,80}$", value))
