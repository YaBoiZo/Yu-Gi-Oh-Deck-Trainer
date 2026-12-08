# Yu-Gi-Oh! Deck Trainer

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white) ![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)

A Python Streamlit app for memorizing a deck: it quizzes you on your cards and uses OCR to read card images. Runs in the browser or as a native desktop window (pywebview), with build scripts for Windows and macOS.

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

## Continuous Integration (build a Windows .exe)

A GitHub Actions workflow is included to build a Windows single-file executable using PyInstaller. The workflow runs on pushes to `main` and can also be run manually from the Actions tab.

After the workflow completes, download the artifact from the workflow run (artifact name: `yu-gi-oh-deck-trainer-windows-exe`). The downloaded ZIP will contain the `dist/` folder with `run_desktop.exe`.

If you prefer to build locally on Windows, see the Packaging section above.

### macOS build (CI and local)

A GitHub Actions workflow is included to build a macOS bundle using PyInstaller. After the workflow completes, download the artifact from the workflow run (artifact name: `yu-gi-oh-deck-trainer-macos`). The downloaded ZIP will contain the `dist/` folder which may contain a standalone binary or an app bundle depending on PyInstaller output on the runner.

To build locally on macOS, use the included helper:

```bash
./build_mac.sh
```

Note: building GUI apps on macOS may require additional entitlements or bundling steps to produce a proper `.app` bundle. The produced artifact should be tested on a real macOS machine.
