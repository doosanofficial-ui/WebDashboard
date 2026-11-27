import SwiftUI

struct CockpitStartActions: View {
    let openAdapterSetup: () -> Void
    let startDemo: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: TelemetryTheme.Spacing.small) {
            Label(AppLocalization.text("Adapter disconnected"), systemImage: "cable.connector")
                .font(.headline)
            Text(AppLocalization.text("Set up an adapter for live data, or try synthetic data without a vehicle."))
                .font(.subheadline)
                .foregroundStyle(TelemetryTheme.mutedText)
                .fixedSize(horizontal: false, vertical: true)
            ViewThatFits(in: .horizontal) {
                HStack(spacing: TelemetryTheme.Spacing.small) {
                    setupButton.fixedSize(horizontal: true, vertical: false)
                    demoButton.fixedSize(horizontal: true, vertical: false)
                }
                VStack(alignment: .leading, spacing: TelemetryTheme.Spacing.xSmall) {
                    setupButton
                    demoButton
                }
            }
        }
        .telemetrySurface(.raised)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("cockpit-start-actions")
    }

    private var setupButton: some View {
        Button(action: openAdapterSetup) {
            Label(AppLocalization.text("Set up adapter"), systemImage: "slider.horizontal.3")
                .frame(minHeight: 44)
                .foregroundStyle(TelemetryTheme.background)
        }
        .buttonStyle(.borderedProminent)
        .accessibilityIdentifier("cockpit-open-setup")
    }

    private var demoButton: some View {
        Button(action: startDemo) {
            Label(AppLocalization.text("Try demo"), systemImage: "play.circle")
                .frame(minHeight: 44)
        }
        .buttonStyle(.bordered)
        .accessibilityIdentifier("cockpit-start-demo")
    }
}
