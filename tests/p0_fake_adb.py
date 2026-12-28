"""Synthetic offline ADB executable for P0 process and pipe regressions.

This file is run as a child executable by ``SubprocessAdbTransport``. It never
looks for an installed ADB client and all fixture, marker, counter, and state
paths must be supplied by the test in an external temporary directory.
"""

from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path


def _raw(selected: dict[str, object], stem: str) -> bytes:
    encoded = selected.get(f"{stem}_b64")
    if isinstance(encoded, str):
        return base64.b64decode(encoded, validate=True)
    hexadecimal = selected.get(f"{stem}_hex")
    if isinstance(hexadecimal, str):
        return bytes.fromhex(hexadecimal)
    text = selected.get(stem, "")
    return text.encode("utf-8") if isinstance(text, str) else b""


def _chunks(selected: dict[str, object], stem: str) -> list[bytes]:
    values = selected.get(f"{stem}_chunks_b64", [])
    if not isinstance(values, list):
        return []
    return [base64.b64decode(value, validate=True) for value in values]


def _marker(fixture: dict[str, object], event: object) -> None:
    marker_path = fixture.get("marker_path")
    if not isinstance(marker_path, str) or not isinstance(event, str) or not event:
        return
    record = {"event": event}
    with Path(marker_path).open("a", encoding="ascii") as stream:
        stream.write(json.dumps(record, ensure_ascii=True, separators=(",", ":")) + "\n")


def _choose(fixture: dict[str, object], adb_args: list[str]) -> dict[str, object]:
    responses = fixture.get("responses", [])
    if not isinstance(responses, list):
        responses = []
    matches = [item for item in responses if isinstance(item, dict) and item.get("match") == adb_args]
    if not matches:
        fallback = fixture.get("default", {"returncode": 1})
        return fallback if isinstance(fallback, dict) else {"returncode": 1}

    state_path = fixture.get("state_path")
    if not isinstance(state_path, str) or len(matches) == 1:
        return matches[0]
    sequence_key = matches[0].get("sequence_key", json.dumps(adb_args, ensure_ascii=True, separators=(",", ":")))
    digest = hashlib.sha256(str(sequence_key).encode("utf-8")).hexdigest()[:20]
    folder = Path(state_path)
    folder.mkdir(parents=True, exist_ok=True)
    counter_path = folder / f"sequence-{digest}.count"
    try:
        occurrence = int(counter_path.read_text(encoding="ascii"))
    except (OSError, ValueError):
        occurrence = 0
    counter_path.write_text(str(occurrence + 1), encoding="ascii")
    return matches[min(occurrence, len(matches) - 1)]


def main() -> int:
    if len(sys.argv) < 3:
        return 2
    fixture_path = Path(sys.argv[1])
    adb_args = sys.argv[2:]
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    selected = _choose(fixture, adb_args)
    _marker(fixture, selected.get("start_marker"))
    if selected.get("sleep"):
        time.sleep(float(selected["sleep"]))

    stdout_chunks = _chunks(selected, "stdout")
    stderr_chunks = _chunks(selected, "stderr")
    gap = float(selected.get("chunk_delay_seconds", 0.0))
    for chunk in stdout_chunks:
        sys.stdout.buffer.write(chunk)
        sys.stdout.buffer.flush()
        if gap:
            time.sleep(gap)
    if not stdout_chunks:
        sys.stdout.buffer.write(_raw(selected, "stdout"))
        sys.stdout.buffer.flush()
    for chunk in stderr_chunks:
        sys.stderr.buffer.write(chunk)
        sys.stderr.buffer.flush()
        if gap:
            time.sleep(gap)
    if not stderr_chunks:
        sys.stderr.buffer.write(_raw(selected, "stderr"))
        sys.stderr.buffer.flush()

    if selected.get("trailing_sleep"):
        time.sleep(float(selected["trailing_sleep"]))
    if selected.get("hold_stdout_seconds"):
        # The grandchild inherits the transport pipes and deliberately keeps
        # them open after this parent process exits.
        holder = Path(__file__).with_name("fixtures") / "p0_pipe_holder.py"
        grandchild_marker = selected.get("grandchild_exit_marker")
        command = [sys.executable, str(holder), str(float(selected["hold_stdout_seconds"]))]
        marker_path = fixture.get("marker_path")
        if isinstance(grandchild_marker, str) and isinstance(marker_path, str):
            command.extend((marker_path, grandchild_marker))
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=None, stderr=None, close_fds=True)
    _marker(fixture, selected.get("exit_marker"))
    return int(selected.get("returncode", 0))


if __name__ == "__main__":
    raise SystemExit(main())
