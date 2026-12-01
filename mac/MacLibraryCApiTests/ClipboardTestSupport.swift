//
//  ClipboardTestSupport.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import Synchronization
import XCTest
@testable import MacLibraryCApi

/// What the C callbacks of Clipboard.h and Dialog.h report to a test: each call as a line, on which thread, and the
/// releases. `user_data` is this object, unretained: every probe stays alive until the process ends (`ProbeKeeper`),
/// so a callback or a release that comes after its test gave up waiting (a time-out) never reaches freed memory, and a
/// callback after its release is counted instead of crashing the host (TB-4 VM run: a test that timed out freed its
/// probe, and the late completion wrote into it), and fails the test it is found in (`TestProcess`). A release that
/// comes while a callback of the probe is still running its `onCall` (the test's code inside the callback: a removal,
/// a run of the run loop) is counted the same way (part 1, 5.7: the release comes after the last callback returned;
/// TB-3〜TB-5 review A-1).
final class ClipboardProbe: @unchecked Sendable {
    private let lock = NSLock()
    private var lines: [String] = []
    private var releaseThreads: [Bool] = []
    private var handles: [OpaquePointer] = []
    /// How many `onCall`s of this probe are running.
    private var callbackDepth = 0

    var onCall: (@Sendable (String) -> Void)?

    init() {
        ProbeKeeper.keep(self)
    }

    var userData: UnsafeMutableRawPointer { Unmanaged.passUnretained(self).toOpaque() }

    static func from(_ userData: UnsafeMutableRawPointer?) -> ClipboardProbe? {
        userData.map { Unmanaged<ClipboardProbe>.fromOpaque($0).takeUnretainedValue() }
    }

    var calls: [String] { lock.withLock { lines } }
    var releases: [Bool] { lock.withLock { releaseThreads } }

    func record(_ line: String) {
        let onMain = Thread.isMainThread
        let afterRelease = lock.withLock { () -> Bool in
            let late = !releaseThreads.isEmpty
            lines.append((late ? "AFTER-RELEASE " : "") + (onMain ? line : line + " (not main)"))
            return late
        }
        if afterRelease {
            // Part 1, 5.7: no callback after the release. The library's error, counted for `TestProcess.check`.
            ProbeKeeper.callbacksAfterRelease.add(1, ordering: .relaxed)
        }
        guard let onCall else { return }
        lock.withLock { callbackDepth += 1 }
        onCall(line)
        lock.withLock { callbackDepth -= 1 }
    }

    func recordRelease() {
        let onMain = Thread.isMainThread
        let wrong = lock.withLock { () -> Bool in
            let second = !releaseThreads.isEmpty
            let duringCallback = callbackDepth > 0
            lines.append((duringCallback ? "DURING-CALLBACK " : "") + "release")
            releaseThreads.append(onMain)
            return second || duringCallback
        }
        if wrong {
            // A second release, or a release before the callback returned: the library's error (part 1, 5.7).
            ProbeKeeper.callbacksAfterRelease.add(1, ordering: .relaxed)
        }
    }

    /// A handle the callback got, freed with `free` at the end.
    func keep(_ handle: OpaquePointer?) {
        guard let handle else { return }
        lock.withLock { handles.append(handle) }
    }

    func free(_ release: (OpaquePointer) -> Void) {
        let all = lock.withLock { () -> [OpaquePointer] in
            defer { handles.removeAll() }
            return handles
        }
        all.forEach(release)
    }
}

/// Keeps every probe of the process, and counts the callbacks and second releases that came after a release, and the
/// releases that came during a callback.
enum ProbeKeeper {
    private static let probes = Mutex<[ClipboardProbe]>([])
    private static let recorders = Mutex<[Recorder]>([])
    static let callbacksAfterRelease = Atomic<Int>(0)

    static func keep(_ probe: ClipboardProbe) {
        probes.withLock { $0.append(probe) }
    }

    /// The Registry tests' `Recorder`.
    static func keep(_ recorder: Recorder) {
        recorders.withLock { $0.append(recorder) }
    }

}

/// The check of every test of this target (`VMGatedTestCase` calls it before and after each test): a callback or a
/// second release that came after a release since the last check is a failure of the test it is found in (part 1,
/// 5.7; --capi-ui review v2 B-3). What comes after the last test is found when the test bundle finishes: the process
/// then ends with a failure (`LateCallbackObserver`), so that it is never only a number.
enum TestProcess {
    private static let checked = Atomic<Int>(0)
    private static let observing = Atomic<Bool>(false)

