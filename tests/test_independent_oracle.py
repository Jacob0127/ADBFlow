from __future__ import annotations

import copy
import io
import unittest

from adbflow.contracts import Reason, Request
from tests.helpers import SERIAL, make_harness, ok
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


if __name__ == "__main__":
    unittest.main()
