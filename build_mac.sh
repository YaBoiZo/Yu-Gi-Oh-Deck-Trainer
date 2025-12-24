#!/usr/bin/env bash
set -euo pipefail

# Build helper for macOS/Linux using PyInstaller
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller pywebview

# Create a one-file, windowed bundle
pyinstaller --noconfirm --onefile --windowed run_desktop.py

echo "Build complete. See dist/run_desktop"
