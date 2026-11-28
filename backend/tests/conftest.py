"""Isolated application clients; no datasets or network access required."""

import pytest
from fastapi.testclient import TestClient
from backend.app.config import Settings
from backend.app.main import create_app


@pytest.fixture
def settings(monkeypatch):
    import os
    for key in list(os.environ):
        if key.startswith("CUTOFF_"):
            monkeypatch.delenv(key)
    return Settings(_env_file=None)


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as test_client:
        yield test_client
