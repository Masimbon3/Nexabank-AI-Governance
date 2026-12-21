import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import TenantUser, require_permission
from app.db.session import get_db
from app.models.entities import AIAsset, AuditEvent
from app.models.operations import Incident, RiskRecord, SecuritySignal
from app.schemas.operations import (
    IncidentCreate,
    IncidentRead,
    IncidentUpdate,
    RiskCreate,
    RiskRead,
    RiskStatusUpdate,
    SignalCreate,
    SignalRead,
    SignalStatusUpdate,
)
from app.services.risk import validate_incident_transition

router = APIRouter(tags=["risk and security operations"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post("/risks", response_model=RiskRead, status_code=status.HTTP_201_CREATED)
async def create_risk(
    payload: RiskCreate,
    user: Annotated[TenantUser, Depends(require_permission("risks:write"))],
    db: DbSession,
) -> RiskRecord:
    if payload.asset_id is not None:
        asset = await db.scalar(
            select(AIAsset.id).where(
                AIAsset.id == payload.asset_id, AIAsset.tenant_id == user.tenant_id
            )
        )
        if asset is None:
            raise HTTPException(status_code=404, detail="AI asset not found")
    record = RiskRecord(
        tenant_id=user.tenant_id,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        owner=payload.owner,
        asset_id=payload.asset_id,
        likelihood=payload.likelihood,
        impact=payload.impact,
        residual_likelihood=payload.residual_likelihood,
        residual_impact=payload.residual_impact,
        inherent_score=payload.likelihood * payload.impact,
        residual_score=payload.residual_likelihood * payload.residual_impact,
        treatment_plan=payload.treatment_plan,
        created_by=user.subject,
    )
    db.add(record)
    db.add(AuditEvent(
        tenant_id=user.tenant_id, actor_id=user.subject, action="risk.created",
        target_type="risk", target_id=str(record.id), outcome="success",
        event_data={"inherent_score": record.inherent_score, "residual_score": record.residual_score},
    ))
    await db.commit()
    await db.refresh(record)
    return record


@router.get("/risks", response_model=list[RiskRead])
async def list_risks(
    user: Annotated[TenantUser, Depends(require_permission("risks:read"))],
    db: DbSession,
) -> list[RiskRecord]:
    result = await db.scalars(
        select(RiskRecord).where(RiskRecord.tenant_id == user.tenant_id)
        .order_by(RiskRecord.created_at.desc())
    )
    return list(result.all())


@router.patch("/risks/{risk_id}/status", response_model=RiskRead)
async def update_risk_status(
    risk_id: uuid.UUID,
    payload: RiskStatusUpdate,
    user: Annotated[TenantUser, Depends(require_permission("risks:write"))],
    db: DbSession,
) -> RiskRecord:
    record = await db.scalar(
        select(RiskRecord).where(RiskRecord.id == risk_id, RiskRecord.tenant_id == user.tenant_id)
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Risk record not found")
    previous = record.status
    record.status = payload.status
    if payload.treatment_plan is not None:
        record.treatment_plan = payload.treatment_plan
    db.add(AuditEvent(
        tenant_id=user.tenant_id, actor_id=user.subject, action="risk.status_updated",
        target_type="risk", target_id=str(record.id), outcome="success",
        event_data={"from": previous, "to": record.status},
    ))
    await db.commit()
    await db.refresh(record)
    return record


@router.post("/signals", response_model=SignalRead, status_code=status.HTTP_201_CREATED)
async def create_signal(
    payload: SignalCreate,
    user: Annotated[TenantUser, Depends(require_permission("signals:write"))],
    db: DbSession,
) -> SecuritySignal:
    if payload.asset_id is not None:
        asset = await db.scalar(
            select(AIAsset.id).where(
                AIAsset.id == payload.asset_id, AIAsset.tenant_id == user.tenant_id
            )
        )
        if asset is None:
            raise HTTPException(status_code=404, detail="AI asset not found")
    signal = SecuritySignal(
        tenant_id=user.tenant_id,
        source=payload.source,
        signal_type=payload.signal_type,
        severity=payload.severity,
        summary=payload.summary,
        asset_id=payload.asset_id,
        external_reference=payload.external_reference,
        details_digest=payload.details_digest,
    )
    db.add(signal)
    db.add(AuditEvent(
        tenant_id=user.tenant_id, actor_id=user.subject, action="security_signal.ingested",
        target_type="security_signal", target_id=str(signal.id), outcome="success",
        event_data={"severity": signal.severity, "source": signal.source},
    ))
    await db.commit()
    await db.refresh(signal)
    return signal


@router.get("/signals", response_model=list[SignalRead])
async def list_signals(
    user: Annotated[TenantUser, Depends(require_permission("signals:read"))],
    db: DbSession,
) -> list[SecuritySignal]:
    result = await db.scalars(
        select(SecuritySignal).where(SecuritySignal.tenant_id == user.tenant_id)
        .order_by(SecuritySignal.created_at.desc())
    )
    return list(result.all())


@router.patch("/signals/{signal_id}/status", response_model=SignalRead)
async def update_signal_status(
    signal_id: uuid.UUID,
    payload: SignalStatusUpdate,
    user: Annotated[TenantUser, Depends(require_permission("signals:write"))],
    db: DbSession,
) -> SecuritySignal:
    signal = await db.scalar(
        select(SecuritySignal).where(
            SecuritySignal.id == signal_id, SecuritySignal.tenant_id == user.tenant_id
        )
    )
    if signal is None:
        raise HTTPException(status_code=404, detail="Security signal not found")
    if signal.status != "new":
        raise HTTPException(status_code=409, detail="Only new signals can be triaged")
    previous = signal.status
    signal.status = payload.status
    db.add(AuditEvent(
        tenant_id=user.tenant_id, actor_id=user.subject, action="security_signal.triaged",
        target_type="security_signal", target_id=str(signal.id), outcome="success",
        event_data={"from": previous, "to": signal.status},
    ))
    await db.commit()
    await db.refresh(signal)
    return signal


@router.post("/incidents", response_model=IncidentRead, status_code=status.HTTP_201_CREATED)
async def create_incident(
    payload: IncidentCreate,
    user: Annotated[TenantUser, Depends(require_permission("incidents:write"))],
    db: DbSession,
) -> Incident:
    if payload.source_signal_id is not None:
        signal = await db.scalar(
            select(SecuritySignal).where(
                SecuritySignal.id == payload.source_signal_id,
                SecuritySignal.tenant_id == user.tenant_id,
            )
        )
        if signal is None:
            raise HTTPException(status_code=404, detail="Security signal not found")
        signal.status = "incident"
    incident = Incident(
        tenant_id=user.tenant_id,
        title=payload.title,
        description=payload.description,
        severity=payload.severity,
        assignee=payload.assignee,
        source_signal_id=payload.source_signal_id,
        created_by=user.subject,
    )
    db.add(incident)
    db.add(AuditEvent(
        tenant_id=user.tenant_id, actor_id=user.subject, action="incident.created",
        target_type="incident", target_id=str(incident.id), outcome="success",
        event_data={"severity": incident.severity, "source_signal_id": str(payload.source_signal_id) if payload.source_signal_id else None},
    ))
    await db.commit()
    await db.refresh(incident)
    return incident


@router.get("/incidents", response_model=list[IncidentRead])
async def list_incidents(
    user: Annotated[TenantUser, Depends(require_permission("incidents:read"))],
    db: DbSession,
) -> list[Incident]:
    result = await db.scalars(
        select(Incident).where(Incident.tenant_id == user.tenant_id)
        .order_by(Incident.created_at.desc())
    )
    return list(result.all())


@router.patch("/incidents/{incident_id}", response_model=IncidentRead)
async def update_incident(
    incident_id: uuid.UUID,
    payload: IncidentUpdate,
    user: Annotated[TenantUser, Depends(require_permission("incidents:write"))],
    db: DbSession,
) -> Incident:
    incident = await db.scalar(
        select(Incident).where(
            Incident.id == incident_id, Incident.tenant_id == user.tenant_id
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    if payload.status != incident.status and not validate_incident_transition(
        incident.status, payload.status
    ):
        raise HTTPException(status_code=409, detail="Incident status transition is not permitted")
    previous = incident.status
    incident.status = payload.status
    if payload.assignee is not None:
        incident.assignee = payload.assignee
    if payload.resolution is not None:
        incident.resolution = payload.resolution
    if incident.status == "resolved" and not incident.resolution:
        raise HTTPException(status_code=422, detail="A resolution summary is required")
    db.add(AuditEvent(
        tenant_id=user.tenant_id, actor_id=user.subject, action="incident.updated",
        target_type="incident", target_id=str(incident.id), outcome="success",
        event_data={"from": previous, "to": incident.status},
    ))
    await db.commit()
    await db.refresh(incident)
    return incident
