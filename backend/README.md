# Nexa Backend

FastAPI service for Nexa, an industry-agnostic enterprise AI governance, risk, security and accountability platform.

## Current scope

- Liveness and database readiness endpoints.
- OIDC JWT verification through a configured JWKS endpoint.
- Tenant identity derived from verified token claims.
- Database-backed tenant membership and role-based permissions.
- Tenant-scoped AI asset registry.
- Versioned policy definitions and deterministic policy evaluation.
- Risk registers with inherent and residual scoring.
- Security signal ingestion and incident lifecycle management.
- Audit events for asset, membership, policy and operational changes.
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
- POST /api/v1/policies
- GET /api/v1/policies
- GET /api/v1/policies/{policy_id}
- GET /api/v1/policies/{policy_id}/versions
- POST /api/v1/policies/{policy_id}/versions
- POST /api/v1/policies/{policy_id}/activate/{version_number}
- POST /api/v1/policies/{policy_id}/evaluate
- POST /api/v1/risks and GET /api/v1/risks
- PATCH /api/v1/risks/{risk_id}/status
- POST /api/v1/signals and GET /api/v1/signals\n- PATCH /api/v1/signals/{signal_id}/status
- POST /api/v1/incidents and GET /api/v1/incidents
- PATCH /api/v1/incidents/{incident_id}
- POST /api/v1/assets
- GET /api/v1/assets
- GET /api/v1/assets/{asset_id}

## Initial roles

- tenant_owner: tenant and membership administration, assets, policies, risks, signals and incidents.
- security_administrator: security and operational administration, including risk and incident management.
- ai_governance_lead: governance policies, risk management and operational read access.
- auditor: read-only access to assets, policies, risks, signals, incidents and audit records.
- incident_responder: read access to risks and signals, plus signal triage and incident management.
- read_only_executive: read-only access to tenant assets, policies, risks, signals and incidents.

The initial membership endpoint cannot assign tenant_owner. Owner transfer requires a separately controlled process.

## Policy engine

Policies are tenant-scoped. Each policy has separately stored versions. Draft versions can be authored without changing the currently active version. Activation retires the previous active version. Active versions cannot be edited through the API.

The evaluator applies rules in stored order and returns the first matching outcome: allow, deny, require_approval or review. If no rule matches, the evaluator defaults to review. Invalid numeric comparisons fail closed. Policy evaluations record the policy version, matched rule, rationale and SHA-256 digest of the supplied facts. Raw evaluation facts are not copied into the audit event.

This is a deterministic policy evaluation service. It does not yet intercept or enforce actions inside external AI agents or tools. Runtime enforcement requires a later gateway and connector phase.

## Risk and security operations

Risk records use a 1 to 5 likelihood and impact scale. The API stores inherent and residual scores as the product of the corresponding likelihood and impact values. Residual scores cannot exceed inherent scores in this initial workflow. Each score maps to a low, medium, high or critical band. Risk records can be assigned an owner, linked to a tenant-owned AI asset and tracked through open, treating, accepted and closed states.

Security signals can be ingested with source, type, severity, asset reference and an optional SHA-256 digest for source details. Raw external payloads are not stored by this endpoint. Signals can be linked to incidents.

Incidents support open, investigating, contained, resolved and closed states. Status transitions are checked by the API, and a resolution summary is required before an incident can be marked resolved. Operational changes generate tenant-scoped audit events.

These endpoints provide the initial operational records. They do not yet provide streaming SIEM ingestion, automated alert correlation, response playbooks, scheduled risk reassessment or live endpoint enforcement.

## Security boundaries

- Never accept tenant identity from an arbitrary request header or request body.
- Tenant context comes from a verified identity token.
- Every tenant-scoped query filters by the verified tenant identifier.
- Effective permissions come from an active database membership.
- No production credentials belong in this repository.
- Membership changes, asset creation, policy changes and operational changes generate audit events.
- Initial tenant provisioning is an operator-controlled task.

## Status

Foundation, tenant RBAC, policy engine and initial risk operations are implemented. The platform is not yet production-ready. Remaining work includes PostgreSQL integration tests, row-level security, controlled owner transfer, audit integrity controls, rate limiting, observability, backup and restore validation, external connector testing and security review.
