#include "pch.h"
#include "Dialog/Data/WindowsDialogWin32.h"
#include "NativeToolkit/Dialog.h"

#include <atomic>
#include <filesystem>
#include <fstream>
#include <functional>
#include <thread>
#include <vector>

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

// ============================================================================
// The real Win32 and COM dialogs, from the C++ API down. DialogMappingTest and
// DialogErrorDomainTest look at the tables on either side of them only.
//
// The dialogs run on a desktop of their own, which Windows never shows: nothing
// appears on the screen and nothing takes the keyboard. What a user would do is
// sent to the dialog as the messages of its own buttons. That the dialogs can
// be used by a person is what the UI tests check.
// ============================================================================

namespace WindowsDialogWin32Test
{

using namespace NativeToolkit::Dialog;
namespace fs = std::filesystem;

namespace
{
    constexpr ULONGLONG kTimeoutMs = 30'000;
    /// A dialog that is still being built drops an answer, so it is given again.
    constexpr ULONGLONG kAnswerAgainMs = 500;

    /// A message box with nothing but OK gives that button the id of Cancel, so that Esc presses it.
    constexpr int kOnlyOk = IDCANCEL;

    /// One dialog: the call that shows it, and what to do once it is there.
    struct Step
    {
        std::function<void()>     show;
        std::function<void(HWND)> answer;
    };

    /// The visible dialog of a thread, or null while there is none.
    HWND DialogOf(DWORD thread)
    {
        HWND found = nullptr;
        ::EnumThreadWindows(thread, [](HWND window, LPARAM out) -> BOOL {
            wchar_t name[16]{};
            ::GetClassNameW(window, name, ARRAYSIZE(name));
            if (::wcscmp(name, L"#32770") != 0 || !::IsWindowVisible(window)) return TRUE;
            *reinterpret_cast<HWND*>(out) = window;
            return FALSE;
        }, reinterpret_cast<LPARAM>(&found));
        return found;
    }

    std::function<void(HWND)> Press(int id)
    {
        return [id](HWND dialog) { ::PostMessageW(dialog, WM_COMMAND, static_cast<WPARAM>(id), 0); };
    }

    /// Runs the steps at the same time, each on a thread of its own, on a desktop nobody sees.
    void RunUnseen(std::vector<Step> steps)
    {
        // The file dialogs move the current directory of the process.
        const fs::path current = fs::current_path();
        const std::wstring name = L"ntk-test-" + std::to_wstring(::GetCurrentProcessId());
        const HDESK desktop = ::CreateDesktopW(name.c_str(), nullptr, nullptr, 0, GENERIC_ALL, nullptr);
        Assert::IsNotNull(desktop, L"CreateDesktopW failed");

        struct Running { std::thread thread; std::atomic<DWORD> id{0}; std::atomic<bool> moved{false}; std::atomic<bool> done{false}; ULONGLONG answered = 0; };
        std::vector<std::unique_ptr<Running>> all;
        for (auto& step : steps) {
            all.push_back(std::make_unique<Running>());
            Running& running = *all.back();
            running.thread = std::thread([&running, &step, desktop] {
                running.moved = ::SetThreadDesktop(desktop) != FALSE;
                running.id = ::GetCurrentThreadId();
                // Never on the desktop of whoever runs the tests.
                if (running.moved) step.show();
                running.done = true;
            });
        }

        const ULONGLONG start = ::GetTickCount64();
        bool open = true, late = false;
        std::wstring stuck;
        while (open) {
            late = ::GetTickCount64() - start > kTimeoutMs;
            // The threads hold on to this frame, so it cannot be left while one of them runs.
            if (::GetTickCount64() - start > 2 * kTimeoutMs) std::terminate();
            open = false;
            for (size_t i = 0; i < all.size(); ++i) {
                Running& running = *all[i];
                if (running.done) continue;
                open = true;
                if (running.id == 0 || ::GetTickCount64() - running.answered < kAnswerAgainMs) continue;
                if (const HWND dialog = DialogOf(running.id)) {
                    if (late) {
                        stuck += L" " + std::to_wstring(i);
                        Press(IDCANCEL)(dialog);
                    }
                    else steps[i].answer(dialog);
                    running.answered = ::GetTickCount64();
                }
            }
            ::Sleep(10);
        }
        for (auto& running : all) running->thread.join();
        ::CloseDesktop(desktop);
        fs::current_path(current);
        for (auto& running : all) Assert::IsTrue(running->moved, L"SetThreadDesktop failed");
        Assert::IsFalse(late, (L"did not close after the answer:" + stuck).c_str());
    }

