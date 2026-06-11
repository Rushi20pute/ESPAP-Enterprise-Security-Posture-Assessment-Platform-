# SentinelX Developer Guide

## Development Setup

### Prerequisites

- Python 3.11+
- Node.js 20+ and npm 10+
- PostgreSQL 15+ (or Docker for services)
- Redis 7+ (or Docker for services)

### Clone and Configure

```bash
git clone https://github.com/yourusername/sentinelx.git
cd sentinelx

# Copy environment variables
cp .env.example .env
# Edit .env with your local database credentials
```

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt

# Initialize the database
alembic upgrade head

# Seed demo data (optional)
python -m app.cli seed-demo

# Run the development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

The frontend hot-reloads at `http://localhost:5173` and proxies API requests to `http://localhost:8000`.

### Running Tests

```bash
# Backend tests
cd backend
pytest tests/ -v --cov=app --cov-report=term-missing

# Frontend tests
cd frontend
npm run test
npm run test:e2e
```

### Linting and Type Checking

```bash
# Backend
cd backend
ruff check app/ tests/
ruff format --check app/ tests/
mypy app/

# Frontend
cd frontend
npm run lint
npm run typecheck
```

## Project Structure

```
backend/app/
├── api/              # FastAPI route handlers (versioned)
│   ├── v1/
│   │   ├── auth.py
│   │   ├── assessments.py
│   │   ├── reports.py
│   │   ├── dashboard.py
│   │   └── admin.py
│   └── deps.py       # Dependency injection (DB session, current user)
├── engine/
│   ├── scoring.py    # Risk scoring algorithm
│   └── compliance.py # Compliance framework mapper
├── models/           # SQLAlchemy ORM models
│   ├── user.py
│   ├── assessment.py
│   ├── finding.py
│   ├── api_key.py
│   └── audit_log.py
├── scanners/         # Scanner plugin modules
│   ├── __init__.py   # BaseScanner + ScannerRegistry
│   ├── web_scanner.py
│   ├── ssl_scanner.py
│   ├── email_scanner.py
│   ├── dns_scanner.py
│   └── cloud_scanner.py
├── schemas/          # Pydantic request/response models
├── services/         # Business logic layer
├── utils/            # Shared utilities
└── middleware/       # ASGI middleware
    ├── auth.py
    ├── rate_limit.py
    └── security_headers.py
```

## Coding Standards

### Python

- **Style**: Follow PEP 8. Use Ruff for formatting and linting.
- **Typing**: All function signatures must include type annotations. Use `mypy --strict`.
- **Imports**: Group imports: standard library, third-party, local. Use absolute imports.
- **Async**: Prefer `async/await` for I/O-bound operations. Scanner modules must be async.
- **Error Handling**: Use custom exception classes defined in `app/utils/exceptions.py`. All API errors return structured `detail` objects.

```python
# Correct
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.api import deps
from app.services import assessment as assessment_service

router = APIRouter(prefix="/assessments", tags=["assessments"])

@router.get("/{assessment_id}")
async def get_assessment(
    assessment_id: uuid.UUID,
    db: AsyncSession = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_user),
) -> schemas.AssessmentResponse:
    assessment = await assessment_service.get_by_id(db, assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return schemas.AssessmentResponse.from_orm(assessment)
```

### TypeScript

- **Style**: Use ESLint with the project's config. Prefer `const` over `let`.
- **Typing**: Avoid `any`. Define interfaces in `src/types/`. Use generics where appropriate.
- **Components**: Use functional components with hooks. Name files in `PascalCase.tsx`.
- **Imports**: Use path aliases (`@/components/...`) configured in `tsconfig.json`.

```typescript
// Correct
import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import type { Assessment } from "@/types/assessment";
import { ScoreBadge } from "@/components/ScoreBadge";

export function AssessmentHistory() {
  const [assessments, setAssessments] = useState<Assessment[]>([]);
  // ...
}
```

## Adding a New Scanner

Scanner modules implement the `BaseScanner` interface and register with the global `ScannerRegistry`. Follow these steps:

### 1. Create the Scanner Module

Create a new file in `backend/app/scanners/`:

```python
# backend/app/scanners/ssh_scanner.py
from typing import Dict, Any, List
from app.scanners import BaseScanner, register_scanner

@register_scanner("ssh")
class SSHBannerScanner(BaseScanner):
    async def scan(self, target: str, config: Dict[str, Any]) -> Dict[str, Any]:
        # Implement SSH banner grabbing and security checks
        findings = []
        # ... scanning logic ...
        return {
            "module": "ssh",
            "target": target,
            "findings": findings,
            "grade": self._calculate_grade(findings),
            "score": self._calculate_score(findings),
        }

    def get_metadata(self) -> Dict[str, Any]:
        return {
            "name": "SSH Security Scanner",
            "version": "1.0.0",
            "description": "Assesses SSH server configuration and cipher strength",
            "dependencies": ["asyncssh"],
        }

    def get_compliance_mappings(self) -> List[str]:
        return [
            "NIST CSF: PR.AC-3",
            "CIS Controls: 4.1",
            "ISO 27001: A.9.2.1",
        ]
```

### 2. Add Tests

```python
# backend/tests/scanners/test_ssh_scanner.py
import pytest
from app.scanners.ssh_scanner import SSHBannerScanner

@pytest.mark.asyncio
async def test_ssh_scanner_open_port():
    scanner = SSHBannerScanner()
    result = await scanner.scan("localhost", {"port": 2222})
    assert "findings" in result
    assert result["module"] == "ssh"
```

### 3. Register in Scanner Discovery

Ensure the module is imported in `backend/app/scanners/__init__.py`:

```python
from app.scanners import (
    web_scanner,
    ssl_scanner,
    email_scanner,
    dns_scanner,
    cloud_scanner,
    ssh_scanner,  # Add this line
)
```

### 4. Update the Frontend

If the scanner has unique visualizations, add a result card component in `frontend/src/components/scanners/`.

## Commit Conventions

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(scanner): add SSH banner grabbing module
fix(api): handle timeout in assessment creation
docs: add SSH scanner developer guide
test: add integration tests for rate limiter
```

Branch names follow `type/description` (e.g., `feat/ssh-scanner`, `fix/auth-refresh`).
