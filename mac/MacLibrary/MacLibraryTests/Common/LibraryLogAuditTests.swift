//
//  LibraryLogAuditTests.swift
//  MacLibraryTests
//

import Testing
import Foundation
@testable import MacLibrary

/// Audits the library's sources for log lines that could carry a secret value (SW-24, mac.md
/// "ログ"; stage 1b C4 widened the Clipboard audit of stage 0f to every feature written with
/// `os.Logger`).
///
/// Every interpolation inside a log call must carry `privacy:`. A `.public` one must be a count,
/// a flag, a case name (`logName`), a `ClipboardLog` description or a name on the short list
/// below; a `.private` one must not be one of the values that are never logged (titles, messages,
/// contents, paths, replies). Notification joined at stage 1b C6.
@Suite("Library log redaction")
struct LibraryLogAuditTests {

    /// The roots audited, by their path under `mac/MacLibrary/MacLibrary`.
    private static let roots = ["Clipboard", "Common", "Dialog", "Notification", "Share"]

    /// Files not audited (none since stage 1b C6, when the last feature left the internal `Log`
    /// helper and it was removed).
    private static let skippedFiles: Set<String> = []

    /// Names that describe shape rather than content, matched by equality on the last component.
    ///
    /// The list is a judgement, deliberately short: a number, a flag, an opaque identity or a
    /// setting says nothing about what the user or the pasteboard holds. Uniform type identifiers
    /// are public vocabulary (`utType`), and a sharing service's name is the system's.
    private static let harmlessNames: Set<String> = [
        "count", "changeCount", "maxTotalBytes", "warnBytesPerRepresentation",
        "maxBytesPerRepresentation", "localOnly", "interval", "intervalSeconds", "generation",
        "current", "index", "id", "identifier", "other", "utType", "value",
        "bytes", "timeout", "errorCode",
        "response", "style", "showsHelp", "suppressionChecked", "canChooseFiles", "canChooseDirectories",
        "allowsMultipleSelection", "requiringForeground", "wasPresented", "serviceName",
        // Notification (stage 1b C6): flags, counts, the delegate's state and type names.
        "present", "isMainThread", "isLaunchResponse", "mayBeLaunchResponse", "seen", "classifying", "settled",
        "launchFinished", "finished", "previousName", "operation", "method", "capacity", "inFront", "excess",
        "dropped", "keyPath", "status", "installResult",
    ]

    /// Whole expressions that are harmless although their last name alone is not.
    private static let harmlessExpressions: Set<String> = ["service.title", "detail.domain", "detail.code"]

    /// Suffixes that reduce any value to its shape.
    private static let harmlessSuffixes = [" != nil", " == nil", ".isEmpty", ".rawValue", ".count", ".logName", ".isClosed",
                                           ".logSummary"]

    /// Calls that return a type name, a case name or a flag (never a user's value).
    private static let harmlessCalls = ["triggerName(", "typeName(", "type(of:", "NSStringFromSelector(", "isPresent(in:"]

    /// Values that are never logged, not even `.private` (mac.md "秘密の値を伏せる").
    private static let secretNames: Set<String> = [
        "title", "message", "text", "body", "subtitle", "userText", "userInfo", "content", "path", "paths",
        "filePath", "url", "urls", "password", "reply", "nameFieldStringValue", "directoryURL", "items",
    ]

