//
//  ThreadContractTests.swift
//  MacLibraryCApiTests
//

import Foundation
import Synchronization
import UserNotifications
import XCTest
@testable import MacLibrary
@testable import MacLibraryCApi

/// A repository whose picker and service end at once with "closed, no service": a share completes without any UI.
final class ImmediateShareRepository: ShareRepository, Sendable {
    func presentPicker(content: ShareContent) async throws -> ShareResult {
        ShareResult(completed: false, serviceName: nil)
    }

    func performService(content: ShareContent, serviceName: String) async throws -> ShareResult {
        ShareResult(completed: false, serviceName: nil)
    }

    func canPerformService(content: ShareContent, serviceName: String) async throws -> Bool {
        false
    }
}

/// What each concurrent call returned, written by its thread.
private final class ResultsByIndex: @unchecked Sendable {
    private let lock = NSLock()
    private var errors: [Int32]
    private var ids: [UInt64]

    init(count: Int) {
        errors = Array(repeating: -1, count: count)
        ids = Array(repeating: 0, count: count)
    }

    func set(_ index: Int, error: Int32, id: UInt64) {
        lock.withLock {
            errors[index] = error
            ids[index] = id
        }
    }

    func error(_ index: Int) -> Int32 { lock.withLock { errors[index] } }
    func id(_ index: Int) -> UInt64 { lock.withLock { ids[index] } }
}

/// Part 1, chapter 6 for every function of part 2 (TB-8; part 2, 12.1 "main を待たない" and the rows of the races):
/// **no public function waits for the main thread**; what is accepted completes and releases once each on the main
/// thread after the call; many threads calling at once; and the orders of part 1, 5.7 held in place through the C
/// functions. Nothing here shows a dialog, a panel or a picker, or reaches the notification center or the general
/// pasteboard: Dialog requests are cancelled in the call (the host has no window either), Clipboard uses a named
/// pasteboard of the test and cancels its detections in the call, Notification runs over `FakeNotifications` and a
/// fake of the events, and Share over `ImmediateShareRepository`.
@MainActor
final class ThreadContractTests: VMGatedTestCase {
    private var inputs: CInputs!
    private var fake: FakeNotifications!
    private var pasteboards: [String] = []

    private static let completingEvents = NotificationReceiver.Events(
        isDelegateInstalled: { true }, subscribe: { _ in }, launchResponse: { nil })
    private static let closedEvents = NotificationReceiver.Events(
        isDelegateInstalled: { false },
        subscribe: { _ in XCTFail("the library's hub was reached without a fake") },
        launchResponse: {
            XCTFail("launchResponse was reached without a fake")
            return nil
        })

    override func setUp() async throws {
        inputs = CInputs()
        fake = FakeNotifications()
        NotificationReceiver.use(fake.operations())
        NotificationReceiver.events.withLock { $0 = Self.completingEvents }
        ShareReceiver.use(.manager(MacShareManager(repository: ImmediateShareRepository())))
        ClipboardReceiver.use(.manager)
        DialogReceiver.use(.manager)
    }

    /// The closed fakes stay after this class: a block queued here that runs later finds them, not the library.
    override func tearDown() async throws {
        for name in pasteboards {
            let probe = ClipboardProbe()
            if ntk_clipboard_remove_pasteboard_async(inputs.scope(NTK_CLIPBOARD_SCOPE_NAMED, name), probeDone, probe.userData, probeRelease) == clipboardNone {
                await awaitMain { probe.releases.count == 1 }
            }
        }
        pasteboards.removeAll()
        await settleMainAsync()
        NotificationReceiver.use(FakeNotifications.failing)
        NotificationReceiver.events.withLock { $0 = Self.closedEvents }
        ShareReceiver.use(.manager(MacShareManager(repository: ImmediateShareRepository())))
        inputs.free()
    }

    // MARK: - Helpers

