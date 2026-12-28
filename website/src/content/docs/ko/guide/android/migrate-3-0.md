---
title: "Android 라이브러리를 3.0.0으로 마이그레이션"
sidebar:
  order: 3
translation:
  intro: "b38b72bd"
---

3.0.0에서는 앱을 위한 것이 아니었던 클래스를 숨기고, 1.x API의 나머지를 사용 중단했습니다. 매니저(`AndroidDialogManager`, `AndroidNotificationManager`, `AndroidShareManager`, `AndroidClipboardManager`)와 그 매개변수, 결과의 타입만 사용하는 앱은 이 점 때문에 변경할 필요가 없습니다. 다만 알림은 이제 권한이 없다는 것을 알려 줍니다([동작이 바뀐 항목](#changed-behavior) 참고). C ABI의 함수는 바뀌지 않습니다. `ntk_version()`은 메이저 버전 3을 반환합니다.

<!-- id: no-longer-public src: 6bf00cb5 -->
## 더 이상 공개되지 않는 항목

다음은 라이브러리의 내부 부품으로, Kotlin 코드에서 보이던 것입니다. 3.0.0에서는 `internal`입니다.

| 공개되어 있던 항목 | 대신 사용할 것 |
|---|---|
| 리포지토리와 포트: `ClipboardRepository`, `ShareRepository`, `NotificationCommandRepository`, 그 `...RepositoryImpl` 클래스, `application.port` 패키지의 다른 타입 | 매니저 |
| 리포지토리를 받는 유스케이스의 생성자(예: `ShowNotificationUseCase(repository)`, `NotificationUseCases(repository)`) | 매니저의 같은 이름의 메서드(예: `AndroidNotificationManager.show`). 직접 만든 리포지토리는 더 이상 전달할 수 없습니다 |
| `ShowDialogUseCase`, `CancelDialogUseCase` | `AndroidDialogManager.show` / `cancel` |
| `ShareForSelectionUseCase`, `CancelShareSelectionUseCase`, `ShareTextWithActionsUseCase` | `AndroidShareManager.shareForSelection` / `cancelShareSelection` / `shareTextWithActions` |
| `RequestNotificationPermissionUseCase`, `CancelNotificationPermissionRequestUseCase`, `CanScheduleExactAlarmsUseCase`, `OpenNotificationSettingsUseCase` | `AndroidNotificationManager.requestPermission` / `cancelPermissionRequest` / `canScheduleExactAlarms` / `openSettings` |
| `BuildNotificationUseCase`, `StartForegroundNotificationUseCase`, `UpdateForegroundNotificationUseCase`, `StopForegroundNotificationUseCase` | 진행률 알림에는 `AndroidNotificationManager.startProgress` / `updateProgress` / `completeProgress` / `stopProgress`. 직접 만든 포어그라운드 서비스의 알림은 AndroidX의 `NotificationCompat`으로 만들어 주세요 |
| `ProgressForegroundService`, `ProgressForegroundServiceIntents` | `AndroidNotificationManager`의 진행률 메서드. 매니페스트에서 서비스의 이름은 바뀌지 않습니다 |

`MainPoster`, `ForegroundActivityTracker`, `RequestIds`, `LogRedaction`은 라이브러리의 모듈이 공유하는 것입니다. 이것들을 사용하는 Kotlin 코드는 더 이상 컴파일되지 않습니다.

<!-- id: deprecated-in-3-0-0 src: 8097b6ba -->
## 사용 중단된 항목

다음은 계속 동작하며, 사용하는 곳에서 컴파일러가 경고를 표시합니다. 이후의 메이저 버전에서 제거됩니다.

| 사용 중단 | 대신 사용할 것 |
|---|---|
| `ClipboardUseCases(context)` | `AndroidClipboardManager.getInstance(context)`. 작업의 이름은 같습니다 |
| `ShareUseCases(context)` | `AndroidShareManager.getInstance(context)`. 작업의 이름은 같습니다 |
| `NotificationUseCases(context)` | `AndroidNotificationManager.getInstance(context)`. 작업의 이름은 같습니다 |
| `ClipboardChangeMonitor` | `AndroidClipboardManager.startObserving` / `stopObserving`과 `changes` |
| `AndroidDialogFragment`와 그 리스너 | `DialogRequest`를 전달하는 `AndroidDialogManager.getInstance(context).show(request)`. Activity나 `FragmentManager`는 전달하지 않습니다. 요청이 어떻게 끝났는지가 하나의 결과로 전달됩니다 |
| `ProgressForegroundNotifications` | `AndroidNotificationManager.startProgress` / `updateProgress` / `completeProgress` / `stopProgress` |
| `NotificationPermissionHelper`의 `hasPermission`, `areNotificationsEnabled`, `canScheduleExactAlarms`, `requestPermission` | `AndroidNotificationManager`의 같은 이름의 메서드. `requestPermission`의 결과는 `PermissionRequestResult`이며 Activity가 필요하지 않습니다 |
| `NotificationPermissionHelper`의 `openNotificationSettings`, `openAppDetailsSettings`, `openExactAlarmSettings` | `NotificationSettingsTarget.NOTIFICATIONS`, `APP_DETAILS`, `EXACT_ALARM`을 전달하는 `AndroidNotificationManager.openSettings` |

`NotificationPermissionHelper`의 `shouldShowPermissionRationale`과 `canRequestPermission`은 사용 중단되지 않았습니다.

<!-- id: changed-behavior src: d4da267d -->
## 동작이 바뀐 항목

알림 권한이 없거나 앱의 알림이 꺼져 있으면 `AndroidNotificationManager`가 이제 그 사실을 알려 줍니다. 이전에는 다음 호출이 성공하고 아무것도 표시되지 않았습니다.

| | 3.0.0 이전 | 3.0.0 |
|---|---|---|
| `show`, `update` | 성공합니다 | `NotificationDomainError.PermissionDenied`로 실패합니다 |
| 이미 지난 시각을 지정한 `schedule` | 성공합니다 | `NotificationDomainError.PermissionDenied`로 실패합니다. 같은 ID와 태그의 이전 예약은 남습니다 |
| 예약 알림이 실행될 때의 `manager.shown` | 알려집니다 | 알려지지 않습니다 |

`getOrThrow()`를 호출하는 곳에서 실패를 처리하거나, 먼저 `hasPermission()`과 `areNotificationsEnabled()`를 확인해 주세요. 미래 시각을 지정한 `schedule`은 권한이 없어도 지금까지처럼 성공하며, 권한은 알림이 실행될 때 확인합니다. C ABI는 `show`, `update`, 지난 시각에 대해 이전부터 `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED`를 반환했습니다. 표시 이벤트는 같은 방식으로 바뀝니다.

이미 지난 시각을 지정한 `schedule`은 이제 같은 ID와 태그의 이전 예약도 취소합니다. 이전에는 앞의 알림이 나중에 표시될 수 있었습니다.

라이브러리는 이제 기본적으로 디버그용 줄을 logcat에 출력하지 않습니다. 켜는 방법은 [디버그 로그](index.md#debug-log)를 참고해 주세요. 경고와 오류는 이전과 같이 출력됩니다.

AAR에는 레이아웃 `fragment_native_dialog`와 문자열 `hello_blank_fragment`가 더 이상 들어 있지 않습니다. 둘 다 라이브러리에서 사용하지 않던 것입니다.
