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
set "PATH_FILE=%TEMP%\fdf2txt_apply_path_%RANDOM%.cmd"

powershell -NoProfile -ExecutionPolicy Bypass -Command "sv ErrorActionPreference 'SilentlyContinue'; function Norm { sv p ((gv args -v)[0]); if ([string]::IsNullOrWhiteSpace((gv p -v))) { return '' }; sv c ((gv p -v).Trim().Trim([char]34).Trim().TrimEnd('\')); if (-not (gv c -v)) { return '' }; try { return [System.IO.Path]::GetFullPath((gv c -v)).TrimEnd('\') } catch { return (gv c -v) } }; sv target (Norm ([Environment]::GetEnvironmentVariable('TARGET_DIR'))); sv toRemove (New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)); @('fdf2txt', 'txt2fdf').ForEach({ (@(& cmd /c ('where.exe ' + (gv _ -v) + ' 2>nul'))).ForEach({ if (-not [string]::IsNullOrWhiteSpace((gv _ -v))) { sv dir (Norm (Split-Path -Parent (gv _ -v).Trim())); if (gv dir -v) { [void](gv toRemove -v).Add((gv dir -v)) } } }) }); sv userRaw ([Environment]::GetEnvironmentVariable('Path', 'User')); sv userEntries @(); if (gv userRaw -v) { sv userEntries (@((gv userRaw -v) -split ';').Where({ -not [string]::IsNullOrWhiteSpace((gv _ -v)) })) }; (gv userEntries -v).ForEach({ sv norm (Norm (gv _ -v)); if (gv norm -v) { if ((Test-Path (Join-Path (gv norm -v) 'fdf2txt.bat')) -or (Test-Path (Join-Path (gv norm -v) 'txt2fdf.bat')) -or ((-not (Test-Path (gv norm -v))) -and ((gv norm -v) -like '*\fdf-to-txt'))) { [void](gv toRemove -v).Add((gv norm -v)) } } }); sv kept @(); sv removed (New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)); (gv userEntries -v).ForEach({ sv norm (Norm (gv _ -v)); if (gv norm -v) { if ((gv toRemove -v).Contains((gv norm -v))) { if ((gv norm -v) -ine (gv target -v)) { [void](gv removed -v).Add((gv norm -v)) } } else { sv kept ((gv kept -v) + (gv _ -v).Trim()) } } }); (gv removed -v).ForEach({ Write-Host '[REMOVED] Old User PATH entry:' (gv _ -v) -ForegroundColor Yellow }); sv newUserPath ((@((gv target -v)) + (gv kept -v)) -join ';'); [Environment]::SetEnvironmentVariable('Path', (gv newUserPath -v), 'User'); Write-Host '[OK] Active User PATH entry:' (gv target -v) -ForegroundColor Green; sv sysRaw ([Environment]::GetEnvironmentVariable('Path', 'Machine')); sv finalSysPath ''; if (gv sysRaw -v) { sv isAdmin (([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)); sv sysEntries (@((gv sysRaw -v) -split ';').Where({ -not [string]::IsNullOrWhiteSpace((gv _ -v)) })); sv sysKept @(); sv sysRemoved (New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)); (gv sysEntries -v).ForEach({ sv snorm (Norm (gv _ -v)); if ((gv snorm -v) -and (gv toRemove -v).Contains((gv snorm -v)) -and ((gv snorm -v) -ine (gv target -v))) { if (gv isAdmin -v) { [void](gv sysRemoved -v).Add((gv snorm -v)) } else { Write-Host '[WARN] System PATH still contains an older entry (run as Admin to remove):' (gv snorm -v) -ForegroundColor Red; sv sysKept ((gv sysKept -v) + (gv _ -v).Trim()) } } else { sv sysKept ((gv sysKept -v) + (gv _ -v).Trim()) } }); if ((gv isAdmin -v) -and ((gv sysRemoved -v).Count -gt 0)) { [Environment]::SetEnvironmentVariable('Path', ((gv sysKept -v) -join ';'), 'Machine'); (gv sysRemoved -v).ForEach({ Write-Host '[REMOVED] Old System PATH entry:' (gv _ -v) -ForegroundColor Yellow }) }; sv finalSysPath ((gv sysKept -v) -join ';') }; sv combined ((@((gv finalSysPath -v), (gv newUserPath -v)).Where({ -not [string]::IsNullOrWhiteSpace((gv _ -v)) }) -join ';').Replace([char]34, '')); [System.IO.File]::WriteAllText([Environment]::GetEnvironmentVariable('PATH_FILE'), ('@set ' + [char]34 + 'PATH=' + (gv combined -v) + [char]34 + [Environment]::NewLine), [System.Text.Encoding]::Default)"

if %errorlevel% neq 0 (
    if exist "%PATH_FILE%" del /f /q "%PATH_FILE%" >nul 2>&1
    echo Failed to update User PATH.
    pause
    exit /b 1
)

echo.
echo Installation complete.
echo     fdf2txt --help
echo     txt2fdf --help
echo.
echo %cmdcmdline% | find /i "/c" >nul && pause

for %%F in ("%PATH_FILE%") do (
    endlocal
    if exist "%%~F" (
        call "%%~F"
        del /f /q "%%~F" >nul 2>&1
    )
)
