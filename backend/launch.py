import json
from threading import Thread
from time import sleep
from urllib.request import urlopen
import webbrowser
import uvicorn

URL = "http://127.0.0.1:8000"


def ready():
    try:
        with urlopen(URL + "/api/health", timeout=1) as res:
            body = json.load(res)
            return body.get("ok") and "locations" in body
    except (OSError, ValueError, AttributeError):
        return False


def open_when_ready():
    for _ in range(60):
        if ready():
            webbrowser.open(URL)
            return
        sleep(0.4)


if __name__ == "__main__":
    if ready():
        webbrowser.open(URL)
    else:
        Thread(target=open_when_ready, daemon=True).start()
        uvicorn.run("backend.main:app", host="127.0.0.1", port=8000)
