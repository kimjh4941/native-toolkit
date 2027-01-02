#pragma once
// How every notification function of the C ABI reports its result. Shared by
// the two source files of the feature.

#include <cstdint>

#include "Common/Guard.h"
#include "Common/LastError.h"
#include "Notification/NotificationConvert.h"

namespace NativeToolkitC::Detail::Notification {

inline ntk_notification_error Succeed() noexcept
{
    SetLastSystemCode(0);
    return NTK_NOTIFICATION_ERROR_NONE;
}

inline ntk_notification_error Fail(ntk_notification_error code, uint32_t systemCode = 0) noexcept
{
    SetLastSystemCode(systemCode);
    return code;
}

inline ntk_notification_error Fail(const Api::Error& error) noexcept
{
    // The C values are the C++ enumeration's (checked by T-11).
    return Fail(static_cast<ntk_notification_error>(error.code), error.systemCode);
}

inline ntk_notification_error Done(const Api::Result<void>& result) noexcept
{
    return result.has_value() ? Succeed() : Fail(result.error());
}

/// Every function runs inside this: no exception leaves the C ABI.
template <class F>
ntk_notification_error Run(F&& body) noexcept
{
    return Guarded<ntk_notification_error>(NTK_NOTIFICATION_ERROR_HRESULT_FAILURE,
                                           NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY,
                                           NTK_SYSTEM_CODE_E_OUTOFMEMORY, body);
}

}  // namespace NativeToolkitC::Detail::Notification
