"""M7 Option 1 installation identity, keyed device_ref and local secure primitives."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import RFC_4122, UUID, uuid4

from .contracts import CONTRACT
from .redaction import canonical_device_key
from .runtime_schema import HEX64, definition_valid, parse_rfc3339, utc_now, canonical_v1_bytes
from .state import SecureStateRoot, StateSecurityError, _is_linklike


CONTRACT_ID = "adbflow-phase1-v2-hardened-r1"
SCHEMA_VERSION = "2.1"
KEY_PATH = "auth/authority-map.key"
COMMITMENT_NAME = "authority-map.commitment.json"
COMMITMENT_DOMAIN = b"adbflow.install.key_commitment.v1\x00"
DEVICE_REF_DOMAIN = b"adbflow.install.device_ref.v1\x00"
DISPLAY_DOMAIN = b"adbflow.install.identity.v2\x00"
KEY_BYTES = 32


class KeyState(str, Enum):
    VIRGIN_ELIGIBLE = "VIRGIN_ELIGIBLE"
    COMPLETE_MATCH = "COMPLETE_MATCH"
    INCOMPLETE_KEY_ONLY = "INCOMPLETE_KEY_ONLY"
    INCOMPLETE_VERIFIER_ONLY = "INCOMPLETE_VERIFIER_ONLY"
    MISMATCH = "EXACT32_KEY_VERIFIER_MISMATCH"
    UNAVAILABLE = "R1_FOOTPRINT_MISSING_KEY_OR_VERIFIER"
    PATH_OR_ACL_ERROR = "KEY_OR_VERIFIER_PATH_OR_ACL_ERROR"


class IdentityError(StateSecurityError):
    """Fixed internal failure; never carries key material or filesystem text."""


def valid_hex64(value: object) -> bool:
    return type(value) is str and HEX64.fullmatch(value) is not None


def valid_device_ref(value: object) -> bool:
    return valid_hex64(value)


def key_commitment(key: bytes) -> str:
    if type(key) is not bytes or len(key) != KEY_BYTES:
        raise IdentityError("installation key")
    return hmac.new(key, COMMITMENT_DOMAIN, hashlib.sha256).hexdigest()


def device_ref_for_key(key: bytes, canonical: str) -> str:
    if type(key) is not bytes or len(key) != KEY_BYTES or not valid_hex64(canonical):
        raise IdentityError("device_ref input")
    return hmac.new(key, DEVICE_REF_DOMAIN + canonical.encode("ascii"), hashlib.sha256).hexdigest()


def display_for_key(key: bytes, serial: str) -> tuple[str, str]:
    if type(key) is not bytes or len(key) != KEY_BYTES or type(serial) is not str:
        raise IdentityError("keyed display input")
    try:
        serial_bytes = serial.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise IdentityError("keyed display input") from exc
    digest = hmac.new(key, DISPLAY_DOMAIN + serial_bytes, hashlib.sha256).hexdigest()
    return f"device-{digest[16:26]}", f"[REDACTED_HMAC_{digest[:16]}]"


def new_opaque_uuid4(reserved: set[str] | None = None, *, attempts: int = 8) -> str:
    """Generate a fresh OS-CSPRNG UUIDv4 and enforce the bounded collision policy."""
    used = reserved or set()
    for _ in range(attempts):
        candidate = str(uuid4())
        if candidate not in used:
            # uuid.uuid4 is backed by os.urandom on supported Python runtimes.
            parsed = UUID(candidate)
            if parsed.version != 4 or parsed.variant != RFC_4122:
                continue
            return candidate
    raise IdentityError("opaque fact id collision limit")


def keyed_device_record(
    key: bytes, serial: str, *, model: str | None = None, identity_verified: bool = False
) -> dict[str, Any]:
    canonical = canonical_device_key(serial)
    alias, masked = display_for_key(key, serial)
    record = {
        "device_ref": device_ref_for_key(key, canonical),
        "alias": alias,
        "masked_serial": masked,
        "transport": "usb",
        "model": model,
        "identity_verified": bool(identity_verified),
    }
    if not definition_valid(record, "keyed_device_object"):
        raise IdentityError("keyed device object")
    return record


def commitment_sidecar(
    key: bytes,
    *,
    created_at: datetime,
    provisioning_kind: str = "VIRGIN_PROVISIONING",
    source_evidence_sha256: str | None = None,
) -> dict[str, Any]:
    if not valid_hex64(source_evidence_sha256) and source_evidence_sha256 is not None:
        raise IdentityError("commitment source evidence")
    timestamp = utc_now(created_at).isoformat(timespec="microseconds").replace("+00:00", "Z")
    value = {
        "record_type": "installation_identity_key_commitment",
        "schema_version": SCHEMA_VERSION,
        "contract_id": CONTRACT_ID,
        "key_path": KEY_PATH,
        "key_byte_length": KEY_BYTES,
        "hmac_algorithm": "HMAC-SHA-256",
        "hmac_domain": "adbflow.install.key_commitment.v1\\x00",
        "commitment_bytes": 32,
        "commitment_hex": key_commitment(key),
        "comparison": "CONSTANT_TIME_FULL_32_BYTES",
        "provisioning_kind": provisioning_kind,
        "source_evidence_sha256": source_evidence_sha256,
        "created_at": timestamp,
        "never_public": True,
    }
    if not definition_valid(value, "installation_key_commitment"):
        raise IdentityError("commitment sidecar")
    return value


def _directory_has_entries(path: Path) -> bool:
    if not path.exists():
        return False
    if _is_linklike(path) or not path.is_dir():
        raise IdentityError("state footprint path")
    try:
        with os.scandir(path) as entries:
            next(entries)
    except StopIteration:
        return False
    return True


class InstallationIdentity:
    """Single persistent installation key; read/derive never provisions or repairs."""

    def __init__(self, state: SecureStateRoot) -> None:
        self._state = state

    def _raw_key(self) -> bytes | None:
        data = self._state.read_bytes("auth", "authority-map.key", max_bytes=KEY_BYTES)
        if data is None:
            return None
        if len(data) != KEY_BYTES:
            raise IdentityError("installation key length")
        return data

    def _raw_commitment(self) -> tuple[bytes | None, dict[str, Any] | None]:
        raw = self._state.read_bytes("auth", COMMITMENT_NAME, max_bytes=16384)
        if raw is None:
            return None, None
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise IdentityError("commitment json") from exc
        if type(parsed) is not dict or not definition_valid(parsed, "installation_key_commitment"):
            raise IdentityError("commitment schema")
        return raw, parsed

    def inspect(self) -> KeyState:
        try:
            key = self._raw_key()
            _raw, commitment = self._raw_commitment()
        except (IdentityError, StateSecurityError):
            return KeyState.PATH_OR_ACL_ERROR
        if key is None and commitment is None:
            return KeyState.VIRGIN_ELIGIBLE if self.is_virgin_installation() else KeyState.UNAVAILABLE
        if key is not None and commitment is None:
            return KeyState.INCOMPLETE_KEY_ONLY
        if key is None and commitment is not None:
            return KeyState.INCOMPLETE_VERIFIER_ONLY
        assert key is not None and commitment is not None
        expected = key_commitment(key)
        actual = commitment.get("commitment_hex")
        if type(actual) is not str or not hmac.compare_digest(expected, actual):
            return KeyState.MISMATCH
        return KeyState.COMPLETE_MATCH

    def require_verified_key(self) -> bytes:
        state = self.inspect()
        if state is not KeyState.COMPLETE_MATCH:
            raise IdentityError(state.value)
        key = self._raw_key()
        _raw, commitment = self._raw_commitment()
        if key is None or commitment is None:
            raise IdentityError("installation key missing")
        actual = commitment.get("commitment_hex")
        if type(actual) is not str or not hmac.compare_digest(key_commitment(key), actual):
            raise IdentityError("installation key commitment mismatch")
        return key

    def derive_device_ref(self, serial: str) -> str:
        key = self.require_verified_key()
        return device_ref_for_key(key, canonical_device_key(serial))

    def device_record(
        self, serial: str, *, model: str | None = None, identity_verified: bool = False
    ) -> dict[str, Any]:
        return keyed_device_record(
            self.require_verified_key(), serial, model=model, identity_verified=identity_verified
        )

    def verify_stored_ref(self, serial: str, stored_ref: object) -> bool:
        if not valid_device_ref(stored_ref):
            return False
        try:
            expected = self.derive_device_ref(serial)
        except (IdentityError, StateSecurityError):
            return False
        return hmac.compare_digest(expected, str(stored_ref))

    def is_virgin_installation(self) -> bool:
        """Check absence of every established-install footprint without writing."""
        try:
            auth = self._state.root / "auth"
            if auth.exists():
                if _is_linklike(auth) or not auth.is_dir():
                    raise IdentityError("auth directory")
                for entry in os.scandir(auth):
                    if _is_linklike(Path(entry.path)):
                        raise IdentityError("auth entry link")
                    if entry.name not in ("authority-map.key", COMMITMENT_NAME):
                        return False
            locks = self._state.root / "locks"
            if locks.exists():
                if _is_linklike(locks) or not locks.is_dir():
                    raise IdentityError("locks directory")
                for entry in os.scandir(locks):
                    if entry.name.endswith(".lock"):
                        continue
                    if _is_linklike(Path(entry.path)):
                        raise IdentityError("lock entry link")
                    return False
            for relative in ("intents", "intent-history"):
                path = self._state.root / relative
                if path.exists() and _directory_has_entries(path):
                    return False
            quarantine = self._state.root / "legacy-quarantine"
            if quarantine.exists():
                if _is_linklike(quarantine) or not quarantine.is_dir():
                    raise IdentityError("quarantine directory")
                if any(True for _ in os.scandir(quarantine)):
                    return False
            return True
        except IdentityError:
            raise
        except OSError as exc:
            raise IdentityError("installation footprint") from exc

    def assert_virgin_sources_absent(self) -> None:
        key = self._state.read_bytes("auth", "authority-map.key", max_bytes=KEY_BYTES)
        sibling = self._state.read_bytes("auth", COMMITMENT_NAME, max_bytes=16384)
        journal = self._state.read_bytes("auth", "authority-map.commitment.journal.json", max_bytes=131072)
        if key is not None or sibling is not None or journal is not None or not self.is_virgin_installation():
            raise IdentityError("installation is not virgin")

    def public_projection_for_stored_ref(self, stored_ref: object) -> str | None:
        """A public read may retain an already-stored full-width ref without a key."""
        return stored_ref if valid_device_ref(stored_ref) else None


def timestamp_equal(left: object, right: object) -> bool:
    try:
        return parse_rfc3339(left) == parse_rfc3339(right)
    except Exception:
        return False


def canonical_record_bytes(record: dict[str, Any]) -> bytes:
    return canonical_v1_bytes(record)
