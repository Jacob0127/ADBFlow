# R3 A-KEY-011 v0.4.1 Architecture HOLD remediation report

Candidate **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.1** is DRAFT_FOR_QA_REVIEW, not frozen/norm/runtime
authorized. Machine subject is 97301b7d3fd8de00f29170d9e341810a3839a0b8 / 404b60b336a2f1c31b303a70c103e3f583fbea24; superseded v0.4.0 tip 69a6288b3b149b2d1088ecb92fa85ad2b09e6acf remains in history. Baseline
remains frozen 6dea75f225b86252130b02be914828727a85187a / 51632f327fa57d524b8c77ea8644e310954906c1; no tag or real resource was changed.

A-01: four candidate subtree .gitattributes files use -text. Exact original CRLF inputs are committed. A default
core.autocrlf=true detached checkout at the subject reproduced 45/45 changed paths byte-for-byte by git hash-object
vs commit blob; manifest is 5866/29710ab8... and matrix 19684/21c36ec6..., and checkout status was clean.

A-02: validator now requires trusted context for current windows/chains; derives registry key ids from SPKI DER;
parses every T_TIME including valid_until/retention_not_before; checks audit previous raw/sequence/root/admin/
lineage; requires actual nonce ledger prefix/path/SHA/replay; requires all artifact pins and copies to name one
raw-pinned custody audit; couples logical purpose/variant and derives K SHA; enforces protected result semantics;
and executes state-use, consumption, proof/journal dispatch, retirement and recovery contexts. CLI record mode
rejects missing context-file. full-suite runs schema, unittest, vectors, crosswalk resolver and legacy regression.
Independent oracle rules cover registry derivation, custody, wrapped/logical, audit, artifact pins, nonce ledgers,
decisions, state-use replay, consumption, protected result, retirement and lineage. Real crypto/provider/ACL/
durability/runtime verification remains NOT_RUN.

A-03/A-04: crosswalk resolves 769 expanded vector IDs and 221 symbols with zero errors; implementation paths
exist. vectors-v0.4.1.json has 108 replayable fixture/raw inputs and exact mutation recipes (23 ACCEPT, 85 REJECT).
vector_runner executes every row through validator and oracle: 108/108 PASS, 216 assertions, rc 0. Eight
Architecture probe classes have REJECT families REGISTRY/CUSTODY/AUDIT/NONCE/PINS/LOGICAL/RESULT. The 18 unittest
methods are supporting tests distinct from vectors.

Commands in the subject tree: py tools/r3_akey011/validate_candidate.py --full-suite rc 0; its schema, unittest,
vector, crosswalk and legacy children rc 0. Legacy counts are 32/13/11/6/24. Final evidence tip/tree and manifest/
report/builder pins are in the external v0.4.1 envelope because Git cannot embed its own commit SHA. Independent
Architecture/QA review remains pending; this report does not self-sign PASS, freeze, or runtime authorization.
