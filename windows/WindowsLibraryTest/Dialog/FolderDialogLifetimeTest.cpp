#include "pch.h"
#include "Dialog/Data/WindowsDialogWin32.h"

#include <wrl/implements.h>

#include <thread>

using namespace Microsoft::VisualStudio::CppUnitTestFramework;
using Microsoft::WRL::ClassicCom;
using Microsoft::WRL::ComPtr;
using Microsoft::WRL::Make;
using Microsoft::WRL::RuntimeClass;
using Microsoft::WRL::RuntimeClassFlags;

// ============================================================================
// The folder dialogs give back every COM object they took, and before they
// leave the apartment: after CoUninitialize, a Release may call into a DLL that
// is gone.
//
// COM looks at the class objects this process registered before it looks at the
// registry, so the library gets the dialog below instead of the one of Windows.
// ============================================================================

namespace WindowsFolderDialogLifetimeTest
{

namespace
{
    /// The COM objects that were handed out and not yet released.
    int g_live = 0;
    /// The same number, each time the library was about to leave the apartment.
    std::vector<int> g_liveAtUninitialize;

    /// How the dialog ends.
    struct Script
    {
        HRESULT show = S_OK;
        HRESULT results = S_OK;
        HRESULT name = S_OK;
        std::vector<std::wstring> paths;
    };
    Script g_script;

    template <class... I>
    struct Counted : RuntimeClass<RuntimeClassFlags<ClassicCom>, I...>
    {
        Counted() { ++g_live; }
        ~Counted() override { --g_live; }
    };

    struct FakeItem final : Counted<IShellItem>
    {
        std::wstring path;
        explicit FakeItem(std::wstring where) : path(std::move(where)) {}

        IFACEMETHODIMP GetDisplayName(SIGDN, LPWSTR* out) override
        {
            *out = nullptr;
            if (FAILED(g_script.name)) return g_script.name;
            const size_t bytes = (path.size() + 1) * sizeof(wchar_t);
            *out = static_cast<LPWSTR>(::CoTaskMemAlloc(bytes));
            if (!*out) return E_OUTOFMEMORY;
            ::memcpy(*out, path.c_str(), bytes);
            return S_OK;
        }
        IFACEMETHODIMP BindToHandler(IBindCtx*, REFGUID, REFIID, void**) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetParent(IShellItem**) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetAttributes(SFGAOF, SFGAOF*) override { return E_NOTIMPL; }
        IFACEMETHODIMP Compare(IShellItem*, SICHINTF, int*) override { return E_NOTIMPL; }
    };

    struct FakeItems final : Counted<IShellItemArray>
    {
        IFACEMETHODIMP GetCount(DWORD* count) override
        {
            *count = static_cast<DWORD>(g_script.paths.size());
            return S_OK;
        }
        IFACEMETHODIMP GetItemAt(DWORD index, IShellItem** item) override
        {
            return Make<FakeItem>(g_script.paths[index]).CopyTo(item);
        }
        IFACEMETHODIMP BindToHandler(IBindCtx*, REFGUID, REFIID, void**) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetPropertyStore(GETPROPERTYSTOREFLAGS, REFIID, void**) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetPropertyDescriptionList(REFPROPERTYKEY, REFIID, void**) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetAttributes(SIATTRIBFLAGS, SFGAOF, SFGAOF*) override { return E_NOTIMPL; }
        IFACEMETHODIMP EnumItems(IEnumShellItems**) override { return E_NOTIMPL; }
    };

    struct FakeDialog final : Counted<Microsoft::WRL::ChainInterfaces<IFileOpenDialog, IFileDialog, IModalWindow>>
    {
        IFACEMETHODIMP Show(HWND) override { return g_script.show; }
        IFACEMETHODIMP GetResults(IShellItemArray** items) override
        {
            *items = nullptr;
            return FAILED(g_script.results) ? g_script.results : Make<FakeItems>().CopyTo(items);
        }
        IFACEMETHODIMP GetResult(IShellItem** item) override
        {
            *item = nullptr;
            return FAILED(g_script.results) ? g_script.results : Make<FakeItem>(g_script.paths.front()).CopyTo(item);
        }
        IFACEMETHODIMP GetOptions(FILEOPENDIALOGOPTIONS* options) override { *options = 0; return S_OK; }
        IFACEMETHODIMP SetOptions(FILEOPENDIALOGOPTIONS) override { return S_OK; }
        IFACEMETHODIMP SetTitle(LPCWSTR) override { return S_OK; }

