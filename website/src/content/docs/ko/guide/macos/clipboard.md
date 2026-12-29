---
title: "Clipboard 기능 (macOS)"
sidebar:
  label: "Clipboard 기능"
  order: 10
translation:
  intro: "c97a063b"
---

macOS 15.0 이상의 시스템 페이스트보드(`NSPasteboard`)입니다. macOS 라이브러리는 하나의 구현을 두 가지 공개 API로 제공하며, 샘플 앱은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | XCFramework |
|---|---|---|---|
| Swift API | `MacClipboardManager` | `import MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_clipboard_*` | `<MacLibraryCApi/NativeToolkitC/Clipboard.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`. `mac-native-toolkit-{{lib.macos}}.xcframework`와 함께 사용합니다 |

- 최소 배포 타깃: macOS 15.0
- Xcode: Swift API를 사용해 빌드하려면 26.3 이상
- 지원 범위: 복사와 추가, 읽기와 스냅샷, 이름 있는 페이스트보드와 고유 페이스트보드, 어느 스레드에서든 `RequestBox`로 취소할 수 있는 패턴 감지(macOS 15.4 이상), 여러 수신자를 둘 수 있는 변경 감시, 배치만 하면 바로 쓸 수 있는 붙여넣기 버튼(Swift API만)입니다.
- 다른 기능과 앱 전체에서 바뀌는 점: [macOS 라이브러리를 2.0.0으로 마이그레이션](migrate-2-0.md)

<!-- id: changes-from-1x src: 8bb50559 -->
## 1.x에서 바뀐 점

모듈 이름은 `MacLibrary` 그대로이며, 1.x의 클립보드 작업은 이름과 인수가 바뀌지 않습니다. 바뀌는 점은 다음과 같습니다.

| 1.x | 2.0.0 |
|---|---|
| 버전 1.3.0의 라이브러리 XCFramework | `mac-native-toolkit-{{lib.macos}}.xcframework`. Swift 6 언어 모드로 빌드되어 있습니다 |
| `ClipboardCallbackResult`, `ClipboardVoidCallback`, `startObserving`의 `onEvent`, `makePasteButton`의 `onPaste` | 같은 이름 그대로이며 `@Sendable`이 되었습니다. Swift 6 언어 모드에서는 `Sendable`이 아닌 값을 캡처하는 클로저는 더 이상 컴파일되지 않습니다 |
| `ClipboardLog`와 `Log` | 제거되었습니다. 라이브러리는 `os.Logger`로 로그를 남깁니다 |
| 별도 XCFramework인 Unity 브리지 | 배포하지 않습니다. C, C++, Objective-C와 다른 언어는 [C ABI](#c-abi)를 사용합니다 |
| `startObserving(scope:interval:onEvent:)`가 변경의 유일한 수신자였습니다 | 새 `changes` 허브의 등록 하나를 관리합니다. `changes.add`로 수신자를 더 등록할 수 있습니다([여러 수신자(changes)](#several-receivers-changes) 참조) |
| 감지를 취소할 수 없었습니다 | `detectPatterns`, `detectValues`, `detectMetadata`가 `RequestBox`를 받으며, `cancelLoad(_:)`로 어느 스레드에서든 감지 하나를 취소할 수 있습니다([감지 하나 취소(RequestBox)](#cancel-a-detection-requestbox) 참조) |

<!-- id: macclipboardmanager src: 94cdb3e3 -->
## MacClipboardManager

`MacClipboardManager`는 클립보드의 진입점이며, 일반적인 용도에는 인스턴스 `MacClipboardManager.shared`를 사용합니다. 아래 예제는 샘플 앱과 마찬가지로 `os.Logger`로 로그를 남깁니다.

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ClipboardSampleView")

let manager = MacClipboardManager.shared
```

<p align="center">
    <img src="/images/macos/clipboard/Example_MacClipboardManager_Overview.webp" alt="Example_MacClipboardManager_Overview" width="400" />
</p>

이 절의 스크린샷은 `MacLibraryExample`의 것입니다. 이 앱의 Clipboard 화면은 아래 절과 같은 순서로 작업을 묶어 두었습니다.

<!-- id: threading src: 6c76ef16 -->
### 스레드

| 멤버 | 스레드 |
|---|---|
| `shared`와 모든 작업 | 메인 액터. SwiftUI와 AppKit 코드는 이미 메인 액터에서 실행됩니다. 다른 컨텍스트에서는 `await MainActor.run { ... }`을 사용해 주세요 |
| `cancelLoad(_:)` | 어느 스레드에서든 호출할 수 있으며 메인 스레드를 기다리지 않습니다. 메인 액터에서 `shared`를 한 번 읽고, 그 참조를 보관해 두었다가 다른 곳에서 호출해 주세요 |
| 콜백 방식의 완료 | 메인 액터에서 정확히 한 번 |
| `startObserving`의 `onEvent`, `changes`의 핸들러, 붙여넣기 버튼의 `onPaste` | 메인 액터 |
| 붙여넣기 버튼 뷰의 해제 | 메인 스레드. 해제한 뒤에는 `onPaste`가 호출되지 않습니다 |

macOS가 앱의 붙여넣기를 허용할지 사용자에게 묻는 동안에도 메인 스레드는 계속 동작합니다. 다른 완료는 도착하며, 묻게 만든 작업은 사용자가 응답한 뒤에 완료됩니다.

<!-- id: two-calling-styles src: aa1836df -->
### 두 가지 호출 방식

페이스트보드에 접근하는 모든 작업에는 두 가지 형태가 있습니다.

- `async throws`(Swift에서 호출할 때 권장): 타입이 있는 값을 반환하며, 실패하면 `ClipboardError`를 throw합니다.
- 콜백 `onResult`: 같은 값 또는 `ClipboardError`를 담은, 타입이 있는 `Result` 하나를 보고합니다. 이른 실패의 경우에도 메인 액터에서 정확히 한 번 실행됩니다. 실행되는 시점은 호출이 반환되기 전입니다. 단, 감지(`detectPatterns`, `detectValues`, `detectMetadata`)의 콜백 형태는 `RequestBox`를 받아 나중에 보고하며, 호출 안에서 보고하는 일은 없습니다.

`(isSuccess, value?, errorCode, errorMessage?)`를 보고하는 1.x의 콜백 형태(`completion`)는 2.1.0부터 사용 중단되었습니다. 계속 동작하지만 이후의 메이저 버전에서 제거됩니다.

```swift
// async throws(Swift에서 호출할 때 권장)
Task {
    do {
        let ownership = try await MacClipboardManager.shared.copy(content, scope: scope)
        logger.info("changeCount=\(ownership.changeCount)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}

// 콜백(동등)
MacClipboardManager.shared.copy(content, scope: scope) { result in
    switch result {
    case .success(let ownership):
        logger.info("changeCount=\(ownership.changeCount)")
    case .failure(let error):
        logger.error("errorCode=\(error.errorCode)")
    }
}
```

`accessBehavior`, `startObserving`, `stopObserving`, `checkForegroundChange`, `makePasteButton`, `cancelLoad`, `changes` 허브는 바로 완료되므로 동기 형태 하나만 있습니다.

아래 예제는 샘플 앱과 마찬가지로 `async throws` 방식을 사용합니다. SwiftUI `Button`의 액션은 동기이므로 각 호출을 `Task { ... }`로 감쌉니다. `scope`는 샘플 화면에서 선택한 페이스트보드입니다([스코프](#scope) 참조).

<!-- id: content-is-a-dictionary-of-type-identifiers-and-bytes src: cafd25fa -->
### 콘텐츠는 타입 식별자와 바이트의 딕셔너리입니다

`ClipboardContent`는 순서가 있는 항목 목록을 담고, 각 항목은 Uniform Type Identifier에서 그 바이트로의 딕셔너리를 담습니다. 편의용 `.plainText` 케이스는 없습니다. 작성한 그대로가 페이스트보드에 실립니다.

```swift
let content = ClipboardContent(items: [
    ClipboardItemData(representations: [
        "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
    ])
])
```

타입 식별자는 시스템이 선언하고 있는지가 아니라 형식으로 검사합니다. `com.mycompany.myformat`도 쓰고 읽을 수 있습니다. 붙여넣기 버튼은 예외입니다([붙여넣기 컨트롤](#paste-control) 참조).

<!-- id: defaults src: 40528873 -->
### 기본값

| 설정 | 기본값 |
|---|---|
| `scope` | `.general`(시스템 페이스트보드) |
| `copy`의 `options` | `ClipboardCopyOptions.default`. 즉 `localOnly: true`입니다 |
| 감시의 `interval` | `MacClipboardManager.defaultObservationInterval`(0.5초). 0보다 크고 60 이하여야 합니다 |
| 붙여넣기 버튼의 `timeout` | 15초 |
| 크기 상한(`ClipboardLimits.default`) | 10 MiB를 넘는 표현은 로그에 기록됩니다. 100 MiB를 넘는 표현, 또는 합계가 200 MiB를 넘는 콘텐츠는 1506으로 실패합니다. 다른 상한은 `MacClipboardManager(limits:)`에 넘겨 주세요 |

크기 상한은 잠정값입니다. 실제 하드웨어에서 측정한 값이 아닙니다.

<!-- id: privacy-what-macos-may-ask src: 68b84751 -->
### 개인정보 보호: macOS가 묻는 것

macOS 15.4부터는 다른 앱이 일반 페이스트보드에 넣은 내용을 읽으면 macOS가 붙여넣기를 허용할지 사용자에게 물을 수 있습니다. 작업별 동작은 다음과 같습니다.

| 작업 | 내용을 읽는가 | 사용자에게 물을 수 있는가 | 사용자가 거부한 경우 | 취소 가능 여부 |
|---|---|---|---|---|
| `detectPatterns` | 아니요 | 아니요 | - | 예, `RequestBox`로 |
| `detectMetadata` | 아니요 | 아니요 | -(묻지 않고 1514로 실패할 수 있습니다. [메타데이터 감지](#detect-metadata) 참조) | 예, `RequestBox`로 |
| `detectValues` | 예 | 예 | `detectionDenied`(1514)를 throw합니다 | 예, `RequestBox`로 |
| `read`, `readData` | 예 | 예 | 에러가 되지 않습니다. 페이스트보드가 비어 있는 것으로 읽힙니다 | 아니요 |
| `snapshot` | 아니요. 공지된 타입을 나열할 뿐 페이로드는 가져오지 않습니다 | 측정하지 않았습니다(macOS가 그래도 사용자에게 접근을 알릴 수 있습니다) | 측정하지 않았습니다 | 아니요 |
| `accessBehavior` | 아니요 | 아니요 | - | - |
| `copy`, `append`, `clear` | - | 아니요 | - | - |

- 내용을 읽지 않는다고 해서 사용자에게 알려지지 않는다는 보장은 아닙니다. macOS는 어떤 읽기든 사용자에게 알릴 수 있습니다.
- 거부된 `read`나 `readData`는 빈 페이스트보드와 구별할 수 없습니다.
- 이름 있는 페이스트보드와 고유 페이스트보드에서 사용자에게 물을 수 있는지는 측정하지 않았습니다.

<!-- id: setup src: 96339f4c -->
## 설정

1. `mac-native-toolkit-{{lib.macos}}.xcframework`를 **Embed & Sign**으로 앱 타깃에 추가합니다(절차는 [지원 플랫폼: macOS](index.md#supported-platform-macos-arm64-x86-64)에 있습니다).
2. 클립보드를 사용하는 곳에서 라이브러리를 임포트합니다.

```swift
import MacLibrary
```

초기화와 entitlement는 필요하지 않습니다.

<!-- id: scope src: 5dddfa3f -->
## 스코프

스코프는 `.general`, `.named(String)`, `.unique(String)` 중 하나입니다. 일반 페이스트보드는 항상 존재합니다. 이름 있는 페이스트보드와 고유 페이스트보드는 만들어야 하며, **앱이 종료되어도 해제되지 않습니다**. 페이스트보드 서버에 남아 있기 때문입니다. `removePasteboard(_:)`로 해제하고, 이름 있는 페이스트보드에는 기밀 데이터를 절대 두지 마세요.

<!-- id: create-named-pasteboard src: 457c94f2 -->
### 이름 있는 페이스트보드 생성

`createPasteboard`는 페이스트보드를 만들거나 **같은 이름이 이미 있으면 그것을 가져오므로**, 같은 이름으로 두 번 요청하면 내용이 그대로인 같은 페이스트보드가 반환됩니다.

```swift
Task {
    let scope = try await MacClipboardManager.shared.createPasteboard(.named("nt-sample"))
}
```

<!-- id: create-unique-pasteboard src: cc63a820 -->
### 고유 페이스트보드 생성

고유 페이스트보드에는 매번 시스템이 새 이름을 붙이며, `createPasteboard`가 반환한 스코프는 삭제할 때까지 그 페이스트보드를 가리킵니다. 다른 고유 페이스트보드를 만들어도 처음 것은 바뀌지 않습니다. 샘플 앱은 스코프를 한 번에 하나만 유지하므로, 새로 만들기 전에 이전 페이스트보드를 삭제합니다. 더 이상 필요 없는 페이스트보드는 삭제해 주세요.

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(previous)
    let scope = try await MacClipboardManager.shared.createPasteboard(.unique)
}
```

<!-- id: remove-current-pasteboard src: 6a2be9bb -->
### 현재 페이스트보드 삭제

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(scope)
}
```

<!-- id: remove-general-error-1508 src: e4c6fec0 -->
### general 삭제(에러 1508)

일반 페이스트보드와 그 밖의 표준 페이스트보드는 해제할 수 없습니다.

```swift
Task {
    do {
        try await MacClipboardManager.shared.removePasteboard(.general)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1508
    }
}
```

<!-- id: create-empty-named-pasteboard-error-1505 src: f97cbe51 -->
### 빈 이름으로 페이스트보드 생성(에러 1505)

빈 이름은 거부됩니다.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.createPasteboard(.named(""))
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1505
    }
}
```

<!-- id: copy src: 5ef9595c -->
## 복사

`copy`는 페이스트보드의 소유권을 가져와 내용을 바꾸고, 나중에 `append`에 필요한 `PasteboardOwnership`(스코프와 쓰기 후의 변경 횟수)을 반환합니다.

<!-- id: copy-text src: 022303cc -->
### 텍스트 복사

```swift
Task {
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
            ])
        ]),
        scope: scope
    )
    logger.info("changeCount=\(ownership.changeCount)")
}
```

<!-- id: copy-url src: 465daebb -->
### URL 복사

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.url": Data("https://www.apple.com".utf8)
            ])
        ]),
        scope: scope
    )
}
```

<!-- id: copy-image src: b136d78f -->
### 이미지 복사

`pngData`는 PNG 이미지의 바이트입니다. 샘플 앱은 8 x 8 크기의 색 견본을 그립니다.

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.png": pngData])
        ]),
        scope: scope
    )
}
```

<!-- id: copy-multiple-items src: e6ad5fe3 -->
### 여러 항목 복사

모든 항목이 페이스트보드에 실립니다. **받는 앱이 그중 어느 것을 사용할지는 그 앱이 정합니다.** 예를 들어 TextEdit는 모두 붙여넣습니다.

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("first".utf8)]),
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("second".utf8)]),
        ]),
        scope: scope
    )
}
```

<!-- id: copy-multiple-representations src: cbf1f7b5 -->
### 여러 표현 복사

같은 내용을 두 번 담은 항목 하나입니다. 한 형식을 읽지 못하는 앱도 다른 형식을 찾을 수 있습니다.

```swift
Task {
    let text = "Copied from MacLibraryExample."
    let rtf = "{\\rtf1\\ansi \(text)}"
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data(text.utf8),
                "public.rtf": Data(rtf.utf8),
            ])
        ]),
        scope: scope
    )
}
```

<!-- id: copy-partial-paste-content src: c69df7fe -->
### 부분 붙여넣기 콘텐츠 복사

항목 두 개 중 하나는 샘플의 붙여넣기 버튼이 받지 않는 타입입니다. [붙여넣기 컨트롤](#paste-control)을 위해 페이스트보드를 준비하는 것으로, 버튼은 부분 실패가 아니라 항목 하나를 받습니다.

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)]),
            ClipboardItemData(representations: ["com.example.unaccepted": Data("opaque".utf8)]),
        ]),
        scope: scope
    )
}
```

