"""Compare typed maths with an expected answer. See docs/SANDBOX.md for what is and isn't guarded."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from .mathparse import MathError, names, parse

KINDS = ("number", "expression", "matrix", "set", "basis")
TIME_LIMIT_S = 10
_WORKER = Path(__file__).with_name("mathworker.py")
_SLOTS = threading.BoundedSemaphore(2)      # at most two maths processes at once


def _run(request: dict) -> dict:
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "TEMP", "TMP") if k in os.environ}
    env["OPENBLAS_NUM_THREADS"] = "1"
    with _SLOTS, tempfile.TemporaryDirectory(prefix="open-tutor-") as cwd:
        try:
            r = subprocess.run([sys.executable, "-I", "-B", str(_WORKER)], input=json.dumps(request), text=True,
                               capture_output=True, timeout=TIME_LIMIT_S, cwd=cwd, env=env)
            out = json.loads(r.stdout)
        except subprocess.TimeoutExpired:
            raise MathError("That took too long to work out. Try a simpler form.") from None
        except ValueError:
            raise MathError("I couldn't work that out. Try a simpler form.") from None
    if "refused" in out:
        raise MathError(out["refused"])
    return out


def equal(given: str, expected: str, kind: str = "expression", *, tolerance: float = 0.01,
          positive: bool = False, variables: list[str] | None = None) -> bool:
    """True if `given` is a correct way to write `expected`. Raises MathError if it can't be read.

    `variables` are letters the student may use besides those in `expected`. With `positive`, formulas are
    compared only for positive values, so sqrt(x^2) equals x."""
    if kind not in KINDS:
        raise MathError(f"Unknown kind of answer: {kind}")
    want = parse(expected)
    allowed = sorted(names(want) | set(variables or []))
    return _run({"given": parse(given, allowed), "expected": want, "kind": kind, "tolerance": tolerance,
                 "positive": positive, "variables": allowed})["equal"]


def evaluate(text: str) -> str:
    """Work out one expression, e.g. `det([[1,2],[3,4]])` gives `-2`."""
    return _run({"given": parse(text)})["value"]
