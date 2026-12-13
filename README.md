# native-toolkit

A cross-platform toolkit that bundles native platform features for native apps.

- Android: a Kotlin API, with a C ABI over it
- iOS: a Swift API, with a C ABI over it
- macOS: a Swift API, with a C ABI over it
- Windows: a C++ API, with a C ABI over it

The features of each OS are listed in the manual (`docs/<version>/manual/index.md`).

> Goal: make it easy for native apps to use each OS's standard features with a consistent calling pattern.

Other languages:

- Korean: [README.ko.md](README.ko.md)
- Japanese: [README.ja.md](README.ja.md)

## Quick start

1. If you use prebuilt artifacts, pick files from `dist/<version>/`.
2. For integration steps, read `docs/<version>/manual/index.md`.
3. For API references, use `docs/<version>/` (or `docs/latest/`).

Example (`1.15.0`):

- Manual: `docs/1.15.0/manual/index.md`
- Published docs: `docs/1.15.0/manual/`

## Detailed Documentation

- Latest (English): [docs/latest/manual/index.md](docs/latest/manual/index.md)
- Latest (Korean): [docs/latest/manual/index.ko.md](docs/latest/manual/index.ko.md)
- Latest (Japanese): [docs/latest/manual/index.ja.md](docs/latest/manual/index.ja.md)

## Version

- Current release: 1.15.0
- Latest published docs version: [docs/latest/VERSION.txt](docs/latest/VERSION.txt)

## Supported OS (1.15.0)

- Android 12+
- iOS 18+
- Windows 11+
- macOS 15+

## Distributables (1.15.0)

- Android:
  - `dist/1.15.0/android/android-native-toolkit-2.0.0.aar` (Kotlin API)
  - `dist/1.15.0/android/android-native-toolkit-capi-2.0.0.aar` (C ABI)
- iOS:
  - `dist/1.15.0/ios/ios-native-toolkit-2.0.0.xcframework` (Swift API)
  - `dist/1.15.0/ios/ios-native-toolkit-capi-2.0.0.xcframework` (C ABI), headers in `dist/1.15.0/ios/include/NativeToolkitC/`
- macOS:
  - `dist/1.15.0/mac/mac-native-toolkit-2.0.0.xcframework` (Swift API)
  - `dist/1.15.0/mac/mac-native-toolkit-capi-2.0.0.xcframework` (C ABI), headers in `dist/1.15.0/mac/include/NativeToolkitC/`
- Windows:
  - `dist/1.15.0/windows/windows-native-toolkit-2.0.0.nupkg` (C++ API)
  - `dist/1.15.0/windows/windows-native-toolkit-capi-2.0.0.nupkg` (C ABI)

## Modules (overview)

### Android

- `android/android_library`
  - Core: `AndroidDialogFragment` / Android notification APIs / `ShareUseCases` / `ClipboardUseCases`
  - Variants: Simple / Confirm / Single Choice / Multi Choice / Text Input / Login / Notification / Share / Clipboard
  - Docs: Dokka

- `android/android_library_capi` (`libntk.so` in the AAR `android-native-toolkit-capi`)
  - The general-purpose C ABI over the Kotlin API: `ntk_*` functions, UTF-8 strings, opaque handles
  - Headers: `android/android_library_capi/src/main/cpp/include/NativeToolkitC/`
  - For C, C++, C#, Rust and other languages

### iOS

- `ios/IosLibrary`
  - Core: `IosDialogManager` / `IosNotificationManager` / `IosShareManager` / `IosClipboardManager`
  - Variants: Alert / Confirm / Destructive / ActionSheet / TextInput / Login / Notification / Share / Clipboard
  - Docs: DocC (`.docc`)

- `ios/IosLibraryCApi` (`IosLibraryCApi.framework` in the XCFramework `ios-native-toolkit-capi`)
  - The general-purpose C ABI over the Swift API: `ntk_*` functions, UTF-8 strings, opaque handles
  - Headers: `ios/IosLibraryCApi/include/NativeToolkitC/`
  - Docs: Doxygen (`ios/IosLibraryCApi/Doxyfile`)
  - For C, C++, C#, Rust and other languages

### macOS

- `mac/MacLibrary`
  - Core: `MacDialogManager` / `MacNotificationManager` / `MacShareManager` / `MacClipboardManager`
  - Variants: Alert / File / MultiFile / Folder / MultiFolder / Save / Notification / Share / Clipboard
  - Docs: DocC (`.docc`)

- `mac/MacLibraryCApi` (`MacLibraryCApi.framework` in the XCFramework `mac-native-toolkit-capi`, from macOS 2.0.0)
  - The general-purpose C ABI over the Swift API: `ntk_*` functions, UTF-8 strings, opaque handles
  - Headers: `mac/MacLibraryCApi/include/NativeToolkitC/`
  - For C, C++, C#, Rust and other languages

