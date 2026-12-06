// macos-c-abi 1b MM-9 (Swift design 8.5.4): a command-line tool without an app bundle touches
// MacNotificationManager.shared and calls installDelegate() and every entry in turn. Nothing may stop the
// process; each entry returns its result or NotificationDomainError (unavailableInProcess where the
// system needs an app bundle). Links MacLibrary of the commit under test (-F, rpath to the framework's
// folder) and ../1b-pre/common/log.swift. Run only in the test VM. Nothing is shown: there is no bundle.
import Foundation
import UserNotifications
import MacLibrary

func step<T>(_ name: String, _ body: () async throws -> T) async {
    do { log("\(name) success \(try await body())") }
    catch let e as NotificationDomainError { log("\(name) failure \(e) code=\(e.errorCode)") }
    catch { log("\(name) failure (another error) \(error)") }
}

log("bundleIdentifier=\(Bundle.main.bundleIdentifier ?? "nil") bundlePath=\(Bundle.main.bundleURL.lastPathComponent)")
let content = NotificationContent(id: "ntk-mm9", title: "ntk mm9 synthetic")
Task { @MainActor in
    let manager = MacNotificationManager.shared
    log("installDelegate \(manager.installDelegate())")
    manager.setup()
    log("setup returned")
    await step("launchResponse") { String(describing: try manager.launchResponse()) }
    await step("getAuthorizationStatus") { try await manager.getAuthorizationStatus() }
    await step("hasPermission") { try await manager.hasPermission() }
    await step("requestPermission") { try await manager.requestPermission(options: [.alert], presenter: .applicationModal) }
    await step("show") { try await manager.show(content: content) }
    await step("update") { try await manager.update(identifier: "ntk-mm9", content: content) }
    await step("schedule") { try await manager.schedule(content: content, trigger: .timeInterval(seconds: 60, repeats: false)) }
    await step("getScheduled") { try await manager.getScheduled().count }
    await step("getDelivered") { try await manager.getDelivered().count }
    await step("registerCategory") { try await manager.registerCategory(NotificationCategory(id: "ntk-mm9-cat", actions: [])) }
    await step("removeCategory") { try await manager.removeCategory(identifier: "ntk-mm9-cat") }
    await step("setBadgeCount") { try await manager.setBadgeCount(0) }
    manager.cancelScheduled(identifier: "ntk-mm9"); log("cancelScheduled returned")
    manager.cancelAllScheduled(); log("cancelAllScheduled returned")
    manager.removeDelivered(identifier: "ntk-mm9"); log("removeDelivered returned")
    manager.removeAllDelivered(); log("removeAllDelivered returned")
    log("done (the process did not stop)")
    exit(0)
}
RunLoop.main.run(until: Date().addingTimeInterval(30))
log("timeout")
exit(3)