    static func check() -> (any Error)? {
        startObserving()
        let now = ProbeKeeper.callbacksAfterRelease.load(ordering: .relaxed)
        let before = checked.exchange(now, ordering: .relaxed)
        guard now != before else { return nil }
        return LateCallbackError(count: now - before)
    }

    /// The count now, as checked: the negative tests take the violations they made themselves.
    static func acknowledge() {
        checked.store(ProbeKeeper.callbacksAfterRelease.load(ordering: .relaxed), ordering: .relaxed)
    }

    /// Whether something came since the last check, without taking it.
    static var hasUnchecked: Bool {
        ProbeKeeper.callbacksAfterRelease.load(ordering: .relaxed) != checked.load(ordering: .relaxed)
    }

    private static func startObserving() {
        guard Thread.isMainThread, !observing.exchange(true, ordering: .relaxed) else { return }
        MainActor.assumeIsolated {
            XCTestObservationCenter.shared.addTestObserver(LateCallbackObserver())
        }
    }
}

struct LateCallbackError: Error, CustomStringConvertible {
    let count: Int
    var description: String { "\(count) callback(s) or release(s) came after a release, or release(s) during a callback (part 1, 5.7)" }
}

/// After the last test: what came since the last check ends the process with a failure (the runner reads the exit
/// code of xcodebuild and the summary).
final class LateCallbackObserver: NSObject, XCTestObservation {
    func testBundleDidFinish(_ testBundle: Bundle) {
        guard TestProcess.hasUnchecked else { return }
        FileHandle.standardError.write(Data("NTK-LATE-CALLBACK a callback or a release came after a release, or a release during a callback, after the last check (part 1, 5.7)\n".utf8))
        exit(70)
    }
}

// The C callbacks, one per callback type of Clipboard.h. A closure with no capture is a C function.

let probeRelease: ntk_release_fn = { userData in ClipboardProbe.from(userData)?.recordRelease() }
let probeChangeCount: ntk_clipboard_change_count_fn = { userData, error, systemCode, count in
    ClipboardProbe.from(userData)?.record("changeCount error=\(error) system=\(systemCode) count=\(count)")
}
let probeDone: ntk_clipboard_done_fn = { userData, error, systemCode in
    ClipboardProbe.from(userData)?.record("done error=\(error) system=\(systemCode)")
}
let probeRead: ntk_clipboard_read_fn = { userData, error, systemCode, result in
    ClipboardProbe.from(userData)?.keep(result)
    ClipboardProbe.from(userData)?.record("read error=\(error) system=\(systemCode) result=\(result == nil ? "nil" : "handle")")
}
let probeBytes: ntk_clipboard_bytes_fn = { userData, error, systemCode, data in
    let text = data.map { String(decoding: UnsafeBufferPointer(start: ntk_bytes_data($0), count: ntk_bytes_size($0)), as: UTF8.self) }
    ntk_bytes_free(data)
    ClipboardProbe.from(userData)?.record("bytes error=\(error) system=\(systemCode) data=\(text ?? "nil")")
}
let probeSnapshot: ntk_clipboard_snapshot_fn = { userData, error, systemCode, snapshot in
    ClipboardProbe.from(userData)?.keep(snapshot)
    ClipboardProbe.from(userData)?.record("snapshot error=\(error) system=\(systemCode) snapshot=\(snapshot == nil ? "nil" : "handle")")
}
let probeScope: ntk_clipboard_scope_fn = { userData, error, systemCode, kind, name in
    let text = name.map { String(cString: ntk_string_data($0)) }
    ntk_string_free(name)
    ClipboardProbe.from(userData)?.record("scope error=\(error) system=\(systemCode) kind=\(kind) name=\(text ?? "nil")")
}
let probePatterns: ntk_clipboard_patterns_fn = { userData, id, error, systemCode, patterns in
    ClipboardProbe.from(userData)?.record("patterns id=\(id) error=\(error) system=\(systemCode) bits=\(patterns)")
}
let probeValues: ntk_clipboard_values_fn = { userData, id, error, systemCode, json in
    let text = json.map { String(cString: ntk_string_data($0)) }
    ntk_string_free(json)
    ClipboardProbe.from(userData)?.record("values id=\(id) error=\(error) system=\(systemCode) json=\(text ?? "nil")")
}
let probeMetadata: ntk_clipboard_metadata_fn = { userData, id, error, systemCode, types, type in
    let text = type.map { String(cString: ntk_string_data($0)) }
    ntk_string_free(type)
    ClipboardProbe.from(userData)?.record("metadata id=\(id) error=\(error) system=\(systemCode) types=\(types) type=\(text ?? "nil")")
}
let probeAccess: ntk_clipboard_access_behavior_fn = { userData, error, systemCode, behavior in
    ClipboardProbe.from(userData)?.record("access error=\(error) system=\(systemCode) behavior=\(behavior)")
}
let probeBool: ntk_clipboard_bool_fn = { userData, error, systemCode, changed in
    ClipboardProbe.from(userData)?.record("bool error=\(error) system=\(systemCode) changed=\(changed)")
}
let probeChange: ntk_clipboard_change_fn = { userData, change in
    let count = ntk_clipboard_change_count(change)
    let kind = ntk_clipboard_change_scope_kind(change)
    ntk_clipboard_change_free(change)
    ClipboardProbe.from(userData)?.record("change kind=\(kind) count=\(count)")
}

