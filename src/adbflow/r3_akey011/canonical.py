"""Canonical JSON and strict primitive grammar for the r3 candidate.

This module is deterministic validation code only. It never opens real keys,
ACL-protected state, media, or provider handles.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import math
import re
from datetime import datetime
from typing import Any


class ValidationFailure(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def fail(code: str, message: str) -> None:
    raise ValidationFailure(code, message)


def _no_constant(value: str) -> None:
    raise ValidationFailure("JSON_NON_FINITE_NUMBER", value)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationFailure("JSON_DUPLICATE_KEY", key)
        result[key] = value
    return result


def parse_json(raw: bytes | str) -> Any:
    if isinstance(raw, bytes):
        try:
            raw = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise ValidationFailure("JSON_UTF8_INVALID", str(exc)) from exc
    try:
        return json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_no_constant)
    except ValidationFailure:
        raise
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ValidationFailure("JSON_PARSE_INVALID", str(exc)) from exc


def _check_json_value(value: Any) -> None:
    if value is None or isinstance(value, (str, bool)):
        return
    if type(value) is int:
        return
    if type(value) is float:
        if not math.isfinite(value):
            fail("JSON_NON_FINITE_NUMBER", "non-finite float")
        return
    if isinstance(value, list):
        for item in value:
            _check_json_value(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if type(key) is not str:
                fail("JSON_KEY_NOT_STRING", repr(key))
            _check_json_value(item)
        return
    fail("JSON_TYPE_UNSUPPORTED", type(value).__name__)


def canonical_v1_bytes(record: Any) -> bytes:
    """The frozen 6dea canonical V1 encoding."""
    _check_json_value(record)
    return json.dumps(
        record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def canonical_v1_text(record: Any) -> str:
    return canonical_v1_bytes(record).decode("utf-8")


def sha256_hex(raw: bytes | str) -> str:
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def domain_hash(domain: str, raw: bytes) -> str:
    return sha256_hex(domain.encode("ascii") + b"\x00" + raw)


def strict_b64url_decode(value: Any, byte_length: int | None = None, *, minimum: int = 1) -> bytes:
    if type(value) is not str or not value or re.fullmatch(r"[A-Za-z0-9_-]+", value) is None:
        fail("BASE64URL_CANONICAL_INVALID", "empty, padding, or non-alphabet character")
    if len(value) % 4 == 1:
        fail("BASE64URL_CANONICAL_INVALID", "length modulo four equals one")
    try:
        raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (binascii.Error, ValueError) as exc:
        raise ValidationFailure("BASE64URL_CANONICAL_INVALID", str(exc)) from exc
    if base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii") != value:
        fail("BASE64URL_CANONICAL_INVALID", "non-zero unused bits or non-canonical spelling")
    if len(raw) < minimum or (byte_length is not None and len(raw) != byte_length):
        fail("BASE64URL_BYTE_LENGTH_INVALID", f"decoded length {len(raw)}")
    return raw


def b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
TIME_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}Z$")
SID_RE = re.compile(r"^S-1-5-21-[0-9]+-[0-9]+-[0-9]+-[0-9]+$")


def is_uuid(value: Any) -> bool:
    return type(value) is str and UUID_RE.fullmatch(value) is not None


def is_hex64(value: Any) -> bool:
    return type(value) is str and HEX64_RE.fullmatch(value) is not None


def utc_time(value: Any, field: str = "time") -> datetime:
    if type(value) is not str or TIME_RE.fullmatch(value) is None:
        fail("T_TIME_INVALID", field)
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError as exc:
        raise ValidationFailure("T_TIME_INVALID", f"{field}: {exc}") from exc


def positive_int(value: Any) -> bool:
    return type(value) is int and value >= 1


def nonnegative_int(value: Any) -> bool:
    return type(value) is int and value >= 0


# DER/SPKI structural checks. These prove syntax and curve/size membership,
# not possession, custody, CNG/TPM properties, or signature authenticity.
P256_P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
P256_A = P256_P - 3
P256_B = 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B
P256_N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551


def _der_tlv(data: bytes, offset: int = 0) -> tuple[int, bytes, int]:
    if offset >= len(data):
        fail("DER_TRUNCATED", "missing tag")
    tag = data[offset]
    offset += 1
    if offset >= len(data):
        fail("DER_TRUNCATED", "missing length")
    first = data[offset]
    offset += 1
    if first < 0x80:
        length = first
    else:
        count = first & 0x7F
        if count == 0 or count > 4 or offset + count > len(data):
            fail("DER_LENGTH_INVALID", "non-canonical or truncated length")
        if data[offset] == 0:
            fail("DER_LENGTH_INVALID", "leading-zero length")
        length = int.from_bytes(data[offset : offset + count], "big")
        if length < 0x80:
            fail("DER_LENGTH_INVALID", "long form for short length")
        offset += count
    end = offset + length
    if end > len(data):
        fail("DER_TRUNCATED", "body exceeds input")
    return tag, data[offset:end], end


def _der_one(data: bytes, expected_tag: int) -> bytes:
    tag, body, end = _der_tlv(data, 0)
    if tag != expected_tag or end != len(data):
        fail("DER_STRUCTURE_INVALID", f"tag {tag:#x}, consumed {end}/{len(data)}")
    return body


def _der_positive_integer(body: bytes) -> int:
    if not body or body[0] & 0x80:
        fail("DER_INTEGER_INVALID", "empty or negative integer")
    if len(body) > 1 and body[0] == 0 and not (body[1] & 0x80):
        fail("DER_INTEGER_INVALID", "non-minimal leading zero")
    value = int.from_bytes(body, "big")
    if value <= 0:
        fail("DER_INTEGER_INVALID", "integer must be positive")
    return value


def parse_der_ecdsa_signature(value: Any) -> tuple[int, int]:
    raw = strict_b64url_decode(value, minimum=1)
    seq = _der_one(raw, 0x30)
    try:
        tag_r, r_body, off = _der_tlv(seq, 0)
        tag_s, s_body, end = _der_tlv(seq, off)
    except ValidationFailure as exc:
        raise ValidationFailure("T_SIG_DER_B64URL_INVALID", exc.message) from exc
    if tag_r != 0x02 or tag_s != 0x02 or end != len(seq):
        fail("T_SIG_DER_B64URL_INVALID", "expected exactly two INTEGER values")
    try:
        r = _der_positive_integer(r_body)
        s = _der_positive_integer(s_body)
    except ValidationFailure as exc:
        raise ValidationFailure("T_SIG_DER_B64URL_INVALID", exc.message) from exc
    if not (1 <= r < P256_N and 1 <= s < P256_N):
        fail("T_SIG_DER_B64URL_INVALID", "r or s outside P-256 order")
    return r, s


def _der_length(length: int) -> bytes:
    if length < 0x80:
        return bytes([length])
    raw = length.to_bytes((length.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(raw)]) + raw


def _der_wrap(tag: int, body: bytes) -> bytes:
    return bytes([tag]) + _der_length(len(body)) + body


def _der_int_body(value: int) -> bytes:
    raw = value.to_bytes(max(1, (value.bit_length() + 7) // 8), "big")
    return (b"\x00" + raw) if raw[0] & 0x80 else raw


def encode_der_ecdsa_signature(r: int, s: int) -> str:
    if not (1 <= r < P256_N and 1 <= s < P256_N):
        fail("DER_INTEGER_INVALID", "r/s outside P-256 order")
    seq = _der_wrap(0x02, _der_int_body(r)) + _der_wrap(0x02, _der_int_body(s))
    return b64url_encode(_der_wrap(0x30, seq))


def validate_ec_p256_spki(value: Any) -> bytes:
    raw = strict_b64url_decode(value, minimum=1)
    seq = _der_one(raw, 0x30)
    tag_a, alg, off = _der_tlv(seq, 0)
    tag_b, bit, end = _der_tlv(seq, off)
    expected_alg = bytes.fromhex("06072a8648ce3d0201") + bytes.fromhex("06082a8648ce3d030107")
    if tag_a != 0x30 or alg != expected_alg or tag_b != 0x03 or end != len(seq):
        fail("T_EC_P256_SPKI_B64URL_INVALID", "algorithm or sequence mismatch")
    if len(bit) != 66 or bit[0] != 0 or bit[1] != 4:
        fail("T_EC_P256_SPKI_B64URL_INVALID", "uncompressed P-256 point required")
    x = int.from_bytes(bit[2:34], "big")
    y = int.from_bytes(bit[34:66], "big")
    if x >= P256_P or y >= P256_P or (y * y - (x * x * x + P256_A * x + P256_B)) % P256_P:
        fail("T_EC_P256_SPKI_B64URL_INVALID", "point not on P-256")
    return raw


def validate_rsa3072_spki(value: Any) -> bytes:
    raw = strict_b64url_decode(value, minimum=1)
    seq = _der_one(raw, 0x30)
    tag_a, alg, off = _der_tlv(seq, 0)
    tag_b, bit, end = _der_tlv(seq, off)
    if tag_a != 0x30 or tag_b != 0x03 or end != len(seq):
        fail("T_RSA3072_SPKI_B64URL_INVALID", "outer structure invalid")
    alg_tag, alg_oid, alg_off = _der_tlv(alg, 0)
    alg_null_tag, alg_null, alg_end = _der_tlv(alg, alg_off)
    if alg_tag != 0x06 or alg_oid != bytes.fromhex("2a864886f70d010101") or alg_null_tag != 0x05 or alg_null or alg_end != len(alg):
        fail("T_RSA3072_SPKI_B64URL_INVALID", "rsaEncryption + NULL required")
    if not bit or bit[0] != 0:
        fail("T_RSA3072_SPKI_B64URL_INVALID", "BIT STRING padding invalid")
    rsa_seq = _der_one(bit[1:], 0x30)
    n_tag, n_body, n_off = _der_tlv(rsa_seq, 0)
    e_tag, e_body, e_end = _der_tlv(rsa_seq, n_off)
    if n_tag != 0x02 or e_tag != 0x02 or e_end != len(rsa_seq):
        fail("T_RSA3072_SPKI_B64URL_INVALID", "RSAPublicKey structure invalid")
    try:
        n = _der_positive_integer(n_body)
        e = _der_positive_integer(e_body)
    except ValidationFailure as exc:
        raise ValidationFailure("T_RSA3072_SPKI_B64URL_INVALID", exc.message) from exc
    if n.bit_length() != 3072 or e != 65537:
        fail("T_RSA3072_SPKI_B64URL_INVALID", "modulus must be 3072 bits and exponent 65537")
    return raw


def validate_t_relroot(value: Any) -> None:
    if type(value) is not str or not value or len(value) > 519:
        fail("T_RELROOT_INVALID", "string required")
    parts = value.split("/")
    if not (1 <= len(parts) <= 8) or any(not part for part in parts):
        fail("T_RELROOT_INVALID", "one through eight non-empty segments required")
    for part in parts:
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", part) is None or part.endswith("."):
            fail("T_RELROOT_INVALID", f"bad segment {part!r}")
        if re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.[A-Za-z0-9._-]*)?", part, re.IGNORECASE):
            fail("T_RELROOT_INVALID", f"Windows reserved name {part!r}")

