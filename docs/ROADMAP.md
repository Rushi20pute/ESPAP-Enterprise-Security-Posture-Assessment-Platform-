# SentinelX Roadmap

## Current Release (v1.0)

- Multi-layer scanning for Web, SSL/TLS, Email, DNS, and Cloud security
- Risk scoring engine with A+ through F grading
- Compliance mapping to NIST CSF, CIS Controls, OWASP Top 10, and ISO 27001
- Executive dashboard with real-time posture visualization
- Report generation (Executive, Technical, Compliance) in HTML and JSON
- Historical trend analysis and comparison
- Role-based access control with JWT authentication
- Docker Compose deployment

## Short-Term (v1.1 — Q3 2025)

### Enhanced Scanning Capabilities
- **Container Security Scanner** — Assess Docker and Kubernetes configurations for CIS benchmark violations
- **API Security Scanner** — Detect OWASP API Top 10 vulnerabilities: broken object-level authorization, excessive data exposure, mass assignment
- **Network Port Scanner** — TCP/UDP port discovery with service fingerprinting and banner grabbing
- **Subdomain Enumeration** — Passive and active subdomain discovery using certificate transparency logs, DNS brute-force, and search engine scraping

### Platform Improvements
- **Webhook Notifications** — Integrate with Slack, Discord, Microsoft Teams, and PagerDuty for scan completion alerts and critical finding notifications
- **Scheduled Scans** — Cron-based recurring assessments with email digest reports
- **Custom Compliance Frameworks** — Allow users to define custom control mappings and scoring weights
- **API Key Management** — Scoped API keys for CI/CD pipeline integration

## Medium-Term (v1.2 — Q1 2026)

### Advanced Features
- **SBOM Analysis** — Software Bill of Materials generation and vulnerability correlation using Trivy and Grype
- **Secret Scanning** — Detect exposed API keys, tokens, and credentials in source code, public repositories, and container images
- **Cloud Security Posture Management (CSPM)** — Expanded cloud coverage with real-time monitoring and drift detection for AWS, Azure, and GCP
- **Threat Intelligence Integration** — Enrich findings with MITRE ATT&CK mappings, CVE correlation, and known exploit information

### Enterprise Capabilities
- **Single Sign-On (SSO)** — SAML 2.0 and OpenID Connect support for Okta, Azure AD, and Google Workspace
- **Multi-Tenant Architecture** — Organization-based isolation with team management and cross-account assessments
- **On-Premise Agent** — Lightweight agent for internal network scanning without exposing external endpoints
- **Advanced Reporting** — PDF report generation, custom report templates, and white-label branding

## Long-Term (v2.0 — Q3 2026)

### Platform Evolution
- **Attack Surface Management** — Continuous discovery and monitoring of external attack surface including cloud assets, subdomains, certificates, and exposed services
- **Breach & Attack Simulation (BAS)** — Automated adversary emulation to validate security controls and detection capabilities
- **SOAR Integration** — Automated response playbooks that trigger remediation actions via ticketing systems (Jira, ServiceNow) and cloud provider APIs
- **Graph-Based Analysis** — Relationship mapping between findings, assets, and users using a graph database (Neo4j) for attack path visualization

### Scale and Performance
- **Distributed Scanner Fleet** — Worker node architecture with Redis task queues for parallel scanning at scale
- **Real-Time Co-Pilot** — AI-assisted remediation guidance using LLMs to generate contextual fix recommendations
- **Streaming Pipeline** — Kafka-based event streaming for real-time processing of continuous assessment data
- **Global Edge Probes** — Deploy scanner nodes at global PoPs for latency-optimized assessments from multiple geographic perspectives

## Feature Requests

We track feature requests via GitHub Discussions. To propose a new feature:

1. Check existing discussions and issues to avoid duplicates.
2. Open a new Discussion with the `[Feature Request]` prefix.
3. Include the use case, expected behavior, and any relevant examples.

## Contributing

We welcome contributions aligned with the roadmap. See `DEVELOPER.md` for setup instructions and coding standards. For major features, please open a discussion first to coordinate with the maintainers.

> **Note**: This roadmap reflects current priorities and is subject to change based on community feedback and emerging threat landscapes.
