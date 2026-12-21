import hashlib
import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import TenantUser, require_permission
from app.db.session import get_db
from app.models.assurance import AssuranceAssessment, AssuranceReport, AssessmentFinding
from app.models.entities import AuditEvent
from app.models.evidence import EvidenceRecord
from app.schemas.assurance import (
    AssessmentCreate,
    AssessmentRead,
    AssessmentStatusUpdate,
    FindingCreate,
    FindingRead,
    FindingStatusUpdate,
    ReportCreate,
    ReportRead,
)

router = APIRouter(tags=["assurance assessments"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_assessment(
    db: AsyncSession, assessment_id: uuid.UUID, tenant_id: str
) -> AssuranceAssessment:
    record = await db.scalar(
        select(AssuranceAssessment).where(
            AssuranceAssessment.id == assessment_id,
            AssuranceAssessment.tenant_id == tenant_id,
        )
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return record


@router.post(
    "/assessments",
    response_model=AssessmentRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_assessment(
    payload: AssessmentCreate,
    user: Annotated[TenantUser, Depends(require_permission("assessments:write"))],
    db: DbSession,
) -> AssuranceAssessment:
    record = AssuranceAssessment(
        tenant_id=user.tenant_id,
        title=payload.title,
        system_name=payload.system_name,
        objective=payload.objective,
        scope=payload.scope,
        criteria=payload.criteria,
        created_by=user.subject,
    )
    db.add(record)
    await db.flush()
    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="assessment.created",
            target_type="assessment",
            target_id=str(record.id),
            outcome="success",
            event_data={
                "system_name": record.system_name,
                "criteria_count": len(record.criteria),
            },
        )
    )
    await db.commit()
    await db.refresh(record)
    return record


@router.get("/assessments", response_model=list[AssessmentRead])
async def list_assessments(
    user: Annotated[TenantUser, Depends(require_permission("assessments:read"))],
    db: DbSession,
) -> list[AssuranceAssessment]:
    rows = await db.scalars(
        select(AssuranceAssessment)
        .where(AssuranceAssessment.tenant_id == user.tenant_id)
        .order_by(AssuranceAssessment.created_at.desc())
    )
    return list(rows.all())


@router.patch(
    "/assessments/{assessment_id}/status",
    response_model=AssessmentRead,
)
async def update_assessment_status(
    assessment_id: uuid.UUID,
    payload: AssessmentStatusUpdate,
    user: Annotated[TenantUser, Depends(require_permission("assessments:write"))],
    db: DbSession,
) -> AssuranceAssessment:
    record = await get_assessment(db, assessment_id, user.tenant_id)
    if record.status == "closed" and payload.status != "closed":
        raise HTTPException(status_code=409, detail="Closed assessments cannot be reopened")
    previous = record.status
    record.status = payload.status
    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="assessment.status_updated",
            target_type="assessment",
            target_id=str(record.id),
            outcome="success",
            event_data={"from": previous, "to": record.status},
        )
    )
    await db.commit()
    await db.refresh(record)
    return record


@router.post(
    "/assessments/{assessment_id}/findings",
    response_model=FindingRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_finding(
    assessment_id: uuid.UUID,
    payload: FindingCreate,
    user: Annotated[TenantUser, Depends(require_permission("assessments:write"))],
    db: DbSession,
) -> AssessmentFinding:
    assessment = await get_assessment(db, assessment_id, user.tenant_id)
    if assessment.status == "closed":
        raise HTTPException(status_code=409, detail="Closed assessments cannot accept findings")
    if payload.evidence_id is not None:
        evidence_id = await db.scalar(
            select(EvidenceRecord.id).where(
                EvidenceRecord.id == payload.evidence_id,
                EvidenceRecord.tenant_id == user.tenant_id,
            )
        )
        if evidence_id is None:
            raise HTTPException(status_code=404, detail="Evidence record not found")
    finding = AssessmentFinding(
        tenant_id=user.tenant_id,
        assessment_id=assessment.id,
        control_reference=payload.control_reference,
        title=payload.title,
        description=payload.description,
        severity=payload.severity,
        recommendation=payload.recommendation,
        owner=payload.owner,
        due_date=payload.due_date,
        evidence_id=payload.evidence_id,
        created_by=user.subject,
    )
    db.add(finding)
    await db.flush()
    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="assessment_finding.created",
            target_type="assessment_finding",
            target_id=str(finding.id),
            outcome="success",
            event_data={
                "assessment_id": str(assessment.id),
                "control_reference": finding.control_reference,
                "severity": finding.severity,
                "evidence_id": str(finding.evidence_id) if finding.evidence_id else None,
            },
        )
    )
    await db.commit()
    await db.refresh(finding)
    return finding


@router.get(
    "/assessments/{assessment_id}/findings",
    response_model=list[FindingRead],
)
async def list_findings(
    assessment_id: uuid.UUID,
    user: Annotated[TenantUser, Depends(require_permission("assessments:read"))],
    db: DbSession,
) -> list[AssessmentFinding]:
    await get_assessment(db, assessment_id, user.tenant_id)
    rows = await db.scalars(
        select(AssessmentFinding)
        .where(
            AssessmentFinding.assessment_id == assessment_id,
            AssessmentFinding.tenant_id == user.tenant_id,
        )
        .order_by(AssessmentFinding.created_at.asc())
    )
    return list(rows.all())


