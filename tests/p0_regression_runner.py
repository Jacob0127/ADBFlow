"""Collect P0 red regressions without aborting at the first failure.

Each case runs in a fresh Python process with production imports taken from the
read-only candidate checkout and tests taken from this test-only checkout.
Runtime state, fake-ADB fixtures, markers, bytecode prefixes, and temporary
logs are directed to one external system temporary directory and discarded.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any


TEST_ROOT = Path(__file__).resolve().parent.parent
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

from tests.p0_manifest import BASELINE_CASES, HARNESS_CASES, TIER_PENDING, VERIFIED_1DF_CASES  # noqa: E402
from tests.p0_pending_specs import PENDING_SPECS  # noqa: E402


def _git_value(root: Path, *args: str) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=8, check=False, text=True, encoding="utf-8", errors="replace",
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return completed.stdout.strip() if completed.returncode == 0 else None


def _candidate_summary(root: Path) -> dict[str, Any]:
    source_status = _git_value(root, "status", "--porcelain", "--", "src/adbflow")
    source_matches = _git_value(root, "diff", "--quiet", "HEAD", "--", "src/adbflow")
    return {
        "label": "read-only candidate checkout (absolute path omitted)",
        "commit": _git_value(root, "rev-parse", "HEAD") or "UNVERSIONED_COPY",
        "branch": _git_value(root, "branch", "--show-current") or "DETACHED_OR_UNVERSIONED",
        "clean": _git_value(root, "status", "--porcelain") == "",
        "production_src_last_commit": _git_value(root, "log", "-1", "--format=%H", "--", "src/adbflow") or "UNVERSIONED_COPY",
        "production_src_matches_checkout_head": source_matches == "",
        "production_src_worktree_clean": source_status == "",
        "source_origin": "candidate/src",
    }


def _oracle_summary() -> dict[str, Any]:
    return {
        "label": "P0 tests/harness checkout",
        "commit": _git_value(TEST_ROOT, "rev-parse", "HEAD") or "UNVERSIONED",
        "branch": _git_value(TEST_ROOT, "branch", "--show-current") or "DETACHED",
        "clean": _git_value(TEST_ROOT, "status", "--porcelain") == "",
        "source_origin": "tests and harness remain from test branch",
    }


def _validate_candidate(root: Path) -> Path:
    candidate = root.resolve(strict=True)
    required = candidate / "src" / "adbflow" / "contract_v1.json"
    if not required.is_file():
        raise FileNotFoundError("candidate checkout lacks src/adbflow/contract_v1.json")
    return candidate


def _sanitize(text: str, *, namespace: dict[str, str]) -> str:
    value = text.replace("\r", " ").replace("\n", " ")
    for raw, replacement in namespace.items():
        if raw:
            value = value.replace(raw, replacement)
            value = value.replace(raw.replace("\\", "/"), replacement)
    return value[:1600]


def _worker_main(args: list[str]) -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--_worker", required=True)
    parser.add_argument("--result-file", required=True)
    parser.add_argument("--candidate-root", required=True)
    parsed = parser.parse_args(args)
    candidate = _validate_candidate(Path(parsed.candidate_root))
    sys.path.insert(0, str(TEST_ROOT))
    sys.path.insert(0, str(candidate / "src"))

    import unittest

    result = unittest.TestResult()
    suite = unittest.TestLoader().loadTestsFromName(parsed._worker)
    started = time.monotonic()
    suite.run(result)
    elapsed_ms = round((time.monotonic() - started) * 1000, 3)
    status = "passed" if result.wasSuccessful() and result.testsRun == 1 else "failed" if result.failures and not result.errors else "errored"
    messages: list[str] = []
    if result.failures:
        for test, traceback_text in result.failures:
            last = traceback_text.strip().splitlines()[-1] if traceback_text.strip() else ""
            messages.append(f"{getattr(test, '_testMethodName', 'unknown')}: {last}")
    if result.errors:
        for test, traceback_text in result.errors:
            last = traceback_text.strip().splitlines()[-1] if traceback_text.strip() else ""
            messages.append(f"{getattr(test, '_testMethodName', 'unknown')}: {last}")
    if result.testsRun == 0:
        status = "errored"
        messages.append("no tests loaded")
    namespace = {
        str(candidate): "<candidate>", str(TEST_ROOT): "<test-oracle>",
        os.environ.get("TEMP", ""): "<external-temp>", os.environ.get("TMP", ""): "<external-temp>",
    }
    payload = {
        "test_id": parsed._worker, "status": status, "tests_run": result.testsRun,
        "elapsed_ms": elapsed_ms, "failure_messages": [_sanitize(item, namespace=namespace) for item in messages],
    }
    Path(parsed.result_file).write_text(json.dumps(payload, ensure_ascii=True, sort_keys=True), encoding="ascii")
    return 0 if status == "passed" else 1 if status == "failed" else 2


def _run_one(entry: dict[str, Any], candidate: Path, session: Path, ordinal: int, *, expect_baseline_green: bool) -> dict[str, Any]:
    work = session / f"case-{ordinal:03d}"
    work.mkdir(parents=True)
    temp = work / "tmp"
    cache = work / "pycache"
    temp.mkdir()
    cache.mkdir()
    result_file = work / "worker-result.json"
    observation_file = work / "observation.json"
    env = os.environ.copy()
    env.update({
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": str(cache),
        "TEMP": str(temp), "TMP": str(temp), "TMPDIR": str(temp),
        "PYTHONPATH": str(candidate / "src") + os.pathsep + str(TEST_ROOT),
        "ADBFLOW_P0_OBSERVATION_FILE": str(observation_file),
    })
    command = [sys.executable, "-B", str(Path(__file__).resolve()), "--_worker", entry["id"], "--result-file", str(result_file), "--candidate-root", str(candidate)]
    started = time.monotonic()
    exit_code = -1
    status = "errored"
    failure_messages: list[str] = []
    try:
        completed = subprocess.run(command, cwd=str(work), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=False)
        exit_code = completed.returncode
        worker = json.loads(result_file.read_text(encoding="ascii"))
        status = str(worker["status"])
        failure_messages = [str(item) for item in worker.get("failure_messages", [])]
    except subprocess.TimeoutExpired:
        failure_messages = ["worker timed out after 60 seconds"]
    except Exception as exc:
        failure_messages = [f"worker result unavailable: {type(exc).__name__}"]
    elapsed_ms = round((time.monotonic() - started) * 1000, 3)
    actual: dict[str, Any] = {}
    if observation_file.is_file():
        try:
            observed = json.loads(observation_file.read_text(encoding="ascii"))
            if observed.get("test_id") == entry["id"] and isinstance(observed.get("actual"), dict):
                actual = observed["actual"]
        except (OSError, ValueError):
            actual = {}
    expected = "PASS" if expect_baseline_green and entry["kind"] == "baseline_red" else entry["expected"]
    if expected == "PASS":
        outcome = "PASS" if status == "passed" else "FAILED_EXPECTED_GREEN" if status == "failed" else "COLLECTION_ERROR"
    else:
        outcome = "RED" if status == "failed" else "UNEXPECTED_PASS" if status == "passed" else "COLLECTION_ERROR"
    return {
        **entry, "expected": expected, "worker_status": status, "exit_code": exit_code, "outcome": outcome,
        "duration_ms": elapsed_ms, "actual": actual, "failure_summary": failure_messages[:2],
    }


def _compact_actual(actual: dict[str, Any]) -> str:
    if not actual:
        return "{}"
    preferred = ("state", "rc", "reason", "write_dispatched", "observed_transition", "verified", "verified_scope", "next_action", "mutation_count", "pending_exists", "pending_phase", "history_resolutions", "guide_reason", "verify_reason")
    selected = {key: actual[key] for key in preferred if key in actual}
    selected.update({key: value for key, value in actual.items() if key not in selected})
    return json.dumps(selected, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    baseline_column = "修复后基线 PASS" if payload["mode"] == "post_fix_green" else "预期 RED 已实跑"
    lines = [
        "# AdbFlow P0 离线红回归收集报告", "",
        f"- 生成时间：`{payload['generated_at']}`",
        f"- Candidate checkout HEAD：`{payload['candidate']['commit']}` / `{payload['candidate']['branch']}`（绝对路径省略）",
        f"- 生产源基线（candidate `src/` 最后提交，来源只读）：`{payload['candidate']['production_src_last_commit']}`；src 与 checkout HEAD 一致：`{payload['candidate']['production_src_matches_checkout_head']}`",
        f"- Test oracle：`{payload['test_oracle']['commit']}` / `{payload['test_oracle']['branch']}`",
        "- 环境：合成假 ADB/进程夹具；无真实 ADB、设备、凭据、网络；临时状态全部在仓库外系统临时目录。",
        "- 分档：`BASELINE_EXISTING` 是可复现安全违规；`PENDING_CONTRACT_DECISION` 是未批准提案，不计通过。", "",
        "## 收集摘要", "",
        f"| Harness PASS | 绿控制 PASS | {baseline_column} | 非预期/收集错误 | PENDING SPEC_ONLY | Collection complete | Exit |",
        "|---:|---:|---:|---:|---:|---|---:|",
        f"| {summary['harness_passed']}/{summary['harness_total']} | {summary['controls_passed']}/{summary['controls_total']} | {summary['baseline_cases_satisfied']}/{summary['baseline_cases_total']} | {summary['unexpected_or_error']} | {summary['pending_spec_count']} | {summary['complete']} | {payload['exit_code']} |",
        "",
        "红收集模式下 `RED` 的逐用例子进程退出码非零，runner 收齐所有预期红项；`--expect-baseline-green` 用于新候选修复后复跑，基线用例必须真实 PASS。任何未达到当前模式期望的用例或收集错误都会使 runner 非零退出。", "",
        "## 用例与证据映射", "",
        "| 测试 ID | 分档 / CR | Item | 预期 | 实际结果 | 子进程 rc / ms | 观测摘要 |",
        "|---|---|---|---|---|---|---|",
    ]
    for item in payload["cases"]:
        items = ", ".join(item.get("items", [])) or "-"
        lines.append(f"| `{item['id']}` | `{item['tier']}` / `{item.get('cr', '-')}` | {items} | {item['expected']} → {item['outcome']} | {item['worker_status']} | {item['exit_code']} / {item['duration_ms']} | `{_compact_actual(item.get('actual', {}))}` |")
    lines.extend(["", "## 未激活提案（不计作已实现或通过）", ""])
    if payload.get("pending_specs"):
        lines.extend(["| 提案 ID | 分档 / CR | Item | 状态 | 提案摘要 |", "|---|---|---|---|---|"])
        for spec in payload["pending_specs"]:
            lines.append(f"| `{spec['id']}` | `{TIER_PENDING}` / `{spec['cr']}` | {', '.join(spec['items'])} | `{spec['status']}` | {spec['proposal']} |")
    else:
        lines.append("本次命令未启用 `--include-pending`。")
    lines.extend(["", "## Runner 用法", "", "```powershell", "$env:PYTHONDONTWRITEBYTECODE='1'", "& py -3 -B tests/p0_regression_runner.py --candidate-root C:/PATH/TO/CANDIDATE --include-pending --json-out C:/EXPLICIT/results.json --markdown-out C:/EXPLICIT/results.md", "```", "", "Candidate checkout 的 `src/` 只读导入；`tests/` 与 harness 始终来自本 test-only checkout。状态根、锁、临时日志、假 ADB fixture/marker 与 pycache prefix 均在外部临时目录。", ""])
    return "\n".join(lines)


def _parent_main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Run P0 offline regressions against a candidate checkout")
    parser.add_argument("--candidate-root", default=str(TEST_ROOT), help="read-only checkout whose src/adbflow is the candidate")
    parser.add_argument("--mode", choices=("all", "harness", "baseline"), default="all")
    parser.add_argument("--expect-baseline-green", action="store_true", help="post-fix rerun: baseline cases must pass instead of reproducing reds")
    parser.add_argument("--include-pending", action="store_true")
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--markdown-out", type=Path)
    args = parser.parse_args(argv)
    candidate = _validate_candidate(Path(args.candidate_root))
    entries: list[dict[str, Any]] = []
    if args.mode in ("all", "harness"):
        entries.extend(HARNESS_CASES)
    if args.mode in ("all", "baseline"):
        entries.extend(VERIFIED_1DF_CASES)
        entries.extend(BASELINE_CASES)
    cases: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="adbflow-p0-run-") as temporary:
        session = Path(temporary)
        for ordinal, entry in enumerate(entries, start=1):
            cases.append(_run_one(entry, candidate, session, ordinal, expect_baseline_green=args.expect_baseline_green))
    pending_rows = list(PENDING_SPECS) if args.include_pending else []
    pending_rows = [{**row, "tier": TIER_PENDING, "kind": "pending_spec", "actual": {}, "outcome": "SPEC_ONLY", "exit_code": None, "duration_ms": None, "worker_status": "not_run"} for row in pending_rows]
    harness = [item for item in cases if item["kind"] == "harness_self_test"]
    controls = [item for item in cases if item["kind"] in ("baseline_control", "verified_1df_control")]
    reds = [item for item in cases if item["kind"] == "baseline_red"]
    unexpected = [item for item in cases if item["outcome"] not in ("PASS", "RED")]
    collection_errors = [item for item in cases if item["outcome"] == "COLLECTION_ERROR"]
    baseline_expectation = "PASS_AFTER_FIX" if args.expect_baseline_green else "RED_BEFORE_FIX"
    baseline_satisfied = [item for item in reds if item["outcome"] == ("PASS" if args.expect_baseline_green else "RED")]
    complete = not unexpected and len(baseline_satisfied) == len(reds) and all(item["outcome"] == "PASS" for item in harness + controls)
    exit_code = 0 if complete else 1
    payload = {
        "schema_version": "1.0", "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "post_fix_green" if args.expect_baseline_green else "red_collection",
        "candidate": _candidate_summary(candidate), "test_oracle": _oracle_summary(),
        "environment": {
            "python": sys.version.split()[0], "synthetic_fake_adb_only": True, "real_adb_invoked": False,
            "network_invoked": False, "credentials_used": False, "production_modified": False,
            "python_dont_write_bytecode": True, "cache_disabled": True,
            "state_and_logs": "external system temporary directory, discarded after collection",
            "paths": "absolute candidate/test/temp paths omitted",
        },
        "summary": {
            "harness_total": len(harness), "harness_passed": sum(item["outcome"] == "PASS" for item in harness),
            "controls_total": len(controls), "controls_passed": sum(item["outcome"] == "PASS" for item in controls),
            "baseline_expectation": baseline_expectation, "baseline_cases_total": len(reds),
            "baseline_cases_satisfied": len(baseline_satisfied),
            "baseline_red_total": len(reds), "baseline_red_observed": sum(item["outcome"] == "RED" for item in reds),
            "unexpected_or_error": len(unexpected), "collection_errors": len(collection_errors),
            "pending_spec_count": len(pending_rows), "complete": complete,
        },
        "cases": cases, "pending_specs": pending_rows, "exit_code": exit_code,
        "boundary_note": "In red collection mode, baseline cases are real unittest assertion failures recorded as expected RED. With --expect-baseline-green they must pass. The runner returns zero only when every case meets the selected mode and harness/control cases pass.",
    }
    encoded = json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    markdown = _markdown(payload)
    if args.json_out is not None:
        destination = args.json_out.resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(encoded, encoding="utf-8", newline="\n")
    if args.markdown_out is not None:
        destination = args.markdown_out.resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(markdown, encoding="utf-8", newline="\n")
    sys.stdout.write(markdown)
    return exit_code


def main() -> int:
    if "--_worker" in sys.argv[1:]:
        return _worker_main(sys.argv[1:])
    return _parent_main(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
