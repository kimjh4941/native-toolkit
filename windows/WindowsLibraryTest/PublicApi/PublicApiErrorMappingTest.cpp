#include "pch.h"
#include "NativeToolkit/Error.h"
#include "Clipboard/ClipboardCodes.h"
#include "Notification/NotificationCodes.h"

using namespace Microsoft::VisualStudio::CppUnitTestFramework;

// ============================================================================
// C-10 of the stage 3 design: every value of the new enumerations equals the
// C ABI constant it replaces.
//
// Both sides come from the sources - the enumerator from NativeToolkit/Error.h
// and the number from the CLIPBOARD_ERROR_* / NOTIFICATION_* macro - so a value
// that drifts on either side fails to compile rather than passing quietly. The
// switches of EveryCase name every enumerator, and one they lack does not
// compile either, so a case cannot be added without coming here.
//
// The dialog enumeration has no internal codes (the dialogs report raw OS
// values), so its numbers are written here. That all three are the numbers of
// scripts/common/c_abi_error_numbers.json is for check_c_abi_contract_windows.py.
// ============================================================================

namespace NativeToolkitPublicApiTest
{

namespace
{
    constexpr uint32_t Value(NativeToolkit::ClipboardError e) { return static_cast<uint32_t>(e); }
    constexpr uint32_t Value(NativeToolkit::NotificationError e) { return static_cast<uint32_t>(e); }
    constexpr uint32_t Value(NativeToolkit::DialogError e) { return static_cast<uint32_t>(e); }
}

// --- Clipboard: each equal to its macro --------------------------------------
static_assert(Value(NativeToolkit::ClipboardError::None)                  == CLIPBOARD_ERROR_NONE);
static_assert(Value(NativeToolkit::ClipboardError::InvalidParameter)      == CLIPBOARD_ERROR_INVALID_PARAMETER);
static_assert(Value(NativeToolkit::ClipboardError::NotInitialized)        == CLIPBOARD_ERROR_NOT_INITIALIZED);
static_assert(Value(NativeToolkit::ClipboardError::Busy)                  == CLIPBOARD_ERROR_BUSY);
static_assert(Value(NativeToolkit::ClipboardError::Empty)                 == CLIPBOARD_ERROR_EMPTY);
static_assert(Value(NativeToolkit::ClipboardError::FormatUnavailable)     == CLIPBOARD_ERROR_FORMAT_UNAVAILABLE);
static_assert(Value(NativeToolkit::ClipboardError::InvalidData)           == CLIPBOARD_ERROR_INVALID_DATA);
#pragma warning(suppress : 4996)   // deprecated, and still a value
static_assert(Value(NativeToolkit::ClipboardError::BufferTooSmall)        == CLIPBOARD_ERROR_BUFFER_TOO_SMALL);
static_assert(Value(NativeToolkit::ClipboardError::OutOfMemory)           == CLIPBOARD_ERROR_OUT_OF_MEMORY);
static_assert(Value(NativeToolkit::ClipboardError::AccessDenied)          == CLIPBOARD_ERROR_ACCESS_DENIED);
static_assert(Value(NativeToolkit::ClipboardError::HistoryDisabled)       == CLIPBOARD_ERROR_HISTORY_DISABLED);
static_assert(Value(NativeToolkit::ClipboardError::ItemDeleted)           == CLIPBOARD_ERROR_ITEM_DELETED);
static_assert(Value(NativeToolkit::ClipboardError::MonitorRegisterFailed) == CLIPBOARD_ERROR_MONITOR_REGISTER_FAILED);
static_assert(Value(NativeToolkit::ClipboardError::PartialState)          == CLIPBOARD_ERROR_PARTIAL_STATE);
static_assert(Value(NativeToolkit::ClipboardError::WrongThread)           == CLIPBOARD_ERROR_WRONG_THREAD);
static_assert(Value(NativeToolkit::ClipboardError::Canceled)              == CLIPBOARD_ERROR_CANCELED);
static_assert(Value(NativeToolkit::ClipboardError::NotSupported)          == CLIPBOARD_ERROR_NOT_SUPPORTED);
static_assert(Value(NativeToolkit::ClipboardError::NotForeground)         == CLIPBOARD_ERROR_NOT_FOREGROUND);
static_assert(Value(NativeToolkit::ClipboardError::WrongApartment)        == CLIPBOARD_ERROR_WRONG_APARTMENT);
static_assert(Value(NativeToolkit::ClipboardError::Unknown)               == CLIPBOARD_ERROR_UNKNOWN);

// --- Notification: each equal to its macro -----------------------------------
static_assert(Value(NativeToolkit::NotificationError::None)             == NOTIFICATION_SUCCESS);
static_assert(Value(NativeToolkit::NotificationError::NotInitialized)   == NOTIFICATION_ERROR_NOT_INITIALIZED);
static_assert(Value(NativeToolkit::NotificationError::Disabled)         == NOTIFICATION_ERROR_DISABLED);
#pragma warning(suppress : 4996)   // deprecated, and still a value
static_assert(Value(NativeToolkit::NotificationError::InvalidPayload)   == NOTIFICATION_ERROR_INVALID_PAYLOAD);
static_assert(Value(NativeToolkit::NotificationError::ProgressNotFound) == NOTIFICATION_ERROR_PROGRESS_NOT_FOUND);
static_assert(Value(NativeToolkit::NotificationError::HResultFailure)   == NOTIFICATION_ERROR_HRESULT_FAILURE);
static_assert(Value(NativeToolkit::NotificationError::BadgeFailed)      == NOTIFICATION_ERROR_BADGE_FAILED);
static_assert(Value(NativeToolkit::NotificationError::InvalidParameter) == NOTIFICATION_ERROR_INVALID_PARAMETER);
static_assert(Value(NativeToolkit::NotificationError::NotSupported)     == NOTIFICATION_ERROR_NOT_SUPPORTED);
static_assert(Value(NativeToolkit::NotificationError::Unknown)          == NOTIFICATION_ERROR_UNKNOWN);
static_assert(Value(NativeToolkit::NotificationError::OutOfMemory)      == NOTIFICATION_ERROR_OUT_OF_MEMORY);

// --- Dialog: no internal codes ------------------------------------------------
static_assert(Value(NativeToolkit::DialogError::None)             == 0);
static_assert(Value(NativeToolkit::DialogError::InvalidParameter) == 1);
static_assert(Value(NativeToolkit::DialogError::NotInitialized)   == 2);
static_assert(Value(NativeToolkit::DialogError::NotSupported)     == 3);
static_assert(Value(NativeToolkit::DialogError::Unknown)          == 4);
static_assert(Value(NativeToolkit::DialogError::OutOfMemory)      == 5);
static_assert(Value(NativeToolkit::DialogError::Canceled)         == 6);
#pragma warning(suppress : 4996)   // deprecated, and still a value
static_assert(Value(NativeToolkit::DialogError::BufferTooSmall)   == 11);
static_assert(Value(NativeToolkit::DialogError::SystemError)      == 12);

// --- No enumerator is missing above -------------------------------------------
namespace
{
#pragma warning(push)
#pragma warning(error : 4062)   // an enumerator no case names
constexpr bool EveryCase(NativeToolkit::ClipboardError e)
{
    using E = NativeToolkit::ClipboardError;
    switch (e) {
    case E::None:
    case E::InvalidParameter:
    case E::NotInitialized:
    case E::NotSupported:
    case E::Unknown:
    case E::OutOfMemory:
    case E::Canceled:
    case E::Busy:
    case E::Empty:
    case E::FormatUnavailable:
    case E::InvalidData:
#pragma warning(suppress : 4996)   // deprecated, and still a value
    case E::BufferTooSmall:
    case E::AccessDenied:
    case E::HistoryDisabled:
    case E::ItemDeleted:
    case E::MonitorRegisterFailed:
    case E::PartialState:
    case E::WrongThread:
    case E::NotForeground:
    case E::WrongApartment:
        return true;
    }
    return false;
}

constexpr bool EveryCase(NativeToolkit::NotificationError e)
{
    using E = NativeToolkit::NotificationError;
    switch (e) {
    case E::None:
    case E::InvalidParameter:
    case E::NotInitialized:
    case E::NotSupported:
    case E::Unknown:
    case E::OutOfMemory:
    case E::Disabled:
#pragma warning(suppress : 4996)   // deprecated, and still a value
    case E::InvalidPayload:
    case E::ProgressNotFound:
    case E::HResultFailure:
    case E::BadgeFailed:
        return true;
    }
    return false;
}

constexpr bool EveryCase(NativeToolkit::DialogError e)
{
    using E = NativeToolkit::DialogError;
    switch (e) {
    case E::None:
    case E::InvalidParameter:
    case E::NotInitialized:
    case E::NotSupported:
    case E::Unknown:
    case E::OutOfMemory:
    case E::Canceled:
#pragma warning(suppress : 4996)   // deprecated, and still a value
    case E::BufferTooSmall:
    case E::SystemError:
        return true;
    }
    return false;
}
#pragma warning(pop)
}
static_assert(EveryCase(NativeToolkit::ClipboardError::WrongApartment));
static_assert(EveryCase(NativeToolkit::NotificationError::BadgeFailed));
static_assert(EveryCase(NativeToolkit::DialogError::SystemError));

// --- Write options ----------------------------------------------------------
// The C ABI flags are the two booleans of WriteOptions; SENSITIVE is both set.
static_assert(CLIPBOARD_WRITE_OPTION_EXCLUDE_HISTORY == 0x1u);
static_assert(CLIPBOARD_WRITE_OPTION_EXCLUDE_ROAMING == 0x2u);
static_assert((CLIPBOARD_WRITE_OPTION_EXCLUDE_HISTORY | CLIPBOARD_WRITE_OPTION_EXCLUDE_ROAMING)
              == CLIPBOARD_WRITE_OPTION_SENSITIVE,
              "SENSITIVE must stay the combination of the two exclusion flags");

TEST_CLASS(PublicApiErrorMappingTest)
{
public:

    // The static_asserts above carry the mapping; this keeps a runtime case so
    // the file reports as a test and a failure is visible in the run.
    TEST_METHOD(Test_EnumValues_MatchTheCAbiConstants)
    {
        Assert::AreEqual<uint32_t>(CLIPBOARD_ERROR_WRONG_APARTMENT,
                                   Value(NativeToolkit::ClipboardError::WrongApartment));
        Assert::AreEqual<uint32_t>(NOTIFICATION_ERROR_NOT_SUPPORTED,
                                   Value(NativeToolkit::NotificationError::NotSupported));
    }
};

}  // namespace NativeToolkitPublicApiTest
