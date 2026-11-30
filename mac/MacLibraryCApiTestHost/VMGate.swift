//
//  VMGate.swift
//  MacLibraryCApiUITestApp, MacLibraryCApiUITests (Support), MacLibraryCApiTestHost, MacLibraryCApiTests,
//  MacLibraryCApiHostlessTests
//
//  The same file in each of them; a self-test of the runner compares the copies byte for byte (--capi-ui
//  review v1 A-1; the C ABI's unit tests and their host since).
//

import Darwin
import Foundation

/// Whether the C ABI's test apps and tests may run here: only in the qualified VM, where the runner says so
/// (`NTK_HOST=vm`: the runner gives it the UI tests, which give it the app, and the unit tests, whose host app and
/// hostless process read it) and the machine is a virtual machine by fact (`kern.hv_vmm_present` is 1). A missing or other `NTK_HOST`, a fact that is not 1 or that
/// cannot be read: not here. The runner's own qualification of the VM (its identity, OS and Xcode) stays the
/// stronger check; this one stops an ordinary Run or Test of the schemes on this Mac.
enum VMGate {
    static func allows(environment: [String: String], hypervisorPresent: Int32?) -> Bool {
        environment["NTK_HOST"] == "vm" && hypervisorPresent == 1
    }

    /// `sysctl kern.hv_vmm_present`; nil when it cannot be read.
    static func readHypervisorPresent() -> Int32? {
        var value: Int32 = 0
        var size = MemoryLayout<Int32>.size
        guard sysctlbyname("kern.hv_vmm_present", &value, &size, nil, 0) == 0 else { return nil }
        return value
    }

    /// This process's environment and fact.
    static func allowsThisProcess() -> Bool {
        allows(environment: ProcessInfo.processInfo.environment, hypervisorPresent: readHypervisorPresent())
    }
}
