# iPhone Telemetry UI: Mistakes to Catch Before Release

This is a practical review checklist, not a statistical ranking of UI
mistakes. It applies to this product's iPhone telemetry workflow, with
CarPlay as a separate experience.

## What To Catch

| Priority | Common design mistake | Application and acceptance evidence |
| --- | --- | --- |
| P0 | Reporting connection and data validity as one state | Separate adapter connectivity, ECU readiness, sample freshness, recording, and LIVE/DEMO/REPLAY. In our physical benchmark Car Scanner displayed ELM/ECU connected in Demo; its demo readings are not vehicle data. Require an ordered reconnect/timeout scenario that goes from no sample to a fresh sample and back to stale. A real zero must not look like a missing value. |
| P0 | Relying on color, motion, or an icon to express a critical state | Show a readable label with color or an icon: for example Disconnected, No response, Stale, or Recording. Prefer a 44 pt default hit area for primary iPhone actions and test the actual tap target, not just the glyph. [Apple accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility), [W3C use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html). |
| P0 | Making the user guess whether an action completed | Distinguish requesting, working, completed, and failed. Require evidence that a record is durable, an export has a file, or Undo actually restored the previous coordinates. Show a recovery action for a storage or permission failure. [Nielsen usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/). |
| P1 | Designing only at one width, orientation, language, or text size | The landscape editor once hid its resize handle beneath controls; the side inspector now has local evidence. Test visible bounds of the affected control in portrait and compact height, in Korean and English, and at the relevant larger text sizes. A large-text pass must not be inferred from default-sized screenshots. [Apple layout](https://developer.apple.com/design/human-interface-guidelines/layout). |
| P1 | Making essential functions discoverable only by gesture | Offer a labeled path for common tasks. The Replay sample slider is separate from the playback slider and does not interpolate. Check the selected time/value and the independent playhead. Direct plot taps remain unverified; a screenshot or a successful click receipt does not prove a gesture worked. [Apple gesture alternatives](https://developer.apple.com/design/human-interface-guidelines/accessibility), [Car Scanner recording guide](https://www.carscanner.info/records/). |
| P1 | Crowding diagnostics, editing, and operator controls into one UI | In Live prioritize connection and recording; put detailed exploration in Signals and archived analysis/export in Sessions. Preserve stop/cancel/recovery and do not promote a secondary setting above the active task. In CarPlay do not mirror the iPhone layout; verify the permitted templates, entitlement and actual runtime separately. [Nielsen's visual hierarchy heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/), [Apple CarPlay HIG](https://developer.apple.com/design/human-interface-guidelines/carplay). |

## Which Tool To Use

| Tool | Appropriate use | Not sufficient to prove |
| --- | --- | --- |
| [Craft Anything](https://github.com/storytold/craft-anything) | Learn the flow from visible, authorized reference screens and compare each state against our own app. Look for absent feedback, controls, empty states and error states. Do not copy protected artwork or private data. | Native usability, correct gestures, entitlement, or vehicle data correctness. |
| [REA](https://github.com/morluto/rea) | Investigate unclear artifact identity and boundaries. Our existing cases checked our bundle metadata, compiled resources and SQLite shape when evidence was contradictory. | A complete interface audit or a successful physical run. Do not use both REA and Craft for each UI change if they answer the same question. |
| [agent-desktop](https://github.com/vercel-labs/agent-desktop) | Observe the Mac and, when the device is available, the iPhone Mirroring window. After input, check the resulting screen; record the actual visible state rather than assuming any tap was delivered. | Pixels not inspected, correctness of touch on an unsupported surface, or behavior on a physical phone not actually connected. |
| SwiftUI Expert and Build iOS Apps | SwiftUI Expert checks adaptive layout, state ownership and interaction patterns; Build iOS Apps helps build/debug and exercise the native app. Use XCTest and one existing Simulator for reproduction; open the core screenshots separately. | A substitute for the physical device and vehicle when release criteria require them. |
| [OBDb](https://github.com/OBDb) | Ground signal names, units and vehicle applicability where definitions are available. Derive synthetic fixtures for zero, missing, stale, incorrect scale, or unit mismatch. Keep definition provenance, verify the applicable license and attribution, and see the upstream request to contact them before shipping their data. | A UI kit, a live signal capture, or a guarantee that a profile applies to our specific vehicle and adapter. |

## First Follow-Ups

1. Exercise Live's state transitions on the device: connect, no ECU response,
   valid zero, nonzero data, stale, disconnect and reconnect. Check the
   actual indicators and verify that Demo never implies a real link.
2. Audit real hit targets and visible states before changing styling:
   Start/Stop, MARK, Undo, Cancel, exports and the Replay inspection
   control. Use the same build for screenshot and functional evidence.
3. Keep independent release checks: native automation, direct pixel
   inspection, physical iPhone workflow, real measurement evidence,
   bilingual Help and CarPlay. Keep safety-critical controls available
   without relying on gesture alone.

Existing evidence: [benchmark and adoption log](iphone-obd-mirroring-adoption-2026-11-27.md)
and [direct visual reviews](../ui-visual-review.md).
