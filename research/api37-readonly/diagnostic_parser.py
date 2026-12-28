"""Bounded, sanitized interpretation for the API37 read-only research profile.

Command output is untrusted bytes. Raw bytes may exist only in this module's
in-memory capture objects. Everything returned for evidence is made from fixed
enumerations, booleans, counts, and the minimum parsed values needed for a
read-only diagnostic. No function here invokes ADB.
"""

from __future__ import annotations

from dataclasses import dataclass
import re


PARSER_VERSION = "api37-readonly-sanitizer-v1"
OUTPUT_LIMIT_BYTES = 64 * 1024
TIMEOUT_SECONDS = 3.0

DIAGNOSTIC_CLASSES = (
    "PERMISSION_DENIED_CLUE",
    "SERVICE_UNAVAILABLE_CLUE",
    "SELINUX_CLUE",
    "SYNTAX_CLUE",
    "NOT_FOUND",
    "UNCLASSIFIED_DISCARD",
)

COMMAND_BASENAMES = (
    "cmd", "wifi", "pm", "settings", "dumpsys", "getprop", "id", "getenforce",
)

KNOWN_TRANSPORT_STATES = frozenset({
    "device", "offline", "unauthorized", "no permissions", "authorizing",
    "recovery", "sideload", "bootloader", "host", "unknown",
})

GOOGLE_ACCOUNT_TYPES = (
    "com.google", "com.google.android.gms.auth.login.GoogleLogin",
)

_PERMISSION_MARKERS = (
    b"permission denied", b"permission denial", b"securityexception",
    b"requires android.permission", b"insufficient permissions", b"device unauthorized",
)
_SERVICE_MARKERS = (
    b"service unavailable", b"service not available", b"service does not exist",
    b"no such service", b"can't find service", b"can\xe2\x80\x99t find service",
    b"wifi service is not available", b"failed to get wifi", b"nullpointerexception",
)
_SELINUX_MARKERS = (
    b"avc: denied", b"avc:  denied", b"selinux", b"/sys/fs/selinux", b"enforcing mode",
)
_SYNTAX_MARKERS = (
    b"usage:", b"unknown option", b"invalid option", b"unrecognized option",
    b"invalid argument", b"incorrect usage", b"syntax error",
)
_NOT_FOUND_MARKERS = (b"not found", b"no such file or directory", b"unknown command")


@dataclass(frozen=True)
class RawCapture:
    """An in-memory result; repr deliberately omits the untrusted byte payloads."""

    status: str
    initiated: bool
    returncode: int | None
    stdout: bytes
    stderr: bytes
    stdout_bytes: int
    stderr_bytes: int
    overflow: bool
    duration_bucket: str
    collector_error: bool = False

    def __repr__(self) -> str:
        return (
            f"RawCapture(status={self.status!r}, initiated={self.initiated!r}, "
            f"returncode={self.returncode!r}, stdout_bytes={self.stdout_bytes}, "
            f"stderr_bytes={self.stderr_bytes}, overflow={self.overflow!r}, "
            f"duration_bucket={self.duration_bucket!r}, collector_error={self.collector_error!r})"
        )


def duration_bucket(elapsed_seconds: float) -> str:
    """Map a local measurement to a fixed bucket without retaining exact timing."""

    if elapsed_seconds < 0.050:
        return "<50ms"
    if elapsed_seconds < 0.250:
        return "50-249ms"
    if elapsed_seconds < 1.000:
        return "250-999ms"
    return ">=1000ms"


def byte_flags(data: bytes) -> list[str]:
    """Return content-free rejection flags in a fixed order."""

    flags: list[str] = []
    if b"\x00" in data:
        flags.append("NUL_PRESENT")
    if b"\x1b" in data:
        flags.append("ANSI_PRESENT")
    if any(value < 0x20 and value not in (0x09, 0x0A, 0x0D) for value in data) or b"\x7f" in data:
        flags.append("CONTROL_PRESENT")
    try:
        data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        flags.append("INVALID_UTF8")
    return flags


