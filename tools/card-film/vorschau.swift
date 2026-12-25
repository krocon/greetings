// Baut das Vorschaubild einer Karte (1200 x 630) aus einem Querformat-Standbild und drei Zeilen Text.
// Aufruf: swift vorschau.swift STANDBILD.png SCHRIFT.woff2 AUSGABE.jpg "Zeile 1" "Zeile 2" "Zeile 3"
import AppKit
import CoreText

let args = CommandLine.arguments
guard args.count >= 5 else { fatalError("Aufruf: vorschau.swift STANDBILD SCHRIFT AUSGABE ZEILEN...") }
let lines = Array(args[4...])
let width = 1200, height = 630

guard let source = NSImage(contentsOfFile: args[1]), let image = source.cgImage(forProposedRect: nil, context: nil, hints: nil) else { fatalError("Standbild fehlt") }
guard let found = CTFontManagerCreateFontDescriptorsFromURL(URL(fileURLWithPath: args[2]) as CFURL) as? [CTFontDescriptor], let base = found.first else { fatalError("Schrift lässt sich nicht laden") }

let space = CGColorSpace(name: CGColorSpace.sRGB)!
let ctx = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: 0, space: space, bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
ctx.interpolationQuality = .high
// Bild auf die Breite bringen, oben etwas mehr abschneiden als unten
let scaled = CGFloat(width) / CGFloat(image.width) * CGFloat(image.height)
ctx.draw(image, in: CGRect(x: 0, y: -(scaled - CGFloat(height)) * 0.3, width: CGFloat(width), height: scaled))

// Abdunklung hinter der Schrift, etwas schwächer als auf der Karte im Querformat
let night: [CGFloat] = [16 / 255, 24 / 255, 47 / 255]
let stops: [(CGFloat, CGFloat)] = [(0.4, 0), (0.56, 0.4), (0.7, 0.62), (1, 0.6)]
let gradient = CGGradient(colorsSpace: space, colors: stops.map { CGColor(colorSpace: space, components: night + [$0.1])! } as CFArray, locations: stops.map { $0.0 })!
ctx.drawLinearGradient(gradient, start: .zero, end: CGPoint(x: CGFloat(width), y: 0), options: [])

let size: CGFloat = 80
// Fett: Achse 'wght' der variablen Schrift auf 700
let font = CTFontCreateWithFontDescriptor(CTFontDescriptorCreateCopyWithVariation(base, NSNumber(value: 2003265652), 700), size, nil)
let family = CTFontCopyFamilyName(font) as String
guard family.contains("Alegreya") else { fatalError("Falsche Schrift: \(family)") }
let leading = size * 1.12
let centerX = CGFloat(width) * 0.752
var baseline = CGFloat(height) / 2 + leading * CGFloat(lines.count - 1) / 2 - size * 0.27
for text in lines {
    let string = NSAttributedString(string: text, attributes: [
        NSAttributedString.Key(kCTFontAttributeName as String): font,
        NSAttributedString.Key(kCTForegroundColorAttributeName as String): CGColor(colorSpace: space, components: [1, 244 / 255, 220 / 255, 1])!,
    ])
    let line = CTLineCreateWithAttributedString(string)
    let bounds = CTLineGetBoundsWithOptions(line, .useOpticalBounds)
    ctx.setShadow(offset: CGSize(width: 0, height: -2), blur: 18, color: CGColor(colorSpace: space, components: night + [0.95]))
    ctx.textPosition = CGPoint(x: centerX - bounds.width / 2, y: baseline)
    CTLineDraw(line, ctx)
    baseline -= leading
}

let rep = NSBitmapImageRep(cgImage: ctx.makeImage()!)
try rep.representation(using: .jpeg, properties: [.compressionFactor: 0.86])!.write(to: URL(fileURLWithPath: args[3]))
print("Vorschaubild geschrieben:", args[3], "Schrift:", family)
