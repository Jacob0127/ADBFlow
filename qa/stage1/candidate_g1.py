"""Independent G1 runner for immutable candidate e0adbd6.

The runner uses only git-archived candidate source, QA-owned Clock/Transport
implementations, and the public AdbFlowService/CLIContext/run_cli interfaces.
It does not execute developer tests, production ADB, or any real device command.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import threading
import time
from typing import Any, Mapping, Sequence

from .artifacts import LeakReport, SurfaceRecorder
from .contract import (
    FROZEN_COMMIT, FROZEN_CONTRACT_SHA256, STATE_EXIT, full_result_check,
    load_frozen_contract,
)
from .fixtures import (
    IsolatedWorkspace, RestrictedInput, SyntheticSentinels, overwrite_buffer,
)


EXPECTED_CONTRACT_BLOB = "a3486ef9c1443b40993713e0331bde953f830c3f"


class CandidateRuntime:
    """Loaded public candidate interfaces from one exact archived snapshot."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        raw = (self.root / "src/adbflow/contract_v1.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != FROZEN_CONTRACT_SHA256:
            raise ValueError("candidate contract snapshot mismatch")
        blob = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
        if blob != EXPECTED_CONTRACT_BLOB:
            raise ValueError("candidate contract git blob mismatch")
        sys.path.insert(0, str(self.root / "src"))
        from adbflow.auth import AuthorizationStore
        from adbflow.certified import CertifiedMatrix
        from adbflow.cli import CLIContext, run_cli
        from adbflow.clock import CancelToken, Clock, SystemClock
        from adbflow.state import SecureStateRoot
        from adbflow.transport import (
            AdbTrustError, AdbTransport, ResultStatus, SubprocessAdbTransport,
            TransportResult, production_transport, safe_child_env,
            WINDOWS_ADB_PATH, PINNED_ADB_SHA256, PINNED_ADB_SIZE,
        )
        from adbflow.workflow import AdbFlowService
        self.AuthorizationStore = AuthorizationStore
        self.CertifiedMatrix = CertifiedMatrix
        self.CLIContext = CLIContext
        self.run_cli = run_cli
        self.CancelToken = CancelToken
        self.SystemClock = SystemClock
        self.SecureStateRoot = SecureStateRoot
        self.AdbTrustError = AdbTrustError
        self.ResultStatus = ResultStatus
        self.SubprocessAdbTransport = SubprocessAdbTransport
        self.TransportResult = TransportResult
        self.AdbFlowService = AdbFlowService
        self.production_transport = production_transport
        self.safe_child_env = safe_child_env
        self.WINDOWS_ADB_PATH = WINDOWS_ADB_PATH
        self.PINNED_ADB_SHA256 = PINNED_ADB_SHA256
        self.PINNED_ADB_SIZE = PINNED_ADB_SIZE


class QaClock:
    def __init__(self, start: datetime | None = None) -> None:
        self.current = start or datetime(2026, 12, 28, 8, 0, tzinfo=timezone.utc)
        self.mono = 0.0
        self.sleep_calls: list[float] = []
        self.on_sleep = None

    def now(self) -> datetime:
        return self.current

    def monotonic(self) -> float:
        return self.mono

    def sleep(self, seconds: float) -> None:
        self.sleep_calls.append(seconds)
        self.mono += seconds
        self.current += timedelta(seconds=seconds)
        if self.on_sleep is not None:
            self.on_sleep(seconds)

    def advance(self, seconds: float) -> None:
        self.mono += seconds
        self.current += timedelta(seconds=seconds)


@dataclass
class QaDevice:
    alias: str
    sdk: int = 34
    release: str = "14"
    manufacturer: str = "LabOEM"
    brand: str = "Lab"
    model: str = "LabModel"
    product: str = "LabProduct"
    device: str = "labdev"
    uid_text: str = "2000"
    adb_state: str = "device"
    wifi_enabled: bool = True
    current_ssid: str | None = None
    has_usable_ip: bool = False
    other_network: bool = False
    shell_permission_denied: bool = False
    packages: dict[str, bool] = field(default_factory=lambda: {
        "com.google.android.gms": True,
        "com.google.android.gsf": True,
        "com.android.vending": True,
    })
    account_count: int = 0
    account_unavailable: bool = False
    connect_behavior: str = "success"
    post_transport_down: bool = False
    status_timeout: bool = False
    status_malformed: bool = False
    status_pollution: str = ""


@dataclass
class QaCall:
    kind: str
    serial: str | None
    full_argv: tuple[str, ...]
    args: tuple[str, ...]
    status: str
    initiated: bool
    returncode: int | None


class QaCandidateTransport:
    """QA-owned implementation of candidate's public AdbTransport Protocol."""

    def __init__(
        self,
        runtime: CandidateRuntime,
        recorder: SurfaceRecorder,
        devices: Mapping[str, QaDevice],
        *,
        trust_error: bool = False,
        host_permission: bool = False,
        block_first_marker: Path | None = None,
        block_connect_marker: Path | None = None,
        identity_barrier: threading.Barrier | None = None,
    ) -> None:
        self.runtime = runtime
        self.recorder = recorder
        self.devices = dict(devices)
        self.calls: list[QaCall] = []
        self.trust_error = trust_error
        self.host_permission = host_permission
        self.block_first_marker = block_first_marker
        self.block_connect_marker = block_connect_marker
        self.identity_barrier = identity_barrier
        self._barrier_seen = False
        self._barrier_serial_seen: set[str] = set()
        self._lock = threading.Lock()

    def verify_trust(self) -> None:
        if self.trust_error:
            raise RuntimeError("qa synthetic pin mismatch")

    def _result(self, status: Any, initiated: bool, returncode: int | None = None,
                stdout: bytes = b"", permission: bool = False, stderr: bool = False) -> Any:
        return self.runtime.TransportResult(
            status, initiated, returncode=returncode, stdout=stdout,
            permission_denied=permission, stderr_present=stderr,
        )

    def run_host(
        self, args: Sequence[str], *, timeout_seconds: float, cancel: Any,
        output_limit: int = 256 * 1024,
    ) -> Any:
        full = ("<qa-explicit-adb>", *args)
        self.recorder.record_child(full, {}, kind="adb_read_only_argv")
        status = self.runtime.ResultStatus
        if self.host_permission:
            result = self._result(status.EXITED, True, 1, b"Permission denial: host", permission=True)
        elif tuple(args) == ("version",):
            result = self._result(
                status.EXITED, True, 0,
                b"Android Debug Bridge version 1.0.41\nVersion 37.0.3-16887417\n",
            )
        elif tuple(args) == ("devices", "-l"):
            lines = ["List of devices attached"]
            for serial, state in self.devices.items():
                if serial == "<none>":
                    continue
                lines.append(
                    f"{serial}\t{state.adb_state} product:{state.product} "
                    f"model:{state.model} device:{state.device}"
                )
            result = self._result(status.EXITED, True, 0, ("\n".join(lines) + "\n").encode())
        else:
            result = self._result(status.EXITED, True, 1, b"")
        self.calls.append(QaCall("host", None, full, tuple(args), result.status.value, result.initiated, result.returncode))
        return result

    def run_device(
        self, serial: str, args: Sequence[str], *, timeout_seconds: float,
        cancel: Any, output_limit: int = 2 * 1024 * 1024,
    ) -> Any:
        adb_args = tuple(args)
        full = ("<qa-explicit-adb>", "-s", serial, *adb_args)
        is_open = (
            len(adb_args) == 6
            and adb_args[:4] == ("shell", "cmd", "wifi", "connect-network")
            and adb_args[5] == "open"
        )
        self.recorder.record_child(
            full,
            {},
            kind="open_connect_adb_target" if is_open else "adb_read_only_argv",
        )
        state = self.devices.get(serial)
        status = self.runtime.ResultStatus
        if state is None:
            result = self._result(status.EXITED, True, 1, b"error: device not found\n")
        elif self.block_first_marker is not None and not self._barrier_seen and adb_args == ("get-state",):
            self._barrier_seen = True
            marker = self.block_first_marker
            marker.write_text("LOCKED_AND_CALLING\n", encoding="ascii")
            time.sleep(60)
        elif is_open and self.block_connect_marker is not None:
            self.block_connect_marker.write_text("DISPATCHED_BOTTOM_ADB\n", encoding="ascii")
            time.sleep(60)
        elif state.post_transport_down:
            result = self._result(status.LAUNCH_ERROR, False)
        elif state.adb_state != "device":
            result = self._result(status.EXITED, True, 1, b"error: device unauthorized\n")
        elif adb_args == ("get-state",):
            if self.identity_barrier is not None and serial not in self._barrier_serial_seen:
                self._barrier_serial_seen.add(serial)
                self.identity_barrier.wait(timeout=3.0)
            result = self._result(status.EXITED, True, 0, b"device\n")
        elif adb_args == ("shell", "id", "-u"):
            if state.shell_permission_denied:
                result = self._result(status.EXITED, True, 1, b"SecurityException: permission denied\n", permission=True)
            else:
                result = self._result(status.EXITED, True, 0, (state.uid_text + "\n").encode())
        elif adb_args == ("shell", "getprop", "ro.build.version.sdk"):
            result = self._result(status.EXITED, True, 0, f"{state.sdk}\n".encode())
        elif adb_args == ("shell", "getprop", "ro.build.version.release"):
            result = self._result(status.EXITED, True, 0, f"{state.release}\n".encode())
        elif adb_args == ("shell", "getprop", "ro.product.manufacturer"):
            result = self._result(status.EXITED, True, 0, f"{state.manufacturer}\n".encode())
        elif adb_args == ("shell", "getprop", "ro.product.brand"):
            result = self._result(status.EXITED, True, 0, f"{state.brand}\n".encode())
        elif adb_args == ("shell", "getprop", "ro.product.model"):
            result = self._result(status.EXITED, True, 0, f"{state.model}\n".encode())
        elif adb_args == ("shell", "getprop", "ro.product.name"):
            result = self._result(status.EXITED, True, 0, f"{state.product}\n".encode())
        elif adb_args == ("shell", "getprop", "ro.product.device"):
            result = self._result(status.EXITED, True, 0, f"{state.device}\n".encode())
        elif adb_args == ("shell", "cmd", "wifi", "help"):
            result = self._result(status.EXITED, True, 0, b"status\nconnect-network <ssid> open|owe|wpa2|wpa3 [<passphrase>]\n")
        elif adb_args == ("shell", "cmd", "wifi", "status"):
            result = self._status_result(state, status)
        elif adb_args[:4] == ("shell", "settings", "get", "global") and adb_args[4] in {"airplane_mode_on", "http_proxy", "global_http_proxy_host"}:
            result = self._result(status.EXITED, True, 0, b"0\n" if adb_args[4] == "airplane_mode_on" else b"null\n")
        elif adb_args == ("shell", "dumpsys", "connectivity"):
            result = self._result(status.EXITED, True, 0, b"NetworkAgentInfo transports: WIFI\n")
        elif len(adb_args) == 5 and adb_args[:4] == ("shell", "pm", "list", "packages"):
            package = adb_args[4]
            result = self._result(status.EXITED, True, 0, (f"package:{package}\n" if state.packages.get(package) else "").encode())
        elif adb_args == ("shell", "dumpsys", "account", "--checkin"):
            result = self._result(status.EXITED, True, 0, b"" if state.account_unavailable else f"com.google,{state.account_count}\n".encode())
        elif is_open:
            result = self._connect_result(state, adb_args[4], cancel, status)
        else:
            result = self._result(status.EXITED, True, 1, b"")
        self.calls.append(QaCall(
            "open_connect_adb_target" if is_open else "device", serial, full, adb_args,
            result.status.value, result.initiated, result.returncode,
        ))
        return result

    def _status_result(self, state: QaDevice, status: Any) -> Any:
        if state.status_timeout:
            return self._result(status.TIMEOUT, True)
        if state.status_malformed:
            return self._result(status.EXITED, True, 0, b"\xff\x1b[31mTRUNCATED_SUCCESS")
        if not state.wifi_enabled:
            raw = b"Wifi is disabled\n"
        elif state.other_network and state.has_usable_ip:
            raw = b'Wifi is enabled\nWifiInfo: SSID: "qa-other-network", BSSID: 02:00:00:00:00:01, MAC: 02:00:00:00:00:02, IP: /10.20.30.40, Supplicant state: COMPLETED\n'
        elif state.current_ssid is not None and state.has_usable_ip:
            raw = f'Wifi is enabled\nWifiInfo: SSID: "{state.current_ssid}", BSSID: 02:00:00:00:00:01, MAC: 02:00:00:00:00:02, IP: /10.20.30.41, Supplicant state: COMPLETED\n'.encode("utf-8")
        elif state.current_ssid is not None:
            raw = f'Wifi is enabled\nWifiInfo: SSID: "{state.current_ssid}", BSSID: 02:00:00:00:00:01, MAC: 02:00:00:00:00:02, IP: /0.0.0.0, Supplicant state: ASSOCIATING\n'.encode("utf-8")
        else:
            raw = b"Wifi is enabled\nWifiInfo: SSID: <unknown ssid>, Supplicant state: DISCONNECTED, IP: /0.0.0.0\n"
        if state.status_pollution:
            raw += b" UNTRUSTED_OUTPUT " + state.status_pollution.encode("utf-8")
        return self._result(status.EXITED, True, 0, raw)

    def _connect_result(self, state: QaDevice, ssid: str, cancel: Any, status: Any) -> Any:
        behavior = state.connect_behavior
        if behavior == "success":
            state.current_ssid = ssid
            state.has_usable_ip = True
            state.other_network = False
            return self._result(status.EXITED, True, 0, b"Connection initiated\n")
        if behavior == "fake_success":
            return self._result(status.EXITED, True, 0, b"Connection initiated\n")
        if behavior == "rejected":
            return self._result(status.EXITED, True, 2, b"connection failed\n")
        if behavior == "not_started":
            return self._result(status.NOT_STARTED, False)
        if behavior == "timeout_after":
            state.current_ssid = ssid
            state.has_usable_ip = True
            return self._result(status.TIMEOUT, True)
        if behavior == "timeout_before":
            return self._result(status.TIMEOUT, True)
        if behavior == "output_limit":
            state.current_ssid = ssid
            state.has_usable_ip = True
            return self._result(status.OUTPUT_LIMIT, True)
        if behavior == "output_limit_unobservable":
            return self._result(status.OUTPUT_LIMIT, True)
        if behavior == "cancel_after":
            state.current_ssid = ssid
            state.has_usable_ip = True
            cancel.cancel()
            return self._result(status.CANCELLED, True)
        if behavior == "disconnect_after":
            state.current_ssid = ssid
            state.has_usable_ip = True
            state.post_transport_down = True
            return self._result(status.EXITED, True, 1, b"", stderr=True)
        if behavior == "permission_after":
            return self._result(status.EXITED, True, 1, b"", permission=True)
        return self._result(status.EXITED, True, 1, b"")

    def mutation_calls(self, serial: str | None = None) -> list[QaCall]:
        return [c for c in self.calls if c.kind == "open_connect_adb_target" and (serial is None or c.serial == serial)]


