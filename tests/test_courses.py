import sympy as sp
import pytest

from open_tutor import courses
from open_tutor.mathcheck import MathError

FOUND, PROBLEMS = courses.load_all([courses.config.BUILTIN_COURSES])


def test_sample_courses_load_and_pass_every_check():
    assert PROBLEMS == [] and set(FOUND) == {"mechanics", "linear-algebra"}
    for c in FOUND.values():
        assert len(c.questions) == 12
        assert courses.check(c) == []


def test_every_sample_answer_is_worked_out_again_here():
    """The answers again, from the numbers in the question text, using SymPy directly and not the app's checker."""
    t, v, d, a, k, th, x = sp.symbols("t v d a k theta x", positive=True)
    g = sp.Rational(98, 10)
    A = sp.Matrix([[4, 1], [2, 3]])
    B = sp.Matrix([[2, 0], [1, 3]])
    lam = sp.Symbol("lam")
    speed = sp.integrate(sp.Rational(3, 2), (x, 0, t)) + 3
    worked = {
        "tram-velocity": sp.solve(24 * v - 180, v)[0],
        "scooter-distance": sp.integrate(speed, (t, 0, 4)),
        "speed-after-distance": (a * t).subs(t, sp.solve(a * t**2 / 2 - d, t)[0]),
        "pulled-crate": sp.solve(12 * a - (50 - 14), a)[0],
        "sliding-box": sp.Rational(3, 10) * 5 * g,
        "steady-slide": sp.solve(sp.sin(th) - x * sp.cos(th), x)[0],
        "pushed-cart": sp.solve(sp.Rational(1, 2) * 2 * v**2 - 6 * 3, v)[0],
        "carts-stick": sp.solve((3 + 1) * v - 3 * 4, v)[0],
        "reduce-two-by-three": sp.Matrix([[1, 2, 5], [3, 7, 17]]).rref()[0].tolist(),
        "solve-a-pair": list(sp.Matrix([[1, 1], [2, -1]]).solve(sp.Matrix([7, 2]))),
        "plane-basis": [list(n) for n in sp.Matrix([[1, 2, -1]]).nullspace()],
        "multiply-two-by-two": (sp.Matrix([[1, 2], [0, 3]]) * sp.Matrix([[4, 1], [2, 5]])).tolist(),
        "small-determinant": sp.Matrix([[3, 5], [2, 4]]).det(),
        "determinant-with-k": sp.Matrix([[k, 2], [3, k]]).det(),
        "find-eigenvalues": sp.roots(A.charpoly(lam).as_expr(), lam, multiple=True),
        "eigenvector-for-five": list((A - 5 * sp.eye(2)).nullspace()[0]),
        "eigenvector-triangular": list((B - 2 * sp.eye(2)).nullspace()[0]),
    }
    u, w = sp.Matrix([1, 0, 2]), sp.Matrix([2, 1, 5])
    kinetic = [sp.Rational(1, 2) * s**2 for s in (1, 2)]                       # same mass, speeds 1 and 2
    before, after = sp.Rational(1, 2) * (1 + 1), 0                            # masses 1 and 1, velocities 1 and -1
    vec = sp.Matrix([1, 2])                                                   # A = [[1,1],[2,2]] scales it by 3
    three = sp.Matrix([[1, 1], [2, 2]])
    facts = {
        "falling-line": sp.diff(5 - 2 * t, t) == -2,                          # constant and negative
        "slowing-lift": sp.solve(x - 10 - 1 * (-2), x)[0] < 10,               # push - weight = m a, with a < 0
        "braking-distance": kinetic[1] / kinetic[0] == 4,
        "what-is-kept": 1 * 1 + 1 * -1 == 2 * 0 and after < before,
        "three-vectors": 2 * u + sp.Matrix([0, 1, 1]) == w,
        "product-shape": (sp.zeros(2, 3) * sp.zeros(3, 4)).shape == (2, 4),
        "apply-twice": three * vec == 3 * vec and three * (three * vec) == 9 * vec,
    }
    letters = {"falling-line": "B", "slowing-lift": "C", "braking-distance": "C", "what-is-kept": "B",
               "three-vectors": "C", "product-shape": "B", "apply-twice": "C"}
    questions = {q.id: q for c in FOUND.values() for q in c.questions.values()}
    assert set(worked) | set(facts) == set(questions)
    assert all(facts.values())
    for name, letter in letters.items():
        assert questions[name].answer == letter
    for name, value in worked.items():
        text = str(value).strip("[]") if questions[name].kind == "set" else str(value)
        assert courses.grade(questions[name], text), (name, text)


def test_every_wrong_choice_has_feedback():
    for c in FOUND.values():
        for q in c.questions.values():
            assert set(q.feedback) == set(q.choices) - ({q.answer} if q.choices else set())


def test_a_unit_may_be_typed(mechanics):
    q = mechanics.questions["tram-velocity"]
    assert courses.grade(q, "7.5 m/s") and not courses.grade(q, "75")
    with pytest.raises(MathError):
        courses.grade(q, "7.5 km")


def write(folder, question="topics: [one]\nkind: number\nanswer: '2'", body="How many?\n\n## Solution\nTwo."):
    (folder / "topics" / "1-start").mkdir(parents=True)
    (folder / "questions").mkdir()
    (folder / "course.md").write_text("---\ntitle: Mine\n---\nHello", encoding="utf-8")
    (folder / "topics" / "1-start" / "1-one.md").write_text("---\ntitle: One\n---\nNotes", encoding="utf-8")
    (folder / "questions" / "q.md").write_text(f"---\n{question}\n---\n{body}", encoding="utf-8")


def test_your_own_course_is_found(tmp_path, monkeypatch):
    monkeypatch.setenv("OPEN_TUTOR_COURSES", str(tmp_path / "mine"))
    write(tmp_path / "mine" / "counting")
    found, problems = courses.load_all()
    assert found["counting"].title == "Mine" and not problems


@pytest.mark.parametrize("question, body, message", [
    ("topics: [two]\nkind: number\nanswer: 2", "a\n## Solution\nb", "unknown topic"),
    ("topics: [one]\nkind: essay\nanswer: 2", "a\n## Solution\nb", "kind must be"),
    ("topics: [one]\nkind: number\nanswer: 2", "no solution", "needs text"),
    ("topics: [one]\nkind: choice\nanswer: C\nchoices: {A: x, B: y}", "a\n## Solution\nb", "must be one of them"),
    ("topics: [one", "a", "valid YAML"),
])
def test_broken_courses_are_reported_not_loaded(tmp_path, question, body, message):
    write(tmp_path / "bad", question, body)
    found, problems = courses.load_all([tmp_path])
    assert not found and message in problems[0]


def test_check_catches_a_wrong_key(tmp_path):
    write(tmp_path / "bad", "topics: [one]\nkind: number\nanswer: 2\nverify: 1 + 2")
    assert any("doesn't agree" in p for p in courses.check(courses.load(tmp_path / "bad")))
