import XCTest
@testable import TelemetryCore

final class RecordedSignalSelectionTests: XCTestCase {
    private func sample(_ sequence: Int64, at seconds: Double, value: Double) -> MeasurementReplay.RecordedSignalPoint {
        let row = PersistedMeasurement(sequence: sequence, sessionID: "synthetic", kind: "SIGNAL",
            sourceTimestamp: seconds, receivedAtEpoch: seconds, receivedAtMonotonicNanos: 0, payloadJSON: "{}")
        return .init(elapsedSeconds: seconds, value: value, unit: "percent",
            source: .init(kind: "demo", adapter: nil, transport: nil), sourceSegment: 0, measurement: row)
    }

    private func history(_ samples: [MeasurementReplay.RecordedSignalPoint]) -> MeasurementReplay.SignalHistory {
        .init(samples: samples, totalSamplesInWindow: samples.count, startSeconds: 0, endSeconds: 5)
    }

    func testSelectsOnlyAnOriginalObservation() {
        let early = sample(1, at: 1, value: 48.5)
        let late = sample(2, at: 4, value: 53)
        let recorded = history([early, late])
        XCTAssertEqual(recorded.sample(atInspectionIndex: 0), early)
        XCTAssertEqual(recorded.sample(atInspectionIndex: 0.51), late)
        XCTAssertEqual(recorded.sample(atInspectionIndex: 1), late)
    }

    func testSelectsEachRowWhenSeveralShareOneTimestamp() {
        let earlier = sample(2, at: 4, value: 51)
        let latest = sample(3, at: 4, value: 53)
        let recorded = history([earlier, latest])
        XCTAssertEqual(recorded.sample(atInspectionIndex: 0), earlier)
        XCTAssertEqual(recorded.sample(atInspectionIndex: 1), latest)
    }

    func testDoesNotSelectOutsideVisibleWindowOrFromAnEmptyHistory() {
        let recorded = history([sample(1, at: 1, value: 48.5)])
        XCTAssertNotNil(recorded.sample(atInspectionIndex: 0))
        for outside in [-0.01, 0.01, .nan, .infinity] {
            XCTAssertNil(recorded.sample(atInspectionIndex: outside))
        }
        XCTAssertNil(history([]).sample(atInspectionIndex: 0))
    }
}
