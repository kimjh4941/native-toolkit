//
//  StructFirstSizeTable.swift
//  MacLibraryCApi
//

/// The numbers of `StructFirstSize`, by the release that first had the struct. They differ by OS, so this file is not
/// in `Common/`, which iOS and macOS share. A number never changes.

// 2.0.0
extension StructFirstSize where T == ntk_clipboard_scope { static var known: Self { Self(bytes: 24) } }
extension StructFirstSize where T == ntk_clipboard_representation { static var known: Self { Self(bytes: 32) } }
extension StructFirstSize where T == ntk_clipboard_item { static var known: Self { Self(bytes: 24) } }
extension StructFirstSize where T == ntk_clipboard_write_content { static var known: Self { Self(bytes: 24) } }
extension StructFirstSize where T == ntk_clipboard_write_options { static var known: Self { Self(bytes: 16) } }
extension StructFirstSize where T == ntk_clipboard_ownership { static var known: Self { Self(bytes: 24) } }
extension StructFirstSize where T == ntk_clipboard_create_request { static var known: Self { Self(bytes: 24) } }
extension StructFirstSize where T == ntk_dialog_alert_button { static var known: Self { Self(bytes: 32) } }
extension StructFirstSize where T == ntk_dialog_icon { static var known: Self { Self(bytes: 56) } }
extension StructFirstSize where T == ntk_dialog_alert_request { static var known: Self { Self(bytes: 64) } }
extension StructFirstSize where T == ntk_dialog_open_panel_request { static var known: Self { Self(bytes: 56) } }
extension StructFirstSize where T == ntk_dialog_save_panel_request { static var known: Self { Self(bytes: 56) } }
extension StructFirstSize where T == ntk_notification_trigger { static var known: Self { Self(bytes: 56) } }
extension StructFirstSize where T == ntk_notification_action { static var known: Self { Self(bytes: 40) } }
extension StructFirstSize where T == ntk_notification_category { static var known: Self { Self(bytes: 32) } }
extension StructFirstSize where T == ntk_share_item { static var known: Self { Self(bytes: 24) } }
extension StructFirstSize where T == ntk_share_request { static var known: Self { Self(bytes: 40) } }
extension StructFirstSize where T == ntk_share_service_request { static var known: Self { Self(bytes: 48) } }
