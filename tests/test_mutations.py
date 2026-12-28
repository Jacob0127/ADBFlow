from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


class MutationGateTests(unittest.TestCase):
    def test_exit_zero_missing_lock_and_sentinel_mutants_are_killed(self) -> None:
        script = Path(__file__).resolve().parents[1] / "tools" / "mutation_checks.py"
        completed = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=240, check=False)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        for name in ("exit0_is_pass", "missing_os_lock", "sentinel_leak"):
            self.assertIn(f"{name}: KILLED", completed.stdout)


if __name__ == "__main__":
    unittest.main()
