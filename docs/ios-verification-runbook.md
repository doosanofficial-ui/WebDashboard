# iPhone Verification Runbook

Use this procedure for iPhone UI, Simulator, CarPlay, and OBD benchmark
slices. The operating and approval boundaries remain in [AGENTS.md](../AGENTS.md).
This runbook does not replace the final Help, device, hardware, CarPlay,
accessibility, or release gates.

1. **Resume the checkpoint.** Record one acceptance criterion, the base
   SHA, exact app identity, target device or Simulator, fixture, and current
   result. Check the existing [benchmark log](reports/iphone-obd-mirroring-adoption-2026-11-27.md)
   and [visual record](ui-visual-review.md) before new capture. Reuse evidence
   for the same claim only when its applicable identity and inputs still
   match. A final release gate requires evidence for the actual release.
2. **Choose one evidence path.** Read source and run the smallest relevant
   unit or XCTest first for a known local regression. Use agent-desktop
   for Mac UI and the available iPhone Mirroring window. Directly open
   the captured screen and confirm the expected state after acting. A
   disconnected, in-use, or permission screen is not app evidence. Use
   Craft Anything for gaps in an authorized reference flow, REA for
   uncertain artifact or runtime identity, and OBDb for signal-definition
   provenance when it applies. Run both inspection tools only when they
   answer distinct questions.
3. **Run once and preserve the handle.** For local Simulator reuse, use
   `python3 scripts/verify_local_simulator.py` and retain the admitted
   UDID. Use that exact destination, disable parallel tests and clones,
   and recheck with `--expected-udid` after starting and at cleanup. Use
   a separate test app and synthetic data when the original app or its
   data must remain intact. Hosted runners that create and boot a new
   Simulator are not local reuse commands. A zero-test success is unverified.
4. **Decide from the outcome.** Poll a still-live PID, session, or job;
   an observation timeout is not a failed run. After a terminal failure,
   preserve the exact failure and choose a distinguishing check or a
   materially changed test condition before retrying. After a second
   unexpected failure at the same boundary, stop that path until there
   is new evidence or a human/external action. Planned red/green tests
   are not unexpected retries. If the physical path is unavailable,
   proceed with independent local evidence and mark the physical gate
   unverified. Never treat a Simulator result as physical evidence.

Keep a short handoff in the existing task record rather than starting a
new investigation note each turn:

```text
Slice / acceptance:
Source SHA / app version+build / artifact digest where available:
Target / fixture:
Run handle or terminal exit / evidence:
Result: PASS | FAIL | BLOCKED | NOT TESTED
Changed condition since the last attempt:
Next automatic action / next human action:
```

Keep vehicle identifiers, account details and private captures local.
Publish only work-related synthetic or appropriately redacted evidence.
