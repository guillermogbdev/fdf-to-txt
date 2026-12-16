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

set "TARGET_DIR=%INSTALL_DIR%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$target = $env:TARGET_DIR.TrimEnd('\'); $current = [Environment]::GetEnvironmentVariable('Path', 'User'); $entries = @(); if ($current) { $entries = @($current -split ';' | Where-Object { $_ -ne '' }) }; $stale = @(); foreach ($e in $entries) { $clean = $e.TrimEnd('\'); if ($clean -ine $target) { if ((Test-Path (Join-Path $clean 'txt2fdf.bat')) -or (Test-Path (Join-Path $clean 'fdf2txt.bat')) -or ((-not (Test-Path $clean)) -and ($clean -like '*\fdf-to-txt'))) { if ($stale -inotcontains $clean) { $stale += $clean } } } }; foreach ($cmd in @('txt2fdf', 'fdf2txt')) { $found = & where.exe $cmd 2>$null; foreach ($f in $found) { if ($f) { $d = (Split-Path -Parent $f).TrimEnd('\'); if ($d -ine $target -and ($stale -inotcontains $d)) { $stale += $d } } } }; $kept = @(); $removed = @(); foreach ($e in $entries) { $clean = $e.TrimEnd('\'); if ($clean -ieq $target) { continue }; if ($stale -icontains $clean) { if ($removed -inotcontains $clean) { $removed += $clean }; continue }; if ($kept -inotcontains $e) { $kept += $e } }; $newPath = (@($kept) + $target) -join ';'; [Environment]::SetEnvironmentVariable('Path', $newPath, 'User'); foreach ($r in $removed) { Write-Host '[REMOVED] Old PATH entry:' $r -ForegroundColor Yellow }; Write-Host '[OK] Active User PATH entry:' $target -ForegroundColor Green; $sysPath = [Environment]::GetEnvironmentVariable('Path', 'Machine'); if ($sysPath) { foreach ($se in ($sysPath -split ';')) { $sc = $se.TrimEnd('\'); if ($sc -and ($stale -icontains $sc)) { Write-Host '[WARN] System PATH still contains an older entry (remove as Admin):' $sc -ForegroundColor Red } } }"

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
