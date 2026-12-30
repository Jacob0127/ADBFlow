#!/usr/bin/env python3
"""Write the machine index of synthetic positive/negative vectors."""
from __future__ import annotations
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tests/r3_akey011/vectors.json"
rows = []
def add(prefix, count, category, test, scenarios):
    assert len(scenarios) == count
    for index, (scenario, expected) in enumerate(scenarios, 1):
        rows.append({"id": f"{prefix}-{index:03d}", "category": category, "test_method": test,
                     "scenario": scenario, "expected": expected})
add("VEC-P", 12, "primitive_and_policy", "test_02_canonical_json/test_03_allowed_purposes/test_10_relroot_and_c05", [
    ("canonical UTF-8 sorted object","ACCEPT"),("duplicate JSON key","REJECT"),("NaN JSON constant","REJECT"),
    ("allowed_purposes exact ascending","ACCEPT"),("allowed_purposes reversed","REJECT"),("allowed_purposes subset","REJECT"),
    ("allowed_purposes duplicate","REJECT"),("allowed_purposes extra value","REJECT"),("relroot legal nested","ACCEPT"),
    ("relroot reserved name CON","REJECT"),("relroot traversal segment","REJECT"),("relroot trailing dot/Unicode","REJECT")])
add("VEC-W", 12, "wrapped_ciphertext", "test_04_wrapped_ciphertext", [
    ("canonical ciphertext exact plaintext length","ACCEPT"),("ciphertext padding","REJECT"),("ciphertext length plus one","REJECT"),
    ("ciphertext truncated","REJECT"),("ciphertext illegal character","REJECT"),("ciphertext non-zero unused bits","REJECT"),
    ("tag illegal base64url","REJECT"),("tag exactly 16 raw bytes","ACCEPT"),("nonce exactly 12 raw bytes","ACCEPT"),
    ("wrapped DEK exactly 384 raw bytes","ACCEPT"),("wrapped DEK padded","REJECT"),("tag not counted in ciphertext length","ACCEPT")])
add("VEC-R", 12, "registry_custody", "test_05_registry_roles_and_mutations/test_06_custody_evidence", [
    ("four roles closed and one ACTIVE each","ACCEPT"),("P-256 admin and source distinct","ACCEPT"),("RSA-3072 wrap point/key size","ACCEPT"),
    ("ISSUER key/custody fields null","ACCEPT"),("owner-readable private key flag","REJECT"),("exportable private key flag","REJECT"),
    ("reuse admin/source key id","REJECT"),("additional ISSUER custody field","REJECT"),("duplicate active BACKUP_SOURCE","REJECT"),
    ("invalid active window","REJECT"),("top admin SPKI differs from entry","REJECT"),("custody issued_at equals valid_until","REJECT")])
add("VEC-A", 10, "artifact_pins_audit", "test_07_artifact_pins_closed_alias/test_08_audit_branches_and_chain", [
    ("two sorted copy pins exact digest","ACCEPT"),("old durable_copies alias","REJECT"),("old audit_entry_ref_token alias","REJECT"),
    ("missing custody audit token","REJECT"),("copies reversed","REJECT"),("two PRIMARY roles","REJECT"),
    ("auth legacy length alias on pins","REJECT"),("audit genesis sequence 1 previous null","ACCEPT"),("audit sequence 2 previous raw pin exact","ACCEPT"),
    ("audit sequence gap 3 after 1","REJECT")])
add("VEC-N", 10, "nonce_state_replay", "test_11_nonce_state_use_replay", [
    ("nonce fingerprint formula","ACCEPT"),("nonce ledger genesis","ACCEPT"),("nonce ledger sequence 2 previous path/SHA","ACCEPT"),
    ("nonce fingerprint tampered","REJECT"),("nonce previous SHA tampered","REJECT"),("same raw/record replay","ACCEPT"),
    ("different record same path conflict","REJECT"),("cross-ledger fingerprint duplicate","REJECT"),("PINNED epoch nonnegative integer","ACCEPT"),
    ("UNINITIALIZED epoch non-null pin","REJECT")])
