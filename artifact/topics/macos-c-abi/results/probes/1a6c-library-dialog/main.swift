// Probe for macos-c-abi 1a-6 re-measure (after 0e and 0f): the same measures as 1a6-dialog-main-queue,
// but the modal is opened by MacLibrary's MacDialogManager (way A, unchanged by 0e/0f) instead of by the
// probe itself. The same source is built against MacLibrary of each compared commit (Swift 5 mode).
// Everything closes itself (a cancel or the 6 s safety timer); no user input. Run only in the test VM.
import AppKit
import Foundation
import MacLibrary

let outPath = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "/tmp/ntk-1a6c.jsonl"
FileManager.default.createFile(atPath: outPath, contents: nil)
let out = FileHandle(forWritingAtPath: outPath)!
let t0 = Date()
let logLock = NSLock()
func log(_ s: String) {
    logLock.lock(); defer { logLock.unlock() }
    out.write((String(format: "%.3f ", Date().timeIntervalSince(t0)) + s + "\n").data(using: .utf8)!)
}
// Read on the main thread only.
func modalOpen() -> Bool { NSApp.modalWindow != nil }

final class Probe: NSObject {
    var scenario = ""
    @objc func viaPerformSelector() { mark("performSelector(onMainThread,modes:common)") }
    func mark(_ path: String) {
        log("\(scenario) ran path=\(path) duringModal=\(modalOpen()) isMain=\(Thread.isMainThread)")
    }
    // M1 and M2: from a background thread while the modal is open.
    func enqueueAll() {
        DispatchQueue.global().async {
            DispatchQueue.main.async { self.mark("DispatchQueue.main.async") }
            Task { @MainActor in self.mark("Task@MainActor") }
            CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.commonModes.rawValue) { self.mark("CFRunLoopPerformBlock(common)") }
            CFRunLoopWakeUp(CFRunLoopGetMain())
            self.performSelector(onMainThread: #selector(Probe.viaPerformSelector), with: nil, waitUntilDone: false,
                                 modes: [RunLoop.Mode.common.rawValue])
            RunLoop.main.perform(inModes: [.common]) { self.mark("RunLoop.main.perform(common)") }
            MacNotificationManager.shared.getAuthorizationStatus { _ in self.mark("MacNotificationManager.getAuthorizationStatus") }
        }
    }
    // M3: cancel from a background thread through one path.
    func cancel(via path: String) {
        DispatchQueue.global().async {
            let body = {
                log("\(self.scenario) cancel-run path=\(path) duringModal=\(modalOpen())")
                NSApp.abortModal()
            }
            switch path {
            case "gcd": DispatchQueue.main.async(execute: body)
            case "cfrunloop":
                CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.commonModes.rawValue, body)
                CFRunLoopWakeUp(CFRunLoopGetMain())
            default: break
            }
        }
    }
    // M5: a showDialog that fails before showing (empty title), called from a background thread.
    func earlyFailure() {
        DispatchQueue.global().async {
            log("\(self.scenario) early-call isMain=\(Thread.isMainThread)")
            MacDialogManager.shared.showDialog(title: "", options: DialogOptions(alertStyle: .informational,
                                                                               buttons: [DialogButton(title: "OK", isDefault: true)])) { result in
                log("\(self.scenario) early-completion isMain=\(Thread.isMainThread) result=\(result)")
            }
            log("\(self.scenario) early-call-returned")
        }
    }
    /// Opens the alert (`panel == false`) or the open panel through MacDialogManager; `done` after its completion.
    func show(panel: Bool, cancelPath: String, early: Bool, done: @escaping () -> Void) {
        let safety = Timer(timeInterval: 6, repeats: false) { _ in
            log("\(self.scenario) safety-timer abort")
            NSApp.abortModal()
        }
        RunLoop.main.add(safety, forMode: .modalPanel)
        DispatchQueue.global().asyncAfter(deadline: .now() + 0.5) {
            self.enqueueAll()
            if early { self.earlyFailure() }
        }
        DispatchQueue.global().asyncAfter(deadline: .now() + 2.0) { self.cancel(via: cancelPath) }
        var calls = 0
        let finish: (String) -> Void = { result in
            calls += 1
            log("\(self.scenario) completion n=\(calls) isMain=\(Thread.isMainThread) duringModal=\(modalOpen()) result=\(result)")
            safety.invalidate()
            if calls == 1 { done() }
        }
        log("\(scenario) show-call")
        if panel {
            MacDialogManager.shared.showOpenDialog(title: "ntk probe 1a-6c \(scenario)") { result in finish("\(result)") }
        } else {
            MacDialogManager.shared.showDialog(title: "ntk probe 1a-6c \(scenario)",
                                               options: DialogOptions(alertStyle: .informational,
                                                                      buttons: [DialogButton(title: "OK", isDefault: true)])) { result in
                finish("\(result)")
            }
        }
        log("\(scenario) show-returned")
    }
}

let probe = Probe()
let app = NSApplication.shared
app.setActivationPolicy(.regular)

// Scenarios run one after another; each starts 1.5 s after the previous completion (queued work drains).
var scenarios: [(String, (@escaping () -> Void) -> Void)] = [
    ("L-A-gcdCancel", { done in probe.show(panel: false, cancelPath: "gcd", early: false, done: done) }),
    ("L-A-cfCancel", { done in probe.show(panel: false, cancelPath: "cfrunloop", early: false, done: done) }),
    ("L-P-gcdCancel", { done in probe.show(panel: true, cancelPath: "gcd", early: false, done: done) }),
    ("L-P-cfCancel", { done in probe.show(panel: true, cancelPath: "cfrunloop", early: false, done: done) }),
    ("L-A-earlyFailure", { done in probe.show(panel: false, cancelPath: "cfrunloop", early: true, done: done) }),
]
func next() {
    guard !scenarios.isEmpty else {
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { log("done"); exit(0) }
        return
    }
    let (name, run) = scenarios.removeFirst()
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
        probe.scenario = name
        // The probe calls the library from a GCD block on main, as 1a6 entered way A; the library hops itself.
        DispatchQueue.main.async { run { next() } }
    }
}
// A last guard: the whole run never outlives 90 s.
DispatchQueue.main.asyncAfter(deadline: .now() + 90) { log("overall-timeout"); exit(3) }

log("start os=\(ProcessInfo.processInfo.operatingSystemVersionString)")
next()
app.run()
