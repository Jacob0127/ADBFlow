# QA Stage 1 fixture workspace

This directory is QA-owned test and documentation code. It does not import or
wrap AdbFlow production modules and never resolves a real adb executable.

## Run the fixture self-proof

From the QA worktree root on the current Windows host:

```powershell
py -3.14 -m qa.stage1.selftest --evidence docs/qa/evidence/stage1-selftest-2026-12-28.json
py -3.14 -m qa.stage1.export_contract_audit --output docs/qa/contract-v1-f526ca8-audit.md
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

## Candidate wiring status

No implementation candidate SHA or public fake-ADB seam has been supplied.
Consequently black-box candidate execution is **NOT_RUN**. QA will not infer a
CLI switch or alter product code. Once the coordinator supplies the fixed SHA and
public composition-root API, QA maps the manifest fields in
`candidate_adapter.py`, runs the same frozen checker and F01–F17 assertions,
and treats all existing mock-candidate PASS lines solely as fixture background.

The real-device layer remains **NOT_RUN**. Current authorized connectable devices
are 0; no real adb command was executed while building or running this fixture.
