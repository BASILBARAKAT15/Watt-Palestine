"""Exercise the real UI with a disposable database and a dedicated loopback socket."""

import os
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep

import uvicorn
from backend import database
from backend.config import ROOT
from backend.main import app


def main():
    with TemporaryDirectory() as folder, socket.socket() as sock:
        database.DB = Path(folder) / "history.sqlite3"
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if server.started:
                    break
                sleep(0.1)
            assert server.started
            for test in ("check", "more"):
                subprocess.run(
                    ["node", f"tests/browser/{test}.cjs"],
                    check=True,
                    cwd=ROOT,
                    env=dict(os.environ, WATT_TEST_URL=f"http://127.0.0.1:{port}/"),
                )
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    main()
