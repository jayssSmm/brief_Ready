"""Step 5.9: one question per Unclear or Missing topic, scored and sorted."""
from __future__ import annotations

from .coverage import TOPIC_WEIGHTS, checklist_for
from .lexicon import find_hint
from .models import Item, Question

TEMPLATES = {
    "deliverable_type": "What exactly should be delivered (for example a website, an app, a logo)?",
    "scope_pages_screens": "How many pages or screens do you need, and which ones?",
    "core_features": "What must it be able to do? Please list the 3 to 5 most important features.",
    "content_source": "Who will provide the text, images and other content, and by when?",
    "design_style": "Can you share 2 or 3 examples you like, and what you like about them?",
    "audience": "Who will use this, and what should they be able to do?",
    "platform_tech": "Which platforms or technologies must it use (for example iOS, Android, a specific CMS)?",
    "integrations_accounts": "Does it need to connect to payments, logins or other services?",
    "deadline": "What is the exact deadline as a calendar date, and is there an event behind it?",
    "budget": "What is your budget range for this project?",
    "revisions_feedback": "How many rounds of revisions are included, and who gives final approval?",
    "definition_of_done": "How will we both know the project is finished and accepted?",
    "hosting_domain": "Do you already have hosting and a domain, or should those be set up?",
    "responsibilities": "Who is responsible for what (content, approvals, accounts, testing)?",
}

# Used when an Unclear item came from the LLM (no lexicon hint exists for its quote).
FALLBACK_HINTS = {
    "deliverable_type": "What exactly is delivered", "scope_pages_screens": "Give a number",
    "core_features": "List the features that must exist", "content_source": "Who provides it, and by when",
    "design_style": "Share 2 or 3 example sites you like", "audience": "Who is it for",
    "platform_tech": "Name the platforms or tools", "integrations_accounts": "Name the services",
    "deadline": "Give a calendar date", "budget": "Give a budget range",
    "revisions_feedback": "Give a number of rounds", "definition_of_done": "How will it be judged",
    "hosting_domain": "Name the host or domain", "responsibilities": "Say who does what",
}

ALL_TOPICS = list(TEMPLATES)


def _priority(score: int) -> str:
    return "high" if score >= 3 else "medium" if score == 2 else "low"


def build_questions(project_type: str, items: list[Item]) -> list[Question]:
    """Score = topic weight (3/2/1) + 1 if the topic is Unclear (a vague phrase exists).
    3+ high, 2 medium, 1 low. Sorted by score, then checklist order. All questions are
    returned; the UI shows the top 8 and hides the rest behind 'More questions'."""
    by_topic: dict[str, list[Item]] = {}
    for i in items:
        if i.status in ("unclear", "missing"):
            by_topic.setdefault(i.topic, []).append(i)

    checklist = checklist_for(project_type)

    def order(topic: str) -> int:
        return checklist.index(topic) if topic in checklist else len(checklist) + ALL_TOPICS.index(topic)

    rows = []
    for topic, group in by_topic.items():
        unclear = [i for i in group if i.status == "unclear"]
        if unclear:
            first = min(unclear, key=lambda i: i.start if i.start is not None else 0)
            hint = find_hint(first.quote or "") or FALLBACK_HINTS[topic]
            text = f'You wrote "{first.quote}". What does that mean for this project? ({hint})'
        else:
            text = TEMPLATES[topic]
        score = TOPIC_WEIGHTS[topic] + (1 if unclear else 0)
        rows.append((score, order(topic), topic, text, [i.id for i in group]))

    rows.sort(key=lambda r: (-r[0], r[1]))
    return [Question(id=f"q{n}", priority=_priority(score), topic=topic, text=text, item_ids=ids)
            for n, (score, _, topic, text, ids) in enumerate(rows, start=1)]