@router.patch(
    "/assessments/{assessment_id}/findings/{finding_id}/status",
    response_model=FindingRead,
)
async def update_finding_status(
    assessment_id: uuid.UUID,
    finding_id: uuid.UUID,
    payload: FindingStatusUpdate,
    user: Annotated[TenantUser, Depends(require_permission("assessments:write"))],
    db: DbSession,
) -> AssessmentFinding:
    await get_assessment(db, assessment_id, user.tenant_id)
    finding = await db.scalar(
        select(AssessmentFinding).where(
            AssessmentFinding.id == finding_id,
            AssessmentFinding.assessment_id == assessment_id,
            AssessmentFinding.tenant_id == user.tenant_id,
        )
    )
    if finding is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    previous = finding.status
    finding.status = payload.status
    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="assessment_finding.status_updated",
            target_type="assessment_finding",
            target_id=str(finding.id),
            outcome="success",
            event_data={
                "from": previous,
                "to": finding.status,
                "assessment_id": str(assessment_id),
            },
        )
    )
    await db.commit()
    await db.refresh(finding)
    return finding


@router.post(
    "/assessments/{assessment_id}/reports",
    response_model=ReportRead,
    status_code=status.HTTP_201_CREATED,
)
async def issue_assurance_report(
    assessment_id: uuid.UUID,
    payload: ReportCreate,
    user: Annotated[TenantUser, Depends(require_permission("assessments:report"))],
    db: DbSession,
) -> AssuranceReport:
    assessment = await db.scalar(
        select(AssuranceAssessment)
        .where(
            AssuranceAssessment.id == assessment_id,
            AssuranceAssessment.tenant_id == user.tenant_id,
        )
        .with_for_update()
    )
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    if assessment.status not in {"ready_for_review", "closed"}:
        raise HTTPException(
            status_code=409,
            detail="Assessment must be ready for review before report issuance",
        )
    findings_result = await db.scalars(
        select(AssessmentFinding)
        .where(
            AssessmentFinding.assessment_id == assessment_id,
            AssessmentFinding.tenant_id == user.tenant_id,
        )
        .order_by(AssessmentFinding.created_at.asc())
    )
    findings = list(findings_result.all())
    if not findings and payload.conclusion != "effective":
        raise HTTPException(
            status_code=422,
            detail="An assessment without findings must use an effective conclusion",
        )
    has_open_findings = any(
        item.status in {"open", "in_progress"} for item in findings
    )
    if has_open_findings and payload.conclusion == "effective":
        raise HTTPException(
            status_code=422,
            detail="Open findings prevent an effective conclusion",
        )
    latest_version = await db.scalar(
        select(func.max(AssuranceReport.report_version)).where(
            AssuranceReport.assessment_id == assessment_id,
            AssuranceReport.tenant_id == user.tenant_id,
        )
    )
    snapshot = {
        "assessment": {
            "id": str(assessment.id),
            "title": assessment.title,
            "system_name": assessment.system_name,
            "objective": assessment.objective,
            "scope": assessment.scope,
            "criteria": assessment.criteria,
        },
        "findings": [
            {
                "id": str(item.id),
                "control_reference": item.control_reference,
                "title": item.title,
                "description": item.description,
                "severity": item.severity,
                "recommendation": item.recommendation,
                "owner": item.owner,
                "due_date": item.due_date.isoformat() if item.due_date else None,
                "status": item.status,
                "evidence_id": str(item.evidence_id) if item.evidence_id else None,
            }
            for item in findings
        ],
        "finding_counts": {
            level: sum(1 for item in findings if item.severity == level)
            for level in ("critical", "high", "medium", "low")
        },
        "open_findings": sum(
            1 for item in findings if item.status in {"open", "in_progress"}
        ),
    }
    snapshot_digest = hashlib.sha256(
        json.dumps(
            snapshot,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode()
    ).hexdigest()
    report = AssuranceReport(
        tenant_id=user.tenant_id,
        assessment_id=assessment_id,
        report_version=(latest_version or 0) + 1,
        conclusion=payload.conclusion,
        executive_summary=payload.executive_summary,
        report_snapshot=snapshot,
        snapshot_digest=snapshot_digest,
        issued_by=user.subject,
    )
    db.add(report)
    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="assurance_report.issued",
            target_type="assurance_report",
            target_id=str(report.id),
            outcome="success",
            event_data={
                "assessment_id": str(assessment_id),
                "version": report.report_version,
                "conclusion": report.conclusion,
                "finding_count": len(findings),
                "snapshot_digest": snapshot_digest,
            },
        )
    )
    await db.commit()
    await db.refresh(report)
    return report


@router.get(
    "/assessments/{assessment_id}/reports",
    response_model=list[ReportRead],
)
async def list_assurance_reports(
    assessment_id: uuid.UUID,
    user: Annotated[TenantUser, Depends(require_permission("assessments:read"))],
    db: DbSession,
) -> list[AssuranceReport]:
    await get_assessment(db, assessment_id, user.tenant_id)
    rows = await db.scalars(
        select(AssuranceReport)
        .where(
            AssuranceReport.assessment_id == assessment_id,
            AssuranceReport.tenant_id == user.tenant_id,
        )
        .order_by(AssuranceReport.report_version.desc())
    )
    return list(rows.all())
