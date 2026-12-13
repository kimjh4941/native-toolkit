package com.jonghyunkim.android.nativetoolkit.example.infra

/*
 * Test categories for scripts/android/test_android.sh (section 8 of the android-c-abi UI test design).
 * The script leaves CategoryHostState and CategoryHost out of the ordinary classes with `-e notAnnotation`. The others
 * only say what a class is about: --feature goes by the class name (scripts/common/feature_names.py).
 */

/** Menu and screen navigation (6.1). */
@Retention(AnnotationRetention.RUNTIME)
@Target(AnnotationTarget.CLASS)
annotation class CategoryNavigation

/** Dialog screen (6.2). */
@Retention(AnnotationRetention.RUNTIME)
@Target(AnnotationTarget.CLASS)
annotation class CategoryDialog

/** Notification screen, except the host-driven cases (6.3). */
@Retention(AnnotationRetention.RUNTIME)
@Target(AnnotationTarget.CLASS)
annotation class CategoryNotification

/** Cases whose device state the host sets up first, because changing it kills the app process (U-5). */
@Retention(AnnotationRetention.RUNTIME)
@Target(AnnotationTarget.CLASS)
annotation class CategoryHostState

/** Share screen (6.4 S-xx). */
@Retention(AnnotationRetention.RUNTIME)
@Target(AnnotationTarget.CLASS)
annotation class CategoryShare

/** Received-share screen (6.4 R-xx). */
@Retention(AnnotationRetention.RUNTIME)
@Target(AnnotationTarget.CLASS)
annotation class CategoryReceivedShare

/** Clipboard screen (6.5). */
@Retention(AnnotationRetention.RUNTIME)
@Target(AnnotationTarget.CLASS)
annotation class CategoryClipboard

/** First phase of the host-driven cases that span an app update or a reboot (3.7). */
@Retention(AnnotationRetention.RUNTIME)
@Target(AnnotationTarget.CLASS)
annotation class CategoryHost
