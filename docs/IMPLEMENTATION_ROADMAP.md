# Nexa Implementation Roadmap

## Phase 0: Baseline and repository hygiene

- Confirm the source of truth for the backend and frontend.
- Inventory all routes, models, services, dependencies, configuration, and tests.
- Identify secrets, unsafe defaults, mock data, and unverified integration claims.
- Establish development, test, staging, and production environments.
- Add contribution guidance, environment examples, and CI checks.
- Keep the existing archive available in Git history until the replacement source is reviewed and accepted.

Exit criteria: reproducible local setup, documented architecture, baseline test results, and a verified inventory of existing capabilities.

## Phase 1: Secure platform foundation

- Establish tenant, user, role, permission, and membership models.
- Implement enterprise authentication using OIDC or SAML.
- Enforce tenant context at every API boundary.
- Add database tenant isolation and cross-tenant access tests.
- Implement secure secret storage and configuration validation.
- Add structured logging, correlation IDs, rate limits, and health checks.

Exit criteria: authentication and authorization tests pass, including negative cross-tenant tests.

## Phase 2: Core AI asset registry

- Register AI systems, models, agents, owners, business functions, environments, and lifecycle states.
- Track agent tools, permissions, data access, and external dependencies.
- Add ownership and review workflows.
- Provide searchable inventory APIs and audit events.

Exit criteria: users can create, update, review, and retire assets with tenant isolation and complete audit history.

## Phase 3: Policy and control plane

- Create versioned policy and control definitions.
- Implement policy evaluation with structured decision outcomes.
- Add approval and delegation workflows.
- Enforce default-deny for governed high-risk actions where the integration boundary supports enforcement.
- Record policy version, decision inputs, outcome, and evidence.

Exit criteria: deterministic policy tests, authorization tests, and evidence-backed decision records pass.

## Phase 4: Risk, monitoring, and incident operations

Initial implementation is committed on `nexa-foundation`:
- Add tenant-scoped risk records with 1 to 5 likelihood and impact scores, inherent and residual risk bands, ownership, treatment plans, and status tracking.
- Add security signal ingestion with source metadata, severity, optional asset reference, and optional SHA-256 details digest.
- Add signal triage and incident creation from a tenant-owned signal.
- Add incident assignment, investigation, containment, resolution, and closure states with guarded transitions.
- Record risk, signal, and incident changes in the tenant audit log.
- Apply role-based permissions to operational endpoints.

Remaining work:
- Ingest telemetry through explicit connector adapters.
- Normalize and correlate alerts from connected sources.
- Track connector health and data freshness.
- Separate simulated data from verified live data in the operational interface.

Exit criteria: operational records persist, alerts are traceable to sources, and simulated data is visibly separated from live data.

## Phase 5: Evidence, audit, and assurance

- Implement append-oriented audit events.
- Add evidence provenance, integrity digests, and exportable evidence bundles.
- Map controls to versioned industry control packs.
- Support assessment findings, remediation plans, and assurance reports.
- Apply Tai's Propose, Authorise, Enforce, Record, Reconcile lifecycle where appropriate.

Exit criteria: an auditor can reconstruct a governed action from source evidence and verify the applicable control and policy version.

## Phase 6: Dashboard rebuild

Build the Nexa interface against verified APIs:
- Executive overview
- AI inventory
- Policy and controls
- Risk assessments
- Security operations
- Incidents
- Audit and evidence
- Compliance and control packs
- Integrations
- Tenant and user administration

Exit criteria: no production view depends on hard-coded demo telemetry; all actions have working API flows, loading states, empty states, error states, and permission-aware controls.

## Phase 7: Industry expansion and production readiness

- Add financial services, healthcare, insurance, public sector, and general enterprise control packs.
- Complete threat modelling and independent security testing.
- Validate backup, restore, monitoring, alerting, and incident response.
- Complete deployment and rollback procedures.
- Run a controlled pilot with one tenant before broad release.

Exit criteria: documented security review, operational runbooks, successful pilot, and verified release process.

## Immediate work sequence

1. Complete the source audit before replacing implementation.
2. Agree the tenant and identity model.
3. Define database schema and API contracts.
4. Implement tenant isolation and authentication before business features.
5. Add core asset registry and policy services.
6. Connect verified backend APIs to the dashboard.
7. Validate with automated tests and a controlled pilot.

## Release discipline

Work on feature branches. Use pull requests and automated checks. Do not deploy unreviewed changes directly to production. Keep secrets out of Git. Do not label a connector as live until an authorized connection test and data-flow verification succeed.
