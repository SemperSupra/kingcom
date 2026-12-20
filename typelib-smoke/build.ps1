param([ValidateSet('x64','arm64')][string]$Target)
$ErrorActionPreference='Stop'
$vswhere=Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs=& $vswhere -latest -products '*' -property installationPath
if (-not $vs) { throw 'Visual Studio unavailable' }
$dev=Join-Path $vs 'Common7\Tools\VsDevCmd.bat'
$source=Join-Path (Get-Location) 'typelib-smoke\bindtype.c'
$exe=Join-Path $env:RUNNER_TEMP 'bindtype.exe'
$batch=Join-Path $env:RUNNER_TEMP 'build-bindtype.cmd'
@("@echo off","call `"$dev`" -arch=$Target -host_arch=x64 >nul",
  "if errorlevel 1 exit /b 1",
  "cl /nologo /O2 /W4 /Fe:`"$exe`" `"$source`" oleaut32.lib ole32.lib uuid.lib",
  "exit /b %errorlevel%") | Set-Content -Encoding ascii $batch
& $env:ComSpec /d /c $batch
if ($LASTEXITCODE -ne 0) { throw 'Compile failed' }
& $exe
if ($LASTEXITCODE -ne 0) { throw 'Type library observation incomplete' }
