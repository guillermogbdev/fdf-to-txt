@echo off
setlocal

set "TARGET_DIR=%~dp0"
if "%TARGET_DIR:~-1%"=="\" set "TARGET_DIR=%TARGET_DIR:~0,-1%"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$target = '%TARGET_DIR%';" ^
    "$current = [Environment]::GetEnvironmentVariable('Path', 'User');" ^
    "$entries = @(); if ($current) { $entries = @($current -split ';' | Where-Object { $_ -ne '' }) };" ^
    "if ($entries -contains $target) {" ^
    "    Write-Host '[OK] Already in user PATH:' $target -ForegroundColor Green" ^
    "} else {" ^
    "    $newPath = (@($entries) + $target) -join ';';" ^
    "    [Environment]::SetEnvironmentVariable('Path', $newPath, 'User');" ^
    "    Write-Host '[OK] Added to user PATH:' $target -ForegroundColor Green" ^
    "};" ^
    "Write-Host '[NOTE] Keep this folder in this location. If you move it, run install.bat again.' -ForegroundColor Yellow;" ^
    "Write-Host 'Open a NEW terminal window to use the command from anywhere.'"

if %errorlevel% neq 0 (
    echo [Error] Failed to update user PATH.
)

pause