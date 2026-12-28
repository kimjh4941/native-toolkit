---
title: "Windows 라이브러리를 3.0.0으로 마이그레이션"
sidebar:
  order: 3
translation:
  intro: "8db8a373"
---

3.0.0에서는 에러 번호를 바꾸어 `NTK_<FEATURE>_ERROR_<NAME>`이 Windows, Android, iOS, macOS에서 같은 번호가 되도록 했습니다. 이름은 바뀌지 않습니다. 3.0.0의 헤더와 라이브러리를 함께 사용해 앱을 다시 빌드해 주세요. 2.x 헤더로 빌드한 앱에 새 DLL만 함께 두거나, 서로 다른 버전의 헤더와 정적 라이브러리를 섞지 마세요. `ntk_version()`은 메이저 버전 3을 반환합니다.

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

<!-- id: deprecated-in-3-0-0 src: 019f69fc -->
## 사용 중단된 항목

`BUFFER_TOO_SMALL`(Dialog와 Clipboard)과 `INVALID_PAYLOAD`(Notification)는 C와 C++ 모두에서 사용 중단되었습니다. 라이브러리는 이 값을 반환하지 않으므로 비교하는 코드를 제거해 주세요. 이름은 이후의 메이저 버전에서 제거됩니다.

<!-- id: changed-behavior src: cdd15bb9 -->
## 동작이 바뀐 항목

| | 2.x | 3.0.0 |
|---|---|---|
| C ABI의 Dialog 함수에서 메모리가 부족할 때 | `NTK_DIALOG_ERROR_UNKNOWN` | `NTK_DIALOG_ERROR_OUT_OF_MEMORY` |
| C ABI의 Notification 함수에서 메모리가 부족할 때 | `NTK_NOTIFICATION_ERROR_HRESULT_FAILURE` | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` |
| 라이브러리의 디버그용 줄 | 항상 디버거 출력에 기록합니다 | 환경 변수 `NATIVE_TOOLKIT_LOG`가 `debug`일 때만 기록합니다. 에러는 이전과 같이 기록합니다 |