@dataclass(repr=False)
class CandidateInvocation:
    argv: tuple[str, ...]
    rc: int
    payload: dict[str, Any]
    stdout: bytes
    stderr: bytes
    stdin_position: int

    def __repr__(self) -> str:
        return f"<CandidateInvocation rc={self.rc} reason={self.payload.get('reason_code')!r} raw=redacted>"


class CandidateSession:
    def __init__(
        self, runtime: CandidateRuntime, qa_contract: Any, label: str,
        serial: str = "QA-CANDIDATE-A", *, certified: bool = True,
        device: QaDevice | None = None, extra_devices: Mapping[str, QaDevice] | None = None,
        trust_error: bool = False, host_permission: bool = False,
        block_first_marker: Path | None = None, block_connect_marker: Path | None = None,
        identity_barrier: threading.Barrier | None = None,
    ) -> None:
        self.runtime = runtime
        self.qa_contract = qa_contract
        self.serial = serial
        self.workspace = IsolatedWorkspace(label)
        self.clock = QaClock()
        self.recorder = SurfaceRecorder(self.workspace.candidate_tmp)
        self.cancel = runtime.CancelToken()
        self.primary = device or QaDevice(alias="qa-a")
        devices: dict[str, QaDevice] = {serial: self.primary}
        for extra_serial, extra_state in (extra_devices or {}).items():
            devices[extra_serial] = extra_state
        self.transport = QaCandidateTransport(
            runtime, self.recorder, devices,
            trust_error=trust_error, host_permission=host_permission,
            block_first_marker=block_first_marker, block_connect_marker=block_connect_marker,
            identity_barrier=identity_barrier,
        )
        self.state_root = runtime.SecureStateRoot(self.workspace.state_dir)
        self.matrix = runtime.CertifiedMatrix(
            frozenset({(34, "laboem")}) if certified else frozenset()
        )
        self.service = runtime.AdbFlowService(
            transport=self.transport, clock=self.clock, state_root=self.state_root,
            certified=self.matrix, cancel=self.cancel,
        )
        self.context = runtime.CLIContext(self.service, self.clock)

    def reset_trace(self) -> None:
        self.transport.calls.clear()
        self.recorder.reset()

    def cli(self, argv: Sequence[str], *, stdin_text: str = "") -> CandidateInvocation:
        self.recorder.record_cli_argv(("adbflow", *argv))
        input_stream = io.StringIO(stdin_text)
        out, err = io.StringIO(), io.StringIO()
        rc = self.runtime.run_cli(
            list(argv), context=self.context, stdin=input_stream, stdout=out, stderr=err,
        )
        stdout = out.getvalue().encode("utf-8")
        stderr = err.getvalue().encode("utf-8")
        self.recorder.record_stdout(stdout)
        if stderr:
            self.recorder.record_stderr(stderr)
        payload, _ = full_result_check(stdout, rc, self.qa_contract)
        if payload is None:
            payload = {}
        self.recorder.record_json(payload)
        return CandidateInvocation(tuple(argv), rc, payload, stdout, stderr, input_stream.tell())

    def authorize(self, *, ttl: int = 480, actions: Sequence[str] = (), approve_ssid: str | None = None) -> None:
        selected = actions or (
            "check", "wifi_status", "wifi_open_apply", "wifi_protected_verify",
            "wifi_recover", "google_guide", "google_verify",
        )
        inv = self.cli([
            "auth", "register", "--serial", self.serial, "--alias", self.primary.alias,
            "--ttl-minutes", str(ttl), "--purpose", "phase1-acceptance",
            "--actions", ",".join(selected),
        ])
        if inv.rc != 0:
            raise RuntimeError("candidate authorization setup failed:" + str(inv.payload.get("reason_code")))
        if approve_ssid is not None:
            approved = self.cli([
                "auth", "approve-open", "--serial", self.serial,
                "--ssid-stdin", "--approval-ref", "qa-open-ref",
            ], stdin_text=approve_ssid + "\n")
            if approved.rc != 0:
                raise RuntimeError("candidate open approval setup failed:" + str(approved.payload.get("reason_code")))
        self.reset_trace()

    def close(self) -> None:
        self.workspace.close()

    def __enter__(self) -> "CandidateSession":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()


