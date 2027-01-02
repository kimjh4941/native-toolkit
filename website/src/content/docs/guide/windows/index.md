---
title: "Windows"
sidebar:
  order: 1
---

<!-- id: supported-platform-windows-x64-win-x64 -->
## Supported platform: Windows x64 (win-x64)

The Windows library ships as two NuGet packages over one implementation. Install the one that matches how you call it; installing both is fine.

| Package | For | Contents |
|---|---|---|
| `NativeToolkit` | C++ callers | The C++ API headers (`NativeToolkit/`) and the static library |
| `NativeToolkit.CApi` | C callers, and other languages | The C ABI headers (`NativeToolkitC/`), `NativeToolkitC.dll` and its import library |

`NativeToolkit` is a static library built with MSVC v143, `/std:c++20` and the DLL runtime (`/MD`, `/MDd`), x64 only; a project that differs in those settings fails the link with LNK2038. `NativeToolkit.CApi` carries no such requirement, because its headers are plain C99.

Both depend on `Microsoft.WindowsAppSDK.Foundation` and `Microsoft.WindowsAppSDK.Runtime` 2.7.2, which NuGet restores with them. If your app uses other parts of the Windows App SDK, such as WinUI 3, add `Microsoft.WindowsAppSDK` 2.7.2 yourself.

Notifications need the Windows App Runtime 2.7.2, or a later 2.x, on the PC that runs your app ([installer](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/downloads)). An app without package identity also needs `Microsoft.WindowsAppRuntime.Bootstrap.dll` next to its executable.

A minor version of the library can add errors and enum values: write a `default` branch when you switch over them. See [Versions and support](../../spec/versions.md).

1. Copy `windows-native-toolkit-{{lib.windows}}.nupkg` and `windows-native-toolkit-capi-{{lib.windows}}.nupkg` to `C:\packages`.
2. Launch Visual Studio 2022 and open **Tools** → **Options** → **NuGet Package Manager** → **Package Sources**.
3. Click **+** and enter:
   - Name: LocalPackages
   - Source: C:\packages
     Then click **Update** to save.
4. Open your target solution.
5. In **Solution Explorer**, right-click your project and select **Manage NuGet Packages**.
6. Change **Package source** to **LocalPackages**.
7. Search for **NativeToolkit** or **NativeToolkit.CApi** and click **Install**.
8. If a license prompt appears, accept it to complete installation.

<!-- id: debug-log -->
### Debug log

The library writes warnings and errors to the debugger output, where Visual Studio (**Output** window) or [DebugView](https://learn.microsoft.com/en-us/sysinternals/downloads/debugview) shows them. To also see each call it receives, start your app with the environment variable `NATIVE_TOOLKIT_LOG` set to `debug`; nothing has to be rebuilt:

```powershell
$env:NATIVE_TOOLKIT_LOG = "debug"
.\MyApp.exe
```

Clipboard content, the messages of alerts, and the texts, arguments and replies of notifications are never logged: at most their length or count. The titles of dialogs are logged, as are the tags and groups of notifications and the names of clipboard formats.
