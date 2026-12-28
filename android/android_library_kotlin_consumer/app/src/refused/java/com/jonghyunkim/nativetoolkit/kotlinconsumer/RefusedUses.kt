package com.jonghyunkim.nativetoolkit.kotlinconsumer

// Compiled only with -PrefusedUses=true, and then it must not compile: these are not for apps. The smoke
// (scripts/android/run_android_capi_smoke.sh) expects one error for every line marked "refused".
val refused: List<Any> = listOf(
    com.jonghyunkim.nativetoolkit.common.runtime.MainPoster::class, // refused
    com.jonghyunkim.nativetoolkit.common.presentation.ForegroundActivityTracker::class, // refused
    com.jonghyunkim.nativetoolkit.common.runtime.RequestIds::class, // refused
    com.jonghyunkim.nativetoolkit.common.logging.LogRedaction::class, // refused
    com.jonghyunkim.nativetoolkit.clipboard.data.repository.ClipboardRepositoryImpl::class, // refused
)
