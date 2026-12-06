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

/// Whether the C ABI's test apps and tests may run here: only in the qualified VM. The machine must be a virtual
/// machine by fact (`kern.hv_vmm_present` is 1), and the runner must say so, in one of two ways:
/// - `NTK_HOST=vm` in the environment (the runner gives it the UI tests, which give it the app, and the unit tests,
///   whose host app and hostless process read it);
/// - the run's marker file (`markerPath`), which the runner writes in the VM when a UI run is prepared and removes
///   when it finishes or the next run cleans: an app that Notification Center launches through LaunchServices (a cold
///   start from a notification) has no environment of the runner (TB-6). The file must be a regular file of this user
///   (not a link), and its one line `ntk-vm-gate <run id>`.
/// A fact that is not 1 or that cannot be read is never here, whatever the rest says: this Mac's is 0. The runner's
/// own qualification of the VM (its identity, OS and Xcode) stays the stronger check; this one stops an ordinary Run
/// or Test of the schemes on this Mac.
enum VMGate {
    /// Where the runner writes the marker in the VM (`test_mac.sh`, `vm_prepare`).
    static let markerPath = "/private/tmp/ntk-vm-gate"
    /// The longest marker read; a larger file is not the runner's.
    static let markerLimit = 128

    static func allows(environment: [String: String], hypervisorPresent: Int32?) -> Bool {
        allows(environment: environment, hypervisorPresent: hypervisorPresent, marker: nil)
    }

    /// `marker`: the text of the marker file, nil when there is none (or it is not a regular file of this user).
    static func allows(environment: [String: String], hypervisorPresent: Int32?, marker: String?) -> Bool {
        guard hypervisorPresent == 1 else { return false }
        return environment["NTK_HOST"] == "vm" || isMarker(marker)
    }

    /// `ntk-vm-gate <run id>` and at most one final LF; the run id is the runner's form (`yyyymmddThhmmssZ-xxxxxx`,
    /// lowercase hex). After the one LF is taken off, the whole text must match (`\A...\z`: a second LF is refused, not
    /// taken as the end of a line; TB-7 review v1 B-1). CR is never accepted: a CRLF or a CR end is refused.
    static func isMarker(_ text: String?) -> Bool {
        guard var text else { return false }
        if text.hasSuffix("\n"), !text.hasSuffix("\r\n") { text.removeLast() }
        return text.range(of: #"\Antk-vm-gate [0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}\z"#, options: .regularExpression) != nil
    }

    /// `sysctl kern.hv_vmm_present`; nil when it cannot be read.
    static func readHypervisorPresent() -> Int32? {
        var value: Int32 = 0
        var size = MemoryLayout<Int32>.size
        guard sysctlbyname("kern.hv_vmm_present", &value, &size, nil, 0) == 0 else { return nil }
        return value
    }

    /// The marker's text, or nil: no file, a link, not a regular file, another user's, more than `markerLimit` bytes,
    /// or not UTF-8. One descriptor is opened without following a link and without waiting (`O_NOFOLLOW | O_NONBLOCK`),
    /// checked with `fstat` (the same file that is read), and at most `markerLimit + 1` bytes are read; the descriptor
    /// is closed on every path (TB-7 review v1 B-2).
    static func readMarker(at path: String = markerPath) -> String? {
        let descriptor = open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
        guard descriptor >= 0 else { return nil }
        defer { close(descriptor) }
        var status = stat()
        guard fstat(descriptor, &status) == 0, (status.st_mode & S_IFMT) == S_IFREG, status.st_uid == getuid(),
              status.st_size <= off_t(markerLimit) else { return nil }
        var buffer = [UInt8](repeating: 0, count: markerLimit + 1)
        var total = 0
        while total < buffer.count {
            let count = buffer.withUnsafeMutableBytes { read(descriptor, $0.baseAddress! + total, $0.count - total) }
            if count < 0, errno == EINTR { continue }
            guard count >= 0 else { return nil }
            if count == 0 { break }
            total += count
        }
        guard total <= markerLimit else { return nil }
        return String(bytes: buffer[..<total], encoding: .utf8)
    }

    /// This process's environment, fact and marker. The fact is refused before anything is read: a machine that is not
    /// a VM never opens the marker (B-2).
    static func allowsThisProcess() -> Bool {
        let fact = readHypervisorPresent()
        guard fact == 1 else { return false }
        let environment = ProcessInfo.processInfo.environment
        if environment["NTK_HOST"] == "vm" { return true }
        return allows(environment: environment, hypervisorPresent: fact, marker: readMarker())
    }
}
