---
title: "Clipboard 기능 (Windows)"
sidebar:
  label: "Clipboard 기능"
  order: 10
translation:
  intro: "b80b5da9"
---

Win32 클립보드와 WinRT 클립보드 히스토리입니다. Windows 11 이상이 필요합니다. Windows 라이브러리는 하나의 구현을 두 가지 공개 API로 제공하며, 샘플 앱은 C++ API를 사용합니다.

| API | 이름 | 헤더 | NuGet 패키지 |
|---|---|---|---|
| C++ API | `NativeToolkit::Clipboard` | `<NativeToolkit/Clipboard.h>` | `NativeToolkit` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `NativeToolkit.CApi` |

- 범위: 텍스트, HTML, 파일, 이미지, 사용자 정의 형식의 복사와 붙여넣기, 여러 형식 동시 쓰기, 내용 검사, 변경 감시, 지연 렌더링, 클립보드 히스토리입니다.

이 절의 스크린샷은 `WindowsLibraryExample`의 것입니다. 샘플의 클립보드 화면은 아래 절과 같은 순서로 작업을 배치하고 있습니다.

<p align="center">
    <img src="/images/windows/clipboard/Example_WindowsClipboardManager.webp" alt="Example_WindowsClipboardManager" width="800" />
</p>

<!-- id: setup src: 87191268 -->
## 설정

```cpp
#include <NativeToolkit/Clipboard.h>

namespace Clipboard = NativeToolkit::Clipboard;
```

<!-- id: the-owner-sta-thread src: 80b38d40 -->
### 소유자 STA 스레드

`Clipboard::Session::Create`를 호출한 스레드가 세션의 소유자가 되며, 두 가지 의무를 집니다.

1. 세션이 살아 있는 동안 메시지 루프를 계속 돌려야 합니다. 런타임에 확인할 수 없으므로 오류가 아니라 호출하는 쪽과의 약속입니다.
2. 이미 STA(단일 스레드 아파트먼트)여야 합니다(`CoInitializeEx`에 `COINIT_APARTMENTTHREADED`, 또는 `winrt::init_apartment(winrt::apartment_type::single_threaded)`). 이쪽은 **확인합니다**. MTA이거나 초기화되지 않은 스레드에서는 `ErrorCode::WrongApartment`가 되고 세션은 만들어지지 않습니다.

아파트먼트의 초기화와 해제는 툴킷이 하지 않습니다. 호스트의 몫입니다.

클립보드는 프로세스마다 하나이므로 두 번째 `Create`는 실패합니다. 소유 스레드에서는 `ErrorCode::NotSupported`, 다른 스레드에서는 `ErrorCode::WrongThread`입니다.

프로세스 전체 상태를 다루는 작업은 소유 스레드 전용이며, 다른 스레드에서는 `ErrorCode::WrongThread`가 됩니다: `SetHistoryHandlers`, `Close`, `ReserveDeferred`, `RecoverDeferredState`입니다. 모든 핸들러는 소유 스레드에서 호출됩니다.

핸들러 안에서 세션을 파기하지 마시고, `Close`와 `SetHistoryHandlers`도 호출하지 마세요. 세션에 건네는 핸들러가 세션을 캡처하는 것도 순환이 되므로 피해 주세요.

<!-- id: synchronous-and-asynchronous-operations src: 3d11b619 -->
### 동기와 비동기 작업

| 형식 | 결과 | 대상 |
|---|---|---|
| 동기 | 반환 전에 `Clipboard::Result<T>` | 복사, 붙여넣기, 검사 전부 |
| 비동기 요청 | `Clipboard::Result<RequestId>`. 핸들러는 정확히 한 번 | 히스토리 작업 5가지 |

접수된 요청은 `RequestId`를 반환하고, 그 핸들러는 소유 스레드에서 정확히 한 번 호출됩니다. 접수되지 않으면 실패가 반환되고 핸들러는 호출되지 않습니다.

값에는 타입이 있습니다. 읽기는 `std::wstring`이나 `std::vector<std::byte>`를 그대로 반환하므로 크기를 묻는 호출도, 버퍼 관리도 없습니다.

<!-- id: setup-write-options src: ae0c0f54 -->
### 쓰기 옵션

모든 복사 작업은 `Clipboard::WriteOptions`를 받습니다. Windows가 내용을 어디까지 퍼뜨려도 되는지를 지정합니다. 두 항목 모두 기본값은 허용입니다.

| 항목 | 효과 |
|---|---|
| 아무것도 설정하지 않음 | 제한하지 않습니다 |
| `excludeFromHistory` | 클립보드 히스토리(Win+V)에 남기지 않습니다 |
| `excludeFromRoaming` | 다른 기기로 동기화하지 않습니다 |
| 둘 다 | C ABI가 SENSITIVE라고 부르는 상태입니다 |

