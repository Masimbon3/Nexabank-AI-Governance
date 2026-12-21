from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

AssessmentStatus = Literal["draft", "in_progress", "ready_for_review", "closed"]
FindingSeverity = Literal["low", "medium", "high", "critical"]
FindingStatus = Literal["open", "in_progress", "remediated", "accepted", "closed"]
ReportConclusion = Literal["effective", "effective_with_findings", "ineffective", "inconclusive"]


class AssessmentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    system_name: str = Field(min_length=2, max_length=200)
    objective: str = Field(min_length=10, max_length=5000)
    scope: str = Field(min_length=10, max_length=10000)
    criteria: list[str] = Field(default_factory=list, max_length=100)


class AssessmentStatusUpdate(BaseModel):
    status: AssessmentStatus


class AssessmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    system_name: str
    objective: str
    scope: str
    criteria: list[str]
    status: AssessmentStatus
    created_by: str
    created_at: datetime
    updated_at: datetime


class FindingCreate(BaseModel):
    control_reference: str = Field(min_length=2, max_length=200)
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=10000)
    severity: FindingSeverity
    recommendation: str = Field(min_length=10, max_length=10000)
    owner: str | None = Field(default=None, max_length=200)
    due_date: date | None = None
    evidence_id: UUID | None = None


class FindingStatusUpdate(BaseModel):
    status: FindingStatus


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    assessment_id: UUID
    control_reference: str
    title: str
    description: str
    severity: FindingSeverity
    recommendation: str
    owner: str | None
    due_date: date | None
    status: FindingStatus
    evidence_id: UUID | None
    created_by: str
    created_at: datetime
    updated_at: datetime


class ReportCreate(BaseModel):
    conclusion: ReportConclusion
    executive_summary: str = Field(min_length=30, max_length=10000)


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    assessment_id: UUID
    report_version: int
    conclusion: ReportConclusion
    executive_summary: str
    report_snapshot: dict[str, Any]
    snapshot_digest: str
    issued_by: str
    issued_at: datetime
