//
//  LaunchCopy.swift
//  MacLibraryCApiUITestApp
//

import CryptoKit
import Foundation

/// Which copy of the app is running (`capi.launchCopy`; the sample's `SampleLaunchCopy`, U-21; TB-7 review v1 A-1):
/// `copy=<12 hex>`, the first 12 hex digits of the SHA-256 of the real path of `Bundle.main.bundlePath`, as the
/// runner's `copy_mark` makes it of the app it built. It tells copies at different places apart; it does not prove that
/// two copies are the same build.
enum AppLaunchCopy {
    static let value: String = {
        let path = Bundle.main.bundlePath
        let real = realpath(path, nil).map { pointer -> String in
            defer { free(pointer) }
            return String(cString: pointer)
        } ?? path
        let digest = SHA256.hash(data: Data(real.utf8))
        let hex = digest.map { String(format: "%02x", $0) }.joined()
        return "copy=\(hex.prefix(12))"
    }()
}
