from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import CurrentTenantUser, require_permission
from app.db.session import get_db
from app.models.entities import AuditEvent
from app.models.tenant import Tenant, TenantMembership
from app.schemas.tenants import MemberCreate, MemberRead, TenantRead

router = APIRouter(prefix="/tenants", tags=["tenant administration"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/current", response_model=TenantRead)
async def current_tenant(
    user: Annotated[CurrentTenantUser, Depends(require_permission("tenant:read"))],
    db: DbSession,
) -> Tenant:
    tenant = await db.get(Tenant, user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant


@router.get("/current/members", response_model=list[MemberRead])
async def list_members(
    user: Annotated[CurrentTenantUser, Depends(require_permission("members:read"))],
    db: DbSession,
) -> list[TenantMembership]:
    result = await db.scalars(
        select(TenantMembership)
        .where(TenantMembership.tenant_id == user.tenant_id)
        .order_by(TenantMembership.created_at.asc())
    )
    return list(result.all())


@router.post(
    "/current/members",
    response_model=MemberRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    payload: MemberCreate,
    user: Annotated[CurrentTenantUser, Depends(require_permission("members:manage"))],
    db: DbSession,
) -> TenantMembership:
    if payload.role == "tenant_owner":
        raise HTTPException(
            status_code=403,
            detail="Tenant owner assignment requires the controlled owner-transfer process",
        )

    existing = await db.scalar(
        select(TenantMembership).where(
            TenantMembership.tenant_id == user.tenant_id,
            TenantMembership.user_id == payload.user_id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Tenant membership already exists")

    member = TenantMembership(
        tenant_id=user.tenant_id,
        user_id=payload.user_id,
        role=payload.role,
        status="active",
    )
    db.add(member)
    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="tenant_member.created",
            target_type="tenant_membership",
            target_id=payload.user_id,
            outcome="success",
            event_data={"role": payload.role},
        )
    )
    await db.commit()
    await db.refresh(member)
    return member