/// Runs the main run loop until `condition` holds, 10 seconds at most.
@MainActor
func runMainUntil(_ condition: () -> Bool, file: StaticString = #filePath, line: UInt = #line) {
    let deadline = Date(timeIntervalSinceNow: 10)
    while !condition(), Date() < deadline {
        RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.002))
    }
    XCTAssertTrue(condition(), "the main thread did not get there", file: file, line: line)
}

/// `runMainUntil` for an `async` setUp or tearDown, whose job is itself a block of the main queue: a nested run of the
/// run loop does not drain the main queue there (the VM runs of `--capi`: the receiver's start block never ran inside
/// `ClipboardPasteboardTests`' tearDown). Suspending gives the main actor up, so the main queue runs between the looks.
@MainActor
func awaitMain(_ condition: () -> Bool, file: StaticString = #filePath, line: UInt = #line) async {
    let deadline = Date(timeIntervalSinceNow: 10)
    while !condition(), Date() < deadline {
        try? await Task.sleep(nanoseconds: 2_000_000)
    }
    XCTAssertTrue(condition(), "the main thread did not get there", file: file, line: line)
}

/// `settleMain` for an `async` setUp or tearDown (see `awaitMain`).
@MainActor
func settleMainAsync() async {
    for _ in 0..<5 { try? await Task.sleep(nanoseconds: 2_000_000) }
}

/// Lets what is queued on the main thread now run, and a little more. Not in an `async` function: there the main queue
/// does not run (`settleMainAsync`).
@MainActor
func settleMain() {
    for _ in 0..<5 { RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.002)) }
}

let clipboardNone = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_NONE)
let clipboardInvalid = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER)
let clipboardCanceled = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_CANCELED)

/// C inputs that live until `free`: strings, arrays and structs a test builds.
final class CInputs {
    private var allocations: [UnsafeMutableRawPointer] = []

    func text(_ value: String) -> UnsafePointer<CChar> {
        let copy = strdup(value)!
        allocations.append(UnsafeMutableRawPointer(copy))
        return UnsafePointer(copy)
    }

    func bytes(_ value: [UInt8]) -> UnsafePointer<UInt8> {
        let pointer = UnsafeMutablePointer<UInt8>.allocate(capacity: max(value.count, 1))
        pointer.initialize(from: value, count: value.count)
        allocations.append(UnsafeMutableRawPointer(pointer))
        return UnsafePointer(pointer)
    }

    func array<T>(_ values: [T]) -> UnsafePointer<T> {
        let pointer = UnsafeMutablePointer<T>.allocate(capacity: max(values.count, 1))
        pointer.initialize(from: values, count: values.count)
        allocations.append(UnsafeMutableRawPointer(pointer))
        return UnsafePointer(pointer)
    }

    func one<T>(_ value: T) -> UnsafePointer<T> {
        array([value])
    }

    /// One item with the given types and texts.
    func content(_ items: [[(type: String, text: String)]]) -> UnsafePointer<ntk_clipboard_write_content> {
        let made = items.map { item -> ntk_clipboard_item in
            let representations = item.map { entry -> ntk_clipboard_representation in
                var representation = ntk_clipboard_representation()
                representation.struct_size = UInt32(MemoryLayout<ntk_clipboard_representation>.size)
                representation.type = text(entry.type)
                let data = Array(entry.text.utf8)
                representation.data = bytes(data)
                representation.size = data.count
                return representation
            }
            var value = ntk_clipboard_item()
            value.struct_size = UInt32(MemoryLayout<ntk_clipboard_item>.size)
            value.representations = array(representations)
            value.representation_count = representations.count
            return value
        }
        var content = ntk_clipboard_write_content()
        content.struct_size = UInt32(MemoryLayout<ntk_clipboard_write_content>.size)
        content.items = array(made)
        content.item_count = made.count
        return one(content)
    }

