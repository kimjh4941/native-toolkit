---
title: "native-toolkit 매뉴얼"
translation:
  intro: "13e606ce"
---

<!-- id: purpose-of-this-manual src: 68657c7a -->
## 이 매뉴얼의 목적

- 자동 생성 문서(Dokka / DocC / Doxygen)만으로는 다루기 어려운 도입 절차와 실무 운영 포인트를 정리합니다.

<!-- id: generated-documentation-api-references src: d609ffd4 -->
## 자동 생성 문서(API 레퍼런스)

- 이 사이트에서는 사이드바의 "API 레퍼런스"에서 엽니다. 읽고 있는 매뉴얼과 같은 버전의 문서입니다.
- Android: Kotlin API는 Dokka, C ABI는 Doxygen
- iOS와 macOS: Swift API는 DocC, C ABI는 Doxygen
- Windows: C++ API와 C ABI 각각 Doxygen

<!-- id: download src: 277bcdfa -->
## 다운로드

1. [GitHub의 릴리스 {{release}}](https://github.com/kimjh4941/native-toolkit/releases/tag/{{release}})를 열고 `SHA256SUMS`와 사용할 OS의 zip을 내려받습니다. zip은 `native-toolkit-{{release}}-android.zip`, `-ios.zip`, `-mac.zip`, `-windows.zip`입니다.
2. 두 파일을 내려받은 폴더에서 zip을 확인합니다. `OK`가 나오면 올바른 파일입니다.

   ```bash
   # macOS
   shasum -a 256 --ignore-missing -c SHA256SUMS
   # Linux
   sha256sum --ignore-missing -c SHA256SUMS
   ```

   Windows에서는 PowerShell의 `Get-FileHash native-toolkit-{{release}}-windows.zip` 출력을 `SHA256SUMS`의 줄과 비교합니다.
3. zip을 풉니다. 안에 있는 폴더(예: `native-toolkit-{{release}}-android`)가 이 매뉴얼에서 말하는 `dist/{{release}}/android/`입니다.

같은 파일이 저장소의 `dist/{{release}}/`에도 있습니다. 1.15.0까지의 릴리스에는 zip이 없으므로 해당 릴리스 태그의 `dist/`에서 가져와 주세요.

<!-- id: artifact-locations-distversion src: b13a29ff -->
## 배포 산출물 위치 (`dist/<version>/`)

- Android (Kotlin API): `dist/{{release}}/android/android-native-toolkit-{{lib.android}}.aar`
- Android (C ABI): `dist/{{release}}/android/android-native-toolkit-capi-{{lib.android}}.aar`, 헤더는 `dist/{{release}}/android/include/NativeToolkitC/`
- Android (두 AAR, POM, Gradle Module Metadata를 담은 Maven 저장소): `dist/{{release}}/android/m2/`
- iOS (Swift API): `dist/{{release}}/ios/ios-native-toolkit-{{lib.ios}}.xcframework`
- iOS (C ABI): `dist/{{release}}/ios/ios-native-toolkit-capi-{{lib.ios}}.xcframework`, 헤더는 `dist/{{release}}/ios/include/NativeToolkitC/`에도 있습니다
- Windows (C++ API): `dist/{{release}}/windows/windows-native-toolkit-{{lib.windows}}.nupkg`
- Windows (C ABI): `dist/{{release}}/windows/windows-native-toolkit-capi-{{lib.windows}}.nupkg`
- macOS (Swift API): `dist/{{release}}/mac/mac-native-toolkit-{{lib.macos}}.xcframework`
- macOS (C ABI): `dist/{{release}}/mac/mac-native-toolkit-capi-{{lib.macos}}.xcframework`, 헤더는 `dist/{{release}}/mac/include/NativeToolkitC/`에도 있습니다

<!-- id: native-toolkit src: 542ef312 -->
## Native Toolkit

- native-toolkit은 각 플랫폼의 네이티브 기능을 통합적으로 사용하기 위한 툴킷입니다.
- 패키지에는 Android / iOS / Windows / macOS용 네이티브 플러그인과 샘플이 포함되며, 각 플랫폼의 네이티브 기능을 싱글톤 API로 사용할 수 있습니다.

<!-- id: version src: 6e78919c -->
## 버전

<!-- id: 1150 src: b4c90a02 -->
### 1.15.0

- macOS 라이브러리는 2.0.0이 되었습니다. Swift 6 동시성 어노테이션, 새 오류 케이스, 더 이상 메인 큐를 멈추지 않는 다이얼로그, 앱 시작 시 설치하는 알림 delegate, 알림 이벤트, 요청 취소, C ABI를 포함합니다. `UnityMacPlugin`은 제거되었습니다. [macOS 라이브러리를 2.0.0으로 마이그레이션](guide/macos/migrate-2-0.md)을 참조해 주세요.

<!-- id: 1140 src: 224e78f8 -->
### 1.14.0

- iOS 라이브러리는 2.0.0이 되었습니다. Swift 6 동시성 어노테이션, 새 오류 케이스, 앱 시작 시 설치하는 알림 delegate, 알림 이벤트, 요청 취소, C ABI를 포함합니다. [iOS 라이브러리를 2.0.0으로 마이그레이션](guide/ios/migrate-2-0.md)을 참조해 주세요.

<!-- id: 1130 src: 1ca9f0e4 -->
### 1.13.0

- Android 라이브러리는 2.0.0이 되었습니다. 새 패키지 이름, 기능별 매니저, C ABI를 포함합니다. [Android 라이브러리를 2.0.0으로 마이그레이션](guide/android/migrate-2-0.md)을 참조해 주세요.

<!-- id: supported-os-versions src: e2c95909 -->
## 지원 OS 버전

- Android 12+
- iOS 18+
- Windows 11+
- macOS 15+

버전 번호가 약속하는 것, 최소 버전을 올리는 시점, 수정이 제공되는 릴리스는 [Versions and support](spec/versions.md)(영어)를 참고하세요.

<!-- id: feature-list src: ba0fd084 -->
## 기능 목록

<!-- id: android src: b6d0cfe4 -->
### Android

- [다이얼로그 기능](guide/android/dialog.md)
  - 기본 다이얼로그
  - 확인 다이얼로그
  - 단일 선택 다이얼로그
  - 다중 선택 다이얼로그
  - 입력 다이얼로그
  - 로그인 다이얼로그
  - 코루틴으로 결과 기다리기
  - 다이얼로그 취소
- [알림 기능](guide/android/notification.md)
  - 알림 권한 (확인, 요청, 요청 취소, 설정 열기)
  - 알림 표시 / 업데이트 / 취소
  - 알림 채널 관리
  - 인터랙션 이벤트 (탭, 액션, 닫기)
  - 진행 상황 알림
  - 포어그라운드 서비스 알림
  - 예약 알림
- [공유 기능](guide/android/share.md)
  - 텍스트 / URL 공유
  - 이미지 공유
  - 파일 공유
  - 리치 프리뷰
  - 커스텀 Chooser Action (Android 14+)
  - Direct Share Target
  - 콜백 포함 공유
  - 선택 이벤트 (선택된 앱)
  - 수신 공유 콘텐츠 처리
- [클립보드 기능](guide/android/clipboard.md)
  - 복사 (일반 텍스트, HTML, URI, 여러 텍스트)
  - 민감 정보 복사 (미리보기 억제, Android 13+)
  - 읽기 / 데이터 존재 확인 / 메타데이터 확인
  - 지우기
  - 클립보드 변경 감시

위의 Android 기능은 C ABI(`libntk.so`의 `ntk_*` 함수)를 통해 C, C++, 그리고 다른 언어(C#, Rust, Dart 등)에서도 사용할 수 있습니다. 단, 수신 공유 콘텐츠 처리는 앱 자체의 Activity에서 하는 작업이므로 제외됩니다. C 함수는 각 기능 페이지에 정리되어 있습니다. "라이브러리 통합 방법"의 [C ABI](guide/android/index.md#c-abi)도 참조해 주세요.

<!-- id: ios src: 1c679e8c -->
### iOS

- [다이얼로그 기능](guide/ios/dialog.md)
  - 기본 다이얼로그
  - 확인 다이얼로그
  - 파괴적 다이얼로그
  - 액션 시트
  - 입력 다이얼로그
  - 로그인 다이얼로그
  - 하나의 요청에 하나의 결과 (`DialogRequest`, async)
  - 표시에 사용할 뷰 컨트롤러 지정 (presenter)
  - 다이얼로그 취소
- [알림 기능](guide/ios/notification.md)
  - 앱 시작 시 설치하는 delegate (이전 delegate로 전달)
  - 권한 (확인, 요청, 권한 상태, 설정 열기)
  - 알림 표시 / 업데이트 / 취소 / 제거
  - 예약 알림 (시간 간격, 캘린더, 위치)
  - 첨부 파일 포함 알림
  - 배지
  - 카테고리 및 액션
  - 알림 이벤트 (탭, 액션, 텍스트 입력, 설정 앱의 링크)와 앱을 실행한 알림
- [공유 기능](guide/ios/share.md)
  - 텍스트 / URL 공유
  - 리치 프리뷰
  - 이미지 / 파일 공유 (단일 및 여러 개)
  - 결합 콘텐츠 (제목, 액티비티 타입 제외)
  - presenter와 결과 (시트가 닫힌 방식)
- [클립보드 기능](guide/ios/clipboard.md)
  - 복사 (일반 텍스트, HTML, URL, 이미지 파일 / 데이터, 색상, 커스텀 데이터, 여러 텍스트, 다중 표현)
  - 복사 옵션 (localOnly, 만료 시각)
  - 추가
  - 읽기 / 데이터 읽기 / 메타데이터 스냅샷
  - 이름 있는 / 고유 페이스트보드 수명 주기
  - 비동기 로드 (텍스트 / URL / 이미지 / 파일)와 개별 로드 취소
  - 패턴 감지 (11종)
  - 클립보드 변경 감시
  - 시스템 붙여넣기 버튼 (UIPasteControl)

위의 iOS 기능은 C ABI(`ios-native-toolkit-capi-{{lib.ios}}.xcframework`의 `ntk_*` 함수)를 통해 C, C++, Objective-C, 그리고 다른 언어에서도 사용할 수 있습니다. 단, 시스템 붙여넣기 버튼, 클립보드 로드 일괄 취소, 클립보드 타임아웃과 제한의 사용자 지정, 표시에 사용할 뷰 컨트롤러 지정(C ABI는 포그라운드에 있는 것을 사용합니다), 알림의 포그라운드 표시 옵션, 임시(provisional) 알림 권한, 연·월·일·시·분·초 이외의 날짜 구성 요소를 사용하는 캘린더 트리거, 목록으로 가져온 알림의 `userInfo`는 제외됩니다. C 함수는 각 기능 페이지에 정리되어 있습니다. "라이브러리 통합 방법"의 [C ABI](guide/ios/index.md#c-abi)도 참조해 주세요.

<!-- id: windows src: 9ac8a807 -->
### Windows

- [다이얼로그 기능](guide/windows/dialog.md)
  - 기본 다이얼로그
  - 파일 선택 다이얼로그
  - 다중 파일 선택 다이얼로그
  - 폴더 선택 다이얼로그
  - 다중 폴더 선택 다이얼로그
  - 파일 저장 다이얼로그
- [알림 기능](guide/windows/notification.md)
  - 알림 표시 / 업데이트 / 취소
  - 예약 알림
  - 진행 알림
  - 배지 (패키지 앱)
  - 액션 버튼 및 텍스트 입력

- [클립보드 기능](guide/windows/clipboard.md)
  - 복사 (텍스트, HTML, 파일, 이미지, 사용자 정의 형식, 여러 형식 동시 지정)
  - 쓰기 옵션 (히스토리 제외, 동기화 제외, 민감 정보)
  - 붙여넣기 (텍스트, HTML, 파일, 이미지, 사용자 정의 형식)
  - 형식 검사 (존재 여부, 목록, 우선 형식)
  - 지우기
  - 클립보드 변경 감시
  - 지연 렌더링 (형식 예약, 요청 시 생성)
  - 클립보드 히스토리 (사용 가능 여부, 목록, 복원, 삭제, 고정되지 않은 항목 지우기, 취소)

<!-- id: mac src: 6435c010 -->
### Mac

- [다이얼로그 기능](guide/macos/dialog.md)
  - 기본 다이얼로그 (아이콘, suppression 체크박스, 도움말 버튼)
  - 파일 선택 다이얼로그
  - 다중 파일 선택 다이얼로그
  - 폴더 선택 다이얼로그
  - 다중 폴더 선택 다이얼로그
  - 파일 저장 다이얼로그
  - 하나의 요청에 하나의 결과 (`DialogRequest`, async)
  - 다이얼로그 취소
  - 표시하기 전에 확인하는 것 (presenter)
- [알림 기능](guide/macos/notification.md)
  - 앱 시작 시 설치하는 delegate (이전 delegate로 전달)
  - 권한 (확인, 요청, 권한 상태, 설정 열기)
  - 알림 표시 / 업데이트 / 취소 / 제거
  - 예약 알림 (시간 간격, 캘린더)
  - 배지
  - 카테고리 및 액션
  - 알림 이벤트 (클릭, 액션, 텍스트 입력, 앱의 알림 설정을 표시해 달라는 시스템의 요청)와 앱을 실행한 알림
- [Share 기능](guide/macos/share.md)
  - 피커를 통한 텍스트 / URL / 이미지 / 파일 공유(단일 및 다중)
  - 피커에서 서비스 제외
  - 개별 서비스 직접 실행(recipients, subject)
  - 서비스 실행 가능 여부 확인
  - 윈도와 앵커 뷰 선택 (presenter)
- [클립보드 기능](guide/macos/clipboard.md)
  - 복사 (텍스트, URL, 이미지, 여러 항목, 다중 표현)
  - 복사 옵션 (localOnly, 기본값 활성)
  - 추가
  - 읽기 / 데이터 읽기 / 타입으로 걸러낸 스냅샷
  - 이름 있는 / 고유 페이스트보드 수명 주기
  - 감지 (패턴, 값, 메타데이터. macOS 15.4 이상)와 개별 감지 취소
  - 클립보드 변경 감시 (여러 수신자)
  - 시스템 붙여넣기 버튼 (PasteButton)
  - 지우기

위의 macOS 기능은 C ABI(`mac-native-toolkit-capi-{{lib.macos}}.xcframework`의 `ntk_*` 함수)를 통해 C, C++, Objective-C, 그리고 다른 언어에서도 사용할 수 있습니다. 단, 시스템 붙여넣기 버튼, 클립보드 제한의 사용자 지정, 공유 서비스의 실행 가능 여부 확인, 윈도나 공유 앵커의 선택(C ABI는 앞에 있는 윈도를 사용합니다), 목록으로 가져온 예약 알림의 트리거는 제외됩니다. C 함수는 각 기능 페이지에 정리되어 있습니다. "라이브러리 통합 방법"의 [C ABI](guide/macos/index.md#c-abi)도 참조해 주세요.

<!-- id: samples src: 1fac1254 -->
### 샘플

- Android 샘플
  - Android Studio를 설치합니다.
    - <a href="https://developer.android.com/studio" target="_blank" rel="noopener noreferrer">참고 사이트</a>
  - Android Studio를 실행합니다.
  - "File" → "Open..."를 선택합니다.
  - `native-toolkit/android/AndroidLibraryExample`를 선택하고 "Open" 버튼을 클릭합니다.
  - Android 기기를 연결합니다.
  - "Run" 버튼을 클릭해 샘플 앱을 설치합니다.
    <p align="center">
        <img src="/images/android/overview/Example_Top.webp" alt="Example_Top" width="400" />
    </p>

- iOS 샘플
  - Xcode를 설치합니다.
    - <a href="https://developer.apple.com/xcode" target="_blank" rel="noopener noreferrer">참고 사이트</a>
  - Xcode를 실행합니다.
  - "Open Existing Project..."를 선택합니다.
  - `native-toolkit/ios/IosWorkspace.xcworkspace`를 선택하고 "Open" 버튼을 클릭합니다.
  - "Run" 버튼을 클릭해 샘플 앱을 설치합니다.
    <p align="center">
        <img src="/images/ios/overview/Example_Top.webp" alt="Example_Top" width="400" />
    </p>

- Windows 샘플
  - Visual Studio 2022를 설치합니다.
    - <a href="https://visualstudio.microsoft.com/vs/" target="_blank" rel="noopener noreferrer">참고 사이트</a>
  - Visual Studio 2022를 실행합니다.
  - "Open a project or solution"을 선택합니다.
  - `native-toolkit\windows\WindowsLibraryExample\WindowsLibraryExample.sln`을 선택하고 "Open" 버튼을 클릭합니다.
  - "Debug" → "Start Debugging"을 선택해 샘플 앱을 설치합니다.
    <p align="center">
        <img src="/images/windows/overview/Example_Top.webp" alt="Example_Top" width="800" />
    </p>

- Mac 샘플
  - Xcode를 설치합니다.
    - <a href="https://developer.apple.com/xcode" target="_blank" rel="noopener noreferrer">참고 사이트</a>
  - Xcode를 실행합니다.
  - "Open Existing Project..."를 선택합니다.
  - `native-toolkit/mac/MacWorkspace.xcworkspace`를 선택하고 "Open" 버튼을 클릭합니다.
  - "Run" 버튼을 클릭해 샘플 앱을 설치합니다.
    <p align="center">
        <img src="/images/macos/overview/Example_Top.webp" alt="Example_Top" width="800" />
    </p>