add("VEC-D", 8, "der_signature", "test_09_der_and_synthetic_domain", [
    ("canonical DER r/s positive","ACCEPT"),("empty signature","REJECT"),("base64url padding","REJECT"),
    ("raw IEEE P1363 or short TLV","REJECT"),("truncated DER","REJECT"),("synthetic exact domain verified","ACCEPT"),
    ("synthetic changed bytes rejected","REJECT"),("synthetic wrong domain rejected","REJECT")])
add("VEC-LI", 6, "lineage_authority", "test_12_lineage_authoritative_max", [
    ("generation 1 previous null","ACCEPT"),("generation 2 previous fact/manifest exact","ACCEPT"),("continuous chain max=2 next=3","ACCEPT"),
    ("previous fact points orphan","REJECT"),("generation gap or duplicate","REJECT"),("empty lineage authoritative next=1","ACCEPT")])
add("VEC-T", 6, "retirement", "test_13_retirement_mapping_retention", [
    ("RETIRE_FACT exact confirmation null copy","ACCEPT"),("DESTROY_COPY exact confirmation/copy","ACCEPT"),("wrong confirmation for action","REJECT"),
    ("before retention","REJECT"),("destroy without prior retire","REJECT"),("destroy copy not in fact pins","REJECT")])
add("VEC-RC", 6, "recovery_nonce", "test_14_recovery_nonce_and_domains", [
    ("signed claim and recovery exact fields","ACCEPT"),("nonce SHA and shared fingerprint formulas","ACCEPT"),("tampered new fact","REJECT"),
    ("tampered fingerprint","REJECT"),("different claim raw replay","REJECT"),("recovery nonce SHA mismatch","REJECT")])
add("VEC-X", 6, "protected_result", "test_15_protected_result_and_names/test_16_self_hash_and_time", [
    ("INVALID_REQUEST 40 NOT_RUN","ACCEPT"),("INVALID_REQUEST with exit 30","REJECT"),("BACKUP_VERIFICATION_FAILED 30 FAIL","ACCEPT"),
    ("forbidden recovery boolean key","REJECT"),("self SHA field","REJECT"),("uppercase hash and non-six-microsecond time","REJECT")])
add("VEC-L", 8, "legacy_migration_and_manifest", "test_17_legacy_6dea_machine_regression/test_18_crosswalk_and_input_binding", [
    ("frozen evidence 32 required fields","ACCEPT"),("frozen phases 13","ACCEPT"),("frozen rollback steps 11","ACCEPT"),
    ("frozen raw roles 24","ACCEPT"),("six authoritative closed roles","ACCEPT"),("old auth name unchanged in frozen bytes","ACCEPT"),
    ("r3 auth name split/rename and old alias absent","ACCEPT"),("45 IDs + 8 gaps + 5 obligations exact input pins","ACCEPT")])
vectors = {"kind": "TEST_ONLY_SYNTHETIC_CONTRACT_CANDIDATE_VECTORS", "candidate_id": "ADBFLOW-R3-AKEY011-CONTRACT-CANDIDATE-v0.4.0",
    "not_run": ["real ECDSA/CNG","TPM/provider custody","RSA-OAEP/AES-GCM","Windows ACL","fsync/durability","reparse/ADS/volume","runtime/A74"],
    "counts": {"total": len(rows), "accept": sum(r["expected"]=="ACCEPT" for r in rows), "reject": sum(r["expected"]=="REJECT" for r in rows)},
    "vectors": rows}
OUT.write_text(json.dumps(vectors, ensure_ascii=False, sort_keys=True, indent=2)+"\n", encoding="utf-8", newline="\n")
print(f"wrote {len(rows)} TEST_ONLY vectors: {vectors['counts']}")
