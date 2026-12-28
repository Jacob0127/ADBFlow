"""In-memory whitelist parsers. Raw ADB text is never returned from these functions."""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any

from .redaction import masked_serial, opaque_alias, safe_model, safe_version, valid_serial
from .transport import PINNED_ADB_VERSION_LINE


_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_INVENTORY_STATES = {
    "device", "offline", "unauthorized", "no permissions", "authorizing",
    "recovery", "sideload", "bootloader", "host", "unknown",
}
_PACKAGES = ("com.google.android.gms", "com.google.android.gsf", "com.android.vending")


class ObservationTruth(Enum):
    """Closed three-state observation value; booleans are never a default."""

    POSITIVE = "POSITIVE"
    TRUSTED_NEGATIVE = "TRUSTED_NEGATIVE"
    UNKNOWN = "UNKNOWN"

    def __bool__(self) -> bool:
        raise TypeError("observation truth requires an explicit mapping")

    def to_optional_bool(self) -> bool | None:
        """Explicit compatibility adapter for an old bool|null surface."""
        if self is ObservationTruth.POSITIVE:
            return True
        if self is ObservationTruth.TRUSTED_NEGATIVE:
            return False
        return None

    @classmethod
    def from_optional_bool(cls, value: bool | None) -> "ObservationTruth":
        """Old false maps only to a trusted negative; None remains UNKNOWN."""
        if value is True:
            return cls.POSITIVE
        if value is False:
            return cls.TRUSTED_NEGATIVE
        return cls.UNKNOWN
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
        for token in tokens[2:]:
            key, sep, value = token.partition(":")
            if sep and key in ("model", "product", "device"):
                descriptors[key] = safe_model(value) or ""
        devices.append(InventoryDevice(
            raw_serial=serial,
            state=state,
            model=descriptors.get("model") or None,
            product=descriptors.get("product") or None,
            device=descriptors.get("device") or None,
            usb_eligible=state == "device" and valid_serial(serial),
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
    wifi_enabled: ObservationTruth
    associated_target: ObservationTruth
    has_usable_ip: ObservationTruth
    other_network_associated: ObservationTruth
    current_ssid_known: ObservationTruth
    observation_kind: "WifiObservationKind"


class WifiObservationKind(str, Enum):
    TARGET_POSITIVE = "TARGET_POSITIVE"
    SAFE_NEGATIVE = "SAFE_NEGATIVE"
    DISABLED = "DISABLED"
    CONFLICT = "CONFLICT"
    UNKNOWN = "UNKNOWN"


_WIFI_ON_PATTERNS = (
    r"^\s*(?:wi-fi|wifi)\s+is\s+enabled\s*$",
    r"^\s*(?:m?wifi[ _-]?enabled|wifi state)\s*[:=]\s*(?:true|1|enabled)\s*$",
    r"^\s*m?wifi[ _-]?state\s*[:=]\s*(?:wifi_state_enabled|enabled)\s*$",
)
_WIFI_OFF_PATTERNS = (
    r"^\s*(?:wi-fi|wifi)\s+is\s+disabled\s*$",
    r"^\s*(?:m?wifi[ _-]?enabled|wifi state)\s*[:=]\s*(?:false|0|disabled)\s*$",
    r"^\s*m?wifi[ _-]?state\s*[:=]\s*(?:wifi_state_disabled|disabled)\s*$",
)
_NON_CONNECTED_STATES = frozenset({"DISCONNECTED", "INACTIVE"})
_UNKNOWN_SSIDS = frozenset({"", "<unknown ssid>", "<none>", "unknown", "none"})


def _matches_line_patterns(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, text, re.I | re.M) is not None for pattern in patterns)


def _current_wifi_records(text: str) -> list[str]:
    records: list[str] = []
    for line in text.splitlines():
        match = re.match(r"^\s*(?:mWifiInfo|WifiInfo)\s*:\s*(.*)$", line, re.I)
        if match is not None:
            records.append(match.group(1))
    return records


def _parse_current_ip(value: str) -> tuple[ObservationTruth, str | None]:
    token = value.strip()
    if token.startswith("/"):
        token = token[1:]
    if not token or len(token) > 96 or any(ch.isspace() for ch in token):
        return ObservationTruth.UNKNOWN, None
    token = token.split("%", 1)[0]
    try:
        if "/" in token:
            interface = ipaddress.ip_interface(token)
            address = interface.ip
            if isinstance(interface, ipaddress.IPv4Interface) and interface.network.prefixlen < 31:
                if address in (interface.network.network_address, interface.network.broadcast_address):
                    return ObservationTruth.UNKNOWN, None
        else:
            address = ipaddress.ip_address(token)
    except ValueError:
        return ObservationTruth.UNKNOWN, None
    normalized = str(address)
    if address.is_unspecified:
        return ObservationTruth.TRUSTED_NEGATIVE, normalized
    if address.is_loopback or address.is_link_local or address.is_multicast or address.is_reserved:
        return ObservationTruth.UNKNOWN, None
    if isinstance(address, ipaddress.IPv4Address):
        bits = int(address)
        inverse = bits ^ 0xFFFFFFFF
        if bits == 0xFFFFFFFF or (bits != 0 and inverse != 0xFFFFFFFF and (inverse & (inverse + 1)) == 0):
            return ObservationTruth.UNKNOWN, None
    return ObservationTruth.POSITIVE, normalized


def _route_state(record: str, ip_state: ObservationTruth, ip_address: str | None) -> ObservationTruth:
    routes = re.findall(r"\b(?:Route|Routes|RouteInfo)\s*[:=]\s*([^,;\r\n]+)", record, re.I)
    if not routes:
        return ObservationTruth.TRUSTED_NEGATIVE
    if len(routes) != 1:
        return ObservationTruth.UNKNOWN
    route_state, route_address = _parse_current_ip(routes[0])
    if route_state is ObservationTruth.UNKNOWN or route_address is None:
        return ObservationTruth.UNKNOWN
    if ip_state is ObservationTruth.UNKNOWN or ip_address is None:
        return ObservationTruth.TRUSTED_NEGATIVE if route_state is ObservationTruth.TRUSTED_NEGATIVE else ObservationTruth.UNKNOWN
    return ObservationTruth.TRUSTED_NEGATIVE if route_address == ip_address else ObservationTruth.UNKNOWN


def _unknown_wifi(enabled: ObservationTruth = ObservationTruth.UNKNOWN) -> WifiSnapshot:
    unknown = ObservationTruth.UNKNOWN
    return WifiSnapshot(enabled, unknown, unknown, unknown, unknown, WifiObservationKind.UNKNOWN)


def parse_wifi_status(raw: bytes, target_ssid: str) -> WifiSnapshot | None:
    text = clean_text(raw)
    if text is None or not text.strip():
        return None
    enabled = _matches_line_patterns(text, _WIFI_ON_PATTERNS)
    disabled = _matches_line_patterns(text, _WIFI_OFF_PATTERNS)
    if enabled and disabled:
        return _unknown_wifi()
    if disabled:
        if re.search(r"\bSupplicant state\s*:\s*COMPLETED\b", text, re.I):
            return _unknown_wifi()
        return WifiSnapshot(
            wifi_enabled=ObservationTruth.TRUSTED_NEGATIVE,
            associated_target=ObservationTruth.TRUSTED_NEGATIVE,
            has_usable_ip=ObservationTruth.TRUSTED_NEGATIVE,
            other_network_associated=ObservationTruth.TRUSTED_NEGATIVE,
            current_ssid_known=ObservationTruth.TRUSTED_NEGATIVE,
            observation_kind=WifiObservationKind.DISABLED,
        )
    if not enabled:
        return _unknown_wifi()
    records = _current_wifi_records(text)
    if len(records) != 1:
        return _unknown_wifi(ObservationTruth.POSITIVE)
    record = records[0]
    ssid_matches = re.findall(r'\bSSID\s*:\s*(?:"([^"\r\n]*)"|([^,\r\n]+?))(?=\s*,\s*[A-Za-z]|\s*$)', record, re.I)
    states = re.findall(r"\bSupplicant state\s*:\s*([A-Za-z_-]+)", record, re.I)
    ips = re.findall(r"\bIP\s*:\s*([^,\r\n]+)", record, re.I)
    if len(ssid_matches) != 1 or len(states) != 1 or len(ips) != 1:
        return _unknown_wifi(ObservationTruth.POSITIVE)
    raw_ssid = ssid_matches[0][0] if ssid_matches[0][0] else ssid_matches[0][1].strip()
    unknown_ssid = raw_ssid.lower() in _UNKNOWN_SSIDS
    ssid_state = ObservationTruth.TRUSTED_NEGATIVE if unknown_ssid else ObservationTruth.POSITIVE
    supplicant = states[0].upper()
    ip_state, ip_address = _parse_current_ip(ips[0])
    route_state = _route_state(record, ip_state, ip_address)
    if route_state is ObservationTruth.UNKNOWN:
        return _unknown_wifi(ObservationTruth.POSITIVE)
    if supplicant in _NON_CONNECTED_STATES:
        if ip_state is ObservationTruth.POSITIVE:
            return _unknown_wifi(ObservationTruth.POSITIVE)
        if ip_state is ObservationTruth.TRUSTED_NEGATIVE:
            return WifiSnapshot(
                wifi_enabled=ObservationTruth.POSITIVE,
                associated_target=ObservationTruth.TRUSTED_NEGATIVE,
                has_usable_ip=ObservationTruth.TRUSTED_NEGATIVE,
                other_network_associated=ObservationTruth.TRUSTED_NEGATIVE,
                current_ssid_known=ssid_state,
                observation_kind=WifiObservationKind.SAFE_NEGATIVE,
            )
        return _unknown_wifi(ObservationTruth.POSITIVE)
    if supplicant != "COMPLETED" or unknown_ssid:
        return _unknown_wifi(ObservationTruth.POSITIVE)
    if raw_ssid != target_ssid:
        return WifiSnapshot(
            wifi_enabled=ObservationTruth.POSITIVE,
            associated_target=ObservationTruth.TRUSTED_NEGATIVE,
            has_usable_ip=ip_state,
            other_network_associated=ObservationTruth.POSITIVE,
            current_ssid_known=ObservationTruth.POSITIVE,
            observation_kind=WifiObservationKind.CONFLICT,
        )
    if ip_state is ObservationTruth.POSITIVE:
        return WifiSnapshot(
            wifi_enabled=ObservationTruth.POSITIVE,
            associated_target=ObservationTruth.POSITIVE,
            has_usable_ip=ObservationTruth.POSITIVE,
            other_network_associated=ObservationTruth.TRUSTED_NEGATIVE,
            current_ssid_known=ObservationTruth.POSITIVE,
            observation_kind=WifiObservationKind.TARGET_POSITIVE,
        )
    if ip_state is ObservationTruth.TRUSTED_NEGATIVE:
        return WifiSnapshot(
            wifi_enabled=ObservationTruth.POSITIVE,
            associated_target=ObservationTruth.POSITIVE,
            has_usable_ip=ObservationTruth.TRUSTED_NEGATIVE,
            other_network_associated=ObservationTruth.TRUSTED_NEGATIVE,
            current_ssid_known=ObservationTruth.POSITIVE,
            observation_kind=WifiObservationKind.CONFLICT,
        )
    return _unknown_wifi(ObservationTruth.POSITIVE)


def parse_airplane(raw: bytes) -> ObservationTruth:
    text = clean_text(raw)
    if text is None:
        return ObservationTruth.UNKNOWN
    value = text.strip()
    if value == "1":
        return ObservationTruth.POSITIVE
    if value == "0":
        return ObservationTruth.TRUSTED_NEGATIVE
    return ObservationTruth.UNKNOWN


def parse_proxy_setting(raw: bytes) -> ObservationTruth:
    text = clean_text(raw)
    if text is None:
        return ObservationTruth.UNKNOWN
    value = text.strip()
    if value in ("null", ":0", "0"):
        return ObservationTruth.TRUSTED_NEGATIVE
    if not value or len(value) > 512 or "\n" in value or "\r" in value:
        return ObservationTruth.UNKNOWN
    if re.fullmatch(r"(?:[A-Za-z0-9][A-Za-z0-9.-]*|\[[0-9A-Fa-f:]+\]):\d{1,5}", value):
        port = int(value.rsplit(":", 1)[1])
        return ObservationTruth.POSITIVE if 1 <= port <= 65535 else ObservationTruth.UNKNOWN
    if re.fullmatch(r"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]{1,500}", value):
        return ObservationTruth.POSITIVE
    if value in ("localhost", "proxy.local") or ("." in value and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}", value)):
        return ObservationTruth.POSITIVE
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return ObservationTruth.UNKNOWN
    return ObservationTruth.POSITIVE


@dataclass(frozen=True)
class ConflictObservation:
    vpn_active: ObservationTruth
    portal_suspected: ObservationTruth


_KNOWN_TRANSPORTS = frozenset({"wifi", "cellular", "ethernet", "vpn", "bluetooth", "wifi_aware", "lowpan"})


def parse_connectivity_conflicts(raw: bytes) -> ConflictObservation | None:
    text = clean_text(raw)
    if text is None or not text.strip():
        return None
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    vpn_active = False
    portal_suspected = False
    recognized_records = 0
    recognized_transport = False
    unrecognized = False
    for line in lines:
        if re.fullmatch(r"CAPTIVE[_ ]PORTAL(?:\s+NETWORK)?", line, re.I):
            portal_suspected = True
            continue
        if re.fullmatch(r"VPN\s+NETWORK", line, re.I):
            vpn_active = True
            continue
        record = re.fullmatch(r"NetworkAgentInfo(?:\s+\S+)?\s+transports\s*:\s*([A-Za-z0-9_ +,|\-]+)", line, re.I)
        if record is None:
            if re.search(r"\btype\s*:\s*VPN\b", line, re.I):
                vpn_active = True
                continue
            unrecognized = True
            continue
        transports = [token for token in re.split(r"[\s,|+\-]+", record.group(1).lower()) if token]
        if not transports or any(token not in _KNOWN_TRANSPORTS for token in transports):
            unrecognized = True
            continue
        recognized_transport = True
        recognized_records += 1
        if "vpn" in transports:
            vpn_active = True
    if vpn_active or portal_suspected:
        vpn_state = ObservationTruth.POSITIVE if vpn_active else ObservationTruth.UNKNOWN
        portal_state = ObservationTruth.POSITIVE if portal_suspected else ObservationTruth.UNKNOWN
        if not unrecognized and (vpn_active or recognized_transport):
            portal_state = ObservationTruth.POSITIVE if portal_suspected else ObservationTruth.TRUSTED_NEGATIVE
        return ConflictObservation(vpn_active=vpn_state, portal_suspected=portal_state)
    if unrecognized or recognized_records == 0:
        return ConflictObservation(ObservationTruth.UNKNOWN, ObservationTruth.UNKNOWN)
    return ConflictObservation(ObservationTruth.TRUSTED_NEGATIVE, ObservationTruth.TRUSTED_NEGATIVE)


@dataclass(frozen=True)
class WifiHelpSupport:
    status: ObservationTruth
    connect_open: ObservationTruth


def parse_wifi_help(raw: bytes) -> WifiHelpSupport | None:
    text = clean_text(raw)
    if text is None or not text.strip():
        return None
    lower = text.lower()
    lines = [line.strip() for line in lower.splitlines() if line.strip()]
    grammar_lines = [line for line in lines if line == "status" or "connect-network" in line]
    if not grammar_lines:
        return None
    has_status = any(line == "status" or line.startswith("status ") for line in lines)
    has_connect = any("connect-network" in line for line in lines)
    open_supported = has_connect and any(
        re.match(r"connect-network\b", line) is not None and re.search(r"\bopen\b", line) is not None
        for line in lines
    )
    return WifiHelpSupport(
        status=ObservationTruth.POSITIVE if has_status else ObservationTruth.TRUSTED_NEGATIVE,
        connect_open=ObservationTruth.POSITIVE if open_supported else ObservationTruth.TRUSTED_NEGATIVE,
    )


def parse_package_presence(raw: bytes) -> set[str] | None:
    text = clean_text(raw)
    if text is None:
        return None
    if re.search(r"permission denial|securityexception|requires android\.permission", text, re.I):
        return None
    if not text.strip():
        return set()
    found: set[str] = set()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = re.fullmatch(r"package:([A-Za-z][A-Za-z0-9_.]{1,254})", stripped)
        if match is None:
            return None
        if match.group(1) in _PACKAGES:
            found.add(match.group(1))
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
    observable: ObservationTruth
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
    return AccountObservation(observable=ObservationTruth.POSITIVE, google_type_count=sum(counts.values()))

