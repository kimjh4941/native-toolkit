//
//  ShareSampleView.swift
//  MacLibraryExample
//
//  Created by Kim Jong Hyun on 2026/07/11.
//

import SwiftUI
import AppKit
import MacLibrary
import os

private let logger = Logger(subsystem: "com.jonghyunkim.mac.nativetoolkit.example", category: "ShareSampleView")

/// Single source of truth for the accessibility identifiers exposed by `ShareSampleView`.
///
/// A button's name is its title, starting with a capital letter (the rule of the Clipboard
/// screen's `clipboard.button.<name>`).
enum ShareSampleIdentifiers {

    static let result = "share.result"
    /// The two anchor views of the 2.0.0 API section (`ShareAnchor.view`), far apart.
    static let leftAnchor = "share.anchor.left"
    static let rightAnchor = "share.anchor.right"
    /// Every completion of `ShareTwiceAtOnce`, in arrival order: `c<n> r<request> <result>`.
    static let requestLog = "share.requestLog"

    static func section(_ name: Section) -> String { "share.section.\(name.rawValue)" }
    static func button(_ name: ButtonName) -> String { "share.button.\(name.rawValue)" }

    enum Section: String, CaseIterable {
        case pickerBasic
        case pickerMultiple
        case pickerFilter
        case directService
        case error
        /// The 2.0.0 entry point: `share(content:presenter:anchor:completion:)`.
        case api2
    }

    enum ButtonName: String, CaseIterable {
        case shareText = "ShareText"
        case shareURL = "ShareURL"
        case shareImage = "ShareImage"
        case shareFile = "ShareFile"
        case shareMultipleImages = "ShareMultipleImages"
        case shareMultipleFiles = "ShareMultipleFiles"
        case shareTextAndURL = "ShareTextAndURL"
        case shareExcludingServices = "ShareExcludingServices"
        case shareViaMail = "ShareViaMail"
        case canPerformMail = "CanPerformMail"
        case shareEmpty = "ShareEmpty"
        case shareInvalidURL = "ShareInvalidURL"
        case shareMissingFile = "ShareMissingFile"
        case shareMissingImage = "ShareMissingImage"
        case shareUnknownService = "ShareUnknownService"
        /// A picker attached to the right half of the left anchor view (`ShareAnchor.view`).
        case shareAnchoredToView = "ShareAnchoredToView"
        /// The same with the right anchor view.
        case shareAnchoredToRightView = "ShareAnchoredToRightView"
        /// Two picker requests in one action: one is shown, the other completes with 1408.
        case shareTwiceAtOnce = "ShareTwiceAtOnce"
        /// A library alert and a picker requested in one action: the picker waits for the alert.
        case shareAfterDialog = "ShareAfterDialog"
    }
}

struct ShareSampleView: View {

    private typealias ID = ShareSampleIdentifiers


    private let mailServiceName = "com.apple.share.Mail.compose"
    private let invalidServiceName = "invalid.service"

    @State private var resultText = "Result will be displayed here"
    /// Counts the results the screen has shown, so a test can tell a new one from a repeat.
    @State private var resultSequence = 0
    /// The anchor views of the 2.0.0 API section.
    @State private var leftAnchor = SampleAnchorHolder()
    @State private var rightAnchor = SampleAnchorHolder()
    /// The completions of the latest `ShareTwiceAtOnce`.
    @State private var requestLog: [String] = []

