<#
.SYNOPSIS
  Runs every automated Windows test: the library unit tests and the UI tests
  of the sample app.

.DESCRIPTION
  1. Builds WindowsLibrary.sln and runs the unit tests (WindowsLibraryTest and
     WindowsLibraryCApiTest) with vstest.console.exe, then the C ABI smoke
     executables (WindowsLibraryCApiSmoke, C and C++) against the real DLL.
     The smoke run writes the clipboard, as the UI tests do.
  2. Builds WindowsLibraryExample and registers its AppX layout, so the UI
     tests always run against the build just made (a plain MSBuild does not
     update the registered layout; this does what Visual Studio's Deploy does).
  3. Runs WindowsLibraryExampleUITest.
  4. Checks that the Windows settings the UI tests changed were put back.
  5. Prints the counts and failures, and compares every test's outcome with
     the saved baseline (scripts/windows/baselines/test_windows.baseline.json).

  The UI tests drive the real desktop: do not use the PC while they run, and
  do not lock the screen. The script keeps the display awake while it runs.
  The computer use procedures (windows/WindowsLibraryExampleUITest/ComputerUse)
  are run afterwards from the Claude desktop app.

  See artifact/topics/windows-architecture/designs/2026-09-19-windows-architecture-ui-test-design.md (8).

.PARAMETER IncludeDestructive
  Also runs ClipboardHistoryDestructive, which deletes every unpinned item in
  the user's clipboard history. That cannot be undone.

.PARAMETER Baseline
  Saves this run's outcomes as the new baseline. Only allowed without -Filter,
  -Feature and -SkipUnitTests, and only when nothing failed.

.PARAMETER Feature
  Clipboard, Dialog or Notification, or several with commas: every unit test
  and the smoke executables, and the UI tests without the classes that are only
  another feature's. A class whose name carries no feature always runs. A test
  of the baseline that should have run and did not fails the run, and so does
  one of another feature that the sources no longer have. The names are those of
  scripts/common/test_features.json, and scripts/common/test_feature.py calls
  this. Quote several names in a PowerShell window ("Dialog,Clipboard"). Not
  with -Filter or -SkipUnitTests.

.PARAMETER Filter
  dotnet test filter for the UI tests (for example "TestCategory=Dialog").

.PARAMETER SkipUnitTests
  Skips step 1.

.EXAMPLE
  powershell -File scripts\windows\test_windows.ps1

.EXAMPLE
  powershell -File scripts\windows\test_windows.ps1 -Feature Dialog

.EXAMPLE
  powershell -File scripts\windows\test_windows.ps1 -Filter "TestCategory=Notification"

.EXAMPLE
  powershell -File scripts\windows\test_windows.ps1 -IncludeDestructive -Baseline
#>
[CmdletBinding()]
param(
    [switch]$IncludeDestructive,
    [switch]$Baseline,
    [string]$Filter = '',
    [string]$Feature = '',
    [switch]$SkipUnitTests
)

$ErrorActionPreference = 'Stop'

$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$WindowsDir = Join-Path $RepoRoot 'windows'
$LibrarySln = Join-Path $WindowsDir 'WindowsLibrary\WindowsLibrary.sln'
$ExampleSln = Join-Path $WindowsDir 'WindowsLibraryExample\WindowsLibraryExample.sln'
$UiTestProject = Join-Path $WindowsDir 'WindowsLibraryExampleUITest\WindowsLibraryExampleUITest.csproj'
$BaselinePath = Join-Path $PSScriptRoot 'baselines\test_windows.baseline.json'
$SettingsRecord = Join-Path ([IO.Path]::GetTempPath()) 'ntk-uitest-os-settings.json'
$FeatureTable = Join-Path $RepoRoot 'scripts\common\test_features.json'
$PackageName = '52870e33-d98c-4b7c-be95-bf290f9eff7b'
$UnitTestConfiguration = 'Debug'
$ExampleConfiguration = 'Release'
$Platform = 'x64'

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

function Write-Step([string]$prefix, [string]$message) {
    Write-Host "[$prefix] $message"
}

function Fail([string]$message) {
    Write-Host "[error] $message" -ForegroundColor Red
    exit 1
}

function Find-VsTool([string]$pattern, [string]$what) {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
    if (-not (Test-Path $vswhere)) {
        Fail "vswhere not found. Install Visual Studio (Build Tools or Community)."
    }
    $found = & $vswhere -latest -products * -find $pattern | Select-Object -First 1
    if ([string]::IsNullOrEmpty($found) -or -not (Test-Path $found)) {
        Fail "$what not found via vswhere."
    }
    return $found
}

# $target is a project of the solution to build with its references, or
# 'Build' for the whole solution.
function Invoke-MSBuild([string]$solution, [string]$configuration, [string]$target = 'Build') {
    Write-Step 'build' "$(Split-Path -Leaf $solution) $target ($configuration|$Platform)"
    & $script:MSBuild $solution "/t:$target" /m /nologo /v:minimal "/p:Configuration=$configuration" "/p:Platform=$Platform"
    if ($LASTEXITCODE -ne 0) {
        Fail "MSBuild failed for $solution (exit code $LASTEXITCODE)."
    }
}

Add-Type -Namespace NtkTestWindows -Name Native -MemberDefinition @'
[DllImport("kernel32.dll")]
public static extern uint SetThreadExecutionState(uint flags);

[DllImport("user32.dll", SetLastError = true)]
public static extern System.IntPtr OpenInputDesktop(uint flags, bool inherit, uint access);

[DllImport("user32.dll")]
public static extern bool CloseDesktop(System.IntPtr desktop);

[DllImport("user32.dll", CharSet = CharSet.Unicode)]
public static extern bool GetUserObjectInformation(System.IntPtr obj, int index, System.Text.StringBuilder info, int length, out int needed);
'@

# True when the input desktop is the user's desktop. While the screen is
# locked it is the Winlogon desktop, or it cannot be opened at all.
function Test-DesktopUnlocked {
    $desktop = [NtkTestWindows.Native]::OpenInputDesktop(0, $false, 0x0001) # DESKTOP_READOBJECTS
    if ($desktop -eq [IntPtr]::Zero) {
        return $false
    }
    try {
        $name = New-Object System.Text.StringBuilder 256
        $needed = 0
        [void][NtkTestWindows.Native]::GetUserObjectInformation($desktop, 2, $name, 512, [ref]$needed) # UOI_NAME
        return $name.ToString() -eq 'Default'
    } finally {
        [void][NtkTestWindows.Native]::CloseDesktop($desktop)
    }
}

# ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED. Built from a string:
# PowerShell 5.1 reads the literal 0x80000003 as a negative Int32.
$KeepAwake = [Convert]::ToUInt32('80000003', 16)
$ReleaseAwake = [Convert]::ToUInt32('80000000', 16) # ES_CONTINUOUS alone

function Deploy-Example {
    $out = Join-Path $WindowsDir "WindowsLibraryExample\$Platform\$ExampleConfiguration\WindowsLibraryExample"
    $recipePath = Join-Path $out 'WindowsLibraryExample.build.appxrecipe'
    $layout = Join-Path $out 'AppX'
    if (-not (Test-Path $recipePath)) {
        Fail "No recipe at $recipePath after the build."
    }

    # Copy every file the recipe lists into the AppX layout, as Visual Studio's
    # Deploy does. Compiled XAML is inside resources.pri, which is listed.
    [xml]$recipe = Get-Content -LiteralPath $recipePath -Raw
    $items = $recipe.SelectNodes("//*[local-name()='AppxPackagedFile' or local-name()='AppXManifest']")
    $copied = 0
    foreach ($item in $items) {
        $source = (Resolve-Path -LiteralPath $item.GetAttribute('Include')).Path
        $target = Join-Path $layout $item.PackagePath
        if ([string]::Equals($source, $target, [StringComparison]::OrdinalIgnoreCase)) {
            continue # already produced inside the layout
        }
        New-Item -ItemType Directory -Force -Path (Split-Path $target) | Out-Null
        Copy-Item -LiteralPath $source -Destination $target -Force
        $copied++
    }

    Add-AppxPackage -Register (Join-Path $layout 'AppxManifest.xml') -ForceApplicationShutdown
    $package = Get-AppxPackage -Name $PackageName | Select-Object -First 1
    if ($null -eq $package -or -not [string]::Equals($package.InstallLocation, $layout, [StringComparison]::OrdinalIgnoreCase)) {
        Fail "The sample is not registered from $layout."
    }
    Write-Step 'deploy' "Registered $($package.PackageFamilyName) ($copied of $($items.Count) recipe items copied)"
}

# Reads a TRX file into "Class.Method" -> outcome.
function Read-Trx([string]$path) {
    [xml]$trx = Get-Content -LiteralPath $path -Raw
    $classes = @{}
    foreach ($test in $trx.SelectNodes("//*[local-name()='UnitTest']")) {
        $method = $test.SelectSingleNode("*[local-name()='TestMethod']")
        $classes[$test.GetAttribute('id')] = $method.GetAttribute('className')
    }
    $outcomes = [ordered]@{}
    foreach ($result in $trx.SelectNodes("//*[local-name()='UnitTestResult']")) {
        $class = $classes[$result.GetAttribute('testId')]
        $short = if ($class) { ($class -split '[.,]')[-1].Trim() } else { '' }
        $name = if ($short) { "$short.$($result.GetAttribute('testName'))" } else { $result.GetAttribute('testName') }
        $outcomes[$name] = $result.GetAttribute('outcome')
    }
    return $outcomes
}

function Find-Trx([string]$directory) {
    $file = Get-ChildItem -LiteralPath $directory -Filter '*.trx' -Recurse -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($null -eq $file) {
        Fail "No test results (.trx) under $directory."
    }
    return $file.FullName
}

# The features whose UI test classes a run of $wanted leaves out: every feature
# of the table but those. A wrong name stops the run. A class belongs to the
# feature its name contains; scripts/windows/tests/test_test_windows.py checks
# that for the classes there are, this gives what scripts/common/feature_names.py
# gives.
function Get-OtherFeatures([string]$wanted) {
    $table = Get-Content -LiteralPath $FeatureTable -Raw -Encoding UTF8 | ConvertFrom-Json
    $all = @($table.features)
    $chosen = @($wanted -split ',')
    foreach ($name in $chosen) {
        if ($all -cnotcontains $name) {
            Fail "-Feature takes $($all -join ', '), separated by commas; not '$name'."
        }
    }
    return @($all | Where-Object { $chosen -cnotcontains $_ })
}

# The tests of the UI test project as "Class.Method", from its sources: a
# baseline test that is not among them was removed or renamed.
# scripts/windows/tests/test_test_windows.py holds the same expressions against
# the baseline.
function Get-UiTestsOfSources {
    $tests = New-Object 'System.Collections.Generic.HashSet[string]'
    $folder = Split-Path $UiTestProject
    foreach ($file in Get-ChildItem -LiteralPath $folder -Filter '*.cs' -Recurse) {
        if ($file.FullName.Substring($folder.Length) -match '^\\(bin|obj)\\') { continue }
        $text = [IO.File]::ReadAllText($file.FullName)
        $classes = @([regex]::Matches($text, '(?m)^\s*(?:(?:public|internal|sealed|abstract|partial|static) )*class (\w+)'))
        foreach ($mark in [regex]::Matches($text, '(?m)^\s*\[(?:Data)?TestMethod\b[^{;]*?\b(?:void|Task) (\w+)\(')) {
            $class = @($classes | Where-Object { $_.Index -lt $mark.Index })[-1]
            [void]$tests.Add("$($class.Groups[1].Value).$($mark.Groups[1].Value)")
        }
    }
    return ,$tests
}

# Whether the UI test "Class.Method" is of one of $others.
function Test-OfFeatures([string]$test, $others) {
    $class = ($test -split '\.')[0]
    foreach ($other in $others) {
        if ($class.IndexOf($other, [StringComparison]::Ordinal) -ge 0) { return $true }
    }
    return $false
}

function Write-Summary([string]$suite, $outcomes) {
    $groups = $outcomes.Values | Group-Object | Sort-Object Name
    $counts = ($groups | ForEach-Object { "$($_.Name) $($_.Count)" }) -join ', '
    Write-Step $suite "$($outcomes.Count) tests: $counts"
    foreach ($key in $outcomes.Keys) {
        if ($outcomes[$key] -eq 'Failed') {
            Write-Host "  FAILED $key" -ForegroundColor Red
        }
    }
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if ($Baseline -and ($Filter -or $Feature -or $SkipUnitTests)) {
    Fail "-Baseline needs a full run: do not combine it with -Filter, -Feature or -SkipUnitTests."
}
$others = @()
if ($PSBoundParameters.ContainsKey('Feature')) {
    if ($Filter -or $SkipUnitTests) {
        Fail "-Feature takes neither -Filter nor -SkipUnitTests."
    }
    $others = @(Get-OtherFeatures $Feature)
    $Filter = ($others | ForEach-Object { "ClassName!~$_" }) -join '&'
    if (-not (Test-Path $BaselinePath)) {
        Fail "-Feature needs the baseline ($BaselinePath): without it a test that did not run would not be seen."
    }
}

if (-not (Test-DesktopUnlocked)) {
    Fail "The screen is locked. Unlock it and run again: the UI tests need the desktop."
}

if (Test-Path $SettingsRecord) {
    Write-Step 'settings' "An earlier run left Windows settings changed ($SettingsRecord). The UI tests put them back first."
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$ResultsDir = Join-Path $WindowsDir "WindowsLibraryExampleUITest\TestResults\test_windows\$stamp"
New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null

$MSBuild = Find-VsTool 'MSBuild\**\Bin\MSBuild.exe' 'MSBuild'
$started = Get-Date
$results = [ordered]@{}

[void][NtkTestWindows.Native]::SetThreadExecutionState($KeepAwake)
try {
    # 1. Unit tests
    if (-not $SkipUnitTests) {
        Invoke-MSBuild $LibrarySln $UnitTestConfiguration
        $vstest = Find-VsTool '**\TestPlatform\vstest.console.exe' 'vstest.console.exe'
        # The core's tests and the C ABI's, in one run so that they share one
        # result file (the test class names do not overlap).
        $unitDlls = @('WindowsLibraryTest.dll', 'WindowsLibraryCApiTest.dll') | ForEach-Object {
            Join-Path $WindowsDir "WindowsLibrary\$Platform\$UnitTestConfiguration\$_"
        }
        foreach ($unitDll in $unitDlls) {
            if (-not (Test-Path $unitDll)) {
                Fail "Unit test DLL not found at $unitDll."
            }
        }
        $unitResults = Join-Path $ResultsDir 'unit'
        Write-Step 'unit' "vstest.console $($unitDlls -join ' ')"
        & $vstest @unitDlls '/Logger:trx' "/ResultsDirectory:$unitResults" | Out-Host
        $unit = Read-Trx (Find-Trx $unitResults)
        foreach ($key in $unit.Keys) { $results["unit/$key"] = $unit[$key] }
        Write-Summary 'unit' $unit

        # The C ABI through its real DLL, from C and from C++ (CT-21). Exit
        # code 0 is a pass; 2 would be a skipped round trip, which
        # --overwrite-clipboard rules out.
        $smoke = [ordered]@{}
        foreach ($name in @('WindowsLibraryCApiSmoke', 'WindowsLibraryCApiSmokeCpp')) {
            $exe = Join-Path $WindowsDir "WindowsLibrary\$Platform\$UnitTestConfiguration\$name.exe"
            if (-not (Test-Path $exe)) {
                Fail "Smoke executable not found at $exe."
            }
            Write-Step 'smoke' "$name --overwrite-clipboard"
            & $exe '--overwrite-clipboard' | Out-Host
            $smoke[$name] = if ($LASTEXITCODE -eq 0) { 'Passed' } else { 'Failed' }
        }
        foreach ($key in $smoke.Keys) { $results["smoke/$key"] = $smoke[$key] }
        Write-Summary 'smoke' $smoke
    }

    # 2. Sample app. Only the sample and what it references, not the whole
    # solution: the sample links the core alone, and building the rest adds
    # nothing the UI tests use.
    Invoke-MSBuild $ExampleSln $ExampleConfiguration 'WindowsLibraryExample'
    Deploy-Example

    # 3. UI tests
    if (-not (Test-DesktopUnlocked)) {
        Fail "The screen got locked during the build. Unlock it and run again."
    }
    $previousOptIn = $env:NTK_UITEST_DESTRUCTIVE
    $env:NTK_UITEST_DESTRUCTIVE = if ($IncludeDestructive) { '1' } else { '' }
    try {
        $uiResults = Join-Path $ResultsDir 'ui'
        $dotnetArgs = @('test', $UiTestProject, '--nologo', '--logger', 'trx', '--results-directory', $uiResults)
        if ($Filter) { $dotnetArgs += @('--filter', $Filter) }
        $described = 'dotnet test'
        if ($Filter) { $described += " --filter '$Filter'" }
        if ($IncludeDestructive) { $described += ' (destructive included)' }
        Write-Step 'ui' $described
        & dotnet @dotnetArgs | Out-Host
    } finally {
        $env:NTK_UITEST_DESTRUCTIVE = $previousOptIn
    }
    $ui = Read-Trx (Find-Trx $uiResults)
    foreach ($key in $ui.Keys) { $results["ui/$key"] = $ui[$key] }
    Write-Summary 'ui' $ui
} finally {
    [void][NtkTestWindows.Native]::SetThreadExecutionState($ReleaseAwake)
}

# 4. Windows settings
$settingsOk = -not (Test-Path $SettingsRecord)
if ($settingsOk) {
    Write-Step 'settings' 'All changed Windows settings were put back.'
} else {
    Write-Host "[settings] Windows settings are still changed; see $SettingsRecord. The next run puts them back, or follows its instructions." -ForegroundColor Red
}

# 5. Summary and baseline
# Timeout, Aborted, Error and the like are failures too; NotExecuted is a skip.
$failed = @($results.Keys | Where-Object { $results[$_] -ne 'Passed' -and $results[$_] -ne 'NotExecuted' })
$elapsed = (Get-Date) - $started
Write-Step 'done' ("{0} tests, {1} failed, {2:mm\:ss} elapsed. Results: {3}" -f $results.Count, $failed.Count, $elapsed, $ResultsDir)

$differences = @()
$missing = @()
if (Test-Path $BaselinePath) {
    $saved = Get-Content -LiteralPath $BaselinePath -Raw | ConvertFrom-Json
    $expected = @{}
    foreach ($p in $saved.outcomes.PSObject.Properties) { $expected[$p.Name] = $p.Value }
    foreach ($key in $results.Keys) {
        if (-not $expected.ContainsKey($key)) {
            $differences += "  new       $key ($($results[$key]))"
        } elseif ($expected[$key] -ne $results[$key]) {
            $differences += "  changed   $key ($($expected[$key]) -> $($results[$key]))"
            # The destructive tests skip on purpose without -IncludeDestructive.
            $optedOut = $key.StartsWith('ui/ClipboardHistoryDestructive') -and -not $IncludeDestructive
            if ($expected[$key] -eq 'Passed' -and $results[$key] -eq 'NotExecuted' -and -not $optedOut) {
                $missing += $key
            }
        }
    }
    if ($Feature -or (-not $Filter -and -not $SkipUnitTests)) {
        $there = Get-UiTestsOfSources
        foreach ($key in $expected.Keys) {
            if ($results.Contains($key)) { continue }
            if ($key.StartsWith('ui/') -and (Test-OfFeatures $key.Substring(3) $others)) {
                if ($there.Contains([regex]::Match($key.Substring(3), '^\w+\.\w+').Value)) { continue }
            }
            $differences += "  missing   $key (was $($expected[$key]))"
            $missing += $key
        }
    }
    if ($differences.Count -eq 0) {
        Write-Step 'baseline' "Same outcomes as the baseline of $($saved.recordedAt)."
    } else {
        Write-Host "[baseline] Differences from the baseline of $($saved.recordedAt):" -ForegroundColor Yellow
        $differences | ForEach-Object { Write-Host $_ -ForegroundColor Yellow }
    }
} else {
    Write-Step 'baseline' "No baseline yet ($BaselinePath). Save one with -Baseline."
}

if ($Baseline) {
    if ($failed.Count -gt 0 -or -not $settingsOk) {
        Fail 'Not saving a baseline from a run with failures or changed settings.'
    }
    $record = [ordered]@{
        recordedAt = (Get-Date -Format 'yyyy-MM-dd HH:mm')
        commit = (& git -C $RepoRoot rev-parse --short HEAD)
        includeDestructive = [bool]$IncludeDestructive
        outcomes = $results
    }
    # UTF-8 without BOM, so that git and other tools read it as plain text.
    [IO.File]::WriteAllText($BaselinePath, ($record | ConvertTo-Json -Depth 3), (New-Object System.Text.UTF8Encoding $false))
    Write-Step 'baseline' "Saved $($results.Count) outcomes to $BaselinePath."
}

# What this run left out; scripts/common/test_feature.py repeats these lines.
if ($Feature) {
    $left = @($expected.Keys | Where-Object { $_.StartsWith('ui/') -and (Test-OfFeatures $_.Substring(3) $others) })
    Write-Host "[not run] $($left.Count) UI tests of the other features ($($others -join ', '))"
    foreach ($name in ($Feature -split ',')) {
        if (@($expected.Keys | Where-Object { $_.StartsWith('ui/') -and (Test-OfFeatures $_.Substring(3) @($name)) }).Count -eq 0) {
            Write-Host "[not run] $name has no UI test on Windows"
        }
    }
}
foreach ($key in $results.Keys) {
    if ($results[$key] -ne 'Passed' -and $results[$key] -ne 'Failed') {
        Write-Host "[not run] ${key}: $($results[$key])"
    }
}
# A run that saves the baseline may leave tests out on purpose: the list above
# says which, and the saved file shows them in git.
if ($missing.Count -gt 0 -and -not $Baseline) {
    Write-Host "[baseline] FAILED: $($missing.Count) test(s) of the baseline did not run." -ForegroundColor Red
}
$noBaseline = -not $Baseline -and -not $Filter -and -not $SkipUnitTests -and -not (Test-Path $BaselinePath)
if ($noBaseline) {
    Write-Host '[baseline] FAILED: there is no baseline, so a test that did not run would not be seen.' -ForegroundColor Red
}

if ($failed.Count -gt 0 -or ($missing.Count -gt 0 -and -not $Baseline) -or $noBaseline -or -not $settingsOk) {
    exit 1
}
exit 0
