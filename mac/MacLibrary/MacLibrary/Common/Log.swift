//
//  Log.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2025/04/20.
//
import Foundation
import os.log

/// A lightweight logging utility that wraps Apple’s Unified Logging system (os.log / Logger).
///
/// This class provides static convenience methods for emitting structured log messages
/// at different severity levels (debug / info / warning / error). All messages are tagged
/// with a caller‑supplied component *tag* to help filter output in Console.app or when
/// using the `log` command line tool.
///
/// Example:
/// ```swift
/// Log.d("Networking", "Request started")
/// Log.e("DB", "Failed to open database: \(error.localizedDescription)")
/// ```
///
/// - Note: Messages are logged with public privacy (no redaction). Do **not** pass
///   sensitive user data directly. Consider adding masking before logging secrets.
/// - Note: The subsystem is `com.jonghyunkim.nativetoolkit.MacLibrary` (the framework's bundle id)
///   and the category `NativeToolkit`. Before 2.0.0 the subsystem was `com.unity.native.toolkit`.
///   Filter with, for example, `log stream --predicate 'subsystem == "com.jonghyunkim.nativetoolkit.MacLibrary"'`.
///
/// - Important: Internal since 2.0.0 (stage 1b C1, Swift design SW-21). The library moves to
///   `os.Logger` with a `privacy:` on every interpolation (SW-24) feature by feature; new code does
///   not use this type.
enum Log {
    private static let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NativeToolkit")

    /// Internal formatter & dispatcher to the unified logging backend.
    /// - Parameters:
    ///   - level: Upper‑case level string (e.g. DEBUG / INFO / WARNING / ERROR).
    ///   - tag: Component or feature identifier.
    ///   - message: Human readable message body (already interpolated).
    private static func out(_ level: String, _ tag: String, _ message: String) {
        let logMessage = "[\(level)] \(tag): \(message)"
        
        // Unified logging (view in Console.app or via `log stream`)
        switch level {
        case "DEBUG": logger.debug("\(logMessage, privacy: .public)")
        case "INFO":  logger.info("\(logMessage, privacy: .public)")
        case "WARNING": logger.warning("\(logMessage, privacy: .public)")
        case "ERROR": logger.error("\(logMessage, privacy: .public)")
        default: logger.log("\(logMessage, privacy: .public)")
        }
    }

    /// Logs a debug level message (development / verbose diagnostics).
    static func d(_ tag: String, _ message: String) { out("DEBUG", tag, message) }
    /// Logs an informational message (normal operational events).
    static func i(_ tag: String, _ message: String) { out("INFO", tag, message) }
    /// Logs a warning indicating a recoverable / non‑fatal issue.
    static func w(_ tag: String, _ message: String) { out("WARNING", tag, message) }
    /// Logs an error indicating a failure that likely impacted functionality.
    static func e(_ tag: String, _ message: String) { out("ERROR", tag, message) }
}
