// Shared by the 1b-pre probes (built together with each main.swift by common/build-app.sh): a timed line
// log to the path given as the first argument. A relative path, or a path the process cannot create (the
// App Sandbox), falls back to NSTemporaryDirectory() (inside the container when sandboxed); the path used
// is printed on stdout as "LOG <path>".
import Foundation
let ntkT0 = Date()
let ntkOut: FileHandle = {
    let a = CommandLine.arguments
    // A launch without arguments (a cold start by a notification click) logs next to the last launch's log,
    // as "<that path>.relaunch" (2026-11-29, MM-12: the relaunched process got no arguments).
    let fromArgs: String? = a.count > 1 && !a[1].hasPrefix("-") ? a[1] : nil
    if let f = fromArgs { UserDefaults.standard.set(f + ".relaunch", forKey: "ntkRelaunchLog") }
    let requested = fromArgs ?? UserDefaults.standard.string(forKey: "ntkRelaunchLog") ?? "ntk-probe.log"
    var candidates = [requested.hasPrefix("/") ? requested : NSTemporaryDirectory() + requested]
    candidates.append(NSTemporaryDirectory() + (requested as NSString).lastPathComponent)
    for path in candidates where FileManager.default.createFile(atPath: path, contents: nil) {
        if let h = FileHandle(forWritingAtPath: path) { print("LOG \(path)"); fflush(stdout); return h }
    }
    return FileHandle.standardOutput
}()
func log(_ s: String) {
    let line = String(format: "%.3f ", Date().timeIntervalSince(ntkT0)) + s + " main=\(Thread.isMainThread)\n"
    ntkOut.write(line.data(using: .utf8)!)
}
