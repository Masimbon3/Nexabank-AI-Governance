from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TenantRole = Literal[
    "tenant_owner",
    "security_administrator",
    "ai_governance_lead",
    "auditor",
    "incident_responder",
    "read_only_executive",
]


class TenantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    status: str
    created_at: datetime


class MemberCreate(BaseModel):
    user_id: str = Field(min_length=2, max_length=200)
    role: TenantRole


class MemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    role: str
    status: str
    created_at: datetime