    func scope(_ kind: Int, _ name: String?) -> UnsafePointer<ntk_clipboard_scope> {
        var scope = ntk_clipboard_scope()
        scope.struct_size = UInt32(MemoryLayout<ntk_clipboard_scope>.size)
        scope.kind = ntk_clipboard_scope_kind(kind)
        scope.name = name.map(text)
        return one(scope)
    }

    func free() {
        allocations.forEach { Foundation.free($0) }
        allocations.removeAll()
    }

    deinit {
        free()
    }
}

/// Stands for the manager in the tests that need no pasteboard (part 2, 12.1): each call is recorded, a detection
/// waits until the test finishes or cancels it, and the change hub is a list of handlers the test sends events to.
@MainActor
final class FakeClipboard {
    private(set) var calls: [String] = []
    private(set) var cancels = 0
    var addError: (any Error)?
    /// What a successful `detectValues` finds.
    var detectedValues = ClipboardDetectedValues(patterns: [])
    private var detections: [ObjectIdentifier: (RequestBox, (Bool, Int) -> Void)] = [:]
    private var handlers: [Int: @MainActor @Sendable (ClipboardChangeEvent) -> Void] = [:]
    private var nextHandler = 0

    var handlerCount: Int { handlers.count }

    func operations() -> ClipboardReceiver.Operations {
        var operations = ClipboardReceiver.Operations.manager
        operations.detectPatterns = { [self] patterns, _, box, done in
            calls.append("detectPatterns \(patterns.count)")
            detections[ObjectIdentifier(box)] = (box, { succeeded, code in
                done(succeeded, succeeded ? [.number] : nil, code, nil)
            })
        }
        operations.detectValues = { [self] patterns, _, box, done in
            calls.append("detectValues \(patterns.count)")
            detections[ObjectIdentifier(box)] = (box, { [self] succeeded, code in
                done(succeeded, succeeded ? detectedValues : nil, code, nil)
            })
        }
        operations.detectMetadata = { [self] _, box, done in
            calls.append("detectMetadata")
            detections[ObjectIdentifier(box)] = (box, { succeeded, code in
                done(succeeded, succeeded ? ClipboardDetectedMetadata(metadataTypes: [.contentType], contentTypeIdentifier: "public.utf8-plain-text") : nil, code, nil)
            })
        }
        operations.addChangeHandler = { [self] _, _, handler in
            calls.append("add")
            if let addError { throw addError }
            let id = nextHandler
            nextHandler += 1
            handlers[id] = handler
            return { [self] in
                calls.append("remove")
                handlers[id] = nil
            }
        }
        let cancelled = Cancelled()
        operations.cancelLoad = { _ in cancelled.count.add(1, ordering: .relaxed) }
        cancelCounter = cancelled
        return operations
    }

    private var cancelCounter: Cancelled?

    var cancelLoads: Int { cancelCounter?.count.load(ordering: .relaxed) ?? 0 }

    /// The library ends every detection it holds: with success, or with its own `cancelled` (1524).
    func finishDetections(succeeded: Bool = true, code: Int = 0) {
        let pending = detections.values
        detections.removeAll()
        for (_, finish) in pending { finish(succeeded, code) }
    }

    var pendingDetections: Int { detections.count }

    func send(changeCount: Int, scope: PasteboardScope = .named("test")) {
        for handler in handlers.values {
            handler(ClipboardChangeEvent(scope: scope, changeCount: changeCount))
        }
    }

    /// `send` from a block of the main run loop, not of the main queue: as the library's hub delivers its catch-up when
    /// the app becomes active (`ClipboardChangeMonitor.resumePolling`). A callback that runs the run loop there also runs
    /// the main queue, so a removal queued on it can run inside the callback (TB-3〜TB-5 review A-1).
    func sendFromRunLoopBlock(changeCount: Int) {
        CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.defaultMode.rawValue) { [self] in
            MainActor.assumeIsolated { send(changeCount: changeCount) }
        }
        CFRunLoopWakeUp(CFRunLoopGetMain())
    }
}

/// How many cancels reached the stand-in, from any thread.
final class Cancelled: Sendable {
    let count = Atomic<Int>(0)
}
