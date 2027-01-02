---
title: "알림 기능 (Windows)"
sidebar:
  label: "알림 기능"
  order: 12
translation:
  intro: "ec39db9e"
---

**패키지 앱**(MSIX)과 **비패키지 앱**(일반 Win32)을 모두 지원하는 토스트 알림입니다. Windows 11 이상이 필요합니다. Windows 라이브러리는 하나의 구현을 두 가지 공개 API로 제공하며, 샘플 앱은 C++ API를 사용합니다.

| API | 이름 | 헤더 | NuGet 패키지 |
|---|---|---|---|
| C++ API | `NativeToolkit::Notification` | `<NativeToolkit/Notification.h>` | `NativeToolkit` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `NativeToolkit.CApi` |

<!-- id: nativetoolkitnotification src: 07cdc1a9 -->
## NativeToolkit::Notification

- `Notification::Manager`는 프로세스의 알림 서비스입니다. Windows는 프로세스마다 활성화 핸들러를 하나만 등록하므로 `Manager`도 한 번에 하나만 존재합니다. 두 번째 `Create`는 `ErrorCode::NotSupported`로 실패합니다.
- 모든 작업은 동기이며 호출한 스레드를 블로킹합니다.
- 반환값은 `Notification::Result<T>`입니다. `has_value()`로 성공과 실패를 구분하고, 실패 시 `error()`는 `Notification::ErrorCode`와 OS의 원래 값인 `systemCode`를 가집니다. 라이브러리에 OS의 값이 없으면 `systemCode`는 0입니다.
- `Manager::Create`는 호출한 스레드를 MTA(다중 스레드 아파트먼트)로 만듭니다. MTA가 된 스레드에서는 STA가 필요한 `Clipboard::Session`을 만들 수 없으므로, 같은 스레드에서 둘 다 사용한다면 먼저 그 스레드를 STA로 초기화해 주세요.
- 비패키지 앱에서는 `SetBadge`, `RemoveById`, `GetAll`이 `ErrorCode::NotSupported`가 됩니다. 플랫폼이 패키지 앱에만 제공하는 기능이기 때문입니다.

<!-- id: setup src: 0ecddf15 -->
## 설정

<!-- id: packageappxmanifest-packaged-apps src: e65fcf20 -->
### Package.appxmanifest(패키지 앱)

토스트 활성화를 사용하려면 `<Application>` 요소 안에 다음 확장을 추가합니다.

```xml
<Extensions>
  <com:Extension Category="windows.comServer">
    <com:ComServer>
      <com:ExeServer Executable="YourApp.exe"
                     DisplayName="Native Toolkit Notification Activator"
                     Arguments="----AppNotificationActivated:">
        <com:Class Id="5F6A1B27-7C0B-4E1B-9070-6F1966502BAF"
                   DisplayName="Toast Activator"/>
      </com:ExeServer>
    </com:ComServer>
  </com:Extension>
  <desktop:Extension Category="windows.toastNotificationActivation">
    <desktop:ToastNotificationActivation
        ToastActivatorCLSID="5F6A1B27-7C0B-4E1B-9070-6F1966502BAF"/>
  </desktop:Extension>
</Extensions>
```

CLSID는 사용하시는 매니페스트에 등록한 값으로 바꿔 주세요. 샘플 앱은 `5F6A1B27-7C0B-4E1B-9070-6F1966502BAF`를 사용합니다.

<!-- id: create-the-manager-packaged-app src: e7bc4d8d -->
### Manager 생성 패키지 앱

