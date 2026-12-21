/**
 * @file Dialog.h
 * @brief The dialogs of Windows: message boxes, file pickers, folder pickers.
 * @details
 *  These are free functions rather than members of a class: a dialog owns no state and holds no resource
 *  between calls, so there is nothing for an object to carry.
 *
 *  Every call is modal and blocks the calling thread, so call them from the
 *  UI thread. The folder pickers initialise COM themselves as
 *  apartment-threaded and tolerate a thread that is already in another
 *  apartment.
 *
 *  Cancelling is not a failure of the call but it is not a value either, so it
 *  arrives as DialogError::Canceled. Whatever the OS reported stays in
 *  Failure::systemCode.
 *
 *  Do not pull this namespace in with a using-directive: Result and the
 *  request types are plain names that the feature namespace gives meaning to.
 *
 *  Keep this header ASCII only.
 */
#pragma once

#include <string>
#include <vector>

#include "NativeToolkit/BuildStamp.h"
#include "NativeToolkit/Error.h"
#include "NativeToolkit/Types.h"

namespace NativeToolkit::Dialog {

/// Which buttons a message box shows.
enum class AlertButtons {
    Ok,                ///< MB_OK
    OkCancel,          ///< MB_OKCANCEL
    YesNo,             ///< MB_YESNO
    YesNoCancel,       ///< MB_YESNOCANCEL
    RetryCancel,       ///< MB_RETRYCANCEL
    AbortRetryIgnore,  ///< MB_ABORTRETRYIGNORE
    CancelTryContinue, ///< MB_CANCELTRYCONTINUE
};

/// Which icon a message box shows.
enum class AlertIcon {
    None,        ///< No icon.
    Information, ///< MB_ICONINFORMATION
    Warning,     ///< MB_ICONWARNING
    Error,       ///< MB_ICONERROR
    Question,    ///< MB_ICONQUESTION
};

/// Which button starts out focused.
enum class AlertDefaultButton {
    First,  ///< MB_DEFBUTTON1
    Second, ///< MB_DEFBUTTON2
    Third,  ///< MB_DEFBUTTON3
    Fourth, ///< MB_DEFBUTTON4
};

/// Which button the user pressed.
enum class AlertResult {
    Ok, Cancel, Yes, No, Retry, Abort, Ignore, TryAgain, Continue,
    Close,  ///< IDCLOSE. MessageBoxW is not documented to return it.
    Help,   ///< IDHELP. MessageBoxW is not documented to return it: its help button (showHelpButton) sends WM_HELP to the owner instead.
};

/** @brief What to show in a message box. */
struct AlertRequest {
    std::wstring       title;                       ///< The caption.
    std::wstring       message;                     ///< The text.
    AlertButtons       buttons        = AlertButtons::Ok;            ///< Which buttons it shows.
    AlertIcon          icon           = AlertIcon::None;             ///< Which icon it shows.
    AlertDefaultButton defaultButton  = AlertDefaultButton::First;   ///< Which button starts out focused.
    bool               topMost        = false;  ///< MB_TOPMOST
    bool               showHelpButton = false;  ///< MB_HELP
    WindowHandle       owner          = nullptr;///< The window the dialog belongs to, or none.
};

/**
 * @brief One entry of a file dialog's type list.
 * @details
 *  The 1.x C ABI took the Win32 block directly: pairs of strings separated by
 *  NULs and terminated by two. This is that block as data. An entry
 *  with no patterns matches everything.
 */
struct FileFilter {
    std::wstring              description;  ///< What the user sees, e.g. "Text files".
    std::vector<std::wstring> patterns;     ///< e.g. { L"*.txt", L"*.log" }.
};

/**
 * @brief What to show in an open-file dialog.
 * @details
 *  With no filters the dialog offers every file, which is what the 1.x C ABI did
 *  when it is handed no filter at all. title has no counterpart in
 *  the 1.x C ABI, where these dialogs took no title.
 */
struct FileRequest {
    std::wstring            title;                  ///< Empty: the dialog's own title.
    std::vector<FileFilter> filters;                ///< The type list. Empty: every file.
    bool                    fileMustExist = true;   ///< OFN_FILEMUSTEXIST.
    WindowHandle            owner         = nullptr;///< The window the dialog belongs to, or none.
};

/// What to show in a save-file dialog.
struct SaveFileRequest {
    std::wstring            title;                  ///< Empty: the dialog's own title.
    std::vector<FileFilter> filters;                ///< The type list. Empty: every file.
    std::wstring            defaultExtension;       ///< Appended when the user types none.
    bool                    overwritePrompt = true; ///< OFN_OVERWRITEPROMPT.
    WindowHandle            owner           = nullptr;///< The window the dialog belongs to, or none.
};

/// What to show in a folder picker.
struct FolderRequest {
    std::wstring title;            ///< Empty: the dialog's own title.
    WindowHandle owner = nullptr;  ///< The window the dialog belongs to, or none.
};

/**
 * @brief Shows a message box and reports which button was pressed.
 * @details Pressing Cancel is a button like any other and comes back as
 *          AlertResult::Cancel, not as a failure.
 * @retval InvalidParameter A request the message box could not be built from.
 * @retval SystemError      MessageBoxW failed; systemCode holds GetLastError.
 * @retval Unknown          The message box failed without saying why.
 */
Result<AlertResult> ShowAlert(const AlertRequest& request);

/**
 * @brief Asks for one file, which must exist unless fileMustExist is false.
 * @retval InvalidParameter A request the dialog could not be built from.
 * @retval Canceled         The user dismissed the dialog.
 * @retval SystemError      The OS reported a failure; systemCode holds its value.
 * @retval Unknown          The dialog failed without saying why.
 */
Result<std::wstring> ShowOpenFile(const FileRequest& request);

/**
 * @brief Asks for one or more files, in the order the dialog returned them; they must exist unless fileMustExist is false.
 * @details Every path is a full path. The 1.x C ABI handed back the folder and the
 *          names separately and counts the folder as an entry; here
 *          that is already joined.
 * @retval InvalidParameter A request the dialog could not be built from.
 * @retval Canceled         The user dismissed the dialog.
 * @retval SystemError      The OS reported a failure; systemCode holds its value.
 * @retval Unknown          The dialog failed without saying why.
 */
Result<std::vector<std::wstring>> ShowOpenFiles(const FileRequest& request);

/**
 * @brief Asks where to save a file.
 * @retval InvalidParameter A request the dialog could not be built from.
 * @retval Canceled         The user dismissed the dialog.
 * @retval SystemError      The OS reported a failure; systemCode holds its value.
 * @retval Unknown          The dialog failed without saying why.
 */
Result<std::wstring> ShowSaveFile(const SaveFileRequest& request);

/**
 * @brief Asks for one folder.
 * @retval InvalidParameter A request the dialog could not be built from.
 * @retval Canceled         The user dismissed the dialog.
 * @retval SystemError      The OS reported a failure; systemCode holds its value.
 * @retval Unknown          The dialog failed without saying why.
 */
Result<std::wstring> ShowPickFolder(const FolderRequest& request);

/**
 * @brief Asks for one or more folders.
 * @retval InvalidParameter A request the dialog could not be built from.
 * @retval Canceled         The user dismissed the dialog.
 * @retval SystemError      The OS reported a failure; systemCode holds its value.
 * @retval Unknown          The dialog failed without saying why.
 */
Result<std::vector<std::wstring>> ShowPickFolders(const FolderRequest& request);

}  // namespace NativeToolkit::Dialog
