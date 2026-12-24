import socket
import threading
import time

import pytest
import uvicorn

from app.server import create_app
from assistant.client import ModelError


def fake_model(system, user, seed):
    """A fixed reply for each topic, so that these tests check the service and not a model."""
    question = user.rsplit("Question: ", 1)[1]
    if "E04" in question:
        raise ModelError("down")
    if "glass" in question:
        return "<img src=x onerror=\"document.title='hacked'\"> Use a dry cloth."
    return "The camera needs 24 V DC."


@pytest.fixture(scope="session")
def app():
    return create_app(fake_model)


@pytest.fixture(scope="session")
def address(app):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(5)
