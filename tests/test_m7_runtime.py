"""Offline fake-root tests for the M7 v2.1 runtime primitives and protected entries."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from adbflow.auth import AuthorizationStore
from adbflow.certified import CertifiedMatrix
from adbflow.clock import CancelToken
from adbflow.contracts import CONTRACT, Outcome, Reason, Request
from adbflow.intents import IntentStore
from adbflow.locking import CanonicalLockManager
from adbflow.m7 import (
    InstallationIdentity,
    KeyState,
    IdentityError,
    commitment_sidecar,
    device_ref_for_key,
    display_for_key,
    key_commitment,
)
from adbflow.m7_legacy import LegacyBootstrapDisposition, LegacyDispositionError
from adbflow.m7_migration import LegacyAuthorizedMigration, MigrationError
from adbflow.m7_trust import trust_context_from_raw
from adbflow.redaction import canonical_device_key
from adbflow.runtime_schema import SchemaError, canonical_v1_bytes, definition_valid, parse_rfc3339
from adbflow.state import SecureStateRoot, StateSecurityError
from adbflow.workflow import AdbFlowService
from tests.helpers import FakeClock, FakeTransport


NOW = datetime(2026, 12, 30, 1, 0, 0, tzinfo=timezone.utc)
SERIAL = "ADBFLOW-VECTOR-01"
INTENT_ID = "33333333-3333-4333-8333-333333333333"
REGISTRY_ID = "11111111-1111-4111-8111-111111111111"
LOCAL_ANCHOR = "22222222-2222-4222-8222-222222222222"
BACKUP_ISSUER = "66666666-6666-4666-8666-666666666666"
BACKUP_ANCHOR = "77777777-7777-4777-8777-777777777777"
ACTOR = "a" * 64
ROOT_BINDING = "b" * 64
UPSTREAM_TOKEN = "c" * 64
BACKUP_ISSUER_BINDING = "e" * 64
BACKUP_BINDING = "7" * 64


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _entry(anchor_id: str, kind: str, binding: str, source: str, backup_kind: str | None = None) -> dict[str, object]:
    return {
        "anchor_id": anchor_id,
        "anchor_kind": kind,
        "anchor_binding_digest": binding,
        "allowed_actor_kind": "STATE_ROOT_OWNER",
        "allowed_authorization_source": source,
        "qa_harness_ref": None,
        "backup_source_kind": backup_kind,
        "active_from": "2026-12-29T00:00:00Z",
        "active_until": "2026-12-31T00:00:00Z",
        "status": "ACTIVE",
        "never_public": True,
    }


def _registry(*, backup: bool = False) -> tuple[dict[str, object], bytes, str]:
    entries = [_entry(LOCAL_ANCHOR, "ISSUER", ACTOR, "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION")]
    if backup:
        entries.extend([
            _entry(BACKUP_ISSUER, "ISSUER", BACKUP_ISSUER_BINDING, "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP"),
            _entry(BACKUP_ANCHOR, "BACKUP_SOURCE", BACKUP_BINDING, "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP", "OWNER_TRUSTED_DURABLE_BACKUP"),
        ])
    registry = {
        "record_type": "configured_trust_anchor_registry", "schema_version": "2.1",
        "contract_id": "adbflow-phase1-v2-hardened-r1", "registry_id": REGISTRY_ID,
        "registry_version": "r1", "configured_at": "2026-12-29T00:00:00Z",
        "configured_by": "STATE_ROOT_OWNER", "source_binding_digest": ROOT_BINDING,
        "entries": entries, "never_public": True,
    }
    raw = canonical_v1_bytes(registry)
    return registry, raw, hashlib.sha256(raw).hexdigest()


def _local_evidence(scope: str = "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION", *, backup: bool = False) -> dict[str, object]:
    _registry_value, _registry_raw, registry_sha = _registry(backup=backup)
    return {
        "record_type": "local_operator_authorization_evidence", "schema_version": "2.1",
        "contract_id": "adbflow-phase1-v2-hardened-r1", "operation_scope": scope,
        "actor_kind": "STATE_ROOT_OWNER", "actor_binding_digest": ACTOR,
        "state_root_binding_digest": ROOT_BINDING,
        "authorization_source": "REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION", "qa_harness_ref": None,
        "explicit_local_selection": True, "single_transaction": True,
        "authorization_evidence_sha256": UPSTREAM_TOKEN, "issued_at": "2026-12-30T00:30:00Z",
        "never_public": True, "actor_trust_anchor_id": LOCAL_ANCHOR,
        "trust_anchor_registry_id": REGISTRY_ID, "trust_anchor_registry_sha256": registry_sha,
    }


def _context(evidence: dict[str, object], scope: str, *, backup: bool = False):
    _registry_value, registry_raw, registry_sha = _registry(backup=backup)
    evidence_raw = canonical_v1_bytes(evidence)
    return trust_context_from_raw(
        registry_raw=registry_raw, evidence_raw=evidence_raw,
        expected_authorization_token=str(evidence["authorization_evidence_sha256"]),
        expected_registry_id=REGISTRY_ID, expected_registry_sha256=registry_sha,
        expected_actor_kind="STATE_ROOT_OWNER", expected_actor_binding=ACTOR,
        expected_root_binding=ROOT_BINDING, expected_qa_harness_ref=None,
        expected_operation_scope=scope,
    )


def _old_record(serial: str = SERIAL, intent_id: str = INTENT_ID, phase: str = "dispatched") -> tuple[dict[str, object], bytes, str]:
    canonical = canonical_device_key(serial)
    record = {
        "schema_version": "1.0", "canonical_device_key": canonical,
        "operation": "wifi.connect.open", "intent_id": intent_id,
        "phase": phase, "created_at": "2026-12-29T01:02:03Z",
    }
    raw = (json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
    return record, raw, canonical


def _install_key(state: SecureStateRoot, key: bytes = bytes(range(32))) -> InstallationIdentity:
    state.atomic_bytes_new("auth", "authority-map.key", key)
    state.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(key, created_at=NOW))
    return InstallationIdentity(state)


def _service(state: SecureStateRoot) -> AdbFlowService:
    return AdbFlowService(
        transport=FakeTransport(), clock=FakeClock(), state_root=state,
        certified=CertifiedMatrix.production(), cancel=CancelToken(),
    )


class InstallationIdentityTests(unittest.TestCase):
    def test_conformance_vector_and_domain_separation(self) -> None:
        key = bytes(range(32))
        canonical = canonical_device_key(SERIAL)
        self.assertEqual(canonical, "29642c54d6459dc63e0ecea11f6dc606efa05167b06f72eb54fd57cb95bdf3eb")
        self.assertEqual(device_ref_for_key(key, canonical), "593ad053ec3c382af5262de0d85121394f52002049ff73827a756f2bf47263af")
        self.assertEqual(key_commitment(key), "50fb91a8129dd3179fe391356b8acba5bb69ae119b2a6f789acea14ae9d285f3")
        self.assertNotEqual(device_ref_for_key(key, canonical), device_ref_for_key(bytes([255]) * 32, canonical))
        alias, masked = display_for_key(key, SERIAL)
        self.assertNotEqual(device_ref_for_key(key, canonical), alias)
        self.assertNotEqual(device_ref_for_key(key, canonical), masked)

    def test_exact_key_commitment_and_fail_closed_states(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            identity = _install_key(state)
            self.assertIs(identity.inspect(), KeyState.COMPLETE_MATCH)
            self.assertEqual(identity.derive_device_ref(SERIAL), "593ad053ec3c382af5262de0d85121394f52002049ff73827a756f2bf47263af")
            replacement = bytes(reversed(range(32)))
            state.remove_file("auth", "authority-map.key")
            state.atomic_bytes_new("auth", "authority-map.key", replacement)
            self.assertIs(identity.inspect(), KeyState.MISMATCH)
            with self.assertRaises(IdentityError):
                identity.derive_device_ref(SERIAL)

    def test_bad_key_length_is_rejected_without_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            state.atomic_bytes_new("auth", "authority-map.key", b"short")
            state.atomic_json("auth", "authority-map.commitment.json", commitment_sidecar(bytes(range(32)), created_at=NOW))
            self.assertIs(InstallationIdentity(state).inspect(), KeyState.PATH_OR_ACL_ERROR)
            with self.assertRaises(IdentityError):
                InstallationIdentity(state).derive_device_ref(SERIAL)

    def test_public_device_projection_contains_no_canonical(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            device = _install_key(state).device_record(SERIAL, model=None, identity_verified=True)
            self.assertNotIn("canonical_device_key", device)
            self.assertEqual(device["device_ref"], "593ad053ec3c382af5262de0d85121394f52002049ff73827a756f2bf47263af")

    def test_hard_link_alias_of_key_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            state = SecureStateRoot(Path(directory))
            identity = _install_key(state)
            key_path = state.root / "auth" / "authority-map.key"
            try:
                Path(outside, "alias.key").hardlink_to(key_path)
            except OSError:
                self.skipTest("filesystem does not expose hard-link creation in this environment")
            self.assertIs(identity.inspect(), KeyState.PATH_OR_ACL_ERROR)
            with self.assertRaises(IdentityError):
                identity.derive_device_ref(SERIAL)


class NativeIntentAndDisposeTests(unittest.TestCase):
    def _setup(self) -> tuple[SecureStateRoot, AuthorizationStore, IntentStore, dict[str, object]]:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        state = SecureStateRoot(Path(directory.name))
        identity = _install_key(state)
        auth = AuthorizationStore(state)
        auth.register(
            serial=SERIAL, alias="demo", ttl_minutes=10, purpose="phase1-open-wifi",
            actions=["check", "wifi_open_apply"],
            observed_inventory={"model": "Pixel 9", "product": "panther", "device": "panther"}, now=NOW,
        )
        record = auth.raw_lookup(SERIAL)
        assert record is not None
        store = IntentStore(state)
        lock_manager = CanonicalLockManager(state)
        with lock_manager.acquire(SERIAL) as lock:
            pending = store.arm(
                canonical_device_key(SERIAL), NOW,
                identity.device_record(SERIAL, model="Pixel 9", identity_verified=True),
                lock=lock, trusted_model_origin=True, epoch_pin=record["revocation_epoch"],
            )
        return state, auth, store, pending

    def test_native_pending_list_and_key_free_local_dispose(self) -> None:
        state, _auth, store, pending = self._setup()
        service = _service(state)
        listed = service._op_intent_list(Request("intent.list", "local_read_only")).envelope()
        self.assertEqual(listed["reason_code"], "INTENT_LISTED")
        self.assertEqual(listed["data"]["intents"][0]["device_ref"], pending["device_ref"])
        state.remove_file("auth", "authority-map.key")
        disposed = service._op_intent_dispose(Request(
            "intent.dispose", "local_mutation", intent_id=pending["intent_id"],
            device_ref=pending["device_ref"], confirm_local_disposition=True,
        )).envelope()
        self.assertEqual((disposed["state"], disposed["reason_code"], disposed["verified"]),
                         ("PASS", "LOCAL_DISPOSITION_RECORDED", None))
        self.assertEqual(disposed["device_ref"], pending["device_ref"])
        self.assertEqual(store.list_safe(), [])
        self.assertNotIn("canonical_device_key", json.dumps(disposed, sort_keys=True))
        self.assertNotIn("original_pending_canonical_sha256", json.dumps(disposed, sort_keys=True))

    def test_locator_or_pending_tamper_fails_closed(self) -> None:
        state, _auth, store, pending = self._setup()
        key = canonical_device_key(SERIAL)
        store_path = state.root / "intents" / f"{key}.json"
        tampered = json.loads(store_path.read_text(encoding="utf-8"))
        tampered["updated_at"] = "2026-12-30T01:00:01.000000Z"
        store_path.write_bytes(canonical_v1_bytes(tampered))
        with self.assertRaises(StateSecurityError):
            store.list_safe()
        envelope = _service(state)._op_intent_list(Request("intent.list", "local_read_only")).envelope()
        self.assertEqual(envelope["reason_code"], "INTERNAL_ERROR")
        self.assertEqual(envelope["data"], {})


class LegacyBootstrapTests(unittest.TestCase):
    def test_key_free_90c_bootstrap_is_raw_first_and_canonical_free(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            record, raw, canonical = _old_record()
            state.atomic_bytes_new("intents", f"{canonical}.json", raw)
            context = _context(_local_evidence(), "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")
            receipt = LegacyBootstrapDisposition(state).dispose(
                intent_id=INTENT_ID, confirm=True, context=context, now=NOW,
            )
            self.assertIsNone(receipt["device_ref"])
            self.assertEqual(receipt["record_type"], "legacy_local_disposition_receipt")
            self.assertTrue(definition_valid(receipt, "legacy_local_disposition_receipt"))
            raw_member = state.root / "legacy-quarantine" / "audit" / f"{INTENT_ID}.{hashlib.sha256(raw).hexdigest()}.original.bin"
            self.assertEqual(raw_member.read_bytes(), raw)
            journal = json.loads((state.root / "intents" / ".journals" / f"{INTENT_ID}.json").read_text(encoding="utf-8"))
            self.assertEqual(journal["phase"], "BOOTSTRAP_ACTIVE_CLEARED")
            self.assertTrue(definition_valid(journal, "locator_cleanup_journal"))
            serialized = canonical_v1_bytes(receipt)
            self.assertNotIn(canonical.encode("ascii"), serialized)
            self.assertNotIn(hashlib.sha256(raw).hexdigest().encode("ascii"), serialized)
            self.assertFalse((state.root / "intents" / f"{canonical}.json").exists())

    def test_duplicate_legacy_uuid_blocks_before_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            for serial in (SERIAL, "ADBFLOW-VECTOR-02"):
                _record, raw, canonical = _old_record(serial=serial)
                state.atomic_bytes_new("intents", f"{canonical}.json", raw)
            context = _context(_local_evidence(), "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")
            with self.assertRaises(LegacyDispositionError):
                LegacyBootstrapDisposition(state).dispose(
                    intent_id=INTENT_ID, confirm=True, context=context, now=NOW,
                )
            self.assertFalse((state.root / "legacy-quarantine").exists())

    def test_valid_key_disables_key_free_bootstrap(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            _record, raw, canonical = _old_record()
            state.atomic_bytes_new("intents", f"{canonical}.json", raw)
            _install_key(state)
            context = _context(_local_evidence(), "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")
            with self.assertRaises(LegacyDispositionError):
                LegacyBootstrapDisposition(state).dispose(
                    intent_id=INTENT_ID, confirm=True, context=context, now=NOW,
                )

    def test_explicit_resume_from_committed_raw_phase(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            _record, raw, canonical = _old_record()
            state.atomic_bytes_new("intents", f"{canonical}.json", raw)
            context = _context(_local_evidence(), "KEY_FREE_LEGACY_BOOTSTRAP_DISPOSITION")
            agent = LegacyBootstrapDisposition(state)
            original = agent._write_phase
            interrupted = False

            def fault(journal, phase, now):
                nonlocal interrupted
                if phase == "BOOTSTRAP_MANIFEST_WRITTEN" and not interrupted:
                    interrupted = True
                    raise LegacyDispositionError("synthetic interruption")
                return original(journal, phase, now)

            agent._write_phase = fault  # type: ignore[method-assign]
            with self.assertRaises(LegacyDispositionError):
                agent.dispose(intent_id=INTENT_ID, confirm=True, context=context, now=NOW)
            journal = json.loads((state.root / "intents"/".journals"/f"{INTENT_ID}.json").read_text(encoding="utf-8"))
            self.assertEqual(journal["phase"], "BOOTSTRAP_RAW_WRITTEN")
            agent._write_phase = original  # type: ignore[method-assign]
            receipt = agent.resume(intent_id=INTENT_ID, confirm=True, context=context, now=NOW)
            self.assertTrue(definition_valid(receipt, "legacy_local_disposition_receipt"))
            same = agent.resume(intent_id=INTENT_ID, confirm=True, context=context, now=NOW)
            self.assertEqual(same, receipt)
            self.assertFalse((state.root / "intents"/f"{canonical}.json").exists())


class AuthorizedMigrationTests(unittest.TestCase):
    def _migration_contexts(self, legacy: dict[str, object], raw: bytes):
        local = _local_evidence("LEGACY_2_0_MIGRATION", backup=True)
        migration_context = _context(local, "LEGACY_2_0_MIGRATION", backup=True)
        backup_manifest = canonical_v1_bytes({"synthetic": "owner-durable-backup"})
        evidence = {
            "record_type": "migration_backup_evidence", "schema_version": "2.1",
            "contract_id": "adbflow-phase1-v2-hardened-r1",
            "evidence_id": "88888888-8888-4888-8888-888888888888",
            "issuer_kind": "STATE_ROOT_OWNER", "issuer_binding_digest": BACKUP_ISSUER_BINDING,
            "actor_binding_digest": ACTOR, "state_root_binding_digest": ROOT_BINDING,
            "authorization_source": "REAL_STATE_ROOT_OWNER_DURABLE_BACKUP", "qa_harness_ref": None,
            "authorization_evidence_sha256": hashlib.sha256(canonical_v1_bytes(local)).hexdigest(),
            "backup_fact_id": "99999999-9999-4999-8999-999999999999",
            "backup_source_kind": "OWNER_TRUSTED_DURABLE_BACKUP",
            "backup_source_binding_digest": BACKUP_BINDING,
            "backup_manifest_sha256": hashlib.sha256(backup_manifest).hexdigest(),
            "backup_manifest_byte_length": len(backup_manifest),
            "subject_intent_id": legacy["intent_id"], "subject_contract_id": "adbflow-phase1-v2-hardened",
            "subject_schema_version": legacy["schema_version"],
            "subject_original_bytes_sha256": hashlib.sha256(raw).hexdigest(),
            "subject_original_byte_length": len(raw),
            "verification_result": "VERIFIED_DURABLE_BACKUP_MATCH",
            "verification_tool_id": "adbflow.protected.migration_backup_verify",
            "verification_tool_version": "r1", "verified_at": "2026-12-30T00:40:00Z",
            "not_after": "2026-12-30T02:00:00Z", "single_use": True, "never_public": True,
            "backup_source_anchor_id": BACKUP_ANCHOR, "issuer_anchor_id": BACKUP_ISSUER,
            "trust_anchor_registry_id": REGISTRY_ID,
            "trust_anchor_registry_sha256": migration_context.expected_registry_sha256,
        }
        backup_context = _context(evidence, "LEGACY_2_0_MIGRATION", backup=True)
        return migration_context, backup_context, backup_manifest

    def test_authorized_90c_migration_preserves_legacy_facts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            _install_key(state)
            legacy, raw, canonical = _old_record()
            state.atomic_bytes_new("intents", f"{canonical}.json", raw)
            context, backup_context, backup_manifest = self._migration_contexts(legacy, raw)
            pending = LegacyAuthorizedMigration(state).migrate(
                intent_id=INTENT_ID, confirm=True, context=context,
                backup_context=backup_context, backup_manifest_raw=backup_manifest, now=NOW,
            )
            self.assertTrue(definition_valid(pending, "pending_intent"))
            self.assertEqual(pending["provenance"]["record_origin"], "LEGACY_90C_RUNTIME_V1_MIGRATED")
            self.assertEqual(pending["write_dispatched"], True)
            self.assertNotIn("canonical_device_key", pending)
            self.assertEqual(pending["original_device"]["alias"], "[NOT_RECORDED_IN_FROZEN_90C_V1]")
            journal = json.loads((state.root / "intents" / ".journals" / f"{INTENT_ID}.json").read_text(encoding="utf-8"))
            self.assertEqual(journal["phase"], "ACTIVE_SWITCHED")
            self.assertTrue(definition_valid(journal, "legacy_migration_journal"))
            self.assertTrue((state.root / "intents"/".locators"/f"{INTENT_ID}.json").exists())
            self.assertEqual(len(IntentStore(state).list_safe()), 1)

    def test_missing_key_or_wrong_confirmation_does_not_migrate(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            legacy, raw, canonical = _old_record()
            state.atomic_bytes_new("intents", f"{canonical}.json", raw)
            context, backup_context, backup_manifest = self._migration_contexts(legacy, raw)
            with self.assertRaises(MigrationError):
                LegacyAuthorizedMigration(state).migrate(
                    intent_id=INTENT_ID, confirm=True, context=context,
                    backup_context=backup_context, backup_manifest_raw=backup_manifest, now=NOW,
                )
            self.assertEqual((state.root / "intents" / f"{canonical}.json").read_bytes(), raw)
            _install_key(state)
            with self.assertRaises(MigrationError):
                LegacyAuthorizedMigration(state).migrate(
                    intent_id=INTENT_ID, confirm=False, context=context,
                    backup_context=backup_context, backup_manifest_raw=backup_manifest, now=NOW,
                )
            self.assertEqual((state.root / "intents" / f"{canonical}.json").read_bytes(), raw)

    def test_active_switched_resume_is_idempotent_and_pin_checked(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = SecureStateRoot(Path(directory))
            _install_key(state)
            legacy, raw, canonical = _old_record()
            state.atomic_bytes_new("intents", f"{canonical}.json", raw)
            context, backup_context, backup_manifest = self._migration_contexts(legacy, raw)
            agent = LegacyAuthorizedMigration(state)
            pending = agent.migrate(
                intent_id=INTENT_ID, confirm=True, context=context,
                backup_context=backup_context, backup_manifest_raw=backup_manifest, now=NOW,
            )
            self.assertEqual(agent.resume(intent_id=INTENT_ID, confirm=True, context=context, now=NOW), pending)
            pending_path = state.root / "intents" / f"{canonical}.json"
            tampered = json.loads(pending_path.read_text(encoding="utf-8"))
            tampered["updated_at"] = "2026-12-30T01:00:01.000000Z"
            pending_path.write_bytes(canonical_v1_bytes(tampered))
            with self.assertRaises(MigrationError):
                agent.resume(intent_id=INTENT_ID, confirm=True, context=context, now=NOW)


class RuntimeSchemaTests(unittest.TestCase):
    def test_fractional_seconds_are_exact_microseconds(self) -> None:
        self.assertLess(parse_rfc3339("2026-12-30T01:00:00.000001Z"), parse_rfc3339("2026-12-30T01:00:00.000009Z"))
        self.assertEqual(parse_rfc3339("2026-12-30T09:00:00.000001+08:00"), parse_rfc3339("2026-12-30T01:00:00.000001Z"))
        with self.assertRaises(SchemaError):
            parse_rfc3339("2026-12-30T01:00:00.0000001Z")
        with self.assertRaises(SchemaError):
            parse_rfc3339("9999-12-31T23:59:59-01:00")


if __name__ == "__main__":
    unittest.main()
