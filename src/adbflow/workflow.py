"""V2 bounded workflows over injected transport, clock, and OS-backed state."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timezone
from typing import Any

from .auth import AuthDecision, AuthStatus, AuthorizationStore, AuthoritySnapshot
from .certified import CertifiedMatrix
from .clock import CancelToken, Clock, SystemClock
from .contracts import CONTRACT, Outcome, Reason, Request, reason_state
from .intents import IntentStore, PendingIntentPresent
from .locking import CanonicalLockManager, DeviceLocked, LockInfrastructureError, LockOwnershipLost
from .m7 import IdentityError, InstallationIdentity, valid_device_ref
from .parsers import (
    AccountObservation, ConflictObservation, InventoryDevice, WifiHelpSupport, WifiSnapshot,
    clean_text, parse_airplane, parse_connectivity_conflicts, parse_google_account_checkin,
    parse_inventory, parse_package_presence, parse_proxy_setting, parse_release,
    parse_safe_model, parse_sdk, parse_uid, parse_wifi_help, parse_wifi_status,
    trusted_adb_version,
)
from .redaction import canonical_device_key
from .runtime_contract import ROWS, _safe_model as _runtime_safe_model, fixed_diagnostics, is_canonical_uuid4
from .state import SecureStateRoot, StateSecurityError, default_state_root
from .transport import AdbTransport, ResultStatus, TransportResult, production_transport


_READ_RETRY_MAX = 1
_STABILITY_SAMPLES = 2
_STABILITY_INTERVAL = 0.05
_DEVICE_TIMEOUT = 8.0
_WRITE_TIMEOUT = 12.0
_CANCEL_OPERATIONS = frozenset(
    CONTRACT["reachability_freeze"]["USER_CANCELLED"]["operations"]
)


class ReadFailure(Exception):
    """A fixed product reason and optional catalog identity; no raw output."""

    def __init__(
        self,
        reason: Reason | str,
        catalog_id: str | None = None,
        *,
        pending_intent_id: str | None = None,
        observations: dict[str, Any] | None = None,
    ) -> None:
        self.reason = Reason(reason)
        super().__init__(self.reason.value)
        self.catalog_id = catalog_id
        self.pending_intent_id = pending_intent_id
        self.observations = observations or {}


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
        self.identity = InstallationIdentity(state_root)
        self.certified = certified
        self.cancel = cancel
        self._diagnostics = fixed_diagnostics()
        self._dispatch_attempted = False
        self._armed_intent_id: str | None = None
        self._armed_device: dict[str, Any] | None = None
        self._dispatch_commit_failed = False

    def _out(
        self,
        req: Request,
        reason: Reason | str,
        *,
        catalog_id: str | None = None,
        device: dict[str, Any] | None = None,
        **fields: Any,
    ) -> Outcome:
        requested = Reason(reason)
        candidates = [ROWS[catalog_id]] if catalog_id is not None else [
            row for row in CONTRACT["exit_catalog"]
            if row["operation"] == req.operation and row["reason_code"] == requested.value
        ]
        if not candidates:
            raise StateSecurityError("outcome catalog")
        provided = {key: value for key, value in fields.items() if key in {
            "verified", "verified_scope", "write_dispatched", "observed_transition", "pending_effect"
        }}
        matching = [
            row for row in candidates
            if all(key not in provided or row[key] == value for key, value in provided.items())
        ]
        if not matching:
            raise StateSecurityError("outcome axes")
        row = matching[0]
        if row["operation"] != req.operation or row["reason_code"] != requested.value:
            raise StateSecurityError("outcome operation")
        observations = dict(self._diagnostics)
        observations.update(fields.pop("observations", {}) or {})
        if self._dispatch_commit_failed:
            observations["state_commit_failed"] = True
        manual = fields.pop("manual_action", None)
        if manual is None and row["reason_code"] in {
            "WIFI_HUMAN_INPUT_REQUIRED", "GOOGLE_HUMAN_GUIDANCE_REQUIRED",
            "GOOGLE_HUMAN_REPORT_WAITING", "CREDENTIAL_CHANNEL_UNAVAILABLE",
        }:
            manual = dict(CONTRACT["manual_actions"][req.operation])
        next_step = fields.pop("next_step", None)
        if next_step is None and req.operation == "wifi.connect" and requested.value in {
            "OUTCOME_UNKNOWN", "PENDING_INTENT",
        }:
            next_step = {
                "action": "wifi.recover",
                "reason_code": requested.value,
                "automatic": False,
            }
        pending_intent_id = fields.pop("pending_intent_id", None)
        if pending_intent_id is not None and not is_canonical_uuid4(pending_intent_id):
            raise StateSecurityError("pending intent identity")
        if row["write_dispatched"] is True and not is_canonical_uuid4(pending_intent_id):
            raise StateSecurityError("dispatch without durable intent identity")
        explicit_ref = fields.pop("device_ref", None)
        resolved_ref = explicit_ref if valid_device_ref(explicit_ref) else (
            device.get("device_ref") if isinstance(device, dict) and valid_device_ref(device.get("device_ref")) else None
        )
        return Outcome(
            operation=req.operation,
            mode=req.mode,
            reason=requested,
            device_ref=resolved_ref,
            device=device,
            write_dispatched=fields.pop("write_dispatched", row["write_dispatched"]),
            observed_transition=fields.pop("observed_transition", row["observed_transition"]),
            verified=fields.pop("verified", row["verified"]),
            verified_scope=fields.pop("verified_scope", row["verified_scope"]),
            manual_action=manual,
            next_step=next_step,
            pending_intent_id=pending_intent_id,
            observations=observations,
            data=fields.pop("data", {}) or {},
            observed_at=_iso(self.clock),
            pending_effect=fields.pop("pending_effect", row["pending_effect"]),
            catalog_id=row["id"],
        )

    @staticmethod
    def _base_device(serial: str | None) -> dict[str, Any] | None:
        # A CLI serial or its textual shape is not transport evidence. Until a
        # host inventory item proves local physical USB, no device object is
        # emitted.
        return None

    @staticmethod
    def _device(
        serial: str,
        record: dict[str, Any] | None,
        identity: Identity | None = None,
        identity_verified: bool = False,
    ) -> dict[str, Any] | None:
        if not isinstance(record, dict) or record.get("transport") != "usb":
            return None
        alias = record.get("alias")
        masked = record.get("masked_serial")
        ref = record.get("device_ref")
        if not valid_device_ref(ref) or not isinstance(alias, str) or not alias or not isinstance(masked, str) or not masked:
            return None
        return {
            "device_ref": ref,
            "alias": alias,
            "masked_serial": masked,
            "transport": "usb",
            "model": identity.model if identity else None,
            "identity_verified": identity_verified,
        }

    def _note_authority_check(self) -> None:
        self._diagnostics["authorization_check_performed"] = True

    def _snapshot(
        self,
        lock: Any,
        serial: str,
        action: str,
    ) -> AuthoritySnapshot:
        self._note_authority_check()
        return self.auth.snapshot_locked(lock, serial, action, self.clock.now())

    @staticmethod
    def _auth_failure(snapshot: AuthoritySnapshot, action: str = "") -> ReadFailure:
        decision = snapshot.decision
        if decision.status is AuthStatus.EXPIRED:
            return ReadFailure(Reason.AUTHORIZATION_EXPIRED)
        if decision.status is AuthStatus.MISSING:
            return ReadFailure(Reason.DEVICE_UNAUTHORIZED)
        if decision.status is AuthStatus.ACTION_FORBIDDEN:
            return ReadFailure(Reason.DEVICE_UNAUTHORIZED)
        if decision.status is AuthStatus.INVALID:
            raise StateSecurityError("authority invalid")
        return ReadFailure(Reason.DEVICE_UNAUTHORIZED)

    def _require_authority(self, lock: Any, serial: str, action: str) -> AuthoritySnapshot:
        snapshot = self._snapshot(lock, serial, action)
        if snapshot.decision.status is not AuthStatus.OK or snapshot.decision.record is None:
            failure = self._auth_failure(snapshot, action)
            if snapshot.decision.status is AuthStatus.INVALID:
                raise StateSecurityError("authority invalid")
            raise failure
        return snapshot

    def _check_cancel(self) -> None:
        if self.cancel.is_cancelled():
            raise ReadFailure(Reason.USER_CANCELLED)

    @staticmethod
    def _permission(result: TransportResult) -> bool:
        # A transport/authenticator returned a structured permission signal.
        # Arbitrary text in a post-Popen mutation is deliberately not inspected
        # as an authenticated permission receipt by _dispatch_open.
        return bool(result.permission_denied)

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
            self._diagnostics["transport_calls"] += 1
            if not host:
                self._diagnostics["device_read_calls"] += 1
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
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
        if last.status is not ResultStatus.EXITED:
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
        if last.returncode != 0:
            raise ReadFailure(Reason.TRANSPORT_DISCONNECTED if disconnect_nonzero else Reason.OBSERVATION_UNAVAILABLE)
        if last.stderr_anomalous:
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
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

    def _identity(self, serial: str, record: dict[str, Any]) -> Identity:
        state_result = self._run(serial, ("get-state",), disconnect_nonzero=True)
        text = clean_text(state_result.stdout)
        if text is None or text.strip() != "device":
            raise ReadFailure(Reason.TRANSPORT_DISCONNECTED)
        uid = self._parsed(serial, ("shell", "id", "-u"), parse_uid)
        if uid != 2000:
            raise ReadFailure(Reason.PERMISSION_DENIED)
        sdk = self._parsed(serial, ("shell", "getprop", "ro.build.version.sdk"), parse_sdk)
        if sdk < 30 or sdk > 36:
            raise ReadFailure(Reason.UNSUPPORTED_OS)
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
        unsupported = Reason.UNSUPPORTED_OS
        if not any(row["operation"] == req.operation and row["reason_code"] == unsupported.value for row in CONTRACT["exit_catalog"]):
            raise StateSecurityError("unsupported os catalog")
        return self._identity(serial, record)

    def _wifi_samples(self, serial: str, target: str, count: int = _STABILITY_SAMPLES) -> Stability:
        samples: list[WifiSnapshot] = []
        for index in range(count):
            result = self._run(serial, ("shell", "cmd", "wifi", "status"))
            snapshot = parse_wifi_status(result.stdout, target)
            if snapshot is None or not snapshot.observable or snapshot.intermediate:
                raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
            samples.append(snapshot)
            if index + 1 < count:
                self._check_cancel()
                self.clock.sleep(_STABILITY_INTERVAL)
        signatures = {
            (item.wifi_enabled, item.associated_target, item.has_usable_ip,
             item.other_network_associated, item.current_ssid_known)
            for item in samples
        }
        if len(signatures) != 1:
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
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
        if connectivity.vpn_active is None or connectivity.portal_suspected is None:
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE)
        return ConflictObservation(
            vpn_active=connectivity.vpn_active,
            portal_suspected=connectivity.portal_suspected,
            airplane_mode_on=airplane,
            proxy_active=proxy_a or proxy_b,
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
        self._check_cancel()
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
        self._diagnostics = fixed_diagnostics()
        self._dispatch_attempted = False
        self._armed_intent_id = None
        self._armed_device = None
        self._dispatch_commit_failed = False
        outcome: Outcome | None = None
        try:
            handler = getattr(self, "_op_" + req.operation.replace(".", "_").replace("-", "_"))
            outcome = handler(req)
        except ReadFailure as failure:
            outcome = self._out(
                req, failure.reason, catalog_id=failure.catalog_id,
                device=self._base_device(req.serial),
                pending_intent_id=failure.pending_intent_id,
                observations=failure.observations,
            )
        except DeviceLocked:
            outcome = self._out(req, Reason.DEVICE_LOCKED, device=self._base_device(req.serial))
        except PendingIntentPresent:
            outcome = self._out(req, Reason.PENDING_INTENT, device=self._base_device(req.serial))
        except (LockOwnershipLost, LockInfrastructureError):
            if self._dispatch_attempted and req.operation == "wifi.connect":
                outcome = self._out(
                    req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_internal",
                    device=self._armed_device, pending_intent_id=self._armed_intent_id,
                )
            else:
                outcome = self._out(req, Reason.INTERNAL_ERROR, device=self._base_device(req.serial))
        except StateSecurityError as exc:
            if self._dispatch_attempted and req.operation == "wifi.connect":
                outcome = self._out(
                    req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_internal",
                    device=self._armed_device, pending_intent_id=self._armed_intent_id,
                )
            else:
                outcome = self._out(req, Reason.INTERNAL_ERROR, device=self._base_device(req.serial))
            outcome.observations["state_commit_failed"] = True
        except KeyboardInterrupt:
            if self._dispatch_attempted and req.operation == "wifi.connect":
                outcome = self._out(
                    req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_internal",
                    device=self._armed_device, pending_intent_id=self._armed_intent_id,
                )
                outcome.observations["state_commit_failed"] = True
            elif req.operation in _CANCEL_OPERATIONS:
                if (
                    req.operation == "wifi.connect"
                    and req.serial is not None
                    and self._armed_intent_id is not None
                ):
                    try:
                        with self.locks.acquire(req.serial) as lock:
                            pending = self.intents.pending(canonical_device_key(req.serial))
                            if pending is not None and pending["intent_id"] == self._armed_intent_id:
                                self.intents.archive(pending, "aborted", lock=lock)
                    except Exception:
                        outcome = self._out(
                            req, Reason.USER_CANCELLED,
                            catalog_id="wifi.connect.start_cancelled_archive_failed",
                            device=self._armed_device, pending_intent_id=self._armed_intent_id,
                        )
                        outcome.observations["state_commit_failed"] = True
                    else:
                        outcome = self._out(
                            req, Reason.USER_CANCELLED,
                            catalog_id="wifi.connect.start_cancelled",
                            device=self._armed_device, pending_intent_id=self._armed_intent_id,
                        )
                else:
                    outcome = self._out(
                        req, Reason.USER_CANCELLED,
                        device=self._armed_device,
                    )
            else:
                outcome = self._out(
                    req, Reason.INTERNAL_ERROR, device=self._armed_device
                )
                outcome.observations["state_commit_failed"] = True
        except Exception:
            if self._dispatch_attempted and req.operation == "wifi.connect":
                outcome = self._out(
                    req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_internal",
                    device=self._armed_device, pending_intent_id=self._armed_intent_id,
                )
            else:
                outcome = self._out(req, Reason.INTERNAL_ERROR, device=self._base_device(req.serial))
        if req.serial is not None:
            cleanup = self.locks.pop_cleanup_faults(canonical_device_key(req.serial))
            if cleanup:
                outcome.observations.update(cleanup)
                if outcome.operation == "wifi.connect" and outcome.write_dispatched:
                    release_rows = {
                        "WIFI_ASSOCIATION_AND_IP_OBSERVED": "wifi.connect.post_positive_lock_release_failed",
                        "OUTCOME_UNKNOWN": "wifi.connect.post_unknown_lock_release_failed",
                        "PERMISSION_DENIED": "wifi.connect.post_permission_lock_release_failed",
                        "CONNECT_REJECTED": "wifi.connect.post_rejected_lock_release_failed",
                        "VERIFICATION_MISMATCH": "wifi.connect.post_mismatch_lock_release_failed",
                    }
                    replacement = release_rows.get(outcome.reason.value)
                    if replacement is not None:
                        outcome.catalog_id = replacement
                elif outcome.operation == "intent.dispose" and outcome.reason is Reason.LOCAL_DISPOSITION_RECORDED:
                    outcome.catalog_id = "intent.dispose.release_failed"
        return outcome

    def _validate_pending_origin(self, pending: dict[str, Any]) -> None:
        try:
            key = self.intents._key_for_record(pending)
            authority = self.auth.raw_lookup_key(key)
        except StateSecurityError:
            authority = None
        if not self.intents.device_matches_authority(pending, authority):
            raise StateSecurityError("pending model provenance")

    def _op_inventory(self, req: Request) -> Outcome:
        try:
            devices = self._host_inventory()
        except ReadFailure as failure:
            ids = {
                Reason.PRODUCTION_ADB_UNTRUSTED: "inventory.trust_failure",
                Reason.PERMISSION_DENIED: "inventory.permission",
                Reason.TRANSPORT_DISCONNECTED: "inventory.disconnected",
                Reason.READ_TIMEOUT: "inventory.timeout",
                Reason.OBSERVATION_UNAVAILABLE: "inventory.unavailable",
                Reason.USER_CANCELLED: "inventory.cancelled",
            }
            if failure.reason in ids:
                failure.catalog_id = ids[failure.reason]
            raise
        items: list[dict[str, Any]] = []
        for item in devices:
            projected = item.safe()
            for field in ("model", "product", "device"):
                if projected.get(field) is not None and (projected[field] == item.raw_serial or not _runtime_safe_model(projected[field])):
                    projected[field] = None
            projected["device_ref"] = None
            projected["alias"] = "device-0000000000"
            projected["masked_serial"] = "[REDACTED_MAP_000000000000]"
            try:
                key = self.identity.require_verified_key()
                keyed = self.identity.device_record(
                    item.raw_serial, model=item.model, identity_verified=False
                )
                projected["device_ref"] = keyed["device_ref"]
                projected["alias"] = keyed["alias"]
                projected["masked_serial"] = keyed["masked_serial"]
            except (IdentityError, StateSecurityError):
                pass
            items.append(projected)
        return self._out(
            req, Reason.INVENTORY_OBSERVED, catalog_id="inventory.observed", device=None,
            data={"items": items},
        )

    def _op_check(self, req: Request) -> Outcome:
        assert req.serial is not None
        with self.locks.acquire(req.serial, req.lock_wait_ms) as lock:
            snapshot = self._require_authority(lock, req.serial, "check")
            record = snapshot.decision.record
            assert record is not None
            self._trust()
            key = canonical_device_key(req.serial)
            pending = self.intents.pending(key)
            identity = self._preflight_identity(req, req.serial, record)
            return self._out(
                req, Reason.DEVICE_BASELINE_VERIFIED,
                catalog_id="check.baseline",
                device=self._device(req.serial, record, identity, True),
                observations={"pending_intent_count": 1 if pending else 0},
            )

    def _op_wifi_status(self, req: Request) -> Outcome:
        assert req.serial is not None and req.target_ssid is not None
        with self.locks.acquire(req.serial, req.lock_wait_ms) as lock:
            snapshot = self._require_authority(lock, req.serial, "wifi_status")
            record = snapshot.decision.record
            assert record is not None
            self._trust()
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
                return self._out(req, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED, catalog_id="wifi.status.positive", device=device, observations=observations)
            if stability.saw_disabled:
                return self._out(req, Reason.WIFI_DISABLED, catalog_id="wifi.status.disabled", device=device, observations=observations)
            if stability.saw_other or stability.saw_target_without_ip:
                return self._out(req, Reason.STATE_CONFLICT, catalog_id="wifi.status.conflict", device=device, observations=observations)
            return self._out(req, Reason.VERIFICATION_MISMATCH, catalog_id="wifi.status.mismatch", device=device, observations=observations)

    def _op_wifi_connect(self, req: Request) -> Outcome:
        assert req.serial is not None and req.security is not None
        if req.mode == "dry_run":
            return self._out(
                req, Reason.PLAN_ONLY, catalog_id="wifi.connect.dry_run",
                device=self._base_device(req.serial),
            )
        if req.security in ("wpa2", "wpa3"):
            with self.locks.acquire(req.serial, req.lock_wait_ms) as lock:
                snapshot = self._snapshot(lock, req.serial, "wifi_open_apply")
                record = snapshot.decision.record
                if snapshot.decision.status is AuthStatus.EXPIRED:
                    return self._out(req, Reason.AUTHORIZATION_EXPIRED, catalog_id="wifi.connect.protected.auth_expired", device=self._base_device(req.serial))
                if snapshot.decision.status is not AuthStatus.OK or record is None:
                    return self._out(req, Reason.DEVICE_UNAUTHORIZED, catalog_id="wifi.connect.protected.auth_missing", device=self._base_device(req.serial))
                return self._out(
                    req, Reason.CREDENTIAL_CHANNEL_UNAVAILABLE,
                    catalog_id="wifi.connect.protected.channel",
                    device=self._device(req.serial, record),
                    manual_action=self._manual("wifi.connect"),
                )
        assert req.target_ssid is not None
        key = canonical_device_key(req.serial)
        with self.locks.acquire(req.serial, req.lock_wait_ms) as lock:
            snapshot = self._snapshot(lock, req.serial, "wifi_open_apply")
            decision = snapshot.decision
            if decision.status is AuthStatus.EXPIRED:
                return self._out(req, Reason.AUTHORIZATION_EXPIRED, catalog_id="wifi.connect.auth_expired", device=self._base_device(req.serial))
            if decision.status is not AuthStatus.OK or decision.record is None:
                return self._out(req, Reason.DEVICE_UNAUTHORIZED, catalog_id="wifi.connect.auth_missing", device=self._base_device(req.serial))
            record = decision.record
            _, approved, epoch, generation = self.auth.allows_open_locked(
                lock, req.serial, req.target_ssid, self.clock.now(),
                expected_revocation_epoch=snapshot.revocation_epoch,
                expected_generation=snapshot.authority_generation,
            )
            if not approved:
                return self._out(req, Reason.DEVICE_UNAUTHORIZED, catalog_id="wifi.connect.auth_missing", device=self._device(req.serial, record))
            assert epoch is not None and generation is not None
            self._trust()
            pending = self.intents.pending(key)
            if pending is not None:
                self._validate_pending_origin(pending)
                device = self._device(req.serial, record, None, False)
                if pending.get("verified") is True:
                    self.intents.archive(pending, "verified", lock=lock)
                    return self._out(
                        req, Reason.INTENT_VERIFIED_SATISFIED,
                        catalog_id="wifi.connect.pending_preverified",
                        device=device, pending_intent_id=pending["intent_id"],
                        observations={"pending_intent_count": 0},
                    )
                return self._out(
                    req, Reason.PENDING_INTENT,
                    catalog_id="wifi.connect.pending_unresolved",
                    device=device, pending_intent_id=pending["intent_id"],
                    observations={"pending_intent_count": 1},
                )
            identity = self._preflight_identity(req, req.serial, record)
            help_support = self._wifi_help(req.serial)
            if not help_support.status or not help_support.connect_open:
                raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE, "wifi.connect.help_unavailable")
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
                return self._out(req, Reason.ALREADY_SATISFIED, catalog_id="wifi.connect.pre_positive", device=device, observations=base_obs)
            if pre.saw_disabled:
                return self._out(req, Reason.WIFI_DISABLED, catalog_id="wifi.connect.pre_disabled", device=device, observations=base_obs)
            if pre.saw_other or pre.saw_target_without_ip:
                return self._out(req, Reason.STATE_CONFLICT, catalog_id="wifi.connect.pre_conflict", device=device, observations=base_obs)
            conflicts = self._conflicts(req.serial)
            conflict_obs = {
                **base_obs,
                "airplane_mode_on": conflicts.airplane_mode_on,
                "proxy_active": conflicts.proxy_active,
                "vpn_active": conflicts.vpn_active,
                "portal_suspected": conflicts.portal_suspected,
            }
            if conflicts.airplane_mode_on or conflicts.proxy_active or conflicts.vpn_active or conflicts.portal_suspected:
                return self._out(req, Reason.STATE_CONFLICT, catalog_id="wifi.connect.conflict_present", device=device, observations=conflict_obs)
            # Final TTL/action/approval/epoch check before write-ahead arm.
            final, _, _, _ = self.auth.allows_open_locked(
                lock, req.serial, req.target_ssid, self.clock.now(),
                expected_revocation_epoch=epoch, expected_generation=generation,
            )
            if final.status is AuthStatus.EXPIRED:
                return self._out(req, Reason.AUTHORIZATION_EXPIRED_BEFORE_WRITE, catalog_id="wifi.connect.final_expired", device=device)
            if final.status is not AuthStatus.OK:
                return self._out(req, Reason.DEVICE_UNAUTHORIZED, catalog_id="wifi.connect.final_missing", device=device)
            self._check_cancel()
            try:
                intent = self.intents.arm(
                    key, self.clock.now(), device, lock=lock, trusted_model_origin=True,
                    epoch_pin=epoch,
                )
                # From arm onward every durable and returned fact uses the
                # installation-keyed opaque model token, never the raw model.
                device = dict(intent["original_device"])
                self._armed_intent_id = intent["intent_id"]
                self._armed_device = device
            except StateSecurityError:
                outcome = self._out(req, Reason.INTERNAL_ERROR, catalog_id="wifi.connect.arm_failed", device=device)
                outcome.observations["state_commit_failed"] = True
                return outcome
            return self._dispatch_open(
                req, lock=lock, serial=req.serial, record=record, intent=intent,
                device=device, expected_epoch=epoch, expected_generation=generation,
            )

    def _archive_and_outcome(
        self,
        req: Request,
        lock: Any,
        intent: dict[str, Any],
        *,
        reason: Reason,
        catalog_id: str,
        failed_id: str,
        resolution: str,
        device: dict[str, Any],
        write: bool = False,
    ) -> Outcome:
        pending_effect = "ARMED_RETAINED" if not write else "DISPATCHED_UNKNOWN_RETAINED"
        try:
            self.intents.archive(intent, resolution, lock=lock)
        except StateSecurityError:
            row = CONTRACT["exit_catalog"]
            valid = any(
                item["operation"] == req.operation
                and item["reason_code"] == reason.value
                and item["write_dispatched"] is write
                and item["pending_effect"] == pending_effect
                for item in row
            )
            if valid:
                outcome = self._out(
                    req, reason, catalog_id=failed_id,
                    device=device, pending_intent_id=intent.get("intent_id"),
                    write_dispatched=write, pending_effect=pending_effect,
                )
            else:
                outcome = self._out(
                    req, Reason.INTERNAL_ERROR, catalog_id="wifi.connect.start_ownership_lost",
                    device=device, pending_intent_id=intent.get("intent_id"),
                )
            outcome.observations["state_commit_failed"] = True
            return outcome
        return self._out(
            req, reason, catalog_id=catalog_id, device=device,
            pending_intent_id=intent.get("intent_id"), write_dispatched=write,
        )

    def _dispatch_open(
        self,
        req: Request,
        *,
        lock: Any,
        serial: str,
        record: dict[str, Any],
        intent: dict[str, Any],
        device: dict[str, Any],
        expected_epoch: int,
        expected_generation: int,
    ) -> Outcome:
        assert req.target_ssid is not None
        pid = intent["intent_id"]
        key = canonical_device_key(serial)
        mutation_args = ("shell", "cmd", "wifi", "connect-network", req.target_ssid, "open")
        if self.cancel.is_cancelled():
            return self._archive_and_outcome(
                req, lock, intent, reason=Reason.USER_CANCELLED,
                catalog_id="wifi.connect.start_cancelled",
                failed_id="wifi.connect.start_cancelled_archive_failed",
                resolution="aborted", device=device,
            )
        try:
            self._note_authority_check()
            final, approved, epoch, _ = self.auth.allows_open_locked(
                lock, serial, req.target_ssid, self.clock.now(),
                expected_revocation_epoch=expected_epoch,
                expected_generation=expected_generation,
            )
            lock.assert_owned(key)
        except (LockOwnershipLost, LockInfrastructureError):
            outcome = self._out(req, Reason.INTERNAL_ERROR, catalog_id="wifi.connect.start_ownership_lost", device=device, pending_intent_id=pid)
            return outcome
        except StateSecurityError:
            outcome = self._out(req, Reason.INTERNAL_ERROR, catalog_id="wifi.connect.final_internal", device=device, pending_intent_id=pid)
            outcome.observations["state_commit_failed"] = True
            return outcome
        if final.status is AuthStatus.EXPIRED or epoch != expected_epoch:
            return self._archive_and_outcome(
                req, lock, intent, reason=Reason.AUTHORIZATION_EXPIRED_BEFORE_WRITE,
                catalog_id="wifi.connect.start_revoked",
                failed_id="wifi.connect.start_revoked_archive_failed",
                resolution="aborted", device=device,
            )
        if final.status is not AuthStatus.OK or not approved:
            outcome = self._archive_and_outcome(
                req, lock, intent, reason=Reason.DEVICE_UNAUTHORIZED,
                catalog_id="wifi.connect.start_missing",
                failed_id="wifi.connect.start_missing",
                resolution="aborted", device=device,
            )
            return outcome
        if self.cancel.is_cancelled():
            return self._archive_and_outcome(
                req, lock, intent, reason=Reason.USER_CANCELLED,
                catalog_id="wifi.connect.start_cancelled",
                failed_id="wifi.connect.start_cancelled_archive_failed",
                resolution="aborted", device=device,
            )
        try:
            self.intents.admit_popen(intent, self.clock.now(), lock=lock)
        except (StateSecurityError, LockInfrastructureError):
            outcome = self._out(
                req, Reason.INTERNAL_ERROR, catalog_id="wifi.connect.start_ownership_lost",
                device=device, pending_intent_id=pid,
            )
            outcome.observations["state_commit_failed"] = True
            return outcome
        self._diagnostics["write_start_calls"] += 1
        self._diagnostics["transport_calls"] += 1
        self._dispatch_attempted = True
        admitted = {"value": False}

        def dispatched_durably_confirmed() -> bool:
            # A callback return value alone is not proof. Re-read the durable
            # intent before allowing the suspended child to run.
            try:
                durable = self.intents.pending(key)
            except BaseException:
                return False
            return (
                durable is not None
                and durable.get("intent_id") == intent["intent_id"]
                and durable.get("phase") == "dispatched"
                and durable.get("write_dispatched") is True
                and durable.get("original_device") == intent["original_device"]
            )

        def confirm_resume_admission() -> None:
            # The admission record authorizes opening the OS gate. It stays
            # armed and is not evidence that the child has actually resumed.
            if not self.intents.resume_admission_confirmed(intent):
                raise StateSecurityError("resume admission was not confirmed")

        def commit_after_resume() -> None:
            if admitted["value"]:
                return

            # This callback runs only after the OS gate actually opened. The
            # journal separates that execution evidence from the public
            # pending transition, which is still committed below.
            try:
                self.intents.record_resume_success(intent, self.clock.now(), lock=lock)
            except BaseException:
                self._dispatch_commit_failed = True

            def recover_and_confirm() -> None:
                self._dispatch_commit_failed = True
                try:
                    self.intents.recover_dispatched(intent, self.clock.now(), lock=lock)
                except BaseException:
                    # The sidecar can become durable immediately before a
                    # secondary fault; a fresh read settles that ambiguity.
                    if not dispatched_durably_confirmed():
                        raise
                else:
                    if not dispatched_durably_confirmed():
                        raise StateSecurityError("dispatch persistence was not confirmed")
                admitted["value"] = True

            try:
                self.intents.mark_dispatched(intent, self.clock.now(), lock=lock)
            except BaseException:
                # A fault can surface after the atomic replace. Trust only the
                # durable record, never the exception or the method return.
                if self.intents.public_dispatched_confirmed(intent):
                    admitted["value"] = True
                    return
                self._dispatch_commit_failed = True
                recover_and_confirm()
            else:
                if dispatched_durably_confirmed():
                    if self.intents.public_dispatch_is_sidecar_only(intent):
                        self._dispatch_commit_failed = True
                    admitted["value"] = True
                    return
                recover_and_confirm()
        setter = getattr(self.transport, "set_popen_admission", None)
        commit_setter = getattr(self.transport, "set_popen_resume_commit", None)
        try:
            if callable(setter):
                setter(confirm_resume_admission)
            if callable(commit_setter):
                commit_setter(commit_after_resume)
            result = self.transport.run_device(serial, mutation_args, timeout_seconds=_WRITE_TIMEOUT, cancel=self.cancel)
        except BaseException:
            # Only durable evidence of actual resume/dispatch can turn a
            # propagated exception into a post-dispatch result. Pre-resume
            # exceptions must not promote armed state or claim write=true.
            if dispatched_durably_confirmed():
                return self._out(
                    req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_internal",
                    device=device, pending_intent_id=pid,
                    observations={"pending_intent_count": 1},
                )
            return self._out(
                req, Reason.WRITE_NOT_DISPATCHED,
                catalog_id="wifi.connect.launch_not_started_archive_failed",
                device=device, pending_intent_id=pid,
                observations={"pending_intent_count": 1, "state_commit_failed": True},
            )
        finally:
            if callable(setter):
                try:
                    setter(None)
                except BaseException:
                    pass
            if callable(commit_setter):
                try:
                    commit_setter(None)
                except BaseException:
                    pass
        if not (result.initiated or admitted["value"]):
            if result.admission_failed or result.resume_failed:
                return self._out(
                    req, Reason.WRITE_NOT_DISPATCHED,
                    catalog_id="wifi.connect.launch_not_started_archive_failed",
                    device=device, pending_intent_id=pid,
                    observations={"pending_intent_count": 1, "state_commit_failed": True},
                )
            outcome = self._archive_and_outcome(
                req, lock, intent,
                reason=Reason.USER_CANCELLED if result.status is ResultStatus.CANCELLED else Reason.WRITE_NOT_DISPATCHED,
                catalog_id="wifi.connect.launch_cancelled_pre_popen" if result.status is ResultStatus.CANCELLED else "wifi.connect.launch_not_started",
                failed_id="wifi.connect.launch_cancelled_abort_failed" if result.status is ResultStatus.CANCELLED else "wifi.connect.launch_not_started_archive_failed",
                resolution="aborted", device=device,
            )
            return outcome
        # Popen success is now an irreversible invocation fact.
        if not admitted["value"]:
            try:
                lock.assert_owned(key)
                self.intents.mark_dispatched(intent, self.clock.now(), lock=lock)
                admitted["value"] = True
            except Exception:
                try:
                    self.intents.recover_dispatched(intent, self.clock.now(), lock=lock)
                except Exception:
                    pass
                outcome = self._out(
                    req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.fact_commit_failed",
                    device=device, pending_intent_id=pid,
                    observations={"pending_intent_count": 1},
                )
                outcome.observations["state_commit_failed"] = True
                return outcome
        # Once Popen succeeded, an unreadable epoch cannot be treated as zero
        # or as evidence about the write. Keep the irreversible dispatch fact
        # and stop at OUTCOME_UNKNOWN.
        try:
            self._note_authority_check()
            post_snapshot = self.auth.snapshot_locked(
                lock, serial, "wifi_open_apply", self.clock.now()
            )
            lock.assert_owned(key)
            post_epoch = post_snapshot.revocation_epoch
            post_generation = post_snapshot.authority_generation
            if post_epoch is None or post_generation is None:
                raise StateSecurityError("post-dispatch authority missing")
            if post_epoch < expected_epoch:
                raise StateSecurityError("post-dispatch epoch regressed")
            if post_epoch == expected_epoch and post_generation != expected_generation:
                raise StateSecurityError("post-dispatch epoch/generation mismatch")
            if post_epoch > expected_epoch and post_generation <= expected_generation:
                raise StateSecurityError("post-dispatch epoch without generation")
        except (StateSecurityError, LockInfrastructureError):
            outcome = self._out(
                req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_internal",
                device=device, pending_intent_id=pid,
                observations={"pending_intent_count": 1},
            )
            outcome.observations["state_commit_failed"] = True
            return outcome
        if result.status is ResultStatus.CANCELLED:
            return self._out(req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_cancel", device=device, pending_intent_id=pid, observations={"pending_intent_count": 1})
        if result.status is ResultStatus.TIMEOUT:
            return self._out(req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_timeout", device=device, pending_intent_id=pid, observations={"pending_intent_count": 1})
        if result.status is ResultStatus.OUTPUT_LIMIT:
            return self._out(req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_output_limit", device=device, pending_intent_id=pid, observations={"pending_intent_count": 1})
        if result.status is not ResultStatus.EXITED:
            return self._out(req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_internal", device=device, pending_intent_id=pid, observations={"pending_intent_count": 1})
        # Text markers, rc, and stderr are not terminal truth after Popen. Only
        # fresh complete same-invocation target observations may decide.
        try:
            after = self._wifi_samples(serial, req.target_ssid)
        except ReadFailure as failure:
            catalog_id = {
                Reason.READ_TIMEOUT: "wifi.connect.post_obs_timeout",
                Reason.USER_CANCELLED: "wifi.connect.post_cancel",
            }.get(failure.reason, "wifi.connect.post_obs_unavailable")
            return self._out(
                req, Reason.OUTCOME_UNKNOWN, catalog_id=catalog_id,
                device=device, pending_intent_id=pid,
                observations={"pending_intent_count": 1},
            )
        except Exception:
            return self._out(
                req, Reason.OUTCOME_UNKNOWN, catalog_id="wifi.connect.post_internal",
                device=device, pending_intent_id=pid,
                observations={"pending_intent_count": 1},
            )
        obs = {
            "wifi_enabled": after.last.wifi_enabled,
            "associated_target": after.last.associated_target,
            "has_usable_ip": after.last.has_usable_ip,
            "other_network_associated": after.last.other_network_associated,
            "stable_samples": len(after.samples),
            "pending_intent_count": 1,
        }
        # A same-invocation POSITIVE may pass even when an earlier unauthenticated
        # text marker looked adverse. Conversely any trusted terminal negative is
        # a mismatch unless an authenticated command-bound refusal is available.
        if after.stable_target:
            obs["pending_intent_count"] = 0
            try:
                self.intents.record_terminal(
                    intent, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observed_transition=True, now=self.clock.now(), lock=lock,
                )
            except Exception:
                outcome = self._out(
                    req, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED,
                    catalog_id="wifi.connect.post_positive_fact_commit_failed",
                    device=device, pending_intent_id=pid, observations=obs,
                )
                outcome.observations["state_commit_failed"] = True
                return outcome
            try:
                self.intents.archive(intent, "verified", lock=lock)
            except Exception:
                outcome = self._out(
                    req, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED,
                    catalog_id="wifi.connect.post_positive_archive_failed",
                    device=device, pending_intent_id=pid, observations=obs,
                )
                outcome.observations["state_commit_failed"] = True
                return outcome
            return self._out(
                req, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED,
                catalog_id="wifi.connect.post_positive", device=device,
                pending_intent_id=pid, observations=obs,
            )
        try:
            self.intents.record_terminal(
                intent, verified=False, verified_scope="ASSOCIATION_AND_USABLE_IP",
                observed_transition=False, now=self.clock.now(), lock=lock,
            )
        except Exception:
            outcome = self._out(
                req, Reason.VERIFICATION_MISMATCH,
                catalog_id="wifi.connect.post_negative_fact_commit_failed",
                device=device, pending_intent_id=pid, observations=obs,
            )
            outcome.observations["state_commit_failed"] = True
            return outcome
        try:
            self.intents.archive(intent, "mismatch", lock=lock)
        except Exception:
            outcome = self._out(
                req, Reason.VERIFICATION_MISMATCH,
                catalog_id="wifi.connect.post_mismatch_archive_failed",
                device=device, pending_intent_id=pid, observations=obs,
            )
            outcome.observations["state_commit_failed"] = True
            return outcome
        return self._out(
            req, Reason.VERIFICATION_MISMATCH,
            catalog_id="wifi.connect.post_mismatch", device=device,
            pending_intent_id=pid, observations=obs,
        )

    def _op_wifi_manual(self, req: Request) -> Outcome:
        assert req.serial is not None and req.security in ("wpa2", "wpa3")
        report = req.human_report or "waiting"
        if report == "cancelled":
            return self._out(req, Reason.HUMAN_REPORT_CANCELLED, catalog_id="wifi.manual.report_cancelled", device=self._base_device(req.serial))
        if report == "abnormal":
            return self._out(req, Reason.STATE_CONFLICT, catalog_id="wifi.manual.report_abnormal", device=self._base_device(req.serial))
        if report == "waiting":
            return self._out(req, Reason.WIFI_HUMAN_INPUT_REQUIRED, catalog_id="wifi.manual.report_waiting", device=self._base_device(req.serial), manual_action=self._manual("wifi.manual"))
        assert req.target_ssid is not None
        self._trust()
        with self.locks.acquire(req.serial, req.lock_wait_ms) as lock:
            snapshot = self._require_authority(lock, req.serial, "wifi_protected_verify")
            record = snapshot.decision.record
            assert record is not None
            identity = self._preflight_identity(req, req.serial, record)
            final_device = self._device(req.serial, record, identity, True)
            stability = self._wifi_samples(req.serial, req.target_ssid)
            obs = {
                "wifi_enabled": stability.last.wifi_enabled,
                "associated_target": stability.last.associated_target,
                "has_usable_ip": stability.last.has_usable_ip,
                "stable_samples": len(stability.samples),
            }
            if stability.stable_target:
                return self._out(req, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED, catalog_id="wifi.manual.positive", device=final_device, observations=obs)
            if stability.saw_disabled:
                return self._out(req, Reason.WIFI_DISABLED, catalog_id="wifi.manual.disabled", device=final_device, observations=obs)
            if stability.saw_other or stability.saw_target_without_ip:
                return self._out(req, Reason.STATE_CONFLICT, catalog_id="wifi.manual.conflict", device=final_device, observations=obs)
            return self._out(req, Reason.VERIFICATION_MISMATCH, catalog_id="wifi.manual.mismatch", device=final_device, observations=obs)

    def _op_wifi_recover(self, req: Request) -> Outcome:
        assert req.serial is not None and req.target_ssid is not None
        key = canonical_device_key(req.serial)
        self._trust()
        with self.locks.acquire(req.serial, req.lock_wait_ms) as lock:
            snapshot = self._require_authority(lock, req.serial, "wifi_recover")
            record = snapshot.decision.record
            assert record is not None
            pending = self.intents.pending(key)
            if pending is None:
                return self._out(req, Reason.NO_PENDING_INTENT, catalog_id="wifi.recover.no_pending", device=self._device(req.serial, record), observations={"pending_intent_count": 0})
            self._validate_pending_origin(pending)
            device = self._device(req.serial, record)
            if pending.get("verified") is True:
                try:
                    self.intents.archive(pending, "verified", lock=lock)
                except Exception:
                    outcome = self._out(req, Reason.INTERNAL_ERROR, catalog_id="wifi.recover.internal", device=device, pending_intent_id=pending["intent_id"])
                    outcome.observations["state_commit_failed"] = True
                    return outcome
                return self._out(
                    req, Reason.INTENT_VERIFIED_SATISFIED,
                    catalog_id="wifi.recover.pending_preverified",
                    device=device, pending_intent_id=pending["intent_id"],
                    observations={"pending_intent_count": 0, "stable_samples": 0},
                )
            try:
                self._preflight_identity(req, req.serial, record)
            except ReadFailure as failure:
                failure.catalog_id = {
                    Reason.TRANSPORT_DISCONNECTED: "wifi.recover.pending_transport",
                    Reason.PERMISSION_DENIED: "wifi.recover.pending_permission",
                    Reason.READ_TIMEOUT: "wifi.recover.pending_timeout",
                    Reason.OBSERVATION_UNAVAILABLE: "wifi.recover.pending_unavailable",
                    Reason.USER_CANCELLED: "wifi.recover.pending_cancelled",
                    Reason.UNSUPPORTED_OS: "wifi.recover.pending_unsupported",
                    Reason.UNVERIFIED_COMBO: "wifi.recover.pending_uncertified",
                    Reason.IDENTITY_MISMATCH: "wifi.recover.pending_identity",
                }.get(failure.reason)
                failure.pending_intent_id = pending["intent_id"]
                failure.observations = {"pending_intent_count": 1}
                raise
            return self._out(
                req, Reason.PENDING_INTENT,
                catalog_id="wifi.recover.pending_cannot_confirm",
                device=device, pending_intent_id=pending["intent_id"],
                observations={"pending_intent_count": 1},
            )

    def _op_google_guide(self, req: Request) -> Outcome:
        assert req.serial is not None
        self._trust()
        with self.locks.acquire(req.serial, req.lock_wait_ms) as lock:
            snapshot = self._require_authority(lock, req.serial, "google_guide")
            record = snapshot.decision.record
            assert record is not None
            identity = self._preflight_identity(req, req.serial, record)
            final_device = self._device(req.serial, record, identity, True)
            packages, all_present = self._packages(req.serial)
            pkg_obs = {
                "gms_present": packages["gms"]["present"],
                "gsf_present": packages["gsf"]["present"],
                "vending_present": packages["vending"]["present"],
            }
            if not all_present:
                return self._out(req, Reason.GMS_UNAVAILABLE, catalog_id="google.guide.gms_absent", device=final_device, observations=pkg_obs)
            network = self._wifi_samples(req.serial, "", count=1)
            snapshot_network = network.last
            if not snapshot_network.wifi_enabled or not snapshot_network.has_usable_ip:
                return self._out(req, Reason.NETWORK_UNAVAILABLE, catalog_id="google.guide.network_absent", device=final_device, observations=pkg_obs)
            return self._out(req, Reason.GOOGLE_HUMAN_GUIDANCE_REQUIRED, catalog_id="google.guide.manual", device=final_device, manual_action=self._manual("google.guide"), observations=pkg_obs)

    def _op_google_verify(self, req: Request) -> Outcome:
        assert req.serial is not None and req.human_report is not None
        device_base = self._base_device(req.serial)
        report = req.human_report
        if report == "waiting":
            return self._out(req, Reason.GOOGLE_HUMAN_REPORT_WAITING, catalog_id="google.verify.report_waiting", device=device_base, manual_action=self._manual("google.verify"))
        if report == "cancelled":
            return self._out(req, Reason.HUMAN_REPORT_CANCELLED, catalog_id="google.verify.report_cancelled", device=device_base)
        if report == "risk_control":
            return self._out(req, Reason.GOOGLE_RISK_CONTROL, catalog_id="google.verify.report_risk", device=device_base)
        if report == "wrong_account":
            return self._out(req, Reason.WRONG_ACCOUNT, catalog_id="google.verify.report_wrong", device=device_base)
        self._trust()
        with self.locks.acquire(req.serial, req.lock_wait_ms) as lock:
            snapshot = self._require_authority(lock, req.serial, "google_verify")
            record = snapshot.decision.record
            assert record is not None
            identity = self._preflight_identity(req, req.serial, record)
            final_device = self._device(req.serial, record, identity, True)
            packages, all_present = self._packages(req.serial)
            if not all_present:
                return self._out(req, Reason.GMS_UNAVAILABLE, catalog_id="google.verify.gms_absent", device=final_device, data={"packages": packages})
            observation: AccountObservation = self._parsed(req.serial, ("shell", "dumpsys", "account", "--checkin"), parse_google_account_checkin)
            if not observation.observable:
                raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE, "google.verify.unavailable")
            obs = {"google_type_count": observation.google_type_count}
            if observation.google_type_count > 0:
                return self._out(req, Reason.GOOGLE_ACCOUNT_OBSERVED, catalog_id="google.verify.account_positive", device=final_device, observations=obs, data={"packages": packages})
            return self._out(req, Reason.ACCOUNT_NOT_OBSERVED, catalog_id="google.verify.account_negative", device=final_device, observations=obs, data={"packages": packages})

    def _op_auth_register(self, req: Request) -> Outcome:
        assert req.serial is not None and req.alias is not None and req.ttl_minutes is not None and req.purpose is not None
        devices = self._host_inventory()
        match = next((item for item in devices if item.raw_serial == req.serial and item.usb_eligible), None)
        if match is None:
            raise ReadFailure(Reason.TRANSPORT_DISCONNECTED, "auth.register.transport")
        if match.model is None or match.product is None or match.device is None:
            raise ReadFailure(Reason.OBSERVATION_UNAVAILABLE, "auth.register.unavailable")
        try:
            with self.locks.acquire(req.serial) as lock:
                safe_record = self.auth.register_locked(
                    lock, serial=req.serial, alias=req.alias, ttl_minutes=req.ttl_minutes,
                    purpose=req.purpose, actions=list(req.actions),
                    observed_inventory={"model": match.model, "product": match.product, "device": match.device},
                    now=self.clock.now(),
                )
        except LockInfrastructureError:
            raise
        except StateSecurityError:
            outcome = self._out(req, Reason.INTERNAL_ERROR, catalog_id="auth.register.internal", device=self._base_device(req.serial))
            outcome.observations["state_commit_failed"] = True
            return outcome
        return self._out(
            req, Reason.AUTHORIZATION_REGISTERED, catalog_id="auth.register.registered",
            device=self._device(req.serial, safe_record), verified=True,
            data={"authorizations": [safe_record]},
            observations={"pending_intent_count": None},
        )

    def _op_auth_list(self, req: Request) -> Outcome:
        try:
            items = self.auth.list_safe()
        except StateSecurityError:
            outcome = self._out(req, Reason.INTERNAL_ERROR, catalog_id="auth.list.internal", device=None)
            outcome.observations["state_commit_failed"] = True
            return outcome
        return self._out(req, Reason.AUTHORIZATION_LISTED, catalog_id="auth.list.listed", device=None, data={"authorizations": items})

    def _op_auth_revoke(self, req: Request) -> Outcome:
        assert req.serial is not None
        try:
            with self.locks.acquire(req.serial) as lock:
                record = self.auth.revoke_locked(lock, req.serial, self.clock.now())
                if record is not None:
                    self.intents.sync_locator_epoch(canonical_device_key(req.serial), record["revocation_epoch"], lock=lock)
        except LockInfrastructureError:
            raise
        except StateSecurityError:
            outcome = self._out(req, Reason.INTERNAL_ERROR, catalog_id="auth.revoke.internal", device=self._base_device(req.serial))
            outcome.observations["state_commit_failed"] = True
            return outcome
        if record is None:
            return self._out(req, Reason.DEVICE_UNAUTHORIZED, catalog_id="auth.revoke.unauthorized", device=self._base_device(req.serial))
        safe = self.auth.sanitize(record)
        return self._out(req, Reason.AUTHORIZATION_REVOKED, catalog_id="auth.revoke.revoked", device=self._device(req.serial, record), data={"authorizations": [safe]})

    def _op_auth_approve_open(self, req: Request) -> Outcome:
        assert req.serial is not None and req.target_ssid is not None and req.approval_ref is not None
        try:
            with self.locks.acquire(req.serial) as lock:
                snapshot = self._snapshot(lock, req.serial, "wifi_open_apply")
                if snapshot.decision.status is AuthStatus.EXPIRED:
                    return self._out(req, Reason.AUTHORIZATION_EXPIRED, catalog_id="auth.approve_open.expired", device=self._base_device(req.serial))
                if snapshot.decision.status is not AuthStatus.OK or snapshot.decision.record is None:
                    return self._out(req, Reason.DEVICE_UNAUTHORIZED, catalog_id="auth.approve_open.unauthorized", device=self._base_device(req.serial))
                safe = self.auth.approve_open_locked(lock, req.serial, req.target_ssid, req.approval_ref, self.clock.now())
                record = snapshot.decision.record
                if safe is None:
                    return self._out(req, Reason.DEVICE_UNAUTHORIZED, catalog_id="auth.approve_open.unauthorized", device=self._device(req.serial, record))
        except LockInfrastructureError:
            raise
        except StateSecurityError:
            outcome = self._out(
                req, Reason.INTERNAL_ERROR, catalog_id="auth.approve_open.internal",
                device=None,
            )
            outcome.observations["state_commit_failed"] = True
            return outcome
        return self._out(req, Reason.OPEN_NETWORK_APPROVED, catalog_id="auth.approve_open.approved", device=self._device(req.serial, record), data={"authorizations": [safe]})

    def _op_intent_list(self, req: Request) -> Outcome:
        try:
            items = self.intents.list_safe()
            for pending in items:
                self._validate_pending_origin(pending)
            self.intents.validate_stored_origins(self.auth.raw_lookup_key)
        except StateSecurityError:
            outcome = self._out(req, Reason.INTERNAL_ERROR, catalog_id="intent.list.internal", device=None)
            outcome.observations["state_commit_failed"] = True
            return outcome
        return self._out(req, Reason.INTENT_LISTED, catalog_id="intent.list.listed", device=None, data={"intents": items})

    def _op_intent_dispose(self, req: Request) -> Outcome:
        assert req.intent_id is not None and req.confirm_local_disposition
        try:
            locator = self.intents._read_locator(req.intent_id)
            if req.serial is not None:
                key = canonical_device_key(req.serial)
            elif locator is not None:
                key = locator["canonical_device_key_internal"]
            else:
                # Legacy locator/bootstrap disposition is a separate protected entry.
                return self._out(req, Reason.NO_PENDING_INTENT, catalog_id="intent.dispose.no_matching_pending", device=None, device_ref=req.device_ref, observations={"pending_intent_count": 0, "local_disposition_confirmed": True})
            with self.locks.acquire_key(key, 0) as lock:
                locator = self.intents._read_locator(req.intent_id)
                if locator is None or locator["canonical_device_key_internal"] != key:
                    return self._out(req, Reason.NO_PENDING_INTENT, catalog_id="intent.dispose.no_matching_pending", device=None, device_ref=req.device_ref, observations={"pending_intent_count": 0, "local_disposition_confirmed": True})
                if req.device_ref is not None and locator["device_ref"] != req.device_ref:
                    return self._out(req, Reason.NO_PENDING_INTENT, catalog_id="intent.dispose.no_matching_pending", device=None, device_ref=req.device_ref, observations={"pending_intent_count": 0, "local_disposition_confirmed": True})
                authority = self._dispose_authority_snapshot(key, locator)
                pending = self.intents.pending(key)
                if pending is None or pending["intent_id"] != req.intent_id:
                    return self._out(req, Reason.NO_PENDING_INTENT, catalog_id="intent.dispose.no_matching_pending", device=None, device_ref=locator["device_ref"], observations={"pending_intent_count": 0, "local_disposition_confirmed": True})
                if pending["device_ref"] != locator["device_ref"] or pending["original_device"].get("device_ref") != pending["device_ref"]:
                    raise StateSecurityError("disposition reference mismatch")
                if authority is not None and (pending["original_device"].get("alias") != authority.get("alias") or pending["original_device"].get("masked_serial") != authority.get("masked_serial")):
                    raise StateSecurityError("disposition authority binding")
                audit = self.intents.dispose(pending, self.clock.now(), lock=lock)
                return self._out(
                    req, Reason.LOCAL_DISPOSITION_RECORDED,
                    catalog_id="intent.dispose.active_confirmed",
                    device=None, device_ref=pending["device_ref"],
                    pending_intent_id=pending["intent_id"],
                    data={"dispositions": [audit]},
                    observations={
                        "pending_intent_count": 0,
                        "local_disposition_confirmed": True,
                        "authorization_check_performed": False,
                    },
                )
        except StateSecurityError:
            outcome = self._out(req, Reason.INTERNAL_ERROR, catalog_id="intent.dispose.commit_internal", device=None, device_ref=req.device_ref, pending_intent_id=req.intent_id)
            outcome.observations.update({"state_commit_failed": True, "local_disposition_confirmed": True})
            return outcome

    def _dispose_authority_snapshot(self, key: str, locator: dict[str, Any]) -> dict[str, Any] | None:
        main = self.state_root.read_json("auth", f"{key}.json")
        anchor = self.state_root.read_json("auth", f"{key}.anchor.json")
        ledger = self.state_root.read_json("locks", f"{key}.authority.json")
        if main is None and anchor is None and ledger is None:
            if locator["epoch_state"] != "UNINITIALIZED_VERIFIED" or locator["epoch_pin"] is not None:
                raise StateSecurityError("disposition epoch missing")
            return None
        if anchor is None or ledger is None:
            raise StateSecurityError("disposition epoch incomplete")
        checked_anchor = AuthorizationStore._validate_anchor(anchor, key)
        checked_ledger = AuthorizationStore._validate_anchor(ledger, key)
        if checked_anchor != checked_ledger or locator["epoch_state"] != "PINNED" or locator["epoch_pin"] != checked_anchor["revocation_high_water"]:
            raise StateSecurityError("disposition epoch mismatch")
        if main is None:
            return None
        authority = self.auth.raw_lookup_key(key)
        if authority is None or authority.get("revocation_epoch") != checked_anchor["revocation_high_water"]:
            raise StateSecurityError("disposition authority mismatch")
        return authority


def build_production_service(clock: Clock | None = None) -> AdbFlowService:
    active_clock = clock or SystemClock()
    return AdbFlowService(
        transport=production_transport(),
        clock=active_clock,
        state_root=SecureStateRoot(default_state_root()),
        certified=CertifiedMatrix.production(),
        cancel=CancelToken(),
    )
