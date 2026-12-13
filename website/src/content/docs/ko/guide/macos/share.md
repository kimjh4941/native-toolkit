---
title: "Share 기능 (macOS)"
sidebar:
  label: "Share 기능"
  order: 13
translation:
  intro: "0be4a831"
---

macOS에는 두 가지 공유 방법이 있습니다. 사용자가 서비스를 고르는 **피커**(`NSSharingServicePicker`)와, 피커 없이 하나의 서비스를 실행하는 **이름으로 지정한 서비스**(`NSSharingService`)입니다. 후자는 예를 들어 수신자와 제목을 채운 Mail을 실행합니다. 텍스트·URL·이미지·파일을 단독으로 또는 한 번의 공유에 섞어서 공유할 수 있습니다. macOS 라이브러리 2.0.0은 하나의 구현을 두 가지 공개 API로 제공합니다. 샘플 앱(`MacLibraryExample`)은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | 산출물 |
|---|---|---|---|
| Swift API | `MacShareManager` | `import MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_share_*` | `<NativeToolkitC/Share.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`. `mac-native-toolkit-{{lib.macos}}.xcframework`와 함께 임베드합니다 |

- 산출물: `dist/{{release}}/mac/`에 두 xcframework와 C 헤더(`include/NativeToolkitC/*.h`)가 있습니다.
- 최소 macOS: 15.0입니다. 라이브러리를 호출하는 Swift 코드는 Xcode 26.3 이상으로 빌드합니다.
- 지원 범위: 전송 전용입니다. 공유 수신(Share Extension)은 포함되지 않습니다.
- 1.x에서 마이그레이션하는 경우: [macOS 라이브러리를 2.0.0으로 마이그레이션](migrate-2-0.md)을 참조하십시오. 공유와 관련된 변경은 다음과 같습니다.
  - 콜백 형식의 완료 핸들러는 `@MainActor @Sendable`이며 메인 스레드에서 실행됩니다.
  - `ShareError`의 케이스가 바뀌었습니다. `presentationFailed`는 `Error` 대신 `FailureDetail`을 담고, `unknown(Error)`는 없어졌으며, `invalidItem`, `notForeground`, `noPresenter`가 추가되었습니다([에러 처리](#error-handling) 참조).
  - 피커는 라이브러리의 다이얼로그 및 패널과 같은 하나의 큐에서 기다리며([다이얼로그 뒤의 공유](#share-after-a-dialog) 참조), 공유는 서비스의 결과를 시간 제한 없이 기다립니다([스레드와 표시](#threads-and-presenting) 참조).
  - `ShareRepository`를 직접 구현한 앱의 경우, 이 프로토콜은 이제 `Sendable`을 요구합니다.
  - 2.0.0에서 추가된 것: `share(content:presenter:anchor:completion:)`과 그 `async` 형식, `shareViaService(content:serviceName:presenter:completion:)`과 그 `async` 형식, 그리고 타입 `PresenterSelection`과 `ShareAnchor`입니다. `shareViaService(content:serviceName:)`(`async`)와 `share(content:serviceName:completion:)`은 사용 중단(deprecated)되었습니다.

아래 섹션은 샘플 앱의 Share 화면 순서를 따릅니다. 마지막의 [C ABI](#c-abi)에서는 같은 작업을 C에서 수행하는 방법을 설명합니다.

<!-- id: macsharemanager src: 538d1cff -->
## MacShareManager

`MacShareManager.shared`는 공유의 진입점입니다. 매니저는 `Sendable`이므로 어느 스레드에서나 호출할 수 있습니다.

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ShareSampleView")

let shareManager = MacShareManager.shared
```

| 멤버 | 설명 |
|---|---|
| `share(content:presenter:anchor:completion:)` | 피커를 표시하고 `Result<ShareResult, ShareError>`를 `completion`에 알립니다. `presenter`의 기본값은 `.keyOrMainWindow`, `anchor`의 기본값은 `.presenter`입니다 |
| `share(content:presenter:anchor:) async throws(ShareError) -> ShareResult` | 같은 작업을 `async` 호출로 합니다. 이 형식을 고르려면 `presenter:` 또는 `anchor:`를 전달하십시오(아래 참조) |
| `shareViaService(content:serviceName:presenter:completion:)` | 이름으로 지정한 서비스를 피커와 같은 규칙으로 실행합니다. 같은 큐에서 기다리고, `presenter`를 검사하며, 한 번에 하나만 공유합니다. `presenter`에는 기본값이 없습니다 |
| `shareViaService(content:serviceName:presenter:) async throws(ShareError) -> ShareResult` | 같은 작업을 `async` 호출로 합니다 |
| `canPerform(content:serviceName:) async throws -> Bool` | 이름으로 지정한 서비스가 존재하고 그 콘텐츠를 공유할 수 있는지 반환합니다. 아무것도 표시하지 않습니다 |
| `share(content:) async throws -> ShareResult` | 1.x의 `async` 형식입니다. 키 윈도우 또는 메인 윈도우의 콘텐츠 뷰에 피커를 표시합니다. 윈도우가 없으면 `ShareError.noAnchorView`입니다 |
| `share(content:completion:)` | 1.x의 콜백 형식으로, `(isSuccess, completed, serviceName, errorMessage)`를 알립니다. 피커는 `share(content:)`와 같습니다 |
| `shareViaService(content:serviceName:) async throws`(사용 중단) | 1.x의 이름으로 지정한 서비스입니다. 즉시 실행되며, 큐에서 기다리지 않고 윈도우도 검사하지 않습니다. 다른 공유가 표시되거나 실행되는 동안에는 `ShareError.alreadyInProgress`로 실패합니다(아직 큐에서 기다리는 공유는 해당하지 않습니다) |
| `share(content:serviceName:completion:)`(사용 중단) | 같은 작업을 1.x의 콜백으로 합니다 |

`content`만 전달한 `share(content:)`는 1.x의 `async` 형식을 호출하며, 이 형식은 `any Error`를 던집니다(항상 `ShareError`입니다). 샘플의 피커 버튼은 이 형식을 사용합니다. `presenter:`나 `anchor:`를 전달하는 호출은 `ShareError`만 던지는 2.0.0 형식을 호출합니다. 새 코드에서는 타입이 지정된 `ShareError`를 받을 수 있도록 `share(content:presenter:anchor:)`(또는 그 완료 핸들러 형식)를 호출하십시오. `share(content:)`는 1.x용으로 작성한 코드를 위해 남아 있습니다.

모델 타입은 `MacLibrary` 모듈에 있습니다.

| 타입 | 내용 |
|---|---|
| `ShareContent` | `items`(`[ShareItem]`, 비어 있으면 안 됨), `recipients`와 `subject`(이름으로 지정한 서비스가 사용하며, 피커는 사용하지 않음), `excludedServiceTitles`(피커만 사용). `items` 외에는 모두 기본값이 있습니다 |
| `ShareItem` | `.text(String)`, `.url(String)`, `.imageFile(path:)`, `.file(path:)` |
| `ShareResult` | `completed`(사용자가 피커를 닫거나 서비스를 취소한 경우 `false`)와 `serviceName`(선택된 서비스의 표시 제목 `NSSharingService.title` 또는 `nil`) |
| `ShareError` | [에러 처리](#error-handling)를 참조하십시오 |
| `PresenterSelection` | 피커를 표시할 윈도우를 고르는 방법입니다. [윈도우 선택](#choosing-the-window)을 참조하십시오 |
| `ShareAnchor` | 피커가 나타나는 위치입니다. `.presenter`(선택된 윈도우의 콘텐츠 뷰, 기본값) 또는 `.view(_:rect:)`입니다. [뷰를 앵커로 공유](#share-anchored-to-a-view)를 참조하십시오 |

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager.webp" alt="Example_MacShareManager" width="800" />
</p>

<!-- id: setup src: 0ecddf15 -->
## 설정

<!-- id: add-the-library src: 0d607782 -->
### 라이브러리 추가

1. `mac-native-toolkit-{{lib.macos}}.xcframework`를 Xcode 프로젝트에 추가하고, 타깃의 Frameworks, Libraries, and Embedded Content에서 "Embed & Sign"으로 설정합니다([지원 플랫폼: macOS](index.md#supported-platform-macos-arm64-x86-64) 참조).
2. 공유하는 파일에서 모듈을 임포트합니다.

```swift
import MacLibrary
```

공유에는 초기화가 필요하지 않습니다.

<!-- id: threads-and-presenting src: cfa83571 -->
### 스레드와 표시

- 모든 메서드는 어느 스레드에서나 호출할 수 있습니다. 각 콜백 형식의 완료 핸들러는 모든 경로(검증 실패 포함)에서 메인 스레드에서 정확히 한 번 실행되며, 호출 안에서 실행되는 일은 없습니다. `async` 형식은 공유가 끝나면 반환합니다.
- 사용자가 피커를 닫거나 선택한 서비스를 취소하는 것은 에러가 아닙니다. 결과의 `completed`가 `false`가 됩니다.
- 공유는 취소할 수 없습니다. 공유를 기다리는 `Task`를 취소해도 공유는 끝나지 않습니다.
- 피커는 버튼 클릭 같은 사용자 동작에 대한 응답으로 표시하십시오. 라이브러리는 클릭 후 메인 큐에서 피커를 시작하며, 샘플의 버튼도 이렇게 표시합니다.
- 진행 중인 공유는 한 번에 하나입니다. 다른 공유가 기다리고 있거나, 표시되어 있거나, 그 서비스가 아직 결과를 알리지 않은 동안에 요청한 공유는 `ShareError.alreadyInProgress`로 한 번 완료됩니다. [동시에 두 번 공유](#two-shares-at-once)를 참조하십시오.
- 피커는 라이브러리의 다이얼로그 및 패널과 같은 하나의 큐에서 기다립니다. [다이얼로그 뒤의 공유](#share-after-a-dialog)를 참조하십시오.
- 앱 자체의 모달 윈도우(앱의 `NSAlert`나 패널)가 열려 있는 동안에는 피커가 표시되지 않습니다. 2.0.0 형식은 `ShareError.noPresenter`로, 1.x 형식은 `ShareError.noAnchorView`로 실패합니다. 앱의 모달 윈도우가 닫힌 뒤에 공유하십시오.
- 공유는 사용자가 피커를 닫거나, 선택한 서비스가 결과를 알리면 끝납니다. 라이브러리는 그 결과를 시간 제한 없이 기다립니다. 계약 범위 밖이며 알려진 약점은 다음과 같습니다.
  - 결과를 알리지 않는 서비스가 있으면 그 공유가 계속 진행 중으로 남고, 이후의 모든 공유가 `alreadyInProgress`로 실패합니다. 다이얼로그와 패널은 막히지 않습니다. 피커는 닫힐 때 큐의 차례를 돌려주기 때문입니다. macOS 26에서는 그런 서비스가 발견되지 않았습니다(Mail과 Copy를 확인했습니다). 공유가 끝나지 않으면 사용자에게 서비스의 윈도우를 닫도록 안내하십시오.
  - 결과를 알린 서비스가 나중의 공유의 서비스가 실행되는 동안 두 번째로 알리는 경우, 그 두 번째 알림은 나중의 공유의 결과와 구별할 수 없습니다.
- 파일과 이미지는 경로로 전달합니다. 샌드박스 앱에서는 앱이 그 경로를 읽을 수 있어야 합니다(예: 앱의 컨테이너 안의 파일, 또는 프로세스가 살아 있는 동안 사용자가 열기 패널에서 고른 파일).

아래 예제는 샘플과 마찬가지로 `async` 형식을 사용합니다. SwiftUI `Button`의 액션은 동기이므로 각 호출은 `Task` 안에서 실행합니다.

<!-- id: picker-basic src: e45e7679 -->
## 피커 - 기본

<!-- id: share-text src: eef5aff7 -->
### 텍스트 공유

```swift
Task {
    do {
        let result = try await MacShareManager.shared.share(
            content: ShareContent(items: [.text("Shared from MacLibraryExample")])
        )
        // completed == false: 사용자가 피커를 닫았거나 서비스를 취소함
        logger.debug("completed: \(result.completed, privacy: .public), service: \(result.serviceName ?? "nil", privacy: .public)")
    } catch let error as ShareError {
        // 에러 처리 참조
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    } catch {
        // share(content:)는 ShareError만 던집니다
    }
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareText.webp" alt="Example_MacShareManager_ShareText" width="800" />
</p>

<!-- id: share-url src: 73e3e2f8 -->
### URL 공유

URL은 문자열로 전달하며, 라이브러리가 양 끝의 공백을 제거한 뒤 검사합니다. `http`와 `https`는 호스트가 필요하고, `file`은 파일 URL이어야 합니다. 그 밖의 문자열은 빈 문자열을 포함해 `ShareError.invalidURL`로 실패합니다.

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.url("https://www.apple.com")])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareURL.webp" alt="Example_MacShareManager_ShareURL" width="800" />
</p>

<!-- id: share-image src: 4ec1f287 -->
### 이미지 공유

`.imageFile(path:)`는 로컬 이미지 파일의 전체 경로를 받습니다. 라이브러리는 이를 `NSImage`로 불러오며, 불러오지 못하면 `ShareError.imageLoadFailed`로 실패합니다. 에셋 카탈로그의 이미지에는 경로가 없으므로, 샘플은 `test-image` 에셋을 임시 PNG 파일로 렌더링합니다.

```swift
guard let image = NSImage(named: "test-image"),
      let tiffData = image.tiffRepresentation,
      let bitmap = NSBitmapImageRep(data: tiffData),
      let pngData = bitmap.representation(using: .png, properties: [:])
else { return }

let imageURL = FileManager.default.temporaryDirectory
    .appendingPathComponent("share-sample-image-\(UUID().uuidString).png")

Task {
    try pngData.write(to: imageURL)
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.imageFile(path: imageURL.path)])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareImage.webp" alt="Example_MacShareManager_ShareImage" width="800" />
</p>

<!-- id: share-file src: aa5d89c4 -->
### 파일 공유

`.file(path:)`는 로컬 파일의 전체 경로를 받습니다. 라이브러리는 파일이 존재하는지 확인하고(없으면 `ShareError.fileNotFound`) 파일 URL로 공유합니다.

```swift
let fileURL = FileManager.default.temporaryDirectory.appendingPathComponent("share-sample.txt")

Task {
    try "Shared from MacLibraryExample.".write(to: fileURL, atomically: true, encoding: .utf8)
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.file(path: fileURL.path)])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareFile.webp" alt="Example_MacShareManager_ShareFile" width="800" />
</p>

<!-- id: picker-multiple src: d834a1a0 -->
## 피커 - 여러 항목

<!-- id: share-multiple-images src: f89f95c0 -->
### 여러 이미지 공유

`items`에는 여러 항목을 넣을 수 있으므로 여러 이미지를 한 번에 공유할 수 있습니다. 샘플은 하나의 이미지 에셋을 두 개의 임시 파일로 렌더링합니다.

```swift
let imagePaths: [String] = /* full paths of local image files */

Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: imagePaths.map { .imageFile(path: $0) })
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareMultipleImages.webp" alt="Example_MacShareManager_ShareMultipleImages" width="800" />
</p>

<!-- id: share-multiple-files src: 97dd1088 -->
### 여러 파일 공유

```swift
let fileURLs: [URL] = /* local file URLs */

Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: fileURLs.map { .file(path: $0.path) })
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareMultipleFiles.webp" alt="Example_MacShareManager_ShareMultipleFiles" width="800" />
</p>

<!-- id: share-text-and-url src: 1ef4986c -->
### 텍스트와 URL 공유

종류가 다른 항목(텍스트, URL, 이미지, 파일)을 한 번의 공유에 섞을 수 있습니다.

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [
            .text("Check this out"),
            .url("https://www.apple.com")
        ])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareTextAndURL.webp" alt="Example_MacShareManager_ShareTextAndURL" width="800" />
</p>

<!-- id: picker-filter src: 154592e0 -->
## 피커 - 필터

<!-- id: share-excluding-services src: 48186ffc -->
### 특정 서비스 제외하고 공유

`excludedServiceTitles`는 표시 제목(`NSSharingService.title`)으로 서비스를 피커에서 숨깁니다. 이는 최선의 노력(best-effort)입니다. 피커가 노출하는 서비스에는 안정적인 식별자가 없고 제목은 현지화될 수 있으므로, 모든 환경에서 제목이 일치한다고는 할 수 없습니다. 정확한 제어가 필요한 경우에는 대신 이름으로 지정한 서비스를 실행하십시오([개별 서비스 직접 실행](#direct-service) 참조).

라이브러리 밖에서 만든 서비스의 제목이 U+0000을 포함하는 경우는 지원하지 않습니다. 제외가 그 제목과 일치하는지는 검증되지 않았습니다(그런 서비스는 알려져 있지 않습니다).

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(
            items: [.url("https://www.apple.com")],
            excludedServiceTitles: ["Add to Reading List"]
        )
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareExcludingServices.webp" alt="Example_MacShareManager_ShareExcludingServices" width="800" />
</p>

<!-- id: direct-service src: bdab7b14 -->
## 개별 서비스 직접 실행

<!-- id: share-via-mail src: a4a9b9a9 -->
### Mail 직접 실행으로 공유

`shareViaService(content:serviceName:presenter:)`는 피커 없이 하나의 서비스를 실행합니다. `serviceName`은 `"com.apple.share.Mail.compose"` 같은 `NSSharingService.Name`의 원시 값입니다. `recipients`와 `subject`는 서비스에 전달됩니다. 피커는 이들을 사용하지 않으며, 이름으로 지정한 서비스는 `excludedServiceTitles`를 사용하지 않습니다.

요청은 피커의 규칙을 따릅니다. 라이브러리의 큐에서 기다리고, 서비스가 시작되기 전에 `presenter`를 검사하며(`.applicationModal`은 `noPresenter`로, `.foreground`는 앱이 백그라운드에 있으면 `notForeground`로 실패합니다), 다른 공유가 완료되지 않은 동안에는 `alreadyInProgress`로 완료됩니다. 알 수 없는 이름이거나 그 콘텐츠를 공유할 수 없는 서비스이면 `ShareError.serviceUnavailable`로 실패합니다. 서비스는 시작될 때 큐의 차례를 돌려주므로, 서비스가 실행되는 동안에도 다이얼로그를 열 수 있습니다.

```swift
Task {
    do {
        let result = try await MacShareManager.shared.shareViaService(
            content: ShareContent(
                items: [.text("Body text")],
                recipients: ["test@example.com"],
                subject: "Sample Subject"
            ),
            serviceName: "com.apple.share.Mail.compose",
            presenter: .keyOrMainWindow
        )
        logger.debug("completed: \(result.completed, privacy: .public)")
    } catch {
        // 2.0.0 형식은 ShareError만 던집니다. 코드를 로그에 남깁니다. 일부 케이스의 값에는 URL, 경로, 이름이 들어 있습니다.
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareViaMail.webp" alt="Example_MacShareManager_ShareViaMail" width="800" />
</p>

사용 중단된 `shareViaService(content:serviceName:)`와 `share(content:serviceName:completion:)`은 1.x와 마찬가지로 서비스를 즉시 실행합니다. 큐에서 기다리지 않으며 윈도우도 검사하지 않습니다. 다른 공유가 표시되거나 실행되는 동안에는 `alreadyInProgress`로 실패하며, 아직 큐에서 기다리는 공유는 이들을 막지 않습니다. `.keyOrMainWindow`(피커가 사용하는 윈도우) 또는 `.foreground`를 사용하는 위의 형식으로 옮기십시오.

<!-- id: check-if-a-service-can-perform src: c0d5823f -->
### 서비스 실행 가능 여부 확인

`canPerform(content:serviceName:)`은 이름으로 지정한 서비스가 존재하고 그 콘텐츠를 공유할 수 있는지 알려 줍니다. 예를 들어 사용자가 클릭하기 전에 버튼을 활성화할 때 사용합니다. 아무것도 표시하지 않으며 큐에도 들어가지 않습니다. 콘텐츠를 변환할 수 없으면 항목 에러(`invalidURL`, `imageLoadFailed`, `fileNotFound`)를 던지고, 알 수 없는 이름에는 `false`를 반환합니다.

```swift
Task {
    let canPerform = try await MacShareManager.shared.canPerform(
        content: ShareContent(items: [.text("Body text")]),
        serviceName: "com.apple.share.Mail.compose"
    )
    logger.debug("canPerform: \(canPerform, privacy: .public)")
}
```

<!-- id: error-handling src: ddf54ecf -->
## 에러 처리

2.0.0 형식은 `ShareError`를 던지며, `Result`를 받는 콜백 형식은 이를 `.failure`로 알립니다. 사용자가 피커를 닫는 것은 에러가 아닙니다(`completed == false`). 모든 케이스에는 안정적인 `errorCode`가 있으며, 임의의 시스템 `Error`를 담는 케이스는 없습니다.

| 에러 | `errorCode` | 발생 조건 | `errorMessage` |
|---|---|---|---|
| `noValidItems` | 1401 | `items`가 비어 있음 | `No shareable items were provided.` |
| `invalidURL(String)` | 1402 | `.url` 항목이 유효한 `http`, `https`, `file` URL이 아님 | `Invalid URL: <value>.` |
| `imageLoadFailed(path:)` | 1403 | `.imageFile` 항목의 이미지를 불러올 수 없음 | `Failed to load image at path: <path>.` |
| `fileNotFound(path:)` | 1404 | `.file` 항목의 파일이 존재하지 않음 | `File not found at path: <path>.` |
| `noAnchorView` | 1405 | 1.x 형식이 키 윈도우나 메인 윈도우를 찾지 못했거나, 앱의 모달 윈도우가 열려 있었음. 또는 `ShareAnchor.view(_:rect:)`의 클로저가 `nil`을 반환함 | `No key window available to anchor the sharing picker.` |
| `serviceUnavailable(name:)` | 1406 | 이름으로 지정한 서비스를 알 수 없거나 그 항목을 공유할 수 없음 | `Sharing service unavailable: <name>.` |
| `presentationFailed(FailureDetail)` | 1407 | 서비스가 에러를 알림. `FailureDetail`에 그 `domain`과 `code`가 들어 있음 | `Failed to share: <domain> <code>.` |
| `alreadyInProgress` | 1408 | 다른 공유가 수락되었고 아직 완료되지 않음 | `A share operation is already in progress.` |
| `invalidItem` | 1409 | C ABI가 읽을 수 없었던 항목. Swift API는 알리지 않음 | `An item cannot be shared.` |
| `notForeground` | 1410 | `presenter`가 `.foreground`이고 앱이 포그라운드에 있지 않음 | `The app is not in the foreground.` |
| `noPresenter` | 1411 | 2.0.0 형식이 윈도우를 찾지 못했거나, 앱의 모달 윈도우가 열려 있었거나, `presenter`가 `.applicationModal`이었음 | `No window to anchor the sharing picker.` |

`errorDescription`(따라서 `localizedDescription`)도 같은 문장입니다. 문장은 로그용의 고정된 영어 문장입니다. `invalidURL`, `imageLoadFailed`, `fileNotFound`, `serviceUnavailable`의 문장에는 전달한 값이 들어가므로, 그 값이 비공개인 곳에서는 로그에 남기지 마십시오.

1.x에서 바뀐 점: `presentationFailed`는 `Error` 대신 `FailureDetail`을 담고, `unknown(Error)`(1499)는 없어졌으며, `invalidItem`, `notForeground`, `noPresenter`가 추가되었습니다. 1.x의 케이스에 맞춰 작성한 `switch`는 더 이상 컴파일되지 않습니다. 라이브러리는 library evolution을 사용해 빌드되므로, 라이브러리의 열거형에 대한 `switch`는 모든 케이스를 나열하더라도 `@unknown default` 분기가 필요합니다.

샘플의 Error 섹션은 빈 목록, 잘못된 URL, 없는 파일, 없는 이미지를 공유하고, 알 수 없는 서비스를 실행합니다.

```swift
Task {
    do {
        _ = try await MacShareManager.shared.share(
            content: ShareContent(items: [.file(path: "/nonexistent/share-missing.txt")])
        )
    } catch let error as ShareError {
        switch error {
        case .noValidItems, .invalidURL, .imageLoadFailed, .fileNotFound, .invalidItem:
            // 콘텐츠를 공유할 수 없으므로 아무것도 표시되지 않음
            break
        case .noAnchorView, .noPresenter, .notForeground:
            // 피커를 표시할 윈도우가 없음
            break
        case .alreadyInProgress:
            // 다른 공유가 아직 완료되지 않음
            break
        case .serviceUnavailable:
            // 알 수 없거나 항목을 공유할 수 없는 이름 지정 서비스
            break
        case .presentationFailed(let detail):
            logger.error("domain: \(detail.domain, privacy: .public), code: \(detail.code, privacy: .public)")
        @unknown default:
            break
        }
    } catch {
        // share(content:)는 ShareError만 던집니다
    }
}

Task {
    do {
        _ = try await MacShareManager.shared.shareViaService(
            content: ShareContent(items: [.text("Body text")]),
            serviceName: "invalid.service",
            presenter: .keyOrMainWindow
        )
    } catch {
        // ShareError.serviceUnavailable(name: "invalid.service"), errorCode 1406
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

`share(content:completion:)`은 실패를 `isSuccess == false`, `completed == false`, `serviceName == nil`과 함께 위의 메시지를 `errorMessage`로 알립니다.

```swift
MacShareManager.shared.share(
    content: ShareContent(items: [])
) { isSuccess, completed, serviceName, errorMessage in
    // isSuccess == false, errorMessage == "No shareable items were provided."
}
```

<!-- id: presenter-and-anchor src: 233db828 -->
## 프레젠터와 앵커

샘플의 2.0.0 API 섹션은 `share(content:presenter:anchor:completion:)`을 사용합니다.

<!-- id: choosing-the-window src: 4d451017 -->
### 윈도우 선택

`PresenterSelection`은 피커를 어느 윈도우에 표시할지, 그리고 먼저 무엇을 검사할지를 정합니다.

| 값 | 윈도우 | 찾지 못한 경우 |
|---|---|---|
| `.keyOrMainWindow`(`share`의 기본값) | 키 윈도우, 없으면 메인 윈도우 | `noPresenter` |
| `.foreground` | 같은 윈도우이며, 앱이 활성 상태이고 윈도우가 보이며 최소화되지 않고 활성 Space에 있어야 함 | `notForeground` |
| `.window(_:)` | 클로저가 반환하는 윈도우. 클로저는 메인 스레드에서 한 번 호출됨 | `noPresenter` |
| `.applicationModal`(다이얼로그의 기본값) | 공유에서는 받지 않음. 피커는 윈도우가 필요한 팝오버이기 때문 | 아무것도 표시하기 전에 항상 `noPresenter` |

윈도우는 콘텐츠 뷰가 있고, 패널도 아니며 열려 있는 모달 세션의 윈도우도 아닐 때 대상이 됩니다. 앱에 윈도우가 여러 개 있으면 사용자가 작업 중인 윈도우를 전달하십시오.

```swift
// NSWindowController나 자신의 윈도우를 아는 뷰에서: 약하게 캡처합니다.
let presenter: PresenterSelection = .window { [weak window] in window }
```

<!-- id: share-anchored-to-a-view src: 40434c95 -->
### 뷰를 앵커로 공유

`ShareAnchor.view(_:rect:)`는 피커를 앱의 뷰(예: 공유를 시작한 버튼)에 붙이며, 위치는 그 뷰의 좌표계에서 `rect`입니다(`nil`이면 뷰의 bounds). 클로저는 피커가 표시되기 직전에 메인 스레드에서 한 번 호출됩니다. 뷰는 약하게(weak) 캡처하십시오. 클로저가 `nil`을 반환하면 공유는 `noAnchorView`로 실패합니다. 뷰를 앵커로 지정하면 `presenter`가 검사하는 윈도우는 그 뷰의 윈도우가 됩니다. 샘플은 표시용 뷰의 오른쪽 절반에 피커를 붙입니다.

```swift
let bounds = holder.view?.bounds ?? .zero
let rect = CGRect(x: bounds.midX, y: bounds.minY, width: bounds.width / 2, height: bounds.height)

MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                             anchor: .view({ [holder] in holder.view }, rect: rect)) { result in
    switch result {
    case .success(let share):
        logger.debug("completed: \(share.completed, privacy: .public)")
    case .failure(let error):
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

`holder`는 표시용 뷰의 `NSView`에 대한 약한 참조를 보관하는 샘플의 작은 `@MainActor` 클래스입니다.

<!-- id: two-shares-at-once src: 3a6767ab -->
### 동시에 두 번 공유

요청은 요청한 순서대로 메인 큐에서 수락됩니다. 한 번의 동작으로 요청한 두 공유 중 먼저 수락된 쪽이 표시되고, 다른 쪽은 수락될 때 결정되어 `alreadyInProgress`(1408)로 한 번 완료되며 시스템에는 도달하지 않습니다. 두 완료 핸들러의 순서는 보장되지 않습니다. 샘플은 두 요청을 서로 다른 뷰에 앵커로 붙이므로, 피커가 어느 요청의 것인지 알 수 있습니다.

```swift
for (request, holder) in [(1, leftAnchor), (2, rightAnchor)] {
    MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                                 anchor: .view({ [holder] in holder.view }, rect: nil)) { result in
        // 둘 중 하나는 .failure(.alreadyInProgress)로 완료됩니다
        logger.debug("request: \(request, privacy: .public)")
    }
}
```

<!-- id: share-after-a-dialog src: e865940b -->
### 다이얼로그 뒤의 공유

피커는 라이브러리의 다이얼로그 및 패널과 같은 하나의 큐에서 기다립니다([다이얼로그 기능](dialog.md) 참조).

- 라이브러리의 다이얼로그나 패널이 열려 있는(또는 기다리는) 동안에 요청한 공유는 그것이 닫힌 뒤에 표시됩니다.
- 피커가 표시되어 있는 동안에 요청한 다이얼로그는 피커가 닫힌 뒤에 열립니다. 사용자가 서비스를 고른 경우에는 그 즉시입니다. 서비스가 실행되는 동안에도 다이얼로그를 열 수 있습니다.

샘플은 한 번의 동작으로 알림 다이얼로그와 공유를 요청합니다. 알림 다이얼로그의 OK를 누른 뒤에 피커가 나타납니다.

```swift
let alert = DialogRequest.alert(title: "The share waits for this dialog", message: nil, style: .informational,
                                buttons: [DialogButton(title: "OK", isDefault: true)],
                                suppression: nil, icon: nil, onHelp: nil)
MacDialogManager.shared.show(alert) { result in
    // 알림 다이얼로그의 응답
}
MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")])) { result in
    // 알림 다이얼로그가 닫힌 뒤에 열린 피커 다음에 옵니다
}
```

<!-- id: not-verified src: 3d46380b -->
## 확인하지 않은 것

다음은 2.0.0에서 확인하지 않았습니다. 앱에서 시험해 보지 않고 의존하지 마세요.

- `shareViaService`로 열리는 Mail 작성 창에 표시되는 받는 사람, 제목, 본문. 테스트에 사용한 가상 머신에는 Mail 계정이 없습니다.
- 이미지를 공유할 때 피커에 표시되는 미리보기. 사람이 보는 확인이 필요하며, 아직 하지 않았습니다.

<!-- id: c-abi src: bbd79d18 -->
## C ABI

- C에서, 그리고 프레임워크의 C 함수를 호출할 수 있는 언어(C#, Rust, Dart 등)에서 같은 공유를 사용하기 위한 API입니다. Swift 코드는 대신 `MacShareManager`를 호출합니다.
- `mac-native-toolkit-capi-{{lib.macos}}.xcframework`(프레임워크 `MacLibraryCApi`)에는 C ABI와 그 헤더 `NativeToolkitC/*.h`가 포함됩니다. C ABI는 Swift API를 호출하므로, 앱에는 같은 릴리스의 두 xcframework를 모두 임베드합니다. 요구 사항과 추가 절차는 매뉴얼 홈의 [지원 플랫폼: macOS](index.md#supported-platform-macos-arm64-x86-64)에, 모든 기능에 공통인 규칙은 [C ABI](index.md#c-abi)에 있습니다.
- 함수는 두 개입니다. `ntk_share_content_async`는 여러 종류가 섞인 항목 배열에 대해 피커를 표시하며, 제외할 서비스 제목을 지정할 수 있습니다. `ntk_share_with_service_async`는 이름으로 지정한 서비스를 수신자와 제목과 함께 실행합니다. 둘 다 결과를 핸들로 반환합니다.
- 모든 함수는 어느 스레드에서나 호출할 수 있으며 메인 스레드를 기다리지 않습니다. 콜백과 수락된 호출의 `release`는 메인 스레드에서 실행되며, 메인 스레드에서 호출한 경우 함수 안에서 실행되는 일은 없습니다. 다른 스레드에서 호출하면 함수가 반환되기 전에 콜백이 도착할 수 있습니다. 콜백과 요청은 `user_data`로 대응시키십시오. 콜백 안에서 블로킹하지 말고, 콜백 밖으로 예외가 나가지 않게 하십시오.
- 공유 함수의 `NTK_SHARE_ERROR_NONE`은 요청이 수락되었음을 뜻합니다. 그 후 콜백이 한 번 호출되고, 이어서 `release`가 호출됩니다. 그 밖의 값은 거부를 뜻합니다. 콜백은 호출되지 않으며, `release`는 호출한 스레드에서 이미 실행되었으므로 `user_data`를 직접 해제하지 마십시오. `NULL` 콜백은 거부됩니다. `release`는 `NULL`이어도 됩니다.
- 라이브러리는 요청(문자열과 항목)을 호출이 반환되기 전에 복사합니다. 문자열은 NUL로 끝나는 UTF-8이며, 잘못된 UTF-8은 `NTK_SHARE_ERROR_INVALID_PARAMETER`로 거부됩니다.
- 0으로 채우고 `struct_size`를 설정한 구조체는 모든 필드가 기본값입니다. 제외 없음, 수신자 없음, 제목 없음(이때 배열은 `NULL`이어도 됩니다)이며 항목도 없으므로, 호출은 `NTK_SHARE_ERROR_EMPTY_CONTENT`로 거부됩니다. `items`와 `item_count`를 설정하십시오. 0으로 채운 `ntk_share_item`은 `value`가 `NULL`인 `NTK_SHARE_ITEM_TEXT`가 되며, 이는 `NTK_SHARE_ERROR_INVALID_PARAMETER`로 거부됩니다. 모든 항목에 `value`가 필요합니다. 예약 필드는 0이어야 하며, 항목 배열의 모든 요소는 같은 `struct_size`를 가집니다.
- 공유에는 포그라운드가 필요합니다. C ABI는 Swift API의 `.foreground`와 같은 윈도우(활성 앱의 키 윈도우 또는 메인 윈도우로, 보이며 최소화되지 않고 활성 Space에 있는 것)를 사용하며, 그 윈도우의 콘텐츠 뷰에 피커를 붙입니다. 백그라운드에서, 또는 윈도우가 없는 앱(메뉴 막대 앱)에서는 콜백에 `NTK_SHARE_ERROR_NOT_FOREGROUND`가 전달됩니다. C ABI는 윈도우도 앵커 뷰도 고를 수 없습니다.
- 공유는 취소할 수 없습니다. 취소 함수도 `CANCELED` 값도 없습니다. 콜백과 `release`(그리고 그와 함께 `user_data`)는 공유가 끝날 때까지, 즉 사용자가 피커를 닫거나 선택한 서비스가 결과를 알릴 때까지 보관됩니다. 결과를 알리지 않는 서비스는 계약 범위 밖입니다. 그 경우 콜백은 오지 않으며, 이후의 공유는 `NTK_SHARE_ERROR_SHOW_FAILED`를 받습니다.
- 결과 핸들(`ntk_share_result*`)은 받는 쪽의 것입니다. 받는 쪽이 콜백 안에서든 나중에든, 어느 스레드에서든 `ntk_share_result_free`로 해제합니다. `ntk_share_result_service_name`이 반환하는 문자열은 핸들을 해제할 때까지 유효합니다. `ntk_share_result_free(NULL)`은 아무것도 하지 않습니다.
- macOS에서 `ntk_last_system_code()`와 콜백의 `system_code`는 항상 0입니다.

<!-- id: building src: ad7b4a05 -->
### 빌드

1. `mac-native-toolkit-{{lib.macos}}.xcframework`와 `mac-native-toolkit-capi-{{lib.macos}}.xcframework`를 앱 타깃에 추가하고 둘 다 "Embed & Sign"으로 설정합니다.
2. 프레임워크에서 헤더를 `#include <MacLibraryCApi/NativeToolkitC/Share.h>`로 포함하거나, `dist/{{release}}/mac/include`를 Header Search Paths에 추가하고 `#include <NativeToolkitC/Share.h>`라고 작성합니다. `Share.h`는 `Common.h`를 직접 포함합니다.

<!-- id: sharing-with-the-picker src: 68b9ffa4 -->
### 피커로 공유

```c
static void NTK_CALL on_share_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                     ntk_share_result* result)
{
    /* 메인 스레드에서, 수락된 호출마다 정확히 한 번. error가 NONE이 아니면 result는 NULL입니다. */
    (void)user_data; (void)system_code;   /* macOS에서 system_code는 항상 0 */
    if (error == NTK_SHARE_ERROR_NONE) {
        if (ntk_share_result_completed(result)) {
            size_t size = 0;
            const char* service = ntk_share_result_service_name(result, &size);   /* "Mail" 등. 없으면 NULL */
            (void)service;
        } else {
            /* 사용자가 피커를 닫았거나 서비스를 취소했습니다. 에러가 아닙니다. */
        }
        ntk_share_result_free(result);   /* 여기서 또는 나중에, 어느 스레드에서든 */
        return;
    }
    switch (error) {
    case NTK_SHARE_ERROR_NOT_FOREGROUND:    /* 포그라운드에 윈도우가 없으므로 아무것도 표시되지 않음 */
    case NTK_SHARE_ERROR_SHOW_FAILED:       /* 다른 공유가 진행 중이거나, 모달 윈도우가 열려 있거나, 앵커가 없음 */
        break;
    case NTK_SHARE_ERROR_INVALID_URI:
    case NTK_SHARE_ERROR_FILE_NOT_FOUND:
    case NTK_SHARE_ERROR_IMAGE_LOAD_FAILED: /* 항목을 공유할 수 없으므로 아무것도 표시되지 않음 */
        break;
    case NTK_SHARE_ERROR_NO_SHARE_TARGET:   /* 이름 지정 서비스를 알 수 없거나 항목을 공유할 수 없음 */
    case NTK_SHARE_ERROR_ACTIVITY_FAILED:   /* 서비스가 에러를 보고함 */
        break;
    default:
        break;
    }
}

static void NTK_CALL on_share_release(void* user_data)
{
    /* 한 번: 메인 스레드에서 콜백 뒤에, 또는 호출이 거부되면 호출한 스레드에서.
       여기서 user_data를 해제합니다. */
    (void)user_data;
}

/* 텍스트와 URL을 한 번에 공유하며, "Add to Reading List" 서비스는 제외합니다. */
static ntk_share_error share_text_and_url(void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_TEXT;
    items[0].value = "Check this out";
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_URL;
    items[1].value = "https://www.apple.com";

    const char* excluded[1];
    excluded[0] = "Add to Reading List";   /* 표시 제목. 최선의 노력으로 대응시킵니다 */

    /* 0으로 채운 필드가 기본값입니다: 제외 없음. */
    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;
    request.excluded_service_titles = excluded;
    request.excluded_service_title_count = 1;

    /* 라이브러리는 반환하기 전에 요청을 복사하므로 items가 범위를 벗어나도 됩니다. */
    return ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
}

/* 이미지와 파일, 전체 경로로 지정합니다. */
static ntk_share_error share_image_and_file(const char* image_path, const char* file_path, void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_IMAGE_FILE;
    items[0].value = image_path;
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_FILE;
    items[1].value = file_path;

    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;

    ntk_share_error error = ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
    if (error != NTK_SHARE_ERROR_NONE) {
        /* 거부됨: 콜백은 없으며, on_share_release는 이미 실행되었습니다. */
    }
    return error;
}
```

- 항목의 `value`는 텍스트, URL 또는 전체 경로입니다. 빈 문자열은 호출 시점에 거부되지 않습니다. 라이브러리는 URL이나 경로를 빈 것까지 포함해 검사하며, Swift API와 마찬가지로 `NTK_SHARE_ERROR_INVALID_URI`, `NTK_SHARE_ERROR_FILE_NOT_FOUND`, `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED`를 콜백으로 알립니다.
- `item_count`가 0이면 항목을 읽기 전에 `NTK_SHARE_ERROR_EMPTY_CONTENT`를 반환합니다. 범위를 벗어난 항목 `kind`, `NULL`인 `value`, 개수가 0이 아닌데 `NULL`인 배열, `NULL`인 제외 제목은 `NTK_SHARE_ERROR_INVALID_PARAMETER`를 반환합니다.
- 라이브러리 밖에서 만든 서비스의 제목이 U+0000을 포함하는 경우는 제외에서 지원하지 않습니다([특정 서비스 제외하고 공유](#share-excluding-services) 참조).

<!-- id: sharing-with-a-named-service src: c67cb8da -->
### 이름으로 지정한 서비스로 공유

`service_name`은 `NSSharingService.Name`의 원시 값입니다. `NULL`과 `""`는 `NTK_SHARE_ERROR_INVALID_PARAMETER`를 반환합니다(`callback` 인수를 검사한 다음, `request`를 검사하기 전에 검사합니다). 알 수 없는 이름이거나 그 항목을 공유할 수 없는 서비스이면 `NTK_SHARE_ERROR_NO_SHARE_TARGET`으로 완료됩니다. 피커의 규칙(포그라운드, 한 번에 하나의 공유, 다이얼로그와 같은 큐)이 적용됩니다.

```c
static void NTK_CALL on_mail_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                    ntk_share_result* result)
{
    (void)user_data; (void)system_code;
    if (error != NTK_SHARE_ERROR_NONE) {
        /* 알 수 없는 서비스이면 NO_SHARE_TARGET, 그 밖에 NOT_FOREGROUND, SHOW_FAILED... */
        return;
    }
    int32_t completed = ntk_share_result_completed(result);              /* 0: Mail에서 취소됨 */
    const char* service = ntk_share_result_service_name(result, NULL);   /* out_size는 NULL이어도 됨 */
    (void)completed; (void)service;
    ntk_share_result_free(result);
}

ntk_share_item item;
memset(&item, 0, sizeof(item));
item.struct_size = (uint32_t)sizeof(item);
item.kind = NTK_SHARE_ITEM_TEXT;
item.value = "Body text";

const char* recipients[1] = { "test@example.com" };

ntk_share_service_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.items = &item;
request.item_count = 1;
request.recipients = recipients;           /* recipient_count가 0이면 NULL이어도 됨 */
request.recipient_count = 1;
request.subject = "Sample Subject";        /* NULL: 제목 없음 */

/* 해제할 것이 없으면 user_data와 release는 NULL이어도 됩니다. */
ntk_share_error error = ntk_share_with_service_async("com.apple.share.Mail.compose", &request,
                                                     &on_mail_result, NULL, NULL);
if (error != NTK_SHARE_ERROR_NONE) {
    /* 거부됨: 콜백 없음. */
}
```

<!-- id: one-share-at-a-time src: 9fe58cd6 -->
### 한 번에 하나의 공유

[동시에 두 번 공유](#two-shares-at-once)와 [다이얼로그 뒤의 공유](#share-after-a-dialog)의 규칙이 C에도 적용됩니다.

- 다른 공유(피커 또는 이름으로 지정한 서비스)가 수락되고 아직 완료되지 않은 동안에는, 공유 호출이 `NTK_SHARE_ERROR_NONE`을 반환하고 그 콜백은 수락 직후에 `NTK_SHARE_ERROR_SHOW_FAILED`를 받습니다. 그 공유는 시스템에 도달하지 않습니다. 여러 공유의 콜백 순서는 보장되지 않습니다.
- 라이브러리의 다이얼로그나 패널이 열려 있는 동안에 수락된 공유는 그것이 닫힌 뒤에 표시되고, 피커가 표시되어 있는 동안에 수락된 다이얼로그는 피커가 닫힌 뒤에 열립니다.
- 호스트 자체의 모달 윈도우가 열려 있는 동안에 수락된 공유는 피커 없이 `NTK_SHARE_ERROR_SHOW_FAILED`를 받습니다.

<!-- id: error-values src: 60a5b6cf -->
### 에러 값

`ntk_share_error`입니다. 0부터 5까지는 macOS C ABI의 모든 기능에서 같은 의미입니다. 헤더에는 macOS가 반환하지 않는 번호도 선언되어 있습니다.

| 코드 | 이름 | 발생 조건 | 반환 경로 | Swift API |
|---|---|---|---|---|
| 0 | `NTK_SHARE_ERROR_NONE` | 수락됨(반환값), 공유가 결과와 함께 끝남(콜백) | 둘 다 | - |
| 1 | `NTK_SHARE_ERROR_INVALID_PARAMETER` | `NULL`인 요청이나 콜백, `NULL`이거나 빈 `service_name`, 잘못된 UTF-8, 2.0.0의 크기보다 작거나 4096보다 큰 `struct_size`, 0이 아닌 예약 필드, 크기가 다른 항목, 범위를 벗어난 항목 `kind`, `NULL`인 값, 개수가 0이 아닌데 `NULL`인 배열 | 반환값 | `invalidItem` |
| 2 | `NTK_SHARE_ERROR_NOT_INITIALIZED` | macOS에서는 반환하지 않음 | - | - |
| 3 | `NTK_SHARE_ERROR_NOT_SUPPORTED` | 이 버전이 모르는 구조체 부분에 0이 아닌 값이 있음 | 반환값 | - |
| 4 | `NTK_SHARE_ERROR_UNKNOWN` | C ABI가 모르는 `ShareError` 케이스. 두 xcframework가 같은 릴리스인 동안에는 반환하지 않음 | 콜백 | - |
| 5 | `NTK_SHARE_ERROR_OUT_OF_MEMORY` | macOS에서는 반환하지 않음 | - | - |
| 6 | `NTK_SHARE_ERROR_NOT_FOREGROUND` | 포그라운드에 윈도우가 없음. 아무것도 표시되지 않음 | 콜백 | `notForeground` |
| 7 | `NTK_SHARE_ERROR_EMPTY_CONTENT` | `item_count`가 0 | 반환값 | `noValidItems` |
| 8 | `NTK_SHARE_ERROR_NO_SHARE_TARGET` | 이름으로 지정한 서비스를 알 수 없거나 그 항목을 공유할 수 없음 | 콜백 | `serviceUnavailable` |
| 9 | `NTK_SHARE_ERROR_FILE_NOT_FOUND` | `NTK_SHARE_ITEM_FILE` 항목의 파일이 존재하지 않음 | 콜백 | `fileNotFound` |
| 17 | `NTK_SHARE_ERROR_INVALID_URI` | `NTK_SHARE_ITEM_URL` 항목이 유효한 `http`, `https`, `file` URL이 아님 | 콜백 | `invalidURL` |
| 18 | `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED` | `NTK_SHARE_ITEM_IMAGE_FILE` 항목의 이미지를 불러올 수 없음 | 콜백 | `imageLoadFailed` |
| 19 | `NTK_SHARE_ERROR_SHOW_FAILED` | 다른 공유가 수락되었고 아직 완료되지 않았거나, 호스트의 모달 윈도우가 열려 있거나, 피커를 붙일 뷰가 없었음 | 콜백 | `alreadyInProgress`, `noPresenter`, `noAnchorView` |
| 21 | `NTK_SHARE_ERROR_ACTIVITY_FAILED` | 서비스가 에러를 알림. 그 도메인과 코드는 C에 전달되지 않음 | 콜백 | `presentationFailed` |

macOS는 10부터 16(Android의 `Share.h`의 값)과 20(`NTK_SHARE_ERROR_CANCELED_BY_SYSTEM`. 서비스가 해제되는 것을 공유의 끝으로 보지 않습니다)을 반환하지 않습니다. `CANCELED`는 없습니다. 공유는 취소할 수 없으며, 사용자가 피커를 닫은 경우는 `NTK_SHARE_ERROR_NONE`이고 `ntk_share_result_completed`가 0을 반환합니다.

| Swift API | C ABI |
|---|---|
| `.foreground`와 `.presenter`를 지정한 `share(content:presenter:anchor:completion:)` | `ntk_share_request`를 받는 `ntk_share_content_async` |
| `.foreground`를 지정한 `shareViaService(content:serviceName:presenter:completion:)` | `ntk_share_service_request`를 받는 `ntk_share_with_service_async` |
| `ShareItem` `.text` / `.url` / `.imageFile(path:)` / `.file(path:)` | `NTK_SHARE_ITEM_TEXT` / `_URL` / `_IMAGE_FILE` / `_FILE`을 지정한 `ntk_share_item` |
| `ShareContent.excludedServiceTitles` | `excluded_service_titles`와 `excluded_service_title_count` |
| `ShareContent.recipients` / `subject` | `recipients`와 `recipient_count` / `subject` |
| `ShareResult.completed` / `serviceName` | `ntk_share_result_completed` / `ntk_share_result_service_name`, 그 후 `ntk_share_result_free` |
| `ShareError` | `ntk_share_error`(위의 표 참조) |
| `PresenterSelection`, `ShareAnchor` | 없음. C ABI는 항상 포그라운드 윈도우의 콘텐츠 뷰를 사용합니다 |
| `canPerform(content:serviceName:)` | 없음 |
| 사용 중단된 `shareViaService(content:serviceName:)`(즉시 실행) | 없음 |
