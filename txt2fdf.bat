@echo off
setlocal EnableDelayedExpansion

set "SCRIPT_DIR=%~dp0"

:: 1. Try the official Windows Python Launcher (py.exe)
where py >nul 2>&1
if %errorlevel% equ 0 (
    py -3 "%SCRIPT_DIR%txt_to_fdf.py" %*
    exit /b %errorlevel%
)

:: 2. Try python.exe in PATH, skipping the Microsoft Store WindowsApps stub
for /f "delims=" %%P in ('where python 2^>nul') do (
    echo "%%P" | find /I "WindowsApps" >nul
    if errorlevel 1 (
        "%%P" "%SCRIPT_DIR%txt_to_fdf.py" %*
        exit /b !errorlevel!
    )
)

:: 3. Fallback: search standard per-user and system Python installation directories
for %%D in ("%LOCALAPPDATA%\Programs\Python" "C:\Program Files\Python*" "C:\Python*") do (
    if exist "%%~D" (
        for /f "delims=" %%E in ('dir /b /s /o-n "%%~D\python.exe" 2^>nul') do (
            "%%E" "%SCRIPT_DIR%txt_to_fdf.py" %*
            exit /b !errorlevel!
        )
    )
)

echo Error: Python 3 was not found on this system. >&2
echo Please install Python 3 from https://www.python.org/downloads/ >&2
exit /b 1