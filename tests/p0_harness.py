"""Offline P0 harness primitives built only from public test seams.

Nothing here changes production behavior. Faults are injected by replacing the
service's collaborators in tests; process fixtures and all output live in a
system temporary directory supplied by the runner.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from adbflow.auth import AuthorizationStore
from adbflow.certified import CertifiedMatrix
from adbflow.clock import CancelToken, SystemClock
from adbflow.cli import CLIContext, run_cli
from adbflow.intents import IntentStore
from adbflow.locking import LockInfrastructureError
from adbflow.redaction import canonical_device_key
from adbflow.state import SecureStateRoot, StateSecurityError
from adbflow.transport import SubprocessAdbTransport
from adbflow.workflow import AdbFlowService

from tests.helpers import FakeClock, FakeTransport, Harness, identity_responses, wifi_status_text


CR_SERIAL = "CR-SERIAL-01"
CR_SERIAL_OTHER = "CR-SERIAL-02"
CR_SSID_A = "CR-SSID-A"
CR_SSID_B = "CR-SSID-B"
FAKE_ADB = Path(__file__).with_name("p0_fake_adb.py")


def make_p0_harness() -> Harness:
    temp = tempfile.TemporaryDirectory(prefix="adbflow-p0-inproc-")
    root = SecureStateRoot(Path(temp.name))
    store = AuthorizationStore(root)
    transport = FakeTransport()
    clock = FakeClock()
    cancel = CancelToken()
    matrix = CertifiedMatrix.for_tests([{"sdk": 34, "oem": "CR-OEM"}])
    service = AdbFlowService(transport=transport, clock=clock, state_root=root, certified=matrix, cancel=cancel)
    actions = ["check", "wifi_status", "wifi_open_apply", "wifi_protected_verify", "wifi_recover", "google_guide", "google_verify"]
    store.register(
        serial=CR_SERIAL, alias="CR-ALIAS-01", ttl_minutes=120, purpose="phase1-acceptance", actions=actions,
        observed_inventory={"model": "CR-MODEL", "product": "CR-PRODUCT", "device": "CR-DEVICE"}, now=clock.now(),
    )
    identity_responses(transport, manufacturer="CR-OEM", brand="CR-BRAND", model="CR-MODEL", product="CR-PRODUCT", device="CR-DEVICE")
    return Harness(temp, root, store, transport, clock, cancel, service)


def outcome_facts(outcome: object) -> dict[str, object]:
    envelope = outcome.envelope()  # type: ignore[attr-defined]
    observations = outcome.observations  # type: ignore[attr-defined]
    pending_count = observations.get("pending_intent_count") if isinstance(observations, dict) else None
    return {
        "state": envelope["state"],
        "reason": envelope["reason_code"],
        "write_dispatched": envelope["write_dispatched"],
        "observed_transition": envelope["observed_transition"],
        "verified": envelope["verified"],
        "verified_scope": envelope["verified_scope"],
        "manual": envelope["manual_action"],
        "next_action": envelope["next"]["action"] if envelope["next"] else None,
        "pending_count": pending_count,
    }


def record_actual(case_id: str, facts: dict[str, object]) -> None:
    target = os.environ.get("ADBFLOW_P0_OBSERVATION_FILE")
    if not target:
        return
    payload = {"test_id": case_id, "actual": facts}
    Path(target).write_text(json.dumps(payload, ensure_ascii=True, sort_keys=True), encoding="ascii")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8192), b""):
            digest.update(block)
    return digest.hexdigest()


def pending_file(harness: Harness, serial: str = CR_SERIAL) -> Path:
    return harness.root.root / "intents" / f"{canonical_device_key(serial)}.json"


def pending_snapshot(harness: Harness, serial: str = CR_SERIAL) -> dict[str, object]:
    path = pending_file(harness, serial)
    if not path.exists():
        return {"exists": False}
    record = json.loads(path.read_text(encoding="utf-8"))
    return {
        "exists": True,
        "sha256": file_sha256(path),
        "intent_id": record.get("intent_id"),
        "phase": record.get("phase"),
    }


def history_records(harness: Harness) -> list[dict[str, str]]:
    folder = harness.root.root / "intent-history"
    if not folder.exists():
        return []
    records: list[dict[str, str]] = []
    pattern = re.compile(r"^([0-9a-f-]{36})\.(aborted|verified|rejected|mismatch|operator-disposed)\.json$")
    for path in sorted(folder.iterdir(), key=lambda item: item.name):
        match = pattern.fullmatch(path.name)
        if match:
            records.append({"intent_id": match.group(1), "resolution": match.group(2)})
    return records


def marker_events(path: Path) -> list[str]:
    if not path.exists():
        return []
    events: list[str] = []
    for line in path.read_text(encoding="ascii").splitlines():
        if line.strip():
            item = json.loads(line)
            if isinstance(item.get("event"), str):
                events.append(item["event"])
    return events


class FaultIntentStore(IntentStore):
    """One-shot fault wrapper that records only UUIDs and phase transitions."""

    def __init__(self, state: SecureStateRoot, *, fault: str | None = None) -> None:
        super().__init__(state)
        self.fault = fault
        self.armed_ids: list[str] = []
        self.dispatched_ids: list[str] = []
        self.archive_attempts: list[dict[str, str]] = []

    def _consume(self, name: str) -> None:
        if self.fault == name:
            self.fault = None
            raise StateSecurityError("synthetic one-shot fault")

    def arm(self, device_key: str, now):  # type: ignore[no-untyped-def]
        record = super().arm(device_key, now)
        self.armed_ids.append(str(record["intent_id"]))
        return record

    def mark_dispatched(self, record):  # type: ignore[no-untyped-def]
        self.dispatched_ids.append(str(record["intent_id"]))
        self._consume("mark_dispatched")
        return super().mark_dispatched(record)

    def archive(self, record, resolution: str) -> None:
        self.archive_attempts.append({"intent_id": str(record["intent_id"]), "resolution": resolution})
        self._consume("archive")
        super().archive(record, resolution)


class OnceFailingRelease:
    """Delegates a real OS acquire/release, then reports one local exception."""

    def __init__(self, real: object) -> None:
        self.real = real
        self.fail_next_release = True

    def try_acquire(self, path: Path):  # type: ignore[no-untyped-def]
        return self.real.try_acquire(path)  # type: ignore[attr-defined]

    def release(self, handle: object) -> None:
        self.real.release(handle)  # type: ignore[attr-defined]
        if self.fail_next_release:
            self.fail_next_release = False
            raise LockInfrastructureError("synthetic release fault")


class Gate:
    """Thread-safe test barrier used by in-process and CLI handlers."""

    def __init__(self) -> None:
        self.reached = threading.Event()
        self.released = threading.Event()

    def enter(self, timeout: float = 5.0) -> bool:
        self.reached.set()
        return self.released.wait(timeout)

    def wait_reached(self, timeout: float = 5.0) -> bool:
        return self.reached.wait(timeout)

    def release(self) -> None:
        self.released.set()


def install_service_intent_fault(service: AdbFlowService, state: SecureStateRoot, fault: str) -> FaultIntentStore:
    store = FaultIntentStore(state, fault=fault)
    service.intents = store  # type: ignore[assignment]
    return store


def install_service_release_fault(service: AdbFlowService) -> OnceFailingRelease:
    faulting = OnceFailingRelease(service.locks._os_lock)  # noqa: SLF001 - public test seam is collaborator injection.
    service.locks._os_lock = faulting  # type: ignore[assignment]  # noqa: SLF001
    return faulting


class ProcessFixtureBuilder:
    """Builds a JSON fixture consumed by the synthetic child executable."""

    def __init__(self, work: Path, *, serial: str = CR_SERIAL) -> None:
        self.work = work
        self.serial = serial
        self.fixture_path = work / "p0-adb-fixture.json"
        self.marker_path = work / "p0-markers.jsonl"
        self.state_path = work / "p0-sequence-state"
        self.responses: list[dict[str, object]] = []

    @staticmethod
    def _encoded(value: bytes | str) -> str:
        raw = value.encode("utf-8") if isinstance(value, str) else value
        return base64.b64encode(raw).decode("ascii")

    def add(self, match: Iterable[str], *, stdout: bytes | str = "", stderr: bytes | str = "",
            stdout_chunks: Iterable[bytes] = (), stderr_chunks: Iterable[bytes] = (), returncode: int = 0,
            sleep: float = 0.0, trailing_sleep: float = 0.0, chunk_delay: float = 0.0,
            hold_stdout: float = 0.0, start_marker: str | None = None, exit_marker: str | None = None,
            grandchild_exit_marker: str | None = None) -> None:
        response: dict[str, object] = {
            "match": list(match), "returncode": int(returncode), "stdout_b64": self._encoded(stdout),
            "stderr_b64": self._encoded(stderr),
        }
        chunks = list(stdout_chunks)
        if chunks:
            response["stdout_chunks_b64"] = [self._encoded(item) for item in chunks]
        stderr_parts = list(stderr_chunks)
        if stderr_parts:
            response["stderr_chunks_b64"] = [self._encoded(item) for item in stderr_parts]
        if sleep:
            response["sleep"] = float(sleep)
        if trailing_sleep:
            response["trailing_sleep"] = float(trailing_sleep)
        if chunk_delay:
            response["chunk_delay_seconds"] = float(chunk_delay)
        if hold_stdout:
            response["hold_stdout_seconds"] = float(hold_stdout)
        if start_marker:
            response["start_marker"] = start_marker
        if exit_marker:
            response["exit_marker"] = exit_marker
        if grandchild_exit_marker:
            response["grandchild_exit_marker"] = grandchild_exit_marker
        self.responses.append(response)

    def device(self, *args: str, **kwargs: object) -> None:
        self.add(("-s", self.serial, *args), **kwargs)

    def write(self) -> Path:
        payload = {
            "responses": self.responses,
            "marker_path": str(self.marker_path),
            "state_path": str(self.state_path),
        }
        self.fixture_path.write_text(json.dumps(payload, ensure_ascii=True), encoding="ascii")
        return self.fixture_path


def add_process_identity(builder: ProcessFixtureBuilder, *, sdk: str = "34") -> None:
    values = (
        (("get-state",), "device\n"),
        (("shell", "id", "-u"), "2000\n"),
        (("shell", "getprop", "ro.build.version.sdk"), sdk + "\n"),
        (("shell", "getprop", "ro.build.version.release"), "14\n"),
        (("shell", "getprop", "ro.product.manufacturer"), "CR-OEM\n"),
        (("shell", "getprop", "ro.product.brand"), "CR-BRAND\n"),
        (("shell", "getprop", "ro.product.model"), "CR-MODEL\n"),
        (("shell", "getprop", "ro.product.name"), "CR-PRODUCT\n"),
        (("shell", "getprop", "ro.product.device"), "CR-DEVICE\n"),
    )
    for args, output in values:
        builder.device(*args, stdout=output)


def add_process_conflicts(builder: ProcessFixtureBuilder, *, connectivity: bytes | str = b"NetworkAgentInfo transports: WIFI\n") -> None:
    builder.device("shell", "cmd", "wifi", "help", stdout=b"status\nconnect-network <ssid> open|owe|wpa2|wpa3 [<passphrase>]\n")
    builder.device("shell", "settings", "get", "global", "airplane_mode_on", stdout=b"0\n")
    builder.device("shell", "settings", "get", "global", "http_proxy", stdout=b"null\n")
    builder.device("shell", "settings", "get", "global", "global_http_proxy_host", stdout=b"null\n")
    builder.device("shell", "dumpsys", "connectivity", stdout=connectivity)


@dataclass
class ProcessHarness:
    temp: tempfile.TemporaryDirectory[str]
    root: SecureStateRoot
    store: AuthorizationStore
    clock: FakeClock
    cancel: CancelToken
    service: AdbFlowService
    builder: ProcessFixtureBuilder
    transport: SubprocessAdbTransport
    closed: bool = False

    @property
    def marker_path(self) -> Path:
        return self.builder.marker_path

    def write_fixture(self) -> None:
        self.builder.write()

    def cli(self, argv: list[str], *, stdin_text: str = "") -> tuple[int, dict[str, object], str, str]:
        out, err = io.StringIO(), io.StringIO()
        rc = run_cli(argv, context=CLIContext(self.service, self.clock), stdin=io.StringIO(stdin_text), stdout=out, stderr=err)
        return rc, json.loads(out.getvalue()), out.getvalue(), err.getvalue()

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.temp.cleanup()


def make_process_harness(*, actions: list[str] | None = None) -> ProcessHarness:
    temp = tempfile.TemporaryDirectory(prefix="adbflow-p0-process-")
    work = Path(temp.name)
    builder = ProcessFixtureBuilder(work)
    root = SecureStateRoot(work / "state")
    store = AuthorizationStore(root)
    clock = FakeClock()
    cancel = CancelToken()
    transport = SubprocessAdbTransport(Path(sys.executable), leading_args=(str(FAKE_ADB), str(builder.fixture_path)), clock=SystemClock())
    matrix = CertifiedMatrix.for_tests([{"sdk": 34, "oem": "CR-OEM"}])
    service = AdbFlowService(transport=transport, clock=clock, state_root=root, certified=matrix, cancel=cancel)
    all_actions = actions or ["check", "wifi_status", "wifi_open_apply", "wifi_protected_verify", "wifi_recover", "google_guide", "google_verify"]
    store.register(
        serial=CR_SERIAL, alias="CR-ALIAS-01", ttl_minutes=120, purpose="phase1-acceptance", actions=all_actions,
        observed_inventory={"model": "CR-MODEL", "product": "CR-PRODUCT", "device": "CR-DEVICE"}, now=clock.now(),
    )
    store.approve_open(CR_SERIAL, CR_SSID_A, "CR-APPROVAL-A", clock.now())
    return ProcessHarness(temp, root, store, clock, cancel, service, builder, transport)


def status_with_route(address: str = "192.0.2.10") -> str:
    return (
        "Wifi is enabled\n"
        f'WifiInfo: SSID: "{CR_SSID_A}", BSSID: 02:00:00:00:00:01, IP: /0.0.0.0, '
        f"Route:/{address}, Supplicant state: COMPLETED\n"
    )


def mixed_saved_current_status(address: str = "192.0.2.10") -> str:
    return (
        "Wifi is enabled\n"
        f'SavedNetwork: SSID: "{CR_SSID_A}", security: OPEN\n'
        f"WifiInfo: SSID: <unknown ssid>, IP: /0.0.0.0, Route:/{address}, Supplicant state: COMPLETED\n"
    )


def unknown_only_status() -> str:
    return "Wifi is enabled\n"


def stable_target_status(ssid: str, ip: str = "192.0.2.10") -> str:
    return wifi_status_text(ssid, ip=ip)


def minimal_target_ip_status(ssid: str, ip: str = "192.0.2.10") -> str:
    """Target association/IP record without unrelated BSSID/MAC fields."""
    return (
        "Wifi is enabled\n"
        f'WifiInfo: SSID: "{ssid}", IP: /{ip}, Supplicant state: COMPLETED\n'
    )
