---
title: "Migrating the Android library to 2.0.0"
sidebar:
  order: 2
---

2.0.0 is not compatible with 1.x. Code written against 1.x has to change:

| 1.x | 2.0.0 |
|---|---|
| Packages `android.library.*` | Packages `com.jonghyunkim.nativetoolkit.*` |
| Use cases and helpers per feature | One manager per feature: `AndroidDialogManager`, `AndroidNotificationManager`, `AndroidShareManager`, `AndroidClipboardManager` (`getInstance(context)`) |
| Notifications scheduled with 1.x | **Discarded once** when the app first runs 2.0.0 (the storage format changed). Schedule them again |
| Notifications shown by 1.x and still on screen | They no longer respond to taps or actions after the update (the receivers have new names). Show them again if needed |
| A `FileProvider` declared for sharing, as the 1.x manual told | **Remove it.** The library declares its own (authority `${applicationId}.native_toolkit.share.fileprovider`). Declaring `androidx.core.content.FileProvider` again in your manifest conflicts with it in the manifest merge; a provider of your own has to be a subclass of `FileProvider` |
| The library added nothing at app start | It adds AndroidX App Startup (`InitializationProvider`) and initializes itself (see Initialization above) |
| One AAR file | The Kotlin API AAR as before (Kotlin and Java apps need only this one), plus the C ABI AAR for C and other languages, and a Maven repository with both (see Option A and Option B above) |

The per-operation changes are in each feature page's Android section.
