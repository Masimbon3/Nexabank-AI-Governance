# Nexa

Nexa is an enterprise AI governance, risk, and security platform. It is designed to help organisations understand, control, monitor, and evidence the behaviour of AI systems and AI agents across business functions.

Nexa is industry-agnostic. It is intended for banks and financial services firms, healthcare providers, insurers, technology companies, public-sector organisations, and other enterprises.

## Product scope

Nexa brings together:

- AI agent inventory and lifecycle oversight
- Policy definition, evaluation, and enforcement
- Identity, permissions, and tool-access controls
- Model and agent risk assessment
- Security monitoring, threat detection, and incident management
- Data protection and information-flow controls
- Audit trails, evidence collection, and accountability reporting
- Compliance mapping and control assurance
- Integration with enterprise identity, security, data-loss-prevention, and SIEM systems

## Architecture direction

The platform should separate its core governance and control services from industry-specific policy packs, regulatory mappings, and integration adapters. This allows a common enterprise platform to support different operating environments without hard-coding banking assumptions into the product.

Integrations must be clearly identified as live, configured, simulated, or planned. Demonstration data must never be presented as live enterprise telemetry.

## Current repository

The backend implementation is stored in `nexabank-backend.zip`. The dashboard HTML is maintained separately. The repository is being assessed before the next implementation phase. Feature claims, integration status, test coverage, and deployment readiness will be documented only after the underlying code has been verified.