def diagnostic_classes(stdout: bytes, stderr: bytes) -> list[str]:
    """Classify only fixed clue families; never return a matched fragment."""

    combined = (stdout + b"\n" + stderr).lower()
    classes: list[str] = []
    if any(marker in combined for marker in _PERMISSION_MARKERS):
        classes.append("PERMISSION_DENIED_CLUE")
    if any(marker in combined for marker in _SERVICE_MARKERS):
        classes.append("SERVICE_UNAVAILABLE_CLUE")
    if any(marker in combined for marker in _SELINUX_MARKERS):
        classes.append("SELINUX_CLUE")
    if any(marker in combined for marker in _SYNTAX_MARKERS):
        classes.append("SYNTAX_CLUE")
    if any(marker in combined for marker in _NOT_FOUND_MARKERS):
        classes.append("NOT_FOUND")
    if combined.strip() and not classes:
        classes.append("UNCLASSIFIED_DISCARD")
    return classes


def sanitize_transport_result(capture: RawCapture) -> tuple[dict[str, object], bool]:
    """Build evidence for a capture and say whether parsing is safe.

    The internal boolean is true only for a clean, bounded, normally exited
    capture with no content anomaly.
    """

    stdout_flags = byte_flags(capture.stdout) if not capture.overflow else []
    stderr_flags = byte_flags(capture.stderr) if not capture.overflow else []
    discard_flags = list(dict.fromkeys(stdout_flags + stderr_flags))

    status = capture.status
    if capture.overflow and status == "exited":
        status = "output_limit"
    if capture.collector_error and status == "exited":
        status = "exception"

    safe_exit = status == "exited" and not capture.overflow and not discard_flags
    record: dict[str, object] = {
        "status": status,
        "initiated": bool(capture.initiated),
        "returncode": capture.returncode if status == "exited" else None,
        "stdout_bytes": int(capture.stdout_bytes),
        "stderr_bytes": int(capture.stderr_bytes),
        "timeout_seconds": TIMEOUT_SECONDS,
        "duration_bucket": capture.duration_bucket,
        "output_limit_hit": bool(capture.overflow),
        "byte_discard_flags": discard_flags,
        "diagnostic_classes": diagnostic_classes(capture.stdout, capture.stderr) if safe_exit else [],
        "parser_version": PARSER_VERSION,
    }
    return record, safe_exit


def clean_text(raw: bytes) -> str | None:
    """Decode only after the sanitizer has established cleanliness."""

    if byte_flags(raw):
        return None
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_transport_state(raw: bytes) -> str | None:
    text = clean_text(raw)
    if text is None:
        return None
    value = text.strip().lower()
    return value if value in KNOWN_TRANSPORT_STATES else None


def parse_uid(raw: bytes) -> int | None:
    text = clean_text(raw)
    if text is None:
        return None
    match = re.fullmatch(r"\s*(\d{1,6})\s*", text)
    return int(match.group(1)) if match else None


def parse_sdk(raw: bytes) -> int | None:
    text = clean_text(raw)
    if text is None:
        return None
    match = re.fullmatch(r"\s*(\d{2})\s*", text)
    return int(match.group(1)) if match else None


def parse_release(raw: bytes) -> str | None:
    text = clean_text(raw)
    if text is None:
        return None
    value = text.strip()
    return value if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,63}", value) else None


def parse_enforce(raw: bytes) -> str | None:
    text = clean_text(raw)
    if text is None:
        return None
    value = text.strip().lower()
    return value if value in ("enforcing", "permissive", "disabled") else None


def parse_command_path(raw: bytes, basename: str) -> dict[str, object]:
    """Whitelist only fixed basenames under Android's known system bin dirs."""

    if basename not in COMMAND_BASENAMES:
        return {"found": False, "normalized_system_dir": None, "path_status": "BASENAME_NOT_WHITELISTED", "discarded": True}
    text = clean_text(raw)
    if text is None:
        return {"found": False, "normalized_system_dir": None, "path_status": "OUTPUT_DISCARDED", "discarded": True}
    value = text.strip()
    if not value:
        return {"found": False, "normalized_system_dir": None, "path_status": "NOT_FOUND", "discarded": False}
    for directory, label in (("bin", "SYSTEM_BIN"), ("xbin", "SYSTEM_XBIN")):
        if re.fullmatch(r"/system/" + directory + r"/" + re.escape(basename), value):
            return {"found": True, "normalized_system_dir": label, "path_status": "KNOWN_SYSTEM_BIN_BASENAME", "discarded": False}
    return {"found": False, "normalized_system_dir": None, "path_status": "UNEXPECTED_PATH_DISCARDED", "discarded": True}


