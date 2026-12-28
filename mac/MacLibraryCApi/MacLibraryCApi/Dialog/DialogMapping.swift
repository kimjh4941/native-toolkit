//
//  DialogMapping.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary

/// An alert as the entry read it: everything of `DialogRequest.alert` but the help handler, which the receiver
/// makes once the request has its registration (MP2-5).
struct DialogAlertInput: Sendable {
    let title: String
    let message: String?
    let style: DialogStyle
    let buttons: [DialogButton]
    let suppression: DialogSuppression?
    let icon: IconConfiguration?
}

/// What a show function was asked for, copied out of the caller's structs on the calling thread.
enum DialogInput: Sendable {
    case alert(DialogAlertInput)
    case openPanel(title: String, message: String?, options: OpenDialogOptions)
    case savePanel(title: String, message: String?, nameField: String?, allowedTypes: [String]?, directory: URL?)

    /// The request for the library. `onHelp` is the alert's help handler; nil shows no help button.
    func request(onHelp: (@MainActor @Sendable () -> Void)?) -> DialogRequest {
        switch self {
        case .alert(let alert):
            return .alert(title: alert.title, message: alert.message, style: alert.style, buttons: alert.buttons,
                          suppression: alert.suppression, icon: alert.icon, onHelp: onHelp)
        case .openPanel(let title, let message, let options):
            return .openPanel(title: title, message: message, options: options)
        case .savePanel(let title, let message, let nameField, let allowedTypes, let directory):
            return .savePanel(title: title, message: message, nameFieldStringValue: nameField,
                              allowedContentTypes: allowedTypes, directoryURL: directory)
        }
    }
}

/// What `ntk_dialog_result` says: the answer as the C ABI can say it. Titles and paths are the user's, so nothing
/// of them is logged.
struct DialogResultValue: Sendable, Equatable {
    let kind: ntk_dialog_answer_kind
    /// From 0; -1 when the result is not of a button.
    let button: Int32
    let buttonTitle: String?
    let suppressionChecked: Bool
    let paths: [String]
    /// NULL only for a button.
    let directory: String?
    let savePath: String?
}

/// The pure conversions of Dialog.h (C ABI design part 2, 6.2, 11.1): C values to Swift values on the calling
/// thread, before anything is registered, and back. Everything is a deep copy, so that no pointer of the caller
/// goes on. Only what the conversion needs is checked here (`NULL`, `struct_size`, the reserved fields, UTF-8,
/// the ranges of the enumerations, no button); whether the request is good (an empty title, two default buttons,
/// what an icon of each kind needs) is `MacLibrary`'s, which says so in the completion (AP-19).
///
/// Every struct is read with `reserved:` naming its 32-bit reserved fields but `reserved0` (StructReader's rule
/// 1); a reserved byte array is checked here. A flag is true when it is not 0.
enum DialogMapping {
    private static func rejected<Value>(_ reason: StaticString) throws(EntryError) -> Value {
        CApiLog.dialog.error("[rejected] \(reason, privacy: .public)")
        throw .invalidParameter
    }

    private static func zero<Bytes>(_ bytes: Bytes) -> Bool {
        withUnsafeBytes(of: bytes) { $0.allSatisfy { $0 == 0 } }
    }

    // MARK: - OP-17

