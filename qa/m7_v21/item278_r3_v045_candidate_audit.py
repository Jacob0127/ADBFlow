from __future__ import annotations
import argparse, ast, base64, collections, copy, hashlib, importlib.util, json, os, re, subprocess, sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
ENVELOPE = Path("C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-r3-akey011-contract-candidate-v0.4.5-review-envelope.json")
ARCH_REVIEW = Path("C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-r3-akey011-contract-candidate-v0.4.5-architecture-review.md")
BASE = "6dea75f225b86252130b02be914828727a85187a"
BASE_TREE = "51632f327fa57d524b8c77ea8644e310954906c1"
TAG = "adbflow-v2.2-r2-authoritative-freeze-corrected"
TAG_OBJECT = "35c0b5b3387232746beeb76cb205cac3ca1d7cda"
SUBJECT = "e1a055fa859c2b456658286a87145ab3d8c33b9d"
SUBJECT_TREE = "2e358270403d14f91d7a9924d044df8246415b80"
SUBJECT_PARENT = "0d10cd39e494496ba19e78f1f3748103e7e8ae01"
TIP = "5e8e600751b9527c91468784413c7d381b7cc15c"
TIP_TREE = "f2d38598fa860d696a292bd76b82c4904e08a24e"
OLD_V044_TIP = "528b2665b9ec49881ccd105838a4e1c96b696a14"
OLD_V044_TREE = "e3565be8764aad314ee6d6e8058e1e5d35e5af77"
BRANCH = "contract/adbflow-r3-akey011-trusted-backup-v04"
CANDIDATE_ID = "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.5"
ENVELOPE_SHA = "349f959b6975e101b90e2a5caa0e29aa3d224887fb9be9936bbdc36b11438724"
ARCH_SHA = "d17a0451029be04c373b9ea69c5f521adef847b43774afb9f63a479ebd5b903d"
SCOPE_PREFIXES = ("docs/phase1/r3-akey011/", "src/adbflow/r3_akey011/", "tests/r3_akey011/", "tools/r3_akey011/")
ORIGINAL_INPUTS = {
    "docs/phase1/r3-akey011/inputs/v04-main-draft.md": (34612, "67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5"),
    "docs/phase1/r3-akey011/inputs/v04-matrix.json": (19684, "21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17"),
    "docs/phase1/r3-akey011/inputs/v04-cover.md": (5542, "6a6fab3c09aa9fb8161223a7a8ef00d4dd66a5528b32e179b2d5d01f6e82dde0"),
    "docs/phase1/r3-akey011/inputs/v04-metadata-correction.md": (2635, "81f523d4f8b8554c318d37405e551981196ab8dac5a8c1384b7df81ff060f82d"),
    "docs/phase1/r3-akey011/inputs/v04-manifest.json": (5866, "29710ab8e27fcc86074c7dd9cebd0b992769338c29732ab3d3e1668316421418"),
    "docs/phase1/r3-akey011/inputs/qa-v04-feedback.json": (64130, "a9384bbe82566b3c719ac41737f3c79def69317d44fc1b559aa5522a142d29df"),
    "docs/phase1/r3-akey011/inputs/qa-v04-vectors.json": (14313, "c7af1525596549ff2f3be05e202e1ce766dfa6be80c27c80bb0b7af619405508"),
    "docs/phase1/r3-akey011/inputs/qa-v04-oracle.py": (50215, "9af0c6c520c166e577580d179f91fd2bf5a73ea15fb970de9ba1bf479594933e"),
    "docs/phase1/r3-akey011/inputs/qa-v04-review.md": (9035, "11bfcd2f0d965fd3a2de0deb5175c30f666f1b7fbe19e799c1e05645183a4994"),
}
NONCANON_IDS = [
    "V045-PINS-008", "V045-RECEIPT-008", "V045-MANIFEST-007", "V045-PROOF-008",
    "V045-JOURNAL-023", "V045-MIGRATION-007", "V045-RETIREMENT-008",
    "V045-RECOVERY-017", "V045-RECOVERY-018",
]
C05 = ("automatic_recovery", "old_proof_reconstruction", "consumption_release_on_recovery")
FORBIDDEN_PROBES = (
    "qa925_unexpected_extra_field", "authorization_evidence_byte_length",
    "authorization_evidence_sha256", "durable_copies", "automatic_recovery",
    "old_proof_reconstruction", "consumption_release_on_recovery",
)

def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key: " + key)
        out[key] = value
    return out

def _no_const(label):
    raise ValueError("non-finite JSON constant: " + label)

def load_unique(path: Path) -> Any:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_no_const)

def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

def git(repo: Path, *args: str, binary: bool = False):
    p = subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError("git " + " ".join(args) + ": " + p.stderr.decode("utf-8", "replace"))
    return p.stdout if binary else p.stdout.decode("utf-8", "replace").strip()

def git_show(repo: Path, commit: str, path: str) -> bytes:
    return git(repo, "show", commit + ":" + path, binary=True)

