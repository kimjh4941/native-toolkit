# scripts

Build, check, test and publish scripts for the repository, one folder per OS (2026-12-12; before that the
folder was flat).

```
scripts/
  android/    the Android scripts, baselines/ (the recorded test outcomes), tests/ (their self-tests)
  ios/        the iOS scripts, baselines/, tests/ (with tests/fixtures/)
  mac/        the macOS scripts, baselines/, tests/ (with tests/fixtures/)
  windows/    the Windows scripts, baselines/, tests/, nuget/ (the NuGet package templates)
  common/     what more than one OS uses: the shared Python modules (c_abi_contract_common.py,
              manual_c_examples_common.py, docs_source.py), the error numbers table (c_abi_error_numbers.json),
              the design and sample checks, the manual tools (verify_manual.sh, translation_status.py,
              convert_manual_images.py), the tests of one feature (test_feature.py, with feature_names.py and
              test_features.json), the comparison of the public API with the last release (check_api.py, with
              api_*.py), the names of the C ABI (check_c_names.py), the one check of a release (check_release.py),
              the records of the full test runs (test_record.py) and of the sources of a distributable
              (dist_source.py), the licence texts in it (dist_licence.py), its debug symbols (dist_symbols.py), what a
              GitHub Release carries (release_assets.py), and test_scripts.sh
```

The file names did not change in the move (they still name their OS), except the macOS build script,
`build_mac_library_xcframework.sh`, which was `build_xcode26_library_xcframework.sh`. The tables below give a
script by its name; it lives in the folder of its OS, or in `common/`. Records in `artifact/` written before
the move were rewritten to the new paths; where one names the old folder `scripts/tests/` as a whole, read it
as `scripts/<os>/tests/`. The public C headers of Android, iOS and macOS still name the old paths in their
comments: `dist/` checks them byte for byte against the shipped headers, so they change with the next dist of
that OS. So do a few comments in `ios/` and `mac/` sources whose hashes the UI test runners pin, and two in
the Windows build inputs (`ClipboardCodes.h`, `NotificationCodes.h`), which the `SOURCE-HASH.txt` of the dist covers.

A checker imports the shared modules from `common/` (the macOS ones also reuse the iOS checkers in `ios/`):
each puts those folders on `sys.path` itself, so run a script from anywhere by its path.

The prefix of a file name says what it does:

| Prefix | What it does |
|---|---|
| `build_` | Produces a distributable from source, under `dist/<release>/<os>/` |
| `check_` | Compares two things that must agree and fails when they do not |
| `test_` | Runs a platform's test suites |
| `run_` | Builds and runs a C ABI smoke against a build of the distributable |
| `verify_` | The manual |

## Build

Each script builds one platform's library and copies it with its distributable
name. They take the module to build, the configuration, the library version and
an explicit output path; run one with `--help` (or `-Help`) for its options.

| Script | Platform | Notes |
|---|---|---|
| `build_android_library_aar.sh` | Android | `android_library`, `android_library_capi`（`--m2` で Maven のリポジトリも） |
| `update_dependency_checksums.py` | Android | Not a build of the library: writes `android/gradle/verification-metadata.xml`, the SHA-256 of every file the build of `android/` downloads, from an empty cache (about fifteen minutes). Run it after changing a version of a dependency, a plugin or Gradle (`agent-rules/coding-rules/android.md`). It fails, and writes nothing, when a file of an unchanged version has another checksum |
| `build_ios_library_xcframework.sh` | iOS | `IosLibrary`, `IosLibraryCApi` (Release only; builds `IosLibrary` first and copies the public headers to `include/NativeToolkitC/`); any other module name is refused (`UnityIosPlugin` was removed in 2.0.0). Nothing it archives is signed (`CODE_SIGNING_ALLOWED=NO`, README D-18), and the `*.abi.json` that name the builder's paths are left out. It deletes and replaces only folders strictly inside `dist/`, `ios/Build/` or `ios/IosLibraryExample/build/test_ios/` (the runs of `test_ios.sh`) of the repository or outside it (never the repository, a folder that holds it or the home folder; by physical path), an existing archive or output only when it is one. `--output-dir`, `--build-dir` and `--keep-project-versions` build outside `dist/` without touching the projects |
| `build_mac_library_xcframework.sh` | macOS | What the implement-feature workflow uses. `MacLibrary`, `MacLibraryCApi` (Release only, Xcode 26.4 or later: build the distributable with 26.6; builds `MacLibrary` first and copies the public headers to `include/NativeToolkitC/`); any other module name is refused (`UnityMacPlugin` was removed in 2.0.0). Nothing it archives is signed (`CODE_SIGNING_ALLOWED=NO`, macos-c-abi D-18); `create-xcframework` keeps the versioned frameworks' links (D-9), and the `*.abi.json` that name the builder's paths are left out. It deletes and replaces only folders strictly inside `dist/` or `mac/Build/` of the repository or outside it (never the repository, a folder that holds it or the home folder; by physical path), a build folder only with its mark or holding only what it writes there, and an existing output only when it is an xcframework. `--library-version` writes `MARKETING_VERSION` into both `MacLibrary.xcodeproj` and `MacLibraryCApi.xcodeproj` (MP1-21) and a release increments the build number of the projects it builds; `--output-dir`, `--build-dir` and `--keep-project-versions` build outside `dist/` without touching the projects. Takes `--minimum-macos` (default 15.0) |
| `build_windows_library_dll.ps1` | Windows | Builds both modules and, with `-Package`, packs the two NuGet packages. See `agent-rules/coding-rules/windows.md` ("配布") |

For iOS, a build that is not a release goes outside `dist/` and leaves the
projects' version numbers alone; check it with `check_ios_dist.py --dist`:

```bash
DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer \
  ./scripts/ios/build_ios_library_xcframework.sh -m IosLibrary -m IosLibraryCApi -v 2.0.0 \
  --output-dir /tmp/ntk-ios --build-dir /tmp/ntk-ios-build --keep-project-versions
python3 scripts/ios/check_ios_dist.py --dist /tmp/ntk-ios
```

The same for macOS, checked with `check_mac_dist.py --dist`:

```bash
DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer \
  ./scripts/mac/build_mac_library_xcframework.sh -m MacLibrary -m MacLibraryCApi -v 2.0.0 \
  --output-dir /tmp/ntk-mac --build-dir /tmp/ntk-mac-build --keep-project-versions
python3 scripts/mac/check_mac_dist.py --dist /tmp/ntk-mac
```

A release build of both modules (Android: with `--m2`) writes `SOURCE-HASH.txt` next to them: the files it read, as git
would store them (`scripts/common/dist_source.py`; Windows has its own). The checkers compare it with the tree, so a
source, a project or a build script that changed after the build fails `source` until all of it is built again. A build of
one module, a debug build and a build that did not end leave none.

