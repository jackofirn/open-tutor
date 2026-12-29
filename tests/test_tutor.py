"""The tutor with a fake model, and both real providers against a fake server. Nothing here uses the network."""
import json
from html.parser import HTMLParser

import httpx
import pytest
from fastapi.testclient import TestClient

from open_tutor import mastery, providers, render, store, tutor
from open_tutor.web import create_app


class FakeModel:
    """Looks at the key through its tool, like a real model might, then answers."""
    name = "fake"

    def __init__(self, text="Think about **slope**.", tool=("get_key", {"question": "tram-velocity"})):
        self.text, self.tool, self.seen = text, tool, []

    def reply(self, system, messages, tools, call_tool):
        self.seen.append({"system": system, "messages": messages, "result": call_tool(*self.tool)})
        return self.text


URL = "/c/mechanics/q/tram-velocity"


def client_for(model):
    return TestClient(create_app(model), base_url="http://127.0.0.1")


def test_the_key_is_locked_until_an_answer_is_given(mechanics):
    model = FakeModel()
    web = client_for(model)
    assert "slope" in web.post(f"{URL}/ask", data={"text": "help"}).text
    assert "locked" in model.seen[0]["result"]["error"]
    assert "locked" in model.seen[0]["system"] and mechanics.questions["tram-velocity"].solution not in model.seen[0]["system"]
    web.post(f"{URL}/answer", data={"answer": "8"})
    web.post(f"{URL}/ask", data={"text": "why?"})
    assert model.seen[1]["result"]["answer"] == "7.5"
    assert [m["role"] for m in model.seen[1]["messages"]] == ["user", "assistant", "user"]


def test_yesterdays_answer_does_not_unlock_todays_key(clock, mechanics):
    store.add_attempt("mechanics", "tram-velocity", "7.5", True)
    assert "answer" in tutor.call_tool(mechanics, "get_key", {"question": "tram-velocity"})
    clock.days(1)
    assert "error" in tutor.call_tool(mechanics, "get_key", {"question": "tram-velocity"})


def test_the_model_cannot_change_marks_or_levels(mechanics):
    for t in tutor.TOOLS:
        args = {k: "tram-velocity" for k in t["schema"]["required"]}
        tutor.call_tool(mechanics, t["name"], args)
    assert store.attempts("mechanics") == [] and mastery.summary(mechanics)["percent"] == 0


def test_asking_first_counts_as_help(mechanics):
    web = client_for(FakeModel())
    web.post(f"{URL}/ask", data={"text": "help"})
    assert "Counted as solved with help" in web.post(f"{URL}/answer", data={"answer": "7.5"}).text


@pytest.mark.parametrize("name, args", [("nope", {}), ("get_topic", {}), ("get_topic", {"topic": "../x"}),
                                        ("get_question", {"question": 3}), ("calculate", {"expression": "open('x')"}),
                                        ("get_key", None)])
def test_bad_tool_calls_come_back_as_errors(mechanics, name, args):
    assert "error" in tutor.call_tool(mechanics, name, args)


def test_tools_that_work(mechanics):
    assert tutor.call_tool(mechanics, "calculate", {"expression": "det([[1,2],[3,4]])"}) == {"value": "-2"}
    assert tutor.call_tool(mechanics, "check_math", {"first": "2(x+1)", "second": "2x+2"}) == {"equal": True}
    assert tutor.call_tool(mechanics, "search_notes", {"text": "slope"})["found"]
    assert "7.5" not in json.dumps(tutor.call_tool(mechanics, "get_question", {"question": "tram-velocity"}))


def test_model_output_is_made_safe():
    evil = "<script>alert(1)</script> [x](javascript:alert(1)) ![y](https://example.com/?q=1) \\(\\text{<b>}</b>\\)"
    page = client_for(FakeModel(evil)).post(f"{URL}/ask", data={"text": "<img src=x>"}).text
    talk = page.split('id="talk"')[1]
    for bad in ("<script", "href=\"javascript", "<img", "<b>"):
        assert bad not in talk


