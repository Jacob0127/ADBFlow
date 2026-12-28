"""In-memory whitelist parsers. Raw ADB text is never returned from these functions."""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from typing import Any

from .redaction import masked_serial, opaque_alias, safe_model, safe_version, valid_serial
from .transport import PINNED_ADB_VERSION_LINE


_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_INVENTORY_STATES = {
    "device", "offline", "unauthorized", "no permissions", "authorizing",
    "recovery", "sideload", "bootloader", "host", "unknown",
}
_PACKAGES = ("com.google.android.gms", "com.google.android.gsf", "com.android.vending")
_GOOGLE_ACCOUNT_TYPES = ("com.google", "com.google.android.gms.auth.login.GoogleLogin")


def clean_text(raw: bytes) -> str | None:
    if not isinstance(raw, (bytes, bytearray)):
        return None
    try:
        text = bytes(raw).decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None
    return _ANSI.sub("", text).replace("\r\n", "\n").replace("\r", "\n")


def trusted_adb_version(raw: bytes) -> bool:
    text = clean_text(raw)
    return text is not None and "Android Debug Bridge version 1.0.41" in text and PINNED_ADB_VERSION_LINE in text


@dataclass(frozen=True)
class InventoryDevice:
    raw_serial: str
    state: str
    model: str | None
    product: str | None
    device: str | None
    usb_eligible: bool

    def safe(self) -> dict[str, Any]:
        return {
            "alias": opaque_alias(self.raw_serial),
            "masked_serial": masked_serial(self.raw_serial),
            "state": self.state,
            "model": self.model,
            "product": self.product,
            "device": self.device,
            "usb_eligible": self.usb_eligible,
        }


def _usb_candidate(serial: str) -> bool:
    lower = serial.lower()
    if not valid_serial(serial) or re.fullmatch(r"emulator-\d+", lower):
        return False
    return (
        not any(marker in lower for marker in ("_adb-tls", "._adb", "mdns", "_tcp", "emulator"))
        and ":" not in serial
    )


def parse_inventory(raw: bytes) -> list[InventoryDevice] | None:
    text = clean_text(raw)
    if text is None:
        return None
    lines = text.splitlines()
    try:
        start = next(index for index, line in enumerate(lines) if line.strip() == "List of devices attached")
    except StopIteration:
        return None
    devices: list[InventoryDevice] = []
    for line in lines[start + 1:]:
        if not line.strip():
            continue
        tokens = line.split()
        if len(tokens) < 2 or len(tokens[0]) > 256 or any(ord(ch) < 32 or ord(ch) > 126 for ch in tokens[0]):
            return None
        serial, state = tokens[0], tokens[1].lower()
        if state not in _INVENTORY_STATES:
            state = "unknown"
        descriptors: dict[str, str] = {}
        descriptor_ambiguous = False
        usb_evidence: list[str] = []
        for token in tokens[2:]:
            key, sep, value = token.partition(":")
            if sep and key in ("model", "product", "device", "usb"):
                if key == "usb":
                    usb_evidence.append(value)
                    continue
                normalized = safe_model(value) or ""
                if key in descriptors and descriptors[key] != normalized:
                    descriptor_ambiguous = True
                descriptors[key] = normalized
        usb_values_valid = (
            len(usb_evidence) == 1
            and re.fullmatch(r"[0-9A-Za-z.-]{1,64}", usb_evidence[0]) is not None
        )
        model = None if descriptor_ambiguous else descriptors.get("model") or None
        product = None if descriptor_ambiguous else descriptors.get("product") or None
        device = None if descriptor_ambiguous else descriptors.get("device") or None
        devices.append(InventoryDevice(
            raw_serial=serial,
            state=state,
            model=model,
            product=product,
            device=device,
            usb_eligible=state == "device" and _usb_candidate(serial) and usb_values_valid,
        ))
        if len(devices) > 256:
            return None
    return devices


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
    return safe_version(text.strip())


def parse_safe_model(raw: bytes) -> str | None:
    text = clean_text(raw)
    if text is None:
        return None
    value = safe_model(text.strip())
    return None if value == "[UNOBSERVED_MODEL]" else value


@dataclass(frozen=True)
class WifiSnapshot:
    wifi_enabled: bool
    associated_target: bool
    has_usable_ip: bool
    other_network_associated: bool
    current_ssid_known: bool
    observable: bool = True
    intermediate: bool = False
    evidence_enabled: bool = False
    evidence_disabled: bool = False
    evidence_connected: bool = False
    evidence_disconnected: bool = False
    evidence_associating: bool = False
    evidence_scanning: bool = False


