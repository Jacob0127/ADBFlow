"""Real subprocess adapter for exact candidate cfc731c9."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from ..runtime_adapter import InvocationContext

CANDIDATE_SHA = "cfc731c98b16d58d6773869c263410ffb7d8bf30"
CANDIDATE_TREE = "bc6fb56757ee2d9df0d608c0c088f51262c00f7e"
CANDIDATE_RELATIVE = Path("artifacts/m7-v21-candidate-cfc731c98b16d58d6773869c263410ffb7d8bf30/adbflow-m7-cfc731c98b16d58d6773869c263410ffb7d8bf30")
REPO_ROOT = Path(__file__).resolve().parents[3]


class Cfc731Adapter:
    """Launch one fresh QA worker process for every matrix invocation."""

    def describe(self) -> dict[str, object]:
        matrix = json.loads((REPO_ROOT / "qa/m7_v21/matrix.json").read_text(encoding="utf-8"))
        seams = sorted({seam for case in matrix["cases"] for seam in case["required_runtime_seams"]})
        return {
            "adapter": "qa.m7_v21.adapters.cfc731c9:Cfc731Adapter",
            "candidate_sha": CANDIDATE_SHA,
            "candidate_tree": CANDIDATE_TREE,
            "bound_public_entries": [
                "adbflow.m7.InstallationIdentity",
                "adbflow.m7_trust.TrustContext",
                "adbflow.m7_trust.trust_context_from_raw",
                "adbflow.m7_trust.validate_authorization",
                "adbflow.m7_trust.validate_backup_evidence",
                "adbflow.m7_trust.consume_subject",
                "adbflow.m7_legacy.LegacyBootstrapDisposition",
                "adbflow.m7_migration.LegacyAuthorizedMigration",
                "adbflow.state.SecureStateRoot",
                "adbflow.locking.CanonicalLockManager",
                "adbflow.intents.IntentStore",
                "adbflow.auth.AuthorizationStore",
                "adbflow.runtime_schema.parse_rfc3339",
            ],
            "supported_seams": seams,
            "offline_only": True,
        }

    def invoke(self, context: InvocationContext) -> dict[str, object]:
        if context.resource_profile is not None:
            return {
                "status": "BLOCKED", "rc": None,
                "actual": {"reason": "ITEM183_RESOURCE_PROFILE_REQUIRES_NEW_EXACT_RUNTIME_CANDIDATE_ADAPTER", "historical_cfc_report_is_immutable": True, "runtime_process_invoked": False},
                "command": [],
            }
        candidate_root = context.candidate_root.resolve()
        expected = (REPO_ROOT / CANDIDATE_RELATIVE).resolve()
        if candidate_root != expected:
            raise RuntimeError("CANDIDATE_ARCHIVE_ROOT_MISMATCH")
        candidate_src = candidate_root / "src"
        if not (candidate_src / "adbflow" / "m7.py").is_file():
            raise RuntimeError("CANDIDATE_ARCHIVE_INCOMPLETE")
        payload = {
            "test_id": context.test_case["id"],
            "fake_root": str(context.fake_root.resolve()),
            "seed": context.seed,
            "candidate_root": str(candidate_root),
            "candidate_sha": context.candidate_sha,
            "candidate_tree": context.candidate_tree,
        }
        env = os.environ.copy()
        env["PYTHONPATH"] = str(candidate_src) + os.pathsep + str(REPO_ROOT)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["M7QA_CANDIDATE_ROOT"] = str(candidate_root)
        completed = subprocess.run(
            [sys.executable, "-B", "-m", "qa.m7_v21.candidate_worker"],
            cwd=REPO_ROOT,
            input=(json.dumps(payload, sort_keys=True) + "\n").encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            timeout=90,
            check=False,
        )
        try:
            raw_outcome = json.loads(completed.stdout.decode("utf-8"))
            if type(raw_outcome) is not dict or raw_outcome.get("test_id") != context.test_case["id"]:
                raise ValueError("worker response")
        except Exception:
            raw_outcome = {
                "test_id": context.test_case["id"],
                "status": "FAIL",
                "actual": {
                    "reason": "QA_WORKER_PROTOCOL_ERROR",
                    "worker_rc": completed.returncode,
                    "stdout_len": len(completed.stdout),
                    "stderr_len": len(completed.stderr),
                },
            }
        status = raw_outcome.get("status")
        if status not in {"PASS", "FAIL", "BLOCKED", "NOT_RUN"}:
            status = "FAIL"
            raw_outcome["actual"] = {"reason": "QA_WORKER_STATUS_INVALID"}
        return {
            "status": status,
            "rc": completed.returncode,
            "actual": raw_outcome.get("actual", {}),
            "command": ["py", "-3.14", "-B", "-m", "qa.m7_v21.candidate_worker", "--test", context.test_case["id"]],
            "attestation": {
                "candidate_invoked": True,
                "executed_candidate_sha": context.candidate_sha,
                "executed_candidate_tree": context.candidate_tree,
                "candidate_rc": completed.returncode,
                "archive_root": "exact-ignored-archive",
            },
        }


def create() -> Cfc731Adapter:
    return Cfc731Adapter()
