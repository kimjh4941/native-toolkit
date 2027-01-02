/**
 * @file Error.h
 * @brief Failure values and the Result type the C++ API returns.
 * @details
 *  Operations report failure by value: an OS or WinRT failure always comes
 *  back as a Failure, not as an exception. std::bad_alloc can still be
 *  thrown, when the arguments are built at the call site and from some
 *  allocations inside the library.
 *
 *  Each feature binds Result to its own error enumeration, so
 *  Clipboard::Result and Dialog::Result are different types and the enum a
 *  failure carries is never erased to a number.
 *
 *  This is NOT std::expected and swapping it for std::expected is not
 *  mechanical. The differences: errors are built through Unexpected rather
 *  than std::unexpected, value() has a precondition instead of throwing, and
 *  there is no state that holds neither a value nor an error as long as
 *  copying and moving T and E do not throw (an assignment destroys what is
 *  held before it builds the replacement).
 *
 *  Keep this header ASCII only.
 */
#pragma once

#include <cstdint>
#include <new>
#include <type_traits>
#include <utility>

#include "NativeToolkit/BuildStamp.h"

namespace NativeToolkit {

/**
 * @brief A failed operation: which case, plus the raw value the OS reported.
 * @tparam Code The feature's error enumeration.
 */
template <class Code>
struct Failure {
    Code     code{};           ///< The documented case.
    uint32_t systemCode = 0;   ///< GetLastError, an HRESULT or CommDlgExtendedError; 0 when there is none.
};

/**
 * @brief Wraps an error so that constructing a failed Result is explicit.
 * @details Mirrors the role of std::unexpected. Required even when T and E are
 *          the same type, which is why Result has no ambiguity there.
 */
template <class E>
struct Unexpected {
    E error;  ///< The error the failed Result will hold.
};
/// Lets Unexpected{error} deduce E from its argument.
template <class E> Unexpected(E) -> Unexpected<E>;

namespace detail {

/// Deletes the copy members when the alternatives cannot be copied, so that
/// Result<MoveOnly> reports as move only instead of failing when copied.
template <bool Copyable>
struct CopyControl {};

/// The case where an alternative cannot be copied: copying is deleted, moving is kept.
template <>
struct CopyControl<false> {
    CopyControl() = default;
    CopyControl(const CopyControl&) = delete;
    CopyControl& operator=(const CopyControl&) = delete;
    /// Moving is kept.
    CopyControl(CopyControl&&) = default;
    /// Moving is kept.
    CopyControl& operator=(CopyControl&&) = default;
};

}  // namespace detail

/**
 * @brief Either a value of type T or a failure of type E.
 * @details
 *  Copyable only when both T and E are; Result<Session> and Result<Manager>
 *  are therefore move only. Trivially destructible when both T and E are, so a
 *  Result of plain values costs nothing to destroy. value() and error() are
 *  unchecked: calling the wrong one is a precondition violation, asserted in
 *  debug builds, and never throws.
 */
template <class T, class E>
class Result : private detail::CopyControl<std::is_copy_constructible_v<T> && std::is_copy_constructible_v<E>> {
    static_assert(!std::is_reference_v<T>, "Result<T&> is not supported");

    static constexpr bool kTriviallyDestructible =
        std::is_trivially_destructible_v<T> && std::is_trivially_destructible_v<E>;

public:
    /// A Result that holds value.
    Result(T value) : hasValue_(true) { ::new (static_cast<void*>(&storage_.value)) T(std::move(value)); }
    /// A Result that holds the failure error carries.
    Result(Unexpected<E> error) : hasValue_(false) { ::new (static_cast<void*>(&storage_.error)) E(std::move(error.error)); }

    /// Copies the value or the failure. Only when both T and E can be copied.
    Result(const Result& other)
        requires (std::is_copy_constructible_v<T> && std::is_copy_constructible_v<E>)
        : hasValue_(other.hasValue_)
    {
        if (hasValue_) ::new (static_cast<void*>(&storage_.value)) T(other.storage_.value);
        else           ::new (static_cast<void*>(&storage_.error)) E(other.storage_.error);
    }
    /// Moves the value or the failure out of other.
    Result(Result&& other) noexcept(std::is_nothrow_move_constructible_v<T> && std::is_nothrow_move_constructible_v<E>)
        : hasValue_(other.hasValue_)
    {
        if (hasValue_) ::new (static_cast<void*>(&storage_.value)) T(std::move(other.storage_.value));
        else           ::new (static_cast<void*>(&storage_.error)) E(std::move(other.storage_.error));
    }
    /// Replaces what this holds with a copy of what other holds. Only when both T and E can be copied.
    Result& operator=(const Result& other)
        requires (std::is_copy_constructible_v<T> && std::is_copy_constructible_v<E>)
    {
        if (this != &other) { Destroy(); CopyFrom(other); }
        return *this;
    }
    /// Replaces what this holds with what is moved out of other.
    Result& operator=(Result&& other) noexcept(std::is_nothrow_move_constructible_v<T> && std::is_nothrow_move_constructible_v<E>)
    {
        if (this != &other) { Destroy(); MoveFrom(std::move(other)); }
        return *this;
    }

