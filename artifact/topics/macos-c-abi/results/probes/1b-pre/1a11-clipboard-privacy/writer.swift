// 1a-11 writer (VM only): writes one synthetic value to the general pasteboard from another app, so that
// the reader's read is a read of another app's content (the condition of the paste prompt).
//   writer <text>
import AppKit
let text = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "ntk-1a11 https://example.com 03-1234-5678"
NSPasteboard.general.clearContents()
print("written=\(NSPasteboard.general.setString(text, forType: .string)) changeCount=\(NSPasteboard.general.changeCount)")
