"""The browser the tests start: none is left running when it cannot be used."""

import browser
import pytest


def test_a_browser_that_does_not_answer_is_closed(tmp_path, monkeypatch):
    chrome = browser.find()
    if not chrome:
        pytest.skip("no Chrome found")
    started = []

    def silent(self):
        started.append(self.process)
        raise TimeoutError("Chrome did not answer")

    monkeypatch.setattr(browser.Page, "_attach", silent)
    with pytest.raises(TimeoutError):
        browser.Page(chrome, tmp_path / "chrome")
    assert started[0].poll() is not None
