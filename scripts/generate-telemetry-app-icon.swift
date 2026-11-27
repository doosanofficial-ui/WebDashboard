import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

guard CommandLine.arguments.count == 2 else {
    fputs("Usage: swift scripts/generate-telemetry-app-icon.swift <output.png>\n", stderr)
    exit(64)
}

let space = CGColorSpace(name: CGColorSpace.sRGB)!
let ctx = CGContext(data: nil, width: 1024, height: 1024, bitsPerComponent: 8,
                    bytesPerRow: 0, space: space, bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
func color(_ r: CGFloat, _ g: CGFloat, _ b: CGFloat) -> CGColor {
    CGColor(red: r, green: g, blue: b, alpha: 1)
}
let background = CGGradient(colorsSpace: space, colors: [color(0.04, 0.085, 0.14),
                                                        color(0.07, 0.22, 0.29)] as CFArray,
                            locations: [0, 1])!
ctx.drawLinearGradient(background, start: CGPoint(x: 180, y: 160), end: CGPoint(x: 860, y: 970),
                       options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
let cx: CGFloat = 512, cy: CGFloat = 500
func point(_ radius: CGFloat, _ angle: CGFloat) -> CGPoint {
    CGPoint(x: cx + radius * cos(angle), y: cy + radius * sin(angle))
}
let left: CGFloat = 7 * .pi / 6
let right: CGFloat = -.pi / 6
ctx.setLineCap(.round)
ctx.setStrokeColor(color(0.14, 0.37, 0.43))
ctx.setLineWidth(24)
ctx.addArc(center: CGPoint(x:cx,y:cy), radius: 300, startAngle: left, endAngle: right, clockwise: true)
ctx.strokePath()
ctx.setStrokeColor(color(0.27, 0.89, 0.88))
ctx.setLineWidth(30)
ctx.addArc(center: CGPoint(x:cx,y:cy), radius: 300, startAngle: left, endAngle: .pi / 3, clockwise: true)
ctx.strokePath()
for i in 0...8 {
    let angle = left + (right - left) * CGFloat(i) / 8
    ctx.setLineWidth(i % 2 == 0 ? 12 : 8)
    ctx.setStrokeColor(i % 2 == 0 ? color(0.74, 0.92, 0.93) : color(0.29, 0.53, 0.61))
    ctx.move(to: point(222, angle))
    ctx.addLine(to: point(251, angle))
    ctx.strokePath()
}
ctx.setStrokeColor(color(0.95, 0.99, 0.98))
ctx.setLineWidth(27)
ctx.move(to: point(-37, .pi / 3))
ctx.addLine(to: point(191, .pi / 3))
ctx.strokePath()
ctx.setFillColor(color(0.27, 0.89, 0.88))
ctx.fillEllipse(in: CGRect(x: cx-26, y: cy-26, width: 52, height: 52))
ctx.setLineWidth(15)
ctx.setLineJoin(.round)
ctx.setStrokeColor(color(0.27, 0.89, 0.88))
for (i, point) in [(340, 283), (432, 283), (468, 330), (526, 248), (571, 283), (684, 283)].enumerated() {
    let p = CGPoint(x: point.0, y: point.1)
    if i == 0 { ctx.move(to: p) } else { ctx.addLine(to: p) }
}
ctx.strokePath()
let path = URL(fileURLWithPath: CommandLine.arguments[1])
let target = CGImageDestinationCreateWithURL(path as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(target, ctx.makeImage()!, nil)
guard CGImageDestinationFinalize(target) else { exit(1) }
