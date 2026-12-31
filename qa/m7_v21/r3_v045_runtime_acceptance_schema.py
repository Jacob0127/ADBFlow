"""QA-only closed schema validator for future v0.4.5 runtime acceptance evidence."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from qa.m7_v21 import r3_v045_runtime_acceptance_oracle as O

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "qa/m7_v21/r3_v045_runtime_acceptance.schema.json"
TEMPLATE_PATH = ROOT / "qa/m7_v21/r3_v045_runtime_acceptance.template.json"


def load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


class SchemaEvaluator:
    def __init__(self, bundle: dict[str, Any]):
        self.bundle = bundle

    @staticmethod
    def _same(a: Any, b: Any) -> bool:
        return type(a) is type(b) and a == b

    @staticmethod
    def _typed(v: Any, name: str) -> bool:
        return {
            "object": type(v) is dict, "array": type(v) is list, "string": type(v) is str,
            "integer": type(v) is int, "number": type(v) in (int, float),
            "boolean": type(v) is bool, "null": v is None,
        }.get(name, False)

    def _resolve(self, ref: str) -> dict[str, Any]:
        if not ref.startswith("#/"):
            raise KeyError(ref)
        cur: Any = self.bundle
        for part in ref[2:].split("/"):
            cur = cur[part.replace("~1", "/").replace("~0", "~")]
        return cur

    def _eval(self, value: Any, schema: dict[str, Any], path: str, errors: list[str]) -> None:
        if schema is True:
            return
        if schema is False:
            errors.append(path + ": false schema")
            return
        if "$ref" in schema:
            self._eval(value, self._resolve(schema["$ref"]), path, errors)
        if "type" in schema:
            names = schema["type"] if type(schema["type"]) is list else [schema["type"]]
            if not any(self._typed(value, n) for n in names):
                errors.append(path + ": type")
                return
        if "const" in schema and not self._same(value, schema["const"]):
            errors.append(path + ": const")
        if "enum" in schema and not any(self._same(value, x) for x in schema["enum"]):
            errors.append(path + ": enum")
        if type(value) is str:
            if "minLength" in schema and len(value) < schema["minLength"]:
                errors.append(path + ": minLength")
            if "maxLength" in schema and len(value) > schema["maxLength"]:
                errors.append(path + ": maxLength")
            if "pattern" in schema and re.search(schema["pattern"], value) is None:
                errors.append(path + ": pattern")
        if type(value) is int:
            if "minimum" in schema and value < schema["minimum"]:
                errors.append(path + ": minimum")
            if "maximum" in schema and value > schema["maximum"]:
                errors.append(path + ": maximum")
        if type(value) is list:
            if "minItems" in schema and len(value) < schema["minItems"]:
                errors.append(path + ": minItems")
            if "maxItems" in schema and len(value) > schema["maxItems"]:
                errors.append(path + ": maxItems")
            if schema.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in value}) != len(value):
                errors.append(path + ": uniqueItems")
            if "items" in schema:
                for i, item in enumerate(value):
                    self._eval(item, schema["items"], f"{path}[{i}]", errors)
        if type(value) is dict:
            props = schema.get("properties", {})
            for key in schema.get("required", []):
                if key not in value:
                    errors.append(path + ": missing " + key)
            for key, item in value.items():
                if key in props:
                    self._eval(item, props[key], path + "." + key, errors)
                elif schema.get("additionalProperties") is False:
                    errors.append(path + ": extra " + key)
                elif type(schema.get("additionalProperties")) is dict:
                    self._eval(item, schema["additionalProperties"], path + "." + key, errors)

    def validate(self, value: Any) -> list[str]:
        errors: list[str] = []
        self._eval(value, self.bundle, "$", errors)
        return sorted(set(errors))


def _contains_placeholder(value: Any) -> list[str]:
    hits: list[str] = []
    if type(value) is dict:
        for k, v in value.items():
            hits += _contains_placeholder(v)
            if "REPLACE_WITH" in str(k):
                hits.append(str(k))
    elif type(value) is list:
        for v in value:
            hits += _contains_placeholder(v)
    elif type(value) is str and ("REPLACE_WITH" in value or value == "TEMPLATE-NOT-EVIDENCE"):
        hits.append(value)
    return hits


def validate_acceptance_evidence(record: object, *, require_submission: bool = True) -> list[str]:
    bundle = load_schema()
    errors = SchemaEvaluator(bundle).validate(record)
    if type(record) is not dict:
        return errors + ["ACCEPTANCE_EVIDENCE_NOT_OBJECT"]
    if require_submission:
        if record.get("template_not_evidence") is not False:
            errors.append("TEMPLATE_NOT_EVIDENCE")
        if _contains_placeholder(record):
            errors.append("PLACEHOLDER_TOKEN_FORBIDDEN_IN_SUBMISSION")
    errors += O.exact_frozen_norm_errors(record.get("frozen_norm"))
    errors += O.directive_binding_errors(record.get("runtime_implementation_directive"))
    abi = record.get("abi_boundary")
    if type(abi) is not dict:
        errors.append("ABI_BOUNDARY_NOT_OBJECT")
    else:
        loader_ok = (
            abi.get("zero_arg_compiled_deployment_loader") is True
            and abi.get("no_caller_override_or_monkeypatch") is True
            and abi.get("no_fake_provider_or_synthetic_signer_in_production") is True
        )
        abi_model = dict(abi)
        abi_model["compiled_deployment_loader"] = {
            "name": O.ZERO_ARG_LOADER_NAME if loader_ok else "invalid_loader",
            "parameters": [] if abi.get("zero_arg_compiled_deployment_loader") is True else ["caller_override"],
            "caller_overrides": [] if abi.get("no_caller_override_or_monkeypatch") is True else ["caller_override"],
            "compiled_pin_source": abi.get("compiled_pin_source"),
            "fallback_to_synthetic": abi.get("production_fallback_to_synthetic"),
        }
        errors += O.abi_boundary_errors(abi_model)
        for entry in abi.get("protected_entries", []):
            errors += O.protected_business_input_errors({"intent_id": "00000000-0000-4000-8000-000000000001", **{k: True for k in entry.get("caller_inputs", []) if k != "intent_id"}})
            for key in entry.get("caller_inputs", []):
                if key in O.PROTECTED_CALLER_FORBIDDEN_KEYS:
                    errors.append("PROTECTED_ENTRY_FORBIDDEN_CALLER_INPUT:" + str(key))
    scope = record.get("test_only_scope", {})
    if scope.get("scope") != O.EVIDENCE_SCOPE or scope.get("evidence_label") != "LOCAL_EVIDENCE_ONLY":
        errors.append("TEST_ONLY_SCOPE_OR_LABEL_INVALID")
    if any(scope.get(k) is not True for k in ("synthetic_fixtures_only", "test_only_label_present")):
        errors.append("SYNTHETIC_TEST_ONLY_FLAGS_INCOMPLETE")
    if any(scope.get(k) is not False for k in ("real_crypto_used", "real_key_material_used", "production_enrollment_performed", "runtime_execution_performed", "a74_executed", "b_or_c_executed", "seams_executed", "network_or_remote_resource_used")):
        errors.append("SYNTHETIC_SCOPE_CLAIMS_REAL_EXECUTION")
    results = record.get("validation_results", {})
    if results.get("runner_rc") != 0 or results.get("vectors_failed") != 0:
        errors.append("VECTOR_RESULTS_NOT_GREEN_LOCAL_ONLY")
    if results.get("vectors_passed") != results.get("vectors_total") or results.get("matrix_passed") != results.get("matrix_total"):
        errors.append("VECTOR_OR_MATRIX_COUNT_MISMATCH")
    if any(results.get(k, 0) < 1 for k in ("vectors_total", "assertions", "groups", "matrix_total", "negative_cases_executed", "tamper_checks_passed")):
        errors.append("EMPTY_OR_MISSING_TEST_RESULTS")
    if results.get("groups", 0) > results.get("vectors_total", 0):
        errors.append("GROUPS_EXCEED_VECTORS")
    if results.get("frozen_schema_sha256") != O.FROZEN_NORM["schema_sha256"]:
        errors.append("FROZEN_SCHEMA_BINDING_MISMATCH")
    for path, expected in ((("real_resource_checks"), "NOT_RUN_UNVERIFIED"),):
        checks = record.get(path, {})
        if set(checks) != set([
            "real_cng_tpm_provider_custody", "real_rsa_oaep_aes_gcm", "real_windows_acl_reparse_ads",
            "real_durability_fsync_physical_volume", "owner_offline_ceremony", "production_enrollment",
            "runtime_execution", "a74_b_c_seams", "real_product_device_certification",
        ]):
            errors.append("REAL_RESOURCE_CHECK_SET_INVALID")
        for key, row in checks.items():
            if type(row) is not dict or row.get("status") != expected or row.get("proof_claimed") is not False:
                errors.append("REAL_RESOURCE_MUST_REMAIN_NOT_RUN_UNVERIFIED:" + key)
    claims = record.get("claims", {})
    if any(value is not False for value in claims.values()):
        errors.append("FORBIDDEN_PASS_OR_AUTHORITY_CLAIM")
    current = record.get("current_boundaries", {})
    if current.get("untested_non_a") != 19 or current.get("total_93") != {"PASS": 0, "NOT_RUN": 88, "BLOCKED": 5}:
        errors.append("CURRENT_COUNT_BOUNDARY_CHANGED")
    if current.get("formal_independent_qa_signoff") != "PENDING_NOT_SIGNED":
        errors.append("INDEPENDENT_QA_SIGNOFF_MUST_REMAIN_PENDING_NOT_SIGNED")
    if record.get("evidence_self_hash_embedded") is not False:
        errors.append("EVIDENCE_SELF_HASH_EMBEDDED_FORBIDDEN")
    if record.get("not_for_runtime_authorization") is not True:
        errors.append("EVIDENCE_NOT_FOR_RUNTIME_AUTHORIZATION_CONST_REQUIRED")
    return sorted(set(errors))


def acceptance_summary(record: dict[str, Any]) -> dict[str, Any]:
    errors = validate_acceptance_evidence(record, require_submission=True)
    return {
        "valid": not errors,
        "errors": errors,
        "template_not_evidence": record.get("template_not_evidence") if type(record) is dict else None,
        "evidence_status": record.get("evidence_status") if type(record) is dict else None,
    }


__all__ = ["ROOT", "SCHEMA_PATH", "TEMPLATE_PATH", "SchemaEvaluator", "load_schema", "validate_acceptance_evidence", "acceptance_summary"]