<!-- id: copy-empty-error-1501 src: 7154e17d -->
### 빈 콘텐츠 복사(에러 1501)

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(ClipboardContent(items: []), scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1501
    }
}
```

<!-- id: copy-empty-representations-error-1502 src: f3f37b36 -->
### 표현이 없는 항목 복사(에러 1502)

표현이 없는 항목은 거부됩니다.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(
            ClipboardContent(items: [ClipboardItemData(representations: [:])]),
            scope: scope
        )
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1502
    }
}
```

<!-- id: copy-options src: 8a24b1f9 -->
## 복사 옵션

`ClipboardCopyOptions(localOnly:)`는 내용을 유니버설 클립보드로 사용자의 다른 기기에 제공할지를 정합니다.

<!-- id: localonly-defaults-to-true src: 11a992d9 -->
### localOnly의 기본값은 true입니다

**요청하지 않는 한, 복사한 내용은 다른 기기에 제공되지 않습니다.** `ClipboardCopyOptions.default`는 `localOnly: true`이며, 옵션을 넘기지 않으면 `copy`가 이를 사용합니다. 내용을 다른 기기로 보내려면 `localOnly: false`를 넘겨 주세요. 샘플 앱에서는 토글이 이 값을 설정합니다.

```swift
Task {
    let options = ClipboardCopyOptions(localOnly: false)   // 다른 기기에 제공
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
            ])
        ]),
        options: options,
        scope: scope
    )
    logger.info("localOnly=\(options.localOnly), changeCount=\(ownership.changeCount)")
}
```

2026-09-03에 Handoff로 macOS 26.3과 iOS 18.7.2 사이에서 측정했습니다. `localOnly: false`이면 약 1초 만에 연결된 기기에 내용이 도착했고, `localOnly: true`이면 도착하지 않았으며 상대 기기는 자신의 클립보드를 유지했습니다. 이는 한 쌍의 기기에서 얻은 결과이므로, 모든 기기와 OS에 대한 보장이 아니라 그 조합에 대한 근거로 받아들여 주세요.

<!-- id: append src: 96bf785a -->
## 추가

`append`는 **소유권이 가리키는 페이스트보드에** 항목을 추가합니다. 스코프를 따로 받지 않습니다. 소유권이 스코프를 담고 있습니다.

<!-- id: copy-then-append src: e5ab88a0 -->
### 복사한 뒤 추가

```swift
Task {
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)])
        ]),
        scope: scope
    )
    let appended = try await MacClipboardManager.shared.append(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("appended".utf8)])
        ]),
        ownership: ownership
    )
    logger.info("changeCount=\(appended.changeCount)")
}
```

`append`도 소유권을 반환합니다. 샘플 앱의 AppendWithLastOwnership 버튼처럼 이를 다음 `append`에 넘겨 주세요.

<!-- id: append-keeps-the-privacy-of-what-it-appends-to src: 27bfdc18 -->
### 추가는 추가 대상의 개인정보 설정을 이어받습니다

`append`는 옵션을 받지 않습니다. `localOnly: true`로 복사한 내용에 추가해도 페이스트보드가 다시 공개되지는 않습니다. 원래 내용도, 추가한 항목도 다른 기기에 도착하지 않습니다. 2026-09-03에 위와 같은 기기 조합에서 측정했습니다.

<!-- id: append-with-lost-ownership-error-1511 src: 4fbb5947 -->
### 소유권을 잃은 상태에서 추가(에러 1511)

자신의 앱이든 다른 애플리케이션이든 다른 무언가가 페이스트보드에 쓰는 순간 소유권을 잃습니다. `append`는 먼저 변경 횟수를 비교하고, 쓰지 않은 채 throw합니다. 샘플 앱은 두 번 복사한 뒤 첫 번째 소유권으로 추가합니다.

```swift
Task {
    let stale = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("first".utf8)])]),
        scope: scope
    )
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("second".utf8)])]),
        scope: scope
    )
    do {
        _ = try await MacClipboardManager.shared.append(
            ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("late".utf8)])]),
            ownership: stale
        )
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1511
    }
}
```

페이스트보드를 가져간 것이 자신의 앱이든 다른 애플리케이션이든 에러는 같습니다. 라이브러리는 누가 가져갔는지가 아니라 소유권이 더 이상 유효하지 않다는 것을 보고합니다. 다른 앱이 쓴 뒤에 `append`가 조용히 성공하는 일은 없습니다.

