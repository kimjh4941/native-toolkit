// macos-c-abi stage 2 TM-1 G2-2: a named service through MacShareManager.shareViaService(content:serviceName:
// presenter:) hands the slot back when the service starts; a Dialog asked for 0.3 s later (it waits for the
// slot) then opens while the service's UI may be up. Logs every 0.25 s the on-screen windows front to back,
// NSApp.modalWindow and both completions. Second argument: mail | messages | notes (raw service names).
// Nothing is sent (no personal account in the VM). Links MacLibrary of the commit under test and
// ../1b-pre/common/log.swift. VM only.
import AppKit
import CoreGraphics
import MacLibrary

func windowsFrontToBack() -> String {
    let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []
    return list.compactMap { w -> String? in
        let owner = w[kCGWindowOwnerName as String] as? String ?? "?"
        let layer = w[kCGWindowLayer as String] as? Int ?? 0
        guard layer < 20, !["Window Server", "Dock", "Control Center", "SystemUIServer", "Spotlight", "Notification Center"].contains(owner) else { return nil }
        let b = w[kCGWindowBounds as String] as? [String: Any] ?? [:]
        let name = w[kCGWindowName as String] as? String ?? ""
        return "\(owner)/\(layer)/\(name.isEmpty ? "-" : name)/\(b["Width"] ?? 0)x\(b["Height"] ?? 0)"
    }.joined(separator: " | ")
}
let names = ["mail": "com.apple.share.Mail.compose", "messages": "com.apple.share.Messages.compose", "notes": "com.apple.Notes.SharingExtension"]
let which = CommandLine.arguments.count > 2 ? CommandLine.arguments[2] : "messages"
let window = NSWindow(contentRect: NSRect(x: 120, y: 240, width: 480, height: 300), styleMask: [.titled], backing: .buffered, defer: false)
window.title = "ntk tm1 named share"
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
    let name = names[which] ?? which
    log("shareViaService \(name)")
    MacShareManager.shared.shareViaService(content: ShareContent(items: [.text("ntk tm1 synthetic text")]), serviceName: name,
                                           presenter: .keyOrMainWindow) { result in log("share completion \(result)") }
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
        log("dialog request (waits for the slot)")
        let opts = DialogOptions(alertStyle: .informational, buttons: [DialogButton(title: "OK", isDefault: true)])
        MacDialogManager.shared.showDialog(title: "ntk tm1 waiting dialog", options: opts) { result in log("dialog completion \(result)") }
        // End the alert after 8 s from a run loop block (the service UI is left as it is and closed by the script).
        DispatchQueue.global().asyncAfter(deadline: .now() + 8) {
            CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.commonModes.rawValue) { log("abort the alert"); NSApp.abortModal() }
            CFRunLoopWakeUp(CFRunLoopGetMain())
        }
    }
}
DispatchQueue.main.asyncAfter(deadline: .now() + 14) { log("end windows \(windowsFrontToBack())"); exit(0) }
NSApp.run()
