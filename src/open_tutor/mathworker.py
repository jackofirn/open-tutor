"""The maths process: reads one JSON request on stdin, prints one JSON result, and exits.

`mathcheck.py` starts this file with `python -I`, an empty environment and a time limit. It rebuilds the
tree from `mathparse.py` using only the operations listed here, and refuses numbers and matrices that
would grow too large before computing them. On Linux and macOS the system also limits CPU time, memory, and file
writes. There is no `eval`, `sympify` or `parse_expr` anywhere: those can run code.
"""
import json
import sys

import sympy as sp

MAX_BITS = 4000      # largest whole number, in bits (about 1200 digits)
MAX_SIDE = 6         # largest matrix side
MAX_POWER = 200
FUNCS = {"sqrt": sp.sqrt, "exp": sp.exp, "ln": sp.log, "log": sp.log, "abs": sp.Abs, "sin": sp.sin, "cos": sp.cos,
         "tan": sp.tan, "asin": sp.asin, "acos": sp.acos, "atan": sp.atan, "sinh": sp.sinh, "cosh": sp.cosh,
         "tanh": sp.tanh}
CONSTS = {"pi": sp.pi, "e": sp.E, "i": sp.I}


class Refused(ValueError):
    pass


def limit_process():
    """Belt and braces under the size checks. Windows has no `resource` module; the time limit still applies."""
    try:
        import resource
    except ImportError:
        return
    for name, value in (("RLIMIT_CPU", 6), ("RLIMIT_AS", 1024 ** 3), ("RLIMIT_FSIZE", 0), ("RLIMIT_CORE", 0)):
        try:
            hard = resource.getrlimit(getattr(resource, name))[1]
            value = value if hard == resource.RLIM_INFINITY else min(value, hard)
            resource.setrlimit(getattr(resource, name), (value, value))
        except (AttributeError, ValueError, OSError):
            pass


def small(x):
    if isinstance(x, sp.Rational) and max(int(x.p).bit_length(), int(x.q).bit_length()) > MAX_BITS:
        raise Refused("That number is too large.")
    return x


def scalar(x):
    if isinstance(x, (list, sp.MatrixBase)):
        raise Refused("I expected a single value there, not a list or matrix.")
    return x


def matrix(x):
    """A list of numbers is a column; a list of lists is a matrix, row by row."""
    if isinstance(x, sp.MatrixBase):
        return x
    if not isinstance(x, list):
        raise Refused("I expected a list or matrix such as [[1, 2], [3, 4]].")
    rows = [r if isinstance(r, list) else [r] for r in x]
    if len(rows) > MAX_SIDE or any(len(r) != len(rows[0]) for r in rows) or not 0 < len(rows[0]) <= MAX_SIDE:
        raise Refused(f"Matrix rows must have equal lengths, at most {MAX_SIDE} by {MAX_SIDE}.")
    return sp.Matrix([[scalar(c) for c in r] for r in rows])


def power(a, b):
    if isinstance(a, (list, sp.MatrixBase)):
        a, b = matrix(a), scalar(b)
        if not (b.is_Integer and 0 <= b <= 10 and a.rows == a.cols):
            raise Refused("Matrix powers must be whole numbers from 0 to 10.")
        return a ** b
    scalar(b)
    if b.is_number:
        size = abs(sp.N(b, 8))
        if not size <= MAX_POWER:
            raise Refused("That power is too large.")
        if a.is_Rational and max(int(a.p).bit_length(), int(a.q).bit_length()) * (int(size) + 1) > MAX_BITS:
            raise Refused("That number is too large.")
        if a == 0 and not (b.is_positive or b == 0):
            raise Refused("That divides by zero.")
    return a ** b


def build(t):
    if not isinstance(t, list) or not t:
        raise Refused("I can't read that.")
    op, args = t[0], t[1:]
    if op == "num":
        text = str(args[0])
        exp = text.lower().partition("e")[2]
        if len(text) > 400 or (exp and abs(int(exp)) > 300):
            raise Refused("That number is too large.")
        return small(sp.Rational(text))
    if op == "name":
        return CONSTS[args[0]] if args[0] in CONSTS and args[0] not in VARIABLES else sp.Symbol(args[0])
    if op == "list":
        if len(args) > MAX_SIDE:
            raise Refused(f"Lists can have at most {MAX_SIDE} entries.")
        vals = [build(a) for a in args]
        return [v.tolist() if isinstance(v, sp.MatrixBase) else v for v in vals]
    if op == "neg":
        v = build(args[0])
        return -matrix(v) if isinstance(v, (list, sp.MatrixBase)) else -v
    if op == "call":
        return call(args[0], [build(a) for a in args[1:]])
    if op not in ("+", "-", "*", "/", "^"):
        raise Refused("I can't read that.")
    a, b = build(args[0]), build(args[1])
    if op == "^":
        return power(a, b)
    big = [isinstance(v, (list, sp.MatrixBase)) for v in (a, b)]
    if big[0]:
        a = matrix(a)
    if big[1]:
        b = matrix(b)
    if op in "+-" and big[0] != big[1]:
        raise Refused("A number and a matrix can't be added.")
    if op in "+-" and big[0] and a.shape != b.shape:
        raise Refused("Those matrices have different shapes.")
    if op == "*" and all(big) and a.cols != b.rows:
        raise Refused("Those matrix shapes can't be multiplied.")
    if op == "/":
        if big[1]:
            raise Refused("You can't divide by a matrix.")
        if b == 0:
            raise Refused("That divides by zero.")
        return a / b if big[0] else small(a / b)
    out = a + b if op == "+" else a - b if op == "-" else a * b
    return out if isinstance(out, sp.MatrixBase) else small(out)


