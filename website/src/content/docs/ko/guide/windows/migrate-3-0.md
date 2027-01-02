---
title: "Windows 라이브러리를 3.0.0으로 마이그레이션"
sidebar:
  order: 3
translation:
  intro: "91fcec6c"
---

3.0.0에서는 에러 번호를 바꾸어 `NTK_<FEATURE>_ERROR_<NAME>`이 Windows, Android, iOS, macOS에서 같은 번호가 되도록 했습니다. 이름은 바뀌지 않습니다. 또한 Windows App SDK 2를 사용하게 되어 모든 앱에서 대응이 필요합니다([Windows App SDK 2](#windows-app-sdk-2) 참조). 3.0.0의 헤더와 라이브러리를 함께 사용해 앱을 다시 빌드해 주세요. 2.x 헤더로 빌드한 앱에 새 DLL만 함께 두거나, 서로 다른 버전의 헤더와 정적 라이브러리를 섞지 마세요. `ntk_version()`은 메이저 버전 3을 반환합니다.

<!-- id: error-numbers src: 1295dd72 -->
## 에러 번호

`NTK_CLIPBOARD_ERROR_BUSY`나 `Clipboard::ErrorCode::Busy`처럼 이름으로 비교하는 코드는 다시 빌드하기만 하면 됩니다. 번호 자체를 가진 코드는 수정해 주세요.

- 번호를 옮겨 적은 다른 언어의 바인딩(예: P/Invoke용 C# `enum`)
- 앱이 파일에 저장한 번호나 로그, 서버로 보내는 번호
- 숫자와의 비교(예: `error == 2`)

**이전 번호가 다른 의미가 되었을 수 있습니다.** Dialog의 2는 "취소"였지만 3.0.0에서는 "초기화되지 않음"입니다.

C ABI와 C++ 열거형은 같은 번호를 사용합니다. `NONE`은 모든 기능에서 그대로 0입니다. 다음 표에 없는 번호는 바뀌지 않았습니다.

<!-- id: dialog-error-numbers src: 45393a13 -->
### Dialog

| C ABI (`NTK_DIALOG_ERROR_`) | C++ (`Dialog::ErrorCode`) | 2.x | 3.0.0 |
|---|---|---|---|
| `NOT_INITIALIZED` | `NotInitialized` | — | 2 |
| `NOT_SUPPORTED` | `NotSupported` | — | 3 |
| `UNKNOWN` | `Unknown` | 5 | 4 |
| `OUT_OF_MEMORY` | `OutOfMemory` | — | 5 |
| `CANCELED` | `Canceled` | 2 | 6 |
| `BUFFER_TOO_SMALL` | `BufferTooSmall` | 3 | 11 |
| `SYSTEM_ERROR` | `SystemError` | 4 | 12 |

<!-- id: notification-error-numbers src: 7926d404 -->
### Notification

| C ABI (`NTK_NOTIFICATION_ERROR_`) | C++ (`Notification::ErrorCode`) | 2.x | 3.0.0 |
|---|---|---|---|
| `INVALID_PARAMETER` | `InvalidParameter` | 7 | 1 |
| `NOT_INITIALIZED` | `NotInitialized` | 1 | 2 |
| `NOT_SUPPORTED` | `NotSupported` | 8 | 3 |
| `UNKNOWN` | `Unknown` | — | 4 |
| `OUT_OF_MEMORY` | `OutOfMemory` | — | 5 |
| `DISABLED` | `Disabled` | 2 | 21 |
| `INVALID_PAYLOAD` | `InvalidPayload` | 3 | 22 |
| `PROGRESS_NOT_FOUND` | `ProgressNotFound` | 4 | 23 |
| `HRESULT_FAILURE` | `HResultFailure` | 5 | 24 |
| `BADGE_FAILED` | `BadgeFailed` | 6 | 25 |

<!-- id: clipboard-error-numbers src: 81362c4e -->
### Clipboard

| C ABI (`NTK_CLIPBOARD_ERROR_`) | C++ (`Clipboard::ErrorCode`) | 2.x | 3.0.0 |
|---|---|---|---|
| `NOT_SUPPORTED` | `NotSupported` | 16 | 3 |
| `UNKNOWN` | `Unknown` | 19 | 4 |
| `OUT_OF_MEMORY` | `OutOfMemory` | 8 | 5 |
| `CANCELED` | `Canceled` | 15 | 27 |
| `BUSY` | `Busy` | 3 | 32 |
| `EMPTY` | `Empty` | 4 | 33 |
| `FORMAT_UNAVAILABLE` | `FormatUnavailable` | 5 | 34 |
| `INVALID_DATA` | `InvalidData` | 6 | 35 |
| `BUFFER_TOO_SMALL` | `BufferTooSmall` | 7 | 36 |
| `ACCESS_DENIED` | `AccessDenied` | 9 | 37 |
| `HISTORY_DISABLED` | `HistoryDisabled` | 10 | 38 |
| `ITEM_DELETED` | `ItemDeleted` | 11 | 39 |
| `MONITOR_REGISTER_FAILED` | `MonitorRegisterFailed` | 12 | 40 |
| `PARTIAL_STATE` | `PartialState` | 13 | 41 |
| `WRONG_THREAD` | `WrongThread` | 14 | 42 |
| `NOT_FOREGROUND` | `NotForeground` | 17 | 43 |
| `WRONG_APARTMENT` | `WrongApartment` | 18 | 44 |

<!-- id: windows-app-sdk-2 src: e6cb8165 -->
## Windows App SDK 2

라이브러리는 이제 Windows App SDK 2.7.2를 사용합니다. 이전에 사용하던 1.7은 2026년 3월 18일에 Microsoft의 지원이 끝났습니다. 모든 앱에서 다음 변경이 필요합니다.

1. 프로젝트에서 `Microsoft.WindowsAppSDK` 1.7을 제거합니다. 라이브러리의 두 패키지는 이제 `Microsoft.WindowsAppSDK.Foundation`과 `Microsoft.WindowsAppSDK.Runtime`에 의존하며 NuGet이 함께 복원합니다. WinUI 3처럼 Windows App SDK의 다른 부분도 사용하는 앱은 `Microsoft.WindowsAppSDK` 2.7.2를 직접 추가해 주세요.
2. 알림을 사용하는 앱은 앱을 실행하는 PC에 Windows App Runtime 2.7.2 또는 그보다 새로운 2.x가 설치되어 있도록 합니다. 설치 프로그램은 Microsoft의 [Latest Windows App SDK downloads](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/downloads)에 있습니다.

패키지 식별자가 없는 앱에서는 다음 변경도 필요합니다.

1. 실행 파일 옆의 `Microsoft.WindowsAppRuntime.Bootstrap.dll`을 2.7.2의 것으로 교체합니다. 1.7의 DLL을 그대로 두면 런타임 2를 로드하지 못합니다. 에러는 `HResultFailure`(`NTK_NOTIFICATION_ERROR_HRESULT_FAILURE`)이고 시스템 코드는 `0x80670016`입니다.
2. 런타임 버전으로 `0x00020000`을 전달합니다.

```cpp
// 2.x
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00010007 });
// 3.0.0
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00020000 });
```

```c
/* 2.x */
ntk_notification_error error = ntk_notification_runtime_initialize(0x00010007u, &runtime);
/* 3.0.0 */
ntk_notification_error error = ntk_notification_runtime_initialize(0x00020000u, &runtime);
```

**런타임 1.7이 설치된 PC에서는 이전 버전을 전달해도 에러가 나지 않습니다.** 이 경우 앱은 보안 수정이 제공되지 않는 1.7로 실행됩니다. 1.7이 설치되지 않은 PC에서만 실패하므로 코드에서 `0x00010007`을 검색해 확인해 주세요.

<!-- id: deprecated-in-3-0-0 src: 019f69fc -->
## 사용 중단된 항목

`BUFFER_TOO_SMALL`(Dialog와 Clipboard)과 `INVALID_PAYLOAD`(Notification)는 C와 C++ 모두에서 사용 중단되었습니다. 라이브러리는 이 값을 반환하지 않으므로 비교하는 코드를 제거해 주세요. 이름은 이후의 메이저 버전에서 제거됩니다.

<!-- id: changed-behavior src: 6b5e43ab -->
## 동작이 바뀐 항목

| | 2.x | 3.0.0 |
|---|---|---|
| C ABI의 Dialog 함수에서 메모리가 부족할 때 | `NTK_DIALOG_ERROR_UNKNOWN` | `NTK_DIALOG_ERROR_OUT_OF_MEMORY` |
| C ABI의 Notification 함수에서 메모리가 부족할 때 | `NTK_NOTIFICATION_ERROR_HRESULT_FAILURE` | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` |
| Clipboard와 Notification의 실패에서 라이브러리에 Windows의 값이 없을 때의 `systemCode`와 `ntk_last_system_code()` | 에러 번호 자체 | 0. 시스템 코드가 아니라 에러를 확인해 주세요 |
| C ABI의 Clipboard 함수에서 메모리가 부족할 때의 `ntk_last_system_code()` | 8 | `NTK_SYSTEM_CODE_E_OUTOFMEMORY`(`0x8007000E`) |
| 라이브러리의 디버그용 줄 | 항상 디버거 출력에 기록합니다 | 환경 변수 `NATIVE_TOOLKIT_LOG`가 `debug`일 때만 기록합니다([디버그 로그](index.md#debug-log) 참조). 에러는 이전과 같이 기록합니다 |
| 디버그용 줄에 포함되는 알림 대화 상자의 본문과 알림의 문구 | 기록합니다 | 기록하지 않습니다 |
| 정적 라이브러리를 사용하는 앱에 있는 `DLog`나 `DFLog`라는 이름의 전역 함수 | 라이브러리의 함수와 충돌할 수 있습니다 | 충돌하지 않습니다 |