        IFACEMETHODIMP SetFileTypes(UINT, const COMDLG_FILTERSPEC*) override { return E_NOTIMPL; }
        IFACEMETHODIMP SetFileTypeIndex(UINT) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetFileTypeIndex(UINT*) override { return E_NOTIMPL; }
        IFACEMETHODIMP Advise(IFileDialogEvents*, DWORD*) override { return E_NOTIMPL; }
        IFACEMETHODIMP Unadvise(DWORD) override { return E_NOTIMPL; }
        IFACEMETHODIMP SetDefaultFolder(IShellItem*) override { return E_NOTIMPL; }
        IFACEMETHODIMP SetFolder(IShellItem*) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetFolder(IShellItem**) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetCurrentSelection(IShellItem**) override { return E_NOTIMPL; }
        IFACEMETHODIMP SetFileName(LPCWSTR) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetFileName(LPWSTR*) override { return E_NOTIMPL; }
        IFACEMETHODIMP SetOkButtonLabel(LPCWSTR) override { return E_NOTIMPL; }
        IFACEMETHODIMP SetFileNameLabel(LPCWSTR) override { return E_NOTIMPL; }
        IFACEMETHODIMP AddPlace(IShellItem*, FDAP) override { return E_NOTIMPL; }
        IFACEMETHODIMP SetDefaultExtension(LPCWSTR) override { return E_NOTIMPL; }
        IFACEMETHODIMP Close(HRESULT) override { return E_NOTIMPL; }
        IFACEMETHODIMP SetClientGuid(REFGUID) override { return E_NOTIMPL; }
        IFACEMETHODIMP ClearClientData() override { return E_NOTIMPL; }
        IFACEMETHODIMP SetFilter(IShellItemFilter*) override { return E_NOTIMPL; }
        IFACEMETHODIMP GetSelectedItems(IShellItemArray**) override { return E_NOTIMPL; }
    };

    struct FakeDialogFactory final : RuntimeClass<RuntimeClassFlags<ClassicCom>, IClassFactory>
    {
        IFACEMETHODIMP CreateInstance(IUnknown*, REFIID riid, void** out) override
        {
            return Make<FakeDialog>().CopyTo(riid, out);
        }
        IFACEMETHODIMP LockServer(BOOL) override { return S_OK; }
    };

    struct UninitializeSpy final : RuntimeClass<RuntimeClassFlags<ClassicCom>, IInitializeSpy>
    {
        IFACEMETHODIMP PreInitialize(DWORD, DWORD) override { return S_OK; }
        IFACEMETHODIMP PostInitialize(HRESULT result, DWORD, DWORD) override { return result; }
        IFACEMETHODIMP PreUninitialize(DWORD) override
        {
            g_liveAtUninitialize.push_back(g_live);
            return S_OK;
        }
        IFACEMETHODIMP PostUninitialize(DWORD) override { return S_OK; }
    };

    /// Runs the call on an STA of its own, with the dialog above in place of the one of Windows, and
    /// returns what it left behind: nothing, or what is wrong.
    template <class F>
    std::wstring LeftBehind(const Script& script, F&& call)
    {
        std::wstring problem;
        std::thread([&] {
            g_script = script;
            g_live = 0;
            g_liveAtUninitialize.clear();
            if (FAILED(::CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED))) { problem = L"no STA"; return; }
            DWORD token = 0;
            ULARGE_INTEGER spy{};
            if (FAILED(::CoRegisterClassObject(CLSID_FileOpenDialog, Make<FakeDialogFactory>().Get(),
                                               CLSCTX_INPROC_SERVER, REGCLS_MULTIPLEUSE, &token)) ||
                FAILED(::CoRegisterInitializeSpy(Make<UninitializeSpy>().Get(), &spy))) {
                problem = L"the fake dialog could not be registered";
            }
            else {
                problem = call();
                if (g_liveAtUninitialize != std::vector<int>{0}) {
                    problem += L" objects at CoUninitialize:";
                    for (const int live : g_liveAtUninitialize) problem += L" " + std::to_wstring(live);
                }
                if (g_live != 0) problem += L" objects never released: " + std::to_wstring(g_live);
            }
            ::CoRevokeInitializeSpy(spy);
            ::CoRevokeClassObject(token);
            ::CoUninitialize();
        }).join();
        return problem;
    }

