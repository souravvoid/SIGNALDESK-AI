"""Agent I/O schemas (docs/API_CONTRACTS.md §3). Direction is NEVER a
model field — `direction_of()` in validators derives it from p_up_30d."""

from pydantic import BaseModel, Field


class Claim(BaseModel):
    text: str
    evidence_ids: list[str] = Field(min_length=1)


class BullOutput(BaseModel):
    stance_summary: str
    claims: list[Claim] = Field(min_length=1)


class BearOutput(BaseModel):
    stance_summary: str
    claims: list[Claim] = Field(min_length=1)


class RiskItem(BaseModel):
    text: str
    severity: str = "medium"
    evidence_ids: list[str] = Field(default_factory=list)


class ConflictItem(BaseModel):
    text: str
    evidence_ids: list[str] = Field(default_factory=list)


class FlagItem(BaseModel):
    code: str
    evidence_ids: list[str] = Field(default_factory=list)
    note: str = ""


class RiskOutput(BaseModel):
    risks: list[RiskItem] = Field(default_factory=list)
    conflicts: list[ConflictItem] = Field(default_factory=list)
    flags: list[FlagItem] = Field(default_factory=list)


class ScenarioWeights(BaseModel):
    bull: float
    base: float
    bear: float


class JudgeOutput(BaseModel):
    p_up_30d: float
    scenarios: ScenarioWeights
    reasons: list[Claim] = Field(default_factory=list)
    risks: list[Claim] = Field(default_factory=list)
    disagreement_notes: list[str] = Field(default_factory=list)
    insufficient_evidence: bool = False


class ResearchRejected(BaseModel):
    evidence_id: str
    reason: str


class ResearchOutput(BaseModel):
    accepted_ids: list[str] = Field(default_factory=list)
    rejected: list[ResearchRejected] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
