import pytest

from open_tutor.mathcheck import MathError, equal, evaluate


@pytest.mark.parametrize("given, expected, kind, ok", [
    ("sqrt(4) + 1", "3", "number", True),
    ("4.24", "sqrt(18)", "number", True),
    ("4.5", "sqrt(18)", "number", False),
    ("1.2*10^3", "1200", "number", True),
    ("1.2e3", "1200", "number", True),
    ("-0", "0", "number", True),
    ("(x+1)^2", "x^2 + 2x + 1", "expression", True),
    ("2x(x+1)", "2x^2 + 2x", "expression", True),
    ("-x^2", "(-x)^2", "expression", False),
    ("sin(x)^2 + cos(x)^2", "1", "expression", None),       # x isn't one of the answer's letters
    ("sqrt(x^2)", "x", "expression", False),
    ("2 sin(x) cos(x)", "sin(2x)", "expression", True),
    ("x + 0.0001", "x", "expression", False),
    ("mg", "m*g", "expression", True),
    ("√(2)·x²", "sqrt(2)x^2", "expression", True),
    ("[1, 2]", "[[1], [2]]", "matrix", True),
    ("(1, 2)", "[1, 2]", "matrix", True),
    ("[[1, 2]]", "[1, 2]", "matrix", True),
    ("[[1, 2], [3, 4]]", "[[1, 3], [2, 4]]", "matrix", False),
    ("5, 2", "2, 5", "set", True),
    ("{2, 5}", "2, 5", "set", True),
    ("2, 2", "2, 5", "set", False),
    ("2", "2, 5", "set", False),
    ("2, 2, 5", "2, 5", "set", False),
    ("[3, 3]", "[1, 1]", "basis", True),
    ("[0, 0]", "[1, 1]", "basis", False),
    ("[1, 1], [2, 2]", "[1, 1]", "basis", False),            # a spare vector
    ("[-1,1,1],[1,0,1]", "[-2,1,0],[1,0,1]", "basis", True),
    ("[-2,1,0]", "[-2,1,0],[1,0,1]", "basis", False),
])
def test_compare(given, expected, kind, ok):
    if ok is None:
        with pytest.raises(MathError):
            equal(given, expected, kind)
    else:
        assert equal(given, expected, kind) is ok


def test_positive_letters():
    assert not equal("sqrt(a)*sqrt(b)", "sqrt(a*b)")
    assert equal("sqrt(a)*sqrt(b)", "sqrt(a*b)", positive=True)


@pytest.mark.parametrize("text, value", [
    ("det([[1,2],[3,4]])", "-2"), ("rref([[2,4],[1,3]])", "[[1, 0], [0, 1]]"), ("rank([[1,2],[2,4]])", "1"),
    ("diff(x^3, x)", "3*x**2"), ("inv([[1,1],[0,1]])*[3,1]", "[[2], [1]]"), ("2^-1", "1/2"), ("2^3^2", "512"),
    ("factorial(5)", "120"), ("[[1,1],[0,1]]^3", "[[1, 3], [0, 1]]"),
])
def test_evaluate(text, value):
    assert evaluate(text) == value


@pytest.mark.parametrize("text", ["", "1 +", "(1", "2 3", "1/0", "0^-1", "[[1,2],[3]]", "[[1,2],[2,4]] + 1", "sqrt(1, 2)",
                                  "inv([[1,2],[2,4]])", "ln(0)", "det(3)", "[1,2]*[3,4]", "5 apples"])
def test_unreadable_text_gets_a_message(text):
    with pytest.raises(MathError) as e:
        evaluate(text)
    assert len(str(e.value)) > 10
