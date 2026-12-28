//
//  StructFirstSizeTable.swift
//  IosLibraryCApi
//

/// The numbers of `StructFirstSize`, by the release that first had the struct. They differ by OS, so this file is not
/// in `Common/`, which iOS and macOS share. A number never changes.

// 2.0.0
extension StructFirstSize where T == ntk_clipboard_scope { static var known: Self { Self(bytes: 24) } }
extension StructFirstSize where T == ntk_clipboard_representation { static var known: Self { Self(bytes: 32) } }
extension StructFirstSize where T == ntk_clipboard_write_content { static var known: Self { Self(bytes: 136) } }
extension StructFirstSize where T == ntk_clipboard_copy_options { static var known: Self { Self(bytes: 24) } }
extension StructFirstSize where T == ntk_dialog_alert_request { static var known: Self { Self(bytes: 32) } }
extension StructFirstSize where T == ntk_dialog_confirm_request { static var known: Self { Self(bytes: 40) } }
extension StructFirstSize where T == ntk_dialog_destructive_request { static var known: Self { Self(bytes: 40) } }
extension StructFirstSize where T == ntk_dialog_action_sheet_request { static var known: Self { Self(bytes: 48) } }
extension StructFirstSize where T == ntk_dialog_text_input_request { static var known: Self { Self(bytes: 56) } }
extension StructFirstSize where T == ntk_dialog_login_request { static var known: Self { Self(bytes: 64) } }
extension StructFirstSize where T == ntk_notification_trigger { static var known: Self { Self(bytes: 96) } }
extension StructFirstSize where T == ntk_notification_action { static var known: Self { Self(bytes: 40) } }
extension StructFirstSize where T == ntk_notification_text_input_action { static var known: Self { Self(bytes: 40) } }
extension StructFirstSize where T == ntk_notification_category { static var known: Self { Self(bytes: 56) } }
extension StructFirstSize where T == ntk_share_item { static var known: Self { Self(bytes: 24) } }
extension StructFirstSize where T == ntk_share_request { static var known: Self { Self(bytes: 56) } }
