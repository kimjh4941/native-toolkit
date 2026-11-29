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
        // The only place the receivers are set (the Notification screen no longer replaces them),
        // and before `setup()` makes the library the notification delegate, so that a response
        // that launched the app reaches them. Each receiver writes to the app-wide store
        // synchronously; the screen reads it from there.
        MacNotificationManager.shared.setActionReceivedHandler { notificationId, actionId, userInfoJson in
            logger.debug("[ActionReceived] notificationId: \(notificationId, privacy: .public), actionId: \(actionId, privacy: .public), userInfoJsonLength: \(userInfoJson.utf8.count, privacy: .public)")
            NotificationEventLog.shared.record(
                kind: .action,
                notificationId: notificationId,
                actionId: actionId,
                userText: nil,
                userInfoJson: userInfoJson
            )
        }
        MacNotificationManager.shared.setTextInputActionReceivedHandler { notificationId, actionId, userText, userInfoJson in
            logger.debug("[TextActionReceived] notificationId: \(notificationId, privacy: .public), actionId: \(actionId, privacy: .public), userTextLength: \(userText.utf8.count, privacy: .public), userInfoJsonLength: \(userInfoJson.utf8.count, privacy: .public)")
            NotificationEventLog.shared.record(
                kind: .textInput,
                notificationId: notificationId,
                actionId: actionId,
                userText: userText,
                userInfoJson: userInfoJson
            )
        }
        MacNotificationManager.shared.setup()
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}
