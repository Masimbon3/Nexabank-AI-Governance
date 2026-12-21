# Nexa Implementation Roadmap

## Phase 0: Baseline and repository hygiene
- Confirm source of truth for backend and frontend.
- Inventory routes, models, services, dependencies, configuration, and tests.
- Identify secrets, unsafe defaults, mock data, and unverified integration claims.
- Establish development, test, staging, and production environments.
- Add contribution guidance, environment examples, and CI checks.
- Keep the existing archive available in Git history until replacement source is reviewed and accepted.

Exit criteria: reproducible local setup, documented architecture, baseline test results, and verified capability inventory.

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
- Enforce default-deny for governed high-risk actions where integration supports enforcement.
- Record policy version, decision inputs, outcome, and evidence.

Exit criteria: deterministic policy tests, authorization tests, and evidence-backed decision records pass.

## Phase 4: Risk, monitoring, and incident operations
Initial implementation is committed on `nexa-foundation`:
- Tenant-scoped risk records with 1 to 5 likelihood and impact scores.
- Security signal ingestion with source metadata, severity, optional asset reference, and optional SHA-256 details digest.
- Signal triage and incident creation from a tenant-owned signal.
- Incident assignment, investigation, containment, resolution, and closure states.
- Audit events for risk, signal, and incident changes.
- Role-based permissions for operational endpoints.

Remaining work: connector ingestion, alert correlation, connector health and data freshness, and separation of simulated from verified live data.

Exit criteria: operational records persist, alerts are traceable to sources, and simulated data is visibly separated from live data.

## Phase 5: Evidence, audit, and assurance
Initial implementation committed on `nexa-foundation`:
- Per-tenant sequential audit chains using SHA-256 hash links.
- PostgreSQL transaction-scoped advisory locks serialize concurrent event inserts per tenant.
- Database triggers reject audit row UPDATE and DELETE.
- Migration backfills existing audit events into a deterministic chain.
- Evidence provenance records source references, content digests, media types, observed time and recorder identity.
- Digest verification checks supplied UTF-8 content without storing the submitted content.
- Evidence links connect records to control references, policy versions, risks and incidents.
- Tenant-scoped audit event listing, chain verification and JSON export.
- Least-privilege evidence and audit permissions.

Added assessment and assurance reporting workflow: tenant-scoped assessments, scoped criteria, severity-rated findings, remediation ownership and due dates, optional evidence references, controlled assessment states, and versioned report snapshots. Report issuance is restricted to authorised roles and requires review readiness. Open findings prevent an unqualified effective conclusion.\n\nLimitations: digest matches prove content integrity against a registered digest, not source identity or truth. Authenticity requires trusted source authentication and collection controls. Audit-chain integrity depends on database permissions and backup protection. Independent signing, external anchoring, external review signatures and complete assurance-case lifecycle remain outstanding.

Exit criteria: an auditor can inspect the event chain, verify an evidence digest, and trace evidence to a control reference and related policy, risk or incident.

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

Exit criteria: no production view depends on hard-coded demo telemetry. Actions have working API flows, loading, empty and error states, and permission-aware controls.

## Phase 7: Industry expansion and production readiness
- Add financial services, healthcare, insurance, public sector, and general enterprise control packs.
- Complete threat modelling and independent security testing.
- Validate backup, restore, monitoring, alerting, and incident response.
- Complete deployment and rollback procedures.
- Run a controlled pilot with one tenant before broad release.

Exit criteria: documented security review, operational runbooks, successful pilot, and verified release process.

## Release discipline
Work on feature branches. Use pull requests and automated checks. Do not deploy unreviewed changes directly to production. Keep secrets out of Git. Do not label a connector as live until an authorized connection test and data-flow verification succeed.