def test_a_failing_model_shows_a_message_and_saves_nothing():
    class Broken(FakeModel):
        def reply(self, *a):
            raise providers.ProviderError("The AI service couldn't be reached.")
    r = client_for(Broken()).post(f"{URL}/ask", data={"text": "my question"})
    assert r.status_code == 502 and "be reached" in r.text and "my question" in r.text
    assert store.messages("mechanics", "question:tram-velocity") == []


def talk(cls, replies):
    sent = []

    def server(request):
        sent.append((request, json.loads(request.content)))
        return httpx.Response(200, json=replies[len(sent) - 1])
    p = cls("some-model", "k", "http://fake/v1", transport=httpx.MockTransport(server))
    calls = []
    out = p.reply("sys", [{"role": "user", "text": "hi"}], tutor.TOOLS, lambda n, a: calls.append((n, a)) or {"ok": 1})
    return out, calls, sent


def test_openai_style_provider():
    out, calls, sent = talk(providers.OpenAICompatible, [
        {"choices": [{"message": {"content": None, "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "get_topic", "arguments": '{"topic": "friction"}'}}]}}]},
        {"choices": [{"message": {"content": " Hello "}}]}])
    assert out == "Hello" and calls == [("get_topic", {"topic": "friction"})]
    assert str(sent[0][0].url) == "http://fake/v1/chat/completions" and sent[0][0].headers["authorization"] == "Bearer k"
    assert sent[1][1]["messages"][-1] == {"role": "tool", "tool_call_id": "c1", "content": '{"ok": 1}'}


def test_anthropic_provider():
    use = {"type": "tool_use", "id": "t1", "name": "get_topic", "input": {"topic": "friction"}}
    out, calls, sent = talk(providers.Anthropic, [{"content": [use]}, {"content": [{"type": "text", "text": "Hello"}]}])
    assert out == "Hello" and calls == [("get_topic", {"topic": "friction"})]
    assert str(sent[0][0].url) == "http://fake/v1/messages" and sent[0][0].headers["x-api-key"] == "k"
    assert sent[1][1]["messages"][-1]["content"][0]["tool_use_id"] == "t1"


@pytest.mark.parametrize("cls", [providers.OpenAICompatible, providers.Anthropic])
@pytest.mark.parametrize("response", [httpx.Response(401, text="secret detail"), httpx.Response(200, text="<html>")])
def test_service_errors_are_plain_messages(cls, response):
    p = cls("m", "k", "http://fake", transport=httpx.MockTransport(lambda r: response))
    with pytest.raises(providers.ProviderError) as e:
        p.reply("s", [{"role": "user", "text": "hi"}], [], None)
    assert "secret" not in str(e.value)


def test_no_model_is_used_unless_a_key_or_address_is_set(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "not ours")
    assert providers.from_config() == (None, "")
    monkeypatch.setenv("OPEN_TUTOR_BASE_URL", "http://localhost:11434/v1")
    assert "OPEN_TUTOR_MODEL" in providers.from_config()[1]
    monkeypatch.setenv("OPEN_TUTOR_MODEL", "some-model")
    assert isinstance(providers.from_config()[0], providers.OpenAICompatible)
    monkeypatch.setenv("OPEN_TUTOR_PROVIDER", "anthropic")
    assert "API_KEY" in providers.from_config()[1]
    monkeypatch.setenv("OPEN_TUTOR_API_KEY", "k")
    assert isinstance(providers.from_config()[0], providers.Anthropic)


@pytest.mark.parametrize("tex", [r"\text{<b>}", r"\text{<script>alert(1)</script>}", r"\text{<img src=x onerror=alert(1)>}",
                                 r"\text{<style>*{}</style>}", r"\color{red\" onclick=\"x}{y}", r"\href{javascript:x}{y}"])
def test_latex_cannot_carry_html(tex):
    found = []

    class Reader(HTMLParser):
        def handle_starttag(self, tag, attrs):
            found.append((tag, {k for k, _v in attrs}))
    Reader().feed(str(render.markdown(f"\\({tex}\\)")))
    assert found
    for tag, attrs in found:
        assert tag in {"p", "code"} | render._TAGS and attrs <= render._ATTRS


def test_ordinary_latex_becomes_mathml():
    out = str(render.markdown(r"\(\frac{1}{2} x < 3\) and \[\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}\]"))
    assert out.count("<math") == 2 and "<mfrac>" in out and "<mtable" in out and "<code>" not in out
