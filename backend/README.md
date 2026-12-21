# Nexa Backend

FastAPI service for Nexa, an industry-agnostic enterprise AI governance, risk, security and accountability platform.

## Current scope

- Liveness and database readiness endpoints.
- OIDC JWT verification through a configured JWKS endpoint.
- Tenant identity derived from verified token claims.
- Database-backed tenant membership and role-based permissions.
- Tenant-scoped AI asset registry.
- Audit events for asset and membership creation.
- Alembic schema migrations.
- OpenAPI documentation outside production mode.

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

Set OIDC_ISSUER, OIDC_AUDIENCE and OIDC_JWKS_URL to the selected identity provider values. The verified access token must contain a stable subject and tenant_id claim. Tenant membership and role are then loaded from Nexa's database. Token-supplied role claims are not used for authorization.

## First tenant bootstrap

Tenant creation and initial owner assignment are deliberately restricted to an operator-controlled command. After applying migrations, set BOOTSTRAP_TENANT_ID, BOOTSTRAP_TENANT_NAME and BOOTSTRAP_OWNER_SUBJECT in the trusted server environment, then run:

```bash
python -m scripts.bootstrap_tenant
```

The owner subject must match the identity provider's verified token subject. Do not expose bootstrap values through a public API or commit them to source control.

## API endpoints

- GET /health/live
- GET /health/ready
- GET /api/v1/tenants/current
- GET /api/v1/tenants/current/members
- POST /api/v1/tenants/current/members
- POST /api/v1/assets
- GET /api/v1/assets
- GET /api/v1/assets/{asset_id}

## Initial roles

- tenant_owner: tenant and membership administration, asset read/write, audit read.
- security_administrator: asset read/write and operational administration access.
- ai_governance_lead: asset read/write and governance access.
- auditor: read-only asset and audit access.
- incident_responder: read-only asset and audit access at this stage.
- read_only_executive: read-only tenant and asset access.

The initial membership endpoint cannot assign tenant_owner. Owner transfer requires a separately controlled process.

## Security boundaries

- Never accept tenant identity from an arbitrary request header or request body.
- Tenant context comes from a verified identity token.
- Every tenant-scoped query filters by the verified tenant identifier.
- Effective permissions come from an active database membership.
- No production credentials belong in this repository.
- Membership changes and asset creation generate audit events.
- Initial tenant provisioning is an operator-controlled task.

## Status

Foundation and initial tenant RBAC implementation. Not yet production-ready. Remaining work includes automated execution of the test suite, PostgreSQL integration tests, row-level security, controlled owner transfer, audit integrity controls, rate limiting, observability, backup and restore validation, and security review.