Every part a user copies carries `LICENSE` at its top: the `dist/<release>/<os>/` folder, each AAR and each xcframework.
Android's have `THIRD-PARTY-NOTICES.txt` too, because `libntk.so` and the classes contain code of others. The checkers
compare them with the tree (`scripts/common/dist_licence.py`).

A release build of iOS or macOS into `dist/<release>/<os>/` also leaves the debug symbols (dSYM) in
`build/symbols/<release>/<os>/`, which git ignores. They belong to that very build, so build the distributable again when
they are lost. The paths of the machine that built them are blanked (`scripts/common/dist_symbols.py`). Android's symbols are
in the C ABI's AAR (`prefab/`).

`scripts/common/release_assets.py make <release>` makes what the GitHub Release carries in
`build/release-assets/<release>/`: a zip for each OS from the committed files, the symbols, and `SHA256SUMS`. It stops
when a symbol is not of the committed binary. `check <release> --from <folder>` compares what was downloaded with it. The
release workflow uses both.

The Windows script is the one that differs most, because Windows ships two
artifacts from one source tree:

```powershell
# Both modules, both packages, into dist/1.12.0/windows/
./scripts/windows/build_windows_library_dll.ps1 -c release -v 2.0.0 -r 1.12.0 -Package
```

`-LibraryVersion` (`-v`) has to match what the module's public headers declare;
`-ReleaseVersion` (`-r`) names the `dist/<release>/` folder and is a different
number (the repository's release, not the library's).

A full release build (both modules, `-Package`, the default output) also writes
`dist/<release>/windows/SOURCE-HASH.txt`, a hash of the sources it read, which
`check_windows_dist.py` compares with the tree. Any other build leaves that
file alone, so a partial rebuild cannot make stale packages look current.

## Check

These read both sides of a comparison from source, so neither side can drift
without the other noticing. None of them reads a document under `artifact/`
(`common/tests/test_no_artifact.py`). They are fast, need no toolchain, and are
meant to run after a change of a public header, of the code behind it or of the
tests of the C ABI (`test_feature.py` picks them); the optional parts of the
Android ones (`--library`, the compile check) use the NDK's `llvm-nm` and
`clang`, those of the iOS ones `nm` and Xcode's `clang`, and they say SKIP
without them. The C ABI and manual example checkers are one file per OS; what
they share is `c_abi_contract_common.py` and `manual_c_examples_common.py`. The
cross-OS `Common.h` check compares all four OSes in the macOS checker, the three
other than macOS in the iOS checker and Android with Windows in the Android
checker, so run all three after changing any `Common.h`.

`c_abi_error_numbers.json` holds one table per feature of the C ABI's error
names and numbers across iOS, Android and macOS
(decided in `artifact/topics/ios-c-abi/designs/2026-10-31-ios-c-abi-c-abi-design.md`,
P1-7): the same name has the same number, a number has one name, and a name an
OS lacks is a gap there. 0 to 5 are the same names in every feature, and an OS
is asked for the features it has a header for. The three checkers compare their headers with it, so run
all three after changing it or an error enumeration. Windows numbers its errors by
another rule and is not in it; neither is `Android.h`, which no other OS has.

