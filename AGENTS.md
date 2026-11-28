# WebDashboard Agent Operating Guide

This file defines always-on, repository-level instructions for AI agents in this workspace.

## 1) Scope and priority
- Applies to all tasks in this repository.
- Keep changes minimal, reversible, and aligned with existing file structure.
- Prefer fixing root cause over surface patching.

## 1.1) Canonical branch policy
- `main` is the repository's single working and integration branch.
- Start every implementation, review, verification, commit, and push from the local `main` checkout.
- Keep code changes, tests, and release evidence on `main`; do not create or switch to feature branches, PR branches, or worktrees for repository work.
- Parallel workers may perform independent read-only research, review, or verification only. The primary agent reconciles their reports and applies code changes sequentially on `main`.
- Before committing or pushing, verify `git branch --show-current` is `main` and preserve unrelated user changes; stage only files in the active task.
- If a hosting rule mandates a pull request, treat the temporary transport ref as a platform constraint, return the canonical checkout to `main`, and remove the temporary ref after integration when safe.

## 1.2) Active platform scope
- The active mobile product scope is native iOS telemetry and CarPlay.
- Android implementation, integration, build, device validation, UI, and background execution are deferred and out of scope until the user explicitly reactivates Android.
- Existing Android source, generated folders, and Android-related documentation may remain for reference, but they are not acceptance criteria or release evidence and must not be modified, deleted, or promoted as completed work while Android is deferred.
- Prioritize iPhone physical-device validation, Core Location, BLE/ELM327 transport, durable recording, and entitlement-gated CarPlay behavior. Report CarPlay entitlement or simulator limitations explicitly.

## 2) Current project workflow (observed)
- Main CI entry: `.github/workflows/smoke.yml`
  - Runs on `pull_request` and `push` to `main`.
  - Uses concurrency guard: `${{ github.workflow }}-${{ github.ref }}` with cancel-in-progress.
  - Uses matrix (`server`, `client`, `mobile`) and delegates to reusable workflow.
- Reusable CI: `.github/workflows/reusable-smoke.yml`
  - Validates runtime input (`server|client|mobile`).
  - `server`: Python setup, dependencies, `py_compile` smoke check.
  - `client`: verifies key runtime files exist.
  - `mobile`: verifies RN scaffold files + `validate-mobile-scaffold.js`.
- The `mobile` matrix job is legacy/shared scaffold validation only; it is not Android acceptance evidence while Android is deferred.

## 3) Session continuity rules (official behavior aligned)
- New session is independent by default (no automatic carry-over).
- To continue context across sessions, use handoff/delegation flows.
- Prefer explicit checkpoints in prompts:
  - objective
  - scope/in-scope/out-of-scope
  - acceptance criteria
  - target files

## 4) Local execution policy: subagents + parallelism
- Use subagents only when they provide an independent read-only research, review, or verification result.
- For multi-track tasks, split only read-only work into parallel sub-tasks when safe:
  - research/analysis
  - verification
- Keep each sub-task output concise and reconcile results in the primary `main` checkout.
- Apply implementation changes sequentially on `main`; do not give workers a writable branch or worktree.
- Do not run destructive commands in parallel.
- Parallel execution in this repository does **not** require extra project config.
  - Local agent parallelism is runtime/orchestrator capability.
  - CI parallelism is already configured via matrix in `.github/workflows/smoke.yml`.

## 5) Pro plan-safe operating mode
- If third-party *agent type* is unavailable, continue with built-in types (Local/Background/Cloud).
- Model selection may still use available Codex/Claude models from model picker.
- Do not block workflow waiting for third-party agent visibility.

## 6) Practical runbook for this repository
- Planning: create 2~4 concrete steps before edits for non-trivial work.
- Implementation: smallest viable patch first.
- Validation order:
  1. changed-file sanity check
  2. smoke workflow parity checks (server/client/mobile expectations)
  3. status summary with risks and next action

## 7) Editing conventions
- Do not reformat unrelated files.
- Do not rename files or symbols unless required.
- Keep public behavior stable unless request explicitly changes behavior.
- Avoid adding dependencies unless justified.
- External provenance: document the original URL, author, license, asset or source identifier, and modifications for each imported asset or code reference. For iOS artwork, use [the asset ledger](docs/third-party-ios-assets.md); commit the provenance with the verified change.