```cpp
#include <NativeToolkit/Notification.h>

#include <optional>

namespace Notification = NativeToolkit::Notification;

// 이 프로세스의 유일한 Manager입니다. 이동 전용이므로
// 생성한 화면보다 오래 사는 위치에 둡니다.
std::optional<Notification::Manager> g_manager;

void OnNotificationInvoked(Notification::ActivationArgs const& args)
{
    // OS가 고른 스레드에서 호출됩니다. UI를 다루기 전에 UI 스레드로 옮겨 주세요.
    // 아래 "활성화 핸들러"를 참고해 주세요.
}

Notification::ManagerOptions options;
// 사용자가 알림을 조작했을 때 호출됩니다. 비워 두면 활성화가 버려집니다.
options.onInvoked = &OnNotificationInvoked;
// 패키지(MSIX) 앱은 표시 이름과 아이콘이 필요하지 않습니다.
options.isPackaged = true;

auto created = Notification::Manager::Create(options);
if (created.has_value())
{
    g_manager.emplace(std::move(created).value());
}
else
{
    // NotSupported: 이 프로세스에 이미 Manager가 있습니다.
    const Notification::ErrorCode code = created.error().code;
}
```

<!-- id: create-the-manager-unpackaged-app src: e3b94dd3 -->
### Manager 생성 비패키지 앱

패키지 식별자가 없는 앱은 먼저 Windows App SDK 런타임을 로드하고, 알림을 사용하는 동안 그 토큰을 유지합니다.

```cpp
#include <NativeToolkit/Notification.h>

namespace Notification = NativeToolkit::Notification;

// 1단계: Windows App SDK 런타임을 로드합니다. 0x00020000은 2.x입니다.
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00020000 });
if (!runtime.has_value())
{
    // HResultFailure: systemCode에 부트스트래퍼의 HRESULT가 들어갑니다.
    return;
}
// 파괴하면 런타임이 내려가므로 값을 계속 유지합니다.
Notification::Runtime held = std::move(runtime).value();

// 2단계: 표시 이름과 아이콘(둘 다 필수)을 지정해 Manager를 만듭니다.
Notification::ManagerOptions options;
options.onInvoked = &OnNotificationInvoked;
options.isPackaged = false;
options.displayName = L"MyApp";
options.iconUri = L"C:\\path\\to\\app-icon.png";

auto created = Notification::Manager::Create(options);
```

여기서 `displayName`은 표시 이름에 그치지 않고 앱의 AppUserModelID(AUMID)가 됩니다. `Create`는 이 이름으로 시작 메뉴 바로 가기를 만들고, 활성화 CLSID를 이 이름에서 도출하며, `HKCU\Software\Classes\AppUserModelId\<displayName>`을 기록합니다. 여기에는 실행 중인 프로세스로 활성화를 전달하는 `CustomActivator`도 포함됩니다. 기록은 덮어쓰기이므로 앱마다 다른 이름을 사용해 주세요. 같은 `displayName`을 사용하는 두 앱은 서로의 활성화를 가로챕니다. C ABI의 `display_name`도 마찬가지입니다.

<!-- id: close src: 4dca1dcf -->
### 종료

```cpp
// 등록을 해제하고 활성화를 멈춥니다. 두 번 호출해도 아무 일도 일어나지 않습니다.
g_manager->Close();
g_manager.reset();
```

<!-- id: init-setting src: 3b80d30e -->
## 초기화 / 설정

<!-- id: get-notification-setting src: 0f2acabb -->
### 알림 설정 가져오기

```cpp
const auto setting = g_manager->GetSetting();
if (setting.has_value())
{
    switch (setting.value())
    {
    case Notification::NotificationSetting::Enabled:                break; // 0
    case Notification::NotificationSetting::DisabledForApplication: break; // 1
    case Notification::NotificationSetting::DisabledForUser:        break; // 2
    case Notification::NotificationSetting::DisabledByGroupPolicy:  break; // 3
    case Notification::NotificationSetting::DisabledByManifest:     break; // 4
    }
}
```

<!-- id: open-notification-settings src: d40b70b9 -->
### 알림 설정 열기

Windows 알림 설정 화면을 엽니다. `GetSetting`이 `Enabled` 외의 값을 반환했을 때 사용자가 알림을 다시 켜도록 안내할 때 사용합니다.

```cpp
const auto result = g_manager->OpenSettings();
```

<!-- id: show-notification src: 10fc558a -->
## 알림 표시

