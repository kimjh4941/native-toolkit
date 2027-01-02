#include "pch.h"
#include "Common/CommonInternal.h"
#include "NativeToolkit/Dialog.h"
#include "Notification/Data/WindowsNotificationActivation.h"
#include "Notification/WindowsNotificationApiInternal.h"
#include "Notification/WindowsNotificationManagerInternal.h"
#include "Support/AppSdkRuntimeForTest.h"
#include "Support/ClipboardSessionForTest.h"

#include <algorithm>
#include <functional>
#include <mutex>
#include <new>
#include <stdexcept>

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

// ============================================================================
// What the library writes to its log: nothing but errors unless
// NATIVE_TOOLKIT_LOG asks for it, and never what the user copied, what a
// dialog says or what a notification carries.
//
// The secret values carry a sentinel, and every test checks two things: that
// the library did log, and that the sentinel is not in it. Without the first,
// a log that stopped working would pass.
// ============================================================================

namespace WindowsLogTest
{

namespace ClipboardApi = NativeToolkit::Clipboard;
namespace DialogApi = NativeToolkit::Dialog;
namespace NotificationApi = NativeToolkit::Notification;

namespace
{
    constexpr wchar_t kSwitch[] = L"NATIVE_TOOLKIT_LOG";
    const std::wstring kSentinel = L"ntkSentinel7f3a91";

    std::mutex g_linesMutex;
    std::vector<std::wstring> g_lines;

    void Collect(const wchar_t* line)
    {
        std::lock_guard<std::mutex> lock(g_linesMutex);
        g_lines.emplace_back(line);
    }

    std::vector<std::wstring> Lines()
    {
        std::lock_guard<std::mutex> lock(g_linesMutex);
        return g_lines;
    }

    bool Logged(const std::wstring& text)
    {
        const auto lines = Lines();
        return std::any_of(lines.begin(), lines.end(),
            [&](const std::wstring& line) { return line.find(text) != std::wstring::npos; });
    }

    /// The library's own line is there, and the secret is not.
    void CheckLoggedWithoutSentinel(const std::wstring& ownLine)
    {
        Assert::IsTrue(Logged(ownLine), (L"the library's line is missing: " + ownLine).c_str());
        for (const auto& line : Lines()) {
            // The line itself is not shown: it would carry the value into the test report.
            Assert::IsTrue(line.find(kSentinel) == std::wstring::npos,
                           (L"a secret value is in a line of " + line.substr(0, line.find(L' '))).c_str());
        }
    }

    /// Accepts everything and does nothing.
    struct QuietBackend final : public INotificationBackend
    {
        static void Ok(DWORD* pError) { if (pError) *pError = NOTIFICATION_SUCCESS; }
        void RegisterActivation(DWORD* pError) override { Ok(pError); }
        void UnregisterActivation() override {}
        void Deliver(const DeliverPayload&, DWORD* pError) override { Ok(pError); }
        void Schedule(const DeliverPayload&, int64_t, DWORD* pError) override { Ok(pError); }
        void CancelSchedule(const wchar_t*, const wchar_t*, DWORD* pError) override { Ok(pError); }
        void SetBadge(int, DWORD* pError) override { Ok(pError); }
        void UpdateProgress(const wchar_t*, const wchar_t*, double, const wchar_t*,
                            const wchar_t*, uint32_t, DWORD* pError) override { Ok(pError); }
        void RemoveByTag(const wchar_t*, const wchar_t*, DWORD* pError) override { Ok(pError); }
        void RemoveAll(DWORD* pError) override { Ok(pError); }
        void RemoveById(uint32_t, DWORD* pError) override { Ok(pError); }
        void GetAll(wchar_t*, uint32_t, DWORD* pError) override { Ok(pError); }
        int  Setting() override { return 0; }
    };

    /// What Windows hands to an MSIX application when its notification is pressed.
    struct PressedEventArgs : winrt::implements<PressedEventArgs,
        winrt::Microsoft::Windows::AppNotifications::IAppNotificationActivatedEventArgs,
        winrt::Microsoft::Windows::AppNotifications::IAppNotificationActivatedEventArgs2>
    {
        using Map = winrt::Windows::Foundation::Collections::IMap<winrt::hstring, winrt::hstring>;
        Map arguments = winrt::single_threaded_map<winrt::hstring, winrt::hstring>();
        Map input = winrt::single_threaded_map<winrt::hstring, winrt::hstring>();

        winrt::hstring Argument() const { return {}; }
        Map UserInput() const { return input; }
        Map Arguments() const { return arguments; }
    };

