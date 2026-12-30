import unittest
from adbflow.r3_akey011 import fixtures as f
from adbflow.r3_akey011.canonical import ValidationFailure
from adbflow.r3_akey011.oracle import oracle_record_ok, protected_result_ok
from adbflow.r3_akey011.validator import validate_record

class V042(unittest.TestCase):
    def test_empty_context_lineage_rejected(self):
        raw=b"manifest-one"; one=f.lineage_entry(1,f.uid(8601),raw); two=f.lineage_entry(2,f.uid(8602),b"manifest-two",one)
        with self.assertRaises(ValidationFailure): validate_record(two,"owner_backup_lineage_entry",context={})
        self.assertFalse(oracle_record_ok("owner_backup_lineage_entry",two,{}))
    def test_empty_context_state_use_rejected(self):
        self.assertFalse(oracle_record_ok("authorization_decision_use_record",{},{}))
        with self.assertRaises(ValidationFailure): validate_record({},"authorization_decision_use_record",context={})
    def test_protected_precondition_tuple_rejects_dispatch_and_recovery(self):
        base={"schema_version":"pre_r1_key_upgrade_result.v1","contract_id":"adbflow-phase1-v2-hardened-r3","request_id":f.uid(8603),"action":"x","result_state":"FAIL","reason_code":"BACKUP_SOURCE_NOT_FOUND","exit_code":30,"verified":None,"verified_scope":"NONE","write_dispatched":False,"observed_transition":False,"idempotent_replay":False,"recovery_required":False,"never_public":True}
        validate_record(base,"protected_result",context={"context_version":"adbflow.r3.akey011.verification_context.v1"})
        for changes in ({"recovery_required":True},{"write_dispatched":True,"observed_transition":True}):
            bad=dict(base); bad.update(changes)
            with self.assertRaises(ValidationFailure): validate_record(bad,"protected_result",context={"context_version":"adbflow.r3.akey011.verification_context.v1"})
            self.assertFalse(protected_result_ok(bad))
    def test_public_oracle_requires_context(self):
        self.assertFalse(oracle_record_ok("owner_trusted_backup_manifest",{},None))
if __name__=="__main__": unittest.main()