토스트에 담을 수 있는 내용은 모두 `NotificationContent`에 있습니다. 샘플은 제목, 본문, 태그를 넣고 거기에서 하나씩 추가합니다. 샘플에 나오지 않는 필드는 `scenario`(토스트가 얼마나 눈에 띄는지: 미리 알림, 알람, 수신 전화), `duration`, `timestamp`, `attribution`, `appLogo`, `inlineImage`, `expiresOnReboot`(패키지 앱 전용)입니다.

```cpp
Notification::NotificationContent MakeContent(std::wstring title, std::wstring body, std::wstring tag)
{
    Notification::NotificationContent content;
    content.title = std::move(title);
    content.body = std::move(body);
    content.tag = std::move(tag);
    return content;
}
```

<!-- id: basic src: d0f030b3 -->
### 기본

```cpp
const auto content = MakeContent(L"Hello", L"Basic toast", L"sample");
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowBasic.webp" alt="Example_WindowsNotificationManager_ShowBasic" width="800" />
</p>

<!-- id: with-buttons src: 4a4854f0 -->
### 버튼 포함

버튼은 자신의 인수를 가지며, 눌리면 활성화 핸들러로 전달됩니다. 버튼은 최대 5개입니다.

```cpp
Notification::Button MakeButton(std::wstring label, std::wstring action)
{
    Notification::Button button;
    button.label = std::move(label);
    // 키는 자유롭게 정할 수 있습니다. ActivationArgs::values로 돌아옵니다.
    button.args = Notification::ArgumentPairs{ { L"action", std::move(action) } };
    return button;
}

auto content = MakeContent(L"Actionable", L"Toast with buttons", L"sample");
content.buttons = { MakeButton(L"Open", L"open"), MakeButton(L"Dismiss", L"dismiss") };
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowWithButtons.webp" alt="Example_WindowsNotificationManager_ShowWithButtons" width="800" />
</p>

<!-- id: with-image src: e37a1c2e -->
### 이미지 포함

```cpp
auto content = MakeContent(L"With Image", L"Toast with hero image", L"sample");
// 패키지 앱에서는 ms-appx:///를 사용할 수 있습니다. file:///이나 http(s):// 도 됩니다.
content.heroImage = L"ms-appx:///Assets/StoreLogo.png";
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowWithImage.webp" alt="Example_WindowsNotificationManager_ShowWithImage" width="800" />
</p>

<!-- id: with-input src: b18a5cff -->
### 입력 포함

사용자가 입력하거나 선택한 값은 필드 id를 키로 하여 활성화 핸들러로 전달됩니다.

```cpp
auto content = MakeContent(L"Reply", L"Type a reply and pick an option", L"sample");

Notification::TextInput reply;
reply.id = L"reply";
reply.placeholder = L"Type a message";
content.textInputs = { reply };

Notification::ComboInput status;
status.id = L"opt";
status.title = L"Status";
// items와 대조하지 않습니다. 없는 id를 지정하면 선택되지 않은 상태가 됩니다.
status.defaultSelection = L"busy";
status.items = { { L"free", L"Free" }, { L"busy", L"Busy" } };
content.comboInputs = { status };

content.buttons = { MakeButton(L"Send", L"send") };
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowWithInput.webp" alt="Example_WindowsNotificationManager_ShowWithInput" width="800" />
</p>

<!-- id: with-progress src: a7e986bd -->
### 진행률 포함

진행률 표시줄을 보여 줍니다. 이후 같은 태그로 `UpdateProgress`를 호출하면 갱신할 수 있습니다.

