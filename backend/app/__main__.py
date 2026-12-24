"""Start AI Pulse and open it in the browser: `python -m app`."""

import argparse
import json
import socket
import sys
import threading
import time
import urllib.request
import webbrowser

import uvicorn

from app.main import create_app

FIRST_PORT = 8765
PORTS_TO_TRY = 20


def already_running(port: int) -> bool:
    # An empty ProxyHandler: a system proxy must not get between us and this machine.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://127.0.0.1:{port}/api/health", timeout=1) as response:
            return json.load(response).get("app") == "ai-pulse"
    except (OSError, ValueError, AttributeError):
        return False


def claim_port(port: int) -> socket.socket | None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if sys.platform != "win32":  # on Windows this flag would let two apps share a port
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("127.0.0.1", port))
        return sock
    except OSError:
        sock.close()
        return None


def main() -> int:
    parser = argparse.ArgumentParser(prog="app")
    parser.add_argument("--no-browser", action="store_true", help="don't open the browser")
    args = parser.parse_args()

    for port in range(FIRST_PORT, FIRST_PORT + PORTS_TO_TRY):
        url = f"http://127.0.0.1:{port}"
        sock = claim_port(port)
        if sock:
            break
        if already_running(port):
            print(f"AI Pulse is already open at {url}")
            if not args.no_browser:
                webbrowser.open(url)
            return 0
    else:
        print("AI Pulse couldn't find a free spot to run. Restart your computer and try again.")
        return 1

    server = uvicorn.Server(
        uvicorn.Config(create_app(), log_level="warning", timeout_graceful_shutdown=2)
    )

    def announce() -> None:
        while not server.started:
            time.sleep(0.05)
        print(f"\n  AI Pulse is ready: {url}\n  Keep this window open while you use it.\n", flush=True)
        if not args.no_browser:
            webbrowser.open(url)

    threading.Thread(target=announce, daemon=True).start()
    try:
        server.run(sockets=[sock])
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
