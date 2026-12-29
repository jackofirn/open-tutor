"""Markdown with maths to safe HTML, on the server, with no scripts and nothing loaded from other sites."""
from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET

from latex2mathml.converter import convert
from markdown_it import MarkdownIt
from markupsafe import Markup

_MD = MarkdownIt("commonmark", {"html": False}).enable("table").disable("image")
_MATH = re.compile(r"\\\((.+?)\\\)|\\\[(.+?)\\\]", re.S)


_TAGS = set("math mrow mi mn mo mtext mspace msup msub msubsup mfrac msqrt mroot mover munder munderover mtable mtr mtd "
            "mstyle mpadded mphantom menclose".split())
_ATTRS = set("display stretchy fence form accent separator columnalign rowspacing columnspacing columnlines rowlines "
             "linethickness mathvariant width height depth minsize maxsize movablelimits lspace rspace notation "
             "displaystyle scriptlevel symmetric largeop accentunder mathcolor".split())


def _only_mathml(text: str) -> str:
    """The converter copies \\text{...} without escaping it, so keep nothing but plain MathML."""
    tree = ET.fromstring(re.sub(r'\sxmlns="[^"]*"', "", text))
    for node in tree.iter():
        if node.tag not in _TAGS:
            raise ValueError(f"unexpected tag {node.tag}")
        node.attrib = {k: v for k, v in node.attrib.items() if k in _ATTRS}
        if node.tag == "mi" and node.text and not node.text.isascii():
            node.set("mathvariant", "normal")   # browsers swap Greek for italic characters that many fonts lack
    return ET.tostring(tree, encoding="unicode")


def _math(tex: str, block: bool) -> str:
    try:
        out = convert(tex.strip(), display="block" if block else "inline")
        return _only_mathml(out)
    except Exception:  # the converter raises many types on bad LaTeX; show the source instead
        return f"<code>{html.escape(tex)}</code>"


def markdown(text: str) -> Markup:
    """Maths is written \\( ... \\) inside a line and \\[ ... \\] on its own."""
    found: list[str] = []

    def hide(m: re.Match) -> str:
        found.append(_math(m[1] or m[2], block=m[1] is None))
        return f"\x02{len(found) - 1}\x03"

    clean = re.sub(r"[\x02\x03]", "", text or "")
    out = _MD.render(_MATH.sub(hide, clean))
    return Markup(re.sub(r"\x02(\d+)\x03", lambda m: found[int(m[1])], out))


def inline(text: str) -> Markup:
    out = str(markdown(text)).strip()
    return Markup(out[3:-4] if out.startswith("<p>") and out.count("<p>") == 1 else out)
