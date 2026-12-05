import re
import pytest
from backend.verify.text_normalisation import verify_quote, normalise_request_text, u16, find_all_spans


def js_slice(text, s, e):
    """Emulate JavaScript text.slice(s, e) on UTF-16 code units."""
    b = text.encode("utf-16-le")
    return b[s * 2:e * 2].decode("utf-16-le")


def test_exact_match():
    req = "Build a modern website quickly"
    assert verify_quote(req, "website") == (15, 22)


def test_matches_spec_example_offsets():
    req = "Build a modern website quickly"
    s, e = verify_quote(req, "modern")
    assert req[s:e] == "modern"


def test_case_insensitive():
    req = "Need a Logo for my bakery"
    s, e = verify_quote(req, "logo")
    assert req[s:e] == "Logo"


def test_extra_whitespace_in_request_and_quote():
    req = "Need   a   logo\nfor my bakery"
    s, e = verify_quote(req, "a logo for")
    assert req[s:e] == "a   logo\nfor"
    s, e = verify_quote(req, "a    logo   for")
    assert req[s:e] == "a   logo\nfor"


def test_quote_with_surrounding_whitespace():
    assert verify_quote("Build a website", "  website  ") == (8, 15)


def test_curly_vs_straight_quotes():
    req = "She said \u201cmake it pop\u201d and it\u2019s urgent"
    s, e = verify_quote(req, '"make it pop"')
    assert req[s:e] == "\u201cmake it pop\u201d"
    s, e = verify_quote(req, "it's urgent")
    assert req[s:e] == "it\u2019s urgent"
    # and the reverse direction
    req2 = 'She said "make it pop" and it\'s urgent'
    s, e = verify_quote(req2, "\u201cmake it pop\u201d")
    assert req2[s:e] == '"make it pop"'


def test_dash_and_ellipsis_variants():
    req = "Budget 5000\u20146000 INR\u2026 maybe"
    s, e = verify_quote(req, "5000-6000 INR...")
    assert req[s:e] == "5000\u20146000 INR\u2026"


def test_not_found():
    assert verify_quote("Build a website", "mobile app") is None


def test_paraphrase_is_rejected():
    assert verify_quote("Need a logo for my bakery", "needs a logo") is None


@pytest.mark.parametrize("q", ["", "   ", "\n\t"])
def test_empty_quote(q):
    assert verify_quote("Build a website", q) is None


def test_repeated_quote_returns_first():
    req = "site site site"
    assert verify_quote(req, "site") == (0, 4)


def test_emoji_before_quote_uses_utf16_offsets():
    req = "\U0001F600 Build a website"  # emoji = 2 UTF-16 units, 1 Python char
    s, e = verify_quote(req, "website")
    assert (s, e) == (11, 18)
    assert js_slice(req, s, e) == "website"
    assert req.index("website") == 10  # python index differs from JS offset


def test_multiple_emoji_and_non_latin():
    req = "\U0001F680\U0001F680 \u0928\u092e\u0938\u094d\u0924\u0947 need an app ASAP"
    s, e = verify_quote(req, "asap")
    assert js_slice(req, s, e) == "ASAP"


def test_quote_containing_emoji():
    req = "Make it fun \U0001F389 please"
    s, e = verify_quote(req, "fun \U0001F389")
    assert js_slice(req, s, e) == "fun \U0001F389"


def test_hinglish_quote():
    req = "hey bro need a thing for my college fest, something cool"
    s, e = verify_quote(req, "a thing")
    assert req[s:e] == "a thing"


def test_lowercase_expansion_keeps_alignment():
    # 'İ'.lower() is two characters; offsets must still map back correctly
    req = "\u0130stanbul app needed"
    s, e = verify_quote(req, "app needed")
    assert req[s:e] == "app needed"


def test_lone_surrogate_does_not_crash():
    req = "bad \ud800 text website"
    s, e = verify_quote(req, "website")
    assert s is not None and e > s


def test_non_string_input_is_none():
    assert verify_quote("abc", None) is None
    assert verify_quote(None, "abc") is None


def test_normalise_request_text():
    assert normalise_request_text("  a\r\nb\rc  ") == "a\nb\nc"
    # inner spacing and case untouched
    assert normalise_request_text("A   B") == "A   B"


def test_u16_basic():
    assert u16("abc", 2) == 2
    assert u16("\U0001F600a", 1) == 2


def test_find_all_spans_uses_utf16():
    req = "\U0001F600 asap and ASAP"
    spans = find_all_spans(req, re.compile(r"\basap\b", re.I))
    assert [js_slice(req, s, e) for s, e in spans] == ["asap", "ASAP"]