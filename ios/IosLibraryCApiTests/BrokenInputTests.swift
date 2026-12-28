//
//  BrokenInputTests.swift
//  IosLibraryCApiTests
//

import Foundation
import os
import XCTest
@testable import IosLibrary
@testable import IosLibraryCApi

/// Inputs broken at random, from a fixed seed, so that every run has the same ones. The answer to compare with is the
/// rule of the header, written here a second time. What a caller must keep is kept (memory is as large as it was said
/// to be, a string ends with NUL): the library may stop a caller who breaks that.
///
/// The number of the case is logged before the call, so that one that crashes is the last line of its log.
final class BrokenInputTests: XCTestCase {
    private static let seed: UInt64 = 20261228
    private static let log = Logger(subsystem: "com.jonghyunkim.nativetoolkit.tests", category: "BrokenInput")

    /// SplitMix64. The standard generators have no seed.
    private struct SeededNumbers {
        private var state = BrokenInputTests.seed

        mutating func next() -> UInt64 {
            state &+= 0x9E37_79B9_7F4A_7C15
            var mixed = state
            mixed = (mixed ^ (mixed >> 30)) &* 0xBF58_476D_1CE4_E5B9
            mixed = (mixed ^ (mixed >> 27)) &* 0x94D0_49BB_1331_11EB
            return mixed ^ (mixed >> 31)
        }

        mutating func below(_ limit: Int) -> Int { Int(next() % UInt64(limit)) }
        mutating func oneIn(_ count: Int) -> Bool { below(count) == 0 }
        mutating func byte() -> UInt8 { UInt8(truncatingIfNeeded: next()) }
    }

    private func logCase(_ target: String, _ number: Int) {
        Self.log.notice("\(target, privacy: .public) seed=\(Self.seed, privacy: .public) case=\(number, privacy: .public)")
    }

    // MARK: - struct_size

    /// A struct with a first release of 24 bytes and 40 now.
    private struct Fields {
        var struct_size: UInt32 = 0
        var reserved0: UInt32 = 0
        var kind: Int32 = 0
        var reserved1: UInt32 = 0
        var first: UInt64 = 0
        var added: UInt64 = 0
        var added2: UInt64 = 0
    }

    private static let firstSize = 24
    private static let knownSize = MemoryLayout<Fields>.size

    /// What the rules say of the bytes of one struct: an error, or the bytes of the value.
    private func expected(_ bytes: [UInt8], size: Int) -> (error: EntryError?, value: [UInt8]) {
        guard size >= Self.firstSize, size <= 4096 else { return (.invalidParameter, []) }
        guard bytes[4..<8].allSatisfy({ $0 == 0 }), bytes[12..<16].allSatisfy({ $0 == 0 }) else { return (.invalidParameter, []) }
        guard bytes.dropFirst(Self.knownSize).allSatisfy({ $0 == 0 }) else { return (.notSupported, []) }
        let covered = min(size / 8 * 8, Self.knownSize)
        return (nil, bytes.prefix(covered) + [UInt8](repeating: 0, count: Self.knownSize - covered))
    }

    /// The bytes of a struct of `size`, with its reserved fields and the part after the known one mostly 0.
    private func structBytes(_ numbers: inout SeededNumbers, size: Int, made: Int) -> [UInt8] {
        var bytes = (0..<made).map { _ in numbers.byte() }
        for offset in 4..<8 where offset < made { bytes[offset] = 0 }
        for offset in 12..<16 where offset < made { bytes[offset] = 0 }
        if made > Self.knownSize, !numbers.oneIn(4) {
            for offset in Self.knownSize..<made { bytes[offset] = 0 }
        }
        if made >= 16, numbers.oneIn(6) {
            bytes[(numbers.oneIn(2) ? 4 : 12) + numbers.below(4)] = UInt8(1 + numbers.below(255))
        }
        withUnsafeBytes(of: UInt32(truncatingIfNeeded: size)) { bytes.replaceSubrange(0..<4, with: $0) }
        return bytes
    }

    private func write(_ bytes: [UInt8], to memory: GuardedMemory, at offset: Int = 0) {
        (memory.start + offset).copyMemory(from: bytes, byteCount: bytes.count)
    }

    func testAStructIsReadByItsRulesAndNeverPastItsSize() throws {
        var numbers = SeededNumbers()
        var answers: Set<EntryError?> = []
        for number in 0..<3000 {
            let size = switch numbers.below(4) {
            case 0: numbers.below(32)
            case 1: 24 + numbers.below(40)
            case 2: 4080 + numbers.below(32)
            default: Int(UInt32(truncatingIfNeeded: numbers.next()))
            }
            // Above the limit the memory is not made: only struct_size may be read.
            let made = size > 4096 ? 4 : max(size, 4)
            let bytes = structBytes(&numbers, size: size, made: made)
            let memory = try GuardedMemory(count: made)
            write(bytes, to: memory)
            let expected = expected(bytes, size: size)

            logCase("struct", number)
            do throws(EntryError) {
                let value: Fields = try StructReader.read(memory.pointer(), firstSize: .init(bytes: Self.firstSize), reserved: [\.reserved1])
                XCTAssertNil(expected.error, "case \(number), size \(size)")
                XCTAssertEqual(withUnsafeBytes(of: value) { [UInt8]($0) }, expected.value, "case \(number), size \(size)")
            } catch {
                XCTAssertEqual(error, expected.error, "case \(number), size \(size)")
            }
            answers.insert(expected.error)
        }
        XCTAssertEqual(answers, [nil, .invalidParameter, .notSupported])
    }

