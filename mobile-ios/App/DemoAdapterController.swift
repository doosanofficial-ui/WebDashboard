import Foundation
import TelemetryCore

@MainActor
final class DemoAdapterController {
    enum Preset { case signal, instrumentPanel }

    var onState: ((String) -> Void)?
    var onFrame: ((CANFrame, [DecodedCANSignal]) -> Void)?

    private var transport: MockCANTransport?
    private var session: ELM327Session?
    private var task: Task<Void, Never>?
    private var generation = UUID()

    private static let signalDefinition = try? SignalDefinition(
            id: "demo.signal",
            name: "Demo Signal",
            canID: 0x123,
            isExtended: false,
            startBit: 0,
            bitLength: 16,
            byteOrder: .intel,
            isSigned: false,
            factor: 0.1,
            offset: 0,
            minimum: 0,
            maximum: 6553.5,
            unit: "demo",
            timeout: 0.5
    )

    private static let speedDefinition = try? SignalDefinition(
        id: "demo.speed", name: "Vehicle speed", canID: 0x123, isExtended: false,
        startBit: 16, bitLength: 16, byteOrder: .intel, isSigned: false,
        factor: 0.1, offset: 0, minimum: 0, maximum: 280, unit: "km/h", timeout: 0.5
    )

    private static let rpmDefinition = try? SignalDefinition(
        id: "demo.rpm", name: "Engine RPM", canID: 0x123, isExtended: false,
        startBit: 32, bitLength: 16, byteOrder: .intel, isSigned: false,
        factor: 1, offset: 0, minimum: 0, maximum: 10000, unit: "rpm", timeout: 0.5
    )

    static func definitions(for preset: Preset) -> [SignalDefinition] {
        guard let signalDefinition else { return [] }
        switch preset {
        case .signal: return [signalDefinition]
        case .instrumentPanel:
            guard let speedDefinition, let rpmDefinition else { return [] }
            return [signalDefinition, speedDefinition, rpmDefinition]
        }
    }

    func start(preset: Preset = .signal) {
        stop()
        let definitions = Self.definitions(for: preset)
        guard !definitions.isEmpty, let pipeline = try? CANSignalPipeline(definitions: definitions) else {
            onState?("Demo adapter profile invalid")
            return
        }
        let currentGeneration = UUID()
        generation = currentGeneration
        let transport = MockCANTransport()
        let session = ELM327Session(transport: transport, sourceAdapter: "demo", sourceTransport: "mock")
        self.transport = transport
        self.session = session
        onState?("Demo adapter starting")

        task = Task { [weak self] in
            guard let self else { return }
            let stream = await session.frames()
            let reader = Task { [weak self] in
                for await frame in stream {
                    guard let self, self.generation == currentGeneration else { continue }
                    let batch = pipeline.decode(frame)
                    guard batch.count == definitions.count else { continue }
                    self.onFrame?(frame, batch)
                }
            }
            do {
                let start = Task { try await session.start() }
                try await waitForWrites(1, transport: transport)
                await transport.push(Data("OK\r>".utf8))
                try await waitForWrites(2, transport: transport)
                await transport.push(Data("OK\r>".utf8))
                try await waitForWrites(3, transport: transport)
                await transport.push(Data("OK\r>".utf8))
                try await start.value
                guard self.generation == currentGeneration else { return }
                onState?("Demo adapter monitoring")

                var tick = 0
                while !Task.isCancelled && self.generation == currentGeneration {
                    let phase = tick % 300
                    var words = [UInt16(1_000 + phase * 5)]
                    if case .instrumentPanel = preset {
                        words.append(UInt16(600 + phase * 3))
                        words.append(UInt16(2_200 + (phase % 80) * 31))
                    }
                    let payload = words.map { String(format: "%02X %02X", $0 & 0xFF, $0 >> 8) }
                        .joined(separator: " ")
                    await transport.push(Data(String(format: "123 %02X %@\r", words.count * 2, payload).utf8))
                    tick += 1
                    try await Task.sleep(nanoseconds: 100_000_000)
                }
            } catch is CancellationError {
                // Stop is an expected terminal path.
            } catch {
                onState?("Demo adapter error")
            }
            reader.cancel()
            await session.stop()
            if self.generation == currentGeneration { onState?("Demo adapter stopped") }
        }
    }

    func stop() {
        generation = UUID()
        task?.cancel()
        task = nil
        session = nil
        transport = nil
        onState?("Adapter disconnected")
    }

    private func waitForWrites(_ count: Int, transport: MockCANTransport) async throws {
        for _ in 0..<100 {
            if await transport.writes().count >= count { return }
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        throw CancellationError()
    }
}
