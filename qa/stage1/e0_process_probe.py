"""QA-owned fake executable for the frozen candidate SubprocessAdbTransport seam."""

from __future__ import annotations

import json
import os
import sys
import time


mode = sys.argv[1] if len(sys.argv) > 1 else "version"
if mode == "version":
    sys.stdout.write(
        "Android Debug Bridge version 1.0.41\n"
        "Version 37.0.3-16887417\n"
    )
    raise SystemExit(0)
if mode == "hang":
    time.sleep(60)
    raise SystemExit(0)
if mode == "spew":
    chunk = b"QA_FAKE_OUTPUT " + b"x" * 256 + b"\n"
    while True:
        sys.stdout.buffer.write(chunk)
        sys.stdout.buffer.flush()
if mode == "envcheck":
    # Report only fixed booleans, never inherited values.
    sys.stdout.write(
        json.dumps(
            {name: name in os.environ for name in ("ANDROID_SERIAL", "ADB_SERVER_SOCKET", "ADB_TRACE", "QA_SYNTHETIC_SSID")}
        )
    )
    raise SystemExit(0)
raise SystemExit(64)
