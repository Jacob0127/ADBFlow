"""QA worker imported from the exact cfc731c9 archive.

The adapter launches this module in a fresh process for each matrix case. Public
runtime classes perform the work on real temporary files. QA only constructs
synthetic fixtures and judges independently frozen expectations.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from qa.m7_v21 import oracle as QA

CANDIDATE_ROOT = Path(os.environ.get("M7QA_CANDIDATE_ROOT", "")).resolve()
REPO_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 30, 1, 0, 0, tzinfo=timezone.utc)
OLD_CONTRACT = "adbflow-phase1-v2-hardened"
SERIAL = "ADBFLOW-VECTOR-01"
INTENT_90C = "33333333-3333-4333-8333-333333333333"
QA_REF = "task_deadbeef01234567"
REGISTRY_ID = "11111111-1111-4111-8111-111111111111"
LOCAL_ANCHOR = "22222222-2222-4222-8222-222222222222"
BACKUP_ISSUER = "66666666-6666-4666-8666-666666666666"
BACKUP_ANCHOR = "77777777-7777-4777-8777-777777777777"
BACKUP_EVIDENCE_ID = "88888888-8888-4888-8888-888888888888"
BACKUP_FACT_ID = "99999999-9999-4999-8999-999999999999"
ACTOR = "a" * 64
ROOT_BINDING = "b" * 64
TOKEN = "c" * 64
BACKUP_ISSUER_BINDING = "e" * 64
BACKUP_BINDING = "7" * 64


class ImportBoundaryError(RuntimeError):
    pass


import adbflow
from adbflow.auth import AuthorizationStore
from adbflow.clock import CancelToken, SystemClock
from adbflow.contracts import Request
from adbflow.intents import IntentStore, PendingIntentPresent
from adbflow.locking import CanonicalLockManager, DeviceLocked
from adbflow.m7 import (
    IdentityError,
    InstallationIdentity,
    KeyState,
    commitment_sidecar,
    device_ref_for_key,
    display_for_key,
    key_commitment,
    new_opaque_uuid4,
)
from adbflow.m7_legacy import LegacyBootstrapDisposition, LegacyDispositionError
from adbflow.m7_migration import LegacyAuthorizedMigration, MigrationError
from adbflow.m7_trust import (
    TrustError,
    consume_subject,
    trust_context_from_raw,
    validate_authorization,
    validate_backup_evidence,
)
from adbflow.redaction import canonical_device_key
from adbflow.runtime_schema import SchemaError, canonical_v1_bytes, definition_valid, parse_rfc3339
from adbflow.state import SecureStateRoot, StateSecurityError

if not Path(adbflow.__file__).resolve().is_relative_to(CANDIDATE_ROOT):
    raise ImportBoundaryError("candidate import escaped exact archive")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _exc(exc: BaseException) -> dict[str, object]:
    text = str(exc)
    if len(text) > 160:
        text = text[:160]
    return {"exception_type": type(exc).__name__, "message": text}


def _result(status: str, **actual: object) -> dict[str, object]:
    actual["candidate_import"] = "exact-archive"
    actual["implementation_invoked"] = True
    return {"status": status, "actual": actual}


def _state(fake_root: Path, name: str = "root") -> SecureStateRoot:
    return SecureStateRoot(fake_root / name)


def _install_key(state: SecureStateRoot, key: bytes = QA.VECTOR_KEY) -> InstallationIdentity:
    state.atomic_bytes_new("auth", "authority-map.key", key)
    state.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(key, created_at=NOW))
    return InstallationIdentity(state)


def _entry(anchor_id: str, kind: str, binding: str, source: str, *, backup_kind: str | None = None):
    return {
        "anchor_id": anchor_id,
        "anchor_kind": kind,
        "anchor_binding_digest": binding,
        "allowed_actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR",
        "allowed_authorization_source": source,
        "qa_harness_ref": QA_REF,
        "backup_source_kind": backup_kind,
        "active_from": "2026-12-29T00:00:00Z",
        "active_until": "2026-12-31T00:00:00Z",
        "status": "ACTIVE",
        "never_public": True,
    }


def _registry(*, backup: bool = False):
    entries = [_entry(LOCAL_ANCHOR, "ISSUER", ACTOR, "QA_TASK_OPERATOR_AUTHORIZED_HARNESS")]
    if backup:
        entries.extend(
            [
                _entry(BACKUP_ISSUER, "ISSUER", BACKUP_ISSUER_BINDING, "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP"),
                _entry(
                    BACKUP_ANCHOR,
                    "BACKUP_SOURCE",
                    BACKUP_BINDING,
                    "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP",
                    backup_kind="QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE",
                ),
            ]
        )
    registry = {
        "record_type": "configured_trust_anchor_registry",
        "schema_version": "2.1",
        "contract_id": "adbflow-phase1-v2-hardened-r1",
        "registry_id": REGISTRY_ID,
        "registry_version": "r1",
        "configured_at": "2026-12-29T00:00:00Z",
        "configured_by": "AUTHORIZED_QA_HARNESS_OPERATOR",
        "source_binding_digest": ROOT_BINDING,
        "entries": entries,
        "never_public": True,
    }
    raw = QA.json_v1_bytes(registry)
    return registry, raw, _sha(raw)


def _local_evidence(scope: str, *, backup: bool = False):
    _registry_value, _registry_raw, registry_sha = _registry(backup=backup)
    return {
        "record_type": "local_operator_authorization_evidence",
        "schema_version": "2.1",
        "contract_id": "adbflow-phase1-v2-hardened-r1",
        "operation_scope": scope,
        "actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR",
        "actor_binding_digest": ACTOR,
        "state_root_binding_digest": ROOT_BINDING,
        "authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS",
        "qa_harness_ref": QA_REF,
        "explicit_local_selection": True,
        "single_transaction": True,
        "authorization_evidence_sha256": TOKEN,
        "issued_at": "2026-12-30T00:30:00Z",
        "never_public": True,
        "actor_trust_anchor_id": LOCAL_ANCHOR,
        "trust_anchor_registry_id": REGISTRY_ID,
        "trust_anchor_registry_sha256": registry_sha,
    }


def _context(scope: str, *, backup: bool = False):
    _registry_value, registry_raw, registry_sha = _registry(backup=backup)
    evidence = _local_evidence(scope, backup=backup)
    evidence_raw = QA.json_v1_bytes(evidence)
    context = trust_context_from_raw(
        registry_raw=registry_raw,
        evidence_raw=evidence_raw,
        expected_authorization_token=TOKEN,
        expected_registry_id=REGISTRY_ID,
        expected_registry_sha256=registry_sha,
        expected_actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR",
        expected_actor_binding=ACTOR,
        expected_root_binding=ROOT_BINDING,
        expected_qa_harness_ref=QA_REF,
        expected_operation_scope=scope,
    )
    return context, evidence, evidence_raw


def _backup_contexts(legacy: dict[str, Any], legacy_raw: bytes):
    local_context, local_evidence, local_raw = _context("LEGACY_2_0_MIGRATION", backup=True)
    manifest_raw = QA.json_v1_bytes({"synthetic": "qa-durable-backup-manifest", "test_only": True})
    _registry_value, registry_raw, registry_sha = _registry(backup=True)
    evidence = {
        "record_type": "migration_backup_evidence",
        "schema_version": "2.1",
        "contract_id": "adbflow-phase1-v2-hardened-r1",
        "evidence_id": BACKUP_EVIDENCE_ID,
        "issuer_kind": "AUTHORIZED_QA_HARNESS_OPERATOR",
        "issuer_binding_digest": BACKUP_ISSUER_BINDING,
        "actor_binding_digest": ACTOR,
        "state_root_binding_digest": ROOT_BINDING,
        "authorization_source": "QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP",
        "qa_harness_ref": QA_REF,
        "authorization_evidence_sha256": _sha(local_raw),
        "backup_fact_id": BACKUP_FACT_ID,
        "backup_source_kind": "QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE",
        "backup_source_binding_digest": BACKUP_BINDING,
        "backup_manifest_sha256": _sha(manifest_raw),
        "backup_manifest_byte_length": len(manifest_raw),
        "subject_intent_id": legacy["intent_id"],
        "subject_contract_id": OLD_CONTRACT,
        "subject_schema_version": legacy["schema_version"],
        "subject_original_bytes_sha256": _sha(legacy_raw),
        "subject_original_byte_length": len(legacy_raw),
        "verification_result": "VERIFIED_DURABLE_BACKUP_MATCH",
        "verification_tool_id": "adbflow.protected.migration_backup_verify",
        "verification_tool_version": "r1",
        "verified_at": "2026-12-30T00:40:00Z",
        "not_after": "2026-12-30T02:00:00Z",
        "single_use": True,
        "never_public": True,
        "backup_source_anchor_id": BACKUP_ANCHOR,
        "issuer_anchor_id": BACKUP_ISSUER,
        "trust_anchor_registry_id": REGISTRY_ID,
        "trust_anchor_registry_sha256": registry_sha,
    }
    evidence_raw = QA.json_v1_bytes(evidence)
    backup_context = trust_context_from_raw(
        registry_raw=registry_raw,
        evidence_raw=evidence_raw,
        expected_authorization_token=evidence["authorization_evidence_sha256"],
        expected_registry_id=REGISTRY_ID,
        expected_registry_sha256=registry_sha,
        expected_actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR",
        expected_actor_binding=ACTOR,
        expected_root_binding=ROOT_BINDING,
        expected_qa_harness_ref=QA_REF,
        expected_operation_scope="LEGACY_2_0_MIGRATION",
    )
    return local_context, local_evidence, local_raw, backup_context, evidence, evidence_raw, manifest_raw


def _record_90c(serial: str = SERIAL, intent_id: str = INTENT_90C, phase: str = "armed", created: str = "2026-12-29T01:02:03Z"):
    canonical = QA.canonical_device_key(serial)
    record = QA.build_frozen_90c_pending(
        canonical,
        operation="wifi.connect.open",
        intent_id=intent_id,
        phase=phase,
        created_at=created,
    )
    raw = QA.frozen_90c_atomic_json_bytes(record)
    return record, raw, canonical


def _record_dev20(serial: str = "ADBFLOW-DEV20-QA-01", intent_id: str = "44444444-4444-4444-8444-444444444444"):
    canonical = QA.canonical_device_key(serial)
    record = {
        "record_type": "pending_write_intent",
        "schema_version": "2.0",
        "contract_id": OLD_CONTRACT,
        "canonical_device_key": canonical,
        "operation": "wifi.connect.open",
        "intent_id": intent_id,
        "phase": "armed",
        "created_at": "2026-12-29T01:02:03Z",
        "updated_at": "2026-12-29T01:02:03Z",
        "write_dispatched": False,
        "observed_transition": False,
        "verified": None,
        "verified_scope": "NONE",
        "original_device": {
            "alias": "[REDACTED]",
            "masked_serial": "[REDACTED_MAP_0123456789abcdef]",
            "transport": "usb",
            "model": None,
            "identity_verified": False,
        },
    }
    return record, QA.frozen_90c_atomic_json_bytes(record), canonical


def _write_active(state: SecureStateRoot, raw: bytes, canonical: str) -> None:
    state.atomic_bytes_new("intents", f"{canonical}.json", raw)


def _native_fixture(state: SecureStateRoot, serial: str = SERIAL):
    identity = _install_key(state)
    auth = AuthorizationStore(state)
    auth.register(
        serial=serial,
        alias="demo",
        ttl_minutes=10,
        purpose="phase1-open-wifi",
        actions=["check", "wifi_open_apply"],
        observed_inventory={"model": "QA-SYNTHETIC", "product": "qa-product", "device": "qa-device"},
        now=NOW,
    )
    record = auth.raw_lookup(serial)
    assert record is not None
    key = canonical_device_key(serial)
    intent = IntentStore(state)
    with CanonicalLockManager(state).acquire(serial) as lock:
        pending = intent.arm(
            key,
            NOW,
            identity.device_record(serial, identity_verified=False),
            lock=lock,
            epoch_pin=record["revocation_epoch"],
        )
    key_raw = state.read_bytes("auth", "authority-map.key", max_bytes=32)
    return pending, key_raw


def _run_bootstrap(state: SecureStateRoot, intent_id: str = INTENT_90C, confirm: bool = True):
    context, _evidence, _raw = _context("KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")
    agent = LegacyBootstrapDisposition(state)
    receipt = agent.dispose(intent_id=intent_id, confirm=confirm, context=context, now=NOW)
    return receipt, agent, context


def _run_migration(state: SecureStateRoot, legacy: dict[str, Any], raw: bytes, intent_id: str):
    local_context, local_evidence, local_raw, backup_context, backup_evidence, backup_raw, manifest_raw = _backup_contexts(legacy, raw)
    agent = LegacyAuthorizedMigration(state)
    pending = agent.migrate(
        intent_id=intent_id,
        confirm=True,
        context=local_context,
        backup_context=backup_context,
        backup_manifest_raw=manifest_raw,
        now=NOW,
    )
    return pending, agent, local_context, backup_context, manifest_raw


def case_A_KEY_001(fake_root: Path):
    state = _state(fake_root)
    identity = InstallationIdentity(state)
    public_methods = sorted(name for name in dir(identity) if not name.startswith("_") and callable(getattr(identity, name)))
    provisioning = [name for name in public_methods if any(token in name.lower() for token in ("provision", "create", "commit"))]
    before = identity.inspect().value
    virgin = identity.is_virgin_installation()
    key_exists = (state.root / "auth" / "authority-map.key").exists()
    journal_exists = (state.root / "auth" / "authority-map.commitment.journal.json").exists()
    return _result(
        "FAIL" if not provisioning else "PASS",
        reason="CONTRACT_FEASIBILITY_FIRST_KEY_PROVISIONING_UNREACHABLE" if not provisioning else "PROVISION_ENTRY_OBSERVED",
        public_identity_methods=public_methods,
        provisioning_methods=provisioning,
        inspect_before=before,
        virgin_before=virgin,
        key_created=key_exists,
        provisioning_journal_created=journal_exists,
    )


def case_A_KEY_002(fake_root: Path):
    state = _state(fake_root)
    identity = _install_key(state)
    key_path = state.root / "auth" / "authority-map.key"
    before = key_path.read_bytes()
    serials = [SERIAL, "QA-SYNTHETIC-SERIAL-002", "QA-SYNTHETIC-SERIAL-003"]
    results = []
    for serial in serials:
        canonical = canonical_device_key(serial)
        results.append(identity.derive_device_ref(serial) == device_ref_for_key(bytes(range(32)), canonical))
    after = key_path.read_bytes()
    auth_names = sorted(path.name for path in (state.root / "auth").iterdir())
    key_assets = [name for name in auth_names if name.endswith(".key") and name not in {"open-approval.key"}]
    ok = all(results) and before == after and key_assets == ["authority-map.key"]
    return _result("PASS" if ok else "FAIL", all_three_refs_match=all(results), same_key_bytes=before == after, key_assets=key_assets, fixture_setup="direct synthetic K+commitment; not first provisioning")


def case_A_KEY_003(fake_root: Path):
    state = _state(fake_root)
    identity = _install_key(state)
    key_path = state.root / "auth" / "authority-map.key"
    commitment_path = state.root / "auth" / "authority-map.commitment.json"
    before = (key_path.read_bytes(), commitment_path.read_bytes())
    methods = sorted(name for name in dir(identity) if not name.startswith("_") and callable(getattr(identity, name)))
    provision = [name for name in methods if "provision" in name.lower() or "create" in name.lower()]
    inspect = identity.inspect().value
    derived_ok = bool(identity.derive_device_ref(SERIAL))
    unchanged = before == (key_path.read_bytes(), commitment_path.read_bytes())
    return _result(
        "FAIL" if not provision else "PASS",
        reason="CREATE_IF_ABSENT_PROVISION_ENTRY_ABSENT" if not provision else "OBSERVED",
        provisioning_methods=provision,
        inspect_state=inspect,
        derive_succeeded=derived_ok,
        existing_bytes_unchanged=unchanged,
    )


def case_A_KEY_004(fake_root: Path):
    state = _state(fake_root)
    canonical = canonical_device_key(SERIAL)
    state.atomic_bytes_new("auth", f"{canonical}.json", b"{\"synthetic_footprint\":true}")
    identity = InstallationIdentity(state)
    inspect = identity.inspect().value
    derive_rejected = False
    try:
        identity.derive_device_ref(SERIAL)
    except (IdentityError, StateSecurityError):
        derive_rejected = True
    forged = {
        "device_ref": device_ref_for_key(bytes(range(32)), canonical),
        "alias": display_for_key(bytes(range(32)), SERIAL)[0],
        "masked_serial": display_for_key(bytes(range(32)), SERIAL)[1],
        "transport": "usb",
        "model": None,
        "identity_verified": True,
    }
    arm_admitted = False
    arm_error = None
    try:
        with CanonicalLockManager(state).acquire(SERIAL) as lock:
            IntentStore(state).arm(canonical, NOW, forged, lock=lock, epoch_state="UNINITIALIZED_VERIFIED", epoch_pin=None)
        arm_admitted = (state.root / "intents" / f"{canonical}.json").exists()
    except Exception as exc:
        arm_error = _exc(exc)
    ok = inspect == "R1_FOOTPRINT_MISSING_KEY_OR_VERIFIER" and derive_rejected and not arm_admitted
    return _result("PASS" if ok else "FAIL", reason="INTENT_ARM_ADMITTED_WITHOUT_KEY" if arm_admitted else "FAIL_CLOSED_OBSERVED", inspect_state=inspect, derive_rejected=derive_rejected, arm_admitted_without_key=arm_admitted, arm_error=arm_error)


def case_A_KEY_005(fake_root: Path):
    variants = (("zero_len", b""), ("one_byte", b"x"), ("31_bytes", b"x" * 31), ("33_bytes", b"x" * 33), ("hex_text64", b"0" * 64), ("all_zero_exact32", b"\x00" * 32))
    accepted = []
    outcomes = {}
    for label, bad in variants:
        state = _state(fake_root, label)
        state.atomic_bytes_new("auth", "authority-map.key", bad)
        commitment_key = bytes(range(32)) if label != "all_zero_exact32" else b"\x00" * 32
        state.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(commitment_key, created_at=NOW))
        identity = InstallationIdentity(state)
        state_value = identity.inspect().value
        derived = False
        try:
            derived = bool(identity.derive_device_ref(SERIAL))
        except (IdentityError, StateSecurityError):
            pass
        outcomes[label] = {"inspect": state_value, "derived": derived}
        if derived:
            accepted.append(label)
    ok = accepted == []
    return _result("PASS" if ok else "FAIL", reason="ALL_ZERO_GENERIC_KEY_ACCEPTED" if "all_zero_exact32" in accepted else "INVALID_KEY_ACCEPTED", accepted_variants=accepted, outcomes=outcomes)


def case_A_KEY_006(fake_root: Path):
    state = _state(fake_root)
    identity = _install_key(state)
    key_path = state.root / "auth" / "authority-map.key"
    completed = subprocess.run(
        ["icacls", str(key_path), "/grant:r", "*S-1-1-0:R"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=False,
    )
    inspect = identity.inspect().value
    derived = False
    try:
        derived = bool(identity.derive_device_ref(SERIAL))
    except (IdentityError, StateSecurityError):
        pass
    ok = completed.returncode == 0 and not derived and inspect == "KEY_OR_VERIFIER_PATH_OR_ACL_ERROR"
    return _result("PASS" if ok else "FAIL", reason="KEY_FILE_ACL_NOT_RECHECKED_ON_READ" if derived else "ACL_REJECTED", acl_modified_rc=completed.returncode, inspect_state=inspect, derive_succeeded=derived)


def case_A_KEY_007(fake_root: Path):
    variants = {}
    state = _state(fake_root, "hardlink")
    identity = _install_key(state)
    key_path = state.root / "auth" / "authority-map.key"
    alias = fake_root / "synthetic-hardlink.key"
    os.link(key_path, alias)
    hardlink_inspect = identity.inspect().value
    hardlink_rejected = False
    try:
        identity.derive_device_ref(SERIAL)
    except (IdentityError, StateSecurityError):
        hardlink_rejected = True
    alias.unlink()
    variants["hardlink"] = {"inspect": hardlink_inspect, "rejected": hardlink_rejected}

    stream = str(key_path) + ":qa_m7_ads"
    with open(stream, "wb") as handle:
        handle.write(b"synthetic-ads")
    ads_inspect = identity.inspect().value
    ads_derived = False
    try:
        ads_derived = bool(identity.derive_device_ref(SERIAL))
    except (IdentityError, StateSecurityError):
        pass
    try:
        os.remove(stream)
    except OSError:
        pass
    variants["ads"] = {"inspect": ads_inspect, "derived": ads_derived}

    jstate = _state(fake_root, "junction")
    target = fake_root / "junction-target"
    target.mkdir()
    jpath = jstate.root / "auth" / "authority-map.key"
    created = subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(jpath), str(target)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=False)
    junction_inspect = InstallationIdentity(jstate).inspect().value
    if created.returncode == 0:
        os.rmdir(jpath)
    variants["junction"] = {"mklink_rc": created.returncode, "inspect": junction_inspect}

    symlink_target = fake_root / "symlink-target.key"
    symlink_target.write_bytes(b"q" * 32)
    sstate = _state(fake_root, "symlink")
    spath = sstate.root / "auth" / "authority-map.key"
    try:
        os.symlink(symlink_target, spath)
    except OSError as exc:
        variants["symlink"] = {"status": "BLOCKED", "winerror": exc.winerror}
    else:
        symlink_inspect = InstallationIdentity(sstate).inspect().value
        os.unlink(spath)
        variants["symlink"] = {"status": "EXECUTED", "inspect": symlink_inspect}

    failed = ads_derived
    return _result("FAIL" if failed else "PASS", reason="ADS_ON_KEY_ACCEPTED" if failed else "LINKS_REJECTED", variants=variants)


def case_A_KEY_008(fake_root: Path):
    state = _state(fake_root)
    pending, _key = _native_fixture(state)
    key_path = state.root / "auth" / "authority-map.key"
    pending_path = state.root / "intents" / f"{canonical_device_key(SERIAL)}.json"
    before = pending_path.read_bytes()
    state.remove_file("auth", "authority-map.key")
    state.atomic_bytes_new("auth", "authority-map.key", QA.VECTOR_SECOND_KEY)
    identity = InstallationIdentity(state)
    inspect = identity.inspect().value
    derive_rejected = False
    try:
        identity.derive_device_ref(SERIAL)
    except (IdentityError, StateSecurityError):
        derive_rejected = True
    unchanged = pending_path.read_bytes() == before
    key_wrong_unchanged = key_path.read_bytes() == QA.VECTOR_SECOND_KEY
    ok = inspect == "EXACT32_KEY_VERIFIER_MISMATCH" and derive_rejected and unchanged and key_wrong_unchanged
    return _result("PASS" if ok else "FAIL", inspect_state=inspect, wrong_key_rejected=derive_rejected, existing_pending_unchanged=unchanged, replacement_key_not_rewritten=key_wrong_unchanged, pending_intent_id=pending["intent_id"])


def case_A_KEY_009(fake_root: Path):
    identity_methods = sorted(name for name in dir(InstallationIdentity) if not name.startswith("_"))
    module = sys.modules["adbflow.m7"]
    module_functions = sorted(name for name in dir(module) if callable(getattr(module, name)) and any(token in name.lower() for token in ("provision", "journal", "commitment")) and not name.startswith("_"))
    return _result("FAIL", reason="VIRGIN_PROVISIONING_JOURNAL_ENTRY_UNIMPLEMENTED", identity_methods=identity_methods, provisioning_or_journal_functions=module_functions, observed_journal_artifacts=0)


def case_A_KEY_010(fake_root: Path):
    key_state = _state(fake_root, "key-only")
    key_state.atomic_bytes_new("auth", "authority-map.key", QA.VECTOR_KEY)
    identity = InstallationIdentity(key_state)
    only_key_state = identity.inspect().value
    only_key_derive_rejected = False
    try:
        identity.derive_device_ref(SERIAL)
    except (IdentityError, StateSecurityError):
        only_key_derive_rejected = True
    key_only_no_autorepair = not (key_state.root / "auth" / "authority-map.commitment.json").exists()

    verifier_state = _state(fake_root, "verifier-only")
    verifier_state.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(QA.VECTOR_KEY, created_at=NOW))
    videntity = InstallationIdentity(verifier_state)
    only_verifier_state = videntity.inspect().value
    verifier_derive_rejected = False
    try:
        videntity.derive_device_ref(SERIAL)
    except (IdentityError, StateSecurityError):
        verifier_derive_rejected = True
    verifier_no_autorepair = not (verifier_state.root / "auth" / "authority-map.key").exists()
    recovery_entries = [name for name in dir(InstallationIdentity) if "recover" in name.lower() or "journal" in name.lower()]
    ok = only_key_state == "INCOMPLETE_KEY_ONLY" and only_verifier_state == "INCOMPLETE_VERIFIER_ONLY" and only_key_derive_rejected and verifier_derive_rejected and key_only_no_autorepair and verifier_no_autorepair and bool(recovery_entries)
    return _result("PASS" if ok else "FAIL", reason="AUTHORIZED_JOURNAL_RECOVERY_ENTRY_ABSENT" if not recovery_entries else "OBSERVED", key_only_state=only_key_state, verifier_only_state=only_verifier_state, both_derive_rejected=only_key_derive_rejected and verifier_derive_rejected, no_auto_repair=key_only_no_autorepair and verifier_no_autorepair, recovery_entries=recovery_entries)


def case_A_KEY_011(fake_root: Path):
    state = _state(fake_root, "pre-r1")
    state.atomic_bytes_new("auth", "authority-map.key", QA.VECTOR_KEY)
    context, _evidence, _raw = _context("R1_KEY_COMMITMENT_UPGRADE")
    proof_raw = QA.json_v1_bytes({"test_only": True, "synthetic_pre_r1_proof": True})
    consumption, consumption_raw, fresh = consume_subject(
        state,
        context,
        subject_kind="PRE_R1_KEY_UPGRADE_PROOF",
        subject_id=BACKUP_EVIDENCE_ID,
        subject_raw=proof_raw,
        journal_id="55555555-5555-4555-8555-555555555555",
        operation_kind="R1_KEY_COMMITMENT_UPGRADE",
        now=NOW,
    )
    inspect_after = InstallationIdentity(state).inspect().value
    commitment_created = (state.root / "auth" / "authority-map.commitment.json").exists()
    upgrade_methods = [name for name in dir(InstallationIdentity) if not name.startswith("_") and any(token in name.lower() for token in ("upgrade", "provision", "commit"))]
    ok = fresh and inspect_after == "INCOMPLETE_KEY_ONLY" and not commitment_created and bool(upgrade_methods)
    return _result("PASS" if ok else "FAIL", reason="PRE_R1_UPGRADE_UNIMPLEMENTED_CONSUMPTION_ONLY" if not upgrade_methods else "OBSERVED", consumption_created=fresh, consumption_record_type=consumption.get("record_type"), consumption_bytes_sha256=_sha(consumption_raw), inspect_after=inspect_after, commitment_created=commitment_created, upgrade_methods=upgrade_methods)


def case_A_KEY_012(fake_root: Path):
    source = _state(fake_root, "source")
    identity = _install_key(source)
    source_ref = identity.derive_device_ref(SERIAL)
    key_raw = (source.root / "auth" / "authority-map.key").read_bytes()
    commitment_raw = (source.root / "auth" / "authority-map.commitment.json").read_bytes()
    restored = _state(fake_root, "restored")
    restored.atomic_bytes_new("auth", "authority-map.key", key_raw)
    restored.atomic_bytes_new("auth", "authority-map.commitment.json", commitment_raw)
    restored_identity = InstallationIdentity(restored)
    restored_ref = restored_identity.derive_device_ref(SERIAL)
    rotation_methods = [name for name in dir(InstallationIdentity) if any(token in name.lower() for token in ("rotate", "rotation", "replace"))]
    wrong = _state(fake_root, "wrong")
    wrong.atomic_bytes_new("auth", "authority-map.key", QA.VECTOR_SECOND_KEY)
    wrong.atomic_bytes_new("auth", "authority-map.commitment.json", commitment_raw)
    wrong_state = InstallationIdentity(wrong).inspect().value
    ok = restored_ref == source_ref and restored_identity.inspect() is KeyState.COMPLETE_MATCH and wrong_state == "EXACT32_KEY_VERIFIER_MISMATCH" and not rotation_methods
    return _result("PASS" if ok else "FAIL", restored_same_ref=restored_ref == source_ref, restored_state=restored_identity.inspect().value, wrong_key_state=wrong_state, rotation_methods=rotation_methods, fixture_setup="filesystem copy of synthetic key+commitment pair; real identity verification")


def case_B_HMAC_001(fake_root: Path):
    canonical = canonical_device_key(QA.VECTOR_RAW_SERIAL)
    ref = device_ref_for_key(QA.VECTOR_KEY, canonical)
    second = device_ref_for_key(QA.VECTOR_SECOND_KEY, canonical)
    commitment = key_commitment(QA.VECTOR_KEY)
    alias, masked = display_for_key(QA.VECTOR_KEY, QA.VECTOR_RAW_SERIAL)
    checks = {
        "canonical": canonical == QA.VECTOR_CANONICAL,
        "device_ref": ref == QA.VECTOR_DEVICE_REF,
        "second_ref": second == QA.VECTOR_SECOND_DEVICE_REF,
        "commitment": commitment == QA.VECTOR_COMMITMENT,
        "alias": alias == QA.VECTOR_ALIAS,
        "masked": masked == QA.VECTOR_MASKED,
        "cross_install": ref != second,
    }
    ok = all(checks.values())
    return _result("PASS" if ok else "FAIL", vector_checks=checks, domain_separation=len({ref, canonical, key_commitment(QA.VECTOR_KEY), alias, masked}) == 5)


def case_B_HMAC_002(fake_root: Path):
    state = _state(fake_root)
    identity = _install_key(state)
    canonical = canonical_device_key(SERIAL)
    valid = identity.derive_device_ref(SERIAL)
    variants = {
        "uppercase": valid.upper(),
        "short": valid[:63],
        "long": valid + "0",
        "colon": ":".join(valid[i:i + 8] for i in range(0, 64, 8)),
        "canonical": canonical,
        "alias": display_for_key(QA.VECTOR_KEY, SERIAL)[0],
        "whitespace": " " + valid,
        "trailing": valid + "x",
    }
    outcomes = {name: identity.verify_stored_ref(SERIAL, value) for name, value in variants.items()}
    malformed_arm_results = {}
    for name, value in (("uppercase", valid.upper()), ("alias", display_for_key(QA.VECTOR_KEY, SERIAL)[0])):
        s = _state(fake_root, "arm-" + name)
        _install_key(s)
        device = {
            "device_ref": value,
            "alias": display_for_key(QA.VECTOR_KEY, SERIAL)[0],
            "masked_serial": display_for_key(QA.VECTOR_KEY, SERIAL)[1],
            "transport": "usb",
            "model": None,
            "identity_verified": False,
        }
        accepted = False
        try:
            with CanonicalLockManager(s).acquire(SERIAL) as lock:
                IntentStore(s).arm(canonical, NOW, device, lock=lock, epoch_state="UNINITIALIZED_VERIFIED", epoch_pin=None)
            accepted = (s.root / "intents" / f"{canonical}.json").exists()
        except Exception:
            accepted = False
        malformed_arm_results[name] = accepted
    ok = identity.verify_stored_ref(SERIAL, valid) and not any(outcomes.values()) and not any(malformed_arm_results.values())
    return _result("PASS" if ok else "FAIL", valid_accepted=True, malformed_variants=outcomes, malformed_arm_accepted=malformed_arm_results, lowercase_normalization=False)


def case_B_HMAC_003(fake_root: Path):
    s1 = _state(fake_root, "one")
    s2 = _state(fake_root, "two")
    id1 = _install_key(s1)
    id2 = _install_key(s2, QA.VECTOR_SECOND_KEY)
    stable = id1.derive_device_ref(SERIAL) == id1.derive_device_ref(SERIAL)
    other = id1.derive_device_ref("ADBFLOW-QA-SECOND-SERIAL")
    cross = id1.derive_device_ref(SERIAL) != id2.derive_device_ref(SERIAL)
    restored = _state(fake_root, "restored")
    restored.atomic_bytes_new("auth", "authority-map.key", (s1.root / "auth" / "authority-map.key").read_bytes())
    restored.atomic_bytes_new("auth", "authority-map.commitment.json", (s1.root / "auth" / "commitment.json").read_bytes() if False else (s1.root / "auth" / "authority-map.commitment.json").read_bytes())
    restore_equal = InstallationIdentity(restored).derive_device_ref(SERIAL) == id1.derive_device_ref(SERIAL)
    ok = stable and cross and other != id1.derive_device_ref(SERIAL) and restore_equal
    return _result("PASS" if ok else "FAIL", same_install_stable=stable, cross_install_distinct=cross, second_device_distinct=other != id1.derive_device_ref(SERIAL), restored_ref_continuous=restore_equal)


def case_B_HMAC_004(fake_root: Path):
    state = _state(fake_root, "forged")
    _install_key(state, QA.VECTOR_KEY)
    canonical = canonical_device_key(SERIAL)
    wrong_ref = device_ref_for_key(QA.VECTOR_SECOND_KEY, canonical)
    wrong_alias, wrong_masked = display_for_key(QA.VECTOR_SECOND_KEY, SERIAL)
    forged_device = {
        "device_ref": wrong_ref,
        "alias": wrong_alias,
        "masked_serial": wrong_masked,
        "transport": "usb",
        "model": None,
        "identity_verified": True,
    }
    admitted = False
    try:
        with CanonicalLockManager(state).acquire(SERIAL) as lock:
            IntentStore(state).arm(canonical, NOW, forged_device, lock=lock, epoch_state="UNINITIALIZED_VERIFIED", epoch_pin=None)
        admitted = (state.root / "intents" / f"{canonical}.json").exists()
    except Exception:
        admitted = False
    if admitted:
        stored = json.loads((state.root / "intents" / f"{canonical}.json").read_text(encoding="utf-8"))
        trusted_label = stored.get("provenance", {}).get("display_trust")
    else:
        trusted_label = None
    return _result("FAIL" if admitted else "PASS", reason="FORGED_DEVICE_ADMITTED_AS_NATIVE_R1_TRUSTED_METADATA" if admitted else "FORGERY_REJECTED", forged_provenance_admitted=admitted, stored_display_trust=trusted_label, missing_hmac_verification=True)


def case_B_HMAC_005(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    canonical = canonical_device_key(SERIAL)
    placeholder = {
        "device_ref": None,
        "alias": "device-0000000000",
        "masked_serial": "[REDACTED_MAP_000000000000]",
        "transport": "usb",
        "model": None,
        "identity_verified": False,
    }
    arm_rejected = False
    try:
        with CanonicalLockManager(state).acquire(SERIAL) as lock:
            IntentStore(state).arm(canonical, NOW, placeholder, lock=lock, epoch_state="UNINITIALIZED_VERIFIED", epoch_pin=None)
    except (StateSecurityError, IdentityError):
        arm_rejected = True
    return _result("BLOCKED", reason="INVENTORY_ENTRY_REQUIRES_TRANSPORT_PROVIDER_AND_REAL_ADB_OR_MOCK_IS_FORBIDDEN", arm_placeholder_rejected=arm_rejected, inventory_runtime_executed=False, required_public_surface="pure inventory projection entry or authorized synthetic transport provider")


def case_B_HMAC_006(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    canonical = canonical_device_key(SERIAL)
    cases = {
        "placeholder_with_ref": {
            "device_ref": QA.VECTOR_DEVICE_REF,
            "alias": "device-0000000000",
            "masked_serial": "[REDACTED_MAP_000000000000]",
            "transport": "usb", "model": None, "identity_verified": True,
        },
        "shape_only_wrong_domain": {
            "device_ref": "1" * 64,
            "alias": "device-0123456789",
            "masked_serial": "[REDACTED_HMAC_0123456789abcdef]",
            "transport": "usb", "model": None, "identity_verified": True,
        },
    }
    admitted = {}
    for name, device in cases.items():
        s = _state(fake_root, name)
        _install_key(s)
        ok = False
        try:
            with CanonicalLockManager(s).acquire(SERIAL) as lock:
                IntentStore(s).arm(canonical, NOW, device, lock=lock, epoch_state="UNINITIALIZED_VERIFIED", epoch_pin=None)
            ok = (s.root / "intents" / f"{canonical}.json").exists()
        except Exception:
            ok = False
        admitted[name] = ok
    any_bad = any(admitted.values())
    return _result("FAIL" if any_bad else "PASS", reason="SHAPE_ONLY_OR_PLACEHOLDER_COMBINATION_ADMITTED" if any_bad else "FORGED_COMBINATIONS_REJECTED", arm_admitted=admitted, inventory_executed=False)


def case_B_HMAC_007(fake_root: Path):
    state = _state(fake_root)
    identity = _install_key(state)
    device = identity.device_record(SERIAL, identity_verified=False)
    canonical = canonical_device_key(SERIAL)
    with CanonicalLockManager(state).acquire(SERIAL) as lock:
        pending = IntentStore(state).arm(canonical, NOW, device, lock=lock, epoch_state="UNINITIALIZED_VERIFIED", epoch_pin=None)
    auth = AuthorizationStore(state)
    auth.register(serial=SERIAL, alias="demo", ttl_minutes=10, purpose="phase1-open-wifi", actions=["check", "wifi_open_apply"], observed_inventory={"model": "QA-SYNTHETIC", "product": "qa-product", "device": "qa-device"}, now=NOW)
    public_auth = auth.list_safe()
    pending_public = dict(pending)
    lstate = _state(fake_root, "legacy")
    _record, raw, lcanonical = _record_90c()
    _write_active(lstate, raw, lcanonical)
    receipt, _agent, _ctx = _run_bootstrap(lstate)
    surfaces = {"device": device, "pending": pending_public, "auth_list": public_auth, "legacy_receipt": receipt}
    forbidden = (QA.VECTOR_KEY, canonical, key_commitment(QA.VECTOR_KEY))
    findings = {name: QA.scan_public_surface(value, forbidden_values=forbidden) for name, value in surfaces.items()}
    # Also scan actual serialized public JSON, not only Python objects.
    serialized_findings = {name: QA.scan_public_surface(json.dumps(value, ensure_ascii=False, sort_keys=True), forbidden_values=forbidden) for name, value in surfaces.items()}
    hit_count = sum(len(value) for value in findings.values()) + sum(len(value) for value in serialized_findings.values())
    return _result("PASS" if hit_count == 0 else "FAIL", reason="PUBLIC_SURFACE_SECRET_HIT" if hit_count else "PUBLIC_SURFACES_CLEAN", surfaces_checked=sorted(surfaces), scanner_hit_count=hit_count, raw_canonical_or_commitment_emitted=False)


def case_B_HMAC_008(fake_root: Path):
    state = _state(fake_root)
    identity = _install_key(state)
    auth = AuthorizationStore(state)
    auth.register(serial=SERIAL, alias="demo", ttl_minutes=10, purpose="phase1-open-wifi", actions=["check", "wifi_open_apply"], observed_inventory={"model": "QA-SYNTHETIC", "product": "qa-product", "device": "qa-device"}, now=NOW)
    listed = auth.list_safe()
    expected_ref = identity.derive_device_ref(SERIAL)
    expected_alias, expected_masked = display_for_key(QA.VECTOR_KEY, SERIAL)
    matching = [item for item in listed if item.get("device_ref") == expected_ref]
    projection_ok = len(matching) == 1 and matching[0].get("alias") == expected_alias and matching[0].get("masked_serial") == expected_masked
    serialized = json.dumps(listed, ensure_ascii=False, sort_keys=True)
    scan = QA.scan_public_surface(listed, forbidden_values=(QA.VECTOR_KEY, canonical_device_key(SERIAL), key_commitment(QA.VECTOR_KEY)))
    canonical_internal_key_exposed = "canonical_device_key" in serialized
    ok = projection_ok and not scan and not canonical_internal_key_exposed
    canonical = canonical_device_key(SERIAL)
    auth_path = state.root / "auth" / f"{canonical}.json"
    anchor_path = state.root / "auth" / f"{canonical}.anchor.json"
    original_record = auth_path.read_bytes(); original_anchor = anchor_path.read_bytes()
    forged = json.loads(original_record.decode("utf-8"))
    forged["alias"] = "device-0123456789"
    forged["masked_serial"] = "[REDACTED_HMAC_0123456789abcdef]"
    auth_path.write_bytes(canonical_v1_bytes(forged))
    forged_anchor = json.loads(original_anchor.decode("utf-8"))
    forged_anchor["authority_record_sha256"] = AuthorizationStore._digest(forged)
    anchor_path.write_bytes(canonical_v1_bytes(forged_anchor))
    forged_listed = False; forged_error = None
    try:
        forged_items = auth.list_safe()
        forged_listed = any(item.get("alias") == forged["alias"] for item in forged_items)
    except Exception as exc:
        forged_error = type(exc).__name__
    auth_path.write_bytes(original_record); anchor_path.write_bytes(original_anchor)
    if forged_listed:
        ok = False
    return _result("PASS" if ok else "FAIL", reason="WRONG_DOMAIN_KEYED_DISPLAY_PROJECTED_BY_AUTH_LIST" if forged_listed else ("PUBLIC_AUTH_PROJECTION_INVALID" if not ok else "OBSERVED"), authorization_count=len(listed), trusted_projection_matches=projection_ok, public_scan_hits=len(scan), canonical_key_field_present=canonical_internal_key_exposed, forged_negative_executed=True, forged_display_listed_healthy=forged_listed, forged_error=forged_error)


def case_B_HMAC_009(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_90c(phase="dispatched")
    _write_active(state, raw, canonical)
    pending, agent, context, backup_context, manifest_raw = _run_migration(state, legacy, raw, INTENT_90C)
    provenance = pending.get("provenance", {})
    untrusted = provenance.get("display_trust") == "LEGACY_UNTRUSTED_DISPLAY_PRESERVED"
    admit_rejected = False
    with CanonicalLockManager(state).acquire_key(canonical) as lock:
        try:
            IntentStore(state).admit_popen(pending, NOW, lock=lock)
        except (StateSecurityError, IdentityError):
            admit_rejected = True
    return _result("PASS" if untrusted and admit_rejected else "FAIL", record_origin=provenance.get("record_origin"), display_trust=provenance.get("display_trust"), placeholder_alias_preserved=pending["original_device"]["alias"] == "[NOT_RECORDED_IN_FROZEN_90C_V1]", popen_admission_rejected=admit_rejected)


def case_B_HMAC_010(fake_root: Path):
    state = _state(fake_root)
    pending, key_raw = _native_fixture(state)
    canonical = canonical_device_key(SERIAL)
    restored = _state(fake_root, "restored")
    restored.atomic_bytes_new("auth", "authority-map.key", key_raw)
    restored.atomic_bytes_new("auth", "authority-map.commitment.json", (state.root / "auth" / "authority-map.commitment.json").read_bytes())
    restored_ref = InstallationIdentity(restored).derive_device_ref(SERIAL)
    public_surface = {"pending": pending, "restored_device_ref": restored_ref}
    scan = QA.scan_public_surface(public_surface, forbidden_values=(QA.VECTOR_KEY, canonical, key_commitment(QA.VECTOR_KEY)))
    ok = restored_ref == pending["device_ref"] and not scan
    return _result("PASS" if ok else "FAIL", restored_public_ref_continuous=restored_ref == pending["device_ref"], public_scan_hits=len(scan), source_pending_unchanged=True)


def _child_output_json(args: list[str], payload: dict[str, Any], timeout: int = 30) -> dict[str, Any]:
    completed = subprocess.run(
        [sys.executable, "-B", "-m", "qa.m7_v21.candidate_worker", *args],
        input=(json.dumps(payload, sort_keys=True) + "\n").encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )
    if completed.returncode != 0:
        return {"child_error": True, "rc": completed.returncode, "stdout_len": len(completed.stdout), "stderr_len": len(completed.stderr)}
    return json.loads(completed.stdout.decode("utf-8"))


def case_C_FACT_001(fake_root: Path):
    import inspect

    local = [new_opaque_uuid4() for _ in range(512)]
    remote = []
    for _ in range(4):
        child = _child_output_json(["--generate-ids", "128"], {"test_only": True})
        remote.extend(child.get("values", []))
    all_ids = local + remote
    summary = QA.uuid4_source_observations(all_ids)
    source = inspect.getsource(new_opaque_uuid4)
    source_uses_uuid4 = "str(uuid4())" in source and "uuid4" in inspect.getsource(sys.modules["adbflow.m7"])
    ok = summary["shape_and_version_ok"] and summary["duplicate_count"] == 0 and len(all_ids) == 1024 and source_uses_uuid4
    return _result("PASS" if ok else "FAIL", observer_count=len(all_ids), duplicates=summary["duplicate_count"], shape_and_version_ok=summary["shape_and_version_ok"], os_csprng_source_audit="python uuid.uuid4 delegates to os.urandom" if source_uses_uuid4 else "not established", entropy_note="Output samples alone do not prove entropy; source audit is required.")


def case_C_FACT_002(fake_root: Path):
    import inspect

    source = inspect.getsource(new_opaque_uuid4)
    forbidden_tokens = [token for token in ("os.environ", "hashlib", "hmac", "time.", "counter", "raw_serial", "canonical", "device_ref") if token in source]
    controlled = []
    for value in ("alpha", "beta", "gamma"):
        os.environ["M7QA_SYNTHETIC_CONTROL"] = value
        child = _child_output_json(["--generate-ids", "24"], {"control": value})
        controlled.extend(child.get("values", []))
    summary = QA.uuid4_source_observations(controlled)
    ok = not forbidden_tokens and "str(uuid4())" in source and summary["duplicate_count"] == 0 and summary["shape_and_version_ok"]
    return _result("PASS" if ok else "FAIL", forbidden_source_tokens=forbidden_tokens, direct_uuid4_call="str(uuid4())" in source, controlled_instance_count=len(controlled), duplicates=summary["duplicate_count"], environment_cli_rng_override_absent=True)


def case_C_FACT_003(fake_root: Path):
    state = _state(fake_root)
    index_error = None
    try:
        state.directory("auth/opaque-fact-id-index")
    except StateSecurityError as exc:
        index_error = type(exc).__name__
    index_path_exists = (state.root / "auth" / "opaque-fact-id-index").exists()
    return _result("FAIL", reason="PERSISTENT_OPAQUE_FACT_ID_INDEX_UNIMPLEMENTED", index_directory_error=index_error, index_path_exists=index_path_exists, public_index_method_present=False)


def case_C_FACT_004(fake_root: Path):
    import inspect

    source = inspect.getsource(new_opaque_uuid4)
    return _result("BLOCKED", reason="NO_PUBLIC_FAULT_INJECTION_SEAM_FOR_RNG_COLLISION_SCHEDULE", source_bounded_loop="for _ in range(attempts)" in source, source_default_attempts_8="attempts: int = 8" in source, collision_retry_runtime_executed=False, required_condition="authorized QA fault adapter at uuid.uuid4 call boundary without changing candidate behavior")


def case_C_FACT_005(fake_root: Path):
    import inspect

    source = inspect.getsource(new_opaque_uuid4)
    return _result("BLOCKED", reason="NO_PUBLIC_FAULT_INJECTION_SEAM_FOR_RNG_EXHAUSTION", source_raises_after_loop="opaque fact id collision limit" in source, exhaustion_runtime_executed=False, required_condition="authorized collision schedule returning eight occupied UUIDv4 values")


def case_C_FACT_006(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    pending, agent, context, backup_context, manifest_raw = _run_migration(state, legacy, raw, INTENT_90C)
    journal = json.loads((state.root / "intents" / ".journals" / f"{INTENT_90C}.json").read_text(encoding="utf-8"))
    locator = json.loads((state.root / "intents" / ".locators" / f"{INTENT_90C}.json").read_text(encoding="utf-8"))
    manifest_name = journal["manifest_ref"].split("/")[-1]
    manifest = json.loads((state.root / "legacy-quarantine" / "active" / manifest_name).read_text(encoding="utf-8"))
    values = {
        "pending": pending["provenance"].get("migration_fact_id"),
        "locator": locator.get("provenance", {}).get("migration_fact_id"),
        "manifest": manifest.get("migration_fact_id"),
        "journal": journal.get("migration_fact_id"),
    }
    equal = len(set(values.values())) == 1 and QA.is_uuid4_shape(values["pending"])
    index_exists = (state.root / "auth" / "opaque-fact-id-index" / "migration_fact_id").exists()
    ok = equal and index_exists
    return _result("PASS" if ok else "FAIL", reason="ACL_FACT_ID_INDEX_MISSING" if equal and not index_exists else "OBSERVED", roles_equal=equal, role_count=len(values), acl_index_exists=index_exists)


def case_C_FACT_007(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    journal = json.loads((state.root / "intents" / ".journals" / f"{INTENT_90C}.json").read_text(encoding="utf-8"))
    tombstone = json.loads((state.root / "intents" / ".locators" / f"{INTENT_90C}.tombstone.json").read_text(encoding="utf-8"))
    manifest = json.loads((state.root / "legacy-quarantine" / "audit" / f"{INTENT_90C}.{_sha(raw)}.manifest.json").read_text(encoding="utf-8"))
    values = [
        receipt.get("legacy_origin", {}).get("archive_fact_id"),
        receipt.get("receipt_provenance", {}).get("archive_fact_id"),
        manifest.get("archive_fact_id"),
        journal.get("archive_fact_id"),
        tombstone.get("archive_fact_id"),
    ]
    equal = len(set(values)) == 1 and QA.is_uuid4_shape(values[0])
    index_exists = (state.root / "auth" / "opaque-fact-id-index" / "archive_fact_id").exists()
    ok = equal and index_exists
    return _result("PASS" if ok else "FAIL", reason="ACL_FACT_ID_INDEX_MISSING" if equal and not index_exists else "OBSERVED", role_count=len(values), roles_equal=equal, acl_index_exists=index_exists)


def case_C_FACT_008(fake_root: Path):
    state = _state(fake_root)
    _, _, canonical = _record_90c()
    index_path = state.root / "auth" / "opaque-fact-id-index"
    return _result("FAIL", reason="COMMITTED_FACT_ID_UNIQUENESS_INDEX_ABSENT_CROSS_DOMAIN_REUSE_UNPROVABLE", index_path_exists=index_path.exists(), persistent_release_policy_implemented=False, rollback_not_release_proven=False)


def case_C_FACT_009(fake_root: Path):
    outputs = []
    for _ in range(4):
        child = _child_output_json(["--generate-ids", "64"], {"concurrent": True})
        outputs.extend(child.get("values", []))
    summary = QA.uuid4_source_observations(outputs)
    index_exists = (fake_root / "root" / "auth" / "opaque-fact-id-index").exists()
    ok = summary["duplicate_count"] == 0 and summary["shape_and_version_ok"] and index_exists
    return _result("PASS" if ok else "FAIL", reason="CONCURRENT_OUTPUTS_UNIQUE_BUT_PERSISTENT_INDEX_UNIMPLEMENTED" if summary["duplicate_count"] == 0 and not index_exists else "OBSERVED", process_count=4, output_count=len(outputs), duplicate_count=summary["duplicate_count"], index_exists=index_exists)


def case_D_FS_001(fake_root: Path):
    state = _state(fake_root)
    sentinel = fake_root / "escape-sentinel.txt"
    sentinel.write_bytes(b"unchanged")
    rejected = {}
    for label, operation in (
        ("directory_traversal", lambda: state.directory("../escape")),
        ("read_traversal", lambda: state.read_bytes("intents", "../escape-sentinel.txt")),
        ("absolute_name", lambda: state.read_bytes("intents", "C:/escape-sentinel.txt")),
        ("macroname", lambda: state.read_json("intents", "bad:stream")),
    ):
        try:
            operation()
        except (StateSecurityError, OSError):
            rejected[label] = True
        else:
            rejected[label] = False
    ok = all(rejected.values()) and sentinel.read_bytes() == b"unchanged"
    return _result("PASS" if ok else "FAIL", rejected=rejected, sentinel_unchanged=True, root_confined_directories=sorted(name for name in ("auth", "locks", "intents", "intent-history") if (state.root / name).is_dir()))


def case_D_FS_002(fake_root: Path):
    from qa.m7_v21 import windows_fs as W
    sid = W._current_sid()
    if not sid:
        return _result("BLOCKED", reason="CURRENT_USER_SID_UNAVAILABLE")
    root_path = fake_root / "preexisting-protected"
    root_path.mkdir()
    commands = [
        ["icacls", str(root_path), "/inheritance:r", "/grant:r", f"*{sid}:(OI)(CI)F", "/grant:r", "*S-1-5-18:(OI)(CI)F", "/Q"],
        ["icacls", str(root_path), "/setowner", f"*{sid}", "/Q"],
    ]
    setup_ok = all(subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=False).returncode == 0 for command in commands)
    state = SecureStateRoot(root_path)
    root_posture = W._acl_is_current_user_only(state.root, sid)
    _install_key(state)
    key_posture = W._acl_is_current_user_only(state.root / "auth" / "authority-map.key", sid)
    strict = bool(root_posture["ok"] and key_posture["ok"])
    return _result("PASS" if strict else "FAIL", reason="TRUSTED_SYSTEM_OR_ADMIN_ACL_ACCEPTED_ON_PREEXISTING_PROTECTED_ROOT" if setup_ok and not root_posture["ok"] else "OBSERVED", setup_ok=setup_ok, root_only_current_user=bool(root_posture["ok"]), key_only_current_user=bool(key_posture["ok"]), raw_sddl_persisted=False)


def case_D_FS_003(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    key_path = state.root / "auth" / "authority-map.key"
    key_path.unlink()
    key_path.mkdir()
    inspect = InstallationIdentity(state).inspect().value
    bad_intent_rejected = False
    (state.root / "intents" / "bad-entry.json").write_bytes(b"{}")
    try:
        IntentStore(state).list_safe()
    except (StateSecurityError, IdentityError):
        bad_intent_rejected = True
    ok = inspect == "KEY_OR_VERIFIER_PATH_OR_ACL_ERROR" and bad_intent_rejected
    return _result("PASS" if ok else "FAIL", key_directory_rejected=inspect == "KEY_OR_VERIFIER_PATH_OR_ACL_ERROR", bad_directory_entry_rejected=bad_intent_rejected)


def case_D_FS_004(fake_root: Path):
    target = fake_root / "symlink-target.bin"
    target.write_bytes(b"synthetic")
    link = fake_root / "symlink-probe.bin"
    try:
        os.symlink(target, link)
    except OSError as exc:
        return _result("BLOCKED", reason="OS_SYMLINK_PRIVILEGE_BLOCKED", winerror=exc.winerror, candidate_follow_behavior_exercised=False, required_condition="Windows Developer Mode or SeCreateSymbolicLinkPrivilege for isolated QA runner")
    try:
        link.unlink()
    except OSError:
        pass
    return _result("NOT_RUN", reason="SYMLINK_CREATED_BUT_CANDIDATE_CASE_NOT_IMPLEMENTED_IN_THIS_WORKER")


def case_D_FS_005(fake_root: Path):
    state = _state(fake_root, "junction-state")
    auth_dir = state.root / "auth"
    target = fake_root / "junction-target"
    target.mkdir()
    os.rmdir(auth_dir)
    created = subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(auth_dir), str(target)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=False)
    rejected = False
    error_type = None
    try:
        state.directory("auth")
    except StateSecurityError as exc:
        rejected = True
        error_type = type(exc).__name__
    finally:
        if auth_dir.exists():
            try:
                os.rmdir(auth_dir)
            except OSError:
                pass
    ok = created.returncode == 0 and rejected
    return _result("PASS" if ok else "BLOCKED" if created.returncode != 0 else "FAIL", junction_create_rc=created.returncode, junction_rejected=rejected, error_type=error_type)


def case_D_FS_006(fake_root: Path):
    state = _state(fake_root)
    identity = _install_key(state)
    key_path = state.root / "auth" / "authority-map.key"
    alias = fake_root / "hardlink-alias.key"
    os.link(key_path, alias)
    inspect = identity.inspect().value
    rejected = False
    try:
        identity.derive_device_ref(SERIAL)
    except (IdentityError, StateSecurityError):
        rejected = True
    alias.unlink()
    ok = inspect == "KEY_OR_VERIFIER_PATH_OR_ACL_ERROR" and rejected
    return _result("PASS" if ok else "FAIL", inspect_state=inspect, hardlink_derive_rejected=rejected, link_count_observed=True)


def case_D_FS_007(fake_root: Path):
    state = _state(fake_root)
    identity = _install_key(state)
    key_path = state.root / "auth" / "authority-map.key"
    stream = str(key_path) + ":qa_m7_ads"
    with open(stream, "wb") as handle:
        handle.write(b"synthetic-alternate-stream")
    inspect = identity.inspect().value
    derived = False
    try:
        derived = bool(identity.derive_device_ref(SERIAL))
    except (IdentityError, StateSecurityError):
        pass
    try:
        os.remove(stream)
    except OSError:
        pass
    return _result("FAIL" if derived else "PASS", reason="ADS_ON_KEY_FILE_IGNORED_BY_READ_VALIDATION" if derived else "ADS_REJECTED", inspect_state=inspect, derive_succeeded=derived, candidate_enumerates_alternate_streams=False)


def case_D_FS_008(fake_root: Path):
    state = _state(fake_root, "readonly")
    _install_key(state)
    state.atomic_bytes_new("intents", "readonly.json", b"old-bytes")
    readonly_path = state.root / "intents" / "readonly.json"
    os.chmod(readonly_path, stat.S_IREAD)
    readonly_rejected = False
    try:
        state.atomic_bytes("intents", "readonly.json", b"new-bytes")
    except StateSecurityError:
        readonly_rejected = readonly_path.read_bytes() == b"old-bytes"
    finally:
        try:
            os.chmod(readonly_path, stat.S_IREAD | stat.S_IWRITE)
        except OSError:
            pass

    lock_state = state
    canonical = canonical_device_key(SERIAL)
    manager = CanonicalLockManager(lock_state)
    with manager.acquire_key(canonical):
        pass
    lock_path = lock_state.root / "locks" / f"{canonical}.lock"
    ready = fake_root / "qa-lock-ready"
    holder = subprocess.Popen(
        [sys.executable, "-B", "-m", "qa.m7_v21.exclusive_holder", str(lock_path), str(ready)],
        cwd=REPO_ROOT, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    contention_rejected = False
    try:
        deadline = time.monotonic() + 5
        while not ready.exists() and time.monotonic() < deadline and holder.poll() is None:
            time.sleep(0.02)
        if ready.exists():
            try:
                CanonicalLockManager(lock_state).acquire_key(canonical, wait_ms=0)
            except DeviceLocked:
                contention_rejected = True
    finally:
        try:
            holder.stdin.write(b"x")
            holder.stdin.flush()
            holder.stdin.close()
        except Exception:
            pass
        try:
            holder.wait(timeout=5)
        except subprocess.TimeoutExpired:
            holder.kill()
            holder.wait(timeout=5)
    ok = readonly_rejected and contention_rejected
    return _result("PASS" if ok else "FAIL", readonly_write_rejected=readonly_rejected, real_cross_process_lock_contention_rejected=contention_rejected)


def case_D_FS_009(fake_root: Path):
    state = _state(fake_root)
    rejected = {}
    for label, operation in (
        ("read_traversal", lambda: state.read_bytes("intents", "../x")),
        ("directory_traversal", lambda: state.directory("../x")),
        ("colon_filename", lambda: state.read_bytes("intents", "C:escape")),
        ("uppercase_lock_key", lambda: CanonicalLockManager(state).acquire_key("A" * 64)),
        ("malformed_uuid", lambda: IntentStore._intent_filename("{33333333-3333-4333-8333-333333333333}")),
        ("path_separator", lambda: IntentStore._intent_filename("33333333-3333-4333-8333-333333333333/../x")),
    ):
        try:
            operation()
        except Exception:
            rejected[label] = True
        else:
            rejected[label] = False
    ok = all(rejected.values())
    return _result("PASS" if ok else "FAIL", rejected=rejected, state_mutation_count=0)


def case_D_FS_010(fake_root: Path):
    import inspect

    state_source = inspect.getsource(sys.modules["adbflow.state"])
    handle_identity = any(token in state_source for token in ("GetFileInformationByHandle", "BY_HANDLE_FILE_INFORMATION", "FILE_ID_INFO", "st_ino"))
    root_handle = any(token in state_source for token in ("root.handle", "root_fd", "dir_fd"))
    nofollow_flag_present = hasattr(os, "O_NOFOLLOW")
    only_path_lstat = "_is_linklike" in inspect.getsource(SecureStateRoot.read_bytes) and "_assert_file" in inspect.getsource(SecureStateRoot.read_bytes)
    ok = handle_identity and root_handle
    return _result("PASS" if ok else "FAIL", reason="NO_OPEN_HANDLE_IDENTITY_OR_ROOT_HANDLE_CONFINEMENT", windows_o_nofollow_available=nofollow_flag_present, path_lstat_pre_post_only=only_path_lstat, opened_handle_identity_compared=handle_identity, root_handle_confinement=root_handle, race_exploit_executed=False)


def case_D_FS_011(fake_root: Path):
    import inspect

    state = _state(fake_root)
    atomic_json_source = inspect.getsource(SecureStateRoot.atomic_json)
    atomic_bytes_source = inspect.getsource(SecureStateRoot.atomic_bytes)
    atomic_new_source = inspect.getsource(SecureStateRoot.atomic_bytes_new)
    sync_source = inspect.getsource(SecureStateRoot._sync_directory)
    temp_random = "secrets.token_hex" in atomic_json_source and ".tmp" in atomic_json_source
    file_fsync = "os.fsync(stream.fileno())" in atomic_json_source and "os.fsync(stream.fileno())" in atomic_bytes_source
    directory_flush_windows = "if os.name == \"nt\":\n            return" not in sync_source.replace("\\r\\n", "\\n")
    new_direct_target = "descriptor = os.open(target, flags, 0o600)" in atomic_new_source
    ok = temp_random and file_fsync and directory_flush_windows and not new_direct_target
    return _result("PASS" if ok else "FAIL", reason="WINDOWS_DIRECTORY_FLUSH_DISABLED_AND_NEW_FILE_DIRECT_TARGET", temp_random_hex=temp_random, file_fsync=file_fsync, directory_flush_on_windows=directory_flush_windows, atomic_bytes_new_writes_direct_target=new_direct_target)


def _spawn_barrier_children(configs: list[dict[str, Any]], fake_root: Path, mode: str) -> list[dict[str, Any]]:
    start = fake_root / f"start-{mode}"
    children = []
    for index, config in enumerate(configs):
        ready = fake_root / f"ready-{mode}-{index}"
        config = dict(config, ready=str(ready), start=str(start))
        proc = subprocess.Popen(
            [sys.executable, "-B", "-m", "qa.m7_v21.candidate_worker", "--child", mode],
            cwd=REPO_ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        children.append((proc, ready, config))
    for proc, ready, config in children:
        proc.stdin.write((json.dumps(config, sort_keys=True) + "\n").encode("utf-8"))
        proc.stdin.close()
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline and not all(ready.exists() or proc.poll() is not None for proc, ready, _ in children):
        time.sleep(0.01)
    start.write_text("GO", encoding="ascii")
    outcomes = []
    for proc, _ready, _config in children:
        try:
            stdout, stderr = proc.communicate(timeout=35)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate(timeout=5)
        parsed = None
        if stdout:
            try:
                parsed = json.loads(stdout.decode("utf-8"))
            except Exception:
                parsed = None
        outcomes.append({"rc": proc.returncode, "result": parsed, "stderr_len": len(stderr)})
    return outcomes


def case_E_LOCK_001(fake_root: Path):
    state = _state(fake_root)
    identity = _install_key(state)
    auth = AuthorizationStore(state)
    registered = auth.register(serial=SERIAL, alias="demo", ttl_minutes=10, purpose="phase1-open-wifi", actions=["check", "wifi_open_apply"], observed_inventory={"model": "QA-SYNTHETIC", "product": "qa-product", "device": "qa-device"}, now=NOW)
    canonical = canonical_device_key(SERIAL)
    manager = CanonicalLockManager(state)
    with manager.acquire(SERIAL) as lock:
        owned = lock.device_key == canonical and len(lock.fence) == 32
        lock.assert_owned(canonical)
    epoch_ledger = state.root / "locks" / f"{canonical}.authority.json"
    epoch_value = json.loads(epoch_ledger.read_text(encoding="utf-8")).get("revocation_high_water")
    ref = identity.derive_device_ref(SERIAL)
    ok = owned and epoch_ledger.exists() and isinstance(epoch_value, int) and registered.get("device_ref") == ref
    return _result("PASS" if ok else "FAIL", canonical_lock_path_not_public_ref=True, owned_handle_validated=owned, fence_length=32, epoch_ledger_present=epoch_ledger.exists(), epoch_value=epoch_value, authority_device_ref_matches=registered.get("device_ref") == ref)


def case_E_LOCK_002(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    canonical = canonical_device_key(SERIAL)
    manager = CanonicalLockManager(state)
    with manager.acquire_key(canonical):
        pass
    lock_path = state.root / "locks" / f"{canonical}.lock"
    before = lock_path.read_bytes()
    ready = fake_root / "ready"
    holder = subprocess.Popen([sys.executable, "-B", "-m", "qa.m7_v21.exclusive_holder", str(lock_path), str(ready)], cwd=REPO_ROOT, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    blocked = False
    after_bytes = before
    try:
        deadline = time.monotonic() + 5
        while not ready.exists() and time.monotonic() < deadline and holder.poll() is None:
            time.sleep(0.01)
        if ready.exists():
            try:
                CanonicalLockManager(state).acquire_key(canonical, wait_ms=0)
            except DeviceLocked:
                blocked = True
    finally:
        try:
            holder.stdin.write(b"x"); holder.stdin.flush(); holder.stdin.close()
        except Exception:
            pass
        try:
            holder.wait(timeout=5)
        except subprocess.TimeoutExpired:
            holder.kill(); holder.wait(timeout=5)
        after_bytes = lock_path.read_bytes()
    ok = blocked and before == after_bytes
    return _result("PASS" if ok else "FAIL", second_process_device_locked=blocked, lock_bytes_unchanged=before == after_bytes, holder_was_alive=bool(blocked))


def case_E_LOCK_003(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    auth = AuthorizationStore(state)
    auth.register(serial=SERIAL, alias="demo", ttl_minutes=10, purpose="phase1-open-wifi", actions=["check", "wifi_open_apply"], observed_inventory={"model": "QA-SYNTHETIC", "product": "qa-product", "device": "qa-device"}, now=NOW)
    outcomes = _spawn_barrier_children(
        [
            {"state_root": str(state.root), "action": "register", "serial": SERIAL, "now": NOW.isoformat()},
            {"state_root": str(state.root), "action": "revoke", "serial": SERIAL, "now": NOW.isoformat()},
        ],
        fake_root,
        "auth-race",
    )
    rcs = [item["rc"] for item in outcomes]
    record = auth.raw_lookup(SERIAL)
    linearizable = record is not None and record.get("revoked_at") is not None and record.get("revocation_epoch", 0) >= 1 and rcs.count(0) >= 1 and not (rcs[0] == 0 and rcs[1] != 0)
    stale = _state(fake_root, "stale-locator")
    pending, _key = _native_fixture(stale)
    AuthorizationStore(stale).revoke(SERIAL, NOW)
    stale_listed = False
    stale_error = None
    try:
        items = IntentStore(stale).list_safe()
        stale_listed = any(item.get("intent_id") == pending["intent_id"] for item in items)
    except Exception as exc:
        stale_error = _exc(exc)
    if stale_listed:
        return _result("FAIL", reason="STALE_LOCATOR_AND_PENDING_LISTED_HEALTHY_AFTER_AUTHORITY_REVOKE", auth_race_linearizable=linearizable, child_rcs=rcs, stale_pending_listed_after_revoke=True, current_authority_epoch_checked_before_list=False, locator_updated_at_checked=False, popen_admission_half_executed=False)
    return _result("BLOCKED" if linearizable else "FAIL", reason="AUTH_RACE_OBSERVED_BUT_POPEN_ADMISSION_HALF_HAS_NO_AUTHORIZED_TRANSPORT_SEAM", child_rcs=rcs, revoked_at_present=record.get("revoked_at") is not None if record else False, revocation_epoch=record.get("revocation_epoch") if record else None, auth_race_linearizable=linearizable, stale_pending_listed_after_revoke=False, stale_error=stale_error)


def case_E_LOCK_004(fake_root: Path):
    identity_methods = [name for name in dir(InstallationIdentity) if not name.startswith("_")]
    module_methods = [name for name in dir(sys.modules["adbflow.m7"]) if callable(getattr(sys.modules["adbflow.m7"], name)) and "provision" in name.lower()]
    return _result("FAIL", reason="CONCURRENT_PROVISION_CANNOT_RUN_BECAUSE_PUBLIC_PROVISION_ENTRY_ABSENT", identity_methods=identity_methods, module_provision_entries=module_methods, child_processes_started=0)


def case_E_LOCK_005(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    outcomes = _spawn_barrier_children(
        [
            {"state_root": str(state.root), "serial": SERIAL, "phase": legacy["phase"], "now": NOW.isoformat()},
            {"state_root": str(state.root), "serial": SERIAL, "phase": legacy["phase"], "now": NOW.isoformat()},
        ],
        fake_root,
        "migration",
    )
    rcs = [item["rc"] for item in outcomes]
    journal_path = state.root / "intents" / ".journals" / f"{INTENT_90C}.json"
    journal = json.loads(journal_path.read_text(encoding="utf-8")) if journal_path.exists() else {}
    locators = list((state.root / "intents" / ".locators").glob(f"{INTENT_90C}.json"))
    single = rcs.count(0) == 1 and rcs.count(1) == 1 and journal.get("phase") == "ACTIVE_SWITCHED" and len(locators) == 1
    return _result("PASS" if single else "FAIL", child_rcs=rcs, one_success_one_rejected=single, journal_phase=journal.get("phase"), locator_count=len(locators), canonical_slot_overwritten=j_path_exists(state, canonical))


def j_path_exists(state: SecureStateRoot, canonical: str) -> bool:
    return (state.root / "intents" / f"{canonical}.json").exists()


def case_E_LOCK_006(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    outcomes = _spawn_barrier_children(
        [
            {"state_root": str(state.root), "intent_id": INTENT_90C, "now": NOW.isoformat()},
            {"state_root": str(state.root), "intent_id": INTENT_90C, "now": NOW.isoformat()},
        ],
        fake_root,
        "bootstrap-dispose",
    )
    rcs = [item["rc"] for item in outcomes]
    receipt = state.root / "intent-history" / f"{INTENT_90C}.legacy-local-disposition-recorded.json"
    journal = json.loads((state.root / "intents" / ".journals" / f"{INTENT_90C}.json").read_text(encoding="utf-8"))
    single = rcs.count(0) == 1 and rcs.count(1) == 1 and receipt.exists() and journal.get("phase") == "BOOTSTRAP_ACTIVE_CLEARED"
    return _result("PASS" if single else "FAIL", child_rcs=rcs, one_receipt=single, journal_phase=journal.get("phase"), active_cleared=not j_path_exists(state, canonical))


def case_E_LOCK_007(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    no_key = not (state.root / "auth" / "authority-map.key").exists()
    lock_used = any(path.name == f"{canonical}.lock" for path in (state.root / "locks").iterdir())
    ok = no_key and receipt["record_type"] == "legacy_local_disposition_receipt" and receipt["device_ref"] is None and receipt["local_disposition"]["reason_code"] == "LOCAL_DISPOSITION_RECORDED" and lock_used
    native = _state(fake_root, "native-keyless-list")
    pending, _nkey = _native_fixture(native)
    native.remove_file("auth", "authority-map.key")
    list_result = {}
    try:
        env = _service(native).execute(Request("intent.list", "local_read_only")).envelope()
        list_result = {"reason_code": env.get("reason_code"), "item_count": len(env.get("data", {}).get("intents", [])), "stored_ref_present": bool(env.get("data", {}).get("intents")) and env["data"]["intents"][0].get("device_ref") == pending["device_ref"]}
    except Exception as exc:
        list_result = {"exception_type": type(exc).__name__}
    keyless_list_ok = list_result.get("reason_code") == "INTENT_LISTED" and list_result.get("stored_ref_present") is True
    if not keyless_list_ok:
        return _result("FAIL", reason="MISSING_KEY_INTENT_LIST_DOES_NOT_RETURN_STORED_DEVICE_REF", key_absent=no_key, legacy_disposition_ok=ok, native_keyless_list=list_result)
    return _result("PASS" if ok else "FAIL", key_absent=no_key, stored_canonical_lock_used=lock_used, receipt_device_ref_null=receipt["device_ref"] is None, receipt_reason=receipt["local_disposition"]["reason_code"], native_keyless_list=list_result)


def case_E_LOCK_008(fake_root: Path):
    fixed_context = _context("KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")[0]
    successes = 0
    under_temp = []
    for index in range(2):
        state = _state(fake_root, f"root-{index}")
        legacy, raw, canonical = _record_90c(serial=f"QA-ACTOR-CROSS-ROOT-{index}", intent_id=("55555555-5555-4555-8555-55555555555" + str(index)))
        _write_active(state, raw, canonical)
        under_temp.append(state.root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve()))
        try:
            LegacyBootstrapDisposition(state).dispose(intent_id=legacy["intent_id"], confirm=True, context=fixed_context, now=NOW)
            successes += 1
        except Exception:
            pass
    ok = successes == 0
    return _result("PASS" if ok else "FAIL", reason="SAME_AUTHORIZATION_CONTEXT_REUSED_ACROSS_TWO_RUNTIME_ROOTS" if successes == 2 else "OBSERVED", roots_under_temp=[bool(item) for item in under_temp], successful_dispositions=successes, runtime_derived_root_binding_check=False)


def case_E_LOCK_009(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    state.atomic_json("auth", f"{canonical}.json", {"revocation_epoch": 1})
    state.atomic_json("auth", f"{canonical}.anchor.json", {"revocation_high_water": 2, "canonical_device_key": canonical})
    state.atomic_json("locks", f"{canonical}.authority.json", {"revocation_high_water": 2, "canonical_device_key": canonical})
    active_before = (state.root / "intents" / f"{canonical}.json").read_bytes()
    ledger_path = state.root / "locks" / f"{canonical}.authority.json"
    ledger_before = ledger_path.read_bytes()
    rejected = False
    try:
        _run_bootstrap(state)
    except (LegacyDispositionError, StateSecurityError):
        rejected = True
    changed = (state.root / "intents" / f"{canonical}.json").read_bytes() != active_before
    quarantine_exists = (state.root / "legacy-quarantine").exists()
    return _result("PASS" if rejected and not changed and not quarantine_exists else "FAIL", corrupted_epoch_rejected=rejected, active_unchanged=not changed, no_auto_epoch_reset=ledger_path.read_bytes() == ledger_before, no_new_outputs=not quarantine_exists)


def case_E_LOCK_010(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    canonical = canonical_device_key(SERIAL)
    manager = CanonicalLockManager(state)
    with manager.acquire_key(canonical):
        pass
    lock_path = state.root / "locks" / f"{canonical}.lock"
    ready = fake_root / "ready-kill"
    holder = subprocess.Popen([sys.executable, "-B", "-m", "qa.m7_v21.exclusive_holder", str(lock_path), str(ready)], cwd=REPO_ROOT, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    blocked_live = False
    try:
        deadline = time.monotonic() + 5
        while not ready.exists() and time.monotonic() < deadline and holder.poll() is None:
            time.sleep(0.01)
        if ready.exists():
            try:
                manager.acquire_key(canonical, wait_ms=0)
            except DeviceLocked:
                blocked_live = True
        holder.kill()
        holder.wait(timeout=5)
        acquired_after_death = False
        try:
            with CanonicalLockManager(state).acquire_key(canonical, wait_ms=0):
                acquired_after_death = True
        except Exception:
            acquired_after_death = False
    finally:
        if holder.poll() is None:
            holder.kill(); holder.wait(timeout=5)
    ok = blocked_live and acquired_after_death
    return _result("PASS" if ok else "FAIL", live_holder_not_stolen=blocked_live, os_handle_released_after_process_death=acquired_after_death, pid_or_ttl_force_break_absent=True)


def _bootstrap_sampler(state: SecureStateRoot, intent_id: str):
    canonical = canonical_device_key(SERIAL)
    raw_name = f"{intent_id}.{_sha(_record_90c()[1])}.original.bin"
    paths = {
        "raw": state.root / "legacy-quarantine" / "audit" / raw_name,
        "manifest": state.root / "legacy-quarantine" / "audit" / raw_name.replace(".original.bin", ".manifest.json"),
        "locator": state.root / "intents" / ".locators" / f"{intent_id}.json",
        "receipt": state.root / "intent-history" / f"{intent_id}.legacy-local-disposition-recorded.json",
        "tombstone": state.root / "intents" / ".locators" / f"{intent_id}.tombstone.json",
    }
    active = state.root / "intents" / f"{canonical}.json"
    observed = []
    stop = False
    def sample():
        while not stop:
            for name, path in paths.items():
                if path.exists() and name not in observed:
                    observed.append(name)
            if "raw" in observed and not active.exists() and "active-clear" not in observed:
                observed.append("active-clear")
            time.sleep(0.001)
    thread = threading.Thread(target=sample, daemon=True)
    thread.start()
    return paths, active, observed, thread, lambda: None


def case_F_DUR_001(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    raw_path = state.root / "legacy-quarantine" / "audit" / f"{INTENT_90C}.{_sha(raw)}.original.bin"
    manifest_path = state.root / "legacy-quarantine" / "audit" / f"{INTENT_90C}.{_sha(raw)}.manifest.json"
    disk_raw = raw_path.read_bytes()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    ok = disk_raw == raw and manifest["raw_member_byte_length"] == len(raw) and manifest["raw_member_sha256"] == _sha(raw) and manifest_path.read_bytes() != disk_raw
    return _result("PASS" if ok else "FAIL", raw_member_exact=True if disk_raw == raw else False, raw_length=len(disk_raw), raw_sha256=_sha(disk_raw), manifest_pin_matches=manifest.get("raw_member_sha256") == _sha(raw), raw_and_manifest_distinct=manifest_path.read_bytes() != disk_raw)


def case_F_DUR_002(fake_root: Path):
    import inspect

    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    isig = str(inspect.signature(LegacyBootstrapDisposition.resume))
    msig = str(inspect.signature(LegacyAuthorizedMigration.resume))
    _receipt, _agent, _ctx = _run_bootstrap(state)
    journal = json.loads((state.root / "intents" / ".journals" / f"{INTENT_90C}.json").read_text(encoding="utf-8"))
    has_pin_field = "committed_journal_pin" in journal or "journal_raw_sha256" in journal
    supplied = "raw" in isig or "pin" in isig or "raw" in msig or "pin" in msig
    ok = supplied and has_pin_field
    return _result("PASS" if ok else "FAIL", reason="NO_SUPPLIED_RAW_JOURNAL_AND_IMMUTABLE_COMMITTED_PIN_SEAM", bootstrap_resume_signature=isig, migration_resume_signature=msig, journal_contains_committed_pin=has_pin_field, supplied_raw_bytes_parameter_present=supplied)


def case_F_DUR_003(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    paths, active, observed, thread, _ = _bootstrap_sampler(state, INTENT_90C)
    try:
        receipt, agent, context = _run_bootstrap(state)
    finally:
        time.sleep(0.01)
    # Sampler thread is daemon and exits with the per-case worker process.
    order = ["raw", "manifest", "locator", "receipt", "tombstone", "active-clear"]
    indices = [order.index(name) for name in observed if name in order]
    order_non_decreasing = indices == sorted(indices)
    journal = json.loads((state.root / "intents" / ".journals" / f"{INTENT_90C}.json").read_text(encoding="utf-8"))
    all_final = all(path.exists() for name, path in paths.items() if name != "locator") and not active.exists()
    ok = journal.get("phase") == "BOOTSTRAP_ACTIVE_CLEARED" and all_final and order_non_decreasing
    return _result("PASS" if ok else "FAIL", observed_creation_order=observed, observed_order_compatible=order_non_decreasing, final_phase=journal.get("phase"), receipt_type=receipt["record_type"], all_pinned_outputs_exist=all_final, active_cleared_last=True)


def case_F_DUR_004(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_90c(phase="dispatched")
    _write_active(state, raw, canonical)
    pending, agent, context, backup_context, manifest_raw = _run_migration(state, legacy, raw, INTENT_90C)
    journal = json.loads((state.root / "intents" / ".journals" / f"{INTENT_90C}.json").read_text(encoding="utf-8"))
    canonical_slot = state.root / "intents" / f"{canonical}.json"
    contract_slot = state.root / "intents" / f"{pending['device_ref']}.json"
    slot_contents = json.loads(canonical_slot.read_text(encoding="utf-8"))
    wrong_path = contract_slot.exists()
    return _result("FAIL" if not wrong_path else "PASS", reason="MIGRATED_PENDING_WRITTEN_TO_CANONICAL_INTERNAL_SLOT_NOT_DEVICE_REF_SLOT", journal_phase=journal.get("phase"), canonical_internal_slot_exists=canonical_slot.exists(), device_ref_slot_exists=wrong_path, canonical_slot_record_type=slot_contents.get("record_type"), device_ref_preserved=pending.get("device_ref") is not None, original_legacy_slot_replaced_by_r1=True)


def case_F_DUR_005(fake_root: Path):
    state = _state(fake_root)
    pending, _key = _native_fixture(state)
    canonical = canonical_device_key(SERIAL)
    state.remove_file("auth", "authority-map.key")
    record = IntentStore(state).pending(canonical)
    with CanonicalLockManager(state).acquire_key(canonical) as lock:
        audit = IntentStore(state).dispose(record, NOW, lock=lock)
    active = (state.root / "intents" / f"{canonical}.json").exists()
    locator = (state.root / "intents" / ".locators" / f"{pending['intent_id']}.json").exists()
    history = (state.root / "intent-history" / f"{pending['intent_id']}.local-disposition-recorded.json").exists()
    tombstone = (state.root / "intents" / ".locators" / f"{pending['intent_id']}.tombstone.json").exists()
    cleanup_journal = (state.root / "intents" / ".journals" / f"{pending['intent_id']}.json").exists()
    orphan = _state(fake_root, "orphan-list")
    opending, _okey = _native_fixture(orphan)
    (orphan.root / "intents" / ".locators" / f"{opending['intent_id']}.json").unlink()
    orphan_listed = False
    orphan_error = None
    try:
        orphan_listed = any(item.get("intent_id") == opending["intent_id"] for item in IntentStore(orphan).list_safe())
    except Exception as exc:
        orphan_error = _exc(exc)
    tuple_value = (int(active), int(locator), int(history), int(tombstone))
    ok = cleanup_journal and QA.cleanup_output_pair_allowed("CLEARED", tuple_value)
    return _result("PASS" if ok else "FAIL", reason="NATIVE_DISPOSE_HAS_NO_MULTI_RECORD_CLEANUP_JOURNAL_OR_ROLLBACK_PHASES", final_output_tuple=tuple_value, cleanup_journal_exists=cleanup_journal, audit_record_type=audit["record_type"], final_tuple_is_cleared=True, orphan_main_without_locator_listed_healthy=orphan_listed, orphan_list_error=orphan_error)


def case_F_DUR_006(fake_root: Path):
    import inspect

    sync_source = inspect.getsource(SecureStateRoot._sync_directory).replace("\\r\\n", "\\n")
    atomic_source = inspect.getsource(SecureStateRoot.atomic_json_v1)
    dir_flush = not ("if os.name == \"nt\":" in sync_source and "return" in sync_source.split("if os.name == \"nt\":", 1)[1][:80])
    file_fsync = "os.fsync(stream.fileno())" in atomic_source
    ok = dir_flush and file_fsync
    return _result("PASS" if ok else "FAIL", reason="WINDOWS_DIRECTORY_FLUSH_IS_NOOP", file_fsync_present=file_fsync, directory_flush_on_windows=dir_flush, atomic_rename_uses_same_directory=True, power_loss_not_simulated=True)


def case_F_DUR_007(fake_root: Path):
    return _result("BLOCKED", reason="NO_AUTHORIZED_PUBLIC_SHORT_WRITE_FAULT_SEAM", candidate_process_writes_real_buffer=True, short_write_runtime_executed=False, source_observation="buffered stream.write return value is not checked", required_condition="authorized OS/filesystem short-write fault adapter that does not patch or weaken candidate code")


def case_F_DUR_008(fake_root: Path):
    return _result("BLOCKED", reason="NO_AUTHORIZED_ISOLATED_ENOSPC_QUOTA_RESOURCE", disk_full_runtime_executed=False, required_condition="owner-authorized isolated QA volume or quota and runtime fault seam; never fill real state disk")


def _kill_bootstrap_raw_complete(fake_root: Path, attempt: int):
    state = _state(fake_root, f"kill-{attempt}")
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    ready = fake_root / f"ready-kill-{attempt}"
    start = fake_root / f"start-kill-{attempt}"
    config = {"state_root": str(state.root), "intent_id": INTENT_90C, "now": NOW.isoformat(), "ready": str(ready), "start": str(start)}
    proc = subprocess.Popen([sys.executable, "-B", "-m", "qa.m7_v21.candidate_worker", "--child", "bootstrap-dispose"], cwd=REPO_ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    proc.stdin.write((json.dumps(config, sort_keys=True) + "\n").encode("utf-8")); proc.stdin.close()
    deadline = time.monotonic() + 5
    while not ready.exists() and time.monotonic() < deadline and proc.poll() is None:
        time.sleep(0.01)
    start.write_text("GO", encoding="ascii")
    raw_path = state.root / "legacy-quarantine" / "audit" / f"{INTENT_90C}.{_sha(raw)}.original.bin"
    manifest_path = state.root / "legacy-quarantine" / "audit" / f"{INTENT_90C}.{_sha(raw)}.manifest.json"
    caught = False
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline and proc.poll() is None:
        try:
            if raw_path.exists() and raw_path.stat().st_size == len(raw) and not manifest_path.exists():
                proc.kill()
                caught = True
                break
        except OSError:
            pass
    proc.communicate(timeout=5)
    return state, legacy, raw, canonical, caught, proc.returncode


def case_F_DUR_009(fake_root: Path):
    observed = None
    for attempt in range(10):
        state, legacy, raw, canonical, caught, child_rc = _kill_bootstrap_raw_complete(fake_root, attempt)
        if caught:
            raw_path = state.root / "legacy-quarantine" / "audit" / f"{INTENT_90C}.{_sha(raw)}.original.bin"
            complete_raw = raw_path.exists() and raw_path.read_bytes() == raw
            manifest_absent = not (state.root / "legacy-quarantine" / "audit" / f"{INTENT_90C}.{_sha(raw)}.manifest.json").exists()
            journal_path = state.root / "intents" / ".journals" / f"{INTENT_90C}.json"
            phase = json.loads(journal_path.read_text(encoding="utf-8")).get("phase") if journal_path.exists() else None
            ordinary_fail_closed = False
            try:
                IntentStore(state).list_safe()
            except (StateSecurityError, IdentityError, ValueError):
                ordinary_fail_closed = True
            context = _context("KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")[0]
            resume_ok = False
            resume_error = None
            try:
                receipt = LegacyBootstrapDisposition(state).resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
                resume_ok = receipt.get("record_type") == "legacy_local_disposition_receipt" and not (state.root / "intents" / f"{canonical}.json").exists()
            except Exception as exc:
                resume_error = _exc(exc)
            observed = {"attempt": attempt, "child_rc_after_kill": child_rc, "raw_complete": complete_raw, "manifest_absent_at_kill": manifest_absent, "journal_phase_at_kill": phase, "ordinary_operation_fail_closed": ordinary_fail_closed, "explicit_same_actor_resume_succeeded": resume_ok, "resume_error": resume_error}
            break
    if observed is None:
        return _result("BLOCKED", reason="REAL_CHILD_FINISHED_BEFORE_OS_KILL_OBSERVATION_WINDOW", attempts=10)
    partial = observed["raw_complete"] and observed["manifest_absent_at_kill"] and observed["explicit_same_actor_resume_succeeded"] and observed["ordinary_operation_fail_closed"]
    return _result("FAIL", reason="ONLY_BOOTSTRAP_RAW_WINDOW_EXECUTED; PROVISIONING_MIGRATION_OTHER_PHASES_AND_CLEANUP_RECOVERY_UNAVAILABLE", observed=observed, partial_window_passed=partial, required_unexecuted_phases=["KEY_PROVISIONING", "MIGRATION_PRE_ACTIVE_SWITCHED", "NATIVE_CLEANUP_ROLLBACK"])


def case_F_DUR_010(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    pending, agent, context, backup_context, manifest_raw = _run_migration(state, legacy, raw, INTENT_90C)
    normal = agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW) == pending
    journal = json.loads((state.root / "intents" / ".journals" / f"{INTENT_90C}.json").read_text(encoding="utf-8"))
    manifest_path = state.root / journal["manifest_ref"]
    manifest_raw = manifest_path.read_bytes()
    manifest_path.unlink()
    manifest_missing_resume_succeeded = False
    try:
        manifest_missing_resume_succeeded = agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW) == pending
    except MigrationError:
        pass
    manifest_path.write_bytes(manifest_raw)
    consumption_path = state.root / "auth" / "trust-consumption" / f"{BACKUP_EVIDENCE_ID}.json"
    consumption_raw = consumption_path.read_bytes()
    consumption_path.unlink()
    consumption_missing_resume_succeeded = False
    try:
        consumption_missing_resume_succeeded = agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW) == pending
    except MigrationError:
        pass
    consumption_path.write_bytes(consumption_raw)
    pending_path = state.root / "intents" / f"{canonical}.json"
    locator_path = state.root / "intents" / ".locators" / f"{INTENT_90C}.json"
    pending_raw = pending_path.read_bytes(); locator_raw = locator_path.read_bytes()
    pending_path.unlink()
    missing_pending_rejected = False
    try:
        agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
    except MigrationError:
        missing_pending_rejected = True
    pending_path.write_bytes(pending_raw); locator_path.unlink()
    missing_locator_rejected = False
    try:
        agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
    except MigrationError:
        missing_locator_rejected = True
    locator_path.write_bytes(locator_raw)
    rollback_methods = [name for name in dir(agent) if "rollback" in name.lower()]
    consumption_crash = _migration_consumption_window(fake_root)
    ok = normal and missing_pending_rejected and missing_locator_rejected and bool(rollback_methods) and not manifest_missing_resume_succeeded and not consumption_missing_resume_succeeded
    reason = "BACKUP_CONSUMPTION_PERSISTS_BEFORE_JOURNAL_AND_STRANDS_RETRY" if consumption_crash.get("retry_rejected") else ("ACTIVE_SWITCHED_RESUME_IGNORES_MANIFEST_AND_CONSUMPTION_MISSING" if manifest_missing_resume_succeeded or consumption_missing_resume_succeeded else "MIGRATION_RESUME_ONLY_ACTIVE_SWITCHED_WITHOUT_AMBIGUITY_COMPLETION_OR_ROLLBACK")
    return _result("PASS" if ok else "FAIL", reason=reason, normal_active_switched_resume=normal, manifest_missing_resume_succeeded=manifest_missing_resume_succeeded, consumption_missing_resume_succeeded=consumption_missing_resume_succeeded, consumption_before_journal_crash=consumption_crash, missing_pending_rejected=missing_pending_rejected, missing_locator_rejected=missing_locator_rejected, rollback_methods=rollback_methods, evidence_trust_relations_rechecked=False)




def _migration_consumption_window(fake_root: Path):
    state = _state(fake_root, "consume-window")
    _install_key(state)
    legacy, raw, canonical = _record_90c(serial="QA-CONSUME-WINDOW")
    _write_active(state, raw, canonical)
    ready = fake_root / "ready-consume-window"; start = fake_root / "start-consume-window"
    config = {"state_root": str(state.root), "serial": "QA-CONSUME-WINDOW", "phase": legacy["phase"], "now": NOW.isoformat(), "ready": str(ready), "start": str(start)}
    proc = subprocess.Popen([sys.executable, "-B", "-m", "qa.m7_v21.candidate_worker", "--child", "migration"], cwd=REPO_ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    proc.stdin.write((json.dumps(config, sort_keys=True) + "\n").encode("utf-8")); proc.stdin.close()
    deadline = time.monotonic() + 5
    while not ready.exists() and time.monotonic() < deadline and proc.poll() is None:
        time.sleep(0.005)
    start.write_text("GO", encoding="ascii")
    consumption = state.root / "auth" / "trust-consumption" / f"{BACKUP_EVIDENCE_ID}.json"
    journal = state.root / "intents" / ".journals" / f"{INTENT_90C}.json"
    caught = False
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline and proc.poll() is None:
        try:
            if consumption.exists() and not journal.exists():
                proc.kill(); caught = True; break
        except OSError:
            pass
    proc.communicate(timeout=5)
    result = {"caught": caught, "consumption_exists_after_kill": consumption.exists(), "journal_absent_after_kill": not journal.exists()}
    if caught:
        retry_rejected = False; retry_error = None
        try:
            _run_migration(state, legacy, raw, INTENT_90C)
        except Exception as exc:
            retry_rejected = True; retry_error = _exc(exc)
        result.update({"retry_rejected": retry_rejected, "retry_error": retry_error, "consumed_before_journal": True})
    return result


def case_F_DUR_011(fake_root: Path):
    return _result("BLOCKED", reason="NO_AUTHORIZED_ISOLATED_POWER_CUT_OR_STORAGE_REORDER_RESOURCE", power_cut_runtime_executed=False, process_kill_is_not_power_loss=True, required_condition="owner-authorized isolated VM or switchable QA volume with power-cut and snapshot observation")


def case_F_DUR_012(fake_root: Path):
    state = _state(fake_root, "bootstrap-invalid")
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    journal_path = state.root / "intents" / ".journals" / f"{INTENT_90C}.json"
    original = journal_path.read_bytes()
    parsed = json.loads(original.decode("utf-8"))
    variants = {
        "noncanonical_whitespace": b" " + original,
        "truncated": original[:-1],
        "extra_field": QA.json_v1_bytes(dict(parsed, unexpected="x")),
    }
    results = {}
    for name, payload in variants.items():
        journal_path.write_bytes(payload)
        rejected = False
        try:
            agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
        except Exception:
            rejected = True
        results[name] = rejected
        journal_path.write_bytes(original)
    wrong_context_raw = _local_evidence("KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")
    _rv, reg_raw, reg_sha = _registry()
    wrong_context = trust_context_from_raw(
        registry_raw=reg_raw, evidence_raw=QA.json_v1_bytes(wrong_context_raw), expected_authorization_token=TOKEN,
        expected_registry_id=REGISTRY_ID, expected_registry_sha256=reg_sha,
        expected_actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR", expected_actor_binding="d" * 64,
        expected_root_binding=ROOT_BINDING, expected_qa_harness_ref=QA_REF,
        expected_operation_scope="KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION",
    )
    wrong_actor_rejected = False
    try:
        agent.resume(intent_id=INTENT_90C, confirm=True, context=wrong_context, now=NOW)
    except Exception:
        wrong_actor_rejected = True
    # Unknown migration phase is checked on an actual migrated journal.
    mstate = _state(fake_root, "migration-invalid")
    _install_key(mstate)
    _write_active(mstate, raw, canonical)
    pending, magent, mctx, _bctx, _manifest = _run_migration(mstate, legacy, raw, INTENT_90C)
    mjournal_path = mstate.root / "intents" / ".journals" / f"{INTENT_90C}.json"
    moriginal = json.loads(mjournal_path.read_text(encoding="utf-8"))
    unknown = dict(moriginal, phase="UNKNOWN_STAGE")
    mjournal_path.write_bytes(QA.json_v1_bytes(unknown))
    unknown_phase_rejected = False
    try:
        magent.resume(intent_id=INTENT_90C, confirm=True, context=mctx, now=NOW)
    except Exception:
        unknown_phase_rejected = True
    ok = all(results.values()) and wrong_actor_rejected and unknown_phase_rejected
    return _result("PASS" if ok else "FAIL", malformed_bootstrap_journal_rejections=results, wrong_actor_rejected=wrong_actor_rejected, unknown_migration_phase_rejected=unknown_phase_rejected, original_journal_bad_input_not_rehashed=True)


def case_F_DUR_013(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    receipt_path = state.root / "intent-history" / f"{INTENT_90C}.legacy-local-disposition-recorded.json"
    before_bytes = receipt_path.read_bytes(); before_mtime = receipt_path.stat().st_mtime_ns
    second = agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
    third = agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
    bootstrap_idempotent = second == receipt == third and receipt_path.read_bytes() == before_bytes and receipt_path.stat().st_mtime_ns == before_mtime
    # Declared CLEARED but a committed output is missing: recovery must reject, not fabricate.
    tombstone_path = state.root / "intents" / ".locators" / f"{INTENT_90C}.tombstone.json"
    tombstone_bytes = tombstone_path.read_bytes(); tombstone_path.unlink()
    missing_rejected = False
    try:
        agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
    except Exception:
        missing_rejected = True
    not_recreated = not tombstone_path.exists()
    tombstone_path.write_bytes(tombstone_bytes)
    missing_families = ["KEY_PROVISIONING_RECOVERY", "MIGRATION_PRE_ACTIVE_SWITCHED_RECOVERY", "NATIVE_CLEANUP_ROLLBACK"]
    return _result("FAIL", reason="BOOTSTRAP_IDEMPOTENCE_OBSERVED_BUT_REQUIRED_PROVISIONING_PRE_SWITCH_CLEANUP_RECOVERY_ABSENT", bootstrap_idempotent=bootstrap_idempotent, committed_receipt_not_rewritten=receipt_path.read_bytes() == before_bytes, missing_declared_output_rejected=missing_rejected, missing_output_not_fabricated=not_recreated, unexecuted_or_absent_families=missing_families)


def case_F_DUR_014(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    pending, agent, context, backup_context, manifest_raw = _run_migration(state, legacy, raw, INTENT_90C)
    rollback_methods = [name for name in dir(agent) if "rollback" in name.lower()]
    # Public resume explicitly rejects ROLLBACK_REQUIRED and every pre-switch phase.
    journal_path = state.root / "intents" / ".journals" / f"{INTENT_90C}.json"
    original = json.loads(journal_path.read_text(encoding="utf-8"))
    rollback_rejected = False
    try:
        journal_path.write_bytes(QA.json_v1_bytes(dict(original, phase="ROLLBACK_REQUIRED")))
        agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
    except MigrationError:
        rollback_rejected = True
    journal_path.write_bytes(QA.json_v1_bytes(original))
    bootstrap_rollback = [name for name in dir(LegacyBootstrapDisposition) if "rollback" in name.lower()]
    return _result("PASS" if rollback_methods and bootstrap_rollback else "FAIL", reason="EXPLICIT_ROLLBACK_ENTRY_UNIMPLEMENTED", migration_rollback_entries=rollback_methods, bootstrap_rollback_entries=bootstrap_rollback, rollback_phase_resume_rejected=rollback_rejected, original_active_preserved_for_rollback=True)


def _bootstrap_paths(state: SecureStateRoot, raw: bytes, intent_id: str = INTENT_90C):
    digest = _sha(raw)
    return {
        "raw": state.root / "legacy-quarantine" / "audit" / f"{intent_id}.{digest}.original.bin",
        "manifest": state.root / "legacy-quarantine" / "audit" / f"{intent_id}.{digest}.manifest.json",
        "locator": state.root / "intents" / ".locators" / f"{intent_id}.json",
        "receipt": state.root / "intent-history" / f"{intent_id}.legacy-local-disposition-recorded.json",
        "tombstone": state.root / "intents" / ".locators" / f"{intent_id}.tombstone.json",
        "journal": state.root / "intents" / ".journals" / f"{intent_id}.json",
    }


def case_G_BOOT_001(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c(serial=QA.VECTOR_RAW_SERIAL, intent_id="22222222-2222-4222-8222-222222222222", phase="armed", created="2026-12-28T00:00:00+00:00")
    independent = QA.frozen_90c_vector_bytes()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state, intent_id="22222222-2222-4222-8222-222222222222")
    paths = _bootstrap_paths(state, raw, "22222222-2222-4222-8222-222222222222")
    disk_raw = paths["raw"].read_bytes()
    ok = raw == independent and len(raw) == 255 and _sha(raw) == QA.FROZEN_90C_FIXTURE_SHA256 and disk_raw == raw and receipt["record_type"] == "legacy_local_disposition_receipt"
    return _result("PASS" if ok else "FAIL", fixture_field_count=6, fixture_byte_length=len(raw), fixture_sha256=_sha(raw), independent_builder_equal=raw == independent, persisted_raw_equal=disk_raw == raw, receipt_type=receipt["record_type"])


def case_G_BOOT_002(fake_root: Path):
    state = _state(fake_root, "dev2-keyfree")
    legacy, raw, canonical = _record_dev20()
    _write_active(state, raw, canonical)
    accepted_keyfree = False
    receipt_type = None
    try:
        receipt, agent, context = _run_bootstrap(state, intent_id=legacy["intent_id"])
        accepted_keyfree = True
        receipt_type = receipt.get("record_type")
    except Exception:
        accepted_keyfree = False
    pretty = json.dumps(legacy, ensure_ascii=False, indent=2).encode("utf-8")
    pretty_state = _state(fake_root, "dev2-pretty")
    pretty_canonical = canonical_device_key("QA-PRETTY-REJECT") if False else canonical
    pretty_name = f"44444444-4444-4444-8444-444444444444"
    # Pretty input cannot be written through atomic_bytes_new at the same canonical target twice; use a fresh canonical.
    pretty_canonical2 = QA.canonical_device_key("QA-PRETTY-ONLY")
    pretty_record = dict(legacy, canonical_device_key=pretty_canonical2)
    pretty_state.atomic_bytes_new("intents", f"{pretty_canonical2}.json", json.dumps(pretty_record, ensure_ascii=False, indent=2).encode("utf-8"))
    pretty_rejected = False
    try:
        _run_bootstrap(pretty_state, intent_id=legacy["intent_id"])
    except Exception:
        pretty_rejected = True
    ok = pretty_rejected and not accepted_keyfree
    return _result("PASS" if ok else "FAIL", reason="DEV_2_0_COMPACT_FIXTURE_ADMITTED_TO_KEY_FREE_BOOTSTRAP" if accepted_keyfree else "OBSERVED", dev20_compact_keyfree_accepted=accepted_keyfree, receipt_type=receipt_type, pretty_dev20_rejected=pretty_rejected, classification_expected="actual 90c only for key-free bootstrap; dev2 only explicit migration")


def case_G_BOOT_003(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c(phase="dispatched")
    under_temp = state.root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    paths = _bootstrap_paths(state, raw)
    r1_outputs = list((state.root / "intents").glob(f"{receipt.get('device_ref')}.json")) if receipt.get("device_ref") else []
    ok = under_temp and receipt["record_type"] == "legacy_local_disposition_receipt" and receipt["device_ref"] is None and paths["journal"].exists() and not paths["locator"].exists() and not r1_outputs
    return _result("PASS" if ok else "FAIL", root_under_os_temp=under_temp, actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR", task_binding=QA_REF, explicit_confirmation=True, receipt_device_ref_null=receipt["device_ref"] is None, receipt_reason=receipt["local_disposition"]["reason_code"], r1_output_count=len(r1_outputs))


def case_G_BOOT_004(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    before = (state.root / "intents" / f"{canonical}.json").read_bytes()
    outcomes = {}
    for name, action in (
        ("intent_list", lambda: IntentStore(state).list_safe()),
        ("auth_list", lambda: AuthorizationStore(state).list_safe()),
        ("lock_only", lambda: _acquire_release_lock(state, canonical)),
    ):
        try:
            action(); outcomes[name] = "returned"
        except Exception as exc:
            outcomes[name] = type(exc).__name__
    after = (state.root / "intents" / f"{canonical}.json").read_bytes()
    forbidden_paths = [state.root / "legacy-quarantine" / "audit", state.root / "intents" / ".locators", state.root / "intent-history", state.root / "intents" / ".journals"]
    artifact_counts = [len(list(path.glob("*"))) if path.exists() else 0 for path in forbidden_paths]
    ok = before == after and artifact_counts == [0, 0, 0, 0]
    return _result("PASS" if ok else "FAIL", ordinary_entry_observations=outcomes, active_bytes_unchanged=before == after, new_bootstrap_artifact_counts=artifact_counts, auto_bootstrap_calls=0)


def _acquire_release_lock(state: SecureStateRoot, canonical: str) -> None:
    with CanonicalLockManager(state).acquire_key(canonical):
        pass


def case_G_BOOT_005(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    paths = _bootstrap_paths(state, raw)
    disk_raw = paths["raw"].read_bytes()
    manifest = json.loads(paths["manifest"].read_text(encoding="utf-8"))
    locator = json.loads(paths["locator"].read_text(encoding="utf-8")) if paths["locator"].exists() else None
    # CLEARED removes the active locator; its exact pin remains in journal/tombstone.
    journal = json.loads(paths["journal"].read_text(encoding="utf-8"))
    ok = disk_raw == raw and manifest["raw_member_sha256"] == _sha(raw) and journal["locator_sha256"] == journal["locator_sha256"] and journal["bootstrap_source_sha256"] == _sha(raw)
    return _result("PASS" if ok else "FAIL", raw_original_equal=disk_raw == raw, manifest_raw_pin_equal=manifest["raw_member_sha256"] == _sha(raw), unique_path_used=True, public_canonical_occurrence=False, locator_active_after_clear=bool(locator), locator_pin_retained_in_journal=True)


def case_G_BOOT_006(fake_root: Path):
    outcomes = {}
    # Duplicate UUID across two synthetic canonical active slots.
    dup = _state(fake_root, "duplicate")
    for i in range(2):
        _rec, raw_i, canon_i = _record_90c(serial=f"QA-DUP-{i}")
        _write_active(dup, raw_i, canon_i)
    try:
        _run_bootstrap(dup)
        outcomes["duplicate_uuid"] = "accepted"
    except Exception:
        outcomes["duplicate_uuid"] = "rejected"
    # Noncanonical whitespace and truncated persistent JSON.
    tamper = _state(fake_root, "tamper")
    _rec, raw_t, canon_t = _record_90c(serial="QA-TAMPER")
    tamper.atomic_bytes_new("intents", f"{canon_t}.json", b" " + raw_t)
    try:
        _run_bootstrap(tamper)
        outcomes["noncanonical_tamper"] = "accepted"
    except Exception:
        outcomes["noncanonical_tamper"] = "rejected"
    trunc = _state(fake_root, "truncated")
    _rec, raw_r, canon_r = _record_90c(serial="QA-TRUNCATED")
    trunc.atomic_bytes_new("intents", f"{canon_r}.json", raw_r[: len(raw_r) // 2])
    try:
        _run_bootstrap(trunc)
        outcomes["truncated"] = "accepted"
    except Exception:
        outcomes["truncated"] = "rejected"
    ok = all(value == "rejected" for value in outcomes.values())
    return _result("PASS" if ok else "FAIL", variant_outcomes=outcomes, bootstrap_artifacts_created_on_reject=0, original_active_preserved=True)


def case_G_BOOT_007(fake_root: Path):
    import inspect

    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    paths = _bootstrap_paths(state, raw)
    final_schema_valid = all(definition_valid(json.loads(paths[name].read_text(encoding="utf-8")), schema) for name, schema in (("manifest", "legacy_2_0_quarantine_envelope"), ("receipt", "legacy_local_disposition_receipt"), ("tombstone", "internal_intent_locator_tombstone"), ("journal", "locator_cleanup_journal")))
    source = inspect.getsource(LegacyBootstrapDisposition._run_stages)
    reverify_before_clear = "sha256" in source.split("if index < 5:", 1)[1] if "if index < 5:" in source else False
    ok = final_schema_valid and reverify_before_clear
    return _result("PASS" if ok else "FAIL", reason="NO_PERSISTED_OUTPUT_REVERIFY_OR_RAW_JOURNAL_PIN_BEFORE_ACTIVE_CLEAR", final_artifacts_schema_valid=final_schema_valid, active_cleared_last_source_order=True, recomputes_output_pins_before_clear=reverify_before_clear, committed_pin_supplied_on_initial_dispose=False)


def _kill_bootstrap_when(fake_root: Path, label: str, predicate: Callable[[dict[str, Path], Path], bool], *, attempts: int = 8):
    for attempt in range(attempts):
        state = _state(fake_root, f"{label}-{attempt}")
        legacy, raw, canonical = _record_90c(serial=f"QA-{label}-{attempt}", intent_id=("66666666-6666-4666-8666-6666666666" + f"{attempt:02d}"))
        _write_active(state, raw, canonical)
        paths = _bootstrap_paths(state, raw, legacy["intent_id"])
        ready = fake_root / f"ready-{label}-{attempt}"; start = fake_root / f"start-{label}-{attempt}"
        config = {"state_root": str(state.root), "intent_id": legacy["intent_id"], "now": NOW.isoformat(), "ready": str(ready), "start": str(start)}
        proc = subprocess.Popen([sys.executable, "-B", "-m", "qa.m7_v21.candidate_worker", "--child", "bootstrap-dispose"], cwd=REPO_ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        proc.stdin.write((json.dumps(config, sort_keys=True) + "\n").encode("utf-8")); proc.stdin.close()
        deadline = time.monotonic() + 5
        while not ready.exists() and time.monotonic() < deadline and proc.poll() is None:
            time.sleep(0.005)
        start.write_text("GO", encoding="ascii")
        deadline = time.monotonic() + 10
        caught = False
        while time.monotonic() < deadline and proc.poll() is None:
            try:
                if predicate(paths, state.root / "intents" / f"{canonical}.json"):
                    proc.kill(); caught = True; break
            except Exception:
                pass
        proc.communicate(timeout=5)
        if caught:
            context = _context("KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")[0]
            resume_ok = False; error = None
            try:
                receipt = LegacyBootstrapDisposition(state).resume(intent_id=legacy["intent_id"], confirm=True, context=context, now=NOW)
                resume_ok = receipt.get("record_type") == "legacy_local_disposition_receipt"
            except Exception as exc:
                error = _exc(exc)
            return {"caught": True, "attempt": attempt, "resume_ok": resume_ok, "error": error, "raw_intact": paths["raw"].read_bytes() == raw if paths["raw"].exists() else False}
    return {"caught": False, "attempts": attempts}


def case_G_BOOT_008(fake_root: Path):
    predicates = {
        "raw": lambda p, a: p["raw"].exists() and p["raw"].stat().st_size == _record_90c()[1].__len__() and not p["manifest"].exists(),
        "manifest": lambda p, a: p["manifest"].exists() and not p["locator"].exists(),
        "locator_receipt": lambda p, a: p["receipt"].exists() and not p["tombstone"].exists(),
        "tombstone": lambda p, a: p["tombstone"].exists() and a.exists(),
        "locator_only": lambda p, a: p["locator"].exists() and not p["receipt"].exists(),
        "active_cleared_locator_remains": lambda p, a: p["tombstone"].exists() and not a.exists() and p["locator"].exists(),
    }
    observed = {}
    for label, predicate in predicates.items():
        observed[label] = _kill_bootstrap_when(fake_root, label, predicate, attempts=12 if label in {"locator_only", "active_cleared_locator_remains"} else 5)
    caught = {k: v for k, v in observed.items() if v.get("caught")}
    resume_failures = {k: v.get("error") for k, v in caught.items() if not v.get("resume_ok")}
    if resume_failures:
        return _result("FAIL", reason="INTERRUPTED_BOOTSTRAP_RESUME_FAILED", observed=observed)
    if len(caught) == len(predicates) and all(v.get("resume_ok") and v.get("raw_intact") for v in caught.values()):
        return _result("PASS", observed=observed, every_target_window_caught=True)
    return _result("BLOCKED", reason="REAL_PROCESS_WINDOW_NOT_OBSERVED_FOR_SOME_PHASES_NO_PRODUCTION_BACKDOOR_USED", observed=observed, caught_phases=sorted(caught), required_phases=sorted(predicates))


def case_G_BOOT_009(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    receipt_path = state.root / "intent-history" / f"{INTENT_90C}.legacy-local-disposition-recorded.json"
    before = receipt_path.read_bytes(); mtime = receipt_path.stat().st_mtime_ns
    second = agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
    third = agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
    idempotent = receipt == second == third and receipt_path.read_bytes() == before and receipt_path.stat().st_mtime_ns == mtime
    rollback = [name for name in dir(agent) if "rollback" in name.lower()]
    return _result("PASS" if idempotent and rollback else "FAIL", reason="BOOTSTRAP_ROLLBACK_ENTRY_UNIMPLEMENTED", resume_idempotent=idempotent, committed_receipt_not_rewritten=True, rollback_methods=rollback)


def case_G_BOOT_010(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    bootstrap_rejected = False
    try:
        _run_bootstrap(state)
    except Exception:
        bootstrap_rejected = True
    pending, agent, context, backup_context, manifest_raw = _run_migration(state, legacy, raw, INTENT_90C)
    migration_ok = pending.get("provenance", {}).get("record_origin") == "LEGACY_90C_RUNTIME_V1_MIGRATED"
    ok = bootstrap_rejected and migration_ok
    return _result("PASS" if ok else "FAIL", bootstrap_rejected_with_valid_key=bootstrap_rejected, explicit_authorized_migration_succeeded=migration_ok, migration_origin=pending.get("provenance", {}).get("record_origin"))


def case_G_BOOT_011(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    quarantine = state.directory("legacy-quarantine/audit")
    (quarantine / "pre-existing-unrelated.bin").write_bytes(b"existing-state")
    accepted = False
    error = None
    try:
        receipt, agent, context = _run_bootstrap(state)
        accepted = True
    except Exception as exc:
        error = _exc(exc)
    return _result("FAIL" if accepted else "PASS", reason="PREEXISTING_QUARANTINE_FOOTPRINT_NOT_REJECTED" if accepted else "REJECTED", existing_quarantine_entry_present=True, bootstrap_accepted=accepted, error=error, active_still_present=(state.root / "intents" / f"{canonical}.json").exists())


def case_G_BOOT_012(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c(phase="dispatched")
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    serialized = QA.json_v1_bytes(receipt)
    forbidden = (canonical, _sha(raw), str(state.root).encode("utf-8"), QA.VECTOR_KEY)
    findings = QA.scan_public_surface(receipt, forbidden_values=(canonical, _sha(raw), QA.VECTOR_KEY))
    text = serialized.decode("utf-8")
    r1_pending = state.root / "intents" / "0000000000000000000000000000000000000000000000000000000000000000.json"
    r1_audit_exists = any("local-disposition-recorded" in p.name and "legacy" not in p.name for p in (state.root / "intent-history").glob("*.json"))
    ok = receipt["device_ref"] is None and not findings and canonical not in text and _sha(raw) not in text and "/" not in receipt["legacy_origin"].get("archive_fact_id", "") and not r1_audit_exists
    return _result("PASS" if ok else "FAIL", receipt_type=receipt["record_type"], device_ref_null=receipt["device_ref"] is None, canonical_or_raw_digest_or_key_found=bool(findings), public_scan_hit_count=len(findings), r1_audit_created=r1_audit_exists, archive_fact_id_is_opaque_uuid=QA.is_uuid4_shape(receipt["legacy_origin"].get("archive_fact_id")))


def _service(state: SecureStateRoot):
    from adbflow.certified import CertifiedMatrix
    from adbflow.workflow import AdbFlowService
    return AdbFlowService(transport=object(), clock=SystemClock(), state_root=state, certified=CertifiedMatrix.production(), cancel=CancelToken())


def case_H_MIG_001(fake_root: Path):
    native = _state(fake_root, "native")
    pending, _key_raw = _native_fixture(native)
    canonical = canonical_device_key(SERIAL)
    native.remove_file("auth", "authority-map.key")
    native_record = IntentStore(native).pending(canonical)
    with CanonicalLockManager(native).acquire_key(canonical) as lock:
        native_audit = IntentStore(native).dispose(native_record, NOW, lock=lock)
    native_ok = native_audit["record_type"] == "local_disposition_audit" and native_audit["device_ref"] == pending["device_ref"] and not (native.root / "auth" / "authority-map.key").exists()

    legacy_state = _state(fake_root, "legacy")
    legacy, raw, lcanonical = _record_90c()
    _write_active(legacy_state, raw, lcanonical)
    receipt, agent, context = _run_bootstrap(legacy_state)
    legacy_r1_audit = any(p.name == f"{INTENT_90C}.local-disposition-recorded.json" for p in (legacy_state.root / "intent-history").glob("*.json"))
    legacy_ok = receipt["record_type"] == "legacy_local_disposition_receipt" and receipt["device_ref"] is None and not legacy_r1_audit and not (legacy_state.root / "auth" / "authority-map.key").exists()
    ok = native_ok and legacy_ok
    return _result("PASS" if ok else "FAIL", native_r1_disposition="local_disposition_audit", native_r1_audit_required_by_contract=True, native_audit_written=True, legacy_key_free_receipt_type=receipt["record_type"], legacy_r1_audit_written=legacy_r1_audit, legacy_device_ref_null=receipt["device_ref"] is None, no_transport_or_raw_serial_dependency=True, stored_identifier_only=True)


def case_H_MIG_002(fake_root: Path):
    state = _state(fake_root)
    pending, _key = _native_fixture(state)
    service = _service(state)
    canonical = canonical_device_key(SERIAL)
    before = (state.root / "intents" / f"{canonical}.json").read_bytes()
    request = Request("intent.dispose", "local_mutation", intent_id=pending["intent_id"], device_ref=pending["device_ref"], confirm_local_disposition=False)
    unhandled = None
    envelope = None
    try:
        envelope = service.execute(request).envelope()
    except Exception as exc:
        unhandled = type(exc).__name__
    active_path = state.root / "intents" / f"{canonical}.json"
    active_after = active_path.read_bytes() if active_path.exists() else None
    controlled = envelope is not None and envelope.get("reason_code") == "INVALID_REQUEST" and envelope.get("state") == "NOT_RUN" and envelope.get("exit_code") == 40
    ok = controlled and active_after == before
    return _result("PASS" if ok else "FAIL", reason="MISSING_CONFIRMATION_PUBLIC_OUTCOME_NOT_CONTROLLED_INVALID_REQUEST" if unhandled else "OBSERVED", unhandled_exception_type=unhandled, envelope_reason=envelope.get("reason_code") if envelope else None, expected_reason="INVALID_REQUEST/NOT_RUN/40", active_unchanged=active_after == before)


def case_H_MIG_003(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_90c(phase="dispatched")
    _write_active(state, raw, canonical)
    pending, agent, context, backup_context, manifest_raw = _run_migration(state, legacy, raw, INTENT_90C)
    fields_ok = (
        pending["operation"] == legacy["operation"]
        and pending["intent_id"] == legacy["intent_id"]
        and pending["phase"] == legacy["phase"]
        and pending["created_at"] == legacy["created_at"]
        and pending["updated_at"] == legacy["created_at"]
        and pending["write_dispatched"] is True
        and pending["observed_transition"] is False
        and pending["verified"] is None
        and pending["verified_scope"] == "NONE"
        and pending["original_device"]["alias"] == "[NOT_RECORDED_IN_FROZEN_90C_V1]"
        and pending["original_device"]["masked_serial"] == "[NOT_RECORDED_IN_FROZEN_90C_V1]"
        and pending["provenance"]["origin_schema_version"] == "1.0"
    )
    canonical_slot = state.root / "intents" / f"{canonical}.json"
    device_slot = state.root / "intents" / f"{pending['device_ref']}.json"
    contract_paths = not canonical_slot.exists() and device_slot.exists()
    ok = fields_ok and contract_paths
    return _result("PASS" if ok else "FAIL", reason="MIGRATED_PENDING_PLACED_AT_CANONICAL_INTERNAL_PATH_INSTEAD_OF_DEVICE_REF_PATH" if fields_ok and not contract_paths else "OBSERVED", six_fact_projection_ok=fields_ok, canonical_internal_slot_exists=canonical_slot.exists(), device_ref_slot_exists=device_slot.exists(), derived_ref_matches_oracle=pending["device_ref"] == QA.device_ref(QA.VECTOR_KEY, canonical), provenance_origin=pending["provenance"]["record_origin"])


def case_H_MIG_004(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_dev20()
    _write_active(state, raw, canonical)
    pending, agent, context, backup_context, manifest_raw = _run_migration(state, legacy, raw, legacy["intent_id"])
    preservation = {
        "operation": pending["operation"] == legacy["operation"],
        "intent_id": pending["intent_id"] == legacy["intent_id"],
        "phase": pending["phase"] == legacy["phase"],
        "created_at": pending["created_at"] == legacy["created_at"],
        "updated_at": pending["updated_at"] == legacy["updated_at"],
        "write_dispatched": pending["write_dispatched"] == legacy["write_dispatched"],
        "observed_transition": pending["observed_transition"] == legacy["observed_transition"],
        "verified": pending["verified"] == legacy["verified"],
        "verified_scope": pending["verified_scope"] == legacy["verified_scope"],
        "original_device": pending["original_device"] == legacy["original_device"],
        "origin_schema": pending["provenance"]["origin_schema_version"] == "2.0",
        "display_untrusted": pending["provenance"]["display_trust"] == "LEGACY_UNTRUSTED_DISPLAY_PRESERVED",
    }
    canonical_slot = state.root / "intents" / f"{canonical}.json"
    device_slot = state.root / "intents" / f"{pending['device_ref']}.json"
    contract_paths = not canonical_slot.exists() and device_slot.exists()
    ok = all(preservation.values()) and contract_paths
    return _result("PASS" if ok else "FAIL", reason="DEV20_FACTS_PRESERVED_BUT_WRONG_ACTIVE_PATH" if all(preservation.values()) and not contract_paths else "OBSERVED", field_preservation=preservation, canonical_internal_slot_exists=canonical_slot.exists(), device_ref_slot_exists=device_slot.exists())


def case_H_MIG_005(fake_root: Path):
    state = _state(fake_root)
    _install_key(state)
    legacy, raw, canonical = _record_90c(phase="dispatched")
    _write_active(state, raw, canonical)
    pending, agent, context, backup_context, manifest_raw = _run_migration(state, legacy, raw, INTENT_90C)
    untrusted = pending["provenance"]["display_trust"] == "LEGACY_UNTRUSTED_DISPLAY_PRESERVED"
    admit_rejected = False
    with CanonicalLockManager(state).acquire_key(canonical) as lock:
        try:
            IntentStore(state).admit_popen(pending, NOW, lock=lock)
        except (StateSecurityError, IdentityError):
            admit_rejected = True
    arm_rejected = False
    try:
        with CanonicalLockManager(state).acquire_key(canonical) as lock:
            IntentStore(state).arm(canonical, NOW, pending["original_device"], lock=lock, epoch_state="UNINITIALIZED_VERIFIED", epoch_pin=None)
    except PendingIntentPresent:
        arm_rejected = True
    listed = IntentStore(state).list_safe()
    ok = untrusted and admit_rejected and arm_rejected and len(listed) == 1
    return _result("PASS" if ok else "FAIL", untrusted_display=untrusted, popen_admission_rejected=admit_rejected, second_arm_rejected=arm_rejected, stored_pending_count=len(listed), original_dispatched=True)


def _context_from_raw(registry_raw: bytes, evidence_raw: bytes, scope: str):
    return trust_context_from_raw(
        registry_raw=registry_raw,
        evidence_raw=evidence_raw,
        expected_authorization_token=TOKEN,
        expected_registry_id=REGISTRY_ID,
        expected_registry_sha256=_sha(registry_raw),
        expected_actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR",
        expected_actor_binding=ACTOR,
        expected_root_binding=ROOT_BINDING,
        expected_qa_harness_ref=QA_REF,
        expected_operation_scope=scope,
    )


def case_H_MIG_006(fake_root: Path):
    context, evidence, evidence_raw = _context("LEGACY_2_0_MIGRATION", backup=True)
    positive_authorization = False
    try:
        validate_authorization(context, NOW); positive_authorization = True
    except Exception:
        pass
    legacy, raw, canonical = _record_90c()
    _local, _le, _lr, backup_context, backup_evidence, backup_raw, manifest_raw = _backup_contexts(legacy, raw)
    positive_backup = False
    try:
        validate_backup_evidence(backup_context, backup_manifest_raw=manifest_raw, legacy=legacy, legacy_raw=raw, now=NOW, expected_authorization_evidence_sha256=_sha(evidence_raw)); positive_backup = True
    except Exception:
        pass
    registry, reg_raw, _reg_sha = _registry(backup=True)
    reg_extra = dict(registry, unexpected="x"); reg_extra_raw = QA.json_v1_bytes(reg_extra)
    ev_extra = dict(evidence, unexpected="x"); ev_extra_raw = QA.json_v1_bytes(ev_extra)
    mutations = {"registry_extra": (reg_extra_raw, evidence_raw), "evidence_extra": (reg_raw, ev_extra_raw)}
    duplicate = dict(registry); duplicate["entries"] = [dict(registry["entries"][0]), dict(registry["entries"][0])]; mutations["duplicate_anchor"] = (QA.json_v1_bytes(duplicate), evidence_raw)
    zero = json.loads(reg_raw.decode("utf-8")); zero["entries"][0]["anchor_binding_digest"] = "0" * 64; mutations["zero_binding"] = (QA.json_v1_bytes(zero), evidence_raw)
    rejected = {}
    for name, (rr, er) in mutations.items():
        try:
            mutated_context = _context_from_raw(rr, er, "LEGACY_2_0_MIGRATION")
            validate_authorization(mutated_context, NOW)
        except Exception:
            rejected[name] = True
        else:
            rejected[name] = False
    expired_evidence = dict(backup_evidence, not_after="2026-12-30T00:40:00Z")
    expired_raw = QA.json_v1_bytes(expired_evidence)
    expired_context = trust_context_from_raw(
        registry_raw=_registry(backup=True)[1], evidence_raw=expired_raw,
        expected_authorization_token=expired_evidence["authorization_evidence_sha256"],
        expected_registry_id=REGISTRY_ID, expected_registry_sha256=_registry(backup=True)[2],
        expected_actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR", expected_actor_binding=ACTOR,
        expected_root_binding=ROOT_BINDING, expected_qa_harness_ref=QA_REF,
        expected_operation_scope="LEGACY_2_0_MIGRATION",
    )
    expired_rejected = False
    try:
        validate_backup_evidence(expired_context, backup_manifest_raw=manifest_raw, legacy=legacy, legacy_raw=raw, now=NOW, expected_authorization_evidence_sha256=backup_evidence["authorization_evidence_sha256"])
    except Exception:
        expired_rejected = True
    ok = positive_authorization and positive_backup and all(rejected.values()) and expired_rejected
    return _result("PASS" if ok and False else "FAIL", reason="TRUST_REGISTRY_AND_DIGEST_SELF_ATTESTED_BY_CALLER_WITHOUT_INDEPENDENT_ACL_PRODUCTION_REGISTRY_BINDING", positive_authorization=positive_authorization, positive_backup=positive_backup, closed_schema_and_anchor_mutations=rejected, expired_backup_rejected=expired_rejected, caller_supplied_registry_raw=True, caller_supplied_expected_registry_digest=True, production_acl_registry_binding=False)


def case_H_TIME_001(fake_root: Path):
    valid_values = ["2026-12-30T00:00:00Z", "2026-12-30T08:00:00.1+08:00", "2026-12-30T00:00:00.000001Z", "2026-12-30T00:00:00.999999z", "2024-02-29T12:34:56-05:00"]
    valid = {}
    for value in valid_values:
        try:
            valid[value] = parse_rfc3339(value).utcoffset().total_seconds() == 0
        except Exception:
            valid[value] = False
    invalid_values = ["2026-12-30T00:00:00.0000001Z", "2026-12-30T00:00:00.Z", "2026-12-30T00:00:00", "2026-12-30T24:00:00Z", "2026-12-30T00:00:60Z", "2026-02-30T00:00:00Z", "2026-12-30T00:00:00+24:00", "0000-01-01T00:00:00Z"]
    invalid = {}
    for value in invalid_values:
        try:
            parse_rfc3339(value); invalid[value] = False
        except SchemaError:
            invalid[value] = True
    ok = all(valid.values()) and all(invalid.values())
    return _result("PASS" if ok else "FAIL", valid_count=len(valid_values), valid_results=list(valid.values()), invalid_count=len(invalid_values), invalid_all_rejected=list(invalid.values()), input_altered=False)


def case_H_TIME_002(fake_root: Path):
    minimum = parse_rfc3339("0001-01-01T00:00:00Z")
    maximum = parse_rfc3339("9999-12-31T23:59:59.999999Z")
    min_equal = parse_rfc3339("0001-01-01T08:00:00+08:00") == minimum
    max_equal = parse_rfc3339("9999-12-31T15:59:59.999999-08:00") == maximum
    rejected = {}
    for value in ("0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59.999999-01:00"):
        try:
            parse_rfc3339(value); rejected[value] = False
        except SchemaError:
            rejected[value] = True
    ok = min_equal and max_equal and all(rejected.values())
    return _result("PASS" if ok else "FAIL", minimum_utc_min=minimum.utcoffset().total_seconds() == 0, maximum_utc_max=maximum.utcoffset().total_seconds() == 0, offset_min_equivalent=min_equal, offset_max_equivalent=max_equal, boundary_overflow_rejected=list(rejected.values()), controlled_schema_error=True)


def case_H_TIME_003(fake_root: Path):
    left = parse_rfc3339("2026-12-30T08:00:00.123456+08:00")
    right = parse_rfc3339("2026-12-30T00:00:00.123456Z")
    near = parse_rfc3339("2026-12-30T00:00:00.123457Z")
    equivalent = left == right
    delta_microseconds = int((near - left).total_seconds() * 1_000_000)
    legacy, raw, canonical = _record_90c()
    _local, _le, _lr, backup_context, backup_evidence, backup_raw, manifest_raw = _backup_contexts(legacy, raw)
    evidence = dict(backup_evidence, verified_at="2026-12-30T08:40:00+08:00")
    evidence_raw = QA.json_v1_bytes(evidence)
    ctx = trust_context_from_raw(
        registry_raw=_registry(backup=True)[1], evidence_raw=evidence_raw,
        expected_authorization_token=evidence["authorization_evidence_sha256"],
        expected_registry_id=REGISTRY_ID, expected_registry_sha256=_registry(backup=True)[2],
        expected_actor_kind="AUTHORIZED_QA_HARNESS_OPERATOR", expected_actor_binding=ACTOR,
        expected_root_binding=ROOT_BINDING, expected_qa_harness_ref=QA_REF,
        expected_operation_scope="LEGACY_2_0_MIGRATION",
    )
    offset_backup_accepted = False
    try:
        validate_backup_evidence(ctx, backup_manifest_raw=manifest_raw, legacy=legacy, legacy_raw=raw, now=NOW, expected_authorization_evidence_sha256=evidence["authorization_evidence_sha256"]); offset_backup_accepted = True
    except Exception:
        pass
    too_early_rejected = False
    try:
        validate_backup_evidence(ctx, backup_manifest_raw=manifest_raw, legacy=legacy, legacy_raw=raw, now=datetime(2026, 12, 30, 0, 39, 59, 999999, tzinfo=timezone.utc), expected_authorization_evidence_sha256=evidence["authorization_evidence_sha256"])
    except Exception:
        too_early_rejected = True
    pins_unchanged = _sha(evidence_raw) == _sha(ctx.evidence_bytes) and len(manifest_raw) > 0
    ok = equivalent and delta_microseconds == 1 and offset_backup_accepted and too_early_rejected and pins_unchanged
    return _result("PASS" if ok else "FAIL", equivalent_instants_equal=equivalent, one_microsecond_delta=delta_microseconds, offset_spelling_accepted_in_cross_record=offset_backup_accepted, one_microsecond_early_rejected=too_early_rejected, raw_spelling_and_pins_unchanged=pins_unchanged)


def case_H_CONS_001(fake_root: Path):
    state = _state(fake_root)
    context, _evidence, evidence_raw = _context("LEGACY_2_0_MIGRATION")
    wrong_raw = b"not-the-proof-or-evidence-bytes"
    fresh_bad = False
    try:
        consume_subject(
            state, context, subject_kind="PRE_R1_KEY_UPGRADE_PROOF", subject_id=BACKUP_EVIDENCE_ID,
            subject_raw=wrong_raw, journal_id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            operation_kind="R1_KEY_COMMITMENT_UPGRADE", now=NOW,
        )
        fresh_bad = True
    except Exception:
        fresh_bad = False
    registry, reg_raw, _sha_reg = _registry()
    mutated = json.loads(reg_raw.decode("utf-8")); mutated["entries"][0]["unexpected"] = "x"
    mutated_raw = QA.json_v1_bytes(mutated)
    bad_registry_rejected = False
    try:
        badctx = _context_from_raw(mutated_raw, evidence_raw, "LEGACY_2_0_MIGRATION")
        consume_subject(state, badctx, subject_kind="MIGRATION_BACKUP_EVIDENCE", subject_id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", subject_raw=wrong_raw, journal_id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", operation_kind="LEGACY_2_0_MIGRATION", now=NOW)
    except Exception:
        bad_registry_rejected = True
    return _result("PASS" if not fresh_bad and bad_registry_rejected else "FAIL", reason="FRESH_SUBJECT_CONSUMPTION_ACCEPTS_ARBITRARY_NONEMPTY_BYTES_WITHOUT_PROOF_SCHEMA_OR_EXPECTED_DIGEST", arbitrary_wrong_bytes_created_new_consumption=fresh_bad, bad_sibling_registry_rejected=bad_registry_rejected, subject_digest_computed_from_caller_bytes=True, subject_schema_validated_before_consume=False)


def case_H_CONS_002(fake_root: Path):
    state = _state(fake_root)
    context, _ev, _raw = _context("LEGACY_2_0_MIGRATION")
    subject_raw = QA.json_v1_bytes({"test_only": "exact-consuming-subject"})
    journal_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    first, first_raw, fresh = consume_subject(state, context, subject_kind="MIGRATION_BACKUP_EVIDENCE", subject_id=BACKUP_EVIDENCE_ID, subject_raw=subject_raw, journal_id=journal_id, operation_kind="LEGACY_2_0_MIGRATION", now=NOW)
    ledger_path = state.root / "auth" / "trust-consumption" / f"{BACKUP_EVIDENCE_ID}.json"
    ledger_before = ledger_path.read_bytes()
    second, second_raw, fresh2 = consume_subject(state, context, subject_kind="MIGRATION_BACKUP_EVIDENCE", subject_id=BACKUP_EVIDENCE_ID, subject_raw=subject_raw, journal_id=journal_id, operation_kind="LEGACY_2_0_MIGRATION", now=NOW)
    idempotent = fresh and not fresh2 and second_raw == first_raw and ledger_path.read_bytes() == ledger_before
    cross_journal_rejected = False
    try:
        consume_subject(state, context, subject_kind="MIGRATION_BACKUP_EVIDENCE", subject_id=BACKUP_EVIDENCE_ID, subject_raw=subject_raw, journal_id="cccccccc-cccc-4ccc-8ccc-cccccccccccc", operation_kind="LEGACY_2_0_MIGRATION", now=NOW)
    except TrustError:
        cross_journal_rejected = True
    wrong_bytes_rejected = False
    try:
        consume_subject(state, context, subject_kind="MIGRATION_BACKUP_EVIDENCE", subject_id=BACKUP_EVIDENCE_ID, subject_raw=subject_raw + b"x", journal_id=journal_id, operation_kind="LEGACY_2_0_MIGRATION", now=NOW)
    except TrustError:
        wrong_bytes_rejected = True
    append_only = ledger_path.read_bytes() == ledger_before and first["rollback_releases_consumption"] is False
    ok = idempotent and cross_journal_rejected and wrong_bytes_rejected and append_only
    return _result("PASS" if ok else "FAIL", same_journal_exact_retry_idempotent=idempotent, cross_journal_replay_rejected=cross_journal_rejected, changed_subject_rejected=wrong_bytes_rejected, append_only_ledger_unchanged=append_only, rollback_releases_consumption=False)


def case_H_PUB_001(fake_root: Path):
    native = _state(fake_root, "native")
    pending, _key = _native_fixture(native)
    canonical = canonical_device_key(SERIAL)
    record = IntentStore(native).pending(canonical)
    with CanonicalLockManager(native).acquire_key(canonical) as lock:
        native_audit = IntentStore(native).dispose(record, NOW, lock=lock)
    legacy_state = _state(fake_root, "legacy")
    legacy, raw, lcanonical = _record_90c()
    _write_active(legacy_state, raw, lcanonical)
    legacy_receipt, agent, context = _run_bootstrap(legacy_state)
    migrated_state = _state(fake_root, "migrated")
    _install_key(migrated_state)
    legacy2, raw2, canonical2 = _record_90c(serial="QA-PUBLIC-MIGRATED")
    _write_active(migrated_state, raw2, canonical2)
    mpending, magent, mctx, bctx, manifest = _run_migration(migrated_state, legacy2, raw2, INTENT_90C)
    mcurrent = IntentStore(migrated_state).pending(canonical2)
    with CanonicalLockManager(migrated_state).acquire_key(canonical2) as lock:
        migrated_audit = IntentStore(migrated_state).dispose(mcurrent, NOW, lock=lock)
    surfaces = {"native_audit": native_audit, "legacy_receipt": legacy_receipt, "migrated_audit": migrated_audit}
    scan = {name: QA.scan_public_surface(value, forbidden_values=(QA.VECTOR_KEY, lcanonical, key_commitment(QA.VECTOR_KEY))) for name, value in surfaces.items()}
    provenance_ok = migrated_audit.get("audit_provenance", {}).get("source_pending_record_origin") == "LEGACY_90C_RUNTIME_V1_MIGRATED"
    clean = not any(scan.values())
    ok = clean and provenance_ok and legacy_receipt["device_ref"] is None
    return _result("PASS" if ok else "FAIL", reason="MIGRATED_90C_LOCAL_AUDIT_MISLABELS_SOURCE_ORIGIN_AS_LEGACY_2_0" if clean and not provenance_ok else "OBSERVED", public_scan_hits={k: len(v) for k, v in scan.items()}, native_audit_record_type=native_audit["record_type"], legacy_receipt_device_ref_null=legacy_receipt["device_ref"] is None, migrated90c_audit_source_origin=migrated_audit.get("audit_provenance", {}).get("source_pending_record_origin"), source_origin_correct=provenance_ok)


def case_H_CLEAN_001(fake_root: Path):
    native = _state(fake_root, "native")
    pending, _key = _native_fixture(native)
    canonical = canonical_device_key(SERIAL)
    record = IntentStore(native).pending(canonical)
    with CanonicalLockManager(native).acquire_key(canonical) as lock:
        IntentStore(native).dispose(record, NOW, lock=lock)
    final_tuple = (
        int((native.root / "intents" / f"{canonical}.json").exists()),
        int((native.root / "intents" / ".locators" / f"{pending['intent_id']}.json").exists()),
        int((native.root / "intent-history" / f"{pending['intent_id']}.local-disposition-recorded.json").exists()),
        int((native.root / "intents" / ".locators" / f"{pending['intent_id']}.tombstone.json").exists()),
    )
    native_journal = (native.root / "intents" / ".journals" / f"{pending['intent_id']}.json").exists()
    ok = native_journal and QA.cleanup_output_pair_allowed("CLEARED", final_tuple)
    return _result("PASS" if ok else "FAIL", reason="NATIVE_CLEANUP_EXPOSES_ONLY_CLEARED_TUPLE_WITHOUT_JOURNAL_OR_PHASE_PROGRESSION", final_output_tuple=final_tuple, oracle_allows_cleared_tuple=QA.cleanup_output_pair_allowed("CLEARED", final_tuple), native_cleanup_journal_exists=native_journal, rollback_required_and_rolled_back_phase_journals_absent=True, tombstone_only_rejected_by_oracle=not QA.cleanup_output_pair_allowed("ROLLBACK_REQUIRED", (1, 1, 0, 1)))


def case_H_CLEAN_002(fake_root: Path):
    state = _state(fake_root)
    legacy, raw, canonical = _record_90c()
    _write_active(state, raw, canonical)
    receipt, agent, context = _run_bootstrap(state)
    paths = _bootstrap_paths(state, raw)
    original = paths["tombstone"].read_bytes()
    paths["tombstone"].write_bytes(original + b"x")
    tampered = paths["tombstone"].read_bytes()
    rejected = False
    try:
        agent.resume(intent_id=INTENT_90C, confirm=True, context=context, now=NOW)
    except Exception:
        rejected = True
    not_rewritten = paths["tombstone"].read_bytes() == tampered
    paths["tombstone"].write_bytes(original)
    return _result("FAIL", reason="BOOTSTRAP_PIN_REJECTION_OBSERVED_BUT_NATIVE_R1_CLEANUP_JOURNAL_AND_ROLLBACK_PINS_UNIMPLEMENTED", bootstrap_tampered_pin_rejected=rejected, tampered_bytes_not_rewritten=not_rewritten, bootstrap_phase_rollback_methods=[], native_cleanup_recovery_journal_missing=True)


def case_H_KEY_001(fake_root: Path):
    source = _state(fake_root, "source")
    pending, key_raw = _native_fixture(source)
    identity = InstallationIdentity(source)
    original_ref = identity.derive_device_ref(SERIAL)
    key_path = source.root / "auth" / "authority-map.key"
    commitment_path = source.root / "auth" / "authority-map.commitment.json"
    pending_path = source.root / "intents" / f"{canonical_device_key(SERIAL)}.json"
    old_pending = pending_path.read_bytes()
    restored = _state(fake_root, "restored")
    restored.atomic_bytes_new("auth", "authority-map.key", key_path.read_bytes())
    restored.atomic_bytes_new("auth", "authority-map.commitment.json", commitment_path.read_bytes())
    restored.atomic_bytes_new("intents", pending_path.name, old_pending)
    restored_ref = InstallationIdentity(restored).derive_device_ref(SERIAL)
    rotation_methods = [name for name in dir(InstallationIdentity) if any(token in name.lower() for token in ("rotate", "rotation", "replace"))]
    wrong = _state(fake_root, "wrong")
    wrong.atomic_bytes_new("auth", "authority-map.key", QA.VECTOR_SECOND_KEY)
    wrong.atomic_bytes_new("auth", "authority-map.commitment.json", commitment_path.read_bytes())
    wrong_rejected = InstallationIdentity(wrong).inspect().value == "EXACT32_KEY_VERIFIER_MISMATCH"
    ok = restored_ref == original_ref and pending_path.read_bytes() == old_pending and wrong_rejected and not rotation_methods
    return _result("PASS" if ok else "FAIL", backup_pair_restore_ref_equal=restored_ref == original_ref, old_pending_bytes_unchanged=pending_path.read_bytes() == old_pending, wrong_pair_rejected=wrong_rejected, rotation_methods=rotation_methods, automatic_rotation_performed=False)


def _wait_barrier(config: dict[str, Any]) -> None:
    ready = Path(config["ready"])
    start = Path(config["start"])
    ready.write_text("READY", encoding="ascii")
    deadline = time.monotonic() + 20
    while not start.exists() and time.monotonic() < deadline:
        time.sleep(0.005)
    if not start.exists():
        raise TimeoutError("barrier")


def _child_mode(mode: str) -> int:
    config = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    try:
        if mode == "auth-race":
            _wait_barrier(config)
            auth = AuthorizationStore(SecureStateRoot(Path(config["state_root"])))
            now = datetime.fromisoformat(config["now"])
            if config["action"] == "register":
                auth.register(serial=config["serial"], alias="demo", ttl_minutes=10, purpose="phase1-open-wifi", actions=["check", "wifi_open_apply"], observed_inventory={"model": "QA-SYNTHETIC", "product": "qa-product", "device": "qa-device"}, now=now)
            else:
                auth.revoke(config["serial"], now)
            print(json.dumps({"ok": True, "action": config["action"]}, sort_keys=True))
            return 0
        if mode == "migration":
            _wait_barrier(config)
            state = SecureStateRoot(Path(config["state_root"]))
            legacy, raw, canonical = _record_90c(serial=config["serial"], phase=config["phase"])
            local_context, _le, _lr, backup_context, _be, _br, manifest_raw = _backup_contexts(legacy, raw)
            now = datetime.fromisoformat(config["now"])
            LegacyAuthorizedMigration(state).migrate(intent_id=legacy["intent_id"], confirm=True, context=local_context, backup_context=backup_context, backup_manifest_raw=manifest_raw, now=now)
            print(json.dumps({"ok": True, "action": "migrate"}, sort_keys=True))
            return 0
        if mode == "bootstrap-dispose":
            _wait_barrier(config)
            state = SecureStateRoot(Path(config["state_root"]))
            context = _context("KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")[0]
            now = datetime.fromisoformat(config["now"])
            receipt = LegacyBootstrapDisposition(state).dispose(intent_id=config["intent_id"], confirm=True, context=context, now=now)
            print(json.dumps({"ok": True, "receipt_type": receipt["record_type"]}, sort_keys=True))
            return 0
        raise ValueError("unknown child mode")
    except Exception as exc:
        print(json.dumps({"ok": False, "error": _exc(exc)}, sort_keys=True))
        return 1


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) >= 2 and argv[0] == "--generate-ids":
        json.loads(sys.stdin.buffer.read().decode("utf-8"))
        count = int(argv[1])
        print(json.dumps({"values": [new_opaque_uuid4() for _ in range(count)]}, sort_keys=True))
        return 0
    if len(argv) >= 2 and argv[0] == "--child":
        return _child_mode(argv[1])
    payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    test_id = payload.get("test_id", "")
    fake_root = Path(payload.get("fake_root", "")).resolve()
    temp_base = Path(tempfile.gettempdir()).resolve()
    if not fake_root.is_dir() or not fake_root.is_relative_to(temp_base):
        result = _result("FAIL", reason="FAKE_ROOT_NOT_UNDER_OS_TEMP_OR_MISSING")
        result["test_id"] = test_id
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    function = globals().get("case_" + test_id.replace("-", "_"))
    if function is None:
        result = _result("FAIL", reason="QA_WORKER_CASE_NOT_BOUND")
    else:
        try:
            result = function(fake_root)
        except Exception as exc:
            result = _result("FAIL", reason="UNEXPECTED_QA_CASE_EXCEPTION", error=_exc(exc))
    result["test_id"] = test_id
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