def _extract_ssids(text: str) -> list[str]:
    found: list[str] = []
    for match in re.finditer(r'(?<![A-Za-z])SSID:\s*"([^"\n]*)"', text):
        found.append(match.group(1))
    for match in re.finditer(r"(?<![A-Za-z])SSID:\s*([^,\n]+)", text):
        value = match.group(1).strip().strip('"')
        if value not in found:
            found.append(value)
    for match in re.finditer(r'(?:Wi-?Fi is connected to|connected to)\s+"([^"\n]+)"', text, re.I):
        if match.group(1) not in found:
            found.append(match.group(1))
    return found


def _usable_ip(text: str) -> bool:
    candidates: list[str] = []
    for line in text.splitlines():
        lowered = line.lower()
        if "ip" not in lowered:
            continue
        for match in re.finditer(r"(?:^|[\s:=/])(\d{1,3}(?:\.\d{1,3}){3})(?:[\s/,]|$)", line):
            candidates.append(match.group(1))
        for match in re.finditer(r"(?:^|[\s:=/])([0-9a-fA-F:]{2,39})(?:[\s/,]|$)", line):
            token = match.group(1)
            if ":" in token:
                candidates.append(token)
    for candidate in candidates:
        try:
            address = ipaddress.ip_address(candidate)
        except ValueError:
            continue
        if address.is_unspecified or address.is_loopback or address.is_link_local or address.is_multicast:
            continue
        return True
    return False


def parse_wifi_status(raw: bytes, target_ssid: str) -> WifiSnapshot | None:
    text = clean_text(raw)
    if text is None:
        return None
    lower = text.lower()
    disabled = "wifi is disabled" in lower or "wifi_state_disabled" in lower or "mwifienabled: false" in lower
    enabled = "wifi is enabled" in lower or "wifi_state_enabled" in lower or "mwifienabled: true" in lower
    enabled_evidence, disabled_evidence = enabled, disabled
    if disabled:
        enabled = False
    if not enabled and not disabled:
        return None
    connected = (
        "supplicant state: completed" in lower
        or "supplicant state=completed" in lower
        or "connected/connected" in lower
        or re.search(r"\bstate\s*[:=]\s*connected\b", lower) is not None
        or "is connected to" in lower
    )
    disconnected = (
        re.search(r"\bsupplicant state\s*[:=]\s*(?:disconnected|inactive)\b", lower) is not None
        or re.search(r"\bstate\s*[:=]\s*(?:disconnected|inactive)\b", lower) is not None
    )
    associating = re.search(r"\bsupplicant state\s*[:=]\s*associating\b", lower) is not None
    scanning = re.search(r"\bsupplicant state\s*[:=]\s*(?:scanning|authenticating)\b", lower) is not None
    contradictory = sum((connected, disconnected, associating, scanning)) > 1
    power_conflict = enabled_evidence and disabled_evidence
    disabled_with_state = disabled_evidence and any((connected, disconnected, associating, scanning))
    intermediate = bool(
        (enabled_evidence or disabled_evidence)
        and (power_conflict or disabled_with_state or associating or scanning or contradictory)
    )
    ssids = _extract_ssids(text)
    known = [value for value in ssids if value and value.lower() not in ("<unknown ssid>", "<none>", "unknown", "none")]
    target_match = any(value == target_ssid for value in known)
    associated = bool(enabled and (connected or associating) and target_match)
    # A connected state without a trustworthy current SSID is not safe to auto-switch.
    ip_known = re.search(r"\bip(?:_address| address)?\s*[:=/]", lower) is not None
    usable_ip = bool(enabled and _usable_ip(text))
    other = bool(enabled and connected and known and not (target_match and len(known) == 1))
    observable = bool(
        not intermediate
        and (
            disabled and not enabled
            or enabled and (
                disconnected
                or connected and bool(known) and (not target_match or ip_known and usable_ip)
            )
        )
    )
    return WifiSnapshot(
        wifi_enabled=bool(enabled),
        associated_target=associated,
        has_usable_ip=usable_ip,
        other_network_associated=other,
        current_ssid_known=bool(known),
        observable=observable,
        intermediate=intermediate,
        evidence_enabled=enabled_evidence,
        evidence_disabled=disabled_evidence,
        evidence_connected=connected,
        evidence_disconnected=disconnected,
        evidence_associating=associating,
        evidence_scanning=scanning,
    )


def parse_airplane(raw: bytes) -> bool | None:
    text = clean_text(raw)
    if text is None:
        return None
    stripped = text.strip()
    if stripped == "1":
        return True
    if stripped == "0":
        return False
    return None


def parse_proxy_setting(raw: bytes) -> bool | None:
    text = clean_text(raw)
    if text is None:
        return None
    stripped = text.strip()
    if stripped in ("null", ":0", "0"):
        return False
    if not stripped:
        return None
    if re.search(r"error|exception|denied|unavailable|invalid|unknown", stripped, re.I):
        return None
    if len(stripped) <= 512 and "\n" not in stripped:
        return True
    return None


