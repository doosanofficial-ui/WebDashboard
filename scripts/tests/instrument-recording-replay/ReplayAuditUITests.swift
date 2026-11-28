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

    func testRecordedRouteShowsAcceptedTimeAndRetainsRejectedRawFix() throws {
        #if !targetEnvironment(simulator)
        throw XCTSkip("Recorded route fixture is for an isolated Simulator app only")
        #else
        continueAfterFailure = false
        let app = XCUIApplication(bundleIdentifier: RecoveredInstrumentFixture.bundleID)
        app.launchArguments = ["--app-language", "en",
                               "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryL"]
        openReplay(app, sessionID: "offline-route-fixture")
        let route = app.otherElements["replay-analysis-route"]
        let fixes = route.staticTexts["Recorded fixes: 2"]
        let quality = route.staticTexts["Latest recorded fix not plottable"]
        reveal(quality, in: app)
        XCTAssertTrue(fixes.isHittable)
        XCTAssertTrue(app.staticTexts["Acquisition off · Recording off · Latest recorded fix not plottable"].exists,
                      "Replay header must distinguish a rejected raw fix from absent GPS")
        capture(app, "SYNTHETIC-session-route-05-end")

        let details = route.buttons["Recorded history details"]
        reveal(details, in: app, towardTop: true)
        details.tap()
        XCTAssertTrue(app.staticTexts["3 raw GPS rows · selected 5.0 seconds"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.staticTexts["Original source epoch: 704.1"].exists)
        XCTAssertTrue(app.staticTexts["Recorded horizontal accuracy: -1.0 m"].exists)
        capture(app, "SYNTHETIC-session-route-raw-fix")
        app.buttons["Done"].tap()

        let input = app.textFields["replay-seek-seconds"]
        reveal(input, in: app)
        input.tap()
        input.typeText("2.5")
        XCTAssertEqual(input.value as? String, "2.5")
        let go = app.buttons["replay-seek-go"]
        XCTAssertTrue(go.isHittable)
        go.tap()
        XCTAssertTrue(app.staticTexts["2.5 / 5.0 seconds"].waitForExistence(timeout: 5))
        reveal(route.staticTexts["Recorded fixes: 1"], in: app, towardTop: true)
        XCTAssertFalse(quality.exists)
        XCTAssertTrue(app.staticTexts["Acquisition off · Recording off · Recorded GPS"].exists)
        XCTAssertTrue(route.staticTexts["Recorded positions · not current position"].exists)
        capture(app, "SYNTHETIC-session-route-02-middle")

        let start = app.buttons["replay-seek-start"]
        reveal(start, in: app)
        start.tap()
        reveal(route.staticTexts["Recorded fixes: 0"], in: app, towardTop: true)
        XCTAssertTrue(route.staticTexts["No plottable recorded fixes at this time"].exists)
        XCTAssertTrue(app.staticTexts["Acquisition off · Recording off · No recorded GPS"].exists)
        capture(app, "SYNTHETIC-session-route-00-start")
        #endif
    }

    func testLatestRecordingShortcutSkipsNewerOpenRecording() throws {
        #if !targetEnvironment(simulator)
        throw XCTSkip("Recent recording fixture is for an isolated Simulator app only")
        #else
        continueAfterFailure = false
        let app = XCUIApplication(bundleIdentifier: RecoveredInstrumentFixture.bundleID)
        // Seed the open row after startup recovery; relaunching would close it.
        XCTAssertNotEqual(app.state, .notRunning, "Launch the isolated app before inserting the open fixture")
        app.activate()
        let sessions = app.tabBars.buttons["Sessions"]
        XCTAssertTrue(sessions.waitForExistence(timeout: 12))
        sessions.tap()
        XCTAssertTrue(app.navigationBars["Sessions"].waitForExistence(timeout: 5))
        let picker = app.buttons["saved-session-picker"]
        reveal(picker, in: app)
        picker.tap()
        let open = app.buttons["saved-session-synthetic-unfinished-latest"]
        XCTAssertTrue(open.waitForExistence(timeout: 5))
        XCTAssertTrue(open.label.hasSuffix(" · OPEN"), open.label)
        app.buttons["Cancel"].tap()
        for _ in 0..<4 { app.swipeDown() }
        let recent = app.buttons["replay-latest-saved-session"]
        XCTAssertTrue(recent.waitForExistence(timeout: 6), "The latest closed session must be directly accessible")
        XCTAssertTrue(recent.isHittable)
        XCTAssertTrue(recent.label.contains("DEMO"), recent.label)
        XCTAssertFalse(recent.label.contains("OPEN"), recent.label)
        capture(app, "SYNTHETIC-latest-closed-entry")
        recent.tap()
        XCTAssertTrue(app.buttons["stop-replay-header"].waitForExistence(timeout: 8))
        XCTAssertTrue(app.staticTexts["REPLAY · DEMO recording"].exists)
        XCTAssertEqual(app.staticTexts["session-replay-position"].value as? String, "5.0 of 5.0 seconds")
        let route = app.otherElements["replay-analysis-route"]
        XCTAssertTrue(route.staticTexts["Recorded fixes: 2"].exists, "The most recent closed route was not opened")
        XCTAssertFalse(recent.exists)
        capture(app, "SYNTHETIC-latest-closed-replay")
        #endif
    }

    func testLandscapeEditorKeepsResizeHandleAndInspectorReachable() throws {
        #if !targetEnvironment(simulator)
        throw XCTSkip("Dashboard fixture is for an isolated Simulator app only")
        #else
        continueAfterFailure = false
        let app = XCUIApplication(bundleIdentifier: RecoveredInstrumentFixture.bundleID)
        app.launchArguments = ["--app-language", "en",
                               "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryL"]
        XCUIDevice.shared.orientation = .portrait
        defer { XCUIDevice.shared.orientation = .portrait }
        app.launch()
        let edit = app.buttons["profile-edit-dashboard"]
        XCTAssertTrue(edit.waitForExistence(timeout: 10))
        edit.tap()
        XCTAssertTrue(app.buttons["undo-dashboard-layout"].waitForExistence(timeout: 5))
        XCUIDevice.shared.orientation = .landscapeLeft
        let window = app.windows.firstMatch
        let landscape = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            window.frame.width > window.frame.height
        }, object: app)
        XCTAssertEqual(XCTWaiter.wait(for: [landscape], timeout: 5), .completed)
        let card = app.descendants(matching: .any)
            .matching(identifier: "editor-widget-fixture-0").firstMatch
        XCTAssertTrue(card.waitForExistence(timeout: 5))
        let original = card.value as? String
        card.coordinate(withNormalizedOffset: .init(dx: 0.2, dy: 0.1)).tap()
        let handle = app.buttons["resize-dashboard-widget-fixture-0"]
        _ = handle.waitForExistence(timeout: 5)
        let canvas = app.scrollViews["dashboard-editor-scroll"]
        XCTAssertTrue(canvas.exists)
        let attachment = XCTAttachment(screenshot: window.screenshot())
        attachment.name = "SYNTHETIC-landscape-editor-selection"
        attachment.lifetime = .keepAlways
        add(attachment)
        XCTAssertTrue(handle.exists && canvas.frame.contains(handle.frame) && handle.isHittable,
                      "Selected resize handle must fit the visible landscape canvas")
        let inspector = app.scrollViews["dashboard-editor-inspector"]
        XCTAssertTrue(inspector.exists)
        XCTAssertLessThanOrEqual(canvas.frame.maxX, inspector.frame.minX)
        let pageActions = inspector.buttons["dashboard-inspector-page-actions"]
        XCTAssertTrue(pageActions.isHittable)
        XCTAssertTrue(inspector.buttons["dashboard-inspector-widget-actions"].isHittable)
        XCTAssertTrue(inspector.buttons["widget-configuration-disclosure"].isHittable)

        let neighbor = app.descendants(matching: .any)
            .matching(identifier: "editor-widget-fixture-1").firstMatch
        let neighborBefore = neighbor.value as? String
        let start = handle.coordinate(withNormalizedOffset: .init(dx: 0.5, dy: 0.5))
        let end = start.withOffset(.init(dx: card.frame.width / 2 + 4, dy: 0))
        start.press(forDuration: 0.2, thenDragTo: end, withVelocity: .slow, thenHoldForDuration: 0.2)
        let undo = app.buttons["undo-dashboard-layout"]
        let resized = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            guard let value = card.value as? String else { return false }
            return value.contains("size 3 by 2") && undo.isEnabled
        }, object: app)
        XCTAssertEqual(XCTWaiter.wait(for: [resized], timeout: 5), .completed)
        XCTAssertNotNil(neighborBefore)
        XCTAssertEqual(neighbor.value as? String, neighborBefore)
        let wider = XCTAttachment(screenshot: window.screenshot())
        wider.name = "SYNTHETIC-landscape-editor-resized"
        wider.lifetime = .keepAlways
        add(wider)
        undo.tap()
        XCTAssertEqual(card.value as? String, original)

        pageActions.tap()
        XCTAssertTrue(app.buttons["Add page"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.buttons["Add widget"].exists)
        XCTAssertEqual(card.value as? String, original)
        #endif
    }

    func testReplaySampleSliderInspectsRecordedRowsWithoutSeeking() throws {
        #if !targetEnvironment(simulator)
        throw XCTSkip("Recorded chart fixture is for an isolated Simulator app only")
        #else
        continueAfterFailure = false
        let app = XCUIApplication(bundleIdentifier: RecoveredInstrumentFixture.bundleID)
        app.launchArguments = ["--app-language", "en",
                               "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryL"]
        openReplay(app, sessionID: "offline-seek-fixture")
        let chart = app.otherElements["replay-analysis-history"]
        reveal(chart.staticTexts["Recorded samples: 2"], in: app)
        let value = chart.staticTexts["recorded-sample-value"]
        let time = chart.staticTexts["recorded-sample-seconds"]
        let cursor = app.staticTexts["session-replay-position"]
        XCTAssertEqual(cursor.value as? String, "5.0 of 5.0 seconds")
        let picker = chart.sliders["recorded-sample-slider"]
        reveal(picker, in: app)
        picker.adjust(toNormalizedSliderPosition: 1)
        XCTAssertTrue(value.waitForExistence(timeout: 4), "Sample slider must reveal the last stored row")
        XCTAssertEqual(value.label, "53.0 percent")
        XCTAssertEqual(time.label, "4.000 s")
        captureInspectedSample(chart, in: app, named: "SYNTHETIC-inspected-latest-with-slider")
        picker.adjust(toNormalizedSliderPosition: 0)
        XCTAssertEqual(value.label, "48.5 percent")
        XCTAssertEqual(time.label, "1.000 s")
        captureInspectedSample(chart, in: app, named: "SYNTHETIC-inspected-first-with-slider")
        XCTAssertEqual(cursor.value as? String, "5.0 of 5.0 seconds")
        let start = app.buttons["replay-seek-start"]
        reveal(start, in: app)
        start.tap()
        reveal(chart.staticTexts["Recorded samples: 0"], in: app, towardTop: true)
        XCTAssertFalse(value.exists, "A seek before every sample must clear its readout")
        #endif
    }

    private func captureInspectedSample(_ chart: XCUIElement, in app: XCUIApplication, named name: String) {
        let title = chart.staticTexts["HV SOC fixture"]
        let visibleTop = app.navigationBars.firstMatch.frame.maxY
        if !title.isHittable || title.frame.minY < visibleTop {
            let from = app.coordinate(withNormalizedOffset: .init(dx: 0.5, dy: 0.46))
            let to = app.coordinate(withNormalizedOffset: .init(dx: 0.5, dy: 0.71))
            from.press(forDuration: 0.04, thenDragTo: to, withVelocity: .slow, thenHoldForDuration: 0.2)
        }
        XCTAssertTrue(title.isHittable && title.frame.minY >= visibleTop, "Evidence must include the chart title")
        let value = chart.staticTexts["recorded-sample-value"]
        XCTAssertTrue(value.isHittable && value.frame.maxY < app.tabBars.firstMatch.frame.minY)
        capture(app, name)
    }

    private func openReplay(_ app: XCUIApplication) {
        openReplay(app, sessionID: RecoveredInstrumentFixture.sessionID)
    }

    private func openReplay(_ app: XCUIApplication, sessionID: String) {
        app.launch()
        let sessions = app.tabBars.buttons["Sessions"]
        XCTAssertTrue(sessions.waitForExistence(timeout: 12))
        sessions.tap()
        XCTAssertTrue(app.navigationBars["Sessions"].waitForExistence(timeout: 5))

        let picker = app.buttons["saved-session-picker"]
        reveal(picker, in: app)
        picker.tap()
        let selection = app.buttons["saved-session-" + sessionID]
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
