"""All data models (spec sections 3 and 4).

Three groups:
  1. Vocabulary: Category, Status, Topic, ProjectType (+ tuples for iteration)
  2. LLM boundary: LLMItem, LLMOutput (the only shape the model may return)
  3. API: request, response, error and health models

The response models enforce the contract rules, so a pipeline bug that breaks
them fails loudly in tests instead of reaching the frontend.
"""
from typing import Literal, get_args

from pydantic import BaseModel, Field, model_validator

# ---- 1. Vocabulary ----------------------------------------------------------
Category = Literal["deliverable", "feature", "constraint", "date", "responsibility",
                   "vague_term", "missing_decision"]
Status = Literal["confirmed", "unclear", "missing"]
Topic = Literal["deliverable_type", "scope_pages_screens", "core_features", "content_source",
                "design_style", "audience", "platform_tech", "integrations_accounts",
                "deadline", "budget", "revisions_feedback", "definition_of_done",
                "hosting_domain", "responsibilities"]
ProjectType = Literal["website", "web_app", "mobile_app", "design", "content", "other"]
Source = Literal["llm", "lexicon", "checklist"]
Priority = Literal["high", "medium", "low"]
ChecklistState = Literal["confirmed", "tbc"]
ErrorCode = Literal["INPUT_TOO_SHORT", "INPUT_TOO_LONG", "RATE_LIMITED",
                    "LLM_UNAVAILABLE", "INTERNAL"]

TOPICS: tuple[str, ...] = get_args(Topic)
PROJECT_TYPES: tuple[str, ...] = get_args(ProjectType)


# ---- 2. LLM boundary (section 4) -------------------------------------------
class LLMItem(BaseModel):
    category: Literal["deliverable", "feature", "constraint", "date", "responsibility"]
    topic: Topic
    status: Literal["confirmed", "unclear"]
    label: str = Field(max_length=80)
    quote: str = Field(min_length=1, max_length=200)
    reason: str | None = None


class LLMOutput(BaseModel):
    project_type: ProjectType
    items: list[LLMItem] = Field(max_length=30)


# ---- 3. API ------------------------------------------------------------------
class ReviewRequest(BaseModel):
    # No max_length on purpose: validate.py returns our own 400/413 errors,
    # not FastAPI's generic 422.
    request_text: str


class Item(BaseModel):
    id: str
    category: Category
    topic: Topic
    status: Status
    label: str
    quote: str | None = None
    start: int | None = Field(default=None, ge=0)  # UTF-16 code units
    end: int | None = Field(default=None, ge=0)    # exclusive
    reason: str | None = None
    source: Source

    @model_validator(mode="after")
    def _contract_rules(self):
        """quote is non-null for Confirmed and Unclear, always null for Missing."""
        located = (self.quote, self.start, self.end)
        if self.status == "missing":
            if any(v is not None for v in located):
                raise ValueError("a missing item must have null quote, start and end")
        else:
            if any(v is None for v in located):
                raise ValueError(f"a {self.status} item needs quote, start and end")
            if self.end <= self.start:
                raise ValueError("end must be greater than start")
        return self


class ChecklistEntry(BaseModel):
    id: str
    text: str
    state: ChecklistState
    item_ids: list[str]


class Question(BaseModel):
    id: str
    priority: Priority
    topic: Topic
    text: str
    item_ids: list[str]


class Brief(BaseModel):
    markdown: str


class Meta(BaseModel):
    model: str
    latency_ms: int = Field(ge=0)
    proposed: int = Field(ge=0)
    rejected: int = Field(ge=0)
    retries: int = Field(ge=0)


class ReviewResponse(BaseModel):
    request_id: str
    original_text: str
    project_type: ProjectType
    items: list[Item]
    brief: Brief
    checklist: list[ChecklistEntry]
    questions: list[Question]
    meta: Meta

    @model_validator(mode="after")
    def _contract_rules(self):
        """Ids unique; items ordered by start with Missing last; references resolve."""
        ids = [i.id for i in self.items]
        if len(ids) != len(set(ids)):
            raise ValueError("item ids must be unique")
        present = [i for i in self.items if i.status != "missing"]
        if self.items[:len(present)] != present:
            raise ValueError("Missing items must come last")
        starts = [(i.start, i.end) for i in present]
        if starts != sorted(starts):
            raise ValueError("items must be ordered by start")
        known = set(ids)
        for ref in [*self.checklist, *self.questions]:
            if not set(ref.item_ids) <= known:
                raise ValueError("item_ids must refer to existing items")
        return self


# ---- Errors and health (section 3) -------------------------------------------
class ErrorBody(BaseModel):
    code: ErrorCode
    message: str


class ErrorResponse(BaseModel):
    """{"error": {"code": "...", "message": "..."}}. Use in FastAPI's `responses=`."""
    error: ErrorBody


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"