이 옵션은 히스토리와 동기화에만 영향을 줍니다. 어느 옵션으로 쓴 내용이든 Ctrl+V로는 평소대로 붙여넣어집니다. 마커 설정은 최선 노력이 아닙니다. 실패하면 쓰기 전체가 되돌려집니다.

<!-- id: init-lifecycle src: 8e76b754 -->
## 초기화 / 라이프사이클

<!-- id: create-the-session src: e930a1f3 -->
### 세션 생성

```cpp
#include <optional>

// 이동 전용이며, 생성한 화면보다 오래 삽니다.
std::optional<Clipboard::Session> g_session;

void OnClipboardChanged()
{
    // 이 세션이 아닌 다른 쪽이 클립보드에 썼습니다.
    // 소유 스레드에서 호출되며, 원인이 된 호출 안에서는 호출되지 않습니다.
}

Clipboard::SessionOptions options;
// 비워 두면 리스너 등록 자체를 하지 않습니다.
options.onClipboardChanged = &OnClipboardChanged;

auto created = Clipboard::Session::Create(options);
if (created.has_value())
{
    g_session.emplace(std::move(created).value());
}
else
{
    // WrongApartment: 호출한 스레드가 초기화된 STA가 아닙니다.
    const Clipboard::ErrorCode code = created.error().code;
}
```

<!-- id: history-event-handlers src: 56fd8a86 -->
### 히스토리 이벤트 핸들러

소유 스레드 전용입니다. 기본 생성한 `HistoryHandlers`를 전달하면 모든 등록이 해제됩니다. `onHistoryChanged`는 항목이 추가될 때 호출되며, 삭제나 전체 지우기에서는 호출되지 않습니다.

```cpp
Clipboard::HistoryHandlers handlers;
handlers.onHistoryChanged = &OnHistoryChanged;                  // void()
handlers.onHistoryEnabledChanged = &OnHistoryEnabledChanged;    // void(bool)
handlers.onRoamingEnabledChanged = &OnRoamingEnabledChanged;    // void(bool)

const auto result = g_session->SetHistoryHandlers(std::move(handlers));
// 실패하면 이전 핸들러가 그대로 남습니다.
```

<!-- id: close src: 1d469687 -->
### 종료 처리

소유 스레드 전용입니다. 닫는 일은 호출하는 쪽의 책임입니다. `Close`는 끝내지 못한 이유를 반환하므로, 받은 쪽에서 다시 시도해 주세요. `WrongThread` 이외의 실패에서는 세션이 열린 채로 남으며, 이후 시도에서 해소될 수 있습니다. 소유 스레드의 메시지 루프에서(예: 매 프레임) 성공할 때까지 `Close`를 호출해 주세요.

처리 중인 요청은 취소되고, 그 완료는 `Close` 안에서 전달됩니다. 취소된 기록 요청이 시작한 처리는 취소로 멈추지 않습니다. 그 WinRT 처리가 끝날 때까지 `Close`는 `Busy`를 반환하며, 처리는 소유 스레드가 메시지를 처리하는 동안에만 끝납니다. 메시지를 처리하지 않고 다시 시도만 하면 계속 `Busy`입니다.

```cpp
const auto closed = g_session->Close();
if (closed.has_value())
{
    g_session.reset();
}
else
{
    // 아직 닫히지 않았습니다: Busy(기록 요청의 WinRT 처리나 다른 스레드의
    // 읽기·쓰기가 남아 있음), Canceled, PartialState, MonitorRegisterFailed.
    // 메시지 처리를 계속하고 Close를 다시 호출합니다.
}
```

닫기에 성공하지 못한 채 파기하면 세션은 **포기**됩니다. 윈도우, 리스너, 처리 중인 요청이 프로세스 종료까지 남고, 이후 `Create`는 계속 실패하며 되돌릴 방법이 없습니다.

<!-- id: canclose src: 105e33d1 -->
### 파기 가능 여부 확인

두 번의 `Close` 사이에서, 시작된 종료 처리에 기다릴 것이 남아 있지 않은지를 알려 줍니다. 아직 닫기 시작하지 않은 열린 세션은 false, 닫힌 세션은 true를 반환합니다. 따라서 처음 `Close`를 호출할지 판단하는 데에는 쓸 수 없습니다.

```cpp
const bool canClose = !g_session.has_value() || g_session->CanClose();
```

<!-- id: copy src: cafa95ca -->
## 복사

<!-- id: copy-plain-text src: 01fc80e1 -->
### 일반 텍스트 복사

```cpp
const auto result = g_session->CopyText(L"Hello from native-toolkit", Clipboard::WriteOptions{});
```

<!-- id: copy-plain-text-empty src: 5f4bd065 -->
### 빈 문자열 복사

빈 문자열은 올바른 값이며 오류가 아닙니다.

```cpp
const auto result = g_session->CopyText(L"", Clipboard::WriteOptions{});
```

