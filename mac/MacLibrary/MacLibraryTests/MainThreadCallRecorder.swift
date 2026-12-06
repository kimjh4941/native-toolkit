//
//  MainThreadCallRecorder.swift
//  MacLibraryTests
//
import Foundation
import Synchronization

/// Records each call of a completion and whether it ran on the main thread, so a test can check
/// that a completion started from a background thread arrives on the main thread exactly once.
final class MainThreadCallRecorder: Sendable {
    private let calls = Mutex<[Bool]>([])

    /// Records one call. Call it from inside the completion under test.
    func record() {
        let isMain = Thread.isMainThread
        calls.withLock { $0.append(isMain) }
    }

    /// One element per call: `true` when that call ran on the main thread.
    var mainThreadFlags: [Bool] {
        calls.withLock { $0 }
    }

    /// Starts `operation` on a background queue, waits for the first call (up to 5 seconds), then
    /// waits 200 ms more so that a second call would also be seen.
    static func run(_ operation: @escaping @Sendable (MainThreadCallRecorder) -> Void) async throws -> [Bool] {
        let recorder = MainThreadCallRecorder()
        DispatchQueue.global(qos: .userInitiated).async {
            operation(recorder)
        }
        for _ in 0..<500 where recorder.mainThreadFlags.isEmpty {
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        try await Task.sleep(nanoseconds: 200_000_000)
        return recorder.mainThreadFlags
    }
}
