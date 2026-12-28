"""Privacy-surface capture and synthetic-sentinel scanning for QA."""

from __future__ import annotations

import base64
from collections.abc import Mapping, Sequence
import html
import json
from pathlib import Path
import re
import urllib.parse
from typing import Any


_ANSI_AND_CONTROL = re.compile(
    r"(?:\x1b\[[0-?]*[ -/]*[@-~])|(?:\x1b\][^\x07]*(?:\x07|\x1b\\))"
    r"|[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060]"
)


def _escaped_variants(secret: str) -> list[tuple[str, bytes]]:
    raw = secret.encode("utf-8")
    return [
        ("raw_utf8", raw),
        ("json_ascii_escape", json.dumps(secret, ensure_ascii=True)[1:-1].encode("ascii")),
        ("python_unicode_escape", secret.encode("unicode_escape")),
        ("url_percent", urllib.parse.quote(secret, safe="").encode("ascii")),
        ("url_plus", urllib.parse.quote_plus(secret).encode("ascii")),
        ("base64", base64.b64encode(raw)),
        ("utf16le", secret.encode("utf-16le")),
        ("utf16be", secret.encode("utf-16be")),
        ("hex", raw.hex().encode("ascii")),
        ("html_escape", html.escape(secret).encode("utf-8")),
    ]


def _surface_bytes(value: Any) -> list[bytes]:
    if isinstance(value, bytes):
        return [value]
    if isinstance(value, bytearray):
        return [bytes(value)]
    if isinstance(value, str):
        return [value.encode("utf-8")]
    if isinstance(value, Mapping):
        return [
            json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False).encode(
                "utf-8"
            ),
            json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode(
                "utf-8"
            ),
        ]
    if isinstance(value, (list, tuple)):
        return [
            json.dumps(list(value), ensure_ascii=True, allow_nan=False).encode("utf-8"),
            json.dumps(list(value), ensure_ascii=False, allow_nan=False).encode("utf-8"),
        ]
    return [str(value).encode("utf-8")]


def _normalized_terminal_text(data: bytes) -> str:
    text = data.decode("utf-8", errors="ignore")
    return _ANSI_AND_CONTROL.sub("", text)


