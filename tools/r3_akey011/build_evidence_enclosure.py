#!/usr/bin/env python3
"""Build the tracked manifest/report for the clean machine-subject commit."""
from __future__ import annotations
import hashlib, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; DOCS=ROOT/"docs/phase1/r3-akey011"
BASE="6dea75f225b86252130b02be914828727a85187a"; TREE="51632f327fa57d524b8c77ea8644e310954906c1"
SUBJECT="89a95e38e22b067f6618fef56a1e780dd6d571fd"; SUBJECT_TREE="bee2e505da8d314416a9d0f65d7b067610668efe"
def git(*args:str)->str: return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
def pin(path:str)->dict[str,object]:
    raw=(ROOT/path).read_bytes(); return {"path":path.replace("\\","/"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
assert git("rev-parse",SUBJECT)==SUBJECT and git("rev-parse",SUBJECT+"^{tree}")==SUBJECT_TREE
paths=git("diff","--name-only",BASE,SUBJECT).splitlines(); stats=[]
for line in subprocess.check_output(["git","diff","--numstat",BASE,SUBJECT],cwd=ROOT,text=True).splitlines():
    added,deleted,path=line.split("\t",2); stats.append({"path":path,"added":int(added),"deleted":int(deleted)})
report="""# A-KEY-011 v0.4 controlled contract candidate review report

Candidate: **ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.0**  
Status: **DRAFT_FOR_QA_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED**

Machine-subject commit is {subject}, tree {tree}, parent frozen {base}. No frozen file, old tag, old runtime/QA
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
""".format(subject=SUBJECT,tree=SUBJECT_TREE,base=BASE)
(DOCS/"candidate-review-report.md").write_text(report,encoding="utf-8",newline="\n")
manifest={"manifest_id":"ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.0-REVIEW-ENCLOSURE","candidate_id":"ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.0","status":"DRAFT_FOR_QA_REVIEW_NOT_FROZEN_NOT_NORM_NOT_RUNTIME_AUTHORIZED","base":{"commit":BASE,"tree":TREE,"tag":"adbflow-v2.2-r2-authoritative-freeze-corrected","tag_object":"35c0b5b3387232746beeb76cb205cac3ca1d7cda"},"branch":"contract/adbflow-r3-akey011-trusted-backup-v04","machine_subject":{"commit":SUBJECT,"tree":SUBJECT_TREE,"parent":BASE},"artifact_accounting":{"subject_files":len(paths),"evidence_files":3,"manifest_self_hash":"external review-envelope.json only"},"subject_artifacts":[pin(p) for p in paths],"evidence_files":[pin("tools/r3_akey011/build_evidence_enclosure.py"),pin("docs/phase1/r3-akey011/candidate-review-report.md")],"diff_statistics":{"base_commit":BASE,"subject_commit":SUBJECT,"files_changed":len(stats),"insertions":sum(x["added"] for x in stats),"deletions":sum(x["deleted"] for x in stats),"numstat":stats},"validation":[{"command":"py tools/r3_akey011/generate_schemas.py","rc":0},{"command":"py tools/r3_akey011/generate_evidence.py","rc":0},{"command":"py tools/r3_akey011/generate_vectors.py","rc":0},{"command":"$env:PYTHONPATH='src'; py -m unittest tests.r3_akey011.test_contract_candidate -q","rc":0,"scope":"18 unittest methods TEST_ONLY"},{"command":"py tools/r3_akey011/validate_candidate.py --schema-check","rc":0}],"machine_crosswalk":{"path":"docs/phase1/r3-akey011/crosswalk.json","ids":45,"v03_gap_groups":8,"gap09_obligations":5,"exact_residual_ids":0},"not_run":["real ECDSA/CNG/TPM/RSA-OAEP/AES-GCM","provider custody","Windows ACL/no-follow/no-reparse/no-ADS","durability/fsync","physical volume independence","Owner offline ceremonies","production enroll/runtime","A74/B/C/fault/seam","device/product/release/H0/G1/G2/certification/API37"],"known_limits":["TEST_ONLY synthetic DER is not authenticity evidence.","journal_revision_ref current raw SHA uses an external revision pin.","A Git commit cannot contain its own hash; final pins are in the external review envelope.","QA v0.4 text acceptance is not machine-candidate acceptance."],"item256_unchanged":{"a74":"0 executed / 0 PASS / 74 NOT_RUN / UNVERIFIED","b14":"deferred / NOT_RUN / no seams","c5_untested":19,"matrix_total":93,"pass":0,"not_run":88,"blocked":5,"independent_qa_signoff":"PENDING_NOT_SIGNED"},"authority":{"frozen":False,"normative":False,"runtime_authorized":False,"new_tag_created":False,"qa_signoff":"PENDING"}}
(DOCS/"candidate-manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8",newline="\n")
print(json.dumps({"subject":SUBJECT,"subject_files":len(paths),"diff_files":len(stats)}))