    var body: some View {
        VStack(spacing: 12) {
            Text("MacShareManager Example")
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

            ScrollView {
                VStack(spacing: 16) {
                    sectionView(title: "Picker - Basic", identifier: .pickerBasic) {
                        Button("ShareText") {
                            Task {
                                await runShare(
                                    label: "shareText",
                                    content: ShareContent(items: [.text("Shared from MacLibraryExample")])
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareText))

                        Button("ShareURL") {
                            Task {
                                await runShare(
                                    label: "shareURL",
                                    content: ShareContent(items: [.url("https://www.apple.com")])
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareURL))

                        Button("ShareImage") {
                            Task {
                                guard let imagePath = prepareSampleImagePath() else {
                                    updateResult(isSuccess: false, result: "[shareImage] Sample image preparation failed")
                                    return
                                }
                                await runShare(
                                    label: "shareImage",
                                    content: ShareContent(items: [.imageFile(path: imagePath)])
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareImage))

                        Button("ShareFile") {
                            Task {
                                guard let fileURL = prepareSampleFileURL() else {
                                    updateResult(isSuccess: false, result: "[shareFile] Sample file preparation failed")
                                    return
                                }
                                await runShare(
                                    label: "shareFile",
                                    content: ShareContent(items: [.file(path: fileURL.path)])
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareFile))
                    }

                    sectionView(title: "Picker - Multiple", identifier: .pickerMultiple) {
                        Button("ShareMultipleImages") {
                            Task {
                                guard let imagePaths = prepareSampleImagePaths(count: 2) else {
                                    updateResult(isSuccess: false, result: "[shareMultipleImages] Sample image preparation failed")
                                    return
                                }
                                await runShare(
                                    label: "shareMultipleImages",
                                    content: ShareContent(items: imagePaths.map { .imageFile(path: $0) })
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareMultipleImages))

                        Button("ShareMultipleFiles") {
                            Task {
                                guard let fileURLs = prepareSampleFileURLs(count: 2) else {
                                    updateResult(isSuccess: false, result: "[shareMultipleFiles] Sample file preparation failed")
                                    return
                                }
                                await runShare(
                                    label: "shareMultipleFiles",
                                    content: ShareContent(items: fileURLs.map { .file(path: $0.path) })
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareMultipleFiles))

                        Button("ShareTextAndURL") {
                            Task {
                                await runShare(
                                    label: "shareTextAndURL",
                                    content: ShareContent(items: [
                                        .text("Check this out"),
                                        .url("https://www.apple.com")
                                    ])
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareTextAndURL))
                    }

                    sectionView(title: "Picker - Filter", identifier: .pickerFilter) {
                        Button("ShareExcludingServices") {
                            Task {
                                await runShare(
                                    label: "shareExcludingServices",
                                    content: ShareContent(
                                        items: [.url("https://www.apple.com")],
                                        excludedServiceTitles: ["Add to Reading List"]
                                    )
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareExcludingServices))
                    }

                    sectionView(title: "Direct Service", identifier: .directService) {
                        Button("ShareViaMail") {
                            Task {
                                await runDirect(
                                    label: "shareViaMail",
                                    content: ShareContent(
                                        items: [.text("Body text")],
                                        recipients: ["test@example.com"],
                                        subject: "Sample Subject"
                                    ),
                                    serviceName: mailServiceName
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareViaMail))

                        Button("CanPerformMail") {
                            Task {
                                await runCanPerform(
                                    label: "canPerformMail",
                                    content: ShareContent(items: [.text("Body text")]),
                                    serviceName: mailServiceName
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.canPerformMail))
                    }

                    sectionView(title: "Error", identifier: .error) {
                        Button("ShareEmpty") {
                            Task {
                                await runShare(label: "shareEmpty", content: ShareContent(items: []))
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareEmpty))

                        Button("ShareInvalidURL") {
                            Task {
                                await runShare(
                                    label: "shareInvalidURL",
                                    content: ShareContent(items: [.url("not a valid url")])
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareInvalidURL))

                        Button("ShareMissingFile") {
                            Task {
                                await runShare(
                                    label: "shareMissingFile",
                                    content: ShareContent(items: [.file(path: "/nonexistent/share-missing.txt")])
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareMissingFile))

                        Button("ShareMissingImage") {
                            Task {
                                await runShare(
                                    label: "shareMissingImage",
                                    content: ShareContent(items: [.imageFile(path: "/nonexistent/share-missing.png")])
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareMissingImage))

                        Button("ShareUnknownService") {
                            Task {
                                await runDirect(
                                    label: "shareUnknownService",
                                    content: ShareContent(items: [.text("Body text")]),
                                    serviceName: invalidServiceName
                                )
                            }
                        }
                        .accessibilityIdentifier(ID.button(.shareUnknownService))
                    }

                    sectionView(title: "2.0.0 API", identifier: .api2) {
                        HStack {
                            SampleAnchorMarker(holder: leftAnchor, identifier: ID.leftAnchor)
                                .frame(width: 120, height: 24)
                            Spacer()
                            SampleAnchorMarker(holder: rightAnchor, identifier: ID.rightAnchor)
                                .frame(width: 120, height: 24)
                        }

                        Button("ShareAnchoredToView") { shareAnchored(to: leftAnchor, label: "shareAnchoredToView") }
                            .accessibilityIdentifier(ID.button(.shareAnchoredToView))

                        Button("ShareAnchoredToRightView") { shareAnchored(to: rightAnchor, label: "shareAnchoredToRightView") }
                            .accessibilityIdentifier(ID.button(.shareAnchoredToRightView))

                        Button("ShareTwiceAtOnce") { shareTwiceAtOnce() }
                            .accessibilityIdentifier(ID.button(.shareTwiceAtOnce))

                        Text(requestLog.isEmpty ? "-" : requestLog.joined(separator: " / "))
                            .font(.caption)
                            .accessibilityIdentifier(ID.requestLog)
                            .accessibilityValue(requestLog.isEmpty ? "-" : requestLog.joined(separator: " / "))

                        Button("ShareAfterDialog") { shareAfterDialog() }
                            .accessibilityIdentifier(ID.button(.shareAfterDialog))
                    }
                }
                .padding(.trailing, 12)
                .padding(.bottom, 12)
            }
            .padding()
        }
        .navigationTitle("Share Example")
    }

    // MARK: - Section helper

    @ViewBuilder
    private func sectionView<Content: View>(title: String, identifier: ShareSampleIdentifiers.Section,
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

    // MARK: - Share execution

    /// Presents the sharing service picker. Invoked from a button action so the picker call
    /// originates from a user click; the underlying `Task { await ... }` hop does not guarantee
    /// `mouseDown` context is preserved (see implementation result v2). Stable display must be
    /// confirmed manually on real hardware.
    private func runShare(label: String, content: ShareContent) async {
        logger.debug("[runShare] label: \(label, privacy: .public), items: \(content.items.count, privacy: .public)")
        do {
            let result = try await MacShareManager.shared.share(content: content)
            logger.debug("[runShare][result] label: \(label, privacy: .public), completed: \(result.completed, privacy: .public), service: \(result.serviceName ?? "nil", privacy: .public)")
            let detail = result.completed
                ? "[\(label)] completed=true, service=\(result.serviceName ?? "nil")"
                : "[\(label)] completed=false (cancelled)"
            updateResult(isSuccess: true, result: detail)
        } catch let error as ShareError {
            logger.error("[runShare][error] label: \(label, privacy: .public), error: \(String(describing: error), privacy: .public)")
            updateResult(isSuccess: false, result: "[\(label)] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage)")
        } catch {
            logger.error("[runShare][error] label: \(label, privacy: .public), error: \(String(describing: error), privacy: .public)")
            updateResult(isSuccess: false, result: "[\(label)] error=\(error.localizedDescription)")
        }
    }

    /// Performs a named sharing service (no picker UI) through the 2.0.0 entry point: it waits in
    /// the library's presentation queue and checks the key or main window like a picker (C ABI
    /// design part 2, MP2-20). Does not depend on `mouseDown` context, so this is a comparatively
    /// stable path to verify even without interactive UI.
    private func runDirect(label: String, content: ShareContent, serviceName: String) async {
        logger.debug("[runDirect] label: \(label, privacy: .public), serviceName: \(serviceName, privacy: .public), items: \(content.items.count, privacy: .public)")
        do {
            let result = try await MacShareManager.shared.shareViaService(content: content, serviceName: serviceName,
                                                                          presenter: .keyOrMainWindow)
            logger.debug("[runDirect][result] label: \(label, privacy: .public), completed: \(result.completed, privacy: .public), service: \(result.serviceName ?? "nil", privacy: .public)")
            let detail = result.completed
                ? "[\(label)] completed=true, service=\(result.serviceName ?? "nil")"
                : "[\(label)] completed=false (cancelled)"
            updateResult(isSuccess: true, result: detail)
        } catch {
            // The error code only: a ShareError can carry a URL or a path (mac.md, errors).
            logger.error("[runDirect][error] label: \(label, privacy: .public), errorCode: \(error.errorCode, privacy: .public)")
            updateResult(isSuccess: false, result: "[\(label)] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage)")
        }
    }

    private func runCanPerform(label: String, content: ShareContent, serviceName: String) async {
        logger.debug("[runCanPerform] label: \(label, privacy: .public), serviceName: \(serviceName, privacy: .public)")
        do {
            let canPerform = try await MacShareManager.shared.canPerform(content: content, serviceName: serviceName)
            logger.debug("[runCanPerform][result] label: \(label, privacy: .public), canPerform: \(canPerform, privacy: .public)")
            updateResult(isSuccess: true, result: "[\(label)] canPerform=\(canPerform)")
        } catch let error as ShareError {
            logger.error("[runCanPerform][error] label: \(label, privacy: .public), error: \(String(describing: error), privacy: .public)")
            updateResult(isSuccess: false, result: "[\(label)] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage)")
        } catch {
            logger.error("[runCanPerform][error] label: \(label, privacy: .public), error: \(String(describing: error), privacy: .public)")
            updateResult(isSuccess: false, result: "[\(label)] error=\(error.localizedDescription)")
        }
    }

    // MARK: - Sample data helpers

    /// Renders the existing `test-image` asset catalog image to a temporary PNG file, since
    /// `.imageFile(path:)` requires a file path (not an asset catalog reference).
    private func prepareSampleImagePath() -> String? {
        guard let image = NSImage(named: "test-image") else {
            logger.error("[prepareSampleImagePath] test-image asset not found")
            return nil
        }
        let destURL = FileManager.default.temporaryDirectory
            .appendingPathComponent("share-sample-image-\(UUID().uuidString).png")
        guard writePNG(image: image, to: destURL) else {
            return nil
        }
        return destURL.path
    }

    /// Copies the rendered `test-image` PNG to `count` distinct temporary files, so multiple
    /// `.imageFile` items can be shared at once (there is only one source asset).
    private func prepareSampleImagePaths(count: Int) -> [String]? {
        guard let image = NSImage(named: "test-image") else {
            logger.error("[prepareSampleImagePaths] test-image asset not found")
            return nil
        }
        var paths: [String] = []
        for index in 0..<count {
            let destURL = FileManager.default.temporaryDirectory
                .appendingPathComponent("share-sample-image-\(index)-\(UUID().uuidString).png")
            guard writePNG(image: image, to: destURL) else {
                return nil
            }
            paths.append(destURL.path)
        }
        return paths
    }

    private func writePNG(image: NSImage, to url: URL) -> Bool {
        guard let tiffData = image.tiffRepresentation,
              let bitmap = NSBitmapImageRep(data: tiffData),
              let pngData = bitmap.representation(using: .png, properties: [:])
        else {
            logger.error("[writePNG] failed to render test-image as PNG")
            return false
        }
        do {
            try pngData.write(to: url)
            return true
        } catch {
            logger.error("[writePNG] failed to write file: \(String(describing: error), privacy: .public)")
            return false
        }
    }

    private func prepareSampleFileURL() -> URL? {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("share-sample.txt")
        do {
            try "Shared from MacLibraryExample.".write(to: url, atomically: true, encoding: .utf8)
            return url
        } catch {
            logger.error("[prepareSampleFileURL] failed: \(String(describing: error), privacy: .public)")
            return nil
        }
    }

    /// Generates `count` distinct temporary text files, so multiple `.file` items can be
    /// shared at once.
    private func prepareSampleFileURLs(count: Int) -> [URL]? {
        var urls: [URL] = []
        for index in 0..<count {
            let url = FileManager.default.temporaryDirectory
                .appendingPathComponent("share-sample-file-\(index).txt")
            do {
                try "Shared from MacLibraryExample (\(index)).".write(to: url, atomically: true, encoding: .utf8)
                urls.append(url)
            } catch {
                logger.error("[prepareSampleFileURLs] failed: \(String(describing: error), privacy: .public)")
                return nil
            }
        }
        return urls
    }

    // MARK: - Result display

    // MARK: - The 2.0.0 API

    /// The text of a 2.0.0 share result (the same words as `runShare`).
    private static func describe(_ result: Result<ShareResult, ShareError>) -> (Bool, String) {
        switch result {
        case .success(let result) where result.completed:
            return (true, "completed=true, service=\(result.serviceName ?? "nil")")
        case .success:
            return (true, "completed=false (cancelled)")
        case .failure(let error):
            return (false, "errorCode=\(error.errorCode)")
        }
    }

    /// `ShareAnchor.view` with the right half of an anchor view as the rectangle (so a picker at
    /// the view's bounds, or at the window, is told apart).
    private func shareAnchored(to holder: SampleAnchorHolder, label: String) {
        logger.debug("[shareAnchored] label: \(label, privacy: .public)")
        let bounds = holder.view?.bounds ?? .zero
        let rect = CGRect(x: bounds.midX, y: bounds.minY, width: bounds.width / 2, height: bounds.height)
        MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                                     anchor: .view({ [holder] in holder.view }, rect: rect)) { result in
            let (isSuccess, text) = Self.describe(result)
            updateResult(isSuccess: isSuccess, result: "[\(label)] \(text)")
        }
    }

    /// Two requests at once, request 1 anchored to the left anchor view and request 2 to the right
    /// one (so the shown picker tells which request it is). Every completion is logged with its
    /// arrival number and its request (`share.requestLog`, kept as it grows), and also shown as a
    /// result.
    private func shareTwiceAtOnce() {
        logger.debug("[shareTwiceAtOnce] called")
        requestLog = []
        for (request, holder) in [(1, leftAnchor), (2, rightAnchor)] {
            MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                                         anchor: .view({ [holder] in holder.view }, rect: nil)) { result in
                let (isSuccess, text) = Self.describe(result)
                requestLog.append("c\(requestLog.count + 1) r\(request) \(text)")
                updateResult(isSuccess: isSuccess, result: "[shareTwiceAtOnce] r\(request) \(text)")
            }
        }
    }

    /// A library alert, then a picker, in one action: the picker is shown only after the alert
    /// closed (the library's queue). Each completion writes its own result.
    private func shareAfterDialog() {
        logger.debug("[shareAfterDialog] called")
        let alert = DialogRequest.alert(title: "The share waits for this dialog", message: nil, style: .informational,
                                        buttons: [DialogButton(title: "OK", isDefault: true)],
                                        suppression: nil, icon: nil, onHelp: nil)
        MacDialogManager.shared.show(alert) { result in
            let text: String
            switch result {
            case .success(.button(let index, _, _)): text = "button \(index)"
            case .success: text = "answer"
            case .failure(let error): text = "errorCode=\(error.errorCode)"
            }
            updateResult(isSuccess: true, result: "[shareAfterDialog] dialog: \(text)")
        }
        MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")])) { result in
            let (isSuccess, text) = Self.describe(result)
            updateResult(isSuccess: isSuccess, result: "[shareAfterDialog] \(text)")
        }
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
    ShareSampleView()
}

/// Holds the `NSView` of a `SampleAnchorMarker`, for `ShareAnchor.view`.
@MainActor
final class SampleAnchorHolder {
    weak var view: NSView?
}

/// A small, visible view that a share picker can be attached to. It is an accessibility element
/// with its own identifier, so a test can read its frame.
struct SampleAnchorMarker: NSViewRepresentable {
    let holder: SampleAnchorHolder
    let identifier: String

    func makeNSView(context: Context) -> NSView {
        let view = NSView()
        view.wantsLayer = true
        view.layer?.backgroundColor = NSColor.systemPurple.withAlphaComponent(0.4).cgColor
        view.setAccessibilityElement(true)
        view.setAccessibilityRole(.group)
        view.setAccessibilityIdentifier(identifier)
        holder.view = view
        return view
    }

    func updateNSView(_ nsView: NSView, context: Context) {
        holder.view = nsView
    }
}
