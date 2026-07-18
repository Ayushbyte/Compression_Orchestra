@echo off
REM Easy compress: double-click or run from a terminal.
REM Usage: compress.bat
REM    or: compress.bat "C:\path\to\input" "C:\path\to\output_folder"

cd /d "%~dp0"

if "%~1"=="" (
  python -m cacf compress
) else if "%~2"=="" (
  echo Usage: compress.bat "input_folder" "output_folder"
  exit /b 1
) else (
  python -m cacf compress --input "%~1" --output-dir "%~2"
)

echo.
pause
