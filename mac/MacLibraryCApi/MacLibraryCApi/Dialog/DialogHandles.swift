//
//  DialogHandles.swift
//  MacLibraryCApi
//

/// What an `ntk_dialog_result*` points to.
final class DialogResultHandle {
    let kind: ntk_dialog_answer_kind
    let button: Int32
    let buttonTitle: HandleBuffer?
    let suppressionChecked: Bool
    let paths: [HandleBuffer]
    let directory: HandleBuffer?
    let savePath: HandleBuffer?

    init(_ value: DialogResultValue) {
        kind = value.kind
        button = value.button
        buttonTitle = value.buttonTitle.map(DialogHandles.buffer)
        suppressionChecked = value.suppressionChecked
        paths = value.paths.map(DialogHandles.buffer)
        directory = value.directory.map(DialogHandles.buffer)
        savePath = value.savePath.map(DialogHandles.buffer)
    }
}

/// The readers of the result (C ABI design part 2, 6.2). NULL and a handle of another type read as nothing: NULL,
/// 0, or -1 where 0 is a value (the first button, the BUTTON kind). Reads and frees are not logged (part 1, 5.15),
/// and the titles and paths never are.
enum DialogHandles {
    static func buffer(_ value: String) -> HandleBuffer {
        HandleBuffer(CApiString.outputUTF8(value))
    }

    static func makeResult(_ value: DialogResultValue) -> OpaquePointer {
        CApiLog.dialog.debug("[makeResult] kind: \(value.kind, privacy: .public), paths: \(value.paths.count, privacy: .public)")
        return Handle.retained(DialogResultHandle(value))
    }

    private static func result(_ handle: OpaquePointer?) -> DialogResultHandle? {
        Handle.borrow(handle, as: DialogResultHandle.self)
    }

    /// -1 for NULL: 0 is BUTTON (iOS's rule, P2-29).
    static func answerKind(_ handle: OpaquePointer?) -> ntk_dialog_answer_kind {
        result(handle)?.kind ?? -1
    }

    static func button(_ handle: OpaquePointer?) -> Int32 {
        result(handle)?.button ?? -1
    }

    static func buttonTitle(_ handle: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: result(handle)?.buttonTitle, outSize)
    }

    static func suppressionChecked(_ handle: OpaquePointer?) -> Int32 {
        result(handle)?.suppressionChecked == true ? 1 : 0
    }

    static func pathCount(_ handle: OpaquePointer?) -> Int {
        result(handle)?.paths.count ?? 0
    }

    /// `size_t` arrives as `Int`: an index above `Int.max` is negative here, and out of range like any other.
    static func pathAt(_ handle: OpaquePointer?, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        guard let paths = result(handle)?.paths, paths.indices.contains(index) else {
            return Handle.text(of: nil, outSize)
        }
        return Handle.text(of: paths[index], outSize)
    }

    static func directory(_ handle: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: result(handle)?.directory, outSize)
    }

    static func savePath(_ handle: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: result(handle)?.savePath, outSize)
    }
}
