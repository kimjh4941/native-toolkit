//
//  IconConfigurationTests.swift
//  MacLibraryTests
//

import AppKit
import Foundation
import Testing
@testable import MacLibrary

@Suite("IconConfiguration")
@MainActor
struct IconConfigurationTests {

    private func image(_ configuration: IconConfiguration) throws -> NSImage {
        try configuration.createImage().get()
    }

    /// The average color of the image's opaque pixels, drawn at 32 x 32 in sRGB.
    private func color(of image: NSImage) throws -> (red: Double, green: Double, blue: Double) {
        let side = 32
        let bitmap = try #require(NSBitmapImageRep(
            bitmapDataPlanes: nil, pixelsWide: side, pixelsHigh: side, bitsPerSample: 8, samplesPerPixel: 4,
            hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
        )?.retagging(with: .sRGB))
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
        image.draw(in: NSRect(x: 0, y: 0, width: side, height: side))
        NSGraphicsContext.restoreGraphicsState()
        var sum = (red: 0.0, green: 0.0, blue: 0.0)
        var count = 0.0
        for x in 0..<side {
            for y in 0..<side {
                guard let pixel = bitmap.colorAt(x: x, y: y), pixel.alphaComponent > 0.95 else { continue }
                sum.red += pixel.redComponent
                sum.green += pixel.greenComponent
                sum.blue += pixel.blueComponent
                count += 1
            }
        }
        try #require(count > 0)
        return (sum.red / count, sum.green / count, sum.blue / count)
    }

    @Test("each type makes its image")
    func eachTypeMakesItsImage() throws {
        _ = try image(IconConfiguration(type: .systemSymbol, value: "info.square.fill", renderingMode: .monochrome))
        _ = try image(IconConfiguration(type: .appIcon))
        _ = try image(IconConfiguration(type: .namedImage, value: NSImage.cautionName))
        let file = FileManager.default.temporaryDirectory.appendingPathComponent("ntk-icon-\(UUID().uuidString).tiff")
        defer { try? FileManager.default.removeItem(at: file) }
        try #require(NSImage(named: NSImage.cautionName)?.tiffRepresentation).write(to: file)
        _ = try image(IconConfiguration(type: .filePath, value: file.path))
    }

    @Test("a system image is found by its name in any case")
    func systemImagesByName() throws {
        for (name, expected) in [("cautionName", NSImage.cautionName), ("FOLDERNAME", NSImage.folderName),
                                 ("touchBarPlayTemplateName", NSImage.touchBarPlayTemplateName)] {
            #expect(try image(IconConfiguration(type: .systemImage, value: name)).name() == expected, "\(name)")
        }
    }

    @Test("a missing or unknown value fails with invalidConfiguration",
          arguments: [IconConfiguration.IconType.systemSymbol, .filePath, .namedImage, .systemImage])
    func unknownValuesFail(type: IconConfiguration.IconType) {
        for value in [nil, "ntk.no.such.image"] as [String?] {
            guard case .failure(.invalidConfiguration) = IconConfiguration(type: type, value: value).createImage() else {
                Issue.record("\(type) with \(value ?? "nil") made an image")
                continue
            }
        }
    }

    @Test("the size, the weight and the scale change the symbol")
    func sizeWeightAndScale() throws {
        func width(size: CGFloat? = nil, weight: IconConfiguration.Weight? = nil, scale: IconConfiguration.Scale? = nil) throws -> CGFloat {
            try image(IconConfiguration(type: .systemSymbol, value: "plus", renderingMode: .monochrome, size: size,
                                        weight: weight, scale: scale)).size.width
        }
        #expect(try width(size: 64) > width(size: 16))
        #expect(try width(size: 64, weight: .black) > width(size: 64, weight: .ultralight))
        #expect(try width(size: 32, scale: .large) > width(size: 32, scale: .small))
        // A weight without a size means 16 points.
        #expect(try width(weight: .bold) == width(size: 16, weight: .bold))
    }

    @Test("a palette takes system names and #RRGGBB")
    func paletteColors() throws {
        func palette(_ colors: [String]) throws -> (red: Double, green: Double, blue: Double) {
            try color(of: image(IconConfiguration(type: .systemSymbol, value: "square.fill", renderingMode: .palette,
                                                  colors: colors, size: 32)))
        }
        let blue = try palette(["#0000FF"])
        #expect(blue.blue > 0.9 && blue.red < 0.1 && blue.green < 0.1, "\(blue)")
        let white = try palette(["White"])
        #expect(white.red > 0.9 && white.green > 0.9 && white.blue > 0.9, "\(white)")
        // An unknown name is left out, and the next color takes its place.
        let red = try palette(["no-such-color", "#FF0000"])
        #expect(red.red > 0.9 && red.green < 0.1 && red.blue < 0.1, "\(red)")
    }

    @Test("a hex color is exactly six hex digits")
    func hexColors() throws {
        let color = try #require(NSColor(hexString: " #1a2B3c "))
        #expect(abs(color.redComponent - 0x1A / 255.0) < 0.001)
        #expect(abs(color.greenComponent - 0x2B / 255.0) < 0.001)
        #expect(abs(color.blueComponent - 0x3C / 255.0) < 0.001)
        // Digits of full width are not hex digits here, and a wrong one does not become black.
        for text in ["", "#", "#FFF", "#FF00000", "#GG0000", "#12345Z", "##123456", "#12#3456", "#0x1234", "#１２３４５６"] {
            #expect(NSColor(hexString: text) == nil, "\(text)")
        }
    }

    @available(*, deprecated)
    @Test("the deprecated dictionary form reads every field and refuses an unknown type")
    func dictionaryForm() throws {
        let icon = try #require(IconConfiguration.from(json: [
            "type": "SystemSymbol", "value": "plus", "mode": "Palette", "colors": ["white"], "size": 12, "weight": "Bold", "scale": "Large",
        ]))
        #expect(icon.type == .systemSymbol)
        #expect(icon.value == "plus")
        #expect(icon.renderingMode == .palette)
        #expect(icon.colors == ["white"])
        #expect(icon.size == 12)
        #expect(icon.weight == .bold)
        #expect(icon.scale == .large)
        #expect(IconConfiguration.from(json: ["type": "nothing"]) == nil)
        #expect(IconConfiguration.from(json: [:]) == nil)
        let bare = try #require(IconConfiguration.from(json: ["type": "appicon", "mode": 1, "size": "12"]))
        #expect(bare.renderingMode == nil && bare.size == nil && bare.colors.isEmpty)
    }
}
