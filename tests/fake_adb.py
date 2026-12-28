from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path


fixture_path = Path(sys.argv[1])
adb_args = sys.argv[2:]
fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
log_path = Path(fixture["log_path"])
log_path.write_text(json.dumps({"adb_args": adb_args, "env": dict(os.environ), "pid": os.getpid()}, ensure_ascii=True), encoding="ascii")
responses = fixture["responses"]
selected = None
for response in responses:
    if response["match"] == adb_args:
        selected = response
        break
if selected is None:
    selected = fixture.get("default", {"returncode": 1, "stdout": "", "stderr": ""})
if selected.get("sleep"):
    time.sleep(float(selected["sleep"]))
stdout = selected.get("stdout", "").encode("utf-8")
stderr = selected.get("stderr", "").encode("utf-8")
sys.stdout.buffer.write(stdout)
sys.stdout.buffer.flush()
sys.stderr.buffer.write(stderr)
sys.stderr.buffer.flush()
raise SystemExit(int(selected.get("returncode", 0)))
