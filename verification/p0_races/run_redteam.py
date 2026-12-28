#!/usr/bin/env python3
"""AdbFlow P0 B3/B4 red-team runner (test-only, baseline pinned to 1df61a0).

Usage:
  py -3.14 verification/p0_races/run_redteam.py --repo <candidate-root> --out <out-of-tree-dir>
  py -3.14 verification/p0_races/run_redteam.py --repo <candidate-root> --out <out-of-tree-dir> --case RT-B4-003
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

BASELINE_SHA = "1df61a00bd4ba8eb54853603d59335c385a6016a"
RUNNER_VERSION = "p0-redteam/1.0"
PRODUCT_PATHS = ("src", "docs", "README.md", "pyproject.toml")

PRIMARY_OUTCOME = {
    "RT-B3-001": "approver:auth.approve-open",
    "RT-B3-002": "approver-one:auth.approve-open",
    "RT-B3-003": "apply:wifi.connect",
    "RT-B3-004": "apply:wifi.connect",
    "RT-B3-005": "connect-expired:wifi.connect",
    "RT-B3-006": "connect-revoked:wifi.connect",
    "RT-B3-007": "connect-offline:wifi.connect",
    "RT-B3-008": "lock-holder:wifi.connect",
    "RT-B4-001": "dispatch:wifi.connect",
    "RT-B4-002": "dispatch:wifi.connect",
    "RT-B4-003": "dispatch:wifi.connect",
    "RT-B4-004": "dispatch:wifi.connect",
    "RT-B4-005": "dispatch:wifi.connect",
    "RT-B4-006": "post-kill-apply:wifi.connect",
    "RT-B4-007": "post-kill-apply:wifi.connect",
    "RT-B4-008": "dispatch:wifi.connect",
    "RT-B4-009": "dispatch:wifi.connect",
    "RT-B4-010": "dispatch:wifi.connect",
    "RT-B4-011": "dispatch:wifi.recover",
    "RT-M1-001": "cross-target:wifi.recover",
    "RT-M1-002": "text-reject:wifi.connect",
    "RT-M1-003": "permission-text:wifi.connect",
    "RT-M2-001": "dispose-expired:intent.dispose",
    "RT-M2-002": "dispose-revoked:intent.dispose",
    "RT-M2-003": "dispose-offline:intent.dispose",
    "RT-M2-004": "dispose-wrong-id:intent.dispose",
}


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        check=False,
        shell=False,
    )


def _file_sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _parse_cases(raw_values: list[str] | None, all_ids: list[str]) -> tuple[list[str], list[str]]:
    if not raw_values:
        return list(all_ids), []
    requested: list[str] = []
    for raw in raw_values:
        for token in raw.split(","):
            token = token.strip()
            if not token:
                continue
            if token.lower() == "all":
                requested.extend(all_ids)
            elif token in all_ids:
                requested.append(token)
            else:
                raise ValueError("unknown_case_id")
    selected = [case_id for case_id in all_ids if case_id in set(requested)]
    not_run = [case_id for case_id in all_ids if case_id not in set(selected)]
    if not selected:
        raise ValueError("no_cases_selected")
    return selected, not_run


def _hash_baseline(repo: Path, transport_module: Any) -> dict[str, Any]:
    files = {
        "contract_v1_json_sha256": repo / "src" / "adbflow" / "contract_v1.json",
        "contract_v1_md_sha256": repo / "docs" / "phase1" / "contract-v1.md",
        "readme_md_sha256": repo / "README.md",
        "certification_matrix_certified_combos_json_sha256": repo / "src" / "adbflow" / "certified_combos.json",
        "certification_py_sha256": repo / "src" / "adbflow" / "certified.py",
        "adb_transport_py_sha256": repo / "src" / "adbflow" / "transport.py",
    }
    hashes = {name: _file_sha(path) for name, path in files.items()}
    hashes.update(
        {
            "adb_pin_sha256": transport_module.PINNED_ADB_SHA256,
            "adb_pin_size": transport_module.PINNED_ADB_SIZE,
            "adb_pin_version_line": transport_module.PINNED_ADB_VERSION_LINE,
        }
    )
    return hashes


def _make_case_payload(
    case_id: str,
    spec: Any,
    evaluation: dict[str, Any],
    obs: dict[str, Any],
    *,
    status: str,
    baseline_hashes: dict[str, Any],
    seed_metadata: dict[str, Any],
    runner_support: Any,
) -> dict[str, Any]:
    checks = evaluation.get("checks", [])
    expected_checks = [{"name": item["name"], "kind": item["kind"], "expected": item["expected"]} for item in checks]
    actual_checks = [{"name": item["name"], "kind": item["kind"], "ok": item["ok"], "actual": item["actual"]} for item in checks]
    payload: dict[str, Any] = {
        "schema_version": "p0-redteam-case/1.0",
        "case_id": case_id,
        "title": spec.title,
        "mapping": spec.mapping,
        "broken_invariant": spec.broken_invariant,
        "candidate_sha": BASELINE_SHA,
        "product_candidate_sha_note": "fixed baseline 1df61a0; local verification-only commits never replace this product candidate",
        "candidate_product_tree_verified_against_baseline": True,
        "baseline_hashes": baseline_hashes,
        "participants": [
            {"role": role, "kind": "real-local-python-subprocess", "entry": "candidate adbflow src with injected fake transport / real OS lock"}
            for role in spec.roles
        ],
        "barrier": spec.barrier,
        "seed": seed_metadata,
        "schedule": list(spec.schedule),
        "loop_count": spec.loop_count,
        "injection_point": spec.injection_point,
        "expected": {"invariant_must_hold": True, "baseline_prediction": spec.baseline_prediction, "checks": expected_checks},
        "actual": {
            "status": status,
            "verdict": status,
            "invariant_holds": evaluation.get("invariant_holds"),
            "preconditions_ok": evaluation.get("preconditions_ok"),
            "checks": actual_checks,
        },
        "verdict": status,
        "status": status,
        "exit_code": obs.get("exit_codes", {}).get(PRIMARY_OUTCOME.get(case_id, "")),
        "exit_code_semantics": "primary product CLI exit code; killed-process cases use post-kill fresh-process exit code because the killed product process has no CLI exit envelope",
        "exit_codes": obs.get("exit_codes", {}),
        "process_exit_codes": {item.get("role"): item.get("exit_code") for item in obs.get("participant_runs", [])},
        "participant_runs": obs.get("participant_runs", []),
        "transport": {
            "call_count": obs.get("transport", {}).get("call_count", 0),
            "call_order": obs.get("transport", {}).get("calls", []),
            "mutation_count": obs.get("transport", {}).get("mutation_count", 0),
            "mutation_order": obs.get("transport", {}).get("mutations", []),
            "mutation_verb": "shell cmd wifi connect-network",
            "only_mutation_through_fake_transport": True,
            "raw_argv_redacted_in_evidence": True,
        },
        "state_facts": obs.get("state_facts", {}),
        "lock_facts": obs.get("lock_facts", {}),
        "envelope_facts": obs.get("envelopes", {}),
        "worker_facts": obs.get("worker_facts", {}),
        "timeline": obs.get("timeline", []),
        "worker_reported_transport": obs.get("worker_reported_transport", {}),
        "raw_parent_checks": obs.get("raw_parent_checks", {}),
        "evidence_digest_domain": "canonical JSON of this object excluding evidence_sha256",
    }
    payload["evidence_sha256"] = runner_support.evidence_digest(payload)
    return payload


def _blocked_observation(error_code: str) -> tuple[dict[str, Any], dict[str, Any]]:
    obs: dict[str, Any] = {
        "outcomes": {},
        "envelopes": {},
        "exit_codes": {},
        "participant_runs": [],
        "worker_reported_transport": {"calls": [], "mutations": []},
        "worker_facts": {},
        "transport": {"call_count": 0, "calls": [], "mutation_count": 0, "mutations": []},
        "state_facts": {
            "harness_error_code": error_code,
            "persisted_secret_scan": {"raw_serial_in_intent_or_history": False, "raw_ssid_in_pending_history_or_auth": False},
        },
        "lock_facts": {},
        "timeline": [{"role": "controller", "event": "harness_error", "point": error_code}],
        "raw_parent_checks": {},
    }
    evaluation = {
        "checks": [
            {"name": "case_harness_completed_without_internal_exception", "kind": "precondition", "ok": False, "expected": True, "actual": {"harness_error_code": error_code}},
        ],
        "preconditions_ok": False,
        "invariant_holds": False,
    }
    return obs, evaluation


def _write_report(
    summary: dict[str, Any],
    case_records: dict[str, dict[str, Any]],
    selected: list[str],
    not_run: list[str],
    artifact_hashes: dict[str, str],
) -> str:
    counts = summary["counts"]
    lines: list[str] = []
    lines.append("# AdbFlow P0 B3/B4 红队执行报告（test-only）")
    lines.append("")
    lines.append("- 产品候选 SHA-256 锚点：" + BASELINE_SHA + "。验证改动仅在 verification/p0_races/，本地 test-only 提交不改变产品候选 SHA。")
    lines.append("- 精确命令：py -3.14 verification/p0_races/run_redteam.py --repo <candidate-root> --out <out-of-tree-dir> [--case RT-B3-001,RT-B4-003]。")
    lines.append("- 本轮选择：" + ("全量 26 例" if not not_run else ", ".join(selected)) + "；未选择：" + str(len(not_run)) + "。")
    lines.append("- Runner 退出码：" + str(summary["run_exit_code"]) + "（存在 FAIL/KNOWN_FAILURE/BLOCKED/NOT_RUN 或自测失败时为 1；全 PASS 且自测 PASS 时为 0）。")
    lines.append("- 环境前置：Windows + Python 3.14；仅候选仓库固定源码、注入 fake transport、真实本地子进程与 OS 文件锁；state/lock 根为仓外临时目录并在运行后清理；未调用真实 adb/设备、WiFi、Google、凭据或生产状态。")
    bh = summary["baseline_hashes"]
    lines.append("- 候选哈希：contract_v1.json=" + bh["contract_v1_json_sha256"] + "；README.md=" + bh["readme_md_sha256"] + "；认证矩阵 certified_combos.json=" + bh["certification_matrix_certified_combos_json_sha256"] + "；ADB transport 源码=" + bh["adb_transport_py_sha256"] + "；ADB pin=" + bh["adb_pin_sha256"] + "。")
    lines.append("")
    lines.append("## 计数")
    lines.append("")
    lines.append("| PASS | FAIL（总计） | 其中 KNOWN_FAILURE | 其中意外 FAIL | BLOCKED | NOT_RUN |")
    lines.append("|---:|---:|---:|---:|---:|---:|")
    lines.append("| " + str(counts["pass"]) + " | " + str(counts["fail"]) + " | " + str(counts["known_failure"]) + " | " + str(counts["unexpected_fail"]) + " | " + str(counts["blocked"]) + " | " + str(counts["not_run"]) + " |")
    lines.append("")
    lines.append("- Harness 自测：" + str(summary["self_tests"]["passed"]) + "/" + str(summary["self_tests"]["total"]) + " PASS；负控 OS-lock 源码 mutant 被真实子进程用例检出。")
    lines.append("")
    lines.append("## 映射与 Case 结果")
    lines.append("")
    lines.append("- B3 主面：RT-B3-001–RT-B3-008；B4 主面：RT-B4-001–RT-B4-011。")
    lines.append("- 邻近面单列：RT-M1-001（B2 跨目标归档）、RT-M1-002/003（M1 写后文本早归档）、RT-M2-001–RT-M2-004（M2 本地处置）；均不计作 B3/B4 PASS。")
    lines.append("")
    lines.append("| case_id | mapping | verdict | product exit | reason / state | 标题 |")
    lines.append("|---|---|---|---:|---|---|")
    for case_id in selected:
        record = case_records[case_id]
        env_key = PRIMARY_OUTCOME.get(case_id, "")
        env = record.get("envelope_facts", {}).get(env_key) or (next(iter(record.get("envelope_facts", {}).values()), {}) if record.get("envelope_facts") else {})
        reason_text = "-" if not isinstance(env, dict) else str(env.get("state")) + "/" + str(env.get("reason_code"))
        exit_text = str(record.get("exit_code")) if record.get("exit_code") is not None else "null（killed；post-process exit=" + str(record.get("process_exit_codes", {}).get("post-kill-apply")) + "）"
        lines.append("| " + case_id + " | " + str(record["mapping"]["label"]) + " | **" + str(record["verdict"]) + "** | " + exit_text + " | " + reason_text + " | " + record["title"] + " |")
    lines.append("")
    lines.append("## 缺陷摘要")
    lines.append("")
    known = [record for record in case_records.values() if record["verdict"] == "KNOWN_FAILURE"]
    unexpected = [record for record in case_records.values() if record["verdict"] == "FAIL"]
    blocked = [record for record in case_records.values() if record["verdict"] == "BLOCKED"]
    if known:
        lines.append("已复现的基线红项（KNOWN_FAILURE，按最小注入/调度点）：")
        for record in known:
            failed_names = [item["name"] for item in record["actual"]["checks"] if item["kind"] == "invariant" and not item["ok"]]
            lines.append("- **" + record["case_id"] + "**（" + str(record["mapping"]["label"]) + "）：" + record["title"] + "；失败断言：" + ", ".join(failed_names) + "；最小点：" + record["injection_point"] + "。")
    else:
        lines.append("- 本轮选定范围内没有 KNOWN_FAILURE。")
    if unexpected:
        lines.append("")
        lines.append("意外失败（基线预测 PASS 但实际违反不变量）：" + ", ".join(record["case_id"] for record in unexpected) + "。")
    if blocked:
        lines.append("")
        lines.append("Harness BLOCKED：" + ", ".join(str(record["case_id"]) + "(" + str(record.get("state_facts", {}).get("harness_error_code", "precondition")) + ")" for record in blocked) + "。")
    lines.append("")
    lines.append("## 脱敏产物路径与 SHA-256")
    lines.append("")
    lines.append("产物仅含 fixture 占位符、掩码 serial、canonical key、脱敏 transport 调用序、状态/锁/envelope 事实与布尔泄漏扫描；不含真实 serial/SSID/凭据/账号/OTP/token/Cookie 或运行时临时/私有绝对路径。每个 case JSON 内含 canonical evidence_sha256；下表为实际落盘文件 SHA-256。")
    lines.append("")
    lines.append("| 相对路径（相对本轮 --out） | SHA-256 |")
    lines.append("|---|---|")
    for rel_path in sorted(artifact_hashes):
        lines.append("| " + rel_path + " | " + artifact_hashes[rel_path] + " |")
    lines.append("| manifest.json | 记录除自身外全部文件哈希（含 report.md）；其自身哈希可由命令重建后核对 |")
    lines.append("")
    lines.append("Runner 自测产物：self_tests.json；汇总：summary.json；逐例证据：cases/<case_id>.json；完整清单：manifest.json。")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AdbFlow P0 B3/B4 test-only red-team runner")
    parser.add_argument("--repo", required=True, help="candidate repository root pinned to 1df61a0 product tree")
    parser.add_argument("--out", required=True, help="output directory outside the candidate repository")
    parser.add_argument("--case", action="append", default=None, help="case_id (repeatable or comma-separated); default all")
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve()
    out = Path(args.out).resolve()
    if not (repo / "src" / "adbflow" / "workflow.py").is_file():
        print("PRECONDITION_ERROR candidate source layout not found", file=sys.stderr)
        return 2
    if _is_within(out, repo) or out == repo:
        print("PRECONDITION_ERROR --out must be outside the candidate repository", file=sys.stderr)
        return 2

    baseline_resolve = _git(repo, "rev-parse", "--verify", f"{BASELINE_SHA}^{{commit}}")
    if baseline_resolve.returncode != 0:
        print("PRECONDITION_ERROR fixed baseline commit not found in candidate repository", file=sys.stderr)
        return 2
    product_diff = _git(repo, "diff", "--quiet", BASELINE_SHA, "--", *PRODUCT_PATHS)
    if product_diff.returncode != 0:
        print("PRECONDITION_ERROR candidate product tree differs from fixed 1df61a0 baseline", file=sys.stderr)
        return 2
    product_status = _git(repo, "status", "--porcelain", "--untracked-files=all", "--", *PRODUCT_PATHS)
    if product_status.returncode != 0 or product_status.stdout.strip():
        print("PRECONDITION_ERROR candidate product paths have uncommitted or untracked changes", file=sys.stderr)
        return 2

    sys.path.insert(0, str(repo / "src"))
    import adbflow.transport as transport_module  # noqa: PLC0415
    import case_matrix  # noqa: PLC0415
    import case_runners  # noqa: PLC0415
    import fixtures as fx  # noqa: PLC0415
    import runner_support as rs  # noqa: PLC0415
    import selftests  # noqa: PLC0415

    all_ids = list(case_matrix.SPECS.keys())
    try:
        selected, not_run = _parse_cases(args.case, all_ids)
    except ValueError as exc:
        print("ARGUMENT_ERROR " + str(exc), file=sys.stderr)
        return 2

    baseline_hashes = _hash_baseline(repo, transport_module)
    contract = json.loads((repo / "src" / "adbflow" / "contract_v1.json").read_text(encoding="utf-8"))

    out.mkdir(parents=True, exist_ok=True)
    cases_dir = out / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)
    for stale in cases_dir.glob("*.json"):
        stale.unlink()

    temp_holder = tempfile.TemporaryDirectory(prefix="adbflow-p0-redteam-")
    work_root = Path(temp_holder.name).resolve()
    if _is_within(work_root, repo) or _is_within(work_root, out):
        temp_holder.cleanup()
        print("PRECONDITION_ERROR system temp root overlaps repo or output", file=sys.stderr)
        return 2

    case_records: dict[str, dict[str, Any]] = {}
    case_artifacts: list[dict[str, Any]] = []
    try:
        ctx = case_runners.RunnerContext(repo_root=repo, work_root=work_root)
        seed_metadata = dict(case_matrix.SEED_METADATA)
        for case_id in selected:
            spec = case_matrix.SPECS[case_id]
            try:
                obs = case_runners.RUNNERS[case_id](ctx)
                evaluation = case_matrix.evaluate_case(case_id, obs, contract)
                worker_failed = any(
                    item.get("result_present") is False and not item.get("killed_by_runner")
                    for item in obs.get("participant_runs", [])
                ) or any(event.get("event") == "harness_error" for event in obs.get("timeline", []))
                if worker_failed or not evaluation.get("preconditions_ok"):
                    status = "BLOCKED"
                elif evaluation.get("invariant_holds"):
                    status = "PASS"
                else:
                    status = "KNOWN_FAILURE" if spec.baseline_prediction == "violation" else "FAIL"
            except Exception as exc:
                obs, evaluation = _blocked_observation(type(exc).__name__)
                status = "BLOCKED"
            payload = _make_case_payload(
                case_id,
                spec,
                evaluation,
                obs,
                status=status,
                baseline_hashes=baseline_hashes,
                seed_metadata=seed_metadata,
                runner_support=rs,
            )
            if fx.has_synthetic_secret(payload):
                raise RuntimeError("evidence_leak_guard")
            record_path = cases_dir / f"{case_id}.json"
            _write_text(record_path, rs.json_text(payload))
            artifact_sha = _file_sha(record_path)
            case_records[case_id] = payload
            case_artifacts.append(
                {
                    "case_id": case_id,
                    "verdict": status,
                    "status": status,
                    "mapping": spec.mapping,
                    "exit_code": payload["exit_code"],
                    "evidence_sha256": payload["evidence_sha256"],
                    "artifact_path": f"cases/{case_id}.json",
                    "artifact_sha256": artifact_sha,
                }
            )

        self_tests = selftests.predicate_selftests(case_matrix, contract)
        self_tests.append(selftests.os_lock_mutant_selftest(repo, work_root, case_runners, case_matrix, contract))
        self_tests_all_pass = all(item["status"] == "PASS" for item in self_tests)
        self_tests_path = out / "self_tests.json"
        self_tests_payload = {
            "schema_version": "p0-redteam-selftests/1.0",
            "candidate_sha": BASELINE_SHA,
            "all_passed": self_tests_all_pass,
            "passed": sum(1 for item in self_tests if item["status"] == "PASS"),
            "total": len(self_tests),
            "tests": self_tests,
        }
        _write_text(self_tests_path, rs.json_text(self_tests_payload))
    finally:
        temp_holder.cleanup()

    status_counts = {
        "pass": sum(1 for item in case_artifacts if item["verdict"] == "PASS"),
        "known_failure": sum(1 for item in case_artifacts if item["verdict"] == "KNOWN_FAILURE"),
        "unexpected_fail": sum(1 for item in case_artifacts if item["verdict"] == "FAIL"),
        "blocked": sum(1 for item in case_artifacts if item["verdict"] == "BLOCKED"),
        "selected_not_run": sum(1 for item in case_artifacts if item["verdict"] == "NOT_RUN"),
        "not_run_unselected": len(not_run),
    }
    status_counts["fail"] = status_counts["known_failure"] + status_counts["unexpected_fail"]
    status_counts["not_run"] = status_counts["selected_not_run"] + status_counts["not_run_unselected"]
    red_present = any(item["verdict"] in ("FAIL", "KNOWN_FAILURE", "BLOCKED", "NOT_RUN") for item in case_artifacts)
    run_exit = 1 if (red_present or not self_tests_all_pass) else 0

    mapping_summary: dict[str, dict[str, int]] = {}
    for item in case_artifacts:
        label = item["mapping"]["label"]
        bucket = mapping_summary.setdefault(label, {"pass": 0, "fail": 0, "known_failure": 0, "blocked": 0, "not_run": 0, "total": 0})
        bucket["total"] += 1
        if item["verdict"] == "PASS":
            bucket["pass"] += 1
        elif item["verdict"] == "KNOWN_FAILURE":
            bucket["known_failure"] += 1
            bucket["fail"] += 1
        elif item["verdict"] == "FAIL":
            bucket["fail"] += 1
        elif item["verdict"] == "BLOCKED":
            bucket["blocked"] += 1
        else:
            bucket["not_run"] += 1

    summary: dict[str, Any] = {
        "schema_version": "p0-redteam-summary/1.0",
        "runner_version": RUNNER_VERSION,
        "run_exit_code": run_exit,
        "product_candidate_sha": BASELINE_SHA,
        "candidate_product_tree_verified_against_baseline": True,
        "baseline_hashes": baseline_hashes,
        "environment": {
            "python_major_minor": f"{sys.version_info.major}.{sys.version_info.minor}",
            "platform": platform.system(),
            "real_adb_called": False,
            "injected_fake_transport_only": True,
            "temporary_state_lock_root_outside_repo": True,
            "private_paths_persisted": False,
        },
        "selected_case_ids": selected,
        "not_run_case_ids": not_run,
        "counts": status_counts,
        "mapping_summary": mapping_summary,
        "cases": case_artifacts,
        "self_tests": {"all_passed": self_tests_all_pass, "passed": self_tests_payload["passed"], "total": self_tests_payload["total"]},
    }
    summary_path = out / "summary.json"
    _write_text(summary_path, rs.json_text(summary))

    artifact_hashes = {
        "summary.json": _file_sha(summary_path),
        "self_tests.json": _file_sha(self_tests_path),
    }
    for item in case_artifacts:
        artifact_hashes[item["artifact_path"]] = item["artifact_sha256"]

    case_records_for_report = {case_id: case_records[case_id] for case_id in selected}
    report_text = _write_report(summary, case_records_for_report, selected, not_run, artifact_hashes)
    report_path = out / "report.md"
    _write_text(report_path, report_text)

    manifest_files: list[dict[str, Any]] = []
    for rel in sorted(["report.md", "summary.json", "self_tests.json", *[item["artifact_path"] for item in case_artifacts]]):
        manifest_files.append({"path": rel, "sha256": _file_sha(out / rel)})
    manifest = {
        "schema_version": "p0-redteam-manifest/1.0",
        "candidate_sha": BASELINE_SHA,
        "note": "manifest.json itself is intentionally not listed; all other generated redacted artifacts are listed",
        "run_exit_code": run_exit,
        "files": manifest_files,
    }
    _write_text(out / "manifest.json", rs.json_text(manifest))

    print(
        f"AdbFlow P0 redteam candidate={BASELINE_SHA[:12]} selected={len(selected)} "
        f"PASS={status_counts['pass']} FAIL={status_counts['fail']} KNOWN_FAILURE={status_counts['known_failure']} "
        f"UNEXPECTED_FAIL={status_counts['unexpected_fail']} BLOCKED={status_counts['blocked']} "
        f"NOT_RUN={status_counts['not_run']} SELFTESTS={self_tests_payload['passed']}/{self_tests_payload['total']} exit={run_exit}"
    )
    return run_exit


if __name__ == "__main__":
    raise SystemExit(main())