def call(name, args):
    if name in FUNCS:
        x = scalar(args[0])
        if x.is_number and not abs(sp.N(x, 8)) <= 10 ** 6 and name not in ("sqrt", "ln", "log", "abs"):
            raise Refused(f"The value inside {name}() is too large.")
        if name in ("ln", "log") and x == 0:
            raise Refused("The logarithm of zero isn't defined.")
        return FUNCS[name](x)
    if name == "factorial":
        n = scalar(args[0])
        if not (n.is_Integer and 0 <= n <= 170):
            raise Refused("factorial() takes a whole number from 0 to 170.")
        return sp.factorial(n)
    if name == "diff":
        if not isinstance(args[1], sp.Symbol):
            raise Refused("diff() takes an expression and a variable, like diff(x^2, x).")
        return sp.diff(scalar(args[0]), args[1])
    m = matrix(args[0])
    if name in ("det", "inv"):
        if m.rows != m.cols:
            raise Refused(f"{name}() needs a square matrix.")
        d = m.det()
        if name == "det":
            return d
        if sp.simplify(d) == 0:
            raise Refused("That matrix has no inverse.")
        return m.inv()
    if name in ("rref", "rank"):
        return m.rref()[0] if name == "rref" else sp.Integer(m.rank())
    if name == "transpose":
        return m.T
    raise Refused("I can't read that.")


def number(x):
    v = sp.N(scalar(x), 30)
    if not v.is_number or v.has(sp.nan, sp.zoo, sp.oo, -sp.oo):
        raise Refused("That isn't a number.")
    return v


def near(a, b, tol=1e-9):
    return bool(abs(a - b) <= tol * max(1, abs(a), abs(b)))


def same(a, b, positive):
    """Equal formulas agree at every point. Compare them at eight fixed, unremarkable points."""
    d = scalar(a) - scalar(b)
    if d == 0:
        return True
    names = sorted(a.free_symbols | b.free_symbols, key=str)
    used = 0
    for k in range(8 if names else 1):
        at = {s: sp.Rational((37 + 101 * k + 53 * j) % 397 + 11, 131) * (1 if positive or not (k >> j % 3) & 1 else -1)
              for j, s in enumerate(names)}
        x, y = sp.N(a.subs(at), 30), sp.N(b.subs(at), 30)
        if any(v.has(sp.nan, sp.zoo, sp.oo) or not v.is_number for v in (x, y)):
            continue
        used += 1
        if not near(x, y):
            return False
    if not used:
        raise Refused("I couldn't compare those.")
    return True


def flat(m):
    return sp.Matrix(list(m)) if 1 in m.shape else m


def vectors(x):
    """One vector, or a list of vectors, as the columns of a matrix."""
    if isinstance(x, sp.MatrixBase):
        x = x.tolist()
    if not isinstance(x, list):
        raise Refused("I expected a vector such as [1, 2], or several: [1, 0], [0, 1].")
    return matrix(x if isinstance(x[0], list) else [x]).T


def compare(kind, a, b, req):
    if kind == "number":
        x, y = number(a), number(b)
        tol = float(req.get("tolerance", 0.01))
        return bool(abs(x - y) <= tol * (abs(y) if y else 1) + 1e-12)
    if kind == "expression":
        return same(scalar(a), scalar(b), req.get("positive"))
    if kind == "matrix":
        x, y = flat(matrix(a)), flat(matrix(b))
        return x.shape == y.shape and all(same(p, q, req.get("positive")) for p, q in zip(x, y))
    if kind == "set":
        xs, ys = ([number(v) for v in (z if isinstance(z, list) else [z])] for z in (a, b))
        for x in xs:
            hit = next((k for k, y in enumerate(ys) if near(x, y)), None)
            if hit is None:
                return False
            ys.pop(hit)
        return not ys
    if kind == "basis":
        x, y = vectors(a), vectors(b)
        if x.rows != y.rows:
            return False
        r = y.rank()
        return x.cols == r and x.rank() == r and x.row_join(y).rank() == r
    raise Refused("Unknown kind of answer.")


def main():
    global VARIABLES
    limit_process()
    try:
        req = json.loads(sys.stdin.read())
        VARIABLES = req.get("variables") or []
        a = build(req["given"])
        if "expected" in req:
            out = {"equal": compare(req["kind"], a, build(req["expected"]), req)}
        else:
            value = matrix(a).tolist() if isinstance(a, (list, sp.MatrixBase)) else sp.simplify(a)
            out = {"value": str(value)[:1000]}
    except Refused as e:
        out = {"refused": str(e)}
    except (ArithmeticError, ValueError, TypeError, AttributeError, KeyError, IndexError, RecursionError,
            NotImplementedError, MemoryError):
        out = {"refused": "I couldn't work that out."}
    print(json.dumps(out))


VARIABLES = []
if __name__ == "__main__":
    main()
