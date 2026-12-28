"""Controller-side process orchestration and evidence normalization."""

from __future__ import annotations

import hashlib
import json
import os
import queue
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import fixtures as fx


class WorkerProtocolError(Exception):
    """Fixed controller-side error; no raw stderr or paths are persisted."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass
class WorkerRun:
    role: str
    messages: list[dict[str, Any]] = field(default_factory=list)
    result: dict[str, Any] | None = None
    exit_code: int | None = None
    stderr_present: bool = False
    killed_by_runner: bool = False
    timed_out: bool = False


class WorkerSession:
    def __init__(self, *, repo_root: Path, worker_path: Path, case_id: str, role: str, state_dir: Path) -> None:
        self.role = role
        self.messages: list[dict[str, Any]] = []
        self._queue: queue.Queue[dict[str, Any] | None] = queue.Queue()
        self._stderr_bytes = 0
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        command = [
            sys.executable,
            "-u",
            str(worker_path),
            case_id,
            role,
            str(state_dir),
            str(repo_root),
        ]
        self.proc = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
            cwd=str(worker_path.parent),
            shell=False,
        )
        self._reader = threading.Thread(target=self._read_stdout, daemon=True)
        self._reader.start()
        self._stderr_reader = threading.Thread(target=self._read_stderr, daemon=True)
        self._stderr_reader.start()

    def _read_stdout(self) -> None:
        assert self.proc.stdout is not None
        try:
            for line in self.proc.stdout:
                text = line.strip()
                if not text:
                    continue
                try:
                    self._queue.put(json.loads(text))
                except ValueError:
                    self._queue.put({"type": "protocol_error", "name": "non_json_stdout"})
        finally:
            self._queue.put(None)

    def _read_stderr(self) -> None:
        assert self.proc.stderr is not None
        try:
            while True:
                chunk = self.proc.stderr.read(4096)
                if not chunk:
                    break
                self._stderr_bytes += len(chunk)
        except Exception:
            pass

    def send_go(self) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps({"cmd": "go"}, separators=(",", ":")) + "\n")
        self.proc.stdin.flush()

    def next_message(self, timeout: float) -> dict[str, Any] | None:
        try:
            message = self._queue.get(timeout=timeout)
        except queue.Empty as exc:
            raise WorkerProtocolError("worker_timeout") from exc
        if message is None:
            raise WorkerProtocolError("worker_closed_without_result")
        if message.get("type") == "protocol_error":
            raise WorkerProtocolError("worker_non_json_stdout")
        self.messages.append(message)
        return message

    def wait_event(self, name: str, *, timeout: float = 20.0) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise WorkerProtocolError("worker_timeout")
            message = self.next_message(remaining)
            assert message is not None
            if message.get("type") == "event" and message.get("name") == name:
                return message
            if message.get("type") == "result":
                raise WorkerProtocolError("worker_result_before_barrier")

    def wait_result(self, *, timeout: float = 25.0) -> WorkerRun:
        deadline = time.monotonic() + timeout
        result_data: dict[str, Any] | None = None
        while result_data is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self.kill()
                raise WorkerProtocolError("worker_timeout")
            message = self.next_message(remaining)
            assert message is not None
            if message.get("type") == "result":
                data = message.get("data")
                if isinstance(data, dict):
                    result_data = data
        self._finish_process()
        run = WorkerRun(
            role=self.role,
            messages=list(self.messages),
            result=self.normalize_result(result_data),
            exit_code=self.proc.returncode,
            stderr_present=self._stderr_bytes > 0,
        )
        return run

    def kill(self, *, timeout: float = 5.0) -> WorkerRun:
        if self.proc.poll() is None:
            self.proc.kill()
        try:
            self.proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                self.proc.kill()
            except Exception:
                pass
            self.proc.wait(timeout=1.0)
        run = WorkerRun(
            role=self.role,
            messages=list(self.messages),
            result=None,
            exit_code=self.proc.returncode,
            stderr_present=self._stderr_bytes > 0,
            killed_by_runner=True,
        )
        return run

    def _finish_process(self) -> None:
        try:
            self.proc.stdin.close()  # type: ignore[union-attr]
        except Exception:
            pass
        try:
            self.proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=1.0)
        self._stderr_reader.join(timeout=1.0)

    def cleanup(self) -> None:
        if self.proc.poll() is None:
            try:
                self.proc.kill()
            except Exception:
                pass
            try:
                self.proc.wait(timeout=2.0)
            except Exception:
                pass
        for stream in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
            try:
                if stream is not None:
                    stream.close()
            except Exception:
                pass

    @staticmethod
    def normalize_result(result: dict[str, Any]) -> dict[str, Any]:
        normalized: dict[str, Any] = {}
        for key, value in result.items():
            if key == "product_outcomes" and isinstance(value, dict):
                outcomes: dict[str, Any] = {}
                for op_name, outcome in sorted(value.items()):
                    if isinstance(outcome, dict):
                        copied = dict(outcome)
                        if isinstance(copied.get("envelope"), dict):
                            copied["envelope"] = fx.sanitize_envelope(copied["envelope"])
                        outcomes[op_name] = copied
                normalized[key] = outcomes
            else:
                normalized[key] = value
        return normalized


def run_worker(
    *,
    repo_root: Path,
    case_id: str,
    role: str,
    work: Path,
    wait_for_event: str | None = None,
    send_go_on_ready: bool = False,
    go_after_event: bool = False,
    kill_after_event: bool = False,
) -> tuple[WorkerRun, list[dict[str, Any]]]:
    """Run one local subprocess role and return its normalized result plus events."""
    worker_path = Path(__file__).resolve().with_name("worker.py")
    state_dir = work / "state"
    session = WorkerSession(repo_root=repo_root, worker_path=worker_path, case_id=case_id, role=role, state_dir=state_dir)
    timeline: list[dict[str, Any]] = []
    try:
        if wait_for_event is not None:
            event = session.wait_event(wait_for_event)
            timeline.append(
                {
                    "role": role,
                    "event": event.get("name"),
                    "point": event.get("point"),
                    "fields": {k: v for k, v in event.items() if k not in ("type", "name", "point")},
                }
            )
            if kill_after_event:
                run = session.kill()
                run.messages = list(session.messages)
                return run, timeline
            if go_after_event:
                session.send_go()
        elif send_go_on_ready:
            session.wait_event("ready")
            session.send_go()
        run = session.wait_result()
        for message in run.messages:
            if message.get("type") == "event" and message.get("name") not in ("ready",):
                timeline.append(
                    {
                        "role": role,
                        "event": message.get("name"),
                        "point": message.get("point"),
                        "fields": {k: v for k, v in message.items() if k not in ("type", "name", "point")},
                    }
                )
        return run, timeline
    except WorkerProtocolError as exc:
        run = session.kill() if session.proc.poll() is None else WorkerRun(role=role, exit_code=session.proc.returncode, stderr_present=session._stderr_bytes > 0)
        run.messages = list(session.messages)
        run.timed_out = exc.code == "worker_timeout"
        timeline.append({"role": role, "event": "harness_error", "point": exc.code})
        return run, timeline
    finally:
        session.cleanup()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    lines: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="ascii", errors="replace").splitlines():
        if not raw.strip():
            continue
        try:
            value = json.loads(raw)
        except ValueError:
            continue
        if isinstance(value, dict):
            lines.append(value)
    return lines


def read_mutation_journal(work: Path) -> list[dict[str, Any]]:
    return read_jsonl(work / "mutation-journal.jsonl")


def read_transport_call_journal(work: Path) -> list[dict[str, Any]]:
    return read_jsonl(work / "transport-calls.jsonl")


def aggregate_runs(runs_by_role: dict[str, WorkerRun]) -> dict[str, Any]:
    outcomes: dict[str, Any] = {}
    transport_calls: list[dict[str, Any]] = []
    mutation_order: list[dict[str, Any]] = []
    call_counter = 1
    mutation_counter = 1
    participant_runs: list[dict[str, Any]] = []
    for role, run in runs_by_role.items():
        participant_runs.append(
            {
                "role": role,
                "exit_code": run.exit_code,
                "killed_by_runner": run.killed_by_runner,
                "stderr_present": run.stderr_present,
                "result_present": run.result is not None,
            }
        )
        result = run.result or {}
        if result.get("product_outcomes"):
            for op_name, outcome in result["product_outcomes"].items():
                outcomes[f"{role}:{op_name}"] = outcome
        transport = result.get("transport") or {}
        for signature in transport.get("call_order") or []:
            transport_calls.append({"order": call_counter, "role": role, "signature": signature})
            call_counter += 1
        for signature in transport.get("mutation_signatures") or []:
            mutation_order.append({"order": mutation_counter, "role": role, "signature": signature})
            mutation_counter += 1
    return {
        "outcomes": outcomes,
        "participant_runs": participant_runs,
        "transport_calls_from_workers": transport_calls,
        "mutation_order_from_workers": mutation_order,
    }


def evidence_digest(payload: dict[str, Any]) -> str:
    body = {key: value for key, value in payload.items() if key != "evidence_sha256"}
    canonical = json.dumps(body, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(canonical).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n"

