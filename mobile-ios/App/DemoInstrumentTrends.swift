import SwiftUI
import Charts

struct DemoInstrumentTrends: View {
    let points: [CanPoint]
    let now: Date
    let speedFresh: Bool
    let rpmFresh: Bool

    var body: some View {
        let oldest = now.addingTimeInterval(-60)
        let window = points.filter { oldest...now ~= $0.time }
        let start = min(window.first?.time ?? now, now.addingTimeInterval(-10))
        VStack(alignment: .leading, spacing: TelemetryTheme.Spacing.small) {
            Label(AppLocalization.text("Last 60 seconds"), systemImage: "clock")
                .font(.footnote.weight(.semibold))
                .foregroundStyle(TelemetryTheme.mutedText)
            DemoTrendCard(title: "Speed trend", unit: "km/h", key: "demo.speed",
                countID: "cockpit-trend-speed-count", tint: TelemetryTheme.accent,
                points: window, timeRange: start...now, fresh: speedFresh)
            DemoTrendCard(title: "RPM trend", unit: "rpm", key: "demo.rpm",
                countID: "cockpit-trend-rpm-count", tint: TelemetryTheme.warning,
                points: window, timeRange: start...now, fresh: rpmFresh)
        }
    }
}

private struct DemoTrendCard: View {
    let title: String
    let unit: String
    let key: String
    let countID: String
    let tint: Color
    let points: [CanPoint]
    let timeRange: ClosedRange<Date>
    let fresh: Bool

    private struct Sample: Identifiable {
        let id: UUID
        let time: Date
        let value: Double
        let segment: Int
    }

    var body: some View {
        let samples = samplesForChart()
        VStack(alignment: .leading, spacing: TelemetryTheme.Spacing.xSmall) {
            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 4) {
                    Text(AppLocalization.text(title))
                        .font(.headline)
                        .foregroundStyle(.white)
                    Text(verbatim: unit)
                        .font(.caption)
                        .foregroundStyle(TelemetryTheme.mutedText)
                }
                Spacer()
                VStack(alignment: .trailing, spacing: 4) {
                    Text(verbatim: String(samples.count))
                        .font(.subheadline.monospacedDigit())
                        .foregroundStyle(tint)
                        .accessibilityIdentifier(countID)
                    Text(AppLocalization.text("Samples"))
                        .font(.caption)
                        .foregroundStyle(TelemetryTheme.mutedText)
                }
            }
            if samples.isEmpty {
                Text(AppLocalization.text("Waiting for samples"))
                    .font(.subheadline)
                    .foregroundStyle(TelemetryTheme.mutedText)
                    .frame(maxWidth: .infinity, minHeight: 118)
            } else {
                if !fresh {
                    TelemetryStatusBadge(title: "Stale", color: TelemetryTheme.warning, symbol: "pause.fill")
                }
                Chart {
                    ForEach(samples) { sample in
                        LineMark(
                            x: .value("Time", sample.time),
                            y: .value(unit, sample.value),
                            series: .value("Segment", sample.segment)
                        )
                        .foregroundStyle(tint)
                        .lineStyle(StrokeStyle(lineWidth: 2, lineCap: .round, lineJoin: .round))
                    }
                    if let newest = samples.last {
                        PointMark(x: .value("Time", newest.time), y: .value(unit, newest.value))
                            .foregroundStyle(tint)
                            .symbolSize(24)
                    }
                }
                .chartXScale(domain: timeRange)
                .chartYScale(domain: .automatic(includesZero: false))
                .chartXAxis {
                    AxisMarks(values: .automatic(desiredCount: 4)) { _ in
                        AxisGridLine().foregroundStyle(TelemetryTheme.grid)
                        AxisValueLabel(format: .dateTime.minute().second())
                            .foregroundStyle(TelemetryTheme.mutedText)
                    }
                }
                .chartYAxis {
                    AxisMarks(position: .leading, values: .automatic(desiredCount: 4)) { _ in
                        AxisGridLine().foregroundStyle(TelemetryTheme.grid)
                        AxisValueLabel().foregroundStyle(TelemetryTheme.mutedText)
                    }
                }
                .frame(height: 118)
                .accessibilityLabel(AppLocalization.text(title))
            }
        }
        .telemetrySurface(.standard)
    }

    private func samplesForChart() -> [Sample] {
        var previous: Date?
        var segment = 0
        return points.compactMap { point in
            guard let value = point.signals[key], value.isFinite else {
                previous = nil
                return nil
            }
            // The mock stream expires samples at 0.5 s; don't draw across a longer gap.
            let continuous = previous.map { (0...0.5).contains(point.time.timeIntervalSince($0)) } ?? false
            if !continuous { segment += 1 }
            previous = point.time
            return Sample(id: point.id, time: point.time, value: value, segment: segment)
        }
    }
}
