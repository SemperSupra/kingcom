param([ValidateSet('x64','arm64')][string]$Target)
$ErrorActionPreference='Stop'
$vswhere=Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs=& $vswhere -latest -products '*' -property installationPath
if (-not $vs) { throw 'Visual Studio unavailable' }
$dev=Join-Path $vs 'Common7\Tools\VsDevCmd.bat'
$source=Join-Path (Get-Location) 'dictionary-smoke\dictionary.c'
$exe=Join-Path $env:RUNNER_TEMP 'dictionary.exe'
$negative=Join-Path $env:RUNNER_TEMP 'negative.exe'
$negativeSource=Join-Path (Get-Location) 'dictionary-smoke\negative.c'
$batch=Join-Path $env:RUNNER_TEMP 'build-dictionary.cmd'
@("@echo off","call `"$dev`" -arch=$Target -host_arch=x64 >nul",
  "if errorlevel 1 exit /b 1",
  "cl /nologo /O2 /W4 /Fe:`"$exe`" `"$source`" ole32.lib oleaut32.lib uuid.lib",
  "if errorlevel 1 exit /b 1",
  "cl /nologo /O2 /W4 /Fe:`"$negative`" `"$negativeSource`" ole32.lib oleaut32.lib uuid.lib",
  "exit /b %errorlevel%") | Set-Content -Encoding ascii $batch
& $env:ComSpec /d /c $batch
if ($LASTEXITCODE -ne 0) { throw 'Compile failed' }
& $exe
if ($LASTEXITCODE -ne 0) { throw 'Dictionary smoke failed' }
& $negative
if ($LASTEXITCODE -ne 0) { throw 'Negative-path observation incomplete' }
