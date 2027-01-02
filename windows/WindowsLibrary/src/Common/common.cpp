#include "pch.h"
#include "Common/CommonInternal.h"
#include <atomic>
#include <cstdarg>
#include <memory>
#include <string>

namespace
{
    std::atomic<void (*)(const wchar_t*)> g_sink{nullptr};

    // A line between a failed call and its GetLastError must not change what
    // that reads, and asking for the environment variable would.
    class KeepLastError
    {
    public:
        KeepLastError() noexcept : m_error(::GetLastError()) {}
        ~KeepLastError() { ::SetLastError(m_error); }
        KeepLastError(const KeepLastError&) = delete;
        KeepLastError& operator=(const KeepLastError&) = delete;

    private:
        DWORD m_error;
    };

    bool DebugLogIsOn() noexcept
    {
        wchar_t value[8]{};
        const DWORD length = ::GetEnvironmentVariableW(L"NATIVE_TOOLKIT_LOG", value, ARRAYSIZE(value));
        return length > 0 && length < ARRAYSIZE(value) && ::_wcsicmp(value, L"debug") == 0;
    }

    void Write(const wchar_t* tag, const wchar_t* message)
    {
        const std::wstring line = std::wstring(tag) + L" " + message + L"\n";
        if (const auto sink = g_sink.load()) sink(line.c_str());
        else ::OutputDebugStringW(line.c_str());
    }

    void WriteFormatted(const wchar_t* tag, const wchar_t* format, va_list args)
    {
        // Measured first: vswprintf_s asserts ("Buffer too small") rather than cut a long line.
        va_list measured;
        va_copy(measured, args);
        const int needed = _vscwprintf(format, measured);
        va_end(measured);
        if (needed < 0)
        {
            Write(tag, format);
            return;
        }

        const size_t size = static_cast<size_t>(needed) + 1;
        std::unique_ptr<wchar_t[]> buffer(new wchar_t[size]);
        vswprintf_s(buffer.get(), size, format, args);
        Write(tag, buffer.get());
    }

    // A line is written from noexcept functions and from catch blocks too, where an
    // exception would end the application. A line there is no memory for is dropped.
    template <class F>
    void WriteOrDrop(F&& write) noexcept
    {
        try { write(); }
        catch (...) {}
    }
}

namespace NativeToolkit::Logging
{

void DLog(const wchar_t* tag, const wchar_t* message) noexcept
{
    const KeepLastError keep;
    if (DebugLogIsOn()) WriteOrDrop([&] { Write(tag, message); });
}

void DFLog(const wchar_t* tag, const wchar_t* format, ...) noexcept
{
    const KeepLastError keep;
    if (!DebugLogIsOn()) return;
    va_list args;
    va_start(args, format);
    WriteOrDrop([&] { WriteFormatted(tag, format, args); });
    va_end(args);
}

void ELog(const wchar_t* tag, const wchar_t* message) noexcept
{
    const KeepLastError keep;
    WriteOrDrop([&] { Write(tag, message); });
}

void EFLog(const wchar_t* tag, const wchar_t* format, ...) noexcept
{
    const KeepLastError keep;
    va_list args;
    va_start(args, format);
    WriteOrDrop([&] { WriteFormatted(tag, format, args); });
    va_end(args);
}

void SetLogSinkForTest(void (*sink)(const wchar_t* line)) noexcept
{
    g_sink.store(sink);
}

}
