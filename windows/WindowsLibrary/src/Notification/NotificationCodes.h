/**
 * @file NotificationCodes.h
 * @brief The error values and the callback type the notification
 *        implementation uses internally.
 * @details
 *  They came from the header of the 1.x C ABI, which stage 5 of the
 *  windows-architecture topic removed together with that ABI (design 8.5).
 *  The values are the ones the C++ API's NotificationError and the 2.x C
 *  ABI's NTK_NOTIFICATION_ERROR_* carry, and every OS gives a name the
 *  same number (scripts/common/c_abi_error_numbers.json):
 *  scripts/windows/check_cpp_api_contract.py compares them one to one.
 *
 *  Not part of any public API.
 */
#pragma once

#define NOTIFICATION_SUCCESS                   0
#define NOTIFICATION_ERROR_INVALID_PARAMETER   1
#define NOTIFICATION_ERROR_NOT_INITIALIZED     2
#define NOTIFICATION_ERROR_NOT_SUPPORTED       3  // not available for this app type (e.g. unpackaged RemoveById/GetAll)
#define NOTIFICATION_ERROR_UNKNOWN             4
#define NOTIFICATION_ERROR_OUT_OF_MEMORY       5
#define NOTIFICATION_ERROR_DISABLED            21
#define NOTIFICATION_ERROR_INVALID_PAYLOAD     22  // reserved: no public API returns it (E-10)
#define NOTIFICATION_ERROR_PROGRESS_NOT_FOUND  23
#define NOTIFICATION_ERROR_HRESULT_FAILURE     24
#define NOTIFICATION_ERROR_BADGE_FAILED        25

/// How the manager hands an activation on: the arguments as JSON.
typedef void (*NotificationInvokedCallback)(const wchar_t* argsJson);
