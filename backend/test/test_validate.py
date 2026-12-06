import pytest
from app.errors import ApiError
from app.validate import validate_request, MIN_CHARS, MAX_CHARS


def test_valid_text_is_returned_trimmed():
    assert validate_request("  Build a modern website quickly \n") == "Build a modern website quickly"


def test_crlf_becomes_lf_and_inner_text_untouched():
    out = validate_request("Line one   here\r\nLine two  here")
    assert out == "Line one   here\nLine two  here"


def test_exactly_min_is_ok_and_one_below_fails():
    assert validate_request("a" * MIN_CHARS) == "a" * MIN_CHARS
    with pytest.raises(ApiError) as e:
        validate_request("a" * (MIN_CHARS - 1))
    assert (e.value.status, e.value.code) == (400, "INPUT_TOO_SHORT")


def test_whitespace_padding_does_not_count():
    with pytest.raises(ApiError) as e:
        validate_request("   short   " + " " * 100)
    assert e.value.code == "INPUT_TOO_SHORT"


@pytest.mark.parametrize("raw", ["", "   ", None, 123])
def test_empty_or_non_string_is_too_short(raw):
    with pytest.raises(ApiError) as e:
        validate_request(raw)
    assert e.value.code == "INPUT_TOO_SHORT"


def test_exactly_max_ok_and_one_over_fails():
    assert len(validate_request("a" * MAX_CHARS)) == MAX_CHARS
    with pytest.raises(ApiError) as e:
        validate_request("a" * (MAX_CHARS + 1))
    assert (e.value.status, e.value.code) == (413, "INPUT_TOO_LONG")


def test_length_counts_utf16_like_the_frontend():
    # 2000 emoji = 4000 UTF-16 units: ok; one more emoji pushes it over
    assert validate_request("\U0001F600" * 2000)
    with pytest.raises(ApiError) as e:
        validate_request("\U0001F600" * 2001)
    assert e.value.code == "INPUT_TOO_LONG"


def test_error_body_matches_contract():
    with pytest.raises(ApiError) as e:
        validate_request("hi")
    body = e.value.to_body()
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message"}