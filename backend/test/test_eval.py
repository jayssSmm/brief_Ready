import json
from pathlib import Path

from app.models import TOPICS
from scripts.eval import aggregate, percentile, quote_match, ratio, score_request

LABELS = Path(__file__).resolve().parent.parent / "data" / "eval" / "requests.jsonl"


def it(status, quote=None, topic="deadline"):
    return {"status": status, "quote": quote, "topic": topic}


def test_quote_match_is_lenient_but_not_loose():
    assert quote_match("Modern", "modern")
    assert quote_match("a  simple app for my gym", "simple app")
    assert not quote_match("website", "mobile app")
    assert not quote_match("", "x")


def test_score_request_counts():
    label = {"confirmed_quotes": ["website", "20 products"], "vague_terms": ["modern", "quickly"],
             "missing_topics": ["budget", "audience"]}
    items = [it("confirmed", "website"), it("confirmed", "extra thing"),
             it("unclear", "modern"), it("missing", topic="budget")]
    s = score_request(items, label)
    assert (s["confirmed_pred"], s["confirmed_pred_correct"]) == (2, 1)
    assert (s["confirmed_gold"], s["confirmed_gold_found"]) == (2, 1)
    assert (s["vague_gold"], s["vague_found"]) == (2, 1)
    assert (s["missing_gold"], s["missing_found"]) == (2, 1)
    assert s["false_confirmed"] == ["extra thing"] and s["missed_vague"] == ["quickly"]
    assert s["missed_confirmed"] == ["20 products"] and s["missed_missing"] == ["audience"]


def test_aggregate_and_helpers():
    scores = {"confirmed_pred": 2, "confirmed_pred_correct": 1, "confirmed_gold": 2, "confirmed_gold_found": 1,
              "vague_gold": 2, "vague_found": 2, "missing_gold": 1, "missing_found": 1}
    rows = [{"error": None, "wall_ms": 1000.0, "scores": scores,
             "meta": {"proposed": 4, "rejected": 1, "retries": 0}},
            {"error": "LLM_UNAVAILABLE", "wall_ms": 3000.0, "meta": {"proposed": 0, "rejected": 0, "retries": 0}}]
    a = aggregate(rows)
    assert a["confirmed_precision"] == 0.5 and a["verifier_rejection_rate"] == 0.25
    assert a["json_failure_rate"] == 0.5 and a["llm_unavailable_rate"] == 0.5
    assert a["latency_p50_ms"] in (1000.0, 3000.0) and a["latency_p95_ms"] == 3000.0
    assert ratio(1, 0) is None and percentile([], 0.5) is None


def test_labelled_set_is_well_formed():
    rows = [json.loads(l) for l in LABELS.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) >= 12 and len({r["id"] for r in rows}) == len(rows)
    for r in rows:
        assert set(r) == {"id", "text", "confirmed_quotes", "vague_terms", "missing_topics"}
        assert set(r["missing_topics"]) <= set(TOPICS)
        for q in r["confirmed_quotes"]:
            assert q.lower() in r["text"].lower(), (r["id"], q)  # labels must be real quotes