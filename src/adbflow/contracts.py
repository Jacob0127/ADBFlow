"""Loader and typed facade for the single normative contract_v2.json."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4


CONTRACT_PATH = Path(__file__).with_name("contract_v2.json")
CONTRACT: dict[str, Any] = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
if CONTRACT.get("schema_version") != "2.0":
    raise RuntimeError("unexpected contract version")


UUID4_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)


class WorkflowState(str, Enum):
    PASS = "PASS"
    MANUAL_REQUIRED = "MANUAL_REQUIRED"
    BLOCKED = "BLOCKED"
    FAIL = "FAIL"
    NOT_RUN = "NOT_RUN"


EXIT_CODES: dict[WorkflowState, int] = {
    WorkflowState(name): int(code) for name, code in CONTRACT["state_exit"].items()
}
MODES = frozenset(CONTRACT["modes"])
OPERATIONS = frozenset(CONTRACT["operations"])
Reason = Enum("Reason", {name: name for name in CONTRACT["reason_definitions"]})
REASON_NAMES = frozenset(reason.value for reason in Reason)


def _operation_reasons() -> dict[str, frozenset[str]]:
    result: dict[str, set[str]] = {name: set() for name in OPERATIONS}
    for row in CONTRACT["exit_catalog"]:
        operation = row["operation"]
        if operation in result:
            result[operation].add(row["reason_code"])
    return {name: frozenset(codes) for name, codes in result.items()}


OPERATION_REASONS = _operation_reasons()
# Read-only convenience projections of the same frozen JSON; the file is never rewritten.
CONTRACT["reasons"] = CONTRACT["reason_definitions"]
CONTRACT["operations_reasons"] = OPERATION_REASONS


def reason_label(reason: Reason | str) -> str:
    return reason.value if isinstance(reason, Reason) else reason


def reason_state(reason: Reason | str) -> WorkflowState:
    code = reason_label(reason)
    return WorkflowState(CONTRACT["reason_definitions"][code]["state"])


def exit_code(reason: Reason | str) -> int:
    return EXIT_CODES[reason_state(reason)]


def allowed_verified(reason: Reason | str) -> tuple[bool | None, ...]:
    code = reason_label(reason)
    return tuple(CONTRACT["reason_definitions"][code]["allowed_verified"])


def default_verified(reason: Reason | str) -> bool | None:
    allowed = allowed_verified(reason)
    return allowed[0] if len(allowed) == 1 else None


def reason_allowed(operation: str, reason: Reason | str) -> bool:
    code = reason_label(reason)
    return code in OPERATION_REASONS.get(operation, frozenset())


def new_request_id() -> str:
    value = str(uuid4())
    if re.fullmatch(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
        value,
    ) is None:
        raise RuntimeError("request id generator is not canonical UUIDv4")
    return value


@dataclass(frozen=True)
class Request:
    operation: str
    mode: str
    serial: str | None = None
    security: str | None = None
    alias: str | None = None
    ttl_minutes: int | None = None
    purpose: str | None = None
    actions: tuple[str, ...] = ()
    lock_wait_ms: int = 0
    human_report: str | None = None
    approval_ref: str | None = None
    intent_id: str | None = None
    confirm_local_disposition: bool = False
    # Raw target input is accepted only from stdin and retained only in this in-memory request.
    target_ssid: str | None = None


@dataclass
class Outcome:
    operation: str
    mode: str
    reason: Reason
    device: dict[str, Any] | None = None
    write_dispatched: bool = False
    observed_transition: bool = False
    verified: bool | None = None
    verified_scope: str = "NONE"
    manual_action: dict[str, str] | None = None
    next_step: dict[str, Any] | None = None
    observations: dict[str, Any] = field(default_factory=dict)
    data: dict[str, Any] = field(default_factory=dict)
    request_id: str = field(default_factory=new_request_id)
    observed_at: str | None = None
    pending_intent_id: str | None = None

    def envelope(self, *, include_optional: bool = True) -> dict[str, Any]:
        code = self.reason.value
        state = reason_state(self.reason)
        error = None
        if state in (WorkflowState.BLOCKED, WorkflowState.FAIL):
            error = {
                "code": code,
                "sanitized_message": CONTRACT["reason_definitions"][code]["message"],
            }
        return {
            "schema_version": CONTRACT["schema_version"],
            "contract_id": CONTRACT["contract_id"],
            "request_id": self.request_id,
            "operation": self.operation,
            "mode": self.mode,
            "device": self.device,
            "state": state.value,
            "ok": state is WorkflowState.PASS,
            "write_dispatched": bool(self.write_dispatched),
            "observed_transition": bool(self.observed_transition),
            "verified": self.verified,
            "verified_scope": self.verified_scope,
            "reason_code": code,
            "error": error,
            "manual_action": self.manual_action,
            "next": self.next_step,
            "observations": self.observations if include_optional else {},
            "pending_intent_id": self.pending_intent_id,
            "data": self.data if include_optional else {},
            "observed_at": self.observed_at,
        }


def manual_action(checkpoint: str, instructions_ref: str, resume_command: str) -> dict[str, str]:
    return {
        "checkpoint": checkpoint,
        "instructions_ref": instructions_ref,
        "resume_command": resume_command,
    }


def next_step(action: str, reason: str) -> dict[str, Any]:
    return {"action": action, "reason_code": reason, "automatic": False}
