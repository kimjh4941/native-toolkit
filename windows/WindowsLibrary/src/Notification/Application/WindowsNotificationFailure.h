#pragma once

#include <Windows.h>

#include "Notification/NotificationCodes.h"

/**
 * @file WindowsNotificationFailure.h
 * @brief How the manager and its backends report a failure together with the HRESULT behind it.
 * @details
 *  A failure travels up as a DWORD of NotificationCodes.h, which has no room for what the OS said. That
 *  value is kept per thread: every operation reports on the thread it was called on, also when the work
 *  ran on another one (the exception comes back through the future). The C++ API clears it before an
 *  operation and reads it after a failure.
 */
namespace NativeToolkit::Notification::Detail {

inline thread_local HRESULT t_failureHResult = S_OK;

/// Reports error, with the HRESULT the OS gave. S_OK says that it gave none.
inline void ReportFailure(DWORD* pError, DWORD error, HRESULT hr) noexcept
{
    t_failureHResult = hr;
    if (pError) *pError = error;
}

/// What an operation starts from: no error, and no HRESULT left over from an earlier one.
inline DWORD StartOperation() noexcept
{
    t_failureHResult = S_OK;
    return NOTIFICATION_SUCCESS;
}

/// The system code of a failed operation: the HRESULT for the errors that stand for a refusal of the
/// OS, and 0 for every other error and when there is none.
inline uint32_t SystemCodeOf(DWORD error) noexcept
{
    const bool refusedByTheOs = error == NOTIFICATION_ERROR_HRESULT_FAILURE || error == NOTIFICATION_ERROR_BADGE_FAILED;
    return refusedByTheOs && FAILED(t_failureHResult) ? static_cast<uint32_t>(t_failureHResult) : 0u;
}

}  // namespace NativeToolkit::Notification::Detail
