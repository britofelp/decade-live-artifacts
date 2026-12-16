"""Shared pytest set-up. Puts prototype/ on the import path, registers the markers, and wraps the synthetic world of
test_judgment as a fixture."""
import os
import socketserver
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [p for p in (os.path.dirname(HERE), HERE) if p not in sys.path]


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


# One page shared by many tests, where the fake model says something else each time to the same question.
ASK_EVERY_TIME = {"test_chat", "test_chat_languages", "test_chat_questions", "test_followup"}


@pytest.fixture(scope="module", autouse=True)
def nothing_reused(request):
    """Those files look at what each call was sent, so nothing is taken from an earlier call. test_reuse.py is about that."""
    import reuse
    with pytest.MonkeyPatch.context() as m:
        if request.module.__name__.split(".")[-1] in ASK_EVERY_TIME:
            m.setattr(reuse.Kept, "reading", lambda *a: None)
            m.setattr(reuse.Kept, "wording", lambda *a: None)
        yield


@pytest.fixture
def env(tmp_path):
    """test_judgment.World in its own folder, with the fake model's prompts kept."""
    from test_judgment import World
    e = World().build(tmp_path / "world")
    with e.recording():
        yield e
    e.close()
