"""Read courses from folders of Markdown files. The format is described in docs/COURSES.md."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import config, mathcheck

KINDS = ("choice", *mathcheck.KINDS)
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,60}")


class CourseError(ValueError):
    pass


@dataclass
class Topic:
    id: str
    title: str
    unit: str
    notes: str
    needs: list[str] = field(default_factory=list)


@dataclass
class Question:
    id: str
    title: str
    topics: list[str]
    kind: str
    prompt: str
    solution: str
    answer: str
    choices: dict[str, str] = field(default_factory=dict)
    feedback: dict[str, str] = field(default_factory=dict)
    hints: list[str] = field(default_factory=list)
    unit: str = ""
    tolerance: float = 0.01
    positive: bool = False
    variables: list[str] = field(default_factory=list)
    verify: str = ""


@dataclass
class Course:
    id: str
    title: str
    description: str
    path: Path
    topics: dict[str, Topic]             # in teaching order
    questions: dict[str, Question]

    def units(self) -> dict[str, list[Topic]]:
        out: dict[str, list[Topic]] = {}
        for t in self.topics.values():
            out.setdefault(t.unit, []).append(t)
        return out

    def questions_for(self, topic: str) -> list[Question]:
        return [q for q in self.questions.values() if topic in q.topics]


def read_md(path: Path) -> tuple[dict, str]:
    """Split a file into its YAML settings (between two --- lines) and its Markdown text."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n?(.*)", text, re.S)
    try:
        meta = (yaml.safe_load(m[1]) or {}) if m else None
    except yaml.YAMLError as e:
        raise CourseError(f"{path.name}: the settings at the top aren't valid YAML: {e}") from None
    if not isinstance(meta, dict):
        raise CourseError(f"{path.name}: the file must start with settings between two --- lines")
    return meta, m[2].strip()


def _slug(path: Path) -> str:
    slug = re.sub(r"^\d+-", "", path.stem)
    if not SLUG.fullmatch(slug):
        raise CourseError(f"{path.name}: use lowercase letters, digits and dashes in file names")
    return slug


def _list(value) -> list[str]:
    return [str(v) for v in value] if isinstance(value, list) else [str(value)] if value not in (None, "") else []


def _question(path: Path) -> Question:
    m, body = read_md(path)
    prompt, _, solution = body.partition("\n## Solution")
    kind = str(m.get("kind") or "")
    q = Question(
        id=_slug(path), title=str(m.get("title") or _slug(path)), topics=_list(m.get("topics")), kind=kind,
        prompt=prompt.strip(), solution=solution.strip(), answer=str(m.get("answer", "")).strip(),
        choices={str(k).upper(): str(v) for k, v in (m.get("choices") or {}).items()},
        feedback={str(k).upper(): str(v) for k, v in (m.get("feedback") or {}).items()},
        hints=_list(m.get("hints")), unit=str(m.get("unit") or ""), tolerance=float(m.get("tolerance", 0.01)),
        positive=bool(m.get("positive")), variables=_list(m.get("variables")), verify=str(m.get("verify") or ""),
    )
    if kind not in KINDS:
        raise CourseError(f"{path.name}: kind must be one of {', '.join(KINDS)}")
    if not q.prompt or not q.solution or not q.answer:
        raise CourseError(f"{path.name}: a question needs text, an answer and a '## Solution' part")
    if kind == "choice" and (len(q.choices) < 2 or q.answer.upper() not in q.choices):
        raise CourseError(f"{path.name}: choices must list at least two options, and the answer must be one of them")
    return q


def load(path: Path) -> Course:
    meta, about = read_md(path / "course.md")
    topics: dict[str, Topic] = {}
    for f in sorted((path / "topics").glob("*/*.md")):
        m, body = read_md(f)
        slug = _slug(f)
        if slug in topics:
            raise CourseError(f"{f.name}: two topics are called {slug}")
        unit = re.sub(r"^\d+-", "", f.parent.name).replace("-", " ").capitalize()
        topics[slug] = Topic(slug, str(m.get("title") or slug), unit, body, _list(m.get("needs")))
    questions: dict[str, Question] = {}
    for f in sorted((path / "questions").glob("*.md")):
        q = _question(f)
        if q.id in questions:
            raise CourseError(f"{f.name}: two questions are called {q.id}")
        questions[q.id] = q
    if not topics:
        raise CourseError(f"{path.name}: there are no topics (topics/<unit>/<topic>.md)")
    for q in questions.values():
        if not q.topics or (bad := [t for t in q.topics if t not in topics]):
            raise CourseError(f"question {q.id}: unknown topic {bad if q.topics else '(none given)'}")
    for t in topics.values():
        if bad := [n for n in t.needs if n not in topics]:
            raise CourseError(f"topic {t.id}: 'needs' names unknown topics {bad}")
    return Course(path.name, str(meta.get("title") or path.name), about, path, topics, questions)


def load_all(dirs: list[Path] | None = None) -> tuple[dict[str, Course], list[str]]:
    """Every readable course by id, plus a message for each one that couldn't be read."""
    found, problems = {}, []
    for d in dirs or config.course_dirs():
        for f in sorted(d.glob("*/course.md")):
            try:
                if not SLUG.fullmatch(f.parent.name):
                    raise CourseError("the folder name must use lowercase letters, digits and dashes")
                found[f.parent.name] = load(f.parent)
            except (CourseError, ValueError, TypeError, AttributeError, OSError) as e:
                problems.append(f"{f.parent.name}: {e}")
    return found, problems


def grade(q: Question, given: str) -> bool:
    """The only place an answer is judged. Raises MathError when the text can't be read."""
    given = given.strip()
    if q.kind == "choice":
        if given.upper() not in q.choices:
            raise mathcheck.MathError("Pick one of the choices.")
        return given.upper() == q.answer.upper()
    if q.unit and given.endswith(q.unit):
        given = given[:-len(q.unit)].strip()
    return mathcheck.equal(given, q.answer, q.kind, tolerance=q.tolerance, positive=q.positive, variables=q.variables)


def check(course: Course) -> list[str]:
    """Deeper checks for course writers: every answer is readable and agrees with `verify`."""
    out = []
    for q in course.questions.values():
        try:
            if not grade(q, q.answer):
                out.append(f"question {q.id}: its own answer is marked wrong")
            if q.verify and not grade(q, q.verify):
                out.append(f"question {q.id}: 'verify' ({q.verify}) doesn't agree with the answer ({q.answer})")
        except mathcheck.MathError as e:
            out.append(f"question {q.id}: {e}")
        if not q.hints:
            out.append(f"question {q.id}: has no hints")
    out += [f"topic {t}: has only {n} question(s); two are needed to practise and retest"
            for t in course.topics if (n := len(course.questions_for(t))) < 2]
    return out
