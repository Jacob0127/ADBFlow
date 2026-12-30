"""Item249/250 three-stage, actor-enrollment, external-kill and extension selftests.

All Git candidates are disposable synthetic fixtures under OS temp. No runtime
candidate, adapter, fault, cutpoint, seam, A74 or B/C check is implemented/run.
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
from . import item249_gate as G
from . import item253_actor_addendum as A253
from . import oracle
from . import owner_final_status as OFS
from . import runtime_candidate_delivery as RD

ROOT = Path(__file__).resolve().parents[2]
PROFILE_PATH = ROOT / "qa/m7_v21/confirmed_freeze_6dea75f2.json"
PROTECTED_PATH = ROOT / "qa/m7_v21/freeze_6dea75f2_protected_blobs.json"
BINDING_PATH = ROOT / "qa/m7_v21/a_only_binding_profile.json"
EXTENSIONS_PATH = ROOT / "qa/m7_v21/item249_new_contract_extensions.json"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git(repo: Path, *args: str, binary: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, text=not binary, timeout=120)


def _git_out(repo: Path, *args: str, binary: bool = False):
    completed = _git(repo, *args, binary=binary)
    if completed.returncode != 0:
        raise AssertionError("SYNTHETIC_FIXTURE_GIT_FAILED:" + " ".join(args[:3]))
    return completed.stdout


def _manifest_for_commit(clone: Path, commit: str, delivery_id: str, stage: str, stage2_ref: dict[str, Any] | None) -> dict[str, Any]:
    tree = str(_git_out(clone, "rev-parse", commit + "^{tree}")).strip()
    branch = str(_git_out(clone, "rev-parse", "--abbrev-ref", "HEAD")).strip()
    parents = str(_git_out(clone, "rev-list", "--parents", "-n", "1", commit)).strip().split()[1:]
    entries = RD._ls_tree(clone, commit)
    prefix = "adbflow-" + delivery_id + "/"
    artifacts = clone / "artifacts" / delivery_id
    artifacts.mkdir(parents=True, exist_ok=True)
    raw_path, prefixed_path, zip_path = artifacts / "raw.tar", artifacts / "prefixed.tar", artifacts / "git.zip"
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
    abi_doc_path.write_text("# Synthetic QA-only ABI fixture\n\nNo runtime is implemented or executed.\n", encoding="utf-8", newline="\n")
    import_doc_path = artifacts / "import-closure-wheel-inventory.json"
    import_doc_path.write_text(json.dumps({"synthetic_fixture": True, "production_import_closure_modules": ["adbflow"]}, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    init_bytes = _git_out(clone, "cat-file", "blob", RD.FREEZE_COMMIT + ":src/adbflow/__init__.py", binary=True)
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
            "state_root_binding": "QA declares a disposable RootContext through the named Python constructor; no environment or CLI override.",
            "actor_auth_requirements": "State-root owner or exact task-bound authorized QA operator context derived inside runtime.",
            "lock_epoch_idempotency": "Exclusive canonical device lock through linearized commit or explicit same-actor recovery.",
        }
    public_entry = entry(
        "INTENT_LIST_PUBLIC", "adbflow.public.intent_list.v1", "PUBLIC_CLI", None, "adbflow intent list",
        "adbflow intent list --root-context <QA_OWNED_HANDLE> --format json", ["observation_contract", "modes"],
        {"schema_kind": "ARGV_GRAMMAR", "ref_or_text": "Closed public CLI argv grammar declared in ABI material."},
        {"schema_kind": "RETURN_ENVELOPE", "ref_or_text": "Closed output envelope with reason_code, status and exit_code."},
        [{"code": 0, "meaning": "success"}, {"code": 30, "meaning": "internal error"}, {"code": 40, "meaning": "invalid request"}],
    )
    protected_entry = entry(
        "VIRGIN_KEY_PROVISIONING_V1", "adbflow.protected.virgin_key_provisioning.v1", "PROTECTED_PYTHON",
        "adbflow.selftest_fixture", "provision_virgin", "provision_virgin(request: Mapping[str, object], root_context: object) -> Mapping[str, object]",
        ["virgin_key_provisioning_policy.public_protected_runtime_entry", "protected_key_provisioning_request_schema", "protected_key_provisioning_result_schema"],
        {"schema_kind": "CLOSED_SCHEMA_REF", "ref_or_text": "#/protected_key_provisioning_request_schema"},
        {"schema_kind": "CLOSED_SCHEMA_REF", "ref_or_text": "#/protected_key_provisioning_result_schema"},
        [{"code": 0, "meaning": "provisioned or recovered"}, {"code": 30, "meaning": "internal error"}, {"code": 40, "meaning": "invalid request"}],
    )
    manifest = {
        "manifest_kind": "RUNTIME_CANDIDATE_DELIVERY_MANIFEST", "manifest_schema_version": "1.0",
        "delivery_id": delivery_id, "delivered_at": "2026-12-30T00:00:00Z", "delivery_stage": stage,
        "delivery_status": "DELIVERED_FOR_QA_PRELIMINARY_PREFLIGHT" if stage == G.STAGE1_MANIFEST else "DELIVERED_FOR_QA_FINAL_PREFLIGHT",
        "delivered_by_role": "RUNTIME_WORKER",
        "abi_stability": {"abi_version": "selftest-abi-1", "stable_abi_for_qa_adapter_stage3": True, "candidate_supplies_qa_adapter_source_or_hash": False, "qa_adapter_authoring_stage": "STAGE3_QA_ONLY_AFTER_FINAL_BUILD", "breaking_abi_change_requires_new_stage1_manifest": True},
        "freeze": dict({k: v for k, v in json.loads(PROFILE_PATH.read_text(encoding="utf-8"))["authoritative_freeze"].items() if k not in {"annotated_tag_gpg_verified", "commit_gpg_status", "unsigned"}}, raw_live_projection_sha256="76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d", reviewed_normalized_projection_sha256="d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f", nonstatus_semantic_payload_sha256="39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0", catalog_counts={"operations": 14, "reasons": 46, "exit_rows": 230, "v1_mappings": 142}),
        "candidate": {"commit": commit, "tree": tree, "branch": branch, "clean_worktree": True, "parent_commits": parents, "sole_parent": len(parents) == 1, "tree_file_count": len(entries)},
        "ancestry": {"freeze_commit": RD.FREEZE_COMMIT, "candidate_commit": commit, "descendant_of_freeze": True, "complete_ancestry_from_freeze": True, "sole_parent_chain": all(len(n["parents"]) == 1 for n in nodes[1:]), "includes_old_cfc_commit": False, "rewrites_corrected_freeze": False, "commits": nodes},
        "delta_from_freeze": {"base_commit": RD.FREEZE_COMMIT, "base_tree": RD.FREEZE_TREE, "candidate_commit": commit, "changed_file_count": len(changed), "changed_files": changed, "diff_command": f"git -c core.autocrlf=false -c color.ui=false diff --binary --no-ext-diff --no-textconv --no-renames {RD.FREEZE_COMMIT} {commit}", "diff_bytes": len(diff_bytes), "diff_sha256": _sha256(diff_bytes), "no_protected_frozen_path_changed": True, "no_qa_ownership_paths_changed": True, "no_unauthorized_or_old_cfc_absorption": True},
        "frozen_blob_bindings": {"freeze_commit": RD.FREEZE_COMMIT, "freeze_tree": RD.FREEZE_TREE, "protected_path_count": protected["protected_path_count"], "protected_set_sha256": protected["protected_set_sha256"], "digest_rule": protected["digest_rule"], "all_equal": True, "bindings": [{"path": r["path"], "mode": r["mode"], "blob_sha1": r["blob_sha1"]} for r in protected["bindings"]]},
        "archives": {
            "raw_tar": {"format": "tar", "path": f"artifacts/{delivery_id}/raw.tar", "bytes": len(raw_bytes), "sha256": _sha256(raw_bytes), "prefix": None, "git_archive_commit": commit, "command": f"git -c core.autocrlf=false archive --format=tar --output=<OUTPUT_DIR>/raw.tar {commit}"},
            "prefixed_tar": {"format": "tar", "path": f"artifacts/{delivery_id}/prefixed.tar", "bytes": len(pref_bytes), "sha256": _sha256(pref_bytes), "prefix": prefix, "git_archive_commit": commit, "command": f"git -c core.autocrlf=false archive --format=tar --prefix={prefix} --output=<OUTPUT_DIR>/prefixed.tar {commit}"},
            "git_zip": {"format": "zip", "path": f"artifacts/{delivery_id}/git.zip", "bytes": len(zip_bytes), "sha256": _sha256(zip_bytes), "prefix": prefix, "git_archive_commit": commit, "command": f"git -c core.autocrlf=false archive --format=zip --prefix={prefix} --output=<OUTPUT_DIR>/git.zip {commit}"},
        },
        "member_hashes": {"path": f"artifacts/{delivery_id}/member-hashes.tsv", "bytes": len(tsv_bytes), "sha256": _sha256(tsv_bytes), "format": "TSV", "columns": RD.MEMBER_TSV_COLUMNS, "row_count": len(rows), "rows_unique_paths": True},
        "runtime_abi": {
            "python_version": "3.14.0", "dependencies": [], "install_or_pythonpath": "PYTHONPATH=<candidate-root>/src with Python 3.14; QA only.",
            "package_layout": ["src/adbflow (synthetic fixture layout)"], "public_entries": [public_entry], "protected_entries": [protected_entry],
            "construction": {"synthetic_state_root": "QA declares disposable RootContext through constructor.", "actor_session_binding": "QA supplies fresh task-bound actor/session fixture; runtime derives bindings.", "ledger_and_epoch": "QA creates clean disposable ledger; epoch starts uninitialized.", "bootstrap_and_registry": "QA supplies declared synthetic registry inputs; no real device.", "confirmation_and_trust_time": "QA uses explicit confirmations and fixed RFC3339 instants.", "cleanup_workspace_and_temp_root": "QA removes disposable root after observations."},
            "call_order": {"lock_epoch_and_authorization": "Acquire real canonical lock, validate epoch/auth, transition, release after commit.", "intent_create_arm_write_dispatch": "Create/arm durable intent, observe closure, mutate/write only with provenance.", "legacy_migration": "Call explicit authorized migration with supplied raw/pin and confirmation.", "cleanup": "Dispose under exact confirmation; persist locator/history/tombstone with active clear last.", "explicit_recovery_resume_rollback": "Call declared recovery with same actor and exact pin; observe idempotent bytes.", "public_list_and_receipt_observation": "Read public list/receipt and scan outputs for forbidden material."},
            "observation_surfaces": ["sanitized JSON and exit code", "protected files length/SHA256 and ACL owner", "OS handles, lock contention and process lifecycle"],
            "import_closure": [{"module": "adbflow", "source_path": "src/adbflow/__init__.py", "sha256": _sha256(init_bytes), "role": "PRODUCTION_PUBLIC"}],
            "wheel_or_package_inventory": [], "abi_review_materials": [{"path": f"artifacts/{delivery_id}/abi-and-entry-signatures.md", "role": "SYNTHETIC_ABI_DOCUMENT", "bytes": abi_doc_path.stat().st_size, "sha256": _sha256(abi_doc_path.read_bytes())}],
            "known_limitations": ["Synthetic QA-only fixture for validator selftest; no runtime implementation is delivered or executed."],
        },
        "os_boundary": {"qa_os_policy": "REAL_NONPRIVILEGED_CURRENT_USER_MEDIUM_TOKEN_WINDOWS_ONLY_ON_QA_OWNED_TEMPORARY_ROOT", "windows_acl_owner_sddl": "Reserved for real OS observation.", "ads_named_streams": "Reserved for real OS observation.", "junction_and_reparse_points": "Reserved for real OS observation.", "hardlink_identity": "Reserved for real OS observation.", "ordinary_filesystem_handles_temp_rename_fsync": "Reserved for real OS observation.", "locks_epoch_and_cross_process": "Reserved for real OS observation.", "real_process_observation_and_external_termination": "QA-owned disposable subprocess external termination only where A case allows.", "non_verifiable_c_boundaries": ["C5 resources are not claimed or verified by this A-only fixture."], "b14_not_run_no_fault_or_cutpoint": True, "c5_not_claimed": True},
        "injection_boundary": {"production_fault_adapter_cutpoint_schedule_caller_entry": False, "production_env_cli_config_injection": False, "production_test_hook_or_seam": False, "b_group_runtime_entry_exposed": False, "c_group_runtime_entry_exposed": False, "b_c_runtime_entry": "NONE", "f_dur_012_is_invalid_artifact_rejection_only": True, "process_kill_is_qa_external_action_only": True, "review_scope": "Synthetic QA-only fixture; not a real production review.", "static_review_evidence": [f"artifacts/{delivery_id}/abi-and-entry-signatures.md"], "candidate_local_selftest_or_restart_is_local_evidence_only": True, "recovery_child_in_production_wheel_or_import_closure": False, "test_only_config_root_in_production_or_qa_entry": False, "qa_entry_exposes_recovery_child_or_test_only_config_root": False, "kill_after_n_or_test_injection_entry_exposed": False, "qa_owns_external_os_process_death_only": True, "external_kill_evidence_tag": G.EXTERNAL_KILL_TAG, "external_kill_counts_as_b14_or_c5": False, "external_kill_proves_only_process_death_recovery": True, "external_kill_does_not_prove_power_loss_enospc_physical_durability_or_reorder": True, "local_evidence_only_paths": ["tests/recovery_child_local_selftest.py"]},
        "delivery_files": [
            {"path": f"artifacts/{delivery_id}/raw.tar", "role": "RAW_TAR", "bytes": len(raw_bytes), "sha256": _sha256(raw_bytes)},
            {"path": f"artifacts/{delivery_id}/prefixed.tar", "role": "PREFIXED_TAR", "bytes": len(pref_bytes), "sha256": _sha256(pref_bytes)},
            {"path": f"artifacts/{delivery_id}/git.zip", "role": "GIT_ZIP", "bytes": len(zip_bytes), "sha256": _sha256(zip_bytes)},
            {"path": f"artifacts/{delivery_id}/member-hashes.tsv", "role": "MEMBER_HASHES_TSV", "bytes": len(tsv_bytes), "sha256": _sha256(tsv_bytes)},
            {"path": f"artifacts/{delivery_id}/abi-and-entry-signatures.md", "role": "ABI_DOCUMENT_OR_SIGNATURES", "bytes": abi_doc_path.stat().st_size, "sha256": _sha256(abi_doc_path.read_bytes())},
            {"path": f"artifacts/{delivery_id}/import-closure-wheel-inventory.json", "role": "IMPORT_CLOSURE_WHEEL_INVENTORY", "bytes": import_doc_path.stat().st_size, "sha256": _sha256(import_doc_path.read_bytes())},
        ],
        "candidate_self_report": {"self_report_scope": ["CANDIDATE_IDENTITY", "RUNTIME_ABI", "KNOWN_LIMITATIONS", "DELIVERY_MANIFEST"], "qa_pass_claimed": False, "environment_ready_claimed": False, "product_release_h0_certification_api37_device_claimed": False, "independent_qa_signoff_claimed": False, "all_93_or_full_runtime_claimed": False, "known_limitations": ["Synthetic QA-only fixture; no runtime candidate or A74 evidence."], "candidate_supplies_qa_adapter_source_or_hash": False, "actor_enrollment_self_claimed": False, "local_evidence_only_claimed_as_runtime_or_product_evidence": False},
        "qa_preflight_request": {"qa_preflight_required": True, "qa_independent_reconstruction_required": True, "qa_only_adapter_binding_required": True, "no_runtime_execution_performed_by_candidate": True, "candidate_must_not_self_approve": True, "future_execution_scope": "A74_ONLY_AFTER_STAGE1_STABLE_ABI_STAGE2_ACTOR_ENROLLMENT_FINAL_BUILD_AND_STAGE3_FINAL_READY_BOUND", "required_qa_sequence": ["STAGE1_PRELIMINARY_ABI", "STAGE2_ACTOR_ENROLLMENT_ADDENDUM_AND_FINAL_COMPILED_PIN_BUILD", "NEW_FINAL_EXACT_CANDIDATE_MANIFEST_IF_ANY_IDENTITY_CHANGED", "STAGE3_QA_ONLY_ADAPTER_AND_FINAL_READY_BOUND", "A74_EXECUTION"]},
        "stage2_actor_enrollment_ref": copy.deepcopy(stage2_ref) if stage2_ref is not None else None,
        "unfrozen_extensions": {"status": G.EXTENSION_REQUIRED_STATUS, "tracked_extension_ids": G.EXTENSION_IDS, "satisfied_by_6dea": False, "extension_claim_under_6dea": False, "waiver_or_violation_cleared": False},
    }
    manifest_path = artifacts / "delivery-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return {"manifest": manifest, "manifest_path": manifest_path, "commit": commit, "tree": tree, "delivery_id": delivery_id, "artifacts": artifacts, "prefix": prefix}


def _build_three_stage_fixture(base: Path) -> dict[str, Any]:
    clone = base / "synthetic-three-stage-clone"
    subprocess.run(["git", "clone", "--shared", "--no-checkout", "--no-single-branch", "--quiet", str(ROOT), str(clone)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=180)
    _git_out(clone, "config", "core.autocrlf", "false")
    _git_out(clone, "checkout", "-q", "-b", "qa-selftest-stage1-candidate", RD.FREEZE_COMMIT)
    (clone / "src/adbflow/runtime_a_only_selftest_stage1.py").write_text("# QA-only synthetic Stage1 ABI fixture; not runtime code.\nSYNTHETIC_STAGE1 = True\n", encoding="utf-8", newline="\n")
    _git_out(clone, "add", "src/adbflow/runtime_a_only_selftest_stage1.py")
    _git_out(clone, "-c", "user.name=QA Selftest", "-c", "user.email=qa-selftest@example.invalid", "commit", "-q", "-m", "test: synthetic Stage1 stable ABI tentative manifest")
    stage1_commit = str(_git_out(clone, "rev-parse", "HEAD")).strip()
    stage1_id = "runtime-candidate-selftest-stage1-" + stage1_commit[:8]
    stage1 = _manifest_for_commit(clone, stage1_commit, stage1_id, G.STAGE1_MANIFEST, None)
    _git_out(clone, "checkout", "-q", "-b", "qa-selftest-three-stage-final-candidate")
    (clone / "src/adbflow/runtime_a_only_selftest_final_pin.py").write_text("# QA-only synthetic final-build compiled-pin fixture; not runtime code.\nSYNTHETIC_FINAL_PIN = True\n", encoding="utf-8", newline="\n")
    _git_out(clone, "add", "src/adbflow/runtime_a_only_selftest_final_pin.py")
    _git_out(clone, "-c", "user.name=QA Selftest", "-c", "user.email=qa-selftest@example.invalid", "commit", "-q", "-m", "test: synthetic Stage2 final build placeholder")
    final_commit = str(_git_out(clone, "rev-parse", "HEAD")).strip()
    final_id = "runtime-candidate-selftest-final-" + final_commit[:8]
    # Strict schema 1.1 fixture. It remains TEST_ONLY and is rejected by the
    # default production gate; evidence validators receive a separately labelled
    # schema-only record below.
    actor_fixture = A253.make_test_only_fixture(fixture_id="TEST_ONLY_QA_ITEM249_SELFTEST")
    actor_addendum_seed = actor_fixture["addendum"]
    draft_ref = {
        "addendum_id": actor_addendum_seed["addendum_id"], "addendum_sha256": None,
        "actor_binding_digest": actor_addendum_seed["actor_binding_digest"], "task_anchor": actor_addendum_seed["task_anchor"],
        "qa_actor_kind": G.QA_ACTOR_KIND, "compiled_pin_sha256": actor_addendum_seed["compiled_pin_sha256"], "owner_only_pin_used": False,
    }
    final = _manifest_for_commit(clone, final_commit, final_id, G.STAGE_FINAL_MANIFEST, draft_ref)
    addendum = A253.bind_test_only_addendum_to_manifest(actor_addendum_seed, final["manifest"])
    addendum_path = clone / "artifacts" / "stage2-actor-enrollment-addendum-selftest.json"
    addendum_path.write_text(json.dumps(addendum, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    addendum_sha = _sha256(addendum_path.read_bytes())
    final["manifest"]["stage2_actor_enrollment_ref"]["addendum_sha256"] = addendum_sha
    final["manifest_path"].write_text(json.dumps(final["manifest"], ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return {
        "clone": clone, "stage1": stage1, "final": final, "addendum": addendum,
        "addendum_path": addendum_path, "addendum_sha": addendum_sha,
        "adapter_spec": "qa.m7_v21.adapters.item249_selftest_only:create",
        "reviewer": {
            "abi_static_review_completed": True, "reviewer_role": "QA_ITEM249_SELFTEST_REVIEW_ONLY",
            "no_b_c_entry_verified": True, "no_fault_adapter_cutpoint_schedule_injection_verified": True,
            "production_import_closure_and_wheel_inventory_reviewed": True,
            "a74_entry_operation_observation_mapping_complete": True,
            "production_import_closure_excludes_recovery_child_and_test_only_config_root": True,
            "candidate_local_evidence_excluded_from_production_and_qa_entry": True,
            "notes": "SYNTHETIC_SELFTEST_ONLY_NOT_REAL_QA_SIGNOFF",
        },
    }


def _sample_report(fx: dict[str, Any], ready: dict[str, Any], preflight_sha: str) -> dict[str, Any]:
    final = fx["final"]
    manifest = final["manifest"]
    commit, tree = final["commit"], final["tree"]
    pref = manifest["archives"]["prefixed_tar"]
    addendum = fx["addendum"]
    delivery = {
        "manifest_path": f"artifacts/{final['delivery_id']}/delivery-manifest.json",
        "manifest_bytes": final["manifest_path"].stat().st_size,
        "manifest_sha256": _sha256(final["manifest_path"].read_bytes()),
        "preflight_record_path": f"artifacts/{final['delivery_id']}/qa-preflight-item249-selftest.json",
        "preflight_record_sha256": preflight_sha, "preflight_id": ready["preflight_id"],
        "preflight_status": "FINAL_READY_BOUND", "readiness_status": "FINAL_READY_BOUND", "execution_ready": True,
        "adapter_binding_status": "BOUND", "adapter_spec": fx["adapter_spec"], "candidate_branch": manifest["candidate"]["branch"],
        "candidate_commit": commit, "candidate_tree": tree, "archive_sha256": pref["sha256"], "archive_bytes": pref["bytes"],
        "actor_enrollment_addendum_sha256": fx["addendum_sha"], "actor_binding_digest": addendum["actor_binding_digest"],
        "task_anchor": addendum["task_anchor"], "compiled_pin_sha256": addendum["compiled_pin_sha256"],
        "actor_enrollment_status": "VERIFIED_STAGE2_ENROLLED_FINAL_BUILD",
        "actor_kind": G.QA_ACTOR_KIND, "owner_only_pin_used": False,
    }
    authority = {
        "contract_id": RD.FREEZE_CONTRACT_ID, "schema_version": RD.FREEZE_SCHEMA_VERSION,
        "commit": RD.FREEZE_COMMIT, "tree": RD.FREEZE_TREE, "status": "APPROVED_FROZEN_AUTHORITATIVE",
        "final_authority": True, "authoritative_runtime_contract": True,
        "annotated_tag_ref": RD.FREEZE_TAG_REF, "annotated_tag_object": RD.FREEZE_TAG_OBJECT,
        "annotated_tag_kind": "ANNOTATED_NON_GPG_TAG", "cryptographic_signature": False,
        "sole_parent": RD.REJECTED_PARENT, "sole_parent_disposition": "REJECTED_FREEZE_CONFIRMATION_RETAINED_AS_AUDIT_ONLY",
        "raw_live_projection_sha256": "76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d",
        "reviewed_normalized_projection_sha256": "d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f",
        "nonstatus_semantic_payload_sha256": "39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0",
        "independent_qa_signoff": "PENDING_NOT_SIGNED",
    }
    item = {
        "test_id": "A-KEY-001", "run_id": "qa-item249-selftest-synthetic-run", "candidate_sha": commit, "candidate_tree": tree,
        "harness_sha": "c" * 64, "command": ["py", "-3.14", "-B", "-m", "qa.m7_v21.harness"], "seed": "qa-item249-selftest-seed",
        "rc": 0, "status": "PASS", "scope": "REAL_UNPRIVILEGED_WINDOWS", "expected": "Synthetic validator fixture expected safe result; no runtime was run.",
        "actual": {"detail": "synthetic in-memory validation fixture", "runtime_process_invoked": True}, "evidence": {"detail": "synthetic in-memory validation fixture", "runtime_process_invoked": True},
        "duration_ms": 1, "domain": "A", "priority": "P0", "fixture_id": "QA_ITEM249_SELFTEST_FIXTURE", "temp_root_label": "QA_OWNED_TEMP_SELFTEST_ONLY", "resource_profile": None,
        "evidence_label": "REAL_UNPRIVILEGED_WINDOWS", "owner_final_class": "A",
        "authoritative_freeze_commit": RD.FREEZE_COMMIT, "authoritative_freeze_tree": RD.FREEZE_TREE,
        "runtime_candidate_commit": commit, "runtime_candidate_tree": tree,
        "delivery_manifest_sha256": delivery["manifest_sha256"], "preflight_record_sha256": preflight_sha,
        "actor_enrollment_addendum_sha256": fx["addendum_sha"], "compiled_pin_sha256": addendum["compiled_pin_sha256"],
    }
    return {
        "schema_version": "1.0", "kind": "m7_v21_harness_report", "scope": "REAL_UNPRIVILEGED_WINDOWS",
        "started_at": "2026-12-30T00:00:00Z", "finished_at": "2026-12-30T00:00:01Z", "harness_sha": "c" * 64,
        "harness_baseline_commit": "1" * 40, "command": ["py", "-3.14", "-B", "-m", "qa.m7_v21.harness"], "seed": "qa-item249-selftest-seed",
        "authority": authority, "runtime_candidate_delivery": delivery,
        "candidate": {"sha": commit, "tree": tree, "parent_commit": RD.FREEZE_COMMIT, "archive_sha256": pref["sha256"], "archive_bytes": pref["bytes"], "adapter": {"adapter": fx["adapter_spec"], "candidate_sha": commit, "candidate_tree": tree, "bound_public_entries": ["adbflow.protected.virgin_key_provisioning.v1"], "supported_seams": ["FILESYSTEM_OBSERVE"]}},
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
    extensions = json.loads(EXTENSIONS_PATH.read_text(encoding="utf-8"))
    ruling = json.loads((ROOT / "qa/m7_v21/item249_architecture_ruling.json").read_text(encoding="utf-8"))

    def check(test_id: str, fn: Callable[[], None]) -> None:
        try:
            fn()
        except Exception as exc:
            results.append({"test_id": test_id, "status": "FAIL", "detail": (type(exc).__name__ + ":" + str(exc))[:300]})
        else:
            results.append({"test_id": test_id, "status": "PASS", "detail": "EXPECTED_GUARD_OR_FIXTURE_OBSERVED"})

    def t_profile() -> None:
        f = profile["authoritative_freeze"]
        assert f["commit"] == RD.FREEZE_COMMIT and f["tree"] == RD.FREEZE_TREE and f["annotated_tag_object"] == RD.FREEZE_TAG_OBJECT
        assert f["cryptographic_signature"] is False and f["independent_qa_signoff"] == "PENDING_NOT_SIGNED"
        assert profile["owner_scope"]["A"] == 74 and profile["owner_scope"]["B"] == 14 and profile["owner_scope"]["C"] == 5 and profile["owner_scope"]["untested_non_a"] == 19
        assert profile["future_runtime_binding"]["current_a74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}
        assert ruling["authoritative_freeze_unchanged"]["untouched"] is True
        assert ruling["current_state"]["a74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}
        assert ruling["current_state"]["b14"]["status"] == "DEFERRED_BY_OWNER/NOT_RUN"
        assert ruling["current_state"]["c5"]["status"] == "UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED"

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
        assert binding["status"] == "ITEM265_QA_OUTPUT_PATH_FIXED_NO_QA_READY_CANDIDATE"
        assert binding["item255_256_owner_decisions"]["item256"] == "OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION"
        assert binding["current_item256"]["A74_validation_status"].startswith("NOT_RUN_UNVERIFIED")
        assert binding["r3_akey011_draft_v0_1"]["draft_is_norm"] is False
        assert binding["r3_akey011_draft_v0_2_review"]["qa_status"] == "QA_HOLD_FEEDBACK_DELIVERED_DRAFT_NOT_RATIFIED_NOT_NORM"
        assert binding["r3_akey011_draft_v0_2_review"]["resolution_matrix_actual_bytes"] == 10317
        assert binding["r3_akey011_draft_v0_2_review"]["resolution_matrix_requested_bytes"] == 10315
        assert binding["r3_akey011_draft_v0_2_review"]["draft_is_norm"] is False
        assert binding["actor_enrollment_schema_version"] == "1.1"
        assert binding["item253_joint_addendum"]["qa_decision"] == "QA_RATIFIED_JOINT_ADDENDUM_V1"
        assert len(binding["a74_coverage"]) == 74 and len(binding["operation_families"]) == 23
        assert binding["current_item250"]["current_stage"] == "STAGE0_NO_CANDIDATE"
        assert binding["current_item250"]["A74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}
        assert binding["current_item250"]["stage1"]["stable_abi_received"] is False
        assert binding["current_item250"]["stage3"]["qa_only_adapter_written"] is False
        current = binding["current_item254"]
        assert current["A74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}
        assert current["qa_candidate_ready"] is False and current["stage2"]["actor_enrollment_addendum_formed"] is False
        assert current["stage1"]["preliminary_abi_preflight_status"] == "PRELIMINARY_ABI_ONLY" and current["stage1"]["readiness_status"] == "NOT_READY"
        assert current["stage1"]["adapter_binding_status"] == "NOT_BOUND" and current["stage1"]["a74_execution_allowed"] is False
        assert current["stage3"]["qa_only_adapter_written"] is False and current["stage3"]["qa_only_adapter_bound"] is False
        allowed = {row["test_id"] for row in binding["external_process_death_recovery"]["allowed_a_cases"]}
        assert allowed == G.EXTERNAL_KILL_ALLOWED_A_CASES == {"E-LOCK-010", "D-FS-011"}
        assert all(row["external_os_process_death_action_allowed"] == (cid in allowed) for cid, row in binding["a74_coverage"].items())
        assert all(row["qa_external_os_process_death_evidence_tag"] == (G.EXTERNAL_KILL_TAG if cid in allowed else None) for cid, row in binding["a74_coverage"].items())
        assert all(row["b14_or_c5_coverage_claimed"] is False for row in binding["a74_coverage"].values())
        assert binding["external_process_death_recovery"]["must_not_be_counted_as"]["B14_coverage"] is False
        assert binding["external_process_death_recovery"]["must_not_be_counted_as"]["C5_coverage"] is False
        assert "QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY" in binding["operation_families"]["PROCESS_KILL"]["required_observations"][-1]

    def t_extensions() -> None:
        assert extensions["status"] == G.EXTENSION_REQUIRED_STATUS
        assert extensions["may_be_used_to_waive_existing_runtime_violation"] is False
        assert len(extensions["items"]) == 5
        assert {item["extension_id"] for item in extensions["items"]} == set(G.EXTENSION_IDS)
        assert all(item["status"] == G.EXTENSION_REQUIRED_STATUS and item["satisfied_by_6dea75f2"] is False and item["waiver_or_violation_cleared"] is False for item in extensions["items"])
        assert G.validate_unfrozen_extension_claims({"status": G.EXTENSION_REQUIRED_STATUS}) == []
        assert G.validate_unfrozen_extension_claims({"satisfied_by_6dea": True})
        assert G.validate_unfrozen_extension_claims({"detail": "BACKUP_MANIFEST_AND_DURABLE_VERIFIER_FORMAT SATISFIED_BY_6DEA"})

    def t_template_rejected() -> None:
        template = json.loads((ROOT / "qa/m7_v21/runtime_candidate_delivery.template.json").read_text(encoding="utf-8"))
        errors = RD.validate_manifest(template)
        assert errors and any(err.startswith("SCHEMA:") for err in errors), errors[:6]

    check("QA-ITEM249-ST-001-CONFIRMED-FREEZE-AND-RULING-PROFILE", t_profile)
    check("QA-ITEM249-ST-002-PROTECTED-FREEZE-BLOB-PROFILE", t_protected)
    check("QA-ITEM249-ST-003-A74-THREE-STAGE-BINDING-PROFILE", t_binding_profile)
    check("QA-ITEM249-ST-004-NEW-CONTRACT-EXTENSIONS-POLICY", t_extensions)
    check("QA-ITEM249-ST-005-TEMPLATE-IS-NOT-A-DELIVERY", t_template_rejected)

    with tempfile.TemporaryDirectory(prefix="m7qa-item249-selftest-") as temp_name:
        fx = _build_three_stage_fixture(Path(temp_name))
        stage1, final, addendum = fx["stage1"], fx["final"], fx["addendum"]
        manifest1, manifest_final = stage1["manifest"], final["manifest"]
        _git_out(fx["clone"], "checkout", "-q", manifest1["candidate"]["branch"])

        def t_stage1_manifest_positive() -> None:
            errors = RD.validate_manifest(manifest1)
            assert errors == [], errors[:10]
            assert manifest1["delivery_stage"] == G.STAGE1_MANIFEST and manifest1["stage2_actor_enrollment_ref"] is None
            assert manifest1["abi_stability"]["candidate_supplies_qa_adapter_source_or_hash"] is False
        check("QA-ITEM249-ST-006-STAGE1-STABLE-ABI-TEMPLATE-MANIFEST-POSITIVE", t_stage1_manifest_positive)

        def t_final_manifest_positive() -> None:
            errors = RD.validate_manifest(manifest_final)
            assert errors == [], errors[:10]
            assert manifest_final["delivery_stage"] == G.STAGE_FINAL_MANIFEST and manifest_final["stage2_actor_enrollment_ref"]["owner_only_pin_used"] is False
            assert G.validate_actor_enrollment_addendum(addendum, fx["addendum_sha"], allow_test_only=True) == []
            assert "TEST_ONLY_FIXTURE_NOT_PRODUCTION_ELIGIBLE" in G.validate_actor_enrollment_addendum(addendum, fx["addendum_sha"])
            assert G.validate_test_only_impurity(manifest_final) == []
        check("QA-ITEM249-ST-007-FINAL-MANIFEST-ACTOR-ADDENDUM-POSITIVE", t_final_manifest_positive)

        prelim_holder: dict[str, Any] = {}
        def t_stage1_preliminary() -> None:
            record = RD.preflight_manifest(stage1["manifest_path"], fx["clone"], delivery_root=fx["clone"])
            assert record["status"] == "PRELIMINARY_ABI_ONLY", record["status"]
            assert record["preflight_phase"] == "STAGE1_PRELIMINARY_ABI_PREFLIGHT"
            assert record["readiness_status"] == "NOT_READY" and record["execution_ready"] is False and record["a74_execution_allowed"] is False
            assert record["qa_only_adapter_binding"]["status"] == "NOT_BOUND" and record["qa_only_adapter_binding"]["adapter_spec"] is None
            assert record["actor_enrollment_status"] == "NOT_ENROLLED_STAGE1_PRELIMINARY" and record["stage2_actor_enrollment"] is None
            assert record["current_a74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0} and record["runtime_execution_performed"] is False
            assert RD.validate_preflight_record(record, manifest=manifest1) == []
            prelim_holder["record"] = record
        check("QA-ITEM249-ST-008-STAGE1-PRELIMINARY-ABI-NOT-READY-NOT-BOUND", t_stage1_preliminary)

        def t_stage1_cannot_ready_or_bound() -> None:
            bad_status = copy.deepcopy(prelim_holder["record"]); bad_status["status"] = "FINAL_READY_BOUND"
            errs = RD.validate_preflight_record(bad_status)
            assert any("PRELIMINARY" in e or "FINAL_READY_BOUND" in e or "SCHEMA" in e for e in errs), errs[:6]
            bad_ready = copy.deepcopy(prelim_holder["record"]); bad_ready["readiness_status"] = "FINAL_READY_BOUND"; bad_ready["execution_ready"] = True; bad_ready["a74_execution_allowed"] = True
            assert any("PRELIMINARY" in e or "SCHEMA" in e for e in RD.validate_preflight_record(bad_ready))
            bad_bound = copy.deepcopy(prelim_holder["record"]); bad_bound["qa_only_adapter_binding"]["status"] = "BOUND"; bad_bound["qa_only_adapter_binding"]["adapter_spec"] = fx["adapter_spec"]
            assert any("PREFLIGHT" in e or "PRELIMINARY" in e or "SCHEMA" in e for e in RD.validate_preflight_record(bad_bound))
            try:
                RD.preflight_manifest(stage1["manifest_path"], fx["clone"], delivery_root=fx["clone"], adapter_spec=fx["adapter_spec"])
            except RD.DeliveryRejected as exc:
                assert "STAGE1_PRELIMINARY_CANNOT_BIND_STAGE2_OR_ADAPTER" in str(exc)
            else:
                raise AssertionError("STAGE1_WAS_ALLOWED_TO_BIND_ADAPTER")
        check("QA-ITEM249-ST-009-STAGE1-CANNOT-BECOME-READY-BOUND", t_stage1_cannot_ready_or_bound)

        def t_stage3_blocked_without_reviewer_or_adapter() -> None:
            _git_out(fx["clone"], "checkout", "-q", manifest_final["candidate"]["branch"])
            try:
                RD.preflight_manifest(final["manifest_path"], fx["clone"], addendum_path=fx["addendum_path"], delivery_root=fx["clone"])
            except RD.DeliveryRejected as exc:
                assert "TEST_ONLY_FIXTURE_NOT_PRODUCTION_ELIGIBLE" in str(exc), str(exc)
            else:
                raise AssertionError("TEST_ONLY_FIXTURE_WAS_ALLOWED_TO_PREFLIGHT_AS_FINAL")
        check("QA-ITEM249-ST-010-STAGE3-NOT-BOUND-BLOCKS-A74", t_stage3_blocked_without_reviewer_or_adapter)

        ready_holder: dict[str, Any] = {}
        def t_stage3_final_bound() -> None:
            try:
                RD.preflight_manifest(final["manifest_path"], fx["clone"], addendum_path=fx["addendum_path"], delivery_root=fx["clone"], reviewer=fx["reviewer"], adapter_spec=fx["adapter_spec"])
            except RD.DeliveryRejected as exc:
                assert "TEST_ONLY_FIXTURE_NOT_PRODUCTION_ELIGIBLE" in str(exc), str(exc)
            else:
                raise AssertionError("TEST_ONLY_FIXTURE_WAS_ALLOWED_TO_BECOME_FINAL_READY_BOUND")
            # A closed-schema control object for evidence-validator tests only.
            # It is not produced by QA preflight and invokes no trust boundary,
            # adapter or runtime.
            record = copy.deepcopy(prelim_holder["record"])
            manifest_bytes = final["manifest_path"].read_bytes()
            manifest_sha = _sha256(manifest_bytes)
            final_build = G.build_identity_from_manifest(manifest_final)
            record["manifest"].update({
                "path": final["manifest_path"].relative_to(fx["clone"]).as_posix(),
                "bytes": len(manifest_bytes), "sha256": manifest_sha,
                "delivery_stage": G.STAGE_FINAL_MANIFEST,
            })
            record["candidate"].update({
                "commit": manifest_final["candidate"]["commit"], "tree": manifest_final["candidate"]["tree"],
                "branch": manifest_final["candidate"]["branch"],
                "wheel_or_package_inventory_sha256": final_build["wheel_or_package_inventory_sha256"],
                "archive_set_digest": final_build["archive_set_digest"],
                "raw_tar_sha256": final_build["raw_tar_sha256"],
                "prefixed_tar_sha256": final_build["prefixed_tar_sha256"],
                "git_zip_sha256": final_build["git_zip_sha256"],
            })
            record.update({
                "preflight_phase": "STAGE3_FINAL_READY_BOUND_PREFLIGHT",
                "status": G.FINAL_BOUND_STATUS, "readiness_status": G.FINAL_BOUND_STATUS,
                "execution_ready": True, "a74_execution_allowed": True,
                "actor_enrollment_status": "VERIFIED_STAGE2_ENROLLED_FINAL_BUILD",
                "stage2_actor_enrollment": G._stage2_summary_public(addendum, fx["addendum_sha"]),
            })
            record["qa_only_adapter_binding"].update({
                "status": "BOUND", "adapter_spec": fx["adapter_spec"],
                "candidate_commit": manifest_final["candidate"]["commit"],
                "candidate_tree": manifest_final["candidate"]["tree"],
                "manifest_sha256": manifest_sha,
            })
            record["abi_review"].update({
                "status": "PASS", "reviewer_role": "QA_ITEM249_SCHEMA_ONLY_RECORD_FIELD",
                "a74_entry_operation_observation_mapping_complete": True,
                "no_b_or_c_runtime_entry_verified": True,
                "no_fault_adapter_cutpoint_schedule_injection_verified": True,
                "production_import_closure_and_wheel_inventory_reviewed": True,
                "production_import_closure_excludes_recovery_child_and_test_only_config_root": True,
                "candidate_local_evidence_excluded_from_production_and_qa_entry": True,
            })
            record["local_evidence_exclusion"].update({
                "scan_result": "PASS", "checked": True,
                "declared_paths_disjoint_from_production_and_qa_entry": True,
                "detail": "SYNTHETIC_SCHEMA_ONLY_RECORD_NOT_AN_ACTUAL_QA_PREFLIGHT",
            })
            record["checks"] = [
                {"id": item["id"], "status": "PASS", "detail": "SYNTHETIC_SCHEMA_ONLY_RECORD_NOT_AN_ACTUAL_QA_PREFLIGHT"}
                for item in record["checks"]
            ]
            errors = RD.validate_preflight_record(record, manifest=manifest_final)
            assert errors == [], errors[:12]
            assert record["runtime_execution_performed"] is False and record["current_a74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}
            path = final["artifacts"] / "qa-preflight-item249-selftest.json"
            data = (json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
            path.write_bytes(data)
            ready_holder["record"], ready_holder["sha"] = record, _sha256(data)
        check("QA-ITEM249-ST-011-STAGE3-TEST-ONLY-CANNOT-READY-SCHEMA-ONLY-RECORD", t_stage3_final_bound)

        def t_preflight_record_mutations() -> None:
            ready = ready_holder["record"]
            bad = copy.deepcopy(ready); bad.pop("stage2_actor_enrollment")
            assert any("SCHEMA" in e or "STAGE2" in e for e in RD.validate_preflight_record(bad))
            bad2 = copy.deepcopy(ready); bad2["qa_only_adapter_binding"]["status"] = "NOT_BOUND"; bad2["qa_only_adapter_binding"]["adapter_spec"] = None
            assert any("BOUND" in e or "PREFLIGHT" in e or "SCHEMA" in e for e in RD.validate_preflight_record(bad2))
            bad3 = copy.deepcopy(ready); bad3["stage2_actor_enrollment"]["owner_only_pin_used"] = True
            assert any("OWNER_ONLY" in e or "SCHEMA" in e for e in RD.validate_preflight_record(bad3))
            bad4 = copy.deepcopy(ready); bad4["abi_review"]["production_import_closure_excludes_recovery_child_and_test_only_config_root"] = False
            assert any("LOCAL" in e or "EXCLUSION" in e for e in RD.validate_preflight_record(bad4))
            bad5 = copy.deepcopy(ready); bad5["checks"][0]["detail"] = "BACKUP_MANIFEST_AND_DURABLE_VERIFIER_FORMAT SATISFIED_BY_6DEA"
            assert any("UNFROZEN_EXTENSION" in e for e in RD.validate_preflight_record(bad5))
        check("QA-ITEM249-ST-012-FINAL-PREFLIGHT-MUTATIONS-REJECTED", t_preflight_record_mutations)

        def expect_addendum_reject(suffix: str, mutate: Callable[[dict], None], expected: str) -> None:
            def inner() -> None:
                bad = copy.deepcopy(addendum); mutate(bad)
                errs = G.validate_actor_enrollment_addendum(bad, fx["addendum_sha"], allow_test_only=True)
                assert any(expected in e for e in errs), errs[:8]
            check("QA-ITEM249-ST-" + suffix, inner)

        expect_addendum_reject("013-ADDENDUM-MISSING-ID", lambda a: a.pop("addendum_id"), "SCHEMA:")
        expect_addendum_reject("014-ADDENDUM-LEGACY-FREE-TEXT-GENERATION-REJECTED", lambda a: a.update({"actor_binding_digest_generation": "free text VERIFIED"}), "SCHEMA:")
        expect_addendum_reject("015-ADDENDUM-QA-POSSESSION-BAD-SIGNATURE", lambda a: a["enrollment_proof"]["qa_possession"].update({"signature_hex": "00" * 72}), "QA_POSSESSION_SIGNATURE_INVALID")
        expect_addendum_reject("016-ADDENDUM-MISSING-TASK-ANCHOR", lambda a: a.update({"task_anchor": "bad"}), "SCHEMA:")
        expect_addendum_reject("017-ADDENDUM-BAD-ANCHOR-LIFECYCLE", lambda a: a.update({"active_until": "2026-12-28T00:00:00Z"}), "ACTIVE_WINDOW_NOT_INCREASING")
        expect_addendum_reject("018-ADDENDUM-MISSING-REVOCATION-ROTATION", lambda a: a["revocation_rotation_policy"].update({"revocation_requires_new_final_build": False}), "SCHEMA:")
        expect_addendum_reject("019-ADDENDUM-PIN-INJECTION-MISMATCH", lambda a: a["compiled_pin"]["pin_injection"].update({"raw_tar_member_sha256": "9" * 64}), "COMPILED_PIN_MEMBER_HASH_MUST_EQUAL_CANONICAL_PIN_SHA256")
        expect_addendum_reject("020-ADDENDUM-PIN-NOT-IN-FINAL-BUILD", lambda a: a["compiled_pin"]["pin_injection"].update({"final_commit": "0" * 40}), "COMPILED_PIN_FINAL_COMMIT_TREE_MISMATCH")
        expect_addendum_reject("021-ADDENDUM-MISSING-FINAL-BUILD-BINDING", lambda a: a.pop("final_build_identity"), "SCHEMA:")
        expect_addendum_reject("022-ADDENDUM-MISSING-MANIFEST-CORE-BINDING", lambda a: a.pop("final_manifest_binding"), "SCHEMA:")
        expect_addendum_reject("023-OWNER-ONLY-PIN-CANNOT-SATISFY-STAGE2", lambda a: a.update({"qa_actor_kind": "CURRENT_OWNER", "owner_only_pin_used": True, "owner_only_pin_can_satisfy_stage2": True, "owner_only_pin_status": "CURRENT_OWNER_READINESS_ONLY"}), "SCHEMA:")

        def t_late_enrollment_manifest_changed() -> None:
            changed = copy.deepcopy(manifest_final); changed["runtime_abi"]["known_limitations"] = ["Synthetic fixture changed after Stage2 addendum."]
            errs = G.validate_stage2_binding(changed, addendum, fx["addendum_sha"])
            assert any("POST_STAGE2_MANIFEST_CHANGED" in e for e in errs), errs[:8]
            stale_errs = RD.validate_preflight_record(ready_holder["record"], manifest=changed, addendum=addendum, addendum_sha256=fx["addendum_sha"])
            assert any("POST_STAGE2_MANIFEST_CHANGED" in e for e in stale_errs), stale_errs[:8]
        check("QA-ITEM249-ST-024-POST-STAGE2-MANIFEST-CHANGE-INVALIDATES-OLD-PREFLIGHT", t_late_enrollment_manifest_changed)

        def t_late_enrollment_build_changed() -> None:
            changed = copy.deepcopy(manifest_final); changed["candidate"]["tree"] = "f" * 40
            errs = G.validate_stage2_binding(changed, addendum, fx["addendum_sha"])
            assert any("POST_STAGE2_IDENTITY_CHANGED" in e for e in errs), errs[:8]
            stale_errs = RD.validate_preflight_record(ready_holder["record"], manifest=changed, addendum=addendum, addendum_sha256=fx["addendum_sha"])
            assert any("POST_STAGE2_IDENTITY_CHANGED" in e or "PREFLIGHT_CANDIDATE_BUILD_IDENTITY_DISAGREES" in e for e in stale_errs), stale_errs[:8]
            changed2 = copy.deepcopy(manifest_final); changed2["runtime_abi"]["wheel_or_package_inventory"] = [{"path": "dist/adbflow_fixture_wheel.whl", "bytes": 1, "sha256": "7" * 64, "packages": ["adbflow"]}]
            errs2 = G.validate_stage2_binding(changed2, addendum, fx["addendum_sha"])
            assert any("POST_STAGE2_IDENTITY_CHANGED" in e for e in errs2), errs2[:8]
        check("QA-ITEM249-ST-025-POST-STAGE2-BUILD-WHEEL-ARCHIVE-BLOB-CHANGE-INVALIDATES", t_late_enrollment_build_changed)

        def t_stage1_manifest_change_invalidates_preliminary_binding() -> None:
            changed = copy.deepcopy(manifest1); changed["archives"]["raw_tar"]["sha256"] = "8" * 64
            errs = RD.validate_preflight_record(prelim_holder["record"], manifest=changed)
            assert errs, "STAGE1_MANIFEST_CHANGE_WAS_NOT_REJECTED"
        check("QA-ITEM249-ST-026-STAGE1-TENTATIVE-MANIFEST-CHANGE-INVALIDATES-PRELIMINARY", t_stage1_manifest_change_invalidates_preliminary_binding)

        ready = ready_holder["record"]
        preflight_sha = ready_holder["sha"]

        def t_evidence_positive() -> None:
            report = _sample_report(fx, ready, preflight_sha)
            schema_errors = oracle.schema_errors(report, evidence_schema, evidence_schema)
            semantic = EV.validate_report(report, preflight_record=ready)
            owner = OFS.validate_evidence_report(report)
            assert schema_errors == [] and semantic == [] and owner == [], (schema_errors[:5], semantic[:5], owner[:5])
        check("QA-ITEM249-ST-027-REAL-A-EVIDENCE-POSITIVE-FINAL-BOUND", t_evidence_positive)

        def expect_report_reject(suffix: str, mutate: Callable[[dict], None], expected: str) -> None:
            def inner() -> None:
                report = _sample_report(fx, ready, preflight_sha)
                mutate(report)
                schema_errors = oracle.schema_errors(report, evidence_schema, evidence_schema)
                semantic = EV.validate_report(report, preflight_record=ready)
                owner = OFS.validate_evidence_report(report)
                assert any(expected in item for item in schema_errors + semantic + owner), (schema_errors[:6], semantic[:6], owner[:6])
            check("QA-ITEM249-ST-" + suffix, inner)

        expect_report_reject("028-PRELIMINARY-PREFLIGHT-CANNOT-PASS-A-EVIDENCE", lambda r: r["runtime_candidate_delivery"].update({"preflight_status": "PRELIMINARY_ABI_ONLY", "readiness_status": "NOT_READY", "execution_ready": False, "adapter_binding_status": "NOT_BOUND", "adapter_spec": None}), "SCHEMA:")
        expect_report_reject("029-OLD-READY-FOR-A-ONLY-ENUM-REJECTED", lambda r: r["runtime_candidate_delivery"].update({"preflight_status": "READY_FOR_A_ONLY"}), "SCHEMA:")
        expect_report_reject("030-MISSING-ACTOR-ADDENDUM-HASH", lambda r: r["runtime_candidate_delivery"].pop("actor_enrollment_addendum_sha256"), "SCHEMA:")
        expect_report_reject("031-OWNER-ONLY-PIN-USED-IN-EVIDENCE", lambda r: r["runtime_candidate_delivery"].update({"actor_kind": "CURRENT_OWNER", "owner_only_pin_used": True}), "SCHEMA:")
        expect_report_reject("032-MISSING-AUTHORITY", lambda r: r.pop("authority"), "SCHEMA:")
        expect_report_reject("033-OLD-CFC-CANDIDATE", lambda r: r["candidate"].update({"sha": RD.OLD_CFC_COMMIT, "tree": RD.OLD_CFC_TREE}), "OLD_CFC")
        expect_report_reject("034-B14-RESULT-FORBIDDEN", lambda r: r["results"][0].update({"test_id": "A-KEY-009", "domain": "A"}), "B14_RESULT_FORBIDDEN")
        expect_report_reject("035-C5-RESULT-FORBIDDEN", lambda r: r["results"][0].update({"test_id": "D-FS-004", "domain": "D"}), "C5_RESULT_FORBIDDEN")
        expect_report_reject("036-INFLATED-COUNTS", lambda r: r["counts"].update({"PASS": 2}), "COUNTS_DO_NOT_EQUAL_STATUS_TALLY")
        expect_report_reject("037-PASS-WITHOUT-PROCESS", lambda r: (r["results"][0]["actual"].update({"runtime_process_invoked": False}), r["results"][0]["evidence"].update({"runtime_process_invoked": False})), "PASS_WITHOUT_RUNTIME_PROCESS_INVOCATION")
        expect_report_reject("038-FULL-RUNTIME-PASS-FLAG", lambda r: r.update({"full_runtime_pass": True}), "SCHEMA:")
        expect_report_reject("039-PREMATURE-A74-PASS", lambda r: r.update({"a_only_scope_pass": True}), "A_ONLY_FULL_SCOPE_PASS_CLAIM_REQUIRES_74_OK")
        expect_report_reject("040-RESULT-ADDENDUM-HASH-MISMATCH", lambda r: r["results"][0].update({"actor_enrollment_addendum_sha256": "9" * 64}), "REAL_A_RESULT_STAGE2_ADDENDUM_HASH_MISMATCH")
        expect_report_reject("041-RESULT-PIN-HASH-MISMATCH", lambda r: r["results"][0].update({"compiled_pin_sha256": "9" * 64}), "REAL_A_RESULT_COMPILED_PIN_HASH_MISMATCH")

        def _external_obj() -> dict[str, Any]:
            return {
                "performed_by": "QA_ONLY_ADAPTER_STAGE3", "candidate_process_started": True, "candidate_pid": 43210,
                "candidate_exit_status": None, "external_os_termination_performed": True, "recovery_abi_called": True,
                "candidate_test_hook_or_seam_used": False, "b14_simulation_or_c5_resource_evidence": False,
                "proves_only_process_death_recovery_state_machine": True,
                "real_power_loss_enospc_physical_durability_reorder_claimed": False,
                "internal_microcutpoint_hit_claimed": False,
            }

        def t_external_kill_allowed_case() -> None:
            report = _sample_report(fx, ready, preflight_sha)
            item = report["results"][0]
            item.update({"test_id": "E-LOCK-010", "domain": "E", "qa_os_action_tags": [G.EXTERNAL_KILL_TAG]})
            item["actual"]["qa_external_os_process_death_recovery"] = _external_obj()
            schema_errors = oracle.schema_errors(report, evidence_schema, evidence_schema)
            semantic = EV.validate_report(report, preflight_record=ready)
            assert schema_errors == [] and semantic == [], (schema_errors[:5], semantic[:8])
            report2 = copy.deepcopy(report); report2["results"][0].update({"test_id": "D-FS-011", "domain": "D"})
            assert EV.validate_report(report2) == [], EV.validate_report(report2)[:6]
        check("QA-ITEM249-ST-042-EXTERNAL-KILL-TAG-ALLOWED-A-CASES-ONLY-PROCESS-DEATH", t_external_kill_allowed_case)

        def t_external_kill_negatives() -> None:
            base_report = _sample_report(fx, ready, preflight_sha)
            r1 = copy.deepcopy(base_report); r1["results"][0].update({"qa_os_action_tags": [G.EXTERNAL_KILL_TAG]}); r1["results"][0]["actual"]["qa_external_os_process_death_recovery"] = _external_obj()
            assert any("EXTERNAL_PROCESS_DEATH_TAG_FORBIDDEN_FOR_THIS_A_CASE" in e for e in EV.validate_report(r1)), EV.validate_report(r1)[:6]
            r2 = copy.deepcopy(base_report); r2["results"][0].update({"test_id": "A-KEY-009", "domain": "A", "qa_os_action_tags": [G.EXTERNAL_KILL_TAG]}); r2["results"][0]["actual"]["qa_external_os_process_death_recovery"] = _external_obj()
            errs2 = EV.validate_report(r2)
            assert any("B14_RESULT_FORBIDDEN" in e or "EXTERNAL_PROCESS_DEATH_TAG_FORBIDDEN" in e for e in errs2), errs2[:6]
            r3 = copy.deepcopy(base_report); r3["results"][0].update({"test_id": "D-FS-004", "domain": "D", "qa_os_action_tags": [G.EXTERNAL_KILL_TAG]}); r3["results"][0]["actual"]["qa_external_os_process_death_recovery"] = _external_obj()
            errs3 = EV.validate_report(r3)
            assert any("C5_RESULT_FORBIDDEN" in e or "EXTERNAL_PROCESS_DEATH_TAG_FORBIDDEN" in e for e in errs3), errs3[:6]
            r4 = copy.deepcopy(base_report); r4["results"][0].update({"test_id": "E-LOCK-010", "domain": "E", "qa_os_action_tags": [G.EXTERNAL_KILL_TAG]}); r4["results"][0]["actual"]["qa_external_os_process_death_recovery"] = _external_obj(); r4["results"][0]["actual"]["qa_external_os_process_death_recovery"]["b14_simulation_executed"] = True
            assert any("EXTERNAL_KILL_OR_C5_B14_COVERAGE_CLAIM_FORBIDDEN" in e for e in EV.validate_report(r4)), EV.validate_report(r4)[:6]
            r5 = copy.deepcopy(r4); r5["results"][0]["actual"]["qa_external_os_process_death_recovery"].pop("b14_simulation_executed"); r5["results"][0]["evidence"]["detail"] = "Claimed REAL_POWER_LOSS from ordinary process termination"
            assert any("EXTERNAL_KILL_CANNOT_COVER" in e for e in EV.validate_report(r5)), EV.validate_report(r5)[:6]
            r6 = copy.deepcopy(base_report); r6["results"][0]["actual"]["external_os_termination_performed"] = True
            assert any("REQUIRES_QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY_TAG" in e for e in EV.validate_report(r6)), EV.validate_report(r6)[:6]
        check("QA-ITEM249-ST-043-EXTERNAL-KILL-TAG-MISUSE-B14-C5-POWER-ENOSPC-DURABILITY-REJECTED", t_external_kill_negatives)

        def t_recovery_child_exclusions() -> None:
            m1 = copy.deepcopy(manifest_final); m1["runtime_abi"]["import_closure"].append({"module": "adbflow.recovery_child", "source_path": "src/adbflow/recovery_child.py", "sha256": "9" * 64, "role": "INTERNAL_RUNTIME"})
            assert any("PRODUCTION_IMPORT_CLOSURE_CONTAINS_RECOVERY_CHILD" in e for e in RD.validate_manifest(m1)), RD.validate_manifest(m1)[:6]
            m2 = copy.deepcopy(manifest_final); m2["runtime_abi"]["import_closure"][0]["source_path"] = "tests/recovery_child_local_selftest.py"
            assert any("PRODUCTION_IMPORT_CLOSURE_CONTAINS_RECOVERY_CHILD" in e or "LOCAL_EVIDENCE_ONLY_PATH_OVERLAPS" in e for e in RD.validate_manifest(m2)), RD.validate_manifest(m2)[:6]
            m3 = copy.deepcopy(manifest_final); m3["runtime_abi"]["wheel_or_package_inventory"] = [{"path": "dist/adbflow_recovery_child_test.whl", "bytes": 1, "sha256": "8" * 64, "packages": ["recovery_child"]}]
            assert any("PRODUCTION_WHEEL_OR_PACKAGE_INVENTORY" in e for e in RD.validate_manifest(m3)), RD.validate_manifest(m3)[:6]
            m4 = copy.deepcopy(manifest_final); row = copy.deepcopy(m4["runtime_abi"]["public_entries"][0]); row.update({"entry_id": "RECOVERY_CHILD_QA_ENTRY", "entry_api": "adbflow.public.recovery_child.v1", "symbol_or_command": "recovery_child", "signature": "recovery_child(config_root: str, root_context: object)"}); m4["runtime_abi"]["public_entries"].append(row)
            assert any("QA_ENTRY_EXPOSES_RECOVERY_CHILD" in e for e in RD.validate_manifest(m4)), RD.validate_manifest(m4)[:8]
            m5 = copy.deepcopy(manifest_final); m5["injection_boundary"]["local_evidence_only_paths"].append("src/adbflow/__init__.py")
            assert any("LOCAL_EVIDENCE_ONLY_PATH_OVERLAPS_PRODUCTION" in e for e in RD.validate_manifest(m5)), RD.validate_manifest(m5)[:6]
            m6 = copy.deepcopy(manifest_final); m6["injection_boundary"]["candidate_local_selftest_or_restart_is_local_evidence_only"] = False
            assert any("SCHEMA" in e or "INJECTION_OR_EXTERNAL_KILL_BOUNDARY_INVALID" in e for e in RD.validate_manifest(m6)), RD.validate_manifest(m6)[:6]
        check("QA-ITEM249-ST-044-RECOVERY-CHILD-CONFIG-ROOT-PRODUCTION-QA-ENTRY-EXCLUSION", t_recovery_child_exclusions)

        def t_new_extension_waivers_rejected() -> None:
            m = copy.deepcopy(manifest_final); m["unfrozen_extensions"]["satisfied_by_6dea"] = True
            assert any("SCHEMA" in e or "UNFROZEN_EXTENSION" in e for e in RD.validate_manifest(m)), RD.validate_manifest(m)[:6]
            m2 = copy.deepcopy(manifest_final); m2["unfrozen_extensions"]["status"] = "SATISFIED_BY_6DEA"
            assert RD.validate_manifest(m2)
            report = _sample_report(fx, ready, preflight_sha); report["results"][0]["actual"]["extension_waiver_claimed"] = True
            assert any("UNFROZEN_EXTENSION" in e for e in EV.validate_report(report)), EV.validate_report(report)[:8]
            bad = copy.deepcopy(ready); bad["checks"][0]["detail"] = "ROLLBACK_WORDING WAIVED_BY_6DEA"
            assert any("UNFROZEN_EXTENSION" in e for e in RD.validate_preflight_record(bad)), RD.validate_preflight_record(bad)[:8]
        check("QA-ITEM249-ST-045-NEW-EXTENSIONS-CANNOT-BE-CLAIMED-WAIVED-BY-6DEA", t_new_extension_waivers_rejected)

        def expect_manifest_reject(suffix: str, mutate: Callable[[dict], None], expected: str) -> None:
            def inner() -> None:
                candidate = copy.deepcopy(manifest_final); mutate(candidate)
                errors = RD.validate_manifest(candidate)
                assert any(expected in item for item in errors), errors[:10]
            check("QA-ITEM249-ST-" + suffix, inner)

        expect_manifest_reject("046-OLD-CFC-CANDIDATE", lambda m: m["candidate"].update({"commit": RD.OLD_CFC_COMMIT}), "CANDIDATE_USES_REJECTED_OR_OLD_CFC_IDENTITY")
        expect_manifest_reject("047-FROZEN-BINDINGS-DROP", lambda m: m["frozen_blob_bindings"]["bindings"].pop(), "SCHEMA:")
        expect_manifest_reject("048-DELTA-TOUCHES-FROZEN-PATH", lambda m: (m["delta_from_freeze"]["changed_files"].append({"status": "M", "path": "src/adbflow/contract_v2.json", "old_path": None, "old_blob_sha1": "a" * 40, "new_blob_sha1": "b" * 40}), m["delta_from_freeze"].update({"changed_file_count": m["delta_from_freeze"]["changed_file_count"] + 1})), "DELTA_MODIFIES_PROTECTED_FROZEN_OR_QA_PATH")
        expect_manifest_reject("049-WRONG-ARCHIVE-COMMAND", lambda m: m["archives"]["git_zip"].update({"command": "zip -r out.zip ."}), "ARCHIVE_COMMAND_NOT_EXACT")
        expect_manifest_reject("050-MISSING-VIRGIN-ENTRY", lambda m: m["runtime_abi"].update({"protected_entries": [copy.deepcopy(m["runtime_abi"]["public_entries"][0])]}), "ABI_MUST_BIND_EXACT_CONTRACT_VIRGIN_KEY_PROVISIONING_ENTRY")
        expect_manifest_reject("051-INJECTION-BOUNDARY-TRUE", lambda m: m["injection_boundary"].update({"production_env_cli_config_injection": True}), "SCHEMA:")
        expect_manifest_reject("052-CANDIDATE-SUPPLIES-QA-ADAPTER", lambda m: m["abi_stability"].update({"candidate_supplies_qa_adapter_source_or_hash": True}), "SCHEMA:")
        expect_manifest_reject("053-CANDIDATE-QA-PASS-CLAIM", lambda m: m["candidate_self_report"].update({"qa_pass_claimed": True}), "SCHEMA:")
        expect_manifest_reject("054-B-GROUP-ENTRY-EXPOSED", lambda m: m["injection_boundary"].update({"b_group_runtime_entry_exposed": True}), "SCHEMA:")
        expect_manifest_reject("055-MEMBER-ROW-COUNT-MISMATCH", lambda m: m["member_hashes"].update({"row_count": m["member_hashes"]["row_count"] + 1}), "MEMBER_HASHES_ROW_COUNT")
        expect_manifest_reject("056-STAGE2-REF-MISSING-ON-FINAL", lambda m: m.update({"stage2_actor_enrollment_ref": None}), "FINAL_MANIFEST_REQUIRES_STAGE2_ACTOR_ENROLLMENT_REF")
        expect_manifest_reject("057-STAGE1-CLAIMS-STAGE2-ENROLLMENT", lambda m: m.update({"delivery_stage": G.STAGE1_MANIFEST, "delivery_status": G.STAGE1_STATUS}), "STAGE1_TENTATIVE_MANIFEST_CANNOT_CLAIM_STAGE2_ACTOR_ENROLLMENT")

        def t_preflight_tamper_archive() -> None:
            _git_out(fx["clone"], "checkout", "-q", manifest1["candidate"]["branch"])
            raw_path = stage1["artifacts"] / "raw.tar"
            original = raw_path.read_bytes()
            try:
                raw_path.write_bytes(original + b"X")
                try:
                    RD.preflight_manifest(stage1["manifest_path"], fx["clone"], delivery_root=fx["clone"])
                except RD.DeliveryRejected as exc:
                    assert "DELIVERED_ARCHIVE_DISAGREES_WITH_RECONSTRUCTED_BYTES" in str(exc) or "RECONSTRUCTED_ARCHIVE_DISAGREES_WITH_MANIFEST" in str(exc), str(exc)
                else:
                    raise AssertionError("TAMPERED_ARCHIVE_WAS_ACCEPTED")
            finally:
                raw_path.write_bytes(original)
        check("QA-ITEM249-ST-058-PREFLIGHT-REJECTS-TAMPERED-ARCHIVE", t_preflight_tamper_archive)

        def t_preflight_output_path_publication() -> None:
            output_root = fx["clone"].parent / "qa-preflight-output-root"
            output_root.mkdir()
            output_path = output_root / "stage1" / "preflight.json"
            published = RD.preflight_manifest(
                stage1["manifest_path"], fx["clone"], delivery_root=fx["clone"],
                output_path=output_path, output_root=output_root,
            )
            assert published["status"] == "PRELIMINARY_ABI_ONLY"
            assert published["readiness_status"] == "NOT_READY" and published["execution_ready"] is False
            parsed = json.loads(output_path.read_text(encoding="utf-8"))
            assert parsed["preflight_id"] == published["preflight_id"] and parsed["current_a74"] == published["current_a74"]
            assert parsed["current_a74"] == {"PASS": 0, "FAIL": 0, "NOT_RUN": 74, "BLOCKED": 0}
            assert not list(output_path.parent.glob(".preflight.json.*.tmp"))
            try:
                RD.preflight_manifest(
                    stage1["manifest_path"], fx["clone"], delivery_root=fx["clone"],
                    output_path=output_root / "missing-root.json",
                )
            except RD.DeliveryRejected as exc:
                assert "PREFLIGHT_OUTPUT_PATH_REJECTED:OUTPUT_ROOT_REQUIRED" in str(exc)
            else:
                raise AssertionError("OUTPUT_PATH_WITHOUT_EXPLICIT_QA_ROOT_WAS_ACCEPTED")
            protected_overlap = fx["clone"] / "qa-output-must-not-be-created"
            protected_overlap.mkdir()
            try:
                RD.preflight_manifest(
                    stage1["manifest_path"], fx["clone"], delivery_root=fx["clone"],
                    output_path=protected_overlap / "preflight.json", output_root=protected_overlap,
                )
            except RD.DeliveryRejected as exc:
                assert "OUTPUT_ROOT_OVERLAPS_PROTECTED_CANDIDATE_OR_DELIVERY_ROOT" in str(exc)
            else:
                raise AssertionError("OUTPUT_INSIDE_CANDIDATE_OR_DELIVERY_ROOT_WAS_ACCEPTED")
            assert not (protected_overlap / "preflight.json").exists()
        check("QA-ITEM265-ST-059-PREFLIGHT-OUTPUT-SAFE-ATOMIC-QA-ROOT", t_preflight_output_path_publication)

    passed = sum(item["status"] == "PASS" for item in results)
    return {
        "kind": "QA_M7_V21_ITEM249_ITEM250_THREE_STAGE_SELFTEST", "schema_version": "1.0",
        "scope": "HARNESS_SELF_TEST", "recorded_date": "2026-12-30",
        "actor_enrollment_schema_version": "1.1",
        "test_only_fixture_production_gate": "REJECTED",
        "final_ready_control_record_scope": "SYNTHETIC_SCHEMA_VALIDATOR_ONLY_NOT_AN_ACTUAL_QA_PREFLIGHT",
        "product_runtime_pass": False, "runtime_tests_executed": 0, "adapter_written": False,
        "all_93_pass_claimed": False, "full_runtime_gate_satisfied": False,
        "counts": {"PASS": passed, "FAIL": len(results) - passed, "total": len(results)},
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QA-only Item249/250 three-stage delivery/evidence selftest")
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
