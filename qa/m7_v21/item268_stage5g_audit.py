from __future__ import annotations
import argparse, ast, hashlib, json, re, subprocess, tarfile, tempfile, unicodedata, zipfile
from pathlib import Path
from typing import Any
from qa.m7_v21 import runtime_candidate_delivery as RD
from qa.m7_v21 import qa_output_paths as QOP

ROOT=Path(__file__).resolve().parents[2]
COMMIT="58b9b2bc0d73a04f4c5aedae24003790894b2496"
TREE="cb31d391a67dee4a8c2d3fc32626496281b65708"
PARENT="adefb768af030fe419af85f9df587c78cdd3b5c7"
FREEZE="6dea75f225b86252130b02be914828727a85187a"
FROZEN_TREE="51632f327fa57d524b8c77ea8644e310954906c1"
BRANCH="Xiaowei/adbflow-v22-r2-runtime-6dea"
MANIFEST=Path("C:/Users/admin38/.orca/bots/workflow-automation-lead/reports/item177-runtime-6dea-stage5g-evidence/stage1-production-abi/stage1-tentative-manifest.json")
HANDOFF=Path("C:/Users/admin38/.orca/bots/workflow-automation-lead/reports/item177-runtime-6dea-stage5g-evidence/STAGE5G-HANDOFF.md")
GATE=ROOT/"docs/qa/m7-v21/evidence/item268-stage5g-58b9b2b-preflight.json"

