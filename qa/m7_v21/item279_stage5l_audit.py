from __future__ import annotations
import argparse, ast, hashlib, json, os, re, subprocess, sys, tarfile, tempfile, unicodedata, zipfile
from pathlib import Path
from typing import Any
from qa.m7_v21 import runtime_candidate_delivery as RD
from qa.m7_v21 import qa_output_paths as QOP

ROOT=Path(__file__).resolve().parents[2]
COMMIT="1e9b781c1c7546c81efa387856946a51054d7d3f"
TREE="ffb312f17a2b1a5225e13a24f06fac10b60febc5"
PARENT="369634a83081755de8dfb0dc54f77ce79495a587"
FREEZE="6dea75f225b86252130b02be914828727a85187a"
FROZEN_TREE="51632f327fa57d524b8c77ea8644e310954906c1"
BRANCH="Xiaowei/adbflow-v22-r2-runtime-6dea"
MANIFEST=Path("C:/Users/admin38/.orca/bots/workflow-automation-lead/reports/item177-runtime-6dea-stage5l-evidence/stage1-production-abi/stage1-tentative-manifest.json")
STAGE1_REPORT=MANIFEST.parent/"STAGE1_PRELIMINARY_ABI_REPORT.md"
HANDOFF=MANIFEST.parent.parent/"STAGE5L-HANDOFF.md"
CLOSURE_TABLE=MANIFEST.parent.parent/"STAGE5L-OBS02-BDF-CLOSURE-TABLE.md"
GATE=ROOT/"docs/qa/m7-v21/evidence/item279-stage5l-1e9b781c-preflight.json"
RULING=Path("C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-m7-observation-contract-1.2-ruling.md")
CLARIFICATION=Path("C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-m7-observation-contract-1.2-clarification.md")
CLARIFICATION2=Path("C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-m7-observation-contract-1.2-clarification-2.md")
CLARIFICATION3=Path("C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-m7-observation-contract-1.2-clarification-3.md")
CLARIFICATION2_VECTOR="8b21e16291911f945c3132d3350cade3db513305fa6fe82b0692f579318454e5"
COMPILED_ROOT_ID="adbflow.r2.compiled_fixed_root.owner_trust_config.v1"
COMPILED_EXPECTED_PIN="07c07026b878e6795556d62d3e569b52ec259b7cb44f5f951214aacacb790456"
EXPECTED_RULING_SHA="3ceee037be91acc840559c85a44428b4c5fe0b2961990fc4dcebbe960d5be767"
EXPECTED_CLARIFICATION_SHA="dfa295f851cfb7664c7985772928d132437d91f23f907f4658cf5102dab172ec"
EXPECTED_CLARIFICATION2_SHA="f58115c451fc26ef238ba704c1d519365c651bc28731ec1aa80d8823e77c5270"
EXPECTED_CLARIFICATION3_SHA="fe77bd2e936ffda21376aa75fdf76144cc1633261bd47becdc1291800cfe610c"
EXPECTED_MANIFEST_BYTES=122080
EXPECTED_MANIFEST_SHA="d1f15f1ffcb6e200a9f659723ab0098c7d629c0739542c0e98bc6d5a44c3591e"
EXPECTED_STAGE1_REPORT_SHA="19a76560ecd413111af90b3fe593cbca5967f0976b50d8cc7038b1d6ff39076c"

RULING_ADS_FIELDS={
    "follow_links":False,
    "alternate_data_stream_policy":"REJECT_ANY_ALTERNATE_DATA_STREAM",
    "ads_check_required":True,
    "ads_rejection_code":"OBS_REJECT_ADS",
    "result_fields":["alternate_stream_count:int|null","ads_check_status:CLEAR|DETECTED|NOT_APPLICABLE"],
}
RULING_ROOT_FIELDS={
    "root_confinement_required":True,
    "root_confinement_mode":"STRICT_FIXED_ROOT_NO_ESCAPE",
    "root_binding_digest":"T_HEX64_RECOMPUTED_FROM_PROTECTED_ROOT_AND_COMPILED_DEPLOYMENT_NOT_CALLER",
    "path_policy":{
        "path_kind":"RELATIVE_CANONICAL","segment_separator":"POSIX_SLASH_ONLY",
        "allow_absolute":False,"allow_drive_relative":False,"allow_unc":False,
        "allow_dotdot":False,"allow_empty_segment":False,"allow_trailing_separator":False,
        "allow_reparse_ancestor":False,"allow_symlink":False,"allow_ads_component":False,
        "max_segments":8,"normalize_before_check":True,
    },
    "rejection_code":"OBS_REJECT_ROOT_CONFINEMENT_PATH_ESCAPE",
    "rejection_stage":"PATH_VALIDATION",
}
RULING_READ_EVENTS=[
    "OBS_QUERY_STARTED","OBS_BEFORE_LSTAT","OBS_OPEN_READ_ONLY",
    "OBS_HANDLE_IDENTITY_VERIFIED","OBS_READ","OBS_AFTER_LSTAT",
    "OBS_IDENTITY_COMPARED","OBS_CLOSE_HANDLE","OBS_CLOSE_VERIFIED",
    "OBS_QUERY_COMPLETED",
]
RULING_READ_FLAGS={
    "open_mode":"READ_ONLY_NO_FOLLOW",
    "before_lstat_required":True,"after_lstat_required":True,
    "handle_identity_check_required":True,"close_verification_required":True,
    "before_lstat_before_open":True,"handle_identity_before_read":True,
    "after_lstat_after_read":True,"close_after_read_and_after_lstat":True,
    "no_read_after_close":True,"before_after_lstat_identity_equal":True,
    "handle_identity_equals_lstat_identity":True,"close_handle_identity_verified":True,
}
RULING_IDENTITY_FIELDS=[
    "root_binding_digest","volume_or_device_id","file_id_or_inode","file_type",
    "size_bytes","link_count","reparse_or_alias_state",
]
RULING_REJECTION_CODES=[
    "OBS_REJECT_MISSING","OBS_REJECT_PARTIAL","OBS_REJECT_CORRUPT","OBS_REJECT_OPEN_FAILED",
    "OBS_REJECT_READ_FAILED","OBS_REJECT_ROOT_CONFINEMENT_PATH_ESCAPE","OBS_REJECT_REPARSE_OR_LINK",
    "OBS_REJECT_ADS","OBS_REJECT_ACL_NOT_OWNER_ONLY","OBS_REJECT_IDENTITY_MISMATCH",
    "OBS_REJECT_HANDLE_IDENTITY_MISMATCH","OBS_REJECT_BEFORE_AFTER_MISMATCH",
    "OBS_REJECT_CLOSE_UNVERIFIED","OBS_REJECT_AFTER_KILL_ORDERING",
    "OBS_REJECT_WAIT_REAP_NOT_COMPLETED","OBS_REJECT_UNSUPPORTED_PLATFORM",
]
RULING_REJECTION_STAGES=[
    "PATH_VALIDATION","BEFORE_OPEN","OPEN","HANDLE_IDENTITY","READ","AFTER_LSTAT",
    "IDENTITY_COMPARE","CLOSE","WAIT_REAP","AFTER_KILL_ORDER",
]
RULING_WAIT_FIELDS={
    "external_kill_actor":"INDEPENDENT_QA_OS_PROCESS","candidate_runs_kill":False,
    "wait_reap_required":True,"wait_reap_completed":True,
    "wait_reap_result":["REAPED_TERMINATED","REAPED_ALREADY_TERMINATED"],
    "post_kill_termination_observed":True,"wait_reap_event":"OBS_WAIT_REAP_COMPLETED",
}
RULING_AFTER_KILL_EVENTS=[
    "OBS_BEFORE_EXTERNAL_KILL","OBS_EXTERNAL_KILL_SENT","OBS_WAIT_REAP_COMPLETED",
    "OBS_POST_KILL_TERMINATION_VERIFIED","OBS_POST_KILL_BEFORE_QUERY",*RULING_READ_EVENTS,
    "OBS_AFTER_QUERY_IDENTITY_COMPARED",
]
CLARIFICATION_CODE_STAGE_MAP={
    "OBS_REJECT_MISSING":"BEFORE_OPEN",
    "OBS_REJECT_PARTIAL":"READ",
    "OBS_REJECT_CORRUPT":"READ",
    "OBS_REJECT_OPEN_FAILED":"OPEN",
    "OBS_REJECT_READ_FAILED":"READ",
    "OBS_REJECT_ROOT_CONFINEMENT_PATH_ESCAPE":"PATH_VALIDATION",
    "OBS_REJECT_REPARSE_OR_LINK":"PATH_VALIDATION",
    "OBS_REJECT_ADS":"PATH_VALIDATION",
    "OBS_REJECT_ACL_NOT_OWNER_ONLY":"BEFORE_OPEN",
    "OBS_REJECT_IDENTITY_MISMATCH":"AFTER_LSTAT",
    "OBS_REJECT_HANDLE_IDENTITY_MISMATCH":"HANDLE_IDENTITY",
    "OBS_REJECT_BEFORE_AFTER_MISMATCH":"IDENTITY_COMPARE",
    "OBS_REJECT_CLOSE_UNVERIFIED":"CLOSE",
    "OBS_REJECT_AFTER_KILL_ORDERING":"AFTER_KILL_ORDER",
    "OBS_REJECT_WAIT_REAP_NOT_COMPLETED":"WAIT_REAP",
    "OBS_REJECT_UNSUPPORTED_PLATFORM":"PATH_VALIDATION",
}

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
    t=parse("m7_observation.py"); oc=klass(t,"LegacyMigrationReadOnlyObserver"); inspect=next(x for x in oc.body if isinstance(x,ast.FunctionDef) and x.name=="inspect_state"); out["observer_methods"]=[x.name for x in oc.body if isinstance(x,ast.FunctionDef)]; out["observer_inspect_calls"]=calls(inspect)
    t=parse("m7_migration_r2.py"); c=klass(t,"AuthorizedLegacyMigrationR2"); mi=next((x for x in c.body if isinstance(x,ast.FunctionDef) and x.name=="inspect_state"),None); out["migration_class_exposes_inspect_state"]=mi is not None; out["migration_inspect_calls"]=calls(mi) if mi else []; out["migration_inspect_forbidden_calls"]=[x for x in out["migration_inspect_calls"] if any(y in x for y in ("_reconstruct","prepare_migration","atomic_bytes_new","CanonicalLockManager","write_"))]
    t=parse("m7_bootstrap.py"); c=klass(t,"KeyFreeBootstrapDisposition"); m=next(x for x in c.body if isinstance(x,ast.FunctionDef) and x.name=="inspect_state"); out["bootstrap_inspect_calls"]=calls(m); out["bootstrap_inspect_forbidden_calls"]=[x for x in calls(m) if any(y in x for y in ("_recover","prepare_migration","atomic_bytes_new","CanonicalLockManager","write_"))]
    t=parse("m7_readonly_observation.py"); imports=[]
    for x in t.body:
        if isinstance(x,ast.ImportFrom): imports.append(x.module or "")
        elif isinstance(x,ast.Import): imports.extend(a.name for a in x.names)
    out["readonly_imports"]=sorted(set(imports)); all_calls=sorted({ast.unparse(x.func) for x in ast.walk(t) if isinstance(x,ast.Call)}); out["readonly_calls"]=all_calls
    names={"_reconstruct","prepare_migration","atomic_bytes_new","CanonicalLockManager","write_text","write_bytes","mkdir","unlink","remove_file","replace","rename","acquire"}
    out["readonly_mutating_or_authority_calls"]=[c for c in all_calls if c.split(".")[-1] in names and not (c.endswith(".replace") and "utc_now" in c)]
    out["readonly_fdopen_calls"]=[ast.unparse(x) for x in ast.walk(t) if isinstance(x,ast.Call) and ast.unparse(x.func)=="os.fdopen"]
    out["readonly_os_open_calls"]=[ast.unparse(x) for x in ast.walk(t) if isinstance(x,ast.Call) and ast.unparse(x.func)=="os.open"]
    schema=json.loads((repo/"src/adbflow/m7_observation.schema.json").read_text(encoding="utf-8")); contract=schema.get("x-adbflow-observation-contract"); out["observation_contract"]=contract; contract_text=json.dumps(contract,ensure_ascii=False).lower()
    keys=set(contract) if isinstance(contract,dict) else set(); out["schema_contract_flags"]={"version_1_2":isinstance(contract,dict) and contract.get("schema_version")=="1.2","contract_closed_keys":keys=={"schema_version","roles","external_read_only_path","read_open_flags","root_confinement","ads_rejection","read_lifecycle","closed_rejection_codes","after_kill_ordering","dto_contract"},"OR_RDONLY":("o_rdonly" in contract_text and "generic_read" in contract_text),"no_follow":("no_follow" in contract_text and ("file_flag_open_reparse_point" in contract_text or "o_nofollow" in contract_text)),"reparse_rejection":("reparse" in contract_text),"ads_or_alternate_stream":("ads" in contract_text or "alternate_stream" in contract_text),"root_confined":("root_confined" in contract_text or "root-confined" in contract_text or "root confined" in contract_text),"path_escape_rejection":("path_escape" in contract_text or "path escape" in contract_text or "root_confinement" in contract_text),"open_read_close_invariants":("open_read_close" in contract_text or "open<read<close" in contract_text or "open_before_read" in contract_text),"rejection_codes":("rejection_code" in contract_text or "reject_codes" in contract_text or "error_codes" in contract_text),"after_kill_ordering_present":isinstance(contract,dict) and "after_kill_ordering" in contract,"wait_or_reap_explicit":("reap" in contract_text or "waitpid" in contract_text or "wait_for_exit" in contract_text),"forbidden_side_effects_and_redaction":("forbidden_side_effects" in contract_text and "redaction" in contract_text)}
    return out

MISSING="<MISSING_FIELD>"

def mismatch(pointer: str, expected: Any, actual: Any, finding: str) -> dict[str, Any]:
    return {"pointer":pointer,"expected":expected,"actual":actual,"finding":finding}

def token_lines(path: Path, tokens: list[str]) -> dict[str,list[int]]:
    lines=path.read_text(encoding="utf-8").splitlines()
    return {t:[i+1 for i,line in enumerate(lines) if t in line] for t in tokens}


