#!/usr/bin/env python3
"""Build v0.4.1 tracked manifest/report after the clean machine-subject commit."""
from __future__ import annotations
import hashlib, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; DOCS=ROOT/"docs/phase1/r3-akey011"
BASE="6dea75f225b86252130b02be914828727a85187a"; TREE="51632f327fa57d524b8c77ea8644e310954906c1"; PRIOR="69a6288b3b149b2d1088ecb92fa85ad2b09e6acf"
SUBJECT="97301b7d3fd8de00f29170d9e341810a3839a0b8"; SUBJECT_TREE="404b60b336a2f1c31b303a70c103e3f583fbea24"
def git(*a): return subprocess.check_output(["git",*a],cwd=ROOT,text=True).strip()
def pin(path):
    raw=(ROOT/path).read_bytes(); return {"path":path.replace("\\","/"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
assert git("rev-parse",SUBJECT)==SUBJECT and git("rev-parse",SUBJECT+"^{tree}")==SUBJECT_TREE
paths=git("diff","--name-only",BASE,SUBJECT).splitlines(); stats=[]
for line in subprocess.check_output(["git","diff","--numstat",BASE,SUBJECT],cwd=ROOT,text=True).splitlines():
    added,deleted,path=line.split("\t",2); stats.append({"path":path,"added":int(added),"deleted":int(deleted)})
report="""# R3 A-KEY-011 v0.4.1 Architecture HOLD remediation report

Candidate **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.1** is DRAFT_FOR_QA_REVIEW, not frozen/norm/runtime
authorized. Machine subject is {subject} / {tree}; superseded v0.4.0 tip {prior} remains in history. Baseline
remains frozen {base} / {treebase}; no tag or real resource was changed.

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
""".format(subject=SUBJECT,tree=SUBJECT_TREE,prior=PRIOR,base=BASE,treebase=TREE)
(DOCS/"candidate-review-report-v0.4.1.md").write_text(report,encoding="utf-8",newline="\n")
manifest={"manifest_id":"ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.1-REVIEW-ENCLOSURE","candidate_id":"ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.1","status":"DRAFT_FOR_QA_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED","base":{"commit":BASE,"tree":TREE},"prior_superseded":{"commit":PRIOR,"tree":"534301c281514b640211f67842b8f6baaebe136b","status":"ARCHITECTURE_REVIEW_HOLD_SUPERSEDED_AUDIT_ONLY"},"architecture_review_input":{"path":"C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-r3-akey011-contract-candidate-v0.4.0-architecture-review.md","bytes":19360,"sha256":"4cf76f71dea80b8a8046d858b9d5117e2e9f9784f6eec0d8c5c16604e620a110"},"branch":"contract/adbflow-r3-akey011-trusted-backup-v04","machine_subject":{"commit":SUBJECT,"tree":SUBJECT_TREE,"parent":PRIOR},"artifact_accounting":{"subject_files":len(paths),"evidence_files":2,"manifest_self_hash":"external v0.4.1 review-envelope only"},"byte_preservation":{"gitattributes":["docs/phase1/r3-akey011/.gitattributes","src/adbflow/r3_akey011/.gitattributes","tools/r3_akey011/.gitattributes","tests/r3_akey011/.gitattributes"],"default_autocrlf_checkout_checked":45,"mismatches":0,"inputs":[pin("docs/phase1/r3-akey011/inputs/v04-manifest.json"),pin("docs/phase1/r3-akey011/inputs/v04-matrix.json")]},"subject_artifacts":[pin(p) for p in paths],"evidence_files":[pin("tools/r3_akey011/build_evidence_enclosure_v041.py"),pin("docs/phase1/r3-akey011/candidate-review-report-v0.4.1.md")],"diff_statistics":{"files_changed":len(stats),"insertions":sum(x["added"] for x in stats),"deletions":sum(x["deleted"] for x in stats),"numstat":stats},"validation":{"full_suite":{"command":"py tools/r3_akey011/validate_candidate.py --full-suite","rc":0},"unittest":{"methods":18,"rc":0},"executable_vectors":{"command":"py tools/r3_akey011/vector_runner.py --report tests/r3_akey011/vector-run-results-v0.4.1.json","total":108,"passed":108,"assertions":216,"accept":23,"reject":85,"rc":0},"crosswalk_resolver":{"vectors_resolved":769,"symbols_checked":221,"errors":0,"rc":0},"legacy_regression":{"evidence_fields":32,"phases":13,"rollback_steps":11,"roles":6,"raw_roles":24,"rc":0},"default_checkout_bytes":{"paths_checked":45,"mismatches":0}},"machine_crosswalk":{"path":"docs/phase1/r3-akey011/crosswalk-v0.4.1.json","ids":45,"gaps":8,"obligations":5,"exact_residual_ids":0},"not_run":["real ECDSA/CNG/TPM/provider custody","RSA-OAEP/AES-GCM","Windows ACL/reparse/ADS","durability/fsync","physical volume independence","Owner offline ceremonies","production enroll/runtime","A74/B/C/fault/seam","device/product/release/H0/G1/G2/certification/API37"],"authority":{"frozen":False,"normative":False,"runtime_authorized":False,"new_tag_created":False,"qa_signoff":"PENDING_NOT_SIGNED","architecture_review":"PENDING_AFTER_V041_SUBMISSION"}}
(DOCS/"candidate-manifest-v0.4.1.json").write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8",newline="\n")
print(json.dumps({"subject":SUBJECT,"subject_files":len(paths),"diff_files":len(stats)}))
