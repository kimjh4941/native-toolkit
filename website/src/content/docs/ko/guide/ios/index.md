---
title: "iOS"
sidebar:
  order: 1
translation:
  intro: "355f5e74"
---

<!-- id: supported-platform-ios-device-arm64-simulator-arm64-x86-64 src: 05c81b85 -->
## 지원 플랫폼: iOS（실기기: arm64 / Simulator: arm64, x86_64）

iOS 라이브러리는 두 개의 XCFramework로 배포합니다.

| XCFramework | 대상 | 내용 |
|---|---|---|
| `ios-native-toolkit-{{lib.ios}}.xcframework` | Swift에서 호출하는 경우 | Swift API(`IosLibrary.framework`, 모듈 `IosLibrary`)와 그 개인정보 보호 매니페스트 |
| `ios-native-toolkit-capi-{{lib.ios}}.xcframework` | C, C++, Objective-C, 그리고 다른 언어에서 호출하는 경우 | C ABI(`IosLibraryCApi.framework`, 헤더 `NativeToolkitC/`). Swift API를 호출하므로 위의 XCFramework에 의존합니다. 둘 다 임베드해 주세요 |

`dist/{{release}}/ios/include/NativeToolkitC/`에는 C ABI XCFramework와 같은 헤더가 들어 있습니다. 헤더에서 바인딩을 생성하는 도구를 위한 것입니다.

요구 사항:

- 앱의 최소 배포 대상이 iOS 18.0 이상
- 앱이 Swift API를 사용하는 경우 Xcode 26.3 이상(Xcode가 라이브러리의 Swift 인터페이스를 읽기 때문). C ABI만 사용하는 앱은 어떤 Xcode 26으로도 빌드할 수 있습니다
- 라이브러리는 UIKit 앱 안에서 동작합니다. 앱 확장(App Extension)과 명령줄 도구는 지원하지 않습니다
- 두 프레임워크 모두 동적 프레임워크이며 서명되어 있지 않습니다. **Embed & Sign**으로 설정하면 Xcode가 앱의 인증서로 서명합니다

절차:

1. `ios-native-toolkit-{{lib.ios}}.xcframework`를 Xcode 프로젝트 하위 `Frameworks` 폴더(없으면 생성)에 복사합니다. C ABI를 사용하는 경우 `ios-native-toolkit-capi-{{lib.ios}}.xcframework`도 같은 곳에 복사합니다.
2. Xcode 26.3 이상(C ABI만 사용하는 앱은 어떤 Xcode 26이든 가능)에서 프로젝트를 열고 **Project Navigator**에서 앱 타깃을 선택합니다.
3. **General** 탭에서 **Frameworks, Libraries, and Embedded Content**의 **+**를 클릭합니다.
4. **Add Other...** → **Add Files...**를 선택하고 `Frameworks/`에서 XCFramework(또는 두 XCFramework)를 추가합니다.
5. 각 XCFramework의 Embed 설정을 **Embed & Sign**으로 지정합니다. 여기서 추가한 XCFramework의 프레임워크와 헤더는 Xcode가 스스로 찾으므로 `Framework Search Paths`에 항목을 추가할 필요가 없습니다.
6. **Signing & Capabilities**에서 Team 설정이 올바른지 확인합니다.
7. **Product** → **Clean Build Folder**를 실행한 뒤 **Run**으로 빌드/실행합니다.
8. 오류 없이 실행되면 통합이 완료된 것입니다.

<!-- id: privacy-manifest src: 6edd0efd -->
### 개인정보 보호 매니페스트

`IosLibrary.framework`에는 개인정보 보호 매니페스트(`PrivacyInfo.xcprivacy`)가 포함되어 있습니다. 파일 타임스탬프 API를 사유 `C617.1`로 선언하며, 수집하는 데이터와 추적은 없습니다. 아카이브할 때 Xcode가 이를 앱의 개인정보 보호 보고서에 병합합니다.

<!-- id: notification-delegate src: 3ca3af6c -->
### 알림 delegate

알림 이벤트(탭, 액션, 텍스트 입력, 설정 앱의 링크)와 앱이 포그라운드에 있을 때 표시하는 알림에는 라이브러리의 `UNUserNotificationCenter` delegate가 필요합니다. 앱 시작이 끝나기 전에 메인 스레드에서 `application(_:didFinishLaunchingWithOptions:)` 안에서 설치해 주세요(SwiftUI 앱은 `App.init`에서 설치할 수 있습니다).

- Swift API: `IosNotificationManager.installDelegate()`
- C ABI: 앱의 네이티브 코드에서 `ntk_notification_install()`을 호출합니다. 앱 시작 후에 자체 코드를 실행하기 시작하는 런타임(게임 엔진의 스크립트, Dart isolate 등)에서는 너무 늦습니다. 앱을 실행한 탭을 놓치게 됩니다

