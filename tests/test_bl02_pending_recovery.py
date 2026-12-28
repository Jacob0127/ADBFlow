from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock
from uuid import UUID, uuid4

from adbflow.clock import CancelToken
from adbflow.cli import CLIContext, serialize_envelope
from adbflow.contracts import CONTRACT, Outcome, Reason, Request
from adbflow.intents import IntentStore, PendingIntentPresent, canonical_digest
from adbflow.locking import (
    CanonicalLockManager,
    ExclusiveDeviceLock,
    LockInfrastructureError,
    _OsHandle,
)
from adbflow.redaction import canonical_device_key
from adbflow.state import SecureStateRoot, StateSecurityError
from adbflow.transport import ResultStatus, TransportResult
from adbflow.workflow import AdbFlowService, LiveIntentCapability
from tests.helpers import (
    OTHER_SERIAL,
    SERIAL,
    SSID,
    FakeTransport,
    conflict_responses,
    identity_responses,
    make_harness,
    ok,
    result,
    wifi_status_text,
)


UUID4_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
OTHER_SSID = "other-open-network"


def _prepare_apply(h: object, ssid: str = SSID) -> None:
    h.store.approve_open(SERIAL, ssid, "lab-approved", h.clock.now())
    conflict_responses(h.transport)


def _mutation_receipt(
    *,
    status: ResultStatus = ResultStatus.EXITED,
    returncode: int | None = 0,
    stdout: bytes = b"opaque receipt\n",
    permission: bool = False,
    receipt: str | None = None,
) -> TransportResult:
    return TransportResult(
        status,
        initiated=True,
        returncode=returncode,
        stdout=stdout,
        permission_denied=permission,
        authenticated_receipt=receipt,
    )


def _restarted_service(
    h: object, transport: FakeTransport
) -> AdbFlowService:
    return AdbFlowService(
        transport=transport,
        clock=h.clock,
        state_root=h.root,
        certified=h.service.certified,
        cancel=CancelToken(),
    )


