"""A new invented person for each test, with a year of months to run."""

import pytest

from tests.helpers.person import Person


@pytest.fixture
def person(tmp_path):
    p = Person(tmp_path / "person")
    yield p
    p.close()
