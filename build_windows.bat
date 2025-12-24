@echo off
REM Build helper for Windows using PyInstaller
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller pywebview

pyinstaller --noconfirm --onefile run_desktop.py
if %ERRORLEVEL% neq 0 (
  echo Build failed with exit code %ERRORLEVEL%
  exit /b %ERRORLEVEL%
)
echo Build complete. See dist\run_desktop.exe
