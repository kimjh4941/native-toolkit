#pragma once
#include "NativeToolkit/BuildStamp.h"

// The library's internal helpers. They were exported by the 1.x C ABI
// through common.h, which stage 5 removed (design E-6, 8.5); they are
// ordinary C++ functions of the core now.

// Writes a debug log line: [tag] message.
void DLog(const wchar_t* tag, const wchar_t* message);

// Writes a formatted debug log line; the buffer fits the text.
void DFLog(const wchar_t* tag, const wchar_t* format, ...);
