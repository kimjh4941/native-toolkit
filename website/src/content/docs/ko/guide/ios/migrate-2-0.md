---
title: "iOS 라이브러리를 2.0.0으로 마이그레이션"
sidebar:
  order: 2
translation:
  intro: "a8f613af"
---

2.0.0은 1.x와 소스 호환되지 않습니다. 모듈 이름은 `IosLibrary` 그대로이므로 `import IosLibrary`는 바뀌지 않습니다. 1.x용으로 작성한 코드는 다음을 사용하는 부분을 변경해야 합니다.

| 1.x | 2.0.0 |
|---|---|
| 프레임워크 번들 ID `ios.library.IosLibrary` | `com.jonghyunkim.nativetoolkit.IosLibrary` |
| 격리(isolation)가 없는 완료 핸들러 | Dialog, Share, Notification의 완료와 다이얼로그의 버튼 콜백 및 `textFields`는 `@MainActor @Sendable`이며 메인 스레드에서 전달됩니다. `NotificationActionHandler`와 `NotificationTextInputActionHandler`는 `@Sendable`입니다. Clipboard의 완료는 바뀌지 않습니다. 라이브러리는 Swift 6 언어 모드로 빌드되어 있습니다 |
| 직접 구현한 `ShareRepository`와 `NotificationRepository` | 두 프로토콜 모두 `Sendable`을 요구합니다. `ShareRepository.present(content:)`는 `present(content:presenter:)`로, `NotificationRepository.openNotificationSettings()`는 `async -> Bool`로 바뀝니다. 1.x 시그니처로 작성한 구현은 더 이상 컴파일되지 않습니다. `NotificationRepository`에는 `enqueueCategoryChange(_:completion:)`가 추가됩니다(기본 구현이 있습니다) |
| `NotificationRepositoryImpl(center:)` | `NotificationRepositoryImpl()`(받을 수 있던 값은 `.current()`뿐이었습니다) |
| 어떤 컨텍스트에서든 호출할 수 있던 `IosDialogManager.getRootViewController()` | `@MainActor`입니다. 동기 nonisolated 컨텍스트에서는 호출할 수 없습니다 |
| 알림의 `show`, `update`, `schedule`의 `content` | 매개변수가 `sending`입니다. Swift 6 언어 모드(또는 complete 동시성 검사)에서는 호출 후에도 계속 사용하는 content는 컴파일되지 않습니다. 호출할 때마다 새 `NotificationContent`를 만들어 주세요 |
| 임의의 `Error`를 담는 `NotificationError`와 `ShareError`의 케이스 | `FailureDetail`을 담는 케이스가 되었고, 일부 케이스는 제거되고 일부는 추가되었습니다. 이에 대한 망라적인 `switch`는 더 이상 컴파일되지 않습니다. 다이얼로그는 `DialogError`를 보고합니다 |
| `IosNotificationManager.setup()` | 앱 시작이 끝나기 전에 `IosNotificationManager.installDelegate()`(위의 "알림 delegate" 참조). `setup()`은 사용 중단(deprecated)되었습니다 |
| `onActionReceived`, `onTextInputActionReceived` | `IosNotificationManager.shared.responses.addListener`. 여러 리스너를 등록할 수 있고, 이벤트는 리스너가 등록될 때까지 보관됩니다. `launchResponse()`는 앱을 실행한 알림을 반환합니다. 두 프로퍼티는 사용 중단되었습니다 |
| `IosNotificationManager`가 `UNUserNotificationCenterDelegate`를 준수 | 준수하지 않습니다. 라이브러리의 delegate는 내부용입니다 |
| `userNotificationCenter(_:openSettingsFor:)`(설정 앱에 있는, 앱의 알림 설정으로 가는 링크)가 설정 앱을 열었습니다 | 라이브러리는 아무것도 열지 않습니다. 요청은 이벤트로 `IosNotificationManager.shared.settingsRequests`에 전달되므로, 앱 자체의 설정 화면을 표시해 주세요 |
| `async` 컨텍스트에서 완료 핸들러 없이 하는 호출 | 같은 이름의 `async` 버전이 생겼으므로, 이런 호출에는 `await`(와 `try`)가 필요합니다 |
| 임의의 `userInfo` 값 | 값은 프로퍼티 리스트 타입이어야 합니다(`NSNull`과 `NSURL`은 거부됩니다). 키 `com.jonghyunkim.nativetoolkit`은 예약되어 있습니다. 라이브러리는 자신의 알림에 이 키를 추가하고, 반환하는 `userInfo`에서는 제거합니다 |
| 이미 등록된 식별자로 카테고리를 등록하면 둘 다 남을 수 있었습니다 | 새 카테고리가 기존 카테고리를 대체합니다 |
| `Log` | 사용 중단되었습니다. 라이브러리는 `os.Logger`로 로그를 남기며 비밀 값은 비공개로 유지합니다 |
| `NotificationPermissionHelper`, `NotificationCategoryOptions.allowAnnouncement` | 사용 중단되었습니다. `NotificationPermissionHelper` 대신 `IosNotificationManager.requestPermission(options:presenter:)`를 사용해 주세요. `allowAnnouncement`는 효과가 없습니다(iOS 15부터 iOS가 무시합니다) |
| 알림 작업, 표시에 실패한 다이얼로그나 공유 시트, 실패한 공유 액티비티의 `errorMessage` | 고정된 영어 문장입니다(예: `"Notification permission was denied."`). 문장이 아니라 오류 케이스나 오류 코드로 분기해 주세요 |
| Swift API만 제공 | 두 번째 XCFramework의 C ABI(위의 "C ABI" 참조) |

