//
//  IconConfiguration+AppKit.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "IconConfiguration")

extension IconConfiguration {

    /// Creates an `NSImage` according to the configuration.
    /// - Returns: `.success(image)` when generation succeeds, otherwise `.failure(DialogError)`.
    public func createImage() -> Result<NSImage, DialogError> {
        logger.debug("createImage")
        switch type {
        case .systemSymbol:
            guard let value = value else {
                logger.error("Value is required for systemSymbol type")
                return .failure(.invalidConfiguration("Value is required for systemSymbol type"))
            }
            guard let image = NSImage(systemSymbolName: value, accessibilityDescription: nil) else {
                logger.error("Failed to create system symbol image: \(String(describing: value), privacy: .private)")
                return .failure(.invalidConfiguration("Failed to create system symbol image: \(value)"))
            }
            logger.debug("Successfully created system symbol image: \(String(describing: value), privacy: .private)")
            return .success(applyConfiguration(to: image))
        case .filePath:
            guard let value = value else {
                logger.error("Value is required for filePath type")
                return .failure(.invalidConfiguration("Value is required for filePath type"))
            }
            let expandedPath = NSString(string: value).expandingTildeInPath
            guard let image = NSImage(contentsOfFile: expandedPath) else {
                logger.error("Failed to create image from file path: pathLength: \(expandedPath.count, privacy: .public)")
                return .failure(.invalidConfiguration("Failed to create image from file path: \(expandedPath)"))
            }
            logger.debug("Successfully created image from file path: pathLength: \(expandedPath.count, privacy: .public)")
            return .success(image)
        case .namedImage:
            guard let value = value else {
                logger.error("Value is required for namedImage type")
                return .failure(.invalidConfiguration("Value is required for namedImage type"))
            }
            guard let image = NSImage(named: value) else {
                logger.error("Failed to create named image: \(String(describing: value), privacy: .private)")
                return .failure(.invalidConfiguration("Failed to create named image: \(value)"))
            }
            logger.debug("Successfully created named image: \(String(describing: value), privacy: .private)")
            return .success(image)
        case .appIcon:
            guard let image = NSImage(named: NSImage.applicationIconName) else {
                logger.error("Failed to create application icon image")
                return .failure(.invalidConfiguration("Failed to create application icon image"))
            }
            logger.debug("Successfully created application icon image")
            return .success(image)
        case .systemImage:
            guard let value = value else {
                logger.error("Value is required for systemImage type")
                return .failure(.invalidConfiguration("Value is required for systemImage type"))
            }
            guard let systemImageName = systemImageName(for: value) else {
                logger.error("Invalid system image name: \(String(describing: value), privacy: .private)")
                return .failure(.invalidConfiguration("Invalid system image name: \(value)"))
            }
            guard let image = NSImage(named: systemImageName) else {
                logger.error("Failed to create system image: \(String(describing: value), privacy: .private)")
                return .failure(.invalidConfiguration("Failed to create system image: \(value)"))
            }
            logger.debug("Successfully created system image: \(String(describing: value), privacy: .private)")
            return .success(image)
        }
    }
    
    /// Applies size, weight, scale, and rendering options to an SF Symbol image.
    /// - Parameter image: Base image produced from `NSImage(systemSymbolName:)`.
    /// - Returns: A configured image with template rendering disabled.
    private func applyConfiguration(to image: NSImage) -> NSImage {
        logger.debug("applyConfiguration")
        var config = NSImage.SymbolConfiguration()
        
        // Apply size and weight overrides if provided.
        if let size = size, let weightValue = parseWeight() {
            config = config.applying(.init(pointSize: size, weight: weightValue))
            logger.debug("Applying size: \(String(describing: size), privacy: .private), weight: \(String(describing: weightValue), privacy: .private)")
        } else if let size = size {
            config = config.applying(.init(pointSize: size, weight: .regular))
            logger.debug("Applying size: \(String(describing: size), privacy: .private), weight: regular(default)")
        } else if let weightValue = parseWeight() {
            config = config.applying(.init(pointSize: 16, weight: weightValue))
            logger.debug("Applying size: 16(default), weight: \(String(describing: weightValue), privacy: .private)")
        }
        
        // Apply the preferred scale if configured.
        if let scaleValue = parseScale() {
            config = config.applying(.init(scale: scaleValue))
            logger.debug("Applying scale: \(String(describing: scaleValue), privacy: .private)")
        }
        
        let parsedColors = parseColors()
        // Apply rendering mode and palette colors as needed.
        if let renderingMode = renderingMode {
            switch renderingMode {
            case .monochrome:
                config = config.applying(.preferringMonochrome())
                logger.debug("Applying monochrome rendering mode")
            case .hierarchical:
                if !colors.isEmpty, let firstColor = parsedColors.first {
                    config = config.applying(.init(hierarchicalColor: firstColor))
                    logger.debug("Applying hierarchical rendering mode with color: \(String(describing: firstColor), privacy: .private)")
                } else {
                    config = config.applying(.preferringHierarchical())
                    logger.debug("Applying hierarchical rendering mode with default color")
                }
            case .palette:
                if !colors.isEmpty {
                    config = config.applying(.init(paletteColors: parsedColors))
                    logger.debug("Applying palette rendering mode with colors: \(String(describing: parsedColors), privacy: .private)")
                }
            case .multicolor:
                config = config.applying(.preferringMulticolor())
                logger.debug("Applying multicolor rendering mode")
            }
        }
        image.isTemplate = false
        return image.withSymbolConfiguration(config) ?? image
    }
    
