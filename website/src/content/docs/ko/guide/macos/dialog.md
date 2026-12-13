---
title: "다이얼로그 기능 (macOS)"
sidebar:
  label: "다이얼로그 기능"
  order: 11
translation:
  intro: "4d4151f2"
---

macOS 라이브러리는 다이얼로그를 두 가지 공개 API로 제공합니다. 둘 다 하나의 구현에서 나오며, 샘플 앱은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | XCFramework |
|---|---|---|---|
| Swift API | `MacDialogManager` | `MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`(`mac-native-toolkit-{{lib.macos}}.xcframework`와 함께 임베드) |

- 라이브러리에는 macOS 15.0 이상이 필요합니다. Swift API를 사용하는 앱은 Xcode 26.3 이상으로 빌드합니다.
- macOS에는 알림 다이얼로그(`NSAlert`)와 열기 패널, 저장 패널(`NSOpenPanel`, `NSSavePanel`)이 있습니다. 텍스트 입력, 로그인, 목록 선택 다이얼로그는 이 라이브러리의 macOS 버전에 없습니다.
- 1.x 라이브러리용으로 작성한 코드는 수정해야 합니다. [macOS 라이브러리를 2.0.0으로 마이그레이션](migrate-2-0.md)을 참조해 주세요. 다이얼로그의 `show...` 메서드는 이름, 매개변수, 기본값이 그대로이지만 다음이 바뀝니다.
  - 완료는 `@MainActor @Sendable`이며, 메인 스레드에서 항상 비동기로 정확히 한 번 호출됩니다. 아무것도 표시하기 전에 발견된 실패(빈 제목, 버튼 없음, 둘 이상의 기본 버튼, 잘못된 `IconConfiguration`. [ShowDialog](#showdialog-basic-dialog)의 표 참조)도 호출이 반환된 뒤에 완료로 전달됩니다.
  - 다이얼로그가 열려 있는 동안에도 메인 큐와 메인 액터에 쌓인 다른 작업은 계속 실행되며, 다른 작업의 완료도 여기에 포함됩니다. 2.0.0 전에는 다이얼로그가 닫힐 때까지 기다렸습니다.
  - 이 라이브러리의 다이얼로그, 패널, 공유 피커는 하나의 큐에서 기다리며 한 번에 하나씩 표시됩니다. 이 라이브러리의 다른 다이얼로그가 열려 있는 동안 요청한 다이얼로그는 그것이 닫힌 뒤에 열립니다.
  - 도움말 버튼은 더 이상 요청을 완료하지 않습니다. 알림 다이얼로그가 열린 채로 `DialogOptions.onHelp`를 호출합니다. `DialogResult.helpButtonPressed`는 사용 중단(deprecated)되었으며 항상 `false`입니다.
  - `NSApp.abortModal()`이나 `NSApp.stopModal()`로 닫힌 다이얼로그는 `DialogError.cancelledBySystem`으로, 라이브러리가 모르는 반환값은 `.executionFailed`로 완료됩니다. 2.0.0 전에는 둘 다 첫 번째 버튼을 누른 것처럼 보일 수 있었습니다. 네 번째 이후의 버튼은 이제 자신의 인덱스로 보고됩니다(네 번째는 `.button(index: 3)`). 2.0.0 전에는 첫 번째 버튼으로 보고되었습니다.
  - `showSaveFileDialog`는 다른 패널과 마찬가지로 빈 제목을 거부합니다.
  - `DialogError`에 고정된 번호(1301~1308)를 가진 새 케이스가 추가되었고, `MacDialogManager`는 더 이상 `NSAlertDelegate`를 준수하지 않습니다.
  - 2.0.0에서 추가된 것: 요청마다 `Result<DialogAnswer, DialogError>` 하나를 보고하는 `show(_:presenter:requestBox:completion:)`와 그 `async` 버전, `cancel(_:)`, 그리고 타입 `DialogRequest`, `DialogAnswer`, `DialogStyle`, `DialogSuppression`, `PresenterSelection`, `RequestBox`.

<!-- id: macdialogmanager src: 6d205275 -->
## MacDialogManager

- `MacDialogManager.shared`는 프로세스 전체에서 하나인 인스턴스입니다. 모든 메서드는 어느 스레드에서든 호출할 수 있습니다.
- 다이얼로그는 애플리케이션 모달입니다. 라이브러리가 `runModal()`을 실행하며, 윈도가 필요하지 않습니다. 라이브러리는 호출이 반환된 뒤에 메인 스레드에서(메인 큐가 아니라 메인 런 루프를 통해) 다이얼로그를 시작하며, 호출 안에서 시작하는 일은 없습니다.
- 이 라이브러리의 다이얼로그와 패널, 그리고 공유 피커는 하나의 큐에서 기다리며, 요청이 메인 큐에 도착한 순서대로 한 번에 하나씩 표시됩니다. 앱 자체의 다이얼로그가 열려 있는 동안에는 이 라이브러리의 다이얼로그가 그 위에 열립니다.
- **다이얼로그가 열려 있는 동안에도 메인 큐와 메인 액터는 계속 동작합니다.** 타이머, `DispatchQueue.main.async` 블록, 다른 작업의 완료는 평소처럼 실행됩니다. 완료에서 다른 다이얼로그를 시작할 수도 있으며, 그 다이얼로그는 열려 있는 다이얼로그가 닫힐 때까지 큐에서 기다립니다.
- 모든 완료는 메인 스레드에서 정확히 한 번 호출되며, 다이얼로그를 표시한 호출 안에서 호출되는 일은 없습니다. 완료의 타입은 `@MainActor @Sendable`이므로 SwiftUI 뷰에서 작성한 클로저는 뷰의 상태를 직접 사용할 수 있습니다.
- 다이얼로그는 `cancel(_:)`(`show(_:presenter:requestBox:completion:)`로 한 요청), `NSApp.abortModal()`, `NSApp.stopModal()`로 닫아 주세요. 다이얼로그의 윈도를 `close()`로 닫아도 `runModal()`은 끝나지 않습니다. 다이얼로그는 모달인 채로 남고 완료도 오지 않습니다.
- `DispatchQueue.main.async` 블록 안에서 앱 자체의 모달 세션을 시작하는 앱(예: 그 안에서 `NSAlert`를 실행하는 앱)은 그 세션이 열려 있는 동안 메인 큐를 붙잡고 있으므로, 이 라이브러리의 완료는 세션이 닫힐 때까지 기다립니다.
- 클로저에서 큰 객체를 강하게 캡처하지 마세요. 라이브러리는 요청이 끝날 때까지 클로저를 보관합니다.

다이얼로그를 표시하는 방법은 두 가지이며, 샘플 화면은 둘 다 다음 순서로 보여 줍니다.

- 종류별 `show...` 메서드(`showDialog`, `showFileDialog`, `showMultiFileDialog`, `showFolderDialog`, `showMultiFolderDialog`, `showSaveFileDialog`, 그리고 직접 만든 `OpenDialogOptions`를 받는 `showOpenDialog`). 1.x의 API입니다. 항상 애플리케이션 모달이며 취소할 수 없습니다.
- `show(_:presenter:requestBox:completion:)`는 `DialogRequest`를 받아 `Result<DialogAnswer, DialogError>` 하나를 보고합니다. 취소할 수 있으며, 다이얼로그를 표시하기 전에 무엇을 확인할지 지정할 수 있습니다.

`show...` 메서드는 다음과 같이 보고합니다.

| 메서드 | 성공 | 선택하지 않고 닫은 경우 |
|---|---|---|
| `showDialog` | `DialogResult`: `buttonIndex`(0부터, `buttons`의 순서), `buttonTitle`, `suppressionButtonState`, `isSuccess == true` | -(알림 다이얼로그는 버튼으로만 닫힙니다) |
| `showFileDialog`, `showMultiFileDialog`, `showFolderDialog`, `showMultiFolderDialog`, `showOpenDialog` | `OpenDialogResult`: `filePaths`, `fileCount`, `directoryURL`(패널이 닫힐 때 표시하던 디렉터리), `isCancelled == false`, `isSuccess == true` | `filePaths == []`, `fileCount == 0`, `directoryURL == ""`, `isCancelled == true`인 `.success` |
| `showSaveFileDialog` | `SaveDialogResult`: `filePath`, `fileCount == 1`, `directoryURL`(`filePath`가 있는 폴더), `isCancelled == false`, `isSuccess == true` | `filePath == ""`, `fileCount == 0`, `directoryURL == ""`, `isCancelled == true`인 `.success` |

실패는 `.failure(DialogError)`입니다. 케이스는 [Presenter - 표시하기 전에 확인하는 것](#presenter-what-is-checked-before-showing)을 참조해 주세요.

패널의 경로는 프로세스가 살아 있는 동안 앱이 읽고 쓸 수 있으며, 샌드박스 앱에서도 마찬가지입니다(열기 패널에는 entitlement `com.apple.security.files.user-selected.read-only`, 저장 패널에는 `com.apple.security.files.user-selected.read-write`가 필요합니다). 라이브러리는 다음 실행까지 접근 권한을 유지하지 않습니다.

<!-- id: showdialog-basic-dialog src: 3ecfbdaf -->
### ShowDialog - 기본 다이얼로그

- 버튼 세 개, 도움말 버튼, suppression 체크박스, 심볼 아이콘이 있는 알림 다이얼로그를 표시합니다.
- `buttons`에는 버튼이 하나 이상 있어야 하며, 기본 버튼은 많아야 하나입니다. 결과의 `buttonIndex`는 `buttons`의 순서로 0부터 셉니다.
- `showsHelp: true`이면 도움말 버튼이 표시됩니다. 누르면 알림 다이얼로그의 모달 세션 안에서 메인 스레드에서 `onHelp`가 호출됩니다. 알림 다이얼로그는 열린 채로 `onHelp`가 반환되기를 기다리므로 빨리 반환해 주세요. 도움말 버튼으로는 완료가 호출되지 않습니다.
- `accessoryView`는 메시지 텍스트 아래에 넣는 뷰입니다. Swift API에만 있습니다.

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "DialogSampleView")

let buttons = [
    // title: 버튼의 텍스트. isDefault: 기본 버튼(Return). 많아야 하나.
    // keyEquivalent: 한 글자 단축키. nil이면 기본 버튼에 Return을 사용합니다.
    DialogButton(title: "OK", isDefault: true),
    DialogButton(title: "Cancel", keyEquivalent: "\u{1b}"),
    DialogButton(title: "Delete", keyEquivalent: "d")
]

var options = DialogOptions(
    // 알림 다이얼로그의 스타일: .informational, .warning, .critical.
    alertStyle: .informational,
    // 버튼을 순서대로. 하나 이상.
    buttons: buttons,
    // 도움말 버튼을 표시합니다. 기본값은 false입니다.
    showsHelp: true,
    // suppression 체크박스를 표시합니다. 기본값은 false입니다.
    showsSuppressionButton: true,
    // 체크박스의 제목. nil이면 시스템의 제목을 사용합니다.
    suppressionButtonTitle: "Don't show this again",
    // 앱 아이콘을 대체하는 아이콘(아래 표 참조). nil이면 앱 아이콘을 유지합니다.
    icon: IconConfiguration(
        type: .systemSymbol,
        value: "info.square.fill",
        renderingMode: .palette,
        colors: ["white", "systemblue", "systemblue"],
        size: 64,
        weight: .regular,
        scale: .medium
    ),
    // 메시지 텍스트 아래의 뷰. 기본값은 nil입니다.
    accessoryView: nil
)
// 도움말 버튼을 누를 때마다 메인 스레드에서 호출됩니다. 알림 다이얼로그는 열린 채로 남습니다.
options.onHelp = {
    logger.debug("[ShowDialog] help pressed")
}

MacDialogManager.shared.showDialog(
    // 제목. 비어 있으면 안 됩니다.
    title: "Hello from macOS",
    // 제목 아래의 텍스트. nil이면 표시하지 않습니다.
    message: "This is a native macOS dialog!",
    options: options
) { result in
    // 메인 스레드에서 한 번 호출됩니다.
    switch result {
    case .success(let dialogResult):
        // dialogResult.buttonIndex: "OK"는 0, "Cancel"은 1, "Delete"는 2.
        // dialogResult.buttonTitle: 누른 버튼의 제목.
        // dialogResult.suppressionButtonState: 체크박스가 체크되었는지 여부.
        logger.debug("[ShowDialog] button: \(dialogResult.buttonIndex, privacy: .public)")
    case .failure(let error):
        // 예를 들어 빈 제목이면 .invalidConfiguration, 또는 .cancelledBySystem입니다.
        logger.error("[ShowDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowDialog.webp" alt="Example_MacDialogManager_ShowDialog" width="400" />
</p>

`IconConfiguration`은 알림 다이얼로그의 앱 아이콘을 대체합니다. 사용하기 전에 `validateIconConfiguration()`으로 확인할 수 있습니다. 라이브러리도 확인하며, 잘못된 경우 `.invalidConfiguration`으로 완료합니다(아래 표 참조).

| `type` | `value` | 그 밖의 필드 |
|---|---|---|
| `.systemSymbol` | SF Symbols 이름(예: `"info.square.fill"`). 필수 | `renderingMode`는 필수입니다(`.monochrome`, `.hierarchical`, `.palette`, `.multicolor`). `.palette`는 `colors`를 1~3개 받고, `.hierarchical`은 첫 번째 색을 사용합니다. 색은 `#RRGGBB` 또는 `"systemblue"` 같은 시스템 색 이름입니다. `size`(포인트), `weight`, `scale`은 선택 사항이며, 알림 다이얼로그는 `size`와 `scale`을 무시할 수 있습니다 |
| `.filePath` | 이미지 파일의 경로. 필수 | - |
| `.namedImage` | 앱 번들에 있는 이미지의 이름(`NSImage(named:)`). 필수 | - |
| `.appIcon` | 사용하지 않음 | - |
| `.systemImage` | 시스템 이미지의 이름(예: `"NSCaution"`). 필수 | - |

1.x의 Unity 브리지가 사용하던 `IconConfiguration.from(json:)`은 사용 중단되었습니다. 값은 `IconConfiguration(type:value:renderingMode:colors:size:weight:scale:)`로 만들어 주세요.

<!-- id: showfiledialog-file-picker-dialog src: 090cb74d -->
### ShowFileDialog - 파일 선택 다이얼로그

- 파일 하나를 선택하는 열기 패널을 표시합니다.
- `allowedContentTypes`는 점이 없는 파일 확장자를 받으며, `nil`이면 걸러내지 않습니다. `directoryURL`은 패널이 처음 여는 폴더이며, `nil`이면 시스템이 고릅니다.

```swift
MacDialogManager.shared.showFileDialog(
    // 패널의 제목. 비어 있으면 안 됩니다.
    title: "Select a file",
    // 패널에 표시할 텍스트. nil이면 표시하지 않습니다.
    message: "Please select a file to open.",
    // 허용할 파일 확장자. nil이면 걸러내지 않습니다.
    allowedContentTypes: ["txt", "png"],
    // 처음 여는 폴더. nil이면 시스템이 고릅니다.
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        if openResult.isCancelled {
            // 선택하지 않고 닫음: filePaths는 [], fileCount는 0입니다.
        } else {
            // openResult.filePaths: 경로 하나. 경로가 아니라 개수를 로그에 남깁니다.
            logger.debug("[ShowFileDialog] files: \(openResult.fileCount, privacy: .public)")
        }
    case .failure(let error):
        logger.error("[ShowFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowFileDialog.webp" alt="Example_MacDialogManager_ShowFileDialog" width="1000" />
</p>

<!-- id: showmultifiledialog-multi-file-picker-dialog src: 34e3d13b -->
### ShowMultiFileDialog - 다중 파일 선택 다이얼로그

- 파일을 하나 이상 선택하는 열기 패널을 표시합니다.

```swift
MacDialogManager.shared.showMultiFileDialog(
    title: "Select files",
    message: "Please select files to open.",
    allowedContentTypes: ["txt", "png"],
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: 선택한 파일. 선택하지 않고 닫으면 [].
        // openResult.directoryURL: 패널이 닫힐 때 표시하던 디렉터리.
        logger.debug("[ShowMultiFileDialog] files: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowMultiFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowMultiFileDialog.webp" alt="Example_MacDialogManager_ShowMultiFileDialog" width="1000" />
</p>

<!-- id: showfolderdialog-folder-picker-dialog src: 6907185d -->
### ShowFolderDialog - 폴더 선택 다이얼로그

- 폴더 하나를 선택하는 열기 패널을 표시합니다. 제목의 기본값은 `"Select Folder"`입니다.

```swift
MacDialogManager.shared.showFolderDialog(
    title: "Select a folder",
    message: "Please select a folder to open.",
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: 폴더 하나. 선택하지 않고 닫으면 [].
        logger.debug("[ShowFolderDialog] folders: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowFolderDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowFolderDialog.webp" alt="Example_MacDialogManager_ShowFolderDialog" width="1000" />
</p>

<!-- id: showmultifolderdialog-multi-folder-picker-dialog src: f04f2fd3 -->
### ShowMultiFolderDialog - 다중 폴더 선택 다이얼로그

- 폴더를 하나 이상 선택하는 열기 패널을 표시합니다. 제목의 기본값은 `"Select Folders"`입니다.

```swift
MacDialogManager.shared.showMultiFolderDialog(
    title: "Select folders",
    message: "Please select folders to open.",
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: 선택한 폴더. 선택하지 않고 닫으면 [].
        logger.debug("[ShowMultiFolderDialog] folders: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowMultiFolderDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowMultiFolderDialog.webp" alt="Example_MacDialogManager_ShowMultiFolderDialog" width="1000" />
</p>

`showOpenDialog(title:message:options:completion:)`는 위의 네 메서드가 설정하지 않는 항목을 위해 `OpenDialogOptions`를 받습니다. `canChooseFiles`, `canChooseDirectories`, `allowsMultipleSelection`, `showsHiddenFiles`, `canCreateDirectories`, `treatsFilePackagesAsDirectories`, `allowsOtherFileTypes`, `prompt`(확인 버튼. 기본값은 `"Choose"`) 등입니다.

<!-- id: showsavefiledialog-save-file-dialog src: cded7821 -->
### ShowSaveFileDialog - 파일 저장 다이얼로그

- 저장 패널을 표시합니다. 제목의 기본값은 `"Save File"`이며, 빈 제목은 `.invalidConfiguration`으로 실패합니다(2.0.0부터).
- `nameFieldStringValue`는 제안하는 파일 이름입니다. 라이브러리는 선택된 경로를 반환할 뿐 파일을 쓰지 않습니다.

```swift
MacDialogManager.shared.showSaveFileDialog(
    title: "Save File",
    message: "Choose a destination",
    // 제안하는 파일 이름. nil이면 필드를 비워 둡니다.
    nameFieldStringValue: "default",
    // 허용할 파일 확장자. nil이면 걸러내지 않습니다.
    allowedContentTypes: ["txt"],
    directoryURL: nil
) { result in
    switch result {
    case .success(let saveResult):
        if saveResult.isCancelled {
            // 선택하지 않고 닫음: filePath는 ""입니다.
        } else {
            // saveResult.filePath: 쓸 위치. saveResult.directoryURL: 그 폴더.
            logger.debug("[ShowSaveFileDialog] chosen")
        }
    case .failure(let error):
        logger.error("[ShowSaveFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowSaveFileDialog.webp" alt="Example_MacDialogManager_ShowSaveFileDialog" width="600" />
</p>

<!-- id: showqueueddialogs-one-request-one-result src: dbdc06a8 -->
### ShowQueuedDialogs - 하나의 요청에 하나의 결과

- `show(_:presenter:requestBox:completion:)`는 `DialogRequest` 하나를 표시하고, 메인 스레드에서 `Result<DialogAnswer, DialogError>`로 `completion`을 정확히 한 번 호출합니다.
- 완료가 없는 `show(_:presenter:requestBox:)`는 `async throws(DialogError)`이며 `DialogAnswer`를 반환합니다. `Task`를 취소해도 다이얼로그는 취소되지 않습니다. `RequestBox`를 전달하고 `cancel(_:)`을 호출해 주세요([ShowDialogThenCancel - 다이얼로그 취소](#showdialogthencancel-canceling-a-dialog) 참조).
- 샘플은 한 번의 동작으로 알림 다이얼로그 두 개를 요청합니다. 두 번째는 라이브러리의 큐에서 기다렸다가 첫 번째가 닫힌 뒤에 열립니다.

| 요청 (`DialogRequest`) | 응답 (`DialogAnswer`) |
|---|---|
| `.alert(title:message:style:buttons:suppression:icon:onHelp:)` | `.button(index:title:suppressionChecked:)`: `buttons`에서 버튼의 위치(0부터), 그 제목, suppression 체크박스가 체크되었는지 여부 |
| `.openPanel(title:message:options:)` | `.openPanel(paths:directory:)`: 패널을 선택하지 않고 닫으면 `paths`는 `[]`, `directory`는 `""`입니다(실패가 아니라 응답입니다) |
| `.savePanel(title:message:nameFieldStringValue:allowedContentTypes:directoryURL:)` | `.savePanel(path:)`: 패널을 선택하지 않고 닫으면 `path`는 `nil`입니다 |

- `style`은 `DialogStyle`(`.informational`, `.warning`, `.critical`)입니다. `suppression: DialogSuppression(title:)`은 suppression 체크박스를 표시하며(`title: nil`이면 시스템의 제목을 사용합니다), `onHelp`는 도움말 버튼을 표시합니다. `accessoryView`는 `showDialog`로만 사용할 수 있습니다.
- 요청의 값은 단순한 데이터이므로 요청은 어느 스레드에서든 만들 수 있습니다.
- `DialogAnswer`와 `DialogError`는 이후 버전에서 케이스가 늘어날 수 있습니다. 라이브러리는 library evolution을 켜고 빌드되어 있으므로, 라이브러리의 열거형에 대한 `switch`는 모든 케이스를 나열하더라도 `@unknown default` 분기가 필요합니다.

```swift
import MacLibrary

let request = DialogRequest.alert(
    title: "Queued dialog 1",
    message: "Shown with the 2.0.0 API.",
    style: .informational,
    buttons: [DialogButton(title: "OK", isDefault: true)],
    suppression: nil,
    icon: nil,
    onHelp: nil
)

// 한 번의 동작으로 두 요청: 두 번째는 첫 번째가 닫힌 뒤에 열립니다.
for number in [1, 2] {
    let alert = DialogRequest.alert(title: "Queued dialog \(number)", message: "Shown with the 2.0.0 API.",
                                    style: .informational, buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil)
    MacDialogManager.shared.show(alert) { result in
        switch result {
        case .success(.button(let index, let title, let suppressionChecked)):
            // index: 0("OK").
            _ = (index, title, suppressionChecked)
        case .success(let answer):
            // 다른 종류의 요청이면 .openPanel 또는 .savePanel입니다.
            print(answer)
        case .failure(let error):
            // error.errorCode: 1301~1308.
            print(error.errorCode)
        }
    }
}

// 비동기 형태.
Task {
    do {
        let answer = try await MacDialogManager.shared.show(request)
        switch answer {
        case .button(let index, _, _):
            print(index)
        case .openPanel(let paths, _):
            print(paths.count)
        case .savePanel(let path):
            print(path == nil)
        @unknown default:
            break
        }
    } catch {
        // error는 DialogError입니다.
        print(error.errorCode)
    }
}
```

다음 경우에는 요청이 응답 없이 끝납니다.

| `DialogError` | `errorCode` | 발생하는 경우 |
|---|---|---|
| `.invalidConfiguration(String)` | 1301 | 빈 제목, 둘 이상의 기본 버튼, 또는 잘못된 `IconConfiguration`([ShowDialog](#showdialog-basic-dialog)의 표 참조). 값은 문제를 영어로 설명합니다 |
| `.noButtons` | 1302 | 버튼이 없는 알림 다이얼로그 |
| `.noPresenter` | 1303 | `presenter`가 `.keyOrMainWindow` 또는 `.window(_:)`인데 윈도를 찾지 못한 경우 |
| `.notForeground` | 1304 | `presenter`가 `.foreground`인데 앱이 포그라운드에 있지 않은 경우 |
| `.cancelled` | 1305 | `cancel(_:)`이 요청을 끝낸 경우 |
| `.cancelledBySystem` | 1306 | 앱이나 시스템이 버튼이나 선택 없이 다이얼로그의 모달 세션을 끝낸 경우(`NSApp.abortModal()`, `NSApp.stopModal()`) |
| `.invalidRequest` | 1307 | 전달한 `RequestBox`가 이미 다른 요청에서 사용되고 있는 경우. 첫 번째 요청에는 영향이 없습니다 |
| `.executionFailed(FailureDetail?)` | 1308 | 다이얼로그가 라이브러리가 모르는 값을 반환했거나 시스템이 실패한 경우. 시스템 오류가 있으면 detail에 그 도메인과 코드가 담깁니다 |

- `DialogError`의 `localizedDescription`은 로그용의 고정된 영어 문장입니다. 그대로 사용자에게 보여 주지 말고, 케이스나 `errorCode`로 분기해 주세요.

<!-- id: showdialogthencancel-canceling-a-dialog src: 46c72325 -->
### ShowDialogThenCancel - 다이얼로그 취소

- `cancel(_:)`은 요청의 `RequestBox`를 받습니다. 요청이 아직 시작되지 않았더라도 완료가 즉시 `.failure(.cancelled)`로 호출되며, 그 뒤에는 요청의 `onHelp`가 호출되지 않습니다. 이미 완료된 요청은 바뀌지 않습니다.
- `cancel(_:)`은 어느 스레드에서든 호출할 수 있으며 메인 스레드를 기다리지 않습니다. 완료는 메인 큐가 아니라 메인 런 루프를 통해 메인 스레드에서 전달되므로, 앱이 메인 큐의 블록 안에서 자체 모달 세션을 실행하는 동안에도 도착합니다. 메인 큐가 전달하는 완료와의 순서는 정해져 있지 않습니다.
- 다이얼로그는 스스로 닫힙니다. 아직 큐에서 기다리는 요청은 표시되지 않으며, 열려 있는 다이얼로그는 즉시 닫힙니다. 그 위에 앱의 모달 세션이 열려 있으면 라이브러리의 다이얼로그는 그 세션이 닫히는 즉시 닫히므로, 완료가 온 뒤에도 한동안 화면에 남아 있을 수 있습니다.
- 박스를 보관하려면 `RequestBox()`로 만들어 `requestBox`로 전달합니다. 박스는 하나의 요청에 속합니다. 두 번째 요청에 전달하면 그 요청은 `.invalidRequest`로 끝납니다. 요청이 시작되기 전에 취소된 박스를 전달하면, 그 요청은 아무것도 표시하지 않고 즉시 `.cancelled`로 끝납니다.
- 샘플은 도움말 버튼을 누르면 백그라운드 큐에서 요청을 취소합니다.

```swift
import MacLibrary

let box = RequestBox()
let request = DialogRequest.alert(
    title: "This dialog closes itself",
    message: "Press help to cancel it.",
    style: .informational,
    buttons: [DialogButton(title: "OK", isDefault: true)],
    suppression: nil,
    icon: nil,
    onHelp: {
        // 도움말 버튼이 백그라운드 큐에서 요청을 취소합니다.
        DispatchQueue.global().async {
            MacDialogManager.shared.cancel(box)
        }
    }
)
MacDialogManager.shared.show(request, requestBox: box) { result in
    // 버튼을 누르기 전에 cancel(_:)이 오면 .failure(.cancelled)(1305)입니다.
    print(result)
}
```

<!-- id: showdialogwithtick-the-main-queue-while-a-dialog-is-open src: 7cfabe07 -->
### ShowDialogWithTick - 다이얼로그가 열려 있는 동안의 메인 큐

- 이 라이브러리의 다이얼로그가 열려 있는 동안에도 메인 큐에 쌓인 블록과 메인 액터의 작업은 계속 실행됩니다. 샘플은 `DispatchQueue.main.asyncAfter`로 0.1초마다 자신의 알림 다이얼로그가 모달 윈도인지 확인하고, 알림 다이얼로그가 아직 열려 있으면 `tick: during the dialog`를 보고합니다.
- 다이얼로그가 닫힐 때까지 메인 큐의 모든 작업이 기다리던 1.x의 동작에 의존한 코드는, 그런 작업이 다이얼로그가 열려 있는 동안 실행되는 것(그리고 그때 실행될 것으로 예상하지 않은 코드에 다시 들어가는 것)을 고려해야 합니다.

```swift
import AppKit
import MacLibrary

let title = "The main queue runs while this is open"
MacDialogManager.shared.show(.alert(title: title, message: "Shown with the 2.0.0 API.", style: .informational,
                                    buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil)) { result in
    print(result)
}

// 알림 다이얼로그가 열려 있는 동안 실행됩니다: NSApp.modalWindow는 알림 다이얼로그의 윈도입니다.
DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
    print(NSApp.modalWindow != nil)
}
```

<!-- id: showdialogunderhostalert-under-the-apps-own-alert src: 142b5082 -->
### ShowDialogUnderHostAlert - 앱 자체 알림 다이얼로그 아래에서

- 샘플은 라이브러리의 알림 다이얼로그가 표시될 때까지 기다렸다가 그 위에 자체 `NSAlert`를 열고, 0.5초 뒤에 백그라운드 큐에서 라이브러리의 요청을 취소합니다. 자체 알림 다이얼로그는 열고 나서 5초 뒤에, 모달 런 루프 모드에 추가한 타이머로 닫습니다.
- 라이브러리의 완료(`.cancelled`)는 앱의 알림 다이얼로그가 아직 열려 있는 동안, 취소한 시점에 옵니다. 라이브러리의 알림 다이얼로그는 앱의 알림 다이얼로그가 닫힐 때까지 그 아래에 남아 있다가 그 뒤에 닫힙니다.
- 이 라이브러리의 다이얼로그가 앱의 모달 세션을 닫는 일은 없습니다. 자신의 모달 세션만 끝냅니다.

```swift
import AppKit
import MacLibrary

let box = RequestBox()
MacDialogManager.shared.show(.alert(title: "This dialog is cancelled under the app's alert", message: "Shown with the 2.0.0 API.",
                                    style: .informational, buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil),
                             requestBox: box) { result in
    // 앱 자체의 알림 다이얼로그가 아직 모달 윈도인 동안 .failure(.cancelled)가 옵니다.
    print(result)
}
runHostAlertWhenShown(cancelling: box)

// 라이브러리의 알림 다이얼로그는 호출이 반환된 뒤에 표시되므로, 모달 윈도가 될 때까지 기다립니다.
@MainActor
func runHostAlertWhenShown(cancelling box: RequestBox) {
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) {
        guard NSApp.modalWindow != nil else {
            runHostAlertWhenShown(cancelling: box)
            return
        }
        runHostAlert(cancelling: box)
    }
}

// 라이브러리의 알림 다이얼로그 위에 표시하는 앱 자체의 알림 다이얼로그. 라이브러리의 요청은 0.5초
// 뒤에 취소되고, 앱의 알림 다이얼로그는 모달 런 루프 모드의 타이머로 5초 뒤에 닫힙니다.
@MainActor
func runHostAlert(cancelling box: RequestBox) {
    let host = NSAlert()
    host.messageText = "The app's own alert"
    host.addButton(withTitle: "Close")
    DispatchQueue.global().asyncAfter(deadline: .now() + 0.5) {
        MacDialogManager.shared.cancel(box)
    }
    let closer = Timer(timeInterval: 5, repeats: false) { _ in
        MainActor.assumeIsolated { NSApp.stopModal() }
    }
    RunLoop.main.add(closer, forMode: .modalPanel)
    _ = host.runModal()
    closer.invalidate()
    // 라이브러리의 알림 다이얼로그는 이것이 닫힌 뒤에 닫힙니다.
}
```

<!-- id: presenter-what-is-checked-before-showing src: 03c6bbde -->
### Presenter - 표시하기 전에 확인하는 것

- `presenter`는 `PresenterSelection`입니다. 이 라이브러리의 다이얼로그는 `presenter`가 무엇이든 애플리케이션 모달입니다. `presenter`는 표시하기 전에 무엇을 확인할지만 정합니다. `show...` 메서드는 항상 `.applicationModal`을 사용합니다.

| `presenter` | 표시하기 전에 확인하는 것 | 실패 |
|---|---|---|
| `.applicationModal`(기본값) | 없습니다. 윈도가 없는 앱(메뉴 막대 앱, 또는 모든 윈도를 닫은 앱)에서도 다이얼로그가 표시됩니다 | - |
| `.keyOrMainWindow` | 앱에 키 윈도가, 없으면 메인 윈도가 있고, 그것이 패널이나 모달 세션의 윈도가 아님 | `.noPresenter` |
| `.foreground` | 그 윈도가 있고, 앱이 활성 상태이며, 윈도가 보이고 최소화되지 않았고 활성 Space에 있음. C ABI는 항상 이것을 사용합니다 | `.notForeground` |
| `.window(_:)` | 클로저가 윈도를 반환함. 클로저는 메인 스레드에서 한 번 호출됩니다 | `.noPresenter` |

- 열려 있는 다이얼로그는 앱이 백그라운드로 가도 열린 채로 남습니다. 사용자는 돌아온 뒤에 응답할 수 있습니다.

```swift
import MacLibrary

// 앱이 포그라운드에 있는 동안에만 표시합니다.
MacDialogManager.shared.show(.savePanel(title: "Save File", message: "Choose a destination",
                                        nameFieldStringValue: "default", allowedContentTypes: ["txt"],
                                        directoryURL: nil),
                             presenter: .foreground) { result in
    if case .failure(.notForeground) = result {
        // 앱이 포그라운드에 있지 않았으므로 아무것도 표시되지 않았습니다.
    }
}
```

<!-- id: not-verified src: b02a312b -->
## 확인하지 않은 것

다음은 2.0.0에서 확인하지 않았습니다. 앱에서 시험해 보지 않고 의존하지 마세요.

- 여러 화면에서의 다이얼로그와 패널, 앱의 창이 다른 Space에 있을 때의 다이얼로그와 패널. 테스트에 사용한 가상 머신에는 화면도 Space도 하나뿐입니다.
- 알림 다이얼로그의 아이콘과 다시 표시하지 않기 체크박스의 모양. 사람이 보는 확인이 필요하며, 아직 하지 않았습니다.
- `allowedContentTypes`에 포함되지 않은 파일이 열기 패널에서 회색으로 표시되는지 여부. 사람이 보는 확인이 필요하며, 아직 하지 않았습니다.

<!-- id: c-abi src: 1ef55763 -->
## C ABI

- 같은 다이얼로그를 C에서, 그리고 C 함수를 호출할 수 있는 언어(C#, Dart, Rust 등)에서 사용하기 위한 API입니다. Swift 앱은 대신 `MacDialogManager`를 호출해 주세요.
- `mac-native-toolkit-capi-{{lib.macos}}.xcframework`와 `mac-native-toolkit-{{lib.macos}}.xcframework`를 둘 다 **Embed & Sign**으로, 같은 버전으로 임베드합니다. C ABI가 Swift API를 호출하기 때문입니다. `<MacLibraryCApi/NativeToolkitC/Dialog.h>`를 include하거나, `dist/{{release}}/mac/include`를 헤더 검색 경로에 추가하고 `<NativeToolkitC/Dialog.h>`를 include합니다. 요구 사항과 추가 절차는 매뉴얼 상단의 [지원 플랫폼: macOS](index.md#supported-platform-macos-arm64-x86-64)에, 모든 기능에 공통인 규칙은 같은 매뉴얼 상단의 [C ABI](index.md#c-abi)에 있습니다.
- 헤더는 순수한 C99이며 `<stddef.h>`와 `<stdint.h>` 외에는 include하지 않습니다. 문자열은 NUL로 끝나는 UTF-8이며 엄격하게 검사됩니다. 잘못된 UTF-8은 거부됩니다. 메시지가 `NULL`이면 표시되지 않습니다. 제목이 `NULL`이면 빈 제목으로 전달되며, 빈 제목은 `NTK_DIALOG_ERROR_INVALID_PARAMETER`로 완료됩니다.
- 요청 구조체는 0으로 채우고 `struct_size`에 자신의 `sizeof`를 넣습니다. 0이 기본값이며, `reserved` 필드는 0으로 두어야 합니다. 제목만 넣고 나머지 필드를 0으로 채운 열기 패널 요청은 파일 하나를 선택합니다. 모두 0으로 채운 요청은 제목이 비어 있으므로 `NTK_DIALOG_ERROR_INVALID_PARAMETER`로 완료됩니다. 플래그는 `uint8_t`이며, 0은 거짓, 그 밖의 값은 참입니다.
- C ABI는 비동기만 제공합니다. 모든 함수는 어느 스레드에서든 호출할 수 있으며, 메인 스레드를 기다리지 않습니다. 반환값은 요청이 접수되었는지만 나타냅니다. 호출 시점에 거부된 경우 콜백은 호출되지 않으며, `release`(`NULL`이 아닌 경우)는 호출이 반환되기 전에 호출한 스레드에서 호출됩니다.
- 접수된 요청은 메인 스레드에서 정확히 한 번 완료되며, 그 뒤에 `release`가 정확히 한 번 호출됩니다. 둘 다 요청을 시작한 호출 안에서 실행되지는 않습니다. 메인 스레드가 아닌 곳에서 호출하면 그 호출이 반환되기 전에 완료가 도착할 수 있으므로, 완료와 요청은 `user_data`로 대응시켜 주세요. `*out_request_id`는 함수가 반환되기 전에 쓰입니다.
- C ABI는 앱이 포그라운드에 있을 때만 다이얼로그를 표시합니다(Swift API의 `.foreground`). 앱이 활성 상태이고, 키 윈도가(없으면 메인 윈도가) 보이며 최소화되지 않았고 활성 Space에 있어야 합니다. 그렇지 않으면 요청은 `NTK_DIALOG_ERROR_NOT_FOREGROUND`로 완료됩니다. 윈도가 없는 앱(메뉴 막대 앱)은 C ABI로 다이얼로그를 표시할 수 없습니다. Swift API의 기본값 `.applicationModal`로는 표시할 수 있습니다.
- 다이얼로그는 Swift API와 마찬가지로 애플리케이션 모달이며 라이브러리의 큐에서 기다립니다. 열려 있는 동안에도 다른 요청의 완료, 이벤트, `release`는 계속 메인 스레드에 도착하며, 콜백에서 다른 다이얼로그를 시작할 수 있습니다. 그 다이얼로그는 이 다이얼로그가 닫힌 뒤에 열립니다.
- 알림 다이얼로그의 도움말 버튼은 같은 요청의 완료보다 먼저, 메인 스레드에서 `help`(`NULL`이 아닌 경우)를 0번 이상 호출합니다. 알림 다이얼로그는 열린 채로 남습니다. 완료 뒤에 호출되는 일은 없습니다.
- 콜백에 전달되는 `ntk_dialog_result`는 받는 쪽이 소유하며, 콜백 안에서든 나중에든, 어느 스레드에서든 `ntk_dialog_result_free`로 해제합니다. 오류가 `NTK_DIALOG_ERROR_NONE`이 아니면 `NULL`입니다. 읽기 함수는 결과 내부를 가리키는 포인터를 반환하며, 그 포인터는 결과가 해제될 때까지 유효합니다. `out_size`는 `NULL`이어도 됩니다. `ntk_dialog_result_free(NULL)`은 아무것도 하지 않습니다. macOS에서 `system_code`와 `ntk_last_system_code()`는 항상 0입니다.
- 요청 ID는 `uint64_t`이며 재사용되지 않습니다. `ntk_dialog_cancel`은 어느 스레드에서든 ID를 받으며, 기다리지 않고 `NTK_DIALOG_ERROR_NONE`을 반환합니다. 알 수 없는 ID나 이미 완료된 요청은 무시합니다. 취소된 요청은 즉시 `NTK_DIALOG_ERROR_CANCELED`로 완료되며, 메인 큐가 아니라 메인 런 루프를 통해 메인 스레드에서 전달되므로 앱의 모달 세션이 열려 있는 동안에도 도착합니다. 다이얼로그 자체는 Swift API와 마찬가지로 닫힙니다. 그 위에 앱의 모달 세션이 열려 있으면 그 세션이 닫힐 때까지 화면에 남습니다.
- 앱의 `NSApp.abortModal()`이나 `NSApp.stopModal()`로 닫힌 다이얼로그는 `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM`으로 완료됩니다. 다이얼로그의 윈도를 닫아도 다이얼로그는 끝나지 않습니다.
- 콜백은 메인 스레드를 오래 막거나 예외(C++, Objective-C, Rust의 panic, C#의 예외)를 밖으로 내보내서는 안 됩니다.
- 패널의 경로는 샌드박스 여부와 관계없이 프로세스가 살아 있는 동안 읽고 쓸 수 있습니다(entitlement는 [MacDialogManager](#macdialogmanager) 참조).

<!-- id: alerts src: aa77db09 -->
### 알림 다이얼로그

알림 다이얼로그에서 `ntk_dialog_result_answer_kind`는 `NTK_DIALOG_ANSWER_BUTTON`입니다. `ntk_dialog_result_button_index`는 `buttons`에서 누른 버튼의 위치이며 0부터 셉니다. 응답의 종류는 이후 버전에서 늘어날 수 있으므로 `default` 분기를 작성해 주세요.

```c
static void NTK_CALL on_alert_help(void* user_data, uint64_t request_id)
{
    /* 메인 스레드에서, 도움말 버튼을 누를 때마다. 알림 다이얼로그는 열린 채로 남습니다. */
    (void)user_data; (void)request_id;
}

static void NTK_CALL on_alert_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    /* 메인 스레드에서, 접수된 요청마다 한 번. macOS에서 system_code는 항상 0입니다. */
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        /* result는 NULL입니다. ntk_dialog_cancel 뒤에는 CANCELED, 앱이 모달 세션을 끝냈으면
           CANCELED_BY_SYSTEM, 앱이 포그라운드에 있지 않았으면 NOT_FOREGROUND,
           빈 제목이나 둘 이상의 기본 버튼이면 INVALID_PARAMETER입니다. */
        return;
    }
    switch (ntk_dialog_result_answer_kind(result)) {
    case NTK_DIALOG_ANSWER_BUTTON: {
        int32_t index = ntk_dialog_result_button_index(result);              /* "OK"이면 0 */
        size_t size = 0;
        const char* title = ntk_dialog_result_button_title(result, &size);   /* "OK" */
        int32_t suppressed = ntk_dialog_result_suppression_checked(result);  /* 체크되었으면 1 */
        (void)index; (void)title; (void)suppressed;
        break;
    }
    default:
        break;
    }
    /* 결과는 받는 쪽의 것입니다. 여기서, 또는 나중에 어느 스레드에서든 해제합니다. */
    ntk_dialog_result_free(result);
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 정확히 한 번 호출됩니다. 완료 뒤에 메인 스레드에서, 또는 호출이 거부되었으면 호출이
       반환되기 전에 호출한 스레드에서 호출됩니다. */
    (void)user_data;
}

ntk_dialog_alert_button buttons[3];
memset(buttons, 0, sizeof(buttons));
buttons[0].struct_size = (uint32_t)sizeof(buttons[0]);
buttons[0].title = "OK";
buttons[0].is_default = 1;                        /* 기본 버튼(Return) */
buttons[1].struct_size = (uint32_t)sizeof(buttons[1]);
buttons[1].title = "Cancel";
buttons[1].key_equivalent = "\x1b";               /* Escape */
buttons[2].struct_size = (uint32_t)sizeof(buttons[2]);
buttons[2].title = "Delete";
buttons[2].key_equivalent = "d";

const char* const colors[] = { "white", "systemblue", "systemblue" };
ntk_dialog_icon icon;
memset(&icon, 0, sizeof(icon));
icon.struct_size = (uint32_t)sizeof(icon);
icon.kind = NTK_DIALOG_ICON_SYSTEM_SYMBOL;
icon.value = "info.square.fill";
icon.rendering_mode = NTK_DIALOG_ICON_RENDERING_PALETTE;  /* 심볼에는 렌더링 모드가 필요합니다 */
icon.colors = colors;
icon.color_count = 3;                             /* PALETTE이면 1~3 */
icon.point_size = 64.0;                           /* 0: 기본값 */
icon.weight = NTK_DIALOG_ICON_WEIGHT_REGULAR;     /* 0: 기본값 */
icon.scale = NTK_DIALOG_ICON_SCALE_MEDIUM;        /* 0: 기본값 */

ntk_dialog_alert_request alert;
memset(&alert, 0, sizeof(alert));
alert.struct_size = (uint32_t)sizeof(alert);
alert.title = "Hello from macOS";                 /* 비어 있으면 안 됨 */
alert.message = "This is a native macOS dialog!"; /* NULL: 메시지 없음 */
alert.style = NTK_DIALOG_STYLE_INFORMATIONAL;
alert.buttons = buttons;
alert.button_count = 3;                           /* 1 이상 */
alert.icon = &icon;                               /* NULL: 앱 아이콘 */
alert.show_suppression = 1;
alert.suppression_title = "Don't show this again"; /* NULL: 시스템의 제목 */

uint64_t request_id = 0;
ntk_dialog_error error = ntk_dialog_show_alert_async(&alert, &on_alert_help, &on_alert_result, NULL,
                                                     &release_user_data, &request_id);
if (error != NTK_DIALOG_ERROR_NONE) {
    /* 거부됨: 콜백은 호출되지 않으며, release_user_data는 이미 실행되었습니다. */
    return;
}

/* 나중에, 어느 스레드에서든: 요청이 NTK_DIALOG_ERROR_CANCELED로 완료되고 알림 다이얼로그가
   닫힙니다. 완료되었거나 알 수 없는 ID는 아무것도 하지 않습니다. */
ntk_dialog_cancel(request_id);
```

<!-- id: open-and-save-panels src: 1e749498 -->
### 열기 패널과 저장 패널

선택하지 않고 닫은 패널은 오류가 아닙니다. 요청은 `NTK_DIALOG_ERROR_NONE`으로 완료되며, 열기 패널이면 `ntk_dialog_result_path_count`가 0, 저장 패널이면 `ntk_dialog_result_save_path`가 `NULL`입니다. `ntk_dialog_result_directory`는 열기 패널이면 패널이 닫힐 때 표시하던 디렉터리, 저장 패널이면 선택한 경로가 있는 폴더입니다. 선택하지 않고 닫은 패널이면 `""`이며, `NULL`은 알림 다이얼로그일 때뿐입니다. `allowed_types`에는 점이 없는 파일 확장자를 넣습니다. `NULL`과 0이면 걸러내지 않습니다. `directory`가 `NULL`이면 시스템이 처음 여는 폴더를 고르며, `""`는 거부됩니다.

```c
static void NTK_CALL on_panel_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    switch (ntk_dialog_result_answer_kind(result)) {
    case NTK_DIALOG_ANSWER_OPEN_PANEL: {
        size_t count = ntk_dialog_result_path_count(result);   /* 0: 선택하지 않고 닫음 */
        for (size_t i = 0; i < count; ++i) {
            size_t size = 0;
            const char* path = ntk_dialog_result_path_at(result, i, &size);   /* UTF-8 */
            (void)path;
        }
        const char* directory = ntk_dialog_result_directory(result, NULL);
        (void)directory;
        break;
    }
    case NTK_DIALOG_ANSWER_SAVE_PANEL: {
        const char* path = ntk_dialog_result_save_path(result, NULL);   /* NULL: 선택하지 않고 닫음 */
        (void)path;
        break;
    }
    default:
        break;
    }
    ntk_dialog_result_free(result);
}

/* --- 열기 패널: 파일 ------------------------------------------------ */
const char* const types[] = { "txt", "png" };

ntk_dialog_open_panel_request open;
memset(&open, 0, sizeof(open));
open.struct_size = (uint32_t)sizeof(open);
open.title = "Select files";
open.message = "Please select files to open.";
open.choose = NTK_DIALOG_CHOOSE_FILES;            /* 0: 파일 */
open.allows_multiple = 1;                         /* 0: 파일 하나 */
open.allowed_types = types;
open.allowed_type_count = 2;
open.directory = NULL;                            /* NULL: 시스템이 고름 */

ntk_dialog_error error = ntk_dialog_show_open_panel_async(&open, &on_panel_result, NULL, NULL, NULL);

/* --- 열기 패널: 폴더 하나 -------------------------------------------- */
ntk_dialog_open_panel_request folder;
memset(&folder, 0, sizeof(folder));
folder.struct_size = (uint32_t)sizeof(folder);
folder.title = "Select a folder";
folder.message = "Please select a folder to open.";
folder.choose = NTK_DIALOG_CHOOSE_DIRECTORIES;

error = ntk_dialog_show_open_panel_async(&folder, &on_panel_result, NULL, NULL, NULL);

/* --- 저장 패널 ------------------------------------------------------- */
const char* const save_types[] = { "txt" };

ntk_dialog_save_panel_request save;
memset(&save, 0, sizeof(save));
save.struct_size = (uint32_t)sizeof(save);
save.title = "Save File";
save.message = "Choose a destination";
save.name_field = "default";                      /* NULL: 빈 이름 */
save.allowed_types = save_types;
save.allowed_type_count = 1;

/* out_request_id는 NULL이어도 됩니다. 그러면 요청을 취소할 수 없습니다. */
error = ntk_dialog_show_save_panel_async(&save, &on_panel_result, NULL, NULL, NULL);
```

| 오류 | 반환 또는 완료 | 의미 |
|---|---|---|
| `NTK_DIALOG_ERROR_NONE` | 둘 다 | 접수되었거나 응답이 있었습니다(선택하지 않고 닫은 패널 포함) |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | 반환 | `NULL` 요청이나 콜백, 잘못된 UTF-8, 2.0.0의 크기보다 작은 `struct_size`, 0이 아닌 reserved 필드, 버튼이 없거나 제목이 없는 버튼, 범위를 벗어난 스타일, 아이콘 종류(0 포함), 렌더링 모드, 굵기, 크기 배율 또는 `choose`, 음수이거나 유한하지 않은 `point_size`, 개수가 0이 아닌 `NULL` 배열, `show_suppression`이 0인데 지정한 `suppression_title`, 또는 `""`인 `directory` |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | 완료 | 빈 제목(`NULL` 제목 포함), 둘 이상의 기본 버튼, 또는 렌더링 모드가 없는 심볼이나 색이 1~3개가 아닌 팔레트 같은 잘못된 아이콘(`DialogError.invalidConfiguration`) |
| `NTK_DIALOG_ERROR_NOT_SUPPORTED` | 반환 | 이 라이브러리가 모르는 0이 아닌 필드가 있는 더 새로운 `struct_size` |
| `NTK_DIALOG_ERROR_CANCELED` | 완료 | `ntk_dialog_cancel`(`DialogError.cancelled`) |
| `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` | 완료 | 앱이 다이얼로그의 모달 세션을 끝냈습니다(`DialogError.cancelledBySystem`) |
| `NTK_DIALOG_ERROR_NOT_FOREGROUND` | 완료 | 다이얼로그를 표시하려던 시점에 앱이 포그라운드에 있지 않았습니다(`DialogError.notForeground`) |
| `NTK_DIALOG_ERROR_SHOW_FAILED` | 완료 | 다이얼로그가 라이브러리가 모르는 값을 반환했거나 시스템이 실패했습니다(`DialogError.executionFailed`) |

`NTK_DIALOG_ERROR_NOT_INITIALIZED`, `NTK_DIALOG_ERROR_UNKNOWN`, `NTK_DIALOG_ERROR_OUT_OF_MEMORY`, `NTK_DIALOG_ERROR_HOST_START_FAILED`는 선언되어 있지만 macOS에서는 반환되지 않습니다.

| Swift API | C ABI |
|---|---|
| `show(.alert(...), presenter: .foreground)`, `showDialog` | `ntk_dialog_show_alert_async` |
| `show(.openPanel(...), presenter: .foreground)`, `showFileDialog`, `showMultiFileDialog`, `showFolderDialog`, `showMultiFolderDialog` | `ntk_dialog_show_open_panel_async`(`choose`, `allows_multiple`) |
| `show(.savePanel(...), presenter: .foreground)`, `showSaveFileDialog` | `ntk_dialog_show_save_panel_async` |
| `cancel(_:)` | `ntk_dialog_cancel` |
| `onHelp` | `ntk_dialog_show_alert_async`의 `help` 콜백 |
| `DialogAnswer` | `ntk_dialog_result_answer_kind` |
| `DialogAnswer.button(index:title:suppressionChecked:)` | `ntk_dialog_result_button_index`, `ntk_dialog_result_button_title`, `ntk_dialog_result_suppression_checked` |
| `DialogAnswer.openPanel(paths:directory:)` | `ntk_dialog_result_path_count`, `ntk_dialog_result_path_at`, `ntk_dialog_result_directory` |
| `DialogAnswer.savePanel(path:)` | `ntk_dialog_result_save_path` |
| - | `ntk_dialog_result_free` |

Swift API에는 C ABI보다 많은 기능이 있습니다. `accessoryView`, C의 열기 패널 요청에 없는 `OpenDialogOptions`(C의 요청에는 선택할 대상, `allows_multiple`, `allowed_types`, `directory`가 있으며, `showsHiddenFiles`, `canCreateDirectories`, `canSelectHiddenExtension`, `treatsFilePackagesAsDirectories`, `allowsOtherFileTypes`, `resolvesAliases`, `isExtensionHidden`, `prompt`는 Swift에만 있습니다), 포그라운드에 윈도가 없는 앱에서의 다이얼로그(`.applicationModal`), 확인할 윈도의 선택(`.keyOrMainWindow`, `.window(_:)`)입니다.
