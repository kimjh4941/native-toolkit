//
//  ShareErrorTests.swift
//  MacLibraryTests
//
import Testing
@testable import MacLibrary

struct ShareErrorTests {

    // MARK: - Error Codes

    @Test func noValidItemsHasCode1401() {
        #expect(ShareError.noValidItems.errorCode == 1401)
    }

    @Test func invalidURLHasCode1402() {
        #expect(ShareError.invalidURL("bad").errorCode == 1402)
    }

    @Test func imageLoadFailedHasCode1403() {
        #expect(ShareError.imageLoadFailed(path: "/p").errorCode == 1403)
    }

    @Test func fileNotFoundHasCode1404() {
        #expect(ShareError.fileNotFound(path: "/p").errorCode == 1404)
    }

    @Test func noAnchorViewHasCode1405() {
        #expect(ShareError.noAnchorView.errorCode == 1405)
    }

    @Test func serviceUnavailableHasCode1406() {
        #expect(ShareError.serviceUnavailable(name: "x").errorCode == 1406)
    }

    @Test func presentationFailedHasCode1407() {
        let error = ShareError.presentationFailed(FailureDetail(domain: "t", code: 0))
        #expect(error.errorCode == 1407)
    }

    @Test func alreadyInProgressHasCode1408() {
        #expect(ShareError.alreadyInProgress.errorCode == 1408)
    }

    /// The cases added in 2.0.0 (1b C3; `unknown` (1499) was removed: nothing made it, and
    /// `cancelledBySystem` (1412) in C6b: nothing tells that a service ended without a result, SW-12 A').
    @Test func theCasesOf2HaveCodes1409To1411() {
        let errors: [ShareError] = [.invalidItem, .notForeground, .noPresenter]
        #expect(errors.map(\.errorCode) == [1409, 1410, 1411])
    }

    /// A system failure is described by its domain and code only (no localized description).
    @Test func presentationFailedDescribesTheDomainAndCodeOnly() {
        #expect(ShareError.presentationFailed(FailureDetail(domain: "D", code: 7)).errorMessage == "Failed to share: D 7.")
    }

    /// The log names carry no URL, path or service name.
    @Test func theLogNamesHoldNoValues() {
        let errors: [ShareError] = [.invalidURL("https://secret.example"), .imageLoadFailed(path: "/secret"),
                                    .fileNotFound(path: "/secret"), .serviceUnavailable(name: "secret")]
        #expect(!errors.contains { $0.logName.contains("secret") })
    }

    /// The 1.x entry points report a missing window as noAnchorView, as before 2.0.0.
    @Test func theLegacyMappingKeepsNoAnchorView() {
        #expect(ShareError.legacy(.noPresenter).errorCode == ShareError.noAnchorView.errorCode)
        #expect(ShareError.legacy(.notForeground).errorCode == ShareError.notForeground.errorCode)
        #expect(ShareError.legacy(.alreadyInProgress).errorCode == ShareError.alreadyInProgress.errorCode)
    }

    // MARK: - Error Messages

    @Test func noValidItemsMessage() {
        #expect(ShareError.noValidItems.errorMessage == "No shareable items were provided.")
    }

    @Test func invalidURLMessage() {
        #expect(ShareError.invalidURL("bad-url").errorMessage == "Invalid URL: bad-url.")
    }

    @Test func imageLoadFailedMessage() {
        #expect(ShareError.imageLoadFailed(path: "/tmp/a.png").errorMessage == "Failed to load image at path: /tmp/a.png.")
    }

    @Test func fileNotFoundMessage() {
        #expect(ShareError.fileNotFound(path: "/tmp/a.pdf").errorMessage == "File not found at path: /tmp/a.pdf.")
    }

    @Test func noAnchorViewMessage() {
        #expect(ShareError.noAnchorView.errorMessage == "No key window available to anchor the sharing picker.")
    }

    @Test func serviceUnavailableMessage() {
        #expect(ShareError.serviceUnavailable(name: "com.apple.share.Mail.compose").errorMessage
                == "Sharing service unavailable: com.apple.share.Mail.compose.")
    }

    @Test func alreadyInProgressMessage() {
        #expect(ShareError.alreadyInProgress.errorMessage == "A share operation is already in progress.")
    }

    @Test func errorDescriptionMatchesErrorMessage() {
        let error = ShareError.noValidItems
        #expect(error.errorDescription == error.errorMessage)
    }
}
