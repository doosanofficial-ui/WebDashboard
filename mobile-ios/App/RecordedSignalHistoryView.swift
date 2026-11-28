import SwiftUI
import Charts
import TelemetryCore

struct RecordedSignalHistoryView: View {
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    @State private var inspectedSampleID: MeasurementReplay.RecordedMeasurementID?
    let title: String
    let history: MeasurementReplay.SignalHistory?
    let comparisonObservations: Bool
    let allowsSampleInspection: Bool

    init(title: String, history: MeasurementReplay.SignalHistory?, comparisonObservations: Bool = false,
         allowsSampleInspection: Bool = false) {
        self.title = title
        self.history = history
        self.comparisonObservations = comparisonObservations
        self.allowsSampleInspection = allowsSampleInspection
    }

    var body: some View {
        let units = Set(history?.samples.map(\.unit) ?? [])
        RecordedHistoryCard(title: title) {
            if units.count > 1 {
                Text(AppLocalization.text("Recorded units changed · separate scales required")).font(.caption)
            } else if let history, !history.samples.isEmpty {
                if comparisonObservations {
                    historyChart(history)
                        .chartXAxis(.automatic).chartYAxis(.automatic)
                        .chartXAxisLabel(AppLocalization.text("Recorded seconds"))
                        .chartYAxisLabel(units.first.flatMap { $0.isEmpty ? nil : $0 } ?? AppLocalization.text("no unit"))
                } else {
                    historyChart(history).chartXAxis(.hidden).chartYAxis(.hidden)
                }
            } else {
                Text(AppLocalization.text("No recorded samples in this window")).font(.caption)
            }
        } summary: {
            VStack(alignment: .leading, spacing: 2) {
                summaryLayout {
                    Text(AppLocalization.text("Recorded samples: \(history?.samples.count ?? 0)")).font(.caption)
                    if let history {
                        Text(AppLocalization.text(String(format: "%.1f–%.1f recorded seconds · %@", history.startSeconds,
                            history.endSeconds, units.count > 1 ? AppLocalization.text("multiple units") : (units.first ?? AppLocalization.text("no unit")))))
                            .font(.caption2).foregroundStyle(TelemetryTheme.mutedText)
                    }
                }
                Text(AppLocalization.text("Historical freshness unknown")).font(.caption2).foregroundStyle(TelemetryTheme.mutedText)
                if allowsSampleInspection, units.count == 1, let history, !history.samples.isEmpty {
                    sampleReadout(history)
                }
            }
        } details: {
            VStack(alignment: .leading, spacing: 12) {
                if let history {
                    Text(AppLocalization.text("\(history.samples.count) displayed of \(history.totalSamplesInWindow) original samples in this window"))
                    if history.truncated { Text(AppLocalization.text("Latest 600 original samples are shown")) }
                    if Set(history.samples.map(\.source)).count > 1 {
                        Text(AppLocalization.text(comparisonObservations ? "Recorded sources retained" : "Recorded sources changed · lines separated"))
                    }
                    if comparisonObservations {
                        Text(AppLocalization.text("Recorded observations only. Gaps are not filled or interpolated."))
                    } else {
                        Text(AppLocalization.text("Lines connect recorded observations. Original measurement times and units are preserved."))
                    }
                }
            }
        }
        .onChange(of: history?.endSeconds) { _, _ in inspectedSampleID = nil }
        .onChange(of: history?.samples.last?.id) { _, _ in inspectedSampleID = nil }
    }

    private var inspectedSample: MeasurementReplay.RecordedSignalPoint? {
        guard allowsSampleInspection, let inspectedSampleID else { return nil }
        return history?.samples.first { $0.id == inspectedSampleID }
    }

    private func historyChart(_ history: MeasurementReplay.SignalHistory) -> some View {
        Chart {
            ForEach(history.samples) { point in
                if !comparisonObservations {
                    LineMark(x: .value("Recorded seconds", point.elapsedSeconds), y: .value("Value", point.value),
                             series: .value("Recorded source segment", point.sourceSegment))
                        .foregroundStyle(TelemetryTheme.accent)
                }
                PointMark(x: .value("Recorded seconds", point.elapsedSeconds), y: .value("Value", point.value))
                    .foregroundStyle(TelemetryTheme.accent)
            }
            if let sample = inspectedSample {
                RuleMark(x: .value("Recorded seconds", sample.elapsedSeconds))
                    .foregroundStyle(TelemetryTheme.warning.opacity(0.75))
                    .lineStyle(StrokeStyle(dash: [4, 4]))
                PointMark(x: .value("Recorded seconds", sample.elapsedSeconds), y: .value("Value", sample.value))
                    .symbolSize(100)
                    .foregroundStyle(TelemetryTheme.warning)
            }
        }
        .chartXScale(domain: history.startSeconds...(history.endSeconds > history.startSeconds ? history.endSeconds : history.startSeconds + 1))
    }

    private func sampleReadout(_ history: MeasurementReplay.SignalHistory) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            if let sample = inspectedSample {
                Text(AppLocalization.text("Inspected sample"))
                    .font(.caption2.weight(.semibold)).foregroundStyle(TelemetryTheme.warning)
                Text(sample.unit.isEmpty ? String(sample.value) : "\(sample.value) \(sample.unit)")
                    .font(.subheadline.monospacedDigit().weight(.semibold))
                    .accessibilityIdentifier("recorded-sample-value")
                Text(String(format: "%.3f s", sample.elapsedSeconds))
                    .font(.caption.monospacedDigit()).foregroundStyle(TelemetryTheme.mutedText)
                    .accessibilityIdentifier("recorded-sample-seconds")
            } else {
                Text(AppLocalization.text("Choose a sample to inspect"))
                    .font(.caption).foregroundStyle(TelemetryTheme.mutedText)
            }
            if history.samples.count > 1 {
                Slider(value: Binding(
                    get: { Double(history.samples.firstIndex { $0.id == inspectedSampleID } ?? 0) },
                    set: { index in
                        inspectedSampleID = history.sample(atInspectionIndex: index)?.id
                    }
                ), in: 0...Double(history.samples.count - 1), step: 1) {
                    Text(AppLocalization.text("Inspect sample"))
                }
                .accessibilityIdentifier("recorded-sample-slider")
            } else if inspectedSample == nil {
                Button(AppLocalization.text("Inspect sample")) {
                    inspectedSampleID = history.samples.first?.id
                }
                .buttonStyle(.borderless)
            }
        }
        .padding(.top, 5)
    }

    private var summaryLayout: AnyLayout {
        dynamicTypeSize.isAccessibilitySize ? AnyLayout(VStackLayout(alignment: .leading, spacing: 2))
            : AnyLayout(HStackLayout(alignment: .firstTextBaseline, spacing: 8))
    }
}
