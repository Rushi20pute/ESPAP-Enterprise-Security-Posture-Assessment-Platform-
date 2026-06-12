# ESPAP — Enterprise Security Posture Assessment Platform

**Founder: Rushi20Pute**

ESPAP is a multi-layer security assessment platform that scans web applications, SSL/TLS configurations, email security (SPF/DKIM/DMARC), DNS settings, and cloud infrastructure. It scores each layer, maps findings to compliance frameworks, and generates reports.

This is a portfolio project built to demonstrate practical security engineering skills. It is not a commercial product.

## Architecture

```
Browser ──> React SPA (Vite)
                │
                │ HTTP (Axios)
                ▼
         FastAPI Backend
                │
     ┌──────────┼──────────┐
     ▼          ▼          ▼
  Scanner    Scoring    Compliance
  Engine     Engine     Engine
     │          │          │
     ▼          ▼          ▼
  ┌──────────────────────────┐
  │     PostgreSQL + Redis   │
  └──────────────────────────┘
```

The backend follows a layered architecture:

- **API Layer** — FastAPI routers with Pydantic validation, JWT auth, RBAC
- **Service Layer** — Business logic orchestration (scan execution, dashboard assembly)
- **Engine Layer** — Scoring, compliance mapping, maturity, recommendations
- **Scanner Layer** — Plugin-based scanner modules inheriting from a common base class
- **Persistence** — SQLAlchemy ORM with PostgreSQL (SQLite for local dev)

### Why FastAPI?

FastAPI was chosen over Django REST Framework for its async-first design, native Pydantic integration, and automatic OpenAPI generation. Scan modules execute concurrently via `asyncio.gather`, which maps directly to FastAPI's async request handling without additional infrastructure.

### Why PostgreSQL?

PostgreSQL provides JSONB columns for flexible finding evidence storage, array operations for tag filtering, and mature full-text search capabilities. SQLite is used for local development with a compatibility layer.

### Why React with Vite?

React was chosen for its component ecosystem (Radix UI, Recharts) and TypeScript support. Vite provides fast HMR during development and optimized production builds. TailwindCSS keeps the styling consistent without a separate CSS framework.

### Tradeoffs

- **Background task execution**: Scans run in-process via FastAPI `BackgroundTasks` rather than a separate worker queue. This simplifies deployment but means long-running scans block the event loop. For v1.0 this is acceptable; v1.1 will add Celery workers.
- **No port scanning**: Network-level service discovery was intentionally excluded from v1.0. The focus is on posture assessment of known targets rather than network exploration. Port scanning is planned for v1.1.
- **Single-tenant by default**: The database schema supports multi-tenant organizations, but v1.0 does not enforce organization-level isolation or provide team management UI.

## Features

- **Multi-Layer Scanning** — Web (headers, cookies, exposure), SSL/TLS (protocols, ciphers, certificates), Email (SPF, DKIM, DMARC, MX), DNS (records, DNSSEC, zone transfer, subdomains), Cloud (AWS S3/IAM/SGs, Azure Storage/NSGs, GCP buckets)
- **Scoring Engine** — Module-weighted scoring with confidence adjustment, failed-module penalties, and scope penalties. Scores range 0-100 with A+ through F grading.
- **Compliance Mapping** — Findings are matched against NIST CSF v1.1, CIS Controls v8, OWASP Top 10 2021, and ISO/IEC 27001 2022 controls.
- **Dashboard** — Real-time security posture view with gauge, module scores, compliance coverage, maturity tracking, risk heatmap, and trend charts.
- **Reports** — Executive (business-focused), Technical (finding-focused), and Compliance (framework-focused) reports in HTML, JSON, and PDF.
- **Asset Discovery** — Scan targets are automatically tracked as assets. Subdomains and IPs discovered during scanning are added to the asset inventory.
- **Intelligent Targeting** — Domain targets run all 5 modules. IP targets run Web and SSL only. Cloud targets run Cloud-only. Non-applicable modules show "Assessment Not Applicable" instead of failure.
- **Historical Trends** — Score history is stored and available via dashboard trend widgets and the Trends API.

