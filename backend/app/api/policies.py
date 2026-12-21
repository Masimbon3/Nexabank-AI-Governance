import hashlib
import json
import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import TenantUser, require_permission
from app.db.session import get_db
from app.models.entities import AuditEvent
from app.models.policy import Policy, PolicyVersion
from app.schemas.policies import (
    PolicyCreate,
    PolicyEvaluationRead,
    PolicyEvaluationRequest,
    PolicyRead,
    PolicyVersionCreate,
    PolicyVersionRead,
)
from app.services.policy_engine import evaluate_rules, is_effective

router = APIRouter(prefix="/policies", tags=["policy engine"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


def _version_read(version: PolicyVersion) -> PolicyVersionRead:
    return PolicyVersionRead(
        id=version.id,
        policy_id=version.policy_id,
        version=version.version,
        description=version.description,
        severity=version.severity,
        rules=version.rules_json,
        status=version.status,
        effective_from=version.effective_from,
        effective_to=version.effective_to,
        created_by=version.created_by,
        created_at=version.created_at,
    )


@router.post("", response_model=PolicyRead, status_code=status.HTTP_201_CREATED)
async def create_policy(
    payload: PolicyCreate,
    user: Annotated[TenantUser, Depends(require_permission("policies:write"))],
    db: DbSession,
) -> Policy:
    policy = Policy(
        tenant_id=user.tenant_id,
        name=payload.name,
        domain=payload.domain,
        industry_pack=payload.industry_pack,
        owner=payload.owner,
        status="draft",
        created_by=user.subject,
    )
    db.add(policy)
    await db.flush()
    definition = payload.version
    version = PolicyVersion(
        policy_id=policy.id,
        tenant_id=user.tenant_id,
        version=1,
        description=definition.description,
        severity=definition.severity,
        rules_json=[rule.model_dump(mode="json") for rule in definition.rules],
        status="draft",
        effective_from=definition.effective_from,
        effective_to=definition.effective_to,
        created_by=user.subject,
    )
    db.add(version)
    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="policy.created",
            target_type="policy",
            target_id=str(policy.id),
            outcome="success",
            event_data={"name": policy.name, "version": 1, "domain": policy.domain},
        )
    )
    await db.commit()
    await db.refresh(policy)
    return policy


@router.get("", response_model=list[PolicyRead])
async def list_policies(
    user: Annotated[TenantUser, Depends(require_permission("policies:read"))],
    db: DbSession,
) -> list[Policy]:
    result = await db.scalars(
        select(Policy)
        .where(Policy.tenant_id == user.tenant_id)
        .order_by(Policy.created_at.desc())
    )
    return list(result.all())


@router.get("/{policy_id}", response_model=PolicyRead)
async def get_policy(
    policy_id: uuid.UUID,
    user: Annotated[TenantUser, Depends(require_permission("policies:read"))],
    db: DbSession,
) -> Policy:
    policy = await db.scalar(
        select(Policy).where(Policy.id == policy_id, Policy.tenant_id == user.tenant_id)
    )
    if policy is None:
        raise HTTPException(status_code=404, detail="Policy not found")
    return policy


@router.get("/{policy_id}/versions", response_model=list[PolicyVersionRead])
async def list_policy_versions(
    policy_id: uuid.UUID,
    user: Annotated[TenantUser, Depends(require_permission("policies:read"))],
    db: DbSession,
) -> list[PolicyVersionRead]:
    policy = await db.scalar(
        select(Policy.id).where(Policy.id == policy_id, Policy.tenant_id == user.tenant_id)
    )
    if policy is None:
        raise HTTPException(status_code=404, detail="Policy not found")
    result = await db.scalars(
        select(PolicyVersion)
        .where(PolicyVersion.policy_id == policy_id, PolicyVersion.tenant_id == user.tenant_id)
        .order_by(PolicyVersion.version.desc())
    )
    return [_version_read(version) for version in result.all()]


