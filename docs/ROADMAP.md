# Roadmap

## v1.0 (Current)

- Multi-layer scanning: Web, SSL/TLS, Email, DNS, Cloud
- Risk scoring with A+ through F grading
- Compliance mapping: NIST CSF, CIS Controls, OWASP Top 10, ISO 27001
- Dashboard, reports, historical trends
- JWT auth with RBAC
- Docker Compose deployment

## v1.1

Target: Q3 2026

**Scheduled Scans** — Cron-based recurring assessments with configurable intervals and email digests.

**Webhook Notifications** — POST scan results and critical findings to Slack, Discord, or custom endpoints.

**Single Sign-On** — OIDC and SAML 2.0 support for Okta, Azure AD, and Google Workspace.

**Container Security** — Docker and Kubernetes configuration assessment against CIS benchmarks.

## v1.2

Target: Q1 2027

**SBOM Analysis** — Generate Software Bill of Materials from container images and correlate with known vulnerabilities using Trivy and Grype.

**Secret Scanning** — Scan repositories, container layers, and configuration files for exposed credentials and API keys using entropy analysis and pattern matching.

**Expanded Cloud Coverage** — Real-time CSPM monitoring with drift detection across AWS, Azure, and GCP.

**Port Scanning** — TCP service discovery with banner grabbing and service fingerprinting.

## v2.0

Target: Q4 2027

**Attack Surface Management** — Continuous external asset discovery using certificate transparency logs, DNS enumeration, and search engine data.

**SOAR Integration** — Automated remediation playbooks via Jira, ServiceNow, PagerDuty, and cloud provider APIs.

**Distributed Fleet** — Deploy scanner agents at global points of presence for geographically distributed assessments.

**Graph Analysis** — Attack path visualization and relationship mapping between findings, assets, and users.

## Not Planned

The following features have been discussed but are not on the current roadmap:

- Real-time co-pilot / AI remediation guidance — requires LLM infrastructure
- Streaming event pipeline (Kafka) — adds operational complexity beyond current scope
- On-premise internal agent — feasible but needs significant investment in agent lifecycle management
