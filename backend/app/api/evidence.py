import hashlib
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import TenantUser, require_permission
from app.db.session import get_db
from app.models.entities import AuditEvent
from app.models.evidence import EvidenceControlLink, EvidenceRecord
from app.models.operations import Incident, RiskRecord
from app.models.policy import Policy
from app.schemas.evidence import (
    AuditChainVerificationRead,
    AuditEventRead,
    DigestVerificationRead,
    DigestVerificationRequest,
    EvidenceCreate,
    EvidenceLinkCreate,
    EvidenceLinkRead,
    EvidenceRead,
)
from app.services.audit_integrity import verify_event_chain

router = APIRouter(tags=["evidence and assurance"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post("/evidence", response_model=EvidenceRead, status_code=status.HTTP_201_CREATED)
async def create_evidence(
    payload: EvidenceCreate,
    user: Annotated[TenantUser, Depends(require_permission("evidence:write"))],
    db: DbSession,
) -> EvidenceRecord:
    record = EvidenceRecord(
        tenant_id=user.tenant_id,
        evidence_type=payload.evidence_type,
        source_system=payload.source_system,
        source_reference=payload.source_reference,
        content_digest=payload.content_digest.lower(),
        media_type=payload.media_type,
        observed_at=payload.observed_at,
        recorded_by=user.subject,
        metadata_json=payload.metadata,
    )
    db.add(record)
    await db.flush()
    db.add(AuditEvent(
        tenant_id=user.tenant_id, actor_id=user.subject, action="evidence.registered",
        target_type="evidence", target_id=str(record.id), outcome="success",
        event_data={"evidence_type": record.evidence_type, "source_system": record.source_system,
                    "content_digest": record.content_digest},
    ))
    await db.commit()
    await db.refresh(record)
    return record


@router.get("/evidence", response_model=list[EvidenceRead])
async def list_evidence(
    user: Annotated[TenantUser, Depends(require_permission("evidence:read"))],
    db: DbSession,
) -> list[EvidenceRecord]:
    result = await db.scalars(
        select(EvidenceRecord).where(EvidenceRecord.tenant_id == user.tenant_id)
        .order_by(EvidenceRecord.created_at.desc())
    )
    return list(result.all())


@router.post("/evidence/{evidence_id}/verify", response_model=DigestVerificationRead)
async def verify_evidence_digest(
    evidence_id: uuid.UUID,
    payload: DigestVerificationRequest,
    user: Annotated[TenantUser, Depends(require_permission("evidence:verify"))],
    db: DbSession,
) -> DigestVerificationRead:
    record = await db.scalar(select(EvidenceRecord).where(
        EvidenceRecord.id == evidence_id, EvidenceRecord.tenant_id == user.tenant_id
    ))
    if record is None:
        raise HTTPException(status_code=404, detail="Evidence record not found")
    calculated = hashlib.sha256(payload.content.encode("utf-8")).hexdigest()
    matches = calculated == record.content_digest
    record.integrity_status = "verified" if matches else "failed"
    db.add(AuditEvent(
        tenant_id=user.tenant_id, actor_id=user.subject, action="evidence.digest_verified",
        target_type="evidence", target_id=str(record.id),
        outcome="success" if matches else "failure",
        event_data={"expected_digest": record.content_digest, "calculated_digest": calculated,
                    "matches": matches},
    ))
    await db.commit()
    return DigestVerificationRead(
        evidence_id=record.id, expected_digest=record.content_digest,
        calculated_digest=calculated, matches=matches,
    )


@router.post("/evidence/{evidence_id}/links", response_model=EvidenceLinkRead,
             status_code=status.HTTP_201_CREATED)
async def link_evidence(
    evidence_id: uuid.UUID,
    payload: EvidenceLinkCreate,
    user: Annotated[TenantUser, Depends(require_permission("evidence:write"))],
    db: DbSession,
) -> EvidenceControlLink:
    evidence = await db.scalar(select(EvidenceRecord.id).where(
        EvidenceRecord.id == evidence_id, EvidenceRecord.tenant_id == user.tenant_id
    ))
    if evidence is None:
        raise HTTPException(status_code=404, detail="Evidence record not found")
    if not any((payload.policy_id, payload.risk_id, payload.incident_id)):
        raise HTTPException(status_code=422, detail="Link evidence to a policy, risk or incident")
    if payload.policy_id and await db.scalar(select(Policy.id).where(
        Policy.id == payload.policy_id, Policy.tenant_id == user.tenant_id
    )) is None:
        raise HTTPException(status_code=404, detail="Policy not found")
    if payload.risk_id and await db.scalar(select(RiskRecord.id).where(
        RiskRecord.id == payload.risk_id, RiskRecord.tenant_id == user.tenant_id
    )) is None:
        raise HTTPException(status_code=404, detail="Risk record not found")
    if payload.incident_id and await db.scalar(select(Incident.id).where(
        Incident.id == payload.incident_id, Incident.tenant_id == user.tenant_id
    )) is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    link = EvidenceControlLink(
        tenant_id=user.tenant_id, evidence_id=evidence_id,
        control_reference=payload.control_reference, policy_id=payload.policy_id,
        policy_version=payload.policy_version, risk_id=payload.risk_id,
        incident_id=payload.incident_id, created_by=user.subject,
    )
    db.add(link)
    db.add(AuditEvent(
        tenant_id=user.tenant_id, actor_id=user.subject, action="evidence.linked",
        target_type="evidence", target_id=str(evidence_id), outcome="success",
        event_data={"control_reference": payload.control_reference,
                    "policy_id": str(payload.policy_id) if payload.policy_id else None,
                    "policy_version": payload.policy_version,
                    "risk_id": str(payload.risk_id) if payload.risk_id else None,
                    "incident_id": str(payload.incident_id) if payload.incident_id else None},
    ))
    await db.commit()
    await db.refresh(link)
    return link


@router.get("/evidence/{evidence_id}/links", response_model=list[EvidenceLinkRead])
async def list_evidence_links(
    evidence_id: uuid.UUID,
    user: Annotated[TenantUser, Depends(require_permission("evidence:read"))],
    db: DbSession,
) -> list[EvidenceControlLink]:
    exists = await db.scalar(select(EvidenceRecord.id).where(
        EvidenceRecord.id == evidence_id, EvidenceRecord.tenant_id == user.tenant_id
    ))
    if exists is None:
        raise HTTPException(status_code=404, detail="Evidence record not found")
    result = await db.scalars(select(EvidenceControlLink).where(
        EvidenceControlLink.evidence_id == evidence_id,
        EvidenceControlLink.tenant_id == user.tenant_id,
    ))
    return list(result.all())


@router.get("/audit/events", response_model=list[AuditEventRead])
async def list_audit_events(
    user: Annotated[TenantUser, Depends(require_permission("audit:read"))],
    db: DbSession,
    limit: int = 100,
) -> list[AuditEvent]:
    if limit < 1 or limit > 500:
        raise HTTPException(status_code=422, detail="Limit must be between 1 and 500")
    result = await db.scalars(select(AuditEvent).where(
        AuditEvent.tenant_id == user.tenant_id
    ).order_by(AuditEvent.sequence_number.desc()).limit(limit))
    return list(result.all())


@router.get("/audit/verify", response_model=AuditChainVerificationRead)
async def verify_audit_chain(
    user: Annotated[TenantUser, Depends(require_permission("audit:verify"))],
    db: DbSession,
) -> AuditChainVerificationRead:
    result = await db.scalars(select(AuditEvent).where(
        AuditEvent.tenant_id == user.tenant_id
    ).order_by(AuditEvent.sequence_number.asc()))
    events = list(result.all())
    valid, invalid_sequence = verify_event_chain(events)
    return AuditChainVerificationRead(
        tenant_id=user.tenant_id, events_checked=len(events), valid=valid,
        first_invalid_sequence=invalid_sequence,
        detail="Audit chain verified" if valid else "Audit chain integrity check failed",
    )


@router.get("/audit/export")
async def export_audit_bundle(
    user: Annotated[TenantUser, Depends(require_permission("audit:read"))],
    db: DbSession,
) -> dict:
    events = await db.scalars(select(AuditEvent).where(
        AuditEvent.tenant_id == user.tenant_id
    ).order_by(AuditEvent.sequence_number.asc()))
    evidence = await db.scalars(select(EvidenceRecord).where(
        EvidenceRecord.tenant_id == user.tenant_id
    ).order_by(EvidenceRecord.created_at.asc()))
    links = await db.scalars(select(EvidenceControlLink).where(
        EvidenceControlLink.tenant_id == user.tenant_id
    ).order_by(EvidenceControlLink.created_at.asc()))
    return {
        "schema_version": "1.0",
        "tenant_id": user.tenant_id,
        "audit_events": [AuditEventRead.model_validate(item).model_dump(mode="json") for item in events],
        "evidence": [EvidenceRead.model_validate(item).model_dump(mode="json") for item in evidence],
        "evidence_links": [EvidenceLinkRead.model_validate(item).model_dump(mode="json") for item in links],
    }
