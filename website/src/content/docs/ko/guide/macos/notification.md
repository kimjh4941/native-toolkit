---
title: "알림 기능 (macOS)"
sidebar:
  label: "알림 기능"
  order: 12
translation:
  intro: "bb0bbf40"
---

macOS 15.0 이상의 로컬 알림입니다. macOS 라이브러리 2.0.0은 하나의 구현 위에 두 가지 공개 API로 이를 제공하며, 샘플 앱은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | XCFramework |
|---|---|---|---|
| Swift API | `MacNotificationManager` | `import MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`(`mac-native-toolkit-{{lib.macos}}.xcframework`와 함께 사용) |

- macOS 15.0 이상. Swift API는 Xcode 26.3 이상으로 빌드합니다.
- C ABI는 이 섹션 끝의 [C ABI](#c-abi)에서 설명합니다.
- 1.x에서 옮겨 오는 경우 [1.x에서 바뀐 점](#changes-from-1x)과 [macOS 라이브러리를 2.0.0으로 마이그레이션](migrate-2-0.md)을 읽어 주십시오.

<!-- id: macnotificationmanager src: 2a06a60e -->
## MacNotificationManager

- `MacNotificationManager.shared`는 프로세스에 하나뿐인 매니저입니다. `Sendable`이며, `@MainActor`인 `installDelegate()`, `events`, `launchResponse()`를 제외한 모든 메서드는 어느 스레드에서든 호출할 수 있습니다.
- 이벤트(알림 클릭, 액션 버튼, 답장)와 앱이 활성 상태인 동안의 알림 표시는 시스템의 알림 delegate를 통해 전달되므로, 앱 실행 시 `installDelegate()`가 필요합니다([설정](#setup) 참조). 표시, 예약, 목록, 삭제, 배지, 카테고리, 권한은 delegate 없이도 동작합니다.
- 모든 `completion`은 메인 큐에서 정확히 한 번 호출되며, 호출 안에서 호출되는 일은 없습니다. completion 타입은 `@MainActor @Sendable`이므로 SwiftUI 뷰에 작성한 클로저에서 뷰의 상태를 그대로 사용할 수 있습니다.
- completion을 받는 작업은 1.x의 형식을 유지하며 `Result<_, NotificationDomainError>`를 보고합니다. `openNotificationSettings`를 제외한 각 작업에는 같은 이름의 `async` 형식도 있으며, 이는 `NotificationDomainError`를 던집니다(typed throws). `requestPermission(options:presenter:)`, `getAuthorizationStatus()`, `hasPermission()`, `show`, `update`, `schedule`, `getScheduled()`, `getDelivered()`, `registerCategory`, `removeCategory(identifier:)`, `setBadgeCount`입니다.
- 라이브러리는 자신이 추가하는 모든 알림의 userInfo에 키 `com.jonghyunkim.nativetoolkit`을 넣어 자신의 알림을 다른 알림과 구별합니다. 이 키를 사용하는 앱의 userInfo는 거부되며(`invalidUserInfo`), 라이브러리가 돌려주는 모든 userInfo에서 이 키는 제거됩니다.
- 알림 권한이 없으면 시스템은 `show`, `update`, `schedule`에 성공을 보고하지만 아무것도 표시하지 않습니다. 먼저 `getAuthorizationStatus` 또는 `hasPermission`을 확인해 주십시오. 샘플 앱은 이 호출들 전에 매번 상태를 확인하고, 권한이 없으면 권한을 요청합니다. C ABI는 이 확인을 스스로 합니다([C ABI](#c-abi) 참조).
- 앱 번들이 없는 프로세스(명령줄 도구)에서는 라이브러리가 알림 센터에 접근하지 않습니다. `installDelegate()`는 `.unavailable`을 반환하고, completion을 받는 작업은 `unavailableInProcess`로 실패하며, completion이 없는 삭제는 아무것도 하지 않습니다.
- `setup()`, `onActionReceived`, `onTextInputActionReceived`, `setActionReceivedHandler(_:)`, `setTextInputActionReceivedHandler(_:)`, `NotificationPermissionHelper`, 유스케이스 타입, `NotificationRepositoryImpl(center:)`는 동작이 그대로 남아 있지만 사용 중단(deprecated)되었습니다. 이 페이지에서는 각각을 대신하는 API를 사용합니다.

<!-- id: changes-from-1x src: 89a8daf6 -->
## 1.x에서 바뀐 점

| 1.x | 2.0.0 |
|---|---|
| `MacNotificationManager.shared.setup()`이 매니저를 `UNUserNotificationCenterDelegate`로 만들어 앱의 delegate를 대체했음 | `main` 안이나 `applicationWillFinishLaunching(_:)`까지 메인 액터에서 `installDelegate()`를 호출합니다. 내부 delegate가 그보다 먼저 설정된 delegate를 보관하고, 라이브러리의 것이 아닌 알림을 그 delegate로 전달합니다([다른 알림과 이전 delegate](#other-notifications-and-the-previous-delegate) 참조). `setup()`은 사용 중단되었으며 이를 호출합니다(다른 스레드에서는 나중의 메인 큐 블록에서 호출합니다) |
| `setActionReceivedHandler(_:)` / `setTextInputActionReceivedHandler(_:)`(`onActionReceived` / `onTextInputActionReceived`) | `events`의 핸들러([알림 이벤트](#notification-events) 참조). 기존 리시버도 핸들러와 함께 호출됩니다. 둘 중 하나만 사용해 주십시오 |
| - | 앱 자체의 알림 설정을 표시하라는 시스템의 요청은 `NotificationEvent.openSettings`로 전달됩니다. 라이브러리는 아무것도 열지 않습니다 |
| 어떤 userInfo든 그대로 전달되었음 | 키 `com.jonghyunkim.nativetoolkit`은 예약되어 있습니다(`invalidUserInfo`, 1105) |
| `registerCategory(_:)`가 알림 센터의 카테고리를 라이브러리가 등록한 카테고리로 설정했음 | 라이브러리는 알림 센터의 카테고리를 읽고, 지정된 카테고리만 바꾼 뒤 다시 씁니다. 호스트 앱의 카테고리는 남습니다. 변경은 호출 순서대로 적용되며, completion은 변경을 다시 읽어 확인한 뒤에 옵니다 |
| `cancelScheduled`, `cancelAllScheduled`, `removeDelivered`, `removeAllDelivered`에 completion이 없었음 | 그 형식은 그대로입니다. `completion`을 받는 두 번째 형식은 시스템의 삭제 호출이 반환된 시점을 알려 줍니다 |
| `NotificationDomainError`의 케이스가 시스템 `Error`를 가지고 있었음 | 시스템 실패는 `FailureDetail`(도메인과 코드)을 가집니다. 삭제: `notificationNotFound`(1104), `removeFailed`(1202), `queryFailed`(1203), `unknown`(1999). 추가: `delegateNotInstalled`(1006), `unavailableInProcess`(1007), `notForeground`(1008), `invalidUserInfo`(1105)([오류 케이스](#error-cases) 참조) |
| `requestPermission`이 거부를 `permissionDenied`로 보고했음 | 바뀌지 않았습니다. `requestPermission(options:presenter:completion:)`과 그 `async` 형식은 거부를 `false`로 보고합니다([권한 요청 형식](#permission-request-forms) 참조) |
| 1.x가 예약하거나 표시한 알림 | 이전처럼 목록에 나오고 취소할 수 있습니다. 그 응답은 `events`로 전달됩니다. 단, `installDelegate()` 전에 설정된 delegate가 `didReceive`를 구현하고 있으면 그 delegate로 전달됩니다 |

`async` 컨텍스트에서 `await`가 필요한 호출 등, macOS 라이브러리의 그 밖의 2.0.0 변경 사항은 [macOS 라이브러리를 2.0.0으로 마이그레이션](migrate-2-0.md)에 있습니다.

<!-- id: setup src: 2d991af1 -->
## 설정

`mac-native-toolkit-{{lib.macos}}.xcframework`를 앱 타깃에 추가하고(Embed & Sign) `import MacLibrary`를 작성합니다. Xcode 26.3 이상으로 빌드해 주십시오.

<!-- id: installing-the-delegate src: 9bcca568 -->
### delegate 설치

`installDelegate()`는 라이브러리의 `UNUserNotificationCenter` delegate를 설치합니다. 라이브러리는 앱이 활성 상태인 동안 자신의 알림을 표시하고 사용자의 응답을 받기 위해 이 delegate가 필요합니다.

- **메인 액터에서 호출합니다.** 동기식이며 기다리지 않고, `NSApp`이 필요하지 않으며, 여러 번 호출해도 됩니다. 처음에는 `.installed`, 바뀐 것이 없으면 `.alreadyInstalled`, 다른 객체가 라이브러리의 delegate를 대체한 경우에는 `.reinstalled`, 앱 번들이 없는 프로세스에서는 `.unavailable`을 반환합니다.
- **실행이 끝나기 전에 호출합니다.** `main` 안, SwiftUI의 `App.init` 안, 또는 애플리케이션 delegate(`@NSApplicationDelegateAdaptor`로 지정한 것도 포함)의 `applicationWillFinishLaunching(_:)`까지 호출해 주십시오. 그러면 앱을 실행한 응답이 실행 시 응답으로 분류됩니다([실행 시 응답](#launch-response) 참조). `applicationDidFinishLaunching(_:)` 안이나 그보다 나중에 설치해도 응답은 전달되지만, 어느 것도 실행 시 응답이 되지 않습니다.
- **설치하지 않으면** 이벤트가 전달되지 않습니다. `events.add(_:)`와 `launchResponse()`는 `NotificationDomainError.delegateNotInstalled`를 던집니다.
- **앱이 활성 상태인 동안** 라이브러리는 자신이 처리하는 알림을 `[.list, .banner, .sound, .badge]`로 표시합니다.
- **그보다 먼저 설정된 delegate**(앱 자신의 것이나 다른 컴포넌트의 것)는 이전 delegate가 되며, 라이브러리의 것이 아닌 알림을 받습니다([다른 알림과 이전 delegate](#other-notifications-and-the-previous-delegate) 참조). 앱 자신의 delegate는 `installDelegate()`를 호출하기 전에 설정해 주십시오. `UNUserNotificationCenter`가 delegate를 보관하는 것과 마찬가지로 라이브러리는 이전 delegate를 약한 참조로 보관합니다. 앱에서 그 delegate에 대한 강한 참조를 유지해 주십시오.
- **나중에 `UNUserNotificationCenter.current().delegate`를 바꾸지 마십시오.** 라이브러리는 이를 감지해 경고를 로그에 남기며, 이벤트와 표시가 멈춥니다. `installDelegate()`를 다시 호출하면 `.reinstalled`를 반환하고 라이브러리의 delegate를 대체한 객체 앞에 라이브러리를 다시 두며, 그 객체가 유일한 이전 delegate가 됩니다.
- `MacNotificationManager.isDelegateInstalled`는 이 프로세스에서 delegate가 설치되었는지를 어느 스레드에서든 알려 줍니다.

샘플 앱은 앱 자신의 delegate를 설정한 뒤 `App.init`에서 설치합니다.

```swift
import MacLibrary
import SwiftUI
import UserNotifications
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "MacLibraryExampleApp")

@main
struct MacLibraryExampleApp: App {
    init() {
        // 앱 자체의 delegate를 먼저 설정합니다. 라이브러리는 이를 보관하고,
        // 라이브러리가 만들지 않은 알림을 그쪽으로 전달합니다.
        UNUserNotificationCenter.current().delegate = SampleHostNotificationDelegate.shared
        // 메인 액터에서, 앱 시작이 끝나기 전에.
        let installed = MacNotificationManager.shared.installDelegate()
        logger.debug("[init] installDelegate: \(String(describing: installed), privacy: .public)")
        // 앱을 실행한 응답이 도착하도록 여기서도 이벤트 핸들러를 추가합니다.
        addEventHandler()
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}
```

AppKit 앱은 애플리케이션 delegate에서 호출합니다.

```swift
import AppKit
import MacLibrary

final class AppDelegate: NSObject, NSApplicationDelegate {
    func applicationWillFinishLaunching(_ notification: Notification) {
        _ = MacNotificationManager.shared.installDelegate()
    }
}
```

<!-- id: listening-at-launch src: 19f1266b -->
### 실행 시 리스너 등록

`events`는 본문 클릭, 액션 버튼, 텍스트 입력 답장에 대해 `NotificationEvent.response`를, 시스템이 앱 자체의 알림 설정을 표시하도록 요청할 때 `NotificationEvent.openSettings`를 전달합니다.

```swift
extension MacLibraryExampleApp {
    func addEventHandler() {
        do {
            _ = try MacNotificationManager.shared.events.add { event in
                switch event {
                case .response(let response):
                    // response.notificationIdentifier, response.actionIdentifier,
                    // response.userText(답장, 또는 nil), response.userInfo, response.isLaunchResponse
                    if response.userText != nil {
                        // 텍스트 입력 답장: 샘플 카테고리의 "reply".
                    } else if response.actionIdentifier == UNNotificationDefaultActionIdentifier {
                        // 본문 클릭.
                    } else {
                        // 액션 버튼: 샘플 카테고리의 "open".
                    }
                case .openSettings(let notificationIdentifier):
                    // 앱 자체의 알림 설정 화면을 표시합니다. 요청이 알림에서 온 것이 아니면
                    // notificationIdentifier는 nil입니다.
                    logger.debug("[event] openSettings: \(notificationIdentifier ?? "-", privacy: .private)")
                @unknown default:
                    break
                }
            }
        } catch {
            // NotificationDomainError.delegateNotInstalled: installDelegate()가 delegate를 설치하지 않았습니다.
            logger.error("[init] events.add failed: \(String(describing: error), privacy: .public)")
        }
    }
}
```

`UNNotificationDefaultActionIdentifier`는 `import UserNotifications`에서 제공됩니다.

- 핸들러의 추가와 제거는 메인 액터에서 합니다. 핸들러는 시스템의 delegate 호출이 반환된 뒤, 라이브러리가 시스템의 completion handler를 호출하기 전에 메인 액터에서 호출됩니다.
- 모든 핸들러가 모든 이벤트를 받습니다. 핸들러가 없는 동안 라이브러리는 이벤트를 최대 32개까지 보관하며(가장 오래된 것부터 버리고, 프로세스가 살아 있는 동안만 보관하며 디스크에는 저장하지 않습니다), 다음 핸들러에 `add(_:)` 안에서 도착한 순서대로 넘겨줍니다. 따라서 실행 시 추가한 핸들러는 앱을 실행한 클릭을 받습니다.
- `response.userInfo`는 라이브러리의 키를 뺀 `[String: String]`입니다. 문자열이 아닌 값(라이브러리가 만들지 않은 알림에만 있을 수 있습니다)은 빠집니다. 라이브러리는 답장이나 userInfo의 값을 로그에 남기지 않습니다.

<!-- id: other-notifications-and-the-previous-delegate src: 88b7a6c3 -->
### 다른 알림과 이전 delegate

라이브러리는 자신의 알림(userInfo에 라이브러리의 키가 있는 알림)을 직접 처리하며, 이전 delegate에는 보여 주지 않습니다. 키가 없는 알림(앱 자신의 것, 다른 컴포넌트의 것, 라이브러리 1.x가 추가한 것)은 이전 delegate가 해당 delegate 메서드를 구현하고 있으면 그 delegate로 전달되고, 그렇지 않으면 라이브러리가 자신의 알림처럼 처리합니다. 푸시 알림은 라이브러리의 것이 되지 않습니다.

| delegate 메서드 | 이전 delegate가 구현하고 있음 | 이전 delegate가 없거나 구현하고 있지 않음 |
|---|---|---|
| `willPresent` | 표시 방법은 이전 delegate가 정합니다 | `[.list, .banner, .sound, .badge]`로 표시됩니다 |
| `didReceive` | 이전 delegate로 전달됩니다. 라이브러리 이벤트는 없습니다 | `events`에 `.response`로 전달됩니다 |
| `openSettingsFor` | 이전 delegate로 전달됩니다 | `events`에 `.openSettings`로 전달됩니다 |

샘플 앱 자신의 delegate는 자신의 알림을 `[.banner, .list]`로 표시하고 그 응답을 기록합니다. 샘플 앱의 **ShowHostNotification** 버튼은 라이브러리를 거치지 않고 알림을 게시하며, 이 알림은 그 delegate가 받습니다.

```swift
let content = UNMutableNotificationContent()
content.title = "Host Notification"
content.subtitle = "MacLibraryExample"
content.body = "Posted without the library"
content.userInfo = ["source": "host"]
let request = UNNotificationRequest(identifier: "mac-sample-host", content: content, trigger: nil)
UNUserNotificationCenter.current().add(request) { error in
    // 샘플 앱의 delegate가 표시하고 응답을 받습니다. 라이브러리의 이벤트는 없습니다.
}
```

<!-- id: permission src: d3136963 -->
## 권한

<!-- id: request-notification-permission src: 2574f020 -->
### 알림 권한 요청

1.x 형식은 거부를 실패로 보고합니다. `permissionDenied`(1002), 또는 시스템이 거부를 오류(`UNError.notificationsNotAllowed`)로 보고한 경우에는 `permissionRequestFailed`(1003)입니다. 샘플 앱처럼 둘 다 거부로 취급해 주십시오.

```swift
MacNotificationManager.shared.requestPermission { result in
    switch result {
    case .success:
        logger.debug("[requestPermission] granted")
    case .failure(let error):
        if error.errorCode == 1002 || error.errorCode == 1003 {
            // 거부됨. 다이얼로그는 다시 표시되지 않으므로, 사용자가 시스템 설정에서 알림을 켜야 합니다.
        } else {
            logger.error("[requestPermission] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
        }
    }
}
```

<p align="center">
    <img src="/images/macos/notification/Example_MacNotificationManager_RequestPermission.webp" alt="Example_MacNotificationManager_RequestPermission" width="400" />
</p>

- `options`의 기본값은 `[.alert, .sound, .badge]`입니다.
- 시스템은 알림 센터에서 묻습니다. 앱이 백그라운드에 있는 동안에도 마찬가지입니다. 이 질문은 알림으로 표시됩니다. 집중 모드나 알림 설정 때문에 배너가 표시되지 않으면 사용자가 알아차리지 못할 수 있고, 사용자가 답하기 전에 앱이 종료되면 권한은 거부됩니다.
- 거부를 오류 대신 `false`로 받으려면 `requestPermission(options:presenter:completion:)` 또는 그 `async` 형식을 사용해 주십시오([권한 요청 형식](#permission-request-forms) 참조).

<!-- id: check-permission src: 8eed3028 -->
### 권한 확인

샘플 앱은 상태를 읽고 `authorized`와 `provisional`을 허용으로 취급합니다.

```swift
MacNotificationManager.shared.getAuthorizationStatus { result in
    switch result {
    case .success(let status):
        let has = status == .authorized || status == .provisional
        logger.debug("[hasPermission] \(has, privacy: .public)")
    case .failure(let error):
        logger.error("[hasPermission] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

`hasPermission(completion:)`은 같은 답을 `Result<Bool, NotificationDomainError>`로 돌려줍니다.

<!-- id: get-authorization-status src: 4c9c8853 -->
### 인증 상태 가져오기

```swift
MacNotificationManager.shared.getAuthorizationStatus { result in
    switch result {
    case .success(let status):
        switch status {
        case .notDetermined, .denied, .authorized, .provisional, .unsupported:
            logger.debug("[authorizationStatus] \(String(describing: status), privacy: .public)")
        @unknown default:
            logger.debug("[authorizationStatus] unknown")
        }
    case .failure(let error):
        logger.error("[authorizationStatus] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

<!-- id: open-notification-settings src: 24ea475c -->
### 알림 설정 열기

시스템 설정의 알림 페이지를 엽니다.

```swift
MacNotificationManager.shared.openNotificationSettings { result in
    if case .failure(let error) = result {
        // 시스템이 페이지를 열지 않았으면 .openSettingsFailed입니다.
        logger.error("[openNotificationSettings] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

<!-- id: reset-notification-permission-macos-263 src: bcf740bd -->
### 알림 권한 초기화 (macOS 26.3)

개발 중에 거부한 권한을 초기화하려면 다음 절차를 사용합니다.

1. **시스템 설정** → **알림**을 엽니다.
2. 목록에서 앱을 **우클릭**합니다.
3. **"알림 재설정..."**을 선택합니다.
4. 확인 다이얼로그에서 **"알림 재설정"**을 누릅니다.
5. 다음 요청 시 권한 다이얼로그가 다시 표시됩니다.

<!-- id: show-notification src: 978d08d8 -->
## 알림 표시

`NotificationContent`를 만들고 `show`를 호출합니다. 요청의 식별자는 `content.id`입니다.

| 필드 | 규칙 |
|---|---|
| `id` | `A-Z`, `a-z`, `0-9`, `-`, `_`로 이루어진 1~128자 |
| `title` | 1~128자 |
| `body` | 최대 1024자(선택) |
| `subtitle`, `categoryIdentifier` | 선택 |
| `userInfo` | 키 `com.jonghyunkim.nativetoolkit`이 없는 `[String: String]`(선택) |
| `badge` | 알림이 앱 아이콘에 표시하는 배지. `nil`이면 바꾸지 않습니다 |

샘플 앱은 모든 내용을 같은 도우미 함수로 만듭니다.

```swift
NotificationContent(
    id: id,
    title: title,
    body: body,
    subtitle: "MacLibraryExample",
    categoryIdentifier: categoryId,
    userInfo: ["source": "MacLibraryExample", "id": id],
    badge: nil
)
```

`notificationId`는 `"mac-sample-notification"`, `scheduledId`는 `"mac-sample-scheduled"`, `categoryId`는 `"mac-sample-category"`입니다.

<!-- id: immediate src: 0384b12a -->
### 즉시 표시

`trigger`의 기본값은 `.immediate`입니다.

```swift
let immediateId = "\(notificationId)-\(Int(Date().timeIntervalSince1970))"
let content = makeContent(id: immediateId, title: "Immediate Notification", body: "Displayed now")
MacNotificationManager.shared.show(content: content) { result in
    // 시스템이 요청을 추가하면 .success(())가 옵니다.
}
```

<p align="center">
    <img src="/images/macos/notification/Example_MacNotificationManager_ShowImmediate.webp" alt="Example_MacNotificationManager_ShowImmediate" width="400" />
</p>

<!-- id: time-interval-trigger src: e5cf31f0 -->
### 시간 간격 트리거

```swift
let content = makeContent(id: notificationId, title: "10s Notification", body: "Will be shown after 10 seconds")
MacNotificationManager.shared.show(
    content: content,
    trigger: .timeInterval(seconds: 10, repeats: false)
) { result in
    // 1초 미만의 시간 간격, 또는 반복할 때 60초 미만이면 .failure(.invalidTrigger)입니다.
}
```

`NotificationTrigger.isValid`는 0보다 크지 않은 시간 간격(NaN 포함)이나, 반복할 때 60초 미만인 시간 간격에 대해 `false`입니다. `show`, `update`, `schedule`은 이런 트리거를 `invalidTrigger`로 보고하고 아무것도 추가하지 않습니다. `show`와 `schedule`은 1초 미만의 시간 간격도 거부합니다. `update`는 거부하지 않습니다.

<!-- id: calendar-trigger src: 4fd26aa4 -->
### 캘린더 트리거

```swift
let content = makeContent(id: notificationId, title: "Calendar Notification", body: "Will be shown in one minute")
let components = calendarComponents(afterMinutes: 1)
MacNotificationManager.shared.show(
    content: content,
    trigger: .calendar(dateComponents: components, repeats: false)
) { result in
}
```

샘플 앱의 `calendarComponents(afterMinutes:)`는 지금부터 1분 뒤의 연, 월, 일, 시, 분을 `second`를 0으로 설정해 반환합니다. 구성 요소가 없는 캘린더 트리거는 받아들여지지만 발생하지 않습니다.

<!-- id: update-cancel-and-remove src: a8d9d680 -->
## 업데이트, 취소, 삭제

`update`는 같은 식별자의 요청을 추가하며, 이 요청이 대기 중인 요청과 전달된 알림을 대체합니다. 요청의 식별자는 `content.id`이므로 `identifier`에 같은 값을 전달해 주십시오.

```swift
let content = makeContent(id: notificationId, title: "Updated Notification", body: "This content was updated")
MacNotificationManager.shared.update(
    identifier: notificationId,
    content: content,
    trigger: .immediate
) { result in
}
```

<p align="center">
    <img src="/images/macos/notification/Example_MacNotificationManager_UpdateById.webp" alt="Example_MacNotificationManager_UpdateById" width="400" />
</p>

삭제는 completion 없이 바로 반환됩니다.

```swift
// 대기 중인 요청 하나, 그리고 대기 중인 모든 요청.
MacNotificationManager.shared.cancelScheduled(identifier: notificationId)
MacNotificationManager.shared.cancelAllScheduled()

// 전달된 알림 하나, 그리고 전달된 모든 알림.
MacNotificationManager.shared.removeDelivered(identifier: notificationId)
MacNotificationManager.shared.removeAllDelivered()
```

- `cancelAllScheduled`와 `removeAllDelivered`는 호스트 앱이 직접 예약하거나 전달한 것도 삭제합니다.
- 각 삭제에는 `completion`을 받는 형식도 있으며, 시스템의 삭제 호출이 반환된 뒤에 호출됩니다. 이는 호출의 순서를 알려 줄 뿐, 시스템이 삭제를 적용했다는 뜻은 아닙니다. 삭제 후에 요청을 추가하려면 completion에서 추가해 주십시오. 앱 번들이 없으면 `unavailableInProcess`를 보고합니다.

```swift
MacNotificationManager.shared.cancelScheduled(identifier: notificationId) { result in
    // 제거 호출 뒤에 .success(())가 옵니다. 다음 요청은 여기서 추가해 주십시오.
}
```

<!-- id: scheduled-notifications src: f910f830 -->
## 예약 알림

`schedule`은 `.timeInterval` 또는 `.calendar` 트리거를 받습니다. `.immediate`는 `invalidTrigger`로 실패합니다.

```swift
let content = makeContent(id: scheduledId, title: "Scheduled Notification", body: "Scheduled in 10 seconds")
MacNotificationManager.shared.schedule(
    content: content,
    trigger: .timeInterval(seconds: 10, repeats: false)
) { result in
}
```

```swift
let content = makeContent(id: scheduledId, title: "Scheduled Calendar", body: "Scheduled by calendar")
let components = calendarComponents(afterMinutes: 1)
MacNotificationManager.shared.schedule(
    content: content,
    trigger: .calendar(dateComponents: components, repeats: false)
) { result in
}
```

대기 중인 요청과 같은 식별자의 요청은 그 요청을 대체합니다.

<!-- id: cancel-scheduled src: f574be45 -->
### 예약 취소

```swift
MacNotificationManager.shared.cancelScheduled(identifier: scheduledId)
MacNotificationManager.shared.cancelAllScheduled()
```

<!-- id: query src: be6f8567 -->
## 조회

```swift
MacNotificationManager.shared.getScheduled { result in
    switch result {
    case .success(let items):
        // ScheduledNotification: identifier, title, body, trigger
        let ids = items.map { $0.identifier }.joined(separator: ", ")
        logger.debug("[getScheduled] count=\(items.count), ids=[\(ids, privacy: .private)]")
    case .failure(let error):
        logger.error("[getScheduled] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}

MacNotificationManager.shared.getDelivered { result in
    switch result {
    case .success(let items):
        // ActiveNotification: identifier, title, body, date
        let ids = items.map { $0.identifier }.joined(separator: ", ")
        logger.debug("[getDelivered] count=\(items.count), ids=[\(ids, privacy: .private)]")
    case .failure(let error):
        logger.error("[getDelivered] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

<!-- id: badge src: ade2a920 -->
## 배지

```swift
MacNotificationManager.shared.setBadgeCount(1) { result in
    // 시스템이 설정하지 않았으면 .failure(.setBadgeFailed)입니다.
}

// 0이면 배지가 사라집니다.
MacNotificationManager.shared.setBadgeCount(0) { result in
}
```

샘플 앱은 `show` 전과 마찬가지로 두 호출 전에 권한을 확인합니다.

<!-- id: category-and-actions src: cef659ba -->
## 카테고리와 액션

<!-- id: register-category src: dca46114 -->
### 카테고리 등록

카테고리는 알림에 액션 버튼을 부여합니다. `isForeground: true`는 앱을 앞으로 가져오고, `isTextInput: true`는 `textInputPlaceholder`와 함께 답장을 요청합니다.

```swift
let category = NotificationCategory(
    id: categoryId,
    actions: [
        NotificationAction(id: "open", title: "Open", isForeground: true),
        NotificationAction(id: "reply", title: "Reply", isTextInput: true, textInputPlaceholder: "MacLibraryExample reply")
    ]
)
MacNotificationManager.shared.registerCategory(category) { result in
    switch result {
    case .success:
        // 등록되었습니다. 알림을 보내고 배너 위에 포인터를 올린 뒤 Options(▼)를 클릭하면 Open / Reply가 표시됩니다.
        break
    case .failure(let error):
        // .invalidCategory: 1~64자가 아닌 id, 또는 카테고리를 다시 읽었을 때 변경이
        // 보이지 않은 경우입니다(error.isCategoryNotReadBack. 그래도 반영될 수 있습니다).
        logger.error("[registerCategory] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

알림은 `categoryIdentifier`로 지정한 카테고리의 액션을 표시합니다. 샘플 앱의 모든 내용은 `"mac-sample-category"`를 사용합니다.

<p align="center">
    <img src="/images/macos/notification/Example_MacNotificationManager_RegisterCategory.webp" alt="Example_MacNotificationManager_RegisterCategory" width="400" />
</p>

- 같은 식별자의 카테고리는 대체됩니다. 다른 카테고리는 호스트 앱의 것을 포함해 남습니다.
- 변경은 호출 순서대로 적용됩니다. completion은 카테고리를 다시 읽어 확인한 뒤에 옵니다. 그 카테고리를 사용하는 알림은 completion에서 게시해 주십시오.

<!-- id: remove-category src: fde0dcfc -->
### 카테고리 삭제

```swift
MacNotificationManager.shared.removeCategory(identifier: categoryId) { result in
    // 빈 식별자는 .failure(.invalidCategory)입니다.
}
```

<!-- id: notification-events src: 0e0239ca -->
## 알림 이벤트

<!-- id: adding-and-removing-handlers src: e9fba42d -->
### 핸들러 추가와 제거

`MacNotificationManager.shared.events`는 `NotificationEventHub`입니다([실행 시 리스너 등록](#listening-at-launch) 참조). `add(_:)`는 `NotificationEventRegistration`을 반환합니다. 핸들러가 더 이상 필요 없으면 이를 `remove(_:)`에 전달합니다.

```swift
@MainActor
final class NotificationEventObserver {
    private var registration: NotificationEventRegistration?

    func start() throws(NotificationDomainError) {
        registration = try MacNotificationManager.shared.events.add { event in
            // 메인 액터에서.
        }
    }

    func stop() {
        if let registration {
            // 즉시: 핸들러는 더 이상 이벤트를 받지 않으며, 지금 전달 중인 이벤트도 받지 않습니다.
            MacNotificationManager.shared.events.remove(registration)
        }
        registration = nil
    }
}
```

- 같은 등록에 대한 두 번째 `remove(_:)`는 아무것도 하지 않습니다.
- 보관된 이벤트를 넘겨받는 도중에 자신을 제거한 핸들러는 나머지 이벤트를 남아 있는 핸들러 중 가장 오래된 것에 넘깁니다. 남은 핸들러가 없으면 그 이벤트는 다시 보관됩니다.
- 사용 중단된 리시버(`onActionReceived`, `onTextInputActionReceived`)는 핸들러가 아닙니다. 보관된 이벤트를 받지도 않고, 라이브러리가 이벤트를 보관하는 것을 막지도 않습니다. 둘 다 사용하면 이벤트가 두 번 도착합니다.

<!-- id: launch-response src: 40732375 -->
### 실행 시 응답

`launchResponse()`는 앱을 실행한 응답을 반환하거나 `nil`을 반환합니다.

```swift
do throws(NotificationDomainError) {
    if let response = try MacNotificationManager.shared.launchResponse() {
        // 같은 응답이 isLaunchResponse가 true인 채로 events에도 전달됩니다.
        logger.debug("[launchResponse] actionId: \(response.actionIdentifier, privacy: .public)")
    }
} catch {
    // installDelegate() 전에는 .delegateNotInstalled입니다.
}
```

- 실행 시 응답은 프로세스의 첫 번째 응답으로, 앱이 처음 활성화되기 전에 도착했고 (이전 delegate가 아니라) 라이브러리가 처리한 응답입니다.
- `installDelegate()`를 `main` 안이나 `applicationWillFinishLaunching(_:)`까지 호출한 경우에만 분류됩니다. 그 밖의 경우 `launchResponse()`는 항상 `nil`입니다. 실행 직후에는 응답이 아직 도착하지 않아 `nil`일 수 있으므로, `events`의 핸들러와 `isLaunchResponse`를 기준으로 처리해 주십시오.

<!-- id: errors-and-async-forms src: edd35adf -->
## 오류와 async 형식

<!-- id: async-forms src: 705c49ad -->
### async 형식

`async` 형식은 `NotificationDomainError`만 던지므로(typed throws), `catch`에서 케이스로 분기할 수 있습니다.

```swift
Task {
    do throws(NotificationDomainError) {
        let content = makeContent(id: notificationId, title: "Immediate Notification", body: "Displayed now")
        try await MacNotificationManager.shared.show(content: content, trigger: .immediate)
        let scheduled = try await MacNotificationManager.shared.getScheduled()
        logger.debug("[getScheduled] count=\(scheduled.count)")
    } catch {
        switch error {
        case .invalidContent, .invalidTrigger, .invalidUserInfo:
            // 콘텐츠 또는 트리거: 아무것도 추가되지 않았습니다.
            break
        case .addFailed(let detail):
            // 시스템이 요청을 추가하지 않았습니다(detail.domain, detail.code).
            logger.error("[show] addFailed: \(detail.domain, privacy: .public) \(detail.code)")
        case .unavailableInProcess:
            // 앱 번들이 없는 프로세스.
            break
        default:
            logger.error("[show] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
        }
    }
}
```

`openNotificationSettings`에는 `async` 형식이 없습니다. completion이 없는 삭제에도 없습니다.

<!-- id: permission-request-forms src: 87b43684 -->
### 권한 요청 형식

| 형식 | 거부 | 포그라운드 |
|---|---|---|
| `requestPermission(options:completion:)`(1.x) | `.failure(.permissionDenied)`, 또는 시스템이 거부를 오류로 보고한 경우 `.failure(.permissionRequestFailed)` | 확인하지 않음 |
| `requestPermission(options:presenter:completion:)`과 그 `async` 형식 | `.success(false)` / `false` | `presenter: .foreground`인 경우에만 확인하며, 앱이 활성 상태가 아닌 동안에는 `notForeground`로 실패함 |

```swift
Task {
    do throws(NotificationDomainError) {
        let granted = try await MacNotificationManager.shared.requestPermission(options: [.alert, .sound, .badge], presenter: .applicationModal)
        logger.debug("[requestPermission] granted: \(granted, privacy: .public)")
    } catch {
        // 요청 자체가 실패하면(거부가 아니라) .permissionRequestFailed(underlying:)입니다.
    }
}
```

- 사용자가 이미 결정한 경우에도 요청은 항상 시스템에 전달됩니다. 나중에 추가한 옵션을 요청할 수 있도록 하기 위해서이며, 결과는 시스템의 답입니다.
- 시스템은 `.providesAppNotificationSettings`를 요청한 앱에만 `.openSettings` 이벤트를 보냅니다.

<!-- id: error-cases src: e1a9b6e3 -->
### 오류 케이스

`NotificationDomainError`(`errorCode`는 아래 번호이고, `errorMessage`는 고정된 영어 문장입니다):

| 코드 | 케이스 | 조건 |
|---|---|---|
| 1001 | `unsupportedOS(minimum:)` | OS가 macOS 15.0보다 오래됨 |
| 1002 | `permissionDenied` | 1.x의 `requestPermission`이 오류 없이 온 거부를 보고함 |
| 1003 | `permissionRequestFailed(underlying:)` | 권한 요청이 시스템 오류로 실패함. 시스템은 거부도 이 방식(`UNError.notificationsNotAllowed`)으로 보고하며, 1.x의 `requestPermission`은 이를 1003으로 그대로 전달함 |
| 1006 | `delegateNotInstalled` | `installDelegate()` 전의 `events.add(_:)` 또는 `launchResponse()` |
| 1007 | `unavailableInProcess` | 앱 번들이 없는 프로세스. 알림 센터에는 접근하지 않았음 |
| 1008 | `notForeground` | 앱이 활성 상태가 아닌 동안의 `presenter: .foreground` |
| 1101 | `invalidContent(reason:)` | [알림 표시](#show-notification)의 규칙을 벗어난 `id`, `title`, `body` |
| 1102 | `invalidTrigger(reason:)` | 0보다 크지 않거나, 반복할 때 60 미만인 시간 간격. `show`와 `schedule`에서는 1초 미만. `schedule`에서의 `.immediate` |
| 1103 | `invalidCategory(reason:)` | 1~64자가 아닌 카테고리 id, `removeCategory`의 빈 식별자, 또는 카테고리를 다시 읽었을 때 보이지 않은 변경(`isCategoryNotReadBack`) |
| 1105 | `invalidUserInfo` | userInfo가 키 `com.jonghyunkim.nativetoolkit`을 사용함 |
| 1201 | `addFailed(underlying:)` | 시스템이 요청을 추가하지 않음(`show`, `update`, `schedule`) |
| 1204 | `setBadgeFailed(underlying:)` | 시스템이 배지 수를 설정하지 않음 |
| 1205 | `openSettingsFailed(underlying:)` | 시스템이 설정 페이지를 열지 않음 |

`FailureDetail`은 시스템이 보고한 `NSError`의 도메인과 코드를 가집니다. 이후 버전에서 케이스가 추가될 수 있습니다. 라이브러리는 library evolution으로 빌드되어 있으므로, 라이브러리의 열거형에 대한 `switch`는 모든 케이스를 나열하더라도 `@unknown default` 분기가 필요합니다.

<!-- id: not-verified src: bdea989d -->
## 확인하지 않은 것

다음은 2.0.0에서 확인하지 않았습니다. 앱에서 시험해 보지 않고 의존하지 마세요.

- `setBadgeCount` 이후 Dock 아이콘에 표시되는 배지. 호출과 결과는 확인했습니다. 아이콘은 사람이 보는 확인이 필요하며, 아직 하지 않았습니다.
- macOS 26에서 배너에 입력한 답장. 테스트가 배너를 조작할 수 없었습니다. macOS 15에서는 확인했습니다.

<!-- id: c-abi src: 17a9695b -->
## C ABI

- C에서, 그리고 C 라이브러리를 호출할 수 있는 언어(C#, Rust, Dart, Go 등)에서 같은 알림을 사용하기 위한 API입니다. 함수는 `mac-native-toolkit-capi-{{lib.macos}}.xcframework`의 `MacLibraryCApi.framework`에 있으며, Swift API를 호출합니다. 같은 버전의 `mac-native-toolkit-capi-{{lib.macos}}.xcframework`와 `mac-native-toolkit-{{lib.macos}}.xcframework`를 모두 앱 타깃에 추가해 주십시오(Embed & Sign). 헤더는 `<NativeToolkitC/Common.h>`와 `<NativeToolkitC/Notification.h>`입니다(프레임워크에서는 `<MacLibraryCApi/NativeToolkitC/Notification.h>`. `dist/{{release}}/mac/include/NativeToolkitC/`에도 있습니다). 요건과 XCFramework를 추가하는 절차는 매뉴얼 상단의 [지원 플랫폼: macOS](index.md#supported-platform-macos-arm64-x86-64)에, 모든 기능에 공통되는 규칙은 마찬가지로 매뉴얼 상단의 [C ABI](index.md#c-abi)에 있습니다.
- **delegate.** 이벤트와 앱이 활성 상태인 동안의 표시에는 `ntk_notification_install`이 필요합니다. [delegate 설치](#installing-the-delegate)의 `installDelegate()`와 마찬가지로, 호스트의 네이티브 코드가 실행이 끝나기 전에 메인 스레드에서 호출합니다. `main` 안이나 `applicationWillFinishLaunching:`까지 호출해 주십시오. `NSApp`은 필요하지 않습니다. 메인 스레드에서 호출해야 하는 함수는 이것뿐이며, 이 함수는 먼저 스레드를 확인합니다. 다른 스레드에서는 앱 번들이 없는 프로세스에서도 바로 `NTK_NOTIFICATION_ERROR_WRONG_THREAD`를 반환하고 아무것도 하지 않습니다. 앱 번들이 없는 프로세스의 메인 스레드에서는 `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`를 반환합니다. C ABI와 Swift API는 같은 delegate를 설치하므로 어느 쪽을 호출해도, 둘 다 호출해도 됩니다. 설치될 때까지 두 `_add_*_listener` 함수와 `ntk_notification_get_launch_response_async`는 `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED`를 반환합니다. 다른 함수는 동작합니다. 이전 delegate의 규칙은 [다른 알림과 이전 delegate](#other-notifications-and-the-previous-delegate)와 같습니다.
- **스레드.** 그 밖의 모든 함수는 어느 스레드에서든 호출할 수 있으며, 메인 스레드를 기다리는 함수는 없습니다. 완료, 이벤트, 받아들여진 호출의 `release`는 메인 스레드에서 호출되며, 호출을 메인 스레드에서 한 경우 그 호출 안에서 호출되는 일은 없습니다. 다른 스레드에서 호출하면 완료가 함수가 반환되기 전에 올 수 있으므로 완료는 `user_data`로 대응시켜 주십시오.
- **`release`.** 완료 콜백을 받는 함수가 `NTK_NOTIFICATION_ERROR_NONE`을 반환하면 받아들여졌다는 뜻입니다. 그러면 콜백은 프로세스가 살아 있는 동안 정확히 한 번 오고, 그 뒤에 `release`(`NULL`이 아니면)가 옵니다. 리스너(`ntk_notification_add_interaction_listener`, `ntk_notification_add_settings_request_listener`)는 제거될 때까지 0개 이상의 이벤트를 받으며, 그 `release`는 제거 뒤에 옵니다. 그 밖의 값은 거부를 뜻합니다. 콜백은 호출되지 않으며, `release`는 함수가 반환되기 전에 호출한 스레드에서 이미 호출되었습니다. `NULL` 콜백은 거부됩니다. 다른 스레드에서 리스너를 제거한 뒤에도 그 `release`까지는 이벤트가 올 수 있으므로, `user_data`는 `release`에서 해제해 주십시오.
- **앱 번들 없음.** 알림 센터에 닿을 수 있는 모든 함수(읽기 함수, `_free` 함수, 내용 세터, `ntk_notification_listener_remove`를 제외한 전부)는 앱 번들이 없는 프로세스에서 다른 어떤 확인보다 먼저 `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`를 반환합니다. `ntk_notification_install`은 그보다 먼저 스레드를 확인합니다.
- **내용 빌더**(`ntk_notification_content`)는 세터가 받은 것을 복사하며, 스레드 안전하지 않습니다. 작업은 내용을 복사하므로 호출이 반환된 뒤에 내용을 해제하거나 바꿔도 됩니다. `_free(NULL)`은 아무것도 하지 않습니다.
- **macOS의 제한.** `ntk_notification_content_create`는 빈 id나 제목을 `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`로 거부합니다. `A-Z`, `a-z`, `0-9`, `-`, `_`로 이루어진 1~128자가 아닌 id, 128자를 넘는 제목, 1024자를 넘는 본문은 빌더가 받아들이지만, `show`와 `schedule`을 `INVALID_PARAMETER`로 완료시킵니다(권한이 없으면 `PERMISSION_DENIED`가 먼저 옵니다). `ntk_notification_update_async`는 내용의 id를 사용하지 않습니다. 인수 `identifier`가 알림의 식별자이며(`NULL`이나 `""`는 호출에서 `INVALID_PARAMETER`), 위 규칙을 벗어난 `identifier`나 제한을 넘는 제목 또는 본문은 이를 `INVALID_PARAMETER`로 완료시킵니다. 카테고리 id는 1~64자입니다.
- **구조체.** 0으로 채우고 `struct_size`에 구조체의 `sizeof`를 설정한 것이 기본값이며, `reserved` 필드는 0이어야 합니다. 0으로 채운 `ntk_notification_trigger`는 0초의 `TIME_INTERVAL` 트리거이며 거부되므로, `kind`와 사용하는 종류의 필드를 설정해 주십시오. `NULL` 트리거는 `IMMEDIATE`입니다. 범위를 벗어난 값, 알 수 없는 비트, 필요한 곳의 빈 식별자, 잘못된 `struct_size`는 `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`를 반환합니다. 이 버전이 아는 구조체 너머의 0이 아닌 바이트는 `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`를 반환합니다. `ntk_notification_trigger`와 `ntk_notification_action`의 플래그는 `uint8_t`입니다.
- **문자열**은 NUL로 끝나는 UTF-8이며 엄격하게 확인됩니다. 잘못된 UTF-8은 `INVALID_PARAMETER`입니다. 반환되는 텍스트는 핸들이 해제될 때까지 유효합니다. `out_size`는 `NULL`이어도 됩니다.
- **U+0000을 포함한 식별자.** 식별자에 U+0000을 포함한 알림은 라이브러리 밖의 코드만 만들 수 있으며, 테스트되지 않았고 지원하지 않습니다. C ABI가 그 알림에 대해 넘겨주는 식별자로는 그 알림을 삭제하거나 대체하지 못할 수 있습니다.
- **권한 확인.** Swift API와 달리 `ntk_notification_show_async`, `_update_async`, `_schedule_async`는 먼저 권한을 읽습니다. 상태가 authorized나 provisional이 아니면 `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED`로 완료되며 아무것도 추가하지 않습니다(`update`는 아무것도 대체하지 않습니다). 확인 직후에 바뀐 상태는 잡지 못합니다.
- **권한 요청**에는 포그라운드가 필요하지 않습니다. 시스템은 알림 센터에서 묻습니다. 이 질문은 알림으로 표시됩니다. 집중 모드 중이거나 배너가 꺼져 있으면 사용자가 알아차리지 못할 수 있고, 사용자가 답하기 전에 앱이 종료되면 권한은 거부됩니다. 거부는 `NTK_NOTIFICATION_ERROR_NONE`과 값 0으로 완료됩니다.
- **`system_code`**와 `ntk_last_system_code()`는 macOS에서 항상 0입니다.
- **콜백은 예외를 던지면 안 됩니다**(C++나 C#의 예외, Rust의 panic이 콜백 밖으로 나가면 안 됩니다). 또한 메인 스레드를 오래 막으면 안 됩니다. 열거형은 값이 늘어날 수 있으므로 `default` 분기를 작성해 주십시오.

<!-- id: installing-the-delegate-and-receiving-events src: 15ea5add -->
### delegate 설치와 이벤트 수신

```c
static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* 메인 스레드에서. 이벤트는 받는 쪽의 것이므로 지금이든 나중이든 해제해 주십시오. */
    size_t id_size = 0;
    const char* notification_id = ntk_notification_interaction_notification_id(event, &id_size);
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);
    const char* user_text = ntk_notification_interaction_user_text(event, NULL);       /* 텍스트 입력 액션이 아니면 NULL */
    const char* user_info = ntk_notification_interaction_user_info_json(event, NULL);  /* 문자열로 된 JSON 객체 */
    int32_t launched_the_app = ntk_notification_interaction_is_launch(event);
    if (user_text != NULL) {
        /* 답장(빈 답장이면 ""): 샘플 카테고리의 "reply". */
    } else if (action_id != NULL && strcmp(action_id, "com.apple.UNNotificationDefaultActionIdentifier") == 0) {
        /* 본문 클릭. */
    } else {
        /* 액션 버튼: 샘플 카테고리의 "open". */
    }
    (void)user_data; (void)notification_id; (void)user_info; (void)launched_the_app;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_settings_request(void* user_data, ntk_notification_settings_request* request)
{
    /* 시스템이 앱 자체의 알림 설정을 표시해 달라고 요청했습니다. */
    const char* notification_id = ntk_notification_settings_request_notification_id(request, NULL);
    if (notification_id == NULL) {
        /* 요청이 알림에서 온 것이 아닙니다. */
    }
    (void)user_data;
    ntk_notification_settings_request_free(request);
}

static void NTK_CALL on_launch_response(void* user_data, ntk_notification_error error, uint32_t system_code,
                                        ntk_notification_interaction* response)
{
    /* 앱을 실행한 응답이 없거나 아직 도착하지 않았으면 NULL입니다. */
    if (error == NTK_NOTIFICATION_ERROR_NONE && response != NULL) {
        /* 같은 응답이 is_launch가 설정된 채로 상호작용 리스너에도 전달됩니다. */
    }
    (void)user_data; (void)system_code;
    ntk_notification_interaction_free(response);   /* NULL이면 아무것도 하지 않음 */
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 접수된 등록마다 마지막 콜백 뒤에 정확히 한 번 호출됩니다. */
    (void)user_data;
}

/* 호스트의 시작 코드에서, 메인 스레드에서: main의 NSApplicationMain 전, 또는
   applicationWillFinishLaunching:에서. */
ntk_notification_error error = ntk_notification_install();
if (error == NTK_NOTIFICATION_ERROR_WRONG_THREAD) {
    return;   /* 메인 스레드가 아님: 아무것도 설치되지 않았습니다. */
}
if (error == NTK_NOTIFICATION_ERROR_NOT_SUPPORTED) {
    return;   /* 앱 번들이 없음(명령줄 도구): 알림을 사용할 수 없습니다. */
}

/* 리스너도 앱 시작 중에 추가합니다. 첫 번째 C 리스너가 추가될 때까지 라이브러리는 두 종류를
   합쳐 마지막 32개의 이벤트를 보관하며(Swift의 이벤트 핸들러가 이미 받고 있으면 보관하지 않습니다),
   앱을 실행한 클릭도 여기에 포함되어 첫 번째 추가 때 전달됩니다. 그 뒤로는 그 종류의 리스너가
   하나도 활성화되어 있지 않은 동안 온 이벤트를 종류별로 마지막 32개까지 보관해 다음 리스너에 전달합니다. */
ntk_notification_listener* interactions = NULL;
error = ntk_notification_add_interaction_listener(&on_interaction, NULL, &release_user_data, &interactions);
ntk_notification_listener* settings_requests = NULL;
error = ntk_notification_add_settings_request_listener(&on_settings_request, NULL, &release_user_data,
                                                       &settings_requests);
if (error == NTK_NOTIFICATION_ERROR_NOT_INITIALIZED) {
    /* ntk_notification_install이 delegate를 설치하지 않았습니다. */
}

/* 아직 리스너를 등록할 수 없는 곳에서는 대신 실행 시 응답을 요청합니다. */
error = ntk_notification_get_launch_response_async(&on_launch_response, NULL, &release_user_data);

/* 더 이상 필요 없음. 메인 스레드에서 호출하면 이후 이벤트가 콜백에 오지 않습니다. 다른
   스레드에서 호출하면 release_user_data까지 이벤트가 올 수 있습니다. 핸들은 이제 무효입니다. */
ntk_notification_listener_remove(interactions);
ntk_notification_listener_remove(settings_requests);
```

`action_id`는 원래의 식별자입니다. 카테고리 액션의 식별자이거나, 본문 클릭에서는 시스템의 `com.apple.UNNotificationDefaultActionIdentifier`입니다. userInfo JSON은 문자열 값만 담으며, 라이브러리의 키는 제거됩니다.

<!-- id: the-permission-and-settings src: 041196f5 -->
### 권한과 설정

```c
static void NTK_CALL on_permission(void* user_data, ntk_notification_error error, uint32_t system_code,
                                   int32_t granted)
{
    if (error == NTK_NOTIFICATION_ERROR_NONE) {
        /* granted는 1 또는 0: 거부는 NONE과 0입니다. */
    } else if (error == NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED) {
        /* 요청 자체가 실패했습니다. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL on_status(void* user_data, ntk_notification_error error, uint32_t system_code,
                               ntk_notification_authorization_status status)
{
    /* 실패한 완료의 상태는 NOT_DETERMINED입니다. */
    switch (status) {
    case NTK_NOTIFICATION_STATUS_NOT_DETERMINED:
    case NTK_NOTIFICATION_STATUS_DENIED:
    case NTK_NOTIFICATION_STATUS_AUTHORIZED:
    case NTK_NOTIFICATION_STATUS_PROVISIONAL:
    case NTK_NOTIFICATION_STATUS_UNSUPPORTED:
    default:
        break;
    }
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL on_settings_opened(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED) {
        /* 시스템이 페이지를 열지 않았습니다. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0이면 ALERT, SOUND, BADGE를 요청합니다. 요청은 항상 시스템에 전달되므로, 나중에
   추가된 옵션도 요청됩니다. */
ntk_notification_permission_options options = NTK_NOTIFICATION_PERMISSION_ALERT | NTK_NOTIFICATION_PERMISSION_SOUND
                                            | NTK_NOTIFICATION_PERMISSION_BADGE
                                            | NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS;
ntk_notification_error error = ntk_notification_request_permission_async(options, &on_permission, NULL,
                                                                         &release_user_data);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* 거부됨(알 수 없는 비트): on_permission은 호출되지 않으며, release_user_data는 이미 호출되었습니다. */
}

/* authorized와 provisional이면 1, 그 밖에는 0입니다. */
error = ntk_notification_has_permission_async(&on_permission, NULL, &release_user_data);
error = ntk_notification_get_authorization_status_async(&on_status, NULL, &release_user_data);

/* 시스템 설정의 알림 페이지. */
error = ntk_notification_open_settings_async(&on_settings_opened, NULL, &release_user_data);

uint32_t system_code = ntk_last_system_code();   /* macOS에서는 항상 0 */
```

설정 요청 리스너가 요청을 받는 것은 앱이 `NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS`를 요청한 경우뿐입니다.

<!-- id: the-content-builder-showing-and-scheduling src: 160d6ff0 -->
### 내용 빌더, 표시, 예약

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
        /* 권한 없음: 아무것도 추가되지 않았습니다(update는 아무것도 대체하지 않았습니다). */
    } else if (error == NTK_NOTIFICATION_ERROR_INVALID_PARAMETER) {
        /* id, title, body가 macOS의 제한을 벗어남: 아무것도 추가되지 않았습니다. */
    } else if (error == NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED) {
        /* 시스템이 요청을 추가하지 않았습니다. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 콘텐츠: id와 title은 필수이며 비어 있으면 안 됩니다. */
ntk_notification_content* content = NULL;
if (ntk_notification_content_create("mac-sample-notification", "Immediate Notification", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_body(content, "Displayed now");
ntk_notification_content_set_subtitle(content, "MacLibraryExample");    /* NULL이면 제거됩니다 */
ntk_notification_content_set_category(content, "mac-sample-category");  /* NULL 또는 ""이면 제거됩니다 */
/* 문자열 값. 같은 키는 항목을 대체합니다. "com.jonghyunkim.nativetoolkit"은 거부됩니다. */
ntk_notification_content_add_user_info(content, "source", "MacLibraryExample");
ntk_notification_content_add_user_info(content, "id", "mac-sample-notification");
ntk_notification_content_set_badge(content, -1);                        /* 0 이상. -1: 설정되지 않음 */

/* 지금: NULL 트리거는 IMMEDIATE입니다. 요청의 식별자는 content의 id입니다. */
ntk_notification_error error = ntk_notification_show_async(content, NULL, &on_done, NULL, &release_user_data);

/* 10초 뒤: 1 이상이며, 반복할 때는 60 이상입니다. */
ntk_notification_trigger trigger;
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL;
trigger.seconds = 10.0;
error = ntk_notification_show_async(content, &trigger, &on_done, NULL, &release_user_data);
ntk_notification_content_free(content);

/* 매주 월요일 9:00. 비트가 설정된 필드만 읽습니다. weekday 1은 일요일입니다. */
ntk_notification_content* scheduled = NULL;
if (ntk_notification_content_create("mac-sample-scheduled", "Scheduled Calendar", &scheduled)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(scheduled, "Scheduled by calendar");
    memset(&trigger, 0, sizeof trigger);
    trigger.struct_size = (uint32_t)sizeof trigger;
    trigger.kind = NTK_NOTIFICATION_TRIGGER_CALENDAR;
    trigger.calendar_fields = NTK_NOTIFICATION_CALENDAR_WEEKDAY | NTK_NOTIFICATION_CALENDAR_HOUR
                            | NTK_NOTIFICATION_CALENDAR_MINUTE;
    trigger.weekday = 2;
    trigger.hour = 9;
    trigger.minute = 0;
    trigger.repeats = 1;
    /* schedule은 TIME_INTERVAL 또는 CALENDAR를 받습니다. IMMEDIATE와 NULL은 INVALID_PARAMETER입니다. */
    error = ntk_notification_schedule_async(scheduled, &trigger, &on_done, NULL, &release_user_data);
    ntk_notification_content_free(scheduled);
}

/* "mac-sample-notification"을 대체합니다(없으면 추가합니다). NULL 트리거: 지금. 식별자는 첫 번째
   인수이며, content의 id는 사용하지 않습니다. */
ntk_notification_content* updated = NULL;
if (ntk_notification_content_create("mac-sample-notification", "Updated Notification", &updated)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(updated, "This content was updated");
    error = ntk_notification_update_async("mac-sample-notification", updated, NULL, &on_done, NULL,
                                          &release_user_data);
    ntk_notification_content_free(updated);
}
```

범위를 벗어난 트리거(유한하지 않거나 0보다 크지 않은 seconds, 반복하지 않을 때 1 미만 또는 반복할 때 60 미만, 필드가 없는 캘린더 트리거, 범위를 벗어난 필드: month 1-12, day 1-31, hour 0-23, minute와 second 0-59, weekday 1-7)는 아무것도 추가되기 전에 호출에서 `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`를 반환합니다.

<!-- id: removing-and-listing src: 44b3389b -->
### 삭제와 목록

```c
static void NTK_CALL on_list(void* user_data, ntk_notification_error error, uint32_t system_code,
                             ntk_notification_list* list)
{
    /* error가 NONE이 아니면 list는 NULL입니다. 목록은 받는 쪽의 것이므로 해제해 주십시오. */
    size_t count = (error == NTK_NOTIFICATION_ERROR_NONE) ? ntk_notification_list_count(list) : 0;
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* identifier = ntk_notification_list_identifier_at(list, i, NULL);
        const char* title = ntk_notification_list_title_at(list, i, NULL);
        const char* body = ntk_notification_list_body_at(list, i, NULL);          /* NULL: 없음 */
        int64_t delivered_at = ntk_notification_list_date_millis_at(list, i);     /* 예약이면 0 */
        (void)identifier; (void)title; (void)body; (void)delivered_at;
    }
    (void)user_data; (void)system_code;
    ntk_notification_list_free(list);
}

static void NTK_CALL on_removed(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    /* 시스템의 제거 호출이 반환된 뒤입니다. 제거한 뒤에 요청을 추가하려면 여기서 추가해 주십시오. */
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 대기 중인 요청과 전달된 알림: userInfo도 트리거도 없습니다. */
ntk_notification_error error = ntk_notification_get_scheduled_async(&on_list, NULL, &release_user_data);
error = ntk_notification_get_delivered_async(&on_list, NULL, &release_user_data);

/* ""는 아무것도 제거하지 않고 NONE으로 완료됩니다. NULL은 INVALID_PARAMETER입니다. */
error = ntk_notification_cancel_scheduled_async("mac-sample-scheduled", &on_removed, NULL, &release_user_data);
error = ntk_notification_remove_delivered_async("mac-sample-notification", &on_removed, NULL, &release_user_data);

/* 호스트 앱이 직접 예약하거나 전달한 것도 제거합니다. */
error = ntk_notification_cancel_all_scheduled_async(&on_removed, NULL, &release_user_data);
error = ntk_notification_remove_all_delivered_async(&on_removed, NULL, &release_user_data);
```

`ntk_notification_list_date_millis_at`은 1970년부터의 밀리초(1970년 이전은 음수)이며, 예약된 알림이나 범위를 벗어난 인덱스에서는 0입니다.

<!-- id: the-badge-and-categories src: e904b4f7 -->
### 배지와 카테고리

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED) {
        /* 시스템이 배지 개수를 설정하지 않았습니다. */
    } else if (error == NTK_NOTIFICATION_ERROR_STORAGE_FAILED) {
        /* 카테고리를 다시 읽었을 때 카테고리 변경이 보이지 않았습니다. 그래도 반영될 수 있습니다. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0이면 배지가 사라집니다. 음수는 INVALID_PARAMETER입니다. */
ntk_notification_error error = ntk_notification_set_badge_count_async(1, &on_done, NULL, &release_user_data);

/* 샘플 카테고리: Open(앱을 앞으로 가져옴)과 Reply(텍스트 입력). 배열의 모든
   요소는 같은 struct_size를 가집니다. */
ntk_notification_action actions[2];
memset(actions, 0, sizeof actions);
actions[0].struct_size = (uint32_t)sizeof actions[0];
actions[0].id = "open";
actions[0].title = "Open";
actions[0].is_foreground = 1;
actions[1].struct_size = (uint32_t)sizeof actions[1];
actions[1].id = "reply";
actions[1].title = "Reply";
actions[1].is_text_input = 1;
actions[1].text_input_placeholder = "MacLibraryExample reply";   /* is_text_input일 때만 */

ntk_notification_category category;
memset(&category, 0, sizeof category);
category.struct_size = (uint32_t)sizeof category;
category.id = "mac-sample-category";   /* 1~64자 */
category.actions = actions;
category.action_count = 2;

/* 호출한 순서대로 적용되며, 같은 id의 카테고리를 대체합니다. 다른 카테고리는 남습니다.
   콜백은 카테고리를 다시 읽은 뒤에 옵니다. 그 카테고리를 사용하는 알림은 여기서 보내 주십시오. */
error = ntk_notification_register_category_async(&category, &on_done, NULL, &release_user_data);

/* ""는 아무것도 제거하지 않고 NONE으로 완료됩니다. 64자를 넘으면 INVALID_PARAMETER입니다. */
error = ntk_notification_remove_category_async("mac-sample-category", &on_done, NULL, &release_user_data);
```

<!-- id: error-values-and-the-swift-api src: 032b8259 -->
### 오류 값과 Swift API

`ntk_notification_error`입니다. 값 0~5는 macOS C ABI의 모든 기능에서 같은 의미입니다. 헤더에는 0~20의 모든 값이 선언되어 있지만, macOS의 알림 함수는 5~9, 11, 12, 14, 17을 반환하지 않습니다.

| 값 | 이름 | 조건 |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | 성공. 콜백을 받는 함수에서는 받아들여짐 |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | 잘못된 인수: `NULL`, 잘못된 UTF-8, 빈 식별자, 범위를 벗어난 값, 알 수 없는 비트, 잘못된 `struct_size` 또는 0이 아닌 `reserved`, 예약된 userInfo 키, 잘못된 트리거. 완료에서는 내용과 카테고리에 대한 macOS의 제한 |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | `ntk_notification_install`(또는 `installDelegate()`) 전의 리스너 또는 실행 시 응답 |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | 앱 번들이 없는 프로세스, macOS 15.0보다 오래된 OS, 또는 이 버전이 모르는 부분에 구조체가 0이 아닌 값을 가지고 있음 |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | 그 밖의 실패(자세한 내용은 로그에 있음) |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | 권한이 없는 상태에서의 `show`, `update`, `schedule` |
| 13 | `NTK_NOTIFICATION_ERROR_STORAGE_FAILED` | 카테고리를 다시 읽었을 때 카테고리 변경이 보이지 않음(그래도 적용될 수 있음) |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | 시스템이 설정 페이지를 열지 않음 |
| 16 | `NTK_NOTIFICATION_ERROR_WRONG_THREAD` | 메인 스레드가 아닌 곳에서의 `ntk_notification_install`(그 반환값으로만) |
| 18 | `NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED` | 시스템이 요청을 추가하지 않음 |
| 19 | `NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED` | 시스템이 배지 수를 설정하지 않음 |
| 20 | `NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED` | 권한 요청 자체가 실패함(거부가 아님) |

| Swift API | C ABI |
|---|---|
| `MacNotificationManager.shared` | -(함수는 매니저가 필요 없습니다) |
| `installDelegate()` / `isDelegateInstalled` | `ntk_notification_install`(`.installed`, `.alreadyInstalled`, `.reinstalled`는 `NONE`) / - |
| `NotificationContent` | `ntk_notification_content_create`와 그 세터 |
| `NotificationTrigger` | `ntk_notification_trigger`(`NULL`은 `IMMEDIATE`) |
| `NotificationAction` / `NotificationCategory` | `ntk_notification_action` / `ntk_notification_category` |
| `show` / `update` / `schedule` | `ntk_notification_show_async` / `_update_async` / `_schedule_async`(권한 확인 포함) |
| `cancelScheduled` / `cancelAllScheduled`(completion 포함) | `ntk_notification_cancel_scheduled_async` / `_cancel_all_scheduled_async` |
| `removeDelivered` / `removeAllDelivered`(completion 포함) | `ntk_notification_remove_delivered_async` / `_remove_all_delivered_async` |
| `getScheduled` / `getDelivered` | `ntk_notification_get_scheduled_async` / `_get_delivered_async`(트리거 없음) |
| `hasPermission` / `getAuthorizationStatus` | `ntk_notification_has_permission_async` / `_get_authorization_status_async` |
| `requestPermission(options:presenter: .applicationModal)` | `ntk_notification_request_permission_async` |
| `openNotificationSettings` | `ntk_notification_open_settings_async` |
| `setBadgeCount` | `ntk_notification_set_badge_count_async` |
| `registerCategory` / `removeCategory` | `ntk_notification_register_category_async` / `_remove_category_async` |
| `events`(`.response` / `.openSettings`) | `ntk_notification_add_interaction_listener` / `_add_settings_request_listener` |
| `events.remove(_:)` | `ntk_notification_listener_remove` |
| `launchResponse()` | `ntk_notification_get_launch_response_async` |

C ABI에 없는 것: 성공 이외의 `installDelegate()` 결과, `isDelegateInstalled`, 권한 요청의 1.x 형식(거부를 실패로 보고), `presenter: .foreground`와 `.window(_:)`, 목록으로 얻은 예약 알림의 트리거, completion이 없는 삭제, 시스템 실패의 `FailureDetail`, 사용 중단된 리시버입니다.
