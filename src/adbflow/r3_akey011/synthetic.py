"""Deterministic synthetic DER signatures for TEST_ONLY parity fixtures."""
from __future__ import annotations

import hashlib
import hmac

from .canonical import P256_N, canonical_v1_bytes, encode_der_ecdsa_signature, parse_der_ecdsa_signature


def synthetic_sign(label: str, domain: str, raw: bytes) -> str:
    digest = hmac.new(("ADBFLOW_TEST_ONLY:" + label).encode("ascii"), domain.encode("ascii") + b"\x00" + raw, hashlib.sha256).digest()
    r = int.from_bytes(digest[:32], "big") % (P256_N - 1) + 1
    s = int.from_bytes(hashlib.sha256(digest + b":s").digest(), "big") % (P256_N - 1) + 1
    return encode_der_ecdsa_signature(r, s)


def sign_record(record: dict, signature_field: str, label: str, domain: str) -> dict:
    core = {key: value for key, value in record.items() if key != signature_field}
    record[signature_field] = synthetic_sign(label, domain, canonical_v1_bytes(core))
    return record


def verify_synthetic(record: dict, signature_field: str, label: str, domain: str) -> bool:
    value = record.get(signature_field)
    try:
        parse_der_ecdsa_signature(value)
    except Exception:
        return False
    core = {key: value_ for key, value_ in record.items() if key != signature_field}
    return hmac.compare_digest(value, synthetic_sign(label, domain, canonical_v1_bytes(core)))

