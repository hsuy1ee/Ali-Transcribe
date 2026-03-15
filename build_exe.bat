@echo off
setlocal
cd /d "%~dp0"

python -m PyInstaller --noconfirm --clean --onefile --noconsole --name Ali-Transcribe --collect-submodules dashscope --copy-metadata win10toast main.py

if %errorlevel% neq 0 (
  echo.
  echo Build failed.
  exit /b %errorlevel%
)

echo.
echo Build succeeded: %cd%\dist\Ali-Transcribe.exe
endlocal
