# Nexa Product and Technical Architecture

## Product definition

Nexa is an industry-agnostic enterprise platform for AI governance, risk management, security operations, and accountability. It gives organisations a consistent way to register AI systems, define controls, monitor activity, investigate incidents, and retain evidence of control operation.

Nexa supports multiple industries through configurable control packs. Industry-specific requirements must not be embedded as assumptions in the core platform.

## Product principles

1. Evidence before claims. The interface must distinguish verified operational evidence from configuration, simulated data, and planned capability.
2. Secure by default. Tenant isolation, least privilege, explicit authorization, and auditable administrative actions are foundational.
3. Industry-neutral core. Regulatory mappings and sector controls belong in versioned control packs.
4. Integration boundaries. External systems connect through adapters with explicit health, permissions, provenance, and error states.
5. Explainable control outcomes. A policy decision must identify the policy version, inputs, outcome, reason code, and supporting evidence.
6. Human accountability. High-impact actions require defined ownership, approval paths, and escalation.
7. API-first. Dashboard features must consume documented backend APIs rather than local mock objects.

## Logical architecture

### 1. Experience layer
- Executive overview and risk posture
- AI system and agent inventory
- Policy and control management
- Model and agent risk assessments
- Security monitoring and incident response
- Audit, evidence, and assurance reporting
- Tenant administration and integrations

### 2. Application services
- Asset registry and lifecycle service
- Agent identity and access service
- Policy decision and enforcement service
- Risk assessment service
- Monitoring and alert service
- Incident and case management service
- Audit and evidence service
- Compliance mapping service
- Integration and connector management service

### 3. Governance and control plane
- Policy definitions and versioning
- Approval workflows and delegated authority
- Tool and action authorization
- Risk classification and control applicability
- Evidence provenance and integrity
- Reconciliation against authoritative systems

### 4. Data layer
- Tenant-scoped operational database
- Append-oriented audit and evidence records
- Encrypted secrets and connector credentials
- Evidence object storage
- Search and analytics projections
- Retention, export, and deletion controls

### 5. Integration layer
Adapters should be independently configurable and tested. Initial candidates include Microsoft Entra ID, Splunk, CrowdStrike, and Microsoft Purview. Connector status must be reported as not configured, configured, healthy, degraded, simulated, or unavailable. A configured connector is not necessarily a healthy connector.

## Multi-tenant security model

- Every tenant-owned record carries a tenant identifier.
- Tenant context is derived from a verified identity and authorization context, never trusted from an arbitrary client-supplied header.
- Database access enforces tenant scoping at the service and database policy layers where supported.
- Roles and permissions are scoped to a tenant.
- Support access is time-bound, approved, logged, and restricted.
- Secrets are stored outside source control and encrypted at rest.
- Cross-tenant access tests are mandatory for every tenant-scoped API.
- Audit records capture actor, tenant, action, target, timestamp, outcome, and correlation identifier.

## Identity and authorization

Use standards-based enterprise authentication, preferably OpenID Connect or SAML through an identity provider. Enforce MFA through the identity provider. Implement role-based access control with permission checks at the API boundary. Recommended initial roles are Tenant Owner, Security Administrator, AI Governance Lead, Auditor, Incident Responder, and Read-only Executive. Permissions should be granular and extensible.

## Evidence and accountability

Nexa should record the control lifecycle:

Propose -> Authorise -> Enforce -> Record -> Reconcile

For each governed action, preserve:
- Actor and agent identity
- Tenant and business context
- Requested action and target
- Policy and policy version
- Authorization decision and approval reference
- Enforcement result
- Timestamp and correlation identifier
- Evidence references and integrity digest
- Reconciliation result against an authoritative source

An agent's natural-language explanation is not, by itself, proof that a control operated correctly. Evidence must be independently verifiable.

## Industry control packs

Control packs define sector-specific policies, mappings, assessment questions, reporting language, and retention requirements. Initial packs can include Financial Services, Healthcare, Insurance, Public Sector, and General Enterprise. Each pack must be versioned and mapped to its source requirements. The core platform remains reusable across sectors.

## Operational data integrity

- Use immutable or append-only patterns for critical audit events.
- Hash-chain or sign high-value evidence records where appropriate.
- Record schema and policy versions.
- Support exportable evidence bundles.
- Preserve source timestamps and connector provenance.
- Make retention and deletion rules explicit and tenant-configurable within legal constraints.

## API and dashboard contract

The frontend must consume versioned API endpoints. API responses must include stable identifiers, timestamps, status fields, pagination, and structured error responses. Mock data must be isolated to a clearly labelled demo mode. Production screens must not silently fall back to fabricated telemetry.

## Integration lifecycle

Each connector must expose:
- Configuration validation
- Least-privilege scope requirements
- Credential status without exposing secrets
- Connection test
- Last successful synchronization
- Data freshness and lag
- Error state and diagnostic reference
- Supported data objects and actions

## Non-functional requirements

- Tenant isolation and authorization correctness
- Encryption in transit and at rest
- Secure secret management
- Rate limiting and abuse protection
- Structured logs, metrics, and traces
- Backup and restore procedures
- Documented retention and recovery objectives
- Accessibility and responsive interface
- Automated unit, integration, security, and end-to-end tests
- Dependency and container vulnerability scanning

## Delivery gates

No feature is considered production-ready until its API, authorization model, persistence, audit behaviour, tests, failure handling, and user-facing status have been verified. Integrations must be tested against a real authorized environment before being described as live.
