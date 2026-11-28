import XCTest

/// Uses only the verification runner's disposable Simulator and synthetic profile.
final class DashboardEditingUITests: XCTestCase {
    override func setUpWithError() throws { continueAfterFailure = false }
    override func tearDown() { XCUIDevice.shared.orientation = .portrait; super.tearDown() }
    private func openEditor(_ app: XCUIApplication) {
        XCUIDevice.shared.orientation = .portrait
        app.launchArguments += ["--app-language", "en"]; app.launch()
        let edit = app.buttons["profile-edit-dashboard"]
        XCTAssertTrue(edit.waitForExistence(timeout: 10)); edit.tap()
        XCTAssertTrue(app.buttons["undo-dashboard-layout"].waitForExistence(timeout: 5))
    }
    private func widget(_ id: String, _ app: XCUIApplication) -> XCUIElement {
        app.descendants(matching: .any).matching(identifier: "editor-widget-" + id).firstMatch
    }
    private func capture(_ app: XCUIApplication, _ name: String) {
        let image = XCTAttachment(screenshot: app.screenshot()); image.name = name; image.lifetime = .keepAlways; add(image)
        let ax = XCTAttachment(string: app.debugDescription); ax.name = name + "-AX"; ax.lifetime = .keepAlways; add(ax)
        if name == "magnetic-landscape-release" || name == "magnetic-landscape-undone" {
            // Keep the original whole-app capture. Its AX bounds can include an
            // off-window Other; the window capture distinguishes that from clipping
            // in the presented editor without changing the drag or undo assertions.
            let window = app.windows.firstMatch
            let windowImage = window.screenshot()
            let presented = XCTAttachment(screenshot: windowImage)
            presented.name = name + "-window"
            presented.lifetime = .keepAlways; add(presented)
            let snapshot = try? app.snapshot()
            let observedWindow = window.frame
            let captureBounds: [String: Any] = [
                "appSnapshotAvailable": snapshot != nil,
                "windowFrame": [observedWindow.minX, observedWindow.minY,
                                observedWindow.width, observedWindow.height],
                "windowScreenshotSize": [windowImage.image.size.width, windowImage.image.size.height],
                "appSnapshotFrame": snapshot.map { [$0.frame.minX, $0.frame.minY,
                                                    $0.frame.width, $0.frame.height] } ?? [],
                "scope": "Sequential captures of the same editor state; not an atomic app/window/AX transaction"
            ]
            if let data = try? JSONSerialization.data(withJSONObject: captureBounds, options: [.sortedKeys]) {
                let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
                attachment.name = name + "-capture-bounds"
                attachment.lifetime = .keepAlways; add(attachment)
            }
            XCTAssertGreaterThan(windowImage.image.size.width, windowImage.image.size.height,
                "Landscape visual evidence must include the presented app window")
        }
    }
    func testSelectedCardKeepsConfigurationAvailableOnDemand() throws {
        let app = XCUIApplication(); app.launchArguments += ["--app-language", "en"]; app.launch(); capture(app, "SYNTHETIC-concept-live-idle"); openEditor(app)
        let active = widget("fixture-0", app); XCTAssertTrue(active.waitForExistence(timeout: 5)); active.tap()
        let configuration = app.buttons["widget-configuration-disclosure"]
        XCTAssertTrue(configuration.waitForExistence(timeout: 5))
        XCTAssertFalse(app.buttons["apply-widget-configuration"].isHittable)
        configuration.tap()
        XCTAssertTrue(app.buttons["apply-widget-configuration"].waitForExistence(timeout: 5))
        configuration.tap()
        XCTAssertFalse(app.buttons["apply-widget-configuration"].isHittable)
        XCTAssertFalse(app.buttons["undo-dashboard-layout"].isEnabled)
        let image = XCTAttachment(screenshot: app.screenshot()); image.name = "SYNTHETIC-concept-editor-compact"
        image.lifetime = .keepAlways; add(image)
        try DashboardNumericInputUIChecks.verifyRecovery(app, owner: self, name: "EN-default")
        app.terminate()
        let korean = XCUIApplication()
        korean.launchArguments = ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXXXL",
                                  "-AppleLanguages", "(ko)", "-AppleLocale", "ko_KR", "--app-language", "ko"]
        defer { XCUIDevice.shared.orientation = .portrait }
        try DashboardNumericInputUIChecks.verifyRecovery(korean, owner: self,
            name: "KR-AX5-landscape", korean: true, landscape: true)
        korean.terminate()
    }

    func testMoveReleaseUndoRedoAndReentryPreserveNeighbor() {
        let app = XCUIApplication(); openEditor(app)
        let active = widget("fixture-0", app); let neighbor = widget("fixture-1", app)
        XCTAssertTrue(active.waitForExistence(timeout: 5))
        let before = active.value as? String; let neighborBefore = neighbor.value as? String
        XCTAssertNotNil(before)
        let start = active.coordinate(withNormalizedOffset: .init(dx: 0.4, dy: 0.3))
        start.press(forDuration: 0.2, thenDragTo: start.withOffset(.init(dx: active.frame.width / 2 + 4, dy: 0)), withVelocity: .slow, thenHoldForDuration: 0.2)
        let undo = app.buttons["undo-dashboard-layout"]
        XCTAssertTrue(undo.isEnabled)
        let moved = active.value as? String; XCTAssertNotEqual(moved, before)
        XCTAssertEqual(neighbor.value as? String, neighborBefore)
        capture(app, "magnetic-move-release")
        undo.tap(); XCTAssertEqual(active.value as? String, before)
        app.buttons["redo-dashboard-layout"].tap(); XCTAssertEqual(active.value as? String, moved)
        app.buttons["Done"].tap(); app.buttons["profile-edit-dashboard"].tap()
        XCTAssertEqual(widget("fixture-0", app).value as? String, moved)
        app.buttons["undo-dashboard-layout"].tap()
        XCTAssertEqual(widget("fixture-0", app).value as? String, before)
    }
    func testResizeReleaseUndoPreserveNeighbor() {
        let app = XCUIApplication(); openEditor(app)
        let active = widget("fixture-0", app); let neighbor = widget("fixture-1", app)
        XCTAssertTrue(active.waitForExistence(timeout: 5)); active.tap()
        let before = active.value as? String; let neighborBefore = neighbor.value as? String
        let handle = app.buttons["resize-dashboard-widget-fixture-0"]
        XCTAssertTrue(handle.waitForExistence(timeout: 5))
        let start = handle.coordinate(withNormalizedOffset: .init(dx: 0.5, dy: 0.5))
        start.press(forDuration: 0.2, thenDragTo: start.withOffset(.init(dx: active.frame.width / 2 + 4, dy: 0)), withVelocity: .slow, thenHoldForDuration: 0.2)
        XCTAssertNotEqual(active.value as? String, before)
        XCTAssertEqual(neighbor.value as? String, neighborBefore)
        capture(app, "magnetic-resize-release")
        app.buttons["undo-dashboard-layout"].tap(); XCTAssertEqual(active.value as? String, before)
    }
    func testOverlappingResizeKeepsSelectedHandleUsableForNextResize() {
        let app = XCUIApplication(); openEditor(app)
        let active = widget("fixture-0", app); let neighbor = widget("fixture-1", app)
        XCTAssertTrue(active.waitForExistence(timeout: 5)); active.tap()
        let before = active.value as? String; let neighborBefore = neighbor.value as? String
        let handle = app.buttons["resize-dashboard-widget-fixture-0"]
        let column = (active.frame.width + 8) / 2
        var start = handle.coordinate(withNormalizedOffset: .init(dx: 0.5, dy: 0.5))
        start.press(forDuration: 0.2, thenDragTo: start.withOffset(.init(dx: column, dy: 0)), withVelocity: .slow, thenHoldForDuration: 0.2)
        let expanded = active.value as? String; XCTAssertNotEqual(expanded, before)
        XCTAssertEqual(neighbor.value as? String, neighborBefore)
        capture(app, "overlapping-resize-before-second-drag")
        XCTAssertTrue(handle.isHittable, "Selected card's resize handle must remain reachable above a neighbor")
        start = handle.coordinate(withNormalizedOffset: .init(dx: 0.5, dy: 0.5))
        start.press(forDuration: 0.2, thenDragTo: start.withOffset(.init(dx: -column, dy: 0)), withVelocity: .slow, thenHoldForDuration: 0.2)
        XCTAssertEqual(active.value as? String, before)
        XCTAssertEqual(neighbor.value as? String, neighborBefore)
        app.buttons["undo-dashboard-layout"].tap(); XCTAssertEqual(active.value as? String, expanded)
        app.buttons["undo-dashboard-layout"].tap(); XCTAssertEqual(active.value as? String, before)
    }

    func testLandscapeMoveUsesCurrentMeasuredGeometry() {
        let app = XCUIApplication(); openEditor(app)
        XCUIDevice.shared.orientation = .landscapeLeft
        let rotated = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in app.frame.width > app.frame.height }, object: app)
        XCTAssertEqual(XCTWaiter.wait(for: [rotated], timeout: 5), .completed)
        let active = widget("fixture-0", app); XCTAssertTrue(active.waitForExistence(timeout: 5))
        let before = active.value as? String
        XCTAssertTrue(before != nil, "The original card position must be readable")
        let start = active.coordinate(withNormalizedOffset: .init(dx: 0.3, dy: 0.2))
        let frame = active.frame
        let offset = CGVector(dx: frame.width / 2 + 4, dy: 0)
        let end = start.withOffset(offset)
        start.press(forDuration: 0.2, thenDragTo: end, withVelocity: .slow, thenHoldForDuration: 0.2)
        let undo = app.buttons["undo-dashboard-layout"]
        var undoEnabled = undo.isEnabled
        var moved = active.value as? String
        // Reuse the original frame; these derived points add no pre-gesture AX query.
        let derivedStart = CGPoint(x: frame.minX + frame.width * 0.3, y: frame.minY + frame.height * 0.2)
        let observation: [String: Any] = [
            "schemaVersion": 1, "test": "testLandscapeMoveUsesCurrentMeasuredGeometry",
            "coordinateSource": "Derived from original frame; gesture coordinates remain element-relative",
            "frame": ["x": frame.minX, "y": frame.minY, "width": frame.width, "height": frame.height],
            "startNormalized": ["dx": 0.3, "dy": 0.2], "dragOffset": ["dx": offset.dx, "dy": offset.dy],
            "derivedStart": ["x": derivedStart.x, "y": derivedStart.y],
            "derivedEnd": ["x": derivedStart.x + offset.dx, "y": derivedStart.y + offset.dy],
            "valueBefore": before.map { $0 as Any } ?? NSNull(), "undoEnabled": undoEnabled,
            "valueAfter": moved.map { $0 as Any } ?? NSNull()
        ]
        if let data = try? JSONSerialization.data(withJSONObject: observation, options: [.sortedKeys]),
           let json = String(data: data, encoding: .utf8) {
            print("LANDSCAPE_LAYOUT_OBSERVATION " + json)
            let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
            attachment.name = "SYNTHETIC-magnetic-landscape-geometry"
            attachment.lifetime = .keepAlways; add(attachment)
        }
        // The toolbar and card can publish their accessibility updates separately.
        if !undoEnabled || moved == nil || moved == before {
            let released = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
                moved = active.value as? String
                undoEnabled = undo.isEnabled
                return undoEnabled && moved != nil && moved != before
            }, object: app)
            _ = XCTWaiter.wait(for: [released], timeout: 5)
        }
        XCTAssertTrue(undoEnabled, "Undo did not become available after the drag")
        XCTAssertTrue(moved != nil, "The released card position must be readable")
        XCTAssertNotEqual(moved, before, "The landscape drag must commit a different position")
        capture(app, "magnetic-landscape-release")
        undo.tap()
        XCTAssertEqual(active.value as? String, before)
        capture(app, "magnetic-landscape-undone")
    }
}