```cpp
auto content = MakeContent(L"Downloading", L"In progress", L"progress-sample");

Notification::ProgressSpec progress;
progress.title = L"Toolkit.zip";
// 0.0 ~ 1.0입니다. 여기서는 범위를 검사하지 않습니다.
progress.value = 0.3;
progress.valueStr = L"30%";
progress.status = L"Downloading";
content.progress = progress;

const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowWithProgress.webp" alt="Example_WindowsNotificationManager_ShowWithProgress" width="800" />
</p>

<!-- id: with-expiration src: 499f5bc0 -->
### 만료 포함

지정한 시간이 지나면 알림이 알림 센터에서 사라집니다. 전달 시점 기준의 상대 시간이며, `Schedule`에서는 무시됩니다.

```cpp
auto content = MakeContent(L"Expires", L"This toast expires in 10 seconds", L"sample");
content.expiration = std::chrono::seconds(10);
const auto result = g_manager->Show(content);
```

<!-- id: with-audio src: ad33b7f5 -->
### 사운드 포함

```cpp
auto content = MakeContent(L"Reminder", L"Toast with reminder sound", L"sample");

Notification::AudioSpec audio;
// Event: 이름이 있는 시스템 사운드. Mute: 무음. Uri: audio.uri의 사운드.
audio.kind = Notification::AudioKind::Event;
audio.eventName = L"reminder";
content.audio = audio;

const auto result = g_manager->Show(content);
```

<!-- id: schedule-notification src: 34743be8 -->
## 알림 예약

`Schedule`은 절대 시각을 `std::chrono::system_clock::time_point`로 받습니다. 예약에서는 `expiration`과 `progress`가 무시됩니다.

```cpp
#include <chrono>

const auto when = std::chrono::system_clock::now() + std::chrono::seconds(60);
const auto content = MakeContent(L"Scheduled", L"Fires in ~1 minute", L"scheduled");
const auto result = g_manager->Schedule(content, when);
```

- 시각은 미래여야 합니다. 이미 지난 시각은 Windows가 거부하며, `Schedule`은 `ErrorCode::HResultFailure`로 실패합니다.
- 그 시각에 앱이 실행 중일 필요는 없지만 PC는 켜져 있어야 합니다. 예약한 시각에 꺼져 있고 그 뒤 5분 넘게 꺼진 상태이면 Windows가 알림을 버립니다([Microsoft: 예약된 알림](https://learn.microsoft.com/windows/apps/design/shell/tiles-and-notifications/scheduled-toast)).

<!-- id: cancel-scheduled src: c1e64f32 -->
### 예약 취소

```cpp
// 예약한 알림의 태그와 그룹을 지정합니다.
const auto result = g_manager->CancelScheduled(L"scheduled", L"");
```

빈 태그나 그룹은 모든 것과 일치합니다. 위 호출은 그룹과 관계없이 태그가 `scheduled`인 예약을 모두 취소하며, 둘 다 비우면 앱이 예약한 알림을 모두 취소합니다.

<!-- id: update-progress src: d97d67c7 -->
## 진행률 갱신

진행률 표시줄이 있는 알림을 갱신합니다. `ErrorCode::ProgressNotFound`는 해당 알림이 알림 센터에 없거나 시퀀스 번호가 오래되었다는 뜻입니다.

```cpp
Notification::ProgressUpdate update;
// Show에 전달한 태그, 그룹과 일치해야 합니다.
update.tag = L"progress-sample";
update.group = L"";
update.value = 0.6;
update.valueString = L"60%";
update.status = L"Downloading";
// 호출하는 쪽에서 증가시킵니다. 뒤로 간 갱신은 OS가 버립니다.
update.sequenceNumber = seq++;