| Script | Compares |
|---|---|
| `check_design_consistency.py <design.md>` | A design document against itself: counts, ids, tables, heading order |
| `check_cpp_api_contract.py` | The Windows C++ API: the error enumerations against the C ABI and the internal codes, and the comments of the public headers (every operation has one, one that returns a `Result` says how it fails, with errors that exist) |
| `check_c_abi_contract_windows.py` | The Windows C ABI: the public headers against the `.def`, the C++ enumerations it mirrors, and the tests of the C ABI (each function is used) |
| `check_c_abi_contract_android.py [--library <libntk.so> [--nm <llvm-nm>]]` | The Android C ABI: the public headers against the numbers its Kotlin bridges write, the tests of the C ABI (each function is used), the numbers table, and the Windows `Common.h`. `--library` also compares the symbols `libntk.so` exports |
| `check_c_abi_contract_ios.py [--require-compile] [--require-complete] [--clang <clang>] [--library <binary> [--nm <nm>] [--architectures <a,b>]]` | The iOS C ABI: the public headers (their preprocessor lines too) against the tests of the C ABI (each function is used, and one test names every case of each Swift error), the numbers table against the iOS and Android headers, and the `Common.h` of the three OSes. It also compares the capi's Swift sources with the headers (every function has its `@c @implementation` entry or is in `NOT_IMPLEMENTED_YET`; nothing else is `public`), the module map with the header folder, the layout test with the structs, the framework target's settings, and compiles each header alone as C99, C11, C++ and Objective-C and the layout test for the three slices. `--library` takes one binary and also compares what `nm -arch all -gU` lists with the implemented `_ntk_*` of the headers in every architecture it has, and `--architectures` says which it must have; `--require-compile` makes a missing Xcode a failure rather than a SKIP; `--require-complete` makes a non-empty `NOT_IMPLEMENTED_YET` a failure: only that stops a function hiding in the list. The capi's C sources, if it has any, may define no `ntk_` function and name no `ntk_` the headers lack (`csources`). What the distributable ships is `check_ios_dist.py`'s |
| `check_c_abi_contract_mac.py [--require-compile] [--require-complete] [--library <binary> [--architectures <a,b>]]` | The macOS C ABI, as the iOS checker does for iOS (the head of the file lists the checks): the headers against the tests of the C ABI and the Swift errors, the numbers table, the `Common.h` of the four OSes, the copy of the iOS `Common` sources, the capi's logs, and with `--library` the symbols the binary exports in each architecture it has (`--architectures arm64,x86_64` also requires both) |
| `check_api.py [<os> ...] [--headers \| --dist <release> \| --write <release>]` | The public API with the last release (`api/<release>/`, see its README): what is breaking and what was added, whether the version of each library went up enough, whether what was removed had been deprecated for 6 months. C and C++ from the headers (clang), Swift from the `swiftinterface` (`swift-api-digester` and the text), Kotlin from the AAR (`android/api_dump`, with `abi-tools` and the Kotlin metadata). It names what it cannot see. Needs a Mac; without `--dist` it builds the libraries first. `--headers` compares only the C and C++ headers, in seconds and without building, for the day one changes: it shows every change (a new name of a parameter too), and leaves whether the version is enough to the release |
| `check_c_names.py` | The names in the public C headers of the four OSes against the rules of `agent-rules/coding-rules/common.md`: the feature in front, `_async`, the order of the parameters, `_fn` and `_error`, and that a name two OSes share returns and takes the same. The names older than the rules are in its tables, and an entry nothing needs any more fails |
| `check_vulnerabilities.py` | Known vulnerabilities of what an app gets with the Android library: asks OSV about the components of its runtime classpath. Dependabot alerts read the npm and NuGet files of `main`, and nothing of Gradle. Needs the network, so it is a step of the release a person looks at and not part of `check_release.py`; exit 2 means that it could not be found out |
| `check_release.py <release> [--only <name,...>]` | Everything a machine can decide about a release, in one table: the checkers of this folder, the site, the self-tests, and whether each full test run has a record that still counts. About 10 minutes |
| `check_sample_app_inputs.py` | That no sample app screen declares a text input field (`agent-rules/coding-rules/common.md`) |
| `check_manual_c_examples_windows.py [--require-compile]` | The Windows C examples of the site's source against the C ABI: the ```` ```c ```` blocks of the section whose id is `c-abi` (with the sections under it) of each feature page of `website/src/content/docs/guide/windows/`. Every exported function is shown, every name exists (in the code a stale translation shows too), a translation that matches its English hash carries the same code (a stale one that differs is a warning, a language without the page or section is skipped), and the examples compile as C (MSBuild). Every feature page must have the section (`EXEMPT` in `manual_c_examples_common.py` lists exceptions; none now) |
| `check_manual_c_examples_android.py [--require-compile]` | The same for the Android pages, compiled with the NDK's clang |
| `check_manual_c_examples_ios.py [--require-compile]` | The same for the iOS pages, compiled with Xcode's clang against the iOS SDK |
| `check_manual_c_examples_mac.py [--require-compile]` | The same for the macOS pages (`guide/macos/`), compiled with Xcode's clang against the macOS SDK |
| `check_android_dist.py [<release>] [--readelf <path>] [--nm <path>] [--strip <path>] [--skip-manual]` | The Android distributable, `dist/<release>/android/`: the two AARs and the loose headers against the tree, the Prefab package, `libntk.so` (64-bit ABIs, 16 KB alignment, exports, nothing run at exit), the POMs and Gradle Module Metadata in `m2/`, and the dependency list the site's Android introduction (`{,ja/,ko/}guide/android/index.md`, before the `<!-- ntk-android-dependencies -->` marker) gives. The release defaults to, and must be, `website/release.json`'s; `--skip-manual` checks an older release's dist on purpose and skips the manual. Run before a release |
| `check_ios_dist.py [<release> \| --dist <folder>]` | The iOS distributable (README 7.3 of `artifact/topics/ios-c-abi/`): both xcframeworks with the slices `ios-arm64` and `ios-arm64_x86_64-simulator`; per architecture, the capi exports exactly the functions of the tree's headers, needs only `@rpath/IosLibrary.framework`, the OS and `/usr/lib/swift/`, and neither framework imports what runs at exit; the install names; the versions, minimum iOS and bundle ids; no Swift module, interface or `-Swift.h` in the capi; the module map, the headers (loose and in the framework) and `IosLibrary`'s privacy manifest against the tree and the required-reason APIs its sources use; no signature but the simulator linker's ad-hoc one; no symbolic link; no file that names a path of the builder's machine (`c_abi_contract_common.builder_paths_in`; `dist/1.14.0/ios` fails it with its `*.abi.json`), and a report that prints no such path. `--dist` takes a build outside `dist/`. Run before a release |
| `check_mac_dist.py [<release> \| --dist <folder>]` | The macOS distributable (7.3 of the macos-c-abi plan, part 2 12.6): both xcframeworks with the one slice `macos-arm64_x86_64` and nothing else in the folder (no debug capi, no `unity-mac-native-toolkit`); the capi exports exactly the functions of the tree's headers, needs only `@rpath/MacLibrary.framework/Versions/A/MacLibrary`, the OS and `/usr/lib/swift/`, embeds no framework and ships no Swift module; the install names, the capi's run paths (MP1-4) and no absolute run path; the versioned layout with its links, and that an ad-hoc signed copy passes `codesign --verify --strict`; versions, minimum macOS and bundle ids; no signature but the linker's ad-hoc one; the headers; no symbolic link but the frameworks' own relative ones (none absolute, out of the folder or broken; the loose headers are files); and no file, link or archive entry that names a path of the builder's machine, read as `c_abi_contract_common.builder_paths_in` says (bytes, UTF-16, JSON escapes, JSON and property-list strings, zip entries; deeper archives fail). A failure prints no such path. Shares its tool readers with `check_ios_dist.py`. Run before a release |
| `check_windows_dist.py [<release>]` | `dist/<release>/windows/` against the tree: built from the current sources, the same public headers (loose and in both packages), the declared versions in the file names, every `.def` export in the DLL. Run before a release |

## Test

### The record of a full run

A full run of `test_android.sh`, `test_ios.sh`, `test_mac.sh` or `test_windows.ps1` that passed leaves a record in
`build/test-records/`, which `check_release.py` reads. It counts until a file the tests depend on changes; the numbers
of the library's version do not matter. A run with `--feature`, `--skip-unit` or `--baseline` leaves none, and a full
run that failed or was stopped takes the older record away. The records of the Windows computer
(`windows*.json`) are copied to the Mac.

```bash
python3 scripts/common/test_record.py status    # the 12 runs a release needs, and the command of each missing one
```

### The tests of one feature

`test_feature.py` is the way in while a feature is being changed. It works out which OSes and features a change
concerns, calls each OS's own script with that feature, and puts the results together:

```bash
scripts/common/test_feature.py plan --changed                    # what would run, and why; starts nothing
scripts/common/test_feature.py plan --since develop              # the same for every commit of the branch
scripts/common/test_feature.py run --feature Share --android emulator-5554 --skip ios --skip mac --skip windows
scripts/common/test_feature.py run --changed --android <serial> --ios <simulator> --mac vm --skip windows
```

Each OS's script takes the same name on its own: `test_android.sh --feature Share`, `test_ios.sh --feature Share`
(also with `--capi` and `--capi-ui`), `test_mac.sh --feature Share`, `test_windows.ps1 -Feature Dialog`. Several
names go in one argument (`Share,Dialog`).

- **A feature run leaves out only what belongs to another feature.** A test class or suite belongs to a feature
  when its name holds exactly one of `Clipboard`, `Dialog`, `Notification` and `Share` as a word. A name with none
  or with two always runs, and unit tests always all run. A name that says the wrong thing is corrected in
  `test_features.json`, and the self-tests fail on an entry that is missing or stale
- **A new UI test class is added to the list of its OS's runner** (`UI_CLASSES` of `test_android.sh`, the class tables
  of `ios_ui_runner.py` and `mac_ui_runner.py`). A run stops before it touches the device when a class of the sources
  is not in the list. Windows finds its classes by itself
- **What did not run is said**, in lines that start with `[not run]`. The smoke and the check of the
  distributable are left out unless `--with-dist` is given or a changed file can matter to them (a public header,
  an export list, the build, a dependency)
- **A test that is gone fails the run**, in a feature run too and whatever its feature: the tests there are (from the
  build on iOS and macOS, from the sources on Android and Windows) are compared with the baseline of the environment,
  and what was chosen with what ran. A run that has nothing to compare with fails