    /// A named pasteboard of the test, made through C and removed in `tearDown`.
    private func namedPasteboard() -> String {
        let name = "com.jonghyunkim.nativetoolkit.capitests.thread.\(UUID().uuidString)"
        var request = ntk_clipboard_create_request()
        request.struct_size = UInt32(MemoryLayout<ntk_clipboard_create_request>.size)
        request.kind = ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_NAMED)
        request.name = inputs.text(name)
        let probe = ClipboardProbe()
        XCTAssertEqual(ntk_clipboard_create_pasteboard_async(inputs.one(request), probeScope, probe.userData, probeRelease), clipboardNone)
        runMainUntil { probe.releases.count == 1 }
        pasteboards.append(name)
        return name
    }

    private func builder(id: String = "n1") -> OpaquePointer? {
        var out: OpaquePointer?
        XCTAssertEqual(ntk_notification_content_create(id, "Title", &out), notificationNone)
        return out
    }

    /// Takes away the interactions and settings requests an earlier test left held in the process's ledgers.
    private func drainHeldEvents() {
        let (interactions, settings) = (ClipboardProbe(), ClipboardProbe())
        var first: OpaquePointer?
        var second: OpaquePointer?
        XCTAssertEqual(ntk_notification_add_interaction_listener(probeNotificationInteraction, interactions.userData, probeRelease, &first), notificationNone)
        XCTAssertEqual(ntk_notification_add_settings_request_listener(probeNotificationSettingsRequest, settings.userData, probeRelease, &second),
                       notificationNone)
        runMainQueue()
        ntk_notification_listener_remove(first)
        ntk_notification_listener_remove(second)
        runMainUntil { interactions.releases.count == 1 && settings.releases.count == 1 }
    }

    private func response(_ identifier: String) -> NotificationEvent {
        .response(NotificationResponseEvent(notificationIdentifier: identifier, actionIdentifier: UNNotificationDefaultActionIdentifier,
                                            userText: nil, userInfo: [:], isLaunchResponse: false))
    }

    // MARK: - The table of every function

    /// What a call is expected to do after it returned.
    private enum After {
        /// Returns at once; nothing comes later.
        case nothing
        /// Accepted: one completion and then one release, on the main thread, once it runs again. `free` frees a
        /// handle the probe kept.
        case completesOnMain(free: (OpaquePointer) -> Void)
        /// A registration added and removed inside the call: one release on the main thread, no callback.
        case releasesOnMain
    }

    private struct Call: @unchecked Sendable {
        let name: String
        var expected: Int32 = 0
        let after: After
        let run: (ClipboardProbe) -> Int32
    }

    private static let completes = After.completesOnMain(free: { _ in })

    /// Every function of the five headers (part 2, 8.2: 104), each with an input it accepts where it takes one.
    /// `testTheTableIsEveryFunction` checks the names against the public headers.
    private func everyFunction() -> [Call] {
        let name = namedPasteboard()
        let removable = namedPasteboard()
        let scope = inputs.scope(NTK_CLIPBOARD_SCOPE_NAMED, name)
        let removableScope = inputs.scope(NTK_CLIPBOARD_SCOPE_NAMED, removable)
        let content = inputs.content([[("public.utf8-plain-text", "x")]])
        var ownershipValue = ntk_clipboard_ownership()
        ownershipValue.struct_size = UInt32(MemoryLayout<ntk_clipboard_ownership>.size)
        ownershipValue.scope = scope
        ownershipValue.change_count = 1
        let ownership = inputs.one(ownershipValue)
        let plainType = inputs.text("public.utf8-plain-text")
        var uniqueValue = ntk_clipboard_create_request()
        uniqueValue.struct_size = UInt32(MemoryLayout<ntk_clipboard_create_request>.size)
        uniqueValue.kind = ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_NAMED)
        let createdName = "com.jonghyunkim.nativetoolkit.capitests.thread.created.\(UUID().uuidString)"
        uniqueValue.name = inputs.text(createdName)
        pasteboards.append(createdName)
        let create = inputs.one(uniqueValue)
        let number = ntk_clipboard_patterns(NTK_CLIPBOARD_PATTERN_NUMBER)

        let string = Handle.makeString("s")
        let bytes = Handle.makeBytes([1, 2])
        let list = Handle.makeStringList(["a"])

        var alertValue = ntk_dialog_alert_request()
        alertValue.struct_size = UInt32(MemoryLayout<ntk_dialog_alert_request>.size)
        alertValue.title = inputs.text("Thread")
        var button = ntk_dialog_alert_button()
        button.struct_size = UInt32(MemoryLayout<ntk_dialog_alert_button>.size)
        button.title = inputs.text("OK")
        alertValue.buttons = inputs.one(button)
        alertValue.button_count = 1
        let alert = inputs.one(alertValue)
        var openValue = ntk_dialog_open_panel_request()
        openValue.struct_size = UInt32(MemoryLayout<ntk_dialog_open_panel_request>.size)
        let open = inputs.one(openValue)
        var saveValue = ntk_dialog_save_panel_request()
        saveValue.struct_size = UInt32(MemoryLayout<ntk_dialog_save_panel_request>.size)
        let save = inputs.one(saveValue)

        let notification = builder()
        let notificationToFree = builder(id: "free")
        var triggerValue = ntk_notification_trigger()
        triggerValue.struct_size = UInt32(MemoryLayout<ntk_notification_trigger>.size)
        triggerValue.kind = ntk_notification_trigger_kind(NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL)
        triggerValue.seconds = 60
        let trigger = inputs.one(triggerValue)
        var categoryValue = ntk_notification_category()
        categoryValue.struct_size = UInt32(MemoryLayout<ntk_notification_category>.size)
        categoryValue.id = inputs.text("cat")
        let category = inputs.one(categoryValue)
        let notificationList = NotificationHandles.makeList([NotificationListEntry(identifier: "n1", title: "t", body: "b", dateMillis: 1)])
        let interaction = NotificationHandles.makeInteraction(NotificationInteractionValue(notificationIdentifier: "n1", actionIdentifier: "a",
                                                                                          userText: nil, userInfoJson: "{}", isLaunch: false))
        let settingsRequest = NotificationHandles.makeSettingsRequest("n1")

        var itemValue = ntk_share_item()
        itemValue.struct_size = UInt32(MemoryLayout<ntk_share_item>.size)
        itemValue.kind = ntk_share_item_kind(NTK_SHARE_ITEM_TEXT)
        itemValue.value = inputs.text("t")
        let item = inputs.one(itemValue)
        var shareValue = ntk_share_request()
        shareValue.struct_size = UInt32(MemoryLayout<ntk_share_request>.size)
        shareValue.items = item
        shareValue.item_count = 1
        let share = inputs.one(shareValue)
        var serviceValue = ntk_share_service_request()
        serviceValue.struct_size = UInt32(MemoryLayout<ntk_share_service_request>.size)
        serviceValue.items = item
        serviceValue.item_count = 1
        let service = inputs.one(serviceValue)
        let shareResult = ShareHandles.makeResult(ShareResultValue(completed: true, serviceName: "s"))

        func sync(_ name: String, _ body: @escaping () -> Void) -> Call {
            Call(name: name, after: .nothing) { _ in
                body()
                return 0
            }
        }

        // A detection and a dialog are cancelled in the same call, before the first main turn: nothing is read or shown.
        func cancelledLoad(_ name: String, _ start: @escaping (UnsafeMutableRawPointer, UnsafeMutablePointer<UInt64>) -> Int32) -> Call {
            Call(name: name, after: Self.completes) { probe in
                var id: UInt64 = 0
                let error = start(probe.userData, &id)
                if error == 0 { _ = ntk_clipboard_cancel_detection(id) }
                return error
            }
        }
        func cancelledDialog(_ name: String, _ show: @escaping (UnsafeMutableRawPointer, UnsafeMutablePointer<UInt64>) -> Int32) -> Call {
            Call(name: name, after: Self.completes) { probe in
                var id: UInt64 = 0
                let error = show(probe.userData, &id)
                if error == 0 { _ = ntk_dialog_cancel(id) }
                return error
            }
        }
        let freeRead: (OpaquePointer) -> Void = { ntk_clipboard_read_result_free($0) }
        let freeSnapshot: (OpaquePointer) -> Void = { ntk_clipboard_snapshot_free($0) }

        return [
            // Common.h
            sync("ntk_version") { _ = ntk_version() },
            sync("ntk_last_system_code") { _ = ntk_last_system_code() },
            sync("ntk_string_data") { _ = ntk_string_data(string) },
            sync("ntk_string_size") { _ = ntk_string_size(string) },
            sync("ntk_string_free") { ntk_string_free(string) },
            sync("ntk_bytes_data") { _ = ntk_bytes_data(bytes) },
            sync("ntk_bytes_size") { _ = ntk_bytes_size(bytes) },
            sync("ntk_bytes_free") { ntk_bytes_free(bytes) },
            sync("ntk_string_list_count") { _ = ntk_string_list_count(list) },
            sync("ntk_string_list_at") { _ = ntk_string_list_at(list, 0, nil) },
            sync("ntk_string_list_free") { ntk_string_list_free(list) },

            // Clipboard.h
            Call(name: "ntk_clipboard_copy_async", after: Self.completes) {
                ntk_clipboard_copy_async(content, nil, scope, probeChangeCount, $0.userData, probeRelease)
            },
            Call(name: "ntk_clipboard_append_async", after: Self.completes) {
                ntk_clipboard_append_async(content, ownership, probeChangeCount, $0.userData, probeRelease)
            },
            Call(name: "ntk_clipboard_read_async", after: .completesOnMain(free: freeRead)) {
                ntk_clipboard_read_async(scope, probeRead, $0.userData, probeRelease)
            },
            Call(name: "ntk_clipboard_read_data_async", after: Self.completes) {
                ntk_clipboard_read_data_async(plainType, scope, probeBytes, $0.userData, probeRelease)
            },
            Call(name: "ntk_clipboard_get_snapshot_async", after: .completesOnMain(free: freeSnapshot)) {
                ntk_clipboard_get_snapshot_async(nil, 0, scope, probeSnapshot, $0.userData, probeRelease)
            },
            Call(name: "ntk_clipboard_clear_async", after: Self.completes) {
                ntk_clipboard_clear_async(scope, probeChangeCount, $0.userData, probeRelease)
            },
            Call(name: "ntk_clipboard_create_pasteboard_async", after: Self.completes) {
                ntk_clipboard_create_pasteboard_async(create, probeScope, $0.userData, probeRelease)
            },
            Call(name: "ntk_clipboard_remove_pasteboard_async", after: Self.completes) {
                ntk_clipboard_remove_pasteboard_async(removableScope, probeDone, $0.userData, probeRelease)
            },
            cancelledLoad("ntk_clipboard_detect_patterns_async") {
                ntk_clipboard_detect_patterns_async(number, scope, probePatterns, $0, probeRelease, $1)
            },
            cancelledLoad("ntk_clipboard_detect_values_async") {
                ntk_clipboard_detect_values_async(number, scope, probeValues, $0, probeRelease, $1)
            },
            cancelledLoad("ntk_clipboard_detect_metadata_async") {
                ntk_clipboard_detect_metadata_async(scope, probeMetadata, $0, probeRelease, $1)
            },
            Call(name: "ntk_clipboard_get_access_behavior_async", after: Self.completes) {
                ntk_clipboard_get_access_behavior_async(scope, probeAccess, $0.userData, probeRelease)
            },
            Call(name: "ntk_clipboard_check_foreground_change_async", after: Self.completes) {
                ntk_clipboard_check_foreground_change_async(scope, probeBool, $0.userData, probeRelease)
            },
            cancelledLoad("ntk_clipboard_cancel_detection") {
                ntk_clipboard_detect_patterns_async(number, scope, probePatterns, $0, probeRelease, $1)
            },
            // Added and removed in the call: the done comes once (CANCELED, 6.1) and then the release.
            Call(name: "ntk_clipboard_add_change_listener_async", after: Self.completes) { probe in
                var listener: OpaquePointer?
                let error = ntk_clipboard_add_change_listener_async(scope, 0, probeChange, probeDone, probe.userData, probeRelease, &listener)
                ntk_clipboard_listener_remove(listener)
                return error
            },
            Call(name: "ntk_clipboard_listener_remove", after: Self.completes) { probe in
                var listener: OpaquePointer?
                let error = ntk_clipboard_add_change_listener_async(scope, 0, probeChange, probeDone, probe.userData, probeRelease, &listener)
                ntk_clipboard_listener_remove(listener)
                return error
            },
            sync("ntk_clipboard_read_result_change_count") { _ = ntk_clipboard_read_result_change_count(nil) },
            sync("ntk_clipboard_read_result_item_count") { _ = ntk_clipboard_read_result_item_count(nil) },
            sync("ntk_clipboard_read_result_item_type_count") { _ = ntk_clipboard_read_result_item_type_count(nil, 0) },
            sync("ntk_clipboard_read_result_item_type_at") { _ = ntk_clipboard_read_result_item_type_at(nil, 0, 0, nil) },
            sync("ntk_clipboard_read_result_data") { _ = ntk_clipboard_read_result_data(nil, 0, "public.utf8-plain-text", nil) },
            sync("ntk_clipboard_read_result_free") { ntk_clipboard_read_result_free(nil) },
            sync("ntk_clipboard_snapshot_change_count") { _ = ntk_clipboard_snapshot_change_count(nil) },
            sync("ntk_clipboard_snapshot_item_count") { _ = ntk_clipboard_snapshot_item_count(nil) },
            sync("ntk_clipboard_snapshot_item_type_count") { _ = ntk_clipboard_snapshot_item_type_count(nil, 0) },
            sync("ntk_clipboard_snapshot_item_type_at") { _ = ntk_clipboard_snapshot_item_type_at(nil, 0, 0, nil) },
            sync("ntk_clipboard_snapshot_matching_count") { _ = ntk_clipboard_snapshot_matching_count(nil) },
            sync("ntk_clipboard_snapshot_matching_at") { _ = ntk_clipboard_snapshot_matching_at(nil, 0) },
            sync("ntk_clipboard_snapshot_free") { ntk_clipboard_snapshot_free(nil) },
            sync("ntk_clipboard_change_scope_kind") { _ = ntk_clipboard_change_scope_kind(nil) },
            sync("ntk_clipboard_change_scope_name") { _ = ntk_clipboard_change_scope_name(nil, nil) },
            sync("ntk_clipboard_change_count") { _ = ntk_clipboard_change_count(nil) },
            sync("ntk_clipboard_change_free") { ntk_clipboard_change_free(nil) },

            // Dialog.h
            cancelledDialog("ntk_dialog_show_alert_async") { ntk_dialog_show_alert_async(alert, nil, probeDialogResult, $0, probeRelease, $1) },
            cancelledDialog("ntk_dialog_show_open_panel_async") { ntk_dialog_show_open_panel_async(open, probeDialogResult, $0, probeRelease, $1) },
            cancelledDialog("ntk_dialog_show_save_panel_async") { ntk_dialog_show_save_panel_async(save, probeDialogResult, $0, probeRelease, $1) },
            cancelledDialog("ntk_dialog_cancel") { ntk_dialog_show_alert_async(alert, nil, probeDialogResult, $0, probeRelease, $1) },
            sync("ntk_dialog_result_answer_kind") { _ = ntk_dialog_result_answer_kind(nil) },
            sync("ntk_dialog_result_button_index") { _ = ntk_dialog_result_button_index(nil) },
            sync("ntk_dialog_result_button_title") { _ = ntk_dialog_result_button_title(nil, nil) },
            sync("ntk_dialog_result_suppression_checked") { _ = ntk_dialog_result_suppression_checked(nil) },
            sync("ntk_dialog_result_path_count") { _ = ntk_dialog_result_path_count(nil) },
            sync("ntk_dialog_result_path_at") { _ = ntk_dialog_result_path_at(nil, 0, nil) },
            sync("ntk_dialog_result_directory") { _ = ntk_dialog_result_directory(nil, nil) },
            sync("ntk_dialog_result_save_path") { _ = ntk_dialog_result_save_path(nil, nil) },
            sync("ntk_dialog_result_free") { ntk_dialog_result_free(nil) },

            // Notification.h. The install is the one main-only function: off the main thread it is WRONG_THREAD at once.
            Call(name: "ntk_notification_install", expected: ntk_notification_error(NTK_NOTIFICATION_ERROR_WRONG_THREAD), after: .nothing) { _ in
                ntk_notification_install()
            },
            Call(name: "ntk_notification_request_permission_async", after: Self.completes) {
                ntk_notification_request_permission_async(0, probeNotificationBool, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_get_authorization_status_async", after: Self.completes) {
                ntk_notification_get_authorization_status_async(probeNotificationStatus, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_has_permission_async", after: Self.completes) {
                ntk_notification_has_permission_async(probeNotificationBool, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_open_settings_async", after: Self.completes) {
                ntk_notification_open_settings_async(probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_show_async", after: Self.completes) {
                ntk_notification_show_async(notification, nil, probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_update_async", after: Self.completes) {
                ntk_notification_update_async("n1", notification, nil, probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_schedule_async", after: Self.completes) {
                ntk_notification_schedule_async(notification, trigger, probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_cancel_scheduled_async", after: Self.completes) {
                ntk_notification_cancel_scheduled_async("n1", probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_cancel_all_scheduled_async", after: Self.completes) {
                ntk_notification_cancel_all_scheduled_async(probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_get_scheduled_async", after: Self.completes) {
                ntk_notification_get_scheduled_async(probeNotificationList, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_get_delivered_async", after: Self.completes) {
                ntk_notification_get_delivered_async(probeNotificationList, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_remove_delivered_async", after: Self.completes) {
                ntk_notification_remove_delivered_async("n1", probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_remove_all_delivered_async", after: Self.completes) {
                ntk_notification_remove_all_delivered_async(probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_register_category_async", after: Self.completes) {
                ntk_notification_register_category_async(category, probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_remove_category_async", after: Self.completes) {
                ntk_notification_remove_category_async("cat", probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_set_badge_count_async", after: Self.completes) {
                ntk_notification_set_badge_count_async(1, probeNotificationDone, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_get_launch_response_async", after: Self.completes) {
                ntk_notification_get_launch_response_async(probeNotificationLaunch, $0.userData, probeRelease)
            },
            Call(name: "ntk_notification_add_interaction_listener", after: .releasesOnMain) { probe in
                var listener: OpaquePointer?
                let error = ntk_notification_add_interaction_listener(probeNotificationInteraction, probe.userData, probeRelease, &listener)
                ntk_notification_listener_remove(listener)
                return error
            },
            Call(name: "ntk_notification_add_settings_request_listener", after: .releasesOnMain) { probe in
                var listener: OpaquePointer?
                let error = ntk_notification_add_settings_request_listener(probeNotificationSettingsRequest, probe.userData, probeRelease, &listener)
                ntk_notification_listener_remove(listener)
                return error
            },
            Call(name: "ntk_notification_listener_remove", after: .releasesOnMain) { probe in
                var listener: OpaquePointer?
                let error = ntk_notification_add_interaction_listener(probeNotificationInteraction, probe.userData, probeRelease, &listener)
                ntk_notification_listener_remove(listener)
                return error
            },
            sync("ntk_notification_content_create") {
                var out: OpaquePointer?
                _ = ntk_notification_content_create("off.main", "Title", &out)
                ntk_notification_content_free(out)
            },
            sync("ntk_notification_content_set_body") { _ = ntk_notification_content_set_body(notification, "b") },
            sync("ntk_notification_content_set_subtitle") { _ = ntk_notification_content_set_subtitle(notification, "s") },
            sync("ntk_notification_content_set_category") { _ = ntk_notification_content_set_category(notification, "cat") },
            sync("ntk_notification_content_add_user_info") { _ = ntk_notification_content_add_user_info(notification, "k", "v") },
            sync("ntk_notification_content_set_badge") { _ = ntk_notification_content_set_badge(notification, 1) },
            sync("ntk_notification_content_free") { ntk_notification_content_free(notificationToFree) },
            sync("ntk_notification_list_count") { _ = ntk_notification_list_count(notificationList) },
            sync("ntk_notification_list_identifier_at") { _ = ntk_notification_list_identifier_at(notificationList, 0, nil) },
            sync("ntk_notification_list_title_at") { _ = ntk_notification_list_title_at(notificationList, 0, nil) },
            sync("ntk_notification_list_body_at") { _ = ntk_notification_list_body_at(notificationList, 0, nil) },
            sync("ntk_notification_list_date_millis_at") { _ = ntk_notification_list_date_millis_at(notificationList, 0) },
            sync("ntk_notification_list_free") { ntk_notification_list_free(notificationList) },
            sync("ntk_notification_interaction_notification_id") { _ = ntk_notification_interaction_notification_id(interaction, nil) },
            sync("ntk_notification_interaction_action_id") { _ = ntk_notification_interaction_action_id(interaction, nil) },
            sync("ntk_notification_interaction_user_text") { _ = ntk_notification_interaction_user_text(interaction, nil) },
            sync("ntk_notification_interaction_user_info_json") { _ = ntk_notification_interaction_user_info_json(interaction, nil) },
            sync("ntk_notification_interaction_is_launch") { _ = ntk_notification_interaction_is_launch(interaction) },
            sync("ntk_notification_interaction_free") { ntk_notification_interaction_free(interaction) },
            sync("ntk_notification_settings_request_notification_id") { _ = ntk_notification_settings_request_notification_id(settingsRequest, nil) },
            sync("ntk_notification_settings_request_free") { ntk_notification_settings_request_free(settingsRequest) },

            // Share.h
            Call(name: "ntk_share_content_async", after: Self.completes) {
                ntk_share_content_async(share, probeShareResult, $0.userData, probeRelease)
            },
            Call(name: "ntk_share_with_service_async", after: Self.completes) {
                ntk_share_with_service_async("com.example.none", service, probeShareResult, $0.userData, probeRelease)
            },
            sync("ntk_share_result_completed") { _ = ntk_share_result_completed(shareResult) },
            sync("ntk_share_result_service_name") { _ = ntk_share_result_service_name(shareResult, nil) },
            sync("ntk_share_result_free") { ntk_share_result_free(shareResult) },
        ]
    }

    /// The functions the public headers declare: `include/NativeToolkitC/*.h` of the tree these tests were built from
    /// (the VM builds them from its copy of `mac/`; the framework the host embeds has its headers removed on copy).
    private func headerFunctions() throws -> Set<String> {
        let mac = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
        let folder = mac.appendingPathComponent("MacLibraryCApi/include/NativeToolkitC", isDirectory: true)
        let files = try FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil).filter { $0.pathExtension == "h" }
        XCTAssertEqual(Set(files.map(\.lastPathComponent)), ["Common.h", "Clipboard.h", "Dialog.h", "Notification.h", "Share.h"])
        var names: Set<String> = []
        let pattern = try NSRegularExpression(pattern: #"NTK_CALL\s+(ntk_[a-z0-9_]+)\s*\("#)
        for file in files {
            let text = try String(contentsOf: file, encoding: .utf8)
            for match in pattern.matches(in: text, range: NSRange(text.startIndex..., in: text)) {
                if let range = Range(match.range(at: 1), in: text) { names.insert(String(text[range])) }
            }
        }
        return names
    }

    /// The table is every function: the 104 names of the public headers, each once, each exported (part 2, 8.2; TB-8
    /// "全関数が試験の対象に入っていること"). With the 2a check (headers, entries and exported symbols are the same 104),
    /// no function is left out of `testNoFunctionWaitsForTheMainThread`.
    func testTheTableIsEveryFunction() throws {
        let names = everyFunction().map(\.name)
        XCTAssertEqual(names.count, 104)
        XCTAssertEqual(Set(names).count, names.count, "a name twice")
        XCTAssertEqual(Set(names), try headerFunctions(), "the table and the headers differ")
        for name in names {
            XCTAssertNotNil(dlsym(UnsafeMutableRawPointer(bitPattern: -2), name), "not an exported function: \(name)")
        }
    }

    /// Part 1, chapter 6 "main を待たない" for every function (part 2, 12.1): with the main thread stopped (the test
    /// waits for the other thread on it), each call returns in time with what it is expected to return, nothing runs
    /// inside it, and what it accepted completes and releases once each on the main thread when it runs again.
    func testNoFunctionWaitsForTheMainThread() {
        drainHeldEvents()
        for call in everyFunction() {
            let probe = ClipboardProbe()
            let returned = onAnotherThread(timeout: 5) { call.run(probe) }
            XCTAssertEqual(returned, call.expected, "\(call.name) did not return in time, or returned another value")
            XCTAssertEqual(probe.calls, [], "something ran inside \(call.name)")
            switch call.after {
            case .nothing:
                settleMain()
                XCTAssertEqual(probe.calls, [], call.name)
            case .completesOnMain(let free):
                runMainUntil { probe.releases.count == 1 }
                settleMain()
                XCTAssertEqual(probe.calls.count, 2, "\(call.name): \(probe.calls)")
                XCTAssertEqual(probe.calls.last, "release", call.name)
                XCTAssertEqual(probe.releases, [true], call.name)
                XCTAssertFalse(probe.calls.contains { $0.contains("(not main)") }, "\(call.name): a callback off the main thread")
                probe.free(free)
            case .releasesOnMain:
                runMainUntil { probe.releases.count == 1 }
                settleMain()
                XCTAssertEqual(probe.calls, ["release"], call.name)
                XCTAssertEqual(probe.releases, [true], call.name)
            }
        }
    }

    // MARK: - Many threads at once

    /// Part 1, chapter 6 "スレッド": 8 threads × 25 calls at once, of the accepting functions of every feature, with
    /// the main thread stopped. Every call returns NONE; each accepted one completes once and releases once on the
    /// main thread, after the call; the request ids are all different.
    func testEightThreadsTimesTwentyFiveCalls() {
        drainHeldEvents()
        let name = namedPasteboard()
        nonisolated(unsafe) let scope = inputs.scope(NTK_CLIPBOARD_SCOPE_NAMED, name)
        nonisolated(unsafe) let content = builder()
        var alertValue = ntk_dialog_alert_request()
        alertValue.struct_size = UInt32(MemoryLayout<ntk_dialog_alert_request>.size)
        alertValue.title = inputs.text("Thread")
        var button = ntk_dialog_alert_button()
        button.struct_size = UInt32(MemoryLayout<ntk_dialog_alert_button>.size)
        button.title = inputs.text("OK")
        alertValue.buttons = inputs.one(button)
        alertValue.button_count = 1
        nonisolated(unsafe) let alert = inputs.one(alertValue)
        var itemValue = ntk_share_item()
        itemValue.struct_size = UInt32(MemoryLayout<ntk_share_item>.size)
        itemValue.kind = ntk_share_item_kind(NTK_SHARE_ITEM_TEXT)
        itemValue.value = inputs.text("t")
        var shareValue = ntk_share_request()
        shareValue.struct_size = UInt32(MemoryLayout<ntk_share_request>.size)
        shareValue.items = inputs.one(itemValue)
        shareValue.item_count = 1
        nonisolated(unsafe) let share = inputs.one(shareValue)
        let number = ntk_clipboard_patterns(NTK_CLIPBOARD_PATTERN_NUMBER)
        // Each kind: the call, whether it completes, and whether it gives a request id. A listener is added and removed
        // in the call. A share is one of the kinds: the library's queue lets one through at a time and completes the
        // others with SHOW_FAILED, once each all the same.
        let kinds: [(name: String, completes: Bool, call: @Sendable (ClipboardProbe) -> (Int32, UInt64))] = [
            ("dialog", true, { probe in
                var id: UInt64 = 0
                let error = ntk_dialog_show_alert_async(alert, nil, probeDialogResult, probe.userData, probeRelease, &id)
                _ = ntk_dialog_cancel(id)
                return (error, id)
            }),
            ("detection", true, { probe in
                var id: UInt64 = 0
                let error = ntk_clipboard_detect_patterns_async(number, scope, probePatterns, probe.userData, probeRelease, &id)
                _ = ntk_clipboard_cancel_detection(id)
                return (error, id)
            }),
            ("check", true, { (ntk_clipboard_check_foreground_change_async(scope, probeBool, $0.userData, probeRelease), 0) }),
            ("show", true, { (ntk_notification_show_async(content, nil, probeNotificationDone, $0.userData, probeRelease), 0) }),
            ("scheduled", true, { (ntk_notification_get_scheduled_async(probeNotificationList, $0.userData, probeRelease), 0) }),
            ("share", true, { (ntk_share_content_async(share, probeShareResult, $0.userData, probeRelease), 0) }),
            ("interactionListener", false, { probe in
                var listener: OpaquePointer?
                let error = ntk_notification_add_interaction_listener(probeNotificationInteraction, probe.userData, probeRelease, &listener)
                ntk_notification_listener_remove(listener)
                return (error, 0)
            }),
            ("changeListener", true, { probe in
                var listener: OpaquePointer?
                let error = ntk_clipboard_add_change_listener_async(scope, 0, probeChange, probeDone, probe.userData, probeRelease, &listener)
                ntk_clipboard_listener_remove(listener)
                return (error, 0)
            }),
        ]
        let threads = 8
        let rounds = 25
        let table = (0..<threads * rounds).map { _ in ClipboardProbe() }
        let ids = ResultsByIndex(count: threads * rounds)
        let returned = onAnotherThread(timeout: 30) { () -> Bool in
            let group = DispatchGroup()
            // The 8 threads wait here until all are made, then call at once.
            let gate = DispatchSemaphore(value: 0)
            for thread in 0..<threads {
                group.enter()
                Thread.detachNewThread {
                    gate.wait()
                    for round in 0..<rounds {
                        let index = thread * rounds + round
                        let (error, id) = kinds[index % kinds.count].call(table[index])
                        ids.set(index, error: error, id: id)
                    }
                    group.leave()
                }
            }
            for _ in 0..<threads { gate.signal() }
            return group.wait(timeout: .now() + 25) == .success
        }
        XCTAssertEqual(returned, true, "the calls did not all return while the main thread was stopped")
        for index in table.indices {
            XCTAssertEqual(ids.error(index), 0, "call \(index)")
            XCTAssertEqual(table[index].calls, [], "something ran inside call \(index)")
        }
        for index in table.indices {
            let kind = kinds[index % kinds.count]
            runMainUntil { table[index].releases.count == 1 }
            settleMain()
            if kind.completes {
                XCTAssertEqual(table[index].calls.count, 2, "call \(index) \(kind.name): \(table[index].calls)")
            } else {
                XCTAssertEqual(table[index].calls, ["release"], "call \(index) \(kind.name)")
            }
            XCTAssertEqual(table[index].releases, [true], "call \(index) \(kind.name)")
        }
        let requestIDs = table.indices.map { ids.id($0) }.filter { $0 != 0 }
        XCTAssertEqual(requestIDs.count, threads * rounds / kinds.count * 2, "the dialogs and the detections each have an id")
        XCTAssertEqual(Set(requestIDs).count, requestIDs.count, "a request id twice")
        ntk_notification_content_free(content)
    }

    // MARK: - Races held in place through C (part 1, chapter 6 "競合を決まった順で再現する")

    /// 8 threads × 25 cancels of detections the main thread completes at the same time (part 1, 5.7: "main 以外の取り消し
    /// と、main の完了が重なる"; part 2, 12.1 "Clipboard の取り消し"): whichever comes first, one completion (NONE with
    /// the patterns, or CANCELED) and one release. The detections complete inside their start, over a stand-in.
    func testCancelsFromEightThreadsAgainstTheMainThreadsCompletions() {
        var operations = FakeClipboard().operations()
        operations.detectPatterns = { _, _, _, done in done(true, [.number], 0, nil) }
        ClipboardReceiver.use(operations)
        defer { ClipboardReceiver.use(.manager) }
        let scope = inputs.scope(NTK_CLIPBOARD_SCOPE_NAMED, "fake")
        let number = ntk_clipboard_patterns(NTK_CLIPBOARD_PATTERN_NUMBER)
        let threads = 8
        let rounds = 25
        let table = (0..<threads * rounds).map { _ in ClipboardProbe() }
        // Queued before the detections: the cancel threads start when the main thread starts running them.
        let start = DispatchSemaphore(value: 0)
        MainQueue.async { for _ in 0..<threads { start.signal() } }
        var ids: [UInt64] = []
        for probe in table {
            var id: UInt64 = 0
            XCTAssertEqual(ntk_clipboard_detect_patterns_async(number, scope, probePatterns, probe.userData, probeRelease, &id), clipboardNone)
            ids.append(id)
        }
        let cancelIDs = ids
        let done = DispatchGroup()
        for thread in 0..<threads {
            done.enter()
            Thread.detachNewThread {
                start.wait()
                for round in 0..<rounds {
                    _ = ntk_clipboard_cancel_detection(cancelIDs[thread * rounds + round])
                    usleep(1_000)
                }
                done.leave()
            }
        }
        let deadline = Date(timeIntervalSinceNow: 20)
        while done.wait(timeout: .now()) != .success, Date() < deadline {
            RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.001))
        }
        XCTAssertEqual(done.wait(timeout: .now()), .success, "a cancel thread did not finish in 20 s")
        var canceled = 0
        var completed = 0
        defer { print("[ThreadContractTests] cancels against completions: canceled=\(canceled) completed=\(completed)") }
        for (index, probe) in table.enumerated() {
            runMainUntil { probe.releases.count == 1 }
            settleMain()
            XCTAssertEqual(probe.calls.count, 2, "detection \(index): \(probe.calls)")
            XCTAssertEqual(probe.releases, [true], "detection \(index)")
            let line = probe.calls.first ?? ""
            if line == "patterns id=\(ids[index]) error=\(NTK_CLIPBOARD_ERROR_CANCELED) system=0 bits=0" {
                canceled += 1
            } else if line == "patterns id=\(ids[index]) error=0 system=0 bits=\(NTK_CLIPBOARD_PATTERN_NUMBER)" {
                completed += 1
            } else {
                XCTFail("detection \(index): \(line)")
            }
        }
    }

    /// Main stopped: a delivery is queued, the only interaction listener is removed from another thread, and another
    /// delivery is queued; then main runs. The removed listener gets neither, releases once on main, and both wait, in
    /// order, for the next listener (part 1, 5.7; part 2, 12.1 "配っている最中の解除と登録").
    func testADeliveryQueuedBeforeARemovalOffTheMainThreadIsNotDelivered() {
        drainHeldEvents()
        let first = ClipboardProbe()
        var listener: OpaquePointer?
        XCTAssertEqual(ntk_notification_add_interaction_listener(probeNotificationInteraction, first.userData, probeRelease, &listener), notificationNone)
        runMainQueue()
        let removed = UInt(bitPattern: listener)
        let one = response("one")
        let two = response("two")
        MainQueue.async { NotificationReceiver.receive(one) }
        XCTAssertEqual(onAnotherThread { () -> Bool in
            ntk_notification_listener_remove(OpaquePointer(bitPattern: removed))
            return true
        }, true)
        MainQueue.async { NotificationReceiver.receive(two) }
        XCTAssertEqual(first.calls, [])
        runMainQueue()
        runMainUntil { first.releases.count == 1 }
        XCTAssertEqual(first.calls, ["release"], "delivered after the removal")
        let next = ClipboardProbe()
        var nextListener: OpaquePointer?
        XCTAssertEqual(ntk_notification_add_interaction_listener(probeNotificationInteraction, next.userData, probeRelease, &nextListener), notificationNone)
        XCTAssertEqual(next.calls, [], "delivered inside the call")
        runMainQueue()
        XCTAssertEqual(next.calls, [bodyClickLine("one"), bodyClickLine("two")])
        ntk_notification_listener_remove(nextListener)
        runMainUntil { next.releases.count == 1 }
    }

    /// Removal from another thread against deliveries on the main thread, 200 rounds through C: one release on main,
    /// nothing delivered after it, and every event either delivered or held, in order (part 1, 5.7).
    func testRemovalOffTheMainThreadAgainstDeliveriesThroughC() {
        drainHeldEvents()
        for round in 0..<200 {
            let probe = ClipboardProbe()
            var listener: OpaquePointer?
            XCTAssertEqual(ntk_notification_add_interaction_listener(probeNotificationInteraction, probe.userData, probeRelease, &listener),
                           notificationNone)
            runMainQueue()
            let handle = UInt(bitPattern: listener)
            let race = RaceStart()
            let finished = DispatchSemaphore(value: 0)
            Thread.detachNewThread {
                race.waitForGo()
                ntk_notification_listener_remove(OpaquePointer(bitPattern: handle))
                finished.signal()
            }
            race.go(afterSpinning: (round % 20) * 100)
            for index in 0..<5 { NotificationReceiver.receive(response("\(index)")) }
            XCTAssertEqual(finished.wait(timeout: .now() + 10), .success, "round \(round)")
            runMainQueue()
            runMainUntil { probe.releases.count == 1 }
            XCTAssertEqual(probe.releases, [true], "round \(round)")
            let delivered = probe.calls.filter { $0 != "release" }
            XCTAssertEqual(delivered, (0..<delivered.count).map { bodyClickLine("\($0)") }, "round \(round)")
            XCTAssertEqual(probe.calls.last, "release", "delivered after the release, round \(round)")
            NotificationReceiver.receive(response("after"))
            XCTAssertEqual(probe.calls.filter { $0 != "release" }.count, delivered.count, "delivered after the release, round \(round)")

            // What was not delivered waits for the next listener, in order.
            let next = ClipboardProbe()
            var nextListener: OpaquePointer?
            XCTAssertEqual(ntk_notification_add_interaction_listener(probeNotificationInteraction, next.userData, probeRelease, &nextListener),
                           notificationNone)
            runMainQueue()
            XCTAssertEqual(next.calls, (delivered.count..<5).map { bodyClickLine("\($0)") } + [bodyClickLine("after")], "round \(round)")
            ntk_notification_listener_remove(nextListener)
            runMainUntil { next.releases.count == 1 }
        }
    }

    /// The Clipboard change listener removed from another thread against changes delivered on the main thread, 100
    /// rounds: the done once before any change, one release after the removal, and no change after the release (part
    /// 2, 6.1; part 1, 5.7). Over a stand-in of the change hub.
    func testAChangeListenerRemovedOffTheMainThreadAgainstChanges() {
        let fakeClipboard = FakeClipboard()
        ClipboardReceiver.use(fakeClipboard.operations())
        defer { ClipboardReceiver.use(.manager) }
        let scope = inputs.scope(NTK_CLIPBOARD_SCOPE_NAMED, "fake")
        for round in 0..<100 {
            let probe = ClipboardProbe()
            var listener: OpaquePointer?
            XCTAssertEqual(ntk_clipboard_add_change_listener_async(scope, 0, probeChange, probeDone, probe.userData, probeRelease, &listener), clipboardNone)
            runMainUntil { !probe.calls.isEmpty }
            XCTAssertEqual(probe.calls.first, "done error=0 system=0", "round \(round)")
            let handle = UInt(bitPattern: listener)
            let race = RaceStart()
            let finished = DispatchSemaphore(value: 0)
            Thread.detachNewThread {
                race.waitForGo()
                ntk_clipboard_listener_remove(OpaquePointer(bitPattern: handle))
                finished.signal()
            }
            race.go(afterSpinning: (round % 20) * 100)
            for count in 1...5 { fakeClipboard.send(changeCount: count) }
            XCTAssertEqual(finished.wait(timeout: .now() + 10), .success, "round \(round)")
            runMainUntil { probe.releases.count == 1 }
            settleMain()
            fakeClipboard.send(changeCount: 99)
            XCTAssertEqual(probe.releases, [true], "round \(round)")
            XCTAssertEqual(probe.calls.last, "release", "a change after the release, round \(round)")
            let changes = probe.calls.dropFirst().dropLast()
            XCTAssertEqual(Array(changes), (1...5).prefix(changes.count).map { "change kind=1 count=\($0)" }, "round \(round)")
        }
        XCTAssertEqual(fakeClipboard.handlerCount, 0, "every handler was removed from the hub")
    }
}
