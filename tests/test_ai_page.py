"""Turning the AI tutor on and off on the page. Nothing here uses the network."""
import os

import pytest
from fastapi.testclient import TestClient

from open_tutor import config
from open_tutor.web import create_app

LOCAL = {"kind": "openai", "model": "small", "url": "http://localhost:11434/v1"}


@pytest.fixture
def web(tmp_path, monkeypatch):
    for k in config.AI:
        monkeypatch.delenv(f"OPEN_TUTOR_{k}", raising=False)
    monkeypatch.setenv("OPEN_TUTOR_DATA", str(tmp_path))
    return TestClient(create_app(), base_url="http://127.0.0.1")


def test_on_kept_and_off(web, tmp_path):
    assert "turn on" in web.get("/").text
    text = web.post("/ai", data={**LOCAL, "key": "secret-1"}).text
    assert "AI tutor: small" in text and "secret-1" not in text
    if os.name == "posix":
        assert (tmp_path / "ai.json").stat().st_mode & 0o077 == 0
    assert "AI tutor: small" in TestClient(create_app(), base_url="http://127.0.0.1").get("/").text
    assert "AI tutor: off" in web.post("/ai", data={"off": "1"}).text
    assert "secret-1" not in (tmp_path / "ai.json").read_text()


def test_a_saved_key_stays_with_its_service(web):
    web.post("/ai", data={**LOCAL, "key": "secret-1"})
    web.post("/ai", data={**LOCAL, "model": "other"})
    assert config.saved_ai()["API_KEY"] == "secret-1"
    web.post("/ai", data={**LOCAL, "url": "http://127.0.0.1:9/v1"})
    assert config.saved_ai()["API_KEY"] == ""


@pytest.mark.parametrize("bad", [{"model": ""}, {"url": "nonsense"}, {"url": ""}, {"kind": "anthropic"}, {"kind": "x"}])
def test_mistakes_change_nothing(web, tmp_path, bad):
    assert web.post("/ai", data={**LOCAL, **bad}).status_code == 400
    assert not (tmp_path / "ai.json").exists()


def test_only_from_this_computer(web):
    away = TestClient(web.app, base_url="http://127.0.0.1", client=("10.0.0.7", 5000))
    assert away.get("/ai").status_code == 404 and away.post("/ai", data=LOCAL).status_code == 404
    assert "turn on" not in away.get("/").text


def test_environment_settings_win(web, monkeypatch):
    web.post("/ai", data=LOCAL)
    monkeypatch.setenv("OPEN_TUTOR_API_KEY", "from-outside")
    monkeypatch.setenv("OPEN_TUTOR_MODEL", "outside")
    fresh = TestClient(create_app(), base_url="http://127.0.0.1")
    assert "AI tutor: outside" in fresh.get("/").text and fresh.get("/ai").status_code == 404
