---
title: "macOS 라이브러리를 2.0.0으로 마이그레이션"
sidebar:
  order: 2
translation:
  intro: "426c2b7d"
---

2.0.0은 1.x와 소스 호환되지 않습니다. 모듈 이름은 `MacLibrary` 그대로이므로 `import MacLibrary`는 바뀌지 않습니다. 1.x용으로 작성한 코드는 다음을 사용하는 부분을 변경해야 합니다.

| 1.x | 2.0.0 |
|---|---|
| `UnityMacPlugin`(Unity 브리지) | 제거되었습니다. 모든 언어에서 C ABI(`mac-native-toolkit-capi-{{lib.macos}}.xcframework`)가 이를 대체합니다. 아직 옮길 수 없는 프로젝트는 1.14.0 릴리스를 계속 사용할 수 있습니다. 그 릴리스의 macOS 파일에는 1.x 브리지가 남아 있습니다 |
| 프레임워크 번들 ID `mac.library.MacLibrary.MacLibrary` | `com.jonghyunkim.nativetoolkit.MacLibrary`(C ABI는 `com.jonghyunkim.nativetoolkit.MacLibraryCApi`). 1.x와 2.0.0의 `MacLibrary.framework`는 같은 앱에 함께 넣을 수 없습니다 |
| 로그 서브시스템 `com.unity.native.toolkit`, 카테고리 `NativeToolkit` | 서브시스템 `com.jonghyunkim.nativetoolkit.MacLibrary`(C ABI는 `com.jonghyunkim.nativetoolkit.MacLibraryCApi`). 카테고리는 로그를 남기는 라이브러리 타입의 이름입니다. 라이브러리는 `os.Logger`로 로그를 남기며 비밀 값은 비공개로 유지합니다 |
| 격리(isolation)가 없는 완료 핸들러 | Dialog, Share, Notification의 완료는 `@MainActor @Sendable`이며 메인 스레드에서 전달됩니다. Clipboard의 콜백은 `@Sendable`입니다. 값 타입은 `Sendable`이며, 라이브러리는 Swift 6 언어 모드로 빌드되어 있습니다 |
| 직접 구현한 `ShareRepository`와 `NotificationRepository` | 두 프로토콜 모두 `Sendable`을 요구합니다 |
| 직접 호출하거나 구현한 `NotificationRepository`, `NotificationRepositoryImpl`, 알림 유스케이스 | 완료는 `@Sendable`이며, 메인 스레드에서 호출된다고 보장하지 않습니다. 직접 구현한 `NotificationRepository`는 `setCategories`에서 `NotificationCategoryUseCases`를 호출해서는 안 됩니다. 유스케이스는 재진입할 수 없는 잠금을 쥔 채로 `setCategories`를 호출하므로, 그 호출은 반환되지 않습니다 |
| `NSAlertDelegate`를 준수하던 `MacDialogManager` | 준수하지 않으며(라이브러리는 요청마다 내부 delegate를 사용합니다), `final`입니다. 매니저를 알림 다이얼로그의 delegate로 설정하지 마세요 |
| 다이얼로그가 닫힐 때까지 메인 큐를 막았습니다 | 다이얼로그가 열려 있는 동안에도 메인 큐와 메인 액터는 계속 동작합니다. 라이브러리의 다이얼로그, 패널, 공유 피커는 하나의 큐에서 기다립니다. 다이얼로그를 표시하기 전에 발견된 실패는 호출이 반환된 뒤에 완료로 전달됩니다 |
| 다이얼로그의 도움말 버튼이 요청을 완료했습니다 | `DialogOptions.onHelp`를 호출하며, 알림 다이얼로그는 열린 채로 남습니다. `DialogResult.helpButtonPressed`는 사용 중단되었으며 항상 `false`입니다 |
| `NSApp.abortModal()`이나 `NSApp.stopModal()`로 닫힌 다이얼로그가 첫 번째 버튼을 누른 것처럼 보일 수 있었고, 네 번째 이후의 버튼은 첫 번째 버튼으로 보고되었습니다 | `DialogError.cancelledBySystem`. 라이브러리가 모르는 반환값은 `.executionFailed`입니다. 네 번째 이후의 버튼은 자신의 인덱스로 보고됩니다(네 번째는 `.button(index: 3)`). `showSaveFileDialog`는 다른 패널과 마찬가지로 빈 제목을 거부합니다 |
| 임의의 `Error`를 담는 `DialogError`, `ShareError`, `NotificationDomainError`의 케이스 | 일부 케이스는 제거되고 일부는 추가되었습니다. 시스템의 실패는 `FailureDetail`을 담습니다(`underlying`을 읽던 곳에서 읽어 주세요). 이에 대한 망라적인 `switch`는 더 이상 컴파일되지 않습니다. 라이브러리는 library evolution을 켜고 빌드되어 있으므로, 라이브러리의 열거형에 대한 `switch`는 모든 케이스를 나열하더라도 `@unknown default` 분기가 필요합니다 |
| 실패한 공유의 `errorMessage`에 시스템의 지역화된 설명이 담겼습니다 | 라이브러리의 영어 문장이며, 시스템 오류의 도메인과 코드를 포함합니다. 문장이 아니라 오류 케이스나 오류 코드로 분기해 주세요 |
| `MacNotificationManager.shared.setup()`이 매니저를 `UNUserNotificationCenterDelegate`로 설정했습니다 | 앱 시작이 끝나기 전에 `installDelegate()`(위의 [알림 delegate](index.md#notification-delegate) 참조). `setup()`은 사용 중단되었으며, `MacNotificationManager`는 `UNUserNotificationCenterDelegate`를 준수하지 않습니다 |
| `setActionReceivedHandler(_:)`, `setTextInputActionReceivedHandler(_:)`(`onActionReceived`, `onTextInputActionReceived`) | `MacNotificationManager.shared.events`의 핸들러. `launchResponse()`는 앱을 실행한 응답을 반환합니다. 이전 수신 방법은 사용 중단되었고 그 클로저는 `@MainActor @Sendable`입니다. 여전히 호출되므로, 이전 수신 방법과 `events`를 모두 사용하는 앱은 알림 응답을 각각 두 번 받습니다 |
| `requestPermission`이 거부를 실패로 보고했습니다 | 바뀌지 않았습니다. 새로운 `requestPermission(options:presenter:completion:)`과 그 `async` 버전은 거부를 `false`로 보고합니다 |
| `registerCategory(_:)`가 알림 센터의 카테고리를 라이브러리가 등록한 것으로 대체했습니다 | 라이브러리는 시스템에서 카테고리를 읽고, 전달된 카테고리만 변경합니다. 앱 자체의 카테고리는 남습니다. 완료는 변경을 다시 읽어 확인한 뒤에 옵니다. 다시 읽지 못한 경우는 `NotificationDomainError.isCategoryNotReadBack`으로 알 수 있습니다 |
| 임의의 `userInfo` 키 | 키 `com.jonghyunkim.nativetoolkit`은 예약되어 있습니다(`invalidUserInfo`). 라이브러리는 자신의 알림에 이 키를 추가하고, 반환하는 `userInfo`에서는 제거합니다. 문자열이 아닌 값(라이브러리 밖의 코드가 넣은 것)은 이벤트의 `userInfo`에서 빠집니다 |
| 0 이하이거나 NaN인 시간 간격, 또는 60초 미만의 반복 간격이 시스템 예외로 프로세스를 멈췄습니다 | `invalidTrigger`로 실패합니다. `NotificationTrigger.isValid`는 호출 전에 이 경우들을 확인합니다. 1초 미만의 간격은 잡아내지 못하는데, 이 간격은 `show`와 `schedule`도 `invalidTrigger`로 거부합니다(`update`는 거부하지 않습니다) |
| 완료가 없는 `cancelScheduled`, `cancelAllScheduled`, `removeDelivered`, `removeAllDelivered` | 그 형태는 그대로 남습니다. 완료가 있는 두 번째 형태는 시스템의 제거 호출이 반환된 뒤에 호출됩니다. 이는 호출의 순서를 알려 줄 뿐, 시스템이 제거를 반영했다는 뜻은 아닙니다 |
| `NotificationRepositoryImpl(center:)` | `NotificationRepositoryImpl()`. 유스케이스 타입, `NotificationRepositoryImpl`, `NotificationPermissionHelper`, `IconConfiguration.from(json:)`은 사용 중단되었습니다 |
| `BridgeError`, `Log`, `ClipboardLog` | 공개 API에서 제거되었습니다. `BridgeError`와 `Log`는 없어졌고, `ClipboardLog`는 내부용입니다 |
| 앱 번들이 없는 프로세스에서 알림 작업이 프로세스를 멈출 수 있었습니다 | `unavailableInProcess`로 실패합니다. `MacNotificationManager.shared`에 접근하는 것만으로는 알림 센터에 접근하지 않습니다 |
| Share | 첫 번째 공유가 끝나기 전에 요청한 두 번째 공유는 메인 큐의 같은 차례에서 요청했더라도 `alreadyInProgress`로 한 번 완료됩니다. 두 완료의 순서는 보장되지 않습니다. 앱의 모달 세션이 열려 있는 동안 시작한 공유는 피커를 표시하지 않고 완료됩니다. 2.0.0의 형태(`share(content:presenter:anchor:)`, `shareViaService(content:serviceName:presenter:)`)에서는 `noPresenter`로, 1.x의 형태에서는 `noAnchorView`로 완료됩니다. 라이브러리는 서비스의 결과를 시간 제한 없이 기다립니다. `shareViaService(content:serviceName:presenter:)`와 그 완료 형태는 사용 중단된 `shareViaService(content:serviceName:)`와 `share(content:serviceName:completion:)`를 대체합니다. 사용 중단된 두 메서드는 큐를 거치지 않고 서비스를 즉시 실행하며, 다른 공유가 표시되거나 실행되는 동안에는 `alreadyInProgress`로 실패합니다 |
| `makePasteButton`이 반환한 뷰를 메인 스레드가 아닌 곳에서 해제하면 프로세스가 멈췄습니다 | 더 이상 멈추지 않습니다. 뷰는 메인 스레드에서 해제해 주세요. 그 뒤에는 `onPaste`가 호출되지 않습니다. 다른 스레드에서 해제하면, 그 순간 전달 중이던 `onPaste` 하나가 여전히 도착할 수 있습니다 |
| `async` 컨텍스트에서 완료 핸들러 없이 하는 호출 | 같은 이름의 `async` 버전이 생겼으므로, 이런 호출에는 `await`(와 `try`)가 필요합니다 |

1.x가 예약하거나 표시한 알림과 1.x가 등록한 카테고리는 업데이트 후에도 남습니다. 목록에 포함되며 식별자로 취소하거나 제거할 수 있고, 그 응답은 이전 delegate가 처리하지 않으면 라이브러리의 이벤트에 전달됩니다.

이 중 예약하거나 표시한 알림이 남는 것은, 1.x가 그 알림을 추가할 때 macOS가 저장한 코드 서명 요건을 업데이트 후의 앱이 충족하는 경우뿐입니다. ad hoc으로 서명한 앱의 요건은 그 빌드 자체(cdhash)를 가리킵니다. 그러한 1.x 앱을 ad hoc으로 서명한 다른 빌드로 교체했을 때, 1.x가 예약하거나 표시한 알림은 업데이트 후의 앱 목록에 하나도 포함되지 않았습니다. 알림 권한과 카테고리는 macOS가 번들 ID별로 보관하므로 남았습니다. 이는 라이브러리가 아니라 macOS의 동작입니다(macOS 15.8.3과 26.6.2에서 확인). 같은 Team의 Developer ID로 서명한 업데이트는 확인하지 않았습니다.

2.0.0 프레임워크에는 애드혹 서명만 있으며 Embed & Sign으로 서명됩니다. 애드혹 서명이고 Hardened Runtime과 Library Validation을 켠 앱은 이 프레임워크를 로드할 수 없습니다. [코드 서명과 Library Validation](index.md#code-signing-and-library-validation)을 참조해 주세요.

2.0.0에서 추가된 것: 다이얼로그, Share, 알림 권한 요청의 presenter 인수(`PresenterSelection`), `DialogRequest`를 받는 `MacDialogManager.show(_:presenter:requestBox:completion:)`, 다이얼로그나 클립보드 감지를 취소하기 위한 요청 박스, 공유 앵커, 여러 개의 클립보드 변경 수신자, `MacNotificationManager.isDelegateInstalled`, 그리고 두 번째 XCFramework의 C ABI(위의 [C ABI](index.md#c-abi) 참조). 작업별 변경 사항은 각 기능 페이지의 macOS 절에 있습니다.

<!-- id: what-to-do-when-you-update src: 6425e7c5 -->
## 업데이트할 때 할 일

- **앱의 번들 ID를 바꾸지 마세요.** 카테고리와 알림 권한은 앱의 번들 ID에 묶여 있습니다. 예약한 알림과 표시 중인 알림에는 위의 코드 서명 요구 사항도 필요합니다. 2.0.0에서 바뀌는 것은 `MacLibrary.framework`의 번들 ID뿐이며, macOS가 앱을 위해 보관한 것에는 영향을 주지 않습니다. 프레임워크를 번들 ID로 찾는 코드(`Bundle(identifier:)`)는 고치세요.
- **앱은 같은 위치에서 교체하세요.** 이전 `.app`을 삭제하고 새 앱을 같은 위치에 둡니다. 이전 앱의 복사본이 다른 위치에 남아 있으면, 알림을 클릭했을 때 어느 복사본이 실행될지는 LaunchServices가 정하므로 이전 앱이 실행될 수 있습니다.
- **직접 남기는 로그에서 비밀 값을 빼세요.** `Log`와 `ClipboardLog`는 더 이상 공개되지 않습니다. 이것들로 로그를 남기던 곳은 직접 만든 `os.Logger`로 남기세요. `ClipboardLog`는 클립보드 값 대신 그 형태와 길이를 로그에 남겼습니다. 비밀 값에는 직접 `privacy: .private`를 붙이세요.

<!-- id: deprecated-in-2-1-0 src: 00b4ae6c -->
## 2.1.0에서 사용 중단된 항목

2.1.0은 2.0과 소스 호환됩니다. 아래의 1.x 콜백 형태가 사용 중단되었습니다. 계속 동작하며, 사용하는 곳에서 컴파일러가 경고를 표시합니다. 이후의 메이저 버전에서 제거됩니다.

| 사용 중단 | 대신 사용할 것 |
|---|---|
| `MacClipboardManager`: `(isSuccess, ...)`를 보고하는 `completion`을 받는 모든 메서드 | `async` 형태 또는 `onResult`를 받는 콜백 형태. `ClipboardError`를 담은 `Result`를 보고합니다. `onResult`에는 `nil`을 넘길 수 없습니다. 결과를 무시하려면 `{ _ in }`을 넘깁니다. 감지의 콜백 형태는 `RequestBox`를 받습니다. 취소하지 않을 때는 새 `RequestBox()`를 넘깁니다 |
| `MacShareManager.share(content:completion:)` | `share(content:presenter:anchor:completion:)` 또는 그 `async` 형태 |

<!-- id: fixed-in-2-1-0 src: 0e803611 -->
## 2.1.0에서 고친 것

- `MacClipboardManager.readData`(와 `ntk_clipboard_read_data_async`)는 설명대로 해당 타입을 가진 첫 번째 항목의 바이트를 반환합니다. 이전에는 텍스트 타입을 가진 항목이 페이스트보드에 여러 개 있으면 모두 줄바꿈으로 이어서 반환했습니다. 모든 항목이 필요하면 `read`를 사용하세요.
- `IconConfiguration`의 색 가운데 `#`으로 시작하고 그 뒤가 6자리 16진수가 아닌 것(`"#GG0000"` 등)은 알 수 없는 이름과 마찬가지로 무시됩니다. 이전에는 다른 색(대부분 검정)이 되는 경우가 있었습니다.
- 열기 패널은 macOS 27 SDK로 빌드한 앱에서도 요청의 `canChooseFiles`와 `canChooseDirectories`(C ABI의 `choose`)를 유지합니다. 그런 앱에서는 허용할 타입을 설정하면 AppKit이 이 두 값을 바꾸므로, 이전에는 `allowedContentTypes`를 지정한 폴더 패널에서 파일도 선택할 수 있게 될 우려가 있었습니다.
