//
//  NotificationSampleView.swift
//  MacLibraryExample
//
//  Created by Kim Jong Hyun on 2026/05/09.
//

import SwiftUI
import MacLibrary
import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.mac.nativetoolkit.example", category: "NotificationSampleView")

/// Single source of truth for the accessibility identifiers exposed by `NotificationSampleView`.
///
/// A button's name is its title without the part in parentheses, starting with a capital
/// letter (the rule of the Clipboard screen's `clipboard.button.<name>`). Only the badge buttons
/// keep their number.
enum NotificationSampleIdentifiers {

    static let result = "notification.result"
    /// The last event the app received (`NotificationEventSnapshot.displayValue`).
    static let lastEvent = "notification.lastEvent"
    /// Which copy of the sample is running (`SampleLaunchCopy`).
    static let launchCopy = "notification.launchCopy"
    /// Whether the last event is the launch response (`NotificationEventSnapshot.launchDisplayValue`).
    static let lastEventLaunch = "notification.lastEventLaunch"
    /// The last response the sample's own delegate received (`HostNotificationLog.displayValue`).
    static let hostEvent = "notification.hostEvent"
    /// The notifications the sample's own delegate was asked to present (`HostNotificationLog.presentedValue`).
    static let hostPresented = "notification.hostPresented"
    /// How the library's delegate was set up (`NotificationSetupStatus.displayValue`).
    static let setup = "notification.setup"

    static func section(_ name: Section) -> String { "notification.section.\(name.rawValue)" }
    static func button(_ name: ButtonName) -> String { "notification.button.\(name.rawValue)" }

    enum Section: String, CaseIterable {
        case permission
        case show
        case updateCancelRemove
        case schedule
        case query
        case badge
        case category
    }

    enum ButtonName: String, CaseIterable {
        case requestPermission = "RequestPermission"
        case hasPermission = "HasPermission"
        case authorizationStatus = "AuthorizationStatus"
        case openNotificationSettings = "OpenNotificationSettings"
        case showImmediate = "ShowImmediate"
        /// A notification posted without the library: the sample's own delegate receives it (MM-7).
        case showHostNotification = "ShowHostNotification"
        case showTimeInterval = "ShowTimeInterval"
        case showCalendar = "ShowCalendar"
        case updateById = "UpdateById"
        case cancelById = "CancelById"
        case cancelAll = "CancelAll"
        case removeDeliveredById = "RemoveDeliveredById"
        case removeAllDelivered = "RemoveAllDelivered"
        case scheduleTimeInterval = "ScheduleTimeInterval"
        case scheduleCalendar = "ScheduleCalendar"
        case cancelScheduledById = "CancelScheduledById"
        case cancelAllScheduled = "CancelAllScheduled"
        case getScheduled = "GetScheduled"
        case getDelivered = "GetDelivered"
        case setBadgeCount1 = "SetBadgeCount1"
        case setBadgeCount0 = "SetBadgeCount0"
        case registerCategory = "RegisterCategory"
        case removeCategory = "RemoveCategory"
    }
}

struct NotificationSampleView: View {

    private typealias ID = NotificationSampleIdentifiers


    private let notificationId = "mac-sample-notification"
    private let scheduledId = "mac-sample-scheduled"
    private let categoryId = "mac-sample-category"

    @State private var resultText = "Result will be displayed here"
    /// Counts the results the screen has shown, so a test can tell a new one from a repeat.
    @State private var resultSequence = 0
    @StateObject private var eventModel = NotificationEventViewModel()
    /// `HostNotificationLog.displayValue`, reloaded on each of its responses and read again in `onAppear` (the menu
    /// makes this screen before a cold start's response is logged).
    @State private var hostEvent = HostNotificationLog.shared.displayValue
    /// `HostNotificationLog.presentedValue`, reloaded with `hostEvent` (also in `onAppear`).
    @State private var hostPresented = HostNotificationLog.shared.presentedValue

