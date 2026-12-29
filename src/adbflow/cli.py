"""Closed-contract CLI parser and single-JSON stdout writer."""

from __future__ import annotations

import getpass
import io
import json
import re
import signal
import sys
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Any, TextIO
from uuid import uuid4

from .clock import Clock, SystemClock
from .contracts import CONTRACT, INPUT_OPTION_TYPES, Outcome, Reason, Request, exit_code
from .runtime_contract import fixed_diagnostics, validate_envelope_dict
from .redaction import valid_open_ssid


class RequestError(Exception):
    """Fixed parse rejection; no argv text is stored."""


_INTERNAL_MESSAGE_JSON = json.dumps(
    CONTRACT["reason_definitions"]["INTERNAL_ERROR"]["message"], ensure_ascii=True
)
_CANCEL_OPERATIONS = frozenset(
    CONTRACT["reachability_freeze"]["USER_CANCELLED"]["operations"]
)


def _option_type(name: str, spec: dict[str, Any]) -> dict[str, Any]:
    base = INPUT_OPTION_TYPES[spec["type"]]
    if "enum" in spec:
        base = dict(base)
        base["values"] = spec["enum"]
    return base


def _parse_scalar(value: str, spec: dict[str, Any]) -> object:
    kind = _option_type("", spec)["kind"]
    if kind == "string":
        if re.fullmatch(_option_type("", spec)["pattern"], value) is None:
            raise RequestError()
        return value
    if kind == "integer":
        if re.fullmatch(r"\d{1,6}", value) is None:
            raise RequestError()
        number = int(value)
        if not (_option_type("", spec)["minimum"] <= number <= _option_type("", spec)["maximum"]):
            raise RequestError()
        return number
    if kind == "enum":
        if value not in _option_type("", spec)["values"]:
            raise RequestError()
        return value
    if kind == "comma-list":
        if not value or any(ch.isspace() for ch in value):
            raise RequestError()
        values = value.split(INPUT_OPTION_TYPES[spec["type"]]["separator"])
        if any(not item for item in values) or len(set(values)) != len(values):
            raise RequestError()
        allowed = _option_type("", spec)["values"]
        if any(item not in allowed for item in values):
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
        if len(argv) >= len(cli) and argv[:len(cli)] == cli:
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
        kind = _option_type(name, option)["kind"]
        if kind == "valueless-switch":
            seen[name] = True
            index += 1
            continue
        if index + 1 >= len(argv) or argv[index + 1].startswith("--"):
            raise RequestError()
        seen[name] = _parse_scalar(argv[index + 1], option)
        index += 2

    # Defaults first, then required/conditional validation against the final mode and values.
    for name, option in option_specs.items():
        if name not in seen and "default" in option:
            seen[name] = option["default"]
    for name, option in option_specs.items():
        if option["required"] and name not in seen:
            raise RequestError()
    mode = "dry_run" if operation == "wifi.connect" and "mode" not in seen else str(spec["modes"][0])
    if operation == "wifi.connect":
        mode = str(seen["mode"])

    def condition_matches(condition: object) -> bool:
        if isinstance(condition, dict):
            return all(seen.get(key) in values for key, values in condition.items())
        return False

    for name, option in option_specs.items():
        if "allowed_modes" in option and name in seen and mode not in option["allowed_modes"]:
            raise RequestError()
        forbidden = option.get("forbidden_when", [])
        is_forbidden = bool(forbidden and any(condition_matches(condition) for condition in forbidden))
        if is_forbidden and name in seen:
            raise RequestError()
        required_when = option.get("required_when")
        if required_when is not None and condition_matches(required_when) and not is_forbidden and name not in seen:
            raise RequestError()

    target_ssid = _read_ssid(stdin, stderr) if "ssid-stdin" in seen else None
    report = seen.get("human-report")
    return Request(
        operation=operation,
        mode=mode,
        serial=seen.get("serial") if isinstance(seen.get("serial"), str) else None,
        device_ref=seen.get("device-ref") if isinstance(seen.get("device-ref"), str) else None,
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
        observations=fixed_diagnostics(),
        observed_at=clock.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
    )


def dry_run_outcome(request: Request, clock: Clock) -> Outcome:
    assert request.serial is not None
    return Outcome(
        operation="wifi.connect",
        mode="dry_run",
        reason=Reason.PLAN_ONLY,
        device=None,
        verified=None,
        verified_scope="PLAN_ONLY",
        observations=fixed_diagnostics(),
        observed_at=clock.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
    )


def serialize_envelope(envelope: dict[str, Any]) -> str:
    validate_envelope_dict(envelope)
    return json.dumps(envelope, ensure_ascii=True, allow_nan=False, separators=(",", ":"))


def _encode_validated(envelope: dict[str, Any]) -> str:
    validate_envelope_dict(envelope)
    return json.dumps(envelope, ensure_ascii=True, allow_nan=False, sort_keys=False, separators=(",", ":"))


