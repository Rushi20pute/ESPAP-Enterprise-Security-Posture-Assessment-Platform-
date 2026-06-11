# SentinelX API Reference

## Base URL

All API endpoints are prefixed with `/api/v1`. The API is served on port `8000` by default.

```
http://localhost:8000/api/v1
```

Interactive Swagger documentation is available at `http://localhost:8000/docs`.

## Authentication

SentinelX uses JWT Bearer token authentication. Obtain a token by sending credentials to `/auth/login`. Include the token in the `Authorization` header of subsequent requests.

```
Authorization: Bearer <access_token>
```

### Endpoints

```
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
POST /api/v1/auth/register  (admin only)
```

#### Login

```json
// POST /api/v1/auth/login
// Request
{
  "email": "user@example.com",
  "password": "securepassword"
}

// Response (200 OK)
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "dGhpcyBpcyBhIHJlZnJl...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

## Assessments

### Create Assessment

```json
// POST /api/v1/assessments
// Request
{
  "target": "example.com",
  "scanner_types": ["web", "ssl", "email", "dns"],
  "config": {
    "timeout": 30,
    "follow_redirects": true,
    "check_subdomains": false
  }
}

// Response (201 Created)
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "target": "example.com",
  "scanner_types": ["web", "ssl", "email", "dns"],
  "status": "pending",
  "created_at": "2025-06-09T10:30:00Z",
  "estimated_duration_seconds": 45
}
```

### List Assessments

```json
// GET /api/v1/assessments?page=1&per_page=20&status=completed&scanner_type=ssl

// Response (200 OK)
{
  "items": [
    {
      "id": "a1b2c3d4-...",
      "target": "example.com",
      "scanner_types": ["web", "ssl"],
      "status": "completed",
      "grade": "B",
      "score": 78.5,
      "started_at": "2025-06-09T10:30:00Z",
      "completed_at": "2025-06-09T10:31:15Z"
    }
  ],
  "total": 42,
  "page": 1,
  "per_page": 20,
  "pages": 3
}
```

### Get Assessment Detail

```json
// GET /api/v1/assessments/:id

// Response (200 OK)
{
  "id": "a1b2c3d4-...",
  "target": "example.com",
  "scanner_types": ["web", "ssl", "email", "dns"],
  "status": "completed",
  "grade": "B",
  "score": 78.5,
  "risk_level": "low",
  "findings": [
    {
      "id": "f1g2h3i4-...",
      "scanner_module": "ssl",
      "finding_type": "weak_cipher",
      "severity": "medium",
      "title": "TLS 1.0 Protocol Supported",
      "description": "The server supports TLS 1.0 which is deprecated.",
      "remediation": "Disable TLS 1.0 and 1.1, enable TLS 1.2 and 1.3.",
      "evidence": {
        "detected_protocols": ["TLSv1.0", "TLSv1.2", "TLSv1.3"],
        "port": 443
      },
      "compliance_mappings": [
        {"framework": "NIST CSF", "control": "PR.DS-2"},
        {"framework": "CIS Controls", "control": "4.1"},
        {"framework": "ISO 27001", "control": "A.10.1.1"}
      ]
    }
  ],
  "compliance_summary": {
    "nist_csf": {"total": 12, "passed": 9, "failed": 3, "score": 75.0},
    "cis_controls": {"total": 8, "passed": 6, "failed": 2, "score": 75.0},
    "owasp_top_10": {"total": 6, "passed": 5, "failed": 1, "score": 83.3},
    "iso_27001": {"total": 10, "passed": 8, "failed": 2, "score": 80.0}
  },
  "scan_metadata": {
    "duration_seconds": 75,
    "scanner_errors": []
  }
}
```

### Delete Assessment

```
DELETE /api/v1/assessments/:id
Response: 204 No Content
```

## Reports

```
GET  /api/v1/assessments/:id/reports
POST /api/v1/assessments/:id/reports
GET  /api/v1/assessments/:id/reports/:report_id/download
```

### Generate Report

```json
// POST /api/v1/assessments/:id/reports
// Request
{
  "type": "executive",
  "format": "html"
}

// Response (201 Created)
{
  "id": "r1p2o3r4-...",
  "assessment_id": "a1b2c3d4-...",
  "type": "executive",
  "format": "html",
  "status": "generating",
  "created_at": "2025-06-09T11:00:00Z"
}
```

## Dashboard

```
GET /api/v1/dashboard/summary
GET /api/v1/dashboard/trends?days=30
GET /api/v1/dashboard/heatmap?days=90
```

### Summary

```json
// GET /api/v1/dashboard/summary
{
  "total_assessments": 156,
  "assessments_today": 3,
  "average_score": 72.4,
  "average_grade": "C",
  "grade_distribution": {"A+": 5, "A": 12, "B": 28, "C": 62, "D": 31, "F": 18},
  "scanner_breakdown": {
    "web": {"count": 89, "average_score": 68.2},
    "ssl": {"count": 143, "average_score": 81.5},
    "email": {"count": 67, "average_score": 65.0},
    "dns": {"count": 54, "average_score": 74.8},
    "cloud": {"count": 23, "average_score": 70.1}
  },
  "open_critical_findings": 7,
  "open_high_findings": 23
}
```

## Admin Endpoints

```
GET    /api/v1/admin/users
POST   /api/v1/admin/users
PUT    /api/v1/admin/users/:id
DELETE /api/v1/admin/users/:id
GET    /api/v1/admin/audit-logs?page=1&per_page=50
```

## Error Response Format

```json
{
  "detail": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid target domain",
    "field_errors": {
      "target": ["Domain must be a valid FQDN or IP address"]
    }
  }
}
```

## Status Codes

| Code | Description |
|------|------------|
| 200 | Successful |
| 201 | Created |
| 204 | No Content (deletion) |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 409 | Conflict |
| 422 | Validation Error |
| 429 | Rate Limit Exceeded |
| 500 | Internal Server Error |
