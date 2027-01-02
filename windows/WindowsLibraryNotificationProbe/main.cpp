// WindowsLibraryNotificationProbe: an app without a package that shows one
// notification with a button, and writes down what reaches its handler when
// the button is pressed. NotificationActivationTests of the UI tests starts
// it and presses the button; it has no window and is not for use by hand.
//
//   show-and-wait    shows the notification and waits for the press
//   show-and-exit    shows the notification and ends, so that the press has to
//                    start the app again
//   remove           takes the notification back
//   -ToastActivated  Windows starts it so for a press; it waits as above
//
// The record is probe.log next to the executable: one line for each event,
// starting with the process id. The command line is not written, since it holds
// the path of the executable: only whether Windows started the process.
//
// It registers itself like any unpackaged app (two registry keys and a Start
// Menu shortcut); the test removes them.

#include <Windows.h>

#include <atomic>
#include <chrono>
#include <fstream>
#include <mutex>
#include <optional>
#include <string>
#include <utility>

#include "NativeToolkit/Notification.h"

namespace {

namespace Notification = NativeToolkit::Notification;
using Clock = std::chrono::steady_clock;

// The AUMID too. ActivationProbe.cs of the UI tests has the same text.
constexpr const wchar_t* kDisplayName = L"Native Toolkit Activation Probe";
constexpr const wchar_t* kTag = L"activation-probe";
constexpr std::chrono::seconds kPressTimeout{60};
// Long enough for a second delivery of the same press to be seen.
constexpr std::chrono::seconds kAfterPress{3};

std::atomic<int> g_invoked{0};

std::wstring ExecutablePath()
{
    std::wstring path(32768, L'\0');
    path.resize(::GetModuleFileNameW(nullptr, path.data(), static_cast<DWORD>(path.size())));
    return path;
}

void Record(const std::string& line)
{
    static std::mutex mutex;
    const std::lock_guard<std::mutex> lock(mutex);
    const std::wstring executable = ExecutablePath();
    std::ofstream log(executable.substr(0, executable.find_last_of(L'\\') + 1) + L"probe.log", std::ios::app | std::ios::binary);
    log << ::GetCurrentProcessId() << ' ' << line << '\n';
}

// Everything the probe sends and gets back is ASCII; anything else becomes '?'.
std::string Ascii(const std::wstring& text)
{
    std::string ascii;
    for (const wchar_t c : text) {
        ascii += c < 0x80 ? static_cast<char>(c) : '?';
    }
    return ascii;
}

int Fail(const char* what, const Notification::Error& error)
{
    Record(std::string("failed ") + what + " code=" + std::to_string(static_cast<int>(error.code)) +
           " systemCode=" + std::to_string(error.systemCode));
    return 1;
}

// Keeps the messages of this thread going, since a press arrives as one on a
// single-threaded apartment, until no more is expected.
void WaitForThePress()
{
    auto until = Clock::now() + kPressTimeout;
    bool pressed = false;
    while (Clock::now() < until) {
        ::MsgWaitForMultipleObjectsEx(0, nullptr, 50, QS_ALLINPUT, MWMO_INPUTAVAILABLE);
        MSG message;
        while (::PeekMessageW(&message, nullptr, 0, 0, PM_REMOVE)) {
            ::DispatchMessageW(&message);
        }
        if (!pressed && g_invoked > 0) {
            pressed = true;
            until = Clock::now() + kAfterPress;
        }
    }
}

int Run(const std::wstring& commandLine)
{
    const bool startedByWindows = commandLine.find(L"-ToastActivated") != std::wstring::npos;
    const bool remove = commandLine.find(L"remove") != std::wstring::npos;
    const bool exitAtOnce = commandLine.find(L"show-and-exit") != std::wstring::npos;
    if (!startedByWindows && !remove && !exitAtOnce && commandLine.find(L"show-and-wait") == std::wstring::npos) {
        return 2;
    }
    Record(startedByWindows ? "started by Windows" : "started by the test");

    const auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{0x00020000});
    if (!runtime) {
        return Fail("start the runtime", runtime.error());
    }

    Notification::ManagerOptions options;
    options.isPackaged = false;
    options.displayName = kDisplayName;
    options.iconUri = ExecutablePath();
    options.onInvoked = [](const Notification::ActivationArgs& args) {
        Record("invoked " + Ascii(args.rawArguments));
        ++g_invoked;
    };
    auto created = Notification::Manager::Create(options);
    if (!created) {
        return Fail("create", created.error());
    }
    Notification::Manager manager = std::move(created).value();

    if (!startedByWindows) {
        if (const auto removed = manager.RemoveAll(); !removed) {
            return Fail("remove", removed.error());
        }
        if (remove) {
            return 0;
        }

        Notification::NotificationContent content;
        content.title = L"Activation probe";
        content.body = L"Shown by an automated test";
        content.tag = kTag;
        content.buttons.push_back({L"Open", Notification::ArgumentPairs{{L"action", L"open"}}, std::nullopt});
        if (const auto shown = manager.Show(content); !shown) {
            return Fail("show", shown.error());
        }
        Record("shown");
        if (exitAtOnce) {
            return 0;
        }
    }

    WaitForThePress();
    Record("ended invoked=" + std::to_string(g_invoked));
    return 0;
}

}  // namespace

int WINAPI wWinMain(_In_ HINSTANCE, _In_opt_ HINSTANCE, _In_ PWSTR commandLine, _In_ int)
{
    // As the main thread of an app with a window is.
    if (FAILED(::CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED))) {
        return 1;
    }
    const int result = Run(commandLine);
    ::CoUninitialize();
    return result;
}
