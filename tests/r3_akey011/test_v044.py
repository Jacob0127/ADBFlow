import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/r3_akey011"))
import vector_runner_v044 as runner

from adbflow.r3_akey011.schema import load_bundle

AUDIT_CONSUMER_SOURCE_TYPES = {
    "artifact_pins", "owner_trusted_backup_creation_receipt", "owner_trusted_backup_manifest",
    "pre_r1_key_upgrade_proof", "protected_pre_r1_key_upgrade_journal", "migration_backup_evidence",
    "owner_trusted_backup_retirement_record", "owner_trusted_backup_recovery_record",
    "owner_backup_recovery_nonce_ledger_entry",
}

class V044(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "tests/r3_akey011/vectors-v0.4.4.json").read_text(encoding="utf-8"))
        cls.results = json.loads((ROOT / "tests/r3_akey011/vector-run-results-v0.4.4.json").read_text(encoding="utf-8"))

    def test_v044_counts_and_schema_identities(self):
        bundle = json.loads((ROOT / "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.4.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(len(bundle["$defs"]), 57)
        self.assertEqual(len(bundle["oneOf"]), 25)
        self.assertIn("v0.4.4", bundle["$id"])
        self.assertEqual(self.results["total"], 177)
        self.assertEqual((self.results["accept"], self.results["reject"], self.results["assertions"]), (50, 127, 633))

    def test_all_nine_audit_raw_consumers_reject_indented_exact_pinned_bytes(self):
        rows = [row for row in self.results["results"]
                if row.get("expected_reason_or_error") == "AUDIT_RAW_NOT_CANONICAL_V1"]
        self.assertEqual({row["record_type"] for row in rows}, AUDIT_CONSUMER_SOURCE_TYPES)
        self.assertEqual(len(rows), 9)
        for row in rows:
            self.assertEqual(row["validator_failure_code"], "AUDIT_RAW_NOT_CANONICAL_V1")
            self.assertFalse(row["oracle_ok"])
            self.assertTrue(row["pass"])
            self.assertIn("validator.parse_canonical_audit_raw", row["rule_calls"])
            self.assertIn("oracle.parse_canonical_audit_raw", row["rule_calls"])
            self.assertIn("validator.previous_raw_canonical", row["rule_calls"])
            self.assertIn("oracle.previous_raw_canonical", row["rule_calls"])

    def test_each_consumer_retains_a_canonical_accept(self):
        rows = [row for row in self.results["results"]
                if row.get("record_type") in AUDIT_CONSUMER_SOURCE_TYPES
                and row.get("expected") == "ACCEPT" and row.get("pass")]
        self.assertEqual({row["record_type"] for row in rows}, AUDIT_CONSUMER_SOURCE_TYPES)

    def test_no_direct_audit_raw_parse_bypass(self):
        for name in ("validator.py", "oracle.py"):
            source = (ROOT / "src/adbflow/r3_akey011" / name).read_text(encoding="utf-8")
            self.assertEqual(source.count("parse_json(audit_raw)"), 0, name)

    def test_tamper_selftest_and_execution(self):
        self.assertTrue(runner._tamper_checks(self.data)["ok"])
        by_id = {row["id"]: row for row in self.data["vectors"]}
        for vector_id in ("V044-PINS-008", "V044-MANIFEST-007", "V044-RECOVERY-017"):
            self.assertTrue(runner.execute(by_id[vector_id])["pass"], vector_id)

if __name__ == "__main__":
    unittest.main()
