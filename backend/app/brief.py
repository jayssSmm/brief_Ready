"""Step 5.8: brief and checklist from templates. No LLM, so nothing can be invented.
Sections come only from Confirmed items."""
from __future__ import annotations

from .coverage import TOPIC_NAMES
from .models import ChecklistEntry, Item

SECTIONS = [("Deliverables", "deliverable"), ("Features", "feature"),
            ("Constraints", "constraint"), ("Timeline", "date"),
            ("Responsibilities", "responsibility")]


def build_brief(items: list[Item]) -> str:
    lines = ["# Project brief (draft)",
             "> Built only from details stated in the request. "
             "Items marked To be confirmed need the client's answer.", ""]
    for title, category in SECTIONS:
        lines.append(f"## {title}")
        rows = [f'- {i.label} \u2014 "{i.quote}"'
                for i in items if i.status == "confirmed" and i.category == category]
        lines += rows or ["- To be confirmed"]
        lines.append("")

    lines.append("## To be confirmed")
    tbc: list[str] = []
    for i in items:
        if i.status == "unclear":
            tbc.append(f'- {TOPIC_NAMES[i.topic]}: To be confirmed (client wrote "{i.quote}")')
    for i in items:
        if i.status == "missing":
            tbc.append(f"- {TOPIC_NAMES[i.topic]}: To be confirmed")
    lines += list(dict.fromkeys(tbc)) or ["- Nothing flagged"]
    return "\n".join(lines) + "\n"


def build_checklist(items: list[Item]) -> list[ChecklistEntry]:
    """One entry per Confirmed deliverable/feature, then one per Unclear or Missing topic."""
    entries: list[ChecklistEntry] = []

    def add(text: str, state: str, ids: list[str]) -> None:
        entries.append(ChecklistEntry(id=f"c{len(entries) + 1}", text=text, state=state, item_ids=ids))

    for i in items:
        if i.status == "confirmed" and i.category in ("deliverable", "feature"):
            add(i.label, "confirmed", [i.id])

    topics: dict[str, list[str]] = {}
    for status in ("unclear", "missing"):
        for i in items:
            if i.status == status:
                topics.setdefault(i.topic, []).append(i.id)
    for topic, ids in topics.items():
        add(f"{TOPIC_NAMES[topic]}: To be confirmed", "tbc", ids)
    return entries