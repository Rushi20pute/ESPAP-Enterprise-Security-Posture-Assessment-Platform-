# SentinelX — Enterprise Multi-Layer Security Posture Assessment Platform

SentinelX is a production-grade cybersecurity platform that provides comprehensive security posture assessment across multiple layers including Web Security, SSL/TLS Security, Email Security, DNS Security, and Cloud Security.

## Features

- **Multi-Layer Scanning**: Assess Web, SSL/TLS, Email, DNS, and Cloud security in a single platform
- **Risk Scoring Engine**: Transparent, explainable scoring with grades (A+ through F)
- **Compliance Mapping**: Map findings to NIST CSF, CIS Controls, OWASP Top 10, ISO 27001
- **Executive Dashboard**: Real-time security posture visualization with trends and heatmaps
- **Report Generation**: Executive, Technical, and Compliance reports in HTML and JSON formats
- **Historical Tracking**: Compare assessments over time with trend analysis
- **Role-Based Access**: Admin, Analyst, and Viewer roles with JWT authentication
- **Plugin Architecture**: Easily extend with new scanner modules

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python, FastAPI, SQLAlchemy |
| Frontend | React, TypeScript, TailwindCSS, Recharts |
| Database | PostgreSQL |
| Cache | Redis |
| Containerization | Docker, Docker Compose |
| Auth | JWT (python-jose) |

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- Node.js 20+ (for local development)

### Running with Docker

```bash
# Clone the repository
git clone https://github.com/yourusername/sentinelx.git
cd sentinelx

# Copy environment configuration
cp .env.example .env

# Start all services
docker-compose up -d

# Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Local Development

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Architecture

```
sentinelx/
├── backend/
│   ├── app/
│   │   ├── api/           # API routes
│   │   ├── engine/        # Scoring & compliance engines
│   │   ├── models/        # SQLAlchemy models
│   │   ├── scanners/      # Security scanner modules
│   │   │   ├── web/       # Web Security Scanner
│   │   │   ├── ssl/       # SSL/TLS Scanner
│   │   │   ├── email/     # Email Security Scanner
│   │   │   ├── dns/       # DNS Security Scanner
│   │   │   └── cloud/     # Cloud Security Scanner
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   ├── utils/         # Utilities
│   │   └── middleware/     # Security middleware
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── pages/         # Page components
│   │   ├── hooks/         # Custom hooks
│   │   ├── lib/           # Utilities & API client
│   │   └── types/         # TypeScript types
│   └── public/
├── docker-compose.yml
├── .github/workflows/     # CI/CD
└── docs/
```

## Scanner Modules

### Web Security Scanner
- HTTP Security Headers (CSP, HSTS, XFO, XCTO, RP, PP)
- Cookie Security (Secure, HttpOnly, SameSite)
- Web Exposure Detection
- HTTPS Enforcement

### SSL/TLS Scanner
- TLS Protocol Version Detection
- Weak Cipher Analysis
- Certificate Validation
- HSTS Implementation
- SSL Grade (A+ through F)

### Email Security Scanner
- SPF Record Analysis
- DKIM Configuration Check
- DMARC Policy Assessment
- MX Infrastructure Review

### DNS Security Scanner
- DNS Record Analysis (A, AAAA, MX, TXT, NS, CNAME)
- DNSSEC Validation
- Zone Transfer Testing
- Subdomain Discovery

### Cloud Security Scanner
- AWS: S3 Bucket Permissions, IAM Policies, Security Groups
- Azure: Storage Containers, Network Security Groups
- GCP: Storage Bucket IAM, Firewall Rules

## Risk Scoring

The scoring engine provides transparent, explainable scores from 0-100:

| Grade | Score Range | Risk Level |
|-------|------------|------------|
| A+    | 95-100     | Informational |
| A     | 85-94      | Low |
| B     | 75-84      | Low |
| C     | 65-74      | Medium |
| D     | 50-64      | High |
| F     | 0-49       | Critical |

## Compliance Mapping

Findings are automatically mapped to industry frameworks:
- **NIST CSF** - Cybersecurity Framework v1.1
- **CIS Controls** - Center for Internet Security v8
- **OWASP Top 10** - 2021 Edition
- **ISO 27001** - Information Security Management

## API Documentation

Once running, visit http://localhost:8000/docs for interactive Swagger documentation.

## Security Features

- JWT-based authentication with token refresh
- Role-Based Access Control (RBAC)
- Rate limiting with Redis
- Security headers middleware (CSP, HSTS, XFO, etc.)
- Input validation and sanitization
- Audit logging
- CSRF protection
- CORS configuration

## License

MIT License - see LICENSE file for details.

## Disclaimer

SentinelX is designed for authorized security assessments only. Always obtain proper authorization before scanning any systems you do not own.
