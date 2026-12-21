from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EvidenceCreate(BaseModel):
    evidence_type: str = Field(min_length=2, max_length=100)
    source_system: str = Field(min_length=2, max_length=200)
    source_reference: str | None = Field(default=None, max_length=500)
    content_digest: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    media_type: str | None = Field(default=None, max_length=150)
    observed_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    evidence_type: str
    source_system: str
    source_reference: str | None
    content_digest: str
    media_type: str | None
    observed_at: datetime | None
    recorded_by: str
    integrity_status: str
    metadata_json: dict[str, Any]
    created_at: datetime


class DigestVerificationRequest(BaseModel):
    content: str = Field(max_length=1_000_000)


class DigestVerificationRead(BaseModel):
    evidence_id: UUID
    expected_digest: str
    calculated_digest: str
    matches: bool


class EvidenceLinkCreate(BaseModel):
    control_reference: str = Field(min_length=2, max_length=200)
    policy_id: UUID | None = None
    policy_version: int | None = Field(default=None, ge=1)
    risk_id: UUID | None = None
    incident_id: UUID | None = None


class EvidenceLinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    evidence_id: UUID
    control_reference: str
    policy_id: UUID | None
    policy_version: int | None
    risk_id: UUID | None
    incident_id: UUID | None
    created_by: str
    created_at: datetime


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_id: str
    action: str
    target_type: str
    target_id: str
    outcome: str
    correlation_id: str | None
    event_data: dict[str, Any]
    created_at: datetime
    sequence_number: int
    previous_hash: str | None
    event_hash: str
    hash_algorithm: str


class AuditChainVerificationRead(BaseModel):
    tenant_id: str
    events_checked: int
    valid: bool
    first_invalid_sequence: int | None
    detail: str
