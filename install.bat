@echo off
setlocal

set "INSTALL_DIR=%~dp0"
if "%INSTALL_DIR:~-1%"=="\" set "INSTALL_DIR=%INSTALL_DIR:~0,-1%"

if not exist "%INSTALL_DIR%\fdf2txt.bat" (
    echo Error: fdf2txt.bat not found in "%INSTALL_DIR%".
    pause
    exit /b 1
)

if not exist "%INSTALL_DIR%\txt2fdf.bat" (
    echo Error: txt2fdf.bat not found in "%INSTALL_DIR%".
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$target = '%INSTALL_DIR%';" ^
    "$current = [Environment]::GetEnvironmentVariable('Path', 'User');" ^
    "$entries = @();" ^
    "if ($current) {$entries = @($current -split ';' \vert{} Where-Object {$_ -ne '' }) };" ^
    "$exists =$false;" ^
    "foreach ($e in$entries) { if ($e.TrimEnd('\') -ieq$target) { $exists =$true; break } };" ^
    "if (-not $exists) {" ^
    "    $newPath = (@($entries) +$target) -join ';';" ^
    "    [Environment]::SetEnvironmentVariable('Path', $newPath, 'User');" ^
    "    Write-Host '[OK] Added to User PATH:' $target -ForegroundColor Green;" ^
    "} else {" ^
    "    Write-Host '[OK] Already present in User PATH:' $target -ForegroundColor Yellow;" ^
    "}"

if %errorlevel% neq 0 (
    echo Failed to update User PATH.
    pause
    exit /b 1
)

echo.
echo Installation complete. Open a new terminal window and run:
echo     fdf2txt --help
echo     txt2fdf --help
echo.
pause