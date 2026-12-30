import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/r3_akey011"))
import vector_runner_v043 as runner

from adbflow.r3_akey011.canonical import sha256_hex
from adbflow.r3_akey011.schema import load_bundle
from adbflow.r3_akey011.validator import SUPPORTED_RECORD_TYPES

class V043(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "tests/r3_akey011/vectors-v0.4.3.json").read_text(encoding="utf-8"))
        cls.by_id = {row["id"]: row for row in cls.data["vectors"]}

    def assertVectorPasses(self, vector_id):
        result = runner.execute(self.by_id[vector_id])
        self.assertTrue(result["pass"], (vector_id, result))

    def test_schema_lists_exact_25_cli_record_types(self):
        types = tuple(ref["$ref"].split("/")[-1] for ref in load_bundle()["oneOf"])
        self.assertEqual(len(types), 25)
        self.assertEqual(types, SUPPORTED_RECORD_TYPES)

    def test_every_matrix_type_executes_an_accept_and_reject(self):
        rows = [runner.execute(v) for v in self.data["vectors"] if not v["fixture"].startswith("raw:")]
        for kind in SUPPORTED_RECORD_TYPES:
            hits = [row for row in rows if row["record_type"] == kind]
            self.assertTrue(any(row["expected"] == "ACCEPT" and row["pass"] for row in hits), kind)
            self.assertTrue(any(row["expected"] == "REJECT" and row["pass"] for row in hits), kind)

    def test_trust_consumption_complete_subjects_and_wrong_subjects(self):
        for vector_id in ("V043-TRUST_CONSUMPTION-001", "V043-TRUST_CONSUMPTION-002",
                          "V043-TRUST_CONSUMPTION-003", "V043-TRUST_CONSUMPTION-004",
                          "V043-TRUST_CONSUMPTION-005"):
            self.assertVectorPasses(vector_id)

    def test_journal_all_forward_and_rollback_steps_and_verifier_lock(self):
        for i in range(1, 13):
            self.assertVectorPasses(f"V043-JOURNAL-{i:03d}")
        self.assertVectorPasses("V043-JOURNAL-020")

    def test_recovery_authoritative_max_and_audit_pins(self):
        for i in range(1, 17):
            self.assertVectorPasses(f"V043-RECOVERY-{i:03d}")

    def test_declared_assertion_result_and_three_tamper_classes(self):
        self.assertTrue(runner._tamper_checks(self.data)["ok"])

    def test_original_inputs_unchanged(self):
        expected = {"v04-main-draft.md": "67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5",
                    "v04-matrix.json": "21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17",
                    "qa-v04-feedback.json": "a9384bbe82566b3c719ac41737f3c79def69317d44fc1b559aa5522a142d29df",
                    "qa-v04-oracle.py": "9af0c6c520c166e577580d179f91fd2bf5a73ea15fb970de9ba1bf479594933e"}
        for name, digest in expected.items():
            self.assertEqual(sha256_hex((ROOT / "docs/phase1/r3-akey011/inputs" / name).read_bytes()), digest)

if __name__ == "__main__":
    unittest.main()