- An OS that is needed and has neither a target nor `--skip` fails the run. A changed file no rule knows stops it.
  macOS and Windows have no script for the checks of the distributable: when a change needs them, `plan` prints what
  to do by hand, and `--skip mac-dist` or `--skip windows-dist` says that it was done
- On Windows, the contract checks start with the Python that runs `test_feature.py`, and the self-tests
  (`test_scripts.sh`, `verify_manual.sh`) do not start at all: the run prints `NOT RUN` for them and fails. Once they
  have run on a Mac (`script-tests` and `site-build` run only some of them), `--skip sh-checks` says so
- It never uses the user's iPhone and never tests on this Mac itself

A feature run is for the work in between. Before a release, and to take a baseline again, run everything.
After a test is removed or renamed on purpose, take the baseline again (`--baseline`, a full run).

### Coverage

`--coverage` of `test_android.sh`, `test_ios.sh` and `test_mac.sh` measures which code the unit tests of the library and
of the C ABI run. It is an optional check: nothing requires it, it has no threshold, it saves no baseline and it leaves
no test record. `coverage_report.py` (`scripts/common/`) turns the three tools' output (JaCoCo, `xccov`) into the same
files: a summary, and the list of the functions that no test ran. On iOS and macOS the lines of the library count what
its own tests ran, and the list leaves out what the C ABI's tests ran too (`xccov` says how many lines ran, not which);
on Android both count both. Read that list after a feature is added, for
public entries and error paths without a test. The UI tests are not measured, so a function that only they reach is in the list.
Windows has no such option yet.

### Each OS

| Script | Runs |
|---|---|
| `test_android.sh` | The Android lint of the two libraries, whose findings stop the run, the unit tests of the two, the library's instrumented tests, the sample's UI tests, and the C ABI (GoogleTest, the contract check, the smoke from the Maven repository) on one device or emulator. Which tests a feature has and what every run is compared with are in `android_selection.py` |
| `baselines/test_android.baseline.<model>-<api>.json` | The recorded outcome of the last full run on that device, which `--baseline` rewrites |

```bash
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
scripts/android/test_android.sh --serial emulator-5554                     # everything but the reboots
scripts/android/test_android.sh --serial emulator-5554 --feature Share     # one feature, every layer
scripts/android/test_android.sh --serial emulator-5554 --include-host --baseline   # everything, saved as the baseline
scripts/android/test_android.sh --serial emulator-5554 --coverage          # which functions no unit test runs
```

| Script | Runs |
|---|---|
| `test_windows.ps1` | The whole Windows suite: unit tests, the C ABI smoke executables, then the FlaUI UI tests against the real desktop |
| `asan.props` | What the AddressSanitizer build of `test_windows.ps1 -Asan` changes in each project: no `/RTC`, and its own `asan\` output folders. No other build reads it |
| `baselines/test_windows.baseline.json` | The recorded outcome of the last full run, which `-Baseline` rewrites |

```powershell
./scripts/windows/test_windows.ps1                       # everything
./scripts/windows/test_windows.ps1 -SkipUnitTests        # UI tests only
./scripts/windows/test_windows.ps1 -Feature Dialog       # unit tests, smoke, and the UI tests of one feature
./scripts/windows/test_windows.ps1 -Filter "TestCategory=Dialog"   # some UI tests, by hand
./scripts/windows/test_windows.ps1 -IncludeDestructive   # also ClipboardHistoryDestructive
./scripts/windows/test_windows.ps1 -Asan                 # unit tests and smoke with AddressSanitizer, no UI test
```

The UI tests drive the real desktop, so nothing else should use the machine
while they run, and the screen must not lock. `-Filter` takes a dotnet test
filter and applies to the UI tests only. `-IncludeDestructive` adds
ClipboardHistoryDestructive, which deletes every unpinned item in the user's
clipboard history and cannot be undone: ask before running it. `-Baseline`
needs a full run, so it refuses `-Feature`, `-Filter` and `-SkipUnitTests`. `-Feature` and the full run were
checked on a Windows machine on 2026-12-14 (`artifact/topics/feature-scoped-testing/results/`).

`-Asan` finds memory errors that an ordinary build lets pass. Run it before a release and after a change around
registration, release, threads or callbacks. It does not use the screen, but it writes the clipboard. It fails on
any report, on a run that stopped before writing its results (a report stops the test host), on a unit or smoke
test of the baseline that did not pass, and, before any test, on a project or program built without ASan. The first build takes about 4 minutes, a run after that under 30 seconds.
`test_feature.py` does not call it.

| Script | Runs |
|---|---|
| `test_ios.sh` | The iOS unit tests (simulator only) and the sample's UI tests on one simulator or the device; with `--capi-ui`, the UI tests of the C ABI on one simulator; with `--capi`, the other checks of the C ABI on one simulator; with `--capi-device`, the C ABI's ASan and smoke on the device, after the user approved the list. What runs and every check of what ran is in `ios_ui_runner.py`, and for `--capi` and `--capi-device` in `ios_capi_runner.py` |
| `test_ios_upgrade.sh` | The upgrade test on one simulator only: the 1.13.0 sample (built from the tag in a temporary git worktree) leaves scheduled and delivered notifications, a category and the permission; 2.0.0 is installed over it and `UpgradeUITests` checks them (three groups; `artifact/topics/ios-c-abi/designs/2026-11-21-ios-c-abi-upgrade-test-design.md`). A normal `test_ios.sh` run never selects that class. It changes the simulator's location and the sample's location permission, and puts them back |
| `baselines/test_ios.baseline.<model>-<os>.json` | The recorded outcome of the last full run in each of the two environments, which `--baseline` rewrites |
| `baselines/test_ios.capi.names.json`, `baselines/test_ios.capi-ui.names.json` | The names of the C ABI's tests in the last full run with `--baseline`. Every later run, with `--feature` too, fails when one of them is gone |

```bash
scripts/ios/test_ios.sh --udid <simulator>                       # everything on a simulator
scripts/ios/test_ios.sh --udid <simulator> --feature Dialog      # the unit tests and one feature's UI tests
scripts/ios/test_ios_upgrade.sh --udid <simulator>               # the upgrade from the 1.13.0 sample (--group A|B|C)
DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer \
  scripts/ios/test_ios.sh --udid <simulator> --capi-ui           # the UI tests of the C ABI
DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer \
  scripts/ios/test_ios.sh --udid <simulator> --capi              # the other checks of the C ABI (both take --feature)
DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer \
  scripts/ios/test_ios.sh --udid <simulator> --coverage          # which functions no unit test runs
scripts/ios/test_ios.sh --udid <device> --enumerate-udid <simulator> --dry-run --device-allow systemui
scripts/ios/test_ios.sh --udid <device> --enumerate-udid <simulator> --devicectl-id <id> \
  --device-allow systemui --approved <approval.json>         # after the user approved the list
DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer \
  scripts/ios/test_ios.sh --udid <device> --enumerate-udid <simulator> --capi-device --dry-run   # the list to approve
DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer \
  scripts/ios/test_ios.sh --udid <device> --enumerate-udid <simulator> --capi-device --approved <approval.json> --devicectl-id <id>
```

The device is the user's own iPhone (`artifact/topics/ios-c-abi/designs/2026-10-18-ios-c-abi-ui-test-design.md`,
U-9 and 6.3): a UDID that `xcrun simctl list` does not show is treated as the device,
`--dry-run` never touches it, and a device run needs an approval list from `--dry-run` that the
user approved, used once (the IDs are recorded outside the repository in
`~/Library/Application Support/native-toolkit/test_ios-approvals.log`; nothing moves it), and
nothing under `ios/` may differ from the commit. `--name-each-test` makes a simulator run name
every test the way the device does. The hashes of the
trusted test files are pinned in `ios_ui_runner.py`; change them only after another model has
reviewed the change.

`--capi-ui` runs `IosLibraryCApiUITests` against `IosLibraryCApiUITestApp`, the app that calls the C
functions (`artifact/topics/ios-c-abi/designs/2026-11-03-ios-c-abi-c-abi-design-part2.md`, TB-2b and
12.2). Both targets support the simulator only, so a device is not a destination for them (a
command-line override can still force a device build; `agent-rules/device-testing.md` covers that). The
option also refuses the device and every other option but `--feature` and `--baseline` (which saves the names of
the tests), and shares no stage with the sample's tests: no declarations, no outcomes to compare, no approval. It deletes the app before each test of a class that
`CAPI_UI_CLASSES` marks as a new install, which is what returns the notification permission to
undetermined.

It needs Xcode 26.6 (`DEVELOPER_DIR` as above; it stops with exit 2 under another one and never switches
by itself). **It restarts the given simulator before every xcodebuild**, and warns when that simulator
was already booted. There is no lock: nothing else may run on that simulator during a run. Before the
build it checks that every row of the app calls C and that nothing else reaches the library or the
system directly; after the build, that the app's own Mach-O files import exactly those C functions and
nothing of `IosLibrary`. A row that calls C and then reports a fixed value is left to a review.

`--capi` runs the other checks of the C ABI on one simulator (`artifact/topics/ios-c-abi/designs/2026-10-31-ios-c-abi-c-abi-design.md`,
C-6 and 6.1; part 2, TB-12): `IosLibraryCApiTests` without a sanitizer, with ASan and with TSan, each
in its own DerivedData; a build of the distributable (`build_ios_library_xcframework.sh -m IosLibrary -m
IosLibraryCApi --output-dir --build-dir --keep-project-versions`, with the version of the tree's
`Common.h`) inside the run's folder, never `dist/`; `check_ios_dist.py --dist` on it;
`check_c_abi_contract_ios.py --require-compile --require-complete --library` on the capi of each slice
(`ios-arm64` with `arm64`, the simulator with `arm64,x86_64`); and `run_ios_capi_smoke.sh --udid
--device-build` on it. Every step runs (those that need the build say "not run" when it failed), and the
summary fails the run when a step failed or did not run once. A variant of the unit tests passes only when
every test passed and none was skipped, each framework loads that variant's sanitizer runtime and no
other (`otool -L`), and neither the xcodebuild log nor the result bundle's action log has a sanitizer's
report; the three variants must run the same number of tests (a SKIP in either checker's report fails
its step too). Like `--capi-ui` it takes no other option but `--udid` (an option given with an empty value
counts; `--capi-ui` refuses those too), refuses the device and needs Xcode 26.6; it also stops while
Simulator.app or Device Hub (its name since Xcode 27) is open or `pgrep` cannot tell. The build and the smoke run in their own process group under a
one-hour limit, and the whole group is killed when it is up. It never
reaches the device: the device's ASan and smoke run only at a stage's end with the user's approval
(`agent-rules/device-testing.md`). The smoke runs with the Xcode that builds the library; its run with
26.3 (D-16) is `run_ios_capi_smoke.sh` on its own, as below. The archives use Xcode's default DerivedData,
as the build script always has.

`--capi-device` is the device's side of the same checks (stage 2 working notes, 17): it first checks with a
read-only `devicectl device info details` that `--devicectl-id` names the `--udid` device, then runs
`IosLibraryCApiTests` with ASan on the device (`-allowProvisioningUpdates`, the device's
`libclang_rt.asan_ios_dynamic` runtime, the same reading of the summary and the logs, and exactly the tests
that `--enumerate-udid`'s simulator enumerated for the approval list; a sanitizer's report is recorded by its
kinds and counts only), then the distributable built unsigned in the run's folder, the
smoke built from it signed for the device (`run_ios_capi_smoke.sh --signed-device-build`, with the team of
the C ABI's own project passed on the command line and written nowhere), installed with `devicectl device
install app` and launched with `devicectl device process launch --console`; only the app's own `SMOKE` lines
are read, and each of its 16 steps must pass exactly once. Every xcodebuild of the path runs without
`XCODE_XCCONFIG_FILE`, `TOOLCHAINS` and the `TEST_RUNNER_` variables; the hardware UDID is never printed. It takes `--udid`, `--enumerate-udid` and either `--dry-run` alone, which writes the approval list (what reaches the
device, what is signed, the two apps left installed) and never reaches the device or signs, or `--approved`
with `--devicectl-id`, which checks the list, the runner files and the tree against the commit, consumes the
approval's ID in the same ledger as the sample's device runs, and checks again before each step that reaches
the device or signs. The device's result bundles and logs stay in a temporary folder that the run removes.
Neither app is removed afterwards (that needs its own approval).

| Script | Runs |
|---|---|
| `run_android_capi_smoke.sh` | The Android C ABI smoke (`android/android_library_capi_smoke`) on one device, against a Maven repository the build wrote |
| `run_mac_capi_smoke.sh` | The macOS C ABI smoke (`mac/MacLibraryCApiSmoke`, a C and Objective-C app with no Swift). `build` (host): with the Xcode `DEVELOPER_DIR` names (26.6 and 26.3), copies the smoke and the two xcframeworks into a new `--work` folder and builds five variants ad hoc (plain, Hardened Runtime, Hardened Runtime with `disable-library-validation`, sandbox, both), and checks what each app embeds, needs and imports, its signature and its effective entitlements; runs nothing. `run` and `panel-share`: in a qualified VM only, on arm64 and under Rosetta. **Run them only in a VM that passed `test_mac.sh`'s qualification** (its identity, OS and Xcode, no shared clipboard or folder, no personal account): the smoke's own gate checks that it is a VM and that the runner says so, not which VM it is; the gate is that of the C ABI test apps' `VMGate` and more (`kern.hv_vmm_present` is 1, `hw.model` is a VirtualMac, and `NTK_HOST=vm` or the run marker of `test_mac.sh`), and `vm-check` evaluates it alone. A run's order (`plan` prints it): the gate, each variant's load and steps, and the hardened variant's refused load last (its crash opens a system report window that can take the foreground); a step that needs the foreground first waits while Problem Reporter and the like are up, and one that fails while one is up is `ENV` (exit status 4), not `FAIL`; nothing is closed or pressed. The app checks the same gate first in `main` (`VMGate.c`, a C port of the test apps' `VMGate.swift`: the smoke has no Swift) and ends with status 3 elsewhere; the runner passes it `NTK_HOST=vm`. Entitlements count only when their value is the boolean true. `interface` (host, builds only): Xcode 26.3 verifies the distributed `MacLibrary` interface and builds a Swift consumer against it |
| `run_ios_capi_smoke.sh` | The iOS C ABI smoke (`ios/IosLibraryCApiSmoke`, a C and Objective-C app with no Swift) built from the two xcframeworks of a build alone, with the Xcode `DEVELOPER_DIR` names (26.6 builds the library; 26.3 is the users' lowest). It copies the smoke and the xcframeworks into a new `--work` folder and builds there, checks what the app embeds and imports, and with `--udid` runs it on a simulator: `ntk_notification_install`, a named pasteboard written and read, a dialog shown and cancelled to its completion. `--device-build` also builds for a device, unsigned, and never installs it; `--signed-device-build` (with `NTK_SMOKE_DEVELOPMENT_TEAM`, for `test_ios.sh --capi-device` only) builds it signed, only with `--plan` and `--approved` of a consumed approval (the same gate), and never installs it either |

```bash
DEVELOPER_DIR=/Applications/Xcode26.3.app/Contents/Developer \
  scripts/ios/run_ios_capi_smoke.sh --dist /tmp/ntk-ios --work /tmp/ntk-smoke-1 --udid <simulator> --device-build
