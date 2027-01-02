#pragma once
// How every dialog function of the C ABI reports its result.

#include <cstdint>

#include "Common/Guard.h"
#include "Common/LastError.h"
#include "Dialog/DialogConvert.h"

namespace NativeToolkitC::Detail::Dialog {

inline ntk_dialog_error Succeed() noexcept
{
    SetLastSystemCode(0);
    return NTK_DIALOG_ERROR_NONE;
}

inline ntk_dialog_error Fail(ntk_dialog_error code, uint32_t systemCode = 0) noexcept
{
    SetLastSystemCode(systemCode);
    return code;
}

inline ntk_dialog_error Fail(const Api::Error& error) noexcept
{
    // The C values are the C++ enumeration's (checked by T-11).
    return Fail(static_cast<ntk_dialog_error>(error.code), error.systemCode);
}

/// Every function runs inside this: no exception leaves the C ABI.
template <class F>
ntk_dialog_error Run(F&& body) noexcept
{
    return Guarded<ntk_dialog_error>(NTK_DIALOG_ERROR_UNKNOWN, NTK_DIALOG_ERROR_OUT_OF_MEMORY,
                                     NTK_SYSTEM_CODE_E_OUTOFMEMORY, body);
}

}  // namespace NativeToolkitC::Detail::Dialog
