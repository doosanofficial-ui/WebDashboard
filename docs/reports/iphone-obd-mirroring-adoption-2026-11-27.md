# iPhone OBD Benchmark and Adoption

Base: local and remote `main` at `62d2ff2`. The installed TestFlight
build is `0.22.5 (21)`. Candidate validations include existing local
changes; they do not establish that all of those changes are in GitHub
or the released app. The prior [four-app benchmark](four-app-benchmark-observed-2026-09-30.md)
remains useful for older versions, not a substitute for new observations.

## Live Inventory

Enumerated installed apps on the physical iPhone 17 (iOS 27.2.1). Native
device commands selected the foreground app; the iPhone Mirroring
window supplied the physical screenshots and the confirmed taps.

| App | Installed version | Directly verified via mirroring | Still to verify |
| --- | --- | --- | --- |
| Car Scanner | 2.2.52 | Home, distinct ELM and ECU disconnected states, Connect and Demo choices, and a separate recording entry. | Demo picker and recorded-session flow on this installed version. A tap on Demo did not yield a verified state change. |
| Viecar | 2.3.0 (1) | Home feature grid and a confirmed Dashboards tap. Native gauge view shows speed/RPM zeros concurrently with the Not connected notice; those are not real readings. | Additional home page, gauge editing, logs, performance and data stream; no connection attempt. |
| Pelican | 5.2.2 (993) | Onboarding captured. The capture has partially occluded content and is not enough to judge the settled layout. | Garage, demo, OBD reader, session and export flows in the current version. |
| ABRP | 8.0.0 (6087) | Map, visible location indicator, Destinations panel, settings and login affordance. The location-bearing screenshot stays private. | Safe non-account preferences; no route planning, account or vehicle integration was performed. |
| OBDeleven | 2.16.0 (1794840410) | Home, Try demo mode, demo Golf GTE, Vehicle tab, Control units list and Battery Energy Module action categories. Fault badges describe the demo, not the user's car. | Read-only fault/live-detail and history entry states. Demo exit was not verified; no vehicle or account was connected. |
| Telemetry | 0.22.5 (21), TestFlight | Korean Live dashboard, original empty widgets, recording/GPS off; actual visual launch verified with no blocker over the foreground screen. | Candidate UI is not deployed on the phone. Current physical acquisition and CarPlay are separate acceptance gates. |

### Physical mirroring follow-up, 23:00–23:05 KST

- Reused the existing iPhone Mirroring window. The paused state and
  subsequent phone screen were directly inspected. One semantic Resume
  click reopened the physical Telemetry app; CAN, recording and GPS
  were off. No credentials, permissions or system settings were changed.
  CoreDevice's developer tunnel had been disconnected; the subsequent
  successful mirroring is separate evidence, not a device test install.
- Swiped through home pages and visibly opened the installed Pelican.
  Its 5.2 release intro offered Continue separately from Apple sign-up.
  Continue led to a distinct location-permission explanation with a
  Later option. The Later tap did not produce a verified next screen.
  No Apple sign-up or location permission was requested. This adds
  direct onboarding evidence; Garage, scan, session and export remain
  unverified for the current installed app.
- Adopt the interaction pattern, not artwork or location services:
  explanatory permission copy, an explicit GPS opt-in, and a usable
  local demo without an account or a GPS grant. Product flows must not
  depend on the device allowing location. No third-party content was
  copied into the app.
- Private captures directly reviewed in
  `~/Library/Caches/Codex/WebDashboard/recorded-route-sessions.HGYGrU40/`:
  `mirroring-before.png`, `mirroring-after.png`,
  `mirroring-pelican-settled.png`, `mirroring-pelican-after-onboarding.png`,
  and `mirroring-pelican-later-stable.png`. Home and third-party
  captures are not distributed here.