    /// Types a name into the dialog's name field and clicks its default button. A folder dialog ignores the
    /// message of the button, and takes the click.
    std::function<void(HWND)> Type(std::wstring text)
    {
        return [text = std::move(text)](HWND dialog) {
            HWND field = nullptr;
            ::EnumChildWindows(dialog, [](HWND window, LPARAM out) -> BOOL {
                wchar_t name[16]{};
                ::GetClassNameW(window, name, ARRAYSIZE(name));
                if (::wcscmp(name, L"Edit") != 0 || !::IsWindowVisible(window)) return TRUE;
                *reinterpret_cast<HWND*>(out) = window;
                return FALSE;
            }, reinterpret_cast<LPARAM>(&field));
            ::SendMessageTimeoutW(field, WM_SETTEXT, 0, reinterpret_cast<LPARAM>(text.c_str()), SMTO_ABORTIFHUNG, 10'000, nullptr);
            ::PostMessageW(::GetDlgItem(dialog, IDOK), BM_CLICK, 0, 0);
        };
    }

    /// A window that does not exist. Every dialog refuses it, so none is shown.
    HWND NoWindow() { return reinterpret_cast<HWND>(static_cast<INT_PTR>(-2)); }

    /// Two files and two folders to pick, removed again at the end.
    struct Work
    {
        fs::path folder = fs::temp_directory_path() / (L"ntk-dialog-test-" + std::to_wstring(::GetCurrentProcessId()));

        Work()
        {
            fs::create_directories(folder / L"one");
            fs::create_directories(folder / L"two");
            // The dialogs give back long names; the temporary folder may have a short one (RUNNER~1).
            folder = fs::canonical(folder);
            std::ofstream(folder / L"a.txt") << "a";
            std::ofstream(folder / L"b.txt") << "b";
        }
        ~Work() { std::error_code ignored; fs::remove_all(folder, ignored); }
        std::wstring operator/(const wchar_t* name) const { return (folder / name).wstring(); }
    };

    template <class T>
    void AreCanceled(const Result<T>& result, const wchar_t* which)
    {
        Assert::IsFalse(result.has_value(), which);
        Assert::IsTrue(ErrorCode::Canceled == result.error().code, which);
        Assert::AreEqual<uint32_t>(0, result.error().systemCode, which);
    }

    template <class T>
    void IsSystemError(const Result<T>& result, uint32_t systemCode, const wchar_t* which)
    {
        Assert::IsFalse(result.has_value(), which);
        Assert::IsTrue(ErrorCode::SystemError == result.error().code, which);
        Assert::AreEqual(systemCode, result.error().systemCode, which);
    }
}

TEST_CLASS(DialogWin32Test)
{
public:

    TEST_METHOD(Test_Alert_ReturnsTheButtonThatWasPressed)
    {
        struct Case { AlertButtons buttons; int press; AlertResult expected; };
        const std::vector<Case> cases{
            {AlertButtons::Ok, kOnlyOk, AlertResult::Ok},
            {AlertButtons::OkCancel, IDOK, AlertResult::Ok},
            {AlertButtons::OkCancel, IDCANCEL, AlertResult::Cancel},
            {AlertButtons::YesNo, IDNO, AlertResult::No},
            {AlertButtons::YesNoCancel, IDYES, AlertResult::Yes},
            {AlertButtons::RetryCancel, IDRETRY, AlertResult::Retry},
            {AlertButtons::AbortRetryIgnore, IDIGNORE, AlertResult::Ignore},
        };
        std::vector<std::optional<Result<AlertResult>>> results(cases.size());
        std::vector<Step> steps;
        for (size_t i = 0; i < cases.size(); ++i) {
            steps.push_back({[&, i] {
                AlertRequest request;
                request.title = L"title";
                request.message = L"message";
                request.buttons = cases[i].buttons;
                results[i] = ShowAlert(request);
            }, Press(cases[i].press)});
        }
        RunUnseen(std::move(steps));
        for (size_t i = 0; i < cases.size(); ++i) {
            const auto which = std::to_wstring(i);
            Assert::IsTrue(results[i]->has_value(), which.c_str());
            Assert::IsTrue(cases[i].expected == results[i]->value(), which.c_str());
        }
    }

    TEST_METHOD(Test_Alert_ShowsTheTitleAndTheMessage)
    {
        std::wstring title, message;
        RunUnseen({{[] {
            AlertRequest request;
            request.title = L"the title";
            request.message = L"the message";
            (void)ShowAlert(request);
        }, [&](HWND dialog) {
            wchar_t text[64]{};
            ::GetWindowTextW(dialog, text, ARRAYSIZE(text));
            title = text;
            ::SendDlgItemMessageW(dialog, 0xFFFF, WM_GETTEXT, ARRAYSIZE(text), reinterpret_cast<LPARAM>(text));
            message = text;
            Press(kOnlyOk)(dialog);
        }}});
        Assert::AreEqual(std::wstring(L"the title"), title);
        Assert::AreEqual(std::wstring(L"the message"), message);
    }

    TEST_METHOD(Test_EveryFileDialog_ReportsACancellation)
    {
        std::optional<Result<std::wstring>> file, save, folder;
        std::optional<Result<std::vector<std::wstring>>> files, folders;
        RunUnseen({
            {[&] { file = ShowOpenFile({}); }, Press(IDCANCEL)},
            {[&] { files = ShowOpenFiles({}); }, Press(IDCANCEL)},
            {[&] { save = ShowSaveFile({}); }, Press(IDCANCEL)},
            {[&] { folder = ShowPickFolder({}); }, Press(IDCANCEL)},
            {[&] { folders = ShowPickFolders({}); }, Press(IDCANCEL)},
        });
        AreCanceled(*file, L"ShowOpenFile");
        AreCanceled(*files, L"ShowOpenFiles");
        AreCanceled(*save, L"ShowSaveFile");
        AreCanceled(*folder, L"ShowPickFolder");
        AreCanceled(*folders, L"ShowPickFolders");
    }

    TEST_METHOD(Test_EveryFileDialog_ReturnsWhatWasPicked)
    {
        const Work work;
        std::optional<Result<std::wstring>> file, save, folder;
        std::optional<Result<std::vector<std::wstring>>> files, folders;
        SaveFileRequest saving;
        saving.defaultExtension = L"txt";
        RunUnseen({
            {[&] { file = ShowOpenFile({}); }, Type(work / L"a.txt")},
            {[&] { files = ShowOpenFiles({}); }, Type(L"\"" + (work / L"a.txt") + L"\" \"" + (work / L"b.txt") + L"\"")},
            {[&] { save = ShowSaveFile(saving); }, Type(work / L"new")},
            {[&] { folder = ShowPickFolder({}); }, Type(work / L"one")},
            {[&] { folders = ShowPickFolders({}); }, Type(work / L"two")},
        });
        Assert::IsTrue(file->has_value(), L"ShowOpenFile");
        Assert::AreEqual(work / L"a.txt", file->value());
        Assert::IsTrue(files->has_value(), L"ShowOpenFiles");
        Assert::IsTrue(std::vector<std::wstring>{work / L"a.txt", work / L"b.txt"} == files->value(), L"ShowOpenFiles");
        Assert::IsTrue(save->has_value(), L"ShowSaveFile");
        Assert::AreEqual(work / L"new.txt", save->value());
        Assert::IsFalse(fs::exists(save->value()), L"ShowSaveFile must not create the file");
        Assert::IsTrue(folder->has_value(), L"ShowPickFolder");
        Assert::AreEqual(work / L"one", folder->value());
        Assert::IsTrue(folders->has_value(), L"ShowPickFolders");
        Assert::IsTrue(std::vector<std::wstring>{work / L"two"} == folders->value(), L"ShowPickFolders");
    }

    TEST_METHOD(Test_APathThatDoesNotFit_IsAnErrorAndLeavesTheBufferEmpty)
    {
        const Work work;
        auto& dialogs = WindowsDialogManager::Instance();
        wchar_t file[8]{L"before"}, folder[8]{L"before"}, folders[8]{L"before"};
        DWORD fileError = 0, folderError = 0, foldersError = 0;
        BOOL fileOk = TRUE, folderOk = TRUE;
        int count = 0;
        RunUnseen({
            {[&] { fileOk = dialogs.ShowFileDialog(file, ARRAYSIZE(file), nullptr, &fileError); }, Type(work / L"a.txt")},
            {[&] { folderOk = dialogs.ShowFolderDialog(folder, ARRAYSIZE(folder), nullptr, &folderError); }, Type(work / L"one")},
            {[&] { count = dialogs.ShowMultiFolderDialog(folders, ARRAYSIZE(folders), nullptr, &foldersError); }, Type(work / L"one")},
        });
        Assert::IsFalse(fileOk != FALSE);
        Assert::AreEqual<DWORD>(FNERR_BUFFERTOOSMALL, fileError);
        Assert::IsFalse(folderOk != FALSE);
        Assert::AreEqual<DWORD>(ERROR_INSUFFICIENT_BUFFER, folderError);
        Assert::AreEqual(-1, count);
        Assert::AreEqual<DWORD>(ERROR_INSUFFICIENT_BUFFER, foldersError);
        Assert::AreEqual(L"", file);
        Assert::AreEqual(L"", folder);
        Assert::AreEqual(L"", folders);
    }

    TEST_METHOD(Test_AnOwnerThatDoesNotExist_IsASystemErrorWithItsCode)
    {
        AlertRequest alert;
        alert.owner = NoWindow();
        FileRequest open;
        open.owner = NoWindow();
        SaveFileRequest save;
        save.owner = NoWindow();
        FolderRequest folder;
        folder.owner = NoWindow();
        std::optional<Result<AlertResult>> shown;
        std::optional<Result<std::wstring>> file, saved, picked;
        std::optional<Result<std::vector<std::wstring>>> files, folders;
        // Were one of them to show a dialog after all, it would be cancelled.
        RunUnseen({
            {[&] { shown = ShowAlert(alert); }, Press(IDCANCEL)},
            {[&] { file = ShowOpenFile(open); }, Press(IDCANCEL)},
            {[&] { files = ShowOpenFiles(open); }, Press(IDCANCEL)},
            {[&] { saved = ShowSaveFile(save); }, Press(IDCANCEL)},
            {[&] { picked = ShowPickFolder(folder); }, Press(IDCANCEL)},
            {[&] { folders = ShowPickFolders(folder); }, Press(IDCANCEL)},
        });
        IsSystemError(*shown, ERROR_INVALID_WINDOW_HANDLE, L"ShowAlert");
        IsSystemError(*file, CDERR_DIALOGFAILURE, L"ShowOpenFile");
        IsSystemError(*files, CDERR_DIALOGFAILURE, L"ShowOpenFiles");
        IsSystemError(*saved, CDERR_DIALOGFAILURE, L"ShowSaveFile");
        IsSystemError(*picked, static_cast<uint32_t>(E_INVALIDARG), L"ShowPickFolder");
        IsSystemError(*folders, static_cast<uint32_t>(E_INVALIDARG), L"ShowPickFolders");
    }
};

}
