@echo off
REM Easy restore: double-click or run from a terminal.
REM Usage: restore.bat
REM    or: restore.bat "C:\path\to\archive.cacf" "C:\path\to\output_folder"
REM    or: restore.bat "C:\path\to\archive.cacf" --to-original

cd /d "%~dp0"

if "%~1"=="" (
  python -m cacf restore
) else if "%~2"=="" (
  echo Usage: restore.bat "archive.cacf" "output_folder"
  echo    or: restore.bat "archive.cacf" --to-original
  exit /b 1
) else if /I "%~2"=="--to-original" (
  python -m cacf restore --archive "%~1" --to-original
) else (
  python -m cacf restore --archive "%~1" --output "%~2"
)

echo.
pause
