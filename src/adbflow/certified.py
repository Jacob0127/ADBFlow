"""Frozen API/OEM certification matrix; the production release file is intentionally empty."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path


MATRIX_PATH = Path(__file__).with_name("certified_combos.json")


def oem_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


@dataclass(frozen=True)
class CertifiedMatrix:
    combos: frozenset[tuple[int, str]]

    @classmethod
    def production(cls) -> "CertifiedMatrix":
        data = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
        if data.get("schema_version") != "1.0" or not isinstance(data.get("combos"), list):
            return cls(frozenset())
        parsed: set[tuple[int, str]] = set()
        for item in data["combos"]:
            if isinstance(item, dict) and item.get("sdk") in range(30, 37) and isinstance(item.get("oem"), str):
                parsed.add((item["sdk"], oem_key(item["oem"])))
        return cls(frozenset(parsed))

    @classmethod
    def for_tests(cls, entries: list[dict[str, object]]) -> "CertifiedMatrix":
        return cls(frozenset((int(item["sdk"]), oem_key(str(item["oem"]))) for item in entries))

    def certifies(self, sdk: int, manufacturer: str) -> bool:
        return (sdk, oem_key(manufacturer)) in self.combos

