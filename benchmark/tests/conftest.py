"""Puts the repo root on the path, and gives tests of the provided users a clear message without their data."""

from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


@pytest.fixture
def provided_data() -> str:
    from benchmark.data import DataMissing, provided_export

    try:
        return provided_export("u1")
    except DataMissing as missing:
        pytest.skip("NOT CHECKED, the provided exports are missing: %s" % missing)