- [Apple's mirroring guide](https://support.apple.com/en-us/120421)
  documents automatic pausing and control of a nearby locked iPhone.
  [Pelican's tested-scanner handbook](https://pelican.clutch.engineering/handbook/obd/tested-scanners)
  documents adapter support separately from onboarding; nothing in
  these screenshots proves BT4N compatibility.

These checks do not exhaust the apps' button trees. Screens that require a
paid plan, account, permissions, or vehicle are distinct from absent
features. MATLAB and the manufacturer app are adjacent references, not
OBD adapters. Keep direct observations, official feature claims and
proposed changes separate.

### Car Scanner demo follow-up, 23:07–23:11 KST

- On 2026-11-27 the installed Car Scanner Pro was opened on the
  physical iPhone through [iPhone Mirroring](https://support.apple.com/en-us/120421).
  In the disconnected home screen, the Demo button opened the
  chooser with *All sensors*, *Last used car* and *Cancel*.
  *All sensors* was selected. The home screen then showed sample
  ECU fields and both ELM and ECU as connected without a physical
  connection action. Do not interpret those values as user vehicle data.
- The demo Dashboard opened on its retained HUD page (2/3).
  The HUD flips the content while leaving toolbar controls readable.
  No widgets, vehicle profile, settings or real connection were edited.
  Return from the HUD, native recording list, *Last used car* demo
  contents, and a complete demo exit were not verified during this pass.
- App screenshots were captured and directly opened locally:
  `~/Library/Caches/Codex/WebDashboard/physical-obd-workflows.Q9ShlQR3/`,
  `05-car-scanner-demo-picker.png`, `06-car-scanner-demo-home.png`,
  and `07-car-scanner-gauges.png`. Third-party captures and identifiers
  are not published. The Pelican location intro still showed its Later
  option at the start of this pass; no permission was granted.
- The [official Car Scanner recording guide](https://www.carscanner.info/records/)
  separately documents choosing historical parameters, separate or
  combined charts, inspection by touch, and CSV/internal-format
  export. These are documentation findings, not new on-device tests.
  WebDashboard should keep live acquisition, synthetic Demo and
  preserved historical Replay distinct, without importing the
  competitor's sample identifiers or treating Demo as BLE connected.

## Product Crosswalk

| Priority | Observed pattern | WebDashboard adoption / acceptance |
| --- | --- | --- |
| P0 | Car Scanner and OBDeleven offer a synthetic path separately from connection. Viecar shows why an offline zero is ambiguous. | Add a clearly labeled adapter setup action and a no-vehicle demo from Live. Use the existing mock decoder; confirm a displayed numeric sample changes, stop and return to the untouched saved layout. Never substitute zero for missing or stale data. |
| P0 | Adapter state, ECU reachability, sample freshness and recording are different. | Verify the existing status vocabulary and extend failure/empty UI coverage for BLE, diagnostic availability and signal source. Require actual samples to claim vehicle support. |
| P0 | Custom widgets and demo data are more useful than disconnected placeholders. | After the first preview, verify numeric/gauge/bar/LED and graph behavior; multiple pages, signal selection and saved layout round trips remain independently tracked. |
| P1 | OBDeleven groups visible state by vehicle and ECU without requiring the home screen to contain every tool. | Use the existing diagnostic workspace and verified query catalog for read-only grouped signals. Do not copy the demo vehicle's IDs, imagery, values or claims into a real profile. |
| P1 | Pelican and Car Scanner separate sessions and follow-up analysis from live viewing; ABRP keeps map context and actions distinct. | Verify original response, signal, GPS and event provenance from recording to CSV to Replay. Separately review route/replay panel layout with synthetic location. The product stays local and offline-first. |
| Separate | Some competitors offer vehicle control, cloud accounts, route optimization, or CarPlay. | No ECU writes, security access, DTC clearing, remote accounts, subscriptions, paid unlocks, or ABRP cloud are added. CarPlay still requires separate entitlement and head-unit evidence. |

## Tool and Evidence Boundaries

- REA 6.8.0 `inspect-plist` and Craft Anything 0.6.0 `apple-plist-show`
  agreed on the bundle ID `local.webdashboard.Telemetry`, `0.22.5 (21)`,
  and `iphoneos27.0` for the project's local signed beta export.
- REA evidence ID: `ev_73c17463009594cbc5f03edc4579b5fb82eb116bf160e0e9c0eb47695a772428`.
  Craft evidence ID: `ev_cabdb5f0ea841ffac089fc6ba25188fdc766fb20eabe3b7db9e459306d909b6b`.
- Their inputs were the project's own export, not third-party app
  binaries, private data, or code. Static metadata is not runtime evidence.
- Original screenshots and tool receipts are local to
  `~/Library/Caches/Codex/WebDashboard/benchmark-adoption.xcJzvyI9/`.
  Third-party captures are not distributed, especially the ABRP map capture.
- References: [Apple iPhone Mirroring](https://support.apple.com/en-us/120421),
  [Apple ViewThatFits](https://developer.apple.com/documentation/SwiftUI/ViewThatFits),
  [REA](https://github.com/morluto/rea),
  [Craft Anything](https://github.com/storytold/craft-anything),
  [Car Scanner recording](https://www.carscanner.info/records/),
  [Pelican scanner documentation](https://pelican.clutch.engineering/scanning/),
  [ABRP Premium comparison](https://web.abetterrouteplanner.com/premium/),
  [OBDeleven features](https://obdeleven.com/features).

This is a feature-by-feature adoption ledger, not a product completion rate.
The bilingual in-app Help writing and capture gate stays deferred until the
feature set is complete.

Regular text feature parity takes priority. The maximum Dynamic Type
findings stay open together in [low-priority issue #29](https://github.com/doosanofficial-ui/WebDashboard/issues/29).
They are deferred, not waived; keep their original evidence.

## P0 Slice 1: Live Entry and Demo Preview

- `DashboardView` routes the new setup shortcut to the existing Setup tab.
  `CockpitStartActions` keeps setup and demo separate and adapts the buttons
  to the available width. The shortcut does not initiate a vehicle connection.
- The Live demo action reuses the existing synthetic CAN transport, ELM
  parser and signal path. Its preview listens to `demo.signal`, renders a
  dash when no fresh sample is available, and does not create or change any
  saved widget binding. A separate named Stop control returns to the operator
  dashboard. The preview shortcuts are not shown during active recording,
  recorder close, or Replay.
- Reproduction: the new UI test failed waiting for the missing setup
  button on the previous candidate. The first fix passed but visual review
  showed the demo still displayed real-source rebind messages. The strengthened
  test then failed waiting for the demo sample. Both failed test suites
  recorded their expected assertion in the output before their Xcode cleanup
  watchdogs; their incomplete result bundles are not used as receipts.
- Final focused regression: **PASS**, 1/1 tests in `preview-green.xcresult`.
  The real UI test selected Setup, returned to Live, entered synthetic Demo,
  detected a numeric sample and a changing reading, found no rebind labels,
  then stopped Demo and confirmed the normal entry returned. Exact candidate
  input hashes were rechecked against the workspace after the run.

| Inspected capture | Environment | Result / follow-up |
| --- | --- | --- |
| [Disconnected cockpit](../verification/evidence/iphone-obd-cockpit-20261127/cockpit-idle-en.png) | iPhone 17 Simulator, iOS 27.0, English portrait, 21:22 KST | Both actions are visible and readable; vehicle widgets distinguish missing data. Setup action uses dark foreground on cyan. |
| [Demo preview](../verification/evidence/iphone-obd-cockpit-20261127/cockpit-demo-en.png) | Same Simulator and candidate, 21:22 KST | DEMO, Stop, synthetic origin and a live synthetic number are visible without rebind labels; no real telemetry claimed. |
| [Maximum text cockpit](../verification/evidence/iphone-obd-cockpit-20261127/cockpit-idle-ko-ax5.png) | Same Simulator and candidate, Korean portrait, max Dynamic Type, 21:23 KST | The status and explanatory text push both actions below the initial viewport. Action-first ordering and scroll/tap coverage are open; no accessibility pass claimed. |

All three screenshots contain synthetic or idle data and were directly
opened for pixel inspection. The physical screenshot verifies the already
installed TestFlight build's foreground dashboard, not this candidate UI.
Vehicle diagnostic/GPS recording, raw CAN, and CarPlay were not tested in
this slice. No new version, upload, or device installation was performed.

## P0 Slice 2: Two Instrument Dials

- Followed Viecar's observed vertical speed/RPM hierarchy. The upper dial
  uses the original [CC0 asset recorded in the artwork ledger](../third-party-ios-assets.md);
  the RPM face is native artwork. No competitor logo, photo, screenshot,
  or sample data is embedded. The face, moving pointer, and numeric
  reading are independent layers so future Canva, Figma, or Penpot
  candidates can replace the face without changing acquisition.
- The new cockpit preset sends a six-byte synthetic CAN frame through
  the existing mock ELM and decoder. Speed and RPM have distinct IDs,
  scales and units. The original two-byte single-signal preset remains
  available. The model journals one raw frame and its Demo samples,
  and saved layouts are not modified by preview.
- The default-text RED reproduced the missing speed reading after Setup
  and Demo navigation. The packaged candidate then passed the focused
  Simulator test, including independent numeric updates for both dials
  and returning after Stop. A visual review caught overlap with the
  source art's 280 marking; the numeric overlay was moved and the full
  targeted test and visual check were repeated.
- **PASS, scoped:** 1/1 XCTest on iPhone 17 Simulator, iOS 27.0, English
  portrait, default text. [Dual-dial capture](../verification/evidence/iphone-obd-cockpit-20261127/cockpit-dials-en.png)
  and [entry capture](../verification/evidence/iphone-obd-cockpit-20261127/cockpit-dials-entry-en.png)
  were directly inspected on the exact commit candidate. Both dials and
  Stop fit above the controls, and the speed number no longer overlaps
  the 280 mark.
- **PASS, host:** byte fixtures for both presets, legacy 301-frame
  boundary, and legacy SQLite save/reopen/Replay. The two instrument
  fixtures independently decode 60.0/60.3 km/h and 2200/2231 rpm. A new
  instrument recording through the iPhone UI remains unverified.
- REA compiled catalog evidence
  `ev_f653273c305550a4d0dbc6399d410d8224b88f4183600c869b886a652bda6d89`
  confirms the named image. Craft Anything bundle graph evidence
  `ev_07a2159ea54bfe40172d68d22840b027ac74b1093a5b8cbef1f910078fc21676`
  describes the app bundle. These were taken before the final overlay
  spacing change; the bundled image was unchanged. Local receipts:
  `~/Library/Caches/Codex/WebDashboard/benchmark-dials.S0VK4n9D/`.

Next: show an actual Demo trend from these samples, verify the iPhone
record/export/replay sequence, and compare more than one artwork source
on the same fixture. The physical TestFlight build, vehicle acquisition,
and CarPlay were unchanged in this slice.

## P0 Slice 3: Live Demo Trends

- The Demo header toggles between instrument dials and independent speed
  and RPM traces. Both charts use the existing local sample buffer and
  show the units and sample count. They show at most 60 seconds, use
  the actual point timestamps, and do not turn missing values into zeroes
  or connect segments across acquisition gaps over 0.5 seconds.
- The targeted RED failed on the missing toggle. The verified candidate
  passed both iPhone 17 (iOS 27.0) Simulator tests in English portrait at
  default text. The test observed both sample counts grow after a chart
  to gauge to chart round trip, then confirmed that a new Demo starts
  in the gauge view. The [trend capture](../verification/evidence/iphone-obd-trends-20261127/cockpit-trends-en.png)
  and [gauge capture](../verification/evidence/iphone-obd-trends-20261127/cockpit-gauges-en.png)
  were directly inspected. Both traces, separate axes and the data-gap
  boundary were visible. No physical acquisition was performed.
- Native chart primitives follow [Apple's Swift Charts documentation](https://developer.apple.com/documentation/Charts/Creating-a-chart-using-Swift-Charts).
  REA bundle metadata evidence:
  `ev_09d422c827f5ec8e21f3530dda8678436bd367266bbbf8c3dd1da8f139d3208d`.
  Craft Anything bundle graph:
  `ev_b1911f7a2e673ea8bfb2f5983e84d28600369dfa29b7a8dfc40f0339a77b9bbb`.
  These describe the tested Simulator bundle, not a physical install.
  Local test receipts: `~/Library/Caches/Codex/WebDashboard/demo-trends.CdNW4Frh/`.
- The preceding [native reliability run](https://github.com/doosanofficial-ui/WebDashboard/actions/runs/46002664324)
  caught an unassigned cockpit test as well as the separately deferred
  actual Help provenance check. Both cockpit tests are now in the
  existing layout partition; 33 tests across seven groups are required.
  No Help validation or runner timeout was removed.

The remaining instrument recording, CSV and Replay path still needs
end-to-end verification. The iPhone had a device tunnel, but the
Mirroring capture timed out in this pass, so the app inventory above
was not widened. This pass did not change TestFlight or CarPlay.

## P0 Slice 4: Native Demo Export and Replay Core

- On the owned iPhone 17 (iOS 27.0) Simulator at `6e29896`, XCTest
  started a new DEMO recording, observed changing speed while recording,
  added a MARK, stopped recording, selected the newly generated closed
  session, and saved CSV via Files. The test reached the CSV success
  assertion and observed the exporter close. The file did not exist
  before the run. The test was interrupted after tapping Open Replay
  to restore the one-local-Simulator resource limit.
- The native CSV's **139 rows** match the selected session's ordered
  SQLite rows exactly. The verifier independently decoded each of
  34 little-endian six-byte synthetic frames and checked the ID,
  provenance, receive timestamps, units, values, and every signal's
  frame sequence. The recording contains one MARK, speed 65.7-75.6 km/h,
  and engine speed 2789-3812 rpm.
- The recovery check uses [SQLite read-only immutable mode](https://sqlite.org/uri.html)
  on a complete backup, never the live database. [Four contract tests](../../scripts/tests/test_verify_instrument_recording_export.py)
  cover success, a mistranslated value even when the export agrees with
  storage, stale selection and CSV drift, and refusal of journal
  sidecars. Reproduction command:

  ```sh
  python3 -B scripts/verify_instrument_recording_export.py <closed-backup> <native-csv> \
    --session <observed-session-id> --started-after <test-start-epoch>
  ```

- A separate [Core replay probe](../../scripts/tests/instrument-recording-replay/Check.swift)
  linked the previously compiled macOS Core after comparing all 107
  source hashes to committed source. It used a separate copy of the
  backup normalized to DELETE journal mode. Core re-exported exactly
  the same CSV bytes. Seek 0 restored neither a future sample nor a
  future MARK; end seek restored both sensors with original provenance
  and the MARK. No Simulator was started for the recovery.
- REA inspected the replay copy's SQLite schema
  (`ev_5212cf90ebdfffdd97ce86d1d5141b6d78d10acf1c621c01e0f761260d9a7093`).
  Craft Anything inventoried the recovered artifacts
  (`ev_151ffbf17175f7cbdb166e16bd167aadb2756284fa11898e463388c3d48f179e`).
  Private artifacts and checksums:
  `~/Library/Caches/Codex/WebDashboard/instrument-recording.DRpkUBEp/`.

**Scope:** native recording and CSV save are established by the saved
file and matching database. Core Replay passed on the recovered data.
The interrupted XCTest has no completed result bundle; native Replay
screen capture and final assertion are **unverified**. Keep the pending
UI test and its CI registration local until rerunning on a single
owned Simulator without interfering with the existing device. No
physical-device, real-vehicle, TestFlight, or CarPlay status changed.

## P0 Slice 5: Recovered Session on the Native Replay Screen

- **Verified on one existing iPhone 17 Simulator (iOS 27.0), English
  portrait, default text.** No second device was booted. The audit app
  used committed `e560e55` source and an isolated temporary bundle ID.
  The exact recovered, closed SQLite backup from Slice 4 was seeded
  into that app's container only. The pre-existing Telemetry app
  kept its original data container; only the audit app was removed.
- The [isolated XCTest](../../scripts/tests/instrument-recording-replay/ReplayAuditUITests.swift)
  selected the actual session ID, opened Replay, confirmed acquisition
  and recording off, and verified both saved signal values and units
  using the Signals filter. The test closed the search keyboard and
  exited Replay successfully: **1 test, 0 failures**. The complete
  native record/export/replay test and its pending CI wiring remain local.
- Direct captures from the passing test:
  [Replay status](../verification/evidence/iphone-obd-replay-20261127/cockpit-replay-session-en.png),
  [3812.0 rpm](../verification/evidence/iphone-obd-replay-20261127/cockpit-replay-rpm-en.png),
  and [75.6 km/h](../verification/evidence/iphone-obd-replay-20261127/cockpit-replay-speed-en.png).
  The values are recorded and the raw CAN panel is read-only.
- **Defect reproduced here; corrected in Slice 6:** the Sessions analysis default titled *Speed*
  shows zero samples while the same session has valid `demo.speed`
  data in Signals. The passing test covers signal recovery and Replay
  controls, not automatic chart signal selection. Use this captured
  session to verify defaults choose a recorded speed signal and do
  not accidentally switch series when seeking back before its samples.
- REA plist evidence
  `ev_8f552442fbdedd99d0f3306f76f8eced7c0463dcc6dce7b9ee333bec2a60ed27`
  confirms the audit bundle ID. Craft Anything app graph:
  `ev_7e1840b8b7e29f25c3c66785bac47f584e85bab1d5e6fd6535f45332bbc2bd20`.
  Private build and result bundle:
  `~/Library/Caches/Codex/WebDashboard/recovered-replay-ui.66zzMDuB/`.
  These are Simulator evidence only; physical acquisition, TestFlight
  and CarPlay were unchanged in this pass.

## P0 Slice 6: Recorded Signal Selection in Sessions

- **Cause:** Sessions ranked widget bindings from the current dashboard
  above the recordings. The live profile's `ws_fl` (*Speed*) did not
  occur in the saved instrument recording; the actual speed ID was
  `demo.speed`. Using the seek snapshot as the picker catalogue would
  also drop signal choices before their first observations.
- **Change:** build the picker from recorded IDs in the accepted end
  snapshot, and keep that catalogue while seeking. Prefer dashboard
  bindings only if the session contains the same ID; otherwise prefer
  recorded `demo.speed` for DEMO, then a recorded signal. Both the
  primary and comparison pickers exclude live-only IDs. Samples still
  come strictly from the selected recorded-time window.
- **Regression:** the same recovered 139-row DEMO session (3.930652 s)
  was used on one iPhone 17 Simulator, iOS 27.0, English portrait,
  default text, at 22:47 KST. SQLite independently predicts
  34 speed observations at end and zero at start. The new UI assertion
  failed on `f286c81` as expected (XCTest logged the failure; the stalled
  Xcode wrapper was stopped after the suite ended). With the fix, both
  UI tests passed; end/start/end showed 34/0/34 for the same ID.
  All 10 `RecordedSignalComparisonTests` passed on the Swift host.
  The full seeded database, including other fixture sessions, was
  unchanged. The original Simulator app and its container were kept.
- **Direct visual review:**
  [end, 34 observations](../verification/evidence/iphone-obd-replay-20261127/cockpit-replay-chart-end-en.png)
  shows the speed plot with the recorded-time range and km/h;
  [start, no observations](../verification/evidence/iphone-obd-replay-20261127/cockpit-replay-chart-start-en.png)
  shows the same selected ID and no future plot or spurious zero value.
  The relevant plot, count, selection and controls are readable in both.
  The lower time-control card remains scrollable; other locales, text
  sizes and a physical iPhone were not visually verified in this slice.
- **Provenance:** Xcode 27.0, app 0.22.5 (21), temporary Simulator-only
  bundle; no TestFlight release. REA 6.8.0 metadata evidence
  `ev_8f552442fbdedd99d0f3306f76f8eced7c0463dcc6dce7b9ee333bec2a60ed27`;
  Craft Anything 0.6.1 app graph
  `ev_0b7cea320cafc569dd90f85dd674d1ad43b4c3d03272b128245232661315591f`.
  These identify the package, not Replay behavior. The tested
  executable SHA-256 is
  `8de399960a2ac0ea832bf85f3aebda1cd8537bce8bc6f54f1526d3991a7586cb`.
  Result bundle: `speed-chart-1795787030/green.xcresult` under the
  Slice 5 private evidence directory.

## P1 Slice 7: Recorded GPS Route and Status

- **Reproduction:** in the Sessions screen at 5.0 seconds, the offline
  route showed two recorded positions and a rejected latest fix, while
  the header said *No recorded GPS*. The header consulted the projected
  location, which intentionally omits rejected fixes.
- **Change:** the shared Replay header reads the accepted raw snapshot.
  A negative horizontal accuracy now reads *Latest recorded fix not
  plottable* instead of *No recorded GPS*. The existing en/ko phrase
  and status-summary template are reused; route, storage and export
  rules are unchanged.
- **Proof:** the established `offline-route-fixture` was generated by
  [the real recorder seed](../../scripts/tests/offline_replay_seed.swift).
  Independent SQLite readback found raw locations at receive times 1,
  3 and 4 seconds. The second row's original location timestamp rolls
  back to 699.5; the third row has accuracy -1.0 m. The regression for
  the header failed on `96be8c2`, then passed after the fix (1/1 XCTest).
  The device's seeded SQLite contents and stored dashboard matched
  their originals after Replay. No live location was requested.
- **Direct visual review:** [0 s, no point](../verification/evidence/iphone-obd-replay-20261127/session-route-00-start-en.png);
  [2.5 s, one point and unknown accuracy indicated](../verification/evidence/iphone-obd-replay-20261127/session-route-02-middle-en.png);
  [5 s, two points with the latest rejected](../verification/evidence/iphone-obd-replay-20261127/session-route-05-end-en.png);
  [raw details, all three rows counted](../verification/evidence/iphone-obd-replay-20261127/session-route-raw-fix-en.png).
  The heading, time cursor, route, count and warning were readable;
  lower timeline controls can scroll under the tab bar. The detail
  sheet shows the original epoch 704.1 and rejected accuracy -1.0 m.
  Its formatted date follows the Simulator's Korean region while the
  app labels use English. This is a recorded coordinate outline, not a
  geographic basemap or a current location.
- **Provenance:** existing iPhone 17 Simulator, iOS 27.0, default text,
  English portrait, 2026-11-27 22:57 KST, Xcode 27.0, app 0.22.5 (21)
  in a temporary test bundle. REA 6.8.0 metadata:
  `ev_8f552442fbdedd99d0f3306f76f8eced7c0463dcc6dce7b9ee333bec2a60ed27`.
  Craft Anything 0.6.1 app graph:
  `ev_496b4bb657e6671960eb0a1943dc2dc153f762e8384b3d1aa0fae8187b9a6635`.
  Tested `Telemetry.debug.dylib` SHA-256:
  `48c6846488db7a9a7840e1a0ebe1faac23090a7cf38551bed2235488c20b46fd`.
  Raw test result: `~/Library/Caches/Codex/WebDashboard/recorded-route-sessions.HGYGrU40/green.xcresult`.
  Only the test bundle was removed; the original app and Simulator
  were kept. Physical GPS, real vehicle, TestFlight, landscape, Korean
  UI and maximum text were not visually validated in this slice.

## P1 Slice 8: Latest Saved Recording

- Car Scanner's two demo choices made a useful distinction between
  exploration and a familiar vehicle context. Instead of simulating
  manufacturer-specific telemetry, WebDashboard keeps the existing
  synthetic Demo and adds a separate shortcut to its latest closed
  local recording. The shortcut shows its start time and original
  mode before entry. It does not create a recording, connect an
  adapter, or make the record look current.
- Sessions uses the existing archive ordering, skips open recordings,
  and refreshes the list when a local recording finishes closing.
  Shortcut activation is gated on disconnected, idle operation;
  the saved-session picker and original Replay command are unchanged.
- On 2026-11-28 at 08:53 KST, an isolated iPhone 17 Simulator (iOS
  27.0, English portrait, default text) contained an open, newer
  synthetic session and several closed sessions. The regression
  confirmed the newer row was still OPEN in the picker. The shortcut
  assertion failed before implementation and passed after it (1/1).
  It showed the closed DEMO session's date and opened that session at
  5 seconds with two replayed positions. The original fixture rows,
  including the open row, and saved dashboard were unchanged.
- Directly inspected [the entry and source label](../verification/evidence/iphone-obd-replay-20261127/session-recent-entry-en.png)
  and [the selected Replay](../verification/evidence/iphone-obd-replay-20261127/session-recent-replay-en.png).
  The entry is readable above the recording controls; Replay shows
  DEMO and acquisition/recording off. Lower controls may require
  scrolling. This is a base-text portrait audit, not a physical
  WebDashboard install or an accessibility pass.
- App 0.22.5 (21), Xcode 27.0, source baseline `0dc357f` plus the
  staged feature only. REA 6.8.0 metadata
  `ev_8f552442fbdedd99d0f3306f76f8eced7c0463dcc6dce7b9ee333bec2a60ed27`;
  Craft Anything 0.6.1 graph
  `ev_265d1715682d34e213cccfa844f468a994cd7577bfbddb6aec3f60c2fbf2c5de`.
  `Telemetry.debug.dylib` SHA-256
  `a84ea82db76d4f7b996b9be64f52d6d1ae65752c983e6f5d9733d653c602cdad`.
  Private result: `~/Library/Caches/Codex/WebDashboard/physical-obd-workflows.Q9ShlQR3/green.xcresult`.
  One Simulator was used; the unrelated native checkout changes,
  original simulator app and data were kept.
- The [previous baseline's native CI](https://github.com/doosanofficial-ui/WebDashboard/actions/runs/46012890348)
  failed current Help provenance and the `layout` / `help-max-en`
  UI jobs. This feature's local result does not clear those gates.

## P1 Slice 9: Compact Dashboard Editor

- The previous landscape editor placed page controls above the grid
  and widget controls below it. With the standard synthetic profile,
  the initial screen clipped the selected resize handle below the
  canvas viewport. The new XCTest failed at that exact assertion
  on `f6be0e3` before the UI change.
- With [compact vertical space](https://developer.apple.com/documentation/swiftui/environmentvalues/verticalsizeclass)
  and non-accessibility text sizes, the canvas and a trailing
  inspector now scroll independently. Native Page actions and
  Widget actions menus retain the existing actions. Numeric ranges
  stack inside the inspector. Portrait and accessibility-size editor
  paths, saved coordinates, snap geometry, and archive code are
  unchanged. The approach follows the
  [Apple layout guidelines](https://developer.apple.com/design/human-interface-guidelines/layout)
  to adapt the presentation without dropping features.
- Two UI cases passed on the existing iPhone 17 Simulator (iOS 27.0,
  English default text, landscape screen with a portrait profile) on
  2026-11-28 at 09:16 KST. The selected handle was wholly in the
  canvas viewport; the page menu opened to Add page and Add widget.
  A real gesture widened the card from 2 to 3 columns without
  moving its neighbor, and Undo restored it. The existing
  landscape move/Undo case also passed. The fixture measurement
  database and dashboard matched their originals afterward.
- Directly reviewed the [full selected card and inspector](../verification/evidence/iphone-landscape-editor-20261128/editor-inspector-selected-en.png)
  and [three-column card after resizing](../verification/evidence/iphone-landscape-editor-20261128/editor-inspector-resized-en.png).
  The title, actions and handle are readable with no inspector
  overlap. The deliberate resize overlaps the neighboring grid
  card, as allowed by the existing editor; its position is unchanged.
  The lower grid continues by scrolling. This is not a full
  localized, accessibility-size or physical-device UI audit.
- Xcode 27.0, app 0.22.5 (21), temporary install only. REA metadata
  `ev_8f552442fbdedd99d0f3306f76f8eced7c0463dcc6dce7b9ee333bec2a60ed27`
  and Craft Anything app graph
  `ev_04db55c30ca43956e04a833e07ff0f174140605f699c6bc64e31d5f58497884a`
  identify the build artifact. Tested `Telemetry.debug.dylib` SHA-256:
  `783da71a1089dc3730aad22915eff7227ed0d51eddb9d1124b0d1972a13eaf41`.
  Private result:
  `~/Library/Caches/Codex/WebDashboard/compact-dashboard-editor.G5fg9Nef/resize.xcresult`.

## P1 Slice 10: Inspect Original Replay Samples

- On 2026-11-28 the mirrored iPhone displayed its in-use message.
  No reconnection or launch was attempted from that state.
  The [Car Scanner recording guide](https://www.carscanner.info/records/)
  documents inspection of a value at a selected chart position.
  Further physical verification of its recording screen remains open.
- Sessions now has a distinct sample slider beneath eligible history
  charts. It selects an original displayed row and highlights its
  location with a mark in [Swift Charts](https://developer.apple.com/videos/play/wwdc2023/10037/).
  Multiple rows with the same time are still separately selectable.
  With only one row the control is a button. Inspecting a row does
  not seek playback, write the archive, or interpolate measurements.
  Comparison charts use the same readout for their independent histories;
  the dashboard's compact chart widgets are unchanged.
- The synthetic five-second Replay retained its 5.0 s playhead while
  the sample slider showed 4.000 s / 53.0 percent and 1.000 s /
  48.5 percent. Seeking to 0 s removed the readout. One UI test
  and 13 Swift tests passed, with its measurement DB and dashboard
  unchanged. The tests ran using an isolated app on one existing
  iPhone 17 Simulator (iOS 27.0, English default text, portrait).
- Direct taps on the plot did not change the selection in attempted
  Simulator tests. Unverified gesture experiments were removed from
  the product change. The direct-touch interaction, separate visual
  verification of both comparison plots, VoiceOver and a physical
  WebDashboard install are not claimed complete.
- Xcode 27.0, app 0.22.5 (21), source `43a85d8` plus the tested
  selection change. REA plist evidence:
  `ev_8f552442fbdedd99d0f3306f76f8eced7c0463dcc6dce7b9ee333bec2a60ed27`;
  Craft Anything bundle graph:
  `ev_bf29b96cb01e486c08c766c961bd4b522f409223fe53f822362776c958122fa7`.
  `Telemetry.debug.dylib` SHA-256:
  `d75dadc1b35f0d559a2c77ff7a5695e8681cd56ee91e01e0902de15956cb2c2b`.
- Directly reviewed the chart, sample cursor, value and separate
  playhead at [the first sample](../verification/evidence/iphone-obd-replay-20261127/replay-inspected-first-en.png)
  and [the latest sample](../verification/evidence/iphone-obd-replay-20261127/replay-inspected-latest-en.png).
  The selected portions are readable. Other scroll content passes
  behind the navigation and tab bars and is outside this visual check.
  Private test result: `~/Library/Caches/Codex/WebDashboard/obd-saved-data.IeTNhPKv/visual-final.xcresult`.