```

It does not run while Simulator.app or Device Hub is open (`agent-rules/device-testing.md`), and boots and shuts down
a simulator it found shut down.

| Script | Runs |
|---|---|
| `test_mac.sh` | The macOS unit tests and the sample's UI tests in a qualified tart VM (`--where vm` for macOS 15, `--where vm26` for macOS 26), the C ABI's tests (`--capi`, `--capi-ui`) and the 1.x to 2.0.0 update test (`--upgrade`) there too. No macOS test runs on this Mac: there is no option for it. What runs and every check of what ran is in `mac_ui_runner.py`. Every run holds the lock of the shared VMs (`ntk_vm_lock.py`; [below](#the-lock-of-the-shared-vms)) and stops at once when another run holds it |
| `baselines/test_mac.baseline.<vm\|vm26>-<os>.json` | The recorded outcome of the last full run in each environment, which `--baseline` writes (the one it replaces is copied, with its time, into that run's folder under `mac/MacLibraryExample/build/test_mac/`, which git ignores; git keeps the committed ones) |
| `baselines/test_mac.capi.names.json` | The names of the C ABI's unit tests in the last `--capi --baseline`; a later `--capi` fails when one is gone |
| `baselines/test_mac.baseline.removed.json` | The tests removed on purpose since the previous baseline (renamed, moved, or deleted with what they tested): each with its reason, its replacement and the commit that removed it. Only `--baseline` reads it, and only these tests may be missing from the new run; a listed test that is still in the tree, or any error of the file, refuses the save (`test_mac.capi-ui.baseline.removed.json` for `--capi-ui`) |

```bash
scripts/mac/test_mac.sh --where vm                               # everything in the macOS 15 VM (no approval)
scripts/mac/test_mac.sh --where vm26 --baseline                  # everything in the macOS 26 VM, saved as its baseline
scripts/mac/test_mac.sh --where vm --feature Dialog              # the unit tests and one feature's UI tests in the VM
scripts/mac/test_mac.sh --where vm --capi                        # the C ABI's tests, always all of them (--capi-ui too)
scripts/mac/test_mac.sh --where vm26 --coverage                  # which functions no unit test runs
```

The VM must pass the qualification of `artifact/topics/macos-c-abi/designs/2026-11-23-macos-c-abi-ui-test-design.md`
6.3 every time (no Apple account, `--no-clipboard`, no shared folder; macOS 15.8.3 with Xcode 26.3, or for `vm26`
macOS 26.7.5 with Xcode 26.6); the runner
never falls back to this Mac, and every command it sends checks the VM's UUID, boot time and tart arguments
again. The script's VM half (`--in-vm`) restarts itself in an empty environment and stops unless
`kern.hv_vmm_present`, `hw.model` and the qualified VM's UUID say it is that VM; never call it on this Mac.
On this Mac only the values of design 3.4 leave the run (test keys, results, the `NTK-` codes); the raw
things (the VM's facts, LaunchServices dumps) stay in a private temporary folder that is removed on every exit,
and DerivedData and the result bundles stay in the run's folder in the VM, which the end of the run removes
(`--keep-vm-run` leaves it). Every run first removes the runner's own private folders an earlier run left when
it was killed. A message that still names a place is replaced by a fixed code.
The hashes of the trusted test files are pinned in
`mac_ui_runner.py`; change them only after another model has reviewed the change.
The VM's screen must be 1024x768 at scale 1, set once per VM with `tart set <vm> --display 1024x768px` (without
`px` a VM takes the scale of the screen this Mac uses when it starts, and UI tests fail at 2). The runner checks it.
The runner does not start the VM: start it first with `tart run <vm> --no-graphics --no-clipboard` (one
VM at a time; a stopped VM can still answer `tart ip` with an old address, and the runner's ssh then times out).

On this Mac `tests/test_mac_ui_runner.py` reaches no real signal, process list, removal, LaunchServices or
ssh (it replaces them with guards that fail the test); only in the VM, `RealProcessesInTheVM` runs the
supervisor perl with its own sh and sleep children. `tests/mac_ui_runner_mutations.py` runs only in the VM:
copy the runner, its tests and fixtures, the UI test folder, the sample's sources and the project file
there and run it with `/usr/bin/python3`.

### `test_mac.sh --upgrade`

The upgrade test from the 1.14.0 sample (`MacLibrary` 1.3.0) to 2.0.0, in the macOS 15 or 26 VM only
(`artifact/topics/macos-c-abi/designs/2026-12-05-macos-c-abi-upgrade-test-design.md`, chapter 8):

```bash
scripts/mac/test_mac.sh --where vm --upgrade                     # groups A, B and C in the macOS 15 VM
scripts/mac/test_mac.sh --where vm26 --upgrade --group B         # one group (to look into it, and for the mutations)
```

It runs the seven tests of `UpgradeUITests` (six in each VM: `UC2` replies on 15, `UC2b` opens on 26), which
the normal runs leave out as `scriptOnly`. On this Mac it only reads: the tag `1.14.0` must name the fixed
commit (`#upgradeTag`), and the fixed commit's `mac/` goes to the VM by `git archive`. In the VM the 1.x
sample is built ad hoc from it, and its outer app is re-signed with an identifier-only designated requirement
(`usernoted` checks the scheduled and delivered notifications against the requirement it saved when the
1.x app registered). Each group starts from the sample's notification state removed (its settings entry,
then its rows of `usernoted`'s database while `usernoted`, `NotificationCenter` and, on 26,
`usernotificationsd` are stopped), places the 1.x app at `install/MacLibraryExample.app` in the run folder,
runs the 1.x half, replaces the app there with the run's 2.0.0 build and runs the 2.0.0 half. The 1.x half
presses `ScheduleCalendar(+1m)` in seconds 1 to 4 and prints the fire time; the 2.0.0 half gets it and
fails as `NTK-PRECONDITION:upgradeTiming` when it is too late. A failed half restarts the notification UI
before the next group; there is no retry.

