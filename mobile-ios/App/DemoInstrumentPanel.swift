import SwiftUI

struct DemoInstrumentPanel: View {
    let speed: Double?
    let rpm: Double?

    var body: some View {
        VStack(spacing: TelemetryTheme.Spacing.small) {
            DemoInstrumentDial(
                title: "Vehicle speed", unit: "km/h", maxValue: 280,
                value: speed, decimals: 1, valueID: "cockpit-demo-speed-value",
                artwork: "DemoSpeedometerFace"
            )
            DemoInstrumentDial(
                title: "Engine RPM", unit: "x1000 rpm", maxValue: 10,
                value: rpm.map { $0 / 1_000 }, decimals: 2, valueID: "cockpit-demo-rpm-value",
                artwork: nil
            )
        }
        .frame(maxWidth: .infinity)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("cockpit-demo-preview")
    }
}

private struct DemoInstrumentDial: View {
    let title: String
    let unit: String
    let maxValue: Double
    let value: Double?
    let decimals: Int
    let valueID: String
    let artwork: String?

    var body: some View {
        GeometryReader { proxy in
            let edge = min(proxy.size.width, proxy.size.height)
            ZStack {
                if let artwork {
                    // The CC0 source has a centered circular dial in a 920 x 512 image.
                    // See docs/third-party-ios-assets.md for its provenance and alignment.
                    Image(artwork)
                        .resizable()
                        .frame(width: edge * 920 / 486, height: edge * 512 / 486)
                        .frame(width: edge, height: edge)
                        .clipped()
                        .accessibilityHidden(true)
                } else {
                    DemoDialFace(maxValue: maxValue)
                }
                if let value, value.isFinite {
                    Canvas { context, size in
                        let center = CGPoint(x: size.width / 2, y: size.height * (artwork == nil ? 0.5 : 0.476))
                        let position = min(1, max(0, value / maxValue))
                        var pointer = Path()
                        pointer.move(to: center)
                        pointer.addLine(to: DemoDialFace.point(center, radius: edge * 0.34, fraction: position))
                        context.stroke(pointer, with: .color(.white), style: StrokeStyle(lineWidth: 2.5, lineCap: .round))
                        let hub = CGRect(x: center.x - 5, y: center.y - 5, width: 10, height: 10)
                        context.fill(Path(ellipseIn: hub), with: .color(.white))
                    }
                    .accessibilityHidden(true)
                }
                Text(verbatim: unit)
                    .font(.system(size: edge * 0.071, weight: .medium))
                    .position(x: edge / 2, y: edge * 0.34)
                Text(verbatim: formattedValue)
                    .font(.system(size: edge * (artwork == nil ? 0.164 : 0.14), weight: .bold, design: .rounded))
                    .monospacedDigit()
                    .position(x: edge / 2, y: edge * (artwork == nil ? 0.68 : 0.60))
                    .accessibilityIdentifier(valueID)
                Text(AppLocalization.text(title))
                    .font(.system(size: edge * 0.06, weight: .medium))
                    .position(x: edge / 2, y: edge * 0.81)
            }
            .foregroundStyle(.white)
            .frame(width: edge, height: edge)
        }
        .aspectRatio(1, contentMode: .fit)
        .frame(maxWidth: 220)
        .accessibilityElement(children: .contain)
    }

    private var formattedValue: String {
        guard let value, value.isFinite else { return "-" }
        return String(format: "%.*f", decimals, value)
    }
}

/// Static art is independent of signal values and can be replaced by a design asset.
private struct DemoDialFace: View {
    let maxValue: Double

    var body: some View {
        Canvas { context, size in
            let edge = min(size.width, size.height)
            let center = CGPoint(x: edge / 2, y: edge / 2)
            let border = CGRect(x: 3, y: 3, width: edge - 6, height: edge - 6)
            let ring = Path(ellipseIn: border)
            let rim = Color(red: 0.33, green: 0.64, blue: 0.84)
            context.fill(ring, with: .color(Color(red: 0.035, green: 0.09, blue: 0.17)))
            context.stroke(ring, with: .color(rim), lineWidth: 1)
            context.stroke(Path(ellipseIn: border.insetBy(dx: 6, dy: 6)), with: .color(rim), lineWidth: 2)

            for index in 0...50 {
                let fraction = Double(index) / 50
                let major = index.isMultiple(of: 5)
                var tick = Path()
                tick.move(to: Self.point(center, radius: edge * 0.454, fraction: fraction))
                tick.addLine(to: Self.point(center, radius: edge * (major ? 0.416 : 0.439), fraction: fraction))
                context.stroke(tick, with: .color(rim), lineWidth: major ? 2 : 1)
                if major {
                    let caption = Text(verbatim: String(Int((maxValue * fraction).rounded())))
                        .font(.system(size: edge * 0.057, weight: .semibold))
                        .foregroundStyle(.white)
                    context.draw(caption, at: Self.point(center, radius: edge * 0.365, fraction: fraction))
                }
            }
        }
        .accessibilityHidden(true)
    }

    static func point(_ center: CGPoint, radius: CGFloat, fraction: Double) -> CGPoint {
        let angle = (135 + 270 * fraction) * .pi / 180
        return CGPoint(x: center.x + radius * CGFloat(cos(angle)),
                       y: center.y + radius * CGFloat(sin(angle)))
    }
}
