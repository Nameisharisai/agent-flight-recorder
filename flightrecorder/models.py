from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

class Event(StrictModel):
    kind: Literal["plan", "retrieve", "approval", "tool_call", "tool_result", "final", "error"]
    offset_ms: int = Field(ge=0, le=3_600_000)
    label: str = Field(min_length=1, max_length=200)
    call_id: str | None = Field(default=None, min_length=1, max_length=80)
    tool: str | None = Field(default=None, min_length=1, max_length=80)
    approved: bool | None = None
    ok: bool | None = None
    evidence: list[str] = Field(default_factory=list, max_length=100)
    citations: list[str] = Field(default_factory=list, max_length=100)
    tokens: int = Field(default=0, ge=0, le=1_000_000)

    @model_validator(mode="after")
    def validate_event(self):
        if self.kind in ("approval", "tool_call", "tool_result") and not self.call_id:
            raise ValueError("approval, tool_call and tool_result require call_id")
        if self.kind in ("approval", "tool_call") and not self.tool:
            raise ValueError("approval and tool_call require tool")
        if self.kind == "approval" and self.approved is None:
            raise ValueError("approval requires approved")
        if self.kind == "tool_result" and self.ok is None:
            raise ValueError("tool_result requires ok")
        if any(not x.strip() or len(x) > 200 for x in self.evidence + self.citations):
            raise ValueError("evidence and citation IDs must be 1–200 characters")
        return self

class Trace(StrictModel):
    trace_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")
    scenario: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=100)
    events: list[Event] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def ordered(self):
        if any(b.offset_ms < a.offset_ms for a, b in zip(self.events, self.events[1:])):
            raise ValueError("events must be ordered by offset_ms")
        return self

class Policy(StrictModel):
    allowed_tools: list[str] = Field(default_factory=lambda: ["search_docs", "send_email"], max_length=100)
    approval_required: list[str] = Field(default_factory=lambda: ["send_email"], max_length=100)
    require_citations: bool = True
    max_tokens: int = Field(default=3000, ge=0, le=500_000_000)
    max_latency_ms: int = Field(default=5000, ge=0, le=3_600_000)
    max_regression_pct: float = Field(default=20, ge=0, le=1000, allow_inf_nan=False)

class Comparison(StrictModel):
    baseline: Trace
    candidate: Trace
    policy: Policy = Field(default_factory=Policy)

    @model_validator(mode="after")
    def same_scenario(self):
        if self.baseline.scenario != self.candidate.scenario:
            raise ValueError("baseline and candidate must use the same scenario")
        return self
