// CD3 (VM only): reads the icon of the probe's library alert (dev.ntkprobe.cd3 libalert <symbol>) exactly as the
// C ABI UI test's iconColorShares does, to tell the screenshot from the C ABI's path. Place in the VM's copy of
// MacLibraryExampleUITests and run with the 0a spike's vmrun.sh.
import AppKit
import XCTest

final class IconScreenshotTests: XCTestCase {
    private func read(_ symbol: String) {
        let probe = XCUIApplication(bundleIdentifier: "dev.ntkprobe.cd3")
        probe.launchArguments = ["/tmp/ntk-cd3-ui.log", "libalert", symbol]
        probe.launch()
        let alert = probe.dialogs.firstMatch.exists ? probe.dialogs.firstMatch : probe.sheets.firstMatch
        let anyAlert = probe.descendants(matching: .any).matching(NSPredicate(format: "label == %@", "alert")).firstMatch
        _ = anyAlert.waitForExistence(timeout: 10)
        let image = (anyAlert.exists ? anyAlert : alert).images.firstMatch
        guard image.waitForExistence(timeout: 5) else { print("PROBE \(symbol) no image"); print(probe.debugDescription.prefix(2000)); return }
        guard let cg = image.screenshot().image.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("PROBE no bitmap"); return }
        let bitmap = NSBitmapImageRep(cgImage: cg)
        var red = 0, coloured = 0
        for y in 0..<bitmap.pixelsHigh { for x in 0..<bitmap.pixelsWide {
            guard let c = bitmap.colorAt(x: x, y: y)?.usingColorSpace(.sRGB) else { continue }
            guard max(c.redComponent, c.greenComponent, c.blueComponent) - min(c.redComponent, c.greenComponent, c.blueComponent) > 0.4 else { continue }
            coloured += 1
            if c.redComponent > 0.7, c.greenComponent < 0.35, c.blueComponent < 0.35 { red += 1 }
        } }
        let whole = anyAlert.exists ? anyAlert.screenshot().image : probe.screenshot().image
        var wholeColoured = 0
        if let wcg = whole.cgImage(forProposedRect: nil, context: nil, hints: nil) {
            let w = NSBitmapImageRep(cgImage: wcg)
            for y in stride(from: 0, to: w.pixelsHigh, by: 2) { for x in stride(from: 0, to: w.pixelsWide, by: 2) {
                guard let c = w.colorAt(x: x, y: y)?.usingColorSpace(.sRGB) else { continue }
                if max(c.redComponent, c.greenComponent, c.blueComponent) - min(c.redComponent, c.greenComponent, c.blueComponent) > 0.4 { wholeColoured += 1 }
            } }
        }
        print("PROBE \(symbol) imageLabel=\(image.label) frame=\(image.frame) bitmap=\(bitmap.pixelsWide)x\(bitmap.pixelsHigh) coloured=\(coloured) red=\(red) wholeAlertColouredSampled=\(wholeColoured)")
        probe.terminate()
    }
    func testCircleFill() { read("circle.fill") }
    func testTriangle() { read("exclamationmark.triangle.fill") }
}
