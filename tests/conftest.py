"""Shared pytest set-up. Registers the markers, and wraps the invented
person of world.py as a fixture."""
import socketserver

import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: takes over about 5 seconds; leave out with -m 'not slow'")


@pytest.fixture(scope="session", autouse=True)
def quick_server_stop():
    """BaseServer.shutdown() waits for the next poll, 0.5 s by default, and every run of cli.py stops one server.
    Poll every 5 ms in tests: the waiting was most of the suite's time. Nothing else about the server changes."""
    real = socketserver.BaseServer.serve_forever
    with pytest.MonkeyPatch.context() as m:
        m.setattr(socketserver.BaseServer, "serve_forever", lambda self, poll_interval=0.005: real(self, poll_interval))
        yield


# One page shared by many tests, where the fake model says something else each time to the same question.
ASK_EVERY_TIME = {
    "test_conversation", "test_conversation_languages", "test_question_set", "test_views_from_answers"}


@pytest.fixture(scope="module", autouse=True)
def nothing_reused(request):
    """Those files look at what each call was sent, so nothing is taken from an earlier call. test_reused_answers.py is about that."""
    from cashflow.chat import reuse
    with pytest.MonkeyPatch.context() as m:
        if request.module.__name__.split(".")[-1] in ASK_EVERY_TIME:
            m.setattr(reuse.Kept, "reading", lambda *a: None)
            m.setattr(reuse.Kept, "wording", lambda *a: None)
        yield


@pytest.fixture
def env(tmp_path):
    """world.World in its own folder, with the fake model's prompts kept."""
    from world import World
    e = World().build(tmp_path / "world")
    with e.recording():
        yield e
    e.close()
