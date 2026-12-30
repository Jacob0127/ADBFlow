"""Explicit runtime adapter seam for future exact-candidate QA.

No product entrypoint is guessed here. A future adapter must bind the exact
candidate SHA/tree and public invocation supplied by the lead, invoke the real
runtime on the harness-created authorized fake root, and return sanitized
structured observations. It must never replace execution with a mock result.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


class RuntimeSeamUnavailable(RuntimeError):
    """Raised when a candidate entrypoint has not been bound."""

    code = "NEEDS_RUNTIME_SEAM"


@dataclass(frozen=True)
class InvocationContext:
    run_id: str
    test_case: dict[str, Any]
    fake_root: Path
    candidate_root: Path
    candidate_sha: str
    candidate_tree: str
    seed: str
    command_sha256: str
    resource_profile: dict[str, Any] | None = None


class RuntimeAdapter(Protocol):
    def describe(self) -> dict[str, object]:
        """Return candidate SHAs, bound public entries and supported seams."""

    def invoke(self, context: InvocationContext) -> dict[str, object]:
        """Execute one matrix case against the real candidate on fake_root.

        Required return: status, rc, actual, and optionally duration_ms, command.
        Allowed statuses are PASS, FAIL, BLOCKED and NOT_RUN. PASS is forbidden
        unless the candidate was actually invoked on the harness-created root.
        """


class UnboundRuntimeAdapter:
    """Default adapter used while no exact candidate or public seam exists."""

    def describe(self) -> dict[str, object]:
        return {
            "adapter": "UnboundRuntimeAdapter",
            "candidate_sha": None,
            "candidate_tree": None,
            "bound_public_entries": [],
            "supported_seams": [],
        }

    def invoke(self, context: InvocationContext) -> dict[str, object]:
        raise RuntimeSeamUnavailable(context.test_case.get("current_reason", "NEEDS_RUNTIME_SEAM"))
