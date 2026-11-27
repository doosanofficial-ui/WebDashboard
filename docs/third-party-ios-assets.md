# iOS Artwork and Provenance

Artwork is separate from CAN decoding and presentation. Use an Xcode image
set for a replaceable static face. Keep the pointer, readings, signal
freshness, controls, and localization in the app. No third-party executable
code, competing-app screenshots, logos, or private resources are embedded.

## DemoSpeedometerFace

| Field | Record |
| --- | --- |
| Asset | `mobile-ios/App/Assets.xcassets/DemoSpeedometerFace.imageset/face.png` |
| Creator | KonitaTutorials |
| Publication | [Speedometer on OpenGameArt](https://opengameart.org/content/speedometer-0), May 28, 2024 |
| Original file | [speedometer_0.png](https://opengameart.org/sites/default/files/speedometer_0.png) |
| License | The creator's listing marks this file [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Source credit is retained here. |
| SHA-256 | `e0631bc5cef608e5771e8f61167a0d1f1f31d306cc12e6c5ef76b8e80bd19ab1` |
| Modifications | No changes to image bytes. SwiftUI crops the centered dial at render time and overlays the pointer and reading. |
| Use | Synthetic speed face only, range 0-280 km/h. Do not reuse it to represent engine RPM. |

To replace this artwork, keep the image set name or change the artwork
name in `DemoInstrumentPanel`. Check the new dial's crop, pivot, scale
endpoints, and rotation direction against safe synthetic values. Do not
embed a rendered reading or a moving needle in the face. The RPM face
currently falls back to native drawing.

Apple [documents creating artwork externally and importing it into Xcode](https://developer.apple.com/documentation/xcode/adding-images-to-your-xcode-project).
[Figma documents its image exports](https://help.figma.com/hc/en-us/articles/13402894554519-Export-formats-and-settings-for-static-designs).
An Xcode asset catalog is runtime input; neither the static artwork nor the
design source is a substitute for telemetry or native interaction tests.

## Production Example

At Home Assistant iOS commit `8f55bb0c6c3e7aa45f75cfb6a954d98c79809611`,
the [image set](https://github.com/home-assistant/iOS/blob/8f55bb0c6c3e7aa45f75cfb6a954d98c79809611/Sources/App/Resources/Assets.xcassets/LaunchScreen/launchScreen-logo.imageset/Contents.json)
references a PDF and the [launch screen](https://github.com/home-assistant/iOS/blob/8f55bb0c6c3e7aa45f75cfb6a954d98c79809611/Sources/App/Resources/Base.lproj/LaunchScreen.storyboard)
uses that image set. Its [SwiftUI welcome view](https://github.com/home-assistant/iOS/blob/8f55bb0c6c3e7aa45f75cfb6a954d98c79809611/Sources/App/Onboarding/Steps/Welcome/OnboardingWelcomeView.swift)
loads an image resource and implements text and actions separately. This
verifies the design-asset/runtime split in a published app's source, not
which design tool exported its assets. No Home Assistant artwork is used here.

## AppIcon

The Telemetry app icon is project-original Core Graphics artwork, not
the CC0 speedometer. Its generator is
`scripts/generate-telemetry-app-icon.swift`. The bundled file is the same
asset used for the internal TestFlight `0.22.5 (21)` preflight. Include it
when adding the first catalog to a checkout so native asset compilation
can resolve the default AppIcon set.

## Comparing Design Sources

Use the same speed, RPM, geometry, and demo fixture for every candidate.
Compare the exported files inside the running app before selecting a look.

| Source | Use | Shipping gate |
| --- | --- | --- |
| [OpenGameArt](https://opengameart.org/content/speedometer-0), [Kenney](https://kenney.nl/support) | Reuse finished, appropriately licensed artwork first. | Verify the exact file's license, source, scale labels, and pivot. This build imports only the credited OpenGameArt speed face. |
| [Canva MCP](https://www.canva.dev/docs/apps/mcp/) | Produce alternative mood, palette, and static face drafts; export a selected design. | Use original shapes or explicitly cleared art. Read the [Canva content agreement](https://www.canva.com/policies/content-license-agreement/) before extracting or redistributing any library element. No Canva runtime dependency. |
| [Figma export](https://help.figma.com/hc/en-us/articles/13402894554519-Export-formats-and-settings-for-static-designs), [Penpot export](https://help.penpot.app/user-guide/export-import/exporting-layers/) | Draw and export individually aligned vector layers and transparent images for precise handoff. | Record the selected design revision, source, export format, pivot, dial sweep, and license. |

Design tools are interchangeable here. The asset handoff is a static dial
face; optional future pointer art must use the same coordinate system.
Keep signal binding, units, missing/stale handling and pointer motion in
the native app. Do not change the sample decoder when changing artwork.