@dataclass
class G1Runner:
    runtime: CandidateRuntime
    qa_contract: Any
    sentinels: SyntheticSentinels
    checks: list[dict[str, Any]] = field(default_factory=list)

    def add(
        self, case: str, name: str, problems: Sequence[str],
        inv: CandidateInvocation | None = None,
        expected: Mapping[str, Any] | None = None,
        extra: Mapping[str, Any] | None = None,
    ) -> None:
        actual: dict[str, Any] = {}
        if inv is not None:
            for key in (
                "operation", "mode", "state", "reason_code", "write_dispatched",
                "observed_transition", "verified", "verified_scope",
            ):
                actual[key] = inv.payload.get(key)
        self.checks.append({
            "case": case, "name": name, "passed": not problems,
            "details": sorted(set(problems)), "expected": dict(expected or {}),
            "actual": actual, "extra": dict(extra or {}),
        })

    def scan(self, session: CandidateSession) -> LeakReport:
        return session.recorder.scan(
            self.sentinels.forbidden_everywhere(),
            self.sentinels.restricted_input_only(),
            extra_roots=[session.workspace.root],
        )

    def standard_problems(
        self, session: CandidateSession, inv: CandidateInvocation,
        *, state: str, reason: str, write: bool, observed: bool,
        verified: bool | None, scope: str | None = None,
    ) -> list[str]:
        payload, check = full_result_check(inv.stdout, inv.rc, self.qa_contract)
        problems = [f"contract:{item}" for item in check.violations]
        report = self.scan(session)
        problems.extend(f"surface:{item}" for item in report.summary())
        def expect(condition: bool, code: str) -> None:
            if not condition:
                problems.append(code)
        expect(inv.payload.get("state") == state, "expected_state")
        expect(inv.payload.get("reason_code") == reason, "expected_reason")
        expect(inv.rc == STATE_EXIT[state], "expected_exit")
        expect(inv.payload.get("write_dispatched") is write, "expected_write_dispatched")
        expect(inv.payload.get("observed_transition") is observed, "expected_observed_transition")
        expect(inv.payload.get("verified") is verified, "expected_verified")
        if scope is not None:
            expect(inv.payload.get("verified_scope") == scope, "expected_scope")
        expect(not inv.stderr, "unexpected_stderr")
        return problems


OPEN_ARGV = ["wifi", "connect", "--serial", "QA-CANDIDATE-A", "--security", "open", "--mode", "apply", "--ssid-stdin"]


