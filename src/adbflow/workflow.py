"""G1 state machines backed only by injected transport, clock, and current-user storage."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timezone
from typing import Any

from .auth import AuthDecision, AuthStatus, AuthorizationStore
from .certified import CertifiedMatrix
from .clock import CancelToken, Clock, SystemClock
from .contracts import CONTRACT, Outcome, Reason, Request, manual_action, reason_allowed
from .intents import IntentStore, PendingIntentPresent
from .locking import CanonicalLockManager, DeviceLocked
from .parsers import (
    AccountObservation, ConflictObservation, InventoryDevice, WifiHelpSupport, WifiSnapshot,
    parse_airplane, parse_connectivity_conflicts, parse_google_account_checkin, parse_inventory,
    parse_package_presence, parse_proxy_setting, parse_release, parse_safe_model, parse_sdk,
    parse_uid, parse_wifi_help, parse_wifi_status, trusted_adb_version, clean_text,
)
from .redaction import canonical_device_key, masked_serial, opaque_alias
from .state import SecureStateRoot, StateSecurityError, default_state_root
from .transport import AdbTransport, ResultStatus, SubprocessAdbTransport, TransportResult, production_transport


_READ_RETRY_MAX = 1
_STABILITY_SAMPLES = 2
_STABILITY_INTERVAL = 0.05
_DEVICE_TIMEOUT = 8.0
_WRITE_TIMEOUT = 12.0


class ReadFailure(Exception):
    """Fixed product reason; it never contains raw transport or exception text."""

    def __init__(self, reason: Reason) -> None:
        super().__init__(reason.value)
        self.reason = reason


@dataclass(frozen=True)
class Identity:
    sdk: int
    release: str
    manufacturer: str
    brand: str
    model: str
    product: str
    device: str
    shell_uid: int


@dataclass(frozen=True)
class Stability:
    samples: list[WifiSnapshot]
    stable_target: bool
    saw_disabled: bool
    saw_other: bool
    saw_target_without_ip: bool

    @property
    def last(self) -> WifiSnapshot:
        return self.samples[-1]


def _iso(clock: Clock) -> str:
    return clock.now().astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class AdbFlowService:
    def __init__(
        self,
        *,
        transport: AdbTransport,
        clock: Clock,
        state_root: SecureStateRoot,
        certified: CertifiedMatrix,
        cancel: CancelToken,
    ) -> None:
        self.transport = transport
        self.clock = clock
        self.state_root = state_root
        self.auth = AuthorizationStore(state_root)
        self.locks = CanonicalLockManager(state_root, clock)
        self.intents = IntentStore(state_root)
        self.certified = certified
        self.cancel = cancel

    def _out(self, req: Request, reason: Reason, *, device: dict[str, Any] | None = None, **fields: Any) -> Outcome:
        return Outcome(
            operation=req.operation,
            mode=req.mode,
            reason=reason,
            device=device,
            observed_at=_iso(self.clock),
            **fields,
        )

    @staticmethod
    def _base_device(serial: str | None) -> dict[str, Any] | None:
        if serial is None:
            return None
        return {
            "alias": opaque_alias(serial),
            "masked_serial": masked_serial(serial),
            "transport": "usb",
            "model": None,
            "identity_verified": False,
        }

    @staticmethod
    def _device(serial: str, record: dict[str, Any] | None, identity: Identity | None = None, verified: bool = False) -> dict[str, Any]:
        alias = record.get("alias") if isinstance(record, dict) and isinstance(record.get("alias"), str) else opaque_alias(serial)
        return {
            "alias": alias,
            "masked_serial": masked_serial(serial),
            "transport": "usb",
            "model": identity.model if identity else None,
            "identity_verified": verified,
        }

    def _auth(self, serial: str, action: str) -> tuple[AuthDecision, dict[str, Any]]:
        decision = self.auth.decision(serial, action, self.clock.now())
        if decision.status is AuthStatus.OK and decision.record is not None:
            return decision, decision.record
        if decision.status is AuthStatus.EXPIRED:
            raise ReadFailure(Reason.AUTHORIZATION_EXPIRED)
        raise ReadFailure(Reason.DEVICE_UNAUTHORIZED)

    def _check_cancel(self) -> None:
        if self.cancel.is_cancelled():
            raise ReadFailure(Reason.USER_CANCELLED)

    @staticmethod
    def _permission(result: TransportResult) -> bool:
        if result.permission_denied:
            return True
        raw = result.stdout.lower()
        return b"permission denial" in raw or b"securityexception" in raw or b"requires android.permission" in raw

    def _run(self, serial: str | None, args: tuple[str, ...], *, disconnect_nonzero: bool = False, host: bool = False) -> TransportResult:
        self._check_cancel()
        last: TransportResult | None = None
        for attempt in range(_READ_RETRY_MAX + 1):
            self._check_cancel()
            if host:
                result = self.transport.run_host(args, timeout_seconds=_DEVICE_TIMEOUT, cancel=self.cancel)
            else:
                assert serial is not None
                result = self.transport.run_device(serial, args, timeout_seconds=_DEVICE_TIMEOUT, cancel=self.cancel)
            last = result
            if self._permission(result):
                raise ReadFailure(Reason.PERMISSION_DENIED)
            if result.status is ResultStatus.CANCELLED:
                raise ReadFailure(Reason.USER_CANCELLED)
            transient = result.status in (ResultStatus.TIMEOUT, ResultStatus.LAUNCH_ERROR, ResultStatus.NOT_STARTED)
            if transient and attempt < _READ_RETRY_MAX:
                self.clock.sleep(0.01)
                continue
            break
        assert last is not None
        if last.status is ResultStatus.TIMEOUT:
            raise ReadFailure(Reason.READ_TIMEOUT)
        if last.status in (ResultStatus.LAUNCH_ERROR, ResultStatus.NOT_STARTED):
            raise ReadFailure(Reason.TRANSPORT_DISCONNECTED)
        if last.status is ResultStatus.OUTPUT_LIMIT:
            raise ReadFailure(Reason.VERIFY_UNAVAILABLE)
        if last.status is not ResultStatus.EXITED:
            raise ReadFailure(Reason.VERIFY_UNAVAILABLE)
        if last.returncode != 0:
            raise ReadFailure(Reason.TRANSPORT_DISCONNECTED if disconnect_nonzero else Reason.VERIFY_UNAVAILABLE)
        return last

    def _trust(self) -> None:
        try:
            self.transport.verify_trust()
        except Exception as exc:
            raise ReadFailure(Reason.PRODUCTION_ADB_UNTRUSTED) from exc

    def _parsed(self, serial: str, args: tuple[str, ...], parser: Any) -> Any:
        result = self._run(serial, args)
        parsed = parser(result.stdout)
        if parsed is None:
            raise ReadFailure(Reason.VERIFY_UNAVAILABLE)
        return parsed

    def _identity(self, serial: str, record: dict[str, Any], *, out_of_range_reason: Reason) -> Identity:
        state_result = self._run(serial, ("get-state",), disconnect_nonzero=True)
        if clean_text(state_result.stdout) is None or clean_text(state_result.stdout).strip() != "device":
            raise ReadFailure(Reason.TRANSPORT_DISCONNECTED)
        uid = self._parsed(serial, ("shell", "id", "-u"), parse_uid)
        if uid != 2000:
            raise ReadFailure(Reason.PERMISSION_DENIED)
        sdk = self._parsed(serial, ("shell", "getprop", "ro.build.version.sdk"), parse_sdk)
        if sdk < 30 or sdk > 36:
            raise ReadFailure(out_of_range_reason)
        release = self._parsed(serial, ("shell", "getprop", "ro.build.version.release"), parse_release)
        manufacturer = self._parsed(serial, ("shell", "getprop", "ro.product.manufacturer"), parse_safe_model)
        brand = self._parsed(serial, ("shell", "getprop", "ro.product.brand"), parse_safe_model)
        model = self._parsed(serial, ("shell", "getprop", "ro.product.model"), parse_safe_model)
        product = self._parsed(serial, ("shell", "getprop", "ro.product.name"), parse_safe_model)
        device = self._parsed(serial, ("shell", "getprop", "ro.product.device"), parse_safe_model)
        observed = record.get("observed") if isinstance(record.get("observed"), dict) else {}
        if any(observed.get(key) != value for key, value in (("model", model), ("product", product), ("device", device))):
            raise ReadFailure(Reason.IDENTITY_MISMATCH)
        identity = Identity(sdk=sdk, release=release, manufacturer=manufacturer, brand=brand, model=model, product=product, device=device, shell_uid=uid)
        if not self.certified.certifies(sdk, manufacturer):
            raise ReadFailure(Reason.UNVERIFIED_COMBO)
        return identity

    def _preflight_identity(self, req: Request, serial: str, record: dict[str, Any]) -> Identity:
        # Only check is contracted to expose UNSUPPORTED_OS. Other operations that reach
        # identity preflight use their contracted BLOCKED reason and never start a write.
        out_of_range_reason = Reason.UNSUPPORTED_OS if req.operation == "check" else Reason.UNVERIFIED_COMBO
        if not reason_allowed(req.operation, out_of_range_reason):
            raise StateSecurityError("identity reason contract")
        return self._identity(serial, record, out_of_range_reason=out_of_range_reason)

    def _wifi_samples(self, serial: str, target: str, count: int = _STABILITY_SAMPLES) -> Stability:
        samples: list[WifiSnapshot] = []
        for index in range(count):
            result = self._run(serial, ("shell", "cmd", "wifi", "status"))
            snapshot = parse_wifi_status(result.stdout, target)
            if snapshot is None:
                raise ReadFailure(Reason.VERIFY_UNAVAILABLE)
            samples.append(snapshot)
            if index + 1 < count:
                self._check_cancel()
                self.clock.sleep(_STABILITY_INTERVAL)
        stable = all(item.wifi_enabled and item.associated_target and item.has_usable_ip for item in samples)
        return Stability(
            samples=samples,
            stable_target=stable,
            saw_disabled=any(not item.wifi_enabled for item in samples),
            saw_other=any(item.wifi_enabled and item.other_network_associated for item in samples),
            saw_target_without_ip=any(item.wifi_enabled and item.associated_target and not item.has_usable_ip for item in samples),
        )

    def _wifi_help(self, serial: str) -> WifiHelpSupport:
        return self._parsed(serial, ("shell", "cmd", "wifi", "help"), parse_wifi_help)

    def _conflicts(self, serial: str) -> ConflictObservation:
        airplane = self._parsed(serial, ("shell", "settings", "get", "global", "airplane_mode_on"), parse_airplane)
        proxy_a = self._parsed(serial, ("shell", "settings", "get", "global", "http_proxy"), parse_proxy_setting)
        proxy_b = self._parsed(serial, ("shell", "settings", "get", "global", "global_http_proxy_host"), parse_proxy_setting)
        connectivity = self._parsed(serial, ("shell", "dumpsys", "connectivity"), parse_connectivity_conflicts)
        return ConflictObservation(
            vpn_active=bool(connectivity.vpn_active or airplane or proxy_a or proxy_b),
            portal_suspected=connectivity.portal_suspected,
        )

    def _packages(self, serial: str) -> tuple[dict[str, dict[str, Any]], bool]:
        mapping = (("gms", "com.google.android.gms"), ("gsf", "com.google.android.gsf"), ("vending", "com.android.vending"))
        data: dict[str, dict[str, Any]] = {}
        all_present = True
        for key, package in mapping:
            present = self._parsed(serial, ("shell", "pm", "list", "packages", package), parse_package_presence)
            found = package in present
            all_present = all_present and found
            data[key] = {"present": found, "version": None, "version_code": None}
        return data, all_present

    def _host_inventory(self) -> list[InventoryDevice]:
        self._trust()
        version = self._run(None, ("version",), host=True)
        if not trusted_adb_version(version.stdout):
            raise ReadFailure(Reason.PRODUCTION_ADB_UNTRUSTED)
        devices_result = self._run(None, ("devices", "-l"), host=True)
        devices = parse_inventory(devices_result.stdout)
        if devices is None:
            raise ReadFailure(Reason.VERIFY_UNAVAILABLE)
        return devices

    @staticmethod
    def _manual(op: str) -> dict[str, str]:
        return dict(CONTRACT["manual_actions"][op])

    def execute(self, req: Request) -> Outcome:
        try:
            handler = getattr(self, "_op_" + req.operation.replace(".", "_").replace("-", "_"))
            return handler(req)
        except ReadFailure as failure:
            return self._out(req, failure.reason, device=self._base_device(req.serial))
        except DeviceLocked:
            return self._out(req, Reason.DEVICE_LOCKED, device=self._base_device(req.serial))
        except PendingIntentPresent:
            return self._out(req, Reason.PENDING_INTENT, device=self._base_device(req.serial))
        except StateSecurityError:
            return self._out(req, Reason.INTERNAL_ERROR, device=self._base_device(req.serial))

    def _op_inventory(self, req: Request) -> Outcome:
        devices = self._host_inventory()
        return self._out(
            req, Reason.INVENTORY_OBSERVED, device=None, verified=True,
            verified_scope="HOST_INVENTORY", data={"items": [item.safe() for item in devices]},
        )

    def _op_check(self, req: Request) -> Outcome:
        assert req.serial is not None
        initial, record = self._auth(req.serial, "check")
        self._trust()
        with self.locks.acquire(req.serial, req.lock_wait_ms):
            pending = self.intents.pending(canonical_device_key(req.serial))
            identity = self._preflight_identity(req, req.serial, record)
            return self._out(
                req, Reason.DEVICE_BASELINE_VERIFIED,
                device=self._device(req.serial, record, identity, True), verified=True,
                verified_scope="DEVICE_BASELINE",
                observations={"pending_intent_count": 1 if pending else 0},
            )

    def _op_wifi_status(self, req: Request) -> Outcome:
        assert req.serial is not None and req.target_ssid is not None
        _, record = self._auth(req.serial, "wifi_status")
        self._trust()
        with self.locks.acquire(req.serial, req.lock_wait_ms):
            identity = self._preflight_identity(req, req.serial, record)
            stability = self._wifi_samples(req.serial, req.target_ssid)
            observations = {
                "wifi_enabled": stability.last.wifi_enabled,
                "associated_target": stability.last.associated_target,
                "has_usable_ip": stability.last.has_usable_ip,
                "other_network_associated": stability.last.other_network_associated,
                "stable_samples": len(stability.samples),
            }
            device = self._device(req.serial, record, identity, True)
            if stability.stable_target:
                return self._out(req, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED, device=device, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP", observations=observations)
            if stability.saw_disabled:
                return self._out(req, Reason.WIFI_DISABLED, device=device, observations=observations)
            if stability.saw_other:
                return self._out(req, Reason.STATE_CONFLICT, device=device, observations=observations)
            return self._out(req, Reason.VERIFICATION_MISMATCH, device=device, observations=observations)

    def _op_wifi_connect(self, req: Request) -> Outcome:
        assert req.serial is not None and req.security is not None
        if req.mode == "dry_run":
            return self._out(
                req, Reason.PLAN_ONLY, device=self._base_device(req.serial), verified=False,
                verified_scope="PLAN_ONLY",
            )
        if req.security in ("wpa2", "wpa3"):
            _, record = self._auth(req.serial, "wifi_open_apply")
            return self._out(
                req, Reason.CREDENTIAL_CHANNEL_UNAVAILABLE,
                device=self._device(req.serial, record), manual_action=self._manual("wifi.connect"),
            )
        assert req.target_ssid is not None
        _, record = self._auth(req.serial, "wifi_open_apply")
        decision, approved = self.auth.allows_open(req.serial, req.target_ssid, self.clock.now())
        if decision.status is not AuthStatus.OK:
            raise ReadFailure(Reason.AUTHORIZATION_EXPIRED if decision.status is AuthStatus.EXPIRED else Reason.DEVICE_UNAUTHORIZED)
        if not approved:
            raise ReadFailure(Reason.DEVICE_UNAUTHORIZED)
        self._trust()
        key = canonical_device_key(req.serial)
        with self.locks.acquire(req.serial, req.lock_wait_ms):
            pending = self.intents.pending(key)
            if pending is not None:
                identity = self._preflight_identity(req, req.serial, record)
                stability = self._wifi_samples(req.serial, req.target_ssid)
                device = self._device(req.serial, record, identity, True)
                if stability.stable_target:
                    self.intents.archive(pending, "verified")
                    return self._out(req, Reason.INTENT_VERIFIED_SATISFIED, device=device, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP", observations={"pending_intent_count": 0, "stable_samples": len(stability.samples)})
                return self._out(req, Reason.PENDING_INTENT, device=device, observations={"pending_intent_count": 1, "stable_samples": len(stability.samples)})

            identity = self._preflight_identity(req, req.serial, record)
            help_support = self._wifi_help(req.serial)
            if not help_support.status or not help_support.connect_open:
                raise ReadFailure(Reason.VERIFY_UNAVAILABLE)
            pre = self._wifi_samples(req.serial, req.target_ssid)
            device = self._device(req.serial, record, identity, True)
            base_obs = {
                "wifi_enabled": pre.last.wifi_enabled,
                "associated_target": pre.last.associated_target,
                "has_usable_ip": pre.last.has_usable_ip,
                "other_network_associated": pre.last.other_network_associated,
                "stable_samples": len(pre.samples),
            }
            if pre.stable_target:
                return self._out(req, Reason.ALREADY_SATISFIED, device=device, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP", observations=base_obs)
            if pre.saw_disabled:
                return self._out(req, Reason.WIFI_DISABLED, device=device, observations=base_obs)
            if pre.saw_other:
                return self._out(req, Reason.STATE_CONFLICT, device=device, observations=base_obs)
            if pre.saw_target_without_ip:
                return self._out(req, Reason.VERIFICATION_MISMATCH, device=device, observations=base_obs)
            conflicts = self._conflicts(req.serial)
            if conflicts.vpn_active or conflicts.portal_suspected:
                return self._out(req, Reason.STATE_CONFLICT, device=device, observations={**base_obs, "vpn_active": conflicts.vpn_active, "portal_suspected": conflicts.portal_suspected})

            # Last local authority check occurs after all prechecks and before armed intent persistence.
            final_decision, final_approved = self.auth.allows_open(req.serial, req.target_ssid, self.clock.now())
            if final_decision.status is AuthStatus.EXPIRED:
                return self._out(req, Reason.AUTHORIZATION_EXPIRED_BEFORE_WRITE, device=device)
            if final_decision.status is not AuthStatus.OK or not final_approved:
                return self._out(req, Reason.DEVICE_UNAUTHORIZED, device=device)
            self._check_cancel()
            intent = self.intents.arm(key, self.clock.now())
            return self._dispatch_open(req, serial=req.serial, record=record, identity=identity, intent=intent, device=device)

    def _dispatch_open(self, req: Request, *, serial: str, record: dict[str, Any], identity: Identity, intent: dict[str, Any], device: dict[str, Any]) -> Outcome:
        mutation_args = ("shell", "cmd", "wifi", "connect-network", req.target_ssid, "open")
        assert req.target_ssid is not None
        try:
            result = self.transport.run_device(serial, mutation_args, timeout_seconds=_WRITE_TIMEOUT, cancel=self.cancel)
        except Exception:
            # A broken adapter cannot prove non-dispatch. Preserve the armed intent and fail closed.
            return self._out(req, Reason.OUTCOME_UNKNOWN, device=device, write_dispatched=True, verified=None, verified_scope="NONE", next_step={"action": "wifi.recover", "reason_code": Reason.OUTCOME_UNKNOWN.value, "automatic": False}, observations={"pending_intent_count": 1})

        if not result.initiated:
            self.intents.archive(intent, "aborted")
            reason = Reason.USER_CANCELLED if result.status is ResultStatus.CANCELLED else Reason.WRITE_NOT_DISPATCHED
            return self._out(req, reason, device=device, verified=False, observations={"pending_intent_count": 0})

        self.intents.mark_dispatched(intent)
        if result.status is ResultStatus.CANCELLED or result.status is ResultStatus.TIMEOUT:
            return self._out(req, Reason.OUTCOME_UNKNOWN, device=device, write_dispatched=True, verified=None, verified_scope="NONE", next_step={"action": "wifi.recover", "reason_code": Reason.OUTCOME_UNKNOWN.value, "automatic": False}, observations={"pending_intent_count": 1})

        if result.permission_denied:
            self.intents.archive(intent, "rejected")
            return self._out(req, Reason.PERMISSION_DENIED, device=device, write_dispatched=True, verified=False, observations={"pending_intent_count": 0})

        text = clean_text(result.stdout)
        explicit_reject = text is not None and "connection failed" in text.lower()
        if explicit_reject:
            self.intents.archive(intent, "rejected")
            return self._out(req, Reason.CONNECT_REJECTED, device=device, write_dispatched=True, verified=False, observations={"pending_intent_count": 0})

        uncertain_receipt = result.status is ResultStatus.OUTPUT_LIMIT
        try:
            after = self._wifi_samples(serial, req.target_ssid)
        except ReadFailure:
            # Once initiated=true, the write may have reached the device. Any failure to obtain
            # the same-invocation trusted terminal observation leaves the outcome unknown; it
            # never degrades to VERIFY_UNAVAILABLE and never permits an automatic resend.
            return self._out(req, Reason.OUTCOME_UNKNOWN, device=device, write_dispatched=True, verified=None, verified_scope="NONE", next_step={"action": "wifi.recover", "reason_code": Reason.OUTCOME_UNKNOWN.value, "automatic": False}, observations={"pending_intent_count": 1})

        observations = {
            "wifi_enabled": after.last.wifi_enabled,
            "associated_target": after.last.associated_target,
            "has_usable_ip": after.last.has_usable_ip,
            "stable_samples": len(after.samples),
            "pending_intent_count": 0,
        }
        if after.stable_target:
            self.intents.archive(intent, "verified")
            return self._out(req, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED, device=device, write_dispatched=True, observed_transition=True, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP", observations=observations)
        if uncertain_receipt:
            observations["pending_intent_count"] = 1
            return self._out(req, Reason.OUTCOME_UNKNOWN, device=device, write_dispatched=True, verified=None, verified_scope="NONE", next_step={"action": "wifi.recover", "reason_code": Reason.OUTCOME_UNKNOWN.value, "automatic": False}, observations=observations)
        self.intents.archive(intent, "rejected" if result.returncode not in (0, None) else "mismatch")
        return self._out(req, Reason.CONNECT_REJECTED if result.returncode not in (0, None) else Reason.VERIFICATION_MISMATCH, device=device, write_dispatched=True, verified=False, observations=observations)

    def _op_wifi_manual(self, req: Request) -> Outcome:
        assert req.serial is not None and req.security in ("wpa2", "wpa3")
        _, record = self._auth(req.serial, "wifi_protected_verify")
        report = req.human_report or "waiting"
        device = self._device(req.serial, record)
        if report == "cancelled":
            return self._out(req, Reason.HUMAN_REPORT_CANCELLED, device=device)
        if report == "abnormal":
            return self._out(req, Reason.STATE_CONFLICT, device=device)
        if report == "waiting":
            return self._out(req, Reason.WIFI_HUMAN_INPUT_REQUIRED, device=device, manual_action=self._manual("wifi.manual"))
        assert req.target_ssid is not None
        self._trust()
        with self.locks.acquire(req.serial, req.lock_wait_ms):
            identity = self._preflight_identity(req, req.serial, record)
            final_device = self._device(req.serial, record, identity, True)
            stability = self._wifi_samples(req.serial, req.target_ssid)
            obs = {"wifi_enabled": stability.last.wifi_enabled, "associated_target": stability.last.associated_target, "has_usable_ip": stability.last.has_usable_ip, "stable_samples": len(stability.samples)}
            if stability.stable_target:
                return self._out(req, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED, device=final_device, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP", observations=obs)
            return self._out(req, Reason.VERIFICATION_MISMATCH, device=final_device, verified=False, observations=obs)

    def _op_wifi_recover(self, req: Request) -> Outcome:
        assert req.serial is not None and req.target_ssid is not None
        _, record = self._auth(req.serial, "wifi_recover")
        self._trust()
        key = canonical_device_key(req.serial)
        with self.locks.acquire(req.serial, req.lock_wait_ms):
            pending = self.intents.pending(key)
            if pending is None:
                return self._out(req, Reason.NO_PENDING_INTENT, device=self._device(req.serial, record), observations={"pending_intent_count": 0})
            identity = self._preflight_identity(req, req.serial, record)
            final_device = self._device(req.serial, record, identity, True)
            stability = self._wifi_samples(req.serial, req.target_ssid)
            if stability.stable_target:
                self.intents.archive(pending, "verified")
                return self._out(req, Reason.INTENT_VERIFIED_SATISFIED, device=final_device, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP", observations={"pending_intent_count": 0, "stable_samples": len(stability.samples)})
            return self._out(req, Reason.PENDING_INTENT, device=final_device, observations={"pending_intent_count": 1, "stable_samples": len(stability.samples)})

    def _op_google_guide(self, req: Request) -> Outcome:
        assert req.serial is not None
        _, record = self._auth(req.serial, "google_guide")
        self._trust()
        with self.locks.acquire(req.serial, req.lock_wait_ms):
            identity = self._preflight_identity(req, req.serial, record)
            packages, all_present = self._packages(req.serial)
            if not all_present:
                return self._out(req, Reason.GMS_UNAVAILABLE, device=self._device(req.serial, record, identity, True), observations={"gms_present": packages["gms"]["present"], "gsf_present": packages["gsf"]["present"], "vending_present": packages["vending"]["present"]})
            network = self._wifi_samples(req.serial, "", count=1)
            snapshot = network.last
            obs = {"gms_present": True, "gsf_present": True, "vending_present": True}
            if not snapshot.wifi_enabled or not snapshot.has_usable_ip:
                return self._out(req, Reason.NETWORK_UNAVAILABLE, device=self._device(req.serial, record, identity, True), observations=obs)
            return self._out(req, Reason.GOOGLE_HUMAN_GUIDANCE_REQUIRED, device=self._device(req.serial, record, identity, True), manual_action=self._manual("google.guide"), observations=obs)

    def _op_google_verify(self, req: Request) -> Outcome:
        assert req.serial is not None and req.human_report is not None
        _, record = self._auth(req.serial, "google_verify")
        device = self._device(req.serial, record)
        report = req.human_report
        if report == "waiting":
            return self._out(req, Reason.GOOGLE_HUMAN_REPORT_WAITING, device=device, manual_action=self._manual("google.verify"))
        if report == "cancelled":
            return self._out(req, Reason.HUMAN_REPORT_CANCELLED, device=device)
        if report == "risk_control":
            return self._out(req, Reason.GOOGLE_RISK_CONTROL, device=device)
        if report == "wrong_account":
            return self._out(req, Reason.WRONG_ACCOUNT, device=device)
        self._trust()
        with self.locks.acquire(req.serial, req.lock_wait_ms):
            identity = self._preflight_identity(req, req.serial, record)
            final_device = self._device(req.serial, record, identity, True)
            packages, all_present = self._packages(req.serial)
            if not all_present:
                return self._out(req, Reason.GMS_UNAVAILABLE, device=final_device, data={"packages": packages})
            observation: AccountObservation = self._parsed(req.serial, ("shell", "dumpsys", "account", "--checkin"), parse_google_account_checkin)
            obs = {"google_type_count": observation.google_type_count}
            if observation.google_type_count > 0:
                return self._out(req, Reason.GOOGLE_ACCOUNT_OBSERVED, device=final_device, verified=True, verified_scope="ACCOUNT_PRESENCE_ONLY", observations=obs, data={"packages": packages})
            return self._out(req, Reason.ACCOUNT_NOT_OBSERVED, device=final_device, verified=False, observations=obs, data={"packages": packages})

    def _op_auth_register(self, req: Request) -> Outcome:
        assert req.serial is not None and req.alias is not None and req.ttl_minutes is not None and req.purpose is not None
        devices = self._host_inventory()
        match = next((item for item in devices if item.raw_serial == req.serial and item.usb_eligible), None)
        if match is None:
            raise ReadFailure(Reason.TRANSPORT_DISCONNECTED)
        if match.model is None or match.product is None or match.device is None:
            raise ReadFailure(Reason.VERIFY_UNAVAILABLE)
        safe_record = self.auth.register(
            serial=req.serial, alias=req.alias, ttl_minutes=req.ttl_minutes, purpose=req.purpose,
            actions=list(req.actions), observed_inventory={"model": match.model, "product": match.product, "device": match.device},
            now=self.clock.now(),
        )
        return self._out(req, Reason.AUTHORIZATION_REGISTERED, device=self._device(req.serial, {"alias": req.alias}), verified=True, verified_scope="AUTHORIZATION_METADATA", data={"authorizations": [safe_record]}, observations={"pending_intent_count": 0})

    def _op_auth_list(self, req: Request) -> Outcome:
        return self._out(req, Reason.AUTHORIZATION_LISTED, device=None, verified=True, verified_scope="AUTHORIZATION_METADATA", data={"authorizations": self.auth.list_safe()})

    def _op_auth_revoke(self, req: Request) -> Outcome:
        assert req.serial is not None
        if not self.auth.revoke(req.serial, self.clock.now()):
            raise ReadFailure(Reason.DEVICE_UNAUTHORIZED)
        record = self.auth.raw_lookup(req.serial)
        safe = self.auth.sanitize(record) if record is not None else {}
        return self._out(req, Reason.AUTHORIZATION_REVOKED, device=self._device(req.serial, record), verified=True, verified_scope="AUTHORIZATION_METADATA", data={"authorizations": [safe]})

    def _op_auth_approve_open(self, req: Request) -> Outcome:
        assert req.serial is not None and req.target_ssid is not None and req.approval_ref is not None
        decision, record = self._auth(req.serial, "wifi_open_apply")
        if record is None:
            raise ReadFailure(Reason.DEVICE_UNAUTHORIZED)
        safe = self.auth.approve_open(req.serial, req.target_ssid, req.approval_ref, self.clock.now())
        if safe is None:
            raise ReadFailure(Reason.DEVICE_UNAUTHORIZED)
        return self._out(req, Reason.OPEN_NETWORK_APPROVED, device=self._device(req.serial, record), verified=True, verified_scope="AUTHORIZATION_METADATA", data={"authorizations": [safe]})

    def _op_intent_list(self, req: Request) -> Outcome:
        items = self.intents.list_safe()
        return self._out(req, Reason.INTENT_LISTED, device=None, verified=True, verified_scope="LOCAL_INTENT_METADATA", data={"intents": items})

    def _op_intent_dispose(self, req: Request) -> Outcome:
        assert req.serial is not None and req.intent_id is not None and req.confirm_local_disposition
        _, record = self._auth(req.serial, "wifi_open_apply")
        key = canonical_device_key(req.serial)
        with self.locks.acquire(req.serial, 0):
            pending = self.intents.pending(key)
            if pending is None or pending["intent_id"] != req.intent_id:
                raise ReadFailure(Reason.NO_PENDING_INTENT)
            self.intents.archive(pending, "operator-disposed")
            return self._out(req, Reason.INTENT_DISPOSED, device=self._device(req.serial, record), verified=True, verified_scope="LOCAL_INTENT_METADATA", observations={"pending_intent_count": 0})


def build_production_service(clock: Clock | None = None) -> AdbFlowService:
    active_clock = clock or SystemClock()
    return AdbFlowService(
        transport=production_transport(),
        clock=active_clock,
        state_root=SecureStateRoot(default_state_root()),
        certified=CertifiedMatrix.production(),
        cancel=CancelToken(),
    )

