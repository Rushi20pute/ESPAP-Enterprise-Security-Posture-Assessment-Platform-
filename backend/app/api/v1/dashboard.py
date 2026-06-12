import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_active_user
from app.schemas.dashboard import (
    DashboardOverviewResponse,
    ModuleScoreResponse,
    DashboardTrendResponse,
    TrendDataPoint,
)
from app.models.scan import Scan, ScanResult as ScanResultModel, ScanFinding as ScanFindingModel
from app.services.dashboard_service import DashboardService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Dashboard"])
dashboard_service = DashboardService()


@router.get("/overview", response_model=DashboardOverviewResponse, status_code=status.HTTP_200_OK)
def get_overview(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    overview = dashboard_service.get_overview(db, user_id)
    return DashboardOverviewResponse(**overview)


@router.get("/modules", status_code=status.HTTP_200_OK)
def get_module_scores(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    modules = dashboard_service.get_module_scores(db, user_id)
    return {"modules": modules}


@router.get("/trends", status_code=status.HTTP_200_OK)
def get_trends(
    days: Optional[int] = Query(90, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    trends = dashboard_service.get_trends(db, user_id, days=days)
    return {"trends": trends}


@router.get("/heatmap", status_code=status.HTTP_200_OK)
def get_risk_heatmap(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    heatmap = dashboard_service.get_risk_heatmap(db, user_id)
    return {"heatmap": heatmap}


@router.get("/validate", status_code=status.HTTP_200_OK)
def validate_dashboard(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    from datetime import datetime
    user_id = current_user.get("sub")
    overview = dashboard_service.get_overview(db, user_id)

    # Compare with latest scan report data
    latest_scan = (
        db.query(Scan)
        .filter(
            Scan.created_by == user_id,
            Scan.status.in_(["completed", "partial"]),
            Scan.overall_score.isnot(None),
        )
        .order_by(Scan.completed_at.desc())
        .first()
    )

    warnings = []
    is_consistent = True

    if latest_scan:
        checks = [
            ("overall_score", overview.get("overall_score"), latest_scan.overall_score),
            ("overall_grade", overview.get("overall_grade"), latest_scan.overall_grade),
            ("risk_level", overview.get("risk_level"), latest_scan.risk_level),
        ]
        for field, dash_val, report_val in checks:
            if dash_val != report_val:
                warnings.append(
                    f"MISMATCH: dashboard.{field}={dash_val} vs report.{field}={report_val}"
                )
                is_consistent = False

        # Verify findings count matches
        report_findings = (
            db.query(ScanFindingModel)
            .join(ScanResultModel)
            .filter(ScanResultModel.scan_id == latest_scan.id)
            .count()
        )
        dash_critical = overview.get("critical_findings", 0)
        dash_high = overview.get("high_findings", 0)
        dash_medium = overview.get("medium_findings", 0)
        dash_low = overview.get("low_findings", 0)
        dash_total = dash_critical + dash_high + dash_medium + dash_low
        if dash_total != report_findings:
            warnings.append(
                f"MISMATCH: dashboard.findings_total={dash_total} vs report.findings_total={report_findings}"
            )
            is_consistent = False

    return {
        "is_consistent": is_consistent,
        "warnings": warnings,
        "validation_time": datetime.utcnow().isoformat(),
        "dashboard_grade": overview.get("overall_grade"),
        "dashboard_score": overview.get("overall_score"),
        "dashboard_risk": overview.get("risk_level"),
        "dashboard_assets": overview.get("total_assets"),
        "dashboard_compliance": overview.get("compliance_coverage"),
        "dashboard_maturity": overview.get("maturity_level"),
    }
