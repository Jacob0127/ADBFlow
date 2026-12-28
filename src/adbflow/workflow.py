"""State machines backed only by injected transport, clock, and current-user storage."""

from __future__ import annotations

import copy
import secrets
from dataclasses import dataclass
from datetime import timezone
from typing import Any, Callable

from .auth import AuthDecision, AuthStatus, AuthorizationStore
from .certified import CertifiedMatrix
from .clock import CancelToken, Clock, SystemClock
from .contracts import (
    CONTRACT,
    Outcome,
    Reason,
    Request,
    allowed_verified,
    default_verified,
    next_step,
    reason_allowed,
)
from .intents import (
    ArmCommitFailure,
    IntentStore,
    PendingIntentPresent,
    valid_intent_uuid,
)
from .locking import (
    CanonicalLockManager,
    DeviceLocked,
    ExclusiveDeviceLock,
    LockInfrastructureError,
)
from .parsers import (
    AccountObservation,
    ConflictObservation,
    InventoryDevice,
    WifiHelpSupport,
    WifiSnapshot,
    clean_text,
    parse_airplane,
    parse_connectivity_conflicts,
    parse_google_account_checkin,
    parse_inventory,
    parse_package_presence,
    parse_proxy_setting,
    parse_release,
    parse_safe_model,
    parse_sdk,
    parse_uid,
    parse_wifi_help,
    parse_wifi_status,
    trusted_adb_version,
)
from .redaction import canonical_device_key, masked_serial, opaque_alias
from .state import SecureStateRoot, StateSecurityError, default_state_root
from .transport import (
    AdbTransport,
    ResultStatus,
    SubprocessAdbTransport,
    TransportResult,
    production_transport,
)


_READ_RETRY_MAX = 1
_STABILITY_SAMPLES = 2
_STABILITY_INTERVAL = 0.05
_DEVICE_TIMEOUT = 8.0
_WRITE_TIMEOUT = 12.0
_UNSET = object()
_RECEIPT_PERMISSION = "command_bound_permission_refusal"
_RECEIPT_REJECTED = "command_bound_rejection"


class LiveIntentCapability:
    """One invocation's non-persistent target association capability."""

    __slots__ = (
        "_device_key",
        "_intent_id",
        "_operation",
        "_target_bytes",
        "_invocation_nonce",
        "_consumed",
    )

    def __init__(
        self, *, device_key: str, intent_id: str, operation: str, target: str
    ) -> None:
        self._device_key = device_key
        self._intent_id = intent_id
        self._operation = operation
        self._target_bytes = target.encode("utf-8")
        self._invocation_nonce = secrets.token_bytes(32)
        self._consumed = False

    def __repr__(self) -> str:
        return "<LiveIntentCapability redacted>"

    def confirms(
        self,
        record: dict[str, Any],
        *,
        device_key: str,
        operation: str,
        target: str,
    ) -> bool:
        if self._consumed:
            return False
        try:
            target_bytes = target.encode("utf-8")
        except Exception:
            return False
        return (
            record.get("canonical_device_key") == device_key == self._device_key
            and record.get("intent_id") == self._intent_id
            and record.get("operation") == operation == self._operation
            and target_bytes == self._target_bytes
            and len(self._invocation_nonce) == 32
        )

    def consume(self) -> None:
        self._consumed = True


class ReadFailure(Exception):
    """Fixed product reason; it never contains raw transport or exception text."""

    def __init__(self, reason: Reason, *, scope: str = "NONE") -> None:
        super().__init__(reason.value)
        self.reason = reason
        self.scope = scope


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


def _negative_kind(sample: WifiSnapshot) -> str:
    if not sample.wifi_enabled:
        return "disabled"
    if sample.associated_target and sample.has_usable_ip:
        return "positive"
    if sample.associated_target:
        return "target_without_ip"
    if sample.other_network_associated:
        return "other"
    return "clear"


@dataclass(frozen=True)
class Stability:
    samples: list[WifiSnapshot]
    stable_target: bool
    trusted_negative: bool
    negative_kind: str | None
    saw_disabled: bool
    saw_other: bool
    saw_target_without_ip: bool

    @property
    def last(self) -> WifiSnapshot:
        return self.samples[-1]


