# Nexa Backend

FastAPI service for Nexa, an industry-agnostic enterprise AI governance, risk, security and accountability platform.

## Current scope
- OIDC authentication and database-backed tenant RBAC.
- Tenant-scoped AI asset registry and versioned policy evaluation.
- Risk registers, security signals and incident lifecycle management.
- Append-only, per-tenant SHA-256 audit chains.
- Evidence provenance, digest verification and control-reference links.
- Assessment lifecycle, severity-rated findings, remediation ownership, evidence references and versioned assurance report snapshots.
- Tenant-scoped audit verification and JSON export.
- Alembic migrations and OpenAPI documentation outside production mode.

## Local setup
Requires Python 3.11+ and PostgreSQL.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Configure OIDC_ISSUER, OIDC_AUDIENCE and OIDC_JWKS_URL. The verified token must contain a stable subject and tenant_id. Membership and permissions come from Nexa's database, not token-supplied role claims.

## API endpoints
- GET /health/live and /health/ready
- GET /api/v1/tenants/current and /api/v1/tenants/current/members
- POST, GET /api/v1/assets and GET /api/v1/assets/{asset_id}
- POST, GET /api/v1/policies
- GET /api/v1/policies/{policy_id} and /versions
- POST /api/v1/policies/{policy_id}/versions
- POST /api/v1/policies/{policy_id}/activate/{version_number}
- POST /api/v1/policies/{policy_id}/evaluate
- POST, GET /api/v1/risks and PATCH /api/v1/risks/{risk_id}/status
- POST, GET /api/v1/signals and PATCH /api/v1/signals/{signal_id}/status
- POST, GET /api/v1/incidents and PATCH /api/v1/incidents/{incident_id}
- POST, GET /api/v1/evidence
- POST /api/v1/evidence/{evidence_id}/verify
- POST, GET /api/v1/evidence/{evidence_id}/links
- POST, GET /api/v1/assessments
- PATCH /api/v1/assessments/{assessment_id}/status
- POST, GET /api/v1/assessments/{assessment_id}/findings
- PATCH /api/v1/assessments/{assessment_id}/findings/{finding_id}/status
- POST, GET /api/v1/assessments/{assessment_id}/reports
- GET /api/v1/audit/events, /api/v1/audit/verify and /api/v1/audit/export

## Evidence and audit integrity
Evidence registration stores provenance metadata and a SHA-256 digest. Evidence content is not stored. The verify endpoint accepts UTF-8 text, calculates its digest, compares it with the registered digest and records the result. Binary evidence requires a future streaming or object-storage verification path.

Evidence links associate an evidence record with a control reference and optionally a tenant-owned policy, risk or incident. A policy version can be recorded with the policy reference.

Audit events receive a per-tenant sequence number and link to the previous event hash. PostgreSQL transaction-scoped advisory locks serialize inserts per tenant. Database triggers reject audit row updates and deletes. Migration 0005 backfills existing events. Verification checks sequence continuity, previous-hash links and SHA-256 content hashes.

A digest match proves supplied content matches the registered digest. It does not establish source identity or truth. The audit chain is tamper-evident within the database boundary. Production assurance still requires restricted database administration, protected backups, independent monitoring and external signing or anchoring.

## Roles
Tenant owners, security administrators and AI governance leads can manage evidence. Auditors can read evidence and audit records, but cannot change evidence. Incident responders and read-only executives have read access to evidence. Audit verification is restricted to tenant owners, security administrators, AI governance leads and auditors.

## Assessment and assurance reporting
Assessments capture the system under review, objective, scope and assessment criteria. Findings record a control reference, severity, description, recommendation, owner, due date, status and optional tenant-owned evidence record. Reports are issued as numbered snapshots so later finding changes do not silently alter an already issued report. Report issuance requires the assessment to be ready for review or closed. An effective conclusion is blocked while open or in-progress findings remain. Report conclusions remain accountable human-entered decisions, not automated certification.

## Production status
The platform is not production-ready. PostgreSQL migration execution, integration tests, row-level security, key custody, external source authentication, connector validation, rate limiting, observability, backup and restore testing, and independent security review remain outstanding.
