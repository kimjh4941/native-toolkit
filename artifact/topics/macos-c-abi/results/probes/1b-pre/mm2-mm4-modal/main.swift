// macos-c-abi 1b-pre MM-2 / MM-3 / MM-4 (Swift design SW-3, SW-4, SW-5, 8.1.5): a stand-in of the
// library's presentation queue (A': CFRunLoopPerformBlock in common modes + CFRunLoopWakeUp) to measure
//   MM-2  how long a request made on another thread, or the queue's next item, takes to start, also when
//         the run loop is asleep; that the second item starts only after the first runModal returned
//   MM-3  cancelling our alert while a host alert is above it: the "close when we are front again"
//         observer (CFRunLoopObserver, beforeWaiting, modal panel + common modes) closes ours right after
//         the host alert closes, without a timer; and the completion is delivered at cancel time
//   MM-4  runModal's return value for alert / NSOpenPanel / NSSavePanel when closed by our abortModal,
//         by a "host" abortModal, by stopModal, by stopModal(withCode:), and by closing the window
// Everything closes itself (safety timers in the modal panel mode). Run only in the test VM.
import AppKit

func onRunLoop(_ body: @escaping () -> Void) {
    CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.commonModes.rawValue, body)
    CFRunLoopWakeUp(CFRunLoopGetMain())
}
func safety(_ s: TimeInterval, _ label: String) -> Timer {
    let t = Timer(timeInterval: s, repeats: false) { _ in log("\(label) SAFETY abort (should not happen)"); NSApp.abortModal() }
    RunLoop.main.add(t, forMode: .modalPanel); return t
}
func afterOnRunLoop(_ s: TimeInterval, _ body: @escaping () -> Void) {
    DispatchQueue.global().asyncAfter(deadline: .now() + s) { onRunLoop(body) }
}

// ---- the queue stand-in ----
final class Queue {
    struct Item { let name: String; let run: (@escaping () -> Void) -> Void }
    var items: [Item] = []
    var busy = false
    var enqueuedAt: [String: Date] = [:]
    func enqueue(_ name: String, _ run: @escaping (@escaping () -> Void) -> Void) {
        let t = Date()
        DispatchQueue.main.async {               // acceptance is on main, in the order queued
            self.enqueuedAt[name] = t
            self.items.append(Item(name: name, run: run)); self.pump()
        }
    }
    func pump() {
        guard !busy, !items.isEmpty else { return }
        busy = true
        let item = items.removeFirst()
        onRunLoop {
            log("start \(item.name) latency=\(String(format: "%.4f", Date().timeIntervalSince(self.enqueuedAt[item.name] ?? Date())))s modalBefore=\(NSApp.modalWindow != nil)")
            item.run { self.busy = false; self.pump() }
        }
    }
}
let queue = Queue()

// ---- MM-4: return values ----
enum Closer: String, CaseIterable { case ourAbort, hostAbort, stop, stopWithCode, closeWindow }
func close(_ how: Closer, window: NSWindow?) {
    switch how {
    case .ourAbort, .hostAbort: NSApp.abortModal()
    case .stop: NSApp.stopModal()
    case .stopWithCode: NSApp.stopModal(withCode: NSApplication.ModalResponse(rawValue: 4242))
    case .closeWindow: window?.close()
    }
}
func mm4(_ kind: String, _ how: Closer, done: @escaping () -> Void) {
    queue.enqueue("MM4-\(kind)-\(how.rawValue)") { end in
        var window: NSWindow?
        let s = safety(5, "MM4-\(kind)-\(how.rawValue)")
        afterOnRunLoop(0.8) { log("MM4 closing kind=\(kind) how=\(how.rawValue) modalIsOurs=\(NSApp.modalWindow === window)"); close(how, window: window) }
        let r: NSApplication.ModalResponse
        switch kind {
        case "alert":
            let a = NSAlert(); a.messageText = "ntk mm4 alert"; a.addButton(withTitle: "OK"); a.addButton(withTitle: "Two")
            window = a.window; r = a.runModal()
        case "open":
            let p = NSOpenPanel(); p.message = "ntk mm4 open"; window = p; r = p.runModal()
        default:
            let p = NSSavePanel(); p.message = "ntk mm4 save"; window = p; r = p.runModal()
        }
        s.invalidate()
        log("MM4 result kind=\(kind) how=\(how.rawValue) response=\(r.rawValue) (OK=\(NSApplication.ModalResponse.OK.rawValue) cancel=\(NSApplication.ModalResponse.cancel.rawValue) abort=\(NSApplication.ModalResponse.abort.rawValue) stop=\(NSApplication.ModalResponse.stop.rawValue) first=\(NSApplication.ModalResponse.alertFirstButtonReturn.rawValue))")
        end(); done()
    }
}