    ~Result() requires kTriviallyDestructible = default;
    ~Result() { Destroy(); }

    /// True when this holds a value; false when it holds a failure.
    bool     has_value() const noexcept { return hasValue_; }
    /// The same as has_value().
    explicit operator bool() const noexcept { return hasValue_; }

    /// The value. Requires has_value(); anything else is undefined, asserted
    /// in a debug build, and never throws.
    T&       value() & noexcept { return storage_.value; }
    /// @copydoc value()
    const T& value() const& noexcept { return storage_.value; }
    /// The value, moved out. Requires has_value().
    T&&      value() && noexcept { return std::move(storage_.value); }

    /// Returns the value when there is one, otherwise the fallback. Requires a copyable T.
    T value_or(T fallback) const&
        requires std::is_copy_constructible_v<T>
    { return hasValue_ ? storage_.value : std::move(fallback); }

    /// The failure. Requires !has_value(); anything else is undefined,
    /// asserted in a debug build, and never throws.
    E&       error() & noexcept { return storage_.error; }
    /// @copydoc error()
    const E& error() const& noexcept { return storage_.error; }
    /// The failure, moved out. Requires !has_value().
    E&&      error() && noexcept { return std::move(storage_.error); }

private:
    union Storage {
        Storage() {}
        ~Storage() requires kTriviallyDestructible = default;
        ~Storage() {}
        T value;
        E error;
    };

    void Destroy() noexcept
    {
        if constexpr (!kTriviallyDestructible) {
            if (hasValue_) storage_.value.~T();
            else           storage_.error.~E();
        }
    }
    void CopyFrom(const Result& other)
    {
        hasValue_ = other.hasValue_;
        if (hasValue_) ::new (static_cast<void*>(&storage_.value)) T(other.storage_.value);
        else           ::new (static_cast<void*>(&storage_.error)) E(other.storage_.error);
    }
    void MoveFrom(Result&& other)
    {
        hasValue_ = other.hasValue_;
        if (hasValue_) ::new (static_cast<void*>(&storage_.value)) T(std::move(other.storage_.value));
        else           ::new (static_cast<void*>(&storage_.error)) E(std::move(other.storage_.error));
    }

    Storage storage_;
    bool    hasValue_;
};

/// The same contract for operations that return no value.
template <class E>
class Result<void, E> {
public:
    /// A success.
    Result() noexcept : error_{}, hasValue_(true) {}
    /// A Result that holds the failure error carries.
    Result(Unexpected<E> error) : error_(std::move(error.error)), hasValue_(false) {}

    /// True when the operation succeeded.
    bool     has_value() const noexcept { return hasValue_; }
    /// The same as has_value().
    explicit operator bool() const noexcept { return hasValue_; }

