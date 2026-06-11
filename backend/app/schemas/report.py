from pydantic import BaseModel, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


class ReportGenerateRequest(BaseModel):
    scan_id: UUID
    type: str
    format: str

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = ("executive", "technical", "compliance")
        if v not in allowed:
            raise ValueError(f"type must be one of {allowed}")
        return v

    @field_validator("format")
    @classmethod
    def validate_format(cls, v: str) -> str:
        allowed = ("pdf", "html", "json")
        if v not in allowed:
            raise ValueError(f"format must be one of {allowed}")
        return v


class ReportResponse(BaseModel):
    id: UUID
    scan_id: UUID
    type: str
    format: str
    generated_at: datetime
    filename: Optional[str] = None
    download_url: Optional[str] = None

    model_config = {"from_attributes": True}


class ComplianceMappingResponse(BaseModel):
    framework: str
    control_id: str
    control_name: str
    category: str
    status: str

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = ("passed", "failed", "not_applicable")
        if v not in allowed:
            raise ValueError(f"status must be one of {allowed}")
        return v

    model_config = {"from_attributes": True}


class ExecutiveSummaryResponse(BaseModel):
    scan_id: str
    target: str
    target_type: str
    assessment_date: str
    generated_at: str
    overall_grade: str
    overall_score: float
    risk_level: str
    security_maturity: Dict[str, Any]
    total_findings: int
    failed_findings: int
    passed_findings: int
    findings_by_severity: Dict[str, int]
    affected_layers: int
    top_risks: List[str]
    key_recommendations: List[Dict[str, Any]]
    compliance_summary: Dict[str, Any]
    module_breakdown: List[Dict[str, Any]]


class ComplianceSummaryResponse(BaseModel):
    frameworks: Dict[str, Any]
    coverage: Dict[str, Any]
    controls_mapped: int
    controls_passed: int
    controls_missing: int
    findings_mapped: List[Dict[str, Any]]
    summary: str


class RecommendationResponse(BaseModel):
    priority_rank: int
    title: str
    severity: str
    module: str
    category: str
    risk_reduction: str
    remediation: str
    affected_asset: str = ""


class MaturityResponse(BaseModel):
    level: int
    name: str
    score: float
    progress_to_next: float
    next_level: Optional[str] = None
    description: str


class ScoreHistoryResponse(BaseModel):
    id: str
    target_value: str
    scan_id: str
    score: float
    grade: str
    risk_level: str
    maturity_level: Optional[str] = None
    previous_score: Optional[float] = None
    score_delta: Optional[float] = None
    total_findings: int
    critical_findings: int
    high_findings: int
    created_at: datetime

    model_config = {"from_attributes": True}


class TrendResponse(BaseModel):
    date: str
    score: Optional[float] = None
    grade: Optional[str] = None
    risk_level: Optional[str] = None
    delta: Optional[float] = None


class AssetResponse(BaseModel):
    id: str
    asset_type: str
    value: str
    owner: Optional[str] = None
    environment: Optional[str] = None
    risk_score: Optional[float] = None
    tags: Optional[Any] = None
    last_seen: Optional[datetime] = None
    last_scan_id: Optional[str] = None

    model_config = {"from_attributes": True}


class AssetCreateRequest(BaseModel):
    asset_type: str
    value: str
    owner: Optional[str] = None
    environment: Optional[str] = None
    tags: Optional[List[str]] = None

    @field_validator("asset_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = ("domain", "ip", "subdomain", "cloud_account")
        if v not in allowed:
            raise ValueError(f"asset_type must be one of {allowed}")
        return v
