@echo off
rem Double-click to start AI Pulse on Windows.
rem The first start downloads what it needs into the .runtime folder next to this one.
rem Nothing is installed anywhere else on the computer.
setlocal
title AI Pulse
set "UV_VERSION=0.11.32"

cd /d "%~dp0.."
if not exist "backend\pyproject.toml" (
  set "MESSAGE=Some files are missing. If you opened this from a ZIP file, right-click the ZIP, choose Extract All, and try again."
  goto fail
)

set "RUNTIME=%CD%\.runtime"
set "UV=%RUNTIME%\uv-%UV_VERSION%\uv.exe"
set "UV_CACHE_DIR=%RUNTIME%\cache"
set "UV_PYTHON_INSTALL_DIR=%RUNTIME%\python"
set "UV_PROJECT_ENVIRONMENT=%RUNTIME%\env"
set "UV_PYTHON_PREFERENCE=only-managed"
set "UV_NO_PROGRESS=1"

if exist "%UV%" goto start

set "NAME=uv-x86_64-pc-windows-msvc"
set "SUM=acfde570451cfdb8689fa159a138ee805ba4e241c466432750302c86254b0984"
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" (
  set "NAME=uv-aarch64-pc-windows-msvc"
  set "SUM=a7427ea0440bb826b6716d1837ff3d173b8e7d496cb09ee8f456b4e023a2fdcd"
)

echo.
echo   Getting AI Pulse ready. This only happens once and may take a few minutes.
set "TMPDIR=%RUNTIME%\download"
if exist "%TMPDIR%" rmdir /s /q "%TMPDIR%"
mkdir "%TMPDIR%"
if errorlevel 1 (
  set "MESSAGE=Couldn't write to the AI Pulse folder. Try moving it to your Documents folder."
  goto fail
)

"%SystemRoot%\System32\curl.exe" -fsSL --retry 3 -o "%TMPDIR%\uv.zip" "https://github.com/astral-sh/uv/releases/download/%UV_VERSION%/%NAME%.zip"
if errorlevel 1 (
  set "MESSAGE=Couldn't download what AI Pulse needs. Check your internet connection and try again."
  goto fail
)

"%SystemRoot%\System32\certutil.exe" -hashfile "%TMPDIR%\uv.zip" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /x "%SUM%" >nul
if errorlevel 1 (
  set "MESSAGE=The download was damaged. Please try again."
  goto fail
)

"%SystemRoot%\System32\tar.exe" -xf "%TMPDIR%\uv.zip" -C "%TMPDIR%"
if errorlevel 1 (
  set "MESSAGE=Couldn't unpack the download. Please try again."
  goto fail
)
if not exist "%RUNTIME%\uv-%UV_VERSION%" mkdir "%RUNTIME%\uv-%UV_VERSION%"
move /y "%TMPDIR%\uv.exe" "%UV%" >nul
if errorlevel 1 (
  set "MESSAGE=Couldn't finish setting up. Please try again."
  goto fail
)
rmdir /s /q "%TMPDIR%"

:start
cd backend
"%UV%" sync --quiet --frozen --no-dev
if errorlevel 1 (
  set "MESSAGE=Couldn't finish setting up. Check your internet connection and try again."
  goto fail
)
"%UV%" run --quiet --frozen --no-dev --no-sync python -m app %*
if errorlevel 1 (
  set "MESSAGE=AI Pulse stopped unexpectedly. Please try starting it again."
  goto fail
)
exit /b 0

:fail
echo.
echo   %MESSAGE%
echo.
if not defined CI pause
exit /b 1
