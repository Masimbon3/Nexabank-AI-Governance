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
