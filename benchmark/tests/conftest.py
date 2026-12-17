"""Gives tests of the provided users a clear message without their data."""

from __future__ import annotations

import pytest


@pytest.fixture
def provided_data() -> str:
    from benchmark.data import DataMissing, provided_export

    try:
        return provided_export("u1")
    except DataMissing as missing:
        pytest.skip("NOT CHECKED, the provided exports are missing: %s" % missing)