It takes `--vm`, `--group` and `--keep-vm-run`, and refuses `--capi`, `--capi-ui`,
`--feature`, `--skip-unit`, `--baseline`, `--qualification` and `--name-each-test`. Its plan has
`"mode": "upgrade"`; its summary reads no baseline and needs no button coverage, but needs every record
of the design's 5.5 exactly once. The results folder also holds `upgrade.json` (the placed copy's mark,
the registered copies and the framework of each half) and, in `environment.json`, how many times the
notification UI was restarted and how many times `usernoted` re-created its database (counted from before
the clean). Every deletion from that database, the normal runs' prepare included, happens only while
`usernoted`, `NotificationCenter` and (26) `usernotificationsd` are shown stopped, and fails the step
otherwise. Every exit of a run past its clean puts the sample's notification state back before the VM's
finish; a run that was killed, or whose copies stay registered, leaves `~/ntk/state/upgrade-active` (its
run id) in the VM, and the next run's clean (of any kind) unregisters that run's copies and puts the state
back first, or stops before it changes anything. A run never removes another run's marker.

Its mutations UM-1 to UM-5 break `test_mac.sh` in a throwaway clone, never in the repository:
`python3 scripts/mac/tests/mac_ui_runner_mutations.py --apply-upgrade UM-1 --to <clone>`, then
`<clone>/scripts/mac/test_mac.sh --where vm --upgrade --group <group>` and
`python3 scripts/mac/tests/mac_ui_runner_mutations.py --judge-upgrade UM-1 --results <results.jsonl>`.

## `<os>/tests/` is not the test suite

`scripts/<os>/tests/` holds the **self-tests of the `check_` scripts** and of the
decisions of `test_feature.py`, of `test_android.sh` (`android_selection.py`), of `test_ios.sh` (`ios_ui_runner.py`,
and `ios_capi_runner.py` for `--capi`) and of `test_mac.sh` (`mac_ui_runner.py`), not tests of the product. Each case copies the files a checker reads into a temporary tree,
breaks exactly one of them there, and asserts that the matching check fails - so
a checker cannot quietly stop checking. The real tree is never touched.

```bash
./scripts/common/test_scripts.sh                # every OS and the site's tools
./scripts/common/test_scripts.sh ios mac        # some OSes
./scripts/common/test_scripts.sh website        # the tools that publish the site
python3 -m unittest discover -s scripts/mac/tests -p test_ntk_vm_lock.py    # one file
```

`test_scripts.sh` runs the files side by side, half as many as the Mac has processors (2 to 6;
`NTK_TEST_JOBS=<n>` sets another number), and prints each file's result when it ends. All of them take
about 6 minutes; the longest file alone takes about 4.

Run them one file per process, as `test_scripts.sh` does, not with one `unittest discover` over all of them:
`mac/tests/test_mac_ui_runner.py` replaces `subprocess.Popen` when it is imported (so that no self-test
reaches a VM or this Mac), and in a shared process that guard stops every other self-test that runs a
checker as a subprocess (544 failures and 4 errors in one process, 0 in separate ones, on 2026-12-12).

`test_check_android_dist.py`, `test_check_ios_dist.py` and `test_check_mac_dist.py` break copies of a
real build, so they skip without one: the iOS one reads the folder `NTK_IOS_DIST` names (a build's
`--output-dir`) or the highest `dist/<release>/ios/`, the macOS one `NTK_MAC_DIST` or the highest
`dist/<release>/mac/` with a capi, and `NTK_REQUIRE_DIST_FIXTURE=1` turns the skip into a failure.

