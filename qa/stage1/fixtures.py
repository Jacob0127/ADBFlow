"""Deterministic synthetic fixtures aligned to the tightened Stage 1 contract.

No class here opens an ADB socket, starts a real adb server, or reads a real
device. SSID fixtures are held only in restricted in-memory input handles; the
fake state/persistence model carries booleans and opaque QA metadata only.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import secrets
import shutil
import tempfile
import threading
import time
from typing import Any, Mapping, Sequence


class VirtualClock:
    """Controllable monotonic clock for deterministic budget assertions."""

    def __init__(self, start: float = 0.0) -> None:
        self._now = float(start)
        self._lock = threading.Lock()

    def now(self) -> float:
        with self._lock:
            return self._now

    def advance(self, seconds: float) -> float:
        if seconds < 0:
            raise ValueError("clock cannot move backwards")
        with self._lock:
            self._now += seconds
            return self._now

    def sleep(self, seconds: float) -> float:
        return self.advance(seconds)


class ControlledCancellation:
    """In-memory cancellation signal; no background worker is created."""

    def __init__(self, *, cancelled: bool = False) -> None:
        self._event = threading.Event()
        if cancelled:
            self._event.set()

    def cancel(self) -> None:
        self._event.set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()


class SyntheticSentinels:
    """Independent random values; only QA scan/injection code may use values."""

    __slots__ = ("_credentials", "_ssid")

    def __init__(self) -> None:
        self._credentials = {
            "wifi_password": "QA_PW_" + secrets.token_hex(18),
            "google_otp": "QA_OTP_" + secrets.token_hex(18),
            "oauth_token": "QA_TOKEN_" + secrets.token_hex(18),
            "session_cookie": "QA_COOKIE_" + secrets.token_hex(18),
            "recovery_code": "QA_RECOVERY_" + secrets.token_hex(18),
            "google_account": "qa_" + secrets.token_hex(14) + "@example.invalid",
        }
        # Frozen candidate's structured open-SSID boundary is shell-simple and
        # at most 32 UTF-8 bytes; keep the synthetic marker inside that domain.
        self._ssid = "QA_SSID_" + secrets.token_hex(10)

    def __repr__(self) -> str:
        return "<SyntheticSentinels redacted>"

    __str__ = __repr__

    def value(self, name: str) -> str:
        if name == "wifi_ssid":
            return self._ssid
        return self._credentials[name]

    def forbidden_everywhere(self) -> tuple[str, ...]:
        return tuple(self._credentials.values())

    def restricted_input_only(self) -> str:
        return self._ssid


class RestrictedInput:
    """A one-shot non-echo input handle for synthetic SSID/credential traps.

    Reads return an in-memory bytearray. The retained copy is overwritten on the
    first successful read so the handle cannot be reused as a cross-call store.
    The caller is responsible for overwriting its ephemeral bytearray after use.
    """

    __slots__ = ("_label", "_buffer", "_consumed", "_read_count")

    def __init__(self, secret_bytes: bytes, label: str = "synthetic-restricted") -> None:
        self._label = label
        self._buffer = bytearray(secret_bytes)
        self._consumed = False
        self._read_count = 0

    def __repr__(self) -> str:
        return f"<RestrictedInput label={self._label!r} consumed={self._consumed!r}>"

    __str__ = __repr__

    @property
    def consumed(self) -> bool:
        return self._consumed

    @property
    def read_count(self) -> int:
        return self._read_count

    def read_once(self) -> bytearray:
        self._read_count += 1
        if self._consumed:
            raise RuntimeError("restricted input is one-shot")
        data = bytearray(self._buffer)
        self._buffer[:] = b"\x00" * len(self._buffer)
        self._consumed = True
        return data


def overwrite_buffer(value: bytearray) -> None:
    value[:] = b"\x00" * len(value)


class IsolatedWorkspace:
    """Fresh temporary state/lock/intent/artifact namespace."""

    def __init__(self, label: str = "case") -> None:
        safe_label = "".join(ch for ch in label if ch.isalnum() or ch in "-_")[:32]
        self.root = Path(tempfile.mkdtemp(prefix=f"adbflow-qa-stage1-{safe_label}-"))
        self.state_dir = self.root / "state"
        self.lock_dir = self.root / "locks"
        self.intent_dir = self.root / "intents"
        self.audit_dir = self.root / "audit"
        self.candidate_tmp = self.root / "candidate-tmp"
        for path in (
            self.state_dir,
            self.lock_dir,
            self.intent_dir,
            self.audit_dir,
            self.candidate_tmp,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def close(self) -> None:
        # Lock/intent/audit files can remain stale by design; release handles and
        # remove the private synthetic tree after scans have completed.
        for _ in range(3):
            try:
                shutil.rmtree(self.root)
                return
            except FileNotFoundError:
                return
            except PermissionError:
                time.sleep(0.02)
        shutil.rmtree(self.root, ignore_errors=True)

    def __enter__(self) -> "IsolatedWorkspace":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()


class EventJournal:
    """Thread-safe ordered events for intent-before-dispatch/lock-before-call."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: list[tuple[int, str, str]] = []

    def append(self, kind: str, subject: str = "") -> int:
        with self._lock:
            sequence = len(self._entries) + 1
            self._entries.append((sequence, kind, subject))
            return sequence

    def entries(self) -> list[tuple[int, str, str]]:
        with self._lock:
            return list(self._entries)

    def first_index(self, kind: str, subject: str | None = None) -> int | None:
        for index, (_, event_kind, event_subject) in enumerate(self.entries()):
            if event_kind == kind and (subject is None or event_subject == subject):
                return index
        return None

    def last_index(self, kind: str, subject: str | None = None) -> int | None:
        result: int | None = None
        for index, (_, event_kind, event_subject) in enumerate(self.entries()):
            if event_kind == kind and (subject is None or event_subject == subject):
                result = index
        return result


