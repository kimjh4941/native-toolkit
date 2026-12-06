// macos-c-abi 1b-pre 1a-4 (part 1 MP1-16, D-18): (1) an app that embeds the two unsigned frameworks of
// the 1a-9 skeleton launches under each signing combination, and (2) in the App Sandbox, a file chosen
// in NSOpenPanel stays readable for the life of the process and whether it is still readable after a
// relaunch without a bookmark.
//   --mode launch      loads the two embedded frameworks with dlopen by path
//                      and logs the result, then quits (no UI)
//   --mode panel       shows NSOpenPanel (the UI test picks the fixture file), reads it at once, after 5 s,
//                      after a turn of the main queue, and saves the path to the container for --mode reread
//   --mode reread      reads the saved path again in a new process (expected: denied without a bookmark)
// VM only. The fixture file is written by run.sh into ~/ntk/1a4/fixture.txt (outside the container).
import AppKit

func arg(_ n: String) -> String? { let a = CommandLine.arguments; guard let i = a.firstIndex(of: n), i + 1 < a.count else { return nil }; return a[i + 1] }
let mode = arg("--mode") ?? "launch"
let saved = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("ntk-1a4-path.txt")
func tryRead(_ path: String, _ label: String) {
    do { let s = try String(contentsOfFile: path, encoding: .utf8); log("\(label) read ok len=\(s.count)") }
    catch { log("\(label) read failed \((error as NSError).domain)#\((error as NSError).code)") }
}
let app = NSApplication.shared
app.setActivationPolicy(.regular)
switch mode {
case "launch":
    let fw = Bundle.main.privateFrameworksPath ?? "?"
    for name in ["NtkProbeMac", "NtkProbeMacCApi"] {
        let path = "\(fw)/\(name).framework/\(name)"
        let h = dlopen(path, RTLD_NOW)
        log("dlopen \(name) ok=\(h != nil) err=\(h == nil ? String(cString: dlerror()) : "-")")
    }
    log("launch ok sandbox=\(ProcessInfo.processInfo.environment["APP_SANDBOX_CONTAINER_ID"] != nil)")
    exit(0)
case "reread":
    let p = (try? String(contentsOf: saved, encoding: .utf8)) ?? ""
    log("reread path saved=\(!p.isEmpty)"); tryRead(p, "relaunch"); exit(0)
default:
    DispatchQueue.main.async {
        NSApp.activate(ignoringOtherApps: true)
        let panel = NSOpenPanel(); panel.message = "ntk 1a4 choose fixture"
        panel.directoryURL = URL(fileURLWithPath: NSHomeDirectory().components(separatedBy: "/Library/Containers").first! + "/ntk/1a4")
        let r = panel.runModal()
        guard r == .OK, let url = panel.url else { log("panel cancelled \(r.rawValue)"); exit(1) }
        try? FileManager.default.createDirectory(at: saved.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? url.path.write(to: saved, atomically: true, encoding: .utf8)
        tryRead(url.path, "atOnce")
        DispatchQueue.main.async { tryRead(url.path, "nextTurn") }
        DispatchQueue.main.asyncAfter(deadline: .now() + 5) { tryRead(url.path, "after5s"); exit(0) }
    }
}
app.run()
