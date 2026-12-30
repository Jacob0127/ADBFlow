"""QA-only path containment and atomic-publication selftest for Item265."""

from __future__ import annotations

import argparse
import json
import linecache
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

from qa.m7_v21 import qa_output_paths as Q


OLD_GATE_COMMIT = "6c2a0f5651d60b24b2c372e54fe9ffe5f7ea5512"
OLD_BUG_SOURCE = "qa/m7_v21/item249_gate.py:471-477"


def _sha256(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def _reject(code: str, fn: Callable[[], object]) -> str:
    try:
        fn()
    except Q.QAOutputPathRejected as exc:
        actual = str(exc)
        if code not in actual:
            raise AssertionError("expected rejection " + code + " got " + actual)
        return actual
    raise AssertionError("path unexpectedly accepted; expected " + code)


def _t_old_reverse_replace(base: Path) -> list[str]:
    obs: list[str] = []
    target = base / "report.json"
    temp_target = base / ".report.json.tmp"
    target.write_bytes(b"OLD_EXISTING_TARGET_SENTINEL")
    temp_target.write_bytes(b"NEW_PREFLIGHT_RECORD")
    target.replace(temp_target)
    if target.exists():
        raise AssertionError("old reverse replace unexpectedly kept target")
    if temp_target.read_bytes() != b"OLD_EXISTING_TARGET_SENTINEL":
        raise AssertionError("old reverse replace did not move old target over staging path")
    obs.append("existing target: target missing; .tmp contains old target; newly written record was overwritten")

    missing_target = base / "new-report.json"
    missing_temp = base / ".new-report.json.tmp"
    missing_temp.write_bytes(b"NEW_PREFLIGHT_RECORD")
    try:
        missing_target.replace(missing_temp)
    except FileNotFoundError:
        obs.append("missing target: old reverse replace raised FileNotFoundError and left staged bytes")
    else:
        raise AssertionError("old reverse replace did not raise for a missing source target")
    if missing_temp.read_bytes() != b"NEW_PREFLIGHT_RECORD":
        raise AssertionError("old missing-target failure changed staged bytes")
    return obs


def _t_old_string_replace(base: Path) -> list[str]:
    temp_root_text = "C:/QA/m7qa-temp"
    target = temp_root_text + "-SIBLING/report.json"
    output_root = "C:/QA/evidence"
    naive = target.replace(temp_root_text, output_root)
    if naive != "C:/QA/evidence-SIBLING/report.json":
        raise AssertionError("expected unanchored string replacement prefix-collision reproduction, got " + naive)
    temp_token = "m7qa-temp"
    named = "C:/QA/m7qa-temp/report-m7qa-temp-token.json"
    naive_named = named.replace(temp_token, output_root)
    if naive_named == named or "report-C:/QA/evidence-token.json" not in naive_named:
        raise AssertionError("expected suffix-token corruption reproduction, got " + naive_named)
    return ["prefix collision rewrote sibling root text", "basename/suffix token was rewritten by global str.replace"]


def _t_relative_and_normalized(base: Path) -> list[str]:
    root = base / "qa-root"
    root.mkdir()
    relative_target = Q.atomic_write_text("reports/relative.json", root, "relative\n")
    if relative_target != root.resolve() / "reports/relative.json" or relative_target.read_text(encoding="utf-8") != "relative\n":
        raise AssertionError("relative output was not mapped below root")
    normalized = Q.atomic_write_text("nested//sub///mixed\\report.json", str(root) + os.sep, "normalized\n")
    if normalized != root.resolve() / "nested/sub/mixed/report.json" or not normalized.exists():
        raise AssertionError("separator/trailing-root normalization failed")
    return ["relative path mapped under explicit root", "mixed separators and duplicate separators normalized", "trailing separator on root accepted"]


def _t_absolute_case(base: Path) -> list[str]:
    root = base / "qa-case-root"
    root.mkdir()
    ordinary = Q.atomic_write_text(root / "case-target.json", root, "case\n")
    if ordinary != root.resolve() / "case-target.json":
        raise AssertionError("ordinary absolute contained target failed")
    if os.name != "nt":
        return ["POSIX absolute target passed; Windows case folding not applicable"]
    variant = Path(str(root).swapcase()) / "case-target.json"
    resolved = Q.resolve_contained_output_path(variant, root)
    if os.path.normcase(str(resolved)) != os.path.normcase(str(ordinary)):
        raise AssertionError("Windows case-insensitive containment failed")
    return ["absolute path under root accepted", "Windows case-insensitive root comparison accepted equivalent path"]


def _t_reject_escapes(base: Path) -> list[str]:
    root = base / "qa-root"
    root.mkdir()
    outside = base / "qa-root-backup"
    outside.mkdir()
    caught: list[str] = []
    caught.append(_reject("PARENT_COMPONENT", lambda: Q.resolve_contained_output_path("nested/../report.json", root)))
    caught.append(_reject("OUTSIDE_ALLOWED_ROOT", lambda: Q.resolve_contained_output_path(outside / "report.json", root)))
    caught.append(_reject("PARENT_COMPONENT", lambda: Q.resolve_contained_output_path("../qa-root-backup/report.json", root)))
    caught.append(_reject("EQUALS_OUTPUT_ROOT", lambda: Q.resolve_contained_output_path(".", root)))
    caught.append(_reject("EQUALS_OUTPUT_ROOT", lambda: Q.resolve_contained_output_path(root, root)))
    caught.append(_reject("TRAILING_SEPARATOR_NOT_A_FILE", lambda: Q.resolve_contained_output_path("report.json/", root)))
    for bad in ("nul\x00.json", "report.json:ads", "report.txt:stream"):
        try:
            caught.append(_reject("NUL_IN_PATH" if "\x00" in bad else "ALTERNATE_DATA_STREAM", lambda bad=bad: Q.resolve_contained_output_path(bad, root)))
        except Exception as exc:
            raise AssertionError("invalid Windows path case failed for " + repr(bad) + ": " + repr(exc)) from exc
    (root / "directory-target").mkdir()
    caught.append(_reject("OUTPUT_TARGET_IS_DIRECTORY", lambda: Q.resolve_contained_output_path("directory-target", root)))
    return caught


def _t_drive_unc(base: Path) -> list[str]:
    root = base / "qa-drive-root"
    root.mkdir()
    if os.name != "nt":
        return ["Windows drive/UNC syntax cases not applicable on POSIX"]
    caught = [
        _reject("UNC_OR_DEVICE", lambda: Q.resolve_contained_output_path("//server/share/escape.json", root)),
        _reject("UNC_OR_DEVICE", lambda: Q.resolve_contained_output_path("\\\\?\\C:\\qa\\device.json", root)),
    ]
    drive = Path(root).drive or "C:"
    other = ("D:" if drive.upper() != "D:" else "E:") + "\\qa-other\\escape.json"
    caught.append(_reject("OUTSIDE_ALLOWED_ROOT", lambda: Q.resolve_contained_output_path(other, root)))
    caught.append(_reject("DRIVE_RELATIVE", lambda: Q.resolve_contained_output_path("C:relative.json", root)))
    return caught


def _t_junction_and_symlink(base: Path) -> tuple[list[str], dict[str, Any]]:
    root = base / "qa-link-root"
    outside = base / "qa-link-outside"
    root.mkdir(); outside.mkdir()
    (outside / "sentinel.txt").write_text("outside-untouched\n", encoding="utf-8")
    observations: list[str] = []
    capabilities: dict[str, Any] = {"junction": "NOT_RUN", "symlink": "NOT_RUN"}
    junction = root / "junction-out"
    if os.name == "nt":
        created = subprocess.run(
            ["cmd", "/d", "/c", "mklink", "/J", str(junction), str(outside)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15, check=False,
        )
        if created.returncode == 0:
            try:
                if not getattr(junction, "is_junction", lambda: False)():
                    raise AssertionError("created junction not recognized by pathlib")
                _reject("REPARSE_OR_SYMLINK", lambda: Q.resolve_contained_output_path(junction / "report.json", root))
                if (outside / "report.json").exists():
                    raise AssertionError("junction escape fixture wrote outside")
                observations.append("real NTFS junction under QA root rejected before publication")
                capabilities["junction"] = "PASS"
            finally:
                try:
                    os.rmdir(junction)
                except OSError:
                    pass
        else:
            capabilities["junction"] = "BLOCKED_MKLINK_J_NOT_AVAILABLE"
    symlink = root / "symlink-out"
    try:
        os.symlink(outside / "sentinel.txt", symlink)
    except OSError as exc:
        capabilities["symlink"] = "BLOCKED_" + str(exc.winerror or exc.errno)
    else:
        try:
            _reject("REPARSE_OR_SYMLINK", lambda: Q.resolve_contained_output_path(symlink, root))
            observations.append("real file symlink under QA root rejected before publication")
            capabilities["symlink"] = "PASS"
        finally:
            try:
                symlink.unlink()
            except OSError:
                pass
    if capabilities["junction"] != "PASS" and capabilities["symlink"] != "PASS":
        raise AssertionError("no real reparse fixture could be created: " + repr(capabilities))
    return observations, capabilities


def _t_relative_mapping(base: Path) -> list[str]:
    temp_root = base / "m7qa-temp-ROOT"
    output_root = base / "qa-evidence"
    temp_root.mkdir(); output_root.mkdir()
    (temp_root / "inner").mkdir()
    mapped = Q.map_temp_target_to_output_root("inner/report-m7qa-temp-ROOT.json", temp_root, output_root)
    if mapped != output_root.resolve() / "inner/report-m7qa-temp-ROOT.json":
        raise AssertionError("relative mapping changed a legitimate token in the basename")
    (temp_root / "inner/absolute.json").write_text("fixture", encoding="utf-8")
    mapped_abs = Q.map_temp_target_to_output_root(temp_root / "inner/absolute.json", temp_root, output_root)
    if mapped_abs != output_root.resolve() / "inner/absolute.json":
        raise AssertionError("absolute temp target did not map by components")
    sibling = base / "m7qa-temp-ROOT-sibling"
    sibling.mkdir(); (sibling / "escape.json").write_text("fixture", encoding="utf-8")
    _reject("OUTSIDE_ALLOWED_ROOT", lambda: Q.map_temp_target_to_output_root(sibling / "escape.json", temp_root, output_root))
    _reject("EQUALS_OUTPUT_ROOT", lambda: Q.map_temp_target_to_output_root(".", temp_root, output_root))
    _reject("PARENT_COMPONENT", lambda: Q.map_temp_target_to_output_root("../escape.json", temp_root, output_root))
    return ["relative/absolute contained temp targets mapped by relative path", "root-token basename preserved", "prefix sibling/root/.. refused"]


def _t_atomic_and_protected(base: Path) -> list[str]:
    output_root = base / "qa-output"
    candidate = base / "candidate-or-delivery"
    output_root.mkdir(); candidate.mkdir()
    target = output_root / "preflight.json"
    target.write_text("OLD_QA_BYTES\n", encoding="utf-8")
    written = Q.atomic_write_json("preflight.json", output_root, {"status": "PRELIMINARY_ABI_ONLY", "a74": 0})
    if written != target.resolve() or target.read_text(encoding="utf-8") == "OLD_QA_BYTES\n":
        raise AssertionError("atomic publication did not replace the intended QA target")
    loaded = json.loads(target.read_text(encoding="utf-8"))
    if loaded["status"] != "PRELIMINARY_ABI_ONLY" or loaded["a74"] != 0:
        raise AssertionError("published QA content mismatch")
    leftovers = list(output_root.glob(".preflight.json.*.tmp"))
    if leftovers:
        raise AssertionError("atomic staging file left behind")
    Q.ensure_disjoint_from_protected_roots(output_root, [candidate])
    _reject("OVERLAPS_PROTECTED", lambda: Q.ensure_disjoint_from_protected_roots(output_root, [output_root / "child"]))
    _reject("OVERLAPS_PROTECTED", lambda: Q.ensure_disjoint_from_protected_roots(base, [candidate]))
    candidate_file = candidate / "architecture-or-candidate.json"
    candidate_file.write_text("UNCHANGED_PROTECTED_FIXTURE\n", encoding="utf-8")
    _reject("OVERLAPS_PROTECTED", lambda: Q.ensure_disjoint_from_protected_roots(candidate, [candidate]))
    _reject("OUTSIDE_ALLOWED_ROOT", lambda: Q.atomic_write_text(candidate_file, output_root, "MUST_NOT_WRITE"))
    if candidate_file.read_text(encoding="utf-8") != "UNCHANGED_PROTECTED_FIXTURE\n":
        raise AssertionError("protected sentinel was modified")
    return ["atomic os.replace published record at intended target", "staging file cleaned", "protected root overlap and attempted sentinel write refused; sentinel unchanged"]


def _t_source_bug_still_documented() -> list[str]:
    # This reads only the QA commit object, not runtime/candidate material.
    completed = subprocess.run(
        ["git", "show", OLD_GATE_COMMIT + ":" + "qa/m7_v21/item249_gate.py"],
        cwd=Path(__file__).resolve().parents[2], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode != 0:
        raise AssertionError("could not read historical QA-only gate source")
    text = completed.stdout.decode("utf-8")
    marker = "target.replace(temp_target)"
    if text.count(marker) != 1:
        raise AssertionError("historical reverse replace not uniquely located")
    return ["historical QA-only gate object contains exactly one target.replace(temp_target) at the repaired location"]


def _t_current_gate_fixed() -> list[str]:
    root = Path(__file__).resolve().parents[2]
    gate = (root / "qa/m7_v21/item249_gate.py").read_text(encoding="utf-8")
    wrapper = (root / "qa/m7_v21/runtime_candidate_delivery.py").read_text(encoding="utf-8")
    if "target.replace(temp_target)" in gate:
        raise AssertionError("reversed path replacement remains in current gate")
    if "QOP.atomic_write_json(output_path, output_root, record)" not in gate or "output_root: str | Path | None = None" not in gate:
        raise AssertionError("gate does not call contained atomic output helper with explicit output_root")
    if "output_root=output_root" not in wrapper:
        raise AssertionError("preflight wrapper does not forward output_root")
    return ["current gate uses explicit output_root and contained atomic writer", "runtime_candidate_delivery wrapper forwards output_root"]


TEST_SPECS: list[dict[str, Any]] = [
    {"id": "QA-ITEM265-PATH-01-OLD-REVERSE-REPLACE-EXISTING", "fn": _t_old_reverse_replace},
    {"id": "QA-ITEM265-PATH-02-OLD-STRING-REPLACE-PREFIX-TOKEN", "fn": _t_old_string_replace},
    {"id": "QA-ITEM265-PATH-03-RELATIVE-NORMALIZED-ROOT", "fn": _t_relative_and_normalized},
    {"id": "QA-ITEM265-PATH-04-ABSOLUTE-WINDOWS-CASE", "fn": _t_absolute_case},
    {"id": "QA-ITEM265-PATH-05-ESCAPE-PARENT-ROOT-ADS", "fn": _t_reject_escapes},
    {"id": "QA-ITEM265-PATH-06-DIFFERENT-DRIVE-UNC-DEVICE", "fn": _t_drive_unc},
    {"id": "QA-ITEM265-PATH-07-REAL-JUNCTION-SYMLINK", "fn": _t_junction_and_symlink},
    {"id": "QA-ITEM265-PATH-08-TEMP-ROOT-COMPONENT-MAPPING", "fn": _t_relative_mapping},
    {"id": "QA-ITEM265-PATH-09-ATOMIC-PUBLICATION-PROTECTED", "fn": _t_atomic_and_protected},
    {"id": "QA-ITEM265-PATH-10-HISTORICAL-SOURCE-OBJECT", "fn": lambda _base: _t_source_bug_still_documented()},
    {"id": "QA-ITEM265-PATH-11-CURRENT-GATE-WRAPPER-FIXED", "fn": lambda _base: _t_current_gate_fixed()},
]


def run_selftest() -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    capabilities: dict[str, Any] = {"junction": "NOT_RUN", "symlink": "NOT_RUN"}
    assertion_count = 0
    with tempfile.TemporaryDirectory(prefix="m7qa-item265-path-") as temp:
        base = Path(temp).resolve()
        for index, spec in enumerate(TEST_SPECS):
            case_base = base / ("case-" + str(index + 1))
            case_base.mkdir()
            executed_checks = 0

            def count_conditions(frame: Any, event: str, arg: Any) -> Any:
                nonlocal executed_checks
                if event == "line" and frame.f_code.co_filename == __file__:
                    line = linecache.getline(__file__, frame.f_lineno).strip()
                    if line.startswith(("if ", "elif ", "assert ")):
                        executed_checks += 1
                return count_conditions

            sys.settrace(count_conditions)
            try:
                if spec["id"].endswith("REAL-JUNCTION-SYMLINK"):
                    observations, capabilities = spec["fn"](case_base)
                else:
                    observations = spec["fn"](case_base)
            except Exception as exc:
                results.append({
                    "test_id": spec["id"], "status": "FAIL", "expected_rc": 0, "actual_rc": 1,
                    "actual": type(exc).__name__ + ":" + str(exc), "observations": [],
                    "condition_checks": executed_checks,
                })
            else:
                results.append({
                    "test_id": spec["id"], "status": "PASS", "expected_rc": 0, "actual_rc": 0,
                    "actual": "EXPECTED_QA_PATH_OR_REJECTION_OBSERVED", "observations": observations,
                    "condition_checks": executed_checks,
                })
            finally:
                sys.settrace(None)
            assertion_count += executed_checks
    passed = sum(row["status"] == "PASS" for row in results)
    return {
        "kind": "QA_M7_V21_ITEM265_OUTPUT_PATH_SELFTEST",
        "schema_version": "1.0", "recorded_date": "2026-12-30", "scope": "QA_OUTPUT_PATH_FIXTURES_ONLY",
        "historical_bug": {"commit": OLD_GATE_COMMIT, "source": OLD_BUG_SOURCE, "code": "target.replace(temp_target)"},
        "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results), "assertions": assertion_count, "assertion_counting": "EXECUTED_CONDITION_LINES_IN_QA_SELFTEST"},
        "real_reparse_capabilities": capabilities,
        "static_boundary_limitation": "Reparse checks use lstat/pathlib and resolved containment; an attacker with concurrent write access after validation and before publication could still race. The QA output root must be a trusted disposable/QA-owned root.",
        "runtime_executed": False, "candidate_invoked": False, "a74_executed": 0,
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QA-only output_path containment selftest")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    report = run_selftest()
    rc = 0 if report["counts"]["FAIL"] == 0 else 1
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding="utf-8", newline="\n")
    print(json.dumps({"kind": report["kind"], "counts": report["counts"], "exit_code": rc}, ensure_ascii=False, sort_keys=True))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
