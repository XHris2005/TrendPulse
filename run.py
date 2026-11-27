import sys
import os
import uvicorn
import webbrowser
import threading
import time

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from src.config import get_env_variable

def open_browser(port: int):
    time.sleep(1.2)
    url = f"http://localhost:{port}"
    print(f"Opening browser to {url} ...")
    webbrowser.open(url)

if __name__ == "__main__":
    port = int(get_env_variable("PORT", "8000"))
    host = get_env_variable("HOST", "127.0.0.1")

    # Launch browser automatically in background
    threading.Thread(target=open_browser, args=(port,), daemon=True).start()

    print(f"Starting TrendPulse Dashboard at http://{host}:{port} ...")
    uvicorn.run("src.server.app:app", host=host, port=port, reload=False)
