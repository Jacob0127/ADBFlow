# R3 A-KEY-011 v0.4.3 candidate remediation report

Candidate **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.3** is
**DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**. The exact machine subject is
e7b5bd116dd7b6b9921b6616322026a6341b99d8 / 38e9ae51cfbd0be68acf35e5391385c91702d415 on contract/adbflow-r3-akey011-trusted-backup-v04; it appends to retained WIP
6d3cf310f7362ca9853291b6a16b16272475db80 and keeps frozen 6dea75f225b86252130b02be914828727a85187a /
51632f327fa57d524b8c77ea8644e310954906c1 unchanged. No tag, freeze, norm, READY, runtime, A74, historical QA file, or real resource was
created or exercised.

H-02 closure: SUPPORTED_RECORD_TYPES and the v0.4.3 57-definition schema expose the same 25 CLI record types.
Each has an executable validator branch and a separate oracle branch in validator.py/oracle.py; the CLI always
runs both and raises ORACLE_VALIDATOR_DISAGREEMENT when the oracle rejects a validator-accepted record. Context
is closed and versioned; required fields cannot be omitted or null where they carry authority, and malformed
bound records/maps are rejected before use. Trust consumption requires canonical subject raw, selects the
proof or migration-evidence branch, validates the complete subject and checks issuer/actor/root/installation/null
task/authorization/backup/artifact/lineage/journal/raw length+SHA/internal-ID bindings. Valid vectors carry
complete synthetic proof and migration records.

Deep rules now cover manifest top-level custody-audit ref/length/SHA and every copy/raw pin plus copy set;
receipt copies, observations, wrapping, registry, source signature and owner/auth bindings; proof semantic
bindings; migration pins and audit/receipt/journal bindings; trust-consumption subject semantics; every forward
journal phase plus the ordered rollback plan/verifier-absent/facts-verified steps and terminal/verifier locks;
recovery claim/record nonce, fingerprint, pair, prior/new fact, authoritative lineage maximum and audit raw pins;
lineage authoritative max; and retirement audit/retention/copy authority.

H-03 closure: family counts shown as ACCEPT/REJECT are DECISION 1/3, JOURNAL 12/10, LINEAGE 2/5, MANIFEST 1/5, MIGRATION 1/5, PROOF 1/6, RECEIPT 1/6, RECOVERY 4/12, RETIREMENT 2/5, STATE_USE 2/6, TRUST_CONSUMPTION 2/13. The executable set is
**168 vectors (50 ACCEPT / 118 REJECT)** with
**597 declared assertions** executed. Every vector stores its deterministic fixture,
ordered record/context mutation, outcome/reason and assertions. Primitive checks are counted once, never as two
implementations. The runner's self-test reports 3/3
tamper classes detected for input/mutation, expected result and assertion edits. It records actual invoked
validator/oracle symbols; the coverage report indexes 126 symbols.

Crosswalk crosswalk-v0.4.3.json maps all 45 clause IDs and 8 v0.3 gaps.
Resolution checked 1650 vector references and 2814
rule-symbol-to-call checks with dangling=0; every mapping includes ACCEPT and REJECT and only
uses its declared family. Lineage, journal, retirement and recovery obligations map to those real families, not
to unrelated primitive/audit/logical rows. Record matrix completion is 25/25.

Validation on the clean machine subject:

- py tools/r3_akey011/validate_candidate.py --schema-check: rc 0, errors [], 57 definitions, 25 record types.
- PYTHONPATH=src; py -m unittest discover -s tests -p test_*.py -q: rc 0, **114 tests**, OK.
- py tools/r3_akey011/validate_candidate.py --full-suite: rc 0; all six child checks rc 0. The CLI matrix
  invocation passed **25/25**, vectors **168/168**,
  assertions **597**, coverage matrix **25/25**,
  crosswalk dangling **0**.
- py tools/r3_akey011/test_legacy_6dea.py: rc 0; frozen counts 32/13/
  11/6/24 (32/13/11/6/24).
- py tools/r3_akey011/check_clean_checkout_v043.py --commit e7b5bd116dd7b6b9921b6616322026a6341b99d8: rc 0 on a detached clone with
  core.autocrlf=true, status clean; **70 tracked v0.4 candidate paths** and
  **9 original v0.4 inputs** matched commit/expected bytes, mismatches=0.

All evidence is TEST_ONLY structural/synthetic. Real CNG/TPM/ECDSA possession/RSA-OAEP/AES-GCM, Windows ACL,
reparse/ADS, fsync/durability, physical volume independence, provider custody, production enroll, runtime,
A74, B/C, fault/seam, device/product/release/H0/G1/G2/certification/API37 remain **NOT_RUN**. Architecture and
QA must review the exact evidence tip independently; this report does not self-approve or authorize execution.
