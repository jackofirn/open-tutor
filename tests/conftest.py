from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from open_tutor import courses, store
from open_tutor.web import create_app


@pytest.fixture(autouse=True)
def own_folder(tmp_path, monkeypatch):
    """Every test gets an empty record and no settings from the computer it runs on."""
    for name in ("PROVIDER", "API_KEY", "BASE_URL", "MODEL", "COURSES", "HOSTS"):
        monkeypatch.delenv(f"OPEN_TUTOR_{name}", raising=False)
    monkeypatch.setenv("OPEN_TUTOR_DATA", str(tmp_path / "data"))


class Clock:
    def __init__(self):
        self.now = datetime(2030, 3, 4, 10, 0)

    def __call__(self):
        return self.now

    def days(self, n):
        self.now += timedelta(days=n)


@pytest.fixture
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(store, "now", c)
    return c


@pytest.fixture
def mechanics():
    return courses.load_all()[0]["mechanics"]


@pytest.fixture
def client():
    return TestClient(create_app(), base_url="http://127.0.0.1")