const auto result = g_manager->UpdateProgress(update);
if (!result.has_value() && result.error().code == Notification::ErrorCode::ProgressNotFound)
{
    // 갱신할 대상이 없습니다. 먼저 진행률이 있는 알림을 표시해 주세요.
}
```

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_UpdateProgress.webp" alt="Example_WindowsNotificationManager_UpdateProgress" width="800" />
</p>

<!-- id: badge src: 93777f9f -->
## 배지

작업 표시줄 아이콘에 배지를 표시합니다. 패키지 앱 전용이며, 비패키지 앱에서는 `ErrorCode::NotSupported`가 됩니다.

```cpp
g_manager->SetBadge(5);   // 숫자 배지
g_manager->SetBadge(-1);  // 글리프: alert
g_manager->SetBadge(0);   // 배지 지우기
```

**글리프 값:** `-1`=alert, `-2`=activity, `-3`=newMessage, `-4`=available, `-5`=busy, `-6`=away. -6보다 작은 값은 `ErrorCode::InvalidParameter`입니다.

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_Badge.webp" alt="Example_WindowsNotificationManager_Badge" width="800" />
</p>

<!-- id: remove-query src: d5d13d6a -->
## 삭제 / 조회

<!-- id: get-all-notifications src: d89bc4f5 -->
### 전체 알림 가져오기

알림 센터에 있는 알림을 나열합니다. 패키지 앱 전용입니다.

```cpp
const auto result = g_manager->GetAll();
if (result.has_value())
{
    for (const Notification::NotificationRef& notification : result.value())
    {
        const uint32_t id = notification.id;
        const std::wstring& tag = notification.tag;
        const std::wstring& group = notification.group;
    }
}
```

<!-- id: remove-by-id src: 752cb8ac -->
### ID로 삭제

`GetAll`이 알려 준 id로 한 건만 삭제합니다. 패키지 앱 전용입니다.

```cpp
const auto result = g_manager->RemoveById(notificationId);
```

<!-- id: remove-by-tag src: ccda82e3 -->
### 태그로 삭제

```cpp
const auto result = g_manager->RemoveByTag(L"sample", L"");
```

<!-- id: remove-all src: 60111e43 -->
### 전체 삭제

```cpp
const auto result = g_manager->RemoveAll();
```

<!-- id: activation-handler src: 4ffdcb20 -->
## 활성화 핸들러

핸들러는 OS가 활성화를 전달한 스레드에서 실행되며, 호출하는 쪽의 스레드로 옮겨지지 않습니다. `ActivationArgs::values`에는 눌린 버튼의 인수와 모든 텍스트 필드, 선택 필드의 내용이 id를 키로 하여 함께 담깁니다. `rawArguments`는 가공하지 않은 인수 문자열입니다.

비패키지 앱이 토스트 클릭으로 시작된 경우(콜드 스타트)에도, 그 활성화는 다른 활성화와 같은 경로로 한 번만 전달됩니다. `Manager::Create`가 반환되기 전에 전달될 수 있으며, 호출한 스레드가 STA일 때는 `Create` 안에서 그 스레드로 전달되는 것을 확인했습니다. 따라서 핸들러는 자신이 속한 Manager가 이미 존재한다고 가정해서는 안 됩니다. 프로세스의 명령줄에는 COM이 시작했다는 표시(`-ToastActivated -Embedding`)만 있고, 토스트의 내용은 들어 있지 않습니다.

샘플 앱은 생성 시 핸들러를 한 번만 등록하고, 그때 화면에 있는 페이지로 전달합니다.

```cpp
namespace
{
    std::function<void(winrt::hstring)> g_notificationHandler;

    void OnNotificationInvoked(Notification::ActivationArgs const& args)
    {
        if (g_notificationHandler)
        {
            g_notificationHandler(winrt::hstring{ args.rawArguments });
        }
    }
}

// OnNavigatedTo에서 등록하고 UI 스레드로 옮깁니다.
auto weakText = winrt::make_weak(ResultTextBlock());
auto dq = DispatcherQueue();
g_notificationHandler = [weakText, dq](winrt::hstring args)
{
    dq.TryEnqueue([weakText, args]()
    {
        if (auto text = weakText.get())
            text.Text(L"\U0001F514 Notification invoked:\n" + args);
    });
};

