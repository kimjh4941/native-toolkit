//
//  VMGatedTestCase.swift
//  MacLibraryCApiTests, MacLibraryCApiHostlessTests
//

import XCTest

/// The base of every test class of the C ABI's unit tests: before anything of the test (its async and sync `setUp`
/// included), the process must be in the qualified VM (`VMGate`: the runner's `NTK_HOST=vm` and the fact of the
/// hypervisor), or the test fails. The unit tests run in the VM only (`test_mac.sh --capi`); the host app checks the
/// same before it starts (`TestHostAppDelegate`), and this covers the hostless process and anything that would start
/// the tests otherwise.
class VMGatedTestCase: XCTestCase {
    override func setUp(completion: @escaping @Sendable (Error?) -> Void) {
        guard VMGate.allowsThisProcess() else {
            completion(VMGateError())
            return
        }
        super.setUp(completion: completion)
    }
}

/// Why a test did not start outside the qualified VM.
struct VMGateError: Error, CustomStringConvertible {
    var description: String { "the C ABI's unit tests run only in the qualified VM (NTK_HOST=vm and kern.hv_vmm_present 1)" }
}