<!-- id: copy-html src: b1381e98 -->
### HTML 복사

CF_HTML 헤더는 라이브러리 안에서 만듭니다. 두 번째 인수는 함께 쓰는 일반 텍스트 대체본입니다.

```cpp
const auto result = g_session->CopyHtml(
    L"<b>Hello</b> from native-toolkit",   // HTML 조각
    L"Hello from native-toolkit",          // 일반 텍스트 대체본
    Clipboard::WriteOptions{});
```

<!-- id: copy-files src: 3cfc412f -->
### 파일 복사

각 경로는 전체 경로이며, 목록을 비울 수 없습니다.

```cpp
const std::vector<std::wstring> paths{ firstFilePath, secondFilePath };
const auto result = g_session->CopyFiles(paths, Clipboard::WriteOptions{});
```

<!-- id: copy-image src: 46a7b07c -->
### 이미지 복사

바이트열은 패킹된 DIB(`BITMAPINFOHEADER`, 있다면 컬러 테이블, 픽셀)입니다. 헤더는 라이브러리가 검사합니다.

```cpp
const std::vector<std::byte> dib = BuildSampleDib();  // 8x8, 32bpp, BI_RGB
const auto result = g_session->CopyDib(dib, Clipboard::WriteOptions{});
```

<!-- id: copy-custom-format src: 049c4730 -->
### 사용자 정의 형식 복사

표준 형식 이름이 아니면 Windows에 등록됩니다.

```cpp
const std::vector<std::byte> blob = ToBytes("native-toolkit-sample-payload");
const auto result = g_session->CopyCustom(L"NativeToolkitSample", blob, Clipboard::WriteOptions{});
```

<!-- id: copy-multiple-formats src: 5eb13fd7 -->
### 여러 형식 동시 복사

한 번의 쓰기로 여러 형식을 배치합니다. 한 항목은 텍스트, HTML, 바이트열 중 하나이며 섞이지 않습니다. 배치 순서는 받는 앱이 보는 정보이므로 가장 풍부한 형식을 앞에 둡니다.

```cpp
const std::vector<Clipboard::FormatPayload> items{
    Clipboard::HtmlPayload{ L"HTML Format", L"<b>Hello</b> from native-toolkit" },
    Clipboard::TextPayload{ L"CF_UNICODETEXT", L"Hello from native-toolkit" },
    Clipboard::BytesPayload{ L"CF_DIB", BuildSampleDib() },
};
const auto result = g_session->CopyMultiple(items, Clipboard::WriteOptions{});
```

형식 이름이 중복되거나 형식에 맞지 않는 값을 담은 항목이 있으면 `ErrorCode::InvalidParameter`가 되고 아무것도 쓰이지 않습니다.

<!-- id: write-options src: 5613302e -->
## 쓰기 옵션

```cpp
// 두 가지 제외를 동시에 지정합니다. C ABI가 SENSITIVE라고 부르는 상태입니다.
const Clipboard::WriteOptions sensitive{ true, true };
const auto result = g_session->CopyText(L"Sensitive sample value", sensitive);

// 하나씩 지정할 수도 있습니다.
const Clipboard::WriteOptions excludeHistory{ true, false };
const Clipboard::WriteOptions excludeRoaming{ false, true };
```

<!-- id: paste src: 0d0ac038 -->
## 붙여넣기

<!-- id: paste-plain-text src: 81949cf7 -->
### 일반 텍스트 붙여넣기

```cpp
const auto text = g_session->PasteText();
if (text.has_value())
{
    const std::wstring& value = text.value();
}
else if (text.error().code == Clipboard::ErrorCode::FormatUnavailable)
{
    // 클립보드에 텍스트가 없습니다.
}
```

<!-- id: paste-html src: 72f85462 -->
### HTML 붙여넣기

CF_HTML 헤더를 제거한 조각을 반환합니다.

```cpp
const auto html = g_session->PasteHtml();
```

<!-- id: paste-files src: eb49b97a -->
### 파일 붙여넣기

```cpp
const auto files = g_session->PasteFiles();
if (files.has_value())
{
    for (const std::wstring& path : files.value())
    {
        // 받은 파일 한 건입니다.
    }
}
```

<!-- id: paste-image src: 0d183167 -->
### 이미지 붙여넣기

클립보드에 있는 패킹된 DIB를 그대로 반환합니다.

```cpp
const auto pasted = g_session->PasteDib();
if (pasted.has_value())
{
    const std::vector<std::byte>& dib = pasted.value();
}
```

<!-- id: paste-custom-format src: 7bb741cd -->
### 사용자 정의 형식 붙여넣기

```cpp
const auto pasted = g_session->PasteCustom(L"NativeToolkitSample");
```

<!-- id: inspect-clear src: b26fd448 -->
## 검사 / 지우기

