import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON

from app.database import get_db
from app.middleware.auth import require_active_user
from app.models.scan import Scan, ScanResult, ScanFinding

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Findings"])

SEVERITY_ORDER = {
    "CRITICAL": 0,
    "HIGH": 1,
    "MEDIUM": 2,
    "LOW": 3,
    "INFO": 4,
}

SEVERITY_SEEN = {"CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"}


def _safe_str(v: any) -> str:
    return str(v) if v is not None else ""


def _safe_dict(v: any) -> dict:
    return v if isinstance(v, dict) else {}


def _safe_list(v: any) -> list:
    return v if isinstance(v, list) else []


def _safe_float(v: any) -> float | None:
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


@router.get("/findings", status_code=status.HTTP_200_OK)
def list_all_findings(
    severity: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    scan_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")

    query = (
        db.query(ScanFinding)
        .join(ScanResult, ScanFinding.scan_result_id == ScanResult.id)
        .join(Scan, ScanResult.scan_id == Scan.id)
        .filter(Scan.created_by == user_id)
    )

    if severity and severity.upper() in SEVERITY_SEEN:
        query = query.filter(ScanFinding.severity == severity.upper())
    if category:
        query = query.filter(ScanFinding.category == category)
    if scan_id:
        query = query.filter(ScanResult.scan_id == scan_id)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            ScanFinding.title.ilike(pattern)
            | ScanFinding.affected_asset.ilike(pattern)
            | ScanResult.module.ilike(pattern)
        )

    total = query.count()
    findings = query.order_by(
        case(SEVERITY_ORDER, value=ScanFinding.severity, else_=5),
        ScanFinding.id.desc(),
    ).offset(skip).limit(limit).all()

    all_severity_counts = (
        db.query(
            ScanFinding.severity,
            func.count(ScanFinding.id),
        )
        .join(ScanResult, ScanFinding.scan_result_id == ScanResult.id)
        .join(Scan, ScanResult.scan_id == Scan.id)
        .filter(Scan.created_by == user_id)
        .group_by(ScanFinding.severity)
        .all()
    )
    count_map = dict(all_severity_counts)

    return {
        "findings": [
            {
                "id": str(f.id),
                "finding_id": _safe_str(f.finding_id),
                "title": _safe_str(f.title),
                "description": _safe_str(f.description),
                "severity": _safe_str(f.severity).upper() or "INFO",
                "category": _safe_str(f.category),
                "remediation": _safe_str(f.remediation),
                "cvss_score": _safe_float(f.cvss_score),
                "cve_id": _safe_str(f.cve_id),
                "owasp_id": _safe_str(f.owasp_id),
                "is_passed": bool(f.is_passed) if f.is_passed is not None else False,
                "compliance_mappings": _safe_dict(f.compliance_mappings),
                "evidence": _safe_dict(f.evidence),
                "impact": _safe_str(f.impact),
                "affected_asset": _safe_str(f.affected_asset),
                "references": _safe_list(f.references),
                "module": _safe_str(f.scan_result.module if f.scan_result else None),
                "created_at": f.created_at.isoformat() if f.created_at else None,
                "scan_id": _safe_str(f.scan_result.scan_id if f.scan_result else None),
                "scan_target": _safe_str(f.scan_result.scan.target_value if f.scan_result and f.scan_result.scan else None),
            }
            for f in findings
        ],
        "total": total,
        "critical": count_map.get("CRITICAL", 0),
        "high": count_map.get("HIGH", 0),
        "medium": count_map.get("MEDIUM", 0),
        "low": count_map.get("LOW", 0),
    }