라이브러리는 이전에 설정되어 있던 delegate를 보관하고 그쪽으로 전달합니다. 라이브러리가 만들지 않은 알림은, 그 delegate가 해당 메서드를 구현하고 있으면 그 delegate로 전달됩니다. 이후에 다른 `UNUserNotificationCenter` delegate를 설정하지 마세요. 설정하면 라이브러리가 이벤트를 받지 못하게 됩니다. [알림 기능](notification.md)의 iOS 절을 참조해 주세요.

<!-- id: c-abi src: 4c5651cf -->
### C ABI

C ABI는 C, C++, Objective-C, 그리고 다른 언어에서 라이브러리를 호출하는 앱을 위한 것입니다. Swift 앱은 Swift API를 직접 호출해 주세요.

- 헤더는 프레임워크에서 `#include <IosLibraryCApi/NativeToolkitC/Notification.h>`처럼 포함하거나, `dist/{{release}}/ios/include`를 헤더 검색 경로에 추가하고 `#include <NativeToolkitC/Notification.h>`라고 씁니다. 모듈을 활성화한 Objective-C에서는 `@import IosLibraryCApi;`라고 쓸 수 있습니다
- 모든 함수는 어느 스레드에서든 호출할 수 있으며(`ntk_notification_install`만 메인 스레드 전용입니다), 어떤 함수도 메인 스레드를 기다리지 않습니다. 완료, 이벤트, 수락된 호출의 `release`는 메인 큐에서 비동기로 전달되며, 이는 런타임이 만든 스레드가 아닐 수 있습니다. Dart에서는 `NativeCallable.isolateLocal`이 아니라 `NativeCallable.listener`를 사용해 주세요. (입구에서 거부된 호출은 오류를 반환하고, 반환하기 전에 호출한 스레드에서 `release`를 호출합니다)
- 다이얼로그, Share, 알림 설정 화면, 아직 응답하지 않은 알림 권한 요청은 포그라운드에 있는 scene이 필요합니다. 앱이 백그라운드에 있을 때 호출하면 `NOT_FOREGROUND`로 완료됩니다. 앱의 여러 창을 나란히 표시하는 iPad에서는 어느 창에 표시될지 정해져 있지 않습니다. Swift API에서는 이를 위해 presenter를 지정할 수 있습니다
- 다른 앱이 클립보드에 넣은 내용을 읽으면(`ntk_clipboard_read_async`, `ntk_clipboard_read_data_async`) iOS가 사용자에게 붙여넣기 허용을 요청할 수 있으며, 사용자가 응답할 때까지 앱의 메인 스레드가 멈춥니다. 메인 스레드가 계속 동작하게 하려면 `ntk_clipboard_load_item_async`를 사용해 주세요. 이 함수는 메인 스레드를 멈추지 않으며 `ntk_clipboard_cancel_load`로 취소할 수 있습니다
- 문자열은 NUL로 끝나는 UTF-8입니다. iOS에서 `ntk_last_system_code()`는 항상 0입니다

함수, 스레드, 오류는 각 기능 페이지의 iOS 절에 있는 C ABI 항목에 정리되어 있습니다.

<!-- id: crash-reports src: 8b8e1e20 -->
### 크래시 리포트

앱의 크래시 리포트에서 라이브러리의 줄에는 함수 이름 대신 주소가 나옵니다. 릴리스에는 주소를 함수 이름과 줄 번호로 바꾸는 디버그 심볼(dSYM)이 첨부되어 있습니다.

1. [릴리스](https://github.com/kimjh4941/native-toolkit/releases/tag/{{release}})에서 `native-toolkit-{{release}}-symbols-ios.zip`을 내려받아 풉니다. 앱에 넣은 XCFramework와 같은 릴리스의 파일을 사용해 주세요. `ios-arm64`는 실제 기기용, `ios-arm64_x86_64-simulator`는 시뮬레이터용입니다.
2. dSYM 폴더로 이동해(`cd native-toolkit-{{release}}-symbols-ios/ios-arm64`) UUID를 비교합니다. 리포트의 "Binary Images"에 있는 `IosLibrary`의 UUID가 `dwarfdump --uuid IosLibrary.framework.dSYM` 출력 중 하나와 같아야 합니다.
3. 같은 폴더에서 `IosLibrary`의 로드 주소("Binary Images" 줄의 첫 번째 주소)와 확인할 줄의 주소를 넘깁니다.

   ```bash
   xcrun atos -arch arm64 -o IosLibrary.framework.dSYM/Contents/Resources/DWARF/IosLibrary -l <load address> <address>...
   ```

`IosLibraryCApi`의 줄에는 `IosLibraryCApi.framework.dSYM`을 사용합니다. 크래시 리포트를 모으는 서비스에도 같은 dSYM을 넘길 수 있습니다. dSYM 안의 소스 파일 폴더 이름은 `x`로 바꾸어 두었습니다. 파일 이름과 줄 번호는 실제 값이며, 소스는 저장소의 해당 릴리스 태그에 있습니다.