<!-- id: read-inspect src: cbaa9c6c -->
## 읽기 / 확인

<!-- id: read src: 9ac9fa51 -->
### 읽기

`read`는 모든 항목과 그 모든 표현, 그리고 변경 횟수를 반환합니다.

```swift
Task {
    let result = try await MacClipboardManager.shared.read(scope: scope)
    for (index, item) in result.items.enumerated() {
        logger.info("item \(index): \(item.totalBytes) bytes, \(item.representations.count) types")
    }
}
```

반환되는 내용에 대해 코드를 작성하기 전에 알아 두면 좋은 점이 두 가지 있습니다.

**항목에는 쓴 쪽이 요청한 것보다 많은 표현이 실립니다.** AppKit이 변환할 수 있는 타입을 추가하기 때문입니다. TextEdit에서 서식 있는 텍스트를 복사하면 `public.rtf`, `public.utf8-plain-text`, `public.utf16-external-plain-text`가 함께 나옵니다. 필요한 타입을 찾아 사용하고, 타입 집합이 같은지 비교하지 마세요.

**`totalBytes`는 복사한 것의 크기가 아니라 항목의 모든 표현의 합계입니다.** Finder에서 텍스트 파일 하나를 복사했을 때 약 850 KB로 측정되었습니다. 페이스트보드에 파일의 아이콘도 `com.apple.icns`로 실리기 때문입니다.

<!-- id: read-data-for-one-type src: 243992ba -->
### 특정 타입 읽기

`readData`는 그 타입을 가진 첫 번째 항목에서 한 타입의 바이트를 반환하며, 페이스트보드에 그 타입이 없으면 `nil`을 반환합니다. **타입이 없는 것은 에러가 아니라 일반적인 결과입니다.**

```swift
Task {
    let data = try await MacClipboardManager.shared.readData(
        utType: "public.utf8-plain-text",
        scope: scope
    )
    logger.info("bytes=\(data?.count ?? -1)")   // -1: 일반 텍스트 없음
}
```

Finder에서 복사한 파일에도 `public.utf8-plain-text`가 실리며, 그 바이트는 대개 파일의 전체 경로입니다. 읽은 내용은 사용자가 건넬 생각이 없었던 내용일 수 있다고 보고 다뤄 주세요. 샘플 앱은 크기만 표시합니다.

<!-- id: snapshot src: 374b042d -->
### 스냅샷

`snapshot`은 각 항목의 타입과 변경 횟수를 보고합니다.

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(scope: scope)
    logger.info("items=\(snapshot.itemTypes.count), changeCount=\(snapshot.changeCount)")
}
```

<!-- id: snapshot-with-a-type-filter src: a1361bf0 -->
### 타입 필터를 지정한 스냅샷

`matchingItemIndexes`는 지정한 타입 중 하나를 가진 항목을 나열합니다.

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(
        matchingTypes: ["public.utf8-plain-text"],
        scope: scope
    )
    logger.info("matching=\(snapshot.matchingItemIndexes.count) of \(snapshot.itemTypes.count)")
}
```

<!-- id: snapshot-with-an-empty-filter-error-1512 src: ffedfe08 -->
### 빈 필터를 지정한 스냅샷(에러 1512)

빈 필터는 아무것도 일치하지 않으며, 호출하는 쪽에서는 빈 페이스트보드와 구별되지 않으므로 대신 거부됩니다. 필터를 걸지 않으려면 `nil`(기본값)을 넘겨 주세요.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.snapshot(matchingTypes: [], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1512
    }
}
```

<!-- id: access-behavior src: 42c4ed22 -->
### Access Behavior

동기입니다. 이 앱이 일반 페이스트보드를 읽는 것에 대한 사용자의 설정을 보고합니다. `.default`, `.ask`, `.alwaysAllow`, `.alwaysDeny` 중 하나이며, macOS 15.4 미만에서는 `.unavailable`입니다.

```swift
let behavior = try MacClipboardManager.shared.accessBehavior(scope: scope)
logger.info("behavior=\(behavior.rawValue, privacy: .public)")
```

테스트한 macOS 15 기기와 macOS 26 기기에서 값이 달랐으므로, 이 값만으로 읽기가 사용자에게 물을지 판단하지 마세요.

<!-- id: detect src: 1832803c -->
## 감지

감지에는 **macOS 15.4 이상**이 필요합니다. 그보다 낮은 버전에서는 아무것도 읽지 않고 `detectionUnavailable`(1513)을 throw합니다. 패턴은 `ClipboardDetectionPattern` 값으로, `.probableWebURL`, `.probableWebSearch`, `.number`, `.links`, `.phoneNumbers`, `.emailAddresses`, `.postalAddresses`, `.calendarEvents`, `.shipmentTrackingNumbers`, `.flightNumbers`, `.moneyAmounts`가 있습니다.

샘플 앱은 각 감지의 대상이 정해지도록 먼저 `See https://www.apple.com or write to support@example.com.`을 선택한 페이스트보드에 복사합니다.

<!-- id: detect-patterns src: a1bcbdc0 -->
### 패턴 감지

내용을 읽지 않고, 내용에 어떤 패턴이 있는지 보고합니다. 샘플 앱은 화면을 떠날 때 아직 기다리는 감지가 취소되도록 `RequestBox`를 넘깁니다. 그 밖에는 결과가 같습니다.

```swift
let box = RequestBox()
Task {
    let found = try await MacClipboardManager.shared.detectPatterns(
        [.probableWebURL, .links, .emailAddresses],
        scope: scope,
        requestBox: box
    )
    logger.info("found=\(found.map(\.rawValue).sorted().joined(separator: ", "), privacy: .public)")
}
```

<!-- id: detect-values src: a53bf628 -->
### 값 감지

일치한 값(`ClipboardDetectedValues`)을 반환합니다. **이 작업은 내용을 읽으며, macOS가 먼저 사용자에게 물을 수 있으므로** 사용자 조작에서 호출해 주세요. 거부되면 `detectionDenied`(1514)를 throw합니다.

```swift
Task {
    let values = try await MacClipboardManager.shared.detectValues(
        [.probableWebURL, .links, .emailAddresses],
        scope: scope
    )
    // 개수만: 값은 사용자의 콘텐츠입니다.
    logger.info("links=\(values.links.count), emails=\(values.emailAddresses.count)")
}
```

<!-- id: detect-metadata src: 3782cb13 -->
### 메타데이터 감지

내용을 읽지 않고 macOS가 제공하는 메타데이터(`ClipboardDetectedMetadata`: `metadataTypes`와 `contentTypeIdentifier`)를 보고합니다. **설명할 수 없는 내용에 대해서는 실패하며, 일반 텍스트도 여기에 포함됩니다.** 이때 사용자에게 묻지 않습니다. 샘플 앱은 먼저 일반 텍스트를 복사하고 실패를 기대합니다.

```swift
Task {
    do {
        let metadata = try await MacClipboardManager.shared.detectMetadata(scope: scope)
        logger.info("types=\(metadata.metadataTypes.count)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 일반 텍스트: 1514 또는 1515
    }
}
```

macOS 15와 26에서 라이브러리가 측정한 결과는 일반 텍스트에 대해 `detectionDenied`(1514)였으며, 샘플 앱은 `detectionFailed`(1515)를 기대합니다. 둘 다 "메타데이터 없음"으로 다뤄 주세요. "보고할 것이 없음"과 "보고할 수 없었음"은 구별할 수 없습니다.

<!-- id: detect-with-no-patterns-error-1503 src: 477f5849 -->
### 패턴을 지정하지 않은 감지(에러 1503)

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.detectPatterns([], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1503
    }
}
```

<!-- id: cancel-a-detection-requestbox src: 0d521c0b -->
### 감지 하나 취소(RequestBox)

각 감지에는 두 호출 방식 모두에 `requestBox:`를 받는 형태가 있습니다. `cancelLoad(_:)`는 그 박스의 감지를 끝냅니다. 감지가 아직 시작되지 않았더라도 완료는 바로 `cancelled`(1524)로 오며, 시스템의 응답은 나중에 와도 버려집니다. 감지가 이미 완료되었다면 아무 일도 일어나지 않습니다. 샘플 앱은 화면이 사라질 때 취소합니다.

```swift
// 메인 액터에서: MacClipboardManager.shared는 @MainActor이므로 매니저는 거기서 가져옵니다.
let manager = MacClipboardManager.shared

// 화면이 사라질 때. cancelLoad(_:)는 nonisolated이므로 어느 스레드에서든 호출할 수 있습니다.
// pendingDetection: 아직 기다리고 있을 수 있는 감지의 박스.
if let box = pendingDetection {
    manager.cancelLoad(box)
}
```

- 박스는 요청 하나의 것입니다. 이미 사용한 박스를 넘기면 `invalidConfiguration`(1523)으로 실패합니다.
- `detectValues`의 붙여넣기 확인에 대한 사용자의 응답을 기다리지 않으려면 취소를 사용합니다. `read`, `readData`, `snapshot`은 취소할 수 없습니다.
- `RequestBox`는 `Sendable`입니다. 어느 스레드에서든 읽을 수 있는 `isClosed`는 요청이 끝났거나 취소되면 `true`가 됩니다. 이때 완료는 아직 메인 스레드로 오는 중일 수 있습니다.

<!-- id: observe src: 91b715cf -->
## 변경 감시

<!-- id: start-observing src: 5e689ff7 -->
### 감시 시작

동기입니다. 페이스트보드가 바뀔 때마다 `onEvent`가 스코프와 새 변경 횟수를 받아 메인 액터에서 실행됩니다. 다시 호출하면 실패하지 않고 이전 감시를 대체합니다.

```swift
try MacClipboardManager.shared.startObserving(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}
```

앱이 비활성인 동안에는 감시가 멈추고, 다시 활성화되면 따라잡습니다. 페이스트보드는 담았던 내용의 이력을 보관하지 않으므로, **백그라운드에 있는 동안 일어난 세 번의 변경은 이벤트 하나로 도착합니다.** 감시는 앱이 비활성이 될 때 멈춥니다. 앱이 이미 비활성인 상태에서 시작한 감시는, 앱이 한 번 활성화되었다가 다시 비활성이 될 때까지 계속 동작합니다. 해석할 수 없는 스코프는 throw하며, 실행 중이던 감시는 그대로 둡니다.

<!-- id: invalid-interval-error-1523 src: 9d37b129 -->
### 잘못된 간격(에러 1523)

간격은 0보다 크고 60초 이하여야 합니다.

```swift
do {
    try MacClipboardManager.shared.startObserving(scope: scope, interval: 0) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1523
}
```

<!-- id: stop-observing src: 3d880d89 -->
### 감시 중지

멱등이며 throw하지 않습니다. 화면이 사라질 때 호출해 주세요. 매니저는 공유되므로, 호출하지 않으면 폴링이 계속됩니다.

```swift
MacClipboardManager.shared.stopObserving()
```

<!-- id: several-receivers-changes src: 8294fbad -->
### 여러 수신자(changes)

`startObserving`은 `MacClipboardManager.shared.changes`의 등록 하나를 관리합니다. `changes`는 필요한 만큼 등록을 받는 허브이며, 각 등록은 자신의 스코프와 간격을 가집니다. 한 스코프는 그 등록들 중 가장 짧은 간격으로 폴링됩니다. `stopObserving`은 `startObserving`의 등록만 제거합니다. 다른 등록은 계속 수신하며, 둘 다 사용하는 컴포넌트에는 변경이 두 번 도착합니다.

```swift
let observation = try MacClipboardManager.shared.changes.add(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}

