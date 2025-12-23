import subprocess
import sys
import time
import socket

try:
    import webview
except Exception:
    webview = None

APP_MODULE = 'app.py'
DEFAULT_PORT = 8501


def port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('127.0.0.1', port))
            return False
        except OSError:
            return True


def find_free_port(start=8501, end=8600):
    for p in range(start, end):
        if not port_in_use(p):
            return p
    raise RuntimeError('No free port found')


def wait_for_url(url, timeout=15):
    import requests
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(url, timeout=1)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def main():
    port = DEFAULT_PORT if not port_in_use(DEFAULT_PORT) else find_free_port(DEFAULT_PORT, DEFAULT_PORT + 50)
    url = f'http://127.0.0.1:{port}'

    cmd = [sys.executable, '-m', 'streamlit', 'run', APP_MODULE, '--server.port', str(port), '--server.headless', 'true']
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ok = wait_for_url(url, timeout=20)
        if not ok:
            print('Streamlit did not start in time. Check logs.')
            proc.terminate()
            sys.exit(1)

        if webview is None:
            print('pywebview not installed. Launching default browser instead.')
            # Fallback: open default browser
            import webbrowser
            webbrowser.open(url)
            proc.wait()
            return

        # Open native window
        webview.create_window('Yu-Gi-Oh Deck Trainer', url)
        webview.start()
    finally:
        try:
            proc.terminate()
        except Exception:
            pass


if __name__ == '__main__':
    main()