    private static let sources: [(name: String, root: String, lines: [String])] = {
        var url = URL(filePath: #filePath)
        while url.pathComponents.count > 1, url.lastPathComponent != "mac" {
            url.deleteLastPathComponent()
        }
        var result: [(String, String, [String])] = []
        for root in roots {
            let directory = url.appending(path: "MacLibrary/MacLibrary/\(root)")
            guard let enumerator = FileManager.default.enumerator(at: directory, includingPropertiesForKeys: nil) else {
                continue
            }
            for case let file as URL in enumerator where file.pathExtension == "swift" {
                guard !skippedFiles.contains(file.lastPathComponent),
                      let text = try? String(contentsOf: file, encoding: .utf8) else { continue }
                result.append((file.lastPathComponent, root, text.components(separatedBy: "\n")))
            }
        }
        return result
    }()

    /// A log call: `Log.d(`, `logger.debug(`, `queueLogger.error(` and the like.
    private static var callStart: Regex<Substring> { /(?:^|[^A-Za-z_])(?:Log\.[deiw]|[A-Za-z]*[lL]ogger\.(?:debug|info|error|warning|notice|log|fault))\(/ }

    /// The expressions inside `\(...)`, matching parentheses so a nested call stays whole.
    private static func interpolatedExpressions(in line: String) -> [String] {
        var found: [String] = []
        var index = line.startIndex
        while let start = line.range(of: "\\(", range: index..<line.endIndex) {
            var depth = 1
            var cursor = start.upperBound
            while cursor < line.endIndex, depth > 0 {
                if line[cursor] == "(" { depth += 1 }
                if line[cursor] == ")" { depth -= 1; if depth == 0 { break } }
                cursor = line.index(after: cursor)
            }
            guard depth == 0, cursor < line.endIndex else {
                index = start.upperBound
                continue
            }
            found.append(String(line[start.upperBound..<cursor]))
            index = line.index(after: cursor)
        }
        return found
    }

    /// Open parentheses minus closed ones, ignoring those inside string literals.
    private static func parenBalance(in line: Substring) -> Int {
        var depth = 0
        var inString = false
        var previous: Character = " "
        for character in line {
            if character == "\"" && previous != "\\" { inString.toggle() }
            if !inString {
                if character == "(" { depth += 1 }
                if character == ")" { depth -= 1 }
            }
            previous = character
        }
        return depth
    }

    /// Every `\(...)` inside a log call, followed across its continuation lines. Comment lines
    /// are not calls.
    private static func interpolations() -> [(root: String, file: String, line: Int, expression: String)] {
        var found: [(String, String, Int, String)] = []
        for (name, root, lines) in sources {
            var inCall = false
            var depth = 0
            for (offset, line) in lines.enumerated() {
                if !inCall {
                    if line.trimmingCharacters(in: .whitespaces).hasPrefix("//") { continue }
                    guard let match = line.firstMatch(of: callStart) else { continue }
                    inCall = true
                    depth = parenBalance(in: line[line.index(before: match.range.upperBound)...])
                } else {
                    depth += parenBalance(in: line[...])
                }
                for expression in interpolatedExpressions(in: line) {
                    found.append((root, name, offset + 1, expression))
                }
                if depth <= 0 { inCall = false }
            }
        }
        return found
    }

    static func isHarmless(_ raw: String) -> Bool {
        var expression = raw.trimmingCharacters(in: .whitespaces)
        if expression.hasPrefix("self.") { expression.removeFirst(5) }
        if expression.contains("ClipboardLog.") { return true }
        if let match = expression.wholeMatch(of: /String\(describing: (.*)\)/) { return isHarmless(String(match.1)) }
        // A choice between two literals logs one of the literals, whatever the condition reads.
        if expression.wholeMatch(of: /.* \? "[^"]*" : "[^"]*"/) != nil { return true }
        if harmlessCalls.contains(where: { expression.contains($0) }) { return true }
        if let left = expression.components(separatedBy: "??").first, left.count < expression.count {
            return isHarmless(left)
        }
        if harmlessExpressions.contains(expression) { return true }
        if harmlessSuffixes.contains(where: { expression.hasSuffix($0) }) { return true }
        return harmlessNames.contains(expression.split(separator: ".").last.map(String.init) ?? expression)
    }

    static func lastName(_ raw: String) -> String {
        var expression = raw.trimmingCharacters(in: .whitespaces)
        if let match = expression.wholeMatch(of: /String\(describing: (.*)\)/) { expression = String(match.1) }
        let core = expression.components(separatedBy: "??").first?.trimmingCharacters(in: .whitespaces) ?? expression
        return core.split(separator: ".").last.map(String.init) ?? core
    }

    /// Why an interpolation is not allowed, or `nil`.
    static func problem(_ interpolation: String) -> String? {
        guard let match = interpolation.wholeMatch(of: /(.*), privacy: \.(public|private)/) else {
            return "no privacy"
        }
        let expression = String(match.1)
        if match.2 == "private" {
            return secretNames.contains(lastName(expression)) ? "a value that is never logged" : nil
        }
        return isHarmless(expression) ? nil : "public but not a count, a flag or a case name"
    }

    @Test("every logged value carries privacy and is a shape, or private and not a secret")
    func noValueReachesTheLogVerbatim() {
        let offenders = Self.interpolations().compactMap { entry -> String? in
            Self.problem(entry.expression).map { "\(entry.root)/\(entry.file):\(entry.line) \(entry.expression) (\($0))" }
        }
        #expect(offenders.isEmpty, "\(offenders)")
    }

    @Test("the audit actually inspects the sources")
    func auditHasSubjects() {
        // A pass that examined nothing would be worthless: each root must contribute.
        let roots = Set(Self.sources.map(\.root))
        #expect(roots == Set(Self.roots), "audited roots: \(roots.sorted())")
        let found = Self.interpolations()
        for root in Self.roots {
            #expect(found.contains { $0.root == root }, "\(root) contributed no logged value")
        }
        // Measured 100 files and 499 logged values at stage 1b C6; the floors sit just under that,
        // so a file or a batch of calls going missing is noticed.
        #expect(Self.sources.count >= 95, "found \(Self.sources.count) source files")
        #expect(found.count >= 480, "found \(found.count) logged values")
    }

    /// The rules themselves, on values written for the test.
    @Test("the rules reject what they should")
    func theRulesRejectSecrets() {
        #expect(Self.problem("title") == "no privacy")
        #expect(Self.problem("title, privacy: .public") != nil)
        #expect(Self.problem("content.title, privacy: .private") != nil)
        #expect(Self.problem("userText, privacy: .private") != nil)
        #expect(Self.problem("String(describing: path), privacy: .private") != nil)
        #expect(Self.problem("text.count, privacy: .public") == nil)
        #expect(Self.problem("error.logName, privacy: .public") == nil)
        #expect(Self.problem("onHelp != nil ? \"provided\" : \"nil\", privacy: .public") == nil)
        #expect(Self.problem("ClipboardLog.scope(scope), privacy: .public") == nil)
    }

    @Test("a creation request never logs its name")
    func requestIsHashed() {
        #expect(ClipboardLog.request(.named("nt-sample")) != "request(named:nt-sample)")
        #expect(!ClipboardLog.request(.named("nt-sample")).contains("nt-sample"))
        #expect(ClipboardLog.request(.unique) == "request(unique)")
        // The same name hashes the same way through either helper, so logs still correlate.
        let viaRequest = ClipboardLog.request(.named("nt-sample"))
        let viaScope = ClipboardLog.scope(.named("nt-sample"))
        let hash = viaRequest.replacingOccurrences(of: "request(named:", with: "")
            .replacingOccurrences(of: ")", with: "")
        #expect(viaScope.contains(hash))
    }
}