def parse_wifi_help(raw: bytes) -> dict[str, object]:
    text = clean_text(raw)
    if text is None:
        return {"observable": False, "status_option_observed": False, "connect_network_observed": False, "open_security_with_connect_observed": False}
    lower = text.lower()
    connect = "connect-network" in lower
    status = re.search(r"\bstatus\b", lower) is not None
    open_with = connect and re.search(r"connect-network[^\n]*(?:\bopen\b)", lower) is not None
    return {
        "observable": bool(connect or status or "usage:" in lower),
        "status_option_observed": bool(status),
        "connect_network_observed": bool(connect),
        "open_security_with_connect_observed": bool(open_with),
    }


def parse_wifi_status(raw: bytes) -> dict[str, object]:
    """Reduce possibly identifying WiFi output to presence/state booleans only."""

    text = clean_text(raw)
    if text is None:
        return {"observable": False, "wifi_enabled_observed": False, "wifi_disabled_observed": False, "completed_connection_marker_observed": False, "ssid_label_present": False, "bssid_label_present": False, "ip_label_present": False}
    lower = text.lower()
    enabled = "wifi is enabled" in lower or "wifi_state_enabled" in lower or "mwifienabled: true" in lower
    disabled = "wifi is disabled" in lower or "wifi_state_disabled" in lower or "mwifienabled: false" in lower
    completed = (
        "supplicant state: completed" in lower
        or "supplicant state=completed" in lower
        or "connected/connected" in lower
        or re.search(r"\bstate\s*[:=]\s*connected\b", lower) is not None
    )
    ssid = re.search(r"(?:^|[^a-z])ssid\s*[:=]", lower) is not None
    bssid = re.search(r"(?:^|[^a-z])bssid\s*[:=]", lower) is not None
    ip_label = re.search(r"(?:^|[^a-z])(?:ip(?:v4|v6)?[ _]?address|ip[ _]?addr|ip)\s*[:=]", lower) is not None
    return {
        "observable": bool(enabled or disabled or completed or ssid or bssid or ip_label),
        "wifi_enabled_observed": bool(enabled),
        "wifi_disabled_observed": bool(disabled),
        "completed_connection_marker_observed": bool(completed),
        "ssid_label_present": bool(ssid),
        "bssid_label_present": bool(bssid),
        "ip_label_present": bool(ip_label),
    }


def parse_global_toggle(raw: bytes) -> str | None:
    text = clean_text(raw)
    if text is None:
        return None
    value = text.strip().lower()
    if value == "1":
        return "VALUE_1"
    if value == "0":
        return "VALUE_0"
    if value == "null":
        return "NULL_SETTING"
    return None


def parse_proxy_setting(raw: bytes) -> dict[str, object]:
    """Classify proxy output without retaining addresses or hostnames."""

    text = clean_text(raw)
    if text is None:
        return {"observable": False, "setting_class": "OUTPUT_DISCARDED", "value_retained": False}
    value = text.strip().lower()
    if not value:
        setting_class = "EMPTY_NOT_INTERPRETED"
    elif value == "null":
        setting_class = "NULL_SETTING"
    elif value == ":0":
        setting_class = "DISABLED_MARKER"
    else:
        setting_class = "NONEMPTY_VALUE_REDACTED"
    return {"observable": setting_class != "EMPTY_NOT_INTERPRETED", "setting_class": setting_class, "value_retained": False}


def parse_single_package_query(raw: bytes, package: str) -> dict[str, object]:
    if package not in ("com.google.android.gms", "com.google.android.gsf", "com.android.vending"):
        return {"observable": False, "matching_package_line_observed": False, "absence_inferred": False, "unrecognized_lines_discarded": True}
    text = clean_text(raw)
    if text is None:
        return {"observable": False, "matching_package_line_observed": False, "absence_inferred": False, "unrecognized_lines_discarded": True}
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    wanted = "package:" + package
    matching = any(line == wanted for line in lines)
    unexpected = any(line != wanted for line in lines)
    return {
        "observable": bool(matching),
        "matching_package_line_observed": bool(matching),
        "absence_inferred": False,
        "query_scope_consistent": not unexpected,
        "unexpected_lines_discarded_count": sum(1 for line in lines if line != wanted),
    }


