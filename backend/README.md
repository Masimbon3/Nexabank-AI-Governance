# Nexa Backend

FastAPI service for Nexa, an industry-agnostic enterprise AI governance, risk, security and accountability platform.

## Current scope

- Liveness and database readiness endpoints.
- OIDC JWT verification through a configured JWKS endpoint.
- Tenant identity derived from verified token claims.
- Tenant-scoped AI asset registry.
- Audit event creation for asset registration.
- OpenAPI documentation outside production mode.

The service does not create database tables automatically. Database schema changes will be managed through Alembic migrations before deployment.

## Local setup

Requires Python 3.11+ and PostgreSQL.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

Set OIDC_ISSUER, OIDC_AUDIENCE and OIDC_JWKS_URL to the values from the selected identity provider before using authenticated endpoints. The token must contain a verified tenant_id claim.

## Endpoints

- GET /health/live
- GET /health/ready
- POST /api/v1/assets
- GET /api/v1/assets
- GET /api/v1/assets/{asset_id}

## Security boundaries

- Never accept tenant identity from a request header or request body.
- All asset queries include the tenant identifier from the verified principal.
- Tokens are verified against the configured issuer, audience and JWKS keys.
- No production credentials belong in this repository.
- Audit records are written for asset creation.

## Status

Initial foundation only. Production deployment requires migrations, database backup and restore validation, OIDC provider configuration, security testing, observability, and integration tests against PostgreSQL.
