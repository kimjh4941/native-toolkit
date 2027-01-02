// Test-only app for the release checks of android_library (Kotlin API design 0.8 and 12: IT-19,
// IT-22, IT-26). It consumes the library as an app does, built with R8, and checks itself when
// scripts/android/test_android.sh starts it with a case. It is not part of any distributable.
plugins {
    alias(libs.plugins.android.application)
}

android {
    namespace = "com.jonghyunkim.android.nativetoolkit.releaseprobe"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.jonghyunkim.android.nativetoolkit.releaseprobe"
        minSdk = 31
        targetSdk = 36
        versionCode = 1
        versionName = "1.0.0"
    }

    flavorDimensions += "probe"
    productFlavors {
        // IT-22, and the earlier version of IT-26.
        create("full") {
            dimension = "probe"
        }
        // The earlier version of IT-27: the same app with the library as it was last released (see the end of this file).
        create("released") {
            dimension = "probe"
        }
        // The later version of IT-26 and IT-27: same app, a new version code and other obfuscated names.
        create("fullNext") {
            dimension = "probe"
            versionCode = 2
            versionName = "2.0.0"
            proguardFile("proguard-next.pro")
        }
        // IT-19: the permissions of design 8.12 removed (src/noPermissions/AndroidManifest.xml).
        create("noPermissions") {
            dimension = "probe"
            applicationIdSuffix = ".nopermissions"
        }
        // IT-01 and the last check of IT-23: Startup and the package-replaced receiver removed
        // (src/noStartup/AndroidManifest.xml). Installed over fullNext, so the version code is higher.
        create("noStartup") {
            dimension = "probe"
            versionCode = 3
            versionName = "3.0.0"
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            // Installed by the test script only; the debug key keeps the versions updatable.
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

// Compile with JDK 21, the JDK that runs Gradle; the output stays Java 17 (compileOptions).
java { toolchain { languageVersion = JavaLanguageVersion.of(21) } }

// The newest distributable whose library is older than this one, as a user's app has it before the update. Looked for only
// when the released flavor is built: every other build, as the one of the API reference, works without dist/.
val released = provider {
    val current = providers.gradleProperty("libraryVersion").get().split(".").map(String::toInt)
    rootDir.resolve("../dist").listFiles().orEmpty()
        .flatMap { it.resolve("android").listFiles().orEmpty().toList() }
        .mapNotNull { file ->
            Regex("""android-native-toolkit-(\d+)\.(\d+)\.(\d+)\.aar""").matchEntire(file.name)
                ?.let { match -> match.groupValues.drop(1).map(String::toInt) to file }
        }
        .filter { (version, _) -> compareVersions(version, current) < 0 }
        .maxWithOrNull { a, b -> compareVersions(a.first, b.first) }?.second
        ?: error("no released android-native-toolkit AAR in dist/")
}

fun compareVersions(a: List<Int>, b: List<Int>): Int =
    a.zip(b).map { (x, y) -> x.compareTo(y) }.firstOrNull { it != 0 } ?: 0

dependencies {
    for (flavor in listOf("full", "fullNext", "noPermissions", "noStartup")) {
        "${flavor}Implementation"(project(":android_library"))
    }
    // An AAR as a file brings no dependencies with it: these are the ones of the library.
    "releasedImplementation"(files(released))
    "releasedImplementation"(libs.androidx.core.ktx)
    "releasedImplementation"(libs.androidx.fragment)
    "releasedImplementation"(libs.androidx.media)
    "releasedImplementation"(libs.androidx.startup.runtime)
    "releasedImplementation"(libs.kotlinx.coroutines.core)
    "releasedImplementation"(libs.kotlin.parcelize.runtime)
}
