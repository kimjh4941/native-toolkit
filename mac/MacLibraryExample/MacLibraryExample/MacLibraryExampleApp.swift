//
//  MacLibraryExampleApp.swift
//  MacLibraryExample
//
//  Created by Kim Jong Hyun on 2025/04/20.
//

import SwiftUI
import MacLibrary
import os

private let logger = Logger(subsystem: "com.jonghyunkim.mac.nativetoolkit.example", category: "MacLibraryExampleApp")

@main
struct MacLibraryExampleApp: App {


    init() {
        logger.debug("init")
        // The library's delegate is installed here, in `App.init` (before the app finishes
        // launching), so that a response that launched the app is classified as the launch
        // response; the event handler is added right after, and receives the events kept until
        // then. It writes to the app-wide store synchronously; the screen reads it from there.
        let installed = MacNotificationManager.shared.installDelegate()
        logger.debug("[init] installDelegate: \(String(describing: installed), privacy: .public)")
        do {
            _ = try MacNotificationManager.shared.events.add { event in
                guard case .response(let response) = event else {
                    logger.debug("[event] openSettings")
                    return
                }
                logger.debug("[event] response notificationId: \(response.notificationIdentifier, privacy: .public), actionId: \(response.actionIdentifier, privacy: .public), userTextLength: \(response.userText?.utf8.count ?? -1, privacy: .public), userInfoKeys: \(response.userInfo.count, privacy: .public), isLaunchResponse: \(response.isLaunchResponse, privacy: .public)")
                NotificationEventLog.shared.record(
                    kind: response.userText == nil ? .action : .textInput,
                    notificationId: response.notificationIdentifier,
                    actionId: response.actionIdentifier,
                    userText: response.userText,
                    userInfoJson: Self.json(of: response.userInfo),
                    isLaunchResponse: response.isLaunchResponse
                )
            }
        } catch {
            logger.error("[init] events.add failed: \(String(describing: error), privacy: .public)")
        }
    }

    /// The user info as a JSON object (sorted keys), as the deprecated receivers handed it over.
    private static func json(of userInfo: [String: String]) -> String {
        guard let data = try? JSONSerialization.data(withJSONObject: userInfo, options: [.sortedKeys]),
              let text = String(data: data, encoding: .utf8) else { return "{}" }
        return text
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}
