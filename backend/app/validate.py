"""Pipeline step 5.1: validate and normalise the request text.

The string returned here is the one and only `original_text`. Every offset in
the response refers to it, so after this function nothing may modify it.
"""
from .errors import input_too_long, input_too_short
from .verify import normalise_request_text, u16

MIN_CHARS = 15
MAX_CHARS = 4000


def validate_request(raw: str) -> str:
    """CRLF -> LF, strip ends, enforce 15..4000 characters.

    Length is measured in UTF-16 code units, the same unit as the frontend's
    `text.length` counter and as the response offsets, so the 0/4000 counter in
    the UI and this check can never disagree (an emoji counts as 2 in both).

    Raises ApiError(400 INPUT_TOO_SHORT) or ApiError(413 INPUT_TOO_LONG).
    """
    text = normalise_request_text(raw if isinstance(raw, str) else "")
    length = u16(text, len(text))
    if length < MIN_CHARS:
        raise input_too_short(MIN_CHARS)
    if length > MAX_CHARS:
        raise input_too_long(MAX_CHARS)
    return text