    /// The failure. Requires !has_value().
    E&       error() & noexcept { return error_; }
    /// @copydoc error()
    const E& error() const& noexcept { return error_; }
    /// The failure, moved out. Requires !has_value().
    E&&      error() && noexcept { return std::move(error_); }

private:
    E    error_;
    bool hasValue_;
};

/// Errors of the Dialog feature. The values match NTK_DIALOG_ERROR_* of the C ABI, and a name has the
/// same number on Android, iOS, macOS and Windows.
enum class DialogError : uint32_t {
    None             = 0,  ///< Success.
    InvalidParameter = 1,  ///< A null argument, or a request the API cannot read.
    NotInitialized   = 2,  ///< Not returned today.
    NotSupported     = 3,  ///< Not returned today.
    Unknown          = 4,  ///< Anything else.
    OutOfMemory      = 5,  ///< Only the C ABI returns it today.
    Canceled         = 6,  ///< The user dismissed the dialog.
    /// Reserved: never returned. The 1.x C ABI's caller buffer was too small.
    BufferTooSmall [[deprecated("Never returned, and nothing replaces it: remove the comparison.")]] = 11,
    SystemError      = 12, ///< GetLastError, CommDlgExtendedError or a failed HRESULT; see systemCode.
};

/// Errors of the Notification feature. The values match NOTIFICATION_ERROR_* of NotificationCodes.h
/// and NTK_NOTIFICATION_ERROR_* of the C ABI, and a name has the same number on every OS.
enum class NotificationError : uint32_t {
    None             = 0,
    InvalidParameter = 1,  ///< A bad argument, such as a badge value below -6.
    NotInitialized   = 2,  ///< Used before Create, or after Close.
    NotSupported     = 3,  ///< Not available for this app type, or a second manager.
    Unknown          = 4,  ///< Not returned today.
    OutOfMemory      = 5,  ///< Only the C ABI returns it today.
    Disabled         = 21, ///< Notifications are off for this app or user.
    /// Reserved: never returned. The 1.x C ABI's JSON payload did not parse.
    InvalidPayload [[deprecated("Never returned, and nothing replaces it: remove the comparison.")]] = 22,
    ProgressNotFound = 23, ///< No notification to update, or a stale sequence number.
    HResultFailure   = 24, ///< Windows refused, or the registration, the shortcut or the runtime bootstrap failed; see systemCode.
    BadgeFailed      = 25, ///< Windows refused the badge; see systemCode.
};

/// Errors of the Clipboard feature. The values match CLIPBOARD_ERROR_* of ClipboardCodes.h
/// and NTK_CLIPBOARD_ERROR_* of the C ABI, and a name has the same number on every OS.
enum class ClipboardError : uint32_t {
    None                  = 0,
    InvalidParameter      = 1,  ///< Null or empty arguments, an embedded NUL, an unknown request id.
    NotInitialized        = 2,  ///< Used before Create, or after Close.
    NotSupported          = 3,  ///< No Windows equivalent, or a second session.
    Unknown               = 4,  ///< Anything else; the raw value is always logged.
    OutOfMemory           = 5,
    Canceled              = 27, ///< Cancelled, or drained by Close.
    Busy                  = 32, ///< OpenClipboard kept failing, or Close still has work in flight (a history request's WinRT work, or another thread's read or write).
    Empty                 = 33, ///< A read: the format is listed, but Windows gave no data for it.
    FormatUnavailable     = 34, ///< A read: the clipboard does not hold the format, also when it holds nothing.
    InvalidData           = 35, ///< A payload failed its structural checks.
    /// Reserved: never returned. The 1.x C ABI's caller buffer was too small.
    BufferTooSmall [[deprecated("Never returned, and nothing replaces it: remove the comparison.")]] = 36,
    AccessDenied          = 37,
    HistoryDisabled       = 38,
    ItemDeleted           = 39,
    MonitorRegisterFailed = 40, ///< A listener or event token could not be registered or revoked.
    PartialState          = 41, ///< A placement failed and the rollback failed too.
    WrongThread           = 42, ///< An owner-thread-only call from another thread.
    NotForeground         = 43, ///< This process is not in the foreground; reported through the callback.
    WrongApartment        = 44, ///< The calling thread is not an STA.
};

}  // namespace NativeToolkit

namespace NativeToolkit::Dialog {
/// The feature's error cases, reachable without leaving this namespace.
using ErrorCode = NativeToolkit::DialogError;
/// A failure of this feature: its case, and the raw value the OS reported.
using Error = Failure<DialogError>;
/// What an operation of this feature returns. Result<> is one with no value.
template <class T = void> using Result = NativeToolkit::Result<T, Error>;
}  // namespace NativeToolkit::Dialog

namespace NativeToolkit::Notification {
/// The feature's error cases, reachable without leaving this namespace.
using ErrorCode = NativeToolkit::NotificationError;
/// A failure of this feature: its case, and the raw value the OS reported.
using Error = Failure<NotificationError>;
/// What an operation of this feature returns. Result<> is one with no value.
template <class T = void> using Result = NativeToolkit::Result<T, Error>;
}  // namespace NativeToolkit::Notification

namespace NativeToolkit::Clipboard {
/// The feature's error cases, reachable without leaving this namespace.
using ErrorCode = NativeToolkit::ClipboardError;
/// A failure of this feature: its case, and the raw value the OS reported.
using Error = Failure<ClipboardError>;
/// What an operation of this feature returns. Result<> is one with no value.
template <class T = void> using Result = NativeToolkit::Result<T, Error>;
}  // namespace NativeToolkit::Clipboard
