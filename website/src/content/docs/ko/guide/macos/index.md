---
title: "macOS"
sidebar:
  order: 1
translation:
  intro: "aed6b7aa"
---

<!-- id: supported-platform-macos-arm64-x86-64 src: 47718112 -->
## 지원 플랫폼: macOS arm64, x86_64

macOS 라이브러리는 두 개의 XCFramework로 배포합니다.

| XCFramework | 대상 | 내용 |
|---|---|---|
| `mac-native-toolkit-{{lib.macos}}.xcframework` | Swift에서 호출하는 경우 | Swift API(`MacLibrary.framework`, 모듈 `MacLibrary`) |
| `mac-native-toolkit-capi-{{lib.macos}}.xcframework` | C, C++, Objective-C, 그리고 다른 언어에서 호출하는 경우 | C ABI(`MacLibraryCApi.framework`, 헤더 `NativeToolkitC/`). Swift API를 호출하므로 위의 XCFramework에 의존합니다. 둘 다 임베드해 주세요 |

`dist/{{release}}/mac/include/NativeToolkitC/`에는 C ABI XCFramework와 같은 헤더가 들어 있습니다. 헤더에서 바인딩을 생성하는 도구를 위한 것입니다.

요구 사항:

- 앱의 최소 배포 대상이 macOS 15.0 이상. 라이브러리는 macOS 15.8.3과 macOS 26.7.5에서 테스트했습니다. 지원하는 그 밖의 버전(15.0~15.8.2, 26.7.5 이외의 26 버전)은 테스트하지 않았습니다. macOS 27은 테스트하지 않았으며, 이후 릴리스에서 지원할 예정입니다
- 앱이 Swift API를 사용하는 경우 Xcode 26.3 이상(Xcode가 라이브러리의 Swift 인터페이스를 읽기 때문). C ABI만 사용하는 앱은 어떤 Xcode 26으로도 빌드할 수 있습니다. `dist/{{release}}/mac/`의 XCFramework는 Xcode 26.6으로 빌드했습니다
- 라이브러리는 앱 안에서 동작합니다(`NSApplication`이 메인 런 루프를 실행하는 `.app` 번들). 명령줄 도구처럼 앱 번들이 없는 프로세스에서는 알림 작업이 알림 센터에 접근하지 않고 실패합니다
- 두 프레임워크 모두 동적 프레임워크이며, 유니버설(arm64와 x86_64)이고, 심볼릭 링크가 있는 버전 관리형 번들입니다(절차 1 참조). 링커의 애드혹 서명만 있고 Team ID는 없습니다. **Embed & Sign**으로 설정하면 Xcode가 앱의 인증서로 다시 서명합니다
- iOS 라이브러리와 달리 macOS 프레임워크에는 개인정보 보호 매니페스트(`PrivacyInfo.xcprivacy`)가 없습니다

절차:

1. `mac-native-toolkit-{{lib.macos}}.xcframework`를 Xcode 프로젝트 하위 `Frameworks` 폴더(없으면 생성)에 복사합니다. C ABI를 사용하는 경우 `mac-native-toolkit-capi-{{lib.macos}}.xcframework`도 같은 곳에 복사합니다. 복사는 프레임워크 안의 심볼릭 링크를 유지하는 Finder, `cp -R`, `ditto`로 해 주세요. 심볼릭 링크를 파일의 사본으로 바꾸는 도구는 프레임워크를 망가뜨리며, 그러면 서명이 `bundle format is ambiguous (could be app or framework)`로 실패합니다. 복사본을 확인하려면 `ls -l Frameworks/mac-native-toolkit-{{lib.macos}}.xcframework/macos-arm64_x86_64/MacLibrary.framework/Versions/Current`를 실행합니다. `Current -> A`가 표시되면 됩니다.
2. Xcode 26.3 이상(C ABI만 사용하는 앱은 어떤 Xcode 26이든 가능)에서 프로젝트를 열고 **Project Navigator**에서 앱 타깃을 선택합니다.
3. **General** 탭에서 **Frameworks, Libraries, and Embedded Content**의 **+**를 클릭합니다.
4. **Add Other...** → **Add Files...**를 선택하고 `Frameworks/`에서 XCFramework(또는 두 XCFramework)를 추가합니다.
5. 각 XCFramework의 Embed 설정을 **Embed & Sign**으로 지정합니다. 여기서 추가한 XCFramework의 프레임워크와 헤더는 Xcode가 스스로 찾으므로 `Framework Search Paths`에 항목을 추가할 필요가 없습니다.
6. **Signing & Capabilities**에서 Team 설정이 올바른지 확인하고, 아래의 [코드 서명과 Library Validation](#code-signing-and-library-validation)을 읽어 주세요.
7. **Product** → **Clean Build Folder**를 실행한 뒤 **Run**으로 빌드/실행합니다.
8. 오류 없이 실행되면 통합이 완료된 것입니다.

Unity에서 사용하는 경우는 `unity-native-plugin` 저장소를 참조해 주세요.

이 라이브러리는 Swift(샘플 앱), C 및 Objective-C 시험용 앱, `unity-native-plugin`을 통한 Unity에서 호출하여 확인했습니다. Flutter, Rust, Godot 등 다른 환경에서는 확인하지 않았습니다.

<!-- id: code-signing-and-library-validation src: 3aef62a5 -->
### 코드 서명과 Library Validation

Hardened Runtime이 켜져 있으면 Library Validation에 의해 앱은 Apple 또는 앱 자신의 Team이 서명한 프레임워크만 로드할 수 있습니다. 두 프레임워크가 로드되는지는 앱에 어떤 서명이 있는지에 따라 정해집니다.

| 앱 | Hardened Runtime | 결과 |
|---|---|---|
| 자신의 Team 인증서로 서명(프레임워크도 Embed & Sign으로 서명) | 켜짐 | 로드됩니다. 릴리스에는 이것을 사용해 주세요 |
| Team ID가 없는 애드혹 서명("Sign to Run Locally") | 꺼짐 | 로드됩니다 |
| 애드혹 서명 | 켜짐. entitlement `com.apple.security.cs.disable-library-validation` 있음 | 로드됩니다 |
| 애드혹 서명 | 켜짐. 그 entitlement 없음 | **실행되지 않습니다**. 앱과 프레임워크의 Team ID가 다르므로 dyld가 프레임워크의 로드를 거부하고, 앱은 시작할 때 크래시 리포트를 남기고 멈춥니다 |

Team 없이 개발하는 동안에는 Hardened Runtime을 끄거나 `com.apple.security.cs.disable-library-validation`을 추가해 주세요. 릴리스에서는 앱과 두 프레임워크를 같은 Team의 인증서로 서명하고 Library Validation을 켠 채로 두세요. 확인한 것: 하나의 Team의 Apple Development 인증서로 서명한 앱과 두 프레임워크가 Hardened Runtime을 켠 상태에서 로드되고 동작합니다. Developer ID 인증서로 하는 서명과 공증(notarization)은 확인하지 않았습니다.

샌드박스 앱(App Sandbox)에서는 C ABI로 다음을 확인했습니다. 알림 delegate의 설치와 리스너 추가, 이름 있는 페이스트보드의 생성, 쓰기, 읽기, 제거, 알림 다이얼로그의 표시와 취소, 그리고 선택한 경로를 나중에 읽은 열기 패널과 그 뒤의 Share 피커입니다. 나머지(알림 표시, 일반 페이스트보드, 저장 패널, 이름을 지정한 공유 서비스)는 샌드박스에서 확인하지 않았습니다. 열기 패널과 저장 패널에는 사용자가 선택한 파일에 대한 entitlement가 필요합니다. [다이얼로그 기능](dialog.md#macdialogmanager)의 macOS 절을 참조해 주세요.

<!-- id: notification-delegate src: db25275d -->
### 알림 delegate

알림 이벤트(클릭, 액션 버튼, 텍스트 입력 응답, 앱 자체의 알림 설정을 표시해 달라는 시스템의 요청)와 앱이 활성 상태일 때 표시하는 알림에는 라이브러리의 `UNUserNotificationCenter` delegate가 필요합니다. 앱 시작이 끝나기 전에 메인 스레드에서 설치해 주세요. `main`, SwiftUI의 `App.init`, 또는 애플리케이션 delegate의 `applicationWillFinishLaunching(_:)`까지가 그 시점입니다.

- Swift API: `MacNotificationManager.shared.installDelegate()`
- C ABI: 앱의 네이티브 코드에서 `ntk_notification_install()`을 호출합니다. 앱 시작 후에 자체 코드를 실행하기 시작하는 런타임(게임 엔진의 스크립트, Dart isolate 등)에서는 앱을 실행한 응답에 대해 너무 늦습니다. 그 응답은 실행 시 응답이 아니라 일반 이벤트로 전달됩니다

라이브러리는 이전에 설정되어 있던 delegate를 보관하고 그쪽으로 전달합니다. 라이브러리가 만들지 않은 알림은, 그 delegate가 해당 메서드를 구현하고 있으면 그 delegate로 전달됩니다. 자체 delegate는 라이브러리의 delegate를 설치하기 전에 설정하고, 그 뒤에 다른 `UNUserNotificationCenter` delegate를 설정하지 마세요. 설정하면 라이브러리가 이벤트를 받지 못하게 됩니다. [알림 기능](notification.md#installing-the-delegate)의 macOS 절을 참조해 주세요.

<!-- id: c-abi src: 936bb909 -->
### C ABI

C ABI는 C, C++, Objective-C, 그리고 다른 언어에서 라이브러리를 호출하는 앱을 위한 것입니다. Swift 앱은 Swift API를 직접 호출해 주세요.

- 헤더는 프레임워크에서 `#include <MacLibraryCApi/NativeToolkitC/Notification.h>`처럼 포함하거나, `dist/{{release}}/mac/include`를 헤더 검색 경로에 추가하고 `#include <NativeToolkitC/Notification.h>`라고 씁니다. 모듈을 활성화한 Objective-C에서는 `@import MacLibraryCApi;`라고 쓸 수 있습니다
- 모든 함수는 어느 스레드에서든 호출할 수 있으며(`ntk_notification_install`만 메인 스레드 전용입니다), 어떤 함수도 메인 스레드를 기다리지 않습니다. 완료, 이벤트, 수락된 호출의 `release`는 메인 큐에서 비동기로 전달됩니다(`ntk_dialog_cancel`로 취소한 다이얼로그의 완료는 메인 큐가 아니라 메인 런 루프를 통해 메인 스레드에서 전달됩니다). 메인 큐는 런타임이 만든 스레드가 아닐 수 있습니다. Dart에서는 `NativeCallable.isolateLocal`이 아니라 `NativeCallable.listener`를 사용해 주세요. 입구에서 거부된 호출은 오류를 반환하고, 반환하기 전에 호출한 스레드에서 `release`를 호출합니다
- 앱의 메인 스레드는 AppKit 앱처럼 런 루프를 실행하고 있어야 합니다. 라이브러리의 다이얼로그나 패널이 열려 있는 동안에도 메인 큐는 계속 동작하므로 다른 완료가 도착합니다. 앱이 `DispatchQueue.main.async` 블록 안에서 시작한 모달 세션은 메인 큐를 붙잡으므로, 라이브러리의 완료는 그 세션이 닫힐 때까지 기다립니다(사라지지는 않습니다)
- 다이얼로그, 열기 패널과 저장 패널, Share는 앱이 앞에 있어야 합니다. 앱이 활성 상태이고, 키 윈도(없으면 메인 윈도)가 보이며 최소화되지 않았고 활성 Space에 있어야 합니다. 그렇지 않으면 `NOT_FOREGROUND`로 완료됩니다. 윈도가 없는 앱(메뉴 막대 앱)은 C ABI로 이것들을 표시할 수 없습니다. Swift API는 윈도 없이도 다이얼로그를 표시할 수 있습니다. Share는 항상 그 윈도의 콘텐츠 뷰에 표시됩니다. 알림 권한 요청과 알림 설정 화면은 앱이 앞에 있을 필요가 없습니다
- 다른 앱이 일반 페이스트보드에 넣은 내용을 읽으면 macOS가 사용자에게 붙여넣기를 허용할지 물을 수 있습니다(macOS 15.4 이상). macOS가 묻는 동안에도 메인 스레드는 계속 동작합니다. 거부된 읽기는 오류가 아니라 빈 값으로 읽힙니다. [클립보드 기능](clipboard.md#privacy-what-macos-may-ask)의 macOS 절을 참조해 주세요
- 앱 번들이 없는 프로세스에서는 알림 센터에 접근할 수 있는 모든 알림 함수(읽기 함수, `_free` 함수, 콘텐츠 빌더의 setter, `ntk_notification_listener_remove`를 제외한 전부)가 `NOT_SUPPORTED`를 반환합니다. `ntk_notification_install`은 먼저 스레드를 확인합니다. 메인 스레드가 아니면 앱 번들의 유무와 관계없이 `WRONG_THREAD`를 반환합니다
- 문자열은 NUL로 끝나는 UTF-8입니다. macOS에서 `ntk_last_system_code()`는 항상 0입니다

알려진 제한:

- U+0000을 포함하는 알림 식별자(라이브러리를 거치지 않고 추가한 알림만 가질 수 있습니다)와 U+0000을 포함하는 Share 서비스 제목은 테스트하지 않았으며 지원하지 않습니다.
- U+0000을 포함하는 클립보드 타입 식별자(다른 앱이 페이스트보드에 넣은 것)는 그 자리를 U+FFFD로 바꿔 보고하며, `ntk_clipboard_read_data_async`는 그 타입을 읽을 수 없습니다.

함수, 스레드, 오류는 각 기능 페이지의 macOS 절에 있는 C ABI 항목에 정리되어 있습니다.

<!-- id: crash-reports src: a2e7a22d -->
### 크래시 리포트

앱의 크래시 리포트에서 라이브러리의 줄에는 함수 이름 대신 주소가 나옵니다. 릴리스에는 주소를 함수 이름과 줄 번호로 바꾸는 디버그 심볼(dSYM)이 첨부되어 있습니다.

1. [릴리스](https://github.com/kimjh4941/native-toolkit/releases/tag/{{release}})에서 `native-toolkit-{{release}}-symbols-mac.zip`을 내려받아 풉니다. 앱에 넣은 XCFramework와 같은 릴리스의 파일을 사용해 주세요. dSYM에는 arm64와 x86_64가 모두 들어 있습니다. Intel Mac의 리포트에는 아래 명령에서 `-arch x86_64`를 사용합니다.
2. dSYM 폴더로 이동해(`cd native-toolkit-{{release}}-symbols-mac/macos-arm64_x86_64`) UUID를 비교합니다. 리포트의 "Binary Images"에 있는 `MacLibrary`의 UUID가 `dwarfdump --uuid MacLibrary.framework.dSYM` 출력 중 하나와 같아야 합니다.
3. 같은 폴더에서 `MacLibrary`의 로드 주소("Binary Images" 줄의 첫 번째 주소)와 확인할 줄의 주소를 넘깁니다.

   ```bash
   xcrun atos -arch arm64 -o MacLibrary.framework.dSYM/Contents/Resources/DWARF/MacLibrary -l <load address> <address>...
   ```

`MacLibraryCApi`의 줄에는 `MacLibraryCApi.framework.dSYM`을 사용합니다. 크래시 리포트를 모으는 서비스에도 같은 dSYM을 넘길 수 있습니다. dSYM 안의 소스 파일 폴더 이름은 `x`로 바꾸어 두었습니다. 파일 이름과 줄 번호는 실제 값이며, 소스는 저장소의 해당 릴리스 태그에 있습니다.
