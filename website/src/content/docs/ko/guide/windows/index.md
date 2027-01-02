---
title: "Windows"
sidebar:
  order: 1
translation:
  intro: "d598026a"
---

<!-- id: supported-platform-windows-x64-win-x64 src: 498177aa -->
## 지원 플랫폼: Windows x64（win-x64）

Windows 라이브러리는 하나의 구현을 두 개의 NuGet 패키지로 배포합니다. 호출 방식에 맞는 쪽을 설치해 주세요. 둘 다 설치해도 괜찮습니다.

| 패키지 | 대상 | 내용 |
|---|---|---|
| `NativeToolkit` | C++에서 호출하는 경우 | C++ API 공개 헤더(`NativeToolkit/`)와 정적 라이브러리 |
| `NativeToolkit.CApi` | C에서, 그리고 다른 언어에서 호출하는 경우 | C ABI 공개 헤더(`NativeToolkitC/`), `NativeToolkitC.dll`, 그 import 라이브러리 |

`NativeToolkit`은 MSVC v143, `/std:c++20`, DLL 런타임(`/MD`, `/MDd`), x64로 만든 정적 라이브러리입니다. 이 설정이 다른 프로젝트는 LNK2038로 링크에 실패합니다. `NativeToolkit.CApi`에는 이런 제약이 없습니다. 헤더가 C99만으로 작성되어 있기 때문입니다.

둘 다 `Microsoft.WindowsAppSDK.Foundation`과 `Microsoft.WindowsAppSDK.Runtime` 2.7.2에 의존하며 NuGet이 함께 복원합니다. WinUI 3처럼 Windows App SDK의 다른 부분도 사용하는 앱은 `Microsoft.WindowsAppSDK` 2.7.2를 직접 추가해 주세요.

알림을 사용하려면 앱을 실행하는 PC에 Windows App Runtime 2.7.2 또는 그보다 새로운 2.x가 필요합니다([설치 프로그램](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/downloads)). 패키지 식별자가 없는 앱은 `Microsoft.WindowsAppRuntime.Bootstrap.dll`도 실행 파일 옆에 두어야 합니다.

라이브러리의 마이너 버전에서 오류와 enum 값이 추가될 수 있습니다. 이에 대한 `switch`에는 `default` 분기를 작성해 주세요. [Versions and support](../../spec/versions.md)(영어)를 참고하세요.

1. `windows-native-toolkit-{{lib.windows}}.nupkg`와 `windows-native-toolkit-capi-{{lib.windows}}.nupkg`를 `C:\packages`에 복사합니다.
2. Visual Studio 2022에서 **Tools** → **Options** → **NuGet Package Manager** → **Package Sources**를 엽니다.
3. **+**를 눌러 다음을 입력합니다.
   - Name: LocalPackages
   - Source: C:\packages
     입력 후 **Update**를 눌러 저장합니다.
4. 대상 솔루션을 엽니다.
5. **Solution Explorer**에서 프로젝트를 우클릭하고 **Manage NuGet Packages**를 선택합니다.
6. **Package source**를 **LocalPackages**로 변경합니다.
7. **NativeToolkit** 또는 **NativeToolkit.CApi**를 검색해 **Install**을 클릭합니다.
8. 라이선스 확인 창이 나오면 동의하여 설치를 완료합니다.

<!-- id: debug-log src: e9d5fc9d -->
### 디버그 로그

라이브러리는 경고와 에러를 디버거 출력에 기록합니다. Visual Studio의 **Output** 창이나 [DebugView](https://learn.microsoft.com/en-us/sysinternals/downloads/debugview)에서 볼 수 있습니다. 받은 호출까지 보려면 환경 변수 `NATIVE_TOOLKIT_LOG`를 `debug`로 설정하고 앱을 시작합니다. 다시 빌드할 필요는 없습니다.

```powershell
$env:NATIVE_TOOLKIT_LOG = "debug"
.\MyApp.exe
```

클립보드 내용, 알림 대화 상자의 본문, 알림의 문구와 인수와 답장은 기록하지 않습니다. 나오는 것은 많아야 길이나 개수뿐입니다. 대화 상자의 제목, 알림의 태그와 그룹, 클립보드 형식의 이름은 기록됩니다.
