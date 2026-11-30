//
//  NotificationDomainErrorTests.swift
//  MacLibraryTests
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import Testing
@testable import MacLibrary

struct NotificationDomainErrorTests {

    // MARK: - Error Codes

    @Test func unsupportedOSHasCode1001() {
        let error = NotificationDomainError.unsupportedOS(minimum: "15.0")
        #expect(error.errorCode == 1001)
    }

    @Test func permissionDeniedHasCode1002() {
        let error = NotificationDomainError.permissionDenied
        #expect(error.errorCode == 1002)
    }

    @Test func permissionRequestFailedHasCode1003() {
        let error = NotificationDomainError.permissionRequestFailed(underlying: FailureDetail(domain: "t", code: 0))
        #expect(error.errorCode == 1003)
    }

    @Test func invalidContentHasCode1101() {
        let error = NotificationDomainError.invalidContent(reason: "test")
        #expect(error.errorCode == 1101)
    }

    @Test func invalidTriggerHasCode1102() {
        let error = NotificationDomainError.invalidTrigger(reason: "test")
        #expect(error.errorCode == 1102)
    }

    /// MP2-23: only the read-back failure of a category change is `isCategoryNotReadBack`; a check that failed before
    /// anything was written, and every other case, is not.
    @Test func onlyTheReadBackFailureIsCategoryNotReadBack() {
        #expect(NotificationDomainError.invalidCategory(reason: NotificationCategoryQueue.notReadBackReason).isCategoryNotReadBack)
        #expect(!NotificationDomainError.invalidCategory(reason: "id must be 1-64 characters").isCategoryNotReadBack)
        #expect(!NotificationDomainError.invalidCategory(reason: "identifier must not be empty").isCategoryNotReadBack)
        #expect(!NotificationDomainError.invalidContent(reason: NotificationCategoryQueue.notReadBackReason).isCategoryNotReadBack)
        #expect(!NotificationDomainError.invalidTrigger(reason: NotificationCategoryQueue.notReadBackReason).isCategoryNotReadBack)
        #expect(!NotificationDomainError.invalidUserInfo.isCategoryNotReadBack)
        #expect(!NotificationDomainError.delegateNotInstalled.isCategoryNotReadBack)
    }

    /// MP2-23: the check of `registerCategory` and `removeCategory` (before anything is written) is not the read-back.
    @MainActor
    @Test func aCategoryCheckIsNotTheReadBack() async {
        let manager = MacNotificationManager(repository: MockNotificationRepository(), categoryCenter: FakeNotificationCategoryCenter())
        do {
            try await manager.registerCategory(NotificationCategory(id: "", actions: []))
            Issue.record("expected invalidCategory")
        } catch {
            #expect(error.errorCode == 1103)
            #expect(!error.isCategoryNotReadBack)
        }
        do {
            try await manager.removeCategory(identifier: "")
            Issue.record("expected invalidCategory")
        } catch {
            #expect(error.errorCode == 1103)
            #expect(!error.isCategoryNotReadBack)
        }
    }

    @Test func invalidCategoryHasCode1103() {
        let error = NotificationDomainError.invalidCategory(reason: "test")
        #expect(error.errorCode == 1103)
    }

    @Test func addFailedHasCode1201() {
        let error = NotificationDomainError.addFailed(underlying: FailureDetail(domain: "t", code: 0))
        #expect(error.errorCode == 1201)
    }

    @Test func setBadgeFailedHasCode1204() {
        let error = NotificationDomainError.setBadgeFailed(underlying: FailureDetail(domain: "t", code: 0))
        #expect(error.errorCode == 1204)
    }

    @Test func openSettingsFailedHasCode1205() {
        let error = NotificationDomainError.openSettingsFailed(underlying: FailureDetail(domain: "t", code: 0))
        #expect(error.errorCode == 1205)
    }

    /// The cases of 2.0.0 (stage 1b C5, C6). `notificationNotFound`, `removeFailed`, `queryFailed`
    /// and `unknown` were removed: nothing in the library made them.
    @Test func theCasesOf2HaveTheirCodes() {
        let errors: [NotificationDomainError] = [.delegateNotInstalled, .unavailableInProcess, .notForeground, .invalidUserInfo]
        #expect(errors.map(\.errorCode) == [1006, 1007, 1008, 1105])
        #expect(errors.map(\.logName) == ["delegateNotInstalled", "unavailableInProcess", "notForeground", "invalidUserInfo"])
    }

    /// A system failure keeps its domain and code only (FailureDetail), and the message does not
    /// show them or any description.
    @Test func aSystemFailureKeepsItsDetail() {
        let error = NotificationDomainError.addFailed(underlying: FailureDetail(domain: "UNErrorDomain", code: 1))
        guard case .addFailed(let detail) = error else { Issue.record("not addFailed"); return }
        #expect(detail == FailureDetail(domain: "UNErrorDomain", code: 1))
        #expect(error.errorMessage == "Failed to add notification request.")
    }

    // MARK: - Error Messages

    @Test func unsupportedOSErrorMessageContainsMinimum() {
        let error = NotificationDomainError.unsupportedOS(minimum: "15.0")
        #expect(error.errorMessage.contains("15.0"))
    }

    @Test func invalidContentErrorMessageContainsReason() {
        let error = NotificationDomainError.invalidContent(reason: "bad title")
        #expect(error.errorMessage.contains("bad title"))
    }
}