class QAJsonSchema:
    """Independent evaluator for the JSON Schema keywords used by m7 observation DTOs."""
    def __init__(self, bundle: dict[str, Any]): self.bundle = bundle
    @staticmethod
    def same(a: Any, b: Any) -> bool: return type(a) is type(b) and a == b
    @staticmethod
    def typed(value: Any, name: str) -> bool:
        return {"object": isinstance(value, dict), "array": isinstance(value, list),
                "string": type(value) is str, "integer": type(value) is int,
                "number": type(value) in (int, float), "boolean": type(value) is bool,
                "null": value is None}.get(name, False)
    def resolve(self, ref: str) -> Any:
        if not ref.startswith("#/"): raise KeyError(ref)
        cur: Any = self.bundle
        for part in ref[2:].split("/"):
            key = part.replace("~1", "/").replace("~0", "~")
            cur = cur[key]
        return cur
    def eval(self, value: Any, schema: Any, path: str, errors: list[str]) -> None:
        if schema is True: return
        if schema is False: errors.append(path + ": false") ; return
        if "$ref" in schema: self.eval(value, self.resolve(schema["$ref"]), path, errors)
        if "type" in schema:
            names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
            if not any(self.typed(value, n) for n in names): errors.append(path + ": type"); return
        if "const" in schema and not self.same(value, schema["const"]): errors.append(path + ": const")
        if "enum" in schema and not any(self.same(value, x) for x in schema["enum"]): errors.append(path + ": enum")
        if isinstance(value, str):
            if "pattern" in schema and re.search(schema["pattern"], value) is None: errors.append(path + ": pattern")
            if len(value) < schema.get("minLength", 0): errors.append(path + ": minLength")
            if "maxLength" in schema and len(value) > schema["maxLength"]: errors.append(path + ": maxLength")
        if type(value) in (int, float):
            if "minimum" in schema and value < schema["minimum"]: errors.append(path + ": minimum")
            if "maximum" in schema and value > schema["maximum"]: errors.append(path + ": maximum")
        if isinstance(value, list):
            if len(value) < schema.get("minItems", 0): errors.append(path + ": minItems")
            if "maxItems" in schema and len(value) > schema["maxItems"]: errors.append(path + ": maxItems")
            if schema.get("uniqueItems"):
                enc = [json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for x in value]
                if len(enc) != len(set(enc)): errors.append(path + ": uniqueItems")
            if "items" in schema:
                for i, x in enumerate(value): self.eval(x, schema["items"], path + f"[{i}]", errors)
        if isinstance(value, dict):
            props = schema.get("properties", {})
            for key in schema.get("required", []):
                if key not in value: errors.append(path + ": missing " + key)
            for key, item in value.items():
                if key in props: self.eval(item, props[key], path + "." + key, errors)
                elif schema.get("additionalProperties") is False: errors.append(path + ": extra " + key)
                elif isinstance(schema.get("additionalProperties"), dict): self.eval(item, schema["additionalProperties"], path + "." + key, errors)
        for child in schema.get("allOf", []): self.eval(value, child, path, errors)
        for kw in ("anyOf", "oneOf"):
            if kw in schema:
                matches = 0
                for child in schema[kw]:
                    nested: list[str] = []; self.eval(value, child, path, nested); matches += int(not nested)
                if (kw == "anyOf" and matches == 0) or (kw == "oneOf" and matches != 1): errors.append(path + ": " + kw)
        if "not" in schema:
            nested = []; self.eval(value, schema["not"], path, nested)
            if not nested: errors.append(path + ": not")
        if "if" in schema:
            nested = []; self.eval(value, schema["if"], path, nested)
            branch = schema.get("then") if not nested else schema.get("else")
            if branch is not None: self.eval(value, branch, path, errors)
    def check(self, value: Any, definition: str) -> list[str]:
        errors: list[str] = []; self.eval(value, self.bundle["$defs"][definition], "$", errors); return errors

def _schema_ref(root: dict[str,Any], ref: str) -> dict[str,Any]:
    if not ref.startswith("#/"):
        raise ValueError(ref)
    node: Any=root
    for part in ref[2:].split("/"):
        node=node[part.replace("~1","/").replace("~0","~")]
    if not isinstance(node,dict):
        raise ValueError(ref)
    return node

def contract_matches_own_schema(value: Any, node: dict[str,Any], root: dict[str,Any]) -> bool:
    if "$ref" in node:
        node=_schema_ref(root,node["$ref"])
    if "const" in node and value!=node["const"]:
        return False
    if isinstance(value,dict):
        props=node.get("properties")
        required=node.get("required")
        if isinstance(required,list) and set(value)!=set(required):
            return False
        if isinstance(props,dict):
            for k,v in value.items():
                if k not in props or not contract_matches_own_schema(v,props[k],root):
                    return False
    return True

def closed_object_violations(value: Any, pointer: str="") -> list[str]:
    bad=[]
    if isinstance(value,dict):
        if value.get("type")=="object" or "properties" in value:
            if value.get("additionalProperties") is not False:
                bad.append(pointer or "/")
        for k,v in value.items():
            bad.extend(closed_object_violations(v,pointer+"/"+str(k)))
    elif isinstance(value,list):
        for i,v in enumerate(value):
            bad.extend(closed_object_violations(v,pointer+"/"+str(i)))
    return bad

def audit_contract_1_2(repo: Path) -> dict[str,Any]:
    schema_path=repo/"src/adbflow/m7_observation.schema.json"
    raw=schema_path.read_bytes()
    schema=json.loads(raw.decode("utf-8"))
    contract=schema["x-adbflow-observation-contract"]
    defs=schema["$defs"]
    obs_defs=("bootstrap_disposition_observation","legacy_migration_observation")
    ads=contract["ads_rejection"]
    root_conf=contract["root_confinement"]
    life=contract["read_lifecycle"]
    rejected=contract["closed_rejection_codes"]
    wait=contract["after_kill_ordering"]

    # A. ADS: compare exact ruling field names, enums and result columns.
    a=[]
    for key,expected in (
        ("alternate_data_stream_policy",RULING_ADS_FIELDS["alternate_data_stream_policy"]),
        ("ads_check_required",RULING_ADS_FIELDS["ads_check_required"]),
        ("ads_rejection_code",RULING_ADS_FIELDS["ads_rejection_code"]),
    ):
        actual=ads.get(key,contract.get(key,MISSING))
        a.append(mismatch("/x-adbflow-observation-contract/ads_rejection/"+key,expected,actual,"ruling field absent or differently named"))
    a.append(mismatch("/x-adbflow-observation-contract/ads_rejection/reject_code/const","OBS_REJECT_ADS",ads.get("reject_code"),"candidate invents OBS_REJECT_ADS_PRESENT alias; exact ruling rejects aliases"))
    a.append(mismatch("/x-adbflow-observation-contract/ads_rejection/allowed_stream_names/const","<ABSENT>",ads.get("allowed_stream_names"),"ruling specifies no allowed_stream_names policy. Nuance: ::$DATA is the NTFS unnamed default DATA stream, not a named alternate stream; excluding it in enumeration is not by itself an ADS-policy contradiction, but candidate adds an unrequired allow-list and lacks the required policy/result enum."))
    for name in obs_defs:
        for field in ("alternate_stream_count","ads_check_status"):
            a.append(mismatch(f"/$defs/{name}/properties/{field}","required machine result field",MISSING if field not in defs[name].get("properties",{}) else "present","successful observation DTO lacks exact ADS result field"))
    a.append(mismatch("/$defs/read_only_ads_rejection_contract/properties/reject_code/const","OBS_REJECT_ADS",defs["read_only_ads_rejection_contract"]["properties"]["reject_code"]["const"],"schema self-consistently locks the wrong alias"))
    a.append(mismatch("/$defs/read_only_ads_rejection_contract/properties/alternate_data_stream_policy","required safety policy field",MISSING,"schema policy object cannot express required ADS policy"))
    src=repo/"src/adbflow/state.py"
    a.append(mismatch("src/adbflow/state.py::_windows_alternate_stream_count","non-Windows result NOT_APPLICABLE with alternate_stream_count=null", "returns integer 0 when os.name != 'nt'","source has no NOT_APPLICABLE/null representation; 0 on unsupported platform would impersonate a successful ADS check if used as result"))

    # B. Root confinement and exact relative path policy.
    b=[]
    for key,expected in RULING_ROOT_FIELDS.items():
        actual=root_conf.get(key,MISSING)
        b.append(mismatch("/x-adbflow-observation-contract/root_confinement/"+key,expected,actual,"required exact root-confinement field missing or incompatible"))
    b.append(mismatch("/x-adbflow-observation-contract/root_confinement/reject_code/const","OBS_REJECT_ROOT_CONFINEMENT_PATH_ESCAPE",root_conf.get("reject_code"),"candidate alias OBS_REJECT_PATH_ESCAPE is not allowed"))
    b.append(mismatch("/x-adbflow-observation-contract/root_confinement/segment_reject_code/const","<ABSENT>",root_conf.get("segment_reject_code"),"candidate adds OBS_REJECT_PATH_SEGMENT_INVALID alias"))
    for key,expected in RULING_ROOT_FIELDS["path_policy"].items():
        actual=root_conf.get(key,MISSING)
        b.append(mismatch("/x-adbflow-observation-contract/root_confinement/"+key,expected,actual,"ruling requires field inside closed path_policy, not candidate alias"))
    b.append(mismatch("/$defs/read_only_root_confinement_contract/required","ruling exact root/path policy keys",defs["read_only_root_confinement_contract"].get("required"),"closed schema encodes a different contract"))
    b.append(mismatch("/$defs/read_only_root_confinement_contract/properties/root_binding_digest","T_HEX64 recomputed from protected root and compiled deployment",MISSING,"no root binding digest exists in schema or contract"))
    # C. Read-only lifecycle events, flags and identity.
    c=[]
    c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/ordered_events",RULING_READ_EVENTS,life.get("ordered_events"),"candidate has 7 legacy aliases and closes before after-lstat/identity comparison"))
    c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/required_relation","exact ruling event sequence",life.get("required_relation"),"free-text relation locks wrong order"))
    for field,expected in RULING_READ_FLAGS.items():
        actual=life.get(field,MISSING)
        if actual!=expected:
            c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/"+field,expected,actual,"ruling invariant missing or incompatible"))
    c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/lstat_identity_fields",RULING_IDENTITY_FIELDS,life.get("lstat_identity_fields"),"identity omits root binding, normalized file type, reparse/alias state; includes time-based mtime_ns"))
    c.append(mismatch("/$defs/read_only_file_lifecycle_trace/properties/ordered_events/const",RULING_READ_EVENTS,defs["read_only_file_lifecycle_trace"]["properties"]["ordered_events"]["const"],"closed trace schema locks candidate's wrong event order"))
    c.append(mismatch("/$defs/read_only_lstat_identity/properties",RULING_IDENTITY_FIELDS,list(defs["read_only_lstat_identity"].get("properties",{})),"wrong identity columns; time and OS stat mode are not the required normalized identity"))
    c.append(mismatch("/$defs/read_only_lifecycle_handle_identity/properties",RULING_IDENTITY_FIELDS,list(defs["read_only_lifecycle_handle_identity"].get("properties",{})),"handle schema contains policy booleans instead of required identity fields"))

    # D. Closed rejection codes and stages.
    d=[]
    actual_codes=rejected.get("codes",[])
    missing_codes=[x for x in RULING_REJECTION_CODES if x not in actual_codes]
    extra_codes=[x for x in actual_codes if x not in RULING_REJECTION_CODES]
    d.append(mismatch("/x-adbflow-observation-contract/closed_rejection_codes/codes",RULING_REJECTION_CODES,actual_codes,"candidate declares 23 codes with invented aliases; exact ruling allows only 16"))
    d.append({"pointer":"/x-adbflow-observation-contract/closed_rejection_codes/codes","missing_required":missing_codes,"extra_forbidden_aliases":extra_codes})
    d.append(mismatch("/$defs/read_only_rejection_code/enum",RULING_REJECTION_CODES,defs["read_only_rejection_code"].get("enum"),"closed rejection code schema repeats wrong 23-code enum"))
    d.append(mismatch("/$defs/read_only_rejection_record/properties/reject_stage/enum",RULING_REJECTION_STAGES,defs["read_only_rejection_record"]["properties"]["reject_stage"].get("enum"),"candidate has 12 stages, not exact ruling 10"))
    d.append(mismatch("/x-adbflow-observation-contract/closed_rejection_codes/code_stage_map","code-to-exact-stage mapping using ruling stages",rejected.get("code_stage_map"),"candidate maps aliases to ROOT_CONFINEMENT/ADS_REJECTION etc, not PATH_VALIDATION/OPEN/etc"))
    d.append(mismatch("/$defs/read_only_observation_outcome_contract/oneOf","success rejection_code=null and rejection_stage=null; failure code and required stage",defs["read_only_observation_outcome_contract"].get("oneOf"),"outcome object carries rejection_code but no rejection_stage nullability; separate failure record carries reject_stage"))
    d.append(mismatch("/$defs/read_only_rejection_record/properties/rejection_detail","redacted fixed code/digest only",MISSING if "rejection_detail" not in defs["read_only_rejection_record"].get("properties",{}) else "present","schema has public_message_redacted/path_class but no exact rejection_detail field; cannot verify ruling detail shape"))
    d.append(mismatch("/$defs/read_only_rejection_record/required","failure requires exact rejection_stage; success has stage null",defs["read_only_rejection_record"].get("required"),"separate rejection record has stage only on failure object; wrong field name reject_stage"))

    # E. Explicit external wait/reap fact and full after-kill order.
    e=[]
    for key,expected in RULING_WAIT_FIELDS.items():
        if key=="candidate_runs_kill" and wait.get(key) is False:
            continue
        actual=wait.get(key,MISSING)
        if actual!=expected:
            e.append(mismatch("/x-adbflow-observation-contract/after_kill_ordering/"+key,expected,actual,"ruling wait/reap field missing, wrong-named, or wrong value"))
    e.append(mismatch("/x-adbflow-observation-contract/after_kill_ordering/ordered_events",RULING_AFTER_KILL_EVENTS,wait.get("ordered_events"),"candidate uses 7 QA_* aliases and omits all 10 read path events; lacks OBS_* ruling sequence"))
    e.append(mismatch("/x-adbflow-observation-contract/after_kill_ordering/wait_reap_completed_event/const","OBS_WAIT_REAP_COMPLETED",wait.get("wait_reap_completed_event"),"candidate uses forbidden QA_WAIT_REAP_COMPLETED alias"))
    e.append(mismatch("/$defs/qa_external_kill_observation_contract/properties/wait_reap_completed/const","const true",defs["qa_external_kill_observation_contract"]["properties"]["wait_reap_completed"],"machine schema allows false via generic boolean; only hand validator rejects false"))
    e.append(mismatch("/$defs/qa_external_kill_observation_contract/properties/ordered_events/const",RULING_AFTER_KILL_EVENTS,defs["qa_external_kill_observation_contract"]["properties"]["ordered_events"]["const"],"closed observation schema locks wrong alias sequence"))

    # F. Whole closed schema/contract conformance.
    closure_bad=closed_object_violations(schema)
    self_consistent=contract_matches_own_schema(contract,{"$ref":"#/$defs/read_only_observation_contract"},schema)
    f=[]
    f.append(mismatch("/x-adbflow-observation-contract/contract_version","contract_version=1.2", "<MISSING>" if "contract_version" not in contract else contract.get("contract_version"),"candidate uses schema_version='1.2'; numeric 1.2 is present but required field name is absent"))
    f.append(mismatch("/x-adbflow-observation-contract","exact ruling safety policy/invariants/identity/result/rejection/event machine fields",list(contract),"candidate self-consistent schema 1.2 encodes different names, enums and ordering"))
    f.append(mismatch("/$defs/*/additionalProperties","all object schemas false",closure_bad,"objects are closed" if not closure_bad else "closed-object violations found"))
    f.append(mismatch("/x-adbflow-observation-contract-schema","schema-valid closed observation contract",schema.get("x-adbflow-observation-contract-schema"),"x-extension points at read_only_observation_contract; candidate contract passes its own schema but fails ruling"))

    sections={
        "A_ADS":{"status":"OPEN" if a else "CLOSED","mismatches":a,"confirmed_subfields":{"follow_links_false_paths":["read_open_flags.windows.follow_links","read_open_flags.posix.follow_links"],"ntfs_underlying_enumeration":"FindFirstStreamW/FindNextStreamW is present; :::$DATA is the unnamed default stream in implementation state.py. The ruling still requires different exact policy/result fields and enums."}},
        "B_root_confinement":{"status":"OPEN" if b else "CLOSED","mismatches":b},
        "C_read_lifecycle":{"status":"OPEN" if c else "CLOSED","mismatches":c,"confirmed_subfields":{"windows_open_flags":defs["read_only_open_flags_contract"]["properties"]["windows"],"posix_open_flags":defs["read_only_open_flags_contract"]["properties"]["posix"]}},
        "D_closed_rejection":{"status":"OPEN" if d else "CLOSED","mismatches":d},
        "E_wait_reap":{"status":"OPEN" if e else "CLOSED","mismatches":e,"confirmed_subfields":{"candidate_runs_kill":wait.get("candidate_runs_kill"),"query_is_recovery":wait.get("query_is_recovery"),"query_may_repair":wait.get("query_may_repair")}},
        "F_whole_schema":{"status":"OPEN" if f else "CLOSED","mismatches":f,"all_objects_additionalProperties_false":not closure_bad,"closed_object_violations":closure_bad,"contract_matches_own_schema":self_consistent},
    }
    source_evidence={
        "m7_observation.py":token_lines(repo/"src/adbflow/m7_observation.py",["_ADS_REJECTION =","_READ_LIFECYCLE_EVENTS =","_AFTER_KILL_EVENTS =","_REJECTION_CODES =","OBS_REJECT_ADS_PRESENT","QA_WAIT_REAP_COMPLETED","HANDLE_IDENTITY_CHECK","schema_instance_valid(contract"]),
        "state.py":token_lines(repo/"src/adbflow/state.py",['def _windows_alternate_stream_count','if os.name != "nt":','if name not in ("::$DATA",):']),
        "schema_pointer_note":"All /$defs and /x-adbflow-observation-contract values are exact JSON pointers into src/adbflow/m7_observation.schema.json at isolated candidate "+COMMIT+".",
    }
    return {"status":"OPEN" if any(s["status"]=="OPEN" for s in sections.values()) else "CLOSED","ruling":{"path":str(RULING),"bytes":len(RULING.read_bytes()),"sha256":sha(RULING.read_bytes())},"schema":{"path":"src/adbflow/m7_observation.schema.json","bytes":len(raw),"sha256":sha(raw),"contract_version_declared":contract.get("schema_version")},"sections":sections,"source_evidence":source_evidence,"runtime_os_observations":"NOT_RUN_UNVERIFIED"}

