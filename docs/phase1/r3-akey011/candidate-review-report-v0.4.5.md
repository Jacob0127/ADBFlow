# R3 A-KEY-011 v0.4.5 QA HOLD remediation report

Candidate **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5** is
**DRAFT_FOR_INDEPENDENT_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**. The exact machine subject is
e1a055fa859c2b456658286a87145ab3d8c33b9d / 2e358270403d14f91d7a9924d044df8246415b80 on contract/adbflow-r3-akey011-trusted-backup-v04. It appends to the superseded
v0.4.4 audit candidate 528b2665b9ec49881ccd105838a4e1c96b696a14 and retains frozen
6dea75f225b86252130b02be914828727a85187a / 51632f327fa57d524b8c77ea8644e310954906c1. No tag, freeze, norm, READY, runtime, A74,
historical QA file, or real resource was created or exercised.

QA-V044-HOLD-01 HIGH closure: oracle now runs oracle_closed_gate_v045 before every semantic branch. Its static
shape data and evaluator live in oracle_closed_v045.py, import neither validator.py nor schema.py, recursively
enforce required fields and additionalProperties=false at every nested object, and recursively reject the three
C-05 keys plus authorization_evidence_byte_length, authorization_evidence_sha256 and durable_copies. Validator
already rejects the same mutations. The CLOSED_SCHEMA family contains seven forbidden root mutations for each of
all 25 record types (175 root cases) plus
10 recursive nested-object cases: 185 REJECT vectors total.
Every cell is validator rc/failure SCHEMA_INVALID, oracle False, and traced through
oracle.oracle_closed_gate_v045; all 45 legal object ACCEPT controls pass through the same gate
(the other five ACCEPT rows are canonical primitive checks).

QA-V044-HOLD-02 MEDIUM closure: every one of 53 clause/gap rows carries nonempty
relevant schema_paths/schema_pointers. The resolver checks 208 pointers against
the current docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json (158213 bytes, SHA-256
4baec5fecb6e12c278d871ed7ba2e75aa5845216472ffa002b589f44de2c7ff0). Technical inputs bind matrix, Owner v04 manifest and current schema.
All 362 vectors are classified: mapped clauses/gaps reference real families, while
CLOSED_SCHEMA is formally supplemental with purpose and coverage; silent_unreferenced=0.
legacy-6dea-diff-v0.4.5.json is regenerated from frozen Git objects (32/13/11/6/24), bound by
12466 bytes/SHA-256 e41d2be5940e834e28378cf523907cac9c6a33264d645f43efcb23085bfdd44a, and pinned in
the manifest and external envelope.

QA-V044-HOLD-03 MEDIUM closure: all v0.4.5 authored/modified candidate files are UTF-8 LF with no trailing
whitespace (31 authored paths checked, CR paths=0, trailing paths=0).
The root .gitattributes declares exactly 21 byte-preservation/whitespace
governance exceptions for the nine original v0.4 inputs and twelve superseded audit blobs; those exception files
are unchanged from v0.4.4 and retain their original SHA-256 values. git diff --check 6dea..tip rc=0
with 0 diagnostics; git diff --check v0.4.4..tip rc=0.
Detached clean-checkout core.autocrlf=true recomputation passed for 114 candidate
paths and 9 original inputs with mismatches=0.

Machine/behavior continuity: H-02/H-03 remain closed. The v0.4.5 schema keeps 57 definitions/25 CLI record
types. Mandatory family ACCEPT/REJECT counts are DECISION 1/3, JOURNAL 12/11, LINEAGE 2/5, MANIFEST 1/6, MIGRATION 1/6, PROOF 1/7, RECEIPT 1/7, RECOVERY 4/14, RETIREMENT 2/6, STATE_USE 2/6, TRUST_CONSUMPTION 2/13. Executable evidence is
**362 vectors (50 ACCEPT / 312 REJECT)** with
**1373 declared assertions**. The runner self-test detects
3/3 tamper classes. Coverage indexes
129 actual rule symbols, matrix 25/25, nine custody-audit
raw consumers with both canonical helpers and direct parse_json(audit_raw) bypass count
0. Crosswalk resolves
1770 refs and 2965 actual symbol-call checks with
dangling=0.

Validation on the final evidence tip:

- py tools/r3_akey011/validate_candidate.py --schema-check: rc 0, errors [], 57 definitions, 25 record types.
- PYTHONPATH=src; py -m unittest discover -s tests -p test_*.py -q: rc 0, 125 tests, OK.
- py tools/r3_akey011/validate_candidate.py --full-suite: rc 0 with all eleven children rc 0, including the
  explicit closed-gate matrix, schema-pointer/vector-trace resolver, legacy v0.4.5 diff, manifest accounting,
  noncanonical-audit CLI probes, diff-check/LF hygiene and default-checkout byte recomputation.
- py tools/r3_akey011/test_legacy_6dea.py: rc 0; frozen counts 32/13/11/6/24; v0.4.5 legacy diff bound.
- py tools/r3_akey011/check_workspace_hygiene_v045.py: rc 0; git diff --check base..tip rc 0, declared exceptions
  exact and unchanged, 31 v0.4.5 authored paths LF-clean.
- py tools/r3_akey011/check_manifest_accounting_v045.py --envelope <final external envelope>: rc 0; all subject
  blobs, evidence blobs, final-tip tracked inputs and manifest self-pin match.

All evidence is TEST_ONLY structural/synthetic. Real ECDSA/CNG/TPM/provider custody, RSA-OAEP/AES-GCM, Windows
ACL/reparse/ADS, fsync/durability, physical volume independence, Owner offline ceremonies, production
enroll/runtime, A74/B/C/fault/seam, device/product/release/H0/G1/G2/certification/API37 remain **NOT_RUN**.
Architecture and QA must independently review the exact evidence tip; this report grants no self-approval.
