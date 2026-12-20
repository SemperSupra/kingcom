param([Parameter(Mandatory=$true)][ValidateSet('x86','x64','arm64')][string]$Target)
$ErrorActionPreference='Stop'
$vswhere=Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs=& $vswhere -latest -products '*' -property installationPath
if (-not $vs) { throw 'Visual Studio toolchain unavailable' }
$dev=Join-Path $vs 'Common7\Tools\VsDevCmd.bat'
$source=Join-Path (Get-Location) 'probe.c'
$exe=Join-Path $env:RUNNER_TEMP 'probe.exe'
$batch=Join-Path $env:RUNNER_TEMP 'build-probe.cmd'
@("@echo off", "call `"$dev`" -arch=$Target -host_arch=x64 >nul",
  "if errorlevel 1 exit /b 1",
  "cl /nologo /O2 /W4 /Fe:`"$exe`" `"$source`" advapi32.lib",
  "exit /b %errorlevel%") | Set-Content -Encoding ascii $batch
& $env:ComSpec /d /c $batch
if ($LASTEXITCODE -ne 0) { throw 'Native compile failed' }
& $exe | Set-Content -Encoding ascii (Join-Path $env:RUNNER_TEMP 'result.json')
if ($LASTEXITCODE -ne 0) { throw 'Probe failed' }
python tests/validate.py (Join-Path $env:RUNNER_TEMP 'result.json')
if ($LASTEXITCODE -ne 0) { throw 'Validation failed' }
$os=Get-CimInstance Win32_OperatingSystem
Write-Output ("Windows version: " + $os.Version)