`ios/tests/ios_ui_runner_mutations.py` is not a unit test: it breaks one decision of the iOS runner
at a time in a copy (with the copy's approval ledger moved into the copy) and checks that the
self-tests catch each one. A mutation whose text is no longer in the runner proves nothing, so
`test_ios_ui_runner_mutations.py` and `test_mac_ui_runner_mutations.py` fail when one does not find its text.

GitHub runs the self-tests of the choice of tests on every pull request (`.github/workflows/script-tests.yml`).

`test_windows.ps1`, by contrast, runs the product's own tests. The two are
unrelated despite the similar names.

## Publish and verify

| Script | Does |
|---|---|
| `verify_manual.sh [--strict] [--quiet]` | Thirteen checks over the site's source, `website/src/content/docs/` (the checks are in `verify_manual.py`; the head of that file lists them): images, unused images, sample conformance, links and anchors, artifact names (the version marks replaced from `website/release.json`, against `dist/<release>/`), prose style, source format (ids, front matter, the translation rules), translations behind English, the overview's feature lists, spec markers, the notes of the release, no new `docs/<version>` or `manual/<version>`, and READMEs that name no version of the artifacts. The version argument is gone: a frozen `manual/<version>/` is checked by the script of its tag |
| `convert_manual_images.py <os> <feature> <png>... [--replace] [--allow-16-bit]` | Puts screenshots into `website/public/images/<os>/<feature>/` as lossless WebP (`cwebp -lossless -exact -z 9 -metadata none`), decodes each again and stops unless its pixels are the PNG's; prints the tool's version, dimensions and SHA-256 for the commit or pull request. A 16-bit PNG stops unless `--allow-16-bit` keeps the high byte; palette, grey and interlaced PNGs stop. Needs `cwebp` and `dwebp` |
| `translation_status.py [--json <file>] [--diff <page>]` | The state of the ja and ko pages: each section ok, stale or missing against the English hash it records; stops on a translation that cannot be right (no `src`, an id English lacks, an ok section whose shape differs). `--diff ja/guide/ios/clipboard.md` shows what changed in English since each stale part was translated, and the hash to write once the translation follows it. `npm run build` writes `--json` for the site's notes |

The built site is checked in `website/` with `npm run check` (Node; `scripts/check_site.py` there): the
expected pages, links, anchors, ids, the heading ids against the source, and no version mark left.

The site is published by GitHub Actions, following `agent-rules/workflows/publish-site/workflow.md`. The tools live
with the site, in `website/scripts/`, and each begins with what it does and stops on:

| Script in `website/scripts/` | Does |
|---|---|
| `site_release.py plan \| publish \| rehearse` | Says whether a docs tag may be built, and whether its API reference is made or taken from an earlier revision; checks what was built and attaches it to the tag's release (`.github/workflows/site-build.yml`) |
| `set_release.py <version>` | Moves `website/release.json` to a version, reading each OS's library version from the names in `dist/<version>/`. Stops when an OS is missing or its artifacts disagree |
| `build_api.py make --version <version> --out <folder> [--only <path>] [--any-tools]` | Makes the API references of `api-roots.json` (Dokka, DocC, Doxygen) with the tools of `api-tools.json`, and stops unless each is whole (`api_checks.py`: against the symbol graphs and the sources). Needs a Mac with Xcode, Graphviz and Doxygen; `get-doxygen --into <folder>` fetches the pinned Doxygen. `--only` and `--any-tools` are for looking at one tree: what they make cannot be published |
| `assemble_version.py` | Puts the built pages, the API references (from `build_api.py`, or from the version's earlier revision) and the records together into one archive, and the DocC archives into another |
| `site_manifest.py check \| add <docs tag>` | Checks `website/versions.json`, the list of published versions; adds or replaces a row from the release itself |
| `deploy_site.py gather \| confirm` | Gathers the listed versions into one site and says what changes (`.github/workflows/site-deploy.yml`) |
| `check_live.py [--base <address>]` | Reads the published site and checks that it opens |
| `check_site.py [--assembled]`, `test_check_site.py` | The check of the built pages, and its self-test on copies of a real build |

Their self-tests are `./scripts/common/test_scripts.sh website`. They use a fake `gh` (`tests/fake_gh.py`) and never
reach GitHub.

The sample conformance check of `verify_manual.sh` compares code examples against the sample app,
which is Swift (iOS, macOS), Kotlin (Android) or C++ (Windows), so the C examples
are outside it.
`check_manual_c_examples_<os>.py` is what covers those; the compile check needs
Visual Studio (Windows), the NDK's clang (Android) or Xcode's clang (iOS, macOS) and
reports SKIP without it, unless `--require-compile` is given.

The workflows that call these are `write-manual/`, `verify-manual/`, `release/` and `publish-site/` in
`agent-rules/workflows/`. `website/api-known-gaps-*.txt` list what the headers of a tree leave undocumented: a gap that
is not in it stops `build_api.py`, and so does a line whose gap is gone.

## The recovery partition of a VM

`mac/move_vm_recovery_partition.py --vm <name> [--write]` moves the recovery partition of a stopped VM to the end of its
disk, so that the macOS partition can grow before an update. Without `--write` it only reads. When it is needed, and how
a VM is made from nothing: `agent-rules/test-environment.md`.

## The lock of the shared VMs

The two tart VMs (`ntk-macos-15-new`, `ntk-macos-26-7`) are driven by this repository
(`test_mac.sh`) and by unity-native-plugin (`verify_unity_mac.sh`). A run logs in with
`tart ip`, stops the VM's `xcodebuild` with `pkill -x` and clears other apps'
notification records, so two runs at once break each other. Whoever starts, boots,
logs into or stops one of the VMs holds one lock for the whole time.

| Item | Rule |
|---|---|
| Name and place | `~/.tart/ntk-vm.lock`, `~` the account's home (`pwd`), not `$HOME`. Created `0600` (its folder `0700`) by the first holder. |
| The lock | `flock(2)` `LOCK_EX \| LOCK_NB` on that file, held by one process for as long as the run uses a VM. macOS has no `flock(1)`: Python's `fcntl.flock` and Perl's `flock` are `flock(2)`. |
| Contents | One JSON object and a newline, written by the holder after it got the lock: `{"pid": 123, "repo": "native-toolkit", "runId": "20261201T140000Z-a1b2c3", "started": "2026-12-01T14:00:00Z", "version": 1}`. `repo` is a name (`[A-Za-z0-9._-]{1,64}`), never a path; `runId` is `[A-Za-z0-9._:-]{1,80}`; `started` is UTC. The holder empties the file when it lets go. |
| Who holds it | Only the flock decides. The contents say who holds it, for the message of the one refused; they are never read to decide. |
| A stale holder | None can exist: the kernel releases a flock when the process holding it ends in any way (exit, a signal, `kill -9`). Contents left by a holder killed with `-9` mean nothing, and the next holder overwrites them. |
| Refused | Do not start, boot, log into or stop a VM. Show the holder (the contents) and stop. |
| How long | From before the first `tart` or `ssh` to after the VM's finish (`--capi`, `--capi-ui`, the unit and UI runs, the baseline, and this Mac's runs, which enumerate in the macOS 15 VM). Let go on every exit (an EXIT trap). |

`ntk_vm_lock.py` (Python 3, standard library only; copy it as it is) holds it for a shell:

```bash
answer="${PRIVATE}/vm-lock.answer"; stop="${PRIVATE}/vm-lock.stop"
python3 -I -B ntk_vm_lock.py hold --repo unity-native-plugin --run-id "${RUN_ID}" --pid "$$" \
  --answer "${answer}" --stop "${stop}" &
lock_pid=$!
trap ': > "${stop}"; wait "${lock_pid}" 2>/dev/null || true' EXIT   # let go after the VM's finish
until [[ -s "${answer}" ]]; do sleep 0.2; done                     # with a timeout in real use
[[ "$(cat "${answer}")" == held ]] || { wait "${lock_pid}" || true; echo "the VMs are in use" >&2; exit 1; }
# ... start, boot, log into and stop the VMs ...
```

- `hold` writes `held` to the answer file (whole, by a rename) once it has the lock, or
  `busy` with the holder on stderr and exits 75 at once. Held, it lets go when the stop file
  exists, when the process `--pid` is gone or its own parent changes (the shell was killed
  without its trap), or on TERM, INT or HUP.
- `status` prints `free` (exit 0) or the holder's contents (exit 75).
- From Python: `with ntk_vm_lock.held("unity-native-plugin", run_id): ...` raises
  `ntk_vm_lock.Busy` (its `.owner` is the contents) when another holds it.
- Without Python, Perl's `flock($fh, LOCK_EX | LOCK_NB)` on the same file, kept open by a
  process for the whole run, is the same lock; it must write the same contents.

`--lock <file>` names another file, for self-tests only (`mac/tests/test_ntk_vm_lock.py`).

## Other entries

- `windows/nuget/` - the two NuGet package templates (`NativeToolkit`, `NativeToolkitCApi`) that `build_windows_library_dll.ps1 -Package` fills in. `windows/nuget/nuget.exe` is local tooling and is not committed.
- `<os>/baselines/` - the recorded outcomes of the last full runs, which each test script's `--baseline` (`-Baseline`) rewrites.
- `__pycache__/` - Python bytecode; ignored by git.

## Why one folder per OS

The folder had grown to 64 files next to each other (2026-12-12), and the work goes one OS at a time, as
`artifact/<os>/` does. The names keep their OS so that the Python modules of two OSes never share a name in
one process, and so that a record that names only the file still finds it.
