// macos-c-abi stage 2, CD3: where do the colour and the size of a configured SF Symbol get lost? The same image
// (exclamationmark.triangle.fill, palette #FF0000, 60 pt; and 12 pt) is made (1) by the library
// (IconConfiguration.createImage, the 1.x path the sample uses) and (2) by hand as the library does it, and put
// (a) in an NSImageView of an ordinary window and (b) in NSAlert.icon. Each is read two ways: drawn by the view
// itself (cacheDisplay) and as the window server composed it (screencapture -l of the own window). Logs
// the image's isTemplate, its size and the share of coloured / red pixels. Links MacLibrary of the commit under
// test and ../1b-pre/common/log.swift. Everything closes itself. VM only.
import AppKit
import MacLibrary

func shares(_ rep: NSBitmapImageRep?) -> String {
    guard let rep else { return "no bitmap" }
    var coloured = 0, red = 0, total = 0
    for y in 0..<rep.pixelsHigh { for x in 0..<rep.pixelsWide {
        guard let c = rep.colorAt(x: x, y: y)?.usingColorSpace(.sRGB) else { continue }; total += 1
        if max(c.redComponent, c.greenComponent, c.blueComponent) - min(c.redComponent, c.greenComponent, c.blueComponent) > 0.4 {
            coloured += 1
            if c.redComponent > 0.7, c.greenComponent < 0.35, c.blueComponent < 0.35 { red += 1 }
        } } }
    return "\(rep.pixelsWide)x\(rep.pixelsHigh) coloured=\(coloured) red=\(red)"
}
func viewDrawn(_ view: NSView) -> String {
    guard let rep = view.bitmapImageRepForCachingDisplay(in: view.bounds) else { return "no rep" }
    view.cacheDisplay(in: view.bounds, to: rep); return shares(rep)
}
/// The window as the window server composed it: `screencapture -l <window id>` (CGWindowListCreateImage is not
/// available with the macOS 15 SDK), read back from the file.
func serverComposed(_ window: NSWindow, _ tag: String) -> String {
    let path = NSTemporaryDirectory() + "ntk-cd3-\(tag).png"
    let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
    p.arguments = ["-x", "-o", "-l", String(window.windowNumber), path]
    do { try p.run(); p.waitUntilExit() } catch { return "screencapture failed \(error)" }
    guard let data = FileManager.default.contents(atPath: path), let rep = NSBitmapImageRep(data: data) else { return "screencapture exit=\(p.terminationStatus) no image" }
    try? FileManager.default.removeItem(atPath: path)
    return "screencapture " + shares(rep)
}
func byHand(points: CGFloat) -> NSImage {
    let base = NSImage(systemSymbolName: "exclamationmark.triangle.fill", accessibilityDescription: nil)!
    var config = NSImage.SymbolConfiguration()
    config = config.applying(.init(pointSize: points, weight: .regular))
    config = config.applying(.init(paletteColors: [NSColor(srgbRed: 1, green: 0, blue: 0, alpha: 1)]))
    base.isTemplate = false
    return base.withSymbolConfiguration(config) ?? base
}
func byLibrary(points: CGFloat) -> NSImage? {
    let c = IconConfiguration(type: .systemSymbol, value: "exclamationmark.triangle.fill", renderingMode: .palette, colors: ["#FF0000"], size: points)
    if case .success(let image) = c.createImage() { return image }
    return nil
}
func describe(_ name: String, _ image: NSImage?) -> NSImage? {
    guard let image else { log("\(name): no image"); return nil }
    log("\(name): isTemplate=\(image.isTemplate) size=\(NSStringFromSize(image.size))")
    return image
}

// Mode "libalert <symbol>": the library's own 1.x dialog (MacDialogManager.showDialog with an IconConfiguration,
// palette #FF0000, 60 pt) stays open 25 s for uitest/IconScreenshotTests.swift, which reads the icon the way CD3 does
// (the XCUITest screenshot of the alert's image element).
if CommandLine.arguments.count > 3, CommandLine.arguments[2] == "libalert" {
    let symbol = CommandLine.arguments[3]
    NSApplication.shared.setActivationPolicy(.regular)
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
        NSApp.activate(ignoringOtherApps: true)
        var options = DialogOptions(alertStyle: .informational, buttons: [DialogButton(title: "OK", isDefault: true)])
        options.icon = IconConfiguration(type: .systemSymbol, value: symbol, renderingMode: .palette, colors: ["#FF0000"], size: 60)
        DispatchQueue.global().asyncAfter(deadline: .now() + 25) {
            CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.commonModes.rawValue) { NSApp.abortModal() }
            CFRunLoopWakeUp(CFRunLoopGetMain())
        }
        MacDialogManager.shared.showDialog(title: "Icon", options: options) { result in log("libalert completion \(result)"); exit(0) }
    }
    NSApp.run()
}

NSApplication.shared.setActivationPolicy(.regular)
let window = NSWindow(contentRect: NSRect(x: 100, y: 300, width: 300, height: 140), styleMask: [.titled], backing: .buffered, defer: false)
window.title = "ntk cd3 view"
var cases: [(String, NSImage)] = []
for (name, image) in [("library 60pt", byLibrary(points: 60)), ("by hand 60pt", byHand(points: 60)), ("library 12pt", byLibrary(points: 12))] {
    if let i = describe(name, image) { cases.append((name, i)) }
}
var x: CGFloat = 10
var views: [(String, NSImageView)] = []
for (name, image) in cases {
    let v = NSImageView(frame: NSRect(x: x, y: 20, width: 90, height: 90)); v.image = image; v.imageScaling = .scaleNone
    window.contentView!.addSubview(v); views.append((name, v)); x += 95
}
window.makeKeyAndOrderFront(nil)
NSApp.activate(ignoringOtherApps: true)
DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
    for (name, v) in views { log("(a) window view \(name): drawn \(viewDrawn(v))") }
    log("(a) window composed: \(serverComposed(window, "window"))")
    var rest = cases
    func nextAlert() {
        guard !rest.isEmpty else { log("done"); exit(0) }
        let (name, image) = rest.removeFirst()
        let alert = NSAlert(); alert.messageText = "ntk cd3 \(name)"; alert.icon = image; alert.addButton(withTitle: "OK")
        let t = Timer(timeInterval: 1.0, repeats: false) { _ in
            let iconViews = alert.window.contentView.map { root -> [NSImageView] in
                var found: [NSImageView] = []
                func walk(_ v: NSView) { if let iv = v as? NSImageView { found.append(iv) }; v.subviews.forEach(walk) }
                walk(root); return found
            } ?? []
            for iv in iconViews {
                log("(b) alert \(name): imageView frame=\(NSStringFromRect(iv.frame)) sameImage=\(iv.image === image) imageIsTemplate=\(iv.image?.isTemplate ?? false) contentTint=\(String(describing: iv.contentTintColor)) drawn \(viewDrawn(iv))")
            }
            log("(b) alert \(name): composed \(serverComposed(alert.window, "alert"))")
            NSApp.abortModal()
        }
        RunLoop.main.add(t, forMode: .modalPanel)
        _ = alert.runModal()
        DispatchQueue.main.async { nextAlert() }
    }
    nextAlert()
}
DispatchQueue.main.asyncAfter(deadline: .now() + 40) { log("overall-timeout"); exit(3) }
NSApp.run()
