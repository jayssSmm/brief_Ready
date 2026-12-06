"""Evaluation (spec section 12). Calls the pipeline directly, writes eval_results.json.

Run from backend/:   python -m scripts.eval            (needs GROQ_API_KEY)
Options:             --input data/eval/requests.jsonl  --out eval_results.json  --delay 2

Labelling convention (decide labels BEFORE running the system):
  confirmed_quotes  specific facts the client actually stated
  vague_terms       phrases a freelancer would have to ask about
  missing_topics    checklist topics with NO statement at all, and not already
                    covered by a vague term (the system treats a vague phrase as covered)

Matching is lenient: after normalising case, whitespace and curly quotes, two
strings match if they are equal or one contains the other.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

from app.errors import ApiError  # noqa: E402
from app.pipeline import run_review  # noqa: E402
from app.verify import _norm  # noqa: E402


def norm(s: str) -> str:
    return _norm(s.strip())[0]


def quote_match(pred: str, gold: str) -> bool:
    a, b = norm(pred), norm(gold)
    return bool(a and b) and (a == b or b in a or a in b)


def score_request(items: list[dict], label: dict) -> dict:
    """Raw counts for one request. `items` are response items as dicts."""
    pred_conf = [i["quote"] for i in items if i["status"] == "confirmed"]
    pred_unclear = [i["quote"] for i in items if i["status"] == "unclear"]
    pred_missing = {i["topic"] for i in items if i["status"] == "missing"}
    gold_conf, gold_vague, gold_missing = (label["confirmed_quotes"], label["vague_terms"],
                                           label["missing_topics"])
    tp_pred = [q for q in pred_conf if any(quote_match(q, g) for g in gold_conf)]
    hit_conf = [g for g in gold_conf if any(quote_match(q, g) for q in pred_conf)]
    hit_vague = [g for g in gold_vague if any(quote_match(q, g) for q in pred_unclear)]
    hit_missing = [t for t in gold_missing if t in pred_missing]
    return {
        "confirmed_pred": len(pred_conf), "confirmed_pred_correct": len(tp_pred),
        "confirmed_gold": len(gold_conf), "confirmed_gold_found": len(hit_conf),
        "vague_gold": len(gold_vague), "vague_found": len(hit_vague),
        "missing_gold": len(gold_missing), "missing_found": len(hit_missing),
        "false_confirmed": [q for q in pred_conf if q not in tp_pred],
        "missed_confirmed": [g for g in gold_conf if g not in hit_conf],
        "missed_vague": [g for g in gold_vague if g not in hit_vague],
        "missed_missing": [t for t in gold_missing if t not in hit_missing],
    }


def ratio(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    return round(s[min(len(s) - 1, max(0, round(p * len(s) + 0.5) - 1))], 1)


def aggregate(rows: list[dict]) -> dict:
    ok = [r for r in rows if r["error"] is None]
    s = lambda k: sum(r["scores"][k] for r in ok)  # noqa: E731
    proposed = sum(r["meta"]["proposed"] for r in ok)
    rejected = sum(r["meta"]["rejected"] for r in ok)
    lat = [r["wall_ms"] for r in rows]
    needed_retry_or_failed = sum(1 for r in rows if r["error"] or r["meta"]["retries"] > 0)
    return {
        "requests": len(rows),
        "confirmed_precision": ratio(s("confirmed_pred_correct"), s("confirmed_pred")),
        "confirmed_recall": ratio(s("confirmed_gold_found"), s("confirmed_gold")),
        "vague_term_recall": ratio(s("vague_found"), s("vague_gold")),
        "missing_topic_recall": ratio(s("missing_found"), s("missing_gold")),
        "verifier_rejection_rate": ratio(rejected, proposed),
        "json_failure_rate": ratio(needed_retry_or_failed, len(rows)),  # retried or 502
        "llm_unavailable_rate": ratio(sum(1 for r in rows if r["error"]), len(rows)),
        "latency_p50_ms": percentile(lat, 0.5), "latency_p95_ms": percentile(lat, 0.95),
    }


async def main(path: str, out: str, delay: float) -> None:
    labels = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = []
    for n, label in enumerate(labels):
        t0 = time.perf_counter()
        row = {"id": label["id"], "error": None, "meta": {"proposed": 0, "rejected": 0, "retries": 0}}
        try:
            resp = await run_review(label["text"])
            items = [i.model_dump() for i in resp.items]
            row["meta"] = resp.meta.model_dump()
            row["scores"] = score_request(items, label)
            row["items"] = items
        except ApiError as e:
            row["error"] = e.code
        row["wall_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        rows.append(row)
        print(f"[{label['id']:>2}] {row['error'] or 'ok':<16} {row['wall_ms']:>7.0f} ms")
        if delay and n < len(labels) - 1:
            await asyncio.sleep(delay)  # stay inside free-tier rate limits

    summary = aggregate(rows)
    ranked = sorted((r for r in rows if r["error"] is None),
                    key=lambda r: len(r["scores"]["missed_vague"]) + len(r["scores"]["missed_confirmed"])
                    + len(r["scores"]["false_confirmed"]), reverse=True)
    summary["worst_requests"] = [
        {"id": r["id"], **{k: r["scores"][k] for k in
                           ("false_confirmed", "missed_confirmed", "missed_vague", "missed_missing")}}
        for r in ranked[:3]]
    Path(out).write_text(json.dumps({"summary": summary, "per_request": rows}, indent=2,
                                    ensure_ascii=False), encoding="utf-8")
    print("\n" + json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\nWrote {out}. Report these numbers as they are, including the bad ones.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/eval/requests.jsonl")
    ap.add_argument("--out", default="eval_results.json")
    ap.add_argument("--delay", type=float, default=2.0)
    a = ap.parse_args()
    asyncio.run(main(a.input, a.out, a.delay))