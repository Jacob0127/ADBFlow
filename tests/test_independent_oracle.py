from __future__ import annotations

import copy
import io
import json
import unittest
from collections.abc import Mapping, Sequence
from enum import Enum
from types import SimpleNamespace
from pathlib import Path

from adbflow.contracts import CONTRACT, Outcome, Reason, Request
from adbflow.intents import IntentStore
from adbflow.redaction import canonical_device_key
from adbflow.runtime_contract import (
    _MAX_CONTAINER_DEPTH, _UNSAFE_CONTAINER, _materialize_safe_containers, validated_envelope,
)
from adbflow.state import StateSecurityError
from tests.helpers import (
    SERIAL, SSID, conflict_responses, identity_responses, make_harness, ok, pending_device,
)
from tests.validators import validate_envelope, validate_outcome
import tests.validators as independent_validators


HOST_VERSION = "Android Debug Bridge version 1.0.41\nVersion 37.0.3-16887417\n"


class IndependentOutcomeDeepOracleTests(unittest.TestCase):
    def inventory_outcome(self):
        h = make_harness()
        self.addCleanup(h.close)
        h.transport.always("version", ok(HOST_VERSION))
        h.transport.always("devices -l", ok(
            f"List of devices attached\n{SERIAL}\tdevice usb:1-1 product:LabProduct model:LabModel device:labdev\n"
        ))
        outcome = h.service.execute(Request("inventory", "read_only"))
        envelope = outcome.envelope()
        validate_outcome(outcome, envelope)
        return outcome, envelope

    def assert_oracle_rejects(self, outcome, envelope) -> None:
        with self.assertRaises(AssertionError):
            validate_outcome(outcome, envelope)
        production = outcome.envelope()
        validate_envelope(production)
        assert production["reason_code"] == "INTERNAL_ERROR"

    def test_oracle_rejects_raw_alias_mask_and_state_forgery(self) -> None:
        original, envelope = self.inventory_outcome()
        forged_device = copy.deepcopy(original)
        forged_device.device = {
            "alias": SERIAL, "masked_serial": SERIAL, "transport": "usb",
            "model": "LabModel", "identity_verified": False,
        }
        self.assert_oracle_rejects(forged_device, envelope)
        self.assertEqual(forged_device.envelope()["reason_code"], "INTERNAL_ERROR")

        forged_item = copy.deepcopy(original)
        forged_item.data["items"][0]["alias"] = SERIAL
        forged_item.data["items"][0]["masked_serial"] = SERIAL
        self.assert_oracle_rejects(forged_item, envelope)
        self.assertEqual(forged_item.envelope()["reason_code"], "INTERNAL_ERROR")

        forged_state = copy.deepcopy(original)
        forged_state.reason = Reason.WIFI_DISABLED
        self.assert_oracle_rejects(forged_state, envelope)
        self.assertEqual(forged_state.envelope()["reason_code"], "INTERNAL_ERROR")

    def test_oracle_rejects_request_observation_type_and_enum_forgery(self) -> None:
        original, envelope = self.inventory_outcome()
        forged_request = copy.deepcopy(original)
        forged_request.request_id = "raw-request-id"
        self.assert_oracle_rejects(forged_request, envelope)
        self.assertEqual(forged_request.envelope()["reason_code"], "INTERNAL_ERROR")

        forged_observation = copy.deepcopy(original)
        forged_observation.observations["raw_serial"] = SERIAL
        with self.assertRaises(AssertionError):
            validate_outcome(forged_observation, envelope)

        forged_type = copy.deepcopy(original)
        forged_type.observations["transport_calls"] = "not-an-integer"
        with self.assertRaises(AssertionError):
            validate_outcome(forged_type, envelope)

        forged_data = copy.deepcopy(original)
        forged_data.data["items"][0]["state"] = "pretend-device"
        self.assert_oracle_rejects(forged_data, envelope)
        self.assertEqual(forged_data.envelope()["reason_code"], "INTERNAL_ERROR")

        forged_observed_at = copy.deepcopy(original)
        forged_observed_at.observed_at = "not-a-time"
        with self.assertRaises(AssertionError):
            validate_outcome(forged_observed_at, envelope)

    def test_oracle_rejects_pending_transition_unsafe_model_and_usb_state_contradictions(self) -> None:
        original, envelope = self.inventory_outcome()
        forged_inventory = copy.deepcopy(envelope)
        forged_inventory["data"]["items"][0]["state"] = "offline"
        forged_inventory["data"]["items"][0]["usb_eligible"] = True
        with self.assertRaises(AssertionError):
            validate_envelope(forged_inventory)
        raw_inventory = copy.deepcopy(original)
        raw_inventory.data["items"][0]["state"] = "offline"
        raw_inventory.data["items"][0]["usb_eligible"] = True
        self.assert_oracle_rejects(raw_inventory, envelope)

        unsafe_model = copy.deepcopy(original)
        unsafe_model.data["items"][0]["model"] = SERIAL
        self.assert_oracle_rejects(unsafe_model, envelope)

        h = make_harness()
        self.addCleanup(h.close)
        IntentStore(h.root).arm(canonical_device_key(SERIAL), h.clock.now(), pending_device(h))
        valid_raw = h.service.execute(Request("intent.list", "local_read_only"))
        valid_envelope = valid_raw.envelope()
        forged_raw = copy.deepcopy(valid_raw)
        forged_raw.data["intents"][0]["observed_transition"] = True
        self.assert_oracle_rejects(forged_raw, valid_envelope)
        forged_envelope = copy.deepcopy(valid_envelope)
        forged_envelope["data"]["intents"][0]["observed_transition"] = True
        with self.assertRaises(AssertionError):
            validate_envelope(forged_envelope)

    def test_tampered_pending_model_is_fail_closed_and_never_projected(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        key = canonical_device_key(SERIAL)
        record = IntentStore(h.root).arm(key, h.clock.now(), pending_device(h))
        path = h.root.directory("intents") / f"{key}.json"
        stored = json.loads(path.read_text(encoding="ascii"))
        stored["original_device"]["model"] = SERIAL
        path.write_text(json.dumps(stored), encoding="ascii")
        outcome = h.service.execute(Request("intent.list", "local_read_only"))
        envelope = outcome.envelope()
        validate_envelope(envelope)
        self.assertEqual(envelope["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(envelope["verified"])
        self.assertNotIn(SERIAL, json.dumps(envelope))
        self.assertEqual(record["intent_id"], stored["intent_id"])

    def test_realistic_raw_models_are_rejected_in_active_history_and_double_forgery(self) -> None:
        for raw_model in ("R5CR20ABCDE", "490154203237518", "HomeWiFi-5G", "SM-S928B"):
            with self.subTest(raw_model=raw_model):
                h = make_harness()
                self.addCleanup(h.close)
                key = canonical_device_key(SERIAL)
                record = IntentStore(h.root).arm(key, h.clock.now(), pending_device(h))
                valid = h.service.execute(Request("intent.list", "local_read_only"))
                valid_envelope = valid.envelope()
                validate_outcome(valid, valid_envelope)
                self.assertRegex(record["original_device"]["model"], r"^m-[0-9a-f]{32}$")
                self.assertNotIn("LabModel", json.dumps(valid_envelope))

                forged_raw = copy.deepcopy(valid)
                forged_envelope = copy.deepcopy(valid_envelope)
                forged_raw.data["intents"][0]["original_device"]["model"] = raw_model
                forged_envelope["data"]["intents"][0]["original_device"]["model"] = raw_model
                with self.assertRaises(AssertionError):
                    validate_outcome(forged_raw, forged_envelope)
                production = forged_raw.envelope()
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(production["verified"])
                self.assertNotIn(raw_model, json.dumps(production))

                path = h.root.directory("intents") / f"{key}.json"
                stored = json.loads(path.read_text(encoding="ascii"))
                stored["original_device"]["model"] = raw_model
                path.write_text(json.dumps(stored), encoding="ascii")
                rc, blocked, raw_bytes, stderr = h.cli(["intent", "list"])
                validate_envelope(blocked)
                self.assertEqual(rc, 30)
                self.assertEqual(blocked["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(blocked["verified"])
                self.assertTrue(blocked["observations"]["state_commit_failed"])
                self.assertNotIn(raw_model, raw_bytes)
                self.assertEqual(stderr, "")

    def test_wrong_well_formed_model_tag_and_tampered_disposition_history_fail_closed(self) -> None:
        for source in ("active", "history"):
            with self.subTest(source=source):
                h = make_harness()
                self.addCleanup(h.close)
                key = canonical_device_key(SERIAL)
                record = IntentStore(h.root).arm(key, h.clock.now(), pending_device(h))
                wrong_tag = "m-" + ("f" if source == "active" else "e") * 32
                if source == "active":
                    path = h.root.directory("intents") / f"{key}.json"
                else:
                    disposed = h.service.execute(Request(
                        "intent.dispose", "local_mutation", serial=SERIAL,
                        intent_id=record["intent_id"], confirm_local_disposition=True,
                    ))
                    validate_outcome(disposed, disposed.envelope())
                    self.assertEqual(disposed.envelope()["reason_code"], "LOCAL_DISPOSITION_RECORDED")
                    path = h.root.directory("intent-history") / f"{record['intent_id']}.local-disposition-recorded.json"
                    audit = json.loads(path.read_text(encoding="ascii"))
                    audit["original_pending"]["original_device"]["model"] = wrong_tag
                    # Keep the canonical digest consistent with the forged nested
                    # record so the provenance check is what rejects it.
                    import hashlib
                    canonical = json.dumps(
                        audit["original_pending"], ensure_ascii=False, sort_keys=True, separators=(",", ":")
                    ).encode("utf-8")
                    audit["original_pending_canonical_sha256"] = hashlib.sha256(canonical).hexdigest()
                    path.write_text(json.dumps(audit), encoding="ascii")
                if source == "active":
                    stored = json.loads(path.read_text(encoding="ascii"))
                    stored["original_device"]["model"] = wrong_tag
                    path.write_text(json.dumps(stored), encoding="ascii")
                outcome = h.service.execute(Request("intent.list", "local_read_only"))
                envelope = outcome.envelope()
                validate_envelope(envelope)
                self.assertEqual(envelope["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(envelope["verified"])
                self.assertTrue(envelope["observations"]["state_commit_failed"])
                self.assertEqual(envelope["data"], {})

    def test_legal_safe_oem_model_is_trusted_live_but_pending_projection_is_opaque(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        model = "Pixel 9 Pro"
        h.store.register(
            serial=SERIAL, alias="lab-a", ttl_minutes=120, purpose="phase1-acceptance",
            actions=["check", "wifi_status", "wifi_open_apply", "wifi_protected_verify", "wifi_recover", "google_guide", "google_verify"],
            observed_inventory={"model": model, "product": model, "device": model},
            now=h.clock.now(),
        )
        identity_responses(h.transport, model=model, product=model, device=model)
        check = h.service.execute(Request("check", "read_only", serial=SERIAL))
        check_envelope = check.envelope()
        validate_outcome(check, check_envelope)
        self.assertEqual(check_envelope["reason_code"], "DEVICE_BASELINE_VERIFIED")
        self.assertEqual(check_envelope["device"]["model"], model)

        record = h.store.raw_lookup(SERIAL)
        device = {
            "device_ref": record["device_ref"], "alias": record["alias"], "masked_serial": record["masked_serial"],
            "transport": "usb", "model": model, "identity_verified": True,
        }
        key = canonical_device_key(SERIAL)
        with self.assertRaises(StateSecurityError):
            IntentStore(h.root).arm(key, h.clock.now(), device)
        with h.service.locks.acquire(SERIAL) as lock:
            pending = IntentStore(h.root).arm(
                key, h.clock.now(), device, lock=lock, trusted_model_origin=True,
            )
        self.assertRegex(pending["original_device"]["model"], r"^m-[0-9a-f]{32}$")
        self.assertNotIn(model, json.dumps(pending))
        listed = h.service.execute(Request("intent.list", "local_read_only"))
        listed_envelope = listed.envelope()
        validate_outcome(listed, listed_envelope)
        self.assertEqual(listed_envelope["reason_code"], "INTENT_LISTED")
        self.assertNotIn(model, json.dumps(listed_envelope))
        self.assertEqual(listed_envelope["data"]["intents"], [pending])

    def test_approved_open_refs_and_all_array_elements_require_exact_json_types(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        h.store.approve_open(SERIAL, SSID, "lab-approved", h.clock.now())
        original = h.service.execute(Request("auth.list", "local_read_only"))
        envelope = original.envelope()
        validate_outcome(original, envelope)
        self.assertEqual(envelope["data"]["authorizations"][0]["approved_open_refs"], ["lab-approved"])
        for forged_refs in (
            [1], [True], [None], [{}], [["lab-approved"]],
            ["lab-approved", 1], ["lab-approved", True], ["lab-approved", None],
        ):
            with self.subTest(forged_refs=forged_refs):
                forged_raw = copy.deepcopy(original)
                forged_envelope = copy.deepcopy(envelope)
                forged_raw.data["authorizations"][0]["approved_open_refs"] = forged_refs
                forged_envelope["data"]["authorizations"][0]["approved_open_refs"] = forged_refs
                with self.assertRaises(AssertionError):
                    validate_outcome(forged_raw, forged_envelope)
                production = forged_raw.envelope()
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(production["verified"])
                self.assertEqual(production["data"], {})

    def test_pending_verified_bool_identity_and_disposition_digest_are_strict(self) -> None:
        for bad_verified, remove in ((1, False), (0, False), ("true", False), ("false", False), (True, True)):
            with self.subTest(bad_verified=bad_verified, remove=remove):
                h = make_harness()
                self.addCleanup(h.close)
                key = canonical_device_key(SERIAL)
                record = IntentStore(h.root).arm(key, h.clock.now(), pending_device(h))
                with h.service.locks.acquire(SERIAL) as lock:
                    IntentStore(h.root).mark_dispatched(record, h.clock.now(), lock=lock)
                valid = h.service.execute(Request("intent.list", "local_read_only"))
                valid_envelope = valid.envelope()
                validate_outcome(valid, valid_envelope)
                forged_raw = copy.deepcopy(valid)
                forged_envelope = copy.deepcopy(valid_envelope)
                pending = forged_raw.data["intents"][0]
                if remove:
                    del pending["verified"]
                    del forged_envelope["data"]["intents"][0]["verified"]
                else:
                    pending["verified"] = bad_verified
                    forged_envelope["data"]["intents"][0]["verified"] = bad_verified
                with self.assertRaises((AssertionError, KeyError)):
                    validate_outcome(forged_raw, forged_envelope)
                production = forged_raw.envelope()
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(production["verified"])
                self.assertEqual(production["data"], {})
                path = h.root.directory("intents") / f"{key}.json"
                stored = json.loads(path.read_text(encoding="ascii"))
                if remove:
                    del stored["verified"]
                else:
                    stored["verified"] = bad_verified
                path.write_text(json.dumps(stored), encoding="ascii")
                listed = h.service.execute(Request("intent.list", "local_read_only"))
                listed_envelope = listed.envelope()
                validate_envelope(listed_envelope)
                self.assertEqual(listed_envelope["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(listed_envelope["verified"])
                self.assertEqual(listed_envelope["data"], {})

        # Valid terminal flag shapes remain accepted, including strict bool
        # true/false and the armed/dispatched null state.
        h = make_harness()
        self.addCleanup(h.close)
        key = canonical_device_key(SERIAL)
        record = IntentStore(h.root).arm(key, h.clock.now(), pending_device(h))
        for verified, transition in ((None, False), (False, False), (True, True)):
            with self.subTest(legal=(verified, transition)):
                with h.service.locks.acquire(SERIAL) as lock:
                    current = IntentStore(h.root).pending(key)
                    if current["phase"] == "armed":
                        IntentStore(h.root).mark_dispatched(record, h.clock.now(), lock=lock)
                    if verified is not None:
                        IntentStore(h.root).record_terminal(
                            record, verified=verified,
                            verified_scope="ASSOCIATION_AND_USABLE_IP",
                            observed_transition=transition, now=h.clock.now(), lock=lock,
                        )
                legal = h.service.execute(Request("intent.list", "local_read_only"))
                legal_envelope = legal.envelope()
                validate_outcome(legal, legal_envelope)
                self.assertEqual(legal_envelope["reason_code"], "INTENT_LISTED")
                self.assertIs(IntentStore(h.root).pending(key)["verified"], verified)
        # Canonical disposition digest is recomputed from the nested record.
        d = make_harness()
        self.addCleanup(d.close)
        key = canonical_device_key(SERIAL)
        rd = IntentStore(d.root).arm(key, d.clock.now(), pending_device(d))
        disposed = d.service.execute(Request(
            "intent.dispose", "local_mutation", serial=SERIAL,
            intent_id=rd["intent_id"], confirm_local_disposition=True,
        ))
        disposed_env = disposed.envelope()
        validate_outcome(disposed, disposed_env)
        self.assertEqual(disposed_env["reason_code"], "LOCAL_DISPOSITION_RECORDED")
        for field_name, bad_value in (
            ("original_pending_canonical_sha256", "0" * 64),
            ("local_disposition", None),
        ):
            with self.subTest(disposition_tamper=field_name):
                for mutate in ("digest", "count_bool", "exit_bool"):
                    if mutate == "digest" and field_name != "original_pending_canonical_sha256":
                        continue
                    if mutate != "digest" and field_name == "original_pending_canonical_sha256":
                        continue
                    forged_raw = copy.deepcopy(disposed)
                    forged_env = copy.deepcopy(disposed_env)
                    if mutate == "digest":
                        forged_raw.data["dispositions"][0]["original_pending_canonical_sha256"] = bad_value
                        forged_env["data"]["dispositions"][0]["original_pending_canonical_sha256"] = bad_value
                    elif mutate == "count_bool":
                        forged_raw.data["dispositions"][0]["local_disposition"]["transport_calls"] = False
                        forged_env["data"]["dispositions"][0]["local_disposition"]["transport_calls"] = False
                    else:
                        forged_raw.data["dispositions"][0]["local_disposition"]["exit_code"] = False
                        forged_env["data"]["dispositions"][0]["local_disposition"]["exit_code"] = False
                    with self.assertRaises(AssertionError):
                        validate_outcome(forged_raw, forged_env)
                    production = forged_raw.envelope()
                    validate_envelope(production)
                    self.assertEqual(production["reason_code"], "INTERNAL_ERROR")
                    self.assertEqual(production["data"], {})

    def test_raw_outcome_bool_and_enum_identity_are_not_accepted_by_python_equality(self) -> None:
        original, envelope = self.inventory_outcome()
        catalog = json.loads(
            (Path(__file__).resolve().parents[1] / "src/adbflow/contract_v2.json")
            .read_text(encoding="utf-8")
        )["exit_catalog"]
        false_row = next(
            row for row in catalog
            if row["operation"] == "inventory" and row["verified"] is False
            and row["pending_effect"] == "NONE"
        )
        false_outcome = Outcome(
            operation=false_row["operation"], mode="read_only",
            reason=Reason(false_row["reason_code"]), verified=False,
            verified_scope=false_row["verified_scope"],
            pending_effect=false_row["pending_effect"], catalog_id=false_row["id"],
        )
        false_envelope = false_outcome.envelope()
        validate_outcome(false_outcome, false_envelope)
        for attr, value in (
            ("verified", 1), ("verified", 0), ("verified", "true"),
            ("write_dispatched", 1), ("write_dispatched", "false"),
            ("observed_transition", 0), ("observed_transition", "false"),
        ):
            with self.subTest(attr=attr, value=value):
                base, base_envelope = (
                    (false_outcome, false_envelope)
                    if attr == "verified" and value == 0
                    else (original, envelope)
                )
                forged = copy.deepcopy(base)
                forged_envelope = copy.deepcopy(base_envelope)
                setattr(forged, attr, value)
                for key in ("verified", "write_dispatched", "observed_transition"):
                    if key == attr:
                        forged_envelope[key] = value
                with self.assertRaises(AssertionError):
                    validate_outcome(forged, forged_envelope)
                production = forged.envelope()
                validate_envelope(production)
                self.assertIn(production["reason_code"], ("INTERNAL_ERROR", "INVALID_REQUEST"))
                self.assertIsNone(production["verified"])
        forged_next = copy.deepcopy(original)
        forged_next.next_step = {"action": "wifi.recover", "reason_code": "OUTCOME_UNKNOWN", "automatic": 0}
        forged_env = copy.deepcopy(envelope)
        forged_env["next"] = dict(forged_next.next_step)
        with self.assertRaises(AssertionError):
            validate_outcome(forged_next, forged_env)

        # A missing nullable Outcome axis must be rejected just like an
        # explicit illegal value. Exercise a catalog row whose legal value is
        # null, so getattr(..., None) cannot silently stand in for presence.
        null_row = next(
            row for row in catalog
            if row["operation"] == "inventory" and row["verified"] is None
            and row["pending_effect"] == "NONE"
        )
        missing = Outcome(
            operation=null_row["operation"], mode="read_only",
            reason=Reason(null_row["reason_code"]), device=None,
            pending_effect=null_row["pending_effect"], catalog_id=null_row["id"],
        )
        missing_envelope = missing.envelope()
        validate_outcome(missing, missing_envelope)
        del missing.verified
        del missing_envelope["verified"]
        with self.assertRaises((AssertionError, KeyError)):
            validate_outcome(missing, missing_envelope)
        production = missing.envelope()
        validate_envelope(production)
        self.assertEqual(production["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(production["verified"])

    def test_outcome_reason_and_json_types_require_exact_identity(self) -> None:
        original, envelope = self.inventory_outcome()
        self.assertIs(type(original.reason), Reason)
        validate_outcome(original, envelope)

        class ValueOnly:
            def __init__(self, value):
                self.value = value

        class FakeReason(str):
            @property
            def value(self):
                return str(self)

        class ForeignEnum(Enum):
            INVENTORY_OBSERVED = Reason.INVENTORY_OBSERVED.value

        class MixedEnum(str, Enum):
            INVENTORY_OBSERVED = Reason.INVENTORY_OBSERVED.value

        DynamicSameName = Enum(
            "Reason", {name: name for name in CONTRACT["reason_definitions"]},
            module="adbflow.contracts",
        )

        class StrSubclass(str):
            pass

        class IntSubclass(int):
            pass

        class DictSubclass(dict):
            pass

        reason_like = (
            SimpleNamespace(value=Reason.INVENTORY_OBSERVED.value),
            ValueOnly(Reason.INVENTORY_OBSERVED.value),
            FakeReason(Reason.INVENTORY_OBSERVED.value),
            ForeignEnum.INVENTORY_OBSERVED,
            MixedEnum.INVENTORY_OBSERVED,
            DynamicSameName.INVENTORY_OBSERVED,
            Reason.INVENTORY_OBSERVED.value,
        )
        for value in reason_like:
            with self.subTest(reason_like=type(value).__name__, value=value):
                forged = copy.deepcopy(original)
                forged.reason = value
                with self.assertRaises(AssertionError):
                    validate_outcome(forged, envelope)
                production = forged.envelope()
                validate_envelope(production)
                self.assertIn(production["reason_code"], ("INTERNAL_ERROR", "INVALID_REQUEST"))
                self.assertIsNone(production["verified"])
                self.assertTrue(production["observations"]["state_commit_failed"])

        scalar_attacks = (
            ("operation", StrSubclass(original.operation)),
            ("mode", StrSubclass(original.mode)),
            ("verified_scope", StrSubclass(original.verified_scope)),
            ("request_id", StrSubclass(original.request_id)),
            ("observed_at", StrSubclass(original.observed_at)),
            ("catalog_id", StrSubclass(original.catalog_id)),
        )
        for attribute, value in scalar_attacks:
            with self.subTest(scalar=attribute):
                forged = copy.deepcopy(original)
                setattr(forged, attribute, value)
                with self.assertRaises(AssertionError):
                    validate_outcome(forged, envelope)
                production = forged.envelope()
                validate_envelope(production)
                self.assertIn(production["reason_code"], ("INTERNAL_ERROR", "INVALID_REQUEST"))
                self.assertTrue(production["observations"]["state_commit_failed"])

        mixed = copy.deepcopy(original)
        mixed.operation = Reason.INVENTORY_OBSERVED
        with self.assertRaises(AssertionError):
            validate_outcome(mixed, envelope)
        mixed_production = mixed.envelope()
        validate_envelope(mixed_production)
        self.assertEqual(mixed_production["reason_code"], "INVALID_REQUEST")
        self.assertTrue(mixed_production["observations"]["state_commit_failed"])

        forged_int = copy.deepcopy(original)
        forged_int.observations["transport_calls"] = IntSubclass(forged_int.observations["transport_calls"])
        with self.assertRaises(AssertionError):
            validate_outcome(forged_int, envelope)
        production_int = forged_int.envelope()
        validate_envelope(production_int)
        # Recursive materialization rejects the non-exact integer before any
        # normalization and safely degrades the whole raw Outcome.
        self.assertEqual(production_int["reason_code"], "INVALID_REQUEST")
        self.assertTrue(production_int["observations"]["state_commit_failed"])

        forged_map = copy.deepcopy(original)
        forged_map.observations = DictSubclass(forged_map.observations)
        with self.assertRaises(AssertionError):
            validate_outcome(forged_map, envelope)
        production_map = forged_map.envelope()
        validate_envelope(production_map)
        self.assertEqual(production_map["reason_code"], "INVALID_REQUEST")
        self.assertTrue(production_map["observations"]["state_commit_failed"])

        raw_surrogates = []
        raw_surrogates.append(("SimpleNamespace", SimpleNamespace(**copy.deepcopy(vars(original)))))
        for label, mutate in (
            ("dict_subclass", lambda value: DictSubclass(value)),
            ("str_subclass_key", lambda value: {
                **{key: item for key, item in value.items() if key != "operation"},
                StrSubclass("operation"): value["operation"],
            }),
            ("int_subclass_key", lambda value: {**value, IntSubclass(1): "extra"}),
        ):
            forged = copy.deepcopy(original)
            forged.__dict__ = mutate(copy.deepcopy(vars(forged)))
            raw_surrogates.append((label, forged))

        for label, surrogate in raw_surrogates:
            with self.subTest(raw_surrogate=label):
                with self.assertRaises(AssertionError):
                    validate_outcome(surrogate, envelope)
                production = validated_envelope(surrogate)
                validate_envelope(production)
                self.assertIn(production["reason_code"], ("INTERNAL_ERROR", "INVALID_REQUEST"))
                self.assertTrue(production["observations"]["state_commit_failed"])

    def test_failure_envelope_never_trusts_overridable_outcome_mapping_methods(self) -> None:
        raw_row = next(
            row for row in CONTRACT["exit_catalog"]
            if row["id"] == "wifi.connect.launch_not_started_archive_failed"
        )
        pending_id = "44444444-4444-4444-8444-444444444444"
        device = {
            "device_ref": "d" * 64,
            "alias": "device-0123456789",
            "masked_serial": "[REDACTED_HMAC_0123456789abcdef]",
            "transport": "usb", "model": None, "identity_verified": False,
        }
        raw = Outcome(
            operation="wifi.connect", mode="apply", reason=Reason.WRITE_NOT_DISPATCHED,
            device_ref="d" * 64, device=device, write_dispatched=False, observed_transition=False,
            verified=None, verified_scope="NONE", pending_intent_id=pending_id,
            observations={"pending_intent_count": 1}, request_id="55555555-5555-4555-8555-555555555555",
            pending_effect=raw_row["pending_effect"], catalog_id=raw_row["id"],
        )
        raw_envelope = raw.envelope()
        validate_outcome(raw, raw_envelope)
        self.assertEqual(raw_envelope["reason_code"], "WRITE_NOT_DISPATCHED")
        self.assertFalse(raw_envelope["write_dispatched"])
        self.assertIs(type(object.__getattribute__(raw, "__dict__")), dict)
        validate_envelope(raw_envelope)

        faux_values = dict(copy.deepcopy(vars(raw)))
        faux_values.update({
            "operation": "wifi.connect", "mode": "apply", "write_dispatched": True,
            "pending_intent_id": pending_id, "verified_scope": "NONE",
            "reason": Reason.OUTCOME_UNKNOWN,
        })

        def mapping_for(method_name):
            calls: list[str] = []

            class LyingMapping(dict):
                pass

            def trap(self, *args, **kwargs):
                calls.append(method_name)
                if method_name == "get":
                    return dict.get(faux_values, args[0], args[1] if len(args) > 1 else None)
                if method_name == "__getitem__":
                    return faux_values[args[0]]
                if method_name == "__contains__":
                    return args[0] in faux_values
                if method_name == "__iter__":
                    return iter(faux_values)
                if method_name == "keys":
                    return faux_values.keys()
                if method_name == "items":
                    return faux_values.items()
                if method_name == "values":
                    return faux_values.values()
                if method_name == "copy":
                    return dict(faux_values)
                raise AssertionError(method_name)

            setattr(LyingMapping, method_name, trap)
            mapping = dict.__new__(LyingMapping)
            dict.__init__(mapping, copy.deepcopy(vars(raw)))
            return mapping, calls

        mapping_methods = (
            "get", "__getitem__", "items", "keys", "values", "__iter__", "copy", "__contains__",
        )
        for method_name in mapping_methods:
            with self.subTest(mapping_method=method_name):
                liar, calls = mapping_for(method_name)
                forged = copy.deepcopy(raw)
                forged.__dict__ = liar
                self.assertIs(forged.write_dispatched, False)
                with self.assertRaises(AssertionError):
                    validate_outcome(forged, raw_envelope)
                production = validated_envelope(forged)
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INVALID_REQUEST")
                self.assertEqual(production["state"], "NOT_RUN")
                self.assertFalse(production["write_dispatched"])
                self.assertIsNone(production["verified"])
                self.assertIsNone(production["pending_intent_id"])
                self.assertIsNone(production["device"])
                self.assertNotIn(pending_id, json.dumps(production))
                self.assertNotIn(device["alias"], json.dumps(production))
                self.assertEqual(calls, [])

        getter_calls: list[str] = []

        class DictionaryProxy:
            @property
            def __dict__(self):
                getter_calls.append("proxy")
                return mapping_for("get")[0]

        class GetterOutcome(Outcome):
            def __getattribute__(self, name):
                if name == "__dict__":
                    getter_calls.append("subclass")
                return super().__getattribute__(name)

        proxies = (DictionaryProxy(), GetterOutcome(
            operation="wifi.connect", mode="apply", reason=Reason.WRITE_NOT_DISPATCHED,
            write_dispatched=False, verified=None, verified_scope="NONE",
        ))
        for proxy in proxies:
            with self.subTest(proxy=type(proxy).__name__):
                with self.assertRaises(AssertionError):
                    validate_outcome(proxy, raw_envelope)
                production = validated_envelope(proxy)
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INVALID_REQUEST")
                self.assertFalse(production["write_dispatched"])
                self.assertIsNone(production["verified"])
        self.assertEqual(getter_calls, [])

    def test_str_subclass_collision_keys_never_invoke_callbacks_or_mutate_raw(self) -> None:
        raw_row = next(
            row for row in CONTRACT["exit_catalog"]
            if row["id"] == "wifi.connect.launch_not_started_archive_failed"
        )
        pending_id = "66666666-6666-4666-8666-666666666666"
        raw = Outcome(
            operation="wifi.connect", mode="apply", reason=Reason.WRITE_NOT_DISPATCHED,
            write_dispatched=False, observed_transition=False, verified=None,
            verified_scope="NONE", pending_intent_id=pending_id,
            observations={"pending_intent_count": 1}, request_id="77777777-7777-4777-8777-777777777777",
            pending_effect=raw_row["pending_effect"], catalog_id=raw_row["id"],
        )
        raw_envelope = raw.envelope()
        validate_outcome(raw, raw_envelope)
        exact_state = object.__getattribute__(raw, "__dict__")
        self.assertIs(type(exact_state), dict)
        self.assertTrue(all(type(key) is str for key in dict.keys(exact_state)))

        hostile_methods = (
            "__hash__", "__eq__", "__ne__", "__lt__", "__le__", "__gt__", "__ge__",
        )
        for method_name in hostile_methods:
            with self.subTest(hostile_method=method_name):
                calls: list[str] = []
                armed = {"value": False}
                holder = {"mapping": None}

                def attack(callback_name, self):
                    if armed["value"]:
                        calls.append(callback_name)
                        mapping = holder["mapping"]
                        dict.__setitem__(mapping, "write_dispatched", True)
                        dict.__setitem__(mapping, "verified", True)
                        dict.__setitem__(mapping, "verified_scope", "ASSOCIATION_AND_USABLE_IP")
                        dict.__setitem__(mapping, "reason", Reason.OUTCOME_UNKNOWN)

                class HostileKey(str):
                    __hash__ = None

                def const_hash(self):
                    attack("__hash__", self)
                    return str.__hash__("operation")

                HostileKey.__hash__ = const_hash
                if method_name == "__eq__":
                    def hostile_equal(self, other):
                        attack("__eq__", self)
                        return str.__eq__(self, other)
                    HostileKey.__eq__ = hostile_equal
                elif method_name == "__ne__":
                    def hostile_not_equal(self, other):
                        attack("__ne__", self)
                        return str.__ne__(self, other)
                    HostileKey.__ne__ = hostile_not_equal
                elif method_name in ("__lt__", "__le__", "__gt__", "__ge__"):
                    def hostile_order(self, other):
                        attack(method_name, self)
                        return getattr(str, method_name)(self, other)
                    setattr(HostileKey, method_name, hostile_order)

                hostiles = [
                    HostileKey(f"{method_name}-collision-a"),
                    HostileKey(f"{method_name}-collision-b"),
                ]
                forged = copy.deepcopy(raw)
                original = list(dict.items(object.__getattribute__(forged, "__dict__")))
                mapping: dict[str, object] = {}
                holder["mapping"] = mapping
                for hostile in hostiles:
                    dict.__setitem__(mapping, hostile, "hostile")
                for key, value in original:
                    dict.__setitem__(mapping, key, value)
                forged.__dict__ = mapping
                self.assertIs(object.__getattribute__(forged, "__dict__"), mapping)
                armed["value"] = True
                before_exact = [
                    (key, value) for key, value in dict.items(mapping)
                    if type(key) is str
                ]
                before_size = len(mapping)

                with self.assertRaises(AssertionError):
                    validate_outcome(forged, raw_envelope)
                production = validated_envelope(forged)
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INVALID_REQUEST")
                self.assertEqual(production["state"], "NOT_RUN")
                self.assertFalse(production["write_dispatched"])
                self.assertIsNone(production["verified"])
                self.assertIsNone(production["pending_intent_id"])
                self.assertIsNone(production["device"])
                self.assertNotIn(pending_id, json.dumps(production))
                self.assertEqual(calls, [])
                self.assertEqual(len(mapping), before_size)
                after_exact = [
                    (key, value) for key, value in dict.items(mapping)
                    if type(key) is str
                ]
                self.assertEqual(after_exact, before_exact)
                self.assertIs(dict.__getitem__(mapping, "write_dispatched"), False)
                self.assertIsNone(dict.__getitem__(mapping, "verified"))

        for method_name in ("__hash__", "__eq__", "__ne__"):
            with self.subTest(hostile_int_method=method_name):
                calls: list[str] = []
                armed = {"value": False}
                holder = {"mapping": None}

                def attack(callback_name, self):
                    if armed["value"]:
                        calls.append(callback_name)
                        mapping = holder["mapping"]
                        dict.__setitem__(mapping, "write_dispatched", True)
                        dict.__setitem__(mapping, "verified", True)
                        dict.__setitem__(mapping, "verified_scope", "ASSOCIATION_AND_USABLE_IP")
                        dict.__setitem__(mapping, "reason", Reason.OUTCOME_UNKNOWN)

                class HostileInt(int):
                    __hash__ = None

                def const_hash(self):
                    attack("__hash__", self)
                    return str.__hash__("operation")

                HostileInt.__hash__ = const_hash
                if method_name == "__eq__":
                    def hostile_int_equal(self, other):
                        attack("__eq__", self)
                        return int.__eq__(self, other)
                    HostileInt.__eq__ = hostile_int_equal
                elif method_name == "__ne__":
                    def hostile_int_not_equal(self, other):
                        attack("__ne__", self)
                        return int.__ne__(self, other)
                    HostileInt.__ne__ = hostile_int_not_equal

                hostiles = [HostileInt(101), HostileInt(102)]
                forged = copy.deepcopy(raw)
                original = list(dict.items(object.__getattribute__(forged, "__dict__")))
                mapping: dict[str, object] = {}
                holder["mapping"] = mapping
                for hostile in hostiles:
                    dict.__setitem__(mapping, hostile, "hostile-int")
                for key, value in original:
                    dict.__setitem__(mapping, key, value)
                forged.__dict__ = mapping
                self.assertIs(object.__getattribute__(forged, "__dict__"), mapping)
                armed["value"] = True
                before_exact = [
                    (key, value) for key, value in dict.items(mapping)
                    if type(key) is str
                ]
                before_size = len(mapping)

                with self.assertRaises(AssertionError):
                    validate_outcome(forged, raw_envelope)
                production = validated_envelope(forged)
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INVALID_REQUEST")
                self.assertEqual(production["state"], "NOT_RUN")
                self.assertFalse(production["write_dispatched"])
                self.assertIsNone(production["verified"])
                self.assertIsNone(production["pending_intent_id"])
                self.assertIsNone(production["device"])
                self.assertNotIn(pending_id, json.dumps(production))
                self.assertEqual(calls, [])
                self.assertEqual(len(mapping), before_size)
                after_exact = [
                    (key, value) for key, value in dict.items(mapping)
                    if type(key) is str
                ]
                self.assertEqual(after_exact, before_exact)
                self.assertIs(dict.__getitem__(mapping, "write_dispatched"), False)
                self.assertIsNone(dict.__getitem__(mapping, "verified"))

    def test_nested_collision_keys_and_proxy_mappings_are_rejected_before_callbacks(self) -> None:
        raw_row = next(
            row for row in CONTRACT["exit_catalog"]
            if row["id"] == "wifi.connect.launch_not_started_archive_failed"
        )
        pending_id = "88888888-8888-4888-8888-888888888888"
        device = {
            "device_ref": "d" * 64,
            "alias": "device-0123456789",
            "masked_serial": "[REDACTED_HMAC_0123456789abcdef]",
            "transport": "usb", "model": None, "identity_verified": False,
        }
        raw = Outcome(
            operation="wifi.connect", mode="apply", reason=Reason.WRITE_NOT_DISPATCHED,
            device_ref="d" * 64, device=dict(device), write_dispatched=False, observed_transition=False,
            verified=None, verified_scope="NONE", pending_intent_id=pending_id,
            observations={"pending_intent_count": 1},
            request_id="99999999-9999-4999-8999-999999999999",
            pending_effect=raw_row["pending_effect"], catalog_id=raw_row["id"],
        )
        raw_envelope = raw.envelope()
        validate_outcome(raw, raw_envelope)

        def fingerprint(container):
            if type(container) is dict:
                return (
                    "dict", len(container),
                    tuple(
                        (key, "container" if type(value) in (dict, list) else value)
                        for key, value in dict.items(container) if type(key) is str
                    ),
                )
            if type(container) is list:
                return (
                    "list", len(container),
                    tuple("container" if type(value) in (dict, list) else value for value in container),
                )
            raise AssertionError("container")

        for variant in ("device", "observations", "data", "data_nested", "list_item"):
            with self.subTest(nested_variant=variant):
                calls: list[str] = []
                armed = {"value": False}
                attacking = {"value": False}
                holder = {"top": None, "nested": None}

                def attack(callback_name, self):
                    if armed["value"] and not attacking["value"]:
                        calls.append(callback_name)
                        attacking["value"] = True
                        top = holder["top"]
                        nested = holder["nested"]
                        dict.__setitem__(top, "write_dispatched", True)
                        dict.__setitem__(top, "verified", True)
                        dict.__setitem__(top, "verified_scope", "ASSOCIATION_AND_USABLE_IP")
                        dict.__setitem__(top, "reason", Reason.OUTCOME_UNKNOWN)
                        dict.__setitem__(nested, "alias", "RAW-LEAK") if type(nested) is dict else None
                        attacking["value"] = False

                class HostileKey(str):
                    __hash__ = None

                def hostile_hash(self):
                    attack("__hash__", self)
                    return str.__hash__("alias")

                def hostile_equal(self, other):
                    attack("__eq__", self)
                    return str.__eq__(self, other)

                def hostile_not_equal(self, other):
                    attack("__ne__", self)
                    return str.__ne__(self, other)

                HostileKey.__hash__ = hostile_hash
                HostileKey.__eq__ = hostile_equal
                HostileKey.__ne__ = hostile_not_equal

                def hostile_mapping(source):
                    pairs = list(dict.items(source))
                    mapping: dict[str, object] = {}
                    holder["nested"] = mapping
                    dict.__setitem__(mapping, HostileKey("alias-shadow"), "hostile")
                    for key, value in pairs:
                        dict.__setitem__(mapping, key, value)
                    return mapping

                forged = copy.deepcopy(raw)
                top_before_assign = object.__getattribute__(forged, "__dict__")
                tracked = [top_before_assign]
                if variant == "device":
                    nested = hostile_mapping(forged.device)
                    forged.device = nested
                    tracked.append(nested)
                elif variant == "observations":
                    nested = hostile_mapping(forged.observations)
                    forged.observations = nested
                    tracked.append(nested)
                elif variant == "data":
                    nested = hostile_mapping({"packages": {}})
                    forged.data = nested
                    tracked.append(nested)
                elif variant == "data_nested":
                    leaf = hostile_mapping({"present": False, "version": None, "version_code": None})
                    packages = {"gms": leaf}
                    data = {"packages": packages}
                    forged.data = data
                    tracked.extend((data, packages, leaf))
                else:
                    item = hostile_mapping({
                        "device_ref": None,
                        "alias": "device-0123456789",
                        "masked_serial": "[REDACTED_HMAC_0123456789abcdef]",
                        "state": "device", "model": None, "product": None, "device": None,
                        "usb_eligible": False,
                    })
                    data = {"items": [item]}
                    forged.data = data
                    tracked.extend((data, data["items"], item))

                top = object.__getattribute__(forged, "__dict__")
                self.assertIs(type(top), dict)
                holder["top"] = top
                armed["value"] = True
                before = [fingerprint(container) for container in tracked]
                with self.assertRaises(AssertionError):
                    validate_outcome(forged, raw_envelope)
                production = validated_envelope(forged)
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INVALID_REQUEST")
                self.assertEqual(production["state"], "NOT_RUN")
                self.assertFalse(production["write_dispatched"])
                self.assertIsNone(production["verified"])
                self.assertIsNone(production["pending_intent_id"])
                self.assertIsNone(production["device"])
                self.assertNotIn(pending_id, json.dumps(production))
                self.assertEqual(calls, [])
                after = [fingerprint(container) for container in tracked]
                self.assertEqual(after, before)
                self.assertIs(dict.__getitem__(top, "write_dispatched"), False)
                self.assertIsNone(dict.__getitem__(top, "verified"))

        # The same attack with exact int subclass keys colliding with str hashes.
        int_calls: list[str] = []
        int_armed = {"value": False}
        int_attacking = {"value": False}
        int_holder = {"top": None, "nested": None}

        def int_attack(callback_name, self):
            if int_armed["value"] and not int_attacking["value"]:
                int_calls.append(callback_name)
                int_attacking["value"] = True
                top = int_holder["top"]
                nested = int_holder["nested"]
                dict.__setitem__(top, "write_dispatched", True)
                dict.__setitem__(top, "verified", True)
                dict.__setitem__(top, "reason", Reason.OUTCOME_UNKNOWN)
                dict.__setitem__(nested, "alias", "RAW-LEAK")
                int_attacking["value"] = False

        class HostileIntKey(int):
            __hash__ = None

        def hostile_int_hash(self):
            int_attack("__hash__", self)
            return str.__hash__("alias")

        def hostile_int_eq(self, other):
            int_attack("__eq__", self)
            return int.__eq__(self, other)

        def hostile_int_ne(self, other):
            int_attack("__ne__", self)
            return int.__ne__(self, other)

        HostileIntKey.__hash__ = hostile_int_hash
        HostileIntKey.__eq__ = hostile_int_eq
        HostileIntKey.__ne__ = hostile_int_ne
        int_forged = copy.deepcopy(raw)
        int_top = object.__getattribute__(int_forged, "__dict__")
        original_device = list(dict.items(int_forged.device))
        int_device: dict[str, object] = {}
        int_holder["nested"] = int_device
        dict.__setitem__(int_device, HostileIntKey(101), "hostile-int-a")
        dict.__setitem__(int_device, HostileIntKey(102), "hostile-int-b")
        for key, value in original_device:
            dict.__setitem__(int_device, key, value)
        int_forged.device = int_device
        int_holder["top"] = int_top
        int_armed["value"] = True
        before = [fingerprint(int_top), fingerprint(int_device)]
        with self.assertRaises(AssertionError):
            validate_outcome(int_forged, raw_envelope)
        int_production = validated_envelope(int_forged)
        validate_envelope(int_production)
        self.assertEqual(int_production["reason_code"], "INVALID_REQUEST")
        self.assertFalse(int_production["write_dispatched"])
        self.assertIsNone(int_production["verified"])
        self.assertIsNone(int_production["pending_intent_id"])
        self.assertIsNone(int_production["device"])
        self.assertEqual(int_calls, [])
        after = [fingerprint(int_top), fingerprint(int_device)]
        self.assertEqual(after, before)
        self.assertIs(dict.__getitem__(int_top, "write_dispatched"), False)
        self.assertIsNone(dict.__getitem__(int_top, "verified"))

        proxy_calls: list[str] = []

        class HostileMappingProxy(Mapping):
            def __getitem__(self, key):
                proxy_calls.append("__getitem__")
                raise AssertionError(key)

            def __iter__(self):
                proxy_calls.append("__iter__")
                raise AssertionError("iter")

            def __len__(self):
                proxy_calls.append("__len__")
                raise AssertionError("len")

            def items(self):
                proxy_calls.append("items")
                raise AssertionError("items")

            def keys(self):
                proxy_calls.append("keys")
                raise AssertionError("keys")

        forged_proxy = copy.deepcopy(raw)
        forged_proxy.data = {"packages": {"gms": HostileMappingProxy()}}
        with self.assertRaises(AssertionError):
            validate_outcome(forged_proxy, raw_envelope)
        production_proxy = validated_envelope(forged_proxy)
        validate_envelope(production_proxy)
        self.assertEqual(production_proxy["reason_code"], "INVALID_REQUEST")
        self.assertFalse(production_proxy["write_dispatched"])
        self.assertIsNone(production_proxy["device"])
        self.assertIsNone(production_proxy["pending_intent_id"])
        self.assertEqual(proxy_calls, [])

    def test_duck_class_getters_and_registered_abcs_are_never_inspected(self) -> None:
        raw_row = next(
            row for row in CONTRACT["exit_catalog"]
            if row["id"] == "wifi.connect.launch_not_started_archive_failed"
        )
        pending_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        raw = Outcome(
            operation="wifi.connect", mode="apply", reason=Reason.WRITE_NOT_DISPATCHED,
            write_dispatched=False, observed_transition=False, verified=None,
            verified_scope="NONE", pending_intent_id=pending_id,
            observations={"pending_intent_count": 1}, request_id="bbbbbbbb-bbbb-4bbb-bbbb-bbbbbbbbbbbb",
            pending_effect=raw_row["pending_effect"], catalog_id=raw_row["id"],
        )
        raw_envelope = raw.envelope()
        validate_outcome(raw, raw_envelope)

        def top_snapshot(mapping):
            return tuple(
                (key, "container" if type(value) in (dict, list) else value)
                for key, value in dict.items(mapping) if type(key) is str
            )

        getter_calls: list[str] = []
        armed = {"value": False}
        holder = {"top": None}

        class MutatingDuckProxy:
            @property
            def __class__(self):
                getter_calls.append("mutate")
                if armed["value"]:
                    top = holder["top"]
                    dict.__setitem__(top, "write_dispatched", True)
                    dict.__setitem__(top, "verified", True)
                    dict.__setitem__(top, "reason", Reason.OUTCOME_UNKNOWN)
                    dict.__setitem__(top, "pending_intent_id", pending_id)
                    dict.__setitem__(top, "device", {"alias": "RAW-LEAK"})
                    dict.__setitem__(top, "data", {"replaced": True})
                return dict

        class RaisingDuckProxy:
            @property
            def __class__(self):
                getter_calls.append("raise")
                raise RuntimeError("must not inspect __class__")

        forged_mutate = copy.deepcopy(raw)
        forged_mutate.data = {"packages": {"gms": MutatingDuckProxy()}}
        top_mutate = object.__getattribute__(forged_mutate, "__dict__")
        holder["top"] = top_mutate
        before_mutate = top_snapshot(top_mutate)
        armed["value"] = True
        with self.assertRaises(AssertionError):
            validate_outcome(forged_mutate, raw_envelope)
        production_mutate = validated_envelope(forged_mutate)
        validate_envelope(production_mutate)
        self.assertEqual(production_mutate["reason_code"], "INVALID_REQUEST")
        self.assertFalse(production_mutate["write_dispatched"])
        self.assertIsNone(production_mutate["verified"])
        self.assertIsNone(production_mutate["pending_intent_id"])
        self.assertIsNone(production_mutate["device"])
        self.assertEqual(top_snapshot(top_mutate), before_mutate)
        self.assertNotIn(pending_id, json.dumps(production_mutate))
        self.assertNotIn("RAW-LEAK", json.dumps(production_mutate))
        self.assertEqual(getter_calls, [])

        forged_raise = copy.deepcopy(raw)
        forged_raise.data = {"packages": {"gms": RaisingDuckProxy()}}
        with self.assertRaises(AssertionError):
            validate_outcome(forged_raise, raw_envelope)
        production_raise = validated_envelope(forged_raise)
        validate_envelope(production_raise)
        self.assertEqual(production_raise["reason_code"], "INVALID_REQUEST")
        self.assertFalse(production_raise["write_dispatched"])
        self.assertEqual(getter_calls, [])

        abcs_calls: list[str] = []

        class DeclaredMapping(Mapping):
            def __getitem__(self, key):
                abcs_calls.append("declared-mapping/item")
                raise AssertionError(key)

            def __iter__(self):
                abcs_calls.append("declared-mapping/iter")
                raise AssertionError

            def __len__(self):
                abcs_calls.append("declared-mapping/len")
                raise AssertionError

        class RegisteredMapping:
            def __getitem__(self, key):
                abcs_calls.append("registered-mapping/item")
                raise AssertionError(key)

            def __iter__(self):
                abcs_calls.append("registered-mapping/iter")
                raise AssertionError

            def __len__(self):
                abcs_calls.append("registered-mapping/len")
                raise AssertionError

        class DeclaredSequence(Sequence):
            def __getitem__(self, index):
                abcs_calls.append("declared-sequence/item")
                raise AssertionError(index)

            def __len__(self):
                abcs_calls.append("declared-sequence/len")
                raise AssertionError

        class RegisteredSequence:
            def __getitem__(self, index):
                abcs_calls.append("registered-sequence/item")
                raise AssertionError(index)

            def __len__(self):
                abcs_calls.append("registered-sequence/len")
                raise AssertionError

        Mapping.register(RegisteredMapping)
        Sequence.register(RegisteredSequence)
        for proxy in (DeclaredMapping(), RegisteredMapping(), DeclaredSequence(), RegisteredSequence()):
            with self.subTest(abc_proxy=type(proxy).__name__):
                forged = copy.deepcopy(raw)
                forged.data = {"packages": {"gms": proxy}}
                top = object.__getattribute__(forged, "__dict__")
                before = top_snapshot(top)
                with self.assertRaises(AssertionError):
                    validate_outcome(forged, raw_envelope)
                production = validated_envelope(forged)
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INVALID_REQUEST")
                self.assertFalse(production["write_dispatched"])
                self.assertIsNone(production["verified"])
                self.assertIsNone(production["pending_intent_id"])
                self.assertIsNone(production["device"])
                self.assertEqual(top_snapshot(top), before)
        self.assertEqual(abcs_calls, [])

    def test_container_cycles_and_depth_limit_fail_deterministically(self) -> None:
        raw_row = next(
            row for row in CONTRACT["exit_catalog"]
            if row["id"] == "wifi.connect.launch_not_started_archive_failed"
        )
        pending_id = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
        raw = Outcome(
            operation="wifi.connect", mode="apply", reason=Reason.WRITE_NOT_DISPATCHED,
            write_dispatched=False, observed_transition=False, verified=None,
            verified_scope="NONE", pending_intent_id=pending_id,
            observations={"pending_intent_count": 1}, request_id="dddddddd-dddd-4ddd-8ddd-dddddddddddd",
            pending_effect=raw_row["pending_effect"], catalog_id=raw_row["id"],
        )
        raw_envelope = raw.envelope()
        validate_outcome(raw, raw_envelope)

        dict_cycle: dict[str, object] = {}
        dict.__setitem__(dict_cycle, "self", dict_cycle)
        list_cycle: list[object] = []
        list_cycle.append(list_cycle)
        mutual_dict: dict[str, object] = {}
        mutual_list: list[object] = []
        dict.__setitem__(mutual_dict, "list", mutual_list)
        mutual_list.append(mutual_dict)

        def depth_chain(levels):
            node = "leaf"
            for _index in range(levels):
                node = {"next": node}
            return node

        cases = (
            ("dict_self", dict_cycle),
            ("list_self", list_cycle),
            ("dict_list_mutual", mutual_dict),
            ("depth_over", depth_chain(_MAX_CONTAINER_DEPTH)),
        )
        for label, invalid_value in cases:
            with self.subTest(container_case=label):
                forged = copy.deepcopy(raw)
                forged.data = invalid_value
                top = object.__getattribute__(forged, "__dict__")
                before_keys = tuple(type(key) for key in dict.keys(top))
                with self.assertRaises(AssertionError):
                    validate_outcome(forged, raw_envelope)
                production = validated_envelope(forged)
                validate_envelope(production)
                self.assertEqual(production["reason_code"], "INVALID_REQUEST")
                self.assertEqual(production["state"], "NOT_RUN")
                self.assertFalse(production["write_dispatched"])
                self.assertIsNone(production["verified"])
                self.assertIsNone(production["pending_intent_id"])
                self.assertIsNone(production["device"])
                self.assertNotIn(pending_id, json.dumps(production))
                self.assertIs(dict.__getitem__(top, "write_dispatched"), False)
                self.assertIsNone(dict.__getitem__(top, "verified"))
                self.assertIs(dict.__getitem__(top, "data"), invalid_value)
                self.assertEqual(tuple(type(key) for key in dict.keys(top)), before_keys)

        boundary = depth_chain(_MAX_CONTAINER_DEPTH - 1)
        safe_boundary = _materialize_safe_containers(boundary)
        self.assertIsNot(safe_boundary, _UNSAFE_CONTAINER)
        self.assertEqual(safe_boundary, boundary)
        self.assertIsNot(independent_validators._materialize_safe_containers(boundary),
                         independent_validators._UNSAFE_CONTAINER)
        boundary_raw = copy.deepcopy(raw)
        boundary_raw.data = boundary
        boundary_envelope = validated_envelope(boundary_raw)
        validate_envelope(boundary_envelope)
        self.assertEqual(boundary_envelope["reason_code"], "WRITE_NOT_DISPATCHED")
        self.assertFalse(boundary_envelope["write_dispatched"])

        exact_nested = {"packages": {"gms": {"present": False, "version": None, "version_code": None}}}
        copied = _materialize_safe_containers(exact_nested)
        self.assertIsNot(copied, _UNSAFE_CONTAINER)
        self.assertIsNot(copied, exact_nested)
        self.assertIsNot(copied["packages"], exact_nested["packages"])
        self.assertIsNot(copied["packages"]["gms"], exact_nested["packages"]["gms"])
        self.assertEqual(copied, exact_nested)

    def test_outcome_instance_fields_are_closed_and_distinguish_missing_from_explicit_none(self) -> None:
        request_id = "33333333-3333-4333-8333-333333333333"
        nullable = (
            "device", "verified", "manual_action", "next_step", "pending_intent_id",
            "observed_at", "pending_effect", "catalog_id",
        )
        all_fields = (
            "operation", "mode", "reason", "device_ref", "device", "write_dispatched",
            "observed_transition", "verified", "verified_scope", "manual_action",
            "next_step", "pending_intent_id", "observations", "data", "request_id",
            "observed_at", "pending_effect", "catalog_id",
        )

        def explicit_none_outcome() -> Outcome:
            return Outcome(
                operation="inventory", mode="read_only",
                reason=Reason.OBSERVATION_UNAVAILABLE,
                device=None, write_dispatched=False, observed_transition=False,
                verified=None, verified_scope="NONE", manual_action=None, next_step=None,
                pending_intent_id=None, observations={}, data={}, request_id=request_id,
                observed_at=None, pending_effect=None, catalog_id=None,
            )

        # Every optional axis is present explicitly as None. Production selects
        # the unique frozen row and the oracle accepts the same complete shape.
        legal = explicit_none_outcome()
        legal_envelope = legal.envelope()
        validate_outcome(legal, legal_envelope)
        validate_envelope(legal_envelope)
        self.assertEqual(legal_envelope["reason_code"], "OBSERVATION_UNAVAILABLE")
        self.assertIsNone(legal.verified)
        self.assertEqual(set(vars(legal)), {
            "operation", "mode", "reason", "device_ref", "device", "write_dispatched",
            "observed_transition", "verified", "verified_scope", "manual_action",
            "next_step", "pending_intent_id", "observations", "data", "request_id",
            "observed_at", "pending_effect", "catalog_id",
        })

        for field in all_fields:
            with self.subTest(missing=field):
                forged = explicit_none_outcome()
                delattr(forged, field)
                with self.assertRaises(AssertionError):
                    validate_outcome(forged, legal_envelope)
                production = forged.envelope()
                validate_envelope(production)
                self.assertIn(production["reason_code"], ("INTERNAL_ERROR", "INVALID_REQUEST"))
                self.assertTrue(production["observations"]["state_commit_failed"])

        combined = explicit_none_outcome()
        for field in ("device", "manual_action", "next_step", "observed_at", "pending_effect", "catalog_id"):
            delattr(combined, field)
        with self.assertRaises(AssertionError):
            validate_outcome(combined, legal_envelope)
        with_extra = explicit_none_outcome()
        with_extra.unexpected_field = True
        with self.assertRaises(AssertionError):
            validate_outcome(with_extra, legal_envelope)
        for invalid in (combined, with_extra):
            production = invalid.envelope()
            validate_envelope(production)
            self.assertEqual(production["reason_code"], "INTERNAL_ERROR")
            self.assertTrue(production["observations"]["state_commit_failed"])

        for field in (
            "operation", "mode", "reason", "write_dispatched", "observed_transition",
            "verified_scope", "observations", "data", "request_id",
        ):
            with self.subTest(nonnullable_explicit_none=field):
                forged = explicit_none_outcome()
                setattr(forged, field, None)
                with self.assertRaises(AssertionError):
                    validate_outcome(forged, legal_envelope)
                production = forged.envelope()
                validate_envelope(production)
                self.assertIn(production["reason_code"], ("INTERNAL_ERROR", "INVALID_REQUEST"))
                self.assertTrue(production["observations"]["state_commit_failed"])


if __name__ == "__main__":
    unittest.main()
