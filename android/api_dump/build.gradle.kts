// Writes the public Kotlin API of an AAR as text, for scripts/common/check_api.py. A tool for this repository:
// nothing here goes into what is distributed. Its version is the version of Kotlin, so that it reads what the
// compiler of this build writes. Run from android/:
//   ./gradlew -q :apiDump:run --args="<aar> <jvm output> <source output> [<aar> ...]"
plugins {
    application
}

dependencies {
    implementation("org.jetbrains.kotlin:abi-tools:${libs.versions.kotlin.get()}")
    implementation("org.jetbrains.kotlin:kotlin-metadata-jvm:${libs.versions.kotlin.get()}")
    implementation("org.ow2.asm:asm:9.9")
}

java { toolchain { languageVersion = JavaLanguageVersion.of(21) } }

application { mainClass = "ApiDump" }
