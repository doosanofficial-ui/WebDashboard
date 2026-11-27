import Foundation
import TelemetryCore

private struct VerificationError: Error, CustomStringConvertible {
    let description: String
}

private struct EventName: Decodable {
    let name: String
}

/// Read-only check of the Core replay engine against an actual synthetic app export.
@main
struct InstrumentRecordingReplayCheck {
    static func main() async throws {
        let args = CommandLine.arguments
        guard args.count == 4 else {
            throw VerificationError(description: "Expected <closed-db> <native-csv> <session-id>")
        }
        let sessionID = args[3]
        let archive = try MeasurementArchive(path: URL(fileURLWithPath: args[1]))
        let recording = try await archive.load(sessionID: sessionID)
        let nativeCSV = try Data(contentsOf: URL(fileURLWithPath: args[2]))
        let reexported = try await archive.exportCSV(sessionID: sessionID)
        guard recording.session.mode == .demo, recording.session.endedAt != nil, reexported == nativeCSV else {
            throw VerificationError(description: "Expected byte-for-byte CSV from the same closed DEMO session")
        }

        let targets: Set<String> = ["demo.speed", "demo.rpm"]
        let decoder = JSONDecoder()
        var lastSamples: [String: DecodedSignalSample] = [:]
        var mark: Double?
        for row in recording.measurements {
            let data = Data(row.payloadJSON.utf8)
            if row.kind == "SIGNAL" {
                let sample = try decoder.decode(DecodedSignalSample.self, from: data)
                if targets.contains(sample.signalID) { lastSamples[sample.signalID] = sample }
            } else if row.kind == "SYSTEM",
                      (try? decoder.decode(EventName.self, from: data))?.name == "MARK" {
                mark = row.sourceTimestamp
            }
        }

        let timeline = try await MeasurementReplay.timeline(recording)
        let start = try await timeline.snapshot(at: 0)
        let end = try await timeline.snapshot(at: timeline.duration)
        guard timeline.duration > 0, timeline.measurementCount == recording.measurements.count,
              !start.signals.contains(where: { targets.contains($0.signalID) }),
              mark != nil, start.markTimestamp == nil, end.markTimestamp == mark else {
            throw VerificationError(description: "Unexpected initial or final recorded-time state")
        }
        for key in targets.sorted() {
            guard let expected = lastSamples[key],
                  let restored = end.signals.first(where: { $0.signalID == key }),
                  restored.value == expected.value, restored.rawValue == expected.rawValue,
                  restored.unit == expected.unit, restored.source == .demo,
                  restored.frameSequence == expected.frameSequence,
                  restored.receivedAtEpoch == expected.receivedAtEpoch,
                  restored.receivedAtMonotonicNanos == expected.receivedAtMonotonicNanos else {
                throw VerificationError(description: "Replay did not restore the recorded sample for \(key)")
            }
            print("\(key): \(expected.value) \(restored.unit), source=demo")
        }
        print("PASS: \(timeline.measurementCount) rows; exact CSV re-export; no future samples or MARK at seek 0; both samples and MARK restored at end")
    }
}
