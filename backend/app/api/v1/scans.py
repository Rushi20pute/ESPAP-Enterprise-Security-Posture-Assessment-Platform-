import logging
import uuid
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user, require_active_user
from app.models.scan import Scan, ScanResult, ScanFinding
from app.schemas.scan import (
    ScanCreateRequest,
    ScanResponse,
    ScanListResponse,
    ScanSummaryResponse,
    ScanResultResponse,
    ScanFindingResponse,
)
from app.services.scan_service import ScanService
from app.engine.scoring_engine import ScoringEngine

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Scans"])
scan_service = ScanService()


@router.post("", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
def create_scan(
    request: ScanCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    scan = scan_service.create_scan(db, request, user_id)
    background_tasks.add_task(scan_service.execute_scan, scan.id)
    return _to_scan_response(scan, db)


@router.get("", response_model=ScanListResponse, status_code=status.HTTP_200_OK)
def list_scans(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    scans = scan_service.get_user_scans(db, user_id, skip=skip, limit=limit)
    total = db.query(Scan).filter(Scan.created_by == user_id).count()

    return ScanListResponse(
        scans=[_to_scan_response(s, db) for s in scans],
        total=total,
        page=(skip // limit) + 1 if limit > 0 else 1,
        page_size=limit,
    )


@router.get("/summary", response_model=ScanSummaryResponse, status_code=status.HTTP_200_OK)
def get_scan_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    summary = scan_service.get_scan_summary(db, user_id)

    return ScanSummaryResponse(
        total_scans=summary["total_scans"],
        critical_findings=summary.get("critical_findings", 0),
        high_findings=summary.get("high_findings", 0),
        average_score=summary.get("average_score"),
    )


@router.get("/{scan_id}", response_model=ScanResponse, status_code=status.HTTP_200_OK)
def get_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    scan = scan_service.get_scan(db, scan_id)
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found",
        )
    return _to_scan_response(scan, db)


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    scan = scan_service.get_scan(db, scan_id)
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found",
        )
    db.delete(scan)
    db.commit()


@router.get("/{scan_id}/results", status_code=status.HTTP_200_OK)
def get_scan_results(
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    scan = scan_service.get_scan(db, scan_id)
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found",
        )

    results = scan_service.get_scan_results(db, scan_id)
    return [
        {
            "id": str(r.id),
            "module": r.module,
            "status": r.status,
            "score": r.score,
            "grade": r.grade,
            "risk_level": r.risk_level,
            "summary": r.summary,
        }
        for r in results
    ]


@router.get("/{scan_id}/findings", status_code=status.HTTP_200_OK)
def get_scan_findings(
    scan_id: str,
    severity: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    scan = scan_service.get_scan(db, scan_id)
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found",
        )

    results = scan_service.get_scan_results(db, scan_id)
    all_findings = []
    for r in results:
        findings = scan_service.get_scan_findings(db, str(r.id))
        for f in findings:
            if severity and f.severity != severity.upper():
                continue
            if category and f.category != category:
                continue
            all_findings.append(f)

    return [
        {
            "id": str(f.id),
            "finding_id": f.finding_id,
            "title": f.title,
            "description": f.description,
            "severity": f.severity,
            "category": f.category,
            "remediation": f.remediation,
            "cvss_score": f.cvss_score,
            "cve_id": f.cve_id,
            "owasp_id": f.owasp_id,
            "is_passed": f.is_passed,
            "compliance_mappings": f.compliance_mappings,
            "evidence": f.evidence,
            "impact": f.impact,
            "affected_asset": f.affected_asset,
            "references": f.references,
        }
        for f in all_findings
    ]


@router.get("/findings", status_code=status.HTTP_200_OK)
def get_all_findings(
    severity: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    scan_id: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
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

    if severity:
        query = query.filter(ScanFinding.severity == severity.upper())
    if category:
        query = query.filter(ScanFinding.category == category)
    if scan_id:
        query = query.filter(ScanResult.scan_id == scan_id)

    total = query.count()
    findings = query.offset(skip).limit(limit).all()

    return {
        "findings": [
            {
                "id": str(f.id),
                "finding_id": f.finding_id,
                "title": f.title,
                "description": f.description,
                "severity": f.severity,
                "category": f.category,
                "remediation": f.remediation,
                "cvss_score": f.cvss_score,
                "cve_id": f.cve_id,
                "owasp_id": f.owasp_id,
                "is_passed": f.is_passed,
                "compliance_mappings": f.compliance_mappings,
                "evidence": f.evidence,
                "impact": f.impact,
                "affected_asset": f.affected_asset,
                "references": f.references,
                "module": f.scan_result.module,
                "scan_id": f.scan_result.scan_id,
                "scan_target": f.scan_result.scan.target_value,
            }
            for f in findings
        ],
        "total": total,
        "page": (skip // limit) + 1 if limit > 0 else 1,
        "page_size": limit,
    }


def _to_scan_response(scan: Scan, db: Session) -> ScanResponse:
    results = db.query(ScanResult).filter(ScanResult.scan_id == scan.id).all()
    findings = []
    for r in results:
        findings.extend(
            db.query(ScanFinding).filter(ScanFinding.scan_result_id == r.id).all()
        )

    critical_count = sum(1 for f in findings if f.severity == "CRITICAL")
    high_count = sum(1 for f in findings if f.severity == "HIGH")
    medium_count = sum(1 for f in findings if f.severity == "MEDIUM")
    low_count = sum(1 for f in findings if f.severity == "LOW")

    duration = None
    if scan.started_at and scan.completed_at:
        duration = int((scan.completed_at - scan.started_at).total_seconds())

    return ScanResponse(
        id=scan.id,
        target_type=str(scan.target_type),
        target_value=scan.target_value,
        scan_type=str(scan.scan_type),
        status=str(scan.status),
        score=scan.overall_score,
        grade=scan.overall_grade,
        findings_count=len(findings),
        critical_count=critical_count,
        high_count=high_count,
        medium_count=medium_count,
        low_count=low_count,
        duration=duration,
        error_message=scan.error_message,
        created_at=scan.created_at,
        updated_at=scan.updated_at if hasattr(scan, 'updated_at') else scan.created_at,
        completed_at=scan.completed_at,
        user_id=scan.created_by if scan.created_by else str(uuid.uuid4()),
    )
