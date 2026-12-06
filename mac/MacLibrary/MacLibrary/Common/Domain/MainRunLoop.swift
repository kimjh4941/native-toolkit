//
//  MainRunLoop.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "MainRunLoop")

/// Work handed to the main thread through a block of the main run loop in the common modes
/// (`CFRunLoopPerformBlock` and `CFRunLoopWakeUp`; D-8 A').
///
/// Unlike the main queue, such a block also runs while the host runs a modal session from inside
/// a block of the main queue (the main queue is serial, so it does not run again until that block
/// returns; stage 1b VM, D21). The common modes include the modal panel mode of `runModal()`.
enum MainRunLoop {
    /// Queues `body` on the main run loop and wakes it. Any thread; never runs `body` inside the
    /// call. Blocks queued this way run in the order they were queued.
    static func perform(_ body: @escaping @MainActor @Sendable () -> Void) {
        logger.debug("[perform] body: provided")
        let mainRunLoop = CFRunLoopGetMain()
        CFRunLoopPerformBlock(mainRunLoop, CFRunLoopMode.commonModes.rawValue) {
            // The main run loop runs its blocks on the main thread.
            MainActor.assumeIsolated { body() }
        }
        CFRunLoopWakeUp(mainRunLoop)
    }
}
