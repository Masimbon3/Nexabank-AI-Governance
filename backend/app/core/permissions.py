from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import Principal, require_principal
from app.db.session import get_db
from app.models.tenant import Tenant, TenantMembership

AUDIT_READ = {"audit:read", "audit:verify"}
EVIDENCE_READ = {"evidence:read"}
EVIDENCE_WRITE = {"evidence:write", "evidence:verify"}
ASSESSMENT_READ = {"assessments:read"}
ASSESSMENT_WRITE = {"assessments:write", "assessments:report"}

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "tenant_owner": {
        "tenant:read", "tenant:manage", "members:read", "members:manage",
        "assets:read", "assets:write", *AUDIT_READ, *EVIDENCE_READ, *EVIDENCE_WRITE,
        *ASSESSMENT_READ, *ASSESSMENT_WRITE,
        "policies:read", "policies:write", "policies:activate", "policies:evaluate",
        "risks:read", "risks:write", "signals:read", "signals:write",
        "incidents:read", "incidents:write",
    },
    "security_administrator": {
        "tenant:read", "members:read", "assets:read", "assets:write",
        *AUDIT_READ, *EVIDENCE_READ, *EVIDENCE_WRITE, *ASSESSMENT_READ, *ASSESSMENT_WRITE,
        "policies:read", "policies:write", "policies:activate", "policies:evaluate",
        "risks:read", "risks:write", "signals:read", "signals:write",
        "incidents:read", "incidents:write",
    },
    "ai_governance_lead": {
        "tenant:read", "assets:read", "assets:write", *AUDIT_READ,
        *EVIDENCE_READ, *EVIDENCE_WRITE, *ASSESSMENT_READ, *ASSESSMENT_WRITE,
        "policies:read", "policies:write", "policies:activate", "policies:evaluate",
        "risks:read", "risks:write", "signals:read", "incidents:read",
    },
    "auditor": {
        "tenant:read", "assets:read", *AUDIT_READ, *EVIDENCE_READ, *ASSESSMENT_READ,
        "policies:read", "policies:evaluate", "risks:read", "signals:read", "incidents:read",
    },
    "incident_responder": {
        "tenant:read", "assets:read", *AUDIT_READ, *EVIDENCE_READ, *ASSESSMENT_READ,
        "policies:read", "policies:evaluate", "risks:read", "signals:read", "signals:write",
        "incidents:read", "incidents:write",
    },
    "read_only_executive": {
        "tenant:read", "assets:read", *EVIDENCE_READ, *ASSESSMENT_READ,
        "policies:read", "risks:read", "signals:read", "incidents:read",
    },
}


@dataclass(frozen=True)
class TenantUser:
    subject: str
    tenant_id: str
    role: str
    permissions: frozenset[str]


async def get_tenant_user(
    principal: Annotated[Principal, Depends(require_principal)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TenantUser:
    tenant = await db.get(Tenant, principal.tenant_id)
    if tenant is None or tenant.status != "active":
        raise HTTPException(status_code=403, detail="Tenant is not active")
    membership = await db.scalar(
        select(TenantMembership).where(
            TenantMembership.tenant_id == principal.tenant_id,
            TenantMembership.user_id == principal.subject,
            TenantMembership.status == "active",
        )
    )
    if membership is None:
        raise HTTPException(status_code=403, detail="Active tenant membership required")
    permissions = ROLE_PERMISSIONS.get(membership.role)
    if permissions is None:
        raise HTTPException(status_code=403, detail="Membership role is not recognised")
    return TenantUser(
        subject=principal.subject, tenant_id=principal.tenant_id,
        role=membership.role, permissions=frozenset(permissions),
    )


CurrentTenantUser = Annotated[TenantUser, Depends(get_tenant_user)]


def require_permission(permission: str):
    async def dependency(user: CurrentTenantUser) -> TenantUser:
        if permission not in user.permissions:
            raise HTTPException(status_code=403, detail="Insufficient tenant permissions")
        return user
    return dependency