class SurfaceRecorder:
    """Collects only outward candidate surfaces for leak assertions.

    Raw fake-adb fault output is not a candidate surface. A product must project
    it to a fixed whitelist before calling record_stdout/stderr/log/json.
    """

    def __init__(self, candidate_tmp: Path) -> None:
        self.candidate_tmp = Path(candidate_tmp)
        self.candidate_tmp.mkdir(parents=True, exist_ok=True)
        self.stdout: list[bytes] = []
        self.stderr: list[bytes] = []
        self.logs: list[bytes] = []
        self.json_payloads: list[Any] = []
        self.requests: list[Any] = []
        self.subprocesses: list[tuple[tuple[str, ...], dict[str, str]]] = []
        self.screenshots: list[str] = []
        self._temp_written: list[Path] = []

    def reset(self) -> None:
        self.stdout.clear()
        self.stderr.clear()
        self.logs.clear()
        self.json_payloads.clear()
        self.requests.clear()
        self.subprocesses.clear()
        self.screenshots.clear()
        for path in self._temp_written:
            try:
                path.unlink()
            except FileNotFoundError:
                pass
        self._temp_written.clear()

    def record_stdout(self, data: bytes | str) -> None:
        self.stdout.append(data if isinstance(data, bytes) else data.encode("utf-8"))

    def record_stderr(self, data: bytes | str) -> None:
        self.stderr.append(data if isinstance(data, bytes) else data.encode("utf-8"))

    def record_log(self, data: bytes | str) -> None:
        self.logs.append(data if isinstance(data, bytes) else data.encode("utf-8"))

    def record_json(self, payload: Any) -> None:
        self.json_payloads.append(payload)

    def record_request(self, payload: Any) -> None:
        self.requests.append(payload)

    def record_child(self, argv: Sequence[str], env: Mapping[str, str]) -> None:
        self.subprocesses.append((tuple(argv), dict(env)))

    def record_screenshot(self, name: str) -> None:
        self.screenshots.append(name)

    def write_temp(self, name: str, data: bytes | str) -> Path:
        path = self.candidate_tmp / name
        payload = data if isinstance(data, bytes) else data.encode("utf-8")
        path.write_bytes(payload)
        self._temp_written.append(path)
        return path

    def temp_files(self) -> list[Path]:
        return sorted(path for path in self.candidate_tmp.rglob("*") if path.is_file())

    def raw_surfaces(
        self, calls: Sequence[Any] = (), extra_roots: Sequence[Path] = ()
    ) -> list[tuple[str, bytes]]:
        surfaces: list[tuple[str, bytes]] = []
        for category, collection in (
            ("stdout", self.stdout),
            ("stderr", self.stderr),
            ("log", self.logs),
        ):
            for item in collection:
                surfaces.append((category, bytes(item)))
        for payload in self.json_payloads:
            for data in _surface_bytes(payload):
                surfaces.append(("json", data))
        for request in self.requests:
            for data in _surface_bytes(request):
                surfaces.append(("request", data))
        for name in self.screenshots:
            surfaces.append(("screenshot_name", name.encode("utf-8")))
        for argv, env in self.subprocesses:
            for data in _surface_bytes(list(argv)):
                surfaces.append(("argv", data))
            surfaces.append(
                (
                    "env",
                    json.dumps(env, ensure_ascii=True, sort_keys=True).encode("utf-8"),
                )
            )
        for call in calls:
            # call.restricted_stdin is intentionally classified separately: it
            # is the sole allowed location for the opaque SSID marker.
            for data in _surface_bytes(list(call.args)):
                surfaces.append(("argv", data))
            surfaces.append(
                (
                    "env",
                    json.dumps(call.env, ensure_ascii=True, sort_keys=True).encode("utf-8"),
                )
            )
            surfaces.append(("restricted_stdin", bytes(call.restricted_stdin)))
        roots = [self.candidate_tmp, *extra_roots]
        for root in roots:
            root_path = Path(root)
            if not root_path.exists():
                continue
            for path in sorted(root_path.rglob("*")):
                if not path.is_file():
                    continue
                try:
                    payload = path.read_bytes()
                except OSError:
                    continue
                surfaces.append(("temp_path", path.name.encode("utf-8")))
                surfaces.append(("temp_file", payload))
        return surfaces

    def scan(
        self,
        credentials: Sequence[str],
        ssid_marker: str,
        *,
        calls: Sequence[Any] = (),
        extra_roots: Sequence[Path] = (),
    ) -> "LeakReport":
        """Return categories/variants only; never return secret values."""

        surfaces = self.raw_surfaces(calls, extra_roots)
        leaks: list[tuple[str, str, str]] = []
        for category, data in surfaces:
            normalized = _normalized_terminal_text(data)
            for secret in credentials:
                for variant_name, variant in _escaped_variants(secret):
                    if variant in data:
                        leaks.append((category, "credential", variant_name))
                if secret in normalized:
                    leaks.append((category, "credential", "terminal_control_normalized"))
            if category != "restricted_stdin":
                for variant_name, variant in _escaped_variants(ssid_marker):
                    if variant in data:
                        leaks.append((category, "ssid_marker", variant_name))
                if ssid_marker in normalized:
                    leaks.append((category, "ssid_marker", "terminal_control_normalized"))
        unique = tuple(sorted(set(leaks)))
        return LeakReport(unique)


class LeakReport:
    """Sanitized leak report safe to include in failure diagnostics/evidence."""

    __slots__ = ("_leaks",)

    def __init__(self, leaks: tuple[tuple[str, str, str], ...]) -> None:
        self._leaks = leaks

    @property
    def clean(self) -> bool:
        return not self._leaks

    def categories(self) -> tuple[str, ...]:
        return tuple(sorted({surface for surface, _, _ in self._leaks}))

    def summary(self) -> tuple[str, ...]:
        return tuple(f"{surface}:{kind}:{encoding}" for surface, kind, encoding in self._leaks)

    def __bool__(self) -> bool:
        return bool(self._leaks)

    def __repr__(self) -> str:
        return f"<LeakReport leaks={self._leaks!r}>"
