from __future__ import annotations

import io
import tempfile
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable

from adbflow.auth import AuthorizationStore
from adbflow.certified import CertifiedMatrix
from adbflow.clock import CancelToken, Clock
from adbflow.cli import CLIContext, run_cli
from adbflow.state import SecureStateRoot
from adbflow.transport import AdbTransport, ResultStatus, TransportResult
from adbflow.workflow import AdbFlowService


SERIAL = "SYNTHETIC-SERIAL-01"
OTHER_SERIAL = "SYNTHETIC-SERIAL-02"
SSID = "lab-open-network"
PASSWORD_SENTINEL = "SYNTHETIC_SENTINEL_PASSWORD_F14_DO_NOT_ECHO"
TOKEN_SENTINEL = "SYNTHETIC_SENTINEL_TOKEN_F14_DO_NOT_ECHO"


class FakeClock:
    def __init__(self, start: datetime | None = None) -> None:
        self._now = start or datetime(2026, 12, 28, 8, 0, tzinfo=timezone.utc)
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


def result(status: ResultStatus, *, initiated: bool, returncode: int | None = None, stdout: bytes = b"", permission: bool = False, stderr: bool = False) -> TransportResult:
    return TransportResult(status, initiated, returncode=returncode, stdout=stdout, permission_denied=permission, stderr_present=stderr)


Handler = Callable[[str, tuple[str, ...], CancelToken], TransportResult]


class FakeTransport(AdbTransport):
    def __init__(self) -> None:
        self.calls: list[tuple[str, ...]] = []
        self.host_calls: list[tuple[str, ...]] = []
        self.device_calls: list[tuple[str, ...]] = []
        self._handlers: dict[str, deque[TransportResult | Handler]] = defaultdict(deque)
        self.default_handlers: dict[str, TransportResult | Handler] = {}
        self.verify_trust_error: Exception | None = None
        self.verify_count = 0
        self._popen_admission: Callable[[], None] | None = None
        self._popen_resume_commit: Callable[[], None] | None = None

    def set_popen_admission(self, callback: Callable[[], None] | None) -> None:
        self._popen_admission = callback

    def set_popen_resume_commit(self, callback: Callable[[], None] | None) -> None:
        self._popen_resume_commit = callback

    def verify_trust(self) -> None:
        self.verify_count += 1
        if self.verify_trust_error is not None:
            raise self.verify_trust_error

    def on(self, args: Iterable[str] | str, response: TransportResult | Handler) -> "FakeTransport":
        key = args if isinstance(args, str) else " ".join(args)
        self._handlers[key].append(response)
        return self

    def always(self, args: Iterable[str] | str, response: TransportResult | Handler) -> "FakeTransport":
        key = args if isinstance(args, str) else " ".join(args)
        self.default_handlers[key] = response
        return self

    def _execute(self, key: str, serial: str, args: tuple[str, ...], cancel: CancelToken) -> TransportResult:
        queue = self._handlers.get(key)
        response = queue.popleft() if queue else self.default_handlers.get(key)
        if response is None:
            return TransportResult(ResultStatus.LAUNCH_ERROR, initiated=False)
        if callable(response):
            return response(serial, args, cancel)
        return response

    def run_host(self, args, *, timeout_seconds, cancel, output_limit=256 * 1024) -> TransportResult:
        key = " ".join(args)
        self.host_calls.append(args)
        self.calls.append(args)
        return self._execute(key, "", tuple(args), cancel)

    def run_device(self, serial, args, *, timeout_seconds, cancel, output_limit=2 * 1024 * 1024) -> TransportResult:
        key = " ".join(args)
        full = ("-s", serial, *args)
        self.device_calls.append(full)
        self.calls.append(full)
        gated = "connect-network" in args and self._popen_admission is not None
        try:
            result = self._execute(key, serial, tuple(args), cancel)
        except BaseException:
            if gated:
                # The simulated mutation handler runs after its Popen boundary;
                # an exception here is a post-resume adapter fault.
                self._popen_admission()
                if self._popen_resume_commit is not None:
                    try:
                        self._popen_resume_commit()
                    except BaseException:
                        pass
            raise
        if gated and result.initiated:
            self._popen_admission()
            if self._popen_resume_commit is not None:
                try:
                    self._popen_resume_commit()
                except BaseException:
                    pass
        return result

    def mutation_calls(self) -> list[tuple[str, ...]]:
        return [call for call in self.device_calls if "connect-network" in call]