<!-- id: has-format src: 09f1c676 -->
### 형식 존재 여부

```cpp
const auto present = g_session->HasFormat(L"CF_UNICODETEXT");
const bool yes = present.has_value() && present.value();
```

<!-- id: get-clipboard-formats src: 099d0ae9 -->
### 형식 목록 가져오기

지금 클립보드에 있는 형식을 이름으로 반환합니다.

```cpp
const auto formats = g_session->GetFormats();
```

<!-- id: get-preferred-format src: 5c9ddb85 -->
### 우선 형식 가져오기

Windows가 가장 먼저 건네줄 형식입니다. 빈 문자열은 후보가 없다는 뜻입니다.

```cpp
const auto name = g_session->GetPreferredFormat();
```

<!-- id: clear-clipboard src: 7a2c6a22 -->
### 클립보드 지우기

```cpp
const auto result = g_session->Clear();
```

<!-- id: deferred-rendering src: 8f33c8dd -->
## 지연 렌더링

바이트열을 준비하지 않은 채 형식만 제시하고, 다른 앱이 붙여넣을 때 비로소 제공자에게 요청합니다.

<!-- id: reserve-deferred-formats src: 306c9c48 -->
### 형식 예약

소유 스레드 전용입니다. 제공자는 소유 스레드에서, 데이터를 모으는 메시지 안에서 호출됩니다. 그래서 세 가지 제약이 있습니다. 클립보드 작업을 전혀 호출할 수 없고, 블로킹해서는 안 되며, 세션을 캡처해서도 안 됩니다.

```cpp
Clipboard::Result<std::vector<std::byte>> RenderDeferredFormat(std::wstring_view formatName)
{
    const auto it = g_deferredPayloads.find(std::wstring(formatName));
    if (it == g_deferredPayloads.end())
    {
        return NativeToolkit::Unexpected{ Clipboard::Error{ Clipboard::ErrorCode::FormatUnavailable } };
    }
    return it->second;   // 형식을 제시한 시점에 확정한 바이트열입니다.
}

const std::vector<std::wstring> formats{ L"HTML Format", L"CF_UNICODETEXT" };
const auto result = g_session->ReserveDeferred(formats, &RenderDeferredFormat);
```

실패를 반환하거나 예외를 던지면 그 형식은 빈 값으로 전달됩니다. 그 시점에 상대 앱은 붙여넣는 중이어서 보고할 상대가 없기 때문입니다. 둘 다 로그에는 남습니다.

<!-- id: recover-deferred-state src: e7ce1278 -->
### 부분 상태 복구

소유 스레드 전용입니다. `ErrorCode::PartialState` 이후에 반쯤 배치된 예약을 정리합니다.

```cpp
const auto result = g_session->RecoverDeferredState();
```

<!-- id: history src: c7ff17ec -->
## 히스토리

히스토리 작업 5가지는 비동기입니다. `RequestId`를 반환하고 핸들러를 소유 스레드에서 정확히 한 번 호출합니다. `ErrorCode::HistoryDisabled`는 Windows 설정에서 히스토리가 꺼져 있다는 뜻입니다.

<!-- id: get-history-availability src: 49ed46f9 -->
### 히스토리 사용 가능 여부

```cpp
const auto accepted = g_session->GetHistoryAvailability(
    [](Clipboard::RequestId id, Clipboard::Result<Clipboard::HistoryAvailability> result)
    {
        if (result.has_value())
        {
            const bool historyEnabled = result.value().historyEnabled;
            const bool roamingEnabled = result.value().roamingEnabled;
        }
    });
```

<!-- id: get-clipboard-history src: 289943da -->
### 히스토리 목록 가져오기

```cpp
const auto accepted = g_session->GetHistory(
    [](Clipboard::RequestId id, Clipboard::Result<std::vector<Clipboard::HistoryItem>> result)
    {
        if (!result.has_value()) return;
        for (const Clipboard::HistoryItem& item : result.value())
        {
            const std::wstring& id = item.id;                    // 복원, 삭제에 사용합니다
            const std::optional<std::wstring>& text = item.text;  // 텍스트가 없는 항목에서는 비어 있습니다
            const std::vector<std::wstring>& types = item.contentTypes;
            const int64_t ticks = item.timestampTicks;
        }
    });
```

<!-- id: restore-history-item src: e62d543a -->
### 히스토리 항목 복원

항목을 클립보드에 되돌립니다. id는 `GetHistory`에서 얻은 값입니다.

완료가 성공이라는 것은 셸이 요청을 받아들였다는 뜻이며, 클립보드가 그 항목이 되었음을 보장하지는 않습니다. 대체할 대상의 내용이 `excludeFromHistory`(`sensitive`가 이를 포함합니다)로 쓰여 있었다면 Windows는 성공을 반환한 채 클립보드를 바꾸지 않으며, 거절했음을 알리는 상태도 반환하지 않습니다. 확실히 해야 한다면 클립보드를 다시 읽거나, 호출 전후로 `GetClipboardSequenceNumber`를 비교해 주세요.

