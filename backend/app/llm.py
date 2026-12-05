"""Steps 5.2 and 5.3: one Groq call, parse, retry once, fall back, else 502.

Nothing here ever logs request text.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
from dataclasses import dataclass

import groq
from pydantic import ValidationError

from .errors import ApiError
from .models import LLMOutput
from .prompts import LLM_SYSTEM_PROMPT as SYSTEM_PROMPT

log = logging.getLogger("briefready.llm")

from dotenv import load_dotenv

load_dotenv()

TIMEOUT_S = 20.0
MAX_CONCURRENT = 4
_semaphore = asyncio.Semaphore(MAX_CONCURRENT)
_client: groq.AsyncGroq | None = None
# "json_schema" (structured output) or "json_object". Downgrades itself once if
# the model/endpoint rejects json_schema, so a missing feature never breaks the app.
_json_mode = os.getenv("LLM_JSON_MODE", "json_schema")

DEFAULT_PRIMARY = "openai/gpt-oss-120b"
DEFAULT_FALLBACK = "openai/gpt-oss-20b"


def primary_model() -> str:
    return os.getenv("PRIMARY_MODEL", DEFAULT_PRIMARY)


def fallback_model() -> str:
    return os.getenv("FALLBACK_MODEL", DEFAULT_FALLBACK)


class ParseFailure(Exception):
    """Model answered, but the output is not valid LLMOutput JSON."""


class TransportFailure(Exception):
    """Timeout, network, rate limit, auth, 5xx: no usable answer at all."""


@dataclass
class LLMResult:
    output: LLMOutput
    model: str
    calls: int  # number of LLM calls made to get this result

def _user_message(text: str, feedback: str | None) -> str:
    msg = f"<request>{text}</request>"
    return f"{msg}\n\n{feedback}" if feedback else msg


def _response_format() -> dict:
    if _json_mode == "json_schema":
        return {"type": "json_schema",
                "json_schema": {"name": "llm_output", "schema": LLMOutput.model_json_schema()}}
    return {"type": "json_object"}


def _get_client() -> groq.AsyncGroq:
    global _client
    if _client is None:
        _client = groq.AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))
    return _client


async def _call(model: str, text: str, feedback: str | None = None) -> str:
    """One raw Groq call. Returns the message content. Tests patch this."""
    global _json_mode
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _user_message(text, feedback)}]
    for _ in range(2):
        kwargs: dict = dict(model=model, messages=messages, temperature=0,
                            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "1500")),
                            timeout=TIMEOUT_S, response_format=_response_format())
        effort = os.getenv("REASONING_EFFORT", "low")  # gpt-oss spends max_tokens on reasoning
        if effort:
            kwargs["extra_body"] = {"reasoning_effort": effort}
        try:
            async with _semaphore:
                resp = await _get_client().chat.completions.create(**kwargs)
            return resp.choices[0].message.content or ""
        except groq.BadRequestError as e:
            if _json_mode == "json_schema":
                log.warning("json_schema rejected, switching to json_object")
                _json_mode = "json_object"
                continue
            raise TransportFailure("bad request") from e
        except Exception as e:  # timeout, connection, rate limit, auth, missing key...
            raise TransportFailure(type(e).__name__) from e
    raise TransportFailure("bad request")


def _short_errors(e: ValidationError) -> str:
    """Field paths and messages only. Never echoes input values."""
    parts = [f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()[:6]]
    return "; ".join(parts)[:400]


def _parse(raw: str) -> LLMOutput:
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", (raw or "").strip())
    try:
        return LLMOutput.model_validate_json(s)
    except ValidationError as e:
        raise ParseFailure(_short_errors(e)) from e


def _join_feedback(base: str | None, parse_error: str | None) -> str | None:
    parts = [base] if base else []
    if parse_error:
        parts.append(f"Your previous output was invalid ({parse_error}). "
                     "Return only valid JSON matching the schema.")
    return "\n".join(parts) or None


def llm_unavailable() -> ApiError:
    return ApiError(502, "LLM_UNAVAILABLE", "The AI service is busy, please retry in a moment.")


async def extract(text: str, feedback: str | None = None, model: str | None = None) -> LLMResult:
    """Plan (spec 5.3 and section 10):
      1. primary model
      2. on invalid JSON: primary again with the validation error appended
      3. on a second failure, or any transport failure: fallback model once
      4. still failing: 502 LLM_UNAVAILABLE
    A timeout skips straight to the fallback instead of burning another 20 s.
    `model` lets the caller continue with the model that already worked.
    """
    primary = model or primary_model()
    fallback = fallback_model()
    calls = 0
    parse_error: str | None = None

    for _ in range(2):
        calls += 1
        try:
            out = _parse(await _call(primary, text, _join_feedback(feedback, parse_error)))
            return LLMResult(out, primary, calls)
        except ParseFailure as e:
            parse_error = str(e)
            log.warning("parse failure on %s", primary)
        except TransportFailure as e:
            log.warning("transport failure on %s: %s", primary, e)
            break

    if fallback and fallback != primary:
        calls += 1
        try:
            out = _parse(await _call(fallback, text, feedback))
            return LLMResult(out, fallback, calls)
        except (ParseFailure, TransportFailure) as e:
            log.warning("fallback failed: %s", type(e).__name__)

    raise llm_unavailable()