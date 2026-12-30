# A-KEY-011 v0.4 controlled contract candidate review report

Candidate: **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.0**  
Status: **DRAFT_FOR_QA_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**

Machine-subject commit is 89a95e38e22b067f6618fef56a1e780dd6d571fd, tree bee2e505da8d314416a9d0f65d7b067610668efe, parent frozen 6dea75f225b86252130b02be914828727a85187a. No frozen file, old tag, old runtime/QA
worktree, production key/ACL/state, or old report was edited. No new tag was created. The evidence commit changes
only this report, the candidate manifest, and its builder after the clean subject commit.

Delivery includes formal candidate clauses; one JSON Schema 2020-12 bundle with 57 definitions; stdlib schema,
canonical, DER/SPKI validator; an independent TEST_ONLY rule oracle; 45-ID + 8-gap + 5-obligation crosswalk;
frozen 6dea 32-field/13-phase/11-rollback-step/6-role/24-raw-role diff; 96 indexed synthetic vectors; and 18
unittest methods. Nine exact source snapshots are reproduced without semantic edits.

Validation in the subject tree: generate_schemas rc 0; generate_evidence rc 0; generate_vectors rc 0;
PYTHONPATH=src unittest tests.r3_akey011.test_contract_candidate rc 0 (18/18 PASS); validate_candidate
--schema-check rc 0. Tests cover allowed purposes, audit branches/chain, strict ciphertext/tag/nonce/DEK,
four registry roles/key reuse/null/window/profile, artifact pins/old aliases, auth length rename, DER and
synthetic domain negatives, T_RELROOT/C-05, nonce/state-use/replay, lineage max, retirement, recovery,
protected reason/exit, self-hash/time, and legacy exact counts. All evidence is TEST_ONLY.

No real ECDSA verification, CNG/TPM/provider custody, RSA-OAEP, AES-GCM, Windows ACL, fsync, durability,
reparse/ADS/volume, production enroll, runtime, A74, B/C, fault/seam, device, product, release, H0, G1/G2,
certification, API37, or formal QA signoff ran. They remain NOT_RUN/PENDING. journal_revision_ref current raw
SHA is an external revision pin assertion. Git cannot embed a commit's own hash, so final exact tip/tree and
manifest/report/builder pins are placed in the coordinator-visible external review envelope after commit.
QA and Architecture must independently review the exact candidate; this report does not self-sign freeze.
