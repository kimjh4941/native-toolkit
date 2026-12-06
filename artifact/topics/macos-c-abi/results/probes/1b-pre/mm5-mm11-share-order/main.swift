// macos-c-abi 1b-pre MM-5 / MM-11 (Swift design SW-13, part 1 MP1-15): the AppKit facts behind
// "one presentation slot at a time".
//   MM-5   two NSSharingServicePicker.show calls in the same main turn (and 0.3 s apart): how many
//          popovers are visible, and which pickers get didChoose(nil) when they close
//   MM-11a a picker is open and an app-modal alert starts (A' entry): does the picker close by itself
//          (didChoose(nil)) when the alert opens?
//   MM-11b an alert is open (A') and a picker is shown from a run-loop block meanwhile: does it appear,
//          and is its anchor window the alert's window?
// No service is chosen; pickers are closed with close(). Run only in the test VM.
import AppKit

func onRunLoop(_ body: @escaping () -> Void) {
    CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.commonModes.rawValue, body)
    CFRunLoopWakeUp(CFRunLoopGetMain())
}
func visiblePopovers() -> Int {
    NSApp.windows.filter { $0.isVisible && String(describing: type(of: $0)).contains("Popover") }.count
}
final class PickerDelegate: NSObject, NSSharingServicePickerDelegate {
    let name: String
    init(_ name: String) { self.name = name }
    func sharingServicePicker(_ p: NSSharingServicePicker, didChoose s: NSSharingService?) {
        log("\(name) didChoose service=\(s?.title ?? "nil") popovers=\(visiblePopovers())")
    }
}
var keep: [AnyObject] = []
let window = NSWindow(contentRect: NSRect(x: 200, y: 200, width: 480, height: 320), styleMask: [.titled], backing: .buffered, defer: false)
window.title = "ntk mm5 anchor"

func show(_ name: String) -> NSSharingServicePicker {
    let p = NSSharingServicePicker(items: ["ntk probe text \(name)"]); let d = PickerDelegate(name)
    p.delegate = d; keep.append(p); keep.append(d)
    let anchor = NSApp.keyWindow?.contentView ?? window.contentView!
    log("\(name) show anchorWindow=\(anchor.window?.title ?? "?") keyIsModal=\(NSApp.keyWindow === NSApp.modalWindow && NSApp.modalWindow != nil)")
    p.show(relativeTo: anchor.bounds, of: anchor, preferredEdge: .minY)
    return p
}

var steps: [(@escaping () -> Void) -> Void] = []
steps.append { done in   // MM-5 same turn
    let a = show("MM5-sameTurn-1"); let b = show("MM5-sameTurn-2")
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
        log("MM5-sameTurn popovers=\(visiblePopovers())"); a.close(); b.close()
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { done() }
    }
}
steps.append { done in   // MM-5 0.3 s apart
    let a = show("MM5-apart-1")
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
        let b = show("MM5-apart-2")
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
            log("MM5-apart popovers=\(visiblePopovers())"); a.close(); b.close()
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { done() }
        }
    }
}
steps.append { done in   // MM-11a picker open, then an alert
    let p = show("MM11a-picker")
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) {
        log("MM11a before alert popovers=\(visiblePopovers())")
        onRunLoop {
            let a = NSAlert(); a.messageText = "ntk mm11a"; a.addButton(withTitle: "OK")
            let closer = Timer(timeInterval: 1.5, repeats: false) { _ in log("MM11a during alert popovers=\(visiblePopovers())"); NSApp.abortModal() }
            RunLoop.main.add(closer, forMode: .modalPanel)
            let r = a.runModal(); log("MM11a alert return \(r.rawValue) popovers=\(visiblePopovers())")
            p.close()
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { done() }
        }
    }
}
steps.append { done in   // MM-11b alert open, then a picker
    onRunLoop {
        let a = NSAlert(); a.messageText = "ntk mm11b"; a.addButton(withTitle: "OK")
        var p: NSSharingServicePicker?
        DispatchQueue.global().asyncAfter(deadline: .now() + 0.5) { onRunLoop { p = show("MM11b-picker") } }
        let closer = Timer(timeInterval: 2.0, repeats: false) { _ in log("MM11b during alert popovers=\(visiblePopovers())"); NSApp.abortModal() }
        RunLoop.main.add(closer, forMode: .modalPanel)
        let r = a.runModal(); log("MM11b alert return \(r.rawValue) popovers=\(visiblePopovers())")
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { p?.close(); DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { done() } }
    }
}
func next() {
    guard !steps.isEmpty else { DispatchQueue.main.asyncAfter(deadline: .now() + 1) { log("done"); exit(0) }; return }
    let s = steps.removeFirst(); DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { s { next() } }
}
log("start os=\(ProcessInfo.processInfo.operatingSystemVersionString)")
let app = NSApplication.shared
app.setActivationPolicy(.regular)
DispatchQueue.main.async { window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true); next() }
app.run()
