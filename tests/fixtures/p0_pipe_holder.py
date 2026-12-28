"""Grandchild used by P0 pipe-holder self-tests; writes only an external marker."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 2:
        return 2
    time.sleep(float(sys.argv[1]))
    if len(sys.argv) >= 4:
        with Path(sys.argv[2]).open("a", encoding="ascii") as stream:
            stream.write(json.dumps({"event": sys.argv[3]}, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