    /// Converts the configured `colors` strings into `NSColor` instances.
    /// Supports system colors and HEX strings (e.g. `#FF0000`).
    private func parseColors() -> [NSColor] {
        return colors.compactMap { colorString in
            switch colorString.lowercased() {
            case "systemred":
                logger.debug("Parsed color: systemRed")
                return .systemRed
            case "systemblue":
                logger.debug("Parsed color: systemBlue")
                return .systemBlue
            case "systemgreen":
                logger.debug("Parsed color: systemGreen")
                return .systemGreen
            case "systemyellow":
                logger.debug("Parsed color: systemYellow")
                return .systemYellow
            case "systemorange":
                logger.debug("Parsed color: systemOrange")
                return .systemOrange
            case "systempink":
                logger.debug("Parsed color: systemPink")
                return .systemPink
            case "systempurple":
                logger.debug("Parsed color: systemPurple")
                return .systemPurple
            case "systemteal":
                logger.debug("Parsed color: systemTeal")
                return .systemTeal
            case "systemindigo":
                logger.debug("Parsed color: systemIndigo")
                return .systemIndigo
            case "systembrown":
                logger.debug("Parsed color: systemBrown")
                return .systemBrown
            case "systemgray":
                logger.debug("Parsed color: systemGray")
                return .systemGray
            case "white":
                logger.debug("Parsed color: white")
                return .white
            case "black":
                logger.debug("Parsed color: black")
                return .black
            case "labelcolor":
                logger.debug("Parsed color: labelColor")
                return .labelColor
            case "secondarylabelcolor":
                logger.debug("Parsed color: secondaryLabelColor")
                return .secondaryLabelColor
            default:
                // HEX color support (#RRGGBB)
                if colorString.hasPrefix("#") {
                    logger.debug("Parsed HEX color: \(String(describing: colorString), privacy: .private)")
                    return NSColor(hexString: colorString)
                }
                logger.debug("Unknown color: \(String(describing: colorString), privacy: .private)")
                return nil
            }
        }
    }
    
    /// Maps the `weight` string onto `NSFont.Weight` values.
    private func parseWeight() -> NSFont.Weight? {
        guard let weight = weight else { return nil }
        
        switch weight.rawValue {
        case "ultralight":
            logger.debug("Parsed weight: ultralight")
            return .ultraLight
        case "thin":
            logger.debug("Parsed weight: thin")
            return .thin
        case "light":
            logger.debug("Parsed weight: light")
            return .light
        case "regular":
            logger.debug("Parsed weight: regular")
            return .regular
        case "medium":
            logger.debug("Parsed weight: medium")
            return .medium
        case "semibold":
            logger.debug("Parsed weight: semibold")
            return .semibold
        case "bold":
            logger.debug("Parsed weight: bold")
            return .bold
        case "heavy":
            logger.debug("Parsed weight: heavy")
            return .heavy
        case "black":
            logger.debug("Parsed weight: black")
            return .black
        default:
            logger.debug("Unknown weight: \(String(describing: weight), privacy: .private)")
            return nil
        }
    }
    
    /// Maps the `scale` string onto `NSImage.SymbolScale` values.
    private func parseScale() -> NSImage.SymbolScale? {
        guard let scale = scale else { return nil }
        
        switch scale.rawValue {
        case "small":
            logger.debug("Parsed scale: small")
            return .small
        case "medium":
            logger.debug("Parsed scale: medium")
            return .medium
        case "large":
            logger.debug("Parsed scale: large")
            return .large
        default:
            logger.debug("Unknown scale: \(String(describing: scale), privacy: .private)")
            return nil
        }
    }
    
