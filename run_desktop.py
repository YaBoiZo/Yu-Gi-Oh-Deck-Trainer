"""
Launcher to run the Streamlit app in a native desktop window using pywebview.

How it works:
- Starts `streamlit run app.py --server.headless true --server.port <port>` as a subprocess.
- Waits for the server to be reachable on localhost.<n>- Opens a pywebview window pointed at the Streamlit URL.
- When the webview is closed, the Streamlit subprocess is terminated.

Notes:
- Requires `pywebview` and `requests`. Install with:
    pip install -r requirements.txt

- To build a single-file executable: use PyInstaller. Example:
    pyinstaller --noconfirm --onefile run_desktop.py

"""

import subprocess
import sys
import time
import socket
import threading
import webbrowser
import os
from contextlib import closing

try:
    import webview
except Exception:
    webview = None

import requests

APP_FILE = "app.py"
DEFAULT_PORT = 8501
HOST = "127.0.0.1"


def find_open_port(start=8501, end=8600):
    for port in range(start, end):
        with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as s:
            try:
                s.bind((HOST, port))
                return port
            except OSError:
                continue
    raise RuntimeError("No open port found")


def wait_for_server(url, timeout=15.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            resp = requests.get(url, timeout=1.0)
            if resp.status_code < 500:
                return True
        except Exception:
            pass
        time.sleep(0.3)
    return False


def start_streamlit(port):
    # Ensure we run the same Python executable
    python = sys.executable or "python"
    cmd = [python, "-m", "streamlit", "run", APP_FILE, "--server.headless", "true", "--server.port", str(port), "--browser.serverAddress", HOST]
    # On macOS, avoid opening default browser by not allowing Streamlit to control the browser.
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return proc


def tail_process_output(proc):
    try:
        for line in proc.stdout:
            sys.stdout.write(line)
    except Exception:
        pass


def main():
    if webview is None:
        print("pywebview is not installed. Install via 'pip install pywebview'.")
        sys.exit(1)

    port = None
    try:
        port = find_open_port(DEFAULT_PORT, DEFAULT_PORT + 100)
    except RuntimeError:
        port = DEFAULT_PORT

    url = f"http://{HOST}:{port}"
    print(f"Starting Streamlit on {url} ...")
    proc = start_streamlit(port)

    # start thread to pipe streamlit logs to launcher stdout
    t = threading.Thread(target=tail_process_output, args=(proc,), daemon=True)
    t.start()

    print("Waiting for Streamlit to become available...")
    if not wait_for_server(url, timeout=20.0):
        print("Streamlit didn't start in time. See output above for errors.")
        proc.terminate()
        proc.wait(timeout=5)
        sys.exit(1)

    print("Opening native window...")

    try:
        # use pywebview to open a native window without default browser chrome
        window = webview.create_window("Yu-Gi-Oh Deck Trainer", url, width=1100, height=800)
        webview.start()
    except Exception as e:
        print("pywebview failed to open a native window:", e)
        print("Falling back to opening the default browser...")
        webbrowser.open(url)
        try:
            proc.wait()
        except KeyboardInterrupt:
            proc.terminate()
    finally:
        if proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass


if __name__ == "__main__":
    main()