    /// Every text a notification can carry, each with the sentinel in it.
    NotificationApi::NotificationContent SecretContent()
    {
        NotificationApi::NotificationContent content;
        content.title = L"title-" + kSentinel;
        content.body = L"body-" + kSentinel;
        content.attribution = L"attribution-" + kSentinel;
        NotificationApi::Button button;
        button.label = L"button-" + kSentinel;
        button.args = NotificationApi::ArgumentPairs{{L"action", L"argument-" + kSentinel}};
        content.buttons.push_back(button);
        NotificationApi::TextInput input;
        input.id = L"reply";
        input.placeholder = L"placeholder-" + kSentinel;
        input.title = L"input-" + kSentinel;
        content.textInputs.push_back(input);
        NotificationApi::ProgressSpec progress;
        progress.title = L"progress-" + kSentinel;
        progress.valueStr = L"value-" + kSentinel;
        progress.status = L"status-" + kSentinel;
        content.progress = progress;
        return content;
    }
}

TEST_CLASS(LogTest)
{
public:

    TEST_CLASS_INITIALIZE(ClassSetup)
    {
        try { winrt::init_apartment(); } catch (winrt::hresult_error const&) {}
        const std::wstring& failure = AppSdkRuntimeForTest::Ensure();
        if (!failure.empty()) Assert::Fail(failure.c_str());
    }

    TEST_METHOD_INITIALIZE(StartCollecting)
    {
        wchar_t value[64]{};
        const DWORD length = ::GetEnvironmentVariableW(kSwitch, value, ARRAYSIZE(value));
        m_hadValue = length > 0 && length < ARRAYSIZE(value);
        m_value = value;
        ::SetEnvironmentVariableW(kSwitch, L"debug");
        { std::lock_guard<std::mutex> lock(g_linesMutex); g_lines.clear(); }
        NativeToolkit::Logging::SetLogSinkForTest(&Collect);
    }

    TEST_METHOD_CLEANUP(StopCollecting)
    {
        NativeToolkit::Logging::SetLogSinkForTest(nullptr);
        ::SetEnvironmentVariableW(kSwitch, m_hadValue ? m_value.c_str() : nullptr);
        auto& backing = WindowsNotificationManager::GetInstance();
        backing.m_initialized = false;
        backing.SetBackendForTest(nullptr);
        ClipboardApi::Detail::ClipboardTestAccess::ResetProcessState();
    }

    // --- The switch ---------------------------------------------------------

    TEST_METHOD(Test_OrdinaryLines_AreWrittenOnlyWhenAskedFor)
    {
        for (const wchar_t* off : {static_cast<const wchar_t*>(nullptr), L"", L"1", L"info", L"debugging"}) {
            ::SetEnvironmentVariableW(kSwitch, off);
            DLog(L"Tag", L"ordinary");
            DFLog(L"Tag", L"ordinary %d", 1);
            Assert::AreEqual<size_t>(0, Lines().size(), off ? off : L"(not set)");
        }
        for (const wchar_t* on : {L"debug", L"DEBUG"}) {
            ::SetEnvironmentVariableW(kSwitch, on);
            DLog(L"Tag", L"ordinary");
            DFLog(L"Tag", L"ordinary %d", 1);
        }
        const std::vector<std::wstring> expected{
            L"Tag ordinary\n", L"Tag ordinary 1\n", L"Tag ordinary\n", L"Tag ordinary 1\n"};
        Assert::IsTrue(expected == Lines());
    }

    TEST_METHOD(Test_ErrorLines_AreAlwaysWritten)
    {
        ::SetEnvironmentVariableW(kSwitch, nullptr);
        ELog(L"Tag", L"failed");
        EFLog(L"Tag", L"failed. hr=0x%08lx", 0x80004005UL);
        const std::vector<std::wstring> expected{L"Tag failed\n", L"Tag failed. hr=0x80004005\n"};
        Assert::IsTrue(expected == Lines());
    }

    TEST_METHOD(Test_ALineIsNotCut)
    {
        const std::wstring longText(5000, L'x');
        DFLog(L"Tag", L"%ls", longText.c_str());
        Assert::IsTrue(std::vector<std::wstring>{L"Tag " + longText + L"\n"} == Lines());
    }

    TEST_METHOD(Test_TheLastErrorIsLeftAlone)
    {
        // A line is often between a failed call and its GetLastError.
        for (const wchar_t* value : {static_cast<const wchar_t*>(nullptr), L"debug"}) {
            ::SetEnvironmentVariableW(kSwitch, value);
            ::SetLastError(ERROR_ACCESS_DENIED);
            DLog(L"Tag", L"a");
            DFLog(L"Tag", L"%d", 1);
            ELog(L"Tag", L"a");
            EFLog(L"Tag", L"%d", 1);
            Assert::AreEqual<DWORD>(ERROR_ACCESS_DENIED, ::GetLastError());
        }
    }

    TEST_METHOD(Test_ALineThatCannotBeWritten_IsDropped)
    {
        // They are called from noexcept functions, where an exception ends the application.
        static_assert(noexcept(DLog(L"", L"")) && noexcept(DFLog(L"", L"")) &&
                      noexcept(ELog(L"", L"")) && noexcept(EFLog(L"", L"")));
        static int calls = 0;
        calls = 0;
        NativeToolkit::Logging::SetLogSinkForTest([](const wchar_t*) { ++calls; throw std::bad_alloc(); });
        ::SetLastError(ERROR_ACCESS_DENIED);
        DLog(L"Tag", L"a");
        DFLog(L"Tag", L"%d", 1);
        ELog(L"Tag", L"a");
        EFLog(L"Tag", L"%d", 1);
        Assert::AreEqual(4, calls);
        Assert::AreEqual<DWORD>(ERROR_ACCESS_DENIED, ::GetLastError());
    }

    TEST_METHOD(Test_TheLibraryIsSilentUntilItIsAskedFor)
    {
        ::SetEnvironmentVariableW(kSwitch, nullptr);
        CopyAndPasteSecrets();
        Assert::AreEqual<size_t>(0, Lines().size());
    }

    // --- The values ---------------------------------------------------------

    TEST_METHOD(Test_Clipboard_LeavesNoContentInTheLog)
    {
        CopyAndPasteSecrets();
        CheckLoggedWithoutSentinel(L"[CopyPlainText]");
        CheckLoggedWithoutSentinel(L"[CopyHtml]");
        CheckLoggedWithoutSentinel(L"[CopyFiles]");
        CheckLoggedWithoutSentinel(L"[CopyCustom]");
        CheckLoggedWithoutSentinel(L"[PastePlainText]");
    }

    TEST_METHOD(Test_Clipboard_AProviderThatThrowsASecretLeavesItOut)
    {
        // The application's own exception may repeat what it was given.
        const std::wstring failure = ClipboardSessionForTest::Run([](ClipboardApi::Session& session) {
            const std::vector<std::wstring> formats{L"NativeToolkit.LogTest"};
            const auto reserved = session.ReserveDeferred(formats,
                [](std::wstring_view) -> ClipboardApi::Result<std::vector<std::byte>> {
                    throw std::runtime_error(winrt::to_string(L"provider-" + kSentinel));
                });
            ClipboardSessionForTest::Check(reserved.has_value(), L"ReserveDeferred failed");
            { std::lock_guard<std::mutex> lock(g_linesMutex); g_lines.clear(); }
            ::SetEnvironmentVariableW(kSwitch, nullptr);  // the error line has to come without the switch
            ClipboardManager::GetInstance().OnRenderFormat(::RegisterClipboardFormatW(L"NativeToolkit.LogTest"));
        });
        Assert::AreEqual(std::wstring(), failure);
        Assert::IsTrue(Lines().size() > 0, L"the failure was not logged");
        CheckLoggedWithoutSentinel(L"threw");
    }

    TEST_METHOD(Test_Alert_LeavesItsMessageOutOfTheLog)
    {
        DialogApi::AlertRequest request;
        request.title = L"log test";
        request.message = L"message-" + kSentinel;
        // A window that does not exist: MessageBoxW refuses it, so nothing is shown.
        request.owner = reinterpret_cast<HWND>(static_cast<INT_PTR>(-2));
        const auto result = DialogApi::ShowAlert(request);
        Assert::IsFalse(result.has_value());
        CheckLoggedWithoutSentinel(L"ShowAlertDialog title: log test, messageLength: 25");
        CheckLoggedWithoutSentinel(L"MessageBoxW failed");
    }

    TEST_METHOD(Test_Notification_LeavesItsContentOutOfTheLog)
    {
        auto manager = OpenManager();
        Assert::IsTrue(manager.Show(SecretContent()).has_value());
        Assert::IsTrue(manager.Schedule(SecretContent(),
            std::chrono::system_clock::now() + std::chrono::hours{1}).has_value());
        NotificationApi::ProgressUpdate update;
        update.tag = L"log-test";
        update.valueString = L"value-" + kSentinel;
        update.status = L"status-" + kSentinel;
        Assert::IsTrue(manager.UpdateProgress(update).has_value());

        bool delivered = false;
        manager.SetInvokedHandler([&](const NotificationApi::ActivationArgs& args) {
            delivered = args.rawArguments.find(kSentinel) != std::wstring::npos;
        });
        WindowsNotificationManager::GetInstance().InvokeCallback(L"{\"reply\":\"reply-" + kSentinel + L"\"}");
        Assert::IsTrue(delivered);

        CheckLoggedWithoutSentinel(L"[Show] content. titleLength=23");
        CheckLoggedWithoutSentinel(L"[Schedule]");
        CheckLoggedWithoutSentinel(L"[UpdateProgress] tag=log-test");
    }

    // The handler is called from the event of the Windows App SDK in an MSIX application, which has
    // nowhere to send an exception. Whatever it is, it ends here, and the log says so.
    TEST_METHOD(Test_Notification_AHandlerThatThrowsASecretIsLoggedWithoutIt)
    {
        auto manager = OpenManager();
        const auto pressed = winrt::make_self<PressedEventArgs>();
        pressed->input.Insert(L"reply", winrt::hstring{kSentinel});
        const auto args = pressed.as<winrt::Microsoft::Windows::AppNotifications::AppNotificationActivatedEventArgs>();
        ::SetEnvironmentVariableW(kSwitch, nullptr);  // the error line has to come without the switch

        int calls = 0;
        const std::vector<std::function<void()>> throws{
            [] { throw std::runtime_error(winrt::to_string(L"handler-" + kSentinel)); },
            [] { throw winrt::hresult_error(E_FAIL, winrt::hstring{L"handler-" + kSentinel}); },
            [] { throw 1; }};
        for (const auto& raise : throws) {
            { std::lock_guard<std::mutex> lock(g_linesMutex); g_lines.clear(); }
            manager.SetInvokedHandler([&](const NotificationApi::ActivationArgs&) { ++calls; raise(); });
            WindowsNotificationManager::GetInstance().OnNotificationInvoked(nullptr, args);
            CheckLoggedWithoutSentinel(L"[OnNotificationInvoked]");
        }
        Assert::AreEqual(3, calls);
    }

    TEST_METHOD(Test_Notification_TheIconPathIsNotRepeated)
    {
        // Without a name the registration is refused before it writes anything on this PC.
        NotificationApi::ManagerOptions options;
        options.isPackaged = false;
        options.iconUri = L"C:\\Users\\" + kSentinel + L"\\icon.png";
        const auto created = NotificationApi::Manager::Create(options);
        Assert::IsFalse(created.has_value());
        CheckLoggedWithoutSentinel(L"[Init] isPackaged=0, displayName=null, iconUri=set");
    }

    TEST_METHOD(Test_Notification_ABadContentIsNotRepeated)
    {
        auto manager = OpenManager();
        auto content = SecretContent();
        content.buttons.resize(6, content.buttons.front());  // one more than Windows takes
        Assert::IsFalse(manager.Show(content).has_value());
        CheckLoggedWithoutSentinel(L"[BuildPayload]");
    }

    // --- The schedule warning -----------------------------------------------

    TEST_METHOD(Test_Schedule_WarnsOnlyWhenTheTimeHasPassed)
    {
        ::SetEnvironmentVariableW(kSwitch, nullptr);
        auto manager = OpenManager();
        const auto now = std::chrono::system_clock::now();

        Assert::IsTrue(manager.Schedule(SecretContent(), now + std::chrono::hours{24}).has_value());
        Assert::AreEqual<size_t>(0, Lines().size(), L"a time far ahead is not a problem");

        Assert::IsTrue(manager.Schedule(SecretContent(), now - std::chrono::minutes{1}).has_value());
        CheckLoggedWithoutSentinel(L"the scheduled time has passed");
    }

private:
    static NotificationApi::Manager OpenManager()
    {
        auto& backing = WindowsNotificationManager::GetInstance();
        backing.SetBackendForTest(std::make_unique<QuietBackend>());
        backing.m_initialized = true;
        return NotificationApi::Detail::TestAccess::MakeManager();
    }

    /// Writes and reads back a secret through each kind of content.
    static void CopyAndPasteSecrets()
    {
        const std::wstring failure = ClipboardSessionForTest::Run([](ClipboardApi::Session& session) {
            using ClipboardSessionForTest::Check;
            const std::wstring text = L"text-" + kSentinel;
            Check(session.CopyText(text).has_value(), L"CopyText failed");
            const auto pasted = session.PasteText();
            Check(pasted.has_value() && pasted.value() == text, L"PasteText failed");

            Check(session.CopyHtml(L"<b>" + kSentinel + L"</b>", text).has_value(), L"CopyHtml failed");
            Check(session.PasteHtml().has_value(), L"PasteHtml failed");

            const std::vector<std::wstring> paths{L"C:\\" + kSentinel + L".txt"};
            Check(session.CopyFiles(paths).has_value(), L"CopyFiles failed");
            Check(session.PasteFiles().has_value(), L"PasteFiles failed");

            const auto bytes = std::as_bytes(std::span(kSentinel));
            Check(session.CopyCustom(L"NativeToolkit.LogTest", bytes).has_value(), L"CopyCustom failed");
            Check(session.PasteCustom(L"NativeToolkit.LogTest").has_value(), L"PasteCustom failed");
        });
        Assert::AreEqual(std::wstring(), failure);
    }

    bool         m_hadValue = false;
    std::wstring m_value;
};

}
