# Yu-Gi-Oh-Deck-Trainer

A Python Streamlit app to practice and quiz yourself on Yu-Gi-Oh! deck cards.

## Run as a native desktop window

You can run the Streamlit app inside a lightweight native window (not the browser) using the included launcher.

1. Install dependencies (prefer a venv):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run the native launcher:

```bash
python run_desktop.py
```

This starts Streamlit on an open localhost port and opens a native window using pywebview. If pywebview is not available or fails on your platform, the launcher falls back to opening the app in your default browser.

## Packaging to an executable

You can package `run_desktop.py` into a platform-native executable using PyInstaller.

- macOS (.app):

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed run_desktop.py
# The built app will be under `dist/run_desktop` (rename as desired to create a .app bundle).
```

- Windows (.exe):

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile run_desktop.py
# The executable will be in `dist\\run_desktop.exe`.
```

Notes:
- Packaging GUI apps with pywebview may require extra files or OS-specific hooks (webview uses native webviews). If the produced binary fails to open the native webview, the launcher will fall back to opening the default browser.
- Test the launcher (`python run_desktop.py`) before packaging to ensure all runtime dependencies are present.
