"""Orchestrates steps 5.1 to 5.10.

validate -> LLM extract -> parse -> verify quotes -> label guard -> lexicon
-> coverage (Missing) -> brief + checklist -> questions -> response

Request text is never saved or logged: only length, latency and status.
"""
from __future__ import annotations

import logging
import re
import secrets
import time

from . import brief as brief_mod
from . import coverage, lexicon, llm
from .errors import ApiError
from .models import Brief, Item, LLMItem, Meta, ReviewResponse
from .questions import build_questions
from .validate import validate_request
from .verify import verify_quote

log = logging.getLogger("briefready.pipeline")

_NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def _slice16(text: str, start: int, end: int) -> str:
    """text[start:end] in UTF-16 code units, i.e. what JavaScript's slice returns."""
    b = text.encode("utf-16-le", errors="surrogatepass")
    return b[2 * start:2 * end].decode("utf-16-le", errors="surrogatepass")


def _numbers(s: str) -> set[str]:
    return {n.replace(",", "") for n in _NUMBER.findall(s)}


def label_ok(label: str, request_numbers: set[str]) -> bool:
    """5.5 Label guard: every number or year in the label must appear in the request."""
    return _numbers(label) <= request_numbers


def verify_items(text: str, proposed: list[LLMItem]) -> tuple[list[Item], int, list[str]]:
    """5.4 + 5.5. Returns (kept items without ids, rejected count, quotes that failed)."""
    request_numbers = _numbers(text)
    kept: list[Item] = []
    failed_quotes: list[str] = []
    rejected = 0
    seen: set[tuple] = set()
    for it in proposed:
        span = verify_quote(text, it.quote)
        if span is None:
            rejected += 1
            failed_quotes.append(it.quote)
            continue
        if not label_ok(it.label, request_numbers):
            rejected += 1
            continue
        start, end = span
        key = (start, end, it.topic, it.status)
        if key in seen:  # exact duplicate proposal, not a rejection
            continue
        seen.add(key)
        kept.append(Item(
            id="", category=it.category, topic=it.topic, status=it.status,
            label=it.label.strip(),
            quote=_slice16(text, start, end),  # the original's own characters, not the LLM's
            start=start, end=end,
            reason=(it.reason or "Not specific enough") if it.status == "unclear" else None,
            source="llm"))
    return kept, rejected, failed_quotes


def _lexicon_items(text: str) -> list[Item]:
    return [Item(id="", category="vague_term", topic=h.topic, status="unclear", label=h.label,
                 quote=h.quote, start=h.start, end=h.end, reason=h.reason, source="lexicon")
            for h in lexicon.scan(text)]


def _quote_feedback(failed: list[str]) -> str:
    listed = "; ".join(f'"{q[:80]}"' for q in failed[:10])
    return ("These quotes were NOT found in the request: " + listed +
            ". Copy quotes exactly, character for character, from the request, or leave the item out.")


async def _run(raw_text: str) -> tuple[ReviewResponse, int]:
    t0 = time.perf_counter()
    text = validate_request(raw_text)                                   # 5.1

    first = await llm.extract(text)                                     # 5.2 + 5.3
    kept, rejected, failed = verify_items(text, first.output.items)     # 5.4 + 5.5
    proposed = len(first.output.items)
    result, calls = first, first.calls

    if proposed and rejected * 2 > proposed:                            # more than half failed
        try:
            second = await llm.extract(text, feedback=_quote_feedback(failed), model=first.model)
            calls += second.calls
            kept2, rejected2, _ = verify_items(text, second.output.items)
            if rejected2 < rejected:
                kept, rejected, proposed, result = kept2, rejected2, len(second.output.items), second
        except ApiError:
            pass  # keep the first result

    lex = _lexicon_items(text)                                          # 5.6
    lex_spans = {(i.start, i.end) for i in lex}
    llm_items = [i for i in kept if (i.start, i.end) not in lex_spans]  # lexicon wins on same span

    found = sorted(llm_items + lex, key=lambda i: (i.start, i.end))
    for n, item in enumerate(found, start=1):
        item.id = f"i{n}"
    project_type = result.output.project_type
    missing = coverage.build_missing_items(project_type, found)         # 5.7
    items = found + missing

    response = ReviewResponse(                                          # 5.8 to 5.10
        request_id="r_" + secrets.token_hex(3),
        original_text=text,
        project_type=project_type,
        items=items,
        brief=Brief(markdown=brief_mod.build_brief(items)),
        checklist=brief_mod.build_checklist(items),
        questions=build_questions(project_type, items),
        meta=Meta(model=result.model, latency_ms=int((time.perf_counter() - t0) * 1000),
                  proposed=proposed, rejected=rejected, retries=max(calls - 1, 0)),
    )
    return response, len(text)


async def run_review(raw_text: str) -> ReviewResponse:
    """Public entry point. Logs length, latency and status only."""
    t0 = time.perf_counter()
    try:
        response, length = await _run(raw_text)
    except ApiError as e:
        log.info("review status=%s code=%s latency_ms=%d", e.status, e.code,
                 int((time.perf_counter() - t0) * 1000))
        raise
    log.info("review status=200 len=%d latency_ms=%d", length, response.meta.latency_ms)
    return response