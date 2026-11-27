import XCTest

/// Build this in a disposable test target with a generated RecoveredInstrumentFixture.
/// The TestFlight/app-store bundle is never the install destination of this audit.
final class ReplayAuditUITests: XCTestCase {
    func testRecoveredInstrumentSessionShowsExactReplayValues() throws {
        #if !targetEnvironment(simulator)
        throw XCTSkip("Recovered fixture is for an isolated Simulator app only")
        #else
        continueAfterFailure = false
        let app = XCUIApplication(bundleIdentifier: RecoveredInstrumentFixture.bundleID)
        app.launchArguments = ["--app-language", "en",
                               "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryL"]
        openReplay(app)
        let sessions = app.tabBars.buttons["Sessions"]
        XCTAssertTrue(app.staticTexts["Acquisition off · Recording off · No recorded GPS"].exists)
        capture(app, "SYNTHETIC-recovered-replay-session")
        app.tabBars.buttons["Signals"].tap()
        XCTAssertTrue(app.navigationBars["Signals"].waitForExistence(timeout: 5))

        let search = app.textFields["Filter signal, CAN ID, source"]
        var previous = ""
        for (id, unit, expected) in [
            ("demo.rpm", "rpm", RecoveredInstrumentFixture.rpm),
            ("demo.speed", "km/h", RecoveredInstrumentFixture.speed),
        ] {
            for _ in 0..<4 where !search.isHittable { app.swipeDown() }
            reveal(search, in: app)
            search.tap()
            if !previous.isEmpty {
                search.typeText(String(repeating: XCUIKeyboardKey.delete.rawValue, count: previous.count))
            }
            search.typeText(id)
            XCTAssertEqual(search.value as? String, id)
            previous = id
            let keyboard = app.keyboards.firstMatch
            if keyboard.exists {
                app.keyboards.buttons["Return"].tap()
                let dismissed = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
                    !keyboard.exists
                }, object: app)
                XCTAssertEqual(XCTWaiter.wait(for: [dismissed], timeout: 5), .completed)
            }

            let value = String(format: "%.1f", expected)
            let valueText = app.staticTexts.containing(NSPredicate(format: "label CONTAINS %@", value)).firstMatch
            reveal(valueText, in: app)
            let visible = app.staticTexts.allElementsBoundByIndex.filter(\.isHittable).map(\.label).joined(separator: " ")
            XCTAssertTrue(visible.contains(id) && visible.contains(unit) && visible.contains("VALID RECORDED"),
                          "Expected recorded \(id) in \(unit): \(visible)")
            XCTAssertTrue(app.staticTexts[unit].isHittable, "Missing visible unit: \(unit)")
            let displayed = valueText.label.components(separatedBy: CharacterSet(charactersIn: "0123456789.").inverted)
                .compactMap(Double.init)
            XCTAssertTrue(displayed.contains { abs($0 - expected) < 0.000_001 },
                          "Expected \(expected) \(unit) for \(id), got \(valueText.label)")
            capture(app, "SYNTHETIC-recovered-replay-" + id)
        }
        XCTAssertTrue(sessions.isHittable)
        sessions.tap()
        XCTAssertTrue(app.navigationBars["Sessions"].waitForExistence(timeout: 5))
        let stop = app.buttons["stop-replay-header"]
        XCTAssertTrue(stop.isHittable)
        stop.tap()
        let stopped = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in !stop.exists }, object: app)
        XCTAssertEqual(XCTWaiter.wait(for: [stopped], timeout: 5), .completed)
        #endif
    }

    func testRecoveredSpeedChartFollowsCursorWithoutSwitchingSignal() throws {
        #if !targetEnvironment(simulator)
        throw XCTSkip("Recovered fixture is for an isolated Simulator app only")
        #else
        continueAfterFailure = false
        let app = XCUIApplication(bundleIdentifier: RecoveredInstrumentFixture.bundleID)
        app.launchArguments = ["--app-language", "en",
                               "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryL"]
        openReplay(app)
        let chart = app.otherElements["replay-analysis-history"]
        // Count computed independently from SQLite over the final 60 s of this
        // recovered recording, not from the production replay decoder.
        let recorded = chart.staticTexts["Recorded samples: 34"]
        XCTAssertTrue(recorded.waitForExistence(timeout: 5), "Default analysis must use the recorded speed, not the live-only lane")
        XCTAssertTrue(chart.staticTexts["demo.speed"].exists)
        reveal(recorded, in: app)
        capture(app, "SYNTHETIC-recovered-speed-chart-end")

        let start = app.buttons["replay-seek-start"]
        reveal(start, in: app)
        start.tap()
        let zeroSamples = chart.staticTexts["Recorded samples: 0"]
        reveal(zeroSamples, in: app, towardTop: true)
        XCTAssertTrue(chart.staticTexts["demo.speed"].exists, "Backward seek must not switch the selected signal")
        XCTAssertTrue(chart.staticTexts["No recorded samples in this window"].exists)
        capture(app, "SYNTHETIC-recovered-speed-chart-start")

        let end = app.buttons["replay-seek-end"]
        reveal(end, in: app)
        end.tap()
        reveal(recorded, in: app, towardTop: true)
        XCTAssertTrue(chart.staticTexts["demo.speed"].exists)
        #endif
    }

    private func openReplay(_ app: XCUIApplication) {
        app.launch()
        let sessions = app.tabBars.buttons["Sessions"]
        XCTAssertTrue(sessions.waitForExistence(timeout: 12))
        sessions.tap()
        XCTAssertTrue(app.navigationBars["Sessions"].waitForExistence(timeout: 5))

        let picker = app.buttons["saved-session-picker"]
        reveal(picker, in: app)
        picker.tap()
        let selection = app.buttons["saved-session-" + RecoveredInstrumentFixture.sessionID]
        XCTAssertTrue(selection.waitForExistence(timeout: 5))
        XCTAssertTrue(selection.label.hasSuffix(" · DEMO"), selection.label)
        selection.tap()
        let replay = app.buttons["replay-saved-session"]
        reveal(replay, in: app)
        XCTAssertTrue(replay.isEnabled)
        replay.tap()
        XCTAssertTrue(app.buttons["stop-replay-header"].waitForExistence(timeout: 8))
        XCTAssertTrue(app.staticTexts["REPLAY · DEMO recording"].waitForExistence(timeout: 5))
    }

    private func reveal(_ element: XCUIElement, in app: XCUIApplication, towardTop: Bool = false) {
        for _ in 0..<8 where !element.isHittable {
            if towardTop { app.swipeDown() } else { app.swipeUp() }
        }
        XCTAssertTrue(element.isHittable, element.debugDescription)
    }

    private func capture(_ app: XCUIApplication, _ name: String) {
        let artifact = XCTAttachment(screenshot: app.screenshot())
        artifact.name = name
        artifact.lifetime = .keepAlways
        add(artifact)
    }
}
