// macos-c-abi stage 2 TM-1 (part 2 G2-1, G2-4, MP2-21), straight on UNUserNotificationCenter (what the
// library's C entries stand on). Built as dev.ntkprobe.mm13 so that ../1b-pre/mm13-permission-background's
// UI test can answer the permission prompt (its arguments: <log> --request-after <s>). Modes (second arg):
//   --request-after <s>  request [.alert, .sound] after s seconds and log the answer (for the UI test)
//   status               log the authorization status
//   add                  G2-1: with the current status, add an immediate, a 5 s and an "update" (same id
//                        again) request; log each add's completion error, then pending and delivered at once
//                        and 8 s later (after the 5 s one would have fired)
//   order <n>            G2-4: n times: add id X (60 s), removePending([X]) then add X again at once, and
//                        removeAllPending then add Y at once; log whether X / Y are pending after each add's
//                        completion and 0.5 s later
//   nan | repeat30 | repeat60 | zero | value <s> <true|false>  MP2-21: build UNTimeIntervalNotificationTrigger with that input on the main
//                        thread before the app runs, and log whether the process survives or the exception reason
// Only synthetic titles. VM only.
import AppKit
import UserNotifications

let center = UNUserNotificationCenter.current()
func arg(_ i: Int) -> String? { CommandLine.arguments.count > i ? CommandLine.arguments[i] : nil }
func req(_ id: String, _ trigger: UNNotificationTrigger?) -> UNNotificationRequest {
    let c = UNMutableNotificationContent(); c.title = "ntk tm1 \(id)"; c.body = "synthetic"
    return UNNotificationRequest(identifier: id, content: c, trigger: trigger)
}
func add(_ r: UNNotificationRequest) async -> String {
    do { try await center.add(r); return "ok" } catch { let e = error as NSError; return "error \(e.domain)#\(e.code)" }
}
func pendingIDs() async -> [String] { await center.pendingNotificationRequests().map(\.identifier).sorted() }
func deliveredIDs() async -> [String] { await center.deliveredNotifications().map(\.request.identifier).sorted() }
func statusName() async -> String {
    let s = await center.notificationSettings()
    return ["notDetermined", "denied", "authorized", "provisional", "ephemeral"][min(Int(s.authorizationStatus.rawValue), 4)]
}

// MP2-21: built on the main thread before the app runs, with the uncaught exception handler recording the
// reason, so that a raising initializer ends the process with its reason in the log.
NSSetUncaughtExceptionHandler { e in log("uncaught exception \(e.name.rawValue): \(e.reason ?? "-")") }
if arg(2) == "nan" {
    log("building trigger timeInterval .nan")
    let t = UNTimeIntervalNotificationTrigger(timeInterval: .nan, repeats: false)
    log("built \(t.timeInterval) (the process survived)"); exit(0)
}
if arg(2) == "repeat30" {
    log("building trigger 30 s repeats")
    let t = UNTimeIntervalNotificationTrigger(timeInterval: 30, repeats: true)
    log("built \(t.timeInterval) (the process survived)"); exit(0)
}
if arg(2) == "repeat60" {
    log("building trigger 60 s repeats")
    let t = UNTimeIntervalNotificationTrigger(timeInterval: 60, repeats: true)
    log("built \(t.timeInterval) (the process survived)"); exit(0)
}
if arg(2) == "value", let v = Double(arg(3) ?? ""), let rep = arg(4) {
    log("building trigger \(v) s repeats=\(rep)")
    let t = UNTimeIntervalNotificationTrigger(timeInterval: v, repeats: rep == "true")
    log("built \(t.timeInterval) (the process survived)"); exit(0)
}
if arg(2) == "zero" {
    log("building trigger 0 s")
    let t = UNTimeIntervalNotificationTrigger(timeInterval: 0, repeats: false)
    log("built \(t.timeInterval) (the process survived)"); exit(0)
}

NSApplication.shared.setActivationPolicy(.regular)
Task { @MainActor in
    if CommandLine.arguments.contains("--request-after") {
        let s = Double(CommandLine.arguments[CommandLine.arguments.firstIndex(of: "--request-after")! + 1]) ?? 4
        try? await Task.sleep(nanoseconds: UInt64(s * 1e9))
        do { let g = try await center.requestAuthorization(options: [.alert, .sound]); log("answer granted=\(g)") }
        catch { log("answer error \(error)") }
        log("status \(await statusName())"); exit(0)
    }
    switch arg(2) {
    case "status"?:
        log("status \(await statusName())")
    case "add"?:
        log("status \(await statusName())")
        center.removeAllPendingNotificationRequests(); center.removeAllDeliveredNotifications()
        log("add immediate: \(await add(req("tm1-now", nil)))")
        log("add 5s: \(await add(req("tm1-5s", UNTimeIntervalNotificationTrigger(timeInterval: 5, repeats: false))))")
        log("add update (tm1-5s again): \(await add(req("tm1-5s", UNTimeIntervalNotificationTrigger(timeInterval: 5, repeats: false))))")
        log("pending at once \(await pendingIDs()) delivered \(await deliveredIDs())")
        try? await Task.sleep(nanoseconds: 8_000_000_000)
        log("pending after 8 s \(await pendingIDs()) delivered \(await deliveredIDs())")
        center.removeAllPendingNotificationRequests(); center.removeAllDeliveredNotifications()
    case "order"?:
        let n = Int(arg(3) ?? "") ?? 20
        let long = UNTimeIntervalNotificationTrigger(timeInterval: 60, repeats: false)
        var keptX = 0, keptXLater = 0, keptY = 0, keptYLater = 0
        for i in 1...n {
            _ = await add(req("tm1-x", long))
            center.removePendingNotificationRequests(withIdentifiers: ["tm1-x"])
            let a = await add(req("tm1-x", long))
            let p1 = await pendingIDs().contains("tm1-x")
            try? await Task.sleep(nanoseconds: 500_000_000)
            let p2 = await pendingIDs().contains("tm1-x")
            center.removeAllPendingNotificationRequests()
            let b = await add(req("tm1-y", long))
            let q1 = await pendingIDs().contains("tm1-y")
            try? await Task.sleep(nanoseconds: 500_000_000)
            let q2 = await pendingIDs().contains("tm1-y")
            if p1 { keptX += 1 }; if p2 { keptXLater += 1 }; if q1 { keptY += 1 }; if q2 { keptYLater += 1 }
            log("order \(i): removeById+add=\(a) pending=\(p1)/\(p2)  removeAll+add=\(b) pending=\(q1)/\(q2)")
            center.removeAllPendingNotificationRequests()
            try? await Task.sleep(nanoseconds: 200_000_000)
        }
        log("order summary n=\(n) removeById then add kept: \(keptX) at once, \(keptXLater) after 0.5 s; removeAll then add kept: \(keptY) / \(keptYLater)")
    default:
        log("usage")
    }
    exit(0)
}
DispatchQueue.main.asyncAfter(deadline: .now() + 120) { log("overall-timeout"); exit(3) }
NSApp.run()
