// macos-c-abi 1b (review v2): after MacNotificationManager.registerCategory, does the system hand back the
// category with the values the library wrote, or does it normalize some of them (titles, options, the
// text input's button title and placeholder)? The library reads back and fails with invalidCategory
// when the values differ, so a normalized value would turn a good registration into an error. Registers
// a few categories through the library, then reads the system's set directly and logs both signatures.
// Links MacLibrary of the commit under test and ../1b-pre/common/log.swift. A .app (needs a bundle). VM only.
import AppKit
import UserNotifications
import MacLibrary

func signature(_ c: UNNotificationCategory) -> String {
    var v = ["\(c.identifier) options=\(c.options.rawValue) intents=\(c.intentIdentifiers)"]
    for a in c.actions {
        var s = "  action \(a.identifier) title=\(a.title) options=\(a.options.rawValue)"
        if let t = a as? UNTextInputNotificationAction { s += " text=\(t.textInputButtonTitle)|\(t.textInputPlaceholder)" }
        v.append(s)
    }
    return v.joined(separator: "\n")
}
let cases: [NotificationCategory] = [
    NotificationCategory(id: "ntk-cat-sample", actions: [
        NotificationAction(id: "open", title: "Open", isForeground: true),
        NotificationAction(id: "reply", title: "Reply", isTextInput: true, textInputPlaceholder: "MacLibraryExample reply")]),
    NotificationCategory(id: "ntk-cat-plain", actions: [NotificationAction(id: "a", title: "Plain")]),
    NotificationCategory(id: "ntk-cat-text-nil", actions: [NotificationAction(id: "t", title: "Text", isTextInput: true)]),
    NotificationCategory(id: "ntk-cat-text-empty", actions: [NotificationAction(id: "t", title: "Text", isTextInput: true, textInputPlaceholder: "")]),
    NotificationCategory(id: "ntk-cat-unicode", actions: [NotificationAction(id: "u", title: "Öffnen 開く 🙂", isForeground: true)]),
    NotificationCategory(id: "ntk-cat-spaces", actions: [NotificationAction(id: "s", title: "  padded  ")]),
    NotificationCategory(id: "ntk-cat-empty", actions: []),
]
NSApplication.shared.setActivationPolicy(.accessory)
Task { @MainActor in
    for c in cases {
        do { try await MacNotificationManager.shared.registerCategory(c); log("register \(c.id) success") }
        catch { log("register \(c.id) failure \(error)") }
    }
    let set = await UNUserNotificationCenter.current().notificationCategories()
    for c in set.filter({ $0.identifier.hasPrefix("ntk-cat-") }).sorted(by: { $0.identifier < $1.identifier }) {
        log("readback\n\(signature(c))")
    }
    for c in cases {
        do { try await MacNotificationManager.shared.removeCategory(identifier: c.id); log("remove \(c.id) success") }
        catch { log("remove \(c.id) failure \(error)") }
    }
    exit(0)
}
DispatchQueue.main.asyncAfter(deadline: .now() + 60) { log("overall-timeout"); exit(3) }
NSApp.run()