def _iso(clock: Clock) -> str:
    return (
        clock.now()
        .astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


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

    def _out(
        self,
        req: Request,
        reason: Reason,
        *,
        device: dict[str, Any] | None = None,
        pending_intent_id: str | None = None,
        verified: Any = _UNSET,
        **fields: Any,
    ) -> Outcome:
        if not reason_allowed(req.operation, reason):
            raise StateSecurityError("reason contract")
        checked_verified = (
            default_verified(reason) if verified is _UNSET else verified
        )
        if checked_verified not in allowed_verified(reason):
            raise StateSecurityError("verified contract")
        return Outcome(
            operation=req.operation,
            mode=req.mode,
            reason=reason,
            device=device,
            verified=checked_verified,
            observations=copy.deepcopy(fields.pop("observations", {})),
            data=copy.deepcopy(fields.pop("data", {})),
            observed_at=_iso(self.clock),
            pending_intent_id=pending_intent_id,
            **fields,
        )

    def _invalid(self) -> Outcome:
        return Outcome(
            operation="invalid_request",
            mode="invalid_request",
            reason=Reason.INVALID_REQUEST,
            device=None,
            write_dispatched=False,
            observed_transition=False,
            verified=None,
            verified_scope="NONE",
            observed_at=_iso(self.clock),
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
    def _device(
        serial: str,
        record: dict[str, Any] | None,
        identity: Identity | None = None,
        verified: bool = False,
    ) -> dict[str, Any]:
        alias = (
            record.get("alias")
            if isinstance(record, dict) and isinstance(record.get("alias"), str)
            else opaque_alias(serial)
        )
        return {
            "alias": alias,
            "masked_serial": masked_serial(serial),
            "transport": "usb",
            "model": identity.model if identity else None,
            "identity_verified": verified,
        }

    def _run_locked(
        self,
        req: Request,
        serial: str,
        wait_ms: int,
        body: Callable[[ExclusiveDeviceLock], Outcome],
    ) -> Outcome:
        try:
            lock = self.locks.acquire(serial, wait_ms)
        except DeviceLocked:
            return self._out(
                req, Reason.DEVICE_LOCKED, device=self._base_device(serial)
            )
        except Exception:
            return self._out(
                req, Reason.INTERNAL_ERROR, device=self._base_device(serial)
            )
        outcome: Outcome | None = None
        try:
            outcome = body(lock)
        except ReadFailure as failure:
            outcome = self._out(
                req,
                failure.reason,
                device=self._base_device(serial),
                verified_scope=failure.scope,
            )
        except DeviceLocked:
            outcome = self._out(
                req, Reason.DEVICE_LOCKED, device=self._base_device(serial)
            )
        except PendingIntentPresent:
            outcome = self._out(
                req, Reason.PENDING_INTENT, device=self._base_device(serial)
            )
        except LockInfrastructureError:
            outcome = self._out(
                req, Reason.INTERNAL_ERROR, device=self._base_device(serial)
            )
        except StateSecurityError:
            outcome = self._out(
                req, Reason.INTERNAL_ERROR, device=self._base_device(serial)
            )
        except Exception:
            outcome = self._out(
                req, Reason.INTERNAL_ERROR, device=self._base_device(serial)
            )
        finally:
            release_failed = False
            try:
                lock.release()
            except Exception:
                release_failed = True
            if release_failed:
                if outcome is None:
                    outcome = self._out(
                        req,
                        Reason.INTERNAL_ERROR,
                        device=self._base_device(serial),
                    )
                observations = dict(outcome.observations)
                observations["lock_release_failed"] = True
                observations["lock_ownership_lost"] = True
                outcome.observations = observations
        assert outcome is not None
        return outcome

    def _auth(self, serial: str, action: str) -> tuple[AuthDecision, dict[str, Any]]:
        decision = self.auth.decision(serial, action, self.clock.now())
        if decision.status is AuthStatus.OK and decision.record is not None:
            return decision, decision.record
        if decision.status is AuthStatus.EXPIRED:
            raise ReadFailure(
                Reason.AUTHORIZATION_EXPIRED, scope="AUTHORIZATION_METADATA"
            )
        raise ReadFailure(Reason.DEVICE_UNAUTHORIZED, scope="AUTHORIZATION_METADATA")

    def _check_cancel(self) -> None:
        if self.cancel.is_cancelled():
            raise ReadFailure(Reason.USER_CANCELLED)

    @staticmethod
    def _permission(result: TransportResult) -> bool:
        if result.permission_denied:
            return True
        raw = result.stdout.lower()
        return (
            b"permission denial" in raw
            or b"securityexception" in raw
            or b"requires android.permission" in raw
        )

    def _run(
        self,
        serial: str | None,
        args: tuple[str, ...],
        *,
        disconnect_nonzero: bool = False,
        host: bool = False,
    ) -> TransportResult:
        self._check_cancel()
        last: TransportResult | None = None
        for attempt in range(_READ_RETRY_MAX + 1):
            self._check_cancel()
            if host:
                result = self.transport.run_host(
                    args, timeout_seconds=_DEVICE_TIMEOUT, cancel=self.cancel
                )
            else:
                assert serial is not None
                result = self.transport.run_device(
                    serial,
                    args,
                    timeout_seconds=_DEVICE_TIMEOUT,
                    cancel=self.cancel,
                )
            last = result
            if self._permission(result):
                raise ReadFailure(Reason.PERMISSION_DENIED)
            if result.status is ResultStatus.CANCELLED:
                raise ReadFailure(Reason.USER_CANCELLED)
            transient = result.status in (
                ResultStatus.TIMEOUT,
                ResultStatus.LAUNCH_ERROR,
                ResultStatus.NOT_STARTED,
            )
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
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
        if last.status is not ResultStatus.EXITED:
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
        if last.returncode != 0:
            raise ReadFailure(
                Reason.TRANSPORT_DISCONNECTED
                if disconnect_nonzero
                else Reason.OBSERVATION_UNAVAILABLE
            )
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
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
        return parsed

    def _identity(
        self, serial: str, record: dict[str, Any], *, out_of_range_reason: Reason
    ) -> Identity:
        state_result = self._run(serial, ("get-state",), disconnect_nonzero=True)
        state_text = clean_text(state_result.stdout)
        if state_text is None or state_text.strip() != "device":
            raise ReadFailure(Reason.TRANSPORT_DISCONNECTED)
        uid = self._parsed(serial, ("shell", "id", "-u"), parse_uid)
        if uid != 2000:
            raise ReadFailure(Reason.PERMISSION_DENIED)
        sdk = self._parsed(
            serial, ("shell", "getprop", "ro.build.version.sdk"), parse_sdk
        )
        if sdk < 30 or sdk > 36:
            raise ReadFailure(out_of_range_reason)
        release = self._parsed(
            serial, ("shell", "getprop", "ro.build.version.release"), parse_release
        )
        manufacturer = self._parsed(
            serial,
            ("shell", "getprop", "ro.product.manufacturer"),
            parse_safe_model,
        )
        brand = self._parsed(
            serial, ("shell", "getprop", "ro.product.brand"), parse_safe_model
        )
        model = self._parsed(
            serial, ("shell", "getprop", "ro.product.model"), parse_safe_model
        )
        product = self._parsed(
            serial, ("shell", "getprop", "ro.product.name"), parse_safe_model
        )
        device = self._parsed(
            serial, ("shell", "getprop", "ro.product.device"), parse_safe_model
        )
        observed = record.get("observed") if isinstance(record.get("observed"), dict) else {}
        if any(
            observed.get(key) != value
            for key, value in (("model", model), ("product", product), ("device", device))
        ):
            raise ReadFailure(Reason.IDENTITY_MISMATCH, scope="DEVICE_BASELINE")
        identity = Identity(
            sdk=sdk,
            release=release,
            manufacturer=manufacturer,
            brand=brand,
            model=model,
            product=product,
            device=device,
            shell_uid=uid,
        )
        if not self.certified.certifies(sdk, manufacturer):
            raise ReadFailure(Reason.UNVERIFIED_COMBO, scope="DEVICE_BASELINE")
        return identity

    def _preflight_identity(
        self, req: Request, serial: str, record: dict[str, Any]
    ) -> Identity:
        out_of_range_reason = (
            Reason.UNSUPPORTED_OS if req.operation == "check" else Reason.UNVERIFIED_COMBO
        )
        if not reason_allowed(req.operation, out_of_range_reason):
            raise StateSecurityError("identity reason contract")
        return self._identity(
            serial, record, out_of_range_reason=out_of_range_reason
        )

    def _wifi_samples(
        self, serial: str, target: str, count: int = _STABILITY_SAMPLES
    ) -> Stability:
        samples: list[WifiSnapshot] = []
        for index in range(count):
            result = self._run(serial, ("shell", "cmd", "wifi", "status"))
            snapshot = parse_wifi_status(result.stdout, target)
            if snapshot is None:
                raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
            samples.append(snapshot)
            if index + 1 < count:
                self._check_cancel()
                self.clock.sleep(_STABILITY_INTERVAL)
        stable = all(
            item.wifi_enabled and item.associated_target and item.has_usable_ip
            for item in samples
        )
        kinds = [_negative_kind(item) for item in samples]
        consistent_negative = (
            len(kinds) == count
            and len(set(kinds)) == 1
            and kinds[0] != "positive"
        )
        return Stability(
            samples=samples,
            stable_target=stable,
            trusted_negative=consistent_negative,
            negative_kind=kinds[0] if consistent_negative else None,
            saw_disabled=any(not item.wifi_enabled for item in samples),
            saw_other=any(item.wifi_enabled and item.other_network_associated for item in samples),
            saw_target_without_ip=any(
                item.wifi_enabled
                and item.associated_target
                and not item.has_usable_ip
                for item in samples
            ),
        )

    def _wifi_help(self, serial: str) -> WifiHelpSupport:
        return self._parsed(serial, ("shell", "cmd", "wifi", "help"), parse_wifi_help)

    def _conflicts(self, serial: str) -> ConflictObservation:
        airplane = self._parsed(
            serial,
            ("shell", "settings", "get", "global", "airplane_mode_on"),
            parse_airplane,
        )
        proxy_a = self._parsed(
            serial,
            ("shell", "settings", "get", "global", "http_proxy"),
            parse_proxy_setting,
        )
        proxy_b = self._parsed(
            serial,
            ("shell", "settings", "get", "global", "global_http_proxy_host"),
            parse_proxy_setting,
        )
        connectivity = self._parsed(
            serial, ("shell", "dumpsys", "connectivity"), parse_connectivity_conflicts
        )
        return ConflictObservation(
            vpn_active=bool(connectivity.vpn_active or airplane or proxy_a or proxy_b),
            portal_suspected=connectivity.portal_suspected,
        )

    def _packages(self, serial: str) -> tuple[dict[str, dict[str, Any]], bool]:
        mapping = (
            ("gms", "com.google.android.gms"),
            ("gsf", "com.google.android.gsf"),
            ("vending", "com.android.vending"),
        )
        data: dict[str, dict[str, Any]] = {}
        all_present = True
        for key, package in mapping:
            present = self._parsed(
                serial, ("shell", "pm", "list", "packages", package), parse_package_presence
            )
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
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
        return devices

    @staticmethod
    def _manual(op: str) -> dict[str, str]:
        return dict(CONTRACT["manual_actions"][op])

    def execute(self, req: Request) -> Outcome:
        if req.operation not in CONTRACT["operations"]:
            return self._invalid()
        if req.mode not in CONTRACT["operations"][req.operation]["modes"]:
            return self._invalid()
        if req.operation == "intent.dispose":
            if (
                req.serial is None
                or not valid_intent_uuid(req.intent_id)
                or req.confirm_local_disposition is not True
            ):
                return self._invalid()
        try:
            handler = getattr(
                self, "_op_" + req.operation.replace(".", "_").replace("-", "_")
            )
            return handler(req)
        except ReadFailure as failure:
            return self._out(
                req,
                failure.reason,
                device=self._base_device(req.serial),
                verified_scope=failure.scope,
            )
        except DeviceLocked:
            return self._out(
                req, Reason.DEVICE_LOCKED, device=self._base_device(req.serial)
            )
        except PendingIntentPresent:
            return self._out(
                req, Reason.PENDING_INTENT, device=self._base_device(req.serial)
            )
        except StateSecurityError:
            return self._out(
                req, Reason.INTERNAL_ERROR, device=self._base_device(req.serial)
            )
        except Exception:
            return self._out(
                req, Reason.INTERNAL_ERROR, device=self._base_device(req.serial)
            )

    def _op_inventory(self, req: Request) -> Outcome:
        devices = self._host_inventory()
        return self._out(
            req,
            Reason.INVENTORY_OBSERVED,
            device=None,
            verified=True,
            verified_scope="HOST_INVENTORY",
            data={"items": [item.safe() for item in devices]},
        )

    def _op_check(self, req: Request) -> Outcome:
        assert req.serial is not None
        _, record = self._auth(req.serial, "check")
        self._trust()

        def body(_lock: ExclusiveDeviceLock) -> Outcome:
            pending = self.intents.pending(canonical_device_key(req.serial))
            identity = self._preflight_identity(req, req.serial, record)
            return self._out(
                req,
                Reason.DEVICE_BASELINE_VERIFIED,
                device=self._device(req.serial, record, identity, True),
                verified=True,
                verified_scope="DEVICE_BASELINE",
                observations={"pending_intent_count": 1 if pending else 0},
            )

        return self._run_locked(req, req.serial, req.lock_wait_ms, body)

    def _op_wifi_manual(self, req: Request) -> Outcome:
        assert req.serial is not None and req.security in ("wpa2", "wpa3")
        _, record = self._auth(req.serial, "wifi_protected_verify")
        report = req.human_report or "waiting"
        device = self._device(req.serial, record)
        if report == "cancelled":
            return self._out(
                req, Reason.HUMAN_REPORT_CANCELLED, device=device
            )
        if report == "abnormal":
            return self._out(req, Reason.STATE_CONFLICT, device=device)
        if report == "waiting":
            return self._out(
                req,
                Reason.WIFI_HUMAN_INPUT_REQUIRED,
                device=device,
                manual_action=self._manual("wifi.manual"),
            )
        assert req.target_ssid is not None
        self._trust()

        def body(_lock: ExclusiveDeviceLock) -> Outcome:
            identity = self._preflight_identity(req, req.serial, record)
            final_device = self._device(req.serial, record, identity, True)
            stability = self._wifi_samples(req.serial, req.target_ssid)
            observations = {
                "wifi_enabled": stability.last.wifi_enabled,
                "associated_target": stability.last.associated_target,
                "has_usable_ip": stability.last.has_usable_ip,
                "stable_samples": len(stability.samples),
            }
            if stability.stable_target:
                return self._out(
                    req,
                    Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED,
                    device=final_device,
                    verified=True,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations=observations,
                )
            return self._out(
                req,
                Reason.VERIFICATION_MISMATCH,
                device=final_device,
                verified=False,
                verified_scope="ASSOCIATION_AND_USABLE_IP",
                observations=observations,
            )

        return self._run_locked(req, req.serial, req.lock_wait_ms, body)

    def _op_google_guide(self, req: Request) -> Outcome:
        assert req.serial is not None
        _, record = self._auth(req.serial, "google_guide")
        self._trust()

        def body(_lock: ExclusiveDeviceLock) -> Outcome:
            identity = self._preflight_identity(req, req.serial, record)
            packages, all_present = self._packages(req.serial)
            final_device = self._device(req.serial, record, identity, True)
            if not all_present:
                return self._out(
                    req,
                    Reason.GMS_UNAVAILABLE,
                    device=final_device,
                    observations={
                        "gms_present": packages["gms"]["present"],
                        "gsf_present": packages["gsf"]["present"],
                        "vending_present": packages["vending"]["present"],
                    },
                )
            network = self._wifi_samples(req.serial, "", count=1)
            snapshot = network.last
            observations = {
                "gms_present": True,
                "gsf_present": True,
                "vending_present": True,
            }
            if not snapshot.wifi_enabled or not snapshot.has_usable_ip:
                return self._out(
                    req,
                    Reason.NETWORK_UNAVAILABLE,
                    device=final_device,
                    observations=observations,
                )
            return self._out(
                req,
                Reason.GOOGLE_HUMAN_GUIDANCE_REQUIRED,
                device=final_device,
                manual_action=self._manual("google.guide"),
                observations=observations,
            )

        return self._run_locked(req, req.serial, req.lock_wait_ms, body)

    def _op_google_verify(self, req: Request) -> Outcome:
        assert req.serial is not None and req.human_report is not None
        _, record = self._auth(req.serial, "google_verify")
        device = self._device(req.serial, record)
        report = req.human_report
        if report == "waiting":
            return self._out(
                req,
                Reason.GOOGLE_HUMAN_REPORT_WAITING,
                device=device,
                manual_action=self._manual("google.verify"),
            )
        if report == "cancelled":
            return self._out(req, Reason.HUMAN_REPORT_CANCELLED, device=device)
        if report == "risk_control":
            return self._out(req, Reason.GOOGLE_RISK_CONTROL, device=device)
        if report == "wrong_account":
            return self._out(req, Reason.WRONG_ACCOUNT, device=device)
        self._trust()

        def body(_lock: ExclusiveDeviceLock) -> Outcome:
            identity = self._preflight_identity(req, req.serial, record)
            final_device = self._device(req.serial, record, identity, True)
            packages, all_present = self._packages(req.serial)
            if not all_present:
                return self._out(
                    req,
                    Reason.GMS_UNAVAILABLE,
                    device=final_device,
                    data={"packages": packages},
                )
            observation: AccountObservation = self._parsed(
                req.serial,
                ("shell", "dumpsys", "account", "--checkin"),
                parse_google_account_checkin,
            )
            observations = {"google_type_count": observation.google_type_count}
            if observation.google_type_count > 0:
                return self._out(
                    req,
                    Reason.GOOGLE_ACCOUNT_OBSERVED,
                    device=final_device,
                    verified=True,
                    verified_scope="ACCOUNT_PRESENCE_ONLY",
                    observations=observations,
                    data={"packages": packages},
                )
            return self._out(
                req,
                Reason.ACCOUNT_NOT_OBSERVED,
                device=final_device,
                verified=False,
                verified_scope="ACCOUNT_PRESENCE_ONLY",
                observations=observations,
                data={"packages": packages},
            )

        return self._run_locked(req, req.serial, req.lock_wait_ms, body)

    def _op_auth_register(self, req: Request) -> Outcome:
        assert (
            req.serial is not None
            and req.alias is not None
            and req.ttl_minutes is not None
            and req.purpose is not None
        )
        devices = self._host_inventory()
        match = next(
            (
                item
                for item in devices
                if item.raw_serial == req.serial and item.usb_eligible
            ),
            None,
        )
        if match is None:
            raise ReadFailure(Reason.TRANSPORT_DISCONNECTED)
        if match.model is None or match.product is None or match.device is None:
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
        safe_record = self.auth.register(
            serial=req.serial,
            alias=req.alias,
            ttl_minutes=req.ttl_minutes,
            purpose=req.purpose,
            actions=list(req.actions),
            observed_inventory={
                "model": match.model,
                "product": match.product,
                "device": match.device,
            },
            now=self.clock.now(),
        )
        return self._out(
            req,
            Reason.AUTHORIZATION_REGISTERED,
            device=self._device(req.serial, {"alias": req.alias}),
            verified=True,
            verified_scope="AUTHORIZATION_METADATA",
            data={"authorizations": [safe_record]},
            observations={"pending_intent_count": 0},
        )

    def _op_auth_list(self, req: Request) -> Outcome:
        return self._out(
            req,
            Reason.AUTHORIZATION_LISTED,
            device=None,
            verified=True,
            verified_scope="AUTHORIZATION_METADATA",
            data={"authorizations": self.auth.list_safe()},
        )

    def _op_auth_revoke(self, req: Request) -> Outcome:
        assert req.serial is not None
        if not self.auth.revoke(req.serial, self.clock.now()):
            raise ReadFailure(Reason.DEVICE_UNAUTHORIZED)
        record = self.auth.raw_lookup(req.serial)
        safe = self.auth.sanitize(record) if record is not None else {}
        return self._out(
            req,
            Reason.AUTHORIZATION_REVOKED,
            device=self._device(req.serial, record),
            verified=True,
            verified_scope="AUTHORIZATION_METADATA",
            data={"authorizations": [safe]},
        )

    def _op_auth_approve_open(self, req: Request) -> Outcome:
        assert (
            req.serial is not None
            and req.target_ssid is not None
            and req.approval_ref is not None
        )
        _, record = self._auth(req.serial, "wifi_open_apply")
        safe = self.auth.approve_open(
            req.serial, req.target_ssid, req.approval_ref, self.clock.now()
        )
        if safe is None:
            raise ReadFailure(Reason.DEVICE_UNAUTHORIZED)
        return self._out(
            req,
            Reason.OPEN_NETWORK_APPROVED,
            device=self._device(req.serial, record),
            verified=True,
            verified_scope="AUTHORIZATION_METADATA",
            data={"authorizations": [safe]},
        )

    def _op_intent_list(self, req: Request) -> Outcome:
        items = self.intents.list_safe()
        return self._out(
            req,
            Reason.INTENT_LISTED,
            device=None,
            verified=True,
            verified_scope="LOCAL_INTENT_METADATA",
            data={"intents": items},
        )

    def _op_intent_dispose(self, req: Request) -> Outcome:
        assert (
            req.serial is not None
            and req.intent_id is not None
            and req.confirm_local_disposition is True
        )
        key = canonical_device_key(req.serial)
        zero_observations = {
            "pending_intent_count": 0,
            "transport_calls": 0,
            "device_read_calls": 0,
            "write_start_calls": 0,
            "authorization_check_performed": False,
            "local_disposition_confirmed": True,
        }

        def body(_lock: ExclusiveDeviceLock) -> Outcome:
            try:
                pending = self.intents.pending(key)
            except Exception:
                return self._out(
                    req,
                    Reason.INTERNAL_ERROR,
                    device=self._base_device(req.serial),
                    pending_intent_id=None,
                    verified=None,
                    verified_scope="NONE",
                    observations={
                        "state_commit_failed": True,
                        **{
                            "transport_calls": 0,
                            "device_read_calls": 0,
                            "write_start_calls": 0,
                            "authorization_check_performed": False,
                            "local_disposition_confirmed": True,
                        },
                    },
                )
            if pending is None:
                return self._out(
                    req,
                    Reason.NO_PENDING_INTENT,
                    device=self._base_device(req.serial),
                    pending_intent_id=None,
                    verified=False,
                    verified_scope="LOCAL_INTENT_METADATA",
                    observations=zero_observations,
                )
            original_device = copy.deepcopy(pending["original_device"])
            if pending["intent_id"] != req.intent_id:
                return self._out(
                    req,
                    Reason.NO_PENDING_INTENT,
                    device=original_device,
                    pending_intent_id=None,
                    verified=False,
                    verified_scope="LOCAL_INTENT_METADATA",
                    observations={
                        **zero_observations,
                        "pending_intent_count": 1,
                    },
                )
            pending_id = pending["intent_id"]
            try:
                audit = self.intents.dispose(pending, self.clock.now())
            except Exception:
                return self._out(
                    req,
                    Reason.INTERNAL_ERROR,
                    device=original_device,
                    pending_intent_id=pending_id,
                    verified=None,
                    verified_scope="NONE",
                    observations={
                        **zero_observations,
                        "pending_intent_count": 1,
                        "state_commit_failed": True,
                    },
                )
            return self._out(
                req,
                Reason.LOCAL_DISPOSITION_RECORDED,
                device=original_device,
                pending_intent_id=pending_id,
                write_dispatched=False,
                observed_transition=False,
                verified=None,
                verified_scope="LOCAL_INTENT_METADATA",
                observations=zero_observations,
                data={"dispositions": [audit]},
            )

        return self._run_locked(req, req.serial, 0, body)

    def _try_archive(self, intent: dict[str, Any], resolution: str) -> bool:
        try:
            self.intents.archive(intent, resolution)
        except Exception:
            return False
        return True

    def _unknown(
        self,
        req: Request,
        *,
        device: dict[str, Any],
        intent_id: str,
        state_commit_failed: bool = False,
        lock_ownership_lost: bool = False,
    ) -> Outcome:
        observations: dict[str, Any] = {"pending_intent_count": 1}
        if state_commit_failed:
            observations["state_commit_failed"] = True
        if lock_ownership_lost:
            observations["lock_ownership_lost"] = True
        return self._out(
            req,
            Reason.OUTCOME_UNKNOWN,
            device=device,
            pending_intent_id=intent_id,
            write_dispatched=True,
            observed_transition=False,
            verified=None,
            verified_scope="NONE",
            next_step=next_step("wifi.recover", Reason.OUTCOME_UNKNOWN.value),
            observations=observations,
        )

    def _dispatch_open(
        self,
        req: Request,
        *,
        serial: str,
        record: dict[str, Any],
        identity: Identity,
        intent: dict[str, Any],
        device: dict[str, Any],
        capability: LiveIntentCapability,
    ) -> Outcome:
        assert req.target_ssid is not None
        key = canonical_device_key(serial)
        intent_id = intent["intent_id"]
        if not capability.confirms(
            intent,
            device_key=key,
            operation="wifi.connect.open",
            target=req.target_ssid,
        ):
            return self._out(
                req,
                Reason.INTERNAL_ERROR,
                device=device,
                pending_intent_id=intent_id,
                verified=None,
                verified_scope="NONE",
                observations={"pending_intent_count": 1},
            )
        mutation_args = (
            "shell",
            "cmd",
            "wifi",
            "connect-network",
            req.target_ssid,
            "open",
        )
        try:
            result = self.transport.run_device(
                serial,
                mutation_args,
                timeout_seconds=_WRITE_TIMEOUT,
                cancel=self.cancel,
            )
        except Exception:
            # A broken adapter cannot prove non-dispatch. The durable armed record remains
            # unresolved possible-dispatch and the public fact fails closed.
            return self._unknown(req, device=device, intent_id=intent_id)

        if not result.initiated:
            resolution = (
                "rejected"
                if result.authenticated_receipt == _RECEIPT_REJECTED
                else "aborted"
            )
            retained = not self._try_archive(intent, resolution)
            reason = (
                Reason.USER_CANCELLED
                if result.status is ResultStatus.CANCELLED
                else Reason.WRITE_NOT_DISPATCHED
            )
            observations: dict[str, Any] = {
                "pending_intent_count": 1 if retained else 0
            }
            if retained:
                observations["state_commit_failed"] = True
            return self._out(
                req,
                reason,
                device=device,
                pending_intent_id=intent_id,
                write_dispatched=False,
                observed_transition=False,
                verified=None,
                verified_scope="NONE",
                observations=observations,
            )

        # Popen success is now an irreversible in-memory invocation fact. Persisting
        # the dispatched phase is bookkeeping and can only fail into OUTCOME_UNKNOWN.
        try:
            self.intents.mark_dispatched(intent, updated_at=self.clock.now())
        except Exception:
            return self._unknown(
                req, device=device, intent_id=intent_id, state_commit_failed=True
            )

        try:
            if result.status is not ResultStatus.EXITED:
                return self._unknown(req, device=device, intent_id=intent_id)
            after = self._wifi_samples(serial, req.target_ssid)
            base_obs = {
                "wifi_enabled": after.last.wifi_enabled,
                "associated_target": after.last.associated_target,
                "has_usable_ip": after.last.has_usable_ip,
                "stable_samples": len(after.samples),
            }
            if after.stable_target:
                positive_obs = {**base_obs, "pending_intent_count": 0}
                try:
                    self.intents.record_verification(
                        intent,
                        verified=True,
                        observed_transition=True,
                        verified_scope="ASSOCIATION_AND_USABLE_IP",
                        updated_at=self.clock.now(),
                    )
                except Exception:
                    return self._out(
                        req,
                        Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED,
                        device=device,
                        pending_intent_id=intent_id,
                        write_dispatched=True,
                        observed_transition=True,
                        verified=True,
                        verified_scope="ASSOCIATION_AND_USABLE_IP",
                        observations={
                            **positive_obs,
                            "pending_intent_count": 1,
                            "state_commit_failed": True,
                        },
                    )
                try:
                    self.intents.archive(intent, "verified")
                except Exception:
                    return self._out(
                        req,
                        Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED,
                        device=device,
                        pending_intent_id=intent_id,
                        write_dispatched=True,
                        observed_transition=True,
                        verified=True,
                        verified_scope="ASSOCIATION_AND_USABLE_IP",
                        observations={
                            **positive_obs,
                            "pending_intent_count": 1,
                            "state_commit_failed": True,
                        },
                    )
                return self._out(
                    req,
                    Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED,
                    device=device,
                    pending_intent_id=intent_id,
                    write_dispatched=True,
                    observed_transition=True,
                    verified=True,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations=positive_obs,
                )

            if after.trusted_negative:
                receipt = result.authenticated_receipt
                if receipt == _RECEIPT_PERMISSION:
                    reason = Reason.PERMISSION_DENIED
                    scope = "NONE"
                    resolution = "rejected"
                elif receipt == _RECEIPT_REJECTED or result.returncode not in (0, None):
                    reason = Reason.CONNECT_REJECTED
                    scope = "NONE"
                    resolution = "rejected"
                else:
                    reason = Reason.VERIFICATION_MISMATCH
                    scope = "ASSOCIATION_AND_USABLE_IP"
                    resolution = "mismatch"
                negative_obs = {**base_obs, "pending_intent_count": 0}
                try:
                    self.intents.record_verification(
                        intent,
                        verified=False,
                        observed_transition=False,
                        verified_scope=scope,
                        updated_at=self.clock.now(),
                    )
                except Exception:
                    return self._out(
                        req,
                        reason,
                        device=device,
                        pending_intent_id=intent_id,
                        write_dispatched=True,
                        observed_transition=False,
                        verified=False,
                        verified_scope=scope,
                        observations={
                            **negative_obs,
                            "pending_intent_count": 1,
                            "state_commit_failed": True,
                        },
                    )
                try:
                    self.intents.archive(intent, resolution)
                except Exception:
                    return self._out(
                        req,
                        reason,
                        device=device,
                        pending_intent_id=intent_id,
                        write_dispatched=True,
                        observed_transition=False,
                        verified=False,
                        verified_scope=scope,
                        observations={
                            **negative_obs,
                            "pending_intent_count": 1,
                            "state_commit_failed": True,
                        },
                    )
                return self._out(
                    req,
                    reason,
                    device=device,
                    pending_intent_id=intent_id,
                    write_dispatched=True,
                    observed_transition=False,
                    verified=False,
                    verified_scope=scope,
                    observations=negative_obs,
                )

            return self._unknown(req, device=device, intent_id=intent_id)
        except ReadFailure:
            return self._unknown(req, device=device, intent_id=intent_id)
        except Exception:
            return self._unknown(req, device=device, intent_id=intent_id)

    def _op_wifi_recover(self, req: Request) -> Outcome:
        assert req.serial is not None and req.target_ssid is not None
        _, record = self._auth(req.serial, "wifi_recover")
        self._trust()
        key = canonical_device_key(req.serial)

        def body(_lock: ExclusiveDeviceLock) -> Outcome:
            pending = self.intents.pending(key)
            if pending is None:
                return self._out(
                    req,
                    Reason.NO_PENDING_INTENT,
                    device=self._device(req.serial, record),
                    pending_intent_id=None,
                    verified=False,
                    verified_scope="LOCAL_INTENT_METADATA",
                    observations={"pending_intent_count": 0},
                )
            pending_id = pending["intent_id"]
            original_device = copy.deepcopy(pending["original_device"])
            if pending["verified"] is True:
                try:
                    self.intents.archive(pending, "verified")
                except Exception:
                    return self._out(
                        req,
                        Reason.INTERNAL_ERROR,
                        device=original_device,
                        pending_intent_id=pending_id,
                        verified=None,
                        verified_scope="NONE",
                        observations={
                            "pending_intent_count": 1,
                            "state_commit_failed": True,
                        },
                    )
                return self._out(
                    req,
                    Reason.INTENT_VERIFIED_SATISFIED,
                    device=original_device,
                    pending_intent_id=pending_id,
                    write_dispatched=False,
                    verified=True,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations={"pending_intent_count": 0},
                )

            # Diagnostics are allowed, but their target result is never used to confirm
            # this earlier pending intent. No live capability exists on recovery.
            try:
                self._preflight_identity(req, req.serial, record)
                diagnostic = self._wifi_samples(req.serial, req.target_ssid)
            except ReadFailure as failure:
                return self._out(
                    req,
                    failure.reason,
                    device=original_device,
                    pending_intent_id=pending_id,
                    verified_scope=failure.scope,
                    observations={"pending_intent_count": 1},
                )
            return self._out(
                req,
                Reason.PENDING_INTENT,
                device=original_device,
                pending_intent_id=pending_id,
                verified=None,
                verified_scope="NONE",
                observations={
                    "pending_intent_count": 1,
                    "stable_samples": len(diagnostic.samples),
                },
            )

        return self._run_locked(req, req.serial, req.lock_wait_ms, body)

    def _op_wifi_status(self, req: Request) -> Outcome:
        assert req.serial is not None and req.target_ssid is not None
        _, record = self._auth(req.serial, "wifi_status")
        self._trust()

        def body(_lock: ExclusiveDeviceLock) -> Outcome:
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
                return self._out(
                    req,
                    Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED,
                    device=device,
                    verified=True,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations=observations,
                )
            if stability.saw_disabled:
                return self._out(
                    req,
                    Reason.WIFI_DISABLED,
                    device=device,
                    verified=False,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations=observations,
                )
            if stability.saw_other:
                return self._out(
                    req,
                    Reason.STATE_CONFLICT,
                    device=device,
                    verified=False,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations=observations,
                )
            return self._out(
                req,
                Reason.VERIFICATION_MISMATCH,
                device=device,
                verified=False,
                verified_scope="ASSOCIATION_AND_USABLE_IP",
                observations=observations,
            )

        return self._run_locked(req, req.serial, req.lock_wait_ms, body)

    def _op_wifi_connect(self, req: Request) -> Outcome:
        assert req.serial is not None and req.security is not None
        if req.mode == "dry_run":
            return self._out(
                req,
                Reason.PLAN_ONLY,
                device=self._base_device(req.serial),
                verified=None,
                verified_scope="PLAN_ONLY",
            )
        if req.security in ("wpa2", "wpa3"):
            _, record = self._auth(req.serial, "wifi_open_apply")
            return self._out(
                req,
                Reason.CREDENTIAL_CHANNEL_UNAVAILABLE,
                device=self._device(req.serial, record),
                verified=None,
                verified_scope="NONE",
                manual_action=self._manual("wifi.connect"),
            )
        assert req.target_ssid is not None
        _, record = self._auth(req.serial, "wifi_open_apply")
        decision, approved = self.auth.allows_open(
            req.serial, req.target_ssid, self.clock.now()
        )
        if decision.status is not AuthStatus.OK:
            raise ReadFailure(
                Reason.AUTHORIZATION_EXPIRED
                if decision.status is AuthStatus.EXPIRED
                else Reason.DEVICE_UNAUTHORIZED,
                scope="AUTHORIZATION_METADATA",
            )
        if not approved:
            raise ReadFailure(
                Reason.DEVICE_UNAUTHORIZED, scope="AUTHORIZATION_METADATA"
            )
        self._trust()
        key = canonical_device_key(req.serial)

        def body(lock: ExclusiveDeviceLock) -> Outcome:
            pending = self.intents.pending(key)
            if pending is not None:
                original_device = copy.deepcopy(pending["original_device"])
                pending_id = pending["intent_id"]
                if pending["verified"] is True:
                    try:
                        self.intents.archive(pending, "verified")
                    except Exception:
                        return self._out(
                            req,
                            Reason.INTERNAL_ERROR,
                            device=original_device,
                            pending_intent_id=pending_id,
                            verified=None,
                            verified_scope="NONE",
                            observations={
                                "pending_intent_count": 1,
                                "state_commit_failed": True,
                            },
                        )
                    return self._out(
                        req,
                        Reason.INTENT_VERIFIED_SATISFIED,
                        device=original_device,
                        pending_intent_id=pending_id,
                        verified=True,
                        verified_scope="ASSOCIATION_AND_USABLE_IP",
                        observations={"pending_intent_count": 0},
                    )
                return self._out(
                    req,
                    Reason.PENDING_INTENT,
                    device=original_device,
                    pending_intent_id=pending_id,
                    verified=None,
                    verified_scope="NONE",
                    observations={"pending_intent_count": 1},
                )

            identity = self._preflight_identity(req, req.serial, record)
            help_support = self._wifi_help(req.serial)
            if not help_support.status or not help_support.connect_open:
                raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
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
                return self._out(
                    req,
                    Reason.ALREADY_SATISFIED,
                    device=device,
                    verified=True,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations=base_obs,
                )
            if pre.saw_disabled:
                return self._out(
                    req,
                    Reason.WIFI_DISABLED,
                    device=device,
                    verified=False,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations=base_obs,
                )
            if pre.saw_other or pre.saw_target_without_ip:
                return self._out(
                    req,
                    Reason.STATE_CONFLICT,
                    device=device,
                    verified=False,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations=base_obs,
                )
            if not pre.trusted_negative:
                raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)

            conflicts = self._conflicts(req.serial)
            if conflicts.vpn_active or conflicts.portal_suspected:
                return self._out(
                    req,
                    Reason.STATE_CONFLICT,
                    device=device,
                    verified=False,
                    verified_scope="NONE",
                    observations={
                        **base_obs,
                        "vpn_active": conflicts.vpn_active,
                        "portal_suspected": conflicts.portal_suspected,
                    },
                )

            final_decision, final_approved = self.auth.allows_open(
                req.serial, req.target_ssid, self.clock.now()
            )
            if final_decision.status is AuthStatus.EXPIRED:
                return self._out(
                    req,
                    Reason.AUTHORIZATION_EXPIRED_BEFORE_WRITE,
                    device=device,
                    verified=False,
                    verified_scope="AUTHORIZATION_METADATA",
                    observations={"pending_intent_count": 0},
                )
            if final_decision.status is not AuthStatus.OK or not final_approved:
                return self._out(
                    req,
                    Reason.DEVICE_UNAUTHORIZED,
                    device=device,
                    verified=False,
                    verified_scope="AUTHORIZATION_METADATA",
                    observations={"pending_intent_count": 0},
                )
            if self.cancel.is_cancelled():
                return self._out(
                    req,
                    Reason.USER_CANCELLED,
                    device=device,
                    verified=None,
                    verified_scope="NONE",
                    observations={"pending_intent_count": 0},
                )
            try:
                intent = self.intents.arm(key, self.clock.now(), device)
            except ArmCommitFailure as failure:
                retained = failure.pending_retained
                return self._out(
                    req,
                    Reason.INTERNAL_ERROR,
                    device=failure.original_device,
                    pending_intent_id=failure.pending_intent_id,
                    write_dispatched=False,
                    observed_transition=False,
                    verified=None,
                    verified_scope="NONE",
                    observations={
                        "pending_intent_count": 1 if retained else 0,
                        "state_commit_failed": True,
                    },
                )
            except Exception:
                return self._out(
                    req,
                    Reason.INTERNAL_ERROR,
                    device=device,
                    verified=None,
                    verified_scope="NONE",
                    observations={
                        "pending_intent_count": 0,
                        "state_commit_failed": True,
                    },
                )
            intent_id = intent["intent_id"]
            capability = LiveIntentCapability(
                device_key=key,
                intent_id=intent_id,
                operation="wifi.connect.open",
                target=req.target_ssid,
            )
            try:
                lock.assert_owned()
            except Exception:
                return self._out(
                    req,
                    Reason.INTERNAL_ERROR,
                    device=device,
                    pending_intent_id=intent_id,
                    verified=None,
                    verified_scope="NONE",
                    observations={
                        "pending_intent_count": 1,
                        "lock_ownership_lost": True,
                    },
                )

            final_decision, final_approved = self.auth.allows_open(
                req.serial, req.target_ssid, self.clock.now()
            )
            if final_decision.status is AuthStatus.EXPIRED:
                retained = not self._try_archive(intent, "aborted")
                return self._out(
                    req,
                    Reason.AUTHORIZATION_EXPIRED_BEFORE_WRITE,
                    device=device,
                    pending_intent_id=intent_id,
                    verified=False,
                    verified_scope="AUTHORIZATION_METADATA",
                    observations={
                        "pending_intent_count": 1 if retained else 0,
                        **({"state_commit_failed": True} if retained else {}),
                    },
                )
            if final_decision.status is not AuthStatus.OK or not final_approved:
                retained = not self._try_archive(intent, "aborted")
                return self._out(
                    req,
                    Reason.DEVICE_UNAUTHORIZED,
                    device=device,
                    pending_intent_id=intent_id,
                    verified=False,
                    verified_scope="AUTHORIZATION_METADATA",
                    observations={
                        "pending_intent_count": 1 if retained else 0,
                        **({"state_commit_failed": True} if retained else {}),
                    },
                )
            if self.cancel.is_cancelled():
                retained = not self._try_archive(intent, "aborted")
                return self._out(
                    req,
                    Reason.USER_CANCELLED,
                    device=device,
                    pending_intent_id=intent_id,
                    verified=None,
                    verified_scope="NONE",
                    observations={
                        "pending_intent_count": 1 if retained else 0,
                        **({"state_commit_failed": True} if retained else {}),
                    },
                )
            return self._dispatch_open(
                req,
                serial=req.serial,
                record=record,
                identity=identity,
                intent=intent,
                device=device,
                capability=capability,
            )

        return self._run_locked(req, req.serial, req.lock_wait_ms, body)


def build_production_service(clock: Clock | None = None) -> AdbFlowService:
    active_clock = clock or SystemClock()
    return AdbFlowService(
        transport=production_transport(),
        clock=active_clock,
        state_root=SecureStateRoot(default_state_root()),
        certified=CertifiedMatrix.production(),
        cancel=CancelToken(),
    )
