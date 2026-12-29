from __future__ import annotations

import io
import json
import unittest
from unittest import mock

from adbflow.cli import CLIContext, run_cli
from adbflow.contracts import Outcome, Reason
from adbflow.runtime_contract import validate_envelope_dict
from tests.helpers import SERIAL, make_harness
from tests.validators import validate_envelope


OBSERVED_AT = "2026-12-28T00:00:00Z"


class FailureEnvelopeTests(unittest.TestCase):
    def assert_final(self, envelope: dict[str, object]) -> None:
        validate_envelope_dict(envelope)
        validate_envelope(envelope)

    def test_dispatch_fact_with_missing_or_malformed_pid_fails_closed_without_write_claim(self) -> None:
        for pid in (None, "not-a-uuid", "11111111-1111-1111-8111-111111111111"):
            with self.subTest(pid=pid):
                bad = Outcome(
                    "wifi.connect", "apply", Reason.OUTCOME_UNKNOWN,
                    write_dispatched=True, verified=None, verified_scope="NONE",
                    observed_transition=False, pending_intent_id=pid,
                    observed_at=OBSERVED_AT,
                )
                envelope = bad.envelope()
                self.assert_final(envelope)
                self.assertEqual(envelope["reason_code"], "INTERNAL_ERROR")
                self.assertFalse(envelope["write_dispatched"])
                self.assertIsNone(envelope["pending_intent_id"])
                self.assertIsNone(envelope["verified"])
                self.assertTrue(envelope["observations"]["state_commit_failed"])

    def test_invalid_mode_reason_device_and_data_produce_fixed_valid_structures(self) -> None:
        bad_mode = Outcome(
            "check", "made_up", Reason.DEVICE_BASELINE_VERIFIED,
            verified=True, verified_scope="DEVICE_BASELINE", observed_at=OBSERVED_AT,
        ).envelope()
        self.assert_final(bad_mode)
        self.assertEqual(bad_mode["operation"], "invalid_request")
        self.assertEqual(bad_mode["reason_code"], "INVALID_REQUEST")
        self.assertIsNone(bad_mode["verified"])

        bad_reason = Outcome(
            "inventory", "read_only", Reason.DEVICE_UNAUTHORIZED,
            verified=False, observed_at=OBSERVED_AT,
        ).envelope()
        self.assert_final(bad_reason)
        self.assertEqual(bad_reason["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(bad_reason["verified"])

        raw_serial = "SYNTHETIC-SERIAL-01"
        bad_device = Outcome(
            "check", "read_only", Reason.DEVICE_BASELINE_VERIFIED,
            device={"alias": raw_serial, "masked_serial": raw_serial, "transport": "wifi", "model": None, "identity_verified": True},
            verified=True, verified_scope="DEVICE_BASELINE", observed_at=OBSERVED_AT,
        ).envelope()
        self.assert_final(bad_device)
        self.assertEqual(bad_device["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(bad_device["device"])
        self.assertNotIn(raw_serial, json.dumps(bad_device))

        bad_data = Outcome(
            "inventory", "read_only", Reason.INVENTORY_OBSERVED,
            verified=True, verified_scope="HOST_INVENTORY",
            data={"raw_output": raw_serial}, observed_at=OBSERVED_AT,
        ).envelope()
        self.assert_final(bad_data)
        self.assertEqual(bad_data["reason_code"], "INTERNAL_ERROR")
        self.assertIsNone(bad_data["verified"])
        self.assertEqual(bad_data["data"], {})

    def test_compensated_arm_fault_preserves_valid_archived_aborted_id(self) -> None:
        archived = "22222222-2222-4222-8222-222222222222"
        device_ref = "d" * 64
        device = {
            "device_ref": device_ref, "alias": "device-0123456789", "masked_serial": "[REDACTED_HMAC_0123456789abcdef]",
            "transport": "usb", "model": None, "identity_verified": False,
        }
        outcome = Outcome(
            "wifi.connect", "apply", Reason.INTERNAL_ERROR,
            verified=None, verified_scope="NONE", write_dispatched=False,
            device_ref=device_ref,
            observed_transition=False, pending_intent_id=archived,
            observations={"pending_intent_count": 0},
            observed_at=OBSERVED_AT, catalog_id="wifi.connect.arm_failed",
            pending_effect="NONE", device=device,
        )
        envelope = outcome.envelope()
        self.assert_final(envelope)
        self.assertEqual(envelope["reason_code"], "INTERNAL_ERROR")
        self.assertEqual(envelope["pending_intent_id"], archived)
        self.assertEqual(envelope["observations"]["pending_intent_count"], 0)
        self.assertEqual(envelope["device"], device)

    def test_cli_lookup_validator_and_serializer_faults_emit_final_valid_bytes(self) -> None:
        h = make_harness()
        self.addCleanup(h.close)
        for target, replacement in (
            ("adbflow.runtime_contract._select_row", RuntimeError("lookup")),
            ("adbflow.cli.serialize_envelope", RuntimeError("serialize")),
            ("adbflow.cli.json.dumps", RuntimeError("json")),
        ):
            with self.subTest(target=target):
                out, err = io.StringIO(), io.StringIO()
                with mock.patch(target, side_effect=replacement):
                    rc = run_cli(
                        ["check", "--serial", SERIAL],
                        context=CLIContext(h.service, h.clock),
                        stdin=io.StringIO(), stdout=out, stderr=err,
                    )
                envelope = json.loads(out.getvalue())
                self.assert_final(envelope)
                self.assertEqual(rc, 30)
                self.assertEqual(envelope["reason_code"], "INTERNAL_ERROR")
                self.assertIsNone(envelope["verified"])
                self.assertFalse(envelope["write_dispatched"])
                self.assertEqual(err.getvalue(), "")
                self.assertNotIn(SERIAL, out.getvalue() + err.getvalue())


if __name__ == "__main__":
    unittest.main()
