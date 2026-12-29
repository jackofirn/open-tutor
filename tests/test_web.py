import re

import pytest

from open_tutor import cli, courses, store

URL = "/c/mechanics/q/tram-velocity"


def test_every_page_opens(client):
    assert client.get("/healthz").json() == {"ok": True}
    assert "Introductory mechanics" in client.get("/").text
    for c in courses.load_all()[0].values():
        assert client.get(f"/c/{c.id}").status_code == 200
        for t in c.topics:
            r = client.get(f"/c/{c.id}/t/{t}")
            assert r.status_code == 200 and "\\(" not in r.text and "\\[" not in r.text
        for q in c.questions.values():
            r = client.get(f"/c/{c.id}/q/{q.id}")
            assert r.status_code == 200 and "Solution</h2>" not in r.text
    for path in ("/c/nope", "/c/mechanics/t/nope", "/c/mechanics/q/nope", "/c/..%2f..", "/nothing"):
        assert client.get(path).status_code == 404


def test_studying_without_any_ai(client):
    r = client.get("/c/mechanics/next")
    assert r.url.path.startswith("/c/mechanics/q/")
    assert client.post(f"{URL}/solution").status_code == 403          # try first
    assert "Which two quantities" in client.post(f"{URL}/hint").text
    r = client.post(f"{URL}/answer", data={"answer": "seven"})
    assert r.status_code == 422 and store.attempts("mechanics") == []   # unreadable isn't wrong
    r = client.post(f"{URL}/answer", data={"answer": "9"})
    assert "Not right yet" in r.text and "Solution</h2>" not in r.text
    assert "Solution</h2>" in client.post(f"{URL}/solution").text
    r = client.post(f"{URL}/answer", data={"answer": "7.5 m/s"})
    assert "Right." in r.text and "Counted as solved with help" in r.text
    assert client.post(f"{URL}/ask", data={"text": "hi"}).status_code == 409
    assert "tram-velocity" in client.get("/c/mechanics/export").text


def test_choice_feedback(client):
    r = client.post("/c/mechanics/q/falling-line/answer", data={"answer": "A"})
    assert "get flatter" in r.text
    assert client.post("/c/mechanics/q/falling-line/answer", data={"answer": "Z"}).status_code == 422


def test_notes(client):
    page = client.post("/c/mechanics/t/friction/notes", data={"text": "N isn't <b>mg</b>"}).text
    assert "&lt;b&gt;mg" in page
    action = re.search(r'action="(/c/mechanics/t/friction/notes/\d+/delete)"', page)[1]
    assert "&lt;b&gt;mg" not in client.post(action).text


def test_other_sites_cannot_use_the_server(client):
    assert client.get("/", headers={"host": "evil.example"}).status_code == 400
    r = client.post(f"{URL}/answer", data={"answer": "7.5"}, headers={"origin": "http://evil.example"})
    assert r.status_code == 403 and store.attempts("mechanics") == []
    assert client.post(f"{URL}/answer", data={"answer": "7.5"}, headers={"origin": "http://127.0.0.1"}).status_code == 200
    assert "script-src 'self'" in client.get("/").headers["content-security-policy"]


@pytest.mark.parametrize("args, code", [(["check"], 0), (["export", "mechanics"], 0), (["export", "nope"], 1)])
def test_commands(args, code, capsys):
    if args[0] == "export":
        with capsys.disabled():
            assert cli.main(args) == code
    else:
        assert cli.main(args) == code
        assert "ok  mechanics" in capsys.readouterr().out
