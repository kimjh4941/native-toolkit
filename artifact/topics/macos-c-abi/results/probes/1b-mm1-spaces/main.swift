// macos-c-abi 1b MM-1 (Swift design G-1, G-7, 6.3.1): with the library's A' entry, do the alert and the
// open panel appear as before when the app's window is in full screen, and what does Share with
// `.foreground` do when the app's only window is on another Space? Links MacLibrary (built from the
// commit under test) and ../1b-pre/common/log.swift. Run only in the test VM. Several screens cannot be
// made in the VM (one display): not measured.
//
//   fullscreen   the window goes full screen; then (1) an alert through MacDialogManager.showDialog,
//                (2) an open panel through showOpenDialog, (3) Share with .foreground and with
//                .keyOrMainWindow. For each: where the modal window is (screen, on the active Space,
//                visible, key) and the completion. Alerts and panels are ended with abortModal from a
//                run loop block after 2 s; pickers are closed with Escape-equivalent cancelOperation.
//   otherspace   the window goes full screen (its own Space), then Finder is activated so the active
//                Space is the desktop; the probe then activates itself without bringing the window
//                (NSApp.activate) and asks Share with .foreground (expected notForeground: no window on
//                the active Space) and shows an alert (where it appears).
import AppKit
import MacLibrary

func onRunLoop(after s: Double, _ body: @escaping () -> Void) {
    DispatchQueue.global().asyncAfter(deadline: .now() + s) {
        CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.commonModes.rawValue, body)
        CFRunLoopWakeUp(CFRunLoopGetMain())
    }
}
func describe(_ w: NSWindow?) -> String {
    guard let w else { return "nil" }
    return "class=\(type(of: w)) visible=\(w.isVisible) key=\(w.isKeyWindow) activeSpace=\(w.isOnActiveSpace) " +
        "screen=\(w.screen.map { NSStringFromRect($0.frame) } ?? "nil") frame=\(NSStringFromRect(w.frame))"
}
func state(_ label: String) {
    log("\(label) appActive=\(NSApp.isActive) main=\(describe(window)) modal=\(describe(NSApp.modalWindow)) " +
        "fullScreen=\(window.styleMask.contains(.fullScreen))")
}

let window = NSWindow(contentRect: NSRect(x: 160, y: 160, width: 560, height: 360),
                      styleMask: [.titled, .resizable, .closable], backing: .buffered, defer: false)
window.title = "ntk mm1 window"
window.collectionBehavior.insert(.fullScreenPrimary)
let opts = DialogOptions(alertStyle: .informational, buttons: [DialogButton(title: "OK", isDefault: true)])
let shareText = ShareContent(items: [.text("ntk mm1 synthetic text")])

var steps: [(@escaping () -> Void) -> Void] = []
func next() {
    guard !steps.isEmpty else { DispatchQueue.main.asyncAfter(deadline: .now() + 1) { log("done"); exit(0) }; return }
    let s = steps.removeFirst()
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { s { next() } }
}
func alertStep(_ label: String) -> (@escaping () -> Void) -> Void {
    return { done in
        onRunLoop(after: 1.0) { state("\(label) alert open") }
        onRunLoop(after: 2.0) { NSApp.abortModal() }
        MacDialogManager.shared.showDialog(title: "ntk mm1 \(label)", options: opts) { result in
            log("\(label) alert completion \(result)"); done()
        }
    }
}
func panelStep(_ label: String) -> (@escaping () -> Void) -> Void {
    return { done in
        onRunLoop(after: 1.5) { state("\(label) panel open") }
        onRunLoop(after: 2.5) { NSApp.abortModal() }
        MacDialogManager.shared.showOpenDialog(title: "ntk mm1 \(label) panel") { result in
            log("\(label) panel completion \(result)"); done()
        }
    }
}
func shareStep(_ label: String, _ presenter: PresenterSelection, _ name: String) -> (@escaping () -> Void) -> Void {
    return { done in
        var finished = false
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
            let pops = NSApp.windows.filter { $0.isVisible && String(describing: type(of: $0)).contains("Popover") }
            log("\(label) share(\(name)) popovers=\(pops.count) first=\(describe(pops.first))")
            // Close the picker as the user does (Escape to the key window; an in-process event needs no permission).
            if let esc = NSEvent.keyEvent(with: .keyDown, location: .zero, modifierFlags: [], timestamp: 0,
                                          windowNumber: NSApp.keyWindow?.windowNumber ?? 0, context: nil,
                                          characters: "\u{1b}", charactersIgnoringModifiers: "\u{1b}", isARepeat: false, keyCode: 53) {
                NSApp.postEvent(esc, atStart: false)
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 3) { if !finished { log("\(label) share(\(name)) no completion in 3 s"); done() } }
        }
        MacShareManager.shared.share(content: shareText, presenter: presenter) { result in
            finished = true
            log("\(label) share(\(name)) completion \(result)"); done()
        }
    }
}

let mode = CommandLine.arguments.count > 2 ? CommandLine.arguments[2] : "fullscreen"
steps.append { done in
    window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true)
    DispatchQueue.main.asyncAfter(deadline: .now() + 1) { state("windowed"); window.toggleFullScreen(nil) }
    DispatchQueue.main.asyncAfter(deadline: .now() + 4) { state("after toggleFullScreen"); done() }
}
if mode == "fullscreen" {
    steps.append(alertStep("FS"))
    steps.append(panelStep("FS"))
    steps.append(shareStep("FS", .foreground, "foreground"))
    steps.append(shareStep("FS", .keyOrMainWindow, "keyOrMainWindow"))
} else {
    steps.append { done in
        NSWorkspace.shared.runningApplications.first { $0.bundleIdentifier == "com.apple.finder" }?.activate(options: [])
        DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
            state("after Finder activated")
            NSApp.activate()
            DispatchQueue.main.asyncAfter(deadline: .now() + 2) { state("after NSApp.activate"); done() }
        }
    }
    steps.append(shareStep("OS", .foreground, "foreground"))
    steps.append(alertStep("OS"))
}
DispatchQueue.main.asyncAfter(deadline: .now() + 90) { log("overall-timeout"); exit(3) }
NSApplication.shared.setActivationPolicy(.regular)
log("start mode=\(mode)")
next()
NSApp.run()
