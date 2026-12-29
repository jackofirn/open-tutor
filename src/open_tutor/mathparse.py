"""Turn typed maths into a small tree of lists. Nothing here ever runs the text.

This is the first half of the sandbox. The text is not Python and is never given to `eval`: only the
grammar below exists, so there is no way to write an attribute, a string, an import or a call to
anything that isn't in FUNCTIONS. The second half, `mathworker.py`, turns the tree into SymPy objects.

    sum     := term (("+" | "-") term)*
    term    := unary (("*" | "/" | nothing) unary)*      2x, 3(x+1) and (a)(b) multiply
    unary   := ("+" | "-") unary | power
    power   := atom (("^" | "**") unary)?                 right to left; -x^2 is -(x^2)
    atom    := number | name | function "(" sum, ... ")" | "(" sum, ... ")" | "[" sum, ... "]"
"""
from __future__ import annotations

import re

MAX_CHARS = 400
MAX_DEPTH = 25
FUNCTIONS = {
    "sqrt": 1, "exp": 1, "ln": 1, "log": 1, "abs": 1, "factorial": 1,
    "sin": 1, "cos": 1, "tan": 1, "asin": 1, "acos": 1, "atan": 1, "sinh": 1, "cosh": 1, "tanh": 1,
    "det": 1, "inv": 1, "transpose": 1, "rref": 1, "rank": 1, "diff": 2,
}
CONSTANTS = ("pi", "e", "i")
GREEK = ("alpha beta gamma delta epsilon theta lambda mu omega phi rho sigma tau Delta Omega").split()
SIGNS = {"−": "-", "–": "-", "·": "*", "×": "*", "÷": "/", "π": "pi", "θ": "theta", "μ": "mu", "λ": "lambda",
         "²": "^2", "³": "^3", "√": "sqrt"}

_TOKEN = re.compile(
    r"\s*(?:(?P<num>(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3}(?![0-9A-Za-z]))?)"
    r"|(?P<name>[A-Za-z][A-Za-z0-9_]*)|(?P<op>\*\*|[-+*/^(),\[\]]))")


class MathError(ValueError):
    """The text isn't maths this program can read. The message is safe to show to a student."""


def _split_name(name: str, variables: list[str] | None) -> list[str]:
    """`mg` means m*g when m and g are the variables. Unknown names are refused."""
    known = list(variables or []) + [c for c in CONSTANTS if c not in (variables or [])]
    if name in known:
        return [name]
    if variables is None:
        if name in GREEK or re.fullmatch(r"[A-Za-z](_?[0-9]{1,2})?", name):
            return [name]
        raise MathError(f"I don't know the name '{name[:20]}'. Put * between letters that multiply.")
    parts, rest = [], name
    while rest:
        hit = next((k for k in sorted(known, key=len, reverse=True) if rest.startswith(k)), None)
        if not hit:
            use = f" This question uses: {', '.join(variables)}." if variables else " This answer has no letters in it."
            raise MathError(f"I don't know the name '{name[:20]}'.{use}")
        parts.append(hit)
        rest = rest[len(hit):]
    return parts


class _Parser:
    def __init__(self, text: str, variables: list[str] | None):
        for sign, plain in SIGNS.items():
            text = text.replace(sign, plain)
        if len(text) > MAX_CHARS:
            raise MathError(f"That is too long (over {MAX_CHARS} characters).")
        self.toks: list[tuple[str, str]] = []
        self.i = self.depth = 0
        text, at = text.strip(), 0
        while at < len(text):
            m = _TOKEN.match(text, at)
            if not m:
                raise MathError(f"I can't read the character '{text[at:].strip()[:1]}' here.")
            at, kind = m.end(), m.lastgroup
            if kind == "name" and m[kind] not in FUNCTIONS:
                self.toks += [("name", n) for n in _split_name(m[kind], variables)]
            else:
                self.toks.append((kind, m[kind]))
        if not self.toks:
            raise MathError("There is nothing to check yet.")

    def peek(self) -> str:
        return self.toks[self.i][1] if self.i < len(self.toks) else ""

    def take(self, want: str = "") -> str:
        got = self.peek()
        if not got or (want and got != want):
            raise MathError(f"I expected '{want or 'more'}' " + (f"before '{got}'." if got else "at the end."))
        self.i += 1
        return got

    def items(self, close: str) -> list:
        out = [self.sum()]
        while self.peek() == ",":
            self.take()
            out.append(self.sum())
        if close:
            self.take(close)
        return out

    def sum(self):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise MathError("That is nested too deeply.")
        left = self.term()
        while self.peek() in ("+", "-"):
            left = [self.take(), left, self.term()]
        self.depth -= 1
        return left

    def term(self):
        left = self.unary()
        while (p := self.peek()) and p not in ("+", "-", ",", ")", "]", "^", "**"):
            if p in ("*", "/"):
                left = [self.take(), left, self.unary()]
            elif self.toks[self.i][0] == "num":
                raise MathError(f"Is something missing before '{p}'?")
            else:
                left = ["*", left, self.unary()]
        return left

    def unary(self):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise MathError("That is nested too deeply.")
        if self.peek() in ("+", "-"):
            out = ["neg", self.unary()] if self.take() == "-" else self.unary()
        else:
            out = self.atom()
            if self.peek() in ("^", "**"):
                self.take()
                out = ["^", out, self.unary()]
        self.depth -= 1
        return out

    def atom(self):
        kind = self.toks[self.i][0] if self.i < len(self.toks) else ""
        tok = self.take()
        if kind == "num":
            return ["num", tok]
        if tok in FUNCTIONS and kind == "name":
            self.take("(")
            args = self.items(")")
            if len(args) != FUNCTIONS[tok]:
                raise MathError(f"{tok}() takes {FUNCTIONS[tok]} value(s).")
            return ["call", tok, *args]
        if kind == "name":
            return ["name", tok]
        if tok == "(":
            inner = self.items(")")
            return inner[0] if len(inner) == 1 else ["list", *inner]
        if tok == "[":
            return ["list", *self.items("]")]
        raise MathError(f"I didn't expect '{tok}' there.")


def parse(text: str, variables: list[str] | None = None) -> list:
    """Parse one value. Two or more values with commas between them become a list."""
    text = (text or "").strip()
    if text.startswith("{") and text.endswith("}"):
        text = text[1:-1]
    p = _Parser(text, variables)
    out = p.items("")
    if p.peek():
        raise MathError(f"I didn't expect '{p.peek()}' there.")
    return out[0] if len(out) == 1 else ["list", *out]


def names(tree) -> set[str]:
    """The variables a tree uses."""
    if tree[0] == "name":
        return {tree[1]} - set(CONSTANTS)
    return set().union(*(names(x) for x in tree[1:] if isinstance(x, list)), set())