class PendingSchemaAndLiveCapabilityTests(unittest.TestCase):
    def make(self):
        h = make_harness()
        self.addCleanup(h.close)
        return h

    def test_pending_is_secret_free_v2_uuid_and_survives_lock_release(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        device = h.service._base_device(SERIAL)
        with h.service.locks.acquire(SERIAL):
            record = h.service.intents.arm(key, h.clock.now(), device)
            raw_before_release = (
                h.root.directory("intents") / f"{key}.json"
            ).read_bytes()
        self.assertEqual(
            set(record),
            set(CONTRACT["pending_intent_schema"]["required"]),
        )
        self.assertEqual(record["record_type"], "pending_write_intent")
        self.assertEqual(record["schema_version"], "2.0")
        self.assertEqual(record["contract_id"], CONTRACT["contract_id"])
        self.assertEqual(record["operation"], "wifi.connect.open")
        self.assertRegex(record["intent_id"], UUID4_RE)
        self.assertEqual(UUID(record["intent_id"]).version, 4)
        self.assertEqual(record["phase"], "armed")
        self.assertIs(record["write_dispatched"], False)
        self.assertIs(record["observed_transition"], False)
        self.assertIsNone(record["verified"])
        self.assertEqual(record["verified_scope"], "NONE")
        raw = raw_before_release.decode("ascii")
        for forbidden in (
            SERIAL,
            SSID,
            "password",
            "approval.matcher",
            "ssid_digest",
            "target_binding",
            "raw_output",
        ):
            self.assertNotIn(forbidden, raw)
        self.assertEqual(h.service.intents.pending(key), record)
        with self.assertRaises(PendingIntentPresent):
            h.service.intents.arm(key, h.clock.now(), device)

    def test_noncanonical_generated_uuid_never_reaches_intent_path(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-bl02-uuid-") as temp:
            root = SecureStateRoot(Path(temp))
            store = IntentStore(root)
            key = canonical_device_key(SERIAL)
            bad = "00000000-0000-4000-8000-00000000000A"
            with mock.patch("adbflow.intents.uuid4", return_value=bad):
                with self.assertRaises(StateSecurityError):
                    store.arm(key, make_clock_now())
            self.assertIsNone(store.pending(key))
            self.assertEqual(list(root.directory("intents").iterdir()), [])
            self.assertEqual(list(root.directory("intent-history").iterdir()), [])

    def test_live_capability_is_exact_and_never_persisted(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        record = h.service.intents.arm(
            key, h.clock.now(), h.service._base_device(SERIAL)
        )
        capability = LiveIntentCapability(
            device_key=key,
            intent_id=record["intent_id"],
            operation="wifi.connect.open",
            target=SSID,
        )
        self.assertTrue(
            capability.confirms(
                record,
                device_key=key,
                operation="wifi.connect.open",
                target=SSID,
            )
        )
        self.assertFalse(
            capability.confirms(
                record,
                device_key=key,
                operation="wifi.connect.open",
                target=OTHER_SSID,
            )
        )
        self.assertFalse(
            capability.confirms(
                record,
                device_key="0" * 64,
                operation="wifi.connect.open",
                target=SSID,
            )
        )
        self.assertNotIn(SSID, repr(capability))
        stored = (h.root.directory("intents") / f"{key}.json").read_bytes()
        self.assertNotIn(SSID.encode(), stored)
        capability.consume()
        self.assertFalse(
            capability.confirms(
                record,
                device_key=key,
                operation="wifi.connect.open",
                target=SSID,
            )
        )


class DispatchBoundaryTests(unittest.TestCase):
    def make(self):
        h = make_harness()
        self.addCleanup(h.close)
        return h

    def test_pending_is_durably_armed_before_popen_then_same_invocation_passes(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        observed_before_popen: dict[str, object] = {}
        for text in (
            wifi_status_text(),
            wifi_status_text(),
            wifi_status_text(SSID, ip="10.2.3.4"),
            wifi_status_text(SSID, ip="10.2.3.4"),
        ):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(text))

        def wrote(_serial, _args, _cancel):
            pending = h.service.intents.pending(key)
            self.assertIsNotNone(pending)
            observed_before_popen.update(copy.deepcopy(pending))
            disk = (h.root.directory("intents") / f"{key}.json").read_bytes()
            expected_disk = (
                json.dumps(pending, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")
                + b"\n"
            )
            self.assertEqual(disk, expected_disk)
            return _mutation_receipt(stdout=b"Connection initiated\n")

        h.transport.on(("shell", "cmd", "wifi", "connect-network", SSID, "open"), wrote)
        outcome = h.service.execute(
            Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
        )
        self.assertEqual(outcome.reason, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED)
        self.assertTrue(outcome.write_dispatched)
        self.assertTrue(outcome.observed_transition)
        self.assertIs(outcome.verified, True)
        self.assertEqual(observed_before_popen["phase"], "armed")
        self.assertIs(observed_before_popen["write_dispatched"], False)
        self.assertEqual(outcome.pending_intent_id, observed_before_popen["intent_id"])
        self.assertEqual(len(h.transport.mutation_calls()), 1)
        self.assertIsNone(h.service.intents.pending(key))
        history = h.root.directory("intent-history") / (
            f"{outcome.pending_intent_id}.verified.json"
        )
        stored = json.loads(history.read_text(encoding="ascii"))
        self.assertEqual(stored["phase"], "dispatched")
        self.assertIs(stored["write_dispatched"], True)
        self.assertIs(stored["verified"], True)
        self.assertIs(stored["observed_transition"], True)
        self.assertEqual(stored["original_device"], observed_before_popen["original_device"])

    def test_arm_post_commit_faults_compensate_aborted_with_zero_popen(self) -> None:
        for point in ("after_replace", "after_assert_file", "after_directory_fsync"):
            with self.subTest(point=point):
                h = self.make()
                _prepare_apply(h)
                key = canonical_device_key(SERIAL)
                pending_name = f"{key}.json"
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(
                    ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
                    _mutation_receipt(),
                )
                def replace_then_fail(directory: str, name: str) -> None:
                    if (
                        point == "after_replace"
                        and directory == "intents"
                        and name == pending_name
                    ):
                        raise StateSecurityError("injected after replace")

                real_assert_file = h.root._assert_file
                assert_injected = {"value": False}

                def assert_then_fail(path: Path) -> None:
                    real_assert_file(path)
                    if (
                        point == "after_assert_file"
                        and not assert_injected["value"]
                        and path.name == pending_name
                        and path.parent.name == "intents"
                        and path.exists()
                    ):
                        assert_injected["value"] = True
                        raise StateSecurityError("injected after assert")

                real_fsync = h.root._fsync_directory
                fsync_calls = {"count": 0}

                def fsync_then_fail(folder: Path, **kwargs: object) -> None:
                    real_fsync(folder, **kwargs)
                    fsync_calls["count"] += 1
                    if point == "after_directory_fsync" and fsync_calls["count"] == 1:
                        raise StateSecurityError("injected after directory fsync")

                patches = (
                    mock.patch(
                        "adbflow.state._after_state_replace_os",
                        side_effect=replace_then_fail,
                    ),
                    mock.patch.object(h.root, "_assert_file", side_effect=assert_then_fail),
                    mock.patch.object(h.root, "_fsync_directory", side_effect=fsync_then_fail),
                )
                for active_patch in patches:
                    active_patch.start()
                try:
                    outcome = h.service.execute(
                        Request(
                            "wifi.connect",
                            "apply",
                            serial=SERIAL,
                            security="open",
                            target_ssid=SSID,
                        )
                    )
                finally:
                    for active_patch in reversed(patches):
                        active_patch.stop()
                self.assertEqual(outcome.reason, Reason.INTERNAL_ERROR)
                self.assertIsNone(outcome.verified)
                self.assertEqual(outcome.verified_scope, "NONE")
                self.assertFalse(outcome.write_dispatched)
                self.assertFalse(outcome.observed_transition)
                self.assertTrue(outcome.observations["state_commit_failed"])
                self.assertEqual(outcome.observations["pending_intent_count"], 0)
                self.assertRegex(outcome.pending_intent_id, UUID4_RE)
                self.assertIsNone(h.service.intents.pending(key))
                history = h.root.directory("intent-history") / (
                    f"{outcome.pending_intent_id}.aborted.json"
                )
                self.assertTrue(history.is_file())
                stored = json.loads(history.read_text(encoding="ascii"))
                self.assertEqual(stored["phase"], "armed")
                self.assertIs(stored["write_dispatched"], False)
                self.assertIsNone(stored["verified"])
                self.assertEqual(stored["original_device"], outcome.device)
                self.assertEqual(h.transport.mutation_calls(), [])
                h.close()

    def test_unconfirmed_arm_compensation_retains_real_pending_and_intent_id(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        pending_name = f"{key}.json"
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        def replace_then_fail(directory: str, name: str) -> None:
            if directory == "intents" and name == pending_name:
                raise StateSecurityError("injected after replace")

        with mock.patch(
            "adbflow.state._after_state_replace_os", side_effect=replace_then_fail
        ):
            with mock.patch.object(
                h.service.intents,
                "archive",
                side_effect=StateSecurityError("injected compensation failure"),
            ):
                outcome = h.service.execute(
                    Request(
                        "wifi.connect",
                        "apply",
                        serial=SERIAL,
                        security="open",
                        target_ssid=SSID,
                    )
                )
        self.assertEqual(outcome.reason, Reason.INTERNAL_ERROR)
        self.assertIsNone(outcome.verified)
        self.assertFalse(outcome.write_dispatched)
        self.assertEqual(outcome.observations["pending_intent_count"], 1)
        self.assertTrue(outcome.observations["state_commit_failed"])
        self.assertRegex(outcome.pending_intent_id, UUID4_RE)
        pending = h.service.intents.pending(key)
        self.assertIsNotNone(pending)
        self.assertEqual(pending["intent_id"], outcome.pending_intent_id)
        self.assertEqual(pending["phase"], "armed")
        self.assertIs(pending["write_dispatched"], False)
        self.assertIsNone(pending["verified"])
        self.assertEqual(pending["original_device"], outcome.device)
        self.assertEqual(list(h.root.directory("intent-history").iterdir()), [])
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_compensation_confirmation_faults_are_commit_uncertain_not_archived_success(self) -> None:
        for point in (
            "after_compensation_rename",
            "compensation_post_assert",
            "compensation_fsync_before_entry",
            "compensation_fsync_after_real",
        ):
            with self.subTest(point=point):
                h = self.make()
                _prepare_apply(h)
                key = canonical_device_key(SERIAL)
                pending_name = f"{key}.json"
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(
                    ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
                    _mutation_receipt(),
                )

                def arm_then_compensation_fail(directory: str, name: str) -> None:
                    if directory == "intents" and name == pending_name:
                        raise StateSecurityError("injected arm confirmation failure")
                    if (
                        point == "after_compensation_rename"
                        and directory == "intent-history"
                        and name.endswith(".aborted.json")
                    ):
                        raise StateSecurityError("injected after compensation rename")

                real_assert_file = h.root._assert_file

                def fail_compensation_assert(path: Path) -> None:
                    real_assert_file(path)
                    if (
                        point == "compensation_post_assert"
                        and path.parent.name == "intent-history"
                        and path.name.endswith(".aborted.json")
                    ):
                        raise StateSecurityError("injected compensation post-assert")

                real_fsync = h.root._fsync_directory
                fsync_calls = {"count": 0}

                def fail_compensation_fsync(folder: Path, **kwargs: object) -> None:
                    fsync_calls["count"] += 1
                    if point == "compensation_fsync_before_entry" and fsync_calls["count"] == 1:
                        raise StateSecurityError("injected before compensation fsync")
                    real_fsync(folder, **kwargs)
                    if point == "compensation_fsync_after_real" and fsync_calls["count"] == 1:
                        raise StateSecurityError("injected after compensation fsync")

                patches = [
                    mock.patch(
                        "adbflow.state._after_state_replace_os",
                        side_effect=arm_then_compensation_fail,
                    )
                ]
                if point == "compensation_post_assert":
                    patches.append(
                        mock.patch.object(h.root, "_assert_file", side_effect=fail_compensation_assert)
                    )
                if point.startswith("compensation_fsync"):
                    patches.append(
                        mock.patch.object(h.root, "_fsync_directory", side_effect=fail_compensation_fsync)
                    )
                for active_patch in patches:
                    active_patch.start()
                try:
                    outcome = h.service.execute(
                        Request(
                            "wifi.connect",
                            "apply",
                            serial=SERIAL,
                            security="open",
                            target_ssid=SSID,
                        )
                    )
                finally:
                    for active_patch in reversed(patches):
                        active_patch.stop()
                self.assertEqual(outcome.reason, Reason.INTERNAL_ERROR)
                self.assertIsNone(outcome.verified)
                self.assertEqual(outcome.verified_scope, "NONE")
                self.assertFalse(outcome.write_dispatched)
                self.assertTrue(outcome.observations["state_commit_failed"])
                self.assertEqual(outcome.observations["pending_intent_count"], 1)
                self.assertRegex(outcome.pending_intent_id, UUID4_RE)
                pending = h.service.intents.pending(key)
                self.assertIsNotNone(pending)
                self.assertEqual(pending["intent_id"], outcome.pending_intent_id)
                self.assertEqual(pending["phase"], "armed")
                self.assertIs(pending["write_dispatched"], False)
                self.assertIsNone(pending["verified"])
                self.assertEqual(pending["original_device"], outcome.device)
                self.assertEqual(list(h.root.directory("intent-history").iterdir()), [])
                self.assertFalse(
                    any(p.name.endswith(".tmp") for p in h.root.directory("intents").iterdir())
                )
                self.assertEqual(h.transport.mutation_calls(), [])
                h.close()

    def test_nested_compensation_rollback_faults_are_reconciled_from_durable_state(self) -> None:
        cases = (
            ("rename_after__rollback_replace_before", "rename_after", "rollback_replace_before"),
            ("rename_after__rollback_post_confirm", "rename_after", "rollback_post_confirm"),
            ("rename_after__rollback_fsync", "rename_after", "rollback_fsync"),
            ("post_assert__rollback_replace_before", "post_assert", "rollback_replace_before"),
            ("fsync_after__rollback_replace_before", "fsync_after", "rollback_replace_before"),
        )
        for label, forward_fault, rollback_fault in cases:
            with self.subTest(case=label):
                h = self.make()
                _prepare_apply(h)
                key = canonical_device_key(SERIAL)
                pending_name = f"{key}.json"
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(
                    ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
                    _mutation_receipt(),
                )
                captured = {}
                real_reconcile = h.service.intents._reconcile_arm_failure

                def spy_reconcile(device_key: str, intended: dict[str, object]):
                    failure = real_reconcile(device_key, intended)
                    captured["failure"] = failure
                    return failure

                def after_replace(directory: str, name: str) -> None:
                    if directory == "intents" and name == pending_name:
                        raise StateSecurityError("injected arm confirmation failure")
                    if (
                        forward_fault == "rename_after"
                        and directory == "intent-history"
                        and name.endswith(".aborted.json")
                    ):
                        raise StateSecurityError("injected compensation after rename")

                real_replace_os = h.root._replace_view_os
                archive_calls = {"count": 0}

                def rollback_replace(*args: object, **kwargs: object):
                    if kwargs.get("replace") is False:
                        archive_calls["count"] += 1
                        if rollback_fault == "rollback_replace_before" and archive_calls["count"] == 2:
                            raise StateSecurityError("injected rollback replace")
                    return real_replace_os(*args, **kwargs)

                real_assert_file = h.root._assert_file
                assert_fired = {"value": False}

                def assert_forward_fail(path: Path) -> None:
                    real_assert_file(path)
                    if (
                        forward_fault == "post_assert"
                        and not assert_fired["value"]
                        and path.parent.name == "intent-history"
                        and path.name.endswith(".aborted.json")
                    ):
                        assert_fired["value"] = True
                        raise StateSecurityError("injected compensation post-assert")

                real_fsync = h.root._fsync_directory
                fsync_calls = {"count": 0}

                def fsync_forward_or_rollback(folder: Path, **kwargs: object) -> None:
                    fsync_calls["count"] += 1
                    if rollback_fault == "rollback_fsync" and fsync_calls["count"] == 1:
                        raise StateSecurityError("injected rollback fsync")
                    real_fsync(folder, **kwargs)
                    if forward_fault == "fsync_after" and fsync_calls["count"] == 1:
                        raise StateSecurityError("injected compensation after fsync")

                def after_rollback(directory: str, name: str) -> None:
                    if (
                        rollback_fault == "rollback_post_confirm"
                        and directory == "intents"
                        and name == pending_name
                    ):
                        raise StateSecurityError("injected rollback confirmation")

                patches = [
                    mock.patch.object(h.service.intents, "_reconcile_arm_failure", side_effect=spy_reconcile),
                    mock.patch("adbflow.state._after_state_replace_os", side_effect=after_replace),
                    mock.patch.object(h.root, "_replace_view_os", side_effect=rollback_replace),
                    mock.patch("adbflow.state._after_state_rollback_os", side_effect=after_rollback),
                ]
                if forward_fault == "post_assert":
                    patches.append(mock.patch.object(h.root, "_assert_file", side_effect=assert_forward_fail))
                if forward_fault == "fsync_after" or rollback_fault == "rollback_fsync":
                    patches.append(mock.patch.object(h.root, "_fsync_directory", side_effect=fsync_forward_or_rollback))
                for active_patch in patches:
                    active_patch.start()
                try:
                    outcome = h.service.execute(
                        Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
                    )
                finally:
                    for active_patch in reversed(patches):
                        active_patch.stop()
                failure = captured["failure"]
                archived = rollback_fault == "rollback_replace_before"
                self.assertEqual(failure.pending_effect, "NONE" if archived else "ARMED_RETAINED")
                self.assertIs(failure.archived_aborted, archived)
                self.assertIs(failure.pending_retained, not archived)
                self.assertTrue(failure.commit_uncertain)
                self.assertEqual(outcome.reason, Reason.INTERNAL_ERROR)
                self.assertTrue(outcome.observations["state_commit_failed"])
                self.assertEqual(outcome.observations["pending_intent_count"], 0 if archived else 1)
                self.assertEqual(outcome.pending_intent_id, failure.intended_intent_id)
                active = h.service.intents.pending(key)
                history = h.root.directory("intent-history") / f"{outcome.pending_intent_id}.aborted.json"
                if archived:
                    self.assertIsNone(active)
                    self.assertTrue(history.is_file())
                    stored = json.loads(history.read_text(encoding="ascii"))
                    self.assertEqual(stored["phase"], "armed")
                    self.assertIs(stored["write_dispatched"], False)
                    self.assertIsNone(stored["verified"])
                    self.assertEqual(stored["original_device"], outcome.device)
                else:
                    self.assertIsNotNone(active)
                    self.assertEqual(active["intent_id"], outcome.pending_intent_id)
                    self.assertEqual(active["phase"], "armed")
                    self.assertIs(active["write_dispatched"], False)
                    self.assertIsNone(active["verified"])
                    self.assertEqual(active["original_device"], outcome.device)
                    self.assertFalse(history.exists())
                self.assertFalse(any(p.name.endswith(".tmp") for p in h.root.directory("intents").iterdir()))
                self.assertEqual(h.transport.mutation_calls(), [])
                h.close()

    def test_rollback_success_then_readback_failure_never_reports_pending_none(self) -> None:
        for point in ("raw_active_read_failure", "history_read_failure", "readback_success"):
            with self.subTest(point=point):
                h = self.make()
                _prepare_apply(h)
                key = canonical_device_key(SERIAL)
                pending_name = f"{key}.json"
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(
                    ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
                    _mutation_receipt(),
                )
                captured = {}
                real_reconcile = h.service.intents._reconcile_arm_failure

                def reconcile_with_readback_fault(device_key: str, intended: dict[str, object]):
                    if point == "raw_active_read_failure":
                        with mock.patch.object(
                            h.service.intents,
                            "_raw_active",
                            side_effect=StateSecurityError("injected raw_active readback"),
                        ):
                            failure = real_reconcile(device_key, intended)
                    elif point == "history_read_failure":
                        with mock.patch.object(
                            h.service.intents,
                            "_archived",
                            side_effect=StateSecurityError("injected history readback"),
                        ):
                            failure = real_reconcile(device_key, intended)
                    else:
                        failure = real_reconcile(device_key, intended)
                    captured["failure"] = failure
                    return failure

                fired = {"arm": False, "compensation": False}

                def after_replace(directory: str, name: str) -> None:
                    if directory == "intents" and name == pending_name and not fired["arm"]:
                        fired["arm"] = True
                        raise StateSecurityError("injected arm confirmation failure")
                    if (
                        directory == "intent-history"
                        and name.endswith(".aborted.json")
                        and not fired["compensation"]
                    ):
                        fired["compensation"] = True
                        raise StateSecurityError("injected compensation after rename")

                with mock.patch.object(
                    h.service.intents,
                    "_reconcile_arm_failure",
                    side_effect=reconcile_with_readback_fault,
                ):
                    with mock.patch(
                        "adbflow.state._after_state_replace_os",
                        side_effect=after_replace,
                    ):
                        outcome = h.service.execute(
                            Request(
                                "wifi.connect",
                                "apply",
                                serial=SERIAL,
                                security="open",
                                target_ssid=SSID,
                            )
                        )
                failure = captured["failure"]
                self.assertEqual(failure.pending_effect, "ARMED_RETAINED")
                self.assertIs(failure.pending_retained, True)
                self.assertIs(failure.archived_aborted, False)
                self.assertTrue(failure.commit_uncertain)
                self.assertEqual(outcome.reason, Reason.INTERNAL_ERROR)
                self.assertTrue(outcome.observations["state_commit_failed"])
                self.assertEqual(outcome.observations["pending_intent_count"], 1)
                self.assertEqual(outcome.pending_intent_id, failure.intended_intent_id)
                pending = h.service.intents.pending(key)
                self.assertIsNotNone(pending)
                self.assertEqual(pending["intent_id"], outcome.pending_intent_id)
                self.assertEqual(pending["phase"], "armed")
                self.assertIs(pending["write_dispatched"], False)
                self.assertIsNone(pending["verified"])
                self.assertEqual(pending["original_device"], outcome.device)
                self.assertEqual(list(h.root.directory("intent-history").iterdir()), [])
                self.assertEqual(h.transport.mutation_calls(), [])
                h.close()

    def test_history_only_readback_failures_restore_recoverable_active_consistently(self) -> None:
        for point in (
            "active_read_failure",
            "history_read_failure",
            "both_read_failures",
            "readback_success_control",
        ):
            with self.subTest(point=point):
                h = self.make()
                _prepare_apply(h)
                key = canonical_device_key(SERIAL)
                pending_name = f"{key}.json"
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(
                    ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
                    _mutation_receipt(),
                )
                captured = {}
                real_reconcile = h.service.intents._reconcile_arm_failure

                def reconcile_with_fault(device_key: str, intended: dict[str, object]):
                    if point == "active_read_failure":
                        with mock.patch.object(
                            h.service.intents,
                            "_raw_active",
                            side_effect=StateSecurityError("injected active readback"),
                        ):
                            failure = real_reconcile(device_key, intended)
                    elif point == "history_read_failure":
                        with mock.patch.object(
                            h.service.intents,
                            "_archived",
                            side_effect=StateSecurityError("injected history readback"),
                        ):
                            failure = real_reconcile(device_key, intended)
                    elif point == "both_read_failures":
                        with mock.patch.object(
                            h.service.intents,
                            "_raw_active",
                            side_effect=StateSecurityError("injected active readback"),
                        ):
                            with mock.patch.object(
                                h.service.intents,
                                "_archived",
                                side_effect=StateSecurityError("injected history readback"),
                            ):
                                failure = real_reconcile(device_key, intended)
                    else:
                        failure = real_reconcile(device_key, intended)
                    captured["failure"] = failure
                    return failure

                fired = {"arm": False, "compensation": False}

                def after_replace(directory: str, name: str) -> None:
                    if directory == "intents" and name == pending_name and not fired["arm"]:
                        fired["arm"] = True
                        raise StateSecurityError("injected arm confirmation failure")
                    if (
                        directory == "intent-history"
                        and name.endswith(".aborted.json")
                        and not fired["compensation"]
                    ):
                        fired["compensation"] = True
                        raise StateSecurityError("injected compensation after rename")

                real_replace_os = h.root._replace_view_os
                archive_calls = {"count": 0}

                def fail_rollback_replace(*args: object, **kwargs: object):
                    if kwargs.get("replace") is False:
                        archive_calls["count"] += 1
                        if archive_calls["count"] == 2:
                            raise StateSecurityError("injected rollback replace")
                    return real_replace_os(*args, **kwargs)

                with mock.patch.object(
                    h.service.intents,
                    "_reconcile_arm_failure",
                    side_effect=reconcile_with_fault,
                ):
                    with mock.patch(
                        "adbflow.state._after_state_replace_os",
                        side_effect=after_replace,
                    ):
                        with mock.patch.object(
                            h.root,
                            "_replace_view_os",
                            side_effect=fail_rollback_replace,
                        ):
                            outcome = h.service.execute(
                                Request(
                                    "wifi.connect",
                                    "apply",
                                    serial=SERIAL,
                                    security="open",
                                    target_ssid=SSID,
                                )
                            )
                failure = captured["failure"]
                history = h.root.directory("intent-history") / (
                    f"{outcome.pending_intent_id}.aborted.json"
                )
                self.assertTrue(history.is_file())
                self.assertEqual(outcome.reason, Reason.INTERNAL_ERROR)
                self.assertTrue(outcome.observations["state_commit_failed"])
                self.assertEqual(outcome.pending_intent_id, failure.intended_intent_id)
                self.assertEqual(h.transport.mutation_calls(), [])
                if point == "readback_success_control":
                    self.assertEqual(failure.pending_effect, "NONE")
                    self.assertIs(failure.pending_retained, False)
                    self.assertIs(failure.archived_aborted, True)
                    self.assertTrue(failure.commit_uncertain)
                    self.assertEqual(outcome.observations["pending_intent_count"], 0)
                    self.assertIsNone(h.service.intents.pending(key))
                else:
                    self.assertEqual(failure.pending_effect, "ARMED_RETAINED")
                    self.assertIs(failure.pending_retained, True)
                    self.assertTrue(failure.commit_uncertain)
                    self.assertEqual(outcome.observations["pending_intent_count"], 1)
                    pending = h.service.intents.pending(key)
                    self.assertIsNotNone(pending)
                    self.assertEqual(pending["intent_id"], outcome.pending_intent_id)
                    self.assertEqual(pending["phase"], "armed")
                    self.assertIs(pending["write_dispatched"], False)
                    self.assertIsNone(pending["verified"])
                    self.assertEqual(pending["original_device"], outcome.device)
                h.close()

    def test_arm_pre_replace_failure_reports_no_durable_pending(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        real_open = h.root._open_entry_fd
        calls = {"count": 0}

        def fail_temp_create(*args: object, **kwargs: object):
            calls["count"] += 1
            if kwargs.get("create_new"):
                raise StateSecurityError("injected pre-replace arm failure")
            return real_open(*args, **kwargs)

        with mock.patch.object(h.root, "_open_entry_fd", side_effect=fail_temp_create):
            outcome = h.service.execute(
                Request(
                    "wifi.connect",
                    "apply",
                    serial=SERIAL,
                    security="open",
                    target_ssid=SSID,
                )
            )
        self.assertEqual(outcome.reason, Reason.INTERNAL_ERROR)
        self.assertIsNone(outcome.verified)
        self.assertFalse(outcome.write_dispatched)
        self.assertTrue(outcome.observations["state_commit_failed"])
        self.assertEqual(outcome.observations["pending_intent_count"], 0)
        self.assertIsNone(outcome.pending_intent_id)
        self.assertIsNone(h.service.intents.pending(key))
        self.assertEqual(list(h.root.directory("intents").iterdir()), [])
        self.assertEqual(list(h.root.directory("intent-history").iterdir()), [])
        self.assertEqual(h.transport.mutation_calls(), [])

    def test_post_popen_text_markers_never_archive_without_trusted_terminal(self) -> None:
        cases = (
            ("permission", 0, b"Permission denied\n", True),
            ("connection-failed", 0, b"Connection failed\n", False),
            ("unbound-rc0", 0, b"SUCCESS\n", False),
            ("unbound-nonzero", 1, b"Mixed receipt\n", False),
            ("empty", 0, b"", False),
        )
        for label, returncode, text, permission in cases:
            with self.subTest(case=label):
                h = self.make()
                _prepare_apply(h)
                key = canonical_device_key(SERIAL)
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(
                    ("shell", "cmd", "wifi", "status"),
                    result(ResultStatus.OUTPUT_LIMIT, initiated=True, returncode=0),
                )
                h.transport.on(
                    ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
                    _mutation_receipt(
                        returncode=returncode, stdout=text, permission=permission
                    ),
                )
                outcome = h.service.execute(
                    Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
                )
                self.assertEqual(outcome.reason, Reason.OUTCOME_UNKNOWN)
                self.assertTrue(outcome.write_dispatched)
                self.assertIsNone(outcome.verified)
                self.assertEqual(outcome.verified_scope, "NONE")
                self.assertFalse(outcome.observed_transition)
                pending = h.service.intents.pending(key)
                self.assertIsNotNone(pending)
                self.assertEqual(pending["phase"], "dispatched")
                self.assertIs(pending["write_dispatched"], True)
                self.assertIsNone(pending["verified"])
                self.assertEqual(outcome.pending_intent_id, pending["intent_id"])
                self.assertEqual(outcome.device, pending["original_device"])
                self.assertEqual(list(h.root.directory("intent-history").iterdir()), [])
                self.assertEqual(len(h.transport.mutation_calls()), 1)
                h.close()

    def test_text_marker_cannot_override_trusted_same_invocation_positive(self) -> None:
        h = self.make()
        _prepare_apply(h)
        for text in (
            wifi_status_text(),
            wifi_status_text(),
            wifi_status_text(SSID, ip="10.2.3.4"),
            wifi_status_text(SSID, ip="10.2.3.4"),
        ):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(
                returncode=0,
                stdout=b"Connection failed\nPermission denied\n",
                permission=True,
            ),
        )
        outcome = h.service.execute(
            Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
        )
        self.assertEqual(outcome.reason, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED)
        self.assertIs(outcome.verified, True)
        self.assertIs(outcome.observed_transition, True)
        self.assertIs(outcome.write_dispatched, True)
        self.assertEqual(len(h.service.intents.list_safe()), 0)

    def test_pre_popen_certified_rejection_archives_rejected_but_generic_text_does_not(self) -> None:
        for label, receipt, token in (
            ("certified", "command_bound_rejection", "rejected"),
            ("generic-text-only", None, "aborted"),
        ):
            with self.subTest(case=label):
                h = self.make()
                _prepare_apply(h)
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(
                    ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
                    TransportResult(
                        ResultStatus.NOT_STARTED,
                        initiated=False,
                        authenticated_receipt=receipt,
                        stdout=b"Connection failed: Connection failed\n",
                    ),
                )
                outcome = h.service.execute(
                    Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
                )
                self.assertEqual(outcome.reason, Reason.WRITE_NOT_DISPATCHED)
                self.assertIs(outcome.verified, None)
                self.assertFalse(outcome.write_dispatched)
                self.assertEqual(outcome.observations["pending_intent_count"], 0)
                history = h.root.directory("intent-history") / (
                    f"{outcome.pending_intent_id}.{token}.json"
                )
                self.assertTrue(history.is_file())
                stored = json.loads(history.read_text(encoding="ascii"))
                self.assertEqual(stored["phase"], "armed")
                self.assertIs(stored["write_dispatched"], False)
                self.assertIsNone(stored["verified"])
                self.assertEqual(len(h.transport.mutation_calls()), 1)
                h.close()

    def test_mixed_post_popen_terminal_observation_is_unknown(self) -> None:
        h = self.make()
        _prepare_apply(h)
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(
            ("shell", "cmd", "wifi", "status"),
            ok(wifi_status_text(OTHER_SSID, ip="10.9.9.9")),
        )
        h.transport.on(
            ("shell", "cmd", "wifi", "status"),
            ok(wifi_status_text(enabled=False)),
        )
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(returncode=0, stdout=b"Connection failed\n"),
        )
        outcome = h.service.execute(
            Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
        )
        self.assertEqual(outcome.reason, Reason.OUTCOME_UNKNOWN)
        self.assertIsNone(outcome.verified)
        self.assertTrue(outcome.write_dispatched)
        pending = h.service.intents.pending(canonical_device_key(SERIAL))
        self.assertEqual(pending["phase"], "dispatched")
        self.assertIsNone(pending["verified"])
        self.assertEqual(list(h.root.directory("intent-history").iterdir()), [])

    def test_trusted_negative_receipts_settle_after_observation_and_fact_persist(self) -> None:
        cases = (
            ("permission", 0, "command_bound_permission_refusal", "PERMISSION_DENIED", False, "NONE", "rejected"),
            ("rejected", 1, None, "CONNECT_REJECTED", False, "NONE", "rejected"),
            ("mismatch", 0, None, "VERIFICATION_MISMATCH", False, "ASSOCIATION_AND_USABLE_IP", "mismatch"),
        )
        for label, rc, receipt, reason, verified, scope, token in cases:
            with self.subTest(case=label):
                h = self.make()
                _prepare_apply(h)
                h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
                h.transport.on(
                    ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
                    _mutation_receipt(
                        returncode=rc,
                        stdout=b"opaque text is not used as a verdict\n",
                        receipt=receipt,
                    ),
                )
                outcome = h.service.execute(
                    Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
                )
                self.assertEqual(outcome.reason.value, reason)
                self.assertIs(outcome.verified, verified)
                self.assertEqual(outcome.verified_scope, scope)
                self.assertTrue(outcome.write_dispatched)
                self.assertFalse(outcome.observed_transition)
                self.assertIsNone(h.service.intents.pending(canonical_device_key(SERIAL)))
                history = h.root.directory("intent-history") / (
                    f"{outcome.pending_intent_id}.{token}.json"
                )
                self.assertTrue(history.is_file())
                stored = json.loads(history.read_text(encoding="ascii"))
                self.assertIs(stored["verified"], False)
                self.assertEqual(stored["verified_scope"], scope)
                h.close()

    def test_mark_dispatched_failure_retains_armed_possible_dispatch_and_blocks_replay(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        with mock.patch.object(
            h.service.intents,
            "mark_dispatched",
            side_effect=StateSecurityError("injected fact failure"),
        ):
            outcome = h.service.execute(
                Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
            )
        self.assertEqual(outcome.reason, Reason.OUTCOME_UNKNOWN)
        self.assertTrue(outcome.write_dispatched)
        self.assertIsNone(outcome.verified)
        self.assertTrue(outcome.observations["state_commit_failed"])
        pending = h.service.intents.pending(key)
        self.assertEqual(pending["phase"], "armed")
        self.assertIs(pending["write_dispatched"], False)
        self.assertEqual(outcome.pending_intent_id, pending["intent_id"])
        second = h.service.execute(
            Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
        )
        self.assertEqual(second.reason, Reason.PENDING_INTENT)
        self.assertIsNone(second.verified)
        self.assertFalse(second.write_dispatched)
        self.assertEqual(len(h.transport.mutation_calls()), 1)

    def test_mark_dispatched_error_after_rename_keeps_durable_dispatched_fact(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        real_atomic = h.root.atomic_json

        def commit_then_fail(directory: str, name: str, value: dict[str, object]) -> Path:
            target = real_atomic(directory, name, value)
            if directory == "intents" and value.get("phase") == "dispatched":
                raise StateSecurityError("injected post-rename failure")
            return target

        with mock.patch.object(h.root, "atomic_json", side_effect=commit_then_fail):
            outcome = h.service.execute(
                Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
            )
        self.assertEqual(outcome.reason, Reason.OUTCOME_UNKNOWN)
        self.assertTrue(outcome.write_dispatched)
        self.assertIsNone(outcome.verified)
        pending = h.service.intents.pending(key)
        self.assertEqual(pending["phase"], "dispatched")
        self.assertIs(pending["write_dispatched"], True)
        self.assertEqual(outcome.pending_intent_id, pending["intent_id"])

    def test_internal_exception_after_mark_keeps_dispatched_pending_and_unknown(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        real_samples = h.service._wifi_samples
        sample_calls = {"count": 0}

        def fail_after_write(*args: object, **kwargs: object):
            sample_calls["count"] += 1
            if sample_calls["count"] == 2:
                raise RuntimeError("injected internal observation failure")
            return real_samples(*args, **kwargs)

        with mock.patch.object(h.service, "_wifi_samples", side_effect=fail_after_write):
            outcome = h.service.execute(
                Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
            )
        self.assertEqual(outcome.reason, Reason.OUTCOME_UNKNOWN)
        self.assertTrue(outcome.write_dispatched)
        self.assertIsNone(outcome.verified)
        pending = h.service.intents.pending(key)
        self.assertEqual(pending["phase"], "dispatched")
        self.assertIs(pending["write_dispatched"], True)
        self.assertEqual(outcome.pending_intent_id, pending["intent_id"])
        self.assertEqual(len(h.service.intents.list_safe()), 1)
        self.assertEqual(len(h.transport.mutation_calls()), 1)

    def test_verified_fact_commit_failure_keeps_verified_response_and_pending(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        for text in (
            wifi_status_text(),
            wifi_status_text(),
            wifi_status_text(SSID, ip="10.2.3.4"),
            wifi_status_text(SSID, ip="10.2.3.4"),
        ):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(text))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        with mock.patch.object(
            h.service.intents,
            "record_verification",
            side_effect=StateSecurityError("injected verified commit failure"),
        ):
            outcome = h.service.execute(
                Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
            )
        self.assertEqual(outcome.reason, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED)
        self.assertIs(outcome.verified, True)
        self.assertIs(outcome.observed_transition, True)
        self.assertIs(outcome.write_dispatched, True)
        self.assertTrue(outcome.observations["state_commit_failed"])
        self.assertEqual(outcome.observations["pending_intent_count"], 1)
        pending = h.service.intents.pending(key)
        self.assertEqual(pending["phase"], "dispatched")
        self.assertIsNone(pending["verified"])
        self.assertEqual(outcome.pending_intent_id, pending["intent_id"])
        self.assertEqual(list(h.root.directory("intent-history").iterdir()), [])

    def test_archive_failure_keeps_durable_verified_fact_then_restart_finalizer_archives(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        for status_text in (
            wifi_status_text(),
            wifi_status_text(),
            wifi_status_text(SSID, ip="10.2.3.4"),
            wifi_status_text(SSID, ip="10.2.3.4"),
        ):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(status_text))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        with mock.patch.object(
            h.service.intents,
            "archive",
            side_effect=StateSecurityError("injected archive failure"),
        ):
            outcome = h.service.execute(
                Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
            )
        self.assertEqual(outcome.reason, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED)
        self.assertIs(outcome.verified, True)
        self.assertTrue(outcome.observations["state_commit_failed"])
        pending = h.service.intents.pending(key)
        self.assertEqual(pending["phase"], "dispatched")
        self.assertIs(pending["verified"], True)
        self.assertIs(pending["observed_transition"], True)
        self.assertEqual(pending["verified_scope"], "ASSOCIATION_AND_USABLE_IP")
        restarted_transport = FakeTransport()
        restarted = _restarted_service(h, restarted_transport)
        final = restarted.execute(
            Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=OTHER_SSID)
        )
        self.assertEqual(final.reason, Reason.INTENT_VERIFIED_SATISFIED)
        self.assertIs(final.verified, True)
        self.assertEqual(final.verified_scope, "ASSOCIATION_AND_USABLE_IP")
        self.assertFalse(final.write_dispatched)
        self.assertFalse(final.observed_transition)
        self.assertIsNone(restarted.intents.pending(key))
        self.assertEqual(restarted_transport.device_calls, [])
        self.assertEqual(restarted_transport.mutation_calls(), [])
        self.assertEqual(len(h.transport.mutation_calls()), 1)
        history = h.root.directory("intent-history") / f"{outcome.pending_intent_id}.verified.json"
        self.assertTrue(history.is_file())

    def test_archive_error_after_rename_retains_verified_pending_as_uncertain(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        for status_text in (
            wifi_status_text(),
            wifi_status_text(),
            wifi_status_text(SSID, ip="10.2.3.4"),
            wifi_status_text(SSID, ip="10.2.3.4"),
        ):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(status_text))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        def rename_then_fail(directory: str, name: str) -> None:
            if directory == "intent-history" and name.endswith(".verified.json"):
                raise StateSecurityError("injected after-rename archive failure")

        with mock.patch(
            "adbflow.state._after_state_replace_os", side_effect=rename_then_fail
        ):
            outcome = h.service.execute(
                Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
            )
        self.assertEqual(outcome.reason, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED)
        self.assertIs(outcome.verified, True)
        self.assertTrue(outcome.observations["state_commit_failed"])
        self.assertEqual(outcome.observations["pending_intent_count"], 1)
        pending = h.service.intents.pending(key)
        self.assertIsNotNone(pending)
        self.assertIs(pending["verified"], True)
        self.assertIs(pending["observed_transition"], True)
        self.assertEqual(pending["intent_id"], outcome.pending_intent_id)
        self.assertFalse(
            (h.root.directory("intent-history") / f"{outcome.pending_intent_id}.verified.json").exists()
        )

    def test_lock_release_exception_only_adds_cleanup_diagnostics(self) -> None:
        h = self.make()
        _prepare_apply(h)
        for status_text in (
            wifi_status_text(),
            wifi_status_text(),
            wifi_status_text(SSID, ip="10.2.3.4"),
            wifi_status_text(SSID, ip="10.2.3.4"),
        ):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(status_text))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        real_release = ExclusiveDeviceLock.release

        def release_then_fail(lock: ExclusiveDeviceLock) -> None:
            real_release(lock)
            raise LockInfrastructureError("injected cleanup failure")

        with mock.patch.object(ExclusiveDeviceLock, "release", new=release_then_fail):
            outcome = h.service.execute(
                Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
            )
        self.assertEqual(outcome.reason, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED)
        self.assertIs(outcome.verified, True)
        self.assertIs(outcome.observed_transition, True)
        self.assertTrue(outcome.write_dispatched)
        self.assertTrue(outcome.observations["lock_release_failed"])
        self.assertTrue(outcome.observations["lock_ownership_lost"])
        with h.service.locks.acquire(SERIAL):
            pass
        self.assertIsNone(h.service.intents.pending(canonical_device_key(SERIAL)))

    def test_optional_serialization_failure_drops_only_presentation_fields(self) -> None:
        h = self.make()
        _prepare_apply(h)
        for status_text in (
            wifi_status_text(),
            wifi_status_text(),
            wifi_status_text(SSID, ip="10.2.3.4"),
            wifi_status_text(SSID, ip="10.2.3.4"),
        ):
            h.transport.on(("shell", "cmd", "wifi", "status"), ok(status_text))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(),
        )
        real_serialize = serialize_envelope

        def fail_optional(envelope: dict[str, object]) -> str:
            if envelope["observations"] or envelope["data"]:
                raise TypeError("injected optional serialization failure")
            return real_serialize(envelope)

        with mock.patch("adbflow.cli.serialize_envelope", side_effect=fail_optional):
            rc, envelope, _stdout, _stderr = h.cli(
                ["wifi", "connect", "--serial", SERIAL, "--security", "open", "--mode", "apply", "--ssid-stdin"],
                stdin_text=SSID + "\n",
            )
        self.assertEqual(rc, 0)
        self.assertEqual(envelope["state"], "PASS")
        self.assertEqual(envelope["reason_code"], "WIFI_ASSOCIATION_AND_IP_OBSERVED")
        self.assertIs(envelope["verified"], True)
        self.assertIs(envelope["observed_transition"], True)
        self.assertIs(envelope["write_dispatched"], True)
        self.assertIsNotNone(envelope["pending_intent_id"])
        self.assertEqual(envelope["observations"], {})
        self.assertEqual(envelope["data"], {})


class OptionARecoveryTests(unittest.TestCase):
    def make(self):
        h = make_harness()
        self.addCleanup(h.close)
        return h

    def test_restart_and_other_target_satisfied_never_finalize_original_pending(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            _mutation_receipt(status=ResultStatus.TIMEOUT, returncode=None, stdout=b""),
        )
        first = h.service.execute(
            Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
        )
        self.assertEqual(first.reason, Reason.OUTCOME_UNKNOWN)
        original = h.service.intents.pending(key)
        self.assertIsNotNone(original)
        h.store.approve_open(SERIAL, OTHER_SSID, "lab-approved-b", h.clock.now())
        restarted_transport = FakeTransport()
        identity_responses(restarted_transport)
        restarted_transport.always(
            ("shell", "cmd", "wifi", "status"),
            ok(wifi_status_text(OTHER_SSID, ip="10.8.8.8")),
        )
        restarted = _restarted_service(h, restarted_transport)
        recovered = restarted.execute(
            Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=OTHER_SSID)
        )
        self.assertEqual(recovered.reason, Reason.PENDING_INTENT)
        self.assertIsNone(recovered.verified)
        self.assertEqual(recovered.verified_scope, "NONE")
        self.assertFalse(recovered.write_dispatched)
        self.assertEqual(recovered.pending_intent_id, original["intent_id"])
        self.assertEqual(recovered.device, original["original_device"])
        listed = [call for call in restarted_transport.device_calls if "cmd" in call and "status" in call]
        self.assertEqual(len(listed), 2)
        self.assertEqual(restarted.intents.pending(key), original)
        self.assertEqual(list(h.root.directory("intent-history").iterdir()), [])

        second_connect = restarted.execute(
            Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=OTHER_SSID)
        )
        self.assertEqual(second_connect.reason, Reason.PENDING_INTENT)
        self.assertIsNone(second_connect.verified)
        self.assertEqual(second_connect.pending_intent_id, original["intent_id"])
        self.assertEqual(restarted_transport.mutation_calls(), [])
        self.assertEqual(len(h.transport.mutation_calls()), 1)
        self.assertEqual(restarted.intents.pending(key), original)

    def test_recovered_armed_intent_stays_unknown_even_when_same_target_is_satisfied(self) -> None:
        h = self.make()
        _prepare_apply(h)
        key = canonical_device_key(SERIAL)
        h.transport.always(("shell", "cmd", "wifi", "status"), ok(wifi_status_text()))
        h.transport.on(
            ("shell", "cmd", "wifi", "connect-network", SSID, "open"),
            mock.Mock(side_effect=RuntimeError("adapter failure before a result")),
        )
        outcome = h.service.execute(
            Request("wifi.connect", "apply", serial=SERIAL, security="open", target_ssid=SSID)
        )
        self.assertEqual(outcome.reason, Reason.OUTCOME_UNKNOWN)
        self.assertTrue(outcome.write_dispatched)
        armed = h.service.intents.pending(key)
        self.assertEqual(armed["phase"], "armed")
        restarted_transport = FakeTransport()
        identity_responses(restarted_transport)
        restarted_transport.always(
            ("shell", "cmd", "wifi", "status"),
            ok(wifi_status_text(SSID, ip="10.2.3.4")),
        )
        restarted = _restarted_service(h, restarted_transport)
        recovered = restarted.execute(
            Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=SSID)
        )
        self.assertEqual(recovered.reason, Reason.PENDING_INTENT)
        self.assertIsNone(recovered.verified)
        self.assertEqual(restarted.intents.pending(key), armed)
        self.assertEqual(restarted_transport.mutation_calls(), [])

    def test_durable_verified_true_is_the_only_cross_restart_finalizer(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        record = h.service.intents.arm(
            key, h.clock.now(), h.service._base_device(SERIAL)
        )
        h.service.intents.mark_dispatched(record, updated_at=h.clock.now())
        h.service.intents.record_verification(
            record,
            verified=True,
            observed_transition=True,
            verified_scope="ASSOCIATION_AND_USABLE_IP",
            updated_at=h.clock.now(),
        )
        restarted_transport = FakeTransport()
        restarted = _restarted_service(h, restarted_transport)
        outcome = restarted.execute(
            Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=OTHER_SSID)
        )
        self.assertEqual(outcome.reason, Reason.INTENT_VERIFIED_SATISFIED)
        self.assertIs(outcome.verified, True)
        self.assertEqual(outcome.verified_scope, "ASSOCIATION_AND_USABLE_IP")
        self.assertFalse(outcome.write_dispatched)
        self.assertFalse(outcome.observed_transition)
        self.assertEqual(outcome.pending_intent_id, record["intent_id"])
        self.assertIsNone(restarted.intents.pending(key))
        self.assertEqual(restarted_transport.device_calls, [])
        self.assertEqual(restarted_transport.mutation_calls(), [])
        self.assertTrue(
            (h.root.directory("intent-history") / f"{record['intent_id']}.verified.json").is_file()
        )

    def test_different_canonical_device_does_not_touch_other_pending(self) -> None:
        h = self.make()
        other_key = canonical_device_key(OTHER_SERIAL)
        other = h.service.intents.arm(other_key, h.clock.now())
        outcome = h.service.execute(
            Request("wifi.recover", "read_only", serial=SERIAL, target_ssid=SSID)
        )
        self.assertEqual(outcome.reason, Reason.NO_PENDING_INTENT)
        self.assertIs(outcome.verified, False)
        self.assertEqual(outcome.verified_scope, "LOCAL_INTENT_METADATA")
        self.assertEqual(h.service.intents.pending(other_key), other)
        self.assertEqual(h.transport.device_calls, [])


class LocalDispositionTests(unittest.TestCase):
    def make(self):
        h = make_harness()
        self.addCleanup(h.close)
        return h

    def _prepare_pending(
        self, h: object, *, dispatched: bool, verified: bool | None, scope: str, transition: bool = False
    ) -> dict[str, object]:
        key = canonical_device_key(SERIAL)
        record = h.service.intents.arm(key, h.clock.now(), h.service._base_device(SERIAL))
        if dispatched:
            h.service.intents.mark_dispatched(record, updated_at=h.clock.now())
            if verified is not None:
                h.service.intents.record_verification(
                    record,
                    verified=verified,
                    observed_transition=transition,
                    verified_scope=scope,
                    updated_at=h.clock.now(),
                )
        return copy.deepcopy(record)

    def _set_auth_state(self, h: object, state: str) -> bytes | None:
        key = canonical_device_key(SERIAL)
        auth_path = h.root.directory("auth") / f"{key}.json"
        if state == "expired":
            h.store.register(
                serial=SERIAL,
                alias="lab-a",
                ttl_minutes=1,
                purpose="phase1-acceptance",
                actions=["check", "wifi_status", "wifi_open_apply", "wifi_protected_verify", "wifi_recover", "google_guide", "google_verify"],
                observed_inventory={"model": "LabModel", "product": "LabProduct", "device": "labdev"},
                now=h.clock.now(),
            )
            h.clock.advance(120)
        elif state == "revoked":
            h.store.revoke(SERIAL, h.clock.now())
        elif state in ("offline", "unreachable"):
            h.transport.verify_trust_error = RuntimeError("device transport unavailable")
        return auth_path.read_bytes() if auth_path.exists() else None

    def test_local_disposition_ignores_offline_expired_revoked_active_unreachable(self) -> None:
        cases = (
            ("offline", False, None, "NONE", False),
            ("expired", True, False, "NONE", False),
            ("revoked", True, False, "ASSOCIATION_AND_USABLE_IP", False),
            ("active", True, True, "ASSOCIATION_AND_USABLE_IP", True),
            ("unreachable", False, None, "NONE", False),
        )
        for auth_state, dispatched, verified, scope, transition in cases:
            with self.subTest(auth_state=auth_state):
                h = self.make()
                original = self._prepare_pending(
                    h,
                    dispatched=dispatched,
                    verified=verified,
                    scope=scope,
                    transition=transition,
                )
                auth_before = self._set_auth_state(h, auth_state)
                outcome = h.service.execute(
                    Request(
                        "intent.dispose",
                        "local_mutation",
                        serial=SERIAL,
                        intent_id=original["intent_id"],
                        confirm_local_disposition=True,
                    )
                )
                envelope = outcome.envelope()
                self.assertEqual(envelope["state"], "PASS")
                self.assertEqual(envelope["reason_code"], "LOCAL_DISPOSITION_RECORDED")
                self.assertIsNone(envelope["verified"])
                self.assertEqual(envelope["verified_scope"], "LOCAL_INTENT_METADATA")
                self.assertFalse(envelope["write_dispatched"])
                self.assertFalse(envelope["observed_transition"])
                self.assertEqual(envelope["pending_intent_id"], original["intent_id"])
                self.assertEqual(envelope["observations"]["transport_calls"], 0)
                self.assertEqual(envelope["observations"]["device_read_calls"], 0)
                self.assertEqual(envelope["observations"]["write_start_calls"], 0)
                self.assertFalse(envelope["observations"]["authorization_check_performed"])
                self.assertTrue(envelope["observations"]["local_disposition_confirmed"])
                self.assertEqual(h.transport.calls, [])
                self.assertEqual(h.transport.verify_count, 0)
                audit = outcome.data["dispositions"][0]
                self.assertEqual(audit["original_pending"], original)
                self.assertEqual(
                    audit["original_pending_canonical_sha256"],
                    canonical_digest(original),
                )
                self.assertIs(
                    audit["local_disposition"]["original_write_dispatched"],
                    original["write_dispatched"],
                )
                self.assertIs(
                    audit["local_disposition"]["original_verified"],
                    original["verified"],
                )
                self.assertFalse(audit["local_disposition"]["authorization_revived"])
                serialized = json.dumps(audit, ensure_ascii=True)
                self.assertNotIn(SERIAL, serialized)
                self.assertNotIn(SSID, serialized)
                key = canonical_device_key(SERIAL)
                self.assertIsNone(h.service.intents.pending(key))
                history = h.root.directory("intent-history") / (
                    f"{original['intent_id']}.local-disposition-recorded.json"
                )
                self.assertTrue(history.is_file())
                auth_path = h.root.directory("auth") / f"{key}.json"
                self.assertEqual(
                    auth_path.read_bytes() if auth_path.exists() else None,
                    auth_before,
                )
                h.close()

    def test_bad_uuid_and_path_shapes_are_global_rejections_without_state_or_echo(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        original = self._prepare_pending(
            h, dispatched=True, verified=None, scope="NONE"
        )
        valid = original["intent_id"]
        invalid_ids = (
            valid.upper(),
            "{" + valid + "}",
            valid.replace("-", "", 1),
            valid + "-1",
            valid[:14] + "1" + valid[15:],
            valid[:19] + "c" + valid[20:],
            valid + ".json",
            valid + "/..",
            valid + ":stream",
            "../" + valid,
            "/" + valid,
            "C:\\" + valid,
            valid + "%00",
        )

        def snapshot() -> dict[str, bytes]:
            return {
                str(path.relative_to(h.temp.name)): path.read_bytes()
                for path in Path(h.temp.name).rglob("*")
                if path.is_file()
            }

        before = snapshot()
        calls_before = list(h.transport.calls)
        for bad in invalid_ids:
            with self.subTest(intent_id=bad):
                rc, envelope, stdout, stderr = h.cli(
                    [
                        "intent",
                        "dispose",
                        "--serial",
                        SERIAL,
                        "--intent-id",
                        bad,
                        "--confirm-local-disposition",
                    ]
                )
                self.assertEqual(rc, 40)
                self.assertEqual(envelope["operation"], "invalid_request")
                self.assertEqual(envelope["mode"], "invalid_request")
                self.assertEqual(envelope["reason_code"], "INVALID_REQUEST")
                self.assertIsNone(envelope["verified"])
                self.assertIsNone(envelope["pending_intent_id"])
                self.assertEqual(envelope["observations"], {})
                self.assertEqual(envelope["data"], {})
                self.assertEqual(stderr, "")
                if bad not in (valid.upper(), "{" + valid + "}", valid[:-1] + "c"):
                    self.assertNotIn(bad, stdout)
        rc, envelope, _stdout, _stderr = h.cli(
            [
                "intent",
                "dispose",
                "--serial",
                SERIAL,
                "--intent-id",
                valid,
                "--confirm-local-disposition",
                "true",
            ]
        )
        self.assertEqual((rc, envelope["reason_code"]), (40, "INVALID_REQUEST"))
        self.assertEqual(snapshot(), before)
        self.assertEqual(h.transport.calls, calls_before)
        self.assertEqual(h.service.intents.pending(key), original)

    def test_journal_creation_survives_clear_failure_and_is_reconciled_idempotently(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        original = self._prepare_pending(
            h, dispatched=True, verified=None, scope="NONE"
        )
        with mock.patch.object(
            h.root,
            "remove_file",
            side_effect=StateSecurityError("injected clear failure"),
        ):
            outcome = h.service.execute(
                Request(
                    "intent.dispose",
                    "local_mutation",
                    serial=SERIAL,
                    intent_id=original["intent_id"],
                    confirm_local_disposition=True,
                )
            )
        self.assertEqual(outcome.reason, Reason.INTERNAL_ERROR)
        self.assertIsNone(outcome.verified)
        self.assertTrue(outcome.observations["state_commit_failed"])
        audit_path = h.root.directory("intent-history") / (
            f"{original['intent_id']}.local-disposition-recorded.json"
        )
        active_path = h.root.directory("intents") / f"{key}.json"
        self.assertTrue(audit_path.is_file())
        self.assertTrue(active_path.is_file())
        self.assertIsNone(h.service.intents.pending(key))
        self.assertFalse(active_path.exists())
        self.assertTrue(audit_path.is_file())
        audit = json.loads(audit_path.read_text(encoding="ascii"))
        self.assertEqual(audit["original_pending"], original)
        listed = h.service.execute(Request("intent.list", "local_read_only"))
        self.assertEqual(listed.reason, Reason.INTENT_LISTED)
        self.assertEqual(listed.data["intents"], [])

    def test_journal_failure_before_commit_leaves_active_pending_unchanged(self) -> None:
        h = self.make()
        key = canonical_device_key(SERIAL)
        original = self._prepare_pending(
            h, dispatched=True, verified=False, scope="NONE"
        )
        with mock.patch.object(
            h.root,
            "atomic_bytes_new",
            side_effect=StateSecurityError("injected journal failure"),
        ):
            outcome = h.service.execute(
                Request(
                    "intent.dispose",
                    "local_mutation",
                    serial=SERIAL,
                    intent_id=original["intent_id"],
                    confirm_local_disposition=True,
                )
            )
        self.assertEqual(outcome.reason, Reason.INTERNAL_ERROR)
        self.assertIsNone(outcome.verified)
        self.assertEqual(h.service.intents.pending(key), original)
        self.assertEqual(list(h.root.directory("intent-history").iterdir()), [])


class PathAndLockFailureTests(unittest.TestCase):
    @staticmethod
    def _link_directory(link: Path, target: Path) -> None:
        if os.name == "nt":
            completed = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
            if completed.returncode != 0:
                raise RuntimeError("junction fixture unavailable")
        else:
            link.symlink_to(target, target_is_directory=True)

    @staticmethod
    def _remove_directory_link(link: Path) -> None:
        if link.exists() or link.is_symlink():
            if os.name == "nt" and link.is_dir():
                os.rmdir(link)
            else:
                link.unlink()

    def test_invalid_intent_identifiers_never_become_history_paths(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-bl02-path-") as temp:
            root = SecureStateRoot(Path(temp) / "state")
            store = IntentStore(root)
            key = canonical_device_key(SERIAL)
            record = store.arm(key, make_clock_now(), AdbFlowService._base_device(SERIAL))
            for bad in (
                record["intent_id"].upper(),
                "../" + record["intent_id"],
                record["intent_id"] + "/outside",
                record["intent_id"] + ".json",
                "/" + record["intent_id"],
                "C:\\" + record["intent_id"],
                record["intent_id"] + ":stream",
            ):
                with self.subTest(intent_id=bad):
                    with self.assertRaises(StateSecurityError) as caught:
                        store._history_filename(bad, "verified")
                    self.assertEqual(str(caught.exception), "history identifier")
                    self.assertNotIn(bad, str(caught.exception))
            with self.assertRaises(StateSecurityError) as caught:
                store._history_filename(record["intent_id"], "../verified")
            self.assertEqual(str(caught.exception), "history identifier")
            self.assertEqual(store.pending(key), record)
            self.assertEqual(list(root.directory("intent-history").iterdir()), [])

    def test_reparse_target_in_history_never_receives_bytes_outside_root(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-bl02-reparse-") as temp:
            base = Path(temp)
            root = SecureStateRoot(base / "state")
            outside = base / "outside"
            outside.mkdir()
            name = f"{uuid4()}.verified.json"
            link = root.directory("intent-history") / name
            self._link_directory(link, outside)
            try:
                with self.assertRaises(StateSecurityError) as caught:
                    root.atomic_bytes_new("intent-history", name, b"{\"sentinel\":true}")
                self.assertEqual(str(caught.exception), "link or reparse")
                self.assertEqual(list(outside.iterdir()), [])
            finally:
                self._remove_directory_link(link)

    def test_canonical_lock_rejects_stale_reparse_entry_before_acquire(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-bl02-lock-link-") as temp:
            base = Path(temp)
            root = SecureStateRoot(base / "state")
            outside = base / "outside"
            outside.mkdir()
            key = canonical_device_key(SERIAL)
            link = root.directory("locks") / f"{key}.lock"
            self._link_directory(link, outside)
            try:
                manager = CanonicalLockManager(root)
                with self.assertRaises(StateSecurityError) as caught:
                    manager.acquire(SERIAL)
                self.assertEqual(str(caught.exception), "link or reparse")
                self.assertEqual(list(outside.iterdir()), [])
            finally:
                self._remove_directory_link(link)

    def test_swap_to_reparse_after_replacement_is_rejected_without_outside_write(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adbflow-bl02-swap-") as temp:
            base = Path(temp)
            root = SecureStateRoot(base / "state")
            outside = base / "outside"
            outside.mkdir()
            sentinel = outside / "keep.txt"
            sentinel.write_bytes(b"outside-sentinel")
            key = canonical_device_key(SERIAL)
            target = root.directory("intents") / f"{key}.json"
            injected = {"value": False}

            def replace_then_swap(directory: str, name: str) -> None:
                if directory == "intents" and name == target.name:
                    destination = root.directory(directory) / name
                    os.unlink(destination)
                    self._link_directory(destination, outside)
                    injected["value"] = True

            record = AdbFlowService._base_device(SERIAL)
            with mock.patch(
                "adbflow.state._after_state_replace_os", side_effect=replace_then_swap
            ):
                with self.assertRaises(StateSecurityError) as caught:
                    root.atomic_json("intents", target.name, {"device": record})
            try:
                self.assertTrue(injected["value"])
                self.assertEqual(str(caught.exception), "link or reparse")
                self.assertNotIn(str(outside), str(caught.exception))
                self.assertEqual(sentinel.read_bytes(), b"outside-sentinel")
                self.assertEqual(sorted(path.name for path in outside.iterdir()), ["keep.txt"])
            finally:
                self._remove_directory_link(target)

    def test_close_handle_failure_keeps_process_ownership_fail_closed(self) -> None:
        process_lock = threading.Lock()
        process_lock.acquire()

        class FailingOsLock:
            @staticmethod
            def release(_handle: _OsHandle) -> None:
                raise OSError("injected CloseHandle failure")

        class Manager:
            _os_lock = FailingOsLock()

        lock = ExclusiveDeviceLock(
            Manager(),  # type: ignore[arg-type]
            "a" * 64,
            process_lock,
            _OsHandle(1),
        )
        try:
            lock.assert_owned()
            with self.assertRaises(LockInfrastructureError):
                lock.release()
            self.assertTrue(process_lock.locked())
            with self.assertRaises(LockInfrastructureError):
                lock.assert_owned()
            with self.assertRaises(LockInfrastructureError):
                lock.release()
        finally:
            if process_lock.locked():
                process_lock.release()


def make_clock_now():
    from datetime import datetime, timezone

    return datetime(2026, 12, 28, 8, 0, tzinfo=timezone.utc)


if __name__ == "__main__":
    unittest.main()