    /// Returns the AppKit system image name that corresponds to the provided JSON identifier.
    private func systemImageName(for value: String) -> String? {
        switch value.lowercased() {
        // Basic System Images (macOS 10.5+)
        case "addtemplatename": return NSImage.addTemplateName
        case "bluetoothtemplatename": return NSImage.bluetoothTemplateName
        case "bonjourname": return NSImage.bonjourName
        case "bookmarkstemplatename": return NSImage.bookmarksTemplateName
        case "cautionname": return NSImage.cautionName
        case "computername": return NSImage.computerName
        case "enterfullscreentemplatename": return NSImage.enterFullScreenTemplateName
        case "exitfullscreentemplatename": return NSImage.exitFullScreenTemplateName
        case "foldername": return NSImage.folderName
        case "folderburnablename": return NSImage.folderBurnableName
        case "foldersmartname": return NSImage.folderSmartName
        case "followlinkfreestandingtemplatename": return NSImage.followLinkFreestandingTemplateName
        case "hometemplatename": return NSImage.homeTemplateName
        case "ichattheatertemplatename": return NSImage.iChatTheaterTemplateName
        case "locklockedtemplatename": return NSImage.lockLockedTemplateName
        case "lockunlockedtemplatename": return NSImage.lockUnlockedTemplateName
        case "networkname": return NSImage.networkName
        case "pathtemplatename": return NSImage.pathTemplateName
        case "quicklooktemplatename": return NSImage.quickLookTemplateName
        case "refreshfreestandingtemplatename": return NSImage.refreshFreestandingTemplateName
        case "refreshtemplatename": return NSImage.refreshTemplateName
        case "removetemplatename": return NSImage.removeTemplateName
        case "revealfreestandingtemplatename": return NSImage.revealFreestandingTemplateName
        case "sharetemplatename": return NSImage.shareTemplateName
        case "slideshowtemplatename": return NSImage.slideshowTemplateName
        case "statusavailablename": return NSImage.statusAvailableName
        case "statusnonename": return NSImage.statusNoneName
        case "statuspartiallyavailablename": return NSImage.statusPartiallyAvailableName
        case "statusunavailablename": return NSImage.statusUnavailableName
        case "stopprogressfreestandingtemplatename": return NSImage.stopProgressFreestandingTemplateName
        case "stopprogresstemplatename": return NSImage.stopProgressTemplateName
        case "trashemptyname": return NSImage.trashEmptyName
        case "trashfullname": return NSImage.trashFullName
        case "actiontemplatename": return NSImage.actionTemplateName
        case "smartbadgetemplatename": return NSImage.smartBadgeTemplateName
        case "iconviewtemplatename": return NSImage.iconViewTemplateName
        case "listviewtemplatename": return NSImage.listViewTemplateName
        case "columnviewtemplatename": return NSImage.columnViewTemplateName
        case "flowviewtemplatename": return NSImage.flowViewTemplateName
        case "invaliddatafreestandingtemplatename": return NSImage.invalidDataFreestandingTemplateName
        case "goforwardtemplatename": return NSImage.goForwardTemplateName
        case "gobacktemplatename": return NSImage.goBackTemplateName
        case "gorighttemplatename": return NSImage.goRightTemplateName
        case "golefttemplatename": return NSImage.goLeftTemplateName
        case "rightfacingtriangletemplatename": return NSImage.rightFacingTriangleTemplateName
        case "leftfacingtriangletemplatename": return NSImage.leftFacingTriangleTemplateName
        case "mobilemename": return NSImage.mobileMeName
        case "multipledocumentsname": return NSImage.multipleDocumentsName
        case "useraccountsname": return NSImage.userAccountsName
        case "preferencesgeneralname": return NSImage.preferencesGeneralName
        case "advancedname": return NSImage.advancedName
        case "infoname": return NSImage.infoName
        case "fontpanelname": return NSImage.fontPanelName
        case "colorpanelname": return NSImage.colorPanelName
        case "username": return NSImage.userName
        case "usergroupname": return NSImage.userGroupName
        case "everyonename": return NSImage.everyoneName
        case "userguestname": return NSImage.userGuestName
        case "menuonstatetemplatename": return NSImage.menuOnStateTemplateName
        case "menumixedstatetemplatename": return NSImage.menuMixedStateTemplateName
        case "applicationiconname": return NSImage.applicationIconName

        // Touch Bar Images (macOS 10.12.2+)
        case "touchbaradddetailtemplatename": return NSImage.touchBarAddDetailTemplateName
        case "touchbaraddtemplatename": return NSImage.touchBarAddTemplateName
        case "touchbaralarmtemplatename": return NSImage.touchBarAlarmTemplateName
        case "touchbaraudioinputmutetemplatename": return NSImage.touchBarAudioInputMuteTemplateName
        case "touchbaraudioinputtemplatename": return NSImage.touchBarAudioInputTemplateName
        case "touchbaraudiooutputmutetemplatename": return NSImage.touchBarAudioOutputMuteTemplateName
        case "touchbaraudiooutputvolumehightemplatename": return NSImage.touchBarAudioOutputVolumeHighTemplateName
        case "touchbaraudiooutputvolumelowtemplatename": return NSImage.touchBarAudioOutputVolumeLowTemplateName
        case "touchbaraudiooutputvolumemediumtemplatename": return NSImage.touchBarAudioOutputVolumeMediumTemplateName
        case "touchbaraudiooutputvolumeofftemplatename": return NSImage.touchBarAudioOutputVolumeOffTemplateName
        case "touchbarbookmarkstemplatename": return NSImage.touchBarBookmarksTemplateName
        case "touchbarcolorpickerfillname": return NSImage.touchBarColorPickerFillName
        case "touchbarcolorpickerfontname": return NSImage.touchBarColorPickerFontName
        case "touchbarcolorpickerstrokename": return NSImage.touchBarColorPickerStrokeName
        case "touchbarcommunicationaudiotemplatename": return NSImage.touchBarCommunicationAudioTemplateName
        case "touchbarcommunicationvideotemplatename": return NSImage.touchBarCommunicationVideoTemplateName
        case "touchbarcomposetemplatename": return NSImage.touchBarComposeTemplateName
        case "touchbardeletetemplatename": return NSImage.touchBarDeleteTemplateName
        case "touchbardownloadtemplatename": return NSImage.touchBarDownloadTemplateName
        case "touchbarenterfullscreentemplatename": return NSImage.touchBarEnterFullScreenTemplateName
        case "touchbarexitfullscreentemplatename": return NSImage.touchBarExitFullScreenTemplateName
        case "touchbarfastforwardtemplatename": return NSImage.touchBarFastForwardTemplateName
        case "touchbarfoldercopytotemplatename": return NSImage.touchBarFolderCopyToTemplateName
        case "touchbarfoldermovetotemplatename": return NSImage.touchBarFolderMoveToTemplateName
        case "touchbarfoldertemplatename": return NSImage.touchBarFolderTemplateName
        case "touchbargetinfotemplatename": return NSImage.touchBarGetInfoTemplateName
        case "touchbargobacktemplatename": return NSImage.touchBarGoBackTemplateName
        case "touchbargodowntemplatename": return NSImage.touchBarGoDownTemplateName
        case "touchbargoforwardtemplatename": return NSImage.touchBarGoForwardTemplateName
        case "touchbargouptemplatename": return NSImage.touchBarGoUpTemplateName
        case "touchbarhistorytemplatename": return NSImage.touchBarHistoryTemplateName
        case "touchbariconviewtemplatename": return NSImage.touchBarIconViewTemplateName
        case "touchbarlistviewtemplatename": return NSImage.touchBarListViewTemplateName
        case "touchbarmailtemplatename": return NSImage.touchBarMailTemplateName
        case "touchbarnewfoldertemplatename": return NSImage.touchBarNewFolderTemplateName
        case "touchbarnewmessagetemplatename": return NSImage.touchBarNewMessageTemplateName
        case "touchbaropeninbrowsertemplatename": return NSImage.touchBarOpenInBrowserTemplateName
        case "touchbarpausetemplatename": return NSImage.touchBarPauseTemplateName
        case "touchbarplaypausetemplatename": return NSImage.touchBarPlayPauseTemplateName
        case "touchbarplaytemplatename": return NSImage.touchBarPlayTemplateName
        case "touchbarquicklooktemplatename": return NSImage.touchBarQuickLookTemplateName
        case "touchbarrecordstarttemplatename": return NSImage.touchBarRecordStartTemplateName
        case "touchbarrecordstoptemplatename": return NSImage.touchBarRecordStopTemplateName
        case "touchbarrefreshtemplatename": return NSImage.touchBarRefreshTemplateName
        case "touchbarremovetemplatename": return NSImage.touchBarRemoveTemplateName
        case "touchbarrewindtemplatename": return NSImage.touchBarRewindTemplateName
        case "touchbarrotatelefttemplatename": return NSImage.touchBarRotateLeftTemplateName
        case "touchbarrotaterighttemplatename": return NSImage.touchBarRotateRightTemplateName
        case "touchbarsearchtemplatename": return NSImage.touchBarSearchTemplateName
        case "touchbarsharetemplatename": return NSImage.touchBarShareTemplateName
        case "touchbarsidebartemplatename": return NSImage.touchBarSidebarTemplateName
        case "touchbarskipahead15secondstemplatename": return NSImage.touchBarSkipAhead15SecondsTemplateName
        case "touchbarskipahead30secondstemplatename": return NSImage.touchBarSkipAhead30SecondsTemplateName
        case "touchbarskipaheadtemplatename": return NSImage.touchBarSkipAheadTemplateName
        case "touchbarskipback15secondstemplatename": return NSImage.touchBarSkipBack15SecondsTemplateName
        case "touchbarskipback30secondstemplatename": return NSImage.touchBarSkipBack30SecondsTemplateName
        case "touchbarskipbacktemplatename": return NSImage.touchBarSkipBackTemplateName
        case "touchbarskiptoendtemplatename": return NSImage.touchBarSkipToEndTemplateName
        case "touchbarskiptostarttemplatename": return NSImage.touchBarSkipToStartTemplateName
        case "touchbarslideshowtemplatename": return NSImage.touchBarSlideshowTemplateName
        case "touchbartagicontemplatename": return NSImage.touchBarTagIconTemplateName
        case "touchbartextboldtemplatename": return NSImage.touchBarTextBoldTemplateName
        case "touchbartextboxtemplatename": return NSImage.touchBarTextBoxTemplateName
        case "touchbartextcenteraligntemplatename": return NSImage.touchBarTextCenterAlignTemplateName
        case "touchbartextitalictemplatename": return NSImage.touchBarTextItalicTemplateName
        case "touchbartextjustifiedaligntemplatename": return NSImage.touchBarTextJustifiedAlignTemplateName
        case "touchbartextleftaligntemplatename": return NSImage.touchBarTextLeftAlignTemplateName
        case "touchbartextlisttemplatename": return NSImage.touchBarTextListTemplateName
        case "touchbartextrightaligntemplatename": return NSImage.touchBarTextRightAlignTemplateName
        case "touchbartextstrikethroughtemplatename": return NSImage.touchBarTextStrikethroughTemplateName
        case "touchbartextunderlinetemplatename": return NSImage.touchBarTextUnderlineTemplateName
        case "touchbaruseraddtemplatename": return NSImage.touchBarUserAddTemplateName
        case "touchbarusergrouptemplatename": return NSImage.touchBarUserGroupTemplateName
        case "touchbarusertemplatename": return NSImage.touchBarUserTemplateName
        case "touchbarvolumedowntemplatename": return NSImage.touchBarVolumeDownTemplateName
        case "touchbarvolumeuptemplatename": return NSImage.touchBarVolumeUpTemplateName
        case "touchbarplayheadtemplatename": return NSImage.touchBarPlayheadTemplateName

        default:
            logger.debug("Unknown system image name: \(String(describing: value), privacy: .private)")
            return nil
        }
    }
}

// MARK: - NSColor HEX Support

extension NSColor {
    /// Initializes an `NSColor` from a six-digit HEX string (e.g. `#RRGGBB`).
    /// Returns `nil` when the string is not a valid hex value.
    convenience init?(hexString: String) {
        var hex = hexString.trimmingCharacters(in: .whitespacesAndNewlines)
        if hex.hasPrefix("#") { hex.removeFirst() }

        // Every character is checked: a scanner stops at the first wrong one and gives another color.
        guard hex.count == 6, hex.allSatisfy({ $0.isASCII && $0.isHexDigit }), let rgb = UInt64(hex, radix: 16) else { return nil }
        
        let r = CGFloat((rgb & 0xFF0000) >> 16) / 255.0
        let g = CGFloat((rgb & 0x00FF00) >> 8) / 255.0
        let b = CGFloat(rgb & 0x0000FF) / 255.0
        
        self.init(red: r, green: g, blue: b, alpha: 1.0)
    }
}