@router.post("/{policy_id}/versions", response_model=PolicyVersionRead, status_code=201)
async def create_policy_version(
    policy_id: uuid.UUID,
    payload: PolicyVersionCreate,
    user: Annotated[TenantUser, Depends(require_permission("policies:write"))],
    db: DbSession,
) -> PolicyVersionRead:
    policy = await db.scalar(
        select(Policy).where(Policy.id == policy_id, Policy.tenant_id == user.tenant_id)
    )
    if policy is None:
        raise HTTPException(status_code=404, detail="Policy not found")
    if policy.status == "retired":
        raise HTTPException(status_code=409, detail="Retired policies cannot be changed")
    latest = await db.scalar(
        select(func.max(PolicyVersion.version)).where(PolicyVersion.policy_id == policy_id)
    )
    version_number = (latest or 0) + 1
    version = PolicyVersion(
        policy_id=policy.id,
        tenant_id=user.tenant_id,
        version=version_number,
        description=payload.description,
        severity=payload.severity,
        rules_json=[rule.model_dump(mode="json") for rule in payload.rules],
        status="draft",
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
        created_by=user.subject,
    )
    db.add(version)
    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="policy.version_created",
            target_type="policy",
            target_id=str(policy.id),
            outcome="success",
            event_data={"version": version_number},
        )
    )
    await db.commit()
    await db.refresh(version)
    return _version_read(version)


@router.post("/{policy_id}/activate/{version_number}", response_model=PolicyRead)
async def activate_policy_version(
    policy_id: uuid.UUID,
    version_number: int,
    user: Annotated[TenantUser, Depends(require_permission("policies:activate"))],
    db: DbSession,
) -> Policy:
    policy = await db.scalar(
        select(Policy).where(Policy.id == policy_id, Policy.tenant_id == user.tenant_id)
    )
    if policy is None:
        raise HTTPException(status_code=404, detail="Policy not found")
    version = await db.scalar(
        select(PolicyVersion).where(
            PolicyVersion.policy_id == policy_id,
            PolicyVersion.tenant_id == user.tenant_id,
            PolicyVersion.version == version_number,
        )
    )
    if version is None:
        raise HTTPException(status_code=404, detail="Policy version not found")
    if version.status != "draft":
        raise HTTPException(status_code=409, detail="Only draft policy versions can be activated")
    now = datetime.now(UTC)
    if version.effective_to and version.effective_to <= now:
        raise HTTPException(status_code=409, detail="Policy version has expired")
    if policy.active_version is not None:
        current = await db.scalar(
            select(PolicyVersion).where(
                PolicyVersion.policy_id == policy_id,
                PolicyVersion.version == policy.active_version,
            )
        )
        if current is not None:
            current.status = "retired"
    version.status = "active"
    policy.status = "active"
    policy.active_version = version_number
    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="policy.version_activated",
            target_type="policy",
            target_id=str(policy.id),
            outcome="success",
            event_data={"version": version_number},
        )
    )
    await db.commit()
    await db.refresh(policy)
    return policy


@router.post("/{policy_id}/evaluate", response_model=PolicyEvaluationRead)
async def evaluate_policy(
    policy_id: uuid.UUID,
    payload: PolicyEvaluationRequest,
    user: Annotated[TenantUser, Depends(require_permission("policies:evaluate"))],
    db: DbSession,
    correlation_id: Annotated[str | None, Header(alias="X-Correlation-ID")] = None,
) -> PolicyEvaluationRead:
    policy = await db.scalar(
        select(Policy).where(Policy.id == policy_id, Policy.tenant_id == user.tenant_id)
    )
    if policy is None:
        raise HTTPException(status_code=404, detail="Policy not found")
    if policy.status != "active" or policy.active_version is None:
        raise HTTPException(status_code=409, detail="Policy has no active version")
    version = await db.scalar(
        select(PolicyVersion).where(
            PolicyVersion.policy_id == policy_id,
            PolicyVersion.tenant_id == user.tenant_id,
            PolicyVersion.version == policy.active_version,
            PolicyVersion.status == "active",
        )
    )
    if version is None:
        raise HTTPException(status_code=409, detail="Active policy version is unavailable")

    facts_digest = hashlib.sha256(
        json.dumps(payload.facts, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()
    if not is_effective(version.effective_from, version.effective_to):
        outcome, matched_rule_id, rationale = (
            "not_applicable",
            None,
            "Policy version is outside its effective date window.",
        )
    else:
        outcome, matched_rule_id, rationale = evaluate_rules(version.rules_json, payload.facts)

    db.add(
        AuditEvent(
            tenant_id=user.tenant_id,
            actor_id=user.subject,
            action="policy.evaluated",
            target_type="policy",
            target_id=str(policy.id),
            outcome=outcome,
            correlation_id=correlation_id,
            event_data={
                "version": version.version,
                "matched_rule_id": matched_rule_id,
                "facts_digest": facts_digest,
                "rationale": rationale,
            },
        )
    )
    await db.commit()
    return PolicyEvaluationRead(
        policy_id=policy.id,
        version=version.version,
        outcome=outcome,
        matched_rule_id=matched_rule_id,
        rationale=rationale,
        facts_digest=facts_digest,
    )