1.x가 예약하거나 표시한 알림과 1.x가 등록한 카테고리는 업데이트 후에도 남습니다. 목록에 포함되며 식별자로 취소하거나 제거할 수 있고, 그 탭과 액션은 이전 delegate가 처리하지 않으면 라이브러리의 리스너에 전달됩니다.

2.0.0에서는 다이얼로그, Share, 알림 권한 요청, 알림 설정 화면에 presenter 인수가 추가되었습니다. 또한 다이얼로그나 비동기 클립보드 로드를 취소하기 위한 요청 박스와 `DialogRequest`를 받는 `IosDialogManager.show(_:)`가 추가되었습니다. 작업별 변경 사항은 각 기능 페이지의 iOS 절에 있습니다.

<!-- id: deprecated-in-2-1-0 src: a4b9373b -->
## 2.1.0에서 사용 중단된 항목

2.1.0은 2.0과 소스 호환됩니다. 아래의 1.x 콜백 형식이 사용 중단되었습니다. 계속 동작하며, 사용하는 곳에서 컴파일러가 경고를 표시합니다. 이후의 메이저 버전에서 제거됩니다.

| 사용 중단 | 대신 사용할 것 |
|---|---|
| `IosDialogManager`: `showAlert`, `showConfirmDialog`, `showDestructiveDialog`, `showTextInputDialog`, `showLoginDialog` | `show(_:presenter:requestBox:completion:)`의 `async` 형식 또는 콜백 형식. `DialogRequest`는 같은 순서로 `.alert`, `.confirm`, `.destructive`, `.textInput`, `.login`입니다 |
| `IosClipboardManager`: `(isSuccess, ...)`를 보고하는 `completion`을 받는 모든 메서드 | `async` 형식 또는 `onResult`를 받는 콜백 형식. `ClipboardError`를 담은 `Result`를 보고합니다. `loadItem`의 콜백 형식은 `RequestBox`를 받으며, `ClipboardLoadToken` 대신 `cancelLoad(_:)`를 사용합니다 |
| `IosNotificationManager`: `completion`을 받는 `show`, `update`, `schedule`, `setBadgeCount` | `async` 형식 |
| `IosNotificationManager.requestPermission(options:completion:)` | `requestPermission(options:presenter:completion:)` 또는 `async` 형식 |
| `IosShareManager.share(content:completion:)` | `share(content:presenter:completion:)` 또는 `async` 형식 |

다음 두 가지는 보고하는 내용이 달라집니다.

- **다이얼로그.** 사용 중단된 메서드에서는 다이얼로그가 표시되었을 때 `completion`이 호출되고, 버튼 클로저는 나중에 호출되었습니다. `show`는 요청이 끝났을 때 한 번만 보고합니다. 눌린 버튼은 `DialogAnswer`로, 표시하지 못했거나 눌리지 않은 채 닫힌 경우는 `DialogError`로 전달됩니다.
- **알림 권한.** 사용 중단된 형식은 거부와 실패를 모두 `isSuccess == false`로 보고합니다. 대신 사용하는 형식은 거부를 `false`로, 실패를 `NotificationError`로 보고합니다.

`IosDialogManager`의 `showActionSheet`와 `showDialog`는 사용 중단되지 않았습니다. iPad 팝오버가 가리키는 위치를 고르거나 직접 만든 `UIAlertAction`을 전달할 수 있는 것은 이 두 가지뿐입니다.

<!-- id: fixed-in-2-1-0 src: 0ffca0d2 -->
## 2.1.0에서 고친 것

- 다른 다이얼로그나 공유 시트가 나타나는 도중에 `show...` 메서드나 `.firstActiveScene`으로 요청한 다이얼로그는, 이후 표시되는데도 실패(`completion(false, "Failed to present the dialog")` 또는 `DialogError.presentationFailed`)로 보고되고 응답이 사라졌습니다. 이제는 표시되었을 때 보고되고 응답도 전달됩니다.
