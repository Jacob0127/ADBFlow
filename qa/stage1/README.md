# QA Stage 1 fixture workspace

This directory is QA-owned test and documentation code. It does not import or
wrap AdbFlow production modules and never resolves a real adb executable.

## Run the fixture self-proof

From the QA worktree root on the current Windows host:

```powershell
py -3.14 -m qa.stage1.selftest --evidence docs/qa/evidence/stage1-selftest-2026-12-28.json
py -3.14 -m qa.stage1.export_contract_audit --output docs/qa/contract-v1-e0adbd6-audit.md
```

The first command exits 0 only when all QA reference assertions and deliberately
defective mock-candidate checks succeed. It writes counts and fixed diagnostic
codes, never random synthetic values. A PASS is fixture self-proof only.

## Main pieces

- `contract.py`: pinned checker for `frozen_contract_v1.json`, exact global
  parse rejection envelope, per-operation modes/reasons/templates, nested data,
  manual/next closed sets and CLI option types.
- `fixtures.py`: controlled virtual clock, isolated state/lock/intent namespace,
  random redacted sentinels, restricted one-shot SSID input and per-device fake
  state/transport with no real endpoint.
- `locks.py`: exact `adbflow.lock.v1` hashing plus Windows byte-range OS lock;
  no PID ownership files.
- `intents.py`: exact six-field secret-free `armed|dispatched` JSON, atomic write
  and atomic rename to `intent-history`, trusted read-only or explicit local
  resolution audit.
- `artifacts.py`: outward-surface recorder and raw/escaped/terminal-control leak
  scanner. AdbFlow CLI argv, unrelated/read-only subprocess argv and all
  non-input surfaces forbid SSID. The only plaintext-argv exception is the
  single classified bottom-level open-connect `adb ... cmd wifi
  connect-network <ssid> open` target invocation for that same call; restricted
  memory stdin is the other allowed input surface.
- `process_support.py` / `fake_adb.py`: explicit process-level fake executable
  with real pipe timeouts, output cap, kill/reap, hangs, endless output and
  deliberate untrusted raw echo.
- `intent_crash_worker.py`: real child process that atomically arms, dispatches
  through the fake executable, marks `dispatched`, then waits for a parent hard
  kill. The pending intent survives and a later read-only recover proves closure.
- `mock_candidate.py`: QA-owned reference and observation model. It is used only
  for fixture self-proof and defect mutation sensitivity.
- `candidate_adapter.py`: fail-closed wiring gate for a future frozen candidate.
  It requires the coordinator's SHA and a documented public test composition
  seam. Ambient PATH/cwd/env/--adb selection is rejected.
- `candidate_g1.py`: independent runner used for immutable e0 and final ee5e2ae archives. It
  implements QA-owned Clock/Transport and invokes candidate public
  `AdbFlowService`/`CLIContext`/`run_cli`/`SubprocessAdbTransport` seams. It
  never imports developer tests/helpers or production adb.
- `e0_process_probe.py`: QA-owned Python process used with the explicit
  `SubprocessAdbTransport(program=..., leading_args=...)` test seam.
- `g2_readonly.py`: authorization-gated real-device read-only runner. It has
  no write/connect/auth-mutation/manual-completion code path, keeps the current
  raw serial only in process memory, gates on cmf-g2 expiry/actions, runs only
  approved read-only actions, validates every envelope with e0 checker and
  confirms pending empty, inventory visible and lock released before returning.
- `g2_api36_readonly.py`: authorization-gated API36/M3-exclusion runner. It
  matches only the alldocube-g2 mask from current fixed host inventory, keeps
  both raw serials in process memory, passes only the target serial to approved
  read-only CLI actions, never locks/probes M3, and verifies manual waiting,
  recover-no-pending, e0 envelope closure and window release.

## Candidate wiring status

The latest immutable candidate 1df61a0 was extracted from the git object database
with `git -c core.autocrlf=false archive` into gitignored
`artifacts/candidate-1df61a0`. QA used the candidate's public explicit
constructor/CLI seams with QA-owned transport/clock/process probe. Independent
result: **66/66 checks, fail0, F01-F17 PASS, API29 3/3, API37 9/9, G1 SIGN**
at the fake/interface/CLI layer. Earlier e0 failed and ee5 signed evidence remain
as history. Developer unit tests remain background only and were not rerun as
QA evidence.

The 1df G1 result remains **SIGN**; docs-only 861baff has identical runtime,
contract, README, certified matrix and seams. The separate API36 authorized
read-only window at 861baff passed 11/11 envelopes and six target actions:
check/google.guide/wifi.status safely BLOCKED UNVERIFIED_COMBO, Google/manual
waiting legal, recover NO_PENDING_INTENT legal. Target mask was unique; M3 was
listed only by host inventory and excluded from all target argv/auth/lock/probe.
Window release UTC was 2026-12-28T14:09:59Z. Positive resources remain NOT_RUN
and G2 release is still No-Go. See
`docs/qa/stage1-independent-g2-api36-readonly-861baff.md`.
