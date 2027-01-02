<#
.SYNOPSIS
  Check that the two NuGet packages can be taken into an app, built and run.

.DESCRIPTION
  Installs each package into its app of windows/WindowsLibraryPackageConsumer
  the way Visual Studio does, builds the app in Debug and in Release, and runs
  it: a C++ app for NativeToolkit and a C app for NativeToolkit.CApi.

  The packages are built with the toolset v143. -Toolset builds the apps with a
  newer one, which Microsoft supports for a library that was built with an older
  one and which nothing else here checks.

  The Windows App Runtime 2 has to be installed.

.PARAMETER Packages
  The folder with the .nupkg files, as scripts/windows/build_windows_library_dll.ps1
  -Package writes them.

.PARAMETER Toolset
  The platform toolset of the apps (default: v143).

.PARAMETER Nuget
  Path to nuget.exe (default: from PATH, then scripts/windows/nuget/nuget.exe).

.PARAMETER OverwriteClipboard
  Also check what writes to the clipboard. What it held is lost. Without this
  the apps leave that part out.

.EXAMPLE
  ./scripts/windows/check_windows_packages.ps1 -Packages dist\1.15.0\windows

.EXAMPLE
  ./scripts/windows/check_windows_packages.ps1 -Packages out -Toolset v145 -OverwriteClipboard
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Packages,
    [string]$Toolset = 'v143',
    [string]$Nuget = '',
    [switch]$OverwriteClipboard
)

$ErrorActionPreference = 'Stop'

$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Consumer = Join-Path $RepoRoot 'windows\WindowsLibraryPackageConsumer'
$Apps = [ordered]@{ 'NativeToolkit' = 'PackageConsumerCpp'; 'NativeToolkit.CApi' = 'PackageConsumerC' }

function Fail([string]$message) {
    Write-Host "[error] $message" -ForegroundColor Red
    exit 1
}

# The version the package says it has: the file name is that of dist/.
function Read-Nuspec([string]$nupkg) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($nupkg)
    try {
        $entry = @($zip.Entries | Where-Object { $_.FullName -notmatch '/' -and $_.FullName -like '*.nuspec' })[0]
        $reader = New-Object IO.StreamReader $entry.Open()
        return ([xml]$reader.ReadToEnd()).package.metadata
    } finally {
        $zip.Dispose()
    }
}

# What Visual Studio adds to a C++ project for the packages in $folder: the file
# named after the package, of build\native when there is one and else of build.
function Write-Imports([string]$folder, [string]$extension) {
    $imports = foreach ($package in Get-ChildItem -LiteralPath $folder -Directory | Sort-Object Name) {
        foreach ($place in 'build\native', 'build') {
            if (Test-Path (Join-Path $package.FullName $place)) {
                $file = Join-Path $package.FullName "$place\$($package.Name).$extension"
                if (Test-Path $file) { "  <Import Project=`"$([Security.SecurityElement]::Escape($file))`" />" }
                break
            }
        }
    }
    if (-not $imports) { Fail "No .$extension in the packages of $folder." }
    $lines = @('<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003">') + $imports + '</Project>'
    [IO.File]::WriteAllLines((Join-Path $folder "imports.$extension"), $lines)
}

$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path $vswhere)) { Fail 'vswhere not found. Install Visual Studio (Build Tools or Community).' }
$msbuild = & $vswhere -latest -products * -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | Select-Object -First 1
if (-not $msbuild) { Fail 'MSBuild not found via vswhere.' }
if (-not $Nuget) {
    $command = Get-Command nuget.exe -ErrorAction SilentlyContinue
    $Nuget = if ($command) { $command.Source } else { Join-Path $PSScriptRoot 'nuget\nuget.exe' }
}
if (-not (Test-Path $Nuget)) { Fail "nuget.exe not found at $Nuget." }

# A feed of a folder finds a package by its file name, <id>.<version>.nupkg.
$feed = Join-Path $Consumer 'feed'
foreach ($folder in $feed, (Join-Path $Consumer 'packages'), (Join-Path $Consumer 'x64')) {
    if (Test-Path $folder) { Remove-Item -Recurse -Force $folder }
}
New-Item -ItemType Directory -Force -Path $feed | Out-Null
$versions = @{}
foreach ($file in Get-ChildItem -LiteralPath $Packages -Filter '*.nupkg' -File) {
    $nuspec = Read-Nuspec $file.FullName
    if ($versions.ContainsKey($nuspec.id)) { Fail "More than one package $($nuspec.id) in $Packages." }
    $versions[$nuspec.id] = $nuspec.version
    Copy-Item -LiteralPath $file.FullName -Destination (Join-Path $feed "$($nuspec.id).$($nuspec.version).nupkg")
}

# In @(): an if gives back one string, and splatting a string passes its letters.
$arguments = @(if ($OverwriteClipboard) { '--overwrite-clipboard' })
$failed = 0
foreach ($id in $Apps.Keys) {
    $app = $Apps[$id]
    if (-not $versions.ContainsKey($id)) { Fail "No package $id in $Packages." }
    $installed = Join-Path $Consumer "packages\$id"
    # Not through the cache of the user: it may hold another build of the same version.
    & $Nuget install $id -Version $versions[$id] -OutputDirectory $installed -ExcludeVersion -DirectDownload -NoHttpCache `
        -ConfigFile (Join-Path $Consumer 'nuget.config') -NonInteractive -Verbosity quiet | Out-Host
    if ($LASTEXITCODE -ne 0) { Fail "nuget install $id failed (exit code $LASTEXITCODE)." }
    Write-Imports $installed 'props'
    Write-Imports $installed 'targets'

    $project = Join-Path $Consumer "$app.vcxproj"
    foreach ($configuration in 'Debug', 'Release') {
        $properties = @("/p:Configuration=$configuration", '/p:Platform=x64', "/p:ConsumerToolset=$Toolset")
        $msvc = "$(& $msbuild $project /nologo @properties '-getProperty:VCToolsVersion')".Trim()
        Write-Host "[build] $app with $id $($versions[$id]) ($configuration, $Toolset, MSVC $msvc)"
        & $msbuild $project /nologo /v:minimal @properties | Out-Host
        if ($LASTEXITCODE -ne 0) {
            Write-Host "FAILED  $app $configuration does not build" -ForegroundColor Red
            $failed++
            continue
        }
        & (Join-Path $Consumer "x64\$configuration\$app\$app.exe") @arguments | Out-Host
        # 2: what writes to the clipboard was left out, as asked.
        $passed = $LASTEXITCODE -eq 0 -or ($LASTEXITCODE -eq 2 -and -not $OverwriteClipboard)
        if (-not $passed) {
            Write-Host "FAILED  $app $configuration ended with $LASTEXITCODE" -ForegroundColor Red
            $failed++
        }
    }
}
if ($failed -gt 0) { Fail "$failed of $($Apps.Count * 2) apps failed." }
Write-Host "[done] The $($Apps.Count * 2) apps were built with $Toolset and ran."