def _literal_internal_failure(clock: Clock, operation: object, mode: object) -> str:
    """Last-resort fixed JSON bytes that do not call any replaceable validator."""
    if (
        isinstance(operation, str) and operation in CONTRACT["operations"]
        and isinstance(mode, str) and mode in CONTRACT["operations"][operation]["modes"]
    ):
        state, reason, error = (
            "FAIL",
            "INTERNAL_ERROR",
            '{"code":"INTERNAL_ERROR","sanitized_message":' + _INTERNAL_MESSAGE_JSON + "}",
        )
    else:
        operation, mode = "invalid_request", "invalid_request"
        state, reason, error = "NOT_RUN", "INVALID_REQUEST", "null"
    return (
        '{"schema_version":"2.1","contract_id":"adbflow-phase1-v2-hardened-r1",'
        + '"request_id":"' + str(uuid4()) + '",'
        + '"operation":"' + operation + '",'
        + '"mode":"' + mode + '",'
        + '"device_ref":null,"device":null,"state":"' + state + '","ok":false,'
        + '"write_dispatched":false,"observed_transition":false,"verified":null,'
        + '"verified_scope":"NONE","reason_code":"' + reason + '",'
        + '"error":' + error + ',"manual_action":null,"next":null,'
        + '"observations":{"state_commit_failed":true,"lock_release_failed":false,'
        + '"lock_ownership_lost":false,"transport_calls":0,"device_read_calls":0,'
        + '"write_start_calls":0,"authorization_check_performed":false,'
        + '"local_disposition_confirmed":false},"pending_intent_id":null,"data":{},'
        + '"observed_at":"' + clock.now().strftime("%Y-%m-%dT%H:%M:%SZ") + '"}'
    )


def _final_json_bytes(outcome: Outcome, clock: Clock) -> tuple[str, int]:
    try:
        envelope = outcome.envelope()
        return serialize_envelope(envelope), exit_code(envelope["reason_code"])
    except Exception:
        fallback = Outcome(
            operation=outcome.operation,
            mode=outcome.mode,
            reason=Reason.INTERNAL_ERROR,
            device=None,
            write_dispatched=False,
            observed_transition=False,
            verified=None,
            verified_scope="NONE",
            observations=fixed_diagnostics(state_commit_failed=True),
            observed_at=clock.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        try:
            envelope = fallback.envelope()
            return _encode_validated(envelope), exit_code(Reason.INTERNAL_ERROR)
        except Exception:
            return _literal_internal_failure(clock, outcome.operation, outcome.mode), exit_code(Reason.INTERNAL_ERROR)


@dataclass
class CLIContext:
    service: Any
    clock: Clock


@contextmanager
def _cooperative_cancel_signals(service: Any) -> Any:
    """Map real terminal cancellation signals to the service's cooperative token."""
    cancel = getattr(service, "cancel", None)
    installed: list[tuple[int, Any]] = []
    if (
        cancel is not None
        and callable(getattr(cancel, "cancel", None))
        and threading.current_thread() is threading.main_thread()
    ):
        names = ["SIGINT", "SIGTERM"]
        if hasattr(signal, "SIGBREAK"):
            names.append("SIGBREAK")
        for name in names:
            number = getattr(signal, name, None)
            if number is None:
                continue
            def request_cancel(_signum: int, _frame: object, token: Any = cancel) -> None:
                token.cancel()
            try:
                previous = signal.getsignal(number)
                signal.signal(number, request_cancel)
                installed.append((number, previous))
            except (ValueError, OSError):
                continue
    try:
        yield
    finally:
        for number, previous in reversed(installed):
            try:
                signal.signal(number, previous)
            except (ValueError, OSError):
                pass


def production_context() -> CLIContext:
    # Import late to keep parse-time rejection independent of all runtime dependencies.
    from .workflow import build_production_service
    clock = SystemClock()
    return CLIContext(service=build_production_service(clock=clock), clock=clock)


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
    request: Request | None = None
    try:
        request = parse_request(argv, input_stream, error_stream)
    except RequestError:
        outcome = rejection_outcome(rejection_clock)
    except KeyboardInterrupt:
        outcome = rejection_outcome(rejection_clock)
    else:
        if request.operation == "wifi.connect" and request.mode == "dry_run":
            outcome = dry_run_outcome(request, rejection_clock)
        else:
            runtime = context or production_context()
            try:
                with _cooperative_cancel_signals(runtime.service):
                    outcome = runtime.service.execute(request)
            except KeyboardInterrupt:
                outcome = Outcome(
                    operation=request.operation,
                    mode=request.mode,
                    reason=(
                        Reason.USER_CANCELLED
                        if request.operation in _CANCEL_OPERATIONS
                        else Reason.INTERNAL_ERROR
                    ),
                    device=None,
                    write_dispatched=False,
                    observed_transition=False,
                    verified=None,
                    verified_scope="NONE",
                    observations=fixed_diagnostics(),
                    observed_at=runtime.clock.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
                )
            except Exception:
                # Fixed template only; no exception text, argv, environment, or raw output is printed.
                outcome = Outcome(
                    operation=request.operation,
                    mode=request.mode,
                    reason=Reason.INTERNAL_ERROR,
                    device=None,
                    write_dispatched=False,
                    observed_transition=False,
                    verified=None,
                    verified_scope="NONE",
                    observations=fixed_diagnostics(state_commit_failed=True),
                    observed_at=runtime.clock.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
                )
    line, returncode = _final_json_bytes(outcome, rejection_clock)
    output_stream.write(line + "\n")
    output_stream.flush()
    return returncode


def main() -> int:
    return run_cli(sys.argv[1:])

