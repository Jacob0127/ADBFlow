"""Deterministic synthetic fixtures, fake clock, and injected ADB transport.

Only synthetic identifiers are used. Raw fixture serials and SSIDs stay in
transient process memory and are never copied into generated evidence.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

from adbflow.auth import AuthorizationStore
from adbflow.certified import CertifiedMatrix
from adbflow.cli import CLIContext, run_cli
from adbflow.clock import CancelToken, Clock
from adbflow.contracts import Request, exit_code, reason_state
from adbflow.locking import CanonicalLockManager
from adbflow.redaction import canonical_device_key
from adbflow.state import SecureStateRoot
from adbflow.transport import ResultStatus, TransportResult
from adbflow.workflow import AdbFlowService


# Clearly synthetic test values. Do not replace with real device identifiers.
SERIAL_A = "RT-SYNTH-A-7F3C2A"
SERIAL_B = "RT-SYNTH-B-91D4E8"
SSID_PRIMARY = "rt-open-alpha-7f3c"
SSID_SECONDARY = "rt-open-beta-91d4"
APPROVAL_REF_PRIMARY = "rt-ref-alpha"
APPROVAL_REF_SECONDARY = "rt-ref-beta"
INVALID_PLAIN_INTENT_ID = "not-a-uuid"
INVALID_TRAVERSAL_INTENT_ID = "../../rt-escape-7f3c"
ESCAPE_STEM = "rt-escape-7f3c"
UNKNOWN_INTENT_ID = "00000000-0000-4000-8000-000000000000"

ALL_ACTIONS = [
    "check",
    "wifi_status",
    "wifi_open_apply",
    "wifi_protected_verify",
    "wifi_recover",
    "google_guide",
    "google_verify",
]

FIXED_TIME = datetime(2026, 12, 28, 0, 0, tzinfo=timezone.utc)
FIXED_SEED_HEX = "0x1df61a00"
FIXED_SEED_INT = 0x1DF61A00

UUID4_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")


class FakeClock(Clock):
    """Deterministic wall and monotonic clock; no wall-clock sleeps are used."""

    def __init__(self, start: datetime | None = None) -> None:
        self._now = start or FIXED_TIME
        self._mono = 0.0
        self.sleep_calls: list[float] = []
        self.on_sleep: Callable[[float], None] | None = None

    def now(self) -> datetime:
        return self._now

    def monotonic(self) -> float:
        return self._mono

    def sleep(self, seconds: float) -> None:
        self.sleep_calls.append(seconds)
        self._mono += seconds
        self._now += timedelta(seconds=seconds)
        if self.on_sleep is not None:
            self.on_sleep(seconds)

    def advance(self, seconds: float) -> None:
        self._mono += seconds
        self._now += timedelta(seconds=seconds)


def ok(data: str | bytes = "") -> TransportResult:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return TransportResult(ResultStatus.EXITED, initiated=True, returncode=0, stdout=raw)


def transport_result(
    status: ResultStatus,
    *,
    initiated: bool,
    returncode: int | None = None,
    stdout: bytes = b"",
    permission: bool = False,
    stderr: bool = False,
) -> TransportResult:
    return TransportResult(
        status,
        initiated,
        returncode=returncode,
        stdout=stdout,
        permission_denied=permission,
        stderr_present=stderr,
    )


Handler = Callable[[str, tuple[str, ...], CancelToken], TransportResult]


def call_signature(serial: str, args: Sequence[str]) -> str:
    """Redacted transport call signature suitable for persisted evidence."""
    tokens: list[str] = []
    for item in args:
        if item == serial:
            if serial == SERIAL_A:
                tokens.append("<serial:A>")
            elif serial == SERIAL_B:
                tokens.append("<serial:B>")
            else:
                tokens.append("<serial>")
        elif item == SSID_PRIMARY:
            tokens.append("<ssid-primary>")
        elif item == SSID_SECONDARY:
            tokens.append("<ssid-secondary>")
        else:
            tokens.append(item)
    return " ".join(tokens)


class ScriptedTransport:
    """Fake ADB transport. The only state-changing target call is connect-network."""

    def __init__(
        self,
        *,
        role: str,
        journal_path: Path | None = None,
        on_before_call: Callable[[str, str, tuple[str, ...], bool], None] | None = None,
    ) -> None:
        self.role = role
        self.journal_path = journal_path
        self.on_before_call = on_before_call
        self.calls: list[tuple[str, tuple[str, ...]]] = []
        self.host_calls: list[tuple[str, ...]] = []
        self.device_calls: list[tuple[str, ...]] = []
        self._handlers: dict[str, list[TransportResult | Handler]] = {}
        self.default_handlers: dict[str, TransportResult | Handler] = {}
        self.verify_trust_error: Exception | None = None
        self.verify_count = 0

    def verify_trust(self) -> None:
        self.verify_count += 1
        if self.verify_trust_error is not None:
            raise self.verify_trust_error

    def on(self, args: Sequence[str] | str, response: TransportResult | Handler) -> "ScriptedTransport":
        key = args if isinstance(args, str) else " ".join(args)
        self._handlers.setdefault(key, []).append(response)
        return self

    def always(self, args: Sequence[str] | str, response: TransportResult | Handler) -> "ScriptedTransport":
        key = args if isinstance(args, str) else " ".join(args)
        self.default_handlers[key] = response
        return self

    def _execute(self, key: str, serial: str, args: tuple[str, ...], cancel: CancelToken) -> TransportResult:
        queue = self._handlers.get(key)
        response = queue.pop(0) if queue else self.default_handlers.get(key)
        if response is None:
            return TransportResult(ResultStatus.LAUNCH_ERROR, initiated=False)
        if callable(response):
            return response(serial, args, cancel)
        return response

    def run_host(self, args: Sequence[str], *, timeout_seconds: float, cancel: CancelToken, output_limit: int = 256 * 1024) -> TransportResult:
        items = tuple(args)
        self.host_calls.append(items)
        self.calls.append(("host", items))
        self._journal_call("host", "", ("host", *items), False)
        if self.on_before_call is not None:
            self.on_before_call("host", "", items, False)
        return self._execute(" ".join(items), "", items, cancel)

    def run_device(self, serial: str, args: Sequence[str], *, timeout_seconds: float, cancel: CancelToken, output_limit: int = 2 * 1024 * 1024) -> TransportResult:
        items = tuple(args)
        full = ("-s", serial, *items)
        is_mutation = "connect-network" in items
        self.device_calls.append(full)
        self.calls.append(("device", full))
        self._journal_call("device", serial, ("device", *full), is_mutation)
        if self.on_before_call is not None:
            self.on_before_call("device", serial, items, is_mutation)
        result = self._execute(" ".join(items), serial, items, cancel)
        if is_mutation:
            self._journal_mutation(serial, items, result)
        return result

    def _journal_mutation(self, serial: str, args: tuple[str, ...], result: TransportResult) -> None:
        if self.journal_path is None:
            return
        line = {
            "role": self.role,
            "signature": call_signature(serial, ("-s", serial, *args)),
            "initiated": bool(result.initiated),
            "status": result.status.value,
            "returncode": result.returncode,
        }
        payload = (json.dumps(line, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
        descriptor = os.open(self.journal_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0), 0o600)
        try:
            os.write(descriptor, payload)
        finally:
            os.close(descriptor)

    def _journal_call(self, kind: str, serial: str, items: tuple[str, ...], is_mutation: bool) -> None:
        if self.journal_path is None:
            return
        path = self.journal_path.with_name("transport-calls.jsonl")
        if kind == "host":
            signature = "host: " + " ".join(items[1:])
        else:
            signature = "device: " + call_signature(serial, items[1:])
        line = {
            "role": self.role,
            "kind": kind,
            "signature": signature,
            "mutation": bool(is_mutation),
        }
        payload = (json.dumps(line, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0), 0o600)
        try:
            os.write(descriptor, payload)
        finally:
            os.close(descriptor)

    def safe_call_order(self) -> list[str]:
        result: list[str] = []
        for kind, items in self.calls:
            if kind == "host":
                result.append("host: " + " ".join(items))
            else:
                serial = items[1]
                result.append("device: " + call_signature(serial, items))
        return result

    def mutation_signatures(self) -> list[str]:
        result: list[str] = []
        for full in self.device_calls:
            if "connect-network" in full:
                result.append(call_signature(full[1], full))
        return result


def disconnect_status_text() -> str:
    return (
        "Wifi is enabled\n"
        "WifiInfo: SSID: <unknown ssid>, Supplicant state: DISCONNECTED, IP: /0.0.0.0\n"
    )


def target_status_text(ssid: str) -> str:
    # BSSID/MAC/IP are synthetic transport-only values kept out of all evidence.
    return (
        "Wifi is enabled\n"
        f'WifiInfo: SSID: "{ssid}", BSSID: 02:00:00:00:00:01, MAC: 02:00:00:00:00:02, '
        "IP: /10.7.7.7, Supplicant state: COMPLETED\n"
    )


STATUS_ARGS = ("shell", "cmd", "wifi", "status")
MUTATION_KEY = "shell cmd wifi connect-network"


def configure_identity(
    transport: ScriptedTransport,
    *,
    sdk: str = "34",
    manufacturer: str = "LabOEM",
    model: str = "LabModel",
    product: str = "LabProduct",
    device: str = "labdev",
    uid: str = "2000",
) -> None:
    transport.always("get-state", ok("device\n"))
    transport.always(("shell", "id", "-u"), ok(uid + "\n"))
    transport.always(("shell", "getprop", "ro.build.version.sdk"), ok(sdk + "\n"))
    transport.always(("shell", "getprop", "ro.build.version.release"), ok("14\n"))
    transport.always(("shell", "getprop", "ro.product.manufacturer"), ok(manufacturer + "\n"))
    transport.always(("shell", "getprop", "ro.product.brand"), ok("Lab\n"))
    transport.always(("shell", "getprop", "ro.product.model"), ok(model + "\n"))
    transport.always(("shell", "getprop", "ro.product.name"), ok(product + "\n"))
    transport.always(("shell", "getprop", "ro.product.device"), ok(device + "\n"))


def configure_help_and_conflicts(transport: ScriptedTransport) -> None:
    transport.always(("shell", "cmd", "wifi", "help"), ok("status\nconnect-network <ssid> open|owe|wpa2|wpa3 [<passphrase>]\n"))
    transport.always(("shell", "settings", "get", "global", "airplane_mode_on"), ok("0\n"))
    transport.always(("shell", "settings", "get", "global", "http_proxy"), ok("null\n"))
    transport.always(("shell", "settings", "get", "global", "global_http_proxy_host"), ok("null\n"))
    transport.always(("shell", "dumpsys", "connectivity"), ok("NetworkAgentInfo transports: WIFI\n"))


def configure_status(transport: ScriptedTransport, items: Sequence[str]) -> None:
    for text in items:
        transport.on(STATUS_ARGS, ok(text))


def configure_connect_success(
    transport: ScriptedTransport,
    *,
    ssid: str = SSID_PRIMARY,
    mutation_result: TransportResult | None = None,
) -> None:
    configure_identity(transport)
    configure_help_and_conflicts(transport)
    configure_status(transport, [disconnect_status_text(), disconnect_status_text(), target_status_text(ssid), target_status_text(ssid)])
    transport.always(("shell", "cmd", "wifi", "connect-network", ssid, "open"), mutation_result or ok(""))


def configure_mutation_case(transport: ScriptedTransport, *, ssid: str = SSID_PRIMARY, mutation_result: TransportResult) -> None:
    configure_identity(transport)
    configure_help_and_conflicts(transport)
    configure_status(transport, [disconnect_status_text(), disconnect_status_text()])
    transport.always(("shell", "cmd", "wifi", "connect-network", ssid, "open"), mutation_result)


def configure_pending_not_satisfied(transport: ScriptedTransport, *, ssid: str = SSID_PRIMARY) -> None:
    configure_identity(transport)
    configure_status(transport, [disconnect_status_text(), disconnect_status_text()])
    transport.always(("shell", "cmd", "wifi", "connect-network", ssid, "open"), ok(""))


def configure_pending_satisfied(transport: ScriptedTransport, *, ssid: str = SSID_PRIMARY) -> None:
    configure_identity(transport)
    configure_status(transport, [target_status_text(ssid), target_status_text(ssid)])
    transport.always(("shell", "cmd", "wifi", "connect-network", ssid, "open"), ok(""))


def configure_host_inventory(transport: ScriptedTransport, *, serial: str = SERIAL_A) -> None:
    transport.always(("version",), ok("Android Debug Bridge version 1.0.41\nVersion 37.0.3-16887417\n"))
    inventory = (
        "List of devices attached\n"
        f"{serial}\tdevice product:LabProduct model:LabModel device:labdev transport_id:1\n"
    )
    transport.always(("devices", "-l"), ok(inventory))


def build_root(work: Path) -> SecureStateRoot:
    return SecureStateRoot(work / "state")


def build_service(state_root: SecureStateRoot, transport: ScriptedTransport, clock: FakeClock, cancel: CancelToken | None = None) -> AdbFlowService:
    matrix = CertifiedMatrix.for_tests([{"sdk": 34, "oem": "LabOEM"}])
    return AdbFlowService(
        transport=transport,
        clock=clock,
        state_root=state_root,
        certified=matrix,
        cancel=cancel or CancelToken(),
    )


def seed_authorization(
    state_root: SecureStateRoot,
    clock: FakeClock,
    *,
    serial: str = SERIAL_A,
    alias: str = "rt-device-a",
    ttl_minutes: int = 120,
    purpose: str = "phase1-acceptance",
    actions: list[str] | None = None,
) -> AuthorizationStore:
    store = AuthorizationStore(state_root)
    store.register(
        serial=serial,
        alias=alias,
        ttl_minutes=ttl_minutes,
        purpose=purpose,
        actions=list(actions or ALL_ACTIONS),
        observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"},
        now=clock.now(),
    )
    return store


def precreate_approval(store: AuthorizationStore, serial: str, ssid: str, ref: str, clock: FakeClock) -> None:
    result = store.approve_open(serial, ssid, ref, clock.now())
    if result is None:
        raise RuntimeError("fixture approval seed failed")


def run_cli_product(
    service: AdbFlowService,
    clock: FakeClock,
    argv: list[str],
    *,
    stdin_text: str = "",
) -> tuple[int, dict[str, Any], bool]:
    out, err = io.StringIO(), io.StringIO()
    code = run_cli(
        argv,
        context=CLIContext(service=service, clock=clock),
        stdin=io.StringIO(stdin_text),
        stdout=out,
        stderr=err,
    )
    text = out.getvalue().strip()
    envelope = json.loads(text) if text else {"unexpected_empty_stdout": True}
    return code, envelope, bool(err.getvalue())


def run_request(service: AdbFlowService, request: Request) -> tuple[int, dict[str, Any]]:
    outcome = service.execute(request)
    state = reason_state(outcome.reason).value
    return exit_code(outcome.reason), outcome.envelope() | {"_reason_state": state}


def pending_path(work: Path, serial: str) -> Path:
    return work / "state" / "intents" / f"{canonical_device_key(serial)}.json"


def auth_path(work: Path, serial: str) -> Path:
    return work / "state" / "auth" / f"{canonical_device_key(serial)}.json"


def read_json_file(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_bytes().decode("ascii"))
        return value if isinstance(value, dict) else None
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def sanitize_envelope(envelope: dict[str, Any]) -> dict[str, Any]:
    """Normalize volatile UUIDs/request IDs for reproducible evidence."""

    def walk(value: Any, key: str = "") -> Any:
        if isinstance(value, dict):
            return {item_key: walk(item_value, item_key) for item_key, item_value in sorted(value.items())}
        if isinstance(value, list):
            return [walk(item) for item in value]
        if isinstance(value, str):
            if key == "request_id":
                return "<request_id>"
            if value == INVALID_PLAIN_INTENT_ID or value == INVALID_TRAVERSAL_INTENT_ID:
                return "<invalid-intent-id>"
            if UUID4_RE.fullmatch(value):
                return "<uuid4>"
            return value
        return value

    return walk(envelope)


def has_synthetic_secret(value: Any) -> bool:
    text = json.dumps(value, ensure_ascii=True, sort_keys=True, default=str)
    for forbidden in (
        SERIAL_A,
        SERIAL_B,
        SSID_PRIMARY,
        SSID_SECONDARY,
        INVALID_PLAIN_INTENT_ID,
        INVALID_TRAVERSAL_INTENT_ID,
        "10.7.7.7",
        "SYNTHETIC_PASSWORD",
        "SYNTHETIC_TOKEN",
    ):
        if forbidden in text:
            return True
    return False


def canonical_key(serial: str) -> str:
    return canonical_device_key(serial)


def normalized_history(work: Path) -> list[str]:
    folder = work / "state" / "intent-history"
    if not folder.exists():
        return []
    normalized: list[str] = []
    for path in sorted(folder.iterdir(), key=lambda item: item.name):
        if not path.is_file():
            continue
        name = UUID_RE.sub("<uuid4>", path.name)
        if INVALID_PLAIN_INTENT_ID in name:
            name = name.replace(INVALID_PLAIN_INTENT_ID, "<invalid-intent-id>")
        if INVALID_TRAVERSAL_INTENT_ID in name:
            name = name.replace(INVALID_TRAVERSAL_INTENT_ID, "<invalid-intent-id>")
        normalized.append(name)
    return normalized


def intent_record_facts(record: dict[str, Any] | None) -> dict[str, Any]:
    if record is None:
        return {"exists": False}
    intent_id = record.get("intent_id")
    phase = record.get("phase")
    allowed_fields = {"schema_version", "canonical_device_key", "operation", "intent_id", "phase", "created_at"}
    return {
        "exists": True,
        "fields_allowed_only": set(record) == allowed_fields,
        "field_names_safe": sorted(name for name in record if name in allowed_fields),
        "unknown_field_count": len([name for name in record if name not in allowed_fields]),
        "schema_version": record.get("schema_version"),
        "operation": record.get("operation"),
        "phase": phase if phase in ("armed", "dispatched") else "<invalid-phase>",
        "intent_id_shape": "uuid4_lowercase" if isinstance(intent_id, str) and UUID4_RE.fullmatch(intent_id) else "invalid",
        "created_at_is_string": isinstance(record.get("created_at"), str),
    }


def auth_record_facts(record: dict[str, Any] | None) -> dict[str, Any]:
    if record is None:
        return {"exists": False}
    approvals = record.get("approved_open")
    refs: list[str] = []
    if isinstance(approvals, list):
        for item in approvals:
            if isinstance(item, dict) and isinstance(item.get("ref"), str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}", item["ref"]):
                refs.append(item["ref"])
    actions = record.get("actions")
    return {
        "exists": True,
        "revoked": record.get("revoked_at") is not None,
        "revoked_at_present": isinstance(record.get("revoked_at"), str),
        "actions": actions if isinstance(actions, list) and all(isinstance(item, str) for item in actions) else [],
        "approved_open_refs": sorted(refs),
        "approved_open_digest_count": len(approvals) if isinstance(approvals, list) else -1,
        "schema_version": record.get("schema_version"),
        "purpose": record.get("purpose") if isinstance(record.get("purpose"), str) else None,
        "not_timeprice": record.get("not_timeprice") is True,
    }


def raw_auth_is_revoked(work: Path, serial: str) -> bool:
    record = read_json_file(auth_path(work, serial))
    return bool(record and record.get("revoked_at") is not None)


def raw_pending_record(work: Path, serial: str) -> dict[str, Any] | None:
    return read_json_file(pending_path(work, serial))


def raw_intent_id(work: Path, serial: str) -> str | None:
    record = raw_pending_record(work, serial)
    value = record.get("intent_id") if record else None
    return value if isinstance(value, str) else None


def raw_pending_bytes(work: Path, serial: str) -> bytes:
    path = pending_path(work, serial)
    return path.read_bytes() if path.is_file() else b""


def lock_file_facts(work: Path, serial: str) -> dict[str, Any]:
    key = canonical_device_key(serial)
    folder = work / "state" / "locks"
    target = folder / f"{key}.lock"
    names = sorted(path.name for path in folder.iterdir()) if folder.exists() else []
    return {
        "canonical_lock_file_exists": target.exists(),
        "lock_files_observed": len(names),
        "all_lock_names_are_lowercase_sha256": all(re.fullmatch(r"[0-9a-f]{64}\.lock", name) is not None for name in names),
    }


def persisted_secret_scan(work: Path) -> dict[str, Any]:
    """Inventory-only scan; only booleans leave this process."""
    state = work / "state"
    pending_serial_hit = False
    pending_ssid_hit = False
    for folder_name in ("intents", "intent-history", "locks"):
        folder = state / folder_name
        if not folder.exists():
            continue
        for path in folder.iterdir():
            if not path.is_file():
                continue
            if path.name in (SERIAL_A, SERIAL_B) or SERIAL_A in path.name or SERIAL_B in path.name:
                pending_serial_hit = True
            data = path.read_bytes()
            for value in (SERIAL_A.encode("ascii"), SERIAL_B.encode("ascii")):
                if value in data:
                    pending_serial_hit = True
            for value in (SSID_PRIMARY.encode("ascii"), SSID_SECONDARY.encode("ascii")):
                if value in data:
                    pending_ssid_hit = True
    auth_ssid_hit = False
    auth_folder = state / "auth"
    if auth_folder.exists():
        for path in auth_folder.iterdir():
            if not path.is_file():
                continue
            data = path.read_bytes()
            for value in (SSID_PRIMARY.encode("ascii"), SSID_SECONDARY.encode("ascii")):
                if value in data:
                    auth_ssid_hit = True
    return {
        "raw_serial_in_intent_or_history": pending_serial_hit,
        "raw_ssid_in_pending_history_or_auth": pending_ssid_hit or auth_ssid_hit,
        "auth_metadata_present": any(path.suffix in (".json", ".key") for path in auth_folder.iterdir()) if auth_folder.exists() else False,
    }


def normalize_uuid_pattern(value: str) -> str:
    return UUID_RE.sub("<uuid4>", value)

