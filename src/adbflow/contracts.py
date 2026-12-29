"""Typed facade for the single normative v2 contract."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4


CONTRACT_PATH = Path(__file__).with_name("contract_v2.json")
CONTRACT: dict[str, Any] = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
if (
    CONTRACT.get("schema_version") != "2.1"
    or CONTRACT.get("contract_id") != "adbflow-phase1-v2-hardened-r1"
):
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
Reason = Enum(
    "Reason",
    {name: name for name in CONTRACT["reason_definitions"]},
    module=__name__,
)
REASON_NAMES = frozenset(reason.value for reason in Reason)


def reason_state(reason: Reason | str) -> WorkflowState:
    code = reason.value if isinstance(reason, Reason) else reason
    return WorkflowState(CONTRACT["reason_definitions"][code]["state"])


def exit_code(reason: Reason | str) -> int:
    return EXIT_CODES[reason_state(reason)]


def reason_for_operation(operation: str) -> frozenset[Reason]:
    return frozenset(
        Reason(row["reason_code"])
        for row in CONTRACT["exit_catalog"]
        if row["operation"] == operation
    )


def reason_allowed(operation: str, reason: Reason | str) -> bool:
    code = reason.value if isinstance(reason, Reason) else reason
    return code in {item.value for item in reason_for_operation(operation)}


# Closed option grammar for the types named by the v2 operation table. These
# constants are code, not a second contract file. Scalar decisions never fall
# back to v1 behavior.
INPUT_OPTION_TYPES: dict[str, dict[str, Any]] = {
    "serial": {"kind": "string", "pattern": r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$"},
    "alias": {"kind": "string", "pattern": r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$"},
    "approval-ref": {"kind": "string", "pattern": r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$"},
    "device-ref": {"kind": "string", "pattern": r"^[0-9a-f]{64}$"},
    "intent-id": {"kind": "string", "pattern": r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"},
    "purpose": {"kind": "enum", "values": ["phase1-readonly", "phase1-open-wifi", "phase1-google-readonly", "phase1-acceptance"]},
    "ttl-minutes": {"kind": "integer", "minimum": 1, "maximum": 480},
    "lock-wait-ms": {"kind": "integer", "minimum": 0, "maximum": 5000},
    "security": {"kind": "enum", "values": ["open", "wpa2", "wpa3"]},
    "mode": {"kind": "enum", "values": ["dry_run", "apply"]},
    "wifi-human-report": {"kind": "enum", "values": ["waiting", "completed", "cancelled", "abnormal"]},
    "google-human-report": {"kind": "enum", "values": ["waiting", "completed", "cancelled", "risk_control", "wrong_account"]},
    "actions": {
        "kind": "comma-list", "values": ["check", "wifi_status", "wifi_open_apply", "wifi_protected_verify", "wifi_recover", "google_guide", "google_verify"],
        "separator": ",",
    },
    "ssid-stdin": {"kind": "valueless-switch"},
    "confirm-local-disposition": {"kind": "valueless-switch"},
}


@dataclass(frozen=True)
class Request:
    operation: str
    mode: str
    serial: str | None = None
    device_ref: str | None = None
    security: str | None = None
    human_report: str | None = None
    alias: str | None = None
    approval_ref: str | None = None
    ttl_minutes: int | None = None
    purpose: str | None = None
    actions: tuple[str, ...] = ()
    lock_wait_ms: int = 0
    intent_id: str | None = None
    confirm_local_disposition: bool = False
    target_ssid: str | None = None


@dataclass
class Outcome:
    operation: str
    mode: str
    reason: Reason
    device_ref: str | None = None
    device: dict[str, Any] | None = None
    write_dispatched: bool = False
    observed_transition: bool = False
    verified: bool | None = None
    verified_scope: str = "NONE"
    manual_action: dict[str, str] | None = None
    next_step: dict[str, Any] | None = None
    pending_intent_id: str | None = None
    observations: dict[str, Any] = field(default_factory=dict)
    data: dict[str, Any] = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: str(uuid4()))
    observed_at: str | None = None
    pending_effect: str | None = None
    catalog_id: str | None = None

    def envelope(self) -> dict[str, Any]:
        from .runtime_contract import validated_envelope

        return validated_envelope(self)