def run_cmd(py: str, args: list[str], *, cwd: Path) -> dict[str, Any]:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(cwd / "src") if (cwd / "src").exists() else env.get("PYTHONPATH", "")
    p = subprocess.run([py, "-B", *args], cwd=str(cwd), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout = p.stdout.decode("utf-8", "replace")
    stderr = p.stderr.decode("utf-8", "replace")
    return {"command": "python -B " + " ".join(args), "rc": p.returncode, "stdout_bytes": len(p.stdout),
            "stdout_sha256": sha(p.stdout), "stdout": stdout, "stderr": stderr}

def last_json(text: str) -> Any:
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                return json.loads(line)
            except Exception:
                pass
    return None

def git_diff_check(repo: Path, a: str, b: str) -> dict[str, Any]:
    p = subprocess.run(["git", "-C", str(repo), "diff", "--check", a, b], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    lines = p.stdout.decode("utf-8", "replace").splitlines()
    counts = collections.Counter()
    for line in lines:
        m = re.match(r"^([^:]+):\d+: (?:trailing whitespace|space before tab|new blank line at EOF)\.", line)
        if m:
            counts[m.group(1)] += 1
    return {"rc": p.returncode, "warning_lines": len(lines), "whitespace_lines": sum(counts.values()),
            "affected_paths": dict(sorted(counts.items()))}

def command_results(py: str, repo: Path, vector_report: Path) -> dict[str, Any]:
    cmds = {
        "schema_check": ["tools/r3_akey011/validate_candidate.py", "--schema-check"],
        "matrix_check": ["tools/r3_akey011/validate_candidate.py", "--matrix-check"],
        "vector_runner": ["tools/r3_akey011/vector_runner_v045.py", "--report", str(vector_report)],
        "coverage": ["tools/r3_akey011/check_coverage_v045.py"],
        "crosswalk_resolver": ["tools/r3_akey011/resolve_crosswalk_v045.py"],
        "legacy_regression": ["tools/r3_akey011/test_legacy_6dea.py"],
        "manifest_accounting": ["tools/r3_akey011/check_manifest_accounting_v045.py"],
        "noncanonical_cli": ["tools/r3_akey011/check_noncanonical_audit_cli_v045.py"],
        "closed_gate": ["tools/r3_akey011/check_closed_gate_v045.py"],
        "workspace_hygiene": ["tools/r3_akey011/check_workspace_hygiene_v045.py"],
        "clean_checkout": ["tools/r3_akey011/check_clean_checkout_v045.py", "--commit", TIP],
    }
    out = {}
    for name, args in cmds.items():
        raw = run_cmd(py, args, cwd=repo)
        parsed = last_json(raw["stdout"])
        item = {"command": raw["command"], "rc": raw["rc"], "stdout_bytes": raw["stdout_bytes"], "stdout_sha256": raw["stdout_sha256"]}
        if parsed is not None:
            if name == "coverage":
                item["result"] = {
                    "matrix_complete": parsed.get("matrix_complete"), "supported_record_types": parsed.get("supported_record_types"),
                    "all_mandatory_families_accept_and_reject": parsed.get("all_mandatory_families_accept_and_reject"),
                    "assertions_executed": parsed.get("assertions_executed"), "rule_symbols_invoked": parsed.get("rule_symbols_invoked"),
                    "audit_raw_consumer_count": parsed.get("audit_raw_canonicality", {}).get("consumer_count"),
                    "all_consumers_have_indented_reject_and_both_helpers": parsed.get("audit_raw_canonicality", {}).get("all_consumers_have_indented_reject_and_both_helpers"),
                    "direct_parse_json_audit_raw_count": parsed.get("audit_raw_canonicality", {}).get("direct_parse_json_audit_raw_count"),
                    "mandatory_families": parsed.get("mandatory_families"), "errors": parsed.get("errors"),
                }
            elif name == "matrix_check":
                item["result"] = {k: parsed.get(k) for k in ("scope", "record_types", "passed", "rc")}
            elif name == "vector_runner":
                item["result"] = {k: parsed.get(k) for k in ("kind", "total", "passed", "accept", "reject", "assertions", "rc")}
                item["report"] = {"path": str(vector_report), "bytes": vector_report.stat().st_size, "sha256": sha(vector_report.read_bytes())}
            elif name == "manifest_accounting":
                item["result"] = {"rc": parsed.get("rc"), "errors": parsed.get("errors"), "subject_artifacts_checked": parsed.get("subject_artifacts_checked"),
                                  "evidence_files_checked": parsed.get("evidence_files_checked"), "envelope_self_pin": parsed.get("envelope_self_pin")}
            elif name == "noncanonical_cli":
                item["result"] = {"rc": parsed.get("rc"), "passed": parsed.get("passed"), "consumer_types": parsed.get("consumer_types"), "checks": parsed.get("checks")}
            elif name == "clean_checkout":
                item["result"] = {k: parsed.get(k) for k in ("rc", "core_autocrlf", "tracked_paths_checked", "original_inputs_checked", "mismatches", "errors", "commit", "tree")}
            else:
                item["result"] = parsed
        out[name] = item
    unittest_cmd = ["-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-q"]
    ut = run_cmd(py, unittest_cmd, cwd=repo)
    m = re.search(r"Ran (\d+) tests", ut["stderr"] + "\n" + ut["stdout"])
    out["unittest"] = {"command": ut["command"], "rc": ut["rc"], "stdout_bytes": ut["stdout_bytes"],
                       "stdout_sha256": ut["stdout_sha256"], "methods": int(m.group(1)) if m else None,
                       "ok": "OK" in (ut["stderr"] + "\n" + ut["stdout"])}
    return out

def schema_analysis(bundle: dict[str, Any]) -> dict[str, Any]:
    allowed = {"$schema", "$id", "title", "description", "$defs", "$ref", "type", "properties", "required",
               "additionalProperties", "const", "enum", "pattern", "minLength", "maxLength", "minimum", "maximum",
               "items", "minItems", "maxItems", "uniqueItems", "allOf", "anyOf", "oneOf", "not", "if", "then", "else",
               "contentEncoding"}
    unknown = []
    refs = []
    typed_objects = []
    closure_bad = []
    req_bad = []
    unconstrained = []
    patterns = set()
    def resolve_ref(ref):
        if not ref.startswith("#/$defs/"):
            return False
        cur = bundle
        for part in ref[2:].split("/"):
            if not isinstance(cur, dict) or part not in cur:
                return False
            cur = cur[part]
        return True
    def walk(node, path="$"):
        if not isinstance(node, dict):
            return
        for k, v in node.items():
            if k.startswith("x-"):
                pass
            elif k not in allowed:
                unknown.append([path, k])
            if k == "$ref":
                refs.append(v)
            if k == "pattern":
                patterns.add(v)
            if k in ("properties", "$defs") and isinstance(v, dict):
                for name, sub in v.items():
                    sp = path + "/" + k + "/" + name
                    if k == "properties" and isinstance(sub, dict):
                        ts = sub.get("type")
                        is_str = ts == "string" or (isinstance(ts, list) and "string" in ts)
                        if is_str and not any(x in sub for x in ("$ref", "const", "enum", "pattern", "minLength", "maxLength")):
                            unconstrained.append(sp)
                    walk(sub, sp)
            elif k in ("items", "not", "if", "then", "else") and isinstance(v, dict):
                walk(v, path + "/" + k)
            elif k == "additionalProperties" and isinstance(v, dict):
                walk(v, path + "/" + k)
            elif k in ("allOf", "anyOf", "oneOf") and isinstance(v, list):
                for i, sub in enumerate(v):
                    walk(sub, path + "/" + k + "/" + str(i))
        if node.get("type") == "object":
            typed_objects.append(path)
            if node.get("additionalProperties") is not False:
                closure_bad.append(path)
            props = node.get("properties", {})
            if any(key not in props for key in node.get("required", [])):
                req_bad.append(path)
    walk(bundle)
    record_types = [x["$ref"].rsplit("/", 1)[-1] for x in bundle.get("oneOf", []) if isinstance(x, dict) and isinstance(x.get("$ref"), str)]
    return {
        "dialect": bundle.get("$schema"), "definitions": len(bundle.get("$defs", {})),
        "record_types": record_types, "record_type_count": len(record_types), "record_types_unique": len(record_types) == len(set(record_types)),
        "typed_object_nodes": len(typed_objects), "all_typed_objects_closed": not closure_bad, "unclosed_typed_objects": closure_bad,
        "required_keys_missing_properties": req_bad, "unknown_schema_keywords": unknown,
        "unresolved_refs": sorted({r for r in refs if not resolve_ref(r)}), "ref_count": len(refs),
        "unconstrained_string_properties": unconstrained, "pattern_count": len(patterns),
    }


class QaSchemaEvaluator:
    """QA-owned, dependency-free evaluator for the keyword set used by this bundle."""
    def __init__(self, bundle: dict[str, Any]):
        self.bundle = bundle

    @staticmethod
    def _same(left: Any, right: Any) -> bool:
        return type(left) is type(right) and left == right

    @staticmethod
    def _matches_type(value: Any, name: str) -> bool:
        return {"object": isinstance(value, dict), "array": isinstance(value, list),
                "string": type(value) is str, "integer": type(value) is int,
                "number": type(value) in (int, float), "boolean": type(value) is bool,
                "null": value is None}.get(name, False)

    def _resolve(self, ref: str) -> Any:
        if not ref.startswith("#/"):
            raise ValueError("non-local ref: " + ref)
        cur: Any = self.bundle
        for raw in ref[2:].split("/"):
            key = raw.replace("~1", "/").replace("~0", "~")
            if not isinstance(cur, dict) or key not in cur:
                raise KeyError(ref)
            cur = cur[key]
        return cur

    def _eval(self, value: Any, schema: Any, path: str, errors: list[str]) -> None:
        if schema is True:
            return
        if schema is False:
            errors.append(path + ": false schema")
            return
        if "$ref" in schema:
            self._eval(value, self._resolve(schema["$ref"]), path, errors)
        if "type" in schema:
            names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
            if not any(self._matches_type(value, name) for name in names):
                errors.append(path + ": wrong type")
                return
        if "const" in schema and not self._same(value, schema["const"]):
            errors.append(path + ": const mismatch")
        if "enum" in schema and not any(self._same(value, x) for x in schema["enum"]):
            errors.append(path + ": enum mismatch")
        if isinstance(value, str):
            if "pattern" in schema and re.search(schema["pattern"], value) is None:
                errors.append(path + ": pattern mismatch")
            if len(value) < schema.get("minLength", 0):
                errors.append(path + ": too short")
            if "maxLength" in schema and len(value) > schema["maxLength"]:
                errors.append(path + ": too long")
        if type(value) in (int, float):
            if "minimum" in schema and value < schema["minimum"]:
                errors.append(path + ": below minimum")
            if "maximum" in schema and value > schema["maximum"]:
                errors.append(path + ": above maximum")
        if isinstance(value, list):
            if len(value) < schema.get("minItems", 0):
                errors.append(path + ": too few items")
            if "maxItems" in schema and len(value) > schema["maxItems"]:
                errors.append(path + ": too many items")
            if schema.get("uniqueItems"):
                enc = [json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for x in value]
                if len(enc) != len(set(enc)):
                    errors.append(path + ": duplicate item")
            if "items" in schema:
                for i, item in enumerate(value):
                    self._eval(item, schema["items"], path + "[" + str(i) + "]", errors)
        if isinstance(value, dict):
            props = schema.get("properties", {})
            for key in schema.get("required", []):
                if key not in value:
                    errors.append(path + ": missing " + key)
            for key, item in value.items():
                if key in props:
                    self._eval(item, props[key], path + "." + key, errors)
                elif schema.get("additionalProperties") is False:
                    errors.append(path + ": extra " + key)
                elif isinstance(schema.get("additionalProperties"), dict):
                    self._eval(item, schema["additionalProperties"], path + "." + key, errors)
        for child in schema.get("allOf", []):
            self._eval(value, child, path, errors)
        if "anyOf" in schema:
            matches = 0
            for child in schema["anyOf"]:
                nested: list[str] = []
                self._eval(value, child, path, nested)
                matches += int(not nested)
            if matches == 0:
                errors.append(path + ": anyOf mismatch")
        if "oneOf" in schema:
            matches = 0
            for child in schema["oneOf"]:
                nested = []
                self._eval(value, child, path, nested)
                matches += int(not nested)
            if matches != 1:
                errors.append(path + ": oneOf matched " + str(matches))
        if "not" in schema:
            nested = []
            self._eval(value, schema["not"], path, nested)
            if not nested:
                errors.append(path + ": not matched")
        if "if" in schema:
            nested = []
            self._eval(value, schema["if"], path, nested)
            branch = schema.get("then") if not nested else schema.get("else")
            if branch is not None:
                self._eval(value, branch, path, errors)

    def check(self, value: Any, definition: str) -> list[str]:
        errors: list[str] = []
        self._eval(value, self.bundle["$defs"][definition], "$", errors)
        return errors


def object_node_paths(value: Any, path: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    out: list[tuple[Any, ...]] = []
    if isinstance(value, dict):
        out.append(path)
        for key, child in value.items():
            out.extend(object_node_paths(child, path + (key,)))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            out.extend(object_node_paths(child, path + (i,)))
    return out


def all_node_paths(value: Any, path: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    out: list[tuple[Any, ...]] = [path]
    if isinstance(value, dict):
        for key, child in value.items():
            out.extend(all_node_paths(child, path + (key,)))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            out.extend(all_node_paths(child, path + (i,)))
    return out


def get_at(value: Any, path: tuple[Any, ...]) -> Any:
    cur = value
    for key in path:
        cur = cur[key]
    return cur


def set_at(value: Any, path: tuple[Any, ...], replacement: Any) -> Any:
    cur = value
    for key in path[:-1]:
        cur = cur[key]
    cur[path[-1]] = replacement


def delete_at(value: Any, path: tuple[Any, ...]) -> None:
    cur = value
    for key in path[:-1]:
        cur = cur[key]
    del cur[path[-1]]

def audit(repo: Path, py: str, vector_report: Path) -> dict[str, Any]:
    repo = repo.resolve()
    env_raw = ENVELOPE.read_bytes()
    arch_raw = ARCH_REVIEW.read_bytes()
    out: dict[str, Any] = {
        "kind": "QA_M7_V21_ITEM278_R3_AKEY011_V045_CONTRACT_CANDIDATE_AUDIT",
        "schema_version": "1.0", "recorded_date": "2026-12-31",
        "scope": "INDEPENDENT_READ_ONLY_RULE_REVIEW_AND_TEST_ONLY_SYNTHETIC_EXECUTION",
        "external_inputs": {
            "envelope": {"path": str(ENVELOPE), "bytes": len(env_raw), "sha256": sha(env_raw), "expected_sha256": ENVELOPE_SHA},
            "architecture_review": {"path": str(ARCH_REVIEW), "bytes": len(arch_raw), "sha256": sha(arch_raw), "expected_sha256": ARCH_SHA},
        },
    }
    envelope = load_unique(ENVELOPE)
    manifest_path = "docs/phase1/r3-akey011/candidate-manifest-v0.4.5.json"
    schema_path = "docs/phase1/r3-akey011/schemas/r3-akey011-v0.4.5.schema.json"
    crosswalk_path = "docs/phase1/r3-akey011/crosswalk-v0.4.5.json"
    vectors_path = "tests/r3_akey011/vectors-v0.4.5.json"
    vector_results_path = "tests/r3_akey011/vector-run-results-v0.4.5.json"
    legacy_path = "docs/phase1/r3-akey011/legacy-6dea-diff-v0.4.5.json"
    manifest_raw = git_show(repo, TIP, manifest_path)
    manifest = json.loads(manifest_raw.decode("utf-8"))
    out["git"] = {
        "branch": git(repo, "branch", "--show-current"), "head": git(repo, "rev-parse", "HEAD"),
        "status_porcelain": git(repo, "status", "--porcelain"),
        "tip_commit": git(repo, "rev-parse", TIP + "^{commit}"), "tip_tree": git(repo, "rev-parse", TIP + "^{tree}"),
        "tip_parents": git(repo, "show", "-s", "--format=%P", TIP).split(),
        "subject_commit": git(repo, "rev-parse", SUBJECT + "^{commit}"), "subject_tree": git(repo, "rev-parse", SUBJECT + "^{tree}"),
        "subject_parent": git(repo, "show", "-s", "--format=%P", SUBJECT).split(),
        "subject_lineage": git(repo, "rev-list", "--reverse", BASE + ".." + SUBJECT).splitlines(),
        "old_v044_commit_preserved": git(repo, "rev-parse", OLD_V044_TIP + "^{commit}") == OLD_V044_TIP,
        "old_v044_tree_preserved": git(repo, "rev-parse", OLD_V044_TIP + "^{tree}") == OLD_V044_TREE,
        "old_v044_is_ancestor": subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", OLD_V044_TIP, TIP]).returncode == 0,
        "base_commit": git(repo, "rev-parse", BASE + "^{commit}"), "base_tree": git(repo, "rev-parse", BASE + "^{tree}"),
        "base_is_ancestor": subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", BASE, TIP]).returncode == 0,
        "subject_is_ancestor": subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", SUBJECT, TIP]).returncode == 0,
        "subject_is_direct_parent": git(repo, "show", "-s", "--format=%P", TIP).split() == [SUBJECT],
        "tag_object": git(repo, "rev-parse", TAG + "^{tag}"), "tag_commit": git(repo, "rev-parse", TAG + "^{commit}"),
        "tags_pointing_at_tip": git(repo, "tag", "--points-at", TIP).splitlines(),
        "commit_count_base_to_tip": int(git(repo, "rev-list", "--count", BASE + ".." + TIP)),
    }
    post = set(git(repo, "rev-list", BASE + ".." + TIP).splitlines())
    tags = git(repo, "for-each-ref", "refs/tags", "--format=%(refname:short) %(objectname) %(*objectname)").splitlines()
    new_tags = []
    for line in tags:
        parts = line.split()
        if len(parts) >= 3 and parts[2] in post:
            new_tags.append(parts[0])
    out["git"]["tags_on_post_base_commits"] = sorted(new_tags)
    name_status = [row.split("\t") for row in git(repo, "diff", "--name-status", BASE, TIP).splitlines()]
    names = [row[-1] for row in name_status]
    out["git"]["diff"] = {
        "file_count": len(names), "status_counts": dict(collections.Counter(row[0] for row in name_status)),
        "outside_allowed_scope": [n for n in names if n != ".gitattributes" and not n.startswith(SCOPE_PREFIXES)],
        "paths": names, "shortstat": git(repo, "diff", "--shortstat", BASE, TIP),
        "diff_check": git_diff_check(repo, BASE, TIP),
    }
    # Protected runtime blobs from frozen base.
    protected = json.loads((ROOT / "qa/m7_v21/freeze_6dea75f2_protected_blobs.json").read_text(encoding="utf-8"))
    tree = {}
    for rec in git(repo, "ls-tree", "-r", "-z", TIP, binary=True).decode("utf-8").split("\0"):
        if rec:
            meta, path = rec.split("\t", 1)
            mode, typ, blob = meta.split(" ")
            tree[path] = (mode, blob)
    mism = [r["path"] for r in protected["bindings"] if tree.get(r["path"]) != (r["mode"], r["blob_sha1"])]
    out["protected_6dea"] = {"count": len(protected["bindings"]), "all_equal": len(protected["bindings"]) == 55 and not mism, "mismatches": mism}

    # Artifact accounting.
    subject_rows = manifest["subject_artifacts"]
    evidence_rows = manifest["evidence_files"]
    subject_paths = [x["path"] for x in subject_rows]
    evidence_paths = [x["path"] for x in evidence_rows]
    subj_checks, ev_checks = [], []
    for row in subject_rows:
        raw = git_show(repo, SUBJECT, row["path"])
        subj_checks.append({"path": row["path"], "ok": len(raw) == row["bytes"] and sha(raw) == row["sha256"]})
    for row in evidence_rows:
        raw = git_show(repo, TIP, row["path"])
        ev_checks.append({"path": row["path"], "ok": len(raw) == row["bytes"] and sha(raw) == row["sha256"]})
    env_inputs = []
    for role, row in sorted(envelope["tracked_review_inputs"].items()):
        raw = git_show(repo, TIP, row["path"])
        env_inputs.append({"role": role, "path": row["path"], "ok": len(raw) == row["bytes"] and sha(raw) == row["sha256"]})
    original = {}
    for path, (expected_bytes, expected_sha) in ORIGINAL_INPUTS.items():
        raw = git_show(repo, TIP, path)
        original[path] = {"bytes": len(raw), "sha256": sha(raw), "ok": len(raw) == expected_bytes and sha(raw) == expected_sha}
    diff_diag = []
    for name in names:
        blob = git_show(repo, TIP, name)
        wf = (repo / name).read_bytes()
        try:
            blob.decode("utf-8")
            utf8 = True
        except UnicodeDecodeError:
            utf8 = False
        diff_diag.append({"path": name, "bytes": len(blob), "sha256": sha(blob), "worktree_equal": blob == wf,
                          "utf8": utf8, "bom": blob.startswith(b"\xef\xbb\xbf"), "nul": b"\x00" in blob,
                          "cr": blob.count(b"\r"), "lf": blob.count(b"\n"),
                          "trailing_whitespace_lines": sum(1 for line in blob.split(b"\n") if line.endswith((b" ", b"\t")))})
    subject_changed_vs_old = set(git(repo, "diff", "--name-only", OLD_V044_TIP, SUBJECT).splitlines())
    tip_changed_vs_subject = set(git(repo, "diff", "--name-only", SUBJECT, TIP).splitlines())
    old_v044_authored_paths = set(git(repo, "diff", "--name-only", OLD_V044_TIP, TIP).splitlines())
    attrs = git_show(repo, TIP, ".gitattributes").decode("utf-8")
    exception_paths = [line.split()[0] for line in attrs.splitlines()
                       if line.strip() and not line.startswith("#") and "whitespace=" in line]
    exception_rows = []
    for path in exception_paths:
        tip_blob = git_show(repo, TIP, path)
        old_blob = git_show(repo, OLD_V044_TIP, path)
        exception_rows.append({"path": path, "unchanged_from_old_v044": tip_blob == old_blob,
                               "bytes": len(tip_blob), "sha256": sha(tip_blob),
                               "cr": tip_blob.count(b"\r"), "lf": tip_blob.count(b"\n"),
                               "trailing_whitespace_lines": sum(1 for line in tip_blob.split(b"\n") if line.endswith((b" ", b"\t")))})
    authored_diag = [x for x in diff_diag if x["path"] in old_v044_authored_paths]
    out["artifacts"] = {
        "manifest": {"path": manifest_path, "bytes": len(manifest_raw), "sha256": sha(manifest_raw),
                     "worktree_equal": (repo / manifest_path).read_bytes() == manifest_raw,
                     "manifest_contains_own_sha_hex": sha(manifest_raw) in manifest_raw.decode("utf-8"),
                     "candidate_id": manifest.get("candidate_id"), "status": manifest.get("status"),
                     "authority": manifest.get("authority"), "manifest_evidence_record": manifest.get("manifest_evidence_record"),
                     "subject_files_count": len(subject_paths), "subject_files_unique": len(subject_paths) == len(set(subject_paths)),
                     "evidence_files_count": len(evidence_paths), "evidence_files_unique": len(evidence_paths) == len(set(evidence_paths)),
                     "subject_evidence_overlap": sorted(set(subject_paths) & set(evidence_paths)),
                     "subject_checks_ok": all(x["ok"] for x in subj_checks), "evidence_checks_ok": all(x["ok"] for x in ev_checks)},
        "subject_artifacts": subj_checks, "evidence_files": ev_checks, "envelope_tracked_inputs": env_inputs,
        "original_v04_inputs": original, "all_117_blob_worktree_equal": all(x["worktree_equal"] for x in diff_diag),
        "utf8_bom_nul_or_worktree_errors": [x for x in diff_diag if not x["worktree_equal"] or not x["utf8"] or x["bom"] or x["nul"]],
        "crlf_paths": {x["path"]: {"cr": x["cr"], "lf": x["lf"]} for x in diff_diag if x["cr"]},
        "file_inventory": diff_diag,
        "subject_changed_vs_old_v044": sorted(subject_changed_vs_old),
        "subject_changed_set_matches_manifest": subject_changed_vs_old == set(subject_paths),
        "tip_changed_vs_subject": sorted(tip_changed_vs_subject),
        "tip_changed_set_matches_evidence": tip_changed_vs_subject == set(evidence_paths),
        "post_subject_manifest_plus_evidence": sorted(tip_changed_vs_subject),
        "declared_post_subject_manifest_plus_evidence": sorted(set(evidence_paths) | {manifest_path}),
        "tip_changed_set_matches_manifest_plus_evidence": tip_changed_vs_subject == set(evidence_paths) | {manifest_path},
        "no_undeclared_post_subject_changes": tip_changed_vs_subject == set(evidence_paths) | {manifest_path},
        "old_v044_to_tip_authored_paths": sorted(old_v044_authored_paths),
        "authored_path_count": len(authored_diag),
        "authored_cr_paths": [x["path"] for x in authored_diag if x["cr"]],
        "authored_trailing_whitespace_paths": [x["path"] for x in authored_diag if x["trailing_whitespace_lines"]],
        "whitespace_exception_paths": exception_paths,
        "whitespace_exception_count": len(exception_rows),
        "whitespace_exceptions_unchanged_from_old_v044": all(x["unchanged_from_old_v044"] for x in exception_rows),
        "whitespace_exceptions_overlap_current_authored": sorted(set(exception_paths) & old_v044_authored_paths),
        "whitespace_exception_rows": exception_rows,
    }
    for label, path in [("manifest", repo / manifest_path), ("schema", repo / schema_path), ("crosswalk", repo / crosswalk_path),
                        ("vectors", repo / vectors_path), ("candidate_vector_results", repo / vector_results_path),
                        ("legacy_diff", repo / legacy_path), ("external_envelope", ENVELOPE)]:
        try:
            load_unique(path)
            out.setdefault("json_duplicate_key_check", {})[label] = True
        except Exception as exc:
            out.setdefault("json_duplicate_key_check", {})[label] = str(exc)

    # Run candidate standard-library tools on the exact isolated clone.
    vector_report.parent.mkdir(parents=True, exist_ok=True)
    commands = command_results(py, repo, vector_report)
    out["candidate_commands"] = commands
    bundle = json.loads((repo / schema_path).read_text(encoding="utf-8"))
    out["schema"] = schema_analysis(bundle)
    schema_bytes = (repo / schema_path).read_bytes()
    out["schema"].update({"path": schema_path, "bytes": len(schema_bytes), "sha256": sha(schema_bytes)})

    # Import only candidate's TEST_ONLY contract modules from the isolated clone.
    sys.path.insert(0, str(repo / "src"))
    from adbflow.r3_akey011 import canonical as qa_canonical, oracle as qa_oracle, oracle_closed_v045 as qa_closed, schema as qa_schema, validator as qa_validator
    from adbflow.r3_akey011.canonical import ValidationFailure
    out["schema"]["validator_record_types"] = sorted(qa_validator.SUPPORTED_RECORD_TYPES)
    out["schema"]["oracle_record_types"] = sorted(qa_oracle._ORACLE_DISPATCH)
    out["schema"]["three_way_type_sets_equal"] = (
        set(out["schema"]["record_types"]) == set(qa_validator.SUPPORTED_RECORD_TYPES) == set(qa_oracle._ORACLE_DISPATCH)
    )
    ast_imports = {}
    for name in ("canonical.py", "schema.py", "validator.py", "oracle.py", "oracle_closed_v045.py"):
        t = ast.parse((repo / "src/adbflow/r3_akey011" / name).read_text(encoding="utf-8"))
        mods = []
        for n in ast.walk(t):
            if isinstance(n, ast.Import):
                mods += [x.name for x in n.names]
            elif isinstance(n, ast.ImportFrom):
                mods.append(("." * n.level) + (n.module or ""))
        ast_imports[name] = sorted(set(mods))
    oracle_tree = ast.parse((repo / "src/adbflow/r3_akey011/oracle.py").read_text(encoding="utf-8"))
    v043_node = next(x for x in oracle_tree.body if isinstance(x, ast.FunctionDef) and x.name == "oracle_record_ok_v043")
    v043_source = ast.get_source_segment((repo / "src/adbflow/r3_akey011/oracle.py").read_text(encoding="utf-8"), v043_node) or ""
    gate_pos = v043_source.find("oracle_closed_gate_v045(record_type, record)")
    dispatch_pos = v043_source.find("_ORACLE_DISPATCH[record_type](record, context)")
    out["engine_independence"] = {"imports": ast_imports,
                                  "oracle_imports_validator": any("validator" in x for x in ast_imports["oracle.py"]),
                                  "oracle_imports_schema": any("schema" in x for x in ast_imports["oracle.py"]),
                                  "closed_gate_imports_validator": any("validator" in x for x in ast_imports["oracle_closed_v045.py"]),
                                  "closed_gate_imports_schema": any("schema" in x for x in ast_imports["oracle_closed_v045.py"]),
                                  "closed_gate_imports_oracle": any("oracle" in x for x in ast_imports["oracle_closed_v045.py"]),
                                  "validator_imports_oracle": any("oracle" in x for x in ast_imports["validator.py"]),
                                  "closed_gate_called_before_semantic_dispatch": 0 <= gate_pos < dispatch_pos}

    # Import the candidate vector fixture runner only after the command run was recorded.
    spec = importlib.util.spec_from_file_location("qa_v045_vector_runner", repo / "tools/r3_akey011/vector_runner_v045.py")
    vr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vr)

    vectors = load_unique(repo / vectors_path)
    vector_list = vectors["vectors"]
    rerun = load_unique(vector_report)
    by_id = {v["id"]: v for v in vector_list}
    result_by_id = {r["id"]: r for r in rerun["results"]}
    assertion_kinds_vectors = collections.Counter()
    assertion_kinds_results = collections.Counter()
    assertion_failures = []
    recompute_failures = []
    rule_symbol_errors = []
    module_map = {"canonical": qa_canonical, "validator": qa_validator, "oracle": qa_oracle}
    for row in rerun["results"]:
        v = by_id.get(row["id"])
        if not v:
            recompute_failures.append((row["id"], "missing vector"))
            continue
        for a in v.get("assertions", []):
            assertion_kinds_vectors[a["kind"]] += 1
        for a in row.get("assertions", []):
            assertion_kinds_results[a["kind"]] += 1
            if a.get("pass") is not True or a.get("expected") != a.get("actual"):
                assertion_failures.append({"id": row["id"], "assertion": a})
        exp_ok = v["expected"] == "ACCEPT"
        if v["fixture"].startswith("raw:"):
            recomputed = (row.get("primitive_ok") is exp_ok and
                          (row.get("primitive_failure_code") or "NO_ERROR") == v["expected_reason_or_error"] and
                          len(row.get("assertions", [])) == 1 and all(a.get("pass") is True for a in row["assertions"]))
        else:
            recomputed = (row.get("validator_ok") is exp_ok and row.get("oracle_ok") is exp_ok and
                          (row.get("validator_failure_code") or "NO_ERROR") == v["expected_reason_or_error"] and
                          len(row.get("assertions", [])) == len(v["assertions"]) and
                          all(a.get("pass") is True and a.get("expected") == a.get("actual") for a in row["assertions"]))
        if recomputed is not True or row.get("pass") is not True:
            recompute_failures.append((row["id"], recomputed, row.get("pass")))
        for symbol in row.get("rule_calls", []):
            if "." not in symbol:
                rule_symbol_errors.append([row["id"], symbol])
                continue
            mod, fn = symbol.split(".", 1)
            if mod not in module_map or not hasattr(module_map[mod], fn):
                rule_symbol_errors.append([row["id"], symbol])
    ids = [v["id"] for v in vector_list]
    expected_counts = collections.Counter(v["expected"] for v in vector_list)
    result_families = dict(sorted(collections.Counter(r["family"] for r in rerun["results"]).items()))
    type_cov = {}
    for kind in out["schema"]["record_types"]:
        rows = [r for r in rerun["results"] if r.get("record_type") == kind]
        acc = [r for r in rows if r.get("expected") == "ACCEPT" and r.get("pass") is True]
        rej = [r for r in rows if r.get("expected") == "REJECT" and r.get("pass") is True]
        def has_engines(rs):
            return any(any(s.startswith("validator.") for s in r["rule_calls"]) and any(s.startswith("oracle.") for s in r["rule_calls"]) for r in rs)
        type_cov[kind] = {"accept": len(acc), "reject": len(rej), "complete": bool(acc and rej and has_engines(acc) and has_engines(rej))}
    committed_vector_results = (repo / vector_results_path).read_bytes()
    out["vectors"] = {
        "vector_file_sha256": sha((repo / vectors_path).read_bytes()), "vector_ids": len(ids), "unique_ids": len(ids) == len(set(ids)),
        "result_ids_match_vectors": set(result_by_id) == set(by_id), "results": len(rerun["results"]),
        "expected_counts": dict(expected_counts), "reported_counts": {k: rerun.get(k) for k in ("total", "passed", "accept", "reject", "assertions", "rc")},
        "accept_reject_case_summary": {"primitive": sum(1 for v in vector_list if v["fixture"].startswith("raw:")), "record": sum(1 for v in vector_list if not v["fixture"].startswith("raw:"))},
        "assertion_kinds_declared": dict(assertion_kinds_vectors), "assertion_kinds_actual": dict(assertion_kinds_results),
        "all_declared_assertions_executed": assertion_kinds_vectors == assertion_kinds_results,
        "assertion_failures": assertion_failures, "recompute_failures": recompute_failures,
        "independent_recomputed_all_pass": not recompute_failures and not assertion_failures,
        "rule_symbol_errors": rule_symbol_errors, "family_counts": result_families, "self_test": rerun.get("self_test"),
        "record_type_matrix_coverage": type_cov, "all_25_types_complete": len(type_cov) == 25 and all(x["complete"] for x in type_cov.values()),
        "rerun_report_matches_committed_vector_results": rerun.get("assertions") == 1373 and vector_report.read_bytes() == committed_vector_results,
    }

    # Direct independent protocol probes: extra properties / forbidden aliases on the oracle.
    def reconstruct(v, *, apply_context=True):
        rec, kind, ctx = vr.fixture(v["fixture"])
        rec = __import__("copy").deepcopy(rec); ctx = __import__("copy").deepcopy(ctx)
        vr.apply_ops(rec, v["exact_mutation"], context=ctx, record=rec)
        if apply_context:
            vr.apply_ops(ctx, v.get("context_exact_mutation", []), context=ctx, record=rec)
        return rec, kind, ctx
    probe_rows = []
    for v in vector_list:
        if v["expected"] != "ACCEPT" or v["fixture"].startswith("raw:"):
            continue
        rec, kind, ctx = reconstruct(v)
        base_validator = True; base_error = None
        try:
            qa_validator.validate_record(rec, kind, context=ctx)
        except Exception as exc:
            base_validator = False; base_error = getattr(exc, "code", type(exc).__name__)
        base_oracle = qa_oracle.oracle_record_ok(kind, rec, ctx)
        probes = {}
        for extra in ("unexpected_extra_field", "authorization_evidence_byte_length", "automatic_recovery"):
            forged = __import__("copy").deepcopy(rec); forged[extra] = "FORGED"
            v_ok = True; v_err = None
            try:
                qa_validator.validate_record(forged, kind, context=ctx)
            except Exception as exc:
                v_ok = False; v_err = getattr(exc, "code", type(exc).__name__)
            o_ok = qa_oracle.oracle_record_ok(kind, forged, ctx)
            probes[extra] = {"validator_ok": v_ok, "validator_code": v_err, "oracle_ok": o_ok}
        probe_rows.append({"id": v["id"], "record_type": kind, "base_validator_ok": base_validator, "base_error": base_error, "base_oracle_ok": base_oracle, "mutations": probes})
    extra_oracle_accepted = []
    for extra in ("unexpected_extra_field", "authorization_evidence_byte_length", "automatic_recovery"):
        accepted = [r["id"] for r in probe_rows if r["mutations"][extra]["oracle_ok"]]
        val_accepted = [r["id"] for r in probe_rows if r["mutations"][extra]["validator_ok"]]
        extra_oracle_accepted.append({"extra_field": extra, "oracle_accepted": len(accepted), "validator_accepted": len(val_accepted), "oracle_accepted_ids": accepted,
                                      "oracle_accepted_types": sorted({r["record_type"] for r in probe_rows if r["mutations"][extra]["oracle_ok"]})})
    out["independent_oracle_schema_probe"] = {
        "accepted_record_vectors_probed": len(probe_rows), "all_base_validator_accept": all(r["base_validator_ok"] for r in probe_rows),
        "all_base_oracle_accept": all(r["base_oracle_ok"] for r in probe_rows), "mutations": extra_oracle_accepted, "details": probe_rows,
    }

    # QA-owned adversarial corpus built from one legal ACCEPT record for every type.
    qa_evaluator = QaSchemaEvaluator(bundle)
    candidate_schema_checker = qa_schema.SchemaChecker(bundle)
    accept_by_type: dict[str, tuple[dict[str, Any], str, dict[str, Any], str]] = {}
    for v in vector_list:
        if v.get("expected") != "ACCEPT" or v.get("fixture", "").startswith("raw:"):
            continue
        rec, kind, ctx = reconstruct(v)
        if kind not in accept_by_type:
            accept_by_type[kind] = (rec, kind, ctx, v["id"])
    schema_types = out["schema"]["record_types"]
    baseline_rows = []
    for kind in schema_types:
        rec, actual_kind, ctx, vid = accept_by_type[kind]
        validator_ok = True
        validator_code = None
        try:
            qa_validator.validate_record(copy.deepcopy(rec), actual_kind, context=copy.deepcopy(ctx))
        except ValidationFailure as exc:
            validator_ok = False; validator_code = exc.code
        except Exception as exc:
            validator_ok = False; validator_code = type(exc).__name__
        oracle_ok = qa_oracle.oracle_record_ok(actual_kind, copy.deepcopy(rec), copy.deepcopy(ctx))
        gate_ok = qa_oracle.oracle_closed_gate_v045(actual_kind, copy.deepcopy(rec))
        qa_errors = qa_evaluator.check(rec, actual_kind)
        cand_errors = candidate_schema_checker.check(rec, actual_kind)
        baseline_rows.append({"record_type": kind, "source_vector": vid, "qa_schema_ok": not qa_errors,
                              "candidate_schema_ok": not cand_errors, "validator_ok": validator_ok,
                              "validator_code": validator_code, "gate_ok": gate_ok, "oracle_ok": oracle_ok})

    category_totals: collections.Counter[str] = collections.Counter()
    per_type_counts = {kind: collections.Counter() for kind in schema_types}
    skipped_schema_acceptable: collections.Counter[str] = collections.Counter()
    false_counts = collections.Counter()
    false_examples: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    unexpected_validator_exceptions: collections.Counter[str] = collections.Counter()
    schema_checker_exceptions: collections.Counter[str] = collections.Counter()

    def note_false(kind: str, category: str, label: str, engine: str, rec: Any, detail: Any) -> None:
        false_counts[engine] += 1
        if len(false_examples[engine]) < 12:
            false_examples[engine].append({"record_type": kind, "category": category, "label": label,
                                           "detail": detail, "sample": json.dumps(rec, ensure_ascii=False, sort_keys=True)[:900]})

    def probe(kind: str, ctx: dict[str, Any], mutated: Any, category: str, label: str) -> None:
        qa_errors = qa_evaluator.check(mutated, kind)
        if not qa_errors:
            skipped_schema_acceptable[category] += 1
            return
        category_totals[category] += 1
        per_type_counts[kind][category] += 1
        try:
            cand_errors = candidate_schema_checker.check(mutated, kind)
        except Exception as exc:
            cand_errors = [type(exc).__name__]
            schema_checker_exceptions[type(exc).__name__] += 1
        if not cand_errors:
            note_false(kind, category, label, "candidate_schema", mutated, qa_errors[:3])
        gate_ok = qa_oracle.oracle_closed_gate_v045(kind, mutated)
        if gate_ok:
            note_false(kind, category, label, "closed_gate", mutated, qa_errors[:3])
        validator_ok = True
        try:
            qa_validator.validate_record(copy.deepcopy(mutated), kind, context=copy.deepcopy(ctx))
        except ValidationFailure:
            validator_ok = False
        except Exception as exc:
            validator_ok = False
            unexpected_validator_exceptions[type(exc).__name__] += 1
        if validator_ok:
            note_false(kind, category, label, "validator", mutated, qa_errors[:3])
        oracle_ok = qa_oracle.oracle_record_ok(kind, copy.deepcopy(mutated), copy.deepcopy(ctx))
        if oracle_ok:
            note_false(kind, category, label, "oracle", mutated, qa_errors[:3])

    for type_index, kind in enumerate(schema_types):
        base_rec, _, base_ctx, _vid = accept_by_type[kind]
        for root_bad in ([], "QA925_WRONG_ROOT_CONTAINER"):
            probe(kind, base_ctx, root_bad, "root_wrong_type", kind + ":root")
        for path in object_node_paths(base_rec):
            for forbidden in FORBIDDEN_PROBES:
                mutated = copy.deepcopy(base_rec)
                set_at(mutated, path + (forbidden,), {"qa925": "forbidden"})
                probe(kind, base_ctx, mutated, "deep_forbidden_or_unknown_single", f"{kind}:{path}:{forbidden}")
        combined = copy.deepcopy(base_rec)
        for path in object_node_paths(combined):
            node = get_at(combined, path)
            for forbidden in FORBIDDEN_PROBES:
                node[forbidden] = {"qa925": "combined-forbidden"}
        probe(kind, base_ctx, combined, "deep_forbidden_or_unknown_combined", kind + ":all-nodes")
        for node_path in object_node_paths(base_rec):
            for key in list(get_at(base_rec, node_path)):
                mutated = copy.deepcopy(base_rec)
                delete_at(mutated, node_path + (key,))
                probe(kind, base_ctx, mutated, "missing_required_or_deleted_key", f"{kind}:{node_path}:{key}")
        for path in all_node_paths(base_rec):
            if not path:
                continue
            current = get_at(base_rec, path)
            if isinstance(current, dict):
                replacement = "QA925_WRONG_OBJECT_TYPE"
            elif isinstance(current, list):
                replacement = "QA925_WRONG_ARRAY_TYPE"
            elif type(current) is bool:
                replacement = not current
            elif type(current) is int:
                replacement = "QA925_WRONG_INTEGER_TYPE"
            elif type(current) is float:
                replacement = "QA925_WRONG_NUMBER_TYPE"
            elif type(current) is str:
                replacement = 925925
            elif current is None:
                replacement = {"qa925": "wrong-null-type"}
            else:
                continue
            mutated = copy.deepcopy(base_rec)
            set_at(mutated, path, replacement)
            probe(kind, base_ctx, mutated, "deep_wrong_type", f"{kind}:{path}")
        for path in all_node_paths(base_rec):
            if not path or path[-1] == "record_type":
                continue
            current = get_at(base_rec, path)
            replacements: list[Any]
            if type(current) is str:
                replacements = ["QA925_INVALID_ENUM_OR_PATTERN_VALUE", ""]
            elif type(current) is int:
                replacements = [-999999999, 999999999]
            elif type(current) is bool:
                replacements = [not current]
            else:
                continue
            for replacement in replacements:
                mutated = copy.deepcopy(base_rec)
                set_at(mutated, path, replacement)
                probe(kind, base_ctx, mutated, "value_domain_enum_pattern_const_or_branch", f"{kind}:{path}")
        if isinstance(base_rec, dict) and "record_type" in base_rec:
            mutated = copy.deepcopy(base_rec)
            mutated["record_type"] = schema_types[(type_index + 1) % len(schema_types)]
            probe(kind, base_ctx, mutated, "wrong_record_type_branch", kind + ":record_type")

    static_shape = {"$defs": bundle["$defs"], "oneOf": bundle["oneOf"]}
    out["closed_gate_static"] = {
        "module_path": "src/adbflow/r3_akey011/oracle_closed_v045.py",
        "module_sha256": sha((repo / "src/adbflow/r3_akey011/oracle_closed_v045.py").read_bytes()),
        "independent_static_shapes_equal_current_schema_core": qa_closed.SHAPES == static_shape,
        "forbidden_keys": sorted(qa_closed.FORBIDDEN_R3_KEYS),
        "forbidden_keys_exact_expected_six": qa_closed.FORBIDDEN_R3_KEYS == frozenset(FORBIDDEN_PROBES[1:]),
        "closed_gate_imports_validator_or_schema": any(
            any(token in mod for token in ("validator", "schema")) for mod in ast_imports["oracle_closed_v045.py"]),
        "gate_call_precedes_semantic_dispatch": out["engine_independence"]["closed_gate_called_before_semantic_dispatch"],
    }
    out["independent_closed_gate_adversarial"] = {
        "scope": "QA_OWNED_MUTATIONS_FROM_25_LEGAL_ACCEPT_RECORDS_COMPARED_ACROSS_QA_SCHEMA_CANDIDATE_SCHEMA_GATE_VALIDATOR_ORACLE",
        "legal_record_types": len(accept_by_type), "all_25_legal_baselines": len(accept_by_type) == 25,
        "baselines": baseline_rows, "all_baselines_accepted_by_all_engines": all(
            r["qa_schema_ok"] and r["candidate_schema_ok"] and r["validator_ok"] and r["gate_ok"] and r["oracle_ok"] for r in baseline_rows),
        "schema_invalid_cases_executed": sum(category_totals.values()),
        "cases_by_category": dict(sorted(category_totals.items())),
        "cases_by_record_type": {k: dict(sorted(v.items())) for k, v in per_type_counts.items()},
        "skipped_because_qa_schema_accepted_mutation": dict(sorted(skipped_schema_acceptable.items())),
        "false_accept_counts": dict(false_counts), "false_accept_examples": dict(false_examples),
        "unexpected_validator_exception_types": dict(unexpected_validator_exceptions),
        "schema_checker_exception_types": dict(schema_checker_exceptions),
        "false_accept_total": sum(false_counts.values()),
        "all_schema_invalid_mutations_fail_closed_in_all_engines": sum(false_counts.values()) == 0,
    }

    # Nine noncanonical audit raw negatives, decoded independently from vectors and reconstructed directly.
    nc_rows = []
    for rid in NONCANON_IDS:
        v = by_id[rid]
        raw_ops = []
        for op in v.get("context_exact_mutation", []):
            if op.get("op") == "set" and len(op.get("path", [])) >= 2 and op["path"][-2] in {"audit_raw_by_ref", "custody_audit_raw_by_ref"} and "value_b64" in op:
                raw_ops.append(op)
        if len(raw_ops) != 1:
            nc_rows.append({"id": rid, "ok": False, "error": "raw_op_count=" + str(len(raw_ops))}); continue
        raw = base64.b64decode(raw_ops[0]["value_b64"], validate=True)
        parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_no_const)
        canon = canonical(parsed)
        row = result_by_id[rid]
        rec, kind, ctx = reconstruct(v)
        v_ok = True; v_code = None
        try:
            qa_validator.validate_record(rec, kind, context=ctx)
        except Exception as exc:
            v_ok = False; v_code = getattr(exc, "code", type(exc).__name__)
        o_ok = qa_oracle.oracle_record_ok(kind, rec, ctx)
        base_v_ok = True; base_o_ok = True
        try:
            brec, bkind, bctx = vr.fixture(v["fixture"])
            qa_validator.validate_record(__import__("copy").deepcopy(brec), bkind, context=__import__("copy").deepcopy(bctx))
        except Exception:
            base_v_ok = False
        try:
            brec, bkind, bctx = vr.fixture(v["fixture"])
            base_o_ok = qa_oracle.oracle_record_ok(bkind, __import__("copy").deepcopy(brec), __import__("copy").deepcopy(bctx))
        except Exception:
            base_o_ok = False
        calls = set(row.get("rule_calls", []))
        n_row = {
            "id": rid, "record_type": row.get("record_type"), "raw_bytes": len(raw), "raw_sha256": sha(raw),
            "raw_is_strict_json": isinstance(parsed, dict), "raw_equals_canonical": raw == canon,
            "raw_is_pretty_indented": raw == (json.dumps(parsed, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"),
            "raw_has_crlf": b"\r\n" in raw, "validator_ok": v_ok, "validator_code": v_code, "oracle_ok": o_ok,
            "base_canonical_validator_ok": base_v_ok, "base_canonical_oracle_ok": base_o_ok,
            "has_validator_parse_helper": "validator.parse_canonical_audit_raw" in calls,
            "has_oracle_parse_helper": "oracle.parse_canonical_audit_raw" in calls,
            "has_validator_previous_raw": "validator.previous_raw_canonical" in calls,
            "has_oracle_previous_raw": "oracle.previous_raw_canonical" in calls,
            "expected_exact_code": v["expected_reason_or_error"],
            "ok": (isinstance(parsed, dict) and raw != canon and raw.endswith(b"\n") and not b"\r\n" in raw and v_ok is False and v_code == "AUDIT_RAW_NOT_CANONICAL_V1" and o_ok is False and base_v_ok and base_o_ok and
                   {"validator.parse_canonical_audit_raw", "oracle.parse_canonical_audit_raw", "validator.previous_raw_canonical", "oracle.previous_raw_canonical"}.issubset(calls)),
        }
        nc_rows.append(n_row)
    out["noncanonical_audit_raw_negatives"] = {"count": len(nc_rows), "all_ok": len(nc_rows) == 9 and all(r.get("ok") for r in nc_rows), "rows": nc_rows}

    # Crosswalk and legacy traceability.
    matrix = load_unique(repo / "docs/phase1/r3-akey011/inputs/v04-matrix.json")
    crosswalk = load_unique(repo / crosswalk_path)
    matrix_res_ids = [x["id"] for x in matrix["resolutions"]]
    cw_res = crosswalk["resolutions"]
    gap_rows = crosswalk["v03_gap_crosswalk"]
    cw_ids = [x["id"] for x in cw_res]
    rows = cw_res + gap_rows
    supplemental = crosswalk.get("supplemental_families", [])
    refs = [rid for row in rows for rid in row.get("vector_refs", [])]
    supplemental_refs = [rid for row in supplemental for rid in row.get("vector_refs", [])]
    all_refs = refs + supplemental_refs
    syms = [s for row in rows + supplemental for s in row.get("rule_symbols", [])]
    missing_refs = sorted(set(all_refs) - set(result_by_id))
    extra_refs = sorted(set(result_by_id) - set(all_refs))
    missing_symbol_calls = []
    family_mismatch_rows = []
    rows_without_accept = []
    rows_without_reject = []
    invalid_symbols = []
    for row in rows + supplemental:
        allowed = set()
        expected_families = set()
        for rid in row.get("vector_refs", []):
            r = result_by_id.get(rid, {})
            allowed.update(r.get("rule_calls", [])); expected_families.add(r.get("family"))
        declared_families = set(row.get("vector_families", [])) or ({row["family"]} if "family" in row else set())
        if expected_families != declared_families:
            family_mismatch_rows.append(row.get("id", row.get("family")))
        row_exp = {by_id[rid]["expected"] for rid in row.get("vector_refs", []) if rid in by_id}
        if "id" in row:
            if "ACCEPT" not in row_exp: rows_without_accept.append(row["id"])
            if "REJECT" not in row_exp: rows_without_reject.append(row["id"])
        for sym in row.get("rule_symbols", []):
            if sym not in allowed:
                missing_symbol_calls.append([row.get("id", row.get("family")), sym])
            mod, fn = sym.split(".", 1) if "." in sym else ("", "")
            if mod not in module_map or not hasattr(module_map[mod], fn):
                invalid_symbols.append([row.get("id", row.get("family")), sym])

    def resolve_pointer(pointer: str) -> tuple[bool, Any]:
        if not isinstance(pointer, str) or not pointer.startswith("#/"):
            return False, None
        cur: Any = bundle
        for raw in pointer[2:].split("/"):
            key = raw.replace("~1", "/").replace("~0", "~")
            if not isinstance(cur, dict) or key not in cur:
                return False, None
            cur = cur[key]
        return True, cur

    schema_pointer_occurrences = [p for row in rows for p in row.get("schema_pointers", [])]
    schema_path_occurrences = [p for row in rows for p in row.get("schema_paths", [])]
    pointer_resolution = [(row.get("id"), p, *resolve_pointer(p)) for row in rows for p in row.get("schema_pointers", [])]
    dead_pointer_rows = [{"id": i, "pointer": p} for i, p, ok, _ in pointer_resolution if not ok]
    pointer_targets = [target for _, _, ok, target in pointer_resolution if ok]
    rows_missing_pointer = [row.get("id") for row in rows if not row.get("schema_pointers") or not row.get("schema_paths")]
    rows_path_pointer_mismatch = [row.get("id") for row in rows if row.get("schema_paths") != row.get("schema_pointers")]

    actual_schema = {"bytes": (repo / schema_path).stat().st_size, "path": schema_path, "sha256": sha((repo / schema_path).read_bytes())}
    actual_matrix = {"bytes": (repo / "docs/phase1/r3-akey011/inputs/v04-matrix.json").stat().st_size,
                     "path": "docs/phase1/r3-akey011/inputs/v04-matrix.json",
                     "sha256": sha((repo / "docs/phase1/r3-akey011/inputs/v04-matrix.json").read_bytes())}
    actual_legacy = {"bytes": (repo / legacy_path).stat().st_size, "path": legacy_path, "sha256": sha((repo / legacy_path).read_bytes())}
    input_binding_checks = []
    for binding_name, row in sorted(crosswalk.get("input_bindings", {}).items()):
        actual = {"bytes": (repo / row["path"]).stat().st_size, "sha256": sha((repo / row["path"]).read_bytes())}
        input_binding_checks.append({"binding": binding_name, "path": row["path"], "ok": actual["bytes"] == row["bytes"] and actual["sha256"] == row["sha256"]})
    stale_active_paths = []
    for binding in (crosswalk.get("technical_input"), crosswalk.get("schema_binding"), crosswalk.get("legacy_diff_binding"), crosswalk.get("owner_input_binding")):
        if isinstance(binding, dict) and any(token in binding.get("path", "") for token in ("v0.4.1.json", "v0.4.2", "v0.4.3", "v0.4.4")):
            stale_active_paths.append(binding.get("path"))
    summary = crosswalk["summary"]
    out["crosswalk"] = {
        "path": crosswalk_path, "bytes": (repo / crosswalk_path).stat().st_size, "sha256": sha((repo / crosswalk_path).read_bytes()),
        "status": crosswalk.get("status"), "record_type": crosswalk.get("record_type"), "technical_input": crosswalk.get("technical_input"),
        "schema_binding": crosswalk.get("schema_binding"), "actual_schema": actual_schema,
        "schema_binding_matches_actual": crosswalk.get("schema_binding") == actual_schema,
        "technical_input_matches_actual": crosswalk.get("technical_input") == actual_matrix,
        "legacy_diff_binding": crosswalk.get("legacy_diff_binding"), "actual_legacy_diff": actual_legacy,
        "legacy_diff_binding_matches_actual": crosswalk.get("legacy_diff_binding") == actual_legacy,
        "input_binding_checks": input_binding_checks, "all_input_bindings_match": all(x["ok"] for x in input_binding_checks),
        "stale_active_legacy_paths": stale_active_paths,
        "matrix_resolution_ids": len(matrix_res_ids), "crosswalk_resolution_ids": len(cw_ids), "resolution_ids_match_matrix": set(matrix_res_ids) == set(cw_ids),
        "matrix_unique_ids": len(matrix_res_ids) == len(set(matrix_res_ids)), "crosswalk_unique_ids": len(cw_ids) == len(set(cw_ids)),
        "gap_ids": [x["id"] for x in gap_rows], "gap_ids_match_matrix": [x["id"] for x in gap_rows] == [x["id"] for x in matrix["gap_closures"]],
        "gap_ids_unique": len({x["id"] for x in gap_rows}) == 8,
        "obligation_ids": [x["id"] for x in crosswalk["gap09_obligations"]], "obligation_ids_match_matrix": [x["id"] for x in crosswalk["gap09_obligations"]] == matrix["machine_delivery_obligation_ids"],
        "obligation_ids_unique": len({x["id"] for x in crosswalk["gap09_obligations"]}) == 5,
        "vector_ref_count": len(all_refs), "row_vector_ref_count": len(refs), "supplemental_vector_ref_count": len(supplemental_refs),
        "vector_refs_unique": len(set(all_refs)), "vector_refs_missing": missing_refs, "vectors_not_referenced": extra_refs,
        "all_362_vectors_classified": set(all_refs) == set(result_by_id) and len(result_by_id) == 362,
        "silent_unreferenced_vector_ids": extra_refs,
        "rule_symbol_count": len(syms), "rule_symbols_unique": len(set(syms)), "rule_symbols_missing_from_trace": missing_symbol_calls,
        "invalid_symbols": invalid_symbols, "vector_family_mismatches": family_mismatch_rows,
        "rows_without_accept": rows_without_accept, "rows_without_reject": rows_without_reject,
        "rows_total": len(rows), "resolution_rows": len(cw_res), "gap_rows": len(gap_rows),
        "rows_missing_schema_pointer": rows_missing_pointer, "rows_schema_paths_pointer_mismatch": rows_path_pointer_mismatch,
        "schema_pointer_occurrences": len(schema_pointer_occurrences), "schema_pointer_unique": len(set(schema_pointer_occurrences)),
        "schema_path_occurrences": len(schema_path_occurrences), "dead_schema_pointer_rows": dead_pointer_rows,
        "all_208_pointers_resolve": len(dead_pointer_rows) == 0 and len(schema_pointer_occurrences) == 208,
        "resolved_pointer_targets": len(pointer_targets),
        "supplemental_family_count": len(supplemental), "supplemental_families": [x.get("family") for x in supplemental],
        "candidate_summary": summary,
        "summary_matches": (len(cw_res) == summary.get("ids") == 45 and
                            len(gap_rows) == summary.get("v03_gap_groups") == 8 and
                            len(crosswalk["gap09_obligations"]) == summary.get("gap09_machine_obligations") == 5 and
                            len(by_id) == summary.get("vectors") == 362 and
                            len(schema_pointer_occurrences) == summary.get("schema_pointers")),
    }
    out["crosswalk"]["candidate_summary_resolution_count_ok"] = summary.get("ids") == 45
    out["crosswalk"]["candidate_summary_gap_count_ok"] = summary.get("v03_gap_groups") == 8
    out["crosswalk"]["candidate_summary_obligation_count_ok"] = summary.get("gap09_machine_obligations") == 5

    frozen_contract_raw = git_show(repo, BASE, "src/adbflow/contract_v2.json")
    frozen_contract = json.loads(frozen_contract_raw.decode("utf-8"))
    legacy = load_unique(repo / legacy_path)
    frozen_evidence = frozen_contract["migration_backup_evidence_schema"]["required"]
    frozen_phases = frozen_contract["legacy_migration_journal_schema"]["properties"]["phase"]["enum"]
    frozen_rollback = frozen_contract["legacy_migration_journal_schema"]["properties"]["rollback_step"]["enum"]
    frozen_roles = frozen_contract["recoverable_migration_transition_policy"]["rollback"]["role_set"]
    frozen_raw_roles = frozen_contract["raw_output_pin_schema"]["properties"]["output_role"]["enum"]
    new_migration = bundle["$defs"]["migration_backup_evidence"]
    new_required = new_migration["required"]
    old_set, new_set = set(frozen_evidence), set(new_required)
    added = sorted(new_set - old_set)
    legacy_added = set(legacy["migration_backup_evidence"]["r3_added_required_fields"])
    split_fields = {"authorization_evidence_record_byte_length", "authorization_evidence_record_sha256"}
    exact_fields = legacy["migration_backup_evidence"]["exact_fields"]
    exact_names = [x["frozen_6dea_field"] for x in exact_fields]
    exact_positions = [x["position"] for x in exact_fields]
    out["legacy_6dea"] = {
        "path": legacy_path, "bytes": (repo / legacy_path).stat().st_size, "sha256": sha((repo / legacy_path).read_bytes()),
        "frozen_contract_bytes": len(frozen_contract_raw), "frozen_contract_sha256": sha(frozen_contract_raw),
        "counts": {"evidence_fields": len(frozen_evidence), "phases": len(frozen_phases), "rollback_steps": len(frozen_rollback), "six_roles": len(frozen_roles), "raw_roles": len(frozen_raw_roles)},
        "frozen_count_match": (len(frozen_evidence), len(frozen_phases), len(frozen_rollback), len(frozen_roles), len(frozen_raw_roles)) == (32, 13, 11, 6, 24),
        "phases_match": legacy["migration_journal"]["phases_in_order"] == frozen_phases,
        "rollback_steps_match": legacy["migration_journal"]["rollback_steps_in_order"] == frozen_rollback,
        "six_roles_match": legacy["migration_journal"]["six_closed_roles"] == frozen_roles,
        "raw_roles_match": legacy["migration_journal"]["raw_output_roles_in_order"] == frozen_raw_roles,
        "exact_32_fields_match": len(exact_fields) == 32 and exact_names == frozen_evidence and exact_positions == list(range(1, 33)),
        "new_required_count": len(new_required), "same_name_count_from_frozen": len(old_set & new_set),
        "old_only": sorted(old_set - new_set), "new_added": added, "legacy_added_fields_exclude_split": sorted(set(added) - legacy_added),
        "split_fields_both_present": split_fields.issubset(new_set) and (set(added) - legacy_added) == split_fields,
        "old_auth_alias_absent_in_new": "authorization_evidence_sha256" not in new_set and "authorization_evidence_byte_length" not in new_set,
        "semantics": legacy["migration_journal"]["semantics"],
        "frozen_historical_rule": legacy["migration_backup_evidence"]["crosswalk"]["historical_rule"],
        "legacy_candidate_id": legacy.get("candidate_id"),
        "legacy_candidate_id_is_v045": legacy.get("candidate_id") == CANDIDATE_ID,
        "manifest_legacy_diff_matches_actual": manifest.get("legacy_diff_artifact") == actual_legacy,
        "manifest_machine_crosswalk_matches_actual": (
            manifest.get("machine_crosswalk", {}).get("path") == crosswalk_path and
            manifest.get("machine_crosswalk", {}).get("schema_pointers") == 208 and
            manifest.get("machine_crosswalk", {}).get("schema_binding") == actual_schema and
            manifest.get("machine_crosswalk", {}).get("ids") == 45 and
            manifest.get("machine_crosswalk", {}).get("v03_gap_groups") == 8 and
            manifest.get("machine_crosswalk", {}).get("gap09_machine_obligations") == 5),
    }
    # C05 / owner recovery policy positions in current schema.
    forbidden_hits, policy_positions = [], []
    for name, d in bundle["$defs"].items():
        if not isinstance(d, dict) or d.get("type") != "object":
            continue
        props = d.get("properties", {})
        for key in C05:
            if key in props:
                forbidden_hits.append([name, key])
        if "owner_recovery_policy" in props:
            policy_positions.append({"record_type": name, "const": props["owner_recovery_policy"].get("const"), "required": "owner_recovery_policy" in d.get("required", [])})
    out["policy_checks"] = {"c05_forbidden_keys_in_schema": forbidden_hits, "owner_recovery_policy_positions": policy_positions}

    # Explicit independent findings and QA verdict.
    findings = []
    oracle_fail_open = [m for m in extra_oracle_accepted if m["oracle_accepted"]]
    adversarial = out["independent_closed_gate_adversarial"]
    closed_static = out["closed_gate_static"]
    if oracle_fail_open or adversarial["false_accept_total"] or not adversarial["all_25_legal_baselines"] or not adversarial["all_baselines_accepted_by_all_engines"] or not closed_static["independent_static_shapes_equal_current_schema_core"] or closed_static["closed_gate_imports_validator_or_schema"] or not closed_static["gate_call_precedes_semantic_dispatch"]:
        findings.append({
            "id": "QA-V045-HOLD-01_CLOSED_GATE_OR_ORACLE_ADVERSARIAL_FAILURE",
            "severity": "HIGH",
            "finding": "The QA-owned closed-schema/forbidden-key adversarial corpus found a false accept, baseline failure, or independence/static-shape failure.",
            "observations": {"shipped_accept_probe_false_accepts": oracle_fail_open,
                              "qa_corpus_false_accepts": adversarial["false_accept_counts"],
                              "qa_corpus_false_accept_examples": adversarial["false_accept_examples"],
                              "closed_gate_static": closed_static},
        })
    cw = out["crosswalk"]
    crosswalk_failures = {
        "dead_schema_pointer_rows": cw["dead_schema_pointer_rows"],
        "rows_missing_schema_pointer": cw["rows_missing_schema_pointer"],
        "rows_schema_paths_pointer_mismatch": cw["rows_schema_paths_pointer_mismatch"],
        "vector_refs_missing": cw["vector_refs_missing"],
        "silent_unreferenced_vector_ids": cw["silent_unreferenced_vector_ids"],
        "vector_family_mismatches": cw["vector_family_mismatches"],
        "rows_without_accept": cw["rows_without_accept"],
        "rows_without_reject": cw["rows_without_reject"],
        "rule_symbols_missing_from_trace": cw["rule_symbols_missing_from_trace"],
        "invalid_symbols": cw["invalid_symbols"],
        "stale_active_legacy_paths": cw["stale_active_legacy_paths"],
    }
    crosswalk_bad = (not cw["all_208_pointers_resolve"] or any(crosswalk_failures.values()) or
                     not cw["all_362_vectors_classified"] or not cw["summary_matches"] or
                     not cw["schema_binding_matches_actual"] or not cw["technical_input_matches_actual"] or
                     not cw["legacy_diff_binding_matches_actual"] or not cw["all_input_bindings_match"] or
                     not cw["resolution_ids_match_matrix"] or not cw["gap_ids_match_matrix"] or
                     not cw["obligation_ids_match_matrix"] or not cw["matrix_unique_ids"] or
                     not cw["crosswalk_unique_ids"] or not cw["gap_ids_unique"] or not cw["obligation_ids_unique"])
    if crosswalk_bad:
        findings.append({
            "id": "QA-V045-HOLD-02_CROSSWALK_OR_TECHNICAL_INPUT_TRACEABILITY",
            "severity": "MEDIUM",
            "finding": "The QA resolver found a missing/dead schema pointer, incomplete vector classification, invalid reference, stale binding, or summary mismatch.",
            "observations": crosswalk_failures,
            "keyword_checks": {k: cw[k] for k in ("all_208_pointers_resolve", "all_362_vectors_classified", "summary_matches", "schema_binding_matches_actual", "technical_input_matches_actual", "legacy_diff_binding_matches_actual", "all_input_bindings_match")},
        })
    art = out["artifacts"]
    hygiene_bad = (out["git"]["diff"]["diff_check"]["rc"] != 0 or
                   bool(art["utf8_bom_nul_or_worktree_errors"]) or bool(art["authored_cr_paths"]) or
                   bool(art["authored_trailing_whitespace_paths"]) or
                   not art["whitespace_exceptions_unchanged_from_old_v044"] or
                   bool(art["whitespace_exceptions_overlap_current_authored"]) or
                   not all(x["ok"] for x in art["original_v04_inputs"].values()))
    if hygiene_bad:
        findings.append({
            "id": "QA-V045-HOLD-03_DIFF_CHECK_OR_BYTE_HYGIENE",
            "severity": "MEDIUM",
            "finding": "git diff --check is nonzero, an authored v0.4.5 path violates LF/trailing-whitespace hygiene, or a pinned historical exception drifted.",
            "observation": out["git"]["diff"]["diff_check"],
        })
    accounting_bad = (not art["manifest"]["subject_checks_ok"] or not art["manifest"]["evidence_checks_ok"] or
                      not art["all_117_blob_worktree_equal"] or not art["subject_changed_set_matches_manifest"] or
                      not art["tip_changed_set_matches_manifest_plus_evidence"] or not art["no_undeclared_post_subject_changes"] or
                      not all(x["ok"] for x in art["envelope_tracked_inputs"]) or
                      art["manifest"]["subject_files_count"] != 29 or art["manifest"]["evidence_files_count"] != 2 or
                      bool(art["manifest"]["subject_evidence_overlap"]) or
                      art["authored_path_count"] != 32 or art["whitespace_exception_count"] != 21)
    if accounting_bad:
        findings.append({
            "id": "QA-V045-BLOCK-04_ARTIFACT_OR_EVIDENCE_ACCOUNTING",
            "severity": "HIGH",
            "finding": "Candidate artifacts, machine-subject pins, evidence-tip pins, envelope inputs, or post-subject scope do not reconcile exactly.",
        })
    g = out["git"]
    git_bad = (g["branch"] != BRANCH or g["head"] != TIP or bool(g["status_porcelain"]) or
               g["tip_tree"] != TIP_TREE or g["tip_parents"] != [SUBJECT] or
               g["subject_tree"] != SUBJECT_TREE or g["subject_parent"] != [SUBJECT_PARENT] or
               not g["base_is_ancestor"] or not g["subject_is_ancestor"] or
               not g["subject_is_direct_parent"] or not g["old_v044_commit_preserved"] or
               not g["old_v044_tree_preserved"] or not g["old_v044_is_ancestor"] or
               bool(g["tags_pointing_at_tip"]) or bool(g["tags_on_post_base_commits"]) or
               g["tag_commit"] != BASE or g["tag_object"] != TAG_OBJECT or
               bool(g["diff"]["outside_allowed_scope"]) or g["diff"]["file_count"] != 117 or
               not out["protected_6dea"]["all_equal"])
    if git_bad:
        findings.append({
            "id": "QA-V045-BLOCK-05_GIT_IDENTITY_SCOPE_OR_TAG",
            "severity": "HIGH",
            "finding": "The exact candidate commit/tree/lineage/tag/scope/protected-blob invariants do not match the review inputs.",
        })
    schema = out["schema"]
    vectors = out["vectors"]
    pages_ok = (schema["dialect"] == "https://json-schema.org/draft/2020-12/schema" and
                schema["definitions"] == 57 and schema["record_type_count"] == 25 and schema["record_types_unique"] and
                schema["three_way_type_sets_equal"] and schema["all_typed_objects_closed"] and
                not schema["unclosed_typed_objects"] and not schema["required_keys_missing_properties"] and
                not schema["unknown_schema_keywords"] and not schema["unresolved_refs"] and
                not schema["unconstrained_string_properties"] and
                vectors["unique_ids"] and vectors["result_ids_match_vectors"] and
                vectors["reported_counts"] == {"total": 362, "passed": 362, "accept": 50, "reject": 312, "assertions": 1373, "rc": 0} and
                vectors["all_declared_assertions_executed"] and vectors["independent_recomputed_all_pass"] and
                not vectors["assertion_failures"] and not vectors["recompute_failures"] and
                not vectors["rule_symbol_errors"] and vectors["all_25_types_complete"] and
                vectors["rerun_report_matches_committed_vector_results"] and
                out["candidate_commands"]["unittest"]["rc"] == 0 and out["candidate_commands"]["unittest"]["methods"] == 125 and
                out["candidate_commands"]["matrix_check"]["rc"] == 0 and
                out["candidate_commands"]["schema_check"]["rc"] == 0 and
                out["candidate_commands"]["vector_runner"]["rc"] == 0 and
                out["candidate_commands"]["coverage"]["rc"] == 0 and
                out["candidate_commands"]["closed_gate"]["rc"] == 0)
    if not pages_ok:
        findings.append({
            "id": "QA-V045-BLOCK-06_SCHEMA_VECTOR_OR_TEST_REGRESSION",
            "severity": "HIGH",
            "finding": "Schema closure/type inventory, vector recomputation, matrix coverage, or the independently executed TEST_ONLY suites failed.",
        })
    nc = out["noncanonical_audit_raw_negatives"]
    if not nc["all_ok"] or out["candidate_commands"]["noncanonical_cli"]["rc"] != 0:
        findings.append({
            "id": "QA-V045-BLOCK-07_NONCANONICAL_AUDIT_RAW_REGRESSION",
            "severity": "HIGH",
            "finding": "One or more of the nine audit raw negatives was not rejected with exact AUDIT_RAW_NOT_CANONICAL_V1 / CLI rc 30 semantics.",
            "observations": nc,
        })
    leg = out["legacy_6dea"]
    legacy_ok = (leg["frozen_count_match"] and leg["phases_match"] and leg["rollback_steps_match"] and
                 leg["six_roles_match"] and leg["raw_roles_match"] and leg["exact_32_fields_match"] and
                 leg["split_fields_both_present"] and leg["old_auth_alias_absent_in_new"] and
                 leg["legacy_candidate_id_is_v045"] and leg["manifest_legacy_diff_matches_actual"] and
                 leg["manifest_machine_crosswalk_matches_actual"] and out["candidate_commands"]["legacy_regression"]["rc"] == 0 and
                 not out["policy_checks"]["c05_forbidden_keys_in_schema"])
    if not legacy_ok:
        findings.append({
            "id": "QA-V045-BLOCK-08_LEGACY_OR_C05_POLICY_REGRESSION",
            "severity": "HIGH",
            "finding": "Frozen 6dea migration/legacy constraints, owner-recovery policy placement, or C-05 forbidden-key absence regressed.",
        })
    out["findings"] = findings
    out["verdict"] = "HOLD" if any(x["severity"] in {"HIGH", "MEDIUM"} for x in findings) else "ACCEPT_FOR_NEXT_GOVERNANCE_REVIEW"
    out["required_verdict_for_accept"] = "ACCEPT_FOR_NEXT_GOVERNANCE_REVIEW"
    out["authority"] = {"qa_signoff": "PENDING_NOT_SIGNED", "frozen": False, "new_tag_created": False, "runtime_authorized": False,
                        "candidate_status": manifest.get("status"), "normative": False,
                        "candidate_manifest_authority": manifest.get("authority"),
                        "execution_envelope_authority": envelope.get("authority")}
    out["not_run"] = ["real ECDSA/CNG/TPM/provider custody", "RSA-OAEP/AES-GCM", "Windows ACL/reparse/ADS",
                      "durability/fsync and physical volume independence", "Owner offline ceremonies or production enroll",
                      "runtime/A74/B/C/fault/seam", "device/product/release/H0/G1/G2/certification/API37", "formal QA signoff"]
    out["counts_boundary"] = {"A74": {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0, "executed": 0, "status": "NOT_RUN_UNVERIFIED"},
                              "B14": {"status": "DEFERRED_BY_OWNER/NOT_RUN", "seams": False},
                              "C5": {"status": "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED"}, "untested_non_a": 19,
                              "total_93": {"PASS": 0, "NOT_RUN": 88, "BLOCKED": 5}, "formal_independent_qa_signoff": "PENDING_NOT_SIGNED",
                              "r3_v04_frozen": False, "r3_v04_normative": False, "r3_v045_candidate_unfrozen": True,
                              "r3_v045_candidate_nonnormative": True, "gap09_obligation_delivered_claim": False,
                              "owner_item256": "OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION"}
    out["runtime_executed"] = False
    out["adapter_written"] = False
    out["candidate_modified"] = False
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--vector-report", required=True)
    ap.add_argument("--python", default=sys.executable)
    args = ap.parse_args()
    result = audit(Path(args.repo), args.python, Path(args.vector_report).resolve())
    text = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    Path(args.output).write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": result["verdict"], "findings": [x["id"] for x in result["findings"]],
                      "vectors": result["vectors"]["reported_counts"], "unittest_rc": result["candidate_commands"]["unittest"]["rc"],
                      "schema_types": result["schema"]["record_type_count"],
                      "schema_pointer_occurrences": result["crosswalk"]["schema_pointer_occurrences"],
                      "qa_adversarial_cases": result["independent_closed_gate_adversarial"]["schema_invalid_cases_executed"],
                      "qa_adversarial_false_accepts": result["independent_closed_gate_adversarial"]["false_accept_total"]}, ensure_ascii=False, sort_keys=True))

if __name__ == "__main__":
    main()