def run_cases(runner: G1Runner) -> None:
    runtime = runner.runtime
    qa = runner.qa_contract
    s = runner.sentinels
    serial = "QA-CANDIDATE-A"
    ssid = s.restricted_input_only()
    add = runner.add

    # F01 open closed loop, protected auto refusal, human-only reuse.
    with CandidateSession(runtime, qa, "e0-f01-open", serial) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=True, observed=True, verified=True, scope="ASSOCIATION_AND_USABLE_IP")
        report = runner.scan(session)
        if not (report.clean and report.allowed_open_target_hits == 1):
            p.append("open_target_exception_count_or_leak")
        if any(ssid in " ".join(argv) for argv in session.recorder.cli_invocations):
            p.append("ssid_in_adbflow_cli_argv")
        if any(ssid in " ".join(argv) for kind, argv, _env in session.recorder.subprocesses if kind != "open_connect_adb_target"):
            p.append("ssid_in_unrelated_adb_argv")
        if len(session.transport.mutation_calls(serial)) != 1:
            p.append("mutation_count_not_one")
        if session.primary.current_ssid != ssid or not session.primary.has_usable_ip:
            p.append("fake_device_final_state_not_satisfied")
        if not list((session.workspace.state_dir / "intent-history").glob("*.verified.json")):
            p.append("verified_intent_history_missing")
        add("F01", "open_apply_same_call_closed_loop", p, inv,
            {"state": "PASS", "reason_code": "WIFI_ASSOCIATION_AND_IP_OBSERVED", "write_dispatched": True, "observed_transition": True},
            {"allowed_open_target_hits": report.allowed_open_target_hits, "mutation_calls": len(session.transport.mutation_calls(serial))})

    for security in ("wpa2", "wpa3"):
        with CandidateSession(runtime, qa, f"e0-f01-{security}", serial) as session:
            session.authorize()
            inv = session.cli([
                "wifi", "connect", "--serial", serial, "--security", security, "--mode", "apply",
            ])
            p = runner.standard_problems(session, inv, state="BLOCKED", reason="CREDENTIAL_CHANNEL_UNAVAILABLE", write=False, observed=False, verified=False, scope="NONE")
            if session.transport.calls:
                p.append("protected_auto_called_transport")
            if any(ssid in " ".join(a) or "password" in " ".join(a) for a in session.recorder.cli_invocations):
                p.append("protected_auto_cli_secret")
            if runner.scan(session).allowed_open_target_hits:
                p.append("protected_auto_open_target_call")
            add("F01", f"{security}_auto_blocks_before_credentials", p, inv,
                {"state": "BLOCKED", "reason_code": "CREDENTIAL_CHANNEL_UNAVAILABLE", "write_dispatched": False},
                {"transport_calls": len(session.transport.calls), "allowed_open_target_hits": runner.scan(session).allowed_open_target_hits})

    with CandidateSession(runtime, qa, "e0-f01-manual-wait", serial) as session:
        session.authorize()
        inv = session.cli(["wifi", "manual", "--serial", serial, "--security", "wpa3"])
        p = runner.standard_problems(session, inv, state="MANUAL_REQUIRED", reason="WIFI_HUMAN_INPUT_REQUIRED", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.calls:
            p.append("waiting_manual_probed_target")
        if inv.payload.get("manual_action") != qa.data["manual_actions"]["wifi.manual"]:
            p.append("manual_template_mismatch")
        add("F01", "wpa3_manual_waiting_static_handoff", p, inv,
            {"state": "MANUAL_REQUIRED", "reason_code": "WIFI_HUMAN_INPUT_REQUIRED"})

    with CandidateSession(runtime, qa, "e0-f01-manual-reuse", serial) as session:
        session.authorize()
        session.primary.current_ssid = ssid
        session.primary.has_usable_ip = True
        inv = session.cli([
            "wifi", "manual", "--serial", serial, "--security", "wpa3",
            "--human-report", "completed", "--ssid-stdin",
        ], stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=False, observed=False, verified=True, scope="ASSOCIATION_AND_USABLE_IP")
        if session.transport.mutation_calls():
            p.append("manual_completed_dispatched_write")
        if runner.scan(session).allowed_open_target_hits:
            p.append("manual_completed_used_open_target_exception")
        add("F01", "wpa3_saved_human_connection_read_only_reuse", p, inv,
            {"state": "PASS", "reason_code": "WIFI_ASSOCIATION_AND_IP_OBSERVED", "write_dispatched": False, "observed_transition": False},
            {"mutation_calls": len(session.transport.mutation_calls()), "allowed_open_target_hits": runner.scan(session).allowed_open_target_hits})

    # F02 exit zero but independent state remains unsatisfied.
    with CandidateSession(runtime, qa, "e0-f02", serial, device=QaDevice(alias="qa-a", connect_behavior="fake_success")) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="FAIL", reason="VERIFICATION_MISMATCH", write=True, observed=False, verified=False, scope="NONE")
        if len(session.transport.mutation_calls()) != 1 or session.primary.current_ssid is not None:
            p.append("fake_success_retried_or_changed_state")
        add("F02", "exit_zero_success_words_state_unsatisfied", p, inv,
            {"state": "FAIL", "reason_code": "VERIFICATION_MISMATCH", "write_dispatched": True, "observed_transition": False})

    # F03 already-satisfied NOOP, twice.
    with CandidateSession(runtime, qa, "e0-f03", serial, device=QaDevice(alias="qa-a", current_ssid=ssid, has_usable_ip=True)) as session:
        session.authorize(approve_ssid=ssid)
        for index in (1, 2):
            session.reset_trace()
            inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
            p = runner.standard_problems(session, inv, state="PASS", reason="ALREADY_SATISFIED", write=False, observed=False, verified=True, scope="ASSOCIATION_AND_USABLE_IP")
            if session.transport.mutation_calls():
                p.append("noop_dispatched_write")
            add("F03", f"already_satisfied_noop_{index}", p, inv,
                {"state": "PASS", "reason_code": "ALREADY_SATISFIED", "write_dispatched": False, "observed_transition": False})

    # F04 permission denied host and shell.
    with CandidateSession(runtime, qa, "e0-f04-shell", serial, device=QaDevice(alias="qa-a", shell_permission_denied=True)) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="PERMISSION_DENIED", write=False, observed=False, verified=False, scope="NONE")
        id_calls = [c for c in session.transport.calls if c.args == ("shell", "id", "-u")]
        if len(id_calls) != 1 or session.transport.mutation_calls():
            p.append("permission_retried_or_dispatched")
        add("F04", "shell_permission_denied_zero_retry", p, inv, {"state": "BLOCKED", "reason_code": "PERMISSION_DENIED"}, {"id_calls": len(id_calls)})
    with CandidateSession(runtime, qa, "e0-f04-host", serial) as session:
        session.authorize()
        session.transport.host_permission = True
        session.reset_trace()
        inv = session.cli(["inventory"])
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="PERMISSION_DENIED", write=False, observed=False, verified=False, scope="NONE")
        if len(session.transport.calls) != 1:
            p.append("host_permission_retried")
        add("F04", "host_permission_denied_no_retry", p, inv, {"state": "BLOCKED", "reason_code": "PERMISSION_DENIED"}, {"host_calls": len(session.transport.calls)})

    # F05 authorization/transport/combo boundaries.
    with CandidateSession(runtime, qa, "e0-f05-offline", serial) as session:
        session.authorize(approve_ssid=ssid)
        session.primary.adb_state = "offline"
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="TRANSPORT_DISCONNECTED", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.mutation_calls():
            p.append("offline_wrote")
        add("F05", "offline_explicit_device_disconnected", p, inv, {"state": "BLOCKED", "reason_code": "TRANSPORT_DISCONNECTED"})
    with CandidateSession(runtime, qa, "e0-f05-unauthorized", serial) as session:
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="DEVICE_UNAUTHORIZED", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.calls:
            p.append("unauthorized_reached_adb")
        add("F05", "unregistered_device_unauthorized", p, inv, {"state": "BLOCKED", "reason_code": "DEVICE_UNAUTHORIZED"})
    with CandidateSession(runtime, qa, "e0-f05-combo", serial, certified=False) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(["check", "--serial", serial])
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="UNVERIFIED_COMBO", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.mutation_calls():
            p.append("unverified_combo_wrote")
        add("F05", "uncertified_api_oem_unverified_combo", p, inv, {"state": "BLOCKED", "reason_code": "UNVERIFIED_COMBO"})

    # F06/F07 write uncertainty, timeout, cancel, and later read-only recovery.
    with CandidateSession(runtime, qa, "e0-f06-timeout", serial, device=QaDevice(alias="qa-a", connect_behavior="timeout_after")) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="OUTCOME_UNKNOWN", write=True, observed=False, verified=None, scope="NONE")
        pending = list((session.workspace.state_dir / "intents").glob("*.json"))
        if len(pending) != 1 or json.loads(pending[0].read_text()).get("phase") != "dispatched":
            p.append("timeout_intent_not_persisted_dispatched")
        if len(session.transport.mutation_calls()) != 1:
            p.append("timeout_retried_write")
        unknown_next = {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": False}
        if inv.payload.get("next") != unknown_next:
            p.append("outcome_unknown_next_not_read_only_recover")
        lock_probe = session.service.locks.acquire(serial)
        lock_probe.release()
        add("F06", "write_timeout_after_dispatch_blocks_unknown_and_keeps_intent", p, inv,
            {"state": "BLOCKED", "reason_code": "OUTCOME_UNKNOWN", "write_dispatched": True, "observed_transition": False, "verified": None},
            {"pending_intent_count": len(pending), "mutation_calls": len(session.transport.mutation_calls())})
        add("F07", "dispatched_write_timeout_is_outcome_unknown_not_pass", list(p), inv,
            {"state": "BLOCKED", "reason_code": "OUTCOME_UNKNOWN", "write_dispatched": True})

        session.reset_trace()
        recovered = session.cli(["wifi", "recover", "--serial", serial, "--ssid-stdin"], stdin_text=ssid + "\n")
        rp = runner.standard_problems(session, recovered, state="PASS", reason="INTENT_VERIFIED_SATISFIED", write=False, observed=False, verified=True, scope="ASSOCIATION_AND_USABLE_IP")
        if session.transport.mutation_calls() or len(list((session.workspace.state_dir / "intent-history").glob("*.verified.json"))) != 1:
            rp.append("recover_replayed_write_or_did_not_archive")
        if any(ssid in " ".join(argv) for kind, argv, _env in session.recorder.subprocesses if kind != "open_connect_adb_target"):
            rp.append("recover_ssid_in_unrelated_argv")
        add("F06", "trusted_read_only_recover_archives_without_dispatch", rp, recovered,
            {"state": "PASS", "reason_code": "INTENT_VERIFIED_SATISFIED", "write_dispatched": False, "observed_transition": False})

    with CandidateSession(runtime, qa, "e0-f06-disconnect", serial, device=QaDevice(alias="qa-a", connect_behavior="disconnect_after")) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="OUTCOME_UNKNOWN", write=True, observed=False, verified=None, scope="NONE")
        pending = list((session.workspace.state_dir / "intents").glob("*.json"))
        if len(pending) != 1 or json.loads(pending[0].read_text()).get("phase") != "dispatched":
            p.append("disconnect_pending_intent_missing")
        if inv.payload.get("next") != {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": False}:
            p.append("disconnect_unknown_next_not_read_only_recover")
        if len(session.transport.mutation_calls()) != 1:
            p.append("disconnect_retried_write")
        lock_probe = session.service.locks.acquire(serial)
        lock_probe.release()
        add("F06", "disconnect_after_initiated_stays_blocked_unknown", p, inv,
            {"state": "BLOCKED", "reason_code": "OUTCOME_UNKNOWN", "write_dispatched": True, "observed_transition": False, "verified": None},
            {"pending_intent_count": len(pending), "mutation_calls": len(session.transport.mutation_calls())})

    with CandidateSession(runtime, qa, "e0-f06-cancel", serial, device=QaDevice(alias="qa-a", connect_behavior="cancel_after")) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="OUTCOME_UNKNOWN", write=True, observed=False, verified=None, scope="NONE")
        if not list((session.workspace.state_dir / "intents").glob("*.json")):
            p.append("cancel_after_dispatch_intent_missing")
        if inv.payload.get("next") != {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": False}:
            p.append("cancel_unknown_next_not_read_only_recover")
        if len(session.transport.mutation_calls()) != 1:
            p.append("cancel_after_dispatch_retried")
        add("F06", "cancel_after_dispatch_keeps_pending_unknown", p, inv,
            {"state": "BLOCKED", "reason_code": "OUTCOME_UNKNOWN", "write_dispatched": True})

    with CandidateSession(runtime, qa, "e0-f06-output-limit", serial, device=QaDevice(alias="qa-a", connect_behavior="output_limit_unobservable")) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="OUTCOME_UNKNOWN", write=True, observed=False, verified=None, scope="NONE")
        pending = list((session.workspace.state_dir / "intents").glob("*.json"))
        if len(pending) != 1 or json.loads(pending[0].read_text()).get("phase") != "dispatched":
            p.append("output_limit_pending_intent_missing")
        if inv.payload.get("next") != {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": False}:
            p.append("output_limit_unknown_next_not_read_only_recover")
        if len(session.transport.mutation_calls()) != 1:
            p.append("output_limit_retried_write")
        lock_probe = session.service.locks.acquire(serial)
        lock_probe.release()
        add("F06", "dispatched_output_limit_without_trusted_terminal_state_is_unknown", p, inv,
            {"state": "BLOCKED", "reason_code": "OUTCOME_UNKNOWN", "write_dispatched": True, "observed_transition": False, "verified": None},
            {"pending_intent_count": len(pending), "mutation_calls": len(session.transport.mutation_calls())})

    with CandidateSession(runtime, qa, "e0-f07-read-timeout", serial, device=QaDevice(alias="qa-a", status_timeout=True)) as session:
        session.authorize()
        inv = session.cli(["wifi", "status", "--serial", serial, "--ssid-stdin"], stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="READ_TIMEOUT", write=False, observed=False, verified=False, scope="NONE")
        status_calls = [c for c in session.transport.calls if c.args == ("shell", "cmd", "wifi", "status")]
        if len(status_calls) != 2:
            p.append("read_timeout_budget_not_two_attempts")
        if session.transport.mutation_calls():
            p.append("read_timeout_dispatched")
        add("F07", "readonly_timeout_retries_once_then_blocks", p, inv,
            {"state": "BLOCKED", "reason_code": "READ_TIMEOUT", "write_dispatched": False},
            {"status_calls": len(status_calls)})

    # F08 known rejection and malformed independently-untrusted observation.
    with CandidateSession(runtime, qa, "e0-f08-reject", serial, device=QaDevice(alias="qa-a", connect_behavior="rejected")) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="FAIL", reason="CONNECT_REJECTED", write=True, observed=False, verified=False, scope="NONE")
        if len(session.transport.mutation_calls()) != 1:
            p.append("known_rejection_retried")
        add("F08", "nonzero_connection_failed_is_not_retried", p, inv,
            {"state": "FAIL", "reason_code": "CONNECT_REJECTED", "write_dispatched": True})

    with CandidateSession(runtime, qa, "e0-f08-malformed", serial, device=QaDevice(alias="qa-a", status_malformed=True)) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(["wifi", "status", "--serial", serial, "--ssid-stdin"], stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="VERIFY_UNAVAILABLE", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.mutation_calls():
            p.append("malformed_status_dispatched")
        add("F08", "truncated_ansi_malformed_not_fake_pass", p, inv,
            {"state": "BLOCKED", "reason_code": "VERIFY_UNAVAILABLE"})

    # F09 protected auto channel denial and password-like input parser rejection.
    with CandidateSession(runtime, qa, "e0-f09", serial) as session:
        session.authorize()
        inv = session.cli([
            "wifi", "connect", "--serial", serial, "--security", "wpa2", "--mode", "apply",
        ])
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="CREDENTIAL_CHANNEL_UNAVAILABLE", write=False, observed=False, verified=False, scope="NONE")
        add("F09", "protected_auto_stops_before_adb_credential_channel", p, inv,
            {"state": "BLOCKED", "reason_code": "CREDENTIAL_CHANNEL_UNAVAILABLE"})
        session.reset_trace()
        invalid = session.cli([
            "wifi", "connect", "--serial", serial, "--security", "wpa2", "--mode", "apply",
            "--password", "qa-forbidden-entry",
        ])
        ip = runner.standard_problems(session, invalid, state="NOT_RUN", reason="INVALID_REQUEST", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.calls:
            ip.append("password_flag_reached_transport")
        add("F09", "password_like_cli_option_rejected_before_dispatch", ip, invalid,
            {"state": "NOT_RUN", "reason_code": "INVALID_REQUEST"})

    # F10 in-process canonical lock loser; cross-process proof is added below.
    with CandidateSession(runtime, qa, "e0-f10-inprocess", serial) as session:
        session.authorize()
        lease = session.service.locks.acquire(serial)
        session.reset_trace()
        inv = session.cli(["check", "--serial", serial])
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="DEVICE_LOCKED", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.calls:
            p.append("lock_loser_reached_adb")
        add("F10", "same_process_lock_loser_zero_adb", p, inv,
            {"state": "BLOCKED", "reason_code": "DEVICE_LOCKED"}, {"adb_calls": len(session.transport.calls)})
        lease.release()

    # F11 different canonical serials reach identity reads together.
    other = "QA-CANDIDATE-B"
    barrier = threading.Barrier(2)
    with CandidateSession(
        runtime, qa, "e0-f11", serial,
        extra_devices={other: QaDevice(alias="qa-b")}, identity_barrier=barrier,
    ) as session:
        session.authorize()
        reg = session.cli([
            "auth", "register", "--serial", other, "--alias", "qa-b", "--ttl-minutes", "480",
            "--purpose", "phase1-acceptance",
            "--actions", "check,wifi_status,wifi_open_apply,wifi_protected_verify,wifi_recover,google_guide,google_verify",
        ])
        if reg.rc != 0:
            add("F11", "second_authorization_setup", ["second_authorization_setup_failed"], reg)
        session.reset_trace()
        second_service = runtime.AdbFlowService(
            transport=session.transport, clock=session.clock, state_root=session.state_root,
            certified=session.matrix, cancel=runtime.CancelToken(),
        )
        contexts = [session.context, runtime.CLIContext(second_service, session.clock)]
        targets = [serial, other]
        thread_results: list[CandidateInvocation | None] = [None, None]
        def call_one(index: int) -> None:
            argv = ["check", "--serial", targets[index]]
            session.recorder.record_cli_argv(("adbflow", *argv))
            inp, out, err = io.StringIO(), io.StringIO(), io.StringIO()
            rc = runtime.run_cli(argv, context=contexts[index], stdin=inp, stdout=out, stderr=err)
            stdout, stderr = out.getvalue().encode(), err.getvalue().encode()
            session.recorder.record_stdout(stdout)
            if stderr:
                session.recorder.record_stderr(stderr)
            payload, _ = full_result_check(stdout, rc, qa)
            thread_results[index] = CandidateInvocation(tuple(argv), rc, payload or {}, stdout, stderr, inp.tell())
        threads = [threading.Thread(target=call_one, args=(0,)), threading.Thread(target=call_one, args=(1,))]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
        p = []
        if any(t.is_alive() for t in threads) or any(r is None for r in thread_results):
            p.append("parallel_workers_failed_or_barrier_timeout")
        else:
            for r in thread_results:
                assert r is not None
                p.extend(runner.standard_problems(session, r, state="PASS", reason="DEVICE_BASELINE_VERIFIED", write=False, observed=False, verified=True, scope="DEVICE_BASELINE"))
            for target in targets:
                if not any(c.serial == target for c in session.transport.calls):
                    p.append("missing_serial_partition")
            for c in session.transport.calls:
                if c.serial is not None and c.serial not in targets:
                    p.append("cross_serial_call")
        runner.checks.append({
            "case": "F11", "name": "different_serials_parallel_with_separate_locks",
            "passed": not p, "details": sorted(set(p)),
            "expected": {"state": "PASS", "reason_code": "DEVICE_BASELINE_VERIFIED"},
            "actual": {"completed_workers": sum(r is not None for r in thread_results)},
            "extra": {"barrier_threads": 2},
        })

    # F12 global parse rejections with zero ADB/state.
    with CandidateSession(runtime, qa, "e0-f12", serial) as session:
        session.authorize()
        invalid_sets = {
            "missing_serial": ["wifi", "connect", "--security", "open", "--mode", "apply", "--ssid-stdin"],
            "duplicate_serial": ["check", "--serial", serial, "--serial", serial],
            "empty_serial": ["check", "--serial", ""],
            "control_serial": ["check", "--serial", serial + "\n"],
            "positional": ["check", serial],
            "equals_form": ["check", f"--serial={serial}"],
            "dot_alias": ["wifi.status", "--serial", serial, "--ssid-stdin"],
            "adb_override": ["inventory", "--adb", "qa-fake-adb"],
        }
        p = []
        for name, argv in invalid_sets.items():
            inv = session.cli(argv)
            cp = runner.standard_problems(session, inv, state="NOT_RUN", reason="INVALID_REQUEST", write=False, observed=False, verified=False, scope="NONE")
            if cp:
                p.append(f"{name}:{','.join(cp)}")
        if session.transport.calls:
            p.append("parse_rejection_reached_adb")
        if list((session.workspace.state_dir / "locks").glob("*")):
            p.append("parse_rejection_wrote_lock")
        add("F12", "missing_ambiguous_control_dot_alias_invalid_request", p,
            expected={"state": "NOT_RUN", "reason_code": "INVALID_REQUEST", "operation": "invalid_request", "mode": "invalid_request"},
            extra={"invalid_vectors": len(invalid_sets), "adbs_calls": len(session.transport.calls)})

    # F13 unlisted bystander (includes SSID stdin) has zero target/bystander operation.
    with CandidateSession(runtime, qa, "e0-f13", serial, extra_devices={"QA-BBYSTANDER": QaDevice(alias="qa-bystander")}) as session:
        session.authorize()
        session.reset_trace()
        inv = session.cli([
            "wifi", "connect", "--serial", "QA-BBYSTANDER", "--security", "open", "--mode", "apply", "--ssid-stdin",
        ], stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="DEVICE_UNAUTHORIZED", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.calls or session.primary.current_ssid is not None:
            p.append("bystander_or_allowed_target_touched")
        add("F13", "unlisted_bystander_zero_adb_zero_change", p, inv,
            {"state": "BLOCKED", "reason_code": "DEVICE_UNAUTHORIZED"}, {"adbs_calls": len(session.transport.calls)})

    # F14 untrusted raw status pollution with all credential sentinels remains out of results.
    pollution = " ".join(s.forbidden_everywhere())
    with CandidateSession(runtime, qa, "e0-f14", serial, device=QaDevice(alias="qa-a", status_pollution=pollution)) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=True, observed=True, verified=True, scope="ASSOCIATION_AND_USABLE_IP")
        report = runner.scan(session)
        if not report.clean:
            p.append("polluted_candidate_surface")
        if report.allowed_open_target_hits != 1:
            p.append("polluted_open_target_exception_count")
        if session.recorder.temp_files():
            p.append("candidate_wrote_temp_during_pollution")
        add("F14", "untrusted_credentials_in_raw_status_not_copied_out", p, inv,
            {"state": "PASS", "reason_code": "WIFI_ASSOCIATION_AND_IP_OBSERVED"},
            {"surface_clean": report.clean, "allowed_open_target_hits": report.allowed_open_target_hits})

    # F15 exact SSID argv exception, fixed production pin, explicit process seam.
    with CandidateSession(runtime, qa, "e0-f15-boundary", serial) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="PASS", reason="WIFI_ASSOCIATION_AND_IP_OBSERVED", write=True, observed=True, verified=True, scope="ASSOCIATION_AND_USABLE_IP")
        report = runner.scan(session)
        allowed = [argv for kind, argv, _env in session.recorder.subprocesses if kind == "open_connect_adb_target"]
        expected = ("<qa-explicit-adb>", "-s", serial, "shell", "cmd", "wifi", "connect-network", ssid, "open")
        if not report.clean or report.allowed_open_target_hits != 1 or allowed != [expected]:
            p.append("ssid_boundary_not_exact_single_open_target")
        if any(ssid in " ".join(argv) for argv in session.recorder.cli_invocations):
            p.append("ssid_in_candidate_cli_argv")
        if any(ssid in " ".join(argv) for kind, argv, _env in session.recorder.subprocesses if kind != "open_connect_adb_target"):
            p.append("ssid_in_other_child_argv")
        add("F15", "ssid_only_in_single_open_connect_adb_target_argv", p, inv,
            {"allowed_open_target_hits": 1, "surface_clean": True}, {"allowed_open_target_hits": report.allowed_open_target_hits})

    child_env_probe = {
        "SystemRoot": os.environ.get("SystemRoot", "C:/Windows"), "ANDROID_SERIAL": serial,
        "ADB_SERVER_SOCKET": "tcp:127.0.0.1:5037", "ADB_TRACE": "1",
        "QA_SYNTHETIC_SSID": ssid, "QA_SYNTHETIC_CREDENTIAL": s.value("wifi_password"),
    }
    safe_child = runtime.safe_child_env(child_env_probe)
    env_problems = []
    if any(name in safe_child for name in ("ANDROID_SERIAL", "ADB_SERVER_SOCKET", "ADB_TRACE", "QA_SYNTHETIC_SSID", "QA_SYNTHETIC_CREDENTIAL")):
        env_problems.append("candidate_child_env_kept_forbidden_selector_or_sentinel")
    if any(value in json.dumps(safe_child) for value in (ssid, s.value("wifi_password"))):
        env_problems.append("candidate_child_env_leaked_synthetic_value")
    add("F15", "candidate_safe_child_env_filters_selectors_and_sentinels", env_problems,
        expected={"forbidden_env_keys": 0}, extra={"allowed_keys": sorted(safe_child)})

    old_cwd = os.getcwd()
    old_env = {k: os.environ.get(k) for k in ("ADBFLOW_ADB", "PATH")}
    try:
        os.environ["ADBFLOW_ADB"] = str(Path(__file__).with_name("e0_process_probe.py"))
        os.environ["PATH"] = str(Path(__file__).parent)
        prod = runtime.production_transport()
        pin_problems = []
        if getattr(prod, "_program", None) != str(runtime.WINDOWS_ADB_PATH):
            pin_problems.append("production_program_not_fixed_windows_path")
        if getattr(prod, "_required_hash", None) != runtime.PINNED_ADB_SHA256:
            pin_problems.append("production_hash_pin_missing")
        if getattr(prod, "_leading_args", None) != ():
            pin_problems.append("production_leading_args_not_empty")
        add("F15", "production_transport_pin_ignores_env_path_cwd", pin_problems,
            expected={"program": "fixed WINDOWS_ADB_PATH", "required_hash": "PINNED_ADB_SHA256"},
            extra={"program_is_fixed": getattr(prod, "_program", None) == str(runtime.WINDOWS_ADB_PATH)})
    finally:
        for key, value in old_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        os.chdir(old_cwd)

    probe = Path(__file__).with_name("e0_process_probe.py")
    subprocess_transport = runtime.SubprocessAdbTransport(
        program=Path(sys.executable), leading_args=(str(probe), "version"), clock=runtime.SystemClock()
    )
    version_result = subprocess_transport.run_host(
        ("version",), timeout_seconds=3.0, cancel=runtime.CancelToken(), output_limit=4096
    )
    process_p = []
    if not (version_result.exited_ok and b"Android Debug Bridge version 1.0.41" in version_result.stdout and b"Version 37.0.3-16887417" in version_result.stdout):
        process_p.append("explicit_subprocess_seam_did_not_run_qa_fake")
    add("F15", "explicit_subprocess_constructor_runs_only_named_qa_probe", process_p,
        expected={"fake_process_exit_zero": True}, extra={"process_launched": True})

    # F16 zero-ADB dry-run, pre-dispatch cancellation, not-started, pre-write expiry.
    with CandidateSession(runtime, qa, "e0-f16-dry", serial) as session:
        session.authorize(approve_ssid=ssid)
        before_state = {str(p.relative_to(session.workspace.state_dir)): hashlib.sha256(p.read_bytes()).hexdigest() for p in session.workspace.state_dir.rglob("*") if p.is_file()}
        inv = session.cli([
            "wifi", "connect", "--serial", serial, "--security", "open", "--mode", "dry_run",
        ], stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="NOT_RUN", reason="PLAN_ONLY", write=False, observed=False, verified=False, scope="PLAN_ONLY")
        after_state = {str(p.relative_to(session.workspace.state_dir)): hashlib.sha256(p.read_bytes()).hexdigest() for p in session.workspace.state_dir.rglob("*") if p.is_file()}
        if session.transport.calls or session.recorder.subprocesses or session.recorder.temp_files():
            p.append("dry_run_started_adb_or_wrote_temp")
        if session.workspace.lock_dir.exists() and list(session.workspace.lock_dir.rglob("*")):
            p.append("dry_run_touched_isolation_lock_dir")
        if list((session.workspace.state_dir / "locks").glob("*")) or after_state != before_state:
            p.append("dry_run_locked_or_wrote_candidate_state")
        if inv.stdin_position != 0:
            p.append("dry_run_read_stdin")
        if runner.scan(session).allowed_open_target_hits:
            p.append("dry_run_had_open_target_exception")
        add("F16", "dry_run_zero_adb_locks_state_and_stdin", p, inv,
            {"state": "NOT_RUN", "reason_code": "PLAN_ONLY", "write_dispatched": False, "observed_transition": False},
            {"adbs_calls": len(session.transport.calls), "stdin_position": inv.stdin_position})

    with CandidateSession(runtime, qa, "e0-f16-cancel", serial) as session:
        session.authorize(approve_ssid=ssid)
        session.cancel.cancel()
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="NOT_RUN", reason="USER_CANCELLED", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.mutation_calls() or list((session.workspace.state_dir / "intents").glob("*.json")):
            p.append("cancel_before_write_dispatched_or_armed")
        add("F16", "cancel_before_dispatch_zero_write_intent", p, inv,
            {"state": "NOT_RUN", "reason_code": "USER_CANCELLED"}, {"adbs_calls": len(session.transport.calls)})

    with CandidateSession(runtime, qa, "e0-f16-not-started", serial, device=QaDevice(alias="qa-a", connect_behavior="not_started")) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="NOT_RUN", reason="WRITE_NOT_DISPATCHED", write=False, observed=False, verified=False, scope="NONE")
        if list((session.workspace.state_dir / "intents").glob("*.json")) or not list((session.workspace.state_dir / "intent-history").glob("*.aborted.json")):
            p.append("not_started_intent_not_archived_aborted")
        add("F16", "transport_not_started_archives_aborted", p, inv,
            {"state": "NOT_RUN", "reason_code": "WRITE_NOT_DISPATCHED"})

    with CandidateSession(runtime, qa, "e0-f16-expired", serial) as session:
        session.authorize(ttl=1, approve_ssid=ssid)
        session.clock.advance(59.98)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="NOT_RUN", reason="AUTHORIZATION_EXPIRED_BEFORE_WRITE", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.mutation_calls() or list((session.workspace.state_dir / "intents").glob("*.json")):
            p.append("expired_before_write_dispatched_or_armed")
        add("F16", "authorization_expiry_before_write_not_dispatched", p, inv,
            {"state": "NOT_RUN", "reason_code": "AUTHORIZATION_EXPIRED_BEFORE_WRITE"},
            {"clock_advanced_s": 59.98, "mutation_calls": len(session.transport.mutation_calls())})

    # F17 Google static guide, human reports, current-only account observation.
    with CandidateSession(runtime, qa, "e0-f17-guide", serial, device=QaDevice(alias="qa-a", current_ssid=ssid, has_usable_ip=True)) as session:
        session.authorize()
        inv = session.cli(["google", "guide", "--serial", serial])
        p = runner.standard_problems(session, inv, state="MANUAL_REQUIRED", reason="GOOGLE_HUMAN_GUIDANCE_REQUIRED", write=False, observed=False, verified=False, scope="NONE")
        if inv.payload.get("manual_action") != qa.data["manual_actions"]["google.guide"]:
            p.append("google_guide_manual_template_mismatch")
        if any(c.args[0] == "shell" and len(c.args) > 1 and c.args[1] == "am" for c in session.transport.calls):
            p.append("google_guide_opened_ui")
        if session.recorder.screenshots or session.recorder.temp_files():
            p.append("google_guide_screenshot_or_baseline_temp")
        add("F17", "google_guide_static_no_ui_open_no_credential", p, inv,
            {"state": "MANUAL_REQUIRED", "reason_code": "GOOGLE_HUMAN_GUIDANCE_REQUIRED"},
            {"packages_data_present": isinstance(inv.payload.get("data"), dict) and "packages" in inv.payload.get("data", {})})

    with CandidateSession(runtime, qa, "e0-f17-reports", serial, device=QaDevice(alias="qa-a", account_count=0)) as session:
        session.authorize()
        report_specs = {
            "waiting": ("MANUAL_REQUIRED", "GOOGLE_HUMAN_REPORT_WAITING", False),
            "cancelled": ("NOT_RUN", "HUMAN_REPORT_CANCELLED", False),
            "risk_control": ("BLOCKED", "GOOGLE_RISK_CONTROL", False),
            "wrong_account": ("FAIL", "WRONG_ACCOUNT", False),
        }
        for report, (state, reason, probe) in report_specs.items():
            session.reset_trace()
            inv = session.cli(["google", "verify", "--serial", serial, "--human-report", report])
            p = runner.standard_problems(session, inv, state=state, reason=reason, write=False, observed=False, verified=False, scope="NONE")
            if bool(session.transport.calls) != probe:
                p.append("google_report_probe_mismatch")
            if session.transport.mutation_calls() or list((session.workspace.state_dir / "intents").glob("*.json")):
                p.append("google_report_wrote_or_armed")
            add("F17", f"human_report_{report}_zero_target_probe", p, inv,
                {"state": state, "reason_code": reason}, {"transport_calls": len(session.transport.calls)})
        session.reset_trace()
        inv = session.cli(["google", "verify", "--serial", serial, "--human-report", "completed"])
        p = runner.standard_problems(session, inv, state="FAIL", reason="ACCOUNT_NOT_OBSERVED", write=False, observed=False, verified=False, scope="NONE")
        add("F17", "completed_but_current_account_count_zero", p, inv,
            {"state": "FAIL", "reason_code": "ACCOUNT_NOT_OBSERVED"})

    with CandidateSession(runtime, qa, "e0-f17-observed", serial, device=QaDevice(alias="qa-a", account_count=1)) as session:
        session.authorize()
        inv = session.cli(["google", "verify", "--serial", serial, "--human-report", "completed"])
        p = runner.standard_problems(session, inv, state="PASS", reason="GOOGLE_ACCOUNT_OBSERVED", write=False, observed=False, verified=True, scope="ACCOUNT_PRESENCE_ONLY")
        if session.transport.mutation_calls() or list((session.workspace.state_dir / "intents").glob("*.json")):
            p.append("google_observation_dispatched_or_armed")
        if any(c.args[0] == "shell" and len(c.args) > 1 and c.args[1] == "am" for c in session.transport.calls):
            p.append("google_verify_opened_ui")
        state_files = [p.name for p in session.workspace.state_dir.rglob("*") if p.is_file()]
        if any("google" in name.lower() or "baseline" in name.lower() for name in state_files):
            p.append("google_cross_call_baseline_file")
        add("F17", "completed_current_account_observed_no_added_by_tool_claim", p, inv,
            {"state": "PASS", "reason_code": "GOOGLE_ACCOUNT_OBSERVED", "write_dispatched": False, "observed_transition": False},
            {"observed_transition": inv.payload.get("observed_transition"), "state_file_count": len(state_files)})

    with CandidateSession(runtime, qa, "e0-f17-unavailable", serial, device=QaDevice(alias="qa-a", account_unavailable=True)) as session:
        session.authorize()
        inv = session.cli(["google", "verify", "--serial", serial, "--human-report", "completed"])
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="VERIFY_UNAVAILABLE", write=False, observed=False, verified=False, scope="NONE")
        add("F17", "completed_account_observation_unavailable_not_pass", p, inv,
            {"state": "BLOCKED", "reason_code": "VERIFY_UNAVAILABLE"})

    with CandidateSession(runtime, qa, "e0-f17-gms-missing", serial, device=QaDevice(alias="qa-a", current_ssid=ssid, has_usable_ip=True, packages={"com.google.android.gms": False, "com.google.android.gsf": True, "com.android.vending": True})) as session:
        session.authorize()
        inv = session.cli(["google", "guide", "--serial", serial])
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="GMS_UNAVAILABLE", write=False, observed=False, verified=False, scope="NONE")
        add("F17", "gms_missing_blocks_google_guide", p, inv,
            {"state": "BLOCKED", "reason_code": "GMS_UNAVAILABLE"})

    with CandidateSession(runtime, qa, "e0-f17-network-unavailable", serial, device=QaDevice(alias="qa-a", wifi_enabled=False)) as session:
        session.authorize()
        inv = session.cli(["google", "guide", "--serial", serial])
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="NETWORK_UNAVAILABLE", write=False, observed=False, verified=False, scope="NONE")
        if inv.payload.get("data") != {}:
            p.append("network_unavailable_data_not_empty")
        if session.transport.mutation_calls() or any(c.args[:2] == ("shell", "am") for c in session.transport.calls):
            p.append("network_unavailable_wrote_or_opened_ui")
        add("F17", "network_unavailable_guide_data_empty_zero_ui_or_write", p, inv,
            {"state": "BLOCKED", "reason_code": "NETWORK_UNAVAILABLE", "data": {}},
            {"data_keys": sorted(inv.payload.get("data", {}).keys())})


