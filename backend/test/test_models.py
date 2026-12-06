import pytest
from pydantic import ValidationError

from app.models import (Item, LLMItem, LLMOutput, ReviewResponse, Brief, Meta, Question,
                        ChecklistEntry, ErrorResponse, HealthResponse, TOPICS, PROJECT_TYPES)


def it(**kw):
    base = dict(id="i1", category="deliverable", topic="deliverable_type", status="confirmed",
                label="A website", quote="website", start=15, end=22, source="llm")
    return Item(**{**base, **kw})


def missing(id="m1"):
    return Item(id=id, category="missing_decision", topic="budget", status="missing",
                label="Budget", source="checklist")


def test_vocab_tuples():
    assert len(TOPICS) == 14 and "deadline" in TOPICS
    assert PROJECT_TYPES == ("website", "web_app", "mobile_app", "design", "content", "other")


def test_item_rules():
    assert it().quote == "website"
    assert missing().quote is None
    with pytest.raises(ValidationError):
        it(quote=None)                         # confirmed needs a quote
    with pytest.raises(ValidationError):
        it(status="unclear", start=None)
    with pytest.raises(ValidationError):
        it(start=22, end=22)                   # empty span
    with pytest.raises(ValidationError):
        Item(id="m1", category="missing_decision", topic="budget", status="missing",
             label="B", quote="x", start=0, end=1, source="checklist")
    with pytest.raises(ValidationError):
        it(topic="colour")


def test_llm_limits():
    ok = dict(category="feature", topic="core_features", status="confirmed", label="x", quote="x")
    with pytest.raises(ValidationError):
        LLMItem(**{**ok, "label": "x" * 81})
    with pytest.raises(ValidationError):
        LLMItem(**{**ok, "quote": ""})
    with pytest.raises(ValidationError):
        LLMItem(**{**ok, "status": "missing"})
    with pytest.raises(ValidationError):
        LLMOutput(project_type="website", items=[LLMItem(**ok)] * 31)
    with pytest.raises(ValidationError):
        LLMOutput(project_type="game", items=[])


def resp(items, **kw):
    base = dict(request_id="r_1", original_text="x" * 40, project_type="website", items=items,
                brief=Brief(markdown="#"), checklist=[], questions=[],
                meta=Meta(model="m", latency_ms=1, proposed=0, rejected=0, retries=0))
    return ReviewResponse(**{**base, **kw})


def test_response_ordering_and_ids():
    resp([it(id="i1", start=1, end=3), it(id="i2", start=5, end=9), missing()])
    with pytest.raises(ValidationError):
        resp([missing(), it()])                                  # Missing must be last
    with pytest.raises(ValidationError):
        resp([it(id="i1", start=5, end=9), it(id="i2", start=1, end=3)])
    with pytest.raises(ValidationError):
        resp([it(id="i1"), it(id="i1", start=30, end=33)])       # duplicate ids


def test_references_must_resolve():
    q = Question(id="q1", priority="high", topic="budget", text="?", item_ids=["nope"])
    with pytest.raises(ValidationError):
        resp([missing()], questions=[q])
    c = ChecklistEntry(id="c1", text="t", state="tbc", item_ids=["m1"])
    resp([missing()], checklist=[c])


def test_error_and_health_shapes():
    assert ErrorResponse(error={"code": "RATE_LIMITED", "message": "m"}).model_dump() == \
        {"error": {"code": "RATE_LIMITED", "message": "m"}}
    assert HealthResponse().model_dump() == {"status": "ok"}
    with pytest.raises(ValidationError):
        ErrorResponse(error={"code": "NOPE", "message": "m"})