```cpp
const auto accepted = g_session->RestoreHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

<!-- id: delete-history-item src: 8acdbef6 -->
### 히스토리 항목 삭제

`ErrorCode::ItemDeleted`는 그 항목이 이미 없다는 뜻입니다.

```cpp
const auto accepted = g_session->DeleteHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

<!-- id: clear-unpinned-history src: e852887c -->
### 고정되지 않은 히스토리 지우기

사용자가 고정하지 않은 항목을 모두 삭제합니다.

```cpp
const auto accepted = g_session->ClearUnpinnedHistory(
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

<!-- id: cancel-request src: 87fd3485 -->
### 요청 취소

완료되지 않은 요청을 취소합니다. 핸들러는 `ErrorCode::Canceled`로 한 번 호출됩니다.

```cpp
if (accepted.has_value())
{
    const auto result = g_session->CancelRequest(accepted.value());
}
```

<!-- id: error-handling src: 440be1cc -->
## 에러 처리

동기 작업은 반환된 `Result`로, 비동기 요청은 핸들러가 받는 `Result`로 보고합니다. `Clipboard::Error`는 구분과 OS의 원래 값인 `systemCode`를 가집니다. 라이브러리에 OS의 값이 없으면 `systemCode`는 0입니다.

```cpp
const auto result = g_session->CopyText(text, Clipboard::WriteOptions{});
if (!result.has_value())
{
    const Clipboard::ErrorCode code = result.error().code;
    const uint32_t systemCode = result.error().systemCode;
}
```

`Clipboard::ErrorCode`(`NativeToolkit::ClipboardError`)입니다. 같은 숫자가 C ABI의 `NTK_CLIPBOARD_ERROR_*`입니다.

| 코드 | 이름 | 발생하는 경우 |
|---|---|---|
| 0 | `None` | 성공 |
| 1 | `InvalidParameter` | 잘못된 인수, 빈 파일 목록, 여러 형식 항목의 중복 또는 불일치, `CF_BITMAP` |
| 2 | `NotInitialized` | `Create` 전 또는 `Close` 후에 사용했습니다 |
| 3 | `Busy` | 클립보드를 열지 못했거나 `Close` 작업이 아직 남아 있습니다(기록 요청의 WinRT 처리나 다른 스레드의 읽기·쓰기) |
| 4 | `Empty` | 형식은 있지만 데이터가 비어 있습니다 |
| 5 | `FormatUnavailable` | 요청한 형식이 클립보드에 없습니다 |
| 6 | `InvalidData` | 구조 검사에 실패했습니다(잘못된 DIB 등) |
| 7 | `BufferTooSmall` | 예약된 값으로 반환되지 않습니다. 1.x C ABI에서 호출자의 버퍼가 작았을 때의 값입니다 |
| 8 | `OutOfMemory` | 할당에 실패했습니다 |
| 9 | `AccessDenied` | 시스템이 작업을 거부했습니다 |
| 10 | `HistoryDisabled` | Windows 설정에서 클립보드 히스토리가 꺼져 있습니다 |
| 11 | `ItemDeleted` | 해당 히스토리 항목이 이미 없습니다 |
| 12 | `MonitorRegisterFailed` | 리스너나 이벤트 토큰을 등록 또는 해제하지 못했습니다 |
| 13 | `PartialState` | 배치에 실패했고 롤백도 실패했습니다. `RecoverDeferredState`를 호출해 주세요 |
| 14 | `WrongThread` | 소유 스레드 전용 작업을 다른 스레드에서 호출했습니다 |
| 15 | `Canceled` | 취소되었거나 `Close`로 정리되었습니다 |
| 16 | `NotSupported` | Windows에 대응하는 기능이 없거나 두 번째 세션입니다 |
| 17 | `NotForeground` | 이 프로세스가 포그라운드가 아닙니다. 콜백으로 보고됩니다 |
| 18 | `WrongApartment` | 호출한 스레드가 STA가 아닙니다 |
| 19 | `Unknown` | 그 밖의 경우 |

<!-- id: c-abi src: ff5f454a -->
## C ABI

- C에서, 그리고 C DLL을 호출할 수 있는 언어에서 같은 클립보드를 사용하기 위한 API입니다.
- 세션은 핸들입니다. 메시지 루프를 도는 STA 스레드에서 `ntk_clipboard_session_create`를 호출하고, 같은 스레드에서 `ntk_clipboard_session_close`를 호출한 뒤 `ntk_clipboard_session_free`합니다.
- `ntk_clipboard_reserve_deferred`는 `user_data`와 `release`를 받습니다. `release`는 호출 결과와 무관하게 반드시 한 번 호출되며, 바인딩이 할당한 것을 여기서 해제합니다. 세션 옵션과 히스토리 핸들러는 `user_data`만 가지며 세션과 같은 기간 동안 유지됩니다.
- 읽기는 핸들로 반환됩니다. `ntk_string`, `ntk_bytes`, `ntk_string_list`가 있으며 각각 대응하는 `_free`로 해제합니다. 핸들에서 꺼낸 포인터는 그 핸들을 해제할 때까지 유효합니다.
- 쓰기 플래그는 `NTK_CLIPBOARD_WRITE_DEFAULT`, `_EXCLUDE_HISTORY`, `_EXCLUDE_ROAMING`, `_SENSITIVE`(두 가지 제외)입니다.

<!-- id: the-session-its-listeners-and-closing src: b32bbb23 -->
### 세션, 리스너, 종료

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_clipboard_changed(void* user_data)
{
    /* 소유 스레드에서 호출되며, 원인이 된 호출 안에서는 호출되지 않습니다.
       이 세션이 직접 한 쓰기는 통지되지 않습니다. */
    (void)user_data;
}

static void NTK_CALL on_history_changed(void* user_data)         { (void)user_data; }
static void NTK_CALL on_history_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }
static void NTK_CALL on_roaming_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }

/* 호출하는 스레드는 STA여야 하고 메시지 루프를 돌려야 합니다. */
ntk_clipboard_session_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_clipboard_changed = &on_clipboard_changed;   /* NULL이면 리스너 없음 */
options.user_data = NULL;

ntk_clipboard_session* session = NULL;
ntk_clipboard_error error = ntk_clipboard_session_create(&options, &session);
if (error != NTK_CLIPBOARD_ERROR_NONE) {
    return;   /* STA가 아닌 스레드라면 WRONG_APARTMENT입니다 */
}

/* 히스토리 이벤트입니다. 소유 스레드 전용이며, 0으로 채운 구조체를 전달하면
   세 가지 등록이 모두 해제됩니다. */
ntk_clipboard_history_handlers handlers;
memset(&handlers, 0, sizeof(handlers));
handlers.struct_size = (uint32_t)sizeof(handlers);
handlers.on_history_changed = &on_history_changed;
handlers.on_history_enabled_changed = &on_history_enabled;
handlers.on_roaming_enabled_changed = &on_roaming_enabled;
handlers.user_data = NULL;
error = ntk_clipboard_set_history_handlers(session, &handlers);

/* 닫는 일은 호출하는 쪽의 책임이며 실패할 수 있습니다. 소유 스레드의
   메시지 루프에서(예: 매 프레임) 성공할 때까지 close를 호출합니다.
   WRONG_THREAD 이외의 실패에서는 열린 채로 남으며, 나중에 해소될 수 있습니다. */
error = ntk_clipboard_session_close(session);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_session_free(session);
    session = NULL;
} else if (error != NTK_CLIPBOARD_ERROR_WRONG_THREAD) {
    /* 아직 닫히지 않았습니다(기록 요청의 WinRT 처리나 다른 스레드의
       읽기·쓰기가 남아 있으면 BUSY). 메시지를 처리한 뒤 close를 다시 호출합니다.
       can_close는 기다릴 것이 남아 있는지 알려 줍니다. */
    int32_t nothing_left = ntk_clipboard_session_can_close(session);
    (void)nothing_left;
}
```

