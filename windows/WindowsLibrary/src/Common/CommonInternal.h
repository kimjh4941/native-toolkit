#pragma once
#include "NativeToolkit/BuildStamp.h"

// The library's internal helpers. They were exported by the 1.x C ABI
// through common.h, which stage 5 removed (design E-6, 8.5); they are
// ordinary C++ functions of the core now.

// The log goes to the debugger output, as "TAG message". No line carries what
// the user typed or copied, or what a notification says: see "Logs" in
// agent-rules/coding-rules/windows.md.
//
// The namespace is for the linker: an application often has a DLog of its own,
// and the static library must neither clash with it nor be taken over by it.

namespace NativeToolkit::Logging {

// An ordinary line. Written only when the environment variable
// NATIVE_TOOLKIT_LOG is "debug"; otherwise no text is built.
void DLog(const wchar_t* tag, const wchar_t* message);
void DFLog(const wchar_t* tag, const wchar_t* format, ...);

// An error or a warning. Always written.
void ELog(const wchar_t* tag, const wchar_t* message);
void EFLog(const wchar_t* tag, const wchar_t* format, ...);

// Sends every line to sink instead of the debugger output; nullptr puts it back.
void SetLogSinkForTest(void (*sink)(const wchar_t* line)) noexcept;

}

using NativeToolkit::Logging::DLog;
using NativeToolkit::Logging::DFLog;
using NativeToolkit::Logging::ELog;
using NativeToolkit::Logging::EFLog;
