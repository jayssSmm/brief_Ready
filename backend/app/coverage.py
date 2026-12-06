"""Step 5.7: Missing is computed by code from checklists. The LLM never lists Missing."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .models import Item

CHECKLISTS_PATH = Path(__file__).resolve().parent.parent / "data" / "checklists.json"

# Spec section 8 weights.
TOPIC_WEIGHTS = {
    "deliverable_type": 3, "scope_pages_screens": 3, "core_features": 3, "deadline": 3,
    "definition_of_done": 3,
    "budget": 2, "content_source": 2, "responsibilities": 2, "platform_tech": 2,
    "design_style": 1, "audience": 1, "revisions_feedback": 1, "integrations_accounts": 1,
    "hosting_domain": 1,
}

# Short names: used in the brief and checklist ("Pages: To be confirmed").
TOPIC_NAMES = {
    "deliverable_type": "Deliverable", "scope_pages_screens": "Pages",
    "core_features": "Core features", "content_source": "Content",
    "design_style": "Design style", "audience": "Audience", "platform_tech": "Platform / tech",
    "integrations_accounts": "Integrations", "deadline": "Deadline", "budget": "Budget",
    "revisions_feedback": "Revisions", "definition_of_done": "Definition of done",
    "hosting_domain": "Hosting and domain", "responsibilities": "Responsibilities",
}

# Longer labels: used on Missing item cards.
MISSING_LABELS = {
    "deliverable_type": "What exactly is being delivered", "scope_pages_screens": "Number and type of pages",
    "core_features": "Main features", "content_source": "Who provides the content",
    "design_style": "Design style or references", "audience": "Target audience",
    "platform_tech": "Platform or technology", "integrations_accounts": "Payments, logins, other services",
    "deadline": "Deadline date", "budget": "Budget", "revisions_feedback": "Revision rounds and approval",
    "definition_of_done": "Definition of done", "hosting_domain": "Hosting and domain",
    "responsibilities": "Who is responsible for what",
}


@lru_cache(maxsize=1)
def load_checklists() -> dict[str, list[str]]:
    return json.loads(CHECKLISTS_PATH.read_text(encoding="utf-8"))


def checklist_for(project_type: str) -> list[str]:
    data = load_checklists()
    return data.get(project_type) or data["other"]


def uncovered_topics(project_type: str, items: list[Item]) -> list[str]:
    """Checklist topics, in checklist order, that no Confirmed or Unclear item covers."""
    covered = {i.topic for i in items if i.status in ("confirmed", "unclear")}
    return [t for t in checklist_for(project_type) if t not in covered]


def build_missing_items(project_type: str, items: list[Item]) -> list[Item]:
    return [
        Item(id=f"m{n}", category="missing_decision", topic=t, status="missing",
             label=MISSING_LABELS[t], quote=None, start=None, end=None,
             reason="Not stated", source="checklist")
        for n, t in enumerate(uncovered_topics(project_type, items), start=1)
    ]