## 8) Reporting format
- Report with: what changed / why / verification / remaining risk.
- If blocked by plan/policy/permission, provide exact unblock step.

## 9) Canonical AGENTS.md (single source of truth)
- Canonical instruction file is repository-root `AGENTS.md` only.
- Do not create additional `AGENTS.md` files in subfolders.
- VSCode workspace and Codex extension sessions must point to the same repository root so both read this single file.
- If using multi-root workspace, include this same folder path (not a copied folder) to avoid instruction drift.

## 9.5) Standing Execution Authorization
- Treat routine, in-scope execution as pre-approved until the active user goal is achieved; do not ask for repeated confirmation before inspection, scoped edits, dependency installation, bounded builds/tests, simulator/browser validation, commits, or pushes to the verified project remote.
- Continue automatically to the next in-scope step after each verified result and report the evidence instead of requesting an approval checkpoint.
- Keep human handoff for passwords, MFA/OTP, passkeys, recovery codes, secret/token entry, paid actions, ambiguous destructive targets, irreversible production changes, and platform-mandated confirmations.
- This authorization does not permit guessing credentials, widening scope, deleting user data, or claiming completion without the required test and runtime evidence.

## 10) Standard execution workflow (always use this unless explicitly overridden)
1. Intake lock:
   - Restate objective, in-scope/out-of-scope, acceptance criteria.
   - Confirm target files and risk boundaries.
2. Plan:
   - Define 2~4 concrete steps and dependency order.
   - Split into parallel tracks only when tasks are independent.
3. Serial implementation on `main`:
   - Confirm `git branch --show-current` returns `main` before editing.
   - Apply the smallest viable patch directly in the canonical checkout.
   - Use parallel workers only for read-only reports; the primary agent owns all writes and integration.
4. Review and verification gate (per track):
   - Changed-file sanity check.
   - Repository parity checks:
     - `python3 scripts/validate_platform_docs.py`
     - `mobile` tests when touched: `npm test -- --runInBand --silent`
     - `server` Python sanity when touched: compile/import smoke.
     - iOS changes: run the applicable Swift/Xcode build or test and record physical-device or simulator evidence separately.
     - CarPlay changes: verify the applicable simulator/template/entitlement boundary; do not substitute Android checks.
     - Contract/schema consistency check against existing runtime/log formats.
5. Integration:
   - Commit verified changes directly on `main` in explicit dependency order (lowest-risk/foundation first).
   - After each commit: verify local `main` and `origin/main` are synchronized and re-check the next change for drift.
6. Finalization:
   - Verify `main` clean and synced with remote.
   - Clean temporary worktrees/branches.
   - Close or update related issues with actual merge references.

### Verification Continuity

- For iPhone, Simulator, CarPlay, and OBD benchmark work, follow the [verification runbook](docs/ios-verification-runbook.md) to resume a checkpoint, choose the evidence path, and decide whether a retry is warranted.
- Reuse evidence only when its source/build, target, fixture and behavior match the current claim. Poll the recorded handle of a live run instead of starting another.
- A terminal failure gets a retry only after a specific hypothesis and changed condition. After a second unexpected failure at the same boundary, stop that path and record the evidence and next discriminating check; keep independent in-scope work moving.

### Local Simulator Budget

- Allow at most one booted Simulator or runtime process on the Mac across tasks, including test clones. Before reusing a Simulator for install or XCTest, run `python3 scripts/verify_local_simulator.py`; recheck with `--expected-udid` after the run starts and at cleanup. A blocked or mismatched result is not boot authorization. Before an authorized boot, inspect both the booted-device and runtime-process counts and confirm both are zero.
- Reuse the exact booted device when safe. To switch devices, stop only the authorized or owned run, shut down its device, and confirm shutdown before booting the replacement. Preserve someone else's active Simulator and wait for a handoff instead of booting a second.
- Disable parallel Simulator testing and cloning. Recheck the count after the test starts and at cleanup; if it exceeds one, stop the owned work and shut down the owned excess device. This local resource limit does not lower hosted CI gates.

## 10.1) Mandatory direct screenshot inspection for UI verification