    /// The first broken element decides, and an element of another size is broken.
    func testAnArrayIsReadByItsRulesAndNeverPastItsEnd() throws {
        var numbers = SeededNumbers()
        var answers: Set<EntryError?> = []
        for number in 0..<1000 {
            let count = 1 + numbers.below(5)
            let step = 24 + 8 * numbers.below(4)
            let memory = try GuardedMemory(count: count * step)
            var expectedError: EntryError?
            var values: [[UInt8]] = []
            for index in 0..<count {
                // The first element says the step, so another size there would only be another step.
                let size = index > 0 && numbers.oneIn(10) ? [0, 8, step - 8, step + 8, 4097][numbers.below(5)] : step
                let bytes = structBytes(&numbers, size: size, made: step)
                write(bytes, to: memory, at: index * step)
                guard expectedError == nil else { continue }
                let one = size == step ? expected(bytes, size: size) : (error: .invalidParameter, value: [])
                expectedError = one.error
                values.append(one.value)
            }

            logCase("array", number)
            do throws(EntryError) {
                let read: [Fields] = try StructReader.readArray(memory.pointer(), count: count, firstSize: .init(bytes: Self.firstSize),
                                                                reserved: [\.reserved1])
                XCTAssertNil(expectedError, "case \(number)")
                XCTAssertEqual(read.map { value in withUnsafeBytes(of: value) { [UInt8]($0) } }, values, "case \(number)")
            } catch {
                XCTAssertEqual(error, expectedError, "case \(number)")
            }
            answers.insert(expectedError)
        }
        XCTAssertEqual(answers, [nil, .invalidParameter, .notSupported])
    }

    // MARK: - An array of texts

    func testTextsWithABrokenOneAreRejected() throws {
        let items: [(bytes: [UInt8]?, text: String?)] = [
            (Array("a".utf8), "a"), ([], ""), ([0xE3, 0x81, 0x82], "\u{3042}"), ([0xF4, 0x8F, 0xBF, 0xBF], "\u{10FFFF}"),
            (nil, nil), ([0xED, 0xA0, 0x80], nil), ([0xE3, 0x81], nil), ([0xC0, 0x80], nil), ([0xF4, 0x90, 0x80, 0x80], nil),
        ]
        // Each text at the end of its own memory, so that a read past its terminator stops the process.
        let texts = try items.map { item -> GuardedMemory? in
            guard let bytes = item.bytes else { return nil }
            let memory = try GuardedMemory(count: bytes.count + 1)
            write(bytes, to: memory)
            return memory
        }
        var numbers = SeededNumbers()
        var accepted = 0
        for number in 0..<1000 {
            let chosen = (0..<numbers.below(6)).map { _ in numbers.oneIn(3) ? numbers.below(items.count) : numbers.below(4) }
            let stride = MemoryLayout<UnsafePointer<CChar>?>.stride
            let memory = try GuardedMemory(count: max(chosen.count, 1) * stride)
            for (index, item) in chosen.enumerated() {
                (memory.start + index * stride).storeBytes(of: texts[item].map { $0.pointer(as: CChar.self) }, as: UnsafePointer<CChar>?.self)
            }
            let expected = chosen.map { items[$0].text }

            logCase("texts", number)
            do throws(EntryError) {
                let read = try CApiString.requiredArray(memory.pointer(), count: chosen.count)
                XCTAssertEqual(read, expected, "case \(number)")
                accepted += 1
            } catch {
                XCTAssertEqual(error, .invalidParameter, "case \(number)")
                XCTAssertTrue(expected.contains(nil), "case \(number)")
            }
        }
        XCTAssertTrue((200...900).contains(accepted), "\(accepted)")
    }

    // MARK: - The userInfo JSON