### Windows

- `windows/WindowsLibrary` (`WindowsLibrary.vcxproj`, a static library)
  - The C++ API: `NativeToolkit::Dialog`, `NativeToolkit::Notification`, `NativeToolkit::Clipboard`
  - Headers: `windows/WindowsLibrary/include/NativeToolkit/`
  - A native C++ app links it through `windows/WindowsLibrary/build/NativeToolkit.WindowsLibrary.props`
  - Docs: Doxygen (`windows/WindowsLibrary/Doxyfile`)

- `windows/WindowsLibraryCApi` (a DLL, `NativeToolkitC.dll`)
  - The general-purpose C ABI over the C++ API: `ntk_*` functions, UTF-8 strings, opaque handles
  - Headers: `windows/WindowsLibraryCApi/include/NativeToolkitC/`
  - For C#, Rust, Python and other languages

## Repository layout

```text
android/
  android_library/
  android_library_capi/
  AndroidLibraryExample/

ios/
  IosWorkspace.xcworkspace  # opens the three projects below
  IosLibrary/
  IosLibraryCApi/
  IosLibraryExample/

mac/
  MacWorkspace.xcworkspace  # opens the three projects below
  MacLibrary/
  MacLibraryCApi/
  MacLibraryExample/

windows/
  WindowsLibrary/           # C++ API (static library)
  WindowsLibraryCApi/       # C ABI (DLL)
  WindowsLibraryExample/

website/                    # the documentation site (the manual, and the tools that publish it)

manual/
  <version>/                # up to 1.15.0

docs/
  <version>/                # up to 1.15.0
  latest/
```

## Requirements

- Android: JDK 11 / Android SDK / Android Studio
- iOS: Xcode 26.4 or later (Swift 6.3) to build the libraries from source (1.14.0 was built with Xcode 26.6). Apps that use the prebuilt frameworks: see the manual (Xcode 26.3 or later; any Xcode 26 when the app uses only the C ABI)
- macOS: Xcode 26.4 or later (Swift 6.3) to build the libraries from source (the macOS 2.0.0 frameworks in `dist/1.15.0/mac` were built with Xcode 26.6)
- Windows: Visual Studio 2022 (C++), Doxygen when generating docs

## Build (distributables)

```bash
# Android AAR (all modules)
./scripts/android/build_android_library_aar.sh -b release -m android_library -m android_library_capi -v 2.0.0 -r 1.15.0 --m2

# iOS XCFramework (all modules). Needs Xcode 26.4 or later; select it with DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer
./scripts/ios/build_ios_library_xcframework.sh -c release -m IosLibrary -m IosLibraryCApi -v 2.0.0 --output-dir dist/1.15.0/ios

# macOS XCFramework (all modules). Needs Xcode 26.4 or later; select it with DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer
./scripts/mac/build_mac_library_xcframework.sh -c release -m MacLibrary -m MacLibraryCApi -v 2.0.0 --output-dir dist/1.15.0/mac

# Windows C ABI (DLL, import library and headers)
./scripts/windows/build_windows_library_dll.ps1 -c release -v 2.0.0
```

## API references

The API references are part of the documentation site, one set per release. GitHub Actions makes them from the sources
(Dokka, DocC and Doxygen) and publishes them with the manual; they are not kept in the repository. `docs/<version>/` and
`manual/<version>/` hold the documentation up to 1.15.0, as it was published then.

To make them on a Mac:

```bash
# One tree, to see what a change did (the paths are in website/api-roots.json)
python3 -I website/scripts/build_api.py make --version 1.15.0 --only ios/swift --any-tools --out /tmp/api
```

Without `--only` and `--any-tools` it makes all of them, with the versions of Xcode and Doxygen in
`website/api-tools.json`. [scripts/README.md](scripts/README.md) lists the tools of the site.

## Native integration references

For native integration, start from the core library docs per platform.

- Android: `android/android_library/MODULE.md`
- iOS: `ios/IosLibrary/IosLibrary/IosLibrary.docc/IosLibrary.md`
- macOS: `mac/MacLibrary/MacLibrary/MacLibrary.docc/MacLibrary.md`
- Windows: `windows/WindowsLibrary/include/NativeToolkit/` (C++ API), `windows/WindowsLibraryCApi/include/NativeToolkitC/` (C ABI)

## Unity Native Toolkit (Unity 6)

- A toolkit that provides native platform features for Unity 6 and later.
- The package includes native plugins and sample scenes for Android / iOS / Windows / macOS, and native platform features can be handled through singleton APIs per platform.
- From an Editor window, you can add native libraries and Gradle / Xcode settings to streamline post-build project setup as a workflow.
- Repository: [unity-native-plugin](https://github.com/kimjh4941/unity-native-plugin)

## License

Apache License 2.0. See `LICENSE`.
