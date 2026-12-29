"""Hostile input for the maths checker. The claims in docs/SANDBOX.md rest on these tests."""
import ast
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

from open_tutor import mathcheck, mathparse, mathworker
from open_tutor.mathcheck import MathError, equal, evaluate

CODE = [
    "__import__('os').system('touch hacked')", "open('/etc/passwd').read()", "().__class__.__bases__[0]",
    "x.__class__", "E.func", "lambda x: x", "eval(chr(50))", "exec(1)", "Symbol('x')", "Function(x)", "sympify(1)",
    "parse_expr(1)", "lambdify(x, x)", "globals()", "getattr(1, 2)", "print(1)", "1 if 1 else 2", "[x for x in y]",
    "x := 3", "x; y", "x\\\ny", "f'{1}'", "'a' * 9", "{1: 2}", "@x", "`id`", "$(id)", "%s", "1 == 1", "x = 1",
    "ｅval(1)", "\u202e1", "\x00", "not 1", "import os",
]
BOMBS = [
    "9^9^9^9", "9^9^9", "2^(10^10)", "(2^4000)^200", "10^300*10^300*10^300*10^300*10^300", "factorial(10^7)",
    "factorial(factorial(20))", "1e999", "1e300^50", "x^(10^9)", "[[2,1],[1,2]]^1000", "[1,2,3,4,5,6,7,8,9]",
    "(" * 200 + "1" + ")" * 200, "-" * 300 + "1", "1+" * 199 + "1+1+1", "sqrt(" * 60 + "2" + ")" * 60,
    "exp(exp(exp(100)))", "sin(10^300)", "exp(exp(exp(exp(exp(x)))))", "2^2^2^2^2^2^2",
]


@pytest.mark.parametrize("text", CODE)
def test_code_never_gets_past_the_parser(text, monkeypatch):
    def no_process(_request):
        raise AssertionError("hostile text reached the maths process")
    monkeypatch.setattr(mathcheck, "_run", no_process)
    with pytest.raises(MathError):
        equal(text, "x + 1", variables=["x", "y"])
    with pytest.raises(MathError):
        evaluate(text)


@pytest.mark.parametrize("text", BOMBS)
def test_huge_work_is_stopped(text):
    start = time.monotonic()
    try:
        assert equal(text, "x + 1") is False
    except MathError:
        pass
    assert time.monotonic() - start < mathcheck.TIME_LIMIT_S + 5


@pytest.mark.parametrize("tree", [
    ["call", "eval", ["num", "1"]], ["call", "__import__", ["num", "1"]], ["num", "__import__('os')"], ["import", "os"],
    ["name", ["x"]], [], ["call"], ["+"], "x", None, {"op": "+"}, ["^", ["num", "10"], ["num", "1e300"]],
])
def test_the_worker_refuses_trees_the_parser_would_never_make(tree):
    with pytest.raises(MathError):
        mathcheck._run({"given": tree})


def test_a_hung_worker_is_killed(tmp_path, monkeypatch):
    slow = tmp_path / "slow.py"
    slow.write_text("while True: pass")
    monkeypatch.setattr(mathcheck, "_WORKER", slow)
    monkeypatch.setattr(mathcheck, "TIME_LIMIT_S", 1)
    with pytest.raises(MathError, match="too long"):
        evaluate("1+1")


def test_the_worker_gets_no_secrets(tmp_path, monkeypatch):
    spy = tmp_path / "spy.py"
    spy.write_text("import json, os; print(json.dumps({'value': sorted(os.environ)}))")
    monkeypatch.setattr(mathcheck, "_WORKER", spy)
    monkeypatch.setenv("OPEN_TUTOR_API_KEY", "secret")
    seen = evaluate("1")
    assert not [n for n in seen if "TUTOR" in n or "KEY" in n or n in ("HOME", "PATH")]


@pytest.mark.skipif(sys.platform != "linux", reason="memory limits are only dependable on Linux")
def test_memory_cpu_and_file_limits_are_real(tmp_path):
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import mathworker; mathworker.limit_process()\n"
            "import resource; print(resource.getrlimit(resource.RLIMIT_CPU)[0])\n"
            "try: open(sys.argv[2], 'wb', 0).write(b'x' * 10); print('wrote')\nexcept OSError: print('no writing')\n"
            "try: bytearray(2 * 1024 ** 3); print('got it')\nexcept MemoryError: print('no memory')\n")
    r = subprocess.run([sys.executable, "-c", code, str(Path(mathworker.__file__).parent), str(tmp_path / "f")],
                       capture_output=True, text=True, timeout=60)
    assert r.stdout.split("\n")[:3] == ["6", "no writing", "no memory"], r.stderr


def test_neither_half_uses_anything_that_runs_text():
    for module in (mathparse, mathworker):
        tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
        used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        used |= {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and ast.unparse(n) != "re.compile"}
        assert not used & {"eval", "exec", "compile", "__import__", "sympify", "S", "parse_expr", "lambdify", "nsimplify"}


def test_worker_output_is_one_json_object():
    r = subprocess.run([sys.executable, "-I", mathworker.__file__], input='{"given": ["num", "2"]}',
                       capture_output=True, text=True, timeout=60)
    assert json.loads(r.stdout) == {"value": "2"}