    struct Case
    {
        const wchar_t* name;
        Script script;
        DWORD size;
        int folders;       ///< What ShowMultiFolderDialog returns.
        BOOL folder;       ///< What ShowFolderDialog returns.
        DWORD error;
    };

    const std::vector<Case>& Cases()
    {
        const HRESULT canceled = HRESULT_FROM_WIN32(ERROR_CANCELLED);
        static const std::vector<Case> cases{
            {L"picked", {S_OK, S_OK, S_OK, {L"C:\\one", L"C:\\two"}}, 64, 2, TRUE, 0},
            {L"does not fit", {S_OK, S_OK, S_OK, {L"C:\\a name that is too long"}}, 8, -1, FALSE, ERROR_INSUFFICIENT_BUFFER},
            {L"canceled", {canceled, S_OK, S_OK, {}}, 64, 0, TRUE, NativeToolkit::Dialog::Domain::kCanceledSentinel},
            {L"failed", {E_FAIL, S_OK, S_OK, {}}, 64, -1, FALSE, static_cast<DWORD>(E_FAIL)},
            {L"no result", {S_OK, E_UNEXPECTED, S_OK, {}}, 64, -1, FALSE, static_cast<DWORD>(E_UNEXPECTED)},
        };
        return cases;
    }
}

TEST_CLASS(FolderDialogLifetimeTest)
{
public:

    TEST_METHOD(Test_ShowFolderDialog_ReleasesEverythingBeforeItLeavesTheApartment)
    {
        for (const auto& c : Cases()) {
            const auto problem = LeftBehind(c.script, [&]() -> std::wstring {
                std::vector<wchar_t> buffer(c.size, L'x');
                DWORD error = 99;
                const BOOL result = WindowsDialogManager::Instance().ShowFolderDialog(buffer.data(), c.size, nullptr, &error);
                return result == c.folder && error == c.error ? L"" : L"result " + std::to_wstring(result) + L", error " + std::to_wstring(error);
            });
            Assert::AreEqual(std::wstring(), problem, c.name);
        }
    }

    TEST_METHOD(Test_ShowMultiFolderDialog_ReleasesEverythingBeforeItLeavesTheApartment)
    {
        for (const auto& c : Cases()) {
            const auto problem = LeftBehind(c.script, [&]() -> std::wstring {
                std::vector<wchar_t> buffer(c.size, L'x');
                DWORD error = 99;
                const int result = WindowsDialogManager::Instance().ShowMultiFolderDialog(buffer.data(), c.size, nullptr, &error);
                return result == c.folders && error == c.error ? L"" : L"result " + std::to_wstring(result) + L", error " + std::to_wstring(error);
            });
            Assert::AreEqual(std::wstring(), problem, c.name);
        }
    }

    TEST_METHOD(Test_ShowMultiFolderDialog_WritesThePathsOneAfterTheOther)
    {
        const auto problem = LeftBehind({S_OK, S_OK, S_OK, {L"C:\\one", L"C:\\two"}}, []() -> std::wstring {
            wchar_t buffer[32];
            DWORD error = 99;
            WindowsDialogManager::Instance().ShowMultiFolderDialog(buffer, ARRAYSIZE(buffer), nullptr, &error);
            const std::wstring expected(L"C:\\one\0C:\\two\0\0", 16);
            return std::wstring(buffer, 16) == expected ? L"" : L"another list";
        });
        Assert::AreEqual(std::wstring(), problem);
    }
};

}