// OnNavigatedFrom에서 해제합니다.
g_notificationHandler = nullptr;
```

<!-- id: error-codes src: 67a200be -->
## 오류 코드

`Notification::ErrorCode`(`NativeToolkit::NotificationError`)입니다. 같은 숫자가 C ABI의 `NTK_NOTIFICATION_ERROR_*`입니다.

| 코드 | 이름 | 설명 |
|---|---|---|
| 0 | `None` | 성공 |
| 1 | `NotInitialized` | `Create` 전 또는 `Close` 후에 사용했습니다 |
| 2 | `Disabled` | 이 앱 또는 사용자에 대해 알림이 꺼져 있습니다 |
| 3 | `InvalidPayload` | 예약된 값으로 반환되지 않습니다. 1.x C ABI에서 JSON을 해석하지 못했을 때의 값입니다 |
| 4 | `ProgressNotFound` | 갱신할 알림이 없거나 시퀀스 번호가 오래되었습니다 |
| 5 | `HResultFailure` | 등록, 바로 가기, 또는 런타임 로드에 실패했습니다 |
| 6 | `BadgeFailed` | 배지 갱신에 실패했습니다 |
| 7 | `InvalidParameter` | 인수가 잘못되었습니다(-6보다 작은 배지 값 등) |
| 8 | `NotSupported` | 이 앱 종류에서는 사용할 수 없거나(비패키지 앱의 `SetBadge` / `RemoveById` / `GetAll`), 두 번째 Manager입니다 |

<!-- id: c-abi src: 84f4d96c -->
## C ABI

- C에서, 그리고 C DLL을 호출할 수 있는 언어에서 같은 알림을 사용하기 위한 API입니다.
- 내용은 구조체가 아니라 핸들로 구성합니다. 세터를 하나씩 호출하고 `ntk_notification_content_free`로 해제합니다.
- 등록은 `user_data`와 `release`를 동반합니다. `release`는 등록마다 정확히 한 번 호출되며(등록 함수가 실패했을 때도 호출됩니다), 바인딩이 할당한 것을 여기서 해제합니다.
- 핸들은 `ntk_notification_manager_free`, `ntk_notification_runtime_free`, `ntk_notification_list_free`로 해제합니다.
- 모든 함수는 어느 스레드에서든 호출할 수 있습니다. 활성화는 OS가 고른 스레드로 전달되며, 거기서 받는 것은 그 호출 동안만 유효합니다.

<!-- id: the-runtime-the-manager-and-activations src: b4e13960 -->
### 런타임, 매니저, 활성화

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

static void NTK_CALL on_invoked(void* user_data, const ntk_notification_activation* activation)
{
    /* OS가 고른 스레드에서 호출됩니다. 여기서 읽은 것은 호출 밖에서 쓸 수 없습니다. */
    size_t size = 0;
    const char* raw = ntk_notification_activation_raw_arguments(activation, &size);
    (void)raw; (void)user_data;

    /* 눌린 버튼의 인수와 사용자의 입력이 id를 키로 하여 함께 담겨 있습니다. */
    size_t count = ntk_notification_activation_value_count(activation);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* key = ntk_notification_activation_key_at(activation, i, NULL);
        const char* value = ntk_notification_activation_value_at(activation, i, NULL);
        (void)key; (void)value;
    }
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 등록 함수가 실패했을 때를 포함해 정확히 한 번 호출됩니다. */
    (void)user_data;
}

/* 패키지 식별자가 없는 앱은 먼저 Windows App SDK 런타임을 로드하고, 알림을
   사용하는 동안 핸들을 유지합니다. 0x00020000은 2.x입니다.
   패키지 앱에서는 필요하지 않습니다. */
ntk_notification_runtime* runtime = NULL;
ntk_notification_error error = ntk_notification_runtime_initialize(0x00020000u, &runtime);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

ntk_notification_manager_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_invoked = &on_invoked;
options.user_data = NULL;
options.release = &release_user_data;
options.is_unpackaged = 1;                 /* 패키지(MSIX) 앱이면 0 */
options.display_name = "MyApp";            /* 비패키지일 때는 필수 */
options.icon_uri = "C:\\path\\to\\app-icon.png";

ntk_notification_manager* manager = NULL;
error = ntk_notification_manager_create(&options, &manager);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_runtime_free(runtime);
    return;
}

/* 나중에 핸들러를 교체하는 경우입니다. 이전 등록의 release는 그 등록으로
   실행 중이던 활성화가 모두 끝난 뒤에 호출됩니다. */
error = ntk_notification_manager_set_invoked_handler(manager, &on_invoked, NULL, &release_user_data);

/* 종료할 때는 close → 매니저 해제 → 런타임 해제 순서입니다. */
ntk_notification_manager_close(manager);
ntk_notification_manager_free(manager);
ntk_notification_runtime_free(runtime);
```

