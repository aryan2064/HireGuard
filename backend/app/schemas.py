from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class InvestigationCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=1, max_length=50000)

    @field_validator('title', 'text')
    @classmethod
    def not_blank(cls, value: str):
        if not value.strip():
            raise ValueError('Must not be blank')
        return value.strip()

class InvestigationRead(InvestigationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    status: Literal['draft', 'analyzed', 'stale']
    created_at: str
    revision: int
    archived: bool
    evidence_version: int
    run_history: list[dict] = Field(default_factory=list)
    risk_score: float | None = None
    coverage: float = 0
    assessment: str = 'Analysis not yet available'
    findings: list[dict] = Field(default_factory=list)
    entities: dict = Field(default_factory=dict)
    analysis_version: str | None = None
    verification: dict = Field(default_factory=dict)
    consistency: dict = Field(default_factory=dict)
    detectors: dict = Field(default_factory=dict)

class FindingRead(BaseModel):
    source_id: str | None = None
    related_source_ids: list[str] = Field(default_factory=list)
    start: int | None = None
    end: int | None = None
    action: str | None = None
    category: str
    severity: str
    score: int
    method: str
    evidence: str
    explanation: str

class SourceCreate(BaseModel):
    source_type: Literal['text', 'job_description', 'recruiter_message', 'offer_letter', 'url'] = 'text'
    content: str = Field(min_length=1, max_length=50000)

    @field_validator('content')
    @classmethod
    def source_not_blank(cls, value: str):
        if not value.strip():
            raise ValueError('Must not be blank')
        return value.strip()

class CaseCreate(InvestigationCreate):
    sources: list[SourceCreate] = Field(default_factory=list, max_length=12)

class CaseChange(InvestigationCreate):
    revision: int = Field(ge=1)
    sources: list[SourceCreate] = Field(default_factory=list, max_length=12)
    remove: list[str] = Field(default_factory=list, max_length=50)

class WebsiteInput(BaseModel):
    url: str = Field(min_length=8, max_length=2048)

class SourceRead(SourceCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    investigation_id: str
    created_at: str

class CommunityReportCreate(BaseModel):
    description: str = Field(min_length=10, max_length=50000)

    @field_validator('description')
    @classmethod
    def report_not_blank(cls, value: str):
        if len(value.strip()) < 10:
            raise ValueError('Enter at least 10 characters')
        return value.strip()


class ModerationDecision(BaseModel):
    status: Literal['approved','rejected']


class CommunityReportRead(CommunityReportCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    moderation_status: Literal['pending', 'approved', 'rejected']
    created_at: str

class CaseSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    status: str
    created_at: str
    revision: int
    archived: bool
    assessment: str
    risk_score: float | None

class ArchiveChange(BaseModel):
    archived: bool
    revision: int = Field(ge=1)
