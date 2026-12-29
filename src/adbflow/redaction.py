"""Conservative identifiers and producer-side redaction helpers."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets


_SERIAL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_ALIAS_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
_REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
_ACTION_RE = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
_PROCESS_IDENTITY_KEY = secrets.token_bytes(32)


def valid_serial(value: object) -> bool:
    # The baseline is local USB. Colons and adb-mdns names are deliberately excluded.
    return isinstance(value, str) and _SERIAL_RE.fullmatch(value) is not None


def valid_alias(value: object) -> bool:
    return isinstance(value, str) and _ALIAS_RE.fullmatch(value) is not None


def valid_ref(value: object) -> bool:
    return isinstance(value, str) and _REF_RE.fullmatch(value) is not None


def valid_action(value: object) -> bool:
    return isinstance(value, str) and _ACTION_RE.fullmatch(value) is not None


def valid_open_ssid(value: object) -> bool:
    """Allow only shell-simple SSIDs that can be a structured ADB shell argument."""
    if not isinstance(value, str) or not _REF_RE.fullmatch(value):
        return False
    try:
        return 1 <= len(value.encode("utf-8")) <= 32
    except UnicodeEncodeError:
        return False


def masked_serial(serial: str) -> str:
    digest = hmac.new(
        _PROCESS_IDENTITY_KEY,
        b"adbflow.ephemeral.mask.v2\0" + serial.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"[REDACTED_MAP_{digest[:16]}]"


def opaque_alias(serial: str) -> str:
    digest = hmac.new(
        _PROCESS_IDENTITY_KEY,
        b"adbflow.ephemeral.alias.v2\0" + serial.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"device-{digest[:10]}"


def canonical_device_key(serial: str) -> str:
    """Canonical application/transport identity; never derived from model or transport_id."""
    return hashlib.sha256(b"adbflow.lock.v1:usb:" + serial.encode("utf-8")).hexdigest()


def approval_digest(key: bytes, ssid: str) -> str:
    return hmac.new(key, b"adbflow.open-ssid.v1\0" + ssid.encode("utf-8"), hashlib.sha256).hexdigest()


def safe_model(value: str | None) -> str | None:
    if not value:
        return None
    lowered = value.lower()
    if any(marker in lowered for marker in ("serial", "password", "passphrase", "token", "secret")):
        return "[UNOBSERVED_MODEL]"
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._()+-]{0,63}", value):
        return value
    return "[UNOBSERVED_MODEL]"


def safe_version(value: str | None) -> str | None:
    if value and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,63}", value):
        return value
    return None


def valid_purpose(value: object) -> bool:
    if not isinstance(value, str):
        return False
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._:-]{0,79}", value) is None:
        return False
    return "timeprice" not in value.lower()

