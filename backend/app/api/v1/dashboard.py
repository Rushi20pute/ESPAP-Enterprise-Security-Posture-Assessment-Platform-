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