// 나중에
MacClipboardManager.shared.changes.remove(observation)
```

`add`는 `startObserving`과 같은 경우에 throw합니다(간격은 1523). 이미 제거한 감시를 제거해도 아무 일도 일어나지 않습니다.

<!-- id: check-foreground-change src: 0282cc9d -->
### 포그라운드 복귀 시 변경 확인

동기입니다. 이 앱이 마지막으로 확인한 뒤 페이스트보드가 바뀌었는지를 보고하며, 스코프에 대한 첫 호출에서는 `true`를 반환합니다.

```swift
let changed = try MacClipboardManager.shared.checkForegroundChange(scope: scope)
logger.info("changed=\(changed)")
```

**감시와 함께가 아니라 감시 대신 사용해 주세요.** 둘은 같은 표시를 움직이므로, 감시가 실행 중이면 이 함수는 거의 항상 `false`를 반환합니다. 폴링이 이미 변경을 감지해 보고했기 때문입니다. 이 함수는 변경 횟수만 비교하며, 앱이 포그라운드에 있는지는 보지 않습니다.

<!-- id: paste-control src: 1f1164a2 -->
## 붙여넣기 컨트롤

`makePasteButton`은 시스템 붙여넣기 버튼을 `NSView`로 반환합니다. 동기입니다. 뷰를 만드는 것은 즉시 끝나는 팩토리 작업이며, 버튼을 누르면 시작되는 로드는 누를 때마다 한 번 `onPaste`로 항목과 실패를 함께 보고합니다. 이전에 누른 로드가 진행 중일 때 다시 누르면 새 누름이 이를 대체합니다. 이전 누름의 결과는 버려지고 새 누름만 보고합니다.

```swift
let button = try MacClipboardManager.shared.makePasteButton(
    acceptedTypes: ["public.utf8-plain-text", "public.png"],
    timeout: 5
) { result in
    logger.info("items=\(result.items.count), failures=\(result.failures.count), partial=\(result.isPartial)")
}
```

SwiftUI에서는 `NSViewRepresentable`로 호스팅하고, **한 번만** 만들어 주세요. 호출할 때마다 로더가 등록됩니다.

```swift
struct PasteButtonHost: NSViewRepresentable {
    let view: NSView

    func makeNSView(context: Context) -> NSView { view }
    func updateNSView(_ nsView: NSView, context: Context) {}
}
```

<p align="center">
    <img src="/images/macos/clipboard/Example_MacClipboardManager_PasteControl.webp" alt="Example_MacClipboardManager_PasteControl" width="400" />
</p>

시스템 컨트롤의 동작에서 비롯되는 점은 다음과 같습니다.

- **`acceptedTypes`는 우선순위 순서입니다.** 항목이 제공할 수 있는 첫 번째 타입이 로드되므로, 같은 페이스트보드에서는 항상 같은 표현을 얻습니다.
- **버튼은 general 스코프 전용입니다.** 다른 호출이 어떤 스코프를 사용하든 시스템 페이스트보드에서 붙여넣습니다.
- **시스템은 `acceptedTypes`와 일치하는 것만 로더에 넘깁니다.** 받지 않는 타입의 항목은 전달되지 않습니다. [부분 붙여넣기 콘텐츠 복사](#copy-partial-paste-content)의 내용을 붙여넣으면 부분 실패가 아니라 항목 하나를 받습니다.
- **버튼은 페이스트보드의 변화를 따라가지 않습니다.** 페이스트보드에 받는 타입이 없어도 비활성화되지 않습니다. 다만 일반 페이스트보드가 비어 있을 때 만든 버튼은 비활성 상태이며, 그 뒤에 무언가를 복사해도 그대로입니다(macOS 15.8.3에서 확인). 페이스트보드에 무언가 있을 때 뷰를 만들어 주세요.
- **`timeout`은 로드 전체에 적용됩니다.** 시간이 지났을 때 아직 로드 중인 항목은 `pasteLoadTimedOut`(1522) 실패가 되고, 로드할 수 없는 항목은 `pasteLoadFailed`(1521)가 됩니다.
- **뷰는 메인 스레드에서 해제해 주세요.** 해제한 뒤에는 `onPaste`가 호출되지 않으며, 진행 중인 로드는 취소됩니다. 메인 스레드에서 결과를 전달하는 중에 다른 스레드에서 마지막 참조가 사라지면, 그 결과 하나는 그래도 도착할 수 있습니다.

<!-- id: invalid-type-identifier-error-1504 src: a91a6d49 -->
### 잘못된 타입 식별자(에러 1504)

형식이 올바르지 않거나 시스템이 선언하지 않은 타입 식별자는 버튼을 누를 때가 아니라 만들 때 거부됩니다. `copy`와 달리 버튼에는 선언된 타입이 필요하므로, 여기서는 `com.mycompany.myformat`이 거부됩니다.

```swift
do {
    _ = try MacClipboardManager.shared.makePasteButton(acceptedTypes: ["not a uti"], timeout: 5) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1504
}

do {
    _ = try MacClipboardManager.shared.makePasteButton(acceptedTypes: ["com.mycompany.myformat"], timeout: 5) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1504
}
```

<!-- id: clear src: e2ed3937 -->
## 지우기

`clear`는 페이스트보드를 비우고 **페이스트보드의 새 변경 횟수**를 반환합니다. 이는 `clearContents()`가 보고하는 값이며, 제거된 항목의 개수가 아닙니다.

```swift
Task {
    let changeCount = try await MacClipboardManager.shared.clear(scope: scope)
    logger.info("changeCount=\(changeCount)")
}
```

<!-- id: error-handling src: b318c00c -->
## 에러 처리

실패할 수 있는 작업은 모두 `ClipboardError`를 throw합니다. `ClipboardError`는 `errorCode`와 `errorMessage`를 담으며 `LocalizedError`입니다. 메시지가 아니라 케이스나 코드로 분기해 주세요.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(content, scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}
```

| 코드 | 케이스 | 발생 조건 |
|---|---|---|
| 1501 | `emptyContent` | 항목 없이 `copy` 또는 `append`를 호출했습니다 |
| 1502 | `emptyRepresentations(itemIndex:)` | 표현이 없는 항목이 있습니다 |
| 1503 | `emptyDetectionPatterns` | 빈 패턴 집합으로 감지했습니다 |
| 1504 | `invalidTypeIdentifier` | 형식이 올바르지 않은 타입 식별자. 붙여넣기 버튼에서는 시스템이 선언하지 않은 타입 식별자도 해당됩니다 |
| 1505 | `invalidPasteboardName` | 비어 있거나 사용할 수 없는 페이스트보드 이름 |
| 1506 | `contentTooLarge(bytes:limit:)` | 내용이 크기 상한을 넘었습니다 |
| 1507 | `pasteboardUnavailable(name:)` | 이름 있는 페이스트보드 또는 고유 페이스트보드를 해석할 수 없었습니다 |
| 1508 | `cannotReleaseStandardPasteboard(name:)` | 일반 페이스트보드나 다른 표준 페이스트보드에 `removePasteboard`를 호출했습니다 |
| 1509 | `writeRejected` | 페이스트보드가 쓰기를 거부했습니다 |
| 1510 | `appendRejected` | 소유권이 유효한데도 페이스트보드가 추가를 거부했습니다 |
| 1511 | `ownershipLost(expected:actual:)` | 복사한 뒤 다른 무언가가 페이스트보드에 썼습니다 |
| 1512 | `emptyTypeFilter` | 빈 필터로 `snapshot`을 호출했습니다 |
| 1513 | `detectionUnavailable(minimumOS:)` | macOS 15.4 미만에서 감지했습니다 |
| 1514 | `detectionDenied` | 감지 중에 시스템이 앱의 읽기를 허용하지 않았습니다(아래 참조) |
| 1515 | `detectionFailed` | 그 밖의 이유로 감지에 실패했습니다 |
| 1521 | `pasteLoadFailed` | 붙여넣기 버튼을 누른 뒤 항목을 로드할 수 없었습니다 |
| 1522 | `pasteLoadTimedOut(seconds:)` | 붙여넣기 로드가 `timeout`을 넘었습니다 |
| 1523 | `invalidConfiguration` | 0~60초 범위를 벗어난 감시 간격, 잘못된 `ClipboardLimits`, 두 번 사용한 `RequestBox` |
| 1524 | `cancelled` | `cancelLoad(_:)`로 취소한 감지 |
| 1599 | `unknown` | 그 밖의 경우 |

<!-- id: about-1514-and-1515 src: 9512adec -->
### 1514와 1515에 대하여

1514는 사용자가 `detectValues`의 확인을 거부했을 때 오며, `detectMetadata`가 내용(예: 일반 텍스트)을 설명할 수 없을 때도 아무 확인 없이 옵니다. **1514만으로 분기하지 마세요.** 1514와 1515는 똑같이 "내용을 감지할 수 없었음"으로 다뤄 주세요.

<!-- id: error-codes-you-will-not-see-from-ordinary-use src: 85506663 -->
### 일반적인 사용에서는 발생하지 않는 에러 코드

