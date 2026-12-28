---
title: "Versions and support"
description: "What the version numbers promise, which OS versions are supported, and when an API is removed."
sidebar:
  label: "Versions and support"
  order: 1
---

What the version numbers mean and what you can rely on when you update. It applies from release 1.16.0 on.

<!-- id: two-version-numbers -->
## Two version numbers

| Number | Example | What it tells |
|---|---|---|
| Release | `{{release}}` | Which set of files belongs together: the Git tag, `dist/<release>/` and this site |
| Library version, one for each OS | Android `{{lib.android}}`, iOS `{{lib.ios}}`, macOS `{{lib.macos}}`, Windows `{{lib.windows}}` | Whether an update is compatible. It is in the file names |

**Look at the library version of your OS to see whether an update is compatible.** The release number does not tell: a release can have a breaking change on one OS and none on the others, and its minor number goes up either way. The release notes mark each breaking change and name its OS.

On each OS, the native API (Kotlin, Swift or C++) and the C ABI have the same library version. If your app uses both, use the same version of both; the guide of your OS says which files your app needs. A library version goes up only when the library of that OS changed, so the same version in two releases is the same library.

<!-- id: library-version -->
## What a library version promises

| Part | Goes up when |
|---|---|
| Major (`3.0.0`) | An API is removed or changed; a call no longer does what its documentation promised, for example it reports an error where it reported success; an error number, the value of a constant, or the place or size of an existing field of a C struct changes |
| Minor (`2.1.0`) | An API, an error, an enum value or a new kind of an existing sealed type is added; a field is added at the end of a C struct that starts with `struct_size` (the other C structs do not grow); an API is marked as deprecated; the minimum OS version or the minimum version of a build tool goes up |
| Patch (`2.0.1`) | A defect or the documentation is fixed, or only the way the library is built changes |

**Handle values you do not know.** A minor version can add errors, enum values and new kinds of a sealed type: write an `else` branch in Kotlin, `@unknown default` in Swift and `default` in C and C++. The number of an error is never used again for another meaning within the same OS's library. The one exception is version 3.0.0 of the Windows library, which [changed the numbers of its errors](../guide/windows/migrate-3-0.md#error-numbers) to those of the other OSes.

Within one major version, as long as your app meets the minimum OS version and the build tools of the newer library:

| API | Your source still compiles | A built app or library works with the newer library without being rebuilt |
|---|---|---|
| C ABI | Yes | Yes |
| Kotlin | Yes | Yes |
| Swift | Yes | Yes |
| C++ (Windows) | Yes | No. It is a static library: build your app again |

<!-- id: deprecated-apis -->
## Deprecated APIs

An API that is going away is marked as deprecated first, and the mark names what to use instead. A deprecated API keeps working. It is removed only in a new major version of the library, at least 6 months after the release that marked it, and with at least one other release in between.

Some changes cannot be announced by a mark: a changed error number, or an implementation type that was public by mistake and is hidden. They come only in a new major version of the library, and a migration guide describes them.

<!-- id: supported-os-versions -->
## Supported OS versions

| OS | Minimum version | CPU | Build tools and other requirements |
|---|---|---|---|
| Android | 12 (API 31) | C ABI: arm64-v8a, x86_64 | [Android](../guide/android/index.md#supported-platform-android-12-api-31-and-later) |
| iOS | 18.0 | arm64; Simulator: arm64, x86_64 | [iOS](../guide/ios/index.md) |
| macOS | 15.0 | arm64, x86_64 | [macOS](../guide/macos/index.md) |
| Windows | 11 | x64 | [Windows](../guide/windows/index.md) |

A minimum version goes up only when there is a reason: the version can no longer be tested, the build tools dropped it, or a feature needs a newer one. The notes of an earlier release announce it.

<!-- id: fixes -->
## Which releases get fixes

Fixes, including security fixes, come only in new releases. Earlier releases, including earlier major versions of a library, get none. To get a fix, update to a release that has it.
