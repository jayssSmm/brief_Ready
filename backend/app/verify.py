"""Quote normalisation and offset recovery (spec section 5.4).

The LLM proposes a quote; this module decides whether it really occurs in the
original text and, if so, returns where. Offsets are UTF-16 code units
(what JavaScript's String.slice uses), end exclusive, relative to the exact
string returned to the client as `original_text`.

Normalisation is used ONLY for matching. The original text is never changed.
"""
from __future__ import annotations

# Typographic variants the LLM or a pasted message may disagree on.
_TABLE = str.maketrans({
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u00ab": '"', "\u00bb": '"',
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u02bc": "'",
    "\u2013": "-", "\u2014": "-", "\u2212": "-",
    "\u2026": "...",
})


def normalise_request_text(text: str) -> str:
    """Section 5.1: CRLF/CR -> LF, strip ends. Nothing else may change,
    because every offset refers to exactly this string."""
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def _norm(text: str) -> tuple[str, list[int]]:
    """Return (normalised_text, idx) where idx[k] is the index in `text`
    of the original character that produced normalised character k.

    - curly quotes/dashes/ellipsis folded to ASCII
    - runs of whitespace collapsed to one space
    - lower-cased (casefolding is avoided: it can change length oddly)
    """
    out: list[str] = []
    idx: list[int] = []
    prev_space = False
    for i, ch in enumerate(text):
        ch = ch.translate(_TABLE)
        if ch.isspace():
            if prev_space:
                continue
            ch, prev_space = " ", True
        else:
            prev_space = False
        for c in ch.lower():  # lower() can expand one char into several
            out.append(c)
            idx.append(i)
    return "".join(out), idx


def u16(text: str, i: int) -> int:
    """Convert a Python string index into a UTF-16 code-unit offset.
    'surrogatepass' keeps lone surrogates (possible from JSON) from raising."""
    return len(text[:i].encode("utf-16-le", errors="surrogatepass")) // 2


def verify_quote(request: str, quote: str) -> tuple[int, int] | None:
    """Find `quote` inside `request`, tolerant of case, whitespace runs and
    curly vs straight quotes. Returns (start, end) in UTF-16 units, end
    exclusive, or None if the quote is not present (or is empty).
    If the quote occurs more than once the first occurrence is used."""
    if not isinstance(quote, str) or not isinstance(request, str):
        return None
    n_req, idx = _norm(request)
    n_q, _ = _norm(quote.strip())
    if not n_q:
        return None
    pos = n_req.find(n_q)
    if pos == -1:
        return None
    
    start = idx[pos]
    end = idx[pos + len(n_q) - 1] + 1
    return u16(request, start), u16(request, end)


def find_all_spans(request: str, term_regex) -> list[tuple[int, int]]:
    """Helper for the lexicon step: UTF-16 spans of every regex match,
    so lexicon items use the same offset convention as verified quotes."""
    return [(u16(request, m.start()), u16(request, m.end()))
            for m in term_regex.finditer(request)]