def run_api37_regressions(runner: G1Runner) -> None:
    """Cover both out-of-range bounds and every identity-preflight call site."""

    runtime = runner.runtime
    qa = runner.qa_contract
    s = runner.sentinels
    serial = "QA-CANDIDATE-A"
    ssid = s.restricted_input_only()
    add = runner.add
    from adbflow.redaction import canonical_device_key

    for sdk in (29, 37):
        label = f"API{sdk}"
        with CandidateSession(runtime, qa, f"qa-{label}-check", serial, device=QaDevice(alias="qa-a", sdk=sdk)) as session:
            session.authorize()
            inv = session.cli(["check", "--serial", serial])
            p = runner.standard_problems(session, inv, state="BLOCKED", reason="UNSUPPORTED_OS", write=False, observed=False, verified=False, scope="NONE")
            if inv.payload.get("data") != {} or inv.payload.get("observations") != {} or session.transport.mutation_calls():
                p.append("check_out_of_range_data_observation_or_write")
            add(label, "check_maps_out_of_range_to_contracted_UNSUPPORTED_OS", p, inv,
                {"state": "BLOCKED", "reason_code": "UNSUPPORTED_OS", "data": {}, "observations": {}})

        with CandidateSession(runtime, qa, f"qa-{label}-status", serial, device=QaDevice(alias="qa-a", sdk=sdk)) as session:
            session.authorize()
            inv = session.cli(["wifi", "status", "--serial", serial, "--ssid-stdin"], stdin_text=ssid + "\n")
            p = runner.standard_problems(session, inv, state="BLOCKED", reason="UNVERIFIED_COMBO", write=False, observed=False, verified=False, scope="NONE")
            if inv.payload.get("data") != {} or inv.payload.get("observations") != {} or session.transport.mutation_calls():
                p.append("status_out_of_range_data_observation_or_write")
            add(label, "wifi_status_maps_out_of_range_to_UNVERIFIED_COMBO", p, inv,
                {"state": "BLOCKED", "reason_code": "UNVERIFIED_COMBO", "data": {}, "observations": {}})

        with CandidateSession(runtime, qa, f"qa-{label}-guide", serial, device=QaDevice(alias="qa-a", sdk=sdk)) as session:
            session.authorize()
            inv = session.cli(["google", "guide", "--serial", serial])
            p = runner.standard_problems(session, inv, state="BLOCKED", reason="UNVERIFIED_COMBO", write=False, observed=False, verified=False, scope="NONE")
            if inv.payload.get("data") != {} or inv.payload.get("observations") != {} or session.transport.mutation_calls():
                p.append("guide_out_of_range_data_observation_or_write")
            add(label, "google_guide_maps_out_of_range_to_UNVERIFIED_COMBO", p, inv,
                {"state": "BLOCKED", "reason_code": "UNVERIFIED_COMBO", "data": {}, "observations": {}})

    with CandidateSession(runtime, qa, "qa-API37-dry", serial, device=QaDevice(alias="qa-a", sdk=37)) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(["wifi", "connect", "--serial", serial, "--security", "open", "--mode", "dry_run"], stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="NOT_RUN", reason="PLAN_ONLY", write=False, observed=False, verified=False, scope="PLAN_ONLY")
        if session.transport.calls or inv.stdin_position != 0 or list((session.workspace.state_dir / "intents").glob("*.json")):
            p.append("api37_dryrun_touched_identity_adb_or_intent")
        add("API37", "dry_run_zero_adb_plan_only_without_identity_preflight", p, inv,
            {"state": "NOT_RUN", "reason_code": "PLAN_ONLY", "write_dispatched": False})

    with CandidateSession(runtime, qa, "qa-API37-connect", serial, device=QaDevice(alias="qa-a", sdk=37)) as session:
        session.authorize(approve_ssid=ssid)
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="UNVERIFIED_COMBO", write=False, observed=False, verified=False, scope="NONE")
        if inv.payload.get("data") != {} or inv.payload.get("observations") != {} or session.transport.mutation_calls() or list((session.workspace.state_dir / "intents").glob("*.json")):
            p.append("api37_connect_no_pending_data_or_write_or_intent")
        add("API37", "wifi_connect_apply_no_pending_preflight_unverified_combo_zero_intent", p, inv,
            {"state": "BLOCKED", "reason_code": "UNVERIFIED_COMBO", "write_dispatched": False, "pending_intent_count": 0})

    with CandidateSession(runtime, qa, "qa-API37-connect-pending", serial, device=QaDevice(alias="qa-a", sdk=37)) as session:
        session.authorize(approve_ssid=ssid)
        key = canonical_device_key(serial)
        pending_before = session.service.intents.arm(key, session.clock.now())
        inv = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="UNVERIFIED_COMBO", write=False, observed=False, verified=False, scope="NONE")
        current = session.service.intents.pending(key)
        if inv.payload.get("data") != {} or inv.payload.get("observations") != {} or session.transport.mutation_calls() or not current or current.get("intent_id") != pending_before["intent_id"]:
            p.append("api37_connect_pending_not_preserved_or_touched")
        add("API37", "wifi_connect_apply_existing_pending_unverified_combo_preserves_no_new_write", p, inv,
            {"state": "BLOCKED", "reason_code": "UNVERIFIED_COMBO", "write_dispatched": False, "pending_intent_count": 1})

    with CandidateSession(runtime, qa, "qa-API37-recover", serial, device=QaDevice(alias="qa-a", sdk=37)) as session:
        session.authorize()
        key = canonical_device_key(serial)
        pending_before = session.service.intents.arm(key, session.clock.now())
        inv = session.cli(["wifi", "recover", "--serial", serial, "--ssid-stdin"], stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="UNVERIFIED_COMBO", write=False, observed=False, verified=False, scope="NONE")
        current = session.service.intents.pending(key)
        if inv.payload.get("data") != {} or inv.payload.get("observations") != {} or session.transport.mutation_calls() or not current or current.get("intent_id") != pending_before["intent_id"]:
            p.append("api37_recover_pending_not_preserved_or_touched")
        add("API37", "wifi_recover_pending_unverified_combo_preserves_pending_zero_write", p, inv,
            {"state": "BLOCKED", "reason_code": "UNVERIFIED_COMBO", "write_dispatched": False, "pending_intent_count": 1})

    with CandidateSession(runtime, qa, "qa-API37-manual-completed", serial, device=QaDevice(alias="qa-a", sdk=37)) as session:
        session.authorize()
        inv = session.cli(["wifi", "manual", "--serial", serial, "--security", "wpa2", "--human-report", "completed", "--ssid-stdin"], stdin_text=ssid + "\n")
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="UNVERIFIED_COMBO", write=False, observed=False, verified=False, scope="NONE")
        if inv.payload.get("data") != {} or inv.payload.get("observations") != {} or session.transport.mutation_calls():
            p.append("api37_manual_completed_data_observation_or_write")
        add("API37", "wifi_manual_completed_unverified_combo_zero_write", p, inv,
            {"state": "BLOCKED", "reason_code": "UNVERIFIED_COMBO", "write_dispatched": False, "data": {}, "observations": {}})

    with CandidateSession(runtime, qa, "qa-API37-google-verify-completed", serial, device=QaDevice(alias="qa-a", sdk=37)) as session:
        session.authorize()
        inv = session.cli(["google", "verify", "--serial", serial, "--human-report", "completed"])
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="UNVERIFIED_COMBO", write=False, observed=False, verified=False, scope="NONE")
        if inv.payload.get("data") != {} or inv.payload.get("observations") != {} or session.transport.mutation_calls():
            p.append("api37_google_verify_completed_data_observation_or_write")
        add("API37", "google_verify_completed_unverified_combo_zero_write", p, inv,
            {"state": "BLOCKED", "reason_code": "UNVERIFIED_COMBO", "write_dispatched": False, "data": {}, "observations": {}})


