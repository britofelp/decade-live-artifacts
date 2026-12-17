"""Where the exports are. The provided users' folder is a setting: BENCHMARK_DATA, else data/openfinance."""

from __future__ import annotations

import glob
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SETTING = "BENCHMARK_DATA"


class DataMissing(Exception):
    pass


def data_root() -> str:
    return os.environ.get(SETTING) or os.path.join(os.path.dirname(HERE), "data", "openfinance")


def provided_export(user: str) -> str:
    """u1 -> the folder that holds accounts.json and the rest."""
    pattern = os.path.join(
        data_root(), "openfinance-" + user[1:], "connection_raw_snapshot", "*", "*", "*"
    )
    found = sorted(f for f in glob.glob(pattern) if os.path.isdir(f))
    if not found:
        raise DataMissing(
            "no export for %s under %s. Set %s to the folder that holds openfinance-1, -2 and -3"
            % (user, data_root(), SETTING)
        )
    return found[0]


def export_for(user: str) -> str:
    return provided_export(user) if user[0] == "u" else os.path.join(HERE, "users", user, "export")
