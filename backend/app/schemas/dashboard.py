from pydantic import BaseModel
from typing import Optional, Any, Dict
from datetime import datetime


class DashboardOverviewResponse(BaseModel):
    overall_score: Optional[float] = None
    overall_grade: Optional[str] = None
    total_assets: int = 0
    total_scans: int = 0
    critical_findings: int = 0
    high_findings: int = 0
    medium_findings: int = 0
    low_findings: int = 0
    risk_level: Optional[str] = None
    maturity_level: Optional[str] = None
    maturity_score: Optional[float] = None
    compliance_coverage: Optional[float] = None

    model_config = {"from_attributes": True}


class ModuleScoreResponse(BaseModel):
    module: str
    score: Optional[float] = None
    grade: Optional[str] = None
    findings_count: int = 0
    risk_level: Optional[str] = None
    failed_findings: int = 0

    model_config = {"from_attributes": True}


class TrendDataPoint(BaseModel):
    date: datetime
    score: Optional[float] = None
    grade: Optional[str] = None
    critical_count: int = 0
    high_count: int = 0

    model_config = {"from_attributes": True}


class DashboardTrendResponse(BaseModel):
    trends: list[TrendDataPoint]

    model_config = {"from_attributes": True}


class SecurityLayerBreakdown(BaseModel):
    layers: list[ModuleScoreResponse]

    model_config = {"from_attributes": True}


class RiskHeatmapResponse(BaseModel):
    category: str
    severity: str
    count: int = 0
    score_impact: Optional[float] = None

    model_config = {"from_attributes": True}
