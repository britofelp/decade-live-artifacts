"""Shared pytest set-up. Registers the markers, and wraps the synthetic world of
test_judgment as a fixture."""
import socketserver

import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: takes over about 5 seconds; leave out with -m 'not slow'")


@pytest.fixture(scope="session", autouse=True)
def quick_server_stop():
    """BaseServer.shutdown() waits for the next poll, 0.5 s by default, and every run of run.py stops one server.
    Poll every 5 ms in tests: the waiting was most of the suite's time. Nothing else about the server changes."""
    real = socketserver.BaseServer.serve_forever
    with pytest.MonkeyPatch.context() as m:
        m.setattr(socketserver.BaseServer, "serve_forever", lambda self, poll_interval=0.005: real(self, poll_interval))
        yield


@pytest.fixture
def env(tmp_path):
    """test_judgment.World in its own folder, with the fake model's prompts kept."""
    from test_judgment import World
    e = World().build(tmp_path / "world")
    with e.recording():
        yield e
    e.close()