def parse_connectivity(raw: bytes) -> dict[str, object]:
    """Report shape-level booleans only; connectivity dumps are treated as sensitive."""

    text = clean_text(raw)
    if text is None:
        return {"observable": False, "nonempty_line_count": 0, "wifi_marker_observed": False, "network_marker_observed": False, "redacted_sensitive_field_marker_observed": False}
    lines = [line for line in text.splitlines() if line.strip()]
    lower = text.lower()
    wifi_marker = re.search(r"\bwifi\b|wi-fi", lower) is not None
    network_marker = re.search(r"\b(?:networkagent|transport_info|active_network|ethernet|vpn|cellular|default_network)\b", lower) is not None
    sensitive_marker = re.search(r"(?:ip(?:v4|v6)?address|ipaddress|macaddress|mac_address|bssid|ssid|linkaddress)\s*[:=]", lower) is not None
    return {
        "observable": bool(lines),
        "nonempty_line_count": len(lines),
        "wifi_marker_observed": bool(wifi_marker),
        "network_marker_observed": bool(network_marker),
        "redacted_sensitive_field_marker_observed": bool(sensitive_marker),
    }


def parse_google_account_checkin(raw: bytes) -> dict[str, object]:
    """Count only fixed Google type families; discard account names and addresses."""

    text = clean_text(raw)
    if text is None:
        return {"observable": False, "format_recognized": False, "generic_zero_accounts_header_observed": False, "google_type_count": None, "discarded_non_google_lines_count": 0}
    counts: dict[str, int] = {}
    generic_valid = False
    zero_header = False
    discarded = 0
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        header = re.fullmatch(r"Accounts:\s*(\d{1,6})", line, re.I)
        if header:
            if int(header.group(1)) == 0:
                generic_valid = True
                zero_header = True
            continue
        recognized = False
        for kind in GOOGLE_ACCOUNT_TYPES:
            match = re.fullmatch(re.escape(kind) + r"\s*[:=,]\s*(\d{1,6})", line, re.I)
            if match:
                counts[kind] = max(counts.get(kind, 0), int(match.group(1)))
                generic_valid = True
                recognized = True
                break
            reverse = re.fullmatch(r"(\d{1,6})\s*[,:= ]\s*" + re.escape(kind), line, re.I)
            if reverse:
                counts[kind] = max(counts.get(kind, 0), int(reverse.group(1)))
                generic_valid = True
                recognized = True
                break
        if recognized:
            continue
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,100}\s*[:=,]\s*\d{1,6}", line):
            generic_valid = True
        discarded += 1
    return {
        "observable": bool(generic_valid),
        "format_recognized": bool(generic_valid),
        "generic_zero_accounts_header_observed": bool(zero_header),
        "google_type_count": sum(counts.values()) if generic_valid else None,
        "discarded_non_google_lines_count": discarded,
    }


_MAC_RE = re.compile(r"(?i)(?<![0-9a-f])(?:[0-9a-f]{2}:){5}[0-9a-f]{2}(?![0-9a-f])")
_IPV4_RE = re.compile(r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)")
_IPV6_RE = re.compile(r"(?i)(?<![0-9a-f:])(?:[0-9a-f]{1,4}:){3,7}[0-9a-f]{1,4}(?![0-9a-f:])")
_EMAIL_RE = re.compile(r"(?i)[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}")
_SECRET_FIELD_RE = re.compile(r"(?i)(?:\bssid|\bbssid|\bip(?:v4|v6)?address\b|\bipaddress\b|\bpassword\b|\btoken\b|\bcookie\b)\s*[:=]\s*[^\s,}]", re.ASCII)


def evidence_safety_violations(evidence: dict[str, object], raw_serial: str | None = None) -> list[str]:
    """Scan final evidence for accidental raw identifiers or secrets.

    Returns only fixed codes. Callers must refuse to write evidence on a hit.
    """

    import json

    encoded = json.dumps(evidence, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    violations: list[str] = []
    if raw_serial and len(raw_serial) >= 4 and raw_serial in encoded:
        violations.append("RAW_SERIAL_PRESENT")
    if _MAC_RE.search(encoded):
        violations.append("MAC_LIKE_VALUE_PRESENT")
    if _IPV4_RE.search(encoded):
        violations.append("IPV4_LIKE_VALUE_PRESENT")
    if _IPV6_RE.search(encoded):
        violations.append("IPV6_LIKE_VALUE_PRESENT")
    if _EMAIL_RE.search(encoded):
        violations.append("EMAIL_LIKE_VALUE_PRESENT")
    if _SECRET_FIELD_RE.search(encoded):
        violations.append("SENSITIVE_FIELD_VALUE_PRESENT")
    return sorted(set(violations))
