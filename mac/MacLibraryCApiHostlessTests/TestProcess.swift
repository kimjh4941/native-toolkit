//
//  TestProcess.swift
//  MacLibraryCApiHostlessTests
//

/// The check `VMGatedTestCase` runs before and after each test. The hostless tests have no callback to watch (the unit
/// tests' `TestProcess` counts the callbacks after a release), so there is nothing to find.
enum TestProcess {
    static func check() -> (any Error)? {
        nil
    }
}
