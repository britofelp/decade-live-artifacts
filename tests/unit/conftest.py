"""A unit test checks one rule in memory: opening a database, a server or a process here is an error."""

from __future__ import annotations

import multiprocessing.process
import socketserver
import sqlite3
import subprocess

import pytest


@pytest.fixture(autouse=True)
def in_memory_only(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("a unit test opens no database, server or process: move it to integration/")

    monkeypatch.setattr(sqlite3, "connect", refuse)
    monkeypatch.setattr(subprocess.Popen, "__init__", refuse)
    monkeypatch.setattr(multiprocessing.process.BaseProcess, "start", refuse)
    monkeypatch.setattr(socketserver.TCPServer, "__init__", refuse)
