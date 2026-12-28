"""Loader and typed facade for the single normative contract_v1.json."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4


CONTRACT_PATH = Path(__file__).with_name("contract_v1.json")
CONTRACT: dict[str, Any] = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
if CONTRACT.get("schema_version") != "1.0":
    raise RuntimeError("unexpected contract version")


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
Reason = Enum("Reason", {name: name for name in CONTRACT["reasons"]})
REASON_NAMES = frozenset(reason.value for reason in Reason)


def reason_state(reason: Reason | str) -> WorkflowState:
    code = reason.value if isinstance(reason, Reason) else reason
    return WorkflowState(CONTRACT["reasons"][code]["state"])


def exit_code(reason: Reason | str) -> int:
    return EXIT_CODES[reason_state(reason)]


def reason_allowed(operation: str, reason: Reason | str) -> bool:
    code = reason.value if isinstance(reason, Reason) else reason
    return code in CONTRACT["operations_reasons"][operation]


@dataclass(frozen=True)
class Request:
    operation: str
    mode: str
    serial: str | None = None
    security: str | None = None
    human_report: str | None = None
    alias: str | None = None
    ttl_minutes: int | None = None
    purpose: str | None = None
    actions: tuple[str, ...] = ()
    lock_wait_ms: int = 0
    approval_ref: str | None = None
    intent_id: str | None = None
    confirm_local_disposition: bool = False
    # Raw SSID is accepted only from stdin and retained only in this in-memory request.
    target_ssid: str | None = None


@dataclass
class Outcome:
    operation: str
    mode: str
    reason: Reason
    device: dict[str, Any] | None = None
    write_dispatched: bool = False
    observed_transition: bool = False
    verified: bool | None = False
    verified_scope: str = "NONE"
    manual_action: dict[str, str] | None = None
    next_step: dict[str, Any] | None = None
    observations: dict[str, Any] = field(default_factory=dict)
    data: dict[str, Any] = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: str(uuid4()))
    observed_at: str | None = None

    def envelope(self) -> dict[str, Any]:
        code = self.reason.value
        state = reason_state(self.reason)
        error = None
        if state in (WorkflowState.BLOCKED, WorkflowState.FAIL):
            error = {
                "code": code,
                "sanitized_message": CONTRACT["reasons"][code]["message"],
            }
        return {
            "schema_version": "1.0",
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
            "observations": self.observations,
            "data": self.data,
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

