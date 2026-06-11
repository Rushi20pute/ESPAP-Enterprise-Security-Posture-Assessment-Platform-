# SentinelX Architecture

## System Overview

SentinelX follows a modern, service-oriented architecture with a decoupled backend and frontend communicating via a RESTful API. The backend is built with Python FastAPI and employs a plugin-based scanner architecture, while the frontend is a React SPA that consumes the API. Redis serves as both a caching layer and a rate-limiting backend, and PostgreSQL persists all assessment data, user accounts, and historical records.

## Component Architecture

### Frontend (React + TypeScript)

The frontend is organized around domain-specific feature modules. Each page corresponds to a distinct assessment domain or administrative function. State management is handled via React hooks and context, with Recharts powering interactive dashboard visualizations. The API client layer (`src/lib/api.ts`) centralizes all HTTP communication, including JWT token management and request retry logic.

### Backend (FastAPI + SQLAlchemy)

```
HTTP Request
    │
    ▼
┌─────────────────────────────┐
│   Middleware Stack           │
│   ┌───────────────────────┐ │
│   │ CORS                  │ │
│   │ Security Headers      │ │
│   │ Rate Limiting         │ │
│   │ JWT Authentication    │ │
│   │ Role-Based Access     │ │
│   │ Audit Logging         │ │
│   └───────────────────────┘ │
└──────────┬──────────────────┘
           ▼
┌─────────────────────────────┐
│   API Layer (routers)       │
│   /api/v1/*                 │
└──────────┬──────────────────┘
           ▼
┌─────────────────────────────┐
│   Service Layer             │
│   Business Logic            │
└──────────┬──────────────────┘
           ▼
┌─────────────────────────────┐
│   Scanner Modules           │
│   ┌───┐ ┌───┐ ┌───┐ ┌───┐ │
│   │Web│ │SSL│ │Mail│ │DNS│ │
│   └───┘ └───┘ └───┘ └───┘ │
│   ┌───────┐                │
│   │ Cloud │                │
│   └───────┘                │
└──────────┬──────────────────┘
           ▼
┌─────────────────────────────┐
│   Engine Layer              │
│   Scoring Engine            │
│   Compliance Engine         │
└──────────┬──────────────────┘
           ▼
┌─────────────────────────────┐
│   Persistence Layer         │
│   PostgreSQL + Redis        │
└─────────────────────────────┘
```

### Scanner Plugin System

Each scanner module implements a common `BaseScanner` interface defined in `backend/app/scanners/__init__.py`:

```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseScanner(ABC):
    @abstractmethod
    async def scan(self, target: str, config: Dict[str, Any]) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_metadata(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_compliance_mappings(self) -> List[str]:
        pass
```

Scanners are auto-discovered at startup via a registry pattern. Adding a new scanner requires placing a module in the `scanners/` directory that subclasses `BaseScanner` and registers itself with `ScannerRegistry`.

## Data Flow

### Assessment Lifecycle

1. **Initiation** — User submits a scan target via the frontend or API. The target is validated and queued.
2. **Orchestration** — The scan orchestrator resolves applicable scanner modules and dispatches them concurrently using `asyncio.gather`.
3. **Execution** — Each scanner runs independently, collecting raw findings and evidence. Cloud scanners use provider SDKs; network scanners use raw socket connections and DNS queries.
4. **Aggregation** — Findings are collected and passed to the Scoring Engine for risk calculation and the Compliance Engine for framework mapping.
5. **Persistence** — The completed assessment, scores, and findings are stored in PostgreSQL. Historical snapshots enable trend analysis.
6. **Notification** — WebSocket events push real-time progress to the frontend. On completion, the dashboard updates and reports become available.

### Request Flow (Authenticated)

```
Client                       API Server                    Database
  │                              │                            │
  │── POST /auth/login ──────────│                            │
  │                              │── SELECT * FROM users ─────│
  │                              │◄── user record ────────────│
  │◄── {access_token, refresh} ──│                            │
  │                              │                            │
  │── GET /assessments ──────────│                            │
  │  (Authorization: Bearer)     │                            │
  │                              │── DECODE JWT ──────────────│
  │                              │── SELECT * FROM assessments│
  │                              │◄── assessment list ────────│
  │◄── 200 OK [{assessments}] ───│                            │
```

## Database Schema (Core Tables)

- `users` — id, email, password_hash, role, created_at, updated_at
- `assessments` — id, user_id, target, scanner_type, status, grade, score, started_at, completed_at
- `findings` — id, assessment_id, scanner_module, finding_type, severity, title, description, remediation, evidence (JSONB), compliance_mappings (JSONB)
- `api_keys` — id, user_id, key_hash, name, scopes, expires_at, created_at
- `audit_logs` — id, user_id, action, resource_type, resource_id, details (JSONB), ip_address, created_at
