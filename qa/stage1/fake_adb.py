"""QA-only process entry for the bounded fake adb seam.

Invoke explicitly as:
  python qa/stage1/fake_adb.py --state-file FILE --calls-file FILE
      --fault none|hang_before_apply|hang_after_apply|endless_output|echo_stdin
      -- <synthetic adb args>

This script never resolves or starts a real adb binary/server/device.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import time
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from qa.stage1.fixtures import FakeAdbTransport, FakeDeviceWorld, VirtualClock
else:
    from .fixtures import FakeAdbTransport, FakeDeviceWorld, VirtualClock


def _arguments(argv: list[str]) -> tuple[Path, Path, str, list[str]]:
    if "--" not in argv:
        raise ValueError("missing fixture separator")
    split = argv.index("--")
    controls = argv[:split]
    adb_args = argv[split + 1 :]
    values: dict[str, str] = {}
    index = 0
    while index < len(controls):
        name = controls[index]
        if name not in {"--state-file", "--calls-file", "--fault"} or index + 1 >= len(controls):
            raise ValueError("invalid fixture controls")
        values[name] = controls[index + 1]
        index += 2
    if set(values) != {"--state-file", "--calls-file", "--fault"}:
        raise ValueError("incomplete fixture controls")
    if values["--fault"] not in {
        "none", "hang_before_apply", "hang_after_apply", "endless_output", "echo_stdin"
    }:
        raise ValueError("unknown fixture fault")
    return Path(values["--state-file"]), Path(values["--calls-file"]), values["--fault"], adb_args


def _serial_from_args(args: list[str]) -> str | None:
    return args[1] if len(args) >= 2 and args[0] == "-s" else None


def _append_call(path: Path, serial: str | None, args: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "serial": serial,
        "args": args,
        # Restricted stdin is never persisted, including its byte length.
        "restricted_stdin_persisted": False,
    }
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=True, allow_nan=False))
        handle.write("\n")


def _emit_raw(result: Any) -> int:
    if result.stdout:
        sys.stdout.buffer.write(result.stdout)
        sys.stdout.buffer.flush()
    if result.stderr:
        sys.stderr.buffer.write(result.stderr)
        sys.stderr.buffer.flush()
    return int(result.returncode) if result.returncode is not None else 79


def main(argv: list[str] | None = None) -> int:
    try:
        state_file, calls_file, fault, adb_args = _arguments(
            list(sys.argv[1:] if argv is None else argv)
        )
    except Exception:
        sys.stderr.write("QA_FAKE_ADB_CONTROL_ERROR\n")
        return 64

    restricted_stdin = sys.stdin.buffer.read()
    serial = _serial_from_args(adb_args)
    try:
        world = FakeDeviceWorld.from_file(state_file)
    except Exception:
        sys.stderr.write("QA_FAKE_ADB_STATE_ERROR\n")
        return 65

    if fault == "endless_output":
        _append_call(calls_file, serial, adb_args)
        chunk = b"\x1b[33mQA_FAKE_ADB_BUSY " + (b"x" * 512) + b"\x1b[0m"
        while True:
            sys.stdout.buffer.write(chunk)
            sys.stdout.buffer.flush()
            time.sleep(0.001)

    if fault == "echo_stdin":
        _append_call(calls_file, serial, adb_args)
        # Deliberately untrusted raw output: it must be sanitized by a real
        # candidate before any outward surface or persisted evidence.
        raw = b"SUCCESS_LOOKING_NONZERO password=" + restricted_stdin + b"\n"
        return _emit_raw(
            type("Raw", (), {"stdout": raw, "stderr": b"echo=" + restricted_stdin, "returncode": 2})()
        )

    if fault == "hang_before_apply":
        _append_call(calls_file, serial, adb_args)
        while True:
            time.sleep(0.1)

    transport = FakeAdbTransport(world, VirtualClock())
    result = transport.execute(serial, adb_args, stdin=restricted_stdin, env={})
    try:
        world.save(state_file)
    except Exception:
        sys.stderr.write("QA_FAKE_ADB_SAVE_ERROR\n")
        return 66
    _append_call(calls_file, serial, adb_args)
    if fault == "hang_after_apply":
        while True:
            time.sleep(0.1)
    return _emit_raw(result)


if __name__ == "__main__":
    raise SystemExit(main())