<!-- id: writing src: db9c1348 -->
### 쓰기

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* 텍스트입니다. 빈 문자열도 올바른 값입니다. */
ntk_clipboard_error error =
    ntk_clipboard_copy_text(session, "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* SENSITIVE: 히스토리에 남기지 않고 다른 기기로도 동기화하지 않습니다. */
error = ntk_clipboard_copy_text(session, "Sensitive sample value", NTK_CLIPBOARD_WRITE_SENSITIVE);

/* HTML입니다. CF_HTML 헤더는 라이브러리 안에서 만듭니다. 두 번째 문자열은
   함께 쓰는 일반 텍스트 대체본입니다. */
error = ntk_clipboard_copy_html(session, "<b>Hello</b> from native-toolkit",
                                "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* 파일입니다. 각 경로는 전체 경로이며 목록을 비울 수 없습니다. */
const char* paths[2];
paths[0] = "C:\\temp\\native-toolkit-1.txt";
paths[1] = "C:\\temp\\native-toolkit-2.txt";
error = ntk_clipboard_copy_files(session, paths, 2, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 이미지입니다. 패킹된 DIB이며 헤더는 검사합니다. */
error = ntk_clipboard_copy_dib(session, dib_bytes, dib_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 사용자 정의 형식입니다. 표준 이름이 아니면 Windows에 등록됩니다. */
error = ntk_clipboard_copy_custom(session, "NativeToolkitSample",
                                  payload_bytes, payload_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 한 번의 쓰기로 여러 형식을 배치합니다. 목록을 만든 뒤 복사합니다.
   배치 순서는 받는 앱이 보므로 가장 풍부한 형식을 앞에 둡니다. */
ntk_clipboard_items* items = NULL;
if (ntk_clipboard_items_create(&items) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_items_add_html(items, "HTML Format", "<b>Hello</b> from native-toolkit");
    ntk_clipboard_items_add_text(items, "CF_UNICODETEXT", "Hello from native-toolkit");
    ntk_clipboard_items_add_bytes(items, "CF_DIB", dib_bytes, dib_size);
    error = ntk_clipboard_copy_multiple(session, items, NTK_CLIPBOARD_WRITE_DEFAULT);
    ntk_clipboard_items_free(items);
}

/* 클립보드를 비웁니다. */
error = ntk_clipboard_clear(session);
```

<!-- id: reading-and-inspecting src: cf823350 -->
### 읽기와 검사

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* 텍스트와 HTML은 ntk_string으로 반환됩니다. */
ntk_string* text = NULL;
ntk_clipboard_error error = ntk_clipboard_paste_text(session, &text);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    const char* utf8 = ntk_string_data(text);   /* ntk_string_free 전까지 유효 */
    size_t size = ntk_string_size(text);
    (void)utf8; (void)size;
    ntk_string_free(text);
} else if (error == NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE) {
    /* 클립보드에 텍스트가 없습니다. */
}

ntk_string* html = NULL;
if (ntk_clipboard_paste_html(session, &html) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_free(html);   /* CF_HTML 헤더를 제거한 조각입니다 */
}

/* 파일은 목록으로 반환됩니다. */
ntk_string_list* files = NULL;
if (ntk_clipboard_paste_files(session, &files) == NTK_CLIPBOARD_ERROR_NONE) {
    size_t count = ntk_string_list_count(files);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* path = ntk_string_list_at(files, i, NULL);
        (void)path;
    }
    ntk_string_list_free(files);
}

/* 이미지와 사용자 정의 형식은 바이트열로 반환됩니다. */
ntk_bytes* dib = NULL;
if (ntk_clipboard_paste_dib(session, &dib) == NTK_CLIPBOARD_ERROR_NONE) {
    const uint8_t* data = ntk_bytes_data(dib);
    size_t size = ntk_bytes_size(dib);
    (void)data; (void)size;
    ntk_bytes_free(dib);
}

ntk_bytes* custom = NULL;
if (ntk_clipboard_paste_custom(session, "NativeToolkitSample", &custom) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_bytes_free(custom);
}

/* 클립보드 내용 검사입니다. 특정 형식의 유무, 형식 목록, 우선 형식. */
int32_t present = 0;
error = ntk_clipboard_has_format(session, "CF_UNICODETEXT", &present);

ntk_string_list* formats = NULL;
if (ntk_clipboard_get_formats(session, &formats) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_list_free(formats);
}

ntk_string* preferred = NULL;
if (ntk_clipboard_get_preferred_format(session, &preferred) == NTK_CLIPBOARD_ERROR_NONE) {
    /* 빈 문자열은 후보가 없다는 뜻입니다. */
    ntk_string_free(preferred);
}
```

<!-- id: c-abi-deferred-rendering src: 940411d5 -->
### 지연 렌더링

소유 스레드 전용입니다. 제공자는 소유 스레드에서, 데이터를 모으는 메시지 안에서 호출됩니다. 클립보드 함수를 전혀 호출할 수 없고 블로킹해서도 안 되며, 바이트열은 `ntk_clipboard_render_target_set`으로 한 번만 전달합니다.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static ntk_clipboard_error NTK_CALL render(void* user_data, const char* format_name,
                                           ntk_clipboard_render_target* target)
{
    const uint8_t* bytes = NULL;
    size_t size = 0;
    if (!lookup_payload(user_data, format_name, &bytes, &size)) {
        return NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE;   /* 빈 값으로 전달됩니다 */
    }
    return ntk_clipboard_render_target_set(target, bytes, size);
}

static void NTK_CALL release_payloads(void* user_data)
{
    /* 정확히 한 번 호출됩니다. 예약이 끝날 때(다음 예약, 쓰기, 지우기, 다른
       프로그램이 클립보드를 비웠을 때, 복구, close 성공, free)와, 호출이
       실패했을 때는 반환 전에 호출됩니다. */
    (void)user_data;
}

const char* formats[2];
formats[0] = "HTML Format";
formats[1] = "CF_UNICODETEXT";

ntk_clipboard_error error =
    ntk_clipboard_reserve_deferred(session, formats, 2, &render, payloads, &release_payloads);

/* PARTIAL_STATE 이후에는 실패한 예약이 남긴 것을 정리합니다. */
if (error == NTK_CLIPBOARD_ERROR_PARTIAL_STATE) {
    error = ntk_clipboard_recover_deferred_state(session);
}
```

<!-- id: clipboard-history src: d41fcd97 -->
### 클립보드 히스토리

다섯 가지 모두 비동기입니다. 호출은 요청이 접수되었는지를 반환하고, 완료는 나중에 소유 스레드에서 정확히 한 번 전달되며, 시작한 호출 안에서는 호출되지 않습니다. `NTK_CLIPBOARD_ERROR_HISTORY_DISABLED`는 사용자가 히스토리를 꺼 두었다는 뜻입니다.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_availability(void* user_data, uint32_t request_id,
                                     ntk_clipboard_error error, uint32_t system_code,
                                     int32_t history_enabled, int32_t roaming_enabled)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        (void)history_enabled; (void)roaming_enabled;
    }
}

static void NTK_CALL on_history(void* user_data, uint32_t request_id,
                                ntk_clipboard_error error, uint32_t system_code,
                                const ntk_clipboard_history* history)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;   /* 실패일 때는 history가 NULL입니다 */
    }
    /* 이 호출 동안만 유효합니다. */
    size_t count = ntk_clipboard_history_count(history);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* id = ntk_clipboard_history_item_id(history, i, NULL);
        const char* text = ntk_clipboard_history_item_text(history, i, NULL);  /* 없는 항목은 NULL */
        int64_t when = ntk_clipboard_history_item_timestamp_unix_ms(history, i);
        size_t types = ntk_clipboard_history_item_content_type_count(history, i);
        size_t t;
        for (t = 0; t < types; ++t) {
            const char* type = ntk_clipboard_history_item_content_type_at(history, i, t, NULL);
            (void)type;
        }
        (void)id; (void)text; (void)when;
    }
}

static void NTK_CALL on_done(void* user_data, uint32_t request_id,
                             ntk_clipboard_error error, uint32_t system_code)
{
    /* 취소되었거나 close로 정리되었을 때는 CANCELED입니다. */
    (void)user_data; (void)request_id; (void)error; (void)system_code;
}

uint32_t request = 0;
ntk_clipboard_error error =
    ntk_clipboard_get_history_availability(session, &on_availability, NULL, &request);

error = ntk_clipboard_get_history(session, &on_history, NULL, &request);

/* item_id는 ntk_clipboard_history_item_id의 값을 콜백 안에서 복사해 둔
   것입니다. */
error = ntk_clipboard_restore_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_delete_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_clear_unpinned_history(session, &on_done, NULL, &request);

/* 완료되지 않은 요청을 취소합니다. 완료는 CANCELED로 한 번 호출됩니다. */
error = ntk_clipboard_cancel_request(session, request);
```

| C++ API | C ABI |
|---|---|
| `Session::Create` | `ntk_clipboard_session_create` |
| `Session::Close` / 소멸자 | `ntk_clipboard_session_close` / `ntk_clipboard_session_free` |
| `Session::CanClose` | `ntk_clipboard_session_can_close` |
| `Session::SetHistoryHandlers` | `ntk_clipboard_set_history_handlers` |
| `CopyText` / `CopyHtml` / `CopyFiles` / `CopyDib` / `CopyCustom` | `ntk_clipboard_copy_text` / `_copy_html` / `_copy_files` / `_copy_dib` / `_copy_custom` |
| `CopyMultiple`과 `FormatPayload` | `ntk_clipboard_items_create`와 `_add_text` / `_add_html` / `_add_bytes`, 그리고 `ntk_clipboard_copy_multiple` |
| `PasteText` / `PasteHtml` / `PasteFiles` / `PasteDib` / `PasteCustom` | `ntk_clipboard_paste_text` / `_paste_html` / `_paste_files` / `_paste_dib` / `_paste_custom` |
| `HasFormat` / `GetFormats` / `GetPreferredFormat` / `Clear` | `ntk_clipboard_has_format` / `_get_formats` / `_get_preferred_format` / `_clear` |
| `ReserveDeferred` / `RecoverDeferredState` | `ntk_clipboard_reserve_deferred`(`ntk_clipboard_render_target_set`과 함께) / `_recover_deferred_state` |
| `GetHistory` / `RestoreHistoryItem` / `DeleteHistoryItem` / `ClearUnpinnedHistory` / `GetHistoryAvailability` | `ntk_clipboard_get_history` / `_restore_history_item` / `_delete_history_item` / `_clear_unpinned_history` / `_get_history_availability` |
| `HistoryItem` | `ntk_clipboard_history_count` / `_item_id` / `_item_text` / `_item_content_type_at` / `_item_timestamp_unix_ms` |
| `CancelRequest` | `ntk_clipboard_cancel_request` |
| `WriteOptions` | `flags` 인수: `NTK_CLIPBOARD_WRITE_DEFAULT` / `_EXCLUDE_HISTORY` / `_EXCLUDE_ROAMING` / `_SENSITIVE` |
