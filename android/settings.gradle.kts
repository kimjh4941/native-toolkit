pluginManagement {
    repositories {
        google {
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
                includeGroupByRegex("androidx.*")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
}
// Finds or downloads the JDK of the toolchains and gradle/gradle-daemon-jvm.properties.
plugins {
    id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0"
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "native-toolkit-android"
include(":android_library")
// The C ABI. The project is named ntk because Prefab names the package after it (C ABI design 1, AC-13).
include(":ntk")
project(":ntk").projectDir = file("android_library_capi")
// Tests of the C ABI: GoogleTest in a test .so and the initialization paths (AC-14).
include(":android_library_capi_test")
include(":app")
project(":app").projectDir = file("AndroidLibraryExample/app")
include(":testShareTarget")
project(":testShareTarget").projectDir = file("AndroidLibraryExample/testShareTarget")
include(":releaseProbe")
project(":releaseProbe").projectDir = file("AndroidLibraryExample/releaseProbe")
// A tool: the public Kotlin API of an AAR as text (scripts/common/check_api.py).
include(":apiDump")
project(":apiDump").projectDir = file("api_dump")
