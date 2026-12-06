// macos-c-abi 1b (review v2 Claude B-1): Share hands the presentation slot back when the picker closes, so
// a Dialog that waited for it opens at once, while the chosen service's compose UI (Notes or Messages:
// nothing reaches a personal account in the VM) may still be open. This probe shares a synthetic text with
// MacShareManager (.keyOrMainWindow), asks MacDialogManager for an alert 1 s later (it waits for the
// slot), and logs every 0.25 s the on-screen windows front to back (owner, layer, name, size) with
// NSApp.modalWindow, plus both completions. The UI test (uitest/ShareThenDialogTests.swift) chooses the
// service in the picker, types into the compose UI, answers the alert and reads the compose UI again.
// Links MacLibrary of the commit under test and ../1b-pre/common/log.swift. VM only.
import AppKit
import CoreGraphics
import MacLibrary

func windowsFrontToBack() -> String {
    let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []
    return list.compactMap { w -> String? in
        let owner = w[kCGWindowOwnerName as String] as? String ?? "?"
        let layer = w[kCGWindowLayer as String] as? Int ?? 0
        guard layer < 20, !["Window Server", "Dock", "Control Center", "SystemUIServer", "Spotlight"].contains(owner) else { return nil }
        let b = w[kCGWindowBounds as String] as? [String: Any] ?? [:]
        let name = w[kCGWindowName as String] as? String ?? ""
        return "\(owner)/\(layer)/\(name.isEmpty ? "-" : name)/\(b["Width"] ?? 0)x\(b["Height"] ?? 0)"
    }.joined(separator: " | ")
}

let window = NSWindow(contentRect: NSRect(x: 120, y: 240, width: 480, height: 300), styleMask: [.titled], backing: .buffered, defer: false)
window.title = "ntk share then dialog"
let anchor = NSTextField(labelWithString: "anchor")
anchor.frame = NSRect(x: 20, y: 20, width: 200, height: 24)
window.contentView?.addSubview(anchor)
var last = ""
let watch = Timer(timeInterval: 0.25, repeats: true) { _ in
    let now = "modal=\(NSApp.modalWindow != nil) key=\(NSApp.keyWindow?.title ?? "nil") active=\(NSApp.isActive) :: \(windowsFrontToBack())"
    if now != last { log("windows \(now)"); last = now }
}
RunLoop.main.add(watch, forMode: .common)

NSApplication.shared.setActivationPolicy(.regular)
window.makeKeyAndOrderFront(nil)
NSApp.activate(ignoringOtherApps: true)
DispatchQueue.main.asyncAfter(deadline: .now() + 1) {
    log("share request")
    MacShareManager.shared.share(content: ShareContent(items: [.text("ntk 1b synthetic text")])) { result in
        log("share completion \(result)")
    }
    DispatchQueue.main.asyncAfter(deadline: .now() + 1) {
        log("dialog request (waits for the slot)")
        let opts = DialogOptions(alertStyle: .informational, buttons: [DialogButton(title: "OK", isDefault: true)])
        MacDialogManager.shared.showDialog(title: "ntk 1b waiting dialog", options: opts) { result in
            log("dialog completion \(result)")
        }
    }
}
DispatchQueue.main.asyncAfter(deadline: .now() + 120) { log("overall-timeout"); exit(3) }
NSApp.run()
