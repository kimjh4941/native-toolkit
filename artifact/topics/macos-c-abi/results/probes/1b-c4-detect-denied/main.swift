// macos-c-abi 1b C4: the 1a-11 reader's harness, reading through the library. With --read detectValues
// it calls MacClipboardManager.shared.detectValues on a synthetic value another process wrote, and logs
// the result or the ClipboardError (errorCode; 1514 is detectionDenied). Built as dev.ntkprobe.1a11 so
// that ../1b-pre/1a11-clipboard-privacy/uitest/Clip1a11Tests.swift (testDetectValuesAllow / Deny) answers
// the system prompt. Links MacLibrary of the commit under test and ../1b-pre/common/log.swift. VM only.
import AppKit
import MacLibrary

func arg(_ n: String) -> String? { let a = CommandLine.arguments; guard let i = a.firstIndex(of: n), i + 1 < a.count else { return nil }; return a[i + 1] }
let kind = arg("--read") ?? "detectValues"

func runWriter() {
    let path = arg("--writer") ?? (NSHomeDirectory() + "/ntk/1a11/writer")
    let p = Process(); p.executableURL = URL(fileURLWithPath: path)
    do { try p.run(); p.waitUntilExit(); log("writer exit=\(p.terminationStatus)") } catch { log("writer failed \(error)") }
}

let window = NSWindow(contentRect: NSRect(x: 200, y: 420, width: 360, height: 148), styleMask: [.titled], backing: .buffered, defer: false)
window.title = "ntk c4 reader"
NSApplication.shared.setActivationPolicy(.regular)
window.makeKeyAndOrderFront(nil)
NSApp.activate(ignoringOtherApps: true)
DispatchQueue.main.asyncAfter(deadline: .now() + 1) {
    runWriter()
    let started = Date()
    log("read start kind=\(kind) library=true")
    Task { @MainActor in
        do {
            let values = try await MacClipboardManager.shared.detectValues([.links, .phoneNumbers, .probableWebURL])
            log("result kind=\(kind) success values=\(String(describing: values).count)chars elapsed=\(String(format: "%.3f", Date().timeIntervalSince(started)))s")
        } catch let e as ClipboardError {
            log("result kind=\(kind) ClipboardError errorCode=\(e.errorCode) case=\(e) elapsed=\(String(format: "%.3f", Date().timeIntervalSince(started)))s")
        } catch {
            let n = error as NSError
            log("result kind=\(kind) other error domain=\(n.domain) code=\(n.code)")
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { exit(0) }
    }
}
NSApp.run()
