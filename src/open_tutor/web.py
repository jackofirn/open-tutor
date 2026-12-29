"""The web pages."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import config, courses, mastery, providers, render, store, tutor
from .mathcheck import MathError

HERE = Path(__file__).parent
CSP = ("default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; form-action 'self'; "
       "base-uri 'none'; frame-ancestors 'none'")
templates = Jinja2Templates(directory=str(HERE / "templates"))
templates.env.filters.update(md=render.markdown, mdi=render.inline)


def _host(value: str) -> str:
    try:
        return urlsplit(f"//{value}").hostname or ""
    except ValueError:
        return ""


def create_app(provider: providers.Provider | None = None) -> FastAPI:
    """Build the app. Pass a provider to use it instead of the configured one (the tests pass a fake)."""
    app = FastAPI(title="Open Tutor", docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    problem, given = "", provider is not None
    if provider is None:
        provider, problem = providers.from_config()
    hosts = {"localhost", "127.0.0.1", "::1"} | {h.strip().lower() for h in config.get("HOSTS").split(",") if h.strip()}

    @app.middleware("http")
    async def guard(request: Request, call_next):
        # There is no login, so other web sites must not be able to use this server through the browser.
        if _host(request.headers.get("host", "")) not in hosts:
            return PlainTextResponse("Unknown host. Add it to OPEN_TUTOR_HOSTS to allow it.", 400)
        origin = request.headers.get("origin")
        if request.method != "GET" and origin and urlsplit(origin).netloc != request.headers.get("host"):
            return PlainTextResponse("That request came from another site.", 403)
        response = await call_next(request)
        response.headers.update({"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff",
                                 "Referrer-Policy": "same-origin"})
        return response

    def may_set_ai(request: Request) -> bool:
        """Only from this computer: there is no login, and the page holds a key."""
        return not given and not config.ai_from_outside() and (request.client is not None
            and request.client.host in ("127.0.0.1", "::1", "testclient")
            and _host(request.headers.get("host", "")) in ("127.0.0.1", "::1", "localhost"))       # not through a proxy

    def page(request: Request, name: str, status: int = 200, **kw) -> HTMLResponse:
        kw |= {"can_set_ai": may_set_ai(request), "ai": provider, "ai_problem": problem, "levels": mastery.LEVELS}
        return templates.TemplateResponse(request, name, kw, status_code=status)

    def course_or_404(cid: str) -> courses.Course:
        found = courses.load_all()[0].get(cid)
        if not found:
            raise HTTPException(404, "There is no such course.")
        return found

    def item_or_404(items: dict, key: str):
        if key not in items:
            raise HTTPException(404, "There is no such page in this course.")
        return items[key]

    def question_page(request: Request, c: courses.Course, q: courses.Question, status=200, **kw) -> HTMLResponse:
        today = store.now().date().isoformat()
        tries = [a for a in store.attempts(c.id) if a["question"] == q.id and a["at"][:10] == today]
        last = tries[-1] if tries else None
        shown = bool(last and last["correct"]) or bool(tries and store.help_today(c.id, q.id, "solution"))
        st = mastery.states(c)
        return page(request, "question.html", status, course=c, q=q, last=last, solution=shown,
                    hints=q.hints[:store.help_today(c.id, q.id, "hint")], topics=[(c.topics[t], st[t]) for t in q.topics],
                    talk=store.messages(c.id, f"question:{q.id}"), ask_url=f"/c/{c.id}/q/{q.id}/ask", **kw)

    def topic_page(request: Request, c: courses.Course, t: courses.Topic, status=200, **kw) -> HTMLResponse:
        return page(request, "topic.html", status, course=c, topic=t, state=mastery.states(c)[t.id],
                    questions=c.questions_for(t.id), notes=store.notes(c.id, t.id),
                    talk=store.messages(c.id, f"topic:{t.id}"), ask_url=f"/c/{c.id}/t/{t.id}/ask", **kw)

    @app.exception_handler(HTTPException)
    async def failed(request: Request, exc: HTTPException):
        return page(request, "error.html", exc.status_code, message=exc.detail)

    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    @app.get("/")
    def home(request: Request):
        found, problems = courses.load_all()
        return page(request, "home.html", courses=[(c, mastery.summary(c)) for c in found.values()], problems=problems)

    def ai_form(request: Request, status: int = 200, error: str = "", saved: bool = False, **form) -> HTMLResponse:
        was = config.saved_ai()
        return page(request, "ai.html", status, form={**was, **form}, has_key=bool(was["API_KEY"]), error=error, saved=saved)

    @app.get("/ai")
    def ai_settings(request: Request, saved: str = ""):
        if not may_set_ai(request):
            raise HTTPException(404, "The AI tutor is set where Open Tutor was started, not on this page.")
        return ai_form(request, saved=bool(saved))

    @app.post("/ai")
    def save_ai(request: Request, kind: str = Form(""), model: str = Form(""), key: str = Form(""), url: str = Form(""),
                off: str = Form("")):
        nonlocal provider, problem
        if not may_set_ai(request):
            raise HTTPException(404, "The AI tutor is set where Open Tutor was started, not on this page.")
        was = config.saved_ai()
        new = {} if off else {"PROVIDER": kind, "MODEL": model.strip(), "API_KEY": key.strip(), "BASE_URL": url.strip()}
        if new and not key.strip() and (kind, url.strip()) == (was["PROVIDER"], was["BASE_URL"]):
            new["API_KEY"] = was["API_KEY"]          # a saved key never goes to another address
        if new:
            missing = ("Type the model's name." if not new["MODEL"] else
                       "Choose one of the services." if kind not in ("openai", "anthropic") else
                       "The address must start with http:// or https://." if new["BASE_URL"] and not new["BASE_URL"].startswith(("http://", "https://")) else
                       "This service needs a key." if not new["API_KEY"] and (kind == "anthropic" or not new["BASE_URL"]) else "")
            if missing:
                return ai_form(request, 400, missing, PROVIDER=kind, MODEL=model, BASE_URL=url)
        config.save_ai(new)
        provider, problem = providers.from_config()
        return RedirectResponse("/ai?saved=1", 303)

    @app.get("/c/{cid}")
    def course(request: Request, cid: str):
        c = course_or_404(cid)
        return page(request, "course.html", course=c, s=mastery.summary(c), next=mastery.next_question(c))

    @app.get("/c/{cid}/next")
    def next_question(cid: str):
        c = course_or_404(cid)
        found = mastery.next_question(c)
        return RedirectResponse(f"/c/{c.id}/q/{found[0].id}" if found else f"/c/{c.id}", 303)

    @app.get("/c/{cid}/export")
    def export(cid: str):
        return PlainTextResponse(mastery.export(course_or_404(cid)), media_type="text/markdown; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="{cid}-progress.md"'})

    @app.get("/c/{cid}/t/{tid}")
    def topic(request: Request, cid: str, tid: str):
        c = course_or_404(cid)
        return topic_page(request, c, item_or_404(c.topics, tid))

    @app.post("/c/{cid}/t/{tid}/notes")
    def add_note(cid: str, tid: str, text: str = Form("")):
        c = course_or_404(cid)
        item_or_404(c.topics, tid)
        if text.strip():
            store.add_note(c.id, tid, text.strip())
        return RedirectResponse(f"/c/{c.id}/t/{tid}#notes", 303)

    @app.post("/c/{cid}/t/{tid}/notes/{note_id}/delete")
    def delete_note(cid: str, tid: str, note_id: int):
        c = course_or_404(cid)
        item_or_404(c.topics, tid)
        store.delete_note(c.id, note_id)
        return RedirectResponse(f"/c/{c.id}/t/{tid}#notes", 303)

    @app.get("/c/{cid}/q/{qid}")
    def question(request: Request, cid: str, qid: str):
        c = course_or_404(cid)
        return question_page(request, c, item_or_404(c.questions, qid))

    @app.post("/c/{cid}/q/{qid}/answer")
    def answer(request: Request, cid: str, qid: str, answer: str = Form("")):
        c = course_or_404(cid)
        q = item_or_404(c.questions, qid)
        try:
            right = courses.grade(q, answer)
        except MathError as e:      # unreadable text is not an attempt
            return question_page(request, c, q, 422, unread=str(e), typed=answer[:400])
        store.add_attempt(c.id, q.id, answer.strip().upper() if q.kind == "choice" else answer.strip(), right)
        return RedirectResponse(f"/c/{c.id}/q/{q.id}#result", 303)

    @app.post("/c/{cid}/q/{qid}/hint")
    def hint(cid: str, qid: str):
        c = course_or_404(cid)
        q = item_or_404(c.questions, qid)
        if store.help_today(c.id, q.id, "hint") < len(q.hints):
            store.add_help(c.id, q.id, "hint")
        return RedirectResponse(f"/c/{c.id}/q/{q.id}#hints", 303)

    @app.post("/c/{cid}/q/{qid}/solution")
    def solution(cid: str, qid: str):
        c = course_or_404(cid)
        q = item_or_404(c.questions, qid)
        if not tutor.tried_today(c, q.id):
            raise HTTPException(403, "Answer the question first. The solution opens after your own try.")
        store.add_help(c.id, q.id, "solution")
        return RedirectResponse(f"/c/{c.id}/q/{q.id}#solution", 303)

    @app.post("/c/{cid}/{kind}/{ident}/ask")
    def ask(request: Request, cid: str, kind: str, ident: str, text: str = Form("")):
        c = course_or_404(cid)
        if kind not in ("q", "t"):
            raise HTTPException(404, "There is no such page in this course.")
        thing = item_or_404(c.questions if kind == "q" else c.topics, ident)
        show = question_page if kind == "q" else topic_page
        if not provider:
            return show(request, c, thing, 409, ask_error="No AI tutor is set up.")
        try:
            tutor.ask(provider, c, f"{'question' if kind == 'q' else 'topic'}:{ident}", text)
        except providers.ProviderError as e:
            return show(request, c, thing, 502, ask_error=str(e), asked=text)
        if kind == "q":
            store.add_help(c.id, ident, "tutor")
        return RedirectResponse(f"/c/{c.id}/{kind}/{ident}#talk", 303)

    return app
