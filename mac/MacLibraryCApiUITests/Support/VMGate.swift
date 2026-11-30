//
//  VMGate.swift
//  MacLibraryCApiUITestApp, MacLibraryCApiUITests (Support)
//
//  The same file in the app and in the UI tests' trusted Support; a self-test of the runner compares the
//  two byte for byte (--capi-ui review v1 A-1).
//

import Darwin
import Foundation

/// Whether the C ABI's UI test app and UI tests may run here: only in the qualified VM, where the runner says
/// so (`NTK_HOST=vm`, which the runner gives the UI tests and they give the app) and the machine is a virtual
/// machine by fact (`kern.hv_vmm_present` is 1). A missing or other `NTK_HOST`, a fact that is not 1 or that
/// cannot be read: not here. The runner's own qualification of the VM (its identity, OS and Xcode) stays the
/// stronger check; this one stops an ordinary Run or Test of the scheme on this Mac.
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
