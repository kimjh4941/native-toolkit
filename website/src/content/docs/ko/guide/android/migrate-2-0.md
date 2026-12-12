---
title: "Android 라이브러리를 2.0.0으로 마이그레이션"
sidebar:
  order: 2
translation:
  intro: "07719dac"
---

2.0.0은 1.x와 호환되지 않습니다. 1.x용으로 작성한 코드는 변경해야 합니다.

| 1.x | 2.0.0 |
|---|---|
| 패키지 `android.library.*` | 패키지 `com.jonghyunkim.nativetoolkit.*` |
| 기능별 유스케이스와 헬퍼 | 기능마다 하나의 매니저: `AndroidDialogManager`, `AndroidNotificationManager`, `AndroidShareManager`, `AndroidClipboardManager`(`getInstance(context)`) |
| 1.x로 예약한 알림 | 앱이 처음 2.0.0으로 실행될 때 **한 번 폐기됩니다**(저장 형식이 바뀌었기 때문). 다시 예약해 주세요 |
| 1.x가 표시해 아직 화면에 남아 있는 알림 | 업데이트 후에는 탭이나 액션에 반응하지 않습니다(리시버 이름이 바뀌었기 때문). 필요하면 다시 표시해 주세요 |
| 1.x 매뉴얼에 따라 공유용으로 선언한 `FileProvider` | **제거해 주세요.** 라이브러리가 자체 provider(authority `${applicationId}.native_toolkit.share.fileprovider`)를 선언합니다. 매니페스트에서 `androidx.core.content.FileProvider`를 다시 선언하면 매니페스트 병합에서 충돌합니다. 직접 만드는 provider는 `FileProvider`의 서브클래스여야 합니다 |
| 라이브러리는 앱 시작 시 아무것도 추가하지 않았습니다 | AndroidX App Startup(`InitializationProvider`)을 추가하고 스스로 초기화합니다(위의 "초기화" 참조) |
| 하나의 AAR 파일 | 이전과 같은 Kotlin API AAR(Kotlin, Java 앱은 이것만 있으면 됩니다)에 더해, C와 다른 언어용 C ABI AAR, 그리고 둘 다 담은 Maven 저장소(위의 "방법 A"와 "방법 B" 참조) |

작업별 변경 사항은 각 기능 페이지의 Android 절에 있습니다.
