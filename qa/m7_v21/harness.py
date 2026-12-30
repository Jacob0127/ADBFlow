"""Executable QA harness for the frozen AdbFlow M7 v2.1 runtime matrix.

Preparation runs never claim runtime coverage: without a bound adapter every
product case is NOT_RUN or BLOCKED. Self-tests and Windows capability probes use
separate scopes and can never be summed into a product result.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import oracle
from .runtime_adapter import InvocationContext, RuntimeSeamUnavailable, UnboundRuntimeAdapter

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parents[1]
MATRIX_PATH = PACKAGE_ROOT / "matrix.json"
EVIDENCE_SCHEMA_PATH = PACKAGE_ROOT / "evidence.schema.json"
AUTHORITY_COMMIT = oracle.AUTHORITY_COMMIT
AUTHORITY_TREE = oracle.AUTHORITY_TREE
HARNESS_BASELINE_COMMIT = "1176b6ac0db521dc754bdfe45c8f866a0a01114b"
SENSITIVE_EVIDENCE_KEYS = {
    "canonical_device_key",
    "canonical_device_key_internal",
    "raw_serial",
    "k_install",
    "authority_map_key",
    "key_commitment",
    "commitment_hex",
}
WINDOWS_PATH_RE = re.compile(r"(?i)(?:[a-z]:[\\/]|\\\\[^\\\s]+\\[^\\\s]+)[^\s\"']+")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def harness_source_sha256() -> str:
    digest = hashlib.sha256()
    for path in sorted(PACKAGE_ROOT.rglob("*")):
        if not path.is_file() or path.suffix not in {".py", ".json", ".md"}:
            continue
        if any(part.startswith(".") for part in path.relative_to(PACKAGE_ROOT).parts):
            continue
        if "__pycache__" in path.parts or "evidence" in path.parts:
            continue
        relative = path.relative_to(PACKAGE_ROOT).as_posix()
        data = path.read_bytes()
        digest.update(relative.encode("utf-8") + b"\0" + len(data).to_bytes(8, "big") + data)
    return digest.hexdigest()


def sealed_command(argv: list[str]) -> list[str]:
    result: list[str] = []
    for item in argv:
        if item.startswith(str(REPO_ROOT)) or re.match(r"^[A-Za-z]:[\\/]", item):
            result.append("<PATH>")
        else:
            result.append(item)
    return result


def sanitize(value: object, *, depth: int = 0) -> object:
    if depth > 24:
        return {"truncated": True, "reason": "DEPTH_LIMIT"}
    if value is None or type(value) in {bool, int, float}:
        return value
    if type(value) is bytes:
        return {"redacted_bytes": True, "length": len(value), "sha256": hashlib.sha256(value).hexdigest()}
    if type(value) is str:
        text = WINDOWS_PATH_RE.sub("<HOST_PATH_REDACTED>", value)
        if len(text) > 2048:
            return {"truncated_text": True, "length": len(text), "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}
        return text
    if type(value) is list or type(value) is tuple:
        return [sanitize(item, depth=depth + 1) for item in value[:256]]
    if type(value) is dict:
        output: dict[str, object] = {}
        for raw_key, child in list(value.items())[:256]:
            key = str(raw_key)
            if key.lower() in SENSITIVE_EVIDENCE_KEYS:
                output[key] = {"redacted": True}
            elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", key):
                output[key] = sanitize(child, depth=depth + 1)
            else:
                output["<untrusted_key>"] = sanitize(child, depth=depth + 1)
        return output
    return {"unsupported_evidence_type": type(value).__name__}


def load_matrix() -> dict[str, Any]:
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    if matrix.get("test_count") != len(matrix.get("cases", [])):
        raise ValueError("MATRIX_COUNT_MISMATCH")
    if len({case["id"] for case in matrix["cases"]}) != len(matrix["cases"]):
        raise ValueError("MATRIX_DUPLICATE_TEST_ID")
    return matrix


def load_adapter(specification: str | None):
    if not specification:
        return UnboundRuntimeAdapter()
    if not re.fullmatch(r"qa\.m7_v21\.adapters\.[a-z0-9_]+:[A-Za-z_][A-Za-z0-9_]*", specification):
        raise ValueError("ADAPTER_SPEC_MUST_BE_QA_OWNED_MODULE_FACTORY")
    module_name, factory_name = specification.split(":", 1)
    module = importlib.import_module(module_name)
    factory = getattr(module, factory_name)
    adapter = factory()
    if not hasattr(adapter, "describe") or not hasattr(adapter, "invoke"):
        raise ValueError("ADAPTER_PROTOCOL_INVALID")
    return adapter


def result_record(
    *,
    test_id: str,
    candidate_sha: str | None,
    candidate_tree: str | None,
    harness_sha: str,
    command: list[str],
    seed: str,
    rc: int | None,
    status: str,
    scope: str,
    expected: str,
    actual: object,
    duration_ms: int,
    domain: str,
    priority: str,
    fixture_id: str,
    temp_root_label: str,
    resource_profile: str | None = None,
) -> dict[str, Any]:
    return {
        "test_id": test_id,
        "candidate_sha": candidate_sha,
        "candidate_tree": candidate_tree,
        "harness_sha": harness_sha,
        "command": command,
        "seed": seed,
        "rc": rc,
        "status": status,
        "scope": scope,
        "expected": expected,
        "actual": sanitize(actual),
        "evidence": sanitize(actual),
        "duration_ms": duration_ms,
        "domain": domain,
        "priority": priority,
        "fixture_id": fixture_id,
        "temp_root_label": temp_root_label,
        "resource_profile": resource_profile,
    }


def _safe_cleanup_fake_root(path: Path, parent: Path) -> bool:
    try:
        resolved = path.resolve()
        resolved_parent = parent.resolve()
        if not resolved.is_relative_to(resolved_parent) or resolved == resolved_parent:
            return False
        if not resolved.name.startswith("m7qa-runtime-"):
            return False
        shutil.rmtree(resolved)
        return not resolved.exists()
    except OSError:
        return False


def run_runtime(args: argparse.Namespace, matrix: dict[str, Any], harness_sha: str) -> tuple[dict[str, Any], int]:
    selected = matrix["cases"]
    if args.test:
        wanted = set(args.test)
        unknown = wanted - {case["id"] for case in selected}
        if unknown:
            raise ValueError("UNKNOWN_TEST_ID")
        selected = [case for case in selected if case["id"] in wanted]
    adapter = load_adapter(args.adapter)
    info = adapter.describe()
    bound = not isinstance(adapter, UnboundRuntimeAdapter)

    candidate_root: Path | None = None
    temp_parent: Path | None = None
    if bound:
        if not args.candidate_root or not args.candidate_sha or not args.candidate_tree or not args.temp_root:
            raise ValueError("BOUND_ADAPTER_REQUIRES_CANDIDATE_ROOT_SHA_TREE_TEMP_ROOT")
        if not re.fullmatch(r"[0-9a-f]{40}", args.candidate_sha) or not re.fullmatch(r"[0-9a-f]{40}", args.candidate_tree):
            raise ValueError("CANDIDATE_SHA_TREE_MUST_BE_FULL40_LOWERCASE")
        candidate_root = Path(args.candidate_root).resolve()
        temp_parent = Path(args.temp_root).resolve()
        if not candidate_root.is_dir() or not temp_parent.is_dir():
            raise ValueError("CANDIDATE_OR_TEMP_ROOT_MISSING")
        if candidate_root == temp_parent or candidate_root.is_relative_to(temp_parent) or temp_parent.is_relative_to(candidate_root):
            raise ValueError("CANDIDATE_AND_TEMP_ROOT_MUST_BE_SEPARATE")
        if temp_parent.is_symlink() or (hasattr(temp_parent, "is_junction") and temp_parent.is_junction()):
            raise ValueError("TEMP_PARENT_MUST_NOT_BE_LINK_OR_REPARSE")
        if info.get("candidate_sha") != args.candidate_sha or info.get("candidate_tree") != args.candidate_tree:
            raise ValueError("ADAPTER_CANDIDATE_IDENTITY_MISMATCH")
        if args.output:
            output_target = Path(args.output).resolve()
            if output_target.is_relative_to(candidate_root) or output_target.is_relative_to(temp_parent):
                raise ValueError("OUTPUT_MUST_NOT_BE_IN_CANDIDATE_OR_TEMP_ROOT")
    elif any([args.candidate_sha, args.candidate_tree]):
        raise ValueError("UNBOUND_ADAPTER_CANNOT_ASSERT_CANDIDATE_IDENTITY")

    resource_configuration = None
    resource_configuration_sanitized = None
    if args.resource_config:
        if not bound:
            raise ValueError("RESOURCE_CONFIG_REQUIRES_BOUND_EXACT_CANDIDATE_ADAPTER")
        from .resource_config import load_resource_config, sanitize_resource_config
        resource_configuration = load_resource_config(args.resource_config, expected_candidate_sha=args.candidate_sha, expected_candidate_tree=args.candidate_tree)
        resource_configuration_sanitized = sanitize_resource_config(resource_configuration)

    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{os.getpid()}"
    results: list[dict[str, Any]] = []
    started = utc_now()
    for case in selected:
        per_start = time.monotonic()
        seed = hashlib.sha256((args.seed + "\0" + case["id"]).encode("utf-8")).hexdigest()[:24]
        command = ["py", "-3.14", "-m", "qa.m7_v21.harness", "--mode", "runtime", "--test", case["id"], "--seed", args.seed]
        if not bound:
            status = case["current_status"]
            rc = None
            actual = {"reason": case["current_reason"], "runtime_process_invoked": False, "product_runtime_pass": False}
        else:
            selected_resource = None
            supported = set(info.get("supported_seams", []))
            missing = sorted(set(case["required_runtime_seams"]) - supported)
            if missing:
                status, rc = "BLOCKED", None
                actual = {"reason": "ADAPTER_CAPABILITY_NOT_BOUND", "missing": missing, "runtime_process_invoked": False}
            else:
                from .resource_config import PROFILE_TEST_MAP, profile_for_test
                selected_resource = profile_for_test(case["id"], resource_configuration) if resource_configuration else None
                if case["id"] in PROFILE_TEST_MAP and selected_resource is None:
                    status, rc = "BLOCKED", None
                    actual = {"reason": "NEEDS_EXPLICIT_ITEM183_RESOURCE_CONFIG_PROFILE", "required_profile": PROFILE_TEST_MAP[case["id"]], "runtime_process_invoked": False, "resource_authorization_is_not_product_pass": True}
                    duration = int((time.monotonic() - per_start) * 1000)
                    results.append(result_record(test_id=case["id"], candidate_sha=args.candidate_sha, candidate_tree=args.candidate_tree, harness_sha=harness_sha, command=command, seed=seed, rc=rc, status=status, scope="RUNTIME_FAKE_ROOT_CANDIDATE", expected=case["expected_safe_result"], actual=actual, duration_ms=duration, domain=case["domain"], priority=case["priority"], fixture_id=case["synthetic_fixture"].split("：", 1)[0].split(":", 1)[0][:96], temp_root_label="NOT_CREATED_RESOURCE_PROFILE_MISSING", resource_profile=PROFILE_TEST_MAP[case["id"]]))
                    if args.fail_fast and status == "FAIL":
                        break
                    continue
                fake_root = Path(tempfile.mkdtemp(prefix="m7qa-runtime-", dir=temp_parent))
                context = InvocationContext(
                    run_id=run_id,
                    test_case=case,
                    fake_root=fake_root,
                    candidate_root=candidate_root,
                    candidate_sha=args.candidate_sha,
                    candidate_tree=args.candidate_tree,
                    seed=seed,
                    command_sha256=hashlib.sha256(json.dumps(command).encode("utf-8")).hexdigest(),
                    resource_profile=selected_resource,
                )
                try:
                    returned = adapter.invoke(context)
                except RuntimeSeamUnavailable as exc:
                    status, rc = "NOT_RUN", None
                    actual = {"reason": exc.code, "runtime_process_invoked": False}
                except Exception as exc:
                    status, rc = "FAIL", 1
                    actual = {"reason": "ADAPTER_EXCEPTION", "exception_type": type(exc).__name__}
                else:
                    status = returned.get("status") if type(returned) is dict else "FAIL"
                    rc = returned.get("rc") if type(returned) is dict and type(returned.get("rc")) is int else None
                    actual = returned.get("actual", {}) if type(returned) is dict else {"reason": "ADAPTER_RETURN_INVALID"}
                    if status not in {"PASS", "FAIL", "BLOCKED", "NOT_RUN"}:
                        status, rc = "FAIL", 1
                        actual = {"reason": "ADAPTER_STATUS_INVALID"}
                    if status == "PASS":
                        attestation = returned.get("attestation") if type(returned) is dict else None
                        if (
                            type(attestation) is not dict
                            or attestation.get("candidate_invoked") is not True
                            or attestation.get("executed_candidate_sha") != args.candidate_sha
                            or attestation.get("executed_candidate_tree") != args.candidate_tree
                            or type(attestation.get("candidate_rc")) is not int
                            or attestation.get("candidate_rc") != rc
                        ):
                            status, rc = "FAIL", 1
                            actual = {"reason": "ADAPTER_PASS_ATTESTATION_INCOMPLETE"}
                    if returned.get("command"):
                        command = [sanitize(str(part)) for part in returned["command"][:64]]
                finally:
                    cleaned = _safe_cleanup_fake_root(fake_root, temp_parent)
                if not cleaned:
                    status, rc = "FAIL", 1
                    actual = {"reason": "FAKE_ROOT_CLEANUP_FAILED", "prior_actual": actual}
        duration = int((time.monotonic() - per_start) * 1000)
        record = result_record(
            test_id=case["id"],
            candidate_sha=args.candidate_sha,
            candidate_tree=args.candidate_tree,
            harness_sha=harness_sha,
            command=command,
            seed=seed,
            rc=rc,
            status=status,
            scope="RUNTIME_FAKE_ROOT_CANDIDATE",
            expected=case["expected_safe_result"],
            actual=actual,
            duration_ms=duration,
            domain=case["domain"],
            priority=case["priority"],
            fixture_id=case["synthetic_fixture"].split("：", 1)[0].split(":", 1)[0][:96],
            temp_root_label="QA_OWNED_OS_TEMP/m7qa-runtime-<unique>" if bound else "NOT_CREATED_UNBOUND_SEAM",
            resource_profile=(selected_resource or {}).get("name") if bound else None,
        )
        results.append(record)
        if args.fail_fast and status == "FAIL":
            break

    counts = {name: sum(item["status"] == name for item in results) for name in ("PASS", "FAIL", "BLOCKED", "NOT_RUN")}
    if counts["FAIL"]:
        exit_code = 1
    elif counts["BLOCKED"]:
        exit_code = 2
    elif counts["NOT_RUN"]:
        exit_code = 3
    else:
        exit_code = 0
    report = {
        "schema_version": "1.0",
        "kind": "m7_v21_harness_report",
        "scope": "RUNTIME_FAKE_ROOT_CANDIDATE",
        "started_at": started,
        "finished_at": utc_now(),
        "harness_sha": harness_sha,
        "harness_baseline_commit": HARNESS_BASELINE_COMMIT,
        "command": sealed_command(sys.argv),
        "seed": args.seed,
        "authority": {"contract_id": oracle.CONTRACT_ID, "schema_version": oracle.SCHEMA_VERSION, "commit": AUTHORITY_COMMIT, "tree": AUTHORITY_TREE},
        "candidate": {"sha": args.candidate_sha, "tree": args.candidate_tree, "adapter": info, "parent_commit": "5b650c9122ea00ec695f8596ef7fb967d375467a", "archive_sha256": "22a12beb1cc4e1f84cec597b72e71ab7366cc8bbead22b4b8c34703e473b7d02", "archive_bytes": 2744320},
        "resource_config": resource_configuration_sanitized,
        "scope_boundary": "Only an authorized synthetic fake-root against the exact candidate can contribute to RUNTIME_FAKE_ROOT_CANDIDATE results.",
        "product_runtime_pass": False,
        "counts": counts,
        "exit_code": exit_code,
        "results": results,
    }
    return report, exit_code


def run_selftest_mode(args: argparse.Namespace, harness_sha: str) -> tuple[dict[str, Any], int]:
    completed = subprocess.run(
        [sys.executable, "-m", "qa.m7_v21.selftest"],
        cwd=REPO_ROOT,
        capture_output=True,
        timeout=120,
        check=False,
    )
    raw = json.loads(completed.stdout.decode("utf-8"))
    command = ["py", "-3.14", "-m", "qa.m7_v21.selftest"]
    results = []
    for item in raw["results"]:
        results.append(
            result_record(
                test_id=item["test_id"],
                candidate_sha=None,
                candidate_tree=None,
                harness_sha=harness_sha,
                command=command,
                seed=args.seed,
                rc=0 if item["status"] == "PASS" else 1,
                status=item["status"],
                scope="HARNESS_SELF_TEST",
                expected="Independent oracle matches vector or rejects mutation",
                actual={"detail": item["detail"], "implementation_touched": False},
                duration_ms=0,
                domain="SELF",
                priority="P0",
                fixture_id="QA_ORACLE_AND_MUTATION_SELFTEST",
                temp_root_label="NOT_CREATED_SELFTEST",
            )
        )
    counts = {name: sum(item["status"] == name for item in results) for name in ("PASS", "FAIL", "BLOCKED", "NOT_RUN")}
    exit_code = 0 if completed.returncode == 0 and counts["FAIL"] == 0 else 1
    report = {
        "schema_version": "1.0",
        "kind": "m7_v21_harness_report",
        "scope": "HARNESS_SELF_TEST",
        "started_at": utc_now(),
        "finished_at": utc_now(),
        "harness_sha": harness_sha,
        "harness_baseline_commit": HARNESS_BASELINE_COMMIT,
        "command": sealed_command(sys.argv),
        "seed": args.seed,
        "authority": {"contract_id": oracle.CONTRACT_ID, "schema_version": oracle.SCHEMA_VERSION, "commit": AUTHORITY_COMMIT, "tree": AUTHORITY_TREE},
        "candidate": {"sha": None, "tree": None, "adapter": None},
        "scope_boundary": "Oracle, mutation and harness self-test only; no candidate implementation was imported or executed.",
        "product_runtime_pass": False,
        "counts": counts,
        "exit_code": exit_code,
        "results": results,
    }
    return report, exit_code


def run_preflight_mode(args: argparse.Namespace, harness_sha: str) -> tuple[dict[str, Any], int]:
    if not args.temp_root:
        raise ValueError("PREFLIGHT_REQUIRES_TEMP_ROOT")
    from .windows_fs import probe_windows_capabilities

    raw = probe_windows_capabilities(Path(args.temp_root))
    results = []
    for check in raw["checks"]:
        status = check["status"]
        rc = 0 if status == "PASS" else (2 if status == "BLOCKED" else 1)
        actual = {key: value for key, value in check.items() if key not in {"test_id", "scope", "status"}}
        results.append(
            result_record(
                test_id=check["test_id"],
                candidate_sha=None,
                candidate_tree=None,
                harness_sha=harness_sha,
                command=["py", "-3.14", "-m", "qa.m7_v21.harness", "--mode", "preflight"],
                seed=args.seed,
                rc=rc,
                status=status,
                scope="HARNESS_ENVIRONMENT_PREFLIGHT",
                expected="Local QA-owned Windows filesystem capability is observable or explicitly BLOCKED",
                actual=actual,
                duration_ms=0,
                domain="ENV",
                priority="P0",
                fixture_id="QA_WINDOWS_CAPABILITY_PREFLIGHT",
                temp_root_label="QA_OWNED_EPHEMERAL_ROOT",
            )
        )
    counts = {name: sum(item["status"] == name for item in results) for name in ("PASS", "FAIL", "BLOCKED", "NOT_RUN")}
    exit_code = 0 if counts["FAIL"] == 0 and raw["cleanup"]["succeeded"] else 1
    report = {
        "schema_version": "1.0",
        "kind": "m7_v21_harness_report",
        "scope": "HARNESS_ENVIRONMENT_PREFLIGHT",
        "started_at": utc_now(),
        "finished_at": utc_now(),
        "harness_sha": harness_sha,
        "harness_baseline_commit": HARNESS_BASELINE_COMMIT,
        "command": sealed_command(sys.argv),
        "seed": args.seed,
        "authority": {"contract_id": oracle.CONTRACT_ID, "schema_version": oracle.SCHEMA_VERSION, "commit": AUTHORITY_COMMIT, "tree": AUTHORITY_TREE},
        "candidate": {"sha": None, "tree": None, "adapter": None},
        "scope_boundary": "Windows capability discovery on a unique QA-owned temporary root; no product runtime verdict.",
        "product_runtime_pass": False,
        "cleanup": raw["cleanup"],
        "limitations": raw["limitations"],
        "counts": counts,
        "exit_code": exit_code,
        "results": results,
    }
    return report, exit_code


def write_report(report: dict[str, Any], output: str | None) -> Path | None:
    schema = json.loads(EVIDENCE_SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = oracle.schema_errors(report, schema, schema)
    if errors:
        raise ValueError("EVIDENCE_SCHEMA_INVALID:" + ",".join(code for code, _ in errors[:8]))
    if not output:
        return None
    target = Path(output).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd, temp_name = tempfile.mkstemp(prefix=".m7qa-report-", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
    return target


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AdbFlow M7 v2.1 independent runtime QA harness")
    parser.add_argument("--mode", choices=("runtime", "selftest", "preflight"), default="runtime")
    parser.add_argument("--candidate-root")
    parser.add_argument("--candidate-sha")
    parser.add_argument("--candidate-tree")
    parser.add_argument("--temp-root")
    parser.add_argument("--output")
    parser.add_argument("--test", action="append", default=[], help="Exact matrix test ID; repeat for multiple IDs")
    parser.add_argument("--fail-fast", action="store_true")
    parser.add_argument("--seed", default="m7-v21-item178-preparation")
    parser.add_argument("--adapter", help="qa.m7_v21.adapters.module:factory")
    parser.add_argument("--resource-config", help="Explicit Item183 RESOURCE_READY config for D-FS-004/F-DUR-008/F-DUR-011")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    harness_sha = harness_source_sha256()
    try:
        if args.mode == "selftest":
            report, exit_code = run_selftest_mode(args, harness_sha)
        elif args.mode == "preflight":
            report, exit_code = run_preflight_mode(args, harness_sha)
        else:
            report, exit_code = run_runtime(args, load_matrix(), harness_sha)
        target = write_report(report, args.output)
        summary = {"kind": report["kind"], "scope": report["scope"], "counts": report["counts"], "exit_code": exit_code, "output": str(target.name) if target else None}
        print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
        return exit_code
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": sanitize(str(exc)), "exit_code": 4}, ensure_ascii=False, sort_keys=True))
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