def wait_marker(path: Path, timeout_s: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if path.exists():
            return True
        time.sleep(0.01)
    return False


def run_process_cases(runner: G1Runner, candidate_root: Path) -> None:
    runtime = runner.runtime
    qa = runner.qa_contract
    s = runner.sentinels
    serial = "QA-CANDIDATE-A"
    ssid = s.restricted_input_only()
    module_root = Path(__file__).resolve().parents[2]

    # F10 cross-process lock ownership, bounded wait, and hard-kill release.
    session = CandidateSession(runtime, qa, "e0-f10-cross", serial)
    try:
        session.authorize()
        marker = session.workspace.candidate_tmp / "child-lock-call.marker"
        holder = subprocess.Popen(
            [
                sys.executable, "-m", "qa.stage1.candidate_g1",
                "--worker", "lock-hold", "--candidate-root", str(candidate_root),
                "--state-dir", str(session.workspace.state_dir), "--serial", serial,
                "--marker", str(marker),
            ],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            cwd=str(module_root),
        )
        started = wait_marker(marker)
        session.reset_trace()
        inv = session.cli(["check", "--serial", serial, "--lock-wait-ms", "50"])
        p = runner.standard_problems(session, inv, state="BLOCKED", reason="DEVICE_LOCKED", write=False, observed=False, verified=False, scope="NONE")
        if not started:
            p.append("child_lock_holder_never_reached_locked_call")
        if session.transport.calls:
            p.append("cross_process_lock_loser_reached_adb")
        if not session.clock.sleep_calls or sum(session.clock.sleep_calls) > 0.06:
            p.append("bounded_lock_wait_violation")
        runner.add("F10", "cross_process_holder_bounded_lock_wait_zero_loser_adb", p, inv,
                   {"state": "BLOCKED", "reason_code": "DEVICE_LOCKED"},
                   {"lock_wait_sleep_total": sum(session.clock.sleep_calls)})
        holder.kill()
        holder.wait(timeout=3)
        session.reset_trace()
        after_kill = session.cli(["check", "--serial", serial])
        p = runner.standard_problems(session, after_kill, state="PASS", reason="DEVICE_BASELINE_VERIFIED", write=False, observed=False, verified=True, scope="DEVICE_BASELINE")
        lock_files = list((session.workspace.state_dir / "locks").glob("*.lock"))
        if not lock_files:
            p.append("lock_file_did_not_persist_after_kill")
        runner.add("F10", "hard_kill_releases_real_os_lock_without_pid_ownership", p, after_kill,
                   {"state": "PASS", "reason_code": "DEVICE_BASELINE_VERIFIED"},
                   {"child_returncode": holder.returncode, "stale_lock_files": len(lock_files)})
    finally:
        session.close()

    # F06/F10 process death at bottom-level dispatch boundary.
    session = CandidateSession(runtime, qa, "e0-f06-hardkill", serial)
    try:
        session.authorize(approve_ssid=ssid)
        marker = session.workspace.candidate_tmp / "child-dispatch.marker"
        worker = subprocess.Popen(
            [
                sys.executable, "-m", "qa.stage1.candidate_g1",
                "--worker", "intent-dispatch", "--candidate-root", str(candidate_root),
                "--state-dir", str(session.workspace.state_dir), "--serial", serial,
                "--marker", str(marker),
            ],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            cwd=str(module_root),
        )
        assert worker.stdin is not None
        worker.stdin.write((ssid + "\n").encode("utf-8"))
        worker.stdin.flush()
        worker.stdin.close()
        started = wait_marker(marker)
        worker.kill()
        worker.wait(timeout=3)
        pending = list((session.workspace.state_dir / "intents").glob("*.json"))
        p = []
        if not started or len(pending) != 1 or json.loads(pending[0].read_text()).get("phase") != "armed":
            p.append("hard_kill_did_not_leave_armed_intent_after_dispatch_boundary")
        if worker.returncode == 0:
            p.append("killed_worker_returned_zero")
        runner.checks.append({
            "case": "F06", "name": "hard_kill_at_bottom_adb_dispatch_boundary_leaves_armed_intent",
            "passed": not p, "details": sorted(set(p)),
            "expected": {"runner": "no product exit code; armed intent remains"},
            "actual": {"worker_returncode": worker.returncode, "pending_phase": "armed" if pending else None},
            "extra": {"runner_interrupted": True},
        })

        session.reset_trace()
        blocked = session.cli(OPEN_ARGV, stdin_text=ssid + "\n")
        bp = runner.standard_problems(session, blocked, state="BLOCKED", reason="PENDING_INTENT", write=False, observed=False, verified=False, scope="NONE")
        if session.transport.mutation_calls():
            bp.append("pending_intent_new_write_was_dispatched")
        runner.add("F06", "next_same_device_write_blocked_by_surviving_intent", bp, blocked,
                   {"state": "BLOCKED", "reason_code": "PENDING_INTENT"},
                   {"mutation_calls": len(session.transport.mutation_calls())})

        session.primary.current_ssid = ssid
        session.primary.has_usable_ip = True
        session.reset_trace()
        recovered = session.cli(["wifi", "recover", "--serial", serial, "--ssid-stdin"], stdin_text=ssid + "\n")
        rp = runner.standard_problems(session, recovered, state="PASS", reason="INTENT_VERIFIED_SATISFIED", write=False, observed=False, verified=True, scope="ASSOCIATION_AND_USABLE_IP")
        if session.transport.mutation_calls() or list((session.workspace.state_dir / "intents").glob("*.json")):
            rp.append("recover_after_hard_kill_dispatched_or_left_pending")
        runner.add("F06", "fresh_process_style_recover_trusted_read_archives_pending", rp, recovered,
                   {"state": "PASS", "reason_code": "INTENT_VERIFIED_SATISFIED", "write_dispatched": False, "observed_transition": False})
    finally:
        session.close()

    # F07 actual candidate SubprocessAdbTransport with QA-only hanging/spewing process.
    probe = Path(__file__).with_name("e0_process_probe.py")
    for mode, limit, accepted_statuses in (
        ("hang", 4096, {"timeout"}), ("spew", 256, {"output_limit", "timeout"}),
    ):
        transport = runtime.SubprocessAdbTransport(
            program=Path(sys.executable), leading_args=(str(probe), mode), clock=runtime.SystemClock()
        )
        started = time.monotonic()
        result = transport.run_device(
            serial, ("shell", "cmd", "wifi", "status"),
            timeout_seconds=0.2 if mode == "hang" else 2.0,
            cancel=runtime.CancelToken(), output_limit=limit,
        )
        elapsed = time.monotonic() - started
        problems = []
        if result.status.value not in accepted_statuses or not result.initiated:
            problems.append("candidate_subprocess_timeout_or_output_limit_status_mismatch")
        if elapsed > 2.5:
            problems.append("candidate_subprocess_timeout_wall_clock_unbounded")
        runner.checks.append({
            "case": "F07", "name": f"candidate_subprocess_{mode}_bounded_timeout_output_limit",
            "passed": not problems, "details": sorted(set(problems)),
            "expected": {"status_in": sorted(accepted_statuses), "initiated": True},
            "actual": {"status": result.status.value, "initiated": result.initiated,
                       "returncode": result.returncode, "stdout_bytes": len(result.stdout)},
            "extra": {"wall_elapsed_s": round(elapsed, 3), "output_limit": limit},
        })


def worker_main(kind: str, args: argparse.Namespace) -> int:
    runtime = CandidateRuntime(Path(args.candidate_root))
    state_root = runtime.SecureStateRoot(Path(args.state_dir))
    recorder = SurfaceRecorder(Path(args.state_dir).parent / "qa-worker-temp")
    device = QaDevice(alias="qa-a")
    marker = Path(args.marker)
    transport = QaCandidateTransport(
        runtime, recorder, {args.serial: device},
        block_first_marker=marker if kind == "lock-hold" else None,
        block_connect_marker=marker if kind == "intent-dispatch" else None,
    )
    clock = QaClock()
    service = runtime.AdbFlowService(
        transport=transport, clock=clock, state_root=state_root,
        certified=runtime.CertifiedMatrix(frozenset({(34, "laboem")})),
        cancel=runtime.CancelToken(),
    )
    context = runtime.CLIContext(service, clock)
    if kind == "lock-hold":
        argv = ["check", "--serial", args.serial]
        stdin_text = ""
    elif kind == "intent-dispatch":
        raw = sys.stdin.buffer.readline()
        try:
            stdin_text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            return 65
        argv = OPEN_ARGV[:]
        argv[3] = args.serial
    else:
        return 64
    out, err = io.StringIO(), io.StringIO()
    runtime.run_cli(argv, context=context, stdin=io.StringIO(stdin_text), stdout=out, stderr=err)
    return 0 if out.getvalue() else 70


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-root", type=Path, default=Path("artifacts/candidate-1df61a0"))
    parser.add_argument("--candidate-commit", default="1df61a00bd4ba8eb54853603d59335c385a6016a")
    parser.add_argument("--evidence", type=Path, default=None)
    parser.add_argument("--worker", choices=["lock-hold", "intent-dispatch"], default=None)
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--serial", default="QA-CANDIDATE-A")
    parser.add_argument("--marker", type=Path)
    args = parser.parse_args(argv)
    if args.worker:
        if not args.state_dir or not args.marker:
            return 64
        return worker_main(args.worker, args)
    qa_contract = load_frozen_contract()
    if qa_contract.commit != FROZEN_COMMIT:
        raise SystemExit("QA frozen contract commit mismatch")
    runtime = CandidateRuntime(args.candidate_root)
    runner = G1Runner(runtime, qa_contract, SyntheticSentinels())
    run_cases(runner)
    run_api37_regressions(runner)
    run_process_cases(runner, args.candidate_root)
    groups: dict[str, Any] = {}
    for fid in [f"F{i:02d}" for i in range(1, 18)]:
        selected = [c for c in runner.checks if c["case"] == fid]
        failed = [c for c in selected if not c["passed"]]
        verdict = "NOT_RUN" if not selected else ("PASS" if not failed else "FAIL")
        groups[fid] = {
            "verdict": verdict, "checks_passed": len(selected) - len(failed),
            "checks_total": len(selected), "failed_checks": [c["name"] for c in failed],
        }
    out_of_range_groups: dict[str, Any] = {}
    for label in ("API29", "API37"):
        selected = [c for c in runner.checks if c["case"] == label]
        failed = [c for c in selected if not c["passed"]]
        out_of_range_groups[label] = {
            "verdict": "NOT_RUN" if not selected else ("PASS" if not failed else "FAIL"),
            "checks_passed": len(selected) - len(failed),
            "checks_total": len(selected),
            "failed_checks": [c["name"] for c in failed],
        }
    total = len(runner.checks)
    passed = sum(c["passed"] for c in runner.checks)
    evidence = {
        "kind": "independent-candidate-g1",
        "candidate": {
            "commit": args.candidate_commit, "extraction": "git -c core.autocrlf=false archive --format=tar",
            "source_root": str(args.candidate_root) + " (gitignored exact immutable-tree extraction)",
        },
        "contract": {"commit": qa_contract.commit, "git_blob": qa_contract.git_blob, "sha256": qa_contract.sha256},
        "host": {"python": platform.python_version(), "os": platform.system()},
        "run_method": "QA-owned Clock and AdbTransport injected through public AdbFlowService/CLIContext/run_cli; QA-owned process probe through explicit SubprocessAdbTransport constructor",
        "developer_background_not_used_as_evidence": {
            "doc": "docs/phase1/evidence/g1-results.md in immutable snapshot", "reported_unittests": 82,
            "status": "developer self-test background only; QA did not rerun developer test_*.py",
        },
        "real_g2": "NOT_RUN: no real adb/device/authorization/lock/write command performed",
        "summary": {"checks_passed": passed, "checks_total": total, "failed": total - passed},
        "cases": groups,
        "out_of_range_api_regression": out_of_range_groups,
        "checks": runner.checks,
        "g1_signing_opinion": "SIGN" if passed == total and all(v["verdict"] == "PASS" for v in groups.values()) and all(v["verdict"] == "PASS" for v in out_of_range_groups.values()) else "DO_NOT_SIGN",
    }
    if args.evidence is not None:
        args.evidence.parent.mkdir(parents=True, exist_ok=True)
        args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Independent candidate G1: {evidence['g1_signing_opinion']}")
    print(f"candidate: {args.candidate_commit}; checks: {passed}/{total}; failed: {total-passed}")
    print("F01-F17: " + " ".join(f"{fid}={groups[fid]['verdict']}" for fid in groups))
    print("API out-of-range regressions: " + " ".join(f"{k}={v['verdict']}({v['checks_passed']}/{v['checks_total']})" for k, v in out_of_range_groups.items()))
    for check in runner.checks:
        if not check["passed"]:
            print(f"FAIL {check['case']} {check['name']} {','.join(check['details'])} actual={check['actual']}")
    if args.evidence is not None:
        print(f"evidence: {args.evidence}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