// ---- MM-3: cancel while a host modal is above ours ----
final class FrontAgainObserver {
    var observer: CFRunLoopObserver?
    init(ours: NSWindow, onFront: @escaping () -> Void) {
        observer = CFRunLoopObserverCreateWithHandler(nil, CFRunLoopActivity.beforeWaiting.rawValue, true, 0) { [weak self] _, _ in
            // checked again right before closing
            if NSApp.modalWindow === ours { log("MM3 observer: ours is front again -> close"); self?.remove(); onFront() }
        }
        CFRunLoopAddObserver(CFRunLoopGetMain(), observer, CFRunLoopMode.commonModes)
        CFRunLoopAddObserver(CFRunLoopGetMain(), observer, CFRunLoopMode(RunLoop.Mode.modalPanel.rawValue as CFString))
    }
    func remove() { if let o = observer { CFRunLoopObserverInvalidate(o); observer = nil } }
}
func mm3(hostCloseAfter: TimeInterval, done: @escaping () -> Void) {
    queue.enqueue("MM3-ours") { end in
        let ours = NSAlert(); ours.messageText = "ntk mm3 ours"; ours.addButton(withTitle: "OK")
        let s = safety(10, "MM3-ours")
        var cancelledAt: Date?
        var observer: FrontAgainObserver?
        // the host opens its alert on top of ours
        afterOnRunLoop(0.5) {
            let host = NSAlert(); host.messageText = "ntk mm3 host"; host.addButton(withTitle: "OK")
            let hs = safety(8, "MM3-host")
            // the library cancels our request while the host is front
            DispatchQueue.global().asyncAfter(deadline: .now() + 0.5) {
                DispatchQueue.main.async {
                    cancelledAt = Date()
                    let front = NSApp.modalWindow === ours.window
                    log("MM3 cancel: completion(cancelled) delivered now; oursFront=\(front)")
                    if front { NSApp.abortModal() } else { observer = FrontAgainObserver(ours: ours.window) { NSApp.abortModal() } }
                }
            }
            let hostCloser = Timer(timeInterval: hostCloseAfter, repeats: false) { _ in log("MM3 host closes itself"); NSApp.abortModal() }
            RunLoop.main.add(hostCloser, forMode: .modalPanel)
            log("MM3 host enter"); let r = host.runModal(); hs.invalidate(); log("MM3 host return response=\(r.rawValue)")
        }
        log("MM3 ours enter"); let r = ours.runModal(); s.invalidate(); observer?.remove()
        log("MM3 ours return response=\(r.rawValue) sinceCancel=\(String(format: "%.3f", Date().timeIntervalSince(cancelledAt ?? Date())))s")
        end(); done()
    }
}

// ---- MM-2: latency and order ----
func mm2(done: @escaping () -> Void) {
    var finished = 0
    let fin = { finished += 1; if finished == 3 { done() } }
    for (i, delay) in [0.0, 0.0, 2.0].enumerated() {
        // two requests made from another thread at once (the second waits), a third after the run loop slept
        DispatchQueue.global().asyncAfter(deadline: .now() + delay) {
            queue.enqueue("MM2-\(i)") { end in
                let a = NSAlert(); a.messageText = "ntk mm2 \(i)"; a.addButton(withTitle: "OK")
                let closer = Timer(timeInterval: 0.6, repeats: false) { _ in NSApp.abortModal() }
                RunLoop.main.add(closer, forMode: .modalPanel)
                let s = safety(4, "MM2-\(i)")
                log("MM2-\(i) enter"); let r = a.runModal(); s.invalidate(); log("MM2-\(i) return response=\(r.rawValue)")
                end(); fin()
            }
        }
    }
}

var steps: [(@escaping () -> Void) -> Void] = [{ mm2(done: $0) }, { mm3(hostCloseAfter: 2.0, done: $0) }, { mm3(hostCloseAfter: 0.2, done: $0) }]
for kind in ["alert", "open", "save"] { for how in Closer.allCases { steps.append({ mm4(kind, how, done: $0) }) } }
func next() {
    guard !steps.isEmpty else { DispatchQueue.main.asyncAfter(deadline: .now() + 1) { log("done"); exit(0) }; return }
    let step = steps.removeFirst()
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { step { next() } }
}
log("start os=\(ProcessInfo.processInfo.operatingSystemVersionString)")
let app = NSApplication.shared
app.setActivationPolicy(.regular)
DispatchQueue.main.async { NSApp.activate(ignoringOtherApps: true); next() }
app.run()