<!-- id: building-the-content-showing-and-scheduling src: 95f1f73e -->
### 내용 구성, 표시, 예약

OS가 필수로 요구하는 것 외에 세터는 모두 선택입니다. `add_button`과 `add_combo`는 추가한 항목의 인덱스를 돌려주고, 인수와 항목 세터는 그 인덱스를 지정합니다.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
if (ntk_notification_content_create(&content) != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* 문구와 식별자입니다. 모두 UTF-8입니다. */
ntk_notification_content_set_title(content, "Hello");
ntk_notification_content_set_body(content, "Basic toast");
ntk_notification_content_set_tag(content, "sample");
ntk_notification_content_set_group(content, "");
ntk_notification_content_set_attribution(content, "native-toolkit");
ntk_notification_content_set_scenario(content, NTK_NOTIFICATION_SCENARIO_DEFAULT);
ntk_notification_content_set_duration(content, NTK_NOTIFICATION_DURATION_SHORT);

/* 이미지입니다. */
ntk_notification_content_set_hero_image(content, "ms-appx:///Assets/StoreLogo.png");
ntk_notification_content_set_inline_image(content, NULL);   /* NULL이면 해제 */
ntk_notification_content_set_app_logo(content, "ms-appx:///Assets/StoreLogo.png",
                                      NTK_NOTIFICATION_LOGO_CROP_CIRCLE);

/* 사운드입니다. 이름이 있는 시스템 사운드이며 반복하지 않습니다. */
ntk_notification_content_set_audio(content, NTK_NOTIFICATION_AUDIO_KIND_EVENT,
                                   "reminder", NULL, 0);

/* 버튼입니다. with_arguments를 0이 아닌 값으로 주면 인수 목록이 준비됩니다. */
size_t button = 0;
ntk_notification_content_add_button(content, "Open", NULL, 1, &button);
ntk_notification_content_add_button_argument(content, button, "action", "open");

/* 텍스트 필드와 선택 필드입니다. */
ntk_notification_content_add_text_input(content, "reply", "Type a message", NULL);

size_t combo = 0;
ntk_notification_content_add_combo(content, "opt", "Status", "busy", &combo);
ntk_notification_content_add_combo_item(content, combo, "free", "Free");
ntk_notification_content_add_combo_item(content, combo, "busy", "Busy");

/* 진행률 표시줄과 시각입니다. 둘 다 예약에서는 무시됩니다. */
ntk_notification_content_set_progress(content, "Toolkit.zip", 0.3, "30%", "Downloading");
ntk_notification_content_set_expiration(content, 10);            /* 전달 후 초 */
ntk_notification_content_set_expires_on_reboot(content, 0);      /* 패키지 앱 전용 */
ntk_notification_content_set_timestamp(content, 1758585600000);  /* Unix 밀리초 */

/* 지금 표시하는 경우입니다. */
ntk_notification_error error = ntk_notification_show(manager, content);

/* 절대 시각으로 예약하는 경우입니다. 시각은 Unix 밀리초입니다. */
error = ntk_notification_schedule(manager, content, 1758585660000);

ntk_notification_content_free(content);

/* 예약한 알림은 태그와 그룹으로 취소합니다. */
error = ntk_notification_cancel_scheduled(manager, "scheduled", "");
```

<!-- id: progress-badge-and-the-os-settings src: 6a091dcf -->
### 진행률, 배지, OS 설정

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* 진행률 표시줄이 있는 알림을 갱신합니다. */
ntk_notification_progress_update update;
memset(&update, 0, sizeof(update));
update.struct_size = (uint32_t)sizeof(update);
update.tag = "progress-sample";      /* ntk_notification_show에 전달한 값 */
update.group = "";
update.value = 0.6;
update.value_string = "60%";
update.status = "Downloading";
update.sequence_number = 2;          /* 호출하는 쪽에서 증가시킵니다 */

ntk_notification_error error = ntk_notification_update_progress(manager, &update);
if (error == NTK_NOTIFICATION_ERROR_PROGRESS_NOT_FOUND) {
    /* 갱신할 대상이 없거나 시퀀스 번호가 오래되었습니다. */
}

/* 작업 표시줄 아이콘의 배지입니다. 패키지 앱 전용이며 그 외에는
   NOT_SUPPORTED입니다. 5는 숫자, -1은 alert 글리프, 0은 지우기입니다. */
error = ntk_notification_set_badge(manager, 5);

/* OS 설정 상태와, 그것을 바꾸는 화면입니다. */
ntk_notification_setting setting = NTK_NOTIFICATION_SETTING_ENABLED;
error = ntk_notification_get_setting(manager, &setting);
if (setting != NTK_NOTIFICATION_SETTING_ENABLED) {
    error = ntk_notification_open_settings(manager);
}
```

<!-- id: listing-and-removing src: 12204c29 -->
### 목록과 삭제

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* 알림 센터에 있는 것들입니다. 패키지 앱 전용입니다. */
ntk_notification_list* list = NULL;
ntk_notification_error error = ntk_notification_get_all(manager, &list);
if (error == NTK_NOTIFICATION_ERROR_NONE) {
    size_t count = ntk_notification_list_count(list);
    size_t i;
    for (i = 0; i < count; ++i) {
        uint32_t id = ntk_notification_list_id_at(list, i);
        const char* tag = ntk_notification_list_tag_at(list, i, NULL);
        const char* group = ntk_notification_list_group_at(list, i, NULL);
        (void)id; (void)tag; (void)group;
    }
    /* 위의 포인터는 이 호출 전까지 유효합니다. */
    ntk_notification_list_free(list);
}

/* 삭제는 get_all이 알려 준 id(패키지 앱 전용), 태그와 그룹, 또는 이 앱이
   올린 것 전부의 세 가지입니다. */
error = ntk_notification_remove_by_id(manager, 1u);
error = ntk_notification_remove_by_tag(manager, "sample", "");
error = ntk_notification_remove_all(manager);
```

| C++ API | C ABI |
|---|---|
| `Runtime::Initialize` / 소멸자 | `ntk_notification_runtime_initialize` / `ntk_notification_runtime_free` |
| `Manager::Create` | `ntk_notification_manager_create` |
| `Manager::SetInvokedHandler` | `ntk_notification_manager_set_invoked_handler` |
| `Manager::Close` | `ntk_notification_manager_close` / `ntk_notification_manager_free` |
| `NotificationContent` | `ntk_notification_content_create`와 22개의 세터 |
| `ActivationArgs` | `ntk_notification_activation_raw_arguments` / `_value_count` / `_key_at` / `_value_at` |
| `Manager::Show` | `ntk_notification_show` |
| `Manager::Schedule` | `ntk_notification_schedule`(시각은 Unix 밀리초) |
| `Manager::CancelScheduled` | `ntk_notification_cancel_scheduled` |
| `Manager::UpdateProgress` | `ntk_notification_update_progress` |
| `Manager::SetBadge` | `ntk_notification_set_badge` |
| `Manager::GetAll` | `ntk_notification_get_all`과 `ntk_notification_list_*` |
| `Manager::RemoveById` / `RemoveByTag` / `RemoveAll` | `ntk_notification_remove_by_id` / `_by_tag` / `_all` |
| `Manager::GetSetting` | `ntk_notification_get_setting` |
| `Manager::OpenSettings` | `ntk_notification_open_settings` |