def identity_responses(transport: FakeTransport, *, sdk: str = "34", manufacturer: str = "LabOEM", model: str = "LabModel", product: str = "LabProduct", device: str = "labdev", uid: str = "2000") -> None:
    transport.always("get-state", ok("device\n"))
    transport.always(("shell", "id", "-u"), ok(uid + "\n"))
    transport.always(("shell", "getprop", "ro.build.version.sdk"), ok(sdk + "\n"))
    transport.always(("shell", "getprop", "ro.build.version.release"), ok("14\n"))
    transport.always(("shell", "getprop", "ro.product.manufacturer"), ok(manufacturer + "\n"))
    transport.always(("shell", "getprop", "ro.product.brand"), ok("Lab\n"))
    transport.always(("shell", "getprop", "ro.product.model"), ok(model + "\n"))
    transport.always(("shell", "getprop", "ro.product.name"), ok(product + "\n"))
    transport.always(("shell", "getprop", "ro.product.device"), ok(device + "\n"))


def wifi_status_text(ssid: str | None = None, *, ip: str | None = None, enabled: bool = True) -> str:
    if not enabled:
        return "Wifi is disabled\n"
    header = "Wifi is enabled\n"
    if ssid is None:
        return header + "WifiInfo: SSID: <unknown ssid>, Supplicant state: DISCONNECTED, IP: /0.0.0.0\n"
    state = "COMPLETED" if ip else "ASSOCIATING"
    return header + f'WifiInfo: SSID: "{ssid}", BSSID: 02:00:00:00:00:01, MAC: 02:00:00:00:00:02, IP: /{ip or "0.0.0.0"}, Supplicant state: {state}\n'


def conflict_responses(
    transport: FakeTransport,
    *,
    airplane: str = "0",
    proxy: str = "null",
    connectivity: str = (
        "NetworkAgentInfo transports: WIFI\n"
        "VPN transport: CLEAR\n"
        "Captive portal: CLEAR\n"
    ),
) -> None:
    transport.always(("shell", "cmd", "wifi", "help"), ok("status\nconnect-network <ssid> open|owe|wpa2|wpa3 [<passphrase>]\n"))
    transport.always(("shell", "settings", "get", "global", "airplane_mode_on"), ok(airplane + "\n"))
    transport.always(("shell", "settings", "get", "global", "http_proxy"), ok(proxy + "\n"))
    transport.always(("shell", "settings", "get", "global", "global_http_proxy_host"), ok("null\n"))
    transport.always(("shell", "dumpsys", "connectivity"), ok(connectivity))


@dataclass
class Harness:
    temp: tempfile.TemporaryDirectory[str]
    root: SecureStateRoot
    store: AuthorizationStore
    transport: FakeTransport
    clock: FakeClock
    cancel: CancelToken
    service: AdbFlowService
    closed: bool = False

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.temp.cleanup()

    def cli(self, argv: list[str], *, stdin_text: str = "") -> tuple[int, dict[str, object], str, str]:
        from adbflow.cli import serialize_envelope
        import json
        out, err = io.StringIO(), io.StringIO()
        rc = run_cli(argv, context=CLIContext(self.service, self.clock), stdin=io.StringIO(stdin_text), stdout=out, stderr=err)
        return rc, json.loads(out.getvalue()), out.getvalue(), err.getvalue()


def make_harness(*, register_serial: str | None = SERIAL, actions: list[str] | None = None, certify: bool = True) -> Harness:
    temp = tempfile.TemporaryDirectory(prefix="adbflow-g1-")
    root = SecureStateRoot(Path(temp.name))
    store = AuthorizationStore(root)
    transport = FakeTransport()
    clock = FakeClock()
    cancel = CancelToken()
    if register_serial is not None:
        from adbflow.m7 import commitment_sidecar
        import hashlib
        installation_key = hashlib.sha256(temp.name.encode("utf-8")).digest()
        root.atomic_bytes_new("auth", "authority-map.key", installation_key)
        root.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(installation_key, created_at=clock.now()))
    matrix = CertifiedMatrix.for_tests([{"sdk": 34, "oem": "LabOEM"}]) if certify else CertifiedMatrix(frozenset())
    service = AdbFlowService(transport=transport, clock=clock, state_root=root, certified=matrix, cancel=cancel)
    if register_serial is not None:
        all_actions = actions or ["check", "wifi_status", "wifi_open_apply", "wifi_protected_verify", "wifi_recover", "google_guide", "google_verify"]
        store.register(
            serial=register_serial, alias="lab-a", ttl_minutes=120, purpose="phase1-acceptance", actions=all_actions,
            observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"}, now=clock.now(),
        )
        identity_responses(transport)
    return Harness(temp, root, store, transport, clock, cancel, service)


def pending_device(h: Harness, serial: str = SERIAL) -> dict[str, object]:
    record = h.store.raw_lookup(serial)
    if record is None:
        raise RuntimeError("test authority record missing")
    from adbflow.intents import IntentStore
    from adbflow.redaction import canonical_device_key
    key = canonical_device_key(serial)
    model = IntentStore(h.root)._authenticated_model(key, record["observed"]["model"])
    return {
        "device_ref": record["device_ref"], "alias": record["alias"], "masked_serial": record["masked_serial"],
        "transport": "usb", "model": model, "identity_verified": False,
    }
