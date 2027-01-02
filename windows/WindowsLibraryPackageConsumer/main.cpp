// A C++ app that takes in the NuGet package NativeToolkit. It calls something
// of every feature, so that all of the library is linked, and passes what the
// standard library shapes (strings, vectors, functions) in both directions:
// that is where an app built with another toolset would fall apart.
//
// It shows no dialog and no notification. The clipboard is only touched with
// --overwrite-clipboard, and what it held is lost then.
//
// Exit code 0 when every check passed, 2 when the clipboard was left out.

#include <NativeToolkit/Clipboard.h>
#include <NativeToolkit/Dialog.h>
#include <NativeToolkit/Notification.h>

#include <windows.h>

#include <cstdio>
#include <cstring>
#include <span>
#include <string>
#include <string_view>
#include <vector>

namespace {

namespace Clipboard = NativeToolkit::Clipboard;
namespace Dialog = NativeToolkit::Dialog;
namespace Notification = NativeToolkit::Notification;

int g_failures = 0;

void Check(bool condition, const char* what)
{
    std::printf("%s %s\n", condition ? "ok     " : "FAILED ", what);
    if (!condition) {
        ++g_failures;
    }
}

void CheckDialog()
{
    // Showing one would block; that the calls link is what can be checked.
    Dialog::Result<std::vector<std::wstring>> (*volatile showOpenFiles)(const Dialog::FileRequest&) = &Dialog::ShowOpenFiles;
    Dialog::Result<std::wstring> (*volatile showPickFolder)(const Dialog::FolderRequest&) = &Dialog::ShowPickFolder;
    Check(showOpenFiles != nullptr && showPickFolder != nullptr, "dialog: linked");
}

void CheckNotification()
{
    auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{0x00020000});
    Check(runtime.has_value(), "notification: the Windows App Runtime 2 starts");
    if (!runtime) {
        std::printf("        (system code 0x%08x)\n", static_cast<unsigned>(runtime.error().systemCode));
    }

    // Without a name an app without a package is refused, before anything is registered.
    Notification::ManagerOptions options;
    options.isPackaged = false;
    options.onInvoked = [](const Notification::ActivationArgs&) {};
    const auto manager = Notification::Manager::Create(options);
    Check(!manager && manager.error().code == Notification::ErrorCode::InvalidParameter,
          "notification: an app without a name is refused");
}

void CheckClipboard(bool overwrite)
{
    auto created = Clipboard::Session::Create({});
    Check(created.has_value(), "clipboard: a session on an STA");
    if (!created) {
        return;
    }
    Clipboard::Session session = std::move(created).value();
    Check(session.GetFormats().has_value(), "clipboard: the formats");

    if (overwrite) {
        // Longer than the buffer a string or a vector may keep inside itself.
        const std::wstring text(1000, L'x');
        Check(session.CopyText(text, {.excludeFromHistory = true, .excludeFromRoaming = true}).has_value(), "clipboard: copy");
        const auto pasted = session.PasteText();
        Check(pasted && pasted.value() == text, "clipboard: paste gives the same text");

        const std::wstring format = L"NativeToolkit.PackageConsumer";
        const std::vector<std::byte> bytes(1000, std::byte{7});
        int asked = 0;
        const auto provider = [&](std::wstring_view name) -> Clipboard::Result<std::vector<std::byte>> {
            asked += name == format ? 1 : 100;
            return bytes;
        };
        Check(session.ReserveDeferred(std::span{&format, 1}, provider).has_value(), "clipboard: reserve");
        const auto rendered = session.PasteCustom(format);
        Check(rendered && rendered.value() == bytes && asked == 1, "clipboard: the provider of the app is asked once");
        Check(session.Clear().has_value(), "clipboard: clear");
    }
    Check(session.Close().has_value(), "clipboard: close");
}

}  // namespace

int main(int argc, char** argv)
{
    const bool overwrite = argc > 1 && std::strcmp(argv[1], "--overwrite-clipboard") == 0;
    std::printf("NativeToolkit package, built with MSVC %d\n", _MSC_FULL_VER);
    if (FAILED(::CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED))) {
        return 1;
    }
    CheckDialog();
    CheckNotification();
    CheckClipboard(overwrite);
    ::CoUninitialize();
    std::printf("%s: %d failed\n", g_failures != 0 ? "FAILED" : overwrite ? "PASSED" : "INCOMPLETE", g_failures);
    return g_failures != 0 ? 1 : overwrite ? 0 : 2;
}
