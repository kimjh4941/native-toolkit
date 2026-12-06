// macos-c-abi 1b-pre 1a-11 (part 1 MP1-17 / 5.15, Swift design SW-15): the reader side. Performs one read
// kind given by --read and records whether the system prompt appeared (the UI test sees it and answers),
// how the main thread behaved while it was up (a 50 ms timer counts ticks and the longest gap), the
// result or error, and how long the completion took. Read kinds:
//   accessBehavior | detectPatterns | detectMetadata | detectValues | string (NSPasteboard.string(forType:))
// With --cancel-after <s> a detect* call is "cancelled" (its result is ignored after s) to see how late a
// completion can come. Only synthetic values written by writer.swift are read. VM only, with the paste
// privacy preview enabled for this app: defaults write dev.ntkprobe.1a11 EnablePasteboardPrivacyDeveloperPreview -bool yes
import AppKit
import DataDetection

func arg(_ n: String) -> String? { let a = CommandLine.arguments; guard let i = a.firstIndex(of: n), i + 1 < a.count else { return nil }; return a[i + 1] }
let kind = arg("--read") ?? "detectPatterns"
var lastTick = Date(); var longestGap = 0.0; var ticks = 0
let ticker = Timer(timeInterval: 0.05, repeats: true) { _ in
    let now = Date(); longestGap = max(longestGap, now.timeIntervalSince(lastTick)); lastTick = now; ticks += 1
}
RunLoop.main.add(ticker, forMode: .common)
func finish(_ s: String, started: Date) {
    log("result kind=\(kind) \(s) elapsed=\(String(format: "%.3f", Date().timeIntervalSince(started)))s ticks=\(ticks) longestMainGap=\(String(format: "%.3f", longestGap))s")
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { exit(0) }
}
func runWriter() {
    // Another process writes the value (the UI test runner is sandboxed and cannot start it), so this read
    // reads content this app did not write.
    let path = arg("--writer") ?? (NSHomeDirectory() + "/ntk/1a11/writer")
    let p = Process(); p.executableURL = URL(fileURLWithPath: path)
    do { try p.run(); p.waitUntilExit(); log("writer exit=\(p.terminationStatus)") } catch { log("writer failed \(error)") }
}
func read() {
    runWriter()
    guard #available(macOS 15.4, *) else { finish("skipped: needs macOS 15.4", started: Date()); return }
    let pb = NSPasteboard.general; let started = Date()
    log("read start kind=\(kind) accessBehavior=\(pb.accessBehavior.rawValue)")
    let patterns: Set<PartialKeyPath<NSPasteboard.DetectedValues>> = [\.probableWebURL, \.phoneNumbers, \.links]
    func failed(_ e: Error) -> String { let n = e as NSError; return "error=\(n.domain)#\(n.code)" }
    switch kind {
    case "accessBehavior": finish("value=\(pb.accessBehavior.rawValue)", started: started)
    case "string": let s = pb.string(forType: .string); finish("string=\(s == nil ? "nil" : "len \(s!.count)")", started: started)
    case "detectPatterns":
        Task { @MainActor in
            do { let p = try await pb.detectedPatterns(for: patterns); finish("patterns=\(p.count)", started: started) }
            catch { finish(failed(error), started: started) } }
    case "detectMetadata":
        Task { @MainActor in
            do { let m = try await pb.detectedMetadata(for: [\NSPasteboard.DetectedMetadata.contentType]); finish("contentType=\(m.contentType?.identifier ?? "nil")", started: started) }
            catch { finish(failed(error), started: started) } }
    default:
        Task { @MainActor in
            do { let v = try await pb.detectedValues(for: patterns); finish("links=\(v.links.count) phones=\(v.phoneNumbers.count) url=\(v.probableWebURL.isEmpty ? "none" : "found")", started: started) }
            catch { finish(failed(error), started: started) } }
    }
    if let c = Double(arg("--cancel-after") ?? "") {
        DispatchQueue.main.asyncAfter(deadline: .now() + c) { log("cancel point reached (a library would complete with cancelled here)") }
    }
}
let window = NSWindow(contentRect: NSRect(x: 200, y: 200, width: 360, height: 120), styleMask: [.titled], backing: .buffered, defer: false)
window.title = "ntk 1a11 reader"
let app = NSApplication.shared
app.setActivationPolicy(.regular)
DispatchQueue.main.async { window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true)
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { read() } }
app.run()