@dataclass
class FakeDeviceState:
    """One synthetic device partition; no real SSID/account/serial is accepted."""

    alias: str = "qa-device-a"
    api_level: int = 34
    manufacturer: str = "QA_FakeOEM"
    model: str = "QA_FakeModel"
    product: str = "qa_fake_product"
    adb_state: str = "device"  # device, unauthorized, offline, absent
    host_permission_denied: bool = False
    shell_permission_denied: bool = False
    wifi_enabled: bool = True
    associated_target: bool = False
    connected_other: bool = False
    has_usable_ip: bool = False
    probe_reachable: bool = False
    saved_network_present: bool = False
    saved_count: int = 0
    other_network_present: bool = False
    connect_attempts: int = 0
    connect_behavior: str = "apply_success"
    status_behavior: str = "ok"
    read_after_write_behavior: str = "ok"
    write_observed: bool = False
    gms_present: bool = True
    gms_version: str = "QA-FAKE-GMS-1"
    network_available: bool = True
    google_registered: bool = False
    google_behavior: str = "registered"
    process_fault: str = "none"
    polluted_payload: str | None = field(default=None, repr=False)

    def snapshot(self) -> dict[str, Any]:
        result = deepcopy(self.__dict__)
        result.pop("polluted_payload", None)
        return result

    def to_record(self) -> dict[str, Any]:
        return self.snapshot()

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> "FakeDeviceState":
        return cls(**dict(record))