@dataclass(frozen=True)
class ConflictObservation:
    vpn_active: bool | None
    portal_suspected: bool | None
    airplane_mode_on: bool = False
    proxy_active: bool = False


def parse_connectivity_conflicts(raw: bytes) -> ConflictObservation | None:
    text = clean_text(raw)
    if text is None or not text.strip():
        return None
    lower = text.lower()
    if re.search(r"error|exception|denied|timeout|unavailable|unknown|truncated", lower):
        return None
    networks: set[str] = set()
    vpn_values: set[str] = set()
    portal_values: set[str] = set()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        network = re.fullmatch(
            r"networkagentinfo\s+transports?\s*[:=]\s*(wifi|mobile|ethernet|bluetooth|vpn)",
            stripped, re.I,
        )
        vpn = re.fullmatch(
            r"vpn(?:\s+transport)?\s*[:=]\s*(clear|none|inactive|absent|active|present|on|off)",
            stripped, re.I,
        )
        portal = re.fullmatch(
            r"captive(?:[\s_]+)?portal\s*[:=]\s*(clear|none|false|no|suspected|true|yes)",
            stripped, re.I,
        )
        if network:
            networks.add(network.group(1).lower())
        elif vpn:
            vpn_values.add(vpn.group(1).lower())
        elif portal:
            portal_values.add(portal.group(1).lower())
        else:
            return None
    if len(networks) != 1 or len(vpn_values) != 1 or len(portal_values) != 1:
        return None
    vpn = next(iter(vpn_values)) in ("active", "present", "on")
    portal = next(iter(portal_values)) in ("suspected", "true", "yes")
    return ConflictObservation(vpn_active=vpn, portal_suspected=portal)


@dataclass(frozen=True)
class WifiHelpSupport:
    status: bool
    connect_open: bool


def parse_wifi_help(raw: bytes) -> WifiHelpSupport | None:
    text = clean_text(raw)
    if text is None or not text.strip():
        return None
    lower = text.lower()
    has_connect = "connect-network" in lower
    open_supported = has_connect and re.search(r"connect-network[^\n]*(?:\bopen\b)", lower) is not None
    status_supported = re.search(r"(?:^|\n)\s*status(?:\s|$)", lower) is not None
    return WifiHelpSupport(status=status_supported, connect_open=open_supported)


def parse_package_presence(raw: bytes) -> set[str] | None:
    text = clean_text(raw)
    if text is None:
        return None
    found: set[str] = set()
    recognized = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("package:"):
            recognized = True
            name = stripped[len("package:"):]
            if name in _PACKAGES:
                found.add(name)
    if re.search(r"permission denial|securityexception", text, re.I):
        return None
    if not recognized:
        return None
    return found


def parse_package_versions(raw: bytes) -> tuple[str | None, int | None] | None:
    text = clean_text(raw)
    if text is None:
        return None
    name_match = re.search(r"versionName=([^\s]+)", text)
    code_match = re.search(r"versionCode=(\d{1,12})", text)
    version = safe_version(name_match.group(1)) if name_match else None
    code = int(code_match.group(1)) if code_match else None
    return version, code


@dataclass(frozen=True)
class AccountObservation:
    observable: bool
    google_type_count: int


def parse_google_account_checkin(raw: bytes) -> AccountObservation | None:
    text = clean_text(raw)
    if text is None:
        return None
    counts: dict[str, int] = {}
    generic_valid = False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        header = re.fullmatch(r"Accounts:\s*(\d{1,6})", line, re.I)
        if header:
            # A non-empty header alone may be the forbidden ordinary dump (which contains names).
            # Only explicit zero is safe without a checkin type/count line.
            generic_valid = int(header.group(1)) == 0
            continue
        for kind in _GOOGLE_ACCOUNT_TYPES:
            match = re.fullmatch(re.escape(kind) + r"\s*[:=,]\s*(\d{1,6})", line)
            if match:
                counts[kind] = max(counts.get(kind, 0), int(match.group(1)))
                generic_valid = True
                break
            reverse = re.fullmatch(r"(\d{1,6})\s*[,:= ]\s*" + re.escape(kind), line)
            if reverse:
                counts[kind] = max(counts.get(kind, 0), int(reverse.group(1)))
                generic_valid = True
                break
        if generic_valid:
            continue
        # Note only existence of another type/count line; its name and count are discarded.
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,100}\s*[:=,]\s*\d{1,6}", line):
            generic_valid = True
    if not generic_valid:
        return None
    return AccountObservation(observable=True, google_type_count=sum(counts.values()))

