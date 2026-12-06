"""Step 5.6: deterministic vague-term scan. Pure code, no LLM."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .verify import u16

LEXICON_PATH = Path(__file__).resolve().parent.parent / "data" / "lexicon.json"


@dataclass(frozen=True)
class Entry:
    topic: str
    label: str
    reason: str
    hint: str
    regex: re.Pattern


@dataclass(frozen=True)
class LexHit:
    start: int  # UTF-16 offsets, end exclusive
    end: int
    quote: str
    topic: str
    label: str
    reason: str


def _term_pattern(term: str) -> str:
    # literal text, with any run of spaces allowed to match any whitespace
    return r"\s+".join(re.escape(part) for part in term.split())


def _compile(entry: dict) -> Entry:
    alts = [_term_pattern(t) for t in sorted(entry.get("terms", []), key=len, reverse=True)]
    alts += entry.get("patterns", [])
    # whole-word, case-insensitive: "fast" must not hit "breakfast"
    regex = re.compile(r"(?<!\w)(?:" + "|".join(alts) + r")(?!\w)", re.IGNORECASE)
    return Entry(entry["topic"], entry["label"], entry["reason"], entry["hint"], regex)


@lru_cache(maxsize=1)
def load_lexicon(path: str | None = None) -> tuple[Entry, ...]:
    data = json.loads(Path(path or LEXICON_PATH).read_text(encoding="utf-8"))
    return tuple(_compile(e) for e in data["entries"])


def scan(text: str, entries: tuple[Entry, ...] | None = None) -> list[LexHit]:
    """Every vague-term hit in `text`, ordered by position, exact UTF-16 offsets.
    The same span is reported at most once."""
    hits: dict[tuple[int, int], LexHit] = {}
    for e in entries or load_lexicon():
        for m in e.regex.finditer(text):
            key = (u16(text, m.start()), u16(text, m.end()))
            hits.setdefault(key, LexHit(key[0], key[1], m.group(0), e.topic, e.label, e.reason))
    return sorted(hits.values(), key=lambda h: (h.start, h.end))


def find_hint(quote: str) -> str | None:
    """Question hint for a vague phrase (used for Unclear questions)."""
    for e in load_lexicon():
        if e.regex.search(quote):
            return e.hint
    return None