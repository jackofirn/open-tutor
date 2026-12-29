"""The `open-tutor` command."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, config, courses, mastery


def _serve(a) -> int:
    import uvicorn

    from .web import create_app
    if a.host not in ("127.0.0.1", "localhost", "::1"):
        print("Warning: there is no login, so anyone who can reach this address can use it. "
              "Set OPEN_TUTOR_HOSTS to the name you will type in the browser.", file=sys.stderr)
    print(f"Open Tutor: http://{a.host}:{a.port}  (Ctrl+C stops it; progress is kept in {config.data_dir()})", flush=True)
    uvicorn.run(create_app(), host=a.host, port=a.port, log_level="warning")
    return 0


def _check(a) -> int:
    if a.folder:
        try:
            found, problems = {a.folder.resolve().name: courses.load(a.folder)}, []
        except (courses.CourseError, OSError, ValueError, TypeError, AttributeError) as e:
            found, problems = {}, [str(e)]
    else:
        found, problems = courses.load_all()
    for p in problems:
        print(f"PROBLEM  {p}")
    for c in found.values():
        bad = courses.check(c)
        problems += bad
        for p in bad:
            print(f"PROBLEM  {c.id}: {p}")
        print(f"{'ok' if not bad else 'checked'}  {c.id}: {len(c.topics)} topics, {len(c.questions)} questions")
    return 1 if problems else 0


def _export(a) -> int:
    c = courses.load_all()[0].get(a.course)
    if not c:
        print(f"There is no course called {a.course}.", file=sys.stderr)
        return 1
    sys.stdout.reconfigure(encoding="utf-8")
    print(mastery.export(c), end="")
    return 0


def main(argv: list[str] | None = None) -> int:
    config.load_dotenv()
    p = argparse.ArgumentParser(prog="open-tutor", description="A study app that checks your answers in code.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command")
    s = sub.add_parser("serve", help="start the web page (the default)")
    for q in (p, s):
        q.add_argument("--host", default=argparse.SUPPRESS, help="default 127.0.0.1: this computer only")
        q.add_argument("--port", type=int, default=argparse.SUPPRESS, help="default 8000")
    k = sub.add_parser("check", help="check courses for mistakes")
    k.add_argument("folder", nargs="?", type=Path, help="one course folder (default: every installed course)")
    e = sub.add_parser("export", help="print a course's progress as Markdown")
    e.add_argument("course")
    a = p.parse_args(argv)
    if a.command == "check":
        return _check(a)
    if a.command == "export":
        return _export(a)
    a.host = getattr(a, "host", "127.0.0.1")
    a.port = getattr(a, "port", 8000)
    return _serve(a)