1506, 1507, 1509, 1510은 API가 보고할 수는 있지만 애플리케이션이 의도적으로 일으키기는 어려운 상황을 나타냅니다. 각각에 분기가 필요해서가 아니라, 받은 코드를 찾아볼 수 있도록 실어 두었습니다. 아무도 만들지 않은 페이스트보드 이름은 여기에 해당하지 않습니다. `read`는 빈 페이스트보드로 읽으며 에러를 보고하지 않습니다.

<!-- id: c-abi src: 6233650c -->
## C ABI

- C, 그리고 C 함수를 호출할 수 있는 언어(C#, Dart, Rust 등)에서 같은 클립보드를 사용하기 위한 API입니다. Swift 앱은 대신 `MacClipboardManager`를 직접 호출합니다. C ABI는 기본 상한을 가진 `MacClipboardManager.shared`를 호출합니다.
- 모든 함수는 어느 스레드에서든 호출할 수 있으며 메인 스레드를 **기다리지 않습니다**. 페이스트보드는 메인 스레드에서 사용되므로 모든 작업은 비동기(`_async`)입니다. 함수는 인수를 확인하고 요청을 메인 큐에 넣은 뒤 반환합니다. `NTK_CLIPBOARD_ERROR_NONE`은 수락되었다는 뜻이며, 그 뒤 콜백이 **메인 스레드에서 정확히 한 번** 호출됩니다. 변경 리스너(`ntk_clipboard_add_change_listener_async`)는 다릅니다. 그 `done`은 한 번 호출되어 등록이 시작되었는지를 알리고, 그 뒤 `callback`은 리스너가 제거될 때까지 0개 이상의 변경 이벤트를 받으며, `release`는 `ntk_clipboard_listener_remove` 뒤에만 호출됩니다. 그때까지 `user_data`를 유지해 주세요. `ntk_clipboard_cancel_detection`, `ntk_clipboard_listener_remove`, 읽기용 함수, `_free` 함수는 호출한 스레드에서 실행됩니다.
- 메인 스레드에서 호출하면 콜백은 함수가 반환된 뒤에 호출됩니다. 다른 스레드에서 호출하면 함수가 반환되기 전, 즉 요청 ID 같은 출력이 보이기 전에 호출될 수 있습니다. 결과를 대응시킬 때는 `user_data`를 사용하세요.
- 그 밖의 반환 값은 거부되었다는 뜻입니다. 콜백은 호출되지 않으며, `release`(`NULL`이 아닌 경우)는 이미 호출한 스레드에서 호출된 상태입니다. `NULL` 콜백은 거부됩니다. 수락된 호출에서는 `release`가 콜백 뒤에 메인 스레드에서 한 번 호출되며, `user_data`는 거기서 해제합니다.
- 입력(문자열, 배열, 구조체와 그 안의 포인터)은 호출하는 동안에만 유효하면 됩니다. 라이브러리는 필요한 것을 함수가 반환되기 전에 복사합니다.
- 콜백이 받는 핸들(`ntk_clipboard_read_result`, `ntk_clipboard_snapshot`, `ntk_clipboard_change`, `ntk_string`, `ntk_bytes`)은 받는 쪽의 것이며, 각각 대응하는 `_free`로 해제합니다. 에러가 `NTK_CLIPBOARD_ERROR_NONE`이 아니면 `NULL`입니다. 핸들에서 꺼낸 포인터는 그 핸들을 해제할 때까지 유효합니다. `_free(NULL)`은 아무것도 하지 않으며, 읽기용 함수에 `NULL`을 넘기면 `NULL`, 0 또는 -1을 반환합니다.
- 문자열은 NUL로 끝나는 UTF-8이며, 엄격한 UTF-8이 아닌 텍스트는 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`입니다. 반환되는 텍스트에서는 U+0000이 U+FFFD가 됩니다. 불리언은 정수입니다(0이 아니면 참). 구조체는 0으로 채우고 `struct_size`를 설정한 뒤 필요한 필드를 설정합니다. 모든 필드의 기본값은 0이며, 예약 필드는 0으로 두어야 합니다. 2.0.0의 크기보다 작거나 4096보다 큰 `struct_size`는 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`이며, 이 버전이 모르는 부분에 0이 아닌 바이트가 있으면 `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED`입니다.
- 모든 콜백의 `system_code`와 `ntk_last_system_code()`는 macOS에서 항상 0입니다.
- 콜백은 메인 스레드에서 실행됩니다. 메인 스레드를 오래 블록하지 말고, 콜백에서 예외(C++, Objective-C, C#)가 밖으로 나가지 않게 하세요. 열거형은 늘어날 수 있으므로 `default` 분기를 작성해 주세요.
- 일반 페이스트보드를 읽으면 Swift API와 마찬가지로 macOS가 사용자에게 물을 수 있습니다(macOS 15.4 이상. [개인정보 보호: macOS가 묻는 것](#privacy-what-macos-may-ask) 참조). macOS가 묻는 동안에도 메인 스레드는 계속 동작합니다. 거부된 읽기는 에러가 아니라 빈 내용으로 읽히며, 거부된 `ntk_clipboard_detect_values_async`는 `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED`입니다.
- C ABI에 없는 것: 붙여넣기 버튼, 사용자 지정 상한, `startObserving`/`stopObserving`입니다(`changes.add`와 마찬가지로 변경 리스너는 각각 독립된 등록입니다). 에러는 Swift 케이스의 연관 값이 없는 값입니다.

<!-- id: building src: 4103f632 -->
### 빌드

두 xcframework를 모두 앱 타깃에 추가하고 둘 다 "Embed & Sign"으로 설정합니다. `MacLibraryCApi.framework`는 `MacLibrary.framework`에 의존하며, 둘은 같은 버전의 한 쌍입니다. 앱 자체에는 Swift 코드가 필요하지 않습니다. 최소 배포 타깃은 macOS 15.0입니다. 절차는 [지원 플랫폼: macOS](index.md#supported-platform-macos-arm64-x86-64)를, 모든 기능에 공통인 사항은 [C ABI](index.md#c-abi)를 참조해 주세요. 완료는 메인 큐를 통해 오므로, AppKit 앱처럼 앱의 메인 스레드가 런 루프를 돌리고 있어야 합니다.

`<MacLibraryCApi/NativeToolkitC/Clipboard.h>`를 포함합니다. 이 헤더가 `Common.h`를 포함합니다. 대신 `<NativeToolkitC/Clipboard.h>`를 포함하려면 `dist/{{release}}/mac/include`를 헤더 검색 경로에 추가합니다. 바인딩 생성 도구(ClangSharp, bindgen, ffigen)를 위해 같은 헤더가 그곳에 있습니다. 모듈을 활성화한 Objective-C에서는 `@import MacLibraryCApi;`라고 쓸 수 있습니다. 헤더는 C99이고 ASCII로만 작성되어 있으며, `<stddef.h>`와 `<stdint.h>`만 포함합니다. 클립보드에는 초기화 함수가 없습니다. 아래 예제에서는 `#include` 줄을 생략합니다.

```c
/* 라이브러리와 헤더는 같은 버전이어야 합니다. */
uint32_t version = ntk_version();   /* (MAJOR << 16) | (MINOR << 8) | PATCH: 2.0.0이면 0x020000 */
if (version != NTK_VERSION) {
    /* 임베드된 프레임워크가 이 헤더가 설명하는 것이 아닙니다. */
}

/* macOS에서는 모든 콜백의 system_code와 마찬가지로 항상 0입니다. */
uint32_t system_code = ntk_last_system_code();
(void)system_code;
```

`Common.h`는 Windows C ABI가 반환하는 리스트 핸들 `ntk_string_list`도 선언합니다. 2.0.0의 macOS 함수 중 이를 반환하는 것은 없습니다. 여러 OS에서 공유하는 코드는 같은 방법으로 이를 읽습니다.

```c
/* 문자열 목록을 읽고 해제합니다(2.0.0에서는 이를 반환하는 macOS 함수가 없습니다). */
static void read_string_list(ntk_string_list* list)
{
    size_t count = ntk_string_list_count(list);           /* NULL이면 0 */
    for (size_t i = 0; i < count; i++) {
        size_t length = 0;
        const char* text = ntk_string_list_at(list, i, &length);
        (void)text; (void)length;
    }
    ntk_string_list_free(list);                           /* NULL이면 아무것도 하지 않음 */
}
```

<!-- id: pasteboards src: bde5c007 -->
### 페이스트보드

스코프에 `NULL`을 넘기면 일반 페이스트보드이며, 0으로 채운 `ntk_clipboard_scope`도 마찬가지입니다. 이름 있는 페이스트보드와 고유 페이스트보드는 종류와 이름을 지정한 `ntk_clipboard_scope`입니다. `GENERAL`은 이름을 받지 않습니다. 이름을 지정하면 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`입니다.

`ntk_clipboard_create_pasteboard_async`는 `ntk_clipboard_create_request`를 받습니다. 이름과 함께 `NAMED`를 지정하거나, 이름 없이 `UNIQUE`를 지정합니다(이름은 시스템이 만듭니다). 콜백은 이후 호출의 스코프에 넣을 종류와 이름을 받습니다. `NULL`이나 빈 이름은 바로 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`입니다(Swift API는 빈 이름을 1505로 보고합니다). Swift와 마찬가지로 이름 있는 페이스트보드와 고유 페이스트보드는 앱보다 오래 남으므로, 다 쓰면 삭제해 주세요.

```c
static void NTK_CALL on_pasteboard_created(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                           ntk_clipboard_scope_kind kind, ntk_string* name)
{
    /* 메인 스레드에서. error가 NONE이 아니면 name은 NULL입니다. */
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* text = ntk_string_data(name);   /* ntk_clipboard_scope에 넣을 이름 */
        size_t length = ntk_string_size(name);      /* 바이트 단위, 종료 문자 제외 */
        /* 나중에 필요하면 복사해 두세요. ntk_string_free까지 유효합니다. */
        (void)kind; (void)text; (void)length;
    }
    ntk_string_free(name);                          /* NULL이면 아무것도 하지 않음 */
}

static void NTK_CALL on_pasteboard_removed(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 일반 페이스트보드이면 CANNOT_REMOVE_GENERAL입니다. */
}

static void NTK_CALL release_request(void* user_data)
{
    /* 한 번: 메인 스레드에서 콜백 뒤에, 또는 거부된 호출이 반환되기 전에 호출한 스레드에서.
       여기서 user_data를 해제합니다. */
}

/* 이름 있는 페이스트보드: 만들거나, 이미 있으면 엽니다. */
ntk_clipboard_create_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.kind = NTK_CLIPBOARD_SCOPE_NAMED;
request.name = "nt-sample";
ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL,
                                                                  &release_request);

/* 고유 페이스트보드: name은 NULL로 두며, 콜백이 시스템이 만든 이름을 받습니다. */
request.kind = NTK_CLIPBOARD_SCOPE_UNIQUE;
request.name = NULL;
error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL, &release_request);

/* 이후의 호출은 scope로 페이스트보드를 지정합니다. */
ntk_clipboard_scope scope;
memset(&scope, 0, sizeof(scope));
scope.struct_size = (uint32_t)sizeof(scope);
scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;   /* 또는 UNIQUE와 콜백이 준 이름 */
scope.name = "nt-sample";

/* 제거에는 scope가 필요하며, NULL은 받지 않습니다. */
error = ntk_clipboard_remove_pasteboard_async(&scope, &on_pasteboard_removed, NULL, &release_request);

/* 일반 페이스트보드는 제거할 수 없습니다. 콜백은 CANNOT_REMOVE_GENERAL을 받습니다. */
ntk_clipboard_scope general;
memset(&general, 0, sizeof(general));
general.struct_size = (uint32_t)sizeof(general);
general.kind = NTK_CLIPBOARD_SCOPE_GENERAL;
error = ntk_clipboard_remove_pasteboard_async(&general, &on_pasteboard_removed, NULL, NULL);
```

<!-- id: copying src: bc10ba73 -->
### 복사하기

`ntk_clipboard_write_content`는 `ClipboardContent`의 C 형태입니다. 항목(`ntk_clipboard_item`)을 담고, 각 항목은 표현(`ntk_clipboard_representation`: 타입과 그 바이트)을 담습니다. 한 배열의 요소는 같은 `struct_size`를 가집니다. 항목이 0개이면 `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT`, 표현이 0개인 항목은 `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS`, 한 항목에 같은 타입이 두 번 있으면 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`이며, 모두 바로 반환됩니다. 타입의 형식이 올바른지와 내용이 상한에 들어가는지는 콜백으로 옵니다.

복사의 콜백은 쓰기 후의 페이스트보드 변경 횟수를 받습니다(실패하면 -1). 나중에 추가할 때를 위해 보관해 두세요.

```c
static void NTK_CALL on_copied(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* 메인 스레드에서. INVALID_TYPE, CONTENT_TOO_LARGE, UNAVAILABLE, WRITE_REJECTED는 여기로 옵니다. */
}

static void set_representation(ntk_clipboard_representation* representation, const char* type,
                               const uint8_t* data, size_t size)
{
    memset(representation, 0, sizeof(*representation));
    representation->struct_size = (uint32_t)sizeof(*representation);
    representation->type = type;
    representation->data = data;      /* size가 0이면 NULL이어도 됨 */
    representation->size = size;
}

static void set_item(ntk_clipboard_item* item, const ntk_clipboard_representation* representations, size_t count)
{
    memset(item, 0, sizeof(*item));
    item->struct_size = (uint32_t)sizeof(*item);
    item->representations = representations;
    item->representation_count = count;
}

static void set_content(ntk_clipboard_write_content* content, const ntk_clipboard_item* items, size_t count)
{
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->items = items;
    content->item_count = count;
}

/* png, png_size: PNG 이미지의 바이트. */
static void copy_png(const uint8_t* png, size_t png_size, const ntk_clipboard_scope* scope)
{
    ntk_clipboard_representation representation;
    ntk_clipboard_item item;
    ntk_clipboard_write_content content;
    set_representation(&representation, "public.png", png, png_size);
    set_item(&item, &representation, 1);
    set_content(&content, &item, 1);
    (void)ntk_clipboard_copy_async(&content, NULL, scope, &on_copied, NULL, NULL);
}

/* 일반 페이스트보드에 텍스트(scope NULL). NULL 옵션: 이 Mac에서만. release는 NULL이어도 됩니다. */
const char* text = "Copied from MacLibraryExample.";
ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_representation(&representation, "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_item(&item, &representation, 1);
set_content(&content, &item, 1);
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* URL은 public.url 아래의 바이트입니다. */
const char* url = "https://www.apple.com";
set_representation(&representation, "public.url", (const uint8_t*)url, strlen(url));
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 항목 두 개. */
ntk_clipboard_representation first;
ntk_clipboard_representation second;
set_representation(&first, "public.utf8-plain-text", (const uint8_t*)"first", 5);
set_representation(&second, "public.utf8-plain-text", (const uint8_t*)"second", 6);
ntk_clipboard_item items[2];
set_item(&items[0], &first, 1);
set_item(&items[1], &second, 1);
set_content(&content, items, 2);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 같은 텍스트의 두 가지 표현을 가진 항목 하나. */
const char* rtf = "{\\rtf1\\ansi Copied from MacLibraryExample.}";
ntk_clipboard_representation both[2];
set_representation(&both[0], "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_representation(&both[1], "public.rtf", (const uint8_t*)rtf, strlen(rtf));
set_item(&item, both, 2);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 콜백 없이 즉시 거부됩니다. 항목이 0개이면 EMPTY_CONTENT, 표현이 0개인 항목은 EMPTY_ITEMS입니다. */
set_content(&content, &item, 0);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
set_item(&item, both, 0);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
```

<!-- id: copy-options-appending-and-clearing src: ef7ea15c -->
### 복사 옵션, 추가, 지우기

`ntk_clipboard_write_options`는 `ClipboardCopyOptions`의 C 형태입니다. `NULL` 또는 0으로 채운 구조체가 기본값이며, 이 Mac에만 머뭅니다. 0이 기본값을 유지하도록 필드 이름은 `not_local_only`입니다.

`ntk_clipboard_append_async`는 `ntk_clipboard_ownership`을 받습니다. 복사에 넘긴 스코프(일반 페이스트보드는 `NULL`)와 그 콜백이 받은 변경 횟수입니다. 그 복사 뒤에 다른 무언가가 페이스트보드에 썼다면 콜백은 `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST`를 받고 아무것도 쓰이지 않습니다. 추가는 옵션을 받지 않습니다.

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* change_count: 복사나 추가 뒤에는 다음 추가에 쓸 값, 지우기 뒤에는 페이스트보드의
       새 변경 횟수(제거된 항목의 수가 아닙니다). 실패하면 -1. */
}

static void set_text(ntk_clipboard_representation* representation, ntk_clipboard_item* item,
                     ntk_clipboard_write_content* content, const char* text)
{
    memset(representation, 0, sizeof(*representation));
    representation->struct_size = (uint32_t)sizeof(*representation);
    representation->type = "public.utf8-plain-text";
    representation->data = (const uint8_t*)text;
    representation->size = strlen(text);
    memset(item, 0, sizeof(*item));
    item->struct_size = (uint32_t)sizeof(*item);
    item->representations = representation;
    item->representation_count = 1;
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->items = item;
    content->item_count = 1;
}

/* scope로의 복사의 콜백이 받은 변경 횟수로 호출합니다. */
static void append_text(const ntk_clipboard_scope* scope, int64_t change_count)
{
    ntk_clipboard_representation representation;
    ntk_clipboard_item item;
    ntk_clipboard_write_content content;
    set_text(&representation, &item, &content, "appended");

    ntk_clipboard_ownership ownership;
    memset(&ownership, 0, sizeof(ownership));
    ownership.struct_size = (uint32_t)sizeof(ownership);
    ownership.scope = scope;                  /* NULL: 일반 페이스트보드 */
    ownership.change_count = change_count;
    /* 복사 뒤에 다른 무언가가 썼으면 콜백에서 OWNERSHIP_LOST입니다. */
    (void)ntk_clipboard_append_async(&content, &ownership, &on_written, NULL, NULL);
}

ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_text(&representation, &item, &content, "Copied from MacLibraryExample.");

/* 유니버설 클립보드를 통해 사용자의 다른 기기에 콘텐츠를 제공합니다. */
ntk_clipboard_write_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.not_local_only = 1;
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, &options, NULL, &on_written, NULL, NULL);

/* 모든 항목을 제거합니다. 페이스트보드 자체는 남습니다. */
error = ntk_clipboard_clear_async(NULL, &on_written, NULL, NULL);
```

<!-- id: reading src: 6dae16bf -->
### 읽어 오기

`ntk_clipboard_read_async`는 모든 항목을 그 모든 타입과 바이트와 함께 읽습니다. `ntk_clipboard_read_data_async`는 그 타입을 가진 첫 번째 항목에서 한 타입의 바이트를 읽으며, 그 타입을 가진 항목이 없으면 `NTK_CLIPBOARD_ERROR_NONE`과 함께 `NULL`을 줍니다. `ntk_clipboard_get_snapshot_async`는 페이로드를 가져오지 않고, 각 항목의 타입과 지정한 타입 중 하나를 준수하는 타입을 가진 항목을 줍니다(`public.text`는 `public.utf8-plain-text`와 일치합니다). 모두 취소할 수 없습니다. 사용자가 붙여넣기를 거부하면 두 읽기는 에러 없이 빈 페이스트보드를 읽습니다([개인정보 보호: macOS가 묻는 것](#privacy-what-macos-may-ask) 참조).

타입 이름은 읽기용 함수가 주는 그대로 옵니다. 페이스트보드가 가진 이름에 있는 U+0000은 U+FFFD가 되며, 그 결과 두 이름이 같아지면 둘 다 나열됩니다. 나열된 이름으로 `ntk_clipboard_read_result_data`를 호출하면 그 이름 자체를 가진 타입의 데이터를, 없으면 페이스트보드가 가진 이름을 정렬한 순서에서 그중 첫 번째 타입의 데이터를 찾습니다. 이름 자체에 U+0000이 있는 타입은 C 문자열로 나타낼 수 없으므로 `ntk_clipboard_read_data_async`로 이름을 지정해 읽을 수 없습니다. `ntk_clipboard_read_async`로 읽어 주세요.

```c
static void NTK_CALL on_read(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                             ntk_clipboard_read_result* result)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                                    /* result는 NULL */
    }
    int64_t change_count = ntk_clipboard_read_result_change_count(result);
    size_t item_count = ntk_clipboard_read_result_item_count(result);   /* 0: 비어 있음. 오류가 아닙니다 */
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_read_result_item_type_count(result, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_read_result_item_type_at(result, item, index, NULL);
            size_t size = 0;
            const uint8_t* data = ntk_clipboard_read_result_data(result, item, type, &size);
            (void)data;
        }
    }
    (void)change_count;
    ntk_clipboard_read_result_free(result);
}

static void NTK_CALL on_read_data(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_bytes* data)
{
    /* 그 타입의 항목이 없으면 data는 NULL입니다. */
    if (error == NTK_CLIPBOARD_ERROR_NONE && data != NULL) {
        const uint8_t* bytes = ntk_bytes_data(data);   /* 핸들이면 0바이트라도 NULL이 아님 */
        size_t size = ntk_bytes_size(data);
        (void)bytes; (void)size;
    }
    ntk_bytes_free(data);
}

static void NTK_CALL on_snapshot(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_snapshot* snapshot)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;
    }
    int64_t change_count = ntk_clipboard_snapshot_change_count(snapshot);
    size_t item_count = ntk_clipboard_snapshot_item_count(snapshot);
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_snapshot_item_type_count(snapshot, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_snapshot_item_type_at(snapshot, item, index, NULL);
            (void)type;
        }
    }
    /* 타입 필터가 없으면 모든 항목이 일치하므로, 개수는 항목의 수입니다. */
    size_t matching_count = ntk_clipboard_snapshot_matching_count(snapshot);
    size_t i;
    for (i = 0; i < matching_count; ++i) {
        int64_t matching_item = ntk_clipboard_snapshot_matching_at(snapshot, i);   /* 범위를 벗어나면 -1 */
        (void)matching_item;
    }
    (void)change_count;
    ntk_clipboard_snapshot_free(snapshot);
}

static void NTK_CALL on_access_behavior(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                        ntk_clipboard_access_behavior behavior)
{
    switch (behavior) {
    case NTK_CLIPBOARD_ACCESS_DEFAULT:
    case NTK_CLIPBOARD_ACCESS_ASK:
    case NTK_CLIPBOARD_ACCESS_ALWAYS_ALLOW:
    case NTK_CLIPBOARD_ACCESS_ALWAYS_DENY:
        break;
    case NTK_CLIPBOARD_ACCESS_UNAVAILABLE:   /* macOS 15.4 미만 */
        break;
    default:
        break;                               /* 이후 버전의 값 */
    }
}

ntk_clipboard_error error = ntk_clipboard_read_async(NULL, &on_read, NULL, NULL);
error = ntk_clipboard_read_data_async("public.utf8-plain-text", NULL, &on_read_data, NULL, NULL);

/* 타입 없음: NULL과 0. NULL이 아닌 배열에 개수 0은 INVALID_PARAMETER입니다. */
error = ntk_clipboard_get_snapshot_async(NULL, 0, NULL, &on_snapshot, NULL, NULL);
const char* const matching_types[1] = {"public.utf8-plain-text"};
error = ntk_clipboard_get_snapshot_async(matching_types, 1, NULL, &on_snapshot, NULL, NULL);

/* 일반 페이스트보드 읽기에 대한 사용자의 설정. 이것만으로 판단하지 마세요. */
error = ntk_clipboard_get_access_behavior_async(NULL, &on_access_behavior, NULL, NULL);
```

<!-- id: detecting src: 7c0fdea8 -->
### 감지하기

패턴은 `NTK_CLIPBOARD_PATTERN_*`의 비트 집합입니다. 0은 `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS`, 알 수 없는 비트는 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`이며, 둘 다 바로 반환됩니다. macOS 15.4 미만에서는 콜백이 `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED`를 받습니다.

각 감지 함수는 반환하기 전에 `out_request_id`(`NULL`이어도 됩니다)에 요청 ID를 씁니다. 그 ID로 어느 스레드에서든 `ntk_clipboard_cancel_detection`을 호출하면 콜백이 바로 `NTK_CLIPBOARD_ERROR_CANCELED`로 오며, 시스템의 응답은 나중에 와도 버려집니다. 알 수 없는 ID나 콜백이 이미 온 ID는 `NTK_CLIPBOARD_ERROR_NONE`을 반환하고 아무것도 하지 않습니다.

`ntk_clipboard_detect_values_async`는 내용을 읽으며, macOS가 먼저 사용자에게 물을 수 있습니다. 거부되면 `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED`입니다. `ntk_clipboard_detect_metadata_async`는 내용을 읽지 않고 묻지도 않지만, 일반 텍스트처럼 설명할 수 없는 내용에 대해서는 실패합니다(`READ_NOT_ALLOWED` 또는 `DETECTION_FAILED`. 둘 다 "메타데이터 없음"으로 다뤄 주세요).

값은 UTF-8 JSON 객체로 옵니다. 1.x의 Unity 브리지가 주던 것과 같습니다. 이 형태는 ABI의 일부입니다. 요청하거나 찾은 패턴과 관계없이 아래의 모든 키가 항상 있으며 키는 정렬되어 있습니다. 이후 버전에서 키가 추가될 수는 있지만 이 키들은 바뀌지 않습니다. 배열 안의 모든 객체에는 일치한 텍스트인 `matchedString`도 있습니다. 다른 반환 텍스트와 마찬가지로 문자열 안의 U+0000은 U+FFFD가 됩니다.

| 키 | 타입 | 찾지 못한 경우 |
|---|---|---|
| `patterns` | 문자열 배열: `ClipboardDetectionPattern`의 `rawValue`(`"links"`, `"emailAddresses"` 등)를 정렬한 것 | `[]` |
| `probableWebURL`, `probableWebSearch` | 문자열 | `null` |
| `number` | 숫자. 유한하지 않은 값은 `null` | `null` |
| `links` | 객체 `{"matchedString", "url"}`의 배열 | `[]` |
| `phoneNumbers` | 객체 `{"label", "matchedString", "phoneNumber"}`의 배열. `label`은 문자열 또는 `null` | `[]` |
| `emailAddresses` | 객체 `{"emailAddress", "label", "matchedString"}`의 배열. `label`은 문자열 또는 `null` | `[]` |
| `postalAddresses` | 객체 `{"city", "country", "matchedString", "postalCode", "state", "street"}`의 배열. `matchedString` 외에는 각각 문자열 또는 `null` | `[]` |
| `calendarEvents` | 객체의 배열: `"startDate"`와 `"endDate"`(`"2027-03-03T10:00:00Z"`와 같은 UTC의 ISO 8601, 또는 `null`), `"startTimeZoneIdentifier"`와 `"endTimeZoneIdentifier"`(시간대 식별자 또는 `null`), `"isAllDay"`(`true` 또는 `false`), `"matchedString"` | `[]` |
| `flightNumbers` | 객체 `{"airline", "flightNumber", "matchedString"}`의 배열 | `[]` |
| `moneyAmounts` | 객체 `{"amount", "currencyCode", "matchedString"}`의 배열. `amount`는 숫자이며, 유한하지 않으면 `null` | `[]` |
| `shipmentTrackingNumbers` | 객체 `{"carrier", "matchedString", "trackingNumber"}`의 배열 | `[]` |

```c
static void NTK_CALL on_patterns(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_patterns patterns)
{
    if (error == NTK_CLIPBOARD_ERROR_CANCELED) {
        return;                     /* ntk_clipboard_cancel_detection: 정상적인 결과 */
    }
    if (error == NTK_CLIPBOARD_ERROR_NONE && (patterns & NTK_CLIPBOARD_PATTERN_LINK) != 0) {
        /* 페이스트보드에 링크가 있습니다. */
    }
}

static void NTK_CALL on_values(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                               uint32_t system_code, ntk_string* values_json)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* json = ntk_string_data(values_json);   /* JSON 라이브러리로 해석합니다 */
        (void)json;
    } else if (error == NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED) {
        /* 사용자가 붙여넣기를 거부했습니다. */
    }
    ntk_string_free(values_json);
}

static void NTK_CALL on_metadata(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_metadata_types types, ntk_string* content_type)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE && (types & NTK_CLIPBOARD_METADATA_CONTENT_TYPE) != 0) {
        const char* type = ntk_string_data(content_type);   /* UTI(Uniform Type Identifier) */
        (void)type;
    }
    /* 일반 텍스트이면 READ_NOT_ALLOWED 또는 DETECTION_FAILED: 메타데이터 없음. */
    ntk_string_free(content_type);                          /* CONTENT_TYPE이 없으면 NULL */
}

ntk_clipboard_patterns patterns = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_LINK |
                                  NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS;
ntk_clipboard_patterns all = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH |
                             NTK_CLIPBOARD_PATTERN_NUMBER | NTK_CLIPBOARD_PATTERN_LINK |
                             NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS | NTK_CLIPBOARD_PATTERN_PHONE_NUMBER |
                             NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS | NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT |
                             NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER | NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT |
                             NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER;

/* 콘텐츠를 읽지 않음: 확인 창 없음. */
uint64_t request_id = 0;
ntk_clipboard_error error = ntk_clipboard_detect_patterns_async(patterns, NULL, &on_patterns, NULL, NULL,
                                                                &request_id);

/* 콘텐츠를 읽습니다: macOS가 사용자에게 물을 수 있습니다. 응답 대기를 멈추려면 취소합니다. */
uint64_t values_request = 0;
error = ntk_clipboard_detect_values_async(all, NULL, &on_values, NULL, NULL, &values_request);
/* 어느 스레드에서든, 언제든. */
error = ntk_clipboard_cancel_detection(values_request);

/* NULL out_request_id: 감지를 취소할 수 없습니다. */
error = ntk_clipboard_detect_metadata_async(NULL, &on_metadata, NULL, NULL, NULL);
```

<!-- id: change-events src: 0d51938c -->
### 변경 이벤트

`ntk_clipboard_add_change_listener_async`는 페이스트보드 하나의 감시를 시작하며, `changes.add`의 C 형태입니다. 각 리스너는 자신의 스코프와 간격을 가진 독립된 등록이며, 한 스코프는 그 리스너들 중 가장 짧은 간격으로 폴링됩니다. 간격 0은 기본값(0.5초)입니다. 음수, NaN, 60을 넘는 값은 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`입니다. Swift API와 마찬가지로 앱이 비활성이 되면 폴링이 멈추고, 그동안 일어난 변경은 앱이 돌아왔을 때 이벤트 하나로 도착합니다. 앱이 이미 비활성인 상태에서 시작한 폴링은 멈추지 않습니다.

수락된 호출은 리스너를 `out_listener`에 쓰고, 나중에 첫 이벤트보다 먼저 메인 스레드에서 `done`을 한 번 호출합니다.

| `done`이 받는 값 | 그 뒤 |
|---|---|
| `NTK_CLIPBOARD_ERROR_NONE` | 리스너를 제거할 때까지 이벤트가 옵니다. `release`는 제거한 뒤에 옵니다 |
| `NTK_CLIPBOARD_ERROR_UNAVAILABLE`(스코프를 해석할 수 없음) 등의 에러 | 이벤트는 오지 않습니다. `release`는 `done` 뒤에 옵니다 |
| `NTK_CLIPBOARD_ERROR_CANCELED`(감시가 시작되기 전에 제거됨) | 이벤트는 오지 않습니다. `release`는 `done` 뒤에 옵니다 |

`NULL`이 아닌 `out_listener`마다 `ntk_clipboard_listener_remove`를 한 번 호출해 주세요. `done`이 실패를 보고한 뒤에도 마찬가지입니다. 메인 스레드에서 제거하면 리스너는 더 이상 이벤트를 받지 않습니다. 다른 스레드에서 제거하면 `release`가 실행될 때까지 이벤트가 올 수 있으므로, `user_data`는 `release`에서 해제해 주세요.

`ntk_clipboard_check_foreground_change_async`는 변경 횟수를 같은 스코프의 마지막 확인(자신의 확인이든 변경 리스너의 확인이든)과 비교합니다(포그라운드 여부는 보지 않습니다). **스코프의 첫 확인은 1을 줍니다.** 리스너와 함께가 아니라 리스너 대신 사용해 주세요.

```c
static void NTK_CALL on_clipboard_changed(void* user_data, ntk_clipboard_change* change)
{
    /* 메인 스레드에서. change는 받는 쪽이 소유합니다. */
    ntk_clipboard_scope_kind kind = ntk_clipboard_change_scope_kind(change);   /* NULL이면 -1 */
    const char* name = ntk_clipboard_change_scope_name(change, NULL);           /* 일반 페이스트보드이면 NULL */
    int64_t change_count = ntk_clipboard_change_count(change);
    (void)kind; (void)name; (void)change_count;
    ntk_clipboard_change_free(change);
}

static void NTK_CALL on_listening(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 첫 번째 이벤트 전에 한 번: 감시가 시작되었으면 NONE입니다. */
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* 메인 스레드에서 한 번, 또는 호출이 거부되었으면 호출한 스레드에서. 여기서 user_data를 해제합니다. */
}

static void NTK_CALL on_foreground_change(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                          int32_t changed)
{
    /* 변경 횟수가 마지막 확인과 다르면(그리고 첫 번째 확인이면) changed는 1입니다. */
}

void* state = NULL;   /* user_data로 돌려받는 자신의 상태 */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener_async(NULL, 0.0, &on_clipboard_changed,
                                                                    &on_listening, state,
                                                                    &release_listener_state, &listener);

/* 나중에, 호출이 써 준 리스너마다 한 번. NULL은 아무것도 하지 않으며, 이 뒤로 핸들은 무효입니다. */
ntk_clipboard_listener_remove(listener);
listener = NULL;

/* 리스너가 없으면: 앱이 포그라운드로 돌아올 때. */
error = ntk_clipboard_check_foreground_change_async(NULL, &on_foreground_change, NULL, NULL);
```

<!-- id: error-values src: 4719ae77 -->
### 에러 값

`ntk_clipboard_error`는 읽기용 함수, `_free` 함수, `ntk_clipboard_listener_remove`를 제외한 위의 모든 함수의 반환 값이며, 모든 콜백의 `error`입니다. 반환 값은 호출이 수락되었는지를, 콜백은 수락된 작업이 어떻게 끝났는지를 나타냅니다. 값은 늘어날 수 있으므로 `default` 분기를 작성해 주세요.

| 값 | 이름 | 위치 | 조건 | Swift `errorCode` |
|---|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | 둘 다 | 수락됨 / 성공 | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | 반환 값 | `NULL` 콜백 또는 필수 인수, 잘못된 UTF-8, 2.0.0의 크기보다 작거나 4096보다 큰 `struct_size`, 0이 아닌 예약 필드, 범위를 벗어난 스코프 종류나 패턴 비트, `GENERAL`에 지정한 이름, `NAMED`나 `UNIQUE`에 지정한 `NULL` 또는 빈 이름(생성할 때는 `UNIQUE`에 지정한 이름), 한 항목에 두 번 있는 같은 타입, 개수가 0인 `NULL`이 아닌 타입 배열, 0 미만이거나 60을 넘거나 NaN인 간격 | 1512, 1523(여기서 먼저 검사합니다) |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | 둘 다 | 반환 값: 이 버전이 모르는 구조체 부분에 0이 아닌 바이트가 있습니다. 콜백: macOS 15.4 미만에서 감지했습니다 | 1513 |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | 콜백 | 분류되지 않은 실패 | 1599 |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | 반환 값 | `item_count`가 0 | 1501 |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | 반환 값 | 어떤 항목의 `representation_count`가 0 | 1502 |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | 콜백 | 이름 있는 페이스트보드 또는 고유 페이스트보드를 해석할 수 없습니다 | 1507 |
| 10 | `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` | 콜백 | `ntk_clipboard_detect_values_async`에서 사용자가 붙여넣기를 거부했습니다. `ntk_clipboard_detect_metadata_async`가 설명할 수 없는 내용인 경우 | 1514 |
| 12 | `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` | 반환 값 | `patterns`가 0 | 1503 |
| 13 | `NTK_CLIPBOARD_ERROR_INVALID_TYPE` | 콜백 | 형식이 올바르지 않은 타입 식별자 | 1504 |
| 14 | `NTK_CLIPBOARD_ERROR_INVALID_NAME` | 콜백 | 라이브러리가 사용할 수 없는 페이스트보드 이름 | 1505 |
| 18 | `NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE` | 콜백 | 100 MiB를 넘는 표현, 또는 200 MiB를 넘는 내용 | 1506 |
| 22 | `NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL` | 콜백 | 일반 페이스트보드나 다른 표준 페이스트보드를 삭제하려 했습니다 | 1508 |
| 27 | `NTK_CLIPBOARD_ERROR_CANCELED` | 콜백 | `ntk_clipboard_cancel_detection`. `done`에서는 감시가 시작되기 전에 제거된 리스너 | 1524(`cancelled`. C 이름은 L이 하나입니다) |
| 29 | `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` | 콜백 | 그 밖의 이유로 감지에 실패했습니다 | 1515 |
| 30 | `NTK_CLIPBOARD_ERROR_WRITE_REJECTED` | 콜백 | 페이스트보드가 쓰기 또는 추가를 거부했습니다 | 1509, 1510 |
| 31 | `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST` | 콜백 | 소유권의 변경 횟수가 나온 쓰기 뒤에 다른 무언가가 페이스트보드에 썼습니다 | 1511 |

macOS에서 반환되지 않는 값: 2(`NOT_INITIALIZED`), 5(`OUT_OF_MEMORY`), 8, 11, 15, 16, 17, 19, 20, 21, 23, 25, 26. 24(`LOAD_FAILED`)와 28(`TIMED_OUT`)은 붙여넣기 버튼만 보고하는 1521과 1522의 C 이름이므로, 이것들도 C ABI에서는 오지 않습니다.

<!-- id: swift-api-equivalents src: 3341e59d -->
### Swift API와의 대응

| Swift API | C ABI |
|---|---|
| `MacClipboardManager.shared` | 없음. 함수는 전역이며 `shared`를 사용합니다 |
| `PasteboardScope` | `ntk_clipboard_scope`(`NULL`은 `.general`) |
| `createPasteboard` / `removePasteboard` | `ntk_clipboard_create_request`를 넘기는 `ntk_clipboard_create_pasteboard_async`(종류와 이름이 돌아오며, 이름은 `ntk_string`) / `ntk_clipboard_remove_pasteboard_async` |
| `copy` / `append` / `clear` | `ntk_clipboard_copy_async` / `_append_async` / `_clear_async`(콜백이 변경 횟수를 받습니다) |
| `ClipboardContent`, `ClipboardItemData` | `ntk_clipboard_write_content`, `ntk_clipboard_item`, `ntk_clipboard_representation` |
| `ClipboardCopyOptions` | `ntk_clipboard_write_options`(`not_local_only`) |
| `PasteboardOwnership` | `ntk_clipboard_ownership`(스코프와 변경 횟수) |
| `read`와 `ClipboardReadResult` | `ntk_clipboard_read_async`와 `ntk_clipboard_read_result_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_data` / `_free` |
| `readData` | `ntk_clipboard_read_data_async`와 `ntk_bytes_data` / `ntk_bytes_size` / `ntk_bytes_free` |
| `snapshot`과 `ClipboardSnapshot` | `ntk_clipboard_get_snapshot_async`와 `ntk_clipboard_snapshot_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_matching_count` / `_matching_at` / `_free` |
| `accessBehavior` | `ntk_clipboard_get_access_behavior_async` |
| `detectPatterns(_:scope:requestBox:)` | `NTK_CLIPBOARD_PATTERN_*` 비트를 넘기는 `ntk_clipboard_detect_patterns_async` |
| `detectValues(_:scope:requestBox:)`와 `ClipboardDetectedValues` | `ntk_clipboard_detect_values_async`와 JSON 객체 |
| `detectMetadata(scope:requestBox:)`와 `ClipboardDetectedMetadata` | `ntk_clipboard_detect_metadata_async`(`NTK_CLIPBOARD_METADATA_*` 비트와 콘텐츠 타입) |
| `RequestBox` / `cancelLoad(_:)` | `out_request_id`에 쓰인 요청 ID / `ntk_clipboard_cancel_detection` |
| `changes.add` / `changes.remove`와 `ClipboardChangeEvent` | `ntk_clipboard_add_change_listener_async` / `ntk_clipboard_listener_remove`와 `ntk_clipboard_change_scope_kind` / `_scope_name` / `ntk_clipboard_change_count` / `ntk_clipboard_change_free` |
| `startObserving` / `stopObserving` | 없음. 변경 리스너를 사용합니다 |
| `checkForegroundChange` | `ntk_clipboard_check_foreground_change_async` |
| `makePasteButton` | 없음 |
| `MacClipboardManager(limits:)` | 없음. `shared`의 기본값을 사용합니다 |
| `ClipboardError.errorCode` | `ntk_clipboard_error`(위의 표) |
