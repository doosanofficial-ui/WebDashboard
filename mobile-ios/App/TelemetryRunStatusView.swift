import SwiftUI

/// Shared wording for mode, acquisition and independent recording/GPS state.
struct TelemetryRunStatusView: View {
    @Bindable var model: TelemetryModel

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(AppLocalization.text(TelemetryDisplayState.modeTitle(model.runMode, recordingMode: model.replayController.recordingMode)))
                .font(.subheadline.weight(.bold))
                .foregroundStyle(model.runMode == .demo ? TelemetryTheme.warning : TelemetryTheme.accent)
            Text(AppLocalization.text(stateSummary))
                .font(.caption)
                .foregroundStyle(TelemetryTheme.mutedText)
                .fixedSize(horizontal: false, vertical: true)
        }
        .accessibilityElement(children: .contain)
    }

    private var stateSummary: String {
        if model.runMode == .replay {
            return "Acquisition off · Recording off · " + recordedGPSStatus
        }
        let active = model.adapterStatus.localizedCaseInsensitiveContains("monitoring")
        let can = model.runMode == .demo ? (active ? "Synthetic CAN active" : "Synthetic CAN off")
            : (active ? "CAN collecting" : "CAN off")
        return can + " · " + (model.localRecordingEnabled ? "Recording on" : "Recording off")
            + " · " + (model.collecting ? "GPS collecting" : "GPS off")
    }

    private var recordedGPSStatus: String {
        // The display location excludes rejected fixes; the recorded snapshot does not.
        guard let latest = model.replayController.snapshot?.location else { return "No recorded GPS" }
        if let accuracy = latest.horizontalAccuracy, accuracy < 0 {
            return "Latest recorded fix not plottable"
        }
        return "Recorded GPS"
    }
}
