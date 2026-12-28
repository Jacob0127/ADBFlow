from __future__ import annotations

import copy
import io
import json
import unittest

from adbflow.contracts import Reason, Request
from adbflow.intents import IntentStore
from adbflow.redaction import canonical_device_key
from tests.helpers import SERIAL, make_harness, ok, pending_device
from tests.validators import validate_envelope, validate_outcome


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


if __name__ == "__main__":
    unittest.main()
