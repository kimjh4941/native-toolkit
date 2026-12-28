package com.jonghyunkim.nativetoolkit.common

/**
 * Marks what the modules of the library share with each other. It is not part of the public API: it changes or goes
 * away in any version. Kotlin code outside the library that uses it does not compile.
 */
@RequiresOptIn(
    message = "This is internal to Native Toolkit. It changes or goes away in any version.",
    level = RequiresOptIn.Level.ERROR
)
@Retention(AnnotationRetention.BINARY)
@Target(AnnotationTarget.CLASS)
public annotation class InternalNativeToolkitApi
