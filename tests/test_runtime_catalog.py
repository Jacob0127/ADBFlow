from __future__ import annotations

import hashlib
import json
import unittest

from adbflow.contracts import CONTRACT, Outcome, Reason
from tests.validators import ROWS, validate_outcome


NOW = "2026-12-28T00:00:00Z"
DEVICE_KEY = "a" * 64
DEVICE_REF = "d" * 64
INTENT_ID = "11111111-1111-4111-8111-111111111111"
MANUAL_REASONS = {
    "WIFI_HUMAN_INPUT_REQUIRED", "GOOGLE_HUMAN_GUIDANCE_REQUIRED",
    "GOOGLE_HUMAN_REPORT_WAITING", "CREDENTIAL_CHANNEL_UNAVAILABLE",
}


def pending_record() -> dict[str, object]:
    return {
        "record_type": "pending_write_intent", "schema_version": "2.1",
        "contract_id": CONTRACT["contract_id"], "device_ref": DEVICE_REF,
        "operation": "wifi.connect.open", "intent_id": INTENT_ID, "phase": "dispatched",
        "created_at": NOW, "updated_at": NOW, "write_dispatched": True,
        "observed_transition": False, "verified": None, "verified_scope": "NONE",
        "original_device": {
            "device_ref": DEVICE_REF,
            "alias": "device-0123456789",
            "masked_serial": "[REDACTED_HMAC_0123456789abcdef]", "transport": "usb",
            "model": None, "identity_verified": False,
        },
        "provenance": {
            "provenance_version": "1", "record_origin": "NATIVE_R1",
            "origin_contract_id": CONTRACT["contract_id"], "origin_schema_version": "2.1",
            "display_trust": "TRUSTED_KEYED_METADATA_V1",
            "device_ref_derivation": "CURRENT_CANONICAL_PLUS_VALID_K_INSTALL",
            "migration_tool_version": "r1", "migration_fact_id": None,
        },
    }


def disposition_audit() -> dict[str, object]:
    pending = pending_record()
    canonical = json.dumps(
        pending, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return {
        "record_type": "local_disposition_audit", "schema_version": "2.1",
        "contract_id": CONTRACT["contract_id"], "intent_id": INTENT_ID,
        "device_ref": DEVICE_REF,
        "resolution": "LOCAL_DISPOSITION_RECORDED", "recorded_at": NOW,
        "locally_confirmed": True, "confirmation_channel": "REQUIRED_VALUELESS_LOCAL_SWITCH",
        "original_pending": pending,
        "original_pending_sha256": hashlib.sha256(canonical).hexdigest(),
        "local_disposition": {
            "reason_code": "LOCAL_DISPOSITION_RECORDED", "status": "PASS", "exit_code": 0,
            "verified": None, "verified_scope": "LOCAL_INTENT_METADATA",
            "transport_calls": 0, "device_read_calls": 0, "credential_reads": 0,
            "write_start_calls": 0, "authorization_check_performed": False,
            "authorization_revived": False, "original_write_dispatched": True,
            "original_observed_transition": False, "original_verified": None,
        },
        "audit_provenance": {
            "provenance_version": "1", "history_shape_version": "local_disposition_audit.r1",
            "digest_field": "original_pending_sha256", "digest_algorithm": "SHA-256",
            "digest_basis": "CANONICAL_UTF8_JSON_OF_IMMUTABLE_REDACTED_ORIGINAL_PENDING_SNAPSHOT",
            "digest_encoding": "json.dumps(original_pending,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')",
            "original_pending_provenance_copied": True, "source_pending_record_origin": "NATIVE_R1",
        },
    }


def authorization_record() -> dict[str, object]:
    return {
        "device_ref": DEVICE_REF,
        "alias": "device-0123456789",
        "masked_serial": "[REDACTED_HMAC_0123456789abcdef]", "transport": "usb",
        "created_at": NOW, "expires_at": "2026-12-29T00:00:00Z", "revoked": False,
        "purpose": "phase1-acceptance", "actions": ["check"], "not_timeprice": True,
        "approved_open_refs": [],
    }


class RuntimeCatalogRoundTripTests(unittest.TestCase):
    def test_every_frozen_row_survives_runtime_validation(self) -> None:
        self.assertEqual(len(ROWS), 230)
        for row in ROWS:
            with self.subTest(row=row["id"]):
                operation = row["operation"]
                pending_id = INTENT_ID if row["pending_effect"] != "NONE" else None
                data: dict[str, object] = {}
                reason = row["reason_code"]
                if operation == "inventory" and reason == "INVENTORY_OBSERVED":
                    data = {"items": []}
                if operation in ("auth.register", "auth.revoke", "auth.approve-open") and reason in (
                    "AUTHORIZATION_REGISTERED", "AUTHORIZATION_REVOKED", "OPEN_NETWORK_APPROVED",
                ):
                    data = {"authorizations": [authorization_record()]}
                if operation == "auth.list" and reason == "AUTHORIZATION_LISTED":
                    data = {"authorizations": []}
                if operation == "intent.list" and reason == "INTENT_LISTED":
                    data = {"intents": []}
                if operation == "intent.dispose" and reason == "LOCAL_DISPOSITION_RECORDED":
                    data = {"dispositions": [disposition_audit()]}
                if operation == "google.verify" and reason in (
                    "GOOGLE_ACCOUNT_OBSERVED", "ACCOUNT_NOT_OBSERVED", "GMS_UNAVAILABLE",
                ):
                    data = {"packages": {}}
                mode = (
                    "invalid_request" if operation == "invalid_request"
                    else "dry_run" if reason == "PLAN_ONLY"
                    else CONTRACT["operations"][operation]["modes"][0]
                )
                manual = (
                    dict(CONTRACT["manual_actions"][operation])
                    if reason in MANUAL_REASONS else None
                )
                next_step = (
                    {"action": "wifi.recover", "reason_code": reason, "automatic": False}
                    if operation == "wifi.connect" and reason in ("OUTCOME_UNKNOWN", "PENDING_INTENT")
                    else None
                )
                outcome = Outcome(
                    operation, mode, Reason(reason), verified=row["verified"],
                    verified_scope=row["verified_scope"], write_dispatched=row["write_dispatched"],
                    observed_transition=row["observed_transition"], pending_intent_id=pending_id,
                    data=data, manual_action=manual, next_step=next_step, observed_at=NOW,
                    pending_effect=row["pending_effect"], catalog_id=row["id"],
                )
                envelope = outcome.envelope()
                self.assertEqual(envelope["reason_code"], reason)
                self.assertEqual(envelope["verified"], row["verified"])
                validate_outcome(outcome, envelope)


if __name__ == "__main__":
    unittest.main()