    var body: some View {
        VStack(spacing: 12) {
            Text("MacNotificationManager Example")
                .font(.title)
                .fontWeight(.bold)
                .padding(.top, 8)

            Text(resultText)
                .padding()
                .frame(maxWidth: .infinity, alignment: .leading)
                .background(Color.gray.opacity(0.2))
                .cornerRadius(8)
                .padding(.horizontal)
                .accessibilityIdentifier(ID.result)
                // The number travels with the text, so a test reads both from one value.
                .accessibilityValue("#\(resultSequence) \(resultText)")

            Text(eventModel.snapshot.displayValue)
                .font(.caption)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal)
                .accessibilityIdentifier(ID.lastEvent)
                .accessibilityValue(eventModel.snapshot.displayValue)

            Text(eventModel.snapshot.launchDisplayValue)
                .font(.caption)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal)
                .accessibilityIdentifier(ID.lastEventLaunch)
                .accessibilityValue(eventModel.snapshot.launchDisplayValue)

            Text(hostEvent)
                .font(.caption)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal)
                .accessibilityIdentifier(ID.hostEvent)
                .accessibilityValue(hostEvent)
                .onReceive(NotificationCenter.default.publisher(for: HostNotificationLog.didRecord)) { _ in
                    hostEvent = HostNotificationLog.shared.displayValue
                    hostPresented = HostNotificationLog.shared.presentedValue
                }

            Text(hostPresented)
                .font(.caption)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal)
                .accessibilityIdentifier(ID.hostPresented)
                .accessibilityValue(hostPresented)

            Text(NotificationSetupStatus.shared.displayValue)
                .font(.caption)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal)
                .accessibilityIdentifier(ID.setup)
                .accessibilityValue(NotificationSetupStatus.shared.displayValue)

            Text(SampleLaunchCopy.value)
                .font(.caption)
                .foregroundColor(.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal)
                .accessibilityIdentifier(ID.launchCopy)
                .accessibilityValue(SampleLaunchCopy.value)

            ScrollView {
                VStack(spacing: 16) {
                    sectionView(title: "Permission", identifier: .permission) {
                        Button("RequestPermission") {
                            logger.debug("[RequestPermission] called")
                            MacNotificationManager.shared.requestPermission { result in
                                switch result {
                                case .success:
                                    updateResult(isSuccess: true, result: "[requestPermission] granted")
                                case .failure(let error):
                                    if error.errorCode == 1002 || error.errorCode == 1003 {
                                        updateResult(isSuccess: false, result: "[requestPermission] denied. Permission dialog will not appear again. Please enable notifications in Settings.")
                                    } else {
                                        updateResult(error: error, prefix: "[requestPermission]")
                                    }
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.requestPermission))

                        Button("HasPermission") {
                            logger.debug("[HasPermission] called")
                            MacNotificationManager.shared.getAuthorizationStatus { result in
                                switch result {
                                case .success(let status):
                                    let has = status == .authorized || status == .provisional
                                    updateResult(isSuccess: true, result: "[hasPermission] \(has)")
                                case .failure(let error):
                                    updateResult(error: error, prefix: "[hasPermission]")
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.hasPermission))

                        Button("AuthorizationStatus") {
                            logger.debug("[AuthorizationStatus] called")
                            MacNotificationManager.shared.getAuthorizationStatus { result in
                                switch result {
                                case .success(let status):
                                    updateResult(isSuccess: true, result: "[authorizationStatus] \(label(for: status))")
                                case .failure(let error):
                                    updateResult(error: error, prefix: "[authorizationStatus]")
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.authorizationStatus))

                        Button("OpenNotificationSettings") {
                            logger.debug("[OpenNotificationSettings] called")
                            MacNotificationManager.shared.openNotificationSettings { result in
                                handleResult(operation: "openNotificationSettings", result: result)
                            }
                        }
                        .accessibilityIdentifier(ID.button(.openNotificationSettings))
                    }

                    sectionView(title: "Show", identifier: .show) {
                        Button("ShowImmediate") {
                            runWithPermission(operation: "showImmediate") {
                                let immediateId = "\(notificationId)-\(Int(Date().timeIntervalSince1970))"
                                let content = makeContent(id: immediateId, title: "Immediate Notification", body: "Displayed now")
                                logger.debug("[ShowImmediate] before API call id: \(content.id, privacy: .public)")
                                MacNotificationManager.shared.show(content: content) { result in
                                    handleResult(operation: "showImmediate", result: result)
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.showImmediate))

                        Button("ShowHostNotification") {
                            runWithPermission(operation: "showHostNotification") {
                                logger.debug("[ShowHostNotification] posting without the library")
                                SampleHostNotificationDelegate.postHostNotification { error in
                                    DispatchQueue.main.async {
                                        if let error {
                                            updateResult(isSuccess: false, result: "[showHostNotification] error: \(error.localizedDescription)")
                                        } else {
                                            updateResult(isSuccess: true, result: "[showHostNotification] success")
                                        }
                                    }
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.showHostNotification))

                        Button("ShowTimeInterval(10s)") {
                            runWithPermission(operation: "showTimeInterval") {
                                let content = makeContent(id: notificationId, title: "10s Notification", body: "Will be shown after 10 seconds")
                                logger.debug("[ShowTimeInterval] before API call id: \(content.id, privacy: .public)")
                                MacNotificationManager.shared.show(
                                    content: content,
                                    trigger: .timeInterval(seconds: 10, repeats: false)
                                ) { result in
                                    handleResult(operation: "showTimeInterval", result: result)
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.showTimeInterval))

                        Button("ShowCalendar(+1m)") {
                            runWithPermission(operation: "showCalendar") {
                                let content = makeContent(id: notificationId, title: "Calendar Notification", body: "Will be shown in one minute")
                                let components = calendarComponents(afterMinutes: 1)
                                logger.debug("[ShowCalendar] before API call id: \(content.id, privacy: .public)")
                                MacNotificationManager.shared.show(
                                    content: content,
                                    trigger: .calendar(dateComponents: components, repeats: false)
                                ) { result in
                                    handleResult(operation: "showCalendar", result: result)
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.showCalendar))
                    }

                    sectionView(title: "Update / Cancel / Remove", identifier: .updateCancelRemove) {
                        Button("UpdateById") {
                            runWithPermission(operation: "updateById") {
                                let content = makeContent(id: notificationId, title: "Updated Notification", body: "This content was updated")
                                logger.debug("[UpdateById] before API call identifier: \(notificationId, privacy: .public)")
                                MacNotificationManager.shared.update(
                                    identifier: notificationId,
                                    content: content,
                                    trigger: .immediate
                                ) { result in
                                    handleResult(operation: "updateById", result: result)
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.updateById))

                        Button("CancelById") {
                            logger.debug("[CancelById] called id: \(notificationId, privacy: .public)")
                            MacNotificationManager.shared.cancelScheduled(identifier: notificationId)
                            updateResult(isSuccess: true, result: "[cancelById] id=\(notificationId)")
                        }
                        .accessibilityIdentifier(ID.button(.cancelById))

                        Button("CancelAll") {
                            logger.debug("[CancelAll] called")
                            MacNotificationManager.shared.cancelAllScheduled()
                            updateResult(isSuccess: true, result: "[cancelAll] called")
                        }
                        .accessibilityIdentifier(ID.button(.cancelAll))

                        Button("RemoveDeliveredById") {
                            logger.debug("[RemoveDeliveredById] called id: \(notificationId, privacy: .public)")
                            MacNotificationManager.shared.removeDelivered(identifier: notificationId)
                            updateResult(isSuccess: true, result: "[removeDelivered] id=\(notificationId)")
                        }
                        .accessibilityIdentifier(ID.button(.removeDeliveredById))

                        Button("RemoveAllDelivered") {
                            logger.debug("[RemoveAllDelivered] called")
                            MacNotificationManager.shared.removeAllDelivered()
                            updateResult(isSuccess: true, result: "[removeAllDelivered] called")
                        }
                        .accessibilityIdentifier(ID.button(.removeAllDelivered))
                    }

                    sectionView(title: "Schedule", identifier: .schedule) {
                        Button("ScheduleTimeInterval(10s)") {
                            runWithPermission(operation: "scheduleTimeInterval") {
                                let content = makeContent(id: scheduledId, title: "Scheduled Notification", body: "Scheduled in 10 seconds")
                                logger.debug("[ScheduleTimeInterval] before API call id: \(content.id, privacy: .public)")
                                MacNotificationManager.shared.schedule(
                                    content: content,
                                    trigger: .timeInterval(seconds: 10, repeats: false)
                                ) { result in
                                    handleResult(operation: "scheduleTimeInterval", result: result)
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.scheduleTimeInterval))

                        Button("ScheduleCalendar(+1m)") {
                            runWithPermission(operation: "scheduleCalendar") {
                                let content = makeContent(id: scheduledId, title: "Scheduled Calendar", body: "Scheduled by calendar")
                                let components = calendarComponents(afterMinutes: 1)
                                logger.debug("[ScheduleCalendar] before API call id: \(content.id, privacy: .public)")
                                MacNotificationManager.shared.schedule(
                                    content: content,
                                    trigger: .calendar(dateComponents: components, repeats: false)
                                ) { result in
                                    handleResult(operation: "scheduleCalendar", result: result)
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.scheduleCalendar))

                        Button("CancelScheduledById") {
                            logger.debug("[CancelScheduledById] called id: \(scheduledId, privacy: .public)")
                            MacNotificationManager.shared.cancelScheduled(identifier: scheduledId)
                            updateResult(isSuccess: true, result: "[cancelScheduled] id=\(scheduledId)")
                        }
                        .accessibilityIdentifier(ID.button(.cancelScheduledById))

                        Button("CancelAllScheduled") {
                            logger.debug("[CancelAllScheduled] called")
                            MacNotificationManager.shared.cancelAllScheduled()
                            updateResult(isSuccess: true, result: "[cancelAllScheduled] called")
                        }
                        .accessibilityIdentifier(ID.button(.cancelAllScheduled))
                    }

                    sectionView(title: "Query", identifier: .query) {
                        Button("GetScheduled") {
                            logger.debug("[GetScheduled] called")
                            MacNotificationManager.shared.getScheduled { result in
                                switch result {
                                case .success(let items):
                                    let ids = items.map { $0.identifier }.joined(separator: ", ")
                                    updateResult(isSuccess: true, result: "[getScheduled] count=\(items.count), ids=[\(ids)]")
                                case .failure(let error):
                                    updateResult(error: error, prefix: "[getScheduled]")
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.getScheduled))

                        Button("GetDelivered") {
                            logger.debug("[GetDelivered] called")
                            MacNotificationManager.shared.getDelivered { result in
                                switch result {
                                case .success(let items):
                                    let ids = items.map { $0.identifier }.joined(separator: ", ")
                                    updateResult(isSuccess: true, result: "[getDelivered] count=\(items.count), ids=[\(ids)]")
                                case .failure(let error):
                                    updateResult(error: error, prefix: "[getDelivered]")
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.getDelivered))
                    }

                    sectionView(title: "Badge", identifier: .badge) {
                        Button("SetBadgeCount(1)") {
                            runWithPermission(operation: "setBadgeCount(1)") {
                                logger.debug("[SetBadgeCount] called count: 1")
                                MacNotificationManager.shared.setBadgeCount(1) { result in
                                    handleResult(operation: "setBadgeCount(1)", result: result)
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.setBadgeCount1))

                        Button("SetBadgeCount(0)") {
                            runWithPermission(operation: "setBadgeCount(0)") {
                                logger.debug("[SetBadgeCount] called count: 0")
                                MacNotificationManager.shared.setBadgeCount(0) { result in
                                    handleResult(operation: "setBadgeCount(0)", result: result)
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.setBadgeCount0))
                    }

                    sectionView(title: "Category", identifier: .category) {
                        Button("RegisterCategory") {
                            logger.debug("[RegisterCategory] called id: \(categoryId, privacy: .public)")
                            let category = NotificationCategory(
                                id: categoryId,
                                actions: [
                                    NotificationAction(id: "open", title: "Open", isForeground: true),
                                    NotificationAction(id: "reply", title: "Reply", isTextInput: true, textInputPlaceholder: "MacLibraryExample reply")
                                ]
                            )
                            MacNotificationManager.shared.registerCategory(category) { result in
                                switch result {
                                case .success:
                                    updateResult(isSuccess: true, result: "[registerCategory] Registered. Send a notification and hover over the notification banner and click Options (▼) to see Open / Reply.")
                                case .failure(let error):
                                    updateResult(error: error, prefix: "[registerCategory]")
                                }
                            }
                        }
                        .accessibilityIdentifier(ID.button(.registerCategory))

                        Button("RemoveCategory") {
                            logger.debug("[RemoveCategory] called id: \(categoryId, privacy: .public)")
                            MacNotificationManager.shared.removeCategory(identifier: categoryId) { result in
                                handleResult(operation: "removeCategory", result: result)
                            }
                        }
                        .accessibilityIdentifier(ID.button(.removeCategory))
                    }
                }
                .padding(.trailing, 12)
                .padding(.bottom, 12)
            }
            .padding()
        }
        .navigationTitle("Notification Example")
        .onAppear {
            logger.debug("[onAppear] called")
            // The receivers are set once in `MacLibraryExampleApp.init`. Setting them here again
            // replaced those and lost the events that arrive while the screen is not open.
            eventModel.reload()
            // The menu builds this view before a cold start's response is recorded, so the @State values are stale
            // and didRecord fired before this view listened: read the sample delegate's records again here.
            hostEvent = HostNotificationLog.shared.displayValue
            hostPresented = HostNotificationLog.shared.presentedValue
        }
        .onChange(of: eventModel.snapshot.sequence) { _, _ in
            showEventResult(eventModel.snapshot)
        }
    }

    /// Shows a new event on the result line with the text the screen's own receivers showed
    /// before the receivers moved to `MacLibraryExampleApp.init`.
    private func showEventResult(_ event: NotificationEventSnapshot) {
        logger.debug("[showEventResult] sequence: \(event.sequence, privacy: .public), kind: \(event.kind.rawValue, privacy: .public), notificationId: \(event.notificationId ?? "-", privacy: .public), actionId: \(event.actionId ?? "-", privacy: .public)")
        let notificationId = event.notificationId ?? "-"
        let actionId = event.actionId ?? "-"
        let userInfoJson = event.userInfoJson ?? "-"
        switch event.kind {
        case .action:
            updateResult(isSuccess: true, result: "[actionReceived] notificationId=\(notificationId), actionId=\(actionId), userInfoJson=\(userInfoJson)")
        case .textInput:
            updateResult(isSuccess: true, result: "[textActionReceived] notificationId=\(notificationId), actionId=\(actionId), text=\(event.userText ?? ""), userInfoJson=\(userInfoJson)")
        case .none:
            break
        }
    }

    @ViewBuilder
    private func sectionView<Content: View>(title: String, identifier: NotificationSampleIdentifiers.Section,
                                            @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(title)
                .font(.headline)

            content()
                .buttonStyle(FullWidthPressableButtonStyle())
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.vertical, 4)
        // Without this the section's identifier is pushed onto every button inside it, and
        // the buttons' own identifiers never reach the tests (as on the Clipboard screen).
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier(ID.section(identifier))
    }

    private func makeContent(id: String, title: String, body: String) -> NotificationContent {
        NotificationContent(
            id: id,
            title: title,
            body: body,
            subtitle: "MacLibraryExample",
            categoryIdentifier: categoryId,
            userInfo: ["source": "MacLibraryExample", "id": id],
            badge: nil
        )
    }

    private func calendarComponents(afterMinutes minutes: Int) -> DateComponents {
        let nextDate = Calendar.current.date(byAdding: .minute, value: minutes, to: Date()) ?? Date()
        var components = Calendar.current.dateComponents([.year, .month, .day, .hour, .minute], from: nextDate)
        components.second = 0
        return components
    }

    private func runWithPermission(operation: String, action: @escaping () -> Void) {
        logger.debug("[runWithPermission] operation: \(operation, privacy: .public)")
        MacNotificationManager.shared.getAuthorizationStatus { result in
            switch result {
            case .success(let status):
                if status == .authorized || status == .provisional {
                    action()
                    return
                }
                MacNotificationManager.shared.requestPermission { permissionResult in
                    switch permissionResult {
                    case .success(let granted):
                        if granted {
                            action()
                        } else {
                            updateResult(isSuccess: false, result: "Notification permission is not granted. Please request permission first.")
                        }
                    case .failure(let error):
                        if error.errorCode == 1002 || error.errorCode == 1003 {
                            updateResult(isSuccess: false, result: "Notification permission is not granted. Please request permission first.")
                        } else {
                            updateResult(error: error, prefix: "[\(operation)]")
                        }
                    }
                }
            case .failure(let error):
                updateResult(error: error, prefix: "[\(operation)]")
            }
        }
    }

    private func handleResult(operation: String, result: Result<Void, NotificationDomainError>) {
        switch result {
        case .success:
            logger.debug("[\(operation, privacy: .public)] success")
            updateResult(isSuccess: true, result: "[\(operation)] success")
        case .failure(let error):
            logger.error("[\(operation, privacy: .public)] error: \(String(describing: error), privacy: .public)")
            updateResult(error: error, prefix: "[\(operation)]")
        }
    }

    private func updateResult(error: NotificationDomainError, prefix: String) {
        updateResult(
            isSuccess: false,
            result: "\(prefix) errorCode=\(error.errorCode), errorMessage=\(error.errorMessage)"
        )
    }

    private func updateResult(isSuccess: Bool, result: String?) {
        logger.debug("[updateResult] isSuccess: \(isSuccess, privacy: .public), result: \(result ?? "nil", privacy: .private)")
        DispatchQueue.main.async {
            if isSuccess {
                resultText = "✅ \nResult: \(result ?? "nil")"
            } else {
                resultText = "❌ \nResult: \(result ?? "nil")"
            }
            // In the same main-queue block as the text, so the number and the text change together.
            resultSequence += 1
        }
    }

    private func label(for status: NotificationAuthorizationStatus) -> String {
        switch status {
        case .notDetermined: return "notDetermined"
        case .denied:        return "denied"
        case .authorized:    return "authorized"
        case .provisional:   return "provisional"
        case .unsupported:   return "unsupported"
        @unknown default:    return "unknown"
        }
    }
}

private struct FullWidthPressableButtonStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.body.weight(.semibold))
            .frame(maxWidth: .infinity)
            .padding(.vertical, 10)
            .padding(.horizontal, 12)
            .background(configuration.isPressed ? Color.blue.opacity(0.65) : Color.blue)
            .foregroundColor(.white)
            .cornerRadius(10)
            .opacity(configuration.isPressed ? 0.85 : 1.0)
            .scaleEffect(configuration.isPressed ? 0.98 : 1.0)
            .animation(.easeOut(duration: 0.12), value: configuration.isPressed)
    }
}

#Preview {
    NotificationSampleView()
}
