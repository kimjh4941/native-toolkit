//
//  IconConfiguration.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2025/10/13.
//
import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "IconConfiguration")

/// Describes how to build an `NSImage` (icon) from JSON-friendly values such as SF Symbols,
/// disk paths, or legacy AppKit template names. Use `createImage()` to convert this metadata
/// into a fully configured image.
public struct IconConfiguration: Sendable {

    
    /// Supported icon source categories.
    public enum IconType: String, Sendable {
        case systemSymbol = "systemsymbol"
        case filePath = "filepath"
        case namedImage = "namedimage"
        case appIcon = "appicon"
        case systemImage = "systemimage"
    }
    
    /// Rendering style applied to SF Symbols.
    public enum RenderingMode: String, Sendable {
        case monochrome
        case hierarchical
        case palette
        case multicolor
    }
    
    public enum Weight: String, Sendable {
        case ultralight
        case thin
        case light
        case regular
        case medium
        case semibold
        case bold
        case heavy
        case black
    }
    
    public enum Scale: String, Sendable {
        case small
        case medium
        case large
    }
    
    /// How the icon should be generated (SF Symbol, file path, etc.).
    public var type: IconType
    /// The raw value associated with the type (symbol name, filesystem path, asset name).
    public var value: String?
    /// Rendering mode applied when `type == .systemSymbol`.
    public var renderingMode: RenderingMode?
    /// Palette or hierarchical colors expressed as system names or HEX strings.
    public var colors: [String]
    /// Optional SF Symbol point size override.
    public var size: CGFloat?
    /// Optional SF Symbol weight string (e.g. "bold").
    public var weight: Weight?
    /// Optional SF Symbol scale string (e.g. "large").
    public var scale: Scale?
    
    public init(
        type: IconType = .systemSymbol,
        value: String? = nil,
        renderingMode: RenderingMode? = nil,
        colors: [String] = [],
        size: CGFloat? = nil,
        weight: Weight? = nil,
        scale: Scale? = nil
    ) {
        self.type = type
        self.value = value
        self.renderingMode = renderingMode
        self.colors = colors
        self.size = size
        self.weight = weight
        self.scale = scale
    }
    
    public var description: String {
        return "IconConfiguration(type: \(type), value: \(String(describing: value)), renderingMode: \(String(describing: renderingMode)), colors: \(colors), size: \(String(describing: size)), weight: \(String(describing: weight)), scale: \(String(describing: scale)))"
    }
}

extension IconConfiguration {
    
    /// Builds an `IconConfiguration` from a JSON dictionary emitted by Unity/Objective-C.
    /// Missing or invalid fields return `nil` to signal parsing failure.
    /// - Parameter json: Dictionary containing `type`, optional `value`, and style metadata.
    /// - Important: Deprecated since 2.0.0. It served the Objective-C bridge, which 2.0.0 replaces
    ///   with a C interface that passes typed values. Build the value with ``init(type:value:renderingMode:colors:size:weight:scale:)``.
    @available(*, deprecated, message: "Build the value with init(type:value:renderingMode:colors:size:weight:scale:).")
    public static func from(json: [String: Any]) -> IconConfiguration? {
        logger.debug("[from] keys: \(json.count, privacy: .public)")
        guard let typeString = json["type"] as? String,
              let type = IconType(rawValue: typeString.lowercased()) else {
            return nil
        }
        
        let value = json["value"] as? String
        
        // rendering mode
        let renderingMode: RenderingMode?
        if let modeString = json["mode"] as? String {
            renderingMode = RenderingMode(rawValue: modeString.lowercased())
        } else {
            renderingMode = nil
        }
        
        // colors
        let colors = json["colors"] as? [String] ?? []

        // size
        let size: CGFloat?
        if let sizeValue = json["size"] as? NSNumber {
            size = CGFloat(sizeValue.doubleValue)
        } else {
            size = nil
        }
        
        // weight
        let weight: Weight?
        if let weightString = json["weight"] as? String {
            weight = Weight(rawValue: weightString.lowercased())
        } else {
            weight = nil
        }
        
        // scale
        let scale: Scale?
        if let scaleString = json["scale"] as? String {
            scale = Scale(rawValue: scaleString.lowercased())
        } else {
            scale = nil
        }
        
        return IconConfiguration(
            type: type,
            value: value,
            renderingMode: renderingMode,
            colors: colors,
            size: size,
            weight: weight,
            scale: scale
        )
    }
    
    /// Validates the icon configuration for correctness.
    /// - Returns: `.success(())` when valid, otherwise `.failure(DialogError)`.
    public func validateIconConfiguration() -> Result<Void, DialogError> {
        switch type {
        case .systemSymbol:
            guard let value, !value.isEmpty else {
                logger.error("IconConfiguration of type systemSymbol requires a non-empty value.")
                return .failure(.invalidConfiguration("IconConfiguration of type SystemSymbol requires a non-empty value."))
            }
            guard renderingMode != nil else {
                logger.error("IconConfiguration of type systemSymbol requires a rendering mode.")
                return .failure(.invalidConfiguration("IconConfiguration of type SystemSymbol requires a rendering mode."))
            }
            if renderingMode == .palette {
                let count = colors.count
                guard count >= 1 else {
                    logger.error("IconConfiguration of type systemSymbol with palette mode requires at least one color.")
                    return .failure(.invalidConfiguration("IconConfiguration of type SystemSymbol with Palette mode requires at least one color."))
                }
                guard count <= 3 else {
                    logger.error("IconConfiguration of type systemSymbol with palette mode requires at most three colors.")
                    return .failure(.invalidConfiguration("IconConfiguration of type SystemSymbol with Palette mode requires at most three colors."))
                }
            }
            return .success(())
        case .filePath:
            guard let value, !value.isEmpty else {
                logger.error("IconConfiguration of type filePath requires a non-empty value.")
                return .failure(.invalidConfiguration("IconConfiguration of type FilePath requires a non-empty value."))
            }
            return .success(())
        case .namedImage:
            guard let value, !value.isEmpty else {
                logger.error("IconConfiguration of type namedImage requires a non-empty value.")
                return .failure(.invalidConfiguration("IconConfiguration of type NamedImage requires a non-empty value."))
            }
            return .success(())
        case .appIcon:
            return .success(())
        case .systemImage:
            guard let value, !value.isEmpty else {
                logger.error("IconConfiguration of type systemImage requires a non-empty value.")
                return .failure(.invalidConfiguration("IconConfiguration of type SystemImage requires a non-empty value."))
            }
            return .success(())
        }
    }
}