## Scanner Modules

| Module | What It Checks | Target Types |
|--------|---------------|--------------|
| Web | Security headers (CSP, HSTS, XFO, XCTO, RP, PP), cookie flags, directory listing, admin panels, HTTPS enforcement | domain, ip, url |
| SSL/TLS | TLS 1.0/1.1/1.2/1.3 support, weak ciphers, certificate expiry/key strength, HSTS | domain, ip, url |
| Email | SPF record strength, DKIM selectors (10 common), DMARC policy, MX redundancy | domain |
| DNS | A/AAAA/MX/TXT/NS/CNAME records, DNSSEC validation, zone transfer testing, subdomain discovery | domain |
| Cloud | AWS S3 bucket policies, IAM policy analysis, security group rules; Azure storage containers, NSGs; GCP bucket IAM | cloud (aws/azure/gcp) |

## Scoring

Scores range from 0 to 100. Each module is weighted (Web 25%, SSL 20%, Email 20%, DNS 15%, Cloud 20%). The scoring pipeline:

1. Raw technical score (weighted average of module scores)
2. Confidence adjustment (caps score when few modules completed)
3. Failed module penalty (up to -40 points)
4. Scope penalty (up to -20 points for partial scans)

| Grade | Range | Typical Risk Level |
|-------|-------|--------------------|
| A+ | 95-100 | Informational |
| A | 90-94 | Low |
| B+ | 85-89 | Low |
| B | 80-84 | Low |
| C+ | 75-79 | Medium |
| C | 65-74 | Medium |
| D | 50-64 | High |
| F | 0-49 | Critical |

## Quick Start

```bash
git clone https://github.com/yourusername/espap.git
cd espap

# Copy environment config
cp .env.example .env
# Edit .env with your settings

# Start with Docker
docker-compose up -d

# Frontend: http://localhost:3000
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
```

### Local Development

**Backend:**
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, FastAPI, SQLAlchemy 2.0, Alembic |
| Frontend | React 18, TypeScript, Vite, TailwindCSS 3, Recharts |
| Database | PostgreSQL 15 (primary), SQLite (dev) |
| Cache | Redis 7 |
| Auth | JWT (python-jose) + bcrypt |
| Container | Docker, Docker Compose |
| CI/CD | GitHub Actions (tests, lint, security scan) |

## Known Limitations

- Scans run synchronously in the backend process. Concurrent scans share the same event loop.
- Cloud scanning requires provider credentials (AWS keys, Azure service principal, GCP service account). Without credentials, the cloud module returns simulated findings.
- Email and DNS assessment only works for domain targets. IP targets skip these modules.
- The DNSSEC validation checks for DNSKEY/DS records but does not perform full chain-of-trust verification.
- Subdomain discovery uses a static wordlist of 67 common subdomains rather than passive enumeration from certificate transparency logs.

## API

Full API documentation is available at `/docs` when running the backend. Key endpoints:

- `POST /api/v1/scans` — Create and execute a scan
- `GET /api/v1/dashboard/overview` — Dashboard summary
- `GET /api/v1/dashboard/heatmap` — Risk heatmap by module × severity
- `POST /api/v1/reports/generate` — Generate a report
- `GET /api/v1/assets` — List discovered assets

## Roadmap

**v1.1** (planned):
- Scheduled scans (cron-based)
- Webhook notifications (Slack, Discord, email)
- SSO (OIDC, SAML)
- Container security scanning (Docker, Kubernetes CIS benchmarks)

**v1.2** (planned):
- SBOM generation and vulnerability correlation
- Secret scanning (API keys, tokens in code)
- Expanded CSPM coverage

**v2.0** (planned):
- Attack surface management (continuous discovery)
- SOAR integrations (Jira, ServiceNow)
- Distributed scanner fleet

See [ROADMAP.md](docs/ROADMAP.md) for details.

## License

MIT License. See [LICENSE](LICENSE).

## Disclaimer

ESPAP is for authorized security assessments only. Always obtain proper authorization before scanning systems you do not own.