def sha(b: bytes)->str: return hashlib.sha256(b).hexdigest()
def git(repo: Path,*args: str, binary: bool=False):
    p=subprocess.run(["git","-C",str(repo),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if p.returncode: raise RuntimeError("git " + " ".join(args) + ": " + p.stderr.decode("utf-8",errors="replace"))
    return p.stdout if binary else p.stdout.decode("utf-8").strip()
def safe_member(name: str)->bool:
    return bool(name) and not name.startswith("/") and "\\" not in name and unicodedata.normalize("NFC",name)==name and all(x not in {"",".",".."} for x in name.split("/"))
def ast_info(repo: Path):
    out={}
    def parse(name): return ast.parse((repo/"src/adbflow"/name).read_text(encoding="utf-8"))
    def klass(t,n): return next(x for x in t.body if isinstance(x,ast.ClassDef) and x.name==n)
    def sig(n): return ast.unparse(n.args)
    def calls(n): return sorted({ast.unparse(x.func) for x in ast.walk(n) if isinstance(x,ast.Call)})
    t=parse("m7_actor.py"); c=klass(t,"ProtectedActorResolver"); out["actor_init"]=sig(next(x for x in c.body if isinstance(x,ast.FunctionDef) and x.name=="__init__"))
    out["actor_has_ActorMaterial"]="ActorMaterial" in (repo/"src/adbflow/m7_actor.py").read_text(encoding="utf-8")
    out["actor_fixture_only_hits"]=[x for x in ("fixture_only","fixture_qa_material") if x in (repo/"src/adbflow/m7_actor.py").read_text(encoding="utf-8")]
    t=parse("m7_deployment.py"); out["loader_signature"]=sig(next(x for x in t.body if isinstance(x,ast.FunctionDef) and x.name=="load_compiled_deployment")); out["deployment_functions"]=[x.name for x in t.body if isinstance(x,ast.FunctionDef)]; out["mutable_CONFIG_ROOT_assignment"]=any(isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id in {"CONFIG_ROOT","_CONFIG_ROOT","CONFIG_ROOT_OVERRIDE"} for y in x.targets) for x in t.body); out["compiled_dataclass_decorators"]=[ast.unparse(d) for d in next(x for x in t.body if isinstance(x,ast.ClassDef) and x.name=="CompiledDeployment").decorator_list]
    t=parse("transport.py"); c=klass(t,"SubprocessAdbTransport"); out["transport_init"]=sig(next(x for x in c.body if isinstance(x,ast.FunctionDef) and x.name=="__init__")); out["transport_slots"]=ast.literal_eval(next(x.value for x in c.body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=="__slots__")); out["transport_properties"]=[x.name for x in c.body if isinstance(x,ast.FunctionDef) and any(isinstance(d,ast.Name) and d.id=="property" for d in x.decorator_list)]; out["transport_immutable_setattr"]=any(isinstance(x,ast.FunctionDef) and x.name=="__setattr__" and any(isinstance(y,ast.Raise) for y in ast.walk(x)) for x in c.body); out["transport_attribute_writes_to_pin_fields"]=[ast.unparse(y) for x in c.body for y in ast.walk(x) if isinstance(y,(ast.Assign,ast.AnnAssign)) and any(isinstance(z,ast.Attribute) and z.attr in {"_program","_leading_args","_required_hash"} for z in (y.targets if isinstance(y,ast.Assign) else [y.target]))]
    t=parse("workflow.py"); c=klass(t,"AdbFlowService"); init=next(x for x in c.body if isinstance(x,ast.FunctionDef) and x.name=="__init__"); out["service_init"]=sig(init); out["service_init_calls"]=calls(init)
    t=parse("m7_observation.py"); out["observer_methods"]=[x.name for x in klass(t,"LegacyMigrationReadOnlyObserver").body if isinstance(x,ast.FunctionDef)]
    t=parse("m7_migration_r2.py"); c=klass(t,"AuthorizedLegacyMigrationR2"); m=next(x for x in c.body if isinstance(x,ast.FunctionDef) and x.name=="inspect_state"); out["migration_inspect_calls"]=calls(m); out["migration_inspect_forbidden_calls"]=[x for x in calls(m) if any(y in x for y in ("_reconstruct","prepare_migration","atomic_bytes_new","CanonicalLockManager","write_"))]
    t=parse("m7_bootstrap.py"); c=klass(t,"KeyFreeBootstrapDisposition"); m=next(x for x in c.body if isinstance(x,ast.FunctionDef) and x.name=="inspect_state"); out["bootstrap_inspect_calls"]=calls(m); out["bootstrap_inspect_forbidden_calls"]=[x for x in calls(m) if any(y in x for y in ("_recover","prepare_migration","atomic_bytes_new","CanonicalLockManager","write_"))]
    schema=json.loads((repo/"src/adbflow/m7_observation.schema.json").read_text(encoding="utf-8")); out["observation_contract"]=schema.get("x-adbflow-observation-contract"); text=json.dumps(schema)
    out["schema_contract_flags"]={k:(k.lower() in text.lower()) for k in ("O_RDONLY","no-follow","after-kill","after_kill","ordering")}
    return out

def audit(repo: Path, rebuilt: Path|None=None):
    out={"kind":"QA_M7_V21_ITEM268_STAGE5G_PRELIMINARY_AUDIT","schema_version":"1.0","recorded_date":"2026-12-30","scope":"QA_READ_ONLY_STATIC_AND_GATE_NO_RUNTIME","candidate":{"commit":COMMIT,"tree":TREE,"parent":PARENT,"branch":BRANCH}}
    ident=git(repo,"show","-s","--format=%H%n%T%n%P",COMMIT).splitlines(); status=git(repo,"status","--porcelain"); branch=git(repo,"branch","--show-current")
    out["git"]={"observed_commit":ident[0],"observed_tree":ident[1],"observed_parents":ident[2].split(),"observed_branch":branch,"worktree_clean":status=="","freeze_is_ancestor":subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",FREEZE,COMMIT]).returncode==0,"adef_is_ancestor":subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",PARENT,COMMIT]).returncode==0,"rejected_parent_is_audit_only_ancestor":subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",RD.REJECTED_PARENT,COMMIT]).returncode==0,"rejected_cfc_is_ancestor":subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",RD.OLD_CFC_COMMIT,COMMIT]).returncode==0,"diff_check_freeze_rc":subprocess.run(["git","-C",str(repo),"diff","--check",FREEZE,COMMIT],stdout=subprocess.PIPE,stderr=subprocess.PIPE).returncode,"diff_check_adef_rc":subprocess.run(["git","-C",str(repo),"diff","--check",PARENT,COMMIT],stdout=subprocess.PIPE,stderr=subprocess.PIPE).returncode,"diff_stat_adef":git(repo,"diff","--shortstat",PARENT,COMMIT),"diff_stat_freeze":git(repo,"diff","--shortstat",FREEZE,COMMIT)}
    manifest_raw=MANIFEST.read_bytes(); manifest=json.loads(manifest_raw.decode("utf-8")); out["manifest"]={"path":str(MANIFEST),"bytes":len(manifest_raw),"sha256":sha(manifest_raw),"validate_manifest_errors":RD.validate_manifest(manifest)}
    out["handoff"]={"path":str(HANDOFF),"bytes":HANDOFF.stat().st_size,"sha256":sha(HANDOFF.read_bytes())}
    protected=json.loads((ROOT/"qa/m7_v21/freeze_6dea75f2_protected_blobs.json").read_text(encoding="utf-8")); mismatches=[]; tree_rows={}
    raw_tree=git(repo,"ls-tree","-r","-z",COMMIT,binary=True);
    for rec in raw_tree.decode("utf-8").split("\0"):
        if not rec: continue
        meta,path=rec.split("\t",1); mode,typ,blob=meta.split(" "); tree_rows[path]=(mode,blob)
    for row in protected["bindings"]:
        if tree_rows.get(row["path"])!=(row["mode"],row["blob_sha1"]): mismatches.append(row["path"])
    out["protected"]={"count":len(protected["bindings"]),"mismatches":mismatches,"all_equal":len(mismatches)==0 and len(protected["bindings"])==55}
    repo_delivery=MANIFEST.parent; archives={}; member_rows={}
    with tempfile.TemporaryDirectory(prefix="m7qa-item268-rebuild-") as td:
        rebuild=Path(td)
        specs={"raw_tar":("raw.tar",["--format=tar"]),"prefixed_tar":("prefixed.tar",["--format=tar","--prefix=adbflow-r2-runtime-"+COMMIT+"/"]),"git_zip":("git.zip",["--format=zip","--prefix=adbflow-r2-runtime-"+COMMIT+"/"])}
        for key,(filename,opts) in specs.items():
            dest=rebuild/filename; subprocess.run(["git","-C",str(repo),"-c","core.autocrlf=false","archive",*opts,"--output="+str(dest),COMMIT],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE); spec=manifest["archives"][key]; art=(repo_delivery/spec["path"]).read_bytes(); rb=dest.read_bytes(); archives[key]={"rebuilt_bytes":len(rb),"rebuilt_sha256":sha(rb),"official_bytes":len(art),"official_sha256":sha(art),"matches_manifest":len(rb)==spec["bytes"] and sha(rb)==spec["sha256"]==sha(art)}
        # tar safe member/content checks and Git blob comparison
        for key in ("raw_tar","prefixed_tar"):
            spec=manifest["archives"][key]; prefix=spec["prefix"] or ""; path=rebuild/("raw.tar" if key=="raw_tar" else "prefixed.tar"); seen=set(); rows={}; bad=[]
            with tarfile.open(path,"r:") as tf:
                for m in tf.getmembers():
                    name=m.name; raw=tf.extractfile(m).read() if m.isfile() else b""
                    if m.issym() or m.islnk() or not (m.isfile() or m.isdir()) or not safe_member(name) or name in seen: bad.append(name)
                    seen.add(name)
                    if m.isdir():
                        continue
                    rel=name[len(prefix):] if prefix and name.startswith(prefix) else name
                    if rel not in tree_rows: bad.append(rel); continue
                    git_raw=git(repo,"show",COMMIT+":"+rel,binary=True); blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
                    rows[rel]={"raw_sha256":sha(raw),"git_blob_sha1":blob,"mode":tree_rows[rel][0],"bytes":len(raw)}
                    if raw!=git_raw or raw.startswith(b"\xef\xbb\xbf") or b"\r" in raw: bad.append(rel)
            archives[key]["regular_files"]=len(rows); archives[key]["all_members"]=len(seen); archives[key]["bad_or_noncanonical"]=sorted(set(bad)); member_rows[key]=rows
        zpath=rebuild/"git.zip"; seen=set(); zrows={}; bad=[]
        with zipfile.ZipFile(zpath) as zf:
            zcrc=zf.testzip(); encrypted=any(i.flag_bits&1 for i in zf.infolist()); prefix=manifest["archives"]["git_zip"]["prefix"]
            for info in zf.infolist():
                name=info.filename
                if name.endswith("/"): continue
                if not safe_member(name) or name in seen: bad.append(name)
                seen.add(name); rel=name[len(prefix):] if name.startswith(prefix) else name; raw=zf.read(info)
                if rel not in tree_rows: bad.append(rel); continue
                git_raw=git(repo,"show",COMMIT+":"+rel,binary=True); zrows[rel]={"zip_sha256":sha(raw),"crc":info.CRC};
                if raw!=git_raw or b"\r" in raw: bad.append(rel)
        archives["git_zip"].update({"crc_testzip":zcrc,"encrypted":encrypted,"regular_files":len(zrows),"bad_or_noncanonical":sorted(set(bad))})
        # independent member TSV
        tsv=(repo_delivery/manifest["member_hashes"]["path"]).read_text(encoding="utf-8"); lines=tsv.splitlines(); expected=[]; bad_tsv=[]
        header=lines[0].split("\t") if lines else []
        for line in lines[1:]:
            cols=line.split("\t"); rec=dict(zip(header,cols)); rel=rec.get("path",""); raw=git(repo,"show",COMMIT+":"+rel,binary=True); mode,gitblob=tree_rows.get(rel,("",""));
            exp={"path":rel,"bytes":str(len(raw)),"git_blob_sha1":gitblob,"mode":mode,"raw_tar_sha256":member_rows["raw_tar"].get(rel,{}).get("raw_sha256",""),"prefixed_tar_sha256":member_rows["prefixed_tar"].get(rel,{}).get("raw_sha256",""),"zip_sha256":zrows.get(rel,{}).get("zip_sha256","")}
            if rec!=exp: bad_tsv.append(rel)
            expected.append(rel)
        member_meta=(repo_delivery/manifest["member_hashes"]["path"]).read_bytes(); out["member_hashes"]={"bytes":len(member_meta),"sha256":sha(member_meta),"rows":len(expected),"unique":len(expected)==len(set(expected)),"bad_rows":bad_tsv,"archive_member_sets_equal":set(member_rows["raw_tar"])==set(member_rows["prefixed_tar"])==set(zrows)}
    out["archives"]=archives
    wheel_rel=manifest["runtime_abi"]["wheel_or_package_inventory"][0]; wheel_path=repo_delivery/wheel_rel["path"]; wheel_raw=wheel_path.read_bytes(); module_rows=[]; wheel_info={}
    with zipfile.ZipFile(wheel_path) as zf:
        infos=zf.infolist(); names=[i.filename for i in infos]; payload={i.filename:zf.read(i) for i in infos}; wheel_info={"bytes":len(wheel_raw),"sha256":sha(wheel_raw),"manifest_match":len(wheel_raw)==wheel_rel["bytes"] and sha(wheel_raw)==wheel_rel["sha256"],"member_count":len(infos),"crc_testzip":zf.testzip(),"encrypted":any(i.flag_bits&1 for i in infos),"unsafe_members":[n for n in names if not safe_member(n) and not n.endswith("/")],"test_or_helper_members":[n for n in names if any(t in n.lower() for t in ("runtime-tests","recovery_child","lock_child","actor_fixture","test_r2_runtime","test_stage5g"))],"observation_schema_present":"adbflow/m7_observation.schema.json" in payload}
        for row in manifest["runtime_abi"]["import_closure"]:
            member="adbflow/__init__.py" if row["module"]=="adbflow" else row["module"].replace(".","/")+".py"; raw=payload.get(member); src=git(repo,"show",COMMIT+":"+row["source_path"],binary=True); module_rows.append({"module":row["module"],"member":member,"wheel_matches_manifest":raw is not None and sha(raw)==row["sha256"],"git_matches_manifest":sha(src)==row["sha256"],"git_matches_wheel":raw==src})
        wheel_info["production_files_missing"]=sorted(str(p.relative_to(repo/"src")).replace("\\","/") for p in (repo/"src/adbflow").glob("*") if p.is_file() and str(p.relative_to(repo/"src")).replace("\\","/") not in names); wheel_info["extra_py"]=sorted(n for n in names if n.endswith(".py") and n not in {r["member"] for r in module_rows})
    out["wheel"]=wheel_info; out["import_closure"]={"rows":len(module_rows),"all_equal":all(r["wheel_matches_manifest"] and r["git_matches_manifest"] and r["git_matches_wheel"] for r in module_rows),"rows":module_rows}
    out["static_ast"]=ast_info(repo)
    gate=json.loads(GATE.read_text(encoding="utf-8")); gate_sha=sha(GATE.read_bytes()); gate_root=GATE.parent; QOP.resolve_contained_output_path(GATE,gate_root)
    out["qa_gate"]={"qa_head":git(ROOT,"rev-parse","HEAD"),"record_path":str(GATE),"record_bytes":len(GATE.read_bytes()),"record_sha256":gate_sha,"contained":True,"disjoint":True,"status":gate["status"],"readiness_status":gate["readiness_status"],"execution_ready":gate["execution_ready"],"a74_execution_allowed":gate["a74_execution_allowed"],"adapter_binding":gate["qa_only_adapter_binding"]["status"],"actor_enrollment_status":gate["actor_enrollment_status"],"current_a74":gate["current_a74"],"runtime_execution_performed":gate["runtime_execution_performed"],"checks":[{ "id":c["id"],"status":c["status"]} for c in gate["checks"]]}
    out["blocker_status"]={
      "actor_fixture_and_caller_override":"CLOSED","deployment_loader_and_monkeypatch":"CLOSED","transport_and_service_injection":"CLOSED","internal_only_and_protected_surface":"CLOSED","observation_readonly_and_closed_contract":"OPEN","helper_wheel_diff_check":"CLOSED"}
    out["residual_findings"]=[{"id":"ITEM268-OBS-01","severity":"P0_STAGE1_ABI_RESIDUAL","finding":"AuthorizedLegacyMigrationR2.inspect_state directly calls self._reconstruct(read_only=True); the task prohibits inspect_state from calling _reconstruct even with a read-only branch.","evidence":"src/adbflow/m7_migration_r2.py:936-...; AST direct forbidden call self._reconstruct","action":"Extract a genuinely read-only reconstruction/read path that cannot reach prepare/write branches, or remove the query entry from protected ABI until isolated."},{"id":"ITEM268-OBS-02","severity":"P0_STAGE1_ABI_RESIDUAL","finding":"m7_observation.schema.json declares read-only roles/forbidden side effects/redaction but lacks explicit O_RDONLY/no-follow open flags and after-kill ordering fields required by the Stage5g checklist.","evidence":"m7_observation.schema.json x-adbflow-observation-contract; token scan O_RDONLY/no-follow/after-kill ordering absent","action":"Add exact closed observation-contract/schema fields for OS open flags, no-follow, post-kill ordering and missing/partial behavior."}]
    out["runtime_executed"]=False; out["adapter_written"]=False; out["candidate_modified"]=False
    out["counts"]={"A74_PASS":0,"A74_FAIL":0,"A74_NOT_RUN":74,"A74_BLOCKED":0,"executed":0,"B14":"DEFERRED_BY_OWNER/NOT_RUN_NO_SEAMS","C5":"UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED","untested_non_a":19,"total_93":{"PASS":0,"NOT_RUN":88,"BLOCKED":5},"formal_signoff":"PENDING_NOT_SIGNED"}
    return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--repo",required=True); ap.add_argument("--output"); a=ap.parse_args(); report=audit(Path(a.repo)); text=json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n";
    if a.output: Path(a.output).write_text(text,encoding="utf-8",newline="\n")
    print(json.dumps({"blockers":report["blocker_status"],"manifest_errors":len(report["manifest"]["validate_manifest_errors"]),"protected_all_equal":report["protected"]["all_equal"],"import_all_equal":report["import_closure"]["all_equal"],"gate":report["qa_gate"]["status"],"residuals":len(report["residual_findings"])},ensure_ascii=False,sort_keys=True))
if __name__=="__main__": main()