    /// A value as JSON. `valid` turns false when it holds what the setter does not take.
    private func jsonText(_ numbers: inout SeededNumbers, valid: inout Bool, depth: Int = 0) -> String {
        switch numbers.below(depth < 4 ? 10 : 7) {
        case 0: return ["true", "false"][numbers.below(2)]
        case 1:
            guard numbers.oneIn(4) else { return "0" }
            valid = false
            return ["null", "1e400"][numbers.below(2)]
        case 2: return ["-1", "9223372036854775807", "18446744073709551616", "-9223372036854775809", "1e308", "0.1"][numbers.below(6)]
        case 3: return "\(Int64(bitPattern: numbers.next()))"
        case 4: return #""\u0000\ud83d\ude00""#
        case 5: return #""text""#
        case 6: return "\"\(NotificationJson.reservedKey)\""
        case 7:
            var items: [String] = []
            for _ in 0..<numbers.below(4) { items.append(jsonText(&numbers, valid: &valid, depth: depth + 1)) }
            return "[" + items.joined(separator: ",") + "]"
        default:
            // The reserved key is the user's below the top.
            return jsonObject(&numbers, valid: &valid, keys: ["a", "\u{65E5}", "", NotificationJson.reservedKey], depth: depth)
        }
    }

    private func jsonObject(_ numbers: inout SeededNumbers, valid: inout Bool, keys: [String], depth: Int) -> String {
        var items: [String] = []
        for key in keys where numbers.oneIn(2) {
            items.append("\"\(key)\":" + jsonText(&numbers, valid: &valid, depth: depth + 1))
        }
        return "{" + items.joined(separator: ",") + "}"
    }

    /// Whether two values that JSONSerialization read are the same. A number too large for 64 bits is a Double after
    /// the library, so such numbers are compared as Doubles.
    private func saysTheSame(_ one: Any, _ other: Any) -> Bool {
        switch (one, other) {
        case let (one as [String: Any], other as [String: Any]):
            return one.count == other.count && one.allSatisfy { key, value in other[key].map { saysTheSame(value, $0) } ?? false }
        case let (one as [Any], other as [Any]):
            return one.count == other.count && zip(one, other).allSatisfy { saysTheSame($0, $1) }
        case let (one as String, other as String):
            return one == other
        case let (one as NSNumber, other as NSNumber):
            guard (CFGetTypeID(one) == CFBooleanGetTypeID()) == (CFGetTypeID(other) == CFBooleanGetTypeID()) else { return false }
            if let exact = Int64(one.stringValue) { return Int64(other.stringValue) == exact }
            if let exact = UInt64(one.stringValue) { return UInt64(other.stringValue) == exact }
            return one.doubleValue == other.doubleValue
        default:
            return false
        }
    }

    /// What the setter takes is exactly what the rules say, and it can be handed out again: what is handed out says the
    /// same when it is read again. A text with a broken byte is taken or not; either way it ends with an answer.
    func testBrokenJSONIsRejectedAndTheRestGoesInAndOut() throws {
        var numbers = SeededNumbers()
        var accepted = 0
        for number in 0..<3000 {
            var valid = true
            let reserved = numbers.oneIn(10)
            var bytes = Array(jsonObject(&numbers, valid: &valid, keys: ["k", "l", "m"], depth: 0).utf8)
            if reserved {
                bytes.replaceSubrange(0..<1, with: Array("{\"\(NotificationJson.reservedKey)\":1\(bytes.count > 2 ? "," : "")".utf8))
            }
            let broken = numbers.oneIn(3)
            if broken {
                switch numbers.below(3) {
                case 0: bytes.removeLast(1 + numbers.below(bytes.count))
                case 1: bytes[numbers.below(bytes.count)] = numbers.byte()
                default: bytes.remove(at: numbers.below(bytes.count))
                }
            }

            logCase("json", number)
            let values: [String: NotificationUserInfoValue]
            do throws(EntryError) {
                values = try NotificationJson.userInfo(String(decoding: bytes, as: UTF8.self))
            } catch {
                XCTAssertEqual(error, .invalidParameter, "case \(number)")
                XCTAssertTrue(broken || reserved || !valid, "case \(number) was refused")
                continue
            }
            accepted += 1
            XCTAssertTrue(broken || (valid && !reserved), "case \(number) was taken")
            XCTAssertNil(values[NotificationJson.reservedKey], "case \(number)")
            XCTAssertTrue(NotificationRepositoryImpl.isPropertyList(NotificationJson.propertyList(of: values)), "case \(number)")
            let out = try XCTUnwrap(NotificationJson.text(of: values), "case \(number)")
            XCTAssertEqual(NotificationJson.text(of: try NotificationJson.userInfo(out)), out, "case \(number)")
            guard !broken else { continue }
            // What went in, read without the library.
            XCTAssertTrue(saysTheSame(try JSONSerialization.jsonObject(with: Data(bytes)),
                                      try JSONSerialization.jsonObject(with: Data(out.utf8))), "case \(number) changed")
        }
        XCTAssertTrue((600...2400).contains(accepted), "\(accepted)")
    }

    func testJSONNestedTooDeepIsRejected() {
        for depth in [1_000, 100_000] {
            let text = "{\"a\":" + String(repeating: "[", count: depth) + String(repeating: "]", count: depth) + "}"
            do throws(EntryError) {
                XCTFail("accepted \(try NotificationJson.userInfo(text).count) with \(depth) levels")
            } catch {
                XCTAssertEqual(error, .invalidParameter)
            }
        }
    }
}