    /// `ntk_dialog_alert_request`. No button is INVALID_PARAMETER at the entry (1.x's `noButtons`). A suppression
    /// title without the checkbox is INVALID_PARAMETER too: it would be dropped.
    static func alert(_ pointer: UnsafePointer<ntk_dialog_alert_request>?) throws(EntryError) -> DialogAlertInput {
        CApiLog.dialog.debug("[alert] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let raw = try StructReader.read(pointer, firstSize: .known, reserved: [])
        guard zero(raw.reserved1) else { return try rejected("a reserved byte of the alert") }
        guard raw.button_count != 0 else { return try rejected("an alert without buttons") }
        let suppression: DialogSuppression?
        if raw.show_suppression != 0 {
            suppression = DialogSuppression(title: try CApiString.optional(raw.suppression_title))
        } else {
            guard raw.suppression_title == nil else { return try rejected("a suppression title without the checkbox") }
            suppression = nil
        }
        return DialogAlertInput(title: try CApiString.orEmpty(raw.title), message: try CApiString.optional(raw.message),
                                style: try style(raw.style), buttons: try buttons(raw.buttons, count: raw.button_count),
                                suppression: suppression, icon: try icon(raw.icon))
    }

    static func style(_ value: ntk_dialog_style) throws(EntryError) -> DialogStyle {
        CApiLog.dialog.debug("[style] value: \(value, privacy: .public)")
        switch Int(value) {
        case Int(NTK_DIALOG_STYLE_INFORMATIONAL): return .informational
        case Int(NTK_DIALOG_STYLE_WARNING): return .warning
        case Int(NTK_DIALOG_STYLE_CRITICAL): return .critical
        default: return try rejected("an unknown style")
        }
    }

    /// The buttons, in order: the answer's index counts in this order. Each title is required.
    static func buttons(_ pointer: UnsafePointer<ntk_dialog_alert_button>?, count: Int) throws(EntryError) -> [DialogButton] {
        CApiLog.dialog.debug("[buttons] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public), count: \(count, privacy: .public)")
        var buttons: [DialogButton] = []
        for raw in try StructReader.readArray(pointer, count: count, firstSize: .known, reserved: []) {
            guard zero(raw.reserved1) else { return try rejected("a reserved byte of a button") }
            buttons.append(DialogButton(title: try CApiString.required(raw.title), isDefault: raw.is_default != 0,
                                        keyEquivalent: try CApiString.optional(raw.key_equivalent)))
        }
        return buttons
    }

    /// `ntk_dialog_icon`: NULL is no icon. A kind of 0 (a zero-filled struct) or one this version does not know is
    /// INVALID_PARAMETER; each 0 of the drawing fields is the library's default (nil).
    static func icon(_ pointer: UnsafePointer<ntk_dialog_icon>?) throws(EntryError) -> IconConfiguration? {
        CApiLog.dialog.debug("[icon] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        guard let raw = try StructReader.readIfPresent(pointer, firstSize: .known, reserved: []) else { return nil }
        let type: IconConfiguration.IconType
        switch Int(raw.kind) {
        case Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL): type = .systemSymbol
        case Int(NTK_DIALOG_ICON_FILE_PATH): type = .filePath
        case Int(NTK_DIALOG_ICON_NAMED_IMAGE): type = .namedImage
        case Int(NTK_DIALOG_ICON_APP_ICON): type = .appIcon
        case Int(NTK_DIALOG_ICON_SYSTEM_IMAGE): type = .systemImage
        default: return try rejected("an icon kind that is 0 or unknown")
        }
        let size: CGFloat?
        if raw.point_size == 0 {
            size = nil
        } else {
            guard raw.point_size.isFinite, raw.point_size > 0 else { return try rejected("an icon point size that is not a positive number") }
            size = CGFloat(raw.point_size)
        }
        return IconConfiguration(type: type, value: try CApiString.optional(raw.value), renderingMode: try renderingMode(raw.rendering_mode),
                                 colors: try CApiString.requiredArray(raw.colors, count: raw.color_count), size: size,
                                 weight: try weight(raw.weight), scale: try scale(raw.scale))
    }

    static func renderingMode(_ value: ntk_dialog_icon_rendering) throws(EntryError) -> IconConfiguration.RenderingMode? {
        CApiLog.dialog.debug("[renderingMode] value: \(value, privacy: .public)")
        switch Int(value) {
        case Int(NTK_DIALOG_ICON_RENDERING_DEFAULT): return nil
        case Int(NTK_DIALOG_ICON_RENDERING_MONOCHROME): return .monochrome
        case Int(NTK_DIALOG_ICON_RENDERING_HIERARCHICAL): return .hierarchical
        case Int(NTK_DIALOG_ICON_RENDERING_PALETTE): return .palette
        case Int(NTK_DIALOG_ICON_RENDERING_MULTICOLOR): return .multicolor
        default: return try rejected("an unknown rendering mode")
        }
    }

    /// The weights of the header, in order from ULTRALIGHT (1).
    private static let weights: [IconConfiguration.Weight] = [.ultralight, .thin, .light, .regular, .medium, .semibold, .bold, .heavy, .black]

    static func weight(_ value: ntk_dialog_icon_weight) throws(EntryError) -> IconConfiguration.Weight? {
        CApiLog.dialog.debug("[weight] value: \(value, privacy: .public)")
        guard value != NTK_DIALOG_ICON_WEIGHT_DEFAULT else { return nil }
        // A negative value is out of range too: index only after both ends are checked.
        guard (1...weights.count).contains(Int(value)) else { return try rejected("an unknown weight") }
        return weights[Int(value) - 1]
    }

    static func scale(_ value: ntk_dialog_icon_scale) throws(EntryError) -> IconConfiguration.Scale? {
        CApiLog.dialog.debug("[scale] value: \(value, privacy: .public)")
        switch Int(value) {
        case Int(NTK_DIALOG_ICON_SCALE_DEFAULT): return nil
        case Int(NTK_DIALOG_ICON_SCALE_SMALL): return .small
        case Int(NTK_DIALOG_ICON_SCALE_MEDIUM): return .medium
        case Int(NTK_DIALOG_ICON_SCALE_LARGE): return .large
        default: return try rejected("an unknown scale")
        }
    }

    // MARK: - OP-18, OP-19

    /// `ntk_dialog_open_panel_request`: zero-filled chooses one file (MP2-4); the rest of the options are the
    /// library's defaults (`OpenDialogOptions()`).
    static func openPanel(_ pointer: UnsafePointer<ntk_dialog_open_panel_request>?) throws(EntryError) -> DialogInput {
        CApiLog.dialog.debug("[openPanel] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let raw = try StructReader.read(pointer, firstSize: .known, reserved: [])
        guard zero(raw.reserved1) else { return try rejected("a reserved byte of the open panel") }
        let directories: Bool
        switch Int(raw.choose) {
        case Int(NTK_DIALOG_CHOOSE_FILES): directories = false
        case Int(NTK_DIALOG_CHOOSE_DIRECTORIES): directories = true
        default: return try rejected("an unknown choice of the open panel")
        }
        var options = OpenDialogOptions()
        options.canChooseFiles = !directories
        options.canChooseDirectories = directories
        options.allowsMultipleSelection = raw.allows_multiple != 0
        options.allowedContentTypes = try allowedTypes(raw.allowed_types, count: raw.allowed_type_count)
        options.directoryURL = try directory(raw.directory)
        return .openPanel(title: try CApiString.orEmpty(raw.title), message: try CApiString.optional(raw.message), options: options)
    }

    static func savePanel(_ pointer: UnsafePointer<ntk_dialog_save_panel_request>?) throws(EntryError) -> DialogInput {
        CApiLog.dialog.debug("[savePanel] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let raw = try StructReader.read(pointer, firstSize: .known, reserved: [])
        return .savePanel(title: try CApiString.orEmpty(raw.title), message: try CApiString.optional(raw.message),
                          nameField: try CApiString.optional(raw.name_field),
                          allowedTypes: try allowedTypes(raw.allowed_types, count: raw.allowed_type_count),
                          directory: try directory(raw.directory))
    }

    /// Filename extensions. A count of 0 does not filter, whatever the pointer; NULL with a count is
    /// INVALID_PARAMETER, as a NULL element is.
    static func allowedTypes(_ pointer: UnsafePointer<UnsafePointer<CChar>?>?, count: Int) throws(EntryError) -> [String]? {
        CApiLog.dialog.debug("[allowedTypes] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public), count: \(count, privacy: .public)")
        let types = try CApiString.requiredArray(pointer, count: count)
        return types.isEmpty ? nil : types
    }

    /// NULL is the panel's default directory; an empty path is INVALID_PARAMETER.
    static func directory(_ text: UnsafePointer<CChar>?) throws(EntryError) -> URL? {
        CApiLog.dialog.debug("[directory] text: \(text == nil ? "nil" : "provided", privacy: .public)")
        guard let path = try CApiString.optional(text) else { return nil }
        guard !path.isEmpty else { return try rejected("an empty directory") }
        return URL(fileURLWithPath: path, isDirectory: true)
    }

    // MARK: - Results

    /// Nil for an answer this version does not know: the C ABI has no value for it, and the receiver completes
    /// with UNKNOWN rather than with an answer that looks like another one. A panel closed without choosing is an
    /// answer: no path, and for the save panel no directory either but an empty one, as 1.x said.
    static func result(of answer: DialogAnswer) -> DialogResultValue? {
        CApiLog.dialog.debug("[result] answer: provided")
        switch answer {
        case .button(let index, let title, let suppressionChecked):
            guard let button = Int32(exactly: index), button >= 0 else {
                CApiLog.dialog.error("[result] a button index out of range")
                return nil
            }
            return DialogResultValue(kind: ntk_dialog_answer_kind(NTK_DIALOG_ANSWER_BUTTON), button: button, buttonTitle: title,
                                     suppressionChecked: suppressionChecked, paths: [], directory: nil, savePath: nil)
        case .openPanel(let paths, let directory):
            return DialogResultValue(kind: ntk_dialog_answer_kind(NTK_DIALOG_ANSWER_OPEN_PANEL), button: -1, buttonTitle: nil,
                                     suppressionChecked: false, paths: paths, directory: directory, savePath: nil)
        case .savePanel(let path):
            return DialogResultValue(kind: ntk_dialog_answer_kind(NTK_DIALOG_ANSWER_SAVE_PANEL), button: -1, buttonTitle: nil,
                                     suppressionChecked: false, paths: [],
                                     directory: path.map { ($0 as NSString).deletingLastPathComponent } ?? "", savePath: path)
        @unknown default:
            CApiLog.dialog.error("[result] an answer this version does not know")
            return nil
        }
    }

    // MARK: - Errors

    /// The value of every `DialogError` (part 2, 11.1), by its `errorCode`. `MacLibrary` can add a case without
    /// the compiler saying so here; the contract check compares its cases with 11.1, and an unknown code is
    /// UNKNOWN.
    static func error(forCode code: Int) -> ntk_dialog_error {
        CApiLog.dialog.debug("[error] code: \(code, privacy: .public)")
        guard let value = errorValues[code] else {
            CApiLog.dialog.error("[error] not in the table: \(code, privacy: .public)")
            return ntk_dialog_error(NTK_DIALOG_ERROR_UNKNOWN)
        }
        return value
    }

    static func error(for error: DialogError) -> ntk_dialog_error {
        self.error(forCode: error.errorCode)
    }

    /// 11.1, row by row: `errorCode` to the C name. `invalidRequest` (a box used twice) does not happen here: the
    /// receiver gives each request a box of its own.
    static let errorValues: [Int: ntk_dialog_error] = [
        1301: ntk_dialog_error(NTK_DIALOG_ERROR_INVALID_PARAMETER),
        1302: ntk_dialog_error(NTK_DIALOG_ERROR_INVALID_PARAMETER),
        1303: ntk_dialog_error(NTK_DIALOG_ERROR_SHOW_FAILED),
        1304: ntk_dialog_error(NTK_DIALOG_ERROR_NOT_FOREGROUND),
        1305: ntk_dialog_error(NTK_DIALOG_ERROR_CANCELED),
        1306: ntk_dialog_error(NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM),
        1307: ntk_dialog_error(NTK_DIALOG_ERROR_INVALID_PARAMETER),
        1308: ntk_dialog_error(NTK_DIALOG_ERROR_SHOW_FAILED),
    ]
}
