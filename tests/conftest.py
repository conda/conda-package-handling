from __future__ import annotations

import shutil
import threading
import typing
import wsgiref.simple_server
from pathlib import Path
from typing import Any

import bottle
import pytest

if typing.TYPE_CHECKING:
    import wsgiref.types  # added in 3.11


@pytest.fixture(scope="function")
def testing_workdir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Create a workdir in a safe temporary folder; cd into dir above before test, cd out after

    :param tmp_path: py.test fixture, will be injected
    :param monkeypatch: py.test fixture-related, will be injected (see pytest docs)
    """
    saved_path = Path.cwd()

    monkeypatch.chdir(tmp_path)
    # temporary folder for profiling output, if any
    profdir = tmp_path / "prof"
    profdir.mkdir()

    yield str(tmp_path)

    target_profdir = saved_path / "prof"
    if target_profdir.is_dir():
        for f in profdir.glob("*.prof"):
            shutil.copy(f, target_profdir / f.name)


datadir = Path(__file__).parent / "data"


@bottle.route("/<filename>", "GET")
def serve_file(filename):
    mimetype = "auto"
    # from https://repo.anaconda.com/ behavior:
    if filename.endswith(".tar.bz2"):
        mimetype = "application/x-tar"
    elif filename.endswith(".conda"):
        mimetype = "binary/octet-stream"
    return bottle.static_file(filename, root=datadir.as_posix(), mimetype=mimetype)


class ServerThread(threading.Thread):
    server: Any
    app: Any


def get_server_thread():
    """
    Return test server thread with additional .server, .app properties.

    Call .start() to serve in the background.
    """
    app: wsgiref.types.WSGIApplication = bottle.app()
    server = wsgiref.simple_server.make_server("127.0.0.1", 0, app)
    t = ServerThread(daemon=True, target=server.serve_forever)
    t.app = app
    t.server = server  # server.application == app
    return t


@pytest.fixture(scope="session")
def localserver():
    thread = get_server_thread()
    thread.start()
    yield f"http://{thread.server.server_address[0]}:{thread.server.server_address[1]}"


if __name__ == "__main__":
    bottle.run(port=8080)
