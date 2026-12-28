"""Closed v2 CLI parser and single-JSON stdout writer."""

from __future__ import annotations

import getpass
import io
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, TextIO

from .clock import Clock, SystemClock
from .contracts import CONTRACT, Outcome, Reason, Request, allowed_verified, exit_code
from .redaction import masked_serial, opaque_alias, valid_open_ssid


class RequestError(Exception):
    """Fixed parse rejection; no argv text is stored."""


_UUID4 = (
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
_GRAMMAR: dict[str, dict[str, Any]] = {
    "serial": {"kind": "pattern", "pattern": r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$"},
    "alias": {"kind": "pattern", "pattern": r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$"},
    "approval-ref": {"kind": "pattern", "pattern": r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$"},
    "intent-id": {"kind": "pattern", "pattern": _UUID4},
    "purpose": {
        "kind": "enum",
        "values": CONTRACT["data_shapes"]["authorization"]["properties"]["purpose"]["enum"],
    },
    "ttl-minutes": {"kind": "integer", "minimum": 1, "maximum": 480},
    "lock-wait-ms": {"kind": "integer", "minimum": 0, "maximum": 5000},
    "security": {"kind": "enum", "values": ["open", "wpa2", "wpa3"]},
    "mode": {"kind": "enum", "values": ["dry_run", "apply"]},
    "wifi-human-report": {
        "kind": "enum",
        "values": ["waiting", "completed", "cancelled", "abnormal"],
    },
    "google-human-report": {
        "kind": "enum",
        "values": ["waiting", "completed", "cancelled", "wrong_account", "risk_control"],
    },
    "actions": {
        "kind": "comma-list",
        "values": CONTRACT["data_shapes"]["authorization"]["properties"]["actions"]["items"]["enum"],
    },
    "ssid-stdin": {"kind": "valueless-switch"},
    "confirm-local-disposition": {"kind": "valueless-switch"},
}


def _option_grammar(spec: dict[str, Any]) -> dict[str, Any]:
    grammar = _GRAMMAR.get(spec["type"])
    if grammar is None:
        raise RequestError()
    if "enum" in spec:
        grammar = dict(grammar)
        grammar["kind"] = "enum"
        grammar["values"] = spec["enum"]
    return grammar


def _parse_scalar(value: str, spec: dict[str, Any]) -> object:
    grammar = _option_grammar(spec)
    kind = grammar["kind"]
    if kind == "pattern":
        if re.fullmatch(grammar["pattern"], value) is None:
            raise RequestError()
        return value
    if kind == "integer":
        if re.fullmatch(r"\d{1,6}", value) is None:
            raise RequestError()
        number = int(value)
        if not (grammar["minimum"] <= number <= grammar["maximum"]):
            raise RequestError()
        return number
    if kind == "enum":
        if value not in grammar["values"]:
            raise RequestError()
        return value
    if kind == "comma-list":
        if not value or any(ch.isspace() for ch in value):
            raise RequestError()
        values = value.split(",")
        if any(not item for item in values) or len(set(values)) != len(values):
            raise RequestError()
        if any(item not in grammar["values"] for item in values):
            raise RequestError()
        return tuple(sorted(values))
    raise RequestError()


def _read_ssid(stdin: TextIO | io.BytesIO, stderr: TextIO) -> str:
    try:
        if hasattr(stdin, "isatty") and stdin.isatty():
            value = getpass.getpass("Target SSID (hidden input): ", stream=stderr)
        else:
            raw = stdin.readline(65)
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8", errors="strict")
            value = raw
    except Exception as exc:
        raise RequestError() from exc
    if value.endswith("\r\n"):
        value = value[:-2]
    elif value.endswith("\n") or value.endswith("\r"):
        value = value[:-1]
    if "\n" in value or "\r" in value or not valid_open_ssid(value):
        raise RequestError()
    return value


def _match_operation(argv: list[str]) -> tuple[str, int] | None:
    matches: list[tuple[int, str, int]] = []
    for operation, spec in CONTRACT["operations"].items():
        cli = spec["cli"]
        if len(argv) >= len(cli) and argv[: len(cli)] == cli:
            matches.append((len(cli), operation, len(cli)))
    if not matches:
        return None
    longest = max(item[0] for item in matches)
    winners = [item for item in matches if item[0] == longest]
    if len(winners) != 1:
        return None
    return winners[0][1], winners[0][2]


def parse_request(argv: list[str], stdin: TextIO | io.BytesIO, stderr: TextIO) -> Request:
    if not isinstance(argv, list) or any(not isinstance(item, str) for item in argv):
        raise RequestError()
    matched = _match_operation(argv)
    if matched is None:
        raise RequestError()
    operation, prefix = matched
    spec = CONTRACT["operations"][operation]
    option_specs = spec["options"]
    seen: dict[str, object] = {}
    index = prefix
    while index < len(argv):
        token = argv[index]
        if not token.startswith("--") or token.startswith("---") or "=" in token:
            raise RequestError()
        name = token[2:]
        if name not in option_specs or name in seen:
            raise RequestError()
        option = option_specs[name]
        kind = _option_grammar(option)["kind"]
        if kind == "valueless-switch":
            seen[name] = True
            index += 1
            continue
        if index + 1 >= len(argv) or argv[index + 1].startswith("--"):
            raise RequestError()
        seen[name] = _parse_scalar(argv[index + 1], option)
        index += 2

    for name, option in option_specs.items():
        if name not in seen and "default" in option:
            seen[name] = option["default"]
    for name, option in option_specs.items():
        if option["required"] and name not in seen:
            raise RequestError()
    mode = str(spec["modes"][0])
    if operation == "wifi.connect":
        mode = str(seen.get("mode", "dry_run"))

    def condition_matches(condition: object) -> bool:
        if isinstance(condition, dict):
            return all(seen.get(key) in values for key, values in condition.items())
        return False

    for name, option in option_specs.items():
        if "allowed_modes" in option and name in seen and mode not in option["allowed_modes"]:
            raise RequestError()
        forbidden = option.get("forbidden_when", [])
        is_forbidden = bool(
            forbidden and any(condition_matches(condition) for condition in forbidden)
        )
        if is_forbidden and name in seen:
            raise RequestError()
        required_when = option.get("required_when")
        if (
            required_when is not None
            and condition_matches(required_when)
            and not is_forbidden
            and name not in seen
        ):
            raise RequestError()

    target_ssid = _read_ssid(stdin, stderr) if "ssid-stdin" in seen else None
    report = seen.get("human-report")
    return Request(
        operation=operation,
        mode=mode,
        serial=seen.get("serial") if isinstance(seen.get("serial"), str) else None,
        security=seen.get("security") if isinstance(seen.get("security"), str) else None,
        human_report=report if isinstance(report, str) else None,
        alias=seen.get("alias") if isinstance(seen.get("alias"), str) else None,
        ttl_minutes=seen.get("ttl-minutes") if isinstance(seen.get("ttl-minutes"), int) else None,
        purpose=seen.get("purpose") if isinstance(seen.get("purpose"), str) else None,
        actions=seen.get("actions") if isinstance(seen.get("actions"), tuple) else (),
        lock_wait_ms=seen.get("lock-wait-ms") if isinstance(seen.get("lock-wait-ms"), int) else 0,
        approval_ref=seen.get("approval-ref") if isinstance(seen.get("approval-ref"), str) else None,
        intent_id=seen.get("intent-id") if isinstance(seen.get("intent-id"), str) else None,
        confirm_local_disposition=seen.get("confirm-local-disposition") is True,
        target_ssid=target_ssid,
    )


def _observed_at(clock: Clock) -> str:
    return clock.now().astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def rejection_outcome(clock: Clock) -> Outcome:
    return Outcome(
        operation="invalid_request",
        mode="invalid_request",
        reason=Reason.INVALID_REQUEST,
        device=None,
        write_dispatched=False,
        observed_transition=False,
        verified=None,
        verified_scope="NONE",
        observed_at=_observed_at(clock),
    )


def dry_run_outcome(request: Request, clock: Clock) -> Outcome:
    assert request.serial is not None
    return Outcome(
        operation="wifi.connect",
        mode="dry_run",
        reason=Reason.PLAN_ONLY,
        device={
            "alias": opaque_alias(request.serial),
            "masked_serial": masked_serial(request.serial),
            "transport": "usb",
            "model": None,
            "identity_verified": False,
        },
        write_dispatched=False,
        observed_transition=False,
        verified=None,
        verified_scope="PLAN_ONLY",
        observed_at=_observed_at(clock),
    )


def serialize_envelope(envelope: dict[str, Any]) -> str:
    return json.dumps(envelope, ensure_ascii=True, allow_nan=False, separators=(",", ":"))


@dataclass
class CLIContext:
    service: Any
    clock: Clock


def production_context() -> CLIContext:
    # Import late to keep parse-time rejection independent of all runtime dependencies.
    from .workflow import build_production_service

    clock = SystemClock()
    return CLIContext(service=build_production_service(clock=clock), clock=clock)


def _emit(outcome: Outcome, output_stream: TextIO) -> None:
    try:
        text = serialize_envelope(outcome.envelope())
    except Exception:
        # Only optional presentation fields are droppable; core facts come from fixed fields.
        text = serialize_envelope(outcome.envelope(include_optional=False))
    output_stream.write(text + "\n")
    output_stream.flush()


def run_cli(
    argv: list[str],
    *,
    context: CLIContext | None = None,
    stdin: TextIO | io.BytesIO | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    input_stream = stdin if stdin is not None else sys.stdin
    output_stream = stdout if stdout is not None else sys.stdout
    error_stream = stderr if stderr is not None else sys.stderr
    # Parse-time rejection must not build a service, touch state, or inspect ADB.
    rejection_clock = context.clock if context is not None else SystemClock()
    try:
        request = parse_request(argv, input_stream, error_stream)
    except RequestError:
        outcome = rejection_outcome(rejection_clock)
    else:
        if request.operation == "wifi.connect" and request.mode == "dry_run":
            outcome = dry_run_outcome(request, rejection_clock)
        else:
            runtime = context or production_context()
            try:
                outcome = runtime.service.execute(request)
            except Exception:
                # Fixed template only; no exception text, argv, environment, or raw output.
                outcome = Outcome(
                    operation=request.operation,
                    mode=request.mode,
                    reason=Reason.INTERNAL_ERROR,
                    device=None,
                    write_dispatched=False,
                    observed_transition=False,
                    verified=None,
                    verified_scope="NONE",
                    observed_at=_observed_at(runtime.clock),
                )
    _emit(outcome, output_stream)
    return exit_code(outcome.reason)


def main() -> int:
    return run_cli(sys.argv[1:])
