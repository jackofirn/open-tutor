"""Work out what the student knows. Everything here is computed from the list of attempts; nothing is stored,
and neither the student nor a language model can set a level. The rules are explained in docs/ALGORITHM.md."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from . import store
from .courses import Course, Question

LEVELS = ["not started", "learning", "assisted", "independent", "retained"]
RETAIN_DAYS = 2             # two unaided successes at least this far apart make a topic "retained"
REVIEW_DAYS = [1, 3, 7]     # wait before each review


@dataclass
class State:
    level: str = "not started"
    mistake: bool = False           # a wrong answer not yet followed by an unaided right one
    due: date | None = None         # next review
    step: int = 0                   # which review comes next
    last: date | None = None
    first_alone: date | None = None
    last_alone: date | None = None

    @property
    def score(self) -> int:
        return LEVELS.index(self.level)


def _apply(s: State, outcome: str, day: date) -> None:
    """Move one topic's state on by one attempt. `outcome` is wrong, helped or alone."""
    was_due = s.due is not None and day >= s.due
    s.last = day
    if outcome == "wrong":
        s.mistake, s.step, s.due = True, 0, day + timedelta(days=REVIEW_DAYS[0])
    elif outcome == "helped":
        if was_due or s.score == 0:
            s.due = day + timedelta(days=REVIEW_DAYS[0])
    else:
        if s.first_alone is None:
            s.step, s.due = 0, day + timedelta(days=REVIEW_DAYS[0])
        elif was_due:
            s.step += 1
            s.due = day + timedelta(days=REVIEW_DAYS[s.step]) if s.step < len(REVIEW_DAYS) else None
        s.mistake = False
        s.first_alone, s.last_alone = s.first_alone or day, day
    best = max(s.score, {"wrong": 1, "helped": 2, "alone": 3}[outcome])
    if s.first_alone:
        best = 4 if (s.last_alone - s.first_alone).days >= RETAIN_DAYS else 3
    s.level = LEVELS[min(best, 2) if s.mistake else best]


def states(course: Course, attempts: list[dict] | None = None) -> dict[str, State]:
    """Replay every attempt, oldest first."""
    out = {t: State() for t in course.topics}
    seen: dict[str, date] = {}
    for a in store.attempts(course.id) if attempts is None else attempts:
        q = course.questions.get(a["question"])
        if not q:
            continue
        day = date.fromisoformat(a["at"][:10])
        # A second try at the same question on the same day isn't unaided: the first try's feedback helped.
        helped = a["help"] or seen.get(q.id) == day
        seen[q.id] = day
        for t in q.topics:
            _apply(out[t], "wrong" if not a["correct"] else "helped" if helped else "alone", day)
    return out


def next_question(course: Course) -> tuple[Question, str] | None:
    """What to do now and why: due reviews, then open mistakes, then new topics in order. None = done for today."""
    st, today = states(course), store.now().date()
    last = {a["question"]: a["at"] for a in store.attempts(course.id)}

    def pick(topic: str) -> Question | None:
        qs = [q for q in course.questions_for(topic) if last.get(q.id, "")[:10] != today.isoformat()]
        return min(qs, key=lambda q: last.get(q.id, ""), default=None)

    due = sorted((t for t, s in st.items() if s.due and s.due <= today), key=lambda t: st[t].due)
    retry = [t for t, s in st.items() if s.mistake]
    new = [t for t, s in st.items() if s.score < 3 and not s.mistake
           and all(st[n].score >= 2 for n in course.topics[t].needs)]
    for topics, why in ((due, "Review"), (retry, "Another try at a topic you missed"), (new, "New topic")):
        for t in topics:
            if q := pick(t):
                name = "Keep going" if why == "New topic" and st[t].score else why
                return q, f"{name}: {course.topics[t].title}"
    return None


def summary(course: Course) -> dict:
    st = states(course)
    today = store.now().date()
    return {"states": st, "due": [t for t, s in st.items() if s.due and s.due <= today],
            "percent": round(100 * sum(s.score for s in st.values()) / (4 * len(st))),
            "counts": {k: sum(s.level == k for s in st.values()) for k in LEVELS}}


def export(course: Course) -> str:
    """The whole record as one Markdown file, to keep or to hand to another tutor."""
    s = summary(course)
    out = [f"# {course.title}: progress on {store.now():%Y-%m-%d}\n", "| Topic | Level | Next review |", "|---|---|---|"]
    out += [f"| {course.topics[t].title} | {x.level}{' (open mistake)' if x.mistake else ''} | {x.due or '-'} |"
            for t, x in s["states"].items()]
    out.append("\n## Attempts\n")
    out += [f"- {a['at'][:16].replace('T', ' ')} `{a['question']}`: {'right' if a['correct'] else 'wrong'}"
            f"{', with help' if a['help'] else ''}, answered `{' '.join(a['answer'].split()).replace('`', '')}`"
            for a in store.attempts(course.id)]
    out.append("\n## My notes\n")
    out += [f"- {course.topics[n['topic']].title if n['topic'] in course.topics else n['topic']}: "
            + " ".join(n["text"].split()) for n in store.notes(course.id)]
    return "\n".join(out) + "\n"
