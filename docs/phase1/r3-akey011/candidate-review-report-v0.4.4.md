# R3 A-KEY-011 v0.4.4 Architecture HOLD remediation report

Candidate **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.4** is
**DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**. The exact machine subject is
40e42ab9be8900425e44ce0e76029fbfa8d4b496 / 501d6716889cdecefbe0588a79eca90d84e30199 on contract/adbflow-r3-akey011-trusted-backup-v04. It appends to the superseded
v0.4.3 audit candidate a8012c4a076c0591a8b2870cc831898c2927c855 and retains the frozen base
6dea75f225b86252130b02be914828727a85187a / 51632f327fa57d524b8c77ea8644e310954906c1. No tag, freeze, norm, READY, runtime, A74,
historical QA file, or real resource was created or exercised.

H-01 HIGH closure: every validator and oracle path that consumes a custody-audit raw now calls
parse_canonical_audit_raw. The helper parses the exact raw and requires parsed_record == canonical decode and
canonical_v1_bytes(parsed_record) == exact raw; it runs before audit signature/chain/owner/copy/manifest checks.
The nine covered record types are artifact_pins, owner_trusted_backup_creation_receipt,
owner_trusted_backup_manifest, pre_r1_key_upgrade_proof, protected_pre_r1_key_upgrade_journal,
migration_backup_evidence, owner_trusted_backup_retirement_record, owner_trusted_backup_recovery_record, and
owner_backup_recovery_nonce_ledger_entry. The coverage gate requires a noncanonical-indented REJECT vector for
each type whose actual traces contain validator.parse_canonical_audit_raw,
oracle.parse_canonical_audit_raw, and both previous_raw_canonical helpers; it also fails if validator.py or
oracle.py contains a direct parse_json(audit_raw) bypass. Canonical raw legitimate controls remain accepted.

M-01 MEDIUM closure: subject_artifacts in this manifest are pinned only from git cat-file blob at machine
subject 40e42ab9be8900425e44ce0e76029fbfa8d4b496; evidence report, builder, and manifest are evidence-phase artifacts and are not represented
as subject bytes. evidence_files pins report and builder from the final evidence tree. The manifest cannot
hash itself; manifest_evidence_record names the external envelope field that pins the exact final manifest
blob. check_manifest_accounting_v044.py recomputes every subject row at machine subject and every evidence row
at final tip, rejects overlap/misclassification, and with the external envelope verifies the manifest self-pin
plus final tip/tree.

H-02/H-03 remain closed: the v0.4.4 schema keeps 57 definitions and 25 CLI-supported record types; each has
validator and independent oracle branches, a real CLI matrix invocation, ACCEPT and REJECT vectors, and traced
rule calls. Mandatory family ACCEPT/REJECT counts are DECISION 1/3, JOURNAL 12/11, LINEAGE 2/5, MANIFEST 1/6, MIGRATION 1/6, PROOF 1/7, RECEIPT 1/7, RECOVERY 4/14, RETIREMENT 2/6, STATE_USE 2/6, TRUST_CONSUMPTION 2/13. The executable set is **177
vectors (50 ACCEPT / 127 REJECT)** with **633
declared assertions** executed, including nine H-01 exact-mutated noncanonical-indented audit-raw vectors.
Primitive checks are counted once. The runner self-test detects 3/
3 tamper classes and the coverage trace indexes 128
actually invoked rule symbols. Nine audit-raw consumers are mapped with both canonical-helper symbols; direct
parse_json(audit_raw) bypass count is 0.

Crosswalk crosswalk-v0.4.4.json maps 45 clause IDs and 8 v0.3 gaps to
1749 real vector references and 2900 actual
rule-call checks with dangling=0; every row has ACCEPT/REJECT from its declared family.
Record matrix completion is 25/25.

Validation on the clean machine subject and final evidence tip:

- py tools/r3_akey011/validate_candidate.py --schema-check: rc 0, errors [], 57 definitions, 25 record types.
- PYTHONPATH=src; py -m unittest discover -s tests -p test_*.py -q: rc 0, 119 tests, OK.
- py tools/r3_akey011/validate_candidate.py --full-suite: rc 0; all eight children rc 0, including the
  manifest subject/evidence accounting check and nine-path noncanonical-audit CLI rejection probe. CLI matrix
  25/25, vectors
  177/177, assertions 633, coverage
  matrix 25/25, audit-raw consumer matrix
  9/9, crosswalk dangling 0.
- py tools/r3_akey011/test_legacy_6dea.py: rc 0; frozen counts 32/13/11/6/24.
- py tools/r3_akey011/check_clean_checkout_v044.py --commit 40e42ab9be8900425e44ce0e76029fbfa8d4b496: rc 0 in a detached
  core.autocrlf=true clone, status clean; 87 tracked v0.4 candidate paths and
  9 original inputs matched commit/expected bytes, mismatches=0.
- py tools/r3_akey011/check_manifest_accounting_v044.py --envelope <final external envelope>: rc 0; all subject
  rows match machine-subject blobs, all evidence rows plus manifest self-pin match final-tip blobs.

All evidence is TEST_ONLY structural/synthetic. Real ECDSA/CNG/TPM/provider custody, RSA-OAEP/AES-GCM, Windows
ACL/reparse/ADS, fsync/durability, physical volume independence, Owner offline ceremonies, production
enroll/runtime, A74/B/C/fault/seam, device/product/release/H0/G1/G2/certification/API37 remain **NOT_RUN**.
Architecture and QA must independently review the exact evidence tip; this report grants no self-approval.
