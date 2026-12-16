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
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference = 'SilentlyContinue';" ^
  "function Normalize-Dir([string]$p) {" ^
  "  if ([string]::IsNullOrWhiteSpace($p)) { return '' };" ^
  "  $clean =$p.Trim().Trim([char]34).Trim().TrimEnd('\');" ^
  "  if (-not $clean) { return '' };" ^
  "  try { return [System.IO.Path]::GetFullPath($clean).TrimEnd('\') } catch { return$clean }" ^
  "};" ^
  "$target = Normalize-Dir$env:TARGET_DIR;" ^
  "$toRemove = New-Object System.Collections.Generic.HashSet[string] ([System.StringComparer]::OrdinalIgnoreCase);" ^
  "foreach ($cmd in @('fdf2txt', 'txt2fdf')) {" ^
  "  $hits = & where.exe $cmd 2>$null;" ^
  "  foreach ($h in$hits) {" ^
  "    if (-not [string]::IsNullOrWhiteSpace($h)) {" ^
  "      $dir = Normalize-Dir (Split-Path -Parent$h.Trim());" ^
  "      if ($dir) { [void]$toRemove.Add($dir) }" ^
  "    }" ^
  "  }" ^
  "};" ^
  "$userRaw = [Environment]::GetEnvironmentVariable('Path', 'User');" ^
  "$userEntries = @();" ^
  "if ($userRaw) {$userEntries = @($userRaw -split ';' \vert{} Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) };" ^
  "foreach ($e in$userEntries) {" ^
  "  $norm = Normalize-Dir$e;" ^
  "  if (-not $norm) { continue };" ^
  "  if ((Test-Path (Join-Path $norm 'fdf2txt.bat')) -or (Test-Path (Join-Path$norm 'txt2fdf.bat')) -or ((-not (Test-Path $norm)) -and ($norm -like '*\fdf-to-txt'))) {" ^
  "    [void]$toRemove.Add($norm)" ^
  "  }" ^
  "};" ^
  "$kept = @();" ^
  "$removed = New-Object System.Collections.Generic.HashSet[string] ([System.StringComparer]::OrdinalIgnoreCase);" ^
  "foreach ($e in$userEntries) {" ^
  "  $norm = Normalize-Dir$e;" ^
  "  if (-not $norm) { continue };" ^
  "  if ($toRemove.Contains($norm)) {" ^
  "    if ($norm -ine$target) { [void]$removed.Add($norm) };" ^
  "    continue" ^
  "  };" ^
  "  $kept +=$e.Trim()" ^
  "};" ^
  "foreach ($r in $removed) { Write-Host '[REMOVED] Old User PATH entry:'$r -ForegroundColor Yellow };" ^
  "$newUserPath = (@($kept) +$target) -join ';';" ^
  "[Environment]::SetEnvironmentVariable('Path', $newUserPath, 'User');" ^
  "Write-Host '[OK] Active User PATH entry:' $target -ForegroundColor Green;" ^
  "$sysRaw = [Environment]::GetEnvironmentVariable('Path', 'Machine');" ^
  "if ($sysRaw) {" ^
  "  $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator);" ^
  "  $sysEntries = @($sysRaw -split ';' \vert{} Where-Object { -not [string]::IsNullOrWhiteSpace($_) });" ^
  "  $sysKept = @();" ^
  "  $sysRemoved = New-Object System.Collections.Generic.HashSet[string] ([System.StringComparer]::OrdinalIgnoreCase);" ^
  "  foreach ($se in$sysEntries) {" ^
  "    $snorm = Normalize-Dir$se;" ^
  "    if ($snorm -and $toRemove.Contains($snorm) -and ($snorm -ine$target)) {" ^
  "      if ($isAdmin) { [void]$sysRemoved.Add($snorm); continue } else { Write-Host '[WARN] System PATH still contains an older entry (remove as Admin):'$snorm -ForegroundColor Red }" ^
  "    };" ^
  "    $sysKept +=$se.Trim()" ^
  "  };" ^
  "  if ($isAdmin -and$sysRemoved.Count -gt 0) {" ^
  "    [Environment]::SetEnvironmentVariable('Path', ($sysKept -join ';'), 'Machine');" ^
  "    foreach ($sr in $sysRemoved) { Write-Host '[REMOVED] Old System PATH entry:'$sr -ForegroundColor Yellow }" ^
  "  }" ^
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
