"""QA-only validator and independent preflight for future exact runtime candidate delivery.

This module never imports or invokes candidate runtime code. It validates the
candidate's QA-facing delivery manifest, and a separate QA preflight function
independently reconstructs Git identity, frozen blobs, diff bytes and archives.
Passing preflight does not execute A74 and is not an independent QA signoff.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tarfile
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from . import oracle

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parents[1]
DELIVERY_SCHEMA_PATH = PACKAGE_ROOT / "runtime_candidate_delivery.schema.json"
DELIVERY_TEMPLATE_PATH = PACKAGE_ROOT / "runtime_candidate_delivery.template.json"
PREFLIGHT_SCHEMA_PATH = PACKAGE_ROOT / "runtime_candidate_preflight.schema.json"
FREEZE_PROFILE_PATH = PACKAGE_ROOT / "confirmed_freeze_6dea75f2.json"
PROTECTED_BLOBS_PATH = PACKAGE_ROOT / "freeze_6dea75f2_protected_blobs.json"

FREEZE_CONTRACT_ID = "adbflow-phase1-v2-hardened-r2"
FREEZE_SCHEMA_VERSION = "2.2"
FREEZE_COMMIT = "6dea75f225b86252130b02be914828727a85187a"
FREEZE_TREE = "51632f327fa57d524b8c77ea8644e310954906c1"
FREEZE_BRANCH = "contract/adbflow-v2-m7-device-ref-r2"
FREEZE_TAG_REF = "refs/tags/adbflow-v2.2-r2-authoritative-freeze-corrected"
FREEZE_TAG_OBJECT = "35c0b5b3387232746beeb76cb205cac3ca1d7cda"
REJECTED_PARENT = "9b702281064bf4747878869853aba69d3152eb53"
REJECTED_OLD_TREE = "790a11ef4c9c5d73749f1c64974ab6ca797c2683"
REJECTED_OLD_TAG_OBJECT = "6152d6ee6a11f0548de75312a5e728f44ae62599"
OLD_CFC_COMMIT = "cfc731c98b16d58d6773869c263410ffb7d8bf30"
OLD_CFC_TREE = "bc6fb56757ee2d9df0d608c0c088f51262c00f7e"
OLD_CFC_ARCHIVE_SHA256 = "22a12beb1cc4e1f84cec597b72e71ab7366cc8bbead22b4b8c34703e473b7d02"
PROTECTED_PATH_COUNT = 55
PROTECTED_SET_SHA256 = "f51b25f2870d74296a26b70271749d40d17c45784e3f94cf0b6e0b6c88957a6e"
REQUIRED_DELIVERY_ROLES = {
    "RAW_TAR", "PREFIXED_TAR", "GIT_ZIP", "MEMBER_HASHES_TSV",
    "ABI_DOCUMENT_OR_SIGNATURES", "IMPORT_CLOSURE_WHEEL_INVENTORY",
}
MEMBER_TSV_COLUMNS = ["path", "bytes", "git_blob_sha1", "mode", "raw_tar_sha256", "prefixed_tar_sha256", "zip_sha256"]
FORBIDDEN_ENTRY_NAME_RE = re.compile(r"(?i)(?:^|[_.:/-])(?:fault(?:ed)?|cutpoint|schedule|seam|test_hook|b_group|c_group)(?:$|[_.:/-])")
FORBIDDEN_PARAM_RE = re.compile(r"(?i)\b[a-z0-9_]*(?:fault|cutpoint|schedule|seam|inject|test_hook)[a-z0-9_]*\b")
FORBIDDEN_AFFIRMATIVE_RE = re.compile(r"(?i)\b(?:all[_ -]?93[_ -]?pass|93[_ /-]?93[_ -]?pass|full[_ -]?runtime[_ -]?pass|m7[_ -]?runtime[_ -]?pass|all[_ -]?74[_ -]?a[_ -]?pass|product[_ -]?pass|h0[_ -]?pass|release[_ -]?pass|certification[_ -]?pass|api37[_ -]?pass|environment[_ -]?ready|independent[_ -]?qa[_ -]?signed)\b")
CLAIM_KEY_RE = re.compile(r"(?i)(?:pass_claimed|pass|full_runtime|all_93|environment_ready|product_release.*claimed|independent_qa.*claimed|runtime_pass)")
REQUIRED_PREFLIGHT_CHECKS = {
    "FREEZE_OBJECT_AND_TAG_IDENTITY", "CANDIDATE_IDENTITY_BRANCH_CLEAN", "ANCESTRY_AND_NO_CFC_ABSORPTION",
    "FROZEN_BLOB_IDENTITY", "DELTA_FILE_LIST_AND_DIFF", "ARCHIVE_REPRODUCTION_TAR_ZIP",
    "MEMBER_HASHES_AND_SAFE_UNPACK", "ABI_SIGNATURE_AND_ENTRY_SURFACE",
    "PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY", "QA_ADAPTER_BINDING", "A74_NOT_RUN_AT_PREFLIGHT",
}


class DeliveryRejected(ValueError):
    """Raised when a candidate delivery manifest fails QA-only validation."""


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _schema_errors(instance: object, schema_path: Path) -> list[str]:
    schema = _load_json(schema_path)
    return sorted({f"SCHEMA:{code}" for code, _path in oracle.schema_errors(instance, schema, schema)})


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_sha256(path: Path) -> tuple[int, str]:
    data = path.read_bytes()
    return len(data), _sha256_bytes(data)


def _protected_profile() -> dict[str, Any]:
    return _load_json(PROTECTED_BLOBS_PATH)


def _protected_paths() -> set[str]:
    return {row["path"] for row in _protected_profile()["bindings"]}


def _safe_rel_path(value: object) -> bool:
    if type(value) is not str or not value or len(value) > 512:
        return False
    if value.startswith("/") or value.startswith("\\") or re.match(r"^[A-Za-z]:", value) or "\\" in value:
        return False
    parts = PurePosixPath(value).parts
    return bool(parts) and all(part not in {"", ".", ".."} for part in parts)


def _scan_true_claims(value: object, path: str = "$", depth: int = 0) -> list[str]:
    errors: list[str] = []
    if depth > 32:
        return ["CANDIDATE_MANIFEST_DEPTH_LIMIT"]
    if type(value) is dict:
        for key, child in value.items():
            key_text = str(key)
            if child is True and CLAIM_KEY_RE.search(key_text):
                errors.append("CANDIDATE_SELF_REPORT_FORBIDDEN_TRUE_CLAIM:" + path + "." + key_text)
            errors.extend(_scan_true_claims(child, path + "." + key_text, depth + 1))
    elif type(value) is list:
        for index, child in enumerate(value[:512]):
            errors.extend(_scan_true_claims(child, f"{path}[{index}]", depth + 1))
    elif type(value) is str:
        text = value.strip()
        if FORBIDDEN_AFFIRMATIVE_RE.search(text) and not re.search(r"(?i)\b(?:no|not|never|without|pending|unclaimed|forbidden|none)\b", text):
            errors.append("CANDIDATE_SELF_REPORT_FORBIDDEN_AFFIRMATIVE_CLAIM:" + path)
    return errors


def validate_manifest(manifest: object) -> list[str]:
    """Return deterministic error codes for a candidate manifest, without Git/archive I/O."""
    errors = _schema_errors(manifest, DELIVERY_SCHEMA_PATH)
    if type(manifest) is not dict:
        return sorted(set(errors))
    profile = _load_json(FREEZE_PROFILE_PATH)
    # Profile records Git signature observations beyond the closed manifest freeze object.
    expected_freeze = {key: value for key, value in profile["authoritative_freeze"].items() if key not in {"annotated_tag_gpg_verified", "commit_gpg_status", "unsigned"}}
    if manifest.get("freeze") != expected_freeze:
        freeze = manifest.get("freeze") if type(manifest.get("freeze")) is dict else {}
        for key, value in expected_freeze.items():
            if freeze.get(key) != value:
                errors.append("FREEZE_IDENTITY_MISMATCH:" + key)
    candidate = manifest.get("candidate") if type(manifest.get("candidate")) is dict else {}
    candidate_commit = candidate.get("commit")
    candidate_tree = candidate.get("tree")
    if candidate_commit == FREEZE_COMMIT or candidate_tree == FREEZE_TREE:
        errors.append("CANDIDATE_MUST_BE_DESCENDANT_DELTA_NOT_FREEZE_ITSELF")
    if candidate_commit in {REJECTED_PARENT, OLD_CFC_COMMIT} or candidate_tree in {REJECTED_OLD_TREE, OLD_CFC_TREE}:
        errors.append("CANDIDATE_USES_REJECTED_OR_OLD_CFC_IDENTITY")
    if candidate.get("branch") == FREEZE_BRANCH or str(candidate.get("branch", "")).startswith("contract/"):
        errors.append("CANDIDATE_MUST_NOT_DELIVER_ON_AUTHORITY_CONTRACT_BRANCH")
    parents = candidate.get("parent_commits") if type(candidate.get("parent_commits")) is list else []
    if candidate.get("sole_parent") is not (len(parents) == 1):
        errors.append("CANDIDATE_SOLE_PARENT_FLAG_INCONSISTENT")
    # Full ancestry chain: oldest to newest, unchanged freeze first.
    ancestry = manifest.get("ancestry") if type(manifest.get("ancestry")) is dict else {}
    commits = ancestry.get("commits") if type(ancestry.get("commits")) is list else []
    seen: dict[str, int] = {}
    all_parents_known = True
    for index, node in enumerate(commits):
        if type(node) is not dict:
            continue
        node_commit = node.get("commit")
        if node_commit in seen:
            errors.append("ANCESTRY_DUPLICATE_COMMIT")
        seen[str(node_commit)] = index
    for index, node in enumerate(commits):
        if type(node) is not dict:
            continue
        node_commit = node.get("commit")
        node_parents = node.get("parents") if type(node.get("parents")) is list else []
        if index == 0:
            if node_commit != FREEZE_COMMIT or node.get("tree") != FREEZE_TREE:
                errors.append("ANCESTRY_FIRST_NODE_MUST_BE_CORRECTED_FREEZE")
            if node_parents != [REJECTED_PARENT]:
                errors.append("ANCESTRY_FREEZE_PARENT_MUST_BE_REJECTED_AUDIT_ONLY")
            continue
        if node_commit in {REJECTED_PARENT, OLD_CFC_COMMIT} or node.get("tree") in {REJECTED_OLD_TREE, OLD_CFC_TREE}:
            errors.append("ANCESTRY_FORBIDDEN_OLD_OBJECT")
        if not node_parents:
            all_parents_known = False
            errors.append("ANCESTRY_NODE_HAS_NO_KNOWN_PARENT")
        for parent in node_parents:
            if parent == FREEZE_COMMIT:
                continue
            if parent not in seen or seen[parent] >= index:
                all_parents_known = False
                errors.append("ANCESTRY_PARENT_NOT_KNOWN_EARLIER_COMMIT")
        if index == 1 and FREEZE_COMMIT not in node_parents:
            errors.append("ANCESTRY_FIRST_COMMIT_AFTER_FREEZE_MUST_HAVE_FREEZE_PARENT")
    if commits:
        last = commits[-1] if type(commits[-1]) is dict else {}
        if last.get("commit") != candidate_commit or last.get("tree") != candidate_tree:
            errors.append("ANCESTRY_LAST_NODE_MUST_BE_CANDIDATE")
        if last.get("parents") != parents:
            errors.append("ANCESTRY_CANDIDATE_PARENTS_DISAGREE_WITH_CANDIDATE")
        computed_sole = all(len(node.get("parents", [])) == 1 for node in commits[1:] if type(node) is dict)
        if ancestry.get("sole_parent_chain") is not computed_sole:
            errors.append("ANCESTRY_SOLE_PARENT_CHAIN_FLAG_INCONSISTENT")
    if ancestry.get("candidate_commit") != candidate_commit:
        errors.append("ANCESTRY_CANDIDATE_COMMIT_MISMATCH")
    if not all_parents_known:
        errors.append("ANCESTRY_NOT_CLOSED_OVER_KNOWN_PARENTS")
    # Delta and protected frozen blobs.
    protected_paths = _protected_paths()
    delta = manifest.get("delta_from_freeze") if type(manifest.get("delta_from_freeze")) is dict else {}
    if delta.get("candidate_commit") != candidate_commit:
        errors.append("DELTA_CANDIDATE_COMMIT_MISMATCH")
    changed = delta.get("changed_files") if type(delta.get("changed_files")) is list else []
    changed_paths: list[str] = []
    for row in changed:
        if type(row) is not dict:
            continue
        path = row.get("path")
        changed_paths.append(str(path))
        if not _safe_rel_path(path):
            errors.append("DELTA_UNSAFE_PATH")
        if path in protected_paths or str(path).startswith("qa/"):
            errors.append("DELTA_MODIFIES_PROTECTED_FROZEN_OR_QA_PATH:" + str(path))
        status = str(row.get("status", ""))[:1]
        old_blob, new_blob = row.get("old_blob_sha1"), row.get("new_blob_sha1")
        if status == "A" and (old_blob is not None or new_blob is None):
            errors.append("DELTA_ADD_ROW_BLOB_INVALID:" + str(path))
        elif status == "D" and (old_blob is None or new_blob is not None):
            errors.append("DELTA_DELETE_ROW_BLOB_INVALID:" + str(path))
        elif status in {"M", "T"} and (old_blob is None or new_blob is None):
            errors.append("DELTA_MODIFY_ROW_BLOB_INVALID:" + str(path))
    if len(changed_paths) != len(set(changed_paths)):
        errors.append("DELTA_DUPLICATE_PATH")
    if delta.get("changed_file_count") != len(changed):
        errors.append("DELTA_CHANGED_FILE_COUNT_MISMATCH")
    expected_diff_command = f"git -c core.autocrlf=false -c color.ui=false diff --binary --no-ext-diff --no-textconv --no-renames {FREEZE_COMMIT} {candidate_commit}"
    if delta.get("diff_command") != expected_diff_command:
        errors.append("DELTA_DIFF_COMMAND_NOT_EXACT")
    frozen = manifest.get("frozen_blob_bindings") if type(manifest.get("frozen_blob_bindings")) is dict else {}
    expected_bindings = {row["path"]: (row["mode"], row["blob_sha1"]) for row in _protected_profile()["bindings"]}
    declared_bindings_list = frozen.get("bindings") if type(frozen.get("bindings")) is list else []
    declared_bindings = {row.get("path"): (row.get("mode"), row.get("blob_sha1")) for row in declared_bindings_list if type(row) is dict}
    if declared_bindings != expected_bindings:
        errors.append("FROZEN_BLOB_BINDINGS_DO_NOT_MATCH_CONFIRMED_FREEZE")
    if frozen.get("protected_path_count") != PROTECTED_PATH_COUNT or frozen.get("protected_set_sha256") != PROTECTED_SET_SHA256:
        errors.append("FROZEN_BLOB_SET_IDENTITY_MISMATCH")
    return sorted(set(errors))


def _validate_archive_and_abi(manifest: dict[str, Any], errors: list[str]) -> None:
    candidate = manifest.get("candidate") if type(manifest.get("candidate")) is dict else {}
    candidate_commit = candidate.get("commit")
    archives = manifest.get("archives") if type(manifest.get("archives")) is dict else {}
    prefixes: dict[str, Any] = {}
    archive_paths: dict[str, str] = {}
    for key, fmt in (("raw_tar", "tar"), ("prefixed_tar", "tar"), ("git_zip", "zip")):
        item = archives.get(key) if type(archives.get(key)) is dict else {}
        if item.get("format") != fmt or item.get("git_archive_commit") != candidate_commit:
            errors.append("ARCHIVE_FORMAT_OR_COMMIT_MISMATCH:" + key)
        path = item.get("path")
        if not _safe_rel_path(path):
            errors.append("ARCHIVE_UNSAFE_PATH:" + key)
        archive_paths[key] = str(path)
        prefixes[key] = item.get("prefix")
    raw_prefix = prefixes["raw_tar"]
    prefixed_prefix = prefixes["prefixed_tar"]
    zip_prefix = prefixes["git_zip"]
    if raw_prefix is not None:
        errors.append("RAW_TAR_MUST_HAVE_NO_PREFIX")
    if not isinstance(prefixed_prefix, str) or not prefixed_prefix.endswith("/"):
        errors.append("PREFIXED_TAR_PREFIX_INVALID")
    if zip_prefix != prefixed_prefix:
        errors.append("ZIP_PREFIX_MUST_MATCH_PREFIXED_TAR")
    if len(set(archive_paths.values())) != 3:
        errors.append("ARCHIVE_PATHS_MUST_BE_DISTINCT")
    expected_commands = {
        "raw_tar": f"git -c core.autocrlf=false archive --format=tar --output=<OUTPUT_DIR>/raw.tar {candidate_commit}",
        "prefixed_tar": f"git -c core.autocrlf=false archive --format=tar --prefix={prefixed_prefix} --output=<OUTPUT_DIR>/prefixed.tar {candidate_commit}",
        "git_zip": f"git -c core.autocrlf=false archive --format=zip --prefix={prefixed_prefix} --output=<OUTPUT_DIR>/git.zip {candidate_commit}",
    }
    for key, expected in expected_commands.items():
        item = archives.get(key) if type(archives.get(key)) is dict else {}
        if item.get("command") != expected:
            errors.append("ARCHIVE_COMMAND_NOT_EXACT:" + key)
    member_hashes = manifest.get("member_hashes") if type(manifest.get("member_hashes")) is dict else {}
    if member_hashes.get("columns") != MEMBER_TSV_COLUMNS or member_hashes.get("format") != "TSV":
        errors.append("MEMBER_HASHES_COLUMNS_OR_FORMAT_INVALID")
    if member_hashes.get("row_count") != candidate.get("tree_file_count"):
        errors.append("MEMBER_HASHES_ROW_COUNT_MUST_EQUAL_TREE_FILE_COUNT")
    if not _safe_rel_path(member_hashes.get("path")):
        errors.append("MEMBER_HASHES_PATH_UNSAFE")
    # Delivery files must enumerate exactly the six required roles and agree with archive declarations.
    files = manifest.get("delivery_files") if type(manifest.get("delivery_files")) is list else []
    roles: list[str] = []
    by_path: dict[str, dict[str, Any]] = {}
    for row in files:
        if type(row) is not dict:
            continue
        roles.append(str(row.get("role")))
        path = row.get("path")
        if not _safe_rel_path(path):
            errors.append("DELIVERY_FILE_UNSAFE_PATH")
        if path in by_path:
            errors.append("DELIVERY_FILE_DUPLICATE_PATH")
        by_path[str(path)] = row
    if set(roles) != REQUIRED_DELIVERY_ROLES or len(roles) != len(REQUIRED_DELIVERY_ROLES):
        errors.append("DELIVERY_FILE_ROLES_MUST_BE_EXACT_SIX_UNIQUE")
    for key, role in (("raw_tar", "RAW_TAR"), ("prefixed_tar", "PREFIXED_TAR"), ("git_zip", "GIT_ZIP")):
        item = archives.get(key) if type(archives.get(key)) is dict else {}
        row = by_path.get(str(item.get("path")), {})
        if row.get("role") != role or row.get("bytes") != item.get("bytes") or row.get("sha256") != item.get("sha256"):
            errors.append("DELIVERY_FILE_DISAGREES_WITH_ARCHIVE:" + key)
    mh_row = by_path.get(str(member_hashes.get("path")), {})
    if mh_row.get("role") != "MEMBER_HASHES_TSV" or mh_row.get("bytes") != member_hashes.get("bytes") or mh_row.get("sha256") != member_hashes.get("sha256"):
        errors.append("DELIVERY_FILE_DISAGREES_WITH_MEMBER_HASHES")
    # ABI entries and no-injection boundary.
    abi = manifest.get("runtime_abi") if type(manifest.get("runtime_abi")) is dict else {}
    entries: list[tuple[str, dict[str, Any]]] = []
    for group in ("public_entries", "protected_entries"):
        rows = abi.get(group) if type(abi.get(group)) is list else []
        for row in rows:
            if type(row) is dict:
                entries.append((group, row))
    entry_ids = [row.get("entry_id") for _group, row in entries]
    if len(entry_ids) != len(set(entry_ids)):
        errors.append("ABI_ENTRY_ID_NOT_UNIQUE")
    virgin = [row for _group, row in entries if row.get("entry_api") == "adbflow.protected.virgin_key_provisioning.v1"]
    if len(virgin) != 1 or virgin[0].get("kind") not in {"PROTECTED_PYTHON", "PROTECTED_CLI"}:
        errors.append("ABI_MUST_BIND_EXACT_CONTRACT_VIRGIN_KEY_PROVISIONING_ENTRY")
    elif not any(ref.startswith("virgin_key_provisioning_policy") for ref in virgin[0].get("contract_refs", [])):
        errors.append("VIRGIN_KEY_ENTRY_MUST_REFERENCE_FROZEN_CONTRACT_POLICY")
    for group, row in entries:
        scan = " ".join(str(row.get(k, "")) for k in ("entry_id", "entry_api", "symbol_or_command"))
        if FORBIDDEN_ENTRY_NAME_RE.search(scan) or re.search(r"(?i)(?:^|[_.:/-])adapter(?:$|[_.:/-])", scan):
            errors.append("ABI_ENTRY_LOOKS_LIKE_FORBIDDEN_FAULT_CUTPOINT_SCHEDULE_ADAPTER_OR_B_SEAM:" + str(row.get("entry_id")))
        signature = str(row.get("signature", ""))
        if FORBIDDEN_PARAM_RE.search(signature) or re.search(r"(?i)\b[a-z0-9_]*adapter[a-z0-9_]*\b", signature):
            errors.append("ABI_SIGNATURE_DECLARES_FORBIDDEN_INJECTION_PARAMETER:" + str(row.get("entry_id")))
        if group == "public_entries" and row.get("kind") not in {"PUBLIC_PYTHON", "PUBLIC_CLI"}:
            errors.append("PUBLIC_ENTRY_KIND_INVALID:" + str(row.get("entry_id")))
        if group == "protected_entries" and row.get("kind") not in {"PROTECTED_PYTHON", "PROTECTED_CLI"}:
            errors.append("PROTECTED_ENTRY_KIND_INVALID:" + str(row.get("entry_id")))
    for key in ("construction", "call_order", "import_closure", "abi_review_materials"):
        if not abi.get(key):
            errors.append("ABI_REQUIRED_REVIEW_MATERIAL_MISSING:" + key)
    injection = manifest.get("injection_boundary") if type(manifest.get("injection_boundary")) is dict else {}
    for key in (
        "production_fault_adapter_cutpoint_schedule_caller_entry",
        "production_env_cli_config_injection",
        "production_test_hook_or_seam",
        "b_group_runtime_entry_exposed",
        "c_group_runtime_entry_exposed",
    ):
        if injection.get(key) is not False:
            errors.append("INJECTION_BOUNDARY_MUST_BE_FALSE:" + key)
    if injection.get("b_c_runtime_entry") != "NONE":
        errors.append("B_C_RUNTIME_ENTRY_MUST_BE_NONE")
    if not manifest.get("candidate_self_report", {}).get("self_report_scope") == ["CANDIDATE_IDENTITY", "RUNTIME_ABI", "KNOWN_LIMITATIONS", "DELIVERY_MANIFEST"]:
        errors.append("CANDIDATE_SELF_REPORT_SCOPE_INVALID")
    errors.extend(_scan_true_claims(manifest))


_ORIGINAL_VALIDATE = validate_manifest


def validate_manifest(manifest: object) -> list[str]:
    errors: list[str] = list(_ORIGINAL_VALIDATE(manifest))
    if type(manifest) is dict:
        try:
            _validate_archive_and_abi(manifest, errors)
        except (KeyError, TypeError, ValueError):
            errors.append("MANIFEST_STRUCTURE_UNEXPECTED")
    return sorted(set(errors))


def load_manifest(path: str | Path) -> tuple[dict[str, Any], int, str]:
    target = Path(path)
    raw = target.read_bytes()
    try:
        manifest = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DeliveryRejected("MANIFEST_JSON_INVALID") from exc
    if type(manifest) is not dict:
        raise DeliveryRejected("MANIFEST_ROOT_NOT_OBJECT")
    errors = validate_manifest(manifest)
    if errors:
        raise DeliveryRejected(";".join(errors[:16]))
    return manifest, len(raw), _sha256_bytes(raw)


def _git(repo: Path, *args: str, binary: bool = False, timeout: int = 120) -> subprocess.CompletedProcess:
    command = ["git", "-C", str(repo), *args]
    return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, check=False, text=not binary)


def _git_ok(repo: Path, *args: str, binary: bool = False) -> bytes | str:
    completed = _git(repo, *args, binary=binary)
    if completed.returncode != 0:
        err = completed.stderr.decode("utf-8", "replace") if binary and isinstance(completed.stderr, bytes) else completed.stderr
        raise DeliveryRejected("GIT_COMMAND_FAILED:" + " ".join(args[:3]) + ":" + str(err).strip()[:160])
    return completed.stdout


def _safe_member_name(name: str) -> bool:
    if not name or name.startswith("/") or "\\" in name or re.match(r"^[A-Za-z]:", name):
        return False
    parts = PurePosixPath(name).parts
    return all(part not in {"", ".", ".."} for part in parts)


def _archive_members_from_tar(path: Path, prefix: str | None) -> tuple[dict[str, bytes], list[dict[str, int]]]:
    problems = {"unsafe_or_special": 0, "duplicates": 0}
    members: dict[str, bytes] = {}
    with tarfile.open(path, "r:*") as archive:
        raw_members = archive.getmembers()
        for info in raw_members:
            name = info.name.rstrip("/")
            if not name:
                continue
            if not _safe_member_name(name):
                problems["unsafe_or_special"] += 1
                continue
            if info.isdir():
                if prefix is not None and not (name + "/").startswith(prefix.rstrip("/") + "/") and name != prefix.rstrip("/"):
                    problems["unsafe_or_special"] += 1
                continue
            if not info.isfile() or info.issym() or info.islnk() or info.ischr() or info.isblk() or info.isfifo():
                problems["unsafe_or_special"] += 1
                continue
            rel = name
            if prefix is not None:
                if not rel.startswith(prefix):
                    problems["unsafe_or_special"] += 1
                    continue
                rel = rel[len(prefix):]
            if not _safe_member_name(rel):
                problems["unsafe_or_special"] += 1
                continue
            if rel in members:
                problems["duplicates"] += 1
                continue
            handle = archive.extractfile(info)
            if handle is None:
                problems["unsafe_or_special"] += 1
                continue
            members[rel] = handle.read()
    return members, [problems]


def _archive_members_from_zip(path: Path, prefix: str | None) -> tuple[dict[str, bytes], list[dict[str, int]]]:
    problems = {"unsafe_or_special": 0, "duplicates": 0}
    members: dict[str, bytes] = {}
    with zipfile.ZipFile(path, "r") as archive:
        if archive.testzip() is not None:
            problems["unsafe_or_special"] += 1
        for info in archive.infolist():
            if info.flag_bits & 0x1:
                problems["unsafe_or_special"] += 1
                continue
            name = info.filename.rstrip("/")
            if not name:
                continue
            if not _safe_member_name(name):
                problems["unsafe_or_special"] += 1
                continue
            mode = (info.external_attr >> 16) & 0xFFFF
            if info.is_dir():
                if mode not in {0, 0o40755, 0o40775} and (mode & 0o170000) not in {0, 0o040000}:
                    problems["unsafe_or_special"] += 1
                continue
            if (mode & 0o170000) == 0o120000 or (mode & 0o170000) not in {0, 0o100000}:
                problems["unsafe_or_special"] += 1
                continue
            rel = name
            if prefix is not None:
                if not rel.startswith(prefix):
                    problems["unsafe_or_special"] += 1
                    continue
                rel = rel[len(prefix):]
            if not _safe_member_name(rel):
                problems["unsafe_or_special"] += 1
                continue
            if rel in members:
                problems["duplicates"] += 1
                continue
            members[rel] = archive.read(info)
    return members, [problems]


def _safe_extract_to(members: dict[str, bytes], root: Path) -> dict[str, str]:
    root = root.resolve()
    out: dict[str, str] = {}
    for rel, payload in members.items():
        target = (root / PurePosixPath(rel)).resolve()
        if not target.is_relative_to(root) or target == root:
            raise DeliveryRejected("SAFE_UNPACK_ESCAPE")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        out[rel] = _sha256_bytes(target.read_bytes())
    return out


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _ls_tree(repo: Path, commit: str) -> dict[str, tuple[str, str]]:
    raw = _git_ok(repo, "ls-tree", "-r", "-z", commit)
    entries: dict[str, tuple[str, str]] = {}
    for record in str(raw).split("\0"):
        if not record:
            continue
        meta, path = record.split("\t", 1)
        mode, typ, blob = meta.split(" ")
        if typ != "blob":
            raise DeliveryRejected("TREE_CONTAINS_NON_BLOB")
        entries[path] = (mode, blob)
    return entries


def _commit_node(repo: Path, commit: str, parents: list[str]) -> dict[str, Any]:
    meta = str(_git_ok(repo, "show", "-s", "--format=%T%x00%s", commit)).rstrip("\n")
    tree, subject = meta.split("\x00", 1)
    return {"commit": commit, "tree": tree, "parents": parents, "subject": subject}


def _expected_member_rows(repo: Path, commit: str, entries: dict[str, tuple[str, str]]) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for path in sorted(entries):
        mode, blob_sha1 = entries[path]
        payload = _git_ok(repo, "cat-file", "blob", f"{commit}:{path}", binary=True)
        assert isinstance(payload, bytes)
        digest = _sha256_bytes(payload)
        rows[path] = {
            "path": path, "bytes": len(payload), "git_blob_sha1": blob_sha1, "mode": mode,
            "raw_tar_sha256": digest, "prefixed_tar_sha256": digest, "zip_sha256": digest,
        }
    return rows


def _check_member_payloads(members: dict[str, bytes], expected: dict[str, dict[str, Any]]) -> tuple[set[str], int]:
    mismatches = 0
    for path, payload in members.items():
        row = expected.get(path)
        if row is None or len(payload) != row["bytes"] or _sha256_bytes(payload) != row["raw_tar_sha256"]:
            mismatches += 1
    missing = set(expected) - set(members)
    extra = set(members) - set(expected)
    return missing | extra, mismatches + len(extra) + len(missing)


def _verify_manifest_against_git(manifest: dict[str, Any], repo: Path, delivery_root: Path, reviewer: dict[str, Any] | None, adapter_spec: str | None) -> dict[str, Any]:
    repo = repo.resolve()
    delivery_root = delivery_root.resolve()
    candidate = manifest["candidate"]
    commit = candidate["commit"]
    branch = candidate["branch"]
    checks: list[dict[str, str]] = []
    def add(check_id: str, detail: str) -> None:
        checks.append({"id": check_id, "status": "PASS", "detail": detail})

    # 1. Freeze object, tag, non-signature facts.
    if str(_git_ok(repo, "cat-file", "-t", FREEZE_COMMIT)).strip() != "commit":
        raise DeliveryRejected("FREEZE_NOT_COMMIT_OBJECT")
    freeze_tree = str(_git_ok(repo, "rev-parse", FREEZE_COMMIT + "^{tree}")).strip()
    freeze_parents = str(_git_ok(repo, "rev-list", "--parents", "-n", "1", FREEZE_COMMIT)).strip().split()[1:]
    tag_object = str(_git_ok(repo, "rev-parse", FREEZE_TAG_REF)).strip()
    if freeze_tree != FREEZE_TREE or freeze_parents != [REJECTED_PARENT] or tag_object != FREEZE_TAG_OBJECT:
        raise DeliveryRejected("FREEZE_IDENTITY_GIT_MISMATCH")
    if str(_git_ok(repo, "cat-file", "-t", tag_object)).strip() != "tag" or str(_git_ok(repo, "rev-parse", FREEZE_TAG_REF + "^{}")).strip() != FREEZE_COMMIT:
        raise DeliveryRejected("FREEZE_TAG_TARGET_MISMATCH")
    if str(_git_ok(repo, "log", "-1", "--format=%G?", FREEZE_COMMIT)).strip() != "N":
        raise DeliveryRejected("FREEZE_COMMIT_MUST_REMAIN_UNGPG_STATUS_N")
    commit_raw = str(_git_ok(repo, "cat-file", "-p", FREEZE_COMMIT))
    tag_raw = str(_git_ok(repo, "cat-file", "-p", tag_object))
    if "\ngpgsig " in "\n" + commit_raw or "-----BEGIN PGP SIGNATURE-----" in tag_raw or "-----BEGIN SSH SIGNATURE-----" in tag_raw:
        raise DeliveryRejected("FREEZE_UNSIGNED_FACT_CONTRADICTED")
    if _git(repo, "verify-commit", FREEZE_COMMIT).returncode == 0 or _git(repo, "verify-tag", tag_object).returncode == 0:
        raise DeliveryRejected("FREEZE_SIGNATURE_VERIFY_SHOULD_FAIL")
    add("FREEZE_OBJECT_AND_TAG_IDENTITY", "EXACT_CORRECTED_FREEZE_OBJECT_TREE_TAG_UNSIGNED_GOVERNANCE_CONFIRMED")

    # 2. Candidate identity, branch, clean checkout.
    if str(_git_ok(repo, "cat-file", "-t", commit)).strip() != "commit":
        raise DeliveryRejected("CANDIDATE_NOT_COMMIT_OBJECT")
    actual_tree = str(_git_ok(repo, "rev-parse", commit + "^{tree}")).strip()
    actual_parents = str(_git_ok(repo, "rev-list", "--parents", "-n", "1", commit)).strip().split()[1:]
    if actual_tree != candidate["tree"] or actual_parents != candidate["parent_commits"]:
        raise DeliveryRejected("CANDIDATE_TREE_OR_PARENTS_MISMATCH")
    if str(_git_ok(repo, "rev-parse", "refs/heads/" + branch + "^{commit}")).strip() != commit:
        raise DeliveryRejected("CANDIDATE_BRANCH_REF_TIP_MISMATCH")
    if str(_git_ok(repo, "rev-parse", "HEAD")).strip() != commit:
        raise DeliveryRejected("CANDIDATE_CHECKOUT_HEAD_MISMATCH")
    if str(_git_ok(repo, "status", "--porcelain", "--untracked-files=all")).strip():
        raise DeliveryRejected("CANDIDATE_WORKTREE_NOT_CLEAN")
    candidate_entries = _ls_tree(repo, commit)
    if len(candidate_entries) != candidate["tree_file_count"]:
        raise DeliveryRejected("CANDIDATE_TREE_FILE_COUNT_MISMATCH")
    add("CANDIDATE_IDENTITY_BRANCH_CLEAN", "EXACT_COMMIT_TREE_BRANCH_CLEAN_WORKTREE_REGULAR_FILE_COUNT_MATCH")

    # 3. Ancestry chain and no old cfc absorption.
    if _git(repo, "merge-base", "--is-ancestor", FREEZE_COMMIT, commit).returncode != 0:
        raise DeliveryRejected("CANDIDATE_NOT_DESCENDANT_OF_CONFIRMED_FREEZE")
    if _git(repo, "merge-base", "--is-ancestor", OLD_CFC_COMMIT, commit).returncode == 0:
        raise DeliveryRejected("OLD_CFC_MUST_NOT_BE_ANCESTOR_OF_CANDIDATE")
    if commit in {REJECTED_PARENT, OLD_CFC_COMMIT} or actual_tree in {REJECTED_OLD_TREE, OLD_CFC_TREE}:
        raise DeliveryRejected("CANDIDATE_USES_REJECTED_OR_OLD_CFC_IDENTITY")
    rev_lines = [line for line in str(_git_ok(repo, "rev-list", "--reverse", "--topo-order", "--parents", FREEZE_COMMIT + ".." + commit)).splitlines() if line.strip()]
    actual_nodes = [_commit_node(repo, FREEZE_COMMIT, [REJECTED_PARENT])]
    for line in rev_lines:
        parts = line.split()
        actual_nodes.append(_commit_node(repo, parts[0], parts[1:]))
    if actual_nodes != manifest["ancestry"]["commits"]:
        raise DeliveryRejected("MANIFEST_ANCESTRY_DOES_NOT_EQUAL_GIT_TOPOLOGY")
    if len(actual_nodes) < 2 or actual_nodes[-1]["commit"] != commit:
        raise DeliveryRejected("ANCESTRY_MUST_CONTAIN_CANDIDATE_AFTER_FREEZE")
    add("ANCESTRY_AND_NO_CFC_ABSORPTION", f"COMPLETE_KNOWN_PARENT_CHAIN_FROM_FREEZE_COMMITS={len(actual_nodes)}_CFC_NOT_ANCESTOR")

    # 4. Frozen blobs: independently compare against candidate tree.
    expected_protected = _protected_profile()["bindings"]
    mismatched_protected = 0
    for row in expected_protected:
        actual = candidate_entries.get(row["path"])
        if actual is None or actual != (row["mode"], row["blob_sha1"]):
            mismatched_protected += 1
    if mismatched_protected:
        raise DeliveryRejected(f"FROZEN_PROTECTED_BLOBS_CHANGED:{mismatched_protected}")
    normalized_expected_protected = [{"path": row["path"], "mode": row["mode"], "blob_sha1": row["blob_sha1"]} for row in sorted(expected_protected, key=lambda item: item["path"])]
    if manifest["frozen_blob_bindings"]["bindings"] != normalized_expected_protected:
        raise DeliveryRejected("MANIFEST_FROZEN_BLOB_BINDINGS_MISMATCH")
    add("FROZEN_BLOB_IDENTITY", f"PROTECTED_FROZEN_BLOBS_IDENTICAL={len(expected_protected)}_SET_SHA256={PROTECTED_SET_SHA256}")

    # 5. Complete delta file set and exact binary diff bytes.
    freeze_entries = _ls_tree(repo, FREEZE_COMMIT)
    name_status_raw = str(_git_ok(repo, "diff", "--name-status", "-z", "--no-renames", FREEZE_COMMIT, commit))
    tokens = name_status_raw.split("\0")
    while tokens and tokens[-1] == "":
        tokens.pop()
    if len(tokens) % 2:
        raise DeliveryRejected("GIT_NAME_STATUS_UNPARSEABLE")
    actual_changed: list[dict[str, Any]] = []
    for i in range(0, len(tokens), 2):
        status, path = tokens[i], tokens[i + 1]
        old_blob = freeze_entries[path][1] if path in freeze_entries and status != "A" else None
        new_blob = candidate_entries[path][1] if path in candidate_entries and status != "D" else None
        actual_changed.append({"status": status, "path": path, "old_path": None, "old_blob_sha1": old_blob, "new_blob_sha1": new_blob})
    actual_changed.sort(key=lambda r: r["path"])
    declared_changed = sorted(manifest["delta_from_freeze"]["changed_files"], key=lambda r: r["path"])
    if actual_changed != declared_changed:
        raise DeliveryRejected("MANIFEST_CHANGED_FILES_DO_NOT_EQUAL_GIT_DIFF")
    changed_paths = {row["path"] for row in actual_changed}
    protected_paths = {row["path"] for row in expected_protected}
    if changed_paths & protected_paths:
        raise DeliveryRejected("DELTA_TOUCHES_PROTECTED_FROZEN_PATH")
    if any(path.startswith("qa/") for path in changed_paths):
        raise DeliveryRejected("DELTA_TOUCHES_QA_OWNERSHIP_PATH")
    diff_cmd = ["-c", "core.autocrlf=false", "-c", "color.ui=false", "diff", "--binary", "--no-ext-diff", "--no-textconv", "--no-renames", FREEZE_COMMIT, commit]
    diff_bytes = _git_ok(repo, *diff_cmd, binary=True)
    assert isinstance(diff_bytes, bytes)
    diff_sha = _sha256_bytes(diff_bytes)
    delta = manifest["delta_from_freeze"]
    if len(diff_bytes) != delta["diff_bytes"] or diff_sha != delta["diff_sha256"]:
        raise DeliveryRejected("MANIFEST_DIFF_BYTES_OR_SHA256_MISMATCH")
    add("DELTA_FILE_LIST_AND_DIFF", f"CHANGED_FILES={len(actual_changed)}_DIFF_BYTES={len(diff_bytes)}_DIFF_SHA256={diff_sha}")

    # 6/7. Independently reconstruct the three archives and verify members/hashes/safe unpack.
    expected_rows = _expected_member_rows(repo, commit, candidate_entries)
    archives = manifest["archives"]
    prefix = archives["prefixed_tar"]["prefix"]
    archive_verification: dict[str, Any] = {}
    reconstructed: dict[str, bytes] = {}
    member_payloads: dict[str, dict[str, bytes]] = {}
    with tempfile.TemporaryDirectory(prefix="m7qa-preflight-") as temp_name:
        temp = Path(temp_name)
        outputs = {"raw_tar": temp / "raw.tar", "prefixed_tar": temp / "prefixed.tar", "git_zip": temp / "git.zip"}
        command_args = {
            "raw_tar": ["archive", "--format=tar", "--output", str(outputs["raw_tar"]), commit],
            "prefixed_tar": ["archive", "--format=tar", "--prefix=" + prefix, "--output", str(outputs["prefixed_tar"]), commit],
            "git_zip": ["archive", "--format=zip", "--prefix=" + prefix, "--output", str(outputs["git_zip"]), commit],
        }
        for key in ("raw_tar", "prefixed_tar", "git_zip"):
            completed = _git(repo, "-c", "core.autocrlf=false", *command_args[key])
            if completed.returncode != 0:
                raise DeliveryRejected("GIT_ARCHIVE_RECONSTRUCTION_FAILED:" + key)
            data = outputs[key].read_bytes()
            reconstructed[key] = data
            declared = archives[key]
            delivered_path = delivery_root / declared["path"]
            if not delivered_path.is_file():
                raise DeliveryRejected("DELIVERED_ARCHIVE_FILE_MISSING:" + key)
            delivered_data = delivered_path.read_bytes()
            if len(data) != declared["bytes"] or _sha256_bytes(data) != declared["sha256"]:
                raise DeliveryRejected("RECONSTRUCTED_ARCHIVE_DISAGREES_WITH_MANIFEST:" + key)
            if delivered_data != data:
                raise DeliveryRejected("DELIVERED_ARCHIVE_DISAGREES_WITH_RECONSTRUCTED_BYTES:" + key)
            if key == "raw_tar":
                members, problems = _archive_members_from_tar(outputs[key], None)
            elif key == "prefixed_tar":
                members, problems = _archive_members_from_tar(outputs[key], prefix)
            else:
                members, problems = _archive_members_from_zip(outputs[key], prefix)
            missing_or_extra, mismatches = _check_member_payloads(members, expected_rows)
            safe_dir = temp / ("unpack-" + key)
            extracted = _safe_extract_to(members, safe_dir)
            expected_extracted = {path: row["raw_tar_sha256"] for path, row in expected_rows.items()}
            if extracted != expected_extracted:
                raise DeliveryRejected("SAFE_UNPACK_PAYLOAD_OR_FILE_SET_MISMATCH:" + key)
            problems_all = problems[0]
            unsafe = problems_all["unsafe_or_special"]
            duplicates = problems_all["duplicates"]
            archive_verification[key] = {
                "reconstructed_bytes": len(data), "reconstructed_sha256": _sha256_bytes(data),
                "declared_matches_manifest": True, "delivered_matches_reconstructed": True,
                "regular_member_count": len(members), "member_payload_mismatches": mismatches,
                "unsafe_or_special_members": unsafe, "duplicate_members": duplicates,
            }
            if unsafe or duplicates or missing_or_extra or mismatches or len(members) != len(expected_rows):
                raise DeliveryRejected("ARCHIVE_MEMBER_AUDIT_FAILED:" + key)
            member_payloads[key] = members
        # Member hashes TSV delivered by candidate.
        mh = manifest["member_hashes"]
        tsv_path = delivery_root / mh["path"]
        if not tsv_path.is_file():
            raise DeliveryRejected("MEMBER_HASHES_TSV_MISSING")
        tsv_bytes = tsv_path.read_bytes()
        if len(tsv_bytes) != mh["bytes"] or _sha256_bytes(tsv_bytes) != mh["sha256"]:
            raise DeliveryRejected("MEMBER_HASHES_TSV_BYTES_OR_SHA256_MISMATCH")
        try:
            text = tsv_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise DeliveryRejected("MEMBER_HASHES_TSV_NOT_UTF8") from exc
        lines = [line for line in text.splitlines() if line != ""]
        if not lines or lines[0].split("\t") != MEMBER_TSV_COLUMNS:
            raise DeliveryRejected("MEMBER_HASHES_TSV_HEADER_INVALID")
        tsv_rows: dict[str, list[str]] = {}
        tsv_mismatches = 0
        for line in lines[1:]:
            cols = line.split("\t")
            if len(cols) != len(MEMBER_TSV_COLUMNS) or cols[0] in tsv_rows:
                tsv_mismatches += 1
                continue
            tsv_rows[cols[0]] = cols
        for path, expected in expected_rows.items():
            cols = tsv_rows.get(path)
            want = [str(expected[col]) for col in MEMBER_TSV_COLUMNS]
            if cols != want:
                tsv_mismatches += 1
        tsv_mismatches += len(set(tsv_rows) - set(expected_rows))
        if len(tsv_rows) != mh["row_count"] or tsv_mismatches:
            raise DeliveryRejected("MEMBER_HASHES_TSV_ROWS_OR_HASHES_MISMATCH")
        archive_verification["member_hashes_tsv"] = {"sha256": _sha256_bytes(tsv_bytes), "rows": len(tsv_rows), "mismatches": 0}
        archive_verification["safe_unpack"] = {
            "performed": True, "regular_files": len(expected_rows), "symlinks": 0, "special_members": 0,
            "path_traversal_members": 0, "duplicate_members": 0, "payload_mismatches": 0,
        }
    add("ARCHIVE_REPRODUCTION_TAR_ZIP", "RAW_PREFIXED_TAR_AND_GIT_ZIP_INDEPENDENTLY_RECONSTRUCTED_BYTES_SHA256_EXACT")
    add("MEMBER_HASHES_AND_SAFE_UNPACK", f"REGULAR_MEMBERS={len(expected_rows)}_TSV_COLUMNS_AND_HASHES_MATCH_SAFE_UNPACK_MATCH_GIT_BLOBS")

    # 8/9. ABI declarations are structurally complete; actual static signature/no-injection review is QA-only.
    review = reviewer or {}
    reviewed_entries = len(manifest["runtime_abi"]["public_entries"]) + len(manifest["runtime_abi"]["protected_entries"])
    abi_complete = bool(
        review.get("abi_static_review_completed") is True
        and review.get("no_b_c_entry_verified") is True
        and review.get("no_fault_adapter_cutpoint_schedule_injection_verified") is True
        and review.get("production_import_closure_and_wheel_inventory_reviewed") is True
        and review.get("a74_entry_operation_observation_mapping_complete") is True
    )
    if review and review.get("abi_static_review_completed") is True and not abi_complete:
        raise DeliveryRejected("QA_ABI_STATIC_REVIEW_INCOMPLETE")
    abi_review = {
        "status": "PASS" if abi_complete else "NOT_RUN",
        "reviewer_role": str(review.get("reviewer_role", "QA_A_ONLY_STATIC_REVIEW_PENDING")),
        "reviewed_entry_count": reviewed_entries if abi_complete else 0,
        "a74_entry_operation_observation_mapping_complete": bool(abi_complete),
        "no_b_or_c_runtime_entry_verified": bool(abi_complete),
        "no_fault_adapter_cutpoint_schedule_injection_verified": bool(abi_complete),
        "production_import_closure_and_wheel_inventory_reviewed": bool(abi_complete),
        "notes": str(review.get("notes", "AUTOMATED_DELIVERY_BINDING_CHECKED; QA_STATIC_ABI_SIGNATURE_AND_NO_INJECTION_REVIEW_REQUIRED")),
    }
    checks.append({"id": "ABI_SIGNATURE_AND_ENTRY_SURFACE", "status": "PASS" if abi_complete else "NOT_RUN", "detail": "QA_STATIC_ABI_REVIEW_PASS" if abi_complete else "QA_STATIC_ABI_REVIEW_PENDING"})
    checks.append({"id": "PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY", "status": "PASS" if abi_complete else "NOT_RUN", "detail": "DECLARED_FALSE_AND_QA_STATIC_REVIEW_PASS" if abi_complete else "DECLARED_BOUNDARY_STRUCTURALLY_VALID_QA_STATIC_REVIEW_PENDING"})
    adapter_pattern = re.compile(r"^qa\.m7_v21\.adapters\.[a-z0-9_]+:[A-Za-z_][A-Za-z0-9_]*$")
    adapter_bound = bool(adapter_spec and adapter_pattern.fullmatch(adapter_spec))
    if adapter_spec and not adapter_bound:
        raise DeliveryRejected("QA_ADAPTER_SPEC_INVALID")
    checks.append({"id": "QA_ADAPTER_BINDING", "status": "PASS" if adapter_bound else "BLOCKED", "detail": "QA_ONLY_ADAPTER_BOUND" if adapter_bound else "QA_ONLY_ADAPTER_NOT_YET_BOUND"})
    checks.append({"id": "A74_NOT_RUN_AT_PREFLIGHT", "status": "PASS", "detail": "PREFLIGHT_NEVER_RUNS_RUNTIME_A74_ALL_NOT_RUN"})
    manifest_path = manifest.get("_manifest_path_for_preflight")
    manifest_bytes = manifest.get("_manifest_bytes_for_preflight")
    manifest_sha = manifest.get("_manifest_sha256_for_preflight")
    if not all(isinstance(manifest_bytes, int) and isinstance(manifest_sha, str) for _ in [0]):
        raise DeliveryRejected("PREFLIGHT_INTERNAL_MANIFEST_IDENTITY_MISSING")
    if abi_complete and adapter_bound:
        status_value = "READY_FOR_A_ONLY"
    else:
        status_value = "PREFLIGHT_AUTOMATED_PASS_STATIC_ABI_AND_ADAPTER_PENDING"
    finished = utc_now()
    preflight_id = "preflight-" + candidate["commit"][:12] + "-" + manifest_sha[:12]
    record = {
        "kind": "QA_M7_V21_RUNTIME_CANDIDATE_PREFLIGHT", "schema_version": "1.0",
        "preflight_id": preflight_id, "started_at": manifest.get("_started_at", finished), "finished_at": finished,
        "status": status_value, "result_scope": "PREFLIGHT_ONLY_NO_RUNTIME_TESTS_NO_A74_RESULTS",
        "runtime_execution_performed": False,
        "manifest": {"path": str(manifest.get("_manifest_relpath_for_preflight", "delivery-manifest.json")), "bytes": manifest_bytes, "sha256": manifest_sha},
        "freeze": {
            "contract_id": FREEZE_CONTRACT_ID, "schema_version": FREEZE_SCHEMA_VERSION,
            "commit": FREEZE_COMMIT, "tree": FREEZE_TREE, "tag_ref": FREEZE_TAG_REF, "tag_object": FREEZE_TAG_OBJECT,
            "raw_live_projection_sha256": manifest["freeze"]["raw_live_projection_sha256"],
            "reviewed_normalized_projection_sha256": manifest["freeze"]["reviewed_normalized_projection_sha256"],
        },
        "candidate": {
            "commit": commit, "tree": candidate["tree"], "branch": branch, "parent_commits": candidate["parent_commits"],
            "raw_tar_sha256": manifest["archives"]["raw_tar"]["sha256"],
            "prefixed_tar_sha256": manifest["archives"]["prefixed_tar"]["sha256"],
            "git_zip_sha256": manifest["archives"]["git_zip"]["sha256"],
        },
        "checks": checks, "archive_verification": archive_verification, "abi_review": abi_review,
        "qa_only_adapter_binding": {
            "status": "BOUND" if adapter_bound else "NOT_BOUND",
            "binding_kind": "QA_ONLY_REAL_SUBPROCESS_ADAPTER_NO_PRODUCTION_SEAM",
            "adapter_spec": adapter_spec if adapter_bound else None,
            "candidate_commit": commit, "candidate_tree": candidate["tree"], "manifest_sha256": manifest_sha,
        },
        "current_a74": {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0},
        "claims": {"all_93_pass_claimed": False, "full_runtime_gate_satisfied": False, "product_pass": False, "h0_pass": False, "release_pass": False, "certification_pass": False, "api37_pass": False, "independent_qa_signed": False},
    }
    record_errors = _schema_errors(record, PREFLIGHT_SCHEMA_PATH)
    if record_errors:
        raise DeliveryRejected("PREFLIGHT_RECORD_SCHEMA_INVALID:" + ",".join(record_errors[:8]))
    return record


def preflight_manifest(
    manifest_path: str | Path,
    repo_root: str | Path,
    *,
    delivery_root: str | Path | None = None,
    output_path: str | Path | None = None,
    reviewer: dict[str, Any] | None = None,
    adapter_spec: str | None = None,
) -> dict[str, Any]:
    """Validate and independently preflight an exact runtime delivery. Never runs runtime."""
    manifest_file = Path(manifest_path).resolve()
    repo = Path(repo_root).resolve()
    delivery = Path(delivery_root).resolve() if delivery_root is not None else repo
    started = utc_now()
    manifest, manifest_bytes, manifest_sha = load_manifest(manifest_file)
    manifest["_manifest_bytes_for_preflight"] = manifest_bytes
    manifest["_manifest_sha256_for_preflight"] = manifest_sha
    manifest["_started_at"] = started
    try:
        manifest["_manifest_relpath_for_preflight"] = manifest_file.relative_to(delivery).as_posix()
    except ValueError:
        manifest["_manifest_relpath_for_preflight"] = manifest_file.name
    record = _verify_manifest_against_git(manifest, repo, delivery, reviewer, adapter_spec)
    # Remove internal temporary markers (they were never returned in record).
    if output_path is not None:
        target = Path(output_path).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        temp_target = target.with_name("." + target.name + ".tmp")
        temp_target.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        temp_target.replace(target)
    return record


def validate_preflight_record(record: object, manifest: dict[str, Any] | None = None) -> list[str]:
    errors = _schema_errors(record, PREFLIGHT_SCHEMA_PATH)
    if type(record) is not dict:
        return errors
    checks = record.get("checks") if type(record.get("checks")) is list else []
    ids = [c.get("id") for c in checks if type(c) is dict]
    if len(ids) != len(set(ids)) or set(ids) != REQUIRED_PREFLIGHT_CHECKS:
        errors.append("PREFLIGHT_CHECK_SET_NOT_EXACT")
    if any(type(c) is dict and c.get("status") == "FAIL" for c in checks):
        errors.append("PREFLIGHT_CONTAINS_FAIL")
    status = record.get("status")
    if status == "READY_FOR_A_ONLY":
        if any(type(c) is not dict or c.get("status") != "PASS" for c in checks):
            errors.append("READY_PREFLIGHT_REQUIRES_ALL_CHECKS_PASS")
        abi = record.get("abi_review") if type(record.get("abi_review")) is dict else {}
        binding = record.get("qa_only_adapter_binding") if type(record.get("qa_only_adapter_binding")) is dict else {}
        if abi.get("status") != "PASS" or binding.get("status") != "BOUND" or not binding.get("adapter_spec"):
            errors.append("READY_PREFLIGHT_REQUIRES_ABI_REVIEW_PASS_AND_ADAPTER_BOUND")
        if binding.get("candidate_commit") != record["candidate"]["commit"] or binding.get("manifest_sha256") != record["manifest"]["sha256"]:
            errors.append("PREFLIGHT_ADAPTER_BINDING_IDENTITY_MISMATCH")
    if manifest is not None:
        if record["candidate"]["commit"] != manifest.get("candidate", {}).get("commit") or record["candidate"]["tree"] != manifest.get("candidate", {}).get("tree"):
            errors.append("PREFLIGHT_CANDIDATE_DISAGREES_WITH_MANIFEST")
    if record.get("runtime_execution_performed") is not False or record.get("current_a74") != {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}:
        errors.append("PREFLIGHT_MUST_NOT_RUN_OR_COUNT_A74")
    return sorted(set(errors))
