import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import CurrentTenantUser, TenantUser, require_permission
from app.db.session import get_db
from app.models import AIAsset, AuditEvent
from app.schemas.assets import AssetCreate, AssetRead

router = APIRouter(prefix="/assets", tags=["AI assets"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post("", response_model=AssetRead, status_code=status.HTTP_201_CREATED)
async def create_asset(
    payload: AssetCreate,
    principal: Annotated[TenantUser, Depends(require_permission("assets:write"))],
    db: DbSession,
) -> AIAsset:
    asset = AIAsset(
        tenant_id=principal.tenant_id,
        name=payload.name,
        asset_type=payload.asset_type,
        description=payload.description,
        owner=payload.owner,
        business_function=payload.business_function,
        metadata_json=payload.metadata,
    )
    db.add(asset)
    await db.flush()
    db.add(
        AuditEvent(
            tenant_id=principal.tenant_id,
            actor_id=principal.subject,
            action="ai_asset.created",
            target_type="ai_asset",
            target_id=str(asset.id),
            outcome="success",
            event_data={"asset_type": asset.asset_type, "name": asset.name},
        )
    )
    await db.commit()
    await db.refresh(asset)
    return asset


@router.get("", response_model=list[AssetRead])
async def list_assets(
    principal: Annotated[TenantUser, Depends(require_permission("assets:read"))],
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AIAsset]:
    result = await db.scalars(
        select(AIAsset)
        .where(AIAsset.tenant_id == principal.tenant_id)
        .order_by(AIAsset.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.all())


@router.get("/{asset_id}", response_model=AssetRead)
async def get_asset(
    asset_id: uuid.UUID,
    principal: Annotated[TenantUser, Depends(require_permission("assets:read"))],
    db: DbSession,
) -> AIAsset:
    asset = await db.scalar(
        select(AIAsset).where(
            AIAsset.id == asset_id,
            AIAsset.tenant_id == principal.tenant_id,
        )
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="AI asset not found")
    return asset
