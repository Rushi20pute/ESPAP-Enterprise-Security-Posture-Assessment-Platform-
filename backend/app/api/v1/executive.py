import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_active_user
from app.models.scan import Scan, ScanResult, ScanFinding, ScoreHistory
from app.schemas.report import (
    ExecutiveSummaryResponse,
    ComplianceSummaryResponse,
    RecommendationResponse,
    MaturityResponse,
    ScoreHistoryResponse,
    TrendResponse,
)
from app.engine.scoring_engine import ScoringEngine
from app.engine.compliance_engine import ComplianceEngine
from app.engine.maturity_engine import MaturityEngine
from app.engine.recommendation_engine import RecommendationEngine
from app.engine.executive_summary import ExecutiveSummaryEngine

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Executive"])
scoring_engine = ScoringEngine()
compliance_engine = ComplianceEngine()
maturity_engine = MaturityEngine()
recommendation_engine = RecommendationEngine()
executive_engine = ExecutiveSummaryEngine()


def _build_module_results(scan_results: list, findings_by_result: dict) -> dict:
    from app.scanners.base import ScanResult as SR, ScanFinding as SF
    results = {}
    for sr in scan_results:
        findings = findings_by_result.get(sr.id, [])
        scan_findings = [
            SF(
                id=f.finding_id or f.id,
                title=f.title,
                description=f.description or "",
                severity=f.severity,
                category=f.category or "",
                remediation=f.remediation or "",
                cvss_score=f.cvss_score,
                is_passed=bool(f.is_passed),
                evidence=f.evidence,
                impact=f.impact,
                affected_asset=f.affected_asset,
                references=f.references,
            )
            for f in findings
        ]
        results[sr.module] = SR(
            module=sr.module,
            status=sr.status,
            score=sr.score or 0,
            grade=sr.grade or "F",
            risk_level=sr.risk_level or "unknown",
            findings=scan_findings,
            summary=sr.summary or "",
        )
    return results


@router.get("/reports/executive/{scan_id}", response_model=ExecutiveSummaryResponse)
def get_executive_summary(
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    scan_results = db.query(ScanResult).filter(ScanResult.scan_id == scan_id).all()
    findings_by_result = {}
    all_findings = []
    for sr in scan_results:
        findings = db.query(ScanFinding).filter(ScanFinding.scan_result_id == sr.id).all()
        findings_by_result[sr.id] = findings
        all_findings.extend(findings)

    module_results = _build_module_results(scan_results, findings_by_result)
    overall = scoring_engine.calculate_overall(module_results)
    compliance = compliance_engine.map_findings(module_results)
    recommendations = recommendation_engine.generate_recommendations(module_results, overall["score"])
    top_risks = recommendation_engine.generate_top_risks(module_results)
    maturity = maturity_engine.calculate_maturity(
        score=overall["score"],
        total_findings=overall["total_findings"],
        failed_findings=sum(1 for f in all_findings if not f.is_passed),
        compliance_coverage=compliance.get("frameworks", {}),
        affected_layers=len(overall.get("affected_layers", set())),
    )
    executive = executive_engine.generate(
        scan_id=scan.id,
        target_value=scan.target_value,
        target_type=scan.target_type,
        overall_score=overall["score"],
        overall_grade=overall["grade"],
        risk_level=overall["risk_level"],
        module_results=module_results,
        severity_counts=overall["findings_by_severity"],
        compliance=compliance,
        top_risks=top_risks,
        recommendations=recommendations,
        maturity=maturity,
        scan_date=scan.completed_at or scan.started_at,
    )

    return ExecutiveSummaryResponse(**executive)


@router.get("/reports/executive/{scan_id}/compliance", response_model=ComplianceSummaryResponse)
def get_compliance_summary(
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    scan_results = db.query(ScanResult).filter(ScanResult.scan_id == scan_id).all()
    findings_by_result = {}
    for sr in scan_results:
        findings_by_result[sr.id] = db.query(ScanFinding).filter(ScanFinding.scan_result_id == sr.id).all()

    module_results = _build_module_results(scan_results, findings_by_result)
    compliance = compliance_engine.map_findings(module_results)

    return ComplianceSummaryResponse(**compliance)


@router.get("/reports/executive/{scan_id}/recommendations", response_model=list[RecommendationResponse])
def get_recommendations(
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    scan_results = db.query(ScanResult).filter(ScanResult.scan_id == scan_id).all()
    findings_by_result = {}
    for sr in scan_results:
        findings_by_result[sr.id] = db.query(ScanFinding).filter(ScanFinding.scan_result_id == sr.id).all()

    module_results = _build_module_results(scan_results, findings_by_result)
    overall = scoring_engine.calculate_overall(module_results)
    recommendations = recommendation_engine.generate_recommendations(module_results, overall["score"])

    return [RecommendationResponse(**r) for r in recommendations]


@router.get("/reports/executive/{scan_id}/maturity", response_model=MaturityResponse)
def get_maturity(
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    scan_results = db.query(ScanResult).filter(ScanResult.scan_id == scan_id).all()
    findings_by_result = {}
    all_findings = []
    for sr in scan_results:
        findings = db.query(ScanFinding).filter(ScanFinding.scan_result_id == sr.id).all()
        findings_by_result[sr.id] = findings
        all_findings.extend(findings)

    module_results = _build_module_results(scan_results, findings_by_result)
    overall = scoring_engine.calculate_overall(module_results)
    compliance = compliance_engine.map_findings(module_results)
    maturity = maturity_engine.calculate_maturity(
        score=overall["score"],
        total_findings=overall["total_findings"],
        failed_findings=sum(1 for f in all_findings if not f.is_passed),
        compliance_coverage=compliance.get("frameworks", {}),
        affected_layers=len(overall.get("affected_layers", set())),
    )

    return MaturityResponse(**maturity)


@router.get("/trends", response_model=list[TrendResponse])
def get_trends(
    target: Optional[str] = Query(None),
    days: int = Query(365, ge=1, le=1095),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    from datetime import datetime, timedelta
    cutoff = datetime.utcnow() - timedelta(days=days)

    query = (
        db.query(ScoreHistory)
        .join(Scan)
        .filter(
            Scan.created_by == user_id,
            ScoreHistory.created_at >= cutoff,
        )
    )
    if target:
        query = query.filter(ScoreHistory.target_value == target)

    history = query.order_by(ScoreHistory.created_at).all()

    seen = set()
    trends = []
    for h in history:
        date_key = h.created_at.strftime("%Y-%m-%d")
        if date_key in seen:
            continue
        seen.add(date_key)
        trends.append(TrendResponse(
            date=date_key,
            score=h.score,
            grade=h.grade,
            risk_level=h.risk_level,
            delta=h.score_delta,
        ))

    return trends
