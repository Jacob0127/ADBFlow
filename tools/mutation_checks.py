"""Kill three deliberately unsafe mutants with the real contract assertions."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_mutant(name: str, relative: str, old: str, new: str, target: str) -> bool:
    with tempfile.TemporaryDirectory(prefix="adbflow-mutant-") as temp:
        package = Path(temp) / "src" / "adbflow"
        shutil.copytree(ROOT / "src" / "adbflow", package, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        path = package / relative
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise RuntimeError(f"mutation anchor changed: {name}")
        path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(temp) / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        completed = subprocess.run(
            [sys.executable, "-m", "unittest", target], cwd=ROOT, env=env,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=60, check=False, shell=False,
        )
        killed = completed.returncode != 0
        print(f"{name}: {'KILLED' if killed else 'SURVIVED'} rc={completed.returncode}")
        return killed


def main() -> int:
    current = '        text = clean_text(result.stdout)\n        explicit_reject = text is not None and "connection failed" in text.lower()'
    unsafe = '        text = clean_text(result.stdout)\n        if result.status is ResultStatus.EXITED and result.returncode == 0:\n            return self._out(req, Reason.WIFI_ASSOCIATION_AND_IP_OBSERVED, device=device, write_dispatched=True, observed_transition=True, verified=True, verified_scope="ASSOCIATION_AND_USABLE_IP")\n        explicit_reject = text is not None and "connection failed" in text.lower()'
    checks = [
        run_mutant("exit0_is_pass", "workflow.py", current, unsafe, "tests.test_workflow.ConnectStateMachineTests.test_f02_exit_zero_and_initiated_text_are_not_success_by_themselves"),
        run_mutant("missing_os_lock", "locking.py", "handle = self._os_lock.try_acquire(path)", "handle = _OsHandle(None)", "tests.test_locks.CanonicalLockTests.test_f10_cross_process_contention_and_kill_release"),
        run_mutant(
            "sentinel_leak", "cli.py",
            'return json.dumps(envelope, ensure_ascii=True, allow_nan=False, separators=(",", ":"))',
            'return json.dumps(envelope, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + __import__("os").environ.get("ADB_TRACE", "")',
            "tests.test_subprocess_secret.RealSubprocessBoundaryTests.test_real_pipeline_check_has_structured_argv_bounded_stderr_and_zero_sentinel",
        ),
    ]
    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