- UI portions of functional verification require screenshots of the relevant screens and states and direct inspection of their actual pixels by the verifying agent. Open every screenshot cited as visual verification evidence with an image-viewing tool.
- For program execution verification, activate the exact target application/window in front, confirm it is not minimized or obscured, then capture the actual running screen and directly open the image to inspect the frontmost target and any error dialogs or permission prompts. Coordinate foreground changes and captures with other workers sharing the Mac; do not approve or dismiss prompts merely to verify them.
- Record capture time, target app/device, source commit or known build, inspected screen and observed dialogs. Process presence, exit codes and installation receipts alone cannot replace this visual execution check.
- If the target screen cannot be captured or its pixels cannot be inspected, mark that step unverified and do not report execution verification complete. Keep sensitive originals local and prepare separate synthetic or redacted copies for sharing.
- Immediately after launch and whenever readiness takes longer than expected, coordinate access to the shared screen, bring the exact target window forward, capture it and directly inspect its pixels. Respect the current screen owner; a blocked foreground/capture step must be reported instead of treating the target as ready.
- On an error or crash popup, stop normal readiness waiting and identical retries. First correlate the exact wording, capture time and process with the original error/crash records; do not terminate another task that is still running.
- If the state and evidence have not changed, do not repeat commands or continue long debugging loops. Report the existing evidence and the next action that can distinguish causes.
- Before UI actions or polling, define the expected state change and explicit stop/report conditions. Failed capture or screen access is an unverified-screen blocker; never assume normal execution from a process, exit code or elapsed wait.
- Do not approve or dismiss system prompts, expand security permissions, or claim continuous screen monitoring as part of verification.
- In scoped macOS diagnostics, `python3 scripts/diagnostic_popup_guard.py --subject SpringBoard --subject Telemetry` performs one bounded read-only window-metadata check. Exit 2 pauses readiness/retries for pixel and original-log review; exit 0 is metadata clearance only. An existing owned wait may call the guard at bounded checkpoints, without a daemon, foreground changes, prompt handling or new permissions. Manual screenshot inspection remains required; this guard does not change CI timeouts or prove app readiness.
- Inspect expected content/state, readability, clipping/overlap, navigation/controls and relevant viewport, orientation and text-size variants. Record source commit/build, capture environment, screenshot links, findings and limitations using [the UI visual review record](docs/ui-visual-review.md).
- Generated screenshots, existing files, automated tests and accessibility assertions alone do not satisfy this gate. Track automated functional results, directly inspected visual results and physical-device evidence separately.
- Mark unopened screenshots, blocked/inaccessible evidence and uninspected physical-device UI as distinct unverified items. Report completion only for the directly inspected scope.
- Provide shareable core screenshots and the review record to the parent/primary agent. Before notifying the user that UI verification is complete, that agent must directly open the core evidence and reconcile the findings; a worker summary alone is insufficient.
- Preserve source/capture provenance and earlier evidence. Share synthetic or appropriately redacted captures; keep private vehicle/device evidence local unless sharing is explicitly authorized.
- This gate does not reopen a paused installation or authorize interaction with another task's device, Simulator or UI. Record the blocked verification scope when current permissions prevent capture or review.

## 11) Copilot CLI orchestration policy
- Copilot CLI is an allowed read-only worker for this repository.
- Default non-interactive execution pattern:
  - `copilot -p "<task>" --allow-all-tools --allow-all-paths --allow-all-urls --no-ask-user --silent`
- Do not give Copilot CLI a writable worktree or branch. It may inspect, research, review, or verify and return a report; the primary agent applies any accepted change directly on `main`.
- If GitHub assignee mapping for `Copilot` is unavailable, do not block:
  - create/update issue + comment mention, then proceed with local Copilot CLI execution.
- Human/primary agent remains responsible for final code review, fixes, and merge decisions.

## 12) PR merge gate checklist (must pass before merge)
- This gate applies only when a hosting rule mandates a pull request; normal work is committed directly on `main`.
- PR is not draft.
- Required `smoke` checks are green (`server`, `client`, `mobile`).
- No unresolved conflicts with current `main`.
- Any discovered functional/schema mismatch is fixed in-PR before merge.
- Post-merge local sync and quick regression check completed.
