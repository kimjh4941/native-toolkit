// What Sample.swiftinterface was written from:
// swiftc -emit-module -module-name Sample -enable-library-evolution -swift-version 5 -target arm64-apple-macos15.0 \
//   -emit-module-interface-path Sample.swiftinterface Sample.swift
public protocol Store: AnyObject { func load(name: String) throws -> String }
public enum Fault: Int, Error { case none = 0, busy = 3 }
public enum Shape: Sendable { case circle(radius: Int), square }
public struct Options: Sendable, Equatable { public var quiet: Bool; public let times: Int; public init(quiet: Bool = false, times: Int = 1) { self.quiet = quiet; self.times = times } }
public typealias Done = @Sendable (Bool) -> Void
open class Base { public init() {}; open func go() {} }
public final class Manager: Base, @unchecked Sendable {
  public static let limit: Int = 4
  public static let shared = Manager()
  public func copy(_ text: String, options: Options = Options(), completion: @escaping (Bool) -> Void) {}
  public func count(of name: String) -> Int { 0 }
  public func count(at index: Int) -> Int { 0 }
  @discardableResult public func run() -> Bool { true }
  public func read() throws -> String { "" }
  @available(*, deprecated, message: "Use read.") public func old() {}
  public var state: Int { get { 0 } set {} }
}
