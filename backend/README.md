# Nexa Backend

FastAPI service for Nexa, an industry-agnostic enterprise AI governance, risk, security and accountability platform.

## Current scope

- Liveness and database readiness endpoints.
- OIDC JWT verification through a configured JWKS endpoint.
- Tenant identity derived from verified token claims.
- Database-backed tenant membership and role-based permissions.
- Tenant-scoped AI asset registry.
- Tenant-scoped policy definitions, immutable version records and deterministic policy evaluation.\n- Risk registers with inherent and residual scoring, security signal ingestion and incident lifecycle management.\n- Audit events for asset, membership and policy operations.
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
- POST /api/v1/policies\n- GET /api/v1/policies\n- GET /api/v1/policies/{policy_id}\n- GET /api/v1/policies/{policy_id}/versions\n- POST /api/v1/policies/{policy_id}/versions\n- POST /api/v1/policies/{policy_id}/activate/{version_number}\n- POST /api/v1/policies/{policy_id}/evaluate\n- POST /api/v1/risks and GET /api/v1/risks\n- PATCH /api/v1/risks/{risk_id}/status\n- POST /api/v1/signals and GET /api/v1/signals\n- POST /api/v1/incidents and GET /api/v1/incidents\n- PATCH /api/v1/incidents/{incident_id}\n- POST /api/v1/assets
- GET /api/v1/assets
- GET /api/v1/assets/{asset_id}

## Initial roles

- tenant_owner: tenant and membership administration, asset read/write, audit read.
- security_administrator: asset read/write and operational administration access.
- ai_governance_lead: asset read/write and governance access.
- auditor: read-only asset and audit access.
- incident_responder: read-only asset and audit access at this stage.
- read_only_executive: read-only tenant and asset access.

The initial membership endpoint cannot assign tenant_owner. Owner transfer requires a separately controlled process.\n\n## Policy engine\n\nPolicies are tenant-scoped. Each policy has separately stored versions. Draft versions can be authored without changing the currently active version. Activation retires the previous active version. Active versions cannot be edited through the API.\n\nThe evaluator applies rules in stored order and returns the first matching outcome: allow, deny, require_approval or review. If no rule matches, the evaluator defaults to review. Invalid numeric comparisons fail closed. Policy evaluations record the policy version, matched rule, rationale and SHA-256 digest of the supplied facts. Raw evaluation facts are not copied into the audit event.\n\nThis is a deterministic policy evaluation service. It does not yet intercept or enforce actions inside external AI agents or tools. Runtime enforcement requires a later gateway and connector phase.\n\n## Risk and security operations\n\nRisk records use a 1 to 5 likelihood and impact scale. The API stores inherent and residual scores as the product of the corresponding likelihood and impact values. Residual scores cannot exceed inherent scores in this initial workflow. Risk records can be assigned an owner, linked to a tenant-owned AI asset and tracked through open, treating, accepted and closed states.\n\nSecurity signals can be ingested with source, type, severity, asset reference and an optional SHA-256 digest for source details. Raw external payloads are not stored by this endpoint. Signals can be linked to incidents.\n\nIncidents support open, investigating, contained, resolved and closed states. Status transitions are checked by the API, and a resolution summary is required before an incident can be marked resolved. Operations are tenant-scoped and recorded in the audit event table. These endpoints provide the initial operational records. They do not yet provide streaming SIEM ingestion, automated alert correlation, response playbooks or live endpoint enforcement.

## Security boundaries

- Never accept tenant identity from an arbitrary request header or request body.
- Tenant context comes from a verified identity token.
- Every tenant-scoped query filters by the verified tenant identifier.
- Effective permissions come from an active database membership.
- No production credentials belong in this repository.
- Membership changes and asset creation generate audit events.
- Initial tenant provisioning is an operator-controlled task.

## Status

Foundation, tenant RBAC and initial policy engine implementation. Not yet production-ready. Remaining work includes automated execution of the test suite, PostgreSQL integration tests, row-level security, controlled owner transfer, audit integrity controls, rate limiting, observability, backup and restore validation, and security review.