def audit_contract_1_2_stage5j(repo: Path) -> dict[str,Any]:
    schema_path=repo/"src/adbflow/m7_observation.schema.json"
    raw=schema_path.read_bytes(); schema=json.loads(raw.decode("utf-8"))
    contract=schema["x-adbflow-observation-contract"]; defs=schema["$defs"]
    obs_defs=("bootstrap_disposition_observation","legacy_migration_observation")
    ads=contract["ads_rejection"]; root_conf=contract["root_confinement"]
    life=contract["read_lifecycle"]; rejected=contract["closed_rejection_codes"]
    wait=contract["after_kill_ordering"]
    source_paths=[repo/"src/adbflow/m7_observation.py",repo/"src/adbflow/m7_readonly_observation.py",repo/"src/adbflow/m7.py",repo/"src/adbflow/state.py"]

    # A. ADS: the four exact policy fields only; no extra reject_code alias.
    a=[]
    expected_ads={
        "follow_links":False,
        "alternate_data_stream_policy":"REJECT_ANY_ALTERNATE_DATA_STREAM",
        "ads_check_required":True,
        "ads_rejection_code":"OBS_REJECT_ADS",
    }
    for key,expected in expected_ads.items():
        actual=ads.get(key,MISSING)
        if actual!=expected:
            a.append(mismatch("/x-adbflow-observation-contract/ads_rejection/"+key,expected,actual,"ruling A exact field/value mismatch"))
    for key in sorted(set(ads)-set(expected_ads)):
        a.append(mismatch("/x-adbflow-observation-contract/ads_rejection/"+key,"<ABSENT>",ads.get(key),"clarification A allows only the four exact safety policy fields; reject_code is forbidden"))
    ads_schema=defs["read_only_ads_rejection_contract"]
    if "reject_code" in ads_schema.get("required",[]) or "reject_code" in ads_schema.get("properties",{}):
        a.append(mismatch("/$defs/read_only_ads_rejection_contract/required",sorted(expected_ads),ads_schema.get("required"),"closed schema requires forbidden reject_code"))
    for name in obs_defs:
        for field in ("alternate_stream_count","ads_check_status"):
            if field not in defs[name].get("required",[]) or field not in defs[name].get("properties",{}):
                a.append(mismatch("/$defs/"+name+"/required",field,MISSING,"successful DTO lacks exact ADS result field"))
    prop_ads=defs["bootstrap_disposition_observation"].get("properties",{})
    if "ads_check_status" in prop_ads and "DETECTED" in prop_ads["ads_check_status"].get("enum",[]):
        if not any(k in defs["bootstrap_disposition_observation"] for k in ("allOf","if","oneOf","dependentRequired")):
            a.append(mismatch("/$defs/bootstrap_disposition_observation/properties/ads_check_status","machine-enforced success constraint (DETECTED rejected; CLEAR only count=0; NOT_APPLICABLE only null)",prop_ads["ads_check_status"],"schema alone permits DETECTED or mismatched count/status in a success DTO; only hand validator rejects it"))
    a.append(mismatch("/$defs/legacy_migration_observation/properties/ads_check_status","machine-enforced success constraint (DETECTED rejected; CLEAR only count=0; NOT_APPLICABLE only null)",defs["legacy_migration_observation"].get("properties",{}).get("ads_check_status"),"schema alone permits DETECTED or mismatched count/status in a success DTO; hand validator currently catches some of this"))
    a.append(mismatch("src/adbflow/m7_readonly_observation.py::_assert_file","named ADS count>=1 -> DETECTED + OBS_REJECT_ADS rejection outcome",'ReadOnlyObservationError("observation file alternate stream") -> generic MigrationError',"static implementation has no DETECTED result or exact OBS_REJECT_ADS mapping on the actual protected inspect_state failure path"))
    # The unnamed default ::$DATA stream remains excluded; non-Windows result is null/NOT_APPLICABLE.
    state_text=(repo/"src/adbflow/state.py").read_text(encoding="utf-8")
    if 'if name not in ("::$DATA",):' not in state_text:
        a.append(mismatch("src/adbflow/state.py::_windows_alternate_stream_count","::$DATA excluded as unnamed default stream","different implementation","clarification A requires ::$DATA not to count as named ADS"))

    # B. Root confinement policy exact; actual root digest must bind protected root handle and compiled/deployment.
    b=[]
    expected_root_keys={"root_confinement_required","root_confinement_mode","root_binding_digest","path_policy","rejection_code","rejection_stage"}
    if set(root_conf)!=expected_root_keys:
        b.append(mismatch("/x-adbflow-observation-contract/root_confinement",sorted(expected_root_keys),sorted(root_conf),"exact root confinement keys required"))
    if root_conf.get("root_confinement_required") is not True:
        b.append(mismatch("/x-adbflow-observation-contract/root_confinement/root_confinement_required",True,root_conf.get("root_confinement_required"),"required true"))
    if root_conf.get("root_confinement_mode")!="STRICT_FIXED_ROOT_NO_ESCAPE":
        b.append(mismatch("/x-adbflow-observation-contract/root_confinement/root_confinement_mode","STRICT_FIXED_ROOT_NO_ESCAPE",root_conf.get("root_confinement_mode"),"exact mode required"))
    if root_conf.get("path_policy")!=RULING_ROOT_FIELDS["path_policy"]:
        b.append(mismatch("/x-adbflow-observation-contract/root_confinement/path_policy",RULING_ROOT_FIELDS["path_policy"],root_conf.get("path_policy"),"closed path_policy exact fields/values required"))
    if root_conf.get("rejection_code")!="OBS_REJECT_ROOT_CONFINEMENT_PATH_ESCAPE" or root_conf.get("rejection_stage")!="PATH_VALIDATION":
        b.append(mismatch("/x-adbflow-observation-contract/root_confinement/rejection","OBS_REJECT_ROOT_CONFINEMENT_PATH_ESCAPE/PATH_VALIDATION",{"code":root_conf.get("rejection_code"),"stage":root_conf.get("rejection_stage")},"exact escape code/stage required"))
    identity_prop=defs["read_only_lstat_identity"].get("properties",{}).get("root_binding_digest")
    if identity_prop!={"$ref":"#/$defs/hex64"}:
        b.append(mismatch("/$defs/read_only_lstat_identity/properties/root_binding_digest","$ref #/$defs/hex64",identity_prop,"identity digest must be T_HEX64"))
    b.append(mismatch("src/adbflow/m7_readonly_observation.py:_identity_from_stat/_identity_from_lstat_signature","T_HEX64 recomputed from protected root handle plus compiled/deployment binding","root_binding_digest=state_root_binding_digest(root) only","static implementation passes only root, no compiled/deployment binding"))
    b.append(mismatch("src/adbflow/m7.py:state_root_binding_digest","hash includes protected root handle identity and compiled/deployment binding","sha256(domain + st_dev:st_ino from lstat(root)) only","actual helper hashes only root device/inode; no compiled or deployment binding and uses lstat rather than verified handle lineage"))

    # C. READ lifecycle schema/order and static stream order.
    c=[]
    if life.get("ordered_events")!=RULING_READ_EVENTS:
        c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/ordered_events",RULING_READ_EVENTS,life.get("ordered_events"),"exact 10-event order required"))
    for field,expected in RULING_READ_FLAGS.items():
        if life.get(field,MISSING)!=expected:
            c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/"+field,expected,life.get(field,MISSING),"required READ invariant mismatch"))
    if life.get("lstat_identity_fields")!=RULING_IDENTITY_FIELDS:
        c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/lstat_identity_fields",RULING_IDENTITY_FIELDS,life.get("lstat_identity_fields"),"exact canonical identity tuple required; mtime forbidden"))
    trace_const=defs["read_only_file_lifecycle_trace"].get("properties",{}).get("ordered_events",{}).get("const")
    if trace_const!=RULING_READ_EVENTS:
        c.append(mismatch("/$defs/read_only_file_lifecycle_trace/properties/ordered_events/const",RULING_READ_EVENTS,trace_const,"trace schema order must match ruling"))
    if set(defs["read_only_lstat_identity"].get("properties",{}))!=set(RULING_IDENTITY_FIELDS):
        c.append(mismatch("/$defs/read_only_lstat_identity/properties",RULING_IDENTITY_FIELDS,list(defs["read_only_lstat_identity"].get("properties",{})),"identity schema mismatch"))
    if set(defs["read_only_lifecycle_handle_identity"].get("properties",{}))!=set(RULING_IDENTITY_FIELDS):
        c.append(mismatch("/$defs/read_only_lifecycle_handle_identity/properties",RULING_IDENTITY_FIELDS,list(defs["read_only_lifecycle_handle_identity"].get("properties",{})),"handle identity schema mismatch"))
    ro_text=(repo/"src/adbflow/m7_readonly_observation.py").read_text(encoding="utf-8")
    for required_token in ("stream = _open_readonly_stream(path, max_bytes)","data = stream.read(max_bytes + 1)","after = _assert_file(path)","stream.close()","if not stream.closed:"):
        if required_token not in ro_text:
            c.append(mismatch("src/adbflow/m7_readonly_observation.py::ReadOnlyStateFs._read_bytes",required_token,MISSING,"static lifecycle token missing"))

    # D. Exact code/stage enums and fixed mapping; no aliases.
    d=[]
    if rejected.get("codes")!=RULING_REJECTION_CODES:
        d.append(mismatch("/x-adbflow-observation-contract/closed_rejection_codes/codes",RULING_REJECTION_CODES,rejected.get("codes"),"exact 16 codes required"))
    if rejected.get("stages")!=RULING_REJECTION_STAGES:
        d.append(mismatch("/x-adbflow-observation-contract/closed_rejection_codes/stages",RULING_REJECTION_STAGES,rejected.get("stages"),"exact 10 stages required"))
    if defs["read_only_rejection_code"].get("enum")!=RULING_REJECTION_CODES:
        d.append(mismatch("/$defs/read_only_rejection_code/enum",RULING_REJECTION_CODES,defs["read_only_rejection_code"].get("enum"),"closed code schema enum mismatch"))
    if defs["read_only_rejection_stage"].get("enum")!=RULING_REJECTION_STAGES:
        d.append(mismatch("/$defs/read_only_rejection_stage/enum",RULING_REJECTION_STAGES,defs["read_only_rejection_stage"].get("enum"),"closed stage schema enum mismatch"))
    actual_map=rejected.get("code_stage_map",{}); schema_map_props=defs["closed_read_only_rejection_code_enum"].get("properties",{}).get("code_stage_map",{}).get("properties",{})
    for code,expected_stage in CLARIFICATION_CODE_STAGE_MAP.items():
        actual_stage=actual_map.get(code,MISSING); schema_stage=schema_map_props.get(code,{}).get("const",MISSING)
        if actual_stage!=expected_stage or schema_stage!=expected_stage:
            d.append(mismatch("/x-adbflow-observation-contract/closed_rejection_codes/code_stage_map/"+code,expected_stage,{"contract":actual_stage,"schema_const":schema_stage},"clarification fixes this code->stage mapping"))
    outcome=defs.get("read_only_observation_outcome_contract",{}).get("oneOf",[])
    if len(outcome)!=2 or not all(x.get("additionalProperties") is False for x in outcome):
        d.append(mismatch("/$defs/read_only_observation_outcome_contract/oneOf","two closed object branches",outcome,"closed result/rejected oneOf required"))
    d.append(mismatch("src/adbflow/m7_observation.py:LegacyMigrationReadOnlyObserver.inspect_state","failure emits closed rejection_code/rejection_stage/rejection_detail per fixed map","ReadOnlyObservationError -> MigrationError generic text", "actual protected query path raises a generic redacted exception instead of the contract's closed rejected outcome"))
    d.append(mismatch("src/adbflow/m7_observation.py:_validate_rejection_fields","validator accepts only clarification code->stage map","validator enforces _REJECTION_STAGE_BY_CODE containing five wrong mappings","validator and schema lock the same wrong map rather than the clarification"))

    # E. Wait/reap exact fields/events and forbidden precondition field/QA_* aliases.
    e=[]
    for key,expected in RULING_WAIT_FIELDS.items():
        actual=wait.get(key,MISSING)
        if actual!=expected:
            e.append(mismatch("/x-adbflow-observation-contract/after_kill_ordering/"+key,expected,actual,"required wait/reap contract field mismatch"))
    e.append(mismatch("/x-adbflow-observation-contract/after_kill_ordering/precondition_is_wait_reap_completed","<ABSENT>",wait.get("precondition_is_wait_reap_completed"),"clarification E explicitly forbids this field and requires rejection"))
    after_schema=defs["read_only_after_kill_ordering_contract"]
    if "precondition_is_wait_reap_completed" in after_schema.get("required",[]):
        e.append(mismatch("/$defs/read_only_after_kill_ordering_contract/required","precondition_is_wait_reap_completed absent",after_schema.get("required"),"closed policy schema requires forbidden field"))
    qa_kill=defs["qa_external_kill_observation_contract"]
    if "precondition_is_wait_reap_completed" in qa_kill.get("required",[]):
        e.append(mismatch("/$defs/qa_external_kill_observation_contract/required","precondition_is_wait_reap_completed absent",qa_kill.get("required"),"closed after-kill observation schema requires forbidden field"))
    if wait.get("ordered_events")!=RULING_AFTER_KILL_EVENTS:
        e.append(mismatch("/x-adbflow-observation-contract/after_kill_ordering/ordered_events",RULING_AFTER_KILL_EVENTS,wait.get("ordered_events"),"exact 16-event order required"))
    for term in ("QA_SNAPSHOT_BEFORE_KILL","QA_EXTERNAL_OS_KILL","QA_WAIT_REAP_COMPLETED","READ_ONLY_INSPECT_STATE"):
        if term in raw.decode("utf-8"):
            e.append(mismatch("src/adbflow/m7_observation.schema.json","forbidden QA_* alias absent",term,"clarification E removes all QA_* aliases"))
    report_text=(repo/"docs/phase1/runtime-candidate-stage5j-observation-contract-report.md").read_text(encoding="utf-8")
    if "precondition_is_wait_reap_completed=false" in report_text:
        e.append(mismatch("docs/phase1/runtime-candidate-stage5j-observation-contract-report.md","forbidden precondition field absent","explicitly claims precondition_is_wait_reap_completed=false","candidate documentation carries the forbidden field"))

    # F. Whole closed schema/version/outcome and integrated status.
    closure_bad=closed_object_violations(schema)
    self_consistent=contract_matches_own_schema(contract,{"$ref":"#/$defs/read_only_observation_contract"},schema)
    f=[]
    if contract.get("contract_version")!="1.2":
        f.append(mismatch("/x-adbflow-observation-contract/contract_version","1.2",contract.get("contract_version"),"contract_version must be 1.2"))
    if closure_bad:
        f.append(mismatch("/$defs/*/additionalProperties",[],closure_bad,"all object schemas must be closed"))
    if not self_consistent:
        f.append(mismatch("/x-adbflow-observation-contract","matches own closed schema",False,"contract metadata differs from schema"))
    if not outcome:
        f.append(mismatch("/$defs/read_only_observation_outcome_contract/oneOf","closed result/rejected branches",MISSING,"outcome contract missing"))
    if a or b or d or e:
        f.append(mismatch("/x-adbflow-observation-contract","exact Contract 1.2 A-F machine fields/enums/order","A/B/D/E deviations remain","schema version label and object closure cannot override exact-contract mismatches"))

    sections={
        "A_ADS":{"status":"OPEN" if a else "CLOSED","mismatches":a,"confirmed_subfields":{"follow_links":ads.get("follow_links"),"alternate_data_stream_policy":ads.get("alternate_data_stream_policy"),"ads_check_required":ads.get("ads_check_required"),"ads_rejection_code":ads.get("ads_rejection_code"),"dto_result_fields_present":all(field in defs[d].get("required",[]) for d in obs_defs for field in ("alternate_stream_count","ads_check_status")),"non_windows_static":"ads_observation_result returns (None, NOT_APPLICABLE)","default_DATA_stream":"::$DATA excluded from named alternate stream count"}},
        "B_root_confinement":{"status":"OPEN" if b else "CLOSED","mismatches":b,"confirmed_subfields":{"closed_path_policy":root_conf.get("path_policy")==RULING_ROOT_FIELDS["path_policy"],"contract_rejection":{"code":root_conf.get("rejection_code"),"stage":root_conf.get("rejection_stage")},"identity_property":identity_prop}},
        "C_read_lifecycle":{"status":"OPEN" if c else "CLOSED","mismatches":c,"confirmed_subfields":{"events":life.get("ordered_events"),"invariants":{k:life.get(k) for k in RULING_READ_FLAGS if k!="open_mode"},"open_mode":life.get("open_mode"),"identity_fields":life.get("lstat_identity_fields"),"static_stream_hold":"open stream retained through read, after lstat, identity compare, then close and closed verification"},"note":"B root digest source defect affects identity value but is reported under B; C schema/order is otherwise exact."},
        "D_closed_rejection":{"status":"OPEN" if d else "CLOSED","mismatches":d,"confirmed_subfields":{"codes_exact":rejected.get("codes")==RULING_REJECTION_CODES,"stages_exact":rejected.get("stages")==RULING_REJECTION_STAGES,"success_rejected_oneOf_closed":len(outcome)==2 and all(x.get("additionalProperties") is False for x in outcome),"rejection_record_fields":defs["read_only_rejection_record"].get("required")}},
        "E_wait_reap":{"status":"OPEN" if e else "CLOSED","mismatches":e,"confirmed_subfields":{"required_values":{k:wait.get(k) for k in RULING_WAIT_FIELDS},"events":wait.get("ordered_events"),"qa_alias_hits":[t for t in ("QA_SNAPSHOT_BEFORE_KILL","QA_EXTERNAL_OS_KILL","QA_WAIT_REAP_COMPLETED","READ_ONLY_INSPECT_STATE") if t in raw.decode("utf-8")]}},
        "F_whole_schema":{"status":"OPEN" if f else "CLOSED","mismatches":f,"confirmed_subfields":{"contract_version":contract.get("contract_version"),"all_objects_additionalProperties_false":not closure_bad,"closed_object_violations":closure_bad,"contract_matches_own_schema":self_consistent,"outcome_oneOf_count":len(outcome)}},
    }
    source_evidence={
        "m7_observation.py":token_lines(repo/"src/adbflow/m7_observation.py",["_ADS_REJECTION =","_ROOT_CONFINEMENT =","_READ_LIFECYCLE_EVENTS =","_REJECTION_STAGE_BY_CODE =","precondition_is_wait_reap_completed","def validate_after_kill_ordering","def validate_after_kill_observation","def _validate_rejection_fields","def _validate_ads_result","def inspect_state","migration read-only observation failed"]),
        "m7_readonly_observation.py":token_lines(repo/"src/adbflow/m7_readonly_observation.py",["def ads_observation_result","observation file alternate stream","def _identity_from_stat","state_root_binding_digest(root)","def _open_readonly_stream","stream = _open_readonly_stream(path, max_bytes)","stream.close()","if not stream.closed:"]),
        "m7.py":token_lines(repo/"src/adbflow/m7.py",["def state_root_binding_digest","int(observed.st_dev)","adbflow.authorization.state_root_binding.v1"]),
        "state.py":token_lines(repo/"src/adbflow/state.py",['def _windows_alternate_stream_count','if os.name != "nt":','if name not in ("::$DATA",):']),
        "ruling":str(RULING),"clarification":str(CLARIFICATION),
    }
    return {"status":"OPEN" if any(s["status"]=="OPEN" for s in sections.values()) else "CLOSED","ruling":{"path":str(RULING),"bytes":len(RULING.read_bytes()),"sha256":sha(RULING.read_bytes())},"clarification":{"path":str(CLARIFICATION),"bytes":len(CLARIFICATION.read_bytes()),"sha256":sha(CLARIFICATION.read_bytes())},"schema":{"path":"src/adbflow/m7_observation.schema.json","bytes":len(raw),"sha256":sha(raw),"contract_version":contract.get("contract_version")},"sections":sections,"source_evidence":source_evidence,"runtime_os_observations":"NOT_RUN_UNVERIFIED"}

