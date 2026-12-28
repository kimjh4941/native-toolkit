# native-toolkit

A cross-platform toolkit that bundles native platform features for native apps.

- Android: a Kotlin API, with a C ABI over it
- iOS: a Swift API, with a C ABI over it
- macOS: a Swift API, with a C ABI over it
- Windows: a C++ API, with a C ABI over it

The features of each OS are listed in [the manual](https://kimjh4941.github.io/native-toolkit/latest/).

> Goal: make it easy for native apps to use each OS's standard features with a consistent calling pattern.

Other languages:

- Korean: [README.ko.md](README.ko.md)
- Japanese: [README.ja.md](README.ja.md)

## Quick start

1. Download the zip of your OS from [the latest release](https://github.com/kimjh4941/native-toolkit/releases/latest) ([Distributables](#distributables)).
2. For integration steps, read the guide of your OS in [the manual](https://kimjh4941.github.io/native-toolkit/latest/).
3. For API references, open "API reference" in the sidebar of the manual.

## Documentation

- The latest version: [English](https://kimjh4941.github.io/native-toolkit/latest/) / [日本語](https://kimjh4941.github.io/native-toolkit/latest/ja/) / [한국어](https://kimjh4941.github.io/native-toolkit/latest/ko/)
- [All versions](https://kimjh4941.github.io/native-toolkit/)
- The manual's source in this repository: [English](website/src/content/docs/index.md) /
  [日本語](website/src/content/docs/ja/index.md) / [한국어](website/src/content/docs/ko/index.md). The site is the one to
  read: GitHub does not show the images.

The documentation up to 1.15.0 is in [docs/](docs/README.md).

## Version

- [The latest release](https://github.com/kimjh4941/native-toolkit/releases/latest)
- The release and the library version of each OS that this source documents: [website/release.json](website/release.json)

## Supported OS

- Android 12+
- iOS 18+
- Windows 11+
- macOS 15+

What the version numbers promise and which releases get fixes: [Versions and support](https://kimjh4941.github.io/native-toolkit/latest/spec/versions/).

Found a bug? [Open an issue](https://github.com/kimjh4941/native-toolkit/issues/new/choose). Found a vulnerability? Do not open an issue: see [SECURITY.md](SECURITY.md).

## Distributables

From 1.16.0, each [release](https://github.com/kimjh4941/native-toolkit/releases) carries `native-toolkit-<version>-<os>.zip` for `android`, `ios`, `mac` and `windows`, the debug symbols of iOS and macOS, and `SHA256SUMS` to check them with. The same files are in this repository, in `dist/<version>/<os>/`; up to 1.15.0 they are only there.

Each OS's library has a version of its own.

- Android:
  - `android-native-toolkit-<library version>.aar` (Kotlin API)
  - `android-native-toolkit-capi-<library version>.aar` (C ABI), headers in `include/NativeToolkitC/`
- iOS:
  - `ios-native-toolkit-<library version>.xcframework` (Swift API)
  - `ios-native-toolkit-capi-<library version>.xcframework` (C ABI), headers in `include/NativeToolkitC/`
- macOS:
  - `mac-native-toolkit-<library version>.xcframework` (Swift API)
  - `mac-native-toolkit-capi-<library version>.xcframework` (C ABI), headers in `include/NativeToolkitC/`
- Windows:
  - `windows-native-toolkit-<library version>.nupkg` (C++ API)
  - `windows-native-toolkit-capi-<library version>.nupkg` (C ABI)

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
  - Docs: Doxygen (`windows/WindowsLibraryCApi/Doxyfile`)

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

- Android: JDK 17 or later to start Gradle, which gets the JDK of the build itself (JetBrains Runtime 21) / Android SDK / Android Studio
- iOS: Xcode 26.4 or later (Swift 6.3) to build the libraries from source. Apps that use the prebuilt frameworks: see the manual (Xcode 26.3 or later; any Xcode 26 when the app uses only the C ABI)
- macOS: Xcode 26.4 or later (Swift 6.3) to build the libraries from source
- Windows: Visual Studio 2022 (C++)

## Build (distributables)

Put the version of the release and of the library in place of `<version>` and `<library version>`.

```bash
# Android AAR (all modules)
./scripts/android/build_android_library_aar.sh -b release -m android_library -m android_library_capi -v "<library version>" -r "<version>" --m2

# iOS XCFramework (all modules). Needs Xcode 26.4 or later; select it with DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer
./scripts/ios/build_ios_library_xcframework.sh -c release -m IosLibrary -m IosLibraryCApi -v "<library version>" --output-dir dist/"<version>"/ios

# macOS XCFramework (all modules). Needs Xcode 26.4 or later; select it with DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer
./scripts/mac/build_mac_library_xcframework.sh -c release -m MacLibrary -m MacLibraryCApi -v "<library version>" --output-dir dist/"<version>"/mac

# Windows (both libraries, their headers and NuGet packages), on Windows
./scripts/windows/build_windows_library_dll.ps1 -c release -v "<library version>" -r "<version>" -Package
```

## API references

The API references are part of the documentation site, one set per release. GitHub Actions makes them from the sources
(Dokka, DocC and Doxygen) and publishes them with the manual; they are not kept in the repository. `docs/<version>/` and
`manual/<version>/` hold the documentation up to 1.15.0, as it was published then.

To make them on a Mac:

```bash
# One tree, to see what a change did (the paths are in website/api-roots.json)
python3 -I website/scripts/build_api.py make --version "<version>" --only ios/swift --any-tools --out /tmp/api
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
