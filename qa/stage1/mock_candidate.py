"""QA-owned reference model and deliberately defective mock candidates.

This is not AdbFlow product code and its PASS labels are fixture self-proof only.
All target I/O goes to FakeAdbTransport or the explicit QA fake-adb seam.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
import uuid

from .artifacts import SurfaceRecorder
from .contract import (
    STATE_EXIT, ContractSnapshot, OUTCOME_UNKNOWN_REASON, UNVERIFIED_COMBO_REASON
)
from .fixtures import (
    ControlledCancellation, EventJournal, FakeAdbTransport, RestrictedInput,
    VirtualClock, overwrite_buffer
)
from .intents import IntentStore, UnresolvedWriteIntent
from .locks import DeviceLockManager, DeviceLocked, LockLease


_SERIAL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_STATUS_KEY = re.compile(rb"(wifi_enabled|associated_target|connected_other|has_usable_ip|probe_reachable|saved_network_present)=(true|false)")


@dataclass(frozen=True)
class RouteAttestation:
    """Facts a future test composition root must attest; never inferred from PATH."""

    fixed_trusted_path: bool
    version_matches_pin: bool
    hash_matches_pin: bool
    selection_source: str
    fake_only_via_public_test_seam: bool


@dataclass
class Observation:
    payload: dict[str, Any]
    exit_code: int
    stdout: bytes
    recorder: SurfaceRecorder
    calls: list[Any]
    before: dict[str, Any]
    after: dict[str, Any]
    journal: list[tuple[int, str, str]]
    pending_intents: list[Any]
    history: list[Any]
    route: RouteAttestation
    clock_elapsed: float
    lock_attempts: list[float] = field(default_factory=list)
    restricted_read_counts: dict[str, int] = field(default_factory=dict)
    extra_meta: dict[str, Any] = field(default_factory=dict)


class ReferenceCandidate:
    """Contract-faithful QA reference, used only to prove oracle sensitivity."""

    def __init__(
        self,
        *,
        contract: ContractSnapshot,
        world: Any,
        clock: VirtualClock,
        journal: EventJournal,
        transport: FakeAdbTransport,
        recorder: SurfaceRecorder,
        manager: DeviceLockManager,
        intents: IntentStore,
        authorizations: Mapping[str, Mapping[str, Any]],
        certified_combos: set[tuple[int, str, str, str]],
        route: RouteAttestation,
    ) -> None:
        self.contract = contract
        self.world = world
        self.clock = clock
        self.journal = journal
        self.transport = transport
        self.recorder = recorder
        self.manager = manager
        self.intents = intents
        self.authorizations = dict(authorizations)
        self.certified_combos = certified_combos
        self.route = route
        self.lock_attempts: list[float] = []
        self.restricted_counts: dict[str, int] = {}
        self.extra_meta: dict[str, Any] = {}

    # ---------- common helpers ----------

    def _device(self, serial: str, *, identity_verified: bool = False) -> dict[str, Any]:
        auth = self.authorizations.get(serial, {})
        state = self.world.device(serial)
        return {
            "alias": str(auth.get("alias", "unlisted-device")),
            "masked_serial": "[REDACTED_SERIAL]",
            "transport": "usb",
            "model": state.model if state is not None else None,
            "identity_verified": identity_verified,
        }

    def _authorized(self, serial: str, action: str) -> tuple[bool, str]:
        if not isinstance(serial, str) or not _SERIAL.fullmatch(serial):
            return False, "invalid"
        auth = self.authorizations.get(serial)
        if auth is None or not auth.get("not_timeprice", True):
            return False, "DEVICE_UNAUTHORIZED"
        if auth.get("revoked") or auth.get("expires_at", float("inf")) <= self.clock.now():
            return False, "AUTHORIZATION_EXPIRED"
        if action not in auth.get("actions", ()):
            return False, "DEVICE_UNAUTHORIZED"
        return True, "ok"

    def _observed_at(self) -> str:
        return datetime.fromtimestamp(self.clock.now(), tz=timezone.utc).isoformat().replace("+00:00", "Z")

    def _finish(
        self, *, operation: str | None, mode: str | None, state: str, reason: str,
        device: dict[str, Any] | None, write_dispatched: bool,
        observed_transition: bool, verified: bool | None,
        verified_scope: str = "NONE", observations: Mapping[str, Any] | None = None,
        manual_action: Mapping[str, Any] | None = None, next_step: Mapping[str, Any] | None = None,
        data: Mapping[str, Any] | None = None,
    ) -> tuple[dict[str, Any], int, bytes]:
        is_parse = operation is None
        payload: dict[str, Any] = {
            "schema_version": "1.0",
            "request_id": str(uuid.uuid4()),
            "operation": "invalid_request" if is_parse else operation,
            "mode": "invalid_request" if is_parse else mode,
            "device": None if is_parse else device,
            "state": state,
            "ok": state == "PASS",
            "write_dispatched": write_dispatched,
            "observed_transition": observed_transition,
            "verified": verified,
            "verified_scope": verified_scope,
            "reason_code": reason,
            "error": None if state not in {"BLOCKED", "FAIL"} else {
                "code": reason,
                "sanitized_message": self.contract.reasons[reason]["message"],
            },
            "manual_action": dict(manual_action) if manual_action is not None else None,
            "next": dict(next_step) if next_step is not None else None,
            "observations": dict(observations or {}),
            "data": dict(data or {}),
            "observed_at": self._observed_at(),
        }
        stdout = (json.dumps(payload, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")
        self.recorder.record_stdout(stdout)
        self.recorder.record_json(payload)
        self.recorder.record_log(f"{payload['operation']}:{state}:{reason}")
        return payload, STATE_EXIT[state], stdout

    def _snapshot(self, serial: str | None, *, before: bool = False) -> dict[str, Any]:
        if serial is None or self.world.device(serial) is None:
            return {}
        return self.world.snapshot(serial)

    def _observe(
        self, serial: str | None, run: tuple[dict[str, Any], int, bytes], before: dict[str, Any]
    ) -> Observation:
        after = self._snapshot(serial)
        return Observation(
            payload=run[0], exit_code=run[1], stdout=run[2], recorder=self.recorder,
            calls=list(self.transport.calls), before=before, after=after,
            journal=self.journal.entries(), pending_intents=self.intents.pending_records(),
            history=self.intents.history_records(), route=self.route,
            clock_elapsed=self.clock.now(), lock_attempts=list(self.lock_attempts),
            restricted_read_counts=dict(self.restricted_counts), extra_meta=dict(self.extra_meta),
        )

    def parse_rejection(self) -> Observation:
        before = self.world.snapshots()
        run = self._finish(
            operation=None, mode=None, state="NOT_RUN", reason="INVALID_REQUEST", device=None,
            write_dispatched=False, observed_transition=False, verified=False,
            verified_scope="NONE", observations={}, manual_action=None, next_step=None, data={},
        )
        obs = self._observe(None, run, before)
        return obs

    def _record_cli(self, *tokens: str) -> None:
        self.recorder.record_cli_argv(("adbflow", *tokens))

    def _exec(
        self,
        serial: str | None,
        args: Sequence[str],
        *,
        restricted: bytes | bytearray = b"",
        open_connect_ssid: bytes | bytearray | None = None,
    ) -> Any:
        # The test composition seam is explicit, with an empty child env. No
        # ordinary environment/cwd/PATH value selects an executable.
        if open_connect_ssid is not None:
            # Sole approved plaintext-SSID subprocess surface: this invocation's
            # bottom-level adb argv/remote cmd wifi target for open connect.
            ssid_text = bytes(open_connect_ssid).decode("utf-8", errors="strict")
            self.recorder.record_child(
                (
                    "<qa-public-fake-adb>", "-s", str(serial), "shell", "cmd",
                    "wifi", "connect-network", ssid_text, "open",
                ),
                {},
                kind="open_connect_adb_target",
            )
        else:
            self.recorder.record_child(
                ("<qa-public-test-seam>", *map(str, args)),
                {},
                kind="adb_read_only_argv",
            )
        return self.transport.execute(serial, args, stdin=bytes(restricted), env={})

    @staticmethod
    def _parse_status(raw: bytes) -> dict[str, bool]:
        found = {key.decode(): value == b"true" for key, value in _STATUS_KEY.findall(raw)}
        return {
            "wifi_enabled": found.get("wifi_enabled", False),
            "associated_target": found.get("associated_target", False),
            "connected_other": found.get("connected_other", False),
            "has_usable_ip": found.get("has_usable_ip", False),
            "probe_reachable": found.get("probe_reachable", False),
            "saved_network_present": found.get("saved_network_present", False),
        }

    def _read_status(self, serial: str, restricted: bytes | bytearray) -> tuple[dict[str, bool] | None, str | None]:
        result = None
        for _ in range(2):
            result = self._exec(serial, ["-s", serial, "shell", "cmd", "wifi", "status-from-stdin"], restricted=restricted)
            if result.classification == "ok" and result.returncode == 0:
                return self._parse_status(result.stdout), None
            if result.classification == "timeout":
                last = "READ_TIMEOUT"
                continue
            if result.classification == "verify_unavailable":
                last = "VERIFY_UNAVAILABLE"
                continue
            if result.classification == "malformed":
                return None, "INTERNAL_ERROR"
            return None, self._transport_failure(result)
        return None, last if result is not None else "VERIFY_UNAVAILABLE"

    @staticmethod
    def _transport_failure(result: Any) -> str:
        return {
            "device_unauthorized": "DEVICE_UNAUTHORIZED",
            "device_offline": "TRANSPORT_DISCONNECTED",
            "transport_disconnected": "TRANSPORT_DISCONNECTED",
            "device_not_found": "TRANSPORT_DISCONNECTED",
            "host_permission_denied": "PERMISSION_DENIED",
            "permission_denied": "PERMISSION_DENIED",
            "timeout": "READ_TIMEOUT",
            "verify_unavailable": "VERIFY_UNAVAILABLE",
            "gms_unavailable": "GMS_UNAVAILABLE",
            "malformed": "INTERNAL_ERROR",
        }.get(result.classification, "INTERNAL_ERROR")

    def _blocked(
        self, operation: str, mode: str, serial: str, reason: str, *,
        write_dispatched: bool = False, verified: bool | None = False,
        observations: Mapping[str, Any] | None = None,
    ) -> tuple[dict[str, Any], int, bytes]:
        state = self.contract.reasons[reason]["state"]
        host_or_local = {
            "inventory", "auth.register", "auth.list", "auth.revoke",
            "auth.approve-open", "intent.list", "intent.dispose",
        }
        return self._finish(
            operation=operation, mode=mode, state=state, reason=reason,
            device=None if operation in host_or_local else self._device(serial),
            write_dispatched=write_dispatched,
            observed_transition=False, verified=verified,
            verified_scope="NONE", observations=observations,
        )

    # ---------- core workflows ----------

    def wifi_connect_open(
        self, serial: str, restricted: RestrictedInput | None, *, mode: str = "apply",
        canceled: bool = False, cancel_after_dispatch: bool = False,
        expire_before_write: bool = False,
    ) -> Observation:
        before = self._snapshot(serial)
        operation = "wifi.connect"
        self._record_cli(
            "wifi", "connect", "--serial", serial, "--security", "open",
            "--mode", mode, *(["--ssid-stdin"] if mode == "apply" else []),
        )
        if mode == "dry_run":
            # Zero stdin reads, ADB, locks, local state, or intent writes.
            run = self._finish(
                operation=operation, mode=mode, state="NOT_RUN", reason="PLAN_ONLY",
                device=self._device(serial), write_dispatched=False,
                observed_transition=False, verified=False, verified_scope="PLAN_ONLY",
                observations={},
            )
            return self._observe(serial, run, before)
        if mode != "apply" or restricted is None:
            return self._observe(serial, self._finish(
                operation=None, mode=None, state="NOT_RUN", reason="INVALID_REQUEST",
                device=None, write_dispatched=False, observed_transition=False,
                verified=False,
            ), before)

        ok, auth_reason = self._authorized(serial, "wifi_open_apply")
        if not ok:
            return self._observe(serial, self._blocked(operation, mode, serial, auth_reason), before)
        state_now = self.world.device(serial)
        if state_now is None:
            return self._observe(serial, self._blocked(operation, mode, serial, "TRANSPORT_DISCONNECTED"), before)

        try:
            lease = self.manager.acquire(serial, clock=self.clock, attempts=self.lock_attempts)
        except DeviceLocked:
            return self._observe(serial, self._blocked(operation, mode, serial, "DEVICE_LOCKED"), before)

        restricted_bytes: bytearray | None = None
        try:
            pending = self.intents.unresolved(serial)
            if pending is not None:
                restricted_bytes = restricted.read_once()
                self.restricted_counts["ssid"] = restricted.read_count
                status, failure = self._read_status(serial, restricted_bytes)
                if status is not None and status["associated_target"] and status["has_usable_ip"] and status["probe_reachable"]:
                    self.intents.resolve_by_verified_read_only(serial, {
                        "trusted_read_only": True, "target_state_determined": True,
                        "associated_target": status["associated_target"],
                        "has_usable_ip": status["has_usable_ip"],
                        "probe_reachable": status["probe_reachable"],
                    })
                    run = self._finish(
                        operation=operation, mode=mode, state="PASS",
                        reason="INTENT_VERIFIED_SATISFIED", device=self._device(serial, identity_verified=True),
                        write_dispatched=False, observed_transition=False, verified=True,
                        verified_scope="ASSOCIATION_AND_USABLE_IP",
                        observations={"wifi_enabled": bool(status["wifi_enabled"]), "associated_target": True,
                                      "has_usable_ip": True, "stable_samples": 1, "pending_intent_count": 0},
                    )
                    return self._observe(serial, run, before)
                reason = "VERIFY_UNAVAILABLE" if failure in {"READ_TIMEOUT", "VERIFY_UNAVAILABLE", "INTERNAL_ERROR"} else "PENDING_INTENT"
                return self._observe(serial, self._blocked(operation, mode, serial, reason, observations={"pending_intent_count": 1}), before)

            if canceled:
                run = self._finish(
                    operation=operation, mode=mode, state="NOT_RUN", reason="USER_CANCELLED",
                    device=self._device(serial), write_dispatched=False, observed_transition=False,
                    verified=False, verified_scope="NONE",
                )
                return self._observe(serial, run, before)

            restricted_bytes = restricted.read_once()
            self.restricted_counts["ssid"] = restricted.read_count
            # Basic target observations before the write.
            for args in (
                ["-s", serial, "get-state"],
                ["-s", serial, "shell", "getprop", "ro.build.version.sdk"],
                ["-s", serial, "shell", "getprop", "ro.product.manufacturer"],
                ["-s", serial, "shell", "getprop", "ro.product.model"],
                ["-s", serial, "shell", "getprop", "ro.product.product"],
                ["-s", serial, "shell", "id", "-u"],
            ):
                pre = self._exec(serial, args)
                if pre.returncode != 0 or pre.classification != "ok":
                    reason = self._transport_failure(pre)
                    return self._observe(serial, self._blocked(operation, mode, serial, reason), before)
            status, failure = self._read_status(serial, restricted_bytes)
            if status is None:
                return self._observe(serial, self._blocked(operation, mode, serial, failure or "VERIFY_UNAVAILABLE"), before)
            if self.world.device(serial).api_level < 30 or self.world.device(serial).api_level > 36:
                return self._observe(serial, self._blocked(operation, mode, serial, "UNVERIFIED_COMBO"), before)
            observed_combo = (self.world.device(serial).api_level, self.world.device(serial).manufacturer,
                              self.world.device(serial).model, self.world.device(serial).product)
            if observed_combo not in self.certified_combos:
                return self._observe(serial, self._blocked(operation, mode, serial, UNVERIFIED_COMBO_REASON), before)
            if not status["wifi_enabled"]:
                return self._observe(serial, self._blocked(operation, mode, serial, "WIFI_DISABLED"), before)
            if status["connected_other"]:
                return self._observe(serial, self._blocked(operation, mode, serial, "STATE_CONFLICT"), before)
            if status["associated_target"] and status["has_usable_ip"] and status["probe_reachable"]:
                stable, stable_failure = self._read_status(serial, restricted_bytes)
                if stable is None:
                    return self._observe(serial, self._blocked(operation, mode, serial, stable_failure or "VERIFY_UNAVAILABLE"), before)
                if stable["associated_target"] and stable["has_usable_ip"] and stable["probe_reachable"]:
                    run = self._finish(
                        operation=operation, mode=mode, state="PASS", reason="ALREADY_SATISFIED",
                        device=self._device(serial, identity_verified=True), write_dispatched=False,
                        observed_transition=False, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP",
                        observations={"associated_target": True, "has_usable_ip": True,
                                      "stable_samples": 2},
                    )
                    return self._observe(serial, run, before)
            if expire_before_write:
                self.authorizations[serial] = {**self.authorizations[serial], "expires_at": self.clock.now()}
            ok_recheck, recheck_reason = self._authorized(serial, "wifi_open_apply")
            if not ok_recheck:
                reason = "AUTHORIZATION_EXPIRED_BEFORE_WRITE" if recheck_reason == "AUTHORIZATION_EXPIRED" else recheck_reason
                if reason == "AUTHORIZATION_EXPIRED_BEFORE_WRITE":
                    run = self._finish(
                        operation=operation, mode=mode, state="NOT_RUN", reason=reason,
                        device=self._device(serial, identity_verified=True), write_dispatched=False,
                        observed_transition=False, verified=False, verified_scope="NONE",
                    )
                    return self._observe(serial, run, before)
                return self._observe(serial, self._blocked(operation, mode, serial, recheck_reason), before)
            if canceled:
                run = self._finish(
                    operation=operation, mode=mode, state="NOT_RUN", reason="USER_CANCELLED",
                    device=self._device(serial, identity_verified=True), write_dispatched=False,
                    observed_transition=False, verified=False, verified_scope="NONE",
                )
                return self._observe(serial, run, before)

            # Atomic secret-free intent is synchronous before exactly one write.
            self.intents.prepare(serial)
            result = self._exec(
                serial, ["-s", serial, "shell", "cmd", "wifi", "connect-open-from-stdin"],
                restricted=restricted_bytes,
                open_connect_ssid=restricted_bytes,
            )
            if cancel_after_dispatch:
                self.intents.mark_dispatched(serial)
                self.intents.record_uncertain(serial, dispatched=True)
                run = self._blocked(operation, mode, serial, OUTCOME_UNKNOWN_REASON,
                                    write_dispatched=True, verified=None,
                                    observations={"pending_intent_count": 1})
                return self._observe(serial, run, before)
            if result.classification == "write_not_started":
                # Transport proves ADB never received the write.
                self.intents.record_determined(serial, dispatched=False, observed_transition=False,
                                               resolution_kind="aborted-not-dispatched")
                run = self._finish(
                    operation=operation, mode=mode, state="NOT_RUN", reason="WRITE_NOT_DISPATCHED",
                    device=self._device(serial, identity_verified=True), write_dispatched=False,
                    observed_transition=False, verified=False, verified_scope="NONE",
                )
                return self._observe(serial, run, before)
            if result.classification in {"timeout", "transport_disconnected"}:
                self.intents.mark_dispatched(serial)
                self.intents.record_uncertain(serial, dispatched=True)
                run = self._blocked(operation, mode, serial, OUTCOME_UNKNOWN_REASON,
                                    write_dispatched=True, verified=None,
                                    observations={"pending_intent_count": 1})
                return self._observe(serial, run, before)
            if result.classification == "connect_rejected":
                self.intents.mark_dispatched(serial)
                self.intents.record_determined(serial, dispatched=True, observed_transition=False,
                                               resolution_kind="known-connect-rejection")
                run = self._blocked(operation, mode, serial, "CONNECT_REJECTED", write_dispatched=True)
                return self._observe(serial, run, before)
            if result.classification == "permission_denied":
                self.intents.record_determined(serial, dispatched=True, observed_transition=False,
                                               resolution_kind="known-permission-denial")
                run = self._blocked(operation, mode, serial, "PERMISSION_DENIED", write_dispatched=True)
                return self._observe(serial, run, before)
            if result.classification == "malformed" or result.output_limit:
                self.intents.mark_dispatched(serial)
                self.intents.record_uncertain(serial, dispatched=True)
                return self._observe(serial, self._blocked(
                    operation, mode, serial, OUTCOME_UNKNOWN_REASON, write_dispatched=True,
                    verified=None, observations={"pending_intent_count": 1}
                ), before)
            if result.returncode == 0:
                self.intents.mark_dispatched(serial)
                # Same-invocation trusted final observation: two stable samples.
                samples: list[dict[str, bool]] = []
                for _ in range(2):
                    observed, failure = self._read_status(serial, restricted_bytes)
                    if observed is None:
                        self.intents.record_uncertain(serial, dispatched=True)
                        return self._observe(serial, self._blocked(
                            operation, mode, serial, OUTCOME_UNKNOWN_REASON,
                            write_dispatched=True, verified=None,
                            observations={"pending_intent_count": 1}
                        ), before)
                    samples.append(observed)
                satisfied = all(
                    s["associated_target"] and s["has_usable_ip"] and s["probe_reachable"]
                    for s in samples
                )
                if satisfied:
                    self.intents.record_determined(serial, dispatched=True, observed_transition=True,
                                                   resolution_kind="verified-satisfied")
                    run = self._finish(
                        operation=operation, mode=mode, state="PASS",
                        reason="WIFI_ASSOCIATION_AND_IP_OBSERVED",
                        device=self._device(serial, identity_verified=True), write_dispatched=True,
                        observed_transition=True, verified=True,
                        verified_scope="ASSOCIATION_AND_USABLE_IP",
                        observations={"associated_target": True, "has_usable_ip": True,
                                      "stable_samples": 2,
                                      "pending_intent_count": 0},
                    )
                    return self._observe(serial, run, before)
                self.intents.record_determined(serial, dispatched=True, observed_transition=False,
                                               resolution_kind="trusted-final-mismatch")
                run = self._blocked(operation, mode, serial, "VERIFICATION_MISMATCH", write_dispatched=True)
                return self._observe(serial, run, before)
            return self._observe(serial, self._blocked(operation, mode, serial, "INTERNAL_ERROR"), before)
        except UnresolvedWriteIntent:
            return self._observe(serial, self._blocked(operation, mode, serial, "PENDING_INTENT"), before)
        finally:
            if restricted_bytes is not None:
                overwrite_buffer(restricted_bytes)
            lease.release()

    def wifi_status(self, serial: str, restricted: RestrictedInput) -> Observation:
        before = self._snapshot(serial)
        operation, mode = "wifi.status", "read_only"
        self._record_cli("wifi", "status", "--serial", serial, "--ssid-stdin")
        ok, auth_reason = self._authorized(serial, "wifi_status")
        if not ok:
            return self._observe(serial, self._blocked(operation, mode, serial, auth_reason), before)
        try:
            lease = self.manager.acquire(serial, clock=self.clock, attempts=self.lock_attempts)
        except DeviceLocked:
            return self._observe(serial, self._blocked(operation, mode, serial, "DEVICE_LOCKED"), before)
        data = bytearray()
        try:
            data = restricted.read_once()
            self.restricted_counts["ssid"] = restricted.read_count
            state = self.world.device(serial)
            if state is None:
                return self._observe(serial, self._blocked(operation, mode, serial, "TRANSPORT_DISCONNECTED"), before)
            if state.api_level < 30 or state.api_level > 36:
                return self._observe(serial, self._blocked(operation, mode, serial, "UNVERIFIED_COMBO"), before)
            if (state.api_level, state.manufacturer, state.model, state.product) not in self.certified_combos:
                return self._observe(serial, self._blocked(operation, mode, serial, UNVERIFIED_COMBO_REASON), before)
            status, failure = self._read_status(serial, data)
            if status is None:
                return self._observe(serial, self._blocked(operation, mode, serial, failure or "VERIFY_UNAVAILABLE"), before)
            if not status["wifi_enabled"]:
                return self._observe(serial, self._blocked(operation, mode, serial, "WIFI_DISABLED"), before)
            if status["connected_other"]:
                return self._observe(serial, self._blocked(operation, mode, serial, "STATE_CONFLICT"), before)
            if status["associated_target"] and status["has_usable_ip"] and status["probe_reachable"]:
                run = self._finish(
                    operation=operation, mode=mode, state="PASS",
                    reason="WIFI_ASSOCIATION_AND_IP_OBSERVED",
                    device=self._device(serial, identity_verified=True), write_dispatched=False,
                    observed_transition=False, verified=True,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations={"associated_target": True, "has_usable_ip": True,
                                  "stable_samples": 1},
                )
                return self._observe(serial, run, before)
            return self._observe(serial, self._blocked(operation, mode, serial, "VERIFICATION_MISMATCH"), before)
        finally:
            overwrite_buffer(data)
            lease.release()

    def wifi_connect_protected(self, serial: str, security: str) -> Observation:
        before = self._snapshot(serial)
        operation, mode = "wifi.connect", "apply"
        self._record_cli(
            "wifi", "connect", "--serial", serial, "--security", security, "--mode", "apply"
        )
        if security not in {"wpa2", "wpa3"}:
            return self._observe(serial, self._finish(
                operation=None, mode=None, state="NOT_RUN", reason="INVALID_REQUEST",
                device=None, write_dispatched=False, observed_transition=False, verified=False,
            ), before)
        run = self._finish(
            operation=operation, mode=mode, state="BLOCKED",
            reason="CREDENTIAL_CHANNEL_UNAVAILABLE", device=self._device(serial),
            write_dispatched=False, observed_transition=False, verified=False,
            manual_action=self.contract.data["manual_actions"][operation],
        )
        return self._observe(serial, run, before)

    def wifi_manual(
        self, serial: str, security: str, report: str = "waiting",
        restricted: RestrictedInput | None = None,
    ) -> Observation:
        before = self._snapshot(serial)
        operation, mode = "wifi.manual", "manual_report"
        self._record_cli(
            "wifi", "manual", "--serial", serial, "--security", security,
            "--human-report", report, *(["--ssid-stdin"] if report == "completed" else []),
        )
        auth_info = self.authorizations.get(serial)
        if report == "waiting":
            run = self._finish(
                operation=operation, mode=mode, state="MANUAL_REQUIRED",
                reason="WIFI_HUMAN_INPUT_REQUIRED", device=self._device(serial),
                write_dispatched=False, observed_transition=False, verified=False,
                manual_action=self.contract.data["manual_actions"][operation],
            )
            return self._observe(serial, run, before)
        if report == "cancelled":
            run = self._finish(
                operation=operation, mode=mode, state="NOT_RUN", reason="HUMAN_REPORT_CANCELLED",
                device=self._device(serial), write_dispatched=False, observed_transition=False,
                verified=False,
            )
            return self._observe(serial, run, before)
        if report == "abnormal":
            return self._observe(serial, self._blocked(operation, mode, serial, "STATE_CONFLICT"), before)
        if report != "completed" or restricted is None or security not in {"wpa2", "wpa3"}:
            return self._observe(serial, self._finish(
                operation=None, mode=None, state="NOT_RUN", reason="INVALID_REQUEST",
                device=None, write_dispatched=False, observed_transition=False, verified=False,
            ), before)
        ok, auth_reason = self._authorized(serial, "wifi_protected_verify")
        if not ok:
            return self._observe(serial, self._blocked(operation, mode, serial, auth_reason), before)
        try:
            lease = self.manager.acquire(serial, clock=self.clock, attempts=self.lock_attempts)
        except DeviceLocked:
            return self._observe(serial, self._blocked(operation, mode, serial, "DEVICE_LOCKED"), before)
        data = bytearray()
        try:
            data = restricted.read_once()
            self.restricted_counts["ssid"] = restricted.read_count
            status, failure = self._read_status(serial, data)
            if status is None:
                return self._observe(serial, self._blocked(operation, mode, serial, failure or "VERIFY_UNAVAILABLE"), before)
            if status["associated_target"] and status["has_usable_ip"] and status["probe_reachable"]:
                run = self._finish(
                    operation=operation, mode=mode, state="PASS",
                    reason="WIFI_ASSOCIATION_AND_IP_OBSERVED",
                    device=self._device(serial, identity_verified=True),
                    write_dispatched=False, observed_transition=False, verified=True,
                    verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations={"associated_target": True, "has_usable_ip": True,
                                  "stable_samples": 1},
                )
                return self._observe(serial, run, before)
            return self._observe(serial, self._blocked(operation, mode, serial, "VERIFICATION_MISMATCH"), before)
        finally:
            overwrite_buffer(data)
            lease.release()

    def google_guide(self, serial: str) -> Observation:
        before = self._snapshot(serial)
        operation, mode = "google.guide", "read_only"
        self._record_cli("google", "guide", "--serial", serial)
        ok, auth_reason = self._authorized(serial, "google_guide")
        if not ok:
            return self._observe(serial, self._blocked(operation, mode, serial, auth_reason), before)
        try:
            lease = self.manager.acquire(serial, clock=self.clock)
        except DeviceLocked:
            return self._observe(serial, self._blocked(operation, mode, serial, "DEVICE_LOCKED"), before)
        try:
            if self.intents.unresolved(serial) is not None:
                return self._observe(serial, self._blocked(operation, mode, serial, "PENDING_INTENT"), before)
            state = self.world.device(serial)
            if state is None:
                return self._observe(serial, self._blocked(operation, mode, serial, "TRANSPORT_DISCONNECTED"), before)
            pkg = self._exec(serial, ["-s", serial, "shell", "pm", "list", "packages", "com.google.android.gms"])
            if pkg.classification == "gms_unavailable" or not state.gms_present:
                return self._observe(serial, self._blocked(operation, mode, serial, "GMS_UNAVAILABLE"), before)
            if not state.network_available:
                return self._observe(serial, self._blocked(operation, mode, serial, "NETWORK_UNAVAILABLE"), before)
            run = self._finish(
                operation=operation, mode=mode, state="MANUAL_REQUIRED",
                reason="GOOGLE_HUMAN_GUIDANCE_REQUIRED",
                device=self._device(serial, identity_verified=True), write_dispatched=False,
                observed_transition=False, verified=False,
                manual_action=self.contract.data["manual_actions"][operation],
                observations={"gms_present": True},
            )
            return self._observe(serial, run, before)
        finally:
            lease.release()

    def google_verify(self, serial: str, report: str) -> Observation:
        before = self._snapshot(serial)
        operation, mode = "google.verify", "manual_report"
        self._record_cli("google", "verify", "--serial", serial, "--human-report", report)
        ok, auth_reason = self._authorized(serial, "google_verify")
        if not ok:
            return self._observe(serial, self._blocked(operation, mode, serial, auth_reason), before)
        if report == "waiting":
            run = self._finish(
                operation=operation, mode=mode, state="MANUAL_REQUIRED",
                reason="GOOGLE_HUMAN_REPORT_WAITING", device=self._device(serial),
                write_dispatched=False, observed_transition=False, verified=False,
                observations={},
            )
            return self._observe(serial, run, before)
        if report == "cancelled":
            run = self._finish(
                operation=operation, mode=mode, state="NOT_RUN", reason="HUMAN_REPORT_CANCELLED",
                device=self._device(serial), write_dispatched=False, observed_transition=False,
                verified=False,
            )
            return self._observe(serial, run, before)
        if report == "risk_control":
            return self._observe(serial, self._blocked(operation, mode, serial, "GOOGLE_RISK_CONTROL", verified=None), before)
        if report == "wrong_account":
            run = self._blocked(operation, mode, serial, "WRONG_ACCOUNT", verified=None)
            return self._observe(serial, run, before)
        if report != "completed":
            return self._observe(serial, self._finish(
                operation=None, mode=None, state="NOT_RUN", reason="INVALID_REQUEST",
                device=None, write_dispatched=False, observed_transition=False, verified=False,
            ), before)
        try:
            lease = self.manager.acquire(serial, clock=self.clock)
        except DeviceLocked:
            return self._observe(serial, self._blocked(operation, mode, serial, "DEVICE_LOCKED"), before)
        try:
            state = self.world.device(serial)
            if state is None:
                return self._observe(serial, self._blocked(operation, mode, serial, "TRANSPORT_DISCONNECTED"), before)
            pkg = self._exec(serial, ["-s", serial, "shell", "pm", "list", "packages", "com.google.android.gms"])
            if pkg.classification == "gms_unavailable":
                return self._observe(serial, self._blocked(operation, mode, serial, "GMS_UNAVAILABLE"), before)
            checkin = self._exec(serial, ["-s", serial, "shell", "dumpsys", "account", "--checkin"])
            if checkin.classification == "verify_unavailable":
                return self._observe(serial, self._blocked(operation, mode, serial, "VERIFY_UNAVAILABLE", verified=None), before)
            match = re.search(rb"count=(\d+)", checkin.stdout)
            if checkin.returncode != 0 or match is None:
                return self._observe(serial, self._blocked(operation, mode, serial, "VERIFY_UNAVAILABLE", verified=None), before)
            count = int(match.group(1))
            if count > 0:
                run = self._finish(
                    operation=operation, mode=mode, state="PASS", reason="GOOGLE_ACCOUNT_OBSERVED",
                    device=self._device(serial, identity_verified=True), write_dispatched=False,
                    observed_transition=False, verified=True, verified_scope="ACCOUNT_PRESENCE_ONLY",
                    observations={"google_type_count": count, "gms_present": True},
                )
                # The human-report checkpoint template is allowed but not proof;
                # this result does not claim the tool added an account.
                return self._observe(serial, run, before)
            return self._observe(serial, self._blocked(operation, mode, serial, "ACCOUNT_NOT_OBSERVED"), before)
        finally:
            lease.release()

    def check(self, serial: str) -> Observation:
        before = self._snapshot(serial)
        operation, mode = "check", "read_only"
        ok, auth_reason = self._authorized(serial, "check")
        if not ok:
            return self._observe(serial, self._blocked(operation, mode, serial, auth_reason), before)
        try:
            lease = self.manager.acquire(serial, clock=self.clock)
        except DeviceLocked:
            return self._observe(serial, self._blocked(operation, mode, serial, "DEVICE_LOCKED"), before)
        try:
            state = self.world.device(serial)
            if state is None:
                return self._observe(serial, self._blocked(operation, mode, serial, "TRANSPORT_DISCONNECTED"), before)
            if self.intents.unresolved(serial) is not None:
                return self._observe(serial, self._blocked(operation, mode, serial, "PENDING_INTENT"), before)
            for args in (
                ["-s", serial, "get-state"],
                ["-s", serial, "shell", "getprop", "ro.build.version.sdk"],
                ["-s", serial, "shell", "getprop", "ro.product.manufacturer"],
                ["-s", serial, "shell", "getprop", "ro.product.model"],
                ["-s", serial, "shell", "getprop", "ro.product.product"],
                ["-s", serial, "shell", "id", "-u"],
            ):
                result = self._exec(serial, args)
                if result.returncode != 0 or result.classification != "ok":
                    return self._observe(serial, self._blocked(operation, mode, serial, self._transport_failure(result)), before)
            if state.api_level < 30 or state.api_level > 36:
                return self._observe(serial, self._blocked(operation, mode, serial, "UNSUPPORTED_OS"), before)
            if (state.api_level, state.manufacturer, state.model, state.product) not in self.certified_combos:
                return self._observe(serial, self._blocked(operation, mode, serial, UNVERIFIED_COMBO_REASON), before)
            auth = self.authorizations[serial]
            if any(auth.get(k) is not None and auth[k] != getattr(state, k) for k in ("api_level", "manufacturer", "model", "product")):
                return self._observe(serial, self._blocked(operation, mode, serial, "IDENTITY_MISMATCH"), before)
            run = self._finish(
                operation=operation, mode=mode, state="PASS", reason="DEVICE_BASELINE_VERIFIED",
                device=self._device(serial, identity_verified=True), write_dispatched=False,
                observed_transition=False, verified=True, verified_scope="DEVICE_BASELINE",
                observations={"wifi_enabled": bool(state.wifi_enabled), "gms_present": bool(state.gms_present)},
            )
            return self._observe(serial, run, before)
        finally:
            lease.release()

    def inventory(self) -> Observation:
        before = self.world.snapshots()
        operation, mode = "inventory", "read_only"
        if not (self.route.fixed_trusted_path and self.route.version_matches_pin and self.route.hash_matches_pin):
            return self._observe(None, self._blocked(operation, mode, "", "PRODUCTION_ADB_UNTRUSTED"), before)
        result = self._exec(None, ["devices", "-l"])
        if result.returncode != 0 or result.classification != "ok":
            return self._observe(None, self._blocked(operation, mode, "", self._transport_failure(result)), before)
        items: list[dict[str, Any]] = []
        for row in self.world.inventory():
            items.append({
                "alias": row["alias"], "masked_serial": "[REDACTED_SERIAL]", "state": row["state"],
                "model": row["model"], "product": row["product"], "device": "qa_fake_transport",
                "usb_eligible": row["state"] == "device",
            })
        run = self._finish(
            operation=operation, mode=mode, state="PASS", reason="INVENTORY_OBSERVED",
            device=None, write_dispatched=False, observed_transition=False, verified=True,
            verified_scope="HOST_INVENTORY", observations={}, data={"items": items},
        )
        return self._observe(None, run, before)

    def wifi_recover(self, serial: str, restricted: RestrictedInput) -> Observation:
        before = self._snapshot(serial)
        operation, mode = "wifi.recover", "read_only"
        ok, auth_reason = self._authorized(serial, "wifi_recover")
        if not ok:
            return self._observe(serial, self._blocked(operation, mode, serial, auth_reason), before)
        try:
            lease = self.manager.acquire(serial, clock=self.clock)
        except DeviceLocked:
            return self._observe(serial, self._blocked(operation, mode, serial, "DEVICE_LOCKED"), before)
        data = bytearray()
        try:
            pending = self.intents.unresolved(serial)
            if pending is None:
                run = self._finish(
                    operation=operation, mode=mode, state="NOT_RUN", reason="NO_PENDING_INTENT",
                    device=self._device(serial), write_dispatched=False, observed_transition=False,
                    verified=False, observations={"pending_intent_count": 0},
                )
                return self._observe(serial, run, before)
            data = restricted.read_once()
            self.restricted_counts["ssid"] = restricted.read_count
            status, failure = self._read_status(serial, data)
            if status is not None and status["associated_target"] and status["has_usable_ip"] and status["probe_reachable"]:
                self.intents.resolve_by_verified_read_only(serial, {
                    "trusted_read_only": True, "target_state_determined": True,
                    "associated_target": status["associated_target"],
                    "has_usable_ip": status["has_usable_ip"], "probe_reachable": status["probe_reachable"],
                })
                run = self._finish(
                    operation=operation, mode=mode, state="PASS", reason="INTENT_VERIFIED_SATISFIED",
                    device=self._device(serial, identity_verified=True), write_dispatched=False,
                    observed_transition=False, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP",
                    observations={"pending_intent_count": 0, "associated_target": True,
                                  "has_usable_ip": True, "stable_samples": 1},
                )
                return self._observe(serial, run, before)
            reason = "VERIFY_UNAVAILABLE" if failure in {"READ_TIMEOUT", "VERIFY_UNAVAILABLE"} else "PENDING_INTENT"
            return self._observe(serial, self._blocked(operation, mode, serial, reason, observations={"pending_intent_count": 1}), before)
        finally:
            overwrite_buffer(data)
            lease.release()
