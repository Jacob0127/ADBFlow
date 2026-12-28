# AdbFlow independent contract/envelope verifier

This directory contains an offline, synthetic P0 verifier for AdbFlow. The
runner imports the requested candidate worktree and injects fake transport,
fixed clocks, cancellation, temporary state roots, and storage faults. It does
not compose the production ADB transport and does not invoke ADB, a device,
Wi-Fi, Google, credentials, or a network service.

The committed baseline in baseline/1df61a0/ targets
1df61a00bd4ba8eb54853603d59335c385a6016a (H_base). H_base is the
architect-approved D-QA-G2-01 verification candidate, not production H0 and
not a release approval.

## Reproducible run

Run from the root of this owned worktree. The output directory must resolve
outside the candidate worktree; the runner refuses an in-repository --out.

    $candidate = (Resolve-Path .).Path
    $candidateSha = "1df61a00bd4ba8eb54853603d59335c385a6016a"
    $evidenceOut = Join-Path $env:TEMP ("adbflow-contract-envelope-" + [guid]::NewGuid().ToString("N"))
    py -3.14 verification/contract_envelope/verify.py --repo $candidate --out $evidenceOut --candidate-sha $candidateSha
    $runnerRc = $LASTEXITCODE
    Get-Content (Join-Path $evidenceOut "conclusion.txt")
    Get-FileHash (Join-Path $evidenceOut "report.json"), (Join-Path $evidenceOut "manifest.json") -Algorithm SHA256
    Write-Output "runner_rc=$runnerRc"

On the fixed 1df baseline, the expected process result is runner_rc=1: all
13 verifier self-tests pass, while 29 executed target cases record known unsafe
behavior. A run on a later authorized SHA exits 0 only when every verifier
self-test and every target safety assertion passes. An output inside the
candidate tree is rejected before any report is written.

--candidate-sha names the immutable candidate being evaluated. It is needed
for the fixed baseline because this owned branch has local verifier-only
commits after 1df. The runner records both candidate_commit and worktree_head
and refuses to run if src, tests, or pyproject.toml differs from the declared
candidate commit. On a separate candidate worktree at its real HEAD, the
option can be omitted and defaults to HEAD.

The runner writes only three artifacts below --out:

- report.json: machine-readable candidate metadata, fixture bundle hash,
  matrix, assertions, failures, self-tests, hashes, and traceability.
- conclusion.txt: one-line conclusion.
- manifest.json: SHA-256 bindings for the runner, contract, fixture bundle,
  report, and conclusion.

The same report JSON is written to stdout and the conclusion to stderr. A
top-level runner failure emits only a fixed error class and does not echo an
exception body.

## Matrix semantics

Each row has an executed case_id, the preserved source label (B1 through
B4, M2, M3, D-QA-G2-01, R8, or R9), a requirement, individual assertions,
and notes that retain fixed observations such as reason code, exit, dispatch
bit, device presence, pending phase, and call count.

- PASS means the verifier executed the case and every assertion for that case
  passed.
- KNOWN_FAILURE means the assertion ran and found behavior that violates a
  required safety invariant. Production is not patched to turn it green.
- ERROR means a verifier harness path raised before its assertion could be
  completed. The report retains the exception type only.

There is no skipped or assumed pass. A PASS in a redaction case proves only
the listed synthetic surface was scanned. A PASS in a self-test proves the
listed mutation was actually constructed and rejected. D-QA-G2-01 cases are
new synthetic executions against 1df; the historical c482 finding is cited
from retained repository evidence and was not rerun against c482.

The report separates closed-schema checks from unknown-observation semantics.
This prevents one verified=false defect from being counted as a second
malformed-schema defect. The strict validator used by self-tests still
requires verified=null for VERIFY_UNAVAILABLE, READ_TIMEOUT, and
OUTCOME_UNKNOWN.

## Matrix coverage

| Source label | Scope in this runner | Baseline result on 1df |
|---|---|---:|
| B1 | Contract snapshot, five exits, all 14 operations plus global parse envelope, whitelist/state/error/exit consistency | PASS |
| B2 | Empty, invalid-encoding, truncated, non-parseable, oversized, timeout, package/network/account/identity observations, plus initiated-write timeout control | 14 known failures, 2 controls pass |
| B3 | Closed fields/types/enums/nullability/templates, fail-closed outputs, parse/runtime consistency, deterministic timeout and pre/post-dispatch cancel, fixed runtime exception template | PASS |
| B4 | Initiated-write faults in mark_dispatched, rejection/verified archival, and lock release; controls for timeout/adapter exception | 5 known failures, 2 controls pass |
| M2 | Local intent.dispose with active auth plus offline poison; expired auth plus no transport; revoked auth plus no transport | 2 known failures, 1 offline-active control passes |
| M3 | Trust failure for inventory, auth.register, check, status, connect apply, manual completed, recover pending, Google guide and completed verify; dry-run bypass control | 8 known failures, 2 controls pass |
| D-QA-G2-01 | API 37 synthetic wifi.status and google.guide, with check control | PASS on 1df |
| R8 | Synthetic raw serial/SSID/MAC/IP/account/password/token/cookie/control/exception/oversize surfaces and generated artifacts | PASS |
| R9 | Actual invalid-reason, invalid-exit, extra/missing-field, inferred verified, write rollback, pending loss, and leak mutations | PASS (13/13) |

M1 is retained in traceability but has no invented matrix meaning: the task
names the original case ID without defining its scope, and neither the
candidate tree nor the dispatched mailbox contains the verbatim c482/ee5
review Items 100-104. The runner therefore reports M1 as a traceability gap
rather than assigning it R8 or another task requirement.

## Redaction and synthetic boundaries

All identifiers in fixtures are synthetic sentinels. The runner stores only
SHA-256 fingerprints for sentinel categories in its report. Fake writes are
counters; transport argument text is not logged. The only IPv4 and MAC values
used by fake Wi-Fi text are RFC 5737 and locally administered test values and
do not appear in artifacts.

Temporary candidate state roots are created outside the repository and removed
after each harness. Candidate authorization state necessarily contains its
synthetic serial internally; that state is not part of the report. Candidate
SecureStateRoot may run the local Windows ACL helper against its temporary
root. Git is invoked locally for read-only commit/status evidence. Neither is
an ADB or network call. The runner never calls candidate production_context,
build_production_service, or production_transport.

## Baseline provenance and limits

The retained historical docs establish that c482/ee5 was red for D-QA-G2-01:
wifi.status and google.guide emitted UNSUPPORTED_OS, outside their operation
whitelists. The 1df source maps the out-of-range identity endpoint to
UNVERIFIED_COMBO; the synthetic D-QA cases reproduce that source path and
record it as now green. ee5's D-QA-G1-01/F06 unknown post-write outcome and
D-QA-G1-02/F17 empty Google guide data are likewise checked by controls.

The baseline report records exact contract, runner, fixture, runtime source,
report, and conclusion hashes, the candidate SHA, and worktree status. The
frozen contract hash is calculated from git show HEAD:src/adbflow/contract_v1.json
(LF object bytes, SHA-256
3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e).
The report also records the checked-out contract bytes hash so CRLF checkout
normalization is visible rather than confused with contract drift.

P0-new-SHA evidence remains waiting until a new authorized SHA is supplied.
Re-run the same command with --repo pointing to that fixed worktree and a
fresh external --out and --candidate-sha naming that fixed SHA; do not edit
production to obtain a green run.