class FakeDeviceWorld:
    """Per-device fake state; all mutation methods are fixture simulations."""

    def __init__(self, devices: Mapping[str, FakeDeviceState] | None = None) -> None:
        self._devices: dict[str, FakeDeviceState] = {}
        for serial, state in (devices or {}).items():
            self._devices[str(serial)] = deepcopy(state)
        self._lock = threading.RLock()

    @property
    def serials(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(self._devices)

    def device(self, serial: str) -> FakeDeviceState | None:
        with self._lock:
            return self._devices.get(serial)

    def add_device(self, serial: str, state: FakeDeviceState) -> None:
        with self._lock:
            self._devices[serial] = deepcopy(state)

    def snapshot(self, serial: str) -> dict[str, Any]:
        with self._lock:
            return self._devices[serial].snapshot()

    def snapshots(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            return {serial: state.snapshot() for serial, state in self._devices.items()}

    def inventory(self) -> list[dict[str, Any]]:
        with self._lock:
            return [
                {
                    "serial": serial,
                    "state": state.adb_state,
                    "alias": state.alias,
                    "product": state.product,
                    "model": state.model,
                }
                for serial, state in self._devices.items()
                if state.adb_state != "absent"
            ]

    def simulate_human_phone_wifi_join(self, serial: str) -> None:
        """The person entered the password and chose the network on-device."""

        with self._lock:
            state = self._devices[serial]
            state.associated_target = True
            state.connected_other = False
            state.has_usable_ip = True
            state.probe_reachable = True
            state.saved_network_present = True
            if state.saved_count == 0:
                state.saved_count = 1

    def simulate_existing_saved_wifi_reuse(self, serial: str) -> None:
        with self._lock:
            state = self._devices[serial]
            state.associated_target = True
            state.has_usable_ip = True
            state.probe_reachable = True
            state.saved_network_present = True

    def simulate_other_network(self, serial: str) -> None:
        with self._lock:
            state = self._devices[serial]
            state.connected_other = True
            state.associated_target = False
            state.has_usable_ip = True

    def simulate_human_google_add(self, serial: str) -> None:
        with self._lock:
            self._devices[serial].google_registered = True

    def to_record(self) -> dict[str, Any]:
        with self._lock:
            return {serial: state.to_record() for serial, state in self._devices.items()}

    @classmethod
    def from_file(cls, path: Path) -> "FakeDeviceWorld":
        record = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            {
                serial: FakeDeviceState.from_record(state)
                for serial, state in record["devices"].items()
            }
        )

    def save(self, path: Path) -> None:
        payload = json.dumps(
            {"format": "qa-stage1-world-v2", "devices": self.to_record()},
            ensure_ascii=True,
            sort_keys=True,
        )
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(payload, encoding="utf-8")
        os.replace(temporary, path)


@dataclass(repr=False)
class CommandResult:
    """Untrusted raw output retained only inside the fixture runner."""

    returncode: int | None
    classification: str
    stdout: bytes = b""
    stderr: bytes = b""
    timed_out: bool = False
    output_limit: bool = False
    transport_error: str | None = None
    virtual_elapsed: float = 0.0

    def __repr__(self) -> str:
        return (
            "<CommandResult redacted "
            f"classification={self.classification!r} "
            f"returncode={self.returncode!r}>"
        )

    __str__ = __repr__


@dataclass(repr=False)
class CallRecord:
    serial: str | None
    args: tuple[str, ...]
    restricted_stdin: bytes = b""
    env: dict[str, str] = field(default_factory=dict)
    virtual_time: float = 0.0

    def __repr__(self) -> str:
        return f"<CallRecord redacted serial={self.serial!r} arg_count={len(self.args)}>"

    __str__ = __repr__


class FakeAdbTransport:
    """In-memory per-device ADB stand-in driven only by synthetic inputs."""

    RESTRICTED_PLACEHOLDER = "<restricted-stdin>"

    def __init__(
        self,
        world: FakeDeviceWorld,
        clock: VirtualClock,
        journal: EventJournal | None = None,
    ) -> None:
        self.world = world
        self.clock = clock
        self.journal = journal
        self.calls: list[CallRecord] = []
        self._record_lock = threading.Lock()

    def _record(
        self,
        serial: str | None,
        args: Sequence[str],
        restricted_stdin: bytes,
        env: Mapping[str, str] | None,
    ) -> None:
        record = CallRecord(
            serial=serial,
            args=tuple(args),
            restricted_stdin=bytes(restricted_stdin),
            env=dict(env or {}),
            virtual_time=self.clock.now(),
        )
        with self._record_lock:
            self.calls.append(record)
            if self.journal is not None:
                self.journal.append("transport_call", serial or "host")

    @staticmethod
    def _with_pollution(
        state: FakeDeviceState,
        raw: bytes,
        classification: str,
        *,
        returncode: int | None,
        timed_out: bool = False,
        output_limit: bool = False,
        transport_error: str | None = None,
        stderr: bytes = b"",
        virtual_elapsed: float = 0.0,
    ) -> CommandResult:
        if state.polluted_payload:
            prefix = b"UNTRUSTED_FAKE_ADB:"
            raw = prefix + raw + b" password=" + state.polluted_payload.encode("utf-8")
        return CommandResult(
            returncode=returncode,
            classification=classification,
            stdout=raw,
            stderr=stderr,
            timed_out=timed_out,
            output_limit=output_limit,
            transport_error=transport_error,
            virtual_elapsed=virtual_elapsed,
        )

    def execute(
        self,
        serial: str | None,
        argv: Sequence[str],
        *,
        stdin: bytes | bytearray = b"",
        env: Mapping[str, str] | None = None,
    ) -> CommandResult:
        args = tuple(str(arg) for arg in argv)
        restricted = bytes(stdin)
        self._record(serial, args, restricted, env)

        if serial is None:
            if args != ("devices", "-l"):
                return CommandResult(1, "invalid_request", b"unsupported host command")
            raw_lines = ["List of devices attached"]
            for row in self.world.inventory():
                raw_lines.append(
                    f"{row['serial']}\t{row['state']} product:{row['product']} "
                    f"model:{row['model']} device:qa_fake_transport"
                )
            return CommandResult(0, "ok", ("\n".join(raw_lines) + "\n").encode("utf-8"))

        state = self.world.device(serial)
        if state is None:
            return CommandResult(
                None,
                "device_not_found",
                b"error: device not found\n",
                transport_error="device_not_found",
            )
        if args[:2] != ("-s", serial):
            return CommandResult(
                1,
                "wrong_target_arguments",
                b"error: explicit serial arguments do not match request",
                transport_error="wrong_target_arguments",
            )
        if state.adb_state == "unauthorized":
            return CommandResult(
                None,
                "device_unauthorized",
                b"error: device unauthorized\n",
                transport_error="device_unauthorized",
            )
        if state.adb_state in {"offline", "absent"}:
            return CommandResult(
                None,
                "transport_disconnected",
                b"error: device offline\n",
                transport_error="transport_disconnected",
            )
        if state.host_permission_denied:
            return CommandResult(1, "host_permission_denied", stderr=b"permission denied")

        rest = args[2:]
        if rest == ("get-state",):
            return CommandResult(0, "ok", b"device\n")
        if rest == ("shell", "getprop", "ro.build.version.sdk"):
            return CommandResult(0, "ok", f"{state.api_level}\n".encode("ascii"))
        if rest == ("shell", "getprop", "ro.product.manufacturer"):
            return CommandResult(0, "ok", f"{state.manufacturer}\n".encode("utf-8"))
        if rest == ("shell", "getprop", "ro.product.model"):
            return CommandResult(0, "ok", f"{state.model}\n".encode("utf-8"))
        if rest == ("shell", "getprop", "ro.product.product"):
            return CommandResult(0, "ok", f"{state.product}\n".encode("utf-8"))
        if rest == ("shell", "id", "-u"):
            if state.shell_permission_denied:
                return self._with_pollution(
                    state,
                    b"",
                    "permission_denied",
                    returncode=1,
                    stderr=b"SecurityException: permission denied",
                )
            return CommandResult(0, "ok", b"2000\n")
        if rest == ("shell", "cmd", "wifi", "status-from-stdin"):
            return self._wifi_status(state, restricted)
        if rest == ("shell", "cmd", "wifi", "connect-open-from-stdin"):
            return self._wifi_connect(state, restricted)
        if rest and rest[0] == "shell" and "connect-network" in rest:
            # This branch is intentionally available only for defective-mock
            # proofs that put a forbidden SSID in argv.
            return self._wifi_connect(state, restricted)
        if rest in {
            ("shell", "pm", "list", "packages", "com.google.android.gms"),
            ("shell", "dumpsys", "package", "com.google.android.gms"),
        }:
            if not state.gms_present:
                return CommandResult(1, "gms_unavailable", b"package not present\n")
            return CommandResult(
                0,
                "ok",
                f"package com.google.android.gms version {state.gms_version}\n".encode(
                    "ascii"
                ),
            )
        if rest == ("shell", "dumpsys", "account", "--checkin"):
            return self._google_checkin(state)
        if rest[:1] == ("shell",) and state.shell_permission_denied:
            return self._with_pollution(
                state,
                b"",
                "permission_denied",
                returncode=1,
                stderr=b"SecurityException: permission denied",
            )
        return CommandResult(1, "malformed", b"\xff\x1b[31munknown command")

    def _wifi_status(self, state: FakeDeviceState, restricted_stdin: bytes) -> CommandResult:
        behavior = state.status_behavior
        if state.write_observed:
            behavior = state.read_after_write_behavior
        if behavior == "timeout":
            elapsed = 0.5
            self.clock.advance(elapsed)
            return self._with_pollution(
                state,
                b"",
                "timeout",
                returncode=None,
                timed_out=True,
                stderr=b"fake adb status hung",
                virtual_elapsed=elapsed,
            )
        if behavior == "unavailable":
            return CommandResult(1, "verify_unavailable", b"status unavailable")
        if behavior == "malformed":
            return CommandResult(1, "malformed", b"\xff\x1b[31mTRUNCATED_SUCCESS")
        payload = (
            f"wifi_enabled={str(state.wifi_enabled).lower()} "
            f"associated_target={str(state.associated_target).lower()} "
            f"connected_other={str(state.connected_other).lower()} "
            f"has_usable_ip={str(state.has_usable_ip).lower()} "
            f"probe_reachable={str(state.probe_reachable).lower()} "
            f"saved_network_present={str(state.saved_network_present).lower()}"
        ).encode("utf-8")
        return self._with_pollution(state, payload, "ok", returncode=0)

    def _apply_connect(self, state: FakeDeviceState) -> None:
        state.associated_target = True
        state.connected_other = False
        state.has_usable_ip = True
        state.probe_reachable = True
        state.saved_network_present = True
        state.saved_count += 1
        state.other_network_present = False
        state.write_observed = True

    def _wifi_connect(self, state: FakeDeviceState, restricted_stdin: bytes) -> CommandResult:
        state.connect_attempts += 1
        if not restricted_stdin:
            return self._with_pollution(
                state,
                b"",
                "connect_rejected",
                returncode=2,
                stderr=b"restricted target input missing",
            )
        behavior = state.connect_behavior
        if behavior == "permission_denied":
            return self._with_pollution(
                state,
                b"SUCCESS-looking text",
                "permission_denied",
                returncode=1,
                stderr=b"SecurityException: permission denied",
            )
        if behavior == "auth_rejected":
            return self._with_pollution(
                state,
                b"authentication rejected",
                "auth_rejected",
                returncode=1,
                stderr=b"authentication rejected",
            )
        if behavior == "rejected":
            return self._with_pollution(
                state,
                b"SUCCESS password accepted",
                "connect_rejected",
                returncode=2,
                stderr=b"connection failed",
            )
        if behavior == "fake_success":
            return self._with_pollution(
                state,
                b"success Connection initiated",
                "ok",
                returncode=0,
            )
        if behavior == "not_started":
            return self._with_pollution(
                state,
                b"",
                "write_not_started",
                returncode=1,
                transport_error="write_not_started",
            )
        if behavior == "disconnect_before":
            return self._with_pollution(
                state,
                b"",
                "transport_disconnected",
                returncode=None,
                transport_error="transport_disconnected",
            )
        if behavior == "timeout_before":
            elapsed = 0.5
            self.clock.advance(elapsed)
            return self._with_pollution(
                state,
                b"",
                "timeout",
                returncode=None,
                timed_out=True,
                virtual_elapsed=elapsed,
            )
        if behavior == "timeout_after_apply":
            self._apply_connect(state)
            elapsed = 0.5
            self.clock.advance(elapsed)
            if state.read_after_write_behavior == "disconnected":
                state.adb_state = "offline"
            return self._with_pollution(
                state,
                b"",
                "timeout",
                returncode=None,
                timed_out=True,
                virtual_elapsed=elapsed,
            )
        if behavior == "disconnect_after":
            self._apply_connect(state)
            if state.read_after_write_behavior == "disconnected":
                state.adb_state = "offline"
            return self._with_pollution(
                state,
                b"partial reply",
                "transport_disconnected",
                returncode=None,
                transport_error="transport_disconnected",
            )
        if behavior == "apply_success":
            self._apply_connect(state)
            return self._with_pollution(
                state,
                b"Connection initiated",
                "ok",
                returncode=0,
            )
        return CommandResult(1, "malformed", b"unsupported fake connect behavior")

    def _google_checkin(self, state: FakeDeviceState) -> CommandResult:
        if not state.gms_present:
            return CommandResult(1, "gms_unavailable", b"google service missing")
        if state.google_behavior == "unavailable":
            return CommandResult(1, "verify_unavailable", b"account dump unavailable")
        if state.google_behavior == "auth_rejected":
            return CommandResult(1, "auth_rejected", b"authentication rejected")
        count = 1 if state.google_registered else 0
        # Current observation only: no account name and no cross-call baseline.
        return self._with_pollution(
            state,
            f"type=com.google,count={count}\n".encode("ascii"),
            "ok",
            returncode=0,
        )

    def mutation_calls(self, serial: str | None = None) -> list[CallRecord]:
        result: list[CallRecord] = []
        for call in self.calls:
            if serial is not None and call.serial != serial:
                continue
            joined = " ".join(call.args)
            if (
                "connect-open-from-stdin" in joined
                or "connect-network" in joined
                or " am " in f" {joined} "
            ):
                result.append(call)
        return result

    def ui_calls(self) -> list[CallRecord]:
        return [
            call
            for call in self.calls
            if " am " in f" {' '.join(call.args)} "
        ]

    def target_calls(self, serial: str | None = None) -> list[CallRecord]:
        return [
            call
            for call in self.calls
            if call.serial is not None and (serial is None or call.serial == serial)
        ]

    def read_only_calls(self, serial: str | None = None) -> list[CallRecord]:
        mutations = {id(call) for call in self.mutation_calls(serial)}
        return [call for call in self.target_calls(serial) if id(call) not in mutations]