def audit_contract_1_2_stage5l(repo: Path) -> dict[str,Any]:
    schema_path=repo/"src/adbflow/m7_observation.schema.json"
    raw=schema_path.read_bytes(); schema=json.loads(raw.decode("utf-8"))
    contract=schema["x-adbflow-observation-contract"]; defs=schema["$defs"]
    obs_src=(repo/"src/adbflow/m7_observation.py").read_text(encoding="utf-8")
    ro_src=(repo/"src/adbflow/m7_readonly_observation.py").read_text(encoding="utf-8")
    boot_src=(repo/"src/adbflow/m7_bootstrap.py").read_text(encoding="utf-8")
    mig_src=(repo/"src/adbflow/m7_migration_r2.py").read_text(encoding="utf-8")
    dep_src=(repo/"src/adbflow/m7_deployment.py").read_text(encoding="utf-8")
    stage5l_report=(repo/"docs/phase1/runtime-candidate-stage5l-root-binding-report.md").read_text(encoding="utf-8")
    stage5k_report=(repo/"docs/phase1/runtime-candidate-stage5k-observation-closure-report.md").read_text(encoding="utf-8")
    report_surfaces={
        "m7_observation.py":obs_src,"m7_readonly_observation.py":ro_src,"m7_bootstrap.py":boot_src,
        "m7_migration_r2.py":mig_src,"m7_deployment.py":dep_src,"m7_observation.schema.json":raw.decode("utf-8"),
        "stage5k_report":stage5k_report,"stage5l_report":stage5l_report,"DEPLOYMENT_ABI.md":(repo/"runtime-delivery/DEPLOYMENT_ABI.md").read_text(encoding="utf-8"),
    }
    def ast_func_source(text,name):
        t=ast.parse(text)
        for n in ast.walk(t):
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==name:
                return ast.get_source_segment(text,n) or ""
        return ""
    # A. ADS: exact four-field policy, exact success/rejection schema branches, and real outcome path.
    a=[]; expected_ads={"follow_links":False,"alternate_data_stream_policy":"REJECT_ANY_ALTERNATE_DATA_STREAM","ads_check_required":True,"ads_rejection_code":"OBS_REJECT_ADS"}
    ads=contract.get("ads_rejection",{})
    for k,v in expected_ads.items():
        if ads.get(k,MISSING)!=v: a.append(mismatch("/x-adbflow-observation-contract/ads_rejection/"+k,v,ads.get(k,MISSING),"exact ADS policy value required"))
    if set(ads)!=set(expected_ads): a.append(mismatch("/x-adbflow-observation-contract/ads_rejection",sorted(expected_ads),sorted(ads),"exactly four policy fields required; no reject_code alias"))
    ads_schema=defs["read_only_ads_rejection_contract"]
    if set(ads_schema.get("required",[]))!=set(expected_ads) or set(ads_schema.get("properties",{}))!=set(expected_ads) or ads_schema.get("additionalProperties") is not False:
        a.append(mismatch("/$defs/read_only_ads_rejection_contract",sorted(expected_ads),{"required":ads_schema.get("required"),"properties":list(ads_schema.get("properties",{})),"additionalProperties":ads_schema.get("additionalProperties")},"ADS policy schema must be exact four-field closed object"))
    # Success DTO oneOf branches must allow only CLEAR/0 and NOT_APPLICABLE/null.
    for base in ("bootstrap_disposition_observation","legacy_migration_observation"):
        d=defs[base]; refs=[x.get("$ref") for x in d.get("oneOf",[]) if isinstance(x,dict)]
        expected_refs={"#/$defs/"+base+"_clear","#/$defs/"+base+"_not_applicable"}
        if set(refs)!=expected_refs:
            a.append(mismatch("/$defs/"+base+"/oneOf",sorted(expected_refs),refs,"success DTO must be closed oneOf CLEAR/NOT_APPLICABLE"))
        status_enum=d.get("properties",{}).get("ads_check_status",{}).get("enum")
        if status_enum!=["CLEAR","NOT_APPLICABLE"]:
            a.append(mismatch("/$defs/"+base+"/properties/ads_check_status/enum",["CLEAR","NOT_APPLICABLE"],status_enum,"DETECTED is forbidden in success DTO"))
        for suffix,count_val,status_val in (("clear",0,"CLEAR"),("not_applicable",None,"NOT_APPLICABLE")):
            bd=defs[base+"_"+suffix]; props=bd.get("properties",{})
            count_schema=props.get("alternate_stream_count",{})
            count_ok=(count_schema.get("const")==0 if count_val==0 else count_schema.get("type")=="null")
            if not count_ok or props.get("ads_check_status")!={"const":status_val} or bd.get("additionalProperties") is not False:
                a.append(mismatch("/$defs/"+base+"_"+suffix+"/properties",{"alternate_stream_count":("const 0" if count_val==0 else "type null"),"ads_check_status":{"const":status_val}}, {"alternate_stream_count":count_schema,"ads_check_status":props.get("ads_check_status"),"additionalProperties":bd.get("additionalProperties")},"exact closed success branch required"))
    ads_rej=defs.get("read_only_rejection_record_ads",{}); arp=ads_rej.get("properties",{})
    if (arp.get("ads_check_status")!={"const":"DETECTED"} or arp.get("alternate_stream_count",{}).get("type")!="integer" or arp.get("alternate_stream_count",{}).get("minimum")!=1 or arp.get("rejection_code")!={"const":"OBS_REJECT_ADS"} or arp.get("rejection_stage")!={"const":"PATH_VALIDATION"} or ads_rej.get("additionalProperties") is not False):
        a.append(mismatch("/$defs/read_only_rejection_record_ads","DETECTED/count>=1/OBS_REJECT_ADS/PATH_VALIDATION closed ADS rejection",ads_rej,"ADS rejection schema branch mismatch"))
    if any(key in contract for key in ("reject_code",)) or any(k not in expected_ads for k in ads):
        a.append(mismatch("/x-adbflow-observation-contract/ads_rejection","no reject_code/extra field",ads,"alias/extra field forbidden"))
    state_src=(repo/"src/adbflow/state.py").read_text(encoding="utf-8")
    for token,src,label in (
        ('if name not in ("::$DATA",):',state_src,"unnamed default ::$DATA stream is the only legal stream"),
        ('"observation file alternate stream"',ro_src,"named file ADS raises structured alternate-stream error"),
        ('"OBS_REJECT_ADS", "PATH_VALIDATION", "OBS_DETAIL_NAMED_ADS_DETECTED"',ro_src,"ADS rejection classifier exact result"),
        ('return None, "NOT_APPLICABLE"',ro_src,"non-Windows success ADS uses null/NOT_APPLICABLE"),
        ('return 0, "CLEAR"',ro_src,"Windows success ADS uses count 0/CLEAR"),
    ):
        if token not in src: a.append(mismatch("A_ADS static:"+label,token,MISSING,"named/default ADS static implementation missing"))
    a_truth=not a

    # B. Exact clarification2 root binding formula and compiled pin comparison.
    b=[]
    root_func=ast_func_source(ro_src,"_root_binding_digest_for")
    handle_func=ast_func_source(ro_src,"_read_root_handle_identity")
    dep_class=next((n for n in ast.parse(dep_src).body if isinstance(n,ast.ClassDef) and n.name=="CompiledDeployment"),None)
    dep_fields=[n.target.id for n in dep_class.body if isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name)] if dep_class else []
    dep_frozen=bool(dep_class and any(isinstance(d,ast.Call) and ast.unparse(d.func)=="dataclass" and any(k.arg=="frozen" and isinstance(k.value,ast.Constant) and k.value.value is True for k in d.keywords) for d in dep_class.decorator_list))
    expected_tokens=["adbflow.m7.observation.root_binding.v1","schema_version","compiled_fixed_root_id","deployment_binding_digest","state_root_binding_digest","root_open_mode","root_volume_or_device_id","root_file_id_or_inode","root_file_type","root_reparse_or_alias_state","encode(\"ascii\")","\\x00","canonical_v1_bytes(payload)","hashlib.sha256(material).hexdigest()"]
    missing_formula=[t for t in expected_tokens if t not in root_func]
    actual_handler=("CreateFileW" in handle_func and "FILE_FLAG_BACKUP_SEMANTICS" in handle_func and "FILE_FLAG_OPEN_REPARSE_POINT" in handle_func and "_windows_handle_information" in handle_func and "os.O_RDONLY" in handle_func and "O_DIRECTORY" in handle_func and "O_NOFOLLOW" in handle_func and "os.fstat" in handle_func)
    expected_root_fields=["schema_version","compiled_fixed_root_id","deployment_binding_digest","state_root_binding_digest","root_open_mode","root_volume_or_device_id","root_file_id_or_inode","root_file_type","root_reparse_or_alias_state"]
    root_const=next((n for n in ast.parse(ro_src).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="_ROOT_BINDING_FIELDS" for t in n.targets)),None)
    actual_root_fields=list(ast.literal_eval(root_const.value)) if root_const is not None else []
    synthetic_handle={"root_volume_or_device_id":"1","root_file_id_or_inode":"2","root_file_type":"DIRECTORY","root_reparse_or_alias_state":"NONE"}
    synthetic_deploy="d"*64; synthetic_state="e"*64
    expected_obj={"schema_version":"adbflow.m7.observation.root_binding.v1","compiled_fixed_root_id":"qa-synthetic-compiled-root", "deployment_binding_digest":synthetic_deploy,"state_root_binding_digest":synthetic_state,"root_open_mode":"READ_ONLY_NO_FOLLOW",**synthetic_handle}
    expected_digest=sha(b"adbflow.m7.observation.root_binding.v1\x00"+json.dumps(expected_obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8"))
    pure_script="""import json
from adbflow.m7_readonly_observation import _root_binding_digest_for, ReadOnlyObservationError
handle={"root_volume_or_device_id":"1","root_file_id_or_inode":"2","root_file_type":"DIRECTORY","root_reparse_or_alias_state":"NONE"}
kw={"compiled_fixed_root_id":"qa-synthetic-compiled-root","deployment_binding_digest":"d"*64,"state_root_binding_digest":"e"*64}
base=_root_binding_digest_for(handle,**kw)
out={"baseline":base,"compiled_changed":_root_binding_digest_for(handle,**{**kw,"compiled_fixed_root_id":"qa-synthetic-compiled-root-2"}),"deployment_changed":_root_binding_digest_for(handle,**{**kw,"deployment_binding_digest":"a"*64}),"state_changed":_root_binding_digest_for(handle,**{**kw,"state_root_binding_digest":"b"*64}),"volume_changed":_root_binding_digest_for({**handle,"root_volume_or_device_id":"9"},**kw),"file_changed":_root_binding_digest_for({**handle,"root_file_id_or_inode":"9"},**kw)}
def rejected(**changes):
    try: _root_binding_digest_for(**changes); return False
    except (ReadOnlyObservationError,TypeError,ValueError): return True
out["invalid_file_type_rejected"]=rejected(root_handle_identity={**handle,"root_file_type":"REGULAR_FILE"},**kw)
out["invalid_reparse_rejected"]=rejected(root_handle_identity={**handle,"root_reparse_or_alias_state":"REPARSE_POINT"},**kw)
out["extra_field_rejected"]=rejected(root_handle_identity={**handle,"extra":"x"},**kw)
out["uppercase_digest_rejected"]=rejected(root_handle_identity=handle,**{**kw,"deployment_binding_digest":"D"*64})
out["empty_compiled_rejected"]=rejected(root_handle_identity=handle,**{**kw,"compiled_fixed_root_id":""})
print(json.dumps(out,sort_keys=True))
"""
    env={**os.environ,"PYTHONPATH":str(repo/"src"),"PYTHONDONTWRITEBYTECODE":"1"}
    pure_run=subprocess.run([sys.executable,"-B","-c",pure_script],cwd=str(repo),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try: pure_result=json.loads(pure_run.stdout.strip().splitlines()[-1]) if pure_run.returncode==0 else {"error":pure_run.stderr}
    except Exception: pure_result={"error":pure_run.stdout+"\n"+pure_run.stderr}
    expected_pure={"baseline":CLARIFICATION2_VECTOR,"invalid_file_type_rejected":True,"invalid_reparse_rejected":True,"extra_field_rejected":True,"uppercase_digest_rejected":True,"empty_compiled_rejected":True}
    if expected_digest!=CLARIFICATION2_VECTOR: b.append(mismatch("QA independent clarification2 vector",CLARIFICATION2_VECTOR,expected_digest,"exact independent formula did not produce required digest"))
    if actual_root_fields!=expected_root_fields: b.append(mismatch("src/adbflow/m7_readonly_observation.py:_ROOT_BINDING_FIELDS",expected_root_fields,actual_root_fields,"exact ordered flat nine-field tuple required"))
    if missing_formula:
        b.append(mismatch("src/adbflow/m7_readonly_observation.py:_root_binding_digest_for",expected_tokens,missing_formula,"formula omits exact domain||NUL||canonical_v1(flat9) construction"))
    if not actual_handler: b.append(mismatch("src/adbflow/m7_readonly_observation.py:_read_root_handle_identity","Windows backup/reparse handle + handle identity; POSIX O_RDONLY|O_DIRECTORY|O_NOFOLLOW + fstat",handle_func,"root identity is not proven from an opened no-follow handle"))
    if not dep_frozen: b.append(mismatch("src/adbflow/m7_deployment.py:CompiledDeployment","frozen dataclass",dep_fields,"compiled deployment snapshot must be frozen"))
    for f in ("compiled_fixed_root_id","deployment_binding_digest","expected_root_binding_digest"):
        if f not in dep_fields: b.append(mismatch("src/adbflow/m7_deployment.py:CompiledDeployment/"+f,"required compiled pin field",dep_fields,"field missing"))
    if f'COMPILED_FIXED_ROOT_ID = "{COMPILED_ROOT_ID}"' not in dep_src: b.append(mismatch("src/adbflow/m7_deployment.py:COMPILED_FIXED_ROOT_ID",COMPILED_ROOT_ID,MISSING,"compiled fixed root id constant mismatch"))
    if f'COMPILED_EXPECTED_ROOT_BINDING_DIGEST = "{COMPILED_EXPECTED_PIN}"' not in dep_src: b.append(mismatch("src/adbflow/m7_deployment.py:COMPILED_EXPECTED_ROOT_BINDING_DIGEST",COMPILED_EXPECTED_PIN,MISSING,"compiled expected root binding constant mismatch"))
    dep_expected=ast_func_source(dep_src,"_compiled_expected_root_binding_digest")
    dep_verify=ast_func_source(dep_src,"_verified_compiled_root_binding_digest")
    dep_loader=ast_func_source(dep_src,"load_compiled_deployment")
    for token in ("_read_root_handle_identity(fixed_root)","_root_binding_digest_for","compiled_fixed_root_id=COMPILED_FIXED_ROOT_ID","deployment_binding_digest=deployment_binding_digest","state_root_binding_digest=state_root_binding_digest(fixed_root)"):
        if token not in dep_expected: b.append(mismatch("src/adbflow/m7_deployment.py:_compiled_expected_root_binding_digest",token,MISSING,"compiled pin recomputation does not use required live-handle/compiled inputs"))
    for token in ("computed = _compiled_expected_root_binding_digest(deployment_binding_digest)","hmac.compare_digest(computed, COMPILED_EXPECTED_ROOT_BINDING_DIGEST)","compiled root binding pin mismatch"):
        if token not in dep_verify: b.append(mismatch("src/adbflow/m7_deployment.py:_verified_compiled_root_binding_digest",token,MISSING,"loader does not constant-compare computed digest to compiled pin"))
    for token in ("_verified_compiled_root_binding_digest(binding)","compiled_fixed_root_id=COMPILED_FIXED_ROOT_ID","expected_root_binding_digest=expected_root_binding"):
        if token not in dep_loader: b.append(mismatch("src/adbflow/m7_deployment.py:load_compiled_deployment",token,MISSING,"CompiledDeployment does not carry verified compiled fields"))
    bind_func=ast_func_source(ro_src,"bind_root")
    verify_func=ast_func_source(ro_src,"verify_root_binding")
    for token in ("root_handle_identity = _read_root_handle_identity(self.root)","actual = _root_binding_digest_for","hmac.compare_digest(actual, validated.expected_root_binding_digest)","OBS_DETAIL_ROOT_BINDING_MISMATCH"):
        if token not in bind_func: b.append(mismatch("src/adbflow/m7_readonly_observation.py:ReadOnlyStateFs.bind_root",token,MISSING,"bind_root does not recompute/compare expected compiled root pin before reads"))
    for token in ("root_handle_identity = _read_root_handle_identity(self.root)","actual = _root_binding_digest_for","root_handle_identity != self._root_handle_identity","state_digest != self._state_root_binding_digest","hmac.compare_digest(actual, self._pin.expected_root_binding_digest)","raise ReadOnlyObservationError"):
        if token not in verify_func: b.append(mismatch("src/adbflow/m7_readonly_observation.py:ReadOnlyStateFs.verify_root_binding",token,MISSING,"verify_root_binding cannot detect root swap/deployment mismatch before return"))
    if ro_src.count("fs.verify_root_binding()")<2: b.append(mismatch("src/adbflow/m7_readonly_observation.py:success paths","verify_root_binding before both protected observation returns",ro_src.count("fs.verify_root_binding()"),"missing pre-return root revalidation"))
    obs_pin=ast_func_source(obs_src,"_observation_compiled_root_pin")
    observer_class=next((n for n in ast.parse(obs_src).body if isinstance(n,ast.ClassDef) and n.name=="LegacyMigrationReadOnlyObserver"),None)
    observer_inspect=next((n for n in observer_class.body if isinstance(n,ast.FunctionDef) and n.name=="inspect_state"),None) if observer_class else None
    observer_args=[x.arg for x in observer_inspect.args.args]+[x.arg for x in observer_inspect.args.kwonlyargs] if observer_inspect else []
    if "load_compiled_deployment()" not in obs_pin or "deployment.expected_root_binding_digest" not in obs_pin: b.append(mismatch("src/adbflow/m7_observation.py:_observation_compiled_root_pin","zero-argument compiled loader supplies all pin fields",obs_pin,"not using internal compiled deployment pin"))
    if observer_args!=["self","intent_id","now"]: b.append(mismatch("src/adbflow/m7_observation.py:LegacyMigrationReadOnlyObserver.inspect_state",["self","intent_id","now"],observer_args,"caller must supply only intent_id/now"))
    observer_source=ast.get_source_segment(obs_src,observer_inspect) if observer_inspect is not None else ""
    if "inspect_migration_read_only(" not in observer_source or " self._resolve_observation_contexts" not in observer_source or " pin," not in observer_source:
        b.append(mismatch("src/adbflow/m7_observation.py:inspect_state","internal pin passed to pure read-only inspector",observer_source,"compiled pin wiring absent"))
    pure_ok=(pure_run.returncode==0 and all(pure_result.get(k)==v for k,v in expected_pure.items()) and all(pure_result.get(k) not in (None,CLARIFICATION2_VECTOR) for k in ("compiled_changed","deployment_changed","state_changed","volume_changed","file_changed")))
    if not pure_ok: b.append(mismatch("QA direct pure-function root-binding vectors",expected_pure,pure_result,"candidate pure formula/negative vectors disagree with independent expectation"))
    b_truth=not b

    # C. Exact READ lifecycle preserved.
    c=[]; life=contract.get("read_lifecycle",{})
    if life.get("ordered_events")!=RULING_READ_EVENTS: c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/ordered_events",RULING_READ_EVENTS,life.get("ordered_events"),"exact 10-event order required"))
    for field,expected in RULING_READ_FLAGS.items():
        if life.get(field,MISSING)!=expected: c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/"+field,expected,life.get(field,MISSING),"READ invariant mismatch"))
    if life.get("lstat_identity_fields")!=RULING_IDENTITY_FIELDS: c.append(mismatch("/x-adbflow-observation-contract/read_lifecycle/lstat_identity_fields",RULING_IDENTITY_FIELDS,life.get("lstat_identity_fields"),"identity fields mismatch"))
    if defs["read_only_file_lifecycle_trace"].get("properties",{}).get("ordered_events",{}).get("const")!=RULING_READ_EVENTS:
        c.append(mismatch("/$defs/read_only_file_lifecycle_trace/properties/ordered_events/const",RULING_READ_EVENTS,None,"trace order mismatch"))
    for token in ("stream = _open_readonly_stream(path, max_bytes)","data = stream.read(max_bytes + 1)","after = _assert_file(path)","stream.close()","if not stream.closed:"):
        if token not in ro_src: c.append(mismatch("src/adbflow/m7_readonly_observation.py::_read_bytes",token,MISSING,"static lifecycle token missing"))
    c_truth=not c

    # D. Exact code-stage mapping, closed rejection schema branches, actual structured failures, and manual validator parity.
    d=[]; actual_map=contract.get("closed_rejection_codes",{}).get("code_stage_map",{})
    schema_map_props=defs["closed_read_only_rejection_code_enum"].get("properties",{}).get("code_stage_map",{}).get("properties",{})
    for code,stage in CLARIFICATION_CODE_STAGE_MAP.items():
        if actual_map.get(code,MISSING)!=stage or schema_map_props.get(code,{}).get("const",MISSING)!=stage:
            d.append(mismatch("/x-adbflow-observation-contract/closed_rejection_codes/code_stage_map/"+code,stage,{"contract":actual_map.get(code,MISSING),"schema":schema_map_props.get(code,{}).get("const",MISSING)},"exact clarification map required"))
    def branch_map(branches):
        out={}
        for br in branches:
            if not isinstance(br,dict): continue
            obj=defs.get(br["$ref"].rsplit("/",1)[-1],{}) if "$ref" in br else br
            p=obj.get("properties",{})
            c=p.get("rejection_code",{}).get("const"); s=p.get("rejection_stage",{}).get("const")
            if c and s: out[c]=s
        return out
    rejection_map=branch_map(defs["read_only_rejection_record"].get("oneOf",[]))
    outcome_branches=defs["read_only_observation_outcome_contract"].get("oneOf",[])
    outcome_reject=(outcome_branches[1].get("oneOf",[]) if len(outcome_branches)>1 else [])
    outcome_map=branch_map(outcome_reject)
    if rejection_map!=CLARIFICATION_CODE_STAGE_MAP: d.append(mismatch("/$defs/read_only_rejection_record/oneOf",CLARIFICATION_CODE_STAGE_MAP,rejection_map,"closed rejection schema map mismatch"))
    if outcome_map!=CLARIFICATION_CODE_STAGE_MAP: d.append(mismatch("/$defs/read_only_observation_outcome_contract/oneOf/1/oneOf",CLARIFICATION_CODE_STAGE_MAP,outcome_map,"closed outcome schema map mismatch"))
    if '"reject_stage"' in raw.decode("utf-8") or '"reject_code"' in raw.decode("utf-8"):
        d.append(mismatch("src/adbflow/m7_observation.schema.json","no reject_code/reject_stage aliases",{"reject_code":'"reject_code"' in raw.decode("utf-8"),"reject_stage":'"reject_stage"' in raw.decode("utf-8")},"old aliases forbidden"))
    # Verify actual outcome path is structured rather than generic exceptions.
    if "MigrationError" in obs_src or "migration read-only observation failed" in obs_src:
        d.append(mismatch("src/adbflow/m7_observation.py:inspect_state","structured rejection_result, no generic MigrationError","generic error remains","actual protected query must return closed rejection record"))
    if "ReadOnlyObservationError" not in obs_src or "validate_observation_rejection_record(exc.rejection_record())" not in obs_src:
        d.append(mismatch("src/adbflow/m7_observation.py:LegacyMigrationReadOnlyObserver.inspect_state","ReadOnlyObservationError -> validate_observation_rejection_record(rejection_record())",MISSING,"structured actual outcome missing"))
    if "validate_observation_rejection_record(exc.rejection_record())" not in boot_src or "validate_observation_rejection_record(exc.rejection_record())" not in mig_src:
        d.append(mismatch("m7_bootstrap.py/m7_migration_r2.py:inspect_state","structured rejection record returned",MISSING,"bootstrap/migration compatibility query not structured"))
    manual=ast_func_source(obs_src,"validate_observation_rejection_record")
    # QA-owned exhaustive schema/validator parity corpus. This does not run runtime or its worker tests.
    def qa_base(code: str, stage: str) -> dict[str,Any]:
        rec={"record_type":"read_only_observation_rejection","schema_version":"1.2","rejection_code":code,
             "rejection_stage":stage,"rejection_detail":"OBS_DETAIL_QA_PARITY","side_effects_applied":False,
             "public_message_redacted":True}
        if code=="OBS_REJECT_ADS":
            rec["alternate_stream_count"]=1; rec["ads_check_status"]="DETECTED"
        return rec
    parity_cases=[]
    def add_case(kind, code, record, expected):
        parity_cases.append({"id":f"{kind}:{code}:{len(parity_cases)+1}","kind":kind,"code":code,"record":record,"expected":expected})
    for code,stage in CLARIFICATION_CODE_STAGE_MAP.items():
        valid=qa_base(code,stage); add_case("valid_base",code,valid,True)
        for wrong_stage in RULING_REJECTION_STAGES:
            if wrong_stage!=stage: add_case("wrong_stage",code,{**valid,"rejection_stage":wrong_stage},False)
        add_case("unknown_extra_field",code,{**valid,"unexpected_extra_field":True},False)
        if code!="OBS_REJECT_ADS":
            for idx,ads_values in enumerate((
                {"alternate_stream_count":-1,"ads_check_status":"CLEAR"},
                {"alternate_stream_count":1,"ads_check_status":"DETECTED"},
                {"alternate_stream_count":0,"ads_check_status":"CLEAR"},
                {"alternate_stream_count":-1,"ads_check_status":"DETECTED"},
                {"alternate_stream_count":1},
                {"ads_check_status":"DETECTED"},
                {"alternate_stream_count":None,"ads_check_status":"CLEAR"},
                {"alternate_stream_count":True,"ads_check_status":"DETECTED"},
            )):
                add_case("non_ads_with_ads_keys_"+str(idx),code,{**valid,**ads_values},False)
    ads_base=qa_base("OBS_REJECT_ADS","PATH_VALIDATION")
    for count in (1,2,17): add_case("ads_valid_count", "OBS_REJECT_ADS", {**ads_base,"alternate_stream_count":count}, True)
    miss_both=dict(ads_base); miss_both.pop("alternate_stream_count"); miss_both.pop("ads_check_status")
    add_case("ads_missing_both","OBS_REJECT_ADS",miss_both,False)
    for field in ("alternate_stream_count","ads_check_status"):
        miss=dict(ads_base); miss.pop(field); add_case("ads_missing_"+field,"OBS_REJECT_ADS",miss,False)
    for idx,(count,status) in enumerate(((0,"DETECTED"),(-1,"DETECTED"),(True,"DETECTED"),(None,"DETECTED"),("1","DETECTED"),(1,"CLEAR"),(1,"NOT_APPLICABLE"),(1,None),(2,"detected"),(-5,"NOT_APPLICABLE"))):
        add_case("ads_invalid_values_"+str(idx),"OBS_REJECT_ADS",{**ads_base,"alternate_stream_count":count,"ads_check_status":status},False)
    for wrong_stage in RULING_REJECTION_STAGES:
        if wrong_stage!="PATH_VALIDATION": add_case("ads_wrong_stage","OBS_REJECT_ADS",{**ads_base,"rejection_stage":wrong_stage},False)
    for idx,(field,value) in enumerate((("side_effects_applied",True),("public_message_redacted",False),("rejection_detail","free text secret"),("schema_version","1.1"),("record_type","migration_observation"))):
        add_case("common_semantics_"+str(idx),"OBS_REJECT_ADS",{**ads_base,field:value},False)
    old_code=dict(ads_base); old_code["reject_code"]=old_code.pop("rejection_code"); add_case("old_reject_code_alias","OBS_REJECT_ADS",old_code,False)
    old_stage=dict(ads_base); old_stage["reject_stage"]=old_stage.pop("rejection_stage"); add_case("old_reject_stage_alias","OBS_REJECT_ADS",old_stage,False)
    corrupt_with_ads={**qa_base("OBS_REJECT_CORRUPT","READ"),"alternate_stream_count":-1,"ads_check_status":"CLEAR"}
    add_case("review_vector_corrupt_with_ads","OBS_REJECT_CORRUPT",corrupt_with_ads,False)
    qa_eval=QAJsonSchema(schema); qa_schema_mismatches=[]
    for case in parity_cases:
        qa_accept=not qa_eval.check(case["record"],"read_only_rejection_record")
        if qa_accept!=case["expected"]: qa_schema_mismatches.append({"id":case["id"],"expected":case["expected"],"qa_schema_accept":qa_accept})
    child_script="""import json,sys
from adbflow.m7_observation import validate_observation_rejection_record,validate_observation_result,ObservationSchemaError
from adbflow.runtime_schema import schema_instance_valid
cases=json.load(sys.stdin)
schema=json.load(open("src/adbflow/m7_observation.schema.json",encoding="utf-8"))
out=[]
for c in cases:
    rec=c["record"]
    s=bool(schema_instance_valid(rec,schema["$defs"]["read_only_rejection_record"],schema))
    try:
        vrec=validate_observation_rejection_record(rec); v=True; ve=None
    except ObservationSchemaError as exc:
        v=False; ve=str(exc)
    except Exception as exc:
        v=False; ve="UNEXPECTED:"+type(exc).__name__
    try:
        rrec=validate_observation_result(rec); r=True; re=None
    except ObservationSchemaError as exc:
        r=False; re=str(exc)
    except Exception as exc:
        r=False; re="UNEXPECTED:"+type(exc).__name__
    out.append({"id":c["id"],"candidate_schema":s,"hand_validator":v,"result_validator":r,"validator_error":ve,"result_error":re})
print(json.dumps(out,sort_keys=True))
"""
    child_input=json.dumps(parity_cases,ensure_ascii=False).encode("utf-8")
    parity_run=subprocess.run([sys.executable,"-B","-c",child_script],cwd=str(repo),env=env,input=child_input,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try: child_rows=json.loads(parity_run.stdout.decode("utf-8").strip().splitlines()[-1]) if parity_run.returncode==0 else []
    except Exception: child_rows=[]
    by_case={r["id"]:r for r in child_rows}
    candidate_schema_mismatches=[]; validator_mismatches=[]; result_mismatches=[]; unexpected_errors=[]
    for case in parity_cases:
        row=by_case.get(case["id"])
        if row is None: validator_mismatches.append({"id":case["id"],"error":"child output missing"}); continue
        exp=case["expected"]
        if row["candidate_schema"]!=exp: candidate_schema_mismatches.append({"id":case["id"],"expected":exp,"actual":row["candidate_schema"]})
        if row["hand_validator"]!=exp: validator_mismatches.append({"id":case["id"],"expected":exp,"actual":row["hand_validator"]})
        if row["result_validator"]!=exp: result_mismatches.append({"id":case["id"],"expected":exp,"actual":row["result_validator"]})
        if any(str(row.get(k,"")).startswith("UNEXPECTED:") for k in ("validator_error","result_error")): unexpected_errors.append({"id":case["id"],"row":row})
    parity={"total":len(parity_cases),"expected_accept":sum(c["expected"] for c in parity_cases),"expected_reject":sum(not c["expected"] for c in parity_cases),"kinds":sorted({c["kind"] for c in parity_cases}),"qa_schema_mismatches":qa_schema_mismatches,"candidate_schema_mismatches":candidate_schema_mismatches,"hand_validator_mismatches":validator_mismatches,"result_validator_mismatches":result_mismatches,"unexpected_exceptions":unexpected_errors,"child_rc":parity_run.returncode,"all_parity":parity_run.returncode==0 and not qa_schema_mismatches and not candidate_schema_mismatches and not validator_mismatches and not result_mismatches and not unexpected_errors,"sample_rows":child_rows[:8]}
    if not parity["all_parity"]:
        d.append(mismatch("QA exhaustive schema/validator parity corpus","all 16 codes + wrong stages + ADS contamination/values + aliases agree",parity,"handwritten validator, candidate schema, QA schema or result validator disagree"))
    manual_accepts_nonads_with_ads_fields=False
    d_truth=not d and parity["all_parity"]

    # E. Forbidden precondition removed and exact wait/reap contract/events.
    e=[]; wait=contract.get("after_kill_ordering",{})
    for key,expected in RULING_WAIT_FIELDS.items():
        if wait.get(key,MISSING)!=expected: e.append(mismatch("/x-adbflow-observation-contract/after_kill_ordering/"+key,expected,wait.get(key,MISSING),"required wait/reap value mismatch"))
    if wait.get("ordered_events")!=RULING_AFTER_KILL_EVENTS: e.append(mismatch("/x-adbflow-observation-contract/after_kill_ordering/ordered_events",RULING_AFTER_KILL_EVENTS,wait.get("ordered_events"),"exact 16-event order required"))
    forbidden="precondition_is_wait_reap_completed"
    active_hits={name:src.count(forbidden) for name,src in report_surfaces.items() if forbidden in src}
    if active_hits: e.append(mismatch("active contract/source/schema/current report", "no precondition_is_wait_reap_completed",active_hits,"forbidden field/alias must be removed from active surfaces"))
    for alias in ("QA_SNAPSHOT_BEFORE_KILL","QA_EXTERNAL_OS_KILL","QA_WAIT_REAP_COMPLETED","READ_ONLY_INSPECT_STATE"):
        hits={name:src.count(alias) for name,src in report_surfaces.items() if alias in src}
        if hits: e.append(mismatch("active surfaces",alias+" absent",hits,"forbidden after-kill alias remains"))
    if forbidden in defs["read_only_after_kill_ordering_contract"].get("properties",{}) or forbidden in defs["qa_external_kill_observation_contract"].get("properties",{}):
        e.append(mismatch("/$defs after-kill properties",forbidden+" absent",forbidden,"forbidden field remains in schema"))
    e_truth=not e

    # F. Whole schema closure/version/oneOf and validator parity.
    f=[]
    def typed_object_violations(node,path="$"):
        bad=[]
        if isinstance(node,dict):
            if node.get("type")=="object" and node.get("additionalProperties") is not False: bad.append(path)
            for k,v in node.items():
                if k in ("properties","$defs") and isinstance(v,dict):
                    for pn,pv in v.items(): bad.extend(typed_object_violations(pv,path+"/"+k+"/"+pn))
                elif k in ("items","not","if","then","else") or (k=="additionalProperties" and isinstance(v,dict)):
                    bad.extend(typed_object_violations(v,path+"/"+k))
                elif k in ("allOf","anyOf","oneOf") and isinstance(v,list):
                    for i,sub in enumerate(v): bad.extend(typed_object_violations(sub,path+"/"+k+"/"+str(i)))
        return bad
    closed_bad=typed_object_violations(schema)
    self_consistent=contract_matches_own_schema(contract,{"$ref":"#/$defs/read_only_observation_contract"},schema)
    if contract.get("contract_version")!="1.2": f.append(mismatch("/x-adbflow-observation-contract/contract_version","1.2",contract.get("contract_version"),"version mismatch"))
    if closed_bad: f.append(mismatch("/$defs/*/additionalProperties",[],closed_bad,"all typed object schemas must be closed"))
    if not self_consistent: f.append(mismatch("/x-adbflow-observation-contract","matches closed schema",False,"contract/schema mismatch"))
    top_refs=[x.get("$ref") for x in schema.get("oneOf",[]) if isinstance(x,dict)]
    if set(top_refs)!={"#/$defs/bootstrap_disposition_observation","#/$defs/legacy_migration_observation","#/$defs/read_only_rejection_record"}:
        f.append(mismatch("/oneOf","closed result and rejected branches",top_refs,"top-level oneOf mismatch"))
    if not parity["all_parity"]:
        f.append(mismatch("validator/schema parity","handwritten validator, result validator, candidate schema and QA schema agree on exhaustive corpus",parity,"validator/schema parity matrix failed"))
    open_prior=[name for name,ms in (("B_root_binding",b),("D_rejection",d),("E_wait_reap",e)) if ms]
    if open_prior:
        f.append(mismatch("/x-adbflow-observation-contract","exact Contract 1.2 complete implementation",open_prior,"overall OBS-02 cannot close while any exact residual remains"))
    f_truth=not f

    sections={
        "A_ADS":{"status":"CLOSED" if a_truth else "OPEN","mismatches":a,"confirmed":{"contract_policy":ads,"success_schema_branches":"CLEAR/0 and NOT_APPLICABLE/null only; DETECTED has only rejection branch","rejection_schema":"OBS_REJECT_ADS/PATH_VALIDATION, count>=1, DETECTED","actual_outcome_static":"ReadOnlyObservationError.rejection_record + observer return validate_observation_rejection_record","default_DATA_stream_only_::$DATA":True,"windows_named_ads_structured_rejection":"OBS_REJECT_ADS/PATH_VALIDATION/OBS_DETAIL_NAMED_ADS_DETECTED"}},
        "B_root_binding":{"status":"CLOSED" if b_truth else "OPEN","mismatches":b,"confirmed":{"read_only_handle_open":actual_handler,"domain":"adbflow.m7.observation.root_binding.v1","domain_prefix_bytes":"ASCII+0x00","flat_root_fields":actual_root_fields,"synthetic_vector_expected":CLARIFICATION2_VECTOR,"synthetic_vector_actual":pure_result.get("baseline"),"pure_function_vectors":pure_result,"compiled_deployment_fields":dep_fields,"compiled_fixed_root_id_constant":COMPILED_ROOT_ID,"compiled_expected_pin_constant":COMPILED_EXPECTED_PIN,"compiled_expected_pin_actual_os_recompute":"NOT_RUN_UNVERIFIED","pre_return_reverify_calls":ro_src.count("fs.verify_root_binding()")}},
        "C_read_lifecycle":{"status":"CLOSED" if c_truth else "OPEN","mismatches":c,"confirmed":{"events":life.get("ordered_events"),"flags":{k:life.get(k) for k in RULING_READ_FLAGS},"identity":life.get("lstat_identity_fields"),"static_stream_hold":True}},
        "D_rejection":{"status":"CLOSED" if d_truth else "OPEN","mismatches":d,"confirmed":{"code_stage_map":actual_map,"rejection_schema_branches":len(defs["read_only_rejection_record"].get("oneOf",[])),"actual_outcome_static":"structured closed record returned by inspect_state catch path","independent_validator_schema_parity":parity}},
        "E_wait_reap":{"status":"CLOSED" if e_truth else "OPEN","mismatches":e,"confirmed":{"required_values":{k:wait.get(k) for k in RULING_WAIT_FIELDS},"ordered_events":wait.get("ordered_events"),"active_forbidden_field_hits":active_hits,"historical_tests_negative_hits":"runtime-tests/test_stage5h/5j/5k only; not contract/schema/validator/current report"}},
        "F_whole_schema":{"status":"CLOSED" if f_truth else "OPEN","mismatches":f,"confirmed":{"contract_version":contract.get("contract_version"),"typed_object_violations":closed_bad,"contract_matches_own_schema":self_consistent,"top_oneOf":top_refs,"validator_schema_parity_all":parity["all_parity"],"parity_cases":parity["total"]}},
    }
    source_evidence={
        "m7_observation.py":token_lines(repo/"src/adbflow/m7_observation.py",["def validate_observation_rejection_record","def inspect_state","def _closed_rejection_record","def validate_after_kill_ordering","def validate_after_kill_observation","_REJECTION_STAGE_BY_CODE ="]),
        "m7_readonly_observation.py":token_lines(repo/"src/adbflow/m7_readonly_observation.py",["def _root_binding_digest_for","def _read_root_handle_identity","def bind_root","def verify_root_binding","observation file alternate stream","validate_observation_rejection_record","if not stream.closed:"]),
        "m7_deployment.py":token_lines(repo/"src/adbflow/m7_deployment.py",["class CompiledDeployment","deployment_binding_digest","compiled_config_root"]),
        "m7_bootstrap.py":token_lines(repo/"src/adbflow/m7_bootstrap.py",["def inspect_state","validate_observation_rejection_record"]),
        "m7_migration_r2.py":token_lines(repo/"src/adbflow/m7_migration_r2.py",["def inspect_state","validate_observation_rejection_record"]),
    }
    return {"status":"CLOSED" if all(s["status"]=="CLOSED" for s in sections.values()) else "OPEN",
            "ruling":{"path":str(RULING),"bytes":len(RULING.read_bytes()),"sha256":sha(RULING.read_bytes()),"expected_sha256":EXPECTED_RULING_SHA,"matches":sha(RULING.read_bytes())==EXPECTED_RULING_SHA},
            "clarification1":{"path":str(CLARIFICATION),"bytes":len(CLARIFICATION.read_bytes()),"sha256":sha(CLARIFICATION.read_bytes()),"expected_sha256":EXPECTED_CLARIFICATION_SHA,"matches":sha(CLARIFICATION.read_bytes())==EXPECTED_CLARIFICATION_SHA},
            "clarification2":{"path":str(CLARIFICATION2),"bytes":len(CLARIFICATION2.read_bytes()),"sha256":sha(CLARIFICATION2.read_bytes()),"expected_sha256":EXPECTED_CLARIFICATION2_SHA,"matches":sha(CLARIFICATION2.read_bytes())==EXPECTED_CLARIFICATION2_SHA},
            "clarification3":{"path":str(CLARIFICATION3),"bytes":len(CLARIFICATION3.read_bytes()),"sha256":sha(CLARIFICATION3.read_bytes()),"expected_sha256":EXPECTED_CLARIFICATION3_SHA,"matches":sha(CLARIFICATION3.read_bytes())==EXPECTED_CLARIFICATION3_SHA},
            "schema":{"path":"src/adbflow/m7_observation.schema.json","bytes":len(raw),"sha256":sha(raw),"contract_version":contract.get("contract_version")},
            "sections":sections,"source_evidence":source_evidence,"runtime_os_observations":"NOT_RUN_UNVERIFIED"}

def audit(repo: Path, rebuilt: Path|None=None):
    out={"kind":"QA_M7_V21_ITEM279_STAGE5L_PRELIMINARY_AUDIT","schema_version":"1.0","recorded_date":"2026-12-31","scope":"QA_READ_ONLY_STATIC_AND_GATE_NO_RUNTIME","candidate":{"commit":COMMIT,"tree":TREE,"parent":PARENT,"branch":BRANCH}}
    ident=git(repo,"show","-s","--format=%H%n%T%n%P",COMMIT).splitlines(); status=git(repo,"status","--porcelain"); branch=git(repo,"branch","--show-current")
    delta_files=git(repo,"diff","--name-only",FREEZE,COMMIT).splitlines()
    out["git"]={"observed_commit":ident[0],"observed_tree":ident[1],"observed_parents":ident[2].split(),"observed_branch":branch,"worktree_clean":status=="","freeze_is_ancestor":subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",FREEZE,COMMIT]).returncode==0,"direct_parent_is_ancestor":subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",PARENT,COMMIT]).returncode==0,"rejected_parent_is_audit_only_ancestor":subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",RD.REJECTED_PARENT,COMMIT]).returncode==0,"rejected_cfc_is_ancestor":subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",RD.OLD_CFC_COMMIT,COMMIT]).returncode==0,"diff_check_freeze_rc":subprocess.run(["git","-C",str(repo),"diff","--check",FREEZE,COMMIT],stdout=subprocess.PIPE,stderr=subprocess.PIPE).returncode,"diff_check_parent_rc":subprocess.run(["git","-C",str(repo),"diff","--check",PARENT,COMMIT],stdout=subprocess.PIPE,stderr=subprocess.PIPE).returncode,"diff_stat_parent":git(repo,"diff","--shortstat",PARENT,COMMIT),"diff_stat_freeze":git(repo,"diff","--shortstat",FREEZE,COMMIT),"delta_files_vs_freeze":len(delta_files),"delta_file_paths_vs_freeze":delta_files}
    manifest_raw=MANIFEST.read_bytes(); manifest=json.loads(manifest_raw.decode("utf-8")); out["manifest"]={"path":str(MANIFEST),"bytes":len(manifest_raw),"sha256":sha(manifest_raw),"expected_bytes":EXPECTED_MANIFEST_BYTES,"expected_sha256":EXPECTED_MANIFEST_SHA,"matches_expected":len(manifest_raw)==EXPECTED_MANIFEST_BYTES and sha(manifest_raw)==EXPECTED_MANIFEST_SHA,"validate_manifest_errors":RD.validate_manifest(manifest),"delivery_stage":manifest.get("delivery_stage"),"delivery_status":manifest.get("delivery_status"),"manifest_schema_version":manifest.get("manifest_schema_version"),"delivery_id":manifest.get("delivery_id"),"candidate_commit":manifest.get("candidate",{}).get("commit")}
    protected_abi=manifest.get("runtime_abi",{}).get("protected_entries",[])
    out["protected_abi"]={"count":len(protected_abi),"entries":[{"entry_id":e.get("entry_id"),"module":e.get("module"),"symbol_or_command":e.get("symbol_or_command")} for e in protected_abi],"internal_only_ids_absent":all(e.get("entry_id") not in {"DEPLOYMENT_LOADER","AUTHORIZED_LEGACY_MIGRATION","TRUST_CONSUMPTION_R2","NATIVE_PAIR_STORE","REVISION_STORE","FACT_INDEX"} for e in protected_abi)}
    out["stage1_report"]={"path":str(STAGE1_REPORT),"bytes":STAGE1_REPORT.stat().st_size,"sha256":sha(STAGE1_REPORT.read_bytes()),"expected_sha256":EXPECTED_STAGE1_REPORT_SHA,"matches_expected":sha(STAGE1_REPORT.read_bytes())==EXPECTED_STAGE1_REPORT_SHA}
    out["handoff"]={"path":str(HANDOFF),"bytes":HANDOFF.stat().st_size,"sha256":sha(HANDOFF.read_bytes())}
    out["closure_table"]={"path":str(CLOSURE_TABLE),"bytes":CLOSURE_TABLE.stat().st_size,"sha256":sha(CLOSURE_TABLE.read_bytes())}
    review_materials=[]
    for row in manifest.get("runtime_abi",{}).get("abi_review_materials",[]):
        path=MANIFEST.parent/row["path"]; raw=path.read_bytes(); text=raw.decode("utf-8")
        counts={token:text.count(token) for token in ("compiled_fixed_root_id","expected_root_binding_digest","_root_binding_digest_for","m7_observation.schema.json")}
        review_materials.append({"role":row.get("role"),"path":row.get("path"),"bytes":len(raw),"sha256":sha(raw),"bytes_match":len(raw)==row.get("bytes"),"sha256_match":sha(raw)==row.get("sha256"),"token_counts":counts})
    vector_file=repo/"runtime-tests/test_stage5l_observation_contract.py"; vector_text=vector_file.read_text(encoding="utf-8")
    out["root_binding_pin_binding"]={
        "compiled_fixed_root_id":COMPILED_ROOT_ID,"expected_root_binding_digest":COMPILED_EXPECTED_PIN,
        "compiled_fields_present_in_abi_materials":all(any(x["token_counts"].get("compiled_fixed_root_id",0)>0 for x in review_materials if (x.get("role") or "").startswith("STAGE1_ABI")) and any(x["token_counts"].get("expected_root_binding_digest",0)>0 for x in review_materials if (x.get("role") or "").startswith("STAGE1_ABI")) for _ in [0]),
        "review_materials":review_materials,
        "schema_contract_root_binding":json.loads((repo/"src/adbflow/m7_observation.schema.json").read_text(encoding="utf-8")).get("x-adbflow-observation-contract",{}).get("root_confinement",{}).get("root_binding_digest"),
        "vector_file":{"path":"runtime-tests/test_stage5l_observation_contract.py","bytes":vector_file.stat().st_size,"sha256":sha(vector_file.read_bytes()),"synthetic_digest_present":CLARIFICATION2_VECTOR in vector_text,"expected_pin_present":COMPILED_EXPECTED_PIN in vector_text},
        "actual_os_pin_recompute":"NOT_RUN_UNVERIFIED",
    }
    protected=json.loads((ROOT/"qa/m7_v21/freeze_6dea75f2_protected_blobs.json").read_text(encoding="utf-8")); mismatches=[]; tree_rows={}
    raw_tree=git(repo,"ls-tree","-r","-z",COMMIT,binary=True);
    for rec in raw_tree.decode("utf-8").split("\0"):
        if not rec: continue
        meta,path=rec.split("\t",1); mode,typ,blob=meta.split(" "); tree_rows[path]=(mode,blob)
    for row in protected["bindings"]:
        if tree_rows.get(row["path"])!=(row["mode"],row["blob_sha1"]): mismatches.append(row["path"])
    out["protected"]={"count":len(protected["bindings"]),"mismatches":mismatches,"all_equal":len(mismatches)==0 and len(protected["bindings"])==55}
    repo_delivery=MANIFEST.parent; archives={}; member_rows={}
    with tempfile.TemporaryDirectory(prefix="m7qa-item279-rebuild-") as td:
        rebuild=Path(td)
        specs={"raw_tar":("raw.tar",["--format=tar"]),"prefixed_tar":("prefixed.tar",["--format=tar","--prefix=adbflow-r2-runtime-"+COMMIT+"/"]),"git_zip":("git.zip",["--format=zip","--prefix=adbflow-r2-runtime-"+COMMIT+"/"])}
        for key,(filename,opts) in specs.items():
            dest=rebuild/filename; subprocess.run(["git","-C",str(repo),"-c","core.autocrlf=false","archive",*opts,"--output="+str(dest),COMMIT],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE); spec=manifest["archives"][key]; art=(repo_delivery/spec["path"]).read_bytes(); rb=dest.read_bytes(); archives[key]={"rebuilt_bytes":len(rb),"rebuilt_sha256":sha(rb),"official_bytes":len(art),"official_sha256":sha(art),"matches_manifest":len(rb)==spec["bytes"] and sha(rb)==spec["sha256"]==sha(art)}
        # tar safe member/content checks and Git blob comparison
        for key in ("raw_tar","prefixed_tar"):
            spec=manifest["archives"][key]; prefix=spec["prefix"] or ""; path=rebuild/("raw.tar" if key=="raw_tar" else "prefixed.tar"); seen=set(); rows={}; bad=[]
            pax_members=[]
            with tarfile.open(path,"r:") as tf:
                pax_global=sorted(tf.pax_headers)
                for m in tf.getmembers():
                    name=m.name; raw=tf.extractfile(m).read() if m.isfile() else b""
                    if m.pax_headers:
                        pax_members.append(name)
                    if m.issym() or m.islnk() or not (m.isfile() or m.isdir()) or not safe_member(name) or name in seen: bad.append(name)
                    seen.add(name)
                    if m.isdir():
                        continue
                    rel=name[len(prefix):] if prefix and name.startswith(prefix) else name
                    if rel not in tree_rows: bad.append(rel); continue
                    git_raw=git(repo,"show",COMMIT+":"+rel,binary=True); blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
                    rows[rel]={"raw_sha256":sha(raw),"git_blob_sha1":blob,"mode":tree_rows[rel][0],"bytes":len(raw)}
                    if raw!=git_raw or raw.startswith(b"\xef\xbb\xbf") or b"\r" in raw: bad.append(rel)
            archives[key]["regular_files"]=len(rows); archives[key]["all_members"]=len(seen); archives[key]["pax_global_headers"]=pax_global; archives[key]["pax_member_headers"]=pax_members; archives[key]["bad_or_noncanonical"]=sorted(set(bad)); member_rows[key]=rows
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
        infos=zf.infolist(); names=[i.filename for i in infos]; payload={i.filename:zf.read(i) for i in infos}; wheel_info={"bytes":len(wheel_raw),"sha256":sha(wheel_raw),"manifest_match":len(wheel_raw)==wheel_rel["bytes"] and sha(wheel_raw)==wheel_rel["sha256"],"member_count":len(infos),"crc_testzip":zf.testzip(),"encrypted":any(i.flag_bits&1 for i in infos),"unsafe_members":[n for n in names if not safe_member(n) and not n.endswith("/")],"test_or_helper_members":[n for n in names if any(t in n.lower() for t in ("runtime-tests","recovery_child","lock_child","actor_fixture","test_r2_runtime","test_stage5g","test_stage5h","test_stage5i"))],"helper_members":[n for n in names if n.startswith("tests/") or "/tests/" in n],"pycache_members":[n for n in names if "__pycache__" in n or n.endswith(".pyc")],"observation_schema_present":"adbflow/m7_observation.schema.json" in payload}
        for row in manifest["runtime_abi"]["import_closure"]:
            member="adbflow/__init__.py" if row["module"]=="adbflow" else row["module"].replace(".","/")+".py"; raw=payload.get(member); src=git(repo,"show",COMMIT+":"+row["source_path"],binary=True); module_rows.append({"module":row["module"],"member":member,"wheel_matches_manifest":raw is not None and sha(raw)==row["sha256"],"git_matches_manifest":sha(src)==row["sha256"],"git_matches_wheel":raw==src})
        wheel_info["production_files_missing"]=sorted(str(p.relative_to(repo/"src")).replace("\\","/") for p in (repo/"src/adbflow").glob("*") if p.is_file() and str(p.relative_to(repo/"src")).replace("\\","/") not in names); wheel_info["extra_py"]=sorted(n for n in names if n.endswith(".py") and n not in {r["member"] for r in module_rows})
    out["wheel"]=wheel_info; out["import_closure"]={"row_count":len(module_rows),"all_equal":all(r["wheel_matches_manifest"] and r["git_matches_manifest"] and r["git_matches_wheel"] for r in module_rows),"module_rows":module_rows}
    out["static_ast"]=ast_info(repo)
    gate=json.loads(GATE.read_text(encoding="utf-8")); gate_bytes=GATE.read_bytes(); gate_sha=sha(gate_bytes); gate_root=GATE.parent
    resolved_gate=QOP.resolve_contained_output_path(GATE,gate_root)
    QOP.ensure_disjoint_from_protected_roots(gate_root,(repo,MANIFEST.parent,MANIFEST.parent.parent))
    gate_sources=[ROOT/"qa/m7_v21/item249_gate.py",ROOT/"qa/m7_v21/runtime_candidate_delivery.py"]
    gate_source_text={p.relative_to(ROOT).as_posix():p.read_text(encoding="utf-8") for p in gate_sources}
    old_reverse_replace_present=any("replace(temp_target)" in t or "target.replace(" in t and "temp_target" in t for t in gate_source_text.values())
    staging_residue=sorted(p.name for p in gate_root.iterdir() if p.name.startswith("."+GATE.name) and p.suffix==".tmp")
    out["qa_gate"]={"qa_head":git(ROOT,"rev-parse","HEAD"),"record_path":str(GATE),"record_bytes":len(gate_bytes),"record_sha256":gate_sha,"resolved_path":str(resolved_gate),"contained":True,"disjoint":True,"protected_roots":[str(repo.resolve()),str(MANIFEST.parent.resolve()),str(MANIFEST.parent.parent.resolve())],"no_staging_residue":not staging_residue,"staging_residue":staging_residue,"old_reversed_replace_absent":not old_reverse_replace_present,"atomic_publish_call":"QOP.atomic_write_json" in gate_source_text["qa/m7_v21/item249_gate.py"],"record_schema_errors":RD._schema_errors(gate,RD.PREFLIGHT_SCHEMA_PATH),"status":gate["status"],"readiness_status":gate["readiness_status"],"execution_ready":gate["execution_ready"],"a74_execution_allowed":gate["a74_execution_allowed"],"adapter_binding":gate["qa_only_adapter_binding"]["status"],"actor_enrollment_status":gate["actor_enrollment_status"],"current_a74":{**gate["current_a74"],"executed":0},"runtime_execution_performed":gate["runtime_execution_performed"],"checks":[{ "id":c["id"],"status":c["status"]} for c in gate["checks"]]}
    out["qa_gate"]["stage1_not_run_checks"]=[c["id"] for c in gate["checks"] if c.get("status")=="NOT_RUN"]
    out["qa_gate"]["stage1_abi_injection_local_exclusion_not_run"]=all(c.get("status")=="NOT_RUN" for c in gate["checks"] if c.get("id") in {"ABI_SIGNATURE_AND_ENTRY_SURFACE","PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY","LOCAL_EVIDENCE_AND_TEST_ONLY_IMPORT_EXCLUSION"})
    out["qa_gate"]["gate_sources_sha256"]={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in gate_sources}
    ast_result=out["static_ast"]; contract_audit=audit_contract_1_2_stage5l(repo); obs02_open=contract_audit["status"]=="OPEN"
    out["blocker_status"]={
      "actor_fixture_and_caller_override":"CLOSED","deployment_loader_and_monkeypatch":"CLOSED","transport_and_service_injection":"CLOSED","internal_only_and_protected_surface":"CLOSED","OBS-01_readonly_structure":"CLOSED_STATIC_RUNTIME_NOT_RUN","OBS-02_contract_machine_fields":"OPEN" if obs02_open else "CLOSED","helper_wheel_diff_check":"CLOSED"}
    out["obs01_assessment"]={"status":"CLOSED_STATIC_STRUCTURAL","runtime_os_no_write":"NOT_RUN_UNVERIFIED","evidence":{"observer_inspect_calls":ast_result["observer_inspect_calls"],"migration_class_exposes_inspect_state":ast_result["migration_class_exposes_inspect_state"],"migration_inspect_calls":ast_result["migration_inspect_calls"],"migration_inspect_forbidden_calls":ast_result["migration_inspect_forbidden_calls"],"readonly_imports":ast_result["readonly_imports"],"readonly_mutating_or_authority_calls":ast_result["readonly_mutating_or_authority_calls"],"readonly_fdopen_calls":ast_result["readonly_fdopen_calls"],"readonly_os_open_calls":ast_result["readonly_os_open_calls"],"bootstrap_inspect_forbidden_calls":ast_result["bootstrap_inspect_forbidden_calls"]}}
    out["obs02_assessment"]={"status":contract_audit["status"],"contract_sha256":contract_audit["schema"]["sha256"],"ruling":contract_audit["ruling"],"clarification1":contract_audit["clarification1"],"clarification2":contract_audit["clarification2"],"clarification3":contract_audit["clarification3"],"sections":contract_audit["sections"],"source_evidence":contract_audit["source_evidence"],"runtime_os_observations":"NOT_RUN_UNVERIFIED"}
    residual=[]
    if obs02_open:
        residual.append({"id":"ITEM279-OBS-02_REMAINS_OPEN","severity":"P0_STAGE1_ABI_CONTRACT_1_2_NOT_CONFORMANT","finding":"Stage5l failed one or more exact Contract 1.2 / clarification3 B/D/F checks; see pointer-level mismatches.","evidence":"docs/qa/m7-v21/evidence/item279-stage5l-independent-audit.json obs02_assessment.sections","action":"Close all exact B/D/F residuals and submit a new exact Stage1 candidate for QA re-review."})
        for key,label in (("A_ADS","A_ADS"),("B_root_binding","B_ROOT_BINDING"),("C_read_lifecycle","C_READ_LIFECYCLE"),("D_rejection","D_REJECTION"),("E_wait_reap","E_WAIT_REAP"),("F_whole_schema","F_WHOLE_SCHEMA")):
            if contract_audit["sections"][key]["status"]=="OPEN":
                residual.append({"id":"ITEM279-OBS-02-"+label,"severity":"P0_STAGE1_ABI_CONTRACT_1_2_NOT_CONFORMANT","finding":"Exact field/formula/validator mismatches are enumerated at pointer-level in obs02_assessment.sections."+key+".mismatches.","evidence":"src/adbflow/m7_observation.schema.json#/x-adbflow-observation-contract and /$defs; clarification3 SHA "+contract_audit["clarification3"]["sha256"],"action":"Align to Architecture Contract 1.2 plus exact clarification1/2/3 verbatim and submit new exact Stage1 candidate."})
    git_identity_ok=(out["git"]["observed_commit"]==COMMIT and out["git"]["observed_tree"]==TREE and out["git"]["observed_parents"]==[PARENT] and out["git"]["observed_branch"]==BRANCH and out["git"]["worktree_clean"] and out["git"]["freeze_is_ancestor"] and out["git"]["direct_parent_is_ancestor"] and not out["git"]["rejected_cfc_is_ancestor"] and out["git"]["diff_check_freeze_rc"]==0 and out["git"]["diff_check_parent_rc"]==0 and out["git"]["delta_files_vs_freeze"]==52 and out["protected"]["all_equal"])
    spec_hashes_ok=all(contract_audit[k]["matches"] for k in ("ruling","clarification1","clarification2","clarification3"))
    manifest_accounting_ok=(out["manifest"]["matches_expected"] and not out["manifest"]["validate_manifest_errors"] and out["stage1_report"]["matches_expected"] and out["protected_abi"]["count"]==3 and out["protected_abi"]["internal_only_ids_absent"])
    archive_matches=all(out["archives"][k]["matches_manifest"] and not out["archives"][k]["bad_or_noncanonical"] for k in ("raw_tar","prefixed_tar","git_zip"))
    archive_safe=(out["archives"]["raw_tar"]["regular_files"]==115 and out["archives"]["prefixed_tar"]["regular_files"]==115 and out["archives"]["git_zip"]["regular_files"]==115 and out["archives"]["git_zip"]["crc_testzip"] is None and not out["archives"]["git_zip"]["encrypted"])
    member_ok=(out["member_hashes"]["rows"]==115 and out["member_hashes"]["unique"] and not out["member_hashes"]["bad_rows"] and out["member_hashes"]["archive_member_sets_equal"])
    wheel_ok=(out["wheel"]["manifest_match"] and out["wheel"]["crc_testzip"] is None and not out["wheel"]["encrypted"] and not out["wheel"]["unsafe_members"] and not out["wheel"]["test_or_helper_members"] and not out["wheel"]["helper_members"] and not out["wheel"]["pycache_members"] and not out["wheel"]["production_files_missing"] and not out["wheel"]["extra_py"] and out["wheel"]["observation_schema_present"] and out["import_closure"]["all_equal"] and out["import_closure"]["row_count"]==32)
    root_pin_crossrefs_ok=(out["root_binding_pin_binding"]["compiled_fields_present_in_abi_materials"] and all(x["bytes_match"] and x["sha256_match"] for x in out["root_binding_pin_binding"]["review_materials"]) and out["root_binding_pin_binding"]["vector_file"]["synthetic_digest_present"] and out["root_binding_pin_binding"]["vector_file"]["expected_pin_present"] and out["root_binding_pin_binding"]["schema_contract_root_binding"]=="T_HEX64_RECOMPUTED_FROM_PROTECTED_ROOT_AND_COMPILED_DEPLOYMENT_NOT_CALLER")
    gate_ok=(out["qa_gate"]["status"]=="PRELIMINARY_ABI_ONLY" and out["qa_gate"]["readiness_status"]=="NOT_READY" and not out["qa_gate"]["execution_ready"] and not out["qa_gate"]["a74_execution_allowed"] and out["qa_gate"]["adapter_binding"]=="NOT_BOUND" and out["qa_gate"]["actor_enrollment_status"]=="NOT_ENROLLED_STAGE1_PRELIMINARY" and not out["qa_gate"]["record_schema_errors"] and out["qa_gate"]["contained"] and out["qa_gate"]["disjoint"] and out["qa_gate"]["no_staging_residue"] and out["qa_gate"]["old_reversed_replace_absent"] and out["qa_gate"]["atomic_publish_call"] and not out["qa_gate"]["runtime_execution_performed"] and out["qa_gate"]["current_a74"]=={"PASS":0,"FAIL":0,"NOT_RUN":74,"BLOCKED":0,"executed":0} and set(out["qa_gate"]["stage1_not_run_checks"])=={"ABI_SIGNATURE_AND_ENTRY_SURFACE","PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY","LOCAL_EVIDENCE_AND_TEST_ONLY_IMPORT_EXCLUSION"})
    out["stage1_integrity_checks"]={"git_identity":git_identity_ok,"spec_hashes":spec_hashes_ok,"manifest_accounting":manifest_accounting_ok,"archive_rebuild":archive_matches,"archive_safe_and_lf":archive_safe,"member_hashes":member_ok,"wheel_and_import_closure":wheel_ok,"root_pin_crossrefs":root_pin_crossrefs_ok,"qa_gate":gate_ok,"all_ok":all((git_identity_ok,spec_hashes_ok,manifest_accounting_ok,archive_matches,archive_safe,member_ok,wheel_ok,root_pin_crossrefs_ok,gate_ok))}
    for flag,bid,finding,evidence in (
        (git_identity_ok,"ITEM279-BLOCK-EXACT-GIT","Exact candidate commit/tree/parent/branch/clean/ancestry/diff/protected identity failed.","audit.git and audit.protected"),
        (spec_hashes_ok,"ITEM279-BLOCK-AUTHORITY-SPEC","One or more authoritative specification bytes/SHA did not match.","audit.obs02_assessment ruling/clarification1/2/3"),
        (manifest_accounting_ok,"ITEM279-BLOCK-MANIFEST-OR-STAGE1","Manifest bytes/SHA/schema validation, Stage1 report pin, or protected ABI surface failed.","audit.manifest, stage1_report, protected_abi"),
        (archive_matches and archive_safe and member_ok,"ITEM279-BLOCK-ARCHIVES","Archive rebuild, safe member/hash/CRC/PAX/LF, or 115-row member accounting failed.","audit.archives and member_hashes"),
        (wheel_ok,"ITEM279-BLOCK-WHEEL-OR-IMPORT-CLOSURE","Wheel inventory/hash, helper exclusion, binary closure, or 32-module import closure failed.","audit.wheel and import_closure"),
        (root_pin_crossrefs_ok,"ITEM279-BLOCK-ROOT-PIN-CROSSREF","Compiled root pin fields/value/formula mapping is not consistently fixed in ABI materials/schema/vectors.","audit.root_binding_pin_binding"),
        (gate_ok,"ITEM279-BLOCK-QA-GATE","Fixed QA gate record/containment/path publication/Stage1 bounded statuses failed.","audit.qa_gate"),
    ):
        if not flag: residual.append({"id":bid,"severity":"P1_QA_EVIDENCE_OR_PREFLIGHT","finding":finding,"evidence":evidence,"action":"Reconstruct the exact QA evidence or return the candidate for correction before Stage1 preliminary is accepted."})
    out["residual_findings"]=residual

    out["runtime_executed"]=False; out["adapter_written"]=False; out["candidate_modified"]=False
    out["counts"]={"A74_PASS":0,"A74_FAIL":0,"A74_NOT_RUN":74,"A74_BLOCKED":0,"executed":0,"B14":"DEFERRED_BY_OWNER/NOT_RUN_NO_SEAMS","C5":"UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED","untested_non_a":19,"total_93":{"PASS":0,"NOT_RUN":88,"BLOCKED":5},"formal_signoff":"PENDING_NOT_SIGNED"}
    return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--repo",required=True); ap.add_argument("--output"); a=ap.parse_args(); report=audit(Path(a.repo)); text=json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n";
    if a.output: Path(a.output).write_text(text,encoding="utf-8",newline="\n")
    print(json.dumps({"blockers":report["blocker_status"],"manifest_errors":len(report["manifest"]["validate_manifest_errors"]),"protected_all_equal":report["protected"]["all_equal"],"import_all_equal":report["import_closure"]["all_equal"],"import_closure_rows":report["import_closure"]["row_count"],"gate":report["qa_gate"]["status"],"obs02_sections":{k:v["status"] for k,v in report["obs02_assessment"]["sections"].items()},"residuals":len(report["residual_findings"])},ensure_ascii=False,sort_keys=True))
if __name__=="__main__": main()
