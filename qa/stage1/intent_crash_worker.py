"""Child-process boundary fixture: armed intent, fake dispatch, then hard kill.

The parent supplies a synthetic SSID through this worker's stdin pipe only.
After the fake ADB child reports exit zero, the worker atomically marks the
intent dispatched, emits one control line, and waits to be killed. It never
marks the intent resolved or emits a product outcome.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time

from .fixtures import overwrite_buffer
from .intents import IntentStore
from .process_support import BoundedProcessRunner, fake_adb_argv, safe_process_env


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--intent-dir", required=True)
    parser.add_argument("--audit-dir", required=True)
    parser.add_argument("--state-file", required=True)
    parser.add_argument("--calls-file", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--namespace", default="qa-crash-boundary")
    args = parser.parse_args(argv)

    # Restricted one-line input arrives on stdin, never in this worker's argv.
    restricted = bytearray(sys.stdin.buffer.readline().rstrip(b"\r\n"))
    if not restricted:
        print("NO_RESTRICTED_INPUT", flush=True)
        return 65
    store = IntentStore(Path(args.intent_dir), Path(args.audit_dir), args.namespace)
    try:
        store.prepare(args.serial, "wifi.connect.open")
        adb_argv = [
            "-s",
            args.serial,
            "shell",
            "cmd",
            "wifi",
            "connect-open-from-stdin",
        ]
        runner = BoundedProcessRunner(timeout_s=2.0, max_capture_bytes=512)
        capture = runner.run(
            fake_adb_argv(Path(args.state_file), Path(args.calls_file), adb_argv),
            stdin_data=restricted,
            env=safe_process_env(),
        )
        overwrite_buffer(restricted)
        if capture.returncode != 0:
            print("NOT_DISPATCHED", flush=True)
            return 30
        store.mark_dispatched(args.serial)
        # Parent kills this process here: no resolution or final observation.
        print("DISPATCHED", flush=True)
        while True:
            time.sleep(0.1)
    except Exception:
        overwrite_buffer(restricted)
        # Never emit exception text that could include restricted input.
        print("QA_INTENT_WORKER_INTERNAL", flush=True)
        return 70


if __name__ == "__main__":
    raise SystemExit(main())
