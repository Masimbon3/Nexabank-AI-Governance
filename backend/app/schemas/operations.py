from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

RiskStatus = Literal["open", "treating", "accepted", "closed"]
SignalSeverity = Literal["low", "medium", "high", "critical"]
SignalStatus = Literal["new", "triaged", "dismissed", "incident"]
IncidentStatus = Literal["open", "investigating", "contained", "resolved", "closed"]


class RiskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=1, max_length=5000)
    category: str = Field(min_length=2, max_length=100)
    owner: str = Field(min_length=2, max_length=200)
    asset_id: UUID | None = None
    likelihood: int = Field(ge=1, le=5)
    impact: int = Field(ge=1, le=5)
    residual_likelihood: int = Field(ge=1, le=5)
    residual_impact: int = Field(ge=1, le=5)
    treatment_plan: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def residual_not_higher_without_reason(self):
        if self.residual_likelihood * self.residual_impact > self.likelihood * self.impact:
            raise ValueError("Residual risk score cannot exceed inherent risk score")
        return self


class RiskStatusUpdate(BaseModel):
    status: RiskStatus
    treatment_plan: str | None = Field(default=None, max_length=5000)


class RiskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str
    category: str
    owner: str
    asset_id: UUID | None
    likelihood: int
    impact: int
    residual_likelihood: int
    residual_impact: int
    inherent_score: int
    residual_score: int
    inherent_band: Literal["low", "medium", "high", "critical"]
    residual_band: Literal["low", "medium", "high", "critical"]
    status: RiskStatus
    treatment_plan: str | None
    created_by: str
    created_at: datetime
    updated_at: datetime


class SignalCreate(BaseModel):
    source: str = Field(min_length=2, max_length=100)
    signal_type: str = Field(min_length=2, max_length=100)
    severity: SignalSeverity
    summary: str = Field(min_length=3, max_length=500)
    asset_id: UUID | None = None
    external_reference: str | None = Field(default=None, max_length=200)
    details_digest: str | None = Field(default=None, min_length=64, max_length=64, pattern=r"^[a-fA-F0-9]{64}$")


class SignalStatusUpdate(BaseModel):
    status: Literal["triaged", "dismissed"]


class SignalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source: str
    signal_type: str
    severity: SignalSeverity
    summary: str
    asset_id: UUID | None
    external_reference: str | None
    details_digest: str | None
    status: SignalStatus
    created_at: datetime


class IncidentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=1, max_length=5000)
    severity: SignalSeverity
    assignee: str | None = Field(default=None, max_length=200)
    source_signal_id: UUID | None = None


class IncidentUpdate(BaseModel):
    status: IncidentStatus
    assignee: str | None = Field(default=None, max_length=200)
    resolution: str | None = Field(default=None, max_length=5000)


class IncidentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str
    severity: SignalSeverity
    status: IncidentStatus
    assignee: str | None
    source_signal_id: UUID | None
    resolution: str | None
    created_by: str
    created_at: datetime
    updated_at: datetime
