// macos-c-abi 1b MM-6 (Swift design SW-12): do real sharing services always call their delegate
// (didShare / didFailToShare) or go away, after perform(withItems:)? Built with ../1b-pre/common/log.swift
// and ../1b-pre/common/build-app.sh. Run only in the test VM (no personal accounts there).
//
//   list                         log the services offered for a text item and for a file URL item
//   perform <index> <kind> <secs> perform service <index> of the list for <kind> (text | file), log every
//                                delegate call and whether the service object was released, for <secs>
//                                seconds; then try to end the service's UI without choosing anything
//                                (cancelOperation on our key window, Escape to our windows), log again for
//                                5 s, and quit
//   named <name> <kind> <secs>   the same for NSSharingService(named:) with a raw NSSharingService.Name
//
// The service object is held only by a weak reference after perform (as the library's watch does), so
// "released" means the system let it go. Nothing is chosen in any service's UI.
import AppKit

func arg(_ i: Int) -> String? { CommandLine.arguments.count > i ? CommandLine.arguments[i] : nil }

final class Watch: NSObject, NSSharingServiceDelegate {
    let label: String
    init(_ label: String) { self.label = label }
    func sharingService(_ s: NSSharingService, willShareItems items: [Any]) {
        log("\(label) delegate willShare \(same(s))")
        if ObjectIdentifier(s) != performedID { weakDelegateService = s; delegateServiceSeen = true }
    }
    func sharingService(_ s: NSSharingService, didShareItems items: [Any]) { log("\(label) delegate didShare \(same(s))") }
    func sharingService(_ s: NSSharingService, didFailToShareItems items: [Any], error: Error) {
        let e = error as NSError
        log("\(label) delegate didFailToShare domain=\(e.domain) code=\(e.code) \(same(s))")
    }
    func sharingService(_ s: NSSharingService, sourceWindowForShareItems items: [Any],
                        sharingContentScope: UnsafeMutablePointer<NSSharingService.SharingContentScope>) -> NSWindow? {
        log("\(label) delegate sourceWindow"); return window
    }
}

let window = NSWindow(contentRect: NSRect(x: 200, y: 200, width: 480, height: 320), styleMask: [.titled], backing: .buffered, defer: false)
window.title = "ntk mm6 source"

func items(_ kind: String) -> [Any] {
    if kind == "file" {
        let url = URL(fileURLWithPath: NSTemporaryDirectory()).appendingPathComponent("ntk-mm6.txt")
        try? "synthetic file for mm6".write(to: url, atomically: true, encoding: .utf8)
        return [url]
    }
    return ["ntk mm6 synthetic text"]
}

func list() {
    for kind in ["text", "file"] {
        for (i, s) in NSSharingService.sharingServices(forItems: items(kind)).enumerated() {
            log("list kind=\(kind) index=\(i) title=\(s.title) account=\(s.accountName ?? "-")")
        }
    }
}

weak var weakService: NSSharingService?
var performedID: ObjectIdentifier?
/// Whether the delegate's service is the object that was performed (the library matches by identity).
func same(_ s: NSSharingService) -> String {
    "sameObject=\(ObjectIdentifier(s) == performedID) sameAsWillShare=\(weakDelegateService.map { $0 === s } ?? false) performedAlive=\(weakService != nil)"
}
/// The object the delegate calls came with (when it is not the performed one), held weakly too.
weak var weakDelegateService: NSSharingService?
var delegateServiceSeen = false
var watch: Watch?
func run(_ service: NSSharingService, label: String, kind: String, seconds: Double) {
    let w = Watch(label); watch = w
    service.delegate = w
    let its = items(kind)
    log("\(label) title=\(service.title) canPerform=\(service.canPerform(withItems: its))")
    weakService = service
    performedID = ObjectIdentifier(service)
    service.perform(withItems: its)
    log("\(label) performed")
    var lastAlive = true, lastDelegateAlive = false
    let poll = Timer(timeInterval: 0.05, repeats: true) { _ in
        let alive = weakService != nil
        if alive != lastAlive { log("\(label) service released=\(!alive)"); lastAlive = alive }
        let dAlive = weakDelegateService != nil
        if delegateServiceSeen, dAlive != lastDelegateAlive { log("\(label) delegate's service alive=\(dAlive)"); lastDelegateAlive = dAlive }
    }
    RunLoop.main.add(poll, forMode: .common)
    DispatchQueue.main.asyncAfter(deadline: .now() + seconds) {
        log("\(label) after \(seconds)s alive=\(weakService != nil) windows=\(NSApp.windows.filter { $0.isVisible }.map { String(describing: type(of: $0)) })")
        // Try to end the UI without choosing: cancel on our own windows only.
        for w in NSApp.windows where w.isVisible && w !== window {
            w.firstResponder?.cancelOperation(nil); w.performClose(nil)
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 5) {
            log("\(label) end alive=\(weakService != nil)"); exit(0)
        }
    }
}

NSApplication.shared.setActivationPolicy(.regular)
window.makeKeyAndOrderFront(nil)
NSApp.activate(ignoringOtherApps: true)
DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
    switch arg(2) {
    case "list"?:
        list(); exit(0)
    case "perform"?:
        let i = Int(arg(3) ?? "") ?? 0, kind = arg(4) ?? "text"
        let all = NSSharingService.sharingServices(forItems: items(kind))
        guard i < all.count else { log("no service \(i)"); exit(2) }
        run(all[i], label: "perform-\(kind)-\(i)", kind: kind, seconds: Double(arg(5) ?? "") ?? 10)
    case "named"?:
        let name = NSSharingService.Name(arg(3) ?? "")
        guard let s = NSSharingService(named: name) else { log("named \(name.rawValue) nil"); exit(2) }
        run(s, label: "named-\(name.rawValue)", kind: arg(4) ?? "text", seconds: Double(arg(5) ?? "") ?? 10)
    default:
        log("usage: <log> list | perform <i> <kind> <secs> | named <name> <kind> <secs>"); exit(2)
    }
}
NSApp.run()
