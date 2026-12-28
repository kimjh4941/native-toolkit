// The coverage of one library module, for scripts/android/test_android.sh --coverage. A build applies this file only with
// -PntkCoverage=true; the debug build is then instrumented (build.gradle.kts of the module), never the release that is
// published (scripts/android/check_android_dist.py looks).
//
// :<module>:ntkCoverageReport writes build/reports/ntkCoverage.xml from the runs of the JVM tests and, with
// -PntkCoverageData=<folder>, of the .ec files that the device's tests left there. It runs no test itself.
apply(plugin = "jacoco")

// The version that instruments (testCoverage in the module's build.gradle.kts) also reads the data.
extensions.configure<JacocoPluginExtension> { toolVersion = extra["ntkJacocoVersion"] as String }

tasks.register<JacocoReport>("ntkCoverageReport") {
    mustRunAfter("testDebugUnitTest")
    // The classes before they were instrumented: JaCoCo matches the data to them.
    classDirectories.from(layout.buildDirectory.dir("intermediates/built_in_kotlinc/debug/compileDebugKotlin/classes"))
    sourceDirectories.from("src/main/java", "src/debug/java")
    executionData.from(fileTree(layout.buildDirectory) { include("outputs/unit_test_code_coverage/**/*.exec") })
    providers.gradleProperty("ntkCoverageData").orNull?.let { folder ->
        executionData.from(fileTree(folder) { include("**/*.ec") })
    }
    reports {
        xml.required = true
        xml.outputLocation = layout.buildDirectory.file("reports/ntkCoverage.xml")
        html.required = false
        csv.required = false
    }
    // Without this the task only runs when the data it names is there, and a run without data would look like a pass.
    doFirst { check(executionData.files.any { it.exists() }) { "no execution data: the tests did not run with the coverage on" } }
}
