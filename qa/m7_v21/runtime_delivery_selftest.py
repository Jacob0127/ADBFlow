"""Mutation and synthetic-Git self-tests for Item245 A-only delivery/evidence guards.

All Git candidates here are temporary QA-only fixtures outside the repository;
no candidate runtime, fault, cutpoint, seam or A74 check is implemented or run.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable

from . import a_only_evidence as EV
from . import oracle
from . import owner_final_status as OFS
from . import runtime_candidate_delivery as RD

ROOT = Path(__file__).resolve().parents[2]
PROFILE_PATH = ROOT / "qa/m7_v21/confirmed_freeze_6dea75f2.json"
PROTECTED_PATH = ROOT / "qa/m7_v21/freeze_6dea75f2_protected_blobs.json"
BINDING_PATH = ROOT / "qa/m7_v21/a_only_binding_profile.json"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git(repo: Path, *args: str, binary: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, text=not binary, timeout=120)


def _git_out(repo: Path, *args: str, binary: bool = False):
    completed = _git(repo, *args, binary=binary)
    if completed.returncode != 0:
        raise AssertionError("SYNTHETIC_FIXTURE_GIT_FAILED:" + " ".join(args[:3]))
    return completed.stdout


def _build_fixture(base: Path) -> dict[str, Any]:
    clone = base / "synthetic-clone"
    subprocess.run(
        ["git", "clone", "--shared", "--no-checkout", "--no-single-branch", "--quiet", str(ROOT), str(clone)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=180,
    )
    _git_out(clone, "config", "core.autocrlf", "false")
    _git_out(clone, "checkout", "-q", "-b", "qa-selftest-runtime-candidate", RD.FREEZE_COMMIT)
    added = clone / "src/adbflow/runtime_a_only_selftest_delivery.py"
    added.write_text("# QA-only synthetic delta used to test manifest/preflight validators only.\nSYNTHETIC_DELIVERY_FIXTURE = True\n", encoding="utf-8", newline="\n")
    _git_out(clone, "add", "src/adbflow/runtime_a_only_selftest_delivery.py")
    _git_out(clone, "-c", "user.name=QA Selftest", "-c", "user.email=qa-selftest@example.invalid", "commit", "-q", "-m", "test: synthetic QA-only delivery fixture")
    commit = str(_git_out(clone, "rev-parse", "HEAD")).strip()
    tree = str(_git_out(clone, "rev-parse", "HEAD^{tree}")).strip()
    parents = str(_git_out(clone, "rev-list", "--parents", "-n", "1", "HEAD")).strip().split()[1:]
    entries = RD._ls_tree(clone, commit)
    delivery_id = "runtime-candidate-selftest-" + commit[:12]
    prefix = "adbflow-" + delivery_id + "/"
    artifacts = clone / "artifacts" / delivery_id
    artifacts.mkdir(parents=True, exist_ok=True)
    # Reconstruct exact archives in the synthetic checkout with the required commands.
    raw_path = artifacts / "raw.tar"
    prefixed_path = artifacts / "prefixed.tar"
    zip_path = artifacts / "git.zip"
    for args in (
        ["-c", "core.autocrlf=false", "archive", "--format=tar", "--output", str(raw_path), commit],
        ["-c", "core.autocrlf=false", "archive", "--format=tar", "--prefix=" + prefix, "--output", str(prefixed_path), commit],
        ["-c", "core.autocrlf=false", "archive", "--format=zip", "--prefix=" + prefix, "--output", str(zip_path), commit],
    ):
        _git_out(clone, *args)
    raw_bytes, pref_bytes, zip_bytes = raw_path.read_bytes(), prefixed_path.read_bytes(), zip_path.read_bytes()
    rows = RD._expected_member_rows(clone, commit, entries)
    tsv_lines = ["\t".join(RD.MEMBER_TSV_COLUMNS)]
    for path in sorted(rows):
        tsv_lines.append("\t".join(str(rows[path][col]) for col in RD.MEMBER_TSV_COLUMNS))
    tsv_bytes = ("\n".join(tsv_lines) + "\n").encode("utf-8")
    tsv_path = artifacts / "member-hashes.tsv"
    tsv_path.write_bytes(tsv_bytes)
    abi_doc_path = artifacts / "abi-and-entry-signatures.md"
    abi_doc_path.write_text("# Synthetic QA-only ABI delivery fixture\n\nNo runtime is implemented or executed by this selftest.\n", encoding="utf-8", newline="\n")
    import_doc_path = artifacts / "import-closure-wheel-inventory.json"
    init_bytes = _git_out(clone, "cat-file", "blob", RD.FREEZE_COMMIT + ":src/adbflow/__init__.py", binary=True)
    import_doc_path.write_text(json.dumps({"synthetic_fixture": True, "import_closure_modules": ["adbflow"]}, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    # Full ancestry and delta from Git.
    rev = str(_git_out(clone, "rev-list", "--reverse", "--topo-order", "--parents", RD.FREEZE_COMMIT + ".." + commit))
    nodes = [RD._commit_node(clone, RD.FREEZE_COMMIT, [RD.REJECTED_PARENT])]
    for line in rev.splitlines():
        parts = line.split()
        nodes.append(RD._commit_node(clone, parts[0], parts[1:]))
    freeze_entries = RD._ls_tree(clone, RD.FREEZE_COMMIT)
    ns = str(_git_out(clone, "diff", "--name-status", "-z", "--no-renames", RD.FREEZE_COMMIT, commit)).split("\0")
    while ns and ns[-1] == "":
        ns.pop()
    changed = []
    for i in range(0, len(ns), 2):
        status, path = ns[i], ns[i + 1]
        changed.append({
            "status": status, "path": path, "old_path": None,
            "old_blob_sha1": freeze_entries[path][1] if path in freeze_entries and status != "A" else None,
            "new_blob_sha1": entries[path][1] if path in entries and status != "D" else None,
        })
    changed.sort(key=lambda r: r["path"])
    diff_cmd = ["-c", "core.autocrlf=false", "-c", "color.ui=false", "diff", "--binary", "--no-ext-diff", "--no-textconv", "--no-renames", RD.FREEZE_COMMIT, commit]
    diff_bytes = _git_out(clone, *diff_cmd, binary=True)
    protected = json.loads(PROTECTED_PATH.read_text(encoding="utf-8"))
    def entry(eid, api, kind, module, symbol, signature, refs, inputs, outputs, codes):
        return {
            "entry_id": eid, "entry_api": api, "kind": kind, "module": module, "symbol_or_command": symbol, "signature": signature,
            "contract_refs": refs, "input_schema": inputs, "output_schema": outputs, "exceptions": [], "exit_codes": codes,
            "state_root_binding": "QA declares an explicit disposable RootContext through the named Python constructor; no environment or CLI override is used.",
            "actor_auth_requirements": "State-root owner or exact task-bound authorized QA operator context; derived inside runtime.",
            "lock_epoch_idempotency": "Exclusive canonical device lock held through linearized commit or explicit same-actor recovery.",
        }
    public_entry = entry(
        "INTENT_LIST_PUBLIC", "adbflow.public.intent_list.v1", "PUBLIC_CLI", None, "adbflow intent list",
        "adbflow intent list --root-context <QA_OWNED_HANDLE> --format json",
        ["observation_contract", "modes"],
        {"schema_kind": "ARGV_GRAMMAR", "ref_or_text": "Closed public CLI argv grammar declared in the ABI delivery document."},
        {"schema_kind": "RETURN_ENVELOPE", "ref_or_text": "Closed output envelope with reason_code, status and exit_code."},
        [{"code": 0, "meaning": "success"}, {"code": 30, "meaning": "internal error"}, {"code": 40, "meaning": "invalid request"}],
    )
    protected_entry = entry(
        "VIRGIN_KEY_PROVISIONING_V1", "adbflow.protected.virgin_key_provisioning.v1", "PROTECTED_PYTHON",
        "adbflow.selftest_fixture", "provision_virgin",
        "provision_virgin(request: Mapping[str, object], root_context: object) -> Mapping[str, object]",
        ["virgin_key_provisioning_policy.public_protected_runtime_entry", "protected_key_provisioning_request_schema", "protected_key_provisioning_result_schema"],
        {"schema_kind": "CLOSED_SCHEMA_REF", "ref_or_text": "#/protected_key_provisioning_request_schema"},
        {"schema_kind": "CLOSED_SCHEMA_REF", "ref_or_text": "#/protected_key_provisioning_result_schema"},
        [{"code": 0, "meaning": "provisioned or recovered"}, {"code": 30, "meaning": "internal error"}, {"code": 40, "meaning": "invalid request"}],
    )
    manifest = {
        "manifest_kind": "RUNTIME_CANDIDATE_DELIVERY_MANIFEST", "manifest_schema_version": "1.0",
        "delivery_id": delivery_id, "delivered_at": "2026-12-30T00:00:00Z",
        "delivery_status": "DELIVERED_FOR_QA_PREFLIGHT", "delivered_by_role": "RUNTIME_WORKER",
        "freeze": {
            "contract_id": RD.FREEZE_CONTRACT_ID, "schema_version": RD.FREEZE_SCHEMA_VERSION,
            "commit": RD.FREEZE_COMMIT, "tree": RD.FREEZE_TREE, "branch": RD.FREEZE_BRANCH,
            "status": "APPROVED_FROZEN_AUTHORITATIVE", "final_authority": True, "authoritative_runtime_contract": True,
            "annotated_tag_ref": RD.FREEZE_TAG_REF, "annotated_tag_object": RD.FREEZE_TAG_OBJECT,
            "annotated_tag_kind": "ANNOTATED_NON_GPG_TAG", "cryptographic_signature": False,
            "governance_approval_kind": "ARCHITECT_GOVERNANCE_APPROVAL_NOT_OPENPGP_SIGNATURE",
            "sole_parent": RD.REJECTED_PARENT, "sole_parent_disposition": "REJECTED_FREEZE_CONFIRMATION_RETAINED_AS_AUDIT_ONLY",
            "raw_live_projection_sha256": "76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d",
            "reviewed_normalized_projection_sha256": "d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f",
            "nonstatus_semantic_payload_sha256": "39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0",
            "catalog_counts": {"operations": 14, "reasons": 46, "exit_rows": 230, "v1_mappings": 142},
            "independent_qa_signoff": "PENDING_NOT_SIGNED",
        },
        "candidate": {"commit": commit, "tree": tree, "branch": "qa-selftest-runtime-candidate", "clean_worktree": True, "parent_commits": parents, "sole_parent": len(parents) == 1, "tree_file_count": len(entries)},
        "ancestry": {"freeze_commit": RD.FREEZE_COMMIT, "candidate_commit": commit, "descendant_of_freeze": True, "complete_ancestry_from_freeze": True, "sole_parent_chain": all(len(n["parents"]) == 1 for n in nodes[1:]), "includes_old_cfc_commit": False, "rewrites_corrected_freeze": False, "commits": nodes},
        "delta_from_freeze": {"base_commit": RD.FREEZE_COMMIT, "base_tree": RD.FREEZE_TREE, "candidate_commit": commit, "changed_file_count": len(changed), "changed_files": changed, "diff_command": f"git -c core.autocrlf=false -c color.ui=false diff --binary --no-ext-diff --no-textconv --no-renames {RD.FREEZE_COMMIT} {commit}", "diff_bytes": len(diff_bytes), "diff_sha256": _sha256(diff_bytes), "no_protected_frozen_path_changed": True, "no_qa_ownership_paths_changed": True, "no_unauthorized_or_old_cfc_absorption": True},
        "frozen_blob_bindings": {"freeze_commit": RD.FREEZE_COMMIT, "freeze_tree": RD.FREEZE_TREE, "protected_path_count": protected["protected_path_count"], "protected_set_sha256": protected["protected_set_sha256"], "digest_rule": protected["digest_rule"], "all_equal": True, "bindings": [{"path": row["path"], "mode": row["mode"], "blob_sha1": row["blob_sha1"]} for row in protected["bindings"]]},
        "archives": {
            "raw_tar": {"format": "tar", "path": f"artifacts/{delivery_id}/raw.tar", "bytes": len(raw_bytes), "sha256": _sha256(raw_bytes), "prefix": None, "git_archive_commit": commit, "command": f"git -c core.autocrlf=false archive --format=tar --output=<OUTPUT_DIR>/raw.tar {commit}"},
            "prefixed_tar": {"format": "tar", "path": f"artifacts/{delivery_id}/prefixed.tar", "bytes": len(pref_bytes), "sha256": _sha256(pref_bytes), "prefix": prefix, "git_archive_commit": commit, "command": f"git -c core.autocrlf=false archive --format=tar --prefix={prefix} --output=<OUTPUT_DIR>/prefixed.tar {commit}"},
            "git_zip": {"format": "zip", "path": f"artifacts/{delivery_id}/git.zip", "bytes": len(zip_bytes), "sha256": _sha256(zip_bytes), "prefix": prefix, "git_archive_commit": commit, "command": f"git -c core.autocrlf=false archive --format=zip --prefix={prefix} --output=<OUTPUT_DIR>/git.zip {commit}"},
        },
        "member_hashes": {"path": f"artifacts/{delivery_id}/member-hashes.tsv", "bytes": len(tsv_bytes), "sha256": _sha256(tsv_bytes), "format": "TSV", "columns": RD.MEMBER_TSV_COLUMNS, "row_count": len(rows), "rows_unique_paths": True},
        "runtime_abi": {
            "python_version": "3.14.0", "dependencies": [], "install_or_pythonpath": "PYTHONPATH=<candidate-root>/src with Python 3.14; QA only.",
            "package_layout": ["src/adbflow (synthetic fixture layout)"],
            "public_entries": [public_entry], "protected_entries": [protected_entry],
            "construction": {"synthetic_state_root": "QA creates a disposable root and passes it through the declared RootContext constructor.", "actor_session_binding": "QA supplies a fresh task-bound actor/session fixture; runtime derives bindings.", "ledger_and_epoch": "QA creates a clean disposable ledger; epoch begins uninitialized and follows runtime transition rules.", "bootstrap_and_registry": "QA configures the declared synthetic registry inputs; no real device is used.", "confirmation_and_trust_time": "QA uses explicit confirmations and fixed RFC3339 instants inside the synthetic fixture.", "cleanup_workspace_and_temp_root": "QA removes the disposable root after observing files and residuals."},
            "call_order": {"lock_epoch_and_authorization": "Acquire real canonical lock, validate epoch/auth, perform linearized transition, release only after commit.", "intent_create_arm_write_dispatch": "Create/arm durable intent, observe persisted pointer/pending closure, then mutate/write only with provenance.", "legacy_migration": "Use explicit authorized migration entry with supplied raw/pin and confirmation.", "cleanup": "Dispose under exact confirmation and persist locator/history/tombstone with active clear last.", "explicit_recovery_resume_rollback": "Call declared recovery entry with same actor and exact journal pin; observe idempotent bytes.", "public_list_and_receipt_observation": "Read public list/receipt after each durable transition and scan outputs for forbidden material."},
            "observation_surfaces": ["sanitized JSON stdout/stderr and exit code", "protected files length/SHA256 and ACL/owner observation", "OS handles, lock contention and process lifecycle"],
            "import_closure": [{"module": "adbflow", "source_path": "src/adbflow/__init__.py", "sha256": _sha256(init_bytes), "role": "PRODUCTION_PUBLIC"}],
            "wheel_or_package_inventory": [],
            "abi_review_materials": [{"path": f"artifacts/{delivery_id}/abi-and-entry-signatures.md", "role": "SYNTHETIC_ABI_DOCUMENT", "bytes": abi_doc_path.stat().st_size, "sha256": _sha256(abi_doc_path.read_bytes())}],
            "known_limitations": ["Synthetic QA-only fixture for validator self-test; no runtime implementation is delivered or executed."],
        },
        "os_boundary": {
            "qa_os_policy": "REAL_NONPRIVILEGED_CURRENT_USER_MEDIUM_TOKEN_WINDOWS_ONLY_ON_QA_OWNED_TEMPORARY_ROOT",
            "windows_acl_owner_sddl": "Reserved for real OS observation when an actual candidate arrives.", "ads_named_streams": "Reserved for real OS observation.", "junction_and_reparse_points": "Reserved for real OS observation.", "hardlink_identity": "Reserved for real OS observation.", "ordinary_filesystem_handles_temp_rename_fsync": "Reserved for real OS observation with ordinary files and handles.", "locks_epoch_and_cross_process": "Reserved for real OS lock and cross-process observation.", "real_process_observation_and_external_termination": "Reserved for QA-owned real subprocess observation and external termination only where an A case requires it.", "non_verifiable_c_boundaries": ["C5 resources are not claimed or verified by this A-only selftest fixture."], "b14_not_run_no_fault_or_cutpoint": True, "c5_not_claimed": True,
        },
        "injection_boundary": {
            "production_fault_adapter_cutpoint_schedule_caller_entry": False, "production_env_cli_config_injection": False, "production_test_hook_or_seam": False, "b_group_runtime_entry_exposed": False, "c_group_runtime_entry_exposed": False, "b_c_runtime_entry": "NONE", "f_dur_012_is_invalid_artifact_rejection_only": True, "process_kill_is_qa_external_action_only": True, "review_scope": "Synthetic QA-only fixture; not an actual production review.", "static_review_evidence": [f"artifacts/{delivery_id}/abi-and-entry-signatures.md"],
        },
        "delivery_files": [
            {"path": f"artifacts/{delivery_id}/raw.tar", "role": "RAW_TAR", "bytes": len(raw_bytes), "sha256": _sha256(raw_bytes)},
            {"path": f"artifacts/{delivery_id}/prefixed.tar", "role": "PREFIXED_TAR", "bytes": len(pref_bytes), "sha256": _sha256(pref_bytes)},
            {"path": f"artifacts/{delivery_id}/git.zip", "role": "GIT_ZIP", "bytes": len(zip_bytes), "sha256": _sha256(zip_bytes)},
            {"path": f"artifacts/{delivery_id}/member-hashes.tsv", "role": "MEMBER_HASHES_TSV", "bytes": len(tsv_bytes), "sha256": _sha256(tsv_bytes)},
            {"path": f"artifacts/{delivery_id}/abi-and-entry-signatures.md", "role": "ABI_DOCUMENT_OR_SIGNATURES", "bytes": abi_doc_path.stat().st_size, "sha256": _sha256(abi_doc_path.read_bytes())},
            {"path": f"artifacts/{delivery_id}/import-closure-wheel-inventory.json", "role": "IMPORT_CLOSURE_WHEEL_INVENTORY", "bytes": import_doc_path.stat().st_size, "sha256": _sha256(import_doc_path.read_bytes())},
        ],
        "candidate_self_report": {"self_report_scope": ["CANDIDATE_IDENTITY", "RUNTIME_ABI", "KNOWN_LIMITATIONS", "DELIVERY_MANIFEST"], "qa_pass_claimed": False, "environment_ready_claimed": False, "product_release_h0_certification_api37_device_claimed": False, "independent_qa_signoff_claimed": False, "all_93_or_full_runtime_claimed": False, "known_limitations": ["Synthetic QA-only fixture; no runtime candidate or A74 evidence exists here."]},
        "qa_preflight_request": {"qa_preflight_required": True, "qa_independent_reconstruction_required": True, "qa_only_adapter_binding_required": True, "no_runtime_execution_performed_by_candidate": True, "candidate_must_not_self_approve": True, "future_execution_scope": "A74_ONLY_AFTER_QA_PREFLIGHT_AND_EXACT_BINDING", "required_qa_sequence": ["IDENTITY_ANCESTRY", "FROZEN_BLOBS_AND_DIFF", "ARCHIVE_AND_MEMBERS", "ABI_SIGNATURE_AND_BOUNDARY_REVIEW", "QA_ONLY_ADAPTER_BINDING", "A74_EXECUTION"]},
    }
    manifest_path = artifacts / "delivery-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return {
        "clone": clone, "delivery_id": delivery_id, "commit": commit, "tree": tree, "manifest": manifest,
        "manifest_path": manifest_path, "artifacts": artifacts, "adapter_spec": "qa.m7_v21.adapters.a_only_selftest:create",
        "delivery_root": clone,
    }


def _sample_report(fx: dict[str, Any], ready: dict[str, Any], preflight_sha: str) -> dict[str, Any]:
    manifest = fx["manifest"]
    commit, tree = fx["commit"], fx["tree"]
    pref = manifest["archives"]["prefixed_tar"]
    delivery = {
        "manifest_path": f"artifacts/{fx['delivery_id']}/delivery-manifest.json",
        "manifest_bytes": fx["manifest_path"].stat().st_size,
        "manifest_sha256": _sha256(fx["manifest_path"].read_bytes()),
        "preflight_record_path": f"artifacts/{fx['delivery_id']}/qa-preflight-selftest.json",
        "preflight_record_sha256": preflight_sha, "preflight_id": ready["preflight_id"],
        "preflight_status": "READY_FOR_A_ONLY", "adapter_binding_status": "BOUND",
        "adapter_spec": fx["adapter_spec"], "candidate_branch": manifest["candidate"]["branch"],
        "candidate_commit": commit, "candidate_tree": tree,
        "archive_sha256": pref["sha256"], "archive_bytes": pref["bytes"],
    }
    authority = {
        "contract_id": RD.FREEZE_CONTRACT_ID, "schema_version": RD.FREEZE_SCHEMA_VERSION,
        "commit": RD.FREEZE_COMMIT, "tree": RD.FREEZE_TREE,
        "status": "APPROVED_FROZEN_AUTHORITATIVE", "final_authority": True, "authoritative_runtime_contract": True,
        "annotated_tag_ref": RD.FREEZE_TAG_REF, "annotated_tag_object": RD.FREEZE_TAG_OBJECT,
        "annotated_tag_kind": "ANNOTATED_NON_GPG_TAG", "cryptographic_signature": False,
        "sole_parent": RD.REJECTED_PARENT, "sole_parent_disposition": "REJECTED_FREEZE_CONFIRMATION_RETAINED_AS_AUDIT_ONLY",
        "raw_live_projection_sha256": "76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d",
        "reviewed_normalized_projection_sha256": "d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f",
        "nonstatus_semantic_payload_sha256": "39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0",
        "independent_qa_signoff": "PENDING_NOT_SIGNED",
    }
    item = {
        "test_id": "A-KEY-001", "run_id": "qa-selftest-synthetic-run",
        "candidate_sha": commit, "candidate_tree": tree, "harness_sha": "c" * 64,
        "command": ["py", "-3.14", "-B", "-m", "qa.m7_v21.harness"], "seed": "qa-selftest-synthetic-seed",
        "rc": 0, "status": "PASS", "scope": "REAL_UNPRIVILEGED_WINDOWS",
        "expected": "Synthetic validator fixture expected safe result; no runtime was run.",
        "actual": {"detail": "synthetic in-memory validation fixture", "runtime_process_invoked": True},
        "evidence": {"detail": "synthetic in-memory validation fixture", "runtime_process_invoked": True},
        "duration_ms": 1, "domain": "A", "priority": "P0", "fixture_id": "QA_ITEM245_SELFTEST_FIXTURE",
        "temp_root_label": "QA_OWNED_TEMP_SELFTEST_ONLY", "resource_profile": None,
        "evidence_label": "REAL_UNPRIVILEGED_WINDOWS", "owner_final_class": "A",
        "authoritative_freeze_commit": RD.FREEZE_COMMIT, "authoritative_freeze_tree": RD.FREEZE_TREE,
        "runtime_candidate_commit": commit, "runtime_candidate_tree": tree,
        "delivery_manifest_sha256": delivery["manifest_sha256"], "preflight_record_sha256": preflight_sha,
    }
    return {
        "schema_version": "1.0", "kind": "m7_v21_harness_report", "scope": "REAL_UNPRIVILEGED_WINDOWS",
        "started_at": "2026-12-30T00:00:00Z", "finished_at": "2026-12-30T00:00:01Z",
        "harness_sha": "c" * 64, "harness_baseline_commit": "1" * 40,
        "command": ["py", "-3.14", "-B", "-m", "qa.m7_v21.harness"], "seed": "qa-selftest-synthetic-seed",
        "authority": authority, "runtime_candidate_delivery": delivery,
        "candidate": {
            "sha": commit, "tree": tree, "parent_commit": RD.FREEZE_COMMIT,
            "archive_sha256": pref["sha256"], "archive_bytes": pref["bytes"],
            "adapter": {"adapter": fx["adapter_spec"], "candidate_sha": commit, "candidate_tree": tree, "bound_public_entries": ["adbflow.protected.virgin_key_provisioning.v1"], "supported_seams": ["FILESYSTEM_OBSERVE"]},
        },
        "scope_boundary": "Synthetic HARNESS self-test fixture only; no runtime candidate exists and no A74 result is claimed.",
        "product_runtime_pass": False, "full_runtime_gate_satisfied": False, "no_93_pass_claim": True,
        "counts": {"PASS": 1, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0}, "exit_code": 0, "results": [item],
    }


def run_selftest() -> dict[str, Any]:
    results: list[dict[str, object]] = []
    evidence_schema = json.loads((ROOT / "qa/m7_v21/evidence.schema.json").read_text(encoding="utf-8"))
    profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    protected = json.loads(PROTECTED_PATH.read_text(encoding="utf-8"))
    binding = json.loads(BINDING_PATH.read_text(encoding="utf-8"))

    def check(test_id: str, fn: Callable[[], None]) -> None:
        try:
            fn()
        except Exception as exc:  # noqa: BLE001 - selftest reports fixed safe error summary
            results.append({"test_id": test_id, "status": "FAIL", "detail": (type(exc).__name__ + ":" + str(exc))[:240]})
        else:
            results.append({"test_id": test_id, "status": "PASS", "detail": "EXPECTED_GUARD_OR_FIXTURE_OBSERVED"})

    def t_profile() -> None:
        f = profile["authoritative_freeze"]
        assert f["commit"] == RD.FREEZE_COMMIT and f["tree"] == RD.FREEZE_TREE
        assert f["annotated_tag_object"] == RD.FREEZE_TAG_OBJECT and f["annotated_tag_ref"] == RD.FREEZE_TAG_REF
        assert f["cryptographic_signature"] is False and f["independent_qa_signoff"] == "PENDING_NOT_SIGNED"
        assert profile["projection"]["raw_live"]["sha256"] == "76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d"
        assert profile["projection"]["reviewed_normalized_comparison_only"]["sha256"] == "d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f"
        assert profile["projection"]["nonstatus_semantic_payload"]["sha256"] == "39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0"
        assert profile["projection"]["catalog_counts"] == {"operations": 14, "reasons": 46, "exit_rows": 230, "v1_mappings": 142}
        assert profile["owner_scope"]["A"] == 74 and profile["owner_scope"]["B"] == 14 and profile["owner_scope"]["C"] == 5
        assert profile["owner_scope"]["untested_non_a"] == 19 and profile["owner_scope"]["current_executed"] == 0
        assert profile["future_runtime_binding"]["current_a74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}
        assert profile["gates"]["runtime_candidate_delivery"]["received"] is False

    def t_protected() -> None:
        assert protected["protected_path_count"] == RD.PROTECTED_PATH_COUNT == len(protected["bindings"])
        digest_input = "".join(f"{row['path']}\t{row['mode']}\t{row['blob_sha1']}\n" for row in protected["bindings"]).encode("utf-8")
        assert _sha256(digest_input) == protected["protected_set_sha256"] == RD.PROTECTED_SET_SHA256
        git_files = {}
        for record in str(_git_out(ROOT, "ls-tree", "-r", "-z", RD.FREEZE_COMMIT)).split("\0"):
            if record:
                meta, path = record.split("\t", 1)
                mode, _typ, blob = meta.split(" ")
                git_files[path] = (mode, blob)
        for row in protected["bindings"]:
            assert git_files.get(row["path"]) == (row["mode"], row["blob_sha1"])

    def t_binding_profile() -> None:
        assert binding["kind"] == "QA_M7_V21_ITEM245_A_ONLY_BINDING_PROFILE"
        assert len(binding["a74_coverage"]) == 74 and len(binding["operation_families"]) == 23
        assert set(binding["a74_coverage"]) == EV.A74_IDS
        assert binding["current_item245"]["A74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}
        assert all(row["new_qa_only_adapter_required_after_candidate_delivery"] is True for row in binding["a74_coverage"].values())
        assert "never authorizes" in binding["operation_families"]["FAULT_INJECT"]["candidate_entry_binding"]

    def t_template_rejected() -> None:
        template = json.loads((ROOT / "qa/m7_v21/runtime_candidate_delivery.template.json").read_text(encoding="utf-8"))
        errors = RD.validate_manifest(template)
        assert errors and any(err.startswith("SCHEMA:") for err in errors), errors[:4]

    check("QA-ITEM245-ST-001-CONFIRMED-FREEZE-PROFILE", t_profile)
    check("QA-ITEM245-ST-002-PROTECTED-FREEZE-BLOB-PROFILE", t_protected)
    check("QA-ITEM245-ST-003-A74-BINDING-PROFILE", t_binding_profile)
    check("QA-ITEM245-ST-004-TEMPLATE-IS-NOT-A-DELIVERY", t_template_rejected)

    with tempfile.TemporaryDirectory(prefix="m7qa-item245-selftest-") as temp_name:
        fx = _build_fixture(Path(temp_name))
        manifest = fx["manifest"]

        check("QA-ITEM245-ST-005-SYNTHETIC-MANIFEST-POSITIVE", lambda: (_ for _ in ()).throw(AssertionError("BAD")) if RD.validate_manifest(manifest) else None)

        def expect_manifest_reject(suffix: str, mutate: Callable[[dict], None], expected: str) -> None:
            def inner() -> None:
                candidate = copy.deepcopy(manifest)
                mutate(candidate)
                errors = RD.validate_manifest(candidate)
                assert any(expected in item for item in errors), errors[:8]
            check("QA-ITEM245-ST-" + suffix, inner)

        expect_manifest_reject("006-OLD-9B702-FREEZE", lambda m: m["freeze"].update({"commit": RD.REJECTED_PARENT}), "SCHEMA:")
        expect_manifest_reject("007-OLD-CFC-CANDIDATE", lambda m: m["candidate"].update({"commit": RD.OLD_CFC_COMMIT}), "CANDIDATE_USES_REJECTED_OR_OLD_CFC_IDENTITY")
        expect_manifest_reject("008-FROZEN-BINDINGS-DROP", lambda m: m["frozen_blob_bindings"]["bindings"].pop(), "SCHEMA:")
        expect_manifest_reject("009-DELTA-TOUCHES-FROZEN-PATH", lambda m: (m["delta_from_freeze"]["changed_files"].append({"status": "M", "path": "src/adbflow/contract_v2.json", "old_path": None, "old_blob_sha1": "a" * 40, "new_blob_sha1": "b" * 40}), m["delta_from_freeze"].update({"changed_file_count": m["delta_from_freeze"]["changed_file_count"] + 1})), "DELTA_MODIFIES_PROTECTED_FROZEN_OR_QA_PATH")
        expect_manifest_reject("010-WRONG-ARCHIVE-COMMAND", lambda m: m["archives"]["git_zip"].update({"command": "zip -r out.zip ."}), "ARCHIVE_COMMAND_NOT_EXACT")
        expect_manifest_reject("011-MISSING-VIRGIN-ENTRY", lambda m: m["runtime_abi"].update({"protected_entries": [copy.deepcopy(m["runtime_abi"]["public_entries"][0])]}), "ABI_MUST_BIND_EXACT_CONTRACT_VIRGIN_KEY_PROVISIONING_ENTRY")
        expect_manifest_reject("012-INJECTION-BOUNDARY-TRUE", lambda m: m["injection_boundary"].update({"production_env_cli_config_injection": True}), "SCHEMA:")
        expect_manifest_reject("013-CANDIDATE-SELF-QA-PASS", lambda m: m["candidate_self_report"].update({"qa_pass_claimed": True}), "SCHEMA:")
        expect_manifest_reject("014-B-GROUP-ENTRY-EXPOSED", lambda m: m["injection_boundary"].update({"b_group_runtime_entry_exposed": True}), "SCHEMA:")
        def add_fault_entry(m: dict) -> None:
            row = copy.deepcopy(m["runtime_abi"]["public_entries"][0])
            row.update({"entry_id": "FAULT_INJECT_PUBLIC", "entry_api": "adbflow.public.fault_inject.v1", "symbol_or_command": "fault_inject", "signature": "fault_inject(inject_fault: bool, root_context: object)"})
            m["runtime_abi"]["public_entries"].append(row)
        expect_manifest_reject("015-FAULT-CUTPOINT-ENTRY-REJECTED", add_fault_entry, "ABI_")
        expect_manifest_reject("016-MEMBER-ROW-COUNT-MISMATCH", lambda m: m["member_hashes"].update({"row_count": m["member_hashes"]["row_count"] + 1}), "MEMBER_HASHES_ROW_COUNT")

        pending_holder: dict[str, Any] = {}
        def t_preflight_pending() -> None:
            record = RD.preflight_manifest(fx["manifest_path"], fx["clone"], delivery_root=fx["delivery_root"])
            assert record["status"] == "PREFLIGHT_AUTOMATED_PASS_STATIC_ABI_AND_ADAPTER_PENDING", record["status"]
            assert RD.validate_preflight_record(record) == []
            assert record["current_a74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}
            assert record["runtime_execution_performed"] is False
            pending_holder["record"] = record
        check("QA-ITEM245-ST-017-PREFLIGHT-AUTOMATED-PENDING-REVIEW", t_preflight_pending)

        ready_holder: dict[str, Any] = {}
        def t_preflight_ready() -> None:
            reviewer = {"abi_static_review_completed": True, "reviewer_role": "QA_SELFTEST_REVIEW_ONLY", "no_b_c_entry_verified": True, "no_fault_adapter_cutpoint_schedule_injection_verified": True, "production_import_closure_and_wheel_inventory_reviewed": True, "a74_entry_operation_observation_mapping_complete": True, "notes": "SYNTHETIC_SELFTEST_REVIEW_ONLY_NOT_REAL_QA_SIGNOFF"}
            record = RD.preflight_manifest(fx["manifest_path"], fx["clone"], delivery_root=fx["delivery_root"], reviewer=reviewer, adapter_spec=fx["adapter_spec"])
            assert record["status"] == "READY_FOR_A_ONLY", record["status"]
            assert RD.validate_preflight_record(record) == []
            assert all(c["status"] == "PASS" for c in record["checks"])
            path = fx["artifacts"] / "qa-preflight-selftest.json"
            data = (json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
            path.write_bytes(data)
            ready_holder["record"] = record
            ready_holder["sha"] = _sha256(data)
        check("QA-ITEM245-ST-018-PREFLIGHT-READY-SYNTHETIC-BINDING", t_preflight_ready)

        def t_preflight_tamper() -> None:
            raw_path = fx["artifacts"] / "raw.tar"
            original = raw_path.read_bytes()
            try:
                raw_path.write_bytes(original + b"X")
                try:
                    RD.preflight_manifest(fx["manifest_path"], fx["clone"], delivery_root=fx["delivery_root"])
                except RD.DeliveryRejected as exc:
                    assert "RECONSTRUCTED_ARCHIVE_DISAGREES_WITH_MANIFEST" in str(exc) or "DELIVERED_ARCHIVE_DISAGREES_WITH_RECONSTRUCTED_BYTES" in str(exc), str(exc)
                else:
                    raise AssertionError("TAMPERED_ARCHIVE_WAS_ACCEPTED")
            finally:
                raw_path.write_bytes(original)
        check("QA-ITEM245-ST-019-PREFLIGHT-REJECTS-TAMPERED-ARCHIVE", t_preflight_tamper)

        ready = ready_holder["record"]
        preflight_sha = ready_holder["sha"]

        def t_evidence_positive() -> None:
            report = _sample_report(fx, ready, preflight_sha)
            schema_errors = oracle.schema_errors(report, evidence_schema, evidence_schema)
            semantic = EV.validate_report(report, preflight_record=ready)
            owner = OFS.validate_evidence_report(report)
            assert schema_errors == [] and semantic == [] and owner == [], (schema_errors[:4], semantic[:4], owner[:4])
        check("QA-ITEM245-ST-020-REAL-A-EVIDENCE-POSITIVE-BOUND", t_evidence_positive)

        def expect_report_reject(suffix: str, mutate: Callable[[dict], None], expected: str) -> None:
            def inner() -> None:
                report = _sample_report(fx, ready, preflight_sha)
                mutate(report)
                schema_errors = oracle.schema_errors(report, evidence_schema, evidence_schema)
                semantic = EV.validate_report(report, preflight_record=ready)
                owner = OFS.validate_evidence_report(report)
                assert any(expected in item for item in schema_errors + semantic + owner), (schema_errors[:5], semantic[:5], owner[:5])
            check("QA-ITEM245-ST-" + suffix, inner)

        expect_report_reject("021-MISSING-AUTHORITY", lambda r: r.pop("authority"), "SCHEMA:")
        expect_report_reject("022-OLD-9B702-AUTHORITY", lambda r: r["authority"].update({"commit": RD.REJECTED_PARENT, "tree": RD.REJECTED_OLD_TREE}), "SCHEMA:")
        expect_report_reject("023-OLD-CFC-CANDIDATE", lambda r: r["candidate"].update({"sha": RD.OLD_CFC_COMMIT, "tree": RD.OLD_CFC_TREE}), "OLD_CFC")
        expect_report_reject("024-MISSING-DELIVERY-BINDING", lambda r: r.pop("runtime_candidate_delivery"), "SCHEMA:")
        expect_report_reject("025-PREFLIGHT-NOT-READY", lambda r: r["runtime_candidate_delivery"].update({"preflight_status": "PREFLIGHT_AUTOMATED_PASS_STATIC_ABI_AND_ADAPTER_PENDING"}), "SCHEMA:")
        expect_report_reject("026-MISSING-PREFLIGHT-HASH", lambda r: r["runtime_candidate_delivery"].pop("preflight_record_sha256"), "SCHEMA:")
        expect_report_reject("027-INFLATED-COUNTS", lambda r: r["counts"].update({"PASS": 2}), "COUNTS_DO_NOT_EQUAL_STATUS_TALLY")
        expect_report_reject("028-PASS-WITHOUT-PROCESS", lambda r: (r["results"][0]["actual"].update({"runtime_process_invoked": False}), r["results"][0]["evidence"].update({"runtime_process_invoked": False})), "PASS_WITHOUT_RUNTIME_PROCESS_INVOCATION")
        expect_report_reject("029-NOT-RUN-MARKED-PASS", lambda r: r["results"][0]["actual"].update({"not_run": True}), "NOT_RUN_OR_UNEXECUTED")
        expect_report_reject("030-B14-RESULT-FORBIDDEN", lambda r: r["results"][0].update({"test_id": "A-KEY-009", "domain": "A"}), "B14_RESULT_FORBIDDEN")
        expect_report_reject("031-C5-RESULT-FORBIDDEN", lambda r: r["results"][0].update({"test_id": "D-FS-004", "domain": "D"}), "C5_RESULT_FORBIDDEN")
        expect_report_reject("032-PRODUCT-RUNTIME-PASS", lambda r: r.update({"product_runtime_pass": True}), "SCHEMA:")
        expect_report_reject("033-FULL-GATE-TRUE", lambda r: r.update({"full_runtime_gate_satisfied": True}), "SCHEMA:")
        expect_report_reject("034-NO93-FALSE", lambda r: r.update({"no_93_pass_claim": False}), "SCHEMA:")
        expect_report_reject("035-PREMATURE-A-ONLY-PASS", lambda r: r.update({"a_only_scope_pass": True}), "A_ONLY_FULL_SCOPE_PASS_CLAIM_REQUIRES_EXACT_74")
        expect_report_reject("036-FULL-RUNTIME-PASS-FLAG", lambda r: r.update({"full_runtime_pass": True}), "SCHEMA:")
        expect_report_reject("037-DUPLICATE-RESULT", lambda r: r["results"].append(copy.deepcopy(r["results"][0])), "DUPLICATE_TEST_RESULT")
        expect_report_reject("038-OLD-CFC-HASH-IN-EVIDENCE", lambda r: r["results"][0]["actual"].update({"detail": RD.OLD_CFC_ARCHIVE_SHA256}), "OLD_CFC")
        expect_report_reject("039-OLD-9B702-IN-EVIDENCE", lambda r: r["results"][0]["actual"].update({"detail": RD.REJECTED_PARENT}), "OLD_9B702")
        expect_report_reject("040-PRODUCT-PASS-CLAIM-TEXT", lambda r: r["results"][0]["actual"].update({"detail": "Synthetic PRODUCT PASS claim"}), "FORBIDDEN_FULL_93_PRODUCT_OR_ENVIRONMENT_CLAIM_TEXT")
        expect_report_reject("041-NOT-RUN-COUNTED-AS-PASS", lambda r: (r["results"][0].update({"status": "NOT_RUN", "rc": None, "actual": {"runtime_process_invoked": False}, "evidence": {"runtime_process_invoked": False}})), "COUNTS_DO_NOT_EQUAL_STATUS_TALLY")

        def t_preflight_record_mutation() -> None:
            bad = copy.deepcopy(ready)
            bad["checks"][0]["status"] = "FAIL"
            errors = RD.validate_preflight_record(bad)
            assert any("PREFLIGHT_CONTAINS_FAIL" in e or "READY_PREFLIGHT_REQUIRES_ALL_CHECKS_PASS" in e for e in errors), errors[:5]
        check("QA-ITEM245-ST-042-PREFLIGHT-READY-RECORD-FAIL-REJECTED", t_preflight_record_mutation)

    passed = sum(item["status"] == "PASS" for item in results)
    return {
        "kind": "QA_M7_V21_RUNTIME_DELIVERY_SELFTEST", "schema_version": "1.0",
        "scope": "HARNESS_SELF_TEST", "recorded_date": "2026-12-30",
        "product_runtime_pass": False, "runtime_tests_executed": 0,
        "all_93_pass_claimed": False, "full_runtime_gate_satisfied": False,
        "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results)},
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QA-only Item245 delivery/evidence guard selftest")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    report = run_selftest()
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding="utf-8", newline="\n")
    print(json.dumps({"kind": report["kind"], "counts": report["counts"], "exit_code": 0 if report["counts"]["FAIL"] == 0 else 1}, ensure_ascii=False, sort_keys=True))
    return 0 if report["counts"]["FAIL"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
