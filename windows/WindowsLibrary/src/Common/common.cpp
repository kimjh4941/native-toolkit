#include "pch.h"
#include "Common/CommonInternal.h"
#include <memory>
#include <string>

void DLog(const wchar_t* tag, const wchar_t* message)
{
    std::wstring wtag(tag);
    std::wstring out = wtag + L" " + message + L"\n";
    OutputDebugStringW(out.c_str());
}

// Formatted debug log output (default, auto-sized buffer).
void DFLog(const wchar_t* tag, const wchar_t* format, ...)
{
    va_list args;
    // Compute the required length so long messages (e.g. full JSON payloads)
    // are not truncated. vswprintf_s asserts ("Buffer too small") on overflow,
    // so the buffer must be sized to fit the formatted output.
    va_start(args, format);
    int needed = _vscwprintf(format, args);
    va_end(args);
    if (needed < 0)
    {
        DLog(tag, format);
        return;
    }

    std::unique_ptr<wchar_t[]> buf(new wchar_t[needed + 1]);
    va_start(args, format);
    vswprintf_s(buf.get(), needed + 1, format, args);
    va_end(args);
    DLog(tag, buf